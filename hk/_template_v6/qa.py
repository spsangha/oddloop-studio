#!/usr/bin/env python3
"""HK Unlocked Reel gate (template v5). Checks every automatable hook/visual-gate item and prints PASS/FAIL.

  python3 qa.py <reel_folder>          # reads job.json, words.json, timeline.json, the mp4, caption.txt, sources.md

Exit code 0 only if every FAIL-level item passes. INFO lines are for the human look-through (they never fail the gate).
Light CPU: video is decoded once at 108x192 grey, 30 fps, single thread.
"""
import json, os, re, subprocess, sys
import numpy as np

SAFE = (70, 270, 900, 1230)      # hook_spec: all type in the first 3 s
STAGE = (70, 230, 900, 1400)     # visual_rules: essential type after 3 s
UI_FLOOR = 1420                  # nothing at all below this (IG/FB bottom chrome); the OSM credit may touch it

D = os.path.abspath(sys.argv[1]); job = json.load(open(f'{D}/job.json')); G = job.get('gate', {})
res = []


def chk(name, ok, detail='', level='FAIL'):
    res.append((name, bool(ok), detail, level))


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


mp4 = f"{D}/{job['out']}"
# ---------- container ----------
pr = json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', mp4]).stdout)
v = next(s for s in pr['streams'] if s['codec_type'] == 'video'); a = [s for s in pr['streams'] if s['codec_type'] == 'audio']
dur = float(pr['format']['duration']); fps = eval(v['r_frame_rate'])
chk('video 1080x1920', (v['width'], v['height']) == (1080, 1920), f"{v['width']}x{v['height']}")
chk('30 fps', abs(fps - 30) < 0.01, f'{fps:.2f}')
chk('has one audio stream (AAC)', len(a) == 1 and a[0]['codec_name'] == 'aac', a[0]['codec_name'] if a else 'none')
dmin, dmax = G.get('dur', [20, 26])
chk(f'length {dmin}-{dmax} s', dmin <= dur <= dmax, f'{dur:.2f} s')

# ---------- script ----------
lines = [ln['text'] for ln in job['lines']]; words = ' '.join(lines).split()
wmin, wmax = G.get('words', [48, 62])
chk(f'word count {wmin}-{wmax}', wmin <= len(words) <= wmax, str(len(words)))
first = re.split(r'(?<=[.!?])\s', lines[0])[0].split()
chk('first sentence <= 8 words', len(first) <= 8, f"{len(first)}: {' '.join(first)}")
_capbad = [n + 1 for n, ln in enumerate(job.get('lines', [])) if ln.get('caps') and sum(c[0] for c in ln['caps']) != len(ln['text'].split())]   # 20 Dec: build.py silently ignores caps that do not add up
chk('caption chunks (lines[].caps) add up to each line\'s word count', not _capbad, f'lines {_capbad}' if _capbad else 'ok')
spoken = ' '.join(ln.get('say', ln['text']) for ln in job['lines']).split()   # rate uses what is SAID (HK$129 is 4 spoken words)
wps = len(spoken) / (json.load(open(f'{D}/words.json'))[-1][2])
rmin, rmax = G.get('wps', [2.3, 3.2])   # number-heavy scripts read slower; override per job
chk(f'natural speech rate {rmin}-{rmax} words/s (no speed-up)', rmin <= wps <= rmax, f'{wps:.2f} w/s', 'FAIL')
vo = job.get('voice', {})
_rt = int(str(vo.get('rate', '+4%')).strip('+%') or 0)   # owner 12 Dec: brisk, +4% to +8%, never slower
chk('voice en-US-AvaNeural +4% to +8%', vo.get('voice', 'en-US-AvaNeural') == 'en-US-AvaNeural' and 4 <= _rt <= 8, str(vo))
mus = job.get('music')
chk('music: none or a licensed kit file', mus is None or (os.path.exists(mus.get('file', '')) and mus.get('licence')), str(mus))

