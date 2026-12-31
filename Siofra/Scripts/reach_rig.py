"""The visitor with one arm held out: a gloved right hand comes to a spike of the antlers and closes round it. For touch() in build_ancestor_road.py.

python -E -X utf8 reach_rig.py          writes SourceAssets/Visitor/SK_VisitorReach.glb and draws Saved/Visitor/reach.png
python -E -X utf8 reach_rig.py look     only draws it, without cloak and file

The hand is that of the engine's own figure (export_walker.py), bent at its joints and made into a glove. How far every finger bends is not written down
anywhere: it closes until it meets the spike, as it lies in SM_HornRemains.glb. The bones are at rest in the pose at the end, so that nothing is pulled
out of shape while one looks at it.
Axes here: cm, x ahead of the visitor, y to their right, z up, the origin between their feet.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cg_mesh as cm  # noqa: E402
import glb_read as gr  # noqa: E402
import stag_look as sl  # noqa: E402
import stag_rig as r  # noqa: E402
import visitor_rig as vr  # noqa: E402

noise, step, unit = cm.noise, cm.step, r.unit
STANDS = (-60., -46.)          # where the visitor stands, from the middle of the head; touch() reads this
SPIKE = (-8.9, -30.1, 117.6)   # a point of the spike, from the same place (court_mesh.py prints it)
FRAMES, MEETS = 150, 36        # how long the clip is, and when the palm lies on the spike
FINGERS = ('index', 'middle', 'ring', 'pinky')
ARM = ('reach_upper', 'reach_fore', 'reach_cuff', 'reach_hand') + tuple('%s_%d' % (f, k) for f in FINGERS + ('thumb',) for k in (1, 2, 3))
TO_RIG = np.array([[0., -1, 0], [-1, 0, 0], [0, 0, 1]])  # to the axes of visitor_rig.py


def spin(axis, a):
    """The turn by a (radians) round an axis."""
    x, y, z = axis / np.linalg.norm(axis)
    c = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * c + (1 - np.cos(a)) * c @ c


# ---------------------------------------------------------------- what is touched
class Spike:
    """A piece of the antler as a line with a thickness."""
    def __init__(self, around=17.):
        js, blob = gr.open_glb(os.path.join(cm.OUT, 'SM_HornRemains.glb'))
        prim = js['meshes'][0]['primitives'][0]
        v = np.array(gr.accessor(js, blob, prim['attributes']['POSITION']), float)[:, [0, 2, 1]] * 100
        self.all, self.tri = v - (*STANDS, 0.), np.array(gr.accessor(js, blob, prim['indices']), int).reshape(-1, 3)
        at = np.array(SPIKE) - (*STANDS, 0.)
        near = self.all[np.linalg.norm(self.all - at, axis=1) < around + 12]
        sides = []
        for sign in (1, -1):
            c, a, rows = at.copy(), np.array((0., 0., sign)), []
            for _ in range(int(around)):
                for _ in range(3):
                    s = near[(np.abs((near - c) @ a) < .8) & (np.linalg.norm(near - c, axis=1) < 6.5)]
                    c = c + (s.mean(0) - c) - ((s.mean(0) - c) @ a) * a
                if rows:
                    a = unit(c - rows[-1][:3])
                rows.append((*c, np.linalg.norm(np.cross(s - c, a), axis=1).mean()))
                c = c + a
            sides.append(rows)
        rows = np.array(sides[1][:0:-1] + sides[0])
        self.p, self.r = rows[:, :3], rows[:, 3]
        k = np.argmin(np.abs(self.p[:, 2] - at[2]))
        self.at, self.wide = self.p[k], self.r[k]
        self.up = unit(self.p[min(k + 5, len(self.p) - 1)] - self.p[k - 5])

    def gap(self, v):
        """How far points are from its bark; below 0 inside."""
        a, b = self.p[:-1], self.p[1:]
        d = b - a
        t = np.clip(((v[:, None] - a) * d).sum(-1) / (d * d).sum(-1), 0, 1)
        far = np.linalg.norm(v[:, None] - a - t[..., None] * d, axis=-1) - (self.r[:-1] + t * np.diff(self.r))
        return far.min(1)


# ---------------------------------------------------------------- the hand
class Hand:
    def __init__(self):
        with open(os.path.join(vr.OUT, 'walker.json')) as f:
            d = json.load(f)
        raw = np.array(d['pos'])
        pos, tri = np.stack([raw[:, 1], -raw[:, 0], raw[:, 2]], 1), np.array(d['tri'])
        share = {n: np.zeros(len(pos)) for n in d['names']}
        for i, row in enumerate(d['pull']):
            for b, v in row:
                share[d['names'][b]][i] += v

        def of(*words):
            return sum(w for n, w in share.items() if n.endswith('_r') and n.startswith(words))

        def joint(a, b):
            w = np.minimum(a, b)
            return (pos * w[:, None]).sum(0) / w.sum()
        palm, fore, upper = of('hand', *(f + '_meta' for f in FINGERS)), of('lowerarm'), of('upperarm')
        self.shoulder, self.elbow, self.wrist = joint(of('clavicle') + share['spine_05'], upper), joint(upper, fore), joint(fore, palm)
        self.joints = {}
        for f in FINGERS + ('thumb',):
            chain = [palm] + [share['%s_0%d_r' % (f, k)] for k in (1, 2, 3)]
            self.joints[f] = [joint(a, b) for a, b in zip(chain, chain[1:])]
        # The hand's own axes: to the knuckles, to the thumb, out of the palm
        knuckles = np.mean([self.joints[f][0] for f in FINGERS], axis=0)
        ahead = unit(knuckles - self.wrist)
        side = self.joints['index'][0] - self.joints['pinky'][0]
        side = unit(side - side @ ahead * ahead)
        out = np.cross(ahead, side)
        self.long = np.linalg.norm(knuckles - self.wrist)
        if (np.mean([self.joints[f][2] - self.joints[f][0] for f in FINGERS], axis=0)) @ out < 0:
            out = -out
        self.axes = np.stack([ahead, side, out], 1)
        weights = np.stack([0 * fore, 0 * fore, fore, palm] + [share['%s_0%d_r' % (f, k)] for f in FINGERS + ('thumb',) for k in (1, 2, 3)], 1)
        along = unit(self.wrist - self.elbow)
        keep = (weights.sum(1) > .5) & ((pos - self.wrist) @ along > -11.)
        tri = tri[keep[tri].all(1)]
        used, tri = np.unique(tri, return_inverse=True)
        _, one, who = np.unique(np.round(pos[used], 3), axis=0, return_index=True, return_inverse=True)
        self.tri = who.reshape(-1)[tri].reshape(-1, 3)
        self.tri = self.tri[(self.tri[:, 0] != self.tri[:, 1]) & (self.tri[:, 1] != self.tri[:, 2]) & (self.tri[:, 2] != self.tri[:, 0])]
        self.pos, w = pos[used][one], weights[used][one]
        self.w = w / w.sum(1, keepdims=True)
        # The axes the joints turn about: positive bends to the palm
        self.bend = {}
        for f in FINGERS:
            d_ = unit(self.joints[f][1] - self.joints[f][0])
            self.bend[f] = unit(np.cross(d_, out))
        t = self.joints['thumb']
        d_ = unit(t[2] - t[1])
        to = np.mean([self.joints[f][0] for f in ('index', 'middle')], axis=0) + 3 * out - t[2]
        self.bend['thumb'] = unit(np.cross(d_, to))

    def pose(self, wrist, axes, fore, angles):
        """(turns, places) of the bones of ARM from cuff on. axes: where the hand's own axes point; fore: the direction of the forearm;
        angles: {finger: three angles}, for the thumb a turn (3 numbers) and two angles."""
        whole = axes @ self.axes.T
        cuff = r.bend(whole @ unit(self.wrist - self.elbow), fore)
        turn, place = [cuff @ whole, whole], [wrist, wrist]
        for f in FINGERS + ('thumb',):
            a, j = angles[f], self.joints[f]
            t, p = whole, wrist + whole @ (j[0] - self.wrist)
            if f == 'thumb':
                size = np.linalg.norm(a[:3])
                t = t @ (spin(np.array(a[:3]), size) if size > 1e-6 else np.eye(3))
                a = (0., *a[3:])
            for k in range(3):
                if k:
                    p = p + t @ (j[k] - j[k - 1])
                t = t @ spin(self.bend[f], a[k])
                turn.append(t)
                place.append(p)
        return np.array(turn), np.array(place)

    def rest(self):
        return np.array([self.wrist, self.wrist] + [p for f in FINGERS + ('thumb',) for p in self.joints[f]])

    def moved(self, posed, who=slice(None)):
        turn, place = posed
        v = self.pos[who]
        return sum(self.w[who, k + 2:k + 3] * ((v - j) @ t.T + p) for k, (j, t, p) in enumerate(zip(self.rest(), turn, place)))


def grasp(hand, spike, axes, fore, tries=700):
    """(wrist, angles) of the hand when it holds the spike without pressing it. tries: for the thumb"""
    ahead, side, out = axes.T
    palm = hand.w[:, [1 + 3, 1 + 6, 1 + 9, 1 + 12, 3]].sum(1) > .8  # with the first parts of the fingers
    flat = {f: (np.radians(-14.), np.radians(-6.), np.radians(-4.)) for f in FINGERS}
    flat['thumb'] = (0., 0., 0., 0., 0.)
    # The spike lies across the roots of the fingers
    wrist = spike.at - ahead * hand.long * .80 - out * 7.
    for _ in range(60):
        near = spike.gap(hand.moved(hand.pose(wrist, axes, fore, flat), palm)).min()
        if abs(near - .02) < .01:
            break
        wrist = wrist + out * (near - .02) * .8
    angles = dict(flat)
    for n, f in enumerate(FINGERS):
        col = 4 + 3 * n
        a = np.array(flat[f])

        def left(k):
            return spike.gap(hand.moved(hand.pose(wrist, axes, fore, dict(angles, **{f: a})), hand.w[:, col + k] > .6)).min()
        limits = np.radians((72., 88., 58.))
        while a[0] < limits[0] and min(left(0), left(1), left(2)) > .10:
            a[0] += np.radians(1.)
        while a[1] < limits[1] and min(left(1), left(2)) > .10:
            a[1] += np.radians(1.)
            a[2] = min(a[2] + np.radians(.55), limits[2])
        while a[2] < limits[2] and left(2) > .10:
            a[2] += np.radians(1.)
        angles[f] = tuple(a)
        print('%-7s bends by %s degrees; its three parts are %.2f %.2f %.2f cm off' % (f, np.round(np.degrees(a)), left(0), left(1), left(2)))
    # The thumb goes round the other side
    ids = np.flatnonzero(hand.w[:, 16:19].sum(1) > .6)[::4]
    tip, middle = hand.w[ids, 18] > .7, hand.w[ids, 17] > .7
    others = hand.moved(hand.pose(wrist, axes, fore, angles), np.flatnonzero(hand.w[:, 4:16].sum(1) > .6))[::4]

    def cost(a, goal, away):
        """goal: the way from the middle of the spike to the end of the thumb; away: how far off the bark it is."""
        v = hand.moved(hand.pose(wrist, axes, fore, dict(angles, thumb=a)), ids)
        g = spike.gap(v)
        c = v[tip].mean(0)
        k = np.argmin(np.linalg.norm(spike.p - c, axis=1))
        off = c - spike.p[k]
        off = unit(off - off @ spike.up * spike.up)
        crowd = np.linalg.norm(v[::6, None] - others, axis=-1).min()
        return (30 * np.maximum(-g, 0).max() ** 2 + 2.5 * (g[tip].min() - away) ** 2 + .5 * (g[middle].min() - .1 - .6 * away) ** 2 + 2.6 * (1 - off @ goal) + 6 * max(.5 - crowd, 0) ** 2 +
                .8 * (np.array(a[:3]) @ np.array(a[:3])) + .25 * (a[3] ** 2 + a[4] ** 2) + 5 * (max(-a[3] - .15, 0) + max(-a[4] - .15, 0) + max(a[3] - .9, 0) + max(a[4] - 1.1, 0)))

    def search(goal, away, best):
        rng, wide = np.random.default_rng(5), .5
        goal = unit(goal - goal @ spike.up * spike.up)
        low = cost(best, goal, away)
        for n in range(tries):
            a = best + rng.normal(0, wide, 5) * (1, 1, 1, .8, .8)
            c = cost(a, goal, away)
            if c < low:
                best, low = a, c
            wide = max(.02, wide * .02 ** (1 / tries))
        return best
    best = search(unit(-.32 * ahead + out), .05, np.zeros(5))
    angles['thumb'] = tuple(best)
    angles['open'] = tuple(search(unit(-ahead + .25 * out), 3., best))  # before it closes
    g = spike.gap(hand.moved(hand.pose(wrist, axes, fore, angles), ids))
    print('thumb   turns by %s, bends by %s degrees; its end is %.2f cm off, nowhere deeper than %.2f' % (np.round(np.degrees(best[:3])), np.round(np.degrees(best[3:])), g[tip].min(), g.min()))
    return wrist, angles


# ---------------------------------------------------------------- the glove
def finer(p, tri, *more):
    """Loop's subdivision; more: values of the points that are passed on with them."""
    e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1)
    far = np.concatenate([tri[:, 2], tri[:, 0], tri[:, 1]])
    key, who, count = np.unique(e[:, 0] * len(p) + e[:, 1], return_inverse=True, return_counts=True)
    who = who.reshape(-1)
    a, b = key // len(p), key % len(p)
    inner = count == 2
    beta, near = np.zeros(len(p)), np.zeros(len(p))
    np.add.at(near, a, 1)
    np.add.at(near, b, 1)
    edge = np.zeros(len(p), bool)
    edge[a[~inner]] = edge[b[~inner]] = True
    beta = np.where(near > 3, 3 / (8 * np.maximum(near, 1)), 3 / 16)
    beta = np.where(edge, 0., beta)
    res = []
    for v in (p,) + more:
        opposite = np.stack([np.bincount(who, v[far, k], len(key)) for k in range(v.shape[1])], 1)
        mid = np.where(inner[:, None], .375 * (v[a] + v[b]) + .125 * opposite, .5 * (v[a] + v[b]))
        around = np.stack([np.bincount(a, v[b, k], len(p)) + np.bincount(b, v[a, k], len(p)) for k in range(v.shape[1])], 1)
        res.append(np.vstack([v * (1 - near * beta)[:, None] + around * beta[:, None], mid]))
    n = len(tri)
    m = [len(p) + who[k * n:(k + 1) * n] for k in range(3)]  # on the edges 01, 12, 20
    tri = np.concatenate([np.stack(k, 1) for k in ((tri[:, 0], m[0], m[2]), (m[0], tri[:, 1], m[1]), (m[2], m[1], tri[:, 2]), (m[0], m[1], m[2]))])
    return (res[0], tri, *res[1:])


