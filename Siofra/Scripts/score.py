"""The music of the waking of Aldreth: the score, and an orchestra that is computed. Called by sound_mix.py; python score.py writes Saved/Sound/score.wav.

One tune runs through it, grown from the first four notes of the plainchant Dies irae (thirteenth century, nobody's property): F E F D. A cello has it
alone while the visitor lies there and gets up, the brass when the beast gets up, everyone under the name. Under spoken words there are only soft
strings, and their chords change between the sentences.

The upper half of this file is the orchestra, the lower half the score: rows of (second, second, notes, loudness at both ends). Another orchestra, one of
recordings for instance, could play the same rows.
"""
import functools
import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import aldreth_cue as cue
from sound import N, SR, WORK, Mix, band, cave, drift, noise, peaks, save, shaped


# ---------------------------------------------------------------- tools
def tone(f, seconds=None, phase=0.):
    """A sine that follows a frequency: a number, or one for every sample."""
    f = np.full(int(seconds * SR), float(f)) if seconds else f
    return np.sin(2 * np.pi * np.cumsum(f) / SR + phase)


def saw(f, phase=0.):
    x = (np.cumsum(f) / SR + phase) % 1.
    step = f / SR
    y = 2 * x - 1  # with its corners rounded off, or it hisses
    lo, hi = x < step, x > 1 - step
    t = x[lo] / step[lo]
    y[lo] -= 2 * t - t * t - 1
    t = (x[hi] - 1) / step[hi]
    y[hi] -= t * t + 2 * t + 1
    return y


def hz(name):
    """'Bb3' -> 233.08"""
    step = 'C D EF G A B'.index(name[0]) + (name[1] == '#') - (name[1:-1] == 'b')
    return 440. * 2 ** ((step - 9) / 12. + int(name[-1]) - 4)


def swell(t, rise, whole, tail):
    """In, held, out."""
    up = np.clip(t / rise, 0, 1)
    down = np.clip((t - whole) / tail, 0, 1)
    return np.sin(up * np.pi / 2) ** 2 * np.cos(down * np.pi / 2) ** 2


def force(d):
    return np.maximum(d, 1e-4) ** 1.25


@functools.lru_cache(None)
def body(seed, depth=2.6):
    """The box of an instrument: a hill where the bridge sings, a slope above it, and many small bumps that make a vibrato shimmer."""
    v = np.random.default_rng(900 + seed).normal(0, depth, 60)

    def curve(f):
        x = np.log2(np.maximum(f, 20.) / 20.) * 5.5
        bumps = 10 ** (np.interp(x, np.arange(60), v) / 20)
        return bumps * peaks((130, 150, .9), (240, 220, 1.), (470, 400, .8), (2300, 1900, .62))(f) * np.maximum(f / 200., 1.) ** .62 / (1 + (f / 6500.) ** 3)
    return curve


def bowed(x, box, dark, d, least):
    """Soft and dull or loud and bright, always equally loud before the hand on the bow decides."""
    soft, full = shaped(x, lambda q: box(q) / (1 + (q / dark) ** 2)), shaped(x, box)
    return (soft / (np.std(soft) + 1e-9) * (1 - np.clip(d, least, 1)) + full / (np.std(full) + 1e-9) * np.clip(d, least, 1)) * 1.6


# ---------------------------------------------------------------- the orchestra: every player returns stereo
def strings(notes, a, z, d0, d1, seed, shake=False, tail=.7):
    n = int((z - a + tail) * SR)
    t, rnd = np.arange(n) / SR, np.random.default_rng(seed)
    d = np.interp(t, (0, z - a), (d0, d1))
    env = force(d) * swell(t, min(.55, .4 * (z - a)) * (1.25 - .6 * min(1, d0)), z - a, tail)
    res = np.zeros((n, 2))
    for name in notes.split():
        f0 = hz(name)
        players = 3 if f0 < 100 else 6
        side = .5 + .22 * np.clip(math.log2(220. / f0) / 2, -1, 1)  # low ones sit to the right
        for _ in range(players):
            f = f0 * 2 ** (rnd.normal(0, .055) / 12) * (1 + .0016 * drift(n, 1.6, int(rnd.integers(1e9))) + .0034 * tone(rnd.uniform(4.7, 5.9), n / SR + .001, rnd.random() * 6)[:n] * np.clip((t - .3) / .9, 0, 1))
            x = saw(f, rnd.random()) * (1 + .15 * drift(n, 2.5, int(rnd.integers(1e9))))
            if shake:
                x *= .30 + .70 * np.abs(tone(rnd.uniform(5.6, 7.), n / SR + .001, rnd.random() * 6)[:n] + .3 * drift(n, 14, int(rnd.integers(1e9))))
            p = np.clip(side + rnd.uniform(-.3, .3), .05, .95) * math.pi / 2
            res[:, 0] += x * math.cos(p)
            res[:, 1] += x * math.sin(p)
    for i in (0, 1):
        res[:, i] = env * (bowed(res[:, i], body(i), 900., d * 1.2, .15) + .035 * noise(n, band(1900, 8000), seed + 7 + i))
    return res * .22


