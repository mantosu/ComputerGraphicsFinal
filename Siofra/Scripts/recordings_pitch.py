"""Numbers for laying recordings over each other: python -E -P recordings_pitch.py

Prints the pitch line of the elk (which note it holds), the lasting notes of the part of the music that is used, and when something new begins in it.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import recordings  # noqa: E402
import sound  # noqa: E402

SR = sound.SR
NAMES = 'C C# D Eb E F F# G Ab A Bb B'.split()


def note(f):
    k = 69 + 12 * np.log2(f / 440.)
    n = int(round(k))
    return '%s%d%+.0f' % (NAMES[n % 12], n // 12 - 1, 100 * (k - n))


def line(x, lo, hi, hop=.05, size=8192):
    """(second, strongest frequency between lo and hi, its loudness in dB)"""
    res = []
    f = np.fft.rfftfreq(size * 4, 1 / SR)
    ok = (f > lo) & (f < hi)
    for i in range(0, len(x) - size, int(hop * SR)):
        s = np.abs(np.fft.rfft(x[i:i + size] * np.hanning(size), size * 4)) * ok
        k = int(s.argmax())
        res.append(((i + size / 2) / SR, f[k], 20 * np.log10(s[k] / size * 4 + 1e-9)))
    return res


def main():
    for name, a, z in (('elk1', 2.6, 6.2), ('elk2', 1.6, 5.2), ('elk2', 12.5, 16.4)):
        x = load(name)[int(a * SR):int(z * SR)]
        print(name, ' '.join('%.2f:%d' % (a + t, f) for t, f, d in line(x, 100, 3000, .15) if d > -45))
    x = load('music')
    for a, z in ((323, 346), (349, 371), (373, 386)):
        p = x[int(a * SR):int(z * SR)]
        s = np.abs(np.fft.rfft(p * np.hanning(len(p))))
        f = np.fft.rfftfreq(len(p), 1 / SR)
        rows = []
        for k in range(28, 85):
            c = 440 * 2 ** ((k - 69) / 12.)
            here = (f > c * 2 ** (-.5 / 12)) & (f < c * 2 ** (.5 / 12))
            rows.append((20 * np.log10(np.sqrt((s[here] ** 2).sum()) / len(p) * 4 + 1e-9), c))
        print('music %d-%d s:' % (a, z), ', '.join('%s %.0f' % (note(c), d) for d, c in sorted(rows)[::-1][:12]))
    # What is suddenly louder, in four ranges of pitch
    hop, size = int(.05 * SR), 4096
    p = x[318 * SR:396 * SR]
    s = np.array([np.abs(np.fft.rfft(p[i:i + size] * np.hanning(size))) for i in range(0, len(p) - size, hop)])
    f = np.fft.rfftfreq(size, 1 / SR)
    for lo, hi in ((30, 150), (150, 600), (600, 2500), (2500, 9000)):
        e = 10 * np.log10((s[:, (f >= lo) & (f < hi)] ** 2).sum(1) + 1e-9)
        up = np.array([e[i:i + 6].mean() - e[max(0, i - 12):i].mean() if i > 11 else 0 for i in range(len(e) - 6)])
        best = [i for i in np.argsort(-up)[:200] if up[i] == up[max(0, i - 20):i + 21].max()][:7]
        print('%5d-%d Hz louder at' % (lo, hi), ', '.join('%.2f s (+%.0f dB)' % (318 + i * .05, up[i]) for i in sorted(best)))


def load(name):
    return recordings.load(name).mean(1)


if __name__ == '__main__':
    main()
