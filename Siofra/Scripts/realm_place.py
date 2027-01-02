"""Where everything stands in the two kilometres before the bank: ships, stones, houses, roots, reeds, rocks, grass, small lights. Needs numpy.

    python -E -P -X utf8 realm_place.py [part ...]       writes SourceAssets/generated/realm_places.json and draws Saved/Realm/place_<part>.png

build_realm.py puts it there. Everything is said in s (cm along the way) and off (cm beside it, to the right hand), as in realm_shape.py.
Rules: two and a half metres to both sides of the middle of the way stay free, and so does the ground round lamps and round whoever stands somewhere.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realm_shape as rs  # noqa: E402
from cg_mesh import noise  # noqa: E402
from realm_city import RISE, front_top  # noqa: E402

OUT = os.path.join(HERE, '..', 'SourceAssets', 'generated')
LOOK = os.path.join(HERE, '..', 'Saved', 'Realm')
rows = np.fromfile(os.path.join(OUT, 'realm_heights.bin'), 'f4')
X0, Y0, CELL, NX, NY = float(rows[0]), float(rows[1]), float(rows[2]), int(rows[3]), int(rows[4])
LOW, UP = ([rows[5 + k * NX * NY:5 + (k + 1) * NX * NY].reshape(NX, NY) for k in two] for two in ((0, 1), (2, 3)))
HIGH, INSIDE = LOW            # Part() takes the other one for what lies before the lift
CLEAR = 250.
SHROOMS = dict(A=(27., 50.), B=(17., 54.), C=(13., 34.), D=(10., 26.), E=(7.5, 16.), F=(15., 42.))  # as in realm_props.py: how wide the cap, how high


def look_up(grid, x, y):
    u, v = (np.asarray(x, float) - X0) / CELL, (np.asarray(y, float) - Y0) / CELL
    i, j = np.clip(u.astype(int), 0, NX - 2), np.clip(v.astype(int), 0, NY - 2)
    u, v = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1)
    return (grid[i, j] * (1 - v) + grid[i, j + 1] * v) * (1 - u) + (grid[i + 1, j] * (1 - v) + grid[i + 1, j + 1] * v) * u


def land(x, y):
    return look_up(HIGH, x, y)


def inside(x, y):
    return look_up(INSIDE, x, y)


# How far a thing reaches from its middle, for what must stay free round it
WIDE = dict(ShipA=950, ShipB=720, ShipRibs=850, Skiff=310, Mooring=110, SteleA=80, SteleB=110, SteleC=70, SteleD=150, SteleE=200, HouseA=540, HouseB=420, Tower=470, Wall=480, StreetArch=640, Dyke=520,
            ColumnA=185, ColumnB=185, ColumnBrokenA=185, ColumnBrokenB=185, Drum=330, Lintel=800, Jars=110, Lantern=45, BannerPole=60, RootArchA=0, RootArchB=0, RootLowA=300, RootLowB=300, RootFall=450,
            CityBellA=1250, CityBellB=950, CityReedA=230, CityReedB=230, CityPillarA=330, CityPillarB=330, CityPillarC=330, CityGiantA=760, CityGiantB=760,
            WoodA=560, WoodB=460, WoodC=480, WoodD=95, WoodE=80, WoodF=110)
PAINT = dict(Wood='Bark', Lantern='OldWood', BannerPole='OldWood', Ship='OldWood', Skiff='OldWood', Mooring='OldWood', HouseAWood='OldWood', Root='Root',
             Column='Stone', Drum='Stone', Lintel='Stone', Plinth='Stone')  # everything else is of hewn stone
BANKS = ('Column', 'Drum', 'Lintel', 'Plinth')  # made for the bank of the river (make_slice_meshes.py): whoever built there built here too


class Part:
    def __init__(self, name):
        global HIGH, INSIDE
        HIGH, INSIDE = UP if name == 'Hollow' else LOW
        self.name = name
        self.rng = np.random.default_rng(sum(map(ord, name)))
        self.first = dict(rs.PARTS)[name]
        self.last = min([p[1] for p in rs.PARTS if p[1] > self.first] + [rs.LONG])
        self.one, self.many, self.glow, self.full, self.fires = [], {}, [], [], []
        # Whoever stands somewhere, and the lamps, keep their room
        self.kept = [(*rs.at(s, off)[:2], 130.) for _, s, off, *_ in rs.POSTS if self.first - 2000 < s < self.last + 2000]
        self.kept += [(*rs.at(s, off)[:2], 420.) for s, off in (*rs.LAMPS.values(), *rs.CLEAR)]
        self.kept += [(*rs.shaft()[0], 730. if name == 'Hollow' else 1150.)]               # nothing stands under the lift
        self.kept += [(*rs.at(*max(r, key=lambda k: abs(k[1]))[:2])[:2], 160.) for r in rs.SIDES.values()]
        for name_ in rs.BACK:                                                              # both ends of the ways back, and before their doors
            self.kept += [(*rs.at(*e)[:2], 520.) for e in rs.back(name_)] + [(*rs.door(name_)[:2], 420.)]
        # The side ways: a lane down the middle of each
        self.lanes = np.array([(d[0], d[1]) for d in rs.DISCS if d[6] > 0])

    # ------------------------------------------------ whether there is room
    def free(self, x, y, r, lane=True):
        if any(math.hypot(x - a, y - b) < r + c for a, b, c in self.kept) or any(math.hypot(x - a, y - b) < r + c for a, b, c in self.full):
            return False
        near = np.hypot(rs.XY[:, 0] - x, rs.XY[:, 1] - y).min()
        if near < CLEAR + r:
            return False
        return not lane or np.hypot(self.lanes[:, 0] - x, self.lanes[:, 1] - y).min() > 170. + r

    # ------------------------------------------------ one thing
    def put(self, name, s, off, turn=0., size=1., sink=0., roll=0., pitch=0., paint=None, wide=None, above=None):
        """turn: 0 looks along the way (its x ahead). It stands on the lowest ground under it, unless above says how high over the ground of the way."""
        x, y, floor, yaw = (float(v) for v in rs.at(s, off))
        r = WIDE.get(name, 100) * size if wide is None else wide
        g = np.linspace(0, 2 * np.pi, 13)
        under = np.append(land(x + .55 * r * np.cos(g), y + .55 * r * np.sin(g)), land(x, y))
        under = under[under > -5000]
        z = float(under.min()) if above is None else floor + above
        kind = paint or next((m for k, m in PAINT.items() if name.startswith(k)), 'KeptStone')
        self.one.append((('SM_' if name.startswith(('Slab',) + BANKS) else 'SM_Prop') + name, kind, round(x, 1), round(y, 1), round(z - sink, 1), roll, pitch, round((yaw + turn) % 360, 2), round(size, 3)))
        if r > 0:
            self.full.append((x, y, .72 * r))
        return x, y, z

    # ------------------------------------------------ what stands at the river too
    def fire(self, s, off, reach=2600.):
        """A high bowl of stone with a fire in it, the only warm light here. If there is no room, somewhere next to it."""
        for k in range(60):
            t, o = s + (k + 1) // 2 * 45 * (-1) ** k, off * (1 + .06 * (k // 6))
            x, y = (float(v) for v in rs.at(t, o)[:2])
            a = np.linspace(0, 2 * np.pi, 13)
            ring = land(x + 70 * np.cos(a), y + 70 * np.sin(a))
            if inside(x, y) > 110 and self.free(x, y, 70., False) and ring.max() - ring.min() < 45 and ring.min() > -30:
                self.fires.append((round(x, 1), round(y, 1), round(float(ring.mean()), 1), reach))
                self.full.append((x, y, 110.))
                small = tuple(a + b for a in ('SM_PropWood', 'SM_Leaf') for b in 'DEF')     # no bough hangs into it
                self.one = [t_ for t_ in self.one if not (t_[0] in small and math.hypot(t_[2] - x, t_[3] - y) < 480 * t_[8] + 60)]
                return
        print('   no room for a fire at %d, %d in %s' % (s, off, self.name))

    def pillar(self, s, off, kind=None, size=1., lean=1.):
        """A column on its plinth, whole or broken; if there is room."""
        x, y = (float(v) for v in rs.at(s, off)[:2])
        if inside(x, y) < 130 or not self.free(x, y, 200 * size):
            return False
        rng = self.rng
        turn = rng.normal(0, 3)
        self.put('Plinth', s, off, turn, size, 30 * size, rng.normal(0, lean), rng.normal(0, lean), wide=0)
        self.put(kind or ('ColumnBrokenA', 'ColumnBrokenB')[rng.integers(2)], s, off, rng.uniform(0, 360), size, -28 * size, rng.normal(0, lean), rng.normal(0, lean))
        return True

    def colonnade(self, a, z, off, every=900., whole=.4, size=.8, lost=.2):
        """Two rows of them beside the way; some whole, some broken, of some only a drum lies there."""
        rng = self.rng
        s = a
        while s < z:
            for side in (-1, 1):
                if rng.random() < lost:
                    x, y = (float(v) for v in rs.at(s, side * (off + 120))[:2])
                    if inside(x, y) > 200 and self.free(x, y, 300 * size):
                        self.put('Drum', s, side * (off + 120), rng.uniform(0, 360), size, -80 * size, 90 + rng.normal(0, 6))
                else:
                    self.pillar(s, side * off, ('ColumnA', 'ColumnB')[rng.integers(2)] if rng.random() < whole else None, size)
            s += every

    # ------------------------------------------------ Halmere: realm_city.py
    def highroad(self, s, bays, turn=0.):
        """It crosses the river on high arches; the way goes through under the middle one. bays: which kind each is, from left to right."""
        for k, kind in enumerate(bays):
            off = 2400. * (k - (len(bays) - 1) / 2)
            a = math.radians(turn)
            self.put('CitySpan' + kind, s - off * math.sin(a), off * math.cos(a), 90 + turn, 1., wide=0, above=20)
        for k in range(len(bays) + 1):
            off = 2400. * (k - len(bays) / 2)
            self.full.append((*(float(v) for v in rs.at(s - off * math.sin(math.radians(turn)), off)[:2]), 420.))

    def bell(self, s, off, kind, size=1.):
        """A bell house, its door to the way, and light in it: warm, so that its windows show against the blue."""
        x, y, z = self.put(kind, s, off, -90 * np.sign(off) + self.rng.normal(0, 14), size, 60, self.rng.normal(0, 1.2), self.rng.normal(0, 1.2))
        for high, power in ((260, 34.), (1250, 26.), (2500, 20.)):
            self.glow.append((round(x, 1), round(y, 1), round(z + high * size, 1), (1., .55, .20), power, 2300. * size))

    def fronts(self, a, z, gaps=(3.4, 5.6)):
        """Halls cut before the rock on both sides, with gaps in which the bare rock shows."""
        for side in (-1, 1):
            s = a + self.rng.uniform(0, 1500)
            while s < z:
                kind, half = (('CityFrontA', 1820), ('CityFrontB', 1300))[self.rng.integers(2)]
                edge = [next((o for o in np.arange(600., 5600., 50.) if float(inside(*rs.at(s + t * half, side * o)[:2])) < 40), 5600.) for t in (-.8, 0., .8)]
                off = side * (float(np.median(edge)) - 60)
                x, y, _, yaw = (float(v) for v in rs.at(s, off))
                if max(edge) - min(edge) < 1300 and not self.blocks(x, y, yaw - 90 * side, half, 260) and not any(math.hypot(x - p, y - q) < half * .7 + r for p, q, r in self.full):
                    slope = math.degrees(math.atan2((edge[2] - edge[0]) * side, 1.6 * half))
                    self.put(kind, s, off, -90 * side + slope, self.rng.uniform(.95, 1.1), 30, wide=0)
                    for t in (-.66, 0., .66):
                        self.full.append((*(float(v) for v in rs.at(s + t * half, off)[:2]), half * .30))
                s += half * self.rng.uniform(*gaps)

    def blocks(self, x, y, yaw, half, deep):
        """Whether something long that looks along yaw would stand in a side way, on a lamp or on somebody."""
        a = math.radians(yaw)
        q = np.vstack([self.lanes[::2]] + [np.array([k[:2]]) for k in self.kept]) - (x, y)
        side, out = q @ (-math.sin(a), math.cos(a)), q @ (math.cos(a), math.sin(a))
        return bool(((np.abs(side) < half + 190) & (np.abs(out) < deep + 190)).any())

    def boulevard(self, a, z, off, gaps=(1.95, 2.5), lost=.08, tall=.45):
        """Halls along both sides of a street, their fronts towards it."""
        for side in (-1, 1):
            s = a + self.rng.uniform(1300, 2000)
            while s < z - 1000:
                kind, half = ('CityFrontA', 1820) if self.rng.random() < tall else ('CityFrontB', 1300)
                o = side * (off + self.rng.uniform(0, 240))
                x, y, _, yaw = (float(v) for v in rs.at(s, o))
                near = np.hypot(rs.XY[:, 0] - x, rs.XY[:, 1] - y).min()
                if self.rng.random() > lost and near > 700 and not self.blocks(x, y, yaw - 90 * side, half, 260) and not any(math.hypot(x - p, y - q) < half * .8 + r for p, q, r in self.full):
                    self.put(kind, s, o, -90 * side + self.rng.normal(0, 2), self.rng.uniform(.92, 1.04), 130, wide=0)
                    for t in np.linspace(-.85, .85, 5):
                        self.full.append((*(float(v) for v in rs.at(s + t * half, o)[:2]), 330.))
                s += half * self.rng.uniform(*gaps)

    def avenue(self, a, z, off, every, whole=.6, size=(.82, 1.), keep=(), lost=.15, bend=0.):
        """Pillars like bound reeds, thirty metres high, two and two, down the way; of some only the lower half stands, of some a stump."""
        rng = self.rng
        for s in np.arange(a, z, every):
            for side in (-1, 1):
                o = side * (off + bend * math.sin(s / 2300.) + rng.uniform(0, 60))
                x, y = (float(v) for v in rs.at(s, o)[:2])
                big = rng.uniform(*size)
                if rng.random() > lost and inside(x, y) > 120 and self.free(x, y, 300 * big) and all(abs(s - k) > 560 for k in keep):
                    kind = 'A' if rng.random() < whole else 'BBC'[rng.integers(3)]
                    self.put('CityPillar' + kind, s, o, rng.uniform(0, 360), big, 14, rng.normal(0, 1.1), rng.normal(0, 1.1))

    def colossi(self, spots, whole=.55):
        """Pillars as high as the trees, far apart; whoever stands at the foot of one does not see its end."""
        rng = self.rng
        for s, off in spots:
            for k in range(24):                                                            # if there is no room, somewhere near
                t, o = s + (k + 1) // 2 * 130 * (-1) ** k, off * (1 + .05 * (k // 5))
                x, y = (float(v) for v in rs.at(t, o)[:2])
                if inside(x, y) > -150 and self.free(x, y, 640.):
                    self.put('CityGiant' + ('A' if rng.random() < whole else 'B'), t, o, rng.uniform(0, 360), rng.uniform(.88, 1.06), 40, rng.normal(0, .8), rng.normal(0, .8))
                    break

    def tree(self, kind, s, off, size, sink):
        self.put('Wood' + kind, s, off, self.rng.uniform(0, 360), size, sink, self.rng.normal(0, 1.2), self.rng.normal(0, 1.2))
        if kind != 'C':
            self.one.append(('SM_Leaf' + kind, 'Leaf') + self.one[-1][2:])

    def wood(self, giants, trees, a=None, z=None, open_=900., bank=1500., deep=-110.):
        """The forest has taken the city: trunks as wide as a house, thick along both banks and thinner towards the water, small trees in groves between them. open_: so far on both
        sides of the way no giant stands, and what one walks towards stays in sight."""
        rng = self.rng
        done = 0
        x, y, s, off, d = self.somewhere(giants * 70, a, z)
        h = land(x, y)
        want = (.25 + np.exp(-np.maximum(d, 0) / bank)) * np.clip(.55 + 1.5 * noise(x / 2100., y / 2100., 61.), .05, 1.)
        for i in np.flatnonzero((d > 60) & (h > deep) & (np.abs(off) > open_) & (rng.random(len(x)) < want)):
            kind = 'AABBC'[rng.integers(5)]
            size = rng.uniform(.72, 1.18)
            if self.free(float(x[i]), float(y[i]), WIDE['Wood' + kind] * size * .8):
                self.tree(kind, float(s[i]), float(off[i]), size, 40)
                done += 1
                if done == giants:
                    break
        few = 0
        x, y, s, off, d = self.somewhere(trees * 60, a, z)
        h = land(x, y)
        want = np.clip(.10 + 2.6 * (noise(x / 760., y / 760., 67.) + .35 * noise(x / 260., y / 260., 68.)), 0, 1) * (.35 + np.exp(-np.maximum(d, 0) / 900.))
        for i in np.flatnonzero((d > 20) & (h > -70) & (np.abs(off) > 430) & (rng.random(len(x)) < want)):
            kind = 'DEF'[rng.integers(3)]
            size = rng.uniform(.65, 1.35)
            if self.free(float(x[i]), float(y[i]), 90 * size):
                self.tree(kind, float(s[i]), float(off[i]), size, 14)
                few += 1
                if few == trees:
                    break
        print('   %s: %d giants, %d trees' % (self.name, done, few))

    def weeds(self, count, shallow=1.):
        """The reeds, cut where people went, and the posts of the old crossing by turns left and right."""
        rng = self.rng
        x, y, s, off, d = self.somewhere(int(count * 6.5))
        h = land(x, y)
        field = noise(x / 1150., y / 1150., 5.) + .45 * noise(x / 380., y / 380., 15.)
        path = np.abs(off - meander(s))
        need = -.10 * shallow + .95 * np.exp(-(path / 430.) ** 2) - .35 * np.clip((np.abs(off) - 1500) / 1500, 0, 1)
        k = np.flatnonzero((d > 10) & (h < 45) & (h > -95) & (path > 230) & (field > need) & self.mask(x, y, 30.) & (rng.random(len(x)) < .04 + 2.6 * np.clip(field - need, 0, .5)))[:count]
        which = rng.integers(0, 3, len(k))
        size = rng.uniform(.70, 1.15, len(k)) * (.46 + .76 * np.clip((field[k] - need[k]) / .7, 0, 1) ** .6)   # they thin out and grow low towards the open water
        for n in range(3):
            j = which == n
            self.add('SM_Reed' + 'ABC'[n], 'Reed', zip(x[k][j], y[k][j], h[k][j] - 4, *np.zeros((2, j.sum())), rng.uniform(0, 360, j.sum()), size[j]))
        for s in np.arange(self.first + 1200, min(self.last, 103000) - 800, 1750):
            side = 1 if int(s / 1750) % 2 else -1
            off = float(meander(s)) + side * rng.uniform(330, 470)
            if self.free(*[float(v) for v in rs.at(s, off)[:2]], 60, False):
                self.put('Mooring', s, off, rng.uniform(0, 360), rng.uniform(.85, 1.2), 30)

    def fallen(self, s, off, turn, size=.8):
        self.put('Drum', s, off, turn, size, -80 * size, 90 + self.rng.normal(0, 7))

    def lying(self, x, y, turn):
        """Roll and pitch with which something flat, turned like this, lies on the ground there."""
        a, e = np.radians(turn), 90.
        f = (land(x + e * np.cos(a), y + e * np.sin(a)) - land(x - e * np.cos(a), y - e * np.sin(a))) / (2 * e)
        r = (land(x - e * np.sin(a), y + e * np.cos(a)) - land(x + e * np.sin(a), y - e * np.cos(a))) / (2 * e)
        return -np.degrees(np.arctan(r)), np.degrees(np.arctan(f))

    def gravel(self, count, a=None, z=None, near=520.):
        """Patches of loose stones: along both sides of where people walked, and at the feet of the walls."""
        rng = self.rng
        x, y, s, off, d = self.somewhere(count * 14, a, z)
        beside = np.exp(-((np.abs(off) - 190) / near) ** 2)
        want = np.maximum(beside, .9 * np.exp(-np.maximum(d, 0) / 190.)) * np.clip(.35 + 1.6 * noise(x / 420., y / 420., 91.), 0, 1)
        h = land(x, y)
        k = np.flatnonzero((d > 30) & (h > -45) & (rng.random(len(x)) < want))[:count]
        turn = rng.uniform(0, 360, len(k))
        roll, pitch = self.lying(x[k], y[k], turn)
        good = (np.abs(roll) < 24) & (np.abs(pitch) < 24) & (self.bulge(x[k], y[k]) < 5.) & self.mask(x[k], y[k], 40., 0.)
        which = rng.integers(0, 3, len(k))
        for n in range(3):
            j = (which == n) & good
            self.add('SM_Gravel' + 'ABC'[n], 'Gravel', zip(x[k][j], y[k][j], h[k][j] - 2.5, roll[j], pitch[j], turn[j], rng.uniform(.75, 1.4, j.sum())))

    def shore(self, every=95.):
        """Where the water ends there lie stones, some in it and some out of it: without them the edge of the water is a line drawn with a pen."""
        rng = self.rng
        x, y, s, off, d = self.somewhere(int((self.last - self.first) / every) * 160)
        h = land(x, y)
        k = np.flatnonzero((d > 20) & (np.abs(h + 1.5) < 6.5) & (rng.random(len(x)) < np.clip(.30 + 1.5 * noise(x / 300., y / 300., 57.), .04, 1.)))[:int((self.last - self.first) / every) * 9]
        turn = rng.uniform(0, 360, len(k))
        roll, pitch = self.lying(x[k], y[k], turn)
        good = (np.abs(roll) < 12) & (np.abs(pitch) < 12) & (self.bulge(x[k], y[k], 70.) < 4.)
        which = rng.integers(0, 3, len(k))
        for n in range(3):
            j = (which == n) & good
            self.add('SM_Gravel' + 'ABC'[n], 'Gravel', zip(x[k][j], y[k][j], h[k][j] - 2., roll[j], pitch[j], turn[j], rng.uniform(.45, 1.15, j.sum())))
        big = k[rng.random(len(k)) < .16]                                                      # and now and then one as large as a head
        for i in big:
            size = .05 + .13 * rng.random() ** 2
            self.add('rock_moss_set_02#%d' % rng.integers(100), 'Pebble', [(x[i], y[i], h[i] - 26 * size, rng.uniform(-20, 20), rng.uniform(-20, 20), rng.uniform(0, 360), size)])

    def bulge(self, x, y, r=110.):
        """How far the ground round there is from being flat, cm: a patch of stones is flat, and where the ground is not its edge would hang in the air."""
        ring = np.array([land(x + r * math.cos(g), y + r * math.sin(g)) for g in np.arange(8) * math.pi / 4])
        h = land(x, y)
        return np.max([np.abs((ring[i] + ring[i + 4]) / 2 - h) for i in range(4)], axis=0)

    def rubble(self, much=2.4, walls=0):
        """What fell off whatever was built here lies round it; walls: so many heaps more at the feet of the rock."""
        rng = self.rng
        spots = []
        for name, _, x, y, _, _, _, yaw, size in self.one:
            short = name.replace('SM_Prop', '').replace('SM_', '')
            if short.startswith(('House', 'Tower', 'Wall', 'Dyke', 'StreetArch', 'Column')) and not short.endswith('Wood'):
                r = WIDE[short] * size
                for _ in range(rng.poisson(much * (.4 if short.startswith('Column') else 1.))):
                    a, far = rng.uniform(0, 2 * np.pi), r * rng.uniform(.80, 1.12) + 40
                    spots.append((x + far * math.cos(a), y + far * math.sin(a)))
        if walls:
            x, y, _, _, d = self.somewhere(walls * 16)
            k = np.flatnonzero((d > 20) & (d < 170))[:walls]
            spots += list(zip(x[k], y[k]))
        for x, y in spots:
            near = np.hypot(rs.XY[:, 0] - x, rs.XY[:, 1] - y).min()
            if inside(x, y) < 20 or near < CLEAR + 130 or not self.mask(np.array([x]), np.array([y]), 60., 260.)[0]:
                continue
            turn = rng.uniform(0, 360)
            roll, pitch = (float(v) for v in self.lying(x, y, turn))
            if max(abs(roll), abs(pitch)) < 22:
                self.add('SM_Heap' + 'ABC'[rng.integers(3)], 'KeptStone', [(x, y, float(land(x, y)) - 4, roll, pitch, turn, rng.uniform(.7, 1.2))], True)

    def overgrown(self, much=1., hang=1.):
        """Where the walls of Halmere meet the ground lies what has come down from them, with grass in it; creepers hang from their ledges."""
        rng = self.rng
        heaps = 0
        for name, _, x, y, z, _, _, yaw, size in list(self.one):
            if not name.startswith(('SM_PropCityFront', 'SM_PropCitySpan', 'SM_PropCityBell')):
                continue
            c, d = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            there = lambda u, v: (x + (u * c - v * d) * size, y + (u * d + v * c) * size)  # noqa: B023,E731
            kind, foot, hung = name[len('SM_PropCity'):], [], []
            if kind.startswith('Front'):
                half, seed, tiers = dict(FrontA=(1820., 5, 5), FrontB=(1300., 12, 3), FrontC=(1300., 12, 2))[kind]
                foot = [(rng.gamma(2., 45.) + 130, v) for v in np.arange(-half, half, 105.) + rng.uniform(-50, 50, len(np.arange(-half, half, 105.)))]
                for v in rng.uniform(-half + 150, half - 150, rng.poisson(half / 330. * hang)):
                    t = rng.integers(0, tiers)
                    if front_top(v, seed, tiers) > (t + 1) * 760. + 20:
                        hung.append((150., v, (t + 1) * 760. - 8, 0.))
            elif kind.startswith('Span'):
                foot = [(side * 1000 + rng.uniform(-190, 190), e * (rng.gamma(2., 40.) + (330 if abs(rng.normal()) > .3 else 260))) for side in (-1, 1) for e in (-1, 1) for _ in range(3)]
                if kind == 'SpanA':
                    hung = [(u, e * 268., 2096. + RISE, 90. * e) for e in (-1, 1) for u in rng.uniform(-1100, 1100, rng.poisson(2.2 * hang))]
            else:
                r = 900. if kind == 'BellA' else 660.
                foot = [((r + 80 + rng.gamma(2., 50.)) * math.cos(g), (r + 80 + rng.gamma(2., 50.)) * math.sin(g)) for g in rng.uniform(.35, 2 * np.pi - .35, int(r / 28))]
            for u, v in foot:
                if rng.random() > .72 * much:
                    continue
                px, py = (float(k) for k in there(u, v))
                near = np.hypot(rs.XY[:, 0] - px, rs.XY[:, 1] - py).min()
                lane = np.hypot(self.lanes[:, 0] - px, self.lanes[:, 1] - py).min()
                h = float(land(px, py))
                if near < CLEAR + 130 or lane < 260 or h < -120 or any(math.hypot(px - a, py - b) < r_ + 90 for a, b, r_ in self.kept):
                    continue
                turn = rng.uniform(0, 360)
                roll, pitch = (float(k) for k in self.lying(px, py, turn))
                if max(abs(roll), abs(pitch)) < 24:
                    if rng.random() < .55:
                        self.add('SM_Heap' + 'ABC'[rng.integers(3)], 'KeptStone', [(px, py, h - 9, roll, pitch, turn, rng.uniform(.7, 1.35))], True)
                        heaps += 1
                    elif float(self.bulge(np.array([px]), np.array([py]))[0]) < 5.:
                        self.add('SM_Gravel' + 'ABC'[rng.integers(3)], 'Gravel', [(px, py, h - 1.5, roll, pitch, turn, rng.uniform(.9, 1.7))])
                    if h > 6:
                        m = rng.integers(2, 6)
                        q = np.array((px, py)) + rng.normal(0, 70, (m, 2))
                        self.add('SM_Meadow' + 'BAC'[rng.integers(3)], 'Meadow', [(a, b, float(land(a, b)) - 1.5, 0, 0, rng.uniform(0, 360), rng.uniform(.7, 1.25)) for a, b in q])
            for u, v, up, more in hung:
                px, py = (float(k) for k in there(u, v))
                self.add('SM_Creeper' + 'ABC'[rng.integers(3)], 'Creeper', [(px, py, z + up * size, 0, 0, yaw + more, size * rng.uniform(.8, 1.15))])
        print('   %s: %d heaps at the feet of its walls' % (self.name, heaps))

    def house(self, s, off, turn, size=1.):
        self.put('HouseA', s, off, turn, size, 14.)
        a = self.one[-1]
        self.one.append(('SM_PropHouseAWood', 'OldWood') + a[2:])

    # ------------------------------------------------ many things
    def add(self, name, kind, rows_, solid=False):
        """rows_: x, y, z, roll, pitch, yaw, size; z is where its lowest point goes when it is a scan."""
        self.many.setdefault((name, kind, solid), []).extend([[round(float(v), 3) for v in r] for r in rows_])

    def somewhere(self, count, a=None, z=None, wide=None):
        """Places in this part: x, y, s, off, how far inside the open land."""
        a, z = self.first if a is None else a, self.last if z is None else z
        s = self.rng.uniform(a, z, count)
        half = rs.row(s, 2) if wide is None else np.full(count, float(wide))
        off = self.rng.uniform(-1, 1, count) * (half + 220)
        x, y = rs.at(s, off)[:2]
        return x, y, s, off, inside(x, y)

    def mask(self, x, y, r=0., lane=170.):
        """Which of many places are free of things and of whoever stands there."""
        ok = np.ones(len(x), bool)
        for a, b, c in self.kept:
            ok &= np.hypot(x - a, y - b) > c + r
        for a, b, c in self.full:
            ok &= np.hypot(x - a, y - b) > c * .55 + r
        for k in range(0, len(x), 4000):
            c = slice(k, k + 4000)
            d = self.lanes[::4]
            ok[c] &= np.hypot(x[c, None] - d[:, 0], y[c, None] - d[:, 1]).min(1) > lane
        return ok

    def rocks(self, count, big=1.7, a=None, z=None):
        """At the feet of the walls: many small ones, few large ones, and the large ones half in the ground."""
        rng = self.rng
        x, y, s, off, d = self.somewhere(count * 9, a, z)
        near = rng.exponential(1., len(x)) * 150. > np.abs(d - 30.)
        k = near & (d > -170) & (np.abs(off) > CLEAR + 90) & self.mask(x, y, 130.)
        k = np.flatnonzero(k)[:count]
        names = ['rock_moss_set_01', 'rock_moss_set_01', 'rock_moss_set_02', 'boulder_01']
        for i in k:
            size = .22 + big * rng.random() ** 2.8
            if np.abs(off[i]) < CLEAR + 90 + 90 * size:
                continue
            name = names[rng.integers(len(names))]
            self.add('%s#%d' % (name, rng.integers(100)), name, [(x[i], y[i], land(x[i], y[i]) - 45 * size - 8, rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360), size)], size > .45)

    def pebbles(self, count, a=None, z=None, bare=.06):
        rng = self.rng
        x, y, s, off, d = self.somewhere(count * 3, a, z)
        thick = bare + 1.1 * np.clip((noise(x / 240., y / 240., 21.) + .05) / .5, 0, 1) + .8 * np.exp(-np.maximum(d, 0) / 160.)
        k = np.flatnonzero((d > -60) & (rng.random(len(x)) < thick))[:count]
        size = .03 + .17 * rng.random(len(k)) ** 4
        z_ = land(x[k], y[k]) - 22 * size - 1
        which = rng.integers(0, 100, len(k))
        for n in range(8):
            j = which % 8 == n
            self.add('rock_moss_set_02#%d' % n, 'Pebble', zip(x[k][j], y[k][j], z_[j], rng.uniform(-30, 30, j.sum()), rng.uniform(-30, 30, j.sum()), rng.uniform(0, 360, j.sum()), size[j]))

    def grass(self, count, need=.30, size=1., edge=0., a=None, z=None):
        """Tufts in patches; edge: how much more of it at the foot of the walls."""
        rng = self.rng
        x, y, s, off, d = self.somewhere(count * 4, a, z)
        h = land(x, y)
        patch = noise(x / 170., y / 170., 33.) + .55 * noise(x / 60., y / 60., 34.) + edge * np.exp(-np.maximum(d, 0) / 220.) - .30 * np.exp(-(off / 170.) ** 2)
        k = np.flatnonzero((d > -30) & (h > 6) & (patch > need))[:count]
        big = rng.uniform(1.3, 2.9, len(k)) * (.7 + .8 * np.clip((patch[k] - .3) / .5, 0, 1)) * size
        which = rng.integers(0, 6, len(k))
        for n in range(6):
            j = which == n
            self.add('grass_bermuda_01#%d' % n, 'Grass', zip(x[k][j], y[k][j], h[k][j] - 1.5, rng.uniform(-14, 14, j.sum()), rng.uniform(-14, 14, j.sum()), rng.uniform(0, 360, j.sum()), big[j]))

    def meadow(self, count, need=.10, size=1., edge=.2, a=None, z=None, trodden=190., high=(.45, .35, .20)):
        """Grass up to the knee, waving, in broad patches with bare ground between them; where people walked it is trodden down. high: the shares of SM_MeadowB, A, C."""
        rng = self.rng
        x, y, s, off, d = self.somewhere(count * 5, a, z)
        h = land(x, y)
        wave = 90 * np.sin(s / 1300.) + 60 * np.sin(s / 510. + 2.)
        patch = noise(x / 520., y / 520., 73.) + .55 * noise(x / 170., y / 170., 74.) + .25 * noise(x / 55., y / 55., 75.) + edge * np.exp(-np.maximum(d, 0) / 300.) - 1.0 * np.exp(-((off - wave) / trodden) ** 2)
        k = np.flatnonzero((d > -40) & (h > 4) & (patch > need) & self.mask(x, y, -30., 60.) & (rng.random(len(x)) < .35 + 1.6 * np.clip(patch - need, 0, .5)))[:count]
        thick = np.clip((patch[k] - need) / .5, 0, 1)
        which = np.searchsorted(np.cumsum(high), np.clip(rng.random(len(k)) * .75 + .25 * thick, 0, .999))
        for n in range(3):
            j = which == n
            self.add('SM_Meadow' + 'BAC'[n], 'Meadow', zip(x[k][j], y[k][j], h[k][j] - 1.5, rng.normal(0, 5, j.sum()), rng.normal(0, 5, j.sum()), rng.normal(20, 50, j.sum()), rng.uniform(.75, 1.25, j.sum()) * (.7 + .5 * thick[j]) * size))

    def lantern(self, s, off, lit=True):
        """A post whose arm reaches over the way, with a cold light in its cage."""
        x, y, _ = self.put('Lantern', s, off, (180 if off > 0 else 0) + self.rng.normal(0, 9), self.rng.uniform(.95, 1.1), 0., self.rng.normal(0, 2), self.rng.normal(0, 2))  # its arm is its +y
        z, _, _, turn, size = self.one[-1][4:]
        if lit:
            a = math.radians(turn)
            gx, gy, gz = x - math.sin(a) * 74 * size, y + math.cos(a) * 74 * size, z + 262 * size
            self.one.append(('SM_Glow', 'Shroom', round(gx, 1), round(gy, 1), round(gz, 1), 0., 0., 0., 1.))
            self.glow.append((round(gx, 1), round(gy, 1), round(gz - 24, 1), (.30, .70, 1.), 8., 1150.))

    def banner(self, s, off, turn=0., size=1.):
        self.put('BannerPole', s, off, turn, size, 0., self.rng.normal(0, 2.5), self.rng.normal(0, 2.5))
        self.one.append(('SM_Cloth' + 'AB'[self.rng.integers(2)], 'Banner') + self.one[-1][2:])

    def ferns(self, count, a=None, z=None, far=260.):
        rng = self.rng
        x, y, s, off, d = self.somewhere(count * 12, a, z)
        h = land(x, y)
        k = np.flatnonzero((d > -20) & (h > 8) & (rng.exponential(1., len(x)) * far * .5 > d) & (np.abs(off) > CLEAR) & (noise(x / 300., y / 300., 51.) > -.05))[:count]
        for i in k:
            self.add('fern_02#%d' % rng.integers(100), 'Fern', [(x[i], y[i], h[i] - 3, rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(0, 360), rng.uniform(.6, 1.5))])

    def slabs(self, a, z, wide, much=.6, turn=0., edge=120., sunk=(.5, 4.)):
        """What is left of a road: rows of slabs, sunk and tilted, more of them gone towards its sides."""
        rng = self.rng
        s, last = a, -1
        while s < z:
            # Laid in rows, stone against stone, each row of one kind; they lie as the ground lies, so that no edge stands out of it
            n = rng.choice([k for k in (0, 1, 2) if k != last])
            last = n
            long, broad = ((190, 120), (140, 150), (110, 95))[n]
            off = -wide - rng.uniform(0, broad)
            while off < wide:
                t, o = s + long / 2, off + broad / 2
                x, y, _, yaw = (float(v) for v in rs.at(t, o))
                lone = float(noise(np.array(x / 420.), np.array(y / 420.), np.array(8.))) + .5 * float(noise(np.array(x / 150.), np.array(y / 150.), np.array(3.)))
                if rng.random() < .25 + 1.5 * (much * (1.12 - .70 * (abs(off) / wide) ** 2) - .5) + 1.1 * lone:
                    if inside(x, y) > 40 and not any(math.hypot(x - p, y - q) < .5 * r for p, q, r in self.full):
                        roll, pitch = (float(v) for v in self.lying(x, y, yaw + turn))
                        loose = 2.2 if rng.random() < .07 else .45
                        self.add('SM_Slab' + 'ABC'[n], 'KeptStone', [(x, y, float(land(x, y)) - rng.uniform(*sunk), roll + rng.normal(0, loose), pitch + rng.normal(0, loose), yaw + turn + rng.normal(0, .5), rng.uniform(.985, 1.005))], True)
                off += broad + 1.5
            s += long + 1.5

    def shrooms(self, s, off, count=3, spread=70., light=True, size=1., strong=1., reach=700., color=(.24, .66, 1.), at=None):
        """A few clumps of them, and their light. at: x and y, instead of a place by the way."""
        rng = self.rng
        x0, y0 = at or (float(v) for v in rs.at(s, off)[:2])
        top = -1e9
        for _ in range(count):
            x, y = x0 + rng.normal(0, spread), y0 + rng.normal(0, spread)
            h = float(land(x, y))
            if h < -5000 or inside(x, y) < -60:
                continue
            top = max(top, h)
            seed, _, _, _, big = rng.integers(2), rng.normal(0, 5), rng.normal(0, 5), rng.uniform(0, 360), size * rng.uniform(.7, 1.5)
            self.clump(x, y, big, np.random.default_rng([int(abs(x)), int(abs(y)), int(seed)]))
        if light and top > -1e8:
            self.glow.append((round(x0, 1), round(y0, 1), round(top + 75 * size, 1), color, 5.5 * strong, reach))

    def clump(self, x0, y0, big, rng):
        """Some of them close together, each on the ground under its own foot. rng: one of its own, so that nothing else of the part moves when this changes."""
        stand = []
        for k in range(17):
            which = 'A' if k == 0 else 'BCDEF'[rng.integers(5)]
            wide, high = SHROOMS[which]
            own = big * rng.uniform(.75, 1.25)
            x, y = x0 + rng.normal(0, 34 * big), y0 + rng.normal(0, 34 * big)
            if any(math.hypot(x - a, y - b) < .45 * (wide * own + r) for a, b, r in stand):
                continue
            h = float(land(x, y))
            e = 25.
            sx, sy = (float(land(x + e, y) - land(x - e, y)) / (2 * e), float(land(x, y + e) - land(x, y - e)) / (2 * e))
            steep = math.hypot(sx, sy)
            # Not where the ground is a wall, nor where the slope would come up through its cap
            if h < -5000 or inside(x, y) < -60 or steep > 1.3 or high * own < wide * own * steep * .85 + 3:
                continue
            stand.append((x, y, wide * own))
            self.add('SM_Shroom' + which, 'Shroom', [(x, y, h - 1.5 - 5. * steep, rng.normal(0, 5), rng.normal(0, 5), rng.uniform(0, 360), own)])

    def burrows(self):
        """The ways back run through the dark rock: lights from bend to bend, now at one wall, now at the other, and what fell from above. Each part has the stretch that lies in it."""
        rng = self.rng
        for n, name in enumerate(rs.BACK, len(rs.SIDES) + 1):
            line = rs.DISCS[rs.DISCS[:, 6] == n]
            way = line[-1, :2] - line[0, :2]
            way /= np.linalg.norm(way)
            across = np.array((-way[1], way[0]))
            here = lambda q: self.first <= float(rs.field(np.array([q[0]]), np.array([q[1]]))[3][0]) < self.last  # noqa: E731
            for k, i in enumerate(range(14, len(line) - 12, 25)):                             # every twelve metres
                q = line[i, :2] + across * (1 if k % 2 else -1) * (line[i, 3] - rng.uniform(40, 75))
                if here(q) and min(math.hypot(q[0] - a, q[1] - b) for a, b, _ in self.kept[-2:]) > 100:
                    self.shrooms(0, 0, 3 + k % 2, 42, strong=.75, reach=900, at=(float(q[0]), float(q[1])), color=(.24, .66, 1.) if k % 4 else (.46, .42, 1.))
            for i in range(6, len(line) - 6, 3):
                q = line[i, :2] + across * rng.choice((-1, 1)) * (line[i, 3] - rng.uniform(-10, 60)) + way * rng.uniform(-60, 60)
                if here(q):
                    size = .10 + .42 * rng.random() ** 2.5
                    self.add('rock_moss_set_01#%d' % rng.integers(100), 'rock_moss_set_01', [(q[0], q[1], land(q[0], q[1]) - 40 * size - 5, rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360), size)], size > .45)

    def along_wall(self, every, side=None, a=None, z=None, deep=60.):
        """Places at the foot of the walls: (s, off) every so many cm, by turns on both sides."""
        s, n = (self.first if a is None else a) + every * .5, 0
        z = self.last if z is None else z
        while s < z:
            sign = side or (1 if n % 2 else -1)
            for off in np.arange(100., 5200., 40.):
                x, y = rs.at(s, sign * off)[:2]
                if inside(x, y) < deep:
                    yield s, sign * off
                    break
            s += every * self.rng.uniform(.7, 1.3)
            n += 1

    def motes(self, count, high=700., a=None, z=None):
        x, y, s, off, d = self.somewhere(int(count * 1.5), a, z)
        k = np.flatnonzero(d > 0)[:count]
        size = self.rng.uniform(.008, .022, len(k))
        self.add('Mote', 'Mote', zip(x[k], y[k], np.maximum(land(x[k], y[k]), 0) + 30 + high * self.rng.random(len(k)) ** 2, *np.zeros((3, len(k))), size))


# ---------------------------------------------------------------- the seven parts
def hollow(p):
    """High in the rock, long left: a hall where somebody has waited once, a passage with the last of their lights, and the round room of the lift."""
    rng = p.rng
    # The hall one wakes in
    for s, side in ((950, -1), (1000, 1)):
        p.put('CityFrontC', s, side * 700, -90 * side + rng.normal(0, 2), .50, 25, wide=0)
    for s, off, kind, size in ((350, 520, 'CityReedB', .50), (430, -540, 'CityReedA', .52), (1500, 500, 'CityReedA', .52), (1560, -500, 'CityReedB', .50)):
        p.put(kind, s, off, rng.uniform(0, 360), size, 10, rng.normal(0, 2), rng.normal(0, 2), wide=110)
    p.put('SteleA', 480, 340, 4, .9, -14, 0, 86, wide=130)                                 # somebody made a bed of it
    p.put('Jars', 760, 420, 40)
    p.put('Jars', 1250, -470, 200)
    p.put('Skiff', 1200, 440, 160, .62, 12, 11, 0, wide=190)
    p.put('SteleD', 1850, -430, 196, .8, 20, 6, -8)
    p.glow.append((*(round(float(v), 1) for v in rs.at(800, 60)[:2]), rs.TOP + 230 + 820., (.46, .66, 1.), 120., 2100.))  # what comes in where the roof has a hole
    # The passage
    p.put('SteleC', 3300, -270, 30, .9, 30, 9, -12)
    p.put('RootFall', 4300, -420, 90, .60, 20, wide=0)
    p.put('Wall', 5300, 400, 8, .6, 14, wide=230)
    p.put('RootFall', 6900, 400, -90, .62, 20, wide=0)
    p.put('SteleB', 8300, -330, 200, .8, 30, 5, 13)
    for s, off in ((2350, -300), (3900, 290), (5700, -330), (7500, 270), (8850, -420)):
        p.lantern(s, off, True)
    for s, off, n in ((1950, 330, 4), (3300, 280, 3), (4600, 330, 4), (6300, 340, 4), (7900, -290, 3)):
        p.shrooms(s, off, n, 50, strong=1.2, reach=900)
    # The room of the lift
    x, y, _, _ = p.put('CityWell', rs.LIFT - 1, 0, 0, 1., 0, wide=0, above=0) + (0,)
    p.full.append((x, y, 1000.))
    for g in (36, 72, 108, 144, 216, 252, 288, 324):
        s, off = rs.LIFT + 790 * math.cos(math.radians(g)), 790 * math.sin(math.radians(g))
        q = np.array((x, y)) + (s - rs.LIFT) * rs.shaft()[1] + off * np.array((-rs.shaft()[1][1], rs.shaft()[1][0]))
        kind, size = ('CityReedB', .66) if g in (72, 288) else ('CityReedA', .66)
        p.one.append(('SM_Prop' + kind, 'KeptStone', round(float(q[0]), 1), round(float(q[1]), 1), round(float(land(*q)) - 8, 1), 0., 0., rng.uniform(0, 360), size))
    for high in (-620, -1500):                                                              # the shaft is not quite black
        p.glow.append((round(x, 1), round(y, 1), rs.TOP + high,(.30, .62, 1.), 26., 1100.))
    for g, high in ((-52, 330.), (0, 520.), (52, 330.)):                                    # behind the lift, or one would look into nothing: cold light along the wall
        u, v = 1080 * math.cos(math.radians(g)), 1080 * math.sin(math.radians(g))
        q = np.array((x, y)) + u * rs.shaft()[1] + v * np.array((-rs.shaft()[1][1], rs.shaft()[1][0]))
        p.glow.append((round(float(q[0]), 1), round(float(q[1]), 1), rs.TOP + high,(.30, .62, 1.), 62., 1500.))
    p.put('Jars', 9500, -600, 40)
    p.put('SteleB', 9250, 560, 170, .9, 40, 0, -8)
    for s, off in ((9700, -480), (10150, 500)):
        p.fire(s, off, 1500.)
    p.slabs(200, 1900, 330, .8, sunk=(-2., 3.))                                            # any deeper, and the ground eats holes into them
    p.slabs(2100, 8800, 170, .40, sunk=(-2., 3.))
    p.slabs(9000, 10250, 480, .9, sunk=(-2., 3.))
    p.rubble(2., 26)
    p.gravel(170)
    p.rocks(150, .9)
    p.pebbles(4600, bare=.25)
    p.ferns(150)
    p.motes(220, 420)


def meander(s):
    """The way that has been cut through the reeds winds a little."""
    return 260 * np.sin(s / 1900.) + 150 * np.sin(s / 760. + 1.)


def reeds(p):
    """Wide, knee deep, whispering. One sees over the reeds only where somebody has cut them; old posts and slabs of a drowned road show where people used to walk."""
    rng = p.rng
    # The first of Halmere (realm_city.py), and marks from afar, one after the other in the line of sight: the high road, a ring, the high road once more
    # Nothing stands across the river for the first hundred and fifty metres: who comes down out of the rock must see all of it at once
    p.one.append(('SM_PropCityBerth', 'KeptStone', *(round(float(v), 1) for v in (*rs.shaft()[0], float(rs.at(rs.LIFT, 0)[2]) + 15)), 0., 0., 0., 1.))  # what the lift comes to rest in: Lift.Foot in SiofraKeeper.cpp
    p.put('CityRing', 26400, 0, 4, 1.05, 0, 0, 0, wide=0, above=20)
    p.highroad(36000, 'BAA', 7)
    for s, off, kind, size in ((14800, -2500, 'CityBellB', 1.), (22300, 2500, 'CityBellA', 1.05), (24300, -3050, 'CityBellB', 1.1), (30900, -2550, 'CityBellA', .95), (33600, 2900, 'CityBellB', 1.15), (39300, 2100, 'CityBellB', .85)):
        p.bell(s, off, kind, size)
    p.fronts(12600, 41600)
    p.colossi(((14600, 1750), (16900, -1700), (20100, 1900), (24900, 2100), (29700, -1850), (32600, 1650), (38300, -1800)))
    p.avenue(17800, 25600, 900, 1700, .5, (.82, 1.), lost=.25, bend=120)                   # pillars two and two, in stretches; between them the trees have taken over
    p.avenue(33000, 41200, 860, 1500, .5, (.82, 1.), keep=(36000,), lost=.25, bend=120)
    p.wood(8, 26, 13000, 18500, 1500.)
    p.wood(30, 110, 18500, 41800)
    for s, off, turn, roll in ((21200, 1150, 215, 12), (30900, -1250, 70, -14), (37900, -1500, 200, 8)):
        p.put('Skiff', s, off, turn, 1.1, 22, roll, 3)
    for s in np.arange(13200, 41000, 1750):                                                # the posts of the old crossing, by turns left and right
        side = 1 if int(s / 1750) % 2 else -1
        off = float(meander(s)) + side * rng.uniform(330, 470)
        if p.free(*[float(v) for v in rs.at(s, off)[:2]], 60, False):
            p.put('Mooring', s, off, rng.uniform(0, 360), rng.uniform(.85, 1.2), 30)
    for s, off, kind in ((15300, -900, 'SteleB'), (20600, 1700, 'SteleA'), (23200, 1900, 'SteleD'), (28900, 900, 'SteleB'), (31900, -1500, 'SteleA'), (34700, 1100, 'SteleC'), (36500, -1300, 'SteleB'), (40300, -1100, 'SteleD')):
        p.put(kind, s, off, rng.uniform(120, 240), rng.uniform(.95, 1.25), 55, rng.normal(0, 9), rng.normal(0, 7))
    p.put('RootLowA', 25800, -1250, 70, 1.2, 30)
    p.put('RootLowB', 26300, 1300, -60, 1.1, 30)
    # The island
    p.put('HouseB', 28350, -7700, 40, .8, 40)
    p.put('SteleD', 27700, -7450, 130, 1.2, 20)
    p.put('Skiff', 26700, -4300, 30, 1., 10, 14)
    p.put('Jars', 28500, -7000, 10)
    for s, off in ((14300, 400), (21500, 430), (28200, -420), (34000, 430), (40900, 440), (28150, -6500)):
        p.fire(s, off)
    p.rubble(2.2)
    p.gravel(190)
    p.shore()
    p.slabs(15900, 18600, 330, .75)
    p.slabs(25000, 27400, 300, .55)
    p.slabs(40000, 42000, 420, .7)
    # The reeds themselves
    x, y, s, off, d = p.somewhere(110000)
    h = land(x, y)
    field = noise(x / 1150., y / 1150., 5.) + .45 * noise(x / 380., y / 380., 15.)
    path = np.abs(off - meander(s))
    need = -.10 + .95 * np.exp(-(path / 430.) ** 2) - .35 * np.clip((np.abs(off) - 1500) / 1500, 0, 1)
    k = np.flatnonzero((d > 10) & (h < 45) & (h > -95) & (path > 230) & (field > need) & p.mask(x, y, 30.) & (rng.random(len(x)) < .04 + 2.6 * np.clip(field - need, 0, .5)))[:17000]
    which = rng.integers(0, 3, len(k))
    size = rng.uniform(.70, 1.15, len(k)) * (.46 + .76 * np.clip((field[k] - need[k]) / .7, 0, 1) ** .6)
    for n in range(3):
        j = which == n
        p.add('SM_Reed' + 'ABC'[n], 'Reed', zip(x[k][j], y[k][j], h[k][j] - 4, *np.zeros((2, j.sum())), rng.uniform(0, 360, j.sum()), size[j]))
    for s_, off_ in ((25900, -900), (26150, 950), (22300, -1250), (28100, -6700)):
        p.shrooms(s_, off_, 4, 60, size=1.2, strong=1.2, reach=1000)
    p.rocks(260, 2.2)
    p.pebbles(4200)
    p.ferns(60)
    p.motes(320, 600)


def wrecks(p):
    """The river at its widest. Bell houses have sunk into its bed and lean every way, far apart, each alone in its own mirror; few columns, much sky."""
    rng = p.rng
    for s, off, kind, size, sink, roll, pitch in ((45600, 2050, 'CityBellB', 1.1, 260, 5, -3), (48900, -2300, 'CityBellA', 1.05, 520, -8, 4), (55600, -2700, 'CityBellB', 1.3, 420, 6, 7),
                                                  (61200, 2450, 'CityBellA', 1.1, 640, 9, -5), (64800, -2150, 'CityBellB', 1.1, 300, -6, -4), (68900, 2100, 'CityBellB', .95, 200, 3, 5)):
        x, y, z = p.put(kind, s, off, -90 * np.sign(off) + rng.normal(0, 25), size, sink, roll, pitch)
        p.glow.append((round(x, 1), round(y, 1), round(z - sink + 900 * size, 1), (1., .55, .20), 60., 2500. * size))
    p.put('CityRing', 51900, 0, -5, 1.15, 120, 0, 0, wide=0, above=20)                      # two rings in one line of sight, the second fallen aside
    p.put('CityRing', 66700, 0, 8, .95, 0, 0, 0, wide=0, above=20)
    p.put('CityRing', 58200, -2900, 60, .8, 420, 16, 0, wide=900)
    p.highroad(59300, 'BAB', -6)
    p.fronts(43000, 69600, (5., 8.))
    p.avenue(43200, 50600, 900, 1500, .5, bend=120, lost=.25)
    p.avenue(63600, 69900, 850, 1250, .55, bend=90, lost=.2, keep=(66700,))
    p.colossi(((44700, 1800), (47300, -2000), (52600, 2200), (54600, -1900), (60800, -2100), (62300, 1700), (67200, -1900)), .4)
    p.wood(24, 90)
    for s, off, turn, roll in ((44300, -900, 60, 12), (47800, 1100, 130, -14), (53300, -1500, 100, 10), (56900, 1000, 20, 12), (62600, -1200, 75, -15), (67800, -1100, 160, 9)):
        p.put('Skiff', s, off, turn, 1.1, 20, roll, 2)
    for s, off, kind in ((46900, -1000, 'SteleB'), (54300, 1500, 'SteleD'), (57700, 1200, 'SteleA'), (63100, 1300, 'SteleB')):
        p.put(kind, s, off, rng.uniform(120, 240), rng.uniform(.95, 1.25), 55, rng.normal(0, 9), rng.normal(0, 7))
    p.put('CityBellB', 57300, 4350, -100, .8, 160, 6, -4, wide=700)                         # at the end of the side way, dry inside its own island
    p.shrooms(55500, 3150, 4, 60, strong=1.2)
    p.shrooms(57000, 3300, 4, 60, strong=1.2)
    for s, off in ((44100, -430), (49700, 440), (55300, -430), (60500, 440), (63300, -450), (68200, 430)):
        p.fire(s, off)
    p.rubble(2.2)
    p.gravel(170)
    p.shore()
    p.slabs(50600, 53200, 330, .6)
    p.weeds(15000, .2)
    for s, off in p.along_wall(3300):
        p.shrooms(s, off, 3, 60, strong=.9, reach=800)
    p.rocks(260, 2.1)
    p.pebbles(4200)
    p.ferns(60)
    p.motes(380, 700)


def steles(p):
    """The way in by water. Three high roads one behind the other, columns in close file on both sides, halls on the banks; at the end the broad steps of the city's quay."""
    rng = p.rng
    p.highroad(74800, 'BAA', 0)                                                            # always an odd number: with an even one a pier stands on the way
    p.highroad(84200, 'AAB', 5)
    p.highroad(97200, 'BAA', -5)
    # Where the keeper waits: a round place between columns, in ankle-deep water
    for k in range(14):
        g = 2 * np.pi * (k + .5) / 14
        s, off = 92600 + 1480 * np.cos(g), 1480 * np.sin(g)
        if abs(off) > 420:
            p.put('CityReedA' if k % 4 else 'CityReedB', s, off, rng.uniform(0, 360), .95, 10, rng.normal(0, 1.5), rng.normal(0, 1.5))
    p.kept.append((*[float(v) for v in rs.at(92600, 0)[:2]], 1250.))
    for s, off, kind, size in ((72600, 1900, 'CityBellB', 1.), (79300, 2500, 'CityBellA', 1.), (88300, 2500, 'CityBellB', 1.2), (95100, -2150, 'CityBellB', 1.), (99900, 1900, 'CityBellA', .95), (101600, -1950, 'CityBellB', 1.1)):
        p.bell(s, off, kind, size)
    p.colossi(((71300, 1700), (77000, -1750), (81700, 1900), (86400, -1800), (89600, 1900), (96000, 1850), (99000, -1900), (102300, 1700)), .6)
    p.avenue(71000, 103000, 840, 1300, .62, bend=60, lost=.18, keep=(74800, 84200, 97200, 91200, 94000, 92600))
    p.wood(30, 110)
    p.fronts(71500, 102500, (2.6, 4.2))
    for s, off, turn, roll in ((73900, -1200, 40, 10), (81200, 1250, 120, -12), (90300, 1500, 60, 8), (100700, -1150, 20, -9)):
        p.put('Skiff', s, off, turn, 1.1, 20, roll, 2)
    p.put('CityQuay', 104250, 0, 180, 1.15, 0, wide=0, above=16)                             # one comes out of the water on them
    for s, off in ((72100, -420), (78700, 420), (87300, -430), (91100, -900), (94100, 900), (100500, 420), (104300, -760)):
        p.fire(s, off, 2400.)
    p.rubble(2.)
    p.gravel(170)
    p.shore()
    p.slabs(102600, 104900, 420, .75)
    p.weeds(13000, -.4)
    for s, off in p.along_wall(2900):
        p.shrooms(s, off, 3, 60, strong=.8, reach=750)
    p.rocks(260, 1.7)
    p.pebbles(4200)
    p.ferns(90)
    p.motes(420, 700)


