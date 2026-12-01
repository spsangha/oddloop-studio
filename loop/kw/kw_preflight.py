#!/usr/bin/env python3
"""Kinda Wild PRE-FLIGHT: run on a finished Short BEFORE upload.
Usage: python3 kit/kw_preflight.py <film.mp4> [outdir] [--json]
It does NOT predict views (no tool can). It measures the things our own posted Shorts
showed matter, and writes two sheets the lead MUST open:
  pre_hook.jpg   8 frames from the first 3 s (what a swiping viewer sees)
  pre_pace.jpg   one frame per second, with QUIET stretches marked in red
Parts:
  A OPENING  frame 0 not blank, sound and words from the start, picture changes 3 times in 3 s
  B MIDDLE   6 s to 60% of the film: no stretch over 3.5 s without a new picture (where our weak Shorts lose people)
  C ENDING   last third still moves, last frame returns to frame 0, no silent tail
  D FILE     size, length, loudness, peaks, silence gaps, dark frames
Result line: PREFLIGHT PASS / PREFLIGHT FIX (n) with the exact seconds to fix.
FIX = a real defect, do not upload. LOOK = a risk the numbers cannot judge; the lead decides on the sheet.
CALIBRATION 1 Dec 2026 on 4 posted Shorts: splinter (82% watched) and pea (43%) get the same LOOK flags,
mouth (69%) and fat (49%) both pass. So cut counts do NOT tell a winner from a loser; the LOOK flags only
point the eye at seconds. What separated them is on the sheet: a person with a visible consequence.
First real catch (neck crack): 20.6-27.5 s is one unchanging shot under the label WALKING while nobody walks."""
import subprocess, sys, os, json, re
import numpy as np
args = [a for a in sys.argv[1:] if not a.startswith('--')]; AS_JSON = '--json' in sys.argv
F = args[0]; OUT = args[1] if len(args) > 1 else os.path.join(os.path.dirname(F) or '.', 'preflight')
os.makedirs(OUT, exist_ok=True); fixes = []; notes = []; M = {}
def say(ok, part, msg, hard=True):
    tag = 'PASS' if ok else ('FIX ' if hard else 'LOOK')
    print(f'{tag} {part} {msg}')
    if not ok: (fixes if hard else notes).append(f'{part} {msg}')
def run(cmd): return subprocess.run(cmd, capture_output=True, text=True)
pr = json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',F]).stdout)
v = [s for s in pr['streams'] if s['codec_type']=='video'][0]; dur = float(pr['format']['duration'])
w, h = 135, 240
raw = subprocess.run(['ffmpeg','-v','error','-i',F,'-vf',f'scale={w}:{h}','-pix_fmt','gray','-f','rawvideo','-'],capture_output=True).stdout
g = np.frombuffer(raw,np.uint8).reshape(-1,h,w).astype(np.int16); n = len(g); fps = n/dur
d = np.abs(g[1:]-g[:-1]).mean(axis=(1,2))            # frame-to-frame change
def T(i): return i/fps
# "new picture" moments: a cut or a big one-frame change; plus slow change measured over 1 s
cuts = [i+1 for i in range(1,n-2) if d[i] > 9 and d[i] > 2.5*max((d[i-1]+d[i+1])/2, 0.3)]
step = int(fps); slow = np.array([np.abs(g[min(i+step,n-1)]-g[i]).mean() for i in range(n)])  # change over the next second
# ---------- A OPENING
f0 = g[0]; say(f0.mean() > 40 and f0.std() > 18, 'A', f'frame 0 is a real picture (brightness {f0.mean():.0f}, detail {f0.std():.0f})')
c3 = [c for c in cuts if T(c) <= 3.2]; M['shots_first3s'] = len(c3)+1
say(len(c3) >= 2, 'A', f'{len(c3)+1} pictures in the first 3 s (rule: 3, subject then inside or proof then close-up); cuts at {[round(T(c),1) for c in c3]} s; judge on pre_hook.jpg', hard=False)
ch1 = float(np.abs(g[int(fps)]-g[0]).mean()); M['change_first1s'] = round(ch1,1)
say(ch1 > 3, 'A', f'visible change inside the first second ({ch1:.1f})')
sd = run(['ffmpeg','-hide_banner','-nostats','-i',F,'-af','silencedetect=n=-40dB:d=0.25','-vn','-f','null','-']).stderr
sil = [(float(a), float(b)) for a,b in re.findall(r'silence_start: (-?[\d.]+)[\s\S]*?silence_end: ([\d.]+)', sd)]
lead = max([b for a,b in sil if a <= 0.05], default=0.0); M['voice_starts_s'] = round(lead,2)
say(lead <= 0.35, 'A', f'voice starts at {lead:.2f} s (must be within 0.35 s)')
# ---------- B MIDDLE (6 s .. 60%): longest stretch with no new picture
def quiet_runs(t0, t1, limit):
    ev = sorted({t0, t1} | {T(c) for c in cuts if t0 < T(c) < t1} | {T(i) for i in range(n) if t0 < T(i) < t1 and slow[i] > 14})
    return [(round(a,1), round(b,1)) for a,b in zip(ev, ev[1:]) if b-a > limit]
