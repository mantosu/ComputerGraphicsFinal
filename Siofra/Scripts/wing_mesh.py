"""Aldreth's wings: arm, wrist, four long fingers and the torn web between them, with a skeleton that folds and spreads.

Neither of the two dragons has any, so these are worked out here. Space and units are those of twin_mesh.py: X ahead, Y left, Z up.
open_ runs from 0, folded against the back, to 1, fully spread. Everything is modelled at REST, about half open, where the web is least distorted.
python wing_mesh.py [open ...] draws the whole animal with them.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import twin_mesh as tm  # noqa: E402
from boss_mesh import cross, curve, join, lerp, sub, unit  # noqa: E402
from cleft_mesh import facet  # noqa: E402
from slice_mesh import noise, smooth  # noqa: E402

sin, cos = math.sin, math.cos
REST = .55
UPPER, FORE, FINGERS = 1.55, 2.20, (4.9, 4.7, 4.1, 3.2)  # spread, they reach further than the animal is long
STOUT = 1.22  # the thickness of all of it
# Where each bone of the left wing points: folded, half open, spread. Spread, the wings stand up and turn their web to whoever is in front
KEYS = dict(up=((-.80, .42, .43), (-.38, .60, .70), (-.18, .78, .60)), arm=((.80, .27, .53), (.28, .52, .80), (.06, .74, .67)),
            f1=((-.97, .22, .02), (-.60, .62, .50), (-.14, .72, .68)), f2=((-.96, .18, -.16), (-.80, .56, .16), (-.34, .92, .22)),
            f3=((-.94, .14, -.30), (-.88, .43, -.20), (-.48, .86, -.18)), f4=((-.89, .10, -.42), (-.80, .28, -.52), (-.58, .58, -.57)))
# Other ways to carry it: folded round a body that sleeps upright in the air, streaming up behind one that falls, thrown down on the water, and laid out
# ahead over someone. All of the left wing; the other one falls a little differently. f1b and so on: the outer half of a finger, where it goes a way of its own
LIMP = dict(wrap=dict(up=(.62, .74, .05), arm=(.36, -.26, -.90), f1=(-.96, -.24, -.06), f2=(-.95, .20, -.02), f3=(-.80, .52, .30), f4=(-.60, .46, .66),
                      f1b=(-.95, -.24, .16), f2b=(-.93, -.34, .14), f3b=(-.96, -.20, .20), f4b=(-.80, -.45, .40)),
            stream=dict(up=(-.25, .55, .80), arm=(.05, .45, .89), f1=(-.10, .35, .93), f2=(-.35, .35, .87), f3=(-.55, .30, .78), f4=(-.78, .22, .58)),
            fallen=dict(up=(-.22, .80, -.56), arm=(.42, .90, -.05), f1=(.30, .95, -.02), f2=(-.25, .97, -.02), f3=(-.66, .75, -.02), f4=(-.93, .36, -.02)),
            shroud=dict(up=(.80, .35, .34), arm=(.94, -.24, -.22), f1=(.88, -.36, -.30), f2=(.95, .02, -.32), f3=(.86, .40, -.30), f4=(.62, .72, -.28)))
OTHER = dict(wrap=dict(LIMP['wrap'], arm=(.40, -.20, -.88), f1=(-.97, -.14, -.10), f1b=(-.96, -.18, .10)),
             fallen=dict(up=(-.45, .72, -.53), arm=(-.15, .97, -.05), f1=(.55, .83, -.02), f2=(.05, 1., -.02), f3=(-.42, .90, -.02), f4=(-.85, .53, -.02)))
WAYS = ('wrap', 'stream', 'fallen', 'shroud')  # in the order of aldreth_cue.wing()
JOINTS = ('up', 'arm', 'f1a', 'f1b', 'f2a', 'f2b', 'f3a', 'f3b', 'f4a', 'f4b')
HIP = (-.80, .30, 1.62 + tm.LEGS * .9)  # where the web ends on the flank


def aim(name, f):
    a, b, c = KEYS[name]
    u, v, w = (1 - f) * (1 - 2 * f), 4 * f * (1 - f), f * (2 * f - 1)
    return unit(tuple(p * u + q * v + r * w for p, q, r in zip(a, b, c)))


def pointing(name, f, other=False, level=None, outer=False):
    """Where a bone points. f: how far open, or (how far open, share of each of WAYS). level: undoes the lean of the trunk, for what lies on the ground.
    outer: the far half of a finger."""
    if not isinstance(f, tuple):
        return aim(name, f)
    d = [v * max(0., 1. - sum(f[1:])) for v in aim(name, f[0])]
    for way, share in zip(WAYS, f[1:]):
        if share > 0.:
            row = OTHER.get(way, LIMP[way]) if other else LIMP[way]
            v = unit(row.get(name + 'b', row[name]) if outer else row[name])
            if way == 'fallen' and level:
                v = tm.app(level, v)
            d = [p + share * q for p, q in zip(d, v)]
    return unit(tuple(d))


def frame(d, up):
    """A turn whose first axis is d; its third lies as near to up as it can."""
    y = unit(cross(up, d))
    z = cross(d, y)
    return tuple(zip(d, y, z))


def skeleton(open_, late=None, other=False, level=None):
    """{joint: (turn, place)} of the left wing. late(k): how open the k-th part is, 0 the arm, 1..4 the fingers, 5..8 their ends; see pointing()."""
    late = late or (lambda k: open_)
    f = late(0)

    def to(name, how):
        return pointing(name, how, other, level)
    top = unit(cross(to('f1', f), to('f4', f)))  # the upper side of the web, or the inner one while it is folded
    res, at = {}, tm.WING
    for name, long in (('up', UPPER), ('arm', FORE)):
        d = to(name, f)
        res[name] = frame(d, top), at
        at = tuple(p + q * long for p, q in zip(at, d))
    for k, long in enumerate(FINGERS):
        g, h = late(1 + k), late(5 + k)
        d, low = to('f%d' % (k + 1), g), to('f4', h)
        e = pointing('f%d' % (k + 1), h, other, level, True)
        held = 1. - sum(h[1:]) if isinstance(h, tuple) else 1.
        curl = .42 * (1. - h[1]) if isinstance(h, tuple) else .42  # folded round the body, every outer half has its own way already
        e = unit(tuple(p + q * curl for p, q in zip(e, low))) if k < 3 else unit((e[0] - (.1 * e[0] + .1) * held, e[1] - .10 * held, e[2] - .32 * held))  # fingers curve in towards their ends
        mid = tuple(p + q * long * .5 for p, q in zip(at, d))
        res['f%da' % (k + 1)], res['f%db' % (k + 1)] = (frame(d, top), at), (frame(e, top), mid)
    return res


def points(sk):
    """Shoulder, elbow, wrist and the bones of the fingers as curves."""
    s, e, w = sk['up'][1], sk['arm'][1], sk['f1a'][1]
    fingers = []
    for k, long in enumerate(FINGERS):
        mid, m = sk['f%db' % (k + 1)][1], sk['f%db' % (k + 1)][0]
        tip = tuple(p + m[i][0] * long * .5 for i, p in enumerate(mid))
        fingers.append(curve([w, lerp(w, mid, .5), mid, lerp(mid, tip, .5), tip], 200))
    return s, e, w, fingers


def on(path, t):
    x = min(len(path) - 1.001, max(0., t * (len(path) - 1)))
    i = int(x)
    return lerp(path[i], path[i + 1], x - i)


def blend(*rows):
    """Shares of joints, added up: (share, {joint: share})."""
    res = {}
    for k, w in rows:
        if k > .002:
            for j, v in w.items():
                res[j] = res.get(j, 0.) + v * k
    return res


def finger(k, u):
    g = smooth(.34, .66, u)
    return {'f%da' % (k + 1): 1 - g, 'f%db' % (k + 1): g} if 0 < g < 1 else {'f%d%s' % (k + 1, 'b' if g else 'a'): 1.}


def limb(path, radius, seg, pull, seed, flat=1.):
    """A tube with folds of hide on it. radius(t), pull(t) -> shares."""
    pos, uv, tri, share = [], [], [], []
    side, run = None, 0.
    n = len(path)
    for i, p in enumerate(path):
        t = unit(sub(path[min(i + 1, n - 1)], path[max(i - 1, 0)]))
        side = side or unit(cross(t, (0, 0, 1) if abs(t[2]) < .9 else (0, 1, 0)))
        up = unit(cross(side, t))
        side = cross(t, up)
        run += math.dist(p, path[i - 1]) if i else 0.
        f = i / (n - 1.)
        r, w = radius(f), pull(f)
        for j in range(seg):
            a = 2 * math.pi * j / seg
            d = tuple(side[k] * cos(a) * flat + up[k] * sin(a) for k in range(3))
            q = tuple(p[k] + d[k] * r for k in range(3))
            r2 = r + min(1., r / .07) * (.013 * facet(q[0] * 7 + seed, q[1] * 7, q[2] * 7) + .010 * noise(q[0] * 9 + seed, q[1] * 9, q[2] * 9) + .012 * noise(a * 1.2 + seed, run * 2.2, 3.))
            pos.append(tuple(p[k] + d[k] * r2 for k in range(3)))
            uv.append((j / seg, run))
            share.append(w)
    for i in range(n - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            tri += [(a, a + seg, b), (b, a + seg, b + seg)]
    return pos, uv, tri, share


def hook(root, out_, back, size, thick, w, seed):
    """A curved claw."""
    path = curve([tuple(root[k] - out_[k] * thick for k in range(3)), tuple(root[k] + out_[k] * size * .4 for k in range(3)), tuple(root[k] + out_[k] * size * .72 + back[k] * size * .30 for k in range(3)),
                  tuple(root[k] + out_[k] * size * .80 + back[k] * size * .72 for k in range(3))], 26)
    return limb(path, lambda t: thick * (1 - t) ** .75 + .001, 14, lambda t: w, seed)


def sheet(one, two, wide, long, seed, top, edge, sag, holes, first=0.):
    """A piece of web between two bones. one(u), two(u) -> (point, shares); edge(v): how far out it still reaches; the rest was torn away."""
    pos, uv, tri, share, keep = [], [], [], [], []
    rnd = random.Random(seed)
    rips = [(rnd.uniform(.08, .92), rnd.uniform(.10, .42), rnd.uniform(.012, .035)) for _ in range(rnd.randint(2, 4))]
    ends = []
    for j in range(wide + 1):
        v = j / wide
        e = edge(v) - .055 * abs(noise(v * 7. + seed, 1.)) - .040 * abs(noise(v * 23. + seed, 5.)) * sin(math.pi * v)
        for at, deep, w in rips:
            e -= deep * max(0., 1 - abs(v - at) / w) ** .8
        ends.append(max(.10, e))
    for i in range(long + 1):
        for j in range(wide + 1):
            v = j / wide
            u = first + (ends[j] - first) * i / long
            (p, a), (q, b) = one(u), two(u)
            gap = math.dist(p, q)
            c = lerp(p, q, v)
            belly = sin(math.pi * v) * gap * sag
            fold = .055 * gap * noise(v * 6. + seed, u * 1.6, 2.) + .022 * gap * noise(v * 17. + seed, u * 2.4, 6.) + .010 * noise(v * 41. + seed, u * 5., 9.)
            h = -belly + fold * sin(math.pi * v) ** .7
            pos.append(tuple(c[k] + top[k] * h for k in range(3)))
            uv.append((v, u))
            share.append(blend((1 - v, a), (v, b)))
            x, y, z = c
            gone = noise(x * 1.9 + seed, y * 1.9, z * 1.9) + .45 * noise(x * 5.5, y * 5.5 + seed, z * 5.5) + .2 * noise(x * 14, y * 14, z * 14 + seed)
            keep.append(gone < holes or not .10 < v < .90 or u < .22)
    n = wide + 1
    for i in range(long):
        for j in range(wide):
            a, b = i * n + j, (i + 1) * n + j
            for t in ((a, b, b + 1), (a, b + 1, a + 1)):
                if all(keep[k] for k in t):
                    tri.append(t)
    return pos, uv, tri, share


def merge(rows):
    share = [w for r in rows for w in r[3]]
    return join(*[r[:3] for r in rows]) + (share,)


def wing(side=1, fine=1.):
    """{'Arm'|'Web'|'Claw': (pos, uv, tri, [{joint: share}])} at REST; joint names end in .L or .R, 'body' is the trunk."""
    sk = skeleton(REST)
    s, e, w, fingers = points(sk)
    top = tuple(sk['f1a'][0][k][2] for k in range(3))
    seed = 3. if side > 0 else 47.
    n = lambda k: max(4, int(k * fine))  # noqa: E731
    inside = tuple(p - q * .30 for p, q in zip(s, aim('up', REST)))

    # The arm in one piece, from inside the shoulder over the elbow to the wrist
    path = curve([inside, s, lerp(s, e, .5), e, lerp(e, w, .33), lerp(e, w, .67), w, tuple(p + (q - p) * 1.04 for p, q in zip(e, w))], n(170))
    a, b = 1 / 7., 3 / 7.

    def thick(t):
        k = (t - a) / (b - a)
        if t < b:
            return STOUT * (.125 + .16 * max(0., 1 - max(0., k + .25)) ** 2 + .050 * sin(math.pi * min(1., max(0., k * 1.05))) ** 2)
        k = (t - b) / (6 / 7. - b)
        return STOUT * (.088 + .060 * sin(math.pi * min(1., k * .9 + .12)) ** 1.5 + .038 * math.exp(-(k / .10) ** 2) + .050 * math.exp(-((k - 1.) / .09) ** 2))

    def held(t):
        k, g = smooth(.04, a + .04, t), smooth(b - .05, b + .05, t)
        return blend((1 - k, {'body': 1.}), (k * (1 - g), {'up': 1.}), (k * g, {'arm': 1.}))
    arm = [limb(path, thick, n(40), held, seed)]
    for k, path in enumerate(fingers):
        def bony(t, k=k):
            return STOUT * ((.066 - .005 * k) * (1 - t) ** .75 + .009 + .020 * math.exp(-((t - .5) / .025) ** 2) + .012 * math.exp(-((t - .78) / .02) ** 2))
        arm.append(limb([on(path, i / n(110)) for i in range(n(110) + 1)], bony, n(16), lambda t, k=k: finger(k, t), seed + k * 5))

    ahead, away = aim('arm', REST), tuple(-v for v in aim('f3', REST))
    claws = [hook(w, unit(tuple(p * .8 + q for p, q in zip(ahead, away))), aim('f1', REST), .62, .070, {'arm': 1.}, seed),
             hook(w, unit(tuple(p * 1.3 + q * .3 + r * .8 for p, q, r in zip(ahead, away, top))), aim('f1', REST), .42, .050, {'arm': 1.}, seed + 1),
             hook(e, unit(tuple(p - q for p, q in zip(aim('up', REST), aim('arm', REST)))), (-.6, .1, -.6), .40, .055, {'arm': 1.}, seed + 2)]
    for k, path in enumerate(fingers):
        d = unit(sub(path[-1], path[-12]))
        claws.append(hook(path[-2], d, tuple(.5 * p for p in aim('f4', REST)), .20, .020, finger(k, 1.), seed + 6 + k))

    # The web: three sails between the fingers, one from the last finger to elbow and flank, one ahead of the arm
    web = []
    for k in range(3):
        web.append(sheet(lambda u, k=k: (on(fingers[k], u), finger(k, u)), lambda u, k=k: (on(fingers[k + 1], u), finger(k + 1, u)), n(84), n(130), seed + 11 * k, top,
                         lambda v: 1 - .30 * sin(math.pi * v) ** .75, .11, .72 - .06 * k))
    hip = HIP
    rim = [curve([w, lerp(w, e, .5), e], 60), curve([e, lerp(e, s, .5), s], 60), curve([s, (.25, .36, s[2] - .10), (-.30, .33, hip[2] + .10), hip], 60)]
    under = tuple(-.05 * v for v in top)

    def flank(u):
        """Along the arm to the shoulder, then down the side."""
        if u < .40:
            k = u / .40
            p, share = on(rim[0], k), blend((1 - smooth(.85, 1.15, k), {'arm': 1.}), (smooth(.85, 1.15, k), {'up': 1.}))
        elif u < .62:
            k = (u - .40) / .22
            g, q = smooth(-.15, .15, k), smooth(.75, 1., k)
            p, share = on(rim[1], k), blend(((1 - g), {'arm': 1.}), (g * (1 - q), {'up': 1.}), (g * q, {'body': 1.}))
        else:
            p, share = on(rim[2], (u - .62) / .38), {'body': 1.}
        return tuple(a + b for a, b in zip(p, under)), share
    web.append(sheet(lambda u: (on(fingers[3], u), finger(3, u)), flank, n(120), n(130), seed + 41, top, lambda v: 1 - .20 * sin(math.pi * v) ** .8, .09, .66))

    def bones(t):
        k = t * 2
        return (on(rim[1], 1 - k), blend((1 - smooth(.8, 1.2, k), {'up': 1.}), (smooth(.8, 1.2, k), {'arm': 1.}))) if k < 1 else \
            (on(rim[0], 2 - k), blend((1 - smooth(.8, 1.2, k), {'up': 1.}), (smooth(.8, 1.2, k), {'arm': 1.})))

    def leading(t):
        p = lerp(s, w, t)
        bow = 4 * t * (1 - t) * .42
        return tuple(p[k] + (e[k] - (s[k] + w[k]) / 2) * bow for k in range(3)), {'body': 1 - t, 'arm': t}
    front = [[], [], [], []]
    m = n(70)
    for i in range(m + 1):
        for j in range(n(26) + 1):
            t, v = i / m, j / n(26)
            (p, x), (q, y) = bones(t), leading(t)
            c = lerp(p, q, v)
            h = .05 * sin(math.pi * v) * sin(math.pi * t) + .02 * noise(t * 9 + seed, v * 3., 1.) * sin(math.pi * v)
            front[0].append(tuple(c[k] + top[k] * h for k in range(3)))
            front[1].append((v, t))
            front[3].append(blend((1 - v, x), (v, y)))
    c = n(26) + 1
    for i in range(m):
        for j in range(c - 1):
            a, b = i * c + j, (i + 1) * c + j
            front[2] += [(a, b, b + 1), (a, b + 1, a + 1)]
    web.append(tuple(front))

    res = {}
    for label, rows in (('Arm', arm), ('Web', web), ('Claw', claws)):
        pos, uv, tri, share = merge(rows)
        tail = '.L' if side > 0 else '.R'
        share = [{(j if j == 'body' else j + tail): v for j, v in q.items()} for q in share]
        res[label] = ([(x, y * side, z) for x, y, z in pos], uv, tri if side > 0 else [(a, c, b) for a, b, c in tri], share)
    return res


def mirrored(m):
    """(turn, place) of the other wing."""
    r, p = m
    s = (1, -1, 1)
    return tuple(tuple(r[i][j] * s[i] * s[j] for j in range(3)) for i in range(3)), (p[0], -p[1], p[2])


def bones(open_l, open_r=None, late_l=None, late_r=None, level=None):
    """{joint.L / joint.R: (turn, place)}"""
    res = {j + '.L': m for j, m in skeleton(open_l, late_l, False, level).items()}
    res.update({j + '.R': mirrored(m) for j, m in skeleton(open_l if open_r is None else open_r, late_r, True, level and mirrored((level, (0., 0., 0.)))[0]).items()})
    return res


def posed(part, now, rest):
    """Points of a part carried by its joints; 'body' stays."""
    pos, _, tri, share = part
    delta = {}
    for j in now:
        r, p = rest[j]
        m = tm.mat(now[j][0], tuple(zip(*r)))
        q = tm.app(m, p)
        delta[j] = m, tuple(now[j][1][i] - q[i] for i in range(3))
    out = []
    for p, w in zip(pos, share):
        t = [0., 0., 0.]
        for j, v in w.items():
            if j == 'body':
                a = p
            else:
                m, d = delta[j]
                a = tm.app(m, p)
                a = a[0] + d[0], a[1] + d[1], a[2] + d[2]
            for i in range(3):
                t[i] += a[i] * v
        out.append(tuple(t))
    return out, tri


def look(job):
    import json
    import glb_read
    open_, views, size = job
    b = tm.twin_body(2)
    h = tm.horns()
    parts, tint = [(b[0], b[2]), (h[0], h[2])], [(190, 188, 182), (225, 205, 170)]
    pts, tri = json.load(open(os.path.join(HERE, '..', 'Saved', 'DragonCheck', 'elder_lite.json')))
    for k, col in (('A', (170, 195, 225)), ('B', (175, 170, 210))):
        f = tm.bender(k)
        parts.append((tm.settle([f(p) for p in pts], pts), tri))
        tint.append(col)
    full, ftri = tm.elder()
    f = tm.bender('C')
    sp, st, _, used = tm.stump(full, ftri)
    parts.append((tm.settle([f(p) for p in sp], [full[i] for i in used]), st))
    bp, _, bt = tm.vertebra()
    parts.append(([f(p) for p in bp], bt))
    tint += [(200, 165, 160), (235, 228, 205)]
    now, rest = bones(open_), bones(REST)
    for side in (1, -1):
        got = wing(side, .6)
        for label, col in (('Arm', (180, 180, 178)), ('Web', (150, 128, 128)), ('Claw', (235, 228, 205))):
            parts.append(posed(got[label], now, rest))
            tint.append(col)
    path = os.path.join(HERE, '..', 'Saved', 'DragonCheck', 'wings_%.2f.png' % open_)
    glb_read.draw(parts, path, views, size, tint)
    return path


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(float(v), ('low', 'left', 'quarter'), 760) for v in sys.argv[1:] or ('.1', '.5', '1')]
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(look, jobs):
            print(line, flush=True)
