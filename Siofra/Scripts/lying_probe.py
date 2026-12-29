"""How a neck lies on the water at a second: python lying_probe.py 64"""
import sys

import aldreth_cue as cue
import twin_rig as rig

t = float(sys.argv[1])
bones = rig.lite_rest()[0]
f = int(round(t * cue.FPS))
ride = rig.then(rig.stand(t), rig.chest(bones, f))
for w in 'AB':
    v = cue.neck(w, t)
    print(w, 'wish', [round(q) for q in v], 'trunk tipped', round(cue.trunk('pitch', t), 1))
    for near in (60, 70, 80, 90, 100):
        u = list(v)
        u[1] = near
        got = rig.lying(w, u, ride)
        links = rig.chain(w, got)
        print('   near %d: far %d, heights' % (near, got[4]), [round(rig.then(ride, links[k])[1][2], 2) for k in range(0, 41, 5)])
    links = rig.chain(w, rig.turns_at(w, t, ride))
    print('   in the end', [round(q) for q in rig.turns_at(w, t, ride)], 'heights', [round(rig.then(ride, links[k])[1][2], 2) for k in range(0, 41, 5)])
