"""Bodies of river mud and roots, for foe_rig.py: strands that twist round the bones, lumps of mud between them, a hollow chest with a cold light in it, and what they hold.

Axes as in body_rig.py: cm, x to the figure's left, y to its back, z up. Every part carries four uv sets, so that the materials (build_fight.py) can lay their textures on the figure at rest
from three sides and the pattern stays where it is when it moves: (x, y), (z, mud), (normal x, normal y), (open to the sky, a number of its own); lengths in metres.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import cg_mesh as cm  # noqa: E402
import stag_antlers as sa  # noqa: E402
import stag_look as sl  # noqa: E402

step, unit, noise = br.step, br.unit, cm.noise
X, Y, Z = np.eye(3)


class Clay:
    """A field of distances one adds things to; what is far from a thing is not touched by it."""

    def __init__(self, lo, hi, cell):
        self.lo, self.cell = np.array(lo, float), cell
        self.n = np.ceil((np.array(hi) - lo) / cell).astype(int) + 1
        self.f = np.full(self.n, 6., 'f4')
        self.mud = np.zeros(self.n, 'f4')

    def window(self, a, b, more):
        lo = np.floor((np.minimum(a, b) - more - self.lo) / self.cell).astype(int)
        hi = np.ceil((np.maximum(a, b) + more - self.lo) / self.cell).astype(int) + 1
        lo, hi = np.clip(lo, 0, self.n), np.clip(hi, 0, self.n)
        s = tuple(slice(i, j) for i, j in zip(lo, hi))
        p = [self.lo[k] + self.cell * np.arange(lo[k], hi[k]) for k in range(3)]
        return s, np.stack(np.meshgrid(*p, indexing='ij'), -1)

    def add(self, s, d, k, mud=None):
        if d.size:
            old = self.f[s]
            if mud is not None:
                self.mud[s] = np.where(d < old, mud, self.mud[s])
            self.f[s] = cm.melt(old, d.astype('f4'), k) if k else np.minimum(old, d)

    def rod(self, a, b, ra, rb, k=1.2, mud=None):
        a, b = np.asarray(a, float), np.asarray(b, float)
        s, p = self.window(a, b, max(ra, rb) + k + 2.5)
        t = np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
        self.add(s, np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + t * (rb - ra)), k, mud)

    def rope(self, way, thick, k=1.2, mud=None):
        way, thick = np.asarray(way, float), np.broadcast_to(thick, len(way))
        for i in range(len(way) - 1):
            self.rod(way[i], way[i + 1], thick[i], thick[i + 1], k, mud)

    def egg(self, c, size, k=5., mud=1., carve=False, turn=None):
        c, size = np.asarray(c, float), np.broadcast_to(np.asarray(size, float), 3)
        s, p = self.window(c, c, size.max() + k + 2.5)
        q = p - c
        if turn is not None:
            q = q @ turn
        q = q / size
        n = np.linalg.norm(q, axis=-1)
        d = n * (n - 1) / np.maximum(np.linalg.norm(q / size, axis=-1), 1e-6)
        if carve:
            self.f[s] = cm.carve(self.f[s], d.astype('f4'), k)
        else:
            self.add(s, d, k, mud)

    def at(self, p, what=None):
        """The field (or the mud) at places p."""
        f = self.f if what is None else what
        q = np.clip((p - self.lo) / self.cell, 0, np.array(f.shape) - 1.001)
        i = q.astype(int)
        w = q - i
        res = 0.
        for c in np.array([(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]):
            res = res + f[tuple((i + c).T)] * np.prod(np.where(c, w, 1 - w), axis=1)
        return res

    def skin(self, rough=1., smooth=1):
        """(points, triangles, uv) of its surface."""
        g = np.meshgrid(*(self.lo[k] + self.cell * np.arange(self.n[k]) for k in range(3)), indexing='ij')
        near = np.abs(self.f) < 3.
        x, y, z = (a[near] for a in g)
        self.f[near] += rough * (.42 * noise(x / 6.5, y / 6.5, z / 9.) + .30 * noise(x / 2.3, y / 2.3, z / 5.)).astype('f4')
        p, tri = sa.surface(self.f, self.lo)
        p = self.lo + (p - self.lo) * (self.cell / sa.CELL)
        p = sa.smooth(p, tri, smooth) if smooth else p
        if np.einsum('ij,ij->', p[tri[:, 0]] - p.mean(0), np.cross(p[tri[:, 1]] - p.mean(0), p[tri[:, 2]] - p.mean(0))) < 0:
            tri = tri[:, ::-1]
        n = sl.normals(p, tri)
        sky = np.clip(.5 * np.clip(self.at(p + 2.2 * n) / 2.2, 0, 1) + .5 * np.clip(self.at(p + 5.5 * n) / 5.5, 0, 1), 0, 1)
        return p, tri, coat(p, n, np.clip(self.at(p, self.mud), 0, 1), sky)


def coat(p, n, mud=0., sky=1., own=0.):
    m = len(p)
    return np.stack([p[:, 0] / 100, p[:, 1] / 100, p[:, 2] / 100, np.broadcast_to(mud, m), n[:, 0], n[:, 1], np.broadcast_to(sky, m), np.broadcast_to(own, m)], 1)


def way(points, count, wild=0., seed=0., size=9.):
    """A smooth line through points, that strays."""
    points = np.array(points, float)
    k = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    t = np.linspace(0, k[-1], count)
    ext = np.vstack([2 * points[0] - points[1], points, 2 * points[-1] - points[-2]])
    i = np.clip(np.searchsorted(k, t, 'right') - 1, 0, len(points) - 2)
    u = ((t - k[i]) / np.maximum(k[i + 1] - k[i], 1e-9))[:, None]
    a, b, c, d = (ext[i + j] for j in range(4))
    p = .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
    if wild:
        s = t / size
        p = p + wild * np.stack([noise(s, 0 * s + seed, 0 * s + .5), noise(s, 0 * s + seed, 0 * s + 7.5), noise(s, 0 * s + seed, 0 * s + 13.5)], 1) * np.minimum(1, t / 6)[:, None]
    return p


def frame(d):
    d = unit(np.asarray(d, float))
    a = unit(np.cross(d, Y if abs(d @ Y) < .8 else X))
    return a, np.cross(d, a)


def twist(clay, a, b, count, off, thick, turns, rng, flat=1., over=(2., 2.), wild=1.2, k=1.1):
    """Strands round the line from a to b. off, thick: (at a, in the middle, at b)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    a, b = a - over[0] * d, b + over[1] * d
    side, up = frame(d)
    n = max(8, int(np.linalg.norm(b - a) / 2.6))
    u = np.linspace(0, 1, n)
    o, r = (np.interp(u, [0, .5, 1], v) for v in (off, thick))
    for i in range(count):
        ph = 2 * np.pi * (i + rng.uniform(-.3, .3)) / count
        g = ph + 2 * np.pi * (turns + rng.uniform(-.12, .12)) * u + .5 * noise(u * 3, 0 * u + i, 0 * u + ph)
        q = o * (1 + .28 * noise(u * 4, 0 * u + i * 3.3, 0 * u + 2.))
        p = a + u[:, None] * (b - a) + (q * np.cos(g))[:, None] * side + (q * flat * np.sin(g))[:, None] * up
        clay.rope(p, r * rng.uniform(.72, 1.25), k)


