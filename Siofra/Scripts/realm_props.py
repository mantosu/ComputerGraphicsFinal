"""What stands and lies in the two kilometres before the bank: ships, steles, houses, roots, reeds; and what the keeper (SiofraKeeper.cpp) puts there: lamps, doors, the wall of mist. Needs numpy.

python -E -X utf8 realm_props.py [name ...]      writes SourceAssets/generated/SM_Prop*.glb, SM_Reed*.glb, SM_Shroom*.glb and SourceAssets/Things/SM_*.glb, and draws Saved/Realm/<name>.png

Unreal's axes, cm: x ahead, y to the right, z up. uv: metres along the grain and across it for wood and roots; what is stone takes its texture from where it stands.
SM_Prop* stops a foot (build_journey.py), the others do not.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cg_mesh as cm  # noqa: E402
import court_mesh as ct  # noqa: E402
import foe_mesh as fo  # noqa: E402
import realm_mesh as rm  # noqa: E402
import stag_look as sl  # noqa: E402

noise, step = cm.noise, cm.step
unit = fo.unit
THINGS = os.path.join(HERE, '..', 'SourceAssets', 'Things')
X, Y, Z = np.eye(3)


def block(size, at, rng, turn=None, cell=9., wear=1.):
    """stone() of court_mesh.py, less worn, with flat faces."""
    return ct.stone(size, at, rng, turn, min(cell, 11.), .62 * wear, tight=True)


def merge(parts):
    """(points, triangles, uv) of many; those without uv, blocks of stone, get a number of their own below zero and how high they lie (HEWN in realm_paint.py)."""
    first, ps, ts, us = 0, [], [], []
    for n, k in enumerate(parts):
        p, t = k[:2]
        ps.append(p)
        ts.append(t + first)
        us.append(k[2] if len(k) > 2 else np.stack([np.full(len(p), -.01 - .98 * ((n + 1) * .6180339 % 1)), p[:, 2] / 100], 1))
        first += len(p)
    return np.vstack(ps), np.vstack(ts), np.vstack(us)


def moved(part, by=(0, 0, 0), turn=None, size=1.):
    p = part[0] * size
    p = (p @ turn.T if turn is not None else p) + np.array(by, float)
    return (p,) + tuple(part[1:])


def lath(profile, around=40, rough=.5, seed=0., keep=None):
    """Something turned: profile (radius, height)."""
    r, z = np.array(profile, float).T
    a = np.linspace(0, 2 * np.pi, around + 1)
    rr = r[:, None] * np.ones(around + 1)
    x, y, zz = rr * np.cos(a), rr * np.sin(a), z[:, None] * np.ones(around + 1)
    d = rough * noise(x / 9 + seed, y / 9, zz / 9)
    p = np.stack([x + d * np.cos(a), y + d * np.sin(a), zz + .5 * d], -1).reshape(-1, 3)
    p[np.arange(len(r)) * (around + 1) + around] = p[np.arange(len(r)) * (around + 1)]
    tri = ct.quads(len(r), around + 1)[:, ::-1]
    if keep is not None:
        tri = tri[keep(p[tri].mean(1))]
    return p, tri


def limb(line, r, seed=0., around=22, ridge=.15, long=9.):
    """A root or a branch along a line; r: its radius at every point of it."""
    line = np.asarray(line, float)
    r = np.broadcast_to(np.asarray(r, float), len(line))
    d = unit(np.gradient(line, axis=0))
    side = np.empty_like(d)
    side[0] = unit(np.cross(d[0], Z if abs(d[0] @ Z) < .8 else X))
    for i in range(1, len(d)):
        side[i] = unit(side[i - 1] - (side[i - 1] @ d[i]) * d[i])
    up = np.cross(d, side)
    a = np.linspace(0, 2 * np.pi, around + 1)
    c, s = np.cos(a), np.sin(a)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    v = far[:, None] / np.maximum(long * r.mean(), 1.)
    twist = .35 * v
    ct_, st_ = np.cos(a + twist), np.sin(a + twist)
    k = 1 + ridge * (1 - 2.4 * np.abs(noise(ct_ * 1.9 + seed, st_ * 1.9, v))) + .5 * ridge * (1 - 2.2 * np.abs(noise(ct_ * 5 + seed, st_ * 5 + 3, v * 2.2))) + .10 * noise(c * .8 + 3 * seed, s * .8 + v, v * 1.7)
    rr = r[:, None] * k
    p = (line[:, None] + (rr * c)[..., None] * side[:, None] + (rr * s)[..., None] * up[:, None])
    p[:, -1] = p[:, 0]
    tri = ct.quads(len(line), around + 1)[:, ::-1]
    p = p.reshape(-1, 3)
    out = (p - np.repeat(line, around + 1, 0))
    tri = ct.facing(p, tri, out[tri[:, 0]])
    return p, tri, np.stack([np.repeat(far, around + 1) / 100, np.tile(a, len(line)) * max(r.mean(), 4.) / 100 + seed], 1)


def root(points, thick, seed, count=60, wild=.35, **more):
    """limb() through points that strays; thick: radius at even places along it."""
    q = fo.way(points, count, wild * np.max(thick), seed, 2.6 * np.max(thick))
    return limb(q, np.interp(np.linspace(0, 1, count), np.linspace(0, 1, len(thick)), thick), seed, **more)


def board(line, out, wide, thick, rng, ragged=6.):
    """A plank along a line; out: where its broad side looks, at every point of the line."""
    line = np.asarray(line, float)
    n = len(line)
    d = unit(np.gradient(line, axis=0))
    out = unit(np.broadcast_to(np.asarray(out, float), (n, 3)))
    across = unit(np.cross(out, d))
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    own = rng.uniform(0, 40)
    wide = np.broadcast_to(np.asarray(wide, float), n)
    cols = np.linspace(-.5, .5, 5)
    cut = rng.uniform(0, ragged, (2, 5))
    w = cols[None] * wide[:, None] + .35 * noise(far[:, None] / 21 + own, cols[None] * 3, 0 * far[:, None])
    along = np.zeros((n, 5))
    along[0], along[-1] = cut[0], -cut[1]
    face = line[:, None] + w[..., None] * across[:, None] + along[..., None] * d[:, None]
    worn = .28 * noise(far[:, None] / 13 + own, w / 3.1, 0 * w + 2.)
    parts = []
    for side in (1, -1):
        p = face + ((side * thick / 2 + worn)[..., None]) * out[:, None]
        t = ct.quads(n, 5)
        q = p.reshape(-1, 3)
        parts.append((q, ct.facing(q, t, np.repeat(out, 5, 0)[t[:, 0]] * side), np.stack([np.repeat(far, 5) / 100 + own, w.ravel() / 100 + own], 1)))
    for col, sign in ((0, -1), (4, 1)):
        q = (face[:, col, None] + np.array((-.5, .5))[None, :, None] * thick * out[:, None]).reshape(-1, 3)
        t = ct.quads(n, 2)
        parts.append((q, ct.facing(q, t, np.repeat(across, 2, 0)[t[:, 0]] * sign), np.stack([np.repeat(far, 2) / 100 + own, np.tile((0, thick / 100), n) + own], 1)))
    for row, sign in ((0, -1), (n - 1, 1)):
        q = (face[row, :, None] + np.array((-.5, .5))[None, :, None] * thick * out[row]).reshape(-1, 3)
        t = ct.quads(5, 2)
        parts.append((q, ct.facing(q, t, np.tile(d[row] * sign, (len(t), 1))), np.stack([np.tile((0, .05), 5) + own, np.repeat(w[row], 2) / 100 + own], 1)))
    return merge(parts)


# ---------------------------------------------------------------- ships
def hull(t, u, size):
    """Where the skin of a ship is: t from stern (-1) to bow (1), u from the keel (0) to the rim (1). (points, looking outwards) of its right side."""
    long, beam, deep = size

    def at(t, u):
        full = np.maximum(1 - np.abs(t) ** 2.5, 0) ** .75
        belly = np.sin(np.clip(u, 0, 1.1) * np.pi / 2) ** (.62 + .9 * np.abs(t) ** 2)
        rise = deep * (.36 * np.abs(t) ** 3.4 + .06 * t * t)
        return np.stack([t * long / 2 + .055 * long * np.sign(t) * np.abs(t) ** 5 * np.clip(u, 0, 1.2) ** 1.4, beam / 2 * full * belly, rise + deep * np.clip(u, 0, 1.2) ** 1.75 * (1 + .34 * np.abs(t) ** 3)], -1)
    e = .01
    p = at(t, u)
    a, c = at(t + e, u) - at(t - e, u), at(t, u + e) - at(t, np.maximum(u - e, 0))
    n = np.cross(a, c)
    n = unit(n + 1e-9)
    return p, n * np.where(n[..., 1:2] < 0, -1, 1)


def ship(seed, size=(1900., 540., 235.), rows=11, ribs=19, gone=.18, skin=True, head=True, wreck=(.15, .42)):
    """wreck: where on the left side it has been broken open, and how far round."""
    rng = np.random.default_rng(seed)
    long, beam, deep = size
    parts = []
    flip = lambda p, side: p * (1, side, 1)  # noqa: E731
    for side in (1, -1):
        if skin:
            for k in range(rows):
                u0, u1 = k / rows, (k + 1.18) / rows                          # each covers the rim of the one below
                t = -.985
                while t < .985:
                    piece = min(rng.uniform(.28, .62), .985 - t)
                    if .985 - t - piece < .12:
                        piece = .985 - t
                    ts = np.linspace(t, t + piece, 13)
                    mid = t + piece / 2
                    hole = side < 0 and abs(mid - wreck[0]) < wreck[1] * (.55 + .45 * np.sin(k * 1.9)) and k > 1
                    if not hole and rng.random() > gone * (k / rows) ** .8 * 1.7:
                        a, n = hull(ts, np.full(13, (u0 + u1) / 2), size)
                        lo, hi = hull(ts, np.full(13, u0), size)[0], hull(ts, np.full(13, u1), size)[0]
                        sag = rng.normal(0, 1.5) + (rng.uniform(4, 22) * np.linspace(0, 1, 13) ** 2 if rng.random() < .12 else 0)   # some have sprung loose
                        p = a + n * (2.2 + np.asarray(sag))[..., None] if np.ndim(sag) else a + n * (2.2 + sag)
                        parts.append(board(flip(p, side), flip(n, side), np.linalg.norm(hi - lo, axis=1), 3.4, rng, 26. if rng.random() < .4 else 5.))
                    t += piece + .004
        for i in range(ribs):
            t = -.93 + 1.86 * i / (ribs - 1) + rng.normal(0, .006)
            top = 1.06 if rng.random() < .55 else rng.uniform(.45, .95)
            us = np.linspace(.0, top, 17)
            a, n = hull(np.full(17, t), us, size)
            p = a - n * 7.
            parts.append(board(flip(p, side), np.tile((1., 0, 0), (17, 1)), 13., 11., rng, 10.))
        ts = np.linspace(-.97, .97, 60)
        for a, z in ((-.97, .1), (.1, .97)):
            if side > 0 or a < 0:
                q = hull(np.linspace(a, z, 30), np.full(30, 1.), size)
                parts.append(board(flip(q[0] + (0, 0, 4), side), (0, 0, 1.), 17., 9., rng, 30.))
    ts = np.linspace(-1., 1., 50)
    keel = hull(ts, np.zeros(50), size)[0]
    parts.append(board(keel - (0, 0, 9), (0, 1., 0), 30., 19., rng, 1.))
    for sign in (1, -1):                                                               # the posts at both ends rise out of the keel and curl inwards
        line = hull(np.full(16, sign * 1.), np.linspace(0, 1, 16), size)[0] + np.linspace((sign * 4, 0, -9), (sign * 6, 0, 0), 16)
        at, d, bend = line[-1], unit(line[-1] - line[-3]), 0.
        rest, much = [], (1.05 if sign > 0 else .8) * deep / 22
        for i in range(22):                                                            # first straight on, then ever more round
            bend += np.radians(-1.5 + 1.05 * i) * -sign
            way = np.array((d[0] * np.cos(bend) + d[2] * np.sin(bend), 0, d[2] * np.cos(bend) - d[0] * np.sin(bend)))
            at = at + way * much
            rest.append(at)
            if abs(bend) > 2.1:
                break
        line = np.vstack([line, rest])
        d = unit(np.gradient(line, axis=0))
        parts.append(board(line, np.cross(d, Y), np.linspace(17, 12, len(line)), 22., rng, 2.))
        if sign > 0 and head:                                                          # its bow carries the antlers of the beast they once called upon
            top = line[int(np.argmax(line[:, 2]))]
            for s_ in (1, -1):
                main = [top, top + (-14, 24 * s_, 26), top + (-40, 46 * s_, 62), top + (-46, 50 * s_, 112), top + (-24, 58 * s_, 150)]
                parts.append(root(main, (6.5, 6, 5, 3.6, 1.2), seed + s_, 34, .12, around=10, ridge=.06))
                parts.append(root([main[2], main[2] + (-34, 10 * s_, 24), main[2] + (-52, 6 * s_, 66)], (4., 3., .9), seed + 3 + s_, 20, .1, around=9, ridge=.06))
                parts.append(root([main[1], main[1] + (24, 12 * s_, 22), main[1] + (36, 12 * s_, 56)], (4., 2.8, .9), seed + 6 + s_, 18, .1, around=9, ridge=.06))
    for t in (-.62, -.30, .04, .36, .64):                                              # beams across, what is left of the deck
        if rng.random() < .75:
            a = hull(np.array([t]), np.array([.78]), size)[0][0]
            half = a[1] - 6
            line = np.linspace((a[0], -half, a[2]), (a[0], half * (1 if rng.random() < .7 else .2), a[2] - rng.uniform(0, 12)), 9)
            parts.append(board(line, (0, 0, 1.), 18., 13., rng, 24.))
    for _ in range(7 if skin else 2):
        x0 = rng.uniform(-.55, .2) * long / 2
        y0 = rng.uniform(-.3, .3) * beam
        z0 = hull(np.array([.0]), np.array([.78]), size)[0][0][2] + 9
        yaw = rng.normal(0, .06)
        n = 9
        line = np.stack([x0 + np.linspace(0, rng.uniform(190, 420), n) * np.cos(yaw), y0 + np.linspace(0, 300, n) * np.sin(yaw), np.full(n, z0) - rng.uniform(0, 26) * np.linspace(0, 1, n)], 1)
        parts.append(board(line, (0, 0, 1.), 24., 4., rng, 26.))
    if head:
        parts.append(root([(30, 0, 18), (48, 6, 260), (40, 24, 520), (74, 40, 690)], (17, 15, 12, 8), seed + 11, 40, .03, around=16, ridge=.05))   # the stump of its mast
    return merge(parts)


def mooring(seed):
    """Posts in the mud with a rag of rope."""
    rng = np.random.default_rng(seed)
    parts = []
    for k in range(5):
        x, y, high = rng.uniform(-95, 95), rng.uniform(-60, 60), rng.uniform(130, 300)
        lean = rng.normal(0, .09, 2) * high
        parts.append(root([(x, y, -90), (x + lean[0] * .4, y + lean[1] * .4, high * .4), (x + lean[0], y + lean[1], high)], (12, 11, 9.5), seed * 7 + k, 26, .04, around=14, ridge=.07))
        top = np.array((x + lean[0], y + lean[1], high))
        parts.append(moved(lath([(0, 3), (6, 2), (9.6, -1), (9.8, -8)], 14, .8, k), top))
        if k < 3:
            for r in range(4):
                g = np.linspace(0, 2 * np.pi, 22)
                parts.append(limb(np.stack([x + lean[0] * .62 + 11.6 * np.cos(g), y + lean[1] * .62 + 11.6 * np.sin(g), high * .62 + r * 3.1 + 1.2 * np.sin(g)], 1), 1.6, r, 7, .1))
    return merge(parts)


# ---------------------------------------------------------------- stone
def slab(size, rng, scale=2.4, rough=1., cuts=(), marks=True, turn=np.eye(3), at=(0, 0, 0), bite=False):
    """stone() of foe_mesh.py so much larger, standing on its lower end at z = 0. size: half lengths across, thick, up; bite: a round piece is out of its side."""
    small = np.array(size) / scale
    p, tri, _ = fo.stone(np.zeros(3), np.eye(3), small, rng, 1.4, rough, [(np.array(a) / scale, n) for a, n in cuts], marks, bite=bite)
    # uv: how much of a sign is cut there, and metres above its foot; the signs glow (stele() in realm_paint.py)
    uv = np.stack([fo.signs(p[:, 0], p[:, 2], small) * (np.abs(np.abs(p[:, 1]) - small[1]) < 2.6) * marks, (p[:, 2] * scale + size[2]) / 100], 1)
    p = p[:, (1, 0, 2)] * scale                                                         # its face looks ahead
    return (p + (0, 0, size[2])) @ np.asarray(turn).T + np.array(at, float), tri[:, ::-1], uv


def stele(kind):
    rng = np.random.default_rng(100 + ord(kind))
    if kind == 'A':
        return merge([slab((78, 21, 235), rng, 2.5, 1.1, [((60, 0, 210), (1, 0, 1.2)), ((-78, 0, 190), (-1, 0, .3))], bite=True)])
    if kind == 'B':
        return merge([slab((105, 27, 345), rng, 3.2, 1.2, [((-70, 0, 320), (-.8, 0, 1.)), ((100, 0, 60), (1, 0, -.15))])])
    if kind == 'C':
        return merge([slab((66, 19, 150), rng, 2.2, 1.2, [((10, 0, 90), (.55, 0, 1.)), ((-60, 0, 120), (-1, 0, .6))])])
    if kind == 'D':                                                                     # three of them that have grown together
        parts = [slab((60, 18, 190), rng, 2.3, 1.1, [((40, 0, 160), (1, 0, 1.))], turn=ct.tilt(4, 12, 6), at=(0, -70, -30)), slab((74, 20, 260), rng, 2.6, 1.1, [((-60, 0, 230), (-1, 0, 1.))], turn=ct.tilt(-3, -8, -5), at=(24, 34, -30)),
                 slab((44, 16, 120), rng, 2., 1.1, [((10, 0, 80), (.6, 0, 1.))], turn=ct.tilt(9, 30, 16), at=(-30, 118, -24))]
        return merge(parts)
    return merge([slab((190, 52, 610), rng, 5.4, 1.4, [((150, 0, 560), (1, 0, .9)), ((-190, 0, 420), (-1, 0, .12))])])      # E: as high as a house


def courses(a, b, tops, holes, rng, thick=58., course=46., cell=15., wear=1.4):
    """A wall of worn blocks from a to b (x, y). tops(s): how high it still stands, s cm from a; holes: (from, to, lower, upper), with a lintel."""
    a, b = np.array(a, float), np.array(b, float)
    long = np.linalg.norm(b - a)
    way = (b - a) / long
    yaw = np.degrees(np.arctan2(way[1], way[0]))
    parts, row, foot = [], 0, 0.
    while foot < 1400:
        tall = course * rng.uniform(.74, 1.26)                                          # no two rows are equally high
        s = -rng.uniform(0, 70) if row % 2 else 0.
        any_ = False
        while s < long - 8:
            wide = rng.uniform(44, 142)
            if s + wide > long - 30:
                wide = long - s
            s0, s1 = max(s, 0), min(s + wide, long)
            mid, z = (s0 + s1) / 2, foot + tall / 2
            for lo, hi, low, up in holes:
                if low < z < up and s0 < hi and s1 > lo:
                    if mid < (lo + hi) / 2:
                        s1 = min(s1, lo)
                    else:
                        s0 = max(s0, hi)
            if s1 - s0 > 14 and z < tops((s0 + s1) / 2) + rng.normal(0, 16):
                any_ = True
                at = a + way * (s0 + s1) / 2
                high = z >= tops((s0 + s1) / 2) - 60
                loose = 3.2 if high else 1.2
                turn = ct.tilt(rng.normal(0, .35) * loose, yaw + rng.normal(0, .5) * loose, rng.normal(0, .4) * loose)
                at = at + np.array((-way[1], way[0])) * rng.normal(0, 2.6)                    # some stand out of the wall, some lie back in it
                size = (s1 - s0 - rng.uniform(.5, 3.), thick + rng.uniform(-6, 7), tall - rng.uniform(.4, 2.4))
                if high and rng.random() < .6:                                               # what lies open at the top has burst
                    parts.append(split((size[0] * 1.05, size[1] * 1.05, size[2] * 1.12), (at[0], at[1], z - 2.), rng, turn, 13, 1.1))
                else:
                    parts.append(block(size, np.array((at[0], at[1], z)), rng, turn, cell, wear * rng.uniform(.8, 1.9)))
            s += wide
        row, foot = row + 1, foot + tall
        if not any_:
            break
    for lo, hi, low, up in holes:
        if tops((lo + hi) / 2) > up:
            at = a + way * (lo + hi) / 2
            parts.append(block((hi - lo + 74, thick + 12, 40.), np.array((at[0], at[1], up + 18)), rng, ct.tilt(rng.normal(0, .5), yaw), 11., 1.6))
            if low > 20:
                parts.append(block((hi - lo + 40, thick + 14, 16.), np.array((at[0], at[1], low)), rng, ct.tilt(0, yaw), 11., 1.4))
    return parts


def split(size, at, rng, turn=None, cells=13, hewn=.35):
    """A stone that has burst: planes from all sides have cut it, so it has edges and faces of every size, and the faces are rough. hewn: how much of the block it once was is left."""
    q, tri = ct.box((cells,) * 3)
    size = np.array(size, float)
    p = (q - .5) * size
    way = unit(rng.normal(0, 1, (15, 3)) * (1, 1, .8))
    for k, w in enumerate(way):
        reach = (np.abs(w) * size / 2).sum()
        far = np.maximum((p @ w) - reach * (rng.uniform(.50, .74) if k < 11 else rng.uniform(.40, .52)) * (1 + hewn * rng.random()), 0)
        p = p - far[:, None] * w
    n = unit(p / size + 1e-6)
    own, r = rng.uniform(0, 400), size.min()
    fine = noise(p[:, 0] / (r * .42) + own, p[:, 1] / (r * .42), p[:, 2] / (r * .42)) * .050 + noise(p[:, 0] / (r * .15) + own, p[:, 1] / (r * .15), p[:, 2] / (r * .15)) * .024
    p = p + n * (fine * r)[:, None]
    p = p @ turn.T if turn is not None else p
    return p + np.array(at, float), tri


def rubble(rng, count, spread, at=(0, 0)):
    """Fallen stones: the large ones half in the ground, splinters round each of them."""
    parts = []
    for _ in range(count):
        size = rng.uniform((38, 32, 26), (112, 76, 60)) * rng.choice((.6, 1.), p=(.45, .55))
        x, y = at[0] + rng.normal(0, spread[0]), at[1] + rng.normal(0, spread[1])
        parts.append(split(size, (x, y, size[2] * rng.uniform(.02, .26)), rng, ct.tilt(rng.normal(0, 18), rng.uniform(0, 360), rng.normal(0, 18))))
        for _ in range(3):
            r = rng.uniform(5, 15)
            g = rng.uniform(0, 2 * np.pi)
            parts.append(split(r * rng.uniform((1.2, .9, .6), (2.1, 1.5, 1.)), (x + np.cos(g) * size[0] * rng.uniform(.5, .9), y + np.sin(g) * size[0] * rng.uniform(.5, .9), r * .15), rng, ct.tilt(rng.normal(0, 25), rng.uniform(0, 360), rng.normal(0, 25)), 6))
    return parts


def ragged(seed, high, low, wide=260., lean=0.):
    """How high a wall still stands at s."""
    return lambda s: low + (high - low) * float(np.clip(.62 + 1.1 * noise(np.array(s / wide + seed), np.array(seed * 1.7), np.array(.5)) + lean * (s / 400. - 1), 0, 1))


def house_a(wood=False):
    """One room, its door ahead (+x), half of the roof still there."""
    rng = np.random.default_rng(5)
    x, y = 330., 430.
    if wood:
        parts = [root([(-x - 50, k + rng.uniform(-8, 8), 352), (0, k, 366 + rng.uniform(-5, 5)), (x + 50 if k > -120 else 40, k + rng.uniform(-14, 14), 350 if k > -120 else 240)], (13, 12, 11), k * .1, 26, .05, around=12, ridge=.07) for k in (-330, -150, 30, 210, 380)]
        parts += [board(np.linspace((60 + 34 * k, -y + 20, 40), (64 + 34 * k, -y + 60, 300), 9), (-1, .1, .2), 27, 4., rng, 16.) for k in (0, 1, 3)]
        return merge(parts)
    parts = courses((x, -y), (x, y), ragged(3, 400, 330), [(360, 500, 0, 236), (120, 200, 120, 220), (660, 740, 120, 220)], rng)
    parts += courses((-x, -y), (-x, y), ragged(5, 380, 300), [(380, 470, 120, 225)], rng)
    parts += courses((-x + 30, -y), (x - 30, -y), ragged(8, 330, 60, 300, -.3), [], rng) + courses((-x + 30, y), (x - 30, y), ragged(11, 390, 340), [(260, 350, 120, 225)], rng)
    for i in range(7):                                                                    # slabs of the roof, laid like scales
        for j in range(5):
            if j < 4 - .5 * i + rng.uniform(-.5, 1.6) and i > 0:
                at = np.array((-x - 20 + j * 168 + rng.uniform(-8, 8) + 60, y + 30 - i * 128 + rng.uniform(-6, 6), 392 + 5 * j + rng.uniform(-3, 3)))
                parts.append(block((196, 142, 11), at, rng, ct.tilt(rng.normal(-1.5, 1.5), rng.normal(0, 2), rng.normal(4, 1.5)), 14., 1.2))
    return merge(parts + rubble(rng, 13, (150, 90), (-40, -y + 120)) + rubble(rng, 6, (60, 120), (x + 110, -210)))


def house_b():
    """Two floors high and narrow, gables, no roof."""
    rng = np.random.default_rng(9)
    x, y = 290., 300.
    gable = lambda s: 640 + 250 * (1 - abs(s - y) / y) - 60 * max(0., np.sin(s / 71.))  # noqa: E731
    parts = courses((x, -y), (x, y), gable, [(232, 368, 0, 250), (90, 160, 360, 480), (440, 510, 360, 480)], rng)
    parts += courses((-x, -y), (-x, y), lambda s: min(gable(s), 300 + .9 * s), [(270, 340, 360, 480)], rng)
    parts += courses((-x + 30, -y), (x - 30, -y), ragged(4, 640, 380, 240), [(210, 290, 130, 240), (210, 290, 380, 480)], rng) + courses((-x + 30, y), (x - 30, y), ragged(7, 660, 520), [(210, 290, 380, 480)], rng)
    parts += [block((44, 640, 20), np.array((x + 6, 0, 318)), rng, None, 12., 1.4), block((640 - 60, 44, 20), np.array((0, y + 6, 318)), rng, None, 12., 1.4)]
    return merge(parts + rubble(rng, 16, (170, 130), (0, 0)) + rubble(rng, 8, (110, 60), (-60, -y - 120)))


def tower_ruin():
    """Round, broken off; one sees it from afar."""
    rng = np.random.default_rng(12)
    parts, r = [], 430.
    row = 0
    while row < 40:
        z = (row + .5) * 48.
        lean = 1 - .10 * z / 1700
        n = 22
        for k in range(n):
            g = 2 * np.pi * (k + .5 * (row % 2)) / n + .02 * row
            top = 1500 + 520 * noise(np.array(np.cos(g) * 1.3), np.array(np.sin(g) * 1.3), np.array(2.2)) + 420 * np.cos(g - 2.2)
            door = z < 270 and abs(np.arctan2(np.sin(g), np.cos(g))) < .19
            slit = row % 9 in (6, 7) and (k + row // 9 * 3) % 6 == 0
            if z > top or door or slit:
                continue
            at = np.array((np.cos(g), np.sin(g), 0)) * r * lean + (0, 0, z)
            parts.append(block((66, 2 * np.pi * r * lean / n - 2 + rng.uniform(-3, 3), 46.6), at, rng, ct.tilt(rng.normal(0, .5), np.degrees(g) + rng.normal(0, .7), rng.normal(0, .5)), 17., 1.5))
        if row in (17, 30):
            for k in range(n):
                g = 2 * np.pi * (k + .3) / n
                parts.append(block((30, 2 * np.pi * (r + 40) / n - 2, 18), np.array((np.cos(g), np.sin(g), 0)) * (r * lean + 38) + (0, 0, z - 24), rng, ct.tilt(0, np.degrees(g)), 14., 1.4)) if z < 1300 + 420 * np.cos(g - 2.2) else None
        row += 1
    parts.append(block((76, 200, 42), np.array((r - 4, 0, 292)), rng, None, 12., 1.5))
    return merge(parts + rubble(rng, 22, (230, 230), (-280, 520)))


def wall_low():
    rng = np.random.default_rng(21)
    return merge(courses((0, -480), (0, 480), ragged(2, 215, 60, 190), [], rng, 52.) + rubble(rng, 9, (60, 260), (70, 60)))


def street_arch():
    """Over the lane: 4.6 m wide."""
    rng = np.random.default_rng(23)
    parts = courses((0, -640), (0, -235), lambda s: 590 if s > 210 else 330 + 1.1 * s, [], rng, 96.) + courses((0, 235), (0, 640), lambda s: 590 if s < 170 else 760 - s * 1.35, [], rng, 96.)
    n = 15
    for k in range(n):
        g = np.pi * (k + .5) / n
        parts.append(block((104, 88, 2 * 280 * np.sin(np.pi / n / 2) - 1.5), np.array((0, -np.cos(g) * 278, 268 + np.sin(g) * 278)), rng, ct.tilt(0, 0, 0) @ np.array(((1, 0, 0), (0, -np.cos(g), np.sin(g)), (0, -np.sin(g), -np.cos(g)))).T @ np.eye(3), 13., 1.4))
    for k in range(6):                                                                    # over the round of it, and in the corners beside it
        parts.append(block((92, 116, 44), np.array((0, -330 + 118 * k, 612)), rng, ct.tilt(rng.normal(0, .6), rng.normal(0, 1)), 14., 1.6))
    for side in (-1, 1):
        for k, (y, z) in enumerate(((262, 566), (222, 566), (268, 520), (290, 474))):
            parts.append(block((90, 92, 45), np.array((0, side * y, z)), rng, ct.tilt(rng.normal(0, .5), 0), 14., 1.4))
    return merge(parts)


def dyke():
    """Ten metres of a dam one can walk on, its stones fallen out at the sides."""
    rng = np.random.default_rng(31)
    parts = []
    for k in range(9):
        for side in (-1, 1):
            for r in range(4):
                if rng.random() < .93 - .16 * (r == 3):
                    parts.append(block((114, 72, 45), np.array((-480 + 120 * k + 58 * (r % 2), side * (184 - 15 * r + rng.uniform(-5, 5)), -10 + 46 * r)), rng, ct.tilt(rng.normal(0, 1), rng.normal(0, 1.6), rng.normal(0, 1)), 15., 1.6))
    for k in range(8):
        for j in range(3):
            parts.append(block((130, 104, 26), np.array((-465 + 132 * k + rng.uniform(-3, 3) + 30 * (j == 1), -106 + 106 * j, 150 + rng.uniform(-4, 3))), rng, ct.tilt(rng.normal(0, 1.2), rng.normal(0, 1.4), rng.normal(0, 1.2)), 14., 1.5))
    core = np.array([(x, y, z) for x in (-515., 515.) for y in (-150., 150.) for z in (-60., 134.)])
    box = np.array([(0, 1, 3), (0, 3, 2), (4, 7, 5), (4, 6, 7), (0, 5, 1), (0, 4, 5), (2, 3, 7), (2, 7, 6), (1, 5, 7), (1, 7, 3)])
    parts.append((core, box))
    return merge(parts + rubble(rng, 12, (300, 40), (0, 270)) + rubble(rng, 10, (300, 40), (0, -270)))


def paving(kind):
    rng = np.random.default_rng(50 + kind)
    return merge([block(((190, 120, 15), (140, 150, 15), (110, 95, 15))[kind], np.zeros(3), rng, None, 11., 1.8)])


def pebble(r, at, rng):
    """One stone that water has rounded; r: its three half axes. Points, triangles, uv as STONES in realm_paint.py wants it."""
    a, b = np.meshgrid(np.linspace(0, np.pi, 9), np.linspace(0, 2 * np.pi, 13), indexing='ij')
    d = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1).reshape(-1, 3)
    k = rng.uniform(0, 90)
    d = np.sign(d) * np.abs(d) ** .86 * (1 + .16 * noise(d[:, 0] * 1.4 + k, d[:, 1] * 1.4, d[:, 2] * 1.4) + .06 * noise(d[:, 0] * 3.7 + k, d[:, 1] * 3.7, d[:, 2] * 3.7))[:, None]
    q = d * r @ ct.tilt(rng.normal(0, 14), rng.uniform(0, 360), rng.normal(0, 14)).T
    p = q + np.array(at, float)
    tri = ct.quads(9, 13)
    return p, ct.facing(p, tri, q[tri].mean(1)), np.stack([np.full(len(p), -rng.uniform(.01, .99)), p[:, 2] / 100], 1)


def gravel(seed, count, spread, big):
    """A patch of loose stones, thick in its middle: the large ones first, the small ones between them."""
    rng = np.random.default_rng(seed)
    parts, taken = [], []
    for k in range(count * 6):
        if len(parts) >= count:
            break
        r = big * (.16 + .84 * (1 - len(parts) / count) ** 2.6 * rng.uniform(.6, 1.))
        x, y = rng.normal(0, spread, 2) * (1.5, 1.)
        if any((x - a) ** 2 + (y - b) ** 2 < (.80 * (r + c)) ** 2 for a, b, c in taken):
            continue
        taken.append((x, y, r))
        parts.append(pebble(np.array((r * rng.uniform(.95, 1.3), r * rng.uniform(.75, 1.), r * rng.uniform(.45, .70))), (x, y, r * rng.uniform(-.05, .28)), rng))
    return merge(parts)


def heap(seed, count, spread):
    """What has fallen off a wall: broken blocks upon each other and small stuff round them."""
    rng = np.random.default_rng(seed)
    parts = []
    for k in range(count):
        size = rng.uniform((26, 20, 15), (78, 48, 40)) * (1.1 - .55 * k / count)
        x, y = rng.normal(0, spread * (.35 + .65 * k / count), 2) * (1.4, .8)
        high = max(0., 1 - np.hypot(x / 1.4, y / .8) / spread) * 34
        turn = ct.tilt(rng.normal(0, 20), rng.uniform(0, 360), rng.normal(0, 20))
        parts.append(split(size * 1.15, (x, y, high * rng.uniform(.2, 1.) + size[2] * .10), rng, turn, 13, .9 if rng.random() < .3 else .3))
    for k in range(count * 7):                                                             # splinters, more and smaller ones further out
        r = rng.uniform(2, 9) * (1 - .4 * k / (count * 7))
        parts.append(split(r * rng.uniform((1.4, 1., .7), (2.5, 1.8, 1.3)), (*rng.normal(0, spread * (.7 + .5 * k / (count * 7)), 2) * (1.6, 1.1), r * .25), rng, ct.tilt(rng.normal(0, 30), rng.uniform(0, 360), rng.normal(0, 30)), 5))
    return merge(parts)


def jars():
    """What was left behind at a door."""
    rng = np.random.default_rng(41)
    parts = []
    for k, (x, y, s, how) in enumerate(((0, 0, 1., 0), (58, 26, .72, 0), (-34, 62, .84, 0), (40, -58, .8, 1), (-60, -28, .55, 0), (92, -20, .5, 1))):
        shape = [(0, 0), (15, 0), (19, 4), (28, 22), (32, 42), (28, 62), (17, 76), (13, 82), (16, 88), (17, 90), (14, 89), (11, 82), (12, 70), (0, 60)]
        broken = (lambda p, k=k: ~((p[:, 2] > 44 + 14 * np.sin(k * 2)) & (p[:, 0] > 2 + 4 * np.sin(k)))) if k in (2, 4) else None
        part = lath(fo.way([(a, 0, b) for a, b in shape], 46)[:, (0, 2)], 44, .7, k * 3., broken)
        turn = ct.tilt(82, rng.uniform(0, 360), rng.uniform(0, 360)) if how else ct.tilt(rng.normal(0, 2), rng.uniform(0, 360))
        parts.append(moved(part, (x, y, 26 * s if how else -3), turn, s))
    return merge(parts)


# ---------------------------------------------------------------- roots
def root_arch(seed):
    """Roots that come out of the ground on one side, cross overhead and go into the ground on the other: about 15 m wide."""
    rng = np.random.default_rng(seed)
    parts = []
    for k in range(5):
        half, high, x = rng.uniform(640, 860), rng.uniform(620, 900), rng.uniform(-220, 220)
        s_ = rng.choice((-1, 1))
        pts = [(x + rng.uniform(-160, 160), -s_ * (half + 120), -260), (x + rng.uniform(-90, 90), -s_ * half, 180), (x + rng.uniform(-90, 90), -s_ * half * .62, high * .82), (x + rng.uniform(-60, 60), 0, high), (x + rng.uniform(-90, 90), s_ * half * .64, high * .78), (x + rng.uniform(-120, 120), s_ * half * 1.02, 120), (x, s_ * (half + 160), -260)]
        big = rng.uniform(34, 78) if k else 92
        parts.append(root(pts, (big * 1.25, big * 1.1, big, big * .8, big * .72, big * .9, big), seed * 3 + k, 90, .30, around=30))
        for _ in range(4):                                                              # thin ones hang down from it
            i = rng.integers(2, 5)
            a = np.array(pts[i]) + rng.normal(0, 40, 3)
            long = rng.uniform(120, 330)
            parts.append(root([a, a + (rng.normal(0, 30), rng.normal(0, 30), -long * .5), a + (rng.normal(0, 40), rng.normal(0, 40), -long)], (8, 5, 1.), seed + k * 7.7 + _, 26, .7, around=8))
    return merge(parts)


def root_low(seed):
    """One that crawls over the ground, twelve metres of it; its arches are high enough to hide behind."""
    rng = np.random.default_rng(seed)
    parts = []
    for k in range(4):
        y = rng.uniform(-90, 90)
        x, pts, down = -620., [(-660., y, -60.)], False
        while x < 520:                                                                  # some of its arches are long and flat, some steep, and in between it is in the ground for a while
            x += rng.uniform(90, 330)
            pts.append((x, y + rng.uniform(-150, 150), rng.uniform(-70, -20) if down else rng.uniform(15, 130)))
            down = not down if rng.random() < .75 else down
        pts.append((x + 120, y + rng.uniform(-60, 60), -90.))
        big = rng.uniform(20, 38) if k else 56
        parts.append(root(pts, (big * .5, big, big * 1.05, big, big * .85, big * .7, big * .3), seed * 5 + k, 90, .35, around=26))
    return merge(parts)


def root_fall(seed):
    """A curtain down a wall of rock, nine metres high. The rock is behind it (-x)."""
    rng = np.random.default_rng(seed)
    parts = []
    for k in range(15):
        y = -430 + 62 * k + rng.uniform(-30, 30)
        big = rng.uniform(9, 34)
        pts = [(-160, y * .7 + rng.uniform(-50, 50), 940 + rng.uniform(-60, 80)), (-20, y * .8 + rng.uniform(-40, 40), 700), (rng.uniform(10, 50), y + rng.uniform(-50, 50), 400), (rng.uniform(10, 70), y * 1.05 + rng.uniform(-50, 50), 130), (rng.uniform(60, 190), y * 1.12 + rng.uniform(-50, 50), -50)]
        parts.append(root(pts, (big, big * 1.1, big, big * 1.15, big * .7), seed * 9 + k, 56, .5, around=18))
    return merge(parts)


def root_gate():
    """Shuts the way behind the disc: woven roots, 38 m wide and 11 m high."""
    rng = np.random.default_rng(77)
    parts = []
    for k in range(34):
        y = -1850 + 112 * k + rng.uniform(-50, 50)
        lean = rng.uniform(-330, 330)
        big = rng.uniform(26, 66)
        high = rng.uniform(860, 1160) - 120 * abs(y / 1850)
        pts = [(rng.uniform(-70, 70), y - lean * .5, -420), (rng.uniform(-50, 50), y - lean * .3, 60), (rng.uniform(-60, 60), y + lean * .1, high * .45), (rng.uniform(-60, 60), y + lean * .5, high * .8), (rng.uniform(-110, 110), y + lean * .8, high)]
        parts.append(root(pts, (big * 1.3, big * 1.15, big, big * .7, big * .16), k * 2.3, 60, .4, around=22))
    for k in range(24):                                                                    # others climb across them, out of the ground and up again
        y, long, side = rng.uniform(-1900, 1300), rng.uniform(600, 1900), rng.choice((-1, 1))
        big, high = rng.uniform(14, 44), rng.uniform(260, 980)
        y = y if side > 0 else y + 600
        pts = [(rng.uniform(-60, 60), y, -160), (rng.uniform(-70, 70), y + side * long * .22, high * .45), (rng.uniform(-70, 70), y + side * long * .5, high * rng.uniform(.8, 1.05)), (rng.uniform(-70, 70), y + side * long * .8, high * rng.uniform(.6, 1.1)), (rng.uniform(-70, 70), y + side * long, high * rng.uniform(.2, 1.2))]
        parts.append(root(pts, (big * 1.2, big, big * .8, big * .6, big * .2), 90 + k * 1.9, 80, .5, around=16))
    return merge(parts)


SHROOMS = dict(A=(27., 50.), B=(17., 54.), C=(13., 34.), D=(10., 26.), E=(7.5, 16.), F=(15., 42.))  # how wide a cap reaches from its middle, how high it stands


def shroom(which):
    """One fungus that shines: uv.x is how much, 0 on the stem. One by one, for each of a clump has to stand on the ground under its own foot (realm_place.py); its stem goes deep enough for a slope."""
    k = 'ABCDEF'.index(which) + 1
    rng = np.random.default_rng(k)
    parts = []
    for r, high in (SHROOMS[which],):
        x, y = rng.normal(0, 2, 2)
        shape = [(0, 0, .36), (.35, 0, .33), (.7, 0, .20), (.94, 0, .03), (1., 0, -.07), (.94, 0, -.10), (.6, 0, -.02), (.2, 0, .02), (.10, 0, -.02)]
        prof = np.maximum(fo.way(shape, 30)[:, (0, 2)], (0, -1.)) * r
        p, tri = lath(prof, 72, .03 * r, k * 2.)
        a, out = np.arctan2(p[:, 1], p[:, 0]), np.clip(np.hypot(p[:, 0], p[:, 1]) / r, 0, 1)
        under = np.repeat(np.arange(len(prof)) > np.argmax(prof[:, 0]), 73)
        # The rim waves and is torn here and there; gills run in under it
        wave = noise(np.cos(a) * 1.6 + 5 * k, np.sin(a) * 1.6, 0 * a) + .5 * noise(np.cos(a) * 4 + 5 * k, np.sin(a) * 4, 0 * a)
        p[:, :2] *= (1 + .20 * wave * out ** 2)[:, None]
        p[:, 2] += .17 * r * wave * out ** 3 + under * .035 * r * np.where(np.arange(len(p)) % 73 % 2, 1, -1) * np.sin(np.pi * out)
        lean = ct.tilt(rng.normal(0, 13), rng.uniform(0, 360), rng.normal(0, 9))
        parts.append(moved((p, tri, np.stack([np.where(under, .62 + .38 * out, .10 + .52 * out ** 2.5), np.full(len(p), rng.uniform())], 1)), (x, y, high), lean))
        q = root([(rng.normal(0, 1), rng.normal(0, 1), -30), (0, 0, 0), (x * .5 + rng.normal(0, 2), y * .5 + rng.normal(0, 2), high * .5), (x, y, high + .06 * r)], (r * .27 + 1.6, r * .26 + 1.4, r * .17 + 1., r * .20 + .9), k, 20, .2, around=14, ridge=.12)
        parts.append((q[0], q[1], np.stack([np.zeros(len(q[0])), np.full(len(q[0]), rng.uniform())], 1)))
    return merge(parts)


def reeds(seed, count=30, tall=(150., 265.), spread=30., plumes=.3):
    """Blades and stalks. uv: how far up, and a number of its own; plumes have 2 added to the first."""
    rng = np.random.default_rng(seed)
    parts = []
    for k in range(count):
        high = rng.uniform(*tall)
        foot = rng.normal(0, spread, 2)
        out = rng.normal(0, 1, 2)
        lean = unit(out + .8 * foot / spread) * high * rng.uniform(.05, .34)
        t = np.linspace(0, 1, 7)
        line = np.stack([foot[0] + lean[0] * t ** 2, foot[1] + lean[1] * t ** 2, high * (t - .13 * t ** 3) - 14], 1)
        side = unit(np.array((-out[1], out[0], 0.)))
        own = rng.uniform()
        plume = rng.random() < plumes
        w = np.interp(t, [0, .3, 1], [1.2, 1.9, .15]) * (.45 if plume else 1.)
        fold = unit(np.cross(side, Z)) * .35
        p = np.stack([line - side * w[:, None], line + fold * w[:, None], line + side * w[:, None]], 1).reshape(-1, 3)
        parts.append((p, ct.quads(7, 3), np.stack([np.repeat(t, 3), np.full(21, own)], 1)))
        if plume:
            # A loose tuft that hangs over to one side: many fine hairs, long at its foot and short at its tip
            top, d = line[-1], unit(line[-1] - line[-2])
            over = unit(np.array((lean[0], lean[1], 0.)) + rng.normal(0, .3, 3) * (1, 1, 0))
            n = 34
            u = (np.arange(n) + rng.uniform(0, 1, n)) / n      # 0 at its foot, 1 at its tip
            a = top + d * (30 * u - 24)[:, None] + over * (7 * u ** 2)[:, None]
            g = rng.uniform(0, 2 * np.pi, n)
            o = np.stack([np.cos(g), np.sin(g), rng.uniform(.1, .9, n)], 1) + over * .7 + d * .8
            o /= np.linalg.norm(o, axis=1, keepdims=True)
            long = (11 - 6.5 * u) * rng.uniform(.7, 1.25, n)
            flat = np.cross(o, d + rng.normal(0, .4, (n, 3)))
            flat *= (rng.uniform(.28, .50, n) / np.linalg.norm(flat, axis=1))[:, None]
            mid, end = a + o * (long * .55)[:, None], a + o * long[:, None] - np.array((0, 0, 1.)) * (long * .32)[:, None]
            q = np.stack([a, mid - flat, mid + flat, end], 1).reshape(-1, 3)
            i = np.arange(n)[:, None] * 4
            parts.append((q, np.stack([i + (0, 1, 2), i + (2, 1, 3)], 1).reshape(-1, 3), np.stack([2. + np.tile((0, .5, .5, 1.), n), np.full(4 * n, own)], 1)))
    return merge(parts)


def meadow(seed, count, tall, spread, plumes):
    """Grass as high as a knee, bent over by the wind it knows. uv as with the reeds."""
    rng = np.random.default_rng(seed)
    parts = []
    for k in range(count):
        high = rng.uniform(*tall)
        foot = rng.normal(0, spread, 2)
        g = rng.normal(0, 1.1) + .8
        out = np.array((np.cos(g), np.sin(g), 0.))
        reach = high * rng.uniform(.18, .75)
        t = np.linspace(0, 1, 5)
        line = np.stack([foot[0] + out[0] * reach * t ** 1.8, foot[1] + out[1] * reach * t ** 1.8, high * (t - .24 * t ** 2.6) - 5], 1)
        side = np.array((-out[1], out[0], 0.)) + rng.normal(0, .25, 3)
        plume = rng.random() < plumes
        w = np.interp(t, [0, .25, 1], [.42, .62, .05]) * (high / 60) ** .5 * (.5 if plume else 1.)
        p = np.stack([line - side * w[:, None], line + side * w[:, None]], 1).reshape(-1, 3)
        own = rng.uniform()
        parts.append((p, ct.quads(5, 2), np.stack([np.repeat(t, 2), np.full(10, own)], 1)))
        if plume:                                                                         # an ear of small seeds
            n = 16
            u = np.linspace(0, 1, n)
            a = line[-1] + (line[-1] - line[-2]) * (.9 * u - .5)[:, None]
            o = unit(rng.normal(0, 1, (n, 3)) + (0, 0, .4))
            q = np.stack([a - o * .35, a + o * (2.6 - 1.5 * u)[:, None] + (0, 0, 1.2), a + o * (1.9 - u)[:, None] - (0, 0, .5)], 1).reshape(-1, 3)
            parts.append((q, np.arange(3 * n).reshape(-1, 3), np.stack([2. + np.tile((0, 1., .6), n), np.full(3 * n, own)], 1)))
    return merge(parts)


# ---------------------------------------------------------------- what people put up along their street
def lantern():
    """A crooked post with an arm; what hangs from it is SM_Glow. The middle of the light: (0, 74, 262)."""
    rng = np.random.default_rng(71)
    parts = [root([(0, 0, -60), (3, -3, 110), (-3, 3, 240), (2, 12, 318)], (9.5, 8.5, 7.5, 5.5), 4, 34, .06, around=14, ridge=.08), root([(1, 8, 296), (0, 44, 322), (0, 74, 312)], (5.2, 4.2, 3.), 9, 16, .06, around=10, ridge=.08),
             root([(-1, 3, 236), (0, 24, 262), (0, 44, 318)], (3.2, 2.8, 2.4), 13, 14, .05, around=8, ridge=.06)]
    parts.append(limb([(0, 74, 312 - 5 * k) for k in range(6)], .9, 3, 6, .02))
    for k in range(7):                                                                     # a cage of twigs, like those the lamp bearers carry
        g = 2 * np.pi * k / 7 + rng.uniform(-.1, .1)
        t = np.linspace(-1, 1, 13)
        r = 11.5 * np.sqrt(np.maximum(1 - (.96 * t) ** 2, 0))
        parts.append(limb(np.stack([r * np.cos(g), 74 + r * np.sin(g), 262 - 23 * t], 1), .95 * rng.uniform(.8, 1.25), k, 7, .06))
    for z, r in ((250, 10.6), (274, 10.)):
        g = np.linspace(0, 2 * np.pi, 22)
        parts.append(limb(np.stack([r * np.cos(g), 74 + r * np.sin(g), z + 0 * g], 1), .8, z, 6, .05))
    return merge(parts)


def glow():
    p, tri = lath([(0, -13), (4.2, -10), (6.4, -3), (6., 4), (3.6, 10), (0, 13)], 20, .3, 2.)
    return p, tri, np.stack([np.ones(len(p)), np.full(len(p), .1)], 1)


def banner_pole():
    rng = np.random.default_rng(73)
    parts = [root([(0, 0, -80), (4, 3, 190), (-4, -2, 420), (1, 0, 640)], (8.5, 8, 7, 5), 21, 44, .05, around=14, ridge=.07), root([(4, -66, 588), (6, 0, 594), (5, 68, 586)], (3.4, 4., 3.2), 23, 18, .05, around=9, ridge=.06)]
    for side in (-1, 1):                                                                   # antlers on its top
        a = [(0, 0, 632), (0, side * 20, 654), (2, side * 30, 688), (0, side * 24, 716)]
        parts += [root(a, (3.6, 3.2, 2.4, .7), 30 + side, 18, .08, around=8, ridge=.05), root([a[1], (-4, side * 40, 668), (-3, side * 47, 690)], (2.4, 1.8, .5), 40 + side, 12, .08, around=7, ridge=.05)]
    for y in (-52, -26, 0, 26, 52):
        g = np.linspace(0, 2 * np.pi, 16)
        parts.append(limb(np.stack([5.5 + 5 * np.cos(g), y + rng.uniform(-3, 3) + 0 * g, 590 + 5 * np.sin(g)], 1), .8, y, 6, .02))
    return merge(parts)


def cloth(seed, wide=56., long=400.):
    """What hangs from a pole: torn below, with holes. Its upper edge lies at z = 586. uv: across and down, 0..1."""
    rng = np.random.default_rng(seed)
    n, m = 121, 33
    v, u = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing='ij')
    fold = np.sin(u * 17 + 2 * noise(u * 3, v * 1.5, seed + .3)) * (2.2 + 4.5 * (1 - v)) + 9 * noise(u * 2.2, v * 2.4, seed + .7)
    p = np.stack([8 + fold, (u - .5) * 2 * wide * (1 - .10 * v + .04 * np.sin(v * 5)), 586 - long * v - 7 * np.sin(np.pi * np.mod(u * 4, 1)) * (1 - v) ** 6], -1).reshape(-1, 3)
    tri = ct.quads(n, m)
    at = np.stack([u.ravel(), v.ravel()], 1)[tri].mean(1)
    end = .80 + .16 * noise(at[:, 0] * 3.1, 0 * at[:, 0] + seed, .2) + .16 * noise(at[:, 0] * 13, 0 * at[:, 0] + seed, .6) + .06 * noise(at[:, 0] * 60, at[:, 1] * 3, .1)
    hole = noise(at[:, 0] * 5.2 + seed, at[:, 1] * 13., 4.) + .35 * noise(at[:, 0] * 19, at[:, 1] * 50, 5.) + .5 * at[:, 1]
    return p, tri[(at[:, 1] < end) & (hole < .92)], np.stack([u.ravel(), v.ravel()], 1)


# ---------------------------------------------------------------- what the keeper sets up
# A pyre: a straight old sword with a guard like antlers, driven into a boulder that has split under it; loose stones and charred driftwood round its foot
UP = unit(np.array((.09, .07, 1.)))                                                        # how the sword stands
EDGE = unit(np.cross(UP, X))                                                               # where its edges look
GUARD = 116.                                                                               # cm along it from the ground to the guard


def pyre_stones():
    rng = np.random.default_rng(12)
    # A low boulder that the blade has cleft, and what has broken off it, ever smaller outwards
    parts = [split((44, 62, 46), (-15, 2, 5), rng, ct.tilt(-12, 9, 6), 21, .1), split((40, 56, 38), (15, -4, 3), rng, ct.tilt(14, -12, -8), 21, .1)]
    for k in range(46):
        far, g = 17 + 48 * (k / 46) ** .8 * rng.uniform(.8, 1.15), 2.39996 * k + rng.uniform(-.3, .3)
        r = rng.uniform(8., 15.) * (1.15 - .62 * k / 46)
        parts.append(split(r * rng.uniform((1.3, 1., .8), (2.0, 1.5, 1.25)), (far * np.cos(g), far * np.sin(g), 13 * max(0, 1 - far / 62) + r * .12), rng, ct.tilt(rng.normal(0, 24), rng.uniform(0, 360), rng.normal(0, 24)), 9, .15))
    taken = []
    for k in range(1500):                                                                  # a flat heap of what the water has washed round, the large ones first
        if len(taken) >= 190:
            break
        r = 9.5 * (.20 + .80 * (1 - len(taken) / 190) ** 2.2 * rng.uniform(.6, 1.))
        far, g = rng.uniform(26, 78) if r > 4 else rng.uniform(20, 86), rng.uniform(0, 2 * np.pi)
        x, y = far * np.cos(g), far * np.sin(g)
        if any((x - a) ** 2 + (y - c) ** 2 < (.74 * (r + e)) ** 2 for a, c, e in taken):
            continue
        taken.append((x, y, r))
        parts.append(pebble(np.array((r * rng.uniform(.95, 1.3), r * rng.uniform(.75, 1.), r * rng.uniform(.5, .75))), (x, y, 11 * max(0, 1 - far / 74) + r * rng.uniform(.0, .3)), rng))
    for _ in range(16):
        r, g, far = rng.uniform(4, 9), rng.uniform(0, 2 * np.pi), rng.uniform(30, 70)
        parts.append(split(r * rng.uniform((1.3, .9, .7), (2.2, 1.6, 1.1)), (far * np.cos(g), far * np.sin(g), 4.), rng, ct.tilt(rng.normal(0, 25), rng.uniform(0, 360), rng.normal(0, 25)), 7))
    return merge(parts)


def pyre_sword():
    """uv: across the blade from -1 to 1, or 3: bronze, 5: the wound grip, 7: charred wood; and metres above the ground (pyre() in realm_paint.py)."""
    rng = np.random.default_rng(14)
    of = lambda part, kind: (part[0], part[1], np.stack([np.full(len(part[0]), kind), part[0][:, 2] / 100], 1))  # noqa: E731
    top, turn = GUARD * UP, np.stack([np.cross(EDGE, UP), EDGE, UP], 1)
    s = np.linspace(0, GUARD - 4, 120)
    chip = lambda k: 1.3 * np.maximum(0, noise(s / 3.4, 0 * s + k, 0 * s + 3.) - .40)  # noqa: E731
    wide = 4.9 - .011 * s
    p, tri, _ = fo.plate(top, -UP, EDGE, np.stack([s, wide - chip(1.), wide - chip(8.), 1.05 - .003 * s], 1), .34)
    parts = [(p, tri, np.stack([np.clip(((p - top) @ EDGE) / 4.6, -1, 1), p[:, 2] / 100], 1))]
    for side in (-1, 1):
        a = [top + side * EDGE * 1., top + side * EDGE * 9 + UP * 1.5, top + side * EDGE * 17 + UP * 7, top + side * EDGE * 20.5 + UP * (17 + side)]
        parts.append(of(root(a, (2.3, 2.1, 1.7, .4), 50 + side, 34, .10, around=16, ridge=.05), 3.))
        parts.append(of(root([a[1] + side * EDGE * 3 + UP, top + side * EDGE * 14 - UP * 4, top + side * EDGE * 17 - UP * 10], (1.6, 1.2, .3), 60 + side, 18, .08, around=12, ridge=.05), 3.))
        parts.append(of(root([a[2], top + side * EDGE * 25 + UP * 9, top + side * EDGE * 29 + UP * 14], (1.4, 1., .3), 70 + side, 16, .08, around=12, ridge=.05), 3.))
    parts.append(of(moved(lath([(0, -3.4), (2.6, -3.), (3.4, -1.), (3.4, 1.4), (2.5, 3.)], 24, .12, 2.), top, turn), 3.))
    parts.append(of(moved(lath([(1.8, 2), (1.7, 6), (1.5, 12), (1.65, 18), (1.8, 23)], 20, .1, 5.), top, turn), 5.))
    g = np.linspace(0, 2 * np.pi * 9, 200)
    parts.append(of(limb(top + (1.75 * np.cos(g))[:, None] * turn[:, 0] + (1.75 * np.sin(g))[:, None] * EDGE + np.linspace(3, 22, 200)[:, None] * UP, .34, 1, 7, .02), 5.))
    parts.append(of(moved(lath([(1.7, 22), (3.1, 23.4), (3.5, 26), (2.7, 29), (1.1, 31), (0, 31.4)], 24, .25, 9.), top, turn), 3.))
    for k in range(7):                                                                     # driftwood, leaning against the boulder
        g = 2 * np.pi * (k + rng.uniform(-.25, .25)) / 7 + .4
        o, across = np.array((np.cos(g), np.sin(g), 0)), np.array((-np.sin(g), np.cos(g), 0))
        far = rng.uniform(46, 62)
        parts.append(of(root([o * far + across * rng.uniform(-14, 14) + (0, 0, 9), o * 32 + across * rng.uniform(-5, 5) + (0, 0, 21), o * 12 + (0, 0, rng.uniform(29, 38))], np.array((3.4, 3.1, 1.9)) * rng.uniform(.75, 1.2), 80 + k, 30, .22, around=14, ridge=.20), 7.))
    return merge(parts)


def pyre_coil():
    """Two ribbons of fire that wind up round the blade. uv: along them (the second one 2 further on), and across."""
    parts, n, m = [], 150, 7
    t, w = np.meshgrid(np.linspace(0, 1, n), np.linspace(-.5, .5, m), indexing='ij')
    for k, (turns, wide, high) in enumerate(((1.9, 34., 118.), (1.4, 26., 90.))):
        g = 2 * np.pi * (turns * t + .5 * k) + .8 * w
        r = 15. - 7. * t + 1.5 * noise(t * 5, 0 * t + k, 0 * t)
        up = 16 + (high - 16) * t + w * wide * (1.15 - .55 * t)
        p = up[..., None] * UP + (r * np.cos(g))[..., None] * np.cross(EDGE, UP) + (r * np.sin(g))[..., None] * EDGE
        parts.append((p.reshape(-1, 3), ct.quads(n, m), np.stack([t.ravel() + 2 * k, w.ravel() + .5], 1)))
    return merge(parts)


def cube(size, at=(0, 0, 0)):
    p = np.array([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * size + np.array(at, float)
    quad = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    p = np.vstack([p[list(q)] for q in quad])
    t = np.vstack([[(4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3)] for i in range(6)])
    away = (p[t].mean(1) - np.array(at))
    c = p[t]
    turn = (np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]) * away).sum(1) < 0
    t[turn] = t[turn][:, ::-1]
    return p, t, np.zeros((len(p), 2))


FLAME = (150., 150., 130.)  # the box round the fire of a pyre, on its lower side


def shard():
    parts = [root([(0, 0, -17), (1, 1, -6), (-2, 2, 6), (3, 1, 19)], (3.2, 2.9, 2.1, .4), 1., 34, .15, around=14, ridge=.07), root([(-1, 1, -4), (-7, 5, 4), (-8, 7, 13)], (2.1, 1.5, .3), 3., 20, .1, around=10, ridge=.07),
             root([(0, 1, 5), (6, -3, 10), (8, -4, 16)], (1.5, 1.1, .3), 5., 16, .1, around=9, ridge=.07)]
    return merge(parts)


def door_frame():
    rng = np.random.default_rng(61)
    parts = courses((0, -760), (0, -196), lambda s: 760, [], rng, 84., 52.) + courses((0, 196), (0, 760), lambda s: 760, [], rng, 84., 52.)
    for side in (-1, 1):
        for k in range(4):
            parts.append(block((112, 52, 80), np.array((0, side * 176, 40 + 81 * k)), rng, ct.tilt(rng.normal(0, .3), rng.normal(0, .4)), 9., 1.2))
    parts.append(block((118, 500, 62), np.array((0, 0, 356)), rng, None, 10., 1.4))
    for k in range(4):
        for j in range(4):
            parts.append(block((86, 98, 90), np.array((0, -150 + 100 * j + 40 * (k % 2) - 20, 432 + 91 * k)), rng, ct.tilt(rng.normal(0, .5), rng.normal(0, .8)), 13., 1.5))
    ring = np.linspace(0, 2 * np.pi, 40)                                                   # over the door the ring that is cut into all the stones here
    for r in (24, 15):
        parts.append(limb(np.stack([-58 + 0 * ring, r * np.cos(ring), 356 + r * np.sin(ring)], 1), 1.6, r, 8, .05)[:2])
        parts.append(limb(np.stack([58 + 0 * ring, r * np.cos(ring), 356 + r * np.sin(ring)], 1), 1.6, r, 8, .05)[:2])
    return merge(parts)


def door_leaf():
    """Origin at its hinges; it reaches 150 cm to +y."""
    rng = np.random.default_rng(63)
    parts = []
    for k in range(5):
        y = 15 + 29.6 * k
        parts.append(board(np.linspace((0, y, 4 + rng.uniform(0, 7)), (0, y, 320 - rng.uniform(0, 5)), 26), (1., 0, 0), 28.8, 8., rng, 3.))
    for z in (52, 168, 280):
        parts.append(board(np.linspace((6.5, 4, z), (6.5, 146, z), 9), (1., 0, 0), 21., 5.5, rng, 2.))
        parts.append(board(np.linspace((-6.5, 4, z), (-6.5, 146, z), 9), (-1., 0, 0), 21., 5.5, rng, 2.))
        for y in (17, 46, 76, 105, 134):
            for x in (9.5, -9.5):
                parts.append(moved(lath([(0, 2.4), (2.2, 1.6), (3.1, 0)], 10, .1), (x, y, z), np.stack([Z, Y, X * np.sign(x)], 1)))
    parts.append(board(np.linspace((7, 14, 66), (7, 138, 158), 12), (1., 0, 0), 17., 5., rng, 2.))
    parts.append(board(np.linspace((7, 14, 182), (7, 138, 270), 12), (1., 0, 0), 17., 5., rng, 2.))
    return merge(parts)


def mist_wall():
    """One even pane that fills the doorway of disc_gate() in realm_city.py. The mist is not its shape but what is seen in it, mist() in realm_paint.py: as if it were shut in behind glass.
    uv: how far across, -1 to 1 at the stone, and metres above the ground."""
    crown, _, half = 900., 0., 300.
    z = np.linspace(-60, crown + 8, 48)
    k = half / np.arccosh(1 + crown / half)
    wide = k * np.arccosh(1 + np.maximum(crown + 4 - np.maximum(z, 0), 0) / half) + 2
    u = np.linspace(-1, 1, 17)
    p = np.stack([np.zeros((48, 17)), wide[:, None] * u, np.repeat(z[:, None], 17, 1)], -1).reshape(-1, 3)
    t = ct.quads(48, 17)
    return p, ct.facing(p, t, np.tile((-1., 0, 0), (len(t), 1))), np.stack([np.tile(u, 48), p[:, 2] / 100], 1)


STONE, WOOD, OTHER = (.52, .56, .62), (.42, .35, .29), (.4, .6, .7)
MESHES = dict(
    SM_PropShipA=lambda: ship(7), SM_PropShipB=lambda: ship(19, (1450., 440., 200.), 9, 15, .30, True, True, (-.2, .30)), SM_PropShipRibs=lambda: ship(23, (1700., 500., 240.), 9, 17, 0., False, False),
    SM_PropSkiff=lambda: ship(29, (620., 170., 74.), 6, 8, .10, True, False, (.9, .0)), SM_PropMooring=lambda: mooring(3),
    SM_PropSteleA=lambda: stele('A'), SM_PropSteleB=lambda: stele('B'), SM_PropSteleC=lambda: stele('C'), SM_PropSteleD=lambda: stele('D'), SM_PropSteleE=lambda: stele('E'),
    SM_PropHouseA=house_a, SM_PropHouseAWood=lambda: house_a(True), SM_PropHouseB=house_b, SM_PropTower=tower_ruin, SM_PropWall=wall_low, SM_PropStreetArch=street_arch, SM_PropDyke=dyke,
    SM_SlabA=lambda: paving(0), SM_SlabB=lambda: paving(1), SM_SlabC=lambda: paving(2), SM_PropJars=jars,
    SM_PropRootArchA=lambda: root_arch(5), SM_PropRootArchB=lambda: root_arch(14), SM_PropRootLowA=lambda: root_low(6), SM_PropRootLowB=lambda: root_low(15), SM_PropRootFall=lambda: root_fall(8),
    SM_GravelA=lambda: gravel(1, 170, 52, 8.5), SM_GravelB=lambda: gravel(2, 130, 46, 13.), SM_GravelC=lambda: gravel(3, 210, 60, 5.5), SM_HeapA=lambda: heap(4, 13, 62), SM_HeapB=lambda: heap(5, 20, 84), SM_HeapC=lambda: heap(6, 9, 44),
    SM_ShroomA=lambda: shroom('A'), SM_ShroomB=lambda: shroom('B'), SM_ShroomC=lambda: shroom('C'), SM_ShroomD=lambda: shroom('D'), SM_ShroomE=lambda: shroom('E'), SM_ShroomF=lambda: shroom('F'),
    SM_ReedA=lambda: reeds(1), SM_ReedB=lambda: reeds(2, 24, (120., 215.), 26., .15), SM_ReedC=lambda: reeds(3, 36, (190., 310.), 36., .42),
    SM_MeadowA=lambda: meadow(1, 62, (34., 82.), 21., .16), SM_MeadowB=lambda: meadow(2, 48, (20., 52.), 19., .05), SM_MeadowC=lambda: meadow(3, 70, (48., 108.), 25., .24),
    SM_PropLantern=lantern, SM_Glow=glow, SM_PropBannerPole=banner_pole, SM_ClothA=lambda: cloth(3), SM_ClothB=lambda: cloth(8))
def chunk():
    """What flies when a stele strikes the floor (SiofraBits.cpp): a metre across, for it is made as small as it has to be there."""
    return merge([split((104, 78, 62), (0, 0, 0), np.random.default_rng(77), None, 7, .1)])


def cleaver():
    """The Wakecleaver as it is found: driven into the ground, leaning a little. z = 0 is the ground."""
    import cleaver_mesh as cm_
    import visitor_rig as vr
    d = np.array((.17, .06, -1.))
    d /= np.linalg.norm(d)
    e = np.cross(d, (0., 1., 0.))
    e /= np.linalg.norm(e)
    top = -88. * d
    held = [(p, t, np.column_stack([np.full(len(p), 3.), uv[:, 1]])) for p, t, uv in vr.grip(top, d, np.cross(d, e), e, 10.)]
    return cm_.merged([cm_.blade(top, d, e), cm_.collar(top, d, e)] + held)


KEPT = dict(SM_Cleaver=cleaver, SM_Chunk=chunk, SM_PyreStones=pyre_stones, SM_PyreSword=pyre_sword, SM_PyreCoil=pyre_coil, SM_LampFlame=lambda: cube(FLAME, (0, 0, FLAME[2] / 2)), SM_Shard=shard, SM_DoorFrame=door_frame, SM_DoorLeaf=door_leaf, SM_MistWall=mist_wall, SM_RootGate=root_gate)


def make(name):
    kept = name in KEPT
    p, tri, uv = (KEPT if kept else MESHES)[name]()
    n = sl.normals(p, tri)
    rm.OUT = THINGS if kept else rm.OUT
    rm.write(name, (p, uv, tri, n))
    lo, hi = p.min(0), p.max(0)
    size = max(hi[2] - lo[2], .55 * (hi[0] - lo[0]), .55 * (hi[1] - lo[1]))
    k = 620 / size
    span = max(hi[0] - lo[0], hi[1] - lo[1]) / 2 * 1.25
    mx, my = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    q = np.random.default_rng(1)
    count = 900000                                                                         # points all over the surface, not only where the mesh has some
    a, b, c = (p[tri[:, i]] for i in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    t = q.choice(len(tri), count, p=area / area.sum())
    u, v = q.random((2, count, 1))
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    pts = a[t] + u * (b[t] - a[t]) + v * (c[t] - a[t])
    face = np.cross(b - a, c - a)[t] / np.maximum(area[t], 1e-9)[:, None]
    pics = []
    for g in (0., 40., 90.):
        g = np.radians(g)
        right = np.array((-np.sin(g), np.cos(g), 0))
        mid = mx * right[0] + my * right[1]
        pics.append(sl.picture(pts, face, right, (0, 0, 1), (mid - span, lo[2] - 5, mid + span, hi[2] + 5), k, spread=1))
    sl.save(os.path.join(rm.SAVED, name + '.png'), sl.side_by_side(pics))
    return '%s %d triangles, from %s to %s' % (name, len(tri), np.round(lo).astype(int), np.round(hi).astype(int))


if __name__ == '__main__':
    os.makedirs(THINGS, exist_ok=True)
    os.makedirs(rm.SAVED, exist_ok=True)
    words = sys.argv[1:]
    todo = [n for n in list(MESHES) + list(KEPT) if not words or any(w in n for w in words)]
    with ProcessPoolExecutor(12) as pool:
        for line in pool.map(make, todo):
            print(line, flush=True)
