# HK Unlocked long-video drawing kit: colours, text, the traveller "Kit", trains and illustrated sets.
# Everything is drawn in code with cairo (no photos, no AI images). World sets are 2000 x 1000 units, ground at y 820.
import cairo, math, random

INK = (14, 33, 46); TEAL = (11, 79, 92); GOLD = (255, 201, 60); PAPER = (248, 245, 238); RED = (196, 52, 44)
WHITE = (255, 255, 255); SKIN = (241, 203, 168); HAIR = (24, 26, 34); JACKET = (11, 111, 128); PANTS = (38, 52, 78)
GREY = (150, 156, 160); NAVY = (0, 98, 155); GREEN = (96, 150, 110)
SEPIA = dict(bg=(238, 224, 193), ink=(92, 64, 40), mid=(160, 122, 82), lt=(214, 190, 146), acc=(178, 92, 52), sky=(232, 214, 176))
COLOUR = dict(bg=(222, 236, 240), ink=INK, mid=TEAL, lt=(172, 204, 208), acc=RED, sky=(200, 226, 236))


def col(c, rgb, a=1.0):
    c.set_source_rgba(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, a)


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ez(x):
    x = clamp(x); return x * x * (3 - 2 * x)


def eob(x):
    x = clamp(x); s = 1.70158; x -= 1; return x * x * ((s + 1) * x + s) + 1


def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()


def fillr(c, x, y, w, h, r, rgb, a=1.0):
    rrect(c, x, y, w, h, r); col(c, rgb, a); c.fill()


def circ(c, x, y, r, rgb, a=1.0):
    c.new_path(); c.arc(x, y, max(r, 0.1), 0, 2 * math.pi); col(c, rgb, a); c.fill()


def poly(c, pts, rgb, a=1.0):
    c.new_path(); c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.close_path(); col(c, rgb, a); c.fill()


def line(c, x0, y0, x1, y1, w, rgb, a=1.0, cap=cairo.LINE_CAP_ROUND):
    c.new_path(); c.move_to(x0, y0); c.line_to(x1, y1); c.set_line_width(w); c.set_line_cap(cap); col(c, rgb, a); c.stroke()


def vgrad(c, x, y, w, h, stops):
    g = cairo.LinearGradient(0, y, 0, y + h)
    for p, rgb in stops: g.add_color_stop_rgb(p, rgb[0] / 255, rgb[1] / 255, rgb[2] / 255)
    c.rectangle(x, y, w, h); c.set_source(g); c.fill()


# ---------------- text ----------------
def is_cjk(s):
    return any(ord(ch) > 0x2000 and ch not in '’‘“”–—…·' for ch in s)


