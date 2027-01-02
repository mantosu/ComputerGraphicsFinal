"""Builds the two kilometres before the bank: one level for each of the seven parts of realm_shape.py and one, L_SiofraRealm_Far, for the mountains between them and the
tower. Run inside Unreal Editor 5.6 after realm_mesh.py, realm_props.py, realm_place.py and build_fight.py; then build_journey.py, which settles what stops a foot.

Sky, water, mist and the light from above are those of the river (build_slice.py); all these levels are shown together with it.
The variable SIOFRA_PARTS (names with commas between them) builds only some of the levels.
"""
import json
import math
import os
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import build_ancestor as k  # noqa: E402
import realm_paint  # noqa: E402

b, s, V, rot, actors = k.b, k.s, k.V, k.rot, k.actors
PARTS = ('Hollow', 'Reeds', 'Wrecks', 'Steles', 'Village', 'Roots', 'Disc')


def materials():
    res = {}
    for name in ('Coal', 'Flame', 'FlameProxy', 'Ember', 'Ground', 'CleftRock', 'FarRock', 'GateStone', 'Mote', 'Fern', 'Grass'):
        res[name] = ue.load_asset(k.SLICE_MATS + 'M_' + name)
    for name in ('rock_moss_set_01', 'rock_moss_set_02', 'boulder_01', 'Stone', 'Pebble', 'Brazier'):
        res[name] = ue.load_asset(k.SLICE_MATS + 'MI_' + name)
    res['Flicker'] = ue.load_asset(k.SLICE_MATS + 'M_FireFlicker')
    lost = [n for n, m in res.items() if not m]
    if lost:
        raise RuntimeError('materials missing: %s' % lost)
    return res


def painted():
    """What only stands in the realm: reeds, fungus and the light of the tower are made here, wood, roots and stone by build_fight.py. All of it may be used for many at once."""
    b.MATS = k.SLICE_MATS.rstrip('/')
    s.star_material()  # the same sky over all of it, with another face for whoever stands here
    res = realm_paint.plants()
    for name, asset in dict(KeptStone='M_KeptStone', OldWood='M_OldWood', Root='M_Root').items():
        res[name] = ue.load_asset('%s/Materials/%s' % (realm_paint.HOME, asset))
        if not res[name]:
            raise RuntimeError('run build_fight.py first: ' + asset)
    return res


def fit(all_):
    """Everything of the realm stands there in heaps of many, and most of it as Nanite."""
    for m in all_.values():
        if isinstance(m, ue.Material) and m.get_editor_property('blend_mode') in (ue.BlendMode.BLEND_OPAQUE, ue.BlendMode.BLEND_MASKED):
            missing = [u for u in ('used_with_instanced_static_meshes', 'used_with_nanite') if not m.get_editor_property(u)]
            for u in missing:
                m.set_editor_property(u, True)
            if missing:
                b.finish(m)
    return all_


def shell(name, mat, shadow=True):
    a = s.place_at_origin(name, mat)
    a.static_mesh_component.set_cast_shadow(shadow)
    return a


def far():
    """The mountains, the tower, and the light that falls from it: one sees it from every part."""
    shell('SM_RealmMassif', 'RealmFar', False)
    shell('SM_RealmTower', 'RealmTower', False)
    x, y, tip, floor = -7500., 300., 5200., 1500.
    for shape, mat, at, size in (('Cone', 'Beam', (x, y, (tip + floor) / 2), (4300, 4300, tip - floor)), ('Sphere', 'Tip', (x, y, tip - 40), (2600, 2600, 2600))):
        a = b.put(shape, mat, 'Tower', at, size, label='Tower' + mat, shadow=False)
        a.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    lookouts()
    lamp = b.register(actors.spawn_actor_from_class(ue.SpotLight, ue.Vector(x, y, tip - 200), rot(0, -90, 0)), 'TowerLight', 'Tower')
    c = lamp.get_component_by_class(ue.SpotLightComponent)
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
    c.set_intensity(4200.)
    c.set_light_color(ue.LinearColor(.50, .80, 1., 1))
    c.set_attenuation_radius(9000.)
    c.set_editor_property('inner_cone_angle', 18.)
    c.set_editor_property('outer_cone_angle', 33.)
    c.set_source_radius(60.)
    c.set_cast_shadows(True)
    c.set_editor_property('volumetric_scattering_intensity', 2.)


