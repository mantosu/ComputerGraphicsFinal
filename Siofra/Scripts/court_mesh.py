"""What stands behind the blue gate, after the pictures of the game in Saved/DeerRef (er_plaza, er_stairs, er_road, er_antlers .png). Needs numpy:
python -E court_mesh.py [name ...] writes SourceAssets/generated/<name>.glb and draws Saved/Stag/<name>.png

SM_Stairs         55 steps of long worn stones between two sloping ledges, with what carries them; already where way_shape.py wants it
SM_FirePillar     four-sided, narrower towards the top; carved bands above, plain stone below; a fire burns on it (build_court.py)
SM_GreatArch      the gateway at the top of the stairs; SM_GreatWingL and SM_GreatWingR go on from its sides. Origin: floor of the gateway
SM_TrunkA, B      trunks as thick as towers
SM_TreeA, B       small trees with autumn leaves
SM_HornRemains    what is left of an Ancestor Spirit: black antlers, leaves at their ends, the bare skull, and behind it the skeleton (bone_mesh.py)
Unreal's axes, cm: x ahead, y to the right, z up.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bone_mesh as bm  # noqa: E402
import cg_mesh as cm  # noqa: E402
import gate_mesh as gm  # noqa: E402
import slice_mesh as g  # noqa: E402
import stag_antlers as sa  # noqa: E402
import stag_look as sl  # noqa: E402
import way_shape as ws  # noqa: E402

noise, step, joints = cm.noise, cm.step, gm.joints


def joined(parts):
    """One mesh of many (points, triangles)."""
    base, tris = 0, []
    for p, t in parts:
        tris.append(t + base)
        base += len(p)
    return np.vstack([p for p, _ in parts]), np.vstack(tris)


def quads(n, m):
    """Triangles of a grid of n rows with m points each."""
    k = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel()
    return np.vstack([np.stack([k, k + m, k + m + 1], 1), np.stack([k, k + m + 1, k + 1], 1)])


def facing(p, tri, away):
    """The triangles, turned round if they do not look in this direction."""
    c = p[tri]
    return tri if (np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]) * away).sum() > 0 else tri[:, ::-1]


# ---------------------------------------------------------------- stones
_boxes = {}


def box(n):
    """Surface of a cube of n[0] x n[1] x n[2] cells: points in 0..1, triangles that look outwards."""
    if n not in _boxes:
        i = np.stack(np.meshgrid(*(np.arange(k + 1) for k in n), indexing='ij'), -1).reshape(-1, 3)
        on = ((i == 0) | (i == np.array(n))).any(1)
        name = np.full(len(i), -1)
        name[on] = np.arange(on.sum())
        name = name.reshape([k + 1 for k in n])
        tris = []
        for ax in range(3):
            for end in (0, n[ax]):
                f = np.take(name, end, ax)
                a, b, c, d = f[:-1, :-1].ravel(), f[1:, :-1].ravel(), f[1:, 1:].ravel(), f[:-1, 1:].ravel()
                t = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
                tris.append(t if (end > 0) == (ax != 1) else t[:, ::-1])
        _boxes[n] = i[on] / np.array(n, float), np.vstack(tris)
    return _boxes[n]


def stone(size, at, rng, turn=None, cell=9., wear=1., tight=False):
    """A worn block of this size with its middle at a place. turn: 3 x 3, applied before it is moved. tight: its rounded edge lies in rows of triangles of its own, so that its
    faces stay flat; without that, large cells make a cushion of it."""
    size = np.array(size, float)
    r = 3.2 * wear
    n = tuple(max(2, int(np.ceil(s / cell))) for s in size)
    if tight:
        n = tuple(max(5, k + 2) for k in n)
    q, tri = box(n)
    if tight:
        for ax in range(3):
            t = min(r / size[ax], .3)
            at_ = np.concatenate([[0., t * .45], np.linspace(t, 1 - t, n[ax] - 3), [1 - t * .45, 1.]])
            q = q.copy() if ax == 0 else q
            q[:, ax] = at_[np.round(q[:, ax] * n[ax]).astype(int)]
    p = (q - .5) * size
    inner = np.clip(p, -size / 2 + r, size / 2 - r)
    n = p - inner
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    p = inner + n * r
    if turn is not None:
        p, n = p @ turn.T, n @ turn.T
    w = p + at
    edge = (np.abs(q - .5) > .499).sum(1) >= 2
    chip = step(.10, .55, noise(w[:, 0] / 19, w[:, 1] / 19, w[:, 2] / 19 + 7) + .4 * noise(w[:, 0] / 7, w[:, 1] / 7, w[:, 2] / 7))
    out = 1.5 * noise(w[:, 0] / 31, w[:, 1] / 31, w[:, 2] / 31) + .8 * noise(w[:, 0] / 11, w[:, 1] / 11, w[:, 2] / 11 + 3) - wear * (1.2 + 6.5 * edge) * chip
    return w + n * out[:, None], tri


def tilt(pitch, yaw=0., roll=0.):
    """Nose up, to the right, and over, in degrees."""
    a, b, c = np.radians((pitch, yaw, roll))
    up = np.array(((np.cos(a), 0, -np.sin(a)), (0, 1, 0), (np.sin(a), 0, np.cos(a))))
    side = np.array(((np.cos(b), -np.sin(b), 0), (np.sin(b), np.cos(b), 0), (0, 0, 1)))
    over = np.array(((1, 0, 0), (0, np.cos(c), -np.sin(c)), (0, np.sin(c), np.cos(c))))
    return side @ up @ over


LEDGE = (560., 642.)   # from the middle of the stairs to the inner and the outer side of the ledge
SHOULDER = 872.        # and to the end of what the pillars stand on


def stairs():
    rng = np.random.default_rng(4)
    parts = []
    for i in range(ws.STEPS):
        x0, top = ws.FOOT + i * ws.TREAD, ws.FOOT_Z + (i + .5) * ws.RISER
        y = -ws.HALF - rng.uniform(5, 70)  # the outer ones reach under the ledge
        while y < ws.HALF:
            wide = min(rng.uniform(88, 265), ws.HALF + 74 - y)
            lost = rng.random() < .035
            size = (ws.TREAD + 26 + rng.uniform(-2, 3), wide - 1.5, ws.RISER + 9)
            at = np.array((x0 + size[0] / 2 - rng.uniform(0, 4.5) + (9 if lost else 0), y + wide / 2, top - size[2] / 2 + rng.uniform(-2.2, 1.2) - (7 if lost else 0)))
            parts.append(stone(size, at, rng, tilt(rng.uniform(-1.4, 1.), rng.uniform(-.7, .7), rng.uniform(-.8, .8)), 8., 1.9 if lost else 1.))
            y += wide
    long, up = np.hypot(ws.TOP - ws.FOOT, ws.TOP_Z - ws.FOOT_Z), ws.SLOPE
    for side in (-1, 1):
        s = -60.
        while s < long - 60:
            piece = rng.uniform(170, 290)
            piece = piece if s + piece < long - 120 else long + 25 - s
            mid = s + piece / 2
            x = ws.FOOT + mid * np.cos(np.radians(up))
            z = ws.FOOT_Z + mid * np.sin(np.radians(up))
            parts.append(stone((piece - 2, LEDGE[1] - LEDGE[0], 44), np.array((x, side * sum(LEDGE) / 2, z + 12 + rng.uniform(-1.5, 1.5))), rng, tilt(up + rng.uniform(-.4, .4), rng.uniform(-.3, .3)), 9., .9))
            s += piece
        # What carries them: rough blocks beside the ledge, then a wall straight down
        x = np.arange(ws.FOOT - 70, ws.WALL_X + 1, 7.)
        across = np.arange(LEDGE[1] - 6, SHOULDER, 7.)
        down = np.linspace(0, 1, 170)
        x, k = np.meshgrid(x, np.arange(len(across) + len(down)), indexing='ij')
        flat = k < len(across)
        y = np.where(flat, across[np.minimum(k, len(across) - 1)], SHOULDER)
        line = ws.FOOT_Z + (x - ws.FOOT) * np.tan(np.radians(up)) - 4
        line = np.minimum(line, ws.TOP_Z - 4)
        base = ws.WATER - 80.
        z = np.where(flat, line, line + (base - line) * down[np.maximum(k - len(across), 0)])
        row = np.floor(z / 88)
        gap = np.where(flat, np.minimum(joints(x, 131.), joints(y, 116.)), np.minimum(joints(z, 88.), joints(x + 107 * (row % 2) + 31 * row, 214.)))
        out = 2.6 * noise(x / 33, y / 33, z / 33) + 1.2 * noise(x / 11, y / 11, z / 11) - 5.5 * np.exp(-(gap / 4.5) ** 2) + 4 * noise(np.floor(x / 131), np.floor(y / 116) + 5., 1. * side)
        p = np.stack([x, side * (y + np.where(flat, 0, out)), z + np.where(flat, out, 0)], -1).reshape(-1, 3)
        parts.append((p, facing(p, quads(*x.shape), (0, side * .7, .7))))
        # Its front end
        y, z = np.meshgrid(np.arange(LEDGE[0], SHOULDER + 3, 7.), np.linspace(base, ws.FOOT_Z - 26, 20), indexing='ij')
        p = np.stack([ws.FOOT - 70 - 3 * noise(y / 20, z / 20, 3.), side * y, z], -1).reshape(-1, 3)
        parts.append((p, facing(p, quads(*y.shape), (-1, 0, 0))))
    # And below the steps, so that nothing shines through a gap
    x = np.array((ws.FOOT - 20, ws.TOP + 40))
    p = np.array([(a, b, ws.FOOT_Z + (a - ws.FOOT) * np.tan(np.radians(up)) - 24) for a in x for b in (-ws.HALF, ws.HALF)])
    parts.append((p, facing(p, quads(2, 2), (0, 0, 1))))
    return joined(parts)


# ---------------------------------------------------------------- the pillars that burn
PILLAR = (640., 104., 53.)  # height, half width below and above
BANDS = (352., 58.)         # where the carved bands begin, and how high each of them is


def fire_pillar():
    high, low, slim = PILLAR
    cell = 1.6
    u, z = np.meshgrid(np.linspace(-1, 1, 133), np.arange(-60., high + .1, cell), indexing='ij')
    parts = []
    for k in range(4):
        half = low + (slim - low) * np.clip(z / high, 0, 1)
        t = u * half                                             # cm from the middle of this face
        edge = half - np.abs(t)
        band = (z - BANDS[0]) / BANDS[1]
        in_band = (band > 0) & (z < high - 14)
        v = (band % 1) * BANDS[1]
        frame = np.minimum(np.minimum(v, BANDS[1] - v) - 8, edge - 11)  # below zero on the ridges and corners round each panel
        # Beasts and tendrils, long worn: thick lines that curl round each other
        row = np.floor(band)
        bend = noise(t / 16 + 9 * k, v / 13 + 5 * row, 2.) * 1.5
        curl = np.sin(t / 6.3 + 3.3 * np.sin(v / 9. + bend + 2 * row + k) + bend * 2)
        lines = step(-.35, .45, curl * .8 + .75 * noise(t / 7 + 31 * k, v / 7 + 17 * row, 5.))
        carved = -5.2 + 5.6 * lines + .9 * noise(t / 3., v / 3. + row * 7, 8.)
        relief = np.where(in_band, np.where(frame < 0, 1.8 + 1.2 * np.cos(np.clip(v, 0, 8) / 8 * np.pi) * (v < 8), carved * step(0, 3.5, frame)), 0.)
        relief = relief + 5.5 * (step(high - 20, high - 16, z) - step(high - 3, high, z)) + 6 * np.exp(-((z - BANDS[0] + 5) / 5.) ** 2)
        for top, out in ((0., 26.), (20., 17.), (40., 8.)):      # three steps at its foot
            relief = relief + (out - (17. if top < 20 else 8. if top < 40 else 0.)) * (1 - step(top + 14, top + 18, z))
        worn = 1.6 * noise(t / 21 + 40 * k, z / 21, 3.) + .6 * noise(t / 6 + 40 * k, z / 6, 4.)
        course = np.where(z < BANDS[0], -2.4 * np.exp(-(joints(z, 88.) / 2.6) ** 2), 0.)
        corner = np.exp(-edge / 5.)                              # both faces must agree where they meet
        same = relief * (z >= -60) - 2.5 * step(-.1, .6, noise(z / 17, 1.5, 6.)) - (in_band * (relief - 1.8) if True else 0)
        out = (relief + worn + course) * (1 - corner) + same * corner
        r = half + out
        side = half + same
        a = k * np.pi / 2
        n, s = np.array((np.cos(a), np.sin(a), 0)), np.array((-np.sin(a), np.cos(a), 0))
        p = (r[..., None] * n + (u * side)[..., None] * s + z[..., None] * np.array((0, 0, 1.))).reshape(-1, 3)
        parts.append((p, facing(p, quads(*u.shape), n)))
    # Ash and embers lie heaped on it
    a, d = np.meshgrid(np.linspace(0, 2 * np.pi, 97), np.linspace(0, 1, 24), indexing='ij')
    far = (slim + 3) / np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a)))
    x, y = d * far * np.cos(a), d * far * np.sin(a)
    p = np.stack([x, y, high - 4 + 20 * (1 - d ** 2.4) + 3.5 * noise(x / 9, y / 9, 1.) * (d < .97)], -1).reshape(-1, 3)
    parts.append((p, facing(p, quads(*a.shape), (0, 0, 1))))
    return joined(parts)


# ---------------------------------------------------------------- the great wall
HOLE = (300., 330.)  # half width of the gateway, and where its round top begins


def crown(y):
    """Up to where the wall still stands, above the floor of the gateway."""
    pts = ((-3150, -420), (-2900, -330), (-2600, -90), (-2250, 90), (-1900, 210), (-1500, 400), (-1150, 340), (-900, 590), (-640, 930), (-250, 1010), (200, 940),
           (480, 1050), (700, 870), (980, 520), (1300, 430), (1700, 560), (2100, 280), (2500, 400), (3000, 360))  # low enough for the stars to stand over it
    return np.interp(y, [a for a, _ in pts], [b for _, b in pts])


def great(window, cell):
    lo, hi = window
    x, y, z = (v.astype('f4') for v in gm.grid(lo, hi, cell))
    ax, ay = np.abs(x), np.abs(y)
    half, spring = HOLE
    hole = np.where(z < spring, ay - half, np.hypot(y, z - spring) - half)
    row = np.floor(z / 96.)
    shift = 118. * (row % 2) + 23. * row
    groove = 7. * np.exp(-(np.minimum(joints(z, 96.), joints(y + shift, 236.)) / 6.) ** 2)
    middle = (np.floor((y + shift) / 236.) + .5) * 236. - shift
    stands = 96. * (row + .5) < crown(middle) + 90 * noise(middle / 330., .5, 3.)  # whole stones are gone, none is cut through
    d = ax - 118 + groove
    near = ay < half + 420
    ring = 7. * np.exp(-(np.where(z < spring, joints(z, 96.), joints(np.arctan2(z - spring, y) * (half + 60), 92.)) / 6.) ** 2)
    d = np.minimum(d, np.maximum(ax - 158 + ring, np.abs(hole - 62) - 58))                                  # the round of the arch
    d = np.minimum(d, np.maximum(ax - 134, np.abs(hole - 138) - 14))
    pier = np.maximum(np.abs(ay - half - 205) - 190, z - 322)                                               # its piers, with a foot and a ledge
    d = np.minimum(d, np.maximum(ax - 172 + groove, pier))
    d = np.minimum(d, np.maximum.reduce([ax - 196, pier - 16, z - 58]))
    d = np.minimum(d, np.maximum.reduce([ax - 184, pier - 8, z - 78]))
    d = np.minimum(d, np.maximum.reduce([ax - 198, pier - 18, np.abs(z - 308) - 24]))
    d = np.minimum(d, np.maximum(ax - 138, np.abs(z - 826) - 20))                                           # a ledge along the whole wall
    d = np.minimum(d, np.maximum.reduce([ax - 132 + groove, z + 190]))                                      # and a broader foot
    big, mid = noise(x / 95 + 5, y / 95, z / 95), noise(x / 32, y / 32, z / 32 + 4)
    d = np.maximum(d, -(hole + 2 * mid + 9 * step(.25, .6, big) * near))
    d = d + 3. * mid + 1.4 * noise(x / 13, y / 13, z / 13) + 20 * step(.30, .60, big + .4 * mid) * step(60, 125, ax)
    d = np.maximum(d, np.where(stands, -4., 4.))
    p, tri, n = gm.mesh_of(d, lo, cell)
    return p, tri


# ---------------------------------------------------------------- trunks and trees
def trunk(seed, thick):
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.3, 5)
    a, z = np.meshgrid(np.linspace(0, 2 * np.pi, 361), np.concatenate([np.linspace(-120, 900, 150, endpoint=False), np.linspace(900, 5600, 260)]), indexing='ij')
    c, s = np.cos(a), np.sin(a)
    feet = 1 + .55 * np.sin(5 * a + ph[0]) + .35 * np.sin(3 * a + ph[1])
    r = thick * (1 - .13 * z / 5600) + thick * .55 * np.exp(-np.maximum(z + 40, 0) / (1.5 * thick)) * feet
    ridge = 1 - np.abs(noise(c * 3.1 + 9, s * 3.1, z / 1150 + seed)) * 2.2
    fine = 1 - np.abs(noise(c * 9.5, s * 9.5 + 4, z / 520 + seed)) * 2.
    r = r + thick * (.10 * ridge + .035 * fine + .05 * noise(c * 1.4, s * 1.4, z / 420)) + 2.2 * noise(c * thick / 16, s * thick / 16, z / 60)
    lean = thick * .5 * (np.sin(z / 2300 + ph[2]) - np.sin(ph[2]))
    p = np.stack([r * c + lean, r * s + .6 * lean, z], -1).reshape(-1, 3)
    return p, facing(p, quads(*a.shape), np.stack([c, s, 0 * c], -1).reshape(-1, 3)[quads(*a.shape)[:, 0]])


def tree(seed, scale=9.):
    """(points, triangles, uv); u is below zero on the bark, else how yellow the leaf is."""
    rng = np.random.default_rng(seed)
    branches, ends = [], []

    def grow(at, way, long, thick, left):
        bent = sa.unit(way + rng.normal(0, .28, 3) + (0, 0, .18))
        end = at + (way * .5 + bent * .5) * long
        b = sa.Branch([at, at + way * long * .5, end], (thick, thick * .62), (0., 0.), rng, .7)
        branches.append(b)
        if left == 0:
            ends.append(b.p[-1])
            return
        for k in range(rng.integers(2, 4)):
            out = sa.unit(bent + 1.05 * sa.unit(rng.normal(0, 1, 3)) * (1, 1, .55))
            grow(b.p[-1 - (0 if k < 2 else len(b.p) // 3)], out, long * rng.uniform(.58, .80), max(thick * .60, .26), left - 1)
        if left < 3:
            ends.append(b.p[-1])
    for turn in ((.10, .05, 1.), (-.30, .22, 1.)):
        way = sa.unit(np.array(turn) + rng.normal(0, .06, 3))
        grow(np.array((0., 0., -2.)) + rng.normal(0, .6, 3) * (1, 1, 0), way, 25. * rng.uniform(.8, 1.1), 1.35, 3)
    p, tri = sa.solid(branches, rng)[:2]
    p = p * scale
    uv = np.stack([np.full(len(p), -1.), p[:, 2] / 100], 1)
    n = sl.normals(p, tri)
    heads = np.array(ends) * scale
    many = 62
    c = np.repeat(heads, many, 0)
    off = rng.normal(0, 1, (len(c), 3))
    off = off / np.linalg.norm(off, axis=1, keepdims=True) * rng.uniform(.25, 1, (len(c), 1)) ** .5 * (52, 52, 36)
    way = sa.unit(off / 50 + rng.normal(0, .7, off.shape) + (0, 0, -.5))
    side = sa.unit(np.cross(way, rng.normal(0, 1, off.shape)))
    size = rng.uniform(7, 13, (len(c), 1))
    root = c + off
    leaf = np.stack([root, root + way * size * .5 + side * size * .32, root + way * size, root + way * size * .5 - side * size * .32], 1).reshape(-1, 3)
    k = np.arange(len(c)) * 4 + len(p)
    lt = np.vstack([np.stack([k, k + 1, k + 2], 1), np.stack([k, k + 2, k + 3], 1)])
    ln = np.repeat(sa.unit(off / 50 + .5 * np.cross(way, side) + (0, 0, .4)), 4, 0)  # a crown is lit as a whole, not leaf by leaf
    tone = np.repeat(np.clip(.5 + .35 * noise(heads[:, 0] / 60, heads[:, 1] / 60, heads[:, 2] / 60)[:, None] + rng.normal(0, .16, (len(heads), many)), 0, 1).reshape(-1), 4)
    print('tree %d: %d ends, %.0f cm high, %.0f wide' % (seed, len(ends), leaf[:, 2].max(), np.ptp(leaf[:, 1])))
    return np.vstack([p, leaf]), np.vstack([tri, lt]), np.vstack([n, ln]), np.vstack([uv, np.stack([tone, leaf[:, 2] / 100], 1)])


# ---------------------------------------------------------------- the remains
SMALL = 3.2      # they are made so much smaller than they are, on the grid of stag_antlers.py
PX = 1 / 4.4     # cm per pixel of Saved/DeerRef/z_antlers.png
# (parent, [(u, v, x in cm)], radius in cm at the start and at the end, leaves at its end): traced from that picture; x, towards the carcass, is a guess
TRACED = dict(
    L=(None, [(966, 836, 9), (930, 893, 10), (820, 925, 4), (740, 912, -3), (600, 890, -14), (510, 790, -20), (420, 725, -22), (280, 742, -18), (190, 722, -14), (150, 640, -12), (132, 560, -10), (112, 430, -8), (124, 330, -8)], (14., 5.2), 6),
    La=('L', [(150, 640, -12), (205, 520, -4), (240, 440, 2), (285, 385, 6)], (5.5, 3.2), 3),
    Lb=('L', [(290, 735, -18), (268, 560, -20), (300, 420, -22), (352, 322, -24), (430, 250, -26), (508, 214, -28)], (9., 2.6), 0),
    Lb1=('Lb', [(345, 330, -24), (300, 250, -18), (268, 180, -14), (256, 118, -12)], (4.6, 2.6), 5),
    Lc=('L', [(450, 712, -22), (520, 620, -26), (525, 520, -28), (560, 400, -30), (612, 290, -32), (636, 180, -34), (624, 96, -34)], (10.5, 3.4), 7),
    Lc1=('Lc', [(636, 215, -34), (606, 205, -38), (598, 172, -40)], (4.2, 3.6), 0),
    Lc2=('Lc', [(545, 455, -29), (520, 420, -36), (522, 385, -40)], (4., 2.6), 5),
    Ld=('L', [(385, 715, -22), (356, 640, -30), (350, 560, -34), (400, 518, -34), (470, 512, -30), (522, 512, -28)], (6.4, 3.4), 0),
    R=(None, [(1094, 836, 10), (1118, 935, 2), (1180, 1022, -14), (1300, 1034, -22), (1450, 1026, -28), (1600, 980, -30), (1720, 915, -28), (1790, 830, -26), (1822, 700, -24), (1812, 550, -22), (1798, 340, -20)], (12.5, 3.4), 2),
    Ra=('R', [(1838, 962, -26), (1880, 860, -14), (1892, 730, -6), (1858, 625, -8), (1818, 560, -20)], (6., 3.4), 0),
    Rs=('R', [(1760, 885, -27), (1838, 962, -26), (1852, 985, -24)], (9., 6.), 0),
    Rb=('R', [(1420, 1010, -26), (1450, 900, -30), (1480, 840, -32), (1462, 700, -34), (1486, 545, -36)], (8., 2.8), 0),
    Rc=('Rb', [(1478, 840, -32), (1545, 740, -30), (1582, 640, -26), (1598, 575, -24), (1680, 520, -20)], (5.4, 2.2), 5),
    Rd=('R', [(1180, 1015, -10), (1240, 935, 4), (1320, 880, 12), (1372, 800, 16), (1386, 700, 18), (1362, 620, 20), (1378, 540, 20), (1420, 478, 20)], (8., 2.4), 0),
    Re=('Rd', [(1372, 780, 16), (1402, 690, 26), (1392, 560, 30)], (4., 1.9), 0),
    Rf=('Rd', [(1338, 865, 13), (1308, 810, 22), (1318, 720, 28)], (3.6, 1.8), 0),
    Rg=('R', [(1490, 1015, -28), (1520, 930, -18), (1545, 800, -12), (1530, 720, -10), (1482, 690, -14)], (6., 2.6), 0),
    Rh=('R', [(1560, 990, -30), (1510, 925, -40), (1580, 890, -46), (1636, 855, -50)], (3.6, 1.4), 3),
    Ri=('R', [(1812, 440, -21), (1850, 395, -12), (1876, 345, -8)], (3.2, 2.), 6),
    Rj=('R', [(1824, 520, -22), (1880, 480, -30), (1906, 440, -34)], (3., 1.8), 5),
    Rk=('R', [(1800, 600, -23), (1765, 545, -30), (1742, 490, -34)], (2.8, 1.6), 3),
    # The spikes behind the head; they spring from its crown. The visitor lays a hand on the first one (touch() in build_ancestor_road.py)
    Ma=(None, [(972, 836, 12), (890, 800, 12), (868, 700, -5), (862, 590, -12), (874, 470, -5), (832, 404, 1)], (6.4, 2.4), 0),
    Mb=(None, [(985, 838, 16), (915, 796, 30), (930, 640, 32), (948, 500, 36), (930, 380, 40), (880, 300, 42)], (6.2, 2.4), 0),
    Mc=(None, [(1000, 838, 15), (945, 780, 26), (968, 600, 24), (996, 470, 22), (1000, 352, 20)], (5.6, 2.), 0),
    Md=(None, [(1012, 838, 17), (980, 790, 32), (1010, 700, 34), (1048, 580, 32), (1070, 456, 30)], (5., 1.8), 0),
    Me=(None, [(1006, 840, 12), (950, 780, 15), (990, 690, 12), (1050, 640, 8)], (3.8, 1.6), 3),
    Mf=(None, [(1062, 838, 14), (1086, 780, 40), (1130, 560, 66), (1200, 420, 70), (1276, 300, 72)], (5.6, 1.8), 0))


def leaves(b, count, rng):
    """Long pointed leaves at the end of a branch. (points, triangles, uv)"""
    parts, ts = [], np.linspace(0, 1, 9)
    for k in range(count):
        way = sa.unit(b.t[-2] * rng.uniform(.15, .9) + sa.unit(np.cross(b.t[-2], rng.normal(0, 1, 3))) * rng.uniform(.6, 1.1) + (0, 0, .25))
        side = sa.unit(np.cross(way, rng.normal(0, 1, 3) * .4 + (0, 0, 1.)))
        up = np.cross(side, way)
        up = up if up[2] > 0 else -up
        long, wide = rng.uniform(19, 33), rng.uniform(3.4, 5.2)
        root = b.p[-1 - rng.integers(0, 6)] * SMALL
        line = root + ts[:, None] * long * way - (ts ** 2)[:, None] * long * rng.uniform(.10, .42) * np.array((0, 0, 1.)) + (np.sin(ts * 5 + k) * ts * 1.4)[:, None] * side
        w = wide * np.sin(np.pi * np.clip(ts, .03, 1) ** .72) ** 1.1 + .12
        rim = line[:, None] + np.array((-1, 0, 1))[None, :, None] * w[:, None, None] * side + np.abs(np.array((-1, 0, 1)))[None, :, None] * w[:, None, None] * .42 * up
        parts.append((rim.reshape(-1, 3), quads(9, 3)))
    p, t = joined(parts)
    return p, t, np.stack([np.ones(len(p)), np.tile(np.repeat(ts, 3), count)], 1)


def remains():
    rng = np.random.default_rng(11)
    named, extra = {}, []
    for name, (root, trace, thick, ends) in TRACED.items():
        pts = [np.array((x, (u - 1000) * PX, (1040 - v) * PX + 2.)) / SMALL for u, v, x in trace]
        if root:
            up = named[root]
            pts[0] = up.p[np.argmin(np.linalg.norm(up.p - pts[0], axis=1))]
        b = named[name] = sa.Branch(pts, [k / SMALL for k in thick], (0., 1.), rng, .4)
        if ends:
            extra.append(leaves(b, ends, rng))
    p, tri, light, groove, _, _ = sa.solid(list(named.values()), rng)
    p = p * SMALL
    parts = [(p, tri, np.stack([np.zeros(len(p)), groove], 1))] + extra
    # The head lies on its chin and looks at whoever comes
    h, ht = cm.skull()
    h = np.stack([h[:, 1], h[:, 0], h[:, 2]], 1) * 1.62
    h, ht = h + (16, 6, 0), ht[:, ::-1]
    a = np.radians(-13.)
    h = h @ np.array(((np.cos(a), 0, np.sin(a)), (0, 1, 0), (-np.sin(a), 0, np.cos(a)))).T
    h[:, 2] -= h[:, 2].min() + 2
    parts.append((h, ht, np.stack([np.full(len(h), 2.), step(30, 4, h[:, 2]) * .5], 1)))
    q, qt, shade = bm.skeleton()
    parts.append((q, qt, np.stack([np.full(len(q), 3.), shade], 1)))
    p, tri = joined([k[:2] for k in parts])
    uv = np.vstack([k[2] for k in parts])
    touch = named['Ma']
    k = np.argmin(np.abs(touch.p[:, 2] * SMALL - 118))
    print('remains: %.0f wide, %.0f high; the hand meets the spike at %s, %.1f cm thick' % (np.ptp(p[:, 1]), p[:, 2].max(), np.round(touch.p[k] * SMALL, 1), 2 * touch.r[k] * SMALL))
    return p, tri, sl.normals(p, tri), uv


MESHES = dict(
    SM_Stairs=stairs, SM_FirePillar=fire_pillar,
    SM_GreatArch=lambda: great(((-206., -640., -300.), (206., 640., 1420.)), 6.),
    SM_GreatWingL=lambda: great(((-206., -3180., -1190.), (206., -622., 1290.)), 7.6),
    SM_GreatWingR=lambda: great(((-206., 622., -940.), (206., 3000., 1300.)), 7.6),
    SM_TrunkA=lambda: trunk(3, 235.), SM_TrunkB=lambda: trunk(8, 150.), SM_TreeA=lambda: tree(5), SM_TreeB=lambda: tree(17), SM_HornRemains=remains)
FRONT, UP = (0, 1, 0), (0, 0, 1)
VIEWS = dict(
    SM_Stairs=[(FRONT, (.36, 0, .93), (-900, -3300, 900, 300), .30), ((.55, .83, 0), UP, (-1700, -1200, 1700, 200), .30), (FRONT, (.5, 0, .87), (-330, -1100, 330, -700), 1.6)],
    SM_FirePillar=[(FRONT, UP, (-150, -70, 150, 670), 1.5), ((.78, .62, 0), UP, (-150, -70, 150, 670), 1.5), (FRONT, UP, (-75, 340, 75, 660), 3.4)],
    SM_HornRemains=[(FRONT, UP, (-235, -8, 215, 235), 3.2), ((1, 0, 0), UP, (-80, -8, 320, 235), 3.2), ((.8, -.6, 0), UP, (-190, -8, 330, 235), 3.2)])


def main():
    for name in sys.argv[1:] or MESHES:
        got = MESHES[name]()
        p, tri = got[:2]
        n = got[2] if len(got) > 2 else sl.normals(p, tri)
        uv = got[3] if len(got) > 3 else np.stack([(p[:, 0] + p[:, 1]) / 100, p[:, 2] / 100], 1)
        g.write_glb(os.path.join(cm.OUT, name + '.glb'), (p.tolist(), uv.tolist(), tri.tolist(), n.tolist()), name)
        print(name, len(tri), 'triangles, from', np.round(p.min(0)), 'to', np.round(p.max(0)))
        lo, hi = p.min(0), p.max(0)
        views = VIEWS.get(name, [(FRONT, UP, (lo[1] - 20, lo[2], hi[1] + 20, hi[2] + 20), 900 / (hi[2] - lo[2])), ((.75, .66, 0), UP, (min(lo[0], lo[1]) - 100, lo[2], max(hi[0], hi[1]) + 100, hi[2] + 20), 900 / (hi[2] - lo[2]))])
        sl.save(os.path.join(sl.OUT, name[3:] + '.png'), sl.side_by_side([sl.picture(p, n, r, u, b, k, spread=2) for r, u, b, k in views]))


if __name__ == '__main__':
    main()
