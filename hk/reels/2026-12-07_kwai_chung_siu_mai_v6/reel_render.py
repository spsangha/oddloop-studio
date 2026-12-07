#!/usr/bin/env python3
"""HK Unlocked 2026-12-07 Kwai Chung Plaza siu mai: the unchanged v6 map_day template (OSM route Kwai Fong Exit D ->
Kwai Chung Plaza), plus reel-local pieces drawn in code:
  'sellout'   NEW: sell-out clock. A drawn clock card and five steamer baskets seen from above (one per flavour, six
              siu mai each). sweep=False: baskets fill piece by piece at 12 noon with the HK$10 price strip.
              sweep=True: the clock runs 12 noon -> 7 pm, baskets empty one by one (weekday 2 pm: only crab roe and
              coriander left), the queue card lands on the 'catch' line, then a SOLD OUT stamp (inside the safe zone
              at its 1.25x pop)
  'summary'   full-height end card over the map; price pin caveat rows at 44 px; caption chunks over 34 chars split
usage: python3 reel_render.py <reel_dir> [stills t1,t2,...]"""
import os, sys, math
D = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(__file__))
for cand in (os.path.join(D, '..', '..', '_template_v6'), os.path.join(D, '..', '_template_v6'), '/tmp/oddloop-studio/hk/_template_v6'):
    if os.path.exists(os.path.join(cand, 'build.py')): sys.path.insert(0, os.path.abspath(cand)); break
import build as B
import cairo

C = B.C; ease = B.ease; rgb = B.rgb; back = B.back
W, H = 1080, 1920
TILE = (238, 228, 210); TILE_L = (214, 202, 182); BAMBOO = (214, 170, 98); BAMBOO_D = (160, 116, 58); LINER = (246, 240, 222)
# (en, zh, wrapper, topping, hour it is gone)
FLAV = [('Squid ink', '墨汁', (52, 52, 58), (90, 90, 100), 13.8), ('Corn', '粟米', (246, 214, 120), (250, 200, 40), 13.0),
        ('Plain', '原味', (246, 214, 120), (236, 170, 150), 13.4), ('Crab roe', '蟹籽', (246, 214, 120), (244, 110, 40), 16.6),
        ('Coriander', '芫荽', (246, 214, 120), (70, 150, 70), 18.4)]
POS = [(205, 842), (485, 842), (765, 842), (345, 1082), (625, 1082)]
BR = 100


def eout_(u): return 1 - (1 - max(0.0, min(1.0, u))) ** 3


