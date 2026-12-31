"""The sky over Starwake without the engine: REALM_SKY of build_slice.py, worked out with numpy, pixel for pixel as large as on a screen 2560 wide.

python -E -X utf8 sky_look.py [turn=20] [up=22] [wide=1280] [high=720]      draws Saved/Realm/sky.png; the left half as it was before, the right half as it is now
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stag_look as sl  # noqa: E402


def h(p):
    v = np.sin(p @ np.array((127.1, 311.7, 74.7))) * 43758.5453
    return v - np.floor(v)


def n(p):
    i = np.floor(p)
    f = p - i
    f = f * f * (3 - 2 * f)
    res = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                res = res + h(i + (a, b, c)) * np.where(a, f[..., 0], 1 - f[..., 0]) * np.where(b, f[..., 1], 1 - f[..., 1]) * np.where(c, f[..., 2], 1 - f[..., 2])
    return res


def fbm(p, times=5):
    s, a = 0, .5
    for _ in range(times):
        s, p, a = s + a * n(p), p * 2.03 + 7.1, a * .5
    return s


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return np.array(a) * (1 - t[..., None]) + np.array(b) * t[..., None]


def sky(d, new):
    e = np.clip(d[..., 2], 0, 1)
    t = 2.5 * e + .4 * (fbm(d * 2.3 + 9) - .5)
    q = np.stack([d[..., 0] * np.cos(t) - d[..., 1] * np.sin(t), d[..., 0] * np.sin(t) + d[..., 1] * np.cos(t)], -1)
    w, a = fbm(d * 4.7 + 2), np.arctan2(q[..., 1], q[..., 0])
    near = .5 + .5 * np.cos(3 * a + 2.4 * (fbm(np.concatenate([q * 2.2, e[..., None] * 1.5], -1) + 4) - .5) - 1.1)
    band, core = near ** 2.2, near ** 11
    along = np.concatenate([q / np.linalg.norm(q, axis=-1, keepdims=True) * 5.5, e[..., None] * 1.6], -1)
    W = w[..., None]
    thread = (1 - np.abs(2 * fbm(along * 1.7 + W * .8) - 1)) ** 5
    fine = (1 - np.abs(2 * fbm(along * 4.3 + W * 1.7 + 3) - 1)) ** 7
    grain, wisp = .48, 0
    if new:
        bent = d + .035 * (np.stack([n(d * 17), n(d * 17 + 40), n(d * 17 + 80)], -1) - .5)
        grain, wisp = fbm(bent * 27), (1 - np.abs(2 * fbm(bent * 21 + W * 2) - 1)) ** 3
    cloud = step(.34, .78, fbm(d * 3.1 + W * .9) + .42 * (grain - .48))
    lanes = step(.50, .62 if new else .68, fbm(along * 2.6 + W * 2 + 11) + .34 * (grain - .48)) * step(.1, .7, band)
    eye = np.exp(-(q * q).sum(-1) * 7) * (d[..., 2] > 0)
    col = mix((.0050, .0125, .0330), (.0022, .0034, .0140), step(-.05, .55, d[..., 2]))
    tint = mix((.085, .042, .270), (.010, .125, .205), step(.40, .72, fbm(d * 3 + 3) + .12 * np.sin(3 * a)))
    rich = .45 + 1.3 * step(.3, .7, grain) + .9 * wisp * band if new else 1 + 0 * w
    more = .6 + .9 * step(.3, .7, grain) if new else 1 + 0 * w
    col = col + tint * (cloud * (.12 + .55 * band) * rich + (.85 * thread * band + 1.5 * fine * core) * more)[..., None]
    col = col + np.array((.060, .062, .150)) * (core * (.25 + .8 * w * w) * rich)[..., None] + np.array((.06, .11, .2)) * (eye * (.6 + 1.2 * thread) * rich)[..., None]
    col = col * (1 - (.74 if new else .62) * lanes)[..., None]

    def cells(s, by=0., small=.6):
        p = d * s + by
        c = np.floor(p)
        o = np.stack([h(c), h(c + 17), h(c + 31)], -1) * small + (1 - small) / 2
        return np.linalg.norm(p - c - o, axis=-1) / s, h(c + 97), h(c + 53), h(c + 71)
    for k in range(6 if new else 5):
        dust = k == 5
        r, m, there, warm = cells(430. if dust else 60. + 58 * k)
        keep = (there >= (1.02 - .13 * band - .30 * core * cloud if dust else .950 - .06 * band - .15 * core if new else .945 - .06 * band - .13 * core)) * (1 - (.8 if new else .7) * lanes)
        r = r * (1600 if dust else 1750 - 800 * m ** 8 if new else 1100)
        much = .08 + .30 * m * m if dust else .10 + .5 * m ** 3 + 6 * m ** 24 if new else .15 + 5.4 * m ** 10
        col = col + mix((.4, .7, 1.), (1., .86, .74), warm) * (keep * np.exp(-r * r * 1.6) * much)[..., None]
    for j in range(2 if new else 0):
        s = 11. + 8 * j
        r, m, there, warm = cells(s, j * 31.7, .4)
        keep = (there >= .93) * step(.30, .10, r * s)
        col = col + mix((.45, .72, 1.), (1., .84, .70), warm) * (keep * (.35 + m * m) * (9 * np.exp(-r * r * 9e5) + .07 * np.exp(-r * 520) + .010 * np.exp(-r * 90)))[..., None]
    return mix((.006, .017, .042), (0, 0, 0), step(-.10, .06, d[..., 2])) + col * step(-.10, .06, d[..., 2])[..., None]


def main():
    opt = dict(a.split('=') for a in sys.argv[1:])
    wide, high = int(opt.get('wide', 1280)), int(opt.get('high', 720))
    g, up = np.radians(float(opt.get('turn', 20))), np.radians(float(opt.get('up', 22)))
    ahead = np.array((np.cos(g) * np.cos(up), np.sin(g) * np.cos(up), np.sin(up)))
    right = np.array((-np.sin(g), np.cos(g), 0))
    x, y = np.meshgrid((np.arange(wide) - wide / 2) / 1280, (high / 2 - np.arange(high)) / 1280)
    if 'half' in opt:                                                                  # the same piece of it twice, side by side
        x = np.where(x >= 0, x - wide / 5120, x + wide / 5120)
    d = ahead + x[..., None] * right + y[..., None] * np.cross(ahead, right) * -1
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    m = wide // 2
    col = np.concatenate([sky(d[:, :m], False), sky(d[:, m:], True)], 1) * 3.4
    col = col * (2.51 * col + .03) / (col * (2.43 * col + .59) + .14)                    # as the lens of the engine does, roughly
    sl.save(os.path.join(HERE, '..', 'Saved', 'Realm', 'sky.png'), np.ascontiguousarray(np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype('u1'))


if __name__ == '__main__':
    main()
