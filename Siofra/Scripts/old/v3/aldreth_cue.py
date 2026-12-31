"""The waking of Aldreth, second by second. Plain numbers, shared by twin_rig.py (bones), build_cine.py (cameras, light, water) and sound.py.

The staging follows the entrance of Dragonlord Placidusax in Elden Ring, watched shot by shot on 24 December 2026: someone lies on a ruin,
what fell rises again, the picture goes white, the same figure lies in the middle of an empty floor and gets up, something far too large
comes in over the upper edge of a picture that hardly moves, then hide, one head in profile, two necks like spires, and one long
way back until the whole animal stands in the middle. The lens never shakes; it is late, slow and square to things.

Motion, third version: a list of intentions (when it begins to move, how long that takes, where to) instead of poses to stop at. Intentions
may overlap, every part answers on a spring of its own, and what hangs is swung by the trunk it hangs on.
"""
import functools
import json
import math
import os
import random

FPS = 30  # what Unreal's glTF importer bakes animation at
END = 144.

# name, first second; each shot lasts until the next one begins
SHOTS = (('Lie', 0.), ('Undo', 8.5), ('Sky', 15.), ('Above', 21.), ('Alone', 27.5), ('Behind', 35.), ('Hide', 46.), ('Profile', 51.5), ('Spires', 58.5), ('Roar', 75.),
         ('Come', 81.5), ('Speak', 87.), ('Dead', 97.5), ('Last', 108.5), ('Night', 115.), ('Eye', 126.5), ('Name', 132.5))
RISE, STOOD, ROAR = 62., 70.8, 76.6  # it gets up, it stands, it roars
BOLTS = (56.4, 77.3, 78.1, 79.2)  # lightning behind it

# Draft lines: from, to, words
LINES = ((87.9, 90.5, 'Thou’rt come, then.'),
         (91., 93.8, 'I knew thee at the first fire.'),
         (94.2, 97.2, 'And at every one thereafter.'),
         (98.6, 103., 'Thy people asked of me one night, to bury their dead.'),
         (103.8, 107.8, 'I have kept it for them. Every star of it.'),
         (110., 114., 'Thou’rt the last they left unburied.'),
         (116.2, 120., '...Come. Lie down among them.'),
         (121.3, 125.7, 'The night is long, and there is room in it yet.'))
TITLE = (136., 142.4)

# Turns of a neck, in the order of twin_mesh.POSE: near bend yaw, pitch, roll; far bend yaw, pitch, roll; and the nod of the head
ALOFT, DIPS, REACH = (6., -50., 0., -16., 62., 0., 0.), (-6., -4., 0., 14., 40., 3., 4.), (-26., 34., 0., 10., 44., 0., -40.)  # out of sight in the mist; half way, looking aside; down to see who is there
PROUD, NOTICES = (4., -52., 0., -14., 42., 0., 0.), (2., -50., 0., -19., 47., -2., 5.)
COILS, SPIRE = (6., -34., 0., -10., 60., 0., 10.), (2., -60., 0., -12., 44., 0., 8.)
BREATHE, CRY = (5., -58., 0., -14., 72., 0., 12.), (-8., 24., 0., -4., 20., 0., -30.)  # it rears, and then all fifty metres of neck go out over the visitor
STALKS = (-4., 4., 0., -6., 44., 0., -26.)  # how it carries the head while it walks
LOOK, TILTS, NEAR = (-12., 10., 0., -4., 62., 0., -40.), (-15., 14., 0., 3., 60., 7., -42.), (-20., 34., 0., 0., 50., 0., -50.)
CLOSER = (-22., 37., 0., 3., 47., -4., -48.)
BOWED, STIRS, AWAKE = (-8., -52., 0., 10., 98., -5., 0.), (-6., -46., 0., 10., 92., -4., -6.), (2., -8., 0., 10., 62., 0., -36.)  # the other one sleeps standing, chin on its breast
WOKEN = (-2., -8., 0., -10., 62., 0., -36.)
HANGS, HELD, FLUNG = (-2., -30., 0., 10., 84., 8., 0.), (-2., -44., 0., 10., 66., 8., 0.), (-2., -56., 0., 5., 44., 4., 0.)  # the one that was torn off still moves with them
# where each begins; then (second it sets out, seconds the way takes, where to)
NECKS = {
    'A': (ALOFT, (36., 5.2, DIPS), (40.4, 4.8, REACH), (46.6, 4.8, PROUD), (54.4, 2.4, NOTICES), (59.6, 3.6, COILS), (64.6, 5.2, SPIRE), (74., 2.4, BREATHE), (75.9, 2.1, CRY),
          (79.5, 3.2, STALKS), (85.6, 3., LOOK), (90.3, 2.2, TILTS), (93.7, 2., LOOK), (99.2, 5.6, NEAR), (109.2, 3.4, CLOSER), (114.2, 3.2, LOOK), (119.8, 4.6, NEAR), (133., 7., WOKEN)),
    'B': (BOWED, (129.4, 2.4, STIRS), (132.8, 7.4, AWAKE)),  # it lifts only once the lens has left its eye
    'C': (HANGS, (62.4, 7.5, HELD), (76., 1.6, FLUNG), (79.6, 4., HELD))}
