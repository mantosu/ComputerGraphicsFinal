"""Columns that break as they fall, worked out once and played forwards or backwards, and the other things only the waking of Aldreth needs.

fall() is a small simulation of one column of the ring: it tips about its lowest joint, tears apart from the top down, and every piece then
flies, strikes the lake bed, topples onto its side and slides to a stop. aldreth_cue.py says which columns do that and when.
The pieces are cut out of SM_ColumnA, so a column put together again shows no seam. Plain Python, cm and seconds, no Unreal imports.
"""
import math
import random

from boss_mesh import join, tube
from colossus_mesh import cap, ell, net, smin
from slice_mesh import column, grid, noise, smooth

HEIGHT, RADIUS = 3200., 165.
CUTS = (0., 472., 708., 944., 1416., 1652., 2124., 2360., 2832., HEIGHT)  # joints between drums; the lowest piece stays where it is
PIECES = len(CUTS) - 1
FLOOR, G = -34., 981.
RATE = 30


# ---------------------------------------------------------------- how a column falls
def fall(seed, push=.07):
    """(frames, hits). frames[f][piece] = (x, y, z, roll, pitch, yaw), radians; it falls towards +y. hits = [(second, x, y, strength 0..1)]."""
    rnd = random.Random(seed)
    mid = [(a + b) / 2 for a, b in zip(CUTS, CUTS[1:])]
    half = [(b - a) / 2 for a, b in zip(CUTS, CUTS[1:])]
    foot, long = CUTS[1], HEIGHT - CUTS[1]
    lean, speed = push, push * math.sqrt(1.5 * G / long)
    apart = [0.] + [math.radians(58 - 32 * i / (PIECES - 1.) + rnd.uniform(-4, 4)) for i in range(1, PIECES)]
    body = [None] * PIECES  # [x, y, z, roll, pitch, yaw], [vx, vy, vz, spins]
    dt, step, frames, hits, t = 1. / 240, 0, [], [], 0.
    still = 0
    while t < 16 and still < 240:
        if step % (240 // RATE) == 0:
            row = [(0., 0., mid[0], 0., 0., 0.)]
            for i in range(1, PIECES):
                if body[i]:
                    row.append(tuple(body[i][0]))
                else:
                    s = mid[i] - foot
                    row.append((0., s * math.sin(lean), foot + s * math.cos(lean), lean, 0., 0.))
            frames.append(row)
        speed += 1.5 * G / long * math.sin(lean) * dt
        lean += speed * dt
        busy = False
        for i in range(1, PIECES):
            if not body[i]:
                busy = True
                if lean >= apart[i]:
                    s = mid[i] - foot
                    c, n = math.cos(lean), math.sin(lean)
                    body[i] = ([0., s * n, foot + s * c, lean, 0., 0.],
                               [rnd.uniform(-90, 90), s * speed * c * rnd.uniform(.85, 1.05), -s * speed * n, speed * rnd.uniform(.75, 1.15), rnd.uniform(-.14, .14), rnd.uniform(-.35, .35)])
                continue
            p, v = body[i]
            v[2] -= G * dt
            for k in range(6):
                p[k] += v[k] * dt
            c, n = math.cos(p[3]), math.sin(p[3])
            low = p[2] - RADIUS * abs(n) - half[i] * abs(c) - FLOOR
            if low < 0:
                p[2] -= low
                if v[2] < 0:
                    hard = -v[2]
                    if hard > 160:
                        hits.append((t, p[0], p[1], min(1., hard / 1500. * (.5 + half[i] / 236.))))
                    v[2] = .17 * hard if hard > 200 else 0.
                    if hard > 200:
                        v[0], v[1], v[4], v[5] = .7 * v[0], .75 * v[1], .4 * v[4], .6 * v[5]
                # It stands on an edge: its weight turns it onto its side or back onto its foot
                arm = (RADIUS * c * (1 if n > 0 else -1) - half[i] * n * (1 if c > 0 else -1))
                v[3] -= G * arm / (RADIUS ** 2 * .6 + half[i] ** 2) * dt * .55
                v[3] *= math.exp(-3.2 * dt)
                v[4] = v[4] * math.exp(-5 * dt)
                v[5] *= math.exp(-2.2 * dt)
                slow = math.hypot(v[0], v[1])
                keep = max(0., slow - .42 * G * dt) / slow if slow else 0.
                v[0], v[1] = v[0] * keep, v[1] * keep
                if abs(arm) < 6 and abs(v[3]) < .05:
                    v[3] = 0.
            if abs(v[0]) + abs(v[1]) + abs(v[2]) > 6 or abs(v[3]) > .02 or abs(v[5]) > .02:
                busy = True
        still = 0 if busy else still + 1
        t += dt
        step += 1
    end = frames[-1]
    while len(frames) > 2 and all(math.dist(p[:3], q[:3]) < 2. and math.dist(p[3:], q[3:]) < .006 for p, q in zip(frames[-2], end)):
        frames.pop()
    return frames, hits


def state(frames, t):
    """Pieces at a moment between two frames; whole before it begins, at rest after it is over."""
    x = min(len(frames) - 1.001, max(0., t * RATE))
    i = int(x)
    g = x - i
    return [tuple(a + (b - a) * g for a, b in zip(p, q)) for p, q in zip(frames[i], frames[i + 1])]


# ---------------------------------------------------------------- its pieces
def crack(k, x, y):
    """Height of a joint: worn, a little uneven, the same for the piece below and the one above."""
    if k in (0, PIECES):
        return CUTS[k]
    r = math.hypot(x, y) / RADIUS
    return CUTS[k] + 11 * noise(x / 70. + k * 9, y / 70., 3) + 5 * noise(x / 23. + k * 5, y / 23., 5) - (1 if k % 2 else -1) * 16 * smooth(.62, 1., r) * smooth(.1, .5, noise(x / 90. + k, y / 90., 9))


def shard(k, seg=128):
    """Piece k of the column, standing on its own middle."""
    pos, uv, _ = column(HEIGHT, RADIUS, 1)
    n = int(HEIGHT / 5.) + 1
    many = 256 // seg
    middle = (CUTS[k] + CUTS[k + 1]) / 2
    rows = max(8, int((CUTS[k + 1] - CUTS[k]) / 6.))

    def at(j, z):
        f = min(n - 1.001, max(0., z / 5.))
        i = int(f)
        a, b, u, v = pos[j * n + i], pos[j * n + i + 1], uv[j * n + i], uv[j * n + i + 1]
        g = f - i
        return tuple(p + (q - p) * g for p, q in zip(a, b)), tuple(p + (q - p) * g for p, q in zip(u, v))

    out, tex, tri = [], [], []
    ends = []
    for j in range(seg + 1):
        x, y = at(j * many, CUTS[k])[0][:2]
        u, w = at(j * many, CUTS[k + 1])[0][:2]
        ends.append((crack(k, x, y), crack(k + 1, u, w)))
    for j in range(seg + 1):
        lo, hi = ends[j % seg]
        for i in range(rows + 1):
            p, t = at(j * many, lo + (hi - lo) * i / rows)
            out.append((p[0], p[1], p[2] - middle))
            tex.append(t)
    m = rows + 1
    for j in range(seg):
        for i in range(rows):
            a, b = j * m + i, (j + 1) * m + i
            tri += ((a, b, b + 1), (a, b + 1, a + 1))
    rings = 14
    for top in (0, 1):
        start = len(out)
        for j in range(seg + 1):
            x, y, z = out[(j % seg) * m + (rows if top else 0)]
            for r in range(rings + 1):
                f = 1 - r / rings
                px, py = x * f, y * f
                flat = crack(k + top, px, py) - middle
                out.append((px, py, z + (flat - z) * min(1., r / 2.)))
                tex.append((px / 100., py / 100.))
        q = rings + 1
        for j in range(seg):
            for r in range(rings):
                a, b = start + j * q + r, start + (j + 1) * q + r
                tri += ((a, b, b + 1), (a, b + 1, a + 1)) if top else ((a, b + 1, b), (a, a + 1, b + 1))
    return out, tex, tri


# ---------------------------------------------------------------- lightning, water, the visitor on the ground
def bolt(seed):
    """A stroke of lightning 150 m high, standing on the origin, with a few branches that lose themselves."""
    rnd = random.Random(seed)

    def stroke(a, b, rough, thick, deep):
        path = [a, b]
        while math.dist(path[0], path[1]) > 160:
            new = [path[0]]
            for p, q in zip(path, path[1:]):
                d = math.dist(p, q) * rough
                new += [tuple((u + v) / 2 + rnd.gauss(0, d) * (.45 if k == 2 else 1.) for k, (u, v) in enumerate(zip(p, q))), q]
            path = new
        parts = [tube(path, lambda t: thick * (1 - .55 * t if deep == 0 else 1 - .97 * t), 5)]
        if deep < 2:
            for _ in range(6 if deep == 0 else 2):
                p = path[rnd.randrange(len(path) // 7, int(len(path) * .8))]
                go = rnd.uniform(.16, .38) * math.dist(a, b)
                side = rnd.choice((-1, 1)) * rnd.uniform(.4, 1.)
                parts.append(stroke(p, (p[0] + rnd.uniform(-.2, .2) * go, p[1] + side * go * .8, p[2] - go * .75), rough, thick * .42, deep + 1))
        return join(*parts)
    return stroke((rnd.uniform(-500, 500), rnd.uniform(-2600, 2600), 15000.), (0., 0., -60.), .115, 26., 0)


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
STEPS = 126  # one for every frame of cue.GETS_UP
UP = ((0., ((-20, 0, 12), (30, 0, 15), (79, 3, 15), (-58, 17, 10), (-88, 22, 9), (-48, -29, 15), (-80, -20, 9), (60, 48, 9), (90, 60, 6), (28, -36, 12), (10, -14, 24), (70, -52, 4), (-88, -66, 4))),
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
    """The same figure on the way from the ground to its feet, u from 0 to 1; at the end it stands like SM_Wanderer."""
    hip, chest, head, kl, fl, kr, fr, el, hl, er, hr, s0, s1 = (tuple(through([(t, row[i][k]) for t, row in UP], u) for k in range(3)) for i in range(13))
    tall = smooth(.3, 1., u)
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
        for a, b, r, q in ((hip, kl, 9.5, 8), (kl, fl, 7.5, 5.5), (hip, kr, 9.5, 8), (kr, fr, 7.5, 5.5), (arms[0], el, 7.5, 6), (el, hl, 5.8, 4), (arms[1], er, 7.5, 6), (er, hr, 5.8, 4)):
            d = smin(d, cap(p, a, b, r, q), 7)
        return min(max(d + fold * .7, 1.5 - z), cap(p, s0, s1, 1.8, 1.6))
    pts = (hip, chest, head, kl, fl, kr, fr, el, hl, er, hr, s0, s1)
    return net(f, tuple(min(q[k] for q in pts) - 36 for k in (0, 1)) + (-3,), tuple(max(q[k] for q in pts) + (36 if k < 2 else 26) for k in range(3)), 2.1)


MESHES = dict(SM_Lying=lying)
for _i in range(STEPS):
    MESHES['SM_Rise%02d' % _i] = lambda i=_i: risen((i + .5) / STEPS)
for _i in range(PIECES):
    MESHES['SM_Shard%d' % _i] = lambda i=_i: shard(i)
for _i in range(4):
    MESHES['SM_Bolt%d' % _i] = lambda i=_i: bolt(50 + i)


if __name__ == '__main__':
    for s in range(1, 9):
        f, h = fall(s)
        end = f[-1]
        order = sorted(range(1, PIECES), key=lambda i: end[i][1])
        gaps = [end[b][1] - end[a][1] - (CUTS[a + 1] - CUTS[a] + CUTS[b + 1] - CUTS[b]) / 2 for a, b in zip(order, order[1:])]
        spin = max(abs(b[i][3] - 2 * m[i][3] + a[i][3]) * RATE for a, m, b in zip(f, f[1:], f[2:]) for i in range(PIECES))
        print('seed %d: %.1f s, %d hits, first %.1f, reach %.0f..%.0f, order %s, gaps %s, hardest turn %.2f rad/s' % (
            s, len(f) / RATE, len(h), h[0][0], min(p[1] for p in end[1:]), max(p[1] for p in end), order, ' '.join('%.0f' % v for v in gaps), spin))
