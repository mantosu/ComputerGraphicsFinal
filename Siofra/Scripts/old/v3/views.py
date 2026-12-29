"""Where Aldreth stands and where the lens is, for every moment of the film. Plain Python: build_cine.py puts it into the sequence, storyboard.py draws it.

Lengths are cm on the stage, X from the visitor to the beast, Y to the right, Z up. The lens never shakes. Many pictures are symmetrical about y = cue.AXIS.
Third version: a lens is already on its way when its picture begins and still on its way when the picture ends; only the last one comes to rest.
What it follows, it follows a little late, like someone who has to turn a heavy head. pace_check.py measures all that.
"""
import json
import math
import os

import aldreth_cue as cue

TALL = 12.  # one unit of twin_mesh.py is this many metres: about 118 m from snout to tail, 63 m to the raised heads
AT, YAW = (8400., cue.AXIS, -10.), 180.
WHO = (-330., cue.AXIS, 0.)
FIRE = (-60., -330., 0.)  # beside the way, or it would stand in the middle of every symmetrical picture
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
    """skullA, skullB, eyeLA, eyeRA, eyeLB, eyeRB at a second, in the animal's space. storyboard.py puts a live one in its place."""
    row = points()[name]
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
    """For a lens so close that breathing alone would carry the head out of the picture: it goes along with most of that."""
    return mix(held(name, first), soft(name, t), share)


def mix(a, z, k):
    return tuple(x + (y - x) * k for x, y in zip(a, z))


def plus(a, z):
    return tuple(x + y for x, y in zip(a, z))


def flank(k, out_):
    """A place along its left side, out_ cm off the skin."""
    row = points()['flank']['L']
    x = min(len(row) - 1.001, max(0., k * (len(row) - 1)))
    got, total = [0.] * 3, 0.
    for i, a in enumerate(row):  # averaged over a good stretch: the ribs must not rock the lens
        w = math.exp(-((i - x) / 2.5) ** 2)
        got, total = [g + w * v for g, v in zip(got, a)], total + w
    p = stage([g / total for g in got])
    return p[0], p[1] - out_, p[2]


def ease(k, a=0., b=1.):
    return cue.ease((k - a) / (b - a))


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


def spires(k, t):
    """From under the two necks backwards, over the visitor's head, until all of it stands in the picture."""
    g = pace(k, .55, 1.15, 1.25, .9, .35)
    x = 3600. + (-3200. - 3600.) * g
    z = 95. + 170. * cue.ease((2500. - x) / 2600.)
    return (x, Y, z), mix((6700., Y, 4500.), (7500., Y, 3420.), pace(k, .5, 1., 1.2, .5)), 17.


def roar(k, t):
    """It leans in towards the breath that is drawn, and is pushed back by what comes out."""
    d = max(0., t - cue.ROAR - .1)
    back = 330. * (1 - math.exp(-d / 1.3) * (1 + d / 1.3))
    return (-1130. + 34. * (t - cue.start('Roar')) - back, Y, 120.), (2600., Y, 1900.), 14.


def name_card(k, t):
    g = pace(k, 1., 1.1, .8, .35, 0.)
    return (-1400. - 3100. * g, Y, 120. + 40. * g), (7000., Y, 2580. - 500. * g), 14.  # both heads as they rise, and room under the visitor for the name


