"""The moves of the visitor that were recorded from people (mixamo.py), cut and timed for the game. Used by fighter_rig.py; what is not here keeps its keys from fight_moves.py.

python -E -X utf8 fight_mocap.py Slash1 Roll ...     draws them into Saved/Visitor/body_take_<move>.png
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import fight_moves as fm  # noqa: E402
import mixamo as mx  # noqa: E402

FPS, step = br.FPS, br.step

# move: (recording, [(second in the game, second of the recording)], how much of its way it goes, what the game must know).
# The three light strokes are one recording cut in three, so each begins where the one before it ends
TAKES = {
    'Slash1': ('Combo', [(0, .55), (.30, .92), (.50, 1.13), (.72, 1.42), (1.06, 1.62)], 1.6, dict(hits=[(.32, .66, 1., 1., 'r')], chain=.60, free=.80, turn=.32)),       # it hits as long as the steel sweeps: blade_reach.py
    'Slash2': ('Combo', [(0, 1.55), (.28, 1.90), (.46, 2.13), (.70, 2.40), (1.04, 2.62)], 1.6, dict(hits=[(.28, .46, 1.05, 1., 'r')], chain=.58, free=.78, turn=.28)),
    'Slash3': ('Combo', [(0, 2.60), (.36, 2.86), (.55, 3.07), (.85, 3.35), (1.42, 4.30)], 1.6, dict(hits=[(.39, .90, 1.45, 1.7, 'r')], chain=.95, free=1.05, turn=.38)),
    'Heavy': ('Downward', [(0, 0), (.52, .47), (.64, .54), (.82, .70), (1.20, .95), (1.72, 1.50)], 1.8, dict(hits=[(.60, .97, 1.9, 2.4, 'r')], chain=1.24, free=1.34, turn=.62, hold=.52)),
    'Lunge': ('JumpAttack', [(0, .30), (.32, .95), (.46, 1.20), (.72, 1.50), (1.34, 2.32)], .75, dict(hits=[(.28, .67, 1.25, 1.4, 'r')], chain=.86, free=1.02, turn=.30)),
    'RollCut': ('Inward', [(0, .90), (.22, 1.10), (.38, 1.28), (.60, 1.50), (1.0, 2.20)], 1., dict(hits=[(.24, .53, 1., 1., 'r')], chain=.58, free=.76, turn=.24)),
    'Roll': ('Roll', [(0, 0), (.80, 1.17)], .70, dict(free=.66, chain=.62, turn=0., safe=(.03, .297))),   # untouchable only while the body goes over: eight of thirty pictures a second
    'Hop': ('DodgeBack', [(0, .52), (.10, .68), (.36, 1.10), (.62, 1.90)], .9, dict(free=.44, turn=0., safe=(.02, .20))),
    'Hurt': ('Impact', [(0, 0), (.62, .95)], 1., dict(free=.44, turn=0.)),
    'Death': ('Death', [(0, 0), (3.0, 3.90)], 1., dict(turn=0., ends=False)),
    'Kneel': ('KneelingDown', [(0, 0), (1.5, 2.77)], 1., dict(free=1.5, turn=0., ends=False)),
    'Rise': ('StandingUp', [(0, 0), (1.2, 2.77)], 1., dict(free=1., turn=0.)),
}
STANDS = ('Idle', .40, 3.20)       # the quiet part of it: afterwards the man swings his sword once
GAITS = dict(Walk='Walk', Quick='Run')


class Library:
    def __init__(self, body):
        self.body, self.kept = body, {}

    def clip(self, name):
        if name not in self.kept:
            self.kept[name] = mx.load(self.body, name)
        return self.kept[name]

    def stance(self, n):
        """The first frame of standing ready, n times."""
        p = self.clip(STANDS[0]).seconds(np.full(n, STANDS[1]))
        p.gone[:] = 0
        return p

    def take(self, name):
        """(pose, Move)"""
        source, keys, share, told = TAKES[name]
        at, of = np.array(keys, float).T
        t = np.arange(round(at[-1] * FPS) + 1) / FPS
        p = self.clip(source).seconds(fm.ease(list(zip(at, of)), t)[:, 0])
        p.gone = (p.gone - p.gone[0]) * share
        p.gone[:, 0] = p.gone[:, 2] = 0
        move = fm.Move(at[-1], **told)
        if move.ends:                 # it ends as one stands ready, or the next thing would begin with a jerk
            still = self.stance(len(p))
            still.gone = p.gone.copy()
            p = p.blend(still, step(at[-1] - .30, at[-1], t))
        return grounded(p), move

    def standing(self):
        """The loop of standing ready: its end is led over into its beginning."""
        _, a, z = STANDS
        n, over = round((z - a) * FPS), 14
        p = self.clip(STANDS[0]).seconds(a + np.arange(n + 1) / FPS)
        early = self.clip(STANDS[0]).seconds(np.maximum(a + (np.arange(n + 1) - n) / FPS, 0))
        p.gone[:] = early.gone[:] = 0
        p = p.blend(early, step(n - over, n, np.arange(n + 1.)))
        p.turn[-1], p.place[-1] = p.turn[0], p.place[0]
        return grounded(p)

    def gait(self, name):
        """One round, left foot and right foot, from where the left one lands: (pose whose last frame is its first, cm, seconds)."""
        c = self.clip(GAITS[name])
        m = len(c) - 1
        u = np.linspace(0, 1, m + 1)
        way = float(np.linalg.norm(c.gone[-1]))
        place = c.place - u[:, None, None] * (c.place[-1] - c.place[0])
        turn = br.mix(c.turn, np.repeat(c.turn[:1], m + 1, 0), np.repeat(step(.7, 1., u)[:, None], c.turn.shape[1], 1))
        z = place[:-1, self.body.i['foot_l'], 2]
        k = int(z.argmax())
        for _ in range(m):
            if z[k % m] < z.min() + .2 * (z.max() - z.min()):
                break
            k += 1
        order = (np.arange(m + 1) + k) % m
        return grounded(br.Pose(self.body, turn[order], place[order], np.zeros((m + 1, 3)))), way, m / FPS


def grounded(p):
    """No sole goes under the ground, and none floats while somebody stands."""
    rest = p.body.rest_p
    low = np.min([p.at(b + s)[:, 2] - rest[p.body.i[b + s]][2] for b in ('foot', 'ball') for s in ('_l', '_r')], axis=0)
    low = np.minimum(low, 0)
    low = np.convolve(np.pad(low, 1, 'edge'), (.25, .5, .25), 'valid')
    p.place[..., 2] -= low[:, None]
    return p


if __name__ == '__main__':
    me = br.Body()
    lib = Library(me)
    for one in sys.argv[1:] or TAKES:
        q, m = lib.take(one)
        hand, d, _ = mx.held(me, q)['r']
        v = np.linalg.norm(np.gradient(hand + 92 * d + q.gone, axis=0), axis=1) * FPS
        print('%-8s %.2f s, goes %4.0f cm, the point is fastest at %.2f s (%.0f cm/s), cuts %s' % (one, m.long, -q.gone[-1, 1], v.argmax() / FPS, v.max(), [h[:2] for h in m.hits]))
        br.sheet(me, q, 'take_' + one, 14, fm.with_blade(q, mx.held(me, q)))
