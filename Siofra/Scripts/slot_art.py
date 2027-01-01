"""The four places at the bottom left and what lies in them. Nothing is drawn with lines here: the things are the models of the game itself (the visitor's sword, the piece of
antler that lies at the end of the side ways) and a flask turned for this, photographed on dark slate under one lamp. Needs numpy.

python -E -P -X utf8 slot_art.py     writes SourceAssets/generated/screen/T_SlotA-D, T_Vial, T_Sword, T_Splinter .tga, and Saved/Journey/show/slots.png to look at
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cg_mesh as cm  # noqa: E402
import cleaver_mesh as cv  # noqa: E402
import fighter_rig as fr  # noqa: E402
import realm_props as rp  # noqa: E402
import screen_art as sa  # noqa: E402
import stag_look as sl  # noqa: E402
import visitor_rig as vr  # noqa: E402

noise, step = cm.noise, sa.step
W, H, FINE = 132, 154, 6                       # of a picture, and how many times finer it is taken. Twice as large as on a screen of 1080 lines and no more: there are no smaller copies of them, and edges would look like saws
SIZE = W / 192                                 # the scales below are for a picture 192 wide
LAMP = np.array((-.56, .62, .55)) / np.linalg.norm((-.56, .62, .55))
STEEL, BRONZE, LEATHER, BONE, GLASS, CORD, STAR = range(7)


def turn(x=0., y=0., z=0.):
    """Degrees about the axes of the picture: x to the right, y up, z towards who looks."""
    a, b, c = np.radians((x, y, z))
    rx = np.array(((1, 0, 0), (0, np.cos(a), -np.sin(a)), (0, np.sin(a), np.cos(a))))
    ry = np.array(((np.cos(b), 0, np.sin(b)), (0, 1, 0), (-np.sin(b), 0, np.cos(b))))
    rz = np.array(((np.cos(c), -np.sin(c), 0), (np.sin(c), np.cos(c), 0), (0, 0, 1)))
    return rz @ ry @ rx


class Photo:
    """What the lens sees at every point of the picture: how near, which way it looks, what it is, and where on the thing that is."""

    def __init__(self, parts, pose, scale, middle=(0., 0.)):
        """parts: (points, triangles, uv, kind); scale: points of the finished picture for one cm; middle: what lies in the middle of the picture, in cm, after turning."""
        w, h, k = W * FINE, H * FINE, scale * SIZE * FINE
        self.near, self.n = np.full((h, w), -1e9), np.zeros((h, w, 3))
        self.p, self.uv, self.kind = np.zeros((h, w, 3)), np.zeros((h, w, 2)), np.full((h, w), -1)
        for p, t, uv, kind in parts:
            p, t = np.asarray(p, float), np.asarray(t, int)
            n = sl.normals(p, t) @ pose.T
            q = p @ pose.T
            x, y = (q[:, 0] - middle[0]) * k + w / 2, h / 2 - (q[:, 1] - middle[1]) * k
            c = np.stack([x, y], 1)[t]
            long = np.max([np.linalg.norm(c[:, i] - c[:, i - 1], axis=1) for i in range(3)], axis=0)
            cut = np.clip(np.ceil(long / .7).astype(int), 1, 400)
            for m in np.unique(cut):
                i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1), indexing='ij')
                ok = i + j <= m
                bary = np.stack([i[ok], j[ok], m - i[ok] - j[ok]], 1) / m
                each = t[cut == m]
                for s in range(0, len(each), 4000):
                    tri = each[s:s + 4000]

                    def at(v):
                        return np.einsum('bk,tkd->tbd', bary, v[tri]).reshape(-1, v.shape[1])
                    all_ = at(np.column_stack([x, y, q[:, 2], n, p, uv]))
                    u, v = all_[:, 0].astype(int), all_[:, 1].astype(int)
                    inside = (u >= 0) & (u < w) & (v >= 0) & (v < h)
                    all_, u, v = all_[inside], u[inside], v[inside]
                    far = np.argsort(all_[:, 2], kind='stable')
                    all_, u, v = all_[far], u[far], v[far]
                    ahead = all_[:, 2] > self.near[v, u]
                    all_, u, v = all_[ahead], u[ahead], v[ahead]
                    self.near[v, u], self.n[v, u], self.p[v, u], self.uv[v, u], self.kind[v, u] = all_[:, 2], all_[:, 3:6], all_[:, 6:9], all_[:, 9:11], kind
        self.n /= np.maximum(np.linalg.norm(self.n, axis=-1, keepdims=True), 1e-9)
        self.n = np.where(self.n[..., 2:] < 0, -self.n, self.n)
        self.on = self.kind >= 0
        self.k = k

    def bump(self, high, much):
        """Roughness as a height over the picture."""
        gy, gx = np.gradient(high * much)
        gx, gy = (np.clip(g, -.9, .9) for g in (gx, gy))
        n = self.n + np.stack([-gx, gy, 0 * gx], -1)
        self.n = np.where(self.on[..., None], n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9), self.n)

    def shade(self):
        """(how much of the lamp comes there, how open it is)"""
        z = np.where(self.on, self.near, -1e4)
        lit = np.ones(z.shape)
        for cm_ in (.12, .25, .45, .8, 1.3, 2., 3.):
            d = cm_ * self.k
            dx, dy = int(round(LAMP[0] * d)), int(round(-LAMP[1] * d))
            there = np.full(z.shape, -1e4)
            h, w = z.shape
            ys, xs = slice(max(0, -dy), min(h, h - dy)), slice(max(0, -dx), min(w, w - dx))
            there[ys, xs] = z[slice(ys.start + dy, ys.stop + dy), slice(xs.start + dx, xs.stop + dx)]
            lit = np.minimum(lit, 1 - .85 * step(.05, .45, there - (z + LAMP[2] * cm_)))
        lit = blur(lit, 2)
        open_ = np.ones(z.shape)
        for r in (4, 10, 24):
            some = blur(self.on.astype(float), r)
            mean = blur(np.where(self.on, self.near, 0.), r) / np.maximum(some, 1e-3)
            open_ *= 1 - np.clip((mean - self.near) / (r / self.k) * .9, 0, .55)
        return lit, open_

    def done(self, rgb):
        """Down to the size of the picture, not linear any more."""
        a = self.on.astype(float)
        pre = np.concatenate([rgb * a[..., None], a[..., None]], -1).reshape(H, FINE, W, FINE, 4).mean((1, 3))
        rgb, a = pre[..., :3] / np.maximum(pre[..., 3:], 1e-4), pre[..., 3]
        return np.clip(rgb, 0, 1) ** (1 / 2.2), a


def blur(v, r):
    """Mean over a square, twice."""
    r = int(r)
    for _ in range(2):
        for axis in (0, 1):
            pad = [(0, 0)] * 2
            pad[axis] = (r + 1, r)
            c = np.cumsum(np.pad(v, pad, mode='edge'), axis=axis)
            n = v.shape[axis]
            v = (np.take(c, np.arange(2 * r + 1, n + 2 * r + 1), axis) - np.take(c, np.arange(n), axis)) / (2 * r + 1)
    return v


def many(p, size, seed=0., rounds=4):
    """Noise of several sizes, about -1..1."""
    res = 0.
    for i in range(rounds):
        f = 2.1 ** i / size
        res = res + noise(p[..., 0] * f + seed, p[..., 1] * f + 3.7 * i, p[..., 2] * f - seed) * .56 ** i
    return res


def gloss(n, sharp, at=LAMP):
    half = at + np.array((0, 0, 1.))
    half /= np.linalg.norm(half)
    return np.clip(n @ half, 0, 1) ** sharp


def room(n, rough):
    """What a polished thing mirrors: a dark cave with a pale slit of sky above on the left, and a little fire low on the right."""
    r = 2 * n[..., 2:] * n - np.array((0, 0, 1.))
    sky = step(.35 - rough, .75 + rough, r @ LAMP) * .95 + .16 * step(-.5, .9, r[..., 1])
    fire = step(.45 - rough, .95 + rough, r @ np.array((.80, -.52, .30)))
    return .035 + sky[..., None] * np.array((.62, .72, .86)) + fire[..., None] * np.array((.30, .15, .06))


def paint(photo):
    """Colour of everything but the glass."""
    p, uv, kind = photo.p, photo.uv, photo.kind
    coarse, fine = many(p, 3.2, 5.), many(p, .55, 11.)
    high = np.zeros(kind.shape)
    high += (kind == BONE) * (.9 * many(p * np.array((1., 1., .22)), .42, 3.) + .5 * coarse)              # furrows run along it
    high += (kind == BRONZE) * (.7 * fine + .5 * coarse) + (kind == LEATHER) * .8 * fine + (kind == STEEL) * .10 * fine + (kind == CORD) * .6 * fine
    photo.bump(high, 1.5)
    n = photo.n
    lit, open_ = photo.shade()
    lamp = np.clip(n @ LAMP, 0, 1) * lit
    soft = (.5 + .5 * n[..., 1]) * open_
    light = lamp[..., None] * np.array((1.55, 1.50, 1.40)) + soft[..., None] * np.array((.10, .13, .19))
    res = np.zeros(p.shape)

    def lay(which, base, shine):
        on = kind == which
        res[on] = (np.broadcast_to(base, p.shape) * light + shine)[on]
    # Steel: old, ground many times; along the edges bright, in the fuller brown
    across, along = np.abs(uv[..., 0]), uv[..., 1]
    drawn = noise(uv[..., 0] * 26, uv[..., 1] * 3.2, 4.)
    flow = noise(uv[..., 0] * 1.3 + 7, along * 7., 2.) + .5 * noise(uv[..., 0] * 4., along * 23., 6.)      # rust creeps along the fuller, more of it towards the hilt
    stain = np.clip(.75 * step(.50, .18, across) * step(.95, .1, along) + .45 * flow - .10, 0, .9)
    edge = step(.80, .97, across + .05 * fine)
    steel = np.array((.17, .18, .19)) * (1 + .25 * drawn)[..., None] * (1 - stain[..., None]) + np.array((.105, .066, .040)) * stain[..., None]
    mirror = room(n + .06 * np.stack([drawn, drawn, 0 * drawn], -1), .22) * ((.60 - .50 * stain) * (.35 + .65 * lit) * open_)[..., None]
    lay(STEEL, steel, mirror + (edge * lit * .30)[..., None])
    # Bronze: dark, green in the hollows, bare where hands go
    worn = step(-.2, .8, coarse + .4 * fine) * open_
    bronze = np.array((.080, .062, .036)) * (1 - worn[..., None]) + np.array((.27, .17, .075)) * worn[..., None]
    green = step(.25, .9, -coarse + .3 * fine)[..., None] * .55
    bronze = bronze * (1 - green) + np.array((.050, .085, .068)) * green
    lay(BRONZE, bronze, room(n, .30) * np.array((.85, .60, .34)) * (.34 * worn * lit)[..., None])
    lay(LEATHER, np.array((.085, .050, .031)) * (1 + .5 * fine)[..., None], (.055 * gloss(n, 14) * lit)[..., None] * np.array((1., .85, .7)))
    bright = step(.62, .93, uv[..., 0])[..., None]                                              # the stone of the Wakecleaver, ground along its edge
    stone = np.array((.040, .050, .070)) * (1 + .6 * coarse + .3 * fine)[..., None] * (1 - bright) + np.array((.26, .29, .32)) * bright
    lay(STAR, stone, room(n, .30) * ((.10 + .45 * bright[..., 0]) * (.35 + .65 * lit) * open_)[..., None])
    lay(CORD,np.array((.125, .090, .056)) * (1 + .5 * fine)[..., None], 0.)
    # Antler: grey brown in the furrows, pale where it is rubbed, darker towards the broken end
    pale = step(-.55, .75, high + .5 * (open_ - .7))
    bone = np.array((.135, .098, .066)) * (1 - pale[..., None]) + np.array((.50, .425, .315)) * pale[..., None]
    lay(BONE, bone, (.045 * gloss(n, 18) * lit)[..., None] * np.ones(3))
    return res, lit, open_


# ---------------------------------------------------------------- the things
def sword():
    """The visitor's own, as it is in their hand; the blade is shorter and wider here, or it would be a hair at this size."""
    d, e = np.array((0., 1., 0.)), np.array((1., 0., 0.))
    f = np.cross(d, e)
    parts = []
    for i, k in enumerate(vr.grip(np.zeros(3), d, f, e, 6.)):
        parts.append((k[0], k[1], k[2], LEATHER if i == 1 else BRONZE))
    parts.append((*fr.blade(np.zeros(3), d, e, long=56., wide=3.5, thick=.66), STEEL))
    photo = Photo(parts, turn(z=-34.) @ turn(y=26.) @ turn(x=-10.), 2.85, (8.6, 12.6))
    rgb, _, _ = paint(photo)
    return photo.done(rgb)


