#!/usr/bin/env python3
"""Chiikawa Clinic zone at MOKO, Mong Kok: free entry with a free Klook slot. Hand-drawn pencil + wash (pycairo), all code-drawn:
shopfront, appointment card, Exit D, shelves, wall clock, walk-in door. Generic round plush shapes, never the licensed characters or logos.
Paper grain: ambientCG Paper001 (CC0). Usage: python3 gen_plates.py <out_dir> [frames]  30 fps, 1080x1920"""
import cairo, math, os, sys
import numpy as np
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
N = 690                                                     # 0 .. 23.0 s; the end card (reel_render.py) sits over the last scene
INK = (0.13, 0.20, 0.42); PEN = (0.12, 0.12, 0.17); RED = (0.84, 0.22, 0.20); GOLD = (0.97, 0.76, 0.18)
MINT = (0.66, 0.86, 0.80); PINK = (0.97, 0.74, 0.80); CREAM = (1.0, 0.96, 0.88); BLUE = (0.60, 0.77, 0.94); WOOD = (0.80, 0.60, 0.40)
TEAL = (0.10, 0.30, 0.34); ECG = (0.45, 1.0, 0.62); YEL = (0.99, 0.84, 0.25)
FONT = 'Patrick Hand'; ZH = 'Noto Sans CJK HK'
# scene starts from VO word times (words.json)
T_CARD, T_FREE, T_KLOOK, T_EXIT, T_ESC, T_SHELF, T_PHOTO, T_ITEMS, T_100 = 2.8, 3.15, 4.58, 5.35, 7.5, 9.05, 11.65, 12.85, 13.25
T_CLOCK, T_LOSE, T_WALK, T_DEC, T_END = 14.6, 16.8, 17.6, 19.78, 20.55
CUTS = (T_CARD, T_EXIT, T_ESC, T_SHELF, T_PHOTO, T_ITEMS, T_CLOCK, T_WALK, T_END)


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def back(u): u = max(0.0, min(1.0, u)); return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2
def nz(i, k=0): x = math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return (x - math.floor(x)) * 2 - 1


_PAPER = None
def paper_surf():
    global _PAPER
    if _PAPER is None:
        im = Image.open(f'{HERE}/assets/ambientcg_Paper001_color.jpg').convert('RGB').resize((1080, 632))
        a = np.asarray(im).astype(np.float32) / 255; a = 0.35 + 0.65 * a; a = a * np.array([1.0, 0.975, 0.93])
        a = (np.clip(a, 0, 1) * 255).astype(np.uint8)
        b = np.dstack([a[:, :, 2], a[:, :, 1], a[:, :, 0], np.full(a.shape[:2], 255, np.uint8)]).copy()
        _PAPER = (cairo.ImageSurface.create_for_data(b, cairo.FORMAT_ARGB32, 1080, 632), b)
    return _PAPER[0]


class Pen:
    def __init__(s, cr, f): s.cr = cr; s.seed = f // 3
    def line(s, pts, col=INK, w=4.0, a=1.0, j=1.4, prog=1.0):
        cr = s.cr; n = len(pts)
        if n < 2 or prog <= 0: return
        m = max(2, int(round(1 + (n - 1) * min(1, prog))))
        cr.set_source_rgba(*col, a); cr.set_line_width(w); cr.set_line_cap(1); cr.set_line_join(1)
        for i in range(m):
            x, y = pts[i]; x += nz(i + s.seed * 7.1, x * 0.01) * j; y += nz(i + s.seed * 3.3, y * 0.01) * j
            cr.move_to(x, y) if i == 0 else cr.line_to(x, y)
        cr.stroke()
        if w >= 2.5 and j > 0.5:
            cr.set_source_rgba(*col, a * 0.45); cr.set_line_width(w * 0.6)
            for i in range(m):
                x, y = pts[i]; x += nz(i + s.seed * 5.7, 3 + x * 0.013) * j * 2.2; y += nz(i + s.seed * 2.9, 7 + y * 0.013) * j * 2.2
                cr.move_to(x, y) if i == 0 else cr.line_to(x, y)
            cr.stroke()
    def wash(s, pts, col, a=0.45):
        cr = s.cr; cr.set_source_rgba(*col, a); cr.move_to(*pts[0])
        for q in pts[1:]: cr.line_to(*q)
        cr.close_path(); cr.fill()
    def circ(s, cx, cy, r, col=PEN, w=4, fill=None, a=1.0, prog=1.0):
        if fill: s.cr.set_source_rgba(*fill[:3], fill[3] if len(fill) > 3 else a); s.cr.arc(cx, cy, r, 0, 2 * math.pi); s.cr.fill()
        if w > 0: s.line([(cx + r * math.cos(2 * math.pi * k / 36 - 1.6), cy + r * math.sin(2 * math.pi * k / 36 - 1.6)) for k in range(37)], col, w, a, j=1.0, prog=prog)
    def text(s, txt, x, y, size, col=INK, a=1.0, anchor='l', rot=0.0, font=FONT, bold=False):
        cr = s.cr; cr.select_font_face(font, 0, 1 if bold else 0); cr.set_font_size(size); w = cr.text_extents(txt).x_advance
        cr.save(); cr.translate(x, y); cr.rotate(rot); cr.move_to({'l': 0, 'c': -w / 2, 'r': -w}[anchor], 0)
        cr.set_source_rgba(*col, a); cr.show_text(txt); cr.restore(); return w


