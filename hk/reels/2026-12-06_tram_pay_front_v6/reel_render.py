#!/usr/bin/env python3
"""HK Unlocked 2026-12-06 tram 'board at the back, pay at the front': the unchanged v6 sketch template (sketch hook 0-3 s
from the CC BY-SA photo of tram 120), plus reel-local scenes drawn in code:
  'tram'     a side-view pencil cut-away double-decker tram rolling along a parallax street (far towers slow, shop signs
             faster, kerb posts fastest, wheels turning); a FARE METER over it spins 0 -> 13 km while the fare stays frozen
             at HK$3.30; a gold passenger's dotted footstep trail draws through the tram: back turnstile in, rear stairs up,
             top-deck front seat, front stairs down, tap by the driver, out; then a coin-box close-up where exact coins drop
             and bounce ($2 + $1 + 20c + 10c) under a NO CHANGE stamp; then the route strip Kennedy Town - Shau Kei Wan
  'summary'  full-height end card (x 70-900, y 240-1400) over the dimmed tram, photo credit inside the card
  captions   cut where job lines[i]['cuts'] says, each chunk at full size with its line's Chinese
usage: python3 reel_render.py <reel_dir> [stills t1,t2,...]"""
import os, sys, math
D = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(__file__))
for cand in (os.path.join(D, '..', '..', '_template_v6'), os.path.join(D, '..', '_template_v6'), '/tmp/oddloop-studio/hk/_template_v6'):
    if os.path.exists(os.path.join(cand, 'build.py')): sys.path.insert(0, os.path.abspath(cand)); break
try:
    import fontTools  # noqa: F401  (the sketch look's Patrick Hand cmap check needs it; the CI runner lacks it)
except ImportError:
    import subprocess, site, importlib
    if subprocess.run(['sudo', '-n', 'apt-get', 'install', '-y', '-qq', 'python3-fonttools']).returncode != 0:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--user', '--break-system-packages', 'fonttools'], check=True)
        sys.path.append(site.getusersitepackages())
    importlib.invalidate_caches()
import build as B
import looks as L
import cairo
from PIL import Image, ImageDraw

SK = L.SK; GOLD = L.GOLD; ease = B.ease; rgb = B.rgb
W, H = 1080, 1920
import random
import numpy as np

SK = L.SK; GOLD = L.GOLD; ease = B.ease; rgb = B.rgb
W, H = 1080, 1920
TG = (46, 104, 70)                 # tram green
TX0, TX1 = 110, 890                # tram body
ROOF, UFL, LFL, SKIRT = 478, 772, 1078, 1110   # roof line, upper floor, lower floor, skirt bottom
RAIL = 1150
_cache = {}


def wt(self, word, after=0.0):
    for w in self.words:
        if w[1] >= after - 1e-6 and word.lower().strip(',.:?') in w[0].lower(): return w[1]
    return after


def times(self):
    if 'tm' in _cache: return _cache['tm']
    l = [self.T(f'L{i}') for i in range(1, 8)]
    tm = dict(board=l[1], back=wt(self, 'back', l[1]), ride=wt(self, 'ride', l[1]), flat=l[2], hk=wt(self, 'HK$', l[2]),
              up=l[3], front4=wt(self, 'front', l[3]), view=wt(self, 'view', l[3]),
              stop=l[4], exit=wt(self, 'exit', l[4]), tap=wt(self, 'tap', l[4]), card=wt(self, 'card', l[4]),
              catch=l[5], change=wt(self, 'change', l[5]), exact=wt(self, 'exact', l[5]),
              route=l[6], which=wt(self, 'which', l[6]), end=self.T('end-2.4'))
    _cache['tm'] = tm; return tm


# ---------- motion of the street (the tram stays put, the city slides past) ----------
def speed(self, t):
    tm = times(self); v0 = 230.0
    if t < tm['exit'] - 0.6: return v0
    if t < tm['exit'] + 0.5: return v0 * (1 - ease((t - tm['exit'] + 0.6) / 1.1))
    if t < tm['route'] - 0.1: return 0.0
    return v0 * ease((t - tm['route'] + 0.1) / 0.9)


def offset(self, t):
    if 'off' not in _cache:
        dt = 1 / 120.0; n = int(40 / dt); acc = [0.0]
        for k in range(n): acc.append(acc[-1] + speed(self, k * dt) * dt)
        _cache['off'] = (dt, acc)
    dt, acc = _cache['off']; k = t / dt; i = int(k); i = max(0, min(len(acc) - 2, i)); f = k - i
    return acc[i] + (acc[i + 1] - acc[i]) * f


def pencil(cr, w=3.0, a=0.9, col=None):
    cr.set_source_rgba(*rgb(col or SK['ink'], a)); cr.set_line_width(w); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)


