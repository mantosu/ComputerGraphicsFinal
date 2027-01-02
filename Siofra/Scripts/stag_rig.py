"""Puts the bones and the motion of the pack's stag (export_stag.py) into Shadow Stag (thin_stag.py).

python -E -P stag_rig.py look    draws the weights and a few poses to Saved/Stag/rig_*.png
python -E -P stag_rig.py write   writes SourceAssets/ShadowStag/rig/SK_AncestorStag.glb, with the coat of stag_hair.py and the antlers of stag_antlers.py
python -E -P stag_rig.py moves   writes only what it does in the fight to SourceAssets/ShadowStag/rig/SK_StagMoves.glb; with look: Saved/Stag/rig_moves.png too

Everything here is in cm with x to the animal's left, y to its tail, z up; 205 of these stand for the height of the model as it came (it was .98 high).
Each bone's own axes are those of the world while the animal rests, so a pose is one turn and one place per bone.
"""
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ancestor_cue as cue  # noqa: E402
import stag_look as sl  # noqa: E402

K = 2.05           # cm per cm of thin.bin: as high at the withers as the pack's stag, so its steps keep their length
FPS = 30
FLIP = np.diag([1., -1., 1.])  # Unreal's axes to ours
CLIPS = ('IdleBreathe', 'IdleLookAround', 'Walk', 'Walk_RM', 'WalkTurnL', 'WalkTurnR', 'Run', 'GoToRest', 'Rest', 'RestToGoBackUp', 'AntlersAttack',
         'AntlersComboAttack', 'GetHit')

# Where the joints lie in Shadow Stag, in the units of the model as it came. Read off views.png and the middle of each leg at every height.
SPOTS = {
    'Pelvis': (0, .235, .495), 'Spine': (0, .10, .49), 'Spine1': (0, -.045, .495), 'Neck': (0, -.165, .515), 'Neck1': (0, -.215, .585), 'Neck2': (0, -.250, .650),
    'Head': (-.002, -.280, .705), 'Tail': (0, .315, .505), 'Tail1': (0, .345, .490), 'Tail2': (0, .370, .465),
    'L-Clavicle': (.022, -.145, .535), 'L-UpperArm': (.058, -.205, .445), 'L-Forearm': (.061, -.138, .372), 'L-Hand': (.066, -.164, .215), 'L-Finger0': (.074, -.170, .068),
    'R-Clavicle': (-.022, -.135, .535), 'R-UpperArm': (-.058, -.195, .445), 'R-Forearm': (-.058, -.112, .372), 'R-Hand': (-.063, -.106, .215), 'R-Finger0': (-.070, -.105, .068),
    'L-Thigh': (.048, .245, .495), 'L-Calf': (.066, .190, .368), 'L-HorseLink': (.060, .344, .262), 'L-Foot': (.075, .352, .068),
    'R-Thigh': (-.048, .240, .495), 'R-Calf': (-.063, .185, .368), 'R-HorseLink': (-.056, .330, .258), 'R-Foot': (-.070, .299, .068),
}
UP = {'Pelvis': 'Root', 'Spine': 'Pelvis', 'Spine1': 'Spine', 'Neck': 'Spine1', 'Neck1': 'Neck', 'Neck2': 'Neck1', 'Head': 'Neck2', 'Tail': 'Pelvis', 'Tail1': 'Tail', 'Tail2': 'Tail1'}
for q in 'LR':
    UP.update({q + '-Clavicle': 'Spine1', q + '-UpperArm': q + '-Clavicle', q + '-Forearm': q + '-UpperArm', q + '-Hand': q + '-Forearm', q + '-Finger0': q + '-Hand',
               q + '-Thigh': 'Pelvis', q + '-Calf': q + '-Thigh', q + '-HorseLink': q + '-Calf', q + '-Foot': q + '-HorseLink'})
NAMES = list(SPOTS)
AT = {n: i for i, n in enumerate(NAMES)}
LEGS = [[s + n for n in chain] for s in ('L-', 'R-') for chain in (('UpperArm', 'Forearm', 'Hand', 'Finger0'), ('Thigh', 'Calf', 'HorseLink', 'Foot'))]
IN_LEG = {n for leg in LEGS for n in leg}
# Towards which joint a bone points; the last ones have a point of their own
NEXT = {n: next((k for k in NAMES if UP[k] == n and (k in IN_LEG or n not in IN_LEG) and 'Clavicle' not in k and k != 'Tail'), None) for n in NAMES}
NEXT.update({'Spine1': 'Neck', 'Pelvis': 'Spine'})
ENDS = {'Head': (-.022, -.405, .655), 'Tail2': (0, .405, .430), 'L-Finger0': (.075, -.215, .010), 'R-Finger0': (-.072, -.150, .010), 'L-Foot': (.079, .305, .010), 'R-Foot': (-.075, .250, .010)}
SOURCE_ENDS = {'Head': (0, -117, 126), 'Tail2': (0, 94, 95), 'Finger0': (14.4, -43, 0), 'Foot': (11.2, 53, 0)}


