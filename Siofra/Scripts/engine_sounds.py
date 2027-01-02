"""Takes the real recordings out of the Starter Content that lies beside the engine: wind, fire, sparks, falling stones, steam.

python -E -P engine_sounds.py    writes SourceAssets/EngineSounds/*.wav and prints what is in them

An imported sound keeps its .wav inside the .uasset, so no editor is needed. The files are Epic's, free to use in things made with the engine.
"""
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.join(HERE, '..', 'SourceAssets', 'EngineSounds')
FROM = r'D:\UE_5.6\Samples\StarterContent\Content\StarterContent\Audio'
WANT = ('Starter_Wind05', 'Starter_Wind06', 'Fire01', 'Fire_Sparks01', 'Collapse01', 'Collapse02', 'Explosion01', 'Explosion02', 'Steam01', 'Smoke01')
# What lies in one of the plugins of the engine, for the fights (fight_sound.py): steel, stones, a voice in pain
FIGHT = r'D:\UE_5.6\Engine\Plugins\Runtime\NetworkPredictionExtras\Content\Audio'
MORE = {FIGHT: ('Footstep_Metal_Catwalk_Land01', 'Footstep_Metal_Catwalk_Land03', 'Footstep_Metal_Catwalk_Land05', 'Footstep_Rock_Land01', 'Smash_CarImpactBridge', 'Smash_MetalTowerFall_Spark', 'steam_burst04',
                'SFX_Flame_01', 'SFX_Missle_Ignite_01', 'MortarFirePlayer01', 'MortarFirePlayer02', 'MortarFirePlayer03', r'Pain\HoffmanEfforts_PainMedium_01', r'Pain\HoffmanEfforts_PainMedium_02', r'Pain\HoffmanEfforts_PainMedium_03')}


def read(path):
    """(samples per second, samples as (n, channels) between -1 and 1) of a .wav of 16 or 24 bits."""
    with open(path, 'rb') as f:
        d = f.read()
    at, rate, channels, bits = 12, 0, 0, 16
    while at + 8 <= len(d):
        name, size = d[at:at + 4], struct.unpack('<I', d[at + 4:at + 8])[0]
        if name == b'fmt ':
            kind, channels, rate, _, _, bits = struct.unpack('<HHIIHH', d[at + 8:at + 24])
            if bits not in (16, 24):
                raise SystemExit('%s has %d bits' % (path, bits))
        elif name == b'data' and bits == 24:
            x = np.frombuffer(d[at + 8:at + 8 + size - size % (3 * channels)], 'u1').reshape(-1, 3).astype('i4')
            x = ((x[:, 0] << 8) | (x[:, 1] << 16) | (x[:, 2] << 24)) >> 8
            return rate, x.reshape(-1, channels) / 8388608.
        elif name == b'data':
            x = np.frombuffer(d[at + 8:at + 8 + size - size % (2 * channels)], '<i2')
            return rate, x.reshape(-1, channels) / 32768.
        at += 8 + size + size % 2
    raise SystemExit('no sound in ' + path)


def load(name, rate=48000):
    """One recording as (n, 2) at the wanted pace."""
    have, x = read(os.path.join(HOME, name + '.wav'))
    if x.shape[1] == 1:
        x = np.repeat(x, 2, 1)
    if have != rate:
        t = np.arange(int(len(x) * rate / have)) * have / rate
        x = np.stack([np.interp(t, np.arange(len(x)), x[:, i]) for i in (0, 1)], 1)
    return x


def main():
    os.makedirs(HOME, exist_ok=True)
    edges = (20, 80, 250, 800, 2500, 8000, 20000)
    print('%-15s %6s %6s %3s %6s  loudness in dB between %s Hz' % ('', 'rate', 's', 'ch', 'peak', edges))
    for folder, name in [(FROM, n) for n in WANT] + [(f, n) for f, names in MORE.items() for n in names]:
        with open(os.path.join(folder, name + '.uasset'), 'rb') as f:
            d = f.read()
        name = name.rsplit('\\', 1)[-1]
        at = d.index(b'RIFF')
        size = struct.unpack('<I', d[at + 4:at + 8])[0] + 8
        if d[at + 8:at + 12] != b'WAVE' or at + size > len(d):
            raise SystemExit('not a whole sound in ' + name)
        path = os.path.join(HOME, name + '.wav')
        with open(path, 'wb') as f:
            f.write(d[at:at + size])
        rate, x = read(path)
        m = x.mean(1)
        p = np.abs(np.fft.rfft(m)) ** 2 / len(m) ** 2 * 2
        q = np.fft.rfftfreq(len(m), 1 / rate)
        rows = [10 * np.log10(p[(q >= a) & (q < b)].sum() + 1e-12) for a, b in zip(edges, edges[1:])]
        print('%-15s %6d %6.1f %3d %6.2f  %s' % (name, rate, len(x) / rate, x.shape[1], np.abs(x).max(), ' '.join('%5.0f' % r for r in rows)))


if __name__ == '__main__':
    sys.exit(main())
