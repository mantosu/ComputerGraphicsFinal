"""Which pieces of rock hang in the air where the rock of the realm ends. The tiles are joined first: a piece that lies across the seam of two of them looks held to each.

python -E -X utf8 mouth_check.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realm_mesh as rm  # noqa: E402
import realm_rock as rr  # noqa: E402
import realm_shape as rs  # noqa: E402


if __name__ == '__main__':
    ps, ts, first = [], [], 0
    for i in (-1, 0):
        for j in range(-2, 2):
            got = rr.tile(i, j, rm.MOUTH, rm.WALL_END)
            if got is not None:
                ps.append(got[0])
                ts.append(got[2] + first)
                first += len(got[0])
    p, tri = np.vstack(ps), np.vstack(ts)
    _, one, who = np.unique(np.round(p, 1), axis=0, return_index=True, return_inverse=True)
    p, tri = p[one], who.reshape(-1)[tri]
    name = rr.pieces(np.concatenate([tri[:, 0], tri[:, 1]]), np.concatenate([tri[:, 1], tri[:, 2]]), len(p))
    size = np.bincount(name[tri[:, 0]], minlength=len(p))
    for k in np.argsort(-size)[:14]:
        if size[k]:
            q = p[name == k]
            above = q[:, 2] - rs.field(q[:, 0], q[:, 1])[1]
            print('%7d triangles, x %6.0f to %6.0f, y %6.0f to %6.0f, %5.0f to %5.0f cm above the floor' % (size[k], *q[:, 0][[q[:, 0].argmin(), q[:, 0].argmax()]], q[:, 1].min(), q[:, 1].max(), above.min(), above.max()))
