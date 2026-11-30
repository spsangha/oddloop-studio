#!/usr/bin/env python3
"""Pacific Place 'Dreaming of Christmas' - 7 free spots, 1 walk: a code-drawn POP-UP STORYBOOK, one page per stop.
Paper grain: ambientCG Paper001 (CC0). Walkers: Open Peeps (CC0, recoloured). Route strip order from the Swire press release;
the street map on the summary card is OSM (ODbL). Usage: python3 gen_plates.py <out_dir> [frames]   30 fps, 1080x1920"""
import cairo, math, os, sys, io
import numpy as np
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
N = 693                                                     # 0 .. 23.1 s, the summary card takes over at 23.1
INK = (0.13, 0.20, 0.42); PEN = (0.12, 0.12, 0.17); RED = (0.80, 0.20, 0.16); GOLD = (0.96, 0.74, 0.22)
WASH_T = (0.36, 0.66, 0.66); WASH_W = (0.96, 0.78, 0.52); WASH_R = (0.92, 0.55, 0.48); WASH_G = (0.55, 0.75, 0.50)
NIGHT = (0.30, 0.36, 0.60); CREAM = (1.0, 0.97, 0.88); PAGE = (0.995, 0.98, 0.95)
FONT = 'Patrick Hand'; CJK = 'Noto Serif CJK TC'
# page starts (VO word times, words.json)
P_ADM, P_LG1, P_L1, P_OUT, P_HRS, P_END = 3.6, 6.1, 9.3, 14.7, 18.3, 23.1
STOP_T = [7.4, 10.5, 11.6, 12.6, 13.6, 16.35, 17.4]        # when each of the 7 stops pops up
BX0, BX1, BY0, BY1, SPINE = 60, 1020, 560, 1150, 540          # the open book


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def back(u): u = max(0.0, min(1.0, u)); return 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2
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


def put_peep(cr, n, h, wash, x, y, a=1.0):
    s = peep(n, h, wash); cr.set_source_surface(s, x - s.get_width() / 2, y - s.get_height()); cr.paint_with_alpha(a)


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
        if w >= 2.5 and j > 0.5:                              # second rough pass
            cr.set_source_rgba(*col, a * 0.45); cr.set_line_width(w * 0.6)
            for i in range(m):
                x, y = pts[i]; x += nz(i + s.seed * 5.7, 3 + x * 0.013) * j * 2.2; y += nz(i + s.seed * 2.9, 7 + y * 0.013) * j * 2.2
                cr.move_to(x, y) if i == 0 else cr.line_to(x, y)
            cr.stroke()
    def wash(s, pts, col, a=0.45):
        cr = s.cr; cr.set_source_rgba(*col, a); cr.move_to(*pts[0])
        for q in pts[1:]: cr.line_to(*q)
        cr.close_path(); cr.fill()
    def circ(s, cx, cy, r, col=PEN, w=4, fill=None, a=1.0, ry=None):
        ry = ry or r
        if fill: s.cr.save(); s.cr.translate(cx, cy); s.cr.scale(1, ry / r); s.cr.set_source_rgba(*fill); s.cr.arc(0, 0, r, 0, 2 * math.pi); s.cr.fill(); s.cr.restore()
        if col: s.line([(cx + r * math.cos(2 * math.pi * k / 36), cy + ry * math.sin(2 * math.pi * k / 36)) for k in range(37)], col, w, a, j=1.0)
    def text(s, txt, x, y, size, col=INK, a=1.0, anchor='l', rot=0.0, font=FONT, bold=False):
        cr = s.cr; cr.select_font_face(font, 0, 1 if bold else 0); cr.set_font_size(size); w = cr.text_extents(txt).x_advance
        cr.save(); cr.translate(x, y); cr.rotate(rot); cr.move_to({'l': 0, 'c': -w / 2, 'r': -w}[anchor], 0)
        cr.set_source_rgba(*col, a); cr.show_text(txt); cr.restore(); return w


def star_pts(cx, cy, r, n=5, inner=0.45, rot=-math.pi / 2):
    return [(cx + (r if k % 2 == 0 else r * inner) * math.cos(rot + k * math.pi / n), cy + (r if k % 2 == 0 else r * inner) * math.sin(rot + k * math.pi / n)) for k in range(2 * n + 1)]


