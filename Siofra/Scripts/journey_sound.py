"""What one hears while one walks oneself, cut from the same recordings as the sound of the film. Needs numpy; writes SourceAssets/JourneySounds/*.wav.

    python -E -P journey_sound.py [steps places fog touch film]

S_StepStone, S_StepCave, S_StepWet   six single steps of each kind; the game picks one when a foot comes down
S_AirBank, S_AirRoad, S_AirCave      what the three places sound like, each without a beginning or an end
S_AirWater                           the same for the water of the first, heard only near it
S_Fog                                going through the mist of a gate
S_Touch                              the hand on the antlers, until everything is white
S_Film                              the sound of the film from the moment one is in the mist (Through), as ancestor_sound.py mixed it
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ancestor_cue as cue  # noqa: E402
import ancestor_sound as film  # noqa: E402
import recordings  # noqa: E402
import sound  # noqa: E402
from sound import SR, Mix, band, cave, save, shaped  # noqa: E402

OUT = os.path.join(HERE, '..', 'SourceAssets', 'JourneySounds')
LOOP = 24.  # seconds
level = film.level


def put(name, x, peak=None):
    if peak:
        x = x * level(peak) / np.abs(x).max()
    save(os.path.join(OUT, name + '.wav'), x)
    print('%-13s %5.1f s  peak %5.1f dB  on average %5.1f dB' % (name, len(x) / SR, 20 * np.log10(np.abs(x).max() + 1e-9), film.db(x)))


def echoing(make, seconds, wet=.6):
    """What make(mix) adds, with the echo of the cave, so many seconds of it."""
    mix = Mix()
    make(mix)
    return (mix.dry + cave(mix.wet) * wet)[:int(seconds * SR)]


def faded(x, seconds):
    k = int(seconds * SR)
    x = x.copy()
    x[-k:] *= np.cos(np.linspace(0, np.pi / 2, k))[:, None] ** 2
    return x


# ---------------------------------------------------------------- steps
def steps():
    boots, tunnel = recordings.load('boots').mean(1), recordings.load('tunnel')
    wade, horse = recordings.clean('wade'), recordings.clean('horse')
    for i in range(6):
        at, long = film.BOOTS[i]
        boot = film.piece(boots, film.begins(boots, at), long, 1.08 + .012 * i, band(45, 9000))
        put('S_StepStone%d' % i, faded(echoing(lambda m: m.add(boot, 0, send=.16), .9), .4), -9.)
        at, long = film.TUNNEL[i]
        hall = film.piece(tunnel, film.begins(tunnel, at), long, 1.02, band(95, 9000, .25), fall=.7)

        def inside(m):
            m.add(boot, 0, .55, send=.20)
            m.add(hall, 0, .8, send=.20)
        put('S_StepCave%d' % i, faded(echoing(inside, 1.7), .8), -9.)
        at, long = film.WADE[(2 * i) % len(film.WADE)]
        foot = film.piece(wade, film.begins(wade, at), long, 1.10 + .015 * i, band(120, 9000), .004, .6)
        at, long = film.HORSE[i]
        deep = film.piece(horse, at, long, 1.1, band(150, 2500), .02, .75)

        def water(m):
            m.add(foot, 0, 1., send=.20)
            m.add(deep, 0, .35, send=.20)
        put('S_StepWet%d' % i, faded(echoing(water, 1.2), .5), -11.)


# ---------------------------------------------------------------- places
def endless(x):
    """The first LOOP seconds; what comes after them is laid over the beginning, so that nothing is heard where it starts again."""
    n, k = int(LOOP * SR), int(3 * SR)
    y, w = x[:n].copy(), np.sin(np.linspace(0, np.pi / 2, k))[:, None]
    y[:k] = y[:k] * w + x[n:n + k] * w[::-1]
    return y


def lapping(m, seed, dense, lo, hi, gain):
    """The river at its bank, bubble by bubble, as in ancestor_sound.water()."""
    long = LOOP + 5
    n, rnd = int(long * SR), np.random.default_rng(seed)
    for side in (-1, 1):
        times = np.cumsum(rnd.exponential(1 / dense, int(long * dense)))
        swell = np.interp(times, np.linspace(0, long, 50), rnd.random(50))
        times = times[(times < long - .1) & (rnd.random(len(times)) < .30 + .70 * swell)]
        x = film.bubbles(n, times, lo, hi, seed + 10 + side)
        m.add(x / np.percentile(np.abs(x), 99.9) * level(gain), 0, 1., .75 * side, .25)


def drops(m, seed):
    rnd, t, k = np.random.default_rng(seed), .4, 0
    while t < LOOP + 4:
        x = film.bubbles(int(.5 * SR), (.004, .05 + .05 * rnd.random()), 900, 2100, seed + 50 + k)
        m.add(x / (np.abs(x).max() + 1e-9), t, level(-29 + rnd.uniform(-9, 0)), rnd.uniform(-.9, .9), .95)
        t, k = t + rnd.exponential(1.9) + .7, k + 1


def places():
    n = int((LOOP + 5) * SR)

    def bank(m):
        m.add(film.loop('Starter_Wind06', n, 11, 1.6, band(70, 1800)), 0, level(-34), send=.3)

    def water(m):  # over the wind, and only where there is water: SiofraJourney.cpp
        lapping(m, 60, 34., 330, 2300, -25)
        drops(m, 400)

    def road(m):
        m.add(film.loop('Starter_Wind05', n, 1, curve=band(110, 5000)), 0, level(-34), send=.25)
        m.add(film.loop('Starter_Wind06', n, 2, curve=band(120, 4000)) * (.6 + .4 * sound.drift(n, .15, 3))[:, None], 0, level(-35), send=.25)

    def hall(m):
        m.add(film.loop('Starter_Wind06', n, 4, 2.6, band(45, 420)), 0, level(-36), send=.35)
        m.add(film.loop('Steam01', n, 7, 3.2, band(90, 1300)) * (.75 + .25 * sound.drift(n, .5, 8))[:, None], 0, level(-40), send=.45)
        drops(m, 500)
    for name, make in (('S_AirBank', bank), ('S_AirWater', water), ('S_AirRoad', road), ('S_AirCave', hall)):
        put(name, endless(echoing(make, LOOP + 3.5)) * 1.6)


def swelling(u, up, top, down):
    """From nothing at up to full at top, slowly gone until down."""
    rise = np.clip((u - up) / (top - up), 0, 1)
    fall = np.clip((down - u) / (down - top), 0, 1)
    return np.where(u < top, rise ** 2 * (3 - 2 * rise), fall ** 2.2)


def fog():
    """Through the mist of a gate: it draws breath, closes over whoever walks into it with a deep rush, and lets go of them in a long hiss."""
    n = int(5.4 * SR)
    u = np.arange(n) / SR

    def make(m):
        # One wind, whose brightness goes up quickly and comes down slowly: each part of it has its own time
        for k, (lo, hi, up, top, down, gain) in enumerate(((60, 190, .0, 1.15, 4.6, -20.), (190, 520, .0, 1.05, 4.2, -17.), (520, 1300, .15, 1.12, 3.6, -16.),
                                                           (1300, 3200, .45, 1.18, 3.0, -19.), (3200, 8000, .70, 1.22, 2.4, -25.))):
            wind = film.loop('Starter_Wind05' if k % 2 else 'Starter_Wind06', n, 20 + k, 1. if k > 1 else 1.7, band(lo, hi, .3))
            m.add(wind * (level(gain) * swelling(u, up, top, down))[:, None], 0, send=.35)
        # Steam played backwards is drawn in; then the same steam escapes
        steam = film.slowed(film.TAPE['Steam01'][int(.3 * SR):int(2.0 * SR)].mean(1), 1.25)
        drawn = sound.shaped(steam[::-1], band(700, 7000))[-int(1.2 * SR):]
        drawn = drawn / np.abs(drawn).max() * np.linspace(0, 1, len(drawn)) ** 2.6
        m.add(drawn, 0., level(-13.), -.15, .3)
        away = film.loop('Steam01', n, 31, 1.6, band(450, 5200))
        m.add(away * (level(-20.) * swelling(u, 1.1, 1.35, 4.8))[:, None], 0, send=.6)
        # What rings in it: the wind in three narrow pipes, a fifth and a ninth above a deep C sharp
        pipe = film.loop('Starter_Wind05', n, 33, 1.3, sound.peaks((138.6, 5, 1.), (207.7, 6, .7), (311.1, 8, .42), (622.3, 12, .10)))
        m.add(pipe * (level(-21.) * swelling(u, .35, 1.6, 5.0) * (1 + .22 * sound.drift(n, 5., 12)))[:, None], 0, send=.7)
        m.add(film.blow(2.9, 120), .85, level(-14.), send=.3)
    put('S_Fog', faded(echoing(make, 7.2, .7), 2.6), -5.)


def touch():
    """The hand on the antlers. TOUCH and MEETS in build_ancestor_road.py: it lies on them after 4.27 s, all is white after 7.85 s."""
    n, meets = int(8.6 * SR), 4.27
    u = np.arange(n) / SR

    def make(m):
        m.add(film.loop('Starter_Wind06', n, 41, 2.6, band(45, 420)) * (level(-36.) * np.interp(u, (0, 1, 7.6, 8.2), (0, 1, 1, 0)))[:, None], 0, send=.35)
        fire = film.loop('Fire01', n, 42, 1.7, lambda q: band(70, 3000)(q) * (1 + (q / 260.) ** 2) ** .25)
        m.add(fire * level(np.interp(u, (0, 1, meets, 5.3, 7.7, 7.95), (-70, -31, -28, -24, -16, -80)))[:, None], 0, send=.4)
        sparks = film.loop('Fire_Sparks01', n, 45, 1.3, band(700, 7000))
        m.add(sparks * level(np.interp(u, (0, 1, meets, 7.7, 7.95), (-70, -36, -33, -24, -80)))[:, None], 0, send=.45)
        # Everything holds its breath just before; then skin on old horn, and something far below answers
        hush = film.loop('Steam01', n, 43, 3.2, band(120, 1500))
        m.add(hush * (level(-26.) * swelling(u, 2.4, meets - .12, meets + .35))[:, None], 0, send=.5)
        boots = recordings.load('boots').mean(1)
        m.add(film.piece(boots, film.begins(boots, film.BOOTS[1][0]), .34, 1.9, band(60, 900)), meets - .02, level(-22.), 0., .4)
        m.add(film.blow(3.4, 95), meets + .03, level(-13.), send=.55)
        ring = film.loop('Starter_Wind05', n, 44, 1.3, sound.peaks((138.6, 4, 1.), (207.7, 5, .6), (415.3, 7, .30)))
        m.add(ring * (level(-27.) * swelling(u, meets, 7.7, 8.5))[:, None], 0, send=.7)
        # The same fire takes a breath, then a blow without an edge
        k = int(3.6 * SR)
        v = np.arange(k) / SR
        m.add(film.loop('Fire01', k, 9, .8, band(120, 5200)) * (level(-17) * np.minimum(v / 2.2, 1) ** 2.4 * np.exp(-np.maximum(0, v - 2.4) / .35))[:, None], 5.4, send=.5)
        m.add(film.blow(2.6), 7.75, level(-9), send=.4)
    put('S_Touch', faded(echoing(make, 12.), 3.), -4.)


def cut_film():
    x, rate = sound.read(os.path.join(sound.MOVIE, 'Ancestor_sound.wav'))
    x = x[int(cue.start('Through') * SR):].copy()
    k = int(.8 * SR)
    x[:k] *= np.sin(np.linspace(0, np.pi / 2, k))[:, None]
    put('S_Film', x)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    every = dict(steps=steps, places=places, fog=fog, touch=touch, film=cut_film)
    for one in sys.argv[1:] or every:
        every[one]()
