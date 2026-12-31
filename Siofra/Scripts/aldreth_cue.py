"""The waking of Aldreth, second by second. Plain numbers, shared by twin_rig.py (bones), build_cine.py (cameras, light, water) and sound.py.

Fourth version, staged the way the user wrote it down on 24 December 2026: it already hangs asleep in the air when the film begins. Someone wakes on the
water, gets up and looks at it; the lens goes up to it and passes over a wing, a claw, its scars. A hard cut to behind the visitor: it falls, and lies
there like something dead. One eye opens. Seen from the side it gets up, shakes itself, sees to its shoulder, opens both wings and shuts them. Then it
speaks, and while it speaks nobody looks at its heads: it walks, trails its tail through the water, lays a wing over the visitor.
No white picture, no columns that rise and break, no lightning, no roar. The lens never shakes.

Motion is a list of intentions (when it begins to move, how long that takes, where to) instead of poses to stop at. Intentions may overlap, every part
answers on a spring of its own, and what hangs is swung by the trunk it hangs on. twin_rig.py keeps necks and tail from sinking into the ground.
"""
import functools
import json
import math
import os
import random

FPS = 30  # what Unreal's glTF importer bakes animation at
END = 174.

# name, first second; each shot lasts until the next one begins
SHOTS = (('Lie', 0.), ('Rise', 8.), ('Hang', 23.), ('Web', 31.5), ('Claw', 37.5), ('Scar', 43.), ('Fall', 50.), ('Still', 65.), ('Eye', 70.5), ('Stand', 79.), ('Groom', 95.5), ('Spread', 107.),
         ('Foot', 119.), ('Under', 124.6), ('Tail', 131.5), ('Last', 142.6), ('Shroud', 149.), ('Name', 162.))
GETS_UP = (9., 17.)  # the visitor, to their feet and with the head laid back; ruin_mesh.STEPS must be as many frames

# It hangs HIGH above the place where it will stand, lets go at FALLS and strikes the water at HIT; lying, its trunk is LOW beneath where it is when it stands. Drake units, 12 m each
HIGH, LOW = 2.4, 1.25  # upright, its snouts are 120 m up and the roof over it is at 135
FALLS = 53.
G = 9.81 / 12.
HIT = FALLS + math.sqrt(2 * (HIGH + LOW) / G)
RISE, STOOD = 82.6, 93.6  # its chest leaves the water, it stands
SHAKES = 96.2  # and throws the water off

# Draft lines: from, to, words
LINES = ((119.6, 122.2, 'Thou’rt come, then.'),
         (123.6, 126.4, 'I knew thee at the first fire.'),
         (127.2, 130.2, 'And at every one thereafter.'),
         (132.6, 137., 'Thy people asked of me one night, to bury their dead.'),
         (138., 142., 'I have kept it for them. Every star of it.'),
         (143.8, 147.8, 'Thou’rt the last they left unburied.'),
         (150.2, 154., '...Come. Lie down among them.'),
         (155.6, 160., 'The night is long, and there is room in it yet.'))
TITLE = (166., 172.4)

