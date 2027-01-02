"""What one hears while one fights and what the keeper of the realm does, cut from real recordings (engine_sounds.py, recordings.py). Needs numpy; writes SourceAssets/JourneySounds/S_<name><i>.wav.

    python -E -P -X utf8 fight_sound.py [name ...]

SiofraBits.cpp plays one of the numbered ones at random, so whatever is heard often has several. S_Battle goes round without an end.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ancestor_sound as film  # noqa: E402
import engine_sounds as real  # noqa: E402
import journey_sound as js  # noqa: E402
import recordings  # noqa: E402
import sound  # noqa: E402
from sound import SR, band, shaped  # noqa: E402

level, piece, slowed, blow = film.level, film.piece, film.slowed, film.blow
KEPT = {}


def tape(name):
    """One of the engine's recordings, one channel."""
    if name not in KEPT:
        KEPT[name] = real.load(name, SR).mean(1)
    return KEPT[name]


METAL = ['Footstep_Metal_Catwalk_Land0%d' % i for i in (1, 3, 5)]
PAIN = ['HoffmanEfforts_PainMedium_0%d' % i for i in (1, 2, 3)]


def peak(x):
    return x / (np.abs(x).max() + 1e-12)


def bent(x, rate):
    """Played at a pace that changes: rate, one number for every sample that comes out."""
    at = np.cumsum(rate)
    return np.interp(at[at < len(x) - 1], np.arange(len(x)), x)


def rush(name, at, long, lo, hi, top=.45, fast=(.7, 1.9), sharp=2.2):
    """Air that something is drawn through: a stretch of recorded wind or fire that swells and is gone, its pitch highest where it is loudest."""
    n = int(long * SR)
    u = np.linspace(0, 1, n)
    bell = np.where(u < top, np.sin(np.pi / 2 * u / top) ** sharp, np.cos(np.pi / 2 * (u - top) / (1 - top)) ** (sharp * .8))
    x = bent(np.roll(tape(name), -int(at * SR)), fast[0] + (fast[1] - fast[0]) * bell)
    x = np.pad(x, (0, max(0, n - len(x))))[:n]
    return peak(shaped(peak(x), band(lo, hi)) * bell)


def struck(x, slow=1., lo=40, hi=16000, long=None, fall=.7):
    """A recording of something that strikes, from the stroke on."""
    a = film.begins(x, max(0., np.argmax(np.abs(x)) / SR - .02))
    return piece(x, a, long or len(x) / SR - a - .01, slow, band(lo, hi), .0008, fall)


def steel(i, slow=.62, lo=1100):
    """An edge that rings: feet that landed on an iron walk, quicker, without their weight; and sparks."""
    x = struck(tape(METAL[i % 3]), slow + .05 * (i % 4), lo, 15000, fall=.92)
    y = struck(tape('Smash_MetalTowerFall_Spark'), .45 + .04 * (i % 3), 2600, 16000, .7, .9)
    n = max(len(x), len(y))
    return peak(np.pad(x, (0, n - len(x))) + .32 * np.pad(y, (0, n - len(y))))


def mud(i, slow=1.):
    """Something wet that gives way."""
    wade, horse = recordings.clean('wade'), recordings.clean('horse')
    at, long = film.WADE[(3 * i + 1) % len(film.WADE)]
    a = piece(wade, film.begins(wade, at), min(long, .34), slow * (.86 + .05 * (i % 4)), band(180, 7000), .001, .85)
    at, long = film.HORSE[(2 * i) % len(film.HORSE)]
    c = piece(horse, at, min(long, .4), slow * .9, band(150, 3200), .004, .8)
    n = max(len(a), len(c))
    return peak(np.pad(a, (0, n - len(a))) + .45 * np.pad(c, (0, n - len(c))))


def thud(i, slow=1.5, hi=900):
    return struck(tape('Footstep_Rock_Land01'), slow * (1 + .06 * (i % 3 - 1)), 40, hi)


