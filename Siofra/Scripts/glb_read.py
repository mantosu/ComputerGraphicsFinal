"""Read a GLB into plain lists, posed by its own skeleton, and draw it from three sides. Plain Python, no Unreal imports.

python -I glb_read.py model.glb out.png [clip seconds]
Points come back in the file's own axes (glTF: Y up); nothing in the file is executed, only numbers are read.
"""
import array
import json
import math
import struct
import sys
import zlib

KIND = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}
WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
NORM = {5120: 127., 5121: 255., 5122: 32767., 5123: 65535.}


def open_glb(path):
    data = open(path, 'rb').read()
    magic, _, _ = struct.unpack_from('<4sII', data)
    if magic != b'glTF':
        raise ValueError('not a GLB: ' + path)
    at, js, blob = 12, None, b''
    while at < len(data):
        n, kind = struct.unpack_from('<II', data, at)
        if kind == 0x4E4F534A:
            js = json.loads(data[at + 8:at + 8 + n])
        elif kind == 0x004E4942:
            blob = data[at + 8:at + 8 + n]
        at += 8 + n
    return js, blob


def accessor(js, blob, i):
    a = js['accessors'][i]
    if 'sparse' in a or 'bufferView' not in a:
        raise ValueError('sparse accessor')
    v = js['bufferViews'][a['bufferView']]
    w, code = WIDE[a['type']], KIND[a['componentType']]
    size = struct.calcsize(code)
    start, stride = v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride') or w * size
    if stride == w * size:
        flat = array.array(code, blob[start:start + a['count'] * stride])
    else:
        flat = array.array(code)
        for k in range(a['count']):
            flat.frombytes(blob[start + k * stride:start + k * stride + w * size])
    if a.get('normalized'):
        q = NORM[a['componentType']]
        flat = [x / q for x in flat]
    if w == 1:
        return list(flat)
    it = iter(flat)
    return list(zip(*[it] * w))


# matrices are rows of a 3x4
def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) + (a[i][3] if j == 3 else 0.) for j in range(4)] for i in range(3)]


def act(m, p):
    return tuple(r[0] * p[0] + r[1] * p[1] + r[2] * p[2] + r[3] for r in m)


def from_columns(c):
    return [[c[0 + i], c[4 + i], c[8 + i], c[12 + i]] for i in range(3)]


def from_trs(t, q, s):
    x, y, z, w = q
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[r[i][j] * s[j] for j in range(3)] + [t[i]] for i in range(3)]


def worlds(js, blob, clip=None, time=0., turn=None):
    """World matrix of every node. turn: {node name: quaternion laid over the clip, in the node's own axes}."""
    trs = []
    for n in js['nodes']:
        trs.append(None if 'matrix' in n else [n.get('translation', (0, 0, 0)), n.get('rotation', (0, 0, 0, 1)), n.get('scale', (1, 1, 1))])
    if clip is not None:
        a = js['animations'][clip]
        for c in a['channels']:
            node, path = c['target'].get('node'), c['target']['path']
            if node is None or path == 'weights' or trs[node] is None:
                continue
            sm = a['samplers'][c['sampler']]
            ts, vs = accessor(js, blob, sm['input']), accessor(js, blob, sm['output'])
            if sm.get('interpolation') == 'CUBICSPLINE':
                vs = vs[1::3]
            k = 0
            while k < len(ts) - 2 and ts[k + 1] < time:
                k += 1
            b = min(k + 1, len(ts) - 1)
            f = min(1., max(0., (time - ts[k]) / (ts[b] - ts[k]))) if b > k and ts[b] > ts[k] else 0.
            p, q = vs[k], vs[b]
            if path == 'rotation':
                if sum(x * y for x, y in zip(p, q)) < 0:
                    q = tuple(-x for x in q)
                v = [x + (y - x) * f for x, y in zip(p, q)]
                n = math.sqrt(sum(x * x for x in v)) or 1.
                v = tuple(x / n for x in v)
            else:
                v = tuple(x + (y - x) * f for x, y in zip(p, q))
            trs[node][('translation', 'rotation', 'scale').index(path)] = v
    for i, n in enumerate(js['nodes']):
        if turn and n.get('name') in turn:
            trs[i][1] = qmul(trs[i][1], turn[n['name']])
    res = [None] * len(trs)
    stack = [(r, [[1., 0, 0, 0], [0, 1., 0, 0], [0, 0, 1., 0]]) for r in js['scenes'][js.get('scene', 0)]['nodes']]
    while stack:
        i, up = stack.pop()
        res[i] = mul(up, from_columns(js['nodes'][i]['matrix']) if trs[i] is None else from_trs(*trs[i]))
        stack += [(c, res[i]) for c in js['nodes'][i].get('children', ())]
    return res