# Turns of a neck, in the order of twin_mesh.POSE: near bend yaw, pitch, roll; far bend yaw, pitch, roll; and the nod of the head
# Asleep in the air like Placidusax: the trunk upright, the necks drawn out to the sky in line with it, the wings folded round everything. From neck_fit.py
DRAWN_A, DRAWN_B, DRAWN_C = (-12., 42., 12., 6., 5., 0., -46.), (16., 45., -8., -10., 5., -3., -46.), (4., 40., 0., 2., -7., 2., 0.)
TRAILS_A, TRAILS_B, TRAILS_C = (8., -30., 0., -4., -34., 0., -30.), (-10., -24., 0., 4., -44., 0., -34.), (-2., -40., 0., 4., -20., 4., 0.)  # falling, left behind
FALLEN_A, FALLEN_B, FALLEN_C = (26., 88., 0., -44., -40., 14., -4.), (-30., 92., 0., -26., -40., -20., 0.), (-4., 60., 0., 14., 10., 8., 0.)  # laid out on the water
LIFTS = (16., 54., 0., -26., -8., 4., -18.)  # the first thing that moves
PROUD, SPIRE = (4., -44., 0., -14., 46., 0., -6.), (2., -60., 0., -12., 44., 0., 8.)
TURNS, NIBBLES = (108., 52., -10., 24., 92., -42., -40.), (112., 60., -10., 28., 98., -46., -46.)  # round to its own shoulder, from neck_fit.py reach
STALKS = (-4., 4., 0., -6., 44., 0., -26.)  # how it carries the head while it walks
LOOK, NEAR = (-12., 10., 0., -4., 62., 0., -40.), (-20., 34., 0., 0., 50., 0., -50.)
BOWED, STIRS, AWAKE = (-8., -52., 0., 10., 98., -5., 0.), (-6., -46., 0., 10., 92., -4., -6.), (2., -8., 0., 10., 62., 0., -36.)  # the other one sleeps standing, chin on its breast
WOKEN = (-2., -8., 0., -10., 62., 0., -36.)
HELD = (-2., -44., 0., 10., 66., 8., 0.)  # the one that was torn off still moves with them
# where each begins; then (second it sets out, seconds the way takes, where to)
NECKS = {
    'A': (DRAWN_A, (FALLS + .35, 1.7, TRAILS_A), (HIT - .15, 1.5, FALLEN_A), (79.8, 4.2, LIFTS), (85., 6.4, PROUD), (99.4, 2.8, TURNS), (102., .9, NIBBLES), (102.9, .8, TURNS), (103.8, .9, NIBBLES), (105., 3.4, PROUD),
          (108., 3., SPIRE), (113.4, 4., LOOK), (118., 4., STALKS), (134., 5., LOOK), (142., 5., NEAR), (160.5, 6.5, WOKEN)),
    'B': (DRAWN_B, (FALLS + .35, 1.6, TRAILS_B), (HIT + .05, 1.6, FALLEN_B), (85.6, 7.6, BOWED), (163.4, 2.4, STIRS), (165., 6., AWAKE)),  # it never woke
    'C': (DRAWN_C, (FALLS + .35, 1.4, TRAILS_C), (HIT - .1, 1.2, FALLEN_C), (84., 7., HELD))}
# How much of a neck's own weight nothing carries: at 1 it lies on the water from end to end, twin_rig.turns_at() sees to that
LAID = {'A': ((0., 0.), (HIT + .35, 0.), (HIT + 1.7, 1.), (79.9, 1.), (83.4, 0.), (END, 0.)), 'B': ((0., 0.), (HIT + .55, 0.), (HIT + 2.1, 1.), (85.8, 1.), (90.4, 0.), (END, 0.)), 'C': ((0., 0.), (END, 0.))}

# The wings: how far open, and what share each of these ways has in them, see wing_mesh.LIMP: folded round the sleeper, streaming up behind the fall, thrown down on the water
WINGS = ((.55, 1., 0., 0.), (FALLS + .3, 1.5, (.55, 0., 1., 0.)), (HIT - .1, 1.7, (.55, 0., 0., 1.)), (83.2, 6.4, (.34, 0., 0., 0.)), (90.6, 3.4, (.18, 0., 0., 0.)), (95.6, .8, (.27, 0., 0., 0.)), (98.8, 1.6, (.17, 0., 0., 0.)),
         (108.2, 3.6, (1., 0., 0., 0.)), (113.6, 4., (.16, 0., 0., 0.)), (131., 4., (.24, 0., 0., 0.)), (163., 5.4, (.92, 0., 0., 0.)))
SHROUD = ((0., 0.), (146.5, 0.), (156.5, 1.), (160.6, 1.), (165., 0.), (END, 0.))  # the left one, laid over the visitor

