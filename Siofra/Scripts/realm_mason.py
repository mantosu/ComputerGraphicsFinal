"""How Halmere's masons worked: blocks with worn edges and broken corners, mouldings that follow a line, shafts like bound reeds, tracery, creepers. Used by realm_city.py. Needs numpy.

Everything returns (points, triangles, uv) as merge() in realm_props.py wants it: uv.x below zero is the number of a stone, uv.y the metres above its foot.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import court_mesh as ct  # noqa: E402
from cg_mesh import noise  # noqa: E402

LEVELS = 6


def _cube():
    q, tri = ct.box((LEVELS - 1,) * 3)
    return np.round(q * (LEVELS - 1)).astype(int), tri


INDEX, FACES = _cube()


def blocks(size, at, turn, rng, worn=1., shifted=1.3, leans=.5):
    """Many hewn blocks at once: edges rounded by hand and water, faces not quite flat, here and there a corner struck off."""
    size, at, turn = np.array(size, float), np.array(at, float), np.array(turn, float)
    res = []
    for k in range(0, len(size), 1500):
        res.append(_some(size[k:k + 1500], at[k:k + 1500], turn[k:k + 1500], rng, worn, shifted, leans))
    first, ps, ts, us = 0, [], [], []
    for p, t, u in res:
        ps.append(p)
        ts.append(t + first)
        us.append(u)
        first += len(p)
    return np.vstack(ps), np.vstack(ts), np.vstack(us)


def _some(size, at, turn, rng, worn, shifted, leans):
    n = len(size)
    half = np.maximum(size / 2, 2.)
    r = np.minimum(rng.uniform(2.2, 5.5, n) * worn, .32 * half.min(1))[:, None]
    # Where the rows of points lie along each axis: two close to either edge, two on the face
    lines = np.stack([-half, -half + .5 * r, -half * .36, half * .36, half - .5 * r, half], 1)            # n, levels, 3
    p = np.stack([lines[:, INDEX[:, a], a] for a in range(3)], -1)                                         # n, points, 3
    inner = np.clip(p, (-half + r)[:, None], (half - r)[:, None])
    d = p - inner
    d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9)
    p = inner + d * r[:, None]
    # Corners and edges struck off: a plane that leans towards one of them cuts the block
    for much, share in ((.30, .55), (.16, .8), (.10, .8)):
        way = rng.choice((-1., 1.), (n, 3)) * rng.uniform(.35, 1., (n, 3)) * (rng.random((n, 3)) > .22)
        way[np.abs(way).sum(1) == 0, 2] = 1.
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        reach = (np.abs(way) * half).sum(1)
        depth = np.minimum(half.min(1) * much * rng.exponential(.8, n), .45 * half.min(1)) * (rng.random(n) < share) * worn
        over = np.maximum((p * way[:, None]).sum(2) - (reach - depth)[:, None], 0)
        p -= over[..., None] * way[:, None]
    own = rng.uniform(0, 400, (n, 1))
    lump = noise(p[..., 0] / 34 + own, p[..., 1] / 34, p[..., 2] / 34) * 1.5 + noise(p[..., 0] / 12 + own, p[..., 1] / 12, p[..., 2] / 12) * .7
    p += d * (lump * worn)[..., None]
    wild = np.array([ct.tilt(*rng.normal(0, leans, 3)) for _ in range(n)])
    p = np.einsum('nij,nkj->nki', turn @ wild, p) + (at + rng.normal(0, shifted, (n, 3)))[:, None]
    m = p.shape[1]
    p = p.reshape(-1, 3)
    u = np.stack([np.repeat(-.01 - .98 * rng.random(n), m), p[:, 2] / 100], 1)
    return p, (FACES + m * np.arange(n)[:, None, None]).reshape(-1, 3), u


# ---------------------------------------------------------------- mouldings. A profile: (out of the wall, across the line), counterclockwise, beginning and ending in the wall
def roll(r, at, n=7, a=-90., z=90.):
    g = np.radians(np.linspace(a, z, n))
    return [(at[0] + r * np.cos(k), at[1] + r * np.sin(k)) for k in g]


ROLL = [(-8, -11)] + roll(11, (4, 0)) + [(-8, 11)]
HOOD = [(-8, -24), (10, -24), (13, -20)] + roll(8, (14, -11)) + [(9, -2), (6, 5), (12, 10)] + roll(6, (15, 16)) + [(12, 25), (-8, 29)]
ORDER = [(-10, -34), (6, -34), (9, -30)] + roll(9, (11, -20)) + [(7, -9), (2, -4), (2, 2), (7, 7)] + roll(11, (12, 19)) + [(9, 31), (-10, 34)]
CORNICE = [(-10, -52), (6, -52), (10, -44), (10, -36), (16, -32), (28, -24), (36, -12), (38, -4), (46, -2), (48, 12), (52, 16), (52, 27), (46, 31), (-10, 40)]
STRING = [(-8, -16), (8, -16), (12, -10)] + roll(8, (12, -1)) + [(12, 8), (-8, 15)]
BAR = [(-13, -6), (-6, -11), (5, -10), (12, -4), (12, 4), (5, 10), (-6, 11), (-13, 6)]


def run(line, out, profile, rng, stone=120., size=1., keep=None, closed=False, worn=1.):
    """A moulding along a line of points, cut into stones. out: where it stands out, for all or at every point. keep(point): whether that stone is still there."""
    line = np.asarray(line, float)
    out = np.broadcast_to(np.asarray(out, float), line.shape)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    count = max(1, int(round(far[-1] / stone)))
    prof = np.array(profile, float) * size
    # Points shared where the profile bends softly, doubled where it has an edge
    d = np.diff(prof, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    strips, now = [], [0]
    for i in range(1, len(prof)):
        now.append(i)
        if i == len(prof) - 1 or d[i - 1] @ d[i] < .72:
            strips.append(now)
            now = [i]
    order = [i for s in strips for i in s]
    pairs, at = [], 0
    for s in strips:
        pairs += [(at + k, at + k + 1) for k in range(len(s) - 1)]
        at += len(s)
    pairs = np.array(pairs)
    parts = []
    for k in range(count):
        a, z = far[-1] * k / count + .8, far[-1] * (k + 1) / count - .8
        mid = np.array([np.interp((a + z) / 2, far, line[:, i]) for i in range(3)])
        if z <= a or (keep and not keep(mid)):
            continue
        inside = far[(far > a + 3) & (far < z - 3)]
        t = np.concatenate([[a], inside[::max(1, len(inside) // 6)], [z]])
        if len(t) < 4:
            t = np.linspace(a, z, 4)
        c = np.stack([np.interp(t, far, line[:, i]) for i in range(3)], 1)
        e = np.stack([np.interp(np.clip(t + 2, 0, far[-1]), far, line[:, i]) - np.interp(np.clip(t - 2, 0, far[-1]), far, line[:, i]) for i in range(3)], 1)
        e /= np.linalg.norm(e, axis=1, keepdims=True)
        o = np.stack([np.interp(t, far, out[:, i]) for i in range(3)], 1)
        o -= (o * e).sum(1, keepdims=True) * e
        o /= np.linalg.norm(o, axis=1, keepdims=True)
        side = np.cross(e, o)
        q = prof[order] * (1 + rng.normal(0, .012)) + rng.normal(0, .7, 2)
        p = c[:, None] + q[None, :, :1] * o[:, None] + q[None, :, 1:] * side[:, None]
        own = rng.uniform(0, 300)
        eaten = np.maximum(noise(p[..., 0] / 23 + own, p[..., 1] / 23, p[..., 2] / 23) - .12, 0) * 9 * worn + noise(p[..., 0] / 9 + own, p[..., 1] / 9, p[..., 2] / 9) * .5
        p = p - o[:, None] * (eaten * (q[None, :, 0] > 0))[..., None]
        m = len(order)
        i = (np.arange(len(t) - 1)[:, None] * m)
        a_, b_ = (i + pairs[:, 0]).ravel(), (i + pairs[:, 1]).ravel()
        tri = np.vstack([np.stack([a_, b_, b_ + m], 1), np.stack([a_, b_ + m, a_ + m], 1)])
        p = p.reshape(-1, 3)
        away = p[tri].mean(1) - np.repeat(c + o * prof[:, 0].mean() * .3, m, 0)[tri[:, 0]]
        tri = ct.facing(p, tri, away)
        # Its two ends
        ends = []
        for row, sign in ((0, -1), (len(t) - 1, 1)):
            ring = p[row * m:row * m + m]
            base = len(p) + sum(len(x[0]) for x in ends)
            pts = np.vstack([ring.mean(0), ring])
            f = np.stack([np.zeros(m, int), 1 + np.arange(m), 1 + (np.arange(m) + 1) % m], 1)
            ends.append((pts, ct.facing(pts, f, np.tile(e[row] * sign, (m, 1))) + base))
        pts = np.vstack([p] + [x[0] for x in ends])
        parts.append((pts, np.vstack([tri] + [x[1] for x in ends]), np.stack([np.full(len(pts), -rng.uniform(.01, .99)), pts[:, 2] / 100], 1)))
    return parts


def ring(middle, r, out, count=72):
    """A round line in the plane that looks along out."""
    out = np.array(out, float) / np.linalg.norm(out)
    side = np.cross((0, 0, 1.), out)
    side /= np.linalg.norm(side)
    g = np.linspace(0, 2 * np.pi, count + 1)
    return np.array(middle, float) + r * (np.cos(g)[:, None] * side + np.sin(g)[:, None] * np.cross(out, side))


def shaft(foot, high, r, seed=0., stalks=5, lean=(0., 0.), cup=1.9, drums=165., top=None, around=60):
    """Reeds bound together, with a foot, bands and a cup of leaves. top: it is broken off at this height."""
    rows = max(24, int(high / 13))
    fine = max(9, int(r / 4))
    z = np.unique(np.concatenate([np.linspace(0, high, rows), np.linspace(0, 1.6 * r, 2 * fine), np.linspace(high - 4. * r, high, 3 * fine)]))
    a = np.linspace(0, 2 * np.pi, around + 1)
    down, up = z / r, (high - z) / r
    shape = 1 + .42 * np.exp(-(np.maximum(down - .22, 0) / .22) ** 2) + .30 * np.exp(-((down - 1.05) / .22) ** 2) - .12 * np.sin(np.pi * z / high)
    shape = shape + (cup - 1) * np.clip(1 - up / 2.6, 0, 1) ** 2. + .30 * np.exp(-((up - 3.0) / .20) ** 2) + .20 * np.exp(-((up - 3.5) / .13) ** 2)
    body = np.clip((down - 1.3) / .5, 0, 1) * np.clip((up - 2.6) / .5, 0, 1)
    stalk = np.abs(np.cos(stalks / 2 * a)) ** .6
    leaf = np.clip(1 - up / 2.5, 0, 1)
    rr = r * shape[:, None] * (1 - .22 * body[:, None] * (1 - stalk) - .20 * leaf[:, None] * (1 - np.abs(np.cos(stalks * a)) ** .7))
    joint = np.exp(-((np.mod(z, drums) - drums / 2) / 1.4) ** 2)
    x, y = np.cos(a), np.sin(a)
    soft = min(r, 34.)                                                                     # what water has taken does not grow with the column, or a thick one looks melted
    rr = rr - 1.8 * joint[:, None] + .05 * soft * noise(x[None] * 1.6 + seed, y[None] * 1.6, z[:, None] / 45.) - .10 * soft * np.maximum(noise(x[None] * 2.5 + seed, y[None] * 2.5 + 7, z[:, None] / 28.) - .2, 0)
    p = np.stack([rr * x + lean[0] * z[:, None], rr * y + lean[1] * z[:, None], np.repeat(z[:, None], around + 1, 1)], -1)
    p[:, -1] = p[:, 0]
    p = p.reshape(-1, 3)
    tri = ct.quads(len(z), around + 1)
    tri = ct.facing(p, tri, p[tri].mean(1) * (1, 1, 0))
    if top is not None:
        m = p[tri].mean(1)
        tri = tri[m[:, 2] < top + .9 * r * noise(m[:, 0] / r * 1.3 + seed, m[:, 1] / r * 1.3, 0 * m[:, 0])]
    return by_drums(p, tri, foot, drums, seed)


def by_drums(p, tri, foot, drums, seed):
    """Every drum is a stone of its own: where two meet, each keeps its own points, or their two stones would run into one another."""
    of = np.floor((p[tri].mean(1)[:, 2] + drums / 2) / drums).astype(int)
    of -= of.min()
    key = tri * (of.max() + 1) + of[:, None]
    both, new = np.unique(key, return_inverse=True)
    q = p[both // (of.max() + 1)] + np.array(foot, float)
    own = -.05 - .9 * (((both % (of.max() + 1)) * .618 + seed * .37) % 1)
    return q, new.reshape(tri.shape), np.stack([own, q[:, 2] / 100], 1)


def bud(foot, high, r, seed=0., leaves=6):
    """What the ribs end in: leaves folded round each other, like something that will not open any more."""
    t = np.linspace(0, 1, 46)
    a = np.linspace(0, 2 * np.pi, 49)
    shape = 1.25 * np.exp(-(t / .06) ** 2) + .55 + .75 * np.sin(np.pi * np.clip((t - .10) / .62, 0, 1)) ** 1.3
    shape = shape * (1 - np.clip((t - .30) / .70, 0, 1) ** 1.5) + .02
    turn = a[None] + 1.1 * t[:, None]
    rr = r * shape[:, None] * (1 - .26 * np.clip((t - .1) * 5, 0, 1)[:, None] * (1 - np.abs(np.cos(leaves / 2 * turn)) ** .55))
    rr = rr * (1 + .06 * noise(np.cos(a)[None] * 2 + seed, np.sin(a)[None] * 2, t[:, None] * 5))
    p = np.stack([rr * np.cos(a), rr * np.sin(a), np.repeat(t[:, None] * high, 49, 1)], -1)
    p[:, -1] = p[:, 0]
    p = p.reshape(-1, 3)
    tri = ct.quads(46, 49)
    tri = ct.facing(p, tri, p[tri].mean(1) * (1, 1, 0))
    p = p + np.array(foot, float)
    return p, tri, np.stack([np.full(len(p), -.05 - .9 * ((seed * .618) % 1)), p[:, 2] / 100], 1)


# ---------------------------------------------------------------- what has grown on it since
def creeper(seed, wide=420., high=620., strands=17, dense=5.2):
    """Hangs down a wall that looks to +x; its upper end lies at z = 0. uv for M_Creeper: 0 to 1 along a leaf, below zero on the stems; and a number of its own."""
    rng = np.random.default_rng(seed)
    ps, ts, us, first = [], [], [], 0
    for k in range(strands):
        y = rng.normal(0, wide / 4.2)
        long = high * rng.uniform(.25, 1.) * np.exp(-(y / wide * 1.9) ** 2)
        n = max(8, int(long / 9))
        t = np.linspace(0, 1, n)
        sway = np.cumsum(rng.normal(0, 2.6, n)) * (1 - .4 * t)
        line = np.stack([7 + 5 * noise(t * 5 + seed, 0 * t + k * 3.1, 0 * t) + 4 * t, y + sway + .16 * y * t, 30 * (1 - 4 * t) * (t < .25) - long * t], 1)
        w = np.interp(t, [0, 1], [1.5, .35])[:, None]
        p = np.stack([line - (0, 1, 0) * w, line + (1, 0, 0) * w, line + (0, 1, 0) * w], 1).reshape(-1, 3)
        ps.append(p)
        ts.append(ct.quads(n, 3) + first)
        us.append(np.stack([np.full(len(p), -.5), np.full(len(p), rng.random())], 1))
        first += len(p)
        m = int(long / 100 * dense * 9)
        if m < 3:
            continue
        i = rng.integers(0, n, m)
        a = line[i] + rng.normal(0, 1, (m, 3)) * (1.5, 9, 6)
        size = rng.uniform(4.2, 10.5, m) * np.interp(t[i], [0, 1], [1.1, .6])
        down = np.stack([rng.uniform(-.1, .7, m), rng.normal(0, .55, m), -np.ones(m)], 1)
        down /= np.linalg.norm(down, axis=1, keepdims=True)
        side = np.cross(down, np.array((1., 0, 0)) + rng.normal(0, .45, (m, 3)))
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        lift = np.cross(side, down)
        lift *= np.sign(lift[:, :1])
        # Five points: stalk, two shoulders, tip, and the rib between them that lies deeper
        q = np.stack([a, a + (down * .42 + side * .46 + lift * .14) * size[:, None], a + down * size[:, None] + lift * .1 * size[:, None], a + (down * .42 - side * .46 + lift * .14) * size[:, None], a + down * .5 * size[:, None]], 1).reshape(-1, 3)
        j = first + 5 * np.arange(m)[:, None]
        ps.append(q)
        ts.append(np.stack([j + (0, 1, 4), j + (1, 2, 4), j + (2, 3, 4), j + (3, 0, 4)], 1).reshape(-1, 3))
        us.append(np.stack([np.tile((.05, .55, 1., .55, .45), m), np.repeat(rng.random(m), 5)], 1))
        first += len(q)
    return np.vstack(ps), np.vstack(ts), np.vstack(us)