# ---------------------------------------------------------------- the body
def body_clay(body, look, rng):
    """look: what makes one kind different from the others; see KINDS in foe_rig.py."""
    P = {n: body.rest_p[body.i[n]] for n in body.bones}
    fat, arm, leg = look.get('fat', 1.), look.get('arm', 1.), look.get('leg', 1.)
    c = Clay((-64., -46., -1.), (64., 40., 214.), look.get('cell', 1.05))

    # The trunk: a basket of strands, open in front of the light
    count = look.get('ribs', 17)
    zs = np.array([84., 97., 108., 120., 132., 142., 149., 155.])
    wide = np.array([12.5, 14., 11.5, 14.5, 17.5, 17., 11., 6.]) * fat
    deep = np.array([9.5, 10.5, 9., 10.5, 12.5, 11.5, 8.5, 5.5]) * fat
    back = np.array([-1.5, -2., -2.5, -2., -1., 0., 1., 1.])
    for i in range(count):
        u = np.linspace(rng.uniform(0, .06), rng.uniform(.93, 1.), 34)
        z = np.interp(u, np.linspace(0, 1, len(zs)), zs)
        g = 2 * np.pi * (i + rng.uniform(-.35, .35)) / count + .9 * u * (1 if i % 3 else -1.3) + .5 * noise(u * 3.2, 0 * u + i * 1.7, 0 * u + .3)
        off = (g + np.pi / 2 + np.pi) % (2 * np.pi) - np.pi          # from straight ahead (-y)
        hole = np.exp(-((z - 131) / 9.) ** 2) * np.exp(-(off / .75) ** 2)
        g = g + np.sign(off) * .62 * hole
        s = 1 + .10 * noise(u * 5, 0 * u + i, 0 * u + 4.)
        p = np.stack([np.interp(z, zs, wide) * s * np.cos(g), np.interp(z, zs, back) + np.interp(z, zs, deep) * s * np.sin(g), z + 1.5 * noise(u * 4, 0 * u + i, 0 * u + 9.)], 1)
        c.rope(p, np.interp(u, [0, .3, .8, 1], [2.1, 2.7, 2.3, 1.5]) * rng.uniform(.65, 1.3), 1.1)
    c.egg((0, 0, 91), (12.5 * fat, 9.5, 9), 5, .8)
    c.egg((0, 7, 121), (11 * fat, 5, 17), 4, .4)                                   # along the back it is closed
    c.egg((0, 3, 148), (15 * fat, 8, 6), 5, .7)
    for x, y, z, r in look.get('lumps', ()):
        c.egg((x, y, z), r, 6, 1.)

    # The head: a lump under a cowl of roots, with a hole for a face
    hx, hy, hz = look.get('head', (0., -4., 168.))
    size = look.get('skull', 1.)
    c.egg((hx, hy + 1, hz), np.array((8.4, 9.6, 11.)) * size, 4, .55)
    c.rope(way([(0, 2, 146), (hx * .5, hy * .4 + 2, 155), (hx, hy + 2, hz - 4)], 9), (6.5, 6., 5.8, 5.5, 5.3, 5.3, 5.4, 5.6, 6.), 4, .3)
    for i in range(look.get('cowl', 13)):
        g = np.pi * (i + .5) / look.get('cowl', 13) + rng.uniform(-.08, .08)       # from the left ear over the crown to the right one
        s = np.array((np.cos(g), 0., np.sin(g)))
        ends = rng.uniform(-.2, 1.1)
        pts = [np.array((hx, hy + 9., hz - 16.)) + s * (5.5, 0, 0), np.array((hx, hy + 9.5, hz - 1)) + s * (8.5, 1, 7.) * size, np.array((hx, hy + .5, hz)) + s * (10.2, 1, 12.) * size,
               np.array((hx, hy - 8.5, hz + 1)) + s * (8.8, 1, 9.) * size, np.array((hx, hy - 11.5, hz - 3 - 6 * ends)) + s * (6.4, 1, 5.) * size]
        c.rope(way(pts, 22, 1.2, i * 2.1), np.interp(np.linspace(0, 1, 22), [0, .3, .8, 1], [1.8, 2., 1.4, .5]) * rng.uniform(.7, 1.25), 1.1)
    c.egg((hx, hy - 10.5, hz - 2.5), np.array((5., 8.5, 7.4)) * size, 2., carve=True)
    for pts, thick in look.get('twigs', ()):                                         # broken twigs, like what is left of antlers
        q = way(np.array(pts) + (hx, hy, hz), 14, .8, thick)
        c.rope(q, np.linspace(thick, thick * .45, 14), 1.4)

    for s, sign in (('l', 1.), ('r', -1.)):
        cl, ua, la, ha = P['clavicle_' + s], P['upperarm_' + s], P['lowerarm_' + s], P['hand_' + s]
        grown = arm * look.get('arm_' + s, 1.)
        for i in range(5):                                                               # over the shoulder into the arm
            g = rng.uniform(0, 2 * np.pi)
            c.rope(way([(sign * 5, 2 + 5 * np.sin(g), 150 + 3 * np.cos(g)), cl * .5 + ua * .5 + (0, 4 * np.sin(g), 5 + 2 * np.cos(g)), ua + 3.5 * grown * np.array((sign * .7, np.sin(g), .6)), ua * .6 + la * .4 + 3. * np.array((np.cos(g), np.sin(g), 0))], 15, 1.2, i + sign), 2.2 * grown * rng.uniform(.7, 1.2), 1.4)
        c.egg(ua + (sign * .5, 0, 0), 6.4 * grown, 4, .6)
        twist(c, ua, la, 6, np.array((4.0, 3.5, 2.6)) * grown, np.array((2.4, 2.2, 1.7)) * grown, .55, rng)
        c.rod(ua, la, 3.6 * grown, 2.6 * grown, 2.)
        c.egg(la, 4.1 * grown, 2.5, .2)
        twist(c, la, ha, 6, np.array((3.0, 3.0, 1.9)) * grown, np.array((2.0, 1.8, 1.25)) * grown, .7, rng)
        c.rod(la, ha, 2.7 * grown, 2.0 * grown, 2.)
        axes = body.hands[s]
        palm = ha + axes @ np.array((5., 0, .6))
        c.egg(palm, (4.6, 4.2, 4.2), 2.5, .3)
        if s in look.get('holds', 'r'):                                                  # fingers closed round something
            d, e = held(axes)
            mid = ha + body.grip[s]
            for k in range(4):
                a = np.linspace(-.5, 4.6, 12)
                ring = mid + (3.6 - 2.5 * k) * d + 2.9 * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * np.cross(d, e) * np.sign(np.cross(d, e) @ axes[:, 2]))
                c.rope(ring, np.linspace(1.35, .8, 12), .9)
        else:
            for k, (out, long) in enumerate(((.30, 15.), (.08, 18.), (-.14, 17.), (-.38, 14.))):
                f = look.get('claws', 1.)
                a = ha + axes @ np.array((8., out * 13, .8))
                q = [a, a + axes @ np.array((long * .42 * f, out * 9, 3.4)), a + axes @ np.array((long * .78 * f, out * 13, 1.5)), a + axes @ np.array((long * f, out * 14, 5.5))]
                c.rope(way(q, 11, .4, k), np.linspace(1.5, .38, 11) * f ** .5, .9)
            a = ha + axes @ np.array((3., 3.6, 1.))
            c.rope(way([a, a + axes @ np.array((5., 5., 3.)), a + axes @ np.array((10., 5.6, 5.5))], 8), np.linspace(1.5, .45, 8), .9)

        th, ca, fo, ba = P['thigh_' + s], P['calf_' + s], P['foot_' + s], P['ball_' + s]
        twist(c, th, ca, 7, np.array((5.6, 5.2, 3.6)) * leg, np.array((2.9, 2.7, 2.)) * leg, .45, rng, over=(-3., 2.))
        c.egg(th + (sign * 1.5, .5, 0), np.array((7.4, 8., 8.4)) * leg, 5, .7)
        c.rod(th, ca, 5.4 * leg, 3.4 * leg, 2.)
        c.egg(ca + (0, -1.2, 0), np.array((4.7, 4.7, 5.4)) * leg, 3, .3)
        twist(c, ca, fo, 7, np.array((3.8, 4.1, 2.8)) * leg, np.array((2.3, 2.2, 1.8)) * leg, .5, rng, over=(2., 0.))
        c.rod(ca, fo, 3.4 * leg, 3.2 * leg, 2., .4)
        c.egg((fo + ba) / 2 + (0, -1, 1.2), (5.4 * leg, 10.5, 4.4), 4, 1.)
        for k in range(5):                                                               # its feet are roots too
            g = (k - 2) * .42 + rng.uniform(-.1, .1)
            tip = ba + (np.sin(g) * 12, -8.5 * np.cos(g), .6)
            c.rope(way([fo + (0, -3, 0), ba + (np.sin(g) * 4.5, -1, 2.6), tip], 10, .7, k + sign), np.linspace(2.3, .7, 10), 1.4, .8)
        c.egg(fo + (0, 5, -4.4), (4.4 * leg, 4.6, 4.), 3, 1.)
    c.f = np.maximum(c.f, (.2 - (c.lo[2] + c.cell * np.arange(c.n[2]))).astype('f4')[None, None])
    return c


