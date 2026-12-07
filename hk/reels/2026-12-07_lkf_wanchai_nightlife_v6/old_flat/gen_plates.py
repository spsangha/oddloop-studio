#!/usr/bin/env python3
"""LKF + Wan Chai night out (theme LANTERN): drawn in code with pycairo, flat painted colour, no glow, no neon tubes, no people.
Scenes (VO times from words.json): 0 LKF lane at dusk with paper lanterns (hook) | 4.66 Lockhart Road, Wan Chai: painted
signboards, Exit A1, pint glass + street clock to 9pm | (12.17 map beat, template) | 14.67 tram pulls in | 15.8 the lane up
from Central Exit D2 | 17.18 bar counter: painted board, glasses, clock to 10pm | 20.56 end card over the map (template).
usage: python3 gen_plates.py plates [f0,f1,...]   or   python3 gen_plates.py out.jpg <frame>     30 fps, 1080x1920"""
import cairo, math, os, sys
import numpy as np
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
N = 630                                                       # 0 .. 21.0 s (the end card sits on the map after 20.56)
T_WC, T_A1, T_PINT, T_MAP, T_TRAM, T_D2, T_BAR, T_END = 4.66, 6.4, 7.25, 12.17, 14.67, 15.8, 17.18, 20.56
SKY_T = (0.050, 0.078, 0.180); SKY_B = (0.20, 0.22, 0.38); DUSK = (0.42, 0.30, 0.40)
LANT = (0.965, 0.55, 0.17); LANT_D = (0.74, 0.33, 0.09); CREAM = (0.99, 0.93, 0.82); INK = (0.07, 0.09, 0.19)
BLD = (0.11, 0.15, 0.28); BLD2 = (0.15, 0.19, 0.34); WIN = (0.98, 0.80, 0.48); WIN_D = (0.20, 0.25, 0.42)
WOOD = (0.40, 0.25, 0.15); WOOD_D = (0.27, 0.16, 0.10); RED = (0.70, 0.17, 0.14); GREEN = (0.10, 0.36, 0.24); ROAD = (0.17, 0.18, 0.27)
ZH, EN, HAND = 'Noto Sans CJK HK', 'Montserrat', 'Patrick Hand'


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def nz(i, k=0): x = math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return x - math.floor(x)
def lerp(a, b, u): return a + (b - a) * u
def mix(c1, c2, u): return tuple(lerp(a, b, u) for a, b in zip(c1, c2))


def txt(cr, s, x, y, size, col, face=EN, bold=True, anchor='mm', a=1.0):
    cr.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size); e = cr.text_extents(s)
    dx = {'l': 0, 'm': 0.5, 'r': 1}[anchor[0]] * e.x_advance; dy = {'t': 0, 'm': 0.5, 'b': 1}[anchor[1]]
    cr.move_to(x - dx - e.x_bearing * 0, y - e.y_bearing - e.height * dy); cr.set_source_rgba(*col, a); cr.show_text(s)


def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2); cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()


def planks(cr, y0, y1, base, step=46, seed=0):
    """vertical boards / setts: alternate shades so every row has visible detail"""
    x = 0; i = 0
    while x < W:
        w = step * (0.8 + 0.4 * nz(i, seed)); cr.set_source_rgb(*mix(base, INK, 0.10 + 0.22 * nz(i, seed + 1))); cr.rectangle(x, y0, w - 4, y1 - y0); cr.fill()
        x += w; i += 1


def zebra(cr, y0, y1, off=0.0):
    cr.set_source_rgba(*CREAM, 0.55)
    for k in range(-1, 13):
        x = (k * 96 + off) % (W + 96) - 48; cr.rectangle(x, y0, 52, y1 - y0); cr.fill()


def sky(cr, y1=H, warm=0.0):
    g = cairo.LinearGradient(0, 0, 0, y1); g.add_color_stop_rgb(0, *SKY_T); g.add_color_stop_rgb(0.75, *mix(SKY_B, DUSK, warm)); g.add_color_stop_rgb(1, *mix(SKY_B, DUSK, warm * 1.4))
    cr.set_source(g); cr.rectangle(0, 0, W, y1); cr.fill()


