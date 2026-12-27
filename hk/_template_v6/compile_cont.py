#!/usr/bin/env python3
"""HK Unlocked weekly compilation, continuous mode (owner rule 20 Dec 2026: compilations run continuously, no static cards).
usage: python3 compile_cont.py <comp_folder>   (comp.json with "mode": "continuous"; paths relative to the repo root)
- The Reels play back to back, joined with a 0.3 s video crossfade (xfade) and a 0.3 s audio overlap.
- Each Reel is cut before its last line (the 'Comment below' CTA), so its end card and held last frames never play;
  the cut sits in the pause before that line (from the Reel's words.json).
- Short holds inside a Reel (freezedetect n=0.003 d=0.6) get a slow push-in (0.6 %/s, only during the hold) so motion never stops.
- Animated overlay banners (slide in/out, bilingual): intro over Reel 1, 'k/N title' at the start of each Reel, CTA over the last 3 s.
- Writes <out>, chapters.txt, qa/ (checks.txt, contact sheet every 5 s, frames at each join and banner). No metadata copied."""
import json, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = os.path.abspath(sys.argv[1]); ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
job = json.load(open(f'{D}/comp.json')); W, H, FPS, XF = 1080, 1920, 30, 0.3
INK, TEAL, GOLD = (14, 33, 46), (11, 79, 92), (255, 201, 60)
FB = f'{ROOT}/hk/fonts/Montserrat-ExtraBold.ttf'; FS = f'{ROOT}/hk/fonts/Montserrat-SemiBold.ttf'
ZH = next(p for p in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc') if os.path.exists(p))
F = lambda p, s: ImageFont.truetype(p, s)
T = f'{D}/tmp'; Q = f'{D}/qa'; os.makedirs(T, exist_ok=True); os.makedirs(Q, exist_ok=True)
run = lambda a, **k: subprocess.run(a, check=True, **k)
err = lambda a: subprocess.run(a, capture_output=True, text=True).stderr
def dur(p): return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)

def banner(path, en, zh, tag=None, big=False):
    """white rounded banner, gold edge, EN bold + ZH teal; optional teal tag pill (e.g. 3/9). Transparent PNG."""
    fe, fz = F(FB, 50 if big else 44), F(ZH, 42 if big else 38)
    im = Image.new('RGBA', (940, 200 if big else 170), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    h = im.size[1] - 14
    d.rounded_rectangle((0, 10, 940, h + 10), 30, fill=(0, 0, 0, 60)); d.rounded_rectangle((0, 0, 940, h), 30, fill=(255, 255, 255, 250))
    d.rounded_rectangle((0, 0, 14, h), 7, fill=GOLD + (255,)); x = 44
    if tag:
        ft = F(FB, 38); tw = d.textlength(tag, font=ft)
        d.rounded_rectangle((x, h / 2 - 34, x + tw + 36, h / 2 + 34), 34, fill=TEAL + (255,)); d.text((x + 18, h / 2), tag, font=ft, fill=(255, 255, 255), anchor='lm')
        x += tw + 64
    while d.textlength(en, font=fe) > 940 - x - 30: fe = F(FB, fe.size - 2)
    while d.textlength(zh, font=fz) > 940 - x - 30: fz = F(ZH, fz.size - 2)
    d.text((x, h * 0.30), en, font=fe, fill=INK, anchor='lm'); d.text((x, h * 0.72), zh, font=fz, fill=TEAL, anchor='lm')
    im.save(path)

# ---- 1. cut each Reel before its CTA line, push-in during holds -------------------------------------------------
clips = [it for it in job['items'] if it.get('clip')]; N = len(clips); parts, lens = [], []
log = open(f'{Q}/checks.txt', 'w')
def say(*a): print(*a, flush=True); print(*a, file=log, flush=True)
for i, it in enumerate(clips):
    src = f"{ROOT}/{it['clip']}"; fol = os.path.dirname(src)
    rj = json.load(open(f'{fol}/job.json')); w = json.load(open(f'{fol}/words.json'))
    n = sum(len(l['text'].split()) for l in rj['lines'][:-1]); last = rj['lines'][-1]['text']
    assert re.search(r'comment|save this|follow|\?\s*$', last, re.I), f'last line is not a CTA: {last}'
    f0 = sum(len(l['text'].split()) for l in rj['lines'][:it.get('start_line', 1) - 1]); ss = max(0, w[f0][1] - 0.04) if f0 else 0.0   # start_line: skip dated opening lines
    pe, cs = w[n - 1][2], w[n][1]; cut = max(pe + 0.06, min(pe + 0.25, cs - 0.03))
    nf = int(round((cut - ss) * FPS)); L = nf / FPS
    fz = err(['ffmpeg', '-nostats', '-ss', f'{ss:.3f}', '-t', f'{L:.3f}', '-i', src, '-an', '-vf', 'freezedetect=n=0.003:d=0.5', '-f', 'null', '-'])
    fs = [float(x) for x in re.findall(r'freeze_start: ([0-9.]+)', fz)]; fe_ = [float(x) for x in re.findall(r'freeze_end: ([0-9.]+)', fz)]
    fe_ += [L] * (len(fs) - len(fe_)); win = [(max(0, s - 0.25), min(L, e + 0.25)) for s, e in zip(fs, fe_)]
    z = '1+0.006*(' + ('+'.join(f'clip(t-{a:.3f},0,{b - a:.3f})' for a, b in win) or '0') + ')'
    say(f'{i + 1}/{N} {it["clip"]} src {dur(src):.2f}s cut at {L:.3f}s (prev word ends {pe:.3f}, CTA "{last}" at {cs:.3f}); holds {[(round(a, 2), round(b, 2)) for a, b in win]}')
    vf = (f"scale=w='trunc({W}*({z})/2)*2':h='trunc({H}*({z})/2)*2':eval=frame:flags=bicubic,crop={W}:{H},setsar=1,fps={FPS}") if win else f'scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS}'
    out = f'{T}/{i:02d}.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ss:.3f}', '-i', src, '-vf', vf, '-frames:v', str(nf),
         '-af', f'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{L:.4f},afade=t=out:st={L - 0.1:.4f}:d=0.1',
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'pcm_s16le', '-map_metadata', '-1', out.replace('.mp4', '.mkv')])
    parts.append(out.replace('.mp4', '.mkv')); lens.append(L)
