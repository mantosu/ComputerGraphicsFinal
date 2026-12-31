"""Meshes for our three original boss candidates: the Walker, the Bankbearer and the Weaver.

Plain Python, no Unreal imports. Unreal coordinates (cm, Z up); every boss faces -X, where the camera stands.
A mesh is (positions, uvs, triangles), as in slice_mesh.py.
"""
import math
import random

from slice_mesh import grid, noise, relief, smooth

TAU = 2 * math.pi


# ---------------------------------------------------------------- building blocks
def join(*meshes):
    pos, uv, tri = [], [], []
    for p, u, t in meshes:
        n = len(pos)
        pos += p
        uv += u
        tri += [(a + n, b + n, c + n) for a, b, c in t]
    return pos, uv, tri


def sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def unit(a):
    n = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) or 1.
    return a[0] / n, a[1] / n, a[2] / n


def lerp(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def curve(points, count):
    """Catmull-Rom through the points, evenly spread in parameter."""
    p = [tuple(2 * a - b for a, b in zip(points[0], points[1]))] + list(points)
    p.append(tuple(2 * a - b for a, b in zip(points[-1], points[-2])))
    res = []
    for i in range(count + 1):
        f = i / count * (len(points) - 1)
        k = min(int(f), len(points) - 2)
        t = f - k
        a, b, c, d = p[k:k + 4]
        res.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                               + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(len(b))))
    return res


def skin(rows, uvs, flip=False):
    """Stitch equal rows of points into a sheet."""
    n = len(rows[0])
    tri = []
    for i in range(len(rows) - 1):
        for j in range(n - 1):
            a, b = i * n + j, (i + 1) * n + j
            tri += ((a, b + 1, b), (a, a + 1, b + 1)) if flip else ((a, b, b + 1), (a, b + 1, a + 1))
    return [p for r in rows for p in r], [u for r in uvs for u in r], tri


def tube(path, radius, seg=12, rough=0., seed=0.):
    """Round tube; radius is a function of 0..1 along the path. Ends close when the radius reaches zero."""
    rows, uvs = [], []
    side, run = None, 0.
    for i, p in enumerate(path):
        t = unit(sub(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)]))
        if side is None:
            side = unit(cross(t, (0, 0, 1) if abs(t[2]) < .9 else (0, 1, 0)))
        up = unit(cross(side, t))
        side = cross(t, up)
        if i:
            run += math.dist(p, path[i - 1])
        r = radius(i / (len(path) - 1))
        row = []
        for j in range(seg + 1):
            a = TAU * (j % seg) / seg
            c, s = math.cos(a), math.sin(a)
            d = tuple(side[k] * c + up[k] * s for k in range(3))
            q = r * (1 + rough * noise(p[0] / 23. + d[0] * 1.5 + seed, p[1] / 23. + d[1] * 1.5, p[2] / 23. + d[2] * 1.5))
            row.append(tuple(p[k] + d[k] * q for k in range(3)))
        rows.append(row)
        uvs.append([(j / seg, run / 100.) for j in range(seg + 1)])
    return skin(rows, uvs)


def ribbon(path, across, width, cells=1):
    """Flat band along a path; across gives the direction of its width at 0..1, and width its size."""
    rows, uvs = [], []
    for i, p in enumerate(path):
        t = i / (len(path) - 1)
        d, w = across(t), width(t)
        rows.append([tuple(p[k] + d[k] * w * (j / cells - .5) for k in range(3)) for j in range(cells + 1)])
        uvs.append([(j / cells, t) for j in range(cells + 1)])
    return skin(rows, uvs)


def knots(base, *bumps):
    """Radius of a bone: base(t) plus swellings (where, width, size)."""
    return lambda t: base(t) + sum(s * math.exp(-((t - c) / w) ** 2) for c, w, s in bumps)


