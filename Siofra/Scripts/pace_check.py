"""How the lens and the heads move, in numbers: finds moves that stop dead, start from nothing, or run at one even pace. Plain numpy, seconds.

    python pace_check.py          a line for every shot, a line for every rest of a head
Speeds of the lens are degrees per second (turning) and percent of the distance to what it looks at per second (travelling).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aldreth_cue as cue  # noqa: E402
import views  # noqa: E402

FPS = cue.FPS


def lens(i):
    first, last = cue.SHOTS[i][1], cue.shot_end(i)
    times = np.arange(int(first * FPS), int(last * FPS)) / FPS
    rows = [views.view(i, t) for t in times]
    eye, turn = np.array([r[0] for r in rows]), np.radians(np.array([r[1] for r in rows]))
    ahead = np.stack([np.cos(turn[:, 1]) * np.cos(turn[:, 2]), np.cos(turn[:, 1]) * np.sin(turn[:, 2]), np.sin(turn[:, 1])], 1)
    go = np.linalg.norm(np.diff(eye, axis=0), axis=1) * FPS
    swing = np.degrees(np.arccos(np.clip((ahead[1:] * ahead[:-1]).sum(1), -1, 1))) * FPS
    return go, swing


def shots():
    print('%-8s %5s   %-26s   %-24s' % ('shot', 's', 'travel m/s: in, most, out', 'turn deg/s: in, most, out'))
    for i, (name, first) in enumerate(cue.SHOTS):
        go, swing = lens(i)
        n = max(2, int(.25 * FPS))
        print('%-8s %5.1f   %7.2f %7.2f %7.2f      %6.2f %6.2f %6.2f' % (name, cue.shot_end(i) - first, go[:n].mean() / 100, go.max() / 100, go[-n:].mean() / 100, swing[:n].mean(), swing.max(), swing[-n:].mean()))


def heads():
    rate = 10.  # views.spot()
    for w in 'AB':
        p = np.array([views.stage(q) for q in views.points()['spots']['skull' + w]])
        v = np.linalg.norm(np.gradient(p, 1 / rate, axis=0), axis=1) / 100
        t = np.arange(len(v)) / rate
        rest = v < .6
        runs, k = [], 0
        while k < len(v):
            if rest[k]:
                j = k
                while j < len(v) and rest[j]:
                    j += 1
                if (j - k) / rate > 1.:
                    runs.append('%.0f-%.0f' % (t[k], t[min(j, len(t) - 1)]))
                k = j
            k += 1
        print('head %s: fastest %.1f m/s at %.1f s; all but still (under .6 m/s) at %s' % (w, v.max(), t[v.argmax()], ', '.join(runs)))


if __name__ == '__main__':
    shots()
    heads()
