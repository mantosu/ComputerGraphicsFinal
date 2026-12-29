"""Aldreth's body: Hell Drake (Byuuru) with its own head taken off, and the head and neck of elder dragon (eon) on it twice.

Both models are CC BY 4.0, see SourceAssets/CREDITS.md. Plain Python, no Unreal imports.
Everything is worked out in drake units (it stands about two units high), X ahead, Y left, Z up; make() writes cm at 100 per unit.
"""
import bisect
import math
import os

import glb_read
from cleft_mesh import facet
from slice_mesh import noise, smooth

HERE = os.path.dirname(os.path.abspath(__file__))
DRAKE = os.path.join(HERE, '..', 'SourceAssets', 'HellDrake', 'hell_drake.glb')
ELDER = os.path.join(HERE, '..', 'SourceAssets', 'ElderDragon', 'elder_dragon.glb')
sin, cos, sqrt = math.sin, math.cos, math.sqrt


def weld(pos, tri, places=5):
    at, ids = {}, []
    for p in pos:
        ids.append(at.setdefault((round(p[0], places), round(p[1], places), round(p[2], places)), len(at)))
    out = [None] * len(at)
    for p, i in zip(pos, ids):
        out[i] = p
    return out, [(ids[a], ids[b], ids[c]) for a, b, c in tri], ids


def normals(pos, tri):
    acc = [[0., 0., 0.] for _ in pos]
    for a, b, c in tri:
        A, B, C = pos[a], pos[b], pos[c]
        ux, uy, uz, vx, vy, vz = B[0] - A[0], B[1] - A[1], B[2] - A[2], C[0] - A[0], C[1] - A[1], C[2] - A[2]
        x, y, z = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        for i in (a, b, c):
            t = acc[i]
            t[0] += x
            t[1] += y
            t[2] += z
    for t in acc:
        n = sqrt(t[0] * t[0] + t[1] * t[1] + t[2] * t[2]) or 1.
        t[0] /= n
        t[1] /= n
        t[2] /= n
    return acc


