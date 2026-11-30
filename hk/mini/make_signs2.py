# PapaCafe Reel textures (PIL text/graphics only; no logos)
import os
from PIL import Image, ImageDraw, ImageFont
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'signs')
CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'; MB = '/tmp/oddloop-studio/hk/fonts/Montserrat-Black.ttf'; MX = '/tmp/oddloop-studio/hk/fonts/Montserrat-ExtraBold.ttf'
def F(sz, cjk=False): return ImageFont.truetype(CJK, sz, index=3) if cjk else ImageFont.truetype(MB, sz)
def ctext(d, cx, y, t, f, fill):
    bb = d.textbbox((0, 0), t, font=f); d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], y - bb[1]), t, font=f, fill=fill)
WINE, SILV = (92, 10, 26), (214, 218, 224)
im = Image.new('RGB', (2400, 520), WINE); d = ImageDraw.Draw(im); d.rectangle([16, 16, 2383, 503], outline=SILV, width=22)
ctext(d, 1200, 120, 'PapaCafe', F(300), SILV); im.save(f'{D}/papacafe.png')
# MTR-style exit pylon face (no MTR logo): big E + bilingual
im = Image.new('RGB', (800, 1000), (255, 255, 255)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 800, 200], fill=(180, 20, 40)); ctext(d, 400, 40, '出口  Exit', F(110, True), (255, 255, 255))
d.ellipse([170, 260, 630, 720], fill=(30, 30, 30)); ctext(d, 400, 330, 'E', F(320), (255, 255, 255))
ctext(d, 400, 770, '銅鑼灣', F(110, True), (30, 30, 30)); ctext(d, 400, 900, 'Causeway Bay', F(70), (30, 30, 30)); im.save(f'{D}/mtr_e.png')
# desk calendar card
im = Image.new('RGB', (900, 1000), (255, 252, 244)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 900, 230], fill=(200, 22, 32)); ctext(d, 450, 50, 'DEC 12月', F(120, True), (255, 255, 255))
ctext(d, 450, 290, '5-6', F(300), (30, 24, 20)); ctext(d, 450, 640, '1-3pm', F(130), (200, 22, 32)); ctext(d, 450, 820, '200/day  每日200個', F(70, True), (30, 24, 20))
im.save(f'{D}/calendar.png')
# map table top (stylised: Kowloon, harbour, HK Island)
W, H = 1600, 2000; im = Image.new('RGB', (W, H), (52, 132, 196)); d = ImageDraw.Draw(im)
LAND = (236, 214, 160); GRN = (150, 196, 110)
d.polygon([(0, 0), (1600, 0), (1600, 860), (1300, 900), (1050, 860), (900, 980), (700, 1000), (500, 940), (300, 900), (0, 880)], fill=LAND)
d.polygon([(0, 1260), (300, 1210), (600, 1240), (900, 1200), (1200, 1230), (1600, 1180), (1600, 2000), (0, 2000)], fill=LAND)
for box in ((200, 1500, 700, 1900), (900, 1450, 1400, 1850), (1000, 100, 1500, 500)): d.ellipse(box, fill=GRN)
d.text((60, 1040), 'Victoria Harbour  維多利亞港', font=F(60, True), fill=(230, 244, 255))
for (x, y, zh, en) in ((360, 360, '深水埗', 'Sham Shui Po'), (1220, 640, '觀塘', 'Kwun Tong'), (1180, 1320, '北角', 'North Point'), (700, 1400, '銅鑼灣', 'Causeway Bay')):
    ctext(d, x, y + 120, zh, F(84, True), (60, 40, 30)); ctext(d, x, y + 220, en, F(46), (60, 40, 30))
d.ellipse([660, 1330, 740, 1410], fill=(200, 22, 32))
im.save(f'{D}/map.png')
for nm, zh, p in (('flag_ssp', '深水埗', '$4'), ('flag_kt', '觀塘', '$5'), ('flag_np', '北角', '$6')):
    im = Image.new('RGB', (700, 400), (200, 22, 32)); d = ImageDraw.Draw(im); d.rectangle([10, 10, 689, 389], outline=(255, 255, 255), width=14)
    ctext(d, 350, 50, zh, F(130, True), (255, 255, 255)); ctext(d, 350, 230, p, F(130), (255, 205, 70)); im.save(f'{D}/{nm}.png')
print('ok')
