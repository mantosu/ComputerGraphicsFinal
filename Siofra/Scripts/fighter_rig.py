"""The visitor with the sword drawn: the same cloak, open in front, with sleeves, gloves and a blade, and everything they can do with it (fight_moves.VISITOR).

python -E -X utf8 fighter_rig.py              writes SourceAssets/Visitor/SK_Fighter.glb and the numbers of its moves (fight_kit.py)
python -E -X utf8 fighter_rig.py look Slash1  only draws clips into Saved/Visitor/fighter_<clip>.png, no file

Axes as in visitor_rig.py: cm, x to the visitor's left, y to their back, z up.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import cleaver_mesh as cleaver  # noqa: E402
import fight_kit as kit  # noqa: E402
import fight_mocap as fc  # noqa: E402
import fight_moves as fm  # noqa: E402
import reach_rig as rr  # noqa: E402
import stag_look as sl  # noqa: E402
import visitor_rig as vr  # noqa: E402

FPS, step, unit, noise = br.FPS, br.step, br.unit, vr.noise
CLOTH = vr.JOINTS[len(vr.BODY):]
JOINTS = kit.BONES + CLOTH + ('blade_root', 'blade_tip')
BLADE, BEGINS = 94., 7.5      # how long it is, and how far before the middle of the fist it begins
PAINTS = dict(Cloak=(168., 74, 62), Legs=(120., 112, 104), Glove=(130., 92, 62), Blade=(214., 222, 235), Cleaver=(70., 150, 175))


# ---------------------------------------------------------------- the fists
class Rod:
    """What a hand closes round, for reach_rig.grasp()."""

    def __init__(self, at, up, wide):
        self.at, self.up, self.wide = at, up, wide
        self.p = at + np.linspace(-14, 14, 29)[:, None] * up

    def gap(self, v):
        q = v - self.at
        return np.linalg.norm(q - (q @ self.up)[:, None] * self.up, axis=1) - self.wide


def fists(body, wide=1.45):
    """{side: (points, triangles, uv, weights over JOINTS)}: gloves closed round a hilt, the hands of the body at rest. Sets where the hilt lies in them (body.grip)."""
    h = rr.Hand()
    d, _ = kit.held_axes(h.axes)
    rod = Rod(h.wrist + h.axes @ np.array((h.long * .8, 0, 3.)), d, wide)
    fore = unit(h.wrist - h.elbow)
    wrist, angles = rr.grasp(h, rod, h.axes, fore, 500)
    lies = h.axes.T @ (rod.at - wrist)
    p, tri, uv, w = rr.glove(h, h.pose(h.wrist, h.axes, fore, angles), 1)
    res = {}
    for s, sign in (('r', 1.), ('l', -1.)):
        q = (p - h.wrist) * (1, sign, 1) @ rr.TO_RIG.T + body.rest_p[body.i['hand_' + s]]
        weights = np.zeros((len(q), len(JOINTS)))
        cuff = np.clip(w[:, 2], 0, 1)
        weights[:, JOINTS.index('lowerarm_' + s)] = cuff
        weights[:, JOINTS.index('hand_' + s)] = 1 - cuff
        res[s] = q, tri if sign > 0 else tri[:, ::-1], uv, weights
        axes = np.stack([rr.TO_RIG @ (h.axes[:, k] * (1, sign, 1)) for k in range(3)], 1)
        body.hands[s] = axes
        body.grip[s] = axes @ lies
    return res


# ---------------------------------------------------------------- body and arms
def spread(body, share):
    """Weights over the bones of body_rig.py as weights over JOINTS; the parts of the spine belong partly to the hips, partly to the chest."""
    w = np.zeros((len(share), len(JOINTS)))
    for i, n in enumerate(body.bones):
        if n in JOINTS:
            w[:, JOINTS.index(n)] += share[:, i]
        elif n.startswith('spine_0'):
            up = int(n[-1]) / 5
            w[:, JOINTS.index('spine_05')] += share[:, i] * up
            w[:, JOINTS.index('pelvis')] += share[:, i] * (1 - up)
        else:
            w[:, JOINTS.index('spine_05')] += share[:, i]
    return w


def clothes(body):
    """(points, triangles, uv, weights): a quilted coat with sleeves over chest and arms."""
    share = body.share()
    arms = sum(share[:, body.i[n]] for n in kit.ARMS if not n.startswith(('hand', 'clav')))
    away = share[:, body.i['head']] + share[:, body.i['neck_02']] + share[:, body.i['hand_l']] + share[:, body.i['hand_r']] * 1.
    z = body.pos[:, 2]
    keep = ((away < .55) & ((z > 88) | (arms > .3)) & (z < 150))[body.tri].all(1)
    used, tri = np.unique(body.tri[keep], return_inverse=True)
    p, w = body.pos[used], spread(body, share[used])
    _, one, who = np.unique(np.round(p, 3), axis=0, return_index=True, return_inverse=True)
    p, w, tri = p[one], w[one], who.reshape(-1)[tri].reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 2] != tri[:, 0])]
    p, tri, w = rr.finer(p, tri, w)
    n = sl.normals(p, tri)
    if np.einsum('ij,ij->', p[tri[:, 0]] - p.mean(0), np.cross(p[tri[:, 1]] - p.mean(0), p[tri[:, 2]] - p.mean(0))) < 0:
        tri, n = tri[:, ::-1], -n
    x, y, z = p.T
    on = w[:, [JOINTS.index(k) for k in ('upperarm_l', 'lowerarm_l', 'upperarm_r', 'lowerarm_r')]].sum(1)
    coat = 1.7 + .5 * noise(x / 8, y / 8, z / 14) + .38 * np.abs(np.sin(np.arctan2(x, -y) * 13)) + 2.4 * step(104, 90, z)     # quilted, wider below the belt
    sleeve = np.zeros(len(p))
    for s in 'lr':
        a, b, c = (body.rest_p[body.i[k + s]] for k in ('upperarm_', 'lowerarm_', 'hand_'))
        far = (p - a) @ unit(c - a) / np.linalg.norm(c - a)
        wild = noise(x / 6, y / 6, z / 6 + 7)
        bend = np.exp(-((far - .5) / .16) ** 2)
        sleeve = np.where(x * (1 if s == 'l' else -1) > 0, .75 + .35 * wild + (.10 + .26 * bend) * np.sin(far * 74 + 5. * wild + y * .35 + z * .2) + .5 * np.exp(-((far - .60) / .05) ** 2), sleeve)
    fat = coat * (1 - on) + sleeve * on
    return p + n * fat[:, None], tri, np.stack([x / 100 + .3 * y / 100, z / 100], 1), w


def harness(body):
    """Bracers with their straps and the belt, of the materials of tube()."""
    res, bones = [], []
    for s, sign in (('l', 1.), ('r', -1.)):
        e, h = body.rest_p[body.i['lowerarm_' + s]], body.rest_p[body.i['hand_' + s]]
        d = h - e
        across = body.hands[s][:, 1]
        u = np.linspace(.36, .93, 34)
        wide = 5.3 - 2.3 * (u - .36) / .57 + .16 * np.sin(u * 60)
        rim = .35 * np.exp(-((u - .36) / .012) ** 2) + .3 * np.exp(-((u - .93) / .012) ** 2)
        inner = np.array([(.93, .72), (.90, .7)])
        way = np.concatenate([e + u[:, None] * d, e + inner[:, :1] * d])
        w_ = np.concatenate([wide + rim, wide[-1] * inner[:, 1]])
        res.append(vr.tube(way, w_, w_ * .88, across, 0, 26, 2.1))
        for k in (.45, .60, .76):
            r_ = np.interp(k, u, wide) + .34
            v = k + np.array((-.022, -.021, 0, .021, .022))
            res.append(vr.tube(e + v[:, None] * d, r_ * np.array((.9, 1, 1.03, 1, .9)), .88 * r_ * np.array((.9, 1, 1.03, 1, .9)), across, 2, 26, 2.1))
        plate = np.array((.40, .405, .47, .60, .74, .80, .805))      # bronze along the outside
        out = unit(np.cross(unit(d), across))
        if out @ np.array((sign, .0, .0)) < 0:
            out = -out
        res.append(vr.tube(e + plate[:, None] * d + out * (np.interp(plate, u, wide) * .82)[:, None], np.array((.1, 1.5, 2.2, 2.4, 1.9, 1.1, .1)), np.array((.1, .5, .7, .75, .6, .5, .1)), across, 1, 20, 3.))
        bones += ['lowerarm_' + s] * 5
    a = np.linspace(0, 2 * np.pi, 61)
    for z, big, wide, kind in ((101.5, 1., 2.3, 0), (103.4, 1.03, .35, 1), (99.6, 1.03, .35, 1)):
        ring = np.stack([18.4 * big * np.sin(a), -13.6 * big * np.cos(a) + 1., z + 1.2 * np.cos(a)], 1)
        res.append(vr.tube(ring, np.full(61, .55), np.full(61, wide), np.array((.01, .02, 0.)) + unit(np.array((.3, .2, 0.))), kind, 10))
        bones.append('pelvis')
    res.append(vr.tube(np.array([(0, -12.5, 102.6), (0, -14.4, 102.7), (0, -15.4, 102.7), (0, -15.5, 102.7)]), np.array((3.4, 3.6, 3., .1)), np.array((3.1, 3.3, 2.7, .1)), np.array((1., 0, 0)), 1, 24, 3.))
    bones.append('pelvis')
    w = np.zeros((sum(len(k[0]) for k in res), len(JOINTS)))
    first = np.cumsum([0] + [len(k[0]) for k in res])
    for (a_, b_), n in zip(zip(first, first[1:]), bones):
        w[a_:b_, JOINTS.index(n)] = 1
    return np.vstack([k[0] for k in res]), np.vstack([k[1] + i for k, i in zip(res, first)]), np.vstack([k[2] for k in res]), w


# ---------------------------------------------------------------- the sword
def blade(top, d, e, long=BLADE, wide=2.55, thick=.46):
    """(points, triangles, uv) of a straight blade with a fuller. uv: across from -1 to 1, and along from 0 to 1."""
    s = np.concatenate([np.linspace(-1.5, long - 16, 60), np.linspace(long - 15, long, 26)])
    w = (wide - .85 * s / long) * np.where(s > long - 15, np.sqrt(np.clip(1 - np.clip((s - long + 15) / 15, 0, 1) ** 2.2, 0, 1)), 1)
    t = thick * (1 - .45 * s / long) * np.where(s > long - 12, np.clip((long - s) / 12, 0, 1) ** .6, 1)
    deep = np.clip((long * .72 - s) / 6, 0, 1)
    across = np.array((-1., -.62, -.34, -.22, 0., .22, .34, .62, 1.))
    high = np.array((0., .82, 1., .42, .34, .42, 1., .82, 0.))
    plain = np.array((0., .55, .84, .92, 1., .92, .84, .55, 0.))
    h = plain + deep[:, None] * (high - plain)
    f = np.cross(d, e)
    pts, uv, tri = [], [], []
    n = len(across)
    for side in (1., -1.):
        p = top + s[:, None, None] * d + (w[:, None] * across)[..., None] * e + side * (t[:, None] * h)[..., None] * f
        a = (np.arange(len(s) - 1)[:, None] * n + np.arange(n - 1)).ravel() + len(pts) * len(s) * n
        q = np.vstack([np.stack([a, a + n, a + n + 1], 1), np.stack([a, a + n + 1, a + 1], 1)])
        c = p.reshape(-1, 3)[(q - len(pts) * len(s) * n)[:, :]]
        if ((np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])) @ f * side).sum() < 0:
            q = q[:, ::-1]
        pts.append(p.reshape(-1, 3))
        uv.append(np.stack(np.broadcast_arrays(across[None], np.clip(s / long, 0, 1)[:, None]), -1).reshape(-1, 2))
        tri.append(q)
    return np.vstack(pts), np.vstack(tri), np.vstack(uv)


def armed(body):
    """The sword in the right hand at rest: hilt (materials of tube()), blade, and the places of its two bones."""
    d, e = kit.held_axes(body.hands['r'])
    top = body.rest_p[body.i['hand_r']] + body.grip['r'] + BEGINS * d
    hilt = vr.grip(top, d, np.cross(d, e), e, 10.)
    first = np.cumsum([0] + [len(k[0]) for k in hilt])
    hilt = np.vstack([k[0] for k in hilt]), np.vstack([k[1] + i for k, i in zip(hilt, first)]), np.vstack([k[2] for k in hilt])
    return hilt, blade(top, d, e), np.stack([top + 4 * d, top + BLADE * d])


def only(p, joint):
    w = np.zeros((len(p), len(JOINTS)))
    w[:, JOINTS.index(joint)] = 1
    return w


def figure(body):
    """(parts for visitor_rig.glb(), where the bones are at rest)"""
    who = vr.Walker()
    gloves = fists(body)
    hilt, steel, ends = armed(body)
    d, e = kit.held_axes(body.hands['r'])
    top = body.rest_p[body.i['hand_r']] + body.grip['r'] + BEGINS * d
    stone = cleaver.merged([cleaver.blade(top, d, e), cleaver.collar(top, d, e)])
    rest = np.vstack([body.rest_p[[body.i[n] for n in kit.BONES]], vr.NET[1:].reshape(-1, 3), ends])
    old = [JOINTS.index(n) for n in vr.JOINTS]
    cp, ct, cw, cuv = vr.cloak(drawn_=True)
    w = np.zeros((len(cp), len(JOINTS)))
    w[:, old] = cw
    # Over the shoulders the cloth goes with the arms, or they would come through it
    x, _, z = cp.T
    own = (cuv[:, 0] < 5) * step(86, 128, z) * step(154, 142, z)
    for s, sign in (('l', 1.), ('r', -1.)):
        on = .72 * own * step(7, 25, sign * x)
        w *= 1 - on[:, None]
        w[:, JOINTS.index('upperarm_' + s)] += on
    hp, ht, huv, hw = harness(body)
    cloak = [(cp, ct, cuv, w), (hp, ht, huv, hw), (*hilt, only(hilt[0], 'hand_r'))]
    lp, lt, lw = who.legs()
    w = np.zeros((len(lp), len(JOINTS)))
    w[:, [JOINTS.index(n) for n in vr.BODY]] = lw
    dark = [(lp, lt, np.stack([lp[:, 0] / 100, lp[:, 2] / 100], 1), w), clothes(body)]
    belt = hw[:, JOINTS.index('pelvis')] > 0
    hp[belt, 1] -= 7. * step(1, 9, hp[belt, 1])                          # the belt too, and then some
    for q, *_ in dark:                                                   # what always lies under the cloak at the back lies a little deeper, or it comes through when they bend
        q[:, 1] -= 5.5 * step(1, 9, q[:, 1]) * step(70, 88, q[:, 2]) * step(142, 126, q[:, 2]) * step(21, 15, np.abs(q[:, 0]))
        q[:, 2] -= 3.2 * step(131, 140, q[:, 2]) * step(27, 21, np.abs(q[:, 0]))
        for s, sign in (('l', 1.), ('r', -1.)):                         # and the round of the shoulder, or the cloak would need pads to cover it
            a, e = (body.rest_p[body.i[k + s]] for k in ('upperarm_', 'lowerarm_'))
            t = (q - a) @ (e - a) / ((e - a) @ (e - a))
            out = q - a - t[:, None] * (e - a)
            q -= out * (.26 * step(.62, .22, t) * step(-.5, -.1, t) * step(12, 17, sign * q[:, 0]) * step(100, 108, q[:, 2]))[:, None]

    def one(name, things):
        first = np.cumsum([0] + [len(k[0]) for k in things])
        return name, np.vstack([k[0] for k in things]), np.vstack([k[1] + i for k, i in zip(things, first)]), np.vstack([k[2] for k in things]), np.vstack([k[3] for k in things])
    return [one('Cloak', cloak), one('Legs', dark), one('Glove', [gloves['r'], gloves['l']]), one('Blade', [(*steel, only(steel[0], 'hand_r'))]),
            one('Cleaver', [(*stone, only(stone[0], 'hand_r'))])], rest, who             # both are always in the hand; ASiofraVisitor::Wield() shows one of them


# ---------------------------------------------------------------- clips
def clip(body, rest, p, net):
    """(turns, places) over JOINTS."""
    ids = [body.i[n] for n in kit.BONES]
    n = len(p)
    turn = np.concatenate([p.turn[:, ids], np.tile(np.eye(3), (n, len(CLOTH) + 2, 1, 1))], 1)
    hand = p.of('hand_r')
    ends = np.stack([p.at('hand_r') + hand @ (rest[k] - body.rest_p[body.i['hand_r']]) for k in (-2, -1)], 1)
    turn[:, -2:] = hand[:, None]
    return turn, np.concatenate([p.place[:, ids], net, ends], 1)


def loop(body, p, pace, rounds):
    """The cloth of a pose that goes round: it swings itself in, then the end is led over into the beginning."""
    n = len(p) - 1
    k = np.concatenate([np.tile(np.arange(n), rounds), [0]])
    q = br.Pose(body, p.turn[k], p.place[k], np.stack([0. * k, -pace * np.arange(len(k)) / FPS, 0. * k], 1) if np.isscalar(pace) else np.arange(len(k))[:, None] / FPS * pace)
    net = kit.drape(body, q)
    last, earlier = net[-n - 1:], net[-2 * n - 1:-n]
    w = step(n * .5, n, np.arange(n + 1.))[:, None, None]
    return last * (1 - w) + earlier * w


def gaits(body, mover, who):
    """{name: (pose, way it goes a second (3,))}, {name: (pace, round)}"""
    res, told = {}, {}

    def armed_(p, u, **c):
        """The arms of a gait: every channel a number or something that swings with the steps."""
        n = len(p)
        full = {}
        for k in ('hand', 'left', 'blade', 'blade_l', 'grip'):
            v = c.get(k, mover.ready[k])
            full[k] = np.stack([np.broadcast_to(np.asarray(a, float), (n,)) for a in v], 1)
        mover.hold(p, full, np.arange(n) / FPS, np.zeros(n))
        return p

    def carried(p, blade, sway=.25, wide=5., low=0.):
        """The arms swing as they did when the clip was recorded; only the sword is told where to point: degrees to the left and up. sway: how much it goes along with the forearm.
        wide, low: cm the right hand is held further out and further down, for the cloak and the length of the blade."""
        n = len(p)
        fore = unit(p.at('hand_r') - p.at('lowerarm_r'))
        mean = unit(fore[:-1].mean(0))
        d = unit(np.repeat(fm.towards(*blade)[None], n, 0) + sway * (fore - mean))
        t = np.arange(n) / FPS
        goal = p.at('hand_r') + np.array((-wide, 0., -low))
        elbow = p.at('lowerarm_r') - (p.at('upperarm_r') + goal) / 2
        p.limb('r', 'arm', goal, elbow)
        p.limb('l', 'arm', p.at('hand_l') + np.array((.6 * wide, 0., 0.)), p.at('lowerarm_l') - (p.at('upperarm_l') + p.at('hand_l')) / 2)
        turn, _ = mover.fist(p, 'r', d, t)
        p.turn[:, body.i['hand_r']] = turn
        p.turn[-1], p.place[-1] = p.turn[0], p.place[0]
        return p
    n = len(body.clips['Stand']) - 1
    p, _ = mover.frames('_stand', np.arange(n + 1) / FPS)
    p.turn[-1], p.place[-1], p.gone[:] = p.turn[0], p.place[0], 0
    res['Idle'] = p, np.zeros(3)
    k = round(who.round('Stroll') * FPS)
    u = np.arange(k + 1) / k
    s = np.cos(2 * np.pi * u)
    p = kit.seat(body, *who.loop('Stroll', u * who.round('Stroll')))
    res['Walk'] = armed_(p, u, hand=(-16, -84 + 5 * s, .95), blade=(-14, -36 + 2 * s), left=(12, -92 - 15 * s, .94)), np.array((0, -vr.LOOPS['Stroll'][1], 0))
    told['Walk'] = vr.LOOPS['Stroll'][1], 2 * vr.LOOPS['Stroll'][0]
    for name, source, arms in (
            ('Quick', 'WalkFwd', dict(blade=(-12, -34), sway=.35)),
            ('Run', 'JogFwd', dict(blade=(-10, -22), sway=.30, wide=8., low=5.)),
            ('Back', 'WalkBwd', lambda s: dict(hand=(-22, -58 + 2 * s, .88), blade=(4, -24 + 2 * s))),
            ('Left', 'WalkLeft', lambda s: dict(hand=(-22, -58 + 2 * s, .88), blade=(8, -24 + 2 * s))),
            ('Right', 'WalkRight', lambda s: dict(hand=(-22, -58 + 2 * s, .88), blade=(8, -24 + 2 * s)))):
        p, way, seconds = kit.cycle(body, source)
        u = np.arange(len(p)) / (len(p) - 1)
        goes = body.clips[source].gone[-1]
        res[name] = carried(p, **arms) if isinstance(arms, dict) else armed_(p, u, **arms(np.cos(2 * np.pi * u))), goes / np.linalg.norm(goes) * way / seconds
        told[name] = way / seconds, way
    lib = fc.Library(body)                        # what was recorded from people takes the place of these
    p = lib.standing()                            # recorded with the sword held out at the height of the shoulder: nobody waits like that for long, so the arms hang
    u = np.arange(len(p)) / (len(p) - 1)
    s = np.sin(2 * np.pi * u)
    res['Idle'] = armed_(p, u, hand=(-17, -80 + 1.2 * s, .93), blade=(-12, -40 + 1.0 * s), left=(14, -86 - 1.2 * s, .93)), np.zeros(3)
    for name in fc.GAITS:
        p, way, seconds = lib.gait(name)
        res[name], told[name] = (p, np.array((0, -way / seconds, 0))), (way / seconds, way)
    return res, told


def deeds(body, mover):
    """{name: (pose, Move, pose of what comes before it or None, how it is rolled over, how tight the cloth is)}"""
    res = {}
    lib = fc.Library(body)
    for name, m in fm.VISITOR.items():
        if name in fc.TAKES:
            res[name] = (*lib.take(name), None, None, None)
            continue
        p, _ = mover.frames(name)
        p = fm.leap(p) if name == 'Jump' else p
        first = None
        if m.after:
            other, at = m.after
            first = mover.frames(other, np.arange(round(at * FPS)) / FPS)[0]
        res[name] = p, m, first, None, None
    for name in ('Roll', 'Death'):               # the cloak goes over with the body
        p, m = lib.take(name)
        a = p.of('pelvis') @ np.array((0., 0., 1.))
        lying = np.unwrap(np.arctan2(-a[:, 1], a[:, 2]))
        t = np.arange(len(p)) / FPS
        tight = step(.02, .14, t) * (1 - step(.5, .74, t)) if name == 'Roll' else np.zeros(len(p))
        res[name] = p, m, None, br.spin((1., 0, 0), lying - lying[0]), tight
    return res


def main(words):
    body = br.Body()
    parts, rest, who = figure(body)
    print('parts: ' + ', '.join('%s %d triangles' % (k[0], len(k[2])) for k in parts))
    mover = fm.Mover(body, fm.READY, dict(fm.VISITOR, _stand=fm.Move(60., loop=True)))
    look = words[1:] if words[:1] == ['look'] else None
    clips = {}
    goes, told = gaits(body, mover, who)
    for name, (p, way) in goes.items():
        if look is not None and name not in look:
            continue
        net = loop(body, p, way, 2 if name == 'Idle' else 5)
        clips[name] = clip(body, rest, p, net)
    ways = {}
    for name, (p, m, first, turned, tight) in deeds(body, mover).items():
        way = -p.gone[:, 1]
        ways[name] = m, way
        if look is not None and name not in look:
            continue
        q = kit.before(first if first is not None else p)
        if first is not None:
            q = kit.joined(q, p)
        more = len(q) - len(p)
        if turned is not None:
            turned, tight = np.concatenate([np.tile(np.eye(3), (more, 1, 1)), turned]), np.concatenate([np.zeros(more), tight])
        elif tight is not None:
            tight = np.concatenate([np.zeros(more), tight])
        clips[name] = clip(body, rest, p, kit.drape(body, q, turned, tight)[more:])
    if look is not None:
        for name, c in clips.items():
            kit.sheet(parts, JOINTS, rest, c, 'fighter_' + name, paints=PAINTS)
        return
    os.makedirs(kit.HOME, exist_ok=True)
    vr.glb(os.path.join(kit.HOME, 'SK_Fighter.glb'), parts, rest, clips, JOINTS)
    kit.note('Fighter', ways, told)


if __name__ == '__main__':
    main(sys.argv[1:])
