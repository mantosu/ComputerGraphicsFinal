"""Bones and motion for the two-headed Aldreth: writes SK_TwinBody, SK_TwinHeadA, SK_TwinHeadB and SK_TwinWings with one long clip each.

The body moves on Hell Drake's own skeleton and idle clip (Byuuru), slowed down to the pace of something 44 m tall; its feet stay where
they are while the legs fold and push it up. Each neck is a chain of joints along the elder dragon's (eon) spine, bent by the same turns
that pose it in twin_mesh.py; its root rides on the drake's back bone, and the lower jaw (jaw_mesh.py) hangs on the skull.
All joints hang directly under one root and are baked in stage space, so the three files always fit together.

python make: twin_rig.py [Body HeadA HeadB Points]    python look: twin_rig.py look 0 30 40 ...
Joint space is that of twin_mesh.py: drake units, X ahead, Y left, Z up.
"""
import array
import functools
import json
import math
import os
import random
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import aldreth_cue as cue  # noqa: E402
import glb_read  # noqa: E402
import jaw_mesh as jm  # noqa: E402
import twin_mesh as tm  # noqa: E402
import wing_mesh as wm  # noqa: E402
from slice_mesh import smooth  # noqa: E402

OUT = os.path.join(HERE, '..', 'SourceAssets', 'cine')
FRAMES = int(cue.END * cue.FPS) + 1
IDLE = int(round(cue.BREATH * cue.FPS))  # frames in one slow round of the idle clip: chest and necks breathe together
CHEST = 'back'
LINKS = 40  # joints along a neck
ONE = ((1., 0., 0.), (0., 1., 0.), (0., 0., 1.))


# ---------------------------------------------------------------- small matrices: (3x3 turn, place)
def flip(m):
    return tuple(zip(*m))


def then(a, b):
    """First b, then a."""
    p = tm.app(a[0], b[1])
    return tm.mat(a[0], b[0]), (p[0] + a[1][0], p[1] + a[1][1], p[2] + a[1][2])


def about(turn, centre, move=(0., 0., 0.)):
    """Turn about a point, then move."""
    p = tm.app(turn, centre)
    return turn, tuple(centre[i] - p[i] + move[i] for i in range(3))


def spin(axis, degrees):
    """Turn about any axis of length one."""
    (x, y, z), c, s = axis, math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    k = 1 - c
    return (c + x * x * k, x * y * k - z * s, x * z * k + y * s), (y * x * k + z * s, c + y * y * k, y * z * k - x * s), (z * x * k - y * s, z * y * k + x * s, c + z * z * k)


def undo(a):
    r = flip(a[0])
    p = tm.app(r, a[1])
    return r, (-p[0], -p[1], -p[2])


# ---------------------------------------------------------------- the body's skeleton
def stage_turn(m):
    """Rotation part of a node matrix, in stage axes."""
    cols = []
    for j in range(3):
        n = math.sqrt(sum(m[i][j] ** 2 for i in range(3)))
        cols.append([m[i][j] / n for i in range(3)])
    src = (2, 0, 1)  # stage x, y, z come from file z, x, y
    return tuple(tuple(cols[src[j]][src[i]] for j in range(3)) for i in range(3))


def shape(p):
    """Where broadening and bending the tail take a joint."""
    return tm.swing_tail(tm.long(tm.tall(tm.build(p))))


def heading(x):
    return tm.heading(tm.long((x * .86, 0., 0.))[0])


def idle():
    """{joint: (rest place, [(turn, place) for every frame of the slow round])}"""
    js, blob = glb_read.open_glb(tm.DRAKE)
    joints = js['skins'][0]['joints']
    name = {j: js['nodes'][j]['name'].rsplit('_', 1)[0] for j in joints}
    clip = js['animations'][0]
    end = max(js['accessors'][s['input']]['max'][0] for s in clip['samplers'])
    cache, plain = {}, glb_read.accessor
    glb_read.accessor = lambda a, b, i: cache[i] if i in cache else cache.setdefault(i, plain(a, b, i))  # the clip is read many times
    try:
        rounds = [glb_read.worlds(js, blob, 0, end * k / IDLE) for k in range(IDLE)]
    finally:
        glb_read.accessor = plain
    res = {}
    for j in joints:
        first = glb_read.to_stage([r[3] for r in rounds[0][j]])
        z = tm.turn(math.degrees(heading(first[0])), 0, 0)
        back = flip(stage_turn(rounds[0][j]))
        path = []
        for w in rounds:
            r = tm.mat(stage_turn(w[j]), back)
            path.append((tm.mat(tm.mat(z, r), flip(z)), shape(glb_read.to_stage([q[3] for q in w[j]]))))
        res[name[j]] = (shape(first), rounded(path))
    return res


def upright(m):
    """The nearest proper turn to an averaged one."""
    def unit(v):
        n = math.sqrt(sum(q * q for q in v))
        return tuple(q / n for q in v)
    x = unit(m[0])
    d = sum(a * b for a, b in zip(x, m[1]))
    y = unit([b - d * a for a, b in zip(x, m[1])])
    return x, y, (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])


def rounded(path, wide=11, spread=4.2):
    """Takes the corners off a looping motion: slowed down this much, every key of the clip would show as a twitch."""
    taps = [(k, math.exp(-.5 * (k / spread) ** 2)) for k in range(-wide, wide + 1)]
    total = sum(w for _, w in taps)
    flat = [[v for row in m for v in row] + list(p) for m, p in path]
    n = len(flat)
    res = []
    for f in range(n):
        q = [0.] * 12
        for k, w in taps:
            for i, v in enumerate(flat[(f + k) % n]):
                q[i] += v * w
        q = [v / total for v in q]
        res.append((upright((q[0:3], q[3:6], q[6:9])), tuple(q[9:12])))
    return res