def throat(i, slow, deep=.8, lo=60, hi=3400):
    """Those of mud: a man in pain, so much slower that he is none any more, and under it the chest of a bull elk."""
    x = piece(tape(PAIN[i % 3]), .0, .62, slow, band(lo, hi), .02, .5)
    elk = slowed(shaped(recordings.load('elk2')[int((1.9 + .5 * (i % 4)) * SR):int((3.4 + .5 * (i % 4)) * SR)].mean(1), band(70, 620, .25)), slow * .62)[:len(x)]
    u = np.linspace(0, 1, len(elk))
    y = x.copy()
    y[:len(elk)] += deep * peak(elk * np.sin(np.pi * u ** .6) ** 1.2)
    steam = tape('Steam01')[int((.6 + .7 * i) * SR):][:len(x)]
    return peak(y + .22 * peak(shaped(steam, sound.peaks((330, 160, 1.), (900, 300, .8), (2100, 800, .5)))) * np.sin(np.pi * np.linspace(0, 1, len(x)) ** .7))


def tone(seconds, seed, *rows):
    """The wind in narrow pipes: what sings here."""
    return film.loop('Starter_Wind05', int(seconds * SR), seed, 1.3, sound.peaks(*rows))


def many(name, count, make, seconds, wet=.35, top=-7., fade=.5):
    for i in range(count):
        js.put('S_%s%d' % (name, i), js.faded(js.echoing(lambda m: make(m, i), seconds, wet), min(fade, seconds * .6)), top)


# ---------------------------------------------------------------- strokes
def swings():
    def light(m, i):
        m.add(rush(('Starter_Wind05', 'SFX_Flame_01')[i % 2], 1.1 + 1.3 * i, .30 + .03 * (i % 3), 480, 5200 + 500 * (i % 3), .42, (.9, 2.3)), 0, 1., send=.12)
        m.add(rush('Steam01', .9 + 1.1 * i, .22, 2200, 9000, .5, (.9, 1.7)), .03, .28, send=.12)

    def heavy(m, i):
        m.add(rush('SFX_Flame_01', .2 + .5 * i, .58 + .05 * i, 110, 2600, .46, (.55, 1.5)), 0, 1., send=.2)
        m.add(rush('Starter_Wind05', 2.3 * i + .8, .50, 420, 4200, .5, (.8, 1.9)), .04, .55, send=.2)
    many('Swing', 6, light, .7, top=-13.)
    many('SwingBig', 4, heavy, 1.1, top=-10.)


def fast(x, long, bend=2.4):
    """Only its first moment, and gone at once."""
    n = min(len(x), int(long * SR))
    return peak(x[:n] * (1 - np.linspace(0, 1, n)) ** bend)


def bite(i):
    """The edge going in: the first hundredths of a second of a stone that breaks, bright and dry."""
    return fast(struck(tape(('Footstep_Rock_Land01', 'Collapse01', 'Collapse02')[i % 3]), .55 + .05 * (i % 4), 1400, 12000, fall=.9), .045, 1.8)


def punch(i, slow=1., hi=260, long=.20):
    """The weight behind it: the deep push of a mortar and nothing of its report."""
    return fast(struck(tape('MortarFirePlayer0%d' % (1 + i % 3)), slow * (1 + .05 * (i % 4 - 1.5)), 45, hi, fall=.9), long, 1.6)


def rip(i, long=.17, lo=700, hi=6500):
    """What gives way: wet, and torn into grains by the grit of falling stones."""
    wet = shaped(mud(i, .72), band(lo, hi))
    grit = np.abs(struck(tape('Collapse02' if i % 2 else 'Collapse01'), .7, 200, 5000, .5, .9))
    n = min(len(wet), len(grit))
    k = np.ones(48) / 48
    torn = np.convolve(grit[:n], k, 'same')
    return fast(peak(wet[:n]) * (.30 + peak(torn)), long, 1.5)