# ---------------------------------------------------------------- the Walker (dao xing zhe)
WALKER_HEAD = (-190., 0., 1395.)  # centre of the lantern it carries for a head
ARMS = dict(
    walk=(((-95, -165, 1130), (-150, -262, 760), (-215, -232, 330)), ((-95, 165, 1130), (-60, 268, 770), (-20, 244, 350))),
    reach=(((-95, -165, 1125), (-500, -330, 800), (-985, -250, 262)), ((-95, 165, 1130), (-60, 285, 770), (-90, 250, 340))))


def walker_spine(z):
    """Forward stoop: the higher, the further over the viewer."""
    return -175. * smooth(150, 1250, z) ** 1.4


def walker_robe(pose):
    rnd = random.Random(41)

    def section(ang, z, grow=0.):
        h = min(1., z / 1180.)
        w = 92 + 170 * (1 - h) ** 2.1 + 74 * math.exp(-((z - 1085) / 105.) ** 2)
        w *= 1 - .86 * smooth(1110, 1225, z)
        w += grow
        fold = 1 + (.16 - .1 * h) * math.sin(ang * 13 + 2.4 * noise(math.cos(ang) * 1.3, math.sin(ang) * 1.3, z / 420.)) \
            + .10 * noise(math.cos(ang) * 2.2, math.sin(ang) * 2.2, z / 260. + 5)
        return walker_spine(z) + w * fold * .72 * math.cos(ang), w * fold * 1.12 * math.sin(ang), z

    seg, rows, uvs = 260, [], []
    for i in range(181):
        z = -30 + 1255 * i / 180.
        rows.append([section(TAU * (j % seg) / seg, z) for j in range(seg + 1)])
        uvs.append([(j / seg * 12, z / 100.) for j in range(seg + 1)])
    parts = [skin(rows, uvs, True)]

    # Torn strips over the solid core, each hanging a little further out than the last
    for k in range(190):
        ang, top = rnd.uniform(0, TAU), rnd.choice((1150, 1120, 1040, 860, 640))
        low = rnd.uniform(-30, 60) if rnd.random() < .7 else rnd.uniform(120, 420)
        wide, grow, o = rnd.uniform(24, 62), rnd.uniform(5, 26), rnd.uniform(0, 99)
        path = []
        for i in range(47):
            t = i / 46.
            z = top + (low - top) * t
            a = ang + .16 * noise(t * 2.2, o, 1) * t
            path.append(section(a, z, grow * (.3 + t) + 46 * t * t * noise(t * 2.6, o, 2)))
        parts.append(ribbon(path, lambda t, a=ang, o=o: unit((-math.sin(a) + .5 * noise(t * 3, o, 4), math.cos(a), .12 * noise(t * 4, o, 5))),
                            lambda t, w=wide, o=o: w * (1 - .8 * smooth(.62, 1, t)) * (.8 + .4 * noise(t * 7, o, 3)), 4))

    # Sleeves: strips that hang straight down from the arms
    for shoulder, elbow, wrist in ARMS[pose]:
        line = curve((shoulder, elbow, wrist), 40)
        parts.append(tube(line[:33], lambda t: 47 - 19 * t, 26, .35, 3.))
        for _ in range(46):
            at = rnd.random() ** .8 * .8
            p = line[int(at * 40)]
            drop = rnd.uniform(110, 400) * (1.15 - .5 * at)
            drop = min(drop, p[2] - 25)
            o, a = rnd.uniform(0, 99), rnd.uniform(0, TAU)
            path = [(p[0] + 24 * math.cos(a) + 38 * t / 14. * noise(t / 6., o, 1), p[1] + 24 * math.sin(a) + 38 * t / 14. * noise(t / 6., o, 2),
                     p[2] - drop * t / 14.) for t in range(15)]
            parts.append(ribbon(path, lambda t, a=a, o=o: unit((math.cos(a + 1.3) + .4 * noise(t * 2, o, 6), math.sin(a + 1.3), 0)),
                                lambda t, w=rnd.uniform(16, 40): w * (1 - .75 * smooth(.5, 1, t)), 3))
    return join(*parts)


