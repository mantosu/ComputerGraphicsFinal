"""Halmere, the city the river has drowned, and the lift that goes down to it. Its own way of building: arches that hang like a chain turned over, columns like bound reeds,
bell houses like boats set on end, rings that stood in the tide. Needs numpy.

python -E -P -X utf8 realm_city.py [name ...]      writes SourceAssets/generated/SM_PropCity*.glb and draws Saved/Realm/<name>.png

Axes, uv and what stops a foot: as in realm_props.py. A block has 300 triangles; Nanite takes care of what is far off.
"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import court_mesh as ct  # noqa: E402
import realm_mason as ms  # noqa: E402
import realm_props as rp  # noqa: E402

noise, step = rp.noise, rp.step
UP = np.eye(3)
AHEAD = np.array((1., 0, 0))


# ---------------------------------------------------------------- blocks, many at once
class Pile:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.size, self.at, self.turn = [], [], []

    def add(self, size, at, turn=UP):
        self.size.append(size)
        self.at.append(at)
        self.turn.append(turn)

    def mesh(self, worn=3.2, shifted=1.3, leans=.5):
        return ms.blocks(self.size, self.at, self.turn, self.rng, worn / 3.2, shifted, leans)


def lost(x, z, seed, long=700.):
    """-1 to 1 in patches, for what has fallen out."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    return float(noise(x / long + seed, z / long, np.array(seed * 1.3)) + .4 * noise(x / (.3 * long), z / (.3 * long), np.array(seed + 5.)))


def hanging(crown, foot, half):
    """The line of a chain turned over: half its width at height z, and its height at x."""
    k = half / np.arccosh(1 + (crown - foot) / half)
    return lambda z: k * np.arccosh(1 + np.maximum(crown - z, 0) / half), lambda x: crown - half * (np.cosh(x / k) - 1)


def arch(pile, crown, foot, half, thick, deep, at=(0., 0.), stone=95., gone=lambda x, z: False):
    """The ring of stones round such an opening."""
    _, high = hanging(crown, foot, half)
    x = np.linspace(-half, half, 900)
    z = high(x)
    far = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))])
    n = int(far[-1] / stone) | 1
    for u in (np.arange(n) + .5) / n * far[-1]:
        px, pz = np.interp(u, far, x), np.interp(u, far, z)
        e = 4.
        t = np.array((np.interp(u + e, far, x) - np.interp(u - e, far, x), 0, np.interp(u + e, far, z) - np.interp(u - e, far, z)))
        t /= np.linalg.norm(t)
        out = np.array((-t[2], 0, t[0]))
        if not gone(px, pz):
            pile.add((far[-1] / n - 1.5, deep, thick), np.array((px + at[0], at[1], pz)) + out * thick / 2, np.stack([t, np.cross(out, t), out], 1))


# ---------------------------------------------------------------- what stands there
RISE = 1300.  # how much higher the high road lies than its arches are wide; realm_place.py hangs creepers from it


