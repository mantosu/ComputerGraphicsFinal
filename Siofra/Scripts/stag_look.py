"""读鹿的模型，画成不用引擎就能看的正交视图。单位米，x 向右，y 向前（脸的方向），z 向上。

用法：python -E -P stag_look.py views   把 Shadow Stag 的侧面、正面、顶面画到 Saved/Stag/views.png
      python -E -P stag_look.py pack    写 Saved/Stag/full.bin，给 thin_stag.py 减面
"""
import glob
import os
import struct
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fbx_probe as fp  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'Saved', 'Stag')
SHADOW = os.path.join(ROOT, 'SourceAssets', 'ShadowStag')


def load_shadow():
    """点、三角形、每个角的 uv；第一次读完存一份，之后几秒就能读回来。"""
    kept = os.path.join(OUT, 'shadow.npz')
    if os.path.exists(kept):
        z = np.load(kept)
        return z['pos'], z['tri'], z['uv'], z['uv_index']
    fbx = fp.Fbx(glob.glob(os.path.join(SHADOW, 'source', 'model', '*.fbx'))[0])
    objects = next(n for n in fbx.nodes if n[0] == 'Objects')
    g = next(n for n in objects[2] if n[0] == 'Geometry')
    pos = fp.array(fp.child(g, 'Vertices')[1][0]).reshape(-1, 3).astype('f4')
    index = fp.array(fp.child(g, 'PolygonVertexIndex')[1][0])
    tri = np.where(index < 0, ~index, index).reshape(-1, 3).astype('i4')
    layer = fp.child(g, 'LayerElementUV')
    print('uv', [(k[0], k[1][0]) for k in layer[2] if isinstance(k[1][0], str)])
    uv = fp.array(fp.child(layer, 'UV')[1][0]).reshape(-1, 2).astype('f4')
    way = fp.child(layer, 'UVIndex')
    uv_index = (fp.array(way[1][0]) if way else np.arange(len(uv))).reshape(-1, 3).astype('i4')
    os.makedirs(OUT, exist_ok=True)
    np.savez(kept, pos=pos, tri=tri, uv=uv, uv_index=uv_index)
    return pos, tri, uv, uv_index


def normals(pos, tri):
    a, b, c = (pos[tri[:, i]] for i in range(3))
    face = np.cross(b - a, c - a)
    n = np.zeros_like(pos)
    for i in range(3):
        for k in range(3):
            n[:, k] += np.bincount(tri[:, i], face[:, k], len(pos)).astype(n.dtype)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def picture(pos, normal, right, up, box, scale, color=None, spread=1):
    """正交投影：近的点盖住远的点，按法线打光。box=(左, 下, 右, 上)，scale=每米多少像素。"""
    right, up = np.asarray(right, 'f4'), np.asarray(up, 'f4')
    toward = np.cross(right, up)
    w, h = int((box[2] - box[0]) * scale), int((box[3] - box[1]) * scale)
    x, y = ((pos @ right - box[0]) * scale).astype(int), ((box[3] - pos @ up) * scale).astype(int)
    light = np.clip(normal @ (toward * .7 + up * .6 + right * .35), 0, 1) * .8 + .2
    tone = (np.full(3, 200.) if color is None else color) * light[:, None]
    far = np.argsort(pos @ toward, kind='stable')
    img = np.full((h, w, 3), 28, 'u1')
    for dx in range(spread):
        for dy in range(spread):
            u, v = x[far] + dx, y[far] + dy
            ok = (u >= 0) & (u < w) & (v >= 0) & (v < h)
            img[v[ok], u[ok]] = tone[far][ok]
    return img


def save(path, img):
    h, w = img.shape[:2]
    rows = np.concatenate([np.zeros((h, 1), 'u1'), img.reshape(h, -1)], axis=1).tobytes()

    def chunk(kind, d):
        return struct.pack('>I', len(d)) + kind + d + struct.pack('>I', zlib.crc32(kind + d))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) +
                chunk(b'IDAT', zlib.compress(rows, 6)) + chunk(b'IEND', b''))


TALL = {'0': '75557', '1': '26227', '2': '71747', '3': '71717', '4': '55711', '5': '74717', '6': '74757', '7': '71111', '8': '75757', '9': '75717', '-': '00700', '.': '00002'}


def text(img, x, y, words, color=(255, 210, 90), size=2):
    for c in words:
        for r, bits in enumerate(TALL[c]):
            for k in range(3):
                if int(bits) >> (2 - k) & 1:
                    img[max(0, y + r * size):y + (r + 1) * size, max(0, x + k * size):x + (k + 1) * size] = color
        x += 4 * size


def grid(img, box, scale, step=.1):
    h, w = img.shape[:2]
    for k in range(int(np.ceil(box[0] / step)), int(box[2] / step) + 1):
        x = int((k * step - box[0]) * scale)
        if 0 <= x < w:
            img[:, x] = (70, 90, 120)
            text(img, x + 3, 3, f'{k * step:.1f}')
    for k in range(int(np.ceil(box[1] / step)), int(box[3] / step) + 1):
        y = int((box[3] - k * step) * scale)
        if 0 <= y < h:
            img[y] = (70, 90, 120)
            text(img, 3, y + 3, f'{k * step:.1f}')
    return img


SIDE = dict(right=(0, 1, 0), up=(0, 0, 1))
FRONT = dict(right=(1, 0, 0), up=(0, 0, 1))
TOP = dict(right=(0, 1, 0), up=(-1, 0, 0))


def side_by_side(imgs):
    out = np.zeros((max(i.shape[0] for i in imgs), sum(i.shape[1] for i in imgs) + 8 * (len(imgs) - 1), 3), 'u1')
    x = 0
    for i in imgs:
        out[:i.shape[0], x:x + i.shape[1]] = i
        x += i.shape[1] + 8
    return out


def pack():
    """交给 thin_stag.py 减面用：同一个点有几个 uv 就拆成几个点，单位换成厘米。"""
    pos, tri, uv, uv_index = load_shadow()
    pair, corner = np.unique(tri.astype('i8') * len(uv) + uv_index, return_inverse=True)
    corner = corner.reshape(-1, 3).astype('u4')
    keep = (corner[:, 0] != corner[:, 1]) & (corner[:, 1] != corner[:, 2]) & (corner[:, 2] != corner[:, 0])
    corner = corner[keep]
    with open(os.path.join(OUT, 'full.bin'), 'wb') as f:
        f.write(struct.pack('<II', len(pair), len(corner)))
        (pos[pair // len(uv)] * 100).astype('f4').tofile(f)
        uv[pair % len(uv)].astype('f4').tofile(f)
        corner.tofile(f)
    print(len(pos), 'points ->', len(pair), 'with split uv,', len(corner), 'triangles')


def main():
    if 'pack' in sys.argv:
        return pack()
    pos, tri, uv, _ = load_shadow()
    print(pos.min(0), pos.max(0), len(tri), 'uv points', len(uv))
    n = normals(pos, tri)
    imgs = []
    for look, box in ((SIDE, (-.48, -.02, .48, 1.)), (FRONT, (-.3, -.02, .3, 1.)), (TOP, (-.48, -.3, .48, .3))):
        imgs.append(grid(picture(pos, n, box=box, scale=950, **look), box, 950))
    save(os.path.join(OUT, 'views.png'), side_by_side(imgs))


if __name__ == '__main__':
    main()
