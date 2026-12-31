"""Procedural meshes for the slice: river terrain, weathered columns and stone blocks.

Plain Python, no Unreal imports. Works in Unreal coordinates (cm, Z up) and writes GLB files.
"""
import array
import json
import math
import os
import random
import struct

_p = list(range(256))
random.Random(1207).shuffle(_p)
_p += _p
_v = [random.Random(i * 7919 + 5).uniform(-1, 1) for i in range(256)]


def noise(x, y, z=0.):
    """Value noise in -1..1."""
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - xi, y - yi, z - zi
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    p, v = _p, _v
    a, b = p[xi & 255], p[(xi + 1) & 255]
    yi &= 255
    zi &= 255
    aa, ab, ba, bb = p[a + yi] + zi, p[a + yi + 1] + zi, p[b + yi] + zi, p[b + yi + 1] + zi
    c0 = v[p[aa]] + (v[p[ba]] - v[p[aa]]) * fx
    c1 = v[p[ab]] + (v[p[bb]] - v[p[ab]]) * fx
    c2 = v[p[aa + 1]] + (v[p[ba + 1]] - v[p[aa + 1]]) * fx
    c3 = v[p[ab + 1]] + (v[p[bb + 1]] - v[p[ab + 1]]) * fx
    c0 += (c1 - c0) * fy
    c2 += (c3 - c2) * fy
    return c0 + (c2 - c0) * fz


def smooth(a, b, x):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- terrain
def river_y(x):
    return -1800 + 900 * math.sin(x / 4200.)


def river_half(x, side):
    return 1000 + 180 * math.sin(x / 1700. + side * 1.3)


def shore(x, y):
    """Distance in cm from the water's edge, positive on land; the edge wanders in and out."""
    off = y - river_y(x)
    side = 1 if off > 0 else -1
    return abs(off) - river_half(x, side) + 260 * noise(x / 700., y / 700., 3) + 90 * noise(x / 210., y / 210., 9)


def ground(x, y, fine=True):
    d = shore(x, y)
    if d < 0:
        h = -170 * smooth(0, -700, d)
    else:
        h = 38 * smooth(0, 260, d) + 75 * smooth(200, 1500, d) + 420 * smooth(2300, 5200, d)
    land = smooth(-150, 500, d)
    h += (10 + 20 * land) * noise(x / 420., y / 420., 1) + (4 + 6 * land) * noise(x / 130., y / 130., 2)
    if fine:
        h += 3.2 * noise(x / 46., y / 46., 4) + 1.3 * noise(x / 19., y / 19., 5)
    return h


def grid(x0, x1, y0, y1, step, height):
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    pos, uv, tri = [], [], []
    for i in range(nx):
        x = x0 + i * step
        for j in range(ny):
            y = y0 + j * step
            pos.append((x, y, height(x, y)))
            uv.append((x / 100., y / 100.))
    for i in range(nx - 1):
        for j in range(ny - 1):
            a = i * ny + j
            tri += ((a, a + ny, a + ny + 1), (a, a + ny + 1, a + 1))
    return pos, uv, tri


# Texture sizes in metres; M_Ground in build_slice.py tiles by the same numbers so relief and picture line up.
TILE = dict(A=2.4, B=2.3, C=2.9, M1=13., M2=5.3)
NEAR = (5900, 16900)    # x range of the 10 cm terrain along the right bank
RELIEF = (6100, 16660)  # x range of the modelled pebbles on top of it
_height = {}


def near_edge(x, y):
    """Distance in cm to the border of the 10 cm terrain, positive inside."""
    if y < river_y(x):
        return -1e4
    d = shore(x, y)
    return min(x - NEAR[0], NEAR[1] - x, d + 420, 2500 - d)


def relief_edge(x, y):
    """Same for the pebble strip, which follows the shore and narrows past the opening view."""
    if y < river_y(x):
        return -1e4
    d = shore(x, y)
    return min(x - RELIEF[0], RELIEF[1] - x, d + 180, 1350 - 400 * smooth(9000, 10500, x) - d)


