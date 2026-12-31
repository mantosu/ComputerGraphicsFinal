"""Looks for things one runs into without seeing them. Run inside Unreal Editor 5.6: ue_tool.ps1 what_stops.py -Marker 'SIOFRA looked everywhere'

Goes through the levels one walks in, names everything solid that is not a piece of the scenery build_journey.py made solid on purpose, and then pushes a body as wide as
the visitor (32 cm) through the places below, a step at a time, and names what it meets above the height of a step.
"""
import collections
import sys

import unreal as ue

ROOT = ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())
sys.path.insert(0, ROOT + 'Scripts')
import build_journey as j  # noqa: E402

# level: x from, to; y from, to: open ground, where nothing at all may stand in the way
OPEN = {'L_SiofraAncestorGate': (-700, 1460, -190, 190), 'L_SiofraAncestorRoad': (0, 0, 0, 0), 'L_SiofraSlice': (0, 0, 0, 0)}
STEP, WIDE, TALL, OVER = 40, 32., 90., 58.  # cm; the visitor climbs what is lower than OVER


def look(level):
    if not j.levels.load_level('/Game/Maps/' + level):
        raise RuntimeError('level missing: ' + level)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    for a in j.actors.get_all_level_actors():
        for part in a.get_components_by_class(ue.PrimitiveComponent):
            how = part.get_collision_enabled()
            if how == ue.CollisionEnabled.NO_COLLISION or part.get_collision_response_to_channel(ue.CollisionChannel.ECC_PAWN) != ue.CollisionResponseType.ECR_BLOCK:
                continue
            if isinstance(part, ue.StaticMeshComponent) and part.static_mesh and j.stops(a, part, part.static_mesh):
                continue
            middle, half = a.get_actor_bounds(False)
            ue.log('SIOFRA solid, but not on purpose, in %s: %s (%s, %s) round %d %d %d, half as big as %d %d %d' % (
                level, a.get_actor_label(), part.get_class().get_name(), part.get_collision_profile_name(), middle.x, middle.y, middle.z, half.x, half.y, half.z))
    x0, x1, y0, y1 = OPEN[level]
    met = collections.defaultdict(list)
    for x in range(x0, x1, STEP):
        for y in range(y0, y1, STEP):
            down = ue.SystemLibrary.line_trace_single(world, ue.Vector(x, y, 260), ue.Vector(x, y, -300), ue.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], ue.DrawDebugTrace.NONE, True)
            floor = down.to_tuple()[4].z if down else 0.
            at = ue.Vector(x, y, floor + OVER + TALL)
            hit = ue.SystemLibrary.capsule_trace_single_by_profile(world, at, ue.Vector(x + 1, y, at.z), WIDE, TALL, 'Pawn', True, [], ue.DrawDebugTrace.NONE, True)
            if hit:
                who = hit.to_tuple()[9]
                met[who.get_actor_label() if who else '?'].append((x, y))
    for who, places in met.items():
        ue.log('SIOFRA in the way in %s: %s at %d places, x %d to %d, y %d to %d' % (
            level, who, len(places), min(p[0] for p in places), max(p[0] for p in places), min(p[1] for p in places), max(p[1] for p in places)))


for one in OPEN:
    look(one)
ue.log('SIOFRA looked everywhere')
