# Odd Atlas tornado Short - data prep (runs before Blender; numpy + Pillow only).
# Builds bright stylised Earth textures from NASA Blue Marble (May 2004), real elevation from
# AWS Terrain Tiles (Mapzen terrarium: SRTM/GMTED/ETOPO1), Natural Earth borders, SPC tornado starts.
# usage: python3 prep.py OUTDIR
import sys, os, json, math, io, csv, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
Image.MAX_IMAGE_PIXELS = None
OUT = sys.argv[1] if len(sys.argv) > 1 else 'tor_assets'
CACHE = os.path.join(OUT, 'cache'); os.makedirs(CACHE, exist_ok=True)
BM = 'https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-topography-bathymetry/may/world.topo.bathy.200405.3x21600x10800.jpg'
NE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/'
SPC = 'https://www.spc.noaa.gov/wcm/data/1950-2023_actual_tornadoes.csv'
TT = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
REG = {  # name: lon0, lon1, lat0, lat1, texture px/deg, dem step deg, dem zoom
    'na': (-136, -54, 9, 63, 60, 0.08, 5),
    'eu': (-14, 34, 33, 62, 60, 0.05, 5),
}

def get(url, name):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        for k in range(4):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'oddatlas-prep/1.0'})
                d = urllib.request.urlopen(req, timeout=120).read(); open(p, 'wb').write(d); break
            except Exception as e:
                print('retry', url, e)
        else:
            raise SystemExit('download failed ' + url)
    return p

def merc_px(lon, lat, z):
    n = 256 * 2 ** z
    x = (lon + 180) / 360 * n
    la = np.radians(np.clip(lat, -85.05, 85.05))
    y = (1 - np.log(np.tan(la) + 1 / np.cos(la)) / math.pi) / 2 * n
    return x, y

