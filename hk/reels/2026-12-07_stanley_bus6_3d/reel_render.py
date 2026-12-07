#!/usr/bin/env python3
"""HK Unlocked 2026-12-07 EXTRA: Stanley by Citybus 6. Look '3d_mini': a 3D miniature diorama drawn in code (cairo
shading, soft shadows, sphere trees, tilt-shift blur via opencv). No map data, no photos, no AI imagery.
  coast      frame 0: the red double-decker big, already moving along the coast road above a teal sea; headline over it
  board      the one directions beat: an isometric Central diorama (Hong Kong station Exit B1 -> Exchange Square bus 6 bay)
  frontseat  NEW: the view from the top-deck front seat as the road bends past Repulse Bay beach
  meter      taxi meter ticking HK$29 -> HK$137.5 (TD fare table, 13.9 km) beside the fixed HK$11.4 bus fare
  arrive     the bus pulls in at the Stanley Village stop (market awnings behind), 'the catch: about 1 hour' card
  summary    ending object: a 3D bus-stop sign carrying route 6, fare, boarding exit, ride time, taxi estimate
usage: python3 reel_render.py <reel_dir> [stills t1,t2,...]"""
import os, sys, math
D = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(__file__))
for cand in (os.path.join(D, '..', '..', '_template_v6'), os.path.join(D, '..', '_template_v6'), '/tmp/oddloop-studio/hk/_template_v6'):
    if os.path.exists(os.path.join(cand, 'build.py')): sys.path.insert(0, os.path.abspath(cand)); break
import build as B
import cairo
import numpy as np
import cv2
from PIL import Image, ImageDraw

C = B.C; ease = B.ease; rgb = B.rgb; back = B.back
W, H = 1080, 1920
P = dict(sea=(31, 138, 154), sea_d=(19, 111, 128), sea_l=(96, 190, 196), sky=(191, 227, 242), sky_d=(140, 200, 228),
         hill=(94, 158, 82), hill_d=(63, 122, 60), hill_l=(140, 190, 104), red=(215, 38, 46), red_d=(150, 20, 28),
         red_l=(238, 82, 84), road=(110, 116, 122), road_l=(140, 146, 150), ink=(14, 33, 46), glass=(36, 58, 72),
         sand=(226, 206, 160), white=(255, 255, 255), teal_card=(14, 79, 92), rock=(128, 120, 108), steel=(170, 178, 184))


def clamp01(u): return max(0.0, min(1.0, u))


# ---------------------------------------------------------------- post: tilt-shift blur (the miniature look)
def tiltshift(fr, y0, y1, strength=1.0, ramp=260, sig=3.2):
    s = fr.surf; s.flush()
    a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    small = cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    big = cv2.resize(cv2.GaussianBlur(small, (0, 0), sig), (W, H), interpolation=cv2.INTER_LINEAR)
    yy = np.arange(H, dtype=np.float32)
    m = np.clip(np.maximum(y0 - yy, yy - y1) / ramp, 0, 1) * strength
    rows = np.nonzero(m > 0.01)[0]
    if len(rows):
        mm = m[rows][:, None, None]
        a[rows] = (a[rows] * (1 - mm) + big[rows] * mm).astype(np.uint8)
    s.mark_dirty()


def blur_all(fr, sig=6.0):
    s = fr.surf; s.flush()
    a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    small = cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    a[:] = cv2.resize(cv2.GaussianBlur(small, (0, 0), sig), (W, H), interpolation=cv2.INTER_LINEAR)
    s.mark_dirty()


# ---------------------------------------------------------------- drawing helpers
def lin(cr, x0, y0, x1, y1, stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for o, c, *a in stops: g.add_color_stop_rgba(o, *rgb(c, a[0] if a else 1.0))
    cr.set_source(g)


def poly(cr, pts):
    cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    cr.close_path()


def sky(cr, y1, t):
    lin(cr, 0, 0, W, y1, [(0, P['sky_d']), (0.55, P['sky']), (1, (232, 246, 250))]); cr.rectangle(0, 0, W, y1); cr.fill()
    g = cairo.RadialGradient(900, 150, 10, 900, 150, 420); g.add_color_stop_rgba(0, 1, 1, 0.96, 0.85); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    cr.set_source(g); cr.rectangle(0, 0, W, y1); cr.fill()
    for i, (cx, cy, s) in enumerate(((180, 120, 1.0), (620, 70, 0.8), (980, 260, 0.9), (420, 300, 0.7))):
        cloud(cr, (cx + t * 9 * (1 + i * 0.3)) % (W + 400) - 200, cy, s)


def cloud(cr, x, y, s):
    for dx, dy, r in ((0, 0, 46), (50, -22, 56), (105, 0, 44), (55, 14, 48)):
        cr.set_source_rgba(0.72, 0.84, 0.92, 0.7); cr.arc(x + dx * s, y + (dy + 10) * s, r * s, 0, 2 * math.pi); cr.fill()
    for dx, dy, r in ((0, 0, 46), (50, -22, 56), (105, 0, 44), (55, 14, 48)):
        cr.set_source_rgba(1, 1, 1, 0.95); cr.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi); cr.fill()


def sea(cr, y0, y1, t, drift=30):
    lin(cr, 0, y0, W * 0.6, y1, [(0, P['sea_l']), (0.4, P['sea']), (1, P['sea_d'])]); cr.rectangle(0, y0, W, y1 - y0); cr.fill()
    g = cairo.LinearGradient(0, 0, W, 0); g.add_color_stop_rgba(0, 1, 1, 1, 0.20); g.add_color_stop_rgba(0.5, 1, 1, 1, 0.0); g.add_color_stop_rgba(1, 0, 0.1, 0.15, 0.22)
    cr.set_source(g); cr.rectangle(0, y0, W, y1 - y0); cr.fill()      # side light across the water (no flat rows)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    rows = int((y1 - y0) / 34)
    for r in range(rows):
        yy = y0 + 14 + r * 34; f = (yy - y0) / max(1, y1 - y0); L = 18 + 40 * f
        cr.set_line_width(2 + 3 * f); cr.set_source_rgba(1, 1, 1, 0.25 + 0.25 * f)
        for k in range(7):
            xx = (k * 173 + r * 97 + t * drift * (0.5 + f)) % (W + 120) - 60
            cr.move_to(xx, yy); cr.curve_to(xx + L * 0.3, yy - 4, xx + L * 0.7, yy - 4, xx + L, yy); cr.stroke()