def cleaver():
    """The Wakecleaver, shorter and wider than it is, like the sword."""
    d, e = np.array((0., 1., 0.)), np.array((1., 0., 0.))
    f, size = np.cross(d, e), .54
    parts = [(k[0], k[1], k[2], LEATHER if i == 1 else BRONZE) for i, k in enumerate(vr.grip(np.zeros(3), d, f, e, 6.))]
    parts += [(*cv.blade(np.zeros(3), d, e, size, 2.3), STAR), (*cv.collar(np.zeros(3), d, e, 1.), STAR)]
    photo = Photo(parts, turn(z=-34.) @ turn(y=20.) @ turn(x=-8.), 2.75, (9.6, 13.6))
    rgb, lit, open_ = paint(photo)
    x, y = photo.uv[..., 0], photo.uv[..., 1]
    vein = np.exp(-((x + .14) / .05) ** 2) * step(.03, .12, y) * step(1., .8, y)
    grains = np.random.default_rng(5).random(photo.kind.shape)
    stars = blur((grains > .9991).astype(float), 2) * 14 * (x < .5)
    glow = np.where(photo.kind == STAR, np.clip(vein + stars, 0, 1), 0.)[..., None]
    return photo.done(rgb * (1 - .6 * glow) + glow * np.array((.07, .36, .52)))


