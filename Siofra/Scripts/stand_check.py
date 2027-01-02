"""Does anybody stand in a wall? Looks at every foe, lamp and mist of realm_shape.py and at the way itself, and says which building of realm_places.json is closer than it may be.
Without the engine; leaning (a few degrees) is not counted. Needs numpy.

python -E -X utf8 stand_check.py
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realm_look as rl  # noqa: E402
import realm_shape as rs  # noqa: E402

_dots = {}


def dots(name, rng=np.random.default_rng(3)):
    """Points all over the surface of a model, about one for every 20 cm square."""
    if name not in _dots:
        p, _, tri = rl.load(os.path.join(rl.OUT, name + '.glb'))
        a, b, c = p[tri].transpose(1, 0, 2)
        n = np.ceil(np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2 / 400).astype(int)
        k = np.repeat(np.arange(len(tri)), np.clip(n, 1, 4000))
        u, v = rng.random((2, len(k), 1))
        u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
        _dots[name] = a[k] + (b[k] - a[k]) * u + (c[k] - a[k]) * v
    return _dots[name]


def main():
    places = json.load(open(os.path.join(rl.OUT, 'realm_places.json'), encoding='utf-8'))
    ask = [('foe %s' % p[0], p[1], p[2], 95) for p in rs.POSTS] + [('lamp %s' % k, *v, 110) for k, v in rs.LAMPS.items()]
    ask += [('way', s, 0, 70) for s in range(400, 196000, 100)]
    x, y, _, _ = rs.at(np.array([a[1] for a in ask], float), np.array([a[2] for a in ask], float))
    here = np.stack([x, y], 1)
    s = np.array([a[1] for a in ask])
    ground = np.zeros(len(ask))
    for which, name in ((s < rs.LIFT, 'up'), (s >= rs.LIFT, 'low')):
        ground[which] = rs.field(x[which], y[which], layer=name)[1]
    found = {}
    for part, stuff in places.items():
        for one in stuff['one']:
            name, px, py, pz, yaw, size = one[0], one[2], one[3], one[4], np.radians(one[7]), one[8]
            q = dots(name) * size
            near = np.nonzero(np.linalg.norm(here - (px, py), axis=1) < np.linalg.norm(q[:, :2], axis=1).max() + 150)[0]
            if not len(near):
                continue
            q = np.stack([q[:, 0] * np.cos(yaw) - q[:, 1] * np.sin(yaw) + px, q[:, 0] * np.sin(yaw) + q[:, 1] * np.cos(yaw) + py, q[:, 2] + pz], 1)
            for i in near:
                m = q[(q[:, 2] > ground[i] + 55) & (q[:, 2] < ground[i] + 185)]
                if len(m):
                    d = np.linalg.norm(m[:, :2] - here[i], axis=1).min()
                    if d < ask[i][3]:
                        found.setdefault((ask[i][0], name), []).append((ask[i][1] / 100, ask[i][2], round(float(d))))
    for (who, what), where in sorted(found.items()):
        print(who, 'too near', what, where[:6], len(where))
    print('looked at', len(ask), 'places,', sum(map(len, found.values())), 'of them too near something')


if __name__ == '__main__':
    main()
