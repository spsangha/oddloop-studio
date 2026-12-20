# Compositor: scenes + HUD + overlays + bilingual captions, for the portrait (v) and landscape (h) masters.
# usage: render.py EP.py TIMING.json FMT shard K N OUT.mp4
#        render.py EP.py TIMING.json FMT stills OUTDIR t1,t2,...   (or 'auto' = one still per line)
import sys, os, json, math, subprocess, bisect
import cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw as D
from draw import *
import scenes as SC
import plan as PL

XF = 0.3   # crossfade seconds


def clock_txt(hhmm):
    h, m = map(int, hhmm.split(':'))
    ap = 'AM' if h < 12 else 'PM'; h12 = h % 12 or 12
    return f'{h12}:{m:02d} {ap}'


class Ctx:
    def __init__(s, ep, P, fmt):
        s.ep, s.P, s.L = ep, P, SC.Lay(fmt)
        s.lines = P['lines']; s.shots = P['shots']
        s.l_t0 = [l['t0'] for l in s.lines]; s.s_t0 = [x['t0'] for x in s.shots]
        s.total = P['total']; s.chunks = {}
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8); s.mc = cairo.Context(surf)
        s.prev_year = {}
        last = None
        for l in s.lines:
            if l['v']['k'] == 'tl':
                s.prev_year[l['i']] = last or l['v']['year']; last = l['v']['year']

    def line_at(s, t): return s.lines[max(0, bisect.bisect_right(s.l_t0, t) - 1)]
    def shot_at(s, t): return max(0, bisect.bisect_right(s.s_t0, t) - 1)


# ---------------- scenes ----------------
def draw_scene(c, X, l, t):
    L = X.L; v = l['v']; k = v['k']
    lt, ld = t - l['t0'], l['t1'] - l['t0']
    si = X.shot_at(t) if X.shots[X.shot_at(t)]['t0'] <= l['t0'] else 0
    sh = next(s for s in X.shots if l['i'] in s['lines'])
    st, sd = t - sh['t0'], sh['t1'] - sh['t0']
    if k == 'kit': SC.kit_scene(c, L, v, st, sd, t, sd)
    elif k == 'split': SC.split_scene(c, L, v, lt, ld, t)
    elif k == 'num': SC.num_scene(c, L, dict(v, _nopop=bool(l.get('pop'))), lt, ld)
    elif k == 'chap': SC.chap_scene(c, L, v, lt, ld, l['ch'], X.ep.CHAPTERS)
    elif k == 'steps': SC.steps_scene(c, L, v, lt, ld)
    elif k == 'quiz': SC.quiz_scene(c, L, v, lt, ld, t)
    elif k == 'sec': SC.sec_scene(c, L, v, lt, ld)
    elif k == 'map': SC.map_scene(c, L, v, lt, ld)
    elif k == 'cmp': SC.cmp_scene(c, L, v, lt, ld)
    elif k == 'fut': SC.fut_scene(c, L, dict(v, _nopop=bool(l.get('pop'))), lt, ld)
    elif k == 'bill': SC.bill_scene(c, L, v, lt, ld, X.ep.BILL, X.ep.BUDGET)
    elif k == 'end': SC.end_scene(c, L, v, lt, ld, t)
    elif k == 'tl': SC.tl_scene(c, L, v, lt, ld, X.prev_year.get(l['i'], v['year']))


DRIFT = 0.012


def art(c, X, t):
    L = X.L; ax, ay, aw, ah = L.art
    l = X.line_at(t); si = X.shot_at(t); sh = X.shots[si]
    c.save(); c.rectangle(ax, ay, aw, ah); c.clip()
    # slow push-in over each shot, so no picture ever holds still (freeze gate)
    z = 1 + DRIFT * min(1.0, max(0.0, (t - sh['t0']) / max(1.0, sh['t1'] - sh['t0'])))
    c.translate(ax + aw / 2, ay + ah / 2); c.scale(z, z); c.translate(-(ax + aw / 2), -(ay + ah / 2))
    if si > 0 and t - sh['t0'] < XF:
        prev = X.lines[X.shots[si - 1]['lines'][-1]]
        draw_scene(c, X, prev, t)
        c.push_group(); draw_scene(c, X, l, t); c.pop_group_to_source(); c.paint_with_alpha(ez((t - sh['t0']) / XF))
    else:
        draw_scene(c, X, l, t)
    # soft daylight sheen that drifts slowly across the picture (keeps every frame alive; about 6% at its centre)
    c.identity_matrix()
    gx = ax + aw * (0.5 + 0.45 * math.sin(t * 0.31)); gy = ay + ah * (0.45 + 0.35 * math.cos(t * 0.23))
    rg = cairo.RadialGradient(gx, gy, 0, gx, gy, 0.55 * max(aw, ah))
    rg.add_color_stop_rgba(0, 1, 0.97, 0.9, 0.07); rg.add_color_stop_rgba(1, 1, 0.97, 0.9, 0)
    c.rectangle(ax, ay, aw, ah); c.set_source(rg); c.fill()
    c.restore()
    return l


