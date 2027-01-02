"""Motions from mixamo.com (SourceAssets/Mixamo/*.fbx, without skin) as poses of body_rig.py.

python -E -X utf8 mixamo.py                        tells what lies there: seconds, how far it goes, how fast the right hand is and when
python -E -X utf8 mixamo.py "Sword And Shield Slash" ...     draws them into Saved/Visitor/body_mix_<name>.png, the sword of the visitor in the right hand

A binary FBX is a tree of named nodes; only the skeleton (Model), its curves (AnimationCurveNode, AnimationCurve) and what hangs on what (Connections) are read.
Their figure looks along +z, y up, its left is +x. Ours: x to its left, y to its back, z up.
"""
import glob
import os
import struct
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402

HOME = os.path.join(HERE, '..', 'SourceAssets', 'Mixamo')
SECOND = 46186158000          # how FBX counts time
FPS, unit = br.FPS, br.unit
TURN = np.array([[1., 0, 0], [0, 0, -1.], [0, 1., 0]])     # from their axes to ours

# Which of their bones moves which of ours. The spine has three parts there and five here
SAME = {'pelvis': 'Hips', 'spine_01': 'Spine', 'spine_02': 'Spine', 'spine_03': 'Spine1', 'spine_04': 'Spine2', 'spine_05': 'Spine2', 'neck_01': 'Neck', 'neck_02': 'Neck', 'head': 'Head'}
for _s, _side in (('_l', 'Left'), ('_r', 'Right')):
    SAME.update({'clavicle' + _s: _side + 'Shoulder', 'upperarm' + _s: _side + 'Arm', 'lowerarm' + _s: _side + 'ForeArm', 'hand' + _s: _side + 'Hand',
                 'thigh' + _s: _side + 'UpLeg', 'calf' + _s: _side + 'Leg', 'foot' + _s: _side + 'Foot', 'ball' + _s: _side + 'ToeBase'})
# The next joint along each of them, to see how differently the two figures stand at rest
NEXT = {'clavicle': ('upperarm', 'Arm'), 'upperarm': ('lowerarm', 'ForeArm'), 'lowerarm': ('hand', 'Hand'), 'thigh': ('calf', 'Leg'), 'calf': ('foot', 'Foot')}


# ---------------------------------------------------------------- the file
def tree(data):
    """[(name, properties, children)] of a binary FBX."""
    if not data.startswith(b'Kaydara FBX Binary'):
        raise ValueError('not a binary FBX')
    wide = struct.unpack_from('<I', data, 23)[0] >= 7500
    head, size = ('<QQQB', 25) if wide else ('<IIIB', 13)

    def prop(at):
        kind = chr(data[at])
        at += 1
        if kind in 'YCILFD':
            form = {'Y': '<h', 'C': '<?', 'I': '<i', 'L': '<q', 'F': '<f', 'D': '<d'}[kind]
            return struct.unpack_from(form, data, at)[0], at + struct.calcsize(form)
        if kind in 'SR':
            n = struct.unpack_from('<I', data, at)[0]
            return data[at + 4:at + 4 + n], at + 4 + n
        n, packed, long = struct.unpack_from('<III', data, at)
        raw = data[at + 12:at + 12 + (long if packed else n * {'f': 4, 'i': 4, 'd': 8, 'l': 8, 'b': 1}[kind])]
        raw_ = zlib.decompress(raw) if packed else raw
        return np.frombuffer(raw_, {'f': '<f4', 'i': '<i4', 'd': '<f8', 'l': '<i8', 'b': 'u1'}[kind], n), at + 12 + len(raw)

    def nodes(at, stop):
        res = []
        while at < stop - size:
            end, count, _, long = struct.unpack_from(head, data, at)
            if end == 0:
                break
            name = data[at + size:at + size + long].decode()
            k = at + size + long
            props = []
            for _ in range(count):
                v, k = prop(k)
                props.append(v)
            res.append((name, props, nodes(k, end) if k < end else []))
            at = end
        return res
    return nodes(27, len(data))


def euler(a):
    """Turns (n, 3, 3) from degrees about x, then y, then z."""
    a = np.radians(np.atleast_2d(a))
    return br.spin((0, 0, 1.), a[:, 2]) @ br.spin((0, 1., 0), a[:, 1]) @ br.spin((1., 0, 0), a[:, 0])