def wob_line(cr, x0, y0, x1, y1, seed=0, amp=1.6):
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 40)); cr.move_to(x0, y0)
    for k in range(1, n + 1):
        u = k / n; cr.line_to(x0 + (x1 - x0) * u + amp * math.sin(seed + k * 1.7), y0 + (y1 - y0) * u + amp * math.cos(seed * 1.3 + k * 2.1))


def paper_layer():
    """paper with grain, a textured sky wash at the top, road hatch and pavement at the bottom (no flat bands)"""
    if 'paper' in _cache: return _cache['paper']
    g = L._grain(H, W, 8)
    pg = np.ones((H, W, 3), np.float32) * np.array(SK['paper'], np.float32) + g[..., None]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nz = (np.sin(xx / 37.0 + yy / 23.0) + np.sin(xx / 13.0 - yy / 41.0) * 0.6 + np.sin((xx + yy) / 7.0) * 0.35)
    sky = np.clip(1 - yy / 470, 0, 1) * (0.55 + 0.12 * nz)
    pg = pg * (1 - sky[..., None]) + np.array(SK['blue'], np.float32) * sky[..., None]
    road = ((yy > RAIL - 10) & (yy < 1300)).astype(np.float32) * (0.35 + 0.08 * nz)
    pg = pg * (1 - road[..., None]) + np.array((150, 150, 158), np.float32) * road[..., None]
    pave = (yy >= 1300).astype(np.float32) * (0.30 + 0.07 * nz)
    pg = pg * (1 - pave[..., None]) + np.array((214, 190, 150), np.float32) * pave[..., None]
    im = Image.fromarray(pg.clip(0, 255).astype(np.uint8)).convert('RGBA')
    s = L.pil2cairo(im); _cache['paper'] = s; return s


def towers():
    if 'tw' in _cache: return _cache['tw']
    r = random.Random(11); far = []; x = 0
    while x < 2400: w_ = r.randint(50, 110); far.append((x, w_, r.randint(120, 330))); x += w_ + r.randint(4, 18)
    mid = []; x = 0
    while x < 2400: w_ = r.randint(90, 150); mid.append((x, w_, r.randint(60, 150), r.random())); x += w_ + r.randint(10, 30)
    _cache['tw'] = (far, mid); return far, mid


def draw_street(self, fr, t):
    cr = fr.cr; s = offset(self, t)
    cr.set_source_surface(paper_layer(), 0, 0); cr.paint()
    far, mid = towers()
    # clouds drifting (own wind + parallax)
    for i, (cx, cy, sp) in enumerate(((180, 90, 14), (560, 50, 9), (900, 140, 11))):
        x = (cx + sp * t - s * 0.03) % (W + 300) - 150
        cr.set_source_rgba(1, 1, 1, 0.85)
        for dx, dy, rr in ((0, 0, 30), (34, -12, 36), (70, 0, 26)): cr.arc(x + dx, cy + dy, rr, 0, 2 * math.pi); cr.fill()
    # far towers (slow), window grid
    sh = (s * 0.18) % 2400
    for x, w_, h_ in far:
        for X in (x - sh, x - sh + 2400):
            if X > W or X + w_ < 0: continue
            cr.set_source_rgba(0.86, 0.87, 0.88, 0.9); cr.rectangle(X, 470 - h_, w_, h_); cr.fill()
            pencil(cr, 2.0, 0.45); cr.rectangle(X, 470 - h_, w_, h_); cr.stroke()
            pencil(cr, 1.0, 0.25)
            for yy in range(int(470 - h_) + 14, 470, 18): cr.move_to(X + 6, yy); cr.line_to(X + w_ - 6, yy)
            cr.stroke()
    # mid shophouses (faster) with blank signboards
    sh = (s * 0.45) % 2400
    for x, w_, h_, c in mid:
        for X in (x - sh, x - sh + 2400):
            if X > W or X + w_ < 0: continue
            cr.set_source_rgba(0.93, 0.88, 0.80, 0.95); cr.rectangle(X, 470 - h_, w_, h_ + 10); cr.fill()
            pencil(cr, 2.4, 0.6); cr.rectangle(X, 470 - h_, w_, h_ + 10); cr.stroke()
            col = (SK['red'], GOLD, SK['teal'], (120, 160, 200))[int(c * 4)]
            cr.set_source_rgba(*rgb(col, 0.8)); cr.rectangle(X + w_ * 0.6, 470 - h_ + 14, 18, h_ - 20); cr.fill()
    # overhead wire
    pencil(cr, 2.0, 0.7); wob_line(cr, 0, 444, W, 446, 4, 0.6); cr.stroke()
    # road: rails, moving lane dashes
    pencil(cr, 4.0, 0.85); cr.move_to(0, RAIL); cr.line_to(W, RAIL); cr.move_to(0, RAIL + 22); cr.line_to(W, RAIL + 22); cr.stroke()
    pencil(cr, 1.4, 0.4)
    for k in range(-1, 30):
        x = k * 40 - (s % 40); cr.move_to(x, RAIL + 4); cr.line_to(x + 8, RAIL + 18)
    cr.stroke()
    cr.set_source_rgba(1, 1, 1, 0.9)
    for k in range(-1, 8):
        x = k * 180 - (s * 1.0 % 180); cr.rectangle(x, 1250, 90, 10)
    cr.fill()
    # kerb, pavement slabs and lamp posts (fastest, foreground)
    pencil(cr, 4, 0.85); cr.move_to(0, 1300); cr.line_to(W, 1300); cr.stroke()
    pencil(cr, 1.4, 0.35); f = (s * 1.25) % 120
    for k in range(-1, 11):
        x = k * 120 - f; cr.move_to(x, 1300); cr.line_to(x - 60, H)
    for yy in range(1380, H, 110): cr.move_to(0, yy); cr.line_to(W, yy)
    cr.stroke()
    for k in range(-1, 3):
        x = k * 620 - ((s * 1.25) % 620) + 300
        pencil(cr, 7, 0.85); cr.move_to(x, 1310); cr.line_to(x, 1560); cr.stroke()
    # pedestrians walking along the pavement (their own pace plus the street sliding past)
    for i, (bx_, sp_, yy_, col) in enumerate(((150, 50, 1640, (90, 120, 160)), (620, -40, 1720, (170, 110, 90)), (900, 30, 1820, (100, 140, 110)))):
        x = (bx_ + sp_ * t - s * 1.25) % (W + 300) - 150
        fig(cr, x, yy_, t * (1 if sp_ > 0 else -1), walking=True, s=1.35, body=col)
    # tram stop sign that arrives with the stop (it slides in with the street)
    tm = times(self); sx = 960 - (offset(self, t) - offset(self, tm['exit'] + 0.5)) * 1.25
    if -200 < sx < W + 100:
        pencil(cr, 6, 0.9); cr.move_to(sx, 1290); cr.line_to(sx, 1180); cr.stroke()
        cr.set_source_rgba(*rgb(TG, 1)); B.rrect(cr, sx - 40, 1130, 80, 60, 10); cr.fill_preserve(); pencil(cr, 3, 0.9); cr.stroke()


