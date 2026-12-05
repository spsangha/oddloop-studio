#!/usr/bin/env python3
"""HK Unlocked 2026-12-05 Lamma ferry hike: the unchanged v6 map_day template (OSM routes: HKKF ferry line Central Pier 4 ->
Yung Shue Wan, then the Family Trail -> Hung Shing Yeh -> Sok Kwu Wan), plus reel-local pieces drawn in code:
  'flapboard'  NEW: a split-flap 'Sok Kwu Wan -> Central' departure board (Mon-Sat HKKF times) flips in row by row, the
               gaps between boats appear beside them (up to 2h00) and the 22:40 LAST row flashes while a drawn ferry
               pulls away from the pier
  'summary'    template end card placed at the top (sc['y']) so the trail map stays visible below it
  price pin    caveat row drawn at 44 px; captions over 34 characters split in two
usage: python3 reel_render.py <reel_dir> [stills t1,t2,...]"""
import os, sys, math
D = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(__file__))
for cand in (os.path.join(D, '..', '..', '_template_v6'), os.path.join(D, '..', '_template_v6'), '/tmp/oddloop-studio/hk/_template_v6'):
    if os.path.exists(os.path.join(cand, 'build.py')): sys.path.insert(0, os.path.abspath(cand)); break
import build as B
import cairo
import numpy as np

C = B.C; ease = B.ease; rgb = B.rgb; back = B.back
W, H = 1080, 1920
SKY0, SKY1 = (176, 214, 232), (226, 240, 246); SEA = C['water']; SLATE = (30, 40, 48); TILE = (46, 56, 64)
# HKKF Sok Kwu Wan -> Central, Mon-Sat (effective 1 Apr 2026), afternoon onwards; gaps in minutes
TIMES = ['16:05', '17:35', '19:35', '21:05', '22:40']
BX0, BX1, BY0 = 76, 896, 262          # board
RY0, RH = 470, 92                    # first time row, row height
FLIP0, FLIP_DT, FLIP_LEN = 0.25, 0.42, 0.45


def mins(s): h, m = s.split(':'); return int(h) * 60 + int(m)


def side_ferry(cr, x, y, t, s=1.0):
    """generic two-deck ferry, side view; our own shape, no operator livery"""
    cr.save(); cr.translate(x, y + math.sin(t * 2.6) * 3); cr.scale(s, s)
    cr.set_source_rgba(1, 1, 1, 0.7); cr.set_line_width(4)
    for k in range(3): cr.move_to(150 + k * 30, 8 + k * 4); cr.line_to(190 + k * 40, 8 + k * 4); cr.stroke()     # wake behind (boat heads left)
    cr.set_source_rgba(*rgb(C['card'])); cr.move_to(-150, -10); cr.line_to(150, -10); cr.line_to(130, 22); cr.line_to(-120, 22); cr.close_path(); cr.fill()
    cr.set_source_rgba(*rgb(C['teal'])); cr.rectangle(-140, 4, 280, 8); cr.fill()
    cr.set_source_rgba(*rgb(C['card'])); B.rrect(cr, -110, -52, 220, 44, 10); cr.fill(); B.rrect(cr, -70, -84, 140, 34, 10); cr.fill()
    cr.set_source_rgba(*rgb(SLATE, 0.75))
    for k in range(7): B.rrect(cr, -98 + k * 29, -44, 20, 18, 4); cr.fill()
    for k in range(4): B.rrect(cr, -58 + k * 30, -77, 20, 16, 4); cr.fill()
    cr.set_source_rgba(*rgb(C['gold'])); cr.rectangle(-8, -100, 16, 18); cr.fill()
    cr.restore()


