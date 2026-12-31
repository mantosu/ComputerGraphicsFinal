"""Opens the elder dragon's mouth: cuts the sculpt along its own lip line, hangs the lower half on a hinge and fills in what was never modelled.

Everything is in the space of the elder dragon's file (X ahead, Z up). python jaw_mesh.py [degrees] draws a test.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from slice_mesh import smooth  # noqa: E402


def mid(x):
    """The skull is turned a little in the file, so its middle plane slants."""
    return 1. + .064 * (x - 14.9)


# The lip line as it is sculpted, from the front to the corner of the mouth (x, z), and the joint behind it
LIP = ((18.79, 19.04), (18.27, 18.59), (17.80, 18.32), (17.32, 18.06), (16.85, 17.93), (16.30, 17.70), (15.83, 17.66))
CORNER, HINGE = LIP[-1], (12.6, 17.45)
FANGS = ((17.28, 18.00), (16.95, 17.81), (15.89, 17.55))  # sculpted teeth of the upper jaw that lie over the lower lip
BACK = 13.5


def lip(x):
    if x >= LIP[0][0]:
        return LIP[0][1]
    for (a, u), (b, v) in zip(LIP, LIP[1:] + (HINGE,)):
        if x >= b:
            return v + (u - v) * (x - b) / (a - b)
    return HINGE[1]


def hang(x, z, low):
    """Share of the lower jaw in a point of the upper (low = 0) or lower (1) side. Both lips meet halfway at the corner of the mouth."""
    gap = lip(x) - z
    soft = .5 + .42 * max(0., CORNER[0] - x)  # skin of the cheek stretches, more so towards the joint
    got = smooth(-soft * .7, soft, gap)
    if x < CORNER[0]:
        return got * smooth(HINGE[0] - .4, 15.2, x) * smooth(12.6, 14.6, z + .55 * (x - 13.))
    return got + (low - got) * smooth(CORNER[0], CORNER[0] + 1.3, x)


def split(pts, tri):
    """(points, triangles, share of the jaw, where each point came from); the two lips no longer share points."""
    side = []
    for a, b, c in tri:
        x = (pts[a][0] + pts[b][0] + pts[c][0]) / 3
        z = (pts[a][2] + pts[b][2] + pts[c][2]) / 3
        if x < CORNER[0]:
            side.append(0)
        elif z < lip(x) and not any(((x - u) / .12) ** 2 + ((z - v) / .23) ** 2 < 1 for u, v in FANGS):
            side.append(-1)
        else:
            side.append(1)
    up, low = set(), set()
    for t, s in zip(tri, side):
        if s > 0:
            up.update(t)
        elif s < 0:
            low.update(t)
    out, source = list(pts), list(range(len(pts)))
    share = [hang(p[0], p[2], float(i in low and i not in up)) for i, p in enumerate(pts)]
    twin = {}
    for i in low & up:
        twin[i] = len(out)
        out.append(pts[i])
        source.append(i)
        share.append(hang(pts[i][0], pts[i][2], 1.))
    res = [tuple(twin.get(i, i) for i in t) if s < 0 else t for t, s in zip(tri, side)]
    return out, res, share, source


def widths(pts):
    """Half the width of the mouth along x."""
    n = 36
    best = [0.] * (n + 1)
    lo, hi = BACK - .4, 18.9
    for x, y, z in pts:
        if lo < x < hi and abs(z - lip(x)) < .10:
            k = int((x - lo) / (hi - lo) * n)
            best[k] = max(best[k], abs(y - mid(x)))
    for k in range(1, n + 1):
        best[k] = best[k] or best[k - 1]

    def at(x):
        t = min(n - .001, max(0., (x - lo) / (hi - lo) * n - .5))
        k = int(t)
        return best[k] + (best[k + 1] - best[k]) * (t - k)
    return at


def inside(pts):
    """What shows between the lips: {'Maw': (pos, uv, tri, jaw share), 'Teeth': the same}. uv.v runs from the throat to the lips."""
    wide = widths(pts)
    pos, uv, tri, share = [], [], [], []
    rows, cols = 30, 24
    for low in (0, 1):
        n0 = len(pos)
        for i in range(rows + 1):
            t = i / rows
            x = BACK + (18.66 - BACK) * t
            w = wide(x) * .85 *(1 - .55 * smooth(15.4, BACK, x))
            arch = .62 * math.sin(math.pi * min(1., .30 + .70 * t) ** 1.0) ** .7
            for j in range(cols + 1):
                s = 2. * j / cols - 1
                bow = arch * (1 - s * s) ** .8
                z = lip(x) + (.02 + bow if not low else -.02 - bow * .8)
                if low:  # the tongue
                    z += .42 * math.exp(-(s / .38) ** 2) * smooth(.98, .86, t) * smooth(0., .2, t) - .05 * math.exp(-(s / .07) ** 2)
                pos.append((x, mid(x) + s * w, z))
                uv.append((j / cols, t))
                share.append(hang(x, lip(x), float(low)))
        for i in range(rows):
            for j in range(cols):
                a, b = n0 + i * (cols + 1) + j, n0 + (i + 1) * (cols + 1) + j
                tri += [(a, b, a + 1), (a + 1, b, b + 1)] if low else [(a, a + 1, b), (a + 1, b + 1, b)]
    # A wall at the back, so that nobody looks into the hollow neck
    n0 = len(pos)
    for i in range(7):
        for j in range(9):
            pos.append((BACK + .02 - .5 * math.sin(math.pi * i / 6), mid(BACK) + (j / 4. - 1) * wide(BACK) * .8, lip(BACK) + .75 - 1.9 * i / 6.))
            uv.append((j / 8., 0.))
            share.append(hang(BACK, lip(BACK), 0.))
    for i in range(6):
        for j in range(8):
            a, b = n0 + i * 9 + j, n0 + (i + 1) * 9 + j
            tri += [(a, a + 1, b), (a + 1, b + 1, b)]
    maw = pos, uv, tri, share

    pos, uv, tri, share = [], [], [], []

    def tooth(x, s, long, low, lean=0.):
        """A slightly curved cone rooted in the gum."""
        w = wide(x) * .77
        down = 1 if low else -1
        with_jaw = hang(x, lip(x), float(low))
        n0, seg, steps = len(pos), 9, 7
        for i in range(steps + 1):
            t = i / steps
            r = long * .19 * (1 - t) ** .8 + .004
            cx, cy, cz = x - lean * t * t * long - .16 * long * t * t, mid(x) + s * w * (1 + (.05 - .10 * t) * (1 if long < .7 else .4)), lip(x) + down * (long * t - .10)
            for j in range(seg):
                a = 2 * math.pi * j / seg
                pos.append((cx + r * math.cos(a), cy + r * .8 * math.sin(a), cz))
                uv.append((j / seg, t))
                share.append(with_jaw)
        for i in range(steps):
            for j in range(seg):
                a, b = n0 + i * seg + j, n0 + i * seg + (j + 1) % seg
                tri.extend([(a, a + seg, b), (b, a + seg, b + seg)])

    for low in (0, 1):
        for k in range(13):
            x = 15.95 + .205 * k + (.10 if low else 0.)
            size = (.34 + .16 * abs(math.sin(k * 2.4 + low)) + .10 * smooth(16.5, 18.2, x)) * (.85 if low else 1.)
            for s in (-1, 1):
                tooth(x, s, size, low)
        for s in (-1, 1):
            tooth(18.32 if low else 18.10, s, .70 if low else .95, low, .1)
        for s in (-.5, 0., .5):
            tooth(18.58, s, .30, low)
    return dict(Maw=maw, Teeth=(pos, uv, tri, share))


def swing(p, share, degrees):
    """A point after the jaw has dropped."""
    a = math.radians(degrees)
    x, z = p[0] - HINGE[0], p[2] - HINGE[1]
    q = HINGE[0] + x * math.cos(a) + z * math.sin(a), p[1], HINGE[1] - x * math.sin(a) + z * math.cos(a)
    return tuple(u + (v - u) * share for u, v in zip(p, q))


def test(job):
    import glb_read
    import twin_mesh as tm
    degrees, views = job
    pts, tri = tm.elder()
    tri = [t for t in tri if pts[t[0]][0] > 12.2 and pts[t[0]][2] > 13.6]
    got = inside(pts)
    pts, tri, share, _ = split(pts, tri)
    parts = [([swing(p, w, degrees) for p, w in zip(pts, share)], tri)]
    for k in ('Maw', 'Teeth'):
        pos, _, t, w = got[k]
        parts.append(([swing(p, v, degrees) for p, v in zip(pos, w)], t))
    path = os.path.join(HERE, '..', 'Saved', 'DragonCheck', 'mouth_%s_%s.png' % (degrees, views[0]))
    glb_read.draw(parts, path, views, 760, [(190, 188, 182), (120, 60, 70), (235, 225, 200)])
    return path


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    angle = float(sys.argv[1]) if len(sys.argv) > 1 else 22.
    with ProcessPoolExecutor(3) as pool:
        for line in pool.map(test, ((angle, ('front', 'quarter')), (angle * .4, ('low', 'quarter')), (0., ('left', 'front')))):
            print(line, flush=True)
