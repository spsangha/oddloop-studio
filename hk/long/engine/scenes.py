# Screen-space scenes for both frames: portrait 1080x1920 (Facebook) and landscape 1920x1080 (YouTube).
import math, random
import draw as D
from draw import *
import sets as S


class Lay:
    def __init__(s, fmt):
        s.P = fmt == 'v'
        if s.P:
            s.W, s.H = 1080, 1920; s.art = (0, 0, 1080, 1180); s.safe = (70, 350, 830, 800)
            s.cap = (70, 1166, 830, 234); s.hud = (70, 236, 830, 96)
        else:
            s.W, s.H = 1920, 1080; s.art = (0, 0, 1920, 858); s.safe = (100, 104, 1720, 730)
            s.cap = (100, 872, 1720, 194); s.hud = (60, 14, 1800, 74)


# ---------------- world camera ----------------
def world(c, L, draw_fn, t, d, focus=1000, zoom=0.035):
    ax, ay, aw, ah = L.art
    c.save(); c.rectangle(ax, ay, aw, ah); c.clip()
    base = ah / 1000.0
    z = base * (1 + zoom * ez(t / max(d, 0.1)))
    c.translate(ax + aw / 2, ay + ah * 0.52); c.scale(z, z)
    fx = focus if L.P else 1000 + (focus - 1000) * 0.25
    c.translate(-fx, -520)
    draw_fn(c)
    c.restore()


def kit_scene(c, L, v, t, d, tg, dg):
    name = v.get('set', 'home'); night = v.get('night', False); pose = v.get('pose', 'stand')
    x, y, s = S.KITPOS.get(name, (1000, 820, 1.0))
    if name == 'train' and pose == 'stand': pose = 'sit'
    def fn(cc):
        S.SETS[name](cc, tg, night, dish=v.get('dish', 'dimsum'))
        kpose = pose
        if name == 'food' and pose not in ('eat', 'phone', 'photo', 'wave', 'sit', 'stand'): kpose = 'eat'
        kit(cc, x, y, s, kpose, tg, flip=v.get('flip', False))
        if name == 'food': S.food_table(cc, tg, night, v.get('dish', 'dimsum'))
        if night and name not in ('tower',):
            cc.rectangle(-1500, -800, 5000, 2600); col(cc, (10, 16, 40), 0.28); cc.fill()
    D.LAYER = 'art'; world(c, L, fn, tg, dg, focus=x); D.LAYER = 'ui'


# ---------------- generic cards ----------------
def paper_bg(c, L, t, tint=PAPER):
    ax, ay, aw, ah = L.art
    col(c, tint); c.rectangle(ax, ay, aw, ah); c.fill()
    for k in range(-4, 40):
        xx = ax + k * 90 + (t * 14) % 90
        line(c, xx, ay, xx - 300, ay + ah, 2, mix(tint, INK, 0.06))


def pill(c, x, y, en, zh, size, fg=INK, bg=GOLD, a=1.0, maxw=None):
    if maxw:
        while size > 24 and max(tw(c, en, 'en', size), tw(c, zh, 'zh', size * 0.9) if zh else 0) + size * 1.2 > maxw: size -= 2
    w1 = tw(c, en, 'en', size); w2 = tw(c, zh, 'zh', size * 0.9) if zh else 0
    w = max(w1, w2) + size * 1.2; h = size * (2.5 if zh else 1.5)
    if maxw and w > maxw: w = maxw
    fillr(c, x, y, w, h, size * 0.5, bg, a)
    txt(c, en, x + size * 0.6, y + size * 1.15, 'en', size, fg, a)
    if zh: txt(c, zh, x + size * 0.6, y + size * 2.22, 'zh', size * 0.9, fg, a)
    return w, h


def icon(c, kind, x, y, s, rgb):
    c.save(); c.translate(x, y); c.scale(s, s)
    if kind == 'clock':
        circ(c, 0, 0, 50, rgb); circ(c, 0, 0, 40, WHITE); line(c, 0, 0, 0, -28, 6, rgb); line(c, 0, 0, 20, 8, 6, rgb)
    elif kind == 'train':
        fillr(c, -50, -40, 100, 70, 18, rgb); fillr(c, -38, -28, 76, 26, 6, WHITE); circ(c, -26, 40, 9, rgb); circ(c, 26, 40, 9, rgb)
    elif kind == 'ticket':
        fillr(c, -55, -32, 110, 64, 10, rgb); circ(c, -55, 0, 12, WHITE); circ(c, 55, 0, 12, WHITE); line(c, -20, -16, 30, -16, 6, WHITE); line(c, -20, 8, 14, 8, 6, WHITE)
    elif kind == 'coin':
        circ(c, 0, 0, 50, rgb); circ(c, 0, 0, 38, mix(rgb, WHITE, 0.4)); txt(c, '$', 0, 18, 'black', 50, rgb, align='c')
    elif kind == 'pin':
        c.new_path(); c.arc(0, -16, 36, math.pi * 0.85, math.pi * 2.15); c.line_to(0, 50); c.close_path(); col(c, rgb); c.fill(); circ(c, 0, -16, 14, WHITE)
    elif kind == 'phone':
        fillr(c, -30, -50, 60, 100, 12, rgb); fillr(c, -22, -40, 44, 74, 4, WHITE)
    elif kind == 'shop':
        fillr(c, -50, -10, 100, 56, 6, rgb); poly(c, [(-60, -10), (60, -10), (44, -44), (-44, -44)], rgb); fillr(c, -14, 10, 28, 36, 4, WHITE)
    elif kind == 'card':
        fillr(c, -55, -36, 110, 72, 10, rgb); fillr(c, -55, -18, 110, 14, 0, WHITE); fillr(c, -40, 10, 30, 14, 3, WHITE)
    elif kind == 'book':
        fillr(c, -40, -50, 80, 100, 8, rgb); circ(c, 0, -6, 18, WHITE)
    elif kind == 'cal':
        fillr(c, -48, -40, 96, 86, 10, rgb); fillr(c, -40, -18, 80, 56, 4, WHITE); line(c, -24, -50, -24, -30, 6, rgb); line(c, 24, -50, 24, -30, 6, rgb)
    elif kind == 'fx':
        circ(c, -16, 0, 34, rgb); circ(c, 18, 0, 34, mix(rgb, GOLD, 0.6), 0.9)
    elif kind == 'tick':
        circ(c, 0, 0, 46, rgb); c.new_path(); c.move_to(-22, 0); c.line_to(-6, 18); c.line_to(24, -18); c.set_line_width(10); col(c, WHITE); c.stroke()
    elif kind == 'cross':
        circ(c, 0, 0, 46, RED); line(c, -18, -18, 18, 18, 10, WHITE); line(c, 18, -18, -18, 18, 10, WHITE)
    c.restore()


