"""How far Unreal's packing of the animation moves the skin away from what twin_rig.py wrote, in cm on the stage, and how much of that comes in steps.

Changes nothing. Run with UnrealEditor-Cmd Siofra.uproject -run=pythonscript -script=<this file>; look for PROBE in the log.
"""
import time

import unreal as ue

BIG = 12.  # the actors are scaled by this
SKIN = 40.  # cm from a joint to the skin it carries, before that
WANT = dict(SK_TwinHeadA=(('n40', 'jaw', 'eye0'), 52., 57.), SK_TwinHeadB=(('n40', 'jaw', 'eye0', 'lidU0'), 126.6, 132.4), SK_TwinWings=(('arm_L', 'f1a_L'), 75., 80.), SK_TwinBody=(('chest',), 75., 80.))
x, w = ue.AnimPoseExtensions, ue.AnimPoseSpaces.WORLD


def how(kind):
    o = ue.AnimPoseEvaluationOptions()
    o.set_editor_property('evaluation_type', kind)
    return o


raw, packed = how(ue.AnimDataEvalType.RAW), how(ue.AnimDataEvalType.COMPRESSED)
clips = {}
for name in WANT:
    found = [ue.load_asset(p) for p in ue.EditorAssetLibrary.list_assets('/Game/Cine/' + name)]
    clips[name] = [q for q in found if isinstance(q, ue.AnimSequence)][0]
    x.get_anim_pose_at_time(clips[name], 0., packed)
time.sleep(12)  # it is fetched, or even made, in the background, and until then every pose is the pose at rest
for name, (bones, a, z) in WANT.items():
    clip = clips[name]
    ue.log('PROBE %s packed by %s' % (name, ue.AnimationLibrary.get_bone_compression_settings(clip).get_path_name()))
    have = {str(n) for n in x.get_bone_names(x.get_anim_pose_at_time(clip, 0., raw))}
    off = {q: [] for q in bones if q in have}
    for f in range(int(a * 30), int(z * 30)):
        one, two = x.get_anim_pose_at_time(clip, f / 30., raw), x.get_anim_pose_at_time(clip, f / 30., packed)
        for q in off:
            p, r = x.get_bone_pose(one, q, w), x.get_bone_pose(two, q, w)
            off[q].append([p.transform_location(v) - r.transform_location(v) for v in (ue.Vector(SKIN, 0, 0), ue.Vector(0, SKIN, 0), ue.Vector(0, 0, SKIN))])
    for q, rows in off.items():
        worst = max(v.length() for row in rows for v in row) * BIG
        steps = sorted((max((u - v).length() for u, v in zip(r, s)) * BIG for r, s in zip(rows, rows[1:])), reverse=True)
        far = max(range(len(rows)), key=lambda i: max(v.length() for v in rows[i]))
        ue.log('PROBE   %-6s off by up to %.3f cm (at %.2f s); largest steps from one frame to the next %s; half of them under %.4f' % (q, worst, a + far / 30., ' '.join('%.3f' % v for v in steps[:4]), steps[len(steps) // 2]))
ue.log('PROBE done')