starts = [sum(lens[:k]) - XF * k for k in range(N)]; total = sum(lens) - XF * (N - 1)

# ---- 2. banners ---------------------------------------------------------------------------------------------------
ov = []   # (png, t0, t1, y, mode)
ib = job['intro']; banner(f'{T}/b_intro.png', ib['en'], ib['zh']); ov.append((f'{T}/b_intro.png', 0.0, 3.0, 96, 'stay_in'))
for k, it in enumerate(clips):
    b = it['banner']; p = f'{T}/b{k + 1:02d}.png'; banner(p, b['en'], b['zh'], tag=f'{k + 1}/{N}')
    t0 = 3.1 if k == 0 else starts[k] + 0.15; ov.append((p, t0, t0 + 2.5, 96, 'slide'))
ob = job['outro']; banner(f'{T}/b_end.png', ob['en'], ob['zh'], big=True); ov.append((f'{T}/b_end.png', total - 3.0, total + 1, ob.get('y', 1500), 'up'))

# ---- 3. join: xfade + audio overlap, overlays, encode ---------------------------------------------------------------
fc, inp = [], []
for p in parts: inp += ['-i', p]
for p, *_ in ov: inp += ['-loop', '1', '-framerate', str(FPS), '-t', f'{total + 1:.3f}', '-i', p]
v, a = '[0:v]', '[0:a]'
for k in range(1, N):
    fc.append(f'{v}[{k}:v]xfade=transition=fade:duration={XF}:offset={starts[k]:.4f}[v{k}]'); v = f'[v{k}]'
    fc.append(f'{a}[{k}:a]acrossfade=d={XF}:c1=nofade:c2=nofade[a{k}]'); a = f'[a{k}]'
for j, (p, t0, t1, y, mode) in enumerate(ov):
    s = N + j; pin = f'clip((t-{t0:.3f})/0.35,0,1)'; pout = f'clip((t-{t1 - 0.35:.3f})/0.35,0,1)'
    if mode == 'up': xe, ye = '70', f'{y}+500*pow(1-{pin},3)'
    elif mode == 'stay_in': xe, ye = f'70-1100*pow(1-{pin},3)-1100*pow({pout},3)', str(y)
    else: xe, ye = f'70-1100*pow(1-{pin},3)-1100*pow({pout},3)', str(y)
    fc.append(f"{v}[{s}:v]overlay=x='{xe}':y='{ye}':eval=frame:shortest=0:enable='between(t,{t0:.3f},{t1:.3f})'[o{j}]"); v = f'[o{j}]'