def num_scene(c, L, v, t, d):
    paper_bg(c, L, t)
    ax, ay, aw, ah = L.art
    p = eob(t / 0.45)
    if L.P:
        cx, cy = 485, 700
    else:
        cx, cy = 820, 470
    c.save(); c.translate(cx + (0 if L.P else 0), cy); c.rotate(t * 0.08)
    for k in range(12):
        a = k * math.pi / 6
        poly(c, [(0, 0), (math.cos(a) * 900, math.sin(a) * 900), (math.cos(a + 0.18) * 900, math.sin(a + 0.18) * 900)], GOLD, 0.16)
    c.restore()
    num = v['num']
    size = fit(c, num, 'black', 230 if L.P else 250, 780 if L.P else 1100, 90)
    c.save(); c.translate(cx, cy); c.scale(p, p)
    txt(c, num, 6, 10, 'black', size, TEAL, 0.25, 'c'); txt(c, num, 0, 0, 'black', size, INK, 1, 'c')
    c.restore()
    a2 = ez((t - 0.3) / 0.4)
    txt(c, v.get('unit', ''), cx, cy + size * 0.42, 'black', size * 0.3, RED, a2, 'c')
    if L.P:
        if not v.get('_nopop'): icon(c, v.get('icon', 'train'), cx, 450, 1.3 * eob((t - 0.1) / 0.4), TEAL)
        fs = fit(c, v['en'], 'en', 50, 800); txt(c, v['en'], cx, 990, 'en', fs, INK, a2, 'c')
        txt(c, v['zh'], cx, 1066, 'zh', 48, TEAL, a2, 'c')
    else:
        icon(c, v.get('icon', 'train'), 1490, 380, 2.4 * eob((t - 0.1) / 0.4), TEAL)
        fs = fit(c, v['en'], 'en', 56, 760); txt(c, v['en'], 1490, 570, 'en', fs, INK, a2, 'c')
        txt(c, v['zh'], 1490, 640, 'zh', 52, TEAL, a2, 'c')


def split_scene(c, L, v, t, d, tg):
    ax, ay, aw, ah = L.art
    ph = v.get('phase', 1)
    if L.P: boxes = [(0, 0, 1080, 590), (0, 590, 1080, 590)]
    else: boxes = [(0, 0, 960, 858), (960, 0, 960, 858)]
    for i, (bx, by, bw, bh) in enumerate(boxes):
        c.save(); c.rectangle(bx, by, bw, bh); c.clip()
        pal = SEPIA if i == 0 else COLOUR
        vgrad(c, bx, by, bw, bh, [(0, pal['sky']), (1, pal['bg'])])
        gf = 0.9 if (L.P and i == 0) else 0.78
        gy = by + bh * gf
        c.save(); c.translate(bx, by)
        for k in range(6):
            hx = (k * 260 - tg * (20 if i == 0 else 90)) % (bw + 400) - 200
            circ(c, hx, bh * gf, 160, mix(pal['lt'], pal['mid'], 0.3), 0.7)
        c.restore()
        c.rectangle(bx, gy, bw, bh); col(c, pal['lt']); c.fill()
        rails(c, bx, bx + bw, gy + 4, pal['ink'], 0.8, tg, 60 if i == 0 else 600)
        sc = (0.52 if L.P else 0.5)
        if L.P and i == 0: sc = 0.42
        if i == 0:
            xx = bx + bw * 0.25 + (tg * 26) % (bw * 0.9)
            steam_train(c, xx, gy, sc, pal, tg)
        else:
            xx = bx + ((tg * 520) % (bw + 1400)) - 200
            hsr_train(c, xx, gy, sc * 1.2, tg)
        dim = 0.0
        if ph == 0 and i == 1: dim = 0.45
        if ph == 2 and i == 0: dim = 0.45
        if dim: c.rectangle(bx, by, bw, bh); col(c, INK, dim); c.fill()
        c.restore()
    line(c, *(0, 590, 1080, 590) if L.P else (960, 0, 960, 858), 8, PAPER)
    # labels
    if L.P:
        pos = [(100, 345), (100, 800)]
    else:
        pos = [(120, 170), (1080, 170)]
    lab = [("1910", "≈1 h 28 min → Lo Wu 羅湖"), ("TODAY 今日", "47 min → Guangzhou South 廣州南")]
    for i, ((x, y), (a, b)) in enumerate(zip(pos, lab)):
        on = ph == 1 or ph == i * 2
        al = 1.0 if on else 0.45
        txt(c, a, x, y, 'black', 92 if L.P else 110, WHITE if i == 1 else (96, 62, 30), al)
        txt(c, a, x, y, 'black', 92 if L.P else 110, INK, al * 0.0)
        if ph != 1 or i == 1 or True:
            w = tw(c, b, 'zh', 40); fillr(c, x - 10, y + 22, w + 30, 64, 14, INK, 0.78 * al)
            txt(c, b, x + 5, y + 68, 'zh', 40, GOLD, al)
    if ph == 1:
        p = eob(t / 0.5)
        c.save(); cx, cy = (540, 590) if L.P else (960, 430); c.translate(cx, cy); c.scale(p, p)
        fillr(c, -260, -110, 520, 220, 40, GOLD); txt(c, '47 MIN', 0, 40, 'black', 120, INK, 1, 'c')
        c.restore()


def chap_scene(c, L, v, t, d, ch, chapters):
    paper_bg(c, L, t, (236, 242, 240))
    ax, ay, aw, ah = L.art
    en, zh = chapters[ch]
    p = eob(t / 0.5)
    if L.P: bx, by, bw, bh = 70, 470, 830, 420
    else: bx, by, bw, bh = 260, 170, 1400, 420
    c.save(); c.translate(0, (1 - p) * 120)
    fillr(c, bx + 10, by + 14, bw, bh, 30, INK, 0.25); fillr(c, bx, by, bw, bh, 30, TEAL)
    fillr(c, bx, by + bh - 70, bw, 70, 0, INK); fillr(c, bx, by + bh - 70, bw * ez(t / max(d, 0.1)), 70, 0, GOLD, 0.9)
    txt(c, f'Chapter {ch}', bx + 50, by + 90, 'en', 46, GOLD)
    fs = fit(c, en, 'black', 96 if L.P else 110, bw - 100, 40)
    txt(c, en, bx + 50, by + 90 + fs * 1.1, 'black', fs, WHITE)
    txt(c, f'第{ch}章 · {zh}', bx + 50, by + 90 + fs * 1.1 + 74, 'zh', 52, (210, 236, 236))
    c.restore()
    # line of stations
    y = by + bh + 150 if L.P else by + bh + 130
    x0, x1 = (100, 870) if L.P else (300, 1620)
    line(c, x0, y, x1, y, 10, INK)
    n = len(chapters)
    for i in range(n):
        xx = x0 + (x1 - x0) * i / (n - 1)
        circ(c, xx, y, 18 if i == ch else 12, GOLD if i <= ch else WHITE); circ(c, xx, y, 6, INK)
    tx = x0 + (x1 - x0) * (max(ch - 1, 0) + ez(t / 0.9)) / (n - 1)
    icon(c, 'train', tx, y - 52, 0.55, RED)


