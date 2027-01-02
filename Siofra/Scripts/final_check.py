"""Does the last blow go into somebody? Where the chest of every kind is while it kneels, and how far from it the visitor has to begin so that the blade passes through it.
The three numbers it prints behind `=>` go into Kneeling() of SiofraFoe.cpp: how far the visitor is from the chest when the clip begins; how far ahead of its feet and how far to its left the chest is.

python -E -P -X utf8 final_check.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body_rig as br  # noqa: E402
import fight_moves as fm  # noqa: E402
import foe_rig as fr  # noqa: E402

SIZE = dict(Twin=1.14, Bearer=1.72, Bare=1.72)   # as in Kinds() of SiofraFoe.cpp
MEETS = dict(Bearer='RiposteHigh', Bare='RiposteHigh', Crawl='RiposteLow')
LONG = 107.                                       # from the hand to the point


def main():
    body = br.Body()
    mover = fm.Mover(body, fm.READY, fm.VISITOR)
    blades = {}
    for name in ('Riposte', 'RiposteHigh', 'RiposteLow'):
        p, arms = mover.frames(name)
        blades[name] = arms['r'][0] + p.gone, arms['r'][1]
        for t in (.62, 1.1):
            a, d = (k[round(t * br.FPS)] for k in blades[name])
            print('%-12s %.2f s: hand %4.0f ahead %4.0f up %4.0f aside, point %4.0f ahead %4.0f up' % (name, t, -a[1], a[2], a[0], -(a + LONG * d)[1], (a + LONG * d)[2]))
    for name in fr.KINDS:
        k = fr.Kind(name, body)
        size = SIZE.get(name, 1.)
        poses = k.poses(['Broken', 'Pierced'])
        first = poses['Broken'][0].at('spine_05')[round((.8 if k.beast else 1.25) * br.FPS)] * size
        c = (first + 4 * poses['Pierced'][0].at('spine_05')[round(.08 * br.FPS):round(.85 * br.FPS)].mean(0) * size) / 5  # it rears up as soon as it is struck
        which = MEETS.get(name, 'Riposte')
        a, d = (v[round(.66 * br.FPS)] for v in blades[which])
        s = np.clip((c[2] - a[2]) / d[2], 30, LONG - 22) if abs(d[2]) > .15 else 62.  # so far down the blade its chest is
        at = a + s * d
        print('%-7s => %s, %.0f, %.0f, %.0f   (chest %.0f up; %.0f cm of the blade in it and behind it, %.0f too high)' % (name, which, -at[1], -c[1], c[0], c[2], LONG - s, at[2] - c[2]))
        q = poses['Pierced'][0]
        for t in (0., .1, .38, .45, .8):                     # while the blade is in it
            e = q.at('spine_05')[round(t * br.FPS)] * size
            a, d = (v[round((.62 + t) * br.FPS)] for v in blades[which])
            m = np.array((-(e[0] - c[0]), at[1] + (c[1] - e[1]), e[2]))
            u = np.clip((m - a) @ d, 0, LONG)
            print('           %.2f s: blade passes %3.0f cm from it, %3.0f from the hand' % (t, np.linalg.norm(a + u * d - m), u))


def backs():
    """The visitor into the back of whoever stands: which clip, and the three numbers for Turned() of SiofraFoe.cpp. Then every kind into the visitor: how high it has to aim (KILLS in
    foe_rig.py), and how far apart the two middles are when its clip begins (Kills() of SiofraFoe.cpp)."""
    body = br.Body()
    mover = fm.Mover(body, fm.READY, fm.VISITOR)
    span = slice(round(.08 * br.FPS), round(.85 * br.FPS))
    blades = {}
    for name in ('Riposte', 'RiposteHigh', 'RiposteLow', 'RiposteBack'):
        p, arms = mover.frames(name)
        blades[name] = [k[round(.66 * br.FPS)] for k in (arms['r'][0] + p.gone, arms['r'][1])]
    chests = {n: mover.frames(n)[0].at('spine_05')[span].mean(0) for n in ('Pierced', 'Stabbed')}
    for name in fr.KINDS:
        k = fr.Kind(name, body)
        if k.beast:
            continue
        size = SIZE.get(name, 1.)
        c = k.poses(['Stabbed'])['Stabbed'][0].at('spine_05')[span].mean(0) * size
        best = None
        for which, (a, d) in blades.items():
            s = np.clip((c[2] - a[2]) / d[2], 30, LONG - 22) if abs(d[2]) > .15 else 62.
            at = a + s * d
            row = abs(at[2] - c[2]), which, -at[1], -c[1], c[0], at[2] - c[2]
            best = min(best, row) if best else row
        print('%-7s back => %s, %.0f, %.0f, %.0f   (chest %.0f up, the blade %.0f too high)' % (name, *best[1:5], c[2], best[5]))
        p = k.mover.frames('Idle', [0.])[0]
        _, ends = k.arms()
        i = body.i['hand_r']
        tip = float(np.linalg.norm(ends[1] - body.rest_p[i] - body.grip['r'])) * size
        for what, victim, sign in (('Execute', 'Pierced', 1), ('Backstab', 'Stabbed', -1)):
            chest = chests[victim]
            best = None
            for aim in np.arange(-1.8, 1.21, .1):
                k.mover.moves['_try'] = fr.warp(fm.thrust(aim), [(0, 0), (2.35, 2.35)], drop=() if name in ('Drag', 'Lamp') else ('grip', 'left'))
                q, arms = k.mover.frames('_try', [.64, .66, .68])
                a, d = (arms['r'][0][1] + q.gone[1]) * size, arms['r'][1][1]
                s = tip - 26.                             # so much of it comes out on the other side
                at = a + s * d
                row = abs(at[2] - chest[2]), aim, -at[1] - sign * chest[1], at[2] - chest[2], at[0]
                best = min(best, row) if best else row
            print('        %-8s aim %.1f, middles %.0f cm apart   (chest %.0f up, the point %.0f too high, %.0f aside; it reaches %.0f from the hand)' % (what, *best[1:3], chest[2], best[3], best[4], tip))


if __name__ == '__main__':
    backs() if sys.argv[1:] == ['backs'] else main()
