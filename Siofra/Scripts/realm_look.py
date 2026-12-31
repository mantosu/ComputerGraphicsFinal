"""What one sees on the way through realm_shape.py, drawn from the glb files without the engine: for judging shapes before an import that takes minutes.

python -E -X utf8 realm_look.py METRE [METRE ...] [turn=30] [up=0] [back=5]     writes Saved/Realm/look.png, one picture for each metre of the way, each lit as in the cavern: from above and aside
"""
import glob
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realm_shape as rs  # noqa: E402
import stag_look as sl  # noqa: E402

OUT = os.path.join(HERE, '..', 'SourceAssets', 'generated')
WIDE, HIGH = 960, 540
_kept = {}


def head(path):
    with open(path, 'rb') as f:
        f.read(12)
        n, _ = struct.unpack('<I4s', f.read(8))
        return json.loads(f.read(n)), 28 + n


def load(path):
    """(points, normals, triangles) of a glb that has one mesh, in cm and Unreal's axes."""
    if path not in _kept:
        doc, at = head(path)
        with open(path, 'rb') as f:
            data = f.read()
        prim = doc['meshes'][0]['primitives'][0]

        def take(k, kind, wide):
            a = doc['accessors'][k]
            v = doc['bufferViews'][a['bufferView']]
            return np.frombuffer(data, kind, a['count'] * wide, at + v['byteOffset'] + a.get('byteOffset', 0)).reshape(-1, wide)
        p, n = take(prim['attributes']['POSITION'], '<f4', 3), take(prim['attributes']['NORMAL'], '<f4', 3)
        i = take(prim['indices'], '<u4' if doc['accessors'][prim['indices']]['componentType'] == 5125 else '<u2', 1).reshape(-1, 3)
        _kept[path] = p[:, (0, 2, 1)] * 100., n[:, (0, 2, 1)], i[:, (0, 2, 1)].astype('i8')
    return _kept[path]


def near(eye, reach):
    """The files of the land with something closer than that."""
    res = []
    for path in glob.glob(os.path.join(OUT, 'SM_Realm*.glb')):
        a = head(path)[0]['accessors'][0]
        lo, hi = np.array(a['min'])[[0, 2, 1]] * 100, np.array(a['max'])[[0, 2, 1]] * 100
        if np.linalg.norm(np.maximum(np.maximum(lo - eye, eye - hi), 0)) < reach:
            res.append(path)
    return res