def hand(wrist, towards, curl, side):
    """Four long fingers and a thumb. towards is the direction of the palm, curl how far the tips bend down."""
    f = unit(towards)
    s = unit(cross(f, (0, 0, 1))) if abs(f[2]) < .95 else (0., 1., 0.)
    n = cross(s, f)
    parts = []

    def at(a, b, c):
        return tuple(wrist[k] + f[k] * a + s[k] * b + n[k] * c for k in range(3))

    parts.append(tube([at(a, 0, 0) for a in range(-35, 63, 7)], knots(lambda t: 4 + 20 * smooth(0, .7, t), (.4, .15, 4)), 14, .2, 5.))
    for i, (spread, size) in enumerate(((-24, .86), (-8, 1.), (8, .96), (24, .8))):
        pts = [at(38, spread * .7, 0), at(74, spread, 5), at(74 + 66 * size, spread * 1.5, 11 - curl * 12),
               at(74 + 118 * size, spread * 1.8, 2 - curl * 52), at(74 + 160 * size, spread * 1.9, -curl * 108 - 8)]
        parts.append(tube(curve(pts, 34), knots(lambda t: 9.4 * (1 - t) ** .55 + .2, (.26, .05, 3.6), (.52, .05, 3.), (.76, .05, 2.2)), 10,
                          .12, i * 7.))
    pts = [at(14, side * 12, 0), at(44, side * 44, -8), at(82, side * 66, -16 - curl * 16), at(112, side * 70, -26 - curl * 40)]
    parts.append(tube(curve(pts, 24), knots(lambda t: 9.5 * (1 - t) ** .5 + .2, (.4, .06, 3.4), (.72, .05, 2.6)), 10, .12, 50.))
    return join(*parts)


def walker_bone(pose):
    parts = []
    for i, (shoulder, elbow, wrist) in enumerate(ARMS[pose]):
        line = curve((shoulder, elbow, wrist), 60)
        parts.append(tube(line, knots(lambda t: 25 - 9 * t, (.5, .05, 9), (.97, .05, 6)), 18, .25, i * 11.))
        if pose == 'reach' and i == 0:
            parts.append(hand(wrist, (-.62, .05, -.78), .15, 1))
        else:
            parts.append(hand(wrist, (-.22, 0, -1), .25, 1 if i == 0 else -1))
    hx, hy, hz = WALKER_HEAD
    # Neck, a crook from which the lantern hangs, then the cage itself
    parts.append(tube(curve(((-120, 0, 1150), (-125, 0, 1235), (-20, 0, 1400), (-40, 0, 1600), (hx + 10, 0, 1655), (hx, 0, 1572)), 60),
                      lambda t: 21 - 13 * t, 16, .3, 9.))

    def ring(z, r, thick):
        return tube([(hx + r * math.cos(TAU * i / 60), hy + r * math.sin(TAU * i / 60), hz + z) for i in range(61)],
                    lambda t: thick, 10, .15, z)

    def ribs(a):
        c, s = math.cos(a), math.sin(a)
        pts = [(hx + r * c, hy + r * s, hz + z) for r, z in ((13, 172), (44, 138), (88, 62), (92, -12), (66, -92), (46, -122))]
        return tube(curve(pts, 40), knots(lambda t: 5.2, (.45, .08, 1.8), (0, .05, 2.5), (1, .05, 2.5)), 10, .25, a * 5)

    parts += [ribs(TAU * (i + .5) / 11) for i in range(11)]
    parts += [ring(138, 45, 6), ring(-122, 47, 8.5), ring(-134, 34, 6), ring(172, 14, 8)]
    return join(*parts)


def walker_flame():
    """Solid tongue of cold fire, so that it also shows up in ray-traced reflections."""
    hx, hy, hz = WALKER_HEAD
    rows, uvs = [], []
    for i in range(71):
        t = i / 70.
        r = 41 * (math.sin(math.pi * min(1, t * 1.02) ** .62)) ** .9 * (1 - .35 * t)
        ox, oy = 17 * noise(t * 2.3, 4) * t, 17 * noise(t * 2.3, 14) * t
        rows.append([(hx + ox + r * (1 + .24 * noise(math.cos(a) * 1.4, math.sin(a) * 1.4, t * 4)) * math.cos(a),
                      hy + oy + r * (1 + .24 * noise(math.cos(a) * 1.4, math.sin(a) * 1.4, t * 4)) * math.sin(a),
                      hz - 104 + 205 * t) for a in (TAU * (j % 40) / 40 for j in range(41))])
        uvs.append([(j / 40., t) for j in range(41)])
    return skin(rows, uvs, True)


