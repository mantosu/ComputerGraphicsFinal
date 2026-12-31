"""Runs inside Unreal (ue_tool.ps1). Brings Shadow Stag down from 1.93 million triangles to a number that can be animated.
stag_look.py thin writes Saved/Stag/full.bin; this writes Saved/Stag/thin.bin, both as
uint32 points, uint32 triangles, float32 position[3] per point (cm), float32 uv[2] per point (full) or per corner (thin), uint32 triangle[3].
"""
import array
import os
import struct
import time

import unreal as ue

OUT = os.path.join(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()), 'Stag')
TARGET = 260000


def pick(res, kind):
    return next(r for r in (res if isinstance(res, tuple) else (res,)) if isinstance(r, kind))


def main():
    t0 = time.time()

    def say(words):
        print('SIOFRA %5.1f s  %s' % (time.time() - t0, words))
    with open(os.path.join(OUT, 'full.bin'), 'rb') as f:
        n, m = struct.unpack('<II', f.read(8))
        p, u, t = array.array('f'), array.array('f'), array.array('I')
        p.fromfile(f, n * 3)
        u.fromfile(f, n * 2)
        t.fromfile(f, m * 3)
    buffers = ue.GeometryScriptSimpleMeshBuffers()
    buffers.set_editor_property('vertices', [ue.Vector(*q) for q in zip(p[::3], p[1::3], p[2::3])])
    buffers.set_editor_property('uv0', [ue.Vector2D(*q) for q in zip(u[::2], u[1::2])])
    buffers.set_editor_property('triangles', [ue.IntVector(*q) for q in zip(t[::3], t[1::3], t[2::3])])
    say('read %d points, %d triangles' % (n, m))
    dyn = ue.new_object(ue.DynamicMesh)
    ue.GeometryScript_MeshEdits.append_buffers_to_mesh(dyn, buffers)
    q = ue.GeometryScript_MeshQueries
    say('mesh: %d points, %d triangles' % (q.get_vertex_count(dyn), dyn.get_triangle_count()))
    weld = ue.GeometryScriptWeldEdgesOptions()
    weld.set_editor_property('tolerance', 1e-5)
    ue.GeometryScript_MeshRepair.weld_mesh_edges(dyn, weld)
    say('welded: %d points' % q.get_vertex_count(dyn))
    ue.GeometryScript_MeshSimplification.apply_simplify_to_triangle_count(dyn, TARGET, ue.GeometryScriptSimplifyMeshOptions())
    lists = ue.GeometryScript_List
    pos = lists.convert_vector_list_to_array(pick(q.get_all_vertex_positions(dyn, False), ue.GeometryScriptVectorList))
    tri = lists.convert_triangle_list_to_array(pick(q.get_all_triangle_indices(dyn, False), ue.GeometryScriptTriangleList))
    say('thinned: %d points, %d triangles' % (len(pos), len(tri)))
    uv = array.array('f')
    for i in range(len(tri)):
        for c in [r for r in q.get_triangle_u_vs(dyn, 0, i) if isinstance(r, ue.Vector2D)]:
            uv.extend((c.x, c.y))
    with open(os.path.join(OUT, 'thin.bin'), 'wb') as f:
        f.write(struct.pack('<II', len(pos), len(tri)))
        array.array('f', [v for a in pos for v in (a.x, a.y, a.z)]).tofile(f)
        uv.tofile(f)
        array.array('I', [v for a in tri for v in (a.x, a.y, a.z)]).tofile(f)
    say('stag thinned, %d uv corners' % (len(uv) // 2))


main()