def village(p):
    """Halmere itself, uphill: one great street between the fronts of halls, high roads across it from quarter to quarter, bell houses on its squares with light in them."""
    rng = p.rng
    crossed = (107600, 117000, 127300, 134000, 144700)
    for s, bays in zip(crossed, ('A', 'AB', 'BA', 'AA', 'A')):
        p.highroad(s, bays if len(bays) == 1 else bays + 'A', rng.normal(0, 3))
    for s, off, kind, size in ((112300, 1750, 'CityBellA', .9), (121600, 2050, 'CityBellA', 1.05), (125600, -1950, 'CityBellA', 1.15), (131000, 1900, 'CityBellB', 1.1), (137300, -1800, 'CityBellA', .95), (141700, 1750, 'CityBellB', 1.05), (147300, -1150, 'CityBellB', .7)):
        p.bell(s, off, kind, size)
    p.boulevard(108200, 148000, 1080)
    p.fronts(111000, 146000, (2.4, 3.6))                                                   # behind them, before the rock, stand more
    p.colossi(((110300, -1700), (119000, 1900), (123700, -1900), (129200, -1800), (135600, 1900), (140000, -1700), (146200, 1600)), .6)
    p.avenue(108600, 148000, 660, 1750, .6, (.62, .78), keep=crossed, lost=.25)
    p.wood(16, 170, open_=1150., bank=2500.)                                              # trees stand in the street and in the halls whose roofs have gone
    # The court over the street
    p.put('CityFrontC', 120700, -5550, 90, .7, 60, wide=0)
    p.put('SteleE', 119600, -5200, 90, .75, 60, 3, 4)
    for s, off in ((107050, 430), (112700, -440), (116500, -440), (121600, 440), (126800, 440), (131400, -440), (138300, 450), (144200, 440), (148300, 430), (120800, -4300)):
        p.fire(s, off, 2300.)
    p.rubble(2.0, 40)
    p.gravel(380)
    p.slabs(105200, 149000, 620, 1.05, sunk=(-3., 5.))                                                      # paved from one row of columns to the other
    for s, off in p.along_wall(2600):
        p.shrooms(s, off, 3, 60, strong=.8, reach=750)
    # Along the street, by turns: posts with cold lights, and what is left of the banners of each quarter
    for n, s in enumerate(np.arange(107900., 148200., 1050.)):
        side = 1 if n % 2 else -1
        for off in (520, 600, 690):
            t = float(s + rng.normal(0, 90))
            if p.free(*[float(v) for v in rs.at(t, side * off)[:2]], 45, False):
                p.lantern(t, side * off, n % 5 != 3) if n % 3 else p.banner(t, side * off, rng.normal(0, 14))
                break
    for s, off in ((120100, -4100), (121200, -4250)):
        p.lantern(s, off)
    p.rocks(340, 1.5)
    p.pebbles(8000, bare=.12)
    p.meadow(12000, .10, 1., .55, trodden=430.)
    p.grass(16000, .40, .95, .45)
    p.ferns(200, far=500.)
    p.motes(420)