def between(a, b, k, centre):
    """A share k of b in a, for two ways to carry the same point."""
    p, q = then(a, (ONE, centre))[1], then(b, (ONE, centre))[1]
    m = upright([[u + (v - u) * k for u, v in zip(x, y)] for x, y in zip(a[0], b[0])])
    r = tm.app(m, centre)
    return m, tuple(u + (v - u) * k - w for u, v, w in zip(p, q, r))


def breathing(path, t):
    """Where the idle clip has a joint at a second of the film. While nothing in there breathes, the clip stands still."""
    x = cue.lung(t) * cue.FPS
    i, g = int(x) % IDLE, x - int(x)
    if g < 1e-4:
        return path[i]
    (m, p), (n, q) = path[i], path[(i + 1) % IDLE]
    return upright([[u + (v - u) * g for u, v in zip(a, b)] for a, b in zip(m, n)]), tuple(u + (v - u) * g for u, v in zip(p, q))


def stand(t):
    """The trunk: hanging, falling, lying, then heaved up, chest first; it gives under every step and leans onto the legs that carry it."""
    alive = cue.at(cue.LIFE, t)
    return about(tm.turn(cue.trunk('yaw', t) + .4 * cue.trunk('roll', t - .2), cue.trunk('pitch', t), cue.trunk('roll', t) + .35 * alive * cue.wander(t, 91, .14)), (-.45, 0., 1.2),
                 (cue.trunk('ahead', t) + .010 * alive * cue.wander(t, 92, .12), cue.trunk('aside', t) + .012 * alive * cue.wander(t, 93, .13), cue.trunk('low', t)))


# Joints of a leg: where it turns, where it folds, where it is held, what goes along with the fold, what stays on the ground
FRONT, HIND = ('arm', 'elbow', 'handIK', ('handIK', 'elbow.001')), ('leg', 'knee', 'ankle', ('ankle', 'legIK', 'foot'))


def arc(a, b):
    """Shortest turn from one direction to another."""
    na, nb = math.sqrt(sum(v * v for v in a)), math.sqrt(sum(v * v for v in b))
    a, b = [v / na for v in a], [v / nb for v in b]
    x, y, z = a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]
    c = sum(p * q for p, q in zip(a, b))
    k = 1 / (1 + c)
    return (k * x * x + c, k * x * y - z, k * x * z + y), (k * x * y + z, k * y * y + c, k * y * z - x), (k * x * z - y, k * y * z + x, k * z * z + c)


def fold(hip, knee, foot, side, g, aim):
    """(turn of the upper leg, turn of the lower one) that bring the foot to aim while the trunk moves by g."""
    top, kept = then(g, (ONE, hip))[1], then(g, (ONE, knee))[1]
    one, two = math.dist(hip, knee), math.dist(knee, foot)
    line = [aim[i] - top[i] for i in range(3)]
    d = math.sqrt(sum(v * v for v in line))
    line = [v / d for v in line]
    d = min(max(d, abs(one - two) * 1.02), (one + two) * .9995)
    a = (one * one - two * two + d * d) / (2 * d)
    h = math.sqrt(max(0., one * one - a * a))
    low = max(0., -g[1][2])
    out = [kept[i] - top[i] + (0., side * .5 * low, 0.)[i] for i in range(3)]
    k = sum(p * q for p, q in zip(out, line))
    out = [p - k * q for p, q in zip(out, line)]
    n = math.sqrt(sum(v * v for v in out)) or 1.
    bent = tuple(top[i] + line[i] * a + out[i] / n * h for i in range(3))
    upper = then(about(arc([kept[i] - top[i] for i in range(3)], [bent[i] - top[i] for i in range(3)]), top), g)
    return upper, about(arc([knee[i] - foot[i] for i in range(3)], [bent[i] - aim[i] for i in range(3)]), foot, tuple(aim[i] - foot[i] for i in range(3)))


TAIL = ('tail',) + tuple('tail%d' % k for k in range(2, cue.TAIL + 1))
THICK = (.5, .5, .45, .43, .37, .38, .35, .27, .23, .20, .17, .12, .10, .09, .05, .04, .10, .02)  # from its middle down to its skin, joint by joint
FIN = (-.733, .650, -.110)  # from the last joint to where the blade at its end is over
# How a leg hangs from a body in the air, and how the fall drags it up: (ahead, out, up) in the body's own space, degrees the toes hang
HANGS = {'arm': ((-.94, -.30, .55), 125.), 'leg': ((-.42, -.20, .80), 122.)}  # asleep it is upright: hands on the breast, feet drawn up, claws down
DRAGGED = {'arm': ((-.30, .34, .50), 78.), 'leg': ((-.34, .26, .34), 66.)}


def footing(bones, leg, f):
    """What carries a foot at a frame: its place on the ground, or the body while it is in the air."""
    t = f / cue.FPS
    side = 1 if leg.endswith('L') else -1
    place = breathing(bones[{'arm': FRONT, 'leg': HIND}[leg[:3]][2] + leg[3:]][1], t)[1]
    go, out, toes, up, dip = cue.step(leg, t)
    ground, air = about(tm.turn(side * toes, dip, 0.), place, (go, side * out, up)), cue.aloft(t)
    if air <= 0:
        return ground
    k = cue.flung(t)
    (a, slack), (b, tight) = HANGS[leg[:3]], DRAGGED[leg[:3]]
    a, b = ((v[0], v[1] * side, v[2]) for v in (a, b))
    hung = then(stand(t), about(tm.turn(0., slack + (tight - slack) * k, 0.), place, tuple(p + (q - p) * k for p, q in zip(a, b))))
    return hung if air >= 1 else between(ground, hung, air, place)


