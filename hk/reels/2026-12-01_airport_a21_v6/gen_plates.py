#!/usr/bin/env python3
"""Airport to Tsim Sha Tsui for HK$34.6: Citybus A21 vs the HK$105 Airport Express. Hand-drawn pencil + wash (pycairo).
Coastline: OSM natural=coastline (ODbL, coast_chains.json). Paper grain: ambientCG Paper001 (CC0).
The bus, train, tickets, card and route are drawn in code. Usage: python3 gen_plates.py <out_dir> [frames]  30 fps, 1080x1920"""
import cairo, math, os, sys, json
import numpy as np
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
N = 753                                                     # 0 .. 25.1 s; the end card (reel_render.py) sits over the last scene from 22.75
INK = (0.13, 0.20, 0.42); PEN = (0.12, 0.12, 0.17); RED = (0.80, 0.20, 0.16); GOLD = (0.97, 0.76, 0.18)
WASH_T = (0.36, 0.66, 0.66); WASH_W = (0.96, 0.78, 0.52); WASH_R = (0.92, 0.55, 0.48); WASH_G = (0.62, 0.78, 0.55)
SKY = (0.55, 0.76, 0.90); BUSY = (0.99, 0.84, 0.25); BUSR = (0.86, 0.30, 0.18); TRAIN = (0.55, 0.66, 0.72); GREY = (0.35, 0.35, 0.40)
FONT = 'Patrick Hand'
# scene starts (VO word times, words.json)
T_RIDE, T_PRICE, T_MAP, T_MK, T_YMT, T_JOR, T_TST = 2.8, 6.0, 7.25, 7.99, 8.83, 9.42, 10.21
T_TIX, T_HALF, T_173, T_CARD, T_TAP2, T_SLOW, T_END = 11.3, 13.85, 15.0, 16.35, 18.5, 19.6, 22.75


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


# ---- drawings ----
def wheel(p, cx, cy, r, t):
    p.circ(cx, cy, r, PEN, 4, fill=(0.18, 0.18, 0.22, 1.0)); p.circ(cx, cy, r * 0.5, PEN, 3, fill=(0.78, 0.78, 0.80, 1.0))
    for k in range(5):
        a = -t * 9 + k * 2 * math.pi / 5
        p.line([(cx, cy), (cx + r * 0.48 * math.cos(a), cy + r * 0.48 * math.sin(a))], PEN, 3, j=0.3)


def bus(p, x, y, s, t, sign=True):
    """A21 double-decker, side view, front to the RIGHT. x, y = rear bottom (road line). s = scale (1 -> 1000 px long)"""
    L, Hh = 1000 * s, 470 * s; top = y - Hh; bob = math.sin(t * 11) * 2.5 * s
    yb = top + bob
    box(p, x, yb, L, Hh - 70 * s, 34 * s, BUSY, 1.0, lw=5)
    p.wash([(x + 6, yb + Hh * 0.47), (x + L - 6, yb + Hh * 0.47), (x + L - 6, yb + Hh * 0.55), (x + 6, yb + Hh * 0.55)], BUSR, 0.95)   # red waist band
    p.wash([(x + 6, yb + Hh * 0.72), (x + L - 6, yb + Hh * 0.72), (x + L - 6, yb + Hh * 0.76), (x + 6, yb + Hh * 0.76)], BUSR, 0.8)
    for row, (wy, wh) in enumerate(((yb + 40 * s, 120 * s), (yb + Hh * 0.57 + 4 * s, 70 * s))):    # upper + lower deck windows
        nwin = 6; x0 = x + 40 * s; x1 = x + L - (150 if row else 60) * s; gw = (x1 - x0) / nwin
        for k in range(nwin):
            if row == 1 and k == 4: continue                      # the door
            box(p, x0 + k * gw + 6 * s, wy, gw - 12 * s, wh, 10 * s, (0.80, 0.90, 0.96), 1.0, lw=3, j=0.6)
            p.line([(x0 + k * gw + 24 * s, wy + 14 * s), (x0 + k * gw + 60 * s, wy + wh - 16 * s)], (1, 1, 1), 4, 0.8, j=0.3)
    dx = x + 40 * s + 4 * (x + L - 150 * s - x - 40 * s) / 6
    box(p, dx + 8 * s, yb + Hh * 0.57, 100 * s, Hh * 0.43 - 74 * s, 6 * s, (0.30, 0.40, 0.48), 1.0, lw=3)     # door
    box(p, x + L - 120 * s, yb + Hh * 0.57, 110 * s, Hh * 0.30, 14 * s, (0.80, 0.90, 0.96), 1.0, lw=3)       # windscreen
    if sign:
        box(p, x + 60 * s, yb - 70 * s, 300 * s, 62 * s, 10 * s, (0.12, 0.12, 0.14), 1.0, lw=3)             # roof route board
        p.text('A21  Hung Hom', x + 210 * s, yb - 22 * s, 46 * s, GOLD, anchor='c', bold=True)
        p.text('Cityflyer A21', x + L * 0.40, yb + Hh * 0.47 - 12 * s, 50 * s, PEN, anchor='c', bold=True)
    p.circ(x + L - 26 * s, yb + Hh * 0.80, 13 * s, PEN, 3, fill=(1.0, 0.95, 0.6, 1.0))   # headlamp
    for wx in (x + 190 * s, x + L - 230 * s): wheel(p, wx, y - 52 * s, 58 * s, t)


