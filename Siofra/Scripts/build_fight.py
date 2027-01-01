"""Brings in all who fight and what the keeper of the realm sets up, and paints them. Run inside Unreal Editor 5.6 (ue_tool.ps1 build_fight.py -Marker 'SIOFRA fight built').

SourceAssets/Visitor/SK_Fighter.glb, SourceAssets/Foes/SK_*.glb   -> /Game/Journey/Fight/<rig>
SourceAssets/Things/SM_*.glb                                      -> /Game/Journey/Fight/Things/<name>
materials (realm_paint.py)                                        -> /Game/Journey/Fight/Materials

SIOFRA_ONLY=paint, rigs or things does only that; several with commas.
"""
import glob
import hashlib
import os
import sys

import unreal as ue

ROOT = ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())
sys.path.insert(0, ROOT + 'Scripts')
import build_ancestor as k  # noqa: E402
import import_stag as i  # noqa: E402
import realm_paint as rp  # noqa: E402

b, s = k.b, k.s
assets, HOME = ue.EditorAssetLibrary, rp.HOME
ONLY = [w for w in os.environ.get('SIOFRA_ONLY', '').split(',') if w]


def rigs():
    for path in [ROOT + 'SourceAssets/Visitor/SK_Fighter.glb'] + sorted(glob.glob(ROOT + 'SourceAssets/Foes/SK_*.glb')):
        name = os.path.splitext(os.path.basename(path))[0][3:]
        mesh, clips = i.rig(path, HOME + '/' + name, 1.)
        slots = [str(m.get_editor_property('material_slot_name')) for m in mesh.get_editor_property('materials')]
        size = mesh.get_bounds().box_extent
        ue.log('SIOFRA rig %s: %s; slots %s; half size %.0f %.0f %.0f; %d clips' % (name, mesh.get_path_name(), ' '.join(slots), size.x, size.y, size.z, len(clips)))


def things():
    b.MATS = HOME + '/Materials'
    stone = rp.kept()
    load = lambda n: ue.load_asset(HOME + '/Materials/' + n)  # noqa: E731
    paints = dict(SM_Cleaver=load('M_Cleaver'), SM_Chunk=load('M_BitMud'), SM_PyreStones=rp.kept('M_PyreStone', gain=.40), SM_PyreSword=load('M_PyreSword'), SM_PyreCoil=load('M_PyreCoil'), SM_LampFlame=load('M_LampFlame'), SM_Shard=load('M_Shard'), SM_DoorFrame=stone, SM_DoorLeaf=load('M_OldWood'), SM_MistWall=load('M_MistWall'), SM_RootGate=load('M_RootGate'),
                  SM_LiftRaft=rp.kept('M_LiftStone', rides=True), SM_LiftPlate=load('M_LiftPlate'))
    for path in sorted(glob.glob(ROOT + 'SourceAssets/Things/SM_*.glb')):
        name = os.path.splitext(os.path.basename(path))[0]
        folder = HOME + '/Things/' + name
        if name not in paints:  # it stood there once, and nobody puts it up any more
            continue
        with open(path, 'rb') as f:
            digest = hashlib.md5(f.read()).hexdigest()
        mesh = s.first_mesh(folder)
        if not mesh or assets.get_metadata_tag(mesh, 'source_md5') != digest:
            i.bring(path, folder)
            mesh = s.first_mesh(folder)
            n = mesh.get_editor_property('nanite_settings')
            n.set_editor_property('enabled', name not in ('SM_Chunk', 'SM_LampFlame','SM_MistWall', 'SM_Shard', 'SM_Cleaver', 'SM_PyreSword', 'SM_PyreCoil'))
            mesh.set_editor_property('nanite_settings', n)
            assets.set_metadata_tag(mesh, 'source_md5', digest)
        mesh.set_material(0, paints[name])
        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assets.save_loaded_asset(mesh, False)
        ue.log('SIOFRA thing %s: %s' % (mesh.get_path_name(), paints[name].get_name()))


if __name__ == '__main__':
    if not ONLY or 'paint' in ONLY:
        b.MATS = i.HOME + '/Materials'
        k.cloak()
        rp.foes()
        ue.log('SIOFRA painted')
    if not ONLY or 'rigs' in ONLY:
        rigs()
    if not ONLY or 'things' in ONLY:
        things()
    ue.log('SIOFRA fight built')
