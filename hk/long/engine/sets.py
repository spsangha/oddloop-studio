# Illustrated world sets (2000 x 1000 units, ground at y 820). Each set(c, t, night) paints far beyond the frame edges.
import math, random
from draw import *

G = 820


def s_home(c, t, night, **k):
    rnd = random.Random(7)
    if night: sky(c, (18, 28, 58), (60, 70, 104)); circ(c, 1500, 160, 40, (240, 236, 210))
    else: sky(c, (150, 196, 222), (238, 232, 214)); circ(c, 1520, 190, 70, (255, 236, 180), 0.9)
    for k_ in range(4): cloud(c, (-200 + k_ * 700 + t * 12) % 2800 - 400, 140 + (k_ % 2) * 60, 1.1, 0.5 if night else 0.85)
    hill = (54, 70, 88) if night else (118, 150, 132)
    c.new_path(); c.move_to(-1200, 640); c.line_to(200, 560); c.line_to(460, 420); c.line_to(560, 380); c.line_to(640, 410)
    c.line_to(760, 470); c.line_to(1100, 520); c.line_to(1500, 470); c.line_to(1900, 540); c.line_to(3200, 600); c.line_to(3200, 900); c.line_to(-1200, 900)
    c.close_path(); col(c, hill); c.fill()
    pal = [(236, 226, 206), (214, 232, 228), (240, 214, 196), (226, 226, 236)]
    for i, (x, w, h) in enumerate(((-500, 220, 520), (-240, 200, 600), (20, 230, 470), (300, 210, 640), (1380, 220, 560), (1640, 240, 620), (1920, 220, 500), (2180, 230, 580))):
        tower_block(c, x, w, h, G, mix(pal[i % 4], (30, 40, 70), 0.55) if night else pal[i % 4], rnd, night)
    ground(c, G, (70, 76, 90) if night else (204, 202, 194))
    for x in range(-600, 2800, 400): tree(c, x + 120, G, 1.0, (40, 70, 60) if night else GREEN)
    line(c, -1200, G + 60, 3200, G + 60, 4, (255, 255, 255), 0.4)


def s_street(c, t, night, **k):
    s_home(c, t, night)
    fillr(c, 1300, 520, 460, 300, 10, (220, 222, 218)); fillr(c, 1270, 480, 520, 60, 14, TEAL)
    txt(c, 'Sha Tin 沙田', 1530, 524, 'zh', 34, WHITE, align='c')
    fillr(c, 1380, 600, 300, 220, 8, (60, 70, 80))
    for k_ in range(5): fillr(c, 1390, 620 + k_ * 40, 280, 14, 2, (120, 130, 140))
    off = (t * 120) % 200
    for x in range(-1200, 3200, 200): line(c, x - off, G + 120, x - off + 90, G + 120, 6, WHITE, 0.6)


def _interior(c, t, night, band, seat, outside_dark, speed=600):
    vgrad(c, -1200, -600, 4400, 1600, [(0, (232, 234, 232)), (1, (206, 210, 210))])
    fillr(c, -1200, 60, 4400, 30, 0, band)
    for wx in range(-800, 3000, 520):
        fillr(c, wx, 230, 380, 300, 26, (40, 50, 60) if outside_dark else (150, 190, 210))
        c.save(); rrect(c, wx, 230, 380, 300, 26); c.clip()
        if outside_dark:
            for k_ in range(6):
                lx = wx + ((k_ * 137 - t * speed) % 520) - 60
                line(c, lx, 300 + k_ * 34, lx + 120, 300 + k_ * 34, 6, (255, 220, 150), 0.6)
        else:
            for k_ in range(5):
                hx = wx + ((k_ * 160 - t * speed * 0.4) % 600) - 100
                circ(c, hx, 520, 120, (110, 150, 120))
        c.restore()
    for px in (640, 1360): line(c, px, 100, px, G, 12, (196, 198, 200))
    line(c, -1200, 120, 3200, 120, 10, (196, 198, 200))
    fillr(c, -1200, 640, 4400, 90, 20, seat); fillr(c, -1200, 600, 4400, 50, 18, mix(seat, WHITE, 0.15))
    ground(c, G, (176, 174, 168))


def s_mtr(c, t, night, **k): _interior(c, t, night, RED, (110, 136, 156), True)


def s_metro(c, t, night, **k): _interior(c, t, night, NAVY, (230, 180, 70), True, 800)


