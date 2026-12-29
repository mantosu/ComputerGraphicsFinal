"""The sound of the waking of Aldreth apart from its voice; called by sound.py mix. Everything is computed: noise, resonances, falling pitches.

What strikes sounds when the picture shows it (events.py), from where the lens sees it, and as late as sound is over that distance.
"""
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import aldreth_cue as cue
import events
import score
import views
from score import saw, tone
from sound import CINE, MOVIE, N, SR, T, WORK, Mix, band, cave, drift, heard, line, noise, peaks, read, right, save, shaped

S, BLANK = cue.start, cue.WHITE[1]
QUIET = ((0., 1.), (BLANK - 2., 1.), (BLANK, .1), (S('Alone'), .22), (S('Behind'), .6), (S('Profile'), .8), (cue.END, .8))


def fade(n, up, down):
    e = np.ones(n)
    a, z = min(n, int(up * SR)), min(n, int(down * SR))
    if a:
        e[:a] *= .5 - .5 * np.cos(np.linspace(0, np.pi, a))
    if z:
        e[-z:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, z))
    return e


def gone(n, *rates):
    """Decay that begins fast and ends slowly: (share, seconds) each."""
    t = np.arange(n) / SR
    return sum(k * np.exp(-t / s) for k, s in rates)


def ears(t, x, y, z=0.):
    """(delay, gain, pan) of something on the stage, for the lens of that moment."""
    eye, (_, _, yaw), _ = views.view(views.shot_at(min(t, cue.END - .01)), min(t, cue.END - .01))
    dx, dy = x - eye[0], y - eye[1]
    far = math.sqrt(dx * dx + dy * dy + (z - eye[2]) ** 2)
    side = math.sin(math.atan2(dy, dx) - math.radians(yaw))
    return far / 34300., 1. / (1. + far / 3500.), .75 * side


# ---------------------------------------------------------------- single sounds
def blow(hard, seed, wet=True):
    """Some tons of stone into knee-deep water."""
    n = int((1.6 + 1.8 * hard) * SR)
    t = np.arange(n) / SR
    rnd = np.random.default_rng(seed)
    f = (34 + 14 * rnd.random()) + 60 * np.exp(-t / .05)
    x = 1.0 * tone(f) * np.exp(-t / (.16 + .22 * hard))
    x += .55 * noise(n, band(60, 420), seed) * gone(n, (.8, .05), (.2, .3))
    x += .30 * noise(n, band(500, 3600), seed + 1) * gone(n, (.9, .012), (.12, .09))
    if wet:
        x += .30 * noise(n, band(500, 5200), seed + 2) * np.clip(t / .06, 0, 1) * gone(n, (.7, .28), (.3, .8))
    return x * hard ** .7


def thunder(seed, near):
    n = int(7 * SR)
    x = noise(n, band(24, 170), seed) * gone(n, (.55, .5), (.45, 2.1)) * (1 + .7 * drift(n, 5, seed))
    x += near * .55 * noise(n, band(300, 5000), seed + 1) * gone(n, (1., .05), (.25, .22)) * (1 + .8 * drift(n, 40, seed + 2))
    return x


def breath(out_, seconds, seed, near):
    """A chest the size of a house, drawing or letting go."""
    n = int(seconds * SR)
    u = np.linspace(0, 1, n)
    shape = np.sin(np.pi * u ** (.75 if out_ else 1.35)) ** 1.5
    low = noise(n, peaks((95, 60, 1.), (210, 120, .6), (430, 200, .22)), seed)
    top = noise(n, peaks((620, 320, .7), (1250, 700, .35), (2600, 1500, .16)), seed + 1)
    x = (low + (.35 + .45 * near) * top) * shape * (1 + .22 * drift(n, 22, seed + 2))
    if out_:  # it rattles at the end of a breath
        f = 31 + 5 * drift(n, 3, seed + 3)
        x += .8 * near * np.maximum(0, tone(f)) ** 6 * noise(n, band(80, 900), seed + 4) * np.clip((u - .3) * 3, 0, 1) * (1 - u) ** .7
    return x


