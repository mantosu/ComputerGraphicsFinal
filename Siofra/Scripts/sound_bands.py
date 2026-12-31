"""How loud a sound is, octave by octave and half second by half second, in dB. For checking a mix without ears.

    python -E -P sound_bands.py SourceAssets/JourneySounds/S_Fog.wav ...
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sound import read  # noqa: E402

EDGES = (30, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000)

for path in sys.argv[1:]:
    x, rate = read(path)
    k = rate // 2
    print(os.path.basename(path), '%.1f s' % (len(x) / rate))
    print('  s    ' + ''.join('%7s' % ('%d-' % e) for e in EDGES[:-1]) + '    all')
    for a in range(0, len(x) - k + 1, k):
        p = (np.abs(np.fft.rfft(x[a:a + k] * np.hanning(k)[:, None], axis=0)) ** 2).mean(1) / k ** 2 * 2 / .375
        f = np.fft.rfftfreq(k, 1 / rate)
        rows = [10 * np.log10(p[(f >= lo) & (f < hi)].sum() + 1e-12) for lo, hi in zip(EDGES, EDGES[1:])]
        print('%5.1f  ' % (a / rate) + ''.join('%7.0f' % r for r in rows) + '%7.0f' % (10 * np.log10(p.sum() + 1e-12)))
