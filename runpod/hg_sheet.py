# Comparison sheet: rows = views, columns = blends.  python3 hg_sheet.py RDIR OUT.jpg col1,col2,... "Label1|Label2|..."
import sys, os
from PIL import Image, ImageDraw, ImageFont
R, OUT, cols, labels = sys.argv[1], sys.argv[2], sys.argv[3].split(','), sys.argv[4].split('|')
views = ['face_front', 'face_34', 'body_front']; w, h = 405, 720; top = 44
S = Image.new('RGB', (w * len(cols), top + h * len(views)), 'white'); d = ImageDraw.Draw(S)
try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
except Exception: F = ImageFont.load_default()
for i, (c, lab) in enumerate(zip(cols, labels)):
    d.text((i * w + 10, 10), lab, fill='black', font=F)
    for j, v in enumerate(views):
        f = os.path.join(R, f'{c}_{v}.png')
        if os.path.isfile(f): S.paste(Image.open(f).convert('RGB').resize((w, h), Image.LANCZOS), (i * w, top + j * h))
        else: d.text((i * w + 20, top + j * h + 300), 'missing', fill='red', font=F)
S.save(OUT, quality=90); print(OUT, S.size)