def train(p, x, y, s, t, crossed=0.0):
    """Airport Express nose, front view; x,y = centre bottom"""
    w, h = 300 * s, 420 * s; X0 = x - w / 2; Y0 = y - h
    P = [(X0 + 20 * s, y), (X0, Y0 + 140 * s), (X0 + 40 * s, Y0 + 20 * s), (X0 + w - 40 * s, Y0 + 20 * s), (X0 + w, Y0 + 140 * s), (X0 + w - 20 * s, y)]
    p.wash(P, TRAIN, 0.95); p.line(P + P[:1], PEN, 4, j=1.0)
    p.wash([(X0 + 30 * s, Y0 + 60 * s), (X0 + w - 30 * s, Y0 + 60 * s), (X0 + w - 18 * s, Y0 + 170 * s), (X0 + 18 * s, Y0 + 170 * s)], (0.16, 0.22, 0.30), 0.95)
    p.wash([(X0 + 8 * s, Y0 + 230 * s), (X0 + w - 8 * s, Y0 + 230 * s), (X0 + w - 10 * s, Y0 + 262 * s), (X0 + 10 * s, Y0 + 262 * s)], (0.20, 0.55, 0.62), 0.95)
    for lx in (X0 + 60 * s, X0 + w - 60 * s): p.circ(lx, Y0 + 320 * s, 18 * s, PEN, 3, fill=(1.0, 0.96, 0.7, 1.0))
    if crossed > 0:
        p.line([(X0 - 20, Y0 - 10), (X0 + w + 20, y + 10)], RED, 16, prog=ease(crossed * 2), j=2)
        p.line([(X0 + w + 20, Y0 - 10), (X0 - 20, y + 10)], RED, 16, prog=ease(crossed * 2 - 1), j=2)


def tag(p, x, y, txt, size, col, rot=0.0, a=1.0, txtcol=(1, 1, 1), sc=1.0):
    cr = p.cr; cr.save(); cr.translate(x, y); cr.rotate(rot); cr.scale(sc, sc)
    cr.select_font_face(FONT, 0, 1); cr.set_font_size(size); w = cr.text_extents(txt).x_advance
    P = [(-w / 2 - 34, -size * 0.85), (w / 2 + 24, -size * 0.85), (w / 2 + 24, size * 0.42), (-w / 2 - 34, size * 0.42), (-w / 2 - 58, -size * 0.21)]
    p.wash(P, col, 0.95 * a); p.line(P + P[:1], PEN, 4, a, j=0.8); p.circ(-w / 2 - 30, -size * 0.21, 8, PEN, 3, fill=(1, 1, 1, a), a=a)
    cr.move_to(-w / 2, 0); cr.set_source_rgba(*txtcol, a); cr.show_text(txt); cr.restore()


def plane(p, x, y, s, rot=-0.25):
    cr = p.cr; cr.save(); cr.translate(x, y); cr.rotate(rot); cr.scale(s, s)
    body = [(-120, -10), (90, -14), (130, 0), (90, 14), (-120, 10)]
    p.wash(body, (0.96, 0.96, 0.98), 1.0); p.line(body + body[:1], PEN, 3, j=0.4)
    for wing in ([(0, 0), (-40, -90), (-10, -90), (40, 0)], [(0, 0), (-40, 90), (-10, 90), (40, 0)], [(-110, -6), (-135, -45), (-118, -45), (-90, -6)]):
        p.wash(wing, (0.85, 0.88, 0.94), 1.0); p.line(wing, PEN, 3, j=0.4)
    cr.restore()


def clouds(p, t, y0=150, a=0.9):
    for k, (cx, cy, r) in enumerate(((180, y0, 60), (700, y0 + 50, 48), (980, y0 - 20, 40))):
        cx = (cx - t * 22 * (1 + k * 0.4)) % 1300 - 110
        for dx, dy, rr_ in ((0, 0, r), (r * 0.9, 8, r * 0.75), (-r * 0.9, 10, r * 0.7)):
            p.circ(cx + dx, cy + dy, rr_, INK, 0, fill=(1, 1, 1, a))
        p.line([(cx - r * 1.6, cy + r * 0.7), (cx + r * 1.6, cy + r * 0.7)], INK, 2.5, 0.5, j=1)


def road(p, y, t, speed=900, a=1.0):
    p.wash([(0, y), (W, y), (W, y + 18), (0, y + 18)], GREY, 0.85 * a)
    off = (t * speed) % 160
    for k in range(-1, 9):
        x = k * 160 + off; p.line([(x, y - 34), (x + 70, y - 34)], (1, 1, 1), 6, 0.9 * a, j=0.4)


