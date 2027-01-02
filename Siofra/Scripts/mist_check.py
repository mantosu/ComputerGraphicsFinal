"""Where on the way the wall of mist before the last great one offers itself: python mist_check.py

The same test as ASiofraKeeper::Find(), for every point of SiofraRealm.inl and for places beside it."""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, '../Source/Siofra/SiofraRealm.inl'), encoding='utf-8') as f:
    TEXT = f.read()
N = r'(-?[\d.]+)f'
WAY = [tuple(map(float, p)) for p in re.findall(r'\{' + ', '.join([N] * 4) + r'\}', TEXT.split('RealmWay[]')[1].split('};')[0])]
WX, WY, WZ, YAW = map(float, re.search(r'TEXT\("MistIn"\), ' + ', '.join([N] * 4), TEXT).groups())
AHEAD = (math.cos(math.radians(YAW)), math.sin(math.radians(YAW)))
WIDE = 330.


def offered(x, y, z, sideways):
    dx, dy = x - WX, y - WY
    ahead, right = dx * AHEAD[0] + dy * AHEAD[1], -dx * AHEAD[1] + dy * AHEAD[0]
    return -300. < ahead < 0. and abs(z - WZ) < 300. and (not sideways or abs(right) < WIDE)


print('%d points, the wall at %.0f %.0f %.0f' % (len(WAY), WX, WY, WZ))
for sideways in (False, True):
    metres = set()
    for i, (x, y, z, half) in enumerate(WAY):
        a, b = WAY[max(i - 1, 0)], WAY[min(i + 1, len(WAY) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        long = math.hypot(tx, ty)
        for k in range(-4, 5):  # across all that is open there
            off = half * k / 4.
            if offered(x - ty / long * off, y + tx / long * off, z, sideways):
                metres.add(i * 2)
    print('with the sides ' if sideways else 'without them   ', sorted(metres))
