"""When and where the hooves of the walking animal come down, for the rings on the water of build_ancestor.py.

python -E -P stag_steps.py    writes Saved/Stag/steps.json: [seconds into Walk, x, y] of every hoof in one round of the clip (x to its left, y to its tail, cm)
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stag_look as sl  # noqa: E402
import stag_rig as r  # noqa: E402

src = r.Source()
turn, place = r.motion(src, 'Walk')
clock = np.linspace(0, src.seconds['Walk'], len(turn))
rows = []
for leg in r.LEGS:
    i = r.AT[leg[-1]]
    toe = place[:, i] + np.einsum('fij,j->fi', turn[:, i], r.ends()[i] - r.REST[i])
    z = place[:-1, i, 2]  # the last frame is the first again
    low = z < z.min() + .22 * (z.max() - z.min())
    down = [f for f in range(len(z)) if low[f] and not low[f - 1]]
    lift = [f for f in range(len(z)) if not low[f] and low[f - 1]]
    print('%-10s height %.1f to %.1f cm, down at %s, up at %s of %.2f s' % (leg[-1], z.min(), z.max(), [round(clock[f], 2) for f in down], [round(clock[f], 2) for f in lift], clock[-1]))
    rows += [[float(clock[f]), float(toe[f, 0]), float(toe[f, 1]), power] for frames, power in ((down, 1.), (lift, .5)) for f in frames]
with open(os.path.join(sl.OUT, 'steps.json'), 'w') as f:
    json.dump(dict(seconds=src.seconds['Walk'], steps=sorted(rows)), f)
