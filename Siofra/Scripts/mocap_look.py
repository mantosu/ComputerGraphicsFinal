"""The engine's recorded clips with the sword of the visitor put into the right hand as it is, to see which of them can be used for a stroke.

python -E -X utf8 mocap_look.py Attack1 Charged ...     draws Saved/Visitor/body_raw_<clip>.png
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body_rig as br  # noqa: E402
import fight_kit as kit  # noqa: E402
import fight_moves as fm  # noqa: E402

if __name__ == '__main__':
    me = br.Body()
    for one in sys.argv[1:]:
        p, held = kit.raw(me, one)
        tip = held['r'][0] + 92 * held['r'][1]
        print('%-8s %.2f s, goes %s' % (one, (len(p) - 1) / br.FPS, p.gone[-1].round().tolist()))
        for f in range(0, len(p), 3):
            print('   %.2f s  hand %s  tip %s' % (f / br.FPS, p.at('hand_r')[f].round().tolist(), tip[f].round().tolist()))
        br.sheet(me, p, 'raw_' + one, 14, fm.with_blade(p, held))