# How far the wings are open: shut over its back while it sleeps, shaken loose as it gets up, all the way out with the roar, and once more at the very end
WINGS = (.02, (62.8, 3.6, .30), (67.6, 3., .16), (73.6, 2.2, .66), (76.2, 1.5, 1.), (79.6, 3.8, .26), (100., 5., .22), (110., 5., .32), (118., 5., .22), (133.4, 6.6, .92))
# Steps: the leg, the second it leaves the ground and the one it is down again, how far it goes in drake units. First two to get its weight up, then towards the visitor
STRIDES = (('arm.R', 63.2, 64.8, .30), ('arm.L', 66.4, 68., .30), ('leg.L', 80.7, 82.2, .40), ('arm.L', 81.7, 83.3, .62), ('leg.R', 83.2, 84.7, .70), ('arm.R', 84.3, 85.9, .62), ('leg.L', 85.8, 87.1, .30))
CLIMB = 2.9 / 12.  # how high a foot is lifted, drake units

# Everything else that changes: (second, value), eased from one to the next
TRACKS = dict(
    Lift=((0., 0.), (6.5, 0.), (15., 1.), (20.9, 1.), (21., 0.), (END, 0.)),   # what splashed goes up again
    # How low the trunk is folded over its feet, in drake units: it gathers itself, then three heaves with a breath between them
    Height=((0., -.52), (61.4, -.52), (62.8, -.55), (65.2, -.33), (66., -.34), (68.3, -.12), (68.9, -.125), (STOOD, 0.), (END, 0.)),
    EyeA=((0., 0.), (53.2, 0.), (55., 1.), (END, 1.)),
    EyeB=((0., 0.), (128.2, 0.), (129., .30), (129.8, .22), (131., 1.), (END, 1.)),
    Bright=((0., .9), (131.5, .9), (136., 1.4), (END, 1.4)),                 # the stars, brighter, never another colour
    Mist=((0., .040), (14., .040), (20.4, 1.4), (21.2, 1.4), (24.8, .030), (34.99, .040), (35., .95), (41., .58), (45., .26), (45.99, .24), (46., .095), (51.49, .095), (51.5, .060), (58.49, .060), (58.5, .062), (73., .030),
          (77., .030), (79., .018), (97., .026), (END, .026)))              # density of the fog; at its thickest the picture is blank
HERE_FROM = 24.5  # until then there is nobody but the visitor
LEAN = ((0., 0.), (74.4, 0.), (76.2, -4.5), (77.4, 3.2), (80., 2.2), (84., 1.5), (88., 5.), (98., 5.), (104., 7.), (131., 7.), (139., 0.))
# degrees the trunk tips forward: a breath, then all of it goes into the roar; and it bows to whoever it speaks to
JAW = ((0., 0.), (75.7, 0.), (76.8, 27.), (79.4, 24.), (81.2, 0.))  # degrees, for the roar; speech comes from the voice itself
HEAVE = ((0., 0.), (RISE, 0.), (64., .5), (69.5, .7), (STOOD, 1.), (73.5, 0.), (ROAR, 0.), (77.4, 1.), (79.5, .6), (82., 0.))  # how hard the ground moves

