"""Those of the realm that river mud and roots have given a body: how each kind looks (foe_mesh.py), stands, goes and strikes.

python -E -X utf8 foe_rig.py [Drag Lamp ...]          writes SourceAssets/Foes/SK_<kind>.glb and the numbers of its moves (fight_kit.py)
python -E -X utf8 foe_rig.py look Drag Sweep Idle ... only draws: the kind standing (Saved/Visitor/foe_<kind>.png), and clips (foe_<kind>_<clip>.png)

Axes as in body_rig.py: cm, x to the figure's left, y to its back, z up. Moves are told by keys as in fight_moves.py; many are those of the visitor in another time.
"""
import copy
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import fight_kit as kit  # noqa: E402
import fight_moves as fm  # noqa: E402
import foe_mesh as fo  # noqa: E402
import foe_mocap as fg  # noqa: E402
import stag_look as sl  # noqa: E402
import visitor_rig as vr  # noqa: E402

FPS, step, unit, noise = br.FPS, br.step, br.unit, fo.noise
Move, V = fm.Move, fm.VISITOR
HOME = os.path.join(HERE, '..', 'SourceAssets', 'Foes')
X, Y, Z = np.eye(3)
PAINTS = dict(Mud=(150., 128, 104), Core=(120., 214, 255), Iron=(176., 150, 132), Stone=(170., 178, 190), Cloth=(104., 116, 128), Root=(150., 122, 92))
ENDS = ('blade_root', 'blade_tip', 'blade_root_l', 'blade_tip_l')


# ---------------------------------------------------------------- moves out of moves
def warp(m, to, way=1., after=None, drop=(), hits=None, **more):
    """The same in another time. to: ((second before, second now), ...); way: how much further it goes; hits: for every one (strength, push[, weapon])."""
    old, new = np.array(to, float).T
    f = lambda t: float(np.interp(t, old, new))  # noqa: E731
    r = copy.copy(m)
    r.long, r.free, r.chain, r.turn, r.hold = f(m.long), f(m.free), f(m.chain), f(m.turn), 0.
    r.safe = (0., 0.)
    r.hits = [(f(h[0]), f(h[1]), *h[2:]) for h in m.hits]
    if hits:
        r.hits = [(*h[:2], *k, *h[2 + len(k):]) for h, k in zip(r.hits, hits)]
    r.way = [(f(t), v * way) for t, v in m.way]
    r.steps = [(f(s[0]), f(s[1]), s[2], *([s[3]] if s[3] == 'home' else [s[3], s[4] * way, s[5]])) for s in m.steps]
    r.keys = {k: [(f(q[0]), *q[1:]) for q in v] for k, v in m.keys.items() if k not in drop}
    r.keys.update(more)
    r.after = after
    return r


def mirror(m, after=None):
    r = copy.copy(m)
    swap = dict(hand='left', left='hand', blade='blade_l', blade_l='blade')
    r.keys = {}
    for k, v in m.keys.items():
        flip = k in ('hand', 'left', 'blade', 'blade_l', 'hips', 'yaw', 'side', 'twist', 'tilt', 'look')
        r.keys[swap.get(k, k)] = [(q[0], -q[1], *q[2:]) if flip else q for q in v]
    r.steps = [(s[0], s[1], 'r' if s[2] == 'l' else 'l', *([s[3]] if s[3] == 'home' else [-s[3], s[4], s[5]])) for s in m.steps]
    r.hits = [(*h[:4], dict(r='l', l='r').get(h[4], h[4])) for h in m.hits]
    r.after = after
    return r


class Mud(fm.Mover):
    """More than fight_moves.Mover can do: channels that are functions of the time (what they add to standing ready), feet that go on and on (tread), and leaps (air)."""

    def channel(self, move, name, t):
        k = move.keys.get(name)
        if callable(k):
            return np.stack([np.broadcast_to(np.asarray(v, float), (len(t),)) for v in k(t)], 1) + np.array(self.ready[name], float)
        return super().channel(move, name, t)

    def feet(self, move, t):
        tread = getattr(move, 'tread', None)
        if not tread:
            return super().feet(move, t)
        res, up = {}, {}
        for s in 'lr':
            at, lift = tread_at(tread, t / move.long + (0 if s == 'l' else tread.get('apart', .5)), s)
            f = np.repeat(np.array(self.ready['feet'][s], float)[None], len(t), 0)
            f[:, :2] = f[:, :2] * (1, tread.get('stagger', .5)) + at
            res[s], up[s] = f, lift
        return res, up

    def frames(self, name, t=None):
        p, arms = super().frames(name, t)
        air = getattr(self.moves[name], 'air', None)
        if air:
            t = np.arange(len(p)) / FPS if t is None else np.asarray(t, float)
            p.place[..., 2] += fm.ease([(0., 0.)] + list(air), t)[:, :1]
        return p, arms


def tread_at(d, u, s):
    """Where a foot is against where it stands, (left, ahead), and how high; u: share of the round, it lands at 0."""
    u = np.mod(u, 1.)
    down = d.get('down_' + s, d.get('down', .62))
    long = d['round'] * down
    v = np.clip((u - down) / (1 - down), 0, 1)
    k = np.where(u < down, .5 - u / down, -.5 + v * v * (3 - 2 * v))
    lift = d.get('lift_' + s, d.get('lift', 9.)) * np.sin(np.pi * v) ** 1.2
    return long * k[:, None] * np.array(d['way']), lift


def goes(seconds, tread, **keys):
    m = Move(seconds, ends=False, loop=True, **keys)
    m.tread = tread
    return m


def wave(seconds, *parts):
    """For channels: parts: numbers (size, times a round, shift in rounds) of a cosine, or plain numbers."""
    def f(t):
        return [k if np.isscalar(k) else k[0] * np.cos(2 * np.pi * (t / seconds * k[1] - k[2])) for k in parts]
    return f


# ---------------------------------------------------------------- gaits that all on two legs share
DRIFT = 38.  # cm a second, asleep


def gaits(stroll=88., chase=250., sway=1., arm=10., lurch=1.):
    a, b = 118. / stroll, 200. / chase
    side = 56. / 92.
    w = {'Idle': Move(4.4, ends=False, loop=True, hips=wave(4.4, (.8, 1, .3), 0, (.9, 1, 0)), bend=wave(4.4, (1.7, 1, .5)), tilt=wave(4.4, (1.5, 1, .2)), hand=wave(4.4, (1.2, 1, .4), (1.8, 1, .5), 0),
                      left=wave(4.4, (2., 1, .1), (1.6, 1, .5), 0), look=wave(4.4, (4., 1, .2), (2., 2, .1)), twist=wave(4.4, (1.5, 1, .7)))}
    w['Walk'] = goes(a, dict(round=118., way=(0, 1), down_l=.66, down_r=.60, lift=6.), hips=wave(a, (3.4 * sway, 1, .30), 0, (1.6 * lurch, 2, .34)), side=wave(a, (3.2 * sway, 1, .30)), bend=wave(a, (2.6 * lurch, 2, .1)),
                     yaw=wave(a, (7., 1, 0)), twist=wave(a, (-9., 1, .02)), left=wave(a, 0, (-arm, 1, .04), 0), hand=wave(a, 0, (.35 * arm, 1, .04), 0), tilt=wave(a, (-3. * sway, 1, .3)), look=wave(a, (3., 1, .5), 0))
    w['Quick'] = goes(b, dict(round=200., way=(0, 1), down=.50, lift=17., stagger=.2), hips=wave(b, (2.4 * sway, 1, .28), -4., (2.6, 2, .30)), lean=wave(b, 9.), bend=wave(b, (2.5, 2, .1)), yaw=wave(b, (10., 1, 0)),
                      twist=wave(b, (-14., 1, .02)), left=wave(b, 0, (-1.9 * arm, 1, .04), -.10), hand=wave(b, 0, (.6 * arm, 1, .04), 0), look=wave(b, 0, 7.))
    w['Back'] = goes(1.05, dict(round=92., way=(0, -1), lift=6.), hips=wave(1.05, (2.4, 1, .3), 0, (1.4, 2, .34)), bend=wave(1.05, (2., 2, .1)), yaw=wave(1.05, (-4., 1, 0)))
    # As long as they have noticed nobody they walk in their sleep: the head hangs on the chest and rolls, the arms hang, every step nearly falls
    c, d = 5.6, 76. / DRIFT
    w['Dream'] = Move(c, ends=False, loop=True, hips=wave(c, (3.6, 1, .3), (1.6, 2, .1), -4.), side=wave(c, (4.5, 1, .3)), lean=wave(c, (2., 2, .2)), bend=wave(c, 13., ), tilt=wave(c, (-4., 1, .36)), twist=wave(c, (5., 1, .55)),
                      hand=wave(c, (3., 1, .4), (5., 1, .45), 0), left=wave(c, (4., 1, .2), (6., 1, .45), 0), look=wave(c, (13., 1, .42), -46.))
    w['DreamWalk'] = goes(d, dict(round=76., way=(0, 1), down_l=.72, down_r=.64, lift=3.5), hips=wave(d, (5., 1, .30), 0, -5.), side=wave(d, (6., 1, .30)), bend=wave(d, 15.), lean=wave(d, (3., 2, .1)), yaw=wave(d, (9., 1, 0)),
                          twist=wave(d, (-6., 1, .12)), left=wave(d, 0, (-8., 1, .12), 0), hand=wave(d, 0, (5., 1, .12), 0), tilt=wave(d, (-6., 1, .36)), look=wave(d, (15., 1, .45), -44.))
    w['Left'] = goes(side, dict(round=56., way=(1, 0), lift=5.), hips=wave(side, (1.5, 1, .1), 0, (1.2, 2, .3)), tilt=wave(side, (2., 1, .1)))
    w['Right'] = goes(side, dict(round=56., way=(-1, 0), lift=5.), hips=wave(side, (-1.5, 1, .1), 0, (1.2, 2, .3)), tilt=wave(side, (-2., 1, .1)))
    return w, dict(Walk=(stroll, 118.), Quick=(chase, 200.), Back=(92. / 1.05, 92.), Left=(92., 56.), Right=(92., 56.), DreamWalk=(DRIFT, 76.))


