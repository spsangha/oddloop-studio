import os
# Sound: synth music bed (ducked under the voice), per-scene ambience and small cues (chime, ticks, ding, coin, phone buzz, pop).
# No whoosh sounds, no samples. usage: audio.py EP.py TIMING.json VO.wav OUT_mix.wav
import sys, os, json, subprocess, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan as PL

SR = 48000
rng = np.random.default_rng(29)


def shaped_noise(n, shape, block=1 << 17):
    """stationary noise with spectrum |H(f)| = shape(freqs); overlap-add with Hann windows."""
    hop = block // 2; win = np.hanning(block).astype(np.float32)
    f = np.fft.rfftfreq(block, 1 / SR); H = shape(f).astype(np.float32)
    out = np.zeros(n + 2 * block, np.float32)
    for s in range(0, n, hop):
        x = rng.standard_normal(block).astype(np.float32)
        y = np.fft.irfft(np.fft.rfft(x) * H, block).astype(np.float32)
        out[s:s + block] += y * win
    out = out[:n]; return out / (np.sqrt(np.mean(out ** 2)) + 1e-9)


def env_ar(n, a, r):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / r)


def tone(freqs, dur, decay, amps=None):
    n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n, np.float32)
    for k, fr in enumerate(freqs):
        y += (amps[k] if amps else 1.0) * np.sin(2 * np.pi * fr * t) * np.exp(-t / (decay / (1 + k * 0.6)))
    return (y * np.minimum(1, t / 0.004)).astype(np.float32)


def add(buf, x, t, g):
    i = int(t * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(x)); buf[i:j] += g * x[:j - i]


# ---------------- cues ----------------
def cue(kind):
    if kind == 'tick':
        n = int(0.05 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 2200 * t) * np.exp(-t / 0.006)).astype(np.float32)
    if kind == 'ding': return tone([1319, 2637, 3956], 1.2, 0.5, [1, .4, .15])
    if kind == 'coin':
        a = tone([2093, 4186, 6279], 0.35, 0.12, [1, .5, .2]); b = tone([2637, 5274], 0.5, 0.18, [1, .4])
        return np.concatenate([a[:int(0.07 * SR)], b]).astype(np.float32)
    if kind == 'buzz':
        n = int(0.7 * SR); t = np.arange(n) / SR
        g = ((t % 0.35) < 0.18).astype(np.float32) * (t < 0.53)
        return (np.sign(np.sin(2 * np.pi * 170 * t)) * 0.3 * g * np.sin(2 * np.pi * 85 * t) ** 2).astype(np.float32)
    if kind == 'pop':
        n = int(0.12 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * (500 * t + 2500 * t * t)) * np.exp(-t / 0.03)).astype(np.float32)
    raise ValueError(kind)


def chime2():
    a = tone([784, 1568, 2352], 1.6, 0.5, [1, .35, .15]); b = tone([1047, 2094, 3141], 1.6, 0.6, [1, .3, .12])
    out = np.zeros(int(1.9 * SR), np.float32); out[:len(a)] += a; i = int(0.16 * SR); out[i:i + len(b)] += b[:len(out) - i]
    return out


# ---------------- ambience ----------------
def amb_layer(kind, n):
    t = np.arange(n) / SR
    if kind == 'street':
        y = shaped_noise(n, lambda f: 1 / np.sqrt(np.maximum(f, 20)) * (f < 3000)) * 0.5
        y *= 0.7 + 0.3 * np.sin(2 * np.pi * t / 9.0) ** 2
        for k in range(int(n / SR / 6)):   # soft distant car swells
            s = rng.uniform(0, n / SR - 4); d = rng.uniform(2.5, 4)
            m = int(d * SR); w = np.sin(np.pi * np.arange(m) / m) ** 2
            add(y, shaped_noise(m, lambda f: (f > 60) * (f < 900) / np.maximum(f, 60) ** 0.5) * w * 0.6, s, 1)
        return y * 0.5
    if kind == 'train':
        y = shaped_noise(n, lambda f: (f > 25) * np.exp(-f / 160)) * 0.9
        cl = tone([180, 420], 0.12, 0.03, [1, .5]) + 0.3 * shaped_noise(int(0.12 * SR), lambda f: (f > 800) * (f < 4000)) * env_ar(int(0.12 * SR), 0.002, 0.02)
        p = 0.0
        while p < n / SR:
            add(y, cl, p, 0.5); add(y, cl, p + 0.13, 0.4); p += 1.25
        return y * 0.5
    if kind in ('hall', 'food'):
        y = shaped_noise(n, lambda f: (f > 250) * (f < 2200) * 1.0) * 0.5
        y *= 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * t / 3.1) * np.sin(2 * np.pi * t / 1.7))
        y += shaped_noise(n, lambda f: (f > 40) * np.exp(-f / 300)) * 0.25
        if kind == 'food':
            for k in range(int(n / SR * 0.8)):
                add(y, tone([rng.uniform(2800, 4200), rng.uniform(5000, 6500)], 0.25, 0.05, [1, .4]), rng.uniform(0, n / SR - 0.3), rng.uniform(0.1, 0.25))
        return y * 0.45
    if kind == 'vinyl':
        y = shaped_noise(n, lambda f: (f > 1500) * (f < 9000)) * 0.08
        imp = np.zeros(n, np.float32); idx = rng.integers(0, n, int(n / SR * 22)); imp[idx] = rng.uniform(-1, 1, len(idx))
        y += np.convolve(imp, np.exp(-np.arange(48) / 6.0), 'same').astype(np.float32) * 0.6
        return y * 0.5
    if kind == 'harbour':
        y = shaped_noise(n, lambda f: (f > 30) * np.exp(-f / 500)) * (0.45 + 0.55 * np.sin(2 * np.pi * t / 6.5) ** 2)
        return y * 0.5
    return shaped_noise(n, lambda f: (f > 60) * (f < 1200)) * 0.05


