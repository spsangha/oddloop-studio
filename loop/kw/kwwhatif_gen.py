"""WHAT IF Shorts - painted picture cards (PIL drawing by us, no AI, no real brand, no real banknote).
    python3 kwwhatif_gen.py   -> assets/real/tex/kw_whatif/*.png  (RGBA, transparent background)
Cards: bubble_<icon> (thought bubble, tail bottom-left), icon_<icon>, arrow (white, tinted in Blender), check, map (villages),
note (plain invented banknote face, no number, no portrait), title_whatif.  Icons: chicken, shoes, noodles, pot, tally, hut.
Loaded by kwwhatif.card(img='bubble_chicken', ...)."""
import os, math
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'assets', 'real', 'tex', 'kw_whatif'); os.makedirs(OUT, exist_ok=True)
FB = os.path.join(HERE, '..', 'Montserrat-Black.ttf')
INK = (34, 30, 36, 255); WHITE = (252, 250, 244, 255)


def icon(name, S=600):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = max(6, S // 60)
    def E(b, f): d.ellipse([int(v * S) for v in b], fill=f, outline=INK, width=w)
    def P(pts, f): d.polygon([(int(x * S), int(y * S)) for x, y in pts], fill=f, outline=INK); d.line([(int(x * S), int(y * S)) for x, y in pts + pts[:1]], fill=INK, width=w)
    def R(b, f, r=0.03): d.rounded_rectangle([int(v * S) for v in b], int(r * S), fill=f, outline=INK, width=w)
    if name == 'chicken':
        for x in (0.42, 0.55): d.line([(int(x * S), int(0.74 * S)), (int(x * S), int(0.88 * S))], fill=(230, 140, 30, 255), width=w * 2)
        P([(0.18, 0.40), (0.08, 0.28), (0.20, 0.30), (0.12, 0.18), (0.26, 0.30), (0.30, 0.45)], (240, 236, 226, 255))   # tail
        E((0.18, 0.36, 0.74, 0.80), (246, 242, 232, 255))                                                                  # body
        E((0.56, 0.18, 0.82, 0.46), (246, 242, 232, 255))                                                                  # head
        P([(0.60, 0.20), (0.63, 0.10), (0.67, 0.17), (0.71, 0.08), (0.74, 0.18), (0.78, 0.12), (0.78, 0.22)], (220, 40, 40, 255))  # comb
        P([(0.81, 0.30), (0.93, 0.34), (0.81, 0.38)], (245, 165, 30, 255))                                                 # beak
        E((0.76, 0.38, 0.81, 0.48), (220, 40, 40, 255))                                                                    # wattle
        d.ellipse([int(0.70 * S), int(0.26 * S), int(0.74 * S), int(0.30 * S)], fill=INK)                                  # eye
        P([(0.32, 0.52), (0.58, 0.50), (0.52, 0.66), (0.36, 0.64)], (230, 224, 210, 255))                                   # wing
    elif name == 'shoes':
        for dx in (0.0, 0.14):
            P([(0.10 + dx, 0.70 - dx * 0.6), (0.10 + dx, 0.42 - dx * 0.6), (0.34 + dx, 0.40 - dx * 0.6), (0.44 + dx, 0.54 - dx * 0.6), (0.78 + dx, 0.60 - dx * 0.6),
               (0.80 + dx, 0.70 - dx * 0.6)], (70, 120, 200, 255) if dx else (40, 90, 170, 255))
            R((0.08 + dx, 0.68 - dx * 0.6, 0.82 + dx, 0.75 - dx * 0.6), WHITE, 0.02)
    elif name == 'noodles':
        P([(0.10, 0.50), (0.90, 0.50), (0.76, 0.80), (0.24, 0.80)], (200, 60, 50, 255))
        for k in range(6): d.arc([int((0.18 + 0.1 * k) * S), int(0.36 * S), int((0.34 + 0.1 * k) * S), int(0.62 * S)], 180, 360, fill=(245, 200, 90, 255), width=w * 2)
        d.ellipse([int(0.10 * S), int(0.44 * S), int(0.90 * S), int(0.56 * S)], outline=INK, width=w)
        for y0 in (0.12, 0.20): d.line([(int(0.58 * S), int(0.46 * S)), (int(0.86 * S), int(y0 * S))], fill=(150, 100, 50, 255), width=w * 2)
    elif name == 'pot':
        R((0.18, 0.40, 0.82, 0.80), (120, 128, 140, 255), 0.06); R((0.12, 0.34, 0.88, 0.42), (150, 158, 170, 255), 0.02)
        R((0.44, 0.26, 0.56, 0.34), (90, 90, 100, 255), 0.02)
        for x0, x1 in ((0.06, 0.18), (0.82, 0.94)): R((x0, 0.48, x1, 0.56), (90, 90, 100, 255), 0.02)
    elif name == 'tally':
        P([(0.08, 0.46), (0.92, 0.40), (0.94, 0.54), (0.10, 0.60)], (196, 150, 96, 255))
        for k in range(7):
            x = 0.20 + 0.09 * k; d.line([(int(x * S), int((0.43 - 0.006 * k) * S)), (int((x - 0.02) * S), int((0.59 - 0.006 * k) * S))], fill=INK, width=w)
    elif name == 'hut':
        P([(0.20, 0.50), (0.80, 0.50), (0.80, 0.84), (0.20, 0.84)], (214, 170, 110, 255))
        P([(0.10, 0.52), (0.50, 0.18), (0.90, 0.52)], (160, 110, 60, 255)); R((0.43, 0.62, 0.57, 0.84), (90, 60, 40, 255), 0.01)
    return im


def bubble(name, S=900):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = S // 70
    cx, cy, rx, ry = 0.54 * S, 0.42 * S, 0.34 * S, 0.31 * S
    lobes = [(cx + rx * 0.78 * math.cos(a), cy + ry * 0.78 * math.sin(a)) for a in [2 * math.pi * k / 9 for k in range(9)]]
    for x, y in lobes: d.ellipse([x - 0.15 * S - w, y - 0.15 * S - w, x + 0.15 * S + w, y + 0.15 * S + w], fill=INK)
    d.ellipse([cx - rx * 0.85 - w, cy - ry * 0.85 - w, cx + rx * 0.85 + w, cy + ry * 0.85 + w], fill=INK)
    for x, y in lobes: d.ellipse([x - 0.15 * S, y - 0.15 * S, x + 0.15 * S, y + 0.15 * S], fill=WHITE)
    d.ellipse([cx - rx * 0.85, cy - ry * 0.85, cx + rx * 0.85, cy + ry * 0.85], fill=WHITE)
    for x, y, r in ((0.20, 0.80, 0.055), (0.10, 0.92, 0.035)): d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=WHITE, outline=INK, width=w)
    ic = icon(name, int(0.56 * S)); im.alpha_composite(ic, (int(cx - 0.28 * S), int(cy - 0.29 * S))); return im