# ---------------------------------------------------------------- moves that all on two legs share
WAKE = Move(1.15, free=.95, turn=1., bend=[(.22, 34), (.52, -8), (.72, -10)], lean=[(.22, 16), (.52, 0)], look=[(.2, 0, -26), (.5, 14, 20), (.62, -14, 22), (.74, 10, 18), (.88, 0, 6)], hips=[(.22, 0, 0, -22), (.52, 0, 0, -5)],
            hand=[(.24, -40, -66, .84), (.54, -82, -34, .92), (.8, -80, -38, .9)], left=[(.24, 34, -66, .8), (.54, 84, -30, .92), (.8, 80, -34, .9)], tilt=[(.5, -5), (.62, 6), (.74, -4)])
SWEEP = warp(V['Slash1'], [(0, 0), (.13, .30), (.27, .60), (.275, .80), (.35, .90), (.42, .97), (.50, 1.05), (.62, 1.22), (1.06, 2.0)], 1.25, hits=[(1., 1.2)])
RETURN = warp(V['Slash2'], [(0, 0), (.16, .22), (.27, .46), (.43, .62), (.55, .78), (1.04, 1.62)], 1.15, after=('Sweep', 1.22), hits=[(1., 1.2)])
CHOP = warp(V['Slash3'], [(0, 0), (.18, .30), (.32, .62), (.33, .90), (.44, 1.02), (.58, 1.15), (.72, 1.36), (.95, 1.74), (1.42, 2.4)], .95, hits=[(1.35, 1.9)])
RUSH = warp(V['Lunge'], [(0, 0), (.10, .34), (.20, .60), (.28, .74), (.44, .94), (.56, 1.12), (.72, 1.4), (1.16, 2.05)], 1.7, hits=[(1.15, 1.6)])


# Struck: the chest is thrown back, then it folds over what hurts, one foot back; it needs a moment to stand up again
FLINCH = Move(.92, free=.70, turn=0., way=[(.07, -14), (.22, -52), (.40, -64), (.92, -66)], steps=[(.03, .20, 'r', -18, -86, 34), (.22, .40, 'l', 16, -40, 12), (.62, .84, 'r', 'home')],
              bend=[(.07, -26), (.24, 36), (.48, 34), (.70, 22)], lean=[(.07, -14), (.24, 14), (.48, 14)], twist=[(.07, 34), (.24, -14), (.5, -8)], tilt=[(.07, 14), (.26, -8)], look=[(.07, -30, 30), (.26, 8, -34), (.5, 4, -30)],
              hips=[(.07, 2, 10, -6), (.24, 0, 10, -26), (.48, 0, 6, -24)], hand=[(.09, -88, 6, .84), (.26, -46, -52, .82), (.5, -40, -60, .84)], blade=[(.09, -60, 30), (.26, -30, -30), (.5, -24, -40)],
              left=[(.09, 92, 10, .80), (.26, 18, -36, .52), (.5, 14, -38, .50)])


def common():
    return {'Wake': WAKE, 'Hurt': FLINCH, 'HurtHard': warp(V['HurtHard'], [(0, 0), (1.5, 1.7)], .9), 'Broken': None, 'Rise': None, 'Death': None}


# How high whoever goes on two legs has to aim (thrust() in fight_moves.py) to run the visitor through: while they are down, and from behind while they stand. final_check.py finds these
KILLS = dict(Drag=(.4, .6), Lamp=(.3, .6), Pole=(.5, .7), Slab=(.2, .6), Twin=(.2, .5), Bearer=(.2, .3), Bare=(-1.6, -1.1))


def kills(name):
    """Execute: into the visitor who has been thrown down; Backstab: into their back; Stabbed: what the visitor does to it from behind."""
    keep = lambda m: warp(m, [(0, 0), (m.long, m.long)], drop=() if name in ('Drag', 'Lamp') else ('grip', 'left'))  # noqa: E731  the others have something else in the left hand, or both on it already
    down, back = KILLS[name]
    return dict(Execute=keep(fm.thrust(down)), Backstab=keep(fm.thrust(back)), Stabbed=warp(V['Stabbed'], [(0, 0), (1., 1.)] + [(V['Stabbed'].long, V['Stabbed'].long)]))


# Every kind: how it looks, how it stands ready, what it can do, what it holds, how it goes
def ready(**more):
    d = dict(hand=(-24., -72., .92), left=(26., -74., .92), blade=(-6., -40.), blade_l=(8., -60.), grip=(0.,), hips=(0., 0., -11.), yaw=(-8.,), lean=(9.,), side=(0.,), twist=(-8.,), bend=(20.,), tilt=(0.,), look=(0., 2.), apart=(12.,),
             feet=dict(l=(13., 14., 10.), r=(-14., -16., 24.)))
    d.update(more)
    return d


def twig(sign, k, long=1.):
    """What is left of an antler on one side of the head."""
    s = np.array((sign, 1., 1.))
    main = np.array([(4., 1, 8), (10, 3, 17), (15, 4, 28), (13, 1, 39)]) * s * (1, 1, long)
    res = [(main[:2 + k], 1.9)]
    if k > 0:
        res.append((np.array([(10, 3, 17), (17, -3, 22), (21, -8, 30)]) * s * (1, 1, long), 1.3))
    if k > 1:
        res.append((np.array([(14.5, 4, 27), (21, 7, 33), (25, 8, 42)]) * s * (1, 1, long), 1.2))
    return res


KINDS = {
    'Drag': dict(
        look=dict(seed=11, arm_l=1.12, arm_r=1.05, lumps=[(-13, 7, 146, (13., 11, 12)), (-8, 9, 134, (9., 6, 12))], twigs=twig(1, 0) + twig(-1, 1, .8), head=(3., -8., 166.)),
        ready=ready(hand=(-112., -72., .95), blade=(-160., -40.), side=(4.,), tilt=(5.,), bend=(25.,), lean=(11.,), twist=(-12.,), look=(6., 2.)),
        gait=dict(stroll=80., chase=240., lurch=1.5, sway=1.3),
        moves=dict(Sweep=SWEEP, Return=RETURN, Chop=CHOP, Rush=RUSH)),
    'Lamp': dict(
        look=dict(seed=23, fat=.86, arm=.92, leg=.88, cowl=16, lumps=[(0, 9, 143, (10., 7, 9))], twigs=twig(1, 1) + twig(-1, 0), head=(0., -7., 169.), skull=.94),
        ready=ready(hand=(-16., -16., .78), blade=(-4., 26.), left=(24., -76., .92), bend=(17.,), lean=(6.,), look=(0., 0.), twist=(4.,), yaw=(4.,)),
        gait=dict(stroll=78., chase=185., arm=7., lurch=.8),
        moves=dict(Poke=warp(V['Lunge'], [(0, 0), (.10, .30), (.20, .52), (.28, .64), (.44, .82), (.56, 1.0), (.72, 1.3), (1.16, 1.95)], .62, hits=[(1., 1.)]),
                   Throw=Move(1.95, hits=[(.92, .96, 1., 1., 't')], chain=1.45, free=1.5, turn=.9, way=[(.6, -8), (1.0, 26)], steps=[(.2, .5, 'r', -16, -30, 34), (.74, 1.0, 'l', 14, 44, 6), (1.4, 1.7, 'l', 'home'), (1.6, 1.9, 'r', 'home')],
                              hand=[(.32, -40, 26, .74), (.64, -84, 52, .80), (.72, -86, 54, .8), (.92, -10, 26, .99), (1.08, 16, -14, .96), (1.4, 8, -20, .84)], blade=[(.32, -50, 74), (.64, -150, 62), (.72, -152, 60), (.92, -4, 16), (1.08, 26, -34), (1.4, 10, -6)],
                              left=[(.64, 14, 0, .86), (.92, 60, -30, .7), (1.4, 40, -60, .8)], yaw=[(.64, -30), (.94, 20), (1.4, 14)], twist=[(.64, -26), (.94, 24), (1.4, 14)], bend=[(.64, -4), (.96, 24), (1.4, 22)], hips=[(.64, -2, 8, -12), (.96, 1, -8, -16)]))),
    'Pole': dict(
        look=dict(seed=37, arm=1.04, leg=.95, hat=True, twigs=[], holds='rl', lumps=[(6, 9, 142, (10., 7, 9))], head=(0., -7., 167.)),
        ready=ready(hand=(-46., -64., .60), blade=(14., 9.), grip=(1.,), apart=(-44.,), bend=(18.,), lean=(8.,), yaw=(-20.,), twist=(-14.,), hips=(0., 0., -13.), look=(0., 0.)),
        gait=dict(stroll=84., chase=215., arm=2., lurch=.9),
        moves=dict(Stab=Move(1.55, hits=[(.60, .80, 1., 1.1, 'r')], chain=1.02, free=1.15, turn=.56, way=[(.4, -8), (.60, 34), (.76, 84), (.9, 90), (1.55, 90)], steps=[(.12, .40, 'r', -15, -34, 34), (.50, .76, 'l', 14, 104, 6), (1.05, 1.28, 'r', 'home'), (1.28, 1.48, 'l', 'home')],
                             hand=[(.34, -96, -46, .60), (.52, -100, -44, .60), (.70, -8, -22, .92), (.84, -4, -21, .95), (1.05, -20, -44, .74)], blade=[(.34, 4, 4), (.52, 3, 3), (.70, 1, -3), (.84, 1, -4), (1.05, 6, 2)], apart=[(.34, -46), (.52, -46), (.72, -16), (.9, -14), (1.15, -40)],
                             yaw=[(.5, -40), (.74, 18), (.9, 20)], twist=[(.5, -22), (.74, 16), (.9, 16)], bend=[(.5, 14), (.76, 24)], lean=[(.5, 4), (.76, 16), (.9, 16)], hips=[(.5, -3, 8, -15), (.76, 1, -12, -23), (.92, 1, -11, -22)]),
                   Sway=warp(V['Slash1'], [(0, 0), (.13, .34), (.27, .72), (.275, .92), (.35, 1.02), (.42, 1.11), (.50, 1.20), (.62, 1.40), (1.06, 2.25)], .8, hits=[(.95, 1.8)], drop=('left',), apart=[(.35, 14), (1.45, 14), (2.0, -44)]))),
    'Slab': dict(
        look=dict(seed=51, fat=1.13, arm=1.14, leg=1.12, holds='rl', lumps=[(-14, 5, 148, (11., 10, 10)), (13, 5, 148, (11., 10, 10)), (0, 10, 140, (14., 8, 12))], head=(0., -9., 164.), skull=.95, twigs=twig(-1, 0, .6), cap=True),
        ready=ready(hand=(-44., -60., .80), blade=(-34., 36.), left=(4., -24., .66), blade_l=(-10., 84.), bend=(18.,), lean=(9.,), yaw=(-18.,), twist=(-6.,), hips=(0., 0., -15.), look=(6., 0.), feet=dict(l=(16., 18., 12.), r=(-17., -18., 30.))),
        gait=dict(stroll=70., chase=165., arm=2., sway=1.4, lurch=1.3),
        moves=dict(Bash=Move(1.5, hits=[(.62, .84, .85, 1.9, 'k')], chain=1.05, free=1.15, turn=.6, way=[(.42, -10), (.60, 30), (.78, 104), (.92, 112), (1.5, 112)], steps=[(.10, .38, 'r', -17, -34, 36), (.50, .76, 'l', 16, 128, 8), (1.02, 1.24, 'r', 'home'), (1.24, 1.44, 'l', 'home')],
                             left=[(.34, 30, -30, .46), (.52, 34, -28, .44), (.72, -4, -12, .92), (.88, -6, -12, .93), (1.08, 4, -24, .72)], yaw=[(.5, 22), (.76, -34), (.92, -34)], twist=[(.5, 16), (.76, -20)], hips=[(.5, 2, 9, -17), (.76, 0, -14, -23), (.92, 0, -13, -22)], lean=[(.5, 4), (.76, 18), (.92, 17)]),
                   Chop=warp(V['Slash3'], [(0, 0), (.18, .34), (.32, .70), (.33, .98), (.44, 1.10), (.58, 1.24), (.72, 1.45), (.95, 1.9), (1.42, 2.6)], .8, drop=('grip', 'left'), hits=[(1.3, 1.7)]),
                   Block=Move(.42, free=.30, turn=0., way=[(.06, -6), (.18, -16), (.42, -16)], left=[(.06, 8, -22, .56), (.18, 4, -23, .60)], hips=[(.08, 0, 5, -18)], bend=[(.08, 24)], lean=[(.08, 3)], steps=[(.05, .2, 'r', -18, -36, 32), (.22, .4, 'r', 'home')]))),
    'Twin': dict(
        look=dict(seed=67, fat=.98, arm=1.02, leg=1.0, holds='rl', cowl=17, ribs=20, lumps=[(0, 9, 146, (13., 7, 9))], twigs=twig(1, 2, 1.1) + twig(-1, 2, 1.1), head=(0., -6., 169.), robe=True, cell=.95),
        ready=ready(hand=(-36., -46., .74), blade=(-14., 22.), left=(36., -46., .74), blade_l=(14., 22.), bend=(14.,), lean=(8.,), yaw=(-10.,), twist=(-4.,), hips=(0., 0., -15.), look=(0., 0.), feet=dict(l=(16., 18., 12.), r=(-16., -20., 28.))),
        gait=dict(stroll=120., chase=300., arm=3., lurch=.5, sway=.7), moves={}),
    'Bearer': dict(
        look=dict(seed=83, fat=1.30, arm=1.34, leg=1.26, holds='rl', ribs=24, cowl=17, lumps=[(-17, 6, 150, (13., 12, 12)), (16, 6, 150, (13., 12, 12)), (0, 12, 142, (18., 10, 15))], head=(0., -14., 161.), skull=1.02, twigs=twig(1, 2, 1.2) + twig(-1, 1, 1.2), robe=True, heart=1.3),
        ready=ready(hand=(-30., -2., .58), blade=(-164., 24.), grip=(1.,), apart=(-15.,), bend=(20.,), lean=(10.,), yaw=(-6.,), twist=(-4.,), hips=(0., 0., -18.), look=(0., 4.), feet=dict(l=(20., 16., 14.), r=(-21., -18., 28.))),
        gait=dict(stroll=62., chase=140., arm=0., sway=1.6, lurch=1.5), moves={}),
    'Bare': dict(
        look=dict(seed=83, fat=1.30, arm=1.34, leg=1.26, holds='', claws=1.35, ribs=24, cowl=17, lumps=[(-17, 6, 150, (13., 12, 12)), (16, 6, 150, (13., 12, 12)), (0, 12, 142, (18., 10, 15))], head=(0., -14., 161.), skull=1.02, twigs=twig(1, 2, 1.2) + twig(-1, 1, 1.2), robe=True, heart=1.75),
        ready=ready(hand=(-46., -56., .86), blade=(30., -30.), left=(46., -56., .86), blade_l=(-30., -30.), bend=(32.,), lean=(20.,), yaw=(-4.,), twist=(0.,), hips=(0., 6., -24.), look=(0., 8.), feet=dict(l=(23., 18., 16.), r=(-23., -18., 26.))),
        gait=dict(stroll=80., chase=205., arm=12., sway=1.5, lurch=1.6), moves={}),
}