def scene_flapboard(self, fr, t, sc):
    cr = fr.cr; u = t - sc['t0']
    g = cairo.LinearGradient(0, 0, 0, 1150); g.add_color_stop_rgb(0, *[v / 255 for v in SKY0]); g.add_color_stop_rgb(1, *[v / 255 for v in SKY1])
    cr.set_source(g); cr.rectangle(0, 0, W, 1150); cr.fill()
    for i, (cx, cy, cs, sp) in enumerate(((120, 90, 1.0, 14), (560, 160, 1.2, 10), (900, 70, 0.9, 18), (330, 230, 0.8, 12), (760, 250, 1.0, 16))):
        cloud(cr, (cx + t * sp) % 1300 - 160, cy, cs)
    cr.set_source_rgba(*rgb(SEA)); cr.rectangle(0, 1150, W, H - 1150); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.35); cr.set_line_width(4)
    for k in range(16):
        y = 1176 + k * 48; ph = (t * 40 + k * 90) % 240
        for x in range(-240, W + 240, 240): cr.move_to(x + ph, y); cr.line_to(x + ph + 90, y); cr.stroke()
    cr.set_source_rgba(*rgb((150, 170, 120))); cr.move_to(0, 1150); cr.curve_to(200, 1070, 380, 1090, 520, 1150); cr.close_path(); cr.fill()   # far hill
    cr.set_source_rgba(*rgb((120, 98, 76))); cr.rectangle(700, 1124, 380, 26); cr.fill()                                                      # pier deck
    for x in range(716, 1080, 70): cr.rectangle(x, 1150, 12, 60); cr.fill()
    # the ferry pulls away from the pier, leftwards, after the board is up
    k = ease((u - 1.4) / 4.0); side_ferry(cr, 840 - k * 560, 1112, t, 1.2)
    # board
    kb = ease(u / 0.35); y0 = BY0 + (1 - kb) * 40; bh = RY0 - BY0 + len(TIMES) * RH + 44
    cr.set_source_rgba(0, 0, 0, 0.18 * kb); B.rrect(cr, BX0 + 6, y0 + 14, BX1 - BX0, bh, 26); cr.fill()
    cr.set_source_rgba(*rgb(SLATE, kb)); B.rrect(cr, BX0, y0, BX1 - BX0, bh, 26); cr.fill()
    cr.set_source_rgba(*rgb(C['gold'], kb)); B.rrect(cr, BX0, y0, BX1 - BX0, 12, 6); cr.fill()
    fr.put(B.fit_img('Sok Kwu Wan → Central', 'black', 52, (255, 255, 255), 740), BX0 + 34, y0 + 30, kb, tag='board_title')
    fr.put(B.fit_img('索罟灣 → 中環 · 星期一至六', 'zh', 44, C['gold'], 740), BX0 + 34, y0 + 102, kb, tag='board_title_zh')
    fr.put(B.fit_img('Departs', 'xb', 44, (200, 210, 214), 300), BX0 + 34, y0 + 162, kb, tag='board_head')
    fr.put(B.fit_img('Wait', 'xb', 44, (200, 210, 214), 200), BX1 - 34, y0 + 162, kb, anchor='rt', tag='board_head')
    TW, TH, TG = 74, 84, 8
    for i, tm in enumerate(TIMES):
        ry = y0 + (RY0 - BY0) + i * RH; f0 = FLIP0 + i * FLIP_DT; last = i == len(TIMES) - 1
        for c, ch in enumerate(tm):
            x = BX0 + 34 + c * (TW + TG)
            if ch == ':':
                if u >= f0: fr.put(B.fit_img(':', 'black', 64, (255, 255, 255), 40), x + 20, ry + TH / 2, kb, anchor='mm', tag='board_time')
                continue
            cr.set_source_rgba(*rgb(TILE, kb)); B.rrect(cr, x, ry, TW, TH, 8); cr.fill()
            cf = f0 + c * 0.05; v = (u - cf) / FLIP_LEN
            if v < 0: continue
            if v < 1:                                  # flipping: cycle digits, top flap folds down
                show = str(int(u * 30 + c * 3) % 10); sq = abs(math.cos(v * math.pi * 3))
                cr.set_source_rgba(*rgb((70, 82, 92), kb)); B.rrect(cr, x, ry + TH / 2 - TH / 2 * sq, TW, TH / 2 * sq, 6); cr.fill()
            else: show = ch
            col = C['coral'] if (last and v >= 1 and int(u * 3) % 2 == 0) else (255, 255, 255)
            fr.put(B.fit_img(show, 'black', 64, col, TW), x + TW / 2, ry + TH / 2 + 2, kb, anchor='mm', tag='board_time')
            cr.set_source_rgba(*rgb(SLATE, kb)); cr.rectangle(x, ry + TH / 2 - 1.5, TW, 3); cr.fill()      # the split line
        if u >= f0 + 0.5:
            ka = ease((u - f0 - 0.5) / 0.3)
            if i > 0:
                gm = mins(tm) - mins(TIMES[i - 1]); txt = f'+{gm // 60}h{gm % 60:02d}'; big = gm >= 120
                im = B.card_img([(txt, 'black', 46, C['ink'])], pad=(20, 8), radius=18, gap=0, bg=C['coral'] if big else C['gold'], shadow=False)
                fr.put(im, BX1 - 30, ry - RH / 2 + TH / 2 + 4, ka, anchor='rm', tag='board_gap')
            if last:
                im = B.card_img([('LAST', 'black', 40, (255, 255, 255)), ('尾班', 'zh', 36, (255, 255, 255))], pad=(14, 4), radius=16, gap=0, bg=C['coral'], shadow=False)
                fr.put(im, BX0 + 34 + 4 * (TW + TG) + TW + 10, ry + TH / 2, ka, anchor='lm', tag='board_last')


_orig_bm_init = B.BaseMap.__init__


