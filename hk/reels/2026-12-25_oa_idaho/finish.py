"""Odd Atlas Short finisher: drawn plates (15 fps) + label cards + captions + voice + soft foley -> 1080x1920 30 fps MP4
python3 finish.py final | python3 finish.py still 0,40,..."""
import sys, os, json, subprocess, glob, numpy as np
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); os.chdir(H)
A = json.load(open('blender/anchors.json')); T = json.load(open('blender/times.json')); W, L = T['words'], T['L']; POS = A['pos']; NF = 663; DUR = NF / 15
FT = [p for p in glob.glob('/usr/local/share/fonts/**/Montserrat-ExtraBold.ttf', recursive=True) + glob.glob('/home/user/.local/share/fonts/Montserrat-ExtraBold.ttf') + glob.glob('/usr/local/share/fonts/**/Montserrat-Black.ttf', recursive=True) + glob.glob('../../fonts/Montserrat*lack.ttf')][0]
F = lambda s: ImageFont.truetype(FT, s)
GREEN, GOLD, WHITE, YEL = (22, 58, 48), (221, 170, 68), (250, 246, 234), (255, 208, 92)
def wt(w, a=0): return next(b for x, b, c in W if x.lower().strip('.,') == w and b >= a - .01)
_c = {}
def card(txt, size, pad=(34, 22), edge=5):
    k = (txt, size)
    if k in _c: return _c[k]
    f = F(size); S = 2; f2 = F(size * S); ls = [[(p, i % 2) for i, p in enumerate(l.replace('}', '{').split('{')) if p] for l in txt.split('\n')]
    ws = [sum(f2.getlength(p) for p, _ in l) for l in ls]; lh = int(size * 1.16 * S); w = int(max(ws)) + pad[0] * 2 * S; h = lh * len(ls) + pad[1] * 2 * S
    im = Image.new('RGBA', (w + 24, h + 24), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((14, 18, w + 14, h + 18), 40, fill=(20, 16, 12, 80)); d.rounded_rectangle((6, 6, w + 6, h + 6), 40, fill=GREEN + (255,), outline=GOLD + (255,), width=edge * S)
    y = 6 + pad[1] * S
    for l, lw in zip(ls, ws):
        x = 6 + (w - lw) / 2
        for p, g in l: d.text((x, y + lh / 2), p, font=f2, fill=YEL if g else WHITE, anchor='lm'); x += f2.getlength(p)
        y += lh
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS); _c[k] = im; return im
# (from, until, text, size, where) where = (x, y) or anchor name with offset
LB = [(0, 1.62, 'Why is Idaho\nso {skinny?}', 88, (540, 270)),
      (wt('forty-five'), L[1], '{45} miles', 78, ('tape', 0, -150)),
      (L[1] + .5, L[2], '{305} miles', 78, ('tape2', 0, 150)), (wt('six'), L[2], '{6x} wider', 78, (540, 270)),
      (L[2], wt('bigger') - .05, 'Idaho in {1863}', 78, (540, 230)), (wt('bigger') - .05, L[3], 'About {20%}\nbigger', 74, (540, 250)), (wt('giant') - .1, L[3], '{Texas}', 66, ('txg', 0, 0)), (wt('idaho', L[2]), L[3], '{Idaho}', 66, ('idg', 0, 0)),
      (wt('montana', L[3]), L[4], '{All} of Montana', 60, ('mt', -20, 0)), (wt('almost', L[3]), L[4], '{Almost all}\nof Wyoming', 54, ('wy', -60, 60)),
      (L[4] + .5, wt('smaller') - .45, 'Idaho asks\n{Congress}', 70, (540, 270)), (wt('smaller'), L[5], "{Idaho's} plan", 66, ('ask', 0, 0)), (wt('rocky'), L[5] + .3, 'Rocky\n{Mountains}', 56, ('rock', 170, -170)),
      (wt('missoula'), L[6], '{Missoula}', 70, ('mis', 0, -120)),
      (wt('sidney') - .1, wt('went') - .1, 'Judge {Sidney\nEdgerton}', 70, (540, 270)), (wt('congress', L[6]), L[7], '{Congress}', 72, (540, 270)),
      (wt('montana', L[7]), wt('bitterroot') - .05, '{Montana}', 72, ('bit', 330, 20)), (wt('bitterroot'), L[8], 'Bitterroot\n{Mountains}', 58, ('bit', 330, 20)),
      (L[8] + .35, L[9], '{26 May} 1864', 74, (540, 250)), (wt('first'), wt('and', L[9]) - .05, 'First {governor}', 72, (540, 300)), (wt('too', L[9]), L[10], '{Too late}', 84, (540, 250)),
      (L[10] + .3, L[11], '{Myth}', 100, (540, 290)), (L[11] + .5, L[12], 'Surveyed\n{1904 to 1906}', 70, (540, 290)), (wt('valleys'), wt('left'), 'Lost {valleys}', 66, (640, 540))]
NUM = {'forty-five': '45', 'eighteen': '', 'sixty-three,': '1863,', 'sixty-four,': '1864,', 'forty': '40'}
CH = []; cur = []
for i, (w, a, b) in enumerate(W):
    x = NUM.get(w, w)
    if x: cur.append((x, a, b))
    nx = W[i + 1] if i + 1 < len(W) else None
    if cur and (nx is None or w[-1] in '.,' or len(cur) >= 4 or sum(len(c[0]) + 1 for c in cur) + len(nx[0]) > 20): CH.append((cur[0][1], cur)); cur = []