# ---------- the tram ----------
def bob(self, t):
    return 1.6 * math.sin(t * 9.0) * min(1.0, speed(self, t) / 230.0)


def win_row(cr, x0, x1, y0, y1, n):
    w = (x1 - x0) / n
    for k in range(n):
        cr.rectangle(x0 + k * w + 6, y0, w - 12, y1 - y0)


def draw_tram(self, fr, t, alpha=1.0):
    cr = fr.cr; tm = times(self); dy = bob(self, t); s = offset(self, t)
    cr.save(); cr.translate(0, dy)
    # trolley pole to the wire
    pencil(cr, 4, 0.9); cr.move_to(560, ROOF - 6); cr.line_to(400, 446); cr.stroke()
    cr.set_source_rgba(*rgb(SK['ink'], 1)); cr.arc(400, 446, 7, 0, 2 * math.pi); cr.fill()
    # body: green frame, cut-away interior on paper (both decks)
    cr.set_source_rgba(*rgb(TG, 1)); B.rrect(cr, TX0, ROOF, TX1 - TX0, SKIRT - ROOF, 26); cr.fill()
    cr.set_source_rgba(*rgb((250, 244, 228), 1))
    cr.rectangle(TX0 + 22, ROOF + 26, TX1 - TX0 - 44, UFL - ROOF - 36); cr.rectangle(TX0 + 22, UFL + 14, TX1 - TX0 - 44, LFL - UFL - 22); cr.fill()
    # interior hatch (wood panelling) so the cut-away is not flat
    pencil(cr, 1.0, 0.18)
    for x in range(TX0 + 30, TX1 - 22, 22):
        cr.move_to(x, ROOF + 30); cr.line_to(x, UFL - 12); cr.move_to(x, UFL + 16); cr.line_to(x, LFL - 10)
    cr.stroke()
    # window frames
    pencil(cr, 3, 0.8, (24, 64, 40)); win_row(cr, TX0 + 30, TX1 - 30, ROOF + 40, ROOF + 150, 8); cr.stroke()
    win_row(cr, TX0 + 120, TX1 - 110, UFL + 26, UFL + 120, 6); cr.stroke()
    # floors, seats
    pencil(cr, 5, 0.9); cr.move_to(TX0 + 22, UFL); cr.line_to(TX1 - 22, UFL); cr.move_to(TX0 + 22, LFL); cr.line_to(TX1 - 22, LFL); cr.stroke()
    seat_t = tm['view']
    for k in range(7):
        x = 300 + k * 72; hot = k == 6 and t >= seat_t
        cr.set_source_rgba(*rgb(GOLD if hot else (176, 132, 84), 1)); cr.rectangle(x, UFL - 60, 46, 14); cr.rectangle(x + 36, UFL - 104, 10, 58); cr.fill()
    for k in range(4):
        x = 330 + k * 90; cr.set_source_rgba(*rgb((176, 132, 84), 1)); cr.rectangle(x, LFL - 56, 60, 12); cr.fill()
    for sx_, fy, col in ((372 + 36, UFL, (120, 130, 150)), (516 + 36, UFL, (170, 110, 110)), (420 + 30, LFL, (110, 140, 120)), (600 + 30, LFL, (140, 120, 160))):
        fig(cr, sx_ - 30, fy - 4, t, walking=False, s=0.82, body=col, sit=True)
    # rear spiral-ish stairs (up) and front stairs (down)
    pencil(cr, 3, 0.85)
    for k in range(8):
        y = LFL - 12 - k * 36; cr.move_to(220 + k * 6, y); cr.line_to(272 + k * 6, y)
        cr.move_to(742 - k * 6, y); cr.line_to(794 - k * 6, y)
    cr.stroke()
    pencil(cr, 2, 0.6); cr.move_to(216, LFL); cr.line_to(262, UFL); cr.move_to(798, LFL); cr.line_to(752, UFL); cr.stroke()
    # rear door with a turnstile, front exit by the driver
    cr.set_source_rgba(*rgb((250, 244, 228), 1)); cr.rectangle(TX0 + 4, UFL + 26, 70, LFL - UFL - 26); cr.rectangle(TX1 - 74, UFL + 26, 70, LFL - UFL - 26); cr.fill()
    ta = 0.0
    if t > tm['back'] + 0.2: ta = ease((t - tm['back'] - 0.2) / 0.5) * math.pi * 2 / 3
    cx, cy = TX0 + 74, LFL - 46
    pencil(cr, 4, 0.95, SK['ink'])
    for k in range(3):
        a = ta + k * 2 * math.pi / 3; cr.move_to(cx, cy); cr.line_to(cx + 34 * math.cos(a), cy + 14 * math.sin(a))
    cr.stroke()
    # driver (seated, faceless) and the fare reader + coin box
    fig(cr, TX1 - 46, LFL - 6, t, walking=False, s=0.62, body=(40, 60, 90))
    rx, ry = TX1 - 92, LFL - 120
    beep = tm['tap'] + 0.35 <= t < tm['tap'] + 1.4
    cr.set_source_rgba(*rgb((60, 200, 110) if beep else (230, 222, 200), 1)); B.rrect(cr, rx, ry, 30, 40, 6); cr.fill_preserve(); pencil(cr, 2.4, 0.9); cr.stroke()
    cr.set_source_rgba(*rgb((150, 150, 158), 1)); cr.rectangle(rx + 2, ry + 50, 26, 34); cr.fill_preserve(); pencil(cr, 2.4, 0.9); cr.stroke()
    # number boxes + headlamp, fender, wheels turning
    cr.set_source_rgba(*rgb((250, 244, 228), 1)); B.rrect(cr, TX1 - 120, ROOF + 6, 90, 30, 6); cr.fill()
    cr.set_source_rgba(*rgb((255, 240, 170), 1)); cr.arc(TX1 - 6, LFL + 6, 12, 0, 2 * math.pi); cr.fill()
    pencil(cr, 4, 0.95); B.rrect(cr, TX0, ROOF, TX1 - TX0, SKIRT - ROOF, 26); cr.stroke()
    cr.set_source_rgba(*rgb((40, 40, 46), 1)); cr.rectangle(TX0 + 40, SKIRT, TX1 - TX0 - 80, 14); cr.fill()
    for wx in (TX0 + 170, TX1 - 170):
        a = s / 26.0
        cr.set_source_rgba(*rgb((70, 70, 78), 1)); cr.arc(wx, RAIL - 18, 26, 0, 2 * math.pi); cr.fill()
        pencil(cr, 3, 0.9, (220, 220, 220))
        for k in range(3): cr.move_to(wx, RAIL - 18); cr.line_to(wx + 22 * math.cos(a + k * 2.094), RAIL - 18 + 22 * math.sin(a + k * 2.094))
        cr.stroke()
    cr.restore()
    return dy