def tree(cr, x, y, r, col=None, sh=True):
    col = col or P['hill']
    if sh:
        cr.save(); cr.translate(x + r * 0.35, y + r * 0.85); cr.scale(1, 0.38); cr.set_source_rgba(0, 0, 0, 0.22); cr.arc(0, 0, r, 0, 2 * math.pi); cr.fill(); cr.restore()
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r * 1.05)
    hi = tuple(min(255, int(c * 1.35)) for c in col); lo = tuple(int(c * 0.62) for c in col)
    g.add_color_stop_rgba(0, *rgb(hi)); g.add_color_stop_rgba(0.6, *rgb(col)); g.add_color_stop_rgba(1, *rgb(lo))
    cr.set_source(g); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill()


def hill(cr, pts, base, c_top, c_bot, trees=(), seed=0):
    lin(cr, 0, min(p[1] for p in pts), W * 0.3, base, [(0, c_top), (1, c_bot)])
    poly(cr, pts + [(pts[-1][0], base), (pts[0][0], base)]); cr.fill()
    rng = np.random.default_rng(seed)
    for (x, y, r) in trees: tree(cr, x, y, r, tuple(int(c * rng.uniform(0.85, 1.1)) for c in c_top))


def bus(cr, x, y, L, Hh, t, moving=True, dep=(0.17, -0.09), display=True):
    """3/4 view double-decker: side face (facing us), front face on the right, roof seen from above. Generic red bus,
    our own shape; no operator logo or livery."""
    dx, dy = L * dep[0], L * dep[1]
    bob = 1.6 * math.sin(t * 13) if moving else 0
    y = y + bob
    # soft ground shadow
    cr.save(); cr.translate(x + L * 0.55 + dx * 0.5, y + 8 + dy * 0.4); cr.scale(1, 0.16)
    g = cairo.RadialGradient(0, 0, 10, 0, 0, L * 0.68); g.add_color_stop_rgba(0, 0, 0, 0, 0.45); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.set_source(g); cr.arc(0, 0, L * 0.68, 0, 2 * math.pi); cr.fill(); cr.restore()
    top = y - Hh
    # front face
    lin(cr, x + L, top, x + L + dx, y, [(0, P['red_d']), (1, (120, 14, 22))])
    poly(cr, [(x + L, y), (x + L + dx, y + dy), (x + L + dx, top + dy), (x + L, top)]); cr.fill()
    # roof
    lin(cr, x, top + dy, x + L, top, [(0, (246, 246, 244)), (1, (214, 216, 216))])
    poly(cr, [(x, top), (x + L, top), (x + L + dx, top + dy), (x + dx, top + dy)]); cr.fill()
    # side face
    lin(cr, x, top, x, y, [(0, P['red_l']), (0.35, P['red']), (1, P['red_d'])])
    B.rrect(cr, x, top, L, Hh, 14); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.35); cr.rectangle(x + 10, top + 6, L - 20, 4); cr.fill()
    # windows: upper deck band, lower deck band (with door near the front)
    for (a, b) in ((0.10, 0.40), (0.52, 0.78)):
        wy0, wy1 = top + Hh * a, top + Hh * b
        n = 6
        for k in range(n):
            wx0 = x + 18 + k * (L - 36) / n + 5; wx1 = x + 18 + (k + 1) * (L - 36) / n - 5
            if b > 0.5 and k == n - 1: continue
            lin(cr, wx0, wy0, wx1, wy1, [(0, (70, 104, 122)), (0.5, P['glass']), (1, (24, 38, 48))])
            B.rrect(cr, wx0, wy0, wx1 - wx0, wy1 - wy0, 6); cr.fill()
            cr.set_source_rgba(1, 1, 1, 0.22); poly(cr, [(wx0 + 6, wy0 + 4), (wx0 + 26, wy0 + 4), (wx0 + 6, wy1 - 8)]); cr.fill()
    # door
    dx0 = x + 18 + (L - 36) * 5 / 6 + 6
    cr.set_source_rgba(*rgb((30, 46, 58))); B.rrect(cr, dx0, top + Hh * 0.50, (L - 36) / 6 - 10, Hh * 0.43, 5); cr.fill()
    cr.set_source_rgba(*rgb(P['steel'])); cr.rectangle(dx0 + ((L - 36) / 6 - 10) / 2 - 1.5, top + Hh * 0.52, 3, Hh * 0.39); cr.fill()
    # white skirt stripe
    cr.set_source_rgba(1, 1, 1, 0.9); cr.rectangle(x + 8, top + Hh * 0.455, L - 16, Hh * 0.03); cr.fill()
    # route number on the side
    cr.set_source_rgba(0.05, 0.05, 0.06, 1); B.rrect(cr, x + 24, top + Hh * 0.82, 62, 36, 6); cr.fill()
    # front windows + display
    def fq(u0, v0, u1, v1):   # quad on the front face, u along depth, v down
        return [(x + L + dx * u0, top + dy * u0 + Hh * v0), (x + L + dx * u1, top + dy * u1 + Hh * v0),
                (x + L + dx * u1, top + dy * u1 + Hh * v1), (x + L + dx * u0, top + dy * u0 + Hh * v1)]
    cr.set_source_rgba(0.04, 0.04, 0.05, 1); poly(cr, fq(0.1, 0.03, 0.9, 0.1)); cr.fill()
    if display:
        cr.set_source_rgba(1.0, 0.62, 0.18, 1)
        for k in range(5):
            u = 0.18 + k * 0.15; poly(cr, fq(u, 0.045, u + 0.09, 0.085)); cr.fill()
    for v0, v1 in ((0.12, 0.40), (0.50, 0.76)):
        lin(cr, x + L, top, x + L + dx, top, [(0, (60, 92, 110)), (1, (20, 32, 42))]); poly(cr, fq(0.06, v0, 0.94, v1)); cr.fill()
    cr.set_source_rgba(1, 0.97, 0.85, 1)
    for u in (0.18, 0.82):
        p = fq(u - 0.06, 0.86, u + 0.06, 0.92); poly(cr, p); cr.fill()
    # wheels
    for wx in (x + L * 0.16, x + L * 0.76):
        cr.set_source_rgba(0.07, 0.07, 0.08, 1); cr.arc(wx, y - 4, Hh * 0.12, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(*rgb(P['steel'])); cr.arc(wx, y - 4, Hh * 0.055, 0, 2 * math.pi); cr.fill()
        a = t * 14 if moving else 0
        cr.set_source_rgba(0.3, 0.3, 0.32, 1); cr.set_line_width(3)
        cr.move_to(wx + math.cos(a) * Hh * 0.05, y - 4 + math.sin(a) * Hh * 0.05); cr.line_to(wx - math.cos(a) * Hh * 0.05, y - 4 - math.sin(a) * Hh * 0.05); cr.stroke()
    return dict(side_num=(x + 55, top + Hh * 0.82 + 18), front=(x + L + dx * 0.5, top + dy * 0.5))


def num_sprite(s, size, col=(255, 160, 46)):
    return B.fit_img(s, 'black', size, col, 400)


def railing(cr, y, x_off, col=(240, 242, 240)):
    cr.set_source_rgba(*rgb(col)); cr.rectangle(0, y - 22, W, 7); cr.fill(); cr.rectangle(0, y - 6, W, 5); cr.fill()
    for k in range(-1, 14):
        xx = (k * 90 - x_off) % (W + 90) - 45
        cr.set_source_rgba(*rgb(col)); cr.rectangle(xx, y - 30, 8, 34); cr.fill()
        cr.set_source_rgba(0, 0, 0, 0.18); cr.rectangle(xx + 8, y - 28, 4, 32); cr.fill()


def road_band(cr, y0, y1, x_off, dash=True):
    lin(cr, 0, y0, 0, y1, [(0, P['road_l']), (1, P['road'])]); cr.rectangle(0, y0, W, y1 - y0); cr.fill()
    rng = np.random.default_rng(3)                # asphalt speckle (texture, keeps rows from being flat)
    for k in range(160):
        xx = (rng.uniform(0, W + 200) - x_off) % (W + 200) - 100; yy = rng.uniform(y0 + 4, y1 - 4)
        cr.set_source_rgba(0, 0, 0, 0.12); cr.arc(xx, yy, rng.uniform(1.5, 3.5), 0, 2 * math.pi); cr.fill()
    if dash:
        cr.set_source_rgba(1, 1, 1, 0.9); ym = (y0 + y1) / 2 + 12
        for k in range(-1, 10):
            xx = (k * 160 - x_off) % (W + 160) - 80; cr.rectangle(xx, ym, 80, 8); cr.fill()
    cr.set_source_rgba(0, 0, 0, 0.25); cr.rectangle(0, y1, W, 8); cr.fill()


def fg_slope(cr, y0, x_off, seed=5):
    lin(cr, 0, y0, W * 0.4, H, [(0, P['hill']), (1, P['hill_d'])]); cr.rectangle(0, y0, W, H - y0); cr.fill()
    rng = np.random.default_rng(seed)
    items = [(rng.uniform(0, W + 300), rng.uniform(y0 + 40, H + 40), rng.uniform(40, 95)) for _ in range(26)]
    for x, y, r in sorted(items, key=lambda v: v[1]):
        xx = (x - x_off * (0.8 + (y - y0) / 900)) % (W + 300) - 150
        if rng.uniform() < 0.25:
            cr.set_source_rgba(*rgb(P['rock'])); cr.arc(xx, y, r * 0.6, math.pi, 2 * math.pi); cr.fill()
        else: tree(cr, xx, y, r, P['hill_l'] if rng.uniform() < 0.5 else P['hill'])


# ---------------------------------------------------------------- headline: white type straight over the moving scene
def headline_sprite(hd):
    key = ('hd3d', hd['en'], hd['zh'])
    if key in B._sc: return B._sc[key]
    rows = [(ln, 'black', hd.get('size_en', 90)) for ln in hd['en'].split('\n')] + [(hd['zh'], 'zh', hd.get('size_zh', 70))]
    ims = []
    for s, kind, size in rows:
        f = B.font(kind, size); import re
        segs = [(p.strip('{}'), p.startswith('{')) for p in re.split(r'(\{[^}]*\})', s) if p]
        wds = [f.getlength(p) for p, _ in segs]; pad = int(size * 0.22)
        asc, desc = f.getmetrics(); tw = int(sum(wds)) + 2 * pad + 20; th = asc + desc + 2 * pad
        im = Image.new('RGBA', (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = pad + 10
        for (p, on), w in zip(segs, wds):
            if on: d.rounded_rectangle((x - pad * 0.6, pad + asc * 0.08, x + w + pad * 0.6, pad + asc + desc * 0.6), radius=int(size * 0.18), fill=P['red'] + (255,))
            d.text((x + 3, pad + 5), p, font=f, fill=(0, 0, 0, 110), stroke_width=int(size * 0.09), stroke_fill=(0, 0, 0, 110))
            d.text((x, pad), p, font=f, fill=(255, 255, 255, 255), stroke_width=int(size * 0.08), stroke_fill=P['ink'] + (255,)); x += w
        bb = im.getbbox(); ims.append(im.crop(bb))
    gap = 8; w = max(i.width for i in ims); h = sum(i.height for i in ims) + gap * (len(ims) - 1)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); y = 0
    for i in ims: out.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height + gap
    if out.width > 830: out = out.resize((830, int(out.height * 830 / out.width)), Image.LANCZOS)
    B._sc[key] = out; return out


def headline(self, fr, t):
    hd = self.job['headline']; t1 = self.T(hd.get('until', 2.5))
    al = 1.0 if t < t1 else 1 - ease((t - t1) / 0.3)
    if al <= 0: return
    im = headline_sprite(hd)
    fr.put(im, 485, 300 - (1 - al) * 30, al, anchor='mt', tag='headline')


# ---------------------------------------------------------------- scenes
def coast_bg(cr, t, speed=1.0):
    off = t * 260 * speed
    sky(cr, 640, t)
    # far headland across the bay
    hill(cr, [(0, 560), (120, 500), (260, 470), (420, 520), (560, 540), (700, 500), (860, 455), (1000, 490), (1080, 520)], 680,
         (122, 170, 130), (96, 146, 110), trees=[(140 + k * 110, 520 + (k % 3) * 18, 20) for k in range(9)], seed=2)
    sea(cr, 600, 1170, t)
    # little boats on the bay
    for i, (bx, by, s) in enumerate(((260, 720, 1.0), (760, 660, 0.7), (520, 880, 1.3))):
        xx = (bx + t * 14 * (i + 1)) % (W + 100) - 50
        cr.set_source_rgba(1, 1, 1, 0.95); poly(cr, [(xx - 22 * s, by), (xx + 22 * s, by), (xx + 15 * s, by + 9 * s), (xx - 15 * s, by + 9 * s)]); cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.7); poly(cr, [(xx, by - 34 * s), (xx, by - 3), (xx + 20 * s, by - 3)]); cr.fill()
    railing(cr, 1180, off * 0.95)
    road_band(cr, 1180, 1300, off)
    fg_slope(cr, 1300, off * 1.15)


def scene_coast(self, fr, t, sc):
    cr = fr.cr; u = t - sc['t0']
    coast_bg(cr, t)
    bx = 110 + 26 * u                                   # moving from frame 0 (scenery scrolls faster: the bus is driving)
    bus(cr, bx, 1272, 660, 380, t)
    tiltshift(fr, 760, 1250, 1.0)
    fr.put(B.fit_img('6', 'black', 44, (255, 160, 46), 80), bx + 55, 1272 - 380 * 0.18 + 18, 1.0, anchor='mm', essential=False, tag='bus_no')
    if t >= self.job.get('proof_at', 1.2):
        q = back(clamp01((t - self.job['proof_at']) / 0.35))
        im = B.card_img([('Bus HK$11.4', 'black', 58, P['white']), ('巴士車費 · ride about 1 hour', 'zh', 34, P['white'])], width=380, pad=(22, 12), radius=24, gap=2, bg=P['red'], align='left')
        sc_ = min(1.0, 0.9 + 0.1 * q)
        fr.put(im, 72 - 24 * sc_, 640 + 24 * (1 - q), min(1.0, q * 1.5), anchor='lt', tag='price_pin', scale=sc_)   # inner edge stays >= x 70 while scaling
    if t >= 2.0:
        q = back(clamp01((t - 2.0) / 0.35))
        im = B.card_img([('Taxi ≈ HK$140', 'black', 58, P['white']), ('的士 · fare is an estimate', 'zh', 34, P['white'])], width=380, pad=(22, 12), radius=24, gap=2, bg=P['teal_card'], align='left')
        fr.put(im, 900 + 20, 640 + 24 * (1 - q), min(1.0, q * 1.5), anchor='rt', tag='taxi_chip', scale=min(1.0, 0.9 + 0.1 * q))


# ---- isometric helpers for the Central diorama
class Iso:
    def __init__(self, cx, cy, s): self.cx, self.cy, self.s = cx, cy, s
    def __call__(self, X, Y, Z=0):
        return (self.cx + (X - Y) * 0.866 * self.s, self.cy + (X + Y) * 0.5 * self.s - Z * self.s)


def iso_box(cr, P_, x0, y0, x1, y1, z0, z1, col, roof=None):
    top = [P_(x0, y0, z1), P_(x1, y0, z1), P_(x1, y1, z1), P_(x0, y1, z1)]
    right = [P_(x1, y0, z1), P_(x1, y1, z1), P_(x1, y1, z0), P_(x1, y0, z0)]
    left = [P_(x0, y1, z1), P_(x1, y1, z1), P_(x1, y1, z0), P_(x0, y1, z0)]
    cr.set_source_rgba(*rgb(tuple(int(c * 0.72) for c in col))); poly(cr, right); cr.fill()
    cr.set_source_rgba(*rgb(tuple(int(c * 0.86) for c in col))); poly(cr, left); cr.fill()
    cr.set_source_rgba(*rgb(roof or tuple(min(255, int(c * 1.08)) for c in col))); poly(cr, top); cr.fill()


def tower(cr, P_, x0, y0, x1, y1, h, col, t):
    iso_box(cr, P_, x0, y0, x1, y1, 0, h, col, roof=(224, 230, 232))
    # window bands on both visible faces
    for z in range(int(18), int(h - 10), 22):
        a = [P_(x1, y0 + 4, z + 10), P_(x1, y1 - 4, z + 10), P_(x1, y1 - 4, z), P_(x1, y0 + 4, z)]
        b = [P_(x0 + 4, y1, z + 10), P_(x1 - 4, y1, z + 10), P_(x1 - 4, y1, z), P_(x0 + 4, y1, z)]
        cr.set_source_rgba(0.16, 0.3, 0.38, 0.75); poly(cr, a); cr.fill()
        cr.set_source_rgba(0.42, 0.64, 0.74, 0.8); poly(cr, b); cr.fill()


def mini_bus(cr, P_, x, y, L=70, wdt=26, h=34, col=None, hi=False):
    col = col or P['red']
    iso_box(cr, P_, x, y, x + L, y + wdt, 2, h, col, roof=(240, 240, 238))
    for z in (12, 24):
        a = [P_(x + 4, y + wdt, z + 7), P_(x + L - 4, y + wdt, z + 7), P_(x + L - 4, y + wdt, z), P_(x + 4, y + wdt, z)]
        cr.set_source_rgba(*rgb(P['glass'])); poly(cr, a); cr.fill()


def scene_board(self, fr, t, sc):
    cr = fr.cr; u = t - sc['t0']; span = max(1.0, sc['t1'] - sc['t0'])
    # harbour water all around the floating table (texture: ripples)
    sea(cr, 0, H, t, drift=12)
    e_ = ease((u - 0.6) / (span - 1.2)); s = 1.22 + 0.18 * e_
    fx, fy = 330 + (470 - 330) * e_, 430 + (530 - 430) * e_          # focus: Exit B1 first, then the bus 6 bay
    P0 = Iso(0, 0, s); q0 = P0(fx, fy); P_ = Iso(485 - q0[0] + 12 * math.sin(u * 0.5), 1000 - q0[1], s)
    # slab (the miniature table): thick sides
    iso_box(cr, P_, 0, 0, 720, 720, -60, 0, (120, 128, 120), roof=(176, 184, 170))
    # harbour inlet on the slab (north edge), promenade, Connaught Road
    cr.set_source_rgba(*rgb(P['sea'])); poly(cr, [P_(0, 0), P_(720, 0), P_(720, 150), P_(0, 150)]); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.35); cr.set_line_width(3)
    for k in range(6):
        a = P_(40 + k * 110 + (u * 20) % 110, 60 + (k % 2) * 40); cr.move_to(a[0] - 16, a[1]); cr.line_to(a[0] + 16, a[1]); cr.stroke()
    cr.set_source_rgba(*rgb((150, 150, 146))); poly(cr, [P_(0, 190), P_(720, 190), P_(720, 236), P_(0, 236)]); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.8)
    for k in range(10): a = P_(20 + k * 72, 212); b = P_(52 + k * 72, 212); cr.set_line_width(3); cr.move_to(*a); cr.line_to(*b); cr.stroke()
    # bus terminus ground under Exchange Square
    cr.set_source_rgba(*rgb((128, 134, 138))); poly(cr, [P_(380, 420), P_(700, 420), P_(700, 690), P_(380, 690)]); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.7)
    for k in range(5): a = P_(380, 460 + k * 50); b = P_(700, 460 + k * 50); cr.set_line_width(2.5); cr.move_to(*a); cr.line_to(*b); cr.stroke()
    # walking route Exit B1 -> bus 6 bay
    path = [(330, 420), (360, 470), (420, 520), (470, 545)]
    pr = clamp01((u - 0.3) / 2.6)
    pts = [P_(*p, 2) for p in path]
    sub = B.sub_path(pts, pr) if pr > 0 else []
    if len(sub) > 1: B.stroke_path(cr, sub, 12, P['red'], dash=[16, 12], offset=-u * 30)
    # trees
    for (X, Y) in ((40, 270), (90, 300), (40, 640), (110, 680), (240, 660), (320, 690), (650, 260), (690, 300)):
        a = P_(X, Y, 14); tree(cr, a[0], a[1], 22 * s)
    # buildings, painter order (far to near)
    tower(cr, P_, 70, 250, 300, 400, 90, (186, 196, 206), t)                    # Hong Kong station block
    iso_box(cr, P_, 310, 398, 350, 430, 0, 34, (40, 82, 140), roof=(60, 110, 170))   # Exit B1 kiosk
    tower(cr, P_, 410, 250, 530, 360, 300, (150, 168, 180), t)                   # Exchange Square towers
    tower(cr, P_, 560, 260, 680, 380, 260, (160, 176, 186), t)
    for k, (bxx, byy) in enumerate(((560, 455), (560, 505), (560, 605), (420, 605))):
        mini_bus(cr, P_, bxx, byy)
    hb = (440 + 16 * min(1.0, u / 3), 545)                                         # bus 6, gently creeping in its bay
    ring = 0.5 + 0.5 * math.sin(u * 5)
    c_ = P_(hb[0] + 35, hb[1] + 13, 4); cr.save(); cr.translate(*c_); cr.scale(1, 0.55)
    cr.set_source_rgba(1, 1, 1, 0.35 + 0.35 * ring); cr.set_line_width(6); cr.arc(0, 0, 70 + 10 * ring, 0, 2 * math.pi); cr.stroke(); cr.restore()
    mini_bus(cr, P_, hb[0], hb[1], L=84, wdt=30, h=40)
    # walker
    if pr > 0:
        p, _ = B.point_at(pts, pr); cr.set_source_rgba(*rgb(P['ink'])); cr.arc(p[0], p[1] - 26, 12, 0, 2 * math.pi); cr.fill()
        B.rrect(cr, p[0] - 10, p[1] - 14, 20, 28, 8); cr.fill()
    tiltshift(fr, 640, 1330, 1.0, ramp=320)
    # labels on the diorama
    a = P_(185, 325, 100); fr.put(B.card_img([('Hong Kong station', 'xb', 36, P['ink']), ('香港站', 'zh', 32, P['teal_card'])], pad=(18, 8), radius=18, gap=0, shadow=True), a[0], a[1] - 10, min(ease(u / 0.4), ease((sc['t0'] + 2.0 - t) / 0.3)), anchor='mb', tag='dio_hok', clamp=True)
    a = P_(330, 414, 36); fr.put(B.card_img([('Exit B1', 'black', 46, P['white'])], pad=(18, 6), radius=16, gap=0, bg=(40, 82, 140)), a[0], a[1] - 8, ease((u - 0.3) / 0.3), anchor='mb', tag='dio_b1')
    a = P_(560, 500, 10)
    fr.put(B.card_img([('Bus 6 · Exchange Square', 'xb', 36, P['white']), ('城巴6號 · 交易廣場總站', 'zh', 32, P['white'])], pad=(18, 8), radius=18, gap=0, bg=P['red']),
           min(880, a[0] + 60), a[1] + 120, ease((u - 1.6) / 0.4), anchor='rt', tag='dio_bus6', clamp=True)
    # one pill at a time
    L2, L3 = sc['t0'], sc['t1']; mid = L2 + 2.2
    if t < mid: lb = ('1  Hong Kong stn Exit B1', '① 香港站B1出口')
    else: lb = ('2  Exchange Square bus 6', '② 交易廣場巴士總站 6號')
    al = min(ease((t - (L2 if t < mid else mid)) / 0.25), ease(((mid if t < mid else L3) - t) / 0.2))
    im = B.card_img([(lb[0], 'black', 50, P['ink']), (lb[1], 'zh', 42, P['teal_card'])], pad=(28, 12), radius=24, gap=0, accent=P['red'])
    fr.put(im, 70 - 24, 270 - 24, al, anchor='lt', tag='label:' + lb[0])