def sl_step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def stout(p):
    """From Shadow Stag's slim build to that of the Ancestor Spirit; skin and joints go through the same bending of space.

    Seen from the front in Saved/DeerRef/ref_l8odla_7Ej0.jpg it is half as wide as its hump is high, all the way from the shoulders to the fringe of the
    coat, and the hump comes to a point. The legs are long and slim: a tenth of that height thick under the coat, less further down. The hump towers over
    a head that hangs in front of it (see carry below). The head stays as it was, it carries the antlers. stag_shape.py measures all this.
    """
    p = np.asarray(p, float)
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    # Along the neck: 0 where it leaves the shoulders, 1 at the skull
    foot, head = (np.array(SPOTS[n][1:]) * 100 * K for n in ('Neck', 'Head'))
    way = (head - foot) / np.linalg.norm(head - foot)
    t = ((y - foot[0]) * way[0] + (z - foot[1]) * way[1]) / np.linalg.norm(head - foot)
    t = np.where(y < foot[0] + 25, t, 0)
    neck = sl_step(.10, .95, t)
    # Trunk and neck
    rear = sl_step(-8, 50, y)
    wide = 1 + (.30 - .10 * rear + .24 * sl_step(92, 72, z)) * (1 - .55 * neck)
    # The shoulder blades push the flanks out below the hump, not on its top
    blade = np.exp(-(np.minimum(y + 20, 0) / 34) ** 2 - (np.maximum(y + 20, 0) / 34) ** 2) * sl_step(66, 96, z) * (1 - .8 * sl_step(108, 121, z)) * (1 - sl_step(.15, .8, t))
    bx = x * wide + 13 * blade * np.tanh(x / 7)
    off = -(y - foot[0]) * way[1] + (z - foot[1]) * way[0]  # how far in front of (+) or behind the middle of the neck
    thick = .28 * sl_step(.0, .35, t) * (1 - sl_step(.62, 1.05, t)) * off
    front = -.08 * np.maximum(-22 - y, 0) * (1 - sl_step(.0, .4, t)) * sl_step(60, 85, z)
    by = y - thick * way[1] + front
    hump = np.exp(-(np.minimum(y + 16, 0) / 30) ** 2 - (np.maximum(y + 16, 0) / 52) ** 2) * sl_step(80, 122, z) * (1 - sl_step(.25, .75, t))
    hump = hump * (.50 + .54 * np.exp(-(x / 12.) ** 2))  # a ridge, not a table
    deep = np.exp(-((y + 24) / 34) ** 2) * sl_step(98, 72, z)  # the chest reaches down between the forelegs
    bz = z + thick * way[0] + 30 * hump + 2 * sl_step(20, 60, y) * sl_step(84, 110, z) - 2 * deep
    # Legs: thicker around their own middle, most where they leave the body
    lx, ly = np.zeros_like(x), np.zeros_like(y)
    for chain in LEGS:
        row = np.array([SPOTS[n] for n in chain] + [ENDS[chain[-1]]])[::-1] * 100 * K
        ax, ay = np.interp(z, row[:, 2], row[:, 0]), np.interp(z, row[:, 2], row[:, 1])
        fore = 'Finger0' in chain[-1]
        mine = ((x > 0) == (row[0, 0] > 0)) & ((y < 8) == fore)
        fat = np.interp(z, (0, 8, 20, 32, 42, 70), (1.35, 1.5, 2.35, 2.9, 1.95, 1.6) if fore else (1.35, 1.4, 1.85, 1.9, 1.5, 1.4))
        lx, ly = np.where(mine, (np.interp(z, (10, 46), (1.36, 1.60)) if fore else 1.38) * ax + fat * (x - ax), lx), np.where(mine, ay + (1 + .7 * (fat - 1)) * (y - ay), ly)
    up = sl_step(50, 76, z)
    return np.stack([lx + (bx - lx) * up, ly + (by - ly) * up, z + (bz - z) * up], -1)


REST = stout(np.array([SPOTS[n] for n in NAMES]) * 100 * K)
TIPS = {n: stout(np.array(v) * 100 * K) for n, v in ENDS.items()}