def fig(cr, x, y, t, walking=True, s=1.0, body=None, sit=False):
    """faceless pencil figure; feet at y"""
    ph = t * 8 if walking else 0; sw = 0.45 * math.sin(ph)
    pencil(cr, 4 * s, 0.9)
    hip = (x, y - 44 * s)
    if sit:
        cr.move_to(*hip); cr.line_to(x + 30 * s, y - 40 * s); cr.line_to(x + 30 * s, y); cr.stroke()
    else:
        cr.move_to(*hip); cr.line_to(x + 20 * s * math.sin(sw), y); cr.move_to(*hip); cr.line_to(x - 20 * s * math.sin(sw), y); cr.stroke()
    cr.move_to(*hip); cr.line_to(x, y - 92 * s); cr.stroke()
    cr.set_source_rgba(*rgb(body or GOLD, 1)); B.rrect(cr, x - 13 * s, y - 96 * s, 26 * s, 54 * s, 10 * s); cr.fill()
    pencil(cr, 4 * s, 0.9); cr.move_to(x, y - 86 * s); cr.line_to(x - 18 * s * math.sin(sw), y - 54 * s); cr.move_to(x, y - 86 * s); cr.line_to(x + 18 * s * math.sin(sw) + (14 * s if sit else 0), y - 54 * s); cr.stroke()
    cr.set_source_rgba(0.98, 0.93, 0.85, 1); cr.arc(x, y - 112 * s, 15 * s, 0, 2 * math.pi); cr.fill_preserve(); pencil(cr, 3 * s, 0.9); cr.stroke()