def strikes():
    # A cut into a body has no ring in it. Three things, one after the other within a twentieth of a second: the edge, the weight, what tears
    def hit(m, i):
        m.add(bite(i), 0, .62, send=.05)
        m.add(punch(i, .92), .004, 1., send=.05)
        m.add(rip(i), .014, .80, .12 * (i % 3 - 1), send=.10)

    def big(m, i):
        m.add(bite(i + 1), 0, .60, send=.08)
        m.add(punch(i, 1.25, 220, .34), .004, 1., send=.12)
        m.add(thud(i, 1.9, 420), .004, .60, send=.12)
        m.add(rip(i + 3, .30, 450, 6000), .016, .85, -.15, send=.16)
        m.add(rip(i + 5, .22, 900, 7500), .075, .45, .2, send=.18)

    def pierce(m, i):
        m.add(bite(i), 0, .55, send=.12)
        m.add(punch(i, 1.4, 200, .4), .006, 1., send=.2)
        m.add(rip(i + 1, .34, 400, 6000), .02, .95, send=.2)
        m.add(thud(i, 2.2, 420), .01, .7, send=.2)
        m.add(piece(tape('steam_burst04'), .0, 1.0, 1.35, band(500, 6500), .02, .8), .16, .22, send=.4)
        m.add(mud(i + 6, 1.1), .52, .5, send=.2)

    def ring(m, i):
        m.add(steel(i), 0, 1., send=.4)
        m.add(thud(i, 1.05, 1500), 0, .55, send=.2)

    def broken(m, i):
        m.add(struck(tape('Smash_CarImpactBridge'), 1.05, 60, 5200, 1.6, .9), 0, .8, send=.35)
        m.add(steel(i, .85, 800), 0, .5, send=.4)
        m.add(blow(1.1, 200), 0, .7, send=.3)

    def execute(m, i):
        """The last blow: a breath of air drawn in, then steel, flesh and a deep stroke that all other sounds make room for, and what hangs in the air after it."""
        t = .06
        m.add(blow(1.7 + .15 * i, 150), t, 1., send=.45)
        m.add(thud(i, 2.6, 520), t, 1., send=.3)
        m.add(steel(i, .92, 700), t - .02, .85, send=.5)
        m.add(struck(tape('Smash_CarImpactBridge'), 1.5, 45, 1500, 1.5, .8), t, .55, send=.45)
        for k in range(3):                                                              # it goes through
            m.add(mud(i * 2 + k, 1.25 + .25 * k), t + .03 + .09 * k, 1. - .2 * k, .25 * (k - 1), send=.18)
        x = tone(2.6, 64 + i, (69.3, 3, 1.), (103.8, 4, .8), (146.8, 4, .5), (207.7, 6, .25))
        u = np.linspace(0, 1, len(x))
        m.add(peak(x) * (np.minimum(u / .04, 1) * (1 - u) ** 1.8)[:, None], t, .7, send=.7)
        m.add(throat(i, 1.7, .6), t + .10, .45, send=.4)

    def tear(m, i):
        """The blade comes out again, and what follows it."""
        x = steel(i + 1, 1.3, 1600)
        m.add(x[::-1][-int(.34 * SR):] * np.linspace(0, 1, int(.34 * SR)) ** 1.6, 0, .55, send=.35)
        for k in range(4):
            m.add(mud(i + 3 * k, 1. + .2 * k), .16 + .10 * k, 1. - .17 * k, .3 * (k % 2 * 2 - 1), send=.2)
        wade = recordings.clean('wade')
        for k in range(3):                                                              # it falls on the ground
            at, long = film.WADE[(i * 2 + 3 * k) % len(film.WADE)]
            m.add(piece(wade, film.begins(wade, at), min(long, .3), 1.25, band(300, 9000), .002, .8), .42 + .17 * k, .5 - .1 * k, .3 * (k - 1), send=.2)
    many('Execute', 3, execute, 3.4, .55, -1.5, 1.6)
    many('Tear', 3, tear, 1.8, .4, -6., .9)
    many('Hit', 6, hit, .9, top=-7.)
    many('HitBig', 4, big, 1.4, top=-4.)
    many('Pierce', 2, pierce, 2.2, top=-3.5)
    many('Ring', 5, ring, 1.6, .5, -7.)
    many('Break', 3, broken, 2.4, .5, -4.)


