"""Generate the slice meshes in parallel processes. Usage: python make_slice_meshes.py [name ...]

Runs with the Python that ships with Unreal; writes SourceAssets/generated/*.glb.
"""
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import boss_mesh
import cleft_mesh
import colossus_mesh
import dragon_mesh
import marsh_mesh
import ruin_mesh
import slice_mesh as g
import twin_mesh

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'SourceAssets', 'generated')
# These come from cg_mesh.py, gate_mesh.py, court_mesh.py, realm_mesh.py and arms_mesh.py, which need numpy
ELSEWHERE = ('SM_GateCave', 'SM_Way', 'SM_GateArch', 'SM_GateRoot', 'SM_Stairs', 'SM_FirePillar', 'SM_Great', 'SM_Trunk', 'SM_Tree', 'SM_HornRemains', 'SM_Realm', 'SM_Arm')

# Each finer layer lies on top; the coarser one dips under it to avoid z-fighting.
def far(x, y):
    # Behind the cleft lies the ground of the paved road (SM_Way in cg_mesh.py); this one goes down under it
    return g.ground(x, y, fine=False) - 60 * g.smooth(20, 160, g.near_edge(x, y)) - 1500 * g.smooth(18150, 18900, x)


def near(x, y):
    return g.ground(x, y) - 14 * g.smooth(5, 45, g.relief_edge(x, y))


BRAZIER = [(62, 0), (62, 22), (52, 28), (50, 44), (36, 54), (31, 80), (28, 230), (33, 246), (40, 250), (40, 262),
           (34, 270), (46, 285), (74, 318), (82, 336), (82, 352), (74, 354), (66, 340), (40, 318), (.5, 308)]

JOBS = dict(
    SM_Brazier=lambda: g.lathe(BRAZIER, 8, 6),
    SM_GroundFar=lambda: g.grid(4000, 26000, -7200, 5600, 70, far),
    SM_ColumnA=lambda: g.column(3200, 165, 1),
    SM_ColumnB=lambda: g.column(3200, 160, 2),
    SM_ColumnBrokenA=lambda: g.column(1350, 165, 3, broken=True),
    SM_ColumnBrokenB=lambda: g.column(560, 165, 4, broken=True),
    SM_Drum=lambda: g.column(620, 158, 5, broken=True, base=False),
    SM_Lintel=lambda: g.block(1900, 400, 240, 1, step=9.),
    SM_Plinth=lambda: g.block(500, 500, 70, 2),
    SM_PavingA=lambda: g.block(420, 330, 46, 12, 1.1, 5.),
    SM_PavingB=lambda: g.block(330, 300, 44, 13, 1.5, 5.),
    SM_AshlarA=lambda: g.block(236, 128, 98, 14, 1.0, 4.),
    SM_AshlarB=lambda: g.block(172, 128, 98, 15, 1.3, 4.),
    SM_BlockA=lambda: g.block(210, 120, 95, 3, 1.4, 4.),
    SM_BlockB=lambda: g.block(130, 110, 60, 4, 1.6, 4.),
    SM_BlockC=lambda: g.block(75, 50, 42, 5, 1.2, 2.5),
    SM_BossPost=lambda: g.lathe([(34, 0), (31, 150), (29, 250), (36, 258), (36, 276), (24, 292), (.5, 300)], 4, 21),
    SM_CarrierBeam=lambda: g.block(1260, 190, 170, 31, 1.7, 6.),
    **cleft_mesh.MESHES, **boss_mesh.MESHES, **colossus_mesh.MESHES, **dragon_mesh.MESHES, **twin_mesh.MESHES, **ruin_mesh.MESHES, **marsh_mesh.MESHES)


def cut(span, count, i):
    w = (span[1] - span[0]) / count
    return span[0] + i * w, span[0] + (i + 1) * w


for _i in range(5):
    JOBS['SM_Near_%d' % _i] = lambda i=_i: g.strip(*cut(g.NEAR, 5, i), 10., g.near_edge, near)
for _i in range(24):
    JOBS['SM_Pebbles_%02d' % _i] = lambda i=_i: g.strip(*cut(g.RELIEF, 24, i), 2.5, g.relief_edge, g.pebble_height)


def run(name):
    t = time.time()
    mesh = JOBS[name]()
    g.write_glb(os.path.join(OUT, name + '.glb'), mesh, name)
    return '%s verts=%d tris=%d %.1fs' % (name, len(mesh[0]), len(mesh[2]), time.time() - t)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if not sys.argv[1:]:  # a full run also clears out meshes that no longer exist
        for old in os.listdir(OUT):
            if old.endswith('.glb') and old[:-4] not in JOBS and not old.startswith(ELSEWHERE):
                os.remove(os.path.join(OUT, old))
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(run, sys.argv[1:] or JOBS):
            print(line)
