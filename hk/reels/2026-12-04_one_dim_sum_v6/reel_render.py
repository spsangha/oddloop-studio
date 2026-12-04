#!/usr/bin/env python3
"""HK Unlocked 2026-12-04 One Dim Sum (Prince Edward): the unchanged v6 map_day template (OSM route Exit A -> Tung Choi
Street corner), plus reel-local pieces drawn in code:
  'ticksheet'  NEW: the paper dim sum order sheet on a red tablecloth; a pencil tick lands on each dish with its price,
               a bamboo steamer drops onto the stack for each tick, then HK$209 splits into four HK$52 shares as four
               pairs of chopsticks drop in
  'shopfront'  the drawn shopfront (no photo, no logo) with a faceless queue that shuffles forward, a clock ticking past
               8 pm and the open-till-11 sign; the caveat is a full-size card
  'summary'    full-height end card (x 70-900, y 240-1360) over the map
  price pin    caveat rows drawn at 44 px (3 Dec note: the caveat was ~36 px)
  captions     any caption chunk over 34 characters is split in two at full size (lead note 2 Dec)
usage: python3 reel_render.py <reel_dir> [stills t1,t2,...]"""
import os, sys, math
D = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(__file__))
for cand in (os.path.join(D, '..', '..', '_template_v6'), os.path.join(D, '..', '_template_v6'), '/tmp/oddloop-studio/hk/_template_v6'):
    if os.path.exists(os.path.join(cand, 'build.py')): sys.path.insert(0, os.path.abspath(cand)); break
import build as B
import cairo

C = B.C; ease = B.ease; rgb = B.rgb; back = B.back
W, H = 1080, 1920
CLOTH = (128, 30, 40); PAPER = (251, 247, 234); PENCIL = (60, 60, 70); BAMBOO = (214, 170, 98); BAMBOO_D = (160, 116, 58)
DISHES = [('薄皮鮮蝦餃', 'Har gow', 42), ('蟹皇蒸燒賣', 'Crab roe siu mai', 36), ('香煎蘿蔔糕', 'Pan-fried turnip cake', 24),
          ('酸甜炸雲吞', 'Sweet-and-sour fried wonton', 26), ('豉汁蒸排骨', 'Black bean spare ribs', 27), ('菜乾咸骨粥', 'Pork bone congee', 26)]
TEA = 28                                    # HK$7 tea x 4 people
TOTAL = sum(d[2] for d in DISHES) + TEA     # 209
SX0, SX1, SY0 = 84, 800, 282                # order sheet
RY0, RH = 398, 104                          # first dish row, row height
TICK0, TICK_DT = 0.35, 0.38                 # first tick (s into the scene), spacing


def tablecloth(cr, t):
    cr.set_source_rgba(*rgb(CLOTH)); cr.paint()
    cr.set_source_rgba(1, 1, 1, 0.10)
    for x in range(0, W, 64): cr.rectangle(x, 0, 30, H)
    cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.07)
    for y in range(0, H, 64): cr.rectangle(0, y, W, 30)
    cr.fill()


def steamer(cr, cx, cy, w, h, lid=True):
    """one bamboo steamer seen from the side (art only)"""
    cr.set_source_rgba(0, 0, 0, 0.22); cr.save(); cr.translate(cx, cy + h / 2 + 4); cr.scale(1, 0.18); cr.arc(0, 0, w / 2, 0, 2 * math.pi); cr.restore(); cr.fill()
    cr.set_source_rgba(*rgb(BAMBOO)); B.rrect(cr, cx - w / 2, cy - h / 2, w, h, 10); cr.fill()
    cr.set_source_rgba(*rgb(BAMBOO_D)); cr.set_line_width(3)
    for k in (0.3, 0.62): cr.move_to(cx - w / 2 + 4, cy - h / 2 + h * k); cr.line_to(cx + w / 2 - 4, cy - h / 2 + h * k); cr.stroke()
    for k in range(1, 7): x = cx - w / 2 + w * k / 7; cr.move_to(x, cy - h / 2 + 4); cr.line_to(x, cy + h / 2 - 4); cr.stroke()
    cr.set_line_width(4); B.rrect(cr, cx - w / 2, cy - h / 2, w, h, 10); cr.stroke()