def slams():
    def dry(m, i):
        m.add(blow(1.15 + .1 * i, 230), 0, 1., send=.35)
        m.add(struck(tape('Collapse01' if i % 2 else 'Collapse02'), 1.05 + .08 * i, 70, 5200, 1.7, .9), .01, .60, send=.35)
        m.add(thud(i, 2.3, 800), 0, .8, send=.3)

    def wet(m, i):
        horse = recordings.clean('horse')
        m.add(blow(1.05 + .1 * i, 230), 0, 1., send=.35)
        for k in range(3):
            at, long = film.HORSE[(i * 3 + k) % len(film.HORSE)]
            m.add(piece(horse, at, long, 1.2 - .1 * k, band(130, 5200), .004, .8), .015 + .11 * k, .9 - .22 * k, .3 * (k - 1), send=.3)
        m.add(mud(i, 1.4), 0, .7, send=.25)
    many('Slam', 4, dry, 2.6, .5, -3., 1.4)
    many('SlamWet', 4, wet, 2.4, .5, -3.5, 1.2)


def moves():
    boots, wade = recordings.load('boots').mean(1), recordings.clean('wade')

    def roll(m, i):
        m.add(rush('Smoke01', .4 + .6 * i, .50, 160, 2600, .4, (.9, 1.5)), 0, .75, send=.1)
        for k, (t, g) in enumerate(((.12, .8), (.34, .55), (.52, .95))):
            at, long = film.BOOTS[(i + 2 * k) % 6]
            m.add(piece(boots, film.begins(boots, at), long * .7, 1.25 - .1 * k, band(60, 5000)), t, g, send=.12)

    def splash(m, i):
        for k, (t, g) in enumerate(((.05, 1.), (.26, .7), (.48, .9))):
            at, long = film.WADE[(i * 2 + 3 * k) % len(film.WADE)]
            m.add(piece(wade, film.begins(wade, at), long, 1. + .1 * k, band(120, 8000), .004, .7), t, g, .2 * (k - 1), send=.16)
        m.add(mud(i, 1.3), .10, .6, send=.15)

    def drink(m, i):
        for k in range(4):
            at, long = film.WADE[(4 + k) % len(film.WADE)]
            m.add(piece(wade, film.begins(wade, at) + .05, .22, .62 + .05 * k, sound.peaks((520 + 90 * k, 160, 1.), (1150 + 120 * k, 300, .6), (2600, 900, .15))), .05 + .21 * k, .9, send=.12)
        x = tone(1.6, 60, (554.4, 9, 1.), (831.6, 11, .5), (1108.7, 14, .3))
        m.add(peak(x) * (np.sin(np.pi * np.linspace(0, 1, len(x)) ** .6) ** 2)[:, None], .75, .30, send=.6)

    def hurt(m, i):
        m.add(piece(tape(PAIN[i]), .0, .62, 1. + .03 * i, band(110, 7000), .004, .5), .03, .8, send=.22)
        m.add(thud(i, 1.4, 900), 0, .8, send=.15)

    def hurt_big(m, i):
        m.add(piece(tape(PAIN[(i + 1) % 3]), .0, .62, 1.12, band(90, 6500), .004, .5), .04, .8, send=.3)
        m.add(thud(i, 2., 700), 0, 1., send=.2)
        m.add(blow(.85, 230), 0, .5, send=.2)
    many('Roll', 4, roll, 1.1, top=-15.)
    many('RollWet', 4, splash, 1.4, top=-11.)
    many('Drink', 2, drink, 3., .6, -12., 1.4)
    many('Hurt', 3, hurt, 1.1, top=-9.)
    many('HurtBig', 3, hurt_big, 1.4, top=-7.)


