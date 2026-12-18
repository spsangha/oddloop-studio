"""Body-check sheet per character: ours (saved cast slot) vs the untouched HG preset, front + side, FAIL parts circled.
    python3 bodycheck_sheet.py <dir> <Name> <out.jpg>
reads <dir>/<Name>_hg.json (img2d marks), <dir>/<Name>_rows.json, renders <dir>/img/<Name>/{ours,hg}_{front,side}.png"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

D, NAME, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
A = json.load(open(os.path.join(D, f'{NAME}_hg.json'))); rows = json.load(open(os.path.join(D, f'{NAME}_rows.json')))
fails = sorted([x for x in rows if x['result'] == 'FAIL'], key=lambda x: (x['kind'] != 'position', -x['severity']))
F = lambda s, b=False: ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if b else ""}.ttf', s)
PW, PH = 540, 960
panels = [('ours', 'front', 'OURS - saved cast slot (hg-18dec), front'), ('hg', 'front', 'HG preset untouched, front'),
          ('ours', 'side', 'OURS - side'), ('hg', 'side', 'HG preset, side')]
# number each failing body mark once (all shots / sides merged onto the left/right mark)
mk_ids = {}
for i, x in enumerate(fails, 1):
    if x.get('mark'): mk_ids.setdefault(x['mark'], []).append(i)
leg_lines = [f"{i:>2}. {x['part']}: ours {x['ours']}  |  ref {x['ref']}" for i, x in enumerate(fails, 1)]
LH = 22; leg_h = 70 + LH * min(len(leg_lines), 60)
W = Image.new('RGB', (PW * 4, 90 + PH + leg_h), (245, 245, 242)); d = ImageDraw.Draw(W)
npass = sum(x['result'] == 'PASS' for x in rows)
d.text((20, 14), f'{NAME} - body parts vs Human Generator (18 Dec 2026)', fill=(20, 20, 20), font=F(34, True))
d.text((20, 56), f'{len(rows)} checks: {npass} PASS, {len(fails)} FAIL. Red circles = failing part (numbers match the list). '
       'B = our kit shots (stand, desk sit, hand on cup).', fill=(60, 60, 60), font=F(18))
for k, (who, view, lab) in enumerate(panels):
    p = os.path.join(D, 'img', NAME, f'{who}_{view}.png')
    im = Image.open(p).convert('RGB') if os.path.isfile(p) else Image.new('RGB', (PW, PH), (200, 200, 200))
    x0, y0 = k * PW, 90; W.paste(im.resize((PW, PH)), (x0, y0))
    d.rectangle([x0, y0, x0 + PW - 1, y0 + 34], fill=(30, 30, 30)); d.text((x0 + 10, y0 + 7), lab, fill=(255, 255, 255), font=F(17, True))
    if who != 'ours': continue
    pts = A['ours']['img2d'].get(view, {})
    cl = []      # merge marks closer than 40 px (left / right overlap in the side view)
    for mk, ids in mk_ids.items():
        if mk not in pts: continue
        u, v = pts[mk]; cx, cy = x0 + u * PW, y0 + (1 - v) * PH
        cx = min(max(cx, x0 + 30), x0 + PW - 30); cy = min(max(cy, y0 + 50), y0 + PH - 30)
        c = next((c for c in cl if abs(c[0] - cx) < 40 and abs(c[1] - cy) < 40), None)
        if c: c[2].extend(i for i in ids if i not in c[2]); c[2].sort()
        else: cl.append([cx, cy, list(ids)])
    for cx, cy, ids in cl:
        rr = 26
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(220, 0, 0), width=4)
        t = ','.join(map(str, ids[:4])) + ('+' if len(ids) > 4 else '')
        tw_ = d.textlength(t, font=F(15, True)); tx = cx + rr + 2 if cx + rr + 4 + tw_ < x0 + PW else cx - rr - 4 - tw_
        d.rectangle([tx - 2, cy - 10, tx + tw_ + 2, cy + 10], fill=(255, 255, 255)); d.text((tx, cy - 9), t, fill=(200, 0, 0), font=F(15, True))
y = 90 + PH + 14
d.text((20, y), 'FAIL list (position / movement first, then by size)' + (f' - first 60 of {len(leg_lines)}' if len(leg_lines) > 60 else ''), fill=(20, 20, 20), font=F(20, True)); y += 34
for ln in leg_lines[:60]:
    d.text((20, y), ln[:230], fill=(30, 30, 30), font=F(16)); y += LH
os.makedirs(os.path.dirname(OUT), exist_ok=True); W.save(OUT, quality=88); print('sheet', OUT, W.size)
