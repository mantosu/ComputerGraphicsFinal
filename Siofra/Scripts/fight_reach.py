"""Whom do the strokes of the foes reach? Every stroke against somebody who stands still in front of it, as Swing() in SiofraBody.cpp reckons it.

python -E -X utf8 fight_reach.py [old] [Twin Bearer Bare ...]

For every stroke: how long before the first harm it can be seen coming, from which distances (cm between the two middles) it hits, and how fast the end of the weapon is when the harm
begins and at its fastest. old: with the numbers the game had until 31 December (nothing of the way grew with the size, and wide circles round the body).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import foe_rig as fr  # noqa: E402

FPS = br.FPS
# As in Kinds() of SiofraFoe.cpp: how much larger than its model it is, and the radius of its capsule
SIZE = dict(Drag=(1., 34., 9.), Lamp=(1., 32., 9.), Pole=(1., 33., 9.), Crawl=(1., 36., 12.), Slab=(1., 38., 15.), Twin=(1.14, 40., 12.), Bearer=(1.72, 74., 40.), Bare=(1.72, 74., 20.))  # and how wide its weapon is
WIDE, TALL = 32., 88.                      # of the visitor


def apart(a, b, c, d):
    """The least distance between the stretches a-b and c-d."""
    u = np.linspace(0, 1, 25)[:, None]
    p, q = a + u * (b - a), c + u * (d - c)
    return np.linalg.norm(p[:, None] - q[None], axis=2).min()


def ends(kind):
    _, tips = kind.arms()
    rest = kind.body.rest_p
    return lambda p: {s: tuple(p.at('hand_' + s) + p.of('hand_' + s) @ (tips[k + j] - rest[kind.body.i['hand_' + s]]) for j in (0, 1)) for s, k in (('r', 0), ('l', 2))}


def struck(name, weapon, p, move, far, old):
    """[(which hit, second)] of somebody whose middle is `far` cm ahead when the stroke begins."""
    size, radius, edge = SIZE[name]
    edge = 9. if old else edge
    long = np.arange(len(p)) / FPS
    fine = np.arange(0, move.long, 1 / 60)
    gone = np.interp(fine, long, -p.gone[:, 1]) * (1. if old else size)
    gone = np.minimum(gone, max(far - radius - WIDE, 0))
    foot, head = np.array((0, -far, WIDE)), np.array((0, -far, 2 * TALL - WIDE))
    at = {s: [np.stack([np.interp(fine, long, e[:, k]) for k in range(3)], 1) * size - np.outer(gone, (0, 1, 0)) for e in v] for s, v in weapon.items()}
    res = []
    for i, h in enumerate(move.hits):
        kind = h[4]
        for f in np.flatnonzero((fine >= h[0]) & (fine <= h[1] + 1 / 60)):
            if f == 0 or kind == 't':
                continue
            if kind == 'k':
                near = far - gone[f] < radius + WIDE + 26. if not old else far - gone[f] - radius - 40 < 78 + radius + WIDE
            elif kind == 'f':
                near = far - gone[f] < 2.1 * radius + WIDE
            elif kind == 's':
                spot = at['r'][1][f]
                near = np.hypot(spot[0], spot[1] + far) < (120 + 40 * h[3] if old else 60 + 30 * h[3]) + WIDE
            else:
                near = any(apart(at[s][0][f] * u + at[s][0][f - 1] * (1 - u), at[s][1][f] * u + at[s][1][f - 1] * (1 - u), foot, head) < WIDE * .92 + edge for s in ('rl' if kind == 'b' else kind) for u in (.5, 1.))
            if near:
                res.append((i, fine[f]))
                break
    return res


def told(name, body, old):
    kind = fr.Kind(name, body)
    weapon = ends(kind)
    for clip, (p, move) in kind.poses().items():
        if move is None or not move.hits:
            continue
        w = weapon(p)
        size = SIZE[name][0]
        fast = {s: np.linalg.norm(np.gradient(w[s][1] + p.gone, axis=0), axis=1) * FPS * size for s in w}
        rows = {far: struck(name, w, p, move, float(far), old) for far in range(int(SIZE[name][1] + WIDE), 900, 20)}
        text = []
        for i, h in enumerate(move.hits):
            if h[4] == 't':
                text.append('thrown at %.2f' % h[0])
                continue
            reach = [d for d, r in rows.items() if any(k == i for k, _ in r)]
            v = fast['l' if h[4] == 'l' else 'r']
            t = np.arange(len(v)) / FPS
            text.append('%s %.2f-%.2f hits %s, end %4.0f cm/s at first, %4.0f at its fastest (%.2f)' % (h[4], h[0], h[1], '%d-%d' % (reach[0], reach[-1]) if reach else 'NOBODY', np.interp(h[0], t, v), v.max(), v.argmax() / FPS))
        print('%-7s %-7s %.2f s, goes %4.0f | %s' % (name, clip, move.long, -p.gone[-1, 1] * (1 if old else size), '; '.join(text)), flush=True)


if __name__ == '__main__':
    me = br.Body()
    words = sys.argv[1:]
    for one in [n for n in words if n in SIZE] or SIZE:
        told(one, me, 'old' in words)
