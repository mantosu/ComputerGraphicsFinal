"""The beam carrier: a stone figure that held up the roof of the water temple, torn loose at the waist.

Sculpted as signed distances and meshed with surface nets. Plain Python, no Unreal imports.
Figure space in cm: X towards the viewer, Y to the figure's left, Z up, water at z = 0.
"""
import math

from cleft_mesh import facet
from slice_mesh import noise, smooth

sin, cos, sqrt, exp = math.sin, math.cos, math.sqrt, math.exp


class Frame:
    """Local axes of a body part: lean tips the top forward, roll tips it to the figure's right, yaw turns it left."""

    def __init__(self, at, lean=0., roll=0., yaw=0.):
        a, b, c = (math.radians(v) for v in (lean, roll, yaw))
        ry = ((cos(a), 0, sin(a)), (0, 1, 0), (-sin(a), 0, cos(a)))
        rx = ((1, 0, 0), (0, cos(b), -sin(b)), (0, sin(b), cos(b)))
        rz = ((cos(c), -sin(c), 0), (sin(c), cos(c), 0), (0, 0, 1))
        self.m, self.at = mul(rz, mul(ry, rx)), at

    def local(self, p):
        x, y, z = p[0] - self.at[0], p[1] - self.at[1], p[2] - self.at[2]
        a, b, c = self.m
        return a[0] * x + b[0] * y + c[0] * z, a[1] * x + b[1] * y + c[1] * z, a[2] * x + b[2] * y + c[2] * z

    def world(self, q):
        return tuple(self.at[i] + sum(self.m[i][k] * q[k] for k in range(3)) for i in range(3))


def mul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


# ---------------------------------------------------------------- distances
def smin(a, b, k):
    h = k - abs(a - b)
    return min(a, b) - (h * h * .25 / k if h > 0 else 0)


def ell(x, y, z, a, b, c):
    k0 = sqrt((x / a) ** 2 + (y / b) ** 2 + (z / c) ** 2)
    k1 = sqrt((x / a / a) ** 2 + (y / b / b) ** 2 + (z / c / c) ** 2)
    return k0 * (k0 - 1) / k1 if k1 > 1e-9 else -min(a, b, c)


def cap(p, a, b, ra, rb):
    """Capsule whose radius changes from ra to rb."""
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    x, y, z = p[0] - a[0], p[1] - a[1], p[2] - a[2]
    t = min(1., max(0., (x * ux + y * uy + z * uz) / (ux * ux + uy * uy + uz * uz)))
    x, y, z = x - ux * t, y - uy * t, z - uz * t
    return sqrt(x * x + y * y + z * z) - ra - (rb - ra) * t


def box(x, y, z, a, b, c, r):
    x, y, z = abs(x) - a + r, abs(y) - b + r, abs(z) - c + r
    return sqrt(max(x, 0) ** 2 + max(y, 0) ** 2 + max(z, 0) ** 2) + min(0., max(x, y, z)) - r


def chain(p, pts, radii, k):
    d = cap(p, pts[0], pts[1], radii[0], radii[1])
    for i in range(1, len(pts) - 1):
        d = smin(d, cap(p, pts[i], pts[i + 1], radii[i], radii[i + 1]), k)
    return d


def cut(d, tool, p, rough=11., size=38.):
    """Keep only where tool < 0; the face that is left looks snapped, not sawn."""
    if tool < d - rough - 4:
        return d
    return max(d, tool + rough * facet(p[0] / size, p[1] / size, p[2] / size) + 3 * noise(p[0] / 14., p[1] / 14., p[2] / 14.))


def weather(d, p, spall=7.):
    if abs(d) > 24:
        return d
    x, y, z = p
    mid = noise(x / 29. + 5, y / 29., z / 29.)
    small = noise(x / 10. + 5, y / 10., z / 10.)
    big = noise(x / 88. + 5, y / 88., z / 88.) + .3 * mid + .2 * small
    return d + spall * (.27 * mid + .16 * small + .09 * noise(x / 5.5, y / 5.5, z / 5.5) + smooth(.40, .50, big))


