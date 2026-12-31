"""Does a written SK_*.glb move the way twin_rig.py meant it to? Skins the file itself and compares with the joints it was made from.

    python rig_check.py SK_TwinWings 73 82 91.4 150      (the user's Python 3.12, for numpy)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aldreth_cue as cue  # noqa: E402
import glb_read  # noqa: E402
import twin_rig as rig  # noqa: E402

WIDE = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
KIND = {5123: np.uint16, 5125: np.uint32, 5126: np.float32}


def main(name, *times):
    js, blob = glb_read.open_glb(os.path.join(rig.OUT, name + '.glb'))

    def read(i):
        a = js['accessors'][i]
        v = js['bufferViews'][a['bufferView']]
        n = WIDE[a['type']]
        return np.frombuffer(blob, KIND[a['componentType']], a['count'] * n, v.get('byteOffset', 0)).reshape(-1, n)

    def turn(q):
        x, y, z, w = (float(v) for v in q)
        return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    nodes, joints = js['nodes'], js['skins'][0]['joints']
    bind = read(js['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    keys = {(c['target']['node'], c['target']['path']): read(js['animations'][0]['samplers'][c['sampler']]['output']) for c in js['animations'][0]['channels']}

    # At rest every joint must undo its own inverse bind matrix
    worst = 0.
    for j, m in zip(joints, bind):
        if 'rotation' in nodes[j]:
            w = np.eye(4)
            w[:3, :3], w[:3, 3] = turn(nodes[j]['rotation']), nodes[j]['translation']
            worst = max(worst, abs(w @ m - np.eye(4)).max())
    print('rest against bind matrix: off by %.5f' % worst)

    # The skin itself: how far each material reaches, and which joints its points hang on
    for t in map(float, times):
        f = int(round(t * cue.FPS))
        carry = []
        for j, m in zip(joints, bind):
            w = np.eye(4)
            if (j, 'rotation') in keys:
                size = keys[j, 'scale'][f] if (j, 'scale') in keys else np.ones(3)
                w[:3, :3], w[:3, 3] = turn(keys[j, 'rotation'][f]) * size, keys[j, 'translation'][f]
            carry.append(w @ m)
        carry = np.array(carry)
        for p in js['meshes'][0]['primitives']:
            a = p['attributes']
            pos, ix, w = read(a['POSITION']), read(a['JOINTS_0']), read(a['WEIGHTS_0'])
            full = np.concatenate([pos, np.ones((len(pos), 1))], 1)
            got = np.einsum('nk,nkij,nj->ni', w, carry[ix.astype(int)], full)[:, [0, 2, 1]]
            on = np.bincount(ix[np.arange(len(ix)), w.argmax(1)].astype(int), minlength=len(joints))
            print('%6.1f s %-6s x %6.2f..%5.2f  y %6.2f..%5.2f  z %5.2f..%5.2f   mostly on %s' % (
                (t, js['materials'][p['material']]['name']) + tuple(v for k in range(3) for v in (got[:, k].min(), got[:, k].max())) + (', '.join(nodes[joints[k]]['name'] for k in on.argsort()[::-1][:4]),)))

    if 'Wings' not in name:
        return
    bones = rig.idle()
    parts, rest = rig.rest_parts(.12)
    for t in map(float, times):
        f = int(round(t * cue.FPS))
        now = rig.rest_now(rest, rig.then(rig.stand(t), rig.chest(bones, f)), t)
        off, far = {}, 0.
        for j in joints:
            label = nodes[j]['name']
            want = {k.replace('.', '_'): v for k, v in now.items()}.get(label)
            if want is None:
                continue
            r = np.array(want[0])[np.ix_((0, 2, 1), (0, 2, 1))]
            off[label] = abs(turn(keys[j, 'rotation'][f]) - r).max()
            far = max(far, abs(keys[j, 'translation'][f] - np.array(want[1])[[0, 2, 1]]).max())
        bad = sorted(off, key=off.get)[-3:]
        print('%6.1f s: places off by %.4f, turns by' % (t, far), ', '.join('%s %.4f' % (k, off[k]) for k in bad))


if __name__ == '__main__':
    main(*sys.argv[1:])