def pop(p, k, x, base_y, draw):
    """pop-up: the piece unfolds up from the page fold line at base_y (y-scale with an overshoot) and casts a fold shadow"""
    if k <= 0: return
    s = max(0.02, back(k))
    p.wash([(x - 150, base_y), (x + 150, base_y), (x + 120, base_y + 16), (x - 120, base_y + 16)], (0, 0, 0), 0.08 * min(1, k * 2))
    p.cr.save(); p.cr.translate(x, base_y); p.cr.scale(1, s); draw(p); p.cr.restore()


def badge(p, n, x, y, k):
    if k <= 0: return
    r = 34 * back(k); p.circ(x, y, r, RED, 4, fill=(*GOLD, 1)); p.text(str(n), x, y + 15 * min(1, back(k)), 46, PEN, anchor='c')


def label(p, en, zh, x, y, k, col=PEN, size=50):
    if k <= 0: return
    q = ease(k); p.text(en, x, y + (1 - q) * 16, size, col, q, anchor='c', rot=-0.02)
    if zh: p.text(zh, x, y + 46 + (1 - q) * 16, size * 0.66, INK, q, anchor='c', font=CJK)


# ---- pop-up pieces (drawn with the fold line at y = 0, growing upward) ----
def bear(p, x, y, s, col=(0.62, 0.44, 0.30)):
    for ex in (-0.55, 0.55): p.circ(x + ex * 30 * s, y - 92 * s, 13 * s, PEN, 2.5, fill=(*col, 1))
    p.circ(x, y - 40 * s, 38 * s, PEN, 3, fill=(*col, 1), ry=44 * s)
    p.circ(x, y - 80 * s, 30 * s, PEN, 3, fill=(*col, 1))
    p.circ(x - 10 * s, y - 84 * s, 3 * s, None, fill=(*PEN, 1)); p.circ(x + 10 * s, y - 84 * s, 3 * s, None, fill=(*PEN, 1))
    p.circ(x, y - 72 * s, 9 * s, None, fill=(0.92, 0.82, 0.68, 1))


def moon_piece(t):
    def d(p):
        g = 0.5 + 0.5 * math.sin(t * 2.2)
        for r, a in ((230, 0.10), (190, 0.14)): p.circ(0, -330, r + 10 * g, None, fill=(*GOLD, a))
        p.circ(0, -330, 150, PEN, 4, fill=(*CREAM, 1))
        sh = 60 * math.sin(t * 0.9)                                   # the moving moon: its shadow slides across
        p.cr.save(); p.cr.arc(0, -330, 150, 0, 2 * math.pi); p.cr.clip(); p.circ(110 + sh, -350, 150, None, fill=(*NIGHT, 0.22)); p.cr.restore()
        for cx, cy, r in ((-50, -370, 22), (40, -280, 16), (-20, -260, 12)): p.circ(cx, cy, r, PEN, 2, fill=(0.9, 0.86, 0.74, 1))
        mt = [(-300, 0), (-170, -190), (-90, -90), (10, -230), (130, -80), (210, -150), (300, 0)]
        p.wash(mt, (0.42, 0.50, 0.72), 0.9); p.line(mt, PEN, 3.5)
        p.wash([(-190, -160), (-170, -190), (-150, -160)], CREAM, 1); p.wash([(-10, -200), (10, -230), (30, -200)], CREAM, 1)
        for x in (-110, 150): bear(p, x, -6, 0.75 if x < 0 else 0.5)
    return d


def lake(p, t, x, y):
    p.circ(x, y, 300, PEN, 3, fill=(*NIGHT, 0.45), ry=60)
    for k in range(5):
        yy = y - 30 + k * 14; w_ = 120 - k * 18 + math.sin(t * 3 + k) * 14
        p.line([(x - w_, yy), (x + w_, yy)], (*CREAM,), 4, 0.8, j=0.8)