def chance(i, j, k):
    return ((i * 73856093 ^ j * 19349663 ^ k * 83492791) * 2654435761 >> 9 & 1023) / 1023.


def courses(d, y, z, height, width, seed, p):
    """The figure was built from blocks and carved afterwards: seams, and stones that have shifted a little."""
    if abs(d) > 24:
        return d
    row = math.floor(z / height)
    up = z - row * height
    if width:
        y += width * (.5 * (row & 1) + .22 * chance(row, 3, seed))
        col = math.floor(y / width)
        side = y - col * width
        gap = min(up, height - up, side, width - side)
    else:
        col, gap = 0, min(up, height - up)
    if gap < 24:  # corners broke off along the seams
        d += 10 * smooth(.22, .48,noise(p[0] / 25. + 9, p[1] / 25., p[2] / 25.) + .3 * noise(p[0] / 8., p[1] / 8., p[2] / 8.)) * exp(-(gap / 11.) ** 2)
    return d + 6.5 * exp(-(gap / 2.8) ** 2) + 6. * chance(row, col, seed) - 3.


# ---------------------------------------------------------------- the pose
T = Frame((60, 0, 450), 23, 5, -4)
H = Frame(T.world((122, 0, 652)), 16, -5, -15)
SHOULDER = {-1: T.world((0, -262, 440)), 1: T.world((0, 262, 440))}
ELBOW = {-1: (285, -470, 540), 1: (330, 535, 645)}
WRIST = {-1: (410, -522, 245), 1: (322, 590, 895)}
PALM = Frame((468, -545, 62), 4, 0, -10)  # the right hand, flat on the paving
YOKE = (172, 30, 1078)  # centre of the beam behind the neck, 190 deep and 170 high


# ---------------------------------------------------------------- torso
def torso_body(p):
    x, y, z = T.local(p)
    ay = abs(y)
    d = ell(x, y, z - 90, 122, 146, 190)
    d = smin(d, ell(x, y, z - 300, 158, 208, 212), 55)
    d = smin(d, ell(x + 25, ay - 160, z - 285, 95, 82, 185), 45)
    d = smin(d, ell(x - 92, ay - 92, z - 366, 74, 108, 80), 20)
    q = (x, ay, z)
    d = smin(d, cap(q, (-8, 30, 525), (-20, 190, 480), 78, 64), 42)
    d = smin(d, cap(q, (0, 0, 470), (52, 0, 600), 88, 78), 40)
    d = smin(d, cap(q, (112, 26, 462), (62, 205, 486), 13, 12), 22)
    front = smooth(20, 90, x)
    if front > 0 and abs(d) < 40:
        line = 12 * exp(-(y / 9.) ** 2) * smooth(60, 110, z) * smooth(450, 400, z)
        for z0 in (92, 160, 226):
            line += 9 * exp(-((z - z0 - ay * .10) / 8.) ** 2) * smooth(112, 72, ay)
        line += 10 * exp(-((z - 288 + ay * .72) / 9.) ** 2) * smooth(16, 45, ay) * smooth(175, 130, ay)
        d += front * line
    return d


def girdle(p):
    """Carved belt where the figure used to grow out of its pillar."""
    x, y, z = T.local(p)
    q = sqrt(x * x + (y * .93) ** 2) - 158
    if q > 60 or abs(z) > 110:
        return max(q - 12, abs(z) - 44)
    ang = math.atan2(y, x)
    q -= 9 * smooth(12, 5, abs(abs(z) - 32))
    q += 6 * smooth(.86, .97, abs(cos(ang * 9))) * smooth(24, 18, abs(z))
    return max(q, abs(z) - 42)