def scene_frontseat(self, fr, t, sc):
    cr = fr.cr; u = t - sc['t0']
    # outside view
    sky(cr, 700, t)
    sh = -40 * u
    hill(cr, [(-100 + sh, 700), (40 + sh, 520), (220 + sh, 430), (400 + sh, 540), (520 + sh, 650)], 900, P['hill_l'], P['hill'],
         trees=[(60 + sh + k * 70, 560 + (k % 3) * 30, 26) for k in range(6)], seed=4)
    hill(cr, [(700 + sh * 0.4, 660), (860 + sh * 0.4, 560), (1080, 590), (1200, 640)], 760, (120, 168, 128), (96, 146, 110), seed=6)
    sea(cr, 650, 1000, t, drift=20)
    # Repulse Bay beach crescent
    cr.set_source_rgba(*rgb(P['sand'])); cr.move_to(380 + sh * 0.5, 760); cr.curve_to(560 + sh * 0.5, 820, 820, 830, 1100, 760); cr.line_to(1100, 800)
    cr.curve_to(820, 880, 560 + sh * 0.5, 870, 380 + sh * 0.5, 790); cr.close_path(); cr.fill()
    for k in range(6): tree(cr, 420 + k * 120 + sh * 0.5, 880 + (k % 2) * 16, 34, P['hill'])
    lin(cr, 0, 940, W * 0.5, 1260, [(0, P['hill']), (1, P['hill_d'])]); cr.rectangle(0, 930, W, 330); cr.fill()
    for k in range(9): tree(cr, (60 + k * 125 + sh * 1.6) % (W + 120) - 60, 1010 + (k % 3) * 60, 30 + (k % 3) * 12, P['hill_l'])
    # the road ahead, bending right (perspective)
    bend = 120 * math.sin(0.6 + u * 0.7)
    cr.set_source_rgba(*rgb(P['road'])); cr.move_to(80, 1260); cr.curve_to(300, 1080, 520 + bend, 990, 700 + bend, 930)
    cr.line_to(760 + bend, 935); cr.curve_to(640 + bend, 1010, 820, 1120, 1040, 1260); cr.close_path(); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.9)
    for k in range(6):
        f = ((k / 6) + u * 0.9) % 1.0; q = f * f
        x = 560 + (1 - q) * (720 + bend - 560) * 1.0 - (1 - q) * 0; y = 930 + q * 330
        x = (700 + bend) + (560 - (700 + bend)) * q
        cr.rectangle(x - 3 - 6 * q, y, 6 + 12 * q, 10 + 30 * q); cr.fill()
    # roadside sign approaching (grows, never above 1.0x)
    q = clamp01((u - 0.2) / 2.0)
    tiltshift(fr, 520, 1050, 0.8)
    im = B.card_img([('Repulse Bay', 'black', 52, P['white']), ('淺水灣', 'zh', 46, P['white'])], pad=(26, 10), radius=12, gap=0, bg=(22, 110, 60), align='center')
    fr.put(im, 640 + 200 * q, 760 + 60 * q, 1.0, anchor='mb', tag='road_sign', scale=0.55 + 0.45 * q, clamp=True)
    # top-deck interior frame
    lin(cr, 0, 0, W, 0, [(0, (40, 46, 52)), (0.5, (92, 100, 108)), (1, (40, 46, 52))]); cr.rectangle(0, 0, W, 250); cr.fill()
    for k in range(5): cr.set_source_rgba(1, 1, 0.94, 0.6); B.rrect(cr, 120 + k * 200, 60, 120, 18, 9); cr.fill()
    cr.set_source_rgba(0.12, 0.14, 0.16, 1); poly(cr, [(0, 250), (W, 250), (W, 290), (0, 290)]); cr.fill()
    for x0 in (0, 1010):
        lin(cr, x0, 0, x0 + 70, 0, [(0, (30, 34, 38)), (1, (70, 76, 82))]); cr.rectangle(x0, 250, 70, 1060); cr.fill()
    cr.set_source_rgba(0.12, 0.14, 0.16, 1); cr.rectangle(522, 250, 36, 1060); cr.fill()
    # front ledge + handrail + seat backs
    lin(cr, 0, 1290, W, 1290, [(0, (48, 54, 60)), (0.5, (96, 104, 110)), (1, (48, 54, 60))]); cr.rectangle(0, 1290, W, H - 1290); cr.fill()
    lin(cr, 0, 1240, 0, 1268, [(0, (220, 226, 230)), (1, (130, 138, 144))]); B.rrect(cr, 40, 1240, 1000, 28, 14); cr.fill()
    for x0 in (60, 580):
        lin(cr, x0, 1560, x0 + 440, 1560, [(0, (24, 70, 110)), (0.5, (40, 100, 150)), (1, (24, 70, 110))]); B.rrect(cr, x0, 1540, 440, 420, 60); cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.12)
        for k in range(12):
            for j in range(4): cr.arc(x0 + 30 + k * 35, 1600 + j * 60, 4, 0, 2 * math.pi); cr.fill()
    fr.put(B.card_img([('Top deck, front row', 'black', 50, P['ink']), ('上層第一排', 'zh', 42, P['teal_card'])], pad=(28, 12), radius=24, gap=0, accent=P['red']),
           70 - 24, 300 - 24, ease(u / 0.3), anchor='lt', tag='label:front')


