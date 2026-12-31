"""Makes the settings that render a few frames of every shot of LS_Ancestor in 4K. Runs inside Unreal (ue_tool.ps1), touches no level.

Then: shoot_stag.ps1 -Film Ancestor -Preset 4K_1   (and 4K_2, 4K_3), pictures in Saved/Movie/Ancestor4K_1
"""
import sys

import unreal as ue

sys.path.insert(0, ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'Scripts')
import build_stag as t  # noqa: E402

# 16 samples to a frame where the head turns: smoother edges than with 4. The fine stripes in twigs that move fast
# are there with either number; their cause is not known yet
for n, (first, samples) in enumerate(((100, 4), (335, 4), (425, 16))):
    t.build_preset('Ancestor4K_%d' % (n + 1), samples, (3840, 2160), (first, 4))
ue.log('SIOFRA 4K settings saved')