def fringe(p, uv, count, rng, long=(3., 10.), thick=.26):
    """Rootlets and weed that grow out of the skin and droop: (points, triangles, uv, number of the point of the skin each one belongs to)."""
    n = np.stack([uv[:, 4], uv[:, 5], np.sqrt(np.maximum(1 - uv[:, 4] ** 2 - uv[:, 5] ** 2, 0))], 1)
    z = p[:, 2]
    much = (.25 + np.maximum(0, noise(p[:, 0] / 9, p[:, 1] / 9, z / 13)) * 2.2) * np.interp(z, [4, 20, 60, 80, 100, 118, 145, 158, 170], [.5, .8, .4, 1.6, 1.5, .5, 1.8, 1.2, .35])
    much *= 1 + 1.2 * (np.abs(p[:, 0]) > 24)
    i = rng.choice(len(p), count, p=much / much.sum())
    side = 3
    size = rng.uniform(*long, count) * np.interp(z[i], [0, 25, 150, 170], [.45, 1., 1., .5])
    a = p[i] - .4 * n[i]
    way_ = unit(n[i] * (1, 1, .3) + rng.normal(0, .35, (count, 3)))
    rings = []
    u = np.linspace(0, 1, 5)
    for v in u:
        rings.append(a + size[:, None] * (way_ * (v - .45 * v * v) + np.array((0, 0, -1.)) * (.75 * v * v)))
    line = np.stack(rings, 1)
    d = unit(np.gradient(line, axis=1))
    s = unit(np.cross(d, np.array((.31, .77, .55))))
    t = np.cross(d, s)
    g = 2 * np.pi * np.arange(side) / side
    r = thick * rng.uniform(.7, 1.7, count)[:, None] * (1.05 - u)[None]
    out = np.cos(g)[None, None, :, None] * s[:, :, None] + np.sin(g)[None, None, :, None] * t[:, :, None]
    pts = (line[:, :, None] + r[:, :, None, None] * out).reshape(-1, 3)
    j, k = np.meshgrid(np.arange(4), np.arange(side), indexing='ij')
    q = np.stack([j * side + k, j * side + (k + 1) % side, (j + 1) * side + (k + 1) % side, (j + 1) * side + k], -1).reshape(-1, 4)
    one = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    tri = (one[None] + (np.arange(count) * 5 * side)[:, None, None]).reshape(-1, 3)
    return pts, tri, coat(pts, out.reshape(-1, 3), .15, np.tile(np.repeat(.35 + .65 * u, side), count), np.repeat(rng.uniform(.3, 1, count), 5 * side)), np.repeat(i, 5 * side)


