# Test sheet for one live tuning step: full face front, 3/4 face, full body, hair close, brows close + Lab lock lines.
import sys, os
from PIL import Image, ImageDraw, ImageFont
O, title = sys.argv[1], sys.argv[2]; H = 700
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 15); FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
def ld(n):
    p = os.path.join(O, n + '.png'); return Image.open(p).convert('RGB') if os.path.exists(p) else Image.new('RGB', (540, 960), (60, 0, 0))
f = ld('06_face'); tiles = [('face front', f), ('face 3/4', ld('20_face_34_2x')), ('full body', ld('01_front')), ('hair close', ld('15_hair'))]
b = f.crop((int(.2 * f.width), int(.33 * f.height), int(.8 * f.width), int(.43 * f.height)))
row = [(n, im.resize((int(im.width * H / im.height), H), Image.LANCZOS)) for n, im in tiles]
bw = sum(i.width for _, i in row) + 10 * 5; b = b.resize((bw - 20, int(b.height * (bw - 20) / b.width)), Image.LANCZOS)
lab = open(os.path.join(O, 'lab.txt')).read().strip().split('\n') if os.path.exists(os.path.join(O, 'lab.txt')) else []
Ht = 40 + 30 + H + 40 + b.height + 20 + 20 * len(lab) + 20
o = Image.new('RGB', (bw, Ht), (22, 22, 22)); d = ImageDraw.Draw(o); d.text((10, 10), title[:160], font=FB, fill=(240, 240, 240))
x = 10
for n, im in row: d.text((x, 45), n, font=FB, fill=(220, 220, 220)); o.paste(im, (x, 70)); x += im.width + 10
y = 70 + H + 10; d.text((10, y), 'brows close (face front)', font=FB, fill=(220, 220, 220)); o.paste(b, (10, y + 30)); y += 30 + b.height + 10
for l in lab:
    c = (255, 110, 110) if 'FAIL' in l else ((140, 255, 140) if 'PASS' in l else (230, 230, 230)); d.text((10, y), l, font=F, fill=c); y += 20
o.save(os.path.join(O, 'sheet.jpg'), quality=88)
