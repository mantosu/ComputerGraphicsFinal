"""How deep the water is where somebody has to fight, without the engine. Above the calves one can neither run nor roll (Calf in SiofraVisitor.cpp), so no foe may wait there. Needs numpy.

python -E -X utf8 depth_check.py            every post in the river, worst first
python -E -X utf8 depth_check.py Twin       only that kind, and where round it the deep places lie
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realm_mesh as rm  # noqa: E402
import realm_shape as rs  # noqa: E402

CALF = 36.                       # one comes out of it again at 36 cm, and goes into it at 42
REACH = dict(Twin=2200., Bearer=2200.)


def round_(post, step=80.):
    """x, y and depth of everything open round a post, as far as one fights there."""
    kind, s, off = post[:3]
    px, py = (float(v) for v in rs.at(s, off)[:2])
    far = REACH.get(kind, 800.)
    k = np.arange(-far, far + 1, step)
    x, y = np.meshgrid(px + k, py + k, indexing='ij')
    h, inside, _ = rm.ground(x, y)
    keep = (np.hypot(x - px, y - py) <= far) & (inside > 60)
    return x[keep], y[keep], -h[keep], (px, py)


def main(words):
    rows = []
    for post in rs.POSTS:
        if post[1] < rs.LIFT or 104000 < post[1] or words and post[0] not in words:
            continue
        x, y, deep, (px, py) = round_(post)
        near = np.hypot(x - px, y - py) < 300
        rows.append(((deep > CALF).mean(), post, deep.max(), deep[near].max() if near.any() else 0., (x, y, deep, px, py)))
    rows.sort(key=lambda r: -r[0])
    for share, post, most, close, _ in rows:
        print('%-6s at %6.0f m, %5.0f cm aside: %3.0f %% too deep, deepest %4.0f cm, within three metres %4.0f cm' % (post[0], post[1] / 100, post[2], share * 100, most, close))
    if words:
        for share, post, _, _, (x, y, deep, px, py) in rows:
            ahead = np.radians(float(rs.at(post[1])[3]))
            a = (x - px) * np.cos(ahead) + (y - py) * np.sin(ahead)
            b = -(x - px) * np.sin(ahead) + (y - py) * np.cos(ahead)
            print(post[0], 'seen from above; the way goes up the page, every sign is two metres; # too deep, + knee to ankle, . dry, blank rock')
            for i in np.arange(2200, -2201, -200):
                line = ''
                for j in np.arange(-2200, 2201, 200):
                    q = (np.abs(a - i) < 100) & (np.abs(b - j) < 100)
                    line += ' ' if not q.any() else '#' if deep[q].max() > CALF else '+' if deep[q].max() > 0 else '.'
                print('   |' + line + '|')


if __name__ == '__main__':
    main(sys.argv[1:])