def child(node, name):
    return next((k for k in node[2] if k[0] == name), None)


class Clip:
    """One file: every joint's turn and place in the axes of body_rig.py, at rest (arms held out) and in every one of 30 frames a second."""

    def __init__(self, path):
        with open(path, 'rb') as f:
            top = {n[0]: n for n in tree(f.read())}
        bones, curves, waves = {}, {}, {}
        for kind, props, kids in top['Objects'][2]:
            me = (kind, props, kids)
            if kind == 'Model':
                d = {}
                for _, p, _ in (child(me, 'Properties70') or ('', [], []))[2]:
                    d[p[0].decode()] = p[4:]
                bones[props[0]] = props[1].split(b'\x00')[0].decode().split(':')[-1], d
            elif kind == 'AnimationCurveNode':
                waves[props[0]] = {p[0].decode(): p[4] for _, p, _ in (child(me, 'Properties70') or ('', [], []))[2] if len(p) > 4}
            elif kind == 'AnimationCurve':
                curves[props[0]] = child(me, 'KeyTime')[1][0] / SECOND, child(me, 'KeyValueFloat')[1][0].astype(float)
        up, on, of = {}, {}, {}
        for _, p, _ in top['Connections'][2]:
            what, a, b = p[0], p[1], p[2]
            if what == b'OO' and a in bones and b in bones:
                up[a] = b
            elif what == b'OP' and a in waves and b in bones:
                on[b, p[3].decode()] = a
            elif what == b'OP' and a in curves and b in waves:
                of[b, p[3].decode()] = a
        self.seconds = max((c[0][-1] for c in curves.values()), default=0.)
        n = round(self.seconds * FPS) + 1
        t = np.arange(n) / FPS

        def channel(bone, what):
            first = np.array([float(v) for v in bones[bone][1].get(what, (0., 0., 0.))[:3]])
            w = on.get((bone, what))
            if w is None:
                return np.repeat(first[None], n, 0)
            res = []
            for k, axis in enumerate(('d|X', 'd|Y', 'd|Z')):
                c = of.get((w, axis))
                res.append(np.full(n, float(waves[w].get(axis, first[k]))) if c is None else np.interp(t, curves[c][0], np.unwrap(curves[c][1], period=360.) if 'Rot' in what else curves[c][1]))
            return np.stack(res, 1)
        self.turn, self.place, self.rest_t, self.rest_p = {}, {}, {}, {}
        whole = {}

        def pose(b):
            if b in whole:
                return whole[b]
            d = bones[b][1]
            before = euler([float(v) for v in d.get('PreRotation', (0, 0, 0))[:3]])[0]
            own, off = channel(b, 'Lcl Rotation'), channel(b, 'Lcl Translation')
            still = np.array([float(v) for v in d.get('Lcl Translation', (0, 0, 0))[:3]])
            turn = before @ euler(own)
            if b in up:
                pt, pp, rt, rp = pose(up[b])
                res = pt @ turn, pp + np.einsum('nij,nj->ni', pt, off), rt @ before, rp + rt @ still
            else:
                res = turn, off, before, still
            whole[b] = res
            return res
        for b, (name, _) in bones.items():
            a, p, ra, rp = pose(b)
            self.turn[name], self.place[name] = TURN @ a, p @ TURN.T
            self.rest_t[name], self.rest_p[name] = TURN @ ra, rp @ TURN.T
        self.count = n

    def away(self, name):
        """How a joint is turned away from rest."""
        return self.turn[name] @ self.rest_t[name].T


def shortest(a, b):
    """The turn that lays the direction a on b the short way."""
    a, b = unit(a), unit(b)
    c, k = np.cross(a, b), a @ b
    s = np.linalg.norm(c)
    return np.eye(3) if s < 1e-6 else br.spin(c, np.arctan2(s, k))


