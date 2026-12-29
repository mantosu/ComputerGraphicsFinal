"""The whole Ancestor Spirit with coat and antlers in a few poses, next to the outline of the original. Needs no Unreal.

python -E -P stag_shape.py [bald]    draws Saved/Stag/shape.png and prints how wide it is; bald: without the coat, faster
Uses the weights stag_rig.py kept the last time, so a new shape can be judged in half a minute.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stag_antlers as sa  # noqa: E402
import stag_hair as sh  # noqa: E402
import stag_look as sl  # noqa: E402
import stag_rig as r  # noqa: E402

# How wide the original is from the front at shares of the height of its hump (Saved/Stag/ref_body.png, right half)
ORIGINAL = {.90: .33, .80: .54, .70: .50, .60: .46, .50: .50, .40: .47}
LEGS = {.28: .096, .22: .084, .15: .069}  # how thick its forelegs are there, the mean of both; from Saved/Stag/ref_antlers_a.png
POSES = (('LowBreathe', 0), ('Walk', 8), ('Lift', 58), ('Lift', 110))


def many(p, t, n, seed=3):
    u = np.random.default_rng(seed).dirichlet((1, 1, 1), (len(t), n))
    face = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    return np.einsum('tkj,tjc->tkc', u, p[t]).reshape(-1, 3), np.repeat(r.unit(face), n, 0)


def main():
    bald = 'bald' in sys.argv
    src = r.Source()
    pos, tri, uv = r.thin()
    kept = os.path.join(sl.OUT, 'weights.npz')
    if os.path.exists(kept):
        top, share = (np.load(kept)[k] for k in ('top', 'share'))
    else:
        top, share, _ = r.weights(src, pos, tri, sl.normals(pos, tri))
        np.savez(kept, top=top, share=share)
    pos, tri, uv, top, share = sh.bare(pos, tri, uv, top, share)
    horns = sa.grow(pos, top, share, r.AT['Head'])
    coat = None if bald else sh.grow(pos, tri, sl.normals(pos, tri), top, share, r.AT)
    rows = [[], [], []]
    for clip, f in POSES:
        t, p = r.motion(src, clip)
        body = r.posed(pos, top, share, t[f], p[f])
        horn = r.posed(horns[0], horns[6], horns[7], t[f], p[f])
        pts, nrm = [body, horn], [sl.normals(body, tri), sl.normals(horn, horns[1])]
        paint = [np.full((len(body), 3), (95., 100, 105)), 90 + 130 * horns[4][:, :1] * np.ones(3)]
        if coat:
            hair, facing = many(r.posed(coat[0], coat[3], coat[4], t[f], p[f]), coat[1], 2)
            facing = facing * np.sign((facing @ (.3, -.6, .7)))[:, None]
            pts.append(hair)
            nrm.append(facing)
            paint.append(np.full((len(hair), 3), (135., 126, 102)))
        for what, q in (('nose', body[(share * (top == r.AT['Head'])).sum(1) > .9]), ('antlers', horn[horns[6][:, 0] == r.AT['Head']])):  # to aim lenses at
            print('%s %d: %s  left %.0f to %.0f, front %.0f to %.0f, up %.0f to %.0f' % (clip, f, what, q[:, 0].min(), q[:, 0].max(), -q[:, 1].max(), -q[:, 1].min(), q[:, 2].min(), q[:, 2].max()))
        a, b, c = np.concatenate(pts), np.concatenate(nrm), np.concatenate(paint)
        for row, (right, box) in zip(rows, (((1, 0, 0), (-95, -6, 95, 250)), ((.62, .785, 0), (-125, -6, 105, 250)), ((0, 1, 0), (-150, -6, 110, 250)))):
            row.append(sl.picture(a, b, right, (0, 0, 1), box, 2.4, color=c, spread=2))
        if clip == 'LowBreathe':
            flesh = np.concatenate([pts[0]] + pts[2:])
            near = np.abs(flesh[:, 0]) < 14
            high = np.percentile(flesh[near & (flesh[:, 1] > -60) & (flesh[:, 1] < 10), 2], 99.8)
            root = p[f][r.AT['Head']] + t[f][r.AT['Head']] @ (np.array((0, -61, sa.TOP)) - r.REST[r.AT['Head']])
            print('hump %.0f cm, antlers up to %.0f and %.0f wide, they leave the skull at %.2f of the hump (original .66)' % (high, horn[:, 2].max(), np.ptp(horn[:, 0]), root[2] / high))
            for k, want in ORIGINAL.items():
                x = flesh[np.abs(flesh[:, 2] - k * high) < 1.5, 0]
                print('  at %.2f of it: %.2f wide (original %.2f)' % (k, (np.percentile(x, 99.7) - np.percentile(x, .3)) / high, want))
            for k, want in LEGS.items():
                leg = body[(np.abs(body[:, 2] - k * high) < 1.2) & (body[:, 1] < 0) & (body[:, 0] > 0), 0]
                print('  forelegs at %.2f: %.3f thick (original %.3f), outer sides %.2f apart (original .34)' % (k, np.ptp(leg) / high, want, 2 * leg.max() / high))
    pics = [sl.side_by_side(row) for row in rows]
    wide = max(q.shape[1] for q in pics)
    sl.save(os.path.join(sl.OUT, 'shape.png'), np.vstack([np.pad(q, ((0, 6), (0, wide - q.shape[1]), (0, 0))) for q in pics]))


if __name__ == '__main__':
    main()
