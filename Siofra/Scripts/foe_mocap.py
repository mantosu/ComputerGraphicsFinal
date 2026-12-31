"""The strokes of the great foes out of motions recorded from people (mixamo.py). Used by foe_rig.py for every kind that stands in TAKES.

python -E -X utf8 foe_mocap.py Bearer Smash ...     draws them into Saved/Visitor/body_foe_<kind>_<move>.png and tells when they cut

A stroke is drawn back slowly, stops for a moment where everybody can see it, and then comes as fast as the man who was recorded was. When it cuts is not told by hand: it cuts while the
end of the weapon is fast.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import fight_mocap as mo  # noqa: E402
import fight_moves as fm  # noqa: E402
import mixamo as mx  # noqa: E402

FPS, step, unit, spin = br.FPS, br.step, br.unit, br.spin
X, Y, Z = np.eye(3)
FLIP = np.diag((-1., 1., 1.))
ARM = ('clavicle', 'upperarm', 'lowerarm', 'hand')

# parts    [(recording, [(second here, second there)], 'r' as it is | 'l' in the mirror | 'b' both arms do what the right one does)]: one after another, led over into each other
# cuts     [(from, to, strength, push, weapon)]: somewhere between these seconds is the stroke. 'S' instead of a weapon: what comes down shakes the ground where it lands
# stoop    [(second, degrees)]: bent further forward, or somebody so tall strikes over everybody's head;   drop: the hips lower, cm;   dip: the arms lower, degrees
# haft     [(second, 0..1)]: the left hand is at the weapon too
TAKES = {
    'Twin': dict(
        tip=112., gaits=dict(Walk=('Walk', 1., 6.), Quick=('Run', 1., 10.)), arms=.75,
        moves=dict(
            Flurry=dict(parts=[('Combo', [(0, .50), (.46, .88), (.58, .95), (.78, 1.18), (.98, 1.42)], 'r'), ('Combo', [(0, .70), (.16, .92), (.36, 1.16), (.56, 1.42)], 'l'),
                               ('Combo', [(0, 2.55), (.34, 2.84), (.48, 2.90), (.68, 3.12), (.95, 3.40), (1.55, 4.30)], 'b')],
                        cuts=[(.5, .95, 1., 1.1, 'r'), (1.05, 1.5, 1., 1.1, 'l'), (1.8, 2.4, 1.35, 1.7, 'b')], stoop=[(0, 0), (.5, 6), (.8, 14), (1.8, 12), (2.2, 20), (2.6, 14)]),
            Cross=dict(parts=[('Outward', [(0, 0), (.44, .56), (.62, .66), (.80, .90), (1.0, 1.15), (1.55, 2.03)], 'b')], cuts=[(.55, 1., 1.2, 1.5, 'b')], stoop=[(0, 0), (.6, 10), (.8, 20), (1.1, 14)], step=[(.60, 0), (.84, 56)]),
            Leap=dict(parts=[('JumpAttack', [(0, .10), (.46, .50), (.60, .56), (1.08, 1.02), (1.22, 1.20), (1.50, 1.55), (2.2, 2.32)], 'b')], cuts=[(.95, 1.35, 1.4, 2., 'b')], stoop=[(0, 0), (1.1, 6), (1.3, 14)], share=1.15),
            # low, from one side and at once from the other
            Reap=dict(parts=[('Inward', [(0, .55), (.44, .96), (.60, 1.04), (.82, 1.28), (1.04, 1.50)], 'r'), ('Inward', [(0, .80), (.22, 1.04), (.44, 1.28), (.70, 1.52), (1.35, 2.20)], 'l')],
                      cuts=[(.55, 1.0, 1., 1.3, 'r'), (1.18, 1.65, 1.1, 1.4, 'l')], stoop=[(0, 0), (.5, 16), (1.5, 26), (2.0, 8)], drop=[(0, 0), (.5, 10), (1.5, 16), (2.1, 0)], step=[(.55, 0), (.82, 70), (1.22, 74), (1.5, 150)]),
            # both blades into the ground: what it keeps comes up out of it
            Plant=dict(parts=[('Downward', [(0, 0), (.66, .38), (.98, .46), (1.16, .66), (1.7, .92), (2.45, 1.50)], 'b')], cuts=[(.9, 1.35, 1.1, 1.8, 'b'), (.9, 1.5, .7, 2., 'S')], stoop=[(0, 0), (.95, -6), (1.18, 40), (1.75, 38)],
                       drop=[(0, 0), (.95, 0), (1.18, 26), (1.75, 24)], dip=[(0, 0), (.98, 0), (1.18, 16), (1.75, 14)]),
            Lunge=dict(parts=[('Stabbing', [(0, .10), (.36, .42), (.60, .50), (.72, .64), (.92, .82), (1.65, 2.33)], 'l')], cuts=[(.56, .95, 1.3, 1.5, 'r')], stoop=[(0, 0), (.55, 10), (.74, 26), (1.1, 16)], drop=[(0, 0), (.55, 14), (.74, 20), (1.2, 4)], step=[(.58, 0), (.80, 215)]),
            # drawn back like Cross, but it waits: whoever rolls at once rolls too early
            Late=dict(parts=[('Outward', [(0, 0), (.44, .56), (1.16, .66), (1.32, .90), (1.55, 1.15), (2.15, 2.03)], 'b')], cuts=[(1.08, 1.5, 1.4, 1.8, 'b')], stoop=[(0, 0), (.6, 4), (1.1, -4), (1.34, 24), (1.7, 14)], step=[(1.10, 0), (1.34, 120)]))),
    'Bearer': dict(
        tip=172., gaits=dict(Walk=('Walk', 1.22, 8.), Quick=('Walk', 1.0, 16.)), arms=1.,
        moves=dict(
            Smash=dict(parts=[('Power', [(0, 0), (.66, .50), (.92, .60), (1.42, .98), (1.72, 1.25), (1.90, 1.42), (2.55, 1.75), (3.55, 2.43)], 'r')], cuts=[(1.5, 2.1, 1.35, 2.4, 'r'), (1.5, 2.2, 1., 2.6, 'S')],
                       stoop=[(0, 0), (1.6, 0), (1.9, 12), (2.6, 10)], haft=[(0, 1), (.4, 0), (1.35, 0), (1.62, 1), (2.7, 1), (3.55, 1)], share=1.1),
            Chop=dict(parts=[('Downward', [(0, 0), (.80, .36), (1.10, .44), (1.36, .66), (1.75, .92), (2.75, 1.50)], 'r')], cuts=[(1.05, 1.55, 1.2, 2.2, 'r'), (1.05, 1.7, .8, 2.2, 'S')],
                      stoop=[(0, 0), (1.1, 2), (1.36, 26), (1.8, 24)], drop=[(0, 0), (1.1, 2), (1.36, 14), (1.8, 14)], haft=[(0, 1), (.3, .0), (.9, 0), (1.25, 1), (2.75, 1)], step=[(.95, 0), (1.32, 40)]),
            Swing=dict(parts=[('Outward', [(0, 0), (.86, .56), (1.12, .66), (1.42, .92), (1.75, 1.18), (2.7, 2.03)], 'r')], cuts=[(1.05, 1.7, 1.1, 2.2, 'r')], stoop=[(0, 0), (.9, 20), (1.15, 36), (1.6, 36), (2.0, 18)],
                       drop=[(0, 0), (.9, 10), (1.15, 22), (1.6, 22), (2.1, 8)], haft=[(0, 1), (.3, 0), (2.2, 0), (2.7, 1)], step=[(1.05, 0), (1.45, 46)]),
            Back=dict(parts=[('Inward', [(0, .62), (.52, .96), (.74, 1.04), (1.02, 1.28), (1.35, 1.52), (2.3, 2.20)], 'r')], cuts=[(.7, 1.3, 1.1, 2.2, 'r')], stoop=[(0, 10), (.7, 32), (1.2, 36), (1.6, 18)],
                      drop=[(0, 6), (.7, 20), (1.2, 22), (1.7, 8)], haft=[(0, 0), (1.8, 0), (2.3, 1)], step=[(.70, 0), (1.05, 46)]),
            # the stele comes down, is torn up and comes down again, further on
            Twice=dict(parts=[('Downward', [(0, 0), (.80, .36), (1.08, .44), (1.32, .66), (1.75, 1.0)], 'r'), ('Downward', [(0, .22), (.42, .40), (.62, .46), (.84, .66), (1.3, .95), (2.2, 1.50)], 'r')],
                       cuts=[(1.05, 1.5, 1.1, 2.2, 'r'), (1.05, 1.65, .8, 2.2, 'S'), (2.3, 2.8, 1.3, 2.4, 'r'), (2.3, 2.95, 1., 2.6, 'S')], stoop=[(0, 0), (1.05, 2), (1.34, 26), (1.8, 18), (2.3, 4), (2.6, 28), (3.1, 22)],
                       drop=[(0, 0), (1.05, 2), (1.34, 14), (2.2, 2), (2.6, 16), (3.1, 12)], haft=[(0, 1), (.3, 0), (.9, 0), (1.2, 1), (3.9, 1)], step=[(.95, 0), (1.3, 40), (2.3, 44), (2.6, 66)]),
            # with the end of the stele, straight ahead
            Ram=dict(parts=[('Stabbing', [(0, .05), (.62, .42), (.92, .50), (1.08, .64), (1.4, .82), (2.4, 2.33)], 'l')], cuts=[(.85, 1.35, 1.1, 2.4, 'r')], stoop=[(0, 0), (.8, 12), (1.1, 26), (1.6, 16)],
                     drop=[(0, 0), (.8, 12), (1.1, 18), (1.7, 4)], haft=[(0, 1), (2.4, 1)], step=[(.90, 0), (1.18, 150)]))),
    'Bare': dict(
        tip=26., gaits=dict(Walk=('Walk', 1.05, 20.), Quick=('Run', 1.15, 26.)), arms=.55,
        moves=dict(
            Rake=dict(parts=[('Inward', [(0, .55), (.50, .94), (.72, 1.03), (.98, 1.28), (1.25, 1.52), (2.0, 2.20)], 'r')], cuts=[(.7, 1.2, 1., 1.6, 'r')], stoop=[(0, 0), (.6, 34), (1.1, 48), (1.5, 24)],
                      drop=[(0, 0), (.6, 22), (1.1, 34), (1.5, 14)], dip=[(0, 0), (.7, 12), (1.1, 26), (1.4, 0)], step=[(.68, 0), (1.0, 95)]),
            Rake2=dict(parts=[('Inward', [(0, .70), (.34, .96), (.50, 1.04), (.76, 1.28), (1.05, 1.52), (1.8, 2.20)], 'l')], cuts=[(.45, 1., 1., 1.6, 'l')], stoop=[(0, 20), (.4, 36), (.9, 48), (1.3, 24)],
                       drop=[(0, 14), (.4, 24), (.9, 34), (1.3, 14)], dip=[(0, 0), (.5, 12), (.9, 26), (1.2, 0)], step=[(.46, 0), (.78, 95)]),
            Leap=dict(parts=[('JumpAttack', [(0, .10), (.52, .50), (.72, .56), (1.26, 1.02), (1.42, 1.20), (1.80, 1.55), (2.6, 2.32)], 'b')], cuts=[(1.1, 1.6, 1.3, 2., 'b'), (1.1, 1.75, .7, 2., 'S')],
                      stoop=[(0, 0), (.5, 18), (1.2, 10), (1.45, 40), (1.9, 34)], dip=[(0, 0), (1.2, 0), (1.45, 22), (1.9, 0)]),
            Quake=dict(parts=[('Downward', [(0, 0), (.84, .36), (1.14, .44), (1.38, .66), (1.90, .92), (2.75, 1.50)], 'b')], cuts=[(1.1, 1.6, 1., 2.4, 'b'), (1.1, 1.75, 1.1, 2.6, 'S')],
                       stoop=[(0, 0), (1.1, -8), (1.40, 52), (1.95, 50)], drop=[(0, 0), (1.1, 0), (1.40, 34), (1.95, 34)], dip=[(0, 0), (1.15, 0), (1.42, 20), (1.95, 18)], step=[(1.05, 0), (1.36, 45)]),
            # right, left, right, each further on than the one before
            Frenzy=dict(parts=[('Inward', [(0, .55), (.46, .96), (.62, 1.04), (.84, 1.28), (1.02, 1.46)], 'r'), ('Inward', [(0, .86), (.16, 1.04), (.36, 1.28), (.54, 1.46)], 'l'), ('Inward', [(0, .80), (.34, 1.02), (.56, 1.28), (.85, 1.52), (1.6, 2.20)], 'r')],
                        cuts=[(.6, 1.0, .9, 1.4, 'r'), (1.12, 1.5, .9, 1.4, 'l'), (1.86, 2.25, 1.3, 2., 'r')], stoop=[(0, 0), (.6, 34), (1.0, 44), (1.6, 42), (1.9, 38), (2.15, 48), (2.7, 20)], drop=[(0, 0), (.6, 22), (1.0, 31), (1.9, 26), (2.15, 34), (2.8, 8)],
                        dip=[(0, 0), (.7, 12), (1.0, 23), (1.3, 17), (1.7, 8), (1.9, 12), (2.15, 26), (2.6, 0)], step=[(.6, 0), (.85, 60), (1.2, 64), (1.42, 125), (1.9, 130), (2.1, 215)]),
            # away from whoever is close, and from there at them
            Spring=dict(parts=[('DodgeBack', [(0, .30), (.62, 1.10), (.95, 1.55)], 'r'), ('JumpAttack', [(0, .30), (.36, .52), (.50, .58), (.98, 1.02), (1.14, 1.20), (1.5, 1.55), (2.3, 2.32)], 'b')],
                        cuts=[(1.8, 2.2, 1.3, 2., 'b'), (1.8, 2.35, .8, 2., 'S')], stoop=[(0, 0), (.6, 20), (1.8, 12), (2.1, 40), (2.6, 32)], dip=[(0, 0), (1.85, 0), (2.1, 22), (2.6, 0)], share=1.1, step=[(1.2, 0), (1.95, 90)]),
            Volley=dict(parts=[('Combo', [(0, .50), (.70, .90), (.84, .95), (1.02, 1.14), (1.40, 1.75), (1.58, 1.92), (1.78, 2.14), (2.26, 2.72), (2.44, 2.88), (2.64, 3.08), (3.5, 4.30)], 'r')],
                        cuts=[(.8, 1.3, .8, 1., 't'), (1.5, 2., .8, 1., 't'), (2.4, 2.9, .8, 1., 't')], stoop=[(0, 0), (.6, 12), (2.7, 16)]))),
}


def swapped(name):
    return name[:-2] + ('_r' if name.endswith('_l') else '_l') if name[-2:] in ('_l', '_r') else name


def mirrored(p):
    q, k = p.copy(), [p.body.i[swapped(n)] for n in p.body.bones]
    q.turn = FLIP @ p.turn[:, k] @ FLIP
    q.place = p.place[:, k] @ FLIP
    q.gone = p.gone @ FLIP
    return q


def arms_like(p, q, share=1., sides='lr'):
    """The arms of q on the chest of p."""
    r, w = p.copy(), np.broadcast_to(np.asarray(share, float), (len(p),))
    a, b = p.of('spine_05') @ q.of('spine_05').transpose(0, 2, 1), p.at('spine_05')
    for s in sides:
        for n in ARM:
            i = p.body.i['%s_%s' % (n, s)]
            r.turn[:, i] = br.mix(p.turn[:, i], a @ q.turn[:, i], w)
            r.place[:, i] = p.place[:, i] * (1 - w[:, None]) + (b + np.einsum('nij,nj->ni', a, q.place[:, i] - q.at('spine_05'))) * w[:, None]
    return r


def both(p):
    """The left arm does what the right one does."""
    q, s = p.copy(), p.of('spine_05')
    rest = p.body.rest_p
    for n in ARM:
        i, j = p.body.i[n + '_l'], p.body.i[n + '_r']
        q.turn[:, i] = s @ FLIP @ s.transpose(0, 2, 1) @ p.turn[:, j] @ FLIP
        q.place[:, i] = p.at('spine_05') + np.einsum('nij,nj->ni', s @ FLIP @ s.transpose(0, 2, 1), p.place[:, j] - p.at('spine_05'))
    del rest
    return q


def stooped(p, a, dip=None):
    """a: (n,) degrees further forward, all along the spine; the face looks up again by most of it."""
    for k in range(1, 6):
        b = 'spine_0%d' % k
        p.carry(b, spin(X, np.radians(a) / 5), p.at(b).copy())
    p.carry('neck_01', spin(X, -np.radians(a) * .62), p.at('neck_01').copy())
    if dip is not None:
        for s in 'lr':
            p.carry('upperarm_' + s, spin(X, np.radians(dip)), p.at('upperarm_' + s).copy())
    return p


def dropped(p, much):
    """The hips lower by so many cm, the feet stay."""
    feet = {s: (p.at('foot_' + s).copy(), p.of('foot_' + s).copy(), p.at('calf_' + s) - (p.at('thigh_' + s) + p.at('foot_' + s)) / 2) for s in 'lr'}
    p.place -= much[:, None, None] * Z
    for s, (at, turn, knee) in feet.items():
        p.limb(s, 'leg', at, unit(knee + .5 * -Y) + np.array(((.25 if s == 'l' else -.25), -.3, 0)), turn)
    return p


class Great:
    """One of the kinds in TAKES. mover: its own from foe_rig.py, for how it stands."""

    def __init__(self, name, body, mover):
        self.name, self.body, self.mover, self.d = name, body, mover, TAKES[name]
        self.lib = mo.Library(body)
        self.still = self.idle()

    def value(self, d, what, t):
        return fm.ease(d[what], t)[:, 0] if what in d else np.zeros(len(t))

    def own_arms(self, n):
        p, _ = self.mover.frames('Idle', np.arange(n) / FPS)
        return p

    def idle(self):
        """It breathes and shifts its weight as a man does who waits; its arms are its own."""
        p = self.lib.standing()
        t = np.arange(len(p)) / FPS
        long = t[-1]
        q, _ = self.mover.frames('Idle', t * self.mover.moves['Idle'].long / long)
        lean = float(self.mover.ready['lean'][0] + self.mover.ready['bend'][0])
        p = stooped(p, np.full(len(p), lean * .55))
        p = dropped(p, np.full(len(p), 6.))
        return arms_like(p, q)

    def tip(self, p, s):
        hand, d, _ = mx.held(self.body, p)[s]
        ahead = p.of('hand_' + s) @ self.body.hands[s][:, 0]
        return (p.at('hand_' + s) + self.d['tip'] * ahead if self.d['tip'] < 60 else hand + self.d['tip'] * d) + p.gone

    def gripped(self, p, w, t):
        """The left hand at the weapon as well, a hand's breadth before the right one."""
        hand, d, _ = mx.held(self.body, p)['r']
        goal = p.at('hand_r') + 15. * d
        q = p.copy()
        q.limb('l', 'arm', goal, np.array((.8, .3, -.6)))
        turn, _ = self.mover.fist(q, 'l', d, t)
        q.turn[:, self.body.i['hand_l']] = turn
        return arms_like(p, q, w, 'l')

    def take(self, name):
        """(pose, Move)"""
        d = self.d['moves'][name]
        whole = None
        for source, keys, way in d['parts']:
            at, of = np.array(keys, float).T
            t = np.arange(round(at[-1] * FPS) + 1) / FPS
            p = self.lib.clip(source).seconds(np.interp(t, at, of) if len(keys) < 3 else fm.ease(keys, t)[:, 0])
            p.gone = (p.gone - p.gone[0]) * (0, d.get('share', 1.), 0)
            p = mirrored(p) if way == 'l' else both(p) if way == 'b' else p
            if whole is None:
                whole = p
            else:                                      # led over: what comes begins while the other one still goes on
                n = 6
                last = br.Pose(self.body, np.repeat(whole.turn[-1:], n, 0), np.repeat(whole.place[-1:], n, 0), p.gone[:n])
                head = last.blend(br.Pose(self.body, p.turn[:n], p.place[:n], p.gone[:n]), step(0, n - 1, np.arange(n)))
                p.turn[:n], p.place[:n] = head.turn, head.place
                whole = br.Pose(self.body, np.concatenate([whole.turn[:-1], p.turn]), np.concatenate([whole.place[:-1], p.place]), np.concatenate([whole.gone[:-1], p.gone + whole.gone[-1]]))
        p, n = whole, len(whole)
        t = np.arange(n) / FPS
        p = mo.grounded(p)
        p = stooped(p, self.value(d, 'stoop', t), self.value(d, 'dip', t))
        if 'drop' in d:
            p = dropped(p, self.value(d, 'drop', t))
        if 'haft' in d:
            p = self.gripped(p, np.clip(self.value(d, 'haft', t), 0, 1), t)
        if 'step' in d:                                 # recorded on the spot: the weight goes ahead with the stroke
            p.gone = p.gone - self.value(d, 'step', t)[:, None] * Y
        # Out of the way it stands and back into it
        still = br.Pose(self.body, np.repeat(self.still.turn[:1], n, 0), np.repeat(self.still.place[:1], n, 0), p.gone)
        long = t[-1]
        w = np.maximum(1 - step(0, .30, t) if name not in ('Back', 'Rake2') else 0 * t, step(long - .55, long, t))
        p = p.blend(still, w)
        hits = self.cuts(p, d['cuts'], t)
        last = max(h[1] for h in hits)
        return p, fm.Move(long, hits=hits, chain=last + .30, free=min(long - .15, last + .55), turn=hits[0][0] - .17)

    def cuts(self, p, wanted, t):
        size = {}
        for s in 'lr':
            tip = self.tip(p, s)
            size[s] = tip, np.linalg.norm(np.gradient(tip, axis=0), axis=1) * FPS
        hits = []
        for a, b, strength, push, weapon in wanted:
            tip, v = size['l' if weapon == 'l' else 'r']
            near = np.flatnonzero((t >= a) & (t <= b))
            k = near[v[near].argmax()]
            if weapon == 'S':                           # when it is as low as it gets after it was fastest
                low = near[near >= k]
                k = low[np.argmax(tip[low, 2] < tip[low, 2].min() + 6.)]
                hits.append((t[k], t[k] + .06, strength, push, 's'))
            elif weapon == 't':
                hits.append((t[k], t[k] + .03, strength, push, 't'))
            else:
                i = j = k
                while i > near[0] and v[i - 1] > .45 * v[k]:
                    i -= 1
                while j < near[-1] and v[j + 1] > .30 * v[k]:
                    j += 1
                hits.append((t[i], t[j], strength, push, weapon))
        return sorted(hits)

    def gait(self, name):
        """(pose of one round, its last frame is its first; (cm a second, cm a round))"""
        source, slower, stoop = self.d['gaits'][name]
        mo.GAITS[name + '_'] = source
        p, way, seconds = self.lib.gait(name + '_')
        n = round(seconds * slower * FPS)
        p = p.seconds(np.linspace(0, len(p) - 1, n + 1) / FPS)
        lean = float(self.mover.ready['lean'][0] + self.mover.ready['bend'][0]) * .35
        p = stooped(p, np.full(n + 1, stoop + lean))
        q, _ = self.mover.frames('Idle', np.zeros(n + 1))
        p = arms_like(p, q, self.d['arms'])
        p.gone[:] = 0
        return p, (way * FPS / n, way)

    def charge(self):
        """Down, and then it runs, shoulder first, until it is through."""
        long = 3.0
        t = np.arange(round(long * FPS) + 1) / FPS
        run, way, _ = self.lib.gait('Quick')
        gone = fm.ease([(0, 0), (.5, -14), (.80, -16), (1.05, 26), (1.4, 130), (2.05, 350), (2.35, 420), (2.6, 432), (long, 432)], t)[:, 0]
        k = np.mod(np.maximum(gone, 0) / way, 1.) * (len(run) - 1)
        p = run.seconds(k / FPS)
        p = stooped(p, fm.ease([(0, 8), (.6, 26), (1.1, 34), (2.1, 34), (2.5, 14), (long, 12)], t)[:, 0])
        lead = spin(Z, np.radians(fm.ease([(0, 0), (.6, -26), (1.0, 30), (2.1, 30), (2.6, 0), (long, 0)], t)[:, 0] / 3))
        for b in ('spine_01', 'spine_03', 'spine_05'):
            p.carry(b, lead, p.at(b).copy())
        p = dropped(p, fm.ease([(0, 0), (.6, 12), (1.2, 8), (2.1, 8), (2.4, 16), (long, 0)], t)[:, 0])
        q, _ = self.mover.frames('Idle', np.zeros(len(t)))
        p = arms_like(p, q)
        low = dropped(stooped(br.Pose(self.body, np.repeat(self.still.turn[:1], len(t), 0), np.repeat(self.still.place[:1], len(t), 0), 0 * p.gone), fm.ease([(0, 0), (.62, 26), (.9, 28), (2.2, 28), (long, 0)], t)[:, 0]),
                      fm.ease([(0, 0), (.62, 20), (.9, 20), (2.2, 18), (long, 0)], t)[:, 0])
        p = p.blend(low, np.maximum(1 - step(.80, 1.0, t), step(2.15, 2.5, t)))
        p.gone = np.stack([0 * gone, -gone, 0 * gone], 1)
        return p, fm.Move(long, hits=[(1.0, 2.2, 1.15, 2.6, 'k')], chain=2.5, free=2.6, turn=1.0)


def main(words):
    import foe_rig as fr
    body = br.Body()
    name, wanted = words[0], words[1:]
    k = fr.Kind(name, body)
    g = Great(name, body, k.mover)
    for one in wanted or list(TAKES[name]['moves']) + (['Charge'] if name == 'Bearer' else []):
        if one in TAKES[name]['gaits']:
            p, told = g.gait(one)
            print(one, told)
        else:
            p, m = g.charge() if one == 'Charge' else g.take(one)
            print('%-7s %.2f s, goes %3.0f cm, turns until %.2f, chain %.2f, cuts %s' % (one, m.long, -p.gone[-1, 1], m.turn, m.chain, [(round(h[0], 2), round(h[1], 2), h[4]) for h in m.hits]))
        held = mx.held(body, p)
        br.sheet(body, p, 'foe_%s_%s' % (name, one), 16, fm.with_blade(p, held, max(TAKES[name]['tip'], 30)), box=(-150, -6, 150, 260))


if __name__ == '__main__':
    main(sys.argv[1:])
