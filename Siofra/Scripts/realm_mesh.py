"""Ground, rock and tower of the two kilometres before the bank (realm_shape.py). Needs numpy.

python -E -X utf8 realm_mesh.py [word ...]     writes SourceAssets/generated/SM_Realm*.glb; with words only what has one of them in its name;
                                               the word adrift alone only takes away the rock that hangs in the air

SM_RealmGround_<part>_<n>   what one walks on, tiles of 60 m with 25 cm between two points
SM_RealmRock_<part>_<n>     the rock along everything that is open, tiles of 41 m (realm_rock.py)
SM_RealmMassif              what lies between the arcs and round them, coarse: nobody comes near it
SM_RealmTower               the tower that hangs over the disc
Also realm_heights.bin, for build_realm.py, which has no numpy: x0, y0, cell, nx, ny, then row after row the ground, and once more how far inside the open land.
World coordinates, cm.
"""
import heapq
import json
import math
import os
import struct
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realm_rock as rr  # noqa: E402
import realm_shape as rs  # noqa: E402
import slice_mesh as g  # noqa: E402
from cg_mesh import noise  # noqa: E402
from realm_rock import facet  # noqa: E402

OUT = os.path.join(HERE, '..', 'SourceAssets', 'generated')
SAVED = os.path.join(HERE, '..', 'Saved', 'Realm')
smooth = rs.smooth
CELL, TILE = 25., 6000.
MOUTH = (5200., -200., 3900.)    # where the way opens on the bank: x, y, radius
JOIN = 4000.                     # SM_GroundFar begins here
WALL_END = 2400.                 # and here the ring of cleft_mesh.py takes over


# ---------------------------------------------------------------- the ground
def open_land(x, y, layer=None):
    """field() of realm_shape.py, and the mouth."""
    inside, floor, high, s, off = rs.field(x, y, layer=layer)
    if layer == 'up':
        return inside, floor, high, s, off
    return np.maximum(inside, MOUTH[2] - np.hypot(x - MOUTH[0], y - MOUTH[1])), floor, high, s, off


def bank(x, y):
    """The ground of the river's own level. That one is plain Python, so only where it is needed."""
    return np.array([g.ground(a, b, False) for a, b in zip(x.ravel().tolist(), y.ravel().tolist())]).reshape(x.shape)


# Where one fights in the river: x, y and how far round it the bed must not lie deeper than one can still run and roll in (Calf in SiofraVisitor.cpp; depth_check.py measures it)
FIGHTS = np.array([(*(float(v) for v in rs.at(s, off)[:2]), 2500. if kind == 'Twin' else 1000.) for kind, s, off, *_ in rs.POSTS if rs.LIFT < s < 104000])


def shoal(x, y, h):
    """Sand has been laid down there: what was a pool is ankle deep, and runs out gently into the deep water round it."""
    w = np.zeros(np.shape(x))
    for px, py, far in FIGHTS:
        if x.min() < px + far + 500 and x.max() > px - far - 500 and y.min() < py + far + 500 and y.max() > py - far - 500:
            w = np.maximum(w, smooth(far + 500, far, np.hypot(x - px, y - py)))
    return np.where(h < -22, h + w * (-22 + .1 * (h + 22) - h), h)


def ground(x, y, layer='low'):
    """Height and how far inside."""
    inside, floor, high, s, off = open_land(x, y, layer)
    big, mid = noise(x / 900., y / 900., 1.5), noise(x / 400., y / 400., 3.)
    small, tiny = noise(x / 130., y / 130., 7.), noise(x / 46., y / 46., 4.)
    aside = smooth(350, 1300, np.abs(off))
    # The river: bars of sand and pools; on the way itself never deeper than where one can still run
    wet = smooth(11800, 14500, s) * smooth(104000, 100500, s)
    # Not in the ways through the rock: the lower half of the one that comes down from the village is nearest to the river, and was pressed down to the water, five metres under its other half
    wet = wet * (1 - rs.field(x, y, more=True, layer=layer)[6])
    bars = 95 * smooth(.08, .50, big + .25 * mid) - 85 * smooth(.05, .55, -big - .2 * mid) * aside
    dry = (14 + 26 * aside) * mid + (5 + 7 * aside) * small
    h = floor + dry * (1 - wet) + (bars + 7 * mid + 5 * small) * wet + 2.4 * tiny
    h = np.where(wet > .5, np.maximum(h, -34 - 90 * aside), h)
    # A river lays its sand down flat: no bar rises more than a foot out of it, and at the water's edge the ground runs out so gently that nobody could say where it ends
    flat = np.where(h > 0, 34 * (1 - np.exp(-h / 62.)), h * (.42 + .58 * smooth(-8, -62, h))) + 3.5 * small * np.exp(-(h / 26.) ** 2)
    h = h + (flat - h) * wet
    if layer == 'low':
        h = shoal(x, y, h)
    h = h + (150 + 60 * mid) * smooth(420, -120, inside)      # what has fallen from the rock lies at its foot
    # Under the lift: up there an even floor round the shaft, down here a pool the raft settles in
    away = np.hypot(*(np.stack([x, y]) - rs.shaft()[0].reshape(2, *(1,) * np.ndim(x))))
    if layer == 'up':
        h = h + (floor - 4 - h) * smooth(1250, 850, away)
    else:
        h = h + (floor + 2 * small - h) * smooth(1500, 900, away) - 275 * smooth(800, 260, away)
    near = x > 900
    if near.any():
        q = bank(x[near], y[near])
        w = np.maximum(smooth(2300, 3900, x[near]), smooth(650, 2300, np.abs(off[near])) * smooth(900, 2300, x[near]))
        h[near] = h[near] * (1 - w) + q * w - 14 * smooth(JOIN - 10, JOIN + 60, x[near])
    return h, inside, s


