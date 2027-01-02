"""A body one can fight with, for fighter_rig.py and foe_rig.py: the bones of the engine's own figure and its clips (export_fighter.py), arms and legs that go where they are
told to, and the way from there to a file.

python -E -X utf8 body_rig.py look Attack1 Charged ...     draws clips into Saved/Visitor/body_<clip>.png: seen from the left side and from the front, a figure every few frames

Axes as in visitor_rig.py: cm, x to the figure's left, y to its back, z up. Every bone hangs on one root and is given by its turn away from rest and its place.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stag_antlers as sa  # noqa: E402
import stag_look as sl  # noqa: E402
import stag_rig as r  # noqa: E402

OUT = os.path.join(HERE, '..', 'Saved', 'Visitor')
FPS = 30
step, unit = sa.step, r.unit
LINKS = [('pelvis', 'spine_01'), ('spine_01', 'spine_02'), ('spine_02', 'spine_03'), ('spine_03', 'spine_04'), ('spine_04', 'spine_05'), ('spine_05', 'neck_01'), ('neck_01', 'neck_02'), ('neck_02', 'head')]
LINKS += [(a + s, b + s) for s in ('_l', '_r') for a, b in (('clavicle', 'upperarm'), ('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'), ('foot', 'ball'))]
LINKS += [('spine_05', 'clavicle_l'), ('spine_05', 'clavicle_r'), ('pelvis', 'thigh_l'), ('pelvis', 'thigh_r')]


def spin(axis, a):
    """Turns by a (radians, may be an array) round an axis."""
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    c = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    a = np.asarray(a, float)[..., None, None]
    return np.eye(3) + np.sin(a) * c + (1 - np.cos(a)) * c @ c


def mix(a, b, w):
    """Turns between a and b; w: 0 to 1."""
    w = np.asarray(w, float)
    u, _, v = np.linalg.svd(a * (1 - w[..., None, None]) + b * w[..., None, None])
    return u @ v


class Pose:
    """Frames of a figure: turn (n, bones, 3, 3) away from rest, place (n, bones, 3), and how far its root has gone (n, 3) since the first frame."""

    def __init__(self, body, turn, place, gone):
        self.body, self.turn, self.place, self.gone = body, turn.copy(), place.copy(), gone.copy()

    def __len__(self):
        return len(self.turn)

    def copy(self):
        return Pose(self.body, self.turn, self.place, self.gone)

    def at(self, name):
        return self.place[:, self.body.i[name]]

    def of(self, name):
        return self.turn[:, self.body.i[name]]

    def seconds(self, t):
        """The same at these seconds (30 frames a second before)."""
        k = np.clip(np.asarray(t, float) * FPS, 0, len(self) - 1)
        i = np.minimum(k.astype(int), max(len(self) - 2, 0))
        w = k - i
        j = np.minimum(i + 1, len(self) - 1)
        return Pose(self.body, mix(self.turn[i], self.turn[j], np.repeat(w[:, None], self.turn.shape[1], 1)), self.place[i] * (1 - w[:, None, None]) + self.place[j] * w[:, None, None],
                    self.gone[i] * (1 - w[:, None]) + self.gone[j] * w[:, None])

    def blend(self, other, w):
        """w: for every frame how much of the other."""
        w = np.broadcast_to(np.asarray(w, float), (len(self),))
        return Pose(self.body, mix(self.turn, other.turn, np.repeat(w[:, None], self.turn.shape[1], 1)), self.place * (1 - w[:, None, None]) + other.place * w[:, None, None],
                    self.gone * (1 - w[:, None]) + other.gone * w[:, None])

    # ------------------------------------------------------------ changing it
    def carry(self, first, turn, about, only=None):
        """Turns a bone and all that hangs from it by `turn` (n, 3, 3) about places (n, 3)."""
        for n in self.body.below[first]:
            if only and n not in only:
                continue
            i = self.body.i[n]
            self.place[:, i] = about + np.einsum('nij,nj->ni', turn, self.place[:, i] - about)
            self.turn[:, i] = turn @ self.turn[:, i]
        return self

    def move(self, names, by):
        for n in names:
            self.place[:, self.body.i[n]] += by
        return self

    def limb(self, side, kind, goal, knee, turn=None):
        """Puts a hand ('arm') or a foot ('leg') at goal (n, 3). knee: the direction (n, 3) or (3,) in which elbow or knee stand off. turn: of the hand or foot; without it, it keeps
        what it had against the forearm or shin."""
        a, b, c = (('upperarm', 'lowerarm', 'hand') if kind == 'arm' else ('thigh', 'calf', 'foot'))
        a, b, c = (self.body.i['%s_%s' % (n, side)] for n in (a, b, c))
        rest = self.body.rest_p
        upper, lower = np.linalg.norm(rest[b] - rest[a]), np.linalg.norm(rest[c] - rest[b])
        top = self.place[:, a]
        way = goal - top
        far = np.linalg.norm(way, axis=1, keepdims=True)
        way = way / np.maximum(far, 1e-6)
        far = np.clip(far, abs(upper - lower) + .5, .997 * (upper + lower))
        along = (upper ** 2 - lower ** 2 + far ** 2) / (2 * far)
        off = np.broadcast_to(np.asarray(knee, float), way.shape)
        off = off - (off * way).sum(1, keepdims=True) * way
        off = off / np.maximum(np.linalg.norm(off, axis=1, keepdims=True), 1e-6)
        mid = top + along * way + np.sqrt(np.maximum(upper ** 2 - along ** 2, 0)) * off
        end = top + far * way
        before = self.turn[:, b].copy()
        self.turn[:, a], self.turn[:, b] = self._bone(a, b, mid - top, off), self._bone(b, c, end - mid, off)
        self.turn[:, c] = turn if turn is not None else self.turn[:, b] @ before.transpose(0, 2, 1) @ self.turn[:, c]
        self.place[:, b], self.place[:, c] = mid, end
        if kind == 'leg':
            k = self.body.i['ball_' + side]
            self.turn[:, k] = self.turn[:, c]
            self.place[:, k] = end + self.turn[:, c] @ (rest[k] - rest[c])
        return self

    def _bone(self, a, b, to, off):
        """The turn that lays the bone a-b along `to`, with its own bend looking to `off`."""
        rest = self.body.rest_p
        d0 = unit(rest[b] - rest[a])
        o0 = self.body.bends[a]
        o0 = unit(o0 - o0 @ d0 * d0)
        base = np.stack([d0, o0, np.cross(d0, o0)], 1)
        d = to / np.maximum(np.linalg.norm(to, axis=1, keepdims=True), 1e-6)
        o = off - (off * d).sum(1, keepdims=True) * d
        o = o / np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-6)
        return np.stack([d, o, np.cross(d, o)], -1) @ base.T


class Body:
    def __init__(self):
        with open(os.path.join(OUT, 'fighter.json')) as f:
            d = json.load(f)
        self.bones = [n for n in d['bones'] if n != 'root']
        self.i = {n: k for k, n in enumerate(self.bones)}
        self.pos, self.tri = np.array(d['pos']) @ r.FLIP, np.array(d['tri'])[:, ::-1]
        self.names, self.pull = d['names'], d['pull']
        keep = [d['bones'].index(n) for n in self.bones]
        rest = np.array(d['rest'])
        rest_t = r.FLIP @ r.turns(rest[:, 3:]) @ r.FLIP
        self.rest_p = (rest[:, :3] @ r.FLIP)[keep]
        up = {b: a for a, b in LINKS}
        self.below = {n: [m for m in self.bones if m == n or self._hangs(m, n, up)] for n in self.bones}
        # Where elbows and knees point at rest
        self.bends = np.zeros((len(self.bones), 3))
        for s in 'lr':
            a, b, c = (self.rest_p[self.i['%s_%s' % (n, s)]] for n in ('upperarm', 'lowerarm', 'hand'))
            line = a + unit(c - a) * ((b - a) @ unit(c - a))
            e = unit(b - line) if np.linalg.norm(b - line) > .3 else np.array((0., 1., 0.))
            for n in ('upperarm', 'lowerarm'):
                self.bends[self.i['%s_%s' % (n, s)]] = e
            for n in ('thigh', 'calf'):
                self.bends[self.i['%s_%s' % (n, s)]] = (0., -1., 0.)
        self.arm = float(np.mean([sum(np.linalg.norm(self.rest_p[self.i['%s_%s' % (b, s)]] - self.rest_p[self.i['%s_%s' % (a, s)]]) for a, b in (('upperarm', 'lowerarm'), ('lowerarm', 'hand'))) for s in 'lr']))
        # The axes of each hand at rest, as columns: to the knuckles, to the thumb, out of the palm; and where a hilt lies in it, from the wrist
        self.hands, self.grip = {}, {}
        share = {}
        for k, row in enumerate(self.pull):
            for b, v in row:
                share.setdefault(self.names[b], np.zeros(len(self.pos)))[k] += v
        for s in 'lr':
            palm = sum(w for n, w in share.items() if n.endswith('_' + s) and (n.startswith('hand') or '_metacarpal_' in n))
            root = {}
            for f in ('index', 'middle', 'ring', 'pinky'):
                w = np.minimum(palm, share['%s_01_%s' % (f, s)])
                root[f] = (self.pos * w[:, None]).sum(0) / w.sum()
            wrist = self.rest_p[self.i['hand_' + s]]
            ahead = unit(np.mean(list(root.values()), axis=0) - wrist)
            side = root['index'] - root['pinky']
            side = unit(side - side @ ahead * ahead)
            out = np.cross(ahead, side)
            ends = np.mean([(self.pos * share['%s_03_%s' % (f, s)][:, None]).sum(0) / share['%s_03_%s' % (f, s)].sum() for f in root], axis=0)
            if (ends - np.mean(list(root.values()), axis=0)) @ out < 0:
                out = -out
            self.hands[s] = np.stack([ahead, side, out], 1)
            self.grip[s] = np.linalg.norm(np.mean(list(root.values()), axis=0) - wrist) * .86 * ahead + 2.6 * out
        self.clips = {}
        for name, c in d['clips'].items():
            f = np.array(c['frames'])
            place, turn = f[..., :3] @ r.FLIP, r.FLIP @ r.turns(f[..., 3:]) @ r.FLIP
            root = place[:, 0].copy()
            root[:, 2] = 0
            head = turn[:, 0] @ rest_t[0].T        # how the root has turned
            away = turn @ rest_t.transpose(0, 2, 1)
            place = place - root[:, None]
            place, away = np.einsum('nji,nbj->nbi', head, place), head.transpose(0, 2, 1)[:, None] @ away
            t = np.linspace(0, c['seconds'], len(f))
            p = Pose(self, away[:, keep], place[:, keep], root - root[0])
            n = round(c['seconds'] * FPS)
            k = np.linspace(0, len(f) - 1, n + 1)
            i = np.minimum(k.astype(int), len(f) - 2)
            w = k - i
            self.clips[name] = Pose(self, mix(p.turn[i], p.turn[i + 1], np.repeat(w[:, None], len(keep), 1)), p.place[i] * (1 - w[:, None, None]) + p.place[i + 1] * w[:, None, None],
                                    p.gone[i] * (1 - w[:, None]) + p.gone[i + 1] * w[:, None])
            del t

    @staticmethod
    def _hangs(m, n, up):
        while m in up:
            m = up[m]
            if m == n:
                return True
        return False

    def share(self):
        """(points, bones) weights of the engine's mesh over the bones used here; fingers belong to the hands, twists to their limbs."""
        w = np.zeros((len(self.pos), len(self.bones)))
        for k, row in enumerate(self.pull):
            for b, v in row:
                w[k, self.i[self.owner(self.names[b])]] += v
        return w / np.maximum(w.sum(1, keepdims=True), 1e-9)

    def owner(self, n):
        if n in self.i:
            return n
        s = n[-2:]
        for word, bone in (('upperarm', 'upperarm'), ('lowerarm', 'lowerarm'), ('thigh', 'thigh'), ('calf', 'calf'), ('ankle', 'foot'), ('wrist', 'hand')):
            if n.startswith(word):
                return bone + s
        if n.startswith(('thumb', 'index', 'middle', 'ring', 'pinky', 'hand')):
            return 'hand' + s
        return 'pelvis'