def taxi_fare(km):
    """TD urban taxi table (from 14 Jul 2024): HK$29 first 2 km; HK$2.1 per 200 m to HK$102.5; then HK$1.4 per 200 m"""
    if km <= 2: return 29.0
    steps = math.ceil(round((km - 2) / 0.2, 6)); f = 29.0
    a = min(steps, 35); f += a * 2.1; steps -= a
    return f + max(0, steps) * 1.4


def scene_meter(self, fr, t, sc):
    cr = fr.cr; u = t - sc['t0']; span = max(1.0, sc['t1'] - sc['t0'])
    # miniature road race behind: bus and taxi on the coast road (taxi pulls ahead)
    off = t * 220
    sky(cr, 520, t)
    hill(cr, [(0, 470), (200, 380), (420, 430), (640, 360), (860, 420), (1080, 380)], 640, P['hill_l'], P['hill'], trees=[(80 + k * 120, 440 + (k % 2) * 30, 24) for k in range(9)], seed=8)
    sea(cr, 600, 1290, t)
    railing(cr, 1300, off)
    road_band(cr, 1300, 1420, off)
    fg_slope(cr, 1420, off * 1.1, seed=9)
    tiltshift(fr, 900, 1400, 0.7)
    km = 13.86 * clamp01((u - 0.2) / (span - 0.9)); fare = taxi_fare(km)
    # taxi meter (left): 3D box
    x0, y0, w, h = 84, 470, 400, 560
    cr.set_source_rgba(0, 0, 0, 0.3); B.rrect(cr, x0 + 14, y0 + 22, w, h, 26); cr.fill()
    cr.set_source_rgba(*rgb((60, 64, 70))); poly(cr, [(x0 + w, y0 + 14), (x0 + w + 16, y0 + 2), (x0 + w + 16, y0 + h - 12), (x0 + w, y0 + h)]); cr.fill()
    lin(cr, x0, y0, x0, y0 + h, [(0, (40, 44, 50)), (1, (18, 20, 24))]); B.rrect(cr, x0, y0, w, h, 24); cr.fill()
    cr.set_source_rgba(0.02, 0.02, 0.03, 1); B.rrect(cr, x0 + 26, y0 + 120, w - 52, 170, 14); cr.fill()
    cr.set_source_rgba(0.02, 0.02, 0.03, 1); B.rrect(cr, x0 + 26, y0 + 330, w - 52, 110, 14); cr.fill()
    fr.put(B.fit_img('TAXI METER', 'black', 42, P['white'], 340), x0 + w / 2, y0 + 30, 1.0, anchor='mt', tag='meter_title')
    fr.put(B.fit_img('HK$' + f'{fare:.1f}', 'black', 92, (255, 70, 60), 340), x0 + w / 2, y0 + 205, 1.0, anchor='mm', tag='meter_fare')
    fr.put(B.fit_img(f'{km:4.1f} km', 'black', 60, (255, 70, 60), 330), x0 + w / 2, y0 + 385, 1.0, anchor='mm', tag='meter_km')
    fr.put(B.fit_img('的士咪錶', 'zh', 40, (200, 206, 210), 340), x0 + w / 2, y0 + 470, 1.0, anchor='mt', tag='meter_zh')
    # bus fare (right): red fare card, fixed
    x1 = 528; w1 = 362
    cr.set_source_rgba(0, 0, 0, 0.3); B.rrect(cr, x1 + 14, y0 + 22, w1, h, 26); cr.fill()
    cr.set_source_rgba(*rgb(P['red_d'])); poly(cr, [(x1 + w1, y0 + 14), (x1 + w1 + 16, y0 + 2), (x1 + w1 + 16, y0 + h - 12), (x1 + w1, y0 + h)]); cr.fill()
    lin(cr, x1, y0, x1, y0 + h, [(0, P['red_l']), (1, P['red'])]); B.rrect(cr, x1, y0, w1, h, 24); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.95); cr.arc(x1 + w1 / 2, y0 + 175, 72, 0, 2 * math.pi); cr.fill()
    fr.put(B.fit_img('BUS 6', 'black', 42, P['white'], 320), x1 + w1 / 2, y0 + 30, 1.0, anchor='mt', tag='fare_title')
    fr.put(B.fit_img('6', 'black', 100, P['red'], 150), x1 + w1 / 2, y0 + 175, 1.0, anchor='mm', tag='fare_no')
    fr.put(B.fit_img('HK$11.4', 'black', 84, P['white'], 320), x1 + w1 / 2, y0 + 330, 1.0, anchor='mm', tag='fare_val')
    fr.put(B.fit_img('the whole way', 'xb', 38, P['white'], 320), x1 + w1 / 2, y0 + 400, 1.0, anchor='mt', tag='fare_sub')
    fr.put(B.fit_img('巴士全程車費', 'zh', 40, P['white'], 320), x1 + w1 / 2, y0 + 470, 1.0, anchor='mt', tag='fare_zh')
    # top line + method note
    fr.put(B.card_img([('Same roads, two prices', 'black', 50, P['ink']), ('同一條路，兩個價錢', 'zh', 42, P['teal_card'])], pad=(28, 12), radius=24, gap=0, accent=P['red']),
           70 - 24, 280 - 24, ease(u / 0.3), anchor='lt', tag='label:same')
    k = ease((u - 1.0) / 0.4)
    fr.put(B.card_img([('Taxi: TD fare table, 13.9 km, before waiting time', 'xb', 30, P['ink']), ('運輸署的士收費表估算，未計等候時間', 'zh', 30, P['teal_card'])], width=830, pad=(22, 10), radius=18, gap=0),
           70 - 24, 1070, k, anchor='lt', tag='meter_note')