# ---------- audio ----------
pcm = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-map', '0:a', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout, np.int16) / 32768
win = 160; rms = np.sqrt(np.mean(pcm[:len(pcm) // win * win].reshape(-1, win) ** 2, 1)) + 1e-9
db = 20 * np.log10(rms); peak = db.max()
# onset = first 10 ms window within 30 dB of the loudest window and sustained for 50 ms (ignores the quiet foley tick)
on = next((i for i in range(len(db) - 5) if all(db[i:i + 5] > peak - 30)), None)
onset = on * win / 16000 if on is not None else 99
chk('voice onset <= 0.20 s (measured from the mp4)', onset <= 0.20, f'{onset:.2f} s')
eb = run(['ffmpeg', '-hide_banner', '-nostats', '-i', mp4, '-map', '0:a', '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr
I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', eb)[-1]); TP = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', eb)[-1])
chk('loudness -14 +/-1 LUFS', abs(I + 14) <= 1.0, f'{I:.1f} LUFS')
chk('true peak <= -1.0 dBTP', TP <= -1.0, f'{TP:.1f} dBTP')

# ---------- timeline (text boxes per frame) ----------
tl = json.load(open(f'{D}/timeline.json')); F = tl['frames']
def present(tag, f): return any(b['tag'] == tag or b['tag'].startswith(tag) for b in f['boxes'])
hd_t = [f['t'] for f in F if present('headline', f)]
chk('headline visible at 0.00 s', bool(hd_t) and hd_t[0] == 0.0)
chk('headline gone by 3.0 s (never pinned)', hd_t and max(hd_t) <= 3.0, f'last {max(hd_t):.2f} s' if hd_t else '')
hen = re.sub(r'[{}]', '', job['headline']['en']).split(); hzh = re.sub(r'[{}\s]', '', job['headline']['zh'])
chk('one bilingual headline pair (EN <= 7 words, ZH <= 14 glyphs)', len(hen) <= 7 and len(hzh) <= 14, f'{len(hen)} words / {len(hzh)} glyphs')
proof = G.get('proof_tag', 'wash' if job.get('look') == 'sketch' else 'price_pin')   # sketch: the wash bloom is the second state
pt = next((f['t'] for f in F if present(proof, f)), 99)
chk('second proof state by 1.6 s', pt <= 1.6, f'{proof} at {pt:.2f} s')
cav = job.get('caveat', {}); ct = next((f['t'] for f in F if f['t'] >= float(cav.get('at', 99)) and present(cav.get('tag', proof), f)), 99)
chk('caveat on screen by 3.0 s', cav.get('text') and ct <= 3.0, f"'{cav.get('text')}' at {ct:.2f} s")
bad = []; low = []; pills = 0; capbad = []
for f in F:
    big = [b for b in f['boxes'] if b['essential'] and b['tag'] not in ('caption', 'osm_credit')]
    for b in f['boxes']:
        x0, y0, x1, y1 = b['box']
        if b['tag'] == 'osm_credit':
            if y1 > UI_FLOOR: low.append((f['t'], b['tag'], b['box']))
            continue
        if b['tag'] == 'caption':
            if f['t'] < 3.0 and y1 > SAFE[3]: capbad.append((f['t'], b['box']))
            if not (STAGE[0] <= x0 and x1 <= STAGE[2] and y1 <= STAGE[3]): capbad.append((f['t'], b['box']))
            continue
        if not b['essential']: continue
        Z = SAFE if f['t'] < 3.0 else STAGE
        if not (Z[0] <= x0 and x1 <= Z[2] and Z[1] <= y0 and y1 <= Z[3]): bad.append((f['t'], b['tag'], b['box']))
    pills = max(pills, sum(1 for b in f['boxes'] if b['tag'] in ('price_pin',) or b['tag'].startswith('label:')))
def first_of(lst): return f'{len(lst)} frames, e.g. {lst[0]}' if lst else ''
chk('type inside x70-900 / y270-1230 (0-3 s) and x70-900 / y230-1400 after', not bad, first_of(bad))
chk('captions: one pair inside x70-900, above y 1400', not capbad, first_of(capbad))
chk(f'nothing below y {UI_FLOOR}', not low, first_of(low))
chk('at most one floating pill at a time', pills <= 1, str(pills))
chk('OSM credit on every map frame', all(present('osm_credit', f) for f in F if f['scene'] in ('map', 'summary')) if job.get('map') else True)
chk('ends on a saveable summary card >= 2.0 s', F and F[-1]['scene'] in ('summary',) and
    (F[-1]['t'] - next(f['t'] for f in F if f['scene'] == F[-1]['scene'])) >= 1.95, F[-1]['scene'] if F else '')

# end object (any theme: card / ticket / receipt / chit / ...): no label may touch its value (lead 7 Dec): boxes must not
# intersect and must keep a horizontal gap >= 16 px wherever they share rows
def _end_clash(f):
    vals = [b['box'] for b in f['boxes'] if b['tag'] == 'sum_val']
    labs = [b['box'] for b in f['boxes'] if b['tag'] in ('sum_row', 'sum_row_zh', 'sum_title', 'sum_title_zh', 'sum_foot')]
    for v in vals:
        for l in labs:
            if l[1] < v[3] and v[1] < l[3] and l[2] + 16 > v[0] and l[0] < v[2]: return (l, v)
_ec = [(f['t'], _end_clash(f)) for f in F if f['scene'] == 'summary' and _end_clash(f)]
chk(f"end object: labels clear of values (no overlap, gap >= 16 px; theme {job.get('theme', 'SKETCHBOOK')})", not _ec,
    f'{len(_ec)} frames, e.g. {_ec[0]}' if _ec else f"{sum(f['scene'] == 'summary' for f in F)} frames checked")

# ---------- picture ----------
raw = subprocess.run(['ffmpeg', '-v', 'error', '-threads', '1', '-i', mp4, '-vf', 'scale=108:192,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, 192, 108).astype(np.float32)
dif = np.abs(np.diff(fr, axis=0)).mean((1, 2))
chk('frame 0 not black', fr[0].mean() > 30, f'mean {fr[0].mean():.0f}')
mot = np.abs(fr[min(10, len(fr) - 1)] - fr[0]).mean()
chk('motion by 0.35 s (route already moving)', mot > 0.4, f'diff {mot:.2f}')
# full-frame rule (lead 1 Dec 2026): sample 1 frame per second; FAIL if any horizontal band taller than 12 % of the frame
# is flat paper (row std < 6 at 540x960) outside the caption zone y 1240-1420. Catches art that sits in a half-height band.
_raw = subprocess.run(['ffmpeg', '-v', 'error', '-threads', '1', '-i', mp4, '-vf', 'fps=1,scale=540:960,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
_ff = np.frombuffer(_raw, np.uint8).reshape(-1, 960, 540).astype(np.float32); _bad = []
for _i, _f in enumerate(_ff):
    _flat = _f.std(1) < 6.0; _best = _run = _y0 = _by = 0
    for _y in range(960):
        if 620 <= _y < 710: _run = 0; continue
        if _flat[_y]:
            if _run == 0: _y0 = _y
            _run += 1
            if _run > _best: _best, _by = _run, _y0
        else: _run = 0
    if _best * 2 > 0.12 * 1920: _bad.append((_i, _by * 2, _best * 2))
chk('full frame: no flat paper band > 12 % of the height (1 fps, outside captions)', not _bad,
    f'{len(_bad)} of {len(_ff)} s fail, first (s, y, h px) {_bad[:3]}' if _bad else f'{len(_ff)} s checked')
held = 0; run_ = 0
for d in dif:
    run_ = run_ + 1 if d < 0.02 else 0; held = max(held, run_)
chk('no frame held >= 2.0 s', held / 30 < 2.0, f'longest still {held / 30:.2f} s')
# visual change events = scene cuts + pills/overlays appearing (from the timeline) + camera punch keys in the job
tags_prev = set(); changes = []
for f in F:
    tags = set(b['tag'].split(':')[0] for b in f['boxes'] if b['tag'] not in ('caption', 'osm_credit'))
    if f['t'] > 0 and tags != tags_prev and (not changes or f['t'] - changes[-1] > 0.3): changes.append(f['t'])
    tags_prev = tags
# hard cuts inside the plate (blend False): two keys less than 0.01 s apart are a real shot change on screen
def _pk(k):
    if isinstance(k, (int, float)): return float(k)
    m_ = re.match(r'L(\d+)([+-][\d.]+)?$', str(k)); st_ = _lstart.get(int(m_[1])) if m_ else None
    return None if st_ is None else st_ + float(m_[2] or 0)
_lstart = {}; _ws = json.load(open(f'{D}/words.json')); _ws = _ws if isinstance(_ws, list) else _ws.get('words', []); _n = 0
for _i, _l in enumerate(job['lines']):
    if _n < len(_ws): _lstart[_i + 1] = float(_ws[_n][1])
    _n += len(_l.get('en', _l.get('text', '')).split())
if (job.get('plate') or {}).get('blend') is False:
    _k = [_pk(k[0]) for k in job['plate']['keys']]
    for _a, _b in zip(_k, _k[1:]):
        if _a is not None and _b is not None and 0 <= _b - _a < 0.01 and 0 < _b and all(abs(_b - c) > 0.3 for c in changes): changes.append(_b)
cam = [k[0] for k in (job.get('map') or {}).get('camera', []) if isinstance(k[0], (int, float)) and 0 < k[0] <= 3.0]
c3 = sorted(set([round(t, 1) for t in changes if t <= 3.0] + [round(float(t), 1) for t in cam]))
chk('>= 3 visual changes in 0-3 s', len([t for t in c3 if t <= 3.0]) >= 3, str(c3))
sc_t = sorted(set([0.0] + [f['t'] for i, f in enumerate(F) if i and f['scene'] != F[i - 1]['scene']] + changes))
asl = dur / max(1, len(sc_t))
chk('average shot length 1.0-2.2 s', 1.0 <= asl <= 2.2, f'{asl:.2f} s over {len(sc_t)} states', 'INFO')
mean_y = fr.mean() * 1.0
_dark = False                                        # dark evening themes (HARBOUR, TRAM, LANTERN; lead 7 Dec) use the night rule
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import themes as _th0
    _dark = _th0._lum(_th0.T[str(job.get('theme') or 'SKETCHBOOK').upper()]['c'].get('paper', (248, 245, 238))) < 0.2
except Exception: pass
_day = job.get('look', 'map_day') == 'map_day' and not _dark
chk('bright frame (mean luma ~120-175 for drawn day maps)' if _day else 'night look / dark theme: mean luma >= 34', (110 <= mean_y <= 180) if _day else mean_y >= 34, f'mean {mean_y:.0f} (gray, full range)', 'INFO')

# ---------- look (v6, 24 Nov): rotation, thumbnail difference, brightness by design ----------
chk('no real video clip or footage (owner 24 Nov: real clips off)', not job.get('backdrop'), 'job.json has "backdrop"' if job.get('backdrop') else 'none')
LOOKS_OK = ('map_day', 'sketch', '3d_mini')   # 3d_mini: our own Blender miniature world (owner 7 + 12 Dec)                   # owner 24 Nov: neon is off (code kept, not allowed); menu not shipped
pl = job.get('plate')                                  # our own pre-rendered animation (e.g. Blender): allowed, never footage
if pl:
    _pf = [f"{D}/{pl['file'] % i}" for i in range(pl.get('frames', 0))]
    _man = set(open(f'{D}/plates_manifest.txt').read().split()) if os.path.exists(f'{D}/plates_manifest.txt') else set()   # CI encode lists the frames it used
    _have = sum(os.path.exists(x) or os.path.relpath(x, D) in _man for x in _pf)
    chk('plate: our own render, "made_by" set, every frame file on disk (or in the CI encode manifest)', bool(pl.get('made_by')) and _pf and _have == len(_pf),
        f"made_by {pl.get('made_by')!r}, {_have}/{len(_pf)} frames" + (' (CI manifest)' if _man else ''))
look = job.get('look')
chk('look named in job.json and in the rotation ' + str(LOOKS_OK), look in LOOKS_OK, str(look))
try: REGL = [e for e in json.load(open('/home/user/workspace/hkunlocked/used_topics.json')) if 'parked' not in str(e.get('status', ''))]   # parked = built, NOT posted
except Exception: REGL = []
import datetime as _dt
today = _dt.date.fromisoformat(job.get('date', _dt.date.today().isoformat()))
prev = sorted([e for e in REGL if e.get('slug') != job.get('slug') and e.get('category') != 'poll' and _dt.date.fromisoformat(e['date']) < today], key=lambda e: e['date'])
# theme gate (rule (0), lead 7 Dec): job.json "theme" is one of the eight and not used by any of the previous five Reels
# (posted order in used_topics.json, same day included; a Reel without the field counts as SKETCHBOOK); SKETCHBOOK at most once in 7
import glob as _gl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import themes as _th
def _theme_of(e):
    if e.get('theme'): return str(e['theme']).upper()
    for jf in sorted(_gl.glob(f"/home/user/workspace/hkunlocked/reels/{e.get('date')}_{e.get('slug')}*/job.json")):
        try: return str(json.load(open(jf)).get('theme') or 'SKETCHBOOK').upper()
        except Exception: pass
    return 'SKETCHBOOK'
_prevT = sorted([e for e in REGL if e.get('slug') != job.get('slug') and e.get('category') != 'poll' and _dt.date.fromisoformat(e['date']) <= today], key=lambda e: e['date'])
_last = [(e.get('slug'), _theme_of(e)) for e in _prevT[-6:]]
theme = str(job.get('theme') or '').upper()
_clash = [sl for sl, th in (_last[-6:] if theme == 'SKETCHBOOK' else _last[-5:]) if th == theme]
chk('theme named (one of ' + '/'.join(_th.NAMES) + ') and not used in the previous five Reels (SKETCHBOOK: previous six)', theme in _th.NAMES and not _clash,
    f"{theme or 'missing'}; previous: " + ', '.join(f'{sl}={th}' for sl, th in _last[-5:]) + (f' | clash: {", ".join(_clash)}' if _clash else ''))
plook = prev[-1].get('look', 'map_day') if prev else None
md7 = sum(1 for e in prev if 1 <= (today - _dt.date.fromisoformat(e['date'])).days <= 6 and e.get('look', 'map_day') == 'map_day')
# owner 24 Nov: route guides (hike, beach, eatery, outing: one place with a mapped route) keep the map and directions look on any day
route_guide = bool(job.get('route_guide')) and look in ('map_day', 'sketch')
# owner 12 Dec + HK automation: daily Reels are cut from the reusable 3D library (no new render), so 3d_mini may repeat
route_guide = route_guide or (look == '3d_mini' and 'render library' in str(job.get('plate', {}).get('made_by', '')))
_npr = str(job.get('no_photo_reason', '')).strip()
chk('look differs from the previous Reel (route guides exempt; map_day may repeat only with "no_photo_reason" saying why no sketch photo exists)', route_guide or look != plook or (look == 'map_day' and len(_npr) >= 12), f'this {look}, previous {plook}, route_guide {route_guide}, no_photo_reason {_npr[:40]!r}')
pe = prev[-1] if prev else {}
fr_, op_ = job.get('format_row'), job.get('opener_pattern')
chk('format_row (0-8, creative_formats_v6.md; 0 = our own route guide, may repeat) and opener_pattern set, both different from the previous Reel',
    isinstance(fr_, int) and 0 <= fr_ <= 8 and bool(op_) and (fr_ == 0 or fr_ != pe.get('format_row')) and str(op_).strip().lower() != str(pe.get('opener_pattern', '')).strip().lower(),
    f"row {fr_} / '{op_}' vs previous row {pe.get('format_row')} / '{pe.get('opener_pattern')}'")
TH = '/home/user/workspace/hkunlocked/look_thumbs'; os.makedirs(TH, exist_ok=True)
def thumbs_of(mp4_):
    out = []
    for ts in (0.0, 3.0):
        r_ = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ts), '-i', mp4_, '-frames:v', '1', '-vf', 'scale=108:192', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True).stdout
        out.append(np.frombuffer(r_, np.uint8).reshape(192, 108, 3).astype(np.float32) if len(r_) == 108 * 192 * 3 else None)
    return out
def stored(e):
    f = f"{TH}/{e['date']}_{e['slug']}.npy"
    if not os.path.exists(f):                       # seed from the Reel folder once
        import glob as _g
        for jd in _g.glob(os.path.join(os.path.dirname(D), f"{e['date']}_{e['slug']}*", 'job.json')):
            jj = json.load(open(jd)); m_ = os.path.join(os.path.dirname(jd), jj.get('out', ''))
            if os.path.exists(m_):
                t_ = thumbs_of(m_)
                if all(x is not None for x in t_): np.save(f, np.stack(t_))
                break
    return np.load(f) if os.path.exists(f) else None
mine = thumbs_of(mp4); dd = []
for e in prev[-2:]:
    o = stored(e)
    if o is not None and all(x is not None for x in mine):
        dd.append((e['slug'], min(float(np.abs(mine[0] - o[0]).mean()), float(np.abs(mine[1] - o[1]).mean()))))
chk('thumbnails at 0 s and 3.0 s differ from the last two Reels (mean abs diff >= 18)', all(v >= 18 for _, v in dd), ', '.join(f'{k} {v:.1f}' for k, v in dd) or 'no earlier thumbnails')
# brightness on full-resolution frames (neon ruling 24 Nov): 0-3 s and any frame with a card / sign / summary: mean >= 34 and >= 4.2 % > 180;
# map-only or backdrop-only frames: mean >= 26 and >= 1.2 % > 180
if look == 'neon':
    CARD = ('week', 'compare', 'steps', 'ladder', 'days', 'summary')
    def kind_of(f):
        if f['t'] < 3.0: return 'hook'
        if f['scene'] in CARD or any(b['tag'].startswith(('sign:', 'money', 'summary')) and b['box'][3] > 230 and b['box'][1] < 1400 for b in f['boxes']): return 'card'   # a sign that is actually on screen
        return 'map' if f.get('map') else 'backdrop'
    raw_ = subprocess.run(['ffmpeg', '-v', 'error', '-threads', '1', '-i', mp4, '-vf', 'select=not(mod(n\\,5)),format=gray', '-vsync', '0', '-f', 'rawvideo', '-'], capture_output=True).stdout
    FG = np.frombuffer(raw_, np.uint8).reshape(-1, 1920, 1080)
    badb = []; worst = {}
    for i, g in enumerate(FG):
        n = i * 5
        if n >= len(F): break
        k = kind_of(F[n]); mn = float(g.mean()); hi = float((g > 180).mean() * 100)
        lim = (34, 4.2) if k in ('hook', 'card') else (26, 1.2)
        w_ = worst.setdefault(k, [999, 999]); w_[0] = min(w_[0], mn); w_[1] = min(w_[1], hi)
        if mn < lim[0] or hi < lim[1]: badb.append(f"{F[n]['t']:.2f} s {k} {mn:.1f}/{hi:.2f}")
    chk('neon brightness (every 5th frame, full res)', not badb, (first_of(badb) + ' | ' if badb else '') + 'worst ' + ', '.join(f'{k} {v[0]:.1f}/{v[1]:.2f}%' for k, v in worst.items()))

# ---------- hand-over files ----------
cap = open(f'{D}/caption.txt').read().strip() if os.path.exists(f'{D}/caption.txt') else ''
last = cap.splitlines()[-1].split() if cap else []
chk('caption.txt one block <= 2200 chars', cap and len(cap) <= 2200, f'{len(cap)} chars')
chk('caption: hashtags last line, 3-5 tags', 3 <= len(last) <= 5 and all(w.startswith('#') for w in last), ' '.join(last))
chk('caption credits OpenStreetMap', 'OpenStreetMap' in cap or not job.get('map'))
MEDIA_OK = ('Pexels', 'Pixabay', 'Unsplash', 'Wikimedia Commons')   # looks_v6_brief section 10
media = job.get('media', [])
if job.get('backdrop') or media:
    bad = [m.get('id', '?') for m in media if not (m.get('platform') in MEDIA_OK and m.get('url', '').startswith('https://') and m.get('author'))]
    chk('media rows: platform in Pexels/Pixabay/Unsplash/Wikimedia Commons, https url, author', media and not bad, ', '.join(bad) or (f'{len(media)} rows' if media else 'backdrop set but no media rows'))
    miss = [m['author'] for m in media if m.get('platform') and f"{m.get('author')} / {m['platform']}" not in cap]
    chk('caption credits each clip/photo as "<author> / <platform>"', not miss, ', '.join(miss))
if look == 'sketch':                                 # looks_v6_brief 9.3: one free-licence photo of the subject, credited
    LIC = lambda l: l in ('CC0', 'Public domain') or l.startswith('CC BY')
    phs = job.get('photos', [])
    badp = [p_.get('file', '?') for p_ in phs if not (p_.get('title') and p_.get('author') and p_.get('licence') and p_.get('url', '').startswith('https://') and LIC(p_.get('licence', '')))]
    chk('sketch photo(s): title, author, licence (CC0 / Public domain / CC BY* / CC BY-SA*), https url', phs and not badp, ', '.join(badp) or f'{len(phs)} photo(s)' if phs else 'no photos')
    chk('sketch photo credited on the cheat-sheet', any(present('photo_credit', f) for f in F))
chk('caption has Chinese summary', bool(re.search(r'[\u4e00-\u9fff]{6,}', cap)))
src = open(f'{D}/sources.md').read() if os.path.exists(f'{D}/sources.md') else ''
chk('sources.md with URLs', src.count('http') >= 2, f"{src.count('http')} URLs")
for n in ('contact_sheet_1s.jpg', 'contact_sheet_0-3s.jpg'):
    chk(f'{n} present', os.path.exists(f'{D}/{n}'))

# ---------- no repeat (owner 2026-11-22) ----------
nr = run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'norepeat.py'), 'check', D])
chk('topic not a repeat (norepeat.py; job.json "topic")', nr.returncode == 0, nr.stdout.strip()[:300])

# ---------- report ----------
w = max(len(r[0]) for r in res)
fails = 0
for name, ok, det, lvl in res:
    tag = 'PASS' if ok else ('FAIL' if lvl == 'FAIL' else 'INFO')
    fails += (not ok and lvl == 'FAIL')
    print(f'{tag:4}  {name:<{w}}  {det}')
print('\nGATE:', 'PASS' if not fails else f'FAIL ({fails})')
json.dump([dict(item=r[0], ok=r[1], detail=r[2], level=r[3]) for r in res], open(f'{D}/qa.json', 'w'), indent=1)
if not fails:
    run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'norepeat.py'), 'add', D])
    if all(x is not None for x in mine): np.save(f"{TH}/{job.get('date')}_{job.get('slug')}.npy", np.stack(mine))   # this Reel's look thumbnails   # record the topic once the Reel passes
sys.exit(1 if fails else 0)