def qmul(a, b):
    x, y, z, w = a
    X, Y, Z, W = b
    return w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W, w * W - x * X - y * Y - z * Z


def load(path, clip=None, time=0., turn=None):
    """[{name, material, pos, uv, tri, bone, pull}]; bone is the joint that pulls each point the hardest, pull all of them {joint: share}, or None."""
    js, blob = open_glb(path)
    world = worlds(js, blob, clip, time, turn)
    res = []
    for i, n in enumerate(js['nodes']):
        if 'mesh' not in n or world[i] is None:
            continue
        for pr in js['meshes'][n['mesh']]['primitives']:
            at = pr['attributes']
            pos, bone, pull = accessor(js, blob, at['POSITION']), None, None
            if 'skin' in n and 'JOINTS_0' in at:
                skin = js['skins'][n['skin']]
                ibm = [from_columns(c) for c in accessor(js, blob, skin['inverseBindMatrices'])]
                mats = [mul(world[j], b) for j, b in zip(skin['joints'], ibm)]
                names = [js['nodes'][j].get('name', str(j)) for j in skin['joints']]
                put, bone, pull = [], [], []
                for p, jt, wt in zip(pos, accessor(js, blob, at['JOINTS_0']), accessor(js, blob, at['WEIGHTS_0'])):
                    x = y = z = 0.
                    total = sum(wt) or 1.
                    for j, w in zip(jt, wt):
                        if w:
                            q = act(mats[j], p)
                            w /= total
                            x, y, z = x + w * q[0], y + w * q[1], z + w * q[2]
                    put.append((x, y, z))
                    bone.append(names[jt[max(range(4), key=lambda k: wt[k])]])
                    pull.append({names[j]: w / total for j, w in zip(jt, wt) if w})
                pos = put
            else:
                pos = [act(world[i], p) for p in pos]
            flat = accessor(js, blob, pr['indices']) if 'indices' in pr else range(len(pos))
            it = iter(flat)
            mat = js['materials'][pr['material']].get('name') if 'material' in pr else None
            res.append(dict(name=n.get('name'), material=mat, pos=pos, uv=accessor(js, blob, at['TEXCOORD_0']) if 'TEXCOORD_0' in at else None,
                            tri=list(zip(it, it, it)), bone=bone, pull=pull))
    return res


# ---------------------------------------------------------------- pictures
def png(path, w, h, rgb):
    def chunk(kind, d):
        return struct.pack('>I', len(d)) + kind + d + struct.pack('>I', zlib.crc32(kind + d))
    rows = b''.join(b'\0' + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows, 6)) + chunk(b'IEND', b''))