# ---------------- HUD ----------------
def hud(c, X, l, t):
    L = X.L
    if l['i'] < 3: return
    x, y, w, h = L.hud
    a = ez((t - X.lines[3]['t0']) / 0.5)
    fillr(c, x, y, w, h, h / 2, INK, 0.86 * a)
    en, zh = X.ep.CHAPTERS[l['ch']]
    if L.P:
        fs = fit(c, en, 'en', 30, 300); txt(c, en, x + 34, y + 42, 'en', fs, WHITE, a); txt(c, zh, x + 34, y + 80, 'zh', 28, GOLD, a)
        cx_clock, cx_spend = x + 360, x + 620
    else:
        fs = fit(c, en, 'en', 34, 520); txt(c, en, x + 40, y + 46, 'en', fs, WHITE, a); txt(c, zh, x + 40 + tw(c, en, 'en', fs) + 24, y + 46, 'zh', 32, GOLD, a)
        cx_clock, cx_spend = x + 1020, x + 1330
    if l['clock'] and l['clock_ch'] == l['ch'] and l['ch'] not in (1, 6, 7, 9):
        SC.icon(c, 'clock', cx_clock, y + h / 2, 0.42, GOLD)
        txt(c, clock_txt(l['clock']), cx_clock + 32, y + h / 2 + 14, 'black', 36 if L.P else 44, WHITE, a)
    if l['spend'] and l['ch'] not in (1, 7):
        val = l['spend']
        if l['spend_prev'] != val:
            f = ez((t - l['vs'] - 0.4) / 0.8); val = int(round(l['spend_prev'] + (val - l['spend_prev']) * f))
        if val > 0:
            SC.icon(c, 'coin', cx_spend, y + h / 2, 0.42, GOLD)
            txt(c, f'HK${val:,}', cx_spend + 32, y + h / 2 + 14, 'black', 36 if L.P else 44, WHITE, a)
        if val > 0 and not L.P: txt(c, '已用 Spent', cx_spend + 290, y + h / 2 + 12, 'zh', 28, (180, 210, 210), a)
    # whole-video progress: chapter stations
    n = len(X.ep.CHAPTERS); prog = t / X.total
    if L.P: bx0, bx1, by = 70, 900, 1412
    else: bx0, bx1, by = 0, 1920, 864
    if L.P:
        line(c, bx0, by, bx1, by, 6, (60, 84, 98))
        line(c, bx0, by, bx0 + (bx1 - bx0) * prog, by, 6, GOLD)
        for i in range(n):
            xx = bx0 + (bx1 - bx0) * X.P['chap_t'].get(i, 0) / X.total
            circ(c, xx, by, 8 if i == l['ch'] else 5, GOLD if X.P['chap_t'].get(i, 0) <= t else (90, 110, 122))
    else:
        c.rectangle(0, 858, 1920, 12); col(c, (40, 60, 72)); c.fill()
        c.rectangle(0, 858, 1920 * prog, 12); col(c, GOLD); c.fill()
        for i in range(n):
            xx = 1920 * X.P['chap_t'].get(i, 0) / X.total
            c.rectangle(xx - 2, 856, 4, 16); col(c, WHITE, 0.9); c.fill()