def short(name, d, seed):
    """One stroke of the low strings."""
    n = int(.62 * SR)
    t = np.arange(n) / SR
    rnd = np.random.default_rng(seed)
    x = sum(saw(np.full(n, hz(name) * 2 ** (rnd.normal(0, .05) / 12)), rnd.random()) for _ in range(4))
    x = shaped(x / np.std(x), lambda q: body(0)(q) / (1 + (q / (500. + 2200. * d)) ** 2)) + .10 * noise(n, band(700, 4000), seed) * np.exp(-t / .02)
    x *= np.clip(t / .012, 0, 1) * np.exp(-t / .16) * force(d) * .42
    return np.stack([x * .62, x * .78], 1)


def cello(line, d, seed):
    """Alone, from note to note without lifting the bow. line: (from, to, note)."""
    a, z = line[0][0], line[-1][1]
    tail = .9
    n = int((z - a + tail) * SR)
    t = np.arange(n) / SR
    keys, level = [], [(0., .55)]
    vib = np.zeros(n)
    for p, q, name in line:
        keys += [(p - a + (.07 if keys else 0.), math.log2(hz(name))), (q - a - .05, math.log2(hz(name)))]
        long = q - p
        level += [(p - a + .10, .72), (p - a + .45 * long, 1.), (q - a - .12, .80), (q - a - .02, .62)]
        vib = np.maximum(vib, np.clip((t - (p - a) - .22) / .7, 0, 1) * (t < q - a + tail))
        vib[(t > p - a) & (t < p - a + .12)] *= .3
    vib = shaped(vib, lambda q: 1 / (1 + (q / 6.) ** 4))
    f = 2 ** np.interp(t, [k for k, _ in keys], [v for _, v in keys])
    f *= 1 + .0060 * vib * np.sin(2 * np.pi * np.cumsum(5.3 + .5 * drift(n, 1., seed)) / SR) + .0010 * drift(n, 3., seed + 1)
    d = d * np.interp(t, [k for k, _ in level], [v for _, v in level])
    env = force(d) * swell(t, .24, z - a, tail)
    x = saw(f)
    x += .10 * noise(n, band(900, 5200), seed + 2) * (.4 + .6 * np.abs(x))  # rosin
    x = env * bowed(x, body(3, 3.6), 1000., d * 1.5, .25) * .30
    return np.stack([x * .74, x * .67], 1)


def brass(notes, a, z, d0, d1, seed, tail=.5):
    """Horns and trombones: the louder, the brighter, which is what tells brass from anything else."""
    n = int((z - a + tail) * SR)
    t, rnd = np.arange(n) / SR, np.random.default_rng(seed)
    d = np.interp(t, (0, .16, .5, max(.51, z - a)), (d0, d0 * 1.08, d0 * .96, d1)) * swell(t, .07 + .22 * (1 - min(1, d0)), z - a, tail) ** .6
    res = np.zeros((n, 2))
    for name in notes.split():
        for _ in range(3):
            f = hz(name) * 2 ** ((rnd.normal(0, .045) - .45 * np.exp(-t / .035)) / 12) * (1 + .0013 * drift(n, 2., int(rnd.integers(1e9))))
            x = saw(f, rnd.random())
            p = rnd.uniform(.35, .85) * math.pi / 2
            res[:, 0] += x * math.cos(p)
            res[:, 1] += x * math.sin(p)
    for i in (0, 1):
        x = res[:, i] / (np.std(res[:, i]) + 1e-9)
        rows = [shaped(x, lambda q, c=c: (.25 + peaks((430, 420, 1.), (1100, 900, .75))(q)) * np.maximum(q / 250., 1.) ** .5 * band(38, 12000)(q) / (1 + (q / c) ** 2.2)) for c in (330., 850., 2200., 6000.)]
        at = np.clip(d, 0, 1) * 2.999
        res[:, i] = sum(r * np.clip(1 - np.abs(at - k), 0, 1) for k, r in enumerate(rows)) * force(d)
    return res * .30