# ---------------------------------------------------------------- reading
def thin():
    with open(os.path.join(sl.OUT, 'thin.bin'), 'rb') as f:
        n, m = struct.unpack('<II', f.read(8))
        pos = np.fromfile(f, 'f4', n * 3).reshape(-1, 3) * K
        uv = np.fromfile(f, 'f4', m * 6).reshape(-1, 3, 2)
        tri = np.fromfile(f, 'u4', m * 3).reshape(-1, 3).astype('i8')
    return stout(pos), tri, uv


def turns(q):
    """Quaternions (x, y, z, w) to matrices."""
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    x, y, z, w = np.moveaxis(q, -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


class Source:
    def __init__(self):
        with open(os.path.join(sl.OUT, 'stag.json')) as f:
            d = json.load(f)
        with open(os.path.join(sl.OUT, 'clips.json')) as f:
            c = json.load(f)
        short = [b.replace('STAG_-', '') for b in c['bones']]
        self.row = [short.index(n) for n in NAMES]
        self.pos = np.array(d['pos']) @ FLIP
        self.tri = np.array(d['tri'])[:, ::-1]
        self.pull = np.zeros((len(self.pos), len(NAMES)))
        jaw = short.index('Ponytail1')  # the lower jaw: Shadow Stag's mouth is closed for good, so it goes with the head
        column = {short.index(n): i for n, i in AT.items()} | {jaw: AT['Head'], short.index('STAG_'): AT['Pelvis'], 0: AT['Pelvis']}
        for i, share in enumerate(d['pull']):
            for b, w in share:
                self.pull[i, column[b]] += w
        self.pull /= self.pull.sum(1, keepdims=True)
        self.turn, self.at = self.read(np.array([c['rest']]))
        self.turn, self.at = self.turn[0], self.at[0]
        self.clips = {n: self.read(np.array(c['clips'][n]['frames'])) for n in CLIPS}
        self.root = {n: np.array(c['clips'][n]['frames'])[:, 0, :3] @ FLIP for n in CLIPS}
        self.seconds = {n: c['clips'][n]['seconds'] for n in CLIPS}
        for n, (base, seconds, _) in MADE.items():  # the same breathing over and over
            f = np.arange(round(seconds * FPS) + 1) % (len(self.root[base]) - 1)
            self.clips[n], self.root[n], self.seconds[n] = tuple(v[f] for v in self.clips[base]), self.root[base][f], seconds
        hooves = [AT[leg[-1]] for leg in LEGS]
        for n, (row, seconds, _) in FIGHT.items():
            frames = []
            for base in row:
                turn, at = self.clips[base]
                # Every clip of the pack stands somewhere else: all of them begin where it breathes
                off = (self.clips['IdleBreathe'][1][0, hooves] - self.clips[row[0]][1][0, hooves]).mean(0) * (1, 1, 0)
                frames += [(turn[f], at[f] + off) for f in range(len(turn))]
            last, many = len(self.clips[row[-1]][0]), round(seconds * FPS) + 1
            while len(frames) < many:
                frames += frames[-last:]
            self.clips[n] = tuple(np.array(v) for v in zip(*frames[:many]))
            self.root[n], self.seconds[n] = np.zeros((many, 3)), seconds

    def read(self, rows):
        rows = rows[:, self.row]
        return FLIP @ turns(rows[..., 3:7]) @ FLIP, rows[..., :3] @ FLIP

    def end(self, n):
        if NEXT[n]:
            return self.at[AT[NEXT[n]]]
        p = np.array(SOURCE_ENDS[n.split('-')[-1]], float)
        return p * ((-1, 1, 1) if n[0] == 'R' and '-' in n else (1, 1, 1))


def ends():
    return np.array([REST[AT[NEXT[n]]] if NEXT[n] else TIPS[n] for n in NAMES])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def bend(a, b):
    """The smallest turn that takes direction a to direction b (arrays of them)."""
    a, b = np.broadcast_arrays(unit(a), unit(b))
    v, c = np.cross(a, b), (a * b).sum(-1)[..., None, None]
    x, y, z = np.moveaxis(v, -1, 0)
    o = np.zeros_like(x)
    s = np.stack([np.stack([o, -z, y], -1), np.stack([z, o, -x], -1), np.stack([-y, x, o], -1)], -2)
    return np.eye(3) + s + s @ s / np.maximum(1 + c, 1e-6)


# ---------------------------------------------------------------- weights
def nearest(want, have, k):
    """Of each wanted row, the k closest rows of have, and the squared distances."""
    who, how = np.empty((len(want), k), 'i8'), np.empty((len(want), k), 'f4')
    want, have = want.astype('f4'), have.astype('f4')
    size = (have * have).sum(1)
    for i in range(0, len(want), 3000):
        w = want[i:i + 3000]
        d = (w * w).sum(1)[:, None] + size - 2 * w @ have.T
        p = np.argpartition(d, k, axis=1)[:, :k]
        who[i:i + 3000], how[i:i + 3000] = p, np.take_along_axis(d, p, 1)
    return who, np.maximum(how, 0)


def spread(tri, value, times, rate=.6, held=None):
    """Lets neighbours along the surface even out what they carry."""
    n = len(value)
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
    count = np.maximum(np.bincount(a, minlength=n), 1)[:, None]
    for _ in range(times):
        mean = np.stack([np.bincount(a, value[b, k], n) for k in range(value.shape[1])], 1) / count
        fresh = value + rate * (mean - value)
        value = fresh if held is None else np.where(held[:, None], value, fresh)
    return value


def fitted(src, pos, normal):
    """The source's skin, pulled over Shadow Stag: first bone by bone, then point by point."""
    far = ends()
    here = np.array([src.end(n) for n in NAMES])
    a, b = here - src.at, far - REST
    turn = bend(a, b)
    grow = np.linalg.norm(b, axis=1) / np.maximum(np.linalg.norm(a, axis=1), 1e-6)
    along = unit(a)
    skin = np.zeros_like(src.pos)
    for i in range(len(NAMES)):
        d = src.pos - src.at[i]
        d = d + np.outer(d @ along[i], along[i]) * (np.clip(grow[i], .5, 2) - 1)
        skin += src.pull[:, i:i + 1] * (d @ turn[i].T + REST[i])
    some = np.random.default_rng(1).choice(len(pos), 16000, replace=False)
    for step in range(12):
        n = sl.normals(skin, src.tri)
        who, _ = nearest(np.hstack([skin, n * 12]), np.hstack([pos[some], normal[some] * 12]), 6)
        go = pos[some][who].mean(1) - skin
        go *= np.minimum(1, 15 / np.maximum(np.linalg.norm(go, axis=1, keepdims=True), 1e-6))
        skin = skin + .6 * spread(src.tri, go, 12 - step)
    return skin


def weights(src, pos, tri, normal):
    skin = fitted(src, pos, normal)
    # Many points on the source's coarse triangles, so that every point of the fine skin finds a close one
    c = skin[src.tri]
    area = np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1)
    rng = np.random.default_rng(2)
    t = rng.choice(len(area), 26000, p=area / area.sum())
    u = rng.dirichlet((1, 1, 1), len(t))
    spots = np.einsum('ij,ijk->ik', u, c[t])
    share = np.einsum('ij,ijk->ik', u, src.pull[src.tri[t]])
    out = sl.normals(skin, src.tri)
    n = unit(np.einsum('ij,ijk->ik', u, out[src.tri[t]]))
    who, how = nearest(np.hstack([pos, normal * 5]), np.hstack([spots, n * 5]), 6)
    near = 1 / (how + 1)
    w = np.einsum('ij,ijk->ik', near / near.sum(1, keepdims=True), share[who])

    # What the fit cannot know: left is left below the belly, and all in front of the ears is one stiff skull with its antlers
    low = 1 - sl_step(66, 82, pos[:, 2])
    for side, sign in (('L-', 1), ('R-', -1)):
        wrong = (sign * pos[:, 0] < 0) * low
        for name in IN_LEG:
            if name.startswith(side):
                w[:, AT[name]] *= 1 - wrong
    axis = unit(TIPS['Head'] - REST[AT['Head']])
    skull = np.maximum(sl_step(2, 11, (pos - REST[AT['Head']]) @ axis), sl_step(149, 154, pos[:, 2]))
    skull *= sl_step(118, 128, pos[:, 2]) * sl_step(-36, -48, pos[:, 1])  # the hump is as high
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    w *= 1 - skull[:, None]
    w[:, AT['Head']] += skull
    w = spread(tri, w, 30, held=skull > .999)
    top = np.argsort(-w, axis=1)[:, :4]
    share = np.take_along_axis(w, top, 1)
    share[share < .01] = 0
    return top, share / share.sum(1, keepdims=True), skin


