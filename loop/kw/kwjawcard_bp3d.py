"""ep16 clinic-screen cards, real-anatomy version (KW_REAL): the jaw on the X-ray is the BodyParts3D 4.0 mandible, lower
gingiva and lower teeth (moving), the upper teeth and upper gingiva sit fixed under the drawn skull base of kwjawcard_gen.
Side view from the patient's right (face to the left), X-ray look = thickness through the mesh (front faces add depth,
back faces subtract), so both halves of the jaw overlap like a real lateral X-ray.  No AI.

Credit: BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution 4.0 International.

    python3 kwjawcard_bp3d.py      -> assets/real/tex/kw_tmj/{out,in}_bp3d.png  1600x1000
"""
import os, sys, glob, math
import numpy as np
from PIL import Image, ImageChops, ImageFilter, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwjawcard_gen as G

HERE = os.path.dirname(os.path.abspath(__file__))
OBJ = os.path.join(HERE, '..', '..', 'third_party', 'bodyparts3d', 'obj')
PXMM = 6.5                     # card px per mm; the skull base below is drawn at this scale (socket ~14 mm, bump 13 mm ahead)
FOSSA = (900, 210)             # socket centre (panel px)
SS = 2                         # supersampling


def load(fid):
    V, F = [], []; name = ''
    for l in open(os.path.join(OBJ, fid + '.obj')):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '): F.append([int(x.split('/')[0]) - 1 for x in l.split()[1:4]])
        elif 'English name' in l: name = l.split(':', 1)[1].strip()
    return np.array(V), np.array(F), name


PARTS = {'mand': [], 'upper': []}
for f in sorted(glob.glob(os.path.join(OBJ, 'FJ*.obj'))):
    fid = os.path.basename(f)[:-4]
    if fid in ('FJ3289', 'FJ1253'): PARTS['mand'].append(load(fid))           # mandible, gingiva of lower jaw
    elif fid == 'FJ1252': PARTS['upper'].append(load(fid))                   # gingiva of upper jaw
    elif fid.startswith('FJ12'):
        v, fc, nm = load(fid); PARTS['mand' if 'lower' in nm.lower() else 'upper'].append((v, fc, nm))
mv = load('FJ3289')[0]
post = mv[mv[:, 1] > mv[:, 1].max() - 15]
COND = post[np.argmax(post[:, 2])]                 # top of the condyle (mm: x side, y front(-)/back(+), z up)
COND = np.array([0.0, COND[1] - 4.0, COND[2] - 5.0])   # ball centre, a little under its top


def thickness(parts, R=None):
    """parts -> (PH*SS, PW*SS) thickness image (mm).  R: 2x2 rotation (screen) of the moving jaw about the condyle centre."""
    h, w = G.PH * SS, G.PW * SS
    acc = np.zeros((h, w))
    for v, fc, nm in parts:
        u = (v[:, 1] - COND[1]) * PXMM; t = -(v[:, 2] - COND[2]) * PXMM          # screen: right = back, down = down
        if R is not None: u, t = R[0, 0] * u + R[0, 1] * t, R[1, 0] * u + R[1, 1] * t
        X = (FOSSA[0] + u) * SS; Y = (FOSSA[1] + t) * SS; Z = v[:, 0]       # depth = side axis (mm)
        tooth = 1.6 if 'tooth' in nm.lower() else (0.35 if 'gingiva' in nm.lower() else 1.0)    # enamel brighter, gum faint
        for a, b, c in fc:
            xa, ya, xb, yb, xc, yc = X[a], Y[a], X[b], Y[b], X[c], Y[c]
            area = (xb - xa) * (yc - ya) - (xc - xa) * (yb - ya)
            if abs(area) < 1e-9: continue
            x0, x1 = int(max(0, np.floor(min(xa, xb, xc)))), int(min(w - 1, np.ceil(max(xa, xb, xc))))
            y0, y1 = int(max(0, np.floor(min(ya, yb, yc)))), int(min(h - 1, np.ceil(max(ya, yb, yc))))
            if x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            l1 = ((xb - gx) * (yc - gy) - (xc - gx) * (yb - gy)) / area
            l2 = ((xc - gx) * (ya - gy) - (xa - gx) * (yc - gy)) / area
            l3 = 1 - l1 - l2
            ins = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            if not ins.any(): continue
            z = l1 * Z[a] + l2 * Z[b] + l3 * Z[c]
            acc[y0:y1 + 1, x0:x1 + 1] += np.where(ins, np.sign(area) * z * tooth, 0.0)
    return np.abs(acc)


def to_img(th, gain):
    im = np.clip(255 * (1 - np.exp(-th / gain)), 0, 255).astype(np.uint8)
    return Image.fromarray(im, 'L').resize((G.PW, G.PH), Image.LANCZOS)


def rot(deg):
    r = np.radians(deg); return np.array([[np.cos(r), np.sin(r)], [-np.sin(r), np.cos(r)]])   # screen y-down, + = jaw opens


