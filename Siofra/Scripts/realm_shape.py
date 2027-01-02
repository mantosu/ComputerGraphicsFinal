"""The two kilometres before the bank of the river: where the way runs, how wide and how high it is, how high the rock stands beside it, what turns off from it.
Everything that builds or fills this land asks here, so that ground, rock, houses, foes and the code agree.

python -E -X utf8 realm_shape.py      measures the way and draws Saved/Realm/plan.png

A tower hangs from the roof of the cavern over the last place, the disc. The way goes round it in three arcs, each closer than the one before, so whoever looks up knows
how far they have come. Then it goes down to the bank, to where the river's own level begins.
World coordinates: cm, z up, the water at 0. s: cm along the way from its beginning. off: cm beside it, positive to the right hand of whoever walks it (y grows to the right).
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

LONG = 200000.                  # the whole way, up to BANK
MIDDLE = np.array((-7500., 300.))  # the disc, and the tower over it
BANK = (6300., -102.)           # where one used to begin
STEP = 50.                      # cm between two points of the way

# name, where it begins (cm of the way)
LIFT = 11000.                   # here the way ends in a shaft; what comes after begins right below it, TOP deeper. The two lie over each other: field(layer=)
TOP = 12000.                    # how high the room of the lift lies over the river
LIP = TOP - 2000.               # and where the shaft ends and the river and all its sky lie open: from there it is still a hundred metres down
PARTS = (('Hollow', 0.), ('Reeds', LIFT), ('Wrecks', 42000.), ('Steles', 70000.), ('Village', 105000.), ('Roots', 150000.), ('Disc', 175000.))

# Angle round MIDDLE (degrees) and distance from it. The first two follow from LONG, see way()
ARCS = ((125, 36500), (145, 33000), (165, 36000), (185, 33300), (205, 36600), (224, 34000), (239, 33600), (249, 29800), (252, 25800),      # the outer arc, and in
        (244, 22600), (230, 21000), (212, 23000), (195, 20400), (178, 22900), (160, 20300), (142, 22500), (127, 21000), (116, 18400),      # the middle one, back again
        (111, 15000), (118, 12000), (133, 10600), (152, 11300), (170, 9700), (180, 7000), (180, 3800))                                      # the inner one, and to the disc
DOWN = ((-7500, 300), (-5000, 300), (-2200, 420), (400, 380), (2400, 330), (4200, 120), BANK)

# s, height of the floor, half the width of what is open, height of the rock beside it above the floor
ROWS = np.array((
    (0, TOP + 230, 780, 1500), (1700, TOP + 230, 740, 1500), (2700, TOP + 210, 330, 1400), (5200, TOP + 120, 420, 1500), (7600, TOP + 10, 360, 1500), (9000, TOP, 820, 1700), (10999, TOP, 860, 1700),  # an old refuge high in the rock
    (LIFT, 12, 1700, 2300), (12200, 0, 2300, 2000), (14000, -18, 3000, 1500),                                                                     # where the lift comes down (20000, -24, 4000, 900), (28000, -20, 3600, 1000), (34000, -26, 4200, 900), (40000, -14, 2800, 1500),              # the reeds
    (43000, -16, 2900, 1700), (47000, -24, 3700, 1100), (56000, -18, 4100, 900), (64000, -26, 3700, 1100), (69000, -16, 2900, 1700),             # the river goes on: Wrecks
    (72000, -20, 2800, 1700), (77000, -26, 3500, 1200), (86000, -18, 3800, 1000), (91000, -22, 3300, 1200), (99000, -14, 2700, 1700), (103000, 30, 1700, 2300),  # and Steles, up to the quays of the city
    (107000, 190, 1500, 2300), (113000, 560, 2600, 1700), (122000, 1130, 2900, 1500), (131000, 1690, 2700, 1500), (140000, 2080, 2500, 1700), (148000, 2300, 1200, 2500),  # the village
    (151000, 2290, 620, 2900), (157000, 2150, 760, 2900), (164000, 1950, 700, 2900), (171000, 1760, 820, 2900), (175000, 1700, 1100, 2500),      # the roots
    (180000, 1590, 1500, 1500), (184000, 1500, 2300, 1100), (186500, 1500, 3000, 700), (189500, 1500, 2300, 900), (191500, 1330, 800, 1900),     # the disc
    (195000, 560, 620, 2500), (197600, 130, 800, 2700), (199000, 60, 1500, 2500), (200000, 40, 1900, 1500)), float)

# Where rock closes overhead: s, how much, how high. Whole passages at both ends of the way, and between two parts an arch one goes through before the next one opens
ROOF = np.array((
    (0, 1, 1050), (1900, 1, 980), (3000, 1, 720), (7400, 1, 760), (9000, 1, 1300), (10999, 1, 1400), (LIFT, 0, 1900), (103900, 0, 1900), (104900, 1, 1500), (106200, 1, 1450), (107300, 0, 1900),
    (148600, 0, 2000), (150000, 1, 1500), (152000, 1, 1250), (172500, 1, 1250), (174000, 1, 1600), (175400, 0, 2000), (200000, 0, 1900)), float)  # none before the bank: what was left where it ended stuck out like the head of an animal

# What turns off: rows of (s, off, half the width, height above the floor of the way there). They begin and end on the way or in the dark.
SIDES = dict(
    Islet=((25500, 0, 700, 0), (26500, -3200, 500, 0), (27300, -5400, 900, 90), (28000, -7000, 1300, 160)),                 # an island in the reeds
    Hull=((51000, 0, 500, 0), (52500, 2300, 520, 10), (55500, 3700, 700, 30), (58500, 2500, 520, 10), (60000, 0, 500, 0)),  # past the sunken bell house
    Lane=((79500, 0, 500, 0), (81500, -2900, 420, 40), (85500, -4300, 480, 80), (90500, -4100, 480, 60), (93500, -2500, 420, 30), (95000, 0, 500, 0)),  # along the dry bank
    Yard=((117500, 0, 500, 0), (118600, -3000, 420, 260), (120500, -4700, 1000, 420)),                                      # a court over the roofs
    Hollowed=((160500, 0, 420, 0), (161500, -1700, 330, -60), (162800, -2900, 700, -90)),                                   # a chamber between the roots
    )
# Two ways back through the rock between two arcs, each shut until one has come from its far side: from s to s, half the width. The first goes from the village
# down to the lamp of the steles, the second from below the disc to the upper village
BACK = dict(Latch=(127000., 74600., 300.), Drop=(181000., 135500., 320.))
# s, off. What is kept of a game counts them: whoever changes this row also changes Moved in SiofraKeeper.cpp. 170 to 390 m from one to the next, and one before each great foe;
# lamp_check.py looks whether each has room
LAMPS = dict(Hollow=(9800, 260), Shallows=(35000, -420), Steles=(73500, 420), Village=(108300, -560), Upper=(133000, 420), Nave=(160700, 330), Disc=(177500, 620))
# Where there were more of them until the last day of the year. Their places stay clear, so that everything else stands where it has been walked round and looked at
CLEAR = ((54200, -700), (149000, -420), (22600, 420), (42700, 380), (64700, 420), (82500, -420), (90700, 420), (96000, 420), (117300, 480), (140500, -480), (170000, -330))


# Who stands where: kind (SiofraFoe.cpp), s, off, which way they look (degrees from whoever comes along the way towards them; 180: they turn their back), group (who belongs to the
# same one wakes together), how far they stroll, whether they lie and wait. Every part has its quiet stretch first, then one that teaches, one that tests, and a place to breathe
POSTS = (
    # The reeds. One alone with its back turned; two of which one lies in the water; the first pack; the first that reaches far
    ('Drag', 15400, 150, 180, 0, 700, 0),
    ('Drag', 19400, 500, 20, 1, 0, 0), ('Drag', 20100, -700, 0, 1, 0, 1),
    ('Crawl', 24600, -850, 0, 2, 0, 1), ('Crawl', 25000, -950, 0, 2, 0, 1), ('Drag', 25200, 350, 0, 2, 0, 0),  # nobody waits where the water is too deep to roll
    ('Drag', 27200, -5200, 90, 3, 0, 0), ('Crawl', 27700, -6300, 40, 3, 0, 1), ('Crawl', 28000, -6500, 60, 3, 0, 1), ('Lamp', 28100, -7200, 60, 3, 0, 0),
    ('Pole', 29600, -400, 0, 4, 500, 0), ('Drag', 30300, 700, 30, 4, 0, 0),
    ('Crawl', 33000, 350, 0, 5, 0, 1), ('Crawl', 33250, 650, 0, 5, 0, 1), ('Crawl', 33300, 100, 0, 5, 0, 1),
    ('Pole', 36950, 200, 0, 6, 0, 0), ('Drag', 39000, -200, 0, 7, 0, 0), ('Lamp', 39900, 500, 0, 7, 0, 0),
    # The wrecks. One behind stone where the way is narrow; light that flies from the dyke while one fights below it
    ('Slab', 44600, 0, 0, 10, 0, 0),
    ('Drag', 47800, 300, 0, 11, 400, 0), ('Drag', 48600, -500, 0, 11, 0, 0), ('Lamp', 50200, -1500, 0, 11, 0, 0),
    ('Crawl', 53600, 3000, 0, 12, 0, 1), ('Crawl', 54100, 2800, 0, 12, 0, 1), ('Crawl', 54700, 2900, 0, 12, 0, 1), ('Pole', 57200, 3000, 0, 12, 0, 0),
    ('Pole', 58400, -500, 0, 13, 0, 0), ('Drag', 58900, 400, 0, 13, 0, 0),
    ('Slab', 61800, 200, 0, 14, 0, 0), ('Lamp', 63000, 900, 0, 14, 0, 0), ('Lamp', 63300, -1100, 0, 14, 0, 0),
    ('Drag', 66200, 0, 180, 15, 500, 0), ('Drag', 66900, 500, 0, 15, 0, 1),
    # The steles. Nobody is seen; they lie behind the stones. The keeper in the middle of it
    ('Drag', 76300, -650, 60, 20, 0, 1), ('Drag', 77200, 700, -50, 20, 0, 1),
    ('Crawl', 79900, 400, 0, 21, 0, 1), ('Crawl', 80200, -200, 0, 21, 0, 1), ('Crawl', 80700, 700, 0, 21, 0, 1),
    ('Pole', 84300, -4000, 0, 22, 0, 0), ('Drag', 86200, -4350, 0, 22, 0, 1), ('Slab', 89700, -4200, 0, 23, 0, 0),
    ('Slab', 84700, 200, 0, 24, 0, 0), ('Lamp', 86000, 1000, 0, 24, 0, 0), ('Drag', 88600, -500, 0, 28, 0, 1),
    ('Twin', 92600, 0, 0, 25, 0, 0),
    ('Drag', 98300, 400, 0, 26, 0, 0), ('Drag', 98700, -500, 0, 26, 0, 1), ('Lamp', 99900, 0, 0, 26, 0, 0),
    ('Pole', 101600, 0, 0, 27, 0, 0),
    # The village. More of them together, and lamps over the lanes
    ('Drag', 110600, 200, 180, 30, 500, 0), ('Lamp', 112000, 1300, 0, 30, 0, 0),
    ('Slab', 114700, -200, 0, 31, 0, 0), ('Drag', 115300, 600, 0, 31, 0, 0), ('Crawl', 115800, -900, 0, 31, 0, 1),
    ('Crawl', 118900, -2900, 60, 32, 0, 1), ('Crawl', 119600, -4000, 60, 32, 0, 1), ('Slab', 120500, -4400, 60, 32, 0, 0),
    ('Lamp', 119800, 900, 0, 33, 0, 0), ('Lamp', 122500, -600, 0, 39, 0, 0), ('Pole', 119300, 0, 0, 33, 0, 0),
    ('Drag', 124000, -300, 0, 34, 600, 0), ('Drag', 124600, 700, 0, 34, 0, 0), ('Drag', 125300, 100, 0, 34, 0, 1),
    ('Slab', 129200, 300, 0, 35, 0, 0), ('Pole', 129900, -300, 0, 35, 0, 0),
    ('Crawl', 137600, 300, 0, 36, 0, 1), ('Crawl', 137900, -300, 0, 36, 0, 1), ('Crawl', 138200, 700, 0, 36, 0, 1), ('Drag', 138900, 0, 0, 36, 0, 0),
    ('Slab', 142000, 0, 0, 37, 0, 0), ('Lamp', 143200, 800, 0, 37, 0, 0), ('Drag', 144900, -500, 0, 29, 0, 0),
    ('Pole', 146300, 300, 0, 38, 0, 0), ('Pole', 146900, -400, 0, 38, 0, 0),
    # The roots. Dark; what one sees of them is the light in their chests
    ('Crawl', 153200, 200, 0, 40, 0, 1), ('Crawl', 153600, -250, 0, 40, 0, 1),
    ('Drag', 156200, 0, 0, 41, 400, 0), ('Pole', 159200, 200, 0, 42, 0, 0),
    ('Drag', 162100, -2300, 0, 43, 0, 1), ('Drag', 162900, -2700, 0, 43, 0, 1),
    ('Crawl', 164000, 0, 0, 44, 0, 1), ('Crawl', 164300, 300, 0, 44, 0, 1), ('Crawl', 164500, -300, 0, 44, 0, 1), ('Lamp', 165700, 0, 0, 44, 0, 0),
    ('Slab', 168200, 0, 0, 45, 0, 0), ('Crawl', 168700, 350, 0, 45, 0, 1), ('Crawl', 168900, -350, 0, 45, 0, 1),
    ('Drag', 171700, 300, 0, 46, 0, 1), ('Drag', 172100, -300, 0, 46, 0, 1),
    # The disc
    ('Bearer', 187200, 0, 0, 50, 0, 0))
MISTS = dict(MistIn=182400., MistOut=190600.)  # before and behind the one on the disc


def smooth(a, z, x):
    u = np.clip((x - a) / (z - a), 0, 1)
    return u * u * (3 - 2 * u)


def _curve(pts, step):
    """A smooth line through points, evenly divided."""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    res = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t0, t1 = 0., math.dist(a, b) ** .5
        t2 = t1 + math.dist(b, c) ** .5
        t3 = t2 + math.dist(c, d) ** .5
        t = np.linspace(t1, t2, max(8, int(math.dist(b, c) / 25)), endpoint=False)[:, None]
        a1, a2, a3 = (a * (t1 - t) + b * (t - t0)) / (t1 - t0), (b * (t2 - t) + c * (t - t1)) / (t2 - t1), (c * (t3 - t) + d * (t - t2)) / (t3 - t2)
        b1, b2 = (a1 * (t2 - t) + a2 * (t - t0)) / (t2 - t0), (a2 * (t3 - t) + a3 * (t - t1)) / (t3 - t1)
        res.append((b1 * (t2 - t) + b2 * (t - t1)) / (t2 - t1))
    q = np.vstack(res + [p[-2:-1]])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    n = max(2, round(far[-1] / step) + 1)
    at = np.linspace(0, far[-1], n)
    return np.stack([np.interp(at, far, q[:, k]) for k in range(2)], 1), far[-1]


def _round(first):
    arcs = ((first, 35200), (first + (125 - first) * .45, 33600)) + ARCS
    return [tuple(MIDDLE + r * np.array((math.cos(math.radians(a)), math.sin(math.radians(a))))) for a, r in arcs] + list(DOWN)


def _way():
    """The first angle is the one with which the whole is as long as LONG."""
    lo, hi = 20., 121.
    for _ in range(40):
        mid = (lo + hi) / 2
        if _curve(_round(mid), 200.)[1] > LONG:
            lo = mid
        else:
            hi = mid
    return _curve(_round(lo), STEP) + (lo,)


XY, MEASURED, FIRST = _way()
S = np.linspace(0, LONG, len(XY))
AHEAD = np.gradient(XY, axis=0)
AHEAD /= np.linalg.norm(AHEAD, axis=1, keepdims=True)
RIGHT = np.stack([-AHEAD[:, 1], AHEAD[:, 0]], 1)


def row(s, k):
    """Column k of ROWS at s, without corners."""
    i = np.clip(np.searchsorted(ROWS[:, 0], s, 'right') - 1, 0, len(ROWS) - 2)
    a, b = ROWS[i], ROWS[i + 1]
    return a[..., k] + (b[..., k] - a[..., k]) * smooth(0, 1, (s - a[..., 0]) / (b[..., 0] - a[..., 0]))


def roof(s):
    """How much the rock closes overhead at s, and how high above the floor."""
    return np.interp(s, ROOF[:, 0], ROOF[:, 1]), np.interp(s, ROOF[:, 0], ROOF[:, 2])


def at(s, off=0.):
    """x, y, height of the floor there, heading in degrees."""
    x, y = (np.interp(s, S, XY[:, k]) for k in range(2))
    rx, ry = (np.interp(s, S, RIGHT[:, k]) for k in range(2))
    return x + rx * off, y + ry * off, row(np.asarray(s, float), 1), np.degrees(np.arctan2(-rx, ry))


def part(s):
    return PARTS[max(i for i, p in enumerate(PARTS) if s >= p[1])][0]


def back(name):
    """Both ends (s, off) of a way back: they look at each other, a little inside the open land."""
    a, b, _ = BACK[name]
    p, q = np.array(at(a)[:2]), np.array(at(b)[:2])
    ends = []
    for s, way in ((a, q - p), (b, p - q)):
        i = int(round(s / STEP))
        ends.append((s, float(np.sign(way @ RIGHT[i]) * .55 * row(np.array(s), 2))))
    return ends


def door(name):
    """Where the way back is shut: x, y, heading (degrees) of whoever comes from where it opens. It stands a little way in from the end one sees first."""
    far, near = (np.array(at(*e)[:2]) for e in back(name))
    way = (near - far) / np.linalg.norm(near - far)
    in_ = near - way * (.45 * float(row(np.array(BACK[name][1]), 2)) + 420.)
    return in_[0], in_[1], math.degrees(math.atan2(way[1], way[0]))


def _samples():
    """Everything that is open, as discs: x, y, height, half width, height of the rock, s, 0 for the way itself or the number of the side way."""
    res = [np.stack([XY[:, 0], XY[:, 1], row(S, 1), row(S, 2), row(S, 3), S, 0 * S], 1)]
    ways = [np.array(r, float) for r in SIDES.values()]
    ways += [np.array([(s, off, BACK[name][2], 0.) for s, off in back(name)]) for name in BACK]
    for n, r in enumerate(ways, 1):
        x, y, z, _ = at(r[:, 0], r[:, 1])
        q, long = _curve(np.stack([x, y], 1), STEP) if len(r) > 2 else (np.linspace((x[0], y[0]), (x[1], y[1]), max(2, int(math.dist((x[0], y[0]), (x[1], y[1])) / STEP))), 0)
        near = np.array([np.argmin(np.linalg.norm(q - (a, b), axis=1)) for a, b in zip(x, y)])
        near[0], near[-1] = 0, len(q) - 1
        u = np.arange(len(q))
        res.append(np.stack([q[:, 0], q[:, 1], np.interp(u, near, z + r[:, 3]), np.interp(u, near, r[:, 2]), np.full(len(q), 1700.), np.interp(u, near, r[:, 0]), np.full(len(q), float(n))], 1))
    return np.vstack(res)


DISCS = _samples()


CLOSED = [n for n, k in enumerate(list(SIDES) + list(BACK), 1) if k in ('Hollowed', *BACK)]  # side ways with a roof of their own


def field(x, y, reach=9000., more=False, layer=None):
    """For places (arrays of one shape): how far inside the open land they lie (cm, below zero in the rock), the floor there, the height of the rock, s, off.
    more: also half the width of what is open there, and how much it is one of the CLOSED side ways. layer: 'up' only what comes before the lift, 'low' only what comes after it."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    flat = np.stack([x.ravel(), y.ravel()], 1)
    lo, hi = flat.min(0) - reach, flat.max(0) + reach
    d = DISCS[((DISCS[:, :2] > lo) & (DISCS[:, :2] < hi)).all(1)]
    if layer:
        d = d[(d[:, 5] < LIFT) == (layer == 'up')]
    n = len(flat)
    inside, floor, high = np.full(n, -reach), np.zeros(n), np.full(n, 2500.)
    s, off = np.zeros(n), np.full(n, reach)
    half, shut = np.full(n, 2000.), np.zeros(n)
    if len(d):
        d = d[::2] if len(d) > 800 else d
        for a in range(0, n, 20000):
            p = flat[a:a + 20000]
            far = np.sqrt((p[:, :1] - d[:, 0]) ** 2 + (p[:, 1:2] - d[:, 1]) ** 2)
            deep = d[:, 3] - far
            best = deep.max(1)
            w = np.exp(np.maximum((deep - best[:, None]) / 260., -40.))
            w /= w.sum(1, keepdims=True)
            inside[a:a + 20000], floor[a:a + 20000], high[a:a + 20000] = best, w @ d[:, 2], w @ d[:, 4]
            half[a:a + 20000], shut[a:a + 20000] = w @ d[:, 3], w @ np.isin(d[:, 6], CLOSED).astype(float)
            main = d[:, 6] == 0
            if main.any():
                m = d[main]
                k = far[:, main].argmin(1)
                s[a:a + 20000] = m[k, 5]
                i = np.clip((m[k, 5] / STEP).round().astype(int), 0, len(XY) - 1)
                off[a:a + 20000] = ((p - XY[i]) * RIGHT[i]).sum(1)
    return tuple(v.reshape(x.shape) for v in (inside, floor, high, s, off) + ((half, shut) if more else ()))


