"""Which mesh of the realm one sees at a place of a picture of the tour (walk_alone.ps1 -Tour). Needs numpy.

python -E -X utf8 what_is_there.py metre u v [u v ...]      u, v: 0..1 from the left and from the top; it prints the mesh, the place and how far off it is
"""
import glob
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realm_shape as rs  # noqa: E402
from realm_mesh import read  # noqa: E402


def main():
    metre, spots = float(sys.argv[1]), np.array(sys.argv[2:], float).reshape(-1, 2)
    x, y, z, yaw = (float(k) for k in rs.at(metre * 100))
    a = math.radians(yaw)
    ahead, right, up = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0)), np.array((0, 0, 1.))
    eye = np.array((x, y, z + 150)) - ahead * 385 + right * 34 + up * 25
    t = math.tan(math.radians(35))
    found = [(1e9, 'the sky', None)] * len(spots)
    for path in [k for w in ('Realm', 'Cleft') for k in glob.glob(os.path.join(HERE, '..', 'SourceAssets', 'generated', 'SM_%s*.glb' % w))]:
        p, tri = read(path)
        for k, (u, v) in enumerate(spots):
            d = ahead + right * (u * 2 - 1) * t + up * (1 - v * 2) * t * 9 / 16
            d /= np.linalg.norm(d)
            q = p - eye
            e1 = np.cross(d, up)
            e1 /= np.linalg.norm(e1)
            s2, t2 = q @ e1, q @ np.cross(e1, d)                        # the points as seen along the ray: which triangles lie round the middle
            a0, a1, a2 = (np.stack([s2[tri[:, i]], t2[tri[:, i]]], 1) for i in range(3))
            c = [m[:, 0] * n[:, 1] - m[:, 1] * n[:, 0] for m, n in ((a0, a1), (a1, a2), (a2, a0))]
            hit = np.flatnonzero(((c[0] > 0) & (c[1] > 0) & (c[2] > 0)) | ((c[0] < 0) & (c[1] < 0) & (c[2] < 0)))
            if len(hit):
                w = np.stack([c[1][hit], c[2][hit], c[0][hit]], 1)
                far = (w * (q @ d)[tri[hit]]).sum(1) / w.sum(1)
                far = far[far > 50]
                if len(far) and far.min() < found[k][0]:
                    found[k] = (far.min(), os.path.basename(path)[:-4], eye + d * far.min())
    for (u, v), (far, name, at) in zip(spots, found):
        print('%.2f %.2f: %s%s' % (u, v, name, '' if at is None else ', %.0f m off, at %s' % (far / 100, at.round().astype(int))))


if __name__ == '__main__':
    main()