# ---------------------------------------------------------------- pictures
def drawn(body, pose, f, right, share, more=(), box=(-120, -6, 120, 215), size=1.25):
    """One frame along the horizon. more: extra lines as (points, colour)."""
    q = np.zeros_like(body.pos)
    for k in range(len(body.bones)):
        near = share[:, k] > 0
        q[near] += share[near, k:k + 1] * ((body.pos[near] - body.rest_p[k]) @ pose.turn[f, k].T + pose.place[f, k])
    paint = np.full((len(q), 3), (150., 155, 170))
    for word, c in (('_l', (120., 170, 230)), ('_r', (230., 150, 110))):
        k = [body.i[n] for n in body.bones if n.endswith(word)]
        w = share[:, k].sum(1, keepdims=True)
        paint = paint * (1 - w) + np.array(c) * w
    n = sl.normals(q, body.tri)
    for line, c in more:
        q, n, paint = np.vstack([q, line]), np.vstack([n, np.full((len(line), 3), .577)]), np.vstack([paint, np.tile(c, (len(line), 1))])
    return sl.picture(q, n, right, (0, 0, 1), box, size, color=paint, spread=2)


def sheet(body, pose, name, count=12, more=None, box=(-120, -6, 120, 215), size=1.25):
    share = body.share()
    rows = []
    for right in ((0, -1, 0), (-1, 0, 0)):
        rows.append(sl.side_by_side([drawn(body, pose, f, right, share, more(f) if more else (), box, size) for f in np.linspace(0, len(pose) - 1, count).round().astype(int)]))
    wide = max(k.shape[1] for k in rows)
    sl.save(os.path.join(OUT, 'body_%s.png' % name), np.vstack([np.pad(k, ((0, 6), (0, wide - k.shape[1]), (0, 0))) for k in rows]))


if __name__ == '__main__':
    me = Body()
    for one in sys.argv[2:] or me.clips:
        c = me.clips[one]
        print('%-14s %.2f s, goes %s cm' % (one, (len(c) - 1) / FPS, np.round(c.gone[-1]).tolist()))
        if sys.argv[1:2] == ['look']:
            sheet(me, c, one)