def bridge(p, x0, x1, y, t, a=1.0):
    """Tsing Ma suspension bridge silhouette: two towers, main cable, deck"""
    p.line([(x0, y), (x1, y)], INK, 7, a, j=1)
    t1, t2 = x0 + (x1 - x0) * 0.22, x0 + (x1 - x0) * 0.78; th = 230
    for tx in (t1, t2): p.line([(tx - 14, y + 40), (tx - 8, y - th)], INK, 7, a, j=0.8); p.line([(tx + 14, y + 40), (tx + 8, y - th)], INK, 7, a, j=0.8)
    cab = [(x0, y - 40)] + [(t1 + (t2 - t1) * k / 20, (y - th) + (th - 50) * (1 - ((k - 10) / 10) ** 2)) for k in range(21)] + [(x1, y - 40)]
    p.line(cab, INK, 4, a, j=0.8)
    for k in range(1, 20):
        q = cab[k + 1]; p.line([(q[0], q[1]), (q[0], y)], INK, 2, 0.6 * a, j=0.2)


def hills(p, y, col, a, amp, ph, off=0.0):
    pts = [(x, y - amp * (0.6 + 0.4 * math.sin((x + off) * 0.006 + ph)) - amp * 0.3 * math.sin((x + off) * 0.017 + ph * 2)) for x in range(-20, W + 40, 30)]
    p.wash(pts + [(W + 40, y + 10), (-20, y + 10)], col, a); p.line(pts, INK, 3, 0.7, j=1)


# ---- map ----
CO = json.load(open(f'{HERE}/coast_chains.json'))
KE, KN = 103000.0, 110900.0


class View:
    def __init__(s, lon0, lat0, lon1, lat1, x0, y0, x1):
        s.lon0, s.lat1, s.k = lon0, lat1, (x1 - x0) / ((lon1 - lon0) * KE); s.x0, s.y0 = x0, y0
        s.bb = (lon0, lat0, lon1, lat1); s.cache = None
    def xy(s, lon, lat): return s.x0 + (lon - s.lon0) * KE * s.k, s.y0 + (s.lat1 - lat) * KN * s.k
    def pts(s, ch, step=3.0):
        out = []; lx = ly = -1e9
        for lon, lat in ch:
            x, y = s.xy(lon, lat)
            if abs(x - lx) + abs(y - ly) >= step: out.append((x, y)); lx, ly = x, y
        return out


def coast_layer(v):
    if v.cache is None:
        S = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(S); p = Pen(cr, 1)
        lon0, lat0, lon1, lat1 = v.bb; m = 0.02
        for ch in CO['chains']:
            if not any(lon0 - m <= q[0] <= lon1 + m and lat0 - m <= q[1] <= lat1 + m for q in ch['pts'][::5] + ch['pts'][-1:]): continue
            P = v.pts(ch['pts'])
            if len(P) < 2: continue
            if ch['closed'] and len(P) > 3: p.wash(P, WASH_G, 0.30)
            for i in range(0, len(P) - 1, 2):
                (ax, ay), (bx, by) = P[i], P[i + 1]; d = math.hypot(bx - ax, by - ay) or 1
                nx, ny = -(by - ay) / d, (bx - ax) / d
                p.line([(ax + nx * 4, ay + ny * 4), (ax + nx * 14, ay + ny * 14)], WASH_T, 2.2, 0.55, j=0.3)
            p.line(P, PEN, 2.4, 0.9, j=0.8)
        v.cache = S
    return v.cache


VM = View(113.905, 22.046, 114.205, 22.5416, 0, 0, 1080)       # full 1080x1920
# A21 towards the city, along the gazetted roads (LegCo route schedule): GTC, Airport Rd, North Lantau Hwy, Lantau Link,
# Cheung Tsing Hwy/Tunnel, Tsing Kwai Hwy, Sham Mong Rd, Tai Kok Tsui, Nathan Road to Tsim Sha Tsui (shown approximately)
ROUTE_LL = [(113.9366, 22.3155), (113.9425, 22.3105), (113.9475, 22.3020), (113.9560, 22.2960), (113.9750, 22.2985), (113.9950, 22.3060),
            (114.0100, 22.3180), (114.0250, 22.3300), (114.0450, 22.3440), (114.0600, 22.3500), (114.0750, 22.3530), (114.0900, 22.3565),
            (114.0950, 22.3450), (114.0985, 22.3350), (114.1050, 22.3300), (114.1200, 22.3330), (114.1350, 22.3350), (114.1500, 22.3300),
            (114.1580, 22.3220), (114.1660, 22.3215), (114.1690, 22.3195), (114.1695, 22.3170), (114.1712, 22.3090), (114.1718, 22.3050),
            (114.1722, 22.2980)]
ROUTE = [VM.xy(*q) for q in ROUTE_LL]


def poly_len(P): return [0.0] + list(np.cumsum([math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(P, P[1:])]))
RL = poly_len(ROUTE)
def along(P, L, s):
    for i in range(len(P) - 1):
        if L[i + 1] >= s:
            u = (s - L[i]) / max(1e-6, L[i + 1] - L[i]); return P[i][0] + (P[i + 1][0] - P[i][0]) * u, P[i][1] + (P[i + 1][1] - P[i][1]) * u
    return P[-1]


