"""The long coat of the Ancestor Spirit; also takes off the antlers Shadow Stag came with.

Used by stag_rig.py; same axes and units (cm, x to the animal's left, y to its tail, z up). To look at it without Unreal:
python -E -P stag_hair.py    draws Saved/Stag/hair.png
"""
import heapq
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stag_look as sl  # noqa: E402

H = 205.            # cm from the ground to the top of the antlers
STRANDS = 32000
STEPS = 7           # pieces along one lock
SKIN = .5           # cm a lock keeps from the body


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- the old antlers
def brightness(tri, uv, count):
    """How light the colour picture is at every point of the skin."""
    img = np.fromfile(os.path.join(sl.OUT, 'basecolor_1024.rgb'), 'u1').reshape(1024, 1024, 3).astype('f4') / 255
    f = uv.reshape(-1, 2)
    c = img[np.clip(((1 - f[:, 1]) * 1024).astype(int), 0, 1023), np.clip((f[:, 0] * 1024).astype(int), 0, 1023)] @ (.3, .59, .11)
    who = tri.reshape(-1)
    return np.bincount(who, c, count) / np.maximum(np.bincount(who, minlength=count), 1)


def bare(pos, tri, uv, top, share):
    """The animal without the antlers it came with; what is left of them ends inside those of stag_antlers.py."""
    light = brightness(tri, uv, len(pos))
    horn = (light > .30) & (pos[:, 2] > .745 * H) & ((pos[:, 1] < -40) | (pos[:, 2] > .78 * H))  # the hump is as high as they start
    # Only what hangs together with the tops of the antlers
    link = [[] for _ in range(len(pos))]
    for a, b in np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]):
        if horn[a] and horn[b]:
            link[a].append(b)
            link[b].append(a)
    # How far it is along the surface from where the antlers leave the skull
    foot = np.flatnonzero(horn & (np.abs(pos[:, 0]) < .045 * H) & (pos[:, 2] < .785 * H))
    far = np.full(len(pos), np.inf)
    far[foot] = 0
    todo = [(0., i) for i in foot]
    while todo:
        d, i = heapq.heappop(todo)
        if d > far[i]:
            continue
        for k in link[i]:
            e = d + float(np.linalg.norm(pos[k] - pos[i]))
            if e < far[k]:
                far[k] = e
                heapq.heappush(todo, (e, k))
    gone = np.isfinite(far) & (far > 0)
    keep = ~gone[tri].any(1)
    # Bits that only hung on what was cut off go with it
    edge = np.concatenate([tri[keep][:, [0, 1]], tri[keep][:, [1, 2]]])
    group = np.arange(len(pos))
    while True:
        low = np.minimum(group[edge[:, 0]], group[edge[:, 1]])
        new = group.copy()
        np.minimum.at(new, edge[:, 0], low)
        np.minimum.at(new, edge[:, 1], low)
        new = new[new]
        if (new == group).all():
            break
        group = new
    size = np.bincount(group[tri[:, 0]], keep, len(pos))
    keep &= (size[group[tri[:, 0]]] > 400) | (pos[tri[:, 0], 2] < .74 * H)
    left = pos[np.isfinite(far) & (far == 0)]
    for sign in (1, -1):
        q = left[(sign * left[:, 0] > 0) & (left[:, 2] > 153)]
        print('stump of the old antler: middle %s, reaches x %.1f, z %.1f' % (np.round(q.mean(0), 1), sign * np.abs(q[:, 0]).max(), q[:, 2].max()))
    used, index = np.unique(tri[keep], return_inverse=True)
    print('old antlers: %d triangles taken off, %d left' % ((~keep).sum(), keep.sum()))
    return pos[used], index.reshape(-1, 3), uv[keep], top[used], share[used]


# ---------------------------------------------------------------- the coat
def nearest(want, have):
    who = np.empty(len(want), 'i8')
    want, have = want.astype('f4'), have.astype('f4')
    size = (have * have).sum(1)
    for i in range(0, len(want), 3000):
        w = want[i:i + 3000]
        who[i:i + 3000] = (size - 2 * w @ have.T).argmin(1)
    return who