CAPS = [(a, CH[i + 1][0] if i + 1 < len(CH) else DUR, c) for i, (a, c) in enumerate(CH)]
_k = {}
def cap(ws, on):
    k = (tuple(w for w, *_ in ws), on)
    if k in _k: return _k[k]
    f = F(68); sp = 17; wd = [f.getlength(w) for w, *_ in ws]; tw = sum(wd) + sp * (len(ws) - 1); w = int(tw + 64); h = 116
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, w - 1, h - 1), 26, fill=GREEN + (236,)); x = 32
    for i, (t, *_ ) in enumerate(ws): d.text((x, h / 2 + 1), t, font=f, fill=YEL if i == on else WHITE, anchor='lm'); x += wd[i] + sp
    if w > 1000: im = im.resize((1000, int(h * 1000 / w)), Image.LANCZOS)
    _k[k] = im; return im
def comp(n):
    t = n / 30; pf = min(NF - 1, n // 2); im = Image.open(f'blender/plates/{pf:04d}.png').convert('RGB')
    for a, b, tx, s, wh in LB:
        if not a - .01 <= t < b - .034: continue   # one frame early: never spill onto the next shot
        c = card(tx, s); k = min(1, (t - a) / .18) if a > 0 else 1; sc = 1 if k >= 1 else .7 + .36 * k if k < .8 else 1.04
        if sc != 1: c = c.resize((int(c.width * sc), int(c.height * sc)), Image.BILINEAR)
        if isinstance(wh[0], str):
            p = POS[str(pf)].get(wh[0]); 
            if not p: continue
            x, y = p[0] + wh[1], p[1] + wh[2]
        else: x, y = wh
        x = min(1080 - 30 - c.width / 2, max(30 + c.width / 2, x)); y = min(1230 - c.height / 2, max(170 + c.height / 2, y)); im.paste(c, (int(x - c.width / 2), int(y - c.height / 2)), c)
    for a, b, ws in CAPS[1:]:   # hook card alone first (vidIQ: one readable line at the start)
        if a - .02 <= t < b - .02:
            on = max([i for i, w in enumerate(ws) if w[1] <= t + .03] or [0]); c = cap(ws, on); im.paste(c, (540 - c.width // 2, 1370 - c.height // 2), c)
    return im
def audio():
    import wave
    w = wave.open('vo_fast.wav'); sr = w.getframerate(); v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, w.getnchannels()).mean(1) / 32768
    N = int(DUR * sr); x = np.zeros(N, np.float32); v = v[:N]; x[:len(v)] = v; fx = np.zeros(N, np.float32); r = np.random.default_rng(4)
    def put(t, s, g):
        i = int(max(0, t) * sr); s = s[:N - i]; fx[i:i + len(s)] += s * g
    tt = np.arange(int(.35 * sr)) / sr; thump = np.sin(2 * np.pi * (58 * tt + 40 * (1 - np.exp(-tt * 30)) / 30)) * np.exp(-tt * 13)
    tp = np.arange(int(.09 * sr)) / sr; pop = np.sin(2 * np.pi * (520 * tp + 900 * tp ** 2)) * np.exp(-tp * 55)
    tk = np.arange(int(.05 * sr)) / sr; tick = np.convolve(r.standard_normal(len(tk)), np.ones(6) / 6, 'same') * np.exp(-tk * 110)
    for a, *_ in LB[1:]: put(a, pop, .10)
    for a in (L[2], wt('bigger') + .6, wt('montana', L[3]), wt('almost', L[3]), wt('smaller') - .3, wt('missoula'), wt('montana', L[7]), wt('took', L[12]) + .1): put(a, thump, .22)
    for i in range(8): put(L[1] + .05 + i * .11, tick, .12); put(wt('border', L[7]) + i * .17, tick, .10)
    # quiet room bed: warm low pad, very soft
    q = np.arange(N) / sr; pad = np.zeros(N, np.float32); bars = [(110, 165, 220), (98, 147, 196), (87.3, 131, 174.6), (98, 147, 196)]; bl = DUR / 8
    for i in range(8):
        e = np.clip(1 - np.abs((q - (i + .5) * bl) / (bl * .72)), 0, 1) ** .7
        for f_ in bars[i % 4]: pad += (np.sin(2 * np.pi * f_ * q) * (1 + .3 * np.sin(2 * np.pi * .4 * q)) * e).astype(np.float32)
    x = x + fx + pad * .010; o = wave.open('/tmp/mix.wav' if os.access('/tmp', os.W_OK) and not os.path.exists('/dev/shm/b') else '/dev/shm/b/mix.wav', 'wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr); o.writeframes((np.clip(x, -.99, .99) * 32767).astype(np.int16).tobytes()); o.close(); return '/dev/shm/b/mix.wav' if os.path.exists('/dev/shm/b') else '/tmp/mix.wav'
if sys.argv[1] == 'still':
    os.makedirs('/dev/shm/b/fs', exist_ok=True)
    for f in sys.argv[2].split(','): comp(int(f) * 2 + 1).save(f'/dev/shm/b/fs/{int(f):04d}.jpg', quality=90)
else:
    m = audio(); p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-i', m, '-af', 'loudnorm=I=-14.5:TP=-1.2:LRA=9', '-ar', '48000', '-ac', '2', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-t', f'{DUR:.3f}', 'OddAtlas_idaho_panhandle.mp4'], stdin=subprocess.PIPE)
    for n in range(NF * 2): p.stdin.write(comp(n).tobytes())
    p.stdin.close(); assert p.wait() == 0; json.dump(dict(labels=[[a, b, t] for a, b, t, *_ in LB], dur=DUR), open('timeline.json', 'w')); print('DONE')
