"""Everything one hears on the way to the Ancestor Spirit and before it. Needs numpy; writes Saved/Movie/Ancestor_sound.wav.

    python -E -P ancestor_sound.py

Wind, fire, sparks, steam and the low blows are recordings (engine_sounds.py). So are the steps: boots on stone, somebody in a tunnel, somebody in a wet
field and a horse in water; the call is that of a bull elk in Yellowstone and the music is 'Shadows and Dust' by Scott Buckley (recordings.py). Only the
marsh lapping at its banks and the drops from the roof are computed, bubble by bubble: each rings at a pitch its size gives it.
What steps is heard when the picture shows it: the visitor by ancestor_cue.walked(), the animal by Saved/Stag/steps.json.
"""
import json
import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ancestor_cue as cue  # noqa: E402
import engine_sounds as real  # noqa: E402
import recordings  # noqa: E402
import sound  # noqa: E402

sound.N = int((cue.END + cue.TAIL) * sound.SR)
sound.T = np.arange(sound.N) / sound.SR
from sound import N, SR, T, Mix, band, cave, drift, peaks, save, shaped  # noqa: E402

S = cue.start
BLACK = cue.END
CRIES = S('Call') - cue.LIFT + 2.95  # it begins while the head still rises; the long note stands when it is up
NAMES = ('Starter_Wind05', 'Starter_Wind06', 'Fire01', 'Fire_Sparks01', 'Explosion01', 'Steam01')
TAPE = {n: real.load(n, SR) for n in NAMES}


def level(db):
    return 10 ** (db / 20.)


def line(keys):
    """A level over time, from (second, value)."""
    return np.interp(T, [k for k, _ in keys], [v for _, v in keys])


def during(*rows, late=.9):
    """In dB, from the beginning to the end of a shot: (shot, dB at its start, dB at its end). A new place is heard fully only some time after the cut."""
    keys = []
    for name, a, z in rows:
        keys += [(S(name) + late, a), (S(name) + cue.length(name) - .05, z)]
    return level(line(keys))