# ---------------------------------------------------------------- those of mud
def voices():
    many('Growl', 4, lambda m, i: m.add(throat(i, 2.1 + .15 * (i % 3)), 0, 1., send=.4), 2.4, .5, -11., 1.)
    many('Grunt', 5, lambda m, i: m.add(throat(i + 1, 1.5 + .1 * (i % 3), .5)[:int(.8 * SR)] * np.linspace(1, 0, int(.8 * SR))[:len(throat(i + 1, 1.5 + .1 * (i % 3), .5))] ** .8, 0, 1., send=.3), 1.3, .4, -14., .6)

    def dies(m, i):
        x = throat(i, 2.7, .9)
        m.add(bent(x, np.linspace(1.15, .62, int(len(x) * 1.15))), 0, 1., send=.5)
        m.add(mud(i, 1.6), .9, .5, send=.3)
        m.add(piece(tape('Steam01'), 1. + i, 1.6, 1.4, band(300, 3800), .2, .8), .3, .18, send=.5)

    def roar(m, i):
        elk = recordings.load('elk1')[int(2.72 * SR):int(5.4 * SR)].mean(1)
        low = slowed(shaped(elk, band(300, 7000)), 3.4 + .3 * i)
        u = np.linspace(0, 1, len(low))
        m.add(peak(low * np.sin(np.pi * u ** .5) ** 1.1)[:int(3.6 * SR)], .05, .55, send=.6)
        m.add(throat(i, 3.4, 1.2, 40, 2600), 0, 1., send=.6)
        m.add(throat(i + 1, 2.9, 1., 40, 2200), .22, .7, -.3, send=.6)
        m.add(blow(2.2, 130), 0, .5, send=.5)
    many('Die', 4, dies, 3.2, .6, -9., 1.6)
    many('GruntBig', 4, lambda m, i: m.add(throat(i + 2, 2.4 + .1 * i, 1., 40, 2400), 0, 1., send=.4), 2., .5, -9., 1.)
    many('RoarBig', 2, roar, 5., .7, -3., 2.4)


def lights():
    def cast(m, i):
        m.add(rush('SFX_Missle_Ignite_01', .1 + .2 * i, .8, 300, 6000, .3, (.8, 1.5)), 0, .8, send=.4)
        x = tone(1.4, 70 + i, (415.3, 7, 1.), (622.3, 9, .6), (1244.5, 16, .35))
        m.add(peak(x) * (np.sin(np.pi * np.linspace(0, 1, len(x)) ** .5) ** 1.6)[:, None], 0, .5, send=.6)

    def burst(m, i):
        m.add(piece(tape('steam_burst04'), .0, 1.1, .9 + .1 * i, band(250, 9000), .001, .9), 0, .75, send=.4)
        m.add(thud(i, 1.6, 700), 0, .8, send=.3)
        x = tone(1.2, 80 + i, (622.3, 9, 1.), (932.3, 12, .6))
        m.add(peak(x) * np.linspace(1, 0, len(x))[:, None] ** 2.2, .02, .4, send=.6)
    many('Cast', 3, cast, 2., .6, -10., 1.)
    many('Burst', 3, burst, 2.2, .6, -7., 1.2)