def lookouts():
    """On the shoulders of the mountains (realm_mesh.py says where) stand towers with a fire in them, gates and rows of columns: whoever looks up sees that people lived there too."""
    with open(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'SourceAssets/generated/realm_far.json') as f:
        spots = json.load(f)

    def stone(mesh, paint, at, yaw, size, tip=0.):
        a = s.place(s.G[mesh], paint, 'Lookouts', *at, rot(tip, 0, yaw), size)
        a.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    lit = []
    for n, (x, y, z) in enumerate(spots):
        yaw = math.degrees(math.atan2(y - 300., x + 7500.))  # they look at the tower in the middle
        if n % 3 != 2:
            size = 1.5 + .35 * (n % 4)
            stone('SM_PropTower', 'KeptStone', (x, y, z - 160), yaw + 180, size, 2. - n % 5)
            lit.append(ue.Transform(ue.Vector(x, y, z - 160 + 1500 * size), rot(), ue.Vector(1.5, 1.5, 2.6)))
        else:
            c, d = math.cos(math.radians(yaw + 90)), math.sin(math.radians(yaw + 90))
            for i in range(5):
                stone(('SM_ColumnA', 'SM_ColumnBrokenA', 'SM_ColumnB', 'SM_ColumnA', 'SM_ColumnBrokenB')[(i + n) % 5], 'Stone', (x + c * 620 * (i - 2), y + d * 620 * (i - 2), z - 420), 40 * i, 1.15, 1.5 * (i - 2))
    s.scatter(b.SHAPES['Sphere'], 'Coal', 'Lookouts', lit, shadow=False)


def fires(rows):
    """Bowls of stone with a fire in them, as the one at the river has: s.fire() there."""
    coals, sparks = [], []
    for x, y, z, reach in rows:
        s.place(s.G['SM_Plinth'], 'Stone', 'Fire', x, y, z - 42, rot(1.2, -.8, 14), .42, 'FirePlinth')
        s.place(s.G['SM_Brazier'], 'Brazier', 'Fire', x, y, z - 14, rot(.8, .6, 14), 1., 'FirePillar')
        bowl = z + 304
        for _ in range(11):
            a, d = s.R(0, 2 * math.pi), s.R(0, 36)
            size = s.R(.22, .34)
            coals.append(s.transform(s.G['SM_BlockC'], x + d * math.cos(a), y + d * math.sin(a), bowl + 3 + d * .3, rot(s.R(-30, 30), s.R(-30, 30), s.R(0, 360)), size))
        s.burns.stand('Flame', 'Flame', 'Fire', (x, y, bowl - 6), s.burns.BOX)
        lamp = b.register(actors.spawn_actor_from_class(ue.PointLight, ue.Vector(x, y, bowl + 95)), 'FireLight', 'Fire')
        c = lamp.point_light_component
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
        c.set_intensity(135.)
        c.set_light_color(ue.LinearColor(1, .43, .13, 1))
        c.set_attenuation_radius(reach)
        c.set_cast_shadows(True)
        c.set_source_radius(7)                # as high and as narrow as the fire: a ball of light lay on the water as a round spot
        c.set_source_length(120)
        c.set_editor_property('specular_scale', .7)
        c.set_editor_property('volumetric_scattering_intensity', 1.2)
        c.set_editor_property('max_draw_distance', 9000.)
        c.set_editor_property('max_distance_fade_range', 2000.)
        c.set_light_function_material(s.M['Flicker'])
        for _ in range(30):
            h = 380 * s.rng.random() ** 1.3
            a, d = s.R(0, 2 * math.pi), s.R(4, 26) + h * .13
            q = s.R(.006, .016)
            sparks.append(ue.Transform(ue.Vector(x + d * math.cos(a) + h * .12, y + d * math.sin(a), bowl + 90 + h), rot(), ue.Vector(q, q, q * 1.8)))
    if rows:
        s.scatter(s.G['SM_BlockC'], 'Coal', 'Fire', coals, shadow=False)
        s.scatter(b.SHAPES['Sphere'], 'Ember', 'Fire', sparks, shadow=False)