def floor(cr, t):
    """mall floor: two-tone 120 px checker tiles (keeps every row textured; flat-band rule)"""
    cr.set_source_rgba(*rgb(TILE)); cr.paint()
    cr.set_source_rgba(*rgb((206, 190, 164)))
    for r_ in range(0, H // 120 + 1):
        for c_ in range(0, W // 120 + 1):
            if (r_ + c_) % 2: cr.rectangle(c_ * 120, r_ * 120, 120, 120)
    cr.fill()
    cr.set_source_rgba(*rgb((180, 164, 138))); cr.set_line_width(3)
    for x in range(0, W + 1, 120): cr.move_to(x, 0); cr.line_to(x, H); cr.stroke()
    for y in range(0, H, 120): cr.move_to(0, y); cr.line_to(W, y); cr.stroke()


def steam(cr, x, y, t, a=0.5):
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_width(7)
    for k in range(3):
        ph = (t * 0.8 + k / 3) % 1.0; yy = y - ph * 90; xx = x - 36 + k * 36
        cr.set_source_rgba(1, 1, 1, a * (1 - ph))
        cr.move_to(xx, yy); cr.curve_to(xx + 14, yy - 18, xx - 14, yy - 36, xx, yy - 54); cr.stroke()


def basket(cr, cx, cy):
    cr.set_source_rgba(0, 0, 0, 0.18); cr.arc(cx + 6, cy + 10, BR, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*rgb(BAMBOO)); cr.arc(cx, cy, BR, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*rgb(BAMBOO_D)); cr.set_line_width(4); cr.arc(cx, cy, BR - 4, 0, 2 * math.pi); cr.stroke()
    cr.arc(cx, cy, BR - 16, 0, 2 * math.pi); cr.stroke()
    cr.set_source_rgba(*rgb(LINER)); cr.arc(cx, cy, BR - 20, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*rgb(BAMBOO_D, 0.25)); cr.set_line_width(2)
    for k in range(-4, 5): cr.move_to(cx + k * 18, cy - 80); cr.line_to(cx + k * 18, cy + 80); cr.stroke()


def siumai(cr, x, y, wrap, top, s):
    if s <= 0.02: return
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    cr.set_source_rgba(0, 0, 0, 0.18); cr.arc(3, 5, 27, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*rgb(wrap)); 
    for k in range(10):
        a = k / 10 * 2 * math.pi; cr.arc(math.cos(a) * 20, math.sin(a) * 20, 9, 0, 2 * math.pi); cr.fill()
    cr.arc(0, 0, 22, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*rgb((236, 196, 170) if wrap[0] > 100 else (120, 110, 120))); cr.arc(0, 0, 14, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*rgb(top))
    for dx, dy in ((0, 0), (-5, -4), (5, -3), (-3, 5), (4, 5)): cr.arc(dx, dy, 3.6, 0, 2 * math.pi); cr.fill()
    cr.restore()


PIECES = [(0, 0)] + [(math.cos(k / 5 * 2 * math.pi - math.pi / 2) * 52, math.sin(k / 5 * 2 * math.pi - math.pi / 2) * 52) for k in range(5)]


def clock(cr, cx, cy, R, hour, k):
    cr.set_source_rgba(*rgb((255, 255, 255), k)); cr.arc(cx, cy, R, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*rgb(C['ink'], k)); cr.set_line_width(7); cr.arc(cx, cy, R, 0, 2 * math.pi); cr.stroke()
    # gold wedge = opening hours so far (12 -> now)
    if hour > 12.01:
        cr.set_source_rgba(*rgb(C['gold'], 0.55 * k)); cr.move_to(cx, cy)
        cr.arc(cx, cy, R - 10, -math.pi / 2, -math.pi / 2 + (hour - 12) / 12 * 2 * math.pi); cr.close_path(); cr.fill()
    for h in range(12):
        a = h / 12 * 2 * math.pi; cr.set_line_width(5); cr.set_source_rgba(*rgb(C['ink'], k))
        cr.move_to(cx + math.sin(a) * (R - 18), cy - math.cos(a) * (R - 18)); cr.line_to(cx + math.sin(a) * (R - 6), cy - math.cos(a) * (R - 6)); cr.stroke()
    mins = (hour % 1) * 60; ha = (hour % 12) / 12 * 2 * math.pi; ma = mins / 60 * 2 * math.pi
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for ang, L, w, col in ((ha, R * 0.52, 11, C['ink']), (ma, R * 0.78, 7, C['coral'])):
        cr.set_line_width(w); cr.set_source_rgba(*rgb(col, k)); cr.move_to(cx, cy); cr.line_to(cx + math.sin(ang) * L, cy - math.cos(ang) * L); cr.stroke()
    cr.set_source_rgba(*rgb(C['ink'], k)); cr.arc(cx, cy, 9, 0, 2 * math.pi); cr.fill()


def hlabel(h):
    hh = int(h); mm = int(round((h - hh) * 60 / 5) * 5) % 60
    if mm == 0 and h - hh > 0.5: hh += 1
    if hh == 12: return f'12:{mm:02d} noon' if mm == 0 else f'12:{mm:02d} pm'
    return f'{hh - 12}:{mm:02d} pm'


def scene_sellout(self, fr, t, sc):
    cr = fr.cr; u = t - sc['t0']; k = ease(u / 0.3)
    floor(cr, t)
    sweep = sc.get('sweep')
    t_end = self.T('L6') if sweep else self.T('L3')
    span = max(1.0, t_end - sc['t0'] - 1.5)
    hour = 12.0 + (7.0 * min(1.0, max(0.0, (u - 0.25) / span)) if sweep else 0.0)
    # clock card (top)
    x0, y0, cw, ch = 70, 280, 830, 262
    cr.set_source_rgba(0, 0, 0, 0.18 * k); B.rrect(cr, x0 + 6, y0 + 10, cw, ch, 30); cr.fill()
    cr.set_source_rgba(*rgb(C['card'], k)); B.rrect(cr, x0, y0, cw, ch, 30); cr.fill()
    clock(cr, x0 + 124, y0 + ch / 2, 92, hour, k)
    big = hlabel(hour) if sweep else '12 noon'
    fr.put(B.fit_img('Doors open' if not sweep else ('Before 7 pm' if hour >= 18.9 else 'Selling since noon'), 'xb', 44, C['teal'], 560), x0 + 250, y0 + 28, k, tag='clock_txt')
    fr.put(B.fit_img(big, 'black', 84, C['coral'] if hour >= 18.9 else C['ink'], 560), x0 + 250, y0 + 80, k, tag='clock_txt')
    fr.put(B.fit_img('中午12點開門' if not sweep else ('晚上7點前賣完' if hour >= 18.9 else '中午開賣'), 'zh', 42, C['ink'], 540), x0 + 250, y0 + 180, k, tag='clock_txt_zh')
    # strip under the clock: price / 2 pm fact / queue caveat
    sy = 562
    if sweep and t >= self.T('L5'):
        q = back(min(1.0, (t - self.T('L5')) / 0.35))
        im = B.card_img([('The catch: queue up to 1 hour', 'black', 50, (255, 255, 255)), ('排隊最長1小時 · 晚上7點前賣完', 'zh', 40, (255, 255, 255))], width=810, pad=(26, 4), radius=24, gap=0, bg=C['coral'], align='center')
        fr.put(im, 485, sy, min(1.0, q), anchor='mt', tag='caveat_card', scale=min(1.0, 0.9 + 0.1 * q))   # never above 1.0x (6 Dec / 7 Dec check-1 lesson)
    elif sweep and hour >= 14.0:
        im = B.card_img([('Weekday 2 pm: only 2 flavours left', 'black', 46, C['ink']), ('平日下午2點只剩兩款', 'zh', 40, C['ink'])], width=830, pad=(26, 4), radius=24, gap=0, bg=C['gold'], align='center')
        fr.put(im, 485, sy, 1.0, anchor='mt', tag='fact_card')
    else:
        im = B.card_img([('Every flavour: 6 for HK$10', 'black', 52, C['ink']), ('每款6粒 HK$10', 'zh', 42, C['ink'])], width=830, pad=(26, 4), radius=24, gap=0, bg=C['gold'], align='center')
        fr.put(im, 485, sy, k, anchor='mt', tag='price_strip')
    # baskets (start below the strip)
    for i, (en, zh, wrap, top, gone) in enumerate(FLAV):
        cx, cy = POS[i]; cy += 4 * math.sin(t * 3.1 + i * 1.3); cx += 3 * math.cos(t * 2.3 + i)   # gentle steam-table jiggle (no frame held >= 2 s)
        basket(cr, cx, cy)
        left = 0
        for j, (dx, dy) in enumerate(PIECES):
            if sweep:
                hj = gone - 0.55 + j * 0.09           # piece j leaves at this hour
                s = 1.0 - eout_((hour - hj) / 0.12)
                lift = (1 - s) * 40
            else:
                s = back(min(1.0, max(0.0, (u - 0.1 - i * 0.12 - j * 0.05) / 0.25))); lift = 0
            if s > 0.02: left += 1
            siumai(cr, cx + dx, cy + dy - lift, wrap, top, s)
        if left: steam(cr, cx, cy - 70, t + i * 0.3, 0.7)
        out = sweep and hour >= gone
        col = C['mute'] if out else C['ink']
        if i < 3 or t >= 3.02: fr.put(B.fit_img(f'{en} {zh}', 'zh', 36, col, 260), cx, cy + BR + 4, 1.0, anchor='mt', tag='flavour')
        if out:
            cr.set_source_rgba(*rgb(C['coral'], 0.85)); cr.set_line_width(9); cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.move_to(cx - 70, cy - 70); cr.line_to(cx + 70, cy + 70); cr.stroke(); cr.move_to(cx + 70, cy - 70); cr.line_to(cx - 70, cy + 70); cr.stroke()
    # SOLD OUT stamp at 7 pm
    if sweep and hour >= 18.95:
        su = (t - (sc['t0'] + 0.25 + span * (6.95 / 7.0)))
        q = back(min(1.0, max(0.0, su / 0.35)))
        im = B.card_img([('SOLD OUT', 'black', 96, (255, 255, 255)), ('賣晒', 'zh', 52, (255, 255, 255))], width=520, pad=(24, 6), radius=26, gap=0, bg=C['coral'], align='center')
        fr.put(im, 485, 960, 1.0, anchor='mm', tag='soldout_stamp', scale=max(0.3, 1.25 - 0.25 * q))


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
B.Reel.scene_sellout = scene_sellout
B.Reel.scene_summary = scene_summary

if __name__ == '__main__':
    cmd = sys.argv[2] if len(sys.argv) > 2 else 'render'
    R = B.Reel(D)
    if cmd == 'stills': R.stills([float(x) for x in sys.argv[3].split(',')])
    else: R.render()