def steps_scene(c, L, v, t, d):
    paper_bg(c, L, t)
    items = v['items']; hi = v.get('hi', 0)
    n = len(items)
    for i, (en, zh, ic) in enumerate(items):
        a = eob((t - 0.15 - i * 0.22) / 0.4)
        on = (i == hi and t > 0.9) or t < 0.9
        sc = 1.0 + (0.06 * ez((t - 0.9) / 0.3) if i == hi else 0)
        if L.P: x, y, w, h = 80, 400 + i * 245, 820, 210
        else: x, y, w, h = 110 + i * 575, 200, 540, 520
        c.save(); c.translate(x + w / 2, y + h / 2); c.scale(sc * a, sc * a); c.translate(-(x + w / 2), -(y + h / 2))
        bg = GOLD if (i == hi and t > 0.9) else WHITE
        fillr(c, x + 8, y + 10, w, h, 28, INK, 0.12); fillr(c, x, y, w, h, 28, bg)
        al = 1.0 if on or i == hi else 0.55
        if L.P:
            icon(c, ic, x + 100, y + h / 2, 1.0, TEAL)
            fs = fit(c, en, 'en', 46, w - 230); txt(c, en, x + 190, y + 92, 'en', fs, INK, al)
            fz = fit(c, zh, 'zh', 42, w - 230); txt(c, zh, x + 190, y + 156, 'zh', fz, TEAL, al)
        else:
            icon(c, ic, x + w / 2, y + 150, 1.5, TEAL)
            for k, ln_ in enumerate(wrap(c, en, 'en', 46, w - 60)[:2]): txt(c, ln_, x + w / 2, y + 310 + k * 56, 'en', 46, INK, al, 'c')
            fz = fit(c, zh, 'zh', 44, w - 60); txt(c, zh, x + w / 2, y + 450, 'zh', fz, TEAL, al, 'c')
        c.restore()


def quiz_scene(c, L, v, t, d, tg):
    paper_bg(c, L, t, (232, 240, 244))
    q_en, q_zh = v['q']; opts = v['opts']; ans = v['ans']; rev = v.get('reveal')
    if L.P:
        fillr(c, 70, 380, 830, 190, 30, TEAL)
        txt(c, 'QUIZ 小測', 110, 440, 'zh', 40, GOLD)
        fs = fit(c, q_en, 'en', 54, 760); txt(c, q_en, 110, 506, 'en', fs, WHITE); txt(c, q_zh, 110, 556, 'zh', 40, (210, 236, 236))
    else:
        fillr(c, 110, 110, 1700, 210, 30, TEAL)
        txt(c, 'QUIZ 小測', 160, 168, 'zh', 40, GOLD)
        fs = fit(c, q_en, 'en', 60, 1600); txt(c, q_en, 160, 238, 'en', fs, WHITE); txt(c, q_zh, 160, 292, 'zh', 40, (210, 236, 236))
    for i, o in enumerate(opts):
        a = eob((t - 0.2 - i * 0.18) / 0.4)
        if L.P: x, y, w, h = 120, 640 + i * 165, 730, 140
        else: x, y, w, h = 160 + i * 560, 400, 500, 260
        good = rev and i == ans; bad = rev and i != ans
        bg = (90, 190, 120) if good else (220, 222, 224) if bad else WHITE
        c.save(); c.translate(x + w / 2, y + h / 2); s = a * (1.08 if good else 1.0); c.scale(s, s); c.translate(-(x + w / 2), -(y + h / 2))
        fillr(c, x + 6, y + 8, w, h, 30, INK, 0.14); fillr(c, x, y, w, h, 30, bg)
        txt(c, 'ABC'[i], x + 40, y + h / 2 + 18, 'black', 50, TEAL if not good else WHITE, 0.6)
        txt(c, o, x + w / 2 + 20, y + h / 2 + 30, 'black', 84 if not L.P else 76, INK if not good else WHITE, 0.4 if bad else 1, 'c')
        if good: icon(c, 'tick', x + w - 60, y + 50, 0.6, INK)
        c.restore()
    if not rev:
        rem = clamp((d - t) / 3.0)
        if t > d - 3.0:
            cx, cy = (850, 1060) if L.P else (1760, 760)
            circ(c, cx, cy, 52, INK); c.new_path(); c.arc(cx, cy, 42, -math.pi / 2, -math.pi / 2 + 2 * math.pi * rem); c.set_line_width(10); col(c, GOLD); c.stroke()


def sec_scene(c, L, v, t, d):
    paper_bg(c, L, t, (230, 238, 236))
    hi = v.get('hi', 'ALL')
    lv = [('G', 'Street 地面', None), ('B1', 'Ticket and ID check 驗票及證件', 'B1'), ('SEC', 'Security 安檢', 'SEC'),
          ('B3', 'Border checks 出入境', 'B3'), ('PL', 'Platforms 月台', 'B4')]
    if L.P: x, y0, w, hh = 80, 410, 820, 116
    else: x, y0, w, hh = 120, 150, 1100, 112
    # glass roof
    c.new_path(); c.move_to(x, y0 + 20); c.curve_to(x + w * 0.3, y0 - 90, x + w * 0.7, y0 - 90, x + w, y0 + 20); c.set_line_width(10); col(c, (120, 180, 170)); c.stroke()
    for k in range(9): line(c, x + w * (0.1 + k * 0.1), y0 - 30 - 30 * math.sin(math.pi * (0.1 + k * 0.1)), x + w * (0.1 + k * 0.1), y0 + 20, 3, (120, 180, 170))
    for i, (code, lab, key) in enumerate(lv):
        y = y0 + 40 + i * hh
        on = (hi == 'ALL') or key == hi
        fillr(c, x, y, w, hh - 16, 18, GOLD if (on and hi != 'ALL') else (210, 222, 220) if i else (190, 210, 200))
        if code in ('B1', 'B3', 'G'): txt(c, code, x + 30, y + hh / 2 + 10, 'black', 44, TEAL)
        fs = fit(c, lab, 'zh', 38, w - 180); txt(c, lab, x + 150, y + hh / 2 + 8, 'zh', fs, INK, 1 if on else 0.55)
    keys = [k for _, _, k in lv]
    tgt = keys.index(hi) if hi in keys else 0
    ky = y0 + 40 + tgt * hh + hh / 2 - 8
    kit_y = y0 + 40 + max(tgt - 1, 0) * hh + (ky - (y0 + 40 + max(tgt - 1, 0) * hh)) * ez(t / 0.8)
    if hi != 'ALL':
        c.save(); c.translate(x + w - 90, kit_y + 50); kit(c, 0, 0, 0.22, 'walk', t); c.restore()
    note = v.get('note')
    if note:
        if L.P: pill(c, 80, y0 + 40 + 5 * hh + 10, note[0], note[1], 44, INK, GOLD, maxw=820)
        else: pill(c, 1270, 300, note[0], note[1], 50, INK, GOLD, maxw=600)
    if not L.P and hi == 'ALL':
        for k in range(3): circ(c, 1500 + k * 90, 600, 30, TEAL, 0.3)


