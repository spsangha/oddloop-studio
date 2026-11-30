# HK mini look test: shop-sign textures (text only, no neon). Run in the sandbox; PNGs are committed.
import os
from PIL import Image, ImageDraw, ImageFont
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'signs')
CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'      # index 3 = TC
SER = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
def font(sz, serif=False): return ImageFont.truetype(SER if serif else CJK, sz, index=3)
def board(name, text, w, h, bg, fg, vertical=False, border=None, serif=False, sub=None, subc=None):
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im)
    if border: d.rectangle([14, 14, w - 15, h - 15], outline=border, width=18)
    if vertical:
        n = len(text); sz = int(min(w * 0.72, (h * 0.86) / n)); f = font(sz, serif)
        y = (h - sz * n * 1.02) / 2
        for ch in text:
            bb = d.textbbox((0, 0), ch, font=f); d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], y - bb[1] * 0.5), ch, font=f, fill=fg); y += sz * 1.02
    else:
        sz = int(min(h * (0.62 if sub else 0.74), w * 0.9 / max(1, len(text)))); f = font(sz, serif)
        bb = d.textbbox((0, 0), text, font=f); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        y0 = (h - th) / 2 - bb[1] - (h * 0.08 if sub else 0)
        d.text(((w - tw) / 2 - bb[0], y0), text, font=f, fill=fg)
        if sub:
            f2 = ImageFont.truetype('/tmp/oddloop-studio/hk/fonts/Montserrat-ExtraBold.ttf', int(h * 0.15))
            bb = d.textbbox((0, 0), sub, font=f2); d.text(((w - bb[2] + bb[0]) / 2, h * 0.76), sub, font=f2, fill=subc or fg)
    im.save(os.path.join(D, name + '.png'))
RED, GOLD, CREAM, GREEN, BLUE, YEL, WHITE = (178, 22, 28), (255, 205, 70), (250, 238, 210), (16, 120, 70), (20, 70, 160), (255, 214, 0), (255, 255, 255)
board('hero', '好運茶餐廳', 2400, 520, RED, GOLD, border=GOLD, serif=True, sub='HO WAN CAFE  ·  BAKERY', subc=CREAM)
board('v_bakery', '餅家', 420, 1100, YEL, RED, vertical=True, border=RED)
board('v_tea', '奶茶', 420, 1100, WHITE, BLUE, vertical=True, border=BLUE)
board('v_pharm', '藥房', 420, 1100, GREEN, WHITE, vertical=True, border=WHITE)
board('v_gold', '金行', 420, 1100, RED, GOLD, vertical=True, border=GOLD, serif=True)
board('v_bread', '麵包', 420, 1100, BLUE, YEL, vertical=True, border=YEL)
board('v_noodle', '粥麵', 420, 1100, (240, 120, 20), WHITE, vertical=True, border=WHITE)
board('f_store', '海景士多', 1800, 420, (20, 110, 150), WHITE, border=WHITE)
board('f_hw', '新華五金', 1800, 420, (250, 200, 30), (30, 30, 30), border=(30, 30, 30))
board('f_stat', '大利文具', 1800, 420, (30, 140, 90), (255, 240, 120), border=(255, 240, 120))
board('f_congee', '興記粥麵', 1800, 420, WHITE, RED, border=RED, serif=True)
board('card_tart', '蛋撻 新鮮出爐', 900, 300, CREAM, RED, border=RED)
print(sorted(os.listdir(D)))
def menu(name, rows, bg, fg, pc):
    w, h = 1000, 700; im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im); d.rectangle([12, 12, w - 13, h - 13], outline=fg, width=10)
    f = font(92); fp = ImageFont.truetype('/tmp/oddloop-studio/hk/fonts/Montserrat-ExtraBold.ttf', 80)
    for i, (a, p) in enumerate(rows):
        y = 70 + i * 150; d.text((70, y), a, font=f, fill=fg); bb = d.textbbox((0, 0), p, font=fp); d.text((w - 70 - bb[2], y + 12), p, font=fp, fill=pc)
    im.save(os.path.join(D, name + '.png'))
menu('menu1', [('奶茶', '$22'), ('菠蘿油', '$15'), ('蛋撻', '$12'), ('西多士', '$30')], (18, 70, 50), (255, 255, 255), (255, 205, 70))
menu('menu2', [('鴛鴦', '$23'), ('餐蛋麵', '$38'), ('檸檬茶', '$22'), ('雞批', '$14')], (150, 20, 24), (255, 245, 220), (255, 205, 70))
