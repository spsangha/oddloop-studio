# Odd Atlas tornado Short - 2D layer over the 3D render: stickers, labels anchored to 3D points, captions,
# music under the voice, loudness -14 LUFS, metadata strip, QA sheets.
# usage: python3 post.py RENDER.mp4 cues.json vo.wav music.mp3 OUT.mp4 [STEP]
import sys, os, json, math, subprocess, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
SRC, CUES, VO, MUS, OUT = sys.argv[1:6]
STEP = int(sys.argv[6]) if len(sys.argv) > 6 else 1
C = json.load(open(CUES)); AN = C['anchors']; FPS = C['fps']; NF = C['frames']; SH = C['shots']
WORDS = json.load(open(os.path.join(HERE, 'words.json')))
W, H = 1080, 1920
FD = os.environ.get('FONTS', '.')
LUCK = os.path.join(FD, 'LuckiestGuy.ttf'); MONT = os.path.join(FD, 'Montserrat-ExtraBold.ttf')
_fc = {}
def F(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]
def ss(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def pop(t, a, d=0.3):
    x = min(max((t - a) / d, 0.0), 1.0); c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

ORANGE = (255, 128, 30); BLUE = (40, 120, 255); TAN = (214, 160, 80); RED = (230, 45, 50); GOLD = (255, 196, 40)
NAVY = (22, 34, 66); GREEN = (40, 170, 90); WHITE = (255, 255, 255); PURPLE = (120, 70, 210)

def flag(code):
    p = os.path.join(FD, f'flag_{code}.png')
    if not os.path.exists(p):
        req = urllib.request.Request(f'https://flagcdn.com/w320/{code}.png', headers={'User-Agent': 'oddatlas'})
        open(p, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
    return Image.open(p).convert('RGBA')

def shadowed(im, r=10, off=(0, 8), a=110):
    pad = r * 3
    big = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', big.size, (0, 0, 0, 0)); al = im.split()[3].point(lambda v: v * a // 255)
    sh.paste((0, 0, 0, 255), (pad + off[0], pad + off[1]), al); sh = sh.filter(ImageFilter.GaussianBlur(r))
    big.alpha_composite(sh); big.alpha_composite(im, (pad, pad)); return big

def pill(text, bg, fg=WHITE, size=64, icon=None, flags=(), border=9, font=LUCK, pad=(34, 18)):
    f = F(font, size)
    tw = int(f.getlength(text)); asc, desc = f.getmetrics(); th = asc
    ic = []
    for fl in flags:
        im = flag(fl); s = th / im.height * 1.05; ic.append(im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS))
    if icon is not None: ic.append(icon(th))
    iw = sum(i.width + 16 for i in ic)
    w = tw + iw + pad[0] * 2; h = th + pad[1] * 2 + 6
    im = Image.new('RGBA', (w + border * 2, h + border * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=(h + border * 2) // 2, fill=WHITE)
    d.rounded_rectangle([border, border, border + w, border + h], radius=h // 2, fill=bg)
    x = border + pad[0]
    for i in ic:
        im.alpha_composite(i, (x, border + (h - i.height) // 2)); x += i.width + 16
    d.text((x, border + pad[1] + 6), text, font=f, fill=fg, stroke_width=0)
    return shadowed(im)

def card(lines, bg=WHITE, fg=NAVY, size=62, w=None, icon=None, flags=()):
    f = F(LUCK, size); asc, _ = f.getmetrics(); lh = int(asc * 1.18)
    tw = max(int(f.getlength(t)) for t in lines)
    icw = 0; ics = []
    for fl in flags:
        im = flag(fl); s = 90 / im.height; ics.append(im.resize((int(im.width * s), 90), Image.LANCZOS))
    if icon is not None: ics.append(icon(130))
    icw = max([i.width for i in ics], default=0)
    w = w or tw + 80 + (icw + 30 if ics else 0); h = max(lh * len(lines), sum(i.height + 10 for i in ics) - 10) + 60
    im = Image.new('RGBA', (w + 16, h + 16), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w + 15, h + 15], radius=44, fill=(255, 255, 255, 255))
    d.rounded_rectangle([8, 8, w + 7, h + 7], radius=38, fill=bg)
    x = 48; y = 38
    if ics:
        yy = 8 + (h - (sum(i.height + 10 for i in ics) - 10)) // 2
        for i in ics: im.alpha_composite(i, (x, yy)); yy += i.height + 10
        x += icw + 30
    for k, t in enumerate(lines):
        d.text((x, y + k * lh), t, font=f, fill=fg)
    return shadowed(im)

# ---- little vector icons (size = height in px)
def ic_pie(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([2, 2, s - 3, s - 3], fill=(225, 230, 240)); d.pieslice([2, 2, s - 3, s - 3], -90, 180, fill=RED)
    d.ellipse([2, 2, s - 3, s - 3], outline=NAVY, width=max(3, s // 22)); return im
def ic_funnel(s, col=(90, 95, 110)):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(6):
        y = s * (0.08 + k * 0.15); hw = s * (0.42 - k * 0.065)
        d.rounded_rectangle([s / 2 - hw + k * s * 0.02, y, s / 2 + hw + k * s * 0.02, y + s * 0.11], radius=int(s * 0.05), fill=col)
    return im
def ic_cal(s):
    im = Image.new('RGBA', (int(s * 1.0), s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, s * 0.12, s - 3, s - 3], radius=s // 8, fill=WHITE, outline=NAVY, width=max(3, s // 20))
    d.rectangle([2 + s // 20, s * 0.12 + s // 20, s - 3 - s // 20, s * 0.34], fill=RED)
    for x in (0.3, 0.7): d.rounded_rectangle([s * x - s * 0.04, 0, s * x + s * 0.04, s * 0.22], radius=4, fill=NAVY)
    return im
def ic_x(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = max(6, s // 6)
    d.line([s * 0.15, s * 0.15, s * 0.85, s * 0.85], fill=WHITE, width=w + 10); d.line([s * 0.85, s * 0.15, s * 0.15, s * 0.85], fill=WHITE, width=w + 10)
    d.line([s * 0.15, s * 0.15, s * 0.85, s * 0.85], fill=RED, width=w); d.line([s * 0.85, s * 0.15, s * 0.15, s * 0.85], fill=RED, width=w)
    return im
def ic_clock(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([2, 2, s - 3, s - 3], fill=WHITE, outline=NAVY, width=max(3, s // 14))
    d.line([s / 2, s / 2, s / 2, s * 0.2], fill=NAVY, width=max(3, s // 14)); d.line([s / 2, s / 2, s * 0.72, s * 0.58], fill=RED, width=max(3, s // 14)); return im
def ic_drop(s, col=ORANGE):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(s * 0.5, s * 0.04), (s * 0.2, s * 0.55), (s * 0.8, s * 0.55)], fill=col); d.ellipse([s * 0.18, s * 0.34, s * 0.82, s * 0.96], fill=col)
    d.ellipse([s * 0.34, s * 0.55, s * 0.46, s * 0.75], fill=(255, 255, 255, 170)); return im
def ic_sun(s, col=TAN):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(8):
        a = k * math.pi / 4; d.line([s / 2 + math.cos(a) * s * 0.28, s / 2 + math.sin(a) * s * 0.28, s / 2 + math.cos(a) * s * 0.47, s / 2 + math.sin(a) * s * 0.47], fill=col, width=max(4, s // 12))
    d.ellipse([s * 0.27, s * 0.27, s * 0.73, s * 0.73], fill=col); return im
def ic_wind(s, col=BLUE):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = max(5, s // 11)
    for k, (y, L) in enumerate([(0.28, 0.75), (0.52, 0.9), (0.76, 0.6)]):
        d.line([s * 0.08, s * y, s * L, s * y], fill=col, width=w)
        d.arc([s * L - s * 0.12, s * y - s * 0.24, s * L + s * 0.12, s * y], -90 if False else 0, 270, fill=col, width=w) if k == 1 else None
    d.polygon([(s * 0.92, s * 0.28), (s * 0.72, s * 0.16), (s * 0.72, s * 0.40)], fill=col); return im
def ic_mtn(s, col=(120, 100, 80)):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(s * 0.02, s * 0.92), (s * 0.38, s * 0.2), (s * 0.62, s * 0.62), (s * 0.72, s * 0.45), (s * 0.98, s * 0.92)], fill=col)
    d.polygon([(s * 0.38, s * 0.2), (s * 0.28, s * 0.4), (s * 0.48, s * 0.4)], fill=WHITE); return im
def ic_flat(s, col=GREEN):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([s * 0.04, s * 0.62, s * 0.96, s * 0.8], fill=col)
    for k in range(6): d.line([s * (0.1 + k * 0.16), s * 0.62, s * (0.13 + k * 0.16), s * 0.45], fill=col, width=max(3, s // 18))
    return im
def ic_flower(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(6):
        a = k * math.pi / 3; cx, cy = s / 2 + math.cos(a) * s * 0.22, s * 0.42 + math.sin(a) * s * 0.22
        d.ellipse([cx - s * 0.15, cy - s * 0.15, cx + s * 0.15, cy + s * 0.15], fill=(255, 120, 170))
    d.ellipse([s * 0.38, s * 0.3, s * 0.62, s * 0.54], fill=GOLD); d.line([s / 2, s * 0.6, s / 2, s * 0.98], fill=GREEN, width=max(4, s // 12)); return im
def ic_q(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.ellipse([0, 0, s - 1, s - 1], fill=GOLD)
    f = F(LUCK, int(s * 0.8)); d.text((s / 2, s * 0.56), '?', font=f, fill=NAVY, anchor='mm'); return im
def ic_chat(s):
    im = Image.new('RGBA', (int(s * 1.1), s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s * 1.05, s * 0.75], radius=s // 5, fill=WHITE); d.polygon([(s * 0.2, s * 0.7), (s * 0.2, s), (s * 0.5, s * 0.7)], fill=WHITE)
    for k in range(3): d.ellipse([s * (0.22 + k * 0.25), s * 0.3, s * (0.34 + k * 0.25), s * 0.42], fill=NAVY)
    return im
def burst(text, col=GOLD, size=96):
    f = F(LUCK, size); tw = f.getlength(text); r = int(max(tw * 0.68, size * 1.3))
    im = Image.new('RGBA', (r * 2 + 20, int(r * 1.5) + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy = im.width / 2, im.height / 2; pts = []
    for k in range(28):
        a = k * math.pi * 2 / 28; rr = (r if k % 2 == 0 else r * 0.78)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.68))
    d.polygon(pts, fill=WHITE); d.polygon([(cx + (x - cx) * 0.9, cy + (y - cy) * 0.9) for x, y in pts], fill=col)
    d.text((cx, cy + size * 0.08), text, font=f, fill=NAVY, anchor='mm'); return shadowed(im)
def stamp(text, col=RED, size=150, rot=-12):
    f = F(LUCK, size); tw = int(f.getlength(text))
    im = Image.new('RGBA', (tw + 90, int(size * 1.35)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, im.width - 7, im.height - 7], radius=26, outline=col, width=14)
    d.text((im.width / 2, im.height / 2 + size * 0.06), text, font=f, fill=col, anchor='mm')
    return im.rotate(rot, expand=True, resample=Image.BICUBIC)
def pointer(col=GOLD, s=120):
    im = Image.new('RGBA', (s, int(s * 1.3)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(s * 0.3, 0), (s * 0.7, 0), (s * 0.7, s * 0.6), (s * 0.95, s * 0.6), (s * 0.5, s * 1.25), (s * 0.05, s * 0.6), (s * 0.3, s * 0.6)]
    d.polygon(pts, fill=WHITE); d.polygon([(s * 0.5 + (x - s * 0.5) * 0.78, s * 0.55 + (y - s * 0.55) * 0.78) for x, y in pts], fill=col)
    return shadowed(im, 6, (0, 5))

# ---------------------------------------------------------------- schedule
def T(i): return SH[i]
E = []   # (t0, t1, sprite, where, kind) ; where = (x,y) or anchor name with offset
def add(t0, t1, spr, where, dy=0, dx=0, bob=False):
    E.append(dict(t0=t0, t1=t1, spr=spr, where=where, dx=dx, dy=dy, bob=bob))
LINES = []  # (t0, t1, anchors list, color, width, dash, closed, grow)
def line(t0, t1, names, col, w=10, dash=False, closed=False, grow=0.8, fill=None):
    LINES.append(dict(t0=t0, t1=t1, names=names, col=col, w=w, dash=dash, closed=closed, grow=grow, fill=fill))

add(0.0, 6.9, card(['1,200 TORNADOES', 'EVERY YEAR'], WHITE, NAVY, 80, icon=lambda s: ic_funnel(s, (70, 76, 95))), (540, 330))
add(0.0, 6.9, pill('USA', RED, flags=('us',), size=60), 'us', dy=-60)
add(3.9, 6.9, card(['3 OUT OF 4', "OF EARTH'S", 'TORNADOES'], NAVY, WHITE, 68, icon=ic_pie), (560, 930))
add(6.96, 9.1, burst('WHY THE USA?', GOLD, 92), (540, 420))
add(6.96, 9.1, pointer(), 'us', dy=-150, bob=True)
add(9.11, 11.0, card(['3+ TORNADOES', 'A DAY'], WHITE, NAVY, 84, icon=ic_cal), (540, 380))
add(11.0, 13.47, pill("IT'S NOT LUCK", NAVY, size=64), (540, 300))
add(12.08, 13.47, pill('IT\u2019S THE LAND', GREEN, size=76, icon=ic_mtn), (540, 470))
add(13.48, 21.2, pill('A BIG TORNADO NEEDS', NAVY, size=58), (540, 230))
add(15.51, 21.2, card(['WARM, WET AIR', 'NEAR THE GROUND'], ORANGE, WHITE, 60, w=860, icon=lambda s: ic_drop(s, WHITE)), (540, 440))
add(17.36, 21.2, card(['DRY AIR ABOVE'], TAN, WHITE, 60, w=860, icon=lambda s: ic_sun(s, WHITE)), (540, 650))
add(18.43, 21.2, card(['WINDS THAT CHANGE', 'SPEED + DIRECTION'], BLUE, WHITE, 60, w=860, icon=lambda s: ic_wind(s, WHITE)), (540, 860))
add(21.23, 29.96, pill('FIRST: WARM, WET AIR', ORANGE, size=62), (540, 240))
add(23.25, 29.96, pill('GULF OF MEXICO', BLUE, size=60), 'gulf', dy=40)
add(25.21, 29.96, pill('HUGE + WARM', ORANGE, size=54, icon=lambda s: ic_drop(s, WHITE)), 'gulf', dy=150)
add(26.82, 29.96, pill('DAMP AIR GOES NORTH', ORANGE, size=50), 'low', dy=-90)
add(28.43, 29.96, pill('LIKE BATH STEAM', WHITE, NAVY, size=50), 'steam', dy=-120)
add(29.97, 37.77, pill('SECOND: DRY AIR', TAN, size=62), (540, 240))
add(31.56, 35.0, pill('ROCKY MOUNTAINS', (120, 95, 70), size=58, icon=ic_mtn), 'rockies', dy=-40, dx=-60)
line(33.19, 37.77, [f'rk{i}' for i in range(9)], WHITE, 14, grow=0.9)
add(33.19, 37.77, pill('3,000 MILES', RED, size=62), 'rk4', dx=190)
line(35.0, 37.77, [f'rt{i}' for i in range(13)], GOLD, 10, dash=True, grow=1.4)
add(35.0, 37.77, pill('NEW YORK', NAVY, size=44), 'ny', dy=-70)
add(35.6, 37.77, pill('LOS ANGELES', NAVY, size=44), 'la', dy=80)
add(36.2, 37.77, pill('DRIVE: SHORTER!', GOLD, NAVY, size=50), (540, 1120))
add(37.78, 43.58, pill('PACIFIC AIR', (90, 150, 220), size=54), 'pac', dy=-90, dx=60)
add(39.68, 43.58, pill('RAIN FALLS HERE', BLUE, size=50), 'rain', dy=110)
add(41.7, 43.58, pill('DRY AIR, HIGH', TAN, size=54, icon=lambda s: ic_sun(s, WHITE)), 'dry', dy=-80)
add(42.35, 43.58, pill('DAMP AIR, LOW', ORANGE, size=50, icon=lambda s: ic_drop(s, WHITE)), 'low', dy=60)
add(43.59, 49.48, pill('THIRD: THE WIND', BLUE, size=62), (540, 240))
add(45.93, 49.48, pill('JET STREAM', BLUE, size=60, icon=lambda s: ic_wind(s, WHITE)), 'jet', dy=-80)
add(46.88, 49.48, pill('A RIVER OF FAST WIND', NAVY, size=50), 'jet', dy=40)
add(49.49, 55.55, pill('HIGH: FAST, FROM THE WEST', BLUE, size=48), 'd_high', dy=-110)
add(50.40, 55.55, pill('LOW: GENTLE, FROM THE SOUTH', ORANGE, size=46), 'd_low', dy=90)
add(52.25, 55.55, pill('THE AIR ROLLS', WHITE, NAVY, size=56), (540, 300))
add(53.71, 55.55, pill('ROLL BECOMES SPIN', RED, size=66), (540, 440))
add(55.56, 64.62, pill('GREAT PLAINS', GREEN, size=64, icon=ic_flat), 'plains', dy=-120)
line(55.56, 64.62, [f'pl{i}' for i in range(9)], GOLD, 8, dash=True, closed=True, grow=1.2, fill=(255, 196, 40, 40))
line(58.4, 61.0, ['ew0', 'ew1'], RED, 10, dash=True, grow=0.6)
add(58.9, 61.0, pill('NO EAST-WEST WALL', RED, size=52, icon=ic_x), 'ew0', dx=260, dy=90)
add(60.98, 64.62, burst('CRASH!', GOLD, 100), (540, 400))
add(62.48, 64.62, pill('AGAIN', NAVY, size=52), (250, 1080))
add(63.01, 64.62, pill('AND AGAIN', NAVY, size=52), (800, 1150))
add(63.8, 64.62, pill('EVERY SPRING', (230, 90, 150), size=58, icon=ic_flower), (540, 1120))
add(64.63, 67.6, burst('PLOT TWIST', (255, 110, 150), 100), (540, 330))
add(66.2, 69.08, pill('ENGLAND', RED, size=56, flags=('gb-eng',)), 'eng', dy=-110)
add(67.64, 69.08, card(['ENGLAND BEATS', 'AMERICA?!'], WHITE, NAVY, 74, flags=('gb-eng', 'us')), (540, 560))
def bars(t):
    w, h = 900, 430
    im = Image.new('RGBA', (w + 16, h + 16), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w + 15, h + 15], radius=44, fill=WHITE); d.rounded_rectangle([8, 8, w + 7, h + 7], radius=38, fill=WHITE)
    d.text((w / 2 + 8, 62), 'TORNADOES A YEAR', font=F(LUCK, 62), fill=NAVY, anchor='mm')
    d.text((w / 2 + 8, 122), 'FOR EVERY 10,000 SQ KM', font=F(LUCK, 44), fill=(90, 100, 130), anchor='mm')
    for k, (code, val, col, t0) in enumerate([('gb-eng', 2.2, RED, 69.6), ('us', 1.3, NAVY, 74.92)]):
        y = 190 + k * 115
        fl = flag(code); fl = fl.resize((int(fl.width * 70 / fl.height), 70), Image.LANCZOS); im.alpha_composite(fl, (40, y))
        g = ss((t - t0) / 0.8)
        if g > 0:
            L = int(560 * val / 2.2 * g); d.rounded_rectangle([170, y + 4, 170 + max(L, 30), y + 66], radius=20, fill=col)
            d.text((190 + max(L, 30), y + 38), f'{val:.1f}', font=F(LUCK, 70), fill=col, anchor='lm')
    return shadowed(im)
add(69.09, 76.97, bars, (540, 400))
add(72.97, 76.97, pill('ABOUT 60 MILES WIDE', NAVY, size=46), 'sq1', dy=70, dx=-90)
line(72.97, 76.97, ['sq0', 'sq1', 'sq2', 'sq3'], WHITE, 9, closed=True, grow=0.9)
add(76.98, 84.11, pill('ENGLAND: SMALL, WEAK', RED, size=46, flags=('gb-eng',)), 'd_rope', dy=-80, dx=40)
add(81.34, 82.6, pill('OVER IN MINUTES', WHITE, NAVY, size=46, icon=ic_clock), 'd_rope_b', dy=-260, dx=60)
add(82.46, 84.11, pill('AMERICA: THE GIANTS', NAVY, size=52, flags=('us',)), (540, 300))
add(84.12, 93.77, pill('WHY NOT THE REST OF EUROPE?', NAVY, size=46), (540, 240))
add(86.82, 93.77, pill('THE ALPS', (120, 95, 70), size=60, icon=ic_mtn), 'alps', dy=-70)
line(87.52, 93.77, ['alps0', 'alps1'], WHITE, 12, grow=0.6)
add(87.52, 88.6, pill('RUNS EAST-WEST', NAVY, size=48), 'alps1', dy=80, dx=40)
add(88.55, 93.77, pill('WARM MEDITERRANEAN', ORANGE, size=48), 'med', dy=70)
add(90.63, 93.77, pill('COLD NORTHERN AIR', BLUE, size=48), 'north', dy=-70)
add(92.06, 93.77, pill('RARELY MEET', RED, size=56, icon=ic_x), (540, 1100))
add(93.78, 99.2, stamp('1948', (175, 40, 30), 170), (540, 330))
add(96.68, 99.2, pill('AIR FORCE BASE', NAVY, size=50, icon=lambda s: ic_funnel(s, WHITE)), 'm_base', dy=-150)
add(99.28, 102.5, card(['+5 DAYS'], WHITE, NAVY, 86, icon=ic_cal), (540, 330))
add(100.35, 104.0, pill('SAME PATTERN!', GOLD, NAVY, size=56), (540, 1180))
add(104.06, 107.34, stamp('IT DID!', (175, 40, 30), 130, 8), (790, 660))
add(104.84, 107.34, card(['FIRST OFFICIAL', 'TORNADO FORECAST'], NAVY, WHITE, 64), (540, 1040))
add(107.35, DUR := C['duration'], pill('WARM SEA', ORANGE, size=48, icon=lambda s: ic_drop(s, WHITE)), 'r_gulf', dy=40)
add(108.55, DUR, pill('DRY MOUNTAINS', TAN, size=48, icon=lambda s: ic_mtn(s, WHITE)), 'r_rock', dy=40)
add(109.45, DUR, pill('FAST WINDS', BLUE, size=48, icon=lambda s: ic_wind(s, WHITE)), 'r_jet', dy=-150)
add(110.27, DUR, pill('FLAT LAND', GREEN, size=48, icon=lambda s: ic_flat(s, WHITE)), 'r_plain', dy=250)
add(112.22, DUR, card(['TORNADO ALLEY'], RED, WHITE, 96), (540, 260))
add(113.62, DUR, card(['SEEN ONE WHERE', 'YOU LIVE?'], NAVY, WHITE, 70, icon=ic_chat), (540, 1640))

# ---------------------------------------------------------------- captions (2-4 words, from the voice timings)
def groups():
    out = []; cur = []
    for i, w in enumerate(WORDS):
        cur.append(w)
        gap = WORDS[i + 1]['t0'] - w['t1'] if i + 1 < len(WORDS) else 9
        txt = ' '.join(x['w'] for x in cur)
        nxt = (txt + ' ' + WORDS[i + 1]['w']) if i + 1 < len(WORDS) else txt
        if gap > 0.22 or len(cur) >= 4 or len(nxt) > 18:
            out.append((cur[0]['t0'], cur[-1]['t1'], txt, [(x['w'], x['t0']) for x in cur])); cur = []
    return out
CAP = groups()
def draw_caption(base, t):
    g = None
    for i, c in enumerate(CAP):
        end = CAP[i + 1][0] if i + 1 < len(CAP) else c[1] + 0.6
        if c[0] - 0.05 <= t < min(end, c[1] + 0.6): g = c
    if not g: return
    words = g[3]; sz = 84
    while True:
        f = F(MONT, sz); space = f.getlength(' '); tot = sum(f.getlength(w) for w, _ in words) + space * (len(words) - 1)
        if tot < 980 or sz < 50: break
        sz -= 4
    d = ImageDraw.Draw(base)
    x = (W - tot) / 2; y = 1370
    for w, t0 in words:
        col = (255, 214, 60) if t >= t0 else WHITE
        d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=(10, 14, 30)); x += f.getlength(w) + space

def anchor_xy(name, fi):
    a = AN[name][min(fi, len(AN[name]) - 1)]; return a[0], a[1], a[2]

def draw_frame(base, fi):
    t = fi / FPS
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for L in LINES:
        if not (L['t0'] <= t < L['t1']): continue
        pts = [anchor_xy(n, fi) for n in L['names']]
        if not all(p[2] for p in pts): continue
        pts = [(p[0], p[1]) for p in pts]
        if L['closed']: pts = pts + [pts[0]]
        k = ss((t - L['t0']) / L['grow']); seg = []
        lens = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; tot = sum(lens) * k; acc = 0
        seg.append(pts[0])
        for i, l in enumerate(lens):
            if acc + l <= tot: seg.append(pts[i + 1]); acc += l
            else:
                r = (tot - acc) / l if l else 0; seg.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * r, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * r)); break
        if L['fill'] and k >= 1: d.polygon(pts, fill=L['fill'])
        if L['dash']:
            full = []
            for a, b in zip(seg, seg[1:]):
                n = max(1, int(math.dist(a, b) / 14))
                full += [(a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n) for j in range(n)]
            full.append(seg[-1])
            for j in range(0, len(full) - 1, 2):
                d.line([full[j], full[j + 1]], fill=(255, 255, 255), width=L['w'] + 6); d.line([full[j], full[j + 1]], fill=L['col'], width=L['w'])
        else:
            d.line(seg, fill=(20, 24, 40), width=L['w'] + 8, joint='curve'); d.line(seg, fill=L['col'], width=L['w'], joint='curve')
            if k >= 1 and not L['closed']:
                for p in (pts[0], pts[-1]): d.ellipse([p[0] - L['w'], p[1] - L['w'], p[0] + L['w'], p[1] + L['w']], fill=L['col'], outline=(20, 24, 40), width=4)
    for e in E:
        if not (e['t0'] <= t < e['t1']): continue
        if isinstance(e['where'], str):
            x, y, v = anchor_xy(e['where'], fi)
            if not v: continue
        else: x, y = e['where']
        x += e['dx']; y += e['dy']
        if e['bob']: y += math.sin(t * 9) * 14
        s = (1.0 if e['t0'] <= 0 else pop(t, e['t0'], 0.3)) * (1 - ss((t - (e['t1'] - 0.18)) / 0.18) if e['t1'] < DUR - 0.01 else 1)
        if s <= 0.02: continue
        sp = e['spr'](t) if callable(e['spr']) else e['spr']; im = sp.resize((max(1, int(sp.width * s)), max(1, int(sp.height * s))), Image.BILINEAR) if abs(s - 1) > 0.01 else sp
        px = int(x - im.width / 2); py = int(y - im.height / 2)
        px = min(max(px, -20), W - im.width + 20)
        if px >= W or py >= H or px + im.width <= 0 or py + im.height <= 0: continue
        ov.alpha_composite(im, (max(px, 0), max(py, 0)), (max(0, -px), max(0, -py)))
    base.alpha_composite(ov)
    draw_caption(base, t)

def main():
    nfr = (NF + STEP - 1) // STEP; ofps = FPS / STEP
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-vf', f'scale={W}:{H}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(ofps), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', str(ofps), 'ov.mp4'], stdin=subprocess.PIPE)
    os.makedirs('qa', exist_ok=True)
    last = None; k = 0
    while k < nfr:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            if last is None: raise SystemExit('no frames')
            buf = last
        last = buf
        fi = k * STEP
        im = Image.frombuffer('RGB', (W, H), buf).convert('RGBA'); draw_frame(im, fi)
        rgb = im.convert('RGB'); enc.stdin.write(rgb.tobytes())
        if k % max(1, int(round(2.0 * ofps))) == 0: rgb.resize((270, 480)).save(f'qa/t_{fi:05d}.jpg', quality=85)
        if any(abs(fi - fr_) < STEP for fr_ in [int(round((SH[i] + SH[i + 1]) / 2 * FPS)) for i in range(len(SH) - 1)]) or fi < 3 * FPS and fi % (STEP * 15) == 0:
            rgb.save(f'qa/full_{fi:05d}.jpg', quality=90)
        k += 1
    enc.stdin.close(); enc.wait(); dec.kill()
    # audio: voice + quiet music, -14 LUFS / -1.5 dBTP
    dur = NF / FPS
    fc = (f'[1:a]volume=0.07,afade=t=in:d=1.0,afade=t=out:st={dur - 2.5}:d=2.5,atrim=0:{dur}[m];'
          f'[0:a]apad,atrim=0:{dur}[v];[v][m]amix=inputs=2:normalize=0:duration=first[a0];[a0]loudnorm=I=-14:TP=-2.0:LRA=11:print_format=json[a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VO, '-stream_loop', '-1', '-i', MUS, '-filter_complex', fc.replace(':print_format=json', ''), '-map', '[a]', '-ar', '48000', 'mix1.wav'], check=True)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', 'mix1.wav', '-af', 'loudnorm=I=-14:TP=-2.0:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
    ln = f"loudnorm=I=-14:TP=-2.0:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'ov.mp4', '-i', 'mix1.wav', '-af', ln + ',alimiter=limit=0.83:level=false', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-map_metadata', '-1', '-map_chapters', '-1', '-metadata', 'title=', '-metadata', 'encoder=',
                    '-fflags', '+bitexact', '-flags:v', '+bitexact', '-flags:a', '+bitexact', '-movflags', '+faststart', '-shortest', OUT], check=True)
    # sheets
    ts = sorted(f for f in os.listdir('qa') if f.startswith('t_'))
    cols = 8; rows = (len(ts) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 270, rows * 480), (20, 20, 20))
    for i, f in enumerate(ts): sheet.paste(Image.open(f'qa/{f}'), ((i % cols) * 270, (i // cols) * 480))
    sheet.save('qa/contact_sheet.jpg', quality=85)
    print('done', OUT)

if __name__ == '__main__':
    main()
