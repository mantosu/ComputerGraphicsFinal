"""The mountains. Two walls close the valley of the river and leave a cleft; behind the cleft they part again and stand round the square, the stairs and the
road, and only at its far end one sees between them over the water, to a ridge on the other side. A ring closes the river's own valley. Plain Python, no
Unreal imports."""
import math

from boss_mesh import curve
from slice_mesh import noise, river_y, smooth
from way_shape import ROAD_AT

GATE_AT = (17600., -1900.)      # the gate of mist stands across the cleft here

# Foot of each wall seen from above: along the front of the cliff, round the corner, through the cleft, round what way_shape.py lays out behind it (on the
# right close to the square and the stairs, on the left far off across the water), and out of sight
WALLS = dict(
    R=((15150, 3900), (15600, 1900), (15980, 400), (16330, -700), (16680, -1400), (17250, -1540), (17900, -1470), (18600, -1440), (19020, -1130), (19250, -350),
       (19800, 250), (20900, 480), (22500, 380), (24000, 520), (25100, 700), (26200, 1300), (27700, 1950), (30000, 1950), (31340, 1600), (32290, 700),
       (32890, -250), (33740, -450), (34840, 100), (35440, 1200)),
    L=((15350, -7200), (15950, -5200), (16420, -3700), (16740, -2720), (17300, -2400), (17900, -2410), (18600, -2450), (19020, -2770), (19230, -3700),
       (19700, -5200), (20700, -6600), (22500, -7400), (25000, -7600), (27500, -7300), (30000, -6300), (31600, -5200), (32500, -4200), (32890, -3650),
       (33740, -3450), (34840, -4000), (35440, -5100)))
CORNER = dict(R=(16680, -1400), L=(16740, -2720))
OPENS = dict(R=(19020, -1130), L=(19020, -2770))  # where the cleft ends
STEP = 11.


def points_along(line, step):
    pts, need = [line[0]], step
    for a, b in zip(line, line[1:]):
        size = math.dist(a, b)
        at = 0.
        while size - at >= need:
            at += need
            pts.append((a[0] + (b[0] - a[0]) * at / size, a[1] + (b[1] - a[1]) * at / size))
            need = step
        need -= size - at
    return pts


def faced(pts, step, right=True):
    """x, y and the normal of every point. right: the open air lies on the right hand of whoever walks along the line."""
    reach = max(1, round(275 / step))
    res = []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - reach)], pts[min(len(pts) - 1, i + reach)]
        n = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        res.append((x, y, dy, -dx) if right else (x, y, -dy, dx))
    return res


def outline(side, step=STEP):
    """Evenly spaced points along the foot: x, y, normal towards the open air, distance past the corner."""
    pts = points_along(curve(WALLS[side], 2400), step)
    corner = min(range(len(pts)), key=lambda i: math.dist(pts[i], CORNER[side]))
    return [(x, y, nx, ny, (i - corner) * step) for i, (x, y, nx, ny) in enumerate(faced(pts, step, side == 'R'))]


def opens(side):
    """How far past the corner the cleft ends."""
    return min(outline(side, 50.), key=lambda p: math.dist(p[:2], OPENS[side]))[4]


def facet(x, y, z):
    """Broken rock: every cell is a flat chip with its own height and tilt, so edges stay hard. About -1..1."""
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    best = 9.
    for i in (xi - 1, xi, xi + 1):
        for j in (yi - 1, yi, yi + 1):
            for k in (zi - 1, zi, zi + 1):
                h = (i * 73856093 ^ j * 19349663 ^ k * 83492791) * 2654435761 & 0xffffffff
                dx = x - i - (h & 1023) / 1023.
                dy = y - j - (h >> 10 & 1023) / 1023.
                dz = z - k - (h >> 20 & 1023) / 1023.
                d = dx * dx + dy * dy + dz * dz
                if d < best:
                    best, keep = d, (h, dx, dy, dz)
    h, dx, dy, dz = keep
    return (h >> 7 & 255) / 255. - .5 + 1.3 * (((h >> 3 & 255) / 255. - .5) * dx + ((h >> 13 & 255) / 255. - .5) * dy + ((h >> 21 & 255) / 255. - .5) * dz)


def lean(z, near):
    """How far the wall stands out over its foot: the cliff falls back, the lips of the cleft close overhead."""
    return near * 290 * smooth(250, 3000, z) - (1 - near) * .2 * max(z, 0)