# ---------------------------------------------------------------- motion
def reach(points, goal):
    """Bends a chain (frames, joints, 3) so that its end meets the goal, changing as little as it can."""
    size = np.linalg.norm(np.diff(points, axis=1), axis=2)
    start, p = points[:, 0].copy(), points.copy()
    room = size.sum(1) * .999
    way = goal - start
    goal = start + way * np.minimum(1, room / np.linalg.norm(way, axis=1))[:, None]
    for _ in range(40):
        p[:, -1] = goal
        for i in range(p.shape[1] - 2, -1, -1):
            p[:, i] = p[:, i + 1] + unit(p[:, i] - p[:, i + 1]) * size[:, i:i + 1]
        p[:, 0] = start
        for i in range(1, p.shape[1]):
            p[:, i] = p[:, i - 1] + unit(p[:, i] - p[:, i - 1]) * size[:, i - 1:i]
    return p


NECK = ('Spine1', 'Neck', 'Neck1', 'Neck2', 'Head')
# How far each of them leans forward and down against the animal's own upright neck, in degrees, and how long the neck is stretched
WALKS, HANGS, CALLS = (3, 14, 24, 28, 9, 1.), (10, 58, 91, 101, 16, 1.25), (-9, -6, -4, -8, -84, 1.5)
SLOW = cue.RATE  # all clips are played this much slower
# How far from the middle the hooves come down, against the wide legs of the mesh at rest (fore, hind): under the body when it stands, and nearer still
# to one line when it walks. Without this the hind legs stand like the two sides of a tent
TRACK = ((.86, .64), (.68, .47))
# Clips made from others: name: (clip, seconds, ((second, how it carries its neck), ...))
MADE = {
    'LowBreathe': ('IdleBreathe', 8., ((0, HANGS),)),
    'Lift': ('IdleBreathe', 16 * SLOW, tuple((s * SLOW, how) for s, how in ((0, HANGS), (1.2, HANGS), (4.8, CALLS), (8.2, CALLS), (11.4, WALKS), (16, WALKS)))),
}
# What it does in the fight; these go into a file of their own (moves below), so that the animal of the film is left alone. (clips one after the other, the last one over and
# over; seconds; how it carries its neck). Fall: its knees give way, it lies, holds its head up once more and then lets it down on the water. On its side its antlers would be in the ground
UPRIGHT, SINKS, LIES = (0, 0, 0, 0, 0, 1.), (4, 34, 46, 50, -4, 1.05), (10, 84, 104, 108, -8, 1.35)
FIGHT = {
    'Flinch': (('GetHit',), 20 / FPS, ((0, WALKS),)),
    'Fall': (('GoToRest', 'Rest'), 3.6, ((0, WALKS), (.5, SINKS), (1.35, UPRIGHT), (1.75, UPRIGHT), (3.3, LIES))),
}
CARRY = {'Walk': WALKS, 'Walk_RM': WALKS, 'WalkTurnL': WALKS, 'WalkTurnR': WALKS, 'IdleBreathe': WALKS}


