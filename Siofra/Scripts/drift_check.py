"""How far the picture shifts from each frame to the next, in pixels of the draft: python drift_check.py Draft 138.5 145 [x0 y0 x1 y1 in percent]

A smooth camera or animal gives a smooth curve; a stutter shows as a step that its neighbours do not share. Needs numpy and ffmpeg.
"""
import os
import subprocess
import sys

import numpy as np

import aldreth_cue as cue

W, H = 640, 360


def main(kind, a, z, *box):
    lo, hi = int(float(a) * cue.FPS) + 1, int(float(z) * cue.FPS) - 1
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Saved', 'Movie', kind)
    raw = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-start_number', str(lo), '-framerate', '30', '-i', os.path.join(folder, 'f.%04d.' + ('png' if kind == 'Final' else 'jpeg')),
                          '-frames:v', str(hi - lo), '-vf', 'scale=%d:%d,format=gray' % (W, H), '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
    if box:
        x0, y0, x1, y1 = (float(v) / 100 for v in box)
        f = f[:, int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)]
    h, w = f.shape[1:]
    win = np.outer(np.hanning(h), np.hanning(w))
    spec = [np.fft.rfft2((g - g.mean()) * win) for g in f]
    got = []
    for p, q in zip(spec, spec[1:]):
        c = q * np.conj(p)
        c = np.fft.irfft2(c / (np.abs(c) + 1e-3 * np.abs(c).max()), s=(h, w))
        y, x = np.unravel_index(c.argmax(), c.shape)

        def fine(m, o, n):  # peak of a parabola through three points
            d = m - 2 * o + n
            return .5 * (m - n) / d if d else 0.
        dx = x + fine(c[y, x - 1], c[y, x], c[y, (x + 1) % w])
        dy = y + fine(c[y - 1, x], c[y, x], c[(y + 1) % h, x])
        got.append((dx - w if dx > w / 2 else dx, dy - h if dy > h / 2 else dy))
    got = np.array(got)
    kink = np.linalg.norm(got[1:-1] - (got[:-2] + got[2:]) / 2, axis=1)
    print('%d steps, shift up to %.2f px a frame, kinks: median %.2f, worst %.2f px' % (len(got), np.linalg.norm(got, axis=1).max(), np.median(kink), kink.max()))
    for i in np.argsort(-kink)[:8]:
        print('  %.2f s  frame %d  %s' % ((lo + i + 2) / cue.FPS, lo + i + 2, ' '.join('(%.1f %.1f)' % tuple(v) for v in got[max(0, i - 1):i + 4])))


if __name__ == '__main__':
    main(*sys.argv[1:])
