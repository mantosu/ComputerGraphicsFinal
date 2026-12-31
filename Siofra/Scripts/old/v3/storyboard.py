"""Quick pictures of the film without Unreal: the real lenses, bones and falling columns, clay surfaces and a guess at the fog.

    python storyboard.py 12 45 57 ...      (the user's Python 3.12, for numpy) writes Saved/DragonCheck/board.png, one picture per second asked for
"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aldreth_cue as cue  # noqa: E402
import events  # noqa: E402
import glb_read  # noqa: E402
import ruin_mesh as rm  # noqa: E402
import twin_mesh as tm  # noqa: E402
import twin_rig as rig  # noqa: E402
import views  # noqa: E402

FULL = 'full' in sys.argv  # storyboard.py 70 91 full
W, H = (960, 540) if FULL else (480, 270)
FOG = np.array([26., 38., 84.])


def live():
    """Skulls and eyes straight from the bones, so that points.json need not be made again for every change of pose."""
    bones = rig.lite_rest()[0]
    still = {w: (rig.undo(rig.chain(w)[-1]), tm.bender(w)) for w in 'AB'}

    def spot(name, t):
        kind, w = name[:-1], name[-1]
        back, f = still[w]
        x, z = tm.EYE
        p = dict(skull=(14.6, 1., 18.4), eyeL=(x, 2.1, z), eyeR=(x, -1.4, z))[kind]
        frame = int(round(t * cue.FPS))
        skull = rig.then(rig.then(rig.stand(t), rig.chest(bones, frame)), rig.chain(w, cue.neck(w, t))[-1])
        return rig.then(skull, rig.then(back, (rig.ONE, f(p))))[1]
    return spot


def tube(a, b, r, seg=14):
    """A closed cylinder between two points."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, (0, 0, 1.) if abs(d[2]) < .9 else (0, 1., 0))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    ang = np.arange(seg) * 2 * math.pi / seg
    ring = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v
    pos = np.concatenate([a + ring * r, b + ring * r, [a], [b]])
    tri = []
    for i in range(seg):
        j = (i + 1) % seg
        tri += [(i, j, seg + i), (j, seg + j, seg + i), (2 * seg, j, i), (2 * seg + 1, seg + i, seg + j)]
    return pos, np.array(tri)


def turned(roll, pitch, yaw):
    """Unreal's rotator as a matrix: a positive roll leans the top towards +y, a positive pitch lifts the nose."""
    (sr, cr), (sp, cp), (sy, cy) = ((math.sin(math.radians(v)), math.cos(math.radians(v))) for v in (roll, pitch, yaw))
    return np.array([[cp * cy, sr * sp * cy - cr * sy, -(cr * sp * cy + sr * sy)], [cp * sy, sr * sp * sy + cr * cy, cy * sr - cr * sp * sy], [sp, -sr * cp, cr * cp]])


