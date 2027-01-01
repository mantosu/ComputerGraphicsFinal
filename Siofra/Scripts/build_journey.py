"""Makes the way to the Ancestor Spirit walkable, and builds L_SiofraJourney, the map that is played. Run inside Unreal Editor 5.6.

Brings in the clips of the visitor (visitor_rig.py loops), the sounds (journey_sound.py) and what lies over the picture (screen_art.py); then goes through the three levels one walks in and settles
what stops a foot and what does not. Run it again after one of these levels was built anew. What happens on the way is in Source/Siofra.
"""
import glob
import os
import sys

import unreal as ue

ROOT = ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())
sys.path.insert(0, ROOT + 'Scripts')
import import_stag as i  # noqa: E402

HOME, MAP = '/Game/Journey', '/Game/Maps/L_SiofraJourney'
REALM = tuple('L_SiofraRealm_' + n for n in ('Hollow', 'Reeds', 'Wrecks', 'Steles', 'Village', 'Roots', 'Disc', 'Far'))
WALKED = ('L_SiofraSlice', 'L_SiofraAncestorRoad', 'L_SiofraAncestorGate', 'L_SiofraAncestor') + REALM
SOLID = ('SM_Near_', 'SM_GroundFar', 'SM_Cleft', 'SM_Column', 'SM_Plinth', 'SM_Lintel', 'SM_Drum', 'SM_Block', 'SM_Ashlar', 'SM_Paving', 'SM_Brazier',
         'SM_Way', 'SM_GateCave', 'SM_GateArch', 'SM_GateRoot', 'SM_GreatArch', 'SM_FirePillar', 'SM_Marsh', 'SM_Tooth', 'rock_moss_set_01', 'rock_moss_set_02', 'boulder_01',
         'SM_RealmGround', 'SM_RealmRock', 'SM_Prop', 'SM_Slab', 'SM_Heap')
GROUND = ('SM_Near_', 'SM_GroundFar', 'SM_Cleft', 'SM_Way', 'SM_Marsh', 'SM_Paving', 'SM_RealmGround', 'SM_RealmRock', 'SM_Slab')  # what one stands on, however flat it is
SMALL = 45.  # cm; what else is lower than that one steps over
assets, tools = ue.EditorAssetLibrary, ue.AssetToolsHelpers.get_asset_tools()
levels, actors = ue.get_editor_subsystem(ue.LevelEditorSubsystem), ue.get_editor_subsystem(ue.EditorActorSubsystem)


def visitor():
    mesh, clips = i.rig(ROOT + 'SourceAssets/Visitor/SK_VisitorLoops.glb', HOME + '/Visitor', 1.)
    ue.log('SIOFRA visitor %s' % mesh.get_path_name())
    for name, clip in sorted(clips.items()):
        ue.log('SIOFRA clip %s %.3f s' % (clip.get_path_name(), clip.get_play_length()))


def sounds():
    for path in sorted(glob.glob(ROOT + 'SourceAssets/JourneySounds/*.wav')):
        name = os.path.splitext(os.path.basename(path))[0]
        i.bring(path, HOME + '/Sounds', name)
        wave = ue.load_asset(HOME + '/Sounds/' + name)
        wave.set_editor_property('looping', name.startswith(('S_Air', 'S_Battle', 'S_Below')))
        assets.save_loaded_asset(wave, False)
    ue.log('SIOFRA sounds: %d' % len(assets.list_assets(HOME + '/Sounds')))


def screen():
    """The strip and the ring of screen_art.py."""
    for path in sorted(glob.glob(ROOT + 'SourceAssets/generated/screen/*.tga')):
        name = os.path.splitext(os.path.basename(path))[0]
        i.bring(path, HOME + '/Screen', name)
        t = ue.load_asset(HOME + '/Screen/' + name)
        for k, v in dict(srgb=True, compression_settings=ue.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=ue.TextureGroup.TEXTUREGROUP_UI,
                         virtual_texture_streaming=False, never_stream=True).items():
            t.set_editor_property(k, v)
        assets.save_loaded_asset(t, False)
        ue.log('SIOFRA for the screen: %s, %d x %d' % (name, t.blueprint_get_size_x(), t.blueprint_get_size_y()))


def stops(actor, part, mesh):
    """Whether one cannot walk through it."""
    if actor.get_actor_label().startswith('Walk'):
        return True  # unseen() in build_court.py
    if not mesh.get_name().startswith(SOLID):
        return False  # plants, water, sky, fire, what floats in the air, and the walls far off
    if isinstance(part, ue.InstancedStaticMeshComponent):
        return mesh.get_name().startswith(('SM_Paving', 'SM_Ashlar', 'SM_Slab', 'SM_Prop')) or actor.get_actor_label().endswith('_Solid')  # the others are loose stones
    middle, half = actor.get_actor_bounds(False)
    if actor.get_actor_label().startswith('Tooth'):
        return False  # they hang from the roof
    return half.z * 2 > SMALL or mesh.get_name().startswith(GROUND)


def settle(level, done):
    if not levels.load_level('/Game/Maps/' + level):
        raise RuntimeError('level missing: ' + level)
    solid = free = 0
    for a in actors.get_all_level_actors():
        for part in a.get_components_by_class(ue.StaticMeshComponent):
            mesh = part.static_mesh
            if not mesh:
                continue
            if stops(a, part, mesh):
                solid += 1
                if mesh.get_path_name() not in done:
                    done.add(mesh.get_path_name())
                    body = mesh.get_editor_property('body_setup')
                    flag = ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE  # its own surface, not a box around it
                    if body.get_editor_property('collision_trace_flag') != flag:
                        body.set_editor_property('collision_trace_flag', flag)
                        assets.save_loaded_asset(mesh, False)
                part.set_collision_profile_name('BlockAll')
            else:
                free += 1
                part.set_collision_profile_name('NoCollision')
    if not levels.save_current_level():
        raise RuntimeError('cannot save ' + level)
    ue.log('SIOFRA %s: %d things stop a foot, %d do not' % (level, solid, free))


def stage():
    """The map that is played holds nothing but its rules; they bring in the places."""
    rules = ue.load_class(None, '/Script/Siofra.SiofraJourney')
    if not rules:
        ue.log('SIOFRA no code yet, the map has to wait')
        return
    if assets.does_asset_exist(MAP):
        levels.load_level(MAP)
        for a in actors.get_all_level_actors():
            if isinstance(a, ue.PlayerStart):
                actors.destroy_actor(a)
    elif not levels.new_level(MAP):
        raise RuntimeError('cannot create ' + MAP)
    actors.spawn_actor_from_class(ue.PlayerStart, ue.Vector(0, 0, 300))
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property('default_game_mode', rules)
    if not levels.save_current_level():
        raise RuntimeError('cannot save ' + MAP)
    ue.log('SIOFRA map saved')


if __name__ == '__main__' and os.environ.get('SIOFRA_ONLY') == 'sounds':  # nothing but these
    sounds()
    ue.log('SIOFRA journey built')
elif __name__ == '__main__':
    visitor()
    sounds()
    screen()
    seen = set()
    for one in WALKED:
        settle(one, seen)
    stage()
    ue.log('SIOFRA journey built')
