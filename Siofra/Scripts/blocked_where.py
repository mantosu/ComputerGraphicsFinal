"""Whether what what_stops.py found in the way stands on the way itself or beside a side way, and how much room is left there. Needs numpy.

python -E -X utf8 blocked_where.py x,y [x,y ...]
"""
import sys

import numpy as np

import realm_shape as rs

names = dict(enumerate([*rs.SIDES, *rs.BACK], 1))
for word in sys.argv[1:]:
    x, y = map(float, word.split(','))
    k = int(np.hypot(rs.XY[:, 0] - x, rs.XY[:, 1] - y).argmin())
    far = np.hypot(rs.XY[k, 0] - x, rs.XY[k, 1] - y)
    side = rs.DISCS[rs.DISCS[:, 6] > 0]
    j = int(np.hypot(side[:, 0] - x, side[:, 1] - y).argmin())
    print('%7.0f %7.0f: %4.0f m, %5.0f cm from the middle of the way; %5.0f cm from the middle of %s, which is %4.0f cm wide to each side there' % (
        x, y, rs.S[k] / 100, far, np.hypot(side[j, 0] - x, side[j, 1] - y), names.get(int(side[j, 6]), int(side[j, 6])), side[j, 3]))
