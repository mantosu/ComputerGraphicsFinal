"""Looks for twitches in Aldreth's motion: python motion_check.py [from second, to second]        (all of it takes two minutes)

For every joint of the body, and for both skulls, it compares each frame's change of speed with what is usual for that joint.
Lengths are printed in metres on the stage.
"""
import math
import multiprocessing
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import aldreth_cue as cue  # noqa: E402
import twin_mesh as tm  # noqa: E402
import twin_rig as rig  # noqa: E402
import views  # noqa: E402
import wing_mesh as wm  # noqa: E402

METRE = views.TALL
ARM = .5  # a point this far from the joint shows its turning as well


def kicks(path, ring):
    """Change of speed at every frame, m/s per frame."""
    n = len(path)
    res = []
    for f in range(n) if ring else range(1, n - 1):
        a, b, c = path[f - 1], path[f], path[(f + 1) % n]
        res.append((math.dist([a[i] + c[i] for i in range(3)], [2 * b[i] for i in range(3)]) * METRE * cue.FPS, f))
    return res


PLACES = 'skull A', 'skull B', 'stump', 'wrist L', 'tip L', 'tip R'
BONES = {}


def ready():
    BONES.update(rig.idle())


def places(f):
    """Where the PLACES are in one frame. No frame needs another one."""
    t, end = f / cue.FPS, rig.LINKS * 8 // 13  # the last joint that still carries skin of the third neck
    ride = rig.then(rig.stand(t), rig.chest(BONES, f))
    res = [rig.then(ride, rig.chain(which, rig.turns_at(which, t, ride))[link])[1] for which, link in (('A', -1), ('B', -1), ('C', end))]
    now = rig.wings_at(t, ride)
    res.append(rig.then(ride, now['f1a.L'])[1])
    return res + [rig.then(rig.then(ride, now['f2b.' + side]), (rig.ONE, (wm.FINGERS[1] / 2, 0., 0.)))[1] for side in 'LR']


def main(since=0., till=cue.END):
    first, last = max(0, int(float(since) * cue.FPS)), min(rig.FRAMES, int(float(till) * cue.FPS))
    bones = rig.idle()
    rows = []
    for name, (_, path) in bones.items():
        spot = [tuple(p[i] + tm.app(m, (ARM, 0., 0.))[i] for i in range(3)) for m, p in path]
        k = kicks(spot, True)
        usual = sorted(v for v, _ in k)[len(k) // 2]
        top = sorted(k, reverse=True)[:4]
        rows.append((top[0][0], name, usual, top, max(math.dist(a, b) for a in spot[::9] for b in spot[::9]) * METRE))
    print('idle round of %d frames: joint, reach of motion m, usual kick, worst kicks (frame of the round)' % rig.IDLE)
    for worst, name, usual, top, reach in sorted(rows, reverse=True)[:16]:
        print('%-11s %5.2f  %.3f  ' % (name, reach, usual) + '  '.join('%.3f@%d' % q for q in top))
    with multiprocessing.Pool(4, ready) as pool:  # half of the cores: the computer is needed for other things, too
        found = pool.map(places, range(first, last), 30)
    for name, path in zip(PLACES, zip(*found)):
        k = [(v, f + first) for v, f in kicks(path, False)]
        k = [q for q in k if not cue.HIT - .3 < q[1] / cue.FPS < cue.HIT + 1.2]  # that one is meant
        usual = sorted(v for v, _ in k)[len(k) // 2]
        fast = max((math.dist(a, b) * METRE * cue.FPS, f + first) for f, (a, b) in enumerate(zip(path, path[1:])))
        worst = sorted(k, reverse=True)[:8]
        print('%s: usual kick %.3f, fastest %.0f m/s at %.1fs, worst ' % (name, usual, fast[0], fast[1] / cue.FPS) + '  '.join('%.2f@%.2fs' % (v, f / cue.FPS) for v, f in worst))


if __name__ == '__main__':
    main(*sys.argv[1:])