# name: k in 0..1 over the shot, t in seconds -> eye, target (or the turn of a lens that looks straight down), focal length
VIEWS = dict(
    Lie=lambda k, t: (mix((-690., -170., 42.), (-600., -285., 46.), pace(k, 1., 1.)), mix((150., 250., 92.), (190., 235., 100.), pace(k, 1., 1.)), 20.),
    Undo=lambda k, t: (mix((-900., -760., 96.), (-960., 560., 130.), pace(k, .8, 1.1, 1.)), mix((1900., -80., 560.), (1900., 210., 900.), pace(k, .7, 1.2)), 17.),
    Sky=lambda k, t: (mix((-1120., Y, 130.), (-920., Y, 150.), pace(k, 1., 1.)), mix((2100., Y, 690.), (500., Y, 4500.), pace(k, .25, .9, 1.8)), 17.),
    Above=lambda k, t: ((WHO[0] + 4., Y, 430. + 330. * pace(k, 1., 1.)), -7. + 14. * pace(k, 1., 1.), 36.),
    Alone=lambda k, t: (mix((560., Y + 60., 150.), (3300., Y, 760.), pace(k, .25, .6, 1.4, 1.9)), mix((-360., Y, 95.), (-380., Y, 60.), k), 21.),  # near enough to see them stir, far enough at the end to see how small they are
    Behind=lambda k, t: (mix((-1520., Y, 88.), (-1330., Y, 88.), pace(k, .8, 1.1)), (2600., Y, 430. + 960. * pace(k, .05, .15, .7, 1.6, 1.4)), 20.),
    Hide=lambda k, t: (plus(flank(.18 + .50 * pace(k, .9, 1.1), 1080.), (0., 0., 60.)), plus(flank(.18 + .50 * pace(k, .9, 1.1), 0.), (330., 0., 150.)), 28.),
    Profile=lambda k, t: (plus(held('skullA', 53.5), mix((-640., -2330., -330.), (-60., -2180., -200.), pace(k, 1., .9))), plus(mix(held('skullA', 53.5), after('skullA', t), .7), (40., 0., -110.)), 31.),
    Spires=spires,
    Roar=roar,
    Come=lambda k, t: (mix((3500., -1120., 60.), (2750., -960., 70.), pace(k, .8, 1.1)), mix((6900., 260., 1130.), (5900., 260., 1130.), pace(k, .9, 1.)), 16.),
    Speak=lambda k, t: (mix((-1620., 430., 118.), (-1300., 370., 126.), pace(k, 1., 1.)), mix((2100., -500., 1230.), after('skullA', t), .30), 14.5),
    Dead=lambda k, t: (mix((2300., -7000., 190.), (3700., -6700., 190.), pace(k, .9, 1.1)), mix((4900., 200., 1420.), (5500., 200., 1330.), pace(k, .9, 1.1)), 16.),
    Last=lambda k, t: (mix((1420., 470., 900.), (1000., 380., 640.), pace(k, .8, 1.2)), (-330., 60., 96.), 42.),
    Night=lambda k, t: (plus(trailing('skullA', 119., t, .35), mix((-2150., -1060., -640.), (-1640., -820., -500.), pace(k, .9, 1.1))), plus(mix(held('skullA', 119.), after('skullA', t, .4), .9), (0., 60., -150.)), 26.),
    Eye=lambda k, t: (plus(trailing('eyeLB', 129., t), mix((-560., -960., 40.), (-430., -745., 40.), pace(k, 1., 1.))), plus(trailing('eyeLB', 129., t), (40., 0., 0.)), 50.),
    Name=name_card)


ROLL = dict(Eye=78.)  # the sleeping head hangs straight down; its eye is shown the way an eye lies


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


def bolt(i):
    """Where a stroke of lightning touches the water: straight behind what is being looked at."""
    t = cue.BOLTS[i]
    if i == 0:
        eye, (_, _, yaw), _ = view(shot_at(t), t)
        a = math.radians(yaw - 9.)
        return eye[0] + 11500. * math.cos(a), eye[1] + 11500. * math.sin(a), 0.
    return 13200., Y + (-4300., 3700., -1500.)[i - 1], 0.


def footfalls():
    """[(second, x, y, strength)] of the beast on the water, and of the visitor getting up."""
    lo, hi = cue.GETS_UP
    res = [(t,) + stage((x, y, z))[:2] + (1. if t > cue.ROAR else .8,) for t, x, y, z in points()['falls']]
    return res + [(lo + .4, WHO[0] + 60., Y + 40., .035), (lo + 1.6, WHO[0] - 40., Y - 18., .05), (hi - 1.5, WHO[0] + 14., Y + 10., .06), (hi - .5, WHO[0] + 2., Y - 9., .05)]
