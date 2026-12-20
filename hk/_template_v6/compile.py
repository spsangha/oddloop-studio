#!/usr/bin/env python3
"""HK Unlocked weekly Facebook compilation: chapter cards (bilingual, v6 card look) + the week's Reels, loudness matched.
usage: python3 compile.py <comp_folder>   (comp.json inside; paths relative to the repo root)
Writes <comp_folder>/<out>, chapters.txt, cards/*.png. Every clip is re-encoded to 1080x1920 30 fps, its audio
loudnorm'd to -14 LUFS / -1.5 dBTP; cards carry their own short spoken line (comp.json card.vo). No metadata is copied (map_metadata -1)."""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = os.path.abspath(sys.argv[1]); ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
job = json.load(open(f'{D}/comp.json')); W, H = 1080, 1920
if job.get('mode') == 'continuous':   # owner rule 20 Dec 2026: compilations run continuously, no static cards
    sys.argv = [os.path.join(os.path.dirname(__file__), 'compile_cont.py'), D]; exec(open(sys.argv[0]).read()); sys.exit(0)
INK, TEAL, GOLD, PAPER, MUTE, RED = (14, 33, 46), (11, 79, 92), (255, 201, 60), (248, 245, 238), (110, 120, 124), (196, 52, 44)
FB = f'{ROOT}/hk/fonts/Montserrat-ExtraBold.ttf'; FS = f'{ROOT}/hk/fonts/Montserrat-SemiBold.ttf'
ZH = next(p for p in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc') if os.path.exists(p))
f = lambda p, s: ImageFont.truetype(p, s)
def wrap(d, text, font, maxw):
    out, line = [], ''
    for w in text.split(' '):
        t = (line + ' ' + w).strip()
        if d.textlength(t, font=font) <= maxw: line = t
        else: out.append(line); line = w
    return out + [line]
def wrapzh(d, text, font, maxw):
    out, line = [], ''
    for ch in text:
        if d.textlength(line + ch, font=font) <= maxw: line += ch
        else: out.append(line); line = ch
    return out + [line]
def card(c, path):
    im = Image.new('RGB', (W, H), PAPER); d = ImageDraw.Draw(im)
    x0, y0, cw = 70, 520, 940
    if c.get('kind') == 'list': y0 = 170
    lines = []
    if c.get('kicker'): lines.append(('kick', c['kicker']))
    for t in wrap(d, c['en'], f(FB, 66), cw - 80): lines.append(('en', t))
    for t in wrapzh(d, c['zh'], f(ZH, 54), cw - 80): lines.append(('zh', t))
    for r in c.get('rows', []): lines.append(('row', r))
    if c.get('note'): lines.append(('note', c['note']))
    if c.get('note_zh'): lines.append(('notezh', c['note_zh']))
    if c.get('foot'): lines.append(('foot', c['foot']))
    LH = dict(kick=64, en=80, zh=84, row=96, note=70, notezh=66, foot=52)
    h = 70 + sum(LH[k] for k, _ in lines) + 40
    d.rounded_rectangle((x0, y0 + 12, x0 + cw, y0 + h + 12), 34, fill=(225, 226, 222))
    d.rounded_rectangle((x0, y0, x0 + cw, y0 + h), 34, fill=(255, 255, 255)); d.rounded_rectangle((x0, y0, x0 + 14, y0 + h), 7, fill=GOLD)
    y = y0 + 50
    for k, t in lines:
        if k == 'kick': d.text((x0 + 50, y), t, font=f(FS, 40), fill=TEAL)
        elif k == 'en': d.text((x0 + 50, y), t, font=f(FB, 66), fill=INK)
        elif k == 'zh': d.text((x0 + 50, y), t, font=f(ZH, 54), fill=TEAL)
        elif k == 'row':
            d.text((x0 + 50, y), t[0], font=f(FS, 36), fill=INK); d.text((x0 + 50, y + 44), t[1], font=f(ZH, 32), fill=TEAL)
        elif k in ('note', 'notezh'):
            ft = f(FS, 36) if k == 'note' else f(ZH, 36); tw = d.textlength(t, font=ft)
            d.rounded_rectangle((x0 + 44, y - 6, x0 + 44 + tw + 36, y + 50), 22, fill=(252, 232, 228)); d.text((x0 + 62, y), t, font=ft, fill=RED)
        elif k == 'foot': d.text((x0 + 50, y + 6), t, font=f(FS, 30), fill=MUTE)
        y += LH[k]
    d.text((W // 2, 1640), 'HK Unlocked', font=f(FB, 44), fill=INK, anchor='ma')
    if c.get('credit'):
        for i, t in enumerate(c['credit']): d.text((W // 2, 1710 + i * 40), t, font=f(FS, 28), fill=MUTE, anchor='ma')
    im.save(path)
os.makedirs(f'{D}/cards', exist_ok=True); os.makedirs(f'{D}/tmp', exist_ok=True)
parts, t, chapters = [], 0.0, []
V = ['-c:v', 'libx264', '-preset', 'medium', '-b:v', '1500k', '-maxrate', '2200k', '-bufsize', '4400k', '-pix_fmt', 'yuv420p', '-r', '30', '-g', '60',
     '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-map_metadata', '-1', '-map_chapters', '-1']
def dur(p): return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)
for i, it in enumerate(job['items']):
    png = f'{D}/cards/{i:02d}.png'; card(it['card'], png); vo = it['card'].get('vo')
    # 20 Dec owner fix: every card is spoken (Ava +4% b2, voice from 0.03 s), card length = its voice + 0.25 s, no silent cards
    cd = round(max(1.5, dur(f'{ROOT}/{vo}') + 0.25), 3) if vo else it['card'].get('dur', 2.5)
    aud = ['-i', f'{ROOT}/{vo}'] if vo else ['-f', 'lavfi', '-t', str(cd), '-i', 'anullsrc=r=48000:cl=stereo']
    fi = 0.08 if i == 0 else 0.15
    out = f'{D}/tmp/{i:02d}a.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-t', str(cd), '-i', png] + aud +
                   ['-vf', f'fade=in:st=0:d={fi},fade=out:st={cd - 0.15}:d=0.15,format=yuv420p',
                    '-af', f'aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{cd}', '-t', str(cd)] + V + [out], check=True)
    if it.get('title'): chapters.append((t, it['title']))
    parts.append(out); t += dur(out)
    if it.get('clip'):
        out = f'{D}/tmp/{i:02d}b.mp4'; src = f"{ROOT}/{it['clip']}"
        # 20 Dec owner fix: cut a Reel's silent tail (its end-card hold) to 0.35 s after the last sound, so no gap > 0.6 s between chapters
        sd = subprocess.run(['ffmpeg', '-nostats', '-i', src, '-af', 'silencedetect=n=-45dB:d=0.3', '-f', 'null', '-'], capture_output=True, text=True).stderr
        import re as _re; st = [float(x) for x in _re.findall(r'silence_start: ([0-9.]+)', sd)]; en = [float(x) for x in _re.findall(r'silence_end: ([0-9.]+)', sd)]
        L = dur(src); tail = st[-1] if st and (len(st) > len(en) or en[-1] >= L - 0.05) else None
        tcut = ['-t', f'{tail + 0.35:.3f}'] if tail is not None and L - tail > 0.6 else []
        print(it['clip'], 'len', round(L, 2), 'tail silence from', tail, 'cut', tcut)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src] + tcut + [ '-vf', 'scale=1080:1920:flags=lanczos,setsar=1,fps=30',
                        '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000' + (f',afade=t=out:st={tail + 0.2:.3f}:d=0.15' if tcut else '')] + V + [out], check=True)
        parts.append(out); t += dur(out)
open(f'{D}/tmp/list.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
final = f"{D}/{job['out']}"
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/tmp/list.txt', '-c', 'copy', '-map_metadata', '-1', '-movflags', '+faststart', final], check=True)
lu = subprocess.run(['ffmpeg', '-hide_banner', '-i', final, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary:')[-1]
fmt = lambda s: f'{int(s // 60)}:{int(s % 60):02d}'
open(f'{D}/chapters.txt', 'w').write(''.join(f'{fmt(s)} {n}\n' for s, n in chapters))
print('total', round(dur(final), 2), 's'); print(open(f'{D}/chapters.txt').read()); print(lu)
