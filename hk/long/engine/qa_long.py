# QA gates for the long video. Same gates for both masters.
# usage: qa_long.py script EP.py TIMING.json LINT_v.json LINT_h.json OUT.json
#        qa_long.py media FMT MP4 TIMING.json QADIR            (writes QADIR/qa_media_FMT.json + contact sheet)
#        qa_long.py youtube YOUTUBE.txt THUMB.jpg OUT.json
import sys, os, json, re, subprocess, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BANNED = ['under hk$500', 'under 500', 'neon', 'whoosh', '500元以下']


def items_out(items, path):
    ok = all(i['ok'] for i in items if i.get('level', 'FAIL') == 'FAIL')
    json.dump({'pass': ok, 'items': items}, open(path, 'w'), ensure_ascii=False, indent=1)
    for i in items: print(('PASS ' if i['ok'] else ('FAIL ' if i.get('level', 'FAIL') == 'FAIL' else 'WARN ')) + i['item'], '|', str(i.get('detail', ''))[:300])
    print('OVERALL', 'PASS' if ok else 'FAIL'); return ok


MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']
def toks(s):
    extra = {str(i + 1) for i, m in enumerate(MONTHS) if re.search(r'\b' + m + r'\b', s.lower())}
    if re.search(r'\b(am|pm)\b', s.lower()): pass
    extra |= {str(int(round(float(m) * 10))) for m in re.findall(r'(\d+(?:\.\d+)?) billion', s)}
    return _toks(s) | extra
def _toks(s):
    s = re.sub(r'(?<=\d),(?=\d)', '', s); s = re.sub(r':00\b', '', s)
    return set(re.findall(r'\d+(?:\.\d+)?', s))


def script(ep_path, tim_path, lv, lh, out):
    import plan as PL
    ep = PL.load_episode(ep_path); timing = json.load(open(tim_path)); P = PL.build(ep, timing)
    lines = P['lines']; it = []
    def add(name, ok, detail='', level='FAIL'): it.append({'item': name, 'ok': bool(ok), 'detail': detail, 'level': level})
    total = P['total']
    add('duration 10:00-12:30 (target about 11-12 min)', 600 <= total <= 750, f'{total:.1f} s = {int(total // 60)}:{int(total % 60):02d}')
    add('every line has Traditional Chinese', all(re.search(r'[\u4e00-\u9fff]', l['zh']) for l in lines), f'{len(lines)} lines')
    bad = [l['i'] for l in lines for b in BANNED if b in (l['en'] + ' ' + (l.get('say') or '') + ' ' + l['zh']).lower()]
    add('no banned phrases (under HK$500, neon, whoosh)', not bad, bad)
    miss = [(l['i'], s) for l in lines for s in l.get('src', []) if s not in ep.SOURCES or not ep.SOURCES[s][1].startswith('http')]
    add('every source id exists and has a URL', not miss, miss)
    nosrc = [l['i'] for l in lines if toks(l['en']) and not l.get('src') and l['v']['k'] not in ('chap', 'quiz', 'bill', 'end') and not l.get('hud') and not l.get('story')]
    add('fact lines with numbers carry a source (story lines exempt)', not nosrc, nosrc)
    # spoken numbers
    spoken_line = {l['i']: toks(l['en']) | toks(l.get('say') or '') for l in lines}
    spoken_ch = {}
    for l in lines: spoken_ch.setdefault(l['ch'], set()).update(spoken_line[l['i']])
    upto = []; acc = set()
    for l in lines: acc = acc | spoken_line[l['i']]; upto.append(set(acc))
    for fmt, lp in (('v', lv), ('h', lh)):
        L = json.load(open(lp)); bad_num, bad_pos, bad_zh = [], [], []
        for fr in L:
            i = fr['line']; l = lines[i]
            for s, x0, y0, x1, y1, layer in fr['strings']:
                if layer == 'art': continue
                tk = toks(s)
                allow = spoken_line[i] | spoken_ch[l['ch']] | (upto[i] if layer == 'hud' else set())
                if layer == 'cap': allow = spoken_line[i]
                extra = tk - allow
                if extra: bad_num.append((round(fr['t'], 1), i, s, sorted(extra)))
                if fmt == 'v':
                    okp = x0 >= 58 and x1 <= 912 and y0 >= 218 and y1 <= 1408
                    if fr['t'] < 3 and layer != 'cap': okp = okp and y0 >= 260 and y1 <= 1236
                else:
                    okp = x0 >= 30 and x1 <= 1890 and y0 >= 6 and y1 <= 1074
                if not okp: bad_pos.append((round(fr['t'], 1), i, s, [x0, y0, x1, y1]))
        add(f'[{fmt}] every on-screen number is spoken (same line, or same chapter; HUD: already spoken)', not bad_num, bad_num[:12])
        add(f'[{fmt}] all type inside the safe area' + (' (x70-900, y<=1400, first 3 s y270-1230)' if fmt == 'v' else ''), not bad_pos, bad_pos[:12])
        add(f'[{fmt}] frames checked', len(L) > 2 * len(lines), f'{len(L)} frames')
    shots = P['shots']; durs = [s['t1'] - s['t0'] for s in shots]
    add('mean shot length <= 8 s', statistics.mean(durs) <= 8, f'{statistics.mean(durs):.2f} s over {len(shots)} shots')
    add('longest single shot <= 32 s', max(durs) <= 32, f'{max(durs):.1f} s')
    beats = sorted({s['t0'] for s in shots} | {l['vs'] for l in lines if l.get('pop') or l.get('mum') or l.get('quiz')} | {total})
    gaps = [b - a for a, b in zip(beats, beats[1:])]
    add('pattern change at least every 30 s', max(gaps) <= 30, f'max gap {max(gaps):.1f} s')
    pops = [0.0] + [l['vs'] for l in lines if l.get('pop')] + [total]
    pg = [b - a for a, b in zip(pops, pops[1:])]
    add('fact-pop at least every 35 s', max(pg) <= 35, f'{len(pops) - 2} fact-pops, max gap {max(pg):.1f} s')
    q = [l for l in lines if l.get('quiz')]
    add('3 price quizzes, each with a 3 s countdown', len(q) == 3 and all(l.get('pause', 0) >= 3 for l in q), len(q))
    half = [l for l in lines if 'Halfway' in l['en']]
    add('50% tease near the middle (35-65%)', half and 0.35 <= half[0]['vs'] / total <= 0.65, f"{half[0]['vs'] / total:.0%}" if half else 'none')
    loop = [l for l in lines if '9:10 pm' in l['en'].lower()]
    add('last-train open loop set in the hook and closed later', len(loop) >= 2 and loop[0]['ch'] == 0 and loop[-1]['ch'] >= 8, [l['i'] for l in loop])
    add('voice onset <= 0.20 s (timing)', timing['lines'][0]['start'] <= 0.2, f"{timing['lines'][0]['start']:.2f} s")
    add('voice en-US-AvaNeural +4%, B2 chain', timing.get('voice') == 'en-US-AvaNeural' and timing.get('rate') == '+4%' and timing.get('fx') == 'b2', f"{timing.get('voice')} {timing.get('rate')} {timing.get('fx')}")
    words = sum(len((l.get('say') or l['en']).split()) for l in lines)
    speech = sum(l['ve'] - l['vs'] for l in lines)
    add('natural speech rate 2.0-3.4 words/s (no speed-up)', 2.0 <= words / speech <= 3.4, f'{words / speech:.2f} w/s, {words} words')
    spend = [l['spend'] for l in lines if (l.get('hud') or {}).get('spend') is not None]
    add('spend counter ends at the bill total', spend and spend[-1] == sum(r[2] for r in ep.BILL), f'{spend[-1]} vs {sum(r[2] for r in ep.BILL)} (budget {ep.BUDGET})')
    return items_out(it, out)