def splinter():
    p, t, uv = rp.shard()
    photo = Photo([(p, t, uv, BONE)], turn(z=-16.) @ turn(y=20.) @ turn(x=-82.), 5.0, (1.5, 1.5))
    rgb, lit, open_ = paint(photo)
    # What it has drunk from the river sits deep in the broken end and in one crack: no halo round it
    along = photo.p * np.array((1., 1., .16))
    veins = np.exp(-((many(along, 1.25, 9., 2) - .05) / .07) ** 2) * step(6., -15., photo.p[..., 2])
    glow = np.clip(veins + .30 * step(-13., -17.5, photo.p[..., 2]), 0, 1)[..., None]
    foot = step(-17.2, -11., photo.p[..., 2])[..., None]                                       # where it broke off it is dark
    return photo.done(rgb * (.45 + .55 * foot) * (1 - .7 * glow) + glow * np.array((.030, .15, .20)))


def turned(rows, bend=0., around=72, kind=GLASS, fine=6):
    """Something round out of (height, radius) rows, upright along y, not quite straight."""
    y, r = np.array(rows, float).T
    k = np.linspace(0, len(y) - 1, (len(y) - 1) * fine + 1)
    line = sa.curve(np.stack([y, r], 1), fine)
    y, r = line[:, 0], np.maximum(line[:, 1], 0.)
    a = np.linspace(0, 2 * np.pi, around + 1)
    lump = 1 + .022 * noise(np.cos(a)[None] * 1.4 + 3, np.sin(a)[None] * 1.4, y[:, None] * .28)
    p = np.stack([r[:, None] * np.cos(a) * lump + bend * np.sin(y / 5.)[:, None], y[:, None] + 0 * a, r[:, None] * np.sin(a) * lump], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(y) - 1), np.arange(around), indexing='ij')
    q = (i * (around + 1) + j).ravel()
    t = np.vstack([np.stack([q, q + around + 1, q + 1], 1), np.stack([q + 1, q + around + 1, q + around + 2], 1)])
    return p, t, np.column_stack([p[:, 1], p[:, 0]]), kind