def torso(p):
    x, y, z = q = T.local(p)
    d = min(courses(torso_body(p), y, z - 44, 102., 148., 1, p), girdle(p))
    if d > 60:
        return d
    d = cut(d, -40 - z, p)
    side = 1 if y > 0 else -1
    d = cut(d, 129 - math.dist(q, (0, 262 * side, 440)), p, 14)
    d = cut(d, .35 * x + .94 * z - 578, p)
    # Cracks open wide enough to show what is inside
    wob = 20 * noise(x / 75., y / 75., z / 75.) + 7 * noise(x / 21., y / 21., z / 21.)
    a = .10 * x + .60 * y + .79 * z - 232 + wob
    wide = 8.5 + 7 * noise(x / 60., y / 60., 4)
    d = max(d, wide - abs(a))
    if a > 0:
        d = max(d, wide * .8 - abs(.2 * x - .75 * y + .63 * z - 285 - wob))
    d = cut(d, -ell(x - 100, y - 118, z - 168, 122, 88, 108), p, 20, 44.)  # ribs that broke away
    return weather(d, p)


# ---------------------------------------------------------------- head
def head_body(p, snapped=False):
    x, y, z = H.local(p)
    ay = abs(y)
    skull = ell(x + 10, y, z - 42, 108, 86, 98)
    if abs(skull) < 40:
        up = smooth(20, 45, z - .25 * x)
        skull += up * 5 * abs(sin(math.atan2(y, x + 10) * 11)) ** .8 - 2
        skull -= 11 * smooth(15, 10, abs(z - 58 + .10 * x))  # headband
    d = smin(skull, ell(x - 34, y, z + 34, 78, 68, 100), 24)
    d = smin(d, cap((x, ay, z), (92, 8, 27), (72, 60, 24), 15, 13), 14)  # brow
    d = smin(d, ell(x - 74, ay - 44, z + 20, 32, 26, 26), 16)  # cheekbone
    d = max(d, -ell(x - 112, ay - 35, z - 4, 30, 25, 15))  # socket
    d = smin(d, ell(x - 80, ay - 34, z - 3, 19, 21, 14), 4)  # closed lid
    d = min(d, max(cap((x, y, z), (102, 0, 28), (133, 0, -28), 11, 19), -36 - z))
    d = smin(d, cap((x, y, z), (30, 0, -78), (-62, 0, -205), 74, 84), 26)  # neck
    if snapped:  # the neck broke; the beard in front of it hangs on
        t = T.local(p)
        d = cut(d, 606 - .35 * t[0] - .94 * t[2], p)
    # Hair and beard are fluted like the columns
    locks = cap((x, ay, z), (-2, 80, 40), (2, 74, -105), 30, 26)
    beard = min(cap((x, y, z), (62, 0, -92), (78, 0, -196), 62, 30), cap((x, ay, z), (108, 8, -48), (88, 46, -74), 15, 13))
    wool = min(locks, beard)
    if wool < 30:
        wool += 10 * (1 - abs(sin((y + 6 * sin(z / 24.)) / 7.6))) ** 1.5 - 2  # round strands, sharp furrows
    d = smin(d, wool, 5)
    return max(d, -box(x - 112, y, z + 68, 26, 24, 4.5, 3))  # mouth


def head(p):
    d = head_body(p, True)
    if d > 60:
        return d
    x, y, z = H.local(p)
    d = cut(d, -ell(x - 66, y - 100, z - 18, 104, 70, 92), p, 9, 34.)  # half the face is gone
    wob = 9 * noise(x / 40., y / 40., z / 40.) + 4 * noise(x / 12., y / 12., z / 12.)
    if z > 34:  # only across the brow, clear of the nose
        d = max(d, 3.4 * smooth(34, 60, z) - abs(y + .45 * z - 12 + wob))
    return weather(d, p, 1.6)


