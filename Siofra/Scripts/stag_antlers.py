"""The antlers of the Ancestor Spirit and the small horns on its neck, in place of the red deer antlers Shadow Stag came with.

Used by stag_rig.py; same axes and units (cm, x to the animal's left, y to its tail, z up). To look at them without Unreal:
python -E -P stag_antlers.py    draws Saved/Stag/antlers.png

The two sides are traced one by one from the front view in Saved/DeerRef/ref_l8odla_7Ej0.jpg: (u, v) are pixels of its four times enlarged
cut-out Saved/Stag/ref_antlers_a.png. How far each branch comes forward or goes back cannot be read off that picture and is a guess.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stag_look as sl  # noqa: E402

CELL = .36          # cm, the grid the shape is cut out of
BIG = 1.22          # how much larger than when the shoulders were still lower
PX = .112 * BIG     # cm per pixel of the traced picture: makes them 1.2 times as wide as the hump is high
MIDDLE, BROW = 665., 780.  # the pixel that lies on the top of the skull
TOP = 157.          # cm, its height here

# name: (parent, the pixel where it leaves the parent), [(u, v, y in cm)], (thickness at the start, at the end: radius in cm), twigs at its end
SKULL = None
TRACED = {
    # the animal's left, right in the picture
    'L': (SKULL, [(715, 834, -61), (752, 777, -60), (800, 762, -58), (930, 745, -52), (1010, 715, -47), (1090, 655, -42), (1170, 610, -38), (1240, 560, -35),
                  (1290, 470, -34), (1300, 400, -37), (1280, 320, -43), (1285, 250, -50), (1300, 180, -56), (1320, 115, -60)], (3.3, .75), 6),
    'La': (('L', 1085, 655), [(1070, 570, -47), (1050, 500, -53), (1048, 440, -58)], (2.3, 2.0), 0),
    'La1': (('La', 1048, 440), [(1010, 390, -63), (998, 320, -67), (1010, 270, -69), (1040, 220, -68), (1052, 170, -64), (1035, 125, -60)], (1.7, .5), 0),
    'La1a': (('La1', 998, 320), [(960, 305, -72), (932, 278, -77)], (.95, .5), 5),
    'La1b': (('La1', 1005, 280), [(998, 220, -75), (1000, 160, -79)], (.95, .4), 0),
    'La2': (('La', 1048, 440), [(1090, 395, -57), (1112, 330, -54), (1138, 262, -50), (1130, 200, -47), (1092, 158, -46), (1062, 105, -48)], (1.9, .55), 0),
    'La2a': (('La2', 1110, 170), [(1085, 175, -42), (1045, 140, -37), (1030, 118, -36)], (.9, .4), 0),
    'Lb': (('La', 1076, 595), [(1105, 560, -38), (1118, 500, -33), (1112, 460, -30)], (1.2, .5), 3),
    'Lc': (('L', 1212, 580), [(1215, 510, -30), (1190, 430, -26), (1160, 378, -24), (1118, 358, -26)], (1.5, .5), 0),
    'Lc1': (('Lc', 1190, 430), [(1218, 395, -19), (1224, 355, -14)], (.8, .4), 3),
    'Ld': (('L', 1280, 315), [(1235, 292, -45), (1195, 300, -45), (1163, 248, -47)], (1.25, .5), 0),
    'Ld1': (('Ld', 1235, 292), [(1233, 240, -42)], (.75, .4), 0),
    'Le': (('L', 1302, 440), [(1325, 448, -30), (1342, 452, -25)], (.8, .45), 4),
    'Lf': (('L', 960, 735), [(950, 660, -66), (962, 605, -75), (1000, 560, -82)], (1.35, .45), 4),
    'Lg': (('L', 905, 750), [(890, 660, -60), (888, 590, -58), (905, 535, -61)], (1.15, .45), 2),
    'Lh': (('L', 1240, 560), [(1252, 520, -21), (1235, 460, -9), (1205, 415, -2)], (1.5, .5), 4),
    # its right, which is not the same
    'R': (SKULL, [(615, 834, -61), (578, 777, -60), (535, 762, -58), (400, 742, -52), (330, 705, -47), (270, 660, -42), (232, 590, -37), (210, 520, -34),
                  (204, 440, -36), (240, 398, -43), (268, 378, -51)], (3.3, .8), 0),
    'Ra': (('R', 208, 510), [(165, 470, -28), (122, 445, -22)], (1.3, .55), 6),
    'Rb': (('R', 245, 395), [(238, 340, -50), (208, 318, -54), (172, 328, -57)], (.95, .4), 3),
    'R2': (('R', 425, 748), [(418, 650, -61), (408, 560, -67), (398, 490, -71), (345, 432, -69), (302, 385, -64), (298, 320, -58), (338, 250, -54), (380, 203, -52)], (2.5, 1.3), 0),
    'R2h': (('R2', 380, 203), [(402, 270, -56), (440, 335, -61), (480, 395, -66), (500, 440, -71)], (1.2, .5), 3),
    'R2t': (('R2', 355, 228), [(332, 185, -47), (318, 140, -42)], (1., .5), 5),
    'R2k': (('R2h', 440, 335), [(470, 300, -66), (478, 265, -70), (450, 236, -73)], (.85, .4), 0),
    'R2m': (('R2k', 474, 282), [(500, 262, -74)], (.6, .4), 4),
    'R2b': (('R2', 410, 580), [(375, 570, -61), (350, 535, -57)], (.8, .4), 2),
    'R3': (SKULL, [(628, 800, -67), (614, 700, -79), (590, 620, -85), (550, 520, -83), (515, 475, -79), (468, 448, -75)], (1.3, .5), 4),
    'R4': (('R', 290, 678), [(285, 580, -34), (300, 520, -30), (338, 485, -28)], (1.1, .45), 0),
    'R5': (('R', 250, 625), [(238, 560, -20), (262, 500, -8), (300, 455, -2)], (1.5, .5), 4),
    'R6': (('R', 480, 755), [(478, 735, -68), (505, 712, -78), (548, 708, -85)], (.95, .4), 3),
}
# The small horns: (x, y) of the root, how long, how far it leans to the side and back, whether it forks
CREST = [(-3, -56, 27, -.16, .05, 1), (4, -54, 32, .10, .10, 1), (-8, -52, 24, -.34, .1, 1), (0, -50, 36, -.03, .15, 1), (9, -50, 26, .36, .1, 1), (-5, -46, 33, -.20, .2, 1),
         (5, -45, 30, .20, .25, 1), (-11, -45, 20, -.62, .2, 0), (12, -43, 21, .66, .2, 1), (0, -41, 29, .04, .35, 1), (-6, -38, 22, -.26, .45, 0), (5, -36, 21, .22, .5, 1), (-10, -36, 14, -.6, .4, 1), (0, -30, 19, -.05, .6, 1), (11, -32, 15, .62, .5, 1), (-6, -25, 15, -.3, .7, 0), (6, -23, 14, .3, .7, 1),
         (-12, -22, 13, -.7, .5, 0), (13, -18, 12, .75, .6, 0), (0, -16, 13, .0, .8, 0),
         # on the shoulders
         (19, -30, 26, .55, .1, 1), (-19, -31, 28, -.55, .1, 1), (27, -20, 21, .75, .2, 1), (-28, -18, 23, -.75, .2, 1), (12, -27, 27, .25, .0, 1), (-11, -26, 25, -.3, .05, 1),
         (3, -21, 30, .08, .1, 1), (-4, -12, 24, -.12, .3, 1), (9, -9, 20, .3, .45, 1), (-13, -8, 19, -.4, .4, 1), (0, -1, 16, .1, .6, 0), (20, -10, 18, .6, .4, 0), (-22, -5, 15, -.6, .5, 0)]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- branches
class Branch:
    """A bent line with a thickness and a light at every .5 cm of it."""
    def __init__(self, points, thick, light, rng, gnarl=1.):
        p = np.asarray(points, float)
        ghost = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
        line = []
        for a, b, c, d in zip(ghost, ghost[1:], ghost[2:], ghost[3:]):  # Catmull-Rom
            t = np.linspace(0, 1, 24, endpoint=False)[:, None]
            line.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
        line = np.vstack(line + [p[-1:]])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        self.long = s[-1]
        self.s = np.linspace(0, s[-1], max(4, int(s[-1] / .5)))
        line = np.stack([np.interp(self.s, s, line[:, k]) for k in range(3)], 1)
        u = self.s / self.long
        # Nothing on it is straight: slow bends and quick ones, none at the root
        for wave, size in ((17., .75), (7.5, .30)):
            line += gnarl * size * np.minimum(1, self.s / 5)[:, None] * np.sin(self.s[:, None] / wave * 2 * np.pi + rng.uniform(0, 6.3, 3))
        r = thick[0] + (thick[1] - thick[0]) * u ** .85
        r = r * (1 + .10 * np.sin(self.s / 4.7 + rng.uniform(0, 6)) + .07 * np.sin(self.s / 1.9 + rng.uniform(0, 6)))
        self.r = np.maximum(r * np.sqrt(np.clip((1.02 - u) * self.long / (3.2 * thick[1]), .06, 1)), .24)  # comes to a point
        self.p, self.light = line, light[0] + (light[1] - light[0]) * u ** 1.1
        t = unit(np.gradient(line, axis=0))
        side = np.empty_like(t)
        side[0] = unit(np.cross(t[0], (.3, .9, .2)))
        for k in range(1, len(t)):
            side[k] = unit(side[k - 1] - (side[k - 1] @ t[k]) * t[k])
        self.t, self.side, self.up = t, side, np.cross(t, side)
        self.own = 0


def twigs(b, count, rng, res):
    for k in range(count):
        way = unit(b.t[-3] * rng.uniform(.4, 1.1) + unit(rng.normal(0, 1, 3)) * .95 + (0, 0, .15))
        n = rng.uniform(4.5, 9.5)
        at = b.p[-1 - rng.integers(1, 8)]
        bent = unit(way + .55 * rng.normal(0, 1, 3))
        res.append(Branch([at, at + way * n * .5, at + way * n * .5 + bent * n * .5], (.48, .27), (b.light[-1] * .9, 1.), rng, .4))


def knobs(b, rng, res):
    """Short stumps here and there, where a branch once was."""
    at = rng.uniform(6, 12)
    while at < b.long - 5:
        k = int(at / b.long * (len(b.s) - 1))
        a = rng.uniform(0, 2 * np.pi)
        out = unit(np.cos(a) * b.side[k] + np.sin(a) * b.up[k] + .5 * b.t[k] + (0, 0, .35))
        n = b.r[k] + rng.uniform(1.2, 4.6)
        res.append(Branch([b.p[k], b.p[k] + out * n * .6, b.p[k] + out * n + (0, 0, n * .16)], (b.r[k] * .52, .32), (b.light[k], min(1, b.light[k] + .35)), rng, .15))
        at += rng.uniform(9, 19)


def antlers(rng):
    named, res = {}, []
    for name, (root, trace, thick, ends) in TRACED.items():
        pts = [((u - MIDDLE) * PX, (y + 61) * BIG - 61, TOP + (BROW - v) * PX) for u, v, y in trace]
        thick, first = [k * 1.12 for k in thick], .10
        if root:
            up = named[root[0]]
            k = np.argmin(np.hypot(up.p[:, 0] - (root[1] - MIDDLE) * PX, up.p[:, 2] - (TOP + (BROW - root[2]) * PX)))
            pts, first = [up.p[k]] + pts, up.light[k]
        b = named[name] = Branch(pts, thick, (first, 1.), rng)
        res.append(b)
        knobs(b, rng, res)
        twigs(b, ends, rng, res)
    return res


def crest(pos, top, share, rng):
    """The small horns; each is carried by the bones of the skin it stands on."""
    res = []
    for x, y, n, side, back, forks in CREST:
        near = np.flatnonzero((np.abs(pos[:, 0] - x) < 2.2) & (np.abs(pos[:, 1] - y) < 2.2) & (pos[:, 2] < 165))
        k = near[pos[near, 2].argmax()]
        root = pos[k] - (0, 0, 2.5)
        way = unit(np.array([side, back, 1.]))
        turn = unit(way + (.5 * np.sign(side - .001), -.35, .55))
        pts = [root, root + way * (n * .45 + 2.5), root + way * (n * .45 + 2.5) + turn * n * .55]
        b = Branch(pts, (1.25, .36), (.35, 1.), rng, .8)
        more = [b]
        if forks:
            m = int(len(b.s) * rng.uniform(.45, .62))
            out = unit(b.t[m] + 1.1 * np.array([-np.sign(side + .001) * .7, rng.uniform(-.6, .6), .3]))
            more.append(Branch([b.p[m], b.p[m] + out * n * .22, b.p[m] + out * n * .30 + (0, 0, n * .22)], (.72, .3), (b.light[m], 1.), rng, .4))
        knobs(b, rng, more)
        for q in more:
            q.own = k
        res += more
    return res


# ---------------------------------------------------------------- from branches to a surface
def field(branches, lo, shape):
    """Distance to the nearest surface at every point of a grid; where branches meet they flow into each other."""
    far = 9.
    whole = np.full(shape, far, 'f4')
    axes = [lo[k] + CELL * np.arange(shape[k]) for k in range(3)]
    for b in branches:
        room = b.r.max() + 3.
        i0 = np.maximum(((b.p.min(0) - room - lo) / CELL).astype(int), 0)
        i1 = np.minimum(((b.p.max(0) + room - lo) / CELL).astype(int) + 2, shape)
        mine = np.full(i1 - i0, far, 'f4')
        for k in range(0, len(b.p) - 1, 2):
            e = min(k + 2, len(b.p) - 1)
            a, c, ra, rc = b.p[k], b.p[e], b.r[k], b.r[e]
            near = max(ra, rc) + 2.2
            j0 = np.maximum(((np.minimum(a, c) - near - lo) / CELL).astype(int), i0)
            j1 = np.minimum(((np.maximum(a, c) + near - lo) / CELL).astype(int) + 2, i1)
            x, y, z = (axes[m][j0[m]:j1[m]] for m in range(3))
            dx, dy, dz = x[:, None, None] - a[0], y[None, :, None] - a[1], z[None, None, :] - a[2]
            w = c - a
            t = np.clip((dx * w[0] + dy * w[1] + dz * w[2]) / (w @ w), 0, 1)
            d = np.sqrt((dx - t * w[0]) ** 2 + (dy - t * w[1]) ** 2 + (dz - t * w[2]) ** 2) - (ra + t * (rc - ra))
            q = j0 - i0
            part = mine[q[0]:q[0] + d.shape[0], q[1]:q[1] + d.shape[1], q[2]:q[2] + d.shape[2]]
            np.minimum(part, d, out=part)
        part = whole[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]]
        k = 1.1 * b.r[0]
        h = np.maximum(k - np.abs(part - mine), 0) / k
        part[...] = np.minimum(part, mine) - h * h * k * .25
    return whole


def surface(f, lo):
    """Surface nets: one point in every cell the surface passes through, one quad across every edge it cuts."""
    inside = f < 0
    count = np.zeros(np.array(f.shape) - 1, 'i1')
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cut = [tuple(slice(o, n - 1 + o) for o, n in zip(c, f.shape)) for c in corners]
    for c in cut:
        count += inside[c]
    cells = np.argwhere((count > 0) & (count < 8))
    name = np.full(count.shape, -1, 'i4')
    name[tuple(cells.T)] = np.arange(len(cells))
    v = np.stack([f[cells[:, 0] + c[0], cells[:, 1] + c[1], cells[:, 2] + c[2]] for c in corners], 1)
    total, hits = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for a in range(8):
        for ax, bit in enumerate((4, 2, 1)):
            if a & bit:
                continue
            va, vb = v[:, a], v[:, a | bit]
            go = (va < 0) != (vb < 0)
            p = np.tile(np.array(corners[a], float), (len(cells), 1))
            p[:, ax] += np.where(go, va / np.where(go, va - vb, 1), 0)
            total += p * go[:, None]
            hits += go
    pts = lo + CELL * (cells + total / hits[:, None])
    tris = []
    for ax in range(3):
        b, c = (ax + 1) % 3, (ax + 2) % 3
        one, two = [slice(None)] * 3, [slice(None)] * 3
        one[ax], two[ax] = slice(None, -1), slice(1, None)
        e = np.argwhere(inside[tuple(one)] != inside[tuple(two)])
        e = e[(e[:, b] > 0) & (e[:, c] > 0) & (e[:, b] < f.shape[b] - 1) & (e[:, c] < f.shape[c] - 1)]
        first = inside[tuple(e.T)]
        q = []
        for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)):
            w = e.copy()
            w[:, b] -= db
            w[:, c] -= dc
            q.append(name[tuple(w.T)])
        q = np.stack(q, 1)
        q[~first] = q[~first][:, ::-1]
        tris += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    return pts, np.vstack(tris).astype('i8')


def smooth(pts, tri, times):
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
    n = np.maximum(np.bincount(a, minlength=len(pts)), 1)[:, None]
    for _ in range(times):
        for rate in (.5, -.52):  # out and back again, so that thin twigs do not shrink away
            pts = pts + rate * (np.stack([np.bincount(a, pts[b, k], len(pts)) for k in range(3)], 1) / n - pts)
    return pts


def solid(branches, rng):
    """(points, triangles, light, depth of the grooves, cm along the branch, the skin point that carries it)"""
    lo = np.min([(b.p - b.r[:, None]).min(0) for b in branches], 0) - 2.5
    hi = np.max([(b.p + b.r[:, None]).max(0) for b in branches], 0) + 2.5
    f = field(branches, lo, np.ceil((hi - lo) / CELL).astype(int) + 1)
    pts, tri = surface(f, lo)
    pts = smooth(pts, tri, 2)
    normal = sl.normals(pts, tri)
    which = np.concatenate([np.full(len(b.p), k) for k, b in enumerate(branches)])
    line, r, side, up, s, light = (np.concatenate([getattr(b, k) for b in branches]) for k in ('p', 'r', 'side', 'up', 's', 'light'))
    own, turn = np.array([b.own for b in branches]), rng.uniform(0, 6.3, len(branches))
    near = np.empty(len(pts), 'i8')
    for k in range(0, len(pts), 4000):
        d = pts[k:k + 4000, None].astype('f4') - line[None].astype('f4')
        near[k:k + 4000] = (np.sqrt((d * d).sum(2)) - r[None].astype('f4')).argmin(1)
    # Grooves run along the horn, wander, and die out on thin twigs
    d = pts - line[near]
    a = np.arctan2((d * up[near]).sum(1), (d * side[near]).sum(1))
    q, ph = s[near], turn[which[near]]
    wave = .55 * np.sin(5 * a + 1.6 * np.sin(q / 6.1 + ph) + ph) + .30 * np.sin(9 * a - 1.2 * np.sin(q / 3.7 + 2 * ph)) + .25 * np.sin(3 * a + q / 4.3)
    groove = step(.15, .95, -wave)
    fat = step(.5, 1.6, r[near])
    pts = pts + normal * (r[near] * fat * (.045 * wave - .085 * groove))[:, None]
    return pts, tri, light[near], groove * fat, q, own[which[near]]


def grow(pos, top, share, head):
    """All of it: (points, triangles, normals, three uv sets, bones, weights). The uv sets hold (x, z), (light, y), (groove, cm along / 50), places in metres."""
    rng = np.random.default_rng(5)
    parts, base = [], 0
    for branches, on_head in ((antlers(rng), True), (crest(pos, top, share, rng), False)):
        p, t, light, groove, along, own = solid(branches, rng)
        if on_head:
            b, w = np.zeros((len(p), 4), 'i8'), np.zeros((len(p), 4))
            b[:, 0], w[:, 0] = head, 1
        else:
            b, w = top[own], share[own]
        uv = [np.stack(k, 1) for k in ((p[:, 0] / 100, p[:, 2] / 100), (light, p[:, 1] / 100), (groove, along / 50))]
        parts.append((p, t + base, sl.normals(p, t), *uv, b, w))
        base += len(p)
        print('%s: %d branches, %d triangles, x %.0f to %.0f, y %.0f to %.0f, z %.0f to %.0f cm' % (
            'antlers' if on_head else 'small horns', len(branches), len(t), *np.stack([p.min(0), p.max(0)], 1).reshape(-1)))
    return tuple(np.concatenate(k) for k in zip(*parts))


def look(pos, tri, horns, coat=None, name='antlers.png'):
    """Front, side, three quarters and above."""
    p, t, n, _, uv1, uv2 = horns[:6]
    pts, nrm = [pos, p], [sl.normals(pos, tri), n]
    paint = [np.full((len(pos), 3), 95.), (np.array([70., 80, 78]) + uv1[:, :1] * (150, 160, 160)) * (1 - .6 * uv2[:, :1])]
    if coat is not None:
        hp, ht = coat[:2]
        u = np.random.default_rng(3).dirichlet((1, 1, 1), (len(ht), 4))
        many = np.einsum('tkj,tjc->tkc', u, hp[ht]).reshape(-1, 3)
        pts.append(many)
        nrm.append(np.repeat(unit(np.cross(hp[ht[:, 1]] - hp[ht[:, 0]], hp[ht[:, 2]] - hp[ht[:, 0]])), 4, 0))
        paint.append(np.full((len(many), 3), (120., 112, 90)))
    pts, nrm, paint = np.concatenate(pts), np.concatenate(nrm), np.concatenate(paint)
    imgs = []
    for right, up, box in (((1, 0, 0), (0, 0, 1), (-82, 60, 82, 242)), ((0, 1, 0), (0, 0, 1), (-105, 60, 40, 242)), ((.72, .69, 0), (0, 0, 1), (-90, 60, 70, 242)),
                           ((1, 0, 0), (0, -1, 0), (-82, -40, 82, 105))):
        imgs.append(sl.picture(pts, nrm, right, up, box, 4.6, color=paint, spread=2))
    sl.save(os.path.join(sl.OUT, name), sl.side_by_side(imgs))


def main():
    import stag_hair as sh
    import stag_rig as r
    src = r.Source()
    pos, tri, uv = r.thin()
    top, share, _ = r.weights(src, pos, tri, sl.normals(pos, tri))
    pos, tri, uv, top, share = sh.bare(pos, tri, uv, top, share)
    look(pos, tri, grow(pos, top, share, r.AT['Head']))


if __name__ == '__main__':
    main()