CUT = warp(V['Slash1'], [(0, 0), (.13, .16), (.27, .42), (.28, .50), (.35, .58), (.42, .64), (.50, .71), (.62, .82), (1.06, 1.35)], .85, drop=('left',))
QUICK = warp(V['Slash1'], [(0, 0), (.13, .10), (.27, .20), (.35, .28), (.42, .34), (.50, .41), (.62, .50), (1.06, 1.0)], .8, drop=('left',))
KINDS['Twin']['moves'] = dict(
    _A=CUT, _B=mirror(QUICK, ('_A', .78)), _C=warp(QUICK, [(0, 0), (1., 1.)], after=('_B', .48)),
    Cross=Move(1.5, hits=[(.56, .72, 1.2, 1.4, 'b')], chain=.98, free=1.1, turn=.52, way=[(.4, -6), (.56, 40), (.72, 88), (.86, 94), (1.5, 94)], steps=[(.10, .36, 'r', -17, -30, 34), (.44, .68, 'l', 15, 108, 6), (1.0, 1.22, 'r', 'home'), (1.22, 1.42, 'l', 'home')],
               hand=[(.36, -112, 40, .82), (.50, -116, 42, .84), (.62, -30, 4, .98), (.72, 44, -34, .9), (.94, 54, -44, .82)], blade=[(.36, -170, 44), (.50, -172, 40), (.62, -34, 4), (.72, 70, -30), (.94, 92, -30)],
               left=[(.36, 112, 40, .82), (.50, 116, 42, .84), (.62, 30, 6, .98), (.72, -36, -26, .84), (.94, -44, -36, .76)], blade_l=[(.36, 170, 44), (.50, 172, 40), (.62, 34, 4), (.72, -70, -26), (.94, -88, -26)],
               bend=[(.48, -10), (.72, 26), (.94, 26)], lean=[(.48, -2), (.72, 16), (.94, 15)], hips=[(.48, 0, 8, -12), (.72, 0, -12, -24), (.94, 0, -10, -22)], yaw=[(.5, 0), (1.0, 0)], twist=[(.5, 0), (1.0, 0)]),
    Dash=Move(1.0, chain=.62, free=.74, turn=.3, safe=(.18, .48), way=[(.16, 8), (.30, 130), (.44, 300), (.58, 372), (1.0, 380)], steps=[(.14, .34, 'r', -14, 180, 20), (.26, .50, 'l', 14, 388, 10), (.46, .66, 'r', 'home'), (.7, .9, 'l', 'home')],
              hand=[(.16, -120, -40, .8), (.44, -130, -34, .86), (.66, -96, -30, .8)], blade=[(.16, -160, -10), (.44, -166, -4), (.66, -150, 10)], left=[(.16, 120, -40, .8), (.44, 130, -34, .86), (.66, 96, -30, .8)], blade_l=[(.16, 160, -10), (.44, 166, -4), (.66, 150, 10)],
              lean=[(.16, 22), (.40, 34), (.64, 12)], bend=[(.16, 22), (.40, 26), (.64, 14)], hips=[(.16, 0, -4, -28), (.40, 0, -10, -30), (.64, 0, 0, -20)]))
LEAP = Move(1.95, hits=[(.98, 1.10, 1.4, 2., 's')], chain=1.45, free=1.6, turn=.62, way=[(.46, -14), (.62, 60), (.96, 440), (1.06, 470), (1.95, 470)], steps=[(.10, .34, 'r', -18, -34, 30), (.56, .98, 'l', 18, 486, 10), (.60, 1.0, 'r', -18, 440, 24), (1.5, 1.74, 'r', 'home'), (1.68, 1.88, 'l', 'home')],
            hand=[(.40, -70, -50, .72), (.70, -50, 78, .90), (.90, -34, 70, .92), (1.02, -10, -30, .98), (1.3, -10, -40, .92)], blade=[(.40, -120, -10), (.70, -176, 60), (.90, -178, 74), (.901, 2, 106), (1.02, 4, -20), (1.3, 6, -26)],
            left=[(.40, 70, -50, .72), (.70, 50, 78, .90), (.90, 34, 70, .92), (1.02, 10, -30, .98), (1.3, 10, -40, .92)], blade_l=[(.40, 120, -10), (.70, 176, 60), (.90, 178, 74), (.901, -2, 106), (1.02, -4, -20), (1.3, -6, -26)],
            bend=[(.42, 36), (.72, -14), (.92, -8), (1.04, 36), (1.3, 38)], lean=[(.42, 20), (.72, 0), (1.04, 22), (1.3, 22)], hips=[(.44, 0, 6, -38), (.62, 0, 0, -6), (.96, 0, 0, -12), (1.06, 0, -4, -40), (1.34, 0, -4, -36)], look=[(.42, 0, 10), (.8, 0, -10), (1.06, 0, 16), (1.4, 0, 6)])
LEAP.air = [(.54, 0), (.76, 92), (.88, 84), (1.0, 0)]
KINDS['Twin']['moves']['Leap'] = LEAP

