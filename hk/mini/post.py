"""post.py FRAMES_DIR OUT.mp4 - HK Unlocked price sticker (pops in by 0.5 s) + grade + quiet street ambience (synth, no whoosh)."""
import sys, os, glob, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FPS = 24; W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = os.path.join(HERE, '..', 'fonts')
CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
GOLD, INK, RED = (255, 200, 61), (24, 18, 14), (196, 22, 28)

def sticker():
    l1, l2 = 'Egg tart ~HK$12', '蛋撻 約HK$12'
    f1 = ImageFont.truetype(os.path.join(FONTS, 'Montserrat-Black.ttf'), 98); f2 = ImageFont.truetype(CJK, 100, index=3)
    ft = ImageFont.truetype(os.path.join(FONTS, 'Montserrat-Black.ttf'), 40)
    d0 = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    w1 = d0.textbbox((0, 0), l1, font=f1); w2 = d0.textbbox((0, 0), l2, font=f2)
    bw = max(w1[2] - w1[0], w2[2] - w2[0]) + 110; bh = 300
    im = Image.new('RGBA', (bw + 80, bh + 130), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ox, oy = 40, 70
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([ox + 8, oy + 14, ox + bw + 8, oy + bh + 14], 46, fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d.rounded_rectangle([ox - 8, oy - 8, ox + bw + 8, oy + bh + 8], 52, fill=(255, 255, 255, 255))
    d.rounded_rectangle([ox, oy, ox + bw, oy + bh], 46, fill=GOLD + (255,))
    tab = 'HK UNLOCKED'; tb = d.textbbox((0, 0), tab, font=ft); tw = tb[2] - tb[0] + 44
    d.rounded_rectangle([ox + 34, oy - 46, ox + 34 + tw, oy + 16], 16, fill=RED + (255,), outline=(255, 255, 255, 255), width=5)
    d.text((ox + 34 + 22 - tb[0], oy - 46 + 10 - tb[1] + 4), tab, font=ft, fill=(255, 255, 255))
    d.text((ox + (bw - (w1[2] - w1[0])) / 2 - w1[0], oy + 40 - w1[1]), l1, font=f1, fill=INK)
    d.text((ox + (bw - (w2[2] - w2[0])) / 2 - w2[0], oy + 165 - w2[1]), l2, font=f2, fill=RED)
    return im.rotate(4, resample=Image.BICUBIC, expand=True)
def pop(t):                       # 0 before 0.12 s, overshoot, settled by 0.5 s
    u = (t - 0.12) / 0.34
    if u <= 0: return 0.0
    if u >= 1: return 1.0
    return 1 + 0.18 * math.sin(math.pi * u) * (1 - u) * 2 - (1 - u) ** 3
def grade(im):
    a = np.asarray(im).astype(np.float32) / 255
    g = a.mean(axis=2, keepdims=True); a = g + (a - g) * 1.18                       # richer colour
    a = np.clip(a, 0, 1) ** 0.97
    yy = np.linspace(-1, 1, H)[:, None, None]; xx = np.linspace(-1, 1, W)[None, :, None]
    v = 1 - 0.16 * np.clip((xx ** 2 * 0.6 + yy ** 2 * 0.5) - 0.15, 0, 1)                 # soft vignette
    return Image.fromarray((np.clip(a * v, 0, 1) * 255).astype(np.uint8))
def ambience(dur, out):
    sr = 48000; n = int(dur * sr); rng = np.random.default_rng(3); t = np.arange(n) / sr
    def lp(x, fc):
        a = math.exp(-2 * math.pi * fc / sr); y = np.empty_like(x); acc = 0.0
        for i in range(len(x)): acc = a * acc + (1 - a) * x[i]; y[i] = acc
        return y
    def band(lo, hi): x = rng.standard_normal(n).astype(np.float64); return lp(x, hi) - lp(x, lo)
    rumble = lp(rng.standard_normal(n), 180) * (0.7 + 0.3 * np.sin(2 * math.pi * 0.11 * t))
    murmur = band(300, 1600) * (0.5 + 0.5 * np.abs(np.sin(2 * math.pi * 0.37 * t + 1)) * np.abs(np.sin(2 * math.pi * 0.23 * t)))
    air = band(2000, 6000) * 0.25
    mono = rumble * 1.6 + murmur * 0.9 + air
    for tb in (6.4, 6.75):                                                                  # distant tram bell, "ding ding"
        k = t >= tb; tt = t[k] - tb; mono[k] += 0.06 * np.exp(-tt * 4.5) * (np.sin(2 * math.pi * 1568 * tt) + 0.5 * np.sin(2 * math.pi * 2350 * tt))
    mono /= np.abs(mono).max(); fade = np.minimum(1, np.minimum(t / 0.3, (dur - t) / 0.4))
    L = mono * fade; R = np.roll(mono, 240) * fade
    pcm = (np.stack([L, R], 1) * 0.5 * 32767).astype(np.int16).tobytes()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(sr), '-ac', '2', '-i', '-', '-af', 'loudnorm=I=-24:TP=-6:LRA=7', '-ar', '48000', out],
                   input=pcm, check=True)
if __name__ == '__main__':
    fdir, out = sys.argv[1:3]
    fs = sorted(glob.glob(os.path.join(fdir, '**', 'f*.png'), recursive=True), key=lambda p: int(os.path.basename(p)[1:5]))
    n = len(fs); dur = n / FPS; st = sticker()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', out + '.v.mp4'], stdin=subprocess.PIPE)
    for i, f in enumerate(fs):
        im = grade(Image.open(f).convert('RGB').resize((W, H), Image.LANCZOS)).convert('RGBA')
        s = pop(i / FPS)
        if s > 0.01:
            sw, sh_ = st.size; k = s * 0.82; s2 = st.resize((max(1, int(sw * k)), max(1, int(sh_ * k))), Image.BICUBIC)
            cx, cy = W // 2, 430
            im.alpha_composite(s2, (int(cx - s2.width / 2), int(cy - s2.height / 2)))
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close(); assert p.wait() == 0
    ambience(dur, out + '.a.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '.v.mp4', '-i', out + '.a.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', '-movflags', '+faststart', out], check=True)
    os.remove(out + '.v.mp4'); os.remove(out + '.a.wav'); print('done', out, n, 'frames', round(dur, 2), 's')