def relief(line, step, seed, top_of, near_of, inner_of, deep=2700, low=-280, sinks=0):
    """A wall over a line of (x, y, nx, ny, s). top_of, near_of and inner_of tell for s how high it is, how much it closes overhead, how rough it is.
    sinks: how far the top comes down again at the back."""
    count = int(4900 / step)
    rows, uvs = [], []
    back_steps = max(6, round(deep / max(105., 2.5 * step)))
    for x, y, nx, ny, s in line:
        t = s + seed
        top, near, inner = top_of(s), near_of(s), inner_of(s)
        row, uv = [], []
        for j in range(count + 1):
            z = low + (top - low) * j / count
            off = lean(z, near)
            px, py = x + nx * off, y + ny * off
            tz = z + .30 * px + .12 * py  # tilted beds
            warp = 40 * noise(px / 160., py / 160., z / 160.)
            d = 230 * noise(px / 850., py / 850., z / 700.) + 80 * noise(px / 260., py / 260., tz / 200.)
            d += 150 * facet((px + warp) / 420., (py + warp) / 420., tz / 260.)
            d *= inner
            row.append((px + nx * d, py + ny * d, z))
            uv.append((t / 100., z / 100.))
        ex, ey, ez = row[-1]
        for k in range(1, back_steps + 1):  # the top runs back out of sight
            back = deep * k / back_steps
            qx, qy = ex - nx * back, ey - ny * back
            row.append((qx, qy, ez + .16 * back - sinks * smooth(500, deep, back) + 190 * noise(qx / 420., qy / 420., 5) * smooth(0, 400, back) + 60 * noise(qx / 120., qy / 120., 6)))
            uv.append((t / 100., (ez + back) / 100.))
        rows.append(row)
        uvs.append(uv)
    # Chip edges that run along the grid come out as combs; a light blur turns them into worn edges
    for _ in range(2 if step < 20 else 1):
        rows = [[tuple((r[max(j - 1, 0)][k] + 2 * r[j][k] + r[min(j + 1, len(r) - 1)][k]) / 4 for k in range(3)) for j in range(len(r))] for r in rows]
        rows = [[tuple((p[k] + 2 * q[k] + s[k]) / 4 for k in range(3)) for p, q, s in zip(rows[max(i - 1, 0)], rows[i], rows[min(i + 1, len(rows) - 1)])]
                for i in range(len(rows))]
    # Small chips go on after the blur and keep their hard edges
    for (_, _, nx, ny, _), row in zip(line, rows):
        for j, (px, py, z) in enumerate(row):
            tz = z + .30 * px + .12 * py
            warp = 22 * noise(px / 70., py / 70., z / 70.)
            d = 58 * facet((px - warp) / 125. + 9, (py + warp) / 125., (tz + warp) / 62.)
            if step < 20:
                d += 20 * facet((px + warp) / 44. + 3, (py - warp) / 44., tz / 25.)
                d += 4 * noise(px / 17., py / 17., z / 15.)
            row[j] = (px + nx * d, py + ny * d, z + .25 * d)
    return rows, uvs


def sheet(rows, uvs, right=True):
    n, tri = len(rows[0]), []
    for i in range(len(rows) - 1):
        for j in range(n - 1):
            a, b = i * n + j, (i + 1) * n + j
            tri += ((a, b, b + 1), (a, b + 1, a + 1)) if right else ((a, b + 1, b), (a, a + 1, b + 1))
    return [p for r in rows for p in r], [u for r in uvs for u in r], tri


def wall(side, part):
    """part: 0 the front and the cleft, 1 what stands round the road; the two overlap a little."""
    end = opens(side)
    step = (STEP, 24.)[part]
    line = [p for p in outline(side, step) if (p[4] < end + 500 if part == 0 else p[4] > end + 330)]
    seed = 0 if side == 'R' else 40000

    def top(s):
        t = s + seed
        high = 4100 - 900 * smooth(end - 100, end + 1900, s) + 500 * smooth(end + 5500, end + 8000, s)  # over the square stand the stars; the road lies high itself
        return high + (800 * noise(t / 1300., 1.5) + 330 * noise(t / 330., 7.5)) * (.55 + .45 * high / 4100) + 110 * noise(t / 90., 3.5)

    def near(s):
        return math.exp(-(s / 800.) ** 2) if s < 0 else math.exp(-(max(0., s - end + 300) / 700.) ** 2)

    def rough(s):
        return 1 - .35 * smooth(-200, 300, s) + .35 * smooth(end, end + 900, s)
    # Round the road the walls turn so sharply that the top of one side hung over the other like a loose slab
    return sheet(*relief(line, step, seed, top, near, rough, sinks=3600 * part), side == 'R')


# The ring round the river, in two pieces: up the left side against the current, and back along the right side. Between them the way of realm_shape.py comes in;
# both ends stand behind the rock of realm_mesh.py
RING = ([(16500, -7100)] + [(x, river_y(x) - 6250) for x in (14500, 12500, 10000, 7500, 5000)] + [(2900, -5700), (2050, -4100), (1300, -3000), (200, -2500)],
        [(200, 3000), (1500, 3200), (3200, 4000)] + [(x, river_y(x) + 6250) for x in (6000, 8500, 11000, 13500)] + [(16100, 4900)])


def ring(step=42.):
    pos, uv, tri, begun = [], [], [], 0.
    for line in RING:
        pts = points_along(curve(line, 2400), step)
        line = [(x, y, nx, ny, begun + i * step) for i, (x, y, nx, ny) in enumerate(faced(pts, step))]
        begun += len(pts) * step

        def top(s):
            return 4300 + 1300 * noise(s / 3100., 4.5) + 700 * noise(s / 1100., 1.5) + 260 * noise(s / 330., 7.5)
        p, u, t = sheet(*relief(line, step, 90000, top, lambda s: 0., lambda s: 1.5))
        tri += [(a + len(pos), b + len(pos), c + len(pos)) for a, b, c in t]
        pos += p
        uv += u
    return pos, uv, tri


def ridge(step=70.):
    """Far off across the water, behind the remains: only ever a shape in the haze."""
    pts = points_along(curve(((36600, 13800), (39300, 8500), (40900, 3200), (41400, -2000), (40800, -7600), (39100, -12600), (36300, -17000)), 1500), step)
    line = [(x, y, nx, ny, i * step) for i, (x, y, nx, ny) in enumerate(faced(pts, step))]

    def top(s):
        middle = math.exp(-((s / (len(pts) * step) - .5) / .13) ** 2)  # low where the remains lie before it
        return 3300 + 1500 * noise(s / 2600., 2.5) + 700 * noise(s / 800., 6.5) + 260 * noise(s / 260., 9.5) - 1250 * middle
    return sheet(*relief(line, step, 150000, top, lambda s: 0., lambda s: 2.2))


MESHES = dict(SM_CleftR=lambda: wall('R', 0), SM_CleftL=lambda: wall('L', 0), SM_CleftR2=lambda: wall('R', 1), SM_CleftL2=lambda: wall('L', 1), SM_CleftRing=ring,
              SM_CleftRidge=ridge)