def even(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def slowed(x, times):
    """Played so many times slower, and as much lower."""
    t = np.arange(int(len(x) * times) - 1) / times
    if x.ndim == 1:
        return np.interp(t, np.arange(len(x)), x)
    return np.stack([np.interp(t, np.arange(len(x)), x[:, i]) for i in range(x.shape[1])], 1)


def loop(name, n, seed=0, slow=1., curve=None):
    """A recording for as long as it takes, its end laid over its beginning. Two channels, evenly loud on the whole."""
    x = slowed(TAPE[name], slow) if slow != 1. else TAPE[name]
    c = min(SR, len(x) // 4)
    up = np.sin(np.linspace(0, np.pi / 2, c))[:, None]
    y = x[:len(x) - c].copy()
    y[:c] = y[:c] * up + x[len(x) - c:] * up[::-1]
    at = int(np.random.default_rng(seed).integers(len(y)))
    y = np.take(y, np.arange(at, at + n), 0, mode='wrap')
    if abs(y[:, 0] - y[:, 1]).max() < 1e-9:  # one channel only: the other ear hears another part of it
        y[:, 1] = np.take(y[:, 1], np.arange(n) + len(x) // 3, mode='wrap')
    if curve:
        y = np.stack([shaped(y[:, i], curve) for i in (0, 1)], 1)
    return even(y)


def cut(name, a, z, slow=1., curve=None):
    """One piece of a recording, with soft ends, one channel, its peak at 1."""
    x = TAPE[name][int(a * SR):int(z * SR)].mean(1)
    if slow != 1.:
        x = slowed(x, slow)
    if curve:
        x = shaped(x, curve)
    e, k = np.ones(len(x)), min(96, len(x) // 4)
    e[:k] = np.linspace(0, 1, k)
    e[-len(x) // 3:] = np.cos(np.linspace(0, np.pi / 2, len(e[-len(x) // 3:]))) ** 2
    x = x * e
    return x / (np.abs(x).max() + 1e-12)


# ---------------------------------------------------------------- places
def air(mix):
    """Out on the road there is wind, in the cave a draught, over the marsh almost nothing."""
    out = during(('Road', -35, -36), ('Skull', -38, -40), ('Flare', -40, -40), ('Gate', -70, -70), ('Gaze', -70, -70))
    mix.add(loop('Starter_Wind05', N, 1, curve=band(110, 5000)) * out[:, None], 0, send=.25)
    mix.add(loop('Starter_Wind06', N, 2, curve=band(120, 4000)) * (out * (.6 + .4 * drift(N, .15, 3)))[:, None], 0, .8, send=.25)
    deep = during(('Road', -48, -46), ('Flare', -44, -43), ('Gate', -38, -38), ('Through', -37, -36), ('Marsh', -43, -44), ('Walk', -45, -45), ('Cry', -45, -44), ('Gaze', -44, -46))
    mix.add(loop('Starter_Wind06', N, 4, 2.6, band(45, 420)) * deep[:, None], 0, send=.35)


def flames(mix):
    """The fire of the skull and the one that comes out of the water when it calls: slower than any real one, with few sparks. The golden mist breathes."""
    lit = np.array([cue.lit(t) for t in np.arange(0, cue.END + cue.TAIL, .05)])
    lit = np.interp(T, np.arange(0, cue.END + cue.TAIL, .05), lit)
    skull = during(('Road', -60, -44), ('Skull', -37, -30), ('Flare', -28, -21), ('Gate', -80, -80), ('Gaze', -80, -80))
    fire = loop('Fire01', N, 5, 1.7, lambda q: band(70, 3000)(q) * (1 + (q / 260.) ** 2) ** .25)
    mix.add(fire * (skull + level(-33) * lit)[:, None], 0, send=.35)
    mix.add(loop('Fire_Sparks01', N, 6, 1.3, band(900, 7000)) * (.30 * skull + level(-47) * lit)[:, None], 0, send=.45)
    gold = during(('Flare', -80, -80), ('Gate', -40, -36), ('Through', -34, -27), ('Marsh', -60, -80), ('Gaze', -80, -80))
    mix.add(loop('Steam01', N, 7, 3.2, band(90, 1300)) * (gold * (.75 + .25 * drift(N, .5, 8)))[:, None], 0, send=.45)
    # The flare at the end of the road: the same fire takes a breath, then a blow without an edge
    f = S('Flare')
    n = int(3.6 * SR)
    u = np.arange(n) / SR
    mix.add(loop('Fire01', n, 9, .8, band(120, 5200)) * (level(-24) * np.minimum(u / 2.2, 1) ** 3 * np.exp(-np.maximum(0, u - 2.2) / .28))[:, None], f + .6, send=.5)
    mix.add(blow(2.6), f + 2.72, level(-14), send=.35)


def blow(slow, top=150):
    """Something very heavy, far below: the body of a recorded explosion, slowed."""
    x = cut('Explosion01', .0, 1.6, slow, band(26, top))
    return x / np.abs(x).max()


# ---------------------------------------------------------------- water
def bubbles(n, times, lo, hi, seed, size=1.):
    """Air caught in water rings at 3 / radius (in metres) and dies the faster the smaller it is; near the surface its pitch rises (van den Doel 2005)."""
    rnd = np.random.default_rng(seed)
    out = np.zeros(n)
    for at in times:
        f = math.exp(rnd.uniform(math.log(lo), math.log(hi)))
        r = 3. / f
        fade = .13 / r + .0072 * r ** -1.5
        k = min(int(6.5 / fade * SR), n - int(at * SR))
        if k < 24:
            continue
        u = np.arange(k) / SR
        rise = rnd.choice((0., .10)) * rnd.random()
        x = np.sin(2 * np.pi * f * u * (1 + .5 * rise * fade * u)) * np.exp(-fade * u) * np.minimum(1, u * 1500)
        i = int(at * SR)
        out[i:i + k] += x * (r * 1000) ** (.75 * size) * rnd.random() ** 2.2
    return out


def water(mix):
    """The marsh laps at its banks; from the roof it drips."""
    rnd = np.random.default_rng(31)
    a, z = S('Marsh') - .4, BLACK + 2.
    n = int((z - a) * SR)
    for side in (-1, 1):
        times = np.cumsum(rnd.exponential(1 / 26., int((z - a) * 26)))
        times = times[(times < z - a - .1) & (rnd.random(len(times)) < .35 + .65 * np.interp(times, np.linspace(0, z - a, 60), rnd.random(60)))]
        x = bubbles(n, times, 420, 2600, 40 + side)
        x *= np.interp(np.arange(n) / SR, (0, 1.2, z - a - 2.6, z - a), (0, 1, 1, 0))
        mix.add(x / np.percentile(np.abs(x), 99.9) * level(-26), a, 1., .75 * side, .25)
    t, k = S('Gate') + .7, 0
    while t < BLACK + 1.:
        m = int(.5 * SR)
        x = bubbles(m, (.004, .05 + .05 * rnd.random()), 900, 2100, 300 + k)
        if not CRIES - .5 < t < CRIES + 5:
            mix.add(x / (np.abs(x).max() + 1e-9), t, level(-31 + rnd.uniform(-9, 0)), rnd.uniform(-.9, .9), .95)
        t, k = t + rnd.exponential(1.9) + .7, k + 1


# ---------------------------------------------------------------- steps
def visitor_steps():
    """(second, shot, which foot) of every step of the visitor."""
    res = []
    for shot in cue.VISITOR:
        before = None
        for k in range(int(cue.length(shot) * 200)):
            foot = int(cue.walked(shot, k / 200.)[0] / cue.STRIDE)
            if before is not None and foot != before:
                res.append((S(shot) + k / 200., shot, foot % 2))
            before = foot
    return res


# Where a foot comes down in the recordings (recordings.py steps NAME), and for how long nothing else is heard after it
BOOTS = ((.09, .42), (.68, .42), (1.26, .40), (1.81, .42), (2.38, .45), (3.02, .42))
TUNNEL = ((10.86, .70), (11.70, .85), (12.73, .66), (14.67, .75), (22.30, .80), (23.26, .74))
WADE = ((14.56, .55), (15.23, .55), (16.56, .55), (17.23, .60), (20.45, .48), (24.05, .52), (24.68, .55), (26.02, .55), (26.70, .60), (27.48, .55), (31.27, .60))
# The horse has four feet in the water at once; these are stretches in which it stirs it up, and quieter ones
HORSE = ((.80, .54), (1.34, .43), (1.77, .55), (2.42, .55), (3.92, .55), (6.42, .62), (6.80, .62), (8.03, .70), (8.33, .64))
RUNS = ((3.05, .66), (4.50, .75), (5.20, .55), (5.55, .55))


def begins(x, at):
    """The second at which a strike near second at really begins."""
    a = int((at - .03) * SR) if at > .03 else 0
    y = np.abs(x[a:a + int(.18 * SR)]).max(1) if x.ndim > 1 else np.abs(x[a:a + int(.18 * SR)])
    return max(0., (a + int(np.argmax(y > .12 * y.max()))) / SR - .004)


def piece(x, a, long, slow=1., curve=None, up=.002, fall=.5):
    """So many seconds of a recording from second a, slowed, with soft ends (fall is the share in which it fades), its peak at 1."""
    x = x[int(a * SR):int((a + long) * SR)]
    if slow != 1.:
        x = slowed(x, slow)
    if curve:
        x = shaped(x, curve) if x.ndim == 1 else np.stack([shaped(x[:, i], curve) for i in (0, 1)], 1)
    u = np.arange(len(x)) / len(x)
    e = np.clip(u * len(x) / SR / up, 0, 1) * np.cos(np.clip((u - 1 + fall) / fall, 0, 1) * np.pi / 2) ** 2
    x = x * (e if x.ndim == 1 else e[:, None])
    return x / (np.abs(x).max() + 1e-12)


def dealt(rows, i, seed):
    """The i-th of the rows in an order in which none comes twice in a row and all come equally often."""
    return rows[np.random.default_rng(seed).permutation(len(rows))[i % len(rows)]]


def visitor(mix):
    """Boots on the stones of the road; the same with the echo of a real tunnel in the gate. In the marsh the feet are ankle-deep."""
    loud = dict(Road=-12.5, Skull=-9, Gate=-12.5, Through=-13.5, Marsh=-15)
    boots, tunnel, wade, horse = recordings.load('boots').mean(1), recordings.load('tunnel'), recordings.clean('wade'), recordings.clean('horse')
    for i, (t, shot, foot) in enumerate(visitor_steps()):
        rnd = np.random.default_rng(700 + i)
        gain, pan = level(loud[shot] + rnd.uniform(-1.5, 1.5)), .12 * (2 * foot - 1)
        if shot != 'Marsh':
            within = shot in ('Gate', 'Through')
            at, long = dealt(BOOTS, i, 1)
            x = piece(boots, begins(boots, at), long, rnd.uniform(1.06, 1.16), band(45, 9000))
            mix.add(x, t, gain * (.55 if within else 1.), pan, .20)
            if within:
                at, long = dealt(TUNNEL, i, 2)
                mix.add(piece(tunnel, begins(tunnel, at), long, rnd.uniform(1., 1.06), band(95, 9000, .25), fall=.7), t, gain * .8, 0., .20)
        else:
            at, long = dealt(WADE, i, 3)
            mix.add(piece(wade, begins(wade, at), long, rnd.uniform(1.08, 1.2), band(120, 9000), .004, .6), t, gain, pan, .25)
            at, long = dealt(HORSE, i, 4)  # what the wet field lacks is depth
            mix.add(piece(horse, at, long, 1.1, band(150, 2500), .02, .75), t, gain * .35, pan, .25)
        long = int(.5 * SR)  # the cloak: wind in cloth
        k = int(rnd.integers(8 * SR))
        x = even(shaped(TAPE['Starter_Wind05'][k:k + long, 0], band(500, 3800))) * np.sin(np.pi * np.linspace(0, 1, long)) ** 2
        mix.add(x, t - .22, level(loud[shot] - 19), 0., .2)


def hooves(mix):
    """Half a ton on each foot, in shallow water: a blow one feels, the splash of a horse, slower, and the water that runs back."""
    horse = recordings.clean('horse')
    with open(os.path.join(HERE, '..', 'Saved', 'Stag', 'steps.json')) as f:
        d = json.load(f)
    pace = d['seconds'] / cue.RATE
    near = dict(Marsh=((-41, -38), (0., 0.)), Walk=((-23, -17.5), (.25, -.10)), Over=((-21, -14.5), (.05, .05)))
    i = 0
    for shot, ((g0, g1), (p0, p1)) in near.items():
        long = cue.length(shot)
        for k in range(int(long / pace) + 1):
            for sec, side, _, power in d['steps']:
                at = k * pace + sec / cue.RATE
                if at > long - .05:
                    continue
                i += 1
                rnd = np.random.default_rng(400 + i)
                gain, pan = level(g0 + (g1 - g0) * at / long + rnd.uniform(-1.5, 1.)), p0 + (p1 - p0) * at / long + .004 * side
                far = .75 if shot == 'Marsh' else .20  # more, and the echo of these blows lies under everything
                if power == 1.:
                    x = blow(rnd.uniform(1.15, 1.35), 210)[:int(1.1 * SR)].copy()
                    x *= np.exp(-np.arange(len(x)) / SR / .22)
                    mix.add(x / np.abs(x).max(), S(shot) + at, gain, pan, far)
                    a, wet = dealt(HORSE, i, 5)
                    mix.add(piece(horse, a, wet, rnd.uniform(1.5, 1.8), band(90, 7000), .012, .7), S(shot) + at, gain * .8, pan, far)
                else:  # it comes out, and the water runs off
                    a, wet = dealt(RUNS, i, 6)
                    mix.add(piece(horse, a, wet, rnd.uniform(1.3, 1.6), band(250, 7000), .22, .6), S(shot) + at, gain * .22, pan, far)


# ---------------------------------------------------------------- the animal
def breath(out_, seconds, seed, near):
    """Steam from a recording, through a very long nose."""
    n = int(seconds * SR)
    u = np.linspace(0, 1, n)
    x = slowed(TAPE['Steam01'][int(.5 * SR) + 7000 * (seed % 9):, 0], 1.6 if out_ else 1.2)[:n]
    x = even(shaped(x, lambda q: peaks((140, 90, 1.), (330, 160, .7), (760, 300, .45), (1700, 700, .22 * near))(q) * (1 + (q / 200.) ** 2) ** .3 * band(80, 5000)(q)))
    return x * np.sin(np.pi * u ** (.62 if out_ else 1.4)) ** 1.7 * (1 + .18 * drift(n, 14, seed))


def breathes(mix):
    for i, (t, near) in enumerate(((S('Walk') + 2.2, .2), (S('Over') + 1.4, .6), (S('Face') + .5, .85), (S('Face') + 4.6, .6), (S('Gaze') + .8, 1.))):
        mix.add(breath(False, 1.5, 700 + i, near), t, level(-43 + 9 * near), 0., .3)
        mix.add(breath(True, 2.6, 740 + i, near), t + 1.6, level(-39 + 10 * near), 0., .35)


def octave_down(x):
    """The same call at the same pace from a throat twice as long."""
    os.makedirs(sound.WORK, exist_ok=True)
    a, z = (os.path.join(sound.WORK, 'cry_%s.wav' % k) for k in ('plain', 'low'))
    save(a, x / np.abs(x).max() * .8)
    sound.ffmpeg('-i', a, '-af', 'rubberband=pitch=0.5:formant=shifted:pitchq=quality', '-ar', SR, '-ac', 1, z)
    return sound.read(z)[0][:, 0]


def bugle(name, a, z, slow, curve, up, down):
    """A piece of a recording of an elk, played slower, with soft ends."""
    x = slowed(shaped(recordings.load(name)[int(a * SR):int(z * SR)].mean(1), curve), slow)
    u = np.arange(len(x)) / SR
    return x * np.clip(u / up, 0, 1) * np.clip((u[-1] - u) / down, 0, 1)


def cry(mix):
    """A bull elk, 1.9 times slower: an animal that much larger. Its long note then rests on C, and into C the music opens while it stands (recordings_pitch.py)."""
    x = bugle('elk1', 2.72, 5.95, 1.9, band(420, 12000, .2), .10, .55)
    low = octave_down(x)
    chest = bugle('elk2', 1.86, 5.05, 1.75, band(80, 520, .25), .3, .5)  # another bull, rough and deep: only what is below its voice
    mix.add(even(x), CRIES, level(-20.), 0., .6)
    mix.add(even(low), CRIES + .02, level(-23.), 0., .55)
    mix.add(even(chest), CRIES + .12, level(-27.), 0., .4)


# ---------------------------------------------------------------- the music
BEGINS = 323.8  # the second of the piece at which the film begins


def music():
    """The last part of the piece as it is, without a cut: its low strings enter with the marsh, and its last swell comes when the animal lifts its head."""
    x = recordings.load('music')[int(BEGINS * SR):int(BEGINS * SR) + N]
    ride = during(('Road', 0, 0), ('Skull', -1, -1), ('Flare', -1, 0), ('Gate', 1, 3), ('Through', 4, 5), ('Marsh', 1, -1), ('Walk', -1, -1), ('Over', -1, -1),
                  ('Face', -1, 0), ('Call', -1, -2), ('Cry', -2.5, -2), ('Gaze', 0, 2))
    return x * (ride * line(((0, 0), (1.6, 1), (BLACK - .4, 1), (BLACK + cue.TAIL, 0))) * level(-5))[:, None]


def db(x):
    return 20 * math.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def stands_out(part, whole, a, z):
    """How many dB the loudest moments of a layer are above all else at that time, where the ear is keenest (400 Hz to 6 kHz)."""
    k = int(.05 * SR)
    one, rest = (shaped(x[int(a * SR):int(z * SR)].mean(1), band(400, 6000)) for x in (part, whole - part))
    one, rest = (10 * np.log10(np.mean(x[:len(x) // k * k].reshape(-1, k) ** 2, 1) + 1e-12) for x in (one, rest))
    top = np.argsort(-one)[:max(3, len(one) // 12)]
    return float(np.median(one[top] - rest[top]))


def main():
    def one(layer):
        mix = Mix()
        layer(mix)
        return layer.__name__, mix.dry + cave(mix.wet) * .6
    with ThreadPoolExecutor(4) as pool:
        parts = dict(pool.map(one, (air, flames, water, visitor, hooves, breathes, cry)))
    parts['music'] = music()
    whole = sum(parts.values())
    for who, shots in (('visitor', ('Road', 'Skull', 'Gate', 'Through', 'Marsh')), ('hooves', ('Marsh', 'Walk', 'Over'))):
        print('%s above the rest:' % who, ', '.join('%s %+.0f dB' % (s, stands_out(parts[who], whole, S(s), S(s) + cue.length(s))) for s in shots))
    whole = np.stack([shaped(whole[:, i], band(30, 14500, .3)) for i in (0, 1)], 1)
    # Loud enough for a small speaker; only the few highest peaks are held back, so quiet stays quiet
    gain = 1.5 * .84 / np.abs(whole).max()
    top = np.abs(whole).max(1) * gain
    top = np.pad(top, (0, -len(top) % 240)).reshape(-1, 240).max(1)
    top = np.max([np.roll(top, k) for k in range(-3, 4)], 0)
    hold = np.convolve(np.pad(np.minimum(1, .84 / np.maximum(top, 1e-6)), 8, mode='edge'), np.hanning(17) / np.hanning(17).sum(), 'valid')
    whole = np.clip(whole * gain * np.interp(np.arange(N), np.arange(len(hold)) * 240 + 120, hold)[:, None], -.89, .89)
    whole *= np.interp(T, (0, 1., T[-1] - 1.4, T[-1] - .05), (0, 1, 1, 0))[:, None]
    save(os.path.join(sound.MOVIE, 'Ancestor_sound.wav'), whole)
    print('%.1f s, gain %.2f, %d steps' % (N / SR, gain, len(visitor_steps())))
    print('%-8s %6s' % ('shot', 'all') + ''.join('%10s' % p for p in parts))
    for name, _, long in cue.SHOTS:
        part = slice(int(S(name) * SR), int((S(name) + long) * SR))
        print('%-8s %6.1f' % (name, db(whole[part])) + ''.join('%10.1f' % db(x[part] * gain) for x in parts.values()))


if __name__ == '__main__':
    main()