def roots(p):
    """The Tidal Nave: cut through the rock, column beside column up to its vault, and the only light grows at their feet."""
    rng = p.rng
    for s in np.arange(150700., 174600., 620.):
        for side in (-1, 1):
            half = float(rs.row(np.array(s), 2))
            off = side * (half - 215)
            x, y = (float(v) for v in rs.at(s, off)[:2])
            if rng.random() > .10 and not p.blocks(x, y, 0., 60, 60):
                p.put('CityReedA' if rng.random() < .82 else 'CityReedB', s, off, rng.uniform(0, 360), rng.uniform(.70, .76), 20, rng.normal(0, .6), rng.normal(0, .6), wide=150)
    for s in (156700, 166300, 172900):                                                      # where a tide mark stands across the way, one goes through the ring
        p.put('CityRing', s, 0, rng.normal(0, 4), .50, 0, 0, 0, wide=0, above=-20)
    for k, (s, off) in enumerate(p.along_wall(620, deep=130.)):
        p.shrooms(s, off, 4 + k % 3, 60, size=1.25, strong=1.7 if k % 4 else 2.6, reach=1050, color=(.24, .66, 1.) if k % 5 else (.46, .42, 1.))
    for s, off in ((162500, -2500), (163000, -3300), (162300, -3250)):                       # the chamber
        p.shrooms(s, off, 6, 90, size=1.4, strong=.9, reach=1100, color=(.46, .42, 1.))
    p.put('SteleD', 163150, -3050, 200, 1., 20)
    for s, off in ((151200, 330), (174300, 380)):                                           # one where it begins, one where it ends: between them it stays blue
        p.fire(s, off, 1900.)
    p.rubble(1., 40)
    p.gravel(170)
    p.rocks(190, 1.1)
    p.pebbles(5000, bare=.12)
    p.ferns(320, far=420.)
    p.motes(420, 420)