def s_concourse(c, t, night, **k):
    vgrad(c, -1200, -600, 4400, 1500, [(0, (206, 228, 226)), (1, (244, 244, 238))])
    for k_ in range(9):
        c.new_path(); c.move_to(-1200, 60 + k_ * 34); c.curve_to(400, 300 + k_ * 30, 1600, 300 + k_ * 30, 3200, 60 + k_ * 34)
        c.set_line_width(5); col(c, (150, 186, 178), 0.8); c.stroke()
    for k_ in range(-10, 30): line(c, k_ * 120, -100, k_ * 120 + 200, 520, 3, (150, 186, 178), 0.45)
    for k_ in range(4):
        x = -200 + k_ * 700 + math.sin(t * 0.3 + k_) * 20
        poly(c, [(x, 0), (x + 160, 0), (x + 420, G), (x + 200, G)], WHITE, 0.18)
    fillr(c, 1420, 300, 420, 170, 10, INK)
    txt(c, '出發 Departures', 1630, 346, 'zh', 30, GOLD, align='c')
    for r in range(3): fillr(c, 1450, 370 + r * 30, 360 - r * 60, 14, 4, (255, 190, 90), 0.8)
    ground(c, G, (214, 214, 208))
    for gx in range(-400, 2600, 160):
        fillr(c, gx, G - 130, 26, 130, 6, (150, 156, 162)); fillr(c, gx + 4, G - 126, 18, 22, 4, (80, 200, 140))
    people(c, random.Random(3), 9, -300, 2300, G + 40, t, 0.9, 0.7)


def s_train(c, t, night, **k):
    vgrad(c, -1200, -600, 4400, 1600, [(0, (236, 238, 240)), (1, (214, 218, 222))])
    for wx in (-480, 420, 1320):
        fillr(c, wx, 200, 760, 380, 40, (24, 36, 60) if night else (170, 210, 230))
        c.save(); rrect(c, wx, 200, 760, 380, 40); c.clip()
        if night:
            for k_ in range(8):
                lx = wx + ((k_ * 151 - t * 900) % 900) - 70
                circ(c, lx, 420 + (k_ % 3) * 30, 6, (255, 220, 150), 0.8)
        else:
            for layer, (yy, rgb, sp) in enumerate(((420, (140, 170, 160), 60), (470, (110, 150, 120), 220), (520, (150, 180, 110), 700))):
                for k_ in range(8):
                    hx = wx + ((k_ * 200 - t * sp) % 1100) - 160
                    circ(c, hx, yy + 60, 110 - layer * 20, rgb)
            for k_ in range(3):
                px = wx + ((k_ * 400 - t * 900) % 1200) - 200
                line(c, px, 280, px, 600, 6, (90, 100, 110)); line(c, px - 30, 300, px + 30, 300, 4, (90, 100, 110))
        c.restore()
    line(c, -1200, 170, 3200, 170, 14, (190, 194, 198))
    for sx in range(-900, 3000, 300):
        fillr(c, sx, 520, 230, 320, 40, (64, 86, 128)); fillr(c, sx + 30, 530, 170, 70, 20, (238, 238, 240))
    ground(c, G + 40, (150, 150, 156))


def s_gzsouth(c, t, night, **k):
    top, bot = ((24, 30, 54), (70, 76, 100)) if night else ((214, 222, 230), (244, 242, 236))
    vgrad(c, -1200, -600, 4400, 1500, [(0, top), (1, bot)])
    for k_ in range(8):
        c.new_path(); c.arc(1000, 1400, 900 + k_ * 160, math.pi * 1.05, math.pi * 1.95); c.set_line_width(14); col(c, (160, 170, 182) if not night else (90, 100, 130)); c.stroke()
    for cx in (-200, 400, 1600, 2200):
        line(c, cx, 300, cx, G, 34, (190, 196, 204) if not night else (100, 108, 130))
        for a in (-0.5, 0.5): line(c, cx, 320, cx + a * 200, 160, 14, (190, 196, 204) if not night else (100, 108, 130))
    fillr(c, 700, 330, 600, 200, 12, INK)
    txt(c, '廣州南站 Guangzhou South', 1000, 384, 'zh', 34, GOLD, align='c')
    for r in range(3): fillr(c, 740, 410 + r * 34, 520 - r * 80, 16, 4, (255, 190, 90), 0.8)
    ground(c, G, (200, 200, 196) if not night else (90, 92, 104))
    people(c, random.Random(5), 10, -400, 2400, G + 30, t, 0.85, 0.7)


