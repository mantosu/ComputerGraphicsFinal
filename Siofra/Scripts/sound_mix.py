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
from score import tone
from sound import CINE, MOVIE, N, SR, T, WORK, Mix, band, cave, drift, heard, line, noise, peaks, read, right, save, shaped

S = cue.start
QUIET = ((0., .7), (S('Hang'), .8), (cue.FALLS, .5), (cue.HIT, .2), (S('Still') + 2., .6), (cue.END, .8))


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


def plunge(seed):
    """All of it at once into the same water: the blow, the wall of water that goes up, the rain it comes back as."""
    n = int(9 * SR)
    t = np.arange(n) / SR
    x = 1.3 * tone(27 + 70 * np.exp(-t / .09)) * np.exp(-t / .7)
    x += .9 * noise(n, band(40, 300), seed) * gone(n, (.7, .18), (.3, 1.4))
    x += .5 * noise(n, band(300, 2600), seed + 1) * gone(n, (.8, .05), (.2, .5))
    x += .42 * noise(n, band(350, 5200), seed + 2) * np.clip(t / .12, 0, 1) * gone(n, (.6, .9), (.4, 2.6))
    x += .26 * noise(n, band(900, 9000), seed + 3) * np.interp(t, (0, 1.3, 2.6, 4.2, 9.), (0, .15, 1., .5, 0)) * (1 + .4 * drift(n, 9, seed + 4))
    return x * fade(n, .002, 1.)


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
        if not (cue.FALLS - 1. < t < cue.HIT + 6. or cue.RISE - 2. < t < S('Foot')):
            mix.add(plink(int(.35 * SR), rnd.uniform(700, 1700)), t, .012 * rnd.uniform(.4, 1.), rnd.uniform(-.9, .9), .9)
        t += rnd.exponential(3.4) + .8
    for i, (t, x, y, _) in enumerate(cue.DRIPS):  # the ones whose rings are seen
        late, gain, pan = ears(t, x, y)
        mix.add(plink(int(.35 * SR), 900 + 130 * (i * 3 % 5)), t + late, .040 * gain, pan, .8)
    # The fire, as near as each picture has it
    near = dict(Lie=.8, Rise=.5, Hang=.15, Fall=.25, Still=.1, Under=.12, Last=.35, Shroud=.4, Name=.14)
    near = line([row for name, first in cue.SHOTS for row in ((first, near.get(name, 0.)), (cue.stop(name) - .02, near.get(name, 0.)))])
    x = noise(N, band(90, 480), 40) * (.55 + .45 * drift(N, 7, 41)) * .016 + noise(N, band(900, 5200), 42) * (.5 + .5 * drift(N, 11, 43)) * .0035
    clicks = np.zeros(N)
    at = rnd.integers(0, N, int(cue.END * 9))
    clicks[at] = rnd.standard_normal(len(at)) * rnd.random(len(at)) ** 3
    x += shaped(clicks, peaks((1900, 900, 1.), (4200, 1700, .8), (760, 300, .4))) * 1.5
    mix.add(x * near, 0, 1., -.35, .12)


def falling(mix):
    """Nothing holds it any more: the air it falls through, and what it falls into."""
    a, z = cue.FALLS, cue.HIT
    n = int((z - a + .25) * SR)
    u = np.arange(n) / SR / (z - a)
    for side in (-1, 1):
        x = noise(n, band(55, 480), 60 + side) * u ** 2 * .34 + noise(n, band(420, 2600), 62 + side) * u ** 3 * .16
        flap = 1 + .7 * drift(n, 13, 64 + side)  # loose skin in the wind
        mix.add(x * flap * fade(n, .1, .2), a, .9, .7 * side, .35)
        mix.add(plunge(700 + 10 * side), z + .06 + .013 * (side + 1), .62, .6 * side, .5)
    for i, (t, x, y, hard) in enumerate(events.crash()):
        late, gain, pan = ears(t, x, y)
        mix.add(blow(hard, 400 + 5 * i), t + .3 * late, .55 * gain, pan, .45)


