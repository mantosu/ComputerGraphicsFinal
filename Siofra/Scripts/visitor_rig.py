"""The visitor who walks: the legs and the gait of the engine's own figure (export_walker.py) under a cloak that is made here and swings with the steps.

python -E -P visitor_rig.py          writes SourceAssets/Visitor/SK_Visitor.glb, for the film, and draws Saved/Visitor/walk.png
python -E -P visitor_rig.py loops    writes SK_VisitorLoops.glb, for whoever plays: the same figure with clips that go round and round (LOOPS)

One clip per shot of ancestor_cue.VISITOR, already as long as the shot, and Stand. The feet stay where they are put: how far the gait has come
follows from the way the visitor has gone, also while they slow down. The cloak is a net of points that hang from the shoulders, fall, lag behind,
and are pushed aside by the legs; every point is a bone.
Axes as in stag_rig.py: cm, x to the visitor's left, y to their back, z up.
"""
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ancestor_cue as cue  # noqa: E402
import cg_mesh as cm  # noqa: E402
import stag_antlers as sa  # noqa: E402
import stag_look as sl  # noqa: E402
import stag_rig as r  # noqa: E402

OUT, HOME = os.path.join(HERE, '..', 'Saved', 'Visitor'), os.path.join(HERE, '..', 'SourceAssets', 'Visitor')
FPS, SUB, WARM = cue.FPS, 10, 45
ROWS = np.array((112., 96., 79., 62., 45., 28.))  # heights of the points of the cloak; the first ones sit on the shoulders' bone
AROUND = 16
LOOPS = dict(Idle=(None, 0.), Stroll=(66., 110.), Hurry=(100., 200.))  # cm a step, cm a second; SiofraVisitorAnim.h counts on these
step, noise = sa.step, cm.noise
BODY = ('pelvis', 'spine_05', 'head', 'thigh_l', 'calf_l', 'foot_l', 'ball_l', 'thigh_r', 'calf_r', 'foot_r', 'ball_r')
JOINTS = BODY + tuple('cloak_%d_%02d' % (k, a) for k in range(1, len(ROWS)) for a in range(AROUND))


def cloth(k, a):
    return len(BODY) + (k - 1) * AROUND + a % AROUND


def r_mix(a, b, w):
    """Turns between a and b; w: 0 to 1."""
    u, _, v = np.linalg.svd(a * (1 - w) + b * w)
    return u @ v


