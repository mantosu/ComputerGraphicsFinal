"""How somebody fights: strokes, rolls, falls, for whoever has the bones of body_rig.py. Used by fighter_rig.py (the visitor) and foe_rig.py (all the others).

python -E -X utf8 fight_moves.py Slash1 Heavy ...     draws moves of the visitor into Saved/Visitor/body_<move>.png, with the blade as a line

A move is told by its keys, every channel with its own times:
  hand, left     where a hand is, as seen from its shoulder: degrees to the left of straight ahead, degrees up, share of the arm's length
  blade, blade_l where the weapon in that hand points: degrees to the left, degrees up. Degrees run on past 180, so a swing goes the way it is meant to
  grip           1: the left hand holds the same hilt as the right one
  hips           cm to the left, back and up from standing;  yaw, lean, side: how the hips are turned to the left, bent forward, bent to the left
  twist, bend, tilt   the same for the spine over them
  look           degrees to the left and up that the face is turned from straight ahead
  steps          (from, to, foot, left, ahead, turned out): a foot goes to a place on the ground, counted from where the move began; 'home': to where it stands at the end
  way            how far the whole figure has come, cm ahead
Between the keys everything eases without swinging over; what should swing over has a key for it.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402

FPS = br.FPS
step, unit = br.step, br.unit
X, Y, Z = np.eye(3)
WRIST = np.radians(32.)  # how far the hilt lies slanted in the fist


def ease(keys, t):
    """Values of (time, number...) at times t: through every key, never beyond the two beside it."""
    k = np.array(sorted(keys), float)
    x, y = k[:, 0], k[:, 1:]
    if len(k) == 1:
        return np.repeat(y, len(t), 0)
    h = np.diff(x)[:, None]
    d = np.diff(y, axis=0) / np.maximum(h, 1e-6)
    m = np.zeros_like(y)
    a, b = d[:-1], d[1:]
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    with np.errstate(divide='ignore', invalid='ignore'):
        m[1:-1] = np.where(a * b > 0, (w1 + w2) / (w1 / a + w2 / b), 0)
    t = np.clip(t, x[0], x[-1])
    i = np.clip(np.searchsorted(x, t, 'right') - 1, 0, len(x) - 2)
    u = ((t - x[i]) / (x[i + 1] - x[i]))[:, None]
    hh = h[i]
    return (2 * u ** 3 - 3 * u ** 2 + 1) * y[i] + (u ** 3 - 2 * u ** 2 + u) * hh * m[i] + (3 * u ** 2 - 2 * u ** 3) * y[i + 1] + (u ** 3 - u ** 2) * hh * m[i + 1]


def towards(az, el):
    """Directions from degrees to the left of straight ahead and degrees up."""
    a, e = np.radians(az), np.radians(el)
    return np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], -1)


# How the visitor stands ready
READY = dict(hand=(-22., -60., .90), left=(30., -66., .88), blade=(6., -30.), blade_l=(0., 0.), grip=(0.,), hips=(0., 0., -7.), yaw=(-8.,), lean=(3.,), side=(0.,), twist=(-6.,), bend=(5.,), tilt=(0.,),
             look=(0., -3.), feet=dict(l=(12., 17., 8.), r=(-13., -18., 26.)))  # feet: to the left, ahead, turned out


class Move:
    """keys as told above. More that the game needs to know:
    hits    [(from, to, strength, push, weapon)]: when an edge cuts, how much against an ordinary stroke, how much it shakes; weapon: 'r', 'l', 'b'oth, or 'body'
    chain   from when the next stroke may follow;  free: from when one may do anything else;  turn: until when one still turns to the enemy
    safe    (from, to): nothing touches one;  hold: where a drawn-back stroke waits while it gathers force;  loop: it goes round and round"""

    def __init__(self, long, hits=(), chain=None, free=None, turn=None, safe=None, hold=None, loop=False, steps=(), way=(), base='Stand', ends=True, after=None, **keys):
        self.long, self.hits, self.steps, self.way, self.base, self.ends, self.after, self.keys, self.loop = long, hits, steps, list(way), base, ends, after, keys, loop
        self.free = long if free is None else free
        self.chain = self.free if chain is None else chain
        self.turn = (hits[0][0] if hits else 0.) if turn is None else turn
        self.safe, self.hold = safe or (0., 0.), hold or 0.


class Mover:
    """Makes poses from moves. ready: how one stands between them."""

    def __init__(self, body, ready=READY, moves=None):
        self.body, self.ready, self.moves = body, ready, moves or {}
        self.kept = {}

    def gone(self, move, t):
        return ease([(0., 0.)] + [k for k in move.way if k[0] > 0], t)[:, 0] if move.way else np.zeros(len(t))

    def start(self, move):
        """Channels at the beginning: those of standing ready, or of another move at some time."""
        if not move.after:
            return dict(self.ready)
        name, at = move.after
        other = self.moves[name]
        res = {k: tuple(self.channel(other, k, np.array([at]))[0]) for k in self.ready if k != 'feet'}
        feet, _ = self.feet(other, np.array([at]))
        res['feet'] = {s: tuple(feet[s][0]) for s in 'lr'}
        return res

    def channel(self, move, name, t):
        first = self.start(move)[name]
        keys = [tuple(k) if len(np.atleast_1d(k)) == len(first) + 1 else tuple(k) for k in move.keys.get(name, ())]
        if not keys or keys[0][0] > 0:
            keys = [(0., *first)] + keys
        if move.ends and keys[-1][0] < move.long:
            keys = keys + [(move.long, *self.ready[name])]
        return ease(keys, t)

    def feet(self, move, t):
        """{side: (to the left, ahead of where the figure is now, turned out)}, {side: lift} at times t."""
        way, end = self.gone(move, t), self.gone(move, np.array([move.long]))[0]
        begin = self.start(move)['feet']
        res, lift = {}, {}
        for s in 'lr':
            at = np.repeat(np.array(begin[s])[None], len(t), 0)
            up = np.zeros(len(t))
            now = np.array(begin[s], float)
            for a, b, side, *to in move.steps:
                if side != s:
                    continue
                to = np.array(self.ready['feet'][s]) + (0, end, 0) if to == ['home'] else np.array(to, float)
                u = np.clip((t - a) / (b - a), 0, 1)
                w = u * u * (3 - 2 * u)
                far = np.hypot(*(to - now)[:2])
                at = np.where((t >= a)[:, None], now + w[:, None] * (to - now), at)
                up = np.where((t >= a) & (t <= b), (4. + .10 * far) * np.sin(np.pi * u) ** 1.0, up)
                now = to
            at[:, 1] -= way
            res[s], lift[s] = at, up
        return res, lift

    def frames(self, name, t=None):
        """(pose, {side: (hilt, blade, edge)}) of a move."""
        move = self.moves[name]
        t = np.arange(round(move.long * FPS) + 1) / FPS if t is None else np.asarray(t, float)
        body = self.body
        clip = body.clips[move.base]
        p = clip.seconds(t % ((len(clip) - 1) / FPS))
        c = {k: self.channel(move, k, t) for k in self.ready if k != 'feet'}
        way = self.gone(move, t)
        feet, lift = self.feet(move, t)
        p.gone = np.stack([0 * way, -way, 0 * way], 1)
        n = len(t)

        # ---- hips and spine
        rest = body.rest_p
        hip = p.at('pelvis').copy()
        shift = np.stack([c['hips'][:, 0], c['hips'][:, 1], c['hips'][:, 2]], 1)
        p.move(body.bones, np.zeros(3))
        p.place += (shift + np.stack([-hip[:, 0], -hip[:, 1], 0 * way], 1))[:, None]
        rad = np.radians
        yaw, lean, side = (rad(c[k][:, 0]) for k in ('yaw', 'lean', 'side'))
        whole = br.spin(Z, yaw) @ br.spin(X, lean) @ br.spin(Y, side)
        p.carry('pelvis', whole, p.at('pelvis').copy())
        twist, bend, tilt = (rad(c[k][:, 0]) / 5 for k in ('twist', 'bend', 'tilt'))
        for k in range(1, 6):
            b = 'spine_0%d' % k
            own = br.spin(Z, yaw + twist * k)  # the axes to bend about go with the chest
            turn = own @ br.spin(X, bend) @ br.spin(Y, tilt) @ br.spin(Z, twist) @ own.transpose(0, 2, 1)
            p.carry(b, turn, p.at(b).copy())
        # ---- the face keeps looking ahead
        want = br.spin(Z, rad(c['look'][:, 0])) @ br.spin(X, -rad(c['look'][:, 1]))
        have = p.of('head').copy()
        half = br.mix(np.repeat(np.eye(3)[None], n, 0), want @ have.transpose(0, 2, 1), np.full(n, .45))
        p.carry('neck_01', half, p.at('neck_01').copy())
        have = p.of('head').copy()
        p.carry('head', br.mix(np.repeat(np.eye(3)[None], n, 0), want @ have.transpose(0, 2, 1), np.full(n, .85)), p.at('head').copy())

        # ---- legs
        for s, sign in (('l', 1.), ('r', -1.)):
            f = feet[s]
            out = rad(f[:, 2]) * sign
            sole = rest[body.i['foot_' + s]][2]
            tip = lift[s] / 26.                       # the heel comes up first
            turn = br.spin(Z, out) @ br.spin(X, np.clip(tip, 0, .6))
            goal = np.stack([f[:, 0], -f[:, 1], sole + lift[s]], 1)
            # A foot too far away for its leg rises on its toes
            top = p.at('thigh_' + s)
            reach = .985 * (np.linalg.norm(rest[body.i['calf_' + s]] - rest[body.i['thigh_' + s]]) + np.linalg.norm(rest[body.i['foot_' + s]] - rest[body.i['calf_' + s]]))
            far = np.linalg.norm(goal - top, axis=1)
            heel = np.clip((far - reach + 5.) / 22., 0, 1.) * np.where(lift[s] > 1., .5, 1.)
            turn = turn @ br.spin(X, heel)
            goal = goal + (14. * np.sin(heel))[:, None] * Z
            # and if that is not enough, it is dragged along the ground
            flat = goal - top
            most = np.sqrt(np.maximum(reach ** 2 - flat[:, 2] ** 2, 100.))
            wide = np.linalg.norm(flat[:, :2], axis=1)
            goal[:, :2] = top[:, :2] + flat[:, :2] * np.minimum(1, most / np.maximum(wide, 1e-6))[:, None]
            knee = towards(np.degrees(out) * .8 + 4 * sign, np.zeros(n)) + .12 * Z
            p.limb(s, 'leg', goal, knee, turn)

        return p, self.hold(p, c, t, .6 * (yaw + 5 * twist))

    def hold(self, p, c, t, turned):
        """Puts the arms of p where the channels c want them. turned: how much the chest is turned to the left (radians); elbows go with it. {side: (hilt, blade, edge)}"""
        body, n, rad = self.body, len(t), np.radians
        arms = {}
        for s, sign, what, blade in (('r', -1., 'hand', 'blade'), ('l', 1., 'left', 'blade_l')):
            h, d = c[what], towards(*c[blade].T)
            # The collar bone goes along when the arm is lifted or stretched out
            lift_ = np.clip((h[:, 1] + 20) / 110, 0, 1) * 22 + np.clip(h[:, 2] - .8, 0, .2) * 30
            p.carry('clavicle_' + s, br.spin(Y, rad(-sign * lift_ * .8)), p.at('clavicle_' + s).copy())
            across = np.clip(-sign * h[:, 0] / 90, -.4, 1) * 14
            p.carry('clavicle_' + s, br.spin(Z, rad(-sign * across)), p.at('clavicle_' + s).copy())
            goal = p.at('upperarm_' + s) + (h[:, 2] * body.arm)[:, None] * towards(h[:, 0], h[:, 1])
            arms[s] = [goal, d]
        g = c['grip'][:, 0]
        if g.max() > 0:
            goal = arms['r'][0] - (c['apart'] if 'apart' in c else 12.) * arms['r'][1]  # how far behind the right hand the left one holds it
            arms['l'][0] = arms['l'][0] * (1 - g[:, None]) + goal * g[:, None]
            d = arms['l'][1] * (1 - g[:, None]) + arms['r'][1] * g[:, None]
            arms['l'][1] = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
        res = {}
        for s, sign in (('r', -1.), ('l', 1.)):
            goal, d = arms[s]
            el = np.degrees(np.arcsin(np.clip(unit(goal - p.at('upperarm_' + s))[:, 2], -1, 1)))
            up = step(10., 80., el)[:, None]
            pole = np.array((sign * .60, .55, -.75)) * (1 - up) + np.array((sign * .95, -.35, -.05)) * up
            pole = np.einsum('nij,nj->ni', br.spin(Z, np.broadcast_to(turned, (n,))), pole)
            p.limb(s, 'arm', goal, pole)
            hand, edge = self.fist(p, s, d, t)
            p.turn[:, body.i['hand_' + s]] = hand
            res[s] = (p.at('hand_' + s) + np.einsum('nij,j->ni', hand, body.grip[s]), d, edge)
        return res

    def fist(self, p, s, d, t):
        """The turn of a hand whose weapon points to d (n, 3), and where its edge looks: along the forearm as far as that is possible, and into the stroke while it is fast."""
        body = self.body
        fore = unit(p.at('hand_' + s) - p.at('lowerarm_' + s))
        e = fore - (fore * d).sum(1, keepdims=True) * d
        tip = p.at('hand_' + s) + 90 * d
        v = np.gradient(tip, axis=0) * FPS if len(t) > 2 else np.zeros_like(tip)
        v = v - (v * d).sum(1, keepdims=True) * d
        w = step(250., 900., np.linalg.norm(v, axis=1))[:, None]
        e = unit(e) * np.linalg.norm(e, axis=1, keepdims=True) ** .5 * (1 - .75 * w) + .8 * w * unit(v)
        for _ in range(2 if len(t) > 4 else 0):  # no jerks of the wrist
            e = np.concatenate([e[:1], (e[:-2] + 2 * e[1:-1] + e[2:]) / 4, e[-1:]])
        e = unit(e - (e * d).sum(1, keepdims=True) * d)
        side, ahead = np.cos(WRIST) * d - np.sin(WRIST) * e, np.sin(WRIST) * d + np.cos(WRIST) * e
        axes = body.hands[s]
        now = np.stack([ahead, side, np.cross(ahead, side) * np.linalg.det(axes)], -1)
        return now @ axes.T, e


def bent(mover, name):
    """For the eye that checks: how far the wrist is bent at worst, how far feet slide, how much too far hands reach."""
    p, arms = mover.frames(name)
    fore = unit(p.at('hand_r') - p.at('lowerarm_r'))
    ahead = np.einsum('nij,j->ni', p.of('hand_r'), mover.body.hands['r'][:, 0])
    return np.degrees(np.arccos(np.clip((fore * ahead).sum(1), -1, 1)))


# ---------------------------------------------------------------- the moves of the visitor
def final(hand, blade, bend=14, hips=-21, lean=13):
    """Into somebody who is on their knees: drawn back with both hands, the blade goes in at .62 s, is driven deeper at 1.0, torn out at 1.5 and flicked clean.
    hand, blade: degrees up while it is in; which of them meets whom, and from how far away, final_check.py works out."""
    return Move(2.35, free=2.05, turn=.5, safe=(0., 2.35), way=[(.3, -8), (.50, -6), (.62, 58), (.8, 64), (.96, 64), (1.06, 74), (1.46, 74), (1.66, 46), (2.35, 46)],
                steps=[(.08, .32, 'r', -17, -34, 44), (.42, .64, 'l', 13, 92, 4), (1.48, 1.70, 'l', 13, 58, 8), (1.8, 2.05, 'r', 'home'), (2.05, 2.25, 'l', 'home')],
                hand=[(.3, -92, 6, .56), (.5, -98, 10, .50), (.63, 2, hand, .95), (.8, -2, hand - 1, .97), (.96, -4, hand, .93), (1.06, 0, hand - 1, .99), (1.42, -2, hand, .96), (1.58, -52, 6, .66), (1.72, -84, 4, .74), (1.92, -84, -44, .97), (2.08, -66, -50, .94)],
                blade=[(.3, -6, blade * .5), (.5, -4, blade * .8), (.63, 0, blade), (.8, 2, blade), (.96, 2, blade), (1.06, 0, blade), (1.42, 2, blade), (1.58, 4, blade * .7), (1.72, -30, 24), (1.92, -86, -38), (2.08, -72, -44)],
                grip=[(.1, 0), (.3, 1), (1.46, 1), (1.62, 0)], left=[(.3, 14, -6, .84), (1.5, 10, -6, .74), (1.72, 46, -30, .84)],
                hips=[(.45, -3, 11, -12), (.66, 2, -11, hips), (.96, 2, -9, hips + 2), (1.06, 2, -14, hips - 3), (1.42, 2, -13, hips - 2), (1.62, -2, 8, -11), (1.9, 0, 2, -9)], yaw=[(.45, -46), (.68, 22), (1.42, 25), (1.62, -22), (1.92, -8)],
                twist=[(.45, -34), (.68, 20), (1.42, 23), (1.62, -26), (1.92, -10)], bend=[(.45, 2), (.68, bend), (.96, bend - 3), (1.06, bend + 5), (1.42, bend + 3), (1.62, -4), (1.9, 6)], lean=[(.45, 1), (.68, lean), (1.42, lean + 2), (1.62, -2), (1.9, 4)],
                look=[(.68, 0, -10), (1.42, 0, -14), (1.9, 0, -8)])


def thrust(k):
    """final() for a chest at any height: k -1 down to what crawls, 0 a kneeling man, 1 up to a giant, and whatever lies between or a little beyond."""
    low, mid, high = (np.array(v, float) for v in ((-40, -45, 28, -27, 18), (-20, -26, 14, -21, 13), (8, 9, 6, -13, 9)))
    return final(*(mid + (k * (high - mid) if k > 0 else -k * (low - mid))))


# Run through from behind while one stands: thrown open over the blade, driven up on it at .40, let go at .90, and then some steps ahead, bent over, until the feet hold again
STABBED = Move(2.3, free=1.95, turn=0., safe=(0., 2.2), way=[(.90, 0), (1.10, 22), (1.50, 74), (2.3, 80)], steps=[(.96, 1.20, 'r', -15, 58, 26), (1.20, 1.46, 'l', 14, 96, 10), (1.70, 1.94, 'r', 'home'), (1.96, 2.16, 'l', 'home')],
               hips=[(.08, 0, -11, -7), (.34, 0, -7, -13), (.45, 0, -15, -3), (.84, 0, -8, -14), (.98, 0, -2, -20), (1.5, 0, -2, -26), (1.8, 0, 0, -14)], bend=[(.08, -28), (.34, -10), (.45, -34), (.84, -8), (.98, 30), (1.5, 40), (1.85, 18)],
               lean=[(.08, -4), (.45, -6), (.84, 0), (1.0, 18), (1.5, 20), (1.85, 7)], look=[(.08, -8, 36), (.34, 6, 14), (.45, -10, 42), (.84, 4, 6), (1.0, 0, -30), (1.5, 0, -26), (1.9, 0, 0)], twist=[(.08, 12), (.34, 0), (.45, 10), (.84, 0)], side=[(.2, 3), (.6, -3), (.98, 0)],
               hand=[(.09, -96, -8, .84), (.32, -70, -38, .84), (.46, -102, 0, .88), (.84, -60, -52, .86), (1.05, -40, -64, .88), (1.6, -36, -66, .88)], blade=[(.09, -84, 24), (.34, -50, -8), (.46, -90, 28), (.84, -36, -26), (1.1, -18, -44), (1.6, -14, -44)],
               left=[(.09, 98, -6, .84), (.30, 40, -36, .60), (.46, 104, 4, .86), (.84, 22, -34, .52), (1.05, 16, -40, .50), (1.6, 18, -46, .56)])

VISITOR = {
    # From the right above to the left below, with a step of the left foot into it
    'Slash1': Move(1.06, hits=[(.34, .50, 1., 1., 'r')], chain=.60, free=.80, turn=.34, way=[(.16, 6), (.34, 46), (.48, 72), (.62, 78), (1.06, 78)],
                   steps=[(.12, .37, 'l', 13, 100, 6), (.56, .86, 'r', 'home'), (.86, 1.02, 'l', 'home')],
                   hand=[(.13, -66, 2, .72), (.27, -122, 30, .80), (.35, -78, 16, .97), (.42, -14, -6, 1.), (.50, 46, -24, .95), (.62, 74, -36, .84), (.74, 66, -42, .80)],
                   blade=[(.13, -62, 28), (.27, -158, 42), (.35, -98, 18), (.42, -14, -8), (.50, 74, -22), (.62, 122, -26), (.74, 112, -30)],
                   left=[(.27, 36, -10, .62), (.45, 78, -30, .70), (.64, 84, -44, .74)],
                   hips=[(.26, -2, 5, -9), (.44, 2, -7, -14), (.64, 1, -5, -12)], yaw=[(.27, -34), (.46, 20), (.62, 26)], twist=[(.28, -40), (.47, 26), (.62, 32)],
                   bend=[(.27, 0), (.46, 13), (.62, 12)], lean=[(.27, 1), (.46, 8), (.62, 7)], tilt=[(.27, -7), (.46, 7), (.62, 5)]),
    # Back again, from the left to the right, rising a little
    'Slash2': Move(1.04, after=('Slash1', .62), hits=[(.27, .43, 1.05, 1., 'r')], chain=.55, free=.78, turn=.27, way=[(.10, 5), (.28, 42), (.42, 68), (.55, 74), (1.04, 74)],
                   steps=[(.06, .30, 'r', -15, 72, 20), (.54, .82, 'l', 'home'), (.82, 1.0, 'r', 'home')],
                   hand=[(.16, 92, -20, .74), (.27, 74, -12, .86), (.35, 6, -4, 1.), (.43, -62, 6, .98), (.55, -96, 12, .88), (.68, -92, 2, .80)],
                   blade=[(.16, 168, -10), (.27, 110, -10), (.35, 8, -5), (.43, -88, 6), (.55, -140, 16), (.68, -132, 10)],
                   left=[(.18, 50, -34, .55), (.38, 92, -24, .72), (.58, 96, -40, .78)],
                   hips=[(.18, 2, 2, -13), (.38, -2, -8, -15), (.58, -2, -6, -12)], yaw=[(.17, 34), (.38, -18), (.56, -28)], twist=[(.18, 38), (.39, -24), (.56, -34)],
                   bend=[(.18, 12), (.38, 10), (.56, 6)], lean=[(.18, 6), (.38, 8), (.56, 4)], tilt=[(.18, 6), (.38, -5), (.56, -6)]),
    # Both hands on the hilt, over the head and down
    'Slash3': Move(1.42, after=('Slash2', .56), hits=[(.44, .58, 1.45, 1.7, 'r')], chain=.95, free=1.05, turn=.42, way=[(.2, 6), (.42, 60), (.56, 104), (.7, 110), (1.42, 110)],
                   steps=[(.16, .47, 'l', 13, 128, 4), (.62, .84, 'r', -14, 70, 24), (1.02, 1.28, 'r', 'home'), (1.2, 1.38, 'l', 'home')],
                   hand=[(.18, -78, 40, .66), (.32, -34, 82, .72), (.42, -14, 58, .86), (.50, -4, 4, .96), (.57, 4, -36, .92), (.72, 6, -46, .88), (.95, 2, -44, .86)],
                   blade=[(.18, -170, 34), (.32, -182, 26), (.42, -182, 88), (.421, -2, 92), (.50, -2, 12), (.57, 0, -26), (.72, 2, -33), (.95, 2, -30)],
                   grip=[(.1, 0), (.26, 1), (1.0, 1), (1.2, 0)], left=[(.2, 10, 30, .6), (1.1, 26, -40, .7)],
                   hips=[(.30, 0, 4, -5), (.52, 1, -10, -22), (.72, 1, -9, -21), (.95, 0, -7, -18)], yaw=[(.30, -12), (.54, 4), (.95, 2)], twist=[(.30, -16), (.54, 6), (.95, 4)],
                   bend=[(.31, -13), (.54, 25), (.74, 27), (.95, 24)], lean=[(.31, -3), (.54, 14), (.95, 13)], look=[(.31, 0, 0), (.6, 0, 6), (.95, 0, 4)]),
    # Gathered behind the right shoulder for as long as one likes, then all of it at once
    'Heavy': Move(1.72, hits=[(.68, .86, 1.9, 2.4, 'r')], chain=1.24, free=1.34, turn=.62, hold=.52, way=[(.3, -8), (.52, -10), (.68, 34), (.84, 92), (1.0, 100), (1.72, 100)],
                  steps=[(.10, .34, 'r', -17, -34, 40), (.56, .76, 'l', 14, 122, 4), (.94, 1.2, 'r', -15, 62, 26), (1.36, 1.58, 'r', 'home'), (1.52, 1.68, 'l', 'home')],
                  hand=[(.22, -40, 20, .62), (.40, -66, 36, .66), (.52, -70, 38, .66), (.62, -58, 40, .78), (.70, -26, 18, .95), (.78, 8, -18, .98), (.86, 40, -42, .92), (1.02, 56, -52, .86), (1.26, 50, -52, .84)],
                  blade=[(.22, -60, 74), (.40, -140, 40), (.52, -152, 30), (.62, -138, 44), (.70, -62, 38), (.78, 14, -10), (.86, 70, -34), (1.02, 108, -38), (1.26, 98, -36)],
                  grip=[(.06, 0), (.24, 1), (1.12, 1), (1.40, 0)], left=[(.2, 0, -20, .6), (1.36, 34, -50, .75)],
                  hips=[(.34, -4, 11, -14), (.52, -5, 13, -17), (.78, 4, -10, -22), (1.0, 4, -9, -22), (1.24, 2, -6, -18)],
                  yaw=[(.36, -38), (.52, -44), (.80, 26), (1.0, 32), (1.24, 26)], twist=[(.36, -26), (.52, -30), (.82, 30), (1.0, 36), (1.24, 30)],
                  bend=[(.40, 2), (.52, 3), (.80, 24), (1.0, 28), (1.24, 24)], lean=[(.40, 0), (.80, 12), (1.24, 11)], tilt=[(.40, -8), (.52, -9), (.82, 10), (1.24, 7)]),
    # Out of a run: the point first
    'Lunge': Move(1.16, hits=[(.26, .44, 1.25, 1.2, 'r')], chain=.72, free=.88, turn=.24, way=[(.12, 40), (.28, 118), (.42, 172), (.56, 184), (1.16, 184)],
                  steps=[(0., .10, 'r', -13, 32, 18), (.08, .30, 'l', 13, 196, 4), (.62, .90, 'r', 'home'), (.90, 1.08, 'l', 'home')],
                  hand=[(.10, -84, -30, .60), (.20, -88, -22, .56), (.29, -22, -4, .92), (.38, 2, 2, 1.), (.52, 4, 0, .98), (.70, -6, -26, .84)],
                  blade=[(.10, -8, 0), (.20, -4, 2), (.29, 0, 2), (.38, 1, 2), (.52, 3, -2), (.70, 2, -14)],
                  left=[(.2, 50, 0, .6), (.38, 122, -18, .86), (.54, 118, -30, .84)],
                  hips=[(.18, -1, 3, -12), (.36, 1, -14, -26), (.54, 1, -13, -25), (.8, 0, -4, -12)], yaw=[(.18, -36), (.36, 30), (.54, 32)], twist=[(.18, -24), (.36, 26), (.54, 26)],
                  bend=[(.18, 8), (.36, 13), (.54, 12)], lean=[(.18, 8), (.36, 18), (.54, 16)]),
    # Up out of a roll
    'RollCut': Move(1.0, hits=[(.24, .40, 1., 1., 'r')], chain=.58, free=.76, turn=.24, way=[(.24, 34), (.40, 58), (1.0, 62)],
                    steps=[(.05, .28, 'r', -14, 66, 20), (.50, .78, 'l', 'home'), (.80, .96, 'r', 'home')],
                    hand=[(.12, 60, -60, .70), (.22, 46, -52, .80), (.31, 0, -16, 1.), (.40, -46, 24, .97), (.52, -72, 44, .86), (.64, -70, 30, .78)],
                    blade=[(.12, 130, -46), (.22, 96, -48), (.31, 2, -12), (.40, -70, 40), (.52, -128, 62), (.64, -120, 50)],
                    left=[(.2, 34, -50, .6), (.4, 94, -30, .74)], hips=[(.14, 2, -2, -30), (.34, -1, -8, -15), (.54, -1, -5, -9)],
                    yaw=[(.16, 26), (.38, -20), (.54, -26)], twist=[(.16, 30), (.38, -22), (.54, -28)], bend=[(.16, 26), (.38, 6), (.54, 0)], lean=[(.16, 14), (.38, 5), (.54, 2)]),
    # Into the chest of a kneeling man; up into that of a giant; down into what crawls
    'Riposte': final(-20, -26),
    'RiposteHigh': final(8, 9, 6, -13, 9),
    'RiposteLow': final(-40, -45, 28, -27, 18),
    'RiposteBack': thrust(.45),                    # into the back of a man who stands
    'Drink': Move(1.62, free=1.36, turn=0., way=[],
                  left=[(.22, 26, -70, .60), (.40, 6, -40, .52), (.60, -22, 22, .50), (.98, -23, 27, .47), (1.2, 8, -30, .56)], blade_l=[(.3, 0, 60), (.55, 60, 60), (.7, 96, 38), (.98, 104, 28), (1.2, 20, 50)],
                  look=[(.40, 0, -4), (.66, 0, 20), (1.0, 0, 26), (1.22, 0, 0)], bend=[(.40, 6), (.66, -4), (1.0, -6), (1.25, 5)], hips=[(.7, 0, 2, -6)], twist=[(.5, -10), (1.0, -12)],
                  hand=[(.5, -34, -62, .88), (1.1, -34, -62, .88)], blade=[(.5, -8, -44), (1.1, -8, -44)]),
    'Hurt': Move(.62, free=.44, turn=0., way=[(.08, -10), (.24, -30), (.62, -34)], steps=[(.06, .24, 'r', -16, -52, 30), (.34, .56, 'l', 'home')],
                 hand=[(.10, -58, -30, .82), (.26, -52, -38, .84)], blade=[(.10, -24, 4), (.26, -20, -10)], left=[(.10, 64, -20, .72), (.26, 56, -40, .78)],
                 hips=[(.09, 0, 5, -8), (.24, 0, 7, -13)], bend=[(.08, -12), (.22, 16), (.40, 10)], lean=[(.08, -7), (.24, 4)], twist=[(.09, 16), (.24, 6)], tilt=[(.09, 8), (.24, -2)],
                 look=[(.08, -14, 14), (.24, -4, -14)]),
    'HurtHard': Move(1.5, free=1.22, turn=0., safe=(.01, 1.1), way=[(.10, -30), (.30, -120), (.5, -150), (1.5, -150)],
                     steps=[(.02, .20, 'r', -18, -70, 34), (.16, .36, 'l', 18, -120, 14), (.30, .52, 'r', -19, -186, 40), (1.04, 1.26, 'l', 'home'), (1.24, 1.42, 'r', 'home')],
                     hand=[(.12, -76, 10, .86), (.34, -70, -30, .84), (.60, -46, -66, .90), (1.0, -42, -66, .90)], blade=[(.12, -50, 34), (.34, -60, 6), (.60, -14, -52), (1.0, -12, -50)],
                     left=[(.12, 84, 14, .84), (.34, 80, -20, .80), (.60, 40, -52, .66), (1.0, 36, -52, .68)],
                     hips=[(.12, 0, 9, -5), (.34, 0, 10, -18), (.60, 0, 2, -40), (1.0, 0, 0, -38), (1.24, 0, 0, -16)], bend=[(.10, -22), (.30, 4), (.58, 34), (1.0, 32)], lean=[(.10, -14), (.34, 0), (.60, 18), (1.0, 17)],
                     twist=[(.12, 22), (.6, 8), (1.0, 6)], look=[(.10, -16, 22), (.42, 0, -22), (1.0, 0, 2)]),
    'Stabbed': STABBED,
    # The same from before, while one is still down from HurtHard
    'Pierced': Move(2.3, after=('HurtHard', .9), free=1.95, turn=0., safe=(0., 2.2), steps=[(1.50, 1.76, 'l', 'home'), (1.74, 2.0, 'r', 'home')],
                    hips=[(.08, 0, 7, -33), (.36, 0, 2, -38), (.45, 0, 10, -31), (.84, 0, 4, -39), (.96, 0, -7, -41), (1.4, 0, -4, -41), (1.85, 0, 0, -16)], bend=[(.08, -6), (.34, 16), (.45, -10), (.84, 14), (.96, 44), (1.4, 40), (1.85, 14)],
                    lean=[(.08, 0), (.34, 5), (.45, -4), (.84, 4), (.96, 20), (1.4, 18), (1.85, 6)], look=[(.08, -8, 34), (.34, 6, 6), (.45, -10, 38), (.84, 4, 2), (.96, 0, -38), (1.4, 0, -28), (1.9, 0, 0)], twist=[(.08, 10), (.34, -4), (.45, 8), (.84, -2), (.96, 0)],
                    hand=[(.09, -84, -20, .82), (.32, -56, -48, .84), (.46, -88, -14, .86), (.84, -50, -60, .88), (1.0, -40, -68, .90), (1.5, -36, -68, .90)], left=[(.09, 84, -16, .80), (.30, 14, -24, .56), (.46, 20, -14, .56), (.84, 12, -26, .55), (1.0, 40, -56, .74), (1.5, 34, -56, .74)],
                    blade=[(.09, -70, 20), (.34, -40, -10), (.46, -76, 24), (.84, -30, -30), (1.1, -14, -48), (1.5, -12, -46)]),
    # Down on one knee before a lamp, a hand held out to it; it stays there
    'Kneel': Move(1.5, free=1.5, ends=False, turn=0., steps=[(.12, .48, 'l', 12, 30, 6), (.30, .72, 'r', -13, -44, 14)],
                  hips=[(.5, 0, 2, -26), (.95, 1, 2, -46), (1.5, 1, 2, -47)], bend=[(.5, 12), (.95, 15), (1.5, 13)], lean=[(.95, 9), (1.5, 8)], twist=[(.95, -14), (1.5, -14)], yaw=[(.95, 6), (1.5, 6)],
                  hand=[(.5, -30, -62, .90), (1.0, -34, -66, .97), (1.5, -34, -66, .97)], blade=[(.5, -10, -46), (1.0, -8, -20), (1.5, -8, -20)],
                  left=[(.5, 26, -50, .7), (.95, 10, -10, .84), (1.25, 8, -6, .90), (1.5, 10, -14, .84)], blade_l=[(.9, 80, 10), (1.5, 80, 10)], look=[(.95, 6, -8), (1.5, 4, -12)]),
    'Rise': Move(1.2, after=('Kneel', 1.5), free=1.0, turn=0., steps=[(.35, .74, 'r', 'home'), (.80, 1.06, 'l', 'home')], hips=[(.2, 0, -4, -45), (.7, 0, -1, -12)], bend=[(.25, 20), (.7, 8)], lean=[(.25, 14), (.7, 5)]),
    # A hop back, when nobody says where to
    'Hop': Move(.62, free=.44, turn=0., safe=(.0, .27), way=[(.07, 8), (.20, -96), (.32, -164), (.46, -178), (.62, -178)], steps=[(.04, .30, 'r', -17, -196, 30), (.10, .36, 'l', 13, -158, 10), (.42, .58, 'r', 'home'), (.46, .60, 'l', 'home')],
                hips=[(.07, 0, -2, -20), (.20, 0, -6, -6), (.35, 0, 2, -24), (.46, 0, 0, -16)], bend=[(.07, 16), (.20, 14), (.36, 24), (.48, 10)], lean=[(.07, 8), (.22, 12), (.36, 12)],
                hand=[(.20, -48, -34, .82), (.36, -56, -44, .84)], blade=[(.20, -30, 2), (.36, -30, -22)], left=[(.20, 52, -22, .72), (.36, 48, -46, .70)]),
    # Off the ground; it waits at .70 until there is ground again, and leap() draws the legs up
    'Jump': Move(1.5, free=1.5, turn=0., hold=.70, hips=[(.05, 0, -2, -13), (.16, 0, -3, 3), (.40, 0, 0, -5), (.70, 0, -2, -6)], bend=[(.05, 18), (.18, 2), (.40, 16), (.70, 13)], lean=[(.05, 9), (.18, 5), (.40, 8), (.70, 9)],
                 hand=[(.10, -44, -52, .84), (.26, -72, -20, .86), (.48, -70, -30, .84), (.70, -56, -42, .86)], blade=[(.10, -24, -20), (.26, -46, 8), (.48, -44, 0), (.70, -30, -16)],
                 left=[(.10, 34, -40, .74), (.26, 74, -4, .82), (.48, 72, -18, .82), (.70, 52, -34, .80)], look=[(.2, 0, 4), (.45, 0, -8), (.70, 0, -14)]),
    'Land': Move(.50, free=.17, chain=.12, turn=0., hips=[(0, 0, -2, -12), (.07, 0, -3, -27), (.20, 0, -2, -19)], bend=[(0, 14), (.08, 26), (.22, 16)], lean=[(0, 8), (.08, 13), (.22, 8)],
                 hand=[(0, -56, -42, .86), (.09, -44, -60, .88)], blade=[(0, -30, -16), (.09, -16, -38)], left=[(0, 52, -34, .80), (.09, 42, -58, .82)], look=[(.08, 0, -12)]),
    # The blade across before the chest, both hands on it, for as long as one likes. The legs go where they want
    'Guard': Move(.60, free=0., chain=0., turn=0., hold=.22, grip=[(.18, 1), (.22, 1)], hand=[(.10, -6, -34, .70), (.20, 10, -24, .60), (.22, 10, -24, .60)], blade=[(.10, 34, 26), (.20, 66, 44), (.22, 66, 44)],
                  hips=[(.2, 0, 3, -15)], bend=[(.2, 9)], lean=[(.2, 5)], yaw=[(.2, -16)], twist=[(.2, 6)], look=[(.2, 0, -4)]),
    'GuardHit': Move(.70, after=('Guard', .22), free=.20, chain=.20, turn=0., grip=[(.40, 1)], hand=[(.05, 16, -12, .44), (.12, 14, -16, .47), (.30, 10, -24, .60), (.40, 10, -24, .60)], blade=[(.05, 82, 62), (.14, 60, 38), (.30, 66, 44), (.40, 66, 44)],
                     hips=[(.06, 0, 9, -18), (.30, 0, 3, -15), (.40, 0, 3, -15)], bend=[(.06, 0), (.16, 14), (.30, 9)], lean=[(.06, -3), (.30, 5)], look=[(.06, 0, 6), (.30, 0, -4)]),
    # Against a door, or a bar that has rusted into its hold
    'Push': Move(2.1, free=1.9, turn=0., way=[(.5, 8), (1.5, 62), (2.1, 66)], steps=[(.10, .40, 'r', -14, -28, 26), (.74, 1.06, 'l', 13, 62, 6), (1.36, 1.7, 'r', 'home'), (1.7, 1.96, 'l', 'home')],
                 left=[(.35, 12, -4, .74), (.7, 8, 2, .72), (1.3, 6, 2, .96), (1.6, 14, -30, .8)], hand=[(.35, -12, -8, .72), (.7, -8, -4, .70), (1.3, -6, -2, .93), (1.6, -20, -46, .86)],
                 blade=[(.35, 30, 48), (1.3, 30, 48), (1.7, 6, -26)], hips=[(.6, 0, 6, -16), (1.2, 0, -10, -18), (1.6, 0, 0, -9)], bend=[(.5, 12), (1.2, 20), (1.6, 7)], lean=[(.5, 8), (1.2, 18), (1.6, 5)]),
    'Take': Move(1.15, free=.95, turn=0., steps=[(.08, .32, 'l', 12, 32, 6), (.84, 1.08, 'l', 'home')], hips=[(.44, 0, -4, -36), (.62, 0, -4, -36)], bend=[(.44, 34), (.62, 34)], lean=[(.44, 22), (.62, 22)],
                 left=[(.40, 14, -50, .95), (.60, 8, -52, .97), (.85, 16, -30, .6)], look=[(.44, 6, -30), (.62, 6, -30)]),
}


def leap(p):
    """The legs of 'Jump': drawn up while one flies, the left one more and ahead, and stretched out again for the ground. The capsule of the game goes up, not the pose."""
    t = np.arange(len(p)) / FPS
    up = step(.05, .26, t) * (1 - step(.44, .70, t))
    for s, sign, high, back, heel in (('l', 1., 40., -16., .25), ('r', -1., 30., 26., .95)):
        goal = p.at('foot_' + s) + up[:, None] * np.array((0., back, high))
        p.limb(s, 'leg', goal, np.array((sign * .12, -1., .25)), br.spin(X, heel * up) @ p.of('foot_' + s))
    return p


def roll(mover, long=.80, way=390.):
    """Head over heels ahead: down on the hands, over the back, up on the feet. It does not go with keys alone, for the whole body turns once round."""
    t = np.arange(round(long * FPS) + 1) / FPS
    body = mover.body
    mover.moves['_tuck'] = Move(long, hips=[(.10, 0, -10, -34), (.62, 0, -10, -34), (long, 0, 0, -7)], bend=[(.12, 52), (.50, 58), (.66, 22), (long, 5)], lean=[(.12, 24), (.5, 26), (.66, 12), (long, 3)], twist=[(.15, 10), (.5, 10)],
                                hand=[(.12, -34, -28, .80), (.24, -40, -46, .74), (.55, -38, -50, .74)], blade=[(.12, -50, -8), (.24, -78, -30), (.55, -60, -34)],
                                left=[(.12, 22, -20, .86), (.24, 20, -50, .6), (.55, 26, -52, .6)], look=[(.12, 0, -40), (.45, 0, -52), (.66, 0, -10)], yaw=[(.15, -4), (.6, -4)])
    p, _ = mover.frames('_tuck', t)
    tuck = step(.02, .16, t) * (1 - step(.52, .70, t))
    for s, sign in (('l', 1.), ('r', -1.)):  # the knees come to the chest
        hip = p.at('thigh_' + s)
        chest = p.of('spine_03')
        goal = hip + np.einsum('nij,j->ni', chest, np.array((sign * 2., -20., -26. if s == 'l' else -20.)))
        away = np.einsum('nij,j->ni', chest, np.array((sign * .12, -1., .35)))
        now, turn = p.at('foot_' + s).copy(), p.of('foot_' + s).copy()
        q = p.copy()
        q.limb(s, 'leg', now * (1 - tuck[:, None]) + goal * tuck[:, None], (away.T * tuck + np.array((sign * .1, -1., .1))[:, None] * (1 - tuck)).T,
               br.mix(turn, p.of('pelvis') @ br.spin(X, np.full(len(t), .5)), tuck))
        p = q
    a = 2 * np.pi * np.interp(t, [0, .06, .16, .30, .44, .56, .64, long], [0, .02, .16, .44, .72, .92, 1., 1.])
    a = np.convolve(np.pad(a, 1, 'edge'), (.25, .5, .25), 'valid')
    ball = (p.at('pelvis') * .55 + p.at('spine_05') * .45)
    turn = br.spin(X, a)
    p.carry('pelvis', turn, ball.copy())
    # Whatever is lowest lies on the ground: a limb's bone lies some centimetres under its skin
    thick = np.array([dict(pelvis=15., head=13., neck_01=8., neck_02=8.).get(n, 14. if n.startswith('spine') else 9. if n.startswith(('clav', 'upper', 'thigh')) else 6. if n.startswith(('calf', 'lower')) else 5.) for n in body.bones])
    for n in ('foot_l', 'foot_r'):
        thick[body.i[n]] = body.rest_p[body.i[n]][2]
    for n in ('ball_l', 'ball_r'):
        thick[body.i[n]] = body.rest_p[body.i[n]][2]
    low = (p.place[:, :, 2] - thick).min(1)
    low = np.convolve(np.pad(low, 1, 'edge'), (.2, .6, .2), 'valid')
    p.place[:, :, 2] -= low[:, None]
    along = way * np.interp(t, [0, .08, .30, .55, .70, long], [0, .05, .50, .90, .98, 1.])
    along = np.convolve(np.pad(along, 1, 'edge'), (.25, .5, .25), 'valid')
    p.gone = np.stack([0 * t, -along, 0 * t], 1)
    del mover.moves['_tuck']
    return p


def fall(mover, long=2.6):
    """Struck, down on both knees, and then on the face: (pose, how far it has toppled (n,))."""
    t = np.arange(round(long * FPS) + 1) / FPS
    mover.moves['_fall'] = Move(long, ends=False, steps=[(.26, .60, 'r', -13, -40, 4), (.44, .84, 'l', 13, -36, 4)],
                                hips=[(.10, 0, 8, -8), (.40, 0, 4, -20), (.92, 0, -4, -46), (long, 0, -4, -46)], bend=[(.10, -18), (.42, 6), (.98, 26), (1.25, 22), (1.62, 6), (long, 4)], lean=[(.10, -8), (.90, 8), (1.2, 5), (1.62, 0)],
                                twist=[(.10, 18), (.5, 4), (1.2, -6), (long, -10)], tilt=[(.10, 6), (.6, -4), (1.2, 4)], yaw=[(.5, -2), (long, 0)], side=[(.9, 0), (long, 3)], look=[(.10, -12, 16), (.5, 0, -10), (1.0, 6, -40), (1.6, 40, -30), (long, 50, -20)],
                                hand=[(.12, -64, -20, .84), (.40, -46, -52, .86), (1.0, -30, -78, .92), (1.35, -34, -60, .90), (1.62, -40, -10, .94), (long, -44, -7, .96)],
                                blade=[(.12, -40, 20), (.40, -20, -30), (1.0, -34, -14), (1.35, -40, -6), (1.62, -52, 0), (long, -56, 0)],
                                left=[(.12, 74, -4, .80), (.45, 40, -46, .70), (1.0, 14, -72, .84), (1.4, 16, -40, .80), (1.62, 60, -8, .74), (long, 66, -8, .76)])
    m = mover.moves['_fall']
    p, _ = mover.frames('_fall', t)
    down = step(.45, .95, t)
    for side, sign in (('l', 1.), ('r', -1.)):   # the shins lie down, the toes stay behind
        turn = br.spin(X, 1.15 * down) @ p.of('foot_' + side)
        p.limb(side, 'leg', p.at('foot_' + side) + (4.5 * down)[:, None] * Z, np.array((sign * .16, -1., -.35)), turn)
    a = np.radians(np.interp(t, [0, 1.10, 1.28, 1.46, 1.58, 1.68, 1.80, long], [0, 0, 12, 46, 80, 77, 80, 80.5]))
    a = np.convolve(np.pad(a, 1, 'edge'), (.2, .6, .2), 'valid')
    knees = (p.at('calf_l') + p.at('calf_r')) / 2
    lower = [n for n in mover.body.bones if n.startswith(('calf', 'foot', 'ball'))]
    upper = [n for n in mover.body.below['pelvis'] if n not in lower]
    p.carry('pelvis', br.spin(X, a), knees.copy(), upper)
    trunk = [mover.body.i[n] for n in upper if not n.startswith(('hand', 'lower', 'thigh'))]
    low = np.minimum((p.place[:, trunk, 2] - 11.).min(1), 0)
    p.place[:, [mover.body.i[n] for n in upper if not n.startswith('thigh')], 2] -= low[:, None]
    c = {k: mover.channel(m, k, t) for k in mover.ready if k != 'feet'}
    mover.hold(p, c, t, np.zeros(len(t)))
    for side in 'lr':
        k = mover.body.i['hand_' + side]
        p.place[:, k, 2] = np.maximum(p.place[:, k, 2], 5.)
    p.gone[:] = 0
    del mover.moves['_fall']
    return p, a


def with_blade(p, arms, long=92.):
    """For sheet(): the weapons as lines."""
    def more(f):
        u = np.linspace(-14, long, 160)[:, None]
        res = [(arms['r'][0][f] + u * arms['r'][1][f], (250., 235, 160))]
        e = np.linspace(0, 9, 14)[:, None]
        for k in np.linspace(5, long, 14):
            res.append((arms['r'][0][f] + k * arms['r'][1][f] + e * arms['r'][2][f], (120., 235, 160)))
        return res
    return more


if __name__ == '__main__':
    me = br.Body()
    m = Mover(me, READY, VISITOR)
    for one in sys.argv[1:] or VISITOR:
        if one == 'Roll':
            br.sheet(me, roll(m), one, 14)
            continue
        pose, held = m.frames(one)
        pose = leap(pose) if one == 'Jump' else pose
        wrist = bent(m, one)
        print('%-9s %.2f s, goes %.0f cm, the wrist is bent by %.0f degrees at most (frame %d)' % (one, VISITOR[one].long, -pose.gone[-1, 1], wrist.max(), wrist.argmax()))
        br.sheet(me, pose, one, 14, with_blade(pose, held))
