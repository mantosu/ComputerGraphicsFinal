"""When something happens in the recorded motions: how long each is, and the seconds at which either hand is fastest and how high it is then. For whoever writes a new stroke into foe_mocap.py.

python -E -X utf8 mocap_beats.py [Stabbing ...]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body_rig as br  # noqa: E402
import fight_mocap as mo  # noqa: E402

NAMES = ('Stabbing', 'Inward', 'Outward', 'Downward', 'Power', 'Combo', 'JumpAttack', 'DodgeBack', 'Roll')

body = br.Body()
lib = mo.Library(body)
for name in sys.argv[1:] or NAMES:
    p = lib.clip(name)
    t = np.arange(len(p)) / br.FPS
    print('%-10s %.2f s, goes %4.0f cm ahead' % (name, t[-1], -(p.gone[-1, 1] - p.gone[0, 1])))
    for s in 'rl':
        at = p.at('hand_' + s) + p.gone
        v = np.linalg.norm(np.gradient(at, axis=0), axis=1) * br.FPS
        tops = [k for k in range(2, len(v) - 2) if v[k] == v[k - 2:k + 3].max() and v[k] > .45 * v.max()]
        print('   %s  %s' % (s, '  '.join('%.2f: %.0f cm/s, %.0f high' % (t[k], v[k], at[k, 2]) for k in tops)))