def bm_init(self, area, view, mpp=0.85):
    """template base map, then a light wave-dash texture on open water (drawn in map space, so it moves with the camera);
    keeps the sea from reading as a flat band"""
    _orig_bm_init(self, area, view, mpp)
    sf = self.surf; sf.flush(); h, w, st = sf.get_height(), sf.get_width(), sf.get_stride()
    a = np.ndarray((h, st // 4, 4), np.uint8, sf.get_data())[:, :w]
    wc = C['water']; m = (a[:, :, 2] == wc[0]) & (a[:, :, 1] == wc[1]) & (a[:, :, 0] == wc[2])
    yy, xx = np.mgrid[0:h, 0:w]; row = yy // 26; ph = (row * 37) % 64
    dash = ((yy % 26) < 4) & (((xx + ph) % 64) < 26)
    k = m & dash
    for c, v in ((2, wc[0]), (1, wc[1]), (0, wc[2])): a[:, :, c][k] = min(255, v + 34)
    sf.mark_dirty()


B.BaseMap.__init__ = bm_init


def cloud(cr, x, y, s):
    cr.set_source_rgba(1, 1, 1, 0.92)
    for dx, dy, r in ((0, 0, 46), (50, -18, 56), (104, 0, 44), (52, 14, 50)): cr.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi); cr.fill()


def scene_summary(self, fr, t, sc):
    """template end card, but placed at sc['y'] (top) so the trail map shows below it"""
    cr = fr.cr; u = t - sc['t0']; k = ease(u / 0.4)
    c0 = tuple(sc['cam']); c1 = (c0[0], c0[1], c0[2] * 0.97)
    S = self.paint_map(fr, t, cam=B.keyed([(sc['t0'], c0), (self.dur, c1)], t)); self.map_labels(fr, t, S)
    x0, w = 70, 830; rows = sc['rows']; rh = 112; h = 92 + len(rows) * rh + (56 if sc.get('foot') else 16)
    y = sc.get('y', 240) + (1 - k) * -40
    cr.set_source_rgba(0.04, 0.12, 0.16, 0.14 * k); B.rrect(cr, x0, y + 12, w, h, 34); cr.fill()
    cr.set_source_rgba(*rgb(C['card'], k)); B.rrect(cr, x0, y, w, h, 34); cr.fill()
    cr.set_source_rgba(*rgb(C['gold'], k)); B.rrect(cr, x0, y, 14, h, 7); cr.fill()
    fr.put(B.fit_img(sc['title_en'], 'black', 46, C['ink'], 470), x0 + 40, y + 20, k, tag='sum_title')
    fr.put(B.fit_img(sc['title_zh'], 'zh', 42, C['teal'], 300), x0 + w - 36, y + 22, k, anchor='rt', tag='sum_title_zh')
    for i, r in enumerate(rows):
        ry = y + 92 + i * rh; kk = ease((u - 0.15 - i * 0.12) / 0.35)
        cr.set_source_rgba(*rgb(C['ink'], 0.1 * kk)); cr.rectangle(x0 + 40, ry - 4, w - 76, 2); cr.fill()
        vi = B.fit_img(r.get('value', ''), 'black', 50, C['ink'], 330) if r.get('value') else None
        lw = w - 76 - (vi.width + 16 if vi else 0)
        fr.put(B.fit_img(r['en'], 'xb', 38, C['ink'], lw), x0 + 40, ry + 6, kk, tag='sum_row')
        fr.put(B.fit_img(r['zh'], 'zh', 34, C['teal'], lw), x0 + 40, ry + 56, kk, tag='sum_row_zh')
        if vi: fr.put(vi, x0 + w - 30, ry + rh / 2, kk, anchor='rm', tag='sum_val')
    if sc.get('foot'): fr.put(B.fit_img(sc['foot'], 'semi', 28, C['mute'], w - 76), x0 + 40, y + h - 50, k, tag='sum_foot')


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
    """caption chunks cut where job lines[i]['cuts'] says (never inside a place name such as 'Hung Shing Yeh'); each
    chunk carries its line's Traditional Chinese; template rule otherwise"""
    _orig_phrases(self)
    if not any('cuts' in ln for ln in self.job['lines']): return
    ws = []; i = 0
    for ln in self.job['lines']:
        toks = ln['text'].split(); seg = self.words[i:i + len(toks)]; i += len(toks); a0 = 0
        for c in ln.get('cuts', []) + [len(toks)]:
            ws.append((' '.join(toks[a0:c]), seg[a0][1], seg[c - 1][2], ln.get('zh', ''))); a0 = c
    self.phrases = ws


B.Reel.build_phrases = build_phrases
B.Reel.map_labels = map_labels
B.Reel.scene_flapboard = scene_flapboard
B.Reel.scene_summary = scene_summary

if __name__ == '__main__':
    cmd = sys.argv[2] if len(sys.argv) > 2 else 'render'
    R = B.Reel(D)
    if cmd == 'stills': R.stills([float(x) for x in sys.argv[3].split(',')])
    else: R.render()