# ---------------- maps (schematic, our own drawing) ----------------
HSR_PTS = [(0.18, 0.80, 'West Kowloon 西九龍'), (0.24, 0.62, 'Futian 福田'), (0.34, 0.50, 'Shenzhen North 深圳北'), (0.58, 0.30, ''), (0.72, 0.16, 'Guangzhou South 廣州南')]


def _poly_at(pts, f):
    seg = [math.dist(pts[i][:2], pts[i + 1][:2]) for i in range(len(pts) - 1)]
    tot = sum(seg); f = clamp(f) * tot
    for i, s in enumerate(seg):
        if f <= s:
            u = f / s if s else 0
            return pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u, i
        f -= s
    return pts[-1][0], pts[-1][1], len(pts) - 2


def map_scene(c, L, v, t, d):
    ax, ay, aw, ah = L.art
    col(c, (196, 222, 230)); c.rectangle(ax, ay, aw, ah); c.fill()
    if L.P: mx, my, mw, mh = 30, 430, 860, 680
    else: mx, my, mw, mh = 360, 90, 1200, 760
    P = lambda u, w_: (mx + u * mw, my + w_ * mh)
    m = v.get('m')
    land = (236, 230, 210)
    if m in ('hsr', 'gz'):
        poly(c, [P(-0.5, -0.5), P(1.5, -0.5), P(1.5, 0.62), P(0.9, 0.66), P(0.62, 0.58), P(0.5, 0.75), P(0.40, 0.70), P(0.30, 0.86), P(0.1, 0.9), P(-0.5, 0.88)], land)
        poly(c, [P(0.12, 0.84), P(0.26, 0.80), P(0.30, 0.92), P(0.14, 0.95)], (226, 220, 198))
    if m == 'hsr':
        c.set_dash([14, 10]); line(c, *P(0.1, 0.70), *P(0.34, 0.72), 4, RED, 0.7); c.set_dash([])
        txt(c, 'Hong Kong 香港', *P(0.06, 0.94), 'zh', 34, INK, 0.8)
        pts = [(P(a, b)[0], P(a, b)[1]) for a, b, _ in HSR_PTS]
        c.new_path(); c.move_to(*pts[0])
        for p_ in pts[1:]: c.line_to(*p_)
        c.set_line_width(12); col(c, INK, 0.25); c.stroke()
        p0, p1 = v.get('prog', [0, 1]); f = p0 + (p1 - p0) * ez(t / max(d, 0.1))
        c.new_path(); c.move_to(*pts[0]); xx, yy, si = _poly_at(pts, f)
        for p_ in pts[1:si + 1]: c.line_to(*p_)
        c.line_to(xx, yy); c.set_line_width(12); col(c, RED); c.stroke()
        for (a, b, nm), p_ in zip(HSR_PTS, pts):
            if not nm: continue
            circ(c, *p_, 16, WHITE); circ(c, *p_, 9, INK)
            fs = 36 if L.P else 34
            if a > 0.6: txt(c, nm, p_[0] - 28, p_[1] + 12, 'zh', fs, INK, 1, 'r')
            else: txt(c, nm, p_[0] + 28, p_[1] + 12, 'zh', fs, INK)
        icon(c, 'train', xx, yy - 50, 0.6, RED)
    elif m == 'gz':
        c.new_path(); c.move_to(*P(-0.2, 0.40)); c.curve_to(*P(0.3, 0.30), *P(0.6, 0.50), *P(1.2, 0.42)); c.set_line_width(34); col(c, (150, 196, 214)); c.stroke()
        txt(c, 'Pearl River 珠江', *P(0.7, 0.52), 'zh', 32, TEAL, 0.8)
        stops = [(0.48, 0.30, 'Beijing Road 北京路'), (0.22, 0.24, 'Chen Clan Hall 陳家祠'), (0.24, 0.40, 'Shamian 沙面'), (0.56, 0.52, 'Canton Tower 廣州塔')]
        south = P(0.40, 0.92)
        if v.get('route') == 'south':
            f = ez(t / max(d * 0.8, 0.1))
            a_, b_ = south, P(0.48, 0.30)
            line(c, *a_, *b_, 12, INK, 0.2); line(c, *a_, a_[0] + (b_[0] - a_[0]) * f, a_[1] + (b_[1] - a_[1]) * f, 12, NAVY)
            for p_, nm in ((south, 'Guangzhou South 廣州南'), (b_, 'Gongyuanqian 公園前')):
                circ(c, *p_, 16, WHITE); circ(c, *p_, 9, INK); txt(c, nm, p_[0] + 28, p_[1] + 12, 'zh', 36, INK)
        else:
            for i, (a, b, nm) in enumerate(stops):
                al = eob((t - 0.2 - i * 0.35) / 0.4)
                p_ = P(a, b)
                if al > 0:
                    c.save(); c.translate(*p_); c.scale(al, al); icon(c, 'pin', 0, -40, 0.9, RED); c.restore()
                    txt(c, nm, p_[0] + 40, p_[1] - 40, 'zh', 34, INK, clamp(al))
                    txt(c, str(i + 1), p_[0], p_[1] - 46, 'black', 30, WHITE, clamp(al), 'c')
        note = v.get('note')
        if note: pill(c, (70 if L.P else 120), (370 if L.P else 700), note[0], note[1], 42, maxw=830)
    elif m == 'china':
        poly(c, [P(-0.5, -0.5), P(0.78, -0.5), P(0.70, 0.05), P(0.82, 0.10), P(0.72, 0.30), P(0.80, 0.42), P(0.70, 0.62), P(0.56, 0.80), P(0.40, 0.92), P(-0.5, 1.2)], land)
        cities = {'hk': (0.40, 0.90, 'Hong Kong 香港'), 'gz': (0.36, 0.84, ''), 'sh': (0.76, 0.46, 'Shanghai 上海'), 'nj': (0.62, 0.34, 'Nanjing South 南京南'), 'qd': (0.72, 0.14, 'Qingdao 青島')}
        f = ez(t / max(d * 0.7, 0.1))
        for a, b, rgb in (('hk', 'qd', RED), ('sh', 'nj', TEAL)):
            p0_, p1_ = P(*cities[a][:2]), P(*cities[b][:2])
            line(c, *p0_, p0_[0] + (p1_[0] - p0_[0]) * f, p0_[1] + (p1_[1] - p0_[1]) * f, 10, rgb)
        line(c, *P(*cities['hk'][:2]), *P(*cities['sh'][:2]), 6, INK, 0.25)
        for k_, (a, b, nm) in cities.items():
            p_ = P(a, b); circ(c, *p_, 15, WHITE); circ(c, *p_, 8, INK)
            if nm and k_ == 'nj': txt(c, nm, p_[0] - 26, p_[1] + 12, 'zh', 36, INK, 1, 'r')
            elif nm and k_ == 'sh': txt(c, nm, p_[0] - 26, p_[1] + 50, 'zh', 36, INK, 1, 'r')
            elif nm and k_ == 'qd': txt(c, nm, p_[0] - 26, p_[1] + 12, 'zh', 36, INK, 1, 'r')
            elif nm: txt(c, nm, p_[0] + 26, p_[1] + 12, 'zh', 36, INK)
    fs = 26
    txt(c, 'Schematic map, not to scale · 示意圖', (90 if L.P else 1360), (1150 if L.P else 840), 'zh', fs, INK, 0.6)


