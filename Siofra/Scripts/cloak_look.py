"""The visitor's cloak as it is made in visitor_rig.cloak(), without the engine: from behind, from the side, from ahead. Needs numpy.

python -E -X utf8 cloak_look.py [walker]      draws Saved/Visitor/cloak.png; walker: the closed one of the film, not that of whoever fights
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import city_look as cl  # noqa: E402
import stag_look as sl  # noqa: E402
import visitor_rig as vr  # noqa: E402


def view(p, tri, yaw, k=5.2, w=520, h=900):
    g = np.radians(yaw)
    toward = np.array((np.cos(g), np.sin(g), .18))
    toward /= np.linalg.norm(toward)
    right = np.cross((0, 0, 1.), toward)
    right /= np.linalg.norm(right)
    up = np.cross(toward, right)
    a, b, c = (p[tri[:, i]] for i in range(3))
    f = np.cross(b - a, c - a)
    area = np.linalg.norm(f, axis=1)
    rng = np.random.default_rng(1)
    t = rng.choice(len(a), 5000000, p=area / area.sum())
    u, v = rng.random((2, len(t), 1))
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    pts, n = a[t] + u * (b[t] - a[t]) + v * (c[t] - a[t]), sl.normals(p, tri)[tri[t]].mean(1)
    who, _ = cl.depth(pts, (f / np.maximum(area, 1e-9)[:, None])[t], right, up, (-50., 18.), k, w, h)
    sun = right * -.62 + up * .60 + toward * .40
    sun /= np.linalg.norm(sun)
    r2 = np.cross((0, 0, 1.), sun)
    r2 /= np.linalg.norm(r2)
    u2 = np.cross(sun, r2)
    lo, k2 = ((pts @ r2).min(), (pts @ u2).min()), 3.
    _, near = cl.depth(pts, n, r2, u2, lo, k2, int(np.ptp(pts @ r2) * k2) + 1, int(np.ptp(pts @ u2) * k2) + 1)
    on = who >= 0
    i = who[on]
    s = pts[i]
    lit = s @ sun > near[((s @ u2 - lo[1]) * k2).astype(int), ((s @ r2 - lo[0]) * k2).astype(int)] - 1.6
    img = np.zeros((h, w, 3))
    img[:] = (24, 28, 40)
    img[on] = np.minimum(np.maximum(n[i] @ sun, 0) * lit * .9 + .10 + .14 * np.maximum(n[i] @ up, 0), 1)[:, None] ** .8 * (232, 200, 190)
    return np.ascontiguousarray(img[::-1]).astype('u1')


if __name__ == '__main__':
    q, tri_, _, _ = vr.cloak(drawn_='walker' not in sys.argv)
    tri_ = tri_[:, ::-1]                    # its axes are those of the engine, the other hand
    print(len(tri_), 'triangles')
    path = os.path.join(vr.OUT, 'cloak.png')
    sl.save(path, np.concatenate([view(q, tri_, yaw) for yaw in (90, 40, -50)], 1))