EM = FOSSA[0] - int(13 * PXMM)        # articular eminence (the bump in front of the socket)
def under(x):
    return (FOSSA[1] + 55 * math.exp(-((x - EM) / 45) ** 2) + 40 * math.exp(-((x - FOSSA[0] - 78) / 24) ** 2)
            - 26 * math.exp(-((x - FOSSA[0]) / 38) ** 2))


def skull(up):
    m = Image.new('L', (G.PW, G.PH), 0); d = ImageDraw.Draw(m)
    d.polygon([(0, 0), (G.PW, 0)] + [(x, under(x)) for x in range(G.PW, -1, -6)], fill=190)
    a = np.array(up)                                   # maxilla: soft bone from the skull base down to the upper gum line
    mx = Image.new('L', (G.PW, G.PH), 0); dm = ImageDraw.Draw(mx)
    for x in range(0, G.PW, 2):
        col = np.nonzero(a[:, x] > 40)[0]
        if len(col): dm.line((x, under(x), x, col[0] + 10), fill=120, width=3)
    m = ImageChops.lighter(m, mx.filter(ImageFilter.GaussianBlur(28))); d = ImageDraw.Draw(m)
    ex, ey = FOSSA[0] + 135, FOSSA[1] - 20
    d.ellipse((ex - 32, ey - 32, ex + 32, ey + 32), fill=0); d.ellipse((ex - 44, ey - 44, ex + 44, ey + 44), outline=230, width=7)
    for k in range(6): d.line((60 + k * 110, 30, 120 + k * 110, 130), fill=215, width=6)
    return m


UP = to_img(thickness(PARTS['upper']), 22.0)
JAW_IN = to_img(thickness(PARTS['mand']), 22.0)
LOCK_DEG, LOCK_DX, LOCK_DY = 22.0, -(FOSSA[0] - EM) - 50, 78     # wide open, the ball in front of the bump
JAW_OUT = to_img(thickness(PARTS['mand'], rot(LOCK_DEG)), 22.0)
SK = skull(UP)


def card(locked):
    W, H, PW, PH, PX, PY = G.W, G.H, G.PW, G.PH, G.PX, G.PY
    im = Image.new('RGB', (W, H), (14, 24, 34)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W - 1, 120), fill=(20, 36, 50)); d.text((W // 2, 62), 'X-RAY: JAW JOINT', font=G.font(G.FB, 80), fill=G.TXT, anchor='mm')
    j = Image.new('L', (PW, PH), 0); j.paste(JAW_OUT if locked else JAW_IN, (LOCK_DX, LOCK_DY) if locked else (0, 0))
    pan = ImageChops.lighter(ImageChops.lighter(SK, UP), j)
    nz = Image.effect_noise((PW, PH), 22).filter(ImageFilter.GaussianBlur(1))
    pan = ImageChops.add(pan.filter(ImageFilter.GaussianBlur(1.6)), ImageChops.multiply(nz, Image.new('L', (PW, PH), 60)))
    pan = ImageChops.lighter(pan, Image.new('L', (PW, PH), 22))
    im.paste(Image.merge('RGB', (pan, pan, pan)), (PX, PY)); d = ImageDraw.Draw(im)
    d.rectangle((PX, PY, PX + PW, PY + PH), outline=(60, 84, 100), width=6)
    fx, fy = PX + FOSSA[0], PY + FOSSA[1]
    if locked:
        d.ellipse((fx - 52, fy - 40, fx + 52, fy + 46), outline=G.YEL, width=8)
        d.text((fx + 30, fy + 170), 'EMPTY SOCKET', font=G.font(G.FB, 50), fill=G.YEL, anchor='lm')
        d.line((fx + 25, fy + 46, fx + 55, fy + 140), fill=G.YEL, width=8)
        bx = fx + LOCK_DX
        d.line((fx - 40, fy - 95, bx + 50, fy - 95), fill=G.RED, width=14)
        d.polygon([(bx + 15, fy - 95), (bx + 60, fy - 122), (bx + 60, fy - 68)], fill=G.RED)
        d.multiline_text((PX + PW - 175, PY + PH - 150), 'OUT OF\nSOCKET', font=G.font(G.FB, 64), fill=G.RED, anchor='mm', align='center')
    else:
        d.ellipse((fx - 52, fy - 40, fx + 52, fy + 46), outline=G.GRN, width=8)
        d.multiline_text((PX + PW - 175, PY + PH - 150), 'BACK\nIN', font=G.font(G.FB, 64), fill=G.GRN, anchor='mm', align='center')
    d.text((PX + 40, PY + 40), 'FRONT', font=G.font(G.FE, 40), fill=G.DIM, anchor='lm')
    return im


if __name__ == '__main__':
    card(True).save(os.path.join(G.OUT, 'out_bp3d.png')); card(False).save(os.path.join(G.OUT, 'in_bp3d.png'))
    print('cards ->', G.OUT, 'condyle', COND.round(1))