# ---------------------------------------------------------------- the figure
class Walker:
    def __init__(self):
        with open(os.path.join(OUT, 'walker.json')) as f:
            d = json.load(f)
        self.bones = d['bones']
        self.pos, self.tri = np.array(d['pos']) @ r.FLIP, np.array(d['tri'])[:, ::-1]
        rest = np.array(d['rest'])
        self.rest_t, self.rest_p = r.FLIP @ r.turns(rest[:, 3:]) @ r.FLIP, rest[:, :3] @ r.FLIP
        self.names, self.pull = d['names'], d['pull']
        self.clips = {}
        for name, c in d['clips'].items():
            f = np.array(c['frames'])
            place = f[..., :3] @ r.FLIP
            root = place[:, self.bones.index('root')].copy()
            root[:, 2] = 0
            place = place - root[:, None]
            away = r.FLIP @ r.turns(f[..., 3:]) @ r.FLIP @ self.rest_t.transpose(0, 2, 1)  # how far each bone is turned from its rest
            if name == 'Walk':
                foot = place[:-1, self.bones.index('foot_l'), 1] - place[:-1, self.bones.index('foot_r'), 1]
                rounds = 1 + np.abs(np.fft.rfft(foot)[1:6]).argmax()  # how often the gait repeats in the clip
                n = (len(place) - 1) // rounds
                place, away = place[:n + 1], away[:n + 1]
                self.cycle = np.linalg.norm(root[n] - root[0])
                self.clips['Hurry'] = self.shorter(place, away, 2 * LOOPS['Hurry'][0] / self.cycle) + (c['seconds'],)
                place, away = self.shorter(place, away, 2 * cue.STRIDE / self.cycle)
            self.clips[name] = place, away, c['seconds']
        foot = [self.clips['Walk'][0][:-1, self.bones.index('foot_' + s), 1] for s in 'lr']
        self.lands = [k.argmin() / len(k) for k in foot]  # the share of the cycle at which each foot is furthest ahead

    def shorter(self, place, away, s):
        """The same gait with steps s times as long: what comes forward and what swings does so by that much less, and the knees follow."""
        def b(n):
            return self.bones.index(n)
        place, away = place.copy(), r_mix(np.eye(3), away, s)
        old = place.copy()
        hip = place[:, b('pelvis')]
        rise = (1 - s) * (hip[:, 2].mean() - hip[:, 2]) + (1 - s) * 2.6  # shorter steps, straighter legs
        for n in self.bones:
            if n.startswith(('pelvis', 'spine', 'neck', 'head', 'thigh')):
                place[:, b(n), 2] += rise
        for side in ('_l', '_r'):
            i = b('foot' + side)
            place[:, i, 1] = old[:, i, 1].mean() + s * (old[:, i, 1] - old[:, i, 1].mean())
            place[:, i, 2] = old[:, i, 2].min() + s * (old[:, i, 2] - old[:, i, 2].min())
        return place, away

    def stride(self, place, away, apart):
        """Puts the legs under the hips: ankles so far from the middle, each foot turned out a little and else only tipped up and down, and the knee
        always bent forward. The recorded walk crosses its feet, and its knees swing out when the steps are made shorter."""
        def b(n):
            return self.bones.index(n)
        out = np.radians(6.)
        for side, sign in (('_l', 1.), ('_r', -1.)):
            thigh, calf, foot, ball = (b(n + side) for n in ('thigh', 'calf', 'foot', 'ball'))
            hip, ankle = place[:, thigh], place[:, foot].copy()
            ankle[:, 0] = sign * apart
            ahead = np.array((sign * np.sin(out), -np.cos(out), 0.))
            upper, lower = np.linalg.norm(self.rest_p[calf] - self.rest_p[thigh]), np.linalg.norm(self.rest_p[foot] - self.rest_p[calf])
            way = ankle - hip
            long = np.linalg.norm(way, axis=1)
            way = way / long[:, None]
            long = np.minimum(long, .998 * (upper + lower))
            ankle = hip + way * long[:, None]
            along = (upper ** 2 - lower ** 2 + long ** 2) / (2 * long)
            off = ahead - (way @ ahead)[:, None] * way
            off /= np.linalg.norm(off, axis=1)[:, None]
            knee = hip + along[:, None] * way + np.sqrt(np.maximum(upper ** 2 - along ** 2, 0))[:, None] * off
            place[:, calf], place[:, foot] = knee, ankle
            away[:, thigh] = r.bend(self.rest_p[calf] - self.rest_p[thigh], knee - hip)
            away[:, calf] = r.bend(self.rest_p[foot] - self.rest_p[calf], ankle - knee)
            sole = self.rest_p[ball] - self.rest_p[foot]
            now = away[:, foot] @ sole
            tip = np.arctan2(now[:, 2], np.linalg.norm(now[:, :2], axis=1)) - np.arctan2(sole[2], np.linalg.norm(sole[:2]))
            turn = np.arctan2(sole[0], -sole[1]) - sign * out  # from where the toes point at rest
            c, s, o, e = np.cos(tip), np.sin(tip), np.zeros(len(tip)), np.ones(len(tip))
            pitch = np.stack([np.stack([e, o, o], -1), np.stack([o, c, s], -1), np.stack([o, -s, c], -1)], -2)  # the toes, at -y, go up
            yaw = np.array(((np.cos(turn), np.sin(turn), 0), (-np.sin(turn), np.cos(turn), 0), (0, 0, 1.)))
            away[:, foot] = away[:, ball] = yaw @ pitch
            place[:, ball] = ankle + away[:, foot] @ sole
        return place, away

    def at(self, name, u):
        """(places, turns away from rest) of all bones at shares u of a clip."""
        p, q, _ = self.clips[name]
        k = (u % 1.) * (len(p) - 1)
        i = np.minimum(k.astype(int), len(p) - 2)
        w = (k - i)[:, None, None]
        return p[i] * (1 - w) + p[i + 1] * w, r_mix(q[i], q[i + 1], w[..., None])

    def pose(self, shot, t):
        """(turns away from rest, places) of BODY at seconds t of a shot."""
        idle = self.at('Stand', (1.3 + t) / self.clips['Stand'][2])
        idle = self.stride(idle[0].copy(), idle[1].copy(), 8.5)
        if shot == 'Stand':
            p, q = idle
        else:
            gone, pace = np.array([cue.walked(shot, max(k, 0.)) for k in t]).T
            gone = gone + np.minimum(t, 0) * pace
            p, q = self.at('Walk', gone / (2 * cue.STRIDE) + self.lands[0])
            comes = cue.VISITOR[shot][2][1]
            w = step(comes - .6, comes + .4, t)[:, None, None]
            p, q = self.stride(p * (1 - w) + idle[0] * w, r_mix(q, idle[1], w[..., None]), 5.5 + 3 * w[:, 0, 0])
        ids = [self.bones.index(n) for n in BODY]
        return q[:, ids], p[:, ids]

    def round(self, name):
        """Seconds after which one of LOOPS begins again."""
        long, pace = LOOPS[name]
        return round((2 * long / pace if long else self.clips['Stand'][2]) * FPS) / FPS

    def loop(self, name, t):
        """(turns away from rest, places) of BODY in one of LOOPS; at 0 the left foot comes down."""
        u = t / self.round(name)
        if name == 'Idle':
            p, q = self.at('Stand', u)
            p, q = self.stride(p.copy(), q.copy(), 8.5)
        else:
            p, q = self.at(dict(Stroll='Walk').get(name, name), u + self.lands[0])
            p, q = self.stride(p.copy(), q.copy(), 5.5)
        ids = [self.bones.index(n) for n in BODY]
        return q[:, ids], p[:, ids]

    def legs(self):
        """(points, triangles, bones, weights) from the hips down, in trousers and boots."""
        w = np.zeros((len(self.pos), len(BODY)))
        arm = np.zeros(len(self.pos))
        for i, row in enumerate(self.pull):
            for b, v in row:
                n = self.names[b]
                part = next((k for k in BODY if k[:4] == n[:4] and k[-2:] == n[-2:]), 'pelvis')
                w[i, BODY.index(part)] += v
                arm[i] += v * any(k in n for k in ('arm', 'hand', 'clavicle', 'thumb', 'index', 'middle', 'ring', 'pinky'))
        keep = ((self.pos[:, 2] < 104) & (arm < .2))[self.tri].all(1)
        used, tri = np.unique(self.tri[keep], return_inverse=True)
        p, w = self.pos[used], w[used] / w[used].sum(1, keepdims=True)
        # The same place occurs several times where the texture has a seam; they must move together
        _, one, who = np.unique(np.round(p, 3), axis=0, return_index=True, return_inverse=True)
        p, w, tri = p[one], w[one], who.reshape(-1)[tri].reshape(-1, 3)
        tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 2] != tri[:, 0])]
        n = sl.normals(p, tri)
        z = p[:, 2]
        fat = np.where(z > 40, 1.7 + 1.1 * noise(p[:, 0] / 6, p[:, 1] / 6, z / 9), 2.3 + .8 * noise(p[:, 0] / 5, p[:, 1] / 5, z / 4)) + 1.6 * np.exp(-((z - 38) / 3.5) ** 2)  # the tops of the boots
        return p + n * fat[:, None] * (.35 + .65 * step(3, 12, z))[:, None] * step(.5, 3, z)[:, None], tri, w