def hollow(p, tri, n, times=1):
    """How much lower a point lies than its neighbours, in cm, over so many rounds."""
    q = p
    for _ in range(times):
        s, c = np.zeros_like(p), np.zeros(len(p))
        for i, j in ((0, 1), (1, 2), (2, 0)):
            for a, b in ((i, j), (j, i)):
                for k in range(3):
                    s[:, k] += np.bincount(tri[:, a], q[tri[:, b], k], len(p))
                c += np.bincount(tri[:, a], minlength=len(p))
        q = s / c[:, None]
    return ((q - p) * n).sum(1)


def glove(hand, posed, fine=2):
    """(points, triangles, uv, weights over ARM) of the posed hand in leather: creased where it bends, sewn along the fingers and with three rows of
    stitches on its back. uv: (x, z), (hollow, y), (worn, 0) of the hand at rest, for the grain. fine: how often the net of the hand is divided."""
    p, tri, w, rest = finer(hand.moved(posed), hand.tri, hand.w, hand.pos)
    for _ in range(fine - 1):
        p, tri, w, rest = finer(p, tri, w, rest)
    n = sl.normals(p, tri)
    if np.einsum('ij,ij->', p[tri[:, 0]] - p.mean(0), np.cross(p[tri[:, 1]] - p.mean(0), p[tri[:, 2]] - p.mean(0))) < 0:
        tri, n = tri[:, ::-1], -n
    q = (rest - hand.wrist) @ hand.axes
    x, y, z = q.T  # to the knuckles, to the thumb, out of the palm
    wild = noise(x / 1.1, y / 1.1, z / 1.1)
    up = .20 + .06 * noise(x / 2.3, y / 2.3, z / 2.3) + .025 * wild
    for f in FINGERS + ('thumb',):
        c = 4 + 3 * (FINGERS + ('thumb',)).index(f)
        mine = step(.35, .75, w[:, c:c + 3].sum(1))
        ends = hand.joints[f] + [hand.joints[f][2] + unit(hand.joints[f][2] - hand.joints[f][1]) * 2.4]
        for k in range(3):
            d = unit(ends[k + 1] - ends[k])
            s = (rest - ends[k]) @ d + .10 * wild
            across = (rest - ends[k]) @ np.cross(d, hand.bend[f])
            here = mine if k else step(.15, .6, w[:, c:c + 3].sum(1))
            for off, deep in ((0., .10), (-.34, .06), (.33, .055)) if k else ((.1, .05),):
                up = up - here * deep * np.exp(-((s - off - .12 * across) / .085) ** 2) * (np.linalg.norm(rest - ends[k], axis=1) < 1.7)
            on = here * step(-.2, .2, s) * step(np.linalg.norm(ends[k + 1] - ends[k]) + .2, np.linalg.norm(ends[k + 1] - ends[k]) - .2, s)
            if f != 'thumb' or k:
                up = up + on * (.05 * np.exp(-((np.abs(across) - .02) / .16) ** 2) - .10 * np.exp(-(across / .05) ** 2))  # the seams along both sides
    # Three rows of stitches from between the knuckles towards the wrist
    back = step(-.2, -.9, z) * step(.45, .8, w[:, 3])
    for a, b in zip(FINGERS, FINGERS[1:]):
        top = (((hand.joints[a][0] + hand.joints[b][0]) / 2 - hand.wrist) @ hand.axes)[:2] - (1.2, 0)
        end = top * (.42, .62)
        d = (end - top) / np.linalg.norm(end - top)
        s, off = (q[:, :2] - top) @ d, (q[:, :2] - top) @ np.array((-d[1], d[0]))
        on = back * step(-.2, .2, s) * step(np.linalg.norm(end - top) + .2, np.linalg.norm(end - top) - .2, s)
        up = up + on * (.09 * np.exp(-(off / .10) ** 2) * (.65 + .35 * np.cos(s * 2 * np.pi / .42)) - .05 * np.exp(-((np.abs(off) - .24) / .08) ** 2))
    # Folds round the wrist
    up = up + .06 * step(1.6, -1., x) * np.sin(x * 4.4 + 1.6 * noise(x / 3., y / 1.8, z / 1.8) + .8 * y)
    p = p + n * up[:, None]
    n = sl.normals(p, tri)
    near, wide = hollow(p, tri, n, 2), hollow(p, tri, n, 14)
    worn = np.clip(-wide * 7. - .15, 0, 1) * step(-3., 2., x)
    return p, tri, np.stack([rest[:, 0] / 100, rest[:, 2] / 100, np.clip(near * 42 + wide * 3., 0, 1), rest[:, 1] / 100, worn, 0 * worn], 1), w


