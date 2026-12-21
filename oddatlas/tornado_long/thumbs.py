# Odd Atlas tornado long - YouTube thumbnails A/B (1280x720) from the 3D render stills.
# usage: python3 thumbs.py BG_A.png BG_B.png OUTDIR [cues.json FRAME_A]   (FONTS env = folder with Montserrat-Black/ExtraBold)
#   with cues: the Great Plains outline (anchors pl0..pl8 at FRAME_A) is filled red on A = Tornado Alley
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
A, B, OUT = sys.argv[1:4]; CU = sys.argv[4] if len(sys.argv) > 5 else None; FA = int(sys.argv[5]) if CU else 0
import json; FD = os.environ.get('FONTS', 'fonts')
BLK = os.path.join(FD, 'Montserrat-Black.ttf') if os.path.exists(os.path.join(FD, 'Montserrat-Black.ttf')) else os.path.join(FD, 'Montserrat-ExtraBold.ttf')
RED = (214, 40, 40); WHITE = (255, 255, 255); INK = (14, 20, 36)

def base(p, crop=None, sat=1.15):
    im = Image.open(p).convert('RGB')
    if crop: im = im.crop(crop)
    im = im.resize((1280, 720), Image.LANCZOS)
    im = ImageEnhance.Color(im).enhance(sat); im = ImageEnhance.Contrast(im).enhance(1.08)
    return im.convert('RGBA')

def circle_num(im, cx, cy, r, text):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    d.ellipse([cx - r + 6, cy - r + 14, cx + r + 6, cy + r + 14], fill=(0, 0, 0, 120)); sh = sh.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(sh)
    d = ImageDraw.Draw(im)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE); d.ellipse([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], fill=RED)
    sz = 140
    while ImageFont.truetype(BLK, sz).getlength(text) > 2 * r - 70: sz -= 4
    d.text((cx, cy + 4), text, font=ImageFont.truetype(BLK, sz), fill=WHITE, anchor='mm')

def words(im, x, y, lines, sz=104):
    d = ImageDraw.Draw(im)
    for k, (t, col) in enumerate(lines):
        f = ImageFont.truetype(BLK, sz)
        d.text((x, y + k * int(sz * 1.08)), t, font=f, fill=col, stroke_width=10, stroke_fill=INK)

def save(im, p): im.convert('RGB').save(p, quality=92, optimize=True)   # Pillow writes no EXIF unless asked

os.makedirs(OUT, exist_ok=True)
# A: the number. Globe with the red tornado dots, "1,200" in a red circle, 2 words
a = base(A)
if CU:
    an = json.load(open(CU))['anchors']; pts = [(an[f'pl{i}'][FA][0] * 1280 / 1920, an[f'pl{i}'][FA][1] * 720 / 1080) for i in range(9)]
    z = Image.new('RGBA', a.size, (0, 0, 0, 0)); ImageDraw.Draw(z).polygon(pts, fill=(240, 28, 28, 150)); z = z.filter(ImageFilter.GaussianBlur(6))
    a.alpha_composite(z); ImageDraw.Draw(a).line(pts + [pts[0]], fill=(255, 70, 60, 255), width=6, joint='curve')
circle_num(a, 1010, 250, 190, '1,200')
words(a, 60, 470, [('TORNADO', WHITE), ('ALLEY', (255, 214, 60))], 110)
save(a, os.path.join(OUT, 'thumb_A.jpg'))
# B: the red zone. Southern U.S. heat map, "3 of 4" circle, 3 words
b = base(B, crop=tuple(int(x) for x in os.environ.get('CROP_B', '213,240,1707,1080').split(',')))   # CROP_B: 16:9 box on the 1920x1080 still
circle_num(b, 1060, 230, 170, '3 OF 4')
words(b, 50, 500, [("WHY HERE?", WHITE)], 120)
save(b, os.path.join(OUT, 'thumb_B.jpg'))
print('ok')
