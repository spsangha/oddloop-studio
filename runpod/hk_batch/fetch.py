#!/usr/bin/env python3
"""HK render library - asset fetch. Runs ON THE POD (or tiny in DRYRUN).
Downloads free public data into $HKB_DATA (default ./data):
  * OpenFreeMap vector tiles (OSM, ODbL) -> building footprints + heights
  * AWS / Mapzen terrain tiles (terrarium PNG, open data) -> elevation grids
  * Poly Haven HDRIs (CC0)
Pure python (stdlib only: urllib, zlib, gzip, struct, json). Any failure is
logged and skipped - scenes fall back to procedural geometry.
"""
import os, sys, json, math, gzip, zlib, struct, urllib.request, time

DATA = os.environ.get('HKB_DATA', os.path.join(os.getcwd(), 'data'))
DRY = os.environ.get('DRYRUN') == '1'
os.makedirs(DATA, exist_ok=True)
LON0, LAT0 = 114.17, 22.29          # shared local origin (metres east/north)
KX = 111320.0 * math.cos(math.radians(LAT0)); KY = 110574.0
UA = {'User-Agent': 'oddloop-hk-render-library/1.0 (contact via github spsangha)'}
LOG = []

def log(*a):
    s = ' '.join(str(x) for x in a); print('[fetch]', s, flush=True); LOG.append(s)

def get(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                b = r.read()
            if b[:2] == b'\x1f\x8b':
                b = gzip.decompress(b)
            return b
        except Exception as e:
            err = e; time.sleep(1 + k)
    raise err

def to_xy(lon, lat):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)

def tile_range(bbox, z):
    w, s, e, n = bbox
    def tx(lon): return int((lon + 180) / 360 * 2 ** z)
    def ty(lat):
        r = math.radians(lat)
        return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2 ** z)
    return range(tx(w), tx(e) + 1), range(ty(n), ty(s) + 1)

def tile_lonlat(z, x, y):
    n = 2 ** z
    lon = x / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    return lon, lat

# ---------------- minimal Mapbox Vector Tile decoder -----------------
def varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 0x7f) << s; s += 7
        if c < 0x80: return r, i

def fields(b):
    i = 0; L = len(b)
    while i < L:
        key, i = varint(b, i); f, t = key >> 3, key & 7
        if t == 0: v, i = varint(b, i)
        elif t == 2:
            n, i = varint(b, i); v = b[i:i + n]; i += n
        elif t == 1: v = b[i:i + 8]; i += 8
        elif t == 5: v = b[i:i + 4]; i += 4
        else: raise ValueError('wire type %d' % t)
        yield f, t, v

def packed(b):
    out = []; i = 0
    while i < len(b):
        v, i = varint(b, i); out.append(v)
    return out

def zz(n): return (n >> 1) ^ -(n & 1)

def value(b):
    for f, t, v in fields(b):
        if f == 1: return v.decode('utf8', 'replace')
        if f == 2: return struct.unpack('<f', v)[0]
        if f == 3: return struct.unpack('<d', v)[0]
        if f in (4, 5): return v
        if f == 6: return zz(v)
        if f == 7: return bool(v)

def layers(tile_bytes, want):
    out = {}
    for f, t, v in fields(tile_bytes):
        if f != 3: continue
        name = None; feats = []; keys = []; vals = []; ext = 4096
        for f2, t2, v2 in fields(v):
            if f2 == 1: name = v2.decode()
            elif f2 == 2: feats.append(v2)
            elif f2 == 3: keys.append(v2.decode())
            elif f2 == 4: vals.append(v2)
            elif f2 == 5: ext = v2
        if name not in want: continue
        vals = [value(x) for x in vals]; res = []
        for fb in feats:
            tags = {}; gtype = 0; geom = []
            for f3, t3, v3 in fields(fb):
                if f3 == 2:
                    p = packed(v3)
                    for a in range(0, len(p) - 1, 2): tags[keys[p[a]]] = vals[p[a + 1]]
                elif f3 == 3: gtype = v3
                elif f3 == 4: geom = packed(v3)
            res.append((gtype, tags, rings(geom)))
        out[name] = (ext, res)
    return out