BIG_CHOP = warp(V['Slash3'], [(0, 0), (.18, .44), (.32, 1.02), (.33, 1.30), (.44, 1.44), (.50, 1.52), (.57, 1.60), (.72, 1.86), (.95, 2.45), (1.42, 3.4)], .62, drop=('grip', 'left'))
BIG_CHOP.hits = [(1.42, 1.58, 1.25, 2.4, 'r'), (1.60, 1.66, 1.1, 2.6, 's')]
BIG_SWING = warp(V['Slash1'], [(0, 0), (.13, .40), (.27, .92), (.275, 1.18), (.35, 1.30), (.42, 1.40), (.50, 1.52), (.62, 1.80), (1.06, 2.9)], .85, drop=('left',), hits=[(1.1, 2.3)])
STOMP = Move(1.75, hits=[(.78, .86, .8, 2.2, 'f')], chain=1.2, free=1.3, turn=.7, way=[(.6, 6), (.8, 34), (1.75, 34)], steps=[(.20, .80, 'r', -20, 46, 20), (1.24, 1.56, 'r', 'home')], hips=[(.5, 9, 4, -10), (.78, -2, -6, -28), (1.0, -2, -6, -26)], side=[(.5, -9), (.8, 3)],
             bend=[(.5, 6), (.82, 34), (1.1, 34)], lean=[(.5, 0), (.82, 18), (1.1, 17)], tilt=[(.5, -6), (.8, 4)], look=[(.5, 0, 2), (.82, 0, 16)])
CHARGE = Move(2.9, hits=[(.86, 1.86, 1.15, 2.6, 'k')], chain=2.4, free=2.5, turn=.95, way=[(.6, -20), (.84, 40), (1.1, 190), (1.7, 560), (1.95, 640), (2.2, 660), (2.9, 660)],
              steps=[(.2, .5, 'r', -20, -50, 30), (.72, 1.0, 'l', 18, 150, 10), (.94, 1.24, 'r', -18, 330, 18), (1.18, 1.48, 'l', 18, 500, 10), (1.42, 1.74, 'r', -18, 640, 24), (1.68, 2.0, 'l', 20, 690, 14), (2.4, 2.75, 'r', 'home'), (2.7, 2.88, 'l', 'home')],
              hips=[(.5, 0, 14, -30), (.9, 0, -12, -26), (1.8, 0, -14, -26), (2.1, 0, 4, -34)], lean=[(.5, 6), (.9, 34), (1.8, 34), (2.1, 6)], bend=[(.5, 28), (.9, 26), (1.8, 26), (2.1, 14)], yaw=[(.5, -30), (.9, 34), (1.8, 34), (2.2, 10)], twist=[(.5, -10), (.9, 14), (1.8, 14)],
              look=[(.5, 0, 4), (.9, -10, 18), (1.8, -10, 18)])
KINDS['Bearer']['moves'] = dict(Smash=BIG_CHOP, Swing=BIG_SWING, Stomp=STOMP, Charge=CHARGE,
                                Break=Move(3.2, free=3.0, turn=0., safe=(0., 3.2), hand=[(.6, -40, 20, .6), (1.1, -36, 74, .86), (1.42, -30, 66, .9), (1.75, -74, -10, .95), (2.6, -78, -24, .94)], blade=[(.6, -170, 60), (1.1, -176, 84), (1.42, -160, 88), (1.75, -90, 20), (2.6, -90, -10)],
                                           grip=[(1.38, 1), (1.6, 0), (3.2, 0)], left=[(1.4, 30, 66, .9), (1.75, 74, -10, .95), (2.6, 78, -24, .94)], hips=[(.6, 0, 4, -34), (1.1, 0, 0, -12), (1.42, 0, -2, -34), (1.8, 0, 0, -20)], bend=[(.6, 34), (1.1, -10), (1.42, 30), (1.8, -12), (2.6, 10)],
                                           lean=[(.6, 16), (1.1, -2), (1.42, 14), (1.8, -4), (2.6, 14)], look=[(.6, 0, -14), (1.1, 0, 10), (1.8, 0, 34), (2.4, 0, 28)]))
SHED = copy.copy(KINDS['Bearer']['moves']['Break'])  # from the burst on it is the other body that goes on with the same clip (Shed() in SiofraFoe.cpp)
SHED.keys = {k: v for k, v in SHED.keys.items() if k != 'grip'}
RAKE = warp(V['Slash1'], [(0, 0), (.13, .24), (.27, .54), (.275, .66), (.35, .76), (.42, .83), (.50, .91), (.62, 1.06), (1.06, 1.8)], 1.05, drop=('left',), hits=[(1.0, 1.5)])
KINDS['Bare']['moves'] = dict(
    Break=SHED, Rake=RAKE, Rake2=mirror(warp(RAKE, [(0, 0), (.54, .30), (.66, .36), (.91, .60), (1.06, .74), (1.8, 1.7)]), ('Rake', 1.04)), Leap=LEAP, Stomp=STOMP,
    Quake=Move(2.4, hits=[(.98, 1.06, 1.2, 2.6, 's')], chain=1.9, free=2.0, turn=.9, way=[(.7, -6), (1.0, 40), (2.4, 40)], steps=[(.72, .98, 'l', 22, 66, 14), (1.95, 2.2, 'l', 'home')],
               hand=[(.4, -60, 10, .8), (.76, -26, 84, .92), (.86, -24, 84, .92), (1.0, -8, -42, .98), (1.6, -8, -46, .96)], left=[(.4, 60, 10, .8), (.76, 26, 84, .92), (.86, 24, 84, .92), (1.0, 8, -42, .98), (1.6, 8, -46, .96)],
               blade=[(.76, 20, 80), (.86, 20, 80), (1.0, 10, -50), (1.6, 10, -50)], blade_l=[(.76, -20, 80), (.86, -20, 80), (1.0, -10, -50), (1.6, -10, -50)], bend=[(.4, 20), (.8, -18), (1.02, 50), (1.6, 52)], lean=[(.4, 10), (.8, -6), (1.02, 34), (1.6, 34)],
               hips=[(.8, 0, 6, -12), (1.02, 0, -6, -40), (1.6, 0, -5, -38)], look=[(.8, 0, 20), (1.05, 0, 10), (1.6, 0, 14)]),
    Volley=Move(3.0, hits=[(.92, .95, .8, 1., 't'), (1.30, 1.33, .8, 1., 't'), (1.68, 1.71, .8, 1., 't')], chain=2.4, free=2.5, turn=1.7, steps=[(.3, .6, 'r', -22, -30, 30), (2.5, 2.8, 'r', 'home')],
                hand=[(.5, -80, 50, .86), (.78, -86, 56, .86), (.92, -10, 20, .98), (1.12, -84, 50, .86), (1.30, -8, 20, .98), (1.50, -84, 50, .86), (1.68, -8, 18, .98), (2.1, 0, -20, .9)], blade=[(.78, -120, 60), (.92, 0, 14), (1.12, -120, 60), (1.30, 0, 14), (1.50, -120, 60), (1.68, 0, 10), (2.1, 20, -30)],
                yaw=[(.7, -26), (.94, 12), (1.12, -20), (1.32, 12), (1.5, -20), (1.7, 14)], twist=[(.7, -20), (.94, 16), (1.12, -16), (1.32, 16), (1.5, -16), (1.7, 18)], bend=[(.7, 6), (1.7, 22)], lean=[(.7, 8), (1.7, 16)], left=[(.7, 30, -30, .8), (2.2, 30, -36, .8)]))


# ---------------------------------------------------------------- on all fours
class Beast(Mud):
    """Goes on hands and feet. Two more channels, paw_r and paw_l: where a hand is, cm to the left, ahead and up."""

    def hold(self, p, c, t, turned):
        res, n = {}, len(t)
        for s, sign, blade in (('r', -1., 'blade'), ('l', 1., 'blade_l')):
            at = c['paw_' + s]
            goal = np.stack([at[:, 0], -at[:, 1], at[:, 2] + 6.], 1)
            d = fm.towards(*c[blade].T)
            self_out = np.array((sign * .85, .75, .15))
            p.limb(s, 'arm', goal, np.broadcast_to(self_out, (n, 3)))
            hand, edge = self.fist(p, s, d, t)
            p.turn[:, self.body.i['hand_' + s]] = hand
            res[s] = (p.at('hand_' + s) + np.einsum('nij,j->ni', hand, self.body.grip[s]), d, edge)
        return res

    def channel(self, move, name, t):
        res = super().channel(move, name, t)
        tread = getattr(move, 'tread', None)
        if tread and name.startswith('paw_'):
            s = name[-1]
            at, lift = tread_at(tread, t / move.long + tread['paw_' + s], s)
            res[:, :2] += at
            res[:, 2] += lift * 1.2
        elif not callable(move.keys.get(name)) and name.startswith('paw_') and move.way:
            pass
        return res