# The temple in front of it: four columns, two and two about the line from the visitor to the beast (y = AXIS), cm.
# x, y; how it lay at the beginning (kind of fall, bearing in degrees, seconds it fell after the first); how it falls again (kind, bearing, second)
AXIS = 120.
COLUMNS = (((1700., -1500.), (6, 200., 0.), (25, 190., 74.5)), ((1700., 1500.), (11, 35., 1.3), (48, 170., 74.9)),
           ((3700., -2150.), (35, 60., 2.2), (14, 215., 62.5)), ((3700., 2150.), (54, 160., .7), (7, 130., 64.4)))
UNDO = (6.8, 17.2)  # between these seconds the first fall runs backwards
DRIPS = ((1.6, -480., -40., .03), (4.4, -180., 210., .03), (7.2, -520., 60., .03), (24., -250., 230., .03), (37.3, -900., 40., .03), (41.2, -760., 230., .03), (110.6, -250., 330., .03), (135.2, -1100., 260., .03))
# drops from the roof, seen and heard: second, x, y, strength
GETS_UP = (28.6, 32.8)  # the visitor
FLICKER = ((0., 1.), (.05, .45), (.09, .95), (.16, .30), (.21, .55), (.42, 0.))  # how one stroke of lightning burns down
WHITE = (18.9, 20.6, 21.1, 23.6)  # the picture goes blank, is blank, begins to clear, is clear

VOICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'SourceAssets', 'cine', 'voice.json')
_voice = json.load(open(VOICE)) if os.path.exists(VOICE) else None


def ease(t):
    t = min(1., max(0., t))
    return t * t * t * (t * (6 * t - 15) + 10)  # starts and stops without a kick


