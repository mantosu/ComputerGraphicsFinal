"""Looks for things one runs into without seeing them. Run inside Unreal Editor 5.6: ue_tool.ps1 what_stops.py -Marker 'SIOFRA looked everywhere'

Goes through the levels one walks in, names everything solid that is not a piece of the scenery build_journey.py made solid on purpose, and then pushes a body as wide as
the visitor (32 cm) through the places below, a step at a time, and names what it meets above the height of a step.
"""
import collections
import json
import sys

import unreal as ue

ROOT = ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())
sys.path.insert(0, ROOT + 'Scripts')
import build_journey as j  # noqa: E402

# level: x from, to; y from, to: open ground, where nothing at all may stand in the way
OPEN = {'L_SiofraAncestorGate': (-700, 1460, -190, 190), 'L_SiofraAncestorRoad': (0, 0, 0, 0), 'L_SiofraSlice': (0, 0, 0, 0)}
REALM = 'L_SiofraRealm_'
BARE = []  # places on the ways without ground: level, x, y, z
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
    met = collections.defaultdict(list)
    if level.startswith(REALM):
        # Along the ways through the realm, main and side; realm_place.py says where they run
        with open(ROOT + 'SourceAssets/generated/realm_places.json') as f:
            ways = json.load(f)[level[len(REALM):]]['walk']
        bare = 0
        for x, y, z in ways:
            down = ue.SystemLibrary.line_trace_single_for_objects(world, ue.Vector(x, y, z + 180), ue.Vector(x, y, z - 300), [ue.ObjectTypeQuery.OBJECT_TYPE_QUERY1], True, [], ue.DrawDebugTrace.NONE, True)
            if not down:
                bare += 1
                BARE.append((level, x, y, z))
            at = ue.Vector(x, y, (down.to_tuple()[4].z if down else z) + OVER + TALL)
            hit = ue.SystemLibrary.capsule_trace_single_by_profile(world, at, ue.Vector(x + 1, y, at.z), WIDE, TALL, 'Pawn', True, [], ue.DrawDebugTrace.NONE, True)
            if hit:
                who = hit.to_tuple()[9]
                met[who.get_actor_label() if who else '?'].append((x, y))
        ue.log('SIOFRA %s: %d places looked at, %d without ground' % (level, len(ways), bare))
    x0, x1, y0, y1 = OPEN.get(level, (0, 0, 0, 0))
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
        if not places:
            continue
        ue.log('SIOFRA in the way in %s: %s at %d places, x %d to %d, y %d to %d' % (
            level, who, len(places), min(p[0] for p in places), max(p[0] for p in places), min(p[1] for p in places), max(p[1] for p in places)))


def fill(level):
    """Forgets the bare places that have ground in this level."""
    if not j.levels.load_level('/Game/Maps/' + level):
        raise RuntimeError('level missing: ' + level)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    # With a ball of 8 cm: a line goes through just where two tiles of the land meet, nobody's foot does
    BARE[:] = [p for p in BARE if not ue.SystemLibrary.sphere_trace_single_for_objects(
        world, ue.Vector(p[1], p[2], p[3] + 180), ue.Vector(p[1], p[2], p[3] - 300), 8., [ue.ObjectTypeQuery.OBJECT_TYPE_QUERY1], True, [], ue.DrawDebugTrace.NONE, True)]


ue.SystemLibrary.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')  # a mesh that is still being made stops nothing
ALL = [REALM + part for part in ('Hollow', 'Reeds', 'Wrecks', 'Steles', 'Village', 'Roots', 'Disc')]
for one in list(OPEN) + ALL:
    look(one)
# Where two levels meet the ground is only in one of them: what is bare in all of them is a hole
for one in ALL + ['L_SiofraSlice']:
    if BARE:
        fill(one)
ue.log('SIOFRA holes in the ground of all levels together: %d' % len(BARE))
for one, x, y, z in BARE[:40]:
    ue.log('SIOFRA hole near %s: %d %d %d' % (one, x, y, z))
ue.log('SIOFRA looked everywhere')
