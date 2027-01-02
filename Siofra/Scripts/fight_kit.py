"""What fighter_rig.py and foe_rig.py share: gaits out of the engine's clips, a cloth that is thrown about, pictures, and the numbers of all moves for the C++ side.

python -E -X utf8 fight_kit.py     writes Source/Siofra/SiofraMoves.inl from what the two have left in Saved/Visitor/moves_*.json
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import fight_moves as fm  # noqa: E402
import stag_look as sl  # noqa: E402
import visitor_rig as vr  # noqa: E402

FPS, step, unit = br.FPS, br.step, br.unit
OUT, HOME = vr.OUT, vr.HOME
ARMS = tuple(n + s for s in ('_l', '_r') for n in ('clavicle', 'upperarm', 'lowerarm', 'hand'))
BONES = vr.BODY + ARMS


# ---------------------------------------------------------------- gaits
def cycle(body, name):
    """One stride of a clip that repeats, left foot and right foot, from where the left one lands: (pose whose last frame is its first, cm it covers, seconds).
    The engine's clips hold two or three strides. All gaits must have the same number of them, or they cannot be mixed, and a step would not be heard every time: SiofraBodyAnim.cpp
    counts two to a round."""
    c = body.clips[name]
    p, n = c.place, len(c)
    gap, a, m = min((np.linalg.norm(p[k + m] - p[k], axis=-1).mean(), k, m) for m in range(14, min(28, n)) for k in range(n - m))
    turn, place = c.turn[a:a + m + 1].copy(), c.place[a:a + m + 1].copy()
    u = np.linspace(0, 1, m + 1)
    place -= u[:, None, None] * (place[-1] - place[0])
    w = step(.6, 1., u)
    turn = br.mix(turn, np.repeat(turn[:1], m + 1, 0), np.repeat(w[:, None], turn.shape[1], 1))
    way = float(np.linalg.norm(c.gone[a + m] - c.gone[a]))
    z = place[:-1, body.i['foot_l'], 2]
    k = z.argmax()
    for _ in range(m):
        if z[k % m] < z.min() + .2 * (z.max() - z.min()):
            break
        k += 1
    order = (np.arange(m + 1) + k) % m
    print('%-9s one round is %.0f cm in %.2f s, %.0f cm a second; its ends met within %.1f cm' % (name, way, m / FPS, way * FPS / m, gap))
    return br.Pose(body, turn[order], place[order], np.zeros((m + 1, 3))), way, m / FPS


def seat(body, turn, place):
    """A pose of all bones from one that has only those of visitor_rig.BODY."""
    n = len(turn)
    c = body.clips['Stand']
    p = br.Pose(body, np.repeat(c.turn[:1], n, 0), np.repeat(c.place[:1], n, 0), np.zeros((n, 3)))
    rest = body.rest_p
    k5, b5 = body.i['spine_05'], vr.BODY.index('spine_05')
    for m in body.bones:  # shoulders and arms go with the chest
        i = body.i[m]
        if m.startswith(('clavicle', 'upperarm', 'lowerarm', 'hand', 'neck')):
            p.turn[:, i] = turn[:, b5]
            p.place[:, i] = place[:, b5] + np.einsum('nij,j->ni', turn[:, b5], rest[i] - rest[k5])
    for j, m in enumerate(vr.BODY):
        p.turn[:, body.i[m]], p.place[:, body.i[m]] = turn[:, j], place[:, j]
    return p


def raw(body, name, t=None):
    """A clip as it was recorded, and the weapons in its hands."""
    p = body.clips[name].seconds(np.arange(len(body.clips[name])) / FPS if t is None else t)
    held = {}
    for s in 'lr':
        axes = body.hands[s]
        d0, e0 = held_axes(axes)
        hand = p.of('hand_' + s)
        held[s] = p.at('hand_' + s) + hand @ body.grip[s], hand @ d0, hand @ e0
    return p, held


def held_axes(axes):
    """Where a weapon in the fist points and where its edge looks, from the hand's own axes. As in fist() of fight_moves.py."""
    a, s = axes[:, 0], axes[:, 1]
    return np.cos(fm.WRIST) * s + np.sin(fm.WRIST) * a, -np.sin(fm.WRIST) * s + np.cos(fm.WRIST) * a


# ---------------------------------------------------------------- the cloak
OPEN = (14, 15, 0, 1)     # between these columns of points and the next there is no cloth: it is open in front


