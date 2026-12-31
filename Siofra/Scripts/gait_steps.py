"""When the feet come down in the gaits of the visitor: how many strides one round of each clip holds.

python -E -X utf8 gait_steps.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import fight_kit as kit  # noqa: E402

if __name__ == '__main__':
    body = br.Body()
    for name in ('WalkFwd', 'JogFwd', 'WalkBwd', 'WalkLeft', 'WalkRight'):
        p, way, seconds = kit.cycle(body, name)
        for s in 'lr':
            z = p.at('foot_' + s)[:-1, 2]
            low = z < z.min() + .25 * (z.max() - z.min())
            print('   %s foot comes down at %s of the round' % (s, (np.flatnonzero(low & ~np.roll(low, 1)) / len(z)).round(2)))
        c = body.clips[name]
        gaps = [(m, min(np.linalg.norm(c.place[k + m] - c.place[k], axis=-1).mean() for k in range(len(c) - m))) for m in range(14, len(c))]
        print('   frames in the clip: %d; how well its ends meet after so many frames:' % len(c), ' '.join('%d:%.1f' % g for g in gaps))