def lantern(cr, x, y, r, sway=0.0, col=LANT):
    """paper lantern, flat painted (no glow): cord, caps, ribs, tassel"""
    cr.save(); cr.translate(x, y); cr.rotate(sway)
    cr.set_source_rgb(*INK); cr.set_line_width(max(1, r * 0.08)); cr.move_to(0, -r * 1.6); cr.line_to(0, -r * 0.9); cr.stroke()
    cr.save(); cr.scale(1.0, 0.82); cr.arc(0, 0, r, 0, 2 * math.pi); cr.restore(); cr.set_source_rgb(*col); cr.fill()
    cr.set_source_rgb(*LANT_D); cr.set_line_width(max(1, r * 0.07))
    for k in (-0.55, 0.0, 0.55):
        cr.save(); cr.scale(max(0.05, abs(k) if k else 0.04), 0.82); cr.arc(0, 0, r, -math.pi / 2, math.pi / 2); cr.restore(); cr.stroke()
        if k: cr.save(); cr.scale(abs(k), 0.82); cr.arc(0, 0, r, math.pi / 2, 1.5 * math.pi); cr.restore(); cr.stroke()
    cr.set_source_rgb(*INK); cr.rectangle(-r * 0.42, -r * 0.92, r * 0.84, r * 0.2); cr.fill(); cr.rectangle(-r * 0.42, r * 0.72, r * 0.84, r * 0.2); cr.fill()
    cr.set_source_rgb(*RED); cr.set_line_width(max(1, r * 0.1)); cr.move_to(0, r * 0.92); cr.line_to(0, r * 1.45); cr.stroke()
    cr.restore()


def lantern_string(cr, p0, p1, sag, n, r, t, seed=0):
    cr.set_source_rgb(*INK); cr.set_line_width(max(1.2, r * 0.07))
    pts = []
    for k in range(41):
        u = k / 40; x = lerp(p0[0], p1[0], u); y = lerp(p0[1], p1[1], u) + sag * 4 * u * (1 - u); pts.append((x, y))
    cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    cr.stroke()
    for i in range(n):
        u = (i + 0.5) / n; x = lerp(p0[0], p1[0], u); y = lerp(p0[1], p1[1], u) + sag * 4 * u * (1 - u)
        lantern(cr, x, y + r * 1.6, r, 0.06 * math.sin(t * 1.7 + i * 1.3 + seed), LANT if (i + seed) % 3 else (0.93, 0.36, 0.20))


def vsign(cr, x, y, w, chars, bg, fg, face=ZH, size=None):
    """vertical painted signboard hung off a facade (plain words only, no brand marks)"""
    size = size or w * 0.62; h = len(chars) * size * 1.12 + size * 0.5
    cr.set_source_rgb(*WOOD_D); cr.rectangle(x - w * 0.55, y - 6, w * 1.1, h + 12); cr.fill()
    cr.set_source_rgb(*bg); cr.rectangle(x - w / 2, y, w, h); cr.fill()
    for i, ch in enumerate(chars): txt(cr, ch, x, y + size * 0.3 + i * size * 1.12 + size * 0.55, size, fg, face)
    return h


def quad_pt(q, u, v):
    """bilinear point in quad q = (near-top, far-top, far-bottom, near-bottom); u along depth, v down"""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = q
    tx, ty = lerp(ax, bx, u), lerp(ay, by, u); bx2, by2 = lerp(dx, cx, u), lerp(dy, cy, u)
    return lerp(tx, bx2, v), lerp(ty, by2, v)


def depth(k):                                              # perspective spacing 0..1 (near..far)
    return 1 - 1 / (1 + k * 0.55)


