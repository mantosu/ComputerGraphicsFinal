"""Zhulong, the serpent that keeps the night: head, scales, the starlit body inside them, and the lake it wakes over.

Plain Python, no Unreal imports. The head is sculpted at a tenth of its size (X out of the snout, Y left, Z up);
everything else is in stage space, cm, with the fire pillar at the origin and the visitor coming from -X.
"""
import math
import random

from boss_mesh import curve, join, skin, tube
from cleft_mesh import facet
from colossus_mesh import cap, chain, ell, net, smin
from slice_mesh import grid, noise, relief, smooth

sin, cos, sqrt, exp = math.sin, math.cos, math.sqrt, math.exp
SIZE = 10.  # the head is placed this much larger than it is sculpted

# ---------------------------------------------------------------- pose: act 2 is half formed, act 3 has come down
HEAD = {2: ((8600., -2300., 5600.), -4., 214.), 3: ((4000., -1450., 1900.), -13., 141.)}


def head_world(act, p):
    at, pitch, yaw = HEAD[act]
    a, b = math.radians(pitch), math.radians(yaw)
    f = (cos(a) * cos(b), cos(a) * sin(b), sin(a))
    r = (-sin(b), cos(b), 0.)
    u = (-sin(a) * cos(b), -sin(a) * sin(b), cos(a))
    return tuple(at[k] + SIZE * (f[k] * p[0] + r[k] * p[1] + u[k] * p[2]) for k in range(3))


def coil(act):
    """Way points of the spine, from the back of the head to the tail."""
    first = [head_world(act, (-60, 0, 5)), head_world(act, (-190, 0, 25))]
    if act == 3:
        return first + [(8000, -4700, 3500), (11000, -3700, 5400), (12000, 1200, 6900), (11200, 6500, 6700), (14500, 10200, 4700), (18800, 6000, 3900),
                        (19300, -1500, 4300), (16800, -8000, 6000), (12500, -9800, 8600), (8000, -7600, 10800)]
    return first + [(12400, 800, 5300), (14600, -1700, 4100), (14000, -6000, 3900), (10500, -7200, 4700), (8300, -4600, 6900), (9800, -200, 8400),
                    (13800, 1200, 8900), (16500, -1400, 9600), (15500, -3600, 10800)]


def girth(t):
    """Radius of the body at 0 (head) .. 1 (tail)."""
    return (600 + 260 * smooth(0, .22, t)) * (1 - .86 * smooth(.45, 1., t) ** 1.2)


def frames(act, step):
    """Points `step` apart: (position, towards the tail, up, side, 0..1 along the body)."""
    line = curve(coil(act), 1400)
    run = [0.]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + math.dist(a, b))
    res, k, up = [], 0, (0., 0., 1.)
    n = int(run[-1] / step)
    for i in range(n + 1):
        s = run[-1] * i / n
        while k < len(run) - 2 and run[k + 1] < s:
            k += 1
        f = (s - run[k]) / (run[k + 1] - run[k])
        p = tuple(line[k][m] + (line[k + 1][m] - line[k][m]) * f for m in range(3))
        a, b = line[max(0, k - 2)], line[min(len(line) - 1, k + 3)]
        t = norm(tuple(b[m] - a[m] for m in range(3)))
        up = (up[0], up[1], up[2] + .04)  # carried along, but drawn back upright
        dot = sum(up[m] * t[m] for m in range(3))
        up = norm(tuple(up[m] - dot * t[m] for m in range(3)))
        side = (up[1] * t[2] - up[2] * t[1], up[2] * t[0] - up[0] * t[2], up[0] * t[1] - up[1] * t[0])
        res.append((p, t, up, side, i / n))
    return res


def norm(v):
    n = sqrt(sum(a * a for a in v)) or 1.
    return tuple(a / n for a in v)


def body(act, grow, rough, seed):
    """Tube along the spine; V runs 0..1 from head to tail so the material can dissolve the far end."""
    rows, uvs, seg = [], [], 72
    for p, t, up, side, f in frames(act, 90.):
        r = girth(f) * grow
        row = []
        for j in range(seg + 1):
            a = 2 * math.pi * (j % seg) / seg
            d = tuple(side[m] * cos(a) + up[m] * sin(a) for m in range(3))
            q = r * (1 + rough * (noise(p[0] / 900. + d[0] * 1.3 + seed, p[1] / 900. + d[1] * 1.3, p[2] / 900. + d[2] * 1.3)
                                  + .5 * noise(p[0] / 330. + d[0] * 3 + seed, p[1] / 330. + d[1] * 3, p[2] / 330. + d[2] * 3)))
            row.append(tuple(p[m] + d[m] * q for m in range(3)))
        rows.append(row)
        uvs.append([(j / seg, f) for j in range(seg + 1)])
    return skin(rows, uvs)


