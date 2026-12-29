"""The film in which one meets the Ancestor Spirit: which shot comes when. Read by the levels (build_ancestor*.py) and by the sound (ancestor_sound.py).

The order is that of the game, taken from a recording of it (Saved/DeerRef/siofra_open_wide.png): a paved road under stars, a skull with antlers that
glows, a gate of golden mist, the marsh, and antlers that show in the mist before the animal does. The game has no cutscene there; the lenses, and
the call at the end, are put together here from pictures of the fight.
"""
FPS = 30
SHOTS = (  # name, the level it is filmed in, seconds
    ('Road', 'AncestorRoad', 6.), ('Skull', 'AncestorRoad', 5.), ('Flare', 'AncestorRoad', 3.),
    ('Gate', 'AncestorGate', 5.5), ('Through', 'AncestorGate', 3.5),
    ('Marsh', 'Ancestor', 6.), ('Walk', 'Ancestor', 6.), ('Over', 'Ancestor', 4.5), ('Face', 'Ancestor', 6.5), ('Call', 'Ancestor', 5.5), ('Cry', 'Ancestor', 3.5),
    ('Gaze', 'Ancestor', 5.),
)
FILMS = ('AncestorRoad', 'AncestorGate', 'Ancestor')
END = sum(s for _, _, s in SHOTS)
TAIL = 2.5  # black, while the cave still rings
RATE = .58  # the animal stands 2.7 times as high as the one whose steps were recorded, and big animals step more slowly
STRIDE = 66.  # cm, one step of the visitor
SLOWS = .9    # seconds they take to come to rest
# Where the visitor walks: from, to, (the seconds of the shot in which they are at these two points). At the first point a foot comes down; where they
# stop within the shot, the way is so many and a half steps long, so that the feet are side by side then
VISITOR = dict(Road=((330., 125.), (1100., 110.), (-.6, 6.9)), Skull=((2454., 125.), (2750., 100.), (-.5, 3.2)), Gate=((260., 20.), (900., 5.), (-.5, 6.4)),
               Through=((1230., 5.), (1760., 0.), (-.6, 4.6)), Marsh=((-185., 100.), (-20., 95.), (-.8, 2.2)))
LIFT = .6  # the seconds of its call that are over when Call begins; the head goes up from 1.2 to 4.8, is held to 8.2 and is down at 11.4 (MADE in stag_rig.py)


def frames(film):
    """{shot: (first frame, the one after its last)} within one level's film."""
    res, f = {}, 0
    for name, where, s in SHOTS:
        if where == film:
            res[name] = (f, f + round(s * FPS))
            f += round(s * FPS)
    return res


def start(name):
    """Seconds from the beginning of the whole."""
    t = 0.
    for n, _, s in SHOTS:
        if n == name:
            return t
        t += s
    raise KeyError(name)


def length(name):
    return next(s for n, _, s in SHOTS if n == name)


def walked(shot, t):
    """(cm the visitor has gone at second t of a shot, cm a second); the last steps are slower."""
    (x0, y0), (x1, y1), (s0, s1) = VISITOR[shot]
    speed = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5 / (s1 - s0 - SLOWS / 2)
    sec = min(max(t - s0, 0.), s1 - s0)
    late = max(0., sec - (s1 - s0 - SLOWS))
    return speed * (sec - late * late / (2 * SLOWS)), 0. if sec in (0., s1 - s0) else speed * (1 - late / SLOWS)


def called(t):
    """How far the call has gone at second t of the whole: (seconds into Lift)."""
    return t - start('Call') + LIFT


def lit(t):
    """How much brighter than usual the antlers burn at second t of the whole, 0 to 1. It rises with the head and never quite goes out again."""
    def step(a, b, x):
        u = min(1., max(0., (x - a) / (b - a)))
        return u * u * (3 - 2 * u)
    c = called(t)
    return step(3.2, 5.2, c) * (1 - .72 * step(8.4, 11.6, c)) if c > 0 else 0.
