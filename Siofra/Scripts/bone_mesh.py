"""The bare bones of the stag that lies behind the black antlers (Saved/DeerRef/er_antlers.png). No hide, no hair: that rotted away long ago.
Used by court_mesh.py. Needs numpy.

It lies on its chest: the neck comes down to the skull, the withers stand highest, the back sinks to the right, the legs are folded under it.
Order and number of the bones are those of a deer: 7 vertebrae of the neck, 13 with ribs, 6 of the loins, the sacrum, the tail.
Axes: x away from whoever comes, y to the right, z up; cm.
"""
import numpy as np

import cg_mesh as cm
import gate_mesh as gm
import stag_antlers as sa
import stag_look as sl

noise, step, unit = cm.noise, cm.step, sa.unit
CELL, LO, HI = 1.05, np.array((26., -128., -5.)), np.array((318., 160., 194.))
# Where the back runs: from the hole in the skull to the end of the tail
BACK = [(34, 0, 40), (54, -5, 50), (74, -15, 80), (90, -25, 106), (106, -30, 122), (136, -16, 129), (166, 4, 126), (194, 24, 117), (224, 45, 104), (250, 63, 94), (274, 81, 74), (290, 96, 44), (300, 111, 14), (306, 132, 4)]


class Solid:
    """A field of distances into which bones are put one after the other; each only touches the cells near it."""
    def __init__(self):
        self.shape = np.ceil((HI - LO) / CELL).astype(int) + 1
        self.f = np.full(self.shape, 9., 'f4')
        self.axes = [LO[k] + CELL * np.arange(self.shape[k]) for k in range(3)]

    def near(self, lo, hi):
        i = np.clip(((np.asarray(lo) - LO) / CELL).astype(int), 0, self.shape - 2)
        j = np.clip(((np.asarray(hi) - LO) / CELL).astype(int) + 2, i + 2, self.shape)
        at = tuple(slice(a, z) for a, z in zip(i, j))
        return at, [self.axes[k][at[k]].reshape([-1 if m == k else 1 for m in range(3)]) for k in range(3)]

    def put(self, lo, hi, shape, k=1.6):
        at, xyz = self.near(lo, hi)
        self.f[at] = cm.melt(self.f[at], shape(*xyz), k)

    def rod(self, line, r, flat=None, across=None, k=1.6):
        """A bent bone. r: its half thickness at every point; flat: how much wider it is than thick, in the direction `across` (at every point)."""
        line, r = np.asarray(line, float), np.broadcast_to(np.asarray(r, float), len(line))
        flat = np.ones(len(line)) if flat is None else np.broadcast_to(np.asarray(flat, float), len(line))
        big = (r * flat).max() + 3
        at, xyz = self.near(line.min(0) - big, line.max(0) + big)
        mine = np.full(np.broadcast_shapes(*(v.shape for v in xyz)), 9., 'f4')
        org = [s.start for s in at]
        for n in range(len(line) - 1):
            a, c = line[n], line[n + 1]
            room = max(r[n] * flat[n], r[n + 1] * flat[n + 1]) + 2.2
            i = np.maximum(((np.minimum(a, c) - room - LO) / CELL).astype(int) - org, 0)
            j = np.minimum(((np.maximum(a, c) + room - LO) / CELL).astype(int) + 2 - org, mine.shape)
            if (j <= i).any():
                continue
            part = tuple(slice(p, q) for p, q in zip(i, j))
            x, y, z = (np.take(v, range(p, q), m) for m, (v, p, q) in enumerate(zip(xyz, i, j)))
            w = c - a
            dx, dy, dz = x - a[0], y - a[1], z - a[2]
            t = np.clip((dx * w[0] + dy * w[1] + dz * w[2]) / max(w @ w, 1e-9), 0, 1)
            dx, dy, dz = dx - t * w[0], dy - t * w[1], dz - t * w[2]
            thin, wide = r[n] + t * (r[n + 1] - r[n]), flat[n] + t * (flat[n + 1] - flat[n])
            square = dx * dx + dy * dy + dz * dz
            if across is not None:
                e = across[n]
                s = dx * e[0] + dy * e[1] + dz * e[2]
                square = square - s * s * (1 - 1 / wide ** 2)
            mine[part] = np.minimum(mine[part], np.sqrt(np.maximum(square, 0)) - thin)
        self.f[at] = cm.melt(self.f[at], mine, k)

    def ball(self, c, r, k=2.):
        c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3)

        def shape(x, y, z):
            n = np.sqrt(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2)
            return (n - 1) * r.min()
        self.put(c - r - 3, c + r + 3, shape, k)

    def long_bone(self, a, c, r, bend=(0, 0, 0), k=2.):
        """A bone of the legs: slim in the middle, two knuckles at each end."""
        a, c = np.asarray(a, float), np.asarray(c, float)
        u = np.linspace(0, 1, 15)
        line = a + u[:, None] * (c - a) + np.sin(np.pi * u)[:, None] * np.asarray(bend, float)
        self.rod(line, r * (1 + .50 * np.exp(-(u / .13) ** 2) + .45 * np.exp(-((1 - u) / .13) ** 2)), k=k)
        side = unit(np.cross(c - a, (0, 0, 1.)))
        for end in (a, c):
            for s in (-1, 1):
                self.ball(end + s * side * r * .75, r * 1.12, k)

    def plate(self, corners, thick, rng, hollow=5., torn=0., waist=0., k=1.8):
        """A flat bone between these corners (in order), a little hollow, its rim eaten away. waist: cm by which the two sides next to the first edge
        curve inwards, as on a shoulder blade."""
        c = np.asarray(corners, float)
        mid = c.mean(0)
        n = unit(np.cross(c[1] - c[0], c[2] - c[0]))
        e1 = unit(c[1] - c[0])
        e2 = np.cross(n, e1)
        flat = np.stack([(c - mid) @ e1, (c - mid) @ e2], 1)
        bites = []
        for p, q in ((flat[1], flat[2]), (flat[-1], flat[0])) if waist else ():
            out, long = (p + q) / 2, np.linalg.norm(q - p)
            away = unit(out - (out @ (q - p)) / long ** 2 * (q - p) - (flat.mean(0) - (flat.mean(0) @ (q - p)) / long ** 2 * (q - p)))
            bites.append((out + away * (long * .8 - waist), long * .8))
        a, d = flat[1] - flat[0], flat[2] - flat[1]
        if a[0] * d[1] - a[1] * d[0] < 0:
            flat = flat[::-1]
        big, seed = np.linalg.norm(flat, axis=1).max(), rng.uniform(0, 50)

        def shape(x, y, z):
            dx, dy, dz = x - mid[0], y - mid[1], z - mid[2]
            u, v, w = (dx * e[0] + dy * e[1] + dz * e[2] for e in (e1, e2, n))
            edge = np.full(u.shape, -99.)
            for p, q in zip(flat, np.roll(flat, -1, 0)):
                g = unit(q - p)
                edge = np.maximum(edge, (u - p[0]) * g[1] - (v - p[1]) * g[0])
            for at, r in bites:
                edge = np.maximum(edge, r - np.sqrt((u - at[0]) ** 2 + (v - at[1]) ** 2))
            rough = noise(u / 9 + seed, v / 9, .5) + .5 * noise(u / 3.6 + seed, v / 3.6, 2.5)
            edge = edge + torn * np.maximum(rough + .1, 0) * 9 + .8 * rough
            if torn:  # and it has split from the rim inwards
                edge = np.maximum(edge, 1.1 - np.abs(v * .3 + u + 7 * noise(v / 17, seed, 3.)) - 40 * step(.25 * big, .55 * big, -(v + 0 * u)) - 40 * step(-.2 * big, .1 * big, -v) * (v < 0))
            rim = np.exp(-np.maximum(-edge, 0) / 5.)
            return np.maximum(edge, np.abs(w - hollow * ((u * u + v * v) / big ** 2 - .4)) - thick * (.8 + .7 * rim))
        self.put(c.min(0) - 9, c.max(0) + 9, shape, k)