def cord(points, thick, seed):
    q = sa.curve(points, 14)
    p, t, uv = vr.tube(q, np.full(len(q), thick), np.full(len(q), thick), np.array((.13, .21, 1.)), 0, 10, 2.)
    return p, t, uv, CORD


FLASK = ((0., 0.), (.15, 2.2), (.7, 3.7), (2.4, 5.0), (4.8, 5.6), (7.4, 5.2), (9.8, 3.7), (11.4, 2.25), (12.8, 1.75), (14.6, 1.72), (15.2, 2.15), (15.7, 2.2), (15.9, 1.6))


def flask():
    """Blown by somebody who had no good fire: thick glass, green and dull, hung in a net of cord and stopped with the tip of an antler."""
    y, r = np.array(FLASK).T

    def skin(h, a, off=.16):
        w = np.interp(h, y, r) + off
        return w * np.cos(a), h, w * np.sin(a)
    parts = [turned(FLASK, .10)]
    for k in range(7):                                                                      # the net: every cord goes round slantwise, there and back
        for hand in (-1, 1):
            a0 = 2 * np.pi * (k + .15 * hand) / 7
            parts.append(cord([skin(h, a0 + hand * 1.15 * (1 - h / 11.6)) for h in np.linspace(1.0, 11.6, 9)], .17, k))
    for h in (11.5, 11.95, 12.4, 12.8):
        parts.append(cord([skin(h + .10 * np.sin(3 * a + h), a, .15) for a in np.linspace(0, 2 * np.pi, 22)], .25, h))
    parts.append(cord([skin(12.6, 1.0, .4), (2.6, 11.4, 1.9), (3.4, 9.7, 3.4), (3.3, 8.3, 4.4)], .19, 1))    # its loose end
    p, t, uv = rp.root([(0, 0, 0), (.1, .1, 3.), (.5, -.1, 5.4), (1.5, .1, 7.6)], (1.5, 1.45, 1.1, .32), 4., 40, .12, around=20, ridge=.09)
    parts.append((np.stack([p[:, 0], p[:, 2] + 14.4, -p[:, 1]], 1), t, uv, BONE))
    return parts