def stage_parts(t):
    """[(points on the stage, triangles, colour)]"""
    res = []
    if FULL:  # only the body, with every plate and scar
        pull, source = [], []
        pos, _, tri = tm.twin_body(3, pull, source)
        bones = rig.lite_rest()[0]
        used = {b for w in pull for b in w}
        now = rig.pose(bones, int(round(t * cue.FPS)))
        p = np.array(rig.carried(pos, [pull[i] for i in source], {b: now[b] for b in used}, {b: (rig.ONE, bones[b][0]) for b in used}))
        return [(np.array(views.AT) + p * (-views.TALL * 100, -views.TALL * 100, views.TALL * 100), np.array(tri), (170, 170, 168))]
    if t >= cue.HERE_FROM:
        tint = [(150, 150, 150), (150, 175, 205), (160, 152, 195), (140, 140, 140), (128, 104, 110), (215, 208, 185), (180, 130, 120), (225, 215, 190)]
        for (pos, tri), col in zip(rig.lite_parts([t])[t], tint):
            p = np.array(pos)
            res.append((np.stack([views.AT[0] - p[:, 0] * views.TALL * 100, views.AT[1] - p[:, 1] * views.TALL * 100, views.AT[2] + p[:, 2] * views.TALL * 100], 1), np.array(tri), col))
    for c in range(len(cue.COLUMNS)):
        for k, (x, y, z, roll, pitch, yaw) in enumerate(events.pieces(c, t)):
            half = (rm.CUTS[k + 1] - rm.CUTS[k]) / 2
            pos, tri = tube((0, 0, -half), (0, 0, half), rm.RADIUS)
            res.append((pos @ turned(roll, pitch, yaw).T + (x, y, z), tri, (165, 165, 170)))
    for i in range(16):  # what is left of the ring behind the visitor
        a = 2 * math.pi * (i + .5) / 16
        if 4700 * math.cos(a) < 1000:
            high = 3200 if i % 3 else 1700
            res.append(tube((4700 * math.cos(a), 4700 * math.sin(a), 0), (4700 * math.cos(a), 4700 * math.sin(a), high), rm.RADIUS) + ((120, 120, 126),))
    x, y, z = views.WHO
    if t < sum(cue.GETS_UP) / 2:
        res.append(tube((x - 85, y, 16), (x + 85, y, 18), 18) + ((230, 120, 90),))
    else:
        res.append(tube((x, y, 0), (x, y, 160), 26) + ((230, 120, 90),))
        res.append(tube((x, y, 160), (x, y, 192), 14) + ((230, 120, 90),))
    x, y, _ = views.FIRE
    res.append(tube((x, y, 0), (x, y, 318), 34) + ((130, 130, 130),))
    res.append(tube((x, y, 318), (x, y, 520), 40) + ((255, 190, 90),))
    for i, at in enumerate(cue.BOLTS):
        if 0 <= t - at < .35:
            bx, by, _ = views.bolt(i)
            res.append(tube((bx, by, 0), (bx, by, 14000), 60) + ((900, 1000, 1200),))
    return res