# ---------------- overlays ----------------
def pop_box(c, X, l, t):
    if not l.get('pop'): return
    L = X.L; en, zh = l['pop']; k = l['v']['k']
    a = eob((t - l['vs'] - 0.35) / 0.45)
    if a <= 0: return
    if L.P:
        x, y, w = (90, 530, 760) if k == 'tl' else (70, 1010, 830) if k == 'kit' else (70, 352, 830)
    else: x, y, w = (1160, 676, 700) if k in ('tl', 'num') else (1160, 104, 700)
    h = 168
    c.save(); c.translate(x + (1 - a) * -60, y); c.rotate(-0.012)
    fillr(c, 6, 8, w, h, 22, INK, 0.25 * clamp(a)); fillr(c, 0, 0, w, h, 22, GOLD, clamp(a))
    fillr(c, 18, 16, 170, 38, 12, INK, clamp(a)); txt(c, 'FACT 冷知識', 30, 45, 'zh', 25, GOLD, clamp(a))
    fs = fit(c, en, 'en', 40, w - 48); txt(c, en, 24, 100, 'en', fs, INK, clamp(a))
    fz = fit(c, zh, 'zh', 34, w - 48); txt(c, zh, 24, 148, 'zh', fz, TEAL, clamp(a))
    c.restore()


def mum_box(c, X, l, t):
    if not l.get('mum'): return
    L = X.L; zh, en = l['mum']
    a = eob((t - l['vs'] - 0.3) / 0.4)
    if a <= 0: return
    x, y, w = (340, 360, 560) if L.P else (1260, 110, 560)
    h = 190
    c.save(); c.translate(x + w, y); c.scale(clamp(a, 0, 1.2), clamp(a, 0, 1.2)); c.translate(-w, 0)
    fillr(c, 0, 0, w, h, 30, WHITE); poly(c, [(w - 70, h - 4), (w - 20, h - 4), (w - 10, h + 34)], WHITE)
    circ(c, 46, 46, 26, (240, 170, 160)); txt(c, '媽', 46, 58, 'zh', 30, WHITE, 1, 'c')
    txt(c, 'Mum 媽媽', 86, 58, 'zh', 30, GREY)
    fz = fit(c, zh, 'zh', 52, w - 60); txt(c, zh, 30, 124, 'zh', fz, INK)
    txt(c, en, 30, 170, 'en', 30, TEAL)
    c.restore()


def tag_box(c, X, l, t):
    v = l['v']
    if v['k'] != 'kit' or not v.get('tag'): return
    L = X.L; en, zh = v['tag']
    a = ez((t - l['t0'] - 0.25) / 0.35)
    if l.get('pop') and L.P: a = min(a, 1 - ez((t - l['vs'] - 0.2) / 0.3))
    if a <= 0: return
    x, y = (70, 1030) if L.P else (100, 724)
    SC.pill(c, x, y, en, zh, 42 if L.P else 44, INK, GOLD, a)


# ---------------- captions ----------------
def caption_chunks(X, l):
    key = l['i']
    if key in X.chunks: return X.chunks[key]
    c = X.mc; L = X.L; cx, cy, cw, chh = L.cap
    size = 40 if L.P else 48
    words = l['en'].split(); maxw = cw - 40
    chunks, cur, lines_ = [], [], 1
    rows = wrap(c, l['en'], 'en', size, maxw)
    # greedy: up to 2 rows per chunk
    allrows = rows
    for i in range(0, len(allrows), 2): chunks.append(allrows[i:i + 2])
    # chunk start times
    n_words = [len(' '.join(ch).split()) for ch in chunks]
    tw_ = l['words']; same = not l.get('say') and len(tw_) == len(words)
    starts, idx = [], 0
    total_chars = max(len(l['en']), 1); seen = 0
    for ch, nw in zip(chunks, n_words):
        if same and idx < len(tw_): starts.append(tw_[idx]['s'])
        else: starts.append(l['vs'] + (l['ve'] - l['vs']) * seen / total_chars)
        idx += nw; seen += len(' '.join(ch)) + 1
    X.chunks[key] = (chunks, starts, size, same)
    return X.chunks[key]


