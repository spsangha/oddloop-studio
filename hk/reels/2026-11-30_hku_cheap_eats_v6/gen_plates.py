#!/usr/bin/env python3
"""HKU cheap eats plates: moving ballpoint sketches on lined lecture-note paper, drawn in code (pycairo).
A student's drawn Octopus-style card in the corner ticks 150 -> 118 -> 68 -> 23 as each meal is eaten.
Usage: python3 gen_plates.py <out_dir> [frame,frame,...]   (30 fps, 1080x1920, 604 frames = 0..20.13 s)"""
import cairo, math, os, sys
from multiprocessing import Pool

W, H, FPS, N = 1080, 1920, 30, 604
PAPER = (0.985, 0.972, 0.93); RULE = (0.55, 0.70, 0.90); MARG = (0.88, 0.32, 0.32)
INK = (0.12, 0.20, 0.55); PEN = (0.10, 0.10, 0.16); RED = (0.82, 0.18, 0.16)
HI_Y = (1.0, 0.90, 0.10); HI_P = (1.0, 0.45, 0.70); HI_G = (0.45, 0.95, 0.45)
FONT = 'Patrick Hand'
TICKS = [(5.95, 150, 118), (15.05, 118, 68), (18.95, 68, 23)]   # card deductions = scene t0s (template ticks there)
SCROLL = [(3.62, 1), (10.42, 2), (15.22, 3)]                     # page scroll to the next note block


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def back(u):
    u = max(0.0, min(1.0, u)); s = 1.9; u -= 1; return u * u * ((s + 1) * u + s) + 1
def nz(i, k=0):  # deterministic hash noise in [-1, 1]
    x = math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return (x - math.floor(x)) * 2 - 1


class Pen:
    """wobbly ballpoint lines; 'boil' changes the wobble seed every 3 frames so lines live like hand-drawn animation"""
    def __init__(s, cr, f): s.cr = cr; s.seed = f // 3
    def line(s, pts, col=INK, w=4.0, a=1.0, prog=1.0, j=1.6):
        cr = s.cr; n = len(pts)
        if n < 2 or prog <= 0: return
        m = max(2, int(round(1 + (n - 1) * min(1, prog))))
        cr.set_source_rgba(*col, a); cr.set_line_width(w); cr.set_line_cap(1); cr.set_line_join(1)
        for i in range(m):
            x, y = pts[i]; x += nz(i + s.seed * 7.1, x) * j; y += nz(i + s.seed * 3.3, y) * j
            cr.move_to(x, y) if i == 0 else cr.line_to(x, y)
        cr.stroke()
    def circ(s, cx, cy, rx, ry=None, col=INK, w=4.0, a=1.0, prog=1.0, a0=0, j=1.6, fill=None):
        ry = ry or rx; pts = [(cx + rx * math.cos(a0 + 2 * math.pi * k / 40), cy + ry * math.sin(a0 + 2 * math.pi * k / 40)) for k in range(41)]
        if fill:
            cr = s.cr; cr.set_source_rgba(*fill); cr.save(); cr.translate(cx, cy); cr.scale(rx, ry); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore(); cr.fill()
        s.line(pts, col, w, a, prog, j)
    def text(s, txt, x, y, size, col=INK, a=1.0, anchor='l', rot=0.0, prog=1.0):
        cr = s.cr; cr.select_font_face(FONT); cr.set_font_size(size)
        txt = txt[:max(0, int(round(len(txt) * min(1, prog))))] if prog < 1 else txt
        full = cr.text_extents(txt); w = full.x_advance
        dx = {'l': 0, 'c': -w / 2, 'r': -w}[anchor]
        cr.save(); cr.translate(x, y); cr.rotate(rot + nz(s.seed, 5) * 0.004); cr.move_to(dx, 0)
        cr.set_source_rgba(*col, a); cr.show_text(txt); cr.restore(); return w
    def hilite(s, x0, y, x1, col=HI_Y, prog=1.0, h=46, a=0.45):
        if prog <= 0: return
        cr = s.cr; xe = x0 + (x1 - x0) * min(1, prog); cr.set_source_rgba(*col, a)
        cr.move_to(x0, y - h / 2 + 4); cr.line_to(xe, y - h / 2 + nz(s.seed, 1) * 2); cr.line_to(xe + 6, y + h / 2); cr.line_to(x0 - 4, y + h / 2 - 3); cr.close_path(); cr.fill()


