"""The recordings that were fetched from outside (SourceAssets/RecordedSounds; who made them stands in SourceAssets/CREDITS.md).

    python -E -P recordings.py wav                   turns what was fetched into 48 kHz .wav beside it, needs ffmpeg
    python -E -P recordings.py look NAME [from to]   draws a stretch of one as Saved/Sound/recording.png and prints how loud it is
    python -E -P recordings.py steps NAME [from to]  lists where something strikes in it, a foot for instance

In the picture time goes to the right, pitch upwards from 40 Hz to 12 kHz, an octave has the same height everywhere; a line for every second (every ten
seconds in a long one), a brighter one for every fifth or sixth; loudness below, from -60 to 0 dB.
"""
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sound  # noqa: E402

HOME = os.path.join(HERE, '..', 'SourceAssets', 'RecordedSounds')
FILES = dict(elk1='nps/yell-ElkBugle1', elk2='nps/yell-ElkBugle2', music='music/ShadowsAndDust',
             boots='freesound/521590_boots_on_stone', tunnel='freesound/679103_stone_tunnel', wade='freesound/583756_wet_footsteps',
             horse='freesound/479696_horse_in_water', death='given/death', below='given/below', kill='given/kill', stagger='given/stagger', kindle='given/kindle', cavewater='given/cavewater', thrust='given/thrust', pullout='given/pullout',
             stage1='given/stage1', stage2='given/stage2', skirmish='given/skirmish')
HISS = dict(horse=(15.3, 16.8), wade=(4.88, 5.55))  # where a noisy one holds nothing but its noise
DONE = {}


def load(name):
    """One recording as (n, 2) at 48000 samples a second."""
    x, rate = sound.read(os.path.join(HOME, FILES[name] + '.wav'))
    if rate != sound.SR:
        raise SystemExit('%s: %d samples a second, run recordings.py wav' % (name, rate))
    return x if x.shape[1] == 2 else np.repeat(x[:, :1], 2, 1)


def cleaned(x, a, z, much=1.6, floor=.06):
    """One channel without its steady hiss; from second a to z the recording holds nothing else. Each pitch is let through as far as it stands above that."""
    size, hop = 1024, 256
    w = np.hanning(size + 1)[:-1]

    def frames(y):
        i = np.arange(0, len(y) - size, hop)[:, None] + np.arange(size)
        return np.fft.rfft(y[i] * w, axis=1)
    hiss = np.sqrt(np.mean(np.abs(frames(x[int(a * sound.SR):int(z * sound.SR)])) ** 2, 0))
    s = frames(np.pad(x, size))
    power = np.abs(s) ** 2
    for axis, k in ((0, 3), (1, 5)):  # judged by the neighbourhood, so that no single pitch twitters
        power = np.apply_along_axis(np.convolve, axis, power, np.ones(k) / k, 'same')
    gain = np.sqrt(np.clip(1 - (much * hiss) ** 2 / (power + 1e-18), floor ** 2, 1))
    out, part = np.zeros(len(x) + 2 * size), np.fft.irfft(s * gain, size, axis=1) * w
    for i, p in enumerate(part):
        out[i * hop:i * hop + size] += p
    return out[size:-size] / 1.5  # the squares of the overlapping windows add up to that


def clean(name):
    """One of HISS without its hiss, one channel."""
    if name not in DONE:
        DONE[name] = cleaned(load(name).mean(1), *HISS[name])
    return DONE[name]