def bounds():
    lo, hi = rs.DISCS[:, :2].min(0) - 6000, rs.DISCS[:, :2].max(0) + 6000
    hi[0] = JOIN + 150
    return np.floor(lo / TILE) * TILE, hi


def tiles(layer='low'):
    """(i, j, s) of every tile that has open land."""
    lo, hi = bounds()
    res = []
    for i in range(int(np.ceil((hi[0] - lo[0]) / TILE))):
        for j in range(int(np.ceil((hi[1] - lo[1]) / TILE))):
            x, y = np.meshgrid(lo[0] + (i + np.arange(.025, 1, .05)) * TILE, lo[1] + (j + np.arange(.025, 1, .05)) * TILE, indexing='ij')
            inside, _, _, s, _ = open_land(x, y, layer)
            k = (inside > -150) & (x < hi[0]) & (s > 0 if layer == 'low' else inside > -150)
            if k.any():
                res.append((i, j, float(np.median(s[k]))))
    return res


def ground_tile(i, j, layer='low'):
    lo, hi = bounds()
    n = int(TILE / CELL)
    k = np.arange(-1, n + 2)
    x, y = np.meshgrid(lo[0] + i * TILE + k * CELL, lo[1] + j * TILE + k * CELL, indexing='ij')
    h, inside, _ = ground(x, y, layer)
    normal = np.stack([h[:-2, 1:-1] - h[2:, 1:-1], h[1:-1, :-2] - h[1:-1, 2:], np.full((n + 1, n + 1), 2 * CELL)], -1)
    x, y, h, inside = (v[1:-1, 1:-1] for v in (x, y, h, inside))
    keep = (inside > -260) & (x <= hi[0])
    cells = keep[:-1, :-1] | keep[1:, :-1] | keep[:-1, 1:] | keep[1:, 1:]
    if layer == 'up':                                          # the shaft; SM_PropCityWell covers its edge
        (px, py), _ = rs.shaft()
        cells &= np.hypot(x[:-1, :-1] + CELL / 2 - px, y[:-1, :-1] + CELL / 2 - py) > 580
    a = (np.arange(n)[:, None] * (n + 1) + np.arange(n))[cells]
    tri = np.vstack([np.stack([a, a + n + 1, a + n + 2], 1), np.stack([a, a + n + 2, a + 1], 1)])
    p = np.stack([x, y, h], -1).reshape(-1, 3)
    return used(p, p[:, :2] / 100, tri, normal.reshape(-1, 3))


def heights(cell=50.):
    lo, hi = bounds()
    nx, ny = int((hi[0] - lo[0]) / cell) + 1, int((hi[1] - lo[1]) / cell) + 1
    res = [(lo[0], lo[1], cell, nx, ny)]
    for layer in ('low', 'up'):                                # first of what lies after the lift, then of what lies before it, over that
        h, inside = np.full((nx, ny), -1e4, 'f4'), np.full((nx, ny), -1e4, 'f4')
        for a in range(0, nx, 120):
            for b in range(0, ny, 120):
                x, y = np.meshgrid(lo[0] + np.arange(a, min(a + 120, nx)) * cell, lo[1] + np.arange(b, min(b + 120, ny)) * cell, indexing='ij')
                if open_land(x[::12, ::12], y[::12, ::12], layer)[0].max() > -1500:
                    h[a:a + 120, b:b + 120], inside[a:a + 120, b:b + 120] = ground(x, y, layer)[:2]
        res += [h.ravel(), inside.ravel()]
    np.concatenate(res).astype('f4').tofile(os.path.join(OUT, 'realm_heights.bin'))