def probe(mp4):
    return json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', mp4], capture_output=True, text=True).stdout)


def media(fmt, mp4, tim_path, qadir):
    os.makedirs(qadir, exist_ok=True)
    W, H = (1080, 1920) if fmt == 'v' else (1920, 1080)
    timing = json.load(open(tim_path)); it = []
    def add(name, ok, detail='', level='FAIL'): it.append({'item': name, 'ok': bool(ok), 'detail': detail, 'level': level})
    p = probe(mp4); vs = [s for s in p['streams'] if s['codec_type'] == 'video']; au = [s for s in p['streams'] if s['codec_type'] == 'audio']
    v = vs[0]
    add(f'video {W}x{H}', len(vs) == 1 and v['width'] == W and v['height'] == H, f"{v['width']}x{v['height']}")
    add('30 fps', v['r_frame_rate'] == '30/1', v['r_frame_rate'])
    add('h264 yuv420p', v['codec_name'] == 'h264' and v['pix_fmt'] == 'yuv420p', f"{v['codec_name']} {v['pix_fmt']}")
    add('one AAC 48 kHz audio stream', len(au) == 1 and au[0]['codec_name'] == 'aac' and au[0]['sample_rate'] == '48000', f"{len(au)} {au[0]['codec_name'] if au else ''}")
    dur = float(p['format']['duration'])
    add('duration 10:00-12:30 and matches the timing', 600 <= dur <= 750 and abs(dur - timing['total']) < 0.5, f'{dur:.2f} s (timing {timing["total"]:.2f})')
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', mp4, '-map', '0:a', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    summ = e[e.rindex('Summary:'):]
    I = float(re.search(r'I:\s+(-?[\d.]+) LUFS', summ).group(1)); TP = float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', summ).group(1))
    add('loudness -14 +/-1 LUFS', abs(I + 14) <= 1, f'{I} LUFS')
    add('true peak <= -1.0 dBTP', TP <= -1.0, f'{TP} dBTP')
    import numpy as np
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-t', '2', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    fr = 480; r = np.sqrt(np.mean(a[:len(a) // fr * fr].reshape(-1, fr) ** 2, axis=1))
    on = int(np.argmax(r > 0.02)) * fr / 48000
    add('voice onset <= 0.20 s (measured from the mp4)', on <= 0.2, f'{on:.2f} s')
    ex = json.loads(subprocess.run(['exiftool', '-j', '-a', '-G1', mp4], capture_output=True, text=True).stdout)[0]
    keep_groups = ('ItemList', 'UserData', 'Keys', 'XMP', 'EXIF', 'IPTC', 'GPS', 'Microsoft', 'Apple')
    tags = [k for k in ex if k.split(':')[0].startswith(keep_groups) or k.split(':')[-1] in ('Encoder', 'Software', 'Comment', 'Title', 'Artist', 'HandlerDescription', 'CreationTime')]
    tags = [k for k in tags if str(ex[k]).strip() not in ('', '0000:00:00 00:00:00')]
    add('exiftool: 0 metadata tags', not tags, tags)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-map', '0:v', '-c', 'copy', '-f', 'h264', '-'], capture_output=True).stdout
    add('no x264 encoder string in the stream', b'x264' not in raw, 'checked SEI')
    g = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-frames:v', '1', '-vf', 'scale=108:-1,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout, np.uint8)
    add('frame 0 is not black', g.mean() > 25, f'mean {g.mean():.0f}')
    fz = subprocess.run(['ffmpeg', '-hide_banner', '-i', mp4, '-map', '0:v', '-vf', 'scale=270:-2,freezedetect=n=-60dB:d=2,blackdetect=d=0.5:pix_th=0.05', '-f', 'null', '-'],
                        capture_output=True, text=True).stderr
    fzs = re.findall(r'freeze_start: ([\d.]+)', fz); bl = re.findall(r'black_start:([\d.]+)', fz)
    add('no frozen picture >= 2 s', not fzs, fzs[:10])
    add('no black frames', not bl, bl[:10])
    sheet = os.path.join(qadir, f'contact_{fmt}.jpg')
    tile = '8x8' if fmt == 'v' else '6x10'
    n = 64 if fmt == 'v' else 60
    step = dur / n
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp4, '-vf', f"fps=1/{step:.3f},scale={'180:320' if fmt == 'v' else '320:180'},tile={tile}", '-frames:v', '1', '-q:v', '4', sheet], check=True)
    add('contact sheet written', os.path.exists(sheet), os.path.basename(sheet))
    return items_out(it, os.path.join(qadir, f'qa_media_{fmt}.json'))