def cmp_scene(c, L, v, t, d):
    if L.P: boxes = [(0, 0, 1080, 590), (0, 590, 1080, 590)]
    else: boxes = [(0, 0, 960, 858), (960, 0, 960, 858)]
    for i, (bx, by, bw, bh) in enumerate(boxes):
        c.save(); c.rectangle(bx, by, bw, bh); c.clip()
        pal = SEPIA if i == 0 else COLOUR
        vgrad(c, bx, by, bw, bh, [(0, pal['sky']), (1, pal['bg'])])
        cx = bx + bw / 2; gy = by + bh * 0.82
        c.rectangle(bx, gy, bw, bh); col(c, pal['lt']); c.fill()
        z = 1 + 0.04 * ez(t / max(d, 0.1))
        c.save(); c.translate(cx, gy); c.scale(z, z)
        if i == 0:
            fillr(c, -40, -380, 80, 380, 4, pal['mid']); poly(c, [(-50, -380), (50, -380), (0, -450)], pal['ink'])
            circ(c, 0, -320, 26, pal['bg']); line(c, 0, -320, 0, -338, 4, pal['ink']); line(c, 0, -320, 12, -316, 4, pal['ink'])
            fillr(c, -380, -170, 320, 170, 6, pal['mid']); fillr(c, 60, -170, 320, 170, 6, pal['mid'])
            for k in range(5): fillr(c, -360 + k * 60, -140, 34, 60, 14, pal['lt'])
            c.new_path(); c.move_to(-600, 40); c.curve_to(-200, 20, 200, 20, 600, 40); c.set_line_width(30); col(c, (160, 170, 160)); c.stroke()
        else:
            c.new_path(); c.move_to(-460, 0); c.curve_to(-300, -360, -60, -200, 40, -330); c.curve_to(160, -440, 340, -200, 460, 0); c.close_path()
            col(c, (120, 180, 160), 0.85); c.fill()
            for k in range(12): line(c, -440 + k * 80, 0, -400 + k * 80 + 40, -300 + abs(k - 6) * 30, 3, WHITE, 0.6)
            hsr_train(c, 300 + ((t * 120) % 200), 0, 0.3, t)
        c.restore(); c.restore()
    line(c, *(0, 590, 1080, 590) if L.P else (960, 0, 960, 858), 8, PAPER)
    labs = [("THEN 當年", "Clock tower, 1915 · 鐘樓"), ("NOW 而家", "West Kowloon · 西九龍")]
    pos = [(90, 400), (90, 990)] if L.P else [(110, 150), (1070, 150)]
    for (x, y), (a, b) in zip(pos, labs):
        pill(c, x, y, a, b, 42, INK, GOLD)
    txt(c, 'ILLUSTRATION · 示意圖', (90 if L.P else 110), (560 if L.P else 820), 'zh', 26, INK, 0.6)


FUT = [('2027', 'Kwu Tung station', '古洞站'), ('2030', 'Hung Shui Kiu station', '洪水橋站'), ('2034', 'Northern Link', '北環線'), ('2035', 'HK-Shenzhen Western Rail Link', '港深西部鐵路')]


def fut_scene(c, L, v, t, d):
    paper_bg(c, L, t, (234, 240, 246))
    hi = v.get('hi', 0)
    if L.P: x0, y0, dy = (110, 580, 145) if v.get('_nopop') else (110, 430, 175)
    else: x0, y0, dy = 220, 150, 165
    line(c, x0, y0 - 30, x0, y0 + dy * 3 + 60, 12, INK, 0.3)
    for i, (yr, en, zh) in enumerate(FUT):
        y = y0 + i * dy
        on = i == hi or hi == 4
        a = eob((t - 0.1) / 0.4) if i == hi else 1.0
        circ(c, x0, y + 30, 26 if on else 16, GOLD if on else WHITE); circ(c, x0, y + 30, 8, INK)
        w = 730 if L.P else (900 if v.get('_nopop') else 1300)
        c.save(); c.translate(x0 + 50, y); c.scale(1, a if i == hi else 1)
        fillr(c, 0, -20, w, dy - 30, 24, TEAL if on else WHITE, 1 if on else 0.8)
        txt(c, yr, 30, 50, 'black', 54, GOLD if on else TEAL)
        fs = fit(c, en, 'en', 40, w - 330); txt(c, en, 210, 36, 'en', fs, WHITE if on else INK)
        txt(c, zh, 210, 88, 'zh', 38, (210, 236, 236) if on else TEAL)
        c.restore()
        if on and i == hi:
            # little crane
            cx = x0 + 50 + w - 70
            line(c, cx, y + 110, cx, y - 10, 6, GOLD); line(c, cx - 50, y - 6, cx + 30, y - 6, 6, GOLD)
            line(c, cx - 40, y - 6, cx - 40, y + 20 + 12 * math.sin(t * 2), 2, WHITE)
    txt(c, 'Government target dates · 政府目標日期', (90 if L.P else 220), (1150 if L.P else 840), 'zh', 26, INK, 0.6)