def dem(lon0, lon1, lat0, lat1, nx, ny, z):
    lons = np.linspace(lon0, lon1, nx); lats = np.linspace(lat1, lat0, ny)
    LO, LA = np.meshgrid(lons, lats)
    X, Y = merc_px(LO, LA, z)
    tx0, tx1 = int(X.min() // 256), int(X.max() // 256); ty0, ty1 = int(Y.min() // 256), int(Y.max() // 256)
    nt = 2 ** z
    mos = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32)
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            p = get(TT.format(z=z, x=tx % nt, y=ty), f't{z}_{tx % nt}_{ty}.png')
            a = np.asarray(Image.open(p).convert('RGB'), np.float32)
            mos[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    fx = np.clip(X - tx0 * 256 - 0.5, 0, mos.shape[1] - 1.001); fy = np.clip(Y - ty0 * 256 - 0.5, 0, mos.shape[0] - 1.001)
    x0 = fx.astype(int); y0 = fy.astype(int); ax = fx - x0; ay = fy - y0
    v = (mos[y0, x0] * (1 - ax) * (1 - ay) + mos[y0, x0 + 1] * ax * (1 - ay) + mos[y0 + 1, x0] * (1 - ax) * ay + mos[y0 + 1, x0 + 1] * ax * ay)
    return v.astype(np.float32)

def stylise(rgb, h):
    """rgb uint8 HxWx3 Blue Marble, h metres same size -> bright Odd Atlas look + water mask"""
    a = rgb.astype(np.float32) / 255
    water = (h <= 2) & (a[..., 2] > a[..., 0] + 0.02)
    # land: brighter, more saturated, a touch greener
    g = a.mean(-1, keepdims=True)
    land = np.clip(g + (a - g) * 1.45, 0, 1) ** 0.72
    land = np.clip(land * np.array([1.02, 1.08, 0.95]) + 0.03, 0, 1)
    d = np.clip(-h, 0, 6000)
    t = np.clip(d / 3500, 0, 1)[..., None] ** 0.6
    shallow = np.array([0.42, 0.84, 0.90]); deep = np.array([0.13, 0.50, 0.86])
    sea = shallow * (1 - t) + deep * t
    m = water[..., None].astype(np.float32)
    m = np.asarray(Image.fromarray((m[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255
    out = land * (1 - m) + sea * m
    return (np.clip(out, 0, 1) * 255).astype(np.uint8), (m[..., 0] * 255).astype(np.uint8)

def lines(feats):
    for f in feats:
        g = f['geometry']
        if g is None: continue
        cs = g['coordinates']
        if g['type'] == 'LineString': yield cs
        elif g['type'] == 'MultiLineString': yield from cs
        elif g['type'] == 'Polygon': yield from cs
        elif g['type'] == 'MultiPolygon':
            for p in cs: yield from p

def draw_lines(img, feats, lon0, lat1, ppd, col, w):
    dr = ImageDraw.Draw(img, 'RGBA')
    for ln in lines(feats):
        pts = [((x - lon0) * ppd, (lat1 - y) * ppd) for x, y in ln]
        if len(pts) > 1: dr.line(pts, fill=col, width=w, joint='curve')

def main():
    bm = Image.open(get(BM, 'bm21600.jpg')).convert('RGB')
    adm = json.load(open(get(NE + 'ne_50m_admin_0_boundary_lines_land.geojson', 'b0.json')))['features']
    st = json.load(open(get(NE + 'ne_50m_admin_1_states_provinces_lines.geojson', 'b1.json')))['features']
    st = [f for f in st if f['properties'].get('adm0_a3') in ('USA', 'CAN', 'MEX')]
    # ---- globe texture 8192x4096 + globe dem 0.5 deg
    W, H = 8192, 4096
    g = np.asarray(bm.resize((W, H), Image.LANCZOS))
    hg = dem(-180, 180, -85, 85, 2048, 968, 4)
    hfull = np.zeros((1024, 2048), np.float32) - 3000
    r0 = int(round(5 / 180 * 1024)); hfull[r0:r0 + 968] = hg
    hh = np.asarray(Image.fromarray(hfull).resize((W, H), Image.BILINEAR))
    col, wm = stylise(g, hh)
    im = Image.fromarray(col)
    draw_lines(im, adm, -180, 90, W / 360, (255, 255, 255, 150), 3)
    im.save(os.path.join(OUT, 'globe_col.jpg'), quality=92)
    Image.fromarray(wm).resize((W // 2, H // 2)).save(os.path.join(OUT, 'globe_water.png'))
    gh = dem(-180, 180, -89.5, 89.5, 721, 361, 3)
    np.save(os.path.join(OUT, 'globe_h.npy'), np.clip(gh, 0, None).astype(np.float32))
    # ---- regional patches
    for name, (lo0, lo1, la0, la1, ppd, step, z) in REG.items():
        x0 = int((lo0 + 180) * 60); x1 = int((lo1 + 180) * 60); y0 = int((90 - la1) * 60); y1 = int((90 - la0) * 60)
        crop = bm.crop((x0, y0, x1, y1))
        cw, ch = crop.size
        hreg = dem(lo0, lo1, la0, la1, cw // 2, ch // 2, z + 1)
        hreg = np.asarray(Image.fromarray(hreg).resize((cw, ch), Image.BILINEAR))
        col, wm = stylise(np.asarray(crop), hreg)
        im = Image.fromarray(col)
        if name == 'na': draw_lines(im, st, lo0, la1, ppd, (255, 255, 255, 70), 2)
        draw_lines(im, adm, lo0, la1, ppd, (255, 255, 255, 170), 3)
        im.save(os.path.join(OUT, f'{name}_col.jpg'), quality=92)
        Image.fromarray(wm).save(os.path.join(OUT, f'{name}_water.png'))
        nx = int(round((lo1 - lo0) / step)) + 1; ny = int(round((la1 - la0) / step)) + 1
        hd = dem(lo0, lo1, la0, la1, nx, ny, z)
        np.save(os.path.join(OUT, f'{name}_h.npy'), np.clip(hd, 0, None).astype(np.float32))
        print(name, im.size, hd.shape, float(hd.max()))
    # ---- country pieces (lon/lat rings): USA lower 48, England
    sub = json.load(open(get(NE + 'ne_50m_admin_0_map_subunits.geojson', 'sub.json')))['features']
    pieces = {}
    for f in sub:
        p = f['properties']; nm = p.get('SUBUNIT') or p.get('NAME')
        key = {'United States': 'usa', 'England': 'eng'}.get(nm)
        if not key: continue
        g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        keep = []
        for poly in polys:
            ring = poly[0]; xs = [c[0] for c in ring]; ys = [c[1] for c in ring]
            area = abs(sum(xs[i] * ys[i + 1] - xs[i + 1] * ys[i] for i in range(len(ring) - 1))) / 2
            if key == 'usa' and not (-126 < np.mean(xs) < -66 and 24 < np.mean(ys) < 50): continue
            if area < (0.3 if key == 'usa' else 0.02): continue
            keep.append(ring)
        pieces[key] = keep
        print(key, len(keep), sum(len(r) for r in keep))
    json.dump(pieces, open(os.path.join(OUT, 'pieces.json'), 'w'))
    # ---- SPC tornado start points, one real year (2015: 1,177 tornadoes)
    rows = list(csv.DictReader(io.open(get(SPC, 'spc.csv'), encoding='latin-1')))
    pts = []
    for r in rows:
        if r['yr'] != '2015': continue
        lo, la = float(r['slon']), float(r['slat'])
        if -126 < lo < -66 and 24 < la < 50: pts.append((lo, la))
    pts = sorted(set(pts))
    json.dump(pts, open(os.path.join(OUT, 'dots.json'), 'w'))
    print('dots', len(pts))
    # ---- 1948 sepia map of Oklahoma (vector, paper look) + forecast sheet
    sepia_map(st, OUT); forecast(OUT)

def font(sz, bold=True):
    p = get('https://github.com/google/fonts/raw/main/ofl/courierprime/CourierPrime-Bold.ttf', 'CourierPrime-Bold.ttf')
    return ImageFont.truetype(p, sz)

def paper(w, h, seed):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h // 8, w // 8)).astype(np.float32)
    n = np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC))
    base = np.array([236, 220, 182], np.float32)
    yy, xx = np.mgrid[0:h, 0:w]; v = 1 - 0.18 * (((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) * 2.2)
    a = base[None, None] * v[..., None] + n[..., None] * 5
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def sepia_map(st, out):
    lo0, lo1, la0, la1 = -104.5, -92.5, 31.5, 39.5
    W, H = 3000, 2000; s = W / (lo1 - lo0)
    im = paper(W, H, 1); dr = ImageDraw.Draw(im, 'RGBA')
    P = lambda x, y: ((x - lo0) * s, (la1 - y) * s * 1.0)
    for x in np.arange(-104, -92, 1): dr.line([P(x, la0), P(x, la1)], fill=(120, 90, 50, 50), width=2)
    for y in np.arange(32, 40, 1): dr.line([P(lo0, y), P(lo1, y)], fill=(120, 90, 50, 50), width=2)
    adm1 = json.load(open(get(NE + 'ne_50m_admin_1_states_provinces.geojson', 'a1.json')))['features']
    for f in adm1:
        if f['properties'].get('adm0_a3') != 'USA': continue
        ok = f['properties'].get('postal') == 'OK'
        g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for poly in polys:
            pts = [P(x, y) for x, y in poly[0]]
            dr.polygon(pts, fill=(205, 160, 95, 120) if ok else (225, 205, 160, 60), outline=(95, 65, 35, 255))
            dr.line(pts + [pts[0]], fill=(95, 65, 35, 230), width=6 if ok else 4)
    f1 = font(64)
    for nm, x, y in [('OKLAHOMA', -98.6, 35.9), ('TEXAS', -100.5, 32.6), ('KANSAS', -98.0, 38.7), ('ARKANSAS', -93.4, 34.9)]:
        tw = dr.textlength(nm, font=f1); px, py = P(x, y); dr.text((px - tw / 2, py - 32), nm, font=f1, fill=(90, 60, 30, 200))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(os.path.join(out, 'map1948.jpg'), quality=92)

def forecast(out):
    W, H = 1400, 1800
    im = paper(W, H, 2); dr = ImageDraw.Draw(im, 'RGBA')
    f1, f2 = font(92), font(54)
    dr.text((110, 130), 'TORNADO', font=f1, fill=(40, 30, 25)); dr.text((110, 240), 'FORECAST', font=f1, fill=(40, 30, 25))
    dr.line([(110, 370), (W - 110, 370)], fill=(40, 30, 25), width=5)
    for i, t in enumerate(['TINKER AIR FORCE BASE', 'OKLAHOMA', '', 'CONDITIONS MATCH', 'THE LAST STORM.', '', 'TORNADO LIKELY.', 'SECURE AIRCRAFT.']):
        dr.text((110, 430 + i * 92), t, font=f2, fill=(45, 35, 30))
    # two little weather sketches: same pattern
    for k, x in enumerate([150, 760]):
        dr.rectangle([x, 1270, x + 490, 1650], outline=(60, 45, 35), width=4)
        for r in (60, 110, 160):
            dr.arc([x + 245 - r, 1460 - r * 0.7, x + 245 + r, 1460 + r * 0.7], 200, 520, fill=(60, 45, 35), width=4)
        dr.line([(x + 100, 1600), (x + 260, 1470), (x + 420, 1330)], fill=(170, 40, 30), width=7)
    im.save(os.path.join(out, 'forecast.jpg'), quality=92)

if __name__ == '__main__':
    main()
