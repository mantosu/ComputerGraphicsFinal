"""Pictures of blood in the air and on the ground. Nothing is painted red here: a picture holds how long every spot of the fluid lasts, how thick it is, and the haze round it,
so that a jet tears first where it is thin instead of fading as a whole (that way of doing it: 80.lv, "Making Blood VFX in Assassin's Creed 3").

python -E -P -X utf8 blood_art.py     writes SourceAssets/generated/blood/T_BloodJet.tga and T_BloodStain.tga, and Saved/Journey/show/blood_art.png to look at

T_BloodJet: four jets above each other, each four times as long as wide; they fly to the right. Red: how long it lasts, green: how thick, blue: haze.
T_BloodStain: four stains, two by two, thrown to the right.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stag_look as sl  # noqa: E402
from screen_art import grain, step, tga  # noqa: E402

HOME, LOOK = (os.path.join(HERE, '..', *k) for k in (('SourceAssets', 'generated', 'blood'), ('Saved', 'Journey', 'show')))


def cloudy(shape, cells, seed, octaves=4):
    """Noise with small things in it, 0 to 1."""
    res = sum(grain(shape, (cells[0] * 2 ** o, cells[1] * 2 ** o), seed + o) * .5 ** o for o in range(octaves))
    return res / sum(.5 ** o for o in range(octaves))


def line(n, cells, rnd):
    """A smooth random line of n values round 0."""
    k = rnd.standard_normal(cells + 3)
    x = np.linspace(0, cells, n, endpoint=False)
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return k[i] * (1 - f) + k[i + 1] * f


def blur(a, r):
    """Three boxes after each other are nearly a bell."""
    for axis in (0, 1):
        for _ in range(3):
            n = a.shape[axis]
            c = np.concatenate([np.zeros_like(np.take(a, [0], axis)), np.cumsum(a, axis)], axis)
            hi, lo = np.minimum(np.arange(n) + r + 1, n), np.maximum(np.arange(n) - r, 0)
            a = (np.take(c, hi, axis) - np.take(c, lo, axis)) / (2 * r + 1)
    return a


def beads(free, rnd, count, at, size, u, v):
    """Drops round a jet, drawn out along it. at(): one place (u, v); size(): its half length."""
    h, w = free.shape
    for _ in range(count):
        cu, cv = at()
        a = size()
        b = a * rnd.uniform(.28, .8)
        i0, i1 = np.searchsorted(u, (cu - 3 * a / 4, cu + 3 * a / 4))
        j0, j1 = np.searchsorted(v, (cv - 3 * b * 2, cv + 3 * b * 2))
        if i1 > i0 and j1 > j0:
            x, y = (u[i0:i1] - cu) / (a / 4), (v[j0:j1, None] - cv) / (b * 2)
            free[j0:j1, i0:i1] *= 1 - np.exp(-(x * x + y * y)) * .97


def jet(seed, w=2048, h=512):
    """(how long it lasts, how thick, haze): threads that run beside each other, cling together, tear into lace, and are thickest where the jet has its head."""
    rnd = np.random.default_rng(seed)
    u, v = (np.arange(w) + .5) / w, (np.arange(h) + .5) / h * 2 - 1
    V = v[:, None]
    wide = (.035 + .50 * u ** 1.15) * (1 - .55 * step(.80, 1., u))           # half of it, as a share of the picture
    sway = .13 * u * line(w, 5, rnd) + .035 * u * line(w, 17, rnd)
    free = np.ones((h, w))
    # The strands, of a few threads each
    for _ in range(13):
        own, bend = rnd.normal(0, .60), line(w, 7, rnd) * .26
        begin, end = rnd.uniform(-.05, .40), rnd.uniform(.50, 1.02)
        for _ in range(rnd.integers(3, 6)):
            c = own + bend + rnd.normal(0, .15) + line(w, rnd.integers(10, 30), rnd) * .13
            a, z = begin + rnd.uniform(-.02, .30), end - abs(rnd.normal(0, .15))
            r = rnd.uniform(.0035, .0095) * (1 + .75 * line(w, rnd.integers(24, 80), rnd)).clip(.12) * (.55 + .9 * u)
            r = r * (1 + 1.6 * np.exp(-((u - z + .015) / .022) ** 2))        # a thread ends in a drop
            on = step(a, a + .05, u) * step(z + .012, z - .012, u)
            free *= 1 - np.exp(-((V - sway - c * wide) / r) ** 2) * on * rnd.uniform(.72, 1.)
    # Skin between the threads, torn into lace
    warp = cloudy((h, w), (4, 9), seed + 50) - .5
    U = np.broadcast_to(u, (h, w))
    rows = np.clip(((V + warp * .16 + 1) / 2 * h).astype(int), 0, h - 1), np.clip(((U + warp * .035) * w).astype(int), 0, w - 1)
    lace = sum(np.exp(-((cloudy((h, w), c, seed + 60 + i, 2)[rows] - .5) / t) ** 2) * k for i, (c, t, k) in enumerate((((7, 11), .030, .85), ((13, 24), .034, .62))))
    body = np.exp(-(np.abs((V - sway) / (wide * .80)) ** 2.6))
    skin = np.clip(cloudy((h, w), (5, 8), seed + 80) * 1.9 - .72, 0, 1)
    along = step(.10, .45, U) * step(1., .86, U)
    free *= 1 - np.clip(lace, 0, 1) * body * along * (.25 + .75 * skin)
    holes = np.clip((cloudy((h, w), (9, 26), seed + 85, 3)[rows] - .47) * 7, 0, 1)
    free *= 1 - .85 * skin * holes * body ** 2 * step(.35, .75, U) * step(.98, .84, U)
    # What has come off
    beads(free, rnd, 330, lambda: ((t := rnd.beta(2.6, 1.5)), rnd.normal(0, .62) * (.05 + .52 * t)), lambda: .006 * np.exp(rnd.normal(0, .55)), u, v)
    beads(free, rnd, 34, lambda: (rnd.uniform(.80, .985), rnd.normal(0, .20)), lambda: rnd.uniform(.012, .030), u, v)
    full = 1 - free
    near = np.exp(-(np.abs((V - sway) / (wide * 1.02 + .03)) ** 2.2))
    thick = blur(full, 5)
    lasts = full * (.40 + .60 * np.clip(blur(full, 14) * 1.5, 0, 1)) * (.66 + .34 * step(.05, .75, U)) * (.72 + .56 * cloudy((h, w), (8, 26), seed + 90, 3))
    lasts *= step(0, .02, U) * step(1, .985, U) * step(1, .93, np.abs(V))
    haze = blur(full, 42) * near * (.55 + .9 * cloudy((h, w), (5, 12), seed + 95)) * step(0, .10, U) * step(1., .84, U) * step(1, .75, np.abs(V))
    return np.clip(lasts, 0, 1), np.clip(thick * 1.15, 0, 1), np.clip(haze * 1.5, 0, 1)


def stain(seed, n=512):
    """(how long it lasts, how thick): a few pools that have run together, and what was flung on from them to the right."""
    rnd = np.random.default_rng(seed)
    g = (np.arange(n) + .5) / n * 2 - 1
    x, y = np.meshgrid(g, g)
    warp = cloudy((n, n), (9, 9), seed + 20, 5) - .5, cloudy((n, n), (9, 9), seed + 30, 5) - .5
    px, py = x + warp[0] * .22, y + warp[1] * .22
    d = np.zeros((n, n))
    for _ in range(13):
        cx, cy = rnd.uniform(-.62, .25), rnd.normal(0, .12)
        a, b = rnd.uniform(.05, .17), rnd.uniform(.025, .075)
        d += np.exp(-(((px - cx) / a) ** 2 + ((py - cy) / b) ** 2))
    for _ in range(26):                                                      # long splashes, a drop at the end of each
        t, k = rnd.normal(0, .24), rnd.uniform(.35, 1.) ** 1.3
        c, s = np.cos(t), np.sin(t)
        q, r = (px + .35) * c + (py - rnd.normal(0, .06)) * s, -(px + .35) * s + (py - rnd.normal(0, .07)) * c
        long = 1.18 * k
        r_ = rnd.uniform(.008, .020)
        d += np.exp(-(r / (r_ * (1.2 - q / long * .8).clip(.25))) ** 2) * step(0, .1, q) * step(long, long * .9, q) * .9
        d += np.exp(-(((q - long) / (r_ * 2.6)) ** 2 + (r / (r_ * 1.5)) ** 2))
    for _ in range(260):
        cx, cy = rnd.uniform(-.8, .93), rnd.normal(0, .26)
        a = .0055 * np.exp(rnd.normal(0, .65))
        i, j = (np.abs(g - cx) < a * 7).nonzero()[0], (np.abs(g - cy) < a * 4).nonzero()[0]
        if len(i) and len(j):
            ix = np.ix_(j, i)
            d[ix] += np.exp(-(((x[ix] - cx) / (a * 2)) ** 2 + ((y[ix] - cy) / a) ** 2))
    full = 1 - np.exp(-d * 1.4)
    rim = step(1., .9, np.maximum(np.abs(x), np.abs(y)))
    return np.clip(full * rim * (.8 + .4 * cloudy((n, n), (12, 12), seed + 40)), 0, 1), np.clip(blur(full, 5) * rim, 0, 1)


def seen(lasts, thick, haze, late):
    """About what the material makes of it, for a look."""
    a = step(late, late + .10, lasts)
    gy, gx = np.gradient(thick)
    shine = np.clip((-gy * .8 - gx * .3) * 16, 0, 1) ** 2
    c = np.array((.78, .05, .055)) * (1 - thick[..., None] * .55) + shine[..., None] * np.array((.55, .30, .28))
    veil = np.clip(haze * (1 - late) * .75, 0, 1)[..., None]
    back = np.full(lasts.shape + (3,), (.085, .095, .13))
    back = back * (1 - veil) + np.array((.26, .015, .02)) * veil
    return back * (1 - a[..., None]) + c * a[..., None]


if __name__ == '__main__':
    os.makedirs(HOME, exist_ok=True)
    os.makedirs(LOOK, exist_ok=True)
    jets = [jet(s) for s in (11, 24, 37, 58)]
    tga(os.path.join(HOME, 'T_BloodJet.tga'), np.stack([np.vstack([j[k] for j in jets]) for k in range(3)], -1), np.ones((2048, 2048)))
    stains = [stain(s) for s in (3, 14, 25, 36)]
    four = [np.vstack([np.hstack([stains[0][k], stains[1][k]]), np.hstack([stains[2][k], stains[3][k]])]) for k in range(2)]
    tga(os.path.join(HOME, 'T_BloodStain.tga'), np.stack([four[0], four[1], 0 * four[0]], -1), np.ones((1024, 1024)))
    rows = [np.hstack([seen(*(q[::2, ::2] for q in j), late) for late in (.22, .50)]) for j in jets]
    rows.append(np.hstack([seen(*(q[:, :] for q in (s[0], s[1], 0 * s[0])), .3) for s in stains]))
    sl.save(os.path.join(LOOK, 'blood_art.png'), (np.clip(np.vstack(rows), 0, 1) * 255).astype('u1'))
    print('blood painted')