def at(keys, t):
    """Value of a list of (second, number or tuple) at t."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if t <= b:
            k = ease((t - a) / (b - a))
            return tuple(x + (y - x) * k for x, y in zip(u, v)) if isinstance(u, tuple) else u + (v - u) * k
    return keys[-1][1]


def start(name):
    return dict(SHOTS)[name]


def shot_end(i):
    return SHOTS[i + 1][1] if i + 1 < len(SHOTS) else END


def stop(name):
    return shot_end([n for n, _ in SHOTS].index(name))


# ---------------------------------------------------------------- the voice
def talk(t):
    """How loud the voice is, 0 to 1: measured from the recording by sound.py, or guessed from the words while there is none."""
    if _voice:
        x = t * _voice['fps']
        i = int(x)
        row = _voice['loud']
        return row[i] + (row[i + 1] - row[i]) * (x - i) if 0 <= i < len(row) - 1 else 0.
    for a, b, words in LINES:
        if a <= t <= b:
            beats = max(2, len(words.split()))
            return ease((t - a) / .3) * ease((b - t) / .4) * (.35 + .65 * math.sin(math.pi * (t - a) / (b - a) * beats) ** 2)
    return 0.


def flash(t):
    """Light of all strokes of lightning, 0 to 1."""
    best = 0.
    for b in BOLTS:
        for (a, u), (z, v) in zip(FLICKER, FLICKER[1:]):
            if a <= t - b < z:
                best = max(best, u + (v - u) * (t - b - a) / (z - a))
    return best


# ---------------------------------------------------------------- weight: everything below is worked out once for the whole film, RATE times a second
RATE = 60
COUNT = int((END + 1.) * RATE) + 1


def read(row, t):
    x = min(len(row) - 1.001, max(0., t * RATE))
    i = int(x)
    return row[i] + (row[i + 1] - row[i]) * (x - i)


def spring(target, hz, damp):
    """What follows a target on a spring, already set forward by its own delay, so that it is late only where someone asks for it."""
    w, h = 2 * math.pi * hz, 1. / RATE / 4
    lead = 2 * damp / w
    x, v, res = target(lead), 0., []
    for i in range(COUNT):
        res.append(x)
        for k in range(4):
            v += (w * w * (target(i / RATE + k * h + lead) - x) - 2 * damp * w * v) * h
            x += v * h
    return res


def intent(rows, pick, late=0.):
    """The wish behind a movement: all its ways added up, so that one may begin before the last is over. A quick one is preceded by a little of its opposite."""
    first, ways = pick(rows[0]), []
    was = first
    for t, takes, pose in rows[1:]:
        ways.append((t + late, takes, pick(pose) - was))
        was = pick(pose)

    def f(t):
        v = first
        for a, takes, d in ways:
            if t > a - .7:
                v += d * ease((t - a) / takes)
                if takes < 4. and t < a + .5:
                    v -= .05 * d * math.sin(math.pi * (t - a + .7) / 1.2) ** 2
        return v
    return f


@functools.lru_cache(None)
def _noise(seed):
    rnd = random.Random(seed)
    return [rnd.uniform(-1, 1) for _ in range(400)]


def wander(t, seed, rate):
    """Slow and never twice the same, -1 to 1."""
    row, x = _noise(seed), t * rate + 50
    i = int(x)
    a, b, c, d = row[i - 1], row[i], row[i + 1], row[i + 2]
    g = x - i
    return .5 * (2 * b + (c - a) * g + (2 * a - 5 * b + 4 * c - d) * g * g + (3 * b - a - 3 * c + d) * g ** 3)


@functools.lru_cache(None)
def _mood(width):
    n = int(3 * width * RATE)
    row = [talk(i / RATE) for i in range(COUNT)]
    bell = [math.exp(-.5 * (k / (width * RATE)) ** 2) for k in range(-n, n + 1)]
    whole = sum(bell)
    return [sum(w * row[i + k] for k, w in zip(range(-n, n + 1), bell) if 0 <= i + k < COUNT) / whole for i in range(COUNT)]


def mood(t, width):
    """talk() without its syllables. Fifty metres of neck turn the smallest roughness in here into a twitch of the head."""
    return read(_mood(width), t)


# ---------------------------------------------------------------- the trunk
BREATH = 7.2  # seconds; the idle clip of the body is slowed down to the same


def step(leg, t):
    """(forward, up, degrees the toes hang) of a foot, drake units, from where it stood at the beginning."""
    go, up, dip = 0., 0., 0.
    for name, a, b, far in STRIDES:
        if name == leg and t > a:
            u = min(1., (t - a) / (b - a))
            go += far * ease(u / .94)
            if u < 1:
                up, dip = CLIMB * math.sin(math.pi * u ** .72) ** 1.15, 26. * math.sin(math.pi * u) ** 1.5 * (1 - .5 * ease(u))
    return go, up, dip


@functools.lru_cache(None)
def _trunk():
    """Curves of the trunk: how high, how far ahead, how far aside, tipped forward, rolled."""
    legs = ('arm.L', 'arm.R', 'leg.L', 'leg.R')

    def aside(t):
        return sum((-1 if name.endswith('L') else 1) * math.sin(math.pi * min(1., max(0., (t - a + .25) / (b - a + .25)))) for name, a, b, _ in STRIDES)  # onto the legs that stay

    def jolt(t):
        res = 0.
        for name, _, b, _ in STRIDES:
            d = t - b
            if 0 < d < 5:
                res -= (1. if name.startswith('arm') else .7) * math.exp(-1.9 * d) * math.sin(4.4 * d)
        d = t - STOOD
        return res - (1.4 * math.exp(-1. * d) * math.sin(2.9 * d) if d > 0 else 0.)

    def pitch(t):
        up = 1 - at(TRACKS['Height'], t) / TRACKS['Height'][0][1]
        return -7.5 * math.sin(math.pi * min(1., max(0., up))) + at(LEAN, t)
    ahead = spring(lambda t: sum(step(leg, t)[0] for leg in legs) / 4, .45, 1.)
    return dict(low=[v + .012 * jolt(i / RATE) for i, v in enumerate(spring(lambda t: at(TRACKS['Height'], t), .7, .62))], ahead=ahead,
                aside=[.045 * v for v in spring(aside, .5, .8)], roll=[1.5 * v for v in spring(aside, .45, .7)], pitch=[v - .55 * jolt(i / RATE - .08) for i, v in enumerate(spring(pitch, .6, .6))])


def trunk(name, t):
    return read(_trunk()[name], t)


@functools.lru_cache(None)
def _swung(period, damp):
    """Degrees by which a long thing hanging on the shoulders lags behind them: a pendulum pushed about by what they do."""
    c, w = _trunk(), 2 * math.pi / period
    place = [a + b * math.radians(1.) * -1.4 + .7 * z for a, b, z in zip(c['ahead'], c['pitch'], c['low'])]
    x, v, res = 0., 0., []
    for i in range(COUNT):
        push = (place[min(i + 1, COUNT - 1)] - 2 * place[i] + place[max(i - 1, 0)]) * RATE ** 2
        v += (-w * w * x - 2 * damp * w * v - 19. * push) / RATE
        x += v / RATE
        res.append(x)
    return res


def swung(t, period, damp):
    return read(_swung(period, damp), t)


# ---------------------------------------------------------------- necks, jaw, wings, tail
LATE = (0., 0., 0., .30, .38, .30, .62)  # the root of a neck moves first, then its far half, the head last
SPRINGS = ((.42, .80),) * 3 + ((.40, .62),) * 3 + ((.55, .58),)


@functools.lru_cache(None)
def _neck(which):
    return [spring(intent(NECKS[which], lambda p, i=i: p[i], LATE[i]), *SPRINGS[i]) for i in range(7)]


def jaw(which, t):
    """Degrees the mouth is open."""
    if which == 'B':
        return 0.
    return at(JAW, t) + 7. * mood(t, .30) + 9. * mood(t, .075)  # it opens for a phrase and only half closes between the words


def neck(which, t):
    """The seven turns of one neck at t. A held pose is held: it breathes and now and then shifts, but it does not float about."""
    v = [read(row, t) for row in _neck(which)]
    seed, calm, hang = dict(A=(11, 1., (3.8, .42, .45)), B=(23, .25, (6.4, .13, 1.)), C=(37, .5, (4.6, .22, .8)))[which]
    breath = 2 * math.pi * t / BREATH
    s = swung(t - .1, *hang[:2]) * hang[2]
    late = swung(t - .45, *hang[:2]) * hang[2]
    v[0] += calm * 1.1 * wander(t, seed, .16)
    v[1] += .7 * math.sin(breath) + .35 * s
    v[3] += calm * 1.8 * wander(t - .4, seed + 1, .19)
    v[4] += -.8 * math.sin(breath - .8) + .75 * late
    v[5] += calm * 1.6 * wander(t - .5, seed + 2, .17)
    v[6] += .5 * late
    if which == 'A':
        sway = trunk('roll', t - .25)  # walking, the head swings against the shoulders and stays level
        v[0] -= 1.3 * sway
        v[3] += 2.1 * trunk('roll', t - .55)
        v[4] += 3.2 * mood(t - .1, .45)  # it leans into its words
        v[6] += 3. * mood(t, .3) - 1.6 * mood(t, .11) - .12 * at(JAW, t)  # and an opening mouth lifts the skull a little
    return v


@functools.lru_cache(None)
def _wings():
    return spring(intent(WINGS, lambda p: p), .5, .6)


def wing(side, t, k):
    """How open one part of a wing is: 0 the arm, 1 to 4 the fingers, 5 to 8 their ends. The arm leads and the web drags behind it; the two are never quite together."""
    lag = .24 * side + (.17 * k if k < 5 else .45 + .14 * (k - 4))
    v = read(_wings(), t - lag) * (1. - .05 * side)
    v += .010 * math.sin(2 * math.pi * (t - lag) / BREATH) + .012 * wander(t - lag, 51 + side, .21) - .0045 * swung(t - lag, 2.9, .3)
    return min(1.04, max(0., v))


TAIL = 17  # joints


def tail(k, t):
    """Degrees joint k of the tail turns aside: a slow wave that runs down it, stronger towards the end, and the hips throw it about when it walks."""
    d = t - .20 * k
    return (.35 + .055 * k) * (1.5 * wander(d, 71, .13) + 1.1 * trunk('roll', d - .3)) + .012 * k * swung(d, 5., .2)
