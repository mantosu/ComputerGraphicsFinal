"""Does a foot that carries weight stay where it was put, and does its leg still reach it?  Run with Unreal's Python: python step_check.py

For every leg: how far the foot wanders on the water between two steps, how far apart shin and foot get, and how fast the knee ever moves (cm on the stage).
"""
import math

import aldreth_cue as cue
import twin_rig as tr
import views

CM = views.TALL * 100.
bones = tr.idle()
frames = range(int((cue.HIT + 2.5) * cue.FPS), int((cue.start('Last') + 6) * cue.FPS))
now = [(f, tr.pose(bones, f)) for f in frames]
for leg, (hip, knee, hold, _) in (('arm', tr.FRONT), ('leg', tr.HIND)):
    for end in ('.L', '.R'):
        name = leg + end
        feet, gaps, knees = [], [], []
        for f, res in now:
            rest = {b: tr.breathing(bones[b][1], f / cue.FPS) for b in (knee + end, hold + end)}
            foot = tr.then(tr.footing(bones, hip + end, f), (tr.ONE, rest[hold + end][1]))[1]
            held = tr.then(tr.undo(rest[knee + end]), (tr.ONE, rest[hold + end][1]))[1]  # the foot as the shin knows it
            shin = tr.then(res[knee + end], (tr.ONE, held))[1]
            feet.append(foot)
            gaps.append(math.dist(foot, shin) * CM)
            knees.append(res[knee + end][1])
        moves = [(a, b) for n, a, b, _ in cue.STRIDES if n == hip + end]
        still, slip = [], 0.
        for (f, _), p in zip(now, feet):
            t = f / float(cue.FPS)
            if any(a - .02 < t < b + .02 for a, b in moves):
                still = []
                continue
            still.append(p)
            slip = max(slip, math.dist(p, still[0]) * CM)
        speed = max(math.dist(a, b) for a, b in zip(knees, knees[1:])) * CM * cue.FPS / 100.
        worst = max(range(len(gaps)), key=gaps.__getitem__)
        print('%-6s %d steps   wanders %.1f cm while it stands   shin and foot apart by up to %.1f cm (at %.1f s)   knee at most %.1f m/s' % (name, len(moves), slip, gaps[worst], now[worst][0] / float(cue.FPS), speed))
