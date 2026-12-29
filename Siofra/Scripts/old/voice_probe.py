"""Which step of lowering the voice costs intelligibility? One-off experiment for sound.py, judged by Windows' speech recogniser."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import aldreth_cue as cue  # noqa: E402
import sound as s  # noqa: E402

CHAINS = {
    'slower only': 'rubberband=tempo=.85:formant=preserved',
    'p.85 kept': 'rubberband=pitch=.85:formant=preserved', 'p.75 kept': 'rubberband=pitch=.75:formant=preserved',
    'p.85 shifted': 'rubberband=pitch=.85:formant=shifted', 'p.85 resampled': 'asetrate=48000*.85,aresample=48000',
    'p.75 resampled': 'asetrate=48000*.75,aresample=48000', 'p.75 res, tempo back': 'asetrate=48000*.75,aresample=48000,rubberband=tempo=1.2',
    'p.75 res, eq': 'asetrate=48000*.75,aresample=48000,equalizer=f=2600:t=h:w=2200:g=7,bass=g=4:f=110',
    'p.68 res, eq': 'asetrate=48000*.68,aresample=48000,equalizer=f=2400:t=h:w=2200:g=8,bass=g=4:f=110'}


def one(item):
    name, chain = item
    tag, paths = ''.join(c for c in name if c.isalnum()), []
    for i in range(len(cue.LINES)):
        paths.append(os.path.join(s.WORK, 'probe_%s_%d.wav' % (tag, i)))
        s.ffmpeg('-i', os.path.join(s.WORK, 'line%d.wav' % i), '-af', 'aresample=48000,%s,apad=pad_dur=0.5' % chain, '-ar', 48000, '-ac', 1, paths[-1])
    got = s.heard(paths, 'probe_' + tag)
    return '%-22s %3.0f%%  %s' % (name, 100 * np.mean([s.right(w, g) for (_, _, w), g in zip(cue.LINES, got)]), ' | '.join(got))


if __name__ == '__main__':
    with ThreadPoolExecutor(5) as pool:
        for row in pool.map(one, CHAINS.items()):
            print(row, flush=True)