def bill_scene(c, L, v, t, d, rows, budget):
    paper_bg(c, L, t, (236, 232, 224))
    if L.P: x, y, w, rh = 110, 360, 780, 82
    else: x, y, w, rh = 560, 96, 800, 70
    up = ez(t / 0.5)
    h = 110 + len(rows) * rh + 270
    c.save(); c.translate(0, (1 - up) * 300)
    fillr(c, x + 10, y + 14, w, h, 10, INK, 0.15); fillr(c, x, y, w, h, 10, WHITE)
    for k in range(int(w / 40)): poly(c, [(x + k * 40, y + h), (x + k * 40 + 20, y + h + 18), (x + k * 40 + 40, y + h)], WHITE)
    txt(c, "KIT'S DAY · 阿Kit一日開支", x + w / 2, y + 66, 'zh', 40, TEAL, 1, 'c')
    line(c, x + 30, y + 96, x + w - 30, y + 96, 2, INK, 0.3)
    stagger = 0.0 if v.get('total') else (d - 1.0) / max(len(rows), 1)
    for i, (en, zh, amt) in enumerate(rows):
        a = 1.0 if v.get('total') else ez((t - 0.4 - i * stagger) / 0.3)
        yy = y + 150 + i * rh
        txt(c, en, x + 40, yy, 'en', 40, INK, a); txt(c, zh, x + 40, yy + 38, 'zh', 30, TEAL, a)
        txt(c, f'HK${amt}', x + w - 40, yy + 10, 'black', 46, INK, a, 'r')
    yy = y + 150 + len(rows) * rh
    if v.get('total'):
        tot = sum(r[2] for r in rows)
        a = ez((t - 0.2) / 0.4)
        line(c, x + 30, yy - 30, x + w - 30, yy - 30, 4, INK, a)
        txt(c, 'Total 總數', x + 40, yy + 30, 'zh', 46, INK, a); txt(c, f'HK${tot}', x + w - 40, yy + 30, 'black', 60, RED, a, 'r')
        a2 = ez((t - 1.2) / 0.4)
        txt(c, 'Budget 預算', x + 40, yy + 92, 'zh', 38, INK, a2); txt(c, f'HK${budget:,}', x + w - 40, yy + 92, 'black', 44, INK, a2, 'r')
        a3 = ez((t - 2.2) / 0.4)
        fillr(c, x + 30, yy + 124, w - 60, 86, 20, (90, 190, 120), a3)
        txt(c, 'Left 仲剩', x + 60, yy + 182, 'zh', 44, WHITE, a3); txt(c, f'HK${budget - tot}', x + w - 60, yy + 184, 'black', 56, WHITE, a3, 'r')
    c.restore()


def end_scene(c, L, v, t, d, tg):
    ph = v.get('phase', 0)
    ax, ay, aw, ah = L.art
    if ph == 0:
        paper_bg(c, L, t, (230, 240, 240))
        cx = 485 if L.P else 960
        p = eob(t / 0.5)
        c.save(); c.translate(cx, 640 if L.P else 380); c.scale(p, p)
        fillr(c, -380, -150, 760, 300, 50, TEAL)
        txt(c, 'HK Unlocked', 0, -20, 'black', 92, WHITE, 1, 'c'); txt(c, 'Every Wednesday · 逢星期三', 0, 70, 'zh', 44, GOLD, 1, 'c')
        c.restore()
        a = ez((t - 0.8) / 0.4)
        fillr(c, cx - 170, (900 if L.P else 640), 340, 96, 48, RED, a); txt(c, 'Follow 追蹤', cx, (962 if L.P else 702), 'zh', 46, WHITE, a, 'c')
        return
    vgrad(c, ax, ay, aw, ah, [(0, (150, 196, 222)), (0.6, (230, 230, 220)), (1, (120, 170, 190))])
    hy = ah * 0.66
    for x0, w, h in ((-100, 120, 300), (60, 90, 420), (180, 140, 260), (360, 100, 360), (500, 160, 300), (700, 110, 460), (850, 140, 320), (1040, 120, 380), (1200, 160, 300), (1400, 120, 420), (1560, 150, 280), (1750, 130, 360)):
        fillr(c, x0, hy - h, w, h, 3, (150, 170, 186))
    vgrad(c, ax, hy, aw, ah - hy, [(0, (90, 150, 176)), (1, (50, 100, 130))])
    for k in range(14): line(c, (k * 160 + tg * 30) % (aw + 200) - 100, hy + 40 + (k % 4) * 40, (k * 160 + tg * 30) % (aw + 200) - 20, hy + 40 + (k % 4) * 40, 4, WHITE, 0.4)
    fx = aw * (0.3 if ph == 1 else 0.3) + (tg * 40 if ph == 2 else tg * 10) % (aw * 0.6)
    fy = hy + 70
    c.save(); c.translate(fx, fy); s = 0.9 if L.P else 1.1; c.scale(s, s)
    poly(c, [(-220, 0), (220, 0), (180, 60), (-180, 60)], (30, 90, 60))
    fillr(c, -200, -30, 400, 34, 6, WHITE); fillr(c, -170, -80, 340, 54, 8, (30, 90, 60))
    for k in range(6): fillr(c, -150 + k * 52, -70, 34, 30, 6, (230, 240, 236))
    fillr(c, -40, -120, 80, 44, 6, WHITE); txt(c, '★', 0, -86, 'zh', 34, RED, 1, 'c')
    c.restore()
    if ph == 1:
        pill(c, (70 if L.P else 110), (380 if L.P else 120), 'Next week: The Star Ferry', '下星期：天星小輪', 52 if L.P else 60, INK, GOLD)
    else:
        pill(c, (70 if L.P else 110), (380 if L.P else 120), 'See you on board', '船上見', 60, INK, GOLD)


# ---------------- timeline (illustrated archive) ----------------
TL_YEARS = ['1898', '1904', '1905', '1910', '1911', '1916', '1938', '1949', '1955', '1979', '1983', '1998', '2007', '2010', '2018', '2023', '2024']