# ---------------------------------------------------------------- what the keeper does
def keeper():
    def rest(m, i):
        x = tone(4.6, 62, (138.6, 4, 1.), (207.7, 5, .7), (311.1, 6, .5), (415.3, 8, .3))
        u = np.linspace(0, 1, len(x))
        m.add(peak(x) * (np.sin(np.pi * u ** .7) ** 1.5)[:, None], 0, .8, send=.7)
        m.add(film.breath(True, 2.4, 11, .5) / 6., .3, .5, send=.3)

    def pick_up(m, i):
        for k, (t, f) in enumerate(((0, 554.4), (.14, 830.6), (.30, 1108.7), (.46, 1661.2))):
            x = tone(1.9, 90 + k, (f, 7, 1.), (f * 2, 12, .25))
            m.add(peak(x) * (np.minimum(np.linspace(0, 1, len(x)) / .03, 1) * np.linspace(1, 0, len(x)) ** 2.4)[:, None], t, .6, .3 * (-1) ** k, send=.8)

    def knock(i, slow=1., long=.30):
        """Heavy timber that is struck: the blow is that of a boot on stone, the notes are those of a plank."""
        x = struck(tape('Footstep_Rock_Land01'), slow * (1 + .07 * (i % 3 - 1)), 50, 3600, long, .9)
        return peak(shaped(x, sound.peaks((118, 40, 1.), (265, 70, .75), (590, 130, .42), (1280, 320, .16))))

    def creak(seconds, seed, *rates):
        """Wood that sticks and slips on its hinge: the same small blow again and again, as often a second as rates say, (share of the time, times a second) ..., and the leaf sings to it."""
        rng = np.random.default_rng(seed)
        n = int(seconds * SR)
        grain = fast(knock(seed, .55, .05), .035, 2.)
        x, t = np.zeros(n + len(grain)), .01
        while t < seconds:
            u = t / seconds
            k = int(t * SR)
            x[k:k + len(grain)] += grain[:len(x) - k] * rng.uniform(.45, 1.) * (.55 + .45 * np.sin(17. * u + seed) ** 2)
            t += rng.normal(1., .10) / np.interp(u, *zip(*rates))
        x = shaped(x[:n], sound.peaks((205, 45, 1.), (430, 70, .9), (910, 130, .55), (1750, 300, .22), (3100, 700, .07)))
        return peak(x) * np.sin(np.pi * np.linspace(0, 1, n) ** .8) ** .55

    def door(m, i):
        """The bar comes out of its hold, two leaves of old wood swing slowly, and stop against the stone. SiofraKeeper.cpp: they begin to turn at .75 s and stand at 2.65."""
        m.add(piece(tape('Collapse02'), .5, .34, 1.25, sound.peaks((300, 140, 1.), (820, 260, .5), (1700, 500, .12)), .05, .5), .22, .34, send=.2)
        m.add(knock(0, 1.1), .50, .8, -.1, send=.25)
        m.add(knock(1, .9), .61, .5, .1, send=.25)
        m.add(creak(1.75, 3, (0, 16), (.12, 34), (.45, 62), (.7, 48), (1, 13)), .74, .62, -.35, send=.35)
        m.add(creak(1.45, 8, (0, 12), (.2, 41), (.6, 78), (1, 17)), .98, .40, .4, send=.35)
        for k in range(3):                                                              # the foot of a leaf brushes over the gravel
            m.add(piece(tape('Collapse02'), .6 + .5 * k, .9, 1.3 + .1 * k, band(160, 2200), .3, .5), .80 + .52 * k, .20, .3 * (k - 1), send=.3)
        m.add(knock(2, 1.7, .5), 2.62, .9, -.3, send=.45)
        m.add(knock(4, 1.5, .5), 2.70, .6, .35, send=.45)
        m.add(blow(.9, 190), 2.62, .55, send=.4)

    def lift(m, i):
        m.add(thud(0, 1.7, 1200), .10, .7, send=.3)
        x = tape('Collapse02')
        for k in range(4):                                                              # the dish leaves its bed of stone
            m.add(piece(x, .5 + .45 * k, 1.1, 1.7 + .1 * k, sound.peaks((95, 60, 1.), (240, 120, .6), (610, 200, .28), (1500, 700, .06)), .25, .5), .25 + .42 * k, .8, send=.4)
        m.add(blow(1.5, 170), .15, .7, send=.4)

    def roots(m, i):
        n = int(8.4 * SR)
        u = np.arange(n) / SR
        env = np.interp(u, (0, .8, 6.4, 8.4), (0, 1, .9, 0))
        for k, name in enumerate(('Collapse01', 'Collapse02')):
            x = slowed(tape(name), 2.6)
            x = np.resize(np.concatenate([x[int(.3 * SR):int(6. * SR)], x[int(.3 * SR):int(6. * SR)][::-1]]), n)
            m.add(peak(shaped(x, band(40, 900))) * env, 0, .7, .4 * (2 * k - 1), send=.4)
        for k in range(9):                                                              # wood that groans: the low notes of the elk, very slow
            elk = recordings.load('elk2')[int((2. + .25 * k) * SR):int((2.5 + .25 * k) * SR)].mean(1)
            y = slowed(shaped(elk, band(160, 1800)), 2.4 + .3 * (k % 3))
            m.add(peak(y) * np.sin(np.pi * np.linspace(0, 1, len(y))) ** 1.5, .4 + .75 * k, .26, .6 * np.sin(k * 2.1), send=.6)
        m.add(blow(2.4, 120), .2, .8, send=.4)

    def won(m, i):
        for k, (t, f, g) in enumerate(((0, 138.6, 1.), (.0, 207.7, .8), (.5, 277.2, .8), (.9, 349.2, .7), (1.4, 415.3, .7), (2.0, 554.4, .55), (2.6, 830.6, .3))):
            x = tone(7.4 - t, 100 + k, (f, 4 + f / 130, 1.), (f * 2, 9, .2))
            u = np.linspace(0, 1, len(x))
            m.add(peak(x) * (np.minimum(u / .25, 1) ** 1.4 * (1 - u) ** 1.1)[:, None], t, .5 * g, .35 * np.sin(k * 1.7), send=.8)
        m.add(blow(2.6, 130), 0, .7, send=.6)
    kindle()
    many('Rest', 1, rest, 6., .7, -13., 2.5)
    many('PickUp', 1, pick_up, 4., .8, -11., 2.)
    many('Door', 1, door, 5., .45, -7., 1.6)
    many('Lift', 1, lift, 4.5, .6, -6., 1.6)
    many('Roots', 1, roots, 11., .7, -4., 3.)
    died()
    many('Won', 1, won, 11., .8, -5., 4.)

    x, _ = sound.read(os.path.join(js.OUT, 'S_Fog.wav'))
    js.put('S_Mist0', x[int(.35 * SR):])


