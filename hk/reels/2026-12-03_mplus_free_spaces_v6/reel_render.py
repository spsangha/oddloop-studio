#!/usr/bin/env python3
"""HK Unlocked 2026-12-03 M+ free spaces: the unchanged v6 sketch template (sketch hook 0-3 s from the CC BY photo), plus
reel-local scenes drawn in code:
  'section'  a full-frame pencil cut-away of the M+ podium (L3 roof garden .. B2 Found Space, Airport Express tunnel below);
             a lift car rides to each free floor as the voice names it and the floor washes gold with a FREE stamp
             (the paid L2 galleries stay hatched with a HK$190 tag); later the hours door-sign and the exit card hang over it
  'summary'  full-height end card (x 70-900, y 240-1400) over the cut-away, photo credit inside the card
  captions   any caption chunk over 34 characters is split in two at full size (lead note 2 Dec)
usage: python3 reel_render.py <reel_dir> [stills t1,t2,...]"""
import os, sys, math
D = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(__file__))
for cand in (os.path.join(D, '..', '..', '_template_v6'), os.path.join(D, '..', '_template_v6'), '/tmp/oddloop-studio/hk/_template_v6'):
    if os.path.exists(os.path.join(cand, 'build.py')): sys.path.insert(0, os.path.abspath(cand)); break
try:
    import fontTools  # noqa: F401  (the sketch look's Patrick Hand cmap check needs it; the CI runner lacks it)
except ImportError:
    import subprocess, site, importlib
    if subprocess.run(['sudo', '-n', 'apt-get', 'install', '-y', '-qq', 'python3-fonttools']).returncode != 0:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--user', '--break-system-packages', 'fonttools'], check=True)
        sys.path.append(site.getusersitepackages())
    importlib.invalidate_caches()
import build as B
import looks as L
import cairo
from PIL import Image, ImageDraw

SK = L.SK; GOLD = L.GOLD; ease = B.ease; rgb = B.rgb
W, H = 1080, 1920
# floor bands (top, bottom) of the cut-away; labels stay inside x 70-900, y 230-1230
FLOORS = [('3', 'Roof Garden', '天台花園', 232, 410, True),
          ('2', 'Galleries', '展廳 · 要門票', 410, 560, False),
          ('G', 'Grand Stair', '大台階', 560, 740, True),
          ('LG', 'Mediatheque', '多媒體中心', 740, 900, True),
          ('B1', 'B1', 'B1層', 900, 1040, True),
          ('B2', 'Found Space · B2', '潛空間 · B2層', 1040, 1230, True)]
BX0, BX1 = 150, 890            # building walls
SHX0, SHX1 = 900, 980          # lift shaft (art only)
_cache = {}


def wt(self, word, after=0.0):
    """start time of the first spoken word containing `word` after `after`"""
    for w in self.words:
        if w[1] >= after - 1e-6 and word.lower() in w[0].lower(): return w[1]
    return after


def times(self):
    if 'tm' in _cache: return _cache['tm']
    l = [self.T(f'L{i}') for i in range(1, 8)]
    tm = dict(roof=wt(self, 'Roof', l[1]), med=wt(self, 'Mediatheque', l[2]), stair=wt(self, 'Grand', l[3]),
              found=wt(self, 'Found', l[3]), b1=wt(self, 'B1', l[3]), b2=wt(self, 'B2', l[3]),
              hours=l[4], fri=wt(self, 'December', l[5]), exit=l[6], end=self.T('end-2.4'))
    _cache['tm'] = tm; return tm


def lit_at(self, i):
    tm = times(self)
    return {0: tm['roof'], 2: tm['stair'], 3: tm['med'], 4: tm['b1'], 5: tm['found']}.get(i, 99)


def lift_target(self, t):
    """(y centre of the lift car) easing between the floors as they are named"""
    tm = times(self)
    seq = [(0, 650), (tm['roof'], 320), (tm['med'], 820), (tm['stair'], 650), (tm['found'], 1135), (tm['b1'], 970), (tm['b2'], 1135)]
    y = seq[0][1]
    for (a, ya), (b, yb) in zip(seq, seq[1:]):
        if t >= b: y = yb; continue
        y = ya + (yb - ya) * ease((t - b + 0.0) / 0.55 + 1) if t >= b - 0.0 else ya
        break
    # smooth move that starts at each switch time
    for (a, ya), (b, yb) in zip(seq, seq[1:]):
        if b <= t < b + 0.6: return ya + (yb - ya) * ease((t - b) / 0.55)
    return y


