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
    pics = dict(T_Strip=strip(), T_Ring=ring())
    back = np.zeros((420, 2048, 3)) + np.array((.20, .42, .52))
    back[:210] = (.55, .60, .58)
    for at, (name, (rgb, a)) in zip(((30, 0), (30 + 0, 700)), pics.items()):
        tga(os.path.join(HOME, name + '.tga'), rgb, a)
        for y in (at[0], at[0] + 200):
            part = back[y:y + a.shape[0], at[1]:at[1] + a.shape[1]]
            part[:] = part * (1 - a[..., None]) + rgb * a[..., None]
    sl.save(os.path.join(LOOK, 'screen.png'), (back * 255).astype('u1'))
    print('strip and ring written')
