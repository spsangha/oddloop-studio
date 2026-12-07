#!/usr/bin/env python3
"""HK Unlocked Reel themes (rule (0) of kit/cards/hk.md, lead 7 Dec 2026). A Reel's theme is ONE field: job.json "theme".

  HARBOUR     deep teal + navy, white type, coral highlight          cards: ticket stub     ending: ferry/bus ticket
  MARKET      red-white-blue nylon-bag stripe, navy type             cards: receipt slip    ending: till receipt
  TRAM        dark green, cream type, brass yellow                   cards: enamel plate    ending: enamel signboard
  FESTIVE     deep red, gold, pine green                             cards: gift tag        ending: gift tag
  TRAIL       sage + terracotta on kraft paper                       cards: luggage tag     ending: luggage tag / trail marker
  LANTERN     ink-blue evening, warm lantern orange, cream type      cards: painted board   ending: stall signboard (or "ending": "chit")
  TILE        mint + white cha chaan teng tile                       cards: tile            ending: menu board
  SKETCHBOOK  the old cream look, unchanged (pixel-identical to pre-theme v6)

A theme sets the map tint, paper (panel background), card colours + shape, highlight (the old yellow price tag), headline band,
caption colours (+ optional bar) and the ending object that carries the facts. No neon: no glow, flat painted colour only.
Rules: no theme in the previous five Reels (qa.py gate); SKETCHBOOK at most once in any 7 Reels.
job.json may override the ending only: "ending": "ticket|receipt|enamel|gift|luggage|signboard|chit|menu|card".

  python3 themes.py check      # WCAG contrast of every text/background pair in every theme (needs >= 4.5)
"""
import math

NAMES = ('HARBOUR', 'MARKET', 'TRAM', 'FESTIVE', 'TRAIL', 'LANTERN', 'TILE', 'SKETCHBOOK')