def pencil(cr, w=3.0, a=0.9):
    cr.set_source_rgba(*rgb(SK['ink'], a)); cr.set_line_width(w); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)


def wob_line(cr, x0, y0, x1, y1, seed=0, amp=1.6):
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 40)); cr.move_to(x0, y0)
    for k in range(1, n + 1):
        u = k / n; cr.line_to(x0 + (x1 - x0) * u + amp * math.sin(seed + k * 1.7), y0 + (y1 - y0) * u + amp * math.cos(seed * 1.3 + k * 2.1))


def static_layer(self):
    """the parts of the cut-away that never move: paper, sky wash, harbour skyline, building shell, floors, strata, tunnel"""
    if 'static' in _cache: return _cache['static']
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(s)
    import numpy as np
    pg = (np.ones((H, W, 3), np.float32) * np.array(SK['paper'], np.float32) + L._grain(H, W, 8)[..., None]).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(pg); d = ImageDraw.Draw(im, 'RGBA')
    # sky wash (top), harbour band behind the roof, ground strata below the podium
    for y in range(0, 300): d.line((0, y, W, y), fill=SK['blue'] + (int(150 - y * 0.35),))
    d.rectangle((0, 300, W, 410), fill=(120, 170, 196, 120))
    for y in range(1230, H): d.line((0, y, W, y), fill=(214, 190, 150, 120 if y < 1290 else 90))
    surf = L.pil2cairo(im.convert('RGBA')); cr.set_source_surface(surf, 0, 0); cr.paint()
    # HK Island skyline across the harbour (thin pencil, light)
    pencil(cr, 2.2, 0.35); import random; r = random.Random(7); x = 0
    while x < BX0 + 40:
        w_ = r.randint(18, 40); h_ = r.randint(40, 130); cr.rectangle(x, 300 - h_, w_, h_); x += w_ + r.randint(2, 8)
    cr.stroke()
    pencil(cr, 2.0, 0.3); wob_line(cr, 0, 300, W, 300, 3); cr.stroke()
    # the M+ tower slab standing on the podium (right, runs off the top edge), facade grid
    cr.set_source_rgba(0.80, 0.80, 0.78, 0.9); cr.rectangle(640, -10, 360, 242); cr.fill()
    pencil(cr, 3.2, 0.85); cr.rectangle(640, -10, 360, 242); cr.stroke()
    pencil(cr, 1.4, 0.35)
    for yy in range(14, 232, 22): wob_line(cr, 646, yy, 994, yy, yy, 0.8)
    cr.stroke()
    for xx in range(670, 1000, 46): cr.move_to(xx, -10); cr.line_to(xx, 232)
    cr.stroke()
    # podium shell + floor slabs
    cr.set_source_rgba(0.99, 0.98, 0.95, 0.75); cr.rectangle(BX0, 232, BX1 - BX0, 998); cr.fill()
    pencil(cr, 4.0, 0.9); wob_line(cr, BX0, 232, BX0, 1230, 1); wob_line(cr, BX1, 232, BX1, 1230, 2); cr.stroke()
    for i, f in enumerate(FLOORS):
        pencil(cr, 5.0 if i == 0 else 3.4, 0.85); wob_line(cr, BX0 - 30, f[3], SHX1 + 20, f[3], i * 3); cr.stroke()
    pencil(cr, 5.0, 0.9); wob_line(cr, 0, 1230, W, 1230, 9); cr.stroke()
    # L2 galleries: paid, hatched
    pencil(cr, 1.6, 0.25)
    for xx in range(BX0 - 160, BX1, 26): cr.move_to(max(BX0, xx), 410 + max(0, BX0 - xx)); cr.line_to(min(BX1, xx + 150), 560 - max(0, xx + 150 - BX1))
    cr.stroke()
    # G: the Grand Stair (big stepped seating), drawn as steps falling to the right
    pencil(cr, 3.0, 0.75); x, y = 470, 600
    for k in range(7): cr.move_to(x, y); cr.line_to(x + 52, y); cr.line_to(x + 52, y + 19); x += 52; y += 19
    cr.stroke()
    # LG Mediatheque: screen booths outline
    pencil(cr, 2.6, 0.7)
    for k in range(4): cr.rectangle(500 + k * 92, 790, 72, 50)
    cr.stroke()
    # B2 Found Space: cavern arch hugging the tunnel line
    pencil(cr, 3.0, 0.7); cr.move_to(BX0 + 20, 1230); cr.curve_to(BX0 + 120, 1080, BX1 - 120, 1080, BX1 - 20, 1230); cr.stroke()
    # Airport Express tunnel in the ground (art), strata hatch
    pencil(cr, 1.4, 0.28)
    for yy in range(1450, H, 60): wob_line(cr, 0, yy, W, yy + 8, yy, 3)
    cr.stroke()
    cr.set_source_rgba(0.98, 0.96, 0.9, 1); B.rrect(cr, -20, 1590, W + 40, 150, 70); cr.fill()
    pencil(cr, 4.0, 0.8); B.rrect(cr, -20, 1590, W + 40, 150, 70); cr.stroke()
    # lift shaft
    cr.set_source_rgba(0.93, 0.92, 0.88, 1); cr.rectangle(SHX0, 232, SHX1 - SHX0, 998); cr.fill()
    pencil(cr, 3.0, 0.8); cr.rectangle(SHX0, 232, SHX1 - SHX0, 998); cr.stroke()
    pencil(cr, 1.2, 0.4); cr.move_to(SHX0 + 40, 232); cr.line_to(SHX0 + 40, 1230); cr.stroke()
    s.flush(); _cache['static'] = s; return s


