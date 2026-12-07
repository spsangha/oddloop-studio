"""post_stanley.py FRAMES_DIR OUT.mp4 VO.wav TIMELINE.json - HK Unlocked Stanley bus 6 Reel (real Blender Cycles frames).
Grade, headline + caveat pill in 0-3 s, one label per shot, bilingual captions from 3 s (none on the modelled end sign),
VO + quiet synth sea-road ambience (no bell, no whoosh) + soft taps at cuts. 24 fps renders -> 30 fps (source frame int(t*24))."""
import sys, os, glob, math, subprocess, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.signal import lfilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post import grade, pop, W, H, FONTS, GOLD, INK, RED
SRC_FPS, FPS = 24, 30
CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def MB(s): return ImageFont.truetype(os.path.join(FONTS, 'Montserrat-Black.ttf'), s)
def MX(s): return ImageFont.truetype(os.path.join(FONTS, 'Montserrat-ExtraBold.ttf'), s)
def ZH(s): return ImageFont.truetype(CJK, s, index=4)
TEAL = (19, 111, 128); YEL = (255, 214, 64)
CUTS = [0, 30, 62, 106, 160, 221, 283, 330, 376, 420, 463]                 # source-frame cuts (stanley_bus6.py SHOTS)
SCENE = {0: 'coast', 30: 'coast', 62: 'coast', 106: 'board', 160: 'board', 221: 'frontseat', 283: 'prices', 330: 'prices',
         376: 'arrive', 420: 'arrive', 463: 'summary'}
END_T = 463 / SRC_FPS
HEAD = (0.0, 2.6); PIN = (0.5, 3.0)
LABELS = [  # (t0, t1, EN, ZH)
    (4.55, 9.1, 'Hong Kong station Exit B1', '香港站B1出口'),
    (9.3, 11.7, 'Top deck, front row', '上層第一排'),
    (15.75, END_T - 0.05, 'about 1 hour · get off at Stanley Village', '車程約1小時 · 赤柱村站落車'),
]
CAPS = [
    (3.0, 4.43, 'Stanley for HK$11.4,\nnot a HK$140 taxi', '去赤柱HK$11.4，唔使搭HK$140的士'),
    (4.43, 9.23, 'Citybus 6 leaves Exchange Square,\nby Hong Kong station Exit B1', '城巴6號由中環交易廣場開出，香港站B1出口'),
    (9.23, 11.79, 'Grab the top deck front seat\nfor Repulse Bay', '坐上層第一排，沿途睇淺水灣'),
    (11.79, 15.66, 'A taxi on the same roads\nmeters about HK$140', '同一條路搭的士，咪錶大約HK$140'),
    (15.66, END_T, 'The catch: about an hour.\nGet off at Stanley Village', '要留意：車程約1小時，赤柱村站落車'),
]
d0 = ImageDraw.Draw(Image.new('RGB', (8, 8)))
def tw(s, f): b = d0.textbbox((0, 0), s, font=f); return b[2] - b[0]

def caption(en, zh):
    maxw = 760; se, sz = 52, 56
    while se > 40 and any(tw(x, MB(se)) > maxw for x in en.split('\n')): se -= 2
    zl = [zh] if tw(zh, ZH(sz)) <= maxw else [zh[:zh.index('，') + 1], zh[zh.index('，') + 1:]] if '，' in zh else [zh]
    while sz > 42 and any(tw(x, ZH(sz)) > maxw for x in zl): sz -= 2
    fe, fz = MB(se), ZH(sz)
    lines = [(l, fe, (255, 255, 255), 66) for l in en.split('\n')] + [(l, fz, GOLD, 76) for l in zl]
    bw = max(tw(l, f) for l, f, _, _ in lines) + 56; bh = sum(h for *_, h in lines) + 30
    im = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], 28, fill=(10, 24, 32, 196)); y = 15
    for l, f, c, h in lines:
        b = d.textbbox((0, 0), l, font=f); d.text(((bw - (b[2] - b[0])) / 2 - b[0], y + (h - (b[3] - b[1])) / 2 - b[1]), l, font=f, fill=c,
                                                  stroke_width=3, stroke_fill=(0, 0, 0)); y += h
    return im