# ---------------------------------------------------------------- head
def snout(x, y, z, x0, x1, w0, w1, h0, h1, c0, c1, p=2.7):
    """Tapering muzzle with squarish section, rounded off at x1."""
    t = min(1., max(0., (x - x0) / (x1 - x0)))
    w, h, c = w0 + (w1 - w0) * t, h0 + (h1 - h0) * t, c0 + (c1 - c0) * t
    tip = min(1., max(0., (x - x1 + 38) / 38.))
    k = sqrt(max(.02, 1 - tip * tip))
    w, h = w * k, h * k
    q = ((abs(y) / w) ** p + (abs(z - c) / h) ** p) ** (1 / p)
    return max((q - 1) * min(w, h), x - x1, x0 - x)


def lip(x):
    """Height of the mouth line: hooked at the front, arched over the fangs, drooping at the corner so that it never smiles."""
    return -31 + 7 * sin((x - 30) / 58.) * smooth(0, 60, x) - 8 * smooth(196, 240, x) - 17 * smooth(70, -50, x)


def chisel(d, p, up):
    """Bare stone between the scales: broad flat chips and, near the mouth, folds that follow the lip. up is the height over it."""
    if abs(d) > 12:
        return d
    x, y, z = p
    if up < 34:
        d += .95 * (abs(sin(up * .36 + .8 * noise(x / 26., y / 26., 3))) ** .6 - .6) * smooth(34, 18, up)
    return d + 1.1 * facet(x / 17., y / 10., z / 10.) + .35 * noise(x / 4., y / 4., z / 4.)


def skull(p):
    x, y, z = p
    ay = abs(y)
    q = (x, ay, z)
    d = ell(x + 66, y, z - 24, 112, 74, 66)
    d = smin(d, snout(x, y, z, -30, 252, 60, 37, 56, 31, 14, -8), 30)
    d = smin(d, ell(x - 222, y, z - 13, 34, 36, 22), 14)  # raised nose
    d = smin(d, cap(q, (196, 5, 20), (20, 9, 66), 13, 15), 16)  # bridge
    d = smin(d, cap(q, (92, 30, 34), (24, 60, 62), 9, 15), 8)  # brow, a shelf over the eye
    d = smin(d, cap(q, (24, 60, 62), (-78, 72, 92), 15, 13), 9)
    d = smin(d, cap(q, (92, 44, 0), (4, 68, -4), 9, 15), 12)  # cheekbone
    d = smin(d, cap(q, (4, 68, -4), (-104, 74, 6), 15, 22), 14)
    d = smin(d, cap(q, (238, 26, -22), (60, 46, -20), 11, 12), 8)  # upper lip
    d = max(d, -ell(x - 42, ay - 57, z - 27, 36, 20, 17))  # socket
    d = smin(d, cap(q, (240, 13, 26), (212, 30, 24), 7, 5), 5)  # wing of the nostril
    d = max(d, -chain(q, ((248, 15, 10), (234, 28, 15), (214, 36, 20)), (4.6, 3.4, 1.), 2))
    d = max(d, lip(x) - z)
    return d


def lid(p):
    """Closed eye. The seam between the lids is left open a finger's width."""
    x, y, z = p[0] - 42, abs(p[1]) - 47, p[2] - 27
    d = ell(x, y, z, 32, 20, 17)
    seam = z + 4.5 - .007 * x * x + .05 * x
    if d > -6:
        d -= 1.5 * exp(-((abs(seam) - 3.6) / 2.) ** 2) + .8 * exp(-((seam - 9) / 1.6) ** 2)  # rolled rim and a fold
        d += .5 * abs(sin(sqrt(x * x + 9 * (z - 10) ** 2) / 6.)) + .5 * facet(p[0] / 8., p[1] / 6., p[2] / 5.)
    return max(d, 1.6 - abs(seam)) + .3 * noise(p[0] / 3., p[1] / 3., p[2] / 3.)