# Where each foot is put down, drake units ahead of and out from where it stands at rest, and how far the toes turn out; first as it was thrown there
SPRAWL = {'arm.L': (.34, .46, 28.), 'arm.R': (-.16, .52, 40.), 'leg.L': (.26, .34, 16.), 'leg.R': (-.42, .30, 34.)}
# Steps: the leg, the second it leaves the ground, the one it is down again, where to
STRIDES = (('arm.L', 81.6, 83., (.02, .03, 0.)), ('arm.R', 83., 84.5, (0., 0., 0.)), ('leg.L', 86.8, 88.3, (.02, .02, 0.)), ('leg.R', 88.2, 89.8, (0., 0., 0.)),
           ('arm.L', 119.9, 121.9, (.62, 0., 0.)), ('leg.R', 121.2, 123., (.60, 0., 0.)), ('arm.R', 122.6, 124.6, (1.05, 0., 0.)), ('leg.L', 124., 125.8, (1.05, 0., 0.)),
           ('arm.L', 125.4, 127.4, (1.52, 0., 0.)), ('leg.R', 126.8, 128.6, (1.50, 0., 0.)), ('arm.R', 128.2, 130.2, (1.92, 0., 0.)), ('leg.L', 129.6, 131.4, (1.90, 0., 0.)), ('arm.L', 131., 133., (1.92, 0., 0.)), ('leg.R', 132.4, 134.2, (1.90, 0., 0.)))
CLIMB = 2.9 / 12.  # how high a foot is lifted, drake units

# Everything else that changes: (second, value), eased from one to the next
TRACKS = dict(
    # How far the trunk is below its standing height once it has come down: chest first, then the hind quarters, a breath between them
    Height=((0., -LOW), (81.8, -LOW), (85.4, -.98), (86.4, -1.0), (90.2, -.27), (91., -.28), (STOOD, 0.), (END, 0.)),
    EyeA=((0., 0.), (73.4, 0.), (74.6, .16), (75.4, .13), (77.4, 1.), (END, 1.)),
    EyeB=((0., 0.), (165.2, 0.), (166., .30), (166.6, .22), (167.8, 1.), (END, 1.)),
    Bright=((0., .9), (161., .9), (166., 1.4), (END, 1.4)),                 # the stars, brighter, never another colour
    Mist=((0., .030), (HIT, .030), (HIT + 2.6, .11), (HIT + 9., .034), (END, .024)))              # density of the fog; what it struck out of the lake hangs there for a while
PITCH = ((0., -85.), (FALLS + .1, -85.), (HIT + .1, -8.), (HIT + 1.1, -10.), (81.6, -10.), (85.2, -19.), (86.4, -18.), (90.4, -5.), (STOOD, 0.), (107.8, 0.), (110.6, -7.), (113., -6.), (117., 3.), (131., 3.), (143., 6.), (160., 6.), (166., 0.), (END, 0.))
# degrees the trunk is tipped forward; upright with its belly to the visitor while it sleeps
ROLL = ((0., 0.), (FALLS, 0.), (HIT - .4, -12.), (HIT + .8, -8.), (81.6, -8.), (85., -3.), (87., -4.), (91., 0.), (END, 0.))  # its left side down: that is the side it is seen from
YAW = ((0., -7.), (23., -2.), (50., 5.), (HIT, 7.), (82., 7.), (91., 0.), (END, 0.))
HOVER = 11.  # seconds from the top of its slow rise and fall to the next
DROOP = ((0., 0.), (FALLS, 0.), (HIT - .8, -4.5), (HIT + .1, -4.), (HIT + 1.1, 8.), (84., 8.), (STOOD, .4), (122., .5), (131., 7.), (142., 7.), (148.5, .3), (END, .3))  # degrees each joint of the tail hangs below the last; the ground stops it
SWEEP = ((0., .5), (HIT, .3), (84., .3), (STOOD, 1.), (129., 1.), (134., 3.4), (142., 3.4), (148., 1.), (END, 1.))  # how far the tail swings
LIFE = ((0., 1.), (FALLS - .4, 1.), (FALLS + .4, 0.), (74., 0.), (79., 1.), (END, 1.))  # breath, and all the little stirrings of something that lives
HEAVE = ((0., 0.), (HIT - .05, 0.), (HIT + .1, 1.), (HIT + 6., .12), (HIT + 12., 0.), (RISE - 1., 0.), (RISE + 1.4, .45), (89., .5), (STOOD + .4, .2), (STOOD + 3., 0.), (END, 0.))  # how hard the ground moves
JAW = ((0., 0.), (END, 0.))  # degrees; speech comes from the voice itself