def shaft():
    """The middle of the lift (x, y) and which way one looks who has come along the way to it."""
    i = int(round(LIFT / STEP))
    return XY[i], AHEAD[i]


def plan(cell=100.):
    """The land seen from above, for the eye."""
    import stag_look as sl
    x = np.arange(-47000, 7500, cell)
    y = np.arange(-37000, 38000, cell)
    img = np.zeros((len(x), len(y), 3))
    for a in range(0, len(x), 60):
        for b in range(0, len(y), 60):
            gx, gy = np.meshgrid(x[a:a + 60], y[b:b + 60], indexing='ij')
            inside, floor, high, s, _ = field(gx, gy, 6000.)
            u = np.clip(floor / 2300., 0, 1)[..., None]
            land = np.array((60., 92, 104)) * (1 - u) + np.array((226., 208, 160)) * u
            land = np.where((floor < 0)[..., None], np.array((34., 74, 110)), land)
            img[a:a + 60, b:b + 60] = np.where((inside > 0)[..., None], land, np.array((16., 17, 26)) + 14 * np.clip(high / 3000., 0, 1)[..., None])

    def dot(px, py, size, color):
        i, j = int((px - x[0]) / cell), int((py - y[0]) / cell)
        img[max(i - size, 0):i + size + 1, max(j - size, 0):j + size + 1] = color
    for k in range(0, len(XY), 8):
        dot(*XY[k], 0, (250, 250, 250))
    for name, s in PARTS:
        dot(*at(s)[:2], 5, (90, 230, 160))
    for s, off in LAMPS.values():
        dot(*at(s, off)[:2], 4, (255, 170, 60))
    dot(*MIDDLE, 7, (190, 120, 255))
    dot(*BANK, 6, (255, 70, 70))
    img = np.ascontiguousarray(img[::-1])  # ahead, to the gate, is up
    home = os.path.join(HERE, '..', 'Saved', 'Realm')
    os.makedirs(home, exist_ok=True)
    for name, s in PARTS:
        px, py = at(s)[:2]
        sl.text(img, int((py - y[0]) / cell) + 9, len(x) - int((px - x[0]) / cell) - 6, '%d' % (s / 100))
    sl.save(os.path.join(home, 'plan.png'), np.clip(img, 0, 255).astype('u1'))


