"""The Wakecleaver: what the keeper of the steles leaves behind. A broad blade with one edge, hewn from dark stone that lay in the river of stars: straight in the back, with a piece broken out
of it, heavy towards its end; a thin vein of the river runs through it. Needs numpy. Used by fighter_rig.py (in the hand), realm_props.py (in the ground) and slot_art.py (on the screen).

uv of the blade: x from -1 at the back to 1 at the edge, y from 0 at the hilt to 1 at the point; of what holds it: x is 3.
"""
import numpy as np

LONG = 112.                                    # cm from the guard to the point

BACK = ((0, -2.6), (20, -2.9), (52, -3.2), (58, -3.3), (60.5, -1.5), (66, -1.1), (69, -3.0), (74, -3.6), (96, -3.5), (105, -2.6), (110, -.6), (112, 1.1))
EDGE = ((0, 2.7), (6, 2.5), (12, 3.2), (40, 3.7), (66, 4.6), (84, 5.7), (94, 5.9), (102, 5.0), (108, 3.2), (112, 1.2))
ACROSS = np.array((0., .05, .22, .37, .40, .43, .46, .60, .80, .93, 1.))
THICK = np.array((0., .92, 1., .98, .62, .62, .98, .92, .58, .24, 0.))  # the vein lies in a groove, the edge is ground thin


def blade(top, d, e, size=1., wide=1.):
    """(points, triangles, uv). top: where it begins; d: along it; e: where its edge looks. wide: how much broader than it is, for small pictures."""
    s = np.unique(np.concatenate([np.linspace(-1.5, 56, 48), np.linspace(56, 72, 34), np.linspace(72, 100, 30), np.linspace(100, LONG, 26)]))
    back, edge = (np.interp(s, *np.array(k, float).T) for k in (BACK, EDGE))
    chips = .16 * np.sin(s * 1.9 + 1.) * np.sin(s * .53) + .12 * np.sin(s * 4.7)            # hewn, not ground: the back is never quite straight
    back = back + chips * np.clip((108 - s) / 8, 0, 1)
    edge = edge - .10 * np.abs(np.sin(s * .83)) ** 9                                       # and the edge has been used
    thick = .78 * (1 - .35 * s / LONG) * np.clip((LONG + .4 - s) / 9, 0, 1) ** .5
    f = np.cross(d, e)
    n, pts, uv, tri = len(ACROSS), [], [], []
    for side in (1., -1.):
        w = (back[:, None] + (edge - back)[:, None] * ACROSS) * wide
        rough = 1 + .10 * np.sin(s[:, None] * 1.3 + 7 * ACROSS + 2 * side) * (ACROSS < .36)
        p = top + size * (s[:, None, None] * d + w[..., None] * e + side * (thick[:, None] * THICK * rough * wide)[..., None] * f)
        a = (np.arange(len(s) - 1)[:, None] * n + np.arange(n - 1)).ravel()
        q = np.vstack([np.stack([a, a + n, a + n + 1], 1), np.stack([a, a + n + 1, a + 1], 1)])
        c = p.reshape(-1, 3)[q]
        if (np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]) @ f * side).sum() < 0:
            q = q[:, ::-1]
        tri.append(q + len(pts) * len(s) * n)
        pts.append(p.reshape(-1, 3))
        uv.append(np.stack(np.broadcast_arrays(2 * ACROSS - 1, np.clip(s / LONG, 0, 1)[:, None]), -1).reshape(-1, 2))
    return np.vstack(pts), np.vstack(tri), np.vstack(uv)


def collar(top, d, e, size=1.):
    """A half moon of the same stone that lies over the guard, its horns towards the point."""
    f, g = np.cross(d, e), np.linspace(-1, 1, 33)
    middle = top + size * ((-1.9 + 5.2 * g[:, None] ** 2) * d + 8.6 * g[:, None] * e)
    a = np.arange(15) * 2 * np.pi / 14
    fat = 2.0 * np.sqrt(np.clip(1 - np.abs(g) ** 3, 0, 1)) + .05
    along = np.gradient(middle, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    up = np.cross(f, along)
    p = middle[:, None] + size * fat[:, None, None] * (np.cos(a)[None, :, None] * up[:, None] + .82 * np.sin(a)[None, :, None] * f)
    i, j = np.meshgrid(np.arange(32), np.arange(14), indexing='ij')
    q = (i * 15 + j).ravel()
    t = np.vstack([np.stack([q, q + 1, q + 16], 1), np.stack([q, q + 16, q + 15], 1)])
    p = p.reshape(-1, 3)
    c = p[t] - np.repeat(middle, 15, 0)[t].mean(1, keepdims=True)
    if np.einsum('ij,ij->', c[:, 0], np.cross(c[:, 1], c[:, 2])) < 0:
        t = t[:, ::-1]
    return p, t, np.column_stack([np.full(len(p), -.75), np.repeat(.05 + .02 * g, 15)])


def merged(parts):
    first = np.cumsum([0] + [len(k[0]) for k in parts])
    return np.vstack([k[0] for k in parts]), np.vstack([k[1] + i for k, i in zip(parts, first)]), np.vstack([k[2] for k in parts])