AXIS = 120.  # y of the line from the visitor to the beast
DRIPS = ((1.6, -480., -40., .03), (4.4, -180., 210., .03), (7.0, -520., 60., .03), (19.6, -250., 330., .03), (51.2, -900., 40., .03), (68.6, 2600., -900., .03), (145.2, -250., 330., .03), (170.2, -1100., 260., .03))
# drops from the roof, seen and heard: second, x, y, strength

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
                if takes < 4. and t < a + .5 and not FALLS - 1. < a < HIT + 1.:  # nothing that falls means to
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


@functools.lru_cache(None)
def _lung():
    x, res = 0., []
    for i in range(COUNT):
        res.append(x)
        x += at(LIFE, i / RATE) / RATE
    return res


def lung(t):
    """The clock its breath goes by: it stands still while nothing in there breathes."""
    return read(_lung(), t)


def aloft(t):
    """1 while its feet hang in the air, 0 once they are on the ground."""
    return 1. - ease((t - HIT + .30) / .42)


def flung(t):
    """0 while its legs hang, 1 while the fall drags them up."""
    return ease((t - FALLS - .1) / 1.6)


def step(leg, t):
    """(ahead, out, degrees the toes turn out, up, degrees the toes hang) of a foot on the ground, drake units, from where it stands at rest."""
    spot, up, dip = SPRAWL[leg], 0., 0.
    for name, a, b, to in STRIDES:
        if name == leg and t > a:
            u = min(1., (t - a) / (b - a))
            k = ease(u / .94)
            spot = tuple(p + (q - p) * k for p, q in zip(spot, to))
            if u < 1:
                high = CLIMB * (1. if a > STOOD else .55)  # lying, it only drags them in
                up, dip = high * math.sin(math.pi * u ** .72) ** 1.15, (26. if a > STOOD else 14.) * math.sin(math.pi * u) ** 1.5 * (1 - .5 * ease(u))
    return spot + (up, dip)


def shaking(t):
    """Degrees it rolls to and fro like a wet dog, only that this one weighs what a hill weighs."""
    d = t - SHAKES
    return 7.5 * ease(d / .5) * ease((3.1 - d) / 1.6) * math.sin(2 * math.pi * .95 * d) if 0 < d < 3.1 else 0.


@functools.lru_cache(None)
def _trunk():
    """Curves of the trunk: how high, how far ahead, how far aside, tipped forward, rolled, turned."""
    legs = tuple(SPRAWL)

    def aside(t):
        return sum((-1 if name.endswith('L') else 1) * math.sin(math.pi * min(1., max(0., (t - a + .25) / (b - a + .25)))) for name, a, b, _ in STRIDES)  # onto the legs that stay

    def jolt(t):
        res = 0.
        for name, _, b, _ in STRIDES:
            d = t - b
            if 0 < d < 5:
                res -= (1. if name.startswith('arm') else .7) * (1. if b > STOOD else .4) * math.exp(-1.9 * d) * math.sin(4.4 * d)
        d = t - STOOD
        return res - (1.4 * math.exp(-1. * d) * math.sin(2.9 * d) if d > 0 else 0.)
    ahead = spring(lambda t: sum(step(leg, t)[0] for leg in legs) / 4 * ease((t - STOOD) / 2.), .45, 1.)
    low = []
    for i, v in enumerate(spring(lambda t: at(TRACKS['Height'], t), .7, .62)):
        t = i / RATE
        if t < HIT:  # it hangs there, slowly up and down; then nothing holds it any more
            d = max(0., t - FALLS)
            v = HIGH + .055 * math.sin(2 * math.pi * t / HOVER) * ease((FALLS - t) / 3.) - .5 * G * d * d
        low.append(v + .012 * jolt(t) + (.035 * math.exp(-2.4 * (t - HIT)) * math.sin(6. * (t - HIT)) if t > HIT else 0.))
    rolled = spring(lambda t: at(ROLL, t), .6, .7)
    return dict(low=low, ahead=ahead, aside=[.045 * v for v in spring(aside, .5, .8)], roll=[1.5 * v + r + shaking(i / RATE) for i, (v, r) in enumerate(zip(spring(aside, .45, .7), rolled))],
                pitch=[v - .55 * jolt(i / RATE - .08) for i, v in enumerate(spring(lambda t: at(PITCH, t), .6, .6))], yaw=spring(lambda t: at(YAW, t), .4, .9))


def trunk(name, t):
    return read(_trunk()[name], t)