def whipped(now, g, t):
    """{joint of the tail: (turn, place)}: it swings, it hangs, and where the ground is, it lies on it."""
    names = [b for b in TAIL if b in now] + ['tailtip']
    places = [now[b][1] for b in names] + [then(now['tailtip'], (ONE, FIN))[1]]
    whip, res = (ONE, (0., 0., 0.)), {}
    for k, (b, here, far) in enumerate(zip(names, places, places[1:])):
        wide = math.hypot(far[0] - here[0], far[1] - here[1])
        across = (here[1] - far[1]) / wide, (far[0] - here[0]) / wide, 0.
        aside, hang = cue.tail(k, t)
        for _ in range(3):
            bent = then(whip, about(tm.mat(tm.turn(aside, 0., 0.), spin(across, hang)), here))
            p, q = then(g, then(bent, (ONE, here)))[1], then(g, then(bent, (ONE, far)))[1]
            need = .6 * THICK[min(k + 1, len(THICK) - 1)]
            if q[2] >= need - 1e-4:
                break
            d = math.dist(p, q)
            hang -= math.degrees(math.asin(max(-1., min(1., (need - p[2]) / d))) - math.asin(max(-1., min(1., (q[2] - p[2]) / d))))
        whip = bent
        res[b] = then(g, then(whip, now[b]))
    return res


def pose(bones, f):
    """{joint: (turn, place)} of the body at a frame."""
    t = f / cue.FPS
    g = stand(t)
    now = {b: breathing(path, t) for b, (_, path) in bones.items()}
    res = {b: then(g, m) for b, m in now.items()}
    res.update(whipped(now, g, t))
    for end, side in (('.L', 1), ('.R', -1)):
        for hip, knee, hold, stay in (FRONT, HIND):
            put = footing(bones, hip + end, f)
            foot = now[hold + end][1]
            upper, lower = fold(now[hip + end][1], now[knee + end][1], foot, side, g, then(put, (ONE, foot))[1])
            res[hip + end], res[knee + end] = then(upper, now[hip + end]), then(lower, now[knee + end])
            for b in stay:
                b = b.replace('.001', '') + end + ('.001' if '.001' in b else '')
                if b in now:
                    res[b] = then(put, now[b])
    return res


def chest(bones, f):
    rest, path = bones[CHEST]
    r, p = breathing(path, f / cue.FPS)
    return about(r, rest, tuple(p[i] - rest[i] for i in range(3)))


