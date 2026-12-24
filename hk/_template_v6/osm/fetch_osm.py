"""HK Unlocked v5: fetch OpenStreetMap VECTOR data once for a map area and cache it as compact lon/lat JSON.

Source: OpenFreeMap vector tiles (OpenMapTiles schema, data (c) OpenStreetMap contributors, ODbL).
We download vector geometry only (never raster tile images) and draw our own style in build.py.
Overpass is the alternative source but was returning 502/504 on 2026-11-22; vector tiles are a small, cacheable extract.

usage: python3 fetch_osm.py <name> <west> <south> <east> <north> [zoom=14]
writes osm/cache/<name>.json  (re-running with an existing cache does nothing; delete the file to refresh)
"""
import json, math, os, subprocess, sys
import mapbox_vector_tile as mvt

HERE = os.path.dirname(os.path.abspath(__file__))
TILEJSON = 'https://tiles.openfreemap.org/planet'
KEEP_ROADS = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'minor', 'service', 'path', 'rail', 'transit', 'ferry', 'pier'}


def X(lon): return (lon + 180) / 360
def Y(lat):
    r = math.radians(lat); return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2
def lon_of(x): return x * 360 - 180
def lat_of(y): return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y))))


def main(name, w, s, e, n, z=14):
    out = f'{HERE}/cache/{name}.json'
    if os.path.exists(out): print('cached', out); return out
    os.makedirs(f'{HERE}/cache/tiles', exist_ok=True)
    url = json.loads(subprocess.run(['curl', '-s', '-m', '30', TILEJSON], capture_output=True, text=True).stdout)['tiles'][0]
    N = 2 ** z
    tx0, tx1 = int(X(w) * N), int(X(e) * N); ty0, ty1 = int(Y(n) * N), int(Y(s) * N)
    res = dict(bbox=[w, s, e, n], source=url, attribution='(c) OpenStreetMap contributors (ODbL); vector tiles: OpenFreeMap / OpenMapTiles',
               water=[], park=[], building=[], roads=[], labels=[])
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            p = f'{HERE}/cache/tiles/{z}_{tx}_{ty}.pbf'
            if not os.path.exists(p) or os.path.getsize(p) == 0:
                subprocess.run(['curl', '-s', '-m', '60', '-A', 'HKUnlocked-reelkit/1.0', '-o', p, url.format(z=z, x=tx, y=ty)], check=True)
            d = mvt.decode(open(p, 'rb').read())

            def ll(px, py, ext):
                return [round(lon_of((tx + px / ext) / N), 6), round(lat_of((ty + (ext - py) / ext) / N), 6)]

            def rings(g, ext):
                polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']] if g['type'] == 'Polygon' else []
                return [[[ll(a, b, ext) for a, b in r] for r in poly] for poly in polys]

            def lines(g, ext):
                ls = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']] if g['type'] == 'LineString' else []
                return [[ll(a, b, ext) for a, b in l] for l in ls]
            for lay, key in (('water', 'water'), ('park', 'park'), ('building', 'building')):
                if lay in d:
                    ext = d[lay]['extent']
                    for f in d[lay]['features']: res[key] += rings(f['geometry'], ext)
            if 'landcover' in d:
                ext = d['landcover']['extent']
                for f in d['landcover']['features']:
                    if f['properties'].get('class') in ('grass', 'wood'): res['park'] += rings(f['geometry'], ext)
            if 'transportation' in d:
                ext = d['transportation']['extent']
                for f in d['transportation']['features']:
                    c = f['properties'].get('class')
                    if c not in KEEP_ROADS: continue
                    for l in lines(f['geometry'], ext): res['roads'].append(dict(c=c, pts=l))
                    if c == 'pier':
                        for poly in rings(f['geometry'], ext): res['roads'].append(dict(c='pier_area', pts=poly[0]))
            for lay in ('poi', 'transportation_name', 'place', 'water_name'):
                if lay in d:
                    ext = d[lay]['extent']
                    for f in d[lay]['features']:
                        pr = f['properties']; g = f['geometry']
                        if g['type'] == 'Point':
                            res['labels'].append(dict(layer=lay, cls=pr.get('class'), en=pr.get('name:en') or pr.get('name_en'),
                                                      zh=pr.get('name:zh-Hant') or pr.get('name:zh') or pr.get('name'), at=ll(*g['coordinates'], ext)))
    json.dump(res, open(out, 'w'), separators=(',', ':'))
    print('wrote', out, {k: len(v) for k, v in res.items() if isinstance(v, list)})
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], *map(float, a[1:5]), *(int(x) for x in a[5:6]))