def path_pts(self):
    """the passenger's walk (time, x, y-feet): kerb -> back turnstile -> rear stairs -> top-deck front seat -> front stairs -> reader -> kerb"""
    if 'path' in _cache: return _cache['path']
    tm = times(self)
    P = [(3.0, 40, 1290), (tm['back'] + 0.1, 130, 1290), (tm['back'] + 0.5, 190, LFL), (tm['ride'] + 0.2, 236, LFL),
         (tm['up'], 236, LFL), (tm['up'] + 0.9, 282, UFL), (tm['front4'] + 0.4, 750, UFL), (tm['view'] - 0.1, 760, UFL),
         (tm['exit'] - 0.1, 760, UFL), (tm['exit'] + 0.7, 770, LFL), (tm['tap'] + 0.1, 812, LFL), (tm['tap'] + 1.3, 812, LFL),
         (tm['card'] + 0.45, 880, 1290), (tm['catch'] + 0.6, 1000, 1290)]
    _cache['path'] = P; return P


def pos_at(self, t):
    P = path_pts(self)
    if t <= P[0][0]: return P[0][1], P[0][2], False
    for (a, x0, y0), (b, x1, y1) in zip(P, P[1:]):
        if t < b:
            u = (t - a) / max(1e-3, b - a); return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, (x0, y0) != (x1, y1)
    return P[-1][1], P[-1][2], False


def trail(self, fr, t, dy):
    """dotted footsteps the passenger leaves, drawn in gold-and-ink, fading after 6 s"""
    cr = fr.cr; P = path_pts(self); t0 = P[0][0]; k = 0; tt = t0
    while tt < t:
        x, y, mv = pos_at(self, tt)
        if mv:
            age = t - tt; al = max(0.0, 1 - max(0.0, age - 6) / 2)
            if al > 0:
                side = 6 if k % 2 else -6
                cr.set_source_rgba(*rgb((214, 140, 0), 0.95 * al)); cr.save(); cr.translate(x + side * 0.4, y - 4 + (dy if y < 1200 else 0) + side * 0.5)
                cr.scale(1.0, 0.55); cr.arc(0, 0, 9, 0, 2 * math.pi); cr.restore(); cr.fill(); k += 1
        tt += 0.11


def passenger(self, fr, t, dy):
    tm = times(self); x, y, mv = pos_at(self, t)
    sit = tm['view'] - 0.1 <= t < tm['exit'] - 0.1
    fig(fr.cr, x, y + (dy if y < 1200 else 0), t, walking=mv, s=1.0, sit=sit)


# ---------- type and cards ----------
def stamp_img(txt, col, size=46, rot=-8, kind='black'):
    k = ('stamp', txt, col, size, rot)
    if k not in _cache:
        f = B.font(kind, size); tw = int(f.getlength(txt)) + 36; th = size + 26
        im = Image.new('RGBA', (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((3, 3, tw - 4, th - 4), radius=12, outline=col + (235,), width=6)
        d.text((tw / 2, th / 2), txt, font=f, fill=col + (235,), anchor='mm')
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC); bb = im.getbbox(); im.info['inner'] = (bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]); _cache[k] = im
    return _cache[k]


def card(cr, x, y, w, h, k):
    cr.set_source_rgba(0.2, 0.14, 0.06, 0.2 * k); cr.rectangle(x + 8, y + 12, w, h); cr.fill()
    cr.set_source_rgba(*rgb((253, 250, 242), 0.98 * k)); cr.rectangle(x, y, w, h); cr.fill()
    pencil(cr, 3, 0.8 * k); cr.rectangle(x, y, w, h); cr.stroke()
    cr.set_source_rgba(*rgb(SK['tape'], 0.92 * k)); cr.save(); cr.translate(x + w / 2, y + 4); cr.rotate(math.radians(-2)); cr.rectangle(-80, -20, 160, 38); cr.fill(); cr.restore()