# colour keys = build.C keys; extra keys: paper2 (panel gradient end), hi_ink (text on the highlight), head_bg/head_ink/head_sub/
# head_band (headline card), cap_en/cap_zh/cap_stroke/cap_bar (captions), end_bg/end_ink/end_sub/end_trim (ending object)
T = {
    'SKETCHBOOK': dict(c={}, card='round', ending='card'),
    'HARBOUR': dict(card='stub', ending='ticket', c=dict(
        land=(34, 66, 86), build=(48, 84, 104), park=(42, 92, 88), water=(14, 38, 62), water_deep=(10, 28, 50), road=(84, 122, 140),
        casing=(22, 48, 66), rail=(150, 190, 200), pier=(64, 104, 120), ink=(255, 255, 255), teal=(160, 226, 230), gold=(255, 127, 102),
        coral=(255, 127, 102), mute=(178, 204, 212), card=(14, 52, 72), paper=(12, 36, 58), paper2=(18, 60, 82), off=(44, 80, 98),
        hi_ink=(10, 28, 44), head_bg=(255, 255, 255), head_ink=(10, 36, 56), head_sub=(14, 92, 104), head_band=(255, 127, 102),
        cap_en=(255, 255, 255), cap_zh=(255, 160, 140), cap_stroke=(6, 20, 32), cap_bar=(8, 26, 42, 170),
        end_bg=(250, 244, 230), end_ink=(10, 36, 56), end_sub=(14, 92, 104), end_trim=(255, 127, 102))),
    'MARKET': dict(card='receipt', ending='receipt', c=dict(
        land=(238, 238, 242), build=(214, 218, 232), park=(204, 226, 208), water=(132, 168, 216), water_deep=(100, 140, 196), road=(255, 255, 255),
        casing=(182, 188, 206), rail=(60, 70, 120), pier=(200, 204, 220), ink=(18, 34, 90), teal=(176, 28, 38), gold=(206, 34, 44),
        coral=(206, 34, 44), mute=(84, 92, 124), card=(255, 255, 255), paper=(246, 246, 250), paper2=(228, 232, 244), off=(220, 224, 236),
        hi_ink=(255, 255, 255), head_bg=(255, 255, 255), head_ink=(18, 34, 90), head_sub=(176, 28, 38), head_band=(30, 70, 170),
        cap_en=(255, 255, 255), cap_zh=(255, 214, 10), cap_stroke=(10, 18, 50), cap_bar=None,
        end_bg=(255, 255, 255), end_ink=(18, 34, 90), end_sub=(176, 28, 38), end_trim=(30, 70, 170))),
    'TRAM': dict(card='enamel', ending='enamel', c=dict(
        land=(30, 84, 62), build=(42, 100, 76), park=(38, 112, 72), water=(16, 50, 58), water_deep=(10, 38, 46), road=(78, 126, 100),
        casing=(18, 58, 42), rail=(226, 186, 80), pier=(60, 110, 86), ink=(248, 238, 210), teal=(236, 200, 96), gold=(228, 182, 62),
        coral=(240, 200, 90), mute=(188, 206, 186), card=(18, 70, 48), paper=(14, 62, 42), paper2=(22, 84, 58), off=(40, 96, 70),
        hi_ink=(18, 40, 28), head_bg=(18, 70, 48), head_ink=(248, 238, 210), head_sub=(236, 200, 96), head_band=(228, 182, 62),
        cap_en=(248, 238, 210), cap_zh=(240, 200, 90), cap_stroke=(8, 30, 20), cap_bar=(10, 40, 28, 170),
        end_bg=(18, 70, 48), end_ink=(248, 238, 210), end_sub=(236, 200, 96), end_trim=(228, 182, 62))),
    'FESTIVE': dict(card='gift', ending='gift', c=dict(
        land=(150, 34, 42), build=(170, 52, 58), park=(30, 104, 66), water=(84, 18, 30), water_deep=(66, 12, 24), road=(204, 104, 98),
        casing=(110, 22, 30), rail=(232, 196, 96), pier=(186, 80, 80), ink=(104, 14, 24), teal=(22, 92, 58), gold=(226, 180, 62),
        coral=(240, 200, 84), mute=(112, 80, 72), card=(252, 246, 232), paper=(246, 232, 210), paper2=(232, 208, 182), off=(236, 224, 204),
        hi_ink=(70, 10, 16), head_bg=(124, 18, 30), head_ink=(252, 246, 232), head_sub=(244, 206, 96), head_band=(22, 92, 58),
        cap_en=(255, 255, 255), cap_zh=(244, 206, 96), cap_stroke=(50, 6, 12), cap_bar=(60, 8, 14, 160),
        end_bg=(252, 246, 232), end_ink=(104, 14, 24), end_sub=(22, 92, 58), end_trim=(226, 180, 62))),
    'TRAIL': dict(card='luggage', ending='luggage', c=dict(
        land=(214, 190, 150), build=(196, 168, 128), park=(156, 178, 128), water=(126, 162, 166), water_deep=(100, 140, 146), road=(242, 230, 206),
        casing=(168, 140, 100), rail=(90, 70, 50), pier=(200, 178, 140), ink=(52, 38, 26), teal=(150, 66, 36), gold=(132, 160, 108),
        coral=(190, 88, 48), mute=(104, 88, 70), card=(242, 228, 198), paper=(206, 178, 134), paper2=(190, 160, 114), off=(226, 208, 172),
        hi_ink=(28, 34, 20), head_bg=(242, 228, 198), head_ink=(52, 38, 26), head_sub=(150, 66, 36), head_band=(132, 160, 108),
        cap_en=(255, 255, 255), cap_zh=(255, 214, 140), cap_stroke=(40, 26, 14), cap_bar=None,
        end_bg=(242, 228, 198), end_ink=(52, 38, 26), end_sub=(150, 66, 36), end_trim=(190, 88, 48))),
    'LANTERN': dict(card='board', ending='signboard', c=dict(
        land=(28, 40, 72), build=(42, 56, 94), park=(30, 58, 66), water=(10, 16, 36), water_deep=(6, 10, 26), road=(70, 86, 126),
        casing=(18, 26, 52), rail=(150, 156, 196), pier=(54, 66, 100), ink=(252, 238, 210), teal=(255, 178, 92), gold=(246, 142, 46),
        coral=(255, 160, 70), mute=(186, 190, 210), card=(22, 32, 64), paper=(14, 22, 48), paper2=(24, 36, 72), off=(40, 52, 88),
        hi_ink=(22, 14, 26), head_bg=(22, 32, 64), head_ink=(252, 238, 210), head_sub=(255, 178, 92), head_band=(246, 142, 46),
        cap_en=(252, 238, 210), cap_zh=(255, 178, 92), cap_stroke=(6, 10, 26), cap_bar=(8, 12, 30, 170),
        end_bg=(250, 238, 212), end_ink=(26, 30, 60), end_sub=(178, 78, 14), end_trim=(246, 142, 46))),
    'TILE': dict(card='tile', ending='menu', c=dict(
        land=(226, 244, 236), build=(202, 230, 218), park=(186, 224, 192), water=(124, 192, 198), water_deep=(96, 170, 178), road=(255, 255, 255),
        casing=(160, 202, 188), rail=(40, 90, 80), pier=(206, 230, 222), ink=(20, 58, 50), teal=(12, 108, 92), gold=(194, 44, 36),
        coral=(206, 60, 46), mute=(72, 104, 96), card=(255, 255, 255), paper=(214, 240, 228), paper2=(194, 230, 214), off=(232, 244, 238),
        hi_ink=(255, 255, 255), head_bg=(255, 255, 255), head_ink=(20, 58, 50), head_sub=(12, 108, 92), head_band=(120, 200, 170),
        cap_en=(255, 255, 255), cap_zh=(255, 214, 10), cap_stroke=(10, 34, 28), cap_bar=None,
        end_bg=(255, 255, 255), end_ink=(20, 58, 50), end_sub=(12, 108, 92), end_trim=(120, 200, 170))),
}