# ---------------------------------------------------------------- the land between
def blurred(v, times=1):
    for _ in range(times):
        q = np.pad(v, 1, mode='edge')
        v = (4 * q[1:-1, 1:-1] + 2 * (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) + q[:-2, :-2] + q[2:, :-2] + q[:-2, 2:] + q[2:, 2:]) / 16
    return v


def rained(h, much, rounds=15, hard=.055):
    """What rivers make of a land in a long time: all water runs down to where the land is open, and the more of it comes by, the deeper it cuts. In between ridges are left, each
    with ridges of its own. much: 0..1, how far each place may change; hard: how quickly it is cut. Heights in cells, so that a slope is a plain number.
    Returns the new heights and how much water comes by (0..1). Nothing here can run away: every place ends between its old height and that of the next one down the river."""
    n, m = h.shape
    first, z = h.copy(), h.copy()
    ends = much < .02
    ends[0], ends[-1], ends[:, 0], ends[:, -1] = True, True, True, True
    # neighbours of a place in the flat list, and how far they are
    steps = [(-m, 1.), (m, 1.), (-1, 1.), (1, 1.), (-m - 1, 1.4142), (-m + 1, 1.4142), (m - 1, 1.4142), (m + 1, 1.4142)]
    shut = ends.ravel().tolist()
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing='ij')
    soft = (hard * np.exp(1.5 * noise(i / 11., j / 11., 51.) + 1.1 * noise(i / 3.7, j / 3.7, 52.))).ravel().tolist()
    dice = np.random.default_rng(8)
    z = z + dice.normal(0, .16, z.shape) * ~ends     # or all of it would run along the lines of the grid
    for turn in range(rounds):
        f = z.ravel().tolist()
        # The land is flooded from its ends: whoever is reached knows from where, so every hollow has a way out and the order is that of the water, from below
        seen = [bool(s) for s in shut]
        heap = [(f[i], i) for i in range(n * m) if shut[i]]
        heapq.heapify(heap)
        full = f[:]
        while heap:
            high, i = heapq.heappop(heap)
            if i < m or i >= n * m - m or i % m == 0 or i % m == m - 1:
                continue
            for d, long in steps:
                j = i + d
                if not seen[j]:
                    seen[j] = True
                    full[j] = f[j] if f[j] > high else high + 1e-5
                    heapq.heappush(heap, (full[j], j))
        # and from there the way it runs is the steepest
        lake = np.array(full)
        here = np.flatnonzero(~ends.ravel())
        falls = np.stack([(lake[here] - lake[here + d]) / long for d, long in steps])
        best = (np.maximum(falls, 0) * dice.uniform(.35, 1., falls.shape) + 1e-9 * (falls > 0)).argmax(0)   # with chance in it: eight directions are few, and would show
        to, far = np.arange(n * m), np.ones(n * m)
        to[here], far[here] = here + np.array([d for d, _ in steps])[best], np.array([v for _, v in steps])[best]
        order, to, far = np.argsort(lake, kind='stable').tolist(), to.tolist(), far.tolist()
        water = [1.] * (n * m)
        for i in reversed(order):
            if to[i] != i:
                water[to[i]] += water[i]
        for i in order:
            if to[i] != i:
                k = soft[i] * water[i] ** .5 / far[i]
                low = f[to[i]]
                if f[i] > low:
                    f[i] = (f[i] + k * low) / (1 + k)
        z = np.array(f).reshape(n, m)
        # Slopes that are too steep come down, sharp edges a little too; and the land rises under it all, or nothing would be left of it
        for _ in range(3):
            q = np.pad(z, 1, mode='edge')
            low = np.minimum(np.minimum(q[:-2, 1:-1], q[2:, 1:-1]), np.minimum(q[1:-1, :-2], q[1:-1, 2:]))
            z = z - .4 * np.maximum(z - low - 1.7, 0)
        z = z + .05 * (blurred(z) - z)
        if turn < rounds - 2:
            z = z + .55 * np.maximum(blurred(first - z, 14), 0)
        z = np.where(ends, first, z)
    came = np.log(np.array(water).reshape(n, m))
    return first + (z - first) * much, blurred(np.clip((came - 1.2) / 5., 0, 1))