def curve(points, n):
    """n points at even distances on a smooth line through these."""
    p = np.asarray(points, float)
    ghost = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, 40, endpoint=False)[:, None]
    line = np.vstack([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(ghost, ghost[1:], ghost[2:], ghost[3:])] + [p[-1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, line[:, k]) for k in range(3)], 1)


def blurred(f, r):
    """The share of filled cells in a box of 2r+1 round every cell."""
    g = (f < 0).astype('f4')
    for ax in range(3):
        c = np.cumsum(np.concatenate([np.zeros_like(np.take(g, [0], ax)), g], ax), ax, dtype='f8')
        n = g.shape[ax]
        hi, lo = np.minimum(np.arange(n) + r + 1, n), np.maximum(np.arange(n) - r, 0)
        g = ((np.take(c, hi, ax) - np.take(c, lo, ax)) / (2 * r + 1)).astype('f4')
    return g


def skeleton():
    """(points, triangles, how deep in the shade of other bones each point lies: 0 to 1)"""
    rng = np.random.default_rng(23)
    R = rng.uniform
    m = Solid()
    back = curve(BACK, 400)
    along = unit(np.gradient(back, axis=0))

    def frame(u):
        k = int(np.clip(u, 0, 1) * 399)
        t = along[k]
        up = unit(np.array((0, 0, 1.)) - t[2] * t)
        if t[2] < -.8:
            up = unit(np.array((1., 0, 0)) - t[0] * t)
        return back[k], t, up, np.cross(up, t)  # the last one points to its right side, +y
    # Where along the back each kind of vertebra lies
    neck, chest, loins, rump, tail = np.linspace(.025, .275, 7), np.linspace(.315, .585, 13), np.linspace(.615, .735, 6), np.linspace(.752, .80, 4), np.linspace(.825, .995, 11)

    def vertebra(u, r, long, spine, lean, wings, wing_up=0., flat=2.2):
        c, t, up, side = frame(u)
        turn = R(-.09, .09)
        up, side = up + turn * side, side - turn * up
        c = c + R(-.8, .8) * side
        m.rod([c - t * long * .5, c - t * long * .2, c + t * long * .2, c + t * long * .5], [r * 1.10, r * .84, r * .84, r * 1.12])
        m.rod([c + up * r * 1.0 - t * long * .3, c + up * r * 1.35 + t * long * .35], r * .62)  # the arch over the cord
        if spine > 1:
            n = 7
            q = np.linspace(0, 1, n)[:, None]
            line = c + up * (r + q * spine) + t * (q * spine * lean + long * .1) + side * (q ** 2 * R(-2.5, 2.5))
            m.rod(line, np.interp(q[:, 0], (0, .8, 1), (1.7, 1.15, 1.7)), flat, np.tile(t, (n, 1)))
        for s in (-1, 1):
            if wings > 0:
                tip = c + s * side * (r + wings) + up * wing_up + t * long * .1
                m.rod([c + s * side * r * .6, (c + s * side * r * .6 + tip) / 2 + up * 1., tip], [1.9, 1.3, 1.], 1.9, np.tile(t, (3, 1)))
    for n, u in enumerate(neck):
        vertebra(u, 6.4 if n < 2 else 5.9, 10.5, 3. + 1.6 * n, -.2, 7.5 if n else 11., -2.5, 1.8)
    tall = (24, 36, 41, 42, 40, 36, 31, 26, 22, 18, 16, 14, 14)
    for n, u in enumerate(chest):
        vertebra(u, 4.9, 7.2, tall[n] * R(.9, 1.06) * (.45 if n in (6, 10) else 1), .62 - .035 * n, 4.6, 2.)
    for u in loins:
        vertebra(u, 5.4, 8.2, 13 * R(.85, 1.1), .1, 17 * R(.8, 1.05), -1.5, 3.2)
    for u in rump:
        vertebra(u, 5., 7.5, 8., .3, 8., 0., 2.6)
    for n, u in enumerate(tail):
        vertebra(u, 3.4 - .19 * n, 6.2 - .25 * n, 0, 0, 2.6 - .24 * n)

    # Ribs: down to the ground, or to where they broke
    wide = np.interp(np.arange(13), (0, 3, 7, 10, 12), (23, 38, 52, 52, 43))
    broken = {(-1, 4): .60, (-1, 8): .40, (-1, 11): .66, (1, 2): .55, (1, 5): .70, (1, 9): .46, (1, 12): .52, (-1, 0): .8}
    for n, u in enumerate(chest):
        c, t, up, _ = frame(u)
        flat_t = unit(t * (1, 1, 0))
        side = np.array((-flat_t[1], flat_t[0], 0.))
        deep = c[2] - (9 if n < 9 else 9 + 9 * (n - 8))
        for s in (-1, 1):
            if (s, n) == (1, 7):
                continue  # this one lies on the ground
            upto = broken.get((s, n), 1.) * R(.96, 1.)
            a = np.linspace(0, 1, 34) * upto
            ang = a * np.radians(152 if n < 8 else 138)
            w = wide[n] * R(.95, 1.05)
            out = np.sin(ang) ** .82 * w + 4.6 * (1 - a)
            down = (1 - np.cos(ang)) / (1 - np.cos(np.radians(152))) * deep * np.where(a < .15, a / .15 * .4 + .6, 1)
            sweep = 20 * np.sin(np.pi * a * .72) + (n - 5) * 1.1 * a          # they run backwards first, then forwards again
            line = c + s * side * out[:, None] - np.array((0, 0, 1.)) * down[:, None] + flat_t * sweep[:, None]
            line += side * (R(-3, 3) * a ** 2)[:, None]                       # nothing has kept its place quite
            run = unit(np.gradient(line, axis=0))
            face = unit(flat_t - (run @ flat_t)[:, None] * run)
            thin = np.interp(a / upto, (0, .06, .5, .94, 1), (2.5, 1.75, 1.65, 1.35, .7 if upto < .9 else 1.5))
            m.rod(line, thin, np.interp(a / upto, (0, .1, .5, 1), (1.1, 1.7, 2.3, 1.9)), face)
            m.ball(line[0], 2.7)
    # The breastbone lies between their ends
    c0, t0, _, _ = frame(chest[1])
    c1 = frame(chest[8])[0]
    q = np.linspace(0, 1, 9)
    m.rod(np.stack([np.interp(q, (0, 1), (c0[0] - 6, c1[0])), np.interp(q, (0, 1), (c0[1], c1[1])), 6 + 2 * np.sin(q * 25)], 1), 3.1 + .7 * np.sin(q * 25), 1.5, np.tile((-t0[1], t0[0], 0.), (9, 1)))

    # Shoulder blades: they have slipped and stand up beside the withers, the two dark peaks in the picture of the game
    for corners, ridge in ((((92, -50, 58), (99, -58, 58), (128, -98, 146), (111, -76, 180), (82, -36, 172)), ((93, -56, 60), (96, -64, 112), (94, -66, 172))),
                           (((108, 30, 56), (103, 40, 56), (126, 94, 132), (112, 78, 160), (92, 32, 162)), ((103, 36, 58), (103, 50, 104), (99, 58, 154)))):
        m.plate(corners, 1.5, rng, 7., .5, 8.)
        line = curve(ridge, 14)
        m.rod(line, np.interp(np.arange(14), (0, 5, 13), (3.0, 1.9, 1.2)), 1.6, np.tile((1., 0, 0), (14, 1)))
        m.ball(np.array(ridge[0]) - (0, 0, 3), (6.5, 5., 5.5), 3)

    # The pelvis: two wings, two rings behind them
    c, t, up, side = frame(.785)
    flat_t = unit(t * (1, 1, 0))
    side = np.array((-flat_t[1], flat_t[0], 0.))
    high = np.array((0, 0, 1.))
    sockets = []
    for s in (-1, 1):
        socket = c + s * side * 21 + flat_t * 12 - high * 15
        sockets.append(socket)
        crest = c + s * side * 33 - flat_t * 25 + high * 21
        m.plate([socket - high * 4, crest - high * 13 + s * side * 4, crest + high * 5, crest + flat_t * 24 + high * 1 - s * side * 15, socket + flat_t * 5 + high * 5], 1.6, rng, 5., .16)
        m.rod(curve([crest - high * 12 + s * side * 4, crest + high * 5, crest + flat_t * 24 + high * 1 - s * side * 15], 12), 2.5)
        m.ball(socket, 6.4, 3)
        seat = c + s * side * 15 + flat_t * 46 - high * 14
        m.rod(curve([socket, (socket + seat) / 2 + high * 5, seat], 12), np.interp(np.arange(12), (0, 6, 11), (4., 2.6, 4.2)), 1.5, np.tile(high, (12, 1)))
        floor = c + flat_t * 26 - high * 31
        m.rod(curve([socket, floor + s * side * 9, floor + s * side * 5 + flat_t * 14, seat], 16), 2.3, 1.7, np.tile(flat_t, (16, 1)))
    # Hind legs, folded: knee forwards, hock back, the foot forwards along the ground
    for s, socket in zip((-1, 1), sockets):
        knee = socket - flat_t * 46 + s * side * 25 - high * (socket[2] - 40)
        hock = knee + flat_t * 62 + s * side * 9 - high * 25
        foot = hock - flat_t * 50 + s * side * 10 - high * 9
        m.long_bone(socket + s * side * 5, knee, 4.6, high * 5)
        m.long_bone(knee, hock, 3.9, s * side * 3)
        m.long_bone(hock, foot, 3.)
        m.rod(curve([hock, hock + flat_t * 8 + high * 7, hock + flat_t * 14 + high * 9], 6), [3.2, 2.8, 2.6, 2.4, 2.5, 2.8])
        for w in (-1, 1):  # two toes
            toe = foot - flat_t * 9 + side * w * 3.4 - high * 1.5
            m.rod([foot + side * w * 2, toe, toe - flat_t * 10 - high * 1.5], [2.6, 2.3, 3.2])
    # Front legs: one folded under it, the other lies stretched out towards us
    m.long_bone((98, -56, 56), (126, -66, 24), 4.5)
    m.long_bone((126, -66, 24), (70, -78, 11), 3.7, (0, -3, 0))
    m.rod(curve([(134, -66, 34), (122, -70, 24), (96, -76, 17)], 12), np.linspace(3., 1.4, 12))
    m.long_bone((70, -78, 11), (112, -92, 5), 2.9)
    m.rod([(112, -92, 5), (120, -96, 4), (129, -98, 4)], [2.8, 2.4, 3.2])
    m.long_bone((118, 26, 54), (142, 58, 26), 4.5)
    m.long_bone((142, 58, 26), (94, 84, 9), 3.7, (0, 3, 0))
    m.rod(curve([(150, 56, 35), (138, 62, 25), (112, 77, 16)], 12), np.linspace(3., 1.4, 12))
    m.long_bone((94, 84, 9), (50, 96, 5), 2.9)
    for w in (-1, 1):
        m.rod([(50, 96 + 2 * w, 5), (40, 97 + 3.4 * w, 4), (30, 97 + 4 * w, 3.5)], [2.5, 2.2, 3.1])

    # What has come loose lies round it
    for x, y, yaw, long, bend in ((150, -98, 25, 62, 15), (204, -52, -40, 54, 12), (76, 118, 70, 48, 11), (176, 118, 10, 60, 14), (58, -104, 100, 40, 8), (248, 4, 60, 44, 10)):
        q = np.linspace(-1, 1, 16)
        d, e = np.array((np.cos(np.radians(yaw)), np.sin(np.radians(yaw)), 0)), np.array((-np.sin(np.radians(yaw)), np.cos(np.radians(yaw)), 0))
        line = np.array((x, y, 2.6)) + q[:, None] * d * long / 2 + (1 - q ** 2)[:, None] * e * bend + np.array((0, 0, 1.)) * (1.5 * (1 - q ** 2))[:, None]
        m.rod(line, np.interp(q, (-1, -.8, .8, 1), (2.3, 1.7, 1.5, .9)), 2., np.tile((0, 0, 1.), (16, 1)))
    for x, y in ((66, 60), (132, 112), (222, -28), (86, -112), (160, -84)):
        a = R(0, 6.3)
        d = np.array((np.cos(a), np.sin(a), .2))
        m.rod([(x, y, 4.) - d * 4, (x, y, 4.) + d * 4], [4.6, 4.3])
        m.rod([(x, y, 5.), np.array((x, y, 5.)) + np.cross(d, (0, 0, 1.)) * 13], [2.2, 1.3], 1.8, np.tile(d, (2, 1)))

    p, tri, n = gm.mesh_of(m.f, LO, CELL)
    p = p + n * (.42 * noise(p[:, 0] / 6, p[:, 1] / 6, p[:, 2] / 6) + .22 * noise(p[:, 0] / 2.1, p[:, 1] / 2.1, p[:, 2] / 2.1))[:, None]
    shade = 0.
    for r, far in ((4, 5.), (11, 11.)):
        g = blurred(m.f, r)
        i = np.clip(((p + n * far - LO) / CELL).round().astype(int), 0, np.array(g.shape) - 1)
        shade = shade + g[tuple(i.T)] * (1.1 if r == 4 else 2.6)
    shade = shade + .45 * step(16, 0, p[:, 2])
    print('skeleton: %d triangles, %.0f long, %.0f wide, %.0f high, shade %.2f in the middle' % (len(tri), np.ptp(p[:, 0]), np.ptp(p[:, 1]), p[:, 2].max(), np.median(shade)))
    return p, tri, np.clip(shade, 0, 1)