# ---- scene 1 / 3b: the sloping LKF lane at dusk -------------------------------------------------------------------
def sc_lane(cr, t, variant='hook'):
    walk = t * 0.035 if variant == 'hook' else (t - T_D2) * 0.05
    zoom = 1.0 + (0.05 * t if variant == 'hook' else 0.04 * (t - T_D2))
    cr.save(); cr.translate(540, 700); cr.scale(zoom, zoom); cr.translate(-540, -700)
    sky(cr, 900, warm=0.6 if variant == 'hook' else 0.3)
    # distant hillside towers (the lane climbs toward the Mid-Levels)
    for i in range(9):
        x = 360 + i * 45; hh = 120 + 90 * nz(i, 3); cr.set_source_rgb(*mix(BLD2, SKY_B, 0.45)); cr.rectangle(x, 640 - hh, 40, hh + 80); cr.fill()
        for j in range(int(hh / 26)):
            if nz(i, j) > 0.55: cr.set_source_rgb(*mix(WIN, SKY_B, 0.35)); cr.rectangle(x + 8 + 14 * (j % 2), 640 - hh + 10 + j * 26, 9, 12); cr.fill()
    # road climbing to the vanishing point (VP raised: the lane slopes up)
    VP = (540, 690)
    cr.set_source_rgb(*ROAD); cr.move_to(-300, H); cr.line_to(W + 300, H); cr.line_to(VP[0] + 50, VP[1]); cr.line_to(VP[0] - 50, VP[1]); cr.close_path(); cr.fill()
    cr.set_source_rgba(*CREAM, 0.16); cr.set_line_width(2)
    for k in range(40):                                    # paving courses coming toward us as we walk uphill
        u = depth(k + (walk * 40) % 1.0)
        y = lerp(H, VP[1], u); half = lerp(W / 2 + 300, 50, u); cr.move_to(540 - half, y); cr.line_to(540 + half, y); cr.stroke()
    cr.set_source_rgba(*CREAM, 0.20); cr.set_line_width(6)
    for k in range(-16, 17):                               # sett joints converging on the VP (row detail on the paving)
        cr.move_to(540 + k * 90, H + 300); cr.line_to(VP[0] + k * 3, VP[1]); cr.stroke()
    cr.set_source_rgba(*LANT, 0.30)                        # warm lamp pools on the paving (flat, soft-edged shapes, not glow)
    for k in range(4):
        u = depth(1.5 + k * 2.2); y = lerp(H, VP[1], u); half = lerp(W / 2 + 300, 50, u)
        cr.save(); cr.translate(540, y); cr.scale(half * 0.7, max(4, 60 * (1 - u))); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore(); cr.fill()
    # facades left and right
    L = ((0, -120), (VP[0] - 70, 500), (VP[0] - 70, VP[1] + 18), (0, 1720)); R = ((W, -120), (VP[0] + 70, 500), (VP[0] + 70, VP[1] + 18), (W, 1720))
    for q, sd in ((L, 0), (R, 1)):
        cr.set_source_rgb(*BLD); cr.move_to(*q[0]);  [cr.line_to(*p) for p in q[1:]]; cr.close_path(); cr.fill()
        cols = 14; rows = 16
        for i in range(cols):
            u0 = depth(i * 0.9); u1 = depth(i * 0.9 + 0.55)
            for j in range(2, rows):
                v0, v1 = j / rows + 0.012, (j + 0.55) / rows
                lit = nz(i + sd * 50, j) > 0.42
                p = [quad_pt(q, u0, v0), quad_pt(q, u1, v0), quad_pt(q, u1, v1), quad_pt(q, u0, v1)]
                cr.set_source_rgb(*(WIN if lit else WIN_D)); cr.move_to(*p[0]); [cr.line_to(*pp) for pp in p[1:]]; cr.close_path(); cr.fill()
        # building seams
        cr.set_source_rgba(*INK, 0.6); cr.set_line_width(3)
        for i in range(0, cols, 3):
            a, b = quad_pt(q, depth(i * 0.9 - 0.2), 0), quad_pt(q, depth(i * 0.9 - 0.2), 1); cr.move_to(*a); cr.line_to(*b); cr.stroke()
    # protruding painted signboards (plain words, no logos)
    words = [('酒吧', 0), ('BAR', 1), ('餐廳', 0), ('啤酒', 1), ('蘭桂坊', 0), ('PUB', 1)] if variant == 'hook' else [('德己立街', 0), ('酒吧', 1), ('BAR', 0), ('啤酒', 1)]
    for k, (wd, sd) in enumerate(words):
        u = depth(1.2 + k * 1.35); q = L if sd == 0 else R; x, y = quad_pt(q, u, 0.36 + 0.05 * (k % 2))
        s = 1 - u; w = max(14, 118 * s); x += (w * 0.9) * (1 if sd == 0 else -1)
        lim = 520 / zoom - w * 0.6 - 12; x = 540 + max(-lim, min(lim, x - 540))   # whole board stays in frame (no cut words)
        bg = (CREAM, (0.93, 0.36, 0.20), LANT, (0.16, 0.42, 0.40))[k % 4]; fg = INK if bg in (CREAM, LANT) else CREAM
        vsign(cr, x, y, w, list(wd) if all(ord(c) > 255 for c in wd) else list(wd), bg, fg, ZH if ord(wd[0]) > 255 else EN, size=w * 0.6)
    # strings of paper lanterns across the lane
    for k in range(5):
        u = depth(0.25 + k * 1.6); a = quad_pt(L, u, 0.16); b = quad_pt(R, u, 0.16); s = 1 - u
        lantern_string(cr, a, b, 120 * s, 7, max(5, 34 * s), t, seed=k)
    cr.restore()
    if variant == 'd2':                                    # Central Exit D2 + street name plates (plain text)
        k = ease((t - T_D2) / 0.35)
        cr.save(); cr.translate(0, (1 - k) * 40)
        cr.set_source_rgb(*CREAM); rrect(cr, 600, 1450, 400, 120, 16); cr.fill(); cr.set_source_rgb(*INK); rrect(cr, 610, 1460, 120, 100, 12); cr.fill()
        txt(cr, 'D2', 670, 1510, 62, CREAM); txt(cr, 'Exit 出口', 750, 1490, 40, INK, ZH, anchor='lm'); txt(cr, 'Central 中環', 750, 1540, 34, INK, ZH, anchor='lm')
        cr.restore()