# ---------------------------------------------------------------- the arm
def arm(hand, shoulder, wrist):
    """Where the elbow is: under the line from shoulder to wrist and a little out."""
    upper, lower = np.linalg.norm(hand.elbow - hand.shoulder), np.linalg.norm(hand.wrist - hand.elbow)
    way = wrist - shoulder
    far = min(np.linalg.norm(way), .995 * (upper + lower))
    way = unit(way)
    along = (upper ** 2 - lower ** 2 + far ** 2) / (2 * far)
    off = np.array((-.1, .42, -1.))
    off = unit(off - off @ way * way)
    return shoulder + along * way + np.sqrt(max(upper ** 2 - along ** 2, 0)) * off


def axes_of(yaw, pitch, roll):
    """Where the hand's own axes point: ahead, turned to the left by yaw and up by pitch; with roll 0 the palm looks to the left, with 90 down."""
    y, t, o = np.radians((yaw, pitch, roll))
    ahead = np.array((np.cos(t) * np.cos(y), -np.cos(t) * np.sin(y), np.sin(t)))
    side = unit(np.array((0., 0, 1)) - ahead[2] * ahead)
    out = np.array((-np.sin(y), -np.cos(y), 0.))
    out = unit(out - out @ ahead * ahead)
    return np.stack([ahead, side * np.cos(o) + out * np.sin(o) * 1., out * np.cos(o) - side * np.sin(o)], 1)


