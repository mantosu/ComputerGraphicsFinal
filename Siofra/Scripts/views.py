"""Where Aldreth stands and where the lens is, for every moment of the film. Plain Python: build_cine.py puts it into the sequence, storyboard.py draws it.

Lengths are cm on the stage, X from the visitor to the beast, Y to the right, Z up; the beast looks towards -X and its left side is -Y. The lens never shakes.
A lens is already on its way when its picture begins and still on its way when the picture ends; only the last one comes to rest.
What it follows, it follows a little late, like someone who has to turn a heavy head. pace_check.py measures all that.
"""
import json
import math
import os

import aldreth_cue as cue

TALL = 12.  # one unit of twin_mesh.py is this many metres: about 118 m from snout to tail, 63 m to the raised heads
AT, YAW = (8400., cue.AXIS, -10.), 180.
WHO = (-330., cue.AXIS, 0.)
FIRE = (-250., 1900., 0.)  # far enough aside not to stand before the beast in any picture taken from behind the visitor, and on the side the lens looks from when it passes them
POINTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'SourceAssets', 'cine', 'points.json')
Y = cue.AXIS
_points = None


def stage(p):
    """From the animal's own space to the stage."""
    a, k = math.radians(YAW), TALL * 100.
    return AT[0] + k * (p[0] * math.cos(a) - p[1] * math.sin(a)), AT[1] + k * (p[0] * math.sin(a) + p[1] * math.cos(a)), AT[2] + k * p[2]


def points():
    global _points
    if _points is None:
        with open(POINTS) as f:
            _points = json.load(f)
    return _points


def spot(name, t):
    """A place on the animal at a second, in its own space; the names are those of twin_rig.spots(). storyboard.py puts a live one in its place."""
    row = points()['spots'][name]
    x = min(len(row) - 1.001, max(0., t * 10.))
    k = int(x)
    return tuple(a + (b - a) * (x - k) for a, b in zip(row[k], row[k + 1]))


def soft(name, t, wide=1.6):
    """The same on the stage, averaged, so that a lens follows without twitching."""
    n, got, total = 17, [0.] * 3, 0.
    for i in range(n):
        u = i / (n - 1.) - .5
        w = math.cos(math.pi * u) ** 2 + .001
        total += w
        for j, v in enumerate(spot(name, t + wide * u)):
            got[j] += v * w
    return stage([v / total for v in got])


def held(name, t):
    """Where it is at one certain second, for a lens that does not follow."""
    return soft(name, t)


def after(name, t, late=.55, wide=2.2):
    """What a lens is turned to that follows by hand: always a little behind."""
    return soft(name, t - late, wide)


def trailing(name, first, t, share=.86):
    """For a lens so close that breathing alone would carry the thing out of the picture: it goes along with most of that."""
    return mix(held(name, first), soft(name, t), share)


def mix(a, z, k):
    return tuple(x + (y - x) * k for x, y in zip(a, z))


def plus(a, z):
    return tuple(x + y for x, y in zip(a, z))


def pace(k, *speeds):
    """0 to 1 over a shot at the speeds given, evenly spread over it and joined by straight ramps. pace(k, 1, 1) is one even pace, pace(k, .5, 1, .5) is
    moving when the picture begins and has not stopped when it ends."""
    n = len(speeds) - 1
    whole = sum(a + b for a, b in zip(speeds, speeds[1:])) / 2.
    x = min(1., max(0., k)) * n
    done = 0.
    for i, (a, b) in enumerate(zip(speeds, speeds[1:])):
        g = min(1., max(0., x - i))
        done += a * g + (b - a) * g * g / 2
    return done / whole


def rise(k, t):
    """One take: someone gets up; the lens goes round them to their back while they lift their head, and then goes where they look."""
    g = pace(k, .5, 1.25, 1.2, .6, .3)  # slower round them while it turns to the beast, so that both together go at one pace
    a = math.radians(24. + 146. * g)
    far = 430. + 60. * g
    eye = (WHO[0] + far * math.cos(a), WHO[1] + far * math.sin(a), 74. + 26. * math.sin(math.pi * g) - 8. * g)
    them = (WHO[0], WHO[1], cue.at(((0., 24.), (cue.GETS_UP[0] + 1., 24.), (cue.GETS_UP[1] - 1.4, 118.), (cue.END, 126.)), t))
    up = pace((t - cue.GETS_UP[1] + 1.2) / 7., 0., 1., 1., 0.)
    # The turn is mixed, not the point it is turned to: that one is ten times as far away
    way = [them, plus(soft('trunk', t), (0., 0., 1500.))]
    a, z = ([q - p for p, q in zip(eye, w)] for w in way)
    a, z = ([v / math.sqrt(sum(q * q for q in w)) for v in w] for w in (a, z))
    look = [p + (q - p) * up for p, q in zip(a, z)]
    return eye, tuple(p + 1000. * q for p, q in zip(eye, look)), 21.


def fall(k, t):
    """Behind the visitor, hardly moving. It looks up to what hangs there and, late, down after it."""
    down = cue.ease((t - cue.FALLS - 1.1) / 4.4)
    return (-2150. - 170. * pace(k, 1., .6, .5), Y, 92.), (6400., Y, 3150. - 1950. * down), 16.


def name_card(k, t):
    g = pace(k, 1., 1.1, .8, .35, 0.)
    return (-2500. - 2700. * g, Y, 120. + 40. * g), (6000., Y, 3300. - 500. * g), 13.5  # both heads as they rise, and room under the visitor for the name


