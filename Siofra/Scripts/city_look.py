"""A large picture of one mesh of SourceAssets/generated without the engine: light from the upper left, shadow where something stands before it. Needs numpy.

python -E -X utf8 city_look.py SM_PropCityFrontA [turn=25] [wide=1500] [box=left,low,right,high] [name=x]      draws Saved/Realm/look_<name>.png
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realm_mesh as rm  # noqa: E402
import stag_look as sl  # noqa: E402


def depth(p, n, right, up, lo, k, w, h):
    """Nearest point for every pixel: (its number, how near)."""
    toward = np.cross(right, up)
    x, y, d = ((p @ right - lo[0]) * k).astype(int), ((p @ up - lo[1]) * k).astype(int), p @ toward
    ok = (x >= 0) & (x < w) & (y >= 0) & (y < h) & (n @ toward > -.05)
    i = np.flatnonzero(ok)
    i = i[np.argsort(d[i], kind='stable')]
    who, near = np.full((h, w), -1), np.full((h, w), -1e9)
    who[y[i], x[i]] = i
    near[y[i], x[i]] = d[i]
    return who, near


def main():
    name = sys.argv[1]
    opt = dict(a.split('=') for a in sys.argv[2:])
    home = rm.OUT if os.path.exists(os.path.join(rm.OUT, name + '.glb')) else os.path.join(HERE, '..', 'SourceAssets', 'Things')
    p, tri = rm.read(os.path.join(home, name + '.glb'))
    if 'with' in opt:                       # a second mesh that stands in the same place, the leaves of a tree
        p2, tri2 = rm.read(os.path.join(rm.OUT, opt['with'] + '.glb'))
        p, tri = np.vstack([p, p2]), np.vstack([tri, tri2 + len(p)])
    tri = tri[:, ::-1]                      # the file has them the other way round, for its other axes
    g = np.radians(float(opt.get('turn', 25)))
    toward = np.array((np.cos(g), np.sin(g), float(opt.get('above', .12))))
    toward /= np.linalg.norm(toward)
    right = np.cross((0, 0, 1.), toward)
    right /= np.linalg.norm(right)
    up = np.cross(toward, right)
    if 'box' in opt:
        box = [float(v) for v in opt['box'].split(',')]
    else:
        box = [(p @ right).min() - 20, (p @ up).min() - 20, (p @ right).max() + 20, (p @ up).max() + 20]
    w = int(opt.get('wide', 1500))
    k = w / (box[2] - box[0])
    h = int((box[3] - box[1]) * k)
    a, b, c = (p[tri[:, i]] for i in range(3))
    q = np.stack([(p @ right)[tri], (p @ up)[tri]], -1)
    seen = (q[..., 0].max(1) > box[0]) & (q[..., 0].min(1) < box[2]) & (q[..., 1].max(1) > box[1]) & (q[..., 1].min(1) < box[3])
    a, b, c = a[seen], b[seen], c[seen]
    f = np.cross(b - a, c - a)
    area = np.linalg.norm(f, axis=1)
    rng = np.random.default_rng(1)
    t = rng.choice(len(a), 16000000, p=area / area.sum())
    u, v = rng.random((2, len(t), 1))
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    pts, n = a[t] + u * (b[t] - a[t]) + v * (c[t] - a[t]), (f / np.maximum(area, 1e-9)[:, None])[t]
    who, _ = depth(pts, n, right, up, box[:2], k, w, h)
    sun = right * -.55 + up * .62 + toward * .56
    sun /= np.linalg.norm(sun)
    r2 = np.cross((0, 0, 1.), sun)
    r2 /= np.linalg.norm(r2)
    u2 = np.cross(sun, r2)
    lo2 = ((pts @ r2).min(), (pts @ u2).min())
    k2 = k * .6
    _, near = depth(pts, n, r2, u2, lo2, k2, int(((pts @ r2).max() - lo2[0]) * k2) + 1, int(((pts @ u2).max() - lo2[1]) * k2) + 1)
    on = who >= 0
    i = who[on]
    s = pts[i]
    lit = s @ sun > near[((s @ u2 - lo2[1]) * k2).astype(int), ((s @ r2 - lo2[0]) * k2).astype(int)] - 9
    light = np.maximum(n[i] @ sun, 0) * lit * .85 + .16 + .12 * np.maximum(n[i] @ up, 0)
    img = np.zeros((h, w, 3))
    img[:] = (24, 28, 40)
    img[on] = np.minimum(light, 1)[:, None] ** .8 * (232, 228, 220)
    path = os.path.join(rm.SAVED, 'look_%s.png' % opt.get('name', name))
    sl.save(path, np.ascontiguousarray(img[::-1]).astype('u1'))
    print(path, w, h, len(tri))


if __name__ == '__main__':
    main()