class Reach:
    HOLDS = (16., -14., -10.)  # yaw, pitch, roll of the hand on the spike, which leans away from the visitor

    def __init__(self):
        self.hand, self.spike = Hand(), Spike()
        h = self.hand
        print('arm %.1f + %.1f cm; the spike is %.1f cm thick at %s and leans to %s; axes %.2f %.2f' % (
            np.linalg.norm(h.elbow - h.shoulder), np.linalg.norm(h.wrist - h.elbow), 2 * self.spike.wide, np.round(self.spike.at, 1), np.round(self.spike.up, 2),
            np.linalg.det(h.axes), np.linalg.det(axes_of(*self.HOLDS))))
        self.shoulder = h.shoulder + (4.5, -.6, -1.)  # it comes forward with the arm
        axes = axes_of(*self.HOLDS)
        fore = axes[:, 0]
        self.wrist, self.angles = grasp(h, self.spike, axes, fore)  # what lies behind the wrist does not touch the spike
        self.elbow = arm(h, self.shoulder, self.wrist)
        fore = unit(self.wrist - self.elbow)
        far = np.linalg.norm(self.wrist - self.shoulder) / (np.linalg.norm(h.elbow - h.shoulder) + np.linalg.norm(h.wrist - h.elbow))
        print('wrist %s, elbow %s; the arm is stretched to %.0f %%, the wrist bent by %.0f degrees' % (np.round(self.wrist, 1), np.round(self.elbow, 1), 100 * far, np.degrees(np.arccos(np.clip(axes[:, 0] @ fore, -1, 1)))))
        self.end = self.at(FRAMES)

    def at(self, f):
        """(turns, places) of ARM in frame f of the clip, from where the figure of the engine is at rest."""
        h = self.hand
        near = step(-26., MEETS, f)
        back = 1 - near
        wrist = self.wrist + back * np.array((-19., 9., -8.)) + np.sin(np.pi * near) * np.array((-1.5, 2.6, 1.2))
        yaw, pitch, roll = self.HOLDS
        axes = axes_of(yaw - 14 * back, pitch - 16 * back, roll + 42 * back)
        elbow = arm(h, self.shoulder - back * np.array((3., 0, 0)), wrist)
        angles = {}
        tight = step(74., 96., f) * (1 + .5 * np.sin(f * 1.9) * step(80., 100., f))  # when it blazes up the hand clings to it
        for n, g in enumerate(('thumb',) + FINGERS):
            shut = step(MEETS - 9 + (3 * n if n else 9), MEETS + 13 + (3 * n if n else 9), f)
            to = np.array(self.angles[g])
            if g == 'thumb':
                angles[g] = to * shut + np.array(self.angles['open']) * (1 - shut)
            else:
                loose = np.radians(np.array((-16., 7., 5.)) + (0, 2 * n, n))
                angles[g] = loose * (1 - shut) + to * shut + np.radians((0, .5, .9)) * tight
        turn, place = h.pose(wrist, axes, unit(wrist - elbow), angles)
        first = [r.bend(h.elbow - h.shoulder, elbow - (self.shoulder - back * np.array((3., 0, 0)))), r.bend(h.wrist - h.elbow, wrist - elbow)]
        return np.concatenate([first, turn]), np.concatenate([[self.shoulder - back * np.array((3., 0, 0)), elbow], place])

    def clip(self):
        """(turns, places) of ARM in every frame, turned from the last one, in the axes of visitor_rig.py."""
        rows = [self.at(f) for f in range(FRAMES + 1)]
        turn, place = np.array([k[0] for k in rows]), np.array([k[1] for k in rows])
        turn = turn @ self.end[0].transpose(0, 2, 1)
        return TO_RIG @ turn @ TO_RIG.T, place @ TO_RIG.T