def span(seed, broken=0.):
    """One bay of the high road, 24 m from pier to pier along x, 35 m high; bays stand end to end. Its foot goes six metres down."""
    pile = Pile(seed)
    rng = pile.rng
    long, deep, crown, foot, half, deck = 2400., 400., 1780. + RISE, -600., 985., 2080. + RISE
    wide, high = hanging(crown, foot, half)

    def gone(x, z):
        if not broken or z < 700:
            return False
        return z > 2300 + RISE - broken * (2400 * np.exp(-((x - 260) / 720.) ** 2) + 800 * lost(x, z, seed))
    row, course = 0, 74.
    while foot + (row + .5) * course < deck:
        z = foot + (row + .5) * course
        edge = float(wide(z)) + 104 if z < crown else 0.
        for side in (-1, 1) if edge else (0,):
            a, b = (edge, long / 2) if side else (-long / 2, long / 2)
            s = a - (rng.uniform(20, 90) if row % 2 else 0)
            while s < b - 6:
                w = rng.uniform(110, 190)
                s0, s1 = max(s, a), min(s + w, b)
                if b - s1 < 40:
                    s1 = b
                if s1 - s0 > 14 and not gone(side * (s0 + s1) / 2 if side else (s0 + s1) / 2, z) and not (z < crown + 104 and abs((s0 + s1) / 2) < half and z < high((s0 + s1) / 2) + 60):
                    x = (s0 + s1) / 2 * (side or 1)
                    for y in (-1, 1):
                        pile.add((s1 - s0 - 1.5, deep / 2 - 1, course - 1.3), (x, y * deep / 4, z))
                s = s1 if s1 == b else s + w
        row += 1
    arch(pile, crown, foot, half, 104, deep + 44, gone=gone)
    for x in np.arange(-long / 2 + 60, long / 2, 120.):                                    # the ledge under the road, its slabs, and what is left of a parapet
        if not gone(x, deck):
            for y in (-1, 1):
                pile.add((117, 70, 42), (x, y * (deep / 2 + 18), deck + 20))
                pile.add((118, deep / 2 - 14, 30), (x, y * deep / 4, deck + 22))
                if lost(x, y * 900., seed + 3.) < .14:
                    pile.add((112, 42, 92), (x, y * (deep / 2 + 6), deck + 88))
    for side in (-1, 1):                                                                   # buttresses on the piers, in three steps
        for y in (-1, 1):
            for k, (out, top) in enumerate(((150, 260.), (104, 860.), (58, 1500. + RISE))):
                z = foot if k == 0 else (260., 860.)[k - 1]
                while z < top:
                    if not gone(side * 1130, z):
                        pile.add((138, out, 82), (side * (long / 2 - 70), y * (deep / 2 + out / 2), z + 42))
                    z += 84
    parts = [pile.mesh(shifted=.7, leans=.22)]                                             # close joints: open ones were long black slits
    # The carving, the same on both faces: a hood over the arch, a cornice under the road, a tide mark in each corner over the piers, and bound reeds up the piers
    there = lambda p: not gone(p[0], p[2])  # noqa: E731
    zs = np.linspace(-200, crown - 1, 60)
    xs = np.concatenate([-wide(zs), wide(zs)[::-1]])
    curve = np.stack([xs, 0 * xs, np.concatenate([zs, zs[::-1]])], 1)
    for y in (-1, 1):
        out = np.array((0., y, 0))
        face = y * (deep / 2 + 22)
        # Whole and even it was a bright stripe with notches in the light of the sky: much of it is worn away or gone
        parts += ms.run(curve + (0, face - y * 5, 0), out, ms.HOOD, rng, 175., 1.05, lambda p: there(p) and lost(p[0], p[2], seed + 7. + y, 420.) < .16, worn=2.6)
        t = np.linspace(-long / 2, long / 2, 40)[::-y]                                     # from this side its profile stands upright
        for z, prof, size in ((deck - 34, ms.CORNICE, 1.25), (deck - 210, ms.STRING, 1.2)):
            parts += ms.run(np.stack([t, 0 * t + y * deep / 2, 0 * t + z], 1), out, prof, rng, 150., size, there)
        for k in range(24):                                                                # small brackets carry it
            x = -long / 2 + 50 + 100 * k
            if not gone(x, deck):
                parts += ms.run(np.stack([np.full(8, x), np.full(8, y * deep / 2), np.linspace(deck - 178, deck - 104, 8)], 1), out, [(-6, -17), (18, -17), (30, -9), (34, 0), (30, 9), (18, 17), (-6, 17)], rng, 90., 1.1)
        for side in (-1, 1):
            mid = (side * 1010, y * (deep / 2 - 4), 1610 + RISE)
            if not gone(mid[0], mid[2] + 130):
                for r, prof, size in ((150, ms.ORDER, .8), (84, ms.ROLL, .9)):
                    parts += ms.run(ms.ring(mid, r, out), out, prof, rng, 105., size, there)
                for g in np.arange(8) * np.pi / 4 + .39:
                    way = np.array((np.cos(g), 0, np.sin(g)))
                    parts += ms.run(np.linspace(np.array(mid) + 92 * way, np.array(mid) + 126 * way, 6), out, ms.ROLL, rng, 90., .7)
            x = side * (long / 2 - 70)
            broken_at = next((z for z in np.arange(860., 1480. + RISE, 30.) if gone(x, z)), None)
            if broken_at != 860.:
                parts.append(ms.shaft((x, y * (deep / 2 + 62), 868), 640 + RISE, 52,seed + side, 7, cup=1.7, top=None if broken_at is None else broken_at - 868))
    return rp.merge(parts)


