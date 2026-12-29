"""Which things of L_AldrethWakes stand on a ray? Changes nothing. The ray comes from mirror_who.py, through the environment: SIOFRA_RAY="x y z x y z" (two points).

Run with UnrealEditor-Cmd Siofra.uproject -run=pythonscript -script=<this file>; look for WHO in the log.
"""
import os

import unreal as ue

ax, ay, az, bx, by, bz = (float(v) for v in os.environ['SIOFRA_RAY'].split())
ue.get_editor_subsystem(ue.LevelEditorSubsystem).load_level('/Game/Maps/L_AldrethWakes')


NEAR = float(os.environ.get('SIOFRA_NEAR', '0'))  # cm by which a thing may miss the ray and still be named


def meets(low, high):
    lo, hi = 0., 1.
    for a, b, p, q in ((ax, bx, low.x - NEAR, high.x + NEAR), (ay, by, low.y - NEAR, high.y + NEAR), (az, bz, low.z - NEAR, high.z + NEAR)):
        if abs(b - a) < 1e-6:
            if not p <= a <= q:
                return None
            continue
        s, t = sorted(((p - a) / (b - a), (q - a) / (b - a)))
        lo, hi = max(lo, s), min(hi, t)
    return lo if lo <= hi else None


rows = []
for a in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
    for c in a.get_components_by_class(ue.MeshComponent):
        if isinstance(c, ue.InstancedStaticMeshComponent):
            box = c.static_mesh.get_bounding_box()
            for i in range(c.get_instance_count()):
                t = c.get_instance_transform(i, True)
                corners = [t.transform_location(ue.Vector(x, y, z)) for x in (box.min.x, box.max.x) for y in (box.min.y, box.max.y) for z in (box.min.z, box.max.z)]
                low = ue.Vector(*(min(getattr(q, k) for q in corners) for k in 'xyz'))
                high = ue.Vector(*(max(getattr(q, k) for q in corners) for k in 'xyz'))
                at = meets(low, high)
                if at is not None:
                    rows.append((at, a.get_actor_label(), c.static_mesh.get_name(), i, low, high))
        else:
            o, e, _ = ue.SystemLibrary.get_component_bounds(c)
            at = meets(o - e, o + e)
            if at is not None:
                name = c.static_mesh.get_name() if isinstance(c, ue.StaticMeshComponent) and c.static_mesh else c.get_name()
                rows.append((at, a.get_actor_label(), name, -1, o - e, o + e))
for at, label, mesh, i, low, high in sorted(rows, key=lambda r: r[0])[:60]:
    ue.log('WHO %.2f %s (%s, %d)  x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f' % (at, label, mesh, i, low.x, high.x, low.y, high.y, low.z, high.z))
ue.log('WHO done, %d' % len(rows))