def finer(v, shape):
    """Values of every second place, for all places."""
    i, j = np.minimum(np.arange(shape[0]) / 2, v.shape[0] - 1), np.minimum(np.arange(shape[1]) / 2, v.shape[1] - 1)
    a, b = np.minimum(i.astype(int), v.shape[0] - 2), np.minimum(j.astype(int), v.shape[1] - 2)
    u, w = (i - a)[:, None], (j - b)[None]
    return (v[a][:, b] * (1 - w) + v[a][:, b + 1] * w) * (1 - u) + (v[a + 1][:, b] * (1 - w) + v[a + 1][:, b + 1] * w) * u


def massif(cell=100.):
    """Between the arcs it stands as high as the rock beside the way, further out higher, so that the land has an end. uv: FAR in realm_paint.py."""
    lo, hi = bounds()
    lo, hi = lo - 9000, np.array((3200., hi[1] + 9000))
    x, y = np.meshgrid(np.arange(lo[0], hi[0], cell), np.arange(lo[1], hi[1], cell), indexing='ij')
    inside, floor, high = (np.zeros(x.shape) for _ in range(3))
    for a in range(0, x.shape[0], 50):
        for b in range(0, x.shape[1], 50):
            c = slice(a, a + 50), slice(b, b + 50)
            inside[c], floor[c], high[c] = open_land(x[c], y[c])[:3]
    known = inside > -8900
    # Beyond the reach of field() take what is known nearby
    for v in (floor, high):
        v[~known] = 0
    w = known.astype(float)
    for _ in range(90):
        for v in (floor, high, w):
            v[1:-1, 1:-1] = np.where(known[1:-1, 1:-1], v[1:-1, 1:-1], (v[:-2, 1:-1] + v[2:, 1:-1] + v[1:-1, :-2] + v[1:-1, 2:]) / 4)
    floor, high = np.where(known, floor, floor / np.maximum(w, 1e-3)), np.where(known, high, high / np.maximum(w, 1e-3))
    far = np.hypot(x - rs.MIDDLE[0], y - rs.MIDDLE[1])
    def hills(long, of, seed, bend=0.):
        """Noise whose lattice lies askew, another way for every size: straight ones on top of each other are seen as furrows."""
        a = 1.1 * seed + .5
        u, v = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        return of(u / long + bend, v / long + .7 * bend, .37 * u / long - .29 * v / long + seed)
    warp = .30 * hills(900., noise, 6.)
    rough = 520 * hills(3000., noise, 1.) + 330 * hills(1100., noise, 2.) + 150 * hills(420., noise, 3.)
    ridge = 1 - 2 * np.abs(hills(2600., noise, 5., warp))
    rough = rough + 620 * ridge * (.6 + .4 * hills(5200., noise, 7.)) + 240 * hills(1500., facet, 8.) + 110 * hills(620., facet, 9.)
    low = smooth(33000, 27000, far)                          # within the arcs it stays low: whoever walks there shall see the tower
    h = floor + .80 * high * (1 - .42 * low) + rough * (1 - .55 * low) + 3400 * smooth(36000, 47000, far) * (1 + .35 * ridge)
    h = h * smooth(-900, -2600, inside) - 2500 * smooth(-2300, -1000, inside)
    h = h * smooth(0, 5000, np.minimum(np.minimum(x - lo[0], y - lo[1]), hi[1] - y)) - 300
    # The ring round the river is a shell that only had a front. Whoever comes from here sees it from behind, so the land leans on it there
    ring = read(os.path.join(OUT, 'SM_CleftRing.glb'))[0]
    ring = ring[(ring[:, 0] < 3800) & (ring[:, 2] > 900)]
    cell2 = np.round(ring[:, :2] / 260.)
    order = np.lexsort((-ring[:, 2], cell2[:, 1], cell2[:, 0]))
    first = np.concatenate([[True], (np.diff(cell2[order], axis=0) != 0).any(1)])
    behind = np.full(h.shape, -1e4)
    for px, py, pz in ring[order][first]:                                              # the highest point of every few metres of it
        nx, ny = 6000 - px, -py
        long = math.hypot(nx, ny)
        i, j = (slice(max(int((v - o - 4200) / cell), 0), max(int((v - o + 4200) / cell), 0)) for v, o in ((px, lo[0]), (py, lo[1])))
        gx, gy = x[i, j] - px, y[i, j] - py
        back = -(gx * nx + gy * ny) / long
        behind[i, j] = np.maximum(behind[i, j], np.where(back > 60, pz - 25 - .62 * np.hypot(gx, gy), -1e4))
    # rough only downwards: seen from the river nothing may look over the crest
    crest = behind - 110 * np.abs(noise(x / 900., y / 900., 9.)) - 420 * np.abs(noise(x / 640. + .4 * noise(x / 300., y / 300., 3.), y / 640., 19.)) * smooth(-30, -900, h - behind)
    h = np.where(inside < -1500, np.maximum(h, crest), h)
    before = h
    much = smooth(-1900, -3200, inside)
    coarse, wet = rained(h[::2, ::2] / (2 * cell), much[::2, ::2])
    h = h + finer(coarse * 2 * cell - h[::2, ::2], h.shape)
    wet = finer(wet, h.shape)
    h = h +(34 * facet(x / 330., y / 330., h / 330.) + 26 * noise(x / 170., y / 170., 23.)) * smooth(-1900, -3200, inside)
    h = np.where(behind > -5000, np.minimum(h, before + 20), h)
    # 0 in a gully, .5 on a plain slope, 1 on an edge
    sharp = (h - blurred(h, 5)) / 95. + .7 * (h - blurred(h, 24)) / 330.
    n, m = x.shape
    a = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
    tri = np.vstack([np.stack([a, a + m, a + m + 1], 1), np.stack([a, a + m + 1, a + 1], 1)])
    p = np.stack([x, y, h], -1).reshape(-1, 3)
    normal = turned(p, tri)
    tri = tri[(p[tri, 2] > -900).any(1)]
    lookouts(x, y, h, inside)
    return used(p, np.stack([wet.ravel(), np.clip(.5 + .5 * sharp, 0, 1).ravel()], 1), tri, normal)