# ---- scene 2: Lockhart Road, Wan Chai -----------------------------------------------------------------------------
def tonglau(cr, x, w, top, seed):
    cr.set_source_rgb(*mix(BLD, BLD2, nz(seed, 1))); cr.rectangle(x, top, w, 1500 - top); cr.fill()
    cr.set_source_rgba(*INK, 0.7); cr.rectangle(x, top, w, 14); cr.fill()
    fl = int((1380 - top) / 92)
    for j in range(fl):
        y = top + 40 + j * 92; cr.set_source_rgba(*INK, 0.5); cr.rectangle(x + 10, y + 62, w - 20, 8); cr.fill()      # balcony ledges
        for i in range(3):
            wx = x + 18 + i * (w - 36) / 3
            cr.set_source_rgb(*(WIN if nz(seed * 7 + i, j) > 0.45 else WIN_D)); cr.rectangle(wx, y, (w - 36) / 3 - 14, 56); cr.fill()


def clock(cr, x, y, r, hh, mm, a=1.0):
    cr.set_source_rgba(*WOOD_D, a); cr.arc(x, y, r + 10, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*CREAM, a); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*INK, a); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(12):
        an = k * math.pi / 6; cr.set_line_width(5 if k % 3 == 0 else 2.5)
        cr.move_to(x + math.sin(an) * r * 0.80, y - math.cos(an) * r * 0.80); cr.line_to(x + math.sin(an) * r * 0.92, y - math.cos(an) * r * 0.92); cr.stroke()
    ah = (hh % 12 + mm / 60) * math.pi / 6; am = mm * math.pi / 30
    cr.set_line_width(10); cr.move_to(x, y); cr.line_to(x + math.sin(ah) * r * 0.5, y - math.cos(ah) * r * 0.5); cr.stroke()
    cr.set_line_width(6); cr.set_source_rgba(*LANT_D, a); cr.move_to(x, y); cr.line_to(x + math.sin(am) * r * 0.78, y - math.cos(am) * r * 0.78); cr.stroke()
    cr.set_source_rgba(*INK, a); cr.arc(x, y, 9, 0, 2 * math.pi); cr.fill()