def places(part):
    """What realm_place.py has thought out: things, heaps of many, small lights."""
    with open(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'SourceAssets/generated/realm_places.json') as f:
        all_ = json.load(f)[part]
    groups = {}
    for mesh, paint, x, y, z, roll, pitch, yaw, size in all_['one']:
        groups.setdefault((mesh, paint), []).append(ue.Transform(ue.Vector(x, y, z), rot(roll, pitch, yaw), ue.Vector(size, size, size)))
    for (mesh, paint), t in sorted(groups.items()):
        if len(t) > 2:
            c = s.scatter(s.G[mesh], paint, 'Things', t)
            if paint == 'Leaf':
                c.set_editor_property('world_position_offset_disable_distance', 3500)
            if paint == 'Stone':
                c.get_owner().set_actor_label(mesh + '_Solid')  # build_journey.py lets these stop a foot
            continue
        for one in t:
            a = actors.spawn_actor_from_class(ue.StaticMeshActor, one.translation, one.rotation.rotator())
            a.set_actor_scale3d(one.scale3d)
            a.static_mesh_component.set_static_mesh(s.G[mesh])
            a.static_mesh_component.set_material(0, s.M[paint])
            b.register(a, mesh, 'Things')
    heaps = {}
    for heap in all_['many']:
        name, n = (heap['mesh'].split('#') + ['0'])[:2]
        if name in s.S:
            kinds = [m for m in s.S[name] if not any(w in m.get_name() for w in ('dead', 'seedling', 'single'))]
            mesh, scan = kinds[int(n) % len(kinds)], True
        else:
            mesh, scan = b.SHAPES['Sphere'] if name == 'Mote' else s.G[name], False
        rows = heaps.setdefault((mesh.get_path_name(), heap['paint'], heap['solid']), (mesh, []))[1]
        for x, y, z, roll, pitch, yaw, size in heap['rows']:
            rows.append(s.transform(mesh, x, y, z, rot(roll, pitch, yaw), size) if scan else ue.Transform(ue.Vector(x, y, z), rot(roll, pitch, yaw), ue.Vector(size, size, size)))
    for (_, paint, solid), (mesh, rows) in sorted(heaps.items()):
        if not rows:
            continue
        c = s.scatter(mesh, paint, 'Heaps', rows, shadow=paint not in ('Mote', 'Pebble', 'Gravel', 'Shroom', 'Meadow'))
        if solid:
            c.get_owner().set_actor_label(mesh.get_name() + '_Solid')  # build_journey.py lets these stop a foot
        if paint in ('Reed', 'Grass', 'Fern', 'Meadow'):
            c.set_editor_property('world_position_offset_disable_distance', 6000)
        if paint == 'Creeper':
            c.set_editor_property('world_position_offset_disable_distance', 3500)
        if paint in ('Grass', 'Meadow'):
            c.set_cull_distances(6500, 9000)
    fires(all_['fires'])
    for x, y, z, color, power, reach in all_['glow']:
        lamp = b.register(actors.spawn_actor_from_class(ue.PointLight, ue.Vector(x, y, z)), 'Glow', 'Lights')
        c = lamp.point_light_component
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units', ue.LightUnits.CANDELAS)
        c.set_intensity(power)
        c.set_light_color(ue.LinearColor(*color, 1))
        c.set_attenuation_radius(reach)
        c.set_cast_shadows(False)
        c.set_source_radius(24.)
        c.set_editor_property('specular_scale', .3)
        c.set_editor_property('volumetric_scattering_intensity', .8)


def bones(part):
    """Ground and rock."""
    n = 0
    for name in sorted(s.G):
        if name.startswith('SM_RealmGround_' + part + '_'):
            shell(name, 'RealmGround')
            n += 1
        elif name.startswith('SM_RealmRock_' + part + '_'):
            shell(name, 'RealmRock')
            n += 1
    if not n:
        raise RuntimeError('no meshes for ' + part)


def level(name, *steps):
    b.TAG, b.MAP = 'siofra_realm', '/Game/Maps/L_SiofraRealm_' + name
    b.open_level()
    for step in steps:
        step()
    if not b.levels.save_current_level():
        raise RuntimeError('cannot save ' + b.MAP)
    ue.log('SIOFRA realm %s: %d actors' % (name, len(actors.get_all_level_actors())))


if __name__ == '__main__':
    wanted = [w for w in os.environ.get('SIOFRA_PARTS', '').split(',') if w] or ('Far',) + PARTS
    s.G, s.S = s.import_generated(), s.load_scans()
    b.M = s.M = fit(dict(materials(), **painted()))
    for one in wanted:
        if one == 'Far':
            level(one, far)
        else:
            level(one, lambda: bones(one), lambda: places(one))
    ue.log('SIOFRA realm saved')
