"""Three models for the film of the Ancestor Spirit that need numpy: python -E -P cg_mesh.py [name ...] writes SourceAssets/generated/<name>.glb

SM_SkullHorns   the skull that glows at the end of the road, with the Ancestor's own antlers on it
SM_GateCave     the cave with the gate of mist: a hall that narrows to a gap between curtains of flowstone and widens again behind it
SM_Way          the ground under the paved road
Unreal's axes, cm.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import slice_mesh as g  # noqa: E402
import stag_antlers as sa  # noqa: E402
import stag_look as sl  # noqa: E402

OUT = os.path.join(HERE, '..', 'SourceAssets', 'generated')
_v = np.random.default_rng(12).uniform(-1, 1, (64, 64, 64))
step = sa.step


def noise(x, y, z):
    """Value noise in -1..1 for arrays."""
    p = np.stack(np.broadcast_arrays(x, y, z), -1)
    i = np.floor(p).astype(int)
    f = p - i
    f = f * f * (3 - 2 * f)
    res = 0.
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = np.abs(1 - a - f[..., 0]) * np.abs(1 - b - f[..., 1]) * np.abs(1 - c - f[..., 2])
                res = res + w * _v[(i[..., 0] + a) % 64, (i[..., 1] + b) % 64, (i[..., 2] + c) % 64]
    return res


# ---------------------------------------------------------------- the skull
def melt(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


def carve(a, b, k):
    return -melt(-a, b, k)


def skull():
    """(points, triangles) of a stag's skull. cm in life size; nose towards -y, x to its left, z up, the antlers stand at (+-6.8, -1, 9)."""
    cell, lo, hi = .32, np.array((-12., -41., -16.)), np.array((12., 15., 14.))
    x, y, z = np.meshgrid(*(np.arange(lo[k], hi[k], cell) for k in range(3)), indexing='ij')
    ax = np.abs(x)
    p = np.stack([ax, y, z], -1)

    def egg(c, r):
        q = (p - c) / r
        n = np.linalg.norm(q, axis=-1)
        return n * (n - 1) / np.maximum(np.linalg.norm(q / r, axis=-1), 1e-6)

    def rod(a, b, ra, rb):
        a, b = np.array(a, float), np.array(b, float)
        t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + t * (rb - ra))
    d = egg((0, 3, 4.5), (6.4, 9.5, 6.6))
    d = melt(d, egg((0, -5.5, 5.4), (7.4, 6.5, 4.6)), 3)          # the brow
    d = melt(d, rod((1.2, -9, 3), (.6, -29, -3.2), 4.4, 2.7), 3)  # the long face
    d = melt(d, rod((1.1, -28, -4), (.7, -37.5, -6.2), 2.1, 1.), 2)
    d = melt(d, rod((3.6, -9, -3.6), (2.3, -25, -6.3), 1.9, 1.5), 1.6)  # the upper teeth sit in this
    d = melt(d, rod((7.4, 1, -.6), (8., -7.5, -1.6), 1.1, 1.2), 1.4)    # the arch below the eye
    d = melt(d, rod((8., -7.5, -1.6), (4.4, -16.5, -2.), 1.2, 1.5), 1.4)
    d = melt(d, rod((6.9, -1, 7.), (8.4, -1.5, 11.5), 2.4, 2.9), 2)     # what carries the antler
    d = melt(d, egg((0, 12, 1), (3.4, 2.6, 2.8)), 2)
    jaw = melt(rod((6., 2, -1.5), (5.2, 1.5, -10), 1.5, 2.3), rod((5.2, 1.5, -10.2), (2.6, -14, -11.6), 1.9, 1.5), 2)
    jaw = melt(jaw, rod((2.6, -14, -11.6), (.9, -33, -10.6), 1.5, 1.1), 2)
    d = np.minimum(d, jaw)
    for k in range(7):  # teeth
        y0 = -10.5 - 2.1 * k
        d = np.minimum(d, egg((3.7 - .2 * k, y0, -6.1 - .30 * k), (1.1, .95, 1.6)))
        d = np.minimum(d, egg((3.5 - .2 * k, y0 + .9, -9.4 - .05 * k), (1., .9, 1.5)))
    d = carve(d, egg((8.3, -8.6, 2.9), (3.6, 3.7, 3.5)), 1.1)     # the eye
    d = carve(d, egg((0, -31.5, -.6), (1.9, 6.6, 2.3)), 1.)       # the nose
    d = carve(d, egg((4.9, -16.2, 1.4), (1.3, 3., 1.2)), .7)      # the gap in front of the eye that deer have
    d = d + .28 * noise(x / 5, y / 5, z / 5) + .10 * noise(x / 1.4, y / 1.4, z / 1.4)
    return sa.surface(d, lo)