CRAWL = ready(hips=(0., 20., -44.), lean=(58.,), bend=(38.,), yaw=(0.,), twist=(0.,), look=(0., 6.), paw_r=(-25., 46., 15.), paw_l=(24., 38., 15.), blade=(80., -6.), blade_l=(-80., -6.), feet=dict(l=(17., -6., 18.), r=(-17., -16., 22.)))
KINDS['Crawl'] = dict(
    look=dict(seed=97, fat=.88, arm=.94, leg=.86, holds='', claws=1.25, lumps=[(0, 9, 140, (9., 7, 11))], head=(0., -12., 162.), skull=.92, cowl=11, twigs=[(np.array([(2, 14, -18), (4, 24, -10), (5, 33, -6)]), 1.8), (np.array([(-3, 16, -30), (-5, 27, -24), (-4, 36, -22)]), 1.7), (np.array([(1, 14, -44), (2, 24, -40), (0, 33, -40)]), 1.6)]),
    ready=CRAWL, beast=True,
    moves=dict(
        Wake=Move(.8, free=.62, turn=.7, bend=[(.2, 48), (.42, 14), (.56, 16)], look=[(.2, 0, -20), (.42, 10, 26), (.54, -10, 24)], hips=[(.2, 0, 20, -52), (.42, 0, 22, -40)], paw_r=[(.2, -27, 46, 15), (.36, -30, 48, 30), (.5, -27, 50, 15)]),
        Claw=Move(1.05, hits=[(.40, .56, 1., 1., 'r')], chain=.72, free=.78, turn=.38, way=[(.3, -6), (.44, 40), (.58, 66), (1.05, 66)], steps=[(.30, .52, 'l', 17, 62, 18), (.48, .70, 'r', -17, 52, 22), (.76, .92, 'l', 'home'), (.86, 1.0, 'r', 'home')],
                  paw_r=[(.16, -40, 34, 60), (.34, -56, 30, 88), (.46, -16, 74, 62), (.56, 22, 62, 26), (.74, 4, 50, 16)], blade=[(.34, 40, 70), (.46, 80, 10), (.56, 130, -30), (.8, 80, -6)], paw_l=[(.3, 24, 32, 15), (.31, 24, 32, 15), (.44, 24, 2, 15), (.58, 24, -24, 15), (.80, 24, 38, 15)],
                  bend=[(.34, 14), (.50, 34)], lean=[(.34, 46), (.50, 56)], twist=[(.34, -30), (.52, 26), (.7, 14)], hips=[(.34, 0, 22, -40), (.5, 0, 14, -44)]),
        Leap=Move(1.45, hits=[(.52, .84, 1.2, 1.5, 'b')], chain=1.1, free=1.2, turn=.44, way=[(.36, -16), (.48, 30), (.80, 300), (.94, 330), (1.45, 330)], steps=[(.48, .88, 'l', 17, 324, 18), (.50, .90, 'r', -17, 312, 22), (1.2, 1.4, 'r', 'home')],
                  paw_r=[(.34, -26, 28, 14), (.46, -26, 40, 24), (.60, -26, 72, 58), (.76, -10, 66, 34), (.90, -26, 50, 15)], paw_l=[(.34, 25, 26, 14), (.46, 25, 40, 24), (.60, 24, 74, 58), (.76, 8, 66, 34), (.92, 24, 44, 15)],
                  blade=[(.5, 60, 40), (.76, 110, -20), (1.0, 80, -6)], blade_l=[(.5, -60, 40), (.76, -110, -20), (1.0, -80, -6)], hips=[(.36, 0, 28, -58), (.58, 0, 16, -34), (.90, 0, 18, -50)], bend=[(.36, 40), (.58, 16), (.92, 42)], lean=[(.36, 60), (.58, 44), (.92, 60)], look=[(.36, 0, 14), (.6, 0, 16)]),
        Hurt=Move(.55, free=.40, turn=0., way=[(.08, -18), (.22, -40), (.55, -44)], bend=[(.08, 18), (.24, 44)], twist=[(.08, 24), (.26, -8)], hips=[(.08, 3, 26, -46), (.24, 0, 20, -52)], look=[(.08, -24, 20), (.26, 0, -10)], paw_r=[(.10, -34, 40, 34), (.28, -28, 44, 15)]),
        HurtHard=Move(1.2, free=.95, turn=0., way=[(.10, -40), (.30, -130), (.46, -150), (1.2, -150)], bend=[(.10, 6), (.34, 46), (.8, 44)], lean=[(.10, 34), (.34, 66)], side=[(.12, 30), (.4, 38), (.8, 12)], hips=[(.12, 6, 22, -36), (.34, 0, 20, -68), (.8, 0, 20, -58)], look=[(.10, -30, 24), (.4, 0, -20)],
                      paw_r=[(.12, -44, 40, 54), (.36, -46, 26, 8), (.8, -30, 40, 14)], paw_l=[(.12, 40, 46, 60), (.36, 36, 30, 10), (.8, 26, 36, 14)]),
        Broken=Move(.8, ends=False, turn=0., side=[(.3, 30), (.5, 42), (.8, 40)], hips=[(.3, 4, 20, -60), (.5, 8, 20, -74), (.8, 8, 20, -73)], bend=[(.4, 44), (.8, 42)], look=[(.4, 10, -30), (.8, 14, -26)], paw_r=[(.4, -44, 26, 6), (.8, -46, 24, 6)], paw_l=[(.4, 20, 46, 8), (.8, 16, 50, 6)]),
        Rise=Move(.85, after=('Broken', .8), free=.65, turn=0., hips=[(.3, 2, 22, -60)]),
        Pierced=Move(1.5, after=('Broken', .8), ends=False, turn=0., free=1.3, bend=[(.08, 14), (.34, 34), (.45, 10), (.84, 30), (.96, 46), (1.4, 42)], look=[(.08, -20, 34), (.34, 10, -10), (.45, -20, 36), (.84, 10, -10), (1.4, 14, -26)],
                     paw_r=[(.09, -52, 40, 44), (.34, -46, 30, 14), (.46, -54, 36, 40), (.84, -46, 26, 8)], paw_l=[(.09, 26, 58, 40), (.34, 18, 50, 12), (.46, 30, 60, 36), (.84, 16, 50, 6)], twist=[(.08, 16), (.34, 0), (.45, 14), (.84, 0)]),
        Slain=Move(2.4, after=('Broken', .8), ends=False, turn=0., bend=[(.08, 14), (.34, 34), (.45, 10), (.84, 30), (.96, 46), (1.5, 30), (2.4, 28)], look=[(.08, -20, 34), (.34, 10, -10), (.45, -20, 36), (.84, 10, -10), (1.5, 30, -40)],
                   paw_r=[(.09, -52, 40, 44), (.34, -46, 30, 14), (.46, -54, 36, 40), (.84, -46, 26, 8), (1.5, -52, 26, 4)], paw_l=[(.09, 26, 58, 40), (.34, 18, 50, 12), (.46, 30, 60, 36), (.84, 16, 50, 6), (1.5, 26, 66, 4)],
                   twist=[(.08, 16), (.34, 0), (.45, 14), (.84, 0)], side=[(.9, 40), (1.5, 62), (2.4, 64)], hips=[(.9, 8, 20, -73), (1.5, 8, 20, -82), (2.4, 8, 20, -83)], lean=[(.9, 58), (1.5, 74), (2.4, 76)]),
        Death=Move(1.5, ends=False, turn=0., bend=[(.10, 6), (.4, 40), (.9, 30), (1.5, 28)], lean=[(.10, 40), (.45, 72), (1.5, 78)], side=[(.10, -10), (.45, 30), (.75, 62), (1.5, 66)], hips=[(.10, 0, 24, -34), (.45, 4, 20, -68), (.75, 8, 20, -82), (1.5, 8, 20, -83)], look=[(.10, 0, 34), (.5, 10, -30), (1.5, 30, -40)],
                   paw_r=[(.12, -40, 50, 44), (.5, -48, 30, 6), (1.5, -52, 26, 4)], paw_l=[(.12, 38, 52, 50), (.5, 30, 60, 8), (1.5, 26, 68, 4)])))


def beast_gaits():
    run = .56
    d = dict(round=236., way=(0, 1), down=.42, lift=22., apart=.14, stagger=.4, paw_r=.44, paw_l=.56)
    walk = dict(round=112., way=(0, 1), down=.64, lift=8., paw_r=.05, paw_l=.55, stagger=.5)
    back = dict(walk, way=(0, -1), round=80.)
    side = dict(walk, round=54., lift=7.)
    w = {'Idle': Move(3.2, ends=False, loop=True, hips=wave(3.2, (1.2, 1, .3), 0, (1.2, 1, 0)), bend=wave(3.2, (2.2, 1, .5)), look=wave(3.2, (9., 1, .2), (3., 2, .1)), twist=wave(3.2, (2.5, 1, .7))),
         'Walk': goes(1.0, walk, hips=wave(1., (2.6, 1, .3), 0, (1.5, 2, .3)), twist=wave(1., (8., 1, .5)), yaw=wave(1., (-7., 1, .5)), side=wave(1., (4., 1, .3)), look=wave(1., (5., 1, .3), 0)),
         'Quick': goes(run, d, hips=wave(run, 0, (7., 1, .3), (7., 1, .30)), bend=wave(run, (15., 1, .05)), lean=wave(run, (-6., 1, .1)), look=wave(run, 0, (4., 1, .3))),
         'Dream': Move(5., ends=False, loop=True, hips=wave(5., (4., 1, .3), 0, -5.), side=wave(5., (5., 1, .3)), bend=wave(5., (4., 1, .5)), look=wave(5., (20., 1, .42), -30.), twist=wave(5., (5., 1, .7))),
         'DreamWalk': goes(1.7, dict(walk, round=66., lift=5., down=.72), hips=wave(1.7, (4., 1, .3), 0, -5.), twist=wave(1.7, (10., 1, .5)), yaw=wave(1.7, (-8., 1, .5)), side=wave(1.7, (7., 1, .3)), look=wave(1.7, (20., 1, .42), -28.)),
         'Back': goes(.9, back, hips=wave(.9, (2., 1, .3), 0, (1.2, 2, .3))), 'Left': goes(.6, dict(side, way=(1, 0)), hips=wave(.6, 0, 0, (1.2, 2, .3))), 'Right': goes(.6, dict(side, way=(-1, 0)), hips=wave(.6, 0, 0, (1.2, 2, .3)))}
    return w, dict(Walk=(112., 112.), Quick=(236. / run, 236.), Back=(80 / .9, 80.), Left=(90., 54.), Right=(90., 54.), DreamWalk=(66. / 1.7, 66.))


# ---------------------------------------------------------------- knees
def shins(p, down):
    for s, sign in (('l', 1.), ('r', -1.)):   # they lie down, the toes stay behind
        turn = br.spin(X, 1.15 * down) @ p.of('foot_' + s)
        p.limb(s, 'leg', p.at('foot_' + s) + (4.5 * down)[:, None] * Z, np.array((sign * .16, -1., -.35)), turn)
    return p


