"""Makes single materials anew without building the levels that use them; the levels keep them. Run inside Unreal: ue_tool.ps1 repaint.py -Marker 'SIOFRA repainted'.

Gold    the mist in the gate of the cave (build_gate.py)
Cloak   the wool the visitor wears (build_ancestor.py)
"""
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import build_ancestor as k  # noqa: E402
import build_gate as g  # noqa: E402

for made in (k.veil('M_GoldenGate', g.GOLD_BOX, g.GOLD, 26., .97, 40), k.cloak()):
    ue.EditorAssetLibrary.save_loaded_asset(made, False)
    ue.log('SIOFRA %s' % made.get_path_name())
ue.log('SIOFRA repainted')