def roar():
    """Six seconds: two throats of different size, breath torn by both, and a scream on top that breaks."""
    n = int(6.2 * SR)
    t = np.arange(n) / SR
    rough = 1 + .035 * drift(n, 45, 1) + .06 * drift(n, 9, 2)
    f = np.interp(t, (0, .5, 1.1, 2.6, 4.2, 6.2), (46, 88, 104, 92, 68, 38)) * rough
    env = np.interp(t, (0, .25, .9, 1.4, 3.6, 5.0, 6.2), (0, .30, .95, 1., .85, .35, 0)) ** 1.2
    throat = saw(f) + .8 * saw(f * .5, .3) + .55 * saw(f * 1.507, .1)
    torn = noise(n, band(70, 5200), 3) * (.30 + .9 * np.maximum(0, tone(f * .5)) ** 2)
    raw = shaped(np.tanh(1.6 * (throat * .55 + torn * .75)), lambda q: (np.clip(q, 40, 5000) / 200.) ** .75)  # a small loudspeaker plays no lows: the size has to be heard in the middle too
    # The mouth opens: the resonances wander up and back again. Three fixed throats, one fading into the other
    open_ = np.interp(t, (0, .5, 1.3, 3.4, 5.), (0, .4, 1., .9, .1))
    shut = shaped(raw, peaks((150, 90, 1.), (340, 160, .7), (900, 400, .18)))
    half = shaped(raw, peaks((210, 120, 1.), (560, 260, .9), (1250, 500, .42), (2500, 900, .15)))
    wide = shaped(raw, peaks((260, 150, .9), (760, 330, 1.), (1500, 600, .65), (2900, 1200, .34), (4300, 1500, .15)))
    x = shut * np.clip(1 - 2 * open_, 0, 1) + half * (1 - np.abs(2 * open_ - 1)) + wide * np.clip(2 * open_ - 1, 0, 1)
    high = f * 6.02 * (1 + .02 * drift(n, 70, 4))
    x += .16 * shaped(np.tanh(2.5 * (tone(high) + .5 * tone(high * 1.49) + .8 * noise(n, band(800, 5000), 5))), band(600, 5200)) * np.interp(t, (0, .7, 1.2, 3., 3.8), (0, 0, 1., .7, 0)) * (1 + .6 * drift(n, 28, 6))
    x += 1.0 * noise(n, band(24, 85), 7) * .8 + .8 * tone(f * .25)
    x *= env
    return np.tanh(1.5 * x / np.std(x) * .45)


# ---------------------------------------------------------------- the layers
def plink(n, f0):
    """One drop."""
    u = np.arange(n) / SR
    return tone(f0 * (1 + .35 * (1 - np.exp(-u / .02)))) * np.exp(-u / .045) * np.clip(u / .002, 0, 1)


def bed(mix):
    """The cave itself: air, water that laps and drips, and the fire near the visitor."""
    level = line(QUIET)
    for side in (-1, 1):
        x = noise(N, band(38, 240), 10 + side) * (.6 + .4 * drift(N, .15, 12 + side)) * .020 + noise(N, band(260, 1300), 14 + side) * (.5 + .5 * drift(N, .23, 16 + side)) * .0036
        x += noise(N, band(300, 1700), 18 + side) * np.maximum(0, drift(N, .8, 20 + side)) ** 2 * .008
        mix.add(x * level, 0, 1., .8 * side, .1)
    rnd = np.random.default_rng(31)
    t = 2.9
    while t < cue.END - 3:
        if not (BLANK - 2. < t < BLANK + 1. or cue.RISE - 2. < t < S('Speak')):
            mix.add(plink(int(.35 * SR), rnd.uniform(700, 1700)), t, .012 * rnd.uniform(.4, 1.), rnd.uniform(-.9, .9), .9)
        t += rnd.exponential(3.4) + .8
    for i, (t, x, y, _) in enumerate(cue.DRIPS):  # the ones whose rings are seen
        late, gain, pan = ears(t, x, y)
        mix.add(plink(int(.35 * SR), 900 + 130 * (i * 3 % 5)), t + late, .040 * gain, pan, .8)
    # The fire, as near as each picture has it
    near = dict(Lie=1., Undo=.55, Sky=.3, Above=.5, Alone=.3, Behind=.28, Roar=.14, Speak=.18, Last=.35, Name=.14)
    near = line([row for name, first in cue.SHOTS for row in ((first, near.get(name, 0.)), (cue.stop(name) - .02, near.get(name, 0.) * (.05 if name == 'Sky' else 1.)))])
    x = noise(N, band(90, 480), 40) * (.55 + .45 * drift(N, 7, 41)) * .016 + noise(N, band(900, 5200), 42) * (.5 + .5 * drift(N, 11, 43)) * .0035
    clicks = np.zeros(N)
    at = rnd.integers(0, N, int(cue.END * 9))
    clicks[at] = rnd.standard_normal(len(at)) * rnd.random(len(at)) ** 3
    x += shaped(clicks, peaks((1900, 900, 1.), (4200, 1700, .8), (760, 300, .4))) * 1.5
    mix.add(x * near, 0, 1., -.35, .12)