def drape(body, p, turned=None, tight=None, sub=10):
    """Where the points of the cloak are (n, points, 3), beside the figure. p: a pose; its first frame should be held or be long enough before what is looked at.
    turned: (n, 3, 3) how the whole figure is rolled over; tight: (n,) how much the cloth is wrapped round it."""
    n = len(p)
    rest5 = body.rest_p[body.i['spine_05']]
    t5, p5 = p.of('spine_05'), p.at('spine_05')
    ahead = t5 @ np.array((0., -1., 0.)) if turned is None else np.einsum('nji,nj->ni', turned, t5 @ np.array((0., -1., 0.)))
    yaw = np.unwrap(np.arctan2(ahead[:, 0], -ahead[:, 1]))
    whole = br.spin((0, 0, 1.), yaw)
    if turned is not None:
        whole = turned @ whole
    tight = np.zeros(n) if tight is None else tight
    net = vr.NET - rest5
    hang = np.einsum('fij,aj->fai', t5, net[0]) + p5[:, None]
    shape = np.einsum('fij,kaj->fkai', whole, net) + p5[:, None, None]
    shape += (hang - shape[:, 0])[:, None]
    long = np.linalg.norm(np.diff(vr.NET, axis=0), axis=2)
    across = np.linalg.norm(vr.NET - np.roll(vr.NET, -1, 1), axis=2)
    pace = np.gradient(p.gone, axis=0) * FPS
    rush = np.clip(np.gradient(pace, axis=0) * FPS, -2600, 2600)
    rods = [(p.at('thigh_' + s), p.at('calf_' + s), 12.) for s in 'lr'] + [(p.at('calf_' + s), p.at('foot_' + s), 9.5) for s in 'lr'] + [(p.at('pelvis'), p5, 16.5)]
    x = shape[0].copy()
    old, dt, out = x.copy(), 1. / FPS / sub, []
    for f in range(n):
        g = min(f + 1, n - 1)
        for k in range(sub):
            u = k / sub
            v = (x - old) / dt
            sag = hang[f] * (1 - u) + hang[g] * u
            force = np.zeros_like(x)
            force[..., 2] = -981
            force += 11. * (-.10 * pace[f] - v) - .6 * rush[f]
            force += (60. + 700. * tight[f]) * (shape[f] * (1 - u) + shape[g] * u - x)
            v = v * np.minimum(1, max(420., .8 * np.linalg.norm(pace[f])) / np.maximum(np.linalg.norm(v, axis=2), 1e-6))[..., None]
            old, x = x, x + (v + force * dt) * dt
            x[0] = sag
            ends = [(a[f] * (1 - u) + a[g] * u, b[f] * (1 - u) + b[g] * u, wide) for a, b, wide in rods]
            for _ in range(2):
                d = np.roll(x, -1, 1) - x
                size = np.linalg.norm(d, axis=2)
                want = np.clip(size, .6 * across, 1.03 * across)
                fix = .5 * d * (1 - want / np.maximum(size, 1e-6))[..., None]
                fix[0] = 0
                fix[:, OPEN] = 0
                x = x + fix - np.roll(fix, 1, 1)
                for m in range(1, len(vr.ROWS)):
                    d = x[m] - x[m - 1]
                    x[m] = x[m - 1] + d * (long[m - 1] / np.maximum(np.linalg.norm(d, axis=1), 1e-6))[:, None]
                for a, b, wide in ends:
                    w = np.clip((x[1:] - a) @ (b - a) / max((b - a) @ (b - a), 1e-6), 0, 1)
                    q = x[1:] - a - w[..., None] * (b - a)
                    far = np.linalg.norm(q, axis=2)
                    x[1:] += q * (np.maximum(wide - far, 0) / np.maximum(far, 1e-6))[..., None]
                x[1:, :, 2] = np.maximum(x[1:, :, 2], 2.5)
        out.append(x[1:] - (hang[f] - shape[0, 0]))
    out = np.array(out)
    out = sum(w * out[np.clip(np.arange(n) + k, 0, n - 1)] for k, w in zip(range(-2, 3), (.11, .22, .34, .22, .11)))
    out = out + (hang - shape[0, 0])[:, None]
    out[..., 2] = np.maximum(out[..., 2], 2.)
    return out.reshape(n, -1, 3)


def before(p, frames=45):
    """The same with its first frame held for so long before it."""
    k = np.concatenate([np.zeros(frames, int), np.arange(len(p))])
    return br.Pose(p.body, p.turn[k], p.place[k], p.gone[k])


def joined(a, b):
    """b after a; both go on their way."""
    return br.Pose(a.body, np.concatenate([a.turn, b.turn]), np.concatenate([a.place, b.place]), np.concatenate([a.gone, b.gone + a.gone[-1]]))