def dotted(p, P, L, prog, col=RED, w=8, gap=24):
    tot = L[-1] * prog; s = 0
    while s < tot:
        a, b = along(P, L, s), along(P, L, min(tot, s + gap * 0.6)); p.line([a, b], col, w, j=0.4); s += gap


# ---- full-frame texture helpers (every band of the frame carries line work: no flat paper anywhere) ----
def hatch(p, y0, y1, col=INK, a=0.18, sp=46, w=2.6, slope=0.55, x0=0, x1=W):
    """light diagonal pencil hatching over a band"""
    cr = p.cr; cr.save(); cr.rectangle(x0, y0, x1 - x0, y1 - y0); cr.clip()
    hgt = y1 - y0; k = -int(hgt * slope / sp) - 2
    while k * sp < (x1 - x0) + sp:
        xa = x0 + k * sp; p.line([(xa, y1), (xa + hgt * slope, y0)], col, w, a, j=1.2); k += 1
    cr.restore()


def sea(p, y0, y1, t, a=0.55, col=WASH_T):
    p.wash([(0, y0), (W, y0), (W, y1), (0, y1)], col, a)
    k = 0
    for y in range(int(y0) + 22, int(y1), 44):
        waves(p, -20 + (k % 2) * 30, W + 20, y, t, amp=6 + (k % 3) * 2, col=INK, w=2.6, a=0.45, ph=k * 1.7); k += 1


def waves(p, x0, x1, y, t, amp=10, col=INK, w=3, a=0.8, ph=0.0):
    pts = [(x, y + math.sin(x * 0.045 + t * 3 + ph) * amp) for x in range(int(x0), int(x1), 12)]
    p.line(pts, col, w, a, j=0.8)


def pavement(p, y0, y1, t, scroll=0.0):
    p.wash([(0, y0), (W, y0), (W, y1), (0, y1)], (0.80, 0.76, 0.70), 0.75)
    for k, y in enumerate(range(int(y0) + 40, int(y1), 70)):
        p.line([(0, y), (W, y)], PEN, 2.4, 0.45, j=0.8)
        off = (scroll + k * 45) % 120
        for x in range(-120, W + 120, 120): p.line([(x + off, y - 70), (x + off, y)], PEN, 2.0, 0.35, j=0.6)


def grass(p, y0, y1, t):
    p.wash([(0, y0), (W, y0), (W, y1), (0, y1)], WASH_G, 0.65)
    for k in range(int((y1 - y0) / 34) * 14):
        x = (nz(k, 1) + 1) * W / 2; y = y0 + 10 + (nz(k, 2) + 1) / 2 * (y1 - y0 - 20)
        p.line([(x, y), (x + 6 + nz(k, 3) * 4, y - 22 - nz(k, 4) * 6)], (0.25, 0.45, 0.25), 2.6, 0.6, j=0.3)