def tree(cr, x, y, s, t, ph):
    sw = 3 * math.sin(t * 1.6 + ph)
    pencil(cr, 3, 0.8); cr.move_to(x, y); cr.line_to(x + sw * 0.3, y - 40 * s); cr.stroke()
    cr.set_source_rgba(*rgb(SK['green'], 0.95)); cr.arc(x + sw, y - 62 * s, 34 * s, 0, 2 * math.pi); cr.fill_preserve()
    pencil(cr, 2.6, 0.75); cr.stroke()


def fig(cr, x, y, t, walking=True, s=1.0):
    """faceless pencil visitor; feet at y"""
    ph = t * 7 if walking else 0; sw = 0.45 * math.sin(ph)
    pencil(cr, 4 * s, 0.9)
    hip = (x, y - 44 * s); cr.move_to(*hip); cr.line_to(x + 20 * s * math.sin(sw), y); cr.move_to(*hip); cr.line_to(x - 20 * s * math.sin(sw), y)
    cr.move_to(*hip); cr.line_to(x, y - 92 * s); cr.stroke()
    cr.set_source_rgba(0.12, 0.18, 0.30, 1); B.rrect(cr, x - 13 * s, y - 96 * s, 26 * s, 54 * s, 10 * s); cr.fill()
    pencil(cr, 4 * s, 0.9); cr.move_to(x, y - 86 * s); cr.line_to(x - 18 * s * math.sin(sw), y - 54 * s); cr.move_to(x, y - 86 * s); cr.line_to(x + 18 * s * math.sin(sw), y - 54 * s); cr.stroke()
    cr.set_source_rgba(0.98, 0.93, 0.85, 1); cr.arc(x, y - 112 * s, 15 * s, 0, 2 * math.pi); cr.fill_preserve(); pencil(cr, 3 * s, 0.9); cr.stroke()


def label_img(self, en, zh, lit, key):
    k = ('lab', key, lit)
    if k not in _cache:
        col = SK['ink'] if lit else (110, 110, 118)
        a = self._hl(en, 54, col, 470); b = B.fit_img(zh, 'zh', 40, SK['teal'] if lit else (120, 120, 128), 470)
        im = L.stack([a, b], gap=2, align='l'); im.info['inner'] = (0, 0, im.width, im.height); _cache[k] = im
    return _cache[k]


def stamp_img(txt, col, size=46, rot=-8):
    k = ('stamp', txt, col, size)
    if k not in _cache:
        f = B.font('black', size); tw = int(f.getlength(txt)) + 36; th = size + 26
        im = Image.new('RGBA', (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((3, 3, tw - 4, th - 4), radius=12, outline=col + (235,), width=6)
        d.text((tw / 2, th / 2), txt, font=f, fill=col + (235,), anchor='mm')
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC); bb = im.getbbox(); im.info['inner'] = (bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]); _cache[k] = im
    return _cache[k]