def walker_tassel():
    """Vermilion cords under the lantern: the only colour on it."""
    rnd = random.Random(8)
    hx, hy, hz = WALKER_HEAD
    parts = []
    for i in range(9):
        a, o = TAU * i / 9 + rnd.uniform(-.25, .25), rnd.uniform(0, 99)
        size = rnd.uniform(260, 620)
        path = [(hx + (40 + 14 * t) * math.cos(a) + 30 * t * noise(t * 2, o, 1), hy + (40 + 14 * t) * math.sin(a) + 30 * t * noise(t * 2, o, 2),
                 hz - 128 - size * t) for t in (k / 24. for k in range(25))]
        parts.append(tube(path, lambda t: 3.2 * (1 - .6 * t) + 3.2 * math.exp(-((t - .82) / .03) ** 2), 7))
    return join(*parts)


def walker_film():
    """Sheets of water still running off the body once it has climbed out."""
    rnd = random.Random(77)
    parts = []
    for shoulder, elbow, wrist in ARMS['reach']:
        line = curve((shoulder, elbow, wrist), 48)
        for lane in range(4):
            a, b = sorted((rnd.randrange(0, 40), rnd.randrange(10, 49)))
            b = max(b, a + 12)
            rows, uvs = [], []
            for i in range(a, min(b, 48) + 1):
                p, o = line[i], lane * 9.
                drop = min(p[2] - 4, 330 + 260 * noise(i / 7., o, 3) + 120 * noise(i / 2.5, o, 4))
                rows.append([(p[0] + (lane - 1.5) * 13 + 34 * t * noise(i / 6., t * 2 + o, 1),
                              p[1] + (lane - 1.5) * 9 + 34 * t * noise(i / 6., t * 2 + o, 2), p[2] - 18 - drop * t) for t in (k / 30. for k in range(31))])
                uvs.append([((i - a) / max(1, min(b, 48) - a), k / 30.) for k in range(31)])
            parts.append(skin(rows, uvs))
    # Curtains round the robe, open at the back
    for lane, (r, z0) in enumerate(((1.16, 1030), (1.34, 800), (1.55, 560))):
        rows, uvs = [], []
        for i in range(121):
            ang = math.pi * (.42 + 1.16 * i / 120.)
            row = []
            for k in range(41):
                z = z0 * (1 - k / 40.) + 2
                w = (92 + 170 * (1 - z / 1180.) ** 2.1) * r * (1 + .10 * math.sin(ang * 21 + 3 * noise(ang * 2, z / 300., lane)) + .1 * noise(ang * 3, z / 200., lane + 5))
                row.append((walker_spine(z) + w * .78 * math.cos(ang), w * 1.12 * math.sin(ang), z))
            rows.append(row)
            uvs.append([(i / 120., k / 40.) for k in range(41)])
        parts.append(skin(rows, uvs))
    return join(*parts)


# ---------------------------------------------------------------- the Bankbearer (tuo he)
#           x      y     z   half width, half height
SPINE = ((-425, -90, 300, 2, 2), (-400, -88, 303, 130, 60), (-240, -70, 330, 330, 130), (60, -20, 390, 470, 205), (480, 50, 420, 390, 225), (950, 130, 400, 440, 300),
         (1600, 210, 410, 680, 430), (2300, 190, 410, 760, 480), (3000, 20, 340, 620, 410), (3600, -230, 240, 380, 280),
         (4300, -480, 110, 230, 190), (5200, -560, 0, 120, 110), (6100, -380, -110, 20, 20))