def bell_house(seed, tall=3100., wide=860.):
    """A tower like a boat set on end: ribs outside, tiers of high narrow openings, its tip open to the sky; one side has come down."""
    pile = Pile(seed)
    rng = pile.rng
    course, row = 82., 0
    ribs = 12

    def round_(z):
        return wide * max(1 - max(z / tall, 0) ** 2.3, 0) ** .72 * (1 - .10 * np.exp(-z / 260.)) + 40

    def lie(g, z):
        """How a stone lies there: its outer side follows the line of the whole, or that line would be a flight of steps."""
        way = np.array((round_(z + 30) - round_(z - 30), 60.))
        way /= np.linalg.norm(way)
        out, side = np.array((np.cos(g), np.sin(g), 0.)), np.array((-np.sin(g), np.cos(g), 0.))
        up = out * way[0] + np.array((0, 0, way[1]))
        return np.stack([np.cross(side, up), side, up], 1), 1 / max(way[1], .35)
    while row * course < tall - 90:
        z = (row + .5) * course
        r = round_(z)
        n = max(ribs, int(round(2 * np.pi * r / 135. / ribs)) * ribs)
        tier = z % 640.
        # Between two ribs stands one window; the stones end where it begins, so its sides are smooth and its head runs to a point
        bay = 2 * np.pi / ribs
        window = .21 * bay * max(1 - (max(tier - 230, 0) / 330.) ** 1.9, 0) if 110 < tier < 560 and z < tall * .80 else 0.
        for k in range(ribs):
            door = k == 0 and z < 480
            a, e = bay * k - bay / 2 + window, bay * k + bay / 2 - window
            arcs = [(a, e)]
            if door:
                w = 165 * max(1 - (max(z - 230, 0) / 250.) ** 1.9, 0) / r
                arcs = [(a, -w), (w, e)]
            for a, e in arcs:
                m = max(1, int(round((e - a) * r / 135.)))
                cuts = np.linspace(a, e, m + 1)
                if row % 2 and m > 1:
                    cuts[1:-1] += .5 * (e - a) / m * (1 if k % 2 else -1) * .8
                for g0, g1 in zip(cuts, cuts[1:]):
                    g = (g0 + g1) / 2
                    at = np.array((np.cos(g), np.sin(g), 0.))
                    if (g1 - g0) * r > 9 and z < tall * (.80 + .42 * np.cos(g - 2.4)) + 620 * lost(at[0] * 700, at[1] * 700 + z * .4, seed):
                        turn, more = lie(g, z)
                        pile.add((112, (g1 - g0) * r - 2, course * more - 1.4), at * r + (0, 0, z), turn)
        row += 1
    for _ in range(46):                                                                    # and lies at its foot
        g = rng.normal(2.4 + np.pi, .5)
        pile.add(rng.uniform((60, 50, 40), (150, 110, 82)), (np.cos(g) * rng.uniform(900, 1500), np.sin(g) * rng.uniform(900, 1500), rng.uniform(-10, 50)), ct.tilt(rng.normal(0, 18), rng.uniform(0, 360), rng.normal(0, 18)))
    parts = [pile.mesh()]
    # The carving: bundles of reeds run up between the windows like the ribs of a boat, a moulding goes round each window, and rings of cornice bind the whole
    skin = lambda g, z, more=54.: np.stack([np.cos(g) * (np.vectorize(round_)(z) + more), np.sin(g) * (np.vectorize(round_)(z) + more), z], -1)  # noqa: E731
    away = lambda g: np.stack([np.cos(g), np.sin(g), 0 * g], -1)  # noqa: E731
    stands = lambda share, much=0.: (lambda p: p[2] < tall * (share + .42 * np.cos(np.arctan2(p[1], p[0]) - 2.4)) + much)  # noqa: E731
    bay = 2 * np.pi / ribs
    for k in range(ribs):
        g = bay * k                                                                        # on the stone between two windows; the first one stands over the door
        zs = np.linspace(-60 if k else 520, tall * .985, 90)
        for d, size, more in ((0., 1.9, 62.), (-.030, 1.15, 56.), (.030, 1.15, 56.)):
            gs = np.full(90, g) + d * wide / np.maximum(np.vectorize(round_)(zs), wide * .3)
            parts += ms.run(skin(gs, zs, more), away(gs), ms.ROLL, rng, 165., size, stands(.82))
    level = 0.
    while level < tall * .80:
        for k in ([0] if level == 0 else []) + [j + .5 for j in range(ribs)]:              # the windows are half a bay further than the ribs
            if k == 0:                                                                     # the door has a frame of its own
                zs = np.linspace(0, 478, 30)
                half = 165 * np.maximum(1 - (np.maximum(zs - 230, 0) / 250.) ** 1.9, 0) / np.vectorize(round_)(zs)
            else:
                zs = np.linspace(116, 558, 30)
                half = .21 * bay * np.maximum(1 - (np.maximum(zs - 230, 0) / 330.) ** 1.9, 0)
            zs = zs + level
            gs = np.concatenate([bay * k - half, bay * k + half[::-1]])
            zz = np.concatenate([zs, zs[::-1]])
            if zz.max() < tall * .84:
                parts += ms.run(skin(gs, zz), away(gs), ms.HOOD if k else ms.ORDER, rng, 105., .85 if k else 1.2, stands(.76))
                if k:                                                           # a sill, and one slender stalk that parts the window
                    e = np.linspace(-.27, .27, 10) * bay + bay * k
                    parts += ms.run(skin(e, np.full(10, level + 104.)), away(e), ms.STRING, rng, 130., 1.2, stands(.76))
                    z1 = np.linspace(level + 110, level + 470, 14)
                    parts += ms.run(skin(np.full(14, bay * k), z1, 20.), away(np.full(14, bay * k)), ms.BAR, rng, 130., .75, stands(.70))
        level += 640.
        for more, prof, size in ((0., ms.CORNICE, 1.15), (-96., ms.STRING, 1.1)):
            e = np.linspace(0, 2 * np.pi, 121)
            z = level - 4 + more
            if z < tall * .96:
                parts += ms.run(skin(e, np.full(121, z)), away(e), prof, rng, 125., size, stands(.74))
    return rp.merge(parts)


def tide_ring(seed, r=1450.):
    """A ring of stone that stands upright, eight metres of it sunk; a piece is out of it. x is the way through."""
    pile = Pile(seed)
    n = 74
    for k in range(n):
        g = 2 * np.pi * (k + .5) / n
        if .62 < g < 1.02:                                                                 # here it is broken
            continue
        out, along = np.array((0, np.cos(g), np.sin(g))), np.array((0, -np.sin(g), np.cos(g)))
        turn = np.stack([np.array((1., 0, 0)), along, out], 1)
        mid = np.array((0, 0, r - 800.))
        w = 2 * np.pi * r / n
        for x in (-1, 1):
            pile.add((148, w - 2, 150), mid + out * r + (x * 76, 0, 0), turn)
        pile.add((186, w * .92, 62), mid + out * (r + 108), turn)
        if k % 3 == 0:                                                                     # marks for the height of the water, all round its inside
            pile.add((92, 38, 74 if k % 9 else 150), mid + out * (r - (110 if k % 9 else 148)), turn)
    return pile.mesh(3.8)