def s_gate(c, t, night, **k):
    vgrad(c, -1200, -600, 4400, 1600, [(0, (226, 232, 236)), (1, (206, 212, 218))])
    fillr(c, -1200, 160, 4400, 50, 0, NAVY)
    txt(c, '地鐵 Metro', 1000, 198, 'zh', 34, WHITE, align='c')
    ground(c, G, (180, 182, 184))
    for gx in range(-600, 2800, 260):
        fillr(c, gx, G - 230, 70, 230, 12, (196, 200, 206)); fillr(c, gx, G - 240, 70, 24, 10, NAVY)
        fillr(c, gx + 70, G - 150, 120, 20, 6, (220, 120, 60), 0.85)
    # wrong reader flashes red twice, then green
    ph = t % 4.0
    rgb = RED if (0.4 < ph < 0.8 or 1.2 < ph < 1.6) else (70, 190, 120) if ph > 2.0 else (140, 150, 160)
    circ(c, 1135, G - 262, 22, rgb)


def s_beijingrd(c, t, night, **k):
    sky(c, (160, 204, 228), (240, 236, 222))
    pal = [(236, 206, 170), (214, 186, 160), (232, 222, 196), (204, 214, 200), (230, 196, 180)]
    for i, x in enumerate(range(-900, 3000, 330)):
        rgb = pal[i % 5]; fillr(c, x, 230, 320, 590, 4, rgb)
        poly(c, [(x - 10, 230), (x + 330, 230), (x + 300, 180), (x + 20, 180)], mix(rgb, INK, 0.25))
        circ(c, x + 160, 196, 26, mix(rgb, INK, 0.25))
        for r in range(2):
            for k_ in range(3): fillr(c, x + 30 + k_ * 95, 270 + r * 130, 70, 90, 30, mix(rgb, INK, 0.35))
        for a in range(3):
            c.new_path(); c.move_to(x + 10 + a * 103, G); c.line_to(x + 10 + a * 103, 640); c.arc(x + 61 + a * 103, 640, 51, math.pi, 0); c.line_to(x + 112 + a * 103, G)
            c.close_path(); col(c, mix(rgb, INK, 0.5)); c.fill()
        line(c, x + 160, 560, x + 160, 600, 3, INK); circ(c, x + 160, 620, 22, RED)
    ground(c, G, (200, 186, 164))
    fillr(c, 520, G + 40, 960, 120, 12, (180, 214, 220), 0.75)
    for k_ in range(5): fillr(c, 540, G + 60 + k_ * 18, 920, 10, 2, mix((150, 110, 70), (220, 190, 140), k_ / 5), 0.8)
    people(c, random.Random(11), 8, -400, 2400, G + 20, t, 0.8, 0.75)


def s_glass(c, t, night, **k):
    sky(c, (170, 210, 230), (240, 236, 222))
    ground(c, 470, (200, 186, 164))
    for k_ in range(11):
        rgb = mix((120, 84, 52), (222, 196, 150), k_ / 10)
        y = 960 - (k_ + 1) * 44
        c.new_path(); c.move_to(-1200, y); 
        for x in range(-1200, 3300, 200): c.line_to(x, y + math.sin(x * 0.01 + k_) * 6)
        c.line_to(3200, y + 44); c.line_to(-1200, y + 44); c.close_path(); col(c, rgb); c.fill()
    fillr(c, -1200, 470, 4400, 12, 0, (190, 230, 240), 0.9)
    for k_ in range(6): line(c, 200 + k_ * 300, 474, 260 + k_ * 300, 474, 4, WHITE, 0.9)
    txt(c, '唐 Tang', 300, 930, 'zh', 34, WHITE)
    txt(c, '民國 Republic', 300, 520, 'zh', 34, INK)


def s_chenclan(c, t, night, **k):
    sky(c, (150, 200, 226), (236, 236, 226))
    for x0, w, h in ((-700, 900, 360), (300, 1400, 420), (1800, 900, 360)):
        fillr(c, x0, G - h, w, h, 4, (150, 156, 160))
        for r in range(int(h / 30)): line(c, x0, G - h + r * 30, x0 + w, G - h + r * 30, 2, (130, 136, 140), 0.6)
        poly(c, [(x0 - 60, G - h), (x0 + w + 60, G - h), (x0 + w - 40, G - h - 120), (x0 + 40, G - h - 120)], (52, 104, 84))
        for r in range(int(w / 26)): line(c, x0 + r * 26, G - h - 118, x0 + r * 26 - 10, G - h, 3, (40, 84, 68), 0.7)
        fillr(c, x0 + 20, G - h - 160, w - 40, 44, 6, (200, 170, 120))
        for k_ in range(int((w - 60) / 46)):
            circ(c, x0 + 50 + k_ * 46, G - h - 166, 14, [(200, 80, 60), (60, 130, 160), (230, 190, 80), (90, 150, 90)][k_ % 4])
    fillr(c, 830, G - 300, 340, 300, 8, (96, 54, 34))
    for dx in (900, 1100): circ(c, dx, G - 150, 8, GOLD)
    for lx in (760, 1240): line(c, lx, G - 420, lx, G - 380, 3, INK); circ(c, lx, G - 350, 30, RED)
    ground(c, G, (196, 190, 180), (170, 164, 154))