def paper(cr, off):
    cr.set_source_rgb(*PAPER); cr.paint()
    for k in range(0, 260):                                      # faint fibre speckle, scrolls with the page
        x = (nz(k, 1) * 0.5 + 0.5) * W; y = ((nz(k, 2) * 0.5 + 0.5) * 2400 - off) % 2400 - 240
        cr.set_source_rgba(0.6, 0.55, 0.45, 0.05); cr.arc(x, y, 1.5 + 2 * abs(nz(k, 3)), 0, 6.3); cr.fill()
    g = 64; y = 110 - off % g
    cr.set_line_width(2.2)
    while y < H:
        cr.set_source_rgba(*RULE, 0.75); cr.move_to(0, y); cr.line_to(W, y); cr.stroke(); y += g
    cr.set_source_rgba(*MARG, 0.85); cr.set_line_width(3); cr.move_to(128, 0); cr.line_to(128, H); cr.stroke()
    cr.move_to(136, 0); cr.line_to(136, H); cr.set_line_width(1.2); cr.stroke()
    for hy in (360, 960, 1560):                                  # punch holes (fixed to the binder side)
        y = (hy - off) % 1800 + 60
        cr.set_source_rgb(0.86, 0.83, 0.76); cr.arc(56, y, 22, 0, 6.3); cr.fill()
        cr.set_source_rgba(0.5, 0.45, 0.4, 0.4); cr.set_line_width(2); cr.arc(56, y, 22, 0, 6.3); cr.stroke()


# ---------------- food drawings (local coords around a centre) ----------------
def steam(p, x, y, t, n=3, h=220, spread=60, a=0.55):
    for k in range(n):
        ph = (t * 0.55 + k / n) % 1.0                          # each wisp rises, fades, restarts
        pts = []
        for i in range(16):
            u = i / 15; yy = y - ph * 90 - u * h * (0.6 + 0.4 * ph)
            xx = x + (k - (n - 1) / 2) * spread + math.sin(u * 5 + t * 3 + k * 2) * 22 * (0.4 + u)
            pts.append((xx, yy))
        p.line(pts, (0.45, 0.55, 0.75), 4.5, a * math.sin(math.pi * ph), j=0.5)