def scene_arrive(self, fr, t, sc):
    cr = fr.cr; u = t - sc['t0']; span = max(1.0, sc['t1'] - sc['t0'])
    sky(cr, 560, t)
    sea(cr, 520, 900, t, drift=14)
    hill(cr, [(0, 760), (180, 640), (380, 700), (560, 600), (760, 660), (1080, 560)], 1000, P['hill_l'], P['hill'], trees=[(60 + k * 105, 690 + (k % 3) * 22, 24) for k in range(10)], seed=11)
    # Stanley market awnings (stripes) behind the stop
    for k in range(6):
        ax = 40 + k * 175; ay = 930
        cols = (P['red'], P['teal_card'], P['hill_d'], (30, 110, 170), P['red'], P['teal_card'])
        cr.set_source_rgba(*rgb((238, 232, 220))); cr.rectangle(ax, ay, 160, 140); cr.fill()
        for j in range(5):
            cr.set_source_rgba(*rgb(cols[k] if j % 2 == 0 else P['white'])); poly(cr, [(ax + j * 32, ay), (ax + (j + 1) * 32, ay), (ax + (j + 1) * 32 + 6, ay + 50), (ax + j * 32 + 6, ay + 50)]); cr.fill()
        cr.set_source_rgba(0, 0, 0, 0.18); cr.rectangle(ax, ay + 50, 166, 12); cr.fill()
        for j in range(4): cr.set_source_rgba(*rgb((cols[(k + j) % 6]))); cr.rectangle(ax + 12 + j * 36, ay + 82, 26, 50); cr.fill()
    # pavement + road
    lin(cr, 0, 1070, 0, 1130, [(0, (206, 204, 198)), (1, (176, 174, 168))]); cr.rectangle(0, 1070, W, 60); cr.fill()
    road_band(cr, 1130, 1290, 0, dash=True)
    fg_slope(cr, 1290, 0, seed=12)
    # bus decelerates into the stop
    d = clamp01(u / 2.0); bx = -420 + 470 * (1 - (1 - d) ** 3)
    # stop pole + flag sign
    px = 860
    lin(cr, px - 7, 0, px + 7, 0, [(0, (150, 156, 160)), (0.5, (230, 234, 236)), (1, (130, 136, 140))]); cr.rectangle(px - 7, 760, 14, 400); cr.fill()
    bus(cr, bx, 1262, 640, 360, t, moving=d < 0.98)
    tiltshift(fr, 700, 1250, 0.9)
    im = B.card_img([('Stanley Village', 'black', 46, P['white']), ('赤柱村 · 6', 'zh', 42, P['white'])], pad=(22, 10), radius=14, gap=0, bg=P['red'], align='center')
    fr.put(im, px + 28, 760, 1.0, anchor='rb', tag='stop_sign', clamp=True)
    # the catch card
    q = back(clamp01((u - 0.05) / 0.35))
    im = B.card_img([('The catch: about 1 hour', 'black', 54, P['white']), ('車程約1小時 · 赤柱村站落車', 'zh', 40, P['white'])], width=830, pad=(26, 8), radius=24, gap=0, bg=P['teal_card'], align='center')
    fr.put(im, 485, 290, min(1.0, q * 1.5), anchor='mt', tag='caveat_card', scale=min(1.0, 0.9 + 0.1 * q))