def village_piece(t):
    def d(p):
        for i, (x, w, h, col) in enumerate(((-150, 110, 150, WASH_R), (-30, 130, 200, WASH_W), (100, 110, 160, WASH_G))):
            body = [(x - w / 2, 0), (x - w / 2, -h), (x + w / 2, -h), (x + w / 2, 0)]
            p.wash(body, col, 0.85); p.line(body, PEN, 3)
            roof = [(x - w / 2 - 14, -h), (x, -h - 80), (x + w / 2 + 14, -h)]
            p.wash(roof, (0.62, 0.22, 0.18), 0.9); p.line(roof, PEN, 3); p.line([(x - w / 2 - 6, -h - 4), (x, -h - 72), (x + w / 2 + 6, -h - 4)], CREAM, 7, 0.9, j=0.5)
            p.wash([(x + 18, -h - 50), (x + 18, -h - 100), (x + 40, -h - 100), (x + 40, -h - 32)], (0.55, 0.30, 0.25), 1)
            for k in range(8):
                v = ((t * 0.5 + k / 8 + i * 0.3) % 1); p.circ(x + 29 + math.sin(v * 7) * 10, -h - 110 - v * 90, 8 + 10 * v, None, fill=(0.75, 0.75, 0.78, 0.5 * (1 - v)))
            p.wash([(x - 18, -60), (x + 18, -60), (x + 18, -10), (x - 18, -10)], (*GOLD,), 0.9); p.line([(x - 18, -60), (x + 18, -60), (x + 18, -10), (x - 18, -10), (x - 18, -60)], PEN, 2.5)
    return d


def acorn_piece(t):
    def d(p):
        body = [(-110 + 220 * k / 20 + 0, -150 + 150 * math.sin(math.pi * k / 20) * 0 ) for k in range(21)]
        pts = [(110 * math.cos(a), -160 + 170 * math.sin(a) * (1.0 if a > 0 else 0.0)) for a in np.linspace(0, math.pi, 25)]
        p.wash([(110, -160)] + pts + [(-110, -160)], (0.80, 0.55, 0.30), 1); p.line([(110, -160)] + pts, PEN, 3.5)
        cap = [(-140, -150), (-120, -230), (0, -270), (120, -230), (140, -150)]
        p.wash(cap, (0.50, 0.33, 0.20), 1); p.line(cap + [(-140, -150)], PEN, 3.5)
        for k in range(-3, 4): p.line([(k * 36, -160), (k * 30, -250)], PEN, 1.8, 0.6, j=0.6)
        p.line([(0, -270), (8, -310), (26, -320)], PEN, 6)
        g = 0.6 + 0.4 * math.sin(t * 5)
        p.circ(0, -70, 46, PEN, 4, fill=(1.0, 0.85, 0.40, g)); p.line([(-46, -70), (46, -70)], PEN, 2.5); p.line([(0, -116), (0, -24)], PEN, 2.5)
        p.wash(star_pts(0, -70, 20 + 4 * g), RED, 0.9)
    return d


def star_piece(t):
    def d(p):
        p.line([(0, 0), (0, -150)], PEN, 5)
        rot = -math.pi / 2 + 0.15 * math.sin(t * 1.5)
        for k in range(12):
            a = k * math.pi / 6 + t * 0.6; r0, r1 = 150, 190 + 14 * math.sin(t * 4 + k)
            p.line([(r0 * math.cos(a), -280 + r0 * math.sin(a)), (r1 * math.cos(a), -280 + r1 * math.sin(a))], GOLD, 5, 0.8, j=0.6)
        sp = star_pts(0, -280, 135, rot=rot); p.wash(sp, GOLD, 1); p.line(sp, PEN, 4)
        p.wash(star_pts(0, -280, 60, rot=rot), (1.0, 0.88, 0.45), 1)
    return d