def height_map(name):
    if name not in _height:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, 'SourceAssets', 'heights', name + '.raw'), 'rb') as f:
            _height[name] = f.read()
    return _height[name]


def lookup(data, u, v):
    """Bilinear, wrapping, 0..1."""
    u, v = (u % 1.) * 1024 - .5, (v % 1.) * 1024 - .5
    i, j = math.floor(u), math.floor(v)
    fu, fv = u - i, v - j
    i0, i1, j0, j1 = i & 1023, (i + 1) & 1023, (j & 1023) * 1024, ((j + 1) & 1023) * 1024
    top = data[j0 + i0] * (1 - fu) + data[j0 + i1] * fu
    low = data[j1 + i0] * (1 - fu) + data[j1 + i1] * fu
    return (top * (1 - fv) + low * fv) / 255.


def relief(x, y, z, edge=None):
    """Pebble height in cm at a ground point; mirrors the layer blend in M_Ground."""
    if edge is None:
        edge = smooth(0, 50, relief_edge(x, y))
    if edge <= 0:
        return 0.
    u, v = x / 100., y / 100.
    ha = lookup(height_map('ganges_river_pebbles'), u / TILE['A'], v / TILE['A'])
    hb = lookup(height_map('river_small_rocks'), u / TILE['B'], v / TILE['B'])
    hc = lookup(height_map('brown_mud'), u / TILE['C'], v / TILE['C'])
    a = lookup(height_map('brown_mud'), u / TILE['M1'], v / TILE['M1'])
    c = lookup(height_map('mossy_rock'), u / TILE['M2'], v / TILE['M2'])
    w = (smooth(62, 12, z + (c - .5) * 60), .55, smooth(.44, .6, a) * smooth(0, 45, z))
    k = [w[i] + (ha, hb, hc)[i] * .55 for i in range(3)]
    top = max(k) - .16
    k = [max(k[i] - top, 0) * (1 if w[i] > .01 else 0) for i in range(3)]
    s = sum(k)
    h = (k[0] * ha + k[1] * hb + k[2] * hc) / s
    pool = smooth(0, .1, (c - .52) * 1.1 + (a - .42) * .9 - h * .34) * smooth(4, 16, z) * smooth(130, 80, z)
    h += k[1] / s * ((hb - .37) / .32 - hb)  # the small-rock map only uses a third of its range
    h += (.42 - h) * pool
    return edge * (h - .45) * (k[0] * 8. + k[1] * 6.5 + k[2] * 4.) / s


