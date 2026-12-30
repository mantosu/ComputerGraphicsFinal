"""The shape of the way behind the blue gate, after Saved/DeerRef/er_plaza.png, er_stairs.png and er_road.png: a small square that lies half under water,
a long flight of stairs between burning pillars, a gateway in a great wall, and behind it the paved road to the remains. Used by cg_mesh.py, cleft_mesh.py,
court_mesh.py, build_court.py and build_ancestor_road.py, so that ground, stones and plants agree. SiofraJourney.cpp has some of the numbers too.

Everything is given in the coordinates of L_SiofraAncestorRoad: cm, x along the way, y to the right, z up, the road at about 90. The functions take
numbers as well as numpy arrays.
"""
import math

ROAD_AT = (26700., -1950., 1050.)  # where the origin of that level lies in the level of the bank
WATER = -ROAD_AT[2]                # so the river stands this high here
BEGINS = -7680.                    # the end of the cleft
FOOT, TOP = -3850., -1700.         # the first and the last edge of the stairs
STEPS, HALF = 55, 560.             # how many, and half their width
FOOT_Z, TOP_Z = WATER + 45., 90.
WALL_X = -1600.                    # the middle of the great wall
TREAD, RISER = (TOP - FOOT) / STEPS, (TOP_Z - FOOT_Z) / STEPS
SLOPE = math.degrees(math.atan2(TOP_Z - FOOT_Z, TOP - FOOT))
PILLARS = [FOOT + (TOP - FOOT) * u for u in (.05, .35, .65, .93)]  # x of the pairs beside the stairs
PILLAR_Y = 755.
SKULL_X = 3080.                    # where the remains lie


def clip(v, lo, hi):
    return v.clip(lo, hi) if hasattr(v, 'clip') else min(hi, max(lo, v))


def smooth(a, z, x):
    u = clip((x - a) / (z - a), 0., 1.)
    return u * u * (3 - 2 * u)


def rise(x):
    """The road climbs a little to where the remains lie."""
    return 90 + 130 * smooth(600, 3100, x)


def stair(x):
    """Height of the stairs, as a slope through the middle of every step."""
    return FOOT_Z + (clip(x, FOOT, TOP) - FOOT) / (TOP - FOOT) * (TOP_Z - FOOT_Z)


def pond(x, y):
    return smooth(-7150, -6500, x) * smooth(-4150, -4750, x) * smooth(1250, 750, y)


def court(x, y):
    """The square: a pond in its middle, a bank that climbs to the cliff on the right, open water on the left."""
    h = 40 - 64 * pond(x, y)
    h = h + 90 * smooth(620, 1500, y) + 330 * smooth(1300, 2900, y)
    h = h + 520 * smooth(-4500, -1900, x) * smooth(850, 1700, y)               # it climbs beside the stairs
    return WATER + h - 60 * smooth(-1000, -1700, y) - 170 * smooth(-1500, -2600, y)  # and on the left the river comes in


def terrace(x, y):
    """What the great wall carries: the road and the strips beside it. On the left it breaks off over the water."""
    d = clip(abs(y) - 560, 0., 1e6)
    return rise(x) - 9 + 34 * smooth(0, 260, d) + 30 * smooth(300, 1500, d) + 190 * smooth(2300, 3900, y) - 1500 * smooth(2350, 2950, -y)


def ground(x, y):
    """Without the small bumps that cg_mesh.py adds."""
    u = smooth(WALL_X - 60, WALL_X + 20, x)
    return court(x, y) * (1 - u) + terrace(x, y) * u - 165 * smooth(BEGINS - 110, BEGINS - 1210, x)  # it comes up out of the river, in the cleft