def draw_section(self, fr, t, dim=0.0):
    cr = fr.cr; tm = times(self)
    cr.set_source_surface(static_layer(self), 0, 0); cr.paint()
    # drifting clouds, a ferry on the harbour, trees swaying on the roof garden
    for i, (cx, cy, sp) in enumerate(((180, 110, 14), (520, 60, 9), (860, 150, 11))):
        x = (cx + sp * t) % (W + 300) - 150
        cr.set_source_rgba(1, 1, 1, 0.85)
        for dx, dy, rr in ((0, 0, 34), (36, -12, 40), (74, 0, 30)): cr.arc(x + dx, cy + dy, rr, 0, 2 * math.pi); cr.fill()
    bx = 40 + (t * 18) % 120
    pencil(cr, 2.4, 0.6); cr.move_to(bx, 330); cr.line_to(bx + 60, 330); cr.line_to(bx + 50, 342); cr.line_to(bx + 8, 342); cr.close_path(); cr.stroke()
    for i, x in enumerate((500, 575, 650, 725)): tree(cr, x, 404, 0.9 + 0.1 * (i % 2), t, i)
    # lit floors: gold wash grows from the lift side
    for i, f in enumerate(FLOORS):
        a = lit_at(self, i)
        if t >= a:
            k = ease((t - a) / 0.45); x1 = BX1 - (BX1 - BX0 - 8) * k
            cr.set_source_rgba(*rgb(GOLD, 0.34)); cr.rectangle(x1, f[3] + 4, BX1 - 4 - x1, f[4] - f[3] - 8); cr.fill()
    # Mediatheque screens flicker once the floor is lit
    if t >= tm['med']:
        for k in range(4):
            v = 0.5 + 0.5 * math.sin(t * 3 + k * 1.9)
            cr.set_source_rgba(0.45 + 0.3 * v, 0.6, 0.85 - 0.2 * v, 0.85); cr.rectangle(504 + k * 92, 794, 64, 42); cr.fill()
    # Airport Express train running through the tunnel (loops)
    tx = (t * 420) % (W + 900) - 700
    cr.set_source_rgba(0.85, 0.88, 0.92, 1); B.rrect(cr, tx, 1615, 640, 100, 40); cr.fill_preserve(); pencil(cr, 3.4, 0.85); cr.stroke()
    for k in range(8): cr.rectangle(tx + 40 + k * 72, 1640, 46, 34)
    pencil(cr, 2.2, 0.7); cr.stroke()
    # lift car with a visitor inside
    ly = lift_target(self, t)
    cr.set_source_rgba(*rgb(GOLD, 1)); B.rrect(cr, SHX0 + 6, ly - 62, SHX1 - SHX0 - 12, 124, 8); cr.fill_preserve(); pencil(cr, 3, 0.9); cr.stroke()
    pencil(cr, 1.6, 0.6); cr.move_to(SHX0 + 40, 232); cr.line_to(SHX0 + 40, ly - 62); cr.stroke()
    fig(cr, SHX0 + 40, ly + 52, t, walking=False, s=0.62)
    # visitors on lit floors (all above y 1150)
    if t >= tm['stair']: fig(cr, 720 + 30 * math.sin(t * 0.8), 700, t, False, 0.8)
    if t >= tm['roof']: fig(cr, 470 + ((t - tm['roof']) * 40) % 260, 404, t, True, 0.8)
    if dim > 0: cr.set_source_rgba(*rgb(SK['paper'], 0.55 * dim)); cr.rectangle(0, 0, W, H); cr.fill()


