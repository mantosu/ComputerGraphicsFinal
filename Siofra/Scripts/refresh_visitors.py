"""Brings the visitor of the film and the one who reaches for the antlers into the engine again after their cloak has changed; no level is built anew.
Run inside Unreal Editor 5.6: ue_tool.ps1 refresh_visitors.py -Marker 'SIOFRA visitors are new'
"""
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import import_stag as i  # noqa: E402

for name in ('', 'Reach'):
    mesh, clips = i.rig(i.SOURCE + '../Visitor/SK_Visitor%s.glb' % name, i.HOME + '/Visitor' + name, 1.)
    ue.log('SIOFRA %s: %d clips' % (mesh.get_path_name(), len(clips)))
ue.log('SIOFRA visitors are new')