def skull_horns(scale=2.6):
    """In one: uv holds (light, groove); bone is told from antler by a light below zero."""
    p, t = skull()
    p = sa.smooth(p, t, 1)
    n = sl.normals(p, t)
    depth = np.clip(noise(p[:, 0] / 2.2, p[:, 1] / 7., p[:, 2] / 2.2) * 1.4 - .3, 0, 1)
    q, tris, light, groove, _, _ = sa.solid(sa.antlers(np.random.default_rng(5)), np.random.default_rng(6))
    qn = sl.normals(q, tris)
    q = (q - (0, -61, sa.TOP)) + (0, -1.5, 11.)
    pos, nrm = np.vstack([p, q]) * scale, np.vstack([n, qn])
    # The chin lies on the stone, the brow leans back a little: nose down by 16 degrees
    a = np.radians(16.)
    turn = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    pos, nrm = pos @ turn.T, nrm @ turn.T
    pos[:, 2] -= pos[:len(p), 2].min()
    uv = np.vstack([np.stack([np.full(len(p), -1.), depth], 1), np.stack([light, groove], 1)])
    # x to its left and y to its tail become Unreal's: it looks along -x, its left is +y ... seen from the front that is the picture's right
    pos, nrm = (np.stack([v[:, 1], v[:, 0], v[:, 2]], 1) for v in (pos, nrm))
    tri = np.vstack([t, tris + len(p)])[:, ::-1]
    print('skull %d, antlers %d triangles, %.0f cm wide, %.0f high' % (len(t), len(tris), np.ptp(pos[:, 1]), pos[:, 2].max()))
    return pos.tolist(), uv.tolist(), tri.tolist(), nrm.tolist()


# ---------------------------------------------------------------- the cave with the gate
GATE = 1500.  # where it is narrowest


def cave_size(x):
    """Half width and height of the cave at x."""
    near, far = step(300, GATE - 60, x), step(GATE + 120, GATE + 1300, x)
    return 1500 - 1070 * near + 700 * far, 1250 - 330 * near + 500 * far


def gate_cave():
    along, around = 620, 460
    x = np.concatenate([np.linspace(-1700, 700, 170, endpoint=False), np.linspace(700, 2100, 330, endpoint=False), np.linspace(2100, 4200, 120)])
    a = np.linspace(0, np.pi, around)
    x, a = np.meshgrid(x, a, indexing='ij')
    w, h = cave_size(x)
    c, s = np.cos(a), np.sin(a)
    y, z = w * np.sign(c) * np.abs(c) ** .62, h * s ** .72 - 60
    wide = 1 + .22 * noise(x / 520, 3.3, np.sign(c) * 2.) * np.abs(c)
    y = y * wide
    # Flowstone: everything on it runs downwards
    big = noise(x / 400, y / 400, z / 900 + 9)
    folds = 1 - np.abs(noise(x / 92 + .5 * big, y / 92, z / 1500 + 3)) * 2.2
    fine = 1 - np.abs(noise(x / 34, y / 34, z / 700 + 5)) * 2.
    grain = noise(x / 13, y / 13, z / 60)
    out = 120 * big + 62 * folds + 20 * fine + 5 * grain
    side = np.stack([np.zeros_like(c), c, .55 * s], -1)
    side /= np.linalg.norm(side, axis=-1, keepdims=True)
    # Where the hall closes in, the rock faces the visitor
    lean = np.gradient(w, axis=0) / np.maximum(np.gradient(x, axis=0), 1e-6)
    side[..., 0] = np.clip(-lean, -1.2, 1.2)
    side /= np.linalg.norm(side, axis=-1, keepdims=True)
    p = np.stack([x, y, z], -1) - side * out[..., None]
    n, m = p.shape[:2]
    k = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel()
    tri = np.vstack([np.stack([k, k + m, k + m + 1], 1), np.stack([k, k + m + 1, k + 1], 1)])
    p = p.reshape(-1, 3)
    normal = sl.normals(p, tri)
    middle = np.stack([p[:, 0], np.zeros(len(p)), np.full(len(p), 350.)], 1)
    if ((middle - p) * normal).sum(1).mean() < 0:  # it is seen from inside
        tri, normal = tri[:, ::-1], -normal
    print('cave %d triangles' % len(tri))
    return p.tolist(), (p[:, :2] / 100).tolist(), tri.tolist(), normal.tolist()


