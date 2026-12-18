# Lab lock for the daily character fix. usage: char_fix_lab.py RD [out.json]
# Uses RD/render.json points (projected from HG eye bones): skin = forehead + both cheeks on the hair/clothes-hidden
# <tag>_lab.png; hair and brows on <tag>_face_front.png (hair/brows = darkest 35% of the patch = strands, not skin).
# FAIL if skin dE > 6 or |dL| > 5, or hair dE > 8 (unchanged part). The fixed part (brows) is reported as brow-to-hair dE.
import sys, json, os, numpy as np
from PIL import Image, ImageDraw
RD = sys.argv[1]; J = json.load(open(os.path.join(RD, 'render.json')))
HW = {'forehead': (0.035, 0.012), 'cheek_L': (0.022, 0.012), 'cheek_R': (0.022, 0.012), 'brow_L': (0.032, 0.005), 'brow_R': (0.032, 0.005), 'hair': (0.07, 0.015)}
def lab(rgb):
    c = rgb / 255.0; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883]); f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
def patch(im, p, k, dark):
    H, W = im.shape[:2]; hw, hh = HW[k]; x, y = p[0] * W, p[1] * H
    L = lab(im[int(y - hh * H):int(y + hh * H) + 1, int(x - hw * W):int(x + hw * W) + 1].reshape(-1, 3).astype(np.float64))
    if dark: L = L[L[:, 0] <= np.percentile(L[:, 0], 35)]
    return L.mean(0)
def meas(tag):
    r = J[tag]; out = {}
    sk = np.asarray(Image.open(os.path.join(RD, f'{tag}_lab.png')).convert('RGB'))
    ff = np.asarray(Image.open(os.path.join(RD, f'{tag}_face_front.png')).convert('RGB'))
    for k in ('forehead', 'cheek_L', 'cheek_R'): out[k] = patch(sk, r['lab_points'][k], k, False)
    for k in ('brow_L', 'brow_R', 'hair'): out[k] = patch(ff, r['face_points'][k], k, True)
    out['skin'] = np.mean([out['forehead'], out['cheek_L'], out['cheek_R']], 0); out['brows'] = (out['brow_L'] + out['brow_R']) / 2
    return out
def overlay(tag):
    for fn, key in ((f'{tag}_face_front.png', 'face_points'), (f'{tag}_lab.png', 'lab_points')):
        im = Image.open(os.path.join(RD, fn)).convert('RGB'); d = ImageDraw.Draw(im); W, H = im.size
        for k, p in J[tag][key].items():
            if k not in HW: continue
            hw, hh = HW[k]; d.rectangle([(p[0] - hw) * W, (p[1] - hh) * H, (p[0] + hw) * W, (p[1] + hh) * H], outline=(255, 255, 0))
        im.save(os.path.join(RD, 'roi_' + fn.replace('.png', '.jpg')))
dE = lambda a, b: float(np.linalg.norm(a - b)); f = lambda v: 'L%.1f a%.1f b%.1f' % tuple(v)
b, a = meas('before'), meas('after'); res = {}
for k in ('skin', 'forehead', 'cheek_L', 'cheek_R', 'hair', 'brows'):
    res[k] = dict(before=[round(x, 1) for x in b[k]], after=[round(x, 1) for x in a[k]], dE=round(dE(b[k], a[k]), 2), dL=round(a[k][0] - b[k][0], 2))
    print('%-9s before %-20s after %-20s dE %.1f dL %+.1f' % (k, f(b[k]), f(a[k]), res[k]['dE'], res[k]['dL']))
res['brow_to_hair'] = dict(before=round(dE(b['brows'], b['hair']), 2), after=round(dE(a['brows'], a['hair']), 2))
res['skin_lock'] = 'PASS' if res['skin']['dE'] <= 6 and abs(res['skin']['dL']) <= 5 else 'FAIL'
res['hair_lock'] = 'PASS' if res['hair']['dE'] <= 8 else 'FAIL'
res['brows_better'] = 'PASS' if res['brow_to_hair']['after'] < res['brow_to_hair']['before'] else 'FAIL'
res['gate'] = 'PASS' if all(res[k] == 'PASS' for k in ('skin_lock', 'hair_lock', 'brows_better')) else 'FAIL'
print('brow-to-hair dE before %.1f after %.1f' % (res['brow_to_hair']['before'], res['brow_to_hair']['after']))
print('LOCK skin %s (dE %.1f dL %+.1f) | hair %s (dE %.1f) | brows closer to hair %s -> GATE %s' % (res['skin_lock'], res['skin']['dE'], res['skin']['dL'], res['hair_lock'], res['hair']['dE'], res['brows_better'], res['gate']))
overlay('before'); overlay('after')
if len(sys.argv) > 2: json.dump(res, open(sys.argv[2], 'w'), indent=1)