def s_shamian(c, t, night, **k):
    sky(c, (160, 206, 230), (240, 238, 226))
    for x0, rgb in ((-700, (236, 222, 190)), (250, (232, 200, 150)), (1250, (240, 232, 214)), (2150, (226, 206, 170))):
        fillr(c, x0, 300, 860, 520, 4, rgb); fillr(c, x0 - 20, 280, 900, 40, 4, mix(rgb, INK, 0.2))
        poly(c, [(x0 + 300, 280), (x0 + 560, 280), (x0 + 430, 210)], mix(rgb, INK, 0.15))
        for k_ in range(6):
            cx = x0 + 60 + k_ * 140
            fillr(c, cx - 14, 340, 28, 480, 6, mix(rgb, WHITE, 0.4))
            if k_ < 5:
                c.new_path(); c.move_to(cx + 30, 560); c.line_to(cx + 30, 420); c.arc(cx + 70, 420, 40, math.pi, 0); c.line_to(cx + 110, 560); c.close_path()
                col(c, mix(rgb, INK, 0.4)); c.fill()
    for tx in (-300, 600, 1500, 2400):
        fillr(c, tx - 30, 500, 60, 320, 20, (110, 86, 64))
        for dx, dy, r in ((0, 420, 200), (-150, 470, 140), (160, 470, 150), (0, 330, 150)): circ(c, tx + dx, dy, r, (60, 110, 70))
        for k_ in range(8): line(c, tx - 140 + k_ * 40, 560, tx - 140 + k_ * 40, 700 + (k_ % 3) * 30, 3, (100, 80, 60), 0.8)
    ground(c, G, (206, 200, 186), (186, 180, 166))


def s_tower(c, t, night, **k):
    sky(c, (74, 76, 130), (246, 168, 112))
    circ(c, 400, 640, 80, (255, 210, 150), 0.8)
    for x0, w, h in ((-900, 180, 300), (-640, 140, 380), (-400, 200, 260), (1500, 160, 340), (1760, 220, 280), (2100, 170, 400), (2400, 200, 300)):
        fillr(c, x0, 700 - h, w, h, 4, (44, 46, 86))
        for r in range(int(h / 40)):
            for kk in range(int(w / 40)):
                if (r * 7 + kk * 3 + x0) % 5 < 2: fillr(c, x0 + 10 + kk * 40, 700 - h + 12 + r * 40, 18, 14, 2, (255, 214, 150), 0.7)
    # Canton Tower: a twisted waist (two ellipses joined by straight lattice lines)
    cx, top, bot = 1100, -260, 700
    glow = 0.5 + 0.5 * math.sin(t * 0.6)
    for k_ in range(20):
        a = k_ / 20 * 2 * math.pi + t * 0.05
        x_top = cx + math.cos(a) * 70; x_bot = cx + math.cos(a + 1.9) * 170
        line(c, x_top, top + 60, x_bot, bot, 3, mix((210, 200, 230), (255, 220, 190), glow), 0.75)
    for k_ in range(12):
        yy = top + 60 + k_ * (bot - top - 60) / 12; f = abs(k_ / 12 - 0.62) * 1.5 + 0.35
        c.save(); c.translate(cx, yy); c.scale(1, 0.16); c.new_path(); c.arc(0, 0, 120 * f, 0, 2 * math.pi); c.restore()
        c.set_line_width(3); col(c, (230, 220, 240), 0.6); c.stroke()
    line(c, cx, top + 60, cx, top - 120, 6, (220, 210, 230))
    vgrad(c, -1200, 700, 4400, 140, [(0, (90, 90, 140)), (1, (60, 62, 100))])
    for k_ in range(10): line(c, -300 + k_ * 260 + math.sin(t + k_) * 20, 740 + (k_ % 3) * 24, -200 + k_ * 260, 740 + (k_ % 3) * 24, 4, (255, 200, 150), 0.5)
    ground(c, G, (70, 70, 96))