def arrow(S=800):
    im = Image.new('RGBA', (S, S // 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im); h = S // 4
    d.polygon([(10, h * 0.36), (S * 0.74, h * 0.36), (S * 0.74, h * 0.08), (S - 10, h * 0.5), (S * 0.74, h * 0.92), (S * 0.74, h * 0.64), (10, h * 0.64)], fill=(255, 255, 255, 255))
    return im


def check(S=500):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([10, 10, S - 10, S - 10], fill=(60, 180, 90, 255)); d.line([(S * 0.26, S * 0.52), (S * 0.43, S * 0.70), (S * 0.76, S * 0.32)], fill=WHITE, width=S // 10, joint='curve')
    return im


def vmap(W=1600, H=1000):
    im = Image.new('RGBA', (W, H), (226, 204, 160, 255)); d = ImageDraw.Draw(im)
    import random; rnd = random.Random(7)
    for _ in range(900):
        x, y = rnd.randrange(W), rnd.randrange(H); c = rnd.randrange(200, 225); d.point((x, y), fill=(c, c - 22, c - 60, 255))
    d.rectangle([12, 12, W - 13, H - 13], outline=(120, 90, 50, 255), width=10)
    d.line([(0, 700), (300, 640), (620, 720), (900, 600), (1250, 660), (1600, 560)], fill=(90, 150, 200, 255), width=26)   # river
    vil = [(260, 300), (640, 260), (1080, 330), (1380, 250), (420, 520), (840, 470), (1240, 470), (300, 830), (1040, 820)]
    for i, (x, y) in enumerate(vil[:-1]): d.line([(x, y), vil[i + 1]], fill=(170, 130, 80, 255), width=6)
    hut = icon('hut', 120)
    for x, y in vil:
        for dx, dy in ((-50, 0), (30, -20), (10, 40)): im.alpha_composite(hut, (x + dx - 60, y + dy - 60))
    return im, vil


def note(W=1400, H=650):
    """plain invented banknote: no number, no portrait, no words - border, guilloche-like waves, a blank oval"""
    im = Image.new('RGBA', (W, H), (176, 206, 170, 255)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 30, W - 31, H - 31], 24, outline=(70, 110, 80, 255), width=14)
    for k in range(14):
        pts = [(x, H / 2 + (80 + 14 * k) * math.sin(x / 90 + k * 0.4)) for x in range(60, W - 60, 8)]; d.line(pts, fill=(130, 170, 130, 255), width=3)
    d.ellipse([W * 0.62, H * 0.2, W * 0.88, H * 0.8], fill=(200, 222, 190, 255), outline=(70, 110, 80, 255), width=10)
    return im


if __name__ == '__main__':
    for n in ('chicken', 'shoes', 'noodles', 'pot', 'tally', 'hut'):
        icon(n).save(os.path.join(OUT, f'icon_{n}.png')); bubble(n).save(os.path.join(OUT, f'bubble_{n}.png'))
    arrow().save(os.path.join(OUT, 'arrow.png')); check().save(os.path.join(OUT, 'check.png'))
    m, vil = vmap(); m.save(os.path.join(OUT, 'map.png')); note().save(os.path.join(OUT, 'note.png'))
    with open(os.path.join(OUT, 'map_villages.txt'), 'w') as f: f.write(' '.join(f'{x / 1600:.3f},{1 - y / 1000:.3f}' for x, y in vil))
    print('wrote', sorted(os.listdir(OUT)))
