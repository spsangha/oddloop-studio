"""Side-by-side sheet: NOW (left) vs STUDIO (right) per shot, labelled."""
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
d = sys.argv[1]; names = sorted(os.path.basename(f) for f in glob.glob(f'{d}/now/*.png'))
F = ImageFont.load_default(size=40) if hasattr(ImageFont, 'load_default') else None
pairs = []
for n in names:
    a, b = f'{d}/now/{n}', f'{d}/studio/{n}'
    if not os.path.exists(b): continue
    A, B = Image.open(a).convert('RGB'), Image.open(b).convert('RGB'); w, h = A.size
    C = Image.new('RGB', (2 * w + 20, h + 70), 'white'); C.paste(A, (0, 70)); C.paste(B.resize((w, h)), (w + 20, 70))
    g = ImageDraw.Draw(C); g.text((10, 12), 'NOW ' + n, fill='black', font=F); g.text((w + 30, 12), 'STUDIO', fill='black', font=F)
    C.save(f'{d}/sheet_{n[:-4]}.jpg', quality=88); pairs.append(C)
if pairs:
    th = [p.resize((p.width // 4, p.height // 4)) for p in pairs]; cols = 3; rows = (len(th) + cols - 1) // cols
    S = Image.new('RGB', (cols * th[0].width, rows * th[0].height), 'white')
    for i, p in enumerate(th): S.paste(p, ((i % cols) * th[0].width, (i // cols) * th[0].height))
    S.save(f'{d}/sheet_all.jpg', quality=85)
print('pairs', len(pairs))