def knees(mover):
    """Down on both knees, where it sways and heaves for breath; up again; run through while it kneels; and run through for good."""
    down, long = 1.25, 4.4
    a = Move(long, ends=False, turn=0., steps=[(.16, .48, 'r', -14, -40, 4), (.30, .64, 'l', 14, -36, 4)], hips=[(.12, 0, 13, -8), (.36, 0, 6, -22), (.74, 0, -4, -46), (down, 0, -4, -47), (2.0, 2, -4, -46), (2.8, -2, -4, -47), (3.6, 2, -4, -46), (long, 0, -4, -47)],
             bend=[(.12, -30), (.38, 10), (.80, 38), (down, 40), (1.7, 36), (2.15, 42), (2.6, 36), (3.05, 42), (3.5, 36), (3.95, 42), (long, 40)], lean=[(.12, -16), (.74, 10), (down, 12), (long, 12)], side=[(down, 0), (2.0, 4), (2.8, -4), (3.6, 4), (long, 0)],
             look=[(.12, -22, 34), (.5, 0, -14), (.8, 6, -34), (down, 6, -38), (2.0, -10, -40), (2.8, 10, -36), (3.6, -8, -40), (long, 6, -38)], hand=[(.14, -96, 4, .86), (.42, -46, -52, .86), (.8, -26, -80, .95), (long, -26, -82, .96)], blade=[(.14, -70, 26), (.8, -30, -14), (long, -30, -14)], grip=[(.1, 0), (long, 0)],
             left=[(.14, 100, 12, .84), (.45, 36, -54, .76), (.8, 20, -80, .9), (long, 20, -82, .9)], blade_l=[(.8, 40, -20), (long, 40, -20)], twist=[(.12, 26), (.8, 0), (long, 0)], yaw=[(.6, 0), (long, 0)])
    b = Move(1.15, after=('Broken', down), free=.9, turn=0., steps=[(.22, .56, 'l', 'home'), (.56, .92, 'r', 'home')], hips=[(.18, 0, -6, -45), (.62, 0, -2, -22)], bend=[(.2, 44), (.6, 28)], lean=[(.2, 20), (.6, 14)])
    # The blade is in from the first moment, driven deeper at .40 and torn out at .90 (final() in fight_moves.py is at .62, 1.0 and 1.5 then)
    held = dict(hips=[(.08, 0, 5, -42), (.36, 0, 2, -44), (.45, 0, 7, -40), (.84, 0, 4, -44), (.96, 0, -8, -45)], bend=[(.08, 6), (.34, 20), (.45, 2), (.84, 16), (.96, 44)], lean=[(.08, 0), (.34, 6), (.45, -4), (.84, 4), (.96, 20)],
                look=[(.08, -8, 36), (.34, 6, 6), (.45, -10, 40), (.84, 4, 4), (.96, 0, -40)], twist=[(.08, 10), (.34, -4), (.45, 8), (.84, -2), (.96, 0)], side=[(.2, 3), (.6, -3), (.96, 0)],
                hand=[(.09, -84, -20, .82), (.32, -56, -48, .84), (.46, -88, -14, .86), (.84, -50, -60, .88), (1.0, -34, -70, .92)], left=[(.09, 84, -16, .80), (.30, 14, -24, .56), (.46, 20, -14, .56), (.84, 12, -26, .55), (1.0, 40, -60, .85)], blade=[(.09, -70, 20), (.34, -40, -10), (.46, -76, 24), (.84, -30, -14)])
    k = Move(1.5, after=('Broken', down), ends=False, turn=0., free=1.3, **{n: v + ([(1.4, 0, -4, -47)] if n == 'hips' else [(1.4, 40)] if n == 'bend' else [(1.4, 6, -36)] if n == 'look' else []) for n, v in held.items()})
    over = dict(hips=[(1.25, 3, -22, -56), (1.60, 6, -40, -78), (2.4, 6, -40, -79)], bend=[(1.25, 34), (1.60, 8), (2.4, 6)], lean=[(1.25, 48), (1.60, 84), (1.70, 82), (2.4, 84)], look=[(1.25, 10, -30), (1.60, 40, 6), (2.4, 46, 2)],
                twist=[(1.25, 6), (1.60, 14), (2.4, 14)], side=[(1.3, 4), (1.6, 0), (2.4, 0)], hand=[(1.25, -50, -40, .8), (1.60, -58, 4, .9), (2.4, -58, 2, .9)], left=[(1.25, 60, -40, .8), (1.60, 74, 0, .88), (2.4, 74, -2, .88)], blade=[(1.60, -64, 0), (2.4, -64, 0)])
    d = Move(2.4, after=('Broken', down), ends=False, turn=0., **{n: v + over[n] for n, v in held.items()})
    mover.moves.update(Broken=a, Rise=b, Pierced=k, Slain=d)
    res = {}
    for name, bent_ in (('Broken', lambda t: step(.32, .74, t)), ('Rise', lambda t: 1 - step(.12, .42, t)), ('Pierced', lambda t: 1 + 0 * t), ('Slain', lambda t: 1 + 0 * t)):
        p, _ = mover.frames(name)
        res[name] = shins(p, bent_(np.arange(len(p)) / FPS)), mover.moves[name]
    return res


def in_a_row(mover, name, parts):
    """One clip out of several moves, each of which begins where the one before is left: ((move, second at which it is left), ...); the last one is seen to its end."""
    poses, hits, at, steady = [], [], 0., None
    for k, (part, cut) in enumerate(parts):
        m = mover.moves[part]
        n = round((cut if cut else m.long) * FPS)
        t = np.arange(n + (cut is None)) / FPS
        poses.append(mover.frames(part, t)[0])
        hits += [(h[0] + at, min(h[1], cut or 9.) + at, *h[2:]) for h in m.hits]
        steady = m, at
        at += n / FPS
    p = poses[0]
    for q in poses[1:]:
        p = kit.joined(p, q)
    m, begins = steady
    return p, Move(at, hits=hits, chain=begins + m.chain, free=begins + m.free, turn=begins + m.turn)


def whirl(mover):
    """Round and round with both arms out, for the keeper of the steles."""
    turns, long = 2, 2.1
    mover.moves['_whirl'] = Move(long, steps=[(.10, .34, 'r', -18, -34, 30), (1.55, 1.78, 'r', 'home'), (1.75, 1.95, 'l', 'home')], hand=[(.36, -60, 20, .8), (.52, -92, 2, .98), (1.36, -92, -4, .98), (1.6, -60, -30, .85)], blade=[(.36, -100, 40), (.52, -112, 4), (1.36, -112, -8), (1.6, -60, 0)],
                                 left=[(.36, 40, 0, .7), (.52, 88, 0, .98), (1.36, 88, -4, .98), (1.6, 60, -30, .85)], blade_l=[(.36, 60, 30), (.52, 70, 0), (1.36, 70, -6), (1.6, 40, 0)], hips=[(.38, 0, 6, -30), (.6, 0, 0, -16), (1.3, 0, 0, -20), (1.5, 0, 0, -30)], bend=[(.4, 24), (.6, 6), (1.3, 10), (1.5, 24)],
                                 way=[(.42, 0), (.6, 50), (1.36, 250), (1.5, 262), (long, 262)])
    p, _ = mover.frames('_whirl')
    t = np.arange(len(p)) / FPS
    a = 2 * np.pi * turns * np.interp(t, [0, .40, .56, 1.30, 1.46, long], [0, 0, .10, .92, 1., 1.])
    a = np.convolve(np.pad(a, 2, 'edge'), (.1, .2, .4, .2, .1), 'valid')
    # The feet do not stay behind while it turns: the whole figure does
    f = br.spin(Z, a)
    p.place = np.einsum('nij,nbj->nbi', f, p.place)
    p.turn = f[:, None] @ p.turn
    p.place[..., 2] += (6 * step(.42, .56, t) * (1 - step(1.32, 1.46, t)))[:, None]
    del mover.moves['_whirl']
    return p, Move(long, hits=[(.50, .92, .9, 1.5, 'b'), (.93, 1.36, .9, 1.5, 'b')], chain=1.7, free=1.8, turn=.5)


# ---------------------------------------------------------------- what hangs from them
def hanging(body, look, rng):
    """[(bone it hangs from, points at rest (4, 3), half width, thickness, material)]"""
    P = {n: body.rest_p[body.i[n]] for n in body.bones}
    res = []
    fat = look.get('fat', 1.)
    robe = look.get('robe')

    def add(bone, top, way, long, wide, thick, kind):
        way = unit(np.array(way, float))
        res.append((bone, np.array(top, float) + np.linspace(0, long, 4)[:, None] * way, wide, thick, kind))
    count = 13 if robe else 11
    for i in range(count):
        g = 2 * np.pi * (i + rng.uniform(-.25, .25)) / count
        s = np.array((np.sin(g), -np.cos(g), 0))
        cloth = robe or i % 2 == 0
        add('pelvis', (s[0] * 12.5 * fat, s[1] * 9.5 * fat - 1, 95), (s[0] * .22, s[1] * .22, -1), rng.uniform(54, 70) if robe else rng.uniform(44, 52) if i == 0 else rng.uniform(26, 50), (8. if i == 0 else rng.uniform(5., 7.5)) * fat if cloth else rng.uniform(.8, 1.3), .35 if cloth else 1., 'Cloth' if cloth else 'Mud')
    for s, sign in (('l', 1.), ('r', -1.)):
        e, h = P['lowerarm_' + s], P['hand_' + s]
        for u in (.12, .45, .8):
            add('lowerarm_' + s, e + u * (h - e) + (0, 0, -2.5), (0, .1, -1), rng.uniform(13, 27), rng.uniform(.6, .95), 1., 'Mud')
    hx, hy, hz = look.get('head', (0., -4., 168.))
    for x in (-7, -2, 4, 8):
        add('head', (hx + x, hy + 8.5, hz - 6), (0, .25, -1), rng.uniform(18, 34), rng.uniform(.7, 1.1), 1., 'Mud')
    for x in (-5.5, 5.):
        add('head', (hx + x, hy - 7.5, hz - 7), (0, -.1, -1), rng.uniform(9, 17), .7, 1., 'Mud')
    return res


