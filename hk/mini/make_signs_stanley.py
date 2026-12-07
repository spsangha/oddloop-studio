# Stanley bus 6 Reel textures (PIL text/graphics only; no logos, no photos)
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, 'signs'); FD = os.path.join(HERE, '..', 'fonts')
CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def F(sz, cjk=False): return ImageFont.truetype(CJK, sz, index=3) if cjk else ImageFont.truetype(os.path.join(FD, 'Montserrat-Black.ttf'), sz)
def X(sz): return ImageFont.truetype(os.path.join(FD, 'Montserrat-ExtraBold.ttf'), sz)
def ctext(d, cx, y, t, f, fill):
    bb = d.textbbox((0, 0), t, font=f); d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], y - bb[1]), t, font=f, fill=fill)
def ltext(d, x, y, t, f, fill):
    bb = d.textbbox((0, 0), t, font=f); d.text((x - bb[0], y - bb[1]), t, font=f, fill=fill)
def rtext(d, x, y, t, f, fill):
    bb = d.textbbox((0, 0), t, font=f); d.text((x - (bb[2] - bb[0]) - bb[0], y - bb[1]), t, font=f, fill=fill)
def fit(d, t, f0, maxw, cjk=False):
    s = f0
    while s > 10:
        f = F(s, cjk); bb = d.textbbox((0, 0), t, font=f)
        if bb[2] - bb[0] <= maxw: return f
        s -= 4
    return F(s, cjk)
RED, INK, AMB, TEAL, WHITE = (215, 38, 46), (14, 33, 46), (255, 168, 40), (14, 92, 106), (255, 255, 255)
# bus front destination display (amber LED look): route 6, Stanley
im = Image.new('RGB', (1400, 240), (8, 8, 8)); d = ImageDraw.Draw(im)
ctext(d, 190, 22, '6', F(200), AMB); ctext(d, 820, 18, '赤柱', F(110, True), AMB); ctext(d, 820, 150, 'STANLEY', F(66), AMB)
im.save(f'{D}/st_blind.png')
im = Image.new('RGB', (1400, 240), (8, 8, 8)); im.save(f'{D}/st_blind_off.png')
im = Image.new('RGB', (300, 240), (8, 8, 8)); d = ImageDraw.Draw(im); ctext(d, 150, 22, '6', F(200), AMB); im.save(f'{D}/st_side6.png')
# MTR-style exit pylon face (no MTR logo): Exit B1, Hong Kong station
im = Image.new('RGB', (800, 1100), WHITE); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 800, 210], fill=(180, 20, 40)); ctext(d, 400, 40, '出口  Exit', F(112, True), WHITE)
d.ellipse([120, 260, 680, 820], fill=(30, 30, 30)); ctext(d, 400, 390, 'B1', F(300), WHITE)
ctext(d, 400, 860, '香港站', F(110, True), (30, 30, 30)); ctext(d, 400, 1000, 'Hong Kong', F(74), (30, 30, 30)); im.save(f'{D}/st_b1.png')
# bus stand flag at Exchange Square
im = Image.new('RGB', (900, 560), WHITE); d = ImageDraw.Draw(im); d.rectangle([0, 0, 900, 560], outline=RED, width=24)
d.rectangle([24, 24, 330, 536], fill=RED); ctext(d, 177, 110, '6', F(320), WHITE)
ctext(d, 615, 80, '赤柱', F(170, True), INK); ctext(d, 615, 320, 'Stanley', F(96), INK); ctext(d, 540, 450, '城巴', F(52, True), RED); ctext(d, 690, 452, 'Citybus', X(52), RED)
im.save(f'{D}/st_stand.png')
# terminus fascia
im = Image.new('RGB', (2400, 300), (20, 70, 84)); d = ImageDraw.Draw(im)
ctext(d, 1200, 40, '交易廣場巴士總站', F(130, True), WHITE); ctext(d, 1200, 215, 'EXCHANGE SQUARE BUS TERMINUS', X(58), (200, 236, 240)); im.save(f'{D}/st_exsq.png')
# price flags (like the tart flags): taxi estimate, bus fare
im = Image.new('RGB', (1000, 720), INK); d = ImageDraw.Draw(im); d.rectangle([12, 12, 987, 707], outline=WHITE, width=16)
ctext(d, 500, 60, '的士 TAXI', F(96, True), (255, 214, 90)); ctext(d, 500, 225, '≈HK$140', fit(d, '≈HK$140', 220, 900), WHITE)
ctext(d, 500, 500, '(estimate)', F(96), (255, 214, 90)); ctext(d, 500, 630, '約數 · 運輸署收費表', F(56, True), (200, 226, 232)); im.save(f'{D}/st_flag_taxi.png')
im = Image.new('RGB', (1000, 720), RED); d = ImageDraw.Draw(im); d.rectangle([12, 12, 987, 707], outline=WHITE, width=16)
ctext(d, 500, 60, '巴士 BUS 6', F(96, True), (255, 230, 120)); ctext(d, 500, 225, 'HK$11.4', fit(d, 'HK$11.4', 230, 900), WHITE)
ctext(d, 500, 500, 'the whole way', F(80), (255, 230, 120)); ctext(d, 500, 630, '全程車費', F(56, True), WHITE); im.save(f'{D}/st_flag_bus.png')
# Stanley Village stop flag
im = Image.new('RGB', (900, 560), WHITE); d = ImageDraw.Draw(im); d.rectangle([0, 0, 900, 560], outline=RED, width=24)
ctext(d, 450, 60, '赤柱村', F(190, True), INK); ctext(d, 450, 320, 'Stanley Village', F(84), INK)
d.rounded_rectangle([330, 430, 570, 530], 20, fill=RED); ctext(d, 450, 440, '6', F(80), WHITE); im.save(f'{D}/st_village.png')
# taxi roof sign
im = Image.new('RGB', (600, 200), (250, 250, 248)); d = ImageDraw.Draw(im); ctext(d, 300, 30, 'TAXI', F(140), RED); im.save(f'{D}/st_taxisign.png')
# market fascias
for nm, zh, en, bg in (('st_mkt1', '赤柱市場', 'STANLEY MARKET', (22, 110, 96)), ('st_mkt2', '紀念品', 'SOUVENIRS', (190, 40, 46)),
                       ('st_mkt3', '絲綢 · 衣服', 'SILK & CLOTHES', (40, 80, 150)), ('st_mkt4', '畫 · 工藝', 'ART & CRAFTS', (200, 120, 30))):
    im = Image.new('RGB', (1600, 360), bg); d = ImageDraw.Draw(im); ctext(d, 800, 40, zh, F(170, True), WHITE); ctext(d, 800, 260, en, X(70), WHITE)
    im.save(f'{D}/{nm}.png')