def get(name):
    n = (name or 'SKETCHBOOK').upper()
    if n not in T: raise SystemExit(f'job.json "theme": {name!r} is not one of {", ".join(NAMES)}')
    return n, T[n]


# ---- PIL card decorations (card_img; S = supersample, box = card rect in big-image pixels) ----------------------------
def decorate_pil(d, big, box, S, shape, C):
    x0, y0, x1, y1 = box; hw = (y1 - y0) / 2; cut = (0, 0, 0, 0)
    tr = C.get('gold', (255, 201, 60)) + (255,)
    if shape == 'stub':                                    # ticket stub: side notches + perforation near the left
        r = min(16 * S, hw * 0.35); cy = (y0 + y1) / 2
        for cx in (x0, x1): d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=cut)
        px = x0 + 14 * S
        for yy in range(int(y0 + 10 * S), int(y1 - 10 * S), int(12 * S)): d.rectangle((px - S * 1.5, yy, px + S * 1.5, yy + 6 * S), fill=tr)
    elif shape == 'receipt':                               # till slip: stripe on top, zigzag bottom edge
        band = 7 * S
        for i, col in enumerate(((206, 34, 44), (255, 255, 255), (30, 70, 170))):
            d.rectangle((x0 + 18 * S, y0 + i * band / 3 * 1.0 + 2 * S, x1 - 18 * S, y0 + (i + 1) * band / 3 + 2 * S), fill=col + (255,))
        z = 10 * S; x = x0
        while x < x1: d.polygon([(x, y1 + 1), (x + z / 2, y1 - z * 0.6), (x + z, y1 + 1)], fill=cut); x += z
    elif shape == 'enamel':                                # enamel plate: inset brass line + four rivets
        i = 7 * S; d.rounded_rectangle((x0 + i, y0 + i, x1 - i, y1 - i), radius=8 * S, outline=tr, width=int(2.5 * S))
        for cx, cy in ((x0 + 4 * S, y0 + 4 * S), (x1 - 4 * S, y0 + 4 * S), (x0 + 4 * S, y1 - 4 * S), (x1 - 4 * S, y1 - 4 * S)):
            pass
        for cx, cy in ((x0 + 3.5 * i, (y0 + y1) / 2), (x1 - 3.5 * i, (y0 + y1) / 2)):
            if x1 - x0 > 260 * S: d.ellipse((cx - 3 * S, cy - 3 * S, cx + 3 * S, cy + 3 * S), fill=tr)
    elif shape in ('gift', 'luggage'):                     # tag: both left corners cut, punched hole (luggage: stitched edge)
        c = min(22 * S, hw * 0.6)
        d.polygon([(x0 - 1, y0 - 1), (x0 + c, y0 - 1), (x0 - 1, y0 + c)], fill=cut)
        d.polygon([(x0 - 1, y1 + 1), (x0 + c, y1 + 1), (x0 - 1, y1 - c)], fill=cut)
        r = min(6 * S, hw * 0.2); cx, cy = x0 + 13 * S, (y0 + y1) / 2
        d.ellipse((cx - r - 2 * S, cy - r - 2 * S, cx + r + 2 * S, cy + r + 2 * S), fill=tr); d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=cut)
        if shape == 'luggage':
            i = 6 * S; xx = x0 + c
            while xx < x1 - 14 * S:
                d.line((xx, y0 + i, xx + 7 * S, y0 + i), fill=C['teal'] + (200,), width=int(1.6 * S)); d.line((xx, y1 - i, xx + 7 * S, y1 - i), fill=C['teal'] + (200,), width=int(1.6 * S)); xx += 13 * S
    elif shape == 'board':                                 # painted board: lantern-orange rule top and bottom (flat, no glow)
        i = 5 * S; d.rectangle((x0 + 16 * S, y0 + i, x1 - 16 * S, y0 + i + 3 * S), fill=tr); d.rectangle((x0 + 16 * S, y1 - i - 3 * S, x1 - 16 * S, y1 - i), fill=tr)
    elif shape == 'tile':                                  # small mint tile grid behind the text (faint) + mint frame
        g = 18 * S; mint = (150, 214, 190)
        d.rounded_rectangle((x0 + 3 * S, y0 + 3 * S, x1 - 3 * S, y1 - 3 * S), radius=10 * S, outline=mint + (255,), width=int(3 * S))
        for k in range(1, int((x1 - x0) / g)): d.line((x0 + k * g, y0 + 6 * S, x0 + k * g, y0 + 10 * S), fill=mint + (255,), width=int(S))


