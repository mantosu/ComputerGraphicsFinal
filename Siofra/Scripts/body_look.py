"""Clay renders of Aldreth's resting body, for judging its build: python body_look.py [name] [bones]

Writes Saved/DragonCheck/<name>.png (whole animal) and <name>_body.png (body without necks). 'bones' also prints where the joints rest.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import glb_read  # noqa: E402
import twin_mesh as tm  # noqa: E402


def whole(name):
    tm.preview(('low', 'left', 'quarter'), name, 560)
    return name + '.png'


def alone(name):
    pos, _, tri = tm.twin_body(3)
    glb_read.draw([(pos, tri)], os.path.join(HERE, '..', 'Saved', 'DragonCheck', name + '_body.png'), ('left', 'quarter', 'front'), 620, [(190, 188, 182)])
    return name + '_body.png'


def throat(name):
    """Where the two necks leave the breast, from the full elder dragon mesh."""
    pts, tri = tm.elder()
    pos, _, btri = tm.twin_body(2)
    parts = [(pos, [t for t in btri if pos[t[0]][0] > .3 and pos[t[0]][2] > .9])]
    low = [t for t in tri if tm.above_cut(pts[t[0]]) < 6.]
    used = {i: k for k, i in enumerate(sorted({i for t in low for i in t}))}
    src, low = [pts[i] for i in sorted(used)], [tuple(used[i] for i in t) for t in low]
    for w in 'AB':
        f = tm.bender(w)
        parts.append((tm.settle([f(p) for p in src], src), low))
    parts[0] = [pos[i] for i in range(len(pos))], parts[0][1]
    keep = sorted({i for t in parts[0][1] for i in t})
    at = {i: k for k, i in enumerate(keep)}
    parts[0] = [pos[i] for i in keep], [tuple(at[i] for i in t) for t in parts[0][1]]
    glb_read.draw(parts, os.path.join(HERE, '..', 'Saved', 'DragonCheck', name + '_throat.png'), ('front', 'quarter', 'left'), 620, [(190, 188, 182), (170, 195, 225), (175, 170, 210)])
    return name + '_throat.png'


def sizes(_):
    """Back, belly and half width of the trunk, slice by slice from the breast to the tail, and which bones the belly hangs on."""
    pts, _, _, _ = tm.body(1)
    rows = ['    x   back  belly  deep   half']
    for k in range(18):
        x = 1.5 - .2 * k
        near = [p for p in pts if abs(p[0] - x) < .13 and p[2] > .7]
        mid = [p[2] for p in near if abs(p[1]) < .16]
        if mid:
            rows.append('%5.1f %6.2f %6.2f %5.2f %6.2f' % (x, max(mid), min(mid), max(mid) - min(mid), max(abs(p[1]) for p in near if p[2] > 1.5)))
    raw, _, _, _, bone = tm.drake()
    for x in (.3, .1, -.1, -.3, -.5, -.7):
        low = sorted((p[2], round(p[0] * .86, 2), b) for p, b in zip(raw, bone) if abs(p[0] * .86 - x) < .06 and abs(p[1]) < .16)[:3]
        rows.append('%5.1f  %s' % (x, low))
    return '\n'.join(rows)


def bones(_):
    import twin_rig
    rows = twin_rig.idle()
    return '\n'.join('%-12s %6.2f %6.2f %6.2f' % ((b,) + tuple(rest)) for b, (rest, _) in sorted(rows.items(), key=lambda q: -q[1][0][0]))


if __name__ == '__main__':
    label = sys.argv[1] if len(sys.argv) > 1 else 'build'
    jobs = [throat] if 'throat' in sys.argv else [sizes] if 'sizes' in sys.argv else [whole, alone] + ([bones] if 'bones' in sys.argv else [])
    with ProcessPoolExecutor(3) as pool:
        for job in [pool.submit(j, label) for j in jobs]:
            print(job.result(), flush=True)
