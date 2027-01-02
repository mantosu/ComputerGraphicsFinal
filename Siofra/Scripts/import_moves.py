"""Brings what the stag does in the fight (stag_rig.py moves) into /Game/Stag/Moves, onto the skeleton it has already: its model and the clips of the film stay as they are.

ue_tool.ps1 import_moves.py -Marker 'SIOFRA moves imported'
"""
import os
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import import_stag as i  # noqa: E402

FOLDER = i.HOME + '/Moves'
SOURCE = i.SOURCE + 'rig/SK_StagMoves.glb'

mesh = ue.load_asset(i.HOME + '/Rig/SK_AncestorStag/SkeletalMeshes/SK_AncestorStag')
skeleton = mesh.get_editor_property('skeleton')
pipe = ue.InterchangeGenericAssetsPipeline()
both = pipe.get_editor_property('common_skeletal_meshes_and_animations_properties')
both.set_editor_property('skeleton', skeleton)
both.set_editor_property('import_only_animations', True)
stack = ue.InterchangePipelineStackOverride()
stack.add_pipeline(pipe)

task = ue.AssetImportTask()
for k, v in dict(filename=SOURCE, destination_path=FOLDER, automated=True, replace_existing=True, save=False, async_=False, options=stack).items():
    task.set_editor_property(k, v)
i.tools.import_asset_tasks([task])

clips = i.load_all(FOLDER, ue.AnimSequence)
right = True
for clip in clips:
    fits = clip.get_editor_property('skeleton') == skeleton if hasattr(clip, 'skeleton') else ue.AnimationLibrary.get_animation_skeleton(clip) == skeleton if hasattr(ue.AnimationLibrary, 'get_animation_skeleton') else None
    pose = ue.AnimPoseExtensions.get_anim_pose_at_time(clip, clip.get_play_length(), ue.AnimPoseEvaluationOptions())
    head = ue.AnimPoseExtensions.get_bone_pose(pose, 'Head', ue.AnimPoseSpaces.WORLD).translation
    print('SIOFRA move %s: %.2f s, its head ends at %s, own skeleton: %s' % (clip.get_path_name(), clip.get_play_length(), head, fits))
others = [a.get_path_name() for a in i.load_all(FOLDER, ue.Object) if not isinstance(a, ue.AnimSequence)]
if others:
    ue.log_warning('SIOFRA more than clips has come: %s' % others)
i.assets.save_directory(FOLDER, False, True)
if {c.get_name() for c in clips} >= {'Fall', 'Flinch'}:
    print('SIOFRA moves imported')
