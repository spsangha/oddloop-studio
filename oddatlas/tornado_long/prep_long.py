# Odd Atlas tornado long video - extra data prep (after prep.py). numpy + Pillow only.
# Adds: South Asia relief patch (Bangladesh), the Dixie change map from the SPC tornado database,
# real SPC tracks for 27 April 2011 and Moore 2013, Tri-State 1925 path through the towns NWS lists.
# usage: python3 prep_long.py OUTDIR
import sys, os, json, io, csv
import numpy as np
from PIL import Image, ImageFilter
import prep
OUT = sys.argv[1] if len(sys.argv) > 1 else 'tor_assets'
prep.OUT = OUT; prep.CACHE = os.path.join(OUT, 'cache'); os.makedirs(prep.CACHE, exist_ok=True)
get = prep.get

def sa_patch():
    lo0, lo1, la0, la1, ppd, step, z = 78, 102, 14, 32, 60, 0.05, 5
    bm = Image.open(get(prep.BM, 'bm21600.jpg')).convert('RGB')
    adm = json.load(open(get(prep.NE + 'ne_50m_admin_0_boundary_lines_land.geojson', 'b0.json')))['features']
    crop = bm.crop((int((lo0 + 180) * 60), int((90 - la1) * 60), int((lo1 + 180) * 60), int((90 - la0) * 60)))
    cw, ch = crop.size
    h = prep.dem(lo0, lo1, la0, la1, cw // 2, ch // 2, z + 1)
    h = np.asarray(Image.fromarray(h).resize((cw, ch), Image.BILINEAR))
    col, wm = prep.stylise(np.asarray(crop), h)
    im = Image.fromarray(col); prep.draw_lines(im, adm, lo0, la1, ppd, (255, 255, 255, 170), 3)
    im.save(os.path.join(OUT, 'sa_col.jpg'), quality=92); Image.fromarray(wm).save(os.path.join(OUT, 'sa_water.png'))
    nx = int(round((lo1 - lo0) / step)) + 1; ny = int(round((la1 - la0) / step)) + 1
    np.save(os.path.join(OUT, 'sa_h.npy'), np.clip(prep.dem(lo0, lo1, la0, la1, nx, ny, z), 0, None).astype(np.float32))
    print('sa', im.size)

def spc():
    rows = list(csv.DictReader(io.open(get(prep.SPC, 'spc.csv'), encoding='latin-1')))
    # change map: tornado starts per cell, 1979-1997 vs 1998-2016 (two equal 19-year halves of the 1979-2016 record),
    # each half as a share of its own US total, so a rise means "a bigger share of America's tornadoes".
    lo0, lo1, la0, la1, ppd = -110, -74, 25, 49, 4
    W, H = int((lo1 - lo0) * ppd), int((la1 - la0) * ppd)
    A = np.zeros((2, H, W))
    for r in rows:
        y = int(r['yr'])
        if not 1979 <= y <= 2016: continue
        k = 0 if y <= 1997 else 1
        lo, la = float(r['slon']), float(r['slat'])
        if lo0 < lo < lo1 and la0 < la < la1: A[k, int((la1 - la) * ppd), int((lo - lo0) * ppd)] += 1
    from scipy.ndimage import gaussian_filter
    S = [gaussian_filter(a, 1.6 * ppd) for a in A]
    tot = [a.sum() for a in A]; print('halves', tot)
    S = [s / t for s, t in zip(S, tot)]
    d = (S[1] - S[0]); m = np.abs(d).max(); d = d / m
    dens = (S[0] + S[1]) / 2; dens = np.clip(dens / np.percentile(dens, 99), 0, 1)
    up = np.clip(d, 0, 1); dn = np.clip(-d, 0, 1)
    rgb = np.zeros((H, W, 3)); rgb[...] = [1, 1, 1]
    red = np.array([0.86, 0.1, 0.08]); blue = np.array([0.1, 0.35, 0.95])
    rgb = rgb * (1 - up[..., None]) + red * up[..., None]; rgb = rgb * (1 - dn[..., None]) + blue * dn[..., None]
    a = np.clip(np.maximum(up, dn) * 1.6, 0, 1) ** 0.8 * 0.85
    img = np.dstack([rgb, a]); img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(img, 'RGBA').resize((W * 8, H * 8), Image.BICUBIC).save(os.path.join(OUT, 'dixie.png'))
    for nm, part, col in (('dixie_dn.png', dn, blue), ('dixie_up.png', up, red)):
        im2 = np.zeros((H, W, 4)); im2[..., :3] = col; im2[..., 3] = np.clip(part * 1.6, 0, 1) ** 0.8 * 0.85
        Image.fromarray((im2 * 255).astype(np.uint8), 'RGBA').resize((W * 8, H * 8), Image.BICUBIC).save(os.path.join(OUT, nm))
    json.dump({'box': [lo0, lo1, la0, la1], 'halves': tot}, open(os.path.join(OUT, 'dixie.json'), 'w'))
    # 27 April 2011 tracks (CST times) and Moore 20 May 2013 track
    tr = []
    for r in rows:
        if r['date'] == '2011-04-27':
            tr.append([float(r['slon']), float(r['slat']), float(r['elon']) or float(r['slon']), float(r['elat']) or float(r['slat']), r['time'], int(r['mag'])])
        if r['date'] == '2013-05-20' and r['mag'] == '5':
            json.dump([float(r['slon']), float(r['slat']), float(r['elon']), float(r['elat'])], open(os.path.join(OUT, 'moore.json'), 'w'))
            print('moore', r['slon'], r['slat'], r['elon'], r['elat'], r['len'])
    tr.sort(key=lambda x: x[4]); json.dump(tr, open(os.path.join(OUT, 'apr2011.json'), 'w')); print('2011-04-27 rows', len(tr))

# Tri-State path through the towns NWS Paducah names (start 3 mi NNW of Ellington MO, end 3 mi SW of Petersburg IN)
TRI = [(-90.99, 37.28), (-90.70, 37.36), (-90.00, 37.52), (-89.48, 37.72), (-89.34, 37.76), (-89.23, 37.82), (-88.93, 37.90),
       (-88.64, 37.98), (-88.25, 38.08), (-87.91, 38.20), (-87.57, 38.36), (-87.33, 38.46)]
def order1887():
    W, H = 1400, 1800
    im = prep.paper(W, H, 3); from PIL import ImageDraw
    dr = ImageDraw.Draw(im, 'RGBA'); f1, f2, f3 = prep.font(70), prep.font(50), prep.font(96)
    def c(y, t, f, col=(45, 35, 30)):
        tw = dr.textlength(t, font=f); dr.text(((W - tw) / 2, y), t, font=f, fill=col)
    c(150, 'SIGNAL SERVICE', f1); c(240, 'U.S. ARMY', f1)
    dr.line([(140, 360), (W - 140, 360)], fill=(45, 35, 30), width=5)
    c(430, '1887', f3)
    c(640, 'TORNADO', f3); c(760, 'FORECASTS', f3)
    c(930, 'ENDED', f3, (150, 30, 25))
    dr.line([(140, 1120), (W - 140, 1120)], fill=(45, 35, 30), width=3)
    c(1180, 'ORDER OF THE', f2); c(1250, 'CHIEF SIGNAL OFFICER', f2)
    im.save(os.path.join(OUT, 'order1887.jpg'), quality=92)

if __name__ == '__main__':
    order1887()
    if os.environ.get('ONLY') == 'order': sys.exit(0)
    sa_patch(); spc()
    json.dump(TRI, open(os.path.join(OUT, 'tristate.json'), 'w'))
