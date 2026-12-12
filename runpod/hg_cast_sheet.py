# Labelled sheets for the HumGen cast run from the sync thumbs: python3 runpod/hg_cast_sheet.py
#   start_NN.jpg (12 starting humans each: front | 3/4 | face), faces.jpg (every face, named first), named.jpg (18 views per
#   named character), outfits_<gender>.jpg (every HumGen outfit front | 3/4 with character, outfit and footwear).
import json, os, glob
from PIL import Image, ImageDraw, ImageFont
D = '/tmp/cf/hg_cast'; TH = D + '/th'; O = D + '/sheets'; os.makedirs(O, exist_ok=True)
OSR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PL = json.load(open(OSR + '/runpod/hg_cast_plan.json')); S = json.load(open(D + '/sync_state.json'))
try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16); FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
except Exception: F = FB = ImageFont.load_default()
def th(slug, v, h):
    p = f'{TH}/{slug}/{v}.jpg'
    if not os.path.exists(p): im = Image.new('RGB', (int(h * 0.56), h), (60, 60, 60)); ImageDraw.Draw(im).text((8, h // 2), 'missing', fill='white', font=F); return im
    im = Image.open(p).convert('RGB'); return im.resize((max(1, int(im.width * h / im.height)), h))
def row(slug, views, h, label):
    ims = [th(slug, v, h) for v in views]; w = sum(i.width for i in ims) + 4 * len(ims)
    c = Image.new('RGB', (max(w, 300), h + 46), 'white'); x = 0
    for i in ims: c.paste(i, (x, 0)); x += i.width + 4
    dr = ImageDraw.Draw(c); y = h + 2
    for k, t in enumerate(label.split('\n')[:2]): dr.text((4, y + 20 * k), t, fill='black', font=F)
    return c
def grid(cells, cols, title, path, maxw=4000):
    cw = max(c.width for c in cells); ch = max(c.height for c in cells); rows = (len(cells) + cols - 1) // cols
    sh = Image.new('RGB', (cols * (cw + 10) + 10, rows * (ch + 10) + 50), (235, 235, 235)); ImageDraw.Draw(sh).text((12, 12), title, fill='black', font=FB)
    for k, c in enumerate(cells): sh.paste(c, (10 + (k % cols) * (cw + 10), 50 + (k // cols) * (ch + 10)))
    if sh.width > maxw: sh = sh.resize((maxw, int(sh.height * maxw / sh.width)))
    sh.save(path, quality=88); return path
def lab(s):
    g = S['done'].get(s, {}).get('lab'); return f"Lab dE {g['dE']} dL {g['dL']} {'PASS' if g['ok'] else 'FAIL'}" if g else ''
done = S['done']; out = []
st = [c for c in PL if c.get('group', 'start') == 'start' and c['slug'] in done]
for k in range(0, len(st), 12):
    cells = [row(c['slug'], ['front', 'three_quarter', 'face'], 340, f"{c['name']} ({c['gender']}, {c.get('ethnicity')})\n{lab(c['slug'])}") for c in st[k:k + 12]]
    out.append(grid(cells, 4, f'HumGen starting humans {k + 1}-{k + len(cells)} (HG manual build, 12 Dec 2026) - INTERNAL', f'{O}/start_{k // 12 + 1:02d}.jpg'))
fc = [c for c in PL if c.get('group', 'start') in ('named', 'start') and c['slug'] in done]
cells = [row(c['slug'], ['face'], 200, f"{c['name']}" + (' (named)' if c.get('group') == 'named' else '')) for c in fc]
out.append(grid(cells, 12, 'HumGen cast face close-ups (named first) - INTERNAL', f'{O}/faces.jpg'))
nm = [c for c in PL if c.get('group') == 'named' and c['slug'] in done]
if nm:
    cells = [row(c['slug'], c['views'], 260, f"{c['name']}: {os.path.basename(c['outfit'])[:-6]} + {os.path.basename(c['footwear'])[:-6]} | {lab(c['slug'])}\nviews: {', '.join(c['views'])}") for c in nm]
    out.append(grid(cells, 1, 'Named Kinda Wild cast, 18 views each (HG manual build) - INTERNAL', f'{O}/named.jpg', 6000))
for g in ('male', 'female'):
    of = [c for c in PL if c.get('group') == 'outfit' and c['gender'] == g and c['slug'] in done]
    if not of: continue
    cells = [row(c['slug'], ['front', 'three_quarter'], 360, f"{c['outfit_tag']} on {c['name']}\n{os.path.basename(c['footwear'])[:-6]}") for c in of]
    out.append(grid(cells, 6, f'Every HumGen {g} outfit ({len(of)}) with HG footwear - INTERNAL', f'{O}/outfits_{g}.jpg'))
print('\n'.join(out))