def died():
    """With the great words when the visitor dies: a finished sound that was given to us, left as it is but for its loudness. SiofraKeeper.cpp plays it straight, from nowhere."""
    js.put('S_Dead0', recordings.load('death'), -3.)


def kindle():
    """A fire is lit, and the words for it come; given to us."""
    js.put('S_Kindle0', recordings.load('kindle'), -3.9)


def kill():
    """The stroke that kills one of them, given to us too; SiofraFoe.cpp plays it straight."""
    js.put('S_Kill0', recordings.load('kill'), -4.)


def stagger():
    """One of them has lost its poise and goes down, open for the last blow; given to us as well."""
    js.put('S_Stagger0', recordings.load('stagger'), -4.)


def last_blow():
    """The blade goes in, and comes out again, given to us. Each begins just before its stroke, not with the swelling that leads there, or it would come after what one sees.
    So far both files hold the same recording."""
    for name, given in (('S_Thrust0', 'thrust'), ('S_PullOut0', 'pullout')):
        x = recordings.load(given)[int(.27 * SR):].copy()
        x[:int(.012 * SR)] *= np.linspace(0, 1, int(.012 * SR))[:, None]
        js.put(name, x, -4.)


def cave_water(long=40., over=.6):
    """Water that runs somewhere in a cave, given to us: three and a half seconds of it. Pieces from different places in it, each fading into the next, make forty that go round, so that one
    does not hear it come again."""
    x, rng, n, c = recordings.load('cavewater')[int(.15 * SR):int(3.05 * SR)], np.random.default_rng(5), int(long * SR), int(over * SR)
    y, at = np.zeros((n, 2)), 0
    up = np.sin(np.linspace(0, np.pi / 2, c))[:, None]
    while at < n:
        size = int(rng.uniform(1.7, 2.5) * SR)
        if n - at - (size - c) < 1.4 * SR:
            size = n - at + c                                   # the last one ends where the first begins
        size = min(size, len(x))
        a = rng.integers(0, len(x) - size + 1)
        p = x[a:a + size].copy()
        p[:c] *= up
        p[-c:] *= up[::-1]
        y[np.arange(at, at + size) % n] += p
        at += size - c
    js.put('S_AirDrip', y * level(-27.) / np.sqrt(np.mean(y ** 2)))