def picture(t):
    views.spot = views.spot if getattr(views, 'LIVE', False) else live()
    views.LIVE = True
    eye, (roll, pitch, yaw), focal = views.view(views.shot_at(t), t)
    p, y = math.radians(pitch), math.radians(yaw)
    f = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])
    r = np.array([-math.sin(y), math.cos(y), 0.])
    u = np.cross(f, r)
    roll = math.radians(roll)
    r, u = r * math.cos(roll) - u * math.sin(roll), u * math.cos(roll) + r * math.sin(roll)
    k = focal / 36. * W
    eye = np.array(eye)
    mist = cue.at(cue.TRACKS['Mist'], t) * 1e-3

    # Sky and water, pixel by pixel
    gx, gy = np.meshgrid(np.arange(W) + .5 - W / 2, H / 2 - np.arange(H) - .5)
    ray = f + gx[..., None] / k * r + gy[..., None] / k * u
    ray /= np.linalg.norm(ray, axis=2, keepdims=True)
    up = np.clip(ray[..., 2], 0, 1)[..., None]
    img = np.array([22., 32., 70.]) * (1 - up) ** 3 + np.array([6., 8., 20.])
    down = ray[..., 2] < -1e-3
    far = np.where(down, eye[2] / np.maximum(-ray[..., 2], 1e-3), 3e4)
    hit = eye + ray * far[..., None]
    lines = ((np.abs((hit[..., 0] / 1000 + .5) % 1 - .5) < .012 + far / 4e5) | (np.abs(((hit[..., 1] - cue.AXIS) / 1000 + .5) % 1 - .5) < .012 + far / 4e5))
    img = np.where(down[..., None], np.where(lines[..., None], 30., 20.) * np.array([.8, .95, 1.5]), img)
    deep = np.where(down, far, 3e4)
    img = img + (FOG - img) * (1 - np.exp(-mist * np.minimum(deep, 14000)))[..., None]
    img, deep = img.reshape(-1, 3), np.full(W * H, 1e5)  # the water is a mirror: everything is drawn a second time below it

    at, dist, tone = [], [], []
    sun = np.array([-.35, -.45, .82])
    parts = stage_parts(t)
    parts += [(np.stack([p[:, 0], p[:, 1], -np.abs(p[:, 2])], 1), tri, tuple(c * .5 for c in col)) for p, tri, col in parts]
    for pos, tri, col in parts:
        q = pos - eye
        z = q @ f
        a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
        ok = np.minimum(np.minimum(z[a], z[b]), z[c]) > 30
        a, b, c = a[ok], b[ok], c[ok]
        n = np.cross(pos[b] - pos[a], pos[c] - pos[a])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        n *= np.where((n * (eye - pos[a])).sum(1) > 0, 1, -1)[:, None]
        lit = .20 + .62 * np.clip(n @ sun, 0, 1) + .22 * np.clip(1 - np.abs(n @ f), 0, 1)
        shade = np.array(col) * lit[:, None]
        sx, sy = W / 2 + k * (q @ r) / np.maximum(z, 1), H / 2 - k * (q @ u) / np.maximum(z, 1)
        A, B, C = (np.stack([sx[i], sy[i], 1 / z[i]], 1) for i in (a, b, c))
        lo, hi = np.minimum(np.minimum(A, B), C), np.maximum(np.maximum(A, B), C)
        seen = (hi[:, 0] > 0) & (lo[:, 0] < W) & (hi[:, 1] > 0) & (lo[:, 1] < H)
        size = np.maximum(hi - lo, 0)[:, :2].max(1)
        for step in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024):
            pick = seen & (size * 1.5 <= step) & (size * 1.5 > (step / 2 if step > 1 else -1))
            if not pick.any():
                continue
            i, j = np.meshgrid(np.arange(step + 1), np.arange(step + 1))
            keep = i + j <= step
            g, h = i[keep] / step, j[keep] / step
            for part in np.array_split(np.nonzero(pick)[0], 1 + pick.sum() * len(g) // 4000000):
                s = A[part][:, None] * (1 - g - h)[None, :, None] + B[part][:, None] * g[None, :, None] + C[part][:, None] * h[None, :, None]
                x, y_ = np.floor(s[..., 0]).astype(int), np.floor(s[..., 1]).astype(int)
                good = (x >= 0) & (x < W) & (y_ >= 0) & (y_ < H)
                at.append((y_ * W + x)[good])
                dist.append(1 / s[..., 2][good])
                tone.append(np.broadcast_to(shade[part][:, None], s.shape)[good])
    at, dist, tone = np.concatenate(at), np.concatenate(dist), np.concatenate(tone)
    near = dist < deep[at]
    at, dist, tone = at[near], dist[near], tone[near]
    order = np.argsort(-dist)
    at, dist, tone = at[order], dist[order], tone[order]
    img[at] = tone + (FOG - tone) * (1 - np.exp(-mist * dist))[:, None]
    return np.clip(img, 0, 255).astype(np.uint8).reshape(H, W, 3)


def poses(which, rows):
    """Where a neck pose puts the skull of the standing animal, and where the snout points: elevation and bearing off the axis."""
    back = rig.undo(rig.chain(which)[-1])
    f = tm.bender(which)
    for name, turns in rows:
        m = rig.chain(which, turns)[-1]
        a, b = (rig.then(m, rig.then(back, (rig.ONE, f(p))))[1] for p in ((12., .37, 18.6), (17., .37, 17.6)))
        d = [q - p for p, q in zip(a, b)]
        print('%-34s skull at %s  looks %+4.0f up, %+4.0f aside' % (name, tuple(int(v) for v in views.stage(a)), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), math.degrees(math.atan2(d[1], d[0]))))


def main(times, name='board'):
    rig.lite_rest()  # made once here, or every worker would make it and they would get in each other's way
    with ProcessPoolExecutor(min(8, len(times))) as pool:
        got = list(pool.map(picture, times))
    wide = 3 if len(got) > 4 else 2 if len(got) > 1 else 1
    rows = -(-len(got) // wide)
    sheet = np.full((rows * (H + 6), wide * (W + 6), 3), 90, np.uint8)
    for i, g in enumerate(got):
        y, x = i // wide * (H + 6), i % wide * (W + 6)
        sheet[y:y + H, x:x + W] = g
    path = os.path.join(HERE, '..', 'Saved', 'DragonCheck', name + '.png')
    glb_read.png(path, sheet.shape[1], sheet.shape[0], bytearray(sheet.tobytes()))
    print(os.path.normpath(path), ' '.join('%g' % t for t in times))


if __name__ == '__main__':
    if sys.argv[1] == 'poses':  # storyboard.py poses A 6,-30,0,-20,66,2,-16 ... ; without numbers the named ones of aldreth_cue.py
        asked = [(v, [float(x) for x in v.split(',')]) for v in sys.argv[3:]]
        poses(sys.argv[2], asked or [(k, v) for k, v in vars(cue).items() if k.isupper() and isinstance(v, tuple) and len(v) == 7 and isinstance(v[0], float)])
    else:
        main([float(v) for v in sys.argv[1:] if v != 'full'], 'board_full' if FULL else 'board')
