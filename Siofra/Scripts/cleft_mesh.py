"""The two rock walls that close the valley and leave a cleft for the river. Plain Python, no Unreal imports."""
import math

from boss_mesh import curve
from slice_mesh import noise, smooth

# Foot of each wall seen from above: along the front of the cliff, round the corner, then into the cleft
WALLS = dict(
    R=((15150, 3900), (15600, 1900), (15980, 400), (16330, -700), (16680, -1400), (17250, -1620), (18100, -1480), (18800, -1000), (19300, 0)),
    L=((15350, -7200), (15950, -5200), (16420, -3700), (16740, -2720), (17350, -2440), (18200, -2380), (19300, -1950), (20000, -900), (20200, 0)))
CORNER = dict(R=(16680, -1400), L=(16740, -2720))
STEP = 11.


def outline(side, step=STEP):
    """Evenly spaced points along the foot: x, y, normal towards the open air, distance past the corner."""
    line = curve(WALLS[side], 900)
    pts, need = [line[0]], step
    for a, b in zip(line, line[1:]):
        size = math.dist(a, b)
        at = 0.
        while size - at >= need:
            at += need
            pts.append((a[0] + (b[0] - a[0]) * at / size, a[1] + (b[1] - a[1]) * at / size))
            need = step
        need -= size - at
    corner = min(range(len(pts)), key=lambda i: math.dist(pts[i], CORNER[side]))
    res = []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 25)], pts[min(len(pts) - 1, i + 25)]
        n = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        res.append((x, y, dy, -dx, (i - corner) * step) if side == 'R' else (x, y, -dy, dx, (i - corner) * step))
    return res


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


def lean(z, past):
    """How far the wall stands out over its foot: the cliff falls back, the lips of the cleft close overhead."""
    near = 1. if past > 0 else math.exp(-(past / 800.) ** 2)
    return near * 290 * smooth(250, 3000, z) - (1 - near) * .2 * max(z, 0)


def wall(side):
    line = outline(side)
    rows, uvs = [], []
    count = 0
    for x, y, nx, ny, past in line:
        s = past + (0 if side == 'R' else 40000)
        top = 4100 + 800 * noise(s / 1300., 1.5) + 330 * noise(s / 330., 7.5) + 110 * noise(s / 90., 3.5)
        inner = 1 - .35 * smooth(-200, 300, past)
        count = count or int(4900 / STEP)
        row, uv = [], []
        for j in range(count + 1):
            z = -280 + (top + 280) * j / count
            off = lean(z, past)
            px, py = x + nx * off, y + ny * off
            tz = z + .30 * px + .12 * py  # tilted beds
            warp = 40 * noise(px / 160., py / 160., z / 160.)
            d = 230 * noise(px / 850., py / 850., z / 700.) + 80 * noise(px / 260., py / 260., tz / 200.)
            d += 150 * facet((px + warp) / 420., (py + warp) / 420., tz / 260.)
            d *= inner
            row.append((px + nx * d, py + ny * d, z))
            uv.append((s / 100., z / 100.))
        ex, ey, ez = row[-1]
        for k in range(1, 27):  # the top runs back out of sight
            back = 105. * k
            qx, qy = ex - nx * back, ey - ny * back
            row.append((qx, qy, ez + .16 * back + 190 * noise(qx / 420., qy / 420., 5) * smooth(0, 400, back) + 60 * noise(qx / 120., qy / 120., 6)))
            uv.append((s / 100., (ez + back) / 100.))
        rows.append(row)
        uvs.append(uv)
    # Chip edges that run along the grid come out as combs; a light blur turns them into worn edges
    for _ in range(2):
        rows = [[tuple((r[max(j - 1, 0)][k] + 2 * r[j][k] + r[min(j + 1, len(r) - 1)][k]) / 4 for k in range(3)) for j in range(len(r))] for r in rows]
        rows = [[tuple((p[k] + 2 * q[k] + s[k]) / 4 for k in range(3)) for p, q, s in zip(rows[max(i - 1, 0)], rows[i], rows[min(i + 1, len(rows) - 1)])]
                for i in range(len(rows))]
    # Small chips go on after the blur and keep their hard edges
    for (_, _, nx, ny, _), row in zip(line, rows):
        for j, (px, py, z) in enumerate(row):
            tz = z + .30 * px + .12 * py
            warp = 22 * noise(px / 70., py / 70., z / 70.)
            d = 58 * facet((px - warp) / 125. + 9, (py + warp) / 125., (tz + warp) / 62.)
            d += 20 * facet((px + warp) / 44. + 3, (py - warp) / 44., tz / 25.)
            d += 4 * noise(px / 17., py / 17., z / 15.)
            row[j] = (px + nx * d, py + ny * d, z + .25 * d)
    n, tri = len(rows[0]), []
    for i in range(len(rows) - 1):
        for j in range(n - 1):
            a, b = i * n + j, (i + 1) * n + j
            tri += ((a, b, b + 1), (a, b + 1, a + 1)) if side == 'R' else ((a, b + 1, b), (a, a + 1, b + 1))
    return [p for r in rows for p in r], [u for r in uvs for u in r], tri


MESHES = dict(SM_CleftR=lambda: wall('R'), SM_CleftL=lambda: wall('L'))