def held(axes):
    import fight_kit
    return fight_kit.held_axes(axes)


def light(look, rng):
    """What glows in the chest: a lump with veins that reach into the basket round it."""
    c = Clay((-26., -26., 98.), (26., 20., 178.), .8)
    c.egg((0, -2.5, 131), np.array((6.2, 5.2, 8.)) * look.get('heart', 1.), 2)
    for i in range(12):
        g, up = 2 * np.pi * (i + rng.uniform(-.3, .3)) / 12, rng.uniform(-1, 1)
        far = np.array((13.5 * np.cos(g), 9. * np.sin(g) - 1.5, 131 + 16 * up)) if i % 3 else np.array((9 * np.cos(g), 6 * np.sin(g) - 1, 131 + 24 * np.sign(up)))
        c.rope(way([(0, -2.5, 131), (far + (0, -2.5, 131)) / 2 + (0, 0, 3 * up), far], 14, 2.2, i * 3.), np.linspace(1.5, .4, 14), 1.4)
    hx, hy, hz = look.get('head', (0., -4., 168.))
    c.egg((hx, hy - 3.5, hz - 2.), 1.5, 0)
    p, tri, uv = c.skin(.5)
    uv[:, 3] = np.clip(1 - np.linalg.norm(p - (0, -2.5, 131), axis=1) / 26., 0, 1)       # the light is strongest in its middle
    return p, tri, uv