def upper(p):
    d = skull(p)
    if d < 40:
        d = chisel(d, p, p[2] - lip(p[0]))
        d = max(d, -(ell(p[0] - 42, abs(p[1]) - 57, p[2] - 27, 34, 18, 15)))
    return min(d, lid(p))


JAW = (-72., -34.)  # hinge
OPEN = math.radians(3.2)


def in_jaw(p):
    x, z = p[0] - JAW[0], p[2] - JAW[1]
    return JAW[0] + x * cos(OPEN) - z * sin(OPEN), p[1], JAW[1] + x * sin(OPEN) + z * cos(OPEN)


def out_jaw(p):
    x, z = p[0] - JAW[0], p[2] - JAW[1]
    return JAW[0] + x * cos(OPEN) + z * sin(OPEN), p[1], JAW[1] - x * sin(OPEN) + z * cos(OPEN)


def lower(p):
    x, y, z = q = in_jaw(p)
    return chisel(mandible(p), q, lip(x) - 5 - z)


def mandible(p):
    x, y, z = in_jaw(p)
    ay = abs(y)
    a = (x, ay, z)
    d = snout(x, y, z, -86, 232, 60, 29, 34, 19, -58, -52)
    d = smin(d, cap(a, (-84, 62, -34), (40, 46, -62), 22, 15), 14)
    d = smin(d, cap(a, (40, 46, -62), (214, 17, -58), 14, 11), 9)
    d = smin(d, ell(x - 196, y, z + 74, 30, 17, 17), 14)  # chin
    d = max(d, z - lip(x) + 5 + 9 * smooth(180, 224, x))
    return max(d, -snout(x, y, z, -70, 214, 44, 18, 40, 24, -20, -20))  # hollow inside the teeth


def head_plates():
    """Where the hide's own scales sit on the head: (position, towards the back, outward, length), all in sculpt units."""
    rnd = random.Random(23)
    res = []

    def shoot(f, x, a, centre):
        dy, dz = cos(a), sin(a)
        t = 150.
        for _ in range(60):
            p = (x, dy * t, centre + dz * t)
            d = f(p)
            if d < .4:
                break
            t -= max(.4, d * .6)
            if t < 4:
                return None
        n = norm(tuple(f(tuple(p[k] + (1.5 if k == m else 0) for k in range(3))) - f(tuple(p[k] - (1.5 if k == m else 0) for k in range(3))) for m in range(3)))
        back = norm((-(1 - n[0] * n[0]), n[0] * n[1], n[0] * n[2]))
        return p, back, n

    for f, x0, a0, a1, centre in ((skull, 206, -.42, math.pi + .42, 8), (mandible, 176, math.pi + .12, 2 * math.pi - .12, -52)):
        x, row = float(x0), 0
        while x > -128:
            size = 21 + 14 * smooth(130, -70, x)
            wide = 62 * (.62 + .38 * smooth(200, 20, x))
            count = max(5, int((a1 - a0) * wide / (size * .60)))
            for i in range(count + 1):
                hit = shoot(f, x + size * rnd.uniform(-.13, .13), a0 + (a1 - a0) * (i + .5 * (row & 1) + rnd.uniform(-.14, .14)) / count, centre)
                if not hit:
                    continue
                p, back, n = hit
                if f is skull and (math.dist((p[0], abs(p[1]), p[2]), (44, 60, 24)) < 35 or p[2] < lip(p[0]) + 11 + size * .3):
                    continue
                if f is mandible and in_jaw(p)[2] > lip(p[0]) - 17:
                    continue
                k = size * rnd.uniform(.86, 1.22)
                res.append((tuple(p[m] - n[m] * .6 for m in range(3)), back, n, k))
            x -= size * .50
            row += 1
    return res


def spikes():
    """Swept-back stone thorns: crown behind the cheeks, chin and jaw line. (from, to, radius)"""
    res = []
    for y0, z0, y1, z1, size in ((66, 84, 104, 128, 118), (80, 52, 142, 72, 140), (84, 18, 156, 14, 128), (80, -14, 140, -46, 112), (66, -44, 104, -92, 96)):
        for side in (-1, 1):
            res.append(((-86, y0 * side, z0), (-86 - size, y1 * side, z1), 15))
    for i in range(6):
        res.append(((-66 + 40 * i, 0, 90 - 9 * i), (-128 + 40 * i, 0, 126 - 13 * i), 11 - i * .8))
    for i in range(4):
        for side in (-1, 1):
            a, b = out_jaw((-40 + 44 * i, (56 - 9 * i) * side, -78)), out_jaw((-84 + 44 * i, (68 - 9 * i) * side, -116 + 6 * i))
            res.append((a, b, 9 - i))
    res.append((out_jaw((196, 0, -84)), out_jaw((160, 0, -132)), 9))
    return res