def disc(p):
    """Up into the light that falls from the tower. Stones stand round a floor of slabs; behind it the way goes down to the bank."""
    rng = p.rng
    p.highroad(181400, 'BAA', 0)
    for s, off, kind, size in ((177700, -1350, 'CityBellB', .85),                           # not on the right: there one comes out of the way back
(179900, -1500, 'CityBellB', 1.)):
        p.bell(s, off, kind, size)
    centre = 186500
    for k in range(18):                                                                    # the round of stones, open where the way comes in and goes out
        g = 2 * np.pi * (k + .5) / 18
        s, off = centre + 2850 * np.cos(g), 2600 * np.sin(g)
        x, y = (float(v) for v in rs.at(s, off)[:2])
        if abs(off) > 750 and inside(x, y) > 30:
            p.put('CityReedA' if k % 5 else 'CityReedB', s, off, rng.uniform(0, 360), rng.uniform(.9, 1.05), 20, rng.normal(0, 1.4), rng.normal(0, 1.4))
    p.kept.append((*[float(v) for v in rs.at(centre, 0)[:2]], 2250.))
    # Its floor: rings of slabs, thinner towards the edge
    x0, y0, _, yaw0 = (float(v) for v in rs.at(centre, 0))
    r = 150.
    while r < 2300:
        n = max(6, round(2 * np.pi * r / 152.))
        for k in range(n):
            g = 2 * np.pi * (k + .5 * (int(r / 170) % 2)) / n
            x, y = x0 + r * math.cos(g), y0 + r * math.sin(g)
            lone = float(noise(np.array(x / 420.), np.array(y / 420.), np.array(3.)))
            if inside(x, y) > 60 and rng.random() < 1.12 - .34 * (r / 2300) ** 2 + .7 * min(lone, .1):
                p.add('SM_SlabB', 'KeptStone', [(x, y, float(land(x, y)) - rng.uniform(.5, 3.), rng.normal(0, .5), rng.normal(0, .5), math.degrees(g) + rng.normal(0, 1.2), .99)], True)  # clear of the ground: where the two cut each other at a flat angle one sees a torn edge
        r += 158
    p.avenue(176000, 183000, 700, 1050, .75, (.66, .80), keep=(181400,), lost=.1)          # up to the light between columns
    p.avenue(189300, 191400, 680, 1000, .6, (.62, .74))
    p.colossi(((177200, 1900), (182600, -2100), (190600, 2000)), .6)
    p.wood(14, 70, 175600, 197500, 1100.)
    for s, off in ((178900, -440), (181960, 590), (181960, -590), (184300, 1500),         # the two on either side of the gate stand past the piers of the high road: before them they threw hard wedges of shadow on it
 (184300, -1500), (188700, 1500), (188700, -1500), (191300, -430), (197900, 400)):
        p.fire(s, off, 2800.)
    p.rubble(1.8, 50)
    p.gravel(260)
    p.slabs(175600, 182600, 330, .75)
    p.slabs(188900, 191800, 330, .7)
    for s, off in ((176300, -900), (177900, 1100)):                                        # not further on: there the way back begins
        p.put('SteleD', s, off, 190, 1.2, 30)
    p.put('RootLowA', 183700, -1950, 60, 1.2, 25)
    p.put('RootLowB', 189300, 1750, 40, 1.2, 25)
    p.put('Wall', 180300, -1100, 80, 1., 14)
    for s, off in p.along_wall(1500, a=191500):
        p.shrooms(s, off, 4, 60, size=1.2, strong=1.4, reach=950)
    p.avenue(192400, 197400, 560, 1250, .35, (.55, .65), lost=.3)                           # down to the bank
    p.rocks(260, 1.7)
    for s, off, turn in ((176900, -620, 12), (179300, 660, -10), (181100, -640, 6), (182700, 900, 0), (182700, -900, 0), (190900, 700, 180), (190900, -700, 180)):
        p.banner(s, off, turn, 1.15)
    p.pebbles(6500, bare=.12)
    p.meadow(9000, .12, 1., .45, trodden=430.)
    p.grass(9000, .42, .9, .5)
    p.ferns(160)
    p.motes(520, 1100)
    # The gate before it, last of all, so that nothing else changes its place: what stood in the line of its walls makes room
    s = rs.MISTS['MistIn']
    x, y, _, yaw = (float(v) for v in rs.at(s, 0))
    ahead = np.array((math.cos(math.radians(yaw)), math.sin(math.radians(yaw))))
    deep = lambda a, b: abs((a - x) * ahead[0] + (b - y) * ahead[1])  # noqa: E731
    aside = lambda a, b: abs(-(a - x) * ahead[1] + (b - y) * ahead[0])  # noqa: E731
    p.one = [e for e in p.one if not (e[0].startswith(('SM_PropCityPillar', 'SM_PropWood', 'SM_Leaf', 'SM_PropBanner', 'SM_Cloth')) and deep(e[2], e[3]) < (260 if 'Banner' in e[0] or 'Cloth' in e[0] else 430)
                                      and aside(e[2], e[3]) < 3400)]
    for rows_ in p.many.values():
        rows_[:] = [r for r in rows_ if not (deep(r[0], r[1]) < 190 and aside(r[0], r[1]) < 3300 and (aside(r[0], r[1]) > 330 or r[2] > 1e9))]
    p.put('CityDiscGate', s, 0, 90., 1., 0., wide=100.)