LEGS = (((1250, -300, 330), (1010, -860, 330), (850, -1010, 130), (790, -1040, -50)), ((1330, 560, 330), (1170, 1080, 340), (990, 1250, 135), (920, 1290, -50)),
        ((2900, -480, 280), (3040, -1010, 300), (2830, -1190, 120), (2750, -1230, -60)), ((3000, 480, 280), (3240, 960, 300), (3110, 1140, 120), (3050, 1170, -60)))
EYE_X = -10


def cells(x, y, z):
    """Worley noise: distance from the point to the border between its two nearest stones, 0..~1, and a stone id."""
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    a = b = 9.
    who = 0
    for i in (xi - 1, xi, xi + 1):
        for j in (yi - 1, yi, yi + 1):
            for k in (zi - 1, zi, zi + 1):
                h = (i * 73856093 ^ j * 19349663 ^ k * 83492791) * 2654435761 & 0xffffffff
                dx = i + (h & 1023) / 1023. - x
                dy = j + (h >> 10 & 1023) / 1023. - y
                dz = k + (h >> 20 & 1023) / 1023. - z
                d = dx * dx + dy * dy + dz * dz
                if d < a:
                    a, b, who = d, a, h
                elif d < b:
                    b = d
    return math.sqrt(b) - math.sqrt(a), (who >> 5 & 255) / 255.


def cobble(p, n, amount=1.):
    """Push a skin point out into packed river stones. Returns the point and how deep in a crack it lies."""
    wx, wy, wz = (p[k] + 26 * noise(p[0] / 90., p[1] / 90., p[2] / 90. + 9 * k) for k in range(3))
    e, who = cells(wx / 175., wy / 175., wz / 150.)
    f, _ = cells(wx / 52. + 40, wy / 52., wz / 46.)
    big, small = smooth(0, .34, e), smooth(0, .4, f)
    out = amount * (62 * (big - .6) * (.6 + .7 * who) + 13 * (small - .5) + 7 * noise(p[0] / 19., p[1] / 19., p[2] / 19.))
    return tuple(p[k] + n[k] * out for k in range(3)), (1 - smooth(.015, .13, e)) * amount


def bearer_ring(f):
    """Centre, half width and half height of the body at 0 (nose) .. 1 (tail tip)."""
    return curve(SPINE, 440)[min(440, int(f * 440))]


def bearer_body():
    line = curve(SPINE, 440)
    seg, rows, uvs = 420, [], []
    for i, (x, y, z, w, h) in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(440, i + 1)]
        t = unit((b[0] - a[0], b[1] - a[1], 0))
        w, h = max(w, 2.), max(h, 2.)
        head = 1 - smooth(250, 600, x)
        row, uv = [], []
        for j in range(seg + 1):
            ang = TAU * (j % seg) / seg
            c, s = math.cos(ang), math.sin(ang)
            q = (abs(c) ** 2.5 + abs(s) ** 2.5) ** -.4  # flatter than an ellipse
            # Broad mouth: a groove all round the front of the head, lower lip tucked in
            lip = math.exp(-((s + .16 + .1 * smooth(0, -300, x)) / .06) ** 2) * head * smooth(-400, -330, x) * smooth(320, 180, x)
            brow = .16 * math.exp(-((s - .7) / .2) ** 2) * math.exp(-((x - EYE_X - 20) / 90.) ** 2)
            q *= 1 - .17 * lip + brow - .1 * head * smooth(-.15, -.5, s)
            p = (x - t[1] * c * w * q, y + t[0] * c * w * q, z + s * h * q)
            n = unit((-t[1] * c / w, t[0] * c / w, s / h))
            p, crack = cobble(p, n, min(1., w / 260.) * (1 - .55 * head) * (1 - .8 * lip))
            row.append(p)
            uv.append((max(crack, .5 * lip), .5 + .5 * n[2]))  # below .6 the crack is dark but does not glow
        rows.append(row)
        uvs.append(uv)
    parts = [skin(rows, uvs, True)]
    for at, look in eye_sockets():  # heavy stone lids
        s = unit(cross(look, (0, 0, 1)))
        n = cross(s, look)
        ring = [tuple(at[k] + 57 * (s[k] * math.cos(a) + n[k] * .8 * math.sin(a)) - 8 * look[k] for k in range(3)) for a in (TAU * i / 60 for i in range(61))]
        pos, uv, tri = tube(ring, lambda t: 25, 22, .5, at[1])
        parts.append((pos, [(0., .5)] * len(pos), tri))
    return join(*parts)