# ---------------------------------------------------------------- pictures
def seen(parts, joints, rest, turn, place, right, box=(-120, -6, 120, 215), size=1.6, paints=None, up=(0, 0, 1)):
    pts, nrm, paint = [], [], []
    for n, (name, p, tri, _, w) in enumerate(parts):
        q = np.zeros_like(p)
        for i in range(len(joints)):
            near = w[:, i] > 0
            if near.any():
                q[near] += w[near, i:i + 1] * ((p[near] - rest[i]) @ turn[i].T + place[i])
        q /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        pts.append(q)
        nrm.append(sl.normals(q, tri))
        paint.append(np.full((len(q), 3), (paints or {}).get(name, (150., 155, 170))))
    return sl.picture(np.vstack(pts), np.vstack(nrm), right, up, box, size, color=np.vstack(paint), spread=2)


def sheet(parts, joints, rest, clip, name, count=10, **more):
    turn, place = clip
    rows = [sl.side_by_side([seen(parts, joints, rest, turn[f], place[f], right, **more) for f in np.linspace(0, len(turn) - 1, count).round().astype(int)]) for right in ((0, -1, 0), (1, 0, 0))]
    wide = max(k.shape[1] for k in rows)
    sl.save(os.path.join(OUT, name + '.png'), np.vstack([np.pad(k, ((0, 6), (0, wide - k.shape[1]), (0, 0))) for k in rows]))


# ---------------------------------------------------------------- numbers for the game
def note(rig, moves, gaits):
    """moves: {name: (Move, way (n,))}; gaits: {name: (pace, round)}"""
    d = dict(rig=rig, gaits={n: [round(float(v), 2) for v in g] for n, g in gaits.items()}, moves={
        n: dict(long=m.long, chain=m.chain, free=m.free, turn=m.turn, safe=list(m.safe), hold=m.hold, stays=not m.ends, hits=[list(h) for h in m.hits], way=np.round(way, 1).tolist() if np.abs(way).max() > .5 else []) for n, (m, way) in moves.items()})
    with open(os.path.join(OUT, 'moves_%s.json' % rig), 'w') as f:
        json.dump(d, f)
    tell()


def tell():
    lines = ['// Written by Scripts/fight_kit.py; do not change it by hand.', '// What the game has to know of every clip in which somebody does something. Times in seconds; Way: cm gone ahead, 30 numbers a second.',
             '// What the names mean stands in SiofraBody.h.', '']
    rigs = []
    for path in sorted(glob.glob(os.path.join(OUT, 'moves_*.json'))):
        with open(path) as f:
            d = json.load(f)
        rig, rows = d['rig'], []
        for n, m in d['moves'].items():
            if m['way']:
                lines.append('constexpr float Way_%s_%s[] = {%s};' % (rig, n, ', '.join('%.1ff' % v for v in m['way'])))
            if m['hits']:
                lines.append('constexpr FSiofraHitTime Hits_%s_%s[] = {%s};' % (rig, n, ', '.join("{%.3ff, %.3ff, %.2ff, %.2ff, TEXT('%s')}" % tuple(h[:5]) for h in m['hits'])))
            way = ('Way_%s_%s, %d' % (rig, n, len(m['way']))) if m['way'] else 'nullptr, 0'
            hits = ('Hits_%s_%s, %d' % (rig, n, len(m['hits']))) if m['hits'] else 'nullptr, 0'
            rows.append('\t{TEXT("%s"), %.3ff, %.3ff, %.3ff, %.3ff, %.3ff, %.3ff, %.3ff, %s, %s, %s},' % (n, m['long'], m['chain'], m['free'], m['turn'], *m['safe'], m['hold'], 'true' if m['stays'] else 'false', way, hits))
        lines += ['constexpr FSiofraMoveTime Moves_%s[] = {' % rig] + rows + ['};']
        lines += ['constexpr FSiofraGaitTime Gaits_%s[] = {%s};' % (rig, ', '.join('{TEXT("%s"), %.1ff, %.1ff}' % (n, *g) for n, g in d['gaits'].items())), '']
        rigs.append(rig)
    lines += ['const FSiofraRigTime AllRigs[] = {%s};' % ', '.join('{TEXT("%s"), Moves_%s, Gaits_%s}' % (r, r, r) for r in rigs), '']
    with open(os.path.join(HERE, '..', 'Source', 'Siofra', 'SiofraMoves.inl'), 'w', newline='\r\n', encoding='utf-8') as f:
        f.write('\n'.join(lines))


if __name__ == '__main__':
    tell()