def rings(g):
    rs = []; cur = []; x = y = 0; i = 0
    while i < len(g):
        c = g[i]; i += 1; cmd, cnt = c & 7, c >> 3
        if cmd == 7:
            if cur: rs.append(cur); cur = []
            continue
        for _ in range(cnt):
            x += zz(g[i]); y += zz(g[i + 1]); i += 2
            if cmd == 1 and cur: rs.append(cur); cur = []
            cur.append((x, y))
    if cur: rs.append(cur)
    return rs

def area(r):
    return sum(r[k][0] * r[(k + 1) % len(r)][1] - r[(k + 1) % len(r)][0] * r[k][1] for k in range(len(r))) / 2

# ---------------- areas ----------------
# bbox = (W, S, E, N)
BUILD_AREAS = {
    'central':  (114.140, 22.268, 114.195, 22.292),   # Sheung Wan - Central - Wan Chai - Causeway Bay edge
    'tst':      (114.160, 22.292, 114.182, 22.306),   # Tsim Sha Tsui waterfront
    'midlevels': (114.148, 22.272, 114.162, 22.284),
}
TERRAIN = {   # name: bbox, zoom
    'harbour':  ((114.12, 22.24, 114.22, 22.32), 13),
    'island':   ((114.10, 22.19, 114.27, 22.34), 12),
    'dragons':  ((114.225, 22.222, 114.255, 22.252), 14),
    'cove':     ((114.185, 22.225, 114.207, 22.245), 14),   # Repulse Bay
}
HDRIS = ['kloofendal_48d_partly_cloudy_puresky', 'qwantani_dusk_2_puresky', 'kloppenheim_02']

def tilejson():
    try:
        tj = json.loads(get('https://tiles.openfreemap.org/planet'))
        return tj['tiles'][0]
    except Exception as e:
        log('tilejson failed', e)
        return 'https://tiles.openfreemap.org/planet/20261115_080022_pt/{z}/{x}/{y}.pbf'

def fetch_buildings(name, bbox, tpl, z=14):
    out = os.path.join(DATA, 'bld_%s.json' % name)
    if os.path.exists(out): return
    xs, ys = tile_range(bbox, z); polys = []; seen = set()
    if DRY: xs, ys = xs[:1], ys[:1]
    for x in xs:
        for y in ys:
            try:
                b = get(tpl.format(z=z, x=x, y=y))
            except Exception as e:
                log('tile fail', z, x, y, e); continue
            L = layers(b, {'building'})
            if 'building' not in L: continue
            ext, feats = L['building']
            lon_a, lat_a = tile_lonlat(z, x, y); lon_b, lat_b = tile_lonlat(z, x + 1, y + 1)
            for gt, tags, rs in feats:
                if gt != 3: continue
                h = float(tags.get('render_height', 10) or 10)
                mh = float(tags.get('render_min_height', 0) or 0)
                for r in rs:
                    if len(r) < 3 or area(r) <= 0: continue   # outer rings only (y-down => positive)
                    pts = []
                    for px, py in r:
                        lon = lon_a + (lon_b - lon_a) * px / ext
                        lat = lat_a + (lat_b - lat_a) * py / ext
                        pts.append(to_xy(lon, lat))
                    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
                    lo, la = cx / KX + LON0, cy / KY + LAT0
                    if not (bbox[0] <= lo <= bbox[2] and bbox[1] <= la <= bbox[3]): continue
                    key = (round(cx, 0), round(cy, 0), round(h, 0))
                    if key in seen: continue          # tiles repeat features on borders
                    seen.add(key)
                    polys.append({'p': [[round(p[0], 1), round(p[1], 1)] for p in pts], 'h': h, 'mh': mh})
    json.dump({'origin': [LON0, LAT0], 'src': 'OpenStreetMap contributors (ODbL) via OpenFreeMap/OpenMapTiles',
               'b': polys}, open(out, 'w'))
    log('buildings', name, len(polys))