def s_food(c, t, night, dish='dimsum', **k):
    wall = (228, 206, 176) if not night else (150, 120, 96)
    vgrad(c, -1200, -600, 4400, 1500, [(0, mix(wall, WHITE, 0.2)), (1, wall)])
    circ(c, 1500, 330, 210, (170, 140, 110)); circ(c, 1500, 330, 190, (170, 210, 170) if not night else (40, 60, 70))
    for k_ in range(5): line(c, 1400 + k_ * 50, 160, 1410 + k_ * 50, 520, 8, (90, 140, 90) if not night else (30, 50, 50))
    for lx in (400, 2300): line(c, lx, -200, lx, 120, 3, INK); circ(c, lx, 160, 44, RED); fillr(c, lx - 30, 196, 60, 12, 3, GOLD)


def food_table(c, t, night, dish):
    """foreground table + dishes (drawn after Kit so it hides the legs)."""
    fillr(c, -1200, 700, 4400, 400, 0, (156, 98, 58) if not night else (110, 70, 44))
    line(c, -1200, 700, 3200, 700, 10, (120, 72, 40))
    if dish == 'dimsum':
        for i, x in enumerate((760, 1000, 1240)):
            c.save(); c.translate(x, 760); c.scale(1, 0.42); circ(c, 0, 0, 110, (210, 170, 110)); circ(c, 0, 0, 92, (236, 206, 150)); c.restore()
            for d in range(3):
                dx = x - 50 + d * 50
                if i % 2 == 0:
                    circ(c, dx, 748, 24, (246, 240, 230)); line(c, dx - 14, 740, dx + 14, 740, 2, (210, 200, 190))
                else:
                    fillr(c, dx - 22, 730, 44, 34, 10, (240, 200, 90)); circ(c, dx, 732, 6, (230, 110, 60))
        fillr(c, 1380, 690, 120, 90, 30, (236, 236, 232)); fillr(c, 1490, 710, 40, 14, 6, (236, 236, 232))
    elif dish == 'noodles':
        c.save(); c.translate(1000, 770); c.scale(1, 0.4); circ(c, 0, 0, 160, WHITE); circ(c, 0, 0, 140, (60, 110, 170)); circ(c, 0, 0, 128, (230, 196, 120)); c.restore()
        for k_ in range(7): line(c, 900 + k_ * 30, 760, 920 + k_ * 30, 790, 4, (250, 220, 140))
        for dx in (-50, 10, 60): circ(c, 1000 + dx, 762, 20, (246, 236, 220))
        for k_ in range(3):
            ph = (t * 0.4 + k_ / 3) % 1
            c.new_path(); c.move_to(960 + k_ * 40, 720 - ph * 120); c.curve_to(940 + k_ * 40, 690 - ph * 120, 980 + k_ * 40, 670 - ph * 120, 960 + k_ * 40, 640 - ph * 120)
            c.set_line_width(5); col(c, WHITE, 0.6 * (1 - ph)); c.stroke()
    else:
        c.save(); c.translate(1000, 770); c.scale(1, 0.42); circ(c, 0, 0, 190, WHITE); c.restore()
        for k_ in range(6):
            fillr(c, 860 + k_ * 44, 730, 40, 64, 10, (150, 70, 30)); fillr(c, 864 + k_ * 44, 734, 32, 18, 8, (200, 120, 60))
        circ(c, 1260, 780, 34, (200, 90, 60)); circ(c, 1260, 780, 26, (230, 150, 70))


SETS = {'home': s_home, 'street': s_street, 'mtr': s_mtr, 'metro': s_metro, 'concourse': s_concourse, 'train': s_train,
        'gzsouth': s_gzsouth, 'gate': s_gate, 'beijingrd': s_beijingrd, 'glass': s_glass, 'chenclan': s_chenclan,
        'shamian': s_shamian, 'tower': s_tower, 'food': s_food}
# where Kit stands in each set (world x, feet y, scale) and the pose override for seating
KITPOS = {'train': (1000, 860, 1.0), 'food': (1000, 840, 1.0), 'glass': (1350, 600, 0.65), 'gzsouth': (1300, 820, 1.0), 'gate': (960, 820, 1.0)}
AMBI = {'home': 'street', 'street': 'street', 'mtr': 'train', 'metro': 'train', 'concourse': 'hall', 'train': 'train',
        'gzsouth': 'hall', 'gate': 'hall', 'beijingrd': 'street', 'glass': 'street', 'chenclan': 'street', 'shamian': 'street',
        'tower': 'street', 'food': 'food'}