def still(name, long='.35'):
    """Lists the quietest places of a recording, to choose HISS from."""
    x, n = sound.shaped(load(name).mean(1), sound.band(150, 9000)), int(float(long) * sound.SR)
    e = np.array([np.mean(x[i:i + n] ** 2) for i in range(0, len(x) - n, n // 4)])
    for i in np.argsort(e)[:12]:
        print('%7.2f s  %5.1f dB' % (i * (n // 4) / sound.SR, 10 * np.log10(e[i] + 1e-12)))


def onsets(x, lo=300, hi=6000, gap=.28, rise=5.):
    """Where something strikes: [(second, dB it rises, dB at its loudest, seconds until 12 dB less)]."""
    y = sound.shaped(x, sound.band(lo, hi)) ** 2
    hop = sound.SR // 200
    e = 10 * np.log10(np.convolve(np.add.reduceat(y, np.arange(0, len(y), hop)) / hop, np.ones(3) / 3, 'same') + 1e-10)
    up = np.array([e[i:i + 6].max() - np.median(e[max(0, i - 24):i + 1]) for i in range(len(e))])
    res = []
    for i in np.argsort(-up):
        if up[i] < rise:
            break
        if all(abs(i - j) > gap * 200 for j, *_ in res):
            top = e[i:i + 20].max()
            k = i + int(np.argmax(e[i:i + 20]))
            down = np.nonzero(e[k:] < top - 12)[0]
            res.append((i, up[i], top, (down[0] + k - i) / 200 if len(down) else 9.9))
    return [(i / 200, u, t, d) for i, u, t, d in sorted(res)]


def steps(name, a='0', z='1e5', rise='5'):
    a, z = float(a), float(z)
    x = load(name).mean(1)[int(a * sound.SR):int(z * sound.SR)]
    for t, u, top, d in onsets(x, rise=float(rise)):
        print('%7.2f s  rises %4.1f dB to %5.1f, falls by 12 in %.2f s' % (a + t, u, top, d))


def wav():
    for name, path in FILES.items():
        src = next((os.path.join(HOME, path + e) for e in ('.mp3', '.orig.wav', '.flac', '.mp4') if os.path.exists(os.path.join(HOME, path + e))), None)
        if src:
            sound.ffmpeg('-i', src, '-ar', sound.SR, '-ac', 2, '-c:a', 'pcm_s16le', os.path.join(HOME, path + '.wav'))
        print('%-8s %s' % (name, src or 'not here yet'))


def look(name, a='0', z='1e9'):
    import stag_look as sl
    a, z = float(a), float(z)
    m = clean(name[:-1]) if name.endswith('-') else load(name).mean(1)  # NAME- is NAME without its hiss
    m = m[int(a * sound.SR):int(min(z, 1e5) * sound.SR)]
    wide, high, size = 1700, 460, 4096 if len(m) < 30 * sound.SR else 16384
    at = np.linspace(0, max(1, len(m) - size), wide).astype(int)
    s = np.abs(np.fft.rfft(np.stack([np.resize(m[i:i + size], size) for i in at]) * np.hanning(size), size * 2, axis=1)) / size * 4
    want = np.geomspace(40, 12000, high + 1) * size * 2 / sound.SR
    pic = np.array([s[:, int(p):max(int(p) + 1, int(np.ceil(q)))].max(1) for p, q in zip(want, want[1:])])[::-1]
    pic = np.clip(1 + (20 * np.log10(pic + 1e-9) + 15) / 75, 0, 1) ** 1.3
    loud = np.array([20 * np.log10(np.sqrt(np.mean(m[i:i + size] ** 2)) + 1e-9) for i in at])
    low = np.zeros((80, wide))
    low[np.arange(80)[::-1, None] < np.clip((loud + 60) * 4 / 3, 0, 79)] = .6
    pic = np.vstack([pic, np.full((2, wide), .4), low])
    long = len(m) / sound.SR
    step, big = (10, 6) if long > 40 else (1, 5)
    for k in range(int(a // step) + 1, int((a + long) // step) + 1):
        i = min(wide - 1, int((k * step - a) / long * wide))
        pic[:, i] = np.maximum(pic[:, i], .75 if k % big == 0 else .3)
    os.makedirs(sound.WORK, exist_ok=True)
    sl.save(os.path.join(sound.WORK, 'recording.png'), np.repeat((pic * 255).astype('u1')[..., None], 3, 2))
    n = 34
    print('%s %.1f to %.1f s, loudness in dB, %.2f s each:' % (name, a, a + long, long / n))
    print(' '.join('%.0f' % (20 * np.log10(np.sqrt(np.mean(p ** 2)) + 1e-9)) for p in np.array_split(m, n)))


if __name__ == '__main__':
    globals()[sys.argv[1]](*sys.argv[2:])