def book_piece(t):
    def d(p):
        L = [(-200, -40), (-190, -230), (0, -205), (0, -15)]; R = [(0, -15), (0, -205), (190, -230), (200, -40)]
        p.wash(L, PAGE, 1); p.wash(R, PAGE, 1); p.line(L + [L[0]], PEN, 3.5); p.line(R + [R[0]], PEN, 3.5)
        p.wash([(-215, -30), (0, -2), (215, -30), (205, -20), (0, 10), (-205, -20)], (0.62, 0.22, 0.18), 1)
        for k in range(4): p.line([(-170, -190 + k * 34), (-30, -170 + k * 34)], INK, 2, 0.5, j=0.6); p.line([(30, -170 + k * 34), (170, -190 + k * 34)], INK, 2, 0.5, j=0.6)
        u = (t * 0.8) % 1; ang = math.pi * ease(u); x = 190 * math.cos(ang)        # a page turning on its own
        pg = [(0, -15), (0, -205), (x, -230 - 60 * math.sin(ang)), (x * 1.05, -40 - 40 * math.sin(ang))]
        p.wash(pg, (0.97, 0.94, 0.86), 1); p.line(pg + [pg[0]], PEN, 2.5)
        for k in range(3): p.circ(-120 + k * 120, -260 - 40 * math.sin(t * 2 + k), 7, None, fill=(*GOLD, 0.9))
    return d


def well_piece(t):
    def d(p):
        p.wash([(-130, 0), (-130, -120), (130, -120), (130, 0)], (0.70, 0.68, 0.66), 1)
        for r in range(3):
            for c in range(5): p.line([(-130 + c * 52 + (r % 2) * 26, -r * 40), (-130 + c * 52 + (r % 2) * 26, -r * 40 - 40)], PEN, 2, 0.7, j=0.6)
            p.line([(-130, -r * 40 - 40), (130, -r * 40 - 40)], PEN, 2, 0.7, j=0.6)
        p.circ(0, -120, 130, PEN, 3.5, fill=(0.25, 0.32, 0.50, 1), ry=28)
        for x in (-110, 110): p.line([(x, -120), (x, -300)], (0.45, 0.30, 0.20), 9)
        roof = [(-170, -280), (0, -380), (170, -280)]; p.wash(roof, (0.62, 0.22, 0.18), 1); p.line(roof, PEN, 3.5)
        p.line([(-110, -260), (110, -260)], PEN, 4); by = -230 + 20 * math.sin(t * 2); p.line([(0, -260), (0, by)], PEN, 2)
        p.wash([(-22, by), (22, by), (16, by + 34), (-16, by + 34)], (0.55, 0.40, 0.30), 1)
        for k in range(5):
            v = (t * 0.7 + k / 5) % 1; p.wash(star_pts(-80 + k * 40, -150 - v * 160, 10 * (1 - v) + 3), GOLD, 1 - v)
    return d


def floatbear_piece(t):
    def d(p):
        y = -280 + 26 * math.sin(t * 1.8)
        p.line([(0, 0), (12, -80), (-8, -160), (0, y + 60)], PEN, 2)
        for k in range(3): p.circ(-90 + k * 90, y - 120 - 20 * math.sin(t * 2 + k), 34, PEN, 3, fill=(*[WASH_R, GOLD, WASH_T][k], 1), ry=42)
        bear(p, 0, y + 70, 1.3, (0.86, 0.78, 0.66))
        for k in range(4): p.wash(star_pts(-160 + k * 110, y - 20 + 30 * math.sin(t * 3 + k), 12), GOLD, 0.9)
    return d


def admiralty_piece(t):
    def d(p):
        bld = [(-60, 0), (-60, -330), (230, -330), (230, 0)]
        p.wash(bld, (0.80, 0.88, 0.90), 1); p.line(bld, PEN, 3.5)
        for r in range(6):
            for c in range(5): p.line([(-40 + c * 54, -310 + r * 50), (-40 + c * 54, -280 + r * 50)], WASH_T, 10, 0.6, j=0.5)
        p.wash([(40, 0), (40, -80), (130, -80), (130, 0)], (*GOLD,), 0.8); p.line([(40, 0), (40, -80), (130, -80), (130, 0)], PEN, 3)
        p.text('Pacific Place', 85, -345, 40, PEN, anchor='c')
        p.line([(-200, 0), (-200, -230)], PEN, 6)                       # MTR exit sign
        p.circ(-200, -280, 52, PEN, 4, fill=(0.80, 0.18, 0.20, 1)); p.text('MTR', -200, -266, 38, (1, 1, 1), anchor='c', bold=True)
        p.wash([(-250, -200), (-150, -200), (-150, -140), (-250, -140)], GOLD, 1); p.line([(-250, -200), (-150, -200), (-150, -140), (-250, -140), (-250, -200)], PEN, 3)
        p.text('Exit F', -200, -156, 40, PEN, anchor='c', bold=True)
    return d