def txt(self, s, size, col, maxw, key=None):
    k = ('hl', s, size, col, maxw)
    if k not in _cache: _cache[k] = self._hl(s, size, col, maxw)
    return _cache[k]


def zh(s, size, col, maxw):
    k = ('zh', s, size, col, maxw)
    if k not in _cache: _cache[k] = B.fit_img(s, 'zh', size, col, maxw)
    return _cache[k]


def meter(self, fr, t, k):
    """FARE METER: km rolls, fare frozen"""
    tm = times(self); cr = fr.cr; x0, y0, w, h = 90, 240, 800, 196
    card(cr, x0, y0, w, h, k)
    km = 13.0 * ease((t - tm['flat']) / 2.4)
    fr.put(txt(self, 'distance', 36, (90, 90, 100), 260), x0 + 34, y0 + 18, k, tag='meter_lab')
    fr.put(zh('路程', 30, SK['teal'], 120), x0 + 200, y0 + 24, k, tag='meter_lab_zh')
    # odometer digits roll (the last digit blurs while it spins)
    s_ = f'{km:4.1f} km'
    fr.put(B.fit_img(s_, 'black', 74, SK['ink'], 340), x0 + 34, y0 + 78, k, tag='meter_km')
    fr.put(txt(self, 'fare', 36, (90, 90, 100), 200), x0 + 470, y0 + 18, k, tag='meter_lab')
    fr.put(zh('車費', 30, SK['teal'], 120), x0 + 560, y0 + 24, k, tag='meter_lab_zh')
    jig = 0.0
    if tm['flat'] < t < tm['flat'] + 2.6: jig = 3 * math.sin(t * 40) * (1 - (t - tm['flat']) / 2.6)
    fr.put(B.fit_img('HK$3.30', 'black', 74, SK['red'], 330), x0 + 470 + jig, y0 + 78, k, tag='meter_fare')
    if t >= tm['hk']:
        u = (t - tm['hk']) / 0.18
        fr.put(stamp_img('FLAT', SK['red'], 40, 8), x0 + w - 90, y0 + h + 34, k * min(1, u + 0.2), anchor='mm', tag='flat_stamp', scale=1.0 + 0.25 * max(0.0, 1 - u))


def route_strip(self, fr, t, k):
    tm = times(self); cr = fr.cr; x0, y0, w, h = 90, 246, 800, 178
    card(cr, x0, y0, w, h, k)
    ax, bx, ly = x0 + 60, x0 + w - 60, y0 + 104
    pencil(cr, 8, 0.85 * k, TG); cr.move_to(ax, ly); cr.line_to(bx, ly); cr.stroke()
    for i in range(13):
        x = ax + (bx - ax) * i / 12; cr.set_source_rgba(*rgb((250, 244, 228), k)); cr.arc(x, ly, 8, 0, 2 * math.pi); cr.fill_preserve(); pencil(cr, 2.4, 0.9 * k); cr.stroke()
    u = ((t - tm['route']) / 3.2) % 1.0; dx = ax + (bx - ax) * u
    cr.set_source_rgba(*rgb(GOLD, k)); B.rrect(cr, dx - 26, ly - 18, 52, 36, 8); cr.fill_preserve(); pencil(cr, 3, 0.9 * k); cr.stroke()
    fr.put(txt(self, 'Kennedy Town', 40, SK['ink'], 330), x0 + 34, y0 + 14, k, tag='route_end')
    fr.put(zh('堅尼地城', 30, SK['teal'], 200), x0 + 34, y0 + 128, k, tag='route_end_zh')
    fr.put(txt(self, 'Shau Kei Wan', 40, SK['ink'], 330), x0 + w - 34, y0 + 14, k, anchor='rt', tag='route_end')
    fr.put(zh('筲箕灣', 30, SK['teal'], 200), x0 + w - 34, y0 + 128, k, anchor='rt', tag='route_end_zh')
    fr.put(txt(self, '13 km', 40, SK['red'], 160), x0 + w / 2, y0 + 120, k, anchor='mt', tag='route_km')


def door_tags(self, fr, t, dy, k):
    tm = times(self)
    if t >= tm['back']:
        u = (t - tm['back']) / 0.18
        fr.put(stamp_img('IN', (30, 120, 70), 44, -6), 150, UFL - 0 + 70 + dy, k * min(1, u + 0.2), anchor='mm', tag='in_tag', scale=1.0 + 0.25 * max(0.0, 1 - u))
    if t >= tm['exit']:
        u = (t - tm['exit']) / 0.18
        fr.put(stamp_img('OUT + PAY', SK['red'], 40, 6), 760, UFL + 70 + dy, k * min(1, u + 0.2), anchor='mm', tag='out_tag', scale=1.0 + 0.25 * max(0.0, 1 - u))
    if tm['view'] <= t < tm['exit']:
        fr.put(txt(self, 'best view', 44, SK['ink'], 260), 820, ROOF + 170 + dy, k * ease((t - tm['view']) / 0.3), anchor='rt', tag='view_tag')
    if tm['tap'] + 0.35 <= t < tm['catch'] + 0.2:
        u = (t - tm['tap'] - 0.35) / 0.18
        fr.put(stamp_img('TAP  HK$3.30', (30, 120, 70), 42, -5), 640, 1210, k * min(1, u + 0.2), anchor='mm', tag='tap_stamp', scale=1.0 + 0.25 * max(0.0, 1 - u))


