"""Everything one hears in the waking of Aldreth. Needs numpy (the user's Python 3.12) and ffmpeg with rubberband.

    python sound.py voice    speaks the lines, writes SourceAssets/cine/voice.wav and voice.json (loudness, which moves the jaw)
    python sound.py mix      makes the rest and writes Saved/Movie/Aldreth_sound.wav
    python sound.py listen   lets Windows' own speech recognition write down what it understands of the plain and of the finished voice

No recording of any kind goes in: the voice is Windows' David, slowed and lowered, everything else is computed here.
"""
import json
import math
import os
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aldreth_cue as cue  # noqa: E402

SR = 48000
CINE = os.path.join(HERE, '..', 'SourceAssets', 'cine')
WORK = os.path.join(HERE, '..', 'Saved', 'Sound')
MOVIE = os.path.join(HERE, '..', 'Saved', 'Movie')
N = int(cue.END * SR)
T = np.arange(N) / SR
# How the old words are said (IPA), where the voice would stumble over the spelling
SAY = {'Thou’rt': 'Thou art'}


# ---------------------------------------------------------------- tools
def read(path):
    with wave.open(path) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float64) / 32768
        return x.reshape(-1, f.getnchannels()), f.getframerate()


def save(path, x):
    x = np.atleast_2d(x.T).T
    with wave.open(path, 'wb') as f:
        f.setnchannels(x.shape[1])
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def ffmpeg(*args):
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error'] + [str(a) for a in args], check=True)


