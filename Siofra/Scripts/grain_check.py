"""How grainy the finished frames are: python -E grain_check.py [folder suffix]

What moves evenly is in the middle between its neighbours in time; what flickers is not. For each shot this prints how far, on average and at the
worst hundredth, a pixel is from the mean of the frames before and after it, and how much fine detail one frame holds (blur makes that small).
Draws Saved/Movie/grain.png: one frame of each shot and, below it, where it flickers (ten times as bright). Needs numpy and ffmpeg.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ancestor_cue as cue  # noqa: E402

MOVIE = os.path.join(HERE, '..', 'Saved', 'Movie')
W, H, MANY = 1920, 1080, 5


def read(folder, first):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-start_number', str(first), '-i', os.path.join(MOVIE, folder, 'f.%04d.jpeg'), '-frames:v', str(MANY),
                          '-vf', 'scale=%d:%d' % (W, H), '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True, check=True, timeout=60).stdout
    return np.frombuffer(raw, 'u1').reshape(-1, H, W).astype('f4')


def main(kind=''):
    jobs = [(name, film + kind, (lo + hi) // 2) for film in cue.FILMS for name, (lo, hi) in cue.frames(film).items()]
    with ThreadPoolExecutor(4) as pool:
        films = list(pool.map(lambda j: read(j[1], j[2]), jobs))
    tiles = []
    print('%-8s %8s %8s %8s' % ('shot', 'flicker', 'worst 1%', 'detail'))
    for (name, _, _), f in zip(jobs, films):
        off = np.abs(f[1:-1] - (f[:-2] + f[2:]) / 2).mean(0)
        one = f[MANY // 2]
        fine = np.abs(4 * one[1:-1, 1:-1] - one[:-2, 1:-1] - one[2:, 1:-1] - one[1:-1, :-2] - one[1:-1, 2:]).mean()
        print('%-8s %8.2f %8.1f %8.2f' % (name, off.mean(), np.percentile(off, 99), fine))
        tiles.append(np.vstack([one[::3, ::3], np.clip(off * 10, 0, 255)[::3, ::3]]))
    sheet = np.vstack([np.hstack(tiles[k:k + 4]) for k in range(0, len(tiles), 4)]).astype('u1')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '%dx%d' % sheet.shape[::-1], '-i', '-', '-frames:v', '1', '-update', '1',
                    os.path.join(MOVIE, 'grain.png')], input=sheet.tobytes(), check=True, timeout=60)


if __name__ == '__main__':
    main(*sys.argv[1:])