# ---------------------------------------------------------------- the necks
def chain(which, turns=None):
    """World place of every joint of a neck: list of (turn, place), the last one carries the skull."""
    pose = dict(tm.POSE[which])
    if turns:
        (a0, b0, *_), (a1, b1, *_) = pose['bends']
        pose['bends'] = ((a0, b0) + tuple(turns[:3]), (a1, b1) + tuple(turns[3:6]), (9.4, 12.7, 0., turns[6], 0.))
    base, at = tm.turn(pose['yaw'], pose['pitch'], pose['roll']), pose['at']
    table = tm.spine(pose)
    res = []
    for k in range(LINKS + 1):
        m, c = table[k * tm.STEPS // LINKS]
        p = tm.app(base, c)
        res.append((tm.mat(base, m), tuple(at[i] + p[i] * tm.SCALE for i in range(3))))
    return res


@functools.lru_cache(None)
def feelers(which):
    """What of a neck and its head would touch the ground first: {link: [points in that link's own space]}, the outermost ones in many directions."""
    f, back = tm.bender(which), [undo(m) for m in chain(which)]
    rows = {}
    with open(os.path.join(HERE, '..', 'Saved', 'DragonCheck', 'elder_lite.json')) as src:
        for p in json.load(src)[0]:
            s = (p[0] - tm.ROOT[0]) * tm.UP[0] + (p[2] - tm.ROOT[2]) * tm.UP[2]
            if which == 'C' and s > tm.CUT - .6:
                continue
            k = LINKS if s >= tm.NECK - .2 else int(round(s / tm.NECK * LINKS / 4.)) * 4
            if k >= 8:
                rows.setdefault(k, []).append(then(back[k], (ONE, f(p)))[1])
    res = {}
    for k, pts in rows.items():
        many, best = 34 if k == LINKS else 16, set()
        for i in range(many):  # evenly over a sphere
            z = 1 - (2 * i + 1.) / many
            a, r = i * 2.39996, math.sqrt(1 - z * z)
            best.add(max(pts, key=lambda q: q[0] * r * math.cos(a) + q[1] * r * math.sin(a) + q[2] * z))
        res[k] = sorted(best)
    return res


SINKS = .02  # how deep a head or a neck lies in the water, drake units


def lowest(which, turns, ride, first, last):
    """Height over the ground of the lowest point between two links of a neck."""
    links, best = chain(which, turns), 9.
    for k, pts in feelers(which).items():
        if first <= k <= last:
            r, p = then(ride, links[k])
            best = min(best, min(r[2][0] * q[0] + r[2][1] * q[1] + r[2][2] * q[2] for q in pts) + p[2])
    return best + SINKS


def lying(which, v, ride):
    """The same turns with nothing left to carry the far half of the neck: it sinks until it or the head touches the water."""
    v, lo, hi = list(v), -90., 80.
    for _ in range(13):
        v[4] = (lo + hi) / 2
        if lowest(which, v, ride, 24, LINKS) > 0.:
            lo = v[4]
        else:
            hi = v[4]
    v[4] = lo
    return v


def turns_at(which, t, ride):
    """cue.neck(), but the ground is hard: what would sink into it is held up, the near half by the shoulders, the far half by its own bend.
    And what nothing carries, see cue.LAID, sinks until it lies there."""
    v = cue.neck(which, t)
    laid = cue.at(cue.LAID[which], t)
    if laid > 0.:
        low = lying(which, v, ride)
        if low[4] > 0.:  # no longer lying but hanging: near the end of its reach that bend shot up and stopped dead, and the head was jerked down and let go again
            low[4] = 25. * (1. - math.exp(-low[4] / 25.))
        v = [p + (q - p) * laid for p, q in zip(v, low)]
    for i, first, last, most in ((1, 8, 20, 60.), (4, 21, LINKS, 80.)):
        if lowest(which, v, ride, first, last) >= -1e-3:
            continue
        lo, hi, was = 0., most, v[i]
        for _ in range(13):
            mid = (lo + hi) / 2
            v[i] = was - mid
            if lowest(which, v, ride, first, last) < 0.:
                lo = mid
            else:
                hi = mid
        v[i] = was - hi
    return v


def neck_pull(q):
    """Which joints carry a point of the elder dragon: {link number or 'chest': share}."""
    s = min(tm.NECK, max(0., (q[0] - tm.ROOT[0]) * tm.UP[0] + (q[2] - tm.ROOT[2]) * tm.UP[2]))
    k = s / tm.NECK * LINKS
    i = min(LINKS - 1, int(k))
    g, w = k - i, 1 - smooth(.2, 3.6, tm.above_cut(q))  # near the shoulders the skin belongs to the chest
    return {n: v for n, v in (('chest', w), (i, (1 - w) * (1 - g)), (i + 1, (1 - w) * g)) if v > .004}


def neck_motion(which, bones):
    """[{joint: (turn, place)} for every frame]; 'chest' is a delta that leaves resting points alone."""
    res = []
    for f in range(FRAMES):
        t = f / cue.FPS
        ride = then(stand(t), chest(bones, f))
        now = {'chest': ride}
        for k, m in enumerate(chain(which, turns_at(which, t, ride))):
            now[k] = then(ride, m)
        now['open'], now['jaw'] = cue.at(cue.TRACKS['Eye' + which], t), cue.jaw(which, t)
        res.append(now)
    return res


def with_jaw(share, w):
    """Share of the neck joints and of the jaw, by joint name."""
    res = {k: v * (1 - w) for k, v in share.items() if w < .996}
    if w > .004:
        res['jaw'] = w
    return res


def jaw_home(which, rest):
    return rest[-1][0], tm.bender(which)((jm.HINGE[0], jm.mid(jm.HINGE[0]), jm.HINGE[1]))


def dropped(skull, back, home, degrees):
    """Place of the jaw on a skull; back undoes the resting skull."""
    r, p = then(skull, then(back, home))
    return tm.mat(r, tm.turn(0., degrees, 0.)), p


# ---------------------------------------------------------------- files
def quat(m):
    """Of a turn in stage axes, as glTF wants it (Y and Z change places there)."""
    s = (0, 2, 1)
    r = [[m[s[i]][s[j]] for j in range(3)] for i in range(3)]
    tr = r[0][0] + r[1][1] + r[2][2]
    if tr > 0:
        k = math.sqrt(tr + 1) * 2
        q = ((r[2][1] - r[1][2]) / k, (r[0][2] - r[2][0]) / k, (r[1][0] - r[0][1]) / k, k / 4)
    else:
        i = max(range(3), key=lambda n: r[n][n])
        j, l = (i + 1) % 3, (i + 2) % 3
        k = math.sqrt(max(1e-12, 1 + r[i][i] - r[j][j] - r[l][l])) * 2
        q = [0.] * 4
        q[i], q[j], q[l], q[3] = k / 4, (r[j][i] + r[i][j]) / k, (r[l][i] + r[i][l]) / k, (r[l][j] - r[j][l]) / k
    n = math.sqrt(sum(v * v for v in q))
    return [v / n for v in q]


def point_normals(pos, tri):
    at, ids = {}, []
    for p in pos:
        ids.append(at.setdefault((round(p[0], 5), round(p[1], 5), round(p[2], 5)), len(at)))
    flat = [None] * len(at)
    for p, i in zip(pos, ids):
        flat[i] = p
    n = tm.normals(flat, [(ids[a], ids[b], ids[c]) for a, b, c in tri])
    return [n[i] for i in ids]


def write(name, parts, joints, motion):
    """parts: [(material, pos, uv, tri, [{joint: share}], [how much of a scar] or None)], the last goes into a second uv;
    joints: [(name, rest)]; motion[joint name] = [(turn, place, scale)] per frame."""
    blob, views, acc = bytearray(), [], []

    def add(data, kind, wide, count, target=None, **more):
        while len(blob) % 4:
            blob.append(0)
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data) * data.itemsize, **({'target': target} if target else {})))
        blob.extend(data.tobytes())
        acc.append(dict(bufferView=len(views) - 1, componentType=kind, count=count, type=wide, **more))
        return len(acc) - 1

    number = {n: i + 1 for i, (n, _) in enumerate(joints)}  # the skin's own joint 0 is the root
    prims = []
    for mat, pos, uv, tri, pull, marks in parts:
        p, n, u, j, w, ix, u1 = (array.array(c) for c in 'fffHfIf')
        for m in marks or [0.] * len(pos):
            u1.extend((m, 0.))
        for x, y, z in pos:
            p.extend((x, z, y))
        for x, y, z in point_normals(pos, tri):
            n.extend((x, z, y))
        for t in uv:
            u.extend(t)
        for share in pull:
            top = sorted(share.items(), key=lambda q: -q[1])[:4]
            total = sum(v for _, v in top)
            top += [(top[0][0], 0.)] * (4 - len(top))
            j.extend(number[k] for k, _ in top)
            w.extend(v / total for _, v in top)
        for a, b, c in tri:
            ix.extend((a, c, b))
        count = len(pos)
        prims.append(dict(material=len(prims), indices=add(ix, 5125, 'SCALAR', len(ix), 34963), attributes=dict(
            POSITION=add(p, 5126, 'VEC3', count, 34962, min=[min(p[k::3]) for k in range(3)], max=[max(p[k::3]) for k in range(3)]),
            NORMAL=add(n, 5126, 'VEC3', count, 34962), TEXCOORD_0=add(u, 5126, 'VEC2', count, 34962), TEXCOORD_1=add(u1, 5126, 'VEC2', count, 34962),
            JOINTS_0=add(j, 5123, 'VEC4', count, 34962), WEIGHTS_0=add(w, 5126, 'VEC4', count, 34962))))

    # Node 0 carries the skin, node 1 is the root, the joints follow
    nodes = [dict(name=name, mesh=0, skin=0), dict(name=name + '_Root', children=[i + 2 for i in range(len(joints))])]
    bind = array.array('f', [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
    for n, (r, p) in joints:
        nodes.append(dict(name=n, translation=[p[0], p[2], p[1]], rotation=quat(r)))
        ri, pi = undo((r, p))
        s = (0, 2, 1)
        for col in range(3):
            bind.extend([ri[s[row]][s[col]] for row in range(3)] + [0.])
        bind.extend((pi[0], pi[2], pi[1], 1.))
    skin = dict(joints=[i + 1 for i in range(len(joints) + 1)], skeleton=1, inverseBindMatrices=add(bind, 5126, 'MAT4', len(joints) + 1))

    for q in nodes[2:]:
        q['name'] = q['name'].replace('.', '_')
    clock = array.array('f', [f / cue.FPS for f in range(FRAMES)])
    clock = add(clock, 5126, 'SCALAR', FRAMES, min=[0.], max=[(FRAMES - 1) / cue.FPS])
    samplers, channels = [], []
    for i, (n, _) in enumerate(joints):
        t, r, s, last = array.array('f'), array.array('f'), array.array('f'), None
        for turn, p, size in motion[n]:
            t.extend((p[0], p[2], p[1]))
            q = quat(turn)
            if last and sum(a * b for a, b in zip(q, last)) < 0:
                q = [-v for v in q]
            r.extend(q)
            last = q
            s.extend((size[0], size[2], size[1]))
        for path, data, wide in (('translation', t, 'VEC3'), ('rotation', r, 'VEC4')) + ((('scale', s, 'VEC3'),) if min(s) < .999 else ()):
            samplers.append(dict(input=clock, output=add(data, 5126, wide, FRAMES), interpolation='LINEAR'))
            channels.append(dict(sampler=len(samplers) - 1, target=dict(node=i + 2, path=path)))

    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0, 1])], nodes=nodes, skins=[skin], meshes=[dict(name=name, primitives=prims)],
               materials=[dict(name=m[0], doubleSided=True) for m in parts], animations=[dict(name=name + '_Wake', samplers=samplers, channels=channels)],
               buffers=[dict(byteLength=len(blob))], bufferViews=views, accessors=acc)
    head = json.dumps(doc).encode()
    head += b' ' * (-len(head) % 4)
    while len(blob) % 4:
        blob.append(0)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + '.glb'), 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(blob)))
        f.write(struct.pack('<I4s', len(head), b'JSON') + head)
        f.write(struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    return '%s: %d points, %d triangles, %d joints, %.0f MB' % (name, sum(len(p[1]) for p in parts), sum(len(p[3]) for p in parts), len(joints) + 1, len(blob) / 1e6)


FULL = (1., 1., 1.)


def make_body():
    bones = idle()
    pull, source, marks = [], [], []
    pos, uv, tri = tm.twin_body(3, pull, source, marks)
    skin_, marks = [pull[i] for i in source], [marks[i] for i in source]
    hp, hu, ht = tm.horns()
    cell, grid = .15, {}
    for i, p in enumerate(pos):
        grid.setdefault((int(p[0] // cell), int(p[1] // cell), int(p[2] // cell)), []).append(i)
    # A horn is stiff: all of it follows the skin at its foot
    horn = []
    group = tm.islands(len(hp), ht)
    foot = {}
    for i, g in enumerate(group):
        foot.setdefault(g, []).append(i)
    follow = {}
    for g, ids in foot.items():
        best = None
        for i in ids[:23]:  # the first ring of a tube
            p = hp[i]
            k = [int(v // cell) for v in p]
            for a in range(-1, 2):
                for b in range(-1, 2):
                    for c in range(-1, 2):
                        for n in grid.get((k[0] + a, k[1] + b, k[2] + c), ()):
                            d = math.dist(p, pos[n])
                            if best is None or d < best[0]:
                                best = (d, n)
        follow[g] = skin_[best[1]] if best else {CHEST: 1.}
    horn = [follow[g] for g in group]
    used = {b for w in skin_ + horn for b in w}
    joints = [(b, (ONE, bones[b][0])) for b in sorted(used)]
    motion = {b: [] for b in used}
    for f in range(FRAMES):
        now = pose(bones, f)
        for b in used:
            motion[b].append(now[b] + (FULL,))
    return write('SK_TwinBody', [('Skin', pos, uv, tri, skin_, marks), ('Horn', hp, hu, ht, horn, None)], joints, motion)


def make_head(which):
    bones = idle()
    pts, tri = tm.elder()
    f = tm.bender(which)
    wounded, marks = tm.scarred(which, pts, tri)
    pos = tm.settle([f(p) for p in wounded], pts)
    names = {k: 'n%02d' % k for k in range(LINKS + 1)}
    names['chest'] = 'chest'
    rest = chain(which)
    joints = [('chest', (ONE, (0., 0., 0.)))] + [(names[k], m) for k, m in enumerate(rest)]

    # The mouth: the lips are cut apart, the lower half hangs on a joint of its own
    hinge, back0, skull = jaw_home(which, rest), undo(rest[-1]), names[LINKS]
    joints.append(('jaw', hinge))
    _, tri, share, source = jm.split(pts, tri)
    pull = [with_jaw({names[k]: v for k, v in neck_pull(pts[i]).items()}, w) for i, w in zip(source, share)]
    pos, marks, plain = [pos[i] for i in source], [marks[i] for i in source], [pts[i] for i in source]
    mouth = [(label, [f(p) for p in mp], mu, mt, [with_jaw({skull: 1.}, w) for w in ms], None) for label, (mp, mu, mt, ms) in jm.inside(pts).items()]

    # Eyes, each behind an upper and a lower lid that turn about its length
    epos, euv, etri = tm.eyes(which)
    half = len(epos) // 2
    epull, spots = [], []
    for i, (x, y, z) in enumerate(tm.eye_points(pts)):
        side = 1 if y > tm.ROOT[1] else -1
        home = rest[-1][0], f((x, y - .02 * side, z))
        joints += [('eye%d' % i, home), ('lidU%d' % i, home), ('lidD%d' % i, home)]
        spots.append((side, undo(rest[-1]), home))
        epull += [{'eye%d' % i: 1.}] * half
    lpos, luv, ltri, lpull = [], [], [], []
    for k, (lp, lu, lt) in enumerate(tm.lids(which)):
        ltri += [tuple(v + len(lpos) for v in t) for t in lt]
        lpos, luv, lpull = lpos + lp, luv + lu, lpull + [{'lid%s%d' % ('UD'[k % 2], k // 2): 1.}] * len(lp)
    motion = {n: [] for n, _ in joints}
    for now in neck_motion(which, bones):
        for k, n in names.items():
            motion[n].append(now[k] + (FULL,))
        motion['jaw'].append(dropped(now[LINKS], back0, hinge, now['jaw']) + (FULL,))
        e = now['open']
        for i, (side, back, home) in enumerate(spots):
            place = then(now[LINKS], then(back, home))
            motion['eye%d' % i].append(place + (FULL,))
            for lid, wide in (('lidU', 92.), ('lidD', -14.)):
                motion['%s%d' % (lid, i)].append((tm.mat(place[0], spin(tm.LID_AXIS, side * wide * e)), place[1], FULL))
    uv = [(p[0] * .1, p[2] * .1 + p[1] * .03) for p in plain]
    return write('SK_TwinHead' + which, [('Hide', pos, uv, tri, pull, marks), ('Eyes', epos, euv, etri, epull, None), ('HideLid', lpos, luv, ltri, lpull, None)] + mouth, joints, motion)


# ---------------------------------------------------------------- the wings and the third neck
def wings_at(t, ride):
    return wm.bones(cue.wing(0, t, 0), cue.wing(1, t, 0), lambda k: cue.wing(0, t, k), lambda k: cue.wing(1, t, k), flip(ride[0]))


def rest_parts(fine=1.):
    """([(label, pos, uv, tri, [{joint: share}], marks)], {joint: resting place}) of everything that neither the body nor the two heads carry."""
    parts = []
    both = [wm.wing(side, fine) for side in (1, -1)]
    for label in ('Arm', 'Web', 'Claw'):
        pos, uv, tri, share = wm.merge([w[label] for w in both])
        parts.append((label, pos, uv, tri, [{('chest' if j == 'body' else j): v for j, v in w.items()} for w in share], None))
    full, ftri = tm.elder()
    f = tm.bender('C')
    names = {k: 's%02d' % k for k in range(LINKS + 1)}
    names['chest'] = 'chest'
    sp, st, marks, used = tm.stump(full, ftri)
    parts.append(('Stump', tm.settle([f(p) for p in sp], [full[i] for i in used]), [(p[0] * .1, p[2] * .1 + p[1] * .03) for p in sp], st,
                  [{names[k]: v for k, v in neck_pull(p).items()} for p in sp], marks))
    bp, bu, bt = tm.vertebra()
    parts.append(('Bone', [f(p) for p in bp], bu, bt, [{names[k]: v for k, v in neck_pull(p).items()} for p in bp], None))
    rest = dict(wm.bones(wm.REST), chest=(ONE, (0., 0., 0.)))
    rest.update({names[k]: m for k, m in enumerate(chain('C'))})
    used = {j for p in parts for w in p[4] for j in w}
    return parts, {j: m for j, m in rest.items() if j in used}


def rest_now(rest, ride, t):
    """The same joints at a second of the film."""
    now = dict(wings_at(t, ride), **{'s%02d' % k: m for k, m in enumerate(chain('C', turns_at('C', t, ride)))})
    return {j: ride if j == 'chest' else then(ride, now[j]) for j in rest}


def make_wings():
    bones = idle()
    parts, rest = rest_parts()
    joints = sorted(rest.items())
    motion = {j: [] for j in rest}
    for f in range(FRAMES):
        t = f / cue.FPS
        for j, m in rest_now(rest, then(stand(t), chest(bones, f)), t).items():
            motion[j].append(m + (FULL,))
    return write('SK_TwinWings', parts, joints, motion)


# ---------------------------------------------------------------- where things are, for lenses, lamps and water
def carried(points, pulls, now, rest):
    """Points of the resting mesh, moved along with the joints."""
    delta = {k: then(now[k], undo(rest[k])) for k in rest}
    res = []
    for p, w in zip(points, pulls):
        q = [0., 0., 0.]
        for k, v in w.items():
            a = tm.app(delta[k][0], p)
            for i in range(3):
                q[i] += v * (a[i] + delta[k][1][i])
        res.append(tuple(q))
    return res


def lite_rest():
    """The coarse meshes at rest and what carries them. Kept in Saved until one of the scripts that make them changes."""
    import hashlib
    import pickle
    look_ = hashlib.md5()
    for name in ('twin_mesh', 'wing_mesh', 'jaw_mesh', 'twin_rig'):
        with open(os.path.join(HERE, name + '.py'), 'rb') as f:
            look_.update(f.read())
    path = os.path.join(HERE, '..', 'Saved', 'DragonCheck', 'lite_rest.pkl')  # written and read only here
    if os.path.exists(path):
        with open(path, 'rb') as f:
            kept = pickle.load(f)
        if kept[0] == look_.hexdigest():
            return kept[1]
    got = lite_made()
    with open(path + str(os.getpid()), 'wb') as f:
        pickle.dump((look_.hexdigest(), got), f, 4)
    os.replace(path + str(os.getpid()), path)
    return got


def lite_made():
    bones = idle()
    pull = []
    pts, tri, _, _ = tm.body(1, pull)
    used = {b for w in pull for b in w}
    rest = {b: (ONE, bones[b][0]) for b in used}
    src, tri2 = json.load(open(os.path.join(HERE, '..', 'Saved', 'DragonCheck', 'elder_lite.json')))
    heads = []
    for w in 'AB':
        f = tm.bender(w)
        share = [with_jaw(neck_pull(p), jm.hang(p[0], p[2], float(p[2] < jm.lip(p[0])))) for p in src]
        r = {k: m for k, m in enumerate(chain(w))}
        hinge, back = jaw_home(w, [r[LINKS]]), undo(r[LINKS])
        r['chest'], r['jaw'] = (ONE, (0., 0., 0.)), hinge
        heads.append((w, tm.settle([f(p) for p in src], src), share, r, back))
    return (bones, pts, tri, pull, rest, tri2, heads) + rest_parts(.4)


def lite_parts(times):
    """Coarse meshes in the pose of each moment: {second: [(pos, tri), ...]}, body, head A, head B, then those of rest_parts()."""
    bones, pts, tri, pull, rest, tri2, heads, others, still = lite_rest()
    used = rest
    res = {}
    for t in times:
        f = int(round(t * cue.FPS))
        g = stand(t)
        body = pose(bones, f)
        out = [(carried(pts, pull, {b: body[b] for b in used}, rest), tri)]
        ride = then(g, chest(bones, f))
        for w, hp, share, r, back in heads:
            now = {k: then(ride, m) for k, m in enumerate(chain(w, turns_at(w, t, ride)))}
            now['chest'], now['jaw'] = ride, dropped(now[LINKS], back, r['jaw'], cue.jaw(w, t))
            out.append((carried(hp, share, now, r), tri2))
        now = rest_now(still, ride, t)
        out += [(carried(pos, share, now, still), part) for _, pos, _, part, share, _ in others]
        res[t] = out
    return res


SKULL = (14.6, 1., 18.4)  # the middle of a head, elder space
FLANK, WITHERS = (.30, .60, 1.95), (.45, .0, 2.75)  # among the great claw marks on its left side; between the wings


@functools.lru_cache(None)
def in_skull(which):
    """The middle of a head and its two eyes, as the last link of its neck knows them."""
    back, f, (x, z) = undo(chain(which)[-1]), tm.bender(which), tm.EYE
    return [then(back, (ONE, f(p)))[1] for p in (SKULL, (x, 2.1, z), (x, -1.4, z))]


def spots(t, bones):
    """{name: place} at a second of the film: everything a lens or a lamp goes by."""
    f = int(round(t * cue.FPS))
    g = stand(t)
    ride = then(g, chest(bones, f))
    res = {'trunk': then(g, (ONE, (.1, 0., 1.9)))[1], 'flankL': then(ride, (ONE, FLANK))[1], 'withers': then(ride, (ONE, WITHERS))[1]}
    for w in 'AB':
        links = chain(w, turns_at(w, t, ride))
        skull = then(ride, links[-1])
        for name, p in zip(('skull', 'eyeL', 'eyeR'), in_skull(w)):
            res[name + w] = then(skull, (ONE, p))[1]
        res['neck' + w] = then(ride, links[LINKS // 2])[1]
    res['stump'] = then(ride, chain('C', turns_at('C', t, ride))[int(tm.CUT / tm.NECK * LINKS)])[1]
    for leg, tag in (('arm.L', 'handL'), ('arm.R', 'handR'), ('leg.L', 'footL'), ('leg.R', 'footR')):
        hold = {'arm': FRONT, 'leg': HIND}[leg[:3]][2] + leg[3:]
        res[tag] = then(footing(bones, leg, f), (ONE, breathing(bones[hold][1], t)[1]))[1]
    wings = wings_at(t, ride)
    for side in 'LR':
        for joint, tag in (('arm', 'elbow'), ('f1a', 'wrist'), ('f2b', 'finger')):
            res[tag + side] = then(ride, wings['%s.%s' % (joint, side)])[1]
        m = wings['f2b.' + side]
        res['tip' + side] = then(ride, (ONE, then(m, (ONE, (wm.FINGERS[1] / 2, 0., 0.)))[1]))[1]
    tail = whipped({b: breathing(bones[b][1], t) for b in TAIL + ('tailtip',) if b in bones}, g, t)
    for b in ('tail6', 'tail9', 'tail12', 'tail14', 'tailtip'):
        res[b] = tail[b][1]
    return res


def crash(bones):
    """[(second, ahead, left, strength)]: what of it strikes the water when it comes down, and when."""
    res = [(cue.HIT + .02 * k, .95 - .42 * k, side * (.42 + .10 * (k % 2)), 2.1 - .12 * k) for k in range(7) for side in (1, -1)]
    seen = {}
    for f in range(int((cue.HIT - .4) * cue.FPS), int((cue.HIT + 4.) * cue.FPS)):
        t = f / cue.FPS
        ride = then(stand(t), chest(bones, f))
        for w in 'AB':
            if w not in seen and lowest(w, turns_at(w, t, ride), ride, 21, LINKS) < .02:
                seen[w] = t
                links = chain(w, turns_at(w, t, ride))
                for k, hard in ((LINKS, 1.25), (34, .8), (27, .7), (20, .7)):
                    p = then(ride, links[k])[1]
                    res.append((t + .05 * (LINKS - k) / 6., p[0] + (.5 if k == LINKS else 0.), p[1], hard))
        now = spots(t, bones)
        for name, high, hard in (('elbowL', .42, .8), ('elbowR', .42, .8), ('wristL', .34, .9), ('wristR', .34, .9), ('fingerL', .34, .7), ('fingerR', .34, .7), ('tipL', .30, .6), ('tipR', .30, .6), ('tail9', .22, .7), ('tail12', .14, .55), ('tailtip', .08, .4)):
            if name not in seen and now[name][2] < high:
                seen[name] = t
                res.append((t, now[name][0], now[name][1], hard))
    return sorted(res)


def make_points():
    """SourceAssets/cine/points.json, in drake units: where water runs off the body, what strikes the water, and over time everything in spots()."""
    rnd = random.Random(77)
    res = {}
    up = cue.STOOD + 1.5
    pos, tri = lite_parts([up])[up][0]
    area, total, low = [], 0., []
    for a, b, c in tri:  # it drips from whatever hangs or stands steep
        u, v = [pos[b][i] - pos[a][i] for i in range(3)], [pos[c][i] - pos[a][i] for i in range(3)]
        n = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
        size = math.sqrt(sum(q * q for q in n))
        if size and n[2] / size < .25 and pos[a][2] > .25 and pos[a][0] > -2.6:
            total += size
            area.append(total)
            low.append((a, b, c))
    res['pour'] = []
    for a, b, c in rnd.choices(low, cum_weights=area, k=900):
        u, v = rnd.random(), rnd.random()
        if u + v > 1:
            u, v = 1 - u, 1 - v
        res['pour'].append([round(pos[a][i] * (1 - u - v) + pos[b][i] * u + pos[c][i] * v, 4) for i in range(3)])
    bones = idle()
    res['falls'] = []
    for leg, _, down, _ in cue.STRIDES:
        x, y, _ = spots(down, bones)[{'arm.L': 'handL', 'arm.R': 'handR', 'leg.L': 'footL', 'leg.R': 'footR'}[leg]]
        res['falls'].append([down, round(x + .10, 4), round(y, 4), .9 if down > cue.STOOD else .42])
    res['crash'] = [[round(v, 4) for v in row] for row in crash(bones)]
    res['spots'] = {}
    for frame in range(0, FRAMES, cue.FPS // 10):
        for name, p in spots(frame / cue.FPS, bones).items():
            res['spots'].setdefault(name, []).append([round(v, 4) for v in p])
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, 'points.json'), 'w'))
    return 'points: ' + ', '.join('%s %d' % (k, len(v)) for k, v in res.items())


def look(t):
    parts = lite_parts([t])[t]
    path = os.path.join(HERE, '..', 'Saved', 'DragonCheck', 'rig_%05.1f.png' % t)
    glb_read.draw(parts, path, ('low', 'quarter', 'left'), 520, [(190, 188, 182), (170, 195, 225), (175, 170, 210), (180, 180, 178), (150, 128, 128), (235, 228, 205), (200, 165, 160), (235, 228, 205)])
    return path


JOBS = dict(Body=make_body, Wings=make_wings, HeadA=lambda: make_head('A'), HeadB=lambda: make_head('B'), Points=make_points)


def run(name):
    import time
    began = time.time()
    line = JOBS[name]() if name in JOBS else look(float(name))
    return '%s  %.0f s' % (line, time.time() - began)


if __name__ == '__main__':
    names = sys.argv[2:] if sys.argv[1:2] == ['look'] else sys.argv[1:] or list(JOBS)
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(run, names):
            print(line, flush=True)
