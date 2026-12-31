"""Draws sounds, for they are made by someone who cannot hear them: python -E -P sound_look.py a.wav [b.wav ...]

Writes Saved/Sound/look.png: a strip for each file, time to the right, pitch upwards from 40 Hz to 10 kHz (an octave has the same height everywhere),
80 dB from black to white, a line where a shot begins; below each its loudness from -60 to 0 dB.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ancestor_cue as cue  # noqa: E402
import sound  # noqa: E402
import stag_look as sl  # noqa: E402

W, H, SIZE = 1700, 330, 8192


def strip(path):
    x, rate = sound.read(path)
    x = x.mean(1)
    at = np.linspace(0, max(1, len(x) - SIZE), W).astype(int)
    s = np.abs(np.fft.rfft(np.stack([np.resize(x[i:i + SIZE], SIZE) for i in at]) * np.hanning(SIZE), axis=1)) / SIZE * 4
    want = np.geomspace(40, 10000, H + 1) * SIZE / rate
    rows = [s[:, int(a):max(int(a) + 1, int(np.ceil(b)))].max(1) for a, b in zip(want, want[1:])]
    pic = np.clip(1 + (20 * np.log10(np.array(rows)[::-1] + 1e-9) + 15) / 80, 0, 1) ** 1.3
    loud = np.array([20 * np.log10(np.sqrt(np.mean(x[i:i + SIZE] ** 2)) + 1e-9) for i in at])
    low = np.zeros((60, W))
    low[np.arange(60)[::-1, None] < np.clip(loud + 60, 0, 59)] = .6
    pic = np.vstack([pic, np.full((2, W), .4), low, np.ones((4, W))])
    for name, _, _ in cue.SHOTS:
        pic[:, min(W - 1, int(cue.start(name) * rate / len(x) * W))] = .8
    return pic


if __name__ == '__main__':
    sl.save(os.path.join(sound.WORK, 'look.png'), np.repeat((np.vstack([strip(p) for p in sys.argv[1:]]) * 255).astype('u1')[..., None], 3, 2))