def pose(body, clip):
    """A clip on our figure. Every bone gets the turn theirs has, over the difference between the two at rest; legs are set again so that the feet stand where theirs stand."""
    n = clip.count
    rest = body.rest_p
    p = br.Pose(body, np.repeat(np.eye(3)[None, None], n, 0).repeat(len(body.bones), 1), np.zeros((n, len(body.bones), 3)), np.zeros((n, 3)))
    big = (rest[body.i['thigh_l']][2] - rest[body.i['foot_l']][2]) / (clip.rest_p['LeftUpLeg'][2] - clip.rest_p['LeftFoot'][2])
    for name, theirs in SAME.items():
        fix = np.eye(3)
        for s, side in (('_l', 'Left'), ('_r', 'Right')):
            base = name[:-2]
            if name.endswith(s) and base in NEXT:
                ours, other = NEXT[base]
                fix = shortest(rest[body.i[ours + s]] - rest[body.i[name]], clip.rest_p[side + other] - clip.rest_p[theirs])
            elif name.endswith(s) and base == 'hand':
                knuckles = np.mean([clip.rest_p[side + 'Hand' + f + '1'] for f in ('Index', 'Middle', 'Ring', 'Pinky') if side + 'Hand' + f + '1' in clip.rest_p], axis=0)
                ahead = unit(knuckles - clip.rest_p[theirs])
                across = clip.rest_p[side + 'HandIndex1'] - clip.rest_p[side + 'HandPinky1'] if side + 'HandPinky1' in clip.rest_p else np.array((0., -1., 0.))
                across = unit(across - across @ ahead * ahead)
                axes = body.hands[s[1]]
                fix = np.stack([ahead, across, np.cross(ahead, across) * np.linalg.det(axes)], 1) @ axes.T
        p.turn[:, body.i[name]] = clip.away(theirs) @ fix
    mid = p.turn[:, body.i['spine_01']], p.turn[:, body.i['spine_03']], p.turn[:, body.i['spine_05']]
    p.turn[:, body.i['spine_01']] = br.mix(p.turn[:, body.i['pelvis']], mid[0], np.full(n, .6))
    p.turn[:, body.i['spine_02']] = br.mix(mid[0], mid[1], np.full(n, .4))
    p.turn[:, body.i['spine_04']] = br.mix(mid[1], mid[2], np.full(n, .5))
    hips = clip.place['Hips'] * big
    start = hips[0] * (1, 1, 0)
    p.gone = hips * (1, 1, 0) - start
    low = rest[body.i['foot_l']][2] - clip.rest_p['LeftFoot'][2] * big
    p.place[:, body.i['pelvis']] = np.stack([0 * hips[:, 0], 0 * hips[:, 0], hips[:, 2] + low], 1)
    up = {b: a for a, b in br.LINKS}
    done = {'pelvis'}
    while len(done) < len(body.bones):
        for m in body.bones:
            if m not in done and up.get(m) in done:
                a, b = body.i[up[m]], body.i[m]
                p.place[:, b] = p.place[:, a] + p.turn[:, a] @ (rest[b] - rest[a])
                done.add(m)
    return p


def load(body, name):
    return pose(body, Clip(os.path.join(HOME, name + '.fbx')))


def held(body, p):
    """The weapons in the hands, as raw() of fight_kit.py tells them."""
    import fight_kit as kit
    res = {}
    for s in 'lr':
        d0, e0 = kit.held_axes(body.hands[s])
        hand = p.of('hand_' + s)
        res[s] = p.at('hand_' + s) + hand @ body.grip[s], hand @ d0, hand @ e0
    return res


if __name__ == '__main__':
    import fight_moves as fm
    me = br.Body()
    if not sys.argv[1:]:
        for path in sorted(glob.glob(os.path.join(HOME, '*.fbx'))):
            c = Clip(path)
            q = pose(me, c)
            hand, d, _ = held(me, q)['r']
            tip = hand + 92 * d + q.gone
            v = np.linalg.norm(np.gradient(tip, axis=0), axis=1) * FPS
            print('%-34s %.2f s, goes %s cm, tip fastest %5.0f cm/s at %.2f s, feet %.1f cm at the lowest' % (os.path.basename(path)[:-4], c.seconds, q.gone[-1].round().tolist(), v.max(), v.argmax() / FPS, min(q.at('ball_l')[:, 2].min(), q.at('ball_r')[:, 2].min())))
    for one in sys.argv[1:]:
        q = load(me, one)
        weapons = held(me, q)
        br.sheet(me, q, 'mix_' + one.replace(' ', ''), 14, fm.with_blade(q, weapons))