def draw(parts, path, views=('front', 'side', 'top'), size=620, tint=None):
    """Clay renders side by side. parts: [(pos, tri)], Z up and X forward."""
    axes = dict(front=((0, 1, 0), (0, 0, 1), (1, 0, 0)), back=((0, -1, 0), (0, 0, 1), (-1, 0, 0)), side=((1, 0, 0), (0, 0, 1), (0, -1, 0)), left=((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
                top=((1, 0, 0), (0, 1, 0), (0, 0, 1)), low=((0, 1, 0), (-.34, 0, .94), (.94, 0, .34)),
                quarter=((-.6, .8, 0), (-.24, -.18, .95), (.76, .57, .30)))
    pts = [p for pos, _ in parts for p in pos]
    rgb = bytearray(b'\x18\x1a\x20' * (size * len(views) * size))
    wide = size * len(views)
    for k, v in enumerate(views):
        r, u, f = axes[v]
        xs = [p[0] * r[0] + p[1] * r[1] + p[2] * r[2] for p in pts]
        ys = [p[0] * u[0] + p[1] * u[1] + p[2] * u[2] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        s = (size - 24) / max(x1 - x0, y1 - y0)
        ox, oy = size / 2 - s * (x0 + x1) / 2, size / 2 + s * (y0 + y1) / 2
        deep = [-1e30] * (size * size)
        for n, (pos, tri) in enumerate(parts):
            col = (tint or [(205, 200, 190)])[n % len(tint or [0])]
            q = [(ox + s * (p[0] * r[0] + p[1] * r[1] + p[2] * r[2]), oy - s * (p[0] * u[0] + p[1] * u[1] + p[2] * u[2]), s * (p[0] * f[0] + p[1] * f[1] + p[2] * f[2])) for p in pos]
            for a, b, c in tri:
                A, B, C = q[a], q[b], q[c]
                ux, uy, uz, vx, vy, vz = B[0] - A[0], B[1] - A[1], B[2] - A[2], C[0] - A[0], C[1] - A[1], C[2] - A[2]
                nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
                ln = math.sqrt(nx * nx + ny * ny + nz * nz)
                if ln < 1e-12:
                    continue
                lit = abs(nz) / ln * .55 + max(0., (-nx * .5 - ny * .75) / ln * (1 if nz < 0 else -1)) * .45 + .06
                box = max(0, math.ceil(min(A[0], B[0], C[0]) - .5)), min(size - 1, math.floor(max(A[0], B[0], C[0]) + .5)), \
                    max(0, math.ceil(min(A[1], B[1], C[1]) - .5)), min(size - 1, math.floor(max(A[1], B[1], C[1]) + .5))
                small = box[1] - box[0] < 2 and box[3] - box[2] < 2
                for y in range(box[2], box[3] + 1):
                    for x in range(box[0], box[1] + 1):
                        if small or abs(nz) < 1e-9:
                            z = A[2]
                        else:
                            e0 = ux * (y - A[1]) - uy * (x - A[0])
                            e1 = vx * (y - A[1]) - vy * (x - A[0])
                            g, h = -e1 / nz, e0 / nz
                            if g < -.02 or h < -.02 or g + h > 1.02:
                                continue
                            z = A[2] + g * uz + h * vz
                        at = y * size + x
                        if z > deep[at]:
                            deep[at] = z
                            o = (y * wide + k * size + x) * 3
                            rgb[o:o + 3] = bytes(min(255, int(t * lit)) for t in col)
    png(path, wide, size, rgb)


def to_stage(p):
    """glTF looks down +Z with Y up; the stage has X ahead and Z up."""
    return p[2], p[0], p[1]


def main(path, picture, clip=None, time=0.):
    js, blob = open_glb(path)
    print('asset', js.get('asset'))
    for k in ('extensionsRequired', 'extensionsUsed'):
        print(k, js.get(k))
    print('materials', [m.get('name') for m in js.get('materials', ())], 'images', [(i.get('name'), i.get('mimeType')) for i in js.get('images', ())])
    for i, a in enumerate(js.get('animations', ())):
        print('clip', i, a.get('name'), '%.2fs' % max(js['accessors'][s['input']]['max'][0] for s in a['samplers']))
    world = worlds(js, blob, clip, time)
    for sk in js.get('skins', ()):
        for j in sk['joints']:
            print('joint %-28s' % js['nodes'][j].get('name'), tuple(round(v, 3) for v in to_stage([r[3] for r in world[j]])))
    parts = []
    for p in load(path, clip, time):
        pos = [to_stage(q) for q in p['pos']]
        print(p['name'], p['material'], len(pos), 'points', len(p['tri']), 'triangles, uv', bool(p['uv']),
              'box', [(round(min(q[k] for q in pos), 3), round(max(q[k] for q in pos), 3)) for k in range(3)])
        parts.append((pos, p['tri']))
    draw(parts, picture, tint=[(205, 200, 190), (150, 190, 230), (230, 170, 140), (170, 220, 160)])


if __name__ == '__main__':
    a = sys.argv
    main(a[1], a[2], int(a[3]) if len(a) > 3 else None, float(a[4]) if len(a) > 4 else 0.)