EVERY = dict(Hollow=hollow, Reeds=reeds, Wrecks=wrecks, Steles=steles, Village=village, Roots=roots, Disc=disc)


def draw(p):
    """The part from above: ground, things, plants, whoever stands there."""
    import stag_look as sl
    s = np.arange(p.first, p.last, 200.)
    pts = np.array([rs.at(a, o)[:2] for a in s for o in (-5000, 0, 5000)])
    lo, hi = pts.min(0) - 500, pts.max(0) + 500
    cell = max((hi - lo).max() / 1500., 8.)
    x, y = np.arange(lo[0], hi[0], cell), np.arange(lo[1], hi[1], cell)
    gx, gy = np.meshgrid(x, y, indexing='ij')
    d, h = inside(gx, gy), land(gx, gy)
    img = np.where((d > 0)[..., None], np.where((h < 0)[..., None], (30., 62, 96), (70., 78, 84)), (14., 15, 22))

    def dot(px, py, r, color, much=1.):
        i, j, n = int((px - lo[0]) / cell), int((py - lo[1]) / cell), max(int(r / cell), 0)
        if not (0 <= i < len(x) and 0 <= j < len(y)):
            return
        img[max(i - n, 0):i + n + 1, max(j - n, 0):j + n + 1] = np.array(color, float) * much + img[max(i - n, 0):i + n + 1, max(j - n, 0):j + n + 1] * (1 - much)
    colors = dict(Leaf=(150, 84, 40), Reed=(120, 150, 70), Grass=(66, 104, 66), Meadow=(120, 130, 80), Fern=(50, 130, 80), Pebble=(110, 112, 116), KeptStone=(170, 164, 150), Shroom=(90, 200, 255), Mote=(80, 120, 170))
    for (name, kind, solid), rows_ in p.many.items():
        for r in rows_:
            dot(r[0], r[1], 60 if kind == 'KeptStone' else 70 * r[6] if solid else 10, colors.get(kind, (140, 136, 130)), .8)
    for name, kind, px, py, z, roll, pitch, yaw, size in p.one:
        w = WIDE.get(name.replace('SM_Prop', ''), 60) * size or 700
        a = math.radians(yaw)
        across = name.startswith(('SM_PropRootArch', 'SM_PropStreet', 'SM_PropWall', 'SM_PropRootFall'))
        for t in np.linspace(-1, 1, 60):
            u, v = (-math.sin(a), math.cos(a)) if across else (math.cos(a), math.sin(a))
            dot(px + t * w * u, py + t * w * v, 30, (200, 140, 70) if kind == 'OldWood' else (150, 100, 60) if kind == 'Root' else (225, 222, 210))
    for q in rs.XY[(rs.S >= p.first) & (rs.S <= p.last)][::6]:
        dot(*q, 0, (255, 255, 255))
    for kind, s_, off, *_ in rs.POSTS:
        dot(*rs.at(s_, off)[:2], 45, (255, 60, 60))
    for s_, off in rs.LAMPS.values():
        dot(*rs.at(s_, off)[:2], 70, (255, 180, 50))
    for q in p.fires:
        dot(q[0], q[1], 90, (255, 110, 30))
    sl.save(os.path.join(LOOK, 'place_%s.png' % p.name), np.clip(np.ascontiguousarray(img[::-1]), 0, 255).astype('u1'))