def thorn(p, a, b, r):
    mid = tuple((a[k] + b[k]) / 2 + (0, 0, -9)[k] for k in range(3))
    return chain(p, (a, mid, b), (r, r * .66, .6), 4)


def crown(p):
    d = min(thorn(p, *s) for s in SPIKES)
    if d < 10:
        d += .9 * facet(p[0] / 26., p[1] / 8., p[2] / 8.) + .45 * noise(p[0] / 14., p[1] / 2.6, p[2] / 2.6)
    return d


SPIKES = spikes()
ANTLER = (((-52, 40, 78), (-104, 60, 128), (-196, 92, 156), (-300, 104, 214), (-372, 92, 300)), (17, 15, 13, 10, 1.4))
TINES = (((-120, 66, 134), (-128, 96, 190), (-170, 118, 236)), (10, 8, 1.2)), (((-214, 95, 160), (-280, 138, 172), (-338, 168, 210)), (9, 7, 1.)), \
        (((-292, 103, 208), (-350, 126, 232), (-402, 130, 262)), (8, 6, 1.))


def antlers(p):
    """Branching stone. The right one broke off long ago."""
    x, y, z = p
    q = (x, abs(y), z)
    d = chain(q, *ANTLER, 5)
    for t in TINES:
        d = smin(d, chain(q, *t, 4), 5)
    if d > 12:
        return d
    ring = x * .8 - z * .6
    d += .45 * sin(ring / 3.4 + 2 * noise(x / 30., y / 30., z / 30.)) + 1. * facet(x / 24., y / 7., z / 9.) + .5 * noise(x / 12., y / 2.8, z / 5.)
    if y < 0:
        d = max(d, -x - 186 + 14 * facet(x / 11., y / 11., z / 11.) + 5 * noise(x / 6., y / 6., z / 6.))
    return d


def teeth():
    rnd = random.Random(17)
    parts = []

    def fang(root, tip, r, bend):
        mid = tuple((root[k] + tip[k]) / 2 + bend[k] for k in range(3))
        parts.append(tube(curve((root, mid, tip), 22), lambda t: r * (1 - t) ** .75 + .12, 14, .14, root[0]))

    for side in (-1, 1):
        for i in range(17):
            x = 238 - 11.2 * i
            w = 27 + 19 * (238 - x) / 180. - 13 * smooth(226, 242, x)
            size = (15, 34, 21, 13, 17, 26, 15, 12, 16, 20, 13, 11, 14, 12, 10, 9, 8)[i] * rnd.uniform(.9, 1.1)
            z = lip(x) + 5
            fang((x - 6 * smooth(200, 238, x), w * side, z + 13 * smooth(180, 222, x)), (x - size * .22, (w - 1.5) * side, z - 5 - size), 2.3 + size * .115, (size * .10, .8 * side, 0))
        for i in range(15):
            x = 221 - 11.8 * i
            w = 18 + 20 * (221 - x) / 170. - 7 * smooth(212, 224, x)
            size = (13, 28, 14, 11, 15, 19, 11, 10, 13, 12, 10, 9, 9, 8, 7)[i] * rnd.uniform(.9, 1.1)
            z = lip(x) - 9
            fang(out_jaw((x, w * side, z)), out_jaw((x - size * .2, (w + 2.5) * side, z + 4 + size)), 2.2 + size * .11, (size * .10, 1. * side, 0))
    return join(*parts)


def head_core():
    """Starlight behind the lids and down the throat."""
    def f(p):
        x, y, z = p
        return min(ell(x - 42, abs(y) - 47, z - 27, 27, 14.5, 12.5), ell(x + 74, y, z - 14, 92, 56, 48), cap(p, (-60, 0, -14), (70, 0, -30), 34, 15))
    return net(f, (-180, -80, -80), (110, 80, 80), 3.)