def code(every=200.):
    """Writes the way for the C++ side: Source/Siofra/SiofraRealm.inl."""
    s = np.arange(0, LONG + 1, every)
    x, y, z, _ = at(s)
    half = row(s, 2)
    lines = ['// Written by Scripts/realm_shape.py; do not change it by hand.', '// The way through the two kilometres before the bank: x, y, height of the floor, half of what is open; one point every %d cm.' % every,
             'constexpr float RealmEvery = %.1ff;' % every, 'constexpr float RealmLip = %.1ff;  // how high the shaft of the lift ends' % LIP,'struct FRealmPoint { float X, Y, Z, Half; };', 'constexpr FRealmPoint RealmWay[] = {']
    for k in range(0, len(s), 6):
        lines.append('\t' + ' '.join('{%.0f.f, %.0f.f, %.0f.f, %.0f.f},' % p for p in zip(x[k:k + 6], y[k:k + 6], z[k:k + 6], half[k:k + 6])))
    lines += ['};', '// Where its parts begin, in cm of the way', 'const TPair<const TCHAR*, float> RealmParts[] = {%s};' % ', '.join('{TEXT("%s"), %.1ff}' % p for p in PARTS)]

    def floor(x_, y_, layer='low'):
        return float(field(np.array([x_]), np.array([y_]), layer=layer)[1][0])

    def spot(name, x_, y_, yaw, layer='low'):
        return '\t{TEXT("%s"), %.0f.f, %.0f.f, %.0f.f, %.1ff},' % (name, x_, y_, floor(x_, y_, layer), yaw)
    lines += ['', '#ifdef REALM_PLACES', '// Who stands where: kind, x, y, z, yaw, group, how far it strolls, whether it lies and waits', 'const FPost RealmPosts[] = {']
    for kind, s_, off, look, group, strolls, lies in POSTS:
        px, py, _, yaw = at(s_, off)
        lines.append('\t{TEXT("%s"), %.0f.f, %.0f.f, %.0f.f, %.1ff, %d, %d.f, %s},' % (kind, px, py, floor(px, py), (yaw + 180 + look + 180) % 360 - 180, group, strolls, 'true' if lies else 'false'))
    lines += ['};', 'const FSpot RealmLamps[] = {'] + [spot(n, *at(*so)[:2], float(at(*so)[3]), 'up' if so[0] < LIFT else 'low') for n, so in LAMPS.items()]
    lines += ['};', 'const FSpot RealmShards[] = {'] + [spot(n, *at(*max(r, key=lambda k: abs(k[1]))[:2])[:2], 0.) for n, r in SIDES.items()]
    lines += ['};', 'const FSpot RealmGates[] = {'] + [spot(n, *door(n)) for n in BACK] + [spot(n, *at(v)[:2], float(at(v)[3])) for n, v in MISTS.items()]
    (px, py), _ = shaft()
    yaw = float(at(LIFT)[3])
    lines += [spot('LiftTop', px, py, yaw, 'up'), spot('LiftFoot', px, py, yaw)]
    lines += [spot(n + end, *at(*e)[:2], 0.) for n in BACK for end, e in zip(('Far', 'Near'), back(n))] + ['};', '#endif', '']  # both ends of the ways back, ASiofraJourney::HearCave()
    with open(os.path.join(HERE, '..', 'Source', 'Siofra', 'SiofraRealm.inl'), 'w', newline='\r\n', encoding='utf-8') as f:
        f.write('\n'.join(lines))