def main():
    path = os.path.join(OUT, 'realm_places.json')
    every = json.load(open(path)) if os.path.exists(path) else {}
    for name in sys.argv[1:] or EVERY:
        p = Part(name)
        EVERY[name](p)
        p.overgrown(1. if name != 'Hollow' else .5)
        p.burrows()
        # The ways back are six metres wide: one stone at their wall that stops a foot pushes whoever runs there into the other
        passages = np.vstack([np.linspace(*(np.array([float(v) for v in rs.at(*e)[:2]]) for e in rs.back(n)), 320) for n in rs.BACK])
        for (mesh, _, solid), rows_ in p.many.items():
            if solid and mesh.startswith(('rock_moss', 'boulder', 'SM_Heap')):
                rows_[:] = [r for r in rows_ if np.hypot(passages[:, 0] - r[0], passages[:, 1] - r[1]).min() > 380 + 60 * r[6]]
        # Whatever lies on the floor of the lift stays in the air when it goes down
        if name == 'Hollow':
            (px, py), _ = rs.shaft()
            for (mesh, _, _), rows_ in p.many.items():
                if mesh != 'Mote':
                    rows_[:] = [r for r in rows_ if math.hypot(r[0] - px, r[1] - py) > 640]
        # Where a foot must find nothing in its way: what_stops.py goes along there
        s = np.arange(p.first + 60, p.last, 120.)
        walk = [np.stack(rs.at(s, np.full(len(s), off))[:2], 1) for off in (-110., 0., 110.)] + [d[None, :2] for d in rs.DISCS[::2] if d[6] > 0 and p.first <= d[5] < p.last]
        walk = np.vstack(walk)
        walk = np.column_stack([walk, land(walk[:, 0], walk[:, 1])]).round(1)
        every[name] = dict(one=p.one, many=[dict(mesh=k[0], paint=k[1], solid=bool(k[2]), rows=v) for k, v in p.many.items()], glow=p.glow, fires=p.fires, walk=walk[walk[:, 2] > -5000].tolist())
        ways = np.vstack([rs.XY] + [np.linspace(*(np.array([float(v) for v in rs.at(*e)[:2]]) for e in rs.back(n)), 160) for n in rs.BACK])
        blocked = [(o[0], round(float(np.hypot(ways[:, 0] - o[2], ways[:, 1] - o[3]).min()))) for o in p.one if np.hypot(ways[:, 0] - o[2], ways[:, 1] - o[3]).min() < 260 and 'Arch' not in o[0]]
        print('%-8s %3d things, %5d of many in %d heaps, %d lights, %d fires; close to the way: %s' % (name, len(p.one), sum(map(len, p.many.values())), len(p.many), len(p.glow), len(p.fires), blocked))
        draw(p)
    with open(path, 'w') as f:
        json.dump(every, f)


if __name__ == '__main__':
    main()