def ribbons(things, first, count):
    """{material: (points, triangles, uv, weights)} of what hangs; first: number of the first of its joints among `count`."""
    out = {}
    for k, (bone, pts, wide, thick, kind) in enumerate(things):
        n = 14
        u = np.linspace(0, 1, n)
        q = fo.way(pts, n, 0 if kind == 'Cloth' else .7, k)
        rag = 1 + .22 * noise(u * 5, 0 * u + k, 0 * u) if kind == 'Cloth' else np.interp(u, [0, 1], [1.25, .45])
        out_ = unit(np.array((pts[0][0], pts[0][1], 0.)) + 1e-6)
        across = unit(np.cross(out_, Z)) if kind == 'Cloth' else unit(np.array((1., .3, 0)))
        if kind == 'Cloth':
            rag = rag * np.where(u > .8, 1 - .75 * (u - .8) / .2 * (.6 + .4 * np.sin(k * 7)), 1)
        p, tri, _ = vr.tube(q, wide * rag, np.maximum(.3, thick * (1 if kind == 'Cloth' else wide) * (1 if kind == 'Cloth' else rag)), across, 0, 10 if kind == 'Cloth' else 7, 2.)
        if kind == 'Cloth':
            p = p + out_ * (1.1 * np.sin(np.arange(len(p)) % 11 * 1.3 + k) * np.repeat(u, 11))[:, None]
        w = np.zeros((len(p), count))
        ring = np.repeat(u * 3, len(p) // n)
        i = np.minimum(ring.astype(int), 2)
        w[np.arange(len(p)), first + 4 * k + i] = 1 - (ring - i)
        w[np.arange(len(p)), first + 4 * k + i + 1] = ring - i
        out.setdefault(kind, []).append((p, tri, fo.coat(p, sl.normals(p, tri), .3, np.clip(.45 + .6 * np.repeat(u, len(p) // n), 0, 1), (k * .37) % 1), w))
    return out


def swing(body, things, p, warm=40):
    """Where all their points are (n, things * 4, 3), while the figure moves as p does; before that its first frame is held for `warm` frames."""
    q = kit.before(p, warm)
    n, m = len(q), len(things)
    at = np.array([body.i[k[0]] for k in things])
    rest = np.array([k[1] for k in things])
    off = rest - body.rest_p[at][:, None]
    turn, place = q.turn[:, at], q.place[:, at]
    want = np.einsum('nkij,kaj->nkai', turn, off) + place[:, :, None]
    down = unit(np.einsum('nkij,j->nki', turn, Z) * .0 + Z)
    del down
    hang = want[:, :, :1] + (rest - rest[:, :1])[None]                                  # as it hangs when nothing moves: straight down, whatever the bone does
    goal = .45 * want + .55 * hang
    long = np.linalg.norm(np.diff(rest, axis=1), axis=2)
    pace = np.gradient(q.gone, axis=0) * FPS
    sub, dt = 5, 1. / FPS / 5
    x = goal[0].copy()
    old, out = x.copy(), []
    rods = [(q.at('thigh_' + s), q.at('calf_' + s), 8.) for s in 'lr'] + [(q.at('calf_' + s), q.at('foot_' + s), 6.) for s in 'lr']
    low = np.array([k[0] == 'pelvis' for k in things])
    for f in range(n):
        g = min(f + 1, n - 1)
        for k in range(sub):
            u = k / sub
            v = (x - old) / dt
            force = np.array((0, 0, -700.)) + 7. * (-.35 * pace[f] - v) + 90. * (goal[f] * (1 - u) + goal[g] * u - x)
            old, x = x, x + (np.clip(v, -900, 900) + force * dt) * dt
            x[:, 0] = want[f, :, 0] * (1 - u) + want[g, :, 0] * u
            for a, b, wide in rods:
                a, b = a[f], b[f]
                y = x[low, 1:]
                w = np.clip((y - a) @ (b - a) / max((b - a) @ (b - a), 1e-6), 0, 1)
                d = y - a - w[..., None] * (b - a)
                far = np.linalg.norm(d, axis=2, keepdims=True)
                x[low, 1:] = y + d * np.maximum(wide - far, 0) / np.maximum(far, 1e-6)
            for j in range(1, 4):
                d = x[:, j] - x[:, j - 1]
                x[:, j] = x[:, j - 1] + d * (long[:, j - 1] / np.maximum(np.linalg.norm(d, axis=1), 1e-6))[:, None]
            x[..., 2] = np.maximum(x[..., 2], 1.2)
        out.append(x.copy())
    out = np.array(out)[warm:]
    return out.reshape(len(p), -1, 3)


# ---------------------------------------------------------------- one kind, all of it
class Kind:
    def __init__(self, name, body):
        self.name, self.body = name, body
        d = self.d = KINDS[name]
        self.look, self.beast = d['look'], d.get('beast')
        moves = dict(d['moves'])
        if not self.beast:
            moves = dict(common(), **kills(name), **moves)
        self.walks, self.told = beast_gaits() if self.beast else gaits(**d['gait'])
        self.mover = (Beast if self.beast else Mud)(body, d['ready'], dict(moves, **self.walks))
        self.moves = moves
        self.rng = np.random.default_rng(self.look['seed'])
        self.things = hanging(body, self.look, self.rng)
        self.joints = kit.BONES + tuple('cloak_%d_%d' % (k, j) for k in range(len(self.things)) for j in range(4)) + ENDS
        self.first = len(kit.BONES)

    def only(self, p, joint):
        w = np.zeros((len(p), len(self.joints)))
        w[:, self.joints.index(joint)] = 1
        return w

    def spread(self, share):
        """Weights over the bones of body_rig.py as weights over the joints here; the parts of the spine belong partly to the hips, partly to the chest."""
        w = np.zeros((len(share), len(self.joints)))
        for i, n in enumerate(self.body.bones):
            if n in kit.BONES:
                w[:, self.joints.index(n)] += share[:, i]
            elif n.startswith('spine_0'):
                up = int(n[-1]) / 5
                w[:, self.joints.index('spine_05')] += share[:, i] * up
                w[:, 0] += share[:, i] * (1 - up)
            elif n.startswith('neck_0'):
                up = .3 if n[-1] == '1' else .75
                w[:, self.joints.index('head')] += share[:, i] * up
                w[:, self.joints.index('spine_05')] += share[:, i] * (1 - up)
            else:
                w[:, self.joints.index('spine_05')] += share[:, i]
        return w

    def held(self, name):
        """(hand at rest, middle of the hilt, where the weapon points, where its edge looks) at rest."""
        d, e = kit.held_axes(self.body.hands[name])
        return self.body.rest_p[self.body.i['hand_' + name]] + self.body.grip[name], d, e

    def back(self, bone, points):
        """Points in the world, as one stands ready, to where they are at rest when they go with the bone."""
        p, _ = self.mover.frames('Idle', [0.])
        i = self.body.i[bone]
        return (points - p.place[0, i]) @ p.turn[0, i] + self.body.rest_p[i]

    def arms(self):
        """(parts, ends): what is in the hands, [(material, points, triangles, uv, joint)], and where its bones are at rest (4, 3)."""
        body, rng, parts = self.body, self.rng, []
        ends = []
        for s in 'rl':  # claws, if nothing else, and the forearm behind them
            h, axes = body.rest_p[body.i['hand_' + s]], body.hands[s]
            ends += [h - axes @ np.array((24., 0, 0)),h + axes @ np.array((21. * self.look.get('claws', 1.), 0, 4.))]
        at, d, e = self.held('r')
        if self.name == 'Drag':
            parts.append(('Iron', *fo.broken_sword(at + 9 * d, d, e, rng), 'hand_r'))
            parts.append(('Mud', *fo.haft([at - 15 * d, at, at + 11 * d], 1.5, rng, 1.).skin(.5), 'hand_r'))
            parts.append(('Iron', *fo.plate(at + 8.5 * d - 11 * e, e, d, [(0, 1.1, 1.5, 1.), (4, 1.4, 1.6, 1.4), (11, 1.7, 1.9, 1.7), (18, 1.4, 1.6, 1.4), (22, 1.1, 1.5, 1.)], .5), 'hand_r'))
            ends[:2] = [at + 12 * d, at + 122 * d]
        elif self.name == 'Lamp':
            wood, core, mid = fo.lamp(at, d, e, rng)
            parts += [('Mud', *wood, 'hand_r'), ('Core', *core, 'hand_r')]
            ends[:2] = [at + 25 * d, mid]
        elif self.name == 'Pole':
            parts.append(('Mud', *fo.haft([at - 95 * d, at - 40 * d + .8 * e, at + 40 * d - .8 * e, at + 110 * d + 1. * e, at + 168 * d], 1.45, rng, 5., 1., 2).skin(.35), 'hand_r'))
            parts.append(('Iron', *fo.plate(at + 162 * d, d, e, [(0, 1.7, 1.7, 1.6), (9, 1.7, 1.7, 1.5), (14, 2.8, 3.6, 1.2), (22, 2.6, 2.2, .9), (36, 1.5, 1.2, .6), (46, .2, .2, .3)], .45), 'hand_r'))
            parts.append(('Iron', *fo.plate(at + 174 * d + 1.5 * e, unit(e + .25 * d), -d, [(0, 1.2, 1.2, 1.1), (7, 1.2, 1.3, .9), (11, 3., .8, .7), (15, 5.4, -3., .4)], .45), 'hand_r'))
            ends[:2] = [at + 60 * d, at + 206 * d]
        elif self.name == 'Slab':
            parts.append(('Mud', *fo.haft([at - 26 * d, at, at + 46 * d], 1.8, rng, 2.).skin(.5), 'hand_r'))
            axes = np.stack([e, np.cross(d, e), d], 1)
            parts.append(('Stone', *fo.stone(at + 45 * d + 5 * e, axes, (15., 4., 10.), rng, 1., 1.1, [((14, 0, 9), (1, 0, .8)), ((-15, 0, -8), (-1, 0, -.6))], False), 'hand_r'))
            ends[:2] = [at + 14 * d, at + 56 * d]
            p, _ = self.mover.frames('Idle', [0.])
            hand = p.at('hand_l')[0]
            n = unit(np.array((.10, -1., .10)))
            up = unit(Z - (Z @ n) * n)
            world = np.stack([np.cross(n, up), n, up], 1)
            q, tri, uv = fo.stone(hand + np.array((-4., -9., -12.)), world, (28., 4.6, 58.), rng, 1.5, 1.2, [((22, 0, 52), (1, 0, 1.3)), ((-27, 0, -50), (-1, 0, -.5))])
            q = self.back('hand_l', q)
            parts.append(('Stone', q, tri, uv, 'hand_l'))
            for z in (-14., 10.):  # held by roots that have grown round it
                ring = [hand + world @ np.array((np.cos(g) * 30.5, np.sin(g) * 7.6, z + 5 * np.sin(2 * g))) + (-4, -9, -12) for g in np.linspace(0, 2 * np.pi, 14)]
                c = fo.haft(ring, 1.2, rng, z)
                a, b, k = c.skin(.4)
                parts.append(('Mud', self.back('hand_l', a), b, k, 'hand_l'))
        elif self.name == 'Twin':
            for s, joint in (('r', 'hand_r'), ('l', 'hand_l')):
                at, d, e = self.held(s)
                f = np.cross(d, e)
                parts.append(('Mud', *fo.haft([at - 13 * d, at, at + 14 * d], 1.7, rng, 2.).skin(.5), joint))
                axes = np.stack([e, f, d], 1)
                parts.append(('Stone', *fo.stone(at + 62 * d, axes, (8.6, 2.2, 54.), rng, .95, .8, [((6., 0, 40), (1, 0, .30)), ((-8, 0, 50), (-.5, 0, 1)), ((8.4, 0, -40), (1, 0, -.25))]), joint))
                k = 0 if s == 'r' else 2
                ends[k:k + 2] = [at + 14 * d, at + 112 * d]
        elif self.name == 'Bearer':
            f = np.cross(d, e)
            axes = np.stack([e, f, d], 1)
            parts.append(('Mud', *fo.haft([at - 34 * d, at, at + 40 * d], 3.2, rng, 2., 1., 4).skin(.8), 'blade_root'))
            parts.append(('Stone', *fo.stone(at + 104 * d, axes, (34., 9., 74.), rng, 1.9, 1.6, [((26, 0, 66), (1, 0, 1.1)), ((-34, 0, 58), (-1, 0, .35)), ((-30, 0, -70), (-1, 0, -1.4)), ((32, 0, -66), (1, 0, -1.))]), 'blade_root'))
            for z in (36., 58., 86.):
                ring = [at + d * (z + 6 * np.sin(2 * g + z)) + e * (np.cos(g) * 35) + f * (np.sin(g) * 11.5) for g in np.linspace(0, 2 * np.pi, 16)]
                parts.append(('Mud', *fo.haft(ring, 1.9, rng, z, 1.1).skin(.6), 'blade_root'))
            ends[:2] = [at + 34 * d, at + 172 * d]
        return parts, np.array(ends)

    def figure(self):
        body, look = self.body, self.look
        clay = fo.body_clay(body, look, self.rng)
        if look.get('hat'):                                                                    # the hat of a boatman, woven out of reeds
            hx, hy, hz = look['head']
            for i in range(26):
                g = 2 * np.pi * i / 26
                s = np.array((np.cos(g), np.sin(g), 0))
                clay.rope(fo.way([(hx, hy + 1, hz + 19), np.array((hx, hy, hz + 13)) + 11 * s, np.array((hx, hy - 1, hz + 5.5 + 1.4 * np.sin(3 * g))) + (23 + 2 * np.sin(i * 5.)) * s], 12, .5, i), np.linspace(1.5, 1.0, 12), 1.)
            for r_, z in ((8, 15.), (14, 11.5), (19.5, 8.)):
                g = np.linspace(0, 2 * np.pi, 30)
                clay.rope(np.stack([hx + r_ * np.cos(g), hy + r_ * np.sin(g), hz + z + 0 * g], 1), .95, .8)
        p, tri, uv = clay.skin(1.)
        share = body.share()
        w = self.spread(fo.nearest(p, body, share))
        low = (step(80., 87., p[:, 2]) * (1 - step(99., 106., p[:, 2])) * (1 - step(5.5, 9.5, np.abs(p[:, 0]))))[:, None]
        w = w * (1 - low) + self.only(p, 'pelvis') * low                                         # its middle does not go with the thighs
        arms, ends = self.arms()
        rest = np.vstack([body.rest_p[[body.i[n] for n in kit.BONES]]] + [k[1] for k in self.things] + [ends])
        groups = {'Mud': [(p, tri, uv, w)]}
        a, b, k, at = fo.fringe(p, uv, look.get('weed', 1100), self.rng)
        groups['Mud'].append((a, b, k, w[at]))
        q, tri, uv = fo.light(look, self.rng)
        w = self.spread(fo.nearest(q, body, share))
        glow = self.only(q, 'spine_05')
        high = step(150., 158., q[:, 2])[:, None]
        groups['Core'] = [(q, tri, uv, glow * (1 - high) + self.only(q, 'head') * high)]
        for kind, a, b, c, joint in arms:
            groups.setdefault(kind, []).append((a, b, c, self.only(a, joint)))
        for kind, rows in ribbons(self.things, self.first, len(self.joints)).items():
            groups.setdefault(kind, []).extend(rows)
        if look.get('cap'):                                                                    # a broken bowl of stone on its head
            hx, hy, hz = look['head']
            c = fo.Clay((hx - 18, hy - 20, hz - 6), (hx + 18, hy + 18, hz + 22), .9)
            c.egg((hx, hy, hz + 3), (12.8, 14., 14.), 0)
            c.egg((hx, hy, hz + 1), (11., 12., 12.4), .8, carve=True)
            c.egg((hx + 9, hy - 12, hz + 12), 7.5, 1., carve=True)
            c.f = np.maximum(c.f, ((hz + 1.5) - (c.lo[2] + c.cell * np.arange(c.n[2]))).astype('f4')[None, None])
            a, b, k = c.skin(.8)
            groups.setdefault('Stone', []).append((a, b, k, self.only(a, 'head')))
        parts = []
        for name, things in groups.items():
            first = np.cumsum([0] + [len(k[0]) for k in things])
            parts.append((name, np.vstack([k[0] for k in things]), np.vstack([k[1] + i for k, i in zip(things, first)]), np.vstack([k[2] for k in things]), np.vstack([k[3] for k in things])))
        return parts, rest

    def clip(self, rest, p, net):
        ids = [self.body.i[n] for n in kit.BONES]
        n, own = len(p), len(self.things) * 4
        turn = np.concatenate([p.turn[:, ids], np.tile(np.eye(3), (n, own, 1, 1)), np.repeat(p.of('hand_r')[:, None], 2, 1), np.repeat(p.of('hand_l')[:, None], 2, 1)], 1)
        ends = [p.at('hand_' + s) + p.of('hand_' + s) @ (rest[k] - self.body.rest_p[self.body.i['hand_' + s]]) for k, s in ((-4, 'r'), (-3, 'r'), (-2, 'l'), (-1, 'l'))]
        return turn, np.concatenate([p.place[:, ids], net, np.stack(ends, 1)], 1)

    def poses(self, wanted=None):
        """{clip: (pose, Move or None, cloth pose before it)}"""
        m, res = self.mover, {}
        for name in self.walks:
            n = round(m.moves[name].long * FPS)
            p, _ = m.frames(name, np.arange(n + 1) * m.moves[name].long / n)
            p.gone[:] = 0
            res[name] = p, None
        if not self.beast:
            for name, (p, k) in knees(m).items():
                res[name] = p, k
            p, _ = fm.fall(m)
            res['Death'] = p, Move((len(p) - 1) / FPS, turn=0., ends=False)
        if self.name == 'Twin':
            m.moves['_D'] = copy.copy(m.moves['Cross'])
            m.moves['_D'] = warp(m.moves['Cross'], [(0, 0), (.36, .30), (.50, .42), (.56, .48), (.72, .62), (1.5, 1.4)], after=('_C', .5))
            res['Flurry'] = in_a_row(m, 'Flurry', (('_A', .78), ('_B', .48), ('_C', .5), ('_D', None)))
            res['Spin'] = whirl(m)
        for name, k in self.moves.items():
            if k is not None and not name.startswith('_') and name not in res:
                res[name] = m.frames(name)[0], k
        if self.name in fg.TAKES:                      # the great ones move as men did who were recorded (foe_mocap.py)
            g = fg.Great(self.name, self.body, m)
            res['Idle'] = g.still, None
            for name in fg.TAKES[self.name]['gaits']:
                p, self.told[name] = g.gait(name)
                res[name] = p, None
            for name in fg.TAKES[self.name]['moves']:
                res[name] = g.take(name)
            if self.name == 'Bearer':
                res['Charge'] = g.charge()
        return {n: v for n, v in res.items() if wanted is None or n in wanted}

    def film(self, rest, name, p, m):
        if m is None:  # it goes round: it swings itself in, then the end is led over into the beginning
            n = len(p) - 1
            pace, _ = self.told.get(name, (0., 0))
            way = dict(Back=(0, 1, 0), Left=(1, 0, 0), Right=(-1, 0, 0)).get(name, (0, -1, 0))
            rounds = 2 if name in ('Idle', 'Dream') else 4
            k = np.concatenate([np.tile(np.arange(n), rounds), [0]])
            q = br.Pose(self.body, p.turn[k], p.place[k], np.arange(len(k))[:, None] / FPS * pace * np.array(way, float))
            net = swing(self.body, self.things, q, 10)
            last, earlier = net[-n - 1:], net[-2 * n - 1:-n]
            w = step(n * .5, n, np.arange(n + 1.))[:, None, None]
            net = last * (1 - w) + earlier * w
        else:
            net = swing(self.body, self.things, p)
        return self.clip(rest, p, net)


def main(words):
    body = br.Body()
    look = words[:1] == ['look']
    names = [n for n in words if n in KINDS] or list(KINDS)
    only = [n for n in words[1:] if n not in KINDS] if look else None
    for name in names:
        k = Kind(name, body)
        parts, rest = k.figure()
        print('%-7s %s; %d joints' % (name, ', '.join('%s %d' % (q[0], len(q[2])) for q in parts), len(k.joints)))
        poses = k.poses(only + ['Idle'] if look else None)
        clips = {n: k.film(rest, n, *v) for n, v in poses.items()}
        if look:
            turn, place = clips['Idle']
            box = (-120, -6, 120, 250) if name != 'Pole' else (-150, -6, 230, 230)
            rows = [kit.seen(parts, k.joints, rest, turn[0], place[0], right, box, 3., PAINTS) for right in ((-1, 0, 0), (-.7, -.7, 0), (0, -1, 0), (1, 0, 0))]
            sl.save(os.path.join(kit.OUT, 'foe_%s.png' % name), sl.side_by_side(rows))
            for n, c in clips.items():
                if n in only:
                    kit.sheet(parts, k.joints, rest, c, 'foe_%s_%s' % (name, n), 9, paints=PAINTS, box=(-130, -6, 130, 260))
            continue
        os.makedirs(HOME, exist_ok=True)
        vr.glb(os.path.join(HOME, 'SK_%s.glb' % name), parts, rest, clips, k.joints)
        kit.note(name, {n: (m, -p.gone[:, 1]) for n, (p, m) in poses.items() if m is not None}, k.told)
        print('        %s' % ', '.join('%s %.2f' % (n, m.long) for n, (_, m) in poses.items() if m is not None))


if __name__ == '__main__':
    main(sys.argv[1:])