def pint(cr, x, y, s, fill=1.0, a=1.0):
    """a plain pint glass (no brand): amber beer, cream foam"""
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    def glass(): cr.move_to(-70, -200); cr.line_to(70, -200); cr.line_to(56, 120); cr.curve_to(54, 140, -54, 140, -56, 120); cr.close_path()
    glass(); cr.set_source_rgba(0.80, 0.86, 0.95, 0.22 * a); cr.fill()
    cr.save(); glass(); cr.clip(); top = lerp(140, -170, fill)
    cr.set_source_rgba(0.93, 0.58, 0.16, a); cr.rectangle(-80, top, 160, 400); cr.fill()
    cr.set_source_rgba(*CREAM, a); cr.rectangle(-80, top - 34, 160, 38); cr.fill(); cr.restore()
    glass(); cr.set_source_rgba(*CREAM, 0.85 * a); cr.set_line_width(5); cr.stroke()
    cr.set_source_rgba(1, 1, 1, 0.35 * a); cr.set_line_width(8); cr.move_to(-44, -170); cr.line_to(-36, 90); cr.stroke()
    cr.restore()


def sc_lockhart(cr, t):
    u = t - T_WC; pan = u * 70
    sky(cr, 700, warm=0.25)
    x = -pan % 300 - 300; i = int(pan // 300)
    while x < W + 300:
        tonglau(cr, x, 296, 140 + 130 * nz(i, 5), i); x += 300; i += 1
    cr.set_source_rgb(*ROAD); cr.rectangle(0, 1500, W, 420); cr.fill()                       # Lockhart Road
    cr.set_source_rgb(0.30, 0.30, 0.40); cr.rectangle(0, 1470, W, 40); cr.fill()             # kerb / footpath
    cr.set_source_rgba(*CREAM, 0.55); cr.set_line_width(6); cr.set_dash([60, 50], -pan * 1.2)
    cr.move_to(0, 1700); cr.line_to(W, 1700); cr.stroke(); cr.set_dash([])
    planks(cr, 1470, 1510, (0.36, 0.36, 0.46), 60, 4); zebra(cr, 1760, 1920, -pan * 1.2)
    cr.set_source_rgba(*CREAM, 0.5)
    for k in range(-2, 14):                                # painted road words / arrows strip (row detail on the carriageway)
        x = (k * 150 - pan * 1.2) % (W + 300) - 150; cr.rectangle(x, 1560, 70, 14); cr.fill(); cr.rectangle(x + 28, 1574, 14, 60); cr.fill()
    # hanging painted signboards (plain words) at two depths
    WORDS = ['酒吧', '啤酒', '灣仔', '駱克道', 'BAR', '小食', '茶餐廳', 'PUB']
    for k in range(10):
        sx = (k * 230 - pan * 1.25) % (W + 460) - 230; wd = WORDS[k % len(WORDS)]
        bg = (CREAM, (0.93, 0.36, 0.20), LANT, (0.16, 0.42, 0.40), RED)[k % 5]; fg = INK if bg in (CREAM, LANT) else CREAM
        ea = max(0.0, min(1.0, (min(sx, W - sx) - 70) / 60))            # fade near the edges: a board is never cut by the frame
        if ea <= 0: continue
        cr.push_group()
        cr.set_source_rgb(*INK); cr.set_line_width(5); cr.move_to(sx, 300 + 70 * (k % 3)); cr.line_to(sx, 300 + 70 * (k % 3) + 30); cr.stroke()
        vsign(cr, sx, 330 + 70 * (k % 3), 96, list(wd) if ord(wd[0]) > 255 else list(wd), bg, fg, ZH if ord(wd[0]) > 255 else EN, size=56)
        cr.pop_group_to_source(); cr.paint_with_alpha(ea)
    # lantern string along the street front
    lantern_string(cr, (-40, 250), (W + 40, 270), 70, 8, 30, t, seed=3)
    # Exit A1 + street name plate (plain text)
    k = ease((t - (T_A1 - 0.4)) / 0.35) * (1 - ease((t - T_PINT - 1.0) / 0.4))
    if k > 0.01:
        cr.save(); cr.translate(0, (1 - k) * 40)
        cr.set_source_rgba(*CREAM, k); rrect(cr, 600, 1530, 400, 120, 16); cr.fill(); cr.set_source_rgba(*INK, k); rrect(cr, 610, 1540, 120, 100, 12); cr.fill()
        txt(cr, 'A1', 670, 1590, 62, CREAM, a=k); txt(cr, 'Exit 出口', 750, 1570, 40, INK, ZH, anchor='lm', a=k); txt(cr, 'Wan Chai 灣仔', 750, 1620, 34, INK, ZH, anchor='lm', a=k)
        cr.set_source_rgba(0.12, 0.20, 0.45, k); rrect(cr, 120, 1080 - (1 - k) * 20, 420, 110, 10); cr.fill()                 # street name plate
        cr.set_source_rgba(*CREAM, k); cr.set_line_width(4); rrect(cr, 130, 1090 - (1 - k) * 20, 400, 90, 8); cr.stroke()
        txt(cr, '駱克道', 330, 1112 - (1 - k) * 20, 40, CREAM, ZH, a=k); txt(cr, 'LOCKHART ROAD', 330, 1158 - (1 - k) * 20, 30, CREAM, a=k)
        cr.restore()
    # the pint and the street clock running to 9pm
    if t >= T_PINT - 0.3:
        v = ease((t - T_PINT + 0.3) / 0.5)
        pint(cr, 790, 1120 + (1 - v) * 500, 1.0, fill=min(1.0, 0.2 + (t - T_PINT) / 1.2), a=v)
        mins = min(59.5, 38 + (t - T_PINT) * 6.5); cy = 790 + (1 - v) * 40
        cr.set_source_rgba(*INK, 0.85 * v); rrect(cr, 470, cy - 100, 430, 200, 24); cr.fill()      # backing plate: clock sits clear of the boards
        clock(cr, 800, cy, 80, 8, mins, v)
        txt(cr, 'until 9pm', 600, cy, 40, CREAM, anchor='mm', a=v)


# ---- scene 3a: the tram pulls in ------------------------------------------------------------------------------------
def tram(cr, x, y, s=1.0):
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    cr.set_source_rgb(*GREEN); rrect(cr, -360, -520, 720, 520, 26); cr.fill()                              # body
    cr.set_source_rgb(*CREAM); cr.rectangle(-360, -270, 720, 34); cr.fill(); cr.rectangle(-360, -500, 720, 18); cr.fill()
    for row, yy in ((0, -470), (1, -220)):
        for i in range(6):
            cr.set_source_rgb(*WIN); rrect(cr, -330 + i * 112, yy, 92, 120 if row == 0 else 130, 10); cr.fill()
    cr.set_source_rgb(*INK); cr.rectangle(-360, -40, 720, 40); cr.fill()
    for wx in (-220, 220): cr.arc(wx, 4, 34, 0, 2 * math.pi); cr.fill()
    if x + 170 * s < W - 10:
        cr.set_source_rgb(*CREAM); rrect(cr, -160, -590, 320, 64, 10); cr.fill(); txt(cr, 'WESTERN MARKET  上環', 0, -558, 22, INK, ZH)
    cr.set_source_rgb(*INK); cr.set_line_width(5); cr.move_to(0, -590); cr.line_to(-60, -720); cr.stroke()   # trolley pole
    cr.restore()


def sc_tram(cr, t):
    u = t - T_TRAM
    sky(cr, 1100, warm=0.2)
    for i in range(14):                                    # taller towers behind (Central skyline, plain blocks)
        x = i * 80 - 20; top = 30 + 160 * nz(i, 11); cr.set_source_rgb(*mix(BLD2, SKY_B, 0.35)); cr.rectangle(x, top, 70, 900); cr.fill()
        for j in range(int((330 - top) / 30) + 1):
            if nz(i, j + 40) > 0.5: cr.set_source_rgb(*mix(WIN, SKY_B, 0.3)); cr.rectangle(x + 12 + 26 * (j % 2), top + 14 + j * 30, 14, 14); cr.fill()
    for i in range(6):
        x = i * 200 - 60; tonglau(cr, x, 196, 260 + 140 * nz(i, 9), i + 20)
    cr.set_source_rgb(*ROAD); cr.rectangle(0, 1380, W, 540); cr.fill()
    cr.set_source_rgba(0.55, 0.55, 0.62, 1); cr.set_line_width(6)
    planks(cr, 1480, 1650, ROAD, 70, 7); zebra(cr, 1650, 1920, 20)
    cr.set_source_rgba(0.55, 0.55, 0.62, 1); cr.set_line_width(6)
    for y in (1440, 1470): cr.move_to(0, y); cr.line_to(W, y); cr.stroke()                               # rails
    cr.set_source_rgb(*INK); cr.set_line_width(4); cr.move_to(0, 760); cr.line_to(W, 740); cr.stroke()     # overhead wire
    x = 540 + 900 * (1 - ease(u / 0.9))
    tram(cr, x, 1440, 1.0)
    lantern_string(cr, (-40, 300), (W + 40, 330), 60, 7, 28, t, seed=5)


# ---- scene 3c: the bar counter in LKF --------------------------------------------------------------------------------
def sc_bar(cr, t):
    u = t - T_BAR
    cr.set_source_rgb(0.09, 0.12, 0.24); cr.paint()
    cr.set_source_rgba(*INK, 0.5); cr.set_line_width(3)
    for k in range(12): cr.move_to(k * 100 + 30, 0); cr.line_to(k * 100 + 30, 1300); cr.stroke()          # panelled wall
    # painted board with the venue name as plain text + the official happy-hour hours
    k = ease(u / 0.4)
    cr.save(); cr.translate(0, (1 - k) * -40)
    cr.set_source_rgb(*WOOD_D); rrect(cr, 150, 330, 780, 300, 20); cr.fill(); cr.set_source_rgb(*WOOD); rrect(cr, 166, 346, 748, 268, 14); cr.fill()
    cr.set_source_rgb(*LANT); cr.rectangle(196, 380, 688, 6); cr.fill(); cr.rectangle(196, 574, 688, 6); cr.fill()
    txt(cr, 'THE CHINA BAR', 540, 440, 76, CREAM); txt(cr, 'HAPPY HOUR 4PM – 10PM', 540, 525, 46, LANT)
    cr.restore()
    for i, x in enumerate((-40, 1120)): lantern(cr, 90 + i * 900, 230, 46, 0.05 * math.sin(t * 1.6 + i))
    clock(cr, 790, 730, 85, 9, min(59.5, 36 + u * 7.5))
    txt(cr, 'until 10pm', 790, 858, 40, CREAM)
    cr.set_source_rgb(*WOOD); cr.rectangle(0, 1180, W, 90); cr.fill(); planks(cr, 1270, 1920, WOOD, 60, 9)
    cr.set_source_rgba(*CREAM, 0.12); cr.rectangle(0, 1180, W, 10); cr.fill()
    for i in range(3):
        v = ease((u - 0.2 - i * 0.25) / 0.4); pint(cr, 520 + i * 150, 1185 - 140 * 0.75 + (1 - v) * 60, 0.75, fill=1.0, a=v)


def frame(f, out):
    t = f / FPS
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(sf)
    if t < T_WC: sc_lane(cr, t, 'hook')
    elif t < T_MAP: sc_lockhart(cr, t)
    elif t < T_TRAM: sc_lockhart(cr, T_MAP - 0.01)            # map scene covers this span (template); keep a valid plate
    elif t < T_D2: sc_tram(cr, t)
    elif t < T_BAR: sc_lane(cr, t, 'd2')
    else: sc_bar(cr, t)
    a = np.ndarray((H, W, 4), np.uint8, sf.get_data(), strides=(sf.get_stride(), 4, 1))
    Image.fromarray(a[:, :, [2, 1, 0]].copy()).save(out if out.endswith('.jpg') else f'{out}/{f:04d}.jpg', quality=90)


def job(a): frame(*a)


if __name__ == '__main__':
    out = sys.argv[1]
    if out.endswith('.jpg'): frame(int(sys.argv[2]), out); sys.exit()
    os.makedirs(out, exist_ok=True)
    fs = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(N)
    with Pool(4) as P: P.map(job, [(f, out) for f in fs], chunksize=8)