def presence(mix):
    """What hangs there: a depth one feels rather than hears, and a breath that is not the visitor's."""
    level = line(((0, .3), (S('Rise') + 6., .4), (S('Hang'), 1.), (cue.FALLS, 1.), (cue.HIT, .2), (S('Eye'), .3), (S('Stand'), 1.), (cue.STOOD, .8), (S('Foot'), .5), (S('Shroud'), .8), (cue.END - 2, .7), (cue.END, 0)))
    mix.add(noise(N, band(24, 75), 73) * .034 * level, 0, 1., 0., .1)  # no note: the notes are the music's
    # Breath, with the chest that is seen: it fills while sin(2 pi lung / BREATH) climbs, and between the fall and the eye there is none
    clock = np.arange(0, cue.END, .05)
    lung = np.array([cue.lung(t) for t in clock])
    for k in range(int(lung[-1] / cue.BREATH) + 1):
        t = float(np.interp((k - .25) * cue.BREATH, lung, clock)) if k else 0.
        if S('Rise') < t < cue.END - 5. and not cue.FALLS - 5. < t < S('Eye') and not any(a - 1.5 < t + 3. < z for a, z, _ in cue.LINES):
            shot = cue.SHOTS[views.shot_at(t + 2.)][0]
            near = dict(Hang=.5, Web=.6, Claw=.8, Scar=1., Eye=1., Groom=.7, Shroud=.6).get(shot, .22)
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
    for i, (t, x, y, hard) in enumerate(views.footfalls()):
        late, gain, pan = ears(t, x, y)
        if hard > .3:  # a foot as heavy as a house, and the water that runs back into its print
            mix.add(blow(hard, 600 + 5 * i), t + late, (.34 if S('Foot') < t < S('Tail') + 4. else 1.1) * gain, pan, .5)  # it speaks while it walks, and must be understood
            n = int(1.9 * SR)
            mix.add(noise(n, band(400, 4200), 640 + i) * np.sin(np.pi * np.linspace(0, 1, n) ** .6) ** 2 * (1 + .5 * drift(n, 16, 660 + i)), t + late + .35, .050 * gain, pan, .4)
        else:
            n = int(.5 * SR)
            u = np.arange(n) / SR
            mix.add(noise(n, band(350, 3600), 680 + i) * np.clip(u / .03, 0, 1) * np.exp(-u / .11) + .5 * noise(n, band(120, 700), 690 + i) * np.exp(-u / .06), t + late, .85 * hard * gain, pan, .6)


def wings(mix):
    """Air under two hundred metres of skin."""
    s = np.arange(0, cue.END, .02)
    way = np.array([cue.wing(0, t, 2) for t in s])
    speed = np.abs(np.gradient(way, .02, axis=0)) @ np.array((1., .15, .2, .2, .8))
    v = np.interp(T, s + .12, speed)
    for side in (-1, 1):
        x = noise(N, band(45, 260), 120 + side) * .34 + noise(N, band(260, 1700), 122 + side) * .11
        flap = 1 + .6 * drift(N, 8, 124 + side) * np.clip(v * 2, 0, 1)
        mix.add(x * flap * np.clip(v, 0, 1.2) ** 1.25, 0, .8, .8 * side, .3)