def steam(cr, x, y, t, a=0.55):
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_width(7)
    for k in range(3):
        ph = (t * 0.8 + k / 3) % 1.0; yy = y - ph * 150; xx = x - 40 + k * 40
        cr.set_source_rgba(1, 1, 1, a * (1 - ph))
        cr.move_to(xx, yy); cr.curve_to(xx + 16, yy - 25, xx - 16, yy - 50, xx, yy - 75); cr.stroke()


def chopsticks(cr, x, y, ang):
    cr.save(); cr.translate(x, y); cr.rotate(ang); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for dx in (-9, 9):
        cr.set_source_rgba(0.12, 0.08, 0.06, 0.3); cr.set_line_width(11); cr.move_to(dx + 4, -128); cr.line_to(dx * 0.4 + 4, 132); cr.stroke()
        cr.set_source_rgba(0.93, 0.86, 0.70, 1); cr.set_line_width(10); cr.move_to(dx, -130); cr.line_to(dx * 0.4, 130); cr.stroke()
        cr.set_source_rgba(*rgb(C['coral'])); cr.set_line_width(10); cr.move_to(dx, -130); cr.line_to(dx * 0.88, -96); cr.stroke()
    cr.restore()


def tick(cr, x, y, u):
    """pencil tick drawn on over 0.25 s"""
    u = max(0.0, min(1.0, u / 0.25))
    if u <= 0: return
    p = [(x, y + 6), (x + 16, y + 26), (x + 46, y - 22)]
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_source_rgba(*rgb(PENCIL, 0.92)); cr.set_line_width(8)
    cr.move_to(*p[0])
    if u < 0.4: k = u / 0.4; cr.line_to(p[0][0] + (p[1][0] - p[0][0]) * k, p[0][1] + (p[1][1] - p[0][1]) * k)
    else:
        cr.line_to(*p[1]); k = (u - 0.4) / 0.6; cr.line_to(p[1][0] + (p[2][0] - p[1][0]) * k, p[1][1] + (p[2][1] - p[1][1]) * k)
    cr.stroke()