def carry(name, clock):
    """For every frame how far every bone of NECK leans, and the neck's length. The Ancestor Spirit walks with its head below the hump, no stag of flesh does."""
    made = MADE.get(name) or FIGHT.get(name)
    keys = made[2] if made else ((0, CARRY.get(name, (0,) * 5 + (1.,))),)
    at = np.array([k[0] for k in keys], float)
    want = np.array([k[1] for k in keys], float)
    res = np.empty((len(clock), 6))
    for j in range(6):  # the head follows the neck a little later
        c = clock - .16 * (j % 5)
        k = np.clip(np.searchsorted(at, c, 'right') - 1, 0, max(len(at) - 2, 0))
        n = np.minimum(k + 1, len(at) - 1)
        u = np.clip((c - at[k]) / np.maximum(at[n] - at[k], 1e-6), 0, 1)
        res[:, j] = want[k, j] + (want[n, j] - want[k, j]) * u ** 3 * (u * (6 * u - 15) + 10)
    return np.radians(res[:, :5]), res[:, 5:]


def motion(src, name):
    """(turn, place) of every bone in every frame."""
    turn, at = src.clips[name]
    lower, long = carry(name, np.linspace(0, src.seconds[name], len(turn)))
    calm_turn, calm_at = (v[0] for v in src.clips['IdleBreathe'])
    frames = len(turn)
    res_t, res_p = np.empty((frames, len(NAMES), 3, 3)), np.empty((frames, len(NAMES), 3))
    lean = bend(ends() - REST, np.array([src.end(n) for n in NAMES]) - src.at)  # from Shadow Stag's leg at rest to the source's
    for n in NAMES:  # parents come first
        i = AT[n]
        if n in IN_LEG:
            straight = np.eye(3) if n.endswith(('Finger0', 'Foot')) else lean[i]  # hooves lie flat in both
            res_t[:, i] = turn[:, i] @ src.turn[i].T @ straight
        else:  # its own posture stays, only the movement comes over
            res_t[:, i] = turn[:, i] @ calm_turn[i].T
        if n in NECK:
            c, s = np.cos(lower[:, NECK.index(n)]), np.sin(lower[:, NECK.index(n)])
            o, e = np.zeros_like(c), np.ones_like(c)
            res_t[:, i] = np.stack([np.stack([e, o, o], -1), np.stack([o, c, -s], -1), np.stack([o, s, c], -1)], -2) @ res_t[:, i]
        if n == 'Pelvis':
            res_p[:, i] = REST[i] + at[:, i] - calm_at[i]
        else:
            up = AT[UP[n]]
            res_p[:, i] = res_p[:, up] + np.einsum('fij,j->fi', res_t[:, up], REST[i] - REST[up]) * (long if n in NECK[2:] else 1.)
    for leg in LEGS:
        ids = [AT[n] for n in leg]
        both = [AT[leg[-1]], AT[('R' if leg[-1][0] == 'L' else 'L') + leg[-1][1:]]]
        # The upper arm is short here: with the forefeet as far back as the model came, both legs would lean backwards
        home = np.array([REST[ids[-1], 0], src.at[ids[-1], 1] if 'Finger0' in leg[-1] else REST[both, 1].mean(), REST[ids[-1], 2]])
        goal = home + at[:, ids[-1]] - src.at[ids[-1]]
        goal[:, 0] *= TRACK[name.startswith('Walk')]['Finger0' not in leg[-1]]
        old = res_p[:, ids]
        # Seen from the front a leg of the original is a straight post; the recorded stag stands knock-kneed
        post = old.copy()
        u = np.linalg.norm(np.diff(old, axis=1), axis=2).cumsum(1)
        u = np.hstack([np.zeros((frames, 1)), u / u[:, -1:]])
        post[..., 0] = old[:, :1, 0] + (goal[:, None, 0] - old[:, :1, 0]) * u ** .6
        new = reach(post, goal)
        for k, i in enumerate(ids):
            if k < len(ids) - 1:
                res_t[:, i] = bend(old[:, k + 1] - old[:, k], new[:, k + 1] - new[:, k]) @ res_t[:, i]
            res_p[:, i] = new[:, k]
    return res_t, res_p


