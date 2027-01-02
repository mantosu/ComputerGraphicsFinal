"""From behind the visitor: which is nearer to the lens, the cloak (red) or the coat under it (white). Needs numpy; writes Saved/Visitor/shoulders.png.

python -E -X utf8 shoulder_check.py [clip ...]
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fight_kit as kit  # noqa: E402
import fighter_rig as fr  # noqa: E402
import stag_look as sl  # noqa: E402

CELL, rng = .5, np.random.default_rng(1)


def behind(parts, rest, turn, place, part):
    """The depth (y) of the outermost point of a part in every cell of (x, z). Belt: what is sewn to the cloak's part but is no cloth."""
    _, p, tri, uv, w = next(k for k in parts if k[0] == part.replace('Belt', 'Cloak'))
    if part != 'Legs':
        tri = tri[(uv[tri, 0] < 5).all(1) == (part == 'Cloak')]
    q = np.zeros_like(p)
    for j in np.flatnonzero(w.any(0)):
        q += w[:, j:j + 1] * ((p - rest[j]) @ turn[j].T + place[j])
    q /= w.sum(1, keepdims=True)
    a = rng.random((14, len(tri), 3)) + .02
    a /= a.sum(2, keepdims=True)
    s = np.einsum('ntk,tkc->ntc', a, q[tri]).reshape(-1, 3)
    i, k = ((s[:, 0] + 60) / CELL).astype(int), ((s[:, 2] - 20) / CELL).astype(int)
    ok = (i >= 0) & (i < 240) & (k >= 0) & (k < 340)
    d = np.full((240, 340), -1e3)
    np.maximum.at(d, (i[ok], k[ok]), s[ok, 1])
    return d


def sheet(parts, joints, rest, clip, name, count=6, **_):
    turn, place = clip
    row = []
    for f in np.linspace(0, len(turn) - 1, count).round().astype(int):
        cloak, coat, belt = (behind(parts, rest, turn[f], place[f], k) for k in ('Cloak', 'Legs', 'Belt'))
        img = np.zeros((*cloak.shape, 3))
        img[cloak > -900] = (170, 50, 40)
        img[(coat > cloak)] = (230, 230, 230)
        img[(belt > cloak) & (belt > coat)] = (250, 210, 60)
        z = np.arange(340) * CELL + 20
        bare = ((coat > cloak) & (cloak > -900) & (z > 112)[None]).sum() * CELL * CELL
        print('%s frame %d: %.0f square cm of the shoulders come through' % (name, f, bare))
        row.append(img.transpose(1, 0, 2)[::-1, ::-1])
    ROWS.append(np.hstack(row))


if __name__ == '__main__':
    ROWS = []
    kit.sheet = sheet
    fr.main(['look'] + (sys.argv[1:] or ['Idle', 'Walk', 'Run', 'Slash1']))
    sl.save(os.path.join(HERE, '..', 'Saved', 'Visitor', 'shoulders.png'), np.vstack(ROWS).astype('u1'))