def lookouts(x, y, h, inside):
    """Where towers stand on the mountains, with a light in them: on shoulders one can see from the way, each far from the next. realm_far.json, for build_realm.py."""
    flat = np.hypot(*np.gradient(h, x[1, 0] - x[0, 0]))
    stands = h - blurred(h, 60)
    good = (inside < -2300) & (inside > -8200) & (x < -500) & (h > 1200)
    value = np.where(good, stands / 500. - 1.6 * blurred(flat, 3) + inside / 9000., -9.)
    res = []
    while len(res) < 17:
        k = np.unravel_index(value.argmax(), value.shape)
        if value[k] < -5:
            break
        c = slice(max(k[0] - 2, 0), k[0] + 3), slice(max(k[1] - 2, 0), k[1] + 3)
        res.append([round(float(v), 1) for v in (x[k], y[k], h[c].min())])
        value = np.where(np.hypot(x - x[k], y - y[k]) < 8200, -9., value)
    with open(os.path.join(OUT, 'realm_far.json'), 'w') as f:
        json.dump(res, f)


def relief(name='realm_far'):
    """The mountains from above, lit from one side, to look at."""
    import stag_look as sl
    p, tri = read(os.path.join(OUT, 'SM_RealmMassif.glb'))
    lo = p[:, :2].min(0)
    i, j = np.round((p[:, :2] - lo) / 100.).astype(int).T
    grid = np.full((i.max() + 1, j.max() + 1), -900.)
    grid[i, j] = p[:, 2]
    a, b = np.gradient(grid, 100.)
    light = (.55 * a - .55 * b + .62) / np.sqrt(1 + a * a + b * b)
    sl.save(os.path.join(SAVED, name + '.png'), np.repeat((np.clip(light, 0, 1) * 255).astype('u1')[::-1, :, None], 3, 2).copy())


# ---------------------------------------------------------------- the tower
TIP, ROOT = 5200., 25500.        # height of its point and of where it leaves the roof