# ---- cairo ending object (scene_summary): draws the body; text goes on top in end_ink/end_sub ----------------------------
def _rr(cr, x, y, w, h, r):
    cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()


def ending(cr, kind, x, y, w, h, al, C, rgb):
    """kind: ticket receipt enamel gift luggage signboard chit menu card; al = alpha"""
    bg, trim = C['end_bg'], C['end_trim']
    cr.save()
    cr.set_source_rgba(0.02, 0.05, 0.1, 0.22 * al); _rr(cr, x, y + 14, w, h, 30); cr.fill()
    if kind == 'ticket':                                   # ferry/bus ticket: notched sides, perforated stub band on top
        cr.save(); cr.rectangle(x, y, w, h); cr.clip(); cr.set_fill_rule(1)      # EVEN_ODD: real see-through notches
        _rr(cr, x, y, w, h, 22)
        for cx in (x, x + w): cr.new_sub_path(); cr.arc(cx, y + 40, 20, 0, 2 * math.pi)
        cr.set_source_rgba(*rgb(bg, al)); cr.fill(); cr.restore()
        cr.set_source_rgba(*rgb(trim, al)); cr.set_line_width(4); cr.set_dash([10, 10]); cr.move_to(x + 30, y + 40); cr.line_to(x + w - 30, y + 40); cr.stroke(); cr.set_dash([])
        cr.rectangle(x + 30, y + 12, 120, 12); cr.fill(); cr.rectangle(x + w - 150, y + 12, 120, 12); cr.fill()
    elif kind in ('receipt', 'chit'):                      # till receipt / drinks chit: torn zigzag top and bottom, dotted rules
        z = 22
        cr.set_source_rgba(*rgb(bg, al)); cr.move_to(x, y + 10)
        for k in range(int(w / z) + 1): cr.line_to(min(x + w, x + k * z + z / 2), y); cr.line_to(min(x + w, x + (k + 1) * z), y + 10)
        cr.line_to(x + w, y + h - 10)
        for k in range(int(w / z) + 1): cr.line_to(max(x, x + w - k * z - z / 2), y + h); cr.line_to(max(x, x + w - (k + 1) * z), y + h - 10)
        cr.close_path(); cr.fill()
        cr.set_source_rgba(*rgb(trim, al))
        if kind == 'receipt':
            for i, col in enumerate(((206, 34, 44), (255, 255, 255), (30, 70, 170))):
                cr.set_source_rgba(*rgb(col, al)); cr.rectangle(x + 30, y + 16 + i * 6, w - 60, 6); cr.fill()
        else:
            cr.arc(x + w / 2, y + 24, 8, 0, 2 * math.pi); cr.fill()                # punched hole of the chit
        cr.set_source_rgba(*rgb(C['end_ink'], 0.35 * al)); cr.set_line_width(3); cr.set_dash([3, 9])
        cr.move_to(x + 30, y + 40); cr.line_to(x + w - 30, y + 40); cr.stroke(); cr.set_dash([])
    elif kind == 'enamel':                                 # enamel signboard: thick brass frame, inner line, rivets
        cr.set_source_rgba(*rgb(trim, al)); _rr(cr, x, y, w, h, 26); cr.fill()
        cr.set_source_rgba(*rgb(bg, al)); _rr(cr, x + 12, y + 12, w - 24, h - 24, 18); cr.fill()
        cr.set_source_rgba(*rgb(trim, al)); cr.set_line_width(3); _rr(cr, x + 24, y + 24, w - 48, h - 48, 12); cr.stroke()
        cr.set_source_rgba(*rgb(C['end_ink'], 0.5 * al))
        for cx, cy in ((x + 18, y + 18), (x + w - 18, y + 18), (x + 18, y + h - 18), (x + w - 18, y + h - 18)): cr.arc(cx, cy, 5, 0, 2 * math.pi); cr.fill()
    elif kind in ('gift', 'luggage'):                      # tag: cut top corners, a top tab with the punched hole + string
        c = 46; tw = 150; cx = x + w / 2; cr.set_source_rgba(*rgb(bg, al))
        cr.move_to(x + c, y); cr.line_to(cx - tw / 2, y); cr.line_to(cx - tw / 2 + 30, y - 56); cr.line_to(cx + tw / 2 - 30, y - 56); cr.line_to(cx + tw / 2, y)
        cr.line_to(x + w - c, y); cr.line_to(x + w, y + c); cr.line_to(x + w, y + h); cr.line_to(x, y + h); cr.line_to(x, y + c); cr.close_path(); cr.fill()
        cr.set_source_rgba(*rgb(trim, al)); cr.arc(cx, y - 26, 16, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(*rgb(C['paper'], al)); cr.arc(cx, y - 26, 9, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(*rgb(trim, al)); cr.set_line_width(5); cr.move_to(cx, y - 34); cr.curve_to(cx - 40, y - 90, cx + 60, y - 110, cx + 30, y - 150); cr.stroke()
        if kind == 'gift':                                 # ribbon band in the top trim band
            cr.set_source_rgba(*rgb(C['teal'], al)); cr.rectangle(x + c, y + 14, w - 2 * c, 12); cr.fill()
        else:                                              # stitched edge
            cr.set_source_rgba(*rgb(C['end_sub'], 0.8 * al)); cr.set_line_width(3); cr.set_dash([12, 9])
            cr.move_to(x + c, y + 12); cr.line_to(x + w - c, y + 12); cr.move_to(x + 14, y + h - 14); cr.line_to(x + w - 14, y + h - 14); cr.stroke(); cr.set_dash([])
    elif kind == 'signboard':                              # stall signboard: painted board hung on two cords, orange frame (flat)
        cr.set_source_rgba(*rgb(trim, al)); cr.set_line_width(5)
        for cx in (x + 90, x + w - 90): cr.move_to(cx, y - 70); cr.line_to(cx, y + 4); cr.stroke()
        _rr(cr, x, y, w, h, 18); cr.fill()
        cr.set_source_rgba(*rgb(bg, al)); _rr(cr, x + 12, y + 12, w - 24, h - 24, 12); cr.fill()
    elif kind == 'menu':                                   # cha chaan teng menu board: tile header strip + frame
        cr.set_source_rgba(*rgb(trim, al)); _rr(cr, x, y, w, h, 20); cr.fill()
        cr.set_source_rgba(*rgb(bg, al)); _rr(cr, x + 10, y + 10, w - 20, h - 20, 14); cr.fill()
        cr.set_source_rgba(*rgb(trim, 0.55 * al)); cr.set_line_width(2)
        for k in range(1, int((w - 20) / 40)): cr.move_to(x + 10 + k * 40, y + 12); cr.line_to(x + 10 + k * 40, y + 30); cr.stroke()
    else:                                                  # plain card (SKETCHBOOK: build.py keeps its own original drawing)
        cr.set_source_rgba(*rgb(bg, al)); _rr(cr, x, y, w, h, 36); cr.fill()
    cr.restore()


# ---- contrast check ------------------------------------------------------------------------------------------------
def _lum(c):
    f = lambda v: (v / 255) / 12.92 if v / 255 <= 0.03928 else (((v / 255) + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True); return (la + 0.05) / (lb + 0.05)


PAIRS = [('ink', 'card'), ('teal', 'card'), ('mute', 'card'), ('hi_ink', 'gold'), ('ink', 'paper'), ('head_ink', 'head_bg'), ('head_sub', 'head_bg'),
         ('cap_en', 'cap_stroke'), ('cap_zh', 'cap_stroke'), ('end_ink', 'end_bg'), ('end_sub', 'end_bg')]
BASE = dict(ink=(14, 33, 46), teal=(11, 79, 92), mute=(110, 120, 124), card=(255, 255, 255), gold=(255, 201, 60), paper=(248, 245, 238), hi_ink=(14, 33, 46),
            head_ink=(14, 33, 46), head_sub=(11, 79, 92), head_bg=(255, 255, 255), cap_en=(255, 255, 255), cap_zh=(255, 214, 10), cap_stroke=(10, 20, 28),
            end_ink=(14, 33, 46), end_sub=(11, 79, 92), end_bg=(255, 255, 255))


def check(base=None):
    out, bad = [], 0
    for n in NAMES:
        c = dict(base or BASE); c.update(T[n]['c'])
        rs = [(f'{a}/{b}', contrast(c[a], c[b])) for a, b in PAIRS]
        lo = min(r for _, r in rs); bad += lo < 4.5 and n != 'SKETCHBOOK'    # SKETCHBOOK = the original look, kept unchanged by order
        out.append((n, lo, rs))
    return out, bad


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['check']:
        try:
            import build as B; base = dict(BASE); base.update({k: v for k, v in B.C.items() if k in BASE})
        except Exception: base = None
        out, bad = check(base)
        for n, lo, rs in out: print(f'{n:<11} min {lo:5.2f}  ' + '  '.join(f'{k} {v:.1f}' for k, v in rs))
        print('CONTRAST', 'PASS' if not bad else f'FAIL ({bad})'); sys.exit(1 if bad else 0)
    print(__doc__)
