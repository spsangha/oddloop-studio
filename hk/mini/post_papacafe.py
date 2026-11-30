"""post_papacafe.py FRAMES_DIR OUT.mp4 VO.mp3 - HK Unlocked PapaCafe Reel: grade, $26->$1 sticker, bilingual captions,
flat 2D end card over the last 3D shot, VO + quiet synth bakery/street ambience + soft taps at cuts (no whoosh)."""
import sys, os, glob, math, subprocess, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post import grade, ambience, pop, FPS, W, H, FONTS, GOLD, INK, RED
CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def MB(s): return ImageFont.truetype(os.path.join(FONTS, 'Montserrat-Black.ttf'), s)
def MX(s): return ImageFont.truetype(os.path.join(FONTS, 'Montserrat-ExtraBold.ttf'), s)
def ZH(s): return ImageFont.truetype(CJK, s, index=4)          # Noto Sans CJK HK
WINE = (110, 14, 30)
CUTS = [0, 36, 82, 118, 158, 192, 228, 266, 308, 350, 372, 410, 450, 484, 525]
END0 = 525
CAPS = [  # (t0, t1, EN, ZH)
    (0.25, 3.35, 'A $26 truffle egg tart, for $1', '二十六蚊松露蛋撻，一蚊有交易'),
    (3.35, 4.85, 'This weekend only', '只限今個週末'),
    (4.85, 9.45, 'PapaCafe, Fashion Walk\nCauseway Bay · MTR Exit E', '銅鑼灣Fashion Walk PapaCafe\n港鐵E出口'),
    (9.45, 14.45, 'Sat & Sun, 1-3pm · 200 a day, one each', '星期六日，下午一至三點，每日200個，每人一個'),
    (14.45, 15.3, 'Missed it?', '錯過咗？'),
    (15.3, END0 / FPS, 'Old-school egg tarts\n$4 / $5 / $6', '傳統蛋撻：\n深水埗$4、觀塘$5、北角$6'),
]
d0 = ImageDraw.Draw(Image.new('RGB', (8, 8)))
def tw(s, f): b = d0.textbbox((0, 0), s, font=f); return b[2] - b[0]
def wrap(s, f, maxw, cjk=False):
    if '\n' in s: return sum((wrap(x, f, maxw, cjk) for x in s.split('\n')), [])
    if tw(s, f) <= maxw: return [s]
    if cjk:
        cs = [i for i, c in enumerate(s) if c in '，、']
        if cs:
            i = min(cs, key=lambda i: abs(i - len(s) / 2)); return wrap(s[:i], f, maxw, True) + wrap(s[i + 1:], f, maxw, True)
        k = len(s) // 2; return [s[:k], s[k:]]
    for sep in (' · ',):
        if sep in s:
            a, b = s.split(sep, 1); return wrap(a, f, maxw) + wrap(b, f, maxw)
    ws = s.split(); lines = ['']
    for w_ in ws:
        t = (lines[-1] + ' ' + w_).strip()
        if tw(t, f) <= maxw or not lines[-1]: lines[-1] = t
        else: lines.append(w_)
    return lines

def caption(en, zh):
    maxw = W - 2 * 90; se, sz = 58, 64
    while se > 46 and any(tw(x, MB(se)) > maxw for x in en.split('\n')): se -= 2
    while sz > 50 and any(tw(x, ZH(sz)) > maxw for x in zh.split('\n')): sz -= 2
    fe, fz = MB(se), ZH(sz)
    le, lz = wrap(en, fe, maxw), wrap(zh, fz, maxw, True)
    lines = [(l, fe, (255, 255, 255)) for l in le] + [(l, fz, GOLD) for l in lz]
    lh = [76 if f is fe else 88 for _, f, _ in lines]; bw = max(tw(l, f) for l, f, _ in lines) + 64; bh = sum(lh) + 40
    im = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], 30, fill=(12, 8, 10, 190))
    y = 18
    for (l, f, c), h in zip(lines, lh):
        b = d.textbbox((0, 0), l, font=f); x = (bw - (b[2] - b[0])) / 2 - b[0]
        d.text((x, y + (h - (b[3] - b[1])) / 2 - b[1]), l, font=f, fill=c, stroke_width=3, stroke_fill=(0, 0, 0)); y += h
    return im