# ---------------------------------------------------------------- pictures
def seen(things, eye, to, focal=42., wide=960):
    """things: (points, triangles, colour or one for every point); a picture through a lens, by points strewn over the triangles."""
    eye, to = np.array(eye, float), np.array(to, float)
    ahead = unit(to - eye)
    right = unit(np.cross((0, 0, 1.), ahead))
    up = np.cross(ahead, right)
    high = wide * 9 // 16
    img, deep = np.full((high, wide, 3), (40, 38, 70), 'u1'), np.full((high, wide), 1e9)
    lamp, lamp2 = unit(np.array((-75., 101, 77))), unit(np.array((60., 20, 25)))
    rng = np.random.default_rng(1)
    for p, tri, paint in things:
        n = sl.normals(p, tri)
        paint = np.broadcast_to(np.asarray(paint, float), (len(p), 3))
        c = p[tri]
        front = ((c.mean(1) - eye) @ ahead)
        half = 18 / focal * np.maximum(front, 1) + 4
        good = (front > 3) & (np.abs((c.mean(1) - eye) @ right) < half) & (np.abs((c.mean(1) - eye) @ up) < half * 9 / 16 + 2)
        tri, c, front = tri[good], c[good], front[good]
        px = wide * focal / 36 / front
        area = np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1) / 2 * px * px
        count = np.minimum(np.ceil(area * 1.6 + .4), 2000).astype(int)
        who = np.repeat(np.arange(len(tri)), count)
        a = rng.random((len(who), 2))
        a = np.where(a.sum(1, keepdims=True) > 1, 1 - a, a)
        b = np.column_stack([1 - a.sum(1), a])[..., None]
        v, m, col = ((k[tri[who]] * b).sum(1) for k in (p, n, paint))
        m = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        m = np.where((m * (eye - v)).sum(1, keepdims=True) < 0, -m, m)
        z = (v - eye) @ ahead
        x, y = ((v - eye) @ right / z * focal / 36 * wide + wide / 2).astype(int), (high / 2 - (v - eye) @ up / z * focal / 36 * wide).astype(int)
        ok = (x >= 0) & (x < wide) & (y >= 0) & (y < high)
        x, y, z = x[ok], y[ok], z[ok]
        light = .16 + .80 * np.clip(m[ok] @ lamp, 0, 1) + .40 * np.clip(m[ok] @ lamp2, 0, 1)
        shade = np.clip(col[ok] * light[:, None], 0, 255)
        order = np.argsort(-z)
        x, y, z, shade = x[order], y[order], z[order], shade[order]
        closer = z < deep[y, x]
        img[y[closer], x[closer]], deep[y[closer], x[closer]] = shade[closer], z[closer]
    return img


