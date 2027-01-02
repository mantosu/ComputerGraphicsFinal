"""Do the strokes of the visitor hit when one sees them hit? Every stroke against somebody who stands still, once as Swing() and Meets() in SiofraBody.cpp reckon it, once as one sees it.

python -E -X utf8 blade_reach.py [length of the blade, cm] [Slash1 ...]

Seen: the steel itself (half as wide as it is) goes into a body, a column BODY cm thick to each side, while it moves faster than FAST. For every stroke, straight ahead and 40 degrees to
both sides: the furthest distance between the two middles (cm) that hits in the game / that one sees. 'early' and 'late': how long the steel is in the body before the game begins to count
and after it has stopped.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import fight_kit as kit  # noqa: E402
import fight_mocap as fc  # noqa: E402
import fighter_rig as fr  # noqa: E402

FPS = br.FPS
STROKES = ('Slash1', 'Slash2', 'Slash3', 'Heavy', 'Lunge', 'RollCut')
WIDE, FOE, TALL = 32., 34., 92.            # the capsule of the visitor, and of a foe like the first ones
BODY, STEEL, FAST = 19., 2.5, 350.         # what one sees of a foe, the steel, and cm a second below which nobody takes it for a stroke
GAME = FOE * .92, 14.                     # Meets(): how thick a foe counts, and EdgeWide of the visitor


def apart(a, b, c, e):
    """Least distance between a[i]-b[i] and the upright stretch c-e, for all i."""
    u = np.linspace(0, 1, 40)[:, None, None]
    q = a + u * (b - a)
    z = np.clip(q[..., 2], c[2], e[2])
    return np.linalg.norm(q - np.stack([np.broadcast_to(c[0], z.shape), np.broadcast_to(c[1], z.shape), z], -1), axis=-1).min(0)


def main(words):
    long = next((float(w) for w in words if w.replace('.', '').isdigit()), fr.BLADE)
    body = br.Body()
    fr.fists(body)
    d, _ = kit.held_axes(body.hands['r'])
    top = body.rest_p[body.i['hand_r']] + body.grip['r'] + fr.BEGINS * d
    ends = [top + 4 * d - body.rest_p[body.i['hand_r']], top + long * d - body.rest_p[body.i['hand_r']]]
    lib = fc.Library(body)
    for name in [w for w in words if w in STROKES] or STROKES:
        p, m = lib.take(name)
        t = np.arange(len(p)) / FPS
        fine = np.arange(0, m.long, 1 / 120)
        hilt, end = (np.stack([np.interp(fine, t, (p.at('hand_r') + p.of('hand_r') @ e)[:, k]) for k in range(3)], 1) for e in ends)
        gone = np.interp(fine, t, -p.gone[:, 1])
        a, z = m.hits[0][:2]
        text = []
        for side in (-40, 0, 40):
            way = np.array((np.sin(np.radians(side)), -np.cos(np.radians(side)), 0.))
            game, seen, early, late = 0, 0, 0., 0.
            for far in range(int(WIDE + FOE), 330, 4):
                goes = np.minimum(gone, max(far - FOE - WIDE, 0)) if side == 0 else gone          # one body stops the other
                at = np.outer(goes, (0., -1., 0.))
                e = end + at
                fast = np.linalg.norm(np.gradient(e, axis=0), axis=1) * 120
                foe = way * far
                near = apart(hilt + at, e, foe + (0, 0, WIDE), foe + (0, 0, 2 * TALL - WIDE))
                count = (fine >= a) & (fine <= z)
                if (near[count] < sum(GAME)).any():
                    game = far
                touch = (near < BODY + STEEL) & (fast > FAST)
                if touch.any():
                    seen = far
                    early = max(early, (touch & (fine < a)).sum() / 120)
                    late = max(late, (touch & (fine > z)).sum() / 120)
            text.append('%+3d: %3d / %3d, early %.2f, late %.2f' % (side, game, seen, early, late))
        print('%-8s counts %.2f-%.2f, goes %3.0f | %s' % (name, a, z, gone.max(), ' | '.join(text)), flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