def section_labels(self, fr, t, alpha=1.0):
    tm = times(self)
    for i, f in enumerate(FLOORS):
        a = lit_at(self, i); lit = t >= a
        yc = (f[3] + f[4]) / 2 + (-20 if i == 0 else 0)
        # floor badge
        cr = fr.cr; cr.set_source_rgba(*rgb(GOLD if lit else (225, 222, 214), alpha)); cr.arc(108, yc, 34, 0, 2 * math.pi); cr.fill_preserve(); pencil(cr, 3, 0.85 * alpha); cr.stroke()
        bi = B.fit_img(f[0], 'black', 40, SK['ink'], 58); fr.put(bi, 108, yc, alpha, anchor='mm', tag='floor_no')
        if i == 1:
            fr.put(label_img(self, f[1], f[2], False, i), 170, yc - 46, alpha, tag='floor_label')
            fr.put(stamp_img('HK$190', SK['red'], 44, 6), 640, yc - 6, alpha, anchor='mm', tag='paid_tag')
            continue
        if i == 4: continue                       # B1 is named inside the B2 label line and on its own badge
        if lit or t >= 3.0:
            fr.put(label_img(self, f[1], f[2], lit, i), 170, yc - (66 if i == 0 else 70 if i == 5 else 46), alpha, tag='floor_label')
        if lit:
            u = (t - a) / 0.18; sc_ = 1.0 + 0.8 * max(0.0, 1 - u)
            fr.put(stamp_img('FREE', (30, 120, 70), 50, -8), 780 if i != 3 else 800, yc - (20 if i == 0 else 0), alpha * min(1, u + 0.2), anchor='mm', tag='free_stamp', scale=1.0 + 0.25 * max(0.0, 1 - u))
    if t >= tm['b1']:
        u = (t - tm['b1']) / 0.18
        fr.put(stamp_img('FREE', (30, 120, 70), 50, -8), 780, 970, alpha * min(1, u + 0.2), anchor='mm', tag='free_stamp', scale=1.0 + 0.25 * max(0.0, 1 - u))
        fr.put(label_img(self, 'B1', 'B1層', True, 4), 170, 924, alpha, tag='floor_label')


def card(cr, x, y, w, h, k):
    cr.set_source_rgba(0.2, 0.14, 0.06, 0.2 * k); cr.rectangle(x + 8, y + 12, w, h); cr.fill()
    cr.set_source_rgba(*rgb((253, 250, 242), 0.98 * k)); cr.rectangle(x, y, w, h); cr.fill()
    pencil(cr, 3, 0.8 * k); cr.rectangle(x, y, w, h); cr.stroke()
    cr.set_source_rgba(*rgb(SK['tape'], 0.92 * k)); cr.save(); cr.translate(x + w / 2, y + 4); cr.rotate(math.radians(-2)); cr.rectangle(-80, -20, 160, 38); cr.fill(); cr.restore()


def hours_card(self, fr, t, k):
    tm = times(self); cr = fr.cr; x0, y0, w, h = 90, 250, 800, 900
    yy = y0 - 60 * (1 - k)
    cr.set_source_rgba(*rgb(SK['ink'], 0.7 * k)); cr.set_line_width(3); cr.move_to(x0 + 160, 0); cr.line_to(x0 + 160, yy); cr.move_to(x0 + w - 160, 0); cr.line_to(x0 + w - 160, yy); cr.stroke()
    card(cr, x0, yy, w, h, k)
    fr.put(self._hl('OPEN', 110, SK['ink'], 400), x0 + 50, yy + 40, k, tag='hours_title')
    fr.put(B.fit_img('開放時間', 'zh', 50, SK['teal'], 300), x0 + w - 50, yy + 76, k, anchor='rt', tag='hours_title_zh')
    days = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; zh = '一二三四五六日'
    dw = (w - 100 - 6 * 10) / 7
    for i, dname in enumerate(days):
        dx = x0 + 50 + i * (dw + 10); dy = yy + 200; on = i != 0
        cr.set_source_rgba(*rgb(SK['teal'] if on else (222, 214, 204), k)); B.rrect(cr, dx, dy, dw, 120, 14); cr.fill()
        fr.put(B.fit_img(dname, 'black', 30, (255, 255, 255) if on else (130, 120, 120), dw - 8), dx + dw / 2, dy + 36, k, anchor='mm', tag='day')
        fr.put(B.fit_img(zh[i], 'zh', 34, (255, 255, 255) if on else (130, 120, 120), dw - 8), dx + dw / 2, dy + 86, k, anchor='mm', tag='day_zh')
        if not on:
            cr.set_source_rgba(*rgb(SK['red'], k)); cr.set_line_width(7); cr.move_to(dx + 6, dy + 6); cr.line_to(dx + dw - 6, dy + 114); cr.stroke()
    rows = [('Tue–Sun  10:00–18:00', '星期二至日 10:00–18:00', SK['ink']), ('Fri till 22:00', '星期五至晚上10時', SK['ink']),
            ('Mon closed', '星期一休館', SK['red']), ('Last entry 30 min before close', '閉館前30分鐘停止入場', (80, 80, 90))]
    ry = yy + 360
    for i, (en, zh_, col) in enumerate(rows):
        kk = ease((t - tm['hours'] - 0.3 - 0.25 * i) / 0.3) * k
        fr.put(self._hl(en, 58 if i < 3 else 46, col, 700), x0 + 50, ry, kk, tag='hours_row')
        fr.put(B.fit_img(zh_, 'zh', 40, SK['teal'] if col != SK['red'] else SK['red'], 700), x0 + 50, ry + (66 if i < 3 else 54), kk, tag='hours_row_zh')
        ry += 122 if i < 3 else 110
    if t >= tm['fri']:
        u = (t - tm['fri']) / 0.18
        fr.put(stamp_img('4 DEC: 18:00', SK['red'], 46, -6), x0 + w - 215, yy + 548, k * min(1, u + 0.2), anchor='mm', tag='fri_stamp', scale=1.0 + 0.25 * max(0.0, 1 - u))
        if t >= tm['fri'] + 0.5:
            fr.put(B.fit_img('12月4日 18:00閉館', 'zh', 40, SK['red'], 330), x0 + w - 215, yy + 622, k * ease((t - tm['fri'] - 0.5) / 0.3), anchor='mm', tag='fri_zh')


