"""How bright is the sky in the mirror beside the sky itself?  python mirror_check.py Draft|Final 107 140 ...

A point of the water shows what lies as far above the horizon as the point lies below it. For every such pair of pixels that is sky (dark, blue, and
high up) this compares both; 1.00 would be a perfect mirror. Also counts the stars: pixels that stand out from what is around them.
"""
import math
import os
import subprocess
import sys

import numpy as np

import aldreth_cue as cue
import views

HERE = os.path.dirname(os.path.abspath(__file__))


def picture(kind, t):
    ext, w, h = ('png', 1920, 1080) if kind == 'Final' else ('jpeg', 640, 360)
    path = os.path.join(HERE, '..', 'Saved', 'Movie', kind, 'f.%04d.%s' % (round(t * cue.FPS), ext))
    raw = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True, timeout=30).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3) / 255.


def main(kind, *times):
    for t in map(float, times):
        img = picture(kind, t)
        lin = np.where(img <= .04045, img / 12.92, ((img + .055) / 1.055) ** 2.4)
        h, w, _ = img.shape
        _, (roll, pitch, yaw), focal = views.view(views.shot_at(t), t)
        f = focal / 36. * w
        x, y = np.meshgrid(np.arange(w) + .5 - w / 2, h / 2 - np.arange(h) - .5)
        p = math.radians(pitch)
        ahead, up = f * math.cos(p) - y * math.sin(p), f * math.sin(p) + y * math.cos(p)  # the lens never rolls where there is water to be seen
        # the same ray turned up, and the pixel it goes through
        depth, high = ahead * math.cos(p) - up * math.sin(p), ahead * -math.sin(p) - up * math.cos(p)
        u, v = x * f / depth + w / 2, h / 2 - high * f / depth
        ok = (up < 0) & (depth > 0) & (u > 1) & (u < w - 2) & (v > 1) & (v < h - 2)
        angle = np.degrees(np.arctan2(-up, np.hypot(ahead, x)))
        a, b = lin[ok], lin[v[ok].astype(int), u[ok].astype(int)]
        blue = lambda c: (c[:, 2] > 1.5 * c[:, 0]) & (c[:, 2] < .4)
        both = blue(a) & blue(b)
        rows = []
        for lo in range(5, 40, 5):
            k = both & (angle[ok] >= lo) & (angle[ok] < lo + 5)
            if k.sum() > 200:
                m, s = np.median(a[k], 0), np.median(b[k], 0)
                rows.append('%d deg %s' % (lo, '/'.join('%.2f' % r for r in m / s)))
        gray = lin.sum(2)
        soft = sum(np.roll(np.roll(gray, i, 0), j, 1) for i in (-3, 0, 3) for j in (-3, 0, 3)) / 9
        star = gray > 2.2 * soft + .02
        print('%6.1f s  mirror / sky r/g/b: %s   stars per 10000 px: above %.1f, below %.1f' % (t, ', '.join(rows) or 'nothing to compare', 1e4 * star[up > 0].mean(), 1e4 * star[up < 0].mean()))


if __name__ == '__main__':
    main(*sys.argv[1:])
