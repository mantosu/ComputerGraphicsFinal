"""What lies over the picture while one plays, after Saved/DeerRef/er_antlers.png: the dark strip whose ends are drawn out like the strokes of a dry brush, with a
thin dull gold edge above and below, and the ring for the key.

python -E -P screen_art.py     writes SourceAssets/generated/screen/T_Strip.tga and T_Ring.tga, and Saved/Journey/show/screen.png to look at
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stag_look as sl  # noqa: E402

HOME, LOOK = (os.path.join(HERE, '..', *k) for k in (('SourceAssets', 'generated', 'screen'), ('Saved', 'Journey', 'show')))


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grain(shape, cells, seed):
    """Smooth noise from 0 to 1 with this many cells down and across."""
    rnd = np.random.default_rng(seed).random((cells[0] + 2, cells[1] + 2))
    y, x = (np.linspace(0, c, n, endpoint=False) for c, n in zip(cells, shape))
    i, j = y.astype(int), x.astype(int)
    v, u = step(0, 1, y - i)[:, None], step(0, 1, x - j)[None]
    a, b_, c, d = (rnd[np.ix_(i + p, j + q)] for p, q in ((0, 0), (0, 1), (1, 0), (1, 1)))
    return (a * (1 - u) + b_ * u) * (1 - v) + (c * (1 - u) + d * u) * v


def strip(w=2048, h=128):
    """rgb and alpha, as they are to be seen (not linear)."""
    x, y = (np.arange(w) + .5) / w, (np.arange(h) + .5) / h
    shape = (h, w)
    # Every hair of the brush ends somewhere else
    hair = .55 * grain(shape, (34, 5), 1) + .30 * grain(shape, (90, 9), 2) + .15 * grain(shape, (12, 3), 3)
    ends = np.minimum(x, 1 - x)[None]
    body = step(.0, .105, ends - .150 * (hair - .18))
    edge = np.minimum(y, 1 - y)[:, None] * h + 1.8 * (grain(shape, (2, 70), 4) - .5)
    inside = step(1.5, 7.5, edge)
    line = np.exp(-((edge - 7.) / 2.0) ** 2) * step(.05, .30, ends) * (.55 + .45 * grain(shape, (3, 60), 5))
    warm = step(.10, .50, ends) * (1 - .45 * np.abs(2 * y - 1)[:, None])
    fine = grain(shape, (128, 512), 6) - .5
    rgb = np.array((.052, .050, .044)) + warm[..., None] * np.array((.052, .040, .018)) + .016 * fine[..., None]
    rgb = rgb * (1 - line[..., None]) + line[..., None] * np.array((.50, .42, .26))
    return np.clip(rgb, 0, 1), np.clip(body * inside * (.90 - .05 * hair), 0, 1)


def ring(n=128):
    y, x = np.meshgrid(*(((np.arange(n) + .5) / n * 2 - 1),) * 2, indexing='ij')
    r = np.hypot(x, y)
    px = 2 / n
    outer, inner = .82, .715
    gold = step(outer + px, outer - px, r) * step(inner - px, inner + px, r)
    # Lit from above on the left, and rounded like a wire
    side = -(x * .5 + y * .85) / np.maximum(r, 1e-6)
    round_ = 1 - .45 * ((r - (outer + inner) / 2) / ((outer - inner) / 2)) ** 2
    shine = (.70 + .30 * side) * np.clip(round_, .4, 1)
    metal = np.array((.60, .47, .25)) * (1 - shine[..., None]) + np.array((.98, .91, .68)) * shine[..., None]
    disc = step(inner + px, inner - px, r)
    dark = np.array((.055, .048, .036)) + .055 * np.exp(-((x + .1) ** 2 + (y + .3) ** 2) / .18)[..., None] * np.array((1., .82, .5))
    halo = .30 * np.exp(-np.maximum(r - outer, 0) / .07) * (r > outer - px) * step(1., .90, r)
    a = np.clip(gold + disc * .92 + halo * (1 - gold), 0, 1)
    rgb = (metal * gold[..., None] + dark * (disc * (1 - gold))[..., None] + np.array((.62, .48, .24)) * (halo * (1 - gold))[..., None]) / np.maximum(gold + disc * (1 - gold) + halo * (1 - gold), 1e-4)[..., None]
    return np.clip(rgb, 0, 1), a


def stroke(p, points, thick):
    """How far every pixel is from a line that grows thinner: below zero inside. thick: half its width at its points."""
    d = np.full(p.shape[:-1], 9.)
    for a, b_, ta, tb in zip(points, points[1:], thick, thick[1:]):
        a, b_ = np.array(a, float), np.array(b_, float)
        u = np.clip(((p - a) @ (b_ - a)) / ((b_ - a) @ (b_ - a)), 0, 1)
        d = np.minimum(d, np.linalg.norm(p - a - u[..., None] * (b_ - a), axis=-1) - (ta + (tb - ta) * u))
    return d


def curve(points, n=26):
    """A smooth line through points (Catmull-Rom)."""
    q = np.array([points[0]] + list(points) + [points[-1]], float)
    res = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, n, endpoint=i == len(q) - 3)[:, None]
        a, b_, c, d = q[i - 1:i + 3]
        res.append(.5 * (2 * b_ + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t ** 2 + (3 * b_ - a - 3 * c + d) * t ** 3))
    return np.vstack(res)


def lit(d, px, base, light):
    """A raised thing out of its distance: light from above on the left. (rgb, alpha)"""
    a = step(px, -px, d)
    gy, gx = np.gradient(np.maximum(d, -.03))
    k = np.hypot(gx, gy) + 1e-9
    shine = np.clip(.52 - .48 * (gx * .5 + gy * .85) / k * step(-.03, -.004, d), 0, 1)
    return np.array(base) * (1 - shine[..., None]) + np.array(light) * shine[..., None], a


class Sheet:
    """A picture in points from -1 to 1 across (y down, in the same measure), painted one thing over the other."""

    def __init__(self, w, h):
        self.px = 2.2 / w
        x, y = (np.arange(w) + .5) / w * 2 - 1, ((np.arange(h) + .5) * 2 - h) / w
        self.p = np.stack(np.meshgrid(x, y), -1)
        self.x, self.y = self.p[..., 0], self.p[..., 1]
        self.rgb, self.a = np.zeros((h, w, 3)), np.zeros((h, w))

    def over(self, c, k):
        out = k + self.a * (1 - k)
        self.rgb = (np.asarray(c) * k[..., None] + self.rgb * (self.a * (1 - k))[..., None]) / np.maximum(out, 1e-5)[..., None]
        self.a = out

    def under(self, c, k):
        rgb, a = self.rgb, self.a
        self.rgb, self.a = np.broadcast_to(np.asarray(c, float), rgb.shape), k
        self.over(rgb, a)

    def done(self):
        return np.clip(self.rgb, 0, 1), np.clip(self.a, 0, 1)


SILVER = np.array((.70, .67, .59))


def frame(n=256):
    """Left of the bars: a dark square without corners, a pale hair of metal round it, and in the middle of its upper and lower side a crust of small leaves."""
    s = Sheet(n, n)
    ax, ay = np.abs(s.x), np.abs(s.y)
    eight = np.maximum(np.maximum(ax, ay) - .94, (ax + ay - 1.50) / 2 ** .5)
    s.over(np.array((.085, .072, .058)) * (1.15 - .30 * np.hypot(s.x, s.y))[..., None], step(s.px, -s.px, eight) * .84)
    s.over((.0, .0, .0), np.exp(-((eight + .045) / .030) ** 2) * .55 * step(s.px, -s.px, eight))
    worn = .72 + .5 * (grain((n, n), (9, 9), 21) - .5)
    s.over(SILVER * worn[..., None], step(.013 + s.px, .013 - s.px, np.abs(eight + .016)) * .96)
    # The crust: it grows inwards from the line, higher here and lower there
    rnd = np.random.default_rng(5)
    for sign in (-1, 1):
        d = np.full(s.x.shape, 9.)
        for at in np.linspace(-.37, .37, 23):
            at = at + rnd.uniform(-.012, .012)
            tall = (.030 + .055 * rnd.random()) * (1 - .55 * abs(at) / .37)
            lean = rnd.uniform(-.035, .035) + .05 * at
            d = np.minimum(d, stroke(s.p, [(at, sign * .935), (at + lean, sign * (.935 - tall))], (.019, .003)))
        c, a = lit(d, s.px, (.36, .33, .28), (.93, .90, .80))
        s.over(c, a)
    return s.done()


def thorn(w=128, h=128):
    """The left end of a bar: a tuft of leaves that climbs from the line under the bar up to its edge. Its lower right corner is where the bar begins."""
    s = Sheet(w, h)
    rnd = np.random.default_rng(12)
    d = np.full(s.x.shape, 9.)
    for k in range(17):
        u = k / 16
        x0 = -.92 + 1.80 * u
        top = .74 - 1.62 * u ** 1.9 - .10 * rnd.random()
        d = np.minimum(d, stroke(s.p, curve([(x0, .84), (x0 + .05 + .06 * rnd.random(), (.84 + top) / 2 + .06), (x0 + .16 * rnd.uniform(.2, 1.), top)], 8), np.linspace(.075, .008, 16)))
    for k in range(11):                                                                     # smaller ones across them
        u = rnd.random()
        x0, y0 = -.70 + 1.5 * u, .78 - 1.1 * u ** 2 * rnd.random()
        d = np.minimum(d, stroke(s.p, [(x0, y0), (x0 - .20 * rnd.random() - .06, y0 - .17 * rnd.random() - .05)], (.045, .006)))
    d = np.minimum(d, np.maximum(np.abs(s.y - .86) - .055, -.96 - s.x))
    s.over((0., 0., 0.), .45 * np.exp(-np.maximum(d, 0) / .05))
    c, a = lit(d, s.px, (.27, .25, .21), (.90, .86, .75))
    s.over(c * (.80 + .4 * grain((h, w), (23, 23), 7))[..., None], a)
    return s.done()


# Where each curl lies, how big it is, and to which side it rolls in; measured in the player's picture of a bar, in its pixels: the red begins at 29, the foot is at 26
CURLS = ((26.6, 12.4, 2.2, 1), (29.2, 22.6, 3.3, -1), (20.6, 23.0, 3.0, -1), (24.6, 18.4, 4.7, 1), (18.0, 20.4, 4.1, 1), (12.9, 22.6, 3.1, 1), (9.4, 24.6, 1.6, 1))
SPIKE, SPIKE_WIDE = ((29.6, 5.6), (28.5, 9.5), (28.3, 13.), (29.2, 17.), (31.2, 21.), (34.0, 24.0), (38., 25.2)), (.35, .75, .95, 1.0, 1.05, 1.0, .5)


def rosettes(w=64, h=40, fine=12):
    """The left end of a bar, theirs and that of a great one: a small heap of curls, each to the left lower than the last, down to a bead at the tip; on the right it runs
    out into a thin point that climbs along the rounded end of the red. 30 by 18.75 units; the bar begins at 21, the line under it ends at 17."""
    y, x = np.meshgrid((np.arange(h * fine) + .5) / (h * fine) * 18.75, (np.arange(w * fine) + .5) / (w * fine) * 30, indexing='ij')
    edge = 30 / (w * fine)
    size = .64

    def put(px, py):
        return 21 + (px - 29) * size, 17 + (py - 26) * size
    high, a, low, out = np.zeros(x.shape), np.zeros(x.shape), np.zeros(x.shape), np.full(x.shape, 9.)

    def lay(d, z):
        """Puts a piece on top of what is there; it throws a little shade on it."""
        nonlocal high, a, low, out
        inside = step(edge, -edge, d)
        low = np.maximum(low * (1 - inside), np.exp(-np.maximum(d, 0) / .32) * a * (1 - inside))
        high, a, out = high * (1 - inside) + z * inside, np.maximum(a, inside), np.minimum(out, d)
    d = stroke(np.stack((x, y), -1), [put(12., 24.9), put(20., 23.8), put(32., 24.2)], np.array((.9, 2.0, 1.7)) * size)   # what they all lie on
    lay(d, .5 * np.sqrt(np.clip(-d, 0, 9)))
    for px, py, r, hand in CURLS:
        cx, cy = put(px, py)
        r = r * size
        t, turn = np.hypot(x - cx, y - cy) / r, np.arctan2(y - cy, x - cx)
        roll = .5 + .5 * np.cos(hand * turn - 2 * np.pi * 1.12 * t + .8)                          # one ridge that rolls in to the middle
        lay((t - 1) * r, r * (.45 * np.sqrt(np.clip(1.05 - t ** 2, 0, 1)) + .42 * roll * step(1.05, .80, t)))
        low = np.maximum(low, .95 * (1 - roll) ** 2 * step(1., .85, t) * (t < 1) * (r > 1.2))    # it is dark in the groove
    line = curve([put(*p) for p in SPIKE], 10)
    wide = np.interp(np.linspace(0, 1, len(line)), np.linspace(0, 1, len(SPIKE)), SPIKE_WIDE) * size
    d = stroke(np.stack((x, y), -1), line, wide)
    lay(d, .9 * np.sqrt(np.clip(-d, 0, 9)))
    gy, gx = np.gradient(high, edge)
    light = np.clip(.50 - (.45 * gx + .75 * gy) / np.sqrt(1 + gx ** 2 + gy ** 2) * .60, 0, 1) * (1 - .85 * low)
    light = np.clip(1.25 * light, 0, 1)
    rgb = np.array((.20, .165, .11)) * (1 - light[..., None]) + np.array((.86, .83, .70)) * light[..., None]
    halo = .62 * np.exp(-np.maximum(out, 0) / .60)
    all_ = a + halo * (1 - a)
    pre = np.concatenate([rgb * a[..., None], all_[..., None]], -1).reshape(h, fine, w, fine, 4).mean((1, 3))
    return np.clip(pre[..., :3] / np.maximum(pre[..., 3:], 1e-4), 0, 1), np.clip(pre[..., 3], 0, 1)


def glint(w=192, h=96):
    """The right end of a bar: an upright splinter of light, and what sprays from it back into the colour. The bar ends at its right edge."""
    s = Sheet(w, h)
    rnd = np.random.default_rng(31)
    high = h / w
    u = (s.x + 1) / 2                                     # 0 on the left, 1 at the end
    spray = grain((h, w), (30, 17), 3) * .6 + grain((h, w), (60, 40), 4) * .4
    s.over((.93, .92, .84), step(.60, .92, spray + .55 * (u - .72) + .28 * (s.y / high)) * step(.18, .95, u) * .60)
    for _ in range(26):
        x0, y0 = 1 - 1.15 * rnd.random() ** 1.6, high * rnd.uniform(-.5, .9)
        d = stroke(s.p, [(x0, y0), (x0 - rnd.uniform(.05, .22), y0 + rnd.uniform(-.02, .13))], (.012, .002))
        s.over((.98, .97, .90), step(s.px, -s.px, d) * rnd.uniform(.35, .9))
    edge = .955 - .012 * np.sin(s.y * 11) - .03 * np.abs(s.y / high) ** 3
    s.over((1., .99, .93), step(.050, .012, np.abs(s.x - edge)) * step(1.02, .86, np.abs(s.y) / high))
    s.over((1., .97, .86), .30 * np.exp(-np.maximum(edge - s.x, 0) / .16) * step(.0, .1, edge - s.x))
    return s.done()


def mouse(which, w=128, h=160):
    """A mouse as an egg of dull silver, black inside; the key that is meant (-1 the left, 1 the right one) is gold."""
    s = Sheet(w, h)
    x, y = s.x, s.y
    long = np.where(y < -.12, 1.02, 1.08)
    r = np.sqrt((x / (.86 - .06 * np.clip(y + .12, 0, 2) ** 1.5)) ** 2 + ((y + .12) / long) ** 2)
    egg = (r - 1) * .86
    s.over((0., 0., 0.), .55 * np.exp(-np.maximum(egg, 0) / .06))
    s.over((.018, .017, .015), step(s.px, -s.px, egg))
    parted = -.02
    keys = step(s.px, -s.px, egg + .13) * step(parted + s.px, parted - s.px, y + .035)
    hot = keys * step(.045 - s.px, .045 + s.px, x * which)          # 0: neither, the mouse itself is meant
    gold = np.array((.93, .60, .05)) + np.exp(-((x - which * .30) ** 2 + (y + .30) ** 2) / .10)[..., None] * np.array((.07, .24, .05))
    s.over(gold * (1.02 - .22 * step(-.5, .05, y))[..., None], hot)
    grey = np.array((.60, .60, .55))
    s.over(grey * .92, step(.032 + s.px, .032 - s.px, np.abs(y - parted)) * step(s.px, -s.px, egg + .08))
    wheel = np.maximum(np.abs(x) - .058, np.abs(y + .46) - .24)
    s.over((.018, .017, .015), step(.07, .05, wheel) * step(s.px, -s.px, egg + .08))
    s.over(*lit(wheel, s.px, (.36, .36, .34), (.78, .77, .72)))
    c, a = lit(np.abs(egg + .055) - .060, s.px, (.42, .42, .39), (.78, .77, .71))
    s.over(c, a)
    return s.done()


def tga(path, rgb, alpha):
    h, w = alpha.shape
    head = bytearray(18)
    head[2], head[16], head[17] = 2, 32, 0x28
    head[12:16] = bytes((w & 255, w >> 8, h & 255, h >> 8))
    data = (np.concatenate([rgb[..., ::-1], alpha[..., None]], -1) * 255 + .5).astype('u1')
    with open(path, 'wb') as f:
        f.write(bytes(head) + data.tobytes())


if __name__ == '__main__':
    os.makedirs(HOME, exist_ok=True)
    os.makedirs(LOOK, exist_ok=True)
    pics = dict(T_Strip=strip(), T_Ring=ring())                    # the four places at the bottom left and what lies in them: slot_art.py
    new = dict(T_Frame=frame(), T_Thorn=thorn(), T_Glint=glint(), T_Rosettes=rosettes(), T_MouseLeft=mouse(-1), T_MouseRight=mouse(1), T_Mouse=mouse(0))
    for name, (rgb, a) in new.items():
        tga(os.path.join(HOME, name + '.tga'), rgb, a)
    wall = np.zeros((280, 1200, 3)) + np.array((.34, .24, .15)) * (.7 + .6 * grain((280, 1200), (14, 48), 2))[..., None]
    x = 10
    for rgb, a in new.values():
        part = wall[10:10 + a.shape[0], x:x + a.shape[1]]
        part[:] = part * (1 - a[..., None]) + rgb * a[..., None]
        x += a.shape[1] + 20
    sl.save(os.path.join(LOOK, 'bars.png'), (wall * 255).astype('u1'))
    # The curls at the end of a red bar, as painted and as small as they are on the screen
    views = []
    for w, h, fine, grown in ((64, 40, 12, 15), (48, 30, 16, 20)):
        rgb, a = rosettes(w, h, fine)
        y, x = np.meshgrid((np.arange(h) + .5) / h * 18.75, (np.arange(w) + .5) / w * 30, indexing='ij')
        ground = np.where(((x > 21) & (y > 5.8) & (y < 14.9))[..., None], (.38, .01, .01), (.20, .27, .29))
        ground = np.where(((x > 21) & (y >= 14.9) & (y < 17))[..., None], (.60, .55, .47), ground)
        views.append(np.repeat(np.repeat(ground * (1 - a[..., None]) + rgb * a[..., None], grown, 0), grown, 1))
    sl.save(os.path.join(LOOK, 'rosettes.png'), (np.vstack(views) * 255).astype('u1'))
    back = np.zeros((900, 2048, 3)) + np.array((.10, .16, .24))
    back[:200] = back[500:680] = (.55, .60, .58)
    for at, (name, (rgb, a)) in zip(((30, 0), (30, 700)), pics.items()):
        tga(os.path.join(HOME, name + '.tga'), rgb, a)
        for y in (at[0], at[0] + (200 if at[0] < 500 else 150)):
            part = back[y:y + a.shape[0], at[1]:at[1] + a.shape[1]]
            part[:] = part * (1 - a[..., None]) + rgb * a[..., None]
    sl.save(os.path.join(LOOK, 'screen.png'), (back * 255).astype('u1'))
    print('strip and ring written')