fc.append(f'{v}trim=0:{total:.4f},setpts=PTS-STARTPTS,format=yuv420p[vo]'); fc.append(f'{a}atrim=0:{total:.4f},asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[ao]')
final = f"{D}/{job['out']}"
run(['ffmpeg', '-v', 'error', '-y'] + inp + ['-filter_complex', ';'.join(fc), '-map', '[vo]', '-map', '[ao]', '-t', f'{total:.4f}',
     '-c:v', 'libx264', '-preset', 'medium', '-b:v', '1600k', '-maxrate', '2400k', '-bufsize', '4800k', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-g', '60',
     '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-map_metadata', '-1', '-map_chapters', '-1', '-movflags', '+faststart', final])

# ---- 4. chapters + checks + QA images --------------------------------------------------------------------------------
fmt = lambda s: f'{int(s // 60)}:{int(s % 60):02d}'
open(f'{D}/chapters.txt', 'w').write(''.join(f"{fmt(starts[k])} {it['title']}\n" for k, it in enumerate(clips)))
say('total', round(dur(final), 3), 's; starts', [round(s, 2) for s in starts]); say(open(f'{D}/chapters.txt').read())
fz = err(['ffmpeg', '-nostats', '-i', final, '-an', '-vf', 'freezedetect=n=0.003:d=0.6', '-f', 'null', '-'])
say('freezedetect n=0.003 d=0.6:', re.findall(r'freeze_(?:start|end|duration): [0-9.]+', fz) or 'none')
sd = err(['ffmpeg', '-nostats', '-i', final, '-vn', '-af', 'silencedetect=n=-45dB:d=0.4', '-f', 'null', '-'])
say('silencedetect n=-45dB d=0.4:', re.findall(r'silence_(?:start|end|duration): [0-9.]+', sd) or 'none')
s0 = err(['ffmpeg', '-nostats', '-t', '1', '-i', final, '-vn', '-af', 'silencedetect=n=-45dB:d=0.02', '-f', 'null', '-'])
say('first sound (silence at start):', re.findall(r'silence_(?:start|end): [0-9.]+', s0)[:2] or 'none')
lu = err(['ffmpeg', '-nostats', '-i', final, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-']).split('Summary:')[-1]
say('loudness:', ' | '.join(l.strip() for l in lu.splitlines() if re.search(r'I:|Peak:|LRA:', l)))
run(['ffmpeg', '-v', 'error', '-y', '-i', final, '-vf', 'fps=1/5,scale=240:-2,tile=9x6:padding=4', '-frames:v', '1', '-q:v', '4', f'{Q}/contact_5s.jpg'])
marks = [(f'join {k + 1}', starts[k] + XF / 2) for k in range(1, N)] + [('intro', 1.5)] + [(f'banner {k + 1}', t0 + 1.2) for k, (_, t0, *__) in enumerate(ov[1:-1])] + [('end CTA', total - 1.0), ('last frame', total - 0.05)]
for j, (nm, tt) in enumerate(marks):
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{tt:.3f}', '-i', final, '-frames:v', '1', '-vf', 'scale=540:-2', '-q:v', '4', f'{T}/m{j:02d}.jpg'])
ims = [Image.open(f'{T}/m{j:02d}.jpg') for j in range(len(marks))]; cols = 7; rows = -(-len(ims) // cols)
sheet = Image.new('RGB', (cols * 545, rows * 1000), (20, 20, 20)); dd = ImageDraw.Draw(sheet)
for j, (im, (nm, tt)) in enumerate(zip(ims, marks)):
    x, y = (j % cols) * 545, (j // cols) * 1000; sheet.paste(im, (x, y + 40)); dd.text((x + 8, y + 4), f'{nm} {tt:.2f}s', font=F(FS, 28), fill=(255, 255, 255))
sheet.save(f'{Q}/frames_joins_banners.jpg', quality=80)
for p in parts: os.remove(p)
