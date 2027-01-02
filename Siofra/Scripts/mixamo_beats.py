"""When something happens in the motions of mixamo.py: how fast the point of the sword is, where it is, how far the hips have come, which foot stands.

python -E -X utf8 mixamo_beats.py Combo Power ...
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import mixamo as mx  # noqa: E402

if __name__ == '__main__':
    me = br.Body()
    for one in sys.argv[1:]:
        p = mx.load(me, one)
        hand, d, _ = mx.held(me, p)['r']
        tip = hand + 92 * d
        v = np.linalg.norm(np.gradient(tip + p.gone, axis=0), axis=1) * br.FPS
        feet = [np.linalg.norm(np.gradient(p.at('ball_' + s) + p.gone, axis=0), axis=1) * br.FPS for s in 'lr']
        print(one)
        for f in range(0, len(p), 2):
            ahead = -tip[f, 1]
            print('  %.2f s  tip %5.0f cm/s  ahead %4.0f left %4.0f up %4.0f   gone %4.0f   hips %3.0f  %s%s' % (
                f / br.FPS, v[f], ahead, tip[f, 0], tip[f, 2], -p.gone[f, 1], p.at('pelvis')[f, 2], 'L' if feet[0][f] < 40 else '-', 'R' if feet[1][f] < 40 else '-'))