# ---- tiny PNG decoder (8-bit RGB/RGBA, non-interlaced) for terrarium tiles ----
def png_rgb(b):
    assert b[:8] == b'\x89PNG\r\n\x1a\n'
    i = 8; idat = b''; w = h = ct = 0
    while i < len(b):
        n = struct.unpack('>I', b[i:i + 4])[0]; typ = b[i + 4:i + 8]; d = b[i + 8:i + 8 + n]; i += 12 + n
        if typ == b'IHDR': w, h, bd, ct = struct.unpack('>IIBB', d[:10])
        elif typ == b'IDAT': idat += d
    bpp = {2: 3, 6: 4}[ct]; raw = zlib.decompress(idat); stride = w * bpp
    out = bytearray(h * stride); prev = bytearray(stride); p = 0
    for r in range(h):
        ft = raw[p]; p += 1; line = bytearray(raw[p:p + stride]); p += stride
        for k in range(stride):
            a = line[k - bpp] if k >= bpp else 0; c = prev[k - bpp] if k >= bpp else 0; up = prev[k]
            if ft == 1: line[k] = (line[k] + a) & 255
            elif ft == 2: line[k] = (line[k] + up) & 255
            elif ft == 3: line[k] = (line[k] + ((a + up) >> 1)) & 255
            elif ft == 4:
                pp = a + up - c; pa, pb, pc = abs(pp - a), abs(pp - up), abs(pp - c)
                line[k] = (line[k] + (a if pa <= pb and pa <= pc else (up if pb <= pc else c))) & 255
        out[r * stride:(r + 1) * stride] = line; prev = line
    return w, h, bpp, out

def fetch_terrain(name, bbox, z):
    out = os.path.join(DATA, 'dem_%s.json' % name)
    if os.path.exists(out): return
    xs, ys = tile_range(bbox, z)
    if DRY: z = max(z - 3, 9); xs, ys = tile_range(bbox, z)
    nx, ny = len(xs), len(ys); S = 256 // (2 if not DRY else 8)   # keep 128 px per tile (8 m@z14)
    grid = [[0.0] * (nx * S) for _ in range(ny * S)]
    for ix, x in enumerate(xs):
        for iy, y in enumerate(ys):
            try:
                w, h, bpp, px = png_rgb(get('https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png' % (z, x, y)))
            except Exception as e:
                log('dem fail', z, x, y, e); continue
            st = 256 // S
            for r in range(S):
                for c in range(S):
                    o = ((r * st) * w + c * st) * bpp
                    hgt = px[o] * 256 + px[o + 1] + px[o + 2] / 256 - 32768
                    grid[iy * S + r][ix * S + c] = round(hgt, 1)
    lon_a, lat_a = tile_lonlat(z, xs[0], ys[0]); lon_b, lat_b = tile_lonlat(z, xs[-1] + 1, ys[-1] + 1)
    x0, y0 = to_xy(lon_a, lat_a); x1, y1 = to_xy(lon_b, lat_b)
    json.dump({'src': 'Terrain Tiles (Mapzen/AWS Open Data; SRTM, etc.)', 'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1,
               'nx': nx * S, 'ny': ny * S, 'z': grid}, open(out, 'w'))
    log('terrain', name, nx * S, 'x', ny * S, 'z%d' % z)

def fetch_hdri(name, res):
    out = os.path.join(DATA, '%s.hdr' % name)
    if os.path.exists(out): return
    try:
        b = get('https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/%s/%s_%s.hdr' % (res, name, res))
        open(out, 'wb').write(b); log('hdri', name, len(b) // 1024, 'KB')
    except Exception as e:
        log('hdri fail', name, e)

if __name__ == '__main__':
    tpl = tilejson(); log('tiles', tpl)
    for k, bb in BUILD_AREAS.items():
        if DRY and k != 'central': continue
        try: fetch_buildings(k, bb, tpl)
        except Exception as e: log('bld fail', k, e)
    for k, (bb, z) in TERRAIN.items():
        if DRY and k not in ('harbour', 'dragons'): continue
        try: fetch_terrain(k, bb, z)
        except Exception as e: log('dem fail', k, e)
    for h in (HDRIS[:1] if DRY else HDRIS):
        fetch_hdri(h, '1k' if DRY else '2k')
    open(os.path.join(DATA, 'fetch_log.txt'), 'w').write('\n'.join(LOG))