m0, m1 = min(6.0, dur*0.2), dur*0.6
qm = quiet_runs(m0, m1, 3.5); M['middle_quiet'] = qm
mc = [c for c in cuts if m0 < T(c) < m1]; M['middle_cuts_per_10s'] = round(len(mc)/(m1-m0)*10,1)
M['middle_motion'] = round(float(slow[int(m0*fps):int(m1*fps)].mean()),1)
say(not qm, 'B', f'middle {m0:.0f}-{m1:.0f} s: new picture at least every 3.5 s' + (f'; QUIET at {qm} s: on pre_pace.jpg (red frames) something must visibly happen to the person or object there' if qm else f' ({M["middle_cuts_per_10s"]} cuts per 10 s)'), hard=False)
low = [round(T(i),1) for i in range(int(m0*fps), int(m1*fps), int(fps)) if slow[i:i+int(2*fps)].max() < 2.0]
say(not low, 'B', 'nothing frozen for 2 s in the middle' + (f' (frozen from {low} s)' if low else ''))
# ---------- C ENDING
e0 = dur*0.6; qe = quiet_runs(e0, dur-0.5, 4.5); M['end_quiet'] = qe
M['end_motion'] = round(float(slow[int(e0*fps):n-step].mean()),1)
say(not qe, 'C', 'ending keeps changing (no stretch over 4.5 s)' + (f'; QUIET at {qe} s' if qe else ''), hard=False)
loop = float(np.abs(g[-1]-g[0]).mean()); M['loop_gap'] = round(loop,1)
say(loop < 6, 'C', f'last frame returns to frame 0 (gap {loop:.1f}; under 4 is seamless, under 6 is fine by eye)')
tail = [a for a,b in sil if b >= dur-0.05]; tl = dur-tail[0] if tail else 0.0
say(tl <= 0.6, 'C', f'no silent tail ({tl:.2f} s)')
# ---------- D FILE
say(v['width']==1080 and v['height']==1920, 'D', f"size {v['width']}x{v['height']}")
say(20 <= dur <= 40, 'D', f'length {dur:.1f} s (20-40)')
a = run(['ffmpeg','-hide_banner','-nostats','-i',F,'-af','loudnorm=print_format=summary','-vn','-f','null','-']).stderr
I = float(re.search(r'Input Integrated:\s+(-?[\d.]+)',a).group(1)); TP = float(re.search(r'Input True Peak:\s+(-?[\d.]+)',a).group(1))
say(-15.5 <= I <= -12.5, 'D', f'loudness {I} LUFS'); say(TP <= -1.0, 'D', f'true peak {TP} dBTP')
gaps = [(round(a,1), round(b-a,2)) for a,b in sil if 0.05 < a and b < dur-0.05 and b-a > 0.6]
say(not gaps, 'D', 'no silence gap over 0.6 s inside the film' + (f' (at {gaps})' if gaps else ''))
mb = g.mean(axis=(1,2)); dk = np.where(mb < 40)[0]
say(mb.min() > 12, 'D', f'no black frame (darkest {mb.min():.0f})')
if len(dk) and mb.min() > 12: say(False, 'D', f'dark picture from {T(dk[0]):.1f} to {T(dk[-1]):.1f} s (fine if it is a planned X-ray on black; check the subject is bright and the label readable)', hard=False)
# words per second, if the script sits next to the film
sp = os.path.join(os.path.dirname(F) or '.', 'script.txt')
if os.path.exists(sp):
    wc = len(open(sp).read().split()); M['words_per_s'] = round(wc/dur,2)
    say(2.3 <= wc/dur <= 3.6, 'D', f'{wc} words, {wc/dur:.2f} per second (2.3-3.6)', hard=False)
M.update(length_s=round(dur,1), cuts_total=len(cuts), cuts_per_10s=round(len(cuts)/dur*10,1))
# ---------- sheets
ts = [0.0,0.25,0.5,0.75,1.0,1.5,2.0,3.0]
sel = '+'.join(f'eq(n\\,{int(t*fps)})' for t in ts)
run(['ffmpeg','-v','error','-y','-i',F,'-vf',f"select='{sel}',scale=270:480,tile=8x1",'-frames:v','1',os.path.join(OUT,'pre_hook.jpg')])
secs = list(range(int(dur)+1)); red = {s for a,b in qm+qe for s in secs if a <= s < b}
try:
    from PIL import Image, ImageDraw
    cols = 10; rows = -(-len(secs)//cols); S = Image.new('RGB',(cols*162, rows*288),(20,20,20)); D = ImageDraw.Draw(S)
    for k,s in enumerate(secs):
        p = os.path.join(OUT,'_t.jpg'); run(['ffmpeg','-v','error','-y','-ss',str(min(s,dur-0.05)),'-i',F,'-frames:v','1','-vf','scale=162:288',p])
        if not os.path.exists(p): continue
        x, y = (k%cols)*162, (k//cols)*288; S.paste(Image.open(p),(x,y)); os.remove(p)
        if s in red: D.rectangle([x,y,x+161,y+287], outline=(255,40,40), width=5)
        D.rectangle([x,y,x+38,y+16], fill=(0,0,0)); D.text((x+4,y+2), f'{s}s', fill=(255,255,0))
    S.save(os.path.join(OUT,'pre_pace.jpg'), quality=85)
except Exception as e: print('NOTE pace sheet not written:', e)
print('NUMBERS', json.dumps(M))
print((f'PREFLIGHT PASS' if not fixes else f'PREFLIGHT FIX ({len(fixes)})') + (f', LOOK ({len(notes)})' if notes else '') + f'; open pre_hook.jpg and pre_pace.jpg in {OUT}')
if AS_JSON: json.dump(dict(file=F, fixes=fixes, look=notes, numbers=M), open(os.path.join(OUT,'preflight.json'),'w'), indent=1)
sys.exit(1 if fixes else 0)
