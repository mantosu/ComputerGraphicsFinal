"""How far each joint of Hell Drake moves and turns in a clip. python -I drake_idle_probe.py [clip]"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import glb_read as g  # noqa: E402

js, blob = g.open_glb(os.path.join(HERE, '..', '..', 'SourceAssets', 'HellDrake', 'hell_drake.glb'))
for i, a in enumerate(js['animations']):
    print('clip', i, a.get('name'), '%.2f s' % max(js['accessors'][s['input']]['max'][0] for s in a['samplers']))
clip = int(sys.argv[1]) if len(sys.argv) > 1 else 0
end = max(js['accessors'][s['input']]['max'][0] for s in js['animations'][clip]['samplers'])
frames = [g.worlds(js, blob, clip, end * k / 8.) for k in range(9)]


def unit(m):
    cols = []
    for j in range(3):
        n = math.sqrt(sum(m[i][j] ** 2 for i in range(3))) or 1.
        cols.append([m[i][j] / n for i in range(3)])
    return cols


for j in js['skins'][0]['joints']:
    m0 = frames[0][j]
    turn = move = 0.
    for f in frames[1:]:
        a, b = unit(m0), unit(f[j])
        tr = sum(sum(x * y for x, y in zip(p, q)) for p, q in zip(a, b))
        turn = max(turn, math.degrees(math.acos(max(-1., min(1., (tr - 1) / 2)))))
        move = max(move, math.dist([r[3] for r in m0], [r[3] for r in f[j]]))
    p = g.to_stage([r[3] for r in m0])
    print('%-26s (%.2f %.2f %.2f) turn %5.1f move %.3f' % ((js['nodes'][j].get('name'),) + p + (turn, move)))
last = max(math.dist([r[3] for r in frames[0][j]], [r[3] for r in frames[8][j]]) for j in js['skins'][0]['joints'])
print('loop gap %.4f' % last)