def bearer_leg(i):
    pts = LEGS[i]
    line = curve(pts, 150)
    radius = knots(lambda t: 205 - 90 * t, (.36, .1, 26), (.97, .1, 40))
    pos, uv, tri = tube(line, radius, 150)
    side = 1 if pts[0][1] > 0 else -1
    toes = []
    fx, fy, _ = pts[-1]
    for k in range(4):
        a = math.pi + side * (-.9 + .5 * k)
        d = (math.cos(a), math.sin(a))
        toes.append(tube([(fx + d[0] * s, fy + d[1] * s, 62 - 34 * (s / 330.) ** 2) for s in range(40, 331, 6)],
                         lambda t: 66 * (1 - t ** 5) ** .5 + .5, 60))
    pos, uv, tri = join((pos, uv, tri), *toes)
    done = {}
    res, val = [], []
    normals = [[0., 0., 0.] for _ in pos]
    for a, b, c in tri:
        n = cross(sub(pos[b], pos[a]), sub(pos[c], pos[a]))
        for v in (a, b, c):
            for k in range(3):
                normals[v][k] += n[k]
    for p, n in zip(pos, normals):
        key = round(p[0], 1), round(p[1], 1), round(p[2], 1)
        if key not in done:
            done[key] = cobble(p, unit(n), .72)
        q, crack = done[key]
        res.append(q)
        val.append((crack, .5))
    return res, val, tri


def eye_sockets():
    """Position and direction of the two eyes, set wide on the brow."""
    x, y, z, w, h = min(curve(SPINE, 440), key=lambda p: abs(p[0] - EYE_X))
    return [((x - 45, y + side * w * .74, z + h * .86), unit((-1., side * .55, .10))) for side in (-1, 1)]


def bearer_eyes():
    return join(*(eye(at, look, 56, 30, .5) for at, look in eye_sockets()))


# ---------------------------------------------------------------- the Weaver (zhi ye)
CORE = (2500., 0., 1240.)  # tip of the spindle that hangs from the net


def eye(at, look, size, seg=20, bulge=.45):
    """Domed disc looking along look. UV runs -1..1 across it, so the material can draw iris and lids."""
    s = unit(cross(look, (0, 0, 1))) if abs(look[2]) < .97 else (0., 1., 0.)
    n = cross(s, look)
    rows, uvs = [], []
    for i in range(9):
        r = i / 8.
        row, uv = [], []
        for j in range(seg + 1):
            a = TAU * (j % seg) / seg
            u, v = r * math.cos(a), r * math.sin(a)
            row.append(tuple(at[k] + size * (s[k] * u + n[k] * v + look[k] * bulge * (1 - r * r)) for k in range(3)))
            uv.append((u, v))
        rows.append(row)
        uvs.append(uv)
    return skin(rows, uvs)


def net_z(x, y):
    """Height of the net: high at the rim, pulled down to the spindle in the middle."""
    d = math.hypot(x - CORE[0], y)
    return 2850 - 1050 * math.exp(-d / 420.) - 330 * math.exp(-(d / 1500.) ** 2) + 230 * noise(x / 900., y / 900., 3) \
        + 60 * noise(x / 260., y / 260., 4)


def net_point(ang, d):
    a = ang + .09 * noise(math.cos(ang) * 3, math.sin(ang) * 3, d / 700.)
    d *= 1 + .1 * noise(math.cos(ang) * 4, math.sin(ang) * 4, 7)
    x, y = CORE[0] + d * math.cos(a), d * math.sin(a)
    return x, y, net_z(x, y)


SPOKES = 62
RINGS = [90 * 1.135 ** k for k in range(31)]  # out to about 40 m