def city(p, ybase, t, scroll=0.0, a=1.0, hmax=420, col=(0.55, 0.60, 0.72)):
    """a row of sketched towers with window grids, scrolling left"""
    x = -(scroll % 150) - 150; k = int(scroll // 150)
    while x < W + 150:
        hgt = hmax * (0.45 + 0.55 * (nz(k, 7) + 1) / 2); bw = 110 + 30 * nz(k, 8)
        P = [(x, ybase), (x, ybase - hgt), (x + bw, ybase - hgt), (x + bw, ybase)]
        p.wash(P, col, 0.9 * a); p.line(P, PEN, 3, a, j=0.8)
        for wy in range(int(ybase - hgt + 24), int(ybase - 20), 40):
            p.line([(x + 14, wy), (x + bw - 14, wy)], (1, 1, 0.85), 5, 0.55 * a, j=0.4)
        x += 150; k += 1


def sky(p, y1, t, a=0.55):
    p.wash([(0, 0), (W, 0), (W, y1), (0, y1)], SKY, a); hatch(p, 0, y1, (1, 1, 1), 0.35, 40, 3)


# ---- scenes ----
def sc_hook(p, t):
    """frame 0: the whole frame is drawn: sky + plane on top, train nose in the right column, the A21 across the bottom"""
    sky(p, 1010, t)
    p.cr.set_source_rgba(*WASH_R, 0.55); p.cr.arc(180, 120, 90 + 6 * math.sin(t * 3), 0, 2 * math.pi); p.cr.fill()
    clouds(p, t + 3, 170)
    plane(p, 330 + t * 210, 210 - t * 60, 0.95, -0.26)
    hills(p, 1010, WASH_G, 0.55, 70, 0.4, off=t * 120)
    p.wash([(0, 1000), (W, 1000), (W, 1395), (0, 1395)], (0.86, 0.84, 0.80), 0.6); hatch(p, 1000, 1395, PEN, 0.12, 52)
    road(p, 1395, t, 1100)
    pavement(p, 1413, 1640, t, t * 1100)
    grass(p, 1640, 1920, t)
    bx = 30 - 40 * (1 - ease(t / 0.4)); bus(p, bx, 1395, 0.80, t)
    train(p, 940, 840, 0.62, t, crossed=(t - 0.75) / 0.7)
    if t > 0.85:
        q = back((t - 0.85) / 0.35); tag(p, 870, 262, 'HK$105', 62, RED, 0.06, min(1, q * 1.5), sc=0.6 + 0.4 * q)


def sc_ride(p, t):
    off = (t - T_RIDE) * 260
    sky(p, 845, t, 0.5)
    clouds(p, t + 3, 120, 0.85); clouds(p, t + 9, 330, 0.85)
    hills(p, 840, WASH_G, 0.5, 90, 1.3, off=off * 0.4)
    sea(p, 845, 1000, t, 0.55)
    bx0 = 900 - (off % 1600)
    bridge(p, bx0, bx0 + 820, 860, t)
    bridge(p, bx0 + 1600, bx0 + 2420, 860, t)
    p.wash([(0, 1000), (W, 1000), (W, 1215), (0, 1215)], (0.86, 0.84, 0.80), 0.6); hatch(p, 1000, 1215, PEN, 0.12, 52)
    road(p, 1215, t, 1100)
    for x in range(-int(off * 4) % 90 - 90, W + 90, 90): p.line([(x, 1233), (x, 1290)], PEN, 4, 0.8, j=0.4)   # sea-wall railing
    p.line([(0, 1262), (W, 1262)], PEN, 5, 0.8, j=0.6)
    sea(p, 1292, 1920, t, 0.6)
    p.wash([(150, 1300), (850, 1300), (800, 1420), (200, 1420)], BUSY, 0.22)                    # the bus's reflection
    bus(p, 130, 1215, 0.72, t)
    p.text('Tsing Ma Bridge', 300, 600, 48, INK, ease((t - 3.4) / 0.4) * (1 - ease((t - 5.8) / 0.3)), anchor='c')
    if t > T_PRICE - 0.2:
        q = back((t - T_PRICE + 0.2) / 0.4)
        tag(p, 560, 520, 'HK$34.6', 120, GOLD, -0.06, min(1, q * 1.4), txtcol=PEN, sc=0.5 + 0.5 * q)
        q2 = ease((t - T_PRICE - 0.4) / 0.4)
        if q2 > 0:
            p.wash([(330, 600), (790, 600), (790, 685), (330, 685)], (1, 1, 1), 0.85 * q2)
            p.text('train  HK$105', 560, 662, 60, PEN, q2, anchor='c', bold=True)
            p.line([(355, 642), (765, 642)], RED, 9, q2, j=1)


def compass(p, x, y, r):
    p.circ(x, y, r, PEN, 3, fill=(1, 0.98, 0.93, 0.9))
    p.wash([(x, y - r * 0.9), (x + r * 0.22, y), (x - r * 0.22, y)], RED, 0.95); p.wash([(x, y + r * 0.9), (x + r * 0.22, y), (x - r * 0.22, y)], INK, 0.6)
    p.text('N', x, y - r - 14, 44, PEN, anchor='c', bold=True)


def sc_map(p, t):
    p.wash([(0, 0), (W, 0), (W, H), (0, H)], WASH_T, 0.22)
    for k in range(260):                                             # little sea marks all over the sheet
        x = (nz(k, 11) + 1) / 2 * W; y = (nz(k, 12) + 1) / 2 * H
        p.line([(x, y), (x + 12, y - 5), (x + 24, y)], INK, 2.2, 0.35, j=0.2)
    p.cr.set_source_surface(coast_layer(VM), 0, 0); p.cr.paint()
    pr = ease((t - T_MAP) / (T_MK - T_MAP + 0.1)) * 0.93 + 0.07 * ease((t - T_MK) / (T_TST - T_MK))
    dotted(p, ROUTE, RL, pr, w=10)
    hx, hy = along(ROUTE, RL, RL[-1] * pr)
    ax, ay = ROUTE[0]
    p.circ(ax, ay, 18, PEN, 3, fill=(*GOLD, 1.0)); plane(p, ax - 10, ay - 70, 0.45, -0.3)
    p.wash([(ax - 40, ay + 22), (ax + 150, ay + 22), (ax + 150, ay + 86), (ax - 40, ay + 86)], (1, 1, 1), 0.8)
    p.text('Airport', ax - 26, ay + 72, 54, PEN, anchor='l', bold=True)
    tmx, tmy = VM.xy(114.075, 22.353); q = ease((t - 7.6) / 0.3)
    p.wash([(tmx - 150, tmy + 76), (tmx + 150, tmy + 76), (tmx + 150, tmy + 128), (tmx - 150, tmy + 128)], (1, 1, 1), 0.75 * q)
    p.text('Tsing Ma Bridge', tmx, tmy + 116, 44, INK, q, anchor='c', bold=True)
    box(p, hx - 40, hy - 30, 80, 54, 12, BUSY, 1.0, lw=3, j=0.4); p.text('A21', hx, hy + 10, 34, PEN, anchor='c', bold=True)
    compass(p, 930, 1560, 70)
    q = ease((t - T_MK + 0.3) / 0.35)
    if q > 0:                                                        # Nathan Road stop bar, inside the map at the top
        kx, ky = VM.xy(114.171, 22.309)
        X0, Y0, X1, Y1 = 40, 290, 1040, 590
        p.line([(kx, ky), (X0 + 60, Y1)], PEN, 2.5, 0.7 * q, j=0.6); p.line([(kx, ky), (X1 - 60, Y1)], PEN, 2.5, 0.7 * q, j=0.6)
        p.circ(kx, ky, 30, PEN, 3, a=q)
        box(p, X0, Y0, X1 - X0, Y1 - Y0, 20, (1, 0.98, 0.93), 0.97 * q, lw=4)
        p.text('Nathan Road', X0 + 34, Y0 + 70, 58, RED, q, bold=True)
        p.line([(X0 + 100, Y0 + 170), (X1 - 100, Y0 + 170)], PEN, 9, q, j=0.5)
        for k, (nm, ts) in enumerate((('Mong Kok', T_MK), ('Yau Ma Tei', T_YMT), ('Jordan', T_JOR), ('TST', T_TST))):
            sx = X0 + 120 + k * (X1 - X0 - 240) / 3; qq = back((t - ts + 0.05) / 0.3)
            if qq <= 0: p.circ(sx, Y0 + 170, 16, PEN, 3, fill=(1, 1, 1, q), a=q); continue
            p.circ(sx, Y0 + 170, 16 + 9 * min(1, qq), PEN, 3, fill=(*RED, q), a=q)
            p.text(nm, sx, Y0 + 250, 50, PEN, q * min(1, qq * 1.5), anchor='c', bold=True)
    p.wash([(560, 1196), (1050, 1196), (1050, 1236), (560, 1236)], (1, 1, 1), 0.7)
    p.text('Coastline: © OpenStreetMap contributors', 1040, 1226, 28, (0.30, 0.30, 0.35), 0.95, anchor='r')


def wood(p, y0, y1):
    p.wash([(0, y0), (W, y0), (W, y1), (0, y1)], (0.80, 0.60, 0.40), 0.75)
    for k, y in enumerate(range(int(y0) + 12, int(y1), 28)):
        pts = [(x, y + 7 * math.sin(x * 0.006 + k * 1.3) + 3 * math.sin(x * 0.03 + k)) for x in range(-20, W + 30, 30)]
        p.line(pts, (0.45, 0.28, 0.15), 2.4, 0.35 + 0.25 * ((k * 7) % 3) / 2, j=0.6)
    for k in range(5):
        cx, cy = (nz(k, 21) + 1) / 2 * W, y0 + (nz(k, 22) + 1) / 2 * (y1 - y0)
        p.line(arc_pts(cx, cy, 40, 14, 0, 2 * math.pi), (0.45, 0.28, 0.15), 3, 0.5, j=0.5)


def arc_pts(cx, cy, rx, ry, a0, a1, n=24): return [(cx + rx * math.cos(a0 + (a1 - a0) * k / n), cy + ry * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def ticket(p, cx, cy, w, h, rot, head, price, sub, col, a=1.0, tear=0.0):
    """paper ticket; tear 0..1 splits it along the middle: the right half flies off to the right"""
    cr = p.cr; cr.save(); cr.translate(cx, cy); cr.rotate(rot)
    zig = [(8 * (1 if k % 2 else -1), -h / 2 + k * h / 14) for k in range(15)]
    left = [(-w / 2, -h / 2)] + [(z[0] * min(1, tear * 4), z[1]) for z in zig] + [(-w / 2, h / 2)]
    right = [(w / 2, -h / 2)] + [(z[0] * min(1, tear * 4), z[1]) for z in zig] + [(w / 2, h / 2)]
    cr.save(); cr.translate(10, 14); p.wash(left + right[::-1], (0, 0, 0), 0.12 * a * (1 - ease(tear))); cr.restore()
    p.wash(left, col, 0.97 * a); p.line(left + left[:1], PEN, 4, a, j=0.6)
    cr.save(); d = ease(tear) if tear > 0 else 0
    cr.translate(d * 760, d * d * 160); cr.rotate(d * 0.5)
    p.wash(right, col, 0.97 * a); p.line(right + right[:1], PEN, 4, a, j=0.6)
    cr.restore()
    for k in range(6): p.circ(-w / 2 + 44, -h / 2 + 50 + k * (h - 100) / 5, 8, PEN, 0, fill=(0.80, 0.60, 0.40, 0.9 * a))
    p.text(head, -w / 2 + 90, -h / 2 + 84, 58, PEN, a, bold=True)
    p.text(sub, -w / 2 + 90, -h / 2 + 146, 44, GREY, a)
    if tear < 0.5: p.text(price, w / 2 - 50, h / 2 - 56, 112, PEN, a * (1 - ease(tear * 2)), anchor='r', bold=True)
    cr.restore()


def passport(p, x, y, rot):
    cr = p.cr; cr.save(); cr.translate(x, y); cr.rotate(rot)
    box(p, -170, -230, 340, 460, 18, (0.16, 0.22, 0.40), 1.0, lw=4)
    p.circ(0, -40, 70, GOLD, 4); p.text('PASSPORT', 0, 140, 44, GOLD, anchor='c', bold=True)
    cr.restore()


def cup(p, x, y):
    p.circ(x, y, 120, PEN, 4, fill=(1, 1, 1, 1)); p.circ(x, y, 92, PEN, 3, fill=(0.45, 0.28, 0.15, 1))
    p.line(arc_pts(x + 132, y, 34, 44, -1.4, 1.4), PEN, 10, j=0.3)


def sc_tickets(p, t):
    wood(p, 0, H)
    passport(p, 210, 1640, -0.18); cup(p, 860, 1660)
    q1 = back((t - T_TIX) / 0.4); q2 = back((t - T_TIX - 1.0) / 0.4)
    ticket(p, 540, 500 + 40 * (1 - min(1, q1)), 1000, 400, -0.03, 'OUT  Airport > TST', 'HK$34.6', 'Citybus A21, adult', (1.0, 0.95, 0.80), min(1, q1 * 1.5))
    if q2 > 0:
        tear = ease((t - T_HALF) / 0.9)
        ticket(p, 540, 960 + 40 * (1 - min(1, q2)), 1000, 400, 0.03, 'BACK  same day', 'HK$34.6', 'Octopus or e-payment', (0.86, 0.94, 0.92), min(1, q2 * 1.5), tear)
        if t > T_HALF + 0.2:
            for k in range(8):
                u = (t - T_HALF - 0.2) * 1.3 - k * 0.05
                if 0 < u < 1: p.circ(560 + nz(k, 1) * 80 + u * 220, 960 + u * u * 200, 6, PEN, 0, fill=(1, 1, 1, 1 - u))
        if t > T_HALF + 0.3:
            qq = back((t - T_HALF - 0.3) / 0.4)
            p.text('HALF', 330, 1060, 100, RED, min(1, qq), anchor='c', bold=True, rot=-0.1)
        if t > T_173 - 0.15:
            qq = back((t - T_173 + 0.15) / 0.4)
            tag(p, 770, 1000, 'HK$17.3', 120, GOLD, -0.05, min(1, qq * 1.4), txtcol=PEN, sc=0.5 + 0.5 * qq)
        if t > T_173 + 0.6:
            qq = ease((t - T_173 - 0.6) / 0.4)
            box(p, 560, 1100, 460, 110, 16, (1, 1, 1), 0.92 * qq, lw=3, j=0.4)
            p.text('there + back HK$51.9', 790, 1172, 50, PEN, qq, anchor='c', bold=True)


def octopus(p, x, y, s, rot, a=1.0):
    cr = p.cr; cr.save(); cr.translate(x, y); cr.rotate(rot); cr.scale(s, s)
    box(p, -170, -108, 340, 216, 22, (0.30, 0.52, 0.80), a, lw=4, j=0.6)
    p.line([(-150, 20), (-60, -40), (30, 30), (150, -30)], (1, 1, 1), 8, 0.8 * a, j=0.4)
    p.text('Octopus', -140, 80, 50, (1, 1, 1), a, bold=True)
    cr.restore()


def bus_inside(p, t):
    """inside the A21: windows with the city passing at the top, floor with tread dots below"""
    p.wash([(0, 0), (W, 0), (W, 700), (0, 700)], SKY, 0.6); hatch(p, 0, 700, (1, 1, 1), 0.35, 40, 3)
    city(p, 700, t, t * 320, 1.0, 520)
    for x in (0, 360, 720, 1080):                                    # window pillars
        p.wash([(x - 30, 0), (x + 30, 0), (x + 30, 720), (x - 30, 720)], (0.92, 0.84, 0.45), 1.0); p.line([(x - 30, 0), (x - 30, 720)], PEN, 3); p.line([(x + 30, 0), (x + 30, 720)], PEN, 3)
    p.wash([(0, 700), (W, 700), (W, 760), (0, 760)], (0.92, 0.84, 0.45), 1.0); p.line([(0, 760), (W, 760)], PEN, 4)
    p.wash([(0, 760), (W, 760), (W, H), (0, H)], (0.62, 0.64, 0.68), 0.75)
    for y in range(790, H, 46):
        for x in range(((y // 46) % 2) * 23, W, 46): p.circ(x, y, 4, PEN, 0, fill=(0.35, 0.36, 0.40, 0.8))
    for x in (60, 1020): p.line([(x, 0), (x, H)], (0.95, 0.78, 0.15), 18, 1.0, j=0.6); p.line([(x - 9, 0), (x - 9, H)], PEN, 2.5, 0.8, j=0.6)


def sc_card(p, t):
    if t < T_SLOW:
        bus_inside(p, t)
        q = ease((t - T_CARD - 0.6) / 0.4)
        box(p, 130, 300, 820, 120, 24, (1, 1, 1), 0.95 * max(q, 0.001), lw=4 if q > 0.05 else 0)
        p.text('same card both ways', 540, 384, 74, RED, q, anchor='c', bold=True)
        for k, (rx, lab, tt) in enumerate(((290, 'OUT', T_CARD + 0.7), (790, 'BACK', T_TAP2))):
            box(p, rx - 180, 780, 360, 440, 34, (0.25, 0.27, 0.30), 0.97, lw=4)
            box(p, rx - 135, 830, 270, 180, 18, (0.55, 0.85, 0.55) if t > tt + 0.2 else (0.75, 0.78, 0.80), 1.0, lw=3, j=0.4)
            p.text(lab, rx, 1180, 70, (1, 1, 1), anchor='c', bold=True)
            if t > tt + 0.2:
                g = ease((t - tt - 0.2) / 0.3); p.line([(rx - 60, 925), (rx - 12, 975), (rx + 72, 865)], (0.1, 0.45, 0.15), 16, g, j=0.4)
            p.wash([(rx - 30, 1220), (rx + 30, 1220), (rx + 30, H), (rx - 30, H)], (0.25, 0.27, 0.30), 0.95)   # reader pole
        if t < T_TAP2 - 0.7:
            u = ease((t - T_CARD) / 0.6); cx, cy = 290 + 300 * (1 - u), 560 + 340 * u
        else:
            u = ease((t - T_TAP2 + 0.7) / 0.8); cx, cy = 290 + 500 * u, 900 - 260 * math.sin(math.pi * u)
        octopus(p, cx, cy, 1.05, -0.15 + 0.15 * u)
    else:
        u = (t - T_SLOW); q = ease(u / 0.3)
        sky(p, 1240, t, 0.5); clouds(p, t, 150, 0.9)
        hills(p, 1240, WASH_G, 0.45, 110, 2.1, off=u * 60)
        box(p, 130, 300, 820, 120, 24, (1, 1, 1), 0.95 * max(q, 0.001), lw=4 if q > 0.05 else 0)
        p.text('slower than the train', 540, 384, 74, RED, q, anchor='c', bold=True)
        for k, (lab, sp, col, yy) in enumerate((('train', 1.6, TRAIN, 560), ('bus', 0.42, BUSY, 860))):
            box(p, 90, yy, 900, 190, 26, (1, 1, 1), 0.92 * q, lw=4)
            f = min(1, u * sp)
            if f > 0.02: box(p, 98, yy + 8, 884 * f, 174, 20, col, q, lw=0, j=0)
            p.text(lab, 130, yy + 126, 84, PEN, q, bold=True)
        road(p, 1240, t, 300)
        grass(p, 1258, H, t)
        bus(p, 90 + 900 * min(1, u * 0.42) - 360, 1240, 0.36, t, sign=False)


def sc_end(p, t):
    """behind the end card: Tsim Sha Tsui waterfront at dusk, the A21 rolling along the harbour"""
    p.wash([(0, 0), (W, 0), (W, 1000), (0, 1000)], (0.98, 0.70, 0.50), 0.6); hatch(p, 0, 1000, (1, 1, 1), 0.3, 40, 3)
    p.wash([(0, 0), (W, 0), (W, 380), (0, 380)], (0.45, 0.45, 0.70), 0.45)
    p.circ(975, 120, 58, INK, 3, fill=(1.0, 0.93, 0.72, 0.95))                       # rising moon
    for k in range(14):                                              # first stars
        sx, sy = 40 + (k * 151) % 1000, 30 + (k * 67) % 190
        p.line([(sx - 9, sy), (sx + 9, sy)], (1, 1, 1), 3, 0.8, j=0.3); p.line([(sx, sy - 9), (sx, sy + 9)], (1, 1, 1), 3, 0.8, j=0.3)
    clouds(p, t, 300, 0.55)
    city(p, 1000, t, 40 + t * 30, 1.0, 560, (0.42, 0.42, 0.60))
    road(p, 1010, t, 400)
    sea(p, 1028, H, t, 0.65, (0.30, 0.45, 0.62))
    for k in range(10):                                              # city lights on the water
        x = 60 + k * 105; p.line([(x, 1060), (x, 1500 + 120 * nz(k, 9))], GOLD, 6, 0.35, j=2)
    bus(p, -200 + (t - T_END) * 260, 1010, 0.30, t, sign=False)


def frame(f, out):
    t = f / FPS; S = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(S); p = Pen(cr, f)
    pat = cairo.SurfacePattern(paper_surf()); pat.set_extend(cairo.EXTEND_REPEAT); cr.set_source(pat); cr.paint()
    if t < T_RIDE: sc_hook(p, t)
    elif t < T_MAP: sc_ride(p, t)
    elif t < T_TIX: sc_map(p, t)
    elif t < T_CARD: sc_tickets(p, t)
    elif t < T_END: sc_card(p, t)
    else: sc_end(p, t)
    a = np.ndarray((H, W, 4), np.uint8, S.get_data())[:, :, [2, 1, 0]]
    Image.fromarray(a).save(out if out.endswith('.jpg') else f'{out}/{f:04d}.jpg', quality=90)


def job(a): frame(*a)


if __name__ == '__main__':
    out = sys.argv[1]
    if out.endswith('.jpg'): frame(int(sys.argv[2]), out); sys.exit()
    os.makedirs(out, exist_ok=True)
    fs = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(N)
    with Pool(4) as P: P.map(job, [(f, out) for f in fs], chunksize=8)