def steamer(p, cx, cy, t, lid_up=0.0, seed=0):
    rx, ry = 190, 52
    for lvl, dy in enumerate((70, 0)):                       # two stacked bamboo baskets
        y = cy + dy
        p.cr.set_source_rgba(0.93, 0.80, 0.52, 1); p.cr.rectangle(cx - rx, y - 40, 2 * rx, 80); p.cr.fill()
        p.line([(cx - rx, y - 40), (cx - rx, y + 40)], PEN, 4); p.line([(cx + rx, y - 40), (cx + rx, y + 40)], PEN, 4)
        p.circ(cx, y + 40, rx, ry, PEN, 4, a0=0, prog=0.5)
        for k in range(9):                                     # weave marks
            xx = cx - rx + 22 + k * 42; p.line([(xx, y - 22), (xx + 16, y + 22)], (0.55, 0.38, 0.15), 3)
    y = cy - 40
    p.circ(cx, y, rx, ry, PEN, 4, fill=(0.96, 0.86, 0.60, 1))
    if lid_up > 0.05:                                          # dumplings peek out
        for k, (dx, dy) in enumerate(((-90, 0), (0, -12), (90, 0), (-45, 18), (45, 18))):
            bx, by = cx + dx, y + dy + math.sin(t * 6 + k) * 1.5
            if k % 2 == 0:   # siu mai: yellow cup, orange dot
                p.circ(bx, by, 34, 26, PEN, 3.5, fill=(0.98, 0.84, 0.35, 1)); p.circ(bx, by - 10, 10, 7, RED, 3, fill=(0.98, 0.45, 0.2, 1))
            else:            # har gow: translucent with pink
                p.circ(bx, by, 32, 24, PEN, 3.5, fill=(0.99, 0.95, 0.92, 1)); p.line([(bx - 18, by - 4), (bx, by - 14), (bx + 18, by - 4)], HI_P, 3)
    ly = y - lid_up * 150; tilt = lid_up * 0.22
    p.cr.save(); p.cr.translate(cx + lid_up * 60, ly); p.cr.rotate(tilt)
    p.cr.set_source_rgba(0.93, 0.80, 0.52, 1); p.cr.rectangle(-rx, -30, 2 * rx, 30); p.cr.fill()
    p.circ(0, -30, rx, ry * 0.9, PEN, 4, fill=(0.95, 0.83, 0.55, 1))
    p.line([(-rx, -30), (-rx, 0)], PEN, 4); p.line([(rx, -30), (rx, 0)], PEN, 4); p.circ(0, 0, rx, ry * 0.9, PEN, 4, prog=0.5)
    for k in range(5): p.circ(0, -30, rx * (0.2 + k * 0.15), ry * 0.9 * (0.2 + k * 0.15), (0.55, 0.38, 0.15), 2.5)
    p.cr.restore()
    steam(p, cx, y - 30 - lid_up * 120, t, 3, 200 + 80 * lid_up, 80, 0.35 + 0.35 * lid_up)


def teacup(p, cx, cy, t):
    p.circ(cx, cy, 70, 20, PEN, 4, fill=(0.80, 0.55, 0.25, 1))
    p.line([(cx - 70, cy), (cx - 55, cy + 85), (cx + 55, cy + 85), (cx + 70, cy)], PEN, 4)
    p.line([(cx - 30, cy + 40), (cx + 30, cy + 40)], (0.2, 0.5, 0.4), 3)
    steam(p, cx, cy - 10, t * 1.2 + 0.3, 2, 140, 40, 0.5)


def bowl(p, cx, cy, r, fillc, t):
    p.circ(cx, cy, r, r * 0.28, PEN, 4.5, fill=fillc)
    pts = [(cx - r + 2 * r * k / 30, cy + math.sin(math.pi * k / 30) * r * 0.85) for k in range(31)]
    p.cr.set_source_rgba(1, 1, 1, 1); p.cr.move_to(*pts[0])
    for q in pts: p.cr.line_to(*q)
    p.cr.close_path(); p.cr.fill()
    p.line(pts, PEN, 4.5)
    p.line([(cx - r * 0.55, cy + r * 0.45), (cx + r * 0.55, cy + r * 0.45)], (0.2, 0.45, 0.75), 3.5)   # blue rim stripe
    p.line([(cx - r * 0.3, cy + r * 0.85), (cx + r * 0.3, cy + r * 0.85)], PEN, 4)


def noodles_lift(p, cx, cy, t):
    bowl(p, cx, cy, 230, (0.86, 0.62, 0.30, 1), t)
    for k in range(14):                                      # noodle tangle in the bowl
        x0 = cx - 180 + k * 26; p.line([(x0 + 30 * math.sin(i + k), cy - 30 + i * 9) for i in range(7)], (0.62, 0.38, 0.12), 4, j=1)
    lift = 0.5 + 0.5 * math.sin(t * 2.4)                       # chopsticks lift up and dip again
    top = cy - 120 - lift * 230; sx = cx + 40
    for k in range(9):                                       # strands hang from chopsticks into the bowl
        xx = sx - 40 + k * 10
        pts = [(xx + math.sin(u * 3 + k + t * 4) * 8 * u, top + (cy - 30 - top) * u) for u in [i / 12 for i in range(13)]]
        p.line(pts, (0.78, 0.50, 0.15), 5, j=0.8)
    p.line([(sx - 260, top - 160), (sx + 40, top + 8)], (0.45, 0.25, 0.10), 9, j=0.6)
    p.line([(sx - 240, top - 190), (sx + 60, top - 10)], (0.45, 0.25, 0.10), 9, j=0.6)
    for k in range(4): p.circ(cx - 120 + k * 70, cy - 40, 12, 7, (0.2, 0.55, 0.25), 3, fill=(0.4, 0.75, 0.35, 1))   # veg bits
    steam(p, cx - 90, cy - 70, t, 2, 160, 140, 0.4)


