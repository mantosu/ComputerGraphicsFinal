"""The rock along the two kilometres before the bank, as one solid body: for realm_mesh.py, which cuts it into tiles.

Every place in space gets a number, below zero inside the rock; the surface is where it is zero. So bends, corners and overhangs can never fold into each other, whatever
the way does. The rock leans back from open land, closes overhead where realm_shape.ROOF says so (with holes through which the light falls in), and is broken in beds.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realm_shape as rs  # noqa: E402
from cg_mesh import noise  # noqa: E402

smooth = rs.smooth
VOXEL, SPAN = 34., 120          # cm between two points of the grid; cells of a tile along x and y
TILE = VOXEL * SPAN
BEHIND = -2700.                 # so far into the rock its top is made; then SM_RealmMassif takes over
FAR = 640.                      # further than this from the plain shape no break in the rock reaches


def facet(x, y, z):
    """As in cleft_mesh.py: every cell is a flat chip with its own height and tilt. About -1..1. For rows of places."""
    p = np.stack([x, y, z], -1).astype('f4')
    i = np.floor(p).astype(np.int64)
    best, res = np.full(x.shape, 9., 'f4'), np.zeros(x.shape, 'f4')
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                q = i + (a, b, c)
                h = ((q[..., 0] * 73856093 ^ q[..., 1] * 19349663 ^ q[..., 2] * 83492791) * 2654435761) & 0xffffffff
                d = p - q - np.stack([(h >> k & 1023) / 1023. for k in (0, 10, 20)], -1)
                far = (d * d).sum(-1)
                k = far < best
                best = np.where(k, far, best)
                tilt = sum(((h >> m & 255) / 255. - .5) * d[..., n] for n, m in enumerate((3, 13, 21)))
                res = np.where(k, (h >> 7 & 255) / 255. - .5 + 1.3 * tilt, res)
    return res


def towards(x, y, s):
    """How much lower the rock stands on the side of the way on which the tower hangs, so that one sees it; on the middle arc a little on the other side too, for whoever
    looks over it from the reeds."""
    way = np.hypot(np.interp(s, rs.S, rs.XY[:, 0]) - rs.MIDDLE[0], np.interp(s, rs.S, rs.XY[:, 1]) - rs.MIDDLE[1])
    nearer = way - np.hypot(x - rs.MIDDLE[0], y - rs.MIDDLE[1])
    return .46 * smooth(300, 2600, nearer) * smooth(12500, 17000, s) * smooth(178000, 172000, s) + .28 * smooth(300, 2600, -nearer) * smooth(72000, 80000, s) * smooth(150000, 146000, s)


def columns(x, y, mouth, layer='low'):
    """What does not change with the height, for places (x, y)."""
    inside, floor, high, s, off, half, shut = rs.field(x, y, more=True, layer=layer)
    m = mouth[2] - np.hypot(x - mouth[0], y - mouth[1])
    inside, half = np.maximum(inside, m), np.where(m > inside, 2600., half)
    close, roof = rs.roof(s)
    close = np.maximum(close * smooth(-300, -2600, m), shut)  # it opens by and by: a roof cut off at once leaves arms of rock in the air
    roof = roof * (1 - shut) + 560. * shut
    # The light comes in where the roof has fallen
    hole = smooth(.34, .52, noise(x / 640., y / 640., 21.) + .30 * noise(x / 210., y / 210., 22.)) * (1 - shut) * smooth(300, 900, roof - 300)
    wide = np.clip(half / 1700., .30, 1.)
    edge = inside + (170 * noise(x / 1100., y / 1100., 2.) + 70 * noise(x / 380., y / 380., 5.)) * wide
    edge = edge + 520 * noise(x / 2400., y / 2400., 8.) * smooth(1500, 2700, half)     # where there is room, great buttresses and bays
    # Before the bank this rock is cut off (tile(): end). It draws back from the way there and gets calm (jut), or what juts out ends in the air like the head of a beast
    edge = edge + 480 * smooth(300, 2300, x)
    jut = 1 - .92 * smooth(-1500, 700, x)
    # Up and down along the way, in peaks and gaps; none where the ring of cleft_mesh.py begins, which would cut it in half
    peak = 1.35 * np.maximum(noise(x / 1250., y / 1250., 31.) + .12 * noise(x / 330., y / 330., 32.) - .30, 0) * smooth(-900, -3200, x)
    top = high * (1 - towards(x, y, s)) * (1 + .32 * noise(x / 2100., y / 2100., 11.) + .16 * noise(x / 700., y / 700., 12.) + peak) + 90 * noise(x / 190., y / 190., 13.)
    top = np.maximum(top, close * (roof + 420 + 160 * noise(x / 500., y / 500., 14.)))
    top = top + .10 * np.clip(-edge, 0, 3000) + 500 * smooth(500, 2300, x)
    top = top * (1 - .55 * smooth(-1700, BEHIND, edge))      # it closes behind itself, into the massif: no hollow shell is seen from the next arc
    steps = 330 * noise(x / 1500., y / 1500., 41.) + 90 * noise(x / 420., y / 420., 42.)
    return dict(edge=edge, floor=floor, top=top, close=close, roof=roof, hole=hole, half=half, wide=wide, s=s, steps=steps, jut=jut)


LIP, FOOT = rs.LIP, rs.LIP - 1500.  # between these two heights the rock over the river goes back, so that whoever comes down out of it has the river before them


def plain(c, z):
    """The walls and the roof without any breaks, for columns c and heights z; and how high above the floor all of it is."""
    h = z[None, None] - c['floor'][..., None]
    edge, close, wide, half = (c[k][..., None] for k in ('edge', 'close', 'wide', 'half'))
    # The side: where the sky is open it goes back in great steps, upright between them; under a roof it leans forward
    u = np.maximum(h + c['steps'][..., None], 0) / 820.
    back = 235 * (np.floor(u) + smooth(.70, 1., u - np.floor(u))) + .03 * np.maximum(h, 0)
    side = edge + (1 - close) * back * wide - close * .16 * np.maximum(h - 220, 0)
    # The roof: an arch from wall to wall
    t = np.clip(1 - edge / np.maximum(half, 1.), 0, 1)
    arch = c['roof'][..., None] * np.sqrt(np.maximum(1 - .80 * t ** 2.6, .05)) - h + 2600 * (1 - close) ** 1.4 + 2600 * c['hole'][..., None]
    f = np.minimum(side, np.maximum(arch, side - 1400))
    return np.maximum(f, (h - c['top'][..., None]) * .8).astype('f4'), h


def broken(px, py, pz, close_to):
    """How far the rock juts out at places; close_to(d) says which of them are near enough to its surface for the small breaks to be seen."""
    tz = pz + .30 * px + .12 * py                                   # the beds lie tilted
    warp = 46 * noise(px / 170., py / 170., pz / 170.)
    d = 230 * noise(px / 850., py / 850., pz / 760.) + 90 * noise(px / 270., py / 270., tz / 210.)
    near = close_to(d)
    q = [v[near] for v in (px, py, pz, tz, warp)]
    e = 175 * facet((q[0] + q[4]) / 610., (q[1] + q[4]) / 610., q[3] / 390.)
    e += 44 * facet((q[0] - .5 * q[4]) / 185. + 9, (q[1] + .5 * q[4]) / 185., (q[3] + q[4]) / 96.)
    bed = np.abs(np.mod((q[3] + 1.4 * q[4]) / 330., 1.) - .5) * 2      # ledges
    e += 46 * smooth(.25, .8, bed) - 26
    cleft = np.abs(noise((q[0] + 2 * q[4]) / 520., (q[1] - 2 * q[4]) / 520., q[2] / 2600.))  # upright cracks
    e -= 120 * smooth(.10, .0, cleft)
    d[near] += e
    return d


def solid(i, j, mouth):
    """(numbers on the grid of a tile, x, y and height of its first point, how far inside) or None where it has no surface."""
    n = SPAN + 3
    x, y = np.meshgrid((i * SPAN + np.arange(n) - 1) * VOXEL, (j * SPAN + np.arange(n) - 1) * VOXEL, indexing='ij')
    first = (i * SPAN - 1) * VOXEL, (j * SPAN - 1) * VOXEL
    c = columns(x, y, mouth)
    (sx, sy), (ax, ay) = rs.shaft()
    over = columns(x, y, mouth, 'up') if np.hypot(x - sx, y - sy).min() < 18000 else None
    if over is not None and over['edge'].max() < BEHIND - 300:
        over = None
    if over is not None:                                       # its crest
        over['top'] = over['top'] + 2300 * np.maximum(noise(x / 1500., y / 1500., 77.) + .4 * noise(x / 520., y / 520., 78.) + .12, 0)
    if over is None and (c['edge'].max() < BEHIND or c['edge'].min() > 1400):
        return None
    ends = []
    for v in (c, over):
        known = v['edge'] > -8000 if v is not None else np.zeros(1, bool)
        if known.any():
            ends += [v['floor'][known].min() - 380, (v['floor'] + v['top'])[known].max() + 420]
    lo, hi = np.floor(min(ends) / VOXEL), np.ceil(max(ends) / VOXEL)
    z = np.arange(lo, hi + 1) * VOXEL
    f, h = plain(c, z)
    if over is None:
        a, b, k = np.nonzero(np.abs(f) < FAR)
        if not len(a):
            return None
        w = c['wide'][a, b]
        d = broken(x[a, b], y[a, b], z[k], lambda d: np.abs(f[a, b, k] - d * w) < 330)
        # Close under its top the rock does not jut out: a ledge cut off there would hang in the air as a thin sheet
        d = np.where(d > 0, d * smooth(0, 420, c['top'][a, b] - h[a, b, k]) * c['jut'][a, b], d * (.4 + .6 * c['jut'][a, b]))
        f[a, b, k] -= d * w
        return f, *first, lo * VOXEL, c['edge']
    # The refuge before the lift is a hollow in a mass of rock that hangs over the beginning of the river
    q, tall = plain(over, z)
    out = ((x - sx) * ax + (y - sy) * ay)[..., None]                                       # cm before the lift
    side = np.abs((y - sy) * ax - (x - sx) * ay)[..., None]
    front = (out - 1900 + 2700 * smooth(LIP + 500, FOOT, z)[None, None] + .00006 * side ** 2 + 260 * noise(x / 1300., y / 1300., 61.)[..., None]).astype('f4')
    # Its flanks lean in towards the top, by steps, and are as broken as every other wall; behind it goes on into the mountains
    u = np.clip((z - LIP + 1000) / 5200., 0, 1)[None, None]
    flank = -over['edge'][..., None] - 2750 + 2100 * (.55 * u + .45 * (np.floor(4 * u) + smooth(.55, 1., 4 * u - np.floor(4 * u))) / 4) - 4500 * smooth(-600, -3200, out)
    flank = (flank + 620 * noise(x[..., None] / 1500., y[..., None] / 1500., z[None, None] / 2600.)).astype('f4')
    q = (q + 40 * np.maximum(-over['edge'] - 3000, 0)[..., None]).astype('f4')            # further off nothing is known of it
    a, b, k = np.nonzero((np.abs(f) < FAR) | (np.abs(q) < FAR) | (np.abs(front) < FAR) | (np.abs(flank) < FAR))
    if not len(a):
        return None
    w, v = c['wide'][a, b], over['wide'][a, b]
    d = broken(x[a, b], y[a, b], z[k], lambda d: (np.abs(f[a, b, k] - d * w) < 330) | (np.abs(q[a, b, k] - d * v) < 330) | (np.abs(front[a, b, k] - d) < 330) | (np.abs(flank[a, b, k] - d) < 330))
    f[a, b, k] -= np.where(d > 0, d * smooth(0, 420, c['top'][a, b] - h[a, b, k]), d) * w
    q[a, b, k] -= np.where(d > 0, d * smooth(0, 420, over['top'][a, b] - tall[a, b, k]), d) * v
    front[a, b, k] -= d
    flank[a, b, k] -= d
    floor = tall + 45 + 5 * np.maximum(-over['edge'] - 250, 0)[..., None]                  # what one walks on up there lies on solid rock
    f = np.minimum(f, np.maximum(np.maximum(front, flank), np.minimum(q, floor)))
    # The shaft: lined with stone as far as the lip (SM_PropCityWell), wider and rough below it
    far = np.hypot(x - sx, y - sy)[..., None]
    bore = 605 + 330 * smooth(LIP - 100, LIP - 700, z)[None, None] + 70 * noise(x[..., None] / 260., y[..., None] / 260., z[None, None] / 260.) * smooth(LIP - 100, LIP - 500, z)[None, None]
    f = np.maximum(f, np.where(tall < 60, bore - far, -1e4)).astype('f4')
    return f, *first, lo * VOXEL, np.maximum(c['edge'], over['edge'])


def nets(f, lo):
    """Surface nets, each quad owned by exactly one tile: (points, triangles with the air on their outer side, normals)."""
    inside = f < 0
    count = np.zeros(np.array(f.shape) - 1, 'i1')
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for c in corners:
        count += inside[tuple(slice(o, n - 1 + o) for o, n in zip(c, f.shape))]
    cells = np.argwhere((count > 0) & (count < 8))
    if not len(cells):
        return None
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
    pts = lo + VOXEL * (cells + total / hits[:, None])
    grad = np.stack([sum(v[:, a] * (1 if a & bit else -1) for a in range(8)) for bit in (4, 2, 1)], 1)
    normal = grad / np.maximum(np.linalg.norm(grad, axis=1, keepdims=True), 1e-9)
    tris = []
    for ax in range(3):
        b, c = (ax + 1) % 3, (ax + 2) % 3
        one, two = [slice(None)] * 3, [slice(None)] * 3
        one[ax], two[ax] = slice(None, -1), slice(1, None)
        e = np.argwhere(inside[tuple(one)] != inside[tuple(two)])
        for k in range(3):  # points 1 .. SPAN belong to this tile
            if k < 2:
                e = e[(e[:, k] >= 1) & (e[:, k] <= SPAN)]
            else:
                e = e[(e[:, k] >= (0 if ax == 2 else 1)) & (e[:, k] < f.shape[2] - 1)]
        if not len(e):
            continue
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
    return pts, np.vstack(tris).astype('i8'), normal


def pieces(a, b, n):
    """The number of the piece each of n things belongs to, when a[i] and b[i] are joined."""
    name = np.arange(n)
    while True:
        low = np.minimum(name[a], name[b])
        new = name.copy()
        np.minimum.at(new, name[a], low)
        np.minimum.at(new, name[b], low)
        while (new[new] != new).any():
            new = new[new]
        if (new[name] == name).all():
            return name
        name = new[name]


def loose(tri, n, x, y, x0, y0):
    """Which triangles belong to small pieces that hang in the air: joined to nothing, and not cut off by the edge of the tile. What lies across the seam of two tiles is left
    to adrift() of realm_mesh.py."""
    name = pieces(np.concatenate([tri[:, 0], tri[:, 1]]), np.concatenate([tri[:, 1], tri[:, 2]]), n)
    size = np.bincount(name[tri[:, 0]], minlength=n)
    edge = (x < x0 + 2.2 * VOXEL) | (y < y0 + 2.2 * VOXEL) | (x > x0 + (SPAN + .8) * VOXEL) | (y > y0 + (SPAN + .8) * VOXEL)
    held = np.zeros(n, bool)
    held[name[edge]] = True
    return (size < 9000) & ~held, name


def tile(i, j, mouth, end):
    """One piece of rock as (points, uv, triangles, normals), or None. end: x beyond which the ring of cleft_mesh.py stands."""
    got = solid(i, j, mouth)
    if got is None:
        return None
    f, x0, y0, z0, edge = got
    res = nets(f, np.array((x0, y0, z0)))
    if res is None:
        return None
    p, tri, normal = res
    bad, name = loose(tri, len(p), p[:, 0], p[:, 1], x0, y0)
    tri = tri[~bad[name[tri[:, 0]]]]
    # Nobody sees what lies far inside, nor what the ground covers deep down
    a, b = (np.clip(((p[:, k] - o) / VOXEL).round().astype(int), 0, SPAN + 2) for k, o in ((0, x0), (1, y0)))
    good = (edge[a, b] > BEHIND) & (p[:, 0] < end)
    tri = tri[good[tri].all(1)]
    if len(tri) < 60:
        return None
    k = np.unique(tri)
    new = np.full(len(p), -1)
    new[k] = np.arange(len(k))
    return p[k], np.stack([(p[k, 0] + p[k, 1]) / 100., p[k, 2] / 100.], 1), new[tri], normal[k]
