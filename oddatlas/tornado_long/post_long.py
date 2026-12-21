# Odd Atlas long video (16:9) - clean 2D information layer over the 3D render: titles, labels anchored to
# 3D points, animated number panels, safe-band gate, SRT captions, music bed, -14 LUFS / -1.5 dBTP, metadata strip.
# usage: python3 post_long.py RENDER.mp4|FRAMESDIR cues.json VO_DIR music.mp3 OUT.mp4 [STEP] [A B]
#   with A B: only overlay frames A..B to OUT (a raw mp4 part, no audio) - used for shards; OUT=final when A B absent
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC, CUES, VOD, MUS, OUT = sys.argv[1:6]   # (post_short.py sets sys.argv the same way before importing)
STEP = int(sys.argv[6]) if len(sys.argv) > 6 else 1
RANGE = (int(sys.argv[7]), int(sys.argv[8])) if len(sys.argv) > 8 else None
C = json.load(open(CUES)); AN = C['anchors']; FPS = C['fps']; NF = C['frames']; SH = C['shots']; DUR = C['duration']
CH = json.load(open(os.path.join(VOD, 'chunks.json'))); WD = json.load(open(os.path.join(VOD, 'words.json')))
W, H = C['size']
ASSETS = os.environ.get('TOR_ASSETS', 'assets')
FD = os.environ.get('FONTS', 'fonts')
XB = os.path.join(FD, 'Montserrat-ExtraBold.ttf'); SB = os.path.join(FD, 'Montserrat-SemiBold.ttf'); BD = os.path.join(FD, 'Montserrat-Bold.ttf')
_fc = {}
def F(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]
def ss(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ease(t, a, d=0.5): return ss((t - a) / d)

NAVY = (16, 26, 48); INK = (24, 32, 52); WHITE = (255, 255, 255); GREY = (110, 118, 135); LIGHT = (232, 236, 243)
RED = (214, 48, 49); ORANGE = (232, 120, 30); BLUE = (40, 110, 220); TAN = (190, 140, 70); GREEN = (46, 150, 90)
GOLD = (236, 176, 40); TEAL = (20, 140, 160); PURPLE = (110, 80, 190)

# ---------------------------------------------------------------- voice lookups (same as long3d.py)
def Cc(p):
    for c in CH:
        if c['text'].startswith(p): return c
    raise KeyError(p)
def t0(p): return Cc(p)['t0']
def t1(p): return Cc(p)['t1']
def cut(p): return round(t0(p) - 0.12, 3)
def nxt(p):
    i = Cc(p)['i']; return cut(CH[i + 1]['text']) if i + 1 < len(CH) else DUR
def norm(s): return ''.join(ch for ch in s.lower() if ch.isalnum())
def w(p, word, n=0):
    c = Cc(p); k = 0
    for x in WD:
        if c['t0'] - 0.01 <= x['t0'] <= c['t1'] + 0.01 and any(norm(q).startswith(norm(word)) for q in [x['w']] + x['w'].split()[1:]):
            if k == n: return x['t0']
            k += 1
    raise KeyError((p, word))
def shot_end(t):  # end of the shot that contains t
    for i in range(len(SH) - 1):
        if SH[i] <= t + 0.02 < SH[i + 1]: return SH[i + 1]
    return DUR

# ---------------------------------------------------------------- sprites
def shadowed(im, r=12, off=(0, 6), a=90):
    pad = r * 3
    big = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', big.size, (0, 0, 0, 0)); al = im.split()[3].point(lambda v: v * a // 255)
    sh.paste((0, 0, 0, 255), (pad + off[0], pad + off[1]), al); sh = sh.filter(ImageFilter.GaussianBlur(r))
    big.alpha_composite(sh); big.alpha_composite(im, (pad, pad)); return big

def tag(text, col=NAVY, fg=WHITE, size=34, dot=None):
    """small rounded label (place names, short facts)"""
    f = F(XB, size); tw = int(f.getlength(text)); asc, desc = f.getmetrics()
    ph, pw = int(size * 0.42), int(size * 0.62); dw = int(size * 0.62) if dot else 0
    im = Image.new('RGBA', (tw + pw * 2 + dw, asc + desc // 2 + ph * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=im.height // 2, fill=col + (238,))
    if dot: d.ellipse([pw - 4, im.height / 2 - size * 0.2, pw - 4 + size * 0.4, im.height / 2 + size * 0.2], fill=dot)
    d.text((pw + dw, ph + 1), text, font=f, fill=fg); return shadowed(im, 8, (0, 4), 80)

def panel(rows, w=None, accent=None, bg=WHITE, pad=34, gap=10, alpha=244):
    """card: rows = [(text, font, size, colour)], optional accent bar on the left"""
    lines = []
    for text, fp, size, col in rows:
        f = F(fp, size); asc, desc = f.getmetrics(); lines.append((text, f, col, asc + desc // 3, int(f.getlength(text))))
    tw = max(l[4] for l in lines); th = sum(l[3] for l in lines) + gap * (len(lines) - 1)
    ab = 12 if accent else 0
    W_ = (w or tw + pad * 2) + ab; H_ = th + pad * 2 - 8
    im = Image.new('RGBA', (W_, H_), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W_ - 1, H_ - 1], radius=22, fill=bg + (alpha,))
    if accent: d.rounded_rectangle([0, 0, 22, H_ - 1], radius=22, fill=accent); d.rectangle([12, 0, 22, H_ - 1], fill=bg + (alpha,))
    y = pad - 6
    for text, f, col, lh, _ in lines:
        d.text((pad + ab, y), text, font=f, fill=col); y += lh + gap
    return shadowed(im)

CHIPS = set()   # ids of headline chips: only one may be on screen at a time
def title(text, sub=None, accent=RED):
    rows = [(text, XB, 54, INK)] + ([(sub, SB, 32, GREY)] if sub else [])
    im = panel(rows, accent=accent); CHIPS.add(id(im)); return im

def bignum(num, label, col=RED, sub=None, size=110):
    rows = [(num, XB, size, col), (label, XB, 38, INK)] + ([(sub, SB, 30, GREY)] if sub else [])
    return panel(rows, accent=col)

# animated sprites (callables of t)
def counter(a, target, label, col=RED, sub=None, d=1.3, fmt='{:,}', step=1, start=0):
    cache = {}
    def f(t):
        v = int(round((start + (target - start) * ss((t - a) / d)) / step)) * step
        if v not in cache: cache[v] = bignum(fmt.format(v), label, col, sub)
        return cache[v]
    return f

def pie(a, label, sub):
    def f(t):
        k = ss((t - a) / 1.0); s = 210
        ww = 282 + int(max(F(XB, 64).getlength(label), F(XB, 34).getlength(sub[0]), F(SB, 30).getlength(sub[1]))) + 40
        im = Image.new('RGBA', (ww, 280), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, ww - 1, 279], radius=22, fill=WHITE + (244,))
        d.ellipse([34, 35, 34 + s, 35 + s], fill=LIGHT)
        if k > 0: d.pieslice([34, 35, 34 + s, 35 + s], -90, -90 + 270 * k, fill=RED)
        for q in range(4):
            ang = math.radians(-90 + 90 * q); d.line([34 + s / 2, 35 + s / 2, 34 + s / 2 + math.cos(ang) * s / 2, 35 + s / 2 + math.sin(ang) * s / 2], fill=WHITE, width=5)
        d.text((280, 62), label, font=F(XB, 64), fill=RED); d.text((282, 148), sub[0], font=F(XB, 34), fill=INK); d.text((282, 194), sub[1], font=F(SB, 30), fill=GREY)
        return shadowed(im)
    return f

def funnel_icon(s, col):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(6):
        y = s * (0.06 + k * 0.155); hw = s * (0.44 - k * 0.068)
        d.rounded_rectangle([s / 2 - hw + k * s * 0.02, y, s / 2 + hw + k * s * 0.02, y + s * 0.11], radius=max(2, int(s * 0.05)), fill=col)
    return im

def per_day(a):
    def f(t):
        im = Image.new('RGBA', (600, 250), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, 599, 249], radius=22, fill=WHITE + (244,))
        d.text((34, 26), 'MORE THAN 3 A DAY', font=F(XB, 44), fill=INK)
        for k in range(3):
            g = ss((t - a - k * 0.3) / 0.3)
            if g > 0: im.alpha_composite(funnel_icon(int(110 * (0.7 + 0.3 * g)), RED), (40 + k * 140, 105 + int(20 * (1 - g))))
        if t > a + 1.0: d.text((470, 120), '+', font=F(XB, 90), fill=RED)
        return shadowed(im)
    return f

def clock(a, b, h0, h1, label, sub=None, col=NAVY):
    """analogue clock whose hands run from h0 to h1 (hours, decimal) between t=a and t=b, swept area shaded"""
    def f(t):
        k = ss((t - a) / max(0.01, b - a)); hh = h0 + (h1 - h0) * k
        S = 220; txt = label(hh) if callable(label) else label; st = (sub(hh) if callable(sub) else sub) if sub else ''
        ww = S + 60 + int(max(F(XB, 52).getlength(label(13.0) if callable(label) else txt) + 20, F(SB, 30).getlength(st))) + 40
        im = Image.new('RGBA', (ww, S + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=22, fill=WHITE + (244,))
        cx, cy, r = 30 + S / 2, 30 + S / 2, S / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=LIGHT, outline=INK, width=6)
        a0 = (h0 % 12) * 30 - 90; a1 = (hh % 12) * 30 - 90 + (360 if hh - h0 >= 12 else 0)
        if hh > h0: d.pieslice([cx - r + 8, cy - r + 8, cx + r - 8, cy + r - 8], a0, a0 + (hh - h0) * 30, fill=(250, 200, 190))
        for q in range(12):
            an = math.radians(q * 30 - 90); d.line([cx + math.cos(an) * r * 0.82, cy + math.sin(an) * r * 0.82, cx + math.cos(an) * r * 0.94, cy + math.sin(an) * r * 0.94], fill=INK, width=4)
        ah = math.radians((hh % 12) * 30 - 90); am = math.radians((hh % 1) * 360 - 90)
        d.line([cx, cy, cx + math.cos(ah) * r * 0.5, cy + math.sin(ah) * r * 0.5], fill=INK, width=10)
        d.line([cx, cy, cx + math.cos(am) * r * 0.78, cy + math.sin(am) * r * 0.78], fill=RED, width=6)
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=INK)
        hr = int(hh) % 24; mn = int(round((hh % 1) * 60)) % 60
        txt = label(hh) if callable(label) else label
        d.text((S + 60, 52), txt, font=F(XB, 52), fill=col)
        if sub: d.text((S + 62, 128), sub(hh) if callable(sub) else sub, font=F(SB, 30), fill=GREY)
        return shadowed(im)
    return f
def hm(hh):
    h = int(hh) % 24; m = int(round((hh % 1) * 60))
    if m == 60: h, m = (h + 1) % 24, 0
    return f"{(h - 1) % 12 + 1}:{m:02d} {'AM' if h < 12 else 'PM'}"

def bars(head, rows, vmax, w=760, sub=None, unit=''):
    """horizontal bars that grow when each row's time comes: rows = [(label, value, colour, t_start, value_text)]"""
    def f(t):
        rh = 74; top = 108 if sub else 84
        im = Image.new('RGBA', (w, top + rh * len(rows) + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=22, fill=WHITE + (244,))
        d.text((32, 22), head, font=F(XB, 38), fill=INK)
        if sub: d.text((33, 70), sub, font=F(SB, 26), fill=GREY)
        lw = max(int(F(XB, 30).getlength(r[0])) for r in rows) + 52
        vw = max(int(F(XB, 36).getlength(r[4])) for r in rows) + 40
        for k, (lab, val, col, ts, vt) in enumerate(rows):
            y = top + k * rh
            g = ss((t - ts) / 0.7)
            d.text((32, y + 16), lab, font=F(XB, 30), fill=INK if g > 0 else (200, 204, 212))
            if g <= 0: continue
            L = int((w - lw - vw - 20) * val / vmax * g)
            d.rounded_rectangle([lw, y + 10, lw + max(L, 24), y + rh - 16], radius=14, fill=col)
            d.text((lw + max(L, 24) + 16, y + 12), vt, font=F(XB, 36), fill=col)
        return shadowed(im)
    return f

def checklist(head, items):
    """items = [(text, colour, t_start)] - ticks appear when the voice names each one"""
    def f(t):
        rh = 66; im = Image.new('RGBA', (760, 96 + rh * len(items)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=22, fill=WHITE + (244,))
        d.text((32, 24), head, font=F(XB, 38), fill=INK)
        for k, (tx, col, ts) in enumerate(items):
            y = 92 + k * rh; g = ss((t - ts) / 0.35)
            d.rounded_rectangle([32, y + 4, 74, y + 46], radius=10, outline=col if g > 0 else (205, 208, 216), width=5)
            if g > 0:
                d.line([40, y + 26, 51, y + 38, 68, y + 12], fill=col, width=7, joint='curve')
                d.text((96, y + 4), tx, font=F(XB, 32), fill=INK)
            else: d.text((96, y + 4), tx, font=F(XB, 32), fill=(215, 218, 225))
        return shadowed(im)
    return f

def dotgrid(a, head, sub, n=1000, cols=50, hi=1, col_hi=RED):
    """1,000 dots, one red: 1 in 1,000"""
    def f(t):
        r = 6; gap = 15; rows_ = n // cols
        im = Image.new('RGBA', (cols * gap + 64, rows_ * gap + 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=22, fill=WHITE + (244,))
        d.text((32, 22), head, font=F(XB, 40), fill=INK); d.text((33, 76), sub, font=F(SB, 26), fill=GREY)
        shown = int(n * ss((t - a) / 1.2))
        for k in range(shown):
            x = 32 + (k % cols) * gap; y = 124 + (k // cols) * gap
            d.ellipse([x, y, x + r * 1.6, y + r * 1.6], fill=(185, 192, 205))
        if t > a + 1.3:
            k = n // 2 + cols // 2; x = 32 + (k % cols) * gap; y = 124 + (k // cols) * gap; g = ss((t - a - 1.3) / 0.4)
            rr = 6 + 14 * (1 - g) + 3; d.ellipse([x + 5 - rr, y + 5 - rr, x + 5 + rr, y + 5 + rr], fill=col_hi)
        return shadowed(im)
    return f

def icons_row(a, head, n=20, hi=1):
    def f(t):
        s = 62; im = Image.new('RGBA', (n * (s - 22) + 90, s + 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=22, fill=WHITE + (244,))
        d.text((32, 22), head, font=F(XB, 38), fill=INK)
        for k in range(n):
            g = ss((t - a - k * 0.04) / 0.25)
            if g <= 0: continue
            col = BLUE if k < n - hi else ORANGE
            im.alpha_composite(funnel_icon(s, col), (24 + k * (s - 22), 84))
        return shadowed(im)
    return f

def ef_chart(ts):
    """EF scale ladder: EF0..EF5 bars by the lower wind speed, with highway comparison; rows light up at ts[k]"""
    lo = [65, 86, 111, 136, 166, 200]; cols = [(120, 180, 90), (190, 200, 70), (240, 180, 40), (240, 120, 30), (220, 60, 40), (160, 30, 60)]
    def f(t):
        rh = 58; w_ = 760; im = Image.new('RGBA', (w_, 110 + rh * 6 + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, w_ - 1, im.height - 1], radius=22, fill=WHITE + (244,))
        d.text((32, 22), 'ENHANCED FUJITA SCALE', font=F(XB, 36), fill=INK); d.text((33, 68), 'wind speed where each level starts (3-second gust)', font=F(SB, 24), fill=GREY)
        hw = 150 + int(470 * 65 / 220)
        for k in range(6):
            y = 110 + (5 - k) * rh; on = t >= ts.get(k, 1e9); g = ss((t - ts.get(k, 1e9)) / 0.6) if on else 0
            d.text((32, y + 12), f'EF{k}', font=F(XB, 32), fill=INK)
            L = int(470 * lo[k] / 220 * (g if on else 1))
            d.rounded_rectangle([150, y + 8, 150 + L, y + rh - 10], radius=12, fill=cols[k] if on else (226, 229, 236))
            if on: d.text((160 + L, y + 10), f'{lo[k]}{"+" if k == 5 else ""} mph', font=F(XB, 30), fill=cols[k])
        if t >= ts.get('hw', 1e9):
            d.line([hw, 104, hw, im.height - 22], fill=NAVY, width=4)
            d.text((hw - 90, im.height - 4 - 36 + 4), '', font=F(SB, 22), fill=NAVY)
        return shadowed(im)
    return f

def state_dot(col):
    im = Image.new('RGBA', (30, 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.ellipse([2, 2, 27, 27], fill=col, outline=WHITE, width=4); return shadowed(im, 4, (0, 2), 90)

def dixie_legend():
    im = Image.new('RGBA', (560, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 559, 189], radius=22, fill=WHITE + (244,))
    d.text((30, 20), 'SHARE OF U.S. TORNADOES', font=F(XB, 32), fill=INK); d.text((31, 62), '1998-2016 compared with 1979-1997', font=F(SB, 24), fill=GREY)
    d.rounded_rectangle([30, 112, 74, 150], radius=8, fill=(60, 110, 230)); d.text((88, 112), 'FEWER', font=F(XB, 30), fill=(60, 110, 230))
    d.rounded_rectangle([270, 112, 314, 150], radius=8, fill=(225, 50, 40)); d.text((328, 112), 'MORE', font=F(XB, 30), fill=(225, 50, 40))
    return shadowed(im)

AP = json.load(open(os.path.join(ASSETS, 'apr2011.json')))
AP_H = sorted((int(r[4][:2]) + int(r[4][3:5]) / 60) if ':' in r[4] else 12 for r in AP)
def outbreak(a, b, hide0=False):
    def f(t):
        hh = 24 * ss((t - a) / (b - a)); n = sum(1 for x in AP_H if x <= hh); n = int(round(n * 209 / len(AP_H)))
        im = Image.new('RGBA', (600, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, 599, 299], radius=22, fill=WHITE + (244,))
        d.text((32, 22), 'APRIL 27, 2011', font=F(XB, 38), fill=INK)
        if n > 0 or not hide0:   # hide0 (Short B): date and clock only until the first tornado, never '0 TORNADOES'
            d.text((32, 80), f'{n}', font=F(XB, 110), fill=RED); d.text((36 + F(XB, 110).getlength(f'{n}') + 10, 128), 'TORNADOES', font=F(XB, 36), fill=INK)
        hr = min(23, int(hh)); mn = int((hh % 1) * 60) if hh < 24 else 59
        d.text((32, 226), f'time of day  {hr:02d}:{mn:02d}', font=F(SB, 30), fill=GREY)
        bx = 32 + int(F(SB, 30).getlength('time of day  00:00')) + 22   # the bar starts clear of the clock text
        d.rounded_rectangle([bx, 236, 568, 256], radius=10, fill=LIGHT); d.rounded_rectangle([bx, 236, bx + int((568 - bx) * hh / 24), 256], radius=10, fill=RED)
        return shadowed(im)
    return f

def quote_card(lines, attrib):
    rows = [(l, BD, 40, INK) for l in lines] + [(attrib, SB, 28, GREY)]
    return panel(rows, accent=NAVY)

def end_prompt():
    return panel([('HAVE YOU SEEN ONE WHERE YOU LIVE?', XB, 44, INK), ('Tell me your country in the comments', SB, 32, GREY)], accent=TEAL)

# ---------------------------------------------------------------- schedule
E = []
def add(a, b, spr, where, dx=0, dy=0, fade_in=0.35):
    """where: anchor name (centre on the anchor), (x, y) centre, or ('tl', x, y) top-left / ('tr', x, y) top-right"""
    E.append(dict(t0=a, t1=b, spr=spr, where=where, dx=dx, dy=dy, fi=fade_in, chip=id(spr) in CHIPS))   # decided now: sprite ids can be reused later
def side_tag(a, b, spr, nm, side, gap=56, dy=0, dx=0):
    """a label beside its anchor (side 'l' / 'r': near edge `gap` px from the dot; 'u' / 'd': above / below), with a short leader to the dot"""
    bb = spr.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox(); bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    ox = {'l': -(gap + bw / 2), 'r': gap + bw / 2}.get(side, 0) + dx
    oy = {'u': -(gap + bh / 2), 'd': gap + bh / 2}.get(side, 0) + dy
    add(a, b, spr, nm, dx=ox, dy=oy); E[-1]['lead'] = nm
def draw_leaders(d, fi, P_):
    for e, sp, px, py, al, b in P_:
        if not e.get('lead'): continue
        x, y, v = anchor_xy(e['lead'], fi)
        if not v: continue
        x0, y0, x1, y1 = px + b[0], py + b[1], px + b[2], py + b[3]
        qx, qy = min(max(x, x0 + 6), x1 - 6), min(max(y, y0 + 6), y1 - 6)
        L_ = math.hypot(qx - x, qy - y)
        if L_ < 20: continue
        sx, sy = x + (qx - x) * 15 / L_, y + (qy - y) * 15 / L_
        d.line([(sx, sy), (qx, qy)], fill=(10, 14, 30, int(110 * al)), width=8)
        d.line([(sx, sy), (qx, qy)], fill=(255, 255, 255, int(255 * al)), width=4)

KEEP = []   # (t0, t1, corner anchors): areas no label may touch (e.g. a document's text)
LINES = []
def line(a, b, names, col, wd=8, dash=False, closed=False, grow=0.8, fill=None):
    LINES.append(dict(t0=a, t1=b, names=names, col=col, w=wd, dash=dash, closed=closed, grow=grow, fill=fill))
TL = ('tl', 70, 60); TR = ('tr', W - 70, 60); ML = ('tl', 70, 250); MR = ('tr', W - 70, 250)

def build_long():
    # hook
    a = w('Every year', '1,200'); add(a - 0.2, nxt('Every year'), counter(a, 1200, 'TORNADOES A YEAR', RED, 'in the United States'), TL)
    add(a, nxt('Every year'), tag('UNITED STATES', RED), 'us', dy=-70)
    a = w("That's about 3", '3'); add(a - 0.1, nxt("That's about 3"), pie(a, '3 OF 4', ("OF EARTH'S REPORTED", 'tornadoes happen in the U.S.')), TL)
    a = w("That's more than three", 'three'); add(a - 0.1, nxt("That's more than three"), per_day(a), TL)
    add(t0('So why does it'), nxt('So why does it'), title('WHY THE U.S.?', 'almost all of the world\u2019s tornadoes'), TL)
    a = w('In 1925, a single', 'three'); add(t0('In 1925, a single'), nxt('It crossed three'), clock(a, a + 3.0, 13 + 1 / 60, 16.5, '3\u00bd HOURS', 'on the ground, 1925'), TL)
    add(w('It crossed three', 'three'), nxt('It crossed three'), tag('MISSOURI \u2192 ILLINOIS \u2192 INDIANA', NAVY, size=30), 'trimid', dy=-70)
    add(w('It crossed three', 'record'), nxt('It crossed three'), tag('STILL THE RECORD', RED, size=34), 'trimid', dy=70)
    a = w('In the next few', 'ingredients'); b = w('In the next few', 'how') - 0.1; c = w('In the next few', 'and', 0) - 0.1
    add(a - 0.2, b, title('THE INGREDIENTS', 'what America\u2019s land puts together', ORANGE), TL)
    add(b, c, title('MEASURING THE WIND', 'from the damage it leaves', BLUE), TL)
    add(c, nxt('In the next few'), title('THE DEADLIEST TORNADO', 'on record', RED), TL)
    add(t0("It wasn't in America"), nxt("It wasn't in America"), tag('NOT IN AMERICA', RED, size=40), 'bangla', dy=-80)
    add(w("And here's the strangest", 'count'), nxt("And here's the strangest"), title('PER PATCH OF LAND', 'the U.S. isn\u2019t number one', PURPLE), TL)
    add(w("And here's the strangest", 'count') + 0.4, nxt("And here's the strangest"), tag('?', PURPLE, size=44), 'eng', dy=-60)
    # setup
    add(w('A tornado is a spinning', 'spinning'), nxt('A tornado is a spinning'), title('TORNADO', 'a spinning column of air, cloud to ground', NAVY), TL)
    add(w('A tornado is a spinning', 'thunderstorm'), nxt('A tornado is a spinning'), tag('THUNDERSTORM', NAVY, size=30), 'd_cloud', dy=-40)
    add(w('A tornado is a spinning', 'ground'), nxt('A tornado is a spinning'), tag('GROUND', GREEN, size=30), 'd_ground', dy=30)
    a = w('The average one', 'five'); add(a - 0.1, nxt('The average one'), clock(a, a + 1.0, 12.0, 12 + 5 / 60, '~5 MINUTES', 'an average tornado'), TL)
    a = w('But the fastest winds', '302')
    add(a - 0.1, nxt("That's about five times"), bars('FASTEST WIND EVER MEASURED', [('TORNADO', 302, RED, a, '302 mph'), ('HIGHWAY', 60, NAVY, w("That's about five times", 'car'), 'about 60 mph')], 302,
                                                   sub='in a tornado, compared with a car'), TL)
    add(w("That's about five times", 'five'), nxt("That's about five times"), tag('ABOUT 5\u00d7 FASTER', RED, size=40), ('c', W - 380, 200))
    T = lambda wd, n=0: w('Warm, wet air near', wd, n)
    add(w('To build a big one', 'few') - 0.2, nxt('And winds that change'),
        checklist('A BIG TORNADO NEEDS', [('WARM, WET AIR NEAR THE GROUND', ORANGE, T('warm')), ('DRY AIR ABOVE IT', TAN, T('dry')),
                                          ('A PUSH UPWARD', GREEN, T('something')), ('WINDS THAT CHANGE WITH HEIGHT', BLUE, w('And winds that change', 'winds'))]), TL)
    add(w('Plenty of places', 'very'), nxt('Plenty of places'), title('ALL OF THEM, AGAIN AND AGAIN', 'in the same place', NAVY), TL)
    add(t0('America does, because'), nxt('America does, because'), title('THE SHAPE OF THE LAND', 'why America gets them', GREEN), TL)
    # recipe
    add(w('Start in the south', 'gulf'), nxt('Start in the south'), tag('GULF OF MEXICO', BLUE, size=38), 'gulf', dy=30)
    add(w('Start in the south', 'huge'), nxt('Start in the south'), tag('WARM SEA', ORANGE, size=32), 'gulf', dy=100)
    add(w('Winds carry its damp', 'damp'), nxt('Winds carry its damp'), tag('DAMP AIR FLOWS NORTH', ORANGE, size=34), 'low', dy=-60)
    add(w('Now look west', 'rocky'), nxt('a wall of rock'), tag('ROCKY MOUNTAINS', (110, 85, 60), size=36), 'rockies', dy=-50)
    line(w('Now look west', '3,000') - 0.2, nxt('a wall of rock'), [f'rk{i}' for i in range(9)], WHITE, 9, grow=1.0)
    add(w('Now look west', '3,000'), nxt('a wall of rock'), tag('ABOUT 3,000 MILES', RED, size=36), 'rk4', dx=230)
    add(w('a wall of rock', 'canada'), nxt('a wall of rock'), tag('CANADA', NAVY, size=30), 'canada_r', dy=-40)
    add(w('a wall of rock', 'new'), nxt('a wall of rock'), tag('NEW MEXICO', NAVY, size=30), 'newmex', dy=40)
    add(w('Air from the Pacific', 'pacific'), nxt('Air from the Pacific'), tag('PACIFIC AIR', BLUE, size=34), 'pac', dy=-60)
    add(w('Air from the Pacific', 'climbs'), nxt('Air from the Pacific'), tag('CLIMBS OVER', NAVY, size=30), 'crest', dy=-60)
    add(w('Air from the Pacific', 'warm'), nxt('Air from the Pacific'), tag('COMES DOWN WARM AND DRY', TAN, size=32), 'dry', dy=-50)
    add(w('That dry air slides', 'dry'), nxt('Heat builds underneath'), tag('DRY AIR ON TOP', TAN, size=34), 'd_lid', dy=-70)
    add(w('That dry air slides', 'damp'), nxt('Heat builds underneath'), tag('DAMP AIR BELOW', ORANGE, size=34), 'd_low', dy=40)
    add(w('That dry air slides', 'lid'), nxt('That dry air slides'), title('LIKE A LID ON A POT', 'heat and moisture are trapped below', TAN), TL)
    add(w('Heat builds underneath', 'breaks'), nxt('Heat builds underneath'), title('THE LID BREAKS', 'storms shoot upward', RED), TL)
    add(w('High above, the jet', 'jet'), nxt('High above, the jet'), tag('JET STREAM: FAST, FROM THE WEST', BLUE, size=32), 'jet', dy=-60)
    add(w('High above, the jet', 'south'), nxt('High above, the jet'), tag('NEAR THE GROUND: FROM THE SOUTH', ORANGE, size=32), 'low', dy=50)
    add(w('That change in wind', 'roll'), w('That change in wind', 'a', 1) + 0.4, tag('THE AIR ROLLS', NAVY, size=34), 'd_tube', dy=-80)
    add(w('That change in wind', 'updraft'), nxt('That change in wind'), tag('UPDRAFT TIPS IT UPRIGHT', GREEN, size=32), 'd_lift', dy=-60)
    add(w('That change in wind', 'storm', 0), nxt('That change in wind'), title('THE STORM STARTS TO SPIN', 'this spinning storm can make tornadoes', RED), TL)
    add(w('And in the middle', 'great'), nxt('So they meet head on'), tag('GREAT PLAINS', GREEN, size=38), 'plains', dy=-70)
    line(w('And in the middle', 'great'), nxt('So they meet head on'), [f'pl{i}' for i in range(9)], GOLD, 6, dash=True, closed=True, grow=1.0, fill=(236, 176, 40, 40))
    add(w('And in the middle', 'no'), nxt('And in the middle'), title('NO EAST-WEST MOUNTAINS', 'nothing keeps the airs apart', NAVY), TL)
    add(t0('So they meet head on'), w('So they meet head on', 'but'), title('THEY MEET HEAD ON', None, RED), TL)
    add(w('So they meet head on', 'but'), nxt('So they meet head on'), title('THE RIGHT SEASON', 'the last ingredient', GOLD), TL)
    # spring
    add(t0('In winter, cold'), nxt('In winter, cold'), title('WINTER', 'cold, dry air over most of the country', BLUE), TL)
    add(w('In winter, cold', 'gulf'), nxt('In winter, cold'), tag('WARM AND WET', ORANGE, size=30), 'gcoast', dy=40)
    add(t0('In spring, the warm'), nxt('In spring, the warm'), title('SPRING', 'warm air pushes north, the jet stream follows', ORANGE), TL)
    add(t0('So tornado season'), nxt('So tornado season'), title('TORNADO SEASON MOVES NORTH', None, RED), TL)
    add(w('On the Gulf Coast', 'gulf'), nxt('On the Gulf Coast'), tag('GULF COAST: EARLY SPRING', ORANGE, size=30), 'gcoast', dy=30)
    add(w('On the Gulf Coast', 'southern'), nxt('On the Gulf Coast'), tag('SOUTHERN PLAINS: MAY - EARLY JUNE', RED, size=30), 'splains', dy=0)
    add(w('On the Gulf Coast', 'northern'), nxt('On the Gulf Coast'), tag('NORTHERN PLAINS: JUNE - JULY', PURPLE, size=30), 'nplains', dy=0)
    add(w('And one spring day', 'one', 1), nxt('And one spring day'), title('ABOUT 100 YEARS AGO', 'everything lined up', NAVY), TL)
    # tri-state
    add(t0('On March 18, 1925'), nxt('On March 18, 1925'), title('MARCH 18, 1925', 'touchdown in Missouri', RED), TL)
    add(w('On March 18, 1925', 'one'), nxt('On March 18, 1925'), tag('1:01 PM', RED, size=34), 'ellington', dy=-55)
    a = t0('For three and a half'); add(a, nxt('For three and a half'), clock(a + 0.3, t1('For three and a half') - 0.5, 13 + 1 / 60, 16.5, hm, lambda hh: 'still on the ground'), TL)
    for nm, tx, wd in (('mo', 'MISSOURI', None), ('il', 'ILLINOIS', 'illinois'), ('in', 'INDIANA', 'indiana')):
        add(w('For three and a half', wd) if wd else a, nxt('For three and a half'), tag(tx, NAVY, size=28), nm, dy=-50)
    add(w('For three and a half', 'mile'), nxt('For three and a half'), tag('ABOUT A MILE A MINUTE', RED, size=32), 'petersburg', dy=60)
    add(t0('Its path ran'), nxt('Its path ran'), bignum('219 MILES', 'ONE PATH', RED, 'Missouri to Indiana, 1925', 96), TL)
    add(w("That's roughly the drive", 'new'), nxt('That is still the record'), tag('NEW YORK CITY', NAVY, size=30), 'nyc', dy=-45)
    add(w("That's roughly the drive", 'washington'), nxt('That is still the record'), tag('WASHINGTON, D.C.', NAVY, size=30), 'dc', dy=45)
    add(w("That's roughly the drive", 'drive'), nxt("That's roughly the drive"), title('219 MILES \u2248 NEW YORK TO D.C.', 'one tornado, at highway speed, non-stop', RED), TL)
    add(t0('That is still the record'), nxt('That is still the record'), title('STILL THE RECORD', 'longest path of any single tornado', RED), TL)
    a = w('695 people', '695'); add(a - 0.1, nxt('It remains the deadliest'), counter(a, 695, 'LIVES LOST', RED, 'deadliest tornado in U.S. history', d=1.2), TL)
    add(w('And there was no warning', 'no'), w('And there was no warning', 'back') - 0.1, title('NO WARNING', None, RED), TL)
    add(w('And there was no warning', '1887'), nxt('He feared'), title('1887: TORNADO FORECASTS ENDED', 'by the head of the weather service', NAVY), TL)
    add(w('He feared', 'feared'), nxt('He feared'), tag('FEAR: A FORECAST COULD DO MORE HARM', NAVY, size=32), ('c', W / 2, 860 - 40))
    add(t0('First, how do you'), nxt('First, how do you'), title('HOW DO YOU MEASURE IT?', None, BLUE), TL)
    # EF scale
    add(w('Tornadoes destroy the', 'instruments'), w('Tornadoes destroy the', 'so') - 0.1, tag('INSTRUMENTS GET DESTROYED', RED, size=32), 'e_mast', dy=-90)
    add(w('Tornadoes destroy the', 'so'), nxt('Tornadoes destroy the'), title('MEASURE THE DAMAGE', 'what the tornado leaves behind', BLUE), TL)
    add(w('The Enhanced Fujita', 'damage'), nxt('The Enhanced Fujita'), title('28 KINDS OF DAMAGE', 'homes, schools, trees, towers \u2192 wind speed', BLUE), TL)
    tsE = {0: w('EF0 starts', '65'), 3: w('EF3 starts', '136'), 5: w('And EF5 means', '200'), 'hw': w('about highway speed', 'highway')}
    for k in (1, 2): tsE[k] = tsE[3] - 0.5 + 0.2 * k
    tsE[4] = tsE[5] - 0.3
    add(t0('EF0 starts') - 0.1, nxt('more than three times'), ef_chart(tsE), TR)
    add(w('about highway speed', 'highway'), nxt('about highway speed'), tag('EF0 \u2248 HIGHWAY SPEED', (90, 150, 60), size=34), ('c', 560, 830))
    add(w('about twice that', 'twice'), nxt('about twice that'), tag('EF3 \u2248 2\u00d7 HIGHWAY SPEED', ORANGE, size=34), ('c', 560, 830))
    add(w('more than three times', 'more'), nxt('more than three times'), tag('EF5: MORE THAN 3\u00d7 HIGHWAY SPEED', (160, 30, 60), size=34), ('c', 560, 830))
    add(w('more than three times', 'nearly'), nxt('more than three times'), tag('NEARLY COMPLETE DESTRUCTION', NAVY, size=30), ('c', 560, 740))
    add(w('A real example', 'may'), nxt('The damage was so'), title('MOORE, OKLAHOMA', 'May 20, 2013  \u00b7  about 40 minutes', RED), TL)
    add(w('A real example', 'moore'), nxt('The damage was so'), tag('MOORE', RED, size=32), 'moore', dy=-50)
    add(w('The damage was so', 'ef5'), nxt('The damage was so'), tag('RATED EF5', (160, 30, 60), size=40), ('c', W / 2, 800))
    a = w('Storms like that are rare', '1'); add(a - 0.2, nxt('Storms like that are rare'), dotgrid(a, '1 IN 1,000 REACHES EF5', 'each dot = one U.S. tornado'), TL)
    a = w('About 19 out of 20', '19'); add(a - 0.1, nxt('About 19 out of 20'), icons_row(a, '19 OUT OF 20 ARE WEAKER THAN EF3'), TL)
    add(w('So the giants are', 'but'), nxt('So the giants are'), title('THE MOST TORNADOES?', 'does America really get the most?', PURPLE), TL)
    # England
    add(w("Here's the twist", 'count'), nxt("Here's the twist"), title('PER AREA, ENGLAND BEATS AMERICA', 'tornadoes per patch of land', PURPLE), TL)
    add(w("Here's the twist", 'england'), nxt('In the United States, about 1.3'), tag('ENGLAND', RED, size=34), 'eng', dy=-70)
    line(w('Picture a square', 'square'), nxt('In the United States, about 1.3'), ['sq0', 'sq1', 'sq2', 'sq3'], WHITE, 7, closed=True, grow=0.8)
    add(w('Picture a square', '100'), nxt('Picture a square'), tag('100 KM \u00d7 100 KM  (about 62 miles a side)', NAVY, size=30), 'sq1', dy=50)
    a = w('Between 1980 and 2012', '2.2')
    add(w('Between 1980 and 2012', 'between'), nxt('In the United States, about 1.3'),
        bars('TORNADOES A YEAR', [('ENGLAND', 2.2, RED, a, '2.2'), ('U.S.', 1.3, NAVY, w('In the United States, about 1.3', '1.3'), '1.3')], 2.2,
             sub='per 100 km \u00d7 100 km square, 1980-2012', w=700), TL)
    add(t0('So why do we never'), nxt('So why do we never'), title('SO WHY DON\u2019T WE HEAR ABOUT THEM?', None, PURPLE), TL)
    add(w('Most English tornadoes', '20'), nxt('Most English tornadoes'), title('20-100 METRES WIDE', 'no wider than a football pitch is long', RED), TL)
    add(w('Most English tornadoes', 'football'), nxt('Most English tornadoes'), tag('FOOTBALL PITCH', GREEN, size=30), 'd_pitch', dy=50)
    add(w('Most English tornadoes', 'few'), nxt('Most English tornadoes'), tag('GONE IN MINUTES', NAVY, size=34), ('tr', W - 70, 250))
    add(t0('Small, weak, and gone'), w('Small, weak, and gone', 'even') - 0.1, title('SMALL, WEAK, AND GONE FAST', None, NAVY), TL)
    b = w('Small, weak, and gone', 'america') - 0.1
    add(w('Small, weak, and gone', 'birmingham'), b, title('BIRMINGHAM, 2005', 'England\u2019s costliest tornado', RED), TL)
    add(w('Small, weak, and gone', '7'), b, tag('ABOUT 7 MILES', NAVY, size=32), 'bham', dy=-60)
    add(w('Small, weak, and gone', '40'), b, bignum('\u00a340 MILLION', 'OF DAMAGE', RED, None, 80), TR)
    add(b, nxt('Small, weak, and gone'), title('AMERICA MAKES THE GIANTS', None, RED), TL)
    add(w('And the rest of Europe', 'alps'), w('They stand between', 'warm') - 0.1, tag('THE ALPS RUN EAST-WEST', (110, 85, 60), size=34), 'alps', dy=-60)
    add(w('They stand between', 'warm'), nxt('They stand between'), tag('WARM, WET AIR: MEDITERRANEAN', ORANGE, size=30), 'med', dy=40)
    add(w('They stand between', 'cold'), nxt('They stand between'), tag('COLD AIR FROM THE NORTH', BLUE, size=30), 'north', dy=-40)
    add(w('They stand between', 'rarely'), nxt('They stand between'), title('THE TWO RARELY MEET', 'the mountains keep them apart', NAVY), TL)
    add(w('Which country comes', 'canada'), nxt('Most Canadian tornadoes'), title('NO. 2 FOR TOTAL TORNADOES: CANADA', None, RED), TL)
    for nm, tx in (('prairies', 'PRAIRIES'), ('ontario', 'ONTARIO'), ('quebec', 'QUEBEC')):
        add(w('Most Canadian tornadoes', tx.lower()), nxt('Most Canadian tornadoes'), tag(tx, RED, size=30), nm, dy=45 if nm == 'ontario' else -45)
    add(w('Most Canadian tornadoes', 'summer'), nxt('Most Canadian tornadoes'), tag('MOSTLY IN SUMMER', NAVY, size=30), ('c', W / 2, 820))
    add(w('But the deadliest tornado on record', 'deadliest'), nxt('But the deadliest tornado on record'), title('THE DEADLIEST TORNADO ON RECORD', 'not in North America', RED), TL)
    # Bangladesh
    add(t0('On April 26, 1989'), nxt('On April 26, 1989'), title('APRIL 26, 1989', 'Manikganj district, Bangladesh', RED), TL)
    add(w('On April 26, 1989', 'manikganj'), nxt('About 80,000'), tag('MANIKGANJ', RED, size=32), 'manik', dy=-55)
    a = w('The World Meteorological', '1,300'); add(a - 0.1, nxt('The World Meteorological'), counter(a, 1300, 'DEATHS', RED, 'World Meteorological Organization', d=1.2, fmt='ABOUT {:,}', step=50), TL)
    a = w('About 80,000', '80,000'); add(a - 0.1, nxt('About 80,000'), counter(a, 80000, 'PEOPLE LEFT WITHOUT HOMES', NAVY, None, d=1.2, fmt='ABOUT {:,}', step=1000), TL)
    add(t0('And the recipe was'), nxt('And the recipe was'), title('THE SAME RECIPE', None, ORANGE), TL)
    add(w('Warm, wet air from the Bay', 'bay'), nxt('Warm, wet air from the Bay'), tag('WARM, WET AIR: BAY OF BENGAL', ORANGE, size=30), 'bay', dy=40)
    add(w('Warm, wet air from the Bay', 'hot'), nxt('Warm, wet air from the Bay'), tag('HOT, DRY AIR: INLAND INDIA', TAN, size=30), 'india', dy=-40)
    add(w('Warm, wet air from the Bay', 'strong'), nxt('Warm, wet air from the Bay'), tag('STRONG WINDS HIGHER UP', BLUE, size=30), 'aloft', dy=-40)
    add(w("Bangladesh's tornado", 'april'), nxt("Bangladesh's tornado"), title('PEAK SEASON: APRIL', 'just before the monsoon', ORANGE), TL)
    add(w('Meanwhile, back in America', 'moving'), nxt('Meanwhile, back in America'), title('THE RECIPE IS MOVING', None, PURPLE), TL)
    # Dixie
    add(w('In 2018, two scientists', '40'), nxt('In 2018, two scientists'), title('ALMOST 40 YEARS OF RECORDS', '1979-2017, U.S. tornado reports', NAVY), TL)
    add(t0('Tornadoes fell in parts'), nxt('And they rose'), dixie_legend(), TL)
    # a dot on each state, its name right beside it with a short leader (Plains names to the west, Mid-South names around their dots)
    for nm, tx, sd, ddy in (('tx', 'TEXAS', 'l', 40), ('ok', 'OKLAHOMA', 'l', 0), ('co', 'COLORADO', 'l', -10)):
        a = w('Tornadoes fell in parts', tx.lower()); add(a, t0('And they rose'), state_dot((60, 110, 230)), nm)
        side_tag(a, t0('And they rose'), tag('\u2193 ' + tx, (60, 110, 230), size=32), nm, sd, dy=ddy)
    for nm, tx, sd, ddx, ddy in (('ms', 'MISSISSIPPI', 'd', -110, 30), ('al', 'ALABAMA', 'r', 0, 45), ('ar', 'ARKANSAS', 'u', -110, -10), ('tn', 'TENNESSEE', 'r', 0, -35)):
        a = w('And they rose', tx.lower()); add(a, nxt('And they rose'), state_dot((225, 50, 40)), nm)
        side_tag(a, nxt('And they rose'), tag('\u2191 ' + tx, (225, 50, 40), size=32), nm, sd, dx=ddx, dy=ddy)
    add(w('This southern hot spot', 'dixie'), nxt('This southern hot spot'), title('DIXIE ALLEY', 'the southern hot spot', RED), TL)
    add(w('This southern hot spot', 'dixie'), nxt('This southern hot spot'), tag('DIXIE ALLEY', RED, size=40), 'dixie')
    add(w('The Great Plains are still', 'great'), nxt('The Great Plains are still'), tag('GREAT PLAINS: STILL NO. 1', GREEN, size=32), 'gplains', dx=-60, dy=-45)   # over Kansas / Nebraska, west of the Mid-South
    a = w('The Great Plains are still', 'southeast'); add(a, nxt('The Great Plains are still'), state_dot((225, 50, 40)), 'se2011')   # dot in north Alabama, pill below it along the Gulf coast
    side_tag(a, nxt('The Great Plains are still'), tag('SOUTHEAST: CLOSING THE GAP', RED, size=32), 'se2011', 'd', dx=60)
    add(t0('And tornadoes there are harder'), nxt('They often come at night'), title('HARDER TO SEE', None, NAVY), TL)
    for k, (wd, tx) in enumerate((('night', 'AT NIGHT'), ('fast', 'FAST-MOVING STORMS'), ('rain', 'HIDDEN BY RAIN, HILLS AND TREES'))):
        add(w('They often come at night', wd), nxt('They often come at night'), tag(tx, NAVY, size=32), ('tr', W - 70, 250 + k * 80))
    a, b = w('On April 27, 2011', 'had') - 0.5, t1("That's almost nine every hour")
    add(t0('On April 27, 2011'), nxt("It's the biggest tornado"), outbreak(a, b, hide0=True), TL)   # date first; the count shows from the first tornado (never '0')
    add(w("That's almost nine every hour", 'nine'), nxt("That's almost nine every hour"), tag('ALMOST 9 EVERY HOUR, FOR 24 HOURS', RED, size=32), ('tr', W - 70, 70))
    add(t0("It's the biggest tornado"), nxt("It's the biggest tornado"), tag('BIGGEST OUTBREAK ON RECORD', RED, size=36), ('tr', W - 70, 70))
    add(t0('So how do you warn'), nxt('So how do you warn'), title('HOW DO YOU WARN PEOPLE?', 'about a storm you can\u2019t see', NAVY), TL)
    # warnings
    add(w('Remember the stop', 'decades'), nxt('Remember the stop'), title('NO FORECASTS FOR DECADES', 'until an air base in Oklahoma got hit', NAVY), TL)
    add(t0('On March 20, 1948'), nxt('On March 20, 1948'), title('MARCH 20, 1948', 'Tinker Air Force Base, Oklahoma', RED), TL)
    add(w('On March 20, 1948', 'dozens'), nxt('On March 20, 1948'), tag('DOZENS OF PLANES WRECKED', RED, size=32), 'm_base', dy=-70)
    add(t0('The commanding general'), nxt('The commanding general'), title('NEVER AGAIN WITHOUT A FORECAST', 'the base commander\u2019s order', NAVY), TL)
    add(w('Two officers', 'ernest'), nxt('Two officers'), title('FAWBUSH & MILLER', 'Air Force weather officers', BLUE), TL)
    add(w('Two officers', 'studied'), nxt('Two officers'), tag('STUDIED THE WEATHER BEFORE IT', NAVY, size=30), 'm_base', dy=90)
    KEEP.append((w('Two officers', 'studied') + 1.2, t0('Today, forecasters'), ['m_sq0', 'm_sq1', 'm_sq2', 'm_sq3']))   # the forecast sheet
    add(t0('Five days later'), nxt('Five days later'), title('5 DAYS LATER', 'the same pattern again', BLUE), TL)
    add(t0('That evening, a tornado hit'), nxt('No one was killed'), title('IT HAPPENED AGAIN', 'the same base, that evening', RED), TL)
    add(w('That evening, a tornado hit', '100'), nxt('That evening, a tornado hit'), tag('ABOUT 100 YARDS \u2248 A FOOTBALL FIELD', NAVY, size=30), 'm_base2', dy=120)
    add(t0('No one was killed'), nxt('No one was killed'), tag('NO ONE WAS KILLED', GREEN, size=44), ('c', W / 2, 800))
    add(t0('It was the first official'), nxt('It was the first official'), title('FIRST TORNADO FORECAST', 'official, March 25, 1948', GREEN), TL)
    add(w('Today, forecasters', 'seven'), nxt('Today, forecasters'), title('UP TO 7 DAYS AHEAD', 'risk of severe storms', ORANGE), TL)
    add(w('Doppler radar', 'spin'), nxt('Doppler radar'), tag('THE SPIN', RED, size=32), 'radar', dy=-70)
    add(w('Doppler radar', 'debris'), nxt('Doppler radar'), tag('DEBRIS IN THE AIR', NAVY, size=30), 'radar', dy=70)
    add(t0('Doppler radar'), nxt('Doppler radar'), title('DOPPLER RADAR', 'sees inside the storm, at night or in rain', BLUE), TL)
    rows = [('TODAY, AVERAGE', 13, BLUE, w('The average tornado warning', '13'), '13 min'), ('1994', 6, (150, 160, 180), w('Back in 1994', '6'), '6 min'),
            ('STRONGEST TORNADOES', 20, RED, w('For the strongest', '20'), 'close to 20 min')]
    add(t0('The average tornado warning') - 0.1, nxt('For the strongest'), bars('WARNING TIME BEFORE A TORNADO', rows, 20, w=900), TL)
    add(t0("That's enough time"), nxt("That's enough time"), title('LOWEST FLOOR, AWAY FROM WINDOWS', 'enough time to get there', GREEN), TL)
    add(w("That's enough time", 'lowest'), nxt("That's enough time"), tag('SAFE ROOM', GREEN, size=30), 'e_safe', dy=-80)
    # ending
    add(w("Now I'd like to hear", 'have'), nxt("Now I'd like to hear"), end_prompt(), ('c', W / 2, 220))
    add(t0("Here's one last"), nxt("Here's one last"), title('ONE LAST SURPRISE', None, PURPLE), TL)
    add(w('In 2017, scientists in Canada', 'satellite'), nxt('In 2017, scientists in Canada'), title('SATELLITE PICTURES OF FORESTS', 'Canada, from 2017', TEAL), TL)
    add(t0('They found tornado tracks'), nxt('They found tornado tracks'), tag('A TRACK NOBODY REPORTED', RED, size=32), 'f_strip', dy=-60)
    rows = [('BEFORE', 65, (150, 160, 180), w("Canada's average", '65'), 'about 65'), ('2017-2024', 107, RED, w('From 2017 to 2024', '107'), 'about 107')]
    add(t0("Canada's average") - 0.1, nxt("That's about 40 extra"), bars('CANADA: TORNADOES A YEAR', rows, 107, w=760), TL)
    add(w("That's about 40 extra", '40'), nxt("That's about 40 extra"), tag('ABOUT 40 EXTRA EVERY YEAR', RED, size=40), ('tr', W - 70, 70))

if not os.environ.get('NO_BUILD'): build_long()   # post_short.py imports this file and builds its own schedule

# ---------------------------------------------------------------- placement + safe band gate
BAND_TOP = 905   # everything stays above this line: YouTube captions and the player bar live below it
def anchor_xy(name, fi):
    a = AN[name][min(fi, len(AN[name]) - 1)]; return a[0], a[1], a[2]
def placed(fi):
    t = fi / FPS; out = []
    for e in E:
        if not (e['t0'] <= t < e['t1']): continue
        wh = e['where']
        if isinstance(wh, str):
            x, y, v = anchor_xy(wh, fi)
            if not v: continue
            mode = 'c'
        elif len(wh) == 3: mode, x, y = wh
        else: mode = 'c'; x, y = wh
        x += e['dx']; y += e['dy']
        a = ease(t, e['t0'], e['fi']) if e['t0'] > 0 else 1.0
        z = 1.0 - ease(t, e['t1'] - 0.25, 0.25) if e['t1'] < DUR - 0.01 else 1.0
        al = min(a, z)
        if al <= 0.01: continue
        sp = e['spr'](t) if callable(e['spr']) else e['spr']
        if mode == 'tl': px, py = x - 36, y - 36
        elif mode == 'tr': px, py = x - sp.width + 36, y - 36
        else: px, py = int(x - sp.width / 2), int(y - sp.height / 2)
        py += int(14 * (1 - a))
        bb = e.setdefault('_bb', {}); key = (sp.width, sp.height)
        if key not in bb: bb[key] = sp.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox() or (0, 0, 1, 1)
        b = bb[key]
        px = min(max(px, 40 - b[0]), W - 40 - b[2])
        if py + b[1] < 40: py = 40 - b[1]
        if py + b[3] > BAND_TOP: e['_clamped'] = True; py = BAND_TOP - b[3]
        out.append((e, sp, int(px), int(py), al, b))
    return out

def draw_lines(d, fi, t):
    for L in LINES:
        if not (L['t0'] <= t < L['t1']): continue
        pts = [anchor_xy(n, fi) for n in L['names']]
        if not all(p[2] for p in pts): continue
        pts = [(p[0], p[1]) for p in pts]
        if L['closed']: pts = pts + [pts[0]]
        k = ss((t - L['t0']) / L['grow']); seg = [pts[0]]
        lens = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; tot = sum(lens) * k; acc = 0
        for i, l in enumerate(lens):
            if acc + l <= tot: seg.append(pts[i + 1]); acc += l
            else:
                r = (tot - acc) / l if l else 0; seg.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * r, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * r)); break
        if L['fill'] and k >= 1: d.polygon(pts, fill=L['fill'])
        if L['dash']:
            full = []
            for a, b in zip(seg, seg[1:]):
                n = max(1, int(math.dist(a, b) / 12)); full += [(a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n) for j in range(n)]
            full.append(seg[-1])
            for j in range(0, len(full) - 1, 2): d.line([full[j], full[j + 1]], fill=L['col'], width=L['w'])
        else:
            d.line(seg, fill=(16, 20, 36, 200), width=L['w'] + 6, joint='curve'); d.line(seg, fill=L['col'], width=L['w'], joint='curve')

def draw_frame(base, fi):
    t = fi / FPS
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); draw_lines(d, fi, t)
    P_ = placed(fi); draw_leaders(d, fi, P_)
    for e, sp, px, py, al, b in P_:
        if al < 0.999:
            sp = sp.copy(); sp.putalpha(sp.split()[3].point(lambda v, al=al: int(v * al)))
        ov.alpha_composite(sp, (max(px, 0), max(py, 0)), (max(0, -px), max(0, -py)))
    base.alpha_composite(ov)

def overlap_gate():
    """no two labels on screen may overlap (checked every 5th frame); report every clash"""
    bad = []
    for fi in range(0, NF, 5):
        P = placed(fi); boxes = [(e, px + b[0], py + b[1], px + b[2], py + b[3]) for e, sp, px, py, al, b in P if al > 0.6]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                A_, B_ = boxes[i], boxes[j]
                if A_[1] < B_[3] and B_[1] < A_[3] and A_[2] < B_[4] and B_[2] < A_[4]:
                    bad.append((round(fi / FPS, 2), A_[0]['t0'], B_[0]['t0']))
    return bad

def keep_box(k, fi):
    xs, ys = zip(*[anchor_xy(n, fi)[:2] for n in k[2]])
    x0, y0, x1, y1 = max(min(xs), 0), max(min(ys), 0), min(max(xs), W), min(max(ys), H)
    return (x0, y0, x1, y1) if x1 - x0 > 20 and y1 - y0 > 20 else None
def keepout_gate(pad=10):
    """no label may touch a keep-out area (the forecast sheet) while it is on screen (every 3rd frame)"""
    bad = []
    for k in KEEP:
        for fi in range(int(k[0] * FPS), min(int(k[1] * FPS), NF), 3):
            kb = keep_box(k, fi)
            if not kb: continue
            for e, sp, px, py, al, b in placed(fi):
                if al <= 0.05: continue
                if px + b[0] < kb[2] + pad and kb[0] - pad < px + b[2] and py + b[1] < kb[3] + pad and kb[1] - pad < py + b[3]:
                    bad.append((round(fi / FPS, 2), e['t0'], [int(v) for v in kb]))
    return bad
def chip_stack_gate():
    """headline chips: never two at once (any alpha)"""
    ch = sorted([e for e in E if e.get('chip')], key=lambda e: e['t0'])
    return [(round(a['t0'], 2), round(b['t0'], 2)) for i, a in enumerate(ch) for b in ch[i + 1:] if b['t0'] < a['t1'] - 1e-3]
def one_chip_at_a_time(move=False):
    ch = sorted([e for e in E if e.get('chip')], key=lambda e: e['t0'])
    for a, b in zip(ch, ch[1:]):
        if a['t1'] > b['t0']:
            a['t1'] = b['t0']
            if move and isinstance(b['where'], tuple) and isinstance(a['where'], tuple): b['where'] = a['where']   # take its slot

def srt():
    out = []; cur = []
    def ts(x): h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60; return f'{h:02d}:{m:02d}:{int(s):02d},{int(round((s % 1) * 1000)) % 1000:03d}'
    for i, x in enumerate(WD):
        cur.append(x); txt = ' '.join(y['w'] for y in cur)
        gap = WD[i + 1]['t0'] - x['t1'] if i + 1 < len(WD) else 9
        if gap > 0.5 or len(txt) > 38 or x['w'][-1] in '.?!' or i + 1 == len(WD):
            out.append((cur[0]['t0'], max(cur[-1]['t1'], cur[0]['t0'] + 0.8), txt)); cur = []
    return '\n'.join(f'{k + 1}\n{ts(a)} --> {ts(b)}\n{t}\n' for k, (a, b, t) in enumerate(out))

def frames_source():
    if os.path.isdir(SRC):
        def gen(a, b):
            for fi in range(a, b, STEP):
                p = os.path.join(SRC, f'f_{fi:05d}.png')
                yield fi, Image.open(p).convert('RGBA')
        return gen
    def gen(a, b):
        dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{a / FPS:.4f}', '-i', SRC, '-vf', f'scale={W}:{H}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        last = None
        for fi in range(a, b):
            buf = dec.stdout.read(W * H * 3)
            if len(buf) < W * H * 3: buf = last
            last = buf
            if (fi - a) % STEP == 0: yield fi, Image.frombuffer('RGB', (W, H), buf).convert('RGBA')
        dec.kill()
    return gen

def encode(a, b, outp):
    ofps = FPS / STEP
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(ofps), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(ofps), outp], stdin=subprocess.PIPE)
    os.makedirs('qa', exist_ok=True)
    mids = set(int(round((SH[i] + SH[i + 1]) / 2 * FPS)) for i in range(len(SH) - 1))
    for fi, im in frames_source()(a, b):
        draw_frame(im, fi); rgb = im.convert('RGB'); enc.stdin.write(rgb.tobytes())
        if fi % int(FPS * 4) < STEP: rgb.resize((384, 216)).save(f'qa/t_{fi:05d}.jpg', quality=85)
        if any(0 <= fi - m < STEP for m in mids): rgb.save(f'qa/full_{fi:05d}.jpg', quality=90)
    enc.stdin.close(); enc.wait()

def music_bed(dur, outp):
    """loop the track with 3 s cross-fades so there is no hard seam"""
    md = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', MUS], capture_output=True, text=True).stdout)
    n = int(math.ceil((dur + 6) / (md - 3))) + 1
    ins = sum([['-i', MUS] for _ in range(n)], []); fc = ''; last = '0:a'
    for k in range(1, n):
        fc += f'[{last}][{k}:a]acrossfade=d=3:c1=tri:c2=tri[x{k}];'; last = f'x{k}'
    subprocess.run(['ffmpeg', '-v', 'error', '-y'] + ins + ['-filter_complex', fc.rstrip(';').replace(f'[x{n - 1}]', '[m]') if n > 1 else 'anull[m]', '-map', '[m]', '-t', str(dur), '-ar', '48000', '-ac', '2', outp], check=True)

def audio_and_mux(video, outp, music_vol=0.055):
    dur = NF / FPS
    music_bed(dur, 'bed.wav')
    fc = (f'[1:a]volume={music_vol},afade=t=in:d=1.5,afade=t=out:st={dur - 4}:d=4[m];'
          f'[0:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{dur}[v];[v][m]amix=inputs=2:normalize=0:duration=first[a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(VOD, 'vo.wav'), '-i', 'bed.wav', '-filter_complex', fc, '-map', '[a]', '-ar', '48000', 'mix1.wav'], check=True)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', 'mix1.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'mix1.wav', '-af', ln + ',alimiter=limit=0.84:level=false', '-ar', '48000', 'mix2.wav'], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', 'mix2.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-map_metadata', '-1', '-map_chapters', '-1', '-metadata', 'title=', '-metadata', 'encoder=',
                    '-fflags', '+bitexact', '-flags:v', '+bitexact', '-flags:a', '+bitexact', '-movflags', '+faststart', '-shortest', outp], check=True)

if __name__ == '__main__':
    if os.environ.get('PREVIEW'):
        pd = os.environ['PREVIEW']; os.makedirs('prev', exist_ok=True)
        for fn in sorted(os.listdir(pd)):
            fi = int(fn[2:7]); im = Image.open(os.path.join(pd, fn)).convert('RGBA').resize((W, H), Image.BICUBIC)
            draw_frame(im, fi); dd = ImageDraw.Draw(im)
            said = ' '.join(x['w'] for x in WD if fi / FPS - 2.5 <= x['t0'] <= fi / FPS)
            dd.rectangle([0, 1000, W, H], fill=(0, 0, 0)); dd.text((20, 1020), f'{fi / FPS:7.2f}s  ...{said[-90:]}', font=F(SB, 30), fill=WHITE)
            im.convert('RGB').resize((960, 540)).save(f'prev/{fn[:-4]}.jpg', quality=85)
        sys.exit(0)
    if RANGE:
        encode(RANGE[0], min(RANGE[1], NF), OUT); sys.exit(0)
    bad = overlap_gate(); cl = [e['t0'] for e in E if e.get('_clamped')]; ko = keepout_gate(); st = chip_stack_gate()
    open('gate.txt', 'w').write(f'labels {len(E)}  overlaps {len(bad)}  on-paper {len(ko)}  stacked-chips {len(st)}  clamped-above-band {len(cl)}\n' + '\n'.join(map(str, bad[:200]))
                                + '\non-paper: ' + str(ko[:100]) + '\nstacked: ' + str(st) + '\nclamped: ' + str(cl) + '\n')
    print(open('gate.txt').read()[:2000], flush=True)
    open(os.path.splitext(OUT)[0] + '.srt', 'w').write(srt())
    if os.environ.get('GATE_ONLY'): sys.exit(0)
    encode(0, NF, 'ov.mp4'); audio_and_mux('ov.mp4', OUT)