def tl_art(c, art, pal, t, w, h):
    """art plate in local coords (0..w, 0..h)."""
    vgrad(c, 0, 0, w, h, [(0, pal['sky']), (1, pal['bg'])])
    gy = h * 0.78
    c.rectangle(0, gy, w, h); col(c, pal['lt']); c.fill()
    if art in ('deal', 'plan'):
        fillr(c, w * 0.18, h * 0.12, w * 0.64, h * 0.66, 10, (248, 240, 220) if pal is SEPIA else WHITE)
        c.new_path(); c.move_to(w * 0.28, h * 0.66); c.curve_to(w * 0.38, h * 0.5, w * 0.5, h * 0.45, w * 0.7, h * 0.22)
        c.set_line_width(8); c.set_dash([18, 10]); col(c, pal['acc']); c.stroke(); c.set_dash([])
        for (u, v_, nm) in ((0.28, 0.66, 'Kowloon 九龍'), (0.70, 0.22, 'Canton 廣州')):
            circ(c, w * u, h * v_, 12, pal['ink']); txt(c, nm, w * u + 20, h * v_ + 10, 'zh', 30, pal['ink'])
        if art == 'deal':
            circ(c, w * 0.72, h * 0.62, 44, pal['acc'], 0.85); txt(c, '印', w * 0.72, h * 0.62 + 16, 'zh', 44, (248, 240, 220), 1, 'c')
        else:
            for k in range(6): line(c, w * 0.22, h * (0.2 + k * 0.08), w * 0.5, h * (0.2 + k * 0.08), 3, pal['mid'], 0.6)
    elif art == 'tunnel':
        c.new_path(); c.move_to(-10, gy); c.curve_to(w * 0.2, h * 0.1, w * 0.8, h * 0.05, w + 10, gy); c.close_path(); col(c, pal['mid']); c.fill()
        c.new_path(); c.arc(w * 0.5, gy, h * 0.24, math.pi, 0); c.close_path(); col(c, pal['ink']); c.fill()
        rails(c, 0, w, gy + 6, pal['ink'], 0.8)
        for k in range(3):
            px = w * (0.2 + k * 0.08); line(c, px, gy, px, gy - 60, 12, pal['ink']); circ(c, px, gy - 74, 13, pal['ink'])
            line(c, px, gy - 50, px + 30 + 10 * math.sin(t * 3 + k), gy - 80, 5, pal['ink'])
        for k in range(4):
            mx = w * 0.7 + math.sin(t * 2 + k) * 40 + k * 30; my = h * 0.3 + math.cos(t * 3 + k) * 20
            circ(c, mx, my, 5, pal['ink']); line(c, mx - 10, my - 6, mx + 10, my - 6, 2, pal['ink'])
    elif art in ('steam', 'canton'):
        rails(c, 0, w, gy + 6, pal['ink'], 0.8, t, 30)
        if art == 'steam':
            fillr(c, w * 0.62, gy - 150, 300, 150, 6, pal['mid']); poly(c, [(w * 0.6, gy - 150), (w * 0.62 + 320, gy - 150), (w * 0.62 + 280, gy - 200), (w * 0.62 + 20, gy - 200)], pal['ink'])
        else:
            for k in range(5): fillr(c, w * 0.55 + k * 70, gy - 190 - (k % 2) * 40, 60, 190 + (k % 2) * 40, 4, pal['mid'])
            poly(c, [(w * 0.88, gy), (w * 0.95, gy), (w * 0.93, gy - 280), (w * 0.90, gy - 280)], pal['ink'])
        steam_train(c, w * 0.15 + (t * 30) % (w * 0.25), gy, 0.5, pal, t)
    elif art == 'terminus':
        cx = w * 0.5
        fillr(c, cx - 360, gy - 200, 720, 200, 6, pal['mid'])
        for k in range(8): c.new_path(); c.arc(cx - 300 + k * 86, gy - 110, 28, math.pi, 0); c.line_to(cx - 272 + k * 86, gy - 40); c.line_to(cx - 328 + k * 86, gy - 40); c.close_path(); col(c, pal['lt']); c.fill()
        fillr(c, cx + 240, gy - 420, 90, 420, 4, pal['mid']); poly(c, [(cx + 230, gy - 420), (cx + 340, gy - 420), (cx + 285, gy - 500)], pal['ink'])
        circ(c, cx + 285, gy - 360, 28, pal['bg']); line(c, cx + 285, gy - 360, cx + 285 + 18 * math.sin(t), gy - 360 - 18 * math.cos(t), 4, pal['ink'])
        c.new_path(); c.move_to(-10, gy + 60); c.curve_to(w * 0.3, gy + 50, w * 0.7, gy + 50, w + 10, gy + 60); c.set_line_width(40); col(c, (150, 160, 150)); c.stroke()
    elif art == 'war':
        vgrad(c, 0, 0, w, gy, [(0, mix(pal['ink'], pal['sky'], 0.4)), (1, pal['sky'])])
        for k in range(4): cloud(c, w * 0.1 + k * w * 0.25 + math.sin(t * 0.5 + k) * 20, h * 0.2 + (k % 2) * 30, 1.4, 0.7, mix(pal['ink'], pal['bg'], 0.4))
        line(c, 0, gy + 6, w * 0.42, gy + 6, 6, pal['ink']); line(c, w * 0.58, gy + 6, w, gy + 6, 6, pal['ink'])
        line(c, w * 0.42, gy + 6, w * 0.46, gy - 30, 6, pal['ink']); line(c, w * 0.58, gy + 6, w * 0.54, gy - 34, 6, pal['ink'])
    elif art == 'stop':
        rails(c, 0, w, gy + 6, pal['ink'], 0.8)
        fillr(c, w * 0.48, gy - 220, 16, 220, 3, pal['ink']); fillr(c, w * 0.3, gy - 130, w * 0.4, 28, 8, pal['acc'])
        for k in range(5): fillr(c, w * 0.3 + k * w * 0.08 + 10, gy - 130, 24, 28, 0, (248, 240, 220))
        circ(c, w * 0.49, gy - 250, 60, pal['acc']); txt(c, 'STOP', w * 0.49, gy - 236, 'black', 34, (248, 240, 220), 1, 'c')
    elif art == 'diesel':
        rails(c, 0, w, gy + 6, pal['ink'], 0.8, t, 80)
        diesel_loco(c, w * 0.3 + (t * 60) % (w * 0.5), gy, 0.8, pal, t)
    elif art == 'hunghom':
        fillr(c, w * 0.1, gy - 260, w * 0.8, 120, 8, pal['mid']); for_ = None
        for k in range(10): line(c, w * 0.12 + k * w * 0.08, gy - 140, w * 0.12 + k * w * 0.08, gy, 10, pal['ink'], 0.5)
        rails(c, 0, w, gy + 6, pal['ink'], 0.8, t, 80)
        diesel_loco(c, w * 0.45 + (t * 40) % (w * 0.3), gy, 0.7, pal, t)
    elif art == 'electric':
        rails(c, 0, w, gy + 6, pal['ink'], 0.8, t, 160); rails(c, 0, w, gy + 40, pal['ink'], 0.6, t, 160)
        for k in range(5): line(c, w * (0.05 + k * 0.22), gy, w * (0.05 + k * 0.22), gy - 330, 8, pal['ink'])
        emu_train(c, w * 0.6 + (t * 90) % (w * 0.4), gy, 0.62, pal, t)
    elif art == 'bore':
        c.rectangle(0, h * 0.25, w, h); col(c, mix(pal['mid'], pal['ink'], 0.3)); c.fill()
        c.new_path(); c.arc(w * 0.22 + t * 20, h * 0.62, h * 0.24, 0, 2 * math.pi); col(c, pal['bg']); c.fill()
        fillr(c, -40, h * 0.40, w * 0.22 + t * 20 + 40, h * 0.44, 0, pal['bg'])
        c.save(); c.translate(w * 0.22 + t * 20 + h * 0.2, h * 0.62); c.rotate(t * 1.5)
        circ(c, 0, 0, h * 0.2, GOLD)
        for k in range(8): line(c, 0, 0, math.cos(k * math.pi / 4) * h * 0.2, math.sin(k * math.pi / 4) * h * 0.2, 8, pal['ink'])
        c.restore()
        txt(c, '26 km', w * 0.75, h * 0.18, 'black', 64, pal['ink'], 1, 'c')
    elif art in ('hsr', 'colocation', 'debate', 'covid', 'end'):
        c.new_path(); c.move_to(w * 0.05, gy); c.curve_to(w * 0.25, gy - 330, w * 0.5, gy - 200, w * 0.62, gy - 300); c.curve_to(w * 0.8, gy - 390, w * 0.9, gy - 200, w * 0.98, gy); c.close_path()
        col(c, (130, 186, 166), 0.9); c.fill()
        for k in range(10): line(c, w * (0.08 + k * 0.09), gy, w * (0.1 + k * 0.09), gy - 240 + abs(k - 5) * 22, 3, WHITE, 0.6)
        if art == 'hsr':
            hsr_train(c, w * 0.3 + (t * 160) % (w * 0.75), gy + 4, 0.55, t)
        elif art == 'colocation':
            for i_, (nm, rgb) in enumerate((('Hong Kong 香港', TEAL), ('Mainland 內地', RED))):
                bx = w * (0.18 + i_ * 0.38); fillr(c, bx, gy - 150, w * 0.26, 150, 12, rgb, 0.95)
                txt(c, nm, bx + w * 0.13, gy - 60, 'zh', 34, WHITE, 1, 'c')
        elif art == 'debate':
            for i_ in range(2):
                bx = w * (0.18 + i_ * 0.44); fillr(c, bx, h * 0.12 + i_ * 30, w * 0.3, h * 0.24, 30, WHITE)
                poly(c, [(bx + 60, h * 0.36 + i_ * 30), (bx + 100, h * 0.36 + i_ * 30), (bx + 50, h * 0.42 + i_ * 30)], WHITE)
                for k in range(3): fillr(c, bx + 30, h * 0.16 + i_ * 30 + k * 34, w * 0.3 - 60 - k * 40, 14, 6, mix(INK, WHITE, 0.4))
            line(c, w * 0.5, gy - 20, w * 0.5, gy - 240, 8, INK); line(c, w * 0.36, gy - 200 + 10 * math.sin(t), w * 0.64, gy - 200 - 10 * math.sin(t), 8, INK)
        elif art == 'covid':
            for k in range(6): fillr(c, w * 0.2 + k * w * 0.1, gy - 160, w * 0.06, 160, 8, (150, 156, 162))
            prog = ez((t - 0.8) / 1.2)
            fillr(c, w * 0.15, gy - 100, w * 0.7 * (1 - prog), 26, 8, RED)
            if prog > 0.95: txt(c, 'Reopened 恢復', w * 0.5, gy - 200, 'zh', 48, TEAL, 1, 'c')
        else:
            vgrad(c, 0, 0, w, gy, [(0, (240, 190, 140)), (1, (250, 230, 200))])
            rails(c, 0, w, gy + 6, INK, 0.6)
            emu_train(c, w * 0.6 - (t * 60) % (w * 0.3), gy, 0.5, COLOUR, t)
            c.rectangle(0, 0, w, h); col(c, (250, 220, 180), 0.25 + 0.4 * ez(t / 4)); c.fill()


