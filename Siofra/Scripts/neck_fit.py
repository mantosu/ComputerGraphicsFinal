"""Finds the seven turns that lay a neck along a straight line, for poses that are easier to say than to guess.

    python neck_fit.py        prints STRAIGHT_A, _B, _C for aldreth_cue.py: necks drawn out in line with the back, snouts too
"""
import math

import twin_mesh as tm
import twin_rig as rig

# Which way the neck runs and which way the snout points, in the body's own space: X ahead along the back, Y left, Z away from the belly
WISH = {'A': ((1., .035, .02), (.985, .05, -.17)), 'B': ((1., -.045, -.05), (.98, -.06, -.19)), 'C': ((1., .02, -.10), None)}
START = {'A': (0., 37., 0., -14., 0., 0., 0.), 'B': (0., 37., 0., 14., 0., 0., 0.), 'C': (0., 31., 0., 0., 0., 0., 0.)}


def unit(v):
    n = math.sqrt(sum(q * q for q in v))
    return [q / n for q in v]


def apart(a, b):
    return math.degrees(math.acos(max(-1., min(1., sum(p * q for p, q in zip(unit(a), unit(b)))))))


def cost(which, turns):
    links = rig.chain(which, turns)
    last = rig.LINKS if which != 'C' else int(tm.CUT / tm.NECK * rig.LINKS)
    line, snout = WISH[which]
    far = sum(apart([q - p for p, q in zip(links[k][1], links[k + 4][1])], line) ** 2 * (.4 + k / last) for k in range(8, last - 3, 4))
    if snout:
        back = rig.undo(rig.chain(which)[-1])
        f = tm.bender(which)
        a, b = (rig.then(links[-1], rig.then(back, (rig.ONE, f(p))))[1] for p in ((12., .37, 18.6), (17., .37, 17.6)))
        far += 2. * apart([q - p for p, q in zip(a, b)], snout) ** 2
    return far + .02 * (turns[2] ** 2 + turns[5] ** 2) + .01 * sum(v * v for v in turns)


def fit(which):
    best = list(START[which])
    low, step = cost(which, best), 16.
    while step > .4:
        better = False
        for i in range(7):
            for d in (step, -step):
                v = list(best)
                v[i] += d
                if i == 6 and abs(v[i]) > 46.:
                    continue
                c = cost(which, v)
                if c < low:
                    best, low, better = v, c, True
        if not better:
            step /= 2
    return best, low


def reach(which, place, snout, start):
    """Turns that bring the skull to a place with the snout that way, without tying a knot into the neck."""
    back, f = rig.undo(rig.chain(which)[-1]), tm.bender(which)

    def off(v):
        last = rig.chain(which, v)[-1]
        a, b = (rig.then(last, rig.then(back, (rig.ONE, f(p))))[1] for p in ((12., .37, 18.6), (17., .37, 17.6)))
        return 900. * math.dist(a, place) ** 2 + .5 * apart([q - p for p, q in zip(a, b)], snout) ** 2 + .012 * sum(q * q for q in v) + .05 * (v[2] ** 2 + v[5] ** 2)
    best, low = None, 1e9
    for s in start:
        v, step = list(s), 24.
        c = off(v)
        while step > .5:
            moved = False
            for i in range(7):
                for d in (step, -step):
                    w = list(v)
                    w[i] += d
                    if abs(w[6]) > 46. or abs(w[2]) > 50. or abs(w[5]) > 50.:
                        continue
                    n = off(w)
                    if n < c:
                        v, c, moved = w, n, True
            if not moved:
                step /= 2
        if c < low:
            best, low = v, c
    return best, low


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['reach']:  # neck_fit.py reach A x,y,z x,y,z
        got = reach(sys.argv[2], *[[float(q) for q in v.split(',')] for v in sys.argv[3:5]],
                    [(62., -30., 0., 74., 62., 0., 4.), (80., 0., 0., 90., 20., 0., 0.), (40., -40., 0., 110., 60., 0., 0.), (90., -20., 0., 60., 80., 0., 0.)])
        print('(%s)   left over %.0f' % (', '.join('%.0f.' % q for q in got[0]), got[1]))
        sys.exit()
    for w in 'ABC':
        v, left = fit(w)
        print('STRAIGHT_%s = (%s)   left over %.0f' % (w, ', '.join('%.0f.' % q for q in v), left))