def undoing(mix):
    """The first fall, heard the way it is seen: backwards, every blow drawn in to the moment it was struck."""
    film = np.linspace(cue.UNDO[0], cue.UNDO[1], 4000)
    fallen = np.array([events.back(t) for t in film])
    for i, (e, x, y, hard) in enumerate(events.hits(False)):
        t = float(np.interp(-e, -fallen, film))
        late, gain, pan = ears(t, x, y)
        y_ = blow(hard, 200 + 5 * i)[::-1] * .9
        y_ = y_[-int(1.5 * SR):] * np.linspace(0, 1, min(len(y_), int(1.5 * SR))) ** 1.5
        mix.add(y_, t - len(y_) / SR, .30 * gain, pan, .5)
    long = cue.UNDO[1] - cue.UNDO[0] + 1.4
    n = int(long * SR)
    t = np.linspace(0, long, n)
    grind = noise(n, band(45, 260), 60) * (1 + .6 * drift(n, 14, 61)) * .10 + noise(n, band(400, 2200), 62) * np.maximum(0, drift(n, 9, 63)) ** 2 * .05
    mix.add(grind * np.interp(t, (0, 1.4, 3.6, long - 2.6, long), (0, .5, 1., .7, 0)), cue.UNDO[0] - .3, 1., 0., .4)
    # Air drawn in, until the picture is blank and everything stops
    n = int(6. * SR)
    t = np.linspace(0, 1, n)
    mix.add(noise(n, band(300, 6000), 64) * .040 * t ** 3.4 * fade(n, 1., .04), BLANK - 6., 1.5, 0., .25)


def presence(mix):
    """What stands in the mist: a depth one feels rather than hears, and a breath that is not the visitor's."""
    level = line(((0, 0), (S('Alone') + 1., 0), (S('Behind') + 4., .6), (S('Profile'), 1.), (cue.RISE, 1.1), (S('Roar'), .8), (S('Roar') + 1., .2), (S('Speak'), .5), (S('Night'), .6), (S('Eye'), .9), (cue.END - 2, .7), (cue.END, 0)))
    mix.add(noise(N, band(24, 75), 73) * .034 * level, 0, 1., 0., .1)  # no note: the notes are the music's
    # Breath, with the chest that is seen: it fills while sin(2 pi t / BREATH) climbs
    for k in range(int(cue.END / cue.BREATH) + 1):
        t = (k - .25) * cue.BREATH
        if S('Behind') + 3. < t < cue.END - 5. and not cue.ROAR - 6. < t < cue.ROAR + 5. and not any(a - 1.5 < t + 3. < z for a, z, _ in cue.LINES):
            shot = cue.SHOTS[views.shot_at(t + 2.)][0]
            near = dict(Hide=.8, Profile=1., Night=1., Eye=1.).get(shot, .22)
            mix.add(breath(False, 2.7, 300 + k, near), t + .3, .030 + .075 * near, 0., .35)
            mix.add(breath(True, 3.7, 340 + k, near), t + 3.5, .040 + .110 * near, 0., .35)
    # An eye: a lid as heavy as a door
    for t, gain in ((cue.TRACKS['EyeA'][1][0], 1.), (cue.TRACKS['EyeB'][1][0], .9)):
        n = int(2.4 * SR)
        u = np.arange(n) / SR
        x = tone(44 + 26 * np.exp(-u / .2)) * np.exp(-u / .5) * np.clip(u / .05, 0, 1) * .26 + noise(n, band(160, 1500), 75) * np.maximum(0, drift(n, 11, 76)) * np.exp(-((u - .6) / .4) ** 2) * .05
        mix.add(x, t, gain, 0., .6)


