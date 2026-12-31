"""Look for single frames that jump: python flicker_check.py Draft|Final|Ancestor[Draft]|AncestorRoad[Draft]|AncestorGate[Draft]

Every frame is compared with the ones around it on a 160 x 90 grid. A frame that differs from both neighbours far more than those differ
from each other has flashed; a step much larger than the steps around it is a pop. Cuts are expected and left out.
Prints what is suspicious, worst first. Needs numpy and ffmpeg.
"""
import os
import subprocess
import sys

import numpy as np

import aldreth_cue
import ancestor_cue

W, H = 160, 90


class cue:  # of the film that is looked at; see main()
    FPS, SHOTS = aldreth_cue.FPS, aldreth_cue.SHOTS


def frames(kind):
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Saved', 'Movie', kind)
    ext = 'png' if kind == 'Final' else 'jpeg'
    raw = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-start_number', '0', '-framerate', str(cue.FPS), '-i', os.path.join(folder, 'f.%04d.' + ext),
                          '-vf', 'scale=%d:%d:flags=area,format=gray' % (W, H), '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)


def main(kind):
    if kind.startswith('Ancestor'):
        cue.FPS = ancestor_cue.FPS
        cue.SHOTS = [(shot, lo / cue.FPS) for shot, (lo, _) in ancestor_cue.frames(kind.replace('Draft', '')).items()]
    f = frames(kind)
    n = len(f)
    known = {int(round(first * cue.FPS)) + k for _, first in cue.SHOTS for k in (-1, 0, 1)}

    # blocks of 10 x 10: a small thing that jumps must not drown in a quiet picture
    def blocks(d):
        return np.abs(d).reshape(-1, H // 10, 10, W // 10, 10).mean((2, 4)).reshape(len(d), -1)
    step = blocks(f[1:] - f[:-1])  # step[i]: from i to i + 1
    over = blocks(f[2:] - f[:-2])
    found = []
    for i in range(3, n - 4):
        if i in known:
            continue
        flash = float((np.minimum(step[i - 1], step[i]) - over[i - 1]).max())
        around = np.maximum.reduce([step[i - 3], step[i - 2], step[i], step[i + 1]])
        pop = float((step[i - 1] - 1.6 * around).max())
        if flash > 4 or pop > 5:
            found.append((max(flash, pop), i, 'flash' if flash > pop else 'pop'))
    found.sort(reverse=True)
    print('%d frames, %d suspicious' % (n, len(found)))
    for v, i, what in found[:40]:
        where = step[i - 1].argmax()
        print('%7.2f s  frame %d  %-5s %5.1f  %-8s at %d%% , %d%% of the picture' % (
            i / cue.FPS, i, what, v, [s for s, a in cue.SHOTS if a <= i / cue.FPS][-1], (where % (W // 10) + .5) * 1000 / W, (where // (W // 10) + .5) * 1000 / H))


if __name__ == '__main__':
    main(*sys.argv[1:])
