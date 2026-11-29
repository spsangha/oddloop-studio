#!/usr/bin/env python3
"""Mid-Levels Escalator plates: ONE continuous tall sketchbook page; the camera climbs it like the escalator, no cuts.
Escalator line traced from OSM (ODbL, escalator_osm.json). Paper grain: ambientCG Paper001 (CC0). Riders: Open Peeps
(CC0, recoloured to our ink + wash) or our own drawn riders (RIDERS env: peeps|own).
Usage: python3 gen_plates.py <out_dir> [frames]     30 fps, 1080x1920"""
import cairo, math, os, sys, json, io
import numpy as np
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
N = 648                                                     # 0 .. 21.6 s (summary card takes over at 21.58)
INK = (0.13, 0.20, 0.42); PEN = (0.12, 0.12, 0.17); RED = (0.80, 0.20, 0.16)
WASH_T = (0.36, 0.66, 0.66); WASH_W = (0.96, 0.78, 0.52); WASH_R = (0.92, 0.55, 0.48); WASH_G = (0.62, 0.78, 0.55)
FONT = 'Patrick Hand'
RIDERS = os.environ.get('RIDERS', 'peeps')

# ---- page geometry: real OSM (ODbL) map, rotated so the escalator climbs straight up the page, isotropic 7 px/m ----
OSM = json.load(open(f'{HERE}/escalator_osm.json'))['pts']
AREA = json.load(open(f'{HERE}/area_osm.json'))
LON_O, LAT_O = OSM[0]                                        # Queen's Road Central end
KE, KN = 102800.0, 110900.0                                  # metres per degree at 22.28 N
_ue, _un = (OSM[-1][0] - LON_O) * KE, (OSM[-1][1] - LAT_O) * KN; _d = math.hypot(_ue, _un); UE, UN = _ue / _d, _un / _d
PXM = 7.0; Y0 = 5600                                         # page y of the bottom (QRC) end
def page(lon, lat):
    e, n = (lon - LON_O) * KE, (lat - LAT_O) * KN
    return 540 + (e * UN - n * UE) * PXM, Y0 - (e * UE + n * UN) * PXM
PATH = sorted([page(*p) for p in OSM], key=lambda q: -q[1])      # bottom (QRC) -> top (Conduit), monotonic up the page
SEG = [0.0]
for a_, b_ in zip(PATH, PATH[1:]): SEG.append(SEG[-1] + math.hypot(b_[0] - a_[0], b_[1] - a_[1]))
L = SEG[-1]
def at(s):
    s = max(0, min(L - 1e-3, s))
    for i in range(len(SEG) - 1):
        if SEG[i + 1] >= s:
            a, b = PATH[i], PATH[i + 1]; u = (s - SEG[i]) / max(1e-6, SEG[i + 1] - SEG[i]); d = SEG[i + 1] - SEG[i]
            return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
def x_at_y(y):
    for a, b in zip(PATH, PATH[1:]):
        if b[1] <= y <= a[1] or a[1] <= y <= b[1]: u = (a[1] - y) / ((a[1] - b[1]) or 1e-6); return a[0] + (b[0] - a[0]) * u
    return PATH[0][0] if y > PATH[0][1] else PATH[-1][0]

def _cross(name):
    """page y where a named OSM road crosses the escalator line (closest approach)"""
    best = None
    for r in AREA['roads']:
        if r['en'] != name: continue
        for p in r['pts']:
            x, y = page(*p); d = abs(x - x_at_y(y))
            if best is None or d < best[0]: best = (d, y)
    return best[1] if best else None
ROADS = [(r['hw'], [page(*p) for p in r['pts']]) for r in AREA['roads'] if r['en'] != 'Central-Mid-Levels Escalator System']
BLDG = [[page(*p) for p in b['pts']] for b in AREA['buildings'] if len(b['pts']) > 2]
BLDG_Y = [(min(q[1] for q in b), max(q[1] for q in b)) for b in BLDG]
STREETS = []
for nm, label, kind in [("Queen's Road Central", "Queen's Rd Central", 'start'), ('Wellington Street', 'Wellington St', ''),
                        ('Hollywood Road', 'Hollywood Rd', 'stop'), ('Staunton Street', 'Staunton St · SoHo', 'stop'),
                        ('Elgin Street', 'Elgin St', ''), ('Caine Road', 'Caine Rd', ''), ('Robinson Road', 'Robinson Rd', '')]:
    y = _cross(nm)
    if y is not None: STREETS.append((y, label, kind))
