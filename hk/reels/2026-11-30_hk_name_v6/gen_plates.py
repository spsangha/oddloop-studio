#!/usr/bin/env python3
"""HK NAMES #1 - why Hong Kong is 'Fragrant Harbour': three stories, one answer. Hand-built pencil + brush sketch (pycairo).
Coastline: OSM natural=coastline (ODbL, coast_chains.json). Paper grain: ambientCG Paper001 (CC0). People: Open Peeps (CC0,
recoloured to our ink + wash). Usage: python3 gen_plates.py <out_dir> [frames]   30 fps, 1080x1920"""
import cairo, math, os, sys, json, io
import numpy as np
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
N = 690                                                     # 0 .. 23.0 s, the summary card takes over at 23.0
INK = (0.13, 0.20, 0.42); PEN = (0.12, 0.12, 0.17); RED = (0.80, 0.20, 0.16); BRUSH = (0.10, 0.09, 0.11)
WASH_T = (0.36, 0.66, 0.66); WASH_W = (0.96, 0.78, 0.52); WASH_R = (0.92, 0.55, 0.48); WASH_G = (0.62, 0.78, 0.55)
SMOKE = (0.55, 0.52, 0.60)
FONT = 'Patrick Hand'; CJK = 'Noto Serif CJK TC'
# scene starts (VO word times, words.json)
T_SPLIT, T_C1, T_C2, T_C3, T_MAP, T_SMOKE, T_VERD, T_SHIP, T_ABD, T_END = 2.55, 4.4, 7.55, 10.95, 12.0, 14.3, 15.2, 17.0, 19.05, 23.0


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def back(u): u = max(0.0, min(1.0, u)); return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2
def nz(i, k=0): x = math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return (x - math.floor(x)) * 2 - 1


# ---- free assets ----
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


_SVG = {}
def peep(n, h, wash):
    key = (n, h, wash)
    if key not in _SVG:
        import cairosvg
        from PIL import ImageFilter
        png = cairosvg.svg2png(url=f'{HERE}/assets/peeps/peep-{n}.svg', output_height=h)
        im = np.asarray(Image.open(io.BytesIO(png)).convert('RGBA')).astype(np.float32) / 255
        lum = im[:, :, :3].mean(2); al = im[:, :, 3]
        dark = Image.fromarray(((lum < 0.5) & (al > 0.5)).astype(np.uint8) * 255)
        core = np.asarray(dark.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(5))) > 127
        ink = np.array(INK); wc = np.array(wash)
        col = np.where(lum[:, :, None] < 0.5, ink, wc * 0.35 + 0.65); col = np.where(core[:, :, None], wc * 0.85, col)
        rgba = np.dstack([col * al[:, :, None], al]); b = (rgba[:, :, [2, 1, 0, 3]] * 255).astype(np.uint8).copy()
        _SVG[key] = (cairo.ImageSurface.create_for_data(b, cairo.FORMAT_ARGB32, b.shape[1], b.shape[0]), b)
    return _SVG[key][0]


def put_peep(cr, n, h, wash, x, y, a=1.0, crop=1.0):
    """bottom-centre at x, y; crop < 1 shows only the top part (people standing in a boat)"""
    s = peep(n, h, wash); w, hh = s.get_width(), s.get_height()
    cr.save(); cr.rectangle(x - w / 2, y - hh * crop, w, hh * crop); cr.clip()
    cr.set_source_surface(s, x - w / 2, y - hh * crop); cr.paint_with_alpha(a); cr.restore()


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
        if w >= 2.5 and j > 0.5:                              # second rough pass, pencil going over the line twice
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
        if fill: s.cr.set_source_rgba(*fill); s.cr.arc(cx, cy, r, 0, 2 * math.pi); s.cr.fill()
        s.line([(cx + r * math.cos(2 * math.pi * k / 36 - 1.6), cy + r * math.sin(2 * math.pi * k / 36 - 1.6)) for k in range(37)], col, w, a, j=1.0, prog=prog)
    def text(s, txt, x, y, size, col=INK, a=1.0, anchor='l', rot=0.0, font=FONT, bold=False):
        cr = s.cr; cr.select_font_face(font, 0, 1 if bold else 0); cr.set_font_size(size); w = cr.text_extents(txt).x_advance
        cr.save(); cr.translate(x, y); cr.rotate(rot); cr.move_to({'l': 0, 'c': -w / 2, 'r': -w}[anchor], 0)
        cr.set_source_rgba(*col, a); cr.show_text(txt); cr.restore(); return w