def front_top(y, seed, tiers):
    """How high such a front still stands there; realm_place.py asks too, for what hangs down it."""
    return tiers * 760. * (.90 + .46 * lost(y, 0., seed, 1500.)) + 150 * lost(y, 20., seed + 2., 420.) + 95 * lost(y, 40., seed + 9., 210.) + 40 * lost(y, 80., seed + 4., 90.)


def front(seed, tiers=3, bays=7):
    """The front of a hall that was cut before the rock, looking to +x: tier over tier of niches with pointed heads, 36 m wide. Behind it is nothing to see."""
    pile = Pile(seed)
    rng = pile.rng
    every, storey, deep, course = 520., 760., 170., 54.
    half = bays * every / 2
    foot, crown, open_ = 96., 610., 172.                                                   # a niche: from where, to where, and half its width
    wide, _ = hanging(crown, foot - 260, open_)
    high = lambda y: front_top(y, seed, tiers)  # noqa: E731
    stands = lambda p: p[2] < high(p[1]) - 10  # noqa: E731
    row = -5
    while (row + .5) * course < tiers * storey * 1.25:
        z = (row + .5) * course
        tier = z % storey
        cuts = []
        if z > 0 and foot < tier < crown and z < tiers * storey:                            # the stones end where a niche begins, not somewhere near it
            h = float(wide(tier))
            cuts = [(-half + (k + .5) * every - h, -half + (k + .5) * every + h) for k in range(bays)]
        edges = [-half] + [e for c in cuts for e in c] + [half]
        for a, b in zip(edges[::2], edges[1::2]):
            n = max(1, int(round((b - a) / rng.uniform(88, 128))))
            at = np.linspace(a, b, n + 1)
            if n > 1:
                at[1:-1] += rng.uniform(-.24, .24, n - 1) * (b - a) / n + (.22 if row % 2 else -.22) * (b - a) / n
            for s0, s1 in zip(at, at[1:]):
                m = (s0 + s1) / 2
                if s1 - s0 > 8 and z < high(m) + rng.normal(0, 14):
                    pile.add((deep + rng.uniform(-3, 5), s1 - s0 - 1.2, course - 1.), (0, m, z))
        row += 1
    for t in range(tiers):                                                                 # the back wall of each niche, or one would look into nothing
        for k in range(bays):
            y = -half + (k + .5) * every
            for j in range(11):
                z = t * storey + 70 + 54 * j
                for i in (-1, 0, 1):
                    off = y + i * 124 + (30 if j % 2 else -30)
                    if z < high(off):
                        pile.add((50, 122, 52.6), (-deep / 2 - 14, off, z))
    parts = [pile.mesh()]
    face = deep / 2
    for t in range(tiers):
        base = t * storey
        for k in range(bays):
            y = -half + (k + .5) * every
            mid = lambda x, a, b: np.array((x, y + a, base + b))  # noqa: B023,E731
            # Three orders, each deeper in the wall than the last, on slender shafts
            for x, h, prof, size in ((face - 4, open_ + 34, ms.ORDER, 1.), (face - 46, open_ + 2, ms.ROLL, 1.25), (face - 92, open_ - 14, ms.ROLL, 1.05)):
                w, _ = hanging(crown + h - open_, foot - 260, h)
                zs = np.linspace(330, crown + h - open_ - .5, 40)
                line = np.stack([np.full(80, x), np.concatenate([y - w(zs), y + w(zs)[::-1]]), base + np.concatenate([zs, zs[::-1]])], 1)
                parts += ms.run(line, AHEAD, prof, rng, 88., size, stands)
                for side in (-1, 1):
                    at = mid(x - 4, side * (float(w(330.)) + 6), foot + 14)
                    if at[2] + 220 < high(at[1]):
                        parts.append(ms.shaft(at, 330 - foot - 10, 13. if x > 0 else 11., seed + k + 7 * t + side + x, 5, cup=1.8, around=30))
            # What fills it: two narrow arches under a tide mark. In some the bars have gone
            if rng.random() < .78:
                x = -face + 26
                for side in (-1, 1):
                    w, _ = hanging(430., -40., 74.)
                    zs = np.linspace(foot + 24, 429., 30)
                    line = np.stack([np.full(60, x), np.concatenate([side * 80 - w(zs), side * 80 + w(zs)[::-1]]) + y, base + np.concatenate([zs, zs[::-1]])], 1)
                    lost_ = rng.random()
                    parts += ms.run(line, AHEAD, ms.BAR, rng, 95., .85, lambda p, l=lost_, s=side: stands(p) and not (l < .3 and (p[1] - y) * s < 80 and p[2] < base + 330))  # noqa: B023
                parts += ms.run(ms.ring(mid(x, 0, 478), 52, AHEAD, 40), AHEAD, ms.BAR, rng, 80., .9, stands)
                for g in np.arange(6) * np.pi / 3:
                    a, b = mid(x, 14 * np.cos(g), 478 + 14 * np.sin(g)), mid(x, 46 * np.cos(g), 478 + 46 * np.sin(g))
                    if stands(b):
                        parts += ms.run(np.linspace(a, b, 5), AHEAD, ms.BAR, rng, 90., .5)
            # The sill with leaves under it
            line = np.stack([np.full(12, face), np.linspace(y + 214, y - 214, 12), np.full(12, base + foot - 12)], 1)
            parts += ms.run(line[::-1], AHEAD, ms.CORNICE, rng, 140., .62, stands)
        # Cornice and string course from end to end, a row of brackets between them
        for z, prof, size in ((storey - 46, ms.CORNICE, 1.3), (storey - 134, ms.STRING, 1.)):
            line = np.stack([np.full(60, face), np.linspace(-half, half, 60), np.full(60, base + z)], 1)
            parts += ms.run(line, AHEAD, prof, rng, 145., size, stands)
        for j in range(bays * 8):
            y = -half + (j + .5) * every / 8
            if stands((0, y, base + storey - 60)) and rng.random() > .06:
                parts += ms.run(np.stack([np.full(6, face), np.full(6, y), np.linspace(base + storey - 124, base + storey - 104, 6)], 1), AHEAD, [(-5, -14), (24, -14), (38, -8), (42, 0), (38, 8), (24, 14), (-5, 14)], rng, 60., 1.)
    # Bound reeds before the wall between two niches, storey over storey, ending in a bud
    for k in range(bays + 1):
        y = -half + k * every
        top = high(y)
        for t in range(tiers):
            base = t * storey
            r = 48 - 7 * t
            if top > base + 160:
                broken = None if top > base + storey - 60 else top - base - 30
                low = base - (30 if t == 0 else -14)                                       # on a block of its own, the upper ones on the cornice
                out = face + (44 if t == 0 else 24)
                parts.append(ms.shaft((out, y, low), base + storey - 70 - low, r, seed * 3 + k + 5 * t, 7, cup=1.65, top=None if broken is None else base + broken - low))
                parts.append(ms.blocks([(2.9 * r, 2.9 * r, 60 if t == 0 else 34)], [(out, y, low - (28 if t == 0 else 15))], [UP], rng, 1., .3, .2))
                for side in (-1, 1):
                    if broken is None:
                        parts.append(ms.shaft((face + 20, y + side * (r + 13), base), storey - 100, 13, seed + 9 * k + t + side, 5, cup=1.7, around=30))
        if top > tiers * storey - 30:
            parts.append(ms.bud((face + 44, y, tiers * storey - 14), 250, 52, seed + k))
    # A plinth it all stands on
    line = np.stack([np.full(60, face + 6), np.linspace(-half, half, 60), np.full(60, 40.)], 1)
    parts += ms.run(line, AHEAD, [(-10, -90), (52, -90), (54, 4), (46, 14), (30, 20), (26, 32), (14, 40), (-10, 40)], rng, 135., 1.)
    return rp.merge(parts)