def length(p, n, pull, at):
    """How long the coat is where it grows, and how thick it stands: (cm, share)."""
    z, y = p[:, 2] / H, p[:, 1] / H

    def of(*names):
        return sum(pull[:, at[k]] for k in names)
    trunk = of('Pelvis', 'Spine', 'Spine1', 'L-Clavicle', 'R-Clavicle')
    neck = of('Neck', 'Neck1', 'Neck2')
    arm, thigh = of('L-UpperArm', 'R-UpperArm'), of('L-Thigh', 'R-Thigh')
    shin = of('L-Forearm', 'R-Forearm', 'L-Calf', 'R-Calf')
    tail = of('Tail', 'Tail1', 'Tail2')
    low = 1 - step(.39, .50, z)
    # Longest at the chest and behind the forelegs, short again in front of the thighs so that their outline stays
    back = step(-.10, .17, y)
    cm = trunk * (5 + low * (21 - 13 * back)) + neck * (8 + 9 * (1 - step(.50, .66, z))) + arm * (9 + 9 * low) + thigh * 5.5 + shin * 5 * step(.27, .36, z) + tail * 12
    share = trunk * (.22 + low * (.9 - .45 * back)) + neck * .7 + arm * .8 + thigh * .30 + shin * .3 * step(.27, .34, z) + tail * .9
    share *= np.where((z > .735) & (p[:, 1] < -48), 0, 1) * (1 - step(.45, .9, pull[:, at['Head']]))  # up to the jaws and the ears
    return cm, share


