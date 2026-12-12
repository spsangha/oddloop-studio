"""Ocean Park Reel plates built ONLY from the finished HK Unlocked library (kw-assets hk/renders_2026-12-12/<subject>/),
no new rendering (owner 12 Dec 20:39). Each shot = a stretch of a seamless 4 s library loop (or a slow push on a still),
24 fps, 1080x1920 JPG -> blender/plates/%04d.jpg, 688 frames (28.67 s).
usage: python3 plates_from_library.py <dir with <subject>.mp4 / <subject>.png> <out_dir>"""
import sys, os, json, math, subprocess
from PIL import Image, ImageDraw, ImageFont

FPS, NF, W, H = 24, 688, 1080, 1920
SHOTS = [  # (t0, t1, subject, kind, zoom0, zoom1, loop offset frames, focus x, focus y)   focus = 0..1 crop centre
    (0.0, 1.6, 'cable_car', 'loop', 1.00, 1.06, 0, .5, .5),
    (1.6, 3.4, 'cable_car', 'loop', 1.35, 1.45, 40, .5, .42),
    (3.4, 5.3, 'harbour_day', 'loop', 1.12, 1.18, 0, .5, .42),
    (5.3, 7.2, 'beach_bay', 'loop', 1.36, 1.44, 10, .5, .72),
    (7.2, 8.5, 'bus_street', 'loop', 1.05, 1.12, 0, .5, .5),
    (8.5, 9.8, 'taxi_minibus', 'loop', 1.00, 1.06, 20, .5, .5),
    (9.8, 11.2, 'mtr_platform', 'loop', 1.95, 2.0, 0, .5, .47),
    (11.2, 12.4, 'escalator', 'loop', 1.00, 1.08, 0, .5, .5),
    (12.4, 13.6, 'map_base', 'loop', 1.70, 1.74, 0, .5, .47),
    (13.6, 15.3, 'xmas_square', 'still', 1.15, 1.24, 0, .5, .42),
    (15.3, 16.9, 'xmas_square', 'still', 1.70, 1.85, 0, .5, .45),
    (16.9, 18.4, 'xmas_square', 'still', 1.62, 1.72, 0, .62, .5),
    (18.4, 20.2, 'tram_street', 'loop', 1.14, 1.20, 30, .5, .56),
    (20.2, 22.0, 'peak_tram', 'loop', 1.22, 1.30, 0, .5, .42),
    (22.0, NF / FPS, 'cable_car', 'loop', 1.08, 1.16, 60, .5, .55),
]
# Ocean Park on the map_base camera (cam/look/lens from its meta.json; Blender sensor 36 mm on the long side)
CAM, LOOK, LENS = (-600.0, -9500.0, 6500.0), (-200.0, -600.0, 0.0), 55.0
LON0, LAT0 = 114.17, 22.29; KX = 111320.0 * math.cos(math.radians(LAT0)); KY = 110574.0
PTS = [(114.1745, 22.2484, 'MTR Ocean Park'), (114.1752, 22.2470, ''), (114.1757, 22.2462, 'Main gate')]   # station -> footbridge -> gate


def project(lon, lat):
    import numpy as np
    p = np.array([(lon - LON0) * KX, (lat - LAT0) * KY, 0.0]); c = np.array(CAM); f = np.array(LOOK) - c; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); d = p - c
    z = d @ f; k = LENS / 36.0 * H                  # px per unit at depth 1 (vertical sensor fit for portrait)
    return W / 2 + (d @ r) / z * k, H / 2 - (d @ u) / z * k


def frames_of(src, kind, n, off):
    if kind == 'still':
        im = Image.open(src + '.png').convert('RGB'); return [im] * n
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', src + '.mp4', '-vf', f'select=gte(n\\,{off})', '-vsync', '0',
                          '-frames:v', str(n), '-s', f'{W}x{H}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return [Image.frombytes('RGB', (W, H), raw[i * W * H * 3:(i + 1) * W * H * 3]) for i in range(len(raw) // (W * H * 3))]


def push(im, z, fx, fy):
    w, h = W / z, H / z; x0 = min(max(fx * W - w / 2, 0), W - w); y0 = min(max(fy * H - h / 2, 0), H - h)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))