def vial():
    photo = Photo(flask(), turn(z=-7.) @ turn(x=9.), 8.6, (.4, 10.6))
    glass = photo.kind == GLASS
    smooth = photo.n.copy()
    rgb, lit, open_ = paint(photo)
    p, n = photo.p, smooth
    n = n + .05 * np.stack([many(p, 1.7, 2.), many(p, 1.7, 6.), 0 * lit], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    face = np.clip(n[..., 2], 0, 1)
    dull = step(-.3, .9, many(p, 1.5, 8.))
    # The water in it stands level however the flask hangs; the light sinks to the bottom like mud
    level = p[..., 1] - 7.2 + .16 * p[..., 0]
    full = step(.12, -.12, level)
    cloud = many(p * np.array((1., .6, 1.)), 2.6, 14.)
    sunk = np.exp(-((p[..., 1] - 2.7) / 3.0) ** 2) * (.45 + .55 * face)
    inside = np.array((.010, .022, .021)) * (1 - full[..., None]) + full[..., None] * (np.array((.006, .030, .044)) + (sunk * (.75 + .65 * cloud))[..., None] * np.array((.035, .19, .27)))
    inside = inside * (.30 + .70 * face)[..., None]
    wall = (1 - face) ** 2.2
    body = inside * (1 - .75 * wall[..., None]) + wall[..., None] * np.array((.030, .052, .044)) * (.4 + 1.2 * np.clip(n @ LAMP, 0, 1))[..., None]
    body = body + np.exp(-(level / .10) ** 2)[..., None] * np.array((.05, .11, .12)) * face[..., None]
    grime = (dull * (.25 + .75 * step(6., 0., p[..., 1])))[..., None]
    body = body * (1 - .45 * grime) + grime * np.array((.040, .036, .028)) * (np.clip(n @ LAMP, 0, 1) * lit)[..., None]
    body = body + room(n, .10) * (.05 + .42 * (1 - face) ** 3)[..., None] * (lit * (1 - .6 * dull))[..., None] + (.55 * gloss(n, 260) * lit * (1 - .5 * dull))[..., None] * np.array((.9, .97, 1.))
    rgb = np.where(glass[..., None], body * (.35 + .65 * open_)[..., None], rgb)
    return photo.done(rgb)


def slate(seed):
    """A place: a slab of dark slate broken by hand, no two alike, thin at its edges as if rubbed onto the picture; only its upper edge catches some light."""
    x, y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, ((np.arange(H) + .5) * 2 - H) / W)
    hx, hy = .90, H / W - .10
    q = np.stack([x, y, 0 * x + seed * 3.1], -1)
    chips = np.clip(many(q, .16, seed, 2) - .35, 0, 1)                                           # mostly straight, with a piece broken out here and there
    broken = .016 * many(q, .9, seed + 6., 2) + .13 * chips + .005 * many(q, .05, seed + 4., 2)
    d = np.maximum(np.abs(x) - hx, np.abs(y) - hy) + broken
    corner = (np.abs(x) - hx) + (np.abs(y) - hy) + .05 + .10 * noise(np.sign(x) * 3.3 + seed, np.sign(y) * 5.1, seed) + 1.6 * broken   # each corner is worn in its own way
    d = np.maximum(d, corner * .7)
    leaf = many(q * np.array((.8, 1.1, 1.)), .55, seed + 8., 5)
    gy, gx = np.gradient(leaf, 1 / SIZE)
    rough = np.clip(.5 - 2.6 * (gx * .5 + gy), 0, 1)
    tone = .003 + .009 * rough + .005 * step(1.1, -1.2, y) + .002 * leaf
    rgb = tone[..., None] * np.array((.95, 1., 1.10))
    inner = -d
    top = np.exp(-((inner - .022) / .010) ** 2) * step(.15, -.95, y + .45 * x) * step(-.35, .55, many(q, .30, seed + 2., 3))
    rgb = rgb + top[..., None] * np.array((.20, .19, .165))
    low = np.exp(-((inner - .025) / .03) ** 2) * step(-.2, .9, y)
    rgb = rgb * (1 - .7 * low[..., None])
    a = step(.008, -.020, d) * (.78 - .20 * np.exp(-(x ** 2 + y ** 2) / .5))
    shade = .42 * np.exp(-np.maximum(d, 0) / .035) * step(.0, .02, 1 - np.maximum(np.abs(x), np.abs(y) * W / H))
    out_ = a + shade * (1 - a)
    rgb = np.clip(rgb, 0, 1) ** (1 / 2.2) * (a / np.maximum(out_, 1e-4))[..., None]
    return np.clip(rgb, 0, 1), np.clip(out_, 0, 1)


