"""Runs inside Unreal (ue_tool.ps1 export_walker.py -Marker 'SIOFRA walker exported'). Takes the figure of the engine's own templates apart for visitor_rig.py:
Saved/Visitor/walker.json  its mesh with the skin weights, its bones at rest, and where they are in every frame of its walk, its run and its standing (cm, Unreal's axes)

The assets come from UE_5.6/Templates/TemplateResources/High/Characters/Content/Mannequins and lie in Content/Characters/Mannequins.
"""
import json
import os

import unreal as ue

HOME = '/Game/Characters/Mannequins/'
OUT = os.path.join(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()), 'Visitor')
CLIPS = dict(Walk='Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd', Stand='Anims/Unarmed/MM_Idle', Run='Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd')
KEEP = ('root', 'pelvis', 'spine_03', 'spine_05', 'neck_01', 'head', 'thigh_l', 'calf_l', 'foot_l', 'ball_l', 'thigh_r', 'calf_r', 'foot_r', 'ball_r')
poses = ue.AnimPoseExtensions


def flat(t):
    q, p = t.rotation, t.translation
    return [round(v, 6) for v in (p.x, p.y, p.z, q.x, q.y, q.z, q.w)]


def pick(res, kind):
    """The one result of that kind: Unreal hands back every output of a call at once."""
    return next(r for r in (res if isinstance(res, tuple) else (res,)) if isinstance(r, kind))


def main(KEEP=KEEP, CLIPS=CLIPS, name='walker.json'):
    """export_fighter.py takes more bones and more clips, into a file of its own."""
    file = name
    os.makedirs(OUT, exist_ok=True)
    mesh = ue.load_asset(HOME + 'Meshes/SKM_Manny_Simple')
    dyn = ue.new_object(ue.DynamicMesh)
    ue.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(mesh, dyn, ue.GeometryScriptCopyMeshFromAssetOptions(), ue.GeometryScriptMeshReadLOD())
    q, w, lists = ue.GeometryScript_MeshQueries, ue.GeometryScript_BoneWeights, ue.GeometryScript_List
    pos = lists.convert_vector_list_to_array(pick(q.get_all_vertex_positions(dyn, False), ue.GeometryScriptVectorList))
    tri = lists.convert_triangle_list_to_array(pick(q.get_all_triangle_indices(dyn, False), ue.GeometryScriptTriangleList))
    pull = [[(b.bone_index, round(b.weight, 5)) for b in pick(w.get_vertex_bone_weights(dyn, i), ue.Array)] for i in range(len(pos))]
    names = {b.index: str(b.name) for b in pick(w.get_all_bones_info(dyn), ue.Array)}
    data = dict(pos=[[round(v, 5) for v in (p.x, p.y, p.z)] for p in pos], tri=[[t.x, t.y, t.z] for t in tri], pull=pull, names=[names[i] for i in range(len(names))], bones=KEEP, clips={})
    options = ue.AnimPoseEvaluationOptions()
    for name, path in CLIPS.items():
        clip = ue.load_asset(HOME + path)
        seconds = clip.get_play_length()
        count = max(2, round(seconds * 60) + 1)
        frames = []
        for i in range(count):
            pose = poses.get_anim_pose_at_time(clip, seconds * i / (count - 1), options)
            if 'rest' not in data:
                data['rest'] = [flat(poses.get_ref_bone_pose(pose, n, ue.AnimPoseSpaces.WORLD)) for n in KEEP]
            frames.append([flat(poses.get_bone_pose(pose, n, ue.AnimPoseSpaces.WORLD)) for n in KEEP])
        data['clips'][name] = dict(seconds=seconds, frames=frames)
        print('SIOFRA clip %s: %.2f s, root goes from %s to %s, pelvis from %s to %s' % (name, seconds, frames[0][0][:3], frames[-1][0][:3], frames[0][1][:3], frames[-1][1][:3]))
    with open(os.path.join(OUT, file), 'w') as f:
        json.dump(data, f)
    print('SIOFRA walker: %d points, %d triangles' % (len(pos), len(tri)))
    print('SIOFRA rest', [(n, r[:3]) for n, r in zip(KEEP, data['rest'])])
    print('SIOFRA %s exported' % file[:-5])


if __name__ == '__main__':
    main()