def weaver_net():
    rnd = random.Random(19)
    parts = []
    for i in range(SPOKES):
        ang = TAU * i / SPOKES
        first = 0 if i % 2 == 0 else 5
        path = [net_point(ang, d) for d in [40 + (RINGS[-1] * 1.12 - 40) * (k / 110.) ** 1.7 for k in range(first * 5, 111)]]
        parts.append(tube(path, lambda t, w=rnd.uniform(9, 24): w * (1.3 - .5 * t), 8, .5, i))
    for k, d in enumerate(RINGS):
        for i in range(SPOKES):
            if rnd.random() < .13 + .1 * (k > 22):
                continue  # torn
            a, b = TAU * i / SPOKES, TAU * (i + 1) / SPOKES
            p, q = net_point(a, d), net_point(b, d * (1.135 if rnd.random() < .12 else 1))
            sag = math.dist(p, q) * rnd.uniform(.05, .2)
            path = [tuple(v - (4 * t * (1 - t) * sag if c == 2 else 0) for c, v in enumerate(lerp(p, q, t))) for t in (j / 10. for j in range(11))]
            w = rnd.uniform(3.5, 10.)
            parts.append(tube(path, lambda t: w * (1 + .8 * (2 * t - 1) ** 4), 6, .3, i))
    # Black skin between the strands, frayed by the material
    rows, uvs = [], []
    for i in range(181):
        ang = TAU * (i % 180) / 180
        row = [net_point(ang, 45 + (RINGS[-1] * 1.1 - 45) * (k / 90.) ** 1.5) for k in range(91)]
        rows.append([(x, y, z + 6) for x, y, z in row])
        uvs.append([(3., k / 90.) for k in range(91)])  # u = 3 marks the membrane
    return join(skin(rows, uvs), *parts)


def weaver_core():
    """Spindle of wound strands: the only solid body it has. Its lower end opens around the largest eye."""
    rnd = random.Random(29)
    cx, cy, cz = CORE
    top = net_z(cx, 0) + 60

    def radius(t):  # 0 at the bottom opening
        return 128 * math.sin(math.pi * (.2 + .8 * t)) ** .8 * (1 - .35 * t) + 34 * t

    parts = []
    rows, uvs = [], []
    for i in range(61):
        t = i / 60.
        rows.append([(cx + radius(t) * .9 * math.cos(TAU * (j % 60) / 60), cy + radius(t) * .9 * math.sin(TAU * (j % 60) / 60), cz + (top - cz) * t)
                     for j in range(61)])
        uvs.append([(j / 60., t * 6) for j in range(61)])
    parts.append(skin(rows, uvs, True))
    for i in range(170):
        a, turn, o = rnd.uniform(0, TAU), rnd.choice((-1, 1)) * rnd.uniform(1.5, 5.5), rnd.uniform(0, 99)
        t0, t1 = rnd.uniform(0, .35), rnd.uniform(.6, 1.)
        path = []
        for k in range(71):
            t = t0 + (t1 - t0) * k / 70.
            r = radius(t) * (1 + .1 * noise(t * 6, o, 1)) + rnd.uniform(-1, 1)
            path.append((cx + r * math.cos(a + turn * t), cy + r * math.sin(a + turn * t), cz + (top - cz) * t))
        w = rnd.uniform(3, 9)
        parts.append(tube(path, lambda t: w * (1 - (2 * t - 1) ** 8) + .3, 7, .3, o))
    return join(*parts)


WATCHER = (-420., 0., 170.)  # every eye is turned to where the visitor stands


def weaver_eyes():
    rnd = random.Random(53)
    parts = []
    for k, d in enumerate(RINGS):
        if k < 3:
            continue
        for i in range(SPOKES):
            if rnd.random() > .3:
                continue
            p = net_point(TAU * i / SPOKES, d)
            p = p[0], p[1], p[2] - 14
            size = 9 + 46 * rnd.random() ** 3.2 * smooth(1, 14, k) + 5 * k / 30.
            look = unit(lerp(unit(sub(WATCHER, p)), (0, 0, -1), .25))
            parts.append(eye(p, look, size, 14))
    return join(*parts)