# ---------------------------------------------------------------- arms
def lerp3(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


def fingers_flat(p):
    q = PALM.local(p)
    d = box(q[0], q[1], q[2] - 18, 72, 86, 32, 24)
    for i, y in enumerate((-66, -22, 22, 64)):
        far = (168, 192, 120, 160)[i]  # the third finger is a stump
        knuckle = (min(far * .60, 104), y * 1.10, 38)
        if i == 2:
            d = smin(d, max(cap(q, (52, y, 24), (150, y * 1.14, 34), 29, 28), q[0] - 112 + 9 * noise(q[1] / 17., q[2] / 17.)), 8)
        else:
            d = smin(d, chain(q, ((52, y, 24), knuckle, (far, y * 1.16, 10)), (29, 29, 25), 5), 8)
    d = smin(d, chain(q, ((-20, 72, 14), (50, 122, 24), (96, 130, 12)), (34, 29, 24), 6), 12)
    return d


def fingers_grip(p):
    d = box(p[0] - 304, p[1] - 590, p[2] - 1055, 32, 88, 82, 24)
    for y in (526, 569, 612, 654):
        d = smin(d, chain(p, ((306, y, 1120), (282, y, 1180), (210, y + 2, 1190), (150, y + 4, 1184)), (27, 27, 23, 17), 5), 9)
    return smin(d, chain(p, ((304, 520, 1010), (278, 492, 966), (195, 496, 964)), (32, 27, 19), 6), 14)


def arm_body(p, side):
    s, e, w = SHOULDER[side], ELBOW[side], WRIST[side]
    d = cap(p, s, s[:2] + (s[2] + .01,), 113, 113)
    d = smin(d, cap(p, s, e, 92, 68), 34)
    out = (30, 14 * side, 0)
    d = smin(d, cap(p, tuple(v + o for v, o in zip(lerp3(s, e, .38), out)), tuple(v + o for v, o in zip(lerp3(s, e, .72), out)), 74, 62), 30)
    d = smin(d, chain(p, (e, lerp3(e, w, .34), w), (70, 80, 50), 24), 22)
    if side < 0:
        return smin(d, smin(fingers_flat(p), cap(p, w, (432, -536, 95), 50, 60), 22), 16)
    return smin(d, smin(fingers_grip(p), cap(p, w, (306, 590, 985), 50, 58), 20), 16)


def across(p, a, b, t):
    """Distance along a to b, measured from the point t of the way."""
    n = math.dist(a, b)
    return sum((p[k] - a[k]) * (b[k] - a[k]) for k in range(3)) / n - t * n


def arm(p, side):
    s, e, w = SHOULDER[side], ELBOW[side], WRIST[side]
    d = arm_body(p, side)
    if d > 60:
        return d
    low = across(p, e, w, 0.)
    if low < 0:
        d = courses(d, 0, across(p, s, e, 0.) - 22, 98., 0, 5 + side, p)
    elif low < .85 * math.dist(e, w):
        d = courses(d, 0, low - 12, 91., 0, 9 + side, p)
    band = across(p, s, e, .60)
    if abs(band) < 60:  # carved armlet
        d = min(d, max(cap(p, s, e, 97, 80) - 6 * smooth(9, 4, abs(abs(band) - 17)), abs(band) - 24))
    n = [(e[k] - s[k]) / math.dist(s, e) + (w[k] - e[k]) / math.dist(e, w) for k in range(3)]
    ln = sqrt(sum(v * v for v in n))
    joints = [(sum((p[k] - e[k]) * n[k] for k in range(3)) / ln, 11, e), (across(p, e, w, .93), 7, w)]
    for a, wide, at in joints:
        if abs(a) < 50 and math.dist(p, at) < 170:
            a += 13 * facet(p[0] / 40., p[1] / 40., p[2] / 40.) + 5 * noise(p[0] / 18., p[1] / 18., p[2] / 18.)
            d = max(d, wide - abs(a))
    if side > 0:  # the lost outside of the forearm
        m = lerp3(e, w, .42)
        d = cut(d, -ell(p[0] - m[0] - 62, p[1] - m[1] - 34, p[2] - m[2], 54, 52, 74), p, 14, 34.)
    return weather(d, p)


def core(p):
    """What the stone is wrapped around; shows wherever the stone is missing."""
    return min(torso_body(p) + 46, head_body(p) + 33, arm_body(p, -1) + 34, arm_body(p, 1) + 34,
               cap(p, T.world((0, 0, 60)), (5, 0, 120), 84, 92))


# ---------------------------------------------------------------- surface nets
def net(f, lo, hi, step):
    """Mesh f = 0. Coarse blocks first, then only the cells close to the surface."""
    size = 8
    big = step * size
    near = set()
    n = [int((hi[k] - lo[k]) / big) + 1 for k in range(3)]
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                c = (lo[0] + (i + .5) * big, lo[1] + (j + .5) * big, lo[2] + (k + .5) * big)
                if abs(f(c)) > big * 1.15 + 12:
                    continue
                for a in range(0, size, 2):
                    for b in range(0, size, 2):
                        for d in range(0, size, 2):
                            u = (i * size + a, j * size + b, k * size + d)
                            q = tuple(lo[m] + (u[m] + 1) * step for m in range(3))
                            if abs(f(q)) < step * 2.4 + 3:
                                near.add(u)
    val = {}
    for u in near:
        for a in (0, 1, 2):
            for b in (0, 1, 2):
                for d in (0, 1, 2):
                    v = (u[0] + a, u[1] + b, u[2] + d)
                    if v not in val:
                        val[v] = f((lo[0] + v[0] * step, lo[1] + v[1] * step, lo[2] + v[2] * step))
    unit = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    acc, quads = {}, []
    for (i, j, k), d0 in val.items():
        for a in range(3):
            e = unit[a]
            d1 = val.get((i + e[0], j + e[1], k + e[2]))
            if d1 is None or (d0 < 0) == (d1 < 0):
                continue
            t = d0 / (d0 - d1)
            hit = (i + e[0] * t, j + e[1] * t, k + e[2] * t)
            u, v = unit[(a + 1) % 3], unit[(a + 2) % 3]
            cells = [(i - r * u[0] - s * v[0], j - r * u[1] - s * v[1], k - r * u[2] - s * v[2]) for r, s in ((1, 1), (0, 1), (0, 0), (1, 0))]
            for c in cells:
                m = acc.setdefault(c, [0., 0., 0., 0])
                m[0] += hit[0]
                m[1] += hit[1]
                m[2] += hit[2]
                m[3] += 1
            quads.append(cells if d0 < 0 else cells[::-1])
    ids, pos = {}, []
    for c, m in acc.items():
        ids[c] = len(pos)
        pos.append(tuple(lo[q] + m[q] / m[3] * step for q in range(3)))
    tri = []
    for q in quads:
        a, b, c, d = (ids[v] for v in q)
        tri += ((a, b, c), (a, c, d))
    return pos, [(x / 100. + y / 170., z / 100.) for x, y, z in pos], tri


def around(points, r):
    return tuple(min(p[k] for p in points) - r for k in range(3)), tuple(max(p[k] for p in points) + r for k in range(3))


def arm_mesh(side):
    pts = [SHOULDER[side], ELBOW[side], WRIST[side]]
    pts += [(560, -560, 60), (640, -600, 60), (420, -400, 60)] if side < 0 else [(200, 590, 1120)]
    return net(lambda p: arm(p, side), *around(pts, 135), 3.)


MESHES = dict(
    SM_CarrierTorso=lambda: net(torso, *around([T.world(v) for v in ((0, -170, 40), (0, 170, 40), (0, -190, 440), (0, 190, 440), (40, 0, 520))], 200), 3.2),
    SM_CarrierHead=lambda: net(head, *around([H.at, H.world((70, 0, -180)), H.world((-60, 0, -200))], 150), 2.1),
    SM_CarrierArmR=lambda: arm_mesh(-1),
    SM_CarrierArmL=lambda: arm_mesh(1),
    SM_CarrierCore=lambda: net(core, (-190, -640, 0), (690, 720, 1260), 7.))
