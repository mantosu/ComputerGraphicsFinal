"""Runs inside Unreal (ue_tool.ps1). Takes the stag of the ANIMAL VARIETY PACK apart for stag_rig.py:
Saved/Stag/stag.json  its mesh with the skin weights, in the resting pose (cm, Unreal's axes)
Saved/Stag/clips.json its bones, and where each of them is in every frame of every clip (component space, cm, Unreal's axes)
"""
import json
import os

import unreal as ue

PACK = '/Game/AnimalVarietyPack/DeerStagAndDoe'
OUT = os.path.join(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()), 'Stag')
poses, clips = ue.AnimPoseExtensions, ue.AnimationLibrary


def flat(t):
    q, p, s = t.rotation, t.translation, t.scale3d
    return [round(v, 6) for v in (p.x, p.y, p.z, q.x, q.y, q.z, q.w, s.x, s.y, s.z)]


def pick(res, kind):
    """The one result of that kind: Unreal hands back every output of a call at once."""
    return next(r for r in (res if isinstance(res, tuple) else (res,)) if isinstance(r, kind))


def main():
    os.makedirs(OUT, exist_ok=True)
    mesh = ue.load_asset(PACK + '/Meshes/SK_DeerStag')
    # Not with the FBX exporter: it stops on an assertion when nothing is rendered
    dyn = ue.new_object(ue.DynamicMesh)
    ue.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(mesh, dyn, ue.GeometryScriptCopyMeshFromAssetOptions(), ue.GeometryScriptMeshReadLOD())
    q, w, lists = ue.GeometryScript_MeshQueries, ue.GeometryScript_BoneWeights, ue.GeometryScript_List
    pos = lists.convert_vector_list_to_array(pick(q.get_all_vertex_positions(dyn, False), ue.GeometryScriptVectorList))
    tri = lists.convert_triangle_list_to_array(pick(q.get_all_triangle_indices(dyn, False), ue.GeometryScriptTriangleList))
    pull = []
    for i in range(len(pos)):
        pull.append([(b.bone_index, round(b.weight, 5)) for b in pick(w.get_vertex_bone_weights(dyn, i), ue.Array)])
    bones = [(str(b.name), b.index, b.parent_index) for b in pick(w.get_all_bones_info(dyn), ue.Array)]
    with open(os.path.join(OUT, 'stag.json'), 'w') as f:
        json.dump(dict(pos=[[round(v, 5) for v in (p.x, p.y, p.z)] for p in pos], tri=[[t.x, t.y, t.z] for t in tri], pull=pull, bones=bones), f)
    print('SIOFRA stag mesh: %d points, %d triangles, %d bones, most pulls %d' % (len(pos), len(tri), len(bones), max(map(len, pull))))

    found = [a for a in ue.EditorAssetLibrary.list_assets(PACK + '/Animations', recursive=False) if '/ANIM_DeerStag_' in a]  # the doe lives in the same folder
    data = dict(bones=[], parents=[], rest=[], clips={})
    options = ue.AnimPoseEvaluationOptions()
    for path in sorted(found):
        clip = ue.load_asset(path)
        name = clip.get_name().replace('ANIM_DeerStag_', '')
        seconds = clip.get_play_length()
        if not data['bones']:
            first = poses.get_anim_pose_at_time(clip, 0., options)
            names = [str(n) for n in poses.get_bone_names(first)]
            data['bones'] = names
            for n in names:
                up = [str(b) for b in clips.find_bone_path_to_root(clip, n)]
                data['parents'].append(names.index(up[1]) if len(up) > 1 else -1)
                data['rest'].append(flat(poses.get_ref_bone_pose(first, n, ue.AnimPoseSpaces.WORLD)))
        count = max(2, round(seconds * 30) + 1)
        frames = []
        for i in range(count):
            pose = poses.get_anim_pose_at_time(clip, seconds * i / (count - 1), options)
            frames.append([flat(poses.get_bone_pose(pose, n, ue.AnimPoseSpaces.WORLD)) for n in data['bones']])
        data['clips'][name] = dict(seconds=seconds, frames=frames)
        print(f'SIOFRA clip {name}: {seconds:.2f} s, {count} frames')
    with open(os.path.join(OUT, 'clips.json'), 'w') as f:
        json.dump(data, f)
    print('SIOFRA bones', len(data['bones']), list(zip(data['bones'], data['parents'])))
    print('SIOFRA stag exported')


main()
