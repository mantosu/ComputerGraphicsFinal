"""What strikes what, and when, in the waking of Aldreth: shared by build_cine.py, which shows it, and sound.py, which makes it heard.

Forward events carry the second of the film; the ones of the fall that runs backwards carry the second of that fall, see back().
"""
import functools
import math

import aldreth_cue as cue
import ruin_mesh as rm
import views


@functools.lru_cache(None)
def fall(kind):
    return rm.fall(kind)


def spot(c):
    (x, y), _, _ = cue.COLUMNS[c]
    return x, y + cue.AXIS


def length():
    return max(len(fall(kind)[0]) / rm.RATE + late for _, (kind, _, late), _ in cue.COLUMNS)


def back(t):
    """Second of the first fall that the film shows at t, running down to 0: gathers speed, keeps it, and comes to rest."""
    a, b = cue.UNDO
    u, e = min(1., max(0., (t - a) / (b - a))), .16
    v = 1 / (1 - e)
    if u < e:
        s = v * u * u / (2 * e)
    elif u > 1 - e:
        s = 1 - v * (1 - u) ** 2 / (2 * e)
    else:
        s = v * (u - e / 2)
    return length() * (1 - s)


def turned(c, bearing, x, y):
    """A place beside a column that falls that way. The simulation falls along +y."""
    a = math.radians(bearing - 90)
    bx, by = spot(c)
    return bx + x * math.cos(a) - y * math.sin(a), by + x * math.sin(a) + y * math.cos(a)


def pieces(c, t):
    """[(x, y, z, roll, pitch, yaw)] of a column's pieces at a second of the film, cm and degrees."""
    _, (kind, bearing, late), (kind2, bearing2, start) = cue.COLUMNS[c]
    if t < cue.UNDO[1]:
        rows = rm.state(fall(kind)[0], back(t) - late)
    else:
        rows, bearing = rm.state(fall(kind2)[0], t - start), bearing2
    # Standing, every piece must look the way it was cut, so the turn of the fall is taken out of its yaw and put back into the lean
    res = []
    for x, y, z, roll, pitch, yaw in rows:
        wx, wy = turned(c, bearing, x, y)
        res.append((wx, wy, z, math.degrees(roll), math.degrees(pitch), bearing - 90 + math.degrees(yaw)))
    return res


def hits(forward=True):
    """[(second, x, y, strength)]"""
    res = []
    for c, (_, (kind, bearing, late), (kind2, bearing2, start)) in enumerate(cue.COLUMNS):
        if forward:
            kind, bearing, late = kind2, bearing2, start
        for t, x, y, hard in fall(kind)[1]:
            res.append((t + late,) + turned(c, bearing, x, y) + (hard,))
    return sorted(res)


def rings():
    """What sends rings over the mirror: [(second, x, y, strength, 1 if that second belongs to the fall that runs backwards)]."""
    res = [(t, x, y, .12 + .55 * hard, 0) for t, x, y, hard in hits()]
    res += [(t, x, y, .12 + .55 * hard, 1) for t, x, y, hard in hits(False) if hard > .2]
    return res + [(t, x, y, hard, 0) for t, x, y, hard in list(cue.DRIPS) + views.footfalls()]


if __name__ == '__main__':
    print('first fall lasts %.1f s' % length())
    print('forward', ['%.1f' % h[0] for h in hits()])
    print('%d rings on the water' % len(rings()))
