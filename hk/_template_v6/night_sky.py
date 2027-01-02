"""Opt-in night sky for plates (job plate.night_sky): inked drifting clouds and small stars, painted only on sky pixels.
Keeps a big empty sky from reading as a flat band. Drawn in code; n = plate frame (15 fps)."""
import math, random
import numpy as np, cairo
from PIL import Image, ImageFilter
W, H = 1080, 1920
# x, y, width, puffs, drift px/s
CL = [(150, 95, 420, 5, 7), (760, 175, 470, 6, 5), (330, 395, 360, 5, 8), (930, 520, 330, 4, 6), (80, 600, 330, 4, 5), (640, 30, 300, 4, 6), (1120, 330, 300, 4, 7)]
def _cloud(cr, x, y, w, k, seed):
    r = random.Random(seed); pts = []
    for i in range(k):
        u = i / (k - 1); rad = w * (.10 + .10 * math.sin(math.pi * u)) * r.uniform(.85, 1.15); pts.append((x - w / 2 + w * u, y - rad * .35, rad))
    def shape():
        cr.new_path(); cr.move_to(pts[0][0] - pts[0][2], y + 12)
        for px, py, rad in pts: cr.curve_to(px - rad * 1.05, py - rad * 1.25, px + rad * 1.05, py - rad * 1.25, px + rad, y - 4 if px != pts[-1][0] else y + 12)
        cr.curve_to(x + w * .3, y + 30, x - w * .3, y + 30, pts[0][0] - pts[0][2], y + 12); cr.close_path()
    shape(); cr.set_source_rgba(.50, .57, .78, .50); cr.fill()
    cr.save(); shape(); cr.clip(); g = cairo.LinearGradient(0, y - w * .2, 0, y + 24); g.add_color_stop_rgba(0, .78, .83, .96, .34); g.add_color_stop_rgba(.6, .5, .57, .78, 0); cr.set_source(g); cr.paint(); cr.restore()
    shape(); cr.set_source_rgba(.13, .16, .30, .55); cr.set_line_width(4.5); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke()
def apply(im, n, y1=800):
    a = np.asarray(im).astype(np.float32); t = n / 15.
    top = np.median(a[30:200], axis=(0, 1))
    if top[2] - top[0] < 18: return im          # indoor shot (grey ceiling): no stars or clouds
    lay = np.zeros((H, W, 4), np.uint8); s = cairo.ImageSurface.create_for_data(lay, cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(s); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    r = random.Random(11)
    for i in range(120):
        x, y = r.uniform(10, W - 10), 12 + (i + r.random()) * (y1 - 60) / 120; q = r.uniform(3.2, 6.5); al = .72 + .28 * math.sin(t * 2.6 + i * 1.7)
        cr.set_source_rgba(1, .93, .72, al)
        if i % 4 == 0:
            q *= 2.1; cr.new_path()
            for j in range(8): cr.line_to(x + math.cos(j * math.pi / 4) * (q if j % 2 == 0 else q * .32), y + math.sin(j * math.pi / 4) * (q if j % 2 == 0 else q * .32))
            cr.close_path(); cr.fill()
        else: cr.arc(x, y, q * .75, 0, 2 * math.pi); cr.fill()
    for i, (x, y, w, k, v) in enumerate(CL): _cloud(cr, (x + v * t + 300) % (W + 600) - 300, y, w, k, i + 3)
    s.flush(); L = lay[:, :, [2, 1, 0]].astype(np.float32); A = lay[:, :, 3:].astype(np.float32) / 255
    ref = np.median(a[30:200], axis=(0, 1)); d = np.abs(a - ref - np.linspace(0, 1, H)[:, None, None] * np.array([38, 34, 22])).max(2)   # sky lightens towards the skyline
    m = np.clip((46 - d) / 16, 0, 1); m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32) / 255
    m *= np.clip((y1 - np.arange(H)) / 120, 0, 1)[:, None]; m = m[:, :, None]
    return Image.fromarray(np.clip(a * (1 - A * m) + L * m, 0, 255).astype(np.uint8))