def weaver_heart():
    cx, cy, cz = CORE
    at = (cx - 34, cy, cz + 24)
    return eye(at, unit(lerp(unit(sub(WATCHER, at)), (0, 0, -1), .3)), 98, 48, .6)


def weaver_threads():
    """Hanging filaments, crowded round the spindle. Translucent, many layers deep on purpose."""
    rnd = random.Random(61)
    parts = []
    for i in range(620):
        ang = rnd.uniform(0, TAU)
        d = 90 + 2100 * rnd.random() ** 1.7
        x, y, z = net_point(ang, d)
        near = math.exp(-d / 700.)
        low = rnd.uniform(-10, 260) if rnd.random() < .25 + .45 * near else rnd.uniform(500, 2100)
        low = min(low, z - 150)
        pull, o = .55 * near * rnd.random(), rnd.uniform(0, 99)
        path = []
        for k in range(29):
            t = k / 28.
            s = pull * math.sin(math.pi * t)
            path.append((x + (CORE[0] - x) * s + 30 * t * noise(t * 2, o, 1), y + (CORE[1] - y) * s + 30 * t * noise(t * 2, o, 2), z + (low - z) * t))
        a = rnd.uniform(-.7, .7)
        w = rnd.uniform(1.6, 4.) if rnd.random() < .97 else rnd.uniform(6, 11)
        parts.append(ribbon(path, lambda t: (math.sin(a), math.cos(a), 0.), lambda t: w * (1 - .5 * t)))
    return join(*parts)


# ---------------------------------------------------------------- the shore the visitor stands on
def shore_height(x, y, fine=True):
    """Land for negative x, falling into deep water in front of the viewer."""
    d = -x + 150 * noise(y / 520., 3.3, x / 900.) + 60 * noise(x / 170., y / 170., 12)
    if d < 0:
        h = -420 * smooth(0, -1500, d) - 40 * smooth(0, -200, d)
    else:
        h = 34 * smooth(0, 260, d) + 90 * smooth(250, 1700, d) + 700 * smooth(2200, 5200, d)
    land = smooth(-150, 400, d)
    h += (8 + 18 * land) * noise(x / 420., y / 420., 1) + (3 + 6 * land) * noise(x / 130., y / 130., 2)
    if fine:
        h += 3.2 * noise(x / 46., y / 46., 4) + 1.3 * noise(x / 19., y / 19., 5)
    return h


FINE = (-900, 260, -1000, 1000)


def fine_edge(x, y):
    return min(x - FINE[0], FINE[1] - x, y - FINE[2], FINE[3] - y)


def shore_far():
    return grid(-5200, 1600, -6500, 6500, 40, lambda x, y: shore_height(x, y, False) - 16 * smooth(5, 60, fine_edge(x, y)))


def shore_near():
    def h(x, y):
        z = shore_height(x, y)
        return z + relief(x, y, z, smooth(0, 60, fine_edge(x, y)))
    return grid(*FINE, 2.5, h)


MESHES = dict(
    SM_BossWalker_RobeA=lambda: walker_robe('walk'), SM_BossWalker_RobeB=lambda: walker_robe('reach'),
    SM_BossWalker_BoneA=lambda: walker_bone('walk'), SM_BossWalker_BoneB=lambda: walker_bone('reach'),
    SM_BossWalker_Flame=walker_flame, SM_BossWalker_Tassel=walker_tassel, SM_BossWalker_Film=walker_film,
    SM_BossBearer_Body=bearer_body, SM_BossBearer_Eyes=bearer_eyes,
    SM_BossWeaver_Net=weaver_net, SM_BossWeaver_Core=weaver_core, SM_BossWeaver_Eyes=weaver_eyes,
    SM_BossWeaver_Heart=weaver_heart, SM_BossWeaver_Threads=weaver_threads,
    SM_BossShoreFar=shore_far, SM_BossShoreNear=shore_near)
for _i in range(4):
    MESHES['SM_BossBearer_Leg%d' % _i] = lambda i=_i: bearer_leg(i)
