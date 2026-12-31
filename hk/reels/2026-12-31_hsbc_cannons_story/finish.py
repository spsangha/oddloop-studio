"""Finisher for the HSBC cannons story Reel: our Blender plates (15 fps) + serif story captions + narration + synthesised street sound.
finish.py final  |  finish.py test <plate.png> <seconds> <out.jpg>"""
import sys, os, json, re, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)); W, H, N, DUR = 1080, 1920, 664, 664 / 15; SR = 48000
CREAM, INK, SUN, SKY = (255, 249, 232), (28, 24, 38), (255, 206, 74), (255, 236, 190)
job = json.load(open(f'{D}/job.json')); words = json.load(open(f'{D}/words.json'))
def lora(s):
    f = ImageFont.truetype(f'{D}/Lora.ttf', s); f.set_variation_by_axes([700]); return f
F = lora(66); FS = lora(50); Z = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', 50, index=4)
CAPS = []; k = 0
for ln in job['lines']:
    toks = ln['text'].split()
    for n, zh in ln['caps']:
        CAPS.append(dict(w=[(toks_[0], *words[k + i][1:]) for i, toks_ in enumerate([(t,) for t in toks[:n]])], zh=zh)); toks = toks[n:]; k += n
    assert not toks, ln
assert k == len(words), (k, len(words))
for i, c in enumerate(CAPS): c['t0'] = 0 if i == 0 else c['w'][0][1] - .08; 
for i, c in enumerate(CAPS): c['t1'] = CAPS[i + 1]['t0'] if i + 1 < len(CAPS) else DUR
def wrap(ws, mx=900):
    sp = F.getlength(' '); tot = sum(F.getlength(w[0]) for w in ws) + sp * (len(ws) - 1); n = int(np.ceil(tot / mx)); best = None
    if n <= 1: return [ws]
    import itertools
    for cut in itertools.combinations(range(1, len(ws)), n - 1):
        L = [ws[a:b] for a, b in zip((0,) + cut, cut + (len(ws),))]; m = max(sum(F.getlength(w[0]) for w in l) + sp * (len(l) - 1) for l in L)
        if best is None or m < best[0]: best = (m, L)
    return best[1]
CACHE = {}
def overlay(t):
    i = next(j for j, c in enumerate(CAPS) if c['t0'] <= t < c['t1'] or j == len(CAPS) - 1); c = CAPS[i]
    cur = max([j for j, w in enumerate(c['w']) if w[1] - .03 <= t], default=-1); tt = t < 3.3
    if cur == len(c['w']) - 1 and t > c['w'][-1][2] + .25: cur = -1
    key = (i, cur, tt)
    if key not in CACHE:
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); L = wrap(c['w']); y = 1405 - 84 * (len(L) - 1); j = 0; sp = F.getlength(' ')
        for l in L:
            x = (W - sum(F.getlength(w[0]) for w in l) - sp * (len(l) - 1)) / 2
            for w in l: d.text((x, y), w[0], font=F, fill=SUN if j == cur else CREAM, stroke_width=8, stroke_fill=INK, anchor='ls'); x += F.getlength(w[0]) + sp; j += 1
            y += 84
        d.text((W / 2, y - 4), c['zh'], font=Z, fill=SKY, stroke_width=7, stroke_fill=INK, anchor='ms')
        if tt: d.text((W / 2, 300), 'Central, Hong Kong', font=FS, fill=CREAM, stroke_width=7, stroke_fill=INK, anchor='ms')
        a = np.asarray(im).astype(np.float32); CACHE.clear(); CACHE[key] = (a[..., :3], a[..., 3:] / 255)
    return CACHE[key]
def comp(img, t): c, a = overlay(t); return np.clip(np.asarray(img).astype(np.float32) * (1 - a) + c * a, 0, 255).astype(np.uint8)
def audio():
    vo = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{D}/vo.wav', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32); n = int(DUR * SR); o = np.zeros(n); o[:min(n, len(vo))] = vo[:n]; rng = np.random.default_rng(5); t = np.arange(n) / SR
    def band(x, a, b): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < a) | (f > b)] = 0; y = np.fft.irfft(X, len(x)); return y / (y.std() + 1e-9)
    win = lambda a, b, r=.25: np.clip((t - a) / r, 0, 1) * np.clip((b - t) / r, 0, 1); pk = np.abs(o).max()
    out_ = 1 - .7 * win(13.3, 16.0) - .7 * win(31.9, 35.0); amb = band(rng.standard_normal(n), 160, 850) * (1 + .3 * np.sin(1.4 * t) + .2 * np.sin(3.7 * t)) * .010 * out_ + band(rng.standard_normal(n), 40, 160) * .008 * out_
    def bell(t0, g):
        for dt in (0, .24):
            i = int((t0 + dt) * SR); m = min(int(.9 * SR), n - i); x = np.arange(m) / SR; amb[i:i + m] += g * sum(a * np.sin(2 * np.pi * fr * x) for a, fr in ((1, 1480), (.55, 2960), (.4, 4010), (.2, 5870))) * np.exp(-x * 6)
    bell(3.45, .026); bell(41.55, .022)
    amb += win(18.0, 20.3) * (np.sin(2 * np.pi * (70 + 6 * np.clip(t - 18, 0, 2)) * t) * .012 + band(rng.standard_normal(n), 250, 1100) * .008 * (1 + np.sign(np.sin(2 * np.pi * 9 * t))) / 2)   # crane motor
    amb += win(32.7, 34.4, .1) * band(rng.standard_normal(n), 2200, 6500) * .008 * np.abs(np.sin(2 * np.pi * 2.6 * t))                                                             # pencil
    for a in np.arange(25.9, 28.0, 1.0): amb += win(a, a + .45, .12) * band(rng.standard_normal(n), 900, 2600) * .008                                                             # squeegee
    y = (o / pk * .8 + amb) * np.clip((DUR - t) / .6, 0, 1); y.astype(np.float32).tofile('/tmp/m.raw'); base = ['ffmpeg', '-hide_banner', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '/tmp/m.raw', '-af']
    r = subprocess.run(base + ['loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; m = json.loads(re.findall(r'\{[^{}]+\}', r)[-1])
    subprocess.run(base + [f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000", '-ac', '2', '/tmp/m.wav'], capture_output=True, check=True)
if __name__ == '__main__':
    if sys.argv[1] == 'test':
        Image.fromarray(comp(Image.open(sys.argv[2]).convert('RGB').resize((W, H)), float(sys.argv[3]))).save(sys.argv[4], quality=88); sys.exit()
    if sys.argv[1] == 'audio': audio(); sys.exit()
    audio(); out = f"{D}/{job['out']}"
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-i', '/tmp/m.wav', '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-t', f'{DUR:.3f}', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(N):
        im = Image.open(f'{D}/blender/plates/{f:04d}.png').convert('RGB')
        for q in range(2): p.stdin.write(comp(im, (f * 2 + q) / 30).tobytes())
    p.stdin.close(); assert p.wait() == 0
    json.dump(dict(dur=DUR, caps=[dict(t0=round(c['t0'], 2), t1=round(c['t1'], 2), en=' '.join(w[0] for w in c['w']), zh=c['zh']) for c in CAPS]), open(f'{D}/timeline.json', 'w'), ensure_ascii=False, indent=1)
