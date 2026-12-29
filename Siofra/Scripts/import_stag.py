"""Brings the rigged Shadow Stag (stag_rig.py write) into /Game/Stag. Runs inside Unreal, needs no graphics card."""
import hashlib
import os
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
from ancestor_cue import RATE  # noqa: E402

HOME = '/Game/Stag'
SOURCE = ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'SourceAssets/ShadowStag/'
assets, tools = ue.EditorAssetLibrary, ue.AssetToolsHelpers.get_asset_tools()


def bring(filename, folder, name=None):
    t = ue.AssetImportTask()
    for k, v in dict(filename=filename, destination_path=folder, automated=True, replace_existing=True, save=False, async_=False, **({'destination_name': name} if name else {})).items():
        t.set_editor_property(k, v)
    tools.import_asset_tasks([t])


def load_all(folder, kind):
    got = [ue.load_asset(p.split('.')[0]) for p in sorted(assets.list_assets(folder, True))] if assets.does_directory_exist(folder) else []
    return [a for a in got if isinstance(a, kind)]


def rig(path=SOURCE + 'rig/SK_AncestorStag.glb', folder=HOME + '/Rig', pace=RATE):
    """(skeletal mesh, {clip name: animation}); pace: how fast its clips play"""
    with open(path, 'rb') as f:
        digest = hashlib.md5(f.read()).hexdigest()
    mesh = (load_all(folder, ue.SkeletalMesh) or [None])[0]
    if not mesh or assets.get_metadata_tag(mesh, 'source_md5') != digest:
        if mesh:
            assets.delete_directory(folder)
        bring(path, folder)
        mesh = load_all(folder, ue.SkeletalMesh)[0]
        assets.set_metadata_tag(mesh, 'source_md5', digest)
        for clip in load_all(folder, ue.AnimSequence):
            clip.set_editor_property('rate_scale', pace)
        assets.save_directory(folder, False, True)
    return mesh, {a.get_name(): a for a in load_all(folder, ue.AnimSequence)}


def textures():
    res = {}
    for key in ('basecolor', 'normal', 'roughness', 'metallic'):
        name = 'T_AncestorStag_' + key
        path = HOME + '/Textures/' + name
        if not assets.does_asset_exist(path):
            bring(SOURCE + 'textures/Zyklus10_Zeile4_%s.jpeg' % key, HOME + '/Textures', name)
            t, kind = ue.load_asset(path), ue.TextureCompressionSettings
            if key != 'basecolor':
                t.set_editor_property('srgb', False)
                t.set_editor_property('compression_settings', kind.TC_NORMALMAP if key == 'normal' else kind.TC_MASKS)
            if key == 'normal':
                t.set_editor_property('flip_green_channel', True)  # made for y up, Unreal's normals point down
            assets.save_loaded_asset(t, False)
        res[key] = ue.load_asset(path)
    return res


if __name__ == '__main__':
    mesh, clips = rig()
    box = mesh.get_bounds()
    print('SIOFRA stag mesh', mesh.get_path_name(), 'middle', box.origin, 'half size', box.box_extent)
    print('SIOFRA slots', [str(m.get_editor_property('material_slot_name')) for m in mesh.get_editor_property('materials')])
    for n, a in sorted(clips.items()):
        print('SIOFRA clip %s %.2f s' % (n, a.get_play_length()))
    walk = next(a for n, a in clips.items() if n.endswith('Walk_RM'))
    lib = ue.AnimPoseExtensions
    for t in (0., walk.get_play_length()):
        pose = lib.get_anim_pose_at_time(walk, t, ue.AnimPoseEvaluationOptions())
        names = [str(n) for n in lib.get_bone_names(pose)]
        print('SIOFRA at %.2f' % t, [(n, lib.get_bone_pose(pose, n, ue.AnimPoseSpaces.WORLD).translation) for n in (names[0], names[1], 'Head', 'L_Finger0') if n in names])
    print('SIOFRA textures', [(k, t.blueprint_get_size_x()) for k, t in textures().items()])
    print('SIOFRA stag imported')