# ---------------------------------------------------------------- what they hold
def plate(top, d, e, rows, bevel=.45, own=0.):
    """Something flat and long: rows of (cm along d, half width to -e, half width to e, half thickness). uv as everywhere."""
    s, left, right, thick = np.array(rows, float).T
    f = np.cross(d, e)
    across = np.array((-1., -.96, -bevel, 0., bevel, .96, 1.))
    high = np.array((0., .30, .96, 1., .96, .30, 0.))
    line = []
    for side in (1., -1.):
        w = np.where(across[None] < 0, left[:, None], right[:, None]) * across[None]
        line.append(top + s[:, None, None] * d + w[..., None] * e + side * (thick[:, None] * high)[..., None] * f)
    n, m = len(s), len(across)
    pts = np.concatenate([line[0].reshape(-1, 3), line[1].reshape(-1, 3)])
    a = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
    one = np.vstack([np.stack([a, a + m, a + m + 1], 1), np.stack([a, a + m + 1, a + 1], 1)])
    tri = [one, one[:, ::-1] + n * m]
    for row in (0, n - 1):  # both ends are shut
        k = row * m + np.arange(m - 1)
        cap = np.vstack([np.stack([k, k + 1, k + 1 + n * m], 1), np.stack([k, k + 1 + n * m, k + n * m], 1)])
        tri.append(cap if row == 0 else cap[:, ::-1])
    tri = np.vstack(tri)
    mid = pts.mean(0)
    if np.einsum('ij,ij->', pts[tri[:, 0]] - mid, np.cross(pts[tri[:, 1]] - mid, pts[tri[:, 2]] - mid)) < 0:
        tri = tri[:, ::-1]
    return pts, tri, coat(pts, sl.normals(pts, tri), 0., 1., own)


