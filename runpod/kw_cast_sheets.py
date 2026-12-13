# Contact sheets from a kw_session stills pack: one sheet per character (27 cast-sheet tiles) + one sheet per episode.
#   python3 kw_cast_sheets.py <stills_dir> <tiles.json> <out_dir>
import json, os, sys, glob
from PIL import Image, ImageDraw, ImageFont
S, TJ, O = sys.argv[1:4]; os.makedirs(O, exist_ok=True)
try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception: F = ImageFont.load_default()
def sheet(items, out, cols=6, tw=300):
    ims = []
    for path, lab in items:
        if not os.path.exists(path): im = Image.new('RGB', (tw, int(tw * 16 / 9)), (60, 0, 0)); lab += ' MISSING'
        else: im = Image.open(path).convert('RGB'); im = im.resize((tw, int(im.height * tw / im.width)))
        d = ImageDraw.Draw(im); d.rectangle((0, 0, tw, 26), fill=(0, 0, 0)); d.text((5, 3), lab[:30], fill=(255, 255, 0), font=F); ims.append(im)
    th = max(i.height for i in ims); rows = (len(ims) + cols - 1) // cols
    sh = Image.new('RGB', (cols * tw, rows * th), (20, 20, 20))
    for k, im in enumerate(ims): sh.paste(im, ((k % cols) * tw, (k // cols) * th))
    sh.save(out, quality=88); print('sheet', out, len(ims))
M = json.load(open(TJ))
for who in dict.fromkeys(x['who'] for x in M):
    sheet([(f"{S}/ep_castsheet/f{x['frame']:04d}.png", f"{x['tile']} {x['label']}") for x in M if x['who'] == who], f'{O}/cast_{who}.jpg')
for d in sorted(glob.glob(f'{S}/ep_*')):
    ep = os.path.basename(d)
    if ep == 'ep_castsheet': continue
    sheet([(f, f'{ep[3:]} {os.path.basename(f)[1:-4]}') for f in sorted(glob.glob(f'{d}/*.png'))], f'{O}/{ep}.jpg', cols=4, tw=400)