def ground(mix):
    """It gets up: the bed of the lake, stone against stone, and the lake running off its sides."""
    heave = np.interp(T, np.arange(0, cue.END, .05), [cue.at(cue.HEAVE, t) for t in np.arange(0, cue.END, .05)])
    for side in (-1, 1):
        mix.add(noise(N, band(17, 62), 80 + side) * (1 + .5 * drift(N, 6, 82 + side)) * heave * .23, 0, 1., .5 * side, .15)
    groan = np.zeros(N)
    for k, f in enumerate((71., 118., 190., 305.)):
        f_ = f * (1 + .16 * drift(N, .9, 90 + k))
        groan += np.maximum(0, tone(f_)) ** 5 * noise(N, band(60, 1500), 95 + k) * np.maximum(0, drift(N, 1.4, 99 + k)) / (1 + k * .5)
    mix.add(groan * heave * .16, 0, 1., 0., .5)
    r = cue.RISE
    pour = line(((r + .4, 0), (r + 2.5, .7), (r + 6., .8), (r + 9., .40), (r + 13., .10), (r + 16., 0)))
    for side in (-1, 1):
        mix.add((noise(N, band(350, 5200), 104 + side) * (1 + .35 * drift(N, 13, 106 + side)) * .024 + noise(N, band(110, 420), 108 + side) * .030) * pour, 0, 1., .7 * side, .3)
    for i, (t, x, y, hard) in enumerate(events.hits()):
        late, gain, pan = ears(t, x, y)
        mix.add(blow(hard, 400 + 5 * i), t + late, .62 * gain, pan, .45)
    for i, (t, x, y, hard) in enumerate(views.footfalls()):
        late, gain, pan = ears(t, x, y)
        if hard > .3:  # a foot as heavy as a house, and the water that runs back into its print
            mix.add(blow(hard, 600 + 5 * i), t + late, 1.1 * gain, pan, .5)
            n = int(1.9 * SR)
            mix.add(noise(n, band(400, 4200), 640 + i) * np.sin(np.pi * np.linspace(0, 1, n) ** .6) ** 2 * (1 + .5 * drift(n, 16, 660 + i)), t + late + .35, .050 * gain, pan, .4)
        else:
            n = int(.5 * SR)
            u = np.arange(n) / SR
            mix.add(noise(n, band(350, 3600), 680 + i) * np.clip(u / .03, 0, 1) * np.exp(-u / .11) + .5 * noise(n, band(120, 700), 690 + i) * np.exp(-u / .06), t + late, .85 * hard * gain, pan, .6)


def wings(mix):
    """Air under two hundred metres of skin."""
    s = np.arange(0, cue.END, .02)
    speed = np.abs(np.gradient(np.array([cue.wing(0, t, 2) for t in s]), .02))
    v = np.interp(T, s + .12, speed)
    for side in (-1, 1):
        x = noise(N, band(45, 260), 120 + side) * .34 + noise(N, band(260, 1700), 122 + side) * .11
        flap = 1 + .6 * drift(N, 8, 124 + side) * np.clip(v * 2, 0, 1)
        mix.add(x * flap * np.clip(v, 0, 1.2) ** 1.25, 0, .8, .8 * side, .3)


def cry(mix):
    mix.add(breath(False, 1.9, 130, 1.) * 1.0, cue.ROAR - 2.4, .26, 0., .3)
    x = roar()
    mix.add(x, cue.ROAR - .75, .62, 0., .42)
    n = len(x)
    for side in (-1, 1):  # wide: the same throat heard again from either wall
        mix.add(shaped(x, band(90, 2600)) * fade(n, .02, .5), cue.ROAR - .75 + .017 + .009 * side, .20, .95 * side, .5)
    for i, t in enumerate(cue.BOLTS):
        mix.add(thunder(140 + 3 * i, 1. if i else .5), t + (.55 if i == 0 else .22), (.20, .30, .20, .27)[i], (-.2, -.5, .5, -.1)[i], .5)


def visitor(mix):
    """Wet cloth; the steps are in ground()."""
    lo, hi = cue.GETS_UP
    n = int((hi - lo + .6) * SR)
    x = noise(n, band(500, 4200), 150) * np.maximum(0, drift(n, 3.2, 151)) ** 1.5 * .012 * fade(n, .3, .4)
    mix.add(x, lo - .1, 1., 0., .35)


def rms(x):
    return 20 * math.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


MUSIC = .66  # the orchestra beside everything else