def below():
    """The music of the river and the city below the lift, given to us; whole, only louder, so that it stands as high as the wind. It begins and ends in silence and goes round."""
    js.put('S_Below', recordings.load('below'), -5.)


def battle():
    """Out of the same piece as in the film, where it is fullest; it goes round."""
    x = recordings.load('music')
    a, long, over = BATTLE[0], BATTLE[1] - BATTLE[0], 4.
    n, c = int(long * SR), int(over * SR)
    y = x[int(a * SR):int(a * SR) + n + c]
    up = np.sin(np.linspace(0, np.pi / 2, c))[:, None]
    z = y[:n].copy()
    z[:c] = z[:c] * up + y[n:n + c] * up[::-1]
    js.put('S_Battle', z, -4.)


def fights():
    """The music of the fights, given to us: a great one until it is half beaten, then until it falls, and everybody else. As loud as the piece there was before. They go round, so
    silence at their ends is cut off, and no gap in them is longer than half a second."""
    for name, given, peak in (('S_Battle1', 'stage1', -5.5), ('S_Battle2', 'stage2', -6.5), ('S_BattleSmall', 'skirmish', -2.)):
        x = recordings.load(given)
        n = SR // 20
        e = np.abs(x[:len(x) // n * n]).max(1).reshape(-1, n).max(1)
        sounds = e > e.max() * (.03 if given == 'skirmish' else .004)  # that one dies away for four seconds in its middle
        loud_, keep, quiet = np.flatnonzero(sounds), np.zeros(len(e), bool), 0
        for i in range(loud_[0], loud_[-1] + 1):
            quiet = 0 if sounds[i] else quiet + 1
            keep[i] = quiet <= 10
        y = x[:len(e) * n][np.repeat(keep, n)].copy()
        y[:480] *= np.linspace(0, 1, 480)[:, None]
        y[-9600:] *= np.linspace(1, 0, 9600)[:, None]
        js.put(name, y, peak)


BATTLE = (120., 184.)  # where it is loudest and deepest, see loud()


def loud():
    """How loud the piece of music is, five seconds at a time, and how much moves in it."""
    x = recordings.load('music').mean(1)
    n = 5 * SR
    for i in range(0, len(x) // n):
        p = x[i * n:(i + 1) * n]
        e = np.sqrt(np.mean(p[:len(p) // 2400 * 2400].reshape(-1, 2400) ** 2, 1))
        lows, highs = (film.db(shaped(p, band(*k))) for k in ((30, 200), (1500, 9000)))
        print('%4d s %6.1f dB  deep %6.1f  high %6.1f  moves %.2f' % (i * 5, film.db(p), lows, highs, np.abs(np.diff(e)).mean() / e.mean()))


if __name__ == '__main__':
    os.makedirs(js.OUT, exist_ok=True)
    every = dict(swings=swings, strikes=strikes, slams=slams, moves=moves, voices=voices, lights=lights, keeper=keeper, died=died, kindle=kindle, kill=kill, stagger=stagger, last_blow=last_blow, cave_water=cave_water, below=below, fights=fights, battle=battle)
    for one in sys.argv[1:] or every:
        (loud if one == 'loud' else every[one])()