def sticker():
    f1, fs, f2 = MB(150), MB(84), ZH(84); ft = MB(40)
    old, new, zh = 'HK$26', 'HK$1', '$1 松露開心果蛋撻'
    wo, wn, wa = tw(old, fs), tw(new, f1), 90
    bw = max(wo + wa + wn + 60, tw(zh, f2)) + 110; bh = 360
    im = Image.new('RGBA', (bw + 80, bh + 130), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ox, oy = 40, 70
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([ox + 8, oy + 14, ox + bw + 8, oy + bh + 14], 46, fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d.rounded_rectangle([ox - 8, oy - 8, ox + bw + 8, oy + bh + 8], 52, fill=(255, 255, 255, 255))
    d.rounded_rectangle([ox, oy, ox + bw, oy + bh], 46, fill=GOLD + (255,))
    tab = 'HK UNLOCKED'; tb = d.textbbox((0, 0), tab, font=ft); tww = tb[2] - tb[0] + 44
    d.rounded_rectangle([ox + 34, oy - 46, ox + 34 + tww, oy + 16], 16, fill=RED + (255,), outline=(255, 255, 255, 255), width=5)
    d.text((ox + 34 + 22 - tb[0], oy - 46 + 14 - tb[1]), tab, font=ft, fill=(255, 255, 255))
    x0 = ox + (bw - (wo + wa + wn + 60)) / 2; yb = oy + 190                        # shared baseline-ish bottom
    b = d.textbbox((0, 0), old, font=fs); d.text((x0 - b[0], yb - b[3]), old, font=fs, fill=(90, 70, 60))
    ym = yb - (b[3] - b[1]) / 2 - 6; d.line([x0 - 6, ym + 10, x0 + wo + 6, ym - 10], fill=RED, width=12)  # strike-through
    ax = x0 + wo + 30; ay = yb - 42; d.polygon([(ax, ay - 9), (ax + 52, ay - 9), (ax + 52, ay - 26), (ax + wa - 10, ay), (ax + 52, ay + 26), (ax + 52, ay + 9), (ax, ay + 9)], fill=INK)
    b = d.textbbox((0, 0), new, font=f1); d.text((ax + wa + 30 - b[0], yb + 4 - b[3]), new, font=f1, fill=RED)
    b = d.textbbox((0, 0), zh, font=f2); d.text((ox + (bw - (b[2] - b[0])) / 2 - b[0], oy + 228 - b[1]), zh, font=f2, fill=INK)
    return im.rotate(3, resample=Image.BICUBIC, expand=True)

def end_card():
    cw, ch = 940, 1240; im = Image.new('RGBA', (cw + 60, ch + 60), (0, 0, 0, 0)); ox = oy = 30
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([ox + 6, oy + 14, ox + cw + 6, oy + ch + 14], 44, fill=(0, 0, 0, 160))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12))); d = ImageDraw.Draw(im)
    d.rounded_rectangle([ox, oy, ox + cw, oy + ch], 44, fill=(255, 250, 240, 255))
    d.rounded_rectangle([ox, oy, ox + cw, oy + 430], 44, fill=WINE + (255,)); d.rectangle([ox, oy + 380, ox + cw, oy + 430], fill=WINE + (255,))
    def ctext(y, s, f, c, x=None, anchor='c'):
        b = d.textbbox((0, 0), s, font=f); w_ = b[2] - b[0]
        xx = ox + (cw - w_) / 2 if anchor == 'c' else (x if anchor == 'l' else x - w_)
        d.text((xx - b[0], y - b[1]), s, font=f, fill=c); return b[3] - b[1]
    ft = MB(34); tab = 'HK UNLOCKED'; tb = d.textbbox((0, 0), tab, font=ft)
    d.rounded_rectangle([ox + 40, oy + 36, ox + 40 + tb[2] - tb[0] + 40, oy + 96], 14, fill=RED, outline=(255, 255, 255), width=4)
    d.text((ox + 60 - tb[0], oy + 50 - tb[1]), tab, font=ft, fill=(255, 255, 255))
    ctext(oy + 125, '$1 truffle egg tart', MB(70), GOLD)
    ctext(oy + 215, '$1 松露開心果蛋撻 (normally HK$26)', ZH(44), (255, 255, 255))
    ctext(oy + 285, 'PapaCafe, Fashion Walk · MTR Exit E', MX(38), (255, 255, 255))
    ctext(oy + 345, '5-6 Dec · 1-3pm · 200/day · one each', MX(38), (255, 230, 170))
    ctext(oy + 470, 'Old-school egg tarts', MB(48), INK); ctext(oy + 535, '傳統蛋撻', ZH(42), (120, 90, 70))
    rows = [('San Hing Bakery', 'Sham Shui Po · 深水埗', '$4'), ('Tsui Lam Yuen', 'Kwun Tong · 觀塘', '$5'), ('Kang Tian Bakery', 'North Point · 北角', '$6')]
    for k, (nm, ar, pr) in enumerate(rows):
        y = oy + 625 + k * 140; d.rounded_rectangle([ox + 40, y - 14, ox + cw - 40, y + 112], 24, fill=(246, 232, 205))
        ctext(y + 2, nm, MB(44), INK, ox + 70, 'l')
        b = d.textbbox((0, 0), ar, font=ZH(34)); d.text((ox + 70 - b[0], y + 62 - b[1]), ar, font=ZH(34), fill=(110, 80, 60))
        d.rounded_rectangle([ox + cw - 210, y + 4, ox + cw - 64, y + 94], 22, fill=RED)
        ctext(y + 20, pr, MB(56), (255, 255, 255), ox + cw - 137 + tw(pr, MB(56)) / 2, 'r')
    ctext(oy + 1062, 'Which would you queue for?', MB(52), RED); ctext(oy + 1135, '你會排邊間？', ZH(52), INK)
    ctext(oy + 1205, 'Sources: am730 (29 Nov 2026), The Standard (13 Nov 2026)', MX(22), (140, 120, 100))
    return im