def rr(x, y, w, h, r, n=6):
    """rounded-rect outline points (closed)"""
    P = []
    for cx, cy, a0 in ((x + w - r, y + r, -math.pi / 2), (x + w - r, y + h - r, 0), (x + r, y + h - r, math.pi / 2), (x + r, y + r, math.pi)):
        P += [(cx + r * math.cos(a0 + math.pi / 2 * k / n), cy + r * math.sin(a0 + math.pi / 2 * k / n)) for k in range(n + 1)]
    return P + P[:1]


def box(p, x, y, w, h, r, fill, fa=1.0, col=PEN, lw=4, j=1.2):
    P = rr(x, y, w, h, r); p.wash(P, fill, fa); p.line(P, col, lw, 1.0, j=j)


def tag(p, x, y, txt, size, col, rot=0.0, a=1.0, txtcol=(1, 1, 1), sc=1.0):
    cr = p.cr; cr.save(); cr.translate(x, y); cr.rotate(rot); cr.scale(sc, sc)
    cr.select_font_face(FONT, 0, 1); cr.set_font_size(size); w = cr.text_extents(txt).x_advance
    P = [(-w / 2 - 34, -size * 0.85), (w / 2 + 24, -size * 0.85), (w / 2 + 24, size * 0.42), (-w / 2 - 34, size * 0.42), (-w / 2 - 58, -size * 0.21)]
    p.wash(P, col, 0.95 * a); p.line(P + P[:1], PEN, 4, a, j=0.8); p.circ(-w / 2 - 30, -size * 0.21, 8, PEN, 3, fill=(1, 1, 1, a), a=a)
    cr.move_to(-w / 2, 0); cr.set_source_rgba(*txtcol, a); cr.show_text(txt); cr.restore()




def zh(p, txt, x, y, size, col=PEN, a=1.0, anchor='l'):
    return p.text(txt, x, y, size, col, a, anchor, font=ZH, bold=True)