def posed(pos, top, share, turn, place):
    """The skin in one frame."""
    res = np.zeros_like(pos)
    for k in range(4):
        i = top[:, k]
        res += share[:, k:k + 1] * (np.einsum('nij,nj->ni', turn[i], pos - REST[i]) + place[i])
    return res


# ---------------------------------------------------------------- pictures
COLORS = np.array([[230, 90, 90], [240, 170, 70], [220, 220, 90], [120, 210, 110], [80, 200, 200], [90, 140, 240], [170, 110, 240], [240, 120, 200], [160, 160, 160], [140, 100, 70]], float)


def look(pos, tri, top, share, src):
    n = sl.normals(pos, tri)
    paint = (COLORS[top % len(COLORS)] * share[..., None]).sum(1)
    box = (-100, -4, 100, 206)
    side, front = dict(sl.SIDE), dict(sl.FRONT)
    imgs = []
    for view, b in ((side, box), (front, (-55, -4, 55, 206))):
        img = sl.picture(pos, n, box=b, scale=4, color=paint, spread=2, **view)
        for p in np.vstack([REST, ends()]):
            u, v = int((p @ np.array(view['right']) - b[0]) * 4), int((b[3] - p @ np.array(view['up'])) * 4)
            img[max(0, v - 4):v + 4, max(0, u - 4):u + 4] = 255
        imgs.append(img)
    sl.save(os.path.join(sl.OUT, 'rig_weights.png'), sl.side_by_side(imgs))
    sheet(pos, tri, top, share, src, 'rig_poses.png', [('IdleBreathe', 0), ('Walk', 0), ('Walk', 8), ('Walk', 15), ('Walk', 22), ('GoToRest', 24), ('Rest', 10), ('AntlersAttack', 14)])