def quay(steps=11, wide=2600.):
    """Broad steps down into the water; the upper edge lies at z = 0 and x = 0, they go down to +x."""
    pile = Pile(8)
    rng = pile.rng
    for k in range(steps):
        y = -wide / 2 - rng.uniform(0, 100)
        while y < wide / 2:
            w = rng.uniform(150, 260)
            if rng.random() > .05:
                pile.add((150, w - 2, 60), (k * 92. + rng.normal(0, 2), y + w / 2, -30 - 27. * k + rng.normal(0, 1.6)))
            y += w
    return pile.mesh(4.2, 1.6, .7)


def reed_column(seed, tall=1750., thick=125., whole=True):
    """Stalks bound together, thinner at their middle, spreading at the top into a cup of leaves."""
    around, high = 144, 330
    a, z = np.linspace(0, 2 * np.pi, around + 1), np.linspace(-80, tall, high)
    u = np.clip(z / tall, 0, 1)
    r = thick * (1.10 - .34 * np.sin(np.pi * np.clip(u / .82, 0, 1)) ** 1.0 * .6 + .32 * np.exp(-u / .025) + 1.35 * np.clip((u - .84) / .16, 0, 1) ** 2.1)
    band = sum(np.exp(-((u - c) / .0065) ** 2) for c in (.075, .092, .40, .415, .80, .817, .834))
    stalks = np.abs(np.cos(3.5 * a))[None] ** .62
    leaf = np.clip((u - .86) / .14, 0, 1)[:, None]
    flute = 1 - .17 * (1 - stalks) * (1 - .75 * np.minimum(band, 1))[:, None] - .10 * leaf * (1 - np.abs(np.cos(7 * a))[None])
    rr = r[:, None] * flute + 9 * np.minimum(band, 1)[:, None]
    joint = np.exp(-(((z + 80) % 218 - 109) / 1.7) ** 2)
    x, y = np.cos(a), np.sin(a)
    rr = rr - 2.6 * joint[:, None] + 2.2 * noise(x[None] * 2 + seed, y[None] * 2, z[:, None] / 60.) + 5 * np.minimum(noise(x[None] * 1.2 + seed, y[None] * 1.2 + 4, z[:, None] / 210.), 0)
    rr[-1] *= .55
    p = np.stack([rr * x, rr * y, np.repeat(z[:, None], around + 1, 1)], -1)
    p[:, -1] = p[:, 0]
    p = p.reshape(-1, 3)
    tri = ct.quads(high, around + 1)[:, ::-1]
    tri = ct.facing(p, tri, p[tri].mean(1) * (1, 1, 0))
    if not whole:
        m = p[tri].mean(1)
        tri = tri[m[:, 2] < tall * .55 + 210 * noise(m[:, 0] / 90., m[:, 1] / 90., np.array(seed))]
    own = -.05 - .9 * ((np.floor((p[:, 2] + 189) / 218) * .618 + seed * .37) % 1)
    foot = Pile(int(seed) + 3)
    for k, (w, h) in enumerate(((400, 60), (340, 44))):
        for i in (-1, 1):
            for j in (-1, 1):
                foot.add((w / 2 - 1, w / 2 - 1, h), (i * w / 4, j * w / 4, -30 + 50 * k))
    return rp.merge([(p, tri, np.stack([own, p[:, 2] / 100], 1)), foot.mesh()])