def taps(dur, sr=48000):
    n = int(dur * sr); x = np.zeros(n); rng = np.random.default_rng(7)
    for c in CUTS[1:]:
        i = int(c / FPS * sr); m = int(0.05 * sr); tt = np.arange(m) / sr
        thump = np.sin(2 * math.pi * 210 * tt) * np.exp(-tt * 90); tick = rng.standard_normal(m) * np.exp(-tt * 260) * 0.35
        x[i:i + m] += (thump + tick)[:max(0, n - i)] * 0.5
    return x

def mix(dur, vo, out):
    sr = 48000; amb = out + '.amb.wav'; ambience(dur, amb)
    tp = (np.stack([taps(dur)] * 2, 1) * 0.25 * 32767).astype(np.int16).tobytes(); tw_ = out + '.tap.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(sr), '-ac', '2', '-i', '-', tw_], input=tp, check=True)
    fc = ('[0:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-2:LRA=7,apad[v];[1:a]volume=1.0[a];[2:a]volume=0.55[t];'
          '[v][a][t]amix=inputs=3:duration=longest:normalize=0,atrim=0:%.3f[m]' % dur)
    mixw = out + '.mix.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vo, '-i', amb, '-i', tw_, '-filter_complex', fc, '-map', '[m]', mixw], check=True)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mixw, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
    af = ('loudnorm=I=-14:TP=-1.5:LRA=9:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true'
          % (j['input_i'], j['input_tp'], j['input_lra'], j['input_thresh'], j['target_offset']))
    fin = out + '.a.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mixw, '-af', af + ',aresample=48000', fin], check=True)
    for p in (amb, tw_, mixw): os.remove(p)
    return fin

if __name__ == '__main__':
    fdir, out, vo = sys.argv[1:4]
    fs = sorted(glob.glob(os.path.join(fdir, '**', 'f*.png'), recursive=True), key=lambda p: int(os.path.basename(p)[1:5]))
    n = len(fs); dur = n / FPS; st = sticker(); ec = end_card()
    caps = [(a, b, caption(e, z)) for a, b, e, z in CAPS]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', out + '.v.mp4'], stdin=subprocess.PIPE)
    for i, f in enumerate(fs):
        t = i / FPS; im = grade(Image.open(f).convert('RGB').resize((W, H), Image.LANCZOS)).convert('RGBA')
        s = pop(t + 0.05) if i < 82 else 0.0
        if i >= 76: s *= max(0.0, 1 - (i - 76) / 6)
        if s > 0.01:
            k = s * 0.84; s2 = st.resize((max(1, int(st.width * k)), max(1, int(st.height * k))), Image.BICUBIC)
            im.alpha_composite(s2, (int(W / 2 - s2.width / 2), int(470 - s2.height / 2)))
        if i < END0:
            for a, b, c in caps:
                if a <= t < b:
                    al = min(1.0, (t - a) * 10, (b - t) * 12)
                    c2 = c.copy(); c2.putalpha(c2.getchannel('A').point(lambda v: int(v * al)))
                    im.alpha_composite(c2, (int(W / 2 - c.width / 2), int(1390 - c.height / 2)))
        else:
            u = min(1.0, (i - END0) / 6); e = ec if u >= 1 else ec.resize((int(ec.width * (0.92 + 0.08 * u)), int(ec.height * (0.92 + 0.08 * u))))
            e = e.copy(); e.putalpha(e.getchannel('A').point(lambda v: int(v * u)))
            im.alpha_composite(e, (int(W / 2 - e.width / 2), int(930 - e.height / 2)))
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close(); assert p.wait() == 0
    a = mix(dur, vo, out)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '.v.mp4', '-i', a, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', '-movflags', '+faststart', out], check=True)
    os.remove(out + '.v.mp4'); os.remove(a); print('done', out, n, 'frames', round(dur, 2), 's')