def scene_ticksheet(self, fr, t, sc):
    cr = fr.cr; u = t - sc['t0']; k = ease(u / 0.3)
    tablecloth(cr, t)
    # teacup + pot (art) bottom left, under the caption band
    cr.set_source_rgba(0.96, 0.96, 0.93, 1); cr.arc(210, 1620, 110, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(0.55, 0.34, 0.16, 1); cr.arc(210, 1620, 84, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.25); cr.arc(180, 1590, 26, 0, 2 * math.pi); cr.fill()
    steam(cr, 210, 1520, t, 0.35)
    # the sheet
    y1 = 1240; cr.set_source_rgba(0, 0, 0, 0.28); B.rrect(cr, SX0 + 10, SY0 + 16, SX1 - SX0, y1 - SY0, 18); cr.fill()
    cr.set_source_rgba(*rgb(PAPER)); B.rrect(cr, SX0, SY0, SX1 - SX0, y1 - SY0, 18); cr.fill()
    cr.set_source_rgba(*rgb(C['teal'])); B.rrect(cr, SX0, SY0, SX1 - SX0, 100, 18); cr.fill(); cr.rectangle(SX0, SY0 + 60, SX1 - SX0, 40); cr.fill()
    fr.put(B.fit_img('Order sheet', 'black', 50, (255, 255, 255), 380), SX0 + 30, SY0 + 22, 1.0, tag='sheet_title')
    fr.put(B.fit_img('點心紙', 'zh', 50, C['gold'], 260), SX1 - 30, SY0 + 20, 1.0, anchor='rt', tag='sheet_title_zh')
    n_ticked = 0
    for i, (zh, en, p) in enumerate(DISHES):
        ry = RY0 + i * RH
        cr.set_source_rgba(*rgb(C['ink'], 0.16)); cr.rectangle(SX0 + 24, ry + RH - 8, SX1 - SX0 - 48, 2); cr.fill()
        cr.set_source_rgba(*rgb(C['ink'], 0.85)); cr.set_line_width(4); cr.rectangle(SX0 + 30, ry + 22, 48, 48); cr.stroke()
        ut = u - (TICK0 + i * TICK_DT); on = ut > 0
        if on: n_ticked += 1; cr.set_source_rgba(*rgb(C['gold'], 0.28 * ease(ut / 0.2))); cr.rectangle(SX0 + 96, ry + 4, SX1 - SX0 - 112, RH - 16); cr.fill()
        tick(cr, SX0 + 32, ry + 46, ut)
        fr.put(B.fit_img(zh, 'zh', 44, C['ink'], 330), SX0 + 104, ry + 0, 1.0, tag='sheet_row_zh')
        fr.put(B.fit_img(en, 'xb', 36, C['teal'], 440), SX0 + 104, ry + 56, 1.0, tag='sheet_row')
        fr.put(B.fit_img(f'HK${p}', 'black', 50, C['ink'] if on else C['mute'], 200), SX1 - 28, ry + RH / 2 - 4, 1.0, anchor='rm', tag='sheet_price')
    # tea line
    ty = RY0 + 6 * RH; tu = u - (TICK0 + 6 * TICK_DT)
    fr.put(B.fit_img('茶錢', 'zh', 44, C['ink'], 120), SX0 + 104, ty + 0, 1.0, tag='sheet_row_zh')
    fr.put(B.fit_img('Tea, HK$7 × 4 people', 'xb', 36, C['teal'], 440), SX0 + 104, ty + 56, 1.0, tag='sheet_row')
    fr.put(B.fit_img(f'HK${TEA}', 'black', 50, C['ink'] if tu > 0 else C['mute'], 200), SX1 - 28, ty + 36, 1.0, anchor='rm', tag='sheet_price')
    cr.set_source_rgba(*rgb(C['ink'], 0.85)); cr.set_line_width(4); cr.rectangle(SX0 + 30, ty + 12, 48, 48); cr.stroke(); tick(cr, SX0 + 32, ty + 36, tu)
    # total band: HK$209 then the split
    su = u - (TICK0 + 7 * TICK_DT + 0.15)
    if su > 0:
        kk = back(min(1.0, su / 0.35)); by = 1136
        cr.set_source_rgba(*rgb(C['gold'])); B.rrect(cr, SX0 + 20, by, SX1 - SX0 - 40, 92, 22); cr.fill()
        txt = f'HK${TOTAL} ÷ 4 ≈ HK$52 each' if su > 0.55 else f'Total HK${TOTAL}'
        fr.put(B.fit_img(txt, 'black', 56, C['ink'], SX1 - SX0 - 80), (SX0 + SX1) / 2, by + 46, 1.0, anchor='mm', tag='sheet_total', scale=0.9 + 0.1 * kk)
    # steamer stack on the right: one per ticked dish, dropping in (art only)
    for j in range(n_ticked):
        du = u - (TICK0 + j * TICK_DT); drop = (1 - eout_(min(1.0, du / 0.3))) * 260
        steamer(cr, 942, 1166 - j * 72 - drop, 168, 70)
    if n_ticked: steam(cr, 942, 1166 - (n_ticked - 1) * 72 - 40, t)
    # four pairs of chopsticks drop in with the split (art, under the caption band)
    if su > 0.55:
        for j in range(4):
            cu = su - 0.55 - j * 0.12
            if cu <= 0: continue
            yy = 1640 - (1 - eout_(min(1.0, cu / 0.3))) * 400
            chopsticks(cr, 440 + j * 150, yy, -0.25 + j * 0.06)


def eout_(u): return 1 - (1 - max(0.0, min(1.0, u))) ** 3


def figure(cr, x, y, t, col, ph, s=1.0):
    """faceless queue figure (feet at y), gentle sway"""
    sw = math.sin(t * 2.2 + ph) * 3
    cr.save(); cr.translate(x + sw * 0.3, y); cr.scale(s, s)
    cr.set_source_rgba(0, 0, 0, 0.2); cr.save(); cr.scale(1, 0.3); cr.arc(0, 0, 34, 0, 2 * math.pi); cr.restore(); cr.fill()
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_width(14); cr.set_source_rgba(*rgb(C['ink']))
    for dx in (-10, 10): cr.move_to(dx, -60); cr.line_to(dx, -4); cr.stroke()
    cr.set_source_rgba(*rgb(col)); B.rrect(cr, -28, -150, 56, 96, 24); cr.fill()
    cr.set_source_rgba(*rgb((246, 226, 200))); cr.arc(sw * 0.4, -176, 22, 0, 2 * math.pi); cr.fill()
    cr.set_line_width(3); cr.set_source_rgba(*rgb(C['ink'], 0.8)); cr.arc(sw * 0.4, -176, 22, 0, 2 * math.pi); cr.stroke()
    cr.set_source_rgba(*rgb(C['ink'])); cr.arc(sw * 0.4, -180, 22.5, math.pi * 1.05, math.pi * 1.95); cr.fill()
    cr.restore()


def shop_static(self):
    if getattr(self, '_shop', None): return self._shop
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(sf)
    cr.set_source_rgba(*rgb((222, 204, 170))); cr.rectangle(0, 0, W, 440); cr.fill()                 # tenement facade
    for r in range(3):
        for c in range(5):
            x = 40 + c * 206; y = 12 + r * 132
            cr.set_source_rgba(*rgb((120, 140, 150))); cr.rectangle(x, y, 150, 98); cr.fill()
            cr.set_source_rgba(*rgb((255, 236, 180) if (r * 5 + c) % 3 == 0 else (170, 196, 206))); cr.rectangle(x + 8, y + 8, 134, 82); cr.fill()
            cr.set_source_rgba(*rgb((90, 100, 106))); cr.set_line_width(4); cr.move_to(x + 75, y + 8); cr.line_to(x + 75, y + 90); cr.stroke()
            if (r + c) % 2 == 0: cr.set_source_rgba(*rgb((236, 236, 230))); cr.rectangle(x + 150, y + 54, 46, 40); cr.fill()   # AC box
    cr.set_source_rgba(*rgb((150, 30, 34))); cr.rectangle(0, 470, W, 112); cr.fill()                   # sign board
    cr.set_source_rgba(*rgb(C['gold'])); cr.set_line_width(6); cr.rectangle(14, 480, W - 28, 92); cr.stroke()
    for i in range(14):                                                                                  # awning, scalloped
        x = i * 80; cr.set_source_rgba(*rgb((120, 22, 30) if i % 2 else (236, 228, 214))); cr.rectangle(x, 582, 80, 50); cr.fill()
        cr.arc(x + 40, 632, 36, 0, math.pi); cr.fill()
    cr.set_source_rgba(*rgb((255, 222, 150))); cr.rectangle(30, 690, 1020, 460); cr.fill()            # warm window
    for tx in (170, 470, 770):                                                                           # tables + steamers inside
        cr.set_source_rgba(*rgb((196, 150, 96))); cr.save(); cr.translate(tx, 1020); cr.scale(1, 0.32); cr.arc(0, 0, 110, 0, 2 * math.pi); cr.restore(); cr.fill()
        cr.rectangle(tx - 8, 1020, 16, 110); cr.fill()
        for s in range(2): steamer(cr, tx - 30 + s * 60, 990 - s * 4, 56, 28)
    cr.set_source_rgba(*rgb((90, 60, 40))); cr.set_line_width(10); cr.rectangle(30, 690, 1020, 460); cr.stroke()
    cr.set_source_rgba(*rgb((170, 170, 172))); cr.rectangle(0, 1150, W, H - 1150); cr.fill()          # pavement
    cr.set_source_rgba(*rgb((120, 120, 124))); cr.set_line_width(3)
    for x in range(0, W + 1, 90): cr.move_to(x, 1150); cr.line_to(x - 40, H); cr.stroke()
    for y in range(1150, H, 90): cr.move_to(0, y); cr.line_to(W, y); cr.stroke()
    cr.set_source_rgba(*rgb((210, 200, 70))); cr.rectangle(0, 1820, W, 22); cr.fill()                 # kerb line
    self._shop = sf; return sf


def scene_shopfront(self, fr, t, sc):
    cr = fr.cr; u = t - sc['t0']; k = ease(u / 0.3)
    cr.set_source_surface(shop_static(self), 0, 0); cr.paint()
    fr.put(B.fit_img('一點心', 'zh', 72, C['gold'], 420), 540, 526, 1.0, anchor='mm', tag='shop_sign', essential=False)
    # the queue shuffles one place toward the door every 1.3 s (door on the right); feet at y 1140 (figures above y 1150)
    cols = [C['teal'], C['coral'], (90, 110, 170), C['gold'], (110, 150, 90), (170, 90, 140), C['teal']]
    step = u / 1.3; n = int(step); f = eout_((step - n) / 0.4)     # 0..1 shuffle inside each 1.3 s beat
    for i in range(7):
        x = 860 - i * 118 + 40 * (n + f) / 4 + 9 * math.sin((u + i * 0.4) * 1.6)
        figure(cr, x, 1140, t, cols[i], i * 1.3, 0.92)
    # clock card (top left): hands sweep from 7:52 to past 8:00
    ck = back(min(1.0, u / 0.4))
    x0, y0 = 84, 704
    cr.set_source_rgba(0, 0, 0, 0.2 * k); B.rrect(cr, x0 + 6, y0 + 10, 400, 240, 28); cr.fill()
    cr.set_source_rgba(*rgb(C['card'], k)); B.rrect(cr, x0, y0, 400, 240, 28); cr.fill()
    cx, cy, R = x0 + 104, y0 + 120, 80
    cr.set_source_rgba(*rgb(C['ink'], k)); cr.set_line_width(6); cr.arc(cx, cy, R, 0, 2 * math.pi); cr.stroke()
    for h in range(12):
        a = h / 12 * 2 * math.pi; cr.set_line_width(4); cr.move_to(cx + math.sin(a) * (R - 14), cy - math.cos(a) * (R - 14)); cr.line_to(cx + math.sin(a) * (R - 4), cy - math.cos(a) * (R - 4)); cr.stroke()
    mins = 52 + 14 * min(1.0, u / 3.5); hrs = 7 + mins / 60
    for ang, L, w in ((hrs / 12 * 2 * math.pi, 44, 9), (mins / 60 * 2 * math.pi, 66, 6)):
        cr.set_line_width(w); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_source_rgba(*rgb(C['coral'] if w == 6 else C['ink'], k))
        cr.move_to(cx, cy); cr.line_to(cx + math.sin(ang) * L, cy - math.cos(ang) * L); cr.stroke()
    fr.put(B.fit_img('After', 'xb', 44, C['ink'], 190), x0 + 206, y0 + 52, k, tag='clock_txt')
    fr.put(B.fit_img('8 pm', 'black', 72, C['coral'], 190), x0 + 206, y0 + 100, k, tag='clock_txt')
    fr.put(B.fit_img('晚上8點後', 'zh', 44, C['teal'], 186), x0 + 206, y0 + 184, k, tag='clock_txt_zh')
    # open-till sign (top right)
    ok = ease((u - 0.5) / 0.35)
    x1 = 516
    cr.set_source_rgba(0, 0, 0, 0.2 * ok); B.rrect(cr, x1 + 6, y0 + 10, 380, 240, 28); cr.fill()
    cr.set_source_rgba(*rgb(C['teal'], ok)); B.rrect(cr, x1, y0, 380, 240, 28); cr.fill()
    fr.put(B.fit_img('Open till', 'xb', 48, (255, 255, 255), 320), x1 + 190, y0 + 58, ok, anchor='mm', tag='open_txt')
    fr.put(B.fit_img('11 pm', 'black', 84, C['gold'], 320), x1 + 190, y0 + 128, ok, anchor='mm', tag='open_txt')
    fr.put(B.fit_img('營業至晚上11點', 'zh', 42, (255, 255, 255), 330), x1 + 190, y0 + 202, ok, anchor='mm', tag='open_txt_zh')
    # the caveat, full size, over the window
    qk = back(min(1.0, max(0.0, (u - 0.15) / 0.4)))
    if qk > 0:
        im = B.card_img([('Expect a queue', 'black', 54, C['ink']), ('usually calmer after 8 pm', 'xb', 40, C['ink']), ('晚上8點後通常較易入座', 'zh', 40, C['ink'])], width=760, pad=(30, 4), radius=28, gap=0, bg=C['gold'], align='center')
        fr.put(im, 486, 232, min(1.0, qk), anchor='mt', tag='caveat_card', scale=0.85 + 0.15 * qk)


def scene_summary(self, fr, t, sc):
    """full-height saveable end card over the map"""
    c0 = tuple(sc['cam']); c1 = (c0[0], c0[1], c0[2] * 0.97)
    S = self.paint_map(fr, t, cam=B.keyed([(sc['t0'], c0), (self.dur, c1)], t))
    cr = fr.cr; u = t - sc['t0']; k = ease(u / 0.4)
    x0, w, y0, y1 = 70, 830, 240, 1236; h = y1 - y0; y = y0
    cr.set_source_rgba(0.04, 0.12, 0.16, 0.18 * k); B.rrect(cr, x0, y + 14, w, h, 40); cr.fill()
    cr.set_source_rgba(*rgb(C['card'], 0.97 * k)); B.rrect(cr, x0, y, w, h, 40); cr.fill()
    cr.set_source_rgba(*rgb(C['gold'], k)); B.rrect(cr, x0, y, 18, h, 9); cr.fill()
    fr.put(B.fit_img(sc['title_en'], 'black', 60, C['ink'], 470), x0 + 46, y + 40, k, tag='sum_title')
    fr.put(B.fit_img(sc['title_zh'], 'zh', 50, C['teal'], 280), x0 + w - 30, y + 44, k, anchor='rt', tag='sum_title_zh')
    rows = sc['rows']; top = y + 160; rh = (h - 160 - 70) / len(rows)
    for i, r in enumerate(rows):
        ry = top + i * rh; kk = ease((u - 0.15 - i * 0.12) / 0.35)
        cr.set_source_rgba(*rgb(C['ink'], 0.12 * kk)); cr.rectangle(x0 + 50, ry - 6, w - 90, 3); cr.fill()
        if r.get('stack'):   # long value: English label full width on top, value right-aligned on the Chinese line
            vi = B.fit_img(r['value'], 'black', 56, C['ink'], 440)
            fr.put(B.fit_img(r['en'], 'xb', 46, C['ink'], w - 86), x0 + 46, ry + 18, kk, tag='sum_row')
            fr.put(B.fit_img(r['zh'], 'zh', 42, C['teal'], w - 86 - vi.width - 30), x0 + 46, ry + 92, kk, tag='sum_row_zh')
            fr.put(vi, x0 + w - 30, ry + 118, kk, anchor='rm', tag='sum_val')
            continue
        vi = B.fit_img(r['value'], 'black', 64, C['ink'], 290) if r.get('value') else None
        lw = w - 86 - (vi.width + 20 if vi else 0)
        fr.put(B.fit_img(r['en'], 'xb', 46, C['ink'], lw), x0 + 46, ry + 18, kk, tag='sum_row')
        fr.put(B.fit_img(r['zh'], 'zh', 42, C['teal'], lw), x0 + 46, ry + 92, kk, tag='sum_row_zh')
        if vi: fr.put(vi, x0 + w - 30, ry + rh / 2, kk, anchor='rm', tag='sum_val')
    if sc.get('foot'): fr.put(B.fit_img(sc['foot'], 'semi', 28, C['mute'], w - 100), x0 + 50, y + h - 54, k, tag='sum_foot')


def map_labels(self, fr, t, S):
    """template map labels + price pin; the pin's text rows use pp['row'] px (template: 36)"""
    m = self.job['map']; pp = m.get('price_pin'); m2 = dict(m); m2.pop('price_pin', None)
    self.job['map'] = m2
    try: _orig_labels(self, fr, t, S)
    finally: self.job['map'] = m
    if pp and t >= self.T(pp['from']) and t < self.T(pp.get('until', 'end')):
        seg = self.route[pp.get('seg', 0)]['pts']; p, _ = B.point_at([S(q) for q in seg], pp.get('at', 0.5))
        u = (t - self.T(pp['from'])) / 0.4; al = min(1, u * 2.5) * min(1, ease((self.T(pp.get('until', 'end')) - t) / 0.3))
        cr = fr.cr; cr.set_source_rgba(*rgb(C['ink'])); cr.arc(p[0], p[1], max(0.1, 10 * back(u)), 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(*rgb(C['gold'])); cr.arc(p[0], p[1], max(0.1, 6 * back(u)), 0, 2 * math.pi); cr.fill()
        dx, dy = pp.get('off', (0, -40)); cr.set_line_width(4); cr.set_source_rgba(*rgb(C['ink'], al))
        cr.move_to(p[0], p[1]); cr.line_to(p[0] + dx * 0.8, p[1] + dy * 0.8); cr.stroke()
        rs = pp.get('row', 36)
        rows = [(pp['price'], 'black', pp.get('size', 66), C['ink']), (pp['en'], 'xb', rs, C['ink'])] + ([(pp['en2'], 'xb', rs, C['ink'])] if pp.get('en2') else []) + [(pp['zh'], 'zh', rs, C['ink'])]
        im = B.card_img(rows, width=pp.get('width', 520), pad=(28, 14), radius=26, gap=0, bg=C['gold'])
        fr.put(im, p[0] + dx, p[1] + dy, al, anchor=pp.get('anchor', 'mb'), tag='price_pin', clamp=True, scale=max(0.3, 0.85 + 0.15 * back(u)))


_orig_labels = B.Reel.map_labels
_orig_phrases = B.Reel.build_phrases


def build_phrases(self):
    """template chunks, then any chunk over 34 characters is split once more (at a comma or near the middle)"""
    _orig_phrases(self)
    SMALL = {'a', 'an', 'the', 'of', 'or', 'and', 'on', 'at', 'for', 'to', 'in', 'is', 'your', 'about', 'with', 'it'}
    out = []; i = 0
    for txt, a, b, zh in self.phrases:
        toks = txt.split(); seg = self.words[i:i + len(toks)]; i += len(toks)
        if len(txt) <= 34 or len(toks) < 4: out.append((txt, a, b, zh)); continue
        best = min(range(2, len(toks) - 1), key=lambda k: abs(len(' '.join(toks[:k])) - len(txt) / 2) / 6 - (2 if toks[k - 1][-1] in ',;:.' else 0) + (3 if toks[k - 1].lower() in SMALL else 0))
        out.append((' '.join(toks[:best]), seg[0][1], seg[best - 1][2], zh)); out.append((' '.join(toks[best:]), seg[best][1], seg[-1][2], zh))
    self.phrases = out


B.Reel.build_phrases = build_phrases
B.Reel.map_labels = map_labels
B.Reel.scene_ticksheet = scene_ticksheet
B.Reel.scene_shopfront = scene_shopfront
B.Reel.scene_summary = scene_summary

if __name__ == '__main__':
    cmd = sys.argv[2] if len(sys.argv) > 2 else 'render'
    R = B.Reel(D)
    if cmd == 'stills': R.stills([float(x) for x in sys.argv[3].split(',')])
    else: R.render()