def grow(pos, tri, normal, top, share, at):
    """Locks as thin, folded, pointed strips: (points, triangles, uv, bones, weights); uv is (a number of its own, cm from the root / 50)."""
    rng = np.random.default_rng(12)
    pull = np.zeros((len(pos), len(at)))
    np.put_along_axis(pull, top, share, 1)
    c = pos[tri]
    area = np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1)
    mid = tri[:, 0]
    cm, dense = length(pos[mid], normal[mid], pull[mid], at)
    # The skin is full of modelled tufts: broad directions come from a smoothed one
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
    calm = normal.copy()
    for _ in range(40):
        calm = unit(calm + np.stack([np.bincount(a, calm[b, k], len(pos)) for k in range(3)], 1) / np.maximum(np.bincount(a, minlength=len(pos)), 1)[:, None])

    w = area * dense
    pick = rng.choice(len(tri), STRANDS, p=w / w.sum())
    u = rng.dirichlet((1, 1, 1), STRANDS)
    root = np.einsum('ij,ijk->ik', u, c[pick])
    n = calm[mid[pick]]
    size = cm[pick] * rng.uniform(.55, 1.2, STRANDS)
    # Locks: every strand leans towards the strand that leads its lock
    lead = rng.choice(STRANDS, STRANDS // 16, replace=False)
    boss = lead[nearest(np.hstack([root, n * 6]), np.hstack([root[lead], n[lead] * 6]))]
    # Torn, not cut: most locks stay short, a few hang far below the others, and gaps drift along the body
    torn = .42 + 1.05 * rng.random(STRANDS)[boss] ** 1.7
    drift = .82 + .30 * np.sin(root[boss, 1] / 7.3 + 2.1 * np.sin(root[boss, 1] / 17. + root[boss, 0] / 9.))
    size = (size * .4 + size[boss] * .6) * np.where(size[boss] > 9, torn * drift, 1.)
    wild = rng.normal(0, 1, (STRANDS, 3))
    wild = .35 * wild + .65 * wild[boss]

    fall = np.array([0, .5, -1.])
    way = fall - (n @ fall)[:, None] * n
    # Under the belly the coat has nowhere to lie and hangs at once
    way = unit(unit(way) + .24 * n + .26 * wild)  # close to the skin: a coat that stands off makes the animal a yak
    few = rng.choice(len(pos), 24000, replace=False)
    line = np.empty((STRANDS, STEPS + 1, 3))
    line[:, 0] = root - n * .4
    for k in range(STEPS):
        t = (k + 1) / STEPS
        curl = np.stack([np.sin(t * 5 + 9 * wild[:, 1]), np.cos(t * 4 + 7 * wild[:, 0]), np.zeros(STRANDS)], 1)
        way = unit(way + np.array([0, 0, -1.]) * (.10 + .30 * step(6, 26, size))[:, None] + .10 * curl)
        p = line[:, k] + way * (size / STEPS)[:, None]
        q = few[nearest(p, pos[few])]
        d = ((p - pos[q]) * calm[q]).sum(1)
        p += calm[q] * np.where((d < SKIN) & (d > -9), SKIN - d, 0)[:, None]
        line[:, k + 1] = p
    t = np.linspace(0, 1, STEPS + 1)
    together = (.82 * t ** 1.3)[None, :, None]
    line = line * (1 - together) + (line[boss] + .16 * (root - root[boss])[:, None]) * together

    # The strips: a ridge in the middle, so that they catch light like something round
    tangent = unit(np.gradient(line, axis=1))
    out = unit(n[:, None] + .55 * wild[:, None])
    side = unit(np.cross(tangent, out))
    out = np.cross(side, tangent)
    wide = (rng.uniform(.13, .36, STRANDS) * (.75 + .5 * step(5, 26, size)))[:, None] * (1 - .92 * t ** 1.7)  # broader ones look like leaves close up
    ring = np.stack([line - side * wide[..., None], line + out * wide[..., None] * .55, line + side * wide[..., None]], 2)
    points = ring.reshape(-1, 3)
    uv = np.empty((STRANDS, STEPS + 1, 3, 2))
    uv[..., 0] = (.65 * rng.random(STRANDS)[boss] + .35 * rng.random(STRANDS))[:, None, None]
    uv[..., 1] = (size[:, None] * t)[..., None] / 50
    faces = []
    for k in range(STEPS):
        for j in (0, 1):
            i0, i1, i2, i3 = k * 3 + j, k * 3 + j + 1, k * 3 + j + 3, k * 3 + j + 4
            faces += [(i0, i1, i2), (i1, i3, i2)]
    tris = (np.array(faces)[None] + np.arange(STRANDS)[:, None, None] * 3 * (STEPS + 1)).reshape(-1, 3)
    # A lock is carried by the skin its leader grows from, so that it does not split when the animal bends
    from_ = few[nearest(root * .5 + root[boss] * .5, pos[few])]
    each = np.repeat(from_, 3 * (STEPS + 1))
    print('coat: %d strands, %.0f to %.0f cm, %d triangles, lowest point %.0f cm' % (STRANDS, *np.percentile(size, (5, 95)), len(tris), points[:, 2].min()))
    return points, tris, uv.reshape(-1, 2), top[each], share[each]


def look(pos, normal, hair, name='hair.png'):
    """Side, front and three quarters; the strips are filled with points."""
    p, t = hair[0], hair[1]
    u = np.random.default_rng(3).dirichlet((1, 1, 1), (len(t), 5))
    many = np.einsum('tkj,tjc->tkc', u, p[t]).reshape(-1, 3)
    n = np.repeat(unit(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])), 5, 0)
    paint = np.concatenate([np.full((len(pos), 3), (95., 100, 105)), np.full((len(many), 3), (190., 175, 140))])
    pts, nrm = np.concatenate([pos, many]), np.concatenate([normal, n])
    imgs = []
    for right, up, box in (((0, 1, 0), (0, 0, 1), (-95, -4, 95, 206)), ((1, 0, 0), (0, 0, 1), (-55, -4, 55, 206)), ((.62, .785, 0), (0, 0, 1), (-90, -4, 90, 206))):
        imgs.append(sl.picture(pts, nrm, right, up, box, 4.5, color=paint, spread=2))
    sl.save(os.path.join(sl.OUT, name), sl.side_by_side(imgs))


def main():
    import stag_rig as r
    src = r.Source()
    pos, tri, uv = r.thin()
    top, share, _ = r.weights(src, pos, tri, sl.normals(pos, tri))
    pos, tri, uv, top, share = bare(pos, tri, uv, top, share)
    normal = sl.normals(pos, tri)
    look(pos, normal, grow(pos, tri, normal, top, share, r.AT))


if __name__ == '__main__':
    main()