# name: k in 0..1 over the shot, t in seconds -> eye, target (or the turn of a lens that looks straight down), focal length
VIEWS = dict(
    Lie=lambda k, t: (mix((205., -150., 40.), (70., -20., 34.), pace(k, 1., 1.)), mix((-330., 118., 26.), (-320., 124., 18.), pace(k, 1., 1.)), 30.),
    Rise=rise,
    Hang=lambda k, t: (mix((-2200., Y - 1100., 900.), (-600., Y - 300., 3300.), pace(k, .8, 1.1, 1.)), plus(mix(soft('trunk', t), soft('skullA', t), .30), (0., 0., -300.)), 21.),
    Web=lambda k, t: (plus(held('wristL', 34.), mix((-3000., -2900., -4600.), (-2900., -2500., -1500.), pace(k, 1., 1.))), plus(held('wristL', 34.), mix((200., -200., -3600.), (100., 0., -900.), pace(k, 1., 1.))), 26.),
    Claw=lambda k, t: (plus(trailing('handR', 40., t), mix((-1900., -900., -900.), (-1500., -500., -150.), pace(k, 1., 1.))), plus(trailing('handR', 40., t), (0., -120., 60.)), 34.),
    Scar=lambda k, t: (plus(trailing('stump', 46.5, t), mix((-2500., -500., -900.), (-2000., 200., 500.), pace(k, .9, 1.1))), plus(trailing('stump', 46.5, t), mix((0., 0., -330.), (0., 0., 100.), pace(k, .9, 1.1))), 30.),
    Fall=fall,
    Still=lambda k, t: (mix((900., -4700., 95.), (1350., -4350., 100.), pace(k, 1., .9)), mix((3500., -1700., 420.), (3700., -1700., 420.), pace(k, 1., .9)), 22.),
    Eye=lambda k, t: (plus(trailing('eyeLA', 75., t), mix((-500., -800., 190.), (-400., -650., 150.), pace(k, 1., 1.))), plus(trailing('eyeLA', 75., t), mix((117., -50., 22.), (89., -31., 8.), pace(k, 1., 1.))), 84.),
    Stand=lambda k, t: (mix((4000., -9000., 130.), (5400., -8800., 170.), pace(k, .8, 1.1, .9)), mix((6100., 200., 1300.), (6900., 200., 2900.), pace(k, .1, .6, 1.7, 1.2)), 15.5),
    Groom=lambda k, t: (mix((1300., -8900., 700.), (3400., -7200., 1500.), pace(k, .9, 1.1)), mix((6300., -200., 3200.), (7300., -300., 3300.), pace(k, 1., 1.)), 18.),
    Spread=lambda k, t: (mix((-500., -5200., 150.), (-2800., -500., 210.), pace(k, .7, 1.5, .8, .4)), mix((7300., 0., 3400.), (7300., 60., 3600.), pace(k, .9, 1.6, .5)), 14.),
    Foot=lambda k, t: (mix((3300., -2500., 80.), (3700., -2300., 90.), pace(k, 1., 1.)), mix((6400., -150., 450.), (6250., -150., 420.), pace(k, 1., 1.)), 23.),
    Under=lambda k, t: (mix((8300., Y + 260., 380.), (7300., Y + 180., 330.), pace(k, .9, 1.1)), (0., Y - 40., 250.), 19.),
    Tail=lambda k, t: (mix((13600., -5700., 170.), (13000., -6500., 130.), pace(k, .9, 1., 1.)), mix((10300., -1050., 700.), (10000., -950., 650.), pace(k, 1., 1.)), 27.),  # what moves is the tail on the water; the heads stay outside, for it speaks
    Last=lambda k, t: (mix((1420., 470., 900.), (1000., 380., 640.), pace(k, .8, 1.2)), (-330., 60., 96.), 52.),
    Shroud=lambda k, t: (mix((-560., 1050., 66.), (-470., 960., 70.), pace(k, 1., 1.)), mix((-300., Y, 230.), (-240., Y, 420.), pace(k, .6, 1.4, .8)), 17.),
    Name=name_card)


ROLL = {}  # degrees a lens lies on its side


def view(i, t):
    """Eye, (roll, pitch, yaw) in degrees and focal length of shot i at t."""
    name, first = cue.SHOTS[i]
    eye, target, focal = VIEWS[name]((t - first) / (cue.shot_end(i) - first), t)
    if not isinstance(target, tuple):  # straight down, with the beast's side of the lake at the top of the picture
        return eye, (0., -90., target), focal
    x, y, z = (b - a for a, b in zip(eye, target))
    return eye, (ROLL.get(name, 0.), math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x))), focal


def shot_at(t):
    return max(i for i, (_, first) in enumerate(cue.SHOTS) if first <= t)


def steps():
    """[(second, x, y, strength)] of the beast's feet on the water."""
    return [(t,) + stage((x, y, 0.))[:2] + (hard,) for t, x, y, hard in points()['falls']]


def footfalls():
    """The same, and the visitor getting up."""
    lo, hi = cue.GETS_UP
    k = (hi - lo) / 5.
    return steps() + [(lo + .5 * k, WHO[0] + 60., Y + 40., .035), (lo + 1.7 * k, WHO[0] - 40., Y - 18., .05), (lo + 2.9 * k, WHO[0] + 14., Y + 10., .06), (lo + 3.8 * k, WHO[0] + 2., Y - 9., .05)]
