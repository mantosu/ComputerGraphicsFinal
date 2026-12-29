"""看一个二进制 FBX 里有什么：网格、骨骼、动画、贴图，以及模型的尺寸和碎块。

用法：python -I fbx_probe.py 模型.fbx [预览图.png]
"""
import struct
import sys
import zlib
from collections import Counter

import numpy as np

ARRAY = {b"f": "<f4", b"d": "<f8", b"i": "<i4", b"l": "<i8", b"b": "u1"}
SCALAR = {b"Y": "<h", b"C": "<?", b"I": "<i", b"F": "<f", b"D": "<d", b"L": "<q"}


class Fbx:
    def __init__(self, path):
        with open(path, "rb") as f:
            self.data = f.read()
        if not self.data.startswith(b"Kaydara FBX Binary"):
            raise SystemExit("不是二进制 FBX")
        self.version = struct.unpack_from("<I", self.data, 23)[0]
        self.head = "<QQQB" if self.version >= 7500 else "<IIIB"
        self.nodes = []
        pos = 27
        while True:
            node, pos = self.node(pos)
            if node is None:
                break
            self.nodes.append(node)

    def node(self, pos):
        end, count, _, name_len = struct.unpack_from(self.head, self.data, pos)
        pos += struct.calcsize(self.head)
        if end == 0:
            return None, pos
        name = self.data[pos:pos + name_len].decode("ascii", "replace")
        pos += name_len
        props = []
        for _ in range(count):
            value, pos = self.prop(pos)
            props.append(value)
        kids = []
        while pos < end:
            kid, pos = self.node(pos)
            if kid is None:
                break
            kids.append(kid)
        return (name, props, kids), end

    def prop(self, pos):
        kind = self.data[pos:pos + 1]
        pos += 1
        if kind in SCALAR:
            fmt = SCALAR[kind]
            return struct.unpack_from(fmt, self.data, pos)[0], pos + struct.calcsize(fmt)
        if kind in (b"S", b"R"):
            size = struct.unpack_from("<I", self.data, pos)[0]
            raw = self.data[pos + 4:pos + 4 + size]
            return (raw.decode("utf-8", "replace") if kind == b"S" else raw), pos + 4 + size
        length, packed, size = struct.unpack_from("<III", self.data, pos)
        pos += 12
        dtype = np.dtype(ARRAY[kind])
        if not packed:
            size = length * dtype.itemsize
        raw = self.data[pos:pos + size]
        # 数组用到时才解压，几十兆的文件也能很快看完目录
        return (dtype, length, bool(packed), raw), pos + size


def array(value):
    dtype, length, packed, raw = value
    return np.frombuffer(zlib.decompress(raw) if packed else raw, dtype, length)


def child(node, name):
    return next((k for k in node[2] if k[0] == name), None)


def clean(name):
    return name.split("\x00")[0]


def pieces(count, tris):
    """每个顶点属于哪一块：反复取相邻顶点里最小的编号，直到不再变化。"""
    label = np.arange(count)
    edges = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]]])
    while True:
        low = np.minimum(label[edges[:, 0]], label[edges[:, 1]])
        new = label.copy()
        np.minimum.at(new, edges[:, 0], low)
        np.minimum.at(new, edges[:, 1], low)
        new = new[new]
        if np.array_equal(new, label):
            return label
        label = new


def main():
    fbx = Fbx(sys.argv[1])
    print("FBX 版本", fbx.version)
    objects = next(n for n in fbx.nodes if n[0] == "Objects")
    print("对象：", dict(Counter(
        f"{n[0]}/{n[1][2]}" if len(n[1]) > 2 and n[1][2] else n[0] for n in objects[2])))
    bones = [clean(n[1][1]) for n in objects[2] if n[0] == "Model" and n[1][2] == "LimbNode"]
    print("骨骼", len(bones), bones[:40])
    stacks = [clean(n[1][1]) for n in objects[2] if n[0] == "AnimationStack"]
    print("动画", len(stacks), stacks)
    for n in objects[2]:
        if n[0] != "Geometry" or n[1][2] != "Mesh":
            continue
        verts = array(child(n, "Vertices")[1][0]).reshape(-1, 3)
        index = array(child(n, "PolygonVertexIndex")[1][0])
        ends = np.flatnonzero(index < 0)
        sides = np.diff(np.concatenate([[-1], ends]))
        flat = np.where(index < 0, ~index, index)
        print(f"\n网格 {clean(n[1][1])!r}：{len(verts)} 点，{len(ends)} 面，"
              f"每面边数 {dict(Counter(sides.tolist()))}")
        low, high = verts.min(0), verts.max(0)
        print("  范围", np.round(low, 3), "到", np.round(high, 3), "尺寸", np.round(high - low, 3))
        if (sides == 3).all():
            label = pieces(len(verts), flat.reshape(-1, 3))
            size = np.sort(np.unique(label, return_counts=True)[1])[::-1]
            print(f"  连通块 {len(size)} 个，最大的几块 {size[:8].tolist()}")


if __name__ == "__main__":
    main()