COINS = [('$2', 58, (200, 200, 205), True), ('$1', 54, (200, 200, 205), False), ('20¢', 44, (222, 180, 70), True), ('10¢', 40, (222, 180, 70), False)]


def coin(cr, x, y, r, col, scal, a=1.0, rot=0.0):
    cr.save(); cr.translate(x, y); cr.rotate(rot)
    if scal:
        n = 12; cr.move_to(r, 0)
        for i in range(1, 2 * n + 1):
            ang = math.pi * i / n; rr = r if i % 2 == 0 else r * 0.92; cr.line_to(rr * math.cos(ang), rr * math.sin(ang))
        cr.close_path()
    else: cr.arc(0, 0, r, 0, 2 * math.pi)
    cr.set_source_rgba(*rgb(col, a)); cr.fill_preserve(); pencil(cr, 3, 0.9 * a); cr.stroke()
    pencil(cr, 1.6, 0.5 * a); cr.arc(0, 0, r * 0.72, 0, 2 * math.pi); cr.stroke(); cr.restore()


def coin_card(self, fr, t, k):
    """close-up of the coin box: exact coins drop in one by one and bounce; NO CHANGE stamp; change slot crossed out"""
    tm = times(self); cr = fr.cr; x0, y0, w, h = 90, 246, 800, 900
    card(cr, x0, y0, w, h, k)
    fr.put(txt(self, 'coin box', 66, SK['ink'], 420), x0 + 46, y0 + 40, k, tag='coin_title')
    fr.put(zh('錢箱', 50, SK['teal'], 200), x0 + w - 46, y0 + 54, k, anchor='rt', tag='coin_title_zh')
    # the box: glass hopper with a slot on top
    bx, by, bw, bh = x0 + 250, y0 + 340, 300, 320
    cr.set_source_rgba(*rgb((210, 214, 220), 0.6 * k)); cr.rectangle(bx, by, bw, bh); cr.fill()
    pencil(cr, 5, 0.9 * k); cr.rectangle(bx, by, bw, bh); cr.stroke()
    pencil(cr, 1.4, 0.3 * k)
    for yy in range(int(by) + 20, int(by + bh), 26): cr.move_to(bx + 10, yy); cr.line_to(bx + 60, yy - 18)
    cr.stroke()
    cr.set_source_rgba(*rgb(SK['ink'], k)); cr.rectangle(bx + bw / 2 - 50, by - 8, 100, 14); cr.fill()
    # coins: fall from the top, pass the slot, bounce on the pile
    t0 = tm['catch'] + 0.2; floor = by + bh - 10
    pile = floor
    for i, (lab, r, col, sc) in enumerate(COINS):
        ts = t0 + i * 0.42; u = t - ts
        if u < 0: continue
        land = pile - r * 0.35; pile -= 18
        g = 2600.0; ystart = y0 + 190; fall = math.sqrt(2 * (land - ystart) / g)
        if u < fall: yc = ystart + 0.5 * g * u * u; xc = bx + bw / 2
        else:
            v = g * fall * 0.32; uu = u - fall; yb = max(0.0, v * uu - 0.5 * g * uu * uu)   # one bounce
            yc = land - yb; xc = bx + bw / 2 + (i - 1.5) * 34 * min(1, uu * 3)
        flat = 1.0 if u < fall else max(0.32, 1 - (u - fall) * 3)
        cr.save(); cr.translate(xc, yc); cr.scale(1, flat); coin(cr, 0, 0, r, col, sc, k, u * 4); cr.restore()
        if u < fall + 0.6:
            fr.put(B.fit_img(lab, 'black', 40, SK['ink'], 120), bx - 30 - 0 if i % 2 == 0 else bx + bw + 30, min(max(yc, by + 40), floor - 40), k * min(1, u * 4), anchor='rm' if i % 2 == 0 else 'lm', tag='coin_lab')
    # sum line
    if t >= t0 + 1.9:
        kk = ease((t - t0 - 1.9) / 0.3) * k
        fr.put(txt(self, '$2 + $1 + 20¢ + 10¢ = HK$3.30', 50, SK['ink'], 700), x0 + w / 2, y0 + 690, kk, anchor='mt', tag='coin_sum')
    if t >= tm['change']:
        u = (t - tm['change']) / 0.18
        fr.put(stamp_img('NO CHANGE', SK['red'], 60, -8), x0 + w / 2, y0 + 220, k * min(1, u + 0.2), anchor='mm', tag='nochange', scale=1.0 + 0.25 * max(0.0, 1 - u))
        fr.put(zh('不設找贖', 44, SK['red'], 300), x0 + w / 2, y0 + 296, k * min(1, u + 0.2), anchor='mt', tag='nochange_zh')
    if t >= tm['exact']:
        fr.put(txt(self, 'exact coins or tap', 50, (30, 120, 70), 600), x0 + w / 2, y0 + 870, k * ease((t - tm['exact']) / 0.3), anchor='mb', tag='coin_exact')