STREETS.append((PATH[-1][1] + 40, 'Conduit Rd · TOP', 'top'))
SY = {k: y for y, k, _ in STREETS}

CAMY = 860                                                  # screen line that tracks the camera's page y
CAM = [(0, Y0 - 520), (3.0, Y0 - 640), (8.3, Y0 - 1050), (12.6, SY['Hollywood Rd'] + 260), (13.7, SY['Hollywood Rd']),
       (14.95, SY['Staunton St · SoHo']), (17.2, PATH[-1][1] + 120), (21.6, PATH[-1][1] + 40)]
OFFX = [0.0]
def camx(t):
    """horizontal page shift so the escalator under the camera sits at screen x 640 (smoothed over the visible span)"""
    y = cam(t); xs = [x_at_y(y + d) for d in (-500, -250, 0, 250, 500)]
    return 640 - sum(xs) / len(xs)


def cam(t):
    for (t0, a), (t1, b) in zip(CAM, CAM[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u) * 0.5 + u * 0.5
            return a + (b - a) * u
    return CAM[-1][1]


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def nz(i, k=0): x = math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return (x - math.floor(x)) * 2 - 1


# direction of travel over time: -1 = downhill (riders move toward QRC), +1 = uphill
def direction(t):
    if t < 1.0: return -1
    if 8.6 <= t < 10.6: return -1
    return 1


# ---- assets ----
_PAPER = None
def paper_surf():
    global _PAPER
    if _PAPER is None:
        im = Image.open(f'{HERE}/assets/ambientcg_Paper001_color.jpg').convert('RGB').resize((1080, 632))
        a = np.asarray(im).astype(np.float32) / 255
        a = 0.35 + 0.65 * a                                 # keep the grain soft
        a = a * np.array([1.0, 0.975, 0.93])                # warm sketchbook tint
        a = (np.clip(a, 0, 1) * 255).astype(np.uint8)
        b = np.dstack([a[:, :, 2], a[:, :, 1], a[:, :, 0], np.full(a.shape[:2], 255, np.uint8)]).copy()
        _PAPER = (cairo.ImageSurface.create_for_data(b, cairo.FORMAT_ARGB32, 1080, 632), b)
    return _PAPER[0]


def recolour_svg(path, h, wash):
    import cairosvg
    from PIL import ImageFilter
    png = cairosvg.svg2png(url=path, output_height=h)
    im = np.asarray(Image.open(io.BytesIO(png)).convert('RGBA')).astype(np.float32) / 255
    lum = im[:, :, :3].mean(2); al = im[:, :, 3]
    dark = Image.fromarray(((lum < 0.5) & (al > 0.5)).astype(np.uint8) * 255)
    core = np.asarray(dark.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(5))) > 127
    ink = np.array(INK); wc = np.array(wash)
    col = np.where(lum[:, :, None] < 0.5, ink, wc * 0.35 + 0.65); col = np.where(core[:, :, None], wc * 0.85, col)
    rgba = np.dstack([col * al[:, :, None], al]); b = (rgba[:, :, [2, 1, 0, 3]] * 255).astype(np.uint8).copy()
    return cairo.ImageSurface.create_for_data(b, cairo.FORMAT_ARGB32, b.shape[1], b.shape[0]), b


_DOOD = None
def doodle():
    global _DOOD
    if _DOOD is None: _DOOD = recolour_svg(f'{HERE}/assets/doodles/coffee.svg', 260, WASH_W)
    return _DOOD[0]