# ---- book, page turns, route strip ----
def book(p, night=False):
    cr = p.cr
    p.wash([(BX0 - 18, BY0 - 14), (BX1 + 18, BY0 - 14), (BX1 + 18, BY1 + 24), (BX0 - 18, BY1 + 24)], (0.55, 0.20, 0.18), 1)   # cover
    for (a, b) in ((BX0, SPINE), (SPINE, BX1)):
        p.wash([(a, BY0), (b, BY0), (b, BY1), (a, BY1)], PAGE, 1)
        if night: p.wash([(a, BY0), (b, BY0), (b, BY1 - 140), (a, BY1 - 140)], NIGHT, 0.20)
    g = cairo.LinearGradient(SPINE - 50, 0, SPINE + 50, 0); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(0.5, 0, 0, 0, 0.18); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.set_source(g); cr.rectangle(SPINE - 50, BY0, 100, BY1 - BY0); cr.fill()
    p.line([(BX0, BY0), (BX1, BY0), (BX1, BY1), (BX0, BY1), (BX0, BY0)], PEN, 3.5); p.line([(SPINE, BY0), (SPINE, BY1)], PEN, 2.5, 0.7)


def page_turn(p, u):
    """a page lifting from the right edge and flipping to the left; u 0..1"""
    if u <= 0 or u >= 1: return
    a = math.pi * ease(u); x = SPINE + (BX1 - SPINE) * math.cos(a); lift = 70 * math.sin(a)
    pg = [(SPINE, BY0), (x, BY0 - lift), (x, BY1 + lift * 0.4), (SPINE, BY1)]
    p.wash(pg, (0.97, 0.95, 0.90), 1); p.wash(pg, (0, 0, 0), 0.10 * math.sin(a)); p.line(pg + [pg[0]], PEN, 3)
    p.cr.set_source_rgba(0, 0, 0, 0.10); p.cr.rectangle(min(x, SPINE), BY0, abs(x - SPINE) * 0.3 + 10, BY1 - BY0); p.cr.fill()


STRIP = [('F', 'Exit F')] + [(str(i + 1), '') for i in range(7)]
def route_strip(p, t):
    """7-stop walk strip under the book: Exit F -> 1..7, a walker marker moves, reached stops turn gold"""
    y = 1205; xs = [120 + i * 118 for i in range(8)]
    p.line([(xs[0], y), (xs[-1], y)], PEN, 3, 0.6)
    for i, x in enumerate(xs):
        reached = (i == 0 and t >= P_ADM) or (i > 0 and t >= STOP_T[i - 1])
        p.circ(x, y, 22, PEN, 3, fill=(*(GOLD if reached else PAGE), 1))
        p.text(STRIP[i][0], x, y + 10, 30, PEN, anchor='c')
    k = sum(1 for s in STOP_T if t >= s); prog = xs[0] if t < P_ADM else xs[k]
    p.wash(star_pts(prog, y - 46, 16), RED, 0.95)
    for x0, x1, txt in ((xs[1], xs[1], 'LG1'), (xs[2], xs[5], 'L1'), (xs[6], xs[7], 'Star St')):
        p.text(txt, (x0 + x1) / 2, y + 58, 30, INK, 0.8, anchor='c')


def level_tag(p, txt, zh, t, t0):
    k = ease((t - t0) / 0.3)
    if k <= 0: return
    y0 = BY0 - 120                                          # above the book, top-left (the hook cards have gone by then)
    p.wash([(BX0 + 10, y0), (BX0 + 250, y0 - 2), (BX0 + 248, y0 + 74), (BX0 + 12, y0 + 76)], RED, 0.92 * k)
    p.text(txt, BX0 + 130, y0 + 56, 56, (1, 1, 1), k, anchor='c', bold=True)
    if zh: p.text(zh, BX0 + 268, y0 + 52, 36, INK, k, font=CJK)