def tower(sides=16, around=960, high=2300):
    """It hangs head down: a spire, then storeys that grow wider upwards, each with a gallery, buttresses and rows of windows; above it the rock it was cut from."""
    # radius at the lower and the upper end of each storey, counted from the tip
    storeys = [(0., 50., 360.), (.10, 520., 820.), (.21, 1000., 1200.), (.34, 1420., 1680.), (.50, 1960., 2200.), (.67, 2550., 2900.), (.85, 3700., 8200.), (1., 10400., 10400.)]
    v = np.linspace(0, 1, high)
    at = np.array([s[0] for s in storeys])
    k = np.clip(np.searchsorted(at, v, 'right') - 1, 0, len(storeys) - 2)
    lo, hi = np.array([s[1] for s in storeys])[k], np.array([s[2] for s in storeys])[k]
    t = (v - at[k]) / (at[k + 1] - at[k])                 # 0..1 within the storey
    tall = (at[k + 1] - at[k]) * (ROOT - TIP)
    r = lo + (hi - lo) * np.where(k == 6, t ** 1.7, t)
    ledge = np.exp(-((1 - t) * tall / 90.) ** 2) + .8 * np.exp(-(t * tall / 70.) ** 2)
    a = np.linspace(0, 2 * np.pi, around + 1)
    a2, r2 = np.meshgrid(a, r, indexing='ij')
    t2, tall2, k2, ledge2 = (np.broadcast_to(w, a2.shape) for w in (t, tall, k, ledge))
    z = TIP + (ROOT - TIP) * np.broadcast_to(v, a2.shape)
    half = np.pi / sides
    turn = np.mod(a2, 2 * half) - half
    stone = (k2 < 6) & (k2 > 0)
    made = smooth(1., .82, np.broadcast_to(v, a2.shape) * 1.16)      # near the roof it is rock again
    flat = r2 * np.cos(half) / np.cos(turn)
    rr = r2 * (1 - made) + flat * made
    rr = rr + made * ledge2 * (40 + .05 * r2)
    # Buttresses at the corners, and between them windows in rows
    corner = np.exp(-((half - np.abs(turn)) * r2 / (30 + .045 * r2)) ** 2)
    rr = rr + made * corner * (30 + .055 * r2) * stone
    storey = 560.
    zz = np.mod(z, storey) / storey
    across = np.abs(turn) * r2 / np.maximum(.30 * half * r2, 1.)
    arch = smooth(1., .82, across) * smooth(.16, .20, zz) * smooth(.80, .70 - .16 * np.clip(across, 0, 1) ** 2, zz)
    window = made * arch * stone * smooth(.04, .1, t2) * smooth(.97, .9, t2)
    rr = rr - window * (70 + .05 * r2)
    whose = np.mod(np.floor(a2 / (2 * half)) * .7548777 + np.floor(z / storey) * .5698403, 1.)
    # Fallen away on one side, and worn
    c, s = np.cos(a2), np.sin(a2)
    x, y = c * r2, s * r2
    gone = smooth(.18, .55, noise(x / 1500 + 3, y / 1500, z / 2300) + .3 * noise(x / 420, y / 420, z / 420))
    rr = rr - gone * (.16 * r2 + 40) * stone
    rr = rr + (1 - made) * (900 * noise(x / 2600, y / 2600, z / 1500) + 420 * noise(x / 900, y / 900, z / 700)) + 8 * noise(x / 90, y / 90, z / 90) * made
    rr = rr + (1 - made) * 210 * facet(x / 900, y / 900, z / 600)
    rr = np.maximum(rr, 8)
    p = np.stack([c * rr + rs.MIDDLE[0], s * rr + rs.MIDDLE[1], z], -1)
    p[-1] = p[0]
    n, m = p.shape[:2]
    i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
    tri = np.vstack([np.stack([i, i + m, i + m + 1], 1), np.stack([i, i + m + 1, i + 1], 1)])
    p = p.reshape(-1, 3)
    uv = np.stack([(window * (1 - gone)).ravel(), whose.ravel()], 1)          # how much of a window is there, and a number of its own: WINDOWS in realm_paint.py
    normal = turned(p, tri)
    normal = normal.reshape(n, m, 3)
    seam = normal[0] + normal[-1]
    normal[0] = normal[-1] = seam / np.maximum(np.linalg.norm(seam, axis=1, keepdims=True), 1e-9)
    return p, uv, tri, normal.reshape(-1, 3)


# ---------------------------------------------------------------- output
def turned(p, tri):
    """Normals of the points."""
    a, b, c = (p[tri[:, k]] for k in range(3))
    f = np.cross(b - a, c - a)
    n = np.stack([sum(np.bincount(tri[:, i], f[:, k], len(p)) for i in range(3)) for k in range(3)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def used(p, uv, tri, n):
    """Without the points no triangle has."""
    k = np.unique(tri)
    new = np.full(len(p), -1)
    new[k] = np.arange(len(k))
    return p[k], uv[k], new[tri], n[k]


def write(name, mesh):
    """As write_glb() in slice_mesh.py, which takes lists and minutes."""
    p, uv, tri, n = mesh
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    p, n = (p[:, (0, 2, 1)] / 100).astype('<f4'), n[:, (0, 2, 1)].astype('<f4')
    blobs = [p.tobytes(), n.tobytes(), np.ascontiguousarray(uv).astype('<f4').tobytes(), tri[:, (0, 2, 1)].astype('<u4').tobytes()]
    views, at = [], 0
    for k, b in enumerate(blobs):
        views.append(dict(buffer=0, byteOffset=at, byteLength=len(b), target=34963 if k == 3 else 34962))
        at += len(b)
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)],
               meshes=[dict(name=name, primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3)])], buffers=[dict(byteLength=at)], bufferViews=views,
               accessors=[dict(bufferView=0, componentType=5126, count=len(p), type='VEC3', min=p.min(0).tolist(), max=p.max(0).tolist()),
                          dict(bufferView=1, componentType=5126, count=len(p), type='VEC3'), dict(bufferView=2, componentType=5126, count=len(p), type='VEC2'),
                          dict(bufferView=3, componentType=5125, count=3 * len(tri), type='SCALAR')])
    head = json.dumps(doc).encode()
    head += b' ' * (-len(head) % 4)
    with open(os.path.join(OUT, name + '.glb'), 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + at) + struct.pack('<I4s', len(head), b'JSON') + head + struct.pack('<I4s', at, b'BIN\0'))
        for b in blobs:
            f.write(b)