FE = '/tmp/osr/hk/fonts/Montserrat-ExtraBold.ttf'
FZ = ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 4)
STEPS = [('2  Exit B', 'B出口'), ('3  Footbridge', '行天橋'), ('4  Main gate', '海洋公園正門')]


def route(im, u, z, fx, fy):
    """Exit B walk drawn over the map shot: a route card (numbered stops, dashed path drawing in, people walking it)"""
    here = os.path.dirname(os.path.abspath(__file__)); fe = os.path.join(here, '..', '..', '..', 'fonts', 'Montserrat-ExtraBold.ttf')
    fen = ImageFont.truetype(fe if os.path.exists(fe) else FE, 38); fzh = ImageFont.truetype(FZ[0], 34, index=FZ[1])
    d = ImageDraw.Draw(im, 'RGBA'); k = min(1, u * 4)
    x0, y0, x1, y1 = 90, 640, 890, 1120
    d.rounded_rectangle((x0, y0 + 10, x1, y1 + 10), 36, fill=(10, 30, 40, int(50 * k)))
    d.rounded_rectangle((x0, y0, x1, y1), 36, fill=(255, 250, 240, int(238 * k)))
    X = [240, 490, 740]; Y = 840; s = min(1, u * 1.5)
    for i in range(2):                                   # dashed path, drawn in left to right
        for q in range(0, 280, 28):
            a = X[i] + q; b = min(X[i] + q + 16, X[i + 1])
            if (a - X[0]) / (X[-1] - X[0]) <= s: d.line([(a, Y), (b, Y)], fill=(214, 40, 57, int(255 * k)), width=10)
    for i, (x, (en, zh)) in enumerate(zip(X, STEPS)):
        on = (x - X[0]) / (X[-1] - X[0]) <= s + 1e-6
        col = (31, 143, 160) if i < 2 else (230, 170, 20)
        d.ellipse((x - 30, Y - 30, x + 30, Y + 30), fill=(col if on else (200, 200, 200)) + (int(255 * k),), outline=(255, 255, 255, int(255 * k)), width=6)
        d.text((x, Y + 0), str(i + 2), font=ImageFont.truetype(fe if os.path.exists(fe) else FE, 36), fill=(255, 255, 255, int(255 * k)), anchor='mm')
        d.text((x, Y + 60), en[3:], font=fen, fill=(18, 48, 58, int(255 * k)), anchor='mt')
        d.text((x, Y + 112), zh, font=fzh, fill=(31, 120, 140, int(255 * k)), anchor='mt')
    for j in range(4):                                   # little walkers moving along the path (plain figures)
        v = (u * 0.9 + j * 0.22) % 1; x = X[0] + (X[-1] - X[0]) * v; bob = 4 * abs(math.sin(v * 40))
        c = [(230, 57, 70), (58, 134, 255), (255, 183, 3), (42, 157, 143)][j]
        d.ellipse((x - 9, Y - 74 - bob, x + 9, Y - 56 - bob), fill=c + (int(255 * k),))
        d.rounded_rectangle((x - 11, Y - 56 - bob, x + 11, Y - 34 - bob), 6, fill=c + (int(255 * k),))
    d.text(((x0 + x1) / 2, y0 + 34), '1  South Island line  ·  南港島綫海洋公園站', font=fzh, fill=(18, 48, 58, int(255 * k)), anchor='mt')


def main(src_dir, out):
    os.makedirs(out, exist_ok=True); log = []
    for (t0, t1, subj, kind, z0, z1, off, fx, fy) in SHOTS:
        g0, g1 = round(t0 * FPS), (round(t1 * FPS) if t1 < NF / FPS else NF); n = g1 - g0
        fr = frames_of(os.path.join(src_dir, subj), kind, n, off)
        assert len(fr) == n, (subj, len(fr), n)
        for i, im in enumerate(fr):
            u = i / max(1, n - 1); z = z0 + (z1 - z0) * (u * u * (3 - 2 * u))
            o = push(im, z, fx, fy)
            if subj == 'map_base': route(o, u, z, fx, fy)
            o.save(os.path.join(out, '%04d.jpg' % (g0 + i)), quality=90)
        log.append(dict(t0=t0, t1=round(t1, 3), frames=[g0, g1 - 1], subject=subj, kind=kind))
        print('shot', subj, g0, g1 - 1, flush=True)
    json.dump(log, open(os.path.join(os.path.dirname(os.path.abspath(out)), 'shots.json'), 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