def exit_card(self, fr, t, k):
    tm = times(self); cr = fr.cr; x0, y0, w, h = 90, 250, 800, 900; u = t - tm['exit']
    card(cr, x0, y0, w, h, k)
    # generic station sign (not the MTR logo): yellow exit tag
    cr.set_source_rgba(*rgb(GOLD, k)); B.rrect(cr, x0 + 50, y0 + 50, 300, 150, 20); cr.fill_preserve(); pencil(cr, 3, 0.9 * k); cr.stroke()
    fr.put(B.fit_img('Exit E4', 'black', 64, SK['ink'], 270), x0 + 200, y0 + 125, k, anchor='mm', tag='exit_tag')
    fr.put(self._hl('Kowloon Station', 56, SK['ink'], 400), x0 + 380, y0 + 60, k, tag='exit_title')
    fr.put(B.fit_img('九龍站 E4出口', 'zh', 44, SK['teal'], 400), x0 + 380, y0 + 136, k, tag='exit_title_zh')
    # dotted walk: station (top left) down Nga Cheung Rd, round to Museum Dr and the M+ block (bottom right)
    pts = [(x0 + 140, y0 + 270), (x0 + 140, y0 + 560), (x0 + 300, y0 + 650), (x0 + 600, y0 + 650), (x0 + 660, y0 + 600)]
    pl = B.smooth(pts, 6); f = ease((u - 0.2) / 2.6)
    sub = B.sub_path(pl, f)
    if len(sub) > 1:
        cr.set_source_rgba(*rgb(SK['red'], k)); cr.set_line_width(9); cr.set_dash([2, 22]); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(*sub[0]); [cr.line_to(*p) for p in sub[1:]]; cr.stroke(); cr.set_dash([])
    cr.set_source_rgba(0.80, 0.80, 0.78, k); cr.rectangle(x0 + 640, y0 + 420, 110, 160); cr.fill_preserve(); pencil(cr, 3, 0.85 * k); cr.stroke()
    fr.put(B.fit_img('M+', 'black', 44, SK['ink'], 100), x0 + 695, y0 + 500, k, anchor='mm', tag='exit_mplus')
    (px, py), _ = B.point_at(pl, f); fig(cr, px, py + 10, t, walking=f < 0.99, s=0.8)
    fr.put(self._hl('Nga Cheung Rd → Museum Dr', 50, SK['ink'], 700), x0 + 50, y0 + 700, ease((u - 0.9) / 0.3) * k, tag='exit_row')
    fr.put(B.fit_img('雅翔道 → 博物館道', 'zh', 40, SK['teal'], 700), x0 + 50, y0 + 762, ease((u - 0.9) / 0.3) * k, tag='exit_row_zh')
    fr.put(self._hl('10–15 min walk', 60, SK['red'], 700), x0 + 50, y0 + 820, ease((u - 1.7) / 0.3) * k, tag='exit_row')