DOOR = (900., 0., 300.)  # crown, foot and half the width of the doorway to the disc; mist_wall() in realm_props.py fills it


def disc_gate():
    """What shuts off the disc from the way: a gatehouse with one tall doorway, and ruined walls from there to the rock on both sides. Along x, 66 m; one goes through it along y."""
    seed = 31.
    pile = Pile(31)
    rng = pile.rng
    crown, foot, half = DOOR
    wide, high = hanging(crown, foot, half)
    mid, end, deep, thin = 700., 3300., 330., 210.
    # How high it stands at x: the gatehouse almost whole, the walls lower and lower and broken in bays
    def top(x):
        a = abs(x)
        if a < mid:
            return 1420. - 150. * max(0., lost(x, 1300., seed, 260.)) - (130. if a > 560 else 0.)
        return max(560., 1010. - .10 * (a - mid) + 230. * lost(x, 700., seed + 2., 520.) - 190. * math.exp(-((x - 1500.) / 190.) ** 2) - 260. * math.exp(-((x + 2500.) / 260.) ** 2))
    course = 62.
    for row in range(int((1420 + 320) / course)):
        z = -300 + (row + .5) * course
        for a, b, d in ((-end, -mid, thin), (-mid, 0, deep), (0, mid, deep), (mid, end, thin)):
            s = a - (rng.uniform(20, 80) if row % 2 else 0)
            while s < b - 6:
                w = rng.uniform(84, 168)
                s0, s1 = max(s, a), min(s + w, b)
                s1 = b if b - s1 < 34 else s1
                s = s1 if s1 == b else s + w
                if z < crown + 70:                                                         # the doorway, and the ring of stones round it
                    edge = (float(wide(max(z, 0.))) + 62.) if z < crown else 0.
                    s0, s1 = (max(s0, edge), s1) if a >= 0 else (s0, min(s1, -edge))
                x = (s0 + s1) / 2
                if s1 - s0 < 15 or z > top(x) or (abs(x) < half and crown - 40 < z < high(x) + 66):
                    continue
                for y in (-1, 1):
                    pile.add((s1 - s0 - 1.5, d / 2 - 1, course - 1.3), (x, y * d / 4, z))
    arch(pile, crown, foot, half, 66, deep + 46, stone=62.)
    for side in (-1, 1):                                                                   # jambs below the spring of it, buttresses along the walls
        for k in range(4):
            pile.add((64, deep + 46, 72), (side * (half + 33), 0, -36 - 73 * k))
        for x in np.arange(mid + 330, end, 620.):
            for y in (-1, 1):
                z = -300.
                while z < min(top(side * x) - 130, 760):
                    out = 118 if z < 230 else 74
                    pile.add((124, out, 60), (side * x, y * (thin / 2 + out / 2), z + 31))
                    z += 62
        for x in np.arange(mid + 60, end, 118.):                                           # a ledge half way up the walls
            if top(side * x) > 640:
                for y in (-1, 1):
                    pile.add((115, 34, 30), (side * x, y * (thin / 2 + 13), 520))
    parts = [pile.mesh(shifted=.8, leans=.25)]
    zs = np.linspace(-20, crown - 1, 60)
    curve = np.stack([np.concatenate([-wide(zs), wide(zs)[::-1]]), np.zeros(120), np.concatenate([zs, zs[::-1]])], 1)
    for y in (-1, 1):
        out = np.array((0., y, 0))
        face = y * (deep / 2 + 23)
        parts += ms.run(curve * (1.075, 1, 1.03) + (0, face - y * 8, 0), out, ms.HOOD, rng, 120., .95, lambda p: lost(p[0], p[2], seed + y, 330.) < .26, worn=2.2)
        t = np.linspace(-mid - 10, mid + 10, 40)[::-y]
        for z, prof, size in ((1150., ms.CORNICE, 1.), (1010., ms.STRING, 1.)):
            parts += ms.run(np.stack([t, 0 * t + y * deep / 2, 0 * t + z], 1), out, prof, rng, 120., size, lambda p: lost(p[0], p[2], seed + 4. + y, 380.) < .34)
        for side in (-1, 1):                                                               # bound reeds beside the doorway, a ring over each
            parts.append(ms.shaft((side * 530, y * (deep / 2 + 48), -20), 960, 43, seed + side, 7, cup=1.7))
            middle = (side * 530, y * deep / 2, 1082)
            for r, prof, size in ((46, ms.ROLL, .8),):
                parts += ms.run(ms.ring(middle, r, out), out, prof, rng, 70., size)
    for k in range(26):                                                                    # what has come down lies along its foot
        x = rng.choice((-1, 1)) * rng.uniform(mid, end)
        r = rng.uniform(26, 74)
        parts.append(rp.split(r * rng.uniform((1.2, .9, .7), (2., 1.5, 1.1)), (x, rng.choice((-1, 1)) * rng.uniform(thin / 2 + 60, 330), r * .1), rng, ct.tilt(rng.normal(0, 18), rng.uniform(0, 360), rng.normal(0, 18)), 11, .2))
    return rp.merge(parts)