_BLEED = None
def bleed():
    """faint watercolour bleed: blurred colour blotches in page space (1/8 res), multiplied over the map"""
    global _BLEED
    if _BLEED is None:
        from PIL import ImageFilter
        rng = np.random.default_rng(3); w, h = 260, 820
        out = np.zeros((h, w, 4), np.float32)
        for col in (WASH_T, WASH_W, WASH_R, WASH_G):
            m = Image.fromarray((rng.random((h // 6, w // 6)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6))
            a = np.clip((np.asarray(m).astype(np.float32) / 255 - 0.62) * 3.0, 0, 1) * 0.16
            out[:, :, :3] += np.array(col)[None, None, :] * a[:, :, None]; out[:, :, 3] += a
        out[:, :, 3] = np.clip(out[:, :, 3], 0, 0.3); out[:, :, :3] = np.minimum(out[:, :, :3], out[:, :, 3:4])
        b = (out[:, :, [2, 1, 0, 3]] * 255).astype(np.uint8).copy()
        _BLEED = (cairo.ImageSurface.create_for_data(b, cairo.FORMAT_ARGB32, w, h), b)
    return _BLEED[0]


_PEEPS = None
def peeps():
    global _PEEPS
    if _PEEPS is None:
        import cairosvg
        _PEEPS = []
        for k, n in enumerate((43, 5, 38, 9, 46, 11, 57, 15, 59, 18, 62, 22, 45, 24, 102, 27, 79, 94, 96, 99, 101, 19)):
            png = cairosvg.svg2png(url=f'{HERE}/assets/peeps/peep-{n}.svg', output_height=150)
            im = np.asarray(Image.open(io.BytesIO(png)).convert('RGBA')).astype(np.float32) / 255
            lum = im[:, :, :3].mean(2); al = im[:, :, 3]
            wash = [WASH_W, WASH_T, WASH_R, WASH_G][k % 4]
            ink = np.array(INK); wc = np.array(wash)
            from PIL import ImageFilter
            dark = Image.fromarray(((lum < 0.5) & (al > 0.5)).astype(np.uint8) * 255)
            core = np.asarray(dark.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(5))) > 127   # thick black areas
            col = np.where(lum[:, :, None] < 0.5, ink, wc * 0.35 + 0.65)            # black line -> ink, white -> light wash
            col = np.where(core[:, :, None], wc * 0.85, col)                         # black clothing -> stronger wash
            rgba = np.dstack([col * al[:, :, None], al])                           # premultiplied
            b = (rgba[:, :, [2, 1, 0, 3]] * 255).astype(np.uint8).copy()
            _PEEPS.append((cairo.ImageSurface.create_for_data(b, cairo.FORMAT_ARGB32, b.shape[1], b.shape[0]), b))
    return _PEEPS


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
        if w >= 2.5 and j > 0.5:                              # second rough pass, like a pencil going over the line twice
            cr.set_source_rgba(*col, a * 0.45); cr.set_line_width(w * 0.6)
            for i in range(m):
                x, y = pts[i]; x += nz(i + s.seed * 5.7, 3 + x * 0.013) * j * 2.2; y += nz(i + s.seed * 2.9, 7 + y * 0.013) * j * 2.2
                cr.move_to(x, y) if i == 0 else cr.line_to(x, y)
            cr.stroke()
    def wash(s, pts, col, a=0.45):
        cr = s.cr; cr.set_source_rgba(*col, a); cr.move_to(*pts[0])
        for q in pts[1:]: cr.line_to(*q)
        cr.close_path(); cr.fill()
    def circ(s, cx, cy, r, col=PEN, w=4, fill=None, a=1.0):
        if fill: s.cr.set_source_rgba(*fill); s.cr.arc(cx, cy, r, 0, 2 * math.pi); s.cr.fill()
        s.line([(cx + r * math.cos(2 * math.pi * k / 36), cy + r * math.sin(2 * math.pi * k / 36)) for k in range(37)], col, w, a, j=1.0)
    def text(s, txt, x, y, size, col=INK, a=1.0, anchor='l', rot=0.0):
        cr = s.cr; cr.select_font_face(FONT); cr.set_font_size(size); w = cr.text_extents(txt).x_advance
        cr.save(); cr.translate(x, y); cr.rotate(rot); cr.move_to({'l': 0, 'c': -w / 2, 'r': -w}[anchor], 0)
        cr.set_source_rgba(*col, a); cr.show_text(txt); cr.restore(); return w


def arrow(p, x, y, up, size=46, col=RED, w=7):
    d = 1 if up else -1
    p.line([(x, y - d * size), (x, y + d * size)], col, w, j=0.6)
    p.line([(x - size * 0.6, y - d * size * 0.35), (x, y - d * size), (x + size * 0.6, y - d * size * 0.35)], col, w, j=0.6)


# ---- page content (drawn in page coords; caller translates by camera) ----
def buildings(p, y0, y1):
    for i, (b, (ya, yb)) in enumerate(zip(BLDG, BLDG_Y)):
        if yb < y0 - 20 or ya > y1 + 20: continue
        col = [WASH_W, WASH_G, WASH_R, WASH_T][i % 4]
        p.wash(b, col, 0.30); p.line(b + [b[0]], PEN, 2.6, j=1.4)
        cx = sum(q[0] for q in b) / len(b); cy = sum(q[1] for q in b) / len(b)
        if (yb - ya) > 90 and i % 3 == 0:                     # hatching on some roofs, pencil style
            for k in range(-2, 3): p.line([(cx - 30 + k * 14, cy + 20), (cx - 10 + k * 14, cy - 20)], INK, 1.8, a=0.5, j=0.8)


def streets(p, t):
    W_ = {'primary': 64, 'secondary': 56, 'tertiary': 48, 'trunk': 64, 'residential': 40, 'unclassified': 40, 'service': 26,
          'footway': 16, 'steps': 18, 'pedestrian': 26, 'living_street': 36}
    for hw, pts in ROADS:                                    # real street layout: paper-grey band + pencil edges
        w = W_.get(hw, 22); p.line(pts, (0.84, 0.82, 0.77), w, 1.0, j=0.6)
    for hw, pts in ROADS:
        if W_.get(hw, 22) >= 36: p.line(pts, PEN, 2.2, 0.55, j=1.2)
    for y, name, kind in STREETS:                            # hanging name boards where each street crosses
        x = x_at_y(y)
        p.cr.select_font_face(FONT); p.cr.set_font_size(56); tw = p.cr.text_extents(name).x_advance
        sx = x + OFFX[0]
        bx0 = sx + 110 if sx + 110 + tw + 40 < 870 else sx - 110 - tw - 36
        bx0 = max(150, min(W - tw - 60, bx0)) - OFFX[0]
        fill = (1.0, 0.92, 0.55) if kind in ('stop', 'top') else (1, 1, 1)
        p.wash([(bx0, y - 112), (bx0 + tw + 36, y - 106), (bx0 + tw + 36, y - 44), (bx0, y - 50)], fill, 0.95)
        p.line([(bx0, y - 112), (bx0 + tw + 36, y - 106), (bx0 + tw + 36, y - 44), (bx0, y - 50), (bx0, y - 112)], PEN, 3.5)
        p.text(name, bx0 + 18, y - 64, 56, PEN)
        if kind == 'stop': p.text('hop off here!', bx0 + 18, y - 128, 44, RED, rot=-0.03)
    ym = PATH[0][1] + 150                                     # Central Market landmark at the bottom
    p.text('Central Market', 560, ym, 52, INK, rot=-0.02); p.line([(560, ym + 12), (900, ym + 8)], INK, 3)
    ys = SY['Staunton St · SoHo']; xs = x_at_y(ys)            # SoHo coffee (Open Doodles, CC0) by the Staunton St stop
    d = doodle(); p.cr.save(); p.cr.translate(xs - 480, ys - 420 + math.sin(t * 2) * 3); p.cr.scale(0.9, 0.9)
    p.cr.set_source_surface(d, 0, 0); p.cr.paint(); p.cr.restore()
    p.text('SoHo coffee', xs - 460, ys - 160, 46, INK, rot=-0.03)


def escalator(p, t, y0, y1):
    # covered walkway: wash band + two rails + roof ticks, all following the OSM line
    pts = [q for q in PATH]
    left = []; right = []
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d; left.append((x + nx * 52, y + ny * 52)); right.append((x - nx * 52, y - ny * 52))
    p.wash(left + right[::-1], WASH_T, 0.38)
    p.line(left, PEN, 5); p.line(right, PEN, 5)
    dirn = direction(t)
    # moving step treads: phase advances with the direction of travel
    ph = (cum_phase(t) * 60) % 36
    s = ph
    while s < L:
        (x, y), (tx, ty) = at(s)
        if y0 - 60 < y < y1 + 60:
            nx, ny = -ty, tx; p.line([(x + nx * 40, y + ny * 40), (x - nx * 40, y - ny * 40)], INK, 2.5, a=0.6, j=0.4)
        s += 36
    # roof posts + canopy every ~240 px
    s = 60
    while s < L:
        (x, y), (tx, ty) = at(s)
        if y0 - 200 < y < y1 + 200:
            nx, ny = -ty, tx
            for sg in (1, -1): p.line([(x + sg * nx * 52, y + sg * ny * 52), (x + sg * nx * 70, y + sg * ny * 70 - 10)], PEN, 4)
        s += 240
    # direction arrows painted on the walkway
    s = 150
    while s < L:
        (x, y), _ = at(s)
        if y0 - 80 < y < y1 + 80: arrow(p, x + 90, y, dirn > 0, 30, RED, 5)
        s += 520


_PH = {}
def cum_phase(t):
    """integrated escalator motion (+ = uphill), sampled at 1/30 s so riders reverse smoothly at each flip"""
    k = int(t * FPS)
    if k not in _PH:
        v = 0.0
        for i in range(k): v += direction(i / FPS) / FPS
        _PH[k] = v
    return _PH[k]


def riders(p, t, y0, y1, mode):
    pp = peeps() if mode == 'peeps' else None
    adv = cum_phase(t) * 34                                   # px along the path per second of travel
    for k in range(40):
        s = (k * 140 + adv * (1 + 0.05 * (k % 3))) % L
        (x, y), (tx, ty) = at(s)
        if not (y0 - 200 < y < y1 + 200): continue
        bob = math.sin(t * 4 + k) * 2
        if mode == 'peeps':
            surf = pp[k % len(pp)][0]; sw, sh = surf.get_width(), surf.get_height()
            sc = 0.9
            p.cr.save(); p.cr.translate(x - sw * sc / 2, y - sh * sc + 20 + bob); p.cr.scale(sc, sc)
            p.cr.set_source_surface(surf, 0, 0); p.cr.paint(); p.cr.restore()
        else:
            own_rider(p, x, y + bob, k, t)
    # handrail drawn over the riders (hides lower bodies like a real escalator side)
    rail = []
    for i, (x, y) in enumerate(PATH):
        a = PATH[max(0, i - 1)]; b = PATH[min(len(PATH) - 1, i + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1
        rail.append((x - dy / d * 40 + 0, y + dx / d * 40 + 18))


def own_rider(p, x, y, k, t):
    col = [WASH_W, WASH_T, WASH_R, WASH_G][k % 4]
    p.wash([(x - 28, y - 40), (x + 28, y - 40), (x + 34, y + 20), (x - 34, y + 20)], col, 0.9)
    p.line([(x - 28, y - 40), (x - 34, y + 20)], PEN, 3.5); p.line([(x + 28, y - 40), (x + 34, y + 20)], PEN, 3.5)
    p.line([(x - 28, y - 40), (x + 28, y - 40)], PEN, 3.5)
    p.circ(x, y - 72, 26, PEN, 3.5, fill=(0.99, 0.93, 0.84, 1))
    hair = [(x - 26, y - 78), (x - 18, y - 100), (x + 4, y - 104), (x + 24, y - 90), (x + 26, y - 74)]
    p.line(hair, PEN, 6 if k % 2 else 3.5)
    p.circ(x - 9, y - 74, 2.5, PEN, 2, fill=(0.1, 0.1, 0.1, 1)); p.circ(x + 9, y - 74, 2.5, PEN, 2, fill=(0.1, 0.1, 0.1, 1))
    if k % 3 == 0:                                            # phone glow-free: a drawn phone in hand
        p.line([(x + 20, y - 30), (x + 34, y - 52)], PEN, 3); p.wash([(x + 30, y - 66), (x + 44, y - 62), (x + 40, y - 40), (x + 26, y - 44)], (0.3, 0.3, 0.35), 1)


# ---- screen-fixed: the drawn clock riding along at the side ----
def clock_time(t):
    """(hours, minutes) shown, and whether the flip is animating"""
    if t < 1.0: return 10, 19
    if t < 8.6: return 10, 20
    if t < 9.2:                                               # spin back to 6:00 for 'downhill 6 to 10'
        u = ease((t - 8.6) / 0.6); m = (10 * 60 + 20) * (1 - u) + 6 * 60 * u; return int(m // 60), int(m % 60)
    if t < 10.0: return 6, 0
    if t < 10.6:                                              # run forward to 10:20
        u = ease((t - 10.0) / 0.6); m = 6 * 60 * (1 - u) + (10 * 60 + 20) * u; return int(m // 60), int(m % 60)
    if t < 11.9: return 10, 20
    if t < 12.5:                                              # ... to midnight
        u = ease((t - 11.9) / 0.6); m = (10 * 60 + 20) * (1 - u) + 24 * 60 * u; return int(m // 60) % 24, int(m % 60)
    return 0, 0 if t < 13.2 else 20


def clock(p, t):
    cx, cy, r = 962, 520, 74
    h, m = clock_time(t)
    if t >= 13.2: h, m = 10, 20
    flip = 0 <= t - 1.0 < 0.3
    p.circ(cx, cy, r + 10, PEN, 5, fill=(1, 0.98, 0.92, 1))
    for k in range(12):
        a = k * math.pi / 6; p.line([(cx + (r - 12) * math.cos(a), cy + (r - 12) * math.sin(a)), (cx + r * math.cos(a), cy + r * math.sin(a))], PEN, 3)
    ah = 2 * math.pi * ((h % 12) + m / 60) / 12 - math.pi / 2; am = 2 * math.pi * m / 60 - math.pi / 2
    p.line([(cx, cy), (cx + 40 * math.cos(ah), cy + 40 * math.sin(ah))], PEN, 8, j=0.5)
    p.line([(cx, cy), (cx + 60 * math.cos(am), cy + 60 * math.sin(am))], PEN, 5, j=0.5)
    # flip-card digits under the clock
    dy = 120; label = f'{h:02d}:{m:02d}'; sq = 1.0
    if flip: sq = abs(math.cos((t - 1.0) / 0.3 * math.pi))
    p.cr.save(); p.cr.translate(cx, cy + dy + 40); p.cr.scale(1, max(0.05, sq))
    p.wash([(-80, -50), (80, -50), (80, 36), (-80, 36)], (0.15, 0.15, 0.2), 0.95)
    p.cr.set_source_rgba(1, 1, 1, 0.25); p.cr.rectangle(-80, -8, 160, 3); p.cr.fill()
    p.text(label if not (flip and t - 1.0 < 0.15) else '10:19', 0, 22, 60, (1, 1, 1), anchor='c'); p.cr.restore()
    up = direction(t) > 0
    arrow(p, cx, cy + dy + 170, up, 50, RED if up else (0.20, 0.35, 0.75), 9)
    p.text('UP' if up else 'DOWN', cx, cy + dy + 270, 50, RED if up else (0.20, 0.35, 0.75), anchor='c')


def notes(p, t, off):
    """handwritten margin notes appear by the escalator at the camera height when spoken"""
    fade = 1 - ease((t - 12.6) / 0.4)
    if fade <= 0 and t < 17.9: return
    def at_screen(t0, dx, dyy, txt, size, col, rot=0.0, d=0.4):
        a = ease((t - t0) / d) * fade
        if a > 0:
            p.cr.select_font_face(FONT); p.cr.set_font_size(size); tw = p.cr.text_extents(txt).x_advance
            p.wash([(dx - 16, dyy - size * 0.85), (dx + tw + 16, dyy - size * 0.8), (dx + tw + 14, dyy + size * 0.3), (dx - 14, dyy + size * 0.25)], (0.99, 0.97, 0.92), 0.92 * a)
            p.text(txt, dx, dyy, size, col, a, rot=rot)
    at_screen(4.7, 170, 700, '800 m long', 64, INK, -0.04)
    at_screen(6.0, 170, 790, '135 m up', 64, INK, -0.04)
    if t > 6.0 and fade > 0.5: arrow(p, 470, 760, True, 40, INK, 5)
    if t > 7.8 and fade > 0:                                  # FREE stamp
        u = ease((t - 7.8) / 0.25) * fade; p.cr.save(); p.cr.translate(300, 930); p.cr.rotate(-0.12); p.cr.scale(1.4 - 0.4 * u, 1.4 - 0.4 * u)
        p.line([(-110, -50), (110, -50), (110, 40), (-110, 40), (-110, -50)], RED, 6, a=u); p.text('FREE', 0, 20, 80, RED, u, anchor='c'); p.cr.restore()
    if 8.4 < t < 12.8:
        at_screen(8.5, 150, 1040, '6-10 am  down', 54, (0.20, 0.35, 0.75))
        at_screen(10.6, 150, 1110, '10:20-midnight  up', 54, RED)
    if t > 17.9:                                              # stairs beside the escalator + a walker counting steps
        u = ease((t - 17.9) / 0.5); sx, sy = 712, 1000
        for k in range(8):
            p.line([(sx + k * 18, sy + k * 22), (sx + k * 18 + 18, sy + k * 22), (sx + k * 18 + 18, sy + k * 22 + 22)], PEN, 4, a=u)
        walk = max(0.0, (t - 18.3)) * 1.6 % 7
        wx, wy = sx + walk * 18 + 9, sy + walk * 22 - 40
        p.circ(wx, wy - 50, 18, PEN, 3.5, fill=(0.99, 0.93, 0.84, u))
        p.line([(wx, wy - 32), (wx, wy + 10)], PEN, 4, a=u)
        sw = math.sin(t * 10) * 12
        p.line([(wx, wy + 10), (wx - 10 + sw, wy + 40)], PEN, 4, a=u); p.line([(wx, wy + 10), (wx + 10 - sw, wy + 40)], PEN, 4, a=u)
        p.line([(wx, wy - 20), (wx - 18, wy)], PEN, 4, a=u); p.line([(wx, wy - 20), (wx + 18, wy - 4)], PEN, 4, a=u)
        n = int(min(782, max(0, (t - 19.3) / 1.5) * 782))
        a8 = ease((t - 19.2) / 0.3)
        if a8 > 0:
            p.wash([(684, 1176), (960, 1180), (958, 1248), (686, 1244)], (0.99, 0.97, 0.92), 0.92 * a8)
            p.text(f'{n} steps', 700, 1230, 60, RED, a8)
        p.text('phew', wx + 30, wy - 70, 40, INK, ease((t - 20.6) / 0.3))


def frame(f, out, mode=None):
    mode = mode or RIDERS
    t = f / FPS; S = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(S); p = Pen(cr, f)
    cy = cam(t); off = cy - CAMY                              # page y at screen top
    pat = cairo.SurfacePattern(paper_surf()); pat.set_extend(cairo.EXTEND_REPEAT)
    m = cairo.Matrix(); m.translate(0, off * 1.0); pat.set_matrix(m); cr.set_source(pat); cr.paint()
    OFFX[0] = camx(t)
    cr.save(); cr.translate(OFFX[0], -off)
    y0, y1 = off, off + H
    pat2 = None
    buildings(p, y0, y1)
    cr.save(); cr.translate(-400, 0); cr.scale(8, 8); cr.set_source_surface(bleed(), 0, 0); cr.paint(); cr.restore()
    streets(p, t); escalator(p, t, y0, y1); riders(p, t, y0, y1, mode)
    cr.restore()
    notes(p, t, off); clock(p, t)
    p.text('Map line: © OpenStreetMap contributors', 170, 1252, 28, (0.35, 0.35, 0.4), 0.8)
    if out.endswith('.png'): S.write_to_png(out)
    else: S.write_to_png(f'{out}/{f:04d}.png')


def job(a): frame(*a)


if __name__ == '__main__':
    out = sys.argv[1]
    if out.endswith('.png'): frame(int(sys.argv[2]), out); sys.exit()
    os.makedirs(out, exist_ok=True)
    fs = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(N)
    with Pool(4) as P: P.map(job, [(f, out) for f in fs], chunksize=8)