def scene_summary(self, fr, t, sc):
    """ending object: a 3D bus-stop flag sign that carries the facts (replaces the white table)"""
    cr = fr.cr; u = t - sc['t0']; k = ease(u / 0.45)
    coast_bg(cr, t, speed=0.3)
    blur_all(fr, 5.0)
    cr.set_source_rgba(0.04, 0.16, 0.2, 0.25); cr.rectangle(0, 0, W, H); cr.fill()
    sway = 5 * math.sin(u * 1.6); x0, w, y0, y1 = 70 + sway, 830, 240 + 30 * (1 - k), 1236 + 30 * (1 - k); h = y1 - y0
    # pole
    lin(cr, 470 + sway, 0, 500 + sway, 0, [(0, (120, 126, 130)), (0.5, (236, 238, 240)), (1, (110, 116, 120))]); cr.rectangle(468 + sway, y1, 34, H - y1); cr.fill()
    # panel thickness + shadow
    cr.set_source_rgba(0, 0, 0, 0.35 * k); B.rrect(cr, x0 + 18, y0 + 26, w, h, 36); cr.fill()
    cr.set_source_rgba(*rgb((10, 52, 62), k)); poly(cr, [(x0 + w - 6, y0 + 18), (x0 + w + 16, y0 + 4), (x0 + w + 16, y1 - 22), (x0 + w - 6, y1 - 6)]); cr.fill()
    lin(cr, x0, y0, x0, y1, [(0, (20, 98, 112)), (1, P['teal_card'])]); B.rrect(cr, x0, y0, w, h, 36); cr.fill()
    # red header with the route roundel
    cr.set_source_rgba(*rgb(P['red'], k)); B.rrect(cr, x0, y0, w, 250, 36); cr.fill(); cr.rectangle(x0, y0 + 200, w, 50); cr.fill()
    cr.set_source_rgba(1, 1, 1, k); cr.arc(x0 + 135, y0 + 125, 92, 0, 2 * math.pi); cr.fill()
    fr.put(B.fit_img('6', 'black', 140, P['red'], 160), x0 + 135, y0 + 125, k, anchor='mm', tag='sum_route')
    fr.put(B.fit_img('Citybus to Stanley', 'black', 50, P['white'], 560), x0 + 255, y0 + 62, k, tag='sum_title')
    fr.put(B.fit_img('城巴6號 往赤柱', 'zh', 48, P['white'], 560), x0 + 255, y0 + 140, k, tag='sum_title_zh')
    rows = [('From Central (Exchange Square)', '中環(交易廣場) → 赤柱村站落車', ''),
            ('Adult fare', '成人車費', 'HK$11.4'),
            ('Hong Kong station Exit B1', '香港站B1出口', 'B1'),
            ('Ride, about 1 hour', '車程約1小時', '~1 h'),
            ('Taxi, same roads', '的士 (運輸署收費表估算)', '≈HK$140')]
    top = y0 + 280; rh = (h - 280 - 66) / len(rows)
    for i, (en, zh, val) in enumerate(rows):
        ry = top + i * rh; kk = ease((u - 0.2 - i * 0.12) / 0.35)
        cr.set_source_rgba(1, 1, 1, 0.22 * kk); cr.rectangle(x0 + 40, ry - 4, w - 80, 3); cr.fill()
        vi = B.fit_img(val, 'black', 58, P['white'], 300) if val else None
        lw = w - 80 - (vi.width + 20 if vi else 0)
        fr.put(B.fit_img(en, 'xb', 42, P['white'], lw), x0 + 40, ry + 14, kk, tag='sum_row')
        fr.put(B.fit_img(zh, 'zh', 38, (190, 232, 236), lw), x0 + 40, ry + 80, kk, tag='sum_row_zh')
        if vi: fr.put(vi, x0 + w - 30, ry + rh / 2, kk, anchor='rm', tag='sum_val')
    fr.put(B.fit_img('Checked 7 Dec 2026 · fares may change', 'semi', 28, (200, 226, 230), w - 100), x0 + 40, y1 - 52, k, tag='sum_foot')