def headline():
    f1, f2, fz = MB(96), MB(96), ZH(78)
    l1, l2a, l2b, zh = 'Stanley for', 'HK$11.4,', 'not HK$140', '赤柱$11.4 唔使$140'
    bw = max(tw(l1, f1), tw(l2a, f2), tw(l2b, f2), tw(zh, fz)) + 90; bh = 470
    im = Image.new('RGBA', (bw + 40, bh + 40), (0, 0, 0, 0)); ox = oy = 20
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([ox + 6, oy + 12, ox + bw + 6, oy + bh + 12], 40, fill=(0, 0, 0, 140))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10))); d = ImageDraw.Draw(im)
    d.rounded_rectangle([ox, oy, ox + bw, oy + bh], 40, fill=(255, 255, 255, 250), outline=RED + (255,), width=8)
    def c(y, s, f, col):
        b = d.textbbox((0, 0), s, font=f); d.text((ox + (bw - (b[2] - b[0])) / 2 - b[0], oy + y - b[1]), s, font=f, fill=col)
    c(34, l1, f1, INK); c(140, l2a, f2, RED); c(246, l2b, f2, TEAL); c(360, zh, fz, INK)
    return im

def pill(en, zh, fs=40, zs=42, col=TEAL):
    fe, fz = MB(fs), ZH(zs)
    while max(tw(en, fe), tw(zh, fz)) > 760: fs -= 2; zs -= 2; fe, fz = MB(fs), ZH(zs)
    bw = max(tw(en, fe), tw(zh, fz)) + 60; bh = fs + zs + 64
    im = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], 26, fill=col + (240,), outline=(255, 255, 255, 255), width=5)
    b = d.textbbox((0, 0), en, font=fe); d.text(((bw - (b[2] - b[0])) / 2 - b[0], 20 - b[1]), en, font=fe, fill=(255, 255, 255))
    b = d.textbbox((0, 0), zh, font=fz); d.text(((bw - (b[2] - b[0])) / 2 - b[0], 30 + fs - b[1]), zh, font=fz, fill=YEL)
    return im

def lowpass(x, fc, sr): a = math.exp(-2 * math.pi * fc / sr); return lfilter([1 - a], [1, -a], x)
def ambience(dur, out, sr=48000):
    n = int(dur * sr); rng = np.random.default_rng(6); t = np.arange(n) / sr
    surf = lowpass(rng.standard_normal(n), 500, sr) * (0.55 + 0.45 * np.sin(2 * math.pi * 0.13 * t) ** 2)     # sea wash
    engine = lowpass(rng.standard_normal(n), 120, sr) * 1.4 + 0.25 * np.sin(2 * math.pi * 52 * t) * (0.8 + 0.2 * np.sin(2 * math.pi * 0.5 * t))
    air = (lowpass(rng.standard_normal(n), 5000, sr) - lowpass(rng.standard_normal(n), 1800, sr)) * 0.2
    end = t >= END_T; mono = surf + air + engine * np.where(end, 0.4, 1.0)
    mono /= np.abs(mono).max(); fade = np.minimum(1, np.minimum(t / 0.3, (dur - t) / 0.5))
    pcm = (np.stack([mono * fade, np.roll(mono, 300) * fade], 1) * 0.5 * 32767).astype(np.int16).tobytes()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(sr), '-ac', '2', '-i', '-', '-af', 'loudnorm=I=-26:TP=-8:LRA=7', '-ar', '48000', out],
                   input=pcm, check=True)
def taps(dur, sr=48000):
    n = int(dur * sr); x = np.zeros(n); rng = np.random.default_rng(7)
    for c in CUTS[1:]:
        i = int(c / SRC_FPS * sr); m = int(0.05 * sr); tt = np.arange(m) / sr
        s = np.sin(2 * math.pi * 190 * tt) * np.exp(-tt * 90) + rng.standard_normal(m) * np.exp(-tt * 260) * 0.3
        x[i:i + m] += s[:max(0, n - i)] * 0.45
    return x
def mix(dur, vo, out, sr=48000):
    amb = out + '.amb.wav'; ambience(dur, amb); tpw = out + '.tap.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(sr), '-ac', '2', '-i', '-', tpw],
                   input=(np.stack([taps(dur)] * 2, 1) * 0.25 * 32767).astype(np.int16).tobytes(), check=True)
    fc = ('[0:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-2:LRA=7,apad[v];[1:a]volume=1.0[a];[2:a]volume=0.5[t];'
          '[v][a][t]amix=inputs=3:duration=longest:normalize=0,atrim=0:%.3f[m]' % dur)
    mw = out + '.mix.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vo, '-i', amb, '-i', tpw, '-filter_complex', fc, '-map', '[m]', mw], check=True)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mw, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
    af = ('loudnorm=I=-14:TP=-1.5:LRA=9:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true'
          % (j['input_i'], j['input_tp'], j['input_lra'], j['input_thresh'], j['target_offset']))
    fin = out + '.a.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mw, '-af', af + ',aresample=48000', fin], check=True)
    for p_ in (amb, tpw, mw): os.remove(p_)
    return fin