def whisker_paths():
    res = []
    for side in (-1, 1):
        res.append(((226, 34 * side, -10), (244, 62 * side, -26), (206, 104 * side, -30), (110, 138 * side, 4), (-20, 156 * side, 14), (-170, 200 * side, 52),
                    (-330, 214 * side, 46), (-470, 262 * side, 96)))
        res.append(((206, 34 * side, -20), (204, 56 * side, -52), (150, 80 * side, -92), (50, 90 * side, -96), (-70, 112 * side, -124), (-210, 122 * side, -112)))
    return res


def whiskers():
    """Each one is a few strands of gas drifting around one path."""
    parts = []
    for i, w in enumerate(whisker_paths()):
        for k in range(4):
            path = [tuple(p[m] + (2 + 20 * n / 110.) * noise(n / 21., i * 9 + k * 3, m * 5) * (k > 0) for m in range(3)) for n, p in enumerate(curve(w, 110))]
            r = (3.4, 2.4)[i % 2] * (1. if k == 0 else .5)
            pos, uv, tri = tube(path, lambda t: r * (.45 + .55 * smooth(0, .2, t)) * (1 - t) ** .6 + .2, 12, .2, i * 5. + k)
            parts.append((pos, [(u, (n // 13) / 110.) for n, (u, _) in enumerate(uv)], tri))
    return join(*parts)


def mane():
    """Streams of starlit gas that take the place of hair. Drawn additively, V runs root to tip."""
    rnd = random.Random(71)
    parts = []
    for i in range(74):
        a = rnd.uniform(-.55, math.pi + .55)
        y, z = 66 * cos(a), 20 + 62 * sin(a)
        size, o = rnd.uniform(220, 560), rnd.uniform(0, 99)
        path = []
        for k in range(6):
            t = k / 5.
            wave = 70 * t * noise(t * 2.1, o, 1), 60 * t * noise(t * 2.1, o, 2)
            path.append((-70 - size * t, y * (1 + 1.1 * t) + wave[0], z + (42 * sin(a) + 26) * t + wave[1]))
        w = rnd.uniform(9, 24)
        pos, uv, tri = tube(curve(path, 44), lambda t: w * (.35 + 1.5 * t) * (1 - t) ** .6 + .2, 12, .3, o)
        parts.append((pos, [(u, (n // 13) / 44.) for n, (u, _) in enumerate(uv)], tri))
    return join(*parts)


def box_of(points, r):
    return tuple(min(p[k] for p in points) - r for k in range(3)), tuple(max(p[k] for p in points) + r for k in range(3))


# ---------------------------------------------------------------- hide of the body
def scale(seed):
    """One plate, 420 long and 300 wide. X points to the free tip, Z away from the body."""
    o = seed * 31.

    def f(p):
        x, y, z = p
        w = 150 * smooth(-60, 90, x) * max(0., 1 - max(0., (x - 130) / 290.) ** 2.3) ** .62
        w += 13 * noise(x / 60. + o, 3 if y > 0 else 8, 1) + 6 * facet(x / 34. + o, y / 60., 0)
        side = (abs(y) - w) * .72
        top = 24 - .0012 * y * y + 24 * exp(-(y / 20.) ** 2) * smooth(-10, 120, x) - 14 * smooth(260, 420, x)
        top += 7 * facet(x / 75. + o, y / 60., 2) + 2.5 * noise(x / 19. + o, y / 19., 4) + 1.6 * sin(max(abs(y) / 150., x / 420.) * 40)
        low = -16 - .0012 * y * y + 5 * noise(x / 40. + o, y / 40., 6)
        flat = max(z - top, low - z)
        k = max(0., side + 9), max(0., flat + 9)
        return min(0., max(side, flat) + 9) + sqrt(k[0] ** 2 + k[1] ** 2) - 9
    return net(f, (-60, -175, -70), (440, 175, 75), 4.6)


def spine_thorn():
    """Dorsal thorn, 470 high, leaning to the tail."""
    pts = ((-20, 0, -60), (40, 0, 140), (160, 0, 320), (400, 0, 470))

    def f(p):
        q = (p[0], p[1] * 1.7, p[2])
        d = chain(q, pts, (105, 74, 44, 3), 20) * .8
        return d + 10 * facet(p[0] / 70., p[1] / 45., p[2] / 90.) + 3 * noise(p[0] / 16., p[1] / 16., p[2] / 16.) if d < 40 else d
    return net(f, (-150, -90, -140), (430, 90, 500), 5.)


# ---------------------------------------------------------------- the visitor
def wanderer():
    """A hooded traveller, 1.8 m, seen from behind and small."""
    def f(p):
        x, y, z = p
        low = smooth(110, 0, z)
        x += 15 * low * low  # the hem trails
        ang = math.atan2(y, x)
        fold = (1.5 + 2.6 * low) * sin(ang * 8 + 2.2 * noise(cos(ang) * 1.4, sin(ang) * 1.4, z / 60.)) + 2.4 * noise(x / 13., y / 13., z / 30.)
        r = 20 + 13 * smooth(140, 5, z)
        hem = 9 + 6 * noise(cos(ang) * 2, sin(ang) * 2, 4)
        cloak = max((sqrt((x / .84) ** 2 + (y / 1.12) ** 2) - r - fold) * .7, z - 141, hem - z)
        d = smin(cloak, ell(x, y, z - 137, 17, 27, 13), 10)
        d = smin(d, ell(x + 3, y, z - 152, 16, 17, 14) + 1.2 * noise(x / 7., y / 7., z / 4.), 9)  # cloth bunched at the neck
        d = smin(d, ell(x + 1, y, z - 167, 15, 13.5, 16), 9)
        d = smin(d, cap(p, (-6, 0, 178), (-22, 0, 163), 8, 3), 9)  # tip of the hood
        for side in (-1, 1):
            d = min(d, cap(p, (0, 8 * side, 4), (1, 8 * side, 30), 5.5, 6), cap(p, (0, 8 * side, 4), (13, 9 * side, 3.5), 5, 3.6))
        return min(d, cap(p, (6, 27, 92), (-52, 33, 44), 1.7, 1.5), cap(p, (14, 26, 99), (6, 27, 92), 1.5, 1.7), cap(p, (3, 22, 94), (9, 32, 90), 1.4, 1.4))
    return net(f, (-75, -48, -4), (48, 48, 188), 1.3)


# ---------------------------------------------------------------- the lake
def bed(x, y, fine=True):
    r = math.hypot(x, y)
    h = -46 + 44 * noise(x / 900., y / 900., 1) + 22 * noise(x / 260., y / 260., 2) + 7 * noise(x / 80., y / 80., 3)
    way = smooth(900, 420, abs(y)) if x < 0 else smooth(1150, 620, r)
    h += (-34 - h) * way * .7
    h += 520 * smooth(7400, 10500, r)
    if fine:
        h += 3 * noise(x / 40., y / 40., 4) + 1.2 * noise(x / 17., y / 17., 5)
    return h


NEAR = (-2100, 150, -1050, 1050)


def near_edge(x, y):
    return min(x - NEAR[0], NEAR[1] - x, y - NEAR[2], NEAR[3] - y)


def lake_far():
    return grid(-10500, 12600, -11500, 11500, 75, lambda x, y: bed(x, y, False) - 20 * smooth(5, 90, near_edge(x, y)))


def lake_near():
    def h(x, y):
        z = bed(x, y)
        return z + relief(x, y, z, smooth(0, 60, near_edge(x, y)))
    return grid(*NEAR, 3.2, h)


MESHES = dict(
    SM_DragonSkull=lambda: net(upper, (-195, -104, -66), (262, 104, 122), 1.55),
    SM_DragonJaw=lambda: net(lower, (-120, -96, -160), (250, 96, 10), 1.7),
    SM_DragonCrown=lambda: net(crown, *box_of([q for s in SPIKES for q in s[:2]], 18), 1.7),
    SM_DragonAntlers=lambda: net(antlers, (-415, -190, 50), (-25, 190, 312), 1.8),
    SM_DragonTeeth=teeth, SM_DragonEyes=head_core, SM_DragonGasWhiskers=whiskers, SM_DragonGasMane=mane,
    SM_DragonThorn=spine_thorn, SM_Wanderer=wanderer, SM_LakeBed=lake_far, SM_LakeBedNear=lake_near,
    SM_DragonCore2=lambda: body(2, .90, .03, 1.), SM_DragonCore3=lambda: body(3, .90, .03, 1.),
    SM_DragonGas2A=lambda: body(2, 1.45, .32, 5.), SM_DragonGas2B=lambda: body(2, 2.1, .45, 9.),
    SM_DragonGas3A=lambda: body(3, 1.35, .30, 5.), SM_DragonGas3B=lambda: body(3, 1.9, .45, 9.))
for _i in range(3):
    MESHES['SM_DragonScale%d' % _i] = lambda i=_i: scale(i + 1)
