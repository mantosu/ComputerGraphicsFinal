"""What is it that shows at a place in the mirror?  python mirror_who.py second x y      (x, y: percent of the picture, from the upper left)

Prints where the ray goes that the water throws back there, and how close it passes the fire, the visitor and the heads.
"""
import math
import sys

import views


def ray(t, px, py):
    eye, (_, pitch, yaw), focal = views.view(views.shot_at(t), t)
    u, v = (px / 100. - .5) * 36. / focal, (.5 - py / 100.) * 20.25 / focal
    p, w = math.radians(pitch), math.radians(yaw)
    ahead = (math.cos(p) * math.cos(w), math.cos(p) * math.sin(w), math.sin(p))
    right = (-math.sin(w), math.cos(w), 0.)
    up = (-math.sin(p) * math.cos(w), -math.sin(p) * math.sin(w), math.cos(p))
    d = [ahead[i] + u * right[i] + v * up[i] for i in range(3)]
    n = math.sqrt(sum(c * c for c in d))
    return eye, [c / n for c in d]


def main(t, px, py):
    t = float(t)
    eye, d = ray(t, float(px), float(py))
    if d[2] >= 0:
        raise SystemExit('that is above the water')
    k = -eye[2] / d[2]
    hit = [eye[i] + k * d[i] for i in range(3)]
    d[2] = -d[2]
    print('water at %.0f %.0f, then up by %.1f degrees towards %.1f' % (hit[0], hit[1], math.degrees(math.asin(d[2])), math.degrees(math.atan2(d[1], d[0]))))
    for far in (3000, 6000, 9000, 12000, 15000, 18000, 21000, 25000):
        print('   %5d cm on: %6.0f %6.0f %6.0f' % ((far,) + tuple(hit[i] + far * d[i] for i in range(3))))
    things = [('fire', views.FIRE[:2]), ('visitor', views.WHO[:2])] + [(q, views.stage(views.spot(q, t))[:2]) for q in ('skullA', 'skullB')]
    flat = math.hypot(d[0], d[1])
    for name, (x, y) in things:
        along = ((x - hit[0]) * d[0] + (y - hit[1]) * d[1]) / flat
        aside = ((x - hit[0]) * d[1] - (y - hit[1]) * d[0]) / flat
        print('%-10s at %6.0f %6.0f: passes it %6.0f cm aside, %6.0f cm high' % (name, x, y, aside, hit[2] + along / flat * d[2]))


def meet(*seen):
    """The same thing seen at two moments: where the two rays come closest."""
    lines = []
    for t, px, py in (seen[:3], seen[3:]):
        eye, d = ray(float(t), float(px), float(py))
        k = -eye[2] / d[2]
        lines.append(([eye[i] + k * d[i] for i in range(3)], [d[0], d[1], -d[2]]))
    (p, a), (q, b) = lines
    dot = lambda u, v: sum(x * y for x, y in zip(u, v))
    w = [p[i] - q[i] for i in range(3)]
    ab, bottom = dot(a, b), 1. - dot(a, b) ** 2
    s, r = (ab * dot(b, w) - dot(a, w)) / bottom, (dot(b, w) - ab * dot(a, w)) / bottom
    one, two = [p[i] + s * a[i] for i in range(3)], [q[i] + r * b[i] for i in range(3)]
    print('the rays are %.1f degrees apart and pass %.0f cm from each other' % (math.degrees(math.acos(min(1., ab))), math.dist(one, two)))
    print('   at %6.0f %6.0f %6.0f, %.0f cm on' % (tuple(one) + (s,)))
    print('   at %6.0f %6.0f %6.0f, %.0f cm on' % (tuple(two) + (r,)))


if __name__ == '__main__':
    (meet if len(sys.argv) == 7 else main)(*sys.argv[1:])
