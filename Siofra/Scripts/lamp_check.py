"""Whether every stone lamp of realm_shape.py has room: dry ground, flat enough, off the middle of the way, nobody waiting next to it, and how far it is to the next one.

python -E -X utf8 lamp_check.py
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realm_place as rp  # noqa: E402
import realm_shape as rs  # noqa: E402

if __name__ == '__main__':
    before = 0.
    for name, (s, off) in sorted(rs.LAMPS.items(), key=lambda k: k[1][0]):
        x, y = (float(v) for v in rs.at(s, off)[:2])
        a = np.linspace(0, 2 * np.pi, 16)
        ring = rp.land(x + 150 * np.cos(a), y + 150 * np.sin(a))
        near = min((math.dist((x, y), [float(v) for v in rs.at(p[1], p[2])[:2]]), p[0]) for p in rs.POSTS)
        print('%-9s %5.0f m (%4.0f m after the last)  ground %5.0f, uneven by %3.0f, %5.0f inside; nearest foe %s at %.1f m' % (
            name, s / 100, (s - before) / 100, rp.land(x, y), ring.max() - ring.min(), rp.inside(x, y), near[1], near[0] / 100))
        before = s