def broken_sword(top, d, e, rng, long=118., wide=5.4):
    s = np.concatenate([np.linspace(0, long * .8, 70), np.linspace(long * .805, long, 24)])
    chip = lambda k: 1.5 * np.maximum(0, noise(s / 3.1, 0 * s + k, 0 * s + 3.) - .42) * 2.2  # noqa: E731
    slant = np.clip((s - long * .8) / (long * .2), 0, 1)
    left = np.maximum(wide - .012 * s - chip(1.) - slant * wide * 1.95, -wide * .9)
    right = np.maximum(wide - .012 * s - chip(8.), .3)
    left = np.maximum(left, -right + .15)
    rows = np.stack([s, left, right, .95 - .004 * s], 1)
    return plate(top, d, e, rows, .5)


def signs(x, z, size):
    """Rows of signs, and a ring over them: how much is cut away at a place of the face, 0..1."""
    r = np.hypot(x, z - .62 * size[2])
    ring = np.minimum(np.abs(r - .52 * size[0]), np.abs(r - .30 * size[0]))
    # Each sign is a stem with twigs that leave it at different heights, like an antler; some carry a ring. They stand in columns, with gaps where nothing was said
    wide, high = 13., 18.
    i, j = np.floor(x / wide + .5), np.floor(z / high)
    u, v = x - i * wide, z - (j + .5) * high                          # cm from the middle of the sign

    def own(n):
        return np.mod(np.sin(i * 127.1 + j * 311.7 + size[2] * 1.7 + n * 74.7) * 43758.5453, 1.)

    def line(ax, ay, bx, by):
        t = np.clip(((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2 + 1e-6), 0, 1)
        return np.hypot(u - ax - t * (bx - ax), v - ay - t * (by - ay))
    d = line(0 * u, 0 * u - 6.6, 0 * u, 0 * u + 6.6)
    for n in range(3):
        side, at = np.where(own(n) > .5, 1., -1.), -4. + 3.6 * n + 1.6 * own(n + 5)
        d = np.where(own(n + 9) < .68, np.minimum(d, line(0 * u, at, side * (3. + 1.6 * own(n + 13)), at + 1.2 + 2.6 * own(n + 17))), d)
    d = np.where(own(21) < .22, np.minimum(np.abs(np.hypot(u, v - 3.4) - 2.9), line(0 * u, 0 * u - 6.6, 0 * u, 0 * u + .5)), d)
    said = (z < .30 * size[2]) & (np.abs(i * wide) < .80 * size[0] - 2.5) & (own(30) > .14)
    return np.clip(1.5 - np.where(said, d, np.where(z < .30 * size[2], 9, ring)), 0, 1)


def stone(c, axes, size, rng, cell=1.4, rough=1., cuts=(), marks=True, bite=True):
    """A hewn slab with worn edges in a frame of its own: axes as columns, size: half lengths. cuts: (place, normal) in that frame, beyond which it has broken away.
    bite: something round has been struck out of its side."""
    size = np.array(size, float)
    g = [np.arange(-v - 4 * cell, v + 4 * cell + 1e-6, cell) for v in size]
    x, y, z = np.meshgrid(*g, indexing='ij')
    p = np.stack([x, y, z], -1)
    q = np.abs(p) - size + 1.6
    d = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - 1.6
    for at, n in cuts:
        n = unit(np.array(n, float))
        d = np.maximum(d, (p - at) @ n + 2.2 * noise(x / 7, y / 7, z / 7) + 1.1 * noise(x / 2.6, y / 2.6, z / 2.6))
    d = d + rough * (1.1 * noise(x / 15, y / 15, z / 15) + .5 * noise(x / 4.2, y / 4.2, z / 4.2))
    if bite:
        d = np.maximum(d, -(np.linalg.norm(p - np.array((size[0], .3 * size[1], .55 * size[2])), axis=-1) - .24 * size[2]) * .8)
    if marks:  # rows of signs, and a ring over them, cut a few millimetres deep into both faces
        d = d + np.where(np.abs(np.abs(y) - size[1]) < 2.4, .95 * signs(x, z, size), 0)
    pts, tri = sa.surface(d.astype('f4'), np.array([k[0] for k in g]))
    lo = np.array([k[0] for k in g])
    pts = lo + (pts - lo) * (cell / sa.CELL)
    pts = sa.smooth(pts, tri, 1)
    if np.einsum('ij,ij->', pts[tri[:, 0]], np.cross(pts[tri[:, 1]], pts[tri[:, 2]])) < 0:
        tri = tri[:, ::-1]
    n = sl.normals(pts, tri)
    uv = coat(pts, n, 0., np.clip(1 - .5 * (np.abs(pts[:, 1]) < size[1] - .75) * (np.abs(pts[:, 0]) < size[0] - 3), 0, 1), rng.uniform())
    flip = np.linalg.det(axes) < 0
    return c + pts @ axes.T, tri[:, ::-1] if flip else tri, uv


def haft(points, thick, rng, seed=0., cell=.8, strands=3, room=()):
    """A stick of twisted wood along points. room: places round which there has to be room for more."""
    q = way(points, 40, .5, seed, 14.)
    far = np.vstack([q] + [np.array(k)[None] + v for k in room for v in (-15., 15.)])
    c = Clay(far.min(0) - thick * 2 - 4, far.max(0) + thick * 2 + 4, cell)
    d = np.gradient(q, axis=0)
    side, up = frame(d[len(d) // 2])
    u = np.linspace(0, 1, len(q))
    for i in range(strands):
        g = 2 * np.pi * i / strands + 5. * u
        c.rope(q + .55 * thick * (np.cos(g)[:, None] * side + np.sin(g)[:, None] * up), .72 * thick * (1 + .12 * noise(u * 9, 0 * u + i, 0 * u)), .8)
    return c


def lamp(top, d, e, rng):
    """A crook with a cage of roots at its end: (wood, light, where its middle is)."""
    up = unit(Z - (Z @ d) * d)
    end = top + 74 * d
    mid = end + 9 * d - 13 * up
    more = haft([top - 46 * d, top, top + 40 * d + 1.5 * up, end + 5 * up, end + 8 * d + 5 * up, end + 13 * d - 1 * up], 1.7, rng, 3., room=[mid])
    a, b = frame(up)
    for i in range(8):
        g = 2 * np.pi * i / 8 + rng.uniform(-.1, .1)
        s_ = np.cos(g) * a + np.sin(g) * b
        t = np.linspace(-1, 1, 14)
        more.rope(mid + (9.2 * np.sqrt(np.maximum(1 - (t * .97) ** 2, 0)))[:, None] * s_ + (11.5 * t)[:, None] * up, .85 * rng.uniform(.8, 1.2), .8)
    for t in (-.35, .45):
        g = np.linspace(0, 2 * np.pi, 20)
        more.rope(mid + 9.2 * np.sqrt(1 - t * t) * (np.cos(g)[:, None] * a + np.sin(g)[:, None] * b) + 11.5 * t * up, .7, .8)
    ball = Clay(mid - 9, mid + 9, .7)
    ball.egg(mid, (4.6, 4.6, 6.2), 0)
    core = ball.skin(.8)
    core[2][:, 3] = 1.
    return more.skin(.5), core, mid


# ---------------------------------------------------------------- what holds the skin
def nearest(p, body, share, most=7000, seed=3):
    """Weights over the bones of body_rig.py for points near the engine's figure: from the five nearest points of that one."""
    k = np.random.default_rng(seed).permutation(len(body.pos))[:most]
    q, w = body.pos[k], share[k]
    res = np.zeros((len(p), share.shape[1]))
    for a in range(0, len(p), 2000):
        d = ((p[a:a + 2000, None] - q[None]) ** 2).sum(-1)
        i = np.argpartition(d, 5, axis=1)[:, :5]
        v = 1 / (np.take_along_axis(d, i, 1) + 4.)
        res[a:a + 2000] = (w[i] * v[..., None]).sum(1) / v.sum(1, keepdims=True)
    return res
