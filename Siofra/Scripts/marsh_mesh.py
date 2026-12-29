"""The flat marsh in which the Ancestor Spirit is met: mud banks a hand high between sheets of standing water, and the teeth of the cave roof.

Plain Python, no Unreal imports; cm, Z up, the water lies at 0. The lens looks along +x from about (-640, 0).
"""
import math

from slice_mesh import grid, noise, smooth

SHEET = (1450., 60., 1130., 460.)  # middle and half axes of the open water the animal stands and walks in
STAND = (-20., 95., 170.)          # the bank the visitor stands on, and its radius
NEAR = (-1000, 3400, -1900, 1900)


def bed(x, y, fine=True):
    h = 30 * noise(x / 1500., y / 1000., 1) + 15 * noise(x / 430., y / 340., 2) + 6 * noise(x / 130., y / 120., 3) + 3.5  # more mud than water, as in the original
    h = 13 * math.tanh(h / 13.)
    r = math.hypot((x - SHEET[0]) / SHEET[2], (y - SHEET[1]) / SHEET[3]) + .16 * noise(x / 260., y / 210., 6)
    h += (-9 + 2 * noise(x / 190., y / 170., 7) - h) * smooth(1.12, .86, r)
    r = math.hypot(x - STAND[0], y - STAND[1]) + 45 * noise(x / 90., y / 90., 8)
    h += (5 - h) * smooth(STAND[2] + 90, STAND[2] - 40, r)
    if fine:
        h += 1.7 * noise(x / 44., y / 44., 4) + .8 * noise(x / 19., y / 19., 5)
    return h


def far():
    def h(x, y):
        inside = min(x - NEAR[0], NEAR[1] - x, y - NEAR[2], NEAR[3] - y)
        return bed(x, y, False) - 16 * smooth(5, 130, inside)
    return grid(-3000, 24000, -14000, 14000, 110, h)


def near():
    return grid(*NEAR, 12, bed)


def tooth(seed, high, spikes):
    """A cluster of stalactites, modelled standing on its root. spikes: (x, y, radius at the root, share of the height)."""
    pos, uv, tri = [], [], []
    seg, rows = 40, 90
    for n, (x0, y0, wide, part) in enumerate(spikes):
        o, first, top = seed * 7.3 + n * 19.1, len(pos), high * part
        for j in range(rows + 1):
            u = j / rows
            z = top * u
            base = wide * 1.25 * (.45 * (1 - u) ** 2.4 + .55 * (1 - u) ** .85)  # broad root, long pointed end
            bend = 11 * noise(z / 260., o, 5) * u, 11 * noise(z / 240., o, 9) * u
            for i in range(seg + 1):
                a = 2 * math.pi * (i % seg) / seg
                c, s = math.cos(a), math.sin(a)
                # Water ran down here: flutes along the length, collars across it
                r = base * (1 + .34 * noise(c * 1.7 + o, s * 1.7, z / 330.) + .20 * noise(c * 4.2 + o, s * 4.2, z / 520.) + .17 * noise(o, 3., z / 38.) + .10 * noise(c * 3 + o, s * 3, z / 24.))
                pos.append((x0 + c * r + bend[0], y0 + s * r + bend[1], z))
                uv.append((i / seg * 3., z / 200.))
        for j in range(rows):
            for i in range(seg):
                a, b = first + j * (seg + 1) + i, first + (j + 1) * (seg + 1) + i
                tri += ((a, a + 1, b + 1), (a, b + 1, b))
    return pos, uv, tri


MESHES = dict(SM_MarshFar=far, SM_MarshNear=near,
              SM_ToothA=lambda: tooth(51, 980, ((0, 0, 92, 1.), (88, 30, 58, .55), (-60, 62, 50, .38), (-20, -84, 44, .66))),
              SM_ToothB=lambda: tooth(52, 900, ((0, 0, 60, 1.), (-66, -10, 46, .72), (52, 48, 38, .34))),
              SM_ToothC=lambda: tooth(53, 860, ((0, 0, 110, .8), (105, -24, 66, 1.), (-92, 36, 60, .5), (20, 96, 48, .62), (60, -98, 40, .3))))
