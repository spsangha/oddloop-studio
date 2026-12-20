# Gather public data for the photoreal scene (runs on the GitHub runner, no Blender).
#  - OpenStreetMap buildings (ODbL) for Central / Admiralty / Sheung Wan / Wan Chai via Overpass
#  - AWS Terrain Tiles (Terrarium, public) for the real Victoria Peak terrain
#  - Poly Haven HDRI (CC0) for a real sky
# Output: data/buildings.json, data/terrain.npy (+ meta), data/sky.hdr
import json, math, os, sys, urllib.request, urllib.parse
import numpy as np, cv2

os.makedirs('data', exist_ok=True)
LAT0, LON0 = 22.2900, 114.1650   # local origin in the harbour
UA = {'User-Agent': 'oddloop-studio render (github actions)'}
def xy(lat, lon):
    return ((lon - LON0) * 111320 * math.cos(math.radians(LAT0)), (lat - LAT0) * 110574)

def get(url, data=None, tries=4):
    for t in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            return urllib.request.urlopen(req, timeout=180).read()
        except Exception as e:
            print('retry', url[:80], e)
    raise SystemExit('download failed ' + url)

# ---- buildings ----
S, W, N, E = 22.268, 114.140, 22.2905, 114.190
q = f'[out:json][timeout:150];(way["building"]({S},{W},{N},{E}););out tags geom;'
osm = None
import time
for attempt in range(3):
    for ep in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
               'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.private.coffee/api/interpreter'):
        try:
            raw = get(ep, urllib.parse.urlencode({'data': q}).encode(), tries=1)
            osm = json.loads(raw); print('overpass ok', ep); break
        except BaseException as e:
            print('overpass fail', ep, str(e)[:80])
    if osm: break
    time.sleep(20)
if not osm: raise SystemExit('no OSM data')
blds = []
for el in osm['elements']:
    g = el.get('geometry'); t = el.get('tags', {})
    if not g or len(g) < 4: continue
    pts = [xy(p['lat'], p['lon']) for p in g][:-1]
    h = None
    for k in ('height', 'building:height'):
        try: h = float(t[k].replace('m', '').strip()); break
        except Exception: pass
    if h is None and 'building:levels' in t:
        try: h = float(t['building:levels']) * 3.3
        except Exception: pass
    blds.append({'pts': pts, 'h': h, 'name': t.get('name:en', t.get('name', '')), 'tagged': h is not None})
json.dump(blds, open('data/buildings.json', 'w'))
print('buildings', len(blds), 'with height', sum(b['tagged'] for b in blds))

# ---- terrain (Terrarium tiles, zoom 14) ----
Z = 14
def tile(lat, lon):
    n = 2 ** Z
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
tx0, ty0 = tile(22.300, 114.120); tx1, ty1 = tile(22.250, 114.215)
rows = []
for ty in range(ty0, ty1 + 1):
    row = []
    for tx in range(tx0, tx1 + 1):
        b = get(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{tx}/{ty}.png')
        im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)[:, :, ::-1].astype(np.float64)
        row.append(im[:, :, 0] * 256 + im[:, :, 1] + im[:, :, 2] / 256 - 32768)
    rows.append(np.hstack(row))
dem = np.vstack(rows).astype(np.float32)
def tile2ll(tx, ty):
    n = 2 ** Z
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty / n)))), tx / n * 360 - 180
latN, lonW = tile2ll(tx0, ty0); latS, lonE = tile2ll(tx1 + 1, ty1 + 1)
x0, yN = xy(latN, lonW); x1, yS = xy(latS, lonE)
np.save('data/terrain.npy', dem)
json.dump({'x0': x0, 'x1': x1, 'yN': yN, 'yS': yS, 'shape': dem.shape}, open('data/terrain.json', 'w'))
print('terrain', dem.shape, 'max', float(dem.max()))

# ---- Poly Haven HDRI (CC0) ----
hid = os.environ.get('HDRI', 'kloofendal_48d_partly_cloudy_puresky')
files = json.loads(get(f'https://api.polyhaven.com/files/{hid}'))
url = files['hdri']['4k']['hdr']['url']
open('data/sky.hdr', 'wb').write(get(url))
print('hdri', hid, os.path.getsize('data/sky.hdr'))
# find the sun in the HDRI and work out the rotation that puts it at the real compass bearing
im = cv2.imread('data/sky.hdr', cv2.IMREAD_ANYDEPTH | cv2.IMREAD_COLOR)
lum = im.sum(axis=2); lum = cv2.GaussianBlur(lum, (31, 31), 0)
r, c = np.unravel_index(np.argmax(lum), lum.shape)
u = (c + 0.5) / lum.shape[1]; elev = 90 - (r + 0.5) / lum.shape[0] * 180
bearing = float(os.environ.get('SUNBEARING', '255'))
alpha = 2 * math.pi * (u - 0.5); gamma = math.pi + alpha  # Blender: u = 0.5 - atan2(y,-x)/2pi
psi = math.atan2(math.cos(math.radians(bearing)), math.sin(math.radians(bearing)))
rot = math.degrees(gamma - psi)
open('data/skyrot.txt', 'w').write(str(rot))
print('sun u', round(u, 3), 'elev', round(elev, 1), 'rotation', round(rot, 1))
