# Measured colour lock (anti-mistake rule 3). usage: char_lab.py REF_face.jpg TEST_face.png [--json]
# Regions are fractions of the 06_face frame (1080x1920 camera, any res). Skin = mean; hair/brows = darkest 35% (strands, not skin).
import sys, json, numpy as np
from PIL import Image
R = {'forehead': (0.41, 0.292, 0.59, 0.338), 'cheek_L': (0.30, 0.458, 0.39, 0.51), 'cheek_R': (0.61, 0.458, 0.72, 0.51),
     'hair': (0.37, 0.18, 0.74, 0.245), 'brow_L': (0.28, 0.368, 0.40, 0.388), 'brow_R': (0.56, 0.366, 0.71, 0.386)}
def lab(rgb):
    c = rgb / 255.0; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883]); f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
def meas(p):
    im = np.asarray(Image.open(p).convert('RGB')).astype(np.float64); H, W = im.shape[:2]; out = {}
    for k, (x0, y0, x1, y1) in R.items():
        L = lab(im[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)].reshape(-1, 3))
        if k in ('hair', 'brow_L', 'brow_R'): L = L[L[:, 0] <= np.percentile(L[:, 0], 35)]
        out[k] = L.mean(0)
    out['skin'] = np.mean([out['forehead'], out['cheek_L'], out['cheek_R']], 0); out['brows'] = (out['brow_L'] + out['brow_R']) / 2
    return out
r, t = meas(sys.argv[1]), meas(sys.argv[2]); dE = lambda a, b: float(np.linalg.norm(a - b))
f = lambda v: 'L%.1f a%.1f b%.1f' % tuple(v)
res = {}; lines = []
for k in ('skin', 'forehead', 'cheek_L', 'cheek_R', 'hair', 'brows'):
    lines.append('%-9s v2 %-20s test %-20s dE %.1f dL %+.1f' % (k, f(r[k]), f(t[k]), dE(r[k], t[k]), t[k][0] - r[k][0]))
sk = dE(r['skin'], t['skin']); sl = abs(t['skin'][0] - r['skin'][0])
res['skin'] = 'PASS' if sk <= 6 and sl <= 5 else 'FAIL'
hue = lambda v: float(np.degrees(np.arctan2(v[2], v[1])))   # brown ~ 55-75 deg, red-brown < 45, ash = low chroma
ch = lambda v: float(np.hypot(v[1], v[2]))
res['hair'] = 'PASS' if (t['hair'][0] <= r['hair'][0] + 3 and ch(t['hair']) >= 7 and 40 <= hue(t['hair']) <= 80) else 'FAIL'
res['brows'] = 'PASS' if (t['brows'][0] <= r['brows'][0] and dE(t['brows'], t['hair']) <= 12 and hue(t['brows']) >= 40) else 'FAIL'
lines.append('hair hue %.0f chroma %.1f (warm brown: hue 40-80, chroma>=7, L<=v2+3) | brows hue %.0f, dE to hair %.1f, L %.1f vs v2 %.1f'
             % (hue(t['hair']), ch(t['hair']), hue(t['brows']), dE(t['brows'], t['hair']), t['brows'][0], r['brows'][0]))
lines.append('LOCK skin dE %.1f |dL| %.1f -> %s ; hair %s ; brows %s' % (sk, sl, res['skin'], res['hair'], res['brows']))
if len(sys.argv) >= 5:   # hair close-up colour (where 'ash' shows): middle 30-70% L of the centre of 15_hair
    def hc(p):
        im = np.asarray(Image.open(p).convert('RGB')).astype(np.float64); H, W = im.shape[:2]
        L = lab(im[int(.35 * H):int(.6 * H), int(.2 * W):int(.8 * W)].reshape(-1, 3)); m = (L[:, 0] >= np.percentile(L[:, 0], 30)) & (L[:, 0] <= np.percentile(L[:, 0], 70))
        return L[m].mean(0)
    a, b = hc(sys.argv[3]), hc(sys.argv[4])
    res['hair_close'] = 'PASS' if ch(b) >= ch(a) + 1.5 and 40 <= hue(b) <= 80 else 'FAIL'
    lines.append('hair close-up v2 %s (hue %.0f chroma %.1f) test %s (hue %.0f chroma %.1f) -> %s' % (f(a), hue(a), ch(a), f(b), hue(b), ch(b), res['hair_close']))
print('\n'.join(lines))