def habits(mix):
    """What it does with itself: it shakes the water off, scratches its shoulder, trails its tail."""
    s = np.arange(0, cue.END, .02)
    whip = np.abs(np.gradient(np.array([cue.shaking(t) for t in s]), .02))
    v = np.interp(T, s + .15, whip / whip.max())
    for side in (-1, 1):  # sheets of water, and skin that slaps against itself
        mix.add((noise(N, band(500, 6000), 130 + side) * .20 + noise(N, band(70, 420), 132 + side) * .30) * v ** 1.6 * (1 + .5 * drift(N, 17, 134 + side)), 0, .6, .7 * side, .35)
    for i, (t, takes, pose) in enumerate(row for row in cue.NECKS['A'][1:] if row[2] is cue.NIBBLES):  # teeth over scales
        for k in range(5):
            n = int(.22 * SR)
            u = np.arange(n) / SR
            mix.add(noise(n, peaks((340, 160, .8), (900, 300, 1.), (2300, 900, .5)), 140 + 7 * i + k) * np.maximum(0, tone(np.full(n, 46. + 5 * k))) ** 3 * np.sin(np.pi * u / u[-1]) ** .7, t + .45 + .19 * k, .30, .1, .4)
    row = np.array(views.points()['spots']['tail14'])
    clock = np.arange(len(row)) / 10.
    speed = np.hypot(np.gradient(row[:, 0], .1), np.gradient(row[:, 1], .1)) * 12. * np.clip((.30 - row[:, 2]) / .15, 0, 1) * ((clock > S('Foot')) & (clock < S('Shroud')))
    v = np.interp(T, clock, np.convolve(np.clip(speed / 6., 0, 1), np.hanning(9) / np.hanning(9).sum(), 'same'))
    close = line(((0, .3), (S('Tail') - .01, .3), (S('Tail'), 1.), (S('Last') - .01, 1.), (S('Last'), .3)))
    for side in (-1, 1):
        mix.add((noise(N, band(300, 4200), 160 + side) * .055 + noise(N, band(90, 380), 162 + side) * .05) * v * close * (1 + .45 * drift(N, 11, 164 + side)), 0, 1., .5 * side, .3)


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
    for layer in (bed, falling, presence, ground, wings, habits, visitor):
        layer(mix)
    said = read(os.path.join(CINE, 'voice.wav'))[0][:, 0]
    said = np.pad(said, (0, max(0, N - len(said))))[:N]
    with open(os.path.join(CINE, 'voice.json')) as f:
        loud = json.load(f)
    talk = np.interp(T, np.arange(len(loud['loud'])) / loud['fps'], np.minimum(1, loud['loud']))
    hop = SR // 20
    slow = np.convolve(np.maximum.reduceat(talk, np.arange(0, N, hop)), np.hanning(17) / np.hanning(17).sum(), 'same')
    duck = 1 - .62 * np.clip(np.interp(np.arange(N), np.arange(len(slow)) * hop, slow) * 1.6, 0, 1)  # everything else makes room for its words

    echo = cave(mix.wet)
    # The hand on the fader: such a fall next to a drop of water is more than a room can play
    hand = 10 ** (line(((0, 12), (S('Rise'), 12), (S('Hang'), 9), (S('Fall'), 8), (cue.FALLS + .5, 4), (cue.HIT - .05, 0), (cue.HIT + 4., 2), (S('Still') + 2., 8), (S('Eye'), 11), (S('Stand'), 8), (cue.RISE + 2., 2), (cue.STOOD, 2), (S('Groom') + 5., 5),
                        (S('Spread') + 2., 1), (S('Spread') + 6., 3), (S('Foot'), 2), (S('Under'), 2), (S('Tail'), 5), (S('Last'), 8), (S('Name'), 3), (cue.END, 5))) / 20)

    def bright(q):
        return band(26, 16000, .3)(q) * (.75 + 1.7 / (1 + (420. / np.maximum(q, 1.)) ** 2))
    around = (mix.dry + echo * .8) * (duck * hand)[:, None]
    around = np.stack([shaped(around[:, i], bright) for i in (0, 1)], 1)
    played = music.result() * (MUSIC * (1 - .35 * (1 - duck) / .62))[:, None]  # it was written around the words and has to give way only a little
    around += played
    voice = Mix()
    voice.add(said, 0, 2.3, 0., .26)
    spoken = voice.dry + cave(voice.wet, 3., 9) * .34
    spoken = np.stack([shaped(spoken[:, i], lambda q: band(45, 12000)(q) * (1 + .5 / (1 + ((q - 2400.) / 1300.) ** 2))) for i in (0, 1)], 1)
    whole = around + spoken

    gain = .86 / np.percentile(np.abs(whole[int(cue.HIT * SR):int((cue.HIT + 4.) * SR)]), 99.5)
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
