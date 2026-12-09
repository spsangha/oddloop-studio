"""Contact sheet of the Ben finish views (+ optional AI target / ref strip).  python3 ben_finish_sheet.py <dir> <out.jpg> [tile_w] [cols]"""
import sys, glob, os
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]; tw = int(sys.argv[3]) if len(sys.argv) > 3 else 270; cols = int(sys.argv[4]) if len(sys.argv) > 4 else 6
fs = sorted(glob.glob(os.path.join(d, '[0-9][0-9]_*.png'))); th = int(tw * 16 / 9)
rows = (len(fs) + cols - 1) // cols; S = Image.new('RGB', (cols * tw, rows * (th + 18)), 'white'); D = ImageDraw.Draw(S)
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB').resize((tw, th)); x, y = (i % cols) * tw, (i // cols) * (th + 18)
    S.paste(im, (x, y + 18)); D.text((x + 3, y + 3), os.path.basename(f)[:-4], fill='black')
S.save(out, quality=88); print(out, len(fs))