def frame(f, out):
    t = f / FPS; S = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(S); p = Pen(cr, f)
    pat = cairo.SurfacePattern(paper_surf()); pat.set_extend(cairo.EXTEND_REPEAT); cr.set_source(pat); cr.paint()
    for k in range(9):                                     # gentle falling snow dots on the desk around the book
        x = (k * 131 + 40) % 1040 + 20; y = 280 + ((t * 40 + k * 97) % 260)
        p.circ(x, y, 5, None, fill=(0.70, 0.78, 0.88, 0.7))
    night = P_LG1 <= t < P_L1 or t < P_ADM
    book(p, night)
    base = BY1 - 150
    if t < P_ADM:                                          # frame 0: page mid-turn, the moon popping up
        pop(p, (t + 0.25) / 0.7, 790, base, moon_piece(t))
        p.text('Dreaming of', 790, BY1 - 90, 44, PEN, anchor='c'); p.text('Christmas', 790, BY1 - 42, 52, RED, anchor='c')
        k7 = ease((t - 1.6) / 0.3)
        if k7 > 0:
            p.text('7', 300, 900, 260, RED, k7, anchor='c', rot=-0.05); p.text('free spots', 300, 980, 56, PEN, k7, anchor='c')
        page_turn(p, 0.35 + t / 1.2 if t < 0.78 else 0)
    elif t < P_LG1:
        u = t - P_ADM; pop(p, u / 0.6, 640, base, admiralty_piece(t))
        level_tag(p, 'START', '金鐘站', t, P_ADM + 0.2)
        for i, (n, w) in enumerate(((11, WASH_R), (59, WASH_T))):
            x = 180 + i * 90 + 80 * ease((u - 0.5) / 2.0); put_peep(cr, n, 250, w, x, base + 10, ease((u - 0.3) / 0.3))
        label(p, 'Admiralty Exit F', '金鐘站 F 出口', 700, BY0 - 100, (u - 0.4) / 0.3, RED, 56)
    elif t < P_L1:
        u = t - P_LG1; lake(p, t, 540, base + 40)
        pop(p, (t - STOP_T[0] + 0.5) / 0.7, 540, base, moon_piece(t))
        level_tag(p, 'LG1', '', t, P_LG1 + 0.2); badge(p, 1, 960, BY0 + 70, (t - STOP_T[0]) / 0.3)
        label(p, 'Moonlight Mountain', 'Garden Court · 月光山', 700, BY0 - 100, (t - STOP_T[0] - 0.4) / 0.3, RED, 56)
    elif t < P_OUT:
        level_tag(p, 'L1', '', t, P_L1 + 0.2)
        pieces = [(village_piece, 300, 'Santa\'s village', 'near Lane Crawford', 0.62), (acorn_piece, 780, 'Acorn Hut', 'near adidas', 0.62),
                  (star_piece, 300, 'Golden star', 'near Repetto', 0.62), (book_piece, 780, 'Storybook', 'Park Court', 0.75)]
        for i, (fn, x, en, sub, sc) in enumerate(pieces):
            t0 = STOP_T[1 + i]; k = (t - t0 + 0.3) / 0.6
            row_base = base - 300 if i < 2 else base + 30
            if k <= 0: continue
            cr.save(); cr.translate(x, row_base); cr.scale(sc, sc); cr.translate(-x, -row_base)
            pop(p, k, x, row_base, fn(t)); cr.restore()
            badge(p, 2 + i, x - 190, row_base - 230 * sc, (t - t0) / 0.3)
            q = ease((t - t0 - 0.2) / 0.3)
            p.text(en, x, row_base + 44, 40, RED, q, anchor='c'); p.text(sub, x, row_base + 80, 30, INK, q, anchor='c')
        page_turn(p, (t - P_L1) / 0.5)
    elif t < P_HRS:
        level_tag(p, 'Star St', '星街 · 永豐街', t, P_OUT + 0.2)
        for k in range(3): p.line([(BX0 + 40, base + 30 + k * 30), (BX1 - 40, base + 30 + k * 30)], (0.80, 0.78, 0.72), 6, 0.8, j=0.8)
        for i, (fn, x, en, sub, t0) in enumerate(((well_piece, 300, 'Wishing well', 'Wing Fung St', STOP_T[5]), (floatbear_piece, 780, 'Floating bear', 'Star St', STOP_T[6]))):
            k = (t - t0 + 0.4) / 0.6; pop(p, k, x, base, fn(t)); badge(p, 6 + i, x - 170, BY0 + 160, (t - t0) / 0.3)
            q = ease((t - t0 - 0.2) / 0.3); p.text(en, x, base + 60, 46, RED, q, anchor='c'); p.text(sub, x, base + 100, 32, INK, q, anchor='c')
        put_peep(cr, 96, 230, WASH_G, 540 + 40 * math.sin(t), base + 20, ease((t - P_OUT - 0.3) / 0.3))
        page_turn(p, (t - P_OUT) / 0.5)
    else:
        level_tag(p, 'HOURS', '開放時間', t, P_HRS + 0.2)
        u = t - P_HRS; k = (u + 0.2) / 0.5
        def clock(p_):
            p_.circ(0, -200, 150, PEN, 5, fill=(*CREAM, 1))
            for h in range(12): a = h * math.pi / 6; p_.line([(130 * math.sin(a), -200 - 130 * math.cos(a)), (145 * math.sin(a), -200 - 145 * math.cos(a))], PEN, 4)
            hr = (10 + 12 * ease((t - P_HRS - 0.4) / 1.4)) % 12; a = hr * math.pi / 6; m = (hr % 1) * 2 * math.pi + t * 3
            p_.line([(0, -200), (70 * math.sin(a), -200 - 70 * math.cos(a))], PEN, 9); p_.line([(0, -200), (110 * math.sin(m), -200 - 110 * math.cos(m))], RED, 5)
        pop(p, k, 300, base - 60, clock)
        label(p, '10am - 10pm', '每日 上午10時 至 晚上10時', 300, base + 10, (u - 0.6) / 0.3, RED, 56)
        def cal(p_):
            pg = [(-120, 0), (-120, -260), (120, -260), (120, 0)]; p_.wash(pg, PAGE, 1); p_.line(pg + [pg[0]], PEN, 4)
            p_.wash([(-120, -260), (120, -260), (120, -200), (-120, -200)], RED, 1)
            p_.text('JAN 2027', 0, -216, 40, (1, 1, 1), anchor='c', bold=True); p_.text('3', 0, -50, 150, PEN, anchor='c')
            for k_ in (-90, -60, 60, 90): p_.circ(k_, -262, 8, PEN, 3, fill=(*CREAM, 1))
        kc = (t - 19.4) / 0.5; pop(p, kc, 780, base - 300, cal)
        if kc > 0.5: p.text('until', 780, base - 600, 48, PEN, ease((kc - 0.5) * 2), anchor='c')
        kt = ease((t - 20.9) / 0.4)                      # Santa's Grotto ticket: the catch
        if kt > 0:
            cr.save(); cr.translate(780, base - 40 + (1 - kt) * 60); cr.rotate(-0.08)
            tk = [(-200, -70), (200, -70), (200, 70), (-200, 70)]; p.wash(tk, (1.0, 0.92, 0.70), kt); p.line(tk + [tk[0]], PEN, 3.5, kt)
            p.line([(110, -70), (110, 70)], PEN, 2.5, 0.6 * kt, j=0.5)
            p.text("Santa's Grotto", -40, -10, 42, RED, kt, anchor='c'); p.text('members only', -40, 40, 36, PEN, kt, anchor='c')
            p.text('ticket', 155, 12, 30, PEN, kt, anchor='c', rot=-1.57); cr.restore()
        page_turn(p, (t - P_HRS) / 0.5)
    route_strip(p, t)
    if out.endswith('.png'): S.write_to_png(out)
    else: S.write_to_png(f'{out}/{f:04d}.png')


def job(a): frame(*a)


if __name__ == '__main__':
    out = sys.argv[1]
    if out.endswith('.png'): frame(int(sys.argv[2]), out); sys.exit()
    os.makedirs(out, exist_ok=True)
    fs = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(N)
    with Pool(4) as P: P.map(job, [(f, out) for f in fs], chunksize=8)