# ---- shared backdrop pieces (every one runs edge to edge, so no flat paper band) ----
def stripes(p, y0, y1, c1, c2, w=54, a=1.0, off=0.0):
    p.wash([(0, y0), (W, y0), (W, y1), (0, y1)], c1, a)
    for k in range(-1, W // w + 2):
        if k % 2: continue
        x = k * w + off % (2 * w)
        p.wash([(x, y0), (x + w, y0), (x + w, y1), (x, y1)], c2, a)


def crosses(p, y0, y1, col, a=0.5, step=120, off=0.0):
    for j in range(int((y1 - y0) // step) + 1):
        for k in range(-1, W // step + 2):
            x = k * step + (j % 2) * step / 2 + off % step; y = y0 + 50 + j * step
            if y > y1 - 20: continue
            p.line([(x - 14, y), (x + 14, y)], col, 7, a, j=0.4); p.line([(x, y - 14), (x, y + 14)], col, 7, a, j=0.4)


def tiles(p, y0, c1=(0.93, 0.93, 0.90), c2=(0.78, 0.84, 0.86), s=96, off=0.0):
    p.wash([(0, y0), (W, y0), (W, H), (0, H)], c1, 1.0)
    for j in range(int((H - y0) // s) + 1):
        for k in range(-1, W // s + 2):
            if (j + k) % 2: continue
            x = k * s + off % (2 * s); y = y0 + j * s
            p.wash([(x, y), (x + s, y), (x + s, y + s), (x, y + s)], c2, 1.0)
    p.line([(0, y0), (W, y0)], PEN, 5, j=1)


def ceiling(p, y1, t, col=(0.95, 0.95, 0.97)):
    p.wash([(0, 0), (W, 0), (W, y1), (0, y1)], col, 1.0)
    for k in range(4):
        x = 60 + k * 270
        box(p, x, y1 * 0.35, 200, 34, 14, (1.0, 0.98, 0.80), 1.0, lw=3)
        p.wash([(x + 10, y1 * 0.35 + 34), (x + 190, y1 * 0.35 + 34), (x + 230, y1), (x - 30, y1)], (1.0, 0.97, 0.75), 0.25)
    p.line([(0, y1), (W, y1)], PEN, 5, j=1)


def ecg(p, t, y=1700):
    """heart-monitor strip above the captions; the trace scrolls and spikes hard at every scene change"""
    p.wash([(0, y - 62), (W, y - 62), (W, y + 48), (0, y + 48)], TEAL, 1.0)
    for k in range(0, W + 1, 45): p.line([(k, y - 62), (k, y + 48)], (0.2, 0.45, 0.48), 2, 0.8, j=0)
    for yy in (y - 30, y, y + 30): p.line([(0, yy), (W, yy)], (0.2, 0.45, 0.48), 2, 0.8, j=0)
    boost = max([0.0] + [max(0.0, 1 - abs(t - c) / 0.35) for c in CUTS])
    pts = []
    for i in range(0, W + 1, 6):
        u = (i / W * 2.2 + t * 1.25) % 1.0                         # one beat per ~0.8 s of screen
        if 0.40 < u < 0.44: v = -(u - 0.40) / 0.04
        elif 0.44 <= u < 0.50: v = -1 + (u - 0.44) / 0.06 * 1.6
        elif 0.50 <= u < 0.54: v = 0.6 - (u - 0.50) / 0.04 * 0.6
        elif 0.70 < u < 0.80: v = -0.18 * math.sin((u - 0.70) / 0.10 * math.pi)
        else: v = 0
        pts.append((i, y + v * (40 + 18 * boost)))
    p.line(pts, ECG, 5 + 3 * boost, 1.0, j=0)
    hx = (t * 260) % W; p.circ(hx, y, 7, ECG, 0, fill=(1, 1, 1, 0.9))


def plush(p, cx, cy, r, col, t, hat='nurse', k=0):
    """generic round plush (not a licensed character): body, dot eyes, blush, a nurse cap or a doctor's head mirror"""
    bob = math.sin(t * 5 + k * 1.7) * r * 0.05; cy += bob
    p.circ(cx, cy, r, PEN, 4, fill=(*col, 1.0))
    for ex in (-0.32, 0.32): p.circ(cx + ex * r, cy - 0.05 * r, r * 0.07, PEN, 0, fill=(*PEN, 1.0))
    for ex in (-0.55, 0.55): p.circ(cx + ex * r, cy + 0.2 * r, r * 0.12, PEN, 0, fill=(0.98, 0.55, 0.60, 0.7))
    p.line([(cx - 0.1 * r, cy + 0.18 * r), (cx, cy + 0.25 * r), (cx + 0.1 * r, cy + 0.18 * r)], PEN, max(2, r * 0.04), j=0.2)
    if hat == 'nurse':
        P = [(cx - 0.5 * r, cy - 0.78 * r), (cx + 0.5 * r, cy - 0.78 * r), (cx + 0.38 * r, cy - 1.12 * r), (cx - 0.38 * r, cy - 1.12 * r)]
        p.wash(P, (1, 1, 1), 1.0); p.line(P + P[:1], PEN, 3, j=0.3)
        p.line([(cx - 0.1 * r, cy - 0.95 * r), (cx + 0.1 * r, cy - 0.95 * r)], RED, max(3, r * 0.07), j=0)
        p.line([(cx, cy - 1.05 * r), (cx, cy - 0.85 * r)], RED, max(3, r * 0.07), j=0)
    else:
        p.circ(cx, cy - 0.72 * r, r * 0.22, PEN, 3, fill=(0.85, 0.92, 0.98, 1.0))
        p.line([(cx - 0.9 * r, cy - 0.62 * r), (cx + 0.9 * r, cy - 0.62 * r)], PEN, max(3, r * 0.05), j=0.3)


PCOL = [(1.0, 1.0, 1.0), (0.80, 0.90, 1.0), (1.0, 0.92, 0.70), (0.85, 0.95, 0.85), (1.0, 0.85, 0.90)]


def shelf_row(p, y, t, x0=-40, gap=150, r=56, k0=0, scroll=0.0):
    p.wash([(0, y), (W, y), (W, y + 26), (0, y + 26)], WOOD, 1.0); p.line([(0, y), (W, y)], PEN, 4, j=1)
    for k in range(-1, W // gap + 3):
        x = x0 + k * gap + scroll % gap; i = k - int(scroll // gap) + k0
        plush(p, x, y - r - 2, r, PCOL[i % 5], t, 'nurse' if i % 3 else 'doc', i)


def stamp(p, x, y, txt, size, t0, t, col=RED, rot=-0.18):
    if t < t0: return
    u = min(1.0, (t - t0) / 0.18); sc = 1.8 - 0.8 * ease(u); a = 0.25 + 0.75 * u
    cr = p.cr; cr.save(); cr.translate(x, y); cr.rotate(rot); cr.scale(sc, sc)
    cr.select_font_face(FONT, 0, 1); cr.set_font_size(size); w = cr.text_extents(txt).x_advance
    P = rr(-w / 2 - 30, -size * 0.9, w + 60, size * 1.25, 18); p.line(P, col, 10, a, j=1.5)
    cr.move_to(-w / 2, 0); cr.set_source_rgba(*col, a); cr.show_text(txt); cr.restore()


def walker(p, x, y, s, t, col=INK):
    """pencil visitor, walking (y = feet)"""
    ph = t * 7; hd = y - 300 * s
    p.circ(x, hd, 34 * s, PEN, 4, fill=(1.0, 0.88, 0.75, 1.0))
    p.wash([(x - 40 * s, hd + 40 * s), (x + 40 * s, hd + 40 * s), (x + 46 * s, y - 120 * s), (x - 46 * s, y - 120 * s)], col, 0.9)
    for sg in (1, -1):
        a = math.sin(ph) * 0.5 * sg
        p.line([(x, y - 125 * s), (x + math.sin(a) * 110 * s, y)], PEN, 9 * s, j=0.4)
        p.line([(x + sg * 36 * s, hd + 60 * s), (x + sg * 36 * s + math.sin(-a) * 70 * s, y - 150 * s)], PEN, 7 * s, j=0.4)
    box(p, x + 30 * s, y - 210 * s, 60 * s, 70 * s, 10 * s, PINK, 1.0, lw=3)          # shopping bag


# ---- scenes ----
def sc_front(p, t):
    """frame 0: the clinic shopfront full-frame, plush patients in the window, the monitor already beating"""
    ceiling(p, 150, t)
    stripes(p, 150, 1640, CREAM, (0.86, 0.95, 0.91))
    box(p, 60, 175, 960, 170, 30, PINK, 1.0, lw=5)
    p.circ(170, 260, 58, PEN, 4, fill=(1, 1, 1, 1)); p.line([(140, 260), (200, 260)], RED, 18, j=0); p.line([(170, 230), (170, 290)], RED, 18, j=0)
    p.text('CLINIC', 600, 300, 130, PEN, anchor='c', bold=True); zh(p, '診所', 920, 300, 80, RED, anchor='c')
    k = ease(t / 2.8); gx = 70 - 20 * k
    box(p, gx, 380, 1080 - 2 * gx, 1220, 26, (0.80, 0.91, 0.97), 1.0, lw=6)
    for row, y in enumerate((720, 980, 1240, 1500)):
        shelf_row(p, y, t, x0=20 + row * 50, gap=200, r=62, k0=row * 2, scroll=-t * 40 * (1 if row % 2 else -1))
    for q in range(3):                                                   # glass glints
        x = 140 + q * 330 + t * 30; p.line([(x, 420), (x + 120, 600)], (1, 1, 1), 10, 0.55, j=0.3)
    tiles(p, 1750, off=-t * 20)
    ecg(p, t)


def sc_card(p, t):
    """appointment slip on the reception desk: FREE stamp, 2 people max, the Klook slot ticks in"""
    u = t - T_CARD
    stripes(p, 0, 1000, (1.0, 0.93, 0.94), (0.98, 0.84, 0.87), off=u * 30)
    crosses(p, 0, 1000, (1, 1, 1), 0.7, off=u * 30)
    p.wash([(0, 1000), (W, 1000), (W, 1650), (0, 1650)], WOOD, 1.0)
    for k in range(4): box(p, 60 + k * 250, 1290, 220, 300, 16, (0.86, 0.66, 0.46), 1.0, lw=4); p.circ(170 + k * 250, 1440, 16, PEN, 3, fill=(*GOLD, 1.0))
    for k in range(9): p.line([(0, 1030 + k * 26), (W, 1036 + k * 26)], (0.62, 0.44, 0.28), 3, 0.6, j=2)
    p.line([(0, 1000), (W, 1000)], PEN, 5)
    k = back(u / 0.5); x = 540 + (1 - k) * 700; rot = -0.05 * (1 - k) - 0.03
    cr = p.cr; cr.save(); cr.translate(x, 650); cr.rotate(rot)
    box(p, -440, -380, 880, 740, 26, (1, 1, 0.97), 1.0, lw=5)
    p.wash([(-440, -380), (440, -380), (440, -270), (-440, -270)], MINT, 1.0)
    p.text('APPOINTMENT', 0, -300, 76, PEN, anchor='c', bold=True)
    p.text('Clinic zone · MOKO 2/F', -390, -190, 54, INK)
    p.text('Time', -390, -80, 54, INK); p.text('13:00-13:30', 380, -80, 60, PEN, anchor='r', bold=True)
    p.text('People', -390, 30, 54, INK); p.text('2 max', 380, 30, 60, PEN, anchor='r', bold=True)
    for i in range(2): plush(p, 70 + i * 90, 10, 34, PCOL[i + 1], t, 'nurse', i)
    p.text('Klook slot', -390, 150, 60, INK, bold=True)
    box(p, 230, 95, 80, 80, 12, (1, 1, 1), 1.0, lw=4)
    if t > T_KLOOK:
        v = min(1.0, (t - T_KLOOK) / 0.3); p.line([(240, 130), (265, 160), (320, 80)], (0.15, 0.6, 0.3), 14, prog=v, j=0.6)
    for k2 in range(3): p.line([(-390, 240 + k2 * 34), (390, 240 + k2 * 34)], (0.75, 0.8, 0.85), 3, j=0.6)
    cr.restore()
    stamp(p, 640, 905, 'FREE', 120, T_FREE, t)
    tiles(p, 1750); ecg(p, t)


def sc_exit(p, t):
    """station concourse: the Exit D sign, then the escalator up to Level 2 with a 2-minute timer"""
    u = t - T_EXIT
    if t < T_ESC:
        ceiling(p, 260, t)
        stripes(p, 260, 760, (0.95, 0.95, 0.92), (0.88, 0.89, 0.86), w=40)
        vx = 540
        p.wash([(0, 760), (W, 760), (W, 1650), (0, 1650)], (0.86, 0.86, 0.84), 1.0)
        for k in range(-6, 7): p.line([(vx + k * 40, 760), (vx + k * 470, 1650)], (0.70, 0.70, 0.70), 3, j=0.5)
        for j in range(8):
            yy = 760 + (j + (u * 1.5) % 1) ** 1.6 * 46; p.line([(0, yy), (W, yy)], (0.72, 0.72, 0.72), 3, j=0.5)
        s = 1 + 0.05 * ease(u / 2)
        cr = p.cr; cr.save(); cr.translate(540, 470); cr.scale(s, s)
        p.line([(-200, -210), (-200, -150)], PEN, 6); p.line([(200, -210), (200, -150)], PEN, 6)
        box(p, -420, -150, 840, 300, 24, YEL, 1.0, lw=6)
        p.circ(-270, 0, 105, PEN, 6, fill=(*PEN, 1.0)); p.text('D', -270, 48, 150, YEL, anchor='c', bold=True)
        p.text('Exit', 70, -30, 84, PEN, anchor='c', bold=True); p.text('MOKO', 70, 80, 96, PEN, anchor='c', bold=True)
        cr.restore()
        p.text('Mong Kok East', 540, 700, 64, INK, anchor='c', bold=True)
        walker(p, 300 + u * 120, 1560, 1.5, t)
        p.line([(640, 1500), (900, 1500)], (0.15, 0.6, 0.3), 20, j=0.5); p.line([(850, 1450), (905, 1500), (850, 1550)], (0.15, 0.6, 0.3), 16, j=0.5)
        tiles(p, 1750, c1=(0.88, 0.88, 0.86), c2=(0.76, 0.78, 0.80)); ecg(p, t); return
    v = t - T_ESC
    stripes(p, 0, 1650, (0.93, 0.95, 0.98), (0.84, 0.89, 0.95), w=60)
    p.wash([(0, 0), (W, 0), (W, 120), (0, 120)], (0.95, 0.95, 0.97), 1.0); p.line([(0, 120), (W, 120)], PEN, 5)
    A, B = (40, 1640), (900, 420)                                      # escalator, bottom-left to top-right
    P = [(A[0] - 30, A[1]), (B[0] - 30, B[1]), (B[0] + 120, B[1]), (A[0] + 120, A[1])]
    p.wash(P, (0.55, 0.58, 0.62), 1.0); p.line(P + P[:1], PEN, 5)
    for k in range(14):
        f = (k / 14 + v * 0.25) % 1.0; x = A[0] + (B[0] - A[0]) * f; y = A[1] + (B[1] - A[1]) * f
        p.line([(x - 30, y), (x + 120, y)], (0.85, 0.86, 0.88), 5, j=0.3)
    p.line([(A[0] - 30, A[1] - 120), (B[0] - 30, B[1] - 120)], PEN, 10, j=0.8)
    f = min(0.85, 0.15 + v * 0.45); wx = A[0] + 45 + (B[0] - A[0]) * f; wy = A[1] + (B[1] - A[1]) * f
    walker(p, wx, wy, 1.1, t * 0.2)
    box(p, 640, 160, 380, 190, 24, (1, 1, 1), 1.0, lw=6)
    p.text('2/F', 830, 300, 150, PEN, anchor='c', bold=True)
    cx, cy, r = 250, 400, 150                                           # 2-minute timer
    p.circ(cx, cy, r, PEN, 6, fill=(1, 1, 1, 1.0))
    q = ease(v / 1.4); cr = p.cr
    cr.move_to(cx, cy); cr.arc(cx, cy, r - 14, -math.pi / 2, -math.pi / 2 + 2 * math.pi * q); cr.close_path()
    cr.set_source_rgba(*MINT, 0.9); cr.fill()
    p.text('2 min', cx, cy + 30, 84, PEN, anchor='c', bold=True)
    tiles(p, 1750); ecg(p, t)


def sc_shop(p, t):
    """inside: shelves of plush patients (pan), the photo corner flash, then the 100+ new items counter"""
    if t < T_PHOTO:
        u = t - T_SHELF
        stripes(p, 0, 1650, (0.86, 0.95, 0.91), (0.95, 0.99, 0.97), off=-u * 80)
        crosses(p, 0, 300, PINK, 0.9, off=-u * 80)
        for row, y in enumerate((470, 760, 1050, 1340, 1630)):
            shelf_row(p, y, t, gap=170, r=66, k0=row * 3, scroll=-u * (90 + row * 25))
        tiles(p, 1750, off=-u * 80); ecg(p, t); return
    if t < T_ITEMS:
        u = t - T_PHOTO
        stripes(p, 0, 1650, (1.0, 0.90, 0.92), (0.99, 0.82, 0.86), w=70)
        box(p, 110, 160, 860, 1440, 30, (1.0, 0.98, 0.94), 1.0, lw=8)
        crosses(p, 180, 1560, MINT, 0.9, step=150)
        plush(p, 540, 820, 300 + 12 * ease(u / 1.0), (1, 1, 1), t, 'nurse')
        for k in range(2): plush(p, 260 + k * 560, 1400, 110, PCOL[k + 1], t, 'doc', k)
        p.text('photo corner', 540, 1230, 70, RED, anchor='c', bold=True)
        fl = max(0.0, 1 - abs(u - 0.12) / 0.12)
        if fl > 0: p.circ(540, 800, 900, PEN, 0, fill=(1, 1, 1, 0.5 * fl))
        for k in range(3):
            if u > 0.5 + k * 0.2:
                y = 200 + (u - 0.5 - k * 0.2) * 500; x = 170 + k * 340
                cr = p.cr; cr.save(); cr.translate(x, y); cr.rotate(-0.2 + k * 0.2)
                box(p, -80, -95, 160, 190, 8, (1, 1, 1), 1.0, lw=4); p.wash([(-65, -80), (65, -80), (65, 50), (-65, 50)], (0.80, 0.91, 0.97), 1.0)
                plush(p, 0, -5, 40, PCOL[k + 1], t, 'nurse', k); cr.restore()
        tiles(p, 1750); ecg(p, t); return
    u = t - T_ITEMS
    stripes(p, 0, 1650, (0.92, 0.94, 1.0), (0.85, 0.89, 0.98), w=60)
    for row, y in enumerate((620, 880, 1140, 1400, 1660)):
        p.wash([(0, y), (W, y), (W, y + 24), (0, y + 24)], WOOD, 1.0); p.line([(0, y), (W, y)], PEN, 4)
        for k in range(7):
            x = 60 + k * 150 + (row % 2) * 70; kind = (k + row) % 4
            if kind == 0: box(p, x - 50, y - 150, 100, 150, 14, PINK, 1.0, lw=4); p.line([(x - 30, y - 150), (x - 20, y - 190), (x + 20, y - 190), (x + 30, y - 150)], PEN, 4)   # bag
            elif kind == 1: box(p, x - 60, y - 70, 120, 70, 30, (1.0, 0.90, 0.75), 1.0, lw=4); p.line([(x, y - 62), (x, y - 8)], RED, 6, j=0)                # plaster
            elif kind == 2: box(p, x - 42, y - 120, 84, 120, 12, (1, 1, 1), 1.0, lw=4); p.circ(x + 50, y - 60, 22, PEN, 4)                                    # mug
            else: plush(p, x, y - 62, 58, PCOL[(k + row) % 5], t, 'doc', k)
    n = int(100 * ease((t - T_100) / 0.6)) if t > T_100 else 0
    box(p, 250, 140, 580, 260, 30, YEL, 1.0, lw=6)
    p.text(f'{n}+' if n >= 100 else f'{n}', 540, 300, 170, PEN, anchor='c', bold=True)
    p.text('new items', 540, 375, 60, PEN, anchor='c', bold=True)
    tiles(p, 1750); ecg(p, t)


def sc_clock(p, t):
    """waiting-room clock: the slot starts 13:00, the hand runs to 13:15, at 13:16 the slot is lost"""
    u = t - T_CLOCK
    stripes(p, 0, 1650, (0.94, 0.97, 0.94), (0.84, 0.93, 0.86), w=50)
    crosses(p, 0, 1250, (1, 1, 1), 0.8, step=140)
    cx, cy, r = 540, 600, 370
    p.circ(cx, cy, r + 26, PEN, 6, fill=(*TEAL, 1.0)); p.circ(cx, cy, r, PEN, 4, fill=(1, 1, 1, 1.0))
    m = 16 * ease(u / 2.0) if t < T_LOSE else 16
    cr = p.cr; cr.move_to(cx, cy); cr.arc(cx, cy, r - 20, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(m, 15) / 60); cr.close_path()
    cr.set_source_rgba(*((0.98, 0.55, 0.50) if m > 14.5 else MINT), 0.75); cr.fill()
    for k in range(12):
        a = k / 12 * 2 * math.pi - math.pi / 2
        p.line([(cx + (r - 50) * math.cos(a), cy + (r - 50) * math.sin(a)), (cx + (r - 15) * math.cos(a), cy + (r - 15) * math.sin(a))], PEN, 8, j=0)
    a = m / 60 * 2 * math.pi - math.pi / 2; p.line([(cx, cy), (cx + (r - 60) * math.cos(a), cy + (r - 60) * math.sin(a))], PEN, 14, j=0)
    a = (1 + m / 60) / 12 * 2 * math.pi - math.pi / 2; p.line([(cx, cy), (cx + (r - 170) * math.cos(a), cy + (r - 170) * math.sin(a))], PEN, 20, j=0)
    p.circ(cx, cy, 20, PEN, 0, fill=(*PEN, 1.0))
    box(p, 240, 1030, 600, 130, 24, (1, 1, 1), 1.0, lw=5)
    hm = f'13:{int(m):02d}'; p.text(hm, 540, 1125, 104, RED if m >= 15.5 else PEN, anchor='c', bold=True)
    p.text('slot 13:00', 180, 120, 64, INK, bold=True)
    p.wash([(0, 1500), (W, 1500), (W, 1560), (0, 1560)], WOOD, 1.0); p.line([(0, 1500), (W, 1500)], PEN, 4)
    for k in range(6): plush(p, 90 + k * 180, 1430, 66, PCOL[k % 5], t, 'nurse' if k % 2 else 'doc', k)
    for k in range(6): p.line([(90 + k * 180, 1560), (90 + k * 180, 1650)], PEN, 6)
    stamp(p, 560, 640, 'LATE = LOST', 104, T_LOSE, t)
    tiles(p, 1750); ecg(p, t)


def sc_walk(p, t):
    """the shop door: calendar flips to 11 DEC, the door sign turns to WALK-IN and plush visitors stroll in"""
    u = t - T_WALK
    stripes(p, 0, 1650, CREAM, (0.98, 0.86, 0.80), w=60)
    crosses(p, 0, 260, MINT, 0.9)
    box(p, 470, 260, 470, 1390, 20, (0.80, 0.91, 0.97), 1.0, lw=7)       # glass door
    p.line([(705, 260), (705, 1650)], PEN, 5)
    box(p, 560, 470, 290, 140, 18, (0.15, 0.6, 0.3) if t > T_DEC else (0.6, 0.6, 0.62), 1.0, lw=5)
    p.text('WALK-IN' if t > T_DEC else 'BOOKED', 705, 565, 72, (1, 1, 1), anchor='c', bold=True)
    box(p, 80, 300, 330, 380, 20, (1, 1, 1), 1.0, lw=5)                  # wall calendar
    p.wash([(80, 300), (410, 300), (410, 400), (80, 400)], RED, 1.0); p.text('DEC', 245, 375, 80, (1, 1, 1), anchor='c', bold=True)
    day = 11 if t > T_DEC - 0.4 else 2
    p.text(str(day), 245, 600, 190, PEN, anchor='c', bold=True)
    if T_DEC - 0.7 < t < T_DEC - 0.3:
        f = (t - (T_DEC - 0.7)) / 0.4; p.wash([(80, 400), (410, 400), (410, 400 + 280 * (1 - f)), (80, 400 + 280 * (1 - f))], (0.96, 0.96, 0.94), 1.0)
    for k in range(4):
        x = -150 + k * 170 + u * 140; 
        if x < 640: plush(p, x, 1520 - (k % 2) * 40, 100, PCOL[k % 5], t * 1.6, 'nurse' if k % 2 else 'doc', k)
    if t > T_DEC: p.text('11:30-21:30', 245, 780, 60, INK, anchor='c', bold=True)
    tiles(p, 1750); ecg(p, t)


def sc_end(p, t):
    """behind the end card: the waiting room with plush patients on a bench"""
    stripes(p, 0, 1650, (0.86, 0.95, 0.91), (0.95, 0.99, 0.97), w=60, off=t * 10)
    crosses(p, 0, 1650, PINK, 0.8, step=150, off=t * 10)
    p.wash([(0, 1560), (W, 1560), (W, 1610), (0, 1610)], WOOD, 1.0)
    for k in range(6): plush(p, 90 + k * 180, 1490, 66, PCOL[k % 5], t, 'nurse' if k % 2 else 'doc', k)
    tiles(p, 1750, off=t * 10); ecg(p, t)


def frame(f, out):
    t = f / FPS; S = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(S); p = Pen(cr, f)
    pat = cairo.SurfacePattern(paper_surf()); pat.set_extend(cairo.EXTEND_REPEAT); cr.set_source(pat); cr.paint()
    cr.push_group()
    if t < T_CARD: sc_front(p, t)
    elif t < T_EXIT: sc_card(p, t)
    elif t < T_SHELF: sc_exit(p, t)
    elif t < T_CLOCK: sc_shop(p, t)
    elif t < T_WALK: sc_clock(p, t)
    elif t < T_END: sc_walk(p, t)
    else: sc_end(p, t)
    cr.pop_group_to_source(); cr.paint_with_alpha(0.93)                   # let the paper grain through the wash
    a = np.ndarray((H, W, 4), np.uint8, S.get_data())[:, :, [2, 1, 0]]
    Image.fromarray(a).save(out if out.endswith('.jpg') else f'{out}/{f:04d}.jpg', quality=90)


def job(a): frame(*a)


if __name__ == '__main__':
    out = sys.argv[1]
    if out.endswith('.jpg'): frame(int(sys.argv[2]), out); sys.exit()
    os.makedirs(out, exist_ok=True)
    fs = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(N)
    with Pool(4) as P: P.map(job, [(f, out) for f in fs], chunksize=8)