def main():
    mix = Mix()
    playing = ThreadPoolExecutor(1)
    music = playing.submit(score.render)
    for layer in (bed, undoing, presence, ground, wings, cry, visitor):
        layer(mix)
    said = read(os.path.join(CINE, 'voice.wav'))[0][:, 0]
    said = np.pad(said, (0, max(0, N - len(said))))[:N]
    with open(os.path.join(CINE, 'voice.json')) as f:
        loud = json.load(f)
    talk = np.interp(T, np.arange(len(loud['loud'])) / loud['fps'], np.minimum(1, loud['loud']))
    hop = SR // 20
    slow = np.convolve(np.maximum.reduceat(talk, np.arange(0, N, hop)), np.hanning(17) / np.hanning(17).sum(), 'same')
    duck = 1 - .62 * np.clip(np.interp(np.arange(N), np.arange(len(slow)) * hop, slow) * 1.6, 0, 1)  # everything else makes room for its words

    silent = np.ones(N)  # the blank picture has no sound at all
    a, z = int(BLANK * SR), int((BLANK + 1.) * SR)
    silent[a:z] = 0
    silent[a - SR // 50:a] = np.linspace(1, 0, SR // 50)  # cut at once it would click
    silent[z:z + SR] = np.linspace(0, 1, SR) ** 2
    echo = cave(mix.wet)
    # The hand on the fader: a roar next to a drop of water is more than a room can play
    hand = 10 ** (line(((0, 11), (cue.UNDO[0], 11), (cue.UNDO[0] + 3., 2), (BLANK, 2), (BLANK + .1, 15), (S('Behind'), 14), (S('Behind') + 4., 9), (S('Profile'), 7), (S('Spires'), 3), (cue.RISE + 5., 0), (S('Come') - 1., 0),
                        (S('Come') + 1., 2), (S('Speak') + 3., 6), (S('Dead'), 8), (S('Eye'), 8), (S('Name'), 3), (cue.END, 5))) / 20)

    def bright(q):
        return band(26, 16000, .3)(q) * (.75 + 1.7 / (1 + (420. / np.maximum(q, 1.)) ** 2))
    around = (mix.dry + echo * .8) * (duck * silent * hand)[:, None]
    around = np.stack([shaped(around[:, i], bright) for i in (0, 1)], 1)
    played = music.result() * (MUSIC * (1 - .35 * (1 - duck) / .62) * silent)[:, None]  # it was written around the words and has to give way only a little
    around += played
    voice = Mix()
    voice.add(said, 0, 2.3, 0., .26)
    spoken = voice.dry + cave(voice.wet, 3., 9) * .34
    spoken = np.stack([shaped(spoken[:, i], lambda q: band(45, 12000)(q) * (1 + .5 / (1 + ((q - 2400.) / 1300.) ** 2))) for i in (0, 1)], 1)
    whole = around + spoken

    gain = .86 / np.percentile(np.abs(whole[int(cue.ROAR * SR):int((cue.ROAR + 4.) * SR)]), 99.5)
    whole = np.tanh(whole * gain * 1.05) * .92
    whole *= np.interp(T, (0, 1.5, cue.END - 1.4, cue.END - .1), (0, 1, 1, 0))[:, None]
    os.makedirs(MOVIE, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    save(os.path.join(MOVIE, 'Aldreth_sound.wav'), whole)
    print('gain %.2f, peak %.2f' % (gain, np.max(np.abs(whole))))
    for i, (name, first) in enumerate(cue.SHOTS):
        x = whole[int(first * SR):int(cue.shot_end(i) * SR)]
        parts = [rms(shaped(x[:, 0], band(lo, hi))) for lo, hi in ((20, 90), (90, 400), (400, 2000), (2000, 9000))]
        print('%-8s %6.1f s  %6.1f dB   music %6.1f   lows %6.1f  %6.1f  %6.1f  %6.1f highs' % ((name, first, rms(x), rms(played[int(first * SR):int(cue.shot_end(i) * SR)] * gain)) + tuple(parts)))
    clear = band(300, 3400)
    paths = []
    for i, (a, z, words) in enumerate(cue.LINES):
        cut = slice(int(a * SR), int((z + .4) * SR))
        paths.append(os.path.join(WORK, 'mixed%d.wav' % i))
        save(paths[-1], whole[cut].mean(1))
        print('line %d: %.1f dB above everything else' % (i, rms(shaped(spoken[cut].mean(1), clear)) - rms(shaped(around[cut].mean(1), clear))))
    got = heard(paths, 'listen_mix')
    print('understood in the mix: %.0f%%  %s' % (100 * sum(right(w, g) for (_, _, w), g in zip(cue.LINES, got)) / len(cue.LINES), ' | '.join(got)))