def sheet(pos, tri, top, share, src, name, poses):
    three = np.array([.55, .83, 0]), np.array([0, 0, 1.])
    rows, scale = [], 2.3
    for right, up in ((np.array([0, 1., 0]), three[1]), three):
        row = []
        for clip, f in poses:
            t, p = motion(src, clip)
            now = posed(pos, top, share, t[f], p[f])
            img = sl.picture(now, sl.normals(now, tri), right, up, (-125, -8, 100, 215), scale, spread=2)
            img[int(215 * scale)] = (70, 90, 120)
            row.append(img)
        rows.append(sl.side_by_side(row[:len(row) // 2]))
        rows.append(sl.side_by_side(row[len(row) // 2:]))
    sl.save(os.path.join(sl.OUT, name), np.vstack(rows))


def check(src):
    """How far hooves go under the ground or slide, in the clips that keep them on it."""
    for name in CLIPS:
        t, p = motion(src, name)
        for leg in LEGS:
            i = AT[leg[-1]]
            tip = p[:, i] + np.einsum('fij,j->fi', t[:, i], ends()[i] - REST[i])
            miss = np.linalg.norm(np.diff(p[:, i], axis=0), axis=1).max()
            print(f'{name:20s} {leg[-1]:10s} toe z {tip[:, 2].min():6.1f} .. {tip[:, 2].max():6.1f}   fastest {miss:5.1f} cm a frame')


# ---------------------------------------------------------------- the file
def quats(m):
    """Matrices to quaternions (x, y, z, w), each on the same side as the one before it."""
    m = m.reshape(-1, 3, 3)
    d = np.stack([m[:, 0, 0], m[:, 1, 1], m[:, 2, 2], m.trace(axis1=1, axis2=2)], 1)
    q = np.empty((len(m), 4))
    for n, c in enumerate(d.argmax(1)):
        r = m[n]
        if c == 3:
            v = [r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1], 1 + d[n, 3]]
        else:
            j, k = (c + 1) % 3, (c + 2) % 3
            v = [0.] * 4
            v[c], v[j], v[k], v[3] = 1 + r[c, c] - r[j, j] - r[k, k], r[j, c] + r[c, j], r[k, c] + r[c, k], r[k, j] - r[j, k]
        q[n] = v
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    for n in range(1, len(q)):
        if q[n] @ q[n - 1] < 0:
            q[n] = -q[n]
    return q


G = np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]])  # ours to glTF's: y up, the animal looks along +z


def write(path, pos, tri, uv, top, share, src, coat, horns, names=CLIPS + tuple(MADE)):
    """coat: what stag_hair.grow gave; horns: what stag_antlers.grow gave; names: which clips."""
    # One point per corner that differs in uv
    flat = uv.reshape(-1, 2)
    key = np.concatenate([tri.reshape(-1, 1).astype('f8'), np.round(flat, 6)], 1)
    _, first, index = np.unique(key, axis=0, return_index=True, return_inverse=True)
    owner = tri.reshape(-1)[first]
    normal = sl.normals(pos, tri)
    blob, views, acc = bytearray(), [], []

    def add(a, wide, target=None, **more):
        blob.extend(b'\0' * (-len(blob) % 4))
        kind = {'f4': 5126, 'u4': 5125, 'u2': 5123}[a.dtype.str[1:]]
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, **({'target': target} if target else {})))
        blob.extend(a.tobytes())
        acc.append(dict(bufferView=len(views) - 1, componentType=kind, count=a.size if wide == 'SCALAR' else len(a), type=wide, **more))
        return len(acc) - 1

    def part(material, pos, normal, index, uvs, top, share):
        p = (pos @ G.T / 100).astype('f4')
        uvs = list(uvs) + [np.zeros((len(pos), 2))] * (3 - len(uvs))  # every part of one mesh has as many
        return dict(material=material, indices=add(index.reshape(-1).astype('u4'), 'SCALAR', 34963), attributes=dict(
            POSITION=add(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), NORMAL=add((normal @ G.T).astype('f4'), 'VEC3', 34962),
            **{'TEXCOORD_%d' % k: add(u.astype('f4'), 'VEC2', 34962) for k, u in enumerate(uvs)},
            JOINTS_0=add(np.where(share > 0, top + 1, 0).astype('u2'), 'VEC4', 34962), WEIGHTS_0=add(share.astype('f4'), 'VEC4', 34962)))
    skin = part(0, pos[owner], normal[owner], index, [flat[first] * (1, -1) + (0, 1)], top[owner], share[owner])
    hp, ht, hu, hb, hw = coat
    hair = part(1, hp, sl.normals(hp, ht), ht, [hu], hb, hw)
    ap, at_, an, *au, ab, aw = horns
    antlers = part(2, ap, an, at_, au, ab, aw)
    rest = REST @ G.T / 100
    nodes = [dict(name='SK_AncestorStag', mesh=0, skin=0), dict(name='Root', children=[i + 2 for i, n in enumerate(NAMES) if UP[n] == 'Root'])]
    bind = [np.eye(4)]
    for i, n in enumerate(NAMES):
        kids = [k + 2 for k, m in enumerate(NAMES) if UP[m] == n]
        nodes.append(dict(name=n.replace('-', '_'), translation=(rest[i] - (rest[AT[UP[n]]] if UP[n] != 'Root' else 0)).tolist(), **({'children': kids} if kids else {})))
        m = np.eye(4)
        m[3, :3] = -rest[i]  # by columns
        bind.append(m)
    bones = dict(joints=list(range(1, len(NAMES) + 2)), skeleton=1, inverseBindMatrices=add(np.array(bind, 'f4').reshape(-1, 16), 'MAT4'))

    clips = []
    for name in names:
        t, at = motion(src, name)
        root = src.root[name] if name.endswith('_RM') else np.zeros((len(t), 3))
        clock = np.linspace(0, src.seconds[name], len(t)).astype('f4')
        clock = add(clock, 'SCALAR', min=[0.], max=[float(clock[-1])])
        samplers, channels = [], []

        def track(node, path, data, wide):
            samplers.append(dict(input=clock, output=add(data.astype('f4'), wide), interpolation='LINEAR'))
            channels.append(dict(sampler=len(samplers) - 1, target=dict(node=node, path=path)))
        t = G @ t @ G.T
        at, root = at @ G.T / 100, root @ G.T / 100
        track(1, 'translation', root, 'VEC3')
        for i, n in enumerate(NAMES):
            if UP[n] == 'Root':
                r, q = t[:, i], at[:, i] - root
            else:
                up = AT[UP[n]]
                back = t[:, up].transpose(0, 2, 1)
                r, q = back @ t[:, i], np.einsum('fij,fj->fi', back, at[:, i] - at[:, up])
            track(i + 2, 'rotation', quats(r), 'VEC4')
            track(i + 2, 'translation', q, 'VEC3')
        clips.append(dict(name=name, samplers=samplers, channels=channels))
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0, 1])], nodes=nodes, skins=[bones], meshes=[dict(name='SK_AncestorStag', primitives=[skin, hair, antlers])],
               materials=[dict(name='Hide'), dict(name='Coat'), dict(name='Antler')], animations=clips, buffers=[dict(byteLength=len(blob) + -len(blob) % 4)], bufferViews=views, accessors=acc)
    head = json.dumps(doc).encode()
    head += b' ' * (-len(head) % 4)
    blob.extend(b'\0' * (-len(blob) % 4))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(blob)))
        f.write(struct.pack('<I4s', len(head), b'JSON') + head)
        f.write(struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print('%s: %d + %d + %d triangles, %d bones, %d clips, %.0f MB' % (os.path.basename(path), len(tri), len(ht), len(at_), len(NAMES) + 1, len(clips), len(blob) / 1e6))


def moves(src):
    """Only the clips of FIGHT and one small triangle that hangs from every kind of thing a file like this must have; import_moves.py takes the clips out of it."""
    pos, tri, uv = REST[:3].copy() + [[0, 0, 0], [1, 0, 0], [0, 1, 1]], np.array([[0, 1, 2]]), np.zeros((1, 3, 2))
    top, share = np.zeros((3, 4), 'i8'), np.tile([1., 0, 0, 0], (3, 1))
    normal = np.tile([0., 0, 1], (3, 1))
    write(os.path.join(sl.SHADOW, 'rig', 'SK_StagMoves.glb'), pos, tri, uv, top, share, src, (pos, tri, uv[0], top, share), (pos, tri, normal, uv[0], top, share), tuple(FIGHT))


def main():
    src = Source()
    if 'moves' in sys.argv:
        moves(src)
        if 'look' in sys.argv:
            pos, tri, _ = thin()
            kept = np.load(os.path.join(sl.OUT, 'weights.npz'))
            sheet(pos, tri, kept['top'], kept['share'], src, 'rig_moves.png', [('Flinch', 0), ('Flinch', 5), ('Flinch', 12), ('Fall', 14), ('Fall', 28), ('Fall', 48), ('Fall', 75), ('Fall', 108)])
        return
    pos, tri, uv = thin()
    normal = sl.normals(pos, tri)
    top, share, skin = weights(src, pos, tri, normal)
    np.savez(os.path.join(sl.OUT, 'weights.npz'), top=top, share=share)  # stag_shape.py looks at new shapes with them
    if 'look' in sys.argv:
        look(pos, tri, top, share, src)
        check(src)
    if 'write' in sys.argv:
        import stag_antlers as sa
        import stag_hair as sh
        pos, tri, uv, top, share = sh.bare(pos, tri, uv, top, share)
        coat, horns = sh.grow(pos, tri, sl.normals(pos, tri), top, share, AT), sa.grow(pos, top, share, AT['Head'])
        sa.look(pos, tri, horns, coat)
        write(os.path.join(sl.SHADOW, 'rig', 'SK_AncestorStag.glb'), pos, tri, uv, top, share, src, coat, horns)


if __name__ == '__main__':
    main()