def over(ground, rgb, a):
    ground[:] = ground * (1 - a[..., None]) + rgb * a[..., None]


def main():
    pics = dict(T_Sword=sword(), T_Cleaver=cleaver(),T_Splinter=splinter(), T_Vial=vial(), **{'T_Slot' + k: slate(i + 1.) for i, k in enumerate('ABCD')})
    for name, (rgb, a) in pics.items():
        sa.tga(os.path.join(sa.HOME, name + '.tga'), rgb, a)
    # As painted, and below as small as on the screen, on a dark and on a pale ground
    sheet = np.zeros((H + 20, 4 * (W + 10), 3)) + np.array((.16, .19, .27))
    sheet[:, 2 * (W + 10):] = (.50, .47, .52)
    for i, (k, what) in enumerate(zip('ABCD', ('T_Cleaver', 'T_Splinter', 'T_Vial', 'T_Sword'))):  # the first place is empty in the game
        view = sheet[10:10 + H, 5 + i * (W + 10):5 + i * (W + 10) + W]
        over(view, *pics['T_Slot' + k])
        if what:
            over(view, *pics[what])
    small = sheet[:len(sheet) // 4 * 4, :sheet.shape[1] // 4 * 4]
    small = small.reshape(len(small) // 4, 4, small.shape[1] // 4, 4, 3).mean((1, 3))
    big = np.repeat(np.repeat(sheet, 2, 0), 2, 1)
    foot = np.zeros((len(small) + 10, big.shape[1], 3))
    foot[:len(small), :small.shape[1]] = small
    sl.save(os.path.join(sa.LOOK, 'slots.png'), (np.clip(np.vstack([big, foot]), 0, 1) * 255).astype('u1'))
    print('slots written')


if __name__ == '__main__':
    main()