VOWEL = dict(oo=((300, 90, 1.), (640, 140, .32), (2300, 500, .03)), ah=((620, 160, 1.), (1080, 200, .6), (2500, 500, .14), (3300, 700, .07)))


def choir(notes, a, z, d0, d1, seed, vowel='ah', tail=1.2, voices=7):
    """Many throats on a few notes, none of them quite together."""
    n = int((z - a + tail) * SR)
    t, rnd = np.arange(n) / SR, np.random.default_rng(seed)
    d = np.interp(t, (0, z - a), (d0, d1))
    res = np.zeros((n, 2))
    for name in notes.split():
        for _ in range(voices):
            f = hz(name) * 2 ** (rnd.normal(0, .08) / 12.) * (1 + .0035 * drift(n, 1.2, int(rnd.integers(1e9))) + .0050 * tone(rnd.uniform(4.6, 5.8), n / SR + .001, rnd.random() * 6)[:n] * np.clip((t - .3) / 1.2, 0, 1))
            late = rnd.uniform(0, .12)
            x = saw(f, rnd.random()) * (1 + .12 * drift(n, 2, int(rnd.integers(1e9)))) * np.clip((t - late) / .3, 0, 1)
            p = rnd.uniform(.1, .9) * math.pi / 2
            res[:, 0] += x * math.cos(p)
            res[:, 1] += x * math.sin(p)
    env = force(d) * swell(t, .5, z - a, tail)
    for i in (0, 1):
        x = res[:, i] / (np.std(res[:, i]) + 1e-9)
        x = shaped(x + .10 * noise(n, band(400, 5000), seed + 3 + i), lambda q: peaks(*VOWEL[vowel])(q) * band(90, 7000)(q))
        res[:, i] = x / (np.std(x) + 1e-9) * env
    return res * .17


def modes(n, f0, rows, glide=0.):
    t = np.arange(n) / SR
    bend = 1 + glide * np.exp(-t / .03)
    return sum(g * tone(f0 * r * bend) * np.exp(-t / s) for r, g, s in rows)


def drum(d, seed):
    """A skin as wide as a door, struck with a padded club."""
    n = int(2.6 * SR)
    t = np.arange(n) / SR
    x = modes(n, 50. + 2. * np.random.default_rng(seed).random(), ((1., 1., .62), (1.59, .75, .38), (2.14, .52, .27), (2.65, .36, .20), (3.5, .26, .13), (4.6, .15, .08)), .55)
    x += noise(n, band(110, 900 + 2600 * d), seed) * np.exp(-t / .024) * (.35 + .6 * d)
    x *= force(d) * .62 * np.clip(t / .002, 0, 1)
    return np.stack([x * .72, x * .69], 1)


def kettle(name, d, seed):
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    x = modes(n, hz(name), ((1., 1., 1.1), (1.504, .62, .8), (1.742, .18, .4), (2., .36, .6), (2.245, .14, .35), (2.494, .12, .3)), .02)
    x += noise(n, band(150, 1200 + 2800 * d), seed) * np.exp(-t / .018) * (.12 + .5 * d)
    x *= force(d) * .55 * np.clip(t / .003, 0, 1)
    return np.stack([x * .64, x * .77], 1)


def gong(d, seed):
    """Low first, then the shimmer blooms out of it."""
    n = int(7 * SR)
    t, rnd = np.arange(n) / SR, np.random.default_rng(seed)
    res = np.zeros((n, 2))
    for _ in range(80):
        f = 52. * 2 ** (rnd.random() * 6.1)
        up = .01 + .42 * max(0., math.log2(f / 120.)) / 4.5
        x = tone(f, n / SR + .001, rnd.random() * 6)[:n] * (1 - np.exp(-t / up)) * np.exp(-t / (3.4 * (150. / f) ** .42)) * rnd.random() * (120. / f) ** .30
        p = rnd.random() * math.pi / 2
        res += x[:, None] * np.array([math.cos(p), math.sin(p)])
    return res / np.max(np.abs(res)) * force(d) * .5 * np.clip((7 - t) / 1.5, 0, 1)[:, None]