def view(eye, ahead, meshes, fov=70., rng=np.random.default_rng(1)):
    """A picture with every triangle covered by as many dots as it needs."""
    ahead = np.asarray(ahead, float) / np.linalg.norm(ahead)
    right = np.cross((0, 0, 1.), ahead)
    right /= np.linalg.norm(right)
    up = np.cross(ahead, right)
    f = WIDE / 2 / np.tan(np.radians(fov / 2))
    deep = np.full(WIDE * HIGH, 1e9)
    img = np.tile(np.array((26., 30, 58)), (WIDE * HIGH, 1))
    sun, other = np.array((-.17, -.79, .59)), np.array((-.34, .85, .41))      # where the light of build_light() comes from, and the violet fill
    for p, n, tri in meshes:
        q = np.stack([(p - eye) @ right, (p - eye) @ up, (p - eye) @ ahead], 1)
        z = q[:, 2]
        t = tri[(z[tri] > 12).all(1)]
        sx, sy = WIDE / 2 + f * q[:, 0] / np.maximum(z, 1), HIGH / 2 - f * q[:, 1] / np.maximum(z, 1)
        a, b, c = t.T
        t = t[(np.maximum(np.maximum(sx[a], sx[b]), sx[c]) > 0) & (np.minimum(np.minimum(sx[a], sx[b]), sx[c]) < WIDE) & (np.maximum(np.maximum(sy[a], sy[b]), sy[c]) > 0) & (np.minimum(np.minimum(sy[a], sy[b]), sy[c]) < HIGH)]
        if not len(t):
            continue
        a, b, c = t.T
        area = np.abs((sx[b] - sx[a]) * (sy[c] - sy[a]) - (sx[c] - sx[a]) * (sy[b] - sy[a])) / 2
        k = np.repeat(np.arange(len(t)), np.clip(area * 3 + 1, 1, 60000).astype(int))
        u, v = rng.random(len(k)), rng.random(len(k))
        flip = u + v > 1
        u, v = np.where(flip, 1 - u, u), np.where(flip, 1 - v, v)
        w = 1 - u - v
        a, b, c = t[k].T
        zz = 1 / (w / z[a] + u / z[b] + v / z[c])
        x, y = (w * sx[a] + u * sx[b] + v * sx[c]).astype(int), (w * sy[a] + u * sy[b] + v * sy[c]).astype(int)
        good = (x >= 0) & (x < WIDE) & (y >= 0) & (y < HIGH)
        i = (y * WIDE + x)[good]
        zz, a, b, c, w, u, v = (m[good] for m in (zz, a, b, c, w, u, v))
        order = np.argsort(-zz)
        i, zz = i[order], zz[order]
        first = np.full(WIDE * HIGH, -1)
        first[i] = np.arange(len(i))
        hit = np.nonzero(first >= 0)[0]
        j = first[hit]
        hit, j = hit[zz[j] < deep[hit]], j[zz[j] < deep[hit]]
        deep[hit] = zz[j]
        o = order[j]
        m = n[a[o]] * w[o, None] + n[b[o]] * u[o, None] + n[c[o]] * v[o, None]
        m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        seen = np.stack([p[a[o], q_] * w[o] + p[b[o], q_] * u[o] + p[c[o], q_] * v[o] for q_ in range(3)], 1) - eye
        back = (m * seen).sum(1) > 0                                           # one looks at it from behind: a hole or a fold
        light = np.maximum(m @ sun, 0)[:, None] * np.array((150., 168, 190)) + np.maximum(m @ other, 0)[:, None] * np.array((52., 48, 104)) + (22 + 24 * m[:, 2:]) * np.array((.8, .95, 1.4))
        light[back] = (150, 30, 30)
        fog = np.clip(deep[hit] / 26000., 0, 1)[:, None] ** .8
        img[hit] = light * (1 - fog) + np.array((40., 52, 92)) * fog
    return np.clip(img, 0, 255).astype('u1').reshape(HIGH, WIDE, 3)


def main():
    opts = dict(turn=0., up=0., back=4.5, high=0.)             # high: the eye at this height (cm) instead of over the floor
    opts.update((k, float(v)) for k, v in (a.split('=') for a in sys.argv[1:] if '=' in a))
    rows, row = [], []
    for s in [float(a) * 100 for a in sys.argv[1:] if '=' not in a]:
        x, y, z, yaw = rs.at(s)
        yaw = np.radians(yaw + opts['turn'])
        tilt = np.radians(opts['up'])
        ahead = np.array((np.cos(yaw) * np.cos(tilt), np.sin(yaw) * np.cos(tilt), np.sin(tilt)))
        eye = np.array((float(x), float(y), max(float(z), 0.) + 190)) - ahead * (1, 1, 0) * opts['back'] * 100
        eye[2] = opts['high'] or eye[2]
        img = view(eye, ahead, [load(p) for p in near(eye, 26000)])
        img = np.ascontiguousarray(img)
        sl.text(img, 12, 12, '%d' % (s / 100))
        row.append(img)
        if len(row) == 2:
            rows, row = rows + [sl.side_by_side(row)], []
    if row:
        rows.append(sl.side_by_side(row + [np.zeros_like(row[0])] if rows else row))
    os.makedirs(os.path.join(HERE, '..', 'Saved', 'Realm'), exist_ok=True)
    sl.save(os.path.join(HERE, '..', 'Saved', 'Realm', 'look.png'), np.vstack(rows))


if __name__ == '__main__':
    main()