@functools.lru_cache(None)
def _swung(period, damp):
    """Degrees by which a long thing hanging on the shoulders lags behind them: a pendulum pushed about by what they do."""
    c, w = _trunk(), 2 * math.pi / period
    place = [a + b * math.radians(1.) * -1.4 + .7 * z * (0. if i < (HIT + .1) * RATE else 1.) for i, (a, b, z) in enumerate(zip(c['ahead'], c['pitch'], c['low']))]
    x, v, res = 0., 0., []
    for i in range(COUNT):
        push = (place[min(i + 1, COUNT - 1)] - 2 * place[i] + place[max(i - 1, 0)]) * RATE ** 2
        if abs(i / RATE - HIT) < .3:
            push = 0.  # the blow itself is in the poses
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
    alive = at(LIFE, t)
    calm *= alive
    breath = 2 * math.pi * lung(t) / BREATH
    s = swung(t - .1, *hang[:2]) * hang[2]
    late = swung(t - .45, *hang[:2]) * hang[2]
    v[0] += calm * 1.1 * wander(t, seed, .16)
    v[1] += .7 * alive * math.sin(breath) + .35 * s
    v[3] += calm * 1.8 * wander(t - .4, seed + 1, .19)
    v[4] += -.8 * alive * math.sin(breath - .8) + .75 * late
    v[5] += calm * 1.6 * wander(t - .5, seed + 2, .17)
    v[6] += .5 * late
    v[0] += .5 * shaking(t - .2)
    v[3] += (1.7 if which == 'A' else 2.3) * shaking(t - .42)  # the necks go round after the shoulders, and further
    v[5] += 1.4 * shaking(t - .6)
    if which == 'A':
        up = ease((t - RISE) / 6.)
        v[0] -= 1.3 * up * (trunk('roll', t - .25) - shaking(t - .25))  # walking, the head swings against the shoulders and stays level
        v[3] += 2.1 * up * (trunk('roll', t - .55) - shaking(t - .55))
        v[4] += 3.2 * mood(t - .1, .45)  # it leans into its words
        v[6] += 3. * mood(t, .3) - 1.6 * mood(t, .11) - .12 * at(JAW, t)  # and an opening mouth lifts the skull a little
    return v


@functools.lru_cache(None)
def _wings():
    return [spring(intent(WINGS, lambda p, i=i: p[i]), .5, .6 if i == 0 else .85) for i in range(4)]


def wing(side, t, k):
    """(how open, folded round it, streaming, thrown down, laid over someone) of one part of a wing: 0 the arm, 1 to 4 the fingers, 5 to 8 their ends. The arm leads and
    the web drags behind it; the two are never quite together."""
    lag = .24 * side + (.17 * k if k < 5 else .45 + .14 * (k - 4))
    alive = at(LIFE, t)
    v = read(_wings()[0], t - lag) * (1. - .05 * side)
    v += alive * (.010 * math.sin(2 * math.pi * lung(t - lag) / BREATH) + .012 * wander(t - lag, 51 + side, .21)) - .0045 * swung(t - lag, 2.9, .3)
    v += .05 * shaking(t - lag) / 7.5
    share = [min(1., max(0., read(row, t - lag))) for row in _wings()[1:]]
    return (min(1.04, max(0., v)),) + tuple(share) + (at(SHROUD, t - lag) if side == 0 else 0.,)


TAIL = 17  # joints


def tail(k, t):
    """(degrees joint k of the tail turns aside, degrees it hangs): a slow wave that runs down it, stronger towards the end, and the hips throw it about when it walks."""
    d = t - .20 * k
    roll = trunk('roll', d - .3) * ease((t - RISE) / 6.)
    aside = at(SWEEP, t) * (.35 + .055 * k) * 1.5 * wander(d, 71, .13) + (.35 + .055 * k) * 1.1 * roll + .012 * k * swung(d, 5., .2)
    kept = 1. - ease((t - FALLS - .1 - .04 * k) / 1.5)  # asleep in the air it is laid in a ring below the feet, like a cat's
    aside = aside * (1. - .7 * kept) - 22. * kept * ease((k - 2.5) / 3.)
    return aside, at(DROOP, t - .05 * k) * (.55 + .06 * k) + 22. * kept * ease((6.5 - k) / 3.)