def film(x, y, z):
    """A place given as in touch(), from the middle of the head, in the axes used here."""
    return np.array((x - STANDS[0], y - STANDS[1], z))


VIEWS = [((36, 38, 150), (-16, -32, 119), 38.), ((24, 24, 143), (-15, -31, 118), 38.), ((-50, -95, 140), (-14, -30, 116), 42.), ((-64, 48, 130), (-14, -30, 116), 42.),
         ((-325, 185, 70), (-10, -15, 118), 26.), ((-150, 90, 130), (-34, -34, 118), 40.)]


def main():
    look = sys.argv[1:] == ['look']
    me = Reach()
    turn, place = me.end
    p, tri, uv, w = glove(me.hand, (turn[2:], place[2:]))
    g = me.spike.gap(p)
    print('glove: %d triangles; %.1f %% of it lies in the spike, up to %.2f cm deep' % (len(tri), 100 * (g < -.05).mean(), -g.min()))
    for part, cols in dict(palm=[3], **{f: [4 + 3 * n + k for k in range(3)] for n, f in enumerate(FINGERS + ('thumb',))}).items():
        who = np.flatnonzero(me.hand.w[:, cols].sum(1) > .6)[::3]
        worst = min((me.spike.gap(me.hand.moved((lambda k: (k[0][2:], k[1][2:]))(me.at(f)), who)).min(), f) for f in range(0, 100, 5))
        print('on its way: %s at worst %.2f cm off the spike, in frame %d' % (part, *worst))
    shade = np.clip(.35 + 1.3 * uv[:, 4:5] - .5 * uv[:, 2:3], .08, 1.4) * np.array((150., 92, 58)) + 18
    horn = (me.spike.all, me.spike.tri, (74., 84, 92))
    things = [horn, (p, tri, shade)]
    if look:
        s, e, wr = place[0], place[1], place[2]
        t = np.linspace(0, 1, 30)
        for a, b, wide in ((s, e, 5.), (e, wr, 4.)):
            q, qt, _ = vr.tube(a + (b - a) * t[:, None], wide, wide, np.array((0., 1, .2)), 0)
            things.append((q, qt, (150., 60, 50)))
    else:
        who = vr.Walker()
        rest = np.vstack([who.rest_p[[who.bones.index(n) for n in vr.BODY]], vr.NET[1:].reshape(-1, 3)])
        lp, lt, lw = who.legs()
        cp, ct, cw, cuv = vr.cloak((place[0], place[1], place[2]), .85)
        joints = vr.JOINTS + ARM
        none = np.zeros((len(lp), len(ARM)))
        parts = [('Cloak', cp, ct, cuv, np.hstack([cw, np.zeros((len(cp), len(ARM) - 2))])),
                 ('Legs', lp, lt, np.stack([lp[:, 0] / 100, lp[:, 2] / 100], 1), np.hstack([lw, np.zeros((len(lw), len(vr.JOINTS) - len(vr.BODY))), none])),
                 ('Glove', p @ TO_RIG.T, tri[:, ::-1], uv, np.hstack([np.zeros((len(p), len(vr.JOINTS))), w]))]
        t = np.arange(-vr.WARM, FRAMES + 1) / vr.FPS
        turns, places = who.pose('Stand', t)
        net = vr.swing(turns, places, rest, np.zeros(len(t)))
        at, ap = me.clip()
        turns = np.concatenate([turns, np.tile(np.eye(3), (len(t), len(vr.JOINTS) - len(vr.BODY), 1, 1))], 1)[vr.WARM:]
        places = np.concatenate([places, net], 1)[vr.WARM:]
        vr.glb(os.path.join(vr.HOME, 'SK_VisitorReach.glb'), parts, np.vstack([rest, me.end[1] @ TO_RIG.T]), {'Reach': (np.concatenate([turns, at], 1), np.concatenate([places, ap], 1))}, joints)
        inside = np.linalg.norm(me.spike.all[:, None, :2] - (0, 0), axis=-1)[:, 0]
        near = me.spike.all[(inside < 34) & (me.spike.all[:, 2] < 100)]
        print('%d points of the remains lie closer than 34 cm to the visitor; the closest at %.0f cm' % (len(near), inside[me.spike.all[:, 2] < 100].min()))
        things += [(cp @ TO_RIG, ct, (150., 48, 40)), (lp @ TO_RIG, lt, (60., 52, 44))]
    pics = [seen(things, film(*eye), film(*to), focal) for eye, to, focal in VIEWS]
    sl.save(os.path.join(vr.OUT, 'reach.png'), np.vstack([sl.side_by_side(pics[k:k + 2]) for k in range(0, len(pics), 2)]))
    if look:
        steps = []
        for f in (0, 18, 30, 40, 50, 64):
            tu, pl = me.at(f)
            steps.append(seen([horn, (me.hand.moved((tu[2:], pl[2:])), me.hand.tri, (170., 110, 74))], film(*VIEWS[1][0]), film(*VIEWS[1][1]), 38., 640))
        sl.save(os.path.join(vr.OUT, 'reach_steps.png'), np.vstack([sl.side_by_side(steps[:3]), sl.side_by_side(steps[3:])]))


if __name__ == '__main__':
    main()