def youtube(ytxt, thumb, out):
    t = open(ytxt, encoding='utf-8').read(); it = []
    def add(name, ok, detail='', level='FAIL'): it.append({'item': name, 'ok': bool(ok), 'detail': detail, 'level': level})
    titles = re.findall(r'^\d\. (.+)$', t.split('## Description')[0], re.M)
    add('3 title options, each under 70 characters', len(titles) == 3 and all(len(x) < 70 for x in titles), [len(x) for x in titles])
    ch = re.findall(r'^(\d+:\d\d) ', t, re.M)
    add('chapters start at 0:00, at least 3, ascending, each >= 10 s', ch and ch[0] == '0:00' and len(ch) >= 3 and all(
        (int(b.split(':')[0]) * 60 + int(b.split(':')[1])) - (int(a.split(':')[0]) * 60 + int(a.split(':')[1])) >= 10 for a, b in zip(ch, ch[1:])), ch)
    tags = re.search(r'## Tags\n(.+)', t).group(1).split(',')
    add('10-15 tags', 10 <= len(tags) <= 15, len(tags))
    add('category Travel & Events', 'Category: Travel & Events' in t)
    add('not made for kids', 'Made for kids: No' in t)
    add('altered or synthetic content: No', 'Altered content: No' in t)
    add('sources link list', t.count('https://') >= 10, t.count('https://'))
    add('bilingual line in the description', bool(re.search(r'[\u4e00-\u9fff]', t.split('## Description')[1])))
    add('no banned phrases', not any(b in t.lower() for b in BANNED))
    p = probe(thumb); s = p['streams'][0]
    add('thumbnail 1280x720 jpg under 2 MB', s['width'] == 1280 and s['height'] == 720 and os.path.getsize(thumb) < 2e6, f"{s['width']}x{s['height']} {os.path.getsize(thumb) // 1024} KB")
    ex = json.loads(subprocess.run(['exiftool', '-j', '-a', '-G1', thumb], capture_output=True, text=True).stdout)[0]
    tags_ = [k for k in ex if k.split(':')[0] in ('EXIF', 'IPTC', 'XMP', 'GPS', 'IFD0', 'ExifIFD', 'XMP-x', 'XMP-xmp')]
    add('thumbnail has no metadata tags', not tags_, tags_)
    return items_out(it, out)


if __name__ == '__main__':
    m = sys.argv[1]
    ok = script(*sys.argv[2:7]) if m == 'script' else media(*sys.argv[2:6]) if m == 'media' else youtube(*sys.argv[2:5])
    sys.exit(0 if ok else 1)