# ---------------- music bed ----------------
def music(n, chap_t, total):
    t = np.arange(n) / SR
    bpm = 96; beat = 60 / bpm; bar = beat * 4
    # chord roots (semitones from A3=220): F C G Am  (IV I V vi in C)
    prog = [[-4, 0, 3], [-9, -5, -2], [-2, 2, 5], [0, 3, 7]]
    out = np.zeros(n, np.float32)
    nbars = int(total / bar) + 2
    pad_env = None
    for b in range(nbars):
        ch = prog[b % 4]; s = b * bar
        m = int(bar * SR) + int(0.4 * SR); tt = np.arange(m) / SR
        e = np.minimum(1, tt / 0.6) * np.minimum(1, np.maximum(0, (bar + 0.4 - tt)) / 0.6)
        y = np.zeros(m, np.float32)
        for st in ch:
            f0 = 220 * 2 ** (st / 12)
            for det in (-0.12, 0.12): y += np.sin(2 * np.pi * f0 * (1 + det / 100) * tt + np.sin(2 * np.pi * 0.3 * tt)) * 0.12
        y += np.sin(2 * np.pi * 110 * 2 ** (ch[0] / 12) * tt) * 0.18
        add(out, y * e, s, 0.5)
        # pluck arpeggio, 8ths
        notes = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 24, ch[2] + 12, ch[1] + 12, ch[0] + 24, ch[2] + 12]
        for k, st in enumerate(notes):
            f0 = 220 * 2 ** (st / 12)
            add(out, tone([f0, 2 * f0, 3 * f0], 0.6, 0.22, [1, .3, .1]), s + k * beat / 2, 0.11)
        # soft shaker on off-beats
        for k in range(4):
            sh = shaped_noise(int(0.06 * SR), lambda f: (f > 6000) * (f < 12000)) * env_ar(int(0.06 * SR), 0.005, 0.02)
            add(out, sh, s + k * beat + beat / 2, 0.03)
    return out


def main():
    ep_path, tim_path, vo_path, out = sys.argv[1:5]
    ep = PL.load_episode(ep_path); timing = json.load(open(tim_path)); P = PL.build(ep, timing)
    vo = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', vo_path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                                      capture_output=True, check=True).stdout, np.float32)
    total = P['total']; n = int(math.ceil(total * SR)); vo = np.pad(vo, (0, max(0, n - len(vo))))[:n]
    # ducking envelope from the voice
    fr = int(0.02 * SR); m = n // fr
    rms = np.sqrt(np.mean(vo[:m * fr].reshape(m, fr) ** 2, axis=1))
    sp = (rms > 0.01).astype(np.float32)
    k = int(0.35 / 0.02); sp = np.convolve(sp, np.ones(k) / k, 'same'); sp = np.clip(sp * 2, 0, 1)
    duck = np.repeat(1 - 0.72 * sp, fr); duck = np.pad(duck, (0, n - len(duck)), constant_values=duck[-1])
    mus = music(n, P['chap_t'], total)
    # chapter colour: quieter music during the history chapter, a fade in and out
    tt = np.arange(n) / SR
    g = np.ones(n, np.float32)
    h0, h1 = P['chap_t'].get(1, 0), P['chap_t'].get(2, 0)
    g[(tt >= h0) & (tt < h1)] = 0.65
    g *= np.minimum(1, tt / 1.0) * np.minimum(1, (total - tt) / 2.0)
    mus = mus * g * duck
    amb = np.zeros(n, np.float32)
    for a in P['ambience']:
        s, e = int(a['t0'] * SR), int(min(a['t1'] + 0.3, total) * SR)
        if e <= s: continue
        y = amb_layer(a['type'], e - s)
        w = np.ones(e - s, np.float32); r = min(int(0.3 * SR), (e - s) // 2)
        w[:r] = np.linspace(0, 1, r); w[-r:] = np.linspace(1, 0, r)
        amb[s:e] += y * w
    spn = np.repeat(sp, fr); spn = np.pad(spn, (0, n - len(spn)))
    amb *= 1 - 0.35 * spn
    sfx = np.zeros(n, np.float32)
    gains = {'chime': 0.09, 'tick': 0.16, 'ding': 0.14, 'coin': 0.11, 'buzz': 0.12, 'pop': 0.09}
    for ev in P['events']:
        x = chime2() if ev['type'] == 'chime' else cue(ev['type'])
        add(sfx, x, ev['t'], gains[ev['type']])
    mix = vo * 1.0 + mus * 0.16 + amb * 0.032 + sfx
    if os.environ.get('MIXDBG'):
        db = lambda x: round(float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)), 1)
        for s0 in range(0, int(total) - 5, 20):
            a_, b_ = s0 * SR, (s0 + 5) * SR
            print(s0, 'vo', db(vo[a_:b_]), 'mus', db(mus[a_:b_] * 0.16), 'amb', db(amb[a_:b_] * 0.032), 'sfx', db(sfx[a_:b_]))
    peak = np.max(np.abs(mix)); mix = mix / max(1.0, peak / 0.95)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'pcm_s16le', out],
                   input=mix.astype(np.float32).tobytes(), check=True)
    print('mix', out, round(total, 2), 's', flush=True)


if __name__ == '__main__':
    main()
