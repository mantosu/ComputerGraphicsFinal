"""The visitor of the waking of Aldreth: lying face down, and getting up, a figure for every frame. Plain Python, cm, no Unreal imports.

aldreth_cue.py says when they get up. The columns that fell and the lightning of the third version are in old/v3.
"""
import math

from colossus_mesh import cap, ell, net, smin
from slice_mesh import noise, smooth

RADIUS = 165.  # of the columns of the ring, for storyboard.py


def lying():
    """The visitor face down, head towards +x, hidden under the cloak that fell over them; one arm reaches out of it, two boots end it."""
    under = (((-22, 0), (36, 0), 27, 27, 21), ((40, -19), (40, 19), 27, 27, 15), ((-20, 9), (-84, 21), 19, 11, 10), ((-20, -9), (-52, -30), 19, 15, 10), ((-52, -30), (-82, -24), 15, 11, 9),
             ((44, 20), (60, 44), 18, 13, 9), ((44, -22), (22, -38), 17, 12, 9), ((40, 1), (72, 3), 27, 25, 13))  # along the bones: from, to, height there, width

    def height(x, y):
        """Top of the cloth over the ground."""
        top = 0.
        for (ax, ay), (bx, by), ha, hb, w in under:
            dx, dy = bx - ax, by - ay
            t = min(1., max(0., ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            r = math.hypot(x - ax - dx * t, y - ay - dy * t) / w
            h = (ha + (hb - ha) * t) * (math.exp(-.5 * r ** 2.4) * .86 + .14 / (1 + r * r))  # it hangs in a tent between what holds it up
            top = -smin(-top, -h, 7.)
        far, ang = math.hypot(x - 66, y), math.atan2(y, 66. - x)  # folds run out from the neck to the hem
        ang += .22 * noise(far / 34., y / 60., 3.)
        fold = 1 - abs(math.sin(ang * 9. + 1.6 * noise(ang * 2., far / 70., 7.))) ** .8  # narrow crests, wide valleys
        fold += .5 * (1 - abs(math.sin(ang * 21. + 2.4 * noise(ang * 3., far / 40., 9.))) ** .8) * smooth(20., 60., far)
        cross = max(0., noise(x / 26. + y / 60., y / 16., 6.)) * math.exp(-((x + 14) / 34.) ** 2) * 5.  # and across the small of the back
        return max(top, 2.2) + (fold - .4) * min(8.5, 1.6 + far / 13.) * (.6 + .4 * math.exp(-top / 14.)) + cross + .8 * noise(x / 8., y / 8., 5.)

    def f(p):
        x, y, z = p
        ang = math.atan2(y, 62. - x)
        k = (62. - x) / 150.
        side = (31 + 33 * max(0., k) ** .7) * (1 + .15 * noise(x / 24., 3. if y > 0 else 8., 1.) + .05 * noise(x / 8., 5. if y > 0 else 2., 1.))
        hem = -86 + 9 * noise(y / 21., 1., 6.) + 4 * noise(y / 7., 4., 6.) + y * y / 260.
        out_ = max(abs(y) - side, hem - x, x - 66. - 3 * noise(y / 9., 2., 2.))
        cloth = max((z - height(x, y) * smooth(1., -11., out_)) * .55, out_ * .8, -z - 2.)
        fold = 1.3 * noise(x / 9., y / 9., z / 9.) + .6 * noise(x / 4., y / 4., z / 4.)
        # The hood has slipped forward: a cowl with a seam along its top, gathered where it meets the shoulders
        hood = ell(x - 76, y - 4, z - 9, 23, 15, 15.5) + fold * .9 - 1.8 * max(0., 1 - abs(y - 4 - .1 * (x - 76)) / 3.) - 1.5 * abs(math.sin(x * .33 + .02 * (y - 4) ** 2)) * smooth(78., 58., x)
        d = smin(cloth, hood, 15)
        d = smin(d, cap(p, (54, 40, 10), (68, 53, 8), 8.5, 7.) + fold * .9 - .8 * abs(math.sin((x + y) * .30)), 6)  # the sleeve
        d = min(d, cap(p, (68, 53, 7), (87, 55, 5), 4.4, 3.1))
        d = smin(d, ell(x - 93, y - 55.5, z - 4.6, 6.5, 4.4, 2.8), 2)
        for a, r in ((-.32, 10.), (-.08, 11.5), (.16, 11.), (.42, 9.)):  # fingers
            d = smin(d, cap(p, (95, 55.5 + 5 * a, 4.6), (95 + r * math.cos(a), 55.5 + 5 * a + r * math.sin(a), 1.8), 1.3, .9), 1.)
        d = min(d, smin(ell(x + 87, y - 21, z - 6, 13, 5.4, 6.4), ell(x + 97, y - 23, z - 8, 5, 5, 8), 3), smin(ell(x + 84, y + 23, z - 6, 13, 5.4, 6.4), ell(x + 94, y + 26, z - 7, 5, 5, 7), 3))
        return min(d, cap(p, (70, -56, 4), (-88, -76, 4), 1.8, 1.6))
    return net(f, (-116, -92, -4), (114, 88, 44), 1.15)


# The visitor gets up: hip, chest, head, then knee and foot, elbow and hand of either side, and both ends of what is carried
STEPS = 240  # one for every frame of cue.GETS_UP
STANDS = .80  # the share of that after which they stand; the rest is for laying the head back
UP = ((0.,((-20, 0, 12), (30, 0, 15), (79, 3, 15), (-58, 17, 10), (-88, 22, 9), (-48, -29, 15), (-80, -20, 9), (60, 48, 9), (90, 60, 6), (28, -36, 12), (10, -14, 24), (70, -52, 4), (-88, -66, 4))),
      (.12, ((-20, 0, 12), (30, 0, 16), (77, 1, 21), (-58, 17, 12), (-88, 22, 9), (-48, -27, 20), (-78, -20, 9), (56, 44, 9), (62, 34, 5), (32, -36, 11), (22, -30, 6), (70, -52, 4), (-88, -66, 4))),
      (.36, ((-20, 0, 14), (6, 2, 53), (9, 3, 86), (-54, 15, 34), (-82, 19, 8), (-50, -20, 38), (-74, -18, 8), (26, 26, 30), (30, 24, 5), (18, -26, 28), (24, -32, 5), (70, -52, 4), (-80, -64, 4))),
      (.46, ((-20, 0, 16), (-2, 4, 56), (2, 6, 89), (-44, 14, 34), (-68, 14, 8), (-40, -16, 34), (-56, -20, 8), (20, 28, 30), (24, 30, 5), (10, -24, 30), (14, -30, 6), (66, -50, 4), (-80, -60, 4))),
      (.66, ((-14, 0, 44), (4, 0, 86), (16, 0, 116), (22, 11, 46), (12, 11, 6), (-8, -11, 8), (-48, -12, 8), (18, 22, 66), (24, 14, 50), (12, -24, 58), (16, -30, 32), (40, -34, 20), (-60, -40, 14))),
      (.84, ((-8, 0, 74), (10, 0, 114), (20, 0, 143), (14, 10, 46), (4, 9, 5), (-2, -9, 40), (-22, -9, 6), (16, 22, 88), (22, 20, 66), (10, -20, 86), (14, 0, 72), (20, 10, 70), (-56, 22, 30))),
      (1., ((0, 0, 92), (0, 0, 133), (1, 0, 167), (2, 8, 48), (1, 8, 4), (2, -8, 48), (1, -8, 4), (1, 20, 108), (6, 24, 92), (1, -20, 108), (4, -18, 86), (14, 26, 99), (-52, 33, 44))))


def through(keys, u):
    """A number at u on a smooth curve through (time, number); it passes the keys without stopping at them, and what stays put does not stir."""
    n = len(keys)
    rise = [(q - p) / (b - a) for (a, p), (b, q) in zip(keys, keys[1:])]
    lean = [0.] * n
    for i in range(1, n - 1):
        a, b = rise[i - 1], rise[i]
        if a * b > 0:
            lean[i] = 2 * a * b / (a + b)
    i = max(0, min(n - 2, sum(t < u for t, _ in keys) - 1))
    (a, p), (b, q) = keys[i], keys[i + 1]
    h = b - a
    g = min(1., max(0., (u - a) / h))
    return p * (1 + 2 * g) * (1 - g) ** 2 + h * lean[i] * g * (1 - g) ** 2 + q * g * g * (3 - 2 * g) + h * lean[i + 1] * g * g * (g - 1)


def risen(u):
    """The same figure on the way from the ground to its feet and on until it looks up, u from 0 to 1; standing, it is like SM_Wanderer."""
    gaze = smooth(STANDS - .06, 1., u)  # how far the head is laid back
    u = min(1., u / STANDS)
    hip, chest, head, kl, fl, kr, fr, el, hl, er, hr, s0, s1 = (tuple(through([(t, row[i][k]) for t, row in UP], u) for k in range(3)) for i in range(13))
    tall = smooth(.3, 1., u)
    head, chest = (head[0] - 7. * gaze, head[1], head[2] - 2.5 * gaze), (chest[0] - 2. * gaze, chest[1], chest[2])
    a = math.radians(48. * gaze)  # the hood goes round with it: its peak behind, its rim over the brow
    peak, brow = ((head[0] + x * math.cos(a) - z * math.sin(a), head[1], head[2] + x * math.sin(a) + z * math.cos(a)) for x, z in ((-13., 10.), (11., 5.)))
    lean = [c - d for c, d in zip(chest, hip)]
    long = math.sqrt(sum(v * v for v in lean))
    neck = tuple(c + v / long * 9 for c, v in zip(chest, lean))
    hem = ((hip[0] + fl[0] + fr[0]) / 3 - 5, (hip[1] + fl[1] + fr[1]) / 3, 13.)
    side = (-lean[1] / long, lean[0] / long, 0.)
    width = math.hypot(*side[:2])
    side = tuple(v / width for v in side) if width > .3 else (0., 1., 0.)
    arms = [tuple(c + k * 15 * s for c, s in zip(neck, side)) for k in (1, -1)]
    if (arms[0][1] - arms[1][1]) * (el[1] - er[1]) < 0:
        arms.reverse()

    def f(p):
        x, y, z = p
        fold = 1.7 * noise(x / 10., y / 10., z / 24.) + .8 * noise(x / 5., y / 5., z / 9.)
        d = smin(cap(p, hip, chest, 17, 18), cap(p, arms[0], arms[1], 11, 11), 9)
        d = smin(d, cap(p, hip, hem, 16 + 4 * tall, 20 + 12 * tall), 12)  # the cloak from the hips to the floor
        d = smin(d, ell(x - head[0], y - head[1], z - head[2], 15, 13.5, 15.5), 8)
        if tall > 0.:
            d = smin(d, cap(p, head, peak, 9., 1. + 3.5 * tall), 6)
            d = smin(d, cap(p, head, brow, 9., 6.5), 5)
        for a, b, r, q in ((hip, kl, 9.5, 8), (kl, fl, 7.5, 5.5), (hip, kr, 9.5, 8), (kr, fr, 7.5, 5.5), (arms[0], el, 7.5, 6), (el, hl, 5.8, 4), (arms[1], er, 7.5, 6), (er, hr, 5.8, 4)):
            d = smin(d, cap(p, a, b, r, q), 7)
        return min(max(d + fold * .7, 1.5 - z), cap(p, s0, s1, 1.8, 1.6))
    pts = (hip, chest, head, kl, fl, kr, fr, el, hl, er, hr, s0, s1)
    return net(f, tuple(min(q[k] for q in pts) - 36 for k in (0, 1)) + (-3,), tuple(max(q[k] for q in pts) + (36 if k < 2 else 26) for k in range(3)), 2.1)


MESHES = dict(SM_Lying=lying)
for _i in range(STEPS):
    MESHES['SM_Rise%02d' % _i] = lambda i=_i: risen((i + .5) / STEPS)