_orig_phrases = B.Reel.build_phrases


def build_phrases(self):
    """template chunks, then any chunk over 34 characters is split once more (at a comma or near the middle)"""
    _orig_phrases(self)
    SMALL = {'a', 'an', 'the', 'of', 'or', 'and', 'on', 'at', 'for', 'to', 'in', 'is', 'your', 'about', 'with', 'it', 'by'}
    out = []; i = 0
    for txt, a, b, zh in self.phrases:
        toks = txt.split(); seg = self.words[i:i + len(toks)]; i += len(toks)
        if len(txt) <= 34 or len(toks) < 4: out.append((txt, a, b, zh)); continue
        best = min(range(2, len(toks) - 1), key=lambda k: abs(len(' '.join(toks[:k])) - len(txt) / 2) / 6 - (2 if toks[k - 1][-1] in ',;:.' else 0) + (3 if toks[k - 1].lower() in SMALL else 0))
        out.append((' '.join(toks[:best]), seg[0][1], seg[best - 1][2], zh)); out.append((' '.join(toks[best:]), seg[best][1], seg[-1][2], zh))
    self.phrases = out


B.Reel.build_phrases = build_phrases
B.Reel.headline = headline
B.Reel.scene_coast = scene_coast
B.Reel.scene_board = scene_board
B.Reel.scene_frontseat = scene_frontseat
B.Reel.scene_meter = scene_meter
B.Reel.scene_arrive = scene_arrive
B.Reel.scene_summary = scene_summary

if __name__ == '__main__':
    cmd = sys.argv[2] if len(sys.argv) > 2 else 'render'
    R = B.Reel(D)
    if cmd == 'stills': R.stills([float(x) for x in sys.argv[3].split(',')])
    else: R.render()