def shaped(x, curve):
    """x with its spectrum multiplied by curve(frequencies)."""
    n = len(x)
    size = 1 << int(math.ceil(math.log2(n + SR // 4)))
    return np.fft.irfft(np.fft.rfft(x, size) * curve(np.fft.rfftfreq(size, 1 / SR)), size)[:n]


def band(lo, hi, soft=.35):
    """Pass between lo and hi, with edges that take soft octaves... or so."""
    def curve(f):
        f = np.maximum(f, 1e-3)
        return 1 / (1 + (lo / f) ** (2 / soft)) / (1 + (f / hi) ** (2 / soft))
    return curve


def peaks(*rows):
    """Resonances: (frequency, width, gain)."""
    return lambda f: sum(g / np.sqrt(1 + ((f - c) / (w / 2)) ** 2) for c, w, g in rows)


def noise(n, curve, seed):
    x = shaped(np.random.default_rng(seed).standard_normal(n), curve)
    return x / (np.std(x) + 1e-12)


def line(keys, t=T):
    """A level over time, from (second, value)."""
    return np.interp(t, [k for k, _ in keys], [v for _, v in keys])


def drift(n, rate, seed):
    """Slow random movement between -1 and 1."""
    k = max(4, int(n / SR * rate) + 4)
    v = np.random.default_rng(seed).uniform(-1, 1, k)
    x = np.linspace(0, k - 1.001, n)
    i = x.astype(int)
    g = x - i
    g = g * g * (3 - 2 * g)
    return v[i] + (v[i + 1] - v[i]) * g


class Mix:
    """A dry stereo track and what is sent into the cave."""

    def __init__(self):
        self.dry, self.wet = np.zeros((N, 2)), np.zeros((N, 2))

    def add(self, x, at, gain=1., pan=0., send=.4):
        i = int(at * SR)
        if i < 0:
            x, i = x[-i:], 0
        x = x[:max(0, N - i)]
        if not len(x):
            return
        a = (pan + 1) * math.pi / 4
        sides = np.array([math.cos(a), math.sin(a)]) * 1.2 * gain
        out = x[:, None] * sides if x.ndim == 1 else x * gain
        self.dry[i:i + len(x)] += out * (1 - send * .5)
        self.wet[i:i + len(x)] += out * send


def cave(x, seconds=6., seed=5):
    """The echo of a hall two hundred metres wide: late, long in the depths, short on top."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    res = np.zeros_like(x)
    size = 1 << int(math.ceil(math.log2(len(x) + n)))
    for side in (0, 1):
        ir = np.zeros(n)
        for k, (lo, hi, fade, gain) in enumerate(((30, 180, 1.05, 1.), (180, 700, .80, .8), (700, 2500, .50, .5), (2500, 8000, .22, .22))):
            ir += noise(n, band(lo, hi), seed + 7 * k + side) * np.exp(-t / fade) * gain
        ir *= np.clip((t - .055) / .09, 0, 1)
        for k in range(7):  # walls
            i = int((.09 + .071 * k + .013 * ((k * 5 + side * 3) % 7)) * SR)
            ir[i] += 9 * .68 ** k
        ir /= math.sqrt(np.sum(ir ** 2))
        res[:, side] = np.fft.irfft(np.fft.rfft(x[:, side], size) * np.fft.rfft(ir, size), size)[:len(x)]
    return res


# ---------------------------------------------------------------- the voice
def speak():
    """One wave file for each line from Windows' David, slowly and a little lower than he speaks."""
    os.makedirs(WORK, exist_ok=True)
    script = ["Add-Type -AssemblyName System.Speech", "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer", "$s.SelectVoice('Microsoft David Desktop')"]
    for i, (_, _, words) in enumerate(cue.LINES):
        text = words.strip('. ') + '.' if words.startswith('...') else words
        for w, plainly in SAY.items():
            text = text.replace(w, plainly)
        text = text.replace('. ', '.<break time="420ms"/> ').replace(', ', ',<break time="180ms"/> ').replace('’', "'")
        ssml = '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US"><prosody rate="-28%%" pitch="-18%%">%s</prosody></speak>' % text
        path = os.path.join(WORK, 'line%d.wav' % i)
        script += ["$s.SetOutputToWaveFile('%s')" % path, "$s.SpeakSsml(@'\n%s\n'@)" % ssml]
    script += ["$s.SetOutputToNull()", "$s.Dispose()"]
    name = os.path.join(WORK, 'speak.ps1')
    with open(name, 'w', encoding='utf-8-sig') as f:
        f.write('\n'.join(script))
    subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', name], check=True, timeout=100)


def trimmed(x, floor=.012):
    loud = np.nonzero(np.abs(x) > floor)[0]
    return x[max(0, loud[0] - 400):loud[-1] + 2400] if len(loud) else x


def loudness(x, fps=100, wide=.045):
    """Root mean square in small windows."""
    hop, half = SR // fps, int(wide * SR / 2)
    q = np.concatenate([[0], np.cumsum(np.pad(x, half) ** 2)])
    i = np.arange(0, len(x), hop)
    return np.sqrt((q[i + 2 * half] - q[i]) / (2 * half))


# Ways to lower it: ((pitch, what happens to the vowels, share) for each layer), warmth at the bottom. Slowing costs nothing, but below .8 or
# with shifted vowels the words are lost (old/voice_probe.py), so most of the size comes from the layer an octave down and from the cave.
WAYS = dict(clear=(((.80, 'preserved', 1.), (.5, 'preserved', .16)), .35), wide=(((.80, 'preserved', 1.), (.84, 'shifted', .35), (.5, 'preserved', .20)), .4),
            giant=(((.85, 'preserved', 1.), (.5, 'preserved', .42)), .5), heavy=(((.80, 'preserved', 1.), (.5, 'preserved', .32)), .5))
WAY = 'giant'


def deep(job, way=None):
    """A line lowered to the size of the animal: the voice itself in layers, and breath that moves with it."""
    layers, warm = WAYS[way or WAY]
    i, (a, z, words) = job
    src = os.path.join(WORK, 'line%d.wav' % i)
    x, rate = read(src)
    plain = os.path.join(WORK, 'line%d_48.wav' % i)
    if way:
        plain = plain.replace('_48', '_' + way)
    ffmpeg('-i', src, '-ar', SR, '-ac', 1, plain)
    x = trimmed(read(plain)[0][:, 0])
    save(plain, x)
    room = z - a - .15
    tempo = max(.80, min(1.25, len(x) / SR / room))
    rows = []
    for k, (pitch, form, _) in enumerate(layers):
        path = os.path.join(WORK, 'line%d_%s_%d.wav' % (i, way or 'take', k))
        ffmpeg('-i', plain, '-af', 'rubberband=pitch=%s:tempo=%.4f:formant=%s:pitchq=quality' % (pitch, tempo, form), '-ar', SR, '-ac', 1, path)
        rows.append(read(path)[0][:, 0])
    n = min(len(r) for r in rows)
    rows = [r[:n] / (np.max(np.abs(r)) + 1e-9) for r in rows]
    mid = sum(r * share for r, (_, _, share) in zip(rows[:-1], layers)) / sum(share for _, _, share in layers[:-1])
    low = rows[-1]
    loud = np.interp(np.arange(n), np.arange(len(loudness(mid))) * (SR // 100), loudness(mid))
    breath = noise(n, peaks((420, 260, 1.), (1100, 500, .5), (2600, 900, .25)), 90 + i) * np.clip(loud, 0, .25)
    y = shaped(mid, lambda f: band(55, 8500)(f) * (1 + warm / (1 + (f / 170) ** 4) + .7 / (1 + ((f - 2700) / 1100) ** 2)))
    y = y + layers[-1][2] * shaped(low, band(40, 400)) + .03 * breath
    loud = loudness(y)
    gain = np.interp(np.arange(n), np.arange(len(loud)) * (SR // 100), (np.maximum(loud, .03) / .2) ** -.35)  # a voice this large does not whisper its endings
    y = y * gain / (np.max(np.abs(y * gain)) + 1e-9)
    edge = int(.02 * SR)
    y[:edge] *= np.linspace(0, 1, edge)
    y[-edge:] *= np.linspace(1, 0, edge)
    return i, a, y, len(x) / SR, tempo


def voice():
    speak()
    track = np.zeros(N)
    with ThreadPoolExecutor(4) as pool:
        for i, a, y, was, tempo in pool.map(deep, enumerate(cue.LINES)):
            k = int((a + .1) * SR)
            track[k:k + len(y)] += y
            print('%6.1f  %.2f s spoken, tempo %.2f, ends %.2f of %.2f  %s' % (a, was, tempo, a + .1 + len(y) / SR, cue.LINES[i][1], cue.LINES[i][2]))
    os.makedirs(CINE, exist_ok=True)
    save(os.path.join(CINE, 'voice.wav'), track * .9)
    loud = loudness(shaped(track, band(120, 1500)), 50, .07)
    loud = np.clip((loud / np.percentile(loud[loud > .02], 92)) ** .75, 0, 1.15)
    loud[loud < .10] = 0
    json.dump(dict(fps=50, loud=[round(float(v), 3) for v in loud]), open(os.path.join(CINE, 'voice.json'), 'w'))
    print('mouth open in %.0f of %.0f spoken seconds' % (np.sum(loud > .25) / 50, sum(z - a for a, z, _ in cue.LINES)))


def heard(paths, name='listen'):
    """What Windows' recogniser makes of some wave files: [(confidence, words)]."""
    script = ["Add-Type -AssemblyName System.Speech", "$r = New-Object System.Speech.Recognition.SpeechRecognitionEngine([Globalization.CultureInfo]'en-US')",
              "$r.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))"]
    for path in paths:  # a line may be taken for several
        script += ["$r.SetInputToWaveFile('%s')" % path, "$t = @(); while ($q = $r.Recognize([TimeSpan]::FromSeconds(4))) { $t += $q.Text }; 'HEARD ' + ($t -join ' ')"]
    name = os.path.join(WORK, name + '.ps1')
    with open(name, 'w', encoding='utf-8-sig') as f:
        f.write('\n'.join(script))
    out = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', name], capture_output=True, text=True, timeout=100)
    return [r[6:] for r in out.stdout.splitlines() if r.startswith('HEARD')]


def right(words, got):
    """Share of the words of a line that were understood."""
    plain = [w.strip('.,').lower().replace('thou’rt', 'thou') for w in words.split()]
    pool = got.lower().replace('the ', 'the thee ').split()
    return sum(w in pool for w in plain) / len(plain)


def listen():
    """A check by someone who can hear."""
    track, _ = read(os.path.join(CINE, 'voice.wav'))
    paths = []
    for i, (a, z, _) in enumerate(cue.LINES):
        paths.append(os.path.join(WORK, 'heard%d.wav' % i))
        save(paths[-1], track[int(a * SR):int((z + .6) * SR), 0])
    for (_, _, words), got in zip(cue.LINES, heard(paths)):
        print('%3.0f%%  %s  ->  %s' % (100 * right(words, got), words, got))


def trial():
    """The same lines lowered in every way there is, judged by the recogniser."""
    speak()

    def one(way):
        paths = []
        for job in enumerate(cue.LINES):
            i, _, y, _, _ = deep(job, way)
            paths.append(os.path.join(WORK, 'trial_%s_%d.wav' % (way, i)))
            save(paths[-1], np.concatenate([np.zeros(SR // 4), y * .8, np.zeros(SR // 2)]))
        return way, heard(paths, 'listen_' + way)

    plain = heard([os.path.join(WORK, 'line%d.wav' % i) for i in range(len(cue.LINES))])
    with ThreadPoolExecutor(5) as pool:
        for way, got in [('as spoken', plain)] + list(pool.map(one, WAYS)):
            print('%-10s %3.0f%%  %s' % (way, 100 * sum(right(w, g) for (_, _, w), g in zip(cue.LINES, got)) / len(got), ' | '.join(got)))


if __name__ == '__main__':
    if sys.argv[1] in ('voice', 'listen', 'trial'):
        globals()[sys.argv[1]]()
    else:
        import sound_mix
        sound_mix.main()