def tl_scene(c, L, v, t, d, prev_year):
    ax, ay, aw, ah = L.art
    col(c, (30, 40, 50)); c.rectangle(ax, ay, aw, ah); c.fill()
    year = v['year']; pal = SEPIA if int(year) < 1980 else COLOUR
    if L.P: px, py, pw, ph = 70, 520, 830, 480
    else: px, py, pw, ph = 90, 110, 1060, 600
    c.save(); c.rectangle(px, py, pw, ph); c.clip(); c.translate(px, py)
    z = 1 + 0.05 * ez(t / max(d, 0.1)); c.translate(pw / 2, ph / 2); c.scale(z, z); c.translate(-pw / 2, -ph / 2)
    tl_art(c, v.get('art'), pal, t, pw, ph)
    c.restore()
    c.rectangle(px, py, pw, ph); c.set_line_width(10); col(c, (248, 240, 220) if pal is SEPIA else WHITE); c.stroke()
    fillr(c, px + 16, py + ph - 52, 330, 38, 10, INK, 0.7); txt(c, 'ILLUSTRATION · 示意圖', px + 30, py + ph - 24, 'zh', 24, WHITE, 0.9)
    # year + title
    a = ez(t / 0.35)
    if L.P:
        txt(c, year, 70, 470, 'black', 120, GOLD, a)
        fs = fit(c, v['en'], 'en', 48, 430); txt(c, v['en'], 470, 420, 'en', fs, WHITE, a); txt(c, v['zh'], 470, 476, 'zh', fit(c, v['zh'], 'zh', 44, 430), (180, 220, 220), a)
    else:
        txt(c, year, 1200, 300, 'black', 170, GOLD, a)
        fs = fit(c, v['en'], 'en', 56, 640); txt(c, v['en'], 1200, 390, 'en', fs, WHITE, a); txt(c, v['zh'], 1200, 460, 'zh', 50, (180, 220, 220), a)
    # rail-timeline strip
    yrs = TL_YEARS; i_now = yrs.index(year) if year in yrs else 0
    i_prev = yrs.index(prev_year) if prev_year in yrs else i_now
    f = i_prev + (i_now - i_prev) * ez(t / 0.7)
    if L.P: sx0, sx1, sy, span = 80, 890, 1090, 4
    else: sx0, sx1, sy, span = 1200, 1780, 600, 4
    line(c, sx0, sy, sx1, sy, 8, (200, 210, 214), 0.6)
    mid = (sx0 + sx1) / 2; step = (sx1 - sx0) / (2 * span)
    c.save(); c.rectangle(sx0 - 10, sy - 80, sx1 - sx0 + 20, 160); c.clip()
    for i, y_ in enumerate(yrs):
        xx = mid + (i - f) * step
        if xx < sx0 - 60 or xx > sx1 + 60: continue
        on = i == i_now
        circ(c, xx, sy, 16 if on else 10, GOLD if i <= i_now else (120, 130, 140)); circ(c, xx, sy, 5, INK)
        if sx0 + 25 <= xx <= sx1 - 25: txt(c, y_, xx, sy + 50, 'en', 30 if on else 24, GOLD if on else (190, 200, 205), 1 if on else 0.7, 'c')
    c.restore()
    icon(c, 'train', mid, sy - 40, 0.42, RED)
