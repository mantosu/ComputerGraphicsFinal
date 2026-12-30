"""What the two gates of mist stand in. Needs numpy: python -E gate_mesh.py [name ...]

SM_GateArch      a doorway of worn ashlar across the cleft, for the blue mist; its sides run into the rock
SM_GateRoot      a curtain of flowstone with an arched hole, for the golden mist in the cave
Unreal's axes, cm. The doorways are walked through along x; build_gate.py draws the mist into the same outlines.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cg_mesh as cm  # noqa: E402
import slice_mesh as g  # noqa: E402
import stag_antlers as sa  # noqa: E402
import stag_look as sl  # noqa: E402

noise, step = cm.noise, cm.step
ARCH = (230., 460.)  # half width of the doorway, and where its round top begins
ROOT = (285., 700.)  # half width and height of the hole in the curtain


def grid(lo, hi, cell):
    return np.meshgrid(*(np.arange(a, z, cell) for a, z in zip(lo, hi)), indexing='ij')


def mesh_of(d, lo, cell, times=1):
    p, tri = sa.surface(d.astype('f4'), np.array(lo, float))
    p = sa.smooth(np.array(lo) + (p - lo) * (cell / sa.CELL), tri, times)  # surface() counts in cells of its own size
    c = p[tri]
    if np.einsum('ij,ij->', c[:, 0], np.cross(c[:, 1], c[:, 2])) < 0:
        tri = tri[:, ::-1]
    n = sl.normals(p, tri)
    return p, tri, n


def joints(u, wide):
    """cm to the nearest joint of stones so wide."""
    m = u % wide
    return np.minimum(m, wide - m)


def arch():
    cell, lo, hi = 4.5, (-126., -660., -170.), (126., 660., 1010.)
    x, y, z = grid(lo, hi, cell)
    ax, ay = np.abs(x), np.abs(y)
    half, spring = ARCH
    hole = np.where(z < spring, ay - half, np.hypot(y, z - spring) - half)
    row = np.floor(z / 96.)
    groove = 6. * np.exp(-(np.minimum(joints(z, 96.), joints(y + 118. * (row % 2) + 23. * row, 236.)) / 4.5) ** 2)
    top = 880 + 60 * noise(y / 210, 3.1, 0.) + 34 * noise(y / 70, 1.7, 0.) - 210 * step(140, 560, y)
    d = np.maximum.reduce([ax - 62 + groove, z - top])
    # Pillars and the round of the arch stand out from the wall
    turn = np.arctan2(z - spring, y) * (half + 50)
    ring = 6. * np.exp(-(np.where(z < spring, joints(z, 96.), joints(turn, 73.)) / 4.5) ** 2)
    d = np.minimum(d, np.maximum(ax - 98 + ring, np.abs(hole - 52) - 46))
    d = np.minimum(d, np.maximum(ax - 78, np.abs(hole - 106) - 12))
    d = np.minimum(d, np.maximum.reduce([ax - 112, np.abs(hole - 56) - 60, z - 74]))
    d = np.minimum(d, np.maximum.reduce([ax - 109, np.abs(hole - 52) - 58, np.abs(z - spring + 12) - 20]))
    d = np.minimum(d, np.maximum.reduce([ax - 114, ay - 30 - .10 * (z - 680), np.abs(z - 742) - 62]))      # the keystone
    d = np.minimum(d, np.maximum.reduce([ax - 104, np.abs(z - 826) - 22, z - top - 10]))                   # a ledge, gone where the wall is
    d = np.maximum(d, -(hole + 1.5 * noise(x / 20, y / 20, z / 20)))
    big, mid = noise(x / 88 + 5, y / 88, z / 88), noise(x / 30, y / 30, z / 30 + 4)
    d = d + 2.6 * mid + 1.3 * noise(x / 11, y / 11, z / 11) + 17 * step(.34, .62, big + .4 * mid) * step(40, 78, ax)  # what stands out has been knocked about
    p, tri, n = mesh_of(d, lo, cell)
    return p, tri, n


def root():
    cell, lo, hi = 6.5, (-215., -770., -140.), (215., 770., 1210.)
    x, y, z = grid(lo, hi, cell)
    ax, ay = np.abs(x), np.abs(y)
    wide, high = ROOT
    big = noise(y / 170, z / 420, 7.7)
    hole = np.where(z > 0, (np.hypot(y / wide, z / high) - 1) * wide, ay - wide) + 26 * big
    way = y + 60 * big + .35 * x
    folds = 1 - np.abs(noise(way / 50, x / 90, z / 1300 + 2)) * 2.2
    fine = 1 - np.abs(noise(way / 17, x / 40, z / 700 + 5)) * 2.
    thick = 72 + 30 * big + 34 * folds + 9 * fine + 70 * step(260, -40, z) - 34 * np.exp(-np.maximum(hole, 0) / 45)  # thins out towards the hole
    d = np.maximum(ax - thick, -(hole + 10 * folds)) * .8
    rng = np.random.default_rng(9)
    for k in range(34):  # it drips from the edge
        at = rng.uniform(-.93, .93)
        y0, z0 = at * wide, high * (1 - at * at) ** .5 + 46
        x0, long, r0 = rng.uniform(-52, 52), rng.uniform(80, 235) * (1 - .45 * abs(at)), rng.uniform(10, 19)
        t = np.clip((z0 - z) / long, 0, 1)
        r = np.hypot(x - x0 - 5 * np.sin(z / 40 + k), y - y0) - r0 * (1 - t) ** .8 - 1.5
        d = cm.melt(d, np.maximum(r, np.maximum(z - z0, z0 - long - z)), 22)
    for k in range(12):  # and grows under it
        side = rng.choice((-1, 1))
        y0, x0, long, r0 = side * rng.uniform(.80, 1.02) * wide, rng.uniform(-120, 120), rng.uniform(50, 190), rng.uniform(16, 32)
        t = np.clip((z + 60) / (long + 60), 0, 1)
        d = cm.melt(d, np.maximum(np.hypot(x - x0, y - y0) - r0 * (1 - t) ** .7 - 2, np.maximum(z - long, -140 - z)), 24)
    d = d + 2.2 * noise(x / 13, y / 13, z / 40)
    return mesh_of(d, lo, cell)


MESHES = dict(SM_GateArch=arch, SM_GateRoot=root)


def main():
    for name in sys.argv[1:] or MESHES:
        p, tri, n = MESHES[name]()
        uv = np.stack([(p[:, 0] + p[:, 1]) / 100, p[:, 2] / 100], 1)
        g.write_glb(os.path.join(cm.OUT, name + '.glb'), (p.tolist(), uv.tolist(), tri.tolist(), n.tolist()), name)
        print(name, len(tri), 'triangles')
        view = [((0, 1, 0), (0, 0, 1), (-700, -150, 700, 1100), .8), ((.75, .66, 0), (0, 0, 1), (-520, -150, 520, 1100), .8)]
        sl.save(os.path.join(sl.OUT, name[3:] + '.png'), sl.side_by_side([sl.picture(p, n, r, u, box, k, spread=2) for r, u, box, k in view]))


if __name__ == '__main__':
    main()