def arc_pts(cx, cy, rx, ry, a0, a1, n=24): return [(cx + rx * math.cos(a0 + (a1 - a0) * k / n), cy + ry * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


# ---- brush-written 香港 ----
def brush_char(p, ch, x, y, size, prog, a=1.0):
    """glyph revealed by a slanted brush sweep top-left -> bottom-right, with a wet bleed halo and a brush tip at the edge"""
    cr = p.cr
    if prog <= 0: return
    cr.save(); cr.select_font_face(CJK, 0, 1); cr.set_font_size(size)
    ex = cr.text_extents(ch); x0, y0 = x - ex.x_bearing - ex.width / 2, y
    gx, gy, gw, gh = x0 + ex.x_bearing, y0 + ex.y_bearing, ex.width, ex.height
    front = -0.15 + 1.3 * prog                              # sweep in 'u' (0..1 across the glyph diagonal)
    def clip():
        u = front * (gw + gh); cr.move_to(gx - 20, gy - 20); cr.line_to(gx - 20 + u + 40, gy - 20)
        cr.line_to(gx - 20, gy - 20 + u + 40); cr.close_path(); cr.clip()
    if prog < 1: clip()
    for dx, dy, al in ((5, 4, 0.10), (-3, 2, 0.08)):             # ink bleed into the paper
        cr.move_to(x0 + dx, y0 + dy); cr.text_path(ch); cr.set_source_rgba(*INK, al * a); cr.fill()
    cr.move_to(x0, y0); cr.text_path(ch); cr.set_source_rgba(*BRUSH, 0.93 * a); cr.fill()
    cr.restore()
    if 0 < prog < 1:                                           # brush tip riding the sweep front
        u = front * (gw + gh); k = (math.sin(prog * 19) + 1) / 2
        bx = gx - 20 + (u + 20) * (0.25 + 0.5 * k); by = gy - 20 + (u + 20) * (0.75 - 0.5 * k)
        cr.save(); cr.translate(bx, by); cr.rotate(-0.7)
        cr.set_source_rgba(*BRUSH, 0.85 * a); cr.scale(1, 0.45); cr.arc(0, 0, size * 0.07, 0, 2 * math.pi); cr.fill(); cr.restore()
        p.line([(bx, by), (bx + size * 0.18, by - size * 0.34)], (0.55, 0.38, 0.22), 9, a, j=0.4)      # brush handle


def hk_brush(p, t, cx, cy, size, a=1.0, t0=-0.7):
    """t0 < 0 so frame 0 is already mid-stroke on 香"""
    brush_char(p, '香', cx - size * 0.52, cy, size, (t + 0.4) / 0.65, a)          # half done on frame 0, fast sweep
    brush_char(p, '港', cx + size * 0.52, cy, size, (t - 0.35) / 0.7, a)


# ---- small drawings ----
def waves(p, x0, x1, y, t, amp=10, col=INK, w=3, a=0.8, ph=0.0):
    pts = [(x, y + math.sin(x * 0.045 + t * 3 + ph) * amp) for x in range(int(x0), int(x1), 12)]
    p.line(pts, col, w, a, j=0.8)


def junk(p, x, y, s, t, flag=True, prog=1.0, sails=True):
    """Chinese junk: curved hull, battened sails, optional flag; x,y = waterline centre"""
    hull = [(x - 150 * s, y - 40 * s)] + arc_pts(x, y - 40 * s, 150 * s, 55 * s, math.pi, 0, 16)[1:] + [(x + 165 * s, y - 70 * s)]
    p.wash(hull + [(x - 150 * s, y - 40 * s)], WASH_W, 0.55); p.line(hull + [(x - 160 * s, y - 62 * s), (x - 150 * s, y - 40 * s)], PEN, 4.5 * s + 1, prog=prog)
    p.line([(x - 140 * s, y - 40 * s), (x + 150 * s, y - 40 * s)], PEN, 3, prog=prog)
    if not sails or prog < 0.6: return
    for mx, mh, sw in ((-50, 250, 95), (60, 200, 75)):
        X = x + mx * s; top = y - 40 * s - mh * s
        p.line([(X, y - 40 * s), (X, top)], PEN, 4)
        sail = [(X + 4, top + 10 * s), (X + sw * s, top + 25 * s), (X + sw * 1.15 * s, y - 75 * s), (X + 4, y - 70 * s)]
        p.wash(sail, WASH_R, 0.55); p.line(sail + [sail[0]], PEN, 3.2)
        for k in range(1, 5):                                  # battens
            u = k / 5; yy = top + 10 * s + (y - 70 * s - top - 10 * s) * u
            p.line([(X + 4, yy), (X + (sw + sw * 0.15 * u) * s, yy + 10 * s)], PEN, 2.2, 0.8, j=0.6)
        if flag and mx < 0:
            fl = [(X, top), (X + 70 * s + math.sin(t * 6) * 6, top + 6 * s), (X + 64 * s, top + 22 * s + math.sin(t * 6 + 1) * 5), (X, top + 34 * s)]
            p.wash(fl, (0.15, 0.13, 0.14), 0.85); p.line(fl, PEN, 2.5)
            p.circ(X + 30 * s, top + 17 * s, 6 * s, (0.95, 0.93, 0.88), 2)


def sampan(p, x, y, s, t, peep_n=None, wash=WASH_T, ph=0.0):
    yb = y + math.sin(t * 2.4 + ph) * 5
    if peep_n is not None: put_peep(p.cr, peep_n, int(170 * s), wash, x, yb - 22 * s, crop=0.62)
    hull = [(x - 110 * s, yb - 30 * s)] + arc_pts(x, yb - 30 * s, 110 * s, 30 * s, math.pi, 0, 12)[1:] + [(x + 120 * s, yb - 44 * s)]
    p.wash(hull + [(x - 110 * s, yb - 30 * s)], (0.80, 0.62, 0.42), 0.8); p.line(hull + [(x - 118 * s, yb - 42 * s), (x - 110 * s, yb - 30 * s)], PEN, 3.5)
    roof = arc_pts(x - 20 * s, yb - 34 * s, 55 * s, 34 * s, math.pi, 2 * math.pi, 10)
    p.wash(roof, (0.62, 0.50, 0.38), 0.65); p.line(roof, PEN, 2.8)


def tall_ship(p, x, y, s, t):
    """1841 sailing ship: hull + three square-rigged masts"""
    hull = [(x - 160 * s, y - 50 * s), (x - 130 * s, y), (x + 140 * s, y), (x + 175 * s, y - 55 * s)]
    p.wash(hull, (0.55, 0.42, 0.32), 0.7); p.line(hull + [hull[0]], PEN, 4)
    for k in range(5): p.circ(x - 90 * s + k * 50 * s, y - 28 * s, 5 * s, PEN, 2)
    for mx, mh in ((-80, 230), (10, 270), (95, 210)):
        X = x + mx * s; p.line([(X, y - 50 * s), (X, y - 50 * s - mh * s)], PEN, 3.5)
        for k in range(3):
            yy = y - 70 * s - mh * s * (0.25 + 0.27 * k); bw = (48 - k * 9) * s; bl = math.sin(t * 3 + k) * 4
            sail = [(X - bw, yy - 34 * s), (X + bw, yy - 34 * s), (X + bw + bl, yy + 8 * s), (X - bw + bl, yy + 8 * s)]
            p.wash(sail, (0.98, 0.96, 0.90), 0.95); p.line(sail + [sail[0]], PEN, 2.6)
    p.line([(x + 175 * s, y - 55 * s), (x + 250 * s, y - 110 * s)], PEN, 2.5)


def incense_tree(p, x, y, g, t):
    """土沉香 (Aquilaria sinensis) growing: trunk, branches, leaf clusters, then a smoke curl"""
    if g <= 0: return
    tr = [(x + nz(k) * 4, y - 300 * g * k / 10) for k in range(11)]
    p.line(tr, (0.42, 0.30, 0.20), 16, j=1.2)
    for k, (bx, by, ang) in enumerate(((0, -170, -0.7), (0, -220, 0.8), (0, -260, -0.3), (0, -130, 1.0))):
        gg = ease(g * 1.6 - 0.3 - k * 0.1)
        if gg <= 0: continue
        ex, ey = x + math.sin(ang) * 130 * gg, y + by * g - math.cos(ang) * 80 * gg
        p.line([(x, y + by * g), ((x + ex) / 2, (y + by * g + ey) / 2 - 12), (ex, ey)], (0.42, 0.30, 0.20), 7)
        for m in range(5):
            lx, ly = ex + nz(k * 9 + m) * 55 * gg, ey + nz(k * 7 + m, 2) * 40 * gg
            p.cr.set_source_rgba(*WASH_G, 0.55); p.cr.save(); p.cr.translate(lx, ly); p.cr.rotate(nz(m + k)); p.cr.scale(1, 0.5)
            p.cr.arc(0, 0, 34 * gg, 0, 2 * math.pi); p.cr.fill(); p.cr.restore()
            p.line(arc_pts(lx, ly, 34 * gg, 17 * gg, 0, 2 * math.pi, 10), (0.25, 0.42, 0.25), 2, 0.7, j=0.6)


def smoke(p, x, y, t, t0, h=260, a=1.0):
    u = t - t0
    if u <= 0: return
    n = int(min(40, u * 30)); pts = []
    for k in range(n):
        v = k / 40; pts.append((x + math.sin(v * 9 - t * 2.2) * (14 + 50 * v), y - v * h))
    p.line(pts, SMOKE, 6, 0.75 * a, j=0.8)
    p.line([(q[0] + 16, q[1] - 6) for q in pts[: int(n * 0.8)]], SMOKE, 3, 0.45 * a, j=0.8)


def card(p, x, y, w, h, rot, num, label, sub, k, crossed=0.0, ticked=0.0, icon=None, t=0.0):
    """numbered paper story card centred at x, y"""
    if k <= 0: return
    cr = p.cr; cr.save(); cr.translate(x, y); cr.rotate(rot); s = 0.6 + 0.4 * back(k); cr.scale(s, s)
    cr.set_source_rgba(0, 0, 0, 0.10); cr.rectangle(-w / 2 + 10, -h / 2 + 14, w, h); cr.fill()
    cr.set_source_rgba(1.0, 0.985, 0.95, 1); cr.rectangle(-w / 2, -h / 2, w, h); cr.fill()
    p.line([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2)], PEN, 3.5)
    p.circ(-w / 2 + 56, -h / 2 + 58, 38, RED, 4, fill=(1.0, 0.92, 0.55, 1))
    p.text(num, -w / 2 + 56, -h / 2 + 78, 60, PEN, anchor='c')
    if icon: icon(p, t)
    p.text(label, 0, h / 2 - 66, 50, PEN, anchor='c')
    if sub: p.text(sub, 0, h / 2 - 22, 36, INK, anchor='c', font=CJK)
    if crossed > 0:
        p.line([(-w / 2 + 20, -h / 2 + 30), (w / 2 - 20, h / 2 - 30)], RED, 11, prog=ease(crossed / 0.5), j=2)
        p.line([(w / 2 - 20, -h / 2 + 30), (-w / 2 + 20, h / 2 - 30)], RED, 11, prog=ease((crossed - 0.3) / 0.5), j=2)
    if ticked > 0:
        p.line([(-w / 2 + 40, 0), (-w / 6, h / 2 - 70), (w / 2 + 20, -h / 2 - 20)], (0.15, 0.55, 0.30), 16, prog=ease(ticked / 0.5), j=2)
    cr.restore()


def ic_junk(p, t): junk(p, 0, 30, 0.42, t)
def ic_fall(p, t):
    p.line([(-90, -110), (-40, -100), (-30, 10), (-90, 20)], PEN, 3); p.wash([(-90, -110), (-40, -100), (-30, 10), (-90, 20)], WASH_G, 0.4)
    for k in range(4): p.line([(-36 + k * 6, -100 + ((t * 120 + k * 30) % 20)), (-30 + k * 6, 20)], WASH_T, 4, 0.9, j=0.5)
    waves(p, -90, 100, 40, t, 6, WASH_T, 3)
def ic_tree(p, t): incense_tree(p, 0, 50, 0.55, t); smoke(p, 60, -60, t, 0, 90, 0.8)


# ---- OSM coastline ----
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


def coast_layer(v, island_wash=True):
    """static map layer: paper-tone islands, ink coast, short water-side hatching (OSM: land left, water right)"""
    if v.cache is None:
        S = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(S); p = Pen(cr, 1)
        cr.rectangle(0, 250, W, 990); cr.clip()                 # key art stays above y 1240
        lon0, lat0, lon1, lat1 = v.bb; m = 0.02
        for ch in CO['chains']:
            if not any(lon0 - m <= q[0] <= lon1 + m and lat0 - m <= q[1] <= lat1 + m for q in ch['pts'][::5] + ch['pts'][-1:]): continue
            P = v.pts(ch['pts'])
            if len(P) < 2: continue
            if ch['closed'] and len(P) > 3: p.wash(P, WASH_W, 0.22)
            for i in range(0, len(P) - 1, 2):              # water hatching
                (ax, ay), (bx, by) = P[i], P[i + 1]; d = math.hypot(bx - ax, by - ay) or 1
                nx, ny = -(by - ay) / d, (bx - ax) / d
                p.line([(ax + nx * 4, ay + ny * 4), (ax + nx * 16, ay + ny * 16)], WASH_T, 2.4, 0.55, j=0.3)
            p.line(P, PEN, 2.6, 0.9, j=0.9)
        v.cache = S
    return v.cache


V1 = View(114.06, 22.225, 114.285, 22.43, 90, 300, 990)      # territory: NT -> TST -> south side
V2 = View(114.105, 22.19, 114.26, 22.305, 80, 470, 1000)      # Hong Kong Island
HKI = V2.pts(CO['chains'][CO['hk_island']]['pts'], 2.0)
ROUTE = [(114.150, 22.405), (114.163, 22.37), (114.168, 22.335), (114.172, 22.298),   # NT overland to Tsim Sha Tsui (香埗頭)
         (114.150, 22.293), (114.120, 22.292), (114.108, 22.275), (114.118, 22.250), (114.140, 22.240), (114.153, 22.247)]
ABD = (114.153, 22.247)


def poly_len(P): return [0.0] + list(np.cumsum([math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(P, P[1:])]))
def along(P, L, s):
    for i in range(len(P) - 1):
        if L[i + 1] >= s:
            u = (s - L[i]) / max(1e-6, L[i + 1] - L[i]); return P[i][0] + (P[i + 1][0] - P[i][0]) * u, P[i][1] + (P[i + 1][1] - P[i][1]) * u
    return P[-1]


def dotted(p, P, prog, col=RED, w=7, gap=26):
    L = poly_len(P); tot = L[-1] * prog; s = 0
    while s < tot:
        a, b = along(P, L, s), along(P, L, min(tot, s + gap * 0.55)); p.line([a, b], col, w, j=0.5); s += gap


# ---- scenes ----
def sc_open(p, t):
    r = 300 + 40 * math.sin(t * 2.5); cx_, cy_ = (620, 1110) if t < T_SPLIT else (540, 900)   # warm seal-red wash bloom
    band = [(0, 860 + 30 * math.sin(t * 2)), (1080, 800), (1080, 1300), (0, 1340)] if t < T_SPLIT else [(0, 660), (1080, 610), (1080, 1180), (0, 1220)]
    p.wash(band, WASH_T, 0.42); p.line([band[0], band[1]], INK, 6, 0.5, j=3)          # broad teal ink wash: the harbour
    p.cr.set_source_rgba(*WASH_R, 0.45); p.cr.arc(cx_, cy_, r, 0, 2 * math.pi); p.cr.fill()
    p.cr.set_source_rgba(*WASH_W, 0.35); p.cr.arc(cx_ - 120, cy_ - 140, r * 0.55, 0, 2 * math.pi); p.cr.fill()
    if t < T_SPLIT:
        hk_brush(p, t, 620, 1190, 200)                     # low and right: clear of the hook headline / pill / caveat
        return
    u = ease((t - T_SPLIT) / 0.5)                          # 香港 rises and splits; cards fan out
    sz = 200 - 50 * u; y = 1190 - 730 * u
    cx_ = 620 - 80 * u; brush_char(p, '香', cx_ - sz * 0.52 - 70 * u, y, sz, 1); brush_char(p, '港', cx_ + sz * 0.52 + 70 * u, y, sz, 1)
    p.text('fragrant', cx_ - sz * 0.52 - 70 * u, y + 70, 44, RED, anchor='c'); p.text('harbour', cx_ + sz * 0.52 + 70 * u, y + 70, 44, RED, anchor='c')
    if t >= 3.2:
        q = ease((t - 3.2) / 0.3); p.text('?', 540, y - 10 - 20 * q, 120, RED, q, anchor='c')
    for i, (x, r) in enumerate(((250, -0.12), (540, 0.0), (830, 0.12))):
        k = ease((t - 3.3 - i * 0.18) / 0.4)
        card(p, x, 860 + abs(i - 1) * 40, 270, 380, r, str(i + 1), '', '', k, icon=[ic_junk, ic_fall, ic_tree][i], t=t)


def sc_pirate(p, t):
    u = t - T_C1; k = ease(u / 0.4)
    waves(p, 60, 1020, 1040, t, 12, WASH_T, 5); waves(p, 60, 1020, 1090, t, 8, INK, 3, 0.6, 1.5); waves(p, 60, 1020, 1150, t, 6, WASH_T, 3, ph=3)
    p.line([(60, 700), (230, 600), (380, 660), (520, 560), (700, 640)], PEN, 3, 0.7, prog=k)           # coast hills
    x = 700 - 160 * ease(u / 3.0)
    junk(p, x, 1050 + math.sin(t * 2) * 6, 1.25, t, prog=ease(u / 0.5))
    if u > 0.5: put_peep(p.cr, 43, 230, WASH_R, x - 20, 1000 + math.sin(t * 2) * 6, crop=0.66)
    if u > 1.0:
        q = back((u - 1.0) / 0.4); p.text('Auntie Heung?', 120, 420 + (1 - min(1, q)) * 30, 92, RED, min(1, q), rot=-0.04)
        p.text('香姑', 140, 520, 64, INK, min(1, q), font=CJK, bold=True)
    if u > 1.7: p.text('pirate queen ... legend', 560, 520, 48, PEN, ease((u - 1.7) / 0.3), rot=-0.03)
    p.circ(980, 330, 44, RED, 5, fill=(1.0, 0.92, 0.55, 1)); p.text('1', 980, 354, 68, PEN, anchor='c')


def sc_fall(p, t):
    u = t - T_C2; k = ease(u / 0.5)
    cliff = [(90, 400), (330, 380), (380, 600), (360, 900), (420, 1040), (90, 1040)]
    p.wash(cliff, WASH_G, 0.45); p.line(cliff[:-1], PEN, 4, prog=k)
    for r in range(4): p.line([(110 + r * 50, 470 + r * 120), (170 + r * 50, 520 + r * 120)], PEN, 2, 0.6)
    fl = ease((u - 0.3) / 0.8)
    for s_ in range(6):                                    # falling strands
        x0 = 335 + s_ * 9; y1 = 420 + 600 * fl
        pts = [(x0 + math.sin(yy * 0.03 + t * 8 + s_) * 3 + (yy - 420) * 0.06, yy) for yy in range(420, int(y1), 20)]
        p.line(pts, WASH_T, 6, 0.85, j=0.6)
    if fl > 0.9:
        for k2 in range(5):
            r = 20 + ((t * 60 + k2 * 25) % 120); p.line(arc_pts(380, 1040, r, r * 0.3, math.pi, 2 * math.pi, 14), WASH_T, 3, max(0, 1 - r / 140))
    waves(p, 330, 1020, 1060, t, 10, WASH_T, 5); waves(p, 330, 1020, 1120, t, 7, INK, 3, 0.6, 2)
    sx = 900 - 200 * ease(u / 2.2); junk(p, sx, 1070 + math.sin(t * 2) * 5, 0.85, t, flag=False)
    if u > 1.2:                                            # water barrels on deck
        for b in range(3): p.circ(sx - 60 + b * 46, 1000, 18, PEN, 3, fill=(0.75, 0.58, 0.40, 1))
    if u > 0.9:
        q = min(1, back((u - 0.9) / 0.4)); p.text('Waterfall Bay?', 470, 470 + (1 - q) * 30, 88, RED, q, rot=-0.04)
        p.text('sweet, fresh water', 520, 560, 52, PEN, q, rot=-0.03)
    p.circ(980, 330, 44, RED, 5, fill=(1.0, 0.92, 0.55, 1)); p.text('2', 980, 354, 68, PEN, anchor='c')


def sc_incense(p, t):
    u = t - T_C3
    if t < T_MAP:
        g = ease(u / 0.9); incense_tree(p, 540, 1150, g * 1.5, t); smoke(p, 560, 640, t, T_C3 + 0.6, 320)
        p.text('3', 540, 470, 110, RED, ease(u / 0.3), anchor='c')
        if u > 0.5:
            q = ease((u - 0.5) / 0.3); p.text('土沉香', 760, 820, 70, INK, q, font=CJK, bold=True); p.text('incense tree', 760, 880, 50, PEN, q)
        return
    u = t - T_MAP; k = ease(u / 0.35)
    p.cr.save(); p.cr.translate(540 * (1 - k), 960 * (1 - k)); p.cr.scale(0.5 + 0.5 * k, 0.5 + 0.5 * k)
    p.cr.set_source_surface(coast_layer(V1), 0, 0); p.cr.paint_with_alpha(k); p.cr.restore()
    if k < 1: return
    P = [V1.xy(*q) for q in ROUTE]; prog = ease((u - 0.3) / 2.0); dotted(p, P, prog)
    p.text('New Territories', 470, 400, 50, PEN, rot=-0.03)
    tx, ty = V1.xy(114.172, 22.298); ta = 1 - ease((t - T_SMOKE + 0.6) / 0.3)
    p.text('Tsim Sha Tsui', tx + 22, ty - 18, 42, PEN, ta); p.text('香埗頭', tx + 22, ty + 28, 38, INK, ta, font=CJK)
    ax, ay = V1.xy(*ABD)
    if prog > 0.05:
        L = poly_len(P); bx, by = along(P, L, L[-1] * prog)
        sampan(p, bx, by + 18, 0.45, t, None)
    if prog >= 1 and t < T_SMOKE - 0.4:
        p.circ(ax, ay, 26, RED, 5, fill=(1.0, 0.92, 0.55, 0.9))
        p.text('small south-side bay', ax - 330, ay + 90, 46, RED, rot=-0.02)
    if t >= T_SMOKE - 0.4:                                 # boat people, Heung Gong drifts up like smoke
        v = t - (T_SMOKE - 0.4)
        sampan(p, ax - 250, ay + 110, 0.7, t, 45, WASH_W, 0.0); sampan(p, ax + 250, ay + 120, 0.7, t, 9, WASH_T, 1.7)
        smoke(p, ax, ay - 20, t, T_SMOKE - 0.4, 300)
        q = ease(v / 0.5); yy = ay - 120 - 90 * ease(v / 1.2)
        p.text('Heung Gong', ax - 160, yy, 84, SMOKE if v < 0.3 else RED, q, anchor='c', rot=math.sin(t * 2) * 0.03)
        p.text('香港', ax - 160, yy + 76, 66, INK, q, anchor='c', font=CJK, bold=True)


def sc_verdict(p, t):
    u = t - T_VERD
    for i, (x, r) in enumerate(((250, -0.10), (540, 0.0), (830, 0.10))):
        cr_ = (u - 0.55 - i * 0.3) if i < 2 else 0; tk = (u - 1.3) if i == 2 else 0
        card(p, x, 830 + abs(i - 1) * 30, 270, 400, r, str(i + 1), ['Auntie Heung', 'Waterfall', 'Incense bay'][i], ['香姑', '瀑布', '香木'][i], 1.0,
             crossed=cr_, ticked=tk, icon=[ic_junk, ic_fall, ic_tree][i], t=t)
    if u > 1.4:
        q = ease((u - 1.4) / 0.3); p.text('most historians', 640, 1150, 64, (0.15, 0.55, 0.30), q, rot=-0.03)
    p.text('Which story is true?', 540, 520, 76, PEN, ease(u / 0.3), anchor='c', rot=-0.02)


def sc_ship(p, t):
    u = t - T_SHIP; k = ease(u / 0.35)
    p.cr.set_source_surface(coast_layer(V2), 0, 0); p.cr.paint_with_alpha(k)
    ax, ay = V2.xy(*ABD); g = ease((u - 0.5) / 1.6)
    if g > 0:                                              # the name spreads from the bay over the whole island (fill wipe)
        cr = p.cr; cr.save(); cr.move_to(*HKI[0])
        for q in HKI[1:]: cr.line_to(*q)
        cr.close_path(); cr.clip(); cr.set_source_rgba(*WASH_R, 0.55); cr.arc(ax, ay, 40 + 700 * g, 0, 2 * math.pi); cr.fill(); cr.restore()
    p.circ(ax, ay, 18, RED, 4, fill=(1.0, 0.92, 0.55, 1)); p.text('the bay', ax - 70, ay + 70, 42, RED)
    if g > 0.3:
        q = ease((g - 0.3) / 0.4); hx, hy = V2.xy(114.185, 22.268)
        p.text('Hong Kong', hx, hy, 70 + 30 * g, PEN, q, anchor='c'); p.text('Island', hx, hy + 70, 52, PEN, q, anchor='c')
    sx = 1000 - 520 * ease(u / 2.4); tall_ship(p, sx, 1180, 0.85, t); waves(p, 60, 1020, 1200, t, 7, WASH_T, 4)
    tg = ease((u - 0.2) / 0.3)
    if tg > 0:
        p.wash([(sx + 120, 860), (sx + 250, 860), (sx + 250, 930), (sx + 120, 930)], (1.0, 0.92, 0.55), 0.95 * tg)
        p.line([(sx + 120, 860), (sx + 250, 860), (sx + 250, 930), (sx + 120, 930), (sx + 120, 860)], PEN, 3, tg)
        p.text('1841', sx + 185, 914, 58, PEN, tg, anchor='c'); p.line([(sx + 120, 895), (sx + 30, 960)], PEN, 2.5, tg)
    p.text('British sailors used it', 90, 400, 64, PEN, ease(u / 0.3), rot=-0.02)
    p.text('for the whole island', 120, 466, 64, PEN, ease((u - 0.4) / 0.3), rot=-0.02)


def sc_aberdeen(p, t):
    u = t - T_ABD; k = ease(u / 0.6)
    hills = [(60, 760), (200, 640), (330, 700), (480, 600), (640, 690), (800, 620), (1020, 720)]
    p.line(hills, PEN, 3.5, prog=k); p.wash(hills + [(1020, 900), (60, 900)], WASH_G, 0.30 * k)
    for i in range(14):                                    # tower blocks along the waterfront
        bx = 80 + i * 66; bh = 120 + (i * 37 % 5) * 40; kk = ease((u - 0.1 - i * 0.03) / 0.3)
        if kk <= 0: continue
        r = [(bx, 900), (bx, 900 - bh * kk), (bx + 50, 900 - bh * kk), (bx + 50, 900)]
        p.wash(r, [WASH_W, WASH_R, WASH_T][i % 3], 0.35); p.line(r, PEN, 2.6)
        for wy in range(int(900 - bh * kk) + 18, 890, 28): p.line([(bx + 10, wy), (bx + 40, wy)], PEN, 1.6, 0.5, j=0.4)
    br = ease((u - 0.6) / 0.8)                             # Ap Lei Chau Bridge outline
    p.line([(560, 1010), (1020, 940)], PEN, 5, prog=br)
    for c in range(5):
        if br > c / 5: x = 600 + c * 90; p.line([(x, 1004 - c * 13.5), (x, 1080)], PEN, 3.5)
    if br > 0.5: p.text('Ap Lei Chau Bridge', 700, 920, 40, PEN, ease((br - 0.5) * 2), rot=-0.15)
    waves(p, 60, 1020, 1090, t, 8, WASH_T, 4); waves(p, 60, 1020, 1160, t, 6, INK, 2.5, 0.5, 2)
    for i, (x, y, n, w) in enumerate(((210, 1150, 96, WASH_R), (470, 1185, 11, WASH_W), (760, 1160, 59, WASH_T))):
        if u > 0.3 + i * 0.25: sampan(p, x, y, 0.75, t, n, w, i * 1.3)
    if t >= 20.7:                                          # 香港仔 = Little Hong Kong
        q = min(1, back((t - 20.7) / 0.4)); p.cr.save(); p.cr.translate(540, 520); p.cr.scale(0.7 + 0.3 * q, 0.7 + 0.3 * q)
        brush_char(p, '香', -190, 0, 170, (t - 20.7) / 0.35); brush_char(p, '港', 0, 0, 170, (t - 20.95) / 0.35); brush_char(p, '仔', 190, 0, 170, (t - 21.2) / 0.35)
        p.cr.restore()
    if t >= 21.95:
        q = ease((t - 21.95) / 0.3); p.wash([(150, 560), (930, 560), (930, 640), (150, 640)], (0.97, 0.95, 0.90), 0.9 * q); p.text('= Little Hong Kong', 540, 620, 80, RED, q, anchor='c', rot=-0.02)
    p.text('Aberdeen today', 540, 420, 72, PEN, min(ease(u / 0.3), 1 - ease((t - 20.4) / 0.3)), anchor='c', rot=-0.02)
    if u > 1.2:                                            # MTR South Island Line, small icon
        q = ease((u - 1.2) / 0.3); x, y = 1000, 330
        p.circ(x, y, 34, PEN, 3, fill=(0.71, 0.74, 0.0, q)); p.text('M', x, y + 14, 42, (1, 1, 1), q, anchor='c', bold=True)
        p.text('South Island Line', x + 40, y + 74, 34, PEN, q, anchor='r')


def frame(f, out):
    t = f / FPS; S = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(S); p = Pen(cr, f)
    pat = cairo.SurfacePattern(paper_surf()); pat.set_extend(cairo.EXTEND_REPEAT); cr.set_source(pat); cr.paint()
    if t < T_C1: sc_open(p, t)
    elif t < T_C2: sc_pirate(p, t)
    elif t < T_C3: sc_fall(p, t)
    elif t < T_VERD: sc_incense(p, t)
    elif t < T_SHIP: sc_verdict(p, t)
    elif t < T_ABD: sc_ship(p, t)
    else: sc_aberdeen(p, t)
    if t >= 2.9:                                           # series tag, top-left (after the hook headline has gone)
        q = ease((t - 2.9) / 0.3); p.wash([(76, 262), (360, 262), (356, 322), (80, 318)], RED, 0.92 * q)
        p.text('HK NAMES #1', 96, 306, 44, (1, 1, 1), q)
    if T_MAP <= t < T_VERD or T_SHIP <= t < T_ABD:
        p.text('Coastline: © OpenStreetMap contributors', 170, 1252, 28, (0.35, 0.35, 0.4), 0.85)
    if out.endswith('.png'): S.write_to_png(out)
    else: S.write_to_png(f'{out}/{f:04d}.png')


def job(a): frame(*a)


if __name__ == '__main__':
    out = sys.argv[1]
    if out.endswith('.png'): frame(int(sys.argv[2]), out); sys.exit()
    os.makedirs(out, exist_ok=True)
    fs = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(N)
    with Pool(4) as P: P.map(job, [(f, out) for f in fs], chunksize=8)