# ending: big bus-stop information board, four large lines + checked date (1200 x 1400, the 3D panel is 1.2 x 1.4 m)
W_, H_ = 1200, 1700; im = Image.new('RGB', (W_, H_), (250, 250, 246)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, W_, 250], fill=RED); d.ellipse([50, 30, 240, 220], fill=WHITE); ctext(d, 145, 48, '6', F(150), RED)
ltext(d, 290, 42, 'Citybus 6', F(96), WHITE); ltext(d, 290, 160, '城巴 往赤柱', F(66, True), WHITE)
rows = [('Bus 6 from Exchange Square', 'Hong Kong station Exit B1', INK, 270),
        ('HK$11.4', '', RED, 210),
        ('about 1 hour', 'get off at Stanley Village', INK, 270),
        ('taxi ≈HK$140', '(estimate)', TEAL, 270)]
y = 260
for a, b, c, h in rows:
    if y > 260: d.line([50, y, W_ - 50, y], fill=(210, 210, 204), width=5)
    fa = fit(d, a, 200 if a == 'HK$11.4' else 120, W_ - 90)
    if b:
        ctext(d, W_ / 2, y + 30, a, fa, c); ctext(d, W_ / 2, y + 30 + 128, b, fit(d, b, 92, W_ - 90), c)
    else:
        ctext(d, W_ / 2, y + 26, a, fa, c)
    y += h
d.rectangle([0, y, W_, y + 300], fill=(255, 214, 90)); ctext(d, W_ / 2, y + 28, 'Sea view or speed?', fit(d, 'Sea view or speed?', 120, W_ - 90), INK)
ctext(d, W_ / 2, y + 180, '海景定速度，你揀邊樣？', fit(d, '海景定速度，你揀邊樣？', 84, W_ - 120, True), INK)
d.rectangle([0, H_ - 110, W_, H_], fill=INK); ctext(d, W_ / 2, H_ - 78, 'Checked 7 Dec 2026 · fares may change', X(46), (220, 236, 240))
im.save(f'{D}/st_end.png'); print('ok', y)