def scene_of(sf):
    k = max(c for c in CUTS if c <= sf); return SCENE[k], CUTS.index(k)
def alpha_of(t, a, b, fi=0.12, fo=0.1): return max(0.0, min(1.0, (t - a) / fi, (b - t) / fo))
def put(im, ov, x, y, al=1.0):
    if al < 0.999: ov = ov.copy(); ov.putalpha(ov.getchannel('A').point(lambda v: int(v * al)))
    im.alpha_composite(ov, (int(x), int(y)))

if __name__ == '__main__':
    fdir, out, vo, tl_path = sys.argv[1:5]; SUM_BOX = json.loads(os.environ.get('SUM_BOX', '[200, 380, 880, 1300]'))
    src = {int(os.path.basename(p)[1:5]): p for p in glob.glob(os.path.join(fdir, '**', 'f*.png'), recursive=True)}
    nsrc = max(src) + 1; assert len(src) == nsrc, f'missing frames: {nsrc - len(src)}'
    dur = nsrc / SRC_FPS; nout = int(round(dur * FPS))
    hd = headline(); pn = pill('Bus ride about 1 hour · taxi fare is an estimate', '巴士約1小時 · 的士車費為估算', 34, 36, INK)
    labs = [(a, b, pill(e, z, 46, 48)) for a, b, e, z in LABELS]; caps = [(a, b, caption(e, z)) for a, b, e, z in CAPS]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', out + '.v.mp4'], stdin=subprocess.PIPE)
    frames = []; cache = (None, None)
    for i in range(nout):
        t = i / FPS; sf = min(nsrc - 1, int(t * SRC_FPS)); sc, shot = scene_of(sf)
        if cache[0] != sf: cache = (sf, grade(Image.open(src[sf]).convert('RGB').resize((W, H), Image.LANCZOS)).convert('RGBA'))
        im = cache[1].copy(); boxes = [{'tag': 'shot%02d' % shot, 'box': [0, 0, W, H], 'essential': False}]
        if HEAD[0] <= t < HEAD[1]:
            s = pop(t + 0.12) if t < 0.5 else 1.0; al = alpha_of(t, -1, HEAD[1], fo=0.15)
            k = max(0.05, s); h2 = hd.resize((max(1, int(hd.width * k)), max(1, int(hd.height * k))), Image.BICUBIC)
            x, y = W / 2 - h2.width / 2, 520 - h2.height / 2; put(im, h2, x, y, al)
            bx = [int(W / 2 - hd.width / 2 + 20), int(520 - hd.height / 2 + 20), int(W / 2 + hd.width / 2 - 20), int(520 + hd.height / 2 - 20)]
            boxes.append({'tag': 'headline', 'box': bx, 'essential': True})
        if PIN[0] <= t < PIN[1]:
            al = alpha_of(t, PIN[0], PIN[1]); x, y = W / 2 - pn.width / 2, 1060; put(im, pn, x, y, al)
            boxes.append({'tag': 'price_pin', 'box': [int(x), int(y), int(x + pn.width), int(y + pn.height)], 'essential': True})
        for a, b, lb in labs:
            if a <= t < b:
                x, y = W / 2 - lb.width / 2, 250; put(im, lb, x, y, alpha_of(t, a, b))
                boxes.append({'tag': 'label:%d' % int(a), 'box': [int(x), int(y), int(x + lb.width), int(y + lb.height)], 'essential': True})
        for a, b, cp in caps:
            if a <= t < b and sc != 'summary':
                x, y = W / 2 - cp.width / 2, 1390 - cp.height; put(im, cp, x, y, alpha_of(t, a, b, 0.08, 0.08))
                boxes.append({'tag': 'caption', 'box': [int(x), int(y), int(x + cp.width), int(y + cp.height)], 'essential': True})
        if sc == 'summary': boxes.append({'tag': 'summary_sign', 'box': SUM_BOX, 'essential': True})
        frames.append({'t': round(t, 3), 'scene': sc, 'boxes': boxes})
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close(); assert p.wait() == 0
    a = mix(dur, vo, out)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '.v.mp4', '-i', a, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', '-movflags', '+faststart', out], check=True)
    os.remove(out + '.v.mp4'); os.remove(a)
    json.dump({'frames': frames, 'dur': round(dur, 3), 'lines': [[0.03, 4.249], [4.429, 9.05], [9.23, 11.61], [11.79, 14.735], [15.66, 19.122], [19.302, 21.826]]},
              open(tl_path, 'w'))
    print('done', out, nout, 'frames', round(dur, 2), 's')
