# Side by side with HumGen's own preview thumbnails (the kit's .jpg next to each preset / outfit / footwear / hair):
#   python3 runpod/hg_cast_compare.py  -> /tmp/cf/hg_cast/sheets/cmp_presets_NN.jpg, cmp_outfits_<g>.jpg, cmp_footwear.jpg, cmp_hair_NN.jpg
# presets: HG preview | our untouched from_preset render (face, 3/4) | our cast face.  outfits: HG preview | our front.
# footwear: HG preview | feet of our outfit front.  hair: HG preview | our face with that hair.
import json, os, collections
from PIL import Image, ImageDraw, ImageFont
D = '/tmp/cf/hg_cast'; TH = D + '/th'; PV = D + '/prevs'; O = D + '/sheets'; os.makedirs(O, exist_ok=True)
OSR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PL = json.load(open(OSR + '/runpod/hg_cast_plan.json'))
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15); FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
H = 256
def img(p, crop=None):
    if not os.path.exists(p): im = Image.new('RGB', (H, H), (90, 90, 90)); ImageDraw.Draw(im).text((10, H // 2), 'missing', fill='white', font=F); return im
    im = Image.open(p).convert('RGB')
    if crop: w, h = im.size; im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    return im.resize((max(1, int(im.width * H / im.height)), H))
def cell(ims, label):
    w = sum(i.width for i in ims) + 4 * (len(ims) - 1); c = Image.new('RGB', (w, H + 40), 'white'); x = 0
    for i in ims: c.paste(i, (x, 0)); x += i.width + 4
    d = ImageDraw.Draw(c)
    for k, t in enumerate(label.split('\n')[:2]): d.text((3, H + 2 + 18 * k), t, fill='black', font=F)
    return c
def grid(cells, cols, title, path):
    cw = max(c.width for c in cells); ch = max(c.height for c in cells); rows = (len(cells) + cols - 1) // cols
    s = Image.new('RGB', (cols * (cw + 10) + 10, rows * (ch + 10) + 50), (225, 225, 225)); ImageDraw.Draw(s).text((12, 12), title, fill='black', font=FB)
    for k, c in enumerate(cells): s.paste(c, (10 + (k % cols) * (cw + 10), 50 + (k // cols) * (ch + 10)))
    s.save(path, quality=88); print(path); return path
pv = lambda p: f"{PV}/{os.path.splitext(p)[0]}.jpg"
people = [c for c in PL if c.get('group', 'start') in ('named', 'start')]
cells = [cell([img(pv(c['preset'])), img(f"{TH}/ref_{c['slug']}/face.jpg"), img(f"{TH}/ref_{c['slug']}/three_quarter.jpg"), img(f"{TH}/{c['slug']}/face.jpg")],
              f"{c['name']} ({c['slug']})\nHG preview | HG default (ours) face, 3/4 | cast face") for c in people]
for k in range(0, len(cells), 16): grid(cells[k:k + 16], 4, f'Starting humans vs HumGen previews {k + 1}-{k + len(cells[k:k + 16])} - INTERNAL', f'{O}/cmp_presets_{k // 16 + 1:02d}.jpg')
for g in ('male', 'female'):
    of = [c for c in PL if c.get('group') == 'outfit' and c['gender'] == g]
    grid([cell([img(pv(c['outfit'])), img(f"{TH}/{c['slug']}/front.jpg"), img(f"{TH}/{c['slug']}/three_quarter.jpg")], f"{c['outfit_tag']} on {c['name']}\nHG preview | ours front, 3/4") for c in of],
         6, f'Every HumGen {g} outfit vs its HG preview - INTERNAL', f'{O}/cmp_outfits_{g}.jpg')
fw = collections.OrderedDict()
for c in PL:
    if c.get('group') == 'outfit': fw.setdefault(c['footwear'], c)
grid([cell([img(pv(f)), img(f"{TH}/{c['slug']}/front.jpg", (0.15, 0.86, 0.85, 1.0)), img(f"{TH}/{c['slug']}/three_quarter.jpg", (0.15, 0.86, 0.85, 1.0))],
           f"{os.path.basename(f)[:-6]} ({c['gender']})\non {c['name']} / {c['outfit_tag']}") for f, c in fw.items()], 4, f'All {len(fw)} HumGen footwear vs HG previews - INTERNAL', f'{O}/cmp_footwear.jpg')
hr = collections.OrderedDict()
for c in people: hr.setdefault(c['hair'], c)
cells = [cell([img(pv(h)), img(f"{TH}/{c['slug']}/face.jpg"), img(f"{TH}/{c['slug']}/three_quarter.jpg", (0.2, 0.0, 0.8, 0.3))], f"{os.path.basename(h)[:-5]}\non {c['name']}") for h, c in hr.items()]
for k in range(0, len(cells), 20): grid(cells[k:k + 20], 5, f'HumGen hairstyles vs HG previews {k + 1}-{k + len(cells[k:k + 20])} - INTERNAL', f'{O}/cmp_hair_{k // 20 + 1:02d}.jpg')