# ---------------------------------------------------------------- the cloak
def ring(z, a):
    """Where its cloth hangs at rest at height z, a counted from straight ahead over the right side."""
    low = step(110, 0, z)
    wide = 20 + 13 * step(140, 5, z)
    ahead, right = .84 * wide * np.cos(a) - 9 * low * low, 1.12 * wide * np.sin(a)
    return np.stack([-right, -ahead, z + 0 * a], -1)


A = np.arange(AROUND) * 2 * np.pi / AROUND
NET = np.stack([ring(np.full(AROUND, z), A) for z in ROWS])


def cloak():
    """(points, triangles, weights) of cloak, hood and the sword at the left side: the figure of dragon_mesh.wanderer(), hollow and cut off at the shins."""
    cell, lo, hi = 1.15, np.array((-70., -48., 22.)), np.array((48., 48., 190.))
    x, y, z = np.meshgrid(*(np.arange(lo[k], hi[k], cell) for k in range(3)), indexing='ij')
    p = np.stack([x, y, z], -1)

    def egg(c, size):
        q = (p - c) / size
        n = np.linalg.norm(q, axis=-1)
        return n * (n - 1) / np.maximum(np.linalg.norm(q / size, axis=-1), 1e-6)

    def rod(a, b, ra, rb):
        a, b = np.array(a, float), np.array(b, float)
        t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + t * (rb - ra))
    low = step(110, 0, z)
    fx = x + 9 * low * low
    a = np.arctan2(y / 1.12, fx / .84)
    fold = (1.2 + 3.4 * low) * np.sin(a * 9 + 2.2 * noise(np.cos(a) * 1.4 + 5, np.sin(a) * 1.4, z / 60.)) + 2.4 * noise(x / 13., y / 13., z / 30.)
    wall = np.sqrt((fx / .84) ** 2 + (y / 1.12) ** 2) - (20 + 13 * step(140, 5, z)) - fold
    hem = 27 + 4 * noise(np.cos(a) * 2 + 3, np.sin(a) * 2, 4.) + 3 * noise(np.cos(a) * 7, np.sin(a) * 7, 2.)
    d = np.maximum.reduce([wall * .7, z - 141, hem - z])
    d = np.maximum(d, -np.maximum(wall * .7 + 2.4, z - 112))  # hollow below the ribs
    d = cm.melt(d, egg((0, 0, 137), (17, 27, 13)), 10)
    d = cm.melt(d, egg((-3, 0, 152), (16, 17, 14)) + 1.2 * noise(x / 7., y / 7., z / 4.), 9)
    d = cm.melt(d, egg((-1, 0, 167), (15, 13.5, 16)), 9)
    d = cm.melt(d, rod((-6, 0, 178), (-22, 0, 163), 8, 3), 9)
    sword = np.minimum.reduce([rod((6, -27, 92), (-52, -33, 44), 1.8, 1.5), rod((14, -26, 99), (6, -27, 92), 1.5, 1.8), rod((3, -22, 94), (9, -32, 90), 1.4, 1.4)])
    parts = []
    for f, stiff in ((d, False), (sword, True)):
        q, tri = sa.surface(f, lo)
        q = sa.smooth(lo + (q - lo) * (cell / sa.CELL), tri, 1)  # surface() counts in cells of its own size
        w = np.zeros((len(q), len(JOINTS)))
        fx, y1, z1 = q[:, 0], q[:, 1], q[:, 2]
        if stiff:
            w[:, 0] = 1
        else:
            low = step(110, 0, z1)
            u = (np.arctan2(y1 / 1.12, (fx + 9 * low * low) / .84) % (2 * np.pi)) / (2 * np.pi) * AROUND
            i, fu = u.astype(int), u % 1
            k = np.clip(np.searchsorted(-ROWS, -z1) - 1, 0, len(ROWS) - 2)
            fk = np.clip((ROWS[k] - z1) / (ROWS[k] - ROWS[k + 1]), 0, 1)
            every = np.arange(len(q))
            for row, share in ((k, 1 - fk), (k + 1, fk)):
                for a, part in ((i, 1 - fu), (i + 1, fu)):
                    np.add.at(w, (every, np.where(row == 0, 1, len(BODY) + (row - 1) * AROUND + a % AROUND)), share * part)
            up = step(144, 160, z1)
            w *= 1 - up[:, None]
            w[:, 2] += up
        parts.append((np.stack([-q[:, 1], -q[:, 0], q[:, 2]], 1), tri, w))
    p = np.vstack([k[0] for k in parts])
    tri = np.vstack([parts[0][1], parts[1][1] + len(parts[0][0])])
    c = p[tri]
    if np.einsum('ij,ij->', c[:, 0], np.cross(c[:, 1], c[:, 2])) < 0:
        tri = tri[:, ::-1]
    return p, tri, np.vstack([k[2] for k in parts])