def strip(x0, x1, step, edge, height):
    """Terrain tile covering edge(x, y) > 0. Normals look one cell past the border, so tiles join cleanly."""
    nx = int(round((x1 - x0) / step)) + 1
    seen = [y for k in range(int((x1 - x0) / 40) + 2) for y in range(-3600, 4000, 20) if edge(min(x1 - 1, x0 + 1 + k * 40), y) > -30]
    first, last = int(min(seen) // step) - 2, int(max(seen) // step) + 2
    ny = last - first + 1
    rows, inside = [], []
    for i in range(-1, nx + 1):
        x = x0 + i * step
        rows.append([height(x, (first + j) * step) for j in range(-1, ny + 1)])
        inside.append([edge(x, (first + j) * step) > 0 for j in range(-1, ny + 1)])
    ids, pos, uv, tri, nrm = {}, [], [], [], []

    def vertex(i, j):
        if (i, j) not in ids:
            ids[i, j] = len(pos)
            x, y = x0 + i * step, (first + j) * step
            pos.append((x, y, rows[i + 1][j + 1]))
            uv.append((x / 100., y / 100.))
            nrm.append((rows[i][j + 1] - rows[i + 2][j + 1], rows[i + 1][j] - rows[i + 1][j + 2], 2 * step))
        return ids[i, j]

    for i in range(nx - 1):
        for j in range(ny - 1):
            if inside[i + 1][j + 1] or inside[i + 2][j + 1] or inside[i + 1][j + 2] or inside[i + 2][j + 2]:
                a, b, c, d = vertex(i, j), vertex(i + 1, j), vertex(i + 1, j + 1), vertex(i, j + 1)
                tri += ((a, b, c), (a, c, d))
    return pos, uv, tri, nrm


def pebble_height(x, y):
    z = ground(x, y)
    return z + relief(x, y, z)


# ---------------------------------------------------------------- stone
def lathe(path, sides, seed, step=2.5, seg=192):
    """Turned stone with a polygonal section. path is (radius, z) from the foot, over the rim, to the centre."""
    o = seed * 41.
    pts, run = [], 0.
    for (r0, z0), (r1, z1) in zip(path, path[1:]):
        n = max(1, int(math.hypot(r1 - r0, z1 - z0) / step))
        for i in range(n):
            pts.append((r0 + (r1 - r0) * i / n, z0 + (z1 - z0) * i / n, run + math.hypot(r1 - r0, z1 - z0) * i / n))
        run += math.hypot(r1 - r0, z1 - z0)
    pts.append((path[-1][0], path[-1][1], run))
    pos, uv, tri = [], [], []
    for j in range(seg + 1):
        ang = 2 * math.pi * (j % seg) / seg
        half = math.pi / sides
        facet = math.cos(half) / math.cos((ang % (2 * half)) - half)
        c, s = math.cos(ang), math.sin(ang)
        for r, z, along in pts:
            q = r * (facet + (1 - facet) * .25)
            x, y = c * q, s * q
            big = noise(x / 34. + o, y / 34., z / 34.)
            mid = noise(x / 12. + o, y / 12., z / 12.)
            cut = 1.1 * mid + .5 * noise(x / 5. + o, y / 5., z / 5.) - 4.5 * smooth(.35, .5, big + .3 * mid)
            q += cut * smooth(0, 14, r)
            pos.append((c * q, s * q, z + .7 * mid * smooth(0, 10, z)))
            uv.append((2 * math.pi * j / seg * .55, along / 100.))
    n = len(pts)
    for j in range(seg):
        for i in range(n - 1):
            a, b = j * n + i, (j + 1) * n + i
            tri += ((a, b, b + 1), (a, b + 1, a + 1))
    return pos, uv, tri


def column(height, radius, seed, broken=False, base=True, capital=True, seg=256, step=5.):
    """Fluted column of stacked drums with worn joints, chips and an optional snapped top."""
    rnd = random.Random(seed)
    o = seed * 37.
    drum_h = 236.
    drums = [(rnd.uniform(-4, 4), rnd.uniform(-4, 4), rnd.uniform(-.035, .035), rnd.uniform(-2, 2))
             for _ in range(int(height / drum_h) + 2)]
    tilt = rnd.uniform(0, 2 * math.pi)
    rows = int(height / step)
    pos, uv, tri = [], [], []

    def skin(ang, z, top):
        k = int(z // drum_h)
        dx, dy, twist, grow = drums[k]
        r = radius * (1 - .09 * (z / 3200.) ** 1.6) + grow
        flute = 1.
        if base and z < 90:
            r *= 1 + .3 * smooth(90, 55, z) + .1 * smooth(38, 28, z)
            flute = smooth(70, 100, z)
        if capital and not broken and z > height - 170:
            r *= 1 + .5 * smooth(height - 150, height - 20, z) ** 1.5
            flute = smooth(height - 130, height - 170, z)
        c, s = math.cos(ang), math.sin(ang)
        x, y = c * r, s * r
        r -= flute * 11 * abs(math.sin((ang + twist) * 10)) ** .75
        dj = min(z % drum_h, drum_h - z % drum_h)
        big = noise(x / 95. + o, y / 95., z / 120.)
        mid = noise(x / 31. + o, y / 31., z / 34.)
        small = noise(x / 11. + o, y / 11., z / 11.)
        r -= 5.5 * math.exp(-(dj / 4.) ** 2)
        # Spalled patches with ragged edges, mostly along the joints
        r -= 9 * smooth(.40, .52, big + .3 * mid + .22 * small + .30 * math.exp(-(dj / 22.) ** 2))
        r -= 7 * smooth(300, 0, z) * smooth(-.5, .7, big + .5 * small)
        r += 1.8 * mid + 1.1 * small
        if broken:
            r -= 16 * smooth(60, 0, top - z) * (1 + mid)
        return c * r + dx, s * r + dy

    for j in range(seg + 1):
        ang = 2 * math.pi * (j % seg) / seg
        top = height
        if broken:
            c, s = math.cos(ang), math.sin(ang)
            top += radius * .75 * math.cos(ang - tilt) + 45 * noise(c * 1.7 + o, s * 1.7, 1) + 16 * noise(c * 5 + o, s * 5, 2)
        for i in range(rows + 1):
            z = top * i / rows
            x, y = skin(ang, z, top)
            pos.append((x, y, z))
            uv.append((ang * radius / 100., z / 100.))
    n = rows + 1
    for j in range(seg):
        for i in range(rows):
            a, b = j * n + i, (j + 1) * n + i
            tri += ((a, b, b + 1), (a, b + 1, a + 1))
    # Closed top, rough where the shaft snapped
    rings = 26
    start = len(pos)
    for j in range(seg + 1):
        x, y, z = pos[(j % seg) * n + rows]
        for k in range(rings + 1):
            f = 1 - (k / rings) ** 1.4
            px, py = x * f, y * f
            pz = z
            if broken:
                pz = height + .75 * (px * math.cos(tilt) + py * math.sin(tilt))
                pz += (z - pz) * f ** 14
                pz += (1 - f ** 14) * (34 * noise(px / 70. + o, py / 70., 7) + 16 * noise(px / 27. + o, py / 27., 8)
                                       + 5 * noise(px / 10. + o, py / 10., 9))
            pos.append((px, py, pz))
            uv.append((px / 100., py / 100.))
    m = rings + 1
    for j in range(seg):
        for k in range(rings):
            a, b = start + j * m + k, start + (j + 1) * m + k
            tri += ((a, b, b + 1), (a, b + 1, a + 1))
    if not base:  # loose drums show their underside too
        start = len(pos)
        for j in range(seg + 1):
            x, y, _ = pos[(j % seg) * n]
            for k in range(rings + 1):
                f = 1 - k / rings
                px, py = x * f, y * f
                pos.append((px, py, (1 - f ** 6) * (12 * noise(px / 60. + o, py / 60., 17) + 6 * noise(px / 21., py / 21., 18))))
                uv.append((px / 100., py / 100.))
        for j in range(seg):
            for k in range(rings):
                a, b = start + j * m + k, start + (j + 1) * m + k
                tri += ((a, b + 1, b), (a, a + 1, b + 1))
    return pos, uv, tri


def block(w, d, h, seed, wear=1., step=7.):
    """Worn stone block standing on z = 0."""
    o = seed * 53.
    half = (w / 2., d / 2., h / 2.)
    rad = 7. * wear
    pos, uv, tri = [], [], []

    def skin(p):
        q = [min(half[k] - rad, max(rad - half[k], p[k])) for k in range(3)]
        n = [p[k] - q[k] for k in range(3)]
        ln = math.sqrt(sum(v * v for v in n)) or 1.
        n = [v / ln for v in n]
        near = sorted(half[k] - abs(p[k]) for k in range(3))[1]  # distance to the closest edge
        big = noise(p[0] / 90. + o, p[1] / 90., p[2] / 90.)
        mid = noise(p[0] / 28. + o, p[1] / 28., p[2] / 28.)
        cut = 1.8 * mid + .8 * noise(p[0] / 9. + o, p[1] / 9., p[2] / 9.)
        cut -= wear * 24 * smooth(.15, .7, big + .4 * mid) * smooth(48, 0, near)
        return tuple(q[k] + n[k] * (rad + cut) + (half[2] if k == 2 else 0) for k in range(3))

    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        nu, nv = max(2, int(2 * half[u] / step)), max(2, int(2 * half[v] / step))
        for sign in (-1, 1):
            start = len(pos)
            for i in range(nu + 1):
                for j in range(nv + 1):
                    p = [0., 0., 0.]
                    p[axis] = sign * half[axis]
                    p[u] = -half[u] + 2 * half[u] * i / nu
                    p[v] = -half[v] + 2 * half[v] * j / nv
                    pos.append(skin(p))
                    uv.append((p[u] / 100., p[v] / 100.))
            for i in range(nu):
                for j in range(nv):
                    a = start + i * (nv + 1) + j
                    b = a + nv + 1
                    if sign > 0:
                        tri += ((a, b, b + 1), (a, b + 1, a + 1))
                    else:
                        tri += ((a, b + 1, b), (a, a + 1, b + 1))
    return pos, uv, tri


# ---------------------------------------------------------------- output
def write_glb(path, mesh, name):
    """Uses the mesh's own normals if it has any, else smooth ones welded by position so seams stay invisible."""
    pos, uv, tri = mesh[:3]
    weld, ids = {}, []
    if len(mesh) > 3:
        ids, acc = range(len(pos)), mesh[3]
    else:
        for x, y, z in pos:
            ids.append(weld.setdefault((round(x, 2), round(y, 2), round(z, 2)), len(weld)))
        acc = [[0., 0., 0.] for _ in range(len(weld))]
    for a, b, c in tri if len(mesh) == 3 else ():
        ax, ay, az = pos[a]
        bx, by, bz = pos[b]
        cx, cy, cz = pos[c]
        ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
        n = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        for k in (a, b, c):
            t = acc[ids[k]]
            t[0] += n[0]
            t[1] += n[1]
            t[2] += n[2]
    fp, fn, fu, ix = array.array('f'), array.array('f'), array.array('f'), array.array('I')
    for i, (x, y, z) in enumerate(pos):
        nx, ny, nz = acc[ids[i]]
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.
        fp.extend((x / 100., z / 100., y / 100.))  # glTF is Y up, metres; swapping Y and Z mirrors the winding
        fn.extend((nx / ln, nz / ln, ny / ln))
        fu.extend(uv[i])
    for a, b, c in tri:
        ix.extend((a, c, b))
    blobs = [fp.tobytes(), fn.tobytes(), fu.tobytes(), ix.tobytes()]
    views, at = [], 0
    for k, b in enumerate(blobs):
        views.append(dict(buffer=0, byteOffset=at, byteLength=len(b), target=34963 if k == 3 else 34962))
        at += len(b)
    n = len(pos)
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)],
               meshes=[dict(name=name, primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3)])],
               buffers=[dict(byteLength=at)], bufferViews=views,
               accessors=[dict(bufferView=0, componentType=5126, count=n, type='VEC3',
                               min=[min(fp[k::3]) for k in range(3)], max=[max(fp[k::3]) for k in range(3)]),
                          dict(bufferView=1, componentType=5126, count=n, type='VEC3'),
                          dict(bufferView=2, componentType=5126, count=n, type='VEC2'),
                          dict(bufferView=3, componentType=5125, count=len(ix), type='SCALAR')])
    head = json.dumps(doc).encode()
    head += b' ' * (-len(head) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + at))
        f.write(struct.pack('<I4s', len(head), b'JSON') + head)
        f.write(struct.pack('<I4s', at, b'BIN\0'))
        for b in blobs:
            f.write(b)