def captions(c, X, l, t):
    L = X.L; cx, cy, cw, chh = L.cap
    chunks, starts, size, same = caption_chunks(X, l)
    j = max(0, bisect.bisect_right(starts, t) - 1)
    rows = chunks[j]
    zh = l['zh']; zs = 36 if L.P else 44
    zrows = wrap(c, zh, 'zh', zs, cw - 40)
    while len(zrows) > (2 if L.P else 1) and zs > (28 if L.P else 30):
        zs -= 2; zrows = wrap(c, zh, 'zh', zs, cw - 40)
    lh = size * 1.18; zlh = zs * 1.25
    hgt = len(rows) * lh + len(zrows) * zlh + 30
    y0 = cy + (chh - hgt) / 2 if not L.P else cy + 6
    fillr(c, cx, y0, cw, hgt, 24, (0, 0, 0), 0.55); D.LAYER = 'cap'
    yy = y0 + 18 + size * 0.92
    # word highlight
    wi = None
    if same:
        tw_ = l['words']; wi = max(0, bisect.bisect_right([w['s'] for w in tw_], t) - 1) if t >= tw_[0]['s'] else -1
    base = sum(len(' '.join(chunks[k]).split()) for k in range(j))
    for r in rows:
        x = cx + cw / 2 - tw(c, r, 'en', size) / 2
        for w_ in r.split():
            hi = same and base == wi
            txt(c, w_, x, yy, 'en', size, GOLD if hi else WHITE)
            x += tw(c, w_ + ' ', 'en', size); base += 1
        yy += lh
    yy += zlh * 0.1
    for r in zrows:
        txt(c, r, cx + cw / 2, yy + zs * 0.2, 'zh', zs, (200, 236, 236), 1, 'c'); yy += zlh
    D.LAYER = 'ui'


# ---------------- frame ----------------
def frame(c, X, t):
    L = X.L
    col(c, INK); c.paint()
    if L.P:
        # lower panel (no text below y 1420 apart from the caption box above it)
        vgrad(c, 0, 1180, 1080, 740, [(0, (18, 40, 54)), (1, INK)])
    l = art(c, X, t)
    tag_box(c, X, l, t)
    D.LAYER = 'hud'; hud(c, X, l, t); D.LAYER = 'ui'
    pop_box(c, X, l, t)
    mum_box(c, X, l, t)
    captions(c, X, l, t)
    return l


def setup(ep_path, timing_path, fmt):
    ep = PL.load_episode(ep_path)
    timing = json.load(open(timing_path)) if timing_path != 'fake' else PL.fake_timing(ep)
    P = PL.build(ep, timing)
    return Ctx(ep, P, fmt)


def main():
    ep_path, timing_path, fmt, mode = sys.argv[1:5]
    X = setup(ep_path, timing_path, fmt); L = X.L
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, L.W, L.H); c = cairo.Context(surf)
    if mode == 'lint':
        out = []
        for l in X.lines:
            mid = (l['vs'] + l['ve']) / 2
            for t in sorted({round(max(l['vs'] + 1.3, mid), 3), round(l['t1'] - 0.05, 3), round(l['t0'] + 0.35, 3)}):
                if t >= l['t1'] or t < l['t0']: continue
                D.LOG = []; frame(c, X, t); out.append({'t': t, 'line': l['i'], 'strings': D.LOG}); D.LOG = None
        json.dump(out, open(sys.argv[5], 'w'), ensure_ascii=False)
        return
    if mode == 'stills':
        out = sys.argv[5]; os.makedirs(out, exist_ok=True)
        if sys.argv[6] == 'auto':
            ts = [(l['vs'] + l['ve']) / 2 + 0.6 for l in X.lines]
        else: ts = [float(x) for x in sys.argv[6].split(',')]
        scale = float(os.environ.get('STILL_SCALE', '1'))
        log = []
        for i, t in enumerate(ts):
            D.LOG = []
            l = frame(c, X, t)
            log.append({'t': round(t, 2), 'line': l['i'], 'strings': D.LOG}); D.LOG = None
            fn = os.path.join(out, f'{fmt}_{i:03d}.png')
            if scale != 1:
                s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(L.W * scale), int(L.H * scale)); c2 = cairo.Context(s2)
                c2.scale(scale, scale); c2.set_source_surface(surf); c2.paint(); s2.write_to_png(fn)
            else: surf.write_to_png(fn)
        json.dump(log, open(os.path.join(out, f'strings_{fmt}.json'), 'w'), ensure_ascii=False, indent=0)
        return
    k, n, outp = int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
    nf = int(math.ceil(X.total * PL.FPS)); per = int(math.ceil(nf / n))
    f0, f1 = k * per, min(nf, (k + 1) * per)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{L.W}x{L.H}', '-r', str(PL.FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-bf', '2', outp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        frame(c, X, f / PL.FPS); surf.flush()
        p.stdin.write(bytes(surf.get_data()))
        if f % 600 == 0: print('frame', f, '/', f1, flush=True)
    p.stdin.close(); p.wait()
    print('done', f0, f1, flush=True)


if __name__ == '__main__':
    main()
