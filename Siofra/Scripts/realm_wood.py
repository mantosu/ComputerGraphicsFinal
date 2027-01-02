"""The wood that has grown through Halmere, and the pillars that stand as high as its trees. Needs numpy.

python -E -X utf8 realm_wood.py [name ...]      writes SourceAssets/generated/SM_PropWood*.glb, SM_Leaf*.glb, SM_PropCityPillar*.glb, SM_PropCityGiant*.glb; draws Saved/Realm/<name>.png

Wood and leaves are two meshes that stand in the same place: a foot stops at SM_Prop*, not at a leaf. Wood has the uv of rp.limb() for M_Root (metres along, metres round),
leaves have those of M_Leaf: 0 to 1 from stalk to tip, and a number of their own.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import court_mesh as ct  # noqa: E402
import realm_city as rc  # noqa: E402
import realm_props as rp  # noqa: E402

noise = rp.noise


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- wood
def leaves(clumps, count, size, rng, flat=.55):
    """Leaves round every clump (x, y, z, radius): on some twenty sprays that reach out unevenly, with air between them; a round clump looks like a clipped hedge."""
    clumps = np.array(clumps, float)
    n = len(clumps) * count
    c = np.repeat(clumps, count, 0)
    many = 20
    spray = unit(rng.normal(0, 1, (len(clumps), many, 3))) * (rng.uniform(.25, 1.35, (len(clumps), many, 1)))
    spray[..., 2] = np.where(spray[..., 2] < -.2, -.6 * spray[..., 2], spray[..., 2])        # hardly any below
    k = np.minimum((rng.random(n) ** 1.3 * many).astype(int), many - 1)                     # some of them thick, some thin
    q = spray[np.repeat(np.arange(len(clumps)), count), k] * rng.uniform(.55, 1.05, (n, 1)) + rng.normal(0, 1, (n, 3)) * (.17, .17, .13)
    at = c[:, :3] + q * (1, 1, flat) * c[:, 3:4]
    d = unit(q)
    out = unit(d * (1, 1, .8) + (0, 0, .5) + rng.normal(0, .55, (n, 3)))
    along = unit(np.cross(out, rng.normal(0, 1, (n, 3))))
    along = unit(along - (0, 0, .35))
    side = unit(np.cross(out, along))
    s = (size * rng.uniform(.65, 1.25, n))[:, None]
    p = np.stack([at, at + (along * .40 + side * .21 + out * .08) * s, at + along * s - out * .12 * s, at + (along * .40 - side * .21 + out * .08) * s], 1).reshape(-1, 3)
    j = 4 * np.arange(n)[:, None]
    tri = np.stack([j + (0, 2, 1), j + (0, 3, 2)], 1).reshape(-1, 3)
    own = np.repeat(np.repeat(rng.random(len(clumps)), count) * .5 + .5 * rng.random(n), 4)
    return p, tri, np.stack([np.tile((.05, .55, 1., .55), n), own], 1)


def bough(start, way, long, thick, rng, seed, up=.25, wild=.10, count=22, around=12):
    """One bough that bends towards the light; returns it and its line."""
    way = unit(np.array(way, float))
    t = np.linspace(0, 1, count)
    line = np.array(start, float) + np.outer(t, way) * long + np.outer(t ** 2, (0, 0, 1)) * up * long
    for k in range(3):
        line[:, k] += wild * long * (noise(t * 2.6 + seed * 1.7, 0 * t + 7. * k, 0 * t + seed) - noise(np.array(seed * 1.7), np.array(7. * k), np.array(float(seed)))) * np.minimum(t * 3, 1)
    return rp.limb(line, np.interp(t, (0, .1, 1), (thick * 1.25, thick, thick * .28)), seed, around, .13), line


def small(seed, tall=1100., bare=False):
    """A tree of some ten metres: a thin crooked trunk, boughs that spread flat, and its leaves in clouds one above the other."""
    rng = np.random.default_rng(seed)
    wood, clumps = [], []
    thick = tall / 46.
    lean = rng.normal(0, .16, 2)
    trunk, line = bough((0, 0, -70), (*lean, 1), tall * .74, thick, rng, seed, .0, .09, 40, 16)
    wood.append(trunk)
    for k in range(5):                                                                     # its roots hold on to whatever it stands on
        g = 2 * np.pi * (k + rng.uniform(-.3, .3)) / 5
        o = np.array((np.cos(g), np.sin(g), 0))
        wood.append(rp.root([(0, 0, 34), o * thick * 2.4 + (0, 0, 6), o * thick * rng.uniform(5, 8) - (0, 0, 40)], (thick * .75, thick * .5, thick * .15), seed + k, 18, .2, around=9))
    n = 9
    for k in range(n):
        u = .42 + .58 * k / (n - 1)
        i = int(u * 39)
        g = 2.4 * k + rng.uniform(-.4, .4)
        long = tall * (.40 - .22 * u) * rng.uniform(.85, 1.25)
        b, lb = bough(line[i], (np.cos(g), np.sin(g), .35 + .9 * u ** 3), long, thick * (.62 - .30 * u), rng, seed * 3 + k, .20, .14)
        wood.append(b)
        clumps.append((*lb[-1], tall * rng.uniform(.085, .125)))
        for m in range(3):
            j = int(rng.uniform(.4, .85) * 21)
            h = g + (1 if m % 2 else -1) * rng.uniform(.5, 1.1)
            t, lt = bough(lb[j], (np.cos(h), np.sin(h), .35), long * rng.uniform(.35, .6), thick * .2, rng, seed * 7 + 3 * k + m, .15, .12, 12, 7)
            wood.append(t)
            clumps.append((*lt[-1], tall * rng.uniform(.065, .105)))
    clumps.append((*(line[-1] + (0, 0, 30)), tall * .11))
    return rp.merge(wood), None if bare else leaves(clumps, 2100, tall / 76., rng, .62)


def giant(seed, tall=6600., r=215., snapped=False):
    """A trunk as wide as a house and as high as the hall of stars, standing on roots like walls; its boughs begin far above whoever walks there."""
    rng = np.random.default_rng(seed)
    around = 230
    z = np.concatenate([np.linspace(-320, 620, 120), np.linspace(620, tall, int(tall / 17))[1:]])
    a = np.linspace(0, 2 * np.pi, around + 1)
    u = np.clip(z / tall, 0, 1)
    ribs = 6 + seed % 2
    at = 2 * np.pi * (np.arange(ribs) + rng.uniform(-.28, .28, ribs)) / ribs
    ridge = sum(np.exp(-((np.mod(a - g + np.pi, 2 * np.pi) - np.pi) / rng.uniform(.17, .27)) ** 2) for g in at)
    low = np.maximum(z, 0)
    c, s, zz = np.cos(a)[None], np.sin(a)[None], z[:, None]
    base = r * (1 - .50 * u ** .85) * (1 if snapped else 1 - .72 * rp.step(.80, 1., u))
    rr = base[:, None] * (1 + (1.35 * np.exp(-low / 190.) + .42 * np.exp(-low / 760.))[:, None] * (.10 + ridge[None]) + .05 * ridge[None])
    plate = lambda f, h, k: 1 - 2.3 * np.abs(noise(c * f + seed + .25 * noise(c * 2, s * 2, zz / 300. + k), s * f + k, zz / h))  # noqa: E731
    rr = rr + 15 * plate(2.6, 640., 3.) + 8.5 * plate(6.5, 330., 9.) + 3.2 * plate(15., 150., 17.)
    wave = lambda k: 210. * (noise(z / 2600. + k + seed, 0 * z, 0 * z) - noise(np.array(k + float(seed)), np.array(0.), np.array(0.))) * rp.step(0., 2600., low)  # noqa: E731
    mid = np.stack([wave(.3), wave(5.3), z], 1)
    if snapped:                                                                            # splintered, not cut
        end = tall - 520 * np.clip(noise(c * 5 + 3, s * 5, 0 * c)[0] + .4, 0, 1) - 180 * np.abs(noise(c * 17, s * 17, 0 * c)[0])
        over = np.maximum(zz - end[None], 0)
        zz = np.minimum(zz, end[None])
        rr = rr * (1 - np.clip(over / 260., 0, 1) * .96)
        zz = zz - 260 * np.clip(over / 260., 0, 1) ** .7
    else:
        rr[-1] *= .04
        zz = zz + 0 * rr
    p = np.stack([rr * c + mid[:, :1], rr * s + mid[:, 1:2], zz], -1)
    p[:, -1] = p[:, 0]
    p = p.reshape(-1, 3)
    tri = ct.quads(len(z), around + 1)[:, ::-1]
    e = p[tri]
    area = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1)
    tri = ct.facing(p, tri, e.mean(1) * (1, 1, 0))[area > .05]
    wood = [(p, tri, np.stack([np.repeat(z, around + 1) / 100, np.tile(a, len(z)) * r / 100], 1))]
    for k, g in enumerate(np.concatenate([at, at + np.pi / ribs])):                         # roots, from the ridges and between them
        o, side = np.array((np.cos(g), np.sin(g), 0)), np.array((-np.sin(g), np.cos(g), 0))
        far, off = rng.uniform(2.6, 4.6) * r, rng.normal(0, .5) * r
        big = r * (.30 if k < ribs else .17)
        wood.append(rp.root([o * r * .9 + (0, 0, 130), o * r * 1.7 + (0, 0, 34), o * (r + far) * .62 + side * off * .5 + (0, 0, -4), o * (r + far) + side * off - (0, 0, 95)], (big * 1.2, big, big * .6, big * .2), seed + k, 46, .30, around=16))
    clumps = []
    number = 5 if snapped else 15
    for k in range(number):
        h = tall * ((.40 + .40 * k / number) if snapped else (.46 + .53 * (k / (number - 1)) ** .8))
        i = int(np.searchsorted(z, h).clip(0, len(z) - 1))
        g = 2.4 * k + rng.uniform(-.5, .5)
        dead = snapped or k < 3
        long = rng.uniform(420, 800) if dead else rng.uniform(1150, 1900) * (1 - .35 * (h / tall - .5))
        b, lb = bough((*mid[i, :2], h), (np.cos(g), np.sin(g), .30 + .5 * (h / tall) ** 4), long, r * (.15 if dead else .23), rng, seed * 5 + k, .14, .12, 34, 14)
        wood.append(b)
        for m in range(2 if dead else 8):
            j = int(rng.uniform(.38, .95) * 33)
            q = g + (1 if m % 2 else -1) * rng.uniform(.5, 1.2)
            t, lt = bough(lb[j], (np.cos(q), np.sin(q), .3), long * rng.uniform(.22, .42), r * .06, rng, seed * 11 + 7 * k + m, .15, .13, 14, 8)
            wood.append(t)
            if not dead:
                clumps.append((*lt[-1], rng.uniform(190, 330)))
        if not dead:
            clumps.append((*lb[-1], rng.uniform(240, 360)))
    return rp.merge(wood), leaves(clumps, 1100, 44., rng, .58) if clumps else None


# ---------------------------------------------------------------- stone as high as the trees
def pillar(seed, tall, r, stalks, top=None, course=182.):
    """A pillar like a sheaf of reeds, laid in courses of large stones, each a stone of its own. top: it has broken off there, and one sees into its core."""
    rng = np.random.default_rng(seed)
    around = int(np.clip(2 * np.pi * r / 7.5, 120, 380))
    a = np.linspace(0, 2 * np.pi, around + 1)
    inner = np.array((0., .008, .02, .05, .15, .30, .5, .70, .85, .95, .98, .992))
    z = np.append((np.arange(-2, int(tall / course))[:, None] + inner).ravel() * course, tall)
    u = np.clip(z / tall, 0, 1)
    many = max(6, int(round(2 * np.pi * r / 175.)))
    row = np.floor(z / course + 1e-6).astype(int)
    shift = np.where(row % 2, .5, 0.) + .12 * np.sin(row * 2.7)
    k = np.mod(a[None] / (2 * np.pi) * many + shift[:, None], many)
    stone = np.floor(k).astype(int)
    gap = np.minimum(k - stone, 1 - (k - stone)) * 2 * np.pi * r / many
    flat = np.minimum(np.mod(z, course), course - np.mod(z, course))
    cup = np.clip((u - .87) / .13, 0, 1)
    shape = 1 + .20 * np.exp(-np.maximum(z, 0) / (.8 * r)) - .11 * np.sin(np.pi * u) + .62 * cup ** 2.2
    for at, much in ((.055, .07), (.068, .05), (.825, .08), (.842, .05), (.856, .08)):
        shape = shape + much * np.exp(-(((z - at * tall) / (.085 * r)) ** 2))
    bound = 1 - np.abs(np.cos(stalks / 2 * a)) ** .55
    leaf = 1 - np.abs(np.cos(stalks * a)) ** .8
    rr = r * shape[:, None] * (1 - .17 * bound[None] * (1 - cup[:, None]) * (u > .045)[:, None] - .13 * cup[:, None] * leaf[None])
    c, s, zz = np.cos(a)[None], np.sin(a)[None], z[:, None]
    # Every stone sits a little deeper or further out than the next, some have lost their face, and water has rounded their edges
    lot = np.random.default_rng(seed + 1).random((row.max() - row.min() + 1, many))
    own = lot[(row - row.min())[:, None], stone]
    rr = rr + (own - .5) * 5. - np.where(own > .955, 22., 0.) * np.minimum(gap / 9., 1) * np.minimum(flat[:, None] / 9., 1)
    rr = rr - 5.5 * np.exp(-(flat[:, None] / 2.6) ** 2) - 5. * np.exp(-(gap / 3.4) ** 2)
    rr = rr + 7. * np.minimum(noise(c * r / 95. + seed, s * r / 95., zz / 95.) + .12, 0) * 2.4 + 1.5 * noise(c * r / 22., s * r / 22. + seed, zz / 22.)
    zz = zz + 0 * rr
    if top is not None:
        g = rng.uniform(0, 2 * np.pi)
        end = top + .70 * r * np.cos(a - g) + .55 * r * noise(np.cos(a) * 2.2 + seed, np.sin(a) * 2.2, 0 * a) + .5 * r * noise(np.cos(a) * 7 + seed, np.sin(a) * 7, 0 * a)
        end[-1] = end[0]
        over = np.clip((zz - end[None]) / (1.1 * r), 0, 1)
        rr = rr * (1 - .985 * over)
        zz = np.minimum(zz, end[None]) + np.minimum(over * 5, 1) * (.30 * r * noise(rr * c / 60., rr * s / 60., 0 * rr + seed) - .28 * r * over)
    p = np.stack([rr * c, rr * s, zz], -1)
    p[:, -1] = p[:, 0]
    p = p.reshape(-1, 3)
    tri = ct.quads(len(z), around + 1)[:, ::-1]
    e = p[tri]
    area = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1)
    tri = ct.facing(p, tri, e.mean(1) * (1, 1, 0) + (0, 0, 30. if top is not None else 0.))[area > .02]
    low = tri.min(1)                                                                       # the corner nearest its foot tells whose triangle it is
    of = (row[low // (around + 1)] - row.min()) * many + stone[low // (around + 1), np.minimum(low % (around + 1), around - 1)]
    span = int(of.max()) + 1
    both, new = np.unique(tri.astype(np.int64) * span + of[:, None], return_inverse=True)
    q = p[both // span]
    body = (q, new.reshape(tri.shape), np.stack([-.05 - .9 * ((both % span) * .618 % 1), q[:, 2] / 100], 1))
    foot = rc.Pile(seed + 3)
    for level, half in enumerate((1.62 * r, 1.36 * r)):                                     # it stands on two steps
        n = max(2, int(round(2 * half / 190.)))
        w = 2 * half / n
        for i in range(n):
            for j in range(n):
                if min(i, j) == 0 or max(i, j) == n - 1:
                    foot.add((w - 1.5, w - 1.5, 78), ((i + .5) * w - half, (j + .5) * w - half, -30 + 56 * level))
    return rp.merge([body, foot.mesh()])


SMALL, GIANT = dict(D=(11, 1150.), E=(23, 860.), F=(37, 1420.)), dict(A=(3, 6600., 215.), B=(8, 5600., 170.), C=(14, 3300., 200., True))


def _tree(name, part):
    k = name[-1]
    return (small(*SMALL[k]) if k in SMALL else giant(*GIANT[k]))[part]


MESHES = {'SM_PropWood' + k: (lambda k=k: _tree(k, 0)) for k in (*GIANT, *SMALL)}
MESHES.update({'SM_Leaf' + k: (lambda k=k: _tree(k, 1)) for k in ('A', 'B', *SMALL)})
MESHES.update(SM_PropCityPillarA=lambda: pillar(2, 3300., 168., 7), SM_PropCityPillarB=lambda: pillar(5, 3300., 168., 7, 1850.), SM_PropCityPillarC=lambda: pillar(9, 3300., 160., 7, 880.),
              SM_PropCityGiantA=lambda: pillar(4, 6100., 390., 11, None, 236.), SM_PropCityGiantB=lambda: pillar(12, 6100., 390., 11, 3700., 236.))


def make(name):
    rp.MESHES.update(MESHES)
    return rp.make(name)


if __name__ == '__main__':
    words = sys.argv[1:]
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(make, [n for n in MESHES if not words or any(w in n for w in words)]):
            print(line, flush=True)