# ---------------------------------------------------------------- the ground of the road
def rise(x):
    """The road climbs a little to where the skull lies."""
    return 90 + 130 * step(600, 3100, x)


def way_height(x, y):
    d = np.maximum(np.abs(y) - 560, 0)
    bank = 34 * step(0, 260, d) + 30 * step(300, 1500, d)
    h = rise(x) - 9 + bank * (1 + .5 * noise(x / 400, y / 400, 3.)) + (2 + 9 * step(0, 300, d)) * noise(x / 110, y / 110, 1.) + (1 + 3 * step(0, 300, d)) * noise(x / 37, y / 37, 2.)
    edge = 3700 + 160 * noise(x * 0 + 5, y / 260, 4.) - .05 * np.abs(y)
    return h - 1500 * step(edge, edge + 900, x) - 900 * step(3000, 4400, np.abs(y))  # and behind it there is only sky


def way():
    x, y = np.arange(-1600, 4700, 16.), np.arange(-4300, 4301, 20.)
    x, y = np.meshgrid(x, y, indexing='ij')
    n, m = x.shape
    p = np.stack([x, y, way_height(x, y)], -1).reshape(-1, 3)
    k = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel()
    tri = np.vstack([np.stack([k, k + m, k + m + 1], 1), np.stack([k, k + m + 1, k + 1], 1)])
    print('way %d triangles' % len(tri))
    return p.tolist(), (p[:, :2] / 100).tolist(), tri.tolist(), sl.normals(p, tri).tolist()


MESHES = dict(SM_SkullHorns=skull_horns, SM_GateCave=gate_cave, SM_Way=way)


def look(name, mesh):
    p, n = np.array(mesh[0]), np.array(mesh[3])
    if name == 'SM_SkullHorns':
        views = [((0, 1, 0), (0, 0, 1), (-260, -10, 260, 330), 2.), ((1, 0, 0), (0, 0, 1), (-160, -10, 220, 330), 2.), ((0, 1, 0), (0, 0, 1), (-45, -5, 45, 80), 7.), ((.8, -.6, 0), (0, 0, 1), (-90, -5, 90, 80), 7.)]
        imgs = [sl.picture(p, n, r, u, box, k, spread=2) for r, u, box, k in views]
        sl.save(os.path.join(sl.OUT, 'skull.png'), sl.side_by_side(imgs))
    if name == 'SM_GateCave':
        q = p[(p[:, 0] < 1700) & (p[:, 2] > -80)]
        f = n[(p[:, 0] < 1700) & (p[:, 2] > -80)]
        far = 1. / np.maximum(q[:, 0] + 700, 60) * 700  # as from the hall
        flat = np.stack([q[:, 1] * far, -q[:, 0], q[:, 2] * far], 1)
        sl.save(os.path.join(sl.OUT, 'cave.png'), sl.picture(flat, np.stack([f[:, 1], -f[:, 0], f[:, 2]], 1), (1, 0, 0), (0, 0, 1), (-700, -60, 700, 640), 1., spread=3))


if __name__ == '__main__':
    for name in sys.argv[1:] or MESHES:
        mesh = MESHES[name]()
        look(name, mesh)
        g.write_glb(os.path.join(OUT, name + '.glb'), mesh, name)
        print(name, '%.0f MB' % (os.path.getsize(os.path.join(OUT, name + '.glb')) / 1e6))