def scene_section(self, fr, t, sc):
    tm = times(self)
    dim = ease((t - tm['hours'] + 0.1) / 0.35)
    draw_section(self, fr, t, dim)
    if dim < 0.98: section_labels(self, fr, t, 1 - dim)
    if t >= tm['hours'] - 0.1:
        kh = min(ease((t - tm['hours'] + 0.1) / 0.35), ease((tm['exit'] - t) / 0.25))
        if kh > 0: hours_card(self, fr, t, kh)
    if t >= tm['exit'] - 0.1:
        ke = ease((t - tm['exit'] + 0.1) / 0.3)
        exit_card(self, fr, t, ke)


def scene_summary(self, fr, t, sc):
    draw_section(self, fr, t, 0.3)
    cr = fr.cr; u = t - sc['t0']; k = ease(u / 0.4)
    x0, w, y0, y1 = 70, 830, 240, 1400; h = y1 - y0
    card(cr, x0, y0, w, h, k)
    fr.put(self._hl(sc['title_en'], 84, SK['ink'], 520), x0 + 46, y0 + 40, k, tag='sum_title')
    fr.put(B.fit_img(sc['title_zh'], 'zh', 50, SK['teal'], 260), x0 + w - 36, y0 + 64, k, anchor='rt', tag='sum_title_zh')
    rows = sc['rows']; top = y0 + 190; rh = (h - 190 - 130) / len(rows)
    for i, r in enumerate(rows):
        ry = top + i * rh; kk = ease((u - 0.15 - i * 0.12) / 0.35) * k
        cr.set_source_rgba(*rgb(SK['ink'], 0.15 * kk)); cr.rectangle(x0 + 46, ry - 8, w - 92, 3); cr.fill()
        vi = self._hl(r['value'], 66, SK['red'] if r.get('col') == 'red' else SK['ink'], 300) if r.get('value') else None
        lw = w - 92 - (vi.width + 20 if vi else 0)
        fr.put(self._hl(r['en'], 50, SK['ink'], lw), x0 + 46, ry + 6, kk, tag='sum_row')
        fr.put(B.fit_img(r['zh'], 'zh', 40, SK['teal'], lw), x0 + 46, ry + 72, kk, tag='sum_row_zh')
        if vi: fr.put(vi, x0 + w - 36, ry + rh / 2 - 8, kk, anchor='rm', tag='sum_val')
    if sc.get('foot'): fr.put(B.fit_img(sc['foot'], 'semi', 30, (90, 90, 100), w - 100), x0 + 46, y1 - 118, k, tag='sum_foot')
    ph = self.job['photos'][0]
    line = f"Sketch from photo by {ph['author']}, {ph['licence']}, {ph.get('platform', 'Wikimedia Commons')}"
    fr.put(B.fit_img(line, 'semi', 26, (70, 70, 80), w - 100), x0 + 46, y1 - 70, k, tag='photo_credit', essential=False)


_orig_phrases = B.Reel.build_phrases


def build_phrases(self):
    """template chunks, then any chunk over 34 characters is split once more (at a comma or near the middle)"""
    _orig_phrases(self)
    SMALL = {'a', 'an', 'the', 'of', 'or', 'and', 'on', 'at', 'for', 'to', 'in', 'is', 'your', 'about', 'with', 'it'}
    out = []; i = 0
    for txt, a, b, zh in self.phrases:
        toks = txt.split(); seg = self.words[i:i + len(toks)]; i += len(toks)
        if len(txt) <= 34 or len(toks) < 4: out.append((txt, a, b, zh)); continue
        best = min(range(2, len(toks) - 1), key=lambda k: abs(len(' '.join(toks[:k])) - len(txt) / 2) / 6 - (2 if toks[k - 1][-1] in ',;:' else 0) + (3 if toks[k - 1].lower() in SMALL else 0))
        out.append((' '.join(toks[:best]), seg[0][1], seg[best - 1][2], zh)); out.append((' '.join(toks[best:]), seg[best][1], seg[-1][2], zh))
    self.phrases = out


B.Reel.build_phrases = build_phrases
L.SketchReel.scene_section = scene_section
L.SketchReel.scene_summary = scene_summary

if __name__ == '__main__':
    cmd = sys.argv[2] if len(sys.argv) > 2 else 'render'
    R = L.SketchReel(D)
    if cmd == 'stills': R.stills([float(x) for x in sys.argv[3].split(',')])
    else: R.render()
