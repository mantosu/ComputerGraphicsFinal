"""Asks Unreal where it thinks the bones of the imported rigs are, at rest and at a few seconds. Run through run.ps1 -Script rig_probe; writes Saved/DragonCheck/probe.json."""
import json

import unreal as ue

TIMES = (0., 73., 82., 91.4, 150.)
WANT = dict(SK_TwinWings=('chest', 'up_L', 'arm_L', 'f1a_L', 'f3b_L', 's10'), SK_TwinHeadA=('chest', 'n10', 'n40', 'jaw'))
x, w = ue.AnimPoseExtensions, ue.AnimPoseSpaces.WORLD
res = {}
for name, bones in WANT.items():
    folder = '/Game/Cine/%s' % name
    found = [ue.load_asset(p) for p in ue.EditorAssetLibrary.list_assets(folder)]
    clip = [a for a in found if isinstance(a, ue.AnimSequence)][0]
    rows = res[name] = {}
    pose = x.get_anim_pose_at_time(clip, 0., ue.AnimPoseEvaluationOptions())
    names = [str(n) for n in x.get_bone_names(pose)]
    ue.log('PROBE %s bones: %s' % (name, ' '.join(names)))

    def told(t):
        q = t.rotation
        return [round(v, 4) for v in (t.translation.x, t.translation.y, t.translation.z, q.x, q.y, q.z, q.w, t.scale3d.x)]
    for b in bones:
        rows[b] = dict(ref=told(x.get_ref_bone_pose(pose, b, w)))
    for t in TIMES:
        pose = x.get_anim_pose_at_time(clip, t, ue.AnimPoseEvaluationOptions())
        for b in bones:
            rows[b]['%g' % t] = told(x.get_bone_pose(pose, b, w))
with open(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()) + 'DragonCheck/probe.json', 'w') as f:
    json.dump(res, f, indent=1)
ue.log('PROBE done')