def read(path):
    """Points and triangles of such a file, in Unreal's axes and cm."""
    with open(path, 'rb') as f:
        b = f.read()
    n = struct.unpack('<I', b[12:16])[0]
    doc, body = json.loads(b[20:20 + n]), b[28 + n:]
    v = doc['bufferViews']
    p = np.frombuffer(body, '<f4', v[0]['byteLength'] // 4, v[0]['byteOffset']).reshape(-1, 3)[:, (0, 2, 1)] * 100.
    return p, np.frombuffer(body, '<u4', v[3]['byteLength'] // 4, v[3]['byteOffset']).reshape(-1, 3)


def shards(name):
    """Of one tile of rock: how many triangles each of its pieces has, the lowest point of it above the floor, and which places on the seams it touches."""
    p, tri = read(os.path.join(OUT, name + '.glb'))
    of = rr.pieces(np.concatenate([tri[:, 0], tri[:, 1]]), np.concatenate([tri[:, 1], tri[:, 2]]), len(p))
    size = np.bincount(of[tri[:, 0]], minlength=len(p))
    small = np.flatnonzero((size[of] > 0) & (size[of] < 1500))
    above = np.full(len(p), np.inf)
    if len(small):
        np.minimum.at(above, of[small], p[small, 2] - rs.field(p[small, 0], p[small, 1])[1])
    seam = np.flatnonzero((np.abs(np.mod(p[:, :2] + rr.TILE / 2, rr.TILE) - rr.TILE / 2) < 2.5 * rr.VOXEL).any(1))
    roots = np.unique(of)
    return name, roots, size[roots], above[roots], np.searchsorted(roots, of[seam]), p[seam]


def adrift(pool):
    """Takes away what hangs in the air although it touches a seam: only when all tiles are laid together can one see that nothing holds it."""
    names = sorted(f[:-4] for f in os.listdir(OUT) if f.startswith('SM_RealmRock_') and f.endswith('.glb'))
    got = list(pool.map(shards, names))
    first = np.cumsum([0] + [len(k[1]) for k in got])
    who = np.concatenate([k[4] + a for k, a in zip(got, first)])
    at = np.vstack([k[5] for k in got])
    a, b = [], []
    for shift in (0., .5):                     # the same place in two tiles may differ by a hair, and then fall on both sides of a line
        key = np.floor(at / 4. + shift).astype(np.int64)
        order = np.lexsort(key.T)
        same = (np.diff(key[order], axis=0) == 0).all(1)
        a.append(who[order[:-1]][same])
        b.append(who[order[1:]][same])
    whole = rr.pieces(np.concatenate(a), np.concatenate(b), first[-1])
    size = np.bincount(whole, np.concatenate([k[2] for k in got]), first[-1])
    above = np.full(first[-1], np.inf)
    np.minimum.at(above, whole, np.concatenate([k[3] for k in got]))
    bad = ((size < 1500) & (above > 20))[whole]
    gone = 0
    for k, a in zip(got, first):
        roots = k[1][bad[a:a + len(k[1])]]
        if not len(roots):
            continue
        path = os.path.join(OUT, k[0] + '.glb')
        p, tri = read(path)
        with open(path, 'rb') as f:
            data = f.read()
        head = struct.unpack('<I', data[12:16])[0]
        view = json.loads(data[20:20 + head])['bufferViews'][1]
        normal = np.frombuffer(data[28 + head:], '<f4', view['byteLength'] // 4, view['byteOffset']).reshape(-1, 3)[:, (0, 2, 1)]
        of = rr.pieces(np.concatenate([tri[:, 0], tri[:, 1]]), np.concatenate([tri[:, 1], tri[:, 2]]), len(p))
        out = np.isin(of[tri[:, 0]], roots)
        gone += int(out.sum())
        if out.all():
            os.remove(path)
            continue
        write(k[0], used(p, np.stack([(p[:, 0] + p[:, 1]) / 100., p[:, 2] / 100.], 1), tri[~out][:, (0, 2, 1)].astype('i8'), normal))
    print('%d pieces hung in the air, %d triangles; they are gone' % (len(np.unique(whole[bad])), gone))


def job(task):
    name, kind, what = task
    began = time.time()
    if kind == 'heights':
        heights()
        return '%s %.1f s' % (name, time.time() - began)
    mesh = dict(ground=lambda: ground_tile(*what), rock=lambda: rr.tile(*what, MOUTH, WALL_END), massif=massif, tower=tower)[kind]()
    if mesh is None:  # nothing but rock, or nothing but air
        if os.path.exists(os.path.join(OUT, name + '.glb')):
            os.remove(os.path.join(OUT, name + '.glb'))
        return '%s is empty' % name
    write(name, mesh)
    return '%s %d triangles %.1f s' % (name, len(mesh[2]), time.time() - began)


def tasks():
    """Everything there is to make: (name, kind, what)."""
    res, seen = [('realm_heights', 'heights', None), ('SM_RealmMassif', 'massif', None), ('SM_RealmTower', 'tower', None)], {}

    def named(what, s):
        key = 'SM_Realm%s_%s' % (what, rs.part(s))
        seen[key] = seen.get(key, -1) + 1
        return '%s_%02d' % (key, seen[key])
    for i, j, s in tiles():
        res.append((named('Ground', s), 'ground', (i, j)))
    for i, j, s in tiles('up'):
        res.append((named('Ground', s), 'ground', (i, j, 'up')))
    lo, hi = bounds()
    for i in range(int(lo[0] / rr.TILE) - 2, int(WALL_END / rr.TILE) + 1):
        for j in range(int(lo[1] / rr.TILE) - 2, int(hi[1] / rr.TILE) + 3):
            x, y = np.meshgrid((i + np.arange(.1, 1, .2)) * rr.TILE, (j + np.arange(.1, 1, .2)) * rr.TILE, indexing='ij')
            inside, _, _, s, _ = open_land(x, y)
            if inside.max() > rr.BEHIND - 200 and (inside.min() < 1700 or np.hypot(x - rs.shaft()[0][0], y - rs.shaft()[0][1]).min() < 5200):
                res.append((named('Rock', float(np.median(s))), 'rock', (i, j)))
    return res


def sight():
    """From where on the way one sees the tower over the rock: the share of it that is free, every 25 m."""
    res = []
    for s in np.arange(1000, rs.LONG, 2500.):
        x, y, z, _ = rs.at(s)
        eye = np.array((x, y, z + 250.))
        to = np.stack([np.full(30, rs.MIDDLE[0]), np.full(30, rs.MIDDLE[1]), np.linspace(TIP, ROOT * .8, 30)], 1)
        u = np.linspace(.01, .97, 160)[None, :, None]
        q = eye + (to[:, None] - eye) * u
        inside, floor, high, _, _ = rs.field(q[..., 0], q[..., 1])
        rock = np.where(inside > -500, floor, floor + high * (1 - rr.towards(q[..., 0], q[..., 1], rs.field(q[..., 0], q[..., 1])[3])))
        res.append((s / 100, float((q[..., 2] > rock).all(1).mean())))
    return res


if __name__ == '__main__':
    os.makedirs(SAVED, exist_ok=True)
    began = time.time()
    todo = tasks()
    words = sys.argv[1:]
    for old in os.listdir(OUT):                                # tiles of an older shape of the land
        if old.startswith('SM_Realm') and old[:-4] not in [t[0] for t in todo]:
            os.remove(os.path.join(OUT, old))
    todo = [t for t in todo if not words or any(w in t[0] for w in words)]
    print('%d things to make, found in %.1f s' % (len(todo), time.time() - began), flush=True)
    with ProcessPoolExecutor(12) as pool:
        for line in pool.map(job, todo):
            print(line, flush=True)
        if words == ['adrift'] or any(t[1] == 'rock' for t in todo):
            adrift(pool)
    print('the tower is free to see (metre of the way: share):', '  '.join('%d: %.0f%%' % (s, 100 * v) for s, v in sight()))
    print('all of it %.0f s' % (time.time() - began))