def raft():
    """The floor of the lift, nine metres across, its upper side at z = 0. Nothing holds it: a shallow dish of stone that floats, below it a hull like that of a boat, with ribs
    of bound reeds that meet in a bud. Light stands in its seams."""
    rng = np.random.default_rng(17)
    parts = []
    for r, n, w in ((92, 8, 84), (182, 16, 88), (284, 22, 108), (386, 30, 88)):              # slabs hewn for their ring, narrower on the inner side
        for k in range(n):
            q, t = rp.block((w, 2 * np.pi * r / n - 1.5, 30), (0, 0, -15.5 + rng.normal(0, .25)), rng, None, 6.)[:2]
            g = 2 * np.pi * (k + .5 * (n % 4 == 0)) / n + q[:, 1] / r
            parts.append((np.stack([(r + q[:, 0]) * np.cos(g), (r + q[:, 0]) * np.sin(g), q[:, 2]], 1), t))

    def round_(r, z, count=150):
        g = np.linspace(0, -2 * np.pi, count + 1)
        return np.stack([r * np.cos(g), r * np.sin(g), np.full(count + 1, float(z))], 1), np.stack([np.cos(g), np.sin(g), 0 * g], 1)

    def lit(pieces):
        """Seams with light in them, see SIGNS in realm_paint.py."""
        return [(p, tri, np.stack([np.full(len(p), .92), 0 * p[:, 2]], 1)) for p, tri, _ in pieces]
    up = np.array((0, 0, 1.))
    parts.append(rp.lath([(47, -24), (47, -4), (43, 1.5), (34, 3), (0, 3)], 60, .3, 5.))     # the stone in its middle
    for r in (48.5, 137.5, 229):
        parts += lit(ms.run(round_(r, -3.)[0], up, ms.BAR, rng, 60. + r / 4, .30, worn=.2))
    parts += ms.run(*round_(432, -29), ms.CORNICE, rng, 88., .75)                           # the rim, and a low kerb on it
    parts += ms.run(round_(446, 0)[0], up, ms.HOOD, rng, 88., .42)
    parts += lit(ms.run(*round_(428, -70), ms.BAR, rng, 90., .62, worn=.2))
    # The hull, in courses, and its ribs
    hull = lambda u: (428 * np.cos(u * np.pi / 2) ** .72, -62 - 176 * np.sin(u * np.pi / 2) ** 1.1)  # noqa: E731
    u, a = np.linspace(0, .97, 70), np.linspace(0, 2 * np.pi, 193)
    r, z = hull(u)
    hollow = .5 + .5 * np.cos(12 * a)
    deep = np.sin(np.pi * np.clip(u, 0, 1)) ** .6
    p = np.stack([np.outer(r - 0 * u, np.cos(a)), np.outer(r, np.sin(a)), z[:, None] + 15 * deep[:, None] * (1 - hollow) + 1.6 * noise(np.outer(r, np.cos(a)) / 40., np.outer(r, np.sin(a)) / 40., 0 * z[:, None])
                  + 2.6 * np.exp(-((np.mod(r[:, None], 72.) - 36) / 1.6) ** 2)], -1)
    p[:, -1] = p[:, 0]
    p = p.reshape(-1, 3)
    tri = ct.facing(p, ct.quads(70, 193), np.tile((0, 0, -1.), (2 * 69 * 192, 1)))
    of = np.floor(np.hypot(*p[tri].mean(1)[:, :2].T) / 72.).astype(int)                     # every course is a stone of its own
    both, new = np.unique(tri * 8 + of[:, None], return_inverse=True)
    parts.append((p[both // 8], new.reshape(tri.shape), np.stack([-.05 - .9 * ((both % 8) * .618 % 1), p[both // 8][:, 2] / 100 + 3], 1)))
    for k in range(12):
        g = 2 * np.pi * k / 12
        o = np.array((np.cos(g), np.sin(g), 0))
        r, z = hull(np.linspace(.03, .93, 40))
        line = np.outer(r, o) + np.outer(z - 1, up)
        out = np.stack([np.gradient(z), -np.gradient(r)], 1)
        out = np.outer(-np.abs(out[:, 1]), up) + np.outer(np.abs(out[:, 0]), o)
        parts += ms.run(line, out, ms.ROLL, rng, 74., 1.25)
        g += np.pi / 12
        o = np.array((np.cos(g), np.sin(g), 0))
        r, z = hull(np.linspace(.10, .74, 30))
        parts += lit(ms.run(np.outer(r, o) + np.outer(z + 14, up), -up, ms.BAR, rng, 90., .42, worn=.2))
    p, tri, uv = ms.bud((0, 0, 0), 62, 58, 2., 8)                                             # turned over, it closes the hull
    parts.append((p * (1, -1, -1) + (0, 0, -222), tri, uv))
    return rp.merge(parts)


def stones():
    """What goes round under the dish while it floats: a ring of the same stone, long broken, with gaps in it, and splinters that have stayed with it."""
    rng = np.random.default_rng(31)
    pile = Pile(31)
    parts = []
    g = 0.
    while g < 2 * np.pi - .12:
        wide = rng.uniform(.14, .34)
        mid, r, z = g + wide / 2, 418 + rng.normal(0, 7), -176 + rng.normal(0, 9)
        if rng.random() < .80:
            e = np.linspace(mid + wide / 2, mid - wide / 2, 9)
            line = np.stack([r * np.cos(e), r * np.sin(e), z + rng.normal(0, 7) * np.linspace(-1, 1, 9)], 1)
            out = np.stack([np.cos(e), np.sin(e), 0 * e], 1)
            prof = [(-24, -20), (14, -20), (22, -13), (24, -4), (19, 0), (24, 4), (22, 13), (14, 20), (-24, 20)]
            closed = prof + [(-24, -20)]
            parts += ms.run(line, out, closed, rng, 400., 1.)
            parts += [(p, tri, np.stack([np.full(len(p), .92), 0 * p[:, 2]], 1)) for p, tri, _ in ms.run(line + 19 * out, out, ms.BAR, rng, 400., .26, worn=.2)]
        g += wide + rng.uniform(.03, .10)
    for _ in range(46):
        a, r = rng.uniform(0, 2 * np.pi), rng.uniform(330, 462)
        pile.add(rng.uniform((9, 7, 5), (34, 24, 18)), (r * np.cos(a), r * np.sin(a), -205 + rng.normal(0, 34)), ct.tilt(*rng.uniform(0, 360, 3)))
    return rp.merge(parts + [pile.mesh(3.)])


def well(deep=2350.):
    """The shaft of the lift: a kerb round it at z = 0, and the stones it is lined with, in rings; every fifth stands out."""
    pile = Pile(23)
    for r, n, w, top, high in ((566, 26, 148, 8, 60), (700, 30, 112, 3, 50)):
        for k in range(n):
            g = 2 * np.pi * (k + .5 * (r > 600)) / n
            pile.add((w, 2 * np.pi * r / n - 2, high), (r * np.cos(g), r * np.sin(g), top - high / 2), ct.tilt(0, np.degrees(g)))
    z, k = -52., 0
    while z > -deep:
        high = 96 if k % 5 else 58
        out = 0 if k % 5 else 20
        for i in range(28):
            g = 2 * np.pi * (i + .5 * (k % 2)) / 28
            r = 588 - out
            if z < -deep + 420 and noise(np.array(np.cos(g) * 1.7), np.array(np.sin(g) * 1.7), np.array(k * .4)) > .12 + (z + deep) / 900.:
                continue                                       # its last rings have begun to fall
            pile.add((82, 2 * np.pi * r / 28 - 2, high - 2), (r * np.cos(g), r * np.sin(g), z - high / 2), ct.tilt(0, np.degrees(g)))
        z -= high
        k += 1
    return pile.mesh(3., .8, .3)


def berth():
    """Where the dish comes to rest in the river: a ring of slabs even with its upper side at z = 0, two broad steps down from it to the sand, and below it the courses that
    hold the pool open. Without it there is a gap of three metres round the dish, and nobody steps over that."""
    pile = Pile(37)
    for r, n, w, top, high in ((531, 26, 106, 0, 56), (649, 30, 126, -15, 56), (778, 36, 128, -29, 60)):
        for k in range(n):
            g = 2 * np.pi * (k + .5 * (r == 649)) / n
            pile.add((w, 2 * np.pi * r / n - 2, high), (r * np.cos(g), r * np.sin(g), top - high / 2), ct.tilt(0, np.degrees(g)))
    for c in range(3):
        for k in range(26):
            g = 2 * np.pi * (k + .5 * (c % 2 == 0)) / 26
            pile.add((88, 2 * np.pi * 545 / 26 - 2, 78), (545 * np.cos(g), 545 * np.sin(g), -57 - 80 * c - 39), ct.tilt(0, np.degrees(g)))
    return pile.mesh(3., .8, .3)


MOVES = dict(SM_LiftRaft=raft,SM_LiftStones=stones)   # for the keeper (SiofraKeeper.cpp), not for the level
MESHES = dict(SM_PropCityDiscGate=disc_gate, SM_PropCityWell=well, SM_PropCityBerth=berth,SM_PropCitySpanA=lambda: span(3), SM_PropCitySpanB=lambda: span(11, .75), SM_PropCityBellA=lambda: bell_house(4, 4900.), SM_PropCityBellB=lambda: bell_house(9, 3400., 640.),
              SM_PropCityRing=lambda: tide_ring(6), SM_PropCityFrontA=lambda: front(5, 5), SM_PropCityFrontB=lambda: front(12, 3, 5), SM_PropCityFrontC=lambda: front(12, 2, 5), SM_PropCityQuay=quay,
              SM_PropCityReedA=lambda: reed_column(1.), SM_PropCityReedB=lambda: reed_column(4., 1500., 118., False),
              SM_CreeperA=lambda: ms.creeper(1), SM_CreeperB=lambda: ms.creeper(2, 300., 420., 13), SM_CreeperC=lambda: ms.creeper(5, 560., 860., 24))


def make(name):
    rp.MESHES.update(MESHES)
    rp.KEPT.update(MOVES)
    return rp.make(name)


if __name__ == '__main__':
    words = sys.argv[1:]
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(make, [n for n in (*MESHES, *MOVES) if not words or any(w in n for w in words)]):
            print(line, flush=True)