def setf(c, kind, size, s=''):
    if kind == 'zh' or is_cjk(s): c.select_font_face('Noto Sans CJK HK', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    elif kind == 'black': c.select_font_face('Montserrat Black', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    elif kind == 'reg': c.select_font_face('Montserrat', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    else: c.select_font_face('Montserrat', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(size)


def tw(c, s, kind, size):
    setf(c, kind, size, s); return c.text_extents(s).x_advance


LAYER = 'ui'
LOG = None   # set to a list to record every string drawn (QA: numbers on screen)


def txt(c, s, x, y, kind, size, rgb, a=1.0, align='l'):
    if not s: return 0
    setf(c, kind, size, s); w = c.text_extents(s).x_advance
    x0 = x - w / 2 if align == 'c' else x - w if align == 'r' else x
    if LOG is not None and a > 0.05:
        pts = [c.user_to_device(px, py) for px, py in ((x0, y - size * 0.8), (x0 + w, y + size * 0.2))]
        LOG.append([s, round(pts[0][0]), round(pts[0][1]), round(pts[1][0]), round(pts[1][1]), LAYER])
    c.move_to(x0, y); col(c, rgb, a); c.show_text(s); c.new_path(); return w


def fit(c, s, kind, size, maxw, minsize=18):
    while size > minsize and tw(c, s, kind, size) > maxw: size -= 2
    return size


def wrap(c, s, kind, size, maxw):
    if is_cjk(s) and kind == 'zh':
        out, cur = [], ''
        import re as _re
        for ch in _re.findall(r"[A-Za-z0-9$¥.,:%'·\-]+|.", s):
            if tw(c, cur + ch, kind, size) > maxw and cur:
                if ch in '，。、：；！？」）': cur += ch; out.append(cur); cur = ''; continue
                out.append(cur); cur = ch
            else: cur += ch
        if cur: out.append(cur)
        return out
    out, cur = [], ''
    for w in s.split():
        t = (cur + ' ' + w).strip()
        if tw(c, t, kind, size) > maxw and cur: out.append(cur); cur = w
        else: cur = t
    if cur: out.append(cur)
    return out


# ---------------- the traveller: Kit ----------------
def kit(c, x, y, s, pose, t, flip=False):
    """feet at (x, y); about 410 units tall at s=1. Flat style, no outlines."""
    c.save(); c.translate(x, y); c.scale(-s if flip else s, s)
    walk = pose == 'walk'; run = pose == 'run'
    ph = t * 2 * math.pi * (1.5 if walk else 2.6 if run else 0)
    sw = math.sin(ph) * (24 if walk else 36 if run else 0)
    sit = pose in ('sit', 'eat')
    bob = 0 if (walk or run) else math.sin(t * 2 * math.pi * 0.55) * 3
    bob += -abs(math.cos(ph)) * 6 if (walk or run) else 0
    lean = 0.12 if run else 0
    # shadow
    c.save(); c.scale(1, 0.18); circ(c, 0, 0, 70, (0, 0, 0), 0.16); c.restore()
    c.translate(0, bob)
    hip = -175 if not sit else -150
    # legs
    if sit:
        for dx in (-16, 16):
            line(c, dx, hip, dx + 60, hip + 4, 26, PANTS); line(c, dx + 60, hip + 4, dx + 62, -14, 24, PANTS)
            fillr(c, dx + 46, -22, 40, 18, 8, INK)
    else:
        for dx, a in ((-15, sw), (15, -sw)):
            fx = dx + math.sin(math.radians(a)) * 170; fy = hip + math.cos(math.radians(a)) * 170
            line(c, dx, hip, fx, fy - 4, 26, PANTS); fillr(c, fx - 18, fy - 14, 40, 18, 8, INK)
    c.rotate(lean)
    # backpack peeking
    fillr(c, -66, -318, 26, 118, 12, (214, 160, 40))
    # torso
    fillr(c, -48, -330, 96, 168, 30, JACKET)
    line(c, 0, -318, 0, -168, 3, (6, 80, 94))
    for sx in (-30, 30): line(c, sx, -326, sx * 1.1, -240, 9, GOLD)
    # arms (shoulder -> hand); poses
    sh = [(-46, -312), (46, -312)]
    tt = t * 2 * math.pi
    hands = {'stand': [(-60, -200 + bob), (60, -200 - bob)],
             'walk': [(-50 - sw * 0.8, -195), (50 + sw * 0.8, -195)], 'run': [(-70 - sw, -230), (70 + sw, -230)],
             'wave': [(-60, -200), (95 + 18 * math.sin(tt * 1.8), -430)], 'look': [(-60, -200), (34, -402)],
             'phone': [(-60, -200), (34, -380)], 'photo': [(-28, -392), (28, -392)],
             'eat': [(-50, -230), (22, -330 - 30 * max(0, math.sin(tt * 0.9)))], 'shock': [(-46, -372), (46, -372)],
             'panic': [(-48, -376), (48, -376)], 'cheer': [(-100, -470), (100, -470)], 'ticket': [(-60, -200), (88, -420)],
             'tap': [(-60, -200), (130, -262)], 'wink': [(-60, -200), (80, -300)], 'sit': [(-40, -190), (40, -190)],
             'sleep': [(-58, -205), (58, -205)]}
    hd = hands.get(pose, hands['stand'])
    for (sx, sy), (hx, hy) in zip(sh, hd):
        mx, my = (sx + hx) / 2 + (8 if hx > 0 else -8), (sy + hy) / 2 + 10
        c.new_path(); c.move_to(sx, sy); c.curve_to(mx, my, mx, my, hx, hy); c.set_line_width(22); c.set_line_cap(cairo.LINE_CAP_ROUND)
        col(c, JACKET); c.stroke(); circ(c, hx, hy, 13, SKIN)
    # props
    if pose in ('phone',): fillr(c, 22, -418, 26, 46, 5, INK); fillr(c, 25, -414, 20, 36, 3, (120, 210, 230))
    if pose == 'photo': fillr(c, -40, -420, 80, 44, 6, INK); fillr(c, -34, -415, 68, 34, 3, (150, 200, 220))
    if pose == 'ticket': fillr(c, 70, -470, 64, 40, 5, GOLD); line(c, 80, -455, 122, -455, 3, INK)
    if pose == 'tap': fillr(c, 128, -284, 46, 30, 4, (230, 230, 235)); fillr(c, 128, -276, 46, 6, 0, NAVY)
    if pose == 'eat': line(c, 20, -330 - 30 * max(0, math.sin(tt * 0.9)), 60, -380, 4, (120, 80, 40))
    if pose == 'wink': fillr(c, 70, -322, 22, 30, 8, SKIN); fillr(c, 76, -342, 10, 22, 5, SKIN)
    # head
    hy = -392
    c.save(); c.translate(0, hy)
    if pose == 'look': c.rotate(-0.08)
    if pose == 'sleep': c.rotate(0.18)
    circ(c, 0, 0, 56, SKIN)
    # hair (bob + fringe)
    c.new_path(); c.arc(0, -6, 60, math.pi * 0.98, math.pi * 2.02); c.line_to(60, 24); c.curve_to(56, 40, 46, 44, 44, 30)
    c.line_to(40, -10); c.curve_to(10, -26, -20, -18, -38, -6); c.line_to(-44, 30); c.curve_to(-46, 44, -58, 40, -60, 24); c.close_path()
    col(c, HAIR); c.fill()
    circ(c, -30, 18, 9, (240, 150, 140), 0.55); circ(c, 30, 18, 9, (240, 150, 140), 0.55)
    blink = (t % 3.7) < 0.13 or pose == 'sleep'
    for ex in (-19, 19):
        if blink or (pose == 'wink' and ex > 0): line(c, ex - 7, 6, ex + 7, 6, 4, INK)
        else: circ(c, ex, 4, 6.5, INK); circ(c, ex + 2, 2, 2, WHITE)
    if pose in ('shock', 'panic'):
        circ(c, 0, 30, 9, (110, 40, 40))
    elif pose == 'cheer':
        c.new_path(); c.arc(0, 24, 15, 0, math.pi); c.close_path(); col(c, (110, 40, 40)); c.fill()
    elif pose == 'eat' and math.sin(tt * 0.9) > 0.3:
        circ(c, 0, 28, 8, (110, 40, 40))
    else:
        c.new_path(); c.arc(0, 18, 13, 0.15 * math.pi, 0.85 * math.pi); c.set_line_width(4.5); col(c, INK); c.stroke()
    c.restore()
    if pose == 'panic':
        for k in range(2):
            ph2 = (t * 1.3 + k * 0.5) % 1
            c.save(); c.translate(64 + k * 14, hy - 40 + ph2 * 60); circ(c, 0, 0, 7, (120, 190, 230), 1 - ph2); c.restore()
    if pose == 'sleep':
        for k in range(3):
            ph2 = (t * 0.5 + k / 3) % 1
            txt(c, 'z', 60 + ph2 * 50, hy - 60 - ph2 * 90, 'black', 30 + 20 * ph2, INK, 1 - ph2)
    c.restore()


# ---------------- trains ----------------
def wheel(c, x, y, r, ang, rgb, spokes=True):
    circ(c, x, y, r, rgb); circ(c, x, y, r * 0.72, mix(rgb, (255, 255, 255), 0.25))
    if spokes:
        for k in range(6):
            a = ang + k * math.pi / 3
            line(c, x, y, x + math.cos(a) * r * 0.7, y + math.sin(a) * r * 0.7, 3, rgb)
    circ(c, x, y, r * 0.2, rgb)


def steam_train(c, x, y, s, pal, t, smoke=True):
    """loco facing right, rails at y. about 900 x 260 at s=1 (loco + 2 carriages)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    ink, mid, lt = pal['ink'], pal['mid'], pal['lt']
    for k in range(2):
        cx = -620 + k * 300
        fillr(c, cx, -190, 280, 150, 10, mid); fillr(c, cx - 6, -204, 292, 20, 8, ink)
        for w in range(4): fillr(c, cx + 20 + w * 64, -168, 44, 50, 4, lt)
        wheel(c, cx + 50, -26, 26, -t * 6, ink, False); wheel(c, cx + 230, -26, 26, -t * 6, ink, False)
    fillr(c, -40, -150, 300, 100, 30, ink)        # boiler
    fillr(c, -60, -230, 110, 190, 6, mid)         # cab
    fillr(c, -50, -214, 50, 46, 4, lt)
    fillr(c, 180, -230, 34, 86, 4, ink)           # chimney
    fillr(c, 170, -240, 54, 18, 4, ink)
    fillr(c, 90, -186, 40, 40, 14, ink)           # dome
    poly(c, [(260, -50), (300, -20), (240, -20)], ink)
    for wx in (-10, 80, 170): wheel(c, wx, -34, 34, -t * 5, ink)
    line(c, -10, -34, 170, -34, 6, lt)
    if smoke:
        for k in range(7):
            ph = (t * 0.55 + k / 7) % 1
            circ(c, 197 - ph * 260, -260 - ph * 200, 22 + ph * 60, lt, 0.75 * (1 - ph))
    c.restore()


def hsr_train(c, x, y, s, t, livery=RED, length=1100):
    """streamlined white train facing right, nose tip at x, rails at y."""
    c.save(); c.translate(x, y); c.scale(s, s)
    L = length
    c.new_path(); c.move_to(-L, -40); c.line_to(-L, -190); c.line_to(-250, -190)
    c.curve_to(-120, -190, -20, -120, 0, -58); c.curve_to(4, -46, -6, -40, -30, -40); c.close_path()
    col(c, (246, 248, 250)); c.fill()
    c.new_path(); c.move_to(-L, -96); c.line_to(-70, -96); c.curve_to(-40, -90, -24, -76, -16, -64); c.line_to(-L, -64); c.close_path()
    col(c, livery); c.fill()
    c.new_path(); c.move_to(-260, -170); c.curve_to(-170, -170, -110, -140, -80, -112); c.line_to(-250, -112); c.close_path(); col(c, (30, 40, 56)); c.fill()
    for k in range(int((L - 300) / 70)): fillr(c, -330 - k * 70, -160, 46, 40, 6, (60, 80, 100))
    fillr(c, -L, -48, L - 30, 10, 3, (190, 196, 200))
    for bx in range(int(L / 260)):
        circ(c, -200 - bx * 260, -34, 16, (70, 74, 80)); circ(c, -150 - bx * 260, -34, 16, (70, 74, 80))
    c.restore()


def diesel_loco(c, x, y, s, pal, t):
    c.save(); c.translate(x, y); c.scale(s, s)
    fillr(c, -420, -200, 420, 160, 18, pal['mid']); fillr(c, -420, -120, 420, 22, 0, pal['acc'])
    fillr(c, -60, -186, 50, 50, 6, pal['lt']); fillr(c, -400, -186, 50, 50, 6, pal['lt'])
    for gx in range(5): fillr(c, -320 + gx * 50, -180, 30, 40, 4, pal['ink'], 0.5)
    for wx in (-360, -290, -120, -50): wheel(c, wx, -30, 24, -t * 6, pal['ink'], False)
    c.restore()


def emu_train(c, x, y, s, pal, t):
    c.save(); c.translate(x, y); c.scale(s, s)
    line(c, -900, -300, 300, -300, 3, pal['ink'])
    for k in range(3):
        cx = -900 + k * 330
        fillr(c, cx, -220, 320, 180, 14, (240, 240, 236)); fillr(c, cx, -110, 320, 18, 0, pal['acc'])
        for w in range(4): fillr(c, cx + 22 + w * 74, -196, 50, 56, 5, pal['ink'], 0.75)
        circ(c, cx + 60, -32, 18, (70, 70, 70)); circ(c, cx + 260, -32, 18, (70, 70, 70))
    line(c, -500, -220, -460, -296, 4, pal['ink']); line(c, -420, -220, -460, -296, 4, pal['ink'])
    c.restore()


def rails(c, x0, x1, y, rgb, a=1.0, t=0, speed=0):
    line(c, x0, y, x1, y, 6, rgb, a, cairo.LINE_CAP_BUTT)
    off = (t * speed) % 60
    for k in range(int((x1 - x0) / 60) + 2):
        xx = x0 + k * 60 - off
        if x0 <= xx <= x1: line(c, xx, y + 4, xx + 26, y + 16, 8, rgb, a * 0.5, cairo.LINE_CAP_BUTT)


# ---------------- world helpers ----------------
def tower_block(c, x, w, h, ground, rgb, rnd, night, rows=None):
    fillr(c, x, ground - h, w, h, 4, rgb)
    rows = rows or int(h / 34); cols = max(2, int(w / 30))
    for r in range(rows):
        for k in range(cols):
            wx = x + 10 + k * (w - 20) / cols; wy = ground - h + 14 + r * (h - 20) / rows
            lit = night and rnd.random() < 0.45
            col(c, (255, 214, 140) if lit else mix(rgb, INK, 0.22), 0.95 if lit else 0.6)
            c.rectangle(wx, wy, (w - 20) / cols - 8, (h - 20) / rows - 10); c.fill()


def tree(c, x, y, s, rgb=GREEN):
    fillr(c, x - 8 * s, y - 90 * s, 16 * s, 90 * s, 4, (110, 80, 60))
    for dx, dy, r in ((0, -130, 60), (-40, -100, 44), (42, -104, 46), (0, -170, 40)):
        circ(c, x + dx * s, y + dy * s, r * s, rgb)


def cloud(c, x, y, s, a=0.9, rgb=WHITE):
    for dx, dy, r in ((0, 0, 40), (40, -14, 50), (90, 0, 38), (45, 12, 40)):
        circ(c, x + dx * s, y + dy * s, r * s, rgb, a)


def people(c, rnd, n, x0, x1, ground, t, scale=1.0, a=0.85, palette=None):
    pal = palette or [(120, 140, 160), (170, 130, 120), (100, 120, 110), (150, 150, 170), (190, 170, 130)]
    for k in range(n):
        px = rnd.uniform(x0, x1); h = rnd.uniform(130, 170) * scale; rgb = pal[k % len(pal)]
        sp = rnd.uniform(-30, 30); px = x0 + ((px - x0 + sp * t) % (x1 - x0))
        fillr(c, px - 18 * scale, ground - h, 36 * scale, h * 0.62, 14 * scale, rgb, a)
        circ(c, px, ground - h - 4 * scale, 17 * scale, mix(rgb, (230, 200, 170), 0.5), a)
        line(c, px - 8 * scale, ground - h * 0.4, px - 8 * scale, ground, 10 * scale, mix(rgb, INK, 0.4), a)
        line(c, px + 8 * scale, ground - h * 0.4, px + 8 * scale, ground, 10 * scale, mix(rgb, INK, 0.4), a)


def sky(c, top, bot):
    vgrad(c, -1200, -600, 4400, 1500, [(0, top), (1, bot)])


def ground(c, y, rgb, rgb2=None):
    c.rectangle(-1200, y, 4400, 900); col(c, rgb); c.fill()
    if rgb2:
        for k in range(-20, 60): line(c, k * 90, y + 30, k * 90 - 60, y + 600, 2, rgb2, 0.5)
