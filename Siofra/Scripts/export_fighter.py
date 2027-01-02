"""Runs inside Unreal (ue_tool.ps1 export_fighter.py -Marker 'SIOFRA fighter exported'). As export_walker.py, but with the arms, and with the clips one fights with:
Saved/Visitor/fighter.json, for body_rig.py.

All clips come with the engine: UE_5.6/Templates/TemplateResources/High/Characters/Content/Mannequins/Anims, copied to Content/Characters/Mannequins/Anims.
"""
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import export_walker as w  # noqa: E402

SIDES = ('l', 'r')
KEEP = ('root', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'neck_01', 'neck_02', 'head') + tuple(
    '%s_%s' % (n, s) for s in SIDES for n in ('clavicle', 'upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot', 'ball'))
AROUND = dict(Fwd='Fwd', Bwd='Bwd', Left='Left', Right='Right', FwdLeft='Fwd_Left', FwdRight='Fwd_Right', BwdLeft='Bwd_Left', BwdRight='Bwd_Right')
CLIPS = dict(Stand='Anims/Unarmed/MM_Idle', Dash='Anims/Unarmed/Jump/MM_Dash', Land='Anims/Unarmed/Jump/MM_Land',
             Attack1='Anims/Unarmed/Attack/MM_Attack_01', Attack2='Anims/Unarmed/Attack/MM_Attack_02', Attack3='Anims/Unarmed/Attack/MM_Attack_03', Charged='Anims/Unarmed/Attack/MM_ChargedAttack',
             **{'Walk' + k: 'Anims/Unarmed/Walk/MF_Unarmed_Walk_' + v for k, v in AROUND.items()},
             **{'Jog' + k: 'Anims/Unarmed/Jog/MF_Unarmed_Jog_' + v for k, v in AROUND.items()},
             **{'Death' + k: 'Anims/Death/MM_Death_' + v for k, v in dict(Back='Back_01', Front1='Front_01', Front2='Front_02', Front3='Front_03', Left='Left_01', Right='Right_01').items()},
             **{'Hit' + k: 'Anims/Rifle/HitReact/MM_HitReact_' + v for k, v in dict(Back='Back_Med_01', Heavy='Front_Hvy_01', Light1='Front_Lgt_01', Light2='Front_Lgt_02', Light3='Front_Lgt_03',
                                                                                 Light4='Front_Lgt_04', Med1='Front_Med_01', Med2='Front_Med_02').items()})

if __name__ == '__main__':
    w.main(KEEP, CLIPS, 'fighter.json')