def rush(a, z, d, seed):
    """Cymbals that grow and are caught."""
    n = int((z - a) * SR)
    u = np.linspace(0, 1, n)
    env = (np.exp(4.2 * u) - 1) / (math.exp(4.2) - 1) * np.clip((1 - u) * (z - a) / .03, 0, 1) * force(d) * .11
    return np.stack([noise(n, lambda q: band(1700, 12000)(q) * (1 + peaks((3300, 300, 1.), (5100, 500, 1.), (7600, 700, .8))(q)), seed + i) * env for i in (0, 1)], 1)


def harp(name, d, seed):
    """A plucked string: a burst of noise goes round and loses its edge."""
    f = hz(name)
    wait = int(SR / f - .5)
    n = int(3.6 * SR)
    p = np.random.default_rng(seed).uniform(-1, 1, wait)
    p = np.convolve(np.concatenate([p[-6:], p]), np.ones(7) / 7, 'valid')[:wait] * (.6 - .2 * d) + p * (.12 + .4 * d)  # a finger, not a pick
    p -= np.roll(p, wait // 4)
    lose = math.exp(-1. / f / 1.6)
    rows = []
    for _ in range(n // wait + 2):
        rows.append(p)
        p = lose * .5 * (p + np.concatenate([p[-1:], p[:-1]]))
    x = np.concatenate(rows)
    x = np.interp(np.arange(n) * f * (wait + .5) / SR, np.arange(len(x)), x)  # and in tune
    x = shaped(x, lambda q: peaks((190, 240, 1.), (420, 420, .8), (1200, 1400, .5))(q) * band(45, 9000)(q))
    x = x / (np.std(x[:SR // 2]) + 1e-9) * force(d) * .34 * np.clip((n - np.arange(n)) / (.5 * SR), 0, 1)
    k = np.clip(.5 - math.log2(f / 220.) * .12, .2, .8) * math.pi / 2
    return np.stack([x * math.cos(k), x * math.sin(k)], 1)


# ---------------------------------------------------------------- the score
S, L = cue.start, cue.LINES
CHORDS = ('D2 A2 D3 F3', 'A1 E2 C3 E3', 'Bb1 F2 D3 F3', 'G1 D2 Bb2 D3', 'C2 G2 C3 E3', 'A1 E2 A2 C#3')
TUNE = ('F3', 'E3', 'F3', 'D3', 'E3', 'C#3')


def score():
    """[(player, second, arguments)]"""
    res = []

    def play(who, at, *args, **more):
        res.append((who, at, args, more))

    def held(who, *rows, **more):
        for a, z, notes, d0, d1 in rows:
            play(who, a, notes, a, z, d0, d1, **more)

    def alone(d, *line):
        play(cello, line[0][0], line, d)

    def roll(name, a, z, d0, d1):
        k = 0
        while a + k * .068 < z:
            play(kettle, a + k * .068 + .008 * (k % 3), name, d0 + (d1 - d0) * k * .068 / (z - a))
            k += 1

    # Someone lies there, gets up and looks up: the tune, whole, on one string
    v = S('Rise') - 3.
    held(strings, (.6, v + 4.2, 'D1 D2 A2', .16, .20))
    for t, name, d in ((2.2, 'D5', .30), (3.1, 'A4', .24), (4.2, 'D4', .20)):
        play(harp, t, name, d)
    alone(.44, (v + 4.2, v + 6.1, 'D3'), (v + 6.1, v + 7., 'E3'), (v + 7., v + 9.2, 'F3'), (v + 9.2, v + 10., 'G3'), (v + 10., v + 12., 'A3'), (v + 12., v + 12.8, 'Bb3'), (v + 12.8, v + 15., 'A3'))
    held(strings, (v + 4.2, v + 7., 'D2 A2 F3', .17, .22), (v + 7., v + 9.2, 'Bb1 F2 D3', .22, .24), (v + 9.2, v + 10., 'G1 D2 Bb2', .24, .24), (v + 10., v + 12., 'A1 F2 C3', .25, .27),
         (v + 12., v + 12.8, 'Bb1 G2 D3', .26, .25), (v + 12.8, S('Hang') + .4, 'A1 E2 C#3', .24, .26))
    # It hangs there asleep: slow chords of a choir with closed mouths, and higher with every picture
    h, w, c, x = S('Hang'), S('Web'), S('Claw'), S('Scar')
    rows = ((h, h + 4.3, 'D2 A2 D3 F3', 'D4 F4 A4', .30), (h + 4.3, w, 'Bb1 F2 D3', 'D4 F4 Bb4', .33), (w, w + 3., 'G1 D2 Bb2', 'D4 G4 Bb4', .34), (w + 3., c, 'A1 E2 C3', 'E4 A4 C5', .36), (c, x, 'Bb1 F2 D3', 'F4 Bb4 D5', .38),
            (x, x + 3.5, 'G1 D2 G2 Bb2', 'G4 Bb4 D5', .40), (x + 3.5, S('Fall') - .05, 'A1 E2 A2', 'E4 A4 C#5', .44))
    for a, z, low, high, d in rows:
        held(strings, (a, z, low, d, d + .03), tail=.5)
        held(choir, (a, z, high, d - .06, d), vowel='oo', tail=.5)
        play(harp, a, low.split()[0], d)
    # Behind the visitor again: one high string, and it lets go. Nothing until it strikes, nothing after that
    held(strings, (S('Fall'), cue.FALLS + .3, 'A5 E6', .10, .20))
    for t in (.6, 1.02, 2.2, 2.62):
        play(kettle, S('Fall') + t, 'D2', .22)
    held(strings, (cue.FALLS + .3, cue.HIT - .1, 'A5 Bb5 E6', .20, .80), shake=True, tail=.05)
    play(rush, cue.FALLS + .3, cue.FALLS + .3, cue.HIT - .06, .8)
    play(drum, cue.HIT, 1.)
    play(gong, cue.HIT, 1.)
    held(brass, (cue.HIT, cue.HIT + 1.2, 'D2 A2 D3', 1., .5), tail=.4)
    held(strings, (S('Still') + 1., S('Eye') + 2.4, 'D1 D2', .12, .18))
    y = cue.TRACKS['EyeA'][1][0]
    for t in (0., .46, 1.7, 2.16, 3.4, 3.86, 4.8, 5.2):  # a heart
        play(kettle, y + t, 'D2', .22 + .03 * t)
    held(strings, (y, S('Stand'), 'A5 Bb5', .06, .24), shake=True)
    # It gets up: six long bars, the tune in the brass; the last two are the wings
    def third(i, r, bar, low):
        root, fifth, _, high = CHORDS[i].split()
        for k, name in enumerate((root, root, fifth, root, high[:-1] + '2', fifth)):
            play(short, r + k / 6. * bar, name, low + (.10 if k in (0, 4) else 0.))
    r = cue.RISE
    bar = (cue.STOOD - r) / 4.
    held(strings, (S('Stand'), r, 'A1 A2 E3', .26, .40))
    for i in range(4):
        third(i, r + i * bar, bar, .34 + .06 * i)
    g, u = S('Groom'), S('Spread')
    held(strings, (cue.STOOD, g + 5., 'D2 A2 D3 F3', .50, .34), (g + 5., g + 8.4, 'Bb1 F2 D3', .32, .30), (g + 8.4, u, 'G1 D2 Bb2', .30, .40))
    alone(.40, (g + 3.4, g + 5., 'A3'), (g + 5., g + 7., 'F3'), (g + 7., g + 8.4, 'G3'), (g + 8.4, g + 10.6, 'D3'))
    wide = 2.4
    for i in (4, 5):
        third(i, u + .9 + (i - 4) * wide, wide, .70)
    play(rush, u - 1.6, u - 1.6, u + .88, .7)
    top = u + .9 + 2 * wide  # both are open
    play(drum, top, 1.)
    play(gong, top, .8)
    held(strings, (top, top + 3.4, 'D2 A2 D3 F3 A3 D4 A4 D5', .96, .5), (top + 3.4, S('Foot') + .4, 'D2 A2 D3', .42, .30), tail=.6)
    held(brass, (top, top + 3., 'D2 A2 D3 F3', .92, .4), tail=.6)
    held(choir, (top, top + 3.4, 'D3 A3 D4 F4', .86, .4), tail=.8)
    for i, (chord, high) in enumerate(zip(CHORDS, ('A4', 'C5', 'D5', 'Bb4 D5', 'E5 G5', 'E5 A5'))):
        t, d = r + i * bar, .46 + .09 * i
        if i > 3:
            t, bar = u + .9 + (i - 4) * wide, wide
        held(strings, (t, t + bar, chord, d, d + .07), tail=.35)
        held(strings, (t, t + bar, high, d - .10, d), shake=i > 3, tail=.35)
        held(brass, (t, t + bar - .04, '%s %s%d %s' % (TUNE[i], TUNE[i][:-1], int(TUNE[i][-1]) - 1, chord.split()[0]), d, d * .92), tail=.25)
        if i > 1:
            held(choir, (t, t + bar, ('F3 Bb3 D4', 'D3 G3 Bb3 D4', 'E3 G3 C4 E4', 'E3 A3 C#4 E4')[i - 2], d - .1, d + .02), tail=.5)
        play(drum, t, d + .05)
        play(drum, t + bar * 2 / 3, d - .16)
        if i > 2:
            play(drum, t + bar * 5 / 6, d - .22)
    roll('A2', top - wide, top, .25, .75)
    # It speaks, and walks
    for _, _, t, _ in cue.STRIDES:
        if S('Foot') < t < S('Tail'):
            play(drum, t, .34)
    gap = [(L[i][1] + L[i + 1][0]) / 2 for i in range(len(L) - 1)]
    held(strings, (S('Foot') + .4, gap[0], 'D2 A2', .17, .17), (gap[0], gap[1], 'Bb1 F2 D3', .17, .18), (gap[1], gap[2], 'G1 D2 Bb2', .18, .18), (gap[2], gap[3], 'D2 A2 F3', .19, .19), (gap[3], gap[4] - .9, 'A1 F2 C3', .19, .20),
         (gap[4] - .9, gap[4] + 1.1, 'Bb1 G2 D3', .22, .20), (gap[4] + 1.1, gap[5] - .9, 'Bb1 F2 D3', .18, .20), (gap[5] - .9, gap[5] + 1.1, 'F2 C3 A3', .20, .17))
    alone(.36, (gap[2] - .6, gap[2] + .1, 'A2'), (gap[2] + .1, gap[2] + 1.5, 'D3'))
    alone(.42, (gap[4] - 1., gap[4] - .1, 'F3'), (gap[4] - .1, gap[4] + .5, 'E3'), (gap[4] + .5, gap[4] + 2.2, 'D3'))
    held(choir, (gap[4] + 1.3, gap[5] - .9, 'D4 F4', .15, .19), vowel='oo')
    alone(.42, (gap[5] - 1., gap[5] + .1, 'A3'), (gap[5] + .1, gap[5] + .7, 'G3'), (gap[5] + .7, gap[5] + 2.1, 'F3'))
    # A lullaby
    m, e = gap[5] + 1.1, S('Name') - 4.2
    bar = (e - m) / 4.
    for i, notes in enumerate(('F2 C3 F3 A3 C4 A3', 'D2 A2 D3 F3 A3 F3', 'Bb1 F2 Bb2 D3 F3 D3', 'A1 E2 A2 C#3 E3 C#3')):
        for k, name in enumerate(notes.split()):
            play(harp, m + (i + k / 6.) * bar + .012 * (k % 2), name, (.30 if k == 0 else .22) + .02 * (k == 4))
        held(strings, (m + i * bar, m + (i + 1) * bar, ' '.join((notes.split()[0], notes.split()[1], notes.split()[3])), .13, .14))
    alone(.36, (gap[6] - .6, gap[6] + .15, 'A3'), (gap[6] + .15, gap[6] + 1.4, 'F3'))
    alone(.38, (e - .75, e, 'E3'), (e, e + 2.4, 'D3'))
    # The other eye
    play(harp, e, 'D2', .36)
    z = S('Name')
    held(strings, (e + .4, z - .1, 'A5 D6', .05, .16))
    held(strings, (e + 1.6, z - .03, 'D4 Eb4 D5 Eb5', .10, .78), shake=True, tail=.1)
    held(strings, (e + 1.6, z - .03, 'A1 A2 E3', .20, .80), tail=.1)
    held(brass, (e + 2.4, z - .03, 'A2 E3', .24, .74), tail=.1)
    roll('A2', e + 2.2, z, .16, .85)
    play(rush, e + 1.6, e + 1.6, z - .02, .85)
    # Everyone
    times = [z + t for t in (0., 1.9, 3.8, 5.7, 7.3, 8.6)] + [cue.END - .1]
    for i in range(5):
        t, u, k = times[i], times[i + 1], (0, 1, 2, 3, 5)[i]
        root = CHORDS[k].split()[0]
        lead = ('F4 F5', 'E4 E5', 'F4 F5', 'D4 D5', 'C#4 C#5')[i]
        held(strings, (t, u, CHORDS[k] + ' ' + lead, .94, .90), tail=.35)
        held(brass, (t, u - .04, ' '.join((root, TUNE[k], CHORDS[k].split()[1])), .92, .84), tail=.25)
        held(choir, (t, u, ('D3 A3 D4 F4', 'E3 A3 C4 E4', 'D3 F3 Bb3 F4', 'D3 G3 Bb3 D4', 'E3 A3 C#4 E4')[i], .84, .84), tail=.5)
        play(drum, t, .95 if i in (0, 2) else .78)
        if i < 4:
            play(drum, t + (u - t) * .75, .5)
    play(gong, z, .8)
    roll('A2', times[4], times[5], .3, .8)
    held(strings, (times[5], times[6], 'D1 D2 A2 D3 A3 D4 A4 D5', .92, .42), tail=.1)
    held(brass, (times[5], times[6] - .8, 'D2 A2 D3', .90, .34))
    held(choir, (times[5], times[6], 'D3 A3 D4', .80, .40), tail=.1)
    play(drum, times[5], 1.)
    play(gong, times[5], .55)
    return res


SEND = {strings: .42, short: .30, cello: .50, brass: .40, choir: .60, drum: .34, kettle: .40, gong: .30, rush: .35, harp: .55}


def render():
    """The whole of it, stereo, with the hall it is played in."""
    rows = score()

    def one(job):
        i, (who, at, args, more) = job
        return who, at, who(*args, seed=10 + 37 * i, **more)
    mix = Mix()
    with ThreadPoolExecutor(8) as pool:
        for who, at, x in pool.map(one, enumerate(rows)):
            mix.add(x, at, 1., 0., SEND[who])
    return mix.dry + cave(mix.wet, 4., 61) * .55


def spectrum(x):
    """Decibels below 20 Hz and in the bands 20, 90, 400, 2000 to 9000 Hz."""
    p = np.abs(np.fft.rfft(x)) ** 2 / len(x) ** 2 * 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return ' '.join('%6.1f' % (10 * math.log10(np.sum(p[(f >= lo) & (f < hi)]) + 1e-12)) for lo, hi in ((0, 20), (20, 90), (90, 400), (400, 2000), (2000, 9000)))


def probe():
    """Every player alone, softly and loudly: how loud, how bright."""
    for d in (.25, .9):
        for name, x in (('strings low', strings('D2 A2 F3', 0, 4, d, d, 1)), ('strings high', strings('A4 D5', 0, 4, d, d, 1)), ('shaken', strings('A4 D5', 0, 4, d, d, 1, shake=True)), ('cello', cello(((0, 2, 'D3'), (2, 4, 'F3')), d, 1)),
                        ('brass', brass('F3 F2', 0, 4, d, d, 1)), ('choir', choir('D3 A3 D4', 0, 4, d, d, 1)), ('short', short('D2', d, 1)), ('drum', drum(d, 1)), ('kettle', kettle('A2', d, 1)), ('gong', gong(d, 1)), ('harp', harp('D3', d, 1))):
            print('%.2f %-13s peak %.2f   %s' % (d, name, np.max(np.abs(x)), spectrum(x[:, 0])))


if __name__ == '__main__':
    if sys.argv[1:] == ['probe']:
        sys.exit(probe())
    whole = render()
    os.makedirs(WORK, exist_ok=True)
    print('%d rows, peak %.2f' % (len(score()), np.max(np.abs(whole))))
    for i, (name, first) in enumerate(cue.SHOTS):
        x = whole[int(first * SR):int(cue.shot_end(i) * SR)]
        print('%-8s %6.1f s  %6.1f dB   %s' % (name, first, 20 * math.log10(np.std(x) + 1e-9), spectrum(x[:, 0])))
    save(os.path.join(WORK, 'score.wav'), whole / np.max(np.abs(whole)) * .9)