def scene_tram(self, fr, t, sc):
    tm = times(self)
    draw_street(self, fr, t)
    ks = 1.0
    dy = draw_tram(self, fr, t)
    trail(self, fr, t, dy)
    passenger(self, fr, t, dy)
    kc = min(ease((t - tm['catch'] + 0.05) / 0.3), ease((tm['route'] - t) / 0.3))
    door_tags(self, fr, t, dy, 1 - kc)
    if t < tm['route']:
        km_ = 1 - kc
        if km_ > 0.01: meter(self, fr, t, km_)
    else:
        route_strip(self, fr, t, ease((t - tm['route']) / 0.3))
    if kc > 0.01:
        fr.cr.set_source_rgba(*rgb(SK['paper'], 0.45 * kc)); fr.cr.rectangle(0, 0, W, H); fr.cr.fill()
        coin_card(self, fr, t, kc)


def scene_summary(self, fr, t, sc):
    draw_street(self, fr, t); draw_tram(self, fr, t)
    cr = fr.cr; cr.set_source_rgba(*rgb(SK['paper'], 0.35)); cr.rectangle(0, 0, W, H); cr.fill()
    u = t - sc['t0']; k = ease(u / 0.4)
    x0, w, y0, y1 = 70, 830, 240, 1400; h = y1 - y0
    card(cr, x0, y0, w, h, k)
    fr.put(txt(self, sc['title_en'], 84, SK['ink'], 520), x0 + 46, y0 + 40, k, tag='sum_title')
    fr.put(zh(sc['title_zh'], 50, SK['teal'], 260), x0 + w - 36, y0 + 64, k, anchor='rt', tag='sum_title_zh')
    rows = sc['rows']; top = y0 + 190; rh = (h - 190 - 130) / len(rows)
    for i, r in enumerate(rows):
        ry = top + i * rh; kk = ease((u - 0.15 - i * 0.12) / 0.35) * k
        cr.set_source_rgba(*rgb(SK['ink'], 0.15 * kk)); cr.rectangle(x0 + 46, ry - 8, w - 92, 3); cr.fill()
        vi = txt(self, r['value'], 60, SK['red'] if r.get('col') == 'red' else SK['ink'], 330) if r.get('value') else None
        lw = w - 92 - (vi.width + 20 if vi else 0)
        fr.put(txt(self, r['en'], 50, SK['ink'], lw), x0 + 46, ry + 6, kk, tag='sum_row')
        fr.put(zh(r['zh'], 40, SK['teal'], lw), x0 + 46, ry + 72, kk, tag='sum_row_zh')
        if vi: fr.put(vi, x0 + w - 36, ry + rh / 2 - 8, kk, anchor='rm', tag='sum_val')
    ph = self.job['photos'][0]
    line = f"Sketch from photo by {ph['author']}, {ph['licence']}, {ph.get('platform', 'Wikimedia Commons')}"
    fr.put(B.fit_img(line, 'semi', 26, (70, 70, 80), w - 100), x0 + 46, y1 - 70, k, tag='photo_credit', essential=False)


_orig_phrases = B.Reel.build_phrases


def build_phrases(self):
    """caption chunks cut where job lines[i]['cuts'] says; each chunk carries its line's Traditional Chinese"""
    _orig_phrases(self)
    if not any('cuts' in ln for ln in self.job['lines']): return
    keep_from = self.phrases[0][1] if self.phrases else 0
    ws = []; i = 0
    for ln in self.job['lines']:
        toks = ln['text'].split(); seg = self.words[i:i + len(toks)]; i += len(toks); a0 = 0
        for c in ln.get('cuts', []) + [len(toks)]:
            if seg[a0][1] >= keep_from - 1e-3: ws.append((' '.join(toks[a0:c]), seg[a0][1], seg[c - 1][2], ln.get('zh', '')))
            a0 = c
    self.phrases = ws


B.Reel.build_phrases = build_phrases
L.SketchReel.scene_tram = scene_tram
L.SketchReel.scene_summary = scene_summary

if __name__ == '__main__':
    cmd = sys.argv[2] if len(sys.argv) > 2 else 'render'
    R = L.SketchReel(D)
    if cmd == 'stills': R.stills([float(x) for x in sys.argv[3].split(',')])
    else: R.render()