def swing(turn, place, rest, pace):
    """Where the points of the cloak are in every frame. turn, place: of BODY; pace: cm a second. All of it in the frame that goes with the visitor."""
    top = NET[0] - rest[1]
    hang = np.einsum('fij,aj->fai', turn[:, 1], top) + place[:, 1:2]
    long = np.linalg.norm(np.diff(NET, axis=0), axis=2)
    across = np.linalg.norm(NET - np.roll(NET, -1, 1), axis=2)
    ids = [[BODY.index(n + s) for n in ('thigh', 'calf', 'foot')] for s in ('_l', '_r')]
    x = NET + (hang[0] - NET[0])
    old, dt, out = x.copy(), 1. / FPS / SUB, []
    slow = np.gradient(pace) * FPS
    for f in range(len(turn)):
        g = min(f + 1, len(turn) - 1)
        for s in range(SUB):
            u = s / SUB
            v = (x - old) / dt
            sag = hang[f] * (1 - u) + hang[g] * u
            force = np.zeros_like(x)
            force[..., 2] = -981
            force += 11. * (np.array((0, pace[f], 0)) * .10 - v)            # the air, which comes from ahead, and wool rubbing on wool
            force[..., 1] += .6 * slow[f]                                   # when they stop, the cloth goes on
            force += 60. * (NET + (sag - NET[0]) - x)                       # heavy cloth keeps its folds
            v = v * np.minimum(1, 170. / np.maximum(np.linalg.norm(v, axis=2), 1e-6))[..., None]
            old, x = x, x + (v + force * dt) * dt
            x[0] = sag
            bones = place[f] * (1 - u) + place[g] * u
            for _ in range(2):
                d = np.roll(x, -1, 1) - x
                size = np.linalg.norm(d, axis=2)
                want = np.clip(size, .6 * across, 1.03 * across)
                fix = .5 * d * (1 - want / np.maximum(size, 1e-6))[..., None]
                fix[0] = 0
                x = x + fix - np.roll(fix, 1, 1)
                for k in range(1, len(ROWS)):
                    d = x[k] - x[k - 1]
                    x[k] = x[k - 1] + d * (long[k - 1] / np.maximum(np.linalg.norm(d, axis=1), 1e-6))[:, None]
                for leg in ids:
                    for a, b, wide in ((bones[leg[0]], bones[leg[1]], 12.5), (bones[leg[1]], bones[leg[2]], 10.)):
                        w = np.clip((x[1:] - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
                        q = x[1:] - a - w[..., None] * (b - a)
                        far = np.linalg.norm(q, axis=2)
                        x[1:] += q * (np.maximum(wide - far, 0) / np.maximum(far, 1e-6))[..., None]
        out.append(x[1:] - (hang[f] - NET[0]))
    out = np.array(out)  # a knee hits the cloth within one frame; the eye reads that as a jerk
    n = len(out)
    out = sum(w * out[np.clip(np.arange(n) + k, 0, n - 1)] for k, w in zip(range(-2, 3), (.11, .22, .34, .22, .11)))
    return (out + (hang - NET[0])[:, None]).reshape(n, -1, 3)


# ---------------------------------------------------------------- the file
def glb(path, parts, rest, clips):
    """parts: (material, points, triangles, uv, weights over JOINTS); clips: {name: (turns, places) of JOINTS}. All bones hang on one root."""
    blob, views, acc = bytearray(), [], []

    def add(a, wide, target=None, **more):
        blob.extend(b'\0' * (-len(blob) % 4))
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, **({'target': target} if target else {})))
        blob.extend(a.tobytes())
        acc.append(dict(bufferView=len(views) - 1, componentType={'f4': 5126, 'u4': 5125, 'u2': 5123}[a.dtype.str[1:]], count=a.size if wide == 'SCALAR' else len(a), type=wide, **more))
        return len(acc) - 1
    prims = []
    for n, (_, pos, tri, uv, w) in enumerate(parts):
        top = np.argsort(-w, axis=1)[:, :4]
        share = np.take_along_axis(w, top, 1)
        share = share / share.sum(1, keepdims=True)
        p = (pos @ r.G.T / 100).astype('f4')
        prims.append(dict(material=n, indices=add(np.ascontiguousarray(tri).reshape(-1).astype('u4'), 'SCALAR', 34963), attributes=dict(
            POSITION=add(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), NORMAL=add((sl.normals(pos, tri) @ r.G.T).astype('f4'), 'VEC3', 34962),
            TEXCOORD_0=add(uv.astype('f4'), 'VEC2', 34962), JOINTS_0=add(np.where(share > 0, top + 1, 0).astype('u2'), 'VEC4', 34962), WEIGHTS_0=add(share.astype('f4'), 'VEC4', 34962))))
    at = rest @ r.G.T / 100
    nodes = [dict(name='SK_Visitor', mesh=0, skin=0), dict(name='Root', children=list(range(2, len(JOINTS) + 2)))]
    nodes += [dict(name=n, translation=at[i].tolist()) for i, n in enumerate(JOINTS)]
    bind = np.tile(np.eye(4), (len(JOINTS) + 1, 1, 1))
    bind[1:, 3, :3] = -at  # by columns
    skin = dict(joints=list(range(1, len(JOINTS) + 2)), skeleton=1, inverseBindMatrices=add(bind.reshape(-1, 16).astype('f4'), 'MAT4'))
    films = []
    for name, (turn, place) in clips.items():
        clock = (np.arange(len(turn)) / FPS).astype('f4')
        clock = add(clock, 'SCALAR', min=[0.], max=[float(clock[-1])])
        samplers, channels = [], []
        for i in range(len(JOINTS)):
            for what, data, wide in (('rotation', r.quats(r.G @ turn[:, i] @ r.G.T) if i < len(BODY) else None, 'VEC4'), ('translation', place[:, i] @ r.G.T / 100, 'VEC3')):
                if data is not None:
                    samplers.append(dict(input=clock, output=add(data.astype('f4'), wide), interpolation='LINEAR'))
                    channels.append(dict(sampler=len(samplers) - 1, target=dict(node=i + 2, path=what)))
        films.append(dict(name=name, samplers=samplers, channels=channels))
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0, 1])], nodes=nodes, skins=[skin], meshes=[dict(name='SK_Visitor', primitives=prims)],
               materials=[dict(name=k[0]) for k in parts], animations=films, buffers=[dict(byteLength=len(blob) + -len(blob) % 4)], bufferViews=views, accessors=acc)
    head = json.dumps(doc).encode()
    head += b' ' * (-len(head) % 4)
    blob.extend(b'\0' * (-len(blob) % 4))
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(blob)))
        f.write(struct.pack('<I4s', len(head), b'JSON') + head)
        f.write(struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print('%s: %s triangles, %d bones, %d clips, %.1f MB' % (os.path.basename(path), [len(k[2]) for k in parts], len(JOINTS) + 1, len(films), len(blob) / 1e6))


def figure(who):
    """(what glb() wants as parts, where the bones are at rest)"""
    rest = np.vstack([who.rest_p[[who.bones.index(n) for n in BODY]], NET[1:].reshape(-1, 3)])
    cp, ct, cw = cloak()
    lp, lt, lw = who.legs()
    angle = np.arctan2(cp[:, 0], cp[:, 1])
    return [('Cloak', cp, ct, np.stack([angle / np.pi, cp[:, 2] / 100], 1), cw),
            ('Legs', lp, lt, np.stack([lp[:, 0] / 100, lp[:, 2] / 100], 1), np.hstack([lw, np.zeros((len(lw), len(JOINTS) - len(BODY)))]))], rest


def drawn(parts, rest, turn, place, right):
    """One frame, seen along the horizon with this axis to the right."""
    pts, nrm, paint = [], [], []
    for n, (_, p, tri, _, w) in enumerate(parts):
        q = np.zeros_like(p)
        for i in range(len(JOINTS)):
            near = w[:, i] > 0
            q[near] += w[near, i:i + 1] * ((p[near] - rest[i]) @ turn[i].T + place[i])
        pts.append(q)
        nrm.append(sl.normals(q, tri))
        paint.append(np.full((len(q), 3), (150., 155, 170) if not n else (190., 150, 110)))
    return sl.picture(np.vstack(pts), np.vstack(nrm), right, (0, 0, 1), (-65, -4, 65, 190), 1.7, color=np.vstack(paint), spread=2)


def stack(rows, name):
    wide = max(k.shape[1] for k in rows)
    sl.save(os.path.join(OUT, name), np.vstack([np.pad(k, ((0, 6), (0, wide - k.shape[1]), (0, 0))) for k in rows]))


def loops():
    """The clips of whoever plays. The cloak swings itself in for some rounds; then the end of the last one is led over into its beginning."""
    who = Walker()
    parts, rest = figure(who)
    clips, rows = {}, []
    for name, (long, pace) in LOOPS.items():
        n = round(who.round(name) * FPS)
        before = max(1, int(np.ceil(4 * FPS / n))) * n  # frames
        t = np.arange(-before - n, n + 1) / FPS
        turn, place = who.loop(name, t)
        net = swing(turn, place, rest, np.full(len(t), pace))
        last, earlier = net[-n - 1:], net[-2 * n - 1:-n]
        gap = np.linalg.norm(last[-1] - last[0], axis=1).max()
        w = step(n * .55, n, np.arange(n + 1.))[:, None, None]
        net = last * (1 - w) + earlier * w
        turn = np.concatenate([turn[-n - 1:], np.tile(np.eye(3), (n + 1, len(JOINTS) - len(BODY), 1, 1))], 1)
        place = np.concatenate([place[-n - 1:], net], 1)
        clips[name] = turn, place
        ankles = place[:, [BODY.index('foot_l'), BODY.index('foot_r')]].copy()
        ankles[..., 1] -= (np.arange(n + 1) / FPS * pace)[:, None]
        slide = np.sort(np.linalg.norm(np.diff(ankles, axis=0), axis=2), 1)[:, 0]
        closed = np.linalg.norm(place[-1] - place[0], axis=1)
        print('%-7s %d frames; the slower foot moves %.2f cm a frame on average, %.2f at most; the ends of the cloak met within %.1f cm, now all within %.2f' % (name, n, slide.mean(), slide.max(), gap, closed.max()))
        for right in ((0, -1, 0), (-1, 0, 0)):
            rows.append(sl.side_by_side([drawn(parts, rest, turn[f], place[f], right) for f in np.linspace(0, n, 9).astype(int)]))
    stack(rows, 'loops.png')
    os.makedirs(HOME, exist_ok=True)
    glb(os.path.join(HOME, 'SK_VisitorLoops.glb'), parts, rest, clips)


def main():
    who = Walker()
    print('one round of the gait: %.1f cm in %.2f s, so STRIDE should be %.1f (is %.1f); feet land at %s' % (who.cycle, who.clips['Walk'][2], who.cycle / 2, cue.STRIDE, np.round(who.lands, 2)))
    parts, rest = figure(who)
    clips, rows = {}, []
    for shot, seconds in [(n, cue.length(n)) for n in cue.VISITOR] + [('Stand', cue.length('Face'))]:
        t = np.arange(-WARM, round(seconds * FPS) + 1) / FPS
        turn, place = who.pose(shot, t)
        pace = np.array([cue.walked(shot, max(k, 0.))[1] for k in t]) if shot != 'Stand' else np.zeros(len(t))
        net = swing(turn, place, rest, pace)
        turn = np.concatenate([turn, np.tile(np.eye(3), (len(t), len(JOINTS) - len(BODY), 1, 1))], 1)[WARM:]
        place = np.concatenate([place, net], 1)[WARM:]
        clips[shot] = turn, place
        jerk = np.linalg.norm(np.diff(net[WARM:], 2, axis=0), axis=2).max() if len(net) > WARM + 2 else 0
        ankles = place[:, [BODY.index('foot_l'), BODY.index('foot_r')]].copy()
        if shot != 'Stand':
            gone = np.array([cue.walked(shot, k)[0] for k in t[WARM:]])
            ankles[..., 1] -= gone[:, None]
        slide = np.sort(np.linalg.norm(np.diff(ankles, axis=0), axis=2), 1)[:, 0]
        print('%-8s %d frames; the slower foot moves %.2f cm a frame on average, %.2f at most; cloth changes its pace by at most %.1f cm a frame' % (shot, len(place), slide.mean(), slide.max(), jerk))
        if shot in ('Road', 'Marsh'):
            for right in ((0, -1, 0), (-1, 0, 0)):
                rows.append(sl.side_by_side([drawn(parts, rest, turn[f], place[f], right) for f in (np.linspace(4, len(place) - 3, 9).astype(int) if shot != 'Road' else range(20, 65, 5))]))
    stack(rows, 'walk.png')
    os.makedirs(HOME, exist_ok=True)
    glb(os.path.join(HOME, 'SK_Visitor.glb'), parts, rest, clips)


if __name__ == '__main__':
    loops() if sys.argv[1:] == ['loops'] else main()