def main():
    code()
    print('the way: %.1f m, first angle %.1f; it begins at %s and ends at %s' % (MEASURED / 100, FIRST, np.round(XY[0]), np.round(XY[-1])))
    for (name, a), b in zip(PARTS, [p[1] for p in PARTS[1:]] + [LONG]):
        z = row(np.array((a, b)), 1)
        print('%-8s %4.0f m, floor from %5.0f to %5.0f, x %6.0f y %6.0f' % (name, (b - a) / 100, z[0], z[1], *at(a)[:2]))
    z = row(S, 1)
    slope = np.degrees(np.arctan(np.abs(np.gradient(z, S)))) * (np.abs(S - LIFT) > 120)
    print('steepest %.1f degrees at %.0f m' % (slope.max(), S[slope.argmax()] / 100))
    turn = np.abs(np.gradient(np.unwrap(np.arctan2(AHEAD[:, 1], AHEAD[:, 0])), S))
    k = (turn * row(S, 2)).argmax()
    print('tightest bend for its width: radius %.0f, half width %.0f at %.0f m' % (1 / turn[k], row(S, 2)[k], S[k] / 100))
    # Two stretches of the way that are not neighbours must have rock between them
    few = np.arange(0, len(XY), 20)
    gap = np.linalg.norm(XY[few][:, None] - XY[few][None], axis=2) - row(S[few], 2)[:, None] - row(S[few], 2)[None]
    gap[np.abs(S[few][:, None] - S[few][None]) < 16000] = 1e9
    i, j = np.unravel_index(gap.argmin(), gap.shape)
    print('least rock between two arcs: %.0f cm, at %.0f m and %.0f m' % (gap[i, j], S[few][i] / 100, S[few][j] / 100))
    for name in BACK:
        a, b = back(name)
        p, q = at(*a), at(*b)
        long = math.dist(p[:2], q[:2])
        print('way back %s: %.0f m long instead of %.0f, %.0f cm down, %.0f degrees' % (name, long / 100, (a[0] - b[0]) / 100, p[2] - q[2], math.degrees(math.atan2(abs(p[2] - q[2]), long))))
    plan()


if __name__ == '__main__':
    main()
