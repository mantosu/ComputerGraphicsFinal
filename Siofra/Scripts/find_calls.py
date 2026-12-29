"""Looks for single clear calls in the engine's recording of birds, and for single stones in the two of falling stones.

python -E -P find_calls.py    prints them and draws Saved/Sound/calls.png (the recording, time to the right, 1 to 9 kHz upwards)

A bird slowed down three or four octaves sounds like a whale or a stag of enormous size; ancestor_sound.py uses what is found here.
"""
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine_sounds as es  # noqa: E402
import stag_look as sl  # noqa: E402

RATE = 48000


def frames(x, size, hop):
    n = 1 + (len(x) - size) // hop
    return np.abs(np.fft.rfft(np.stack([x[i * hop:i * hop + size] for i in range(n)]) * np.hanning(size), axis=1))


def main():
    birds = os.path.join(es.HOME, 'Starter_Birds01.wav')
    if not os.path.exists(birds):
        with open(os.path.join(es.FROM, 'Starter_Birds01.uasset'), 'rb') as f:
            d = f.read()
        at = d.index(b'RIFF')
        with open(birds, 'wb') as f:
            f.write(d[at:at + 8 + struct.unpack('<I', d[at + 4:at + 8])[0]])
    x = es.load('Starter_Birds01', RATE)
    print('birds: %.1f s, peak %.2f' % (len(x) / RATE, np.abs(x).max()))
    size, hop = 1024, 240
    s = np.maximum(frames(x[:, 0], size, hop), frames(x[:, 1], size, hop))
    f = np.fft.rfftfreq(size, 1 / RATE)
    use = (f > 1000) & (f < 9000)
    s, f = s[:, use], f[use]
    calm = np.median(s, 0) + 1e-9
    clear = s / calm
    top = clear.argmax(1)
    high = 20 * np.log10(clear.max(1))
    alone = s.max(1) / (np.sqrt((s ** 2).sum(1)) + 1e-9)  # one line, not a chatter
    good = (high > 24) & (alone > .45)
    rows, start = [], None
    for i in range(len(good) + 1):
        on = i < len(good) and good[i] and (start is None or i == start or abs(top[i] - top[i - 1]) < 8)
        if on and start is None:
            start = i
        elif not on and start is not None:
            if (i - start) * hop / RATE > .07:
                rows.append((start * hop / RATE, (i - start) * hop / RATE, high[start:i].mean(), alone[start:i].mean(), f[top[start:i]]))
            start = None
    rows.sort(key=lambda r: -r[1] * (r[2] - 15))
    for at, long, loud, one, line in rows[:16]:
        print('%7.2f s, %.2f s long, %2.0f dB clear, %.2f alone, pitch' % (at, long, loud, one), np.round(line[np.linspace(0, len(line) - 1, 9).astype(int)]).astype(int))
    pic = np.clip((20 * np.log10(clear.T[::-1]) - 3) / 33, 0, 1)
    step = max(1, pic.shape[1] // 4000)
    pic = pic[:, :pic.shape[1] // step * step].reshape(pic.shape[0], -1, step).max(2)
    half = pic.shape[1] // 3
    pic = np.vstack([np.vstack([pic[:, k * half:(k + 1) * half], np.ones((3, half))]) for k in range(3)])
    sl.save(os.path.join(HERE, '..', 'Saved', 'Sound', 'calls.png'), np.repeat((pic * 255).astype('u1')[..., None], 3, 2))
    for name in ('Collapse01', 'Collapse02'):
        y = es.load(name, RATE).mean(1)
        e = np.array([np.sqrt(np.mean(y[i:i + 240] ** 2)) for i in range(0, len(y) - 240, 240)])
        rise = [i for i in range(4, len(e) - 12) if e[i] > 2.2 * e[i - 4:i - 1].mean() and e[i] == e[i - 3:i + 4].max() and e[i] > .004]
        print(name, 'single stones at', ', '.join('%.2f (%.3f)' % (i * 240 / RATE, e[i]) for i in rise))


if __name__ == '__main__':
    main()