def islands(count, tri):
    """Island number of every point."""
    up = list(range(count))

    def find(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for a, b, c in tri:
        a, b, c = find(a), find(b), find(c)
        up[b] = a
        up[c] = a
    return [find(i) for i in range(count)]


# ---------------------------------------------------------------- body
def drake(pull=None):
    """The drake standing in its idle clip: (points, uv per corner, triangles, corner uv ids, strongest bone).

    A list given as pull is filled with {bone: share} for every point.
    """
    p = glb_read.load(DRAKE, 0, 0.)[0]
    pos = [glb_read.to_stage(q) for q in p['pos']]
    pts, tri, ids = weld(pos, p['tri'])
    bone = [None] * len(pts)
    for i, b in zip(ids, p['bone']):
        bone[i] = b.rsplit('_', 1)[0]
    if pull is not None:
        pull += [None] * len(pts)
        for i, w in zip(ids, p['pull']):
            pull[i] = {b.rsplit('_', 1)[0]: v for b, v in w.items()}
    return pts, p['uv'], tri, p['tri'], bone


HEAD_BONES = ('neck3', 'neck4', 'topjaw', 'lowerjaw2', 'horn', 'eye', 'headIK')
# How much broader than the drake it is built, by bone: heavy in front and in the limbs, lean between the ribs and the hips
BULK = {'back': .19, 'spine1': .09, 'spine2': .13, 'hip': .12, 'hip.L': .14, 'hip.R': .14, 'shoulder.L': .17, 'shoulder.R': .17, 'arm.L': .07, 'arm.R': .07,
        'leg.L': .12, 'leg.R': .12, 'tail': .13, 'tail2': .13, 'tail3': .12, 'tail4': .11, 'tail5': .10, 'tail6': .09, 'tail7': .08, 'tail8': .07, 'tail9': .06,
        'tail10': .05, 'tail11': .04, 'tail12': .03, 'neck1': .12, 'neck2': .06, 'elbow.L': -.02, 'elbow.R': -.02, 'knee.L': .03, 'knee.R': .03}
TRUNK = ('back', 'spine1', 'spine2', 'hip', 'tail', 'tail2', 'tail3', 'neck1')
# Muscles as straight strands seen from one side: (from, to, half width, height). Where two of them meet, a furrow is left.
MUSCLES = {
    'side': (  # x, z on either flank
        ((.44, 1.64), (.48, 1.30), .22, .110), ((.26, 1.42), (.30, .84), .125, .090), ((.45, 1.16), (.43, .84), .10, .075), ((.66, 1.36), (.58, .86), .115, .085),  # shoulder, arm
        ((.34, .74), (.56, .30), .095, .065), ((.46, .80), (.66, .34), .085, .060), ((.60, .78), (.78, .40), .07, .050),  # forearm
        ((.10, 1.62), (-.22, 1.12), .20, .070),  # the broad one behind the shoulder
        ((-.38, 1.50), (-.32, .74), .13, .095), ((-.55, 1.52), (-.42, .72), .11, .085), ((-.72, 1.46), (-.55, .74), .11, .085), ((-.86, 1.36), (-.68, .92), .09, .060),  # thigh
        ((-.86, 1.66), (-.62, 1.52), .17, .060), ((-.42, .62), (-.68, .40), .10, .060), ((-.95, 1.46), (-1.60, 1.10), .15, .050)),  # rump, calf, root of the tail
    'front': (  # y, z
        ((.10, 1.20), (.60, 1.34), .22, .060), ((.08, .92), (.50, 1.06), .17, .050),  # breast
        ((.86, 1.44), (.92, .98), .15, .070), ((.92, .74), (.96, .30), .10, .045)),
    'top': (((.40, .20), (-1.10, .17), .15, .060), ((.36, .56), (-.30, .46), .18, .055), ((-.35, .44), (-.95, .34), .15, .045))}  # x, y beside the backbone
# The ribs show on the drawn-out flank; these are x, z of the finished animal, as heights are before tall()
RIBS = tuple(((.72 - .168 * _k, 1.52 - .012 * _k), (.48 - .168 * _k, .84 + .046 * _k), .080, .046 - .003 * _k) for _k in range(9))


def ribs(p, n):
    side = 1 if p[1] > 0 else -1
    k = smooth(.25, .7, n[1] * side)
    return k * strand(p[0], short(p[2]), RIBS) if k and -1. < p[0] < .9 else 0.


def build(p):
    """The same broadening for skin and joints: wide shoulders, narrow waist."""
    x = p[0] * .86
    return x, p[1] * (.90 + .13 * smooth(-.05, .5, x)), p[2]


LEGS = .50
SWELL = .02  # the breast over the closed neck
REACH = 1.55  # how much longer the trunk is between the shoulders and the hips
TRAIL = .85  # and the tail, by this share
RUMP = -.80  # where the tail begins, before any of that


def long(p):
    """Draws the animal out lengthwise: the drake's own trunk is hardly longer than it is high. The legs keep their shape and are only moved apart."""
    x = p[0]
    s = max(0., RUMP - x)
    return x + REACH * (smooth(-.40, .32, x) - .5) - TRAIL * s * smooth(0., .7, s), p[1], p[2]


_LONG = [(long((-4. + k / 200., 0., 0.))[0], -4. + k / 200.) for k in range(1201)]


def unlong(x):
    """Place along the animal before long(): the wounds are drawn on that."""
    return _LONG[min(len(_LONG) - 1, bisect.bisect(_LONG, (x, 0.)))][1]


def plates(p, n):
    """Broad scutes that overlap downwards, from the breast along the belly and under the tail."""
    x, y, z = p
    if z < .7 or x < -4.6:
        return 0.
    wide = .38 - .20 * smooth(.6, -2., x) - .10 * smooth(1.35, 1.75, z)
    k = smooth(.30, .75, max(n[0] * smooth(.6, .9, x), -n[2])) * smooth(wide, wide * .72, abs(y if x > TAIL else 0.))
    if not k:
        return 0.
    f = (x + z + .10 * (y / wide) ** 2 + .012 * noise(x * 3., y * 5., z * 3.)) / .155
    f -= math.floor(f)
    return k * (.036 * (1 - f) ** 1.4 * smooth(0., .10, f) - .010)


def tall(p):
    """Last step of the build: longer legs, feet and trunk as they are."""
    return p[0], p[1], p[2] + LEGS * smooth(.12, 1.0, p[2])


_LOW = [(k / 400. + LEGS * smooth(.12, 1.0, k / 400.), k / 400.) for k in range(441)]


def short(z):
    """Height before tall(): the muscles and wounds are drawn on that."""
    if z >= _LOW[-1][0]:
        return z - LEGS
    if z <= 0:
        return z
    return _LOW[bisect.bisect(_LOW, (z, 0.)) - 1][1]


def strand(u, v, row):
    """Highest muscle over a point of one view, with a cut where two are equally high."""
    best = second = 0.
    for (a, b), (c, d), wide, high in row:
        dx, dy = c - a, d - b
        t = min(1., max(0., ((u - a) * dx + (v - b) * dy) / (dx * dx + dy * dy)))
        q = ((u - a - dx * t) ** 2 + (v - b - dy * t) ** 2) / (wide * wide)
        if q < 1:
            h = high * (1 - q)
            best, second = (h, best) if h > best else (best, max(second, h))
    return best - .034 * min(1., second / .025) * math.exp(-((best - second) / .014) ** 2)


def muscle(p, n):
    """How far the skin stands out over the muscles below it."""
    x, y, z = p
    side = 1 if y > 0 else -1
    got = 0.
    k = smooth(.15, .6, n[1] * side)
    if k:
        got = k * strand(x, z, MUSCLES['side'])
    k = smooth(.2, .65, n[0])
    if k and x > .2:
        got = max(got, k * strand(y * side, z, MUSCLES['front']))
    k = smooth(.25, .7, n[2])
    if k and z > 1.:
        got = max(got, k * strand(x, y * side, MUSCLES['top']))
    return got


def carve(p, n, scars):
    """(depth, how much of a scar) at a point. scars: (view, side, line, half width, depth); a wound is a furrow between two healed lips."""
    deep, mark = 0., 0.
    for view, side, line, wide, down in scars:
        if view == 'side':
            u, v, k = p[0], p[2], smooth(.05, .3, n[1] * side)
        else:
            u, v, k = p[1], p[2], smooth(.05, .3, n[0])
        if not k:
            continue
        whole = float(len(line) - 1)
        for i in range(len(line) - 1):
            (a, b), (c, d) = line[i], line[i + 1]
            dx, dy = c - a, d - b
            t = ((u - a) * dx + (v - b) * dy) / (dx * dx + dy * dy)
            if (i and t < 0) or (i < whole - 1 and t > 1) or not -.05 < t < 1.05:
                t = min(1., max(0., t))
            t = min(1., max(0., t))
            r = sqrt((u - a - dx * t) ** 2 + (v - b - dy * t) ** 2)
            if r > wide * 4:
                continue
            along = (i + t) / whole
            w = wide * 1.3 * (.25 + .75 * (4 * along * (1 - along)) ** .45) * (1 + .30 * noise(u / wide * .35, v / wide * .35, wide * 90))
            q = r / w
            if q < 2.2:
                cut = -(1 - (q / 1.05) ** 2) if q < 1.05 else .34 * sin(math.pi * (q - 1.05) / 1.15)
                if abs(cut) * down * k > abs(deep):
                    deep = cut * down * k
                mark = max(mark, k * (1 - smooth(.9, 2.2, q)))
    return deep, mark


def claws(view, side, a, b, count, gap, bend, wide, down):
    """Parallel rakes from a to b, the outer ones shorter."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    q = sqrt(dx * dx + dy * dy)
    nx, ny = -dy / q, dx / q
    res = []
    for i in range(count):
        o = i - (count - 1) / 2.
        cut = .10 * abs(o)
        line = [(a[0] + dx * t + nx * (o * gap + bend * 4 * t * (1 - t)), a[1] + dy * t + ny * (o * gap + bend * 4 * t * (1 - t))) for t in (cut, .5, 1 - cut * .6)]
        res.append((view, side, line, wide * 1.6 * (1 - .15 * abs(o)), down * 1.2))
    return res


# Old wounds. On the body x, y, z are those of the resting animal; on the heads those of the elder dragon's own file
BODY_SCARS = (claws('side', 1, (.62, 1.56), (.06, .92), 4, .115, .05, .021, .034) + claws('side', 1, (-.24, 1.60), (-.74, .98), 1, 0, -.06, .026, .042) +
              claws('side', 1, (-1.02, 1.52), (-1.42, 1.06), 3, .10, .03, .016, .024) + claws('side', 1, (.38, .62), (.66, .40), 2, .08, .01, .013, .018) +
              claws('side', -1, (.20, 1.60), (.62, .98), 1, 0, .06, .026, .042) + claws('side', -1, (-.34, 1.44), (-.72, .92), 3, .105, .04, .019, .030) +
              claws('front', 0, (-.52, 1.30), (.34, .66), 1, 0, .06, .028, .044) + claws('front', 0, (.18, 1.18), (.62, .78), 3, .10, .03, .018, .028))
HEAD_SCARS = {
    'A': claws('side', 1, (16.9, 20.4), (13.5, 16.4), 1, 0, .25, .15, .22) + claws('side', 1, (11.6, 17.7), (7.9, 14.2), 3, .85, .3, .15, .22) +
         claws('side', 1, (8.2, 13.2), (4.6, 9.4), 1, 0, -.4, .19, .28) + claws('side', -1, (10.8, 17.2), (6.4, 11.4), 2, .9, .3, .16, .24),
    'B': claws('side', -1, (16.7, 20.2), (13.4, 17.2), 1, 0, .2, .14, .20) + claws('side', -1, (11.2, 17.3), (7.2, 12.8), 3, .85, .3, .16, .24) +
         claws('side', 1, (11.8, 17.4), (6.6, 12.0), 1, 0, .5, .20, .30) + claws('side', 1, (7.6, 12.6), (4.8, 9.0), 3, .9, .2, .15, .22)}


def swing_tail(p):
    """The tail is modelled dead straight; lay it round to one side."""
    x, y, z = p
    s = max(0., TAIL - x)
    if not s:
        return p
    a = heading(x)
    n, dx, dy = 16, 0., 0.
    for i in range(n):
        b = heading(TAIL - s * (i + .5) / n)
        dx += cos(b) * s / n
        dy += sin(b) * s / n
    return TAIL - dx + y * sin(a), dy + y * cos(a), z


TAIL = -1.75  # from here on it leaves the straight line


def heading(x):
    """Which way the tail points at a distance along it: round to one side, and the tip a little back again."""
    s = max(0., TAIL - x)
    return .36 * s * smooth(0, .8, s) - .16 * max(0., s - 2.2) ** 2


def necks_begin(p):
    """The breast runs out into the two necks instead of ending where they are set on."""
    k = smooth(.80, 1.25, p[0]) * smooth(1.15, 1.6, p[2])
    if not k:
        return p
    q = p
    for pose in POSE.values():
        go = app(turn(pose['yaw'], pose['pitch'], 0.), UP)
        d = [p[i] - pose['at'][i] for i in range(3)]
        t = sum(a * b for a, b in zip(d, go))
        r = sum((a - t * b) ** 2 for a, b in zip(d, go))
        push = .46 * k * math.exp(-r / .30 ** 2)
        q = tuple(a + b * push for a, b in zip(q, go))
    return q


WING = (.62, .34, 1.72 + LEGS)  # the shoulder joint of the left wing


def wings_begin(p):
    """A mound of muscle where the arm of each wing leaves the back."""
    x, y, z = p
    r = ((x - WING[0]) / .42) ** 2 + ((abs(y) - WING[1]) / .20) ** 2 + ((z - WING[2]) / .36) ** 2
    k = .17 * math.exp(-r) * smooth(1.35, 1.7, z)
    return (x - .35 * k, y + .55 * k * (1 if y > 0 else -1), z + .75 * k) if k > 1e-4 else p


def body(levels, pull=None):
    """Headless, broad and muscled, rounded off: (pos, uv, tri) with one point per corner uv. pull: as for drake()."""
    pts, uv, tri, corner, bone = drake(pull)
    isle = islands(len(pts), tri)
    count = {}
    for i in isle:
        count[i] = count.get(i, 0) + 1
    skin_ = max(count, key=count.get)
    head = [b.startswith(HEAD_BONES) for b in bone]
    drop = {isle[i] for i in range(len(pts)) if isle[i] != skin_ and (head[i] or bone[i].startswith('back_spike'))}
    knobs = {}  # its own low knobs along the back, which horns() replaces
    for p, k in zip(pts, isle):
        if k != skin_:
            knobs.setdefault(k, []).append(p)
    drop |= {k for k, q in knobs.items() if abs(sum(p[1] for p in q)) < .12 * len(q) and sum(p[2] for p in q) > 1.2 * len(q)}
    keep = [k for k, t in enumerate(tri) if isle[t[0]] not in drop and not any(head[i] and isle[i] == skin_ for i in t)]
    tri, corner = [tri[k] for k in keep], [corner[k] for k in keep]

    # Close the neck: rings that swell into a breast, and a fan in the middle
    edges = {}
    for t, c in zip(tri, corner):
        for k in range(3):
            edges[(t[k], t[(k + 1) % 3])] = (c[k], c[(k + 1) % 3])
    rim = [(e, c) for e, c in edges.items() if (e[1], e[0]) not in edges and pts[e[0]][0] > 1. and pts[e[0]][2] > .5]
    ring = [pts[e[0]] for e, _ in rim]
    hub = tuple(sum(p[k] for p in ring) / len(ring) for k in range(3))
    uv = list(uv)
    rings, here = 5, {e[0]: (e[0], c[0]) for e, c in rim}
    here.update({e[1]: (e[1], c[1]) for e, c in rim if e[1] not in here})
    for r in range(1, rings + 1):
        t = r / (rings + 1.)
        inner = {}
        for i in here:
            p = pts[i]
            pts.append(tuple(p[k] + (hub[k] - p[k]) * t for k in range(3)))
            pts[-1] = (pts[-1][0] + SWELL * (1 - (1 - t) ** 2),) + pts[-1][1:]
            bone.append('neck1')
            if pull is not None:
                pull.append({'back': 1.})
            u = uv[here[i][1] if r == 1 else first[i]]
            uv.append((u[0] + .012 * t, u[1] + .012 * t))
            inner[i] = len(pts) - 1, len(uv) - 1
        if r == 1:
            first = {i: c for i, (_, c) in here.items()}
        for (a, b), _ in rim:
            (oa, ca), (ob, cb), (ia, da), (ib, db) = here[a], here[b], inner[a], inner[b]
            tri += [(ob, oa, ia), (ob, ia, ib)]
            corner += [(cb, ca, da), (cb, da, db)]
        here = inner
    pts.append((hub[0] + SWELL, hub[1], hub[2]))
    bone.append('neck1')
    if pull is not None:
        pull.append({'back': 1.})
    uv.append(uv[rim[0][1][0]])
    for (a, b), _ in rim:
        tri.append((here[b][0], here[a][0], len(pts) - 1))
        corner.append((here[b][1], here[a][1], len(uv) - 1))

    # Build: push outwards by region, spread softly over the skin
    near = [set() for _ in pts]
    for a, b, c in tri:
        near[a].update((b, c))
        near[b].update((a, c))
        near[c].update((a, b))
    bulk, trunk = [BULK.get(b, 0.) for b in bone], [float(b in TRUNK) for b in bone]
    for _ in range(10):
        bulk = [(f + sum(bulk[j] for j in n)) / (1 + len(n)) for f, n in zip(bulk, near)]
        trunk = [(f + sum(trunk[j] for j in n)) / (1 + len(n)) for f, n in zip(trunk, near)]
    nrm = normals(pts, tri)
    for _ in range(3):
        soft = []
        for v, n in zip(nrm, near):
            t = [v[k] + sum(nrm[j][k] for j in n) for k in range(3)]
            q = sqrt(sum(a * a for a in t)) or 1.
            soft.append([a / q for a in t])
        nrm = soft
    res = []
    for p, n, f, k in zip(pts, nrm, bulk, trunk):
        x, y, z = build((p[0] + n[0] * f * .5, p[1] + n[1] * f, p[2] + n[2] * f))
        k = max(k, smooth(.40, .16, abs(y)) * smooth(.45, .62, z) * smooth(1., .6, x))  # the skin of the belly hangs on the bones of the legs
        waist = k * smooth(.26, -.16, x) * smooth(-1.25, -.50, x)
        z += waist * .42 * smooth(1.66, .70, z)  # the belly is drawn up behind the ribs
        y *= 1 - .24 * waist
        front = k * smooth(.05, .5, x)
        z -= front * .27 * smooth(1.30, .7, z)  # the breast is deep
        y *= 1 - .26 * front * smooth(1.15, .60, z)  # and runs down to a keel
        far = long((x, y, z))[0]
        z -= k * .15 * (z - 1.45)  # nowhere is it as thick as the drake
        flank = k * smooth(1.0, -.9, far) * smooth(-2.1, -1.3, far)
        z += flank * .22 * smooth(1.65, .80, z)  # a hound's belly line, highest in front of the thighs
        y *= 1 - .18 * flank
        # The back rises over the shoulders, sinks behind them and rises again over the hips
        z += k * smooth(1.40, 1.75, z) * (.15 * math.exp(-((far - 1.) / .42) ** 2) - .10 * math.exp(-((far + .1) / .62) ** 2) + .07 * math.exp(-((far + 1.3) / .42) ** 2))
        h = 1.25 * muscle((x, y, z), n)
        res.append(wings_begin(necks_begin(long(tall((x + n[0] * h, y + n[1] * h, z + n[2] * h))))))
    pts = [swing_tail(p) for p in res]
    for _ in range(levels):
        pts, tri, uv, corner = loop(pts, tri, uv, corner, pull)
    return pts, tri, uv, corner


def loop(pts, tri, uv, corner, pull=None):
    """One round of Loop subdivision; uv and pulls are only halved."""
    mid, across, uvmid = {}, {}, {}
    pts = list(pts)
    n = len(pts)
    uv = list(uv)
    for a, b, c in tri:
        for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
            across.setdefault((i, j) if i < j else (j, i), []).append(k)
    near, rim = [[0., 0., 0., 0] for _ in range(n)], {}
    for (i, j), far in across.items():
        A, B = pts[i], pts[j]
        if len(far) == 2:
            C, D = pts[far[0]], pts[far[1]]
            q = tuple(.375 * (A[k] + B[k]) + .125 * (C[k] + D[k]) for k in range(3))
        else:
            q = tuple(.5 * (A[k] + B[k]) for k in range(3))
            rim.setdefault(i, []).append(j)
            rim.setdefault(j, []).append(i)
        mid[(i, j)] = len(pts)
        pts.append(q)
        if pull is not None:
            one, two = pull[i], pull[j]
            pull.append(one if one == two else {b: (one.get(b, 0.) + two.get(b, 0.)) / 2 for b in {**one, **two}})
        for s, t in ((i, B), (j, A)):
            v = near[s]
            v[0] += t[0]
            v[1] += t[1]
            v[2] += t[2]
            v[3] += 1
    old = pts[:n]
    for i, (x, y, z, m) in enumerate(near):
        p = old[i]
        if i in rim:
            if len(rim[i]) == 2:
                a, b = old[rim[i][0]], old[rim[i][1]]
                pts[i] = tuple(.75 * p[k] + .125 * (a[k] + b[k]) for k in range(3))
        elif m > 2:
            b = 3. / 16 if m == 3 else 3. / (8 * m)
            pts[i] = (p[0] * (1 - m * b) + b * x, p[1] * (1 - m * b) + b * y, p[2] * (1 - m * b) + b * z)

    def half(i, j):
        k = (i, j) if i < j else (j, i)
        if k not in uvmid:
            uvmid[k] = len(uv)
            uv.append(((uv[i][0] + uv[j][0]) / 2, (uv[i][1] + uv[j][1]) / 2))
        return uvmid[k]

    tri2, corner2 = [], []
    for (a, b, c), (d, e, f) in zip(tri, corner):
        ab, bc, ca = mid[(a, b) if a < b else (b, a)], mid[(b, c) if b < c else (c, b)], mid[(c, a) if c < a else (a, c)]
        de, ef, fd = half(d, e), half(e, f), half(f, d)
        tri2 += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        corner2 += [(d, de, fd), (de, e, ef), (fd, ef, f), (de, ef, fd)]
    return pts, tri2, uv, corner2


def unweld(pts, tri, uv, corner, source=None):
    """One point per (point, uv) pair; source is filled with the number each came from."""
    at, pos, tex, out = {}, [], [], []
    for t, c in zip(tri, corner):
        row = []
        for i, j in zip(t, c):
            k = at.setdefault((i, j), len(at))
            if k == len(pos):
                pos.append(pts[i])
                tex.append(uv[j])
                if source is not None:
                    source.append(i)
            row.append(k)
        out.append(tuple(row))
    return pos, tex, out


def twin_body(levels=3, pull=None, source=None, marks=None):
    """marks is filled with how much of a scar each point of the plain mesh is."""
    pts, tri, uv, corner = body(levels, pull)
    nrm = normals(pts, tri)
    res = []
    for p, n in zip(pts, nrm):  # weathered like the stones of the ring, only shallow: the drake's own scales come from its normal map
        x, y, z = p
        k = smooth(.05, .5, z)
        d = k * (.010 * facet(x * 4.2, y * 4.2, z * 4.2) + .007 * noise(x * 5., y * 5., z * 5.)) + .0028 * noise(x * 21., y * 21., z * 21.)
        deep, mark = carve((unlong(x), y, short(z)), n, BODY_SCARS)
        d += deep + ribs(p, n) + plates(p, n) * (1 - mark)
        if marks is not None:
            marks.append(mark)
        res.append((x + n[0] * d, y + n[1] * d, z + n[2] * d))
    return unweld(res, tri, uv, corner, source)


# ---------------------------------------------------------------- horns
def horns():
    """Swept-back horns down the back, matching the ones the elder dragon carries on its neck."""
    from boss_mesh import curve, join, tube
    pts, tri, _, _ = body(1)
    nrm = normals(pts, tri)
    parts = []

    def put(where, size, lean, seed):
        """where(p, n) scores points; the best one grows a horn."""
        i = max(range(len(pts)), key=lambda k: where(pts[k], nrm[k]))
        p, n = pts[i], nrm[i]
        back = (-1., 0., 0.)
        d = [n[k] + back[k] * lean for k in range(3)]
        q = sqrt(sum(a * a for a in d))
        d = [a / q for a in d]
        w = size * .24
        path = [tuple(p[k] - n[k] * w * .8 for k in range(3)), tuple(p[k] + n[k] * size * .28 + d[k] * size * .06 for k in range(3)),
                tuple(p[k] + n[k] * size * .42 + d[k] * size * .42 for k in range(3)), tuple(p[k] + n[k] * size * .40 + d[k] * size * .95 for k in range(3))]
        parts.append(tube(curve(path, 40), lambda t: w * (.6 * math.exp(-t * 9.) + (1 - t) ** .8) + .0008, 22, .10, seed))

    row = 0
    x = .95  # further ahead the necks are in the way
    while x > -5.3:
        size = .32 * (1 - .70 * smooth(-1.6, -5.3, x)) * (1. + .16 * (row % 2))
        put(lambda p, n: -40 * abs(p[0] - x) - 9 * abs(n[1]) + 4 * n[2] + 6 * p[2] if p[0] > -1.8 else -40 * abs(p[0] - x) + 4 * n[2], size, 1.3, row * 3.)
        if x > -2.3:
            for side in (-1, 1):
                for out_, k in ((.55, .72), (.90, .52)):
                    a = (sin(out_) * side, cos(out_))
                    put(lambda p, n: -40 * abs(p[0] - x + .07) - 14 * ((n[1] - a[0]) ** 2 + (n[2] - a[1]) ** 2) + 9 * p[2], size * k, 1.5, row * 7. + side + k)
        x -= .23 if x > -1. else .20
        row += 1
    return join(*parts)


# ---------------------------------------------------------------- necks and heads
SCALE = .120  # elder units to drake units
STRETCH = 2.75  # the elder dragon's own neck is too short to carry a pair, and too thick for its length
COLLAR, SLIM = .92, .74  # width of the neck where it leaves the breast and at its thinnest, against the sculpt
ROOT = (3.2, .37, 4.9)  # middle of the flat cut under the neck
UP = (.5145, 0., .8575)  # the neck runs this way, up to the skull at NECK
NECK = 12.8
# Turns in degrees spread over a stretch of the neck: (from, to, yaw, pitch down, roll); then where the root sits on the shoulders
POSE = {
    'A': dict(bends=((.5, 7., 4., -48., 0.), (6., 12.6, -17., 62., 0.)), at=(1.04, .27, 1.44 + LEGS), yaw=15., pitch=22., roll=-4.),
    'B': dict(bends=((.5, 6., -7., -54., 0.), (5., 12.6, 10., 92., -4.)), at=(1.04, -.27, 1.42 + LEGS), yaw=-17., pitch=22., roll=4.),
    'C': dict(bends=((.4, 4.6, -2., -44., 0.), (4.2, 9.6, 10., 66., 8.)), at=(1.10, 0., 1.38 + LEGS), yaw=-2., pitch=28., roll=0.)}  # the third one, torn off


def turn(yaw, pitch, roll):
    a, b, c = (math.radians(v) for v in (yaw, pitch, roll))
    Z = ((cos(a), -sin(a), 0), (sin(a), cos(a), 0), (0, 0, 1))
    Y = ((cos(b), 0, sin(b)), (0, 1, 0), (-sin(b), 0, cos(b)))
    X = ((1, 0, 0), (0, cos(c), -sin(c)), (0, sin(c), cos(c)))
    return mat(mat(Z, Y), X)


def mat(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def app(m, v):
    return tuple(m[i][0] * v[0] + m[i][1] * v[1] + m[i][2] * v[2] for i in range(3))


STEPS = 160


def spine(pose):
    """The neck as a chain: (turn, centre) at each of STEPS + 1 stations, before it is set on the shoulders."""
    steps, ds = STEPS, NECK / STEPS
    m, c = turn(0, 0, 0), (0., 0., 0.)
    table = []
    for k in range(steps + 1):
        table.append((m, c))
        s = (k + .5) * ds
        y = p = r = 0.
        for a, b, by, bp, br in pose['bends']:
            t = (s - a) / (b - a)
            if 0 < t < 1:
                w = 1.5 * (1 - (2 * t - 1) ** 2) / (b - a) * ds  # share of the turn in this step
                y, p, r = y + by * w, p + bp * w, r + br * w
        m = mat(m, turn(y, p, r))
        d = app(m, UP)
        c = tuple(c[i] + d[i] * ds * STRETCH for i in range(3))
    return table


def bender(which):
    """Function that carries a point of the elder dragon into drake space, in the pose of head A or B."""
    pose, steps, ds = POSE[which], STEPS, NECK / STEPS
    table = spine(pose)
    base, at = turn(pose['yaw'], pose['pitch'], pose['roll']), pose['at']

    def f(p):
        q = (p[0] - ROOT[0], p[1] - ROOT[1], p[2] - ROOT[2])
        s = min(NECK, max(0., q[0] * UP[0] + q[2] * UP[2]))
        k = min(steps - 1, int(s / ds))
        g = s / ds - k
        w = COLLAR + (SLIM - COLLAR) * smooth(0., 6., s) + (1 - SLIM) * smooth(6.5, 12., s)
        e = (q[0] - UP[0] * s) * UP[2] - (q[2] - UP[2] * s) * UP[0]
        thin = w * (.56 + .44 * smooth(2.5, 8.5, s)) if e > 0 else w  # the sculpt's throat hangs far ahead of its cut; here the breast takes its place
        v = ((q[0] - UP[0] * s) * thin, q[1] * w, (q[2] - UP[2] * s) * thin)
        (m0, c0), (m1, c1) = table[k], table[k + 1]
        a, b = app(m0, v), app(m1, v)
        w = tuple((a[i] + c0[i]) * (1 - g) + (b[i] + c1[i]) * g for i in range(3))
        w = app(base, w)
        return tuple(at[i] + w[i] * SCALE for i in range(3))
    return f


def above_cut(q):
    """How far up the neck a point of the elder dragon is from the cut. The cut is level while the neck leans, so in front that is less than along the axis."""
    return min((q[0] - ROOT[0]) * UP[0] + (q[2] - ROOT[2]) * UP[2], (q[2] - ROOT[2]) / UP[2])


def settle(points, source):
    """Draw the root of a neck onto the shoulders, its cut edge just under the skin. source: the same points on the elder dragon."""
    skin_, tri, _, _ = body(2)
    nrm = normals(skin_, tri)
    cell, grid = .12, {}
    for i, p in enumerate(skin_):
        if p[0] > -.6 and p[2] > .5:
            grid.setdefault((int(p[0] // cell), int(p[1] // cell), int(p[2] // cell)), []).append(i)
    res = []
    for p, q in zip(points, source):
        w = 1 - smooth(.1, 3.4, above_cut(q))
        if w > 0:
            key = [int(v // cell) for v in p]
            best = 1e9
            for ring in range(1, 7):
                for i in range(-ring, ring + 1):
                    for j in range(-ring, ring + 1):
                        for k in range(-ring, ring + 1):
                            if max(abs(i), abs(j), abs(k)) < ring and ring > 1:
                                continue
                            for n in grid.get((key[0] + i, key[1] + j, key[2] + k), ()):
                                v = skin_[n]
                                d = (v[0] - p[0]) ** 2 + (v[1] - p[1]) ** 2 + (v[2] - p[2]) ** 2
                                if d < best:
                                    best, hit = d, n
                if best < (ring * cell) ** 2:
                    break
            if best < 1e8:
                v, n = skin_[hit], nrm[hit]
                p = tuple(p[k] + (v[k] - n[k] * .05 - p[k]) * w for k in range(3))
        res.append(p)
    return res


def elder():
    pos, tri = [], []
    for p in glb_read.load(ELDER):
        n = len(pos)
        pos += [glb_read.to_stage(q) for q in p['pos']]
        tri += [(a + n, b + n, c + n) for a, b, c in p['tri']]
    pts, tri, _ = weld(pos, tri, 4)
    return pts, [t for t in tri if max(above_cut(pts[i]) for i in t) > .12]  # without the lid over the cut


def lighter(pts, tri, cell):
    """Coarse copy for previews: one point per little cube."""
    at, ids, out = {}, [], []
    for p in pts:
        k = at.setdefault((int(p[0] // cell), int(p[1] // cell), int(p[2] // cell)), len(at))
        if k == len(out):
            out.append(p)
        ids.append(k)
    return out, list({(ids[a], ids[b], ids[c]) for a, b, c in tri if ids[a] != ids[b] != ids[c] != ids[a]})


def scarred(which, pts, tri):
    """The elder dragon's points with one head's wounds cut into them, and how much of a scar each is."""
    # A scar has no scales: the skin around a wound is ironed flat first, then the furrow is pressed along the flat skin's normal
    cuts = HEAD_SCARS[which]
    zone = {i for i, p in enumerate(pts) if carve(p, (1., 1., 0.), cuts)[1] or carve(p, (1., -1., 0.), cuts)[1]}
    near = {i: set() for i in zone}
    part = [t for t in tri if t[0] in zone or t[1] in zone or t[2] in zone]
    for a, b, c in part:
        for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
            if i in zone:
                near[i].update((j, k))
    flat = {i: pts[i] for t in part for i in t}
    for _ in range(26):
        new = {}
        for i in zone:
            around = [flat[j] for j in near[i]]
            m = .6 / len(around)
            p = flat[i]
            new[i] = tuple(.4 * p[k] + m * sum(q[k] for q in around) for k in range(3))
        flat.update(new)
    number = {i: k for k, i in enumerate(flat)}
    nrm = normals(list(flat.values()), [tuple(number[i] for i in t) for t in part])
    res, marks = list(pts), [0.] * len(pts)
    for i in zone:
        p, q, n = pts[i], flat[i], nrm[number[i]]
        deep, mark = carve(p, n, cuts)
        w = min(1., mark * 1.4)
        res[i], marks[i] = tuple(p[k] + (q[k] - p[k]) * w + n[k] * deep for k in range(3)), mark
    return res, marks


def twin_head(which):
    pts, tri = elder()
    f = bender(which)
    return settle([f(p) for p in scarred(which, pts, tri)[0]], pts), [(p[0] * .1, p[2] * .1 + p[1] * .03) for p in pts], tri  # uv only so that tangents exist


# ---------------------------------------------------------------- the third neck, torn off long ago
CUT, INTO = 8.4, 2.4  # where it ends, in elder units along the neck, and how much of the sculpt is folded into the wound


def torn(p):
    """(place of a point of the elder dragon once the neck is torn off, how deep in the wound: above 1 it is gone, how much of a scar it is)."""
    q = [p[i] - ROOT[i] for i in range(3)]
    s = q[0] * UP[0] + q[2] * UP[2]
    r = [q[i] - UP[i] * s for i in range(3)]
    a = math.atan2(r[1], r[0] * UP[2] - r[2] * UP[0])
    cut = CUT + 1.0 * noise(cos(a) * 1.3 + 5, sin(a) * 1.3, 2.) + .55 * noise(cos(a) * 3.6, sin(a) * 3.6, 7.)  # rags of hide
    t = (s - cut) / INTO
    if t <= 0:
        f = 1 + .07 * smooth(-.4, 0., t)
        return tuple(ROOT[i] + UP[i] * s + r[i] * f for i in range(3)), t, .55 * smooth(-.6, 0., t)
    if t > 1:
        return p, t, 1.
    flesh = .10 * noise(p[0] * 2.1, p[1] * 2.1, p[2] * 2.1) + .05 * noise(p[0] * 5., p[1] * 5., p[2] * 5.)
    s = cut + .20 * sin(math.pi * min(1., t / .25)) - 1.5 * smooth(.10, 1., t) + flesh * 2.
    f = 1.07 * (1 - smooth(.02, 1.02, t)) + flesh * (1 - t)
    return tuple(ROOT[i] + UP[i] * s + r[i] * f for i in range(3)), t, 1.


def stump(pts, tri):
    """Skin of the third neck in elder space: (points, triangles, scar share, number of the point each came from)."""
    got = {}
    for t in tri:
        for i in t:
            if i not in got:
                got[i] = torn(pts[i])
    tri = [t for t in tri if max(got[i][1] for i in t) <= 1]
    used = sorted({i for t in tri for i in t})
    at = {i: k for k, i in enumerate(used)}
    return [got[i][0] for i in used], [tuple(at[i] for i in t) for t in tri], [got[i][2] for i in used], used


def vertebra():
    """What is left of the bone in it: (pos, uv, tri) in elder space."""
    from boss_mesh import join, tube
    side = (UP[2], 0., -UP[0])

    def spot(s, out_, y):
        return tuple(ROOT[i] + UP[i] * s + side[i] * (out_ + .3) + (0., y, 0.)[i] for i in range(3))
    seg = 44
    rows = ((-2., .7, 0.), (-1.3, 1.10, 0.), (-.8, .78, 0.), (-.2, .74, 0.), (.25, 1.14, .1), (.62, 1.18, .9), (.70, .92, 1.), (.40, .55, .6), (-.1, .30, .2), (-.5, 0., 0.))
    pos, uv, tri = [], [], []
    for i, (s, r, rag) in enumerate(rows):
        for j in range(seg):
            a = 2 * math.pi * j / seg
            w = r * (1 + .10 * noise(cos(a) * 2, sin(a) * 2, i * .7))
            pos.append(spot(CUT + s + rag * (.45 * noise(cos(a) * 2.2, sin(a) * 2.2, 4.) + .22 * noise(cos(a) * 6., sin(a) * 6., 9.)), w * cos(a), w * sin(a)))
            uv.append((j / seg, i / 9.))
    for i in range(len(rows) - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            tri += [(a, a + seg, b), (b, a + seg, b + seg)]
    parts = [(pos, uv, tri)]
    for a, size in ((math.pi, 1.9), (1.9, 1.5), (-1.9, 1.6), (.5, 1.)):  # its processes, snapped
        parts.append(tube([spot(CUT + .1 + .12 * k, (.5 + size * k / 5.) * cos(a), (.5 + size * k / 5.) * sin(a)) for k in range(6)], lambda t: .34 * (1 - .55 * t) if t < .99 else 0., 14, .25, a))
    return join(*parts)


EYE = (14.87, 19.16)  # x and z of the eye on the elder dragon


def eye_points(pts):
    """Outermost skin at the eye, left and right: the lid sits right behind it."""
    near = [p for p in pts if abs(p[0] - EYE[0]) < .16 and abs(p[2] - EYE[1]) < .12]
    mid = ROOT[1]
    return max(near, key=lambda p: p[1] - mid), min(near, key=lambda p: p[1] - mid)


def eyes(which):
    """Slits of light set into the two sockets of one head."""
    pts, _ = elder()
    f = bender(which)
    pos, uv, tri = [], [], []
    for x, y, z in eye_points(pts):
        side = 1 if y > ROOT[1] else -1
        n0, rows, seg = len(pos), 12, 20
        for i in range(rows + 1):
            a = math.pi * i / rows
            for j in range(seg):
                b = 2 * math.pi * j / seg
                pos.append(f((x + .24 * cos(a), y - .02 * side + .10 * sin(a) * cos(b), z - .05 * cos(a) + .085 * sin(a) * sin(b))))
                uv.append((i / rows, j / seg))
        for i in range(rows):
            for j in range(seg):
                a, b = n0 + i * seg + j, n0 + i * seg + (j + 1) % seg
                tri += [(a, a + seg, b), (b, a + seg, b + seg)]
    return pos, uv, tri


LID_AXIS = (.979, 0., -.204)  # both lids turn about the length of the eye


def lids(which):
    """Four lids of one head, shut: [(pos, uv, tri)] in the order left upper, left lower, right upper, right lower."""
    pts, _ = elder()
    f = bender(which)
    parts = []
    for x, y, z in eye_points(pts):
        side = 1 if y > ROOT[1] else -1
        for lo, hi in ((-52., 125.), (-125., -50.)):  # the upper one does nearly all of the closing
            pos, uv, tri, rows, seg = [], [], [], 22, 30
            for i in range(rows + 1):
                a = math.pi * (.02 + .96 * i / rows)
                for j in range(seg + 1):
                    b = math.radians(lo + (hi - lo) * j / seg)
                    edge = min(abs(b - math.radians(-51.)) / .16, 1.)  # a thick rim where the lids meet, folds behind it
                    r = .112 * (1 + .10 * (1 - edge) ** 2 + .035 * cos(b * 13.) * edge + .02 * noise(i * .5, j * .4, side * 3. + lo))
                    pos.append(f((x + .27 * cos(a), y - .02 * side + side * r * sin(a) * cos(b), z - .055 * cos(a) + r * sin(a) * sin(b))))
                    uv.append((i / rows, j / seg))
            n = seg + 1
            for i in range(rows):
                for j in range(seg):
                    p, q = i * n + j, (i + 1) * n + j
                    tri += [(p, q, p + 1), (p + 1, q, q + 1)] if side > 0 else [(p, p + 1, q), (p + 1, q + 1, q)]
            parts.append((pos, uv, tri))
    return parts


def vapour():
    """Starlit gas that streams off the back, the necks and the tail. V runs root to tip."""
    import random
    from boss_mesh import curve, join, tube
    rnd = random.Random(41)
    pts, tri, _, _ = body(1)
    nrm = normals(pts, tri)
    roots = [(p, n) for p, n in zip(pts, nrm) if n[2] > .15 and p[2] > .6]
    parts = []
    for i in range(90):
        p, n = rnd.choice(roots)
        size, o = rnd.uniform(.7, 1.9), rnd.uniform(0, 99)
        path = []
        for k in range(7):
            t = k / 6.
            path.append((p[0] - size * t + .25 * t * noise(t * 2.2, o, 3), p[1] + n[1] * .5 * t + .42 * t * noise(t * 2.2, o, 1),
                         p[2] - .03 + n[2] * .34 * t + .30 * t * noise(t * 2.2, o, 2)))
        w = rnd.uniform(.03, .085)
        pos, uv, t3 = tube(curve(path, 40), lambda t: w * (.35 + 1.6 * t) * (1 - t) ** .6 + .002, 12, .3, o)
        parts.append((pos, [(u, (m // 13) / 40.) for m, (u, _) in enumerate(uv)], t3))
    return join(*parts)


def cm(mesh):
    pos, uv, tri = mesh
    return [(x * 100., y * 100., z * 100.) for x, y, z in pos], uv, tri


MESHES = dict(SM_TwinBody=lambda: cm(twin_body()), SM_TwinHorns=lambda: cm(horns()), SM_TwinHeadA=lambda: cm(twin_head('A')), SM_TwinHeadB=lambda: cm(twin_head('B')),
              SM_TwinEyesA=lambda: cm(eyes('A')), SM_DragonGasTwin=lambda: cm(vapour()))


# ---------------------------------------------------------------- looks
def preview(views, name, size):
    import json
    lite = os.path.join(HERE, '..', 'Saved', 'DragonCheck', 'elder_lite.json')
    if not os.path.exists(lite):
        json.dump(lighter(*elder(), .16), open(lite, 'w'))
    pts, tri = json.load(open(lite))
    b = twin_body(3)
    parts = [(b[0], b[2])]
    h = horns()
    parts.append((h[0], h[2]))
    for w in 'AB':
        f = bender(w)
        parts.append((settle([f(p) for p in pts], pts), tri))
    full, ftri = elder()
    f = bender('C')
    sp, st, _, used = stump(full, ftri)
    parts.append((settle([f(p) for p in sp], [full[i] for i in used]), st))
    bp, _, bt = vertebra()
    parts.append(([f(p) for p in bp], bt))
    print('box', [(round(min(p[k] for q, _ in parts for p in q), 2), round(max(p[k] for q, _ in parts for p in q), 2)) for k in range(3)])
    glb_read.draw(parts, os.path.join(HERE, '..', 'Saved', 'DragonCheck', name + '.png'), views, size, [(190, 188, 182), (225, 205, 170), (170, 195, 225), (175, 170, 210), (200, 165, 160), (235, 228, 205)])


def info():
    pts, uv, tri, _, bone = drake()
    isle = islands(len(pts), tri)
    groups = {}
    for i, k in enumerate(isle):
        groups.setdefault(k, []).append(i)
    print(len(pts), 'points', len(groups), 'islands')
    for g in sorted(groups.values(), key=len, reverse=True)[:70]:
        box = ['%.2f..%.2f' % (min(pts[i][k] for i in g), max(pts[i][k] for i in g)) for k in range(3)]
        names = {}
        for i in g:
            names[bone[i]] = names.get(bone[i], 0) + 1
        print(len(g), box, sorted(names, key=names.get, reverse=True)[:4])


if __name__ == '__main__':
    preview(('low', 'left', 'quarter'), 'twin', 700)
