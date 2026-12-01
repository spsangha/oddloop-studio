"""Assemble the cast comparison from rendered stills. Requires Pillow."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps


def build(before, frames, output):
    tiles = [
        (before, 'BEFORE', 'Stock 0.235 age macro'),
        (frames / 'f0045.png', 'AFTER / NEUTRAL', 'Shaped MPFB child'),
        (frames / 'f0099.png', 'SMILE', 'Bundled target + jaw'),
        (frames / 'f0117.png', 'SURPRISE', 'Lids, inner brows + jaw'),
        (frames / 'f0009.png', 'CAST SCALE', 'Ben v1.3 and the child'),
        (frames / 'f0027.png', 'SEATED', 'Child on the street bench'),
        (frames / 'f0063.png', 'RIGHT HAND', 'Relaxed close-up'),
        (frames / 'f0081.png', 'LEFT HAND', 'Relaxed close-up'),
    ]
    n, pad, gap, note, top = 560, 28, 14, 70, 120
    width = 4*n + 2*pad + 3*gap
    height = top + 2*(n + note) + gap + 38
    canvas = Image.new('RGB', (width, height), '#151b25')
    d = ImageDraw.Draw(canvas)
    def font(sz, bold=False):
        fam = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/' + fam, sz)
    d.text((pad, 19), 'KINDA WILD FILMS / CAST DEVELOPMENT', font=font(18, True), fill='#a4d6db')
    d.text((pad, 47), 'Child character upgrade', font=font(41, True), fill='#f1f3f7')
    d.text((width - pad, 62), 'MPFB 2.0.18 / BLENDER CYCLES / TEST ONLY', font=font(19), fill='#bac5d3', anchor='ra')
    for i, (path, title, caption) in enumerate(tiles):
        x, y = pad + (i % 4)*(n + gap), top + (i // 4)*(n + note + gap)
        with Image.open(path) as im:
            frame = ImageOps.contain(im.convert('RGB'), (n, n), Image.Resampling.LANCZOS)
        canvas.paste(frame, (x + (n-frame.width)//2, y + (n-frame.height)//2))
        d.rectangle((x, y+n, x+n-1, y+n+note-1), fill='#253041')
        d.text((x+15, y+n+10), title, font=font(19, True), fill='#f1f3f7')
        d.text((x+15, y+n+38), caption, font=font(16), fill='#bac5d3')
    canvas.save(output, quality=94, subsampling=0, optimize=True)


if __name__ == '__main__':
    build(*(Path(x) for x in sys.argv[1:]))