def congee(p, cx, cy, t):
    bowl(p, cx, cy, 150, (0.98, 0.96, 0.88, 1), t)
    for k in range(5):                                       # slow bubbles on the congee
        ph = (t * 0.7 + k * 0.23) % 1
        p.circ(cx - 90 + k * 45, cy - 4, 8 + 10 * ph, 4 + 4 * ph, (0.6, 0.55, 0.45), 2.5, a=1 - ph)
    for k in range(6): p.line([(cx - 60 + k * 22, cy - 10), (cx - 52 + k * 22, cy - 18)], (0.25, 0.6, 0.25), 4)     # spring onion
    steam(p, cx, cy - 30, t + 0.4, 3, 200, 45, 0.55)


def pan(p, cx, cy, t):
    rx, ry = 290, 120
    p.line([(cx + rx - 10, cy + 10), (cx + rx + 190, cy - 30)], (0.2, 0.2, 0.2), 22, j=0.5)
    p.circ(cx, cy, rx, ry, PEN, 6, fill=(0.30, 0.30, 0.32, 1))
    p.circ(cx, cy + 6, rx - 24, ry - 18, (0.55, 0.55, 0.58), 3, fill=(0.38, 0.36, 0.30, 1))
    for k in range(7):                                       # potstickers in a row, crisp golden bottoms
        bx = cx - 210 + k * 70; by = cy - 10 + (k % 2) * 30 + math.sin(t * 9 + k) * 1.2
        p.circ(bx, by + 10, 32, 14, (0.6, 0.35, 0.1), 2, fill=(0.85, 0.55, 0.18, 1))
        p.circ(bx, by - 4, 30, 22, PEN, 3.5, fill=(0.99, 0.95, 0.86, 1))
        for q in range(3): p.line([(bx - 16 + q * 14, by - 22), (bx - 12 + q * 14, by - 10)], PEN, 2.5)
    for k in range(26):                                      # sizzling oil: popping bubbles and jumping specks
        ph = (t * 2.2 + nz(k, 9) * 0.5 + 0.5) % 1
        ang = (nz(k, 4) * 0.5 + 0.5) * 2 * math.pi; rr = 0.3 + 0.6 * abs(nz(k, 6))
        bx = cx + math.cos(ang) * (rx - 40) * rr; by = cy + math.sin(ang) * (ry - 25) * rr
        if k % 3 == 0:
            hgt = math.sin(math.pi * ph) * (40 + 40 * abs(nz(k, 8)))
            p.cr.set_source_rgba(1.0, 0.85, 0.35, 0.9 * (1 - ph)); p.cr.arc(bx, by - hgt - 20, 4, 0, 6.3); p.cr.fill()
        else:
            p.circ(bx, by, 4 + 9 * ph, 3 + 5 * ph, (1.0, 0.92, 0.6), 2.5, a=1 - ph, j=0.3)
    for k in range(3):                                       # sizzle zigzags
        ph = (t * 3 + k * 0.33) % 1; x0 = cx - 250 + k * 230
        p.line([(x0 + i * 14, cy - ry - 30 - (i % 2) * 18 - ph * 30) for i in range(5)], RED, 3.5, a=1 - ph)
    steam(p, cx + 60, cy - 60, t, 3, 200, 110, 0.45)


