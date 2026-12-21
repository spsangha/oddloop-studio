# Odd Atlas tornado - Dixie Alley change map (decals dixie_dn.png / dixie_up.png / dixie.png), a simple honest schematic
# after Gensini & Brooks 2018 (npj Clim Atmos Sci 1:38, https://www.nature.com/articles/s41612-018-0048-2):
# fewer tornadoes over the central and southern Great Plains, more over the Mid-South / Southeast and lower Midwest.
# Heat is drawn on U.S. land only (Natural Earth 1:50m states, lakes cut out), soft inside, hard at the coast.
# usage: python3 prep_dixie.py ne_50m_admin_1_states_provinces_lakes.geojson OUTDIR
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, binary_erosion

SRC, OUT = sys.argv[1], sys.argv[2]
lo0, lo1, la0, la1, ppd = -110, -74, 25, 49, 32           # same box as before (the 3D decal mesh uses it)
W, H = (lo1 - lo0) * ppd, (la1 - la0) * ppd
BLUE_ST = {'OK': 1.0, 'KS': 1.0, 'TX': 1.0, 'CO': 1.0}     # fewer: central + southern Plains
RED_ST = {'MS': 1.0, 'AL': 1.0, 'AR': 1.0, 'TN': 1.0, 'KY': 0.85, 'MO': 0.8, 'IL': 0.75, 'IN': 0.75}   # more: Mid-South + nearby

def px(lo, la): return ((lo - lo0) * ppd, (la1 - la) * ppd)
def raster(feats):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for f in feats:
        g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for p in polys:
            d.polygon([px(*c[:2]) for c in p[0]], fill=255)
            for hole in p[1:]: d.polygon([px(*c[:2]) for c in hole], fill=0)
    return np.asarray(im) / 255.0

fs = [f for f in json.load(open(SRC))['features'] if f['properties'].get('adm0_a3') == 'USA']
by = {f['properties']['postal']: f for f in fs}
land = raster(fs)
land = binary_erosion(land > 0.5, iterations=2).astype(float)          # ~0.06 deg inside the coast: never on the sea
land = np.minimum(land, gaussian_filter(land, 0.6))                    # anti-aliased coast edge, still inside
LO, LA = np.meshgrid(lo0 + (np.arange(W) + 0.5) / ppd, la1 - (np.arange(H) + 0.5) / ppd)

def zone(states, centre, spread):
    m = np.zeros((H, W))
    for s, k in states.items():
        r = raster([by[s]]) * k
        if s == 'TX': r *= np.clip((LA - 29.3) / 1.2, 0, 1) * np.clip((-95.6 - LO) / 1.0, 0, 1)   # Plains Texas, not the Gulf coast
        if s == 'CO': r *= np.clip((LO + 105.5) / 1.0, 0, 1)                                    # eastern plains, not the Rockies
        m = np.maximum(m, r)
    m = gaussian_filter(m, 1.3 * ppd)                                   # soft edges between zones and into neighbours
    g = np.exp(-(((LO - centre[0]) / spread[0]) ** 2 + ((LA - centre[1]) / spread[1]) ** 2) / 2)
    return np.clip(m * (0.15 + 0.85 * g), 0, 1)

b_ = zone(BLUE_ST, (-99.3, 36.3), (3.8, 3.6))
r_ = zone(RED_ST, (-88.3, 35.0), (3.8, 3.2))
net = b_ - r_                                                                   # one colour per place, a soft neutral seam between them
dn = np.clip(net * 1.15, 0, 1) * land; up = np.clip(-net * 1.15, 0, 1) * land
blue = np.array([0.1, 0.35, 0.95]); red = np.array([0.86, 0.1, 0.08])
def rgba(part, col):
    a = np.clip(part, 0, 1) ** 0.75 * 0.85
    im = np.zeros((H, W, 4)); im[..., :3] = col; im[..., 3] = a
    return Image.fromarray((im * 255).astype(np.uint8), 'RGBA')
os.makedirs(OUT, exist_ok=True)
rgba(dn, blue).save(os.path.join(OUT, 'dixie_dn.png')); rgba(up, red).save(os.path.join(OUT, 'dixie_up.png'))
both = Image.alpha_composite(rgba(dn, blue), rgba(up, red)); both.save(os.path.join(OUT, 'dixie.png'))
old = json.load(open(os.path.join(OUT, 'dixie.json'))) if os.path.exists(os.path.join(OUT, 'dixie.json')) else {}
old.update({'box': [lo0, lo1, la0, la1], 'schematic': 'Gensini & Brooks 2018'}); json.dump(old, open(os.path.join(OUT, 'dixie.json'), 'w'))
sea = (1 - (land > 0)) ; print('sea pixels with heat:', int(((dn + up) * sea > 0.01).sum()), 'blue max', dn.max().round(2), 'red max', up.max().round(2))