# ---------------- margin doodles ----------------
def star(p, x, y, r, prog=1.0, col=INK):
    pts = [(x + (r if i % 2 == 0 else r * 0.45) * math.cos(-math.pi / 2 + i * math.pi / 5), y + (r if i % 2 == 0 else r * 0.45) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(11)]
    p.line(pts, col, 3.5, prog=prog)


def clock(p, x, y, t, t0):
    p.circ(x, y, 70, None, PEN, 4, prog=ease((t - t0) / 0.4), fill=(1, 1, 1, 0.9) if t > t0 else None)
    if t < t0: return
    u = ease((t - t0) / 1.0); hr = 2 * math.pi * (3 / 12) * u - math.pi / 2 + (1 - u) * 6.0; mn = -math.pi / 2 + (1 - u) * 20
    p.line([(x, y), (x + 38 * math.cos(hr), y + 38 * math.sin(hr))], PEN, 6)
    p.line([(x, y), (x + 55 * math.cos(mn), y + 55 * math.sin(mn))], PEN, 4)
    for k in range(12): a = k * math.pi / 6; p.line([(x + 58 * math.cos(a), y + 58 * math.sin(a)), (x + 66 * math.cos(a), y + 66 * math.sin(a))], PEN, 3)
    p.text('3 am!', x, y + 120, 54, RED, anchor='c', prog=ease((t - t0 - 0.5) / 0.4))
    m = ease((t - t0) / 0.5)                                    # crescent moon
    if m > 0: p.circ(x + 115, y - 70, 32, None, (0.35, 0.35, 0.6), 4, prog=m * 0.62, a0=1.9)


def owl(p, x, y, t, t0):
    u = ease((t - t0) / 0.6)
    if u <= 0: return
    p.circ(x, y, 70, 85, (0.45, 0.30, 0.15), 4.5, prog=u, fill=(0.93, 0.82, 0.62, u))
    if u < 0.9: return
    blink = 1.0 if (t * 1.3) % 2.2 > 0.12 else 0.12
    for s in (-1, 1):
        p.circ(x + s * 28, y - 22, 24, None, PEN, 3.5, fill=(1, 1, 1, 1)); p.circ(x + s * 28, y - 22, 9, 9 * blink, PEN, 3, fill=(0.1, 0.1, 0.15, 1))
        p.line([(x + s * 22, y - 72), (x + s * 50, y - 100), (x + s * 54, y - 66)], PEN, 4)
    p.line([(x - 10, y + 6), (x, y + 22), (x + 10, y + 6)], (0.85, 0.5, 0.1), 4)
    p.text('night owls', x, y + 140, 50, INK, anchor='c', rot=-0.05, prog=ease((t - t0 - 0.6) / 0.5))


# ---------------- the Octopus-style card (fixed in the corner, never scrolls) ----------------
def balance(t):
    v = 150
    for t0, a, b in TICKS:
        if t >= t0: v = b
    return v


def card(p, t):
    cr = p.cr; x, y, w, h = 694, 128, 320, 202
    shake = 0.0
    for t0, a, b in TICKS:
        if 0 <= t - t0 < 0.45: shake = math.sin((t - t0) * 60) * 8 * (1 - (t - t0) / 0.45)
    cr.save(); cr.translate(x + w / 2 + shake, y + h / 2); cr.rotate(-0.06)
    cr.set_source_rgba(0, 0, 0, 0.10); cr.rectangle(-w / 2 + 8, -h / 2 + 10, w, h); cr.fill()
    cr.set_source_rgb(0.99, 0.80, 0.30); cr.new_path(); r = 22
    cr.arc(-w / 2 + r, -h / 2 + r, r, math.pi, 1.5 * math.pi); cr.arc(w / 2 - r, -h / 2 + r, r, 1.5 * math.pi, 0)
    cr.arc(w / 2 - r, h / 2 - r, r, 0, 0.5 * math.pi); cr.arc(-w / 2 + r, h / 2 - r, r, 0.5 * math.pi, math.pi); cr.close_path(); cr.fill()
    p.line([(-w / 2 + 6, -h / 2 + 2), (w / 2 - 4, -h / 2 + 4), (w / 2 - 2, h / 2 - 4), (-w / 2 + 4, h / 2 - 2), (-w / 2 + 6, -h / 2 + 2)], PEN, 4)
    # a little drawn octopus mascot (own doodle, not a logo)
    ox, oy = -w / 2 + 62, -h / 2 + 70
    p.circ(ox, oy, 30, 26, PEN, 3.5, fill=(0.95, 0.45, 0.25, 1))
    for k in range(5):
        a0 = -0.9 + k * 0.45; p.line([(ox + 22 * math.sin(a0) * 1.2, oy + 18), (ox + 40 * math.sin(a0) * 1.4 + math.sin(t * 5 + k) * 6, oy + 48)], (0.95, 0.45, 0.25), 6, j=0.5)
    p.circ(ox - 10, oy - 4, 4, None, PEN, 3, fill=(0.1, 0.1, 0.1, 1)); p.circ(ox + 10, oy - 4, 4, None, PEN, 3, fill=(0.1, 0.1, 0.1, 1))
    p.text('my Octopus', -w / 2 + 112, -h / 2 + 58, 40, PEN)
    p.text('balance', -w / 2 + 112, -h / 2 + 96, 32, (0.35, 0.3, 0.2))
    v = balance(t); pop = 1.0
    for t0, a, b in TICKS:
        if 0 <= t - t0 < 0.4: pop = 1 + 0.25 * (1 - (t - t0) / 0.4)
    cr.save(); cr.translate(w / 2 - 26, h / 2 - 26); cr.scale(pop, pop)
    p.text(f'HK${v}', 0, 0, 74, RED if v < 30 else PEN, anchor='r'); cr.restore()
    cr.restore()
    for t0, a, b in TICKS:                                     # beep arcs + red deduction floating off the card
        u = t - t0
        if 0 <= u < 1.5:
            k = ease(u / 0.3) * (1 - ease((u - 0.9) / 0.6))
            for r in (40, 70, 100):
                cr.set_source_rgba(*RED, 0.8 * k); cr.set_line_width(4); cr.arc(x - 10, y + 40, r * (0.7 + 0.3 * ease(u / 0.4)), math.pi * 0.75, math.pi * 1.25); cr.stroke()
            p.text('beep!', x - 60, y - 10, 48, RED, a=k, anchor='r')
            p.text(f'-{a - b}', x - 40, y + h + 40 + 30 * ease(u / 1.2), 76, RED, a=k, anchor='r')
    if t >= 19.0:
        u = ease((t - 19.0) / 0.3); p.text('HK$23 left', x + w / 2, y + h + 150, 58, INK, a=u, anchor='c')
        p.hilite(x + 20, y + h + 132, x + w - 20, HI_G, u, 54)


# ---------------- scenes (each block drawn at page offset base - off) ----------------
def block0(p, t, oy):
    p.text('Cheap eats 101', 170, oy + 494, 70, INK, rot=-0.02)
    p.text('Lecture 1: near HKU', 170, oy + 558, 52, (0.3, 0.3, 0.45))
    star(p, 80, oy + 470, 26, ease(t / 0.6) * 0.6 + 0.4)
    # three meals preview
    for k, (cx, f) in enumerate(((300, 'b'), (575, 'n'), (850, 'd'))):
        bob = math.sin(t * 3 + k * 1.7) * 8; cy = oy + 860 + bob
        p.cr.save(); p.cr.translate(cx, cy); p.cr.scale(1.3, 1.3); p.cr.translate(-cx, -cy)
        if f == 'b':
            p.circ(cx, cy, 100, 30, PEN, 4, fill=(0.95, 0.83, 0.55, 1)); p.line([(cx - 100, cy), (cx - 100, cy + 60)], PEN, 4); p.line([(cx + 100, cy), (cx + 100, cy + 60)], PEN, 4)
            p.circ(cx, cy + 60, 100, 30, PEN, 4, prog=0.5); steam(p, cx, cy - 20, t + k, 2, 130, 50, 0.5)
        elif f == 'n':
            bowl(p, cx, cy, 110, (0.86, 0.62, 0.30, 1), t); steam(p, cx, cy - 20, t + k, 2, 130, 50, 0.5)
        else:
            for q in range(3): p.circ(cx - 60 + q * 60, cy + 20, 34, 24, PEN, 3.5, fill=(0.99, 0.95, 0.86, 1))
            steam(p, cx, cy - 10, t + k, 2, 120, 50, 0.5)
        p.cr.restore(); p.text(str(k + 1), cx, oy + 1050, 64, RED, anchor='c')
    tw = p.text('3 meals < HK$130', 540, oy + 1140, 84, PEN, anchor='c')
    p.hilite(540 - tw / 2 - 10, oy + 1116, 540 + tw / 2 + 10, HI_Y, ease((t - 2.35) / 0.4), 70)
    for k in range(3): p.line([(160 + k * 22, oy + 1200), (176 + k * 22, oy + 1180)], INK, 3)   # margin scribbles


def block1(p, t, oy):
    lid = ease((t - 4.45) / 0.6) - 0.55 * ease((t - 9.3) / 0.5)
    steamer(p, 540, oy + 900, t, max(0.0, lid))
    teacup(p, 870, oy + 1100, t)
    clock(p, 250, oy + 560, t, 6.45)
    owl(p, 860, oy + 600, t, 8.1)
    tw = p.text('Sun Hing  dim sum  $24+', 540, oy + 1220, 66, PEN, anchor='c')
    p.hilite(540 - tw / 2, oy + 1198, 540 + tw / 2, HI_P, ease((t - 5.4) / 0.5), 56)
    star(p, 90, oy + 1196, 22, ease((t - 5.6) / 0.4))


def block2(p, t, oy):
    noodles_lift(p, 430, oy + 920, t)
    congee(p, 840, oy + 990, t)
    p.text('fried noodles', 230, oy + 620, 54, INK, rot=-0.03, prog=ease((t - 12.3) / 0.5))
    p.line([(330, oy + 640), (370, oy + 720)], INK, 3.5, prog=ease((t - 12.6) / 0.3))
    p.text('or congee', 760, oy + 830, 54, INK, rot=0.03, prog=ease((t - 13.3) / 0.4))
    tw = p.text("Ho Ho  Belcher's St  ~$50", 560, oy + 1200, 64, PEN, anchor='c')
    p.hilite(560 - tw / 2, oy + 1178, 560 + tw / 2, HI_Y, ease((t - 14.4) / 0.5), 56)


def block3(p, t, oy):
    pan(p, 520, oy + 900, t)
    bowl(p, 850, oy + 1090, 95, (0.86, 0.62, 0.30, 1), t)
    p.text('sizzle sizzle', 220, oy + 700, 56, RED, rot=-0.06, prog=ease((t - 15.8) / 0.5))
    tw = p.text('Ba Fang  dumplings  ~$45', 520, oy + 1210, 64, PEN, anchor='c')
    p.hilite(520 - tw / 2, oy + 1188, 520 + tw / 2, HI_G, ease((t - 18.45) / 0.45), 56)


BLOCKS = [block0, block1, block2, block3]
PAGE = 1480                                                    # page distance between note blocks


def scroll(t):
    s = 0.0
    for t0, k in SCROLL: s += ease((t - t0) / 0.42)
    return s


def frame(f, out):
    t = f / FPS; S = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(S); p = Pen(cr, f)
    s = scroll(t); off = s * PAGE
    paper(cr, off)
    for i, b in enumerate(BLOCKS):
        oy = i * PAGE - off
        if -PAGE < oy < H: b(p, t, oy)
    card(p, t)
    S.write_to_png(f'{out}/{f:04d}.png')


def job(a): frame(*a)


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    fs = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(N)
    with Pool(4) as P: P.map(job, [(f, out) for f in fs], chunksize=8)
