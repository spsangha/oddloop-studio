# Odd Atlas tornado Shorts (9:16) - same clean 2D information layer as the long video (imports post_long.py),
# plus burned-in word-timed captions, a caption safe band, and an end card that points down to the related video.
# usage: python3 post_short.py a|b RENDER.mp4|FRAMESDIR cues.json VO_DIR music.mp3 OUT.mp4 [STEP]
#   a = Short A (old Short timeline re-voiced slower: label times are given on the OLD timeline and mapped through warp_a.json)
#   b = Short B (portrait cut of the long video's Dixie Alley part; label times come straight from Short B's own voice)
import sys, os, json, math
MODE = sys.argv[1]; sys.argv = [sys.argv[0]] + sys.argv[2:]
os.environ['NO_BUILD'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import post_long as P
from post_long import *          # helpers: tag, panel, title, bignum, counter, pie, bars, clock, add, line, w, t0, t1, nxt, colours, F, XB, SB ...
from PIL import Image, ImageDraw

W, H = P.W, P.H
assert (W, H) == (1080, 1920), (W, H)
P.BAND_TOP = 1330                # labels stay above the burned caption band
CAP_Y = 1372                     # caption glyph top (captions span about 1372..1470)
END_T = t0("There's a full video")
TOP = lambda y=250: ('c', W / 2, y)

def fit(make, maxw=W - 90):
    """shrink a sprite factory until it fits the portrait width"""
    for k in range(12):
        sp = make(1 - 0.07 * k)
        if sp.width - 72 <= maxw: return sp
    return sp
def ptitle(text, sub=None, accent=RED, s=1.0):
    sp = fit(lambda k: panel([(text, XB, int(58 * s * k), INK)] + ([(sub, SB, int(34 * s * k), GREY)] if sub else []), accent=accent)); P.CHIPS.add(id(sp)); return sp
def _ptitle_old(text, sub=None, accent=RED, s=1.0):
    return fit(lambda k: panel([(text, XB, int(58 * s * k), INK)] + ([(sub, SB, int(34 * s * k), GREY)] if sub else []), accent=accent))
def ptag(text, col=NAVY, fg=WHITE, size=44):
    return fit(lambda k: tag(text, col, fg, int(size * k)))

def end_card():
    im = panel([('FULL VIDEO', XB, 76, INK), ('Tap the link below to watch it', SB, 40, GREY)], accent=RED)
    out = Image.new('RGBA', (im.width, im.height + 230), (0, 0, 0, 0)); out.alpha_composite(im, (0, 0))
    d = ImageDraw.Draw(out); cx = 150; y0 = im.height + 10
    d.rounded_rectangle([cx - 14, y0, cx + 14, y0 + 150], radius=10, fill=WHITE)
    d.polygon([(cx - 56, y0 + 130), (cx + 56, y0 + 130), (cx, y0 + 215)], fill=WHITE)
    return out

# ---------------------------------------------------------------- Short A schedule (old timeline -> new)
def build_a():
    WP = json.load(open(os.environ.get('WARP', os.path.join(HERE, 'warp_a.json'))))['warp']
    def nt(x):   # old time -> new time (first output frame whose source time reaches x)
        lo, hi = 0, len(WP)
        while lo < hi:
            m = (lo + hi) // 2
            if WP[m] < x - 1e-6: lo = m + 1
            else: hi = m
        return lo / FPS
    def A(a, b, spr, where, **k): add(nt(a), nt(b) if b < 115.9 else END_T, spr, where, **k)
    def L(a, b, names, col, **k): line(nt(a), nt(b), names, col, **k)
    a = w('Every year', '1,200')
    add(a - 0.2, nt(6.9), counter(a, 1200, 'TORNADOES A YEAR', RED, 'in the United States', start=1200), TOP(300))
    A(0.0, 6.9, ptag('UNITED STATES', RED), 'us', dy=-70)
    a = w("That's about 3", '3'); add(a - 0.1, nt(6.9), pie(a, '3 OF 4', ("OF EARTH'S REPORTED", 'tornadoes happen in the U.S.')), TOP(1120))
    A(6.96, 9.1, ptitle('WHY THE U.S.?', 'one country gets almost all of them'), TOP())
    a = w("That's more than 3", '3'); add(a - 0.1, nt(11.0), per_day(a), TOP(300))
    A(11.0, 13.47, ptitle("IT ISN'T LUCK", None, NAVY), TOP())
    A(12.08, 13.47, ptitle("IT'S THE SHAPE OF THE LAND", None, GREEN), TOP(430))
    Tw = lambda wd, n=0: w('And it isn', wd, n)
    add(nt(13.48), nt(21.2), checklist('A BIG TORNADO NEEDS', [('WARM, WET AIR NEAR THE GROUND', ORANGE, Tw('warm')), ('DRY AIR ABOVE IT', TAN, Tw('dry')),
                                                         ('WINDS THAT CHANGE WITH HEIGHT', BLUE, Tw('winds'))]), TOP(330))
    A(21.23, 29.96, ptitle('1. WARM, WET AIR', None, ORANGE), TOP())
    A(23.25, 29.96, ptag('GULF OF MEXICO', BLUE), 'gulf', dy=40)
    A(25.21, 29.96, ptag('A HUGE, WARM SEA', ORANGE, size=38), 'gulf', dy=150)
    A(26.82, 29.96, ptag('DAMP AIR FLOWS NORTH', ORANGE, size=38), 'low', dy=-90)
    A(28.43, 29.96, ptag('LIKE STEAM OFF A HOT BATH', WHITE, INK, size=36), 'steam', dy=-120)
    A(29.97, 37.77, ptitle('2. DRY AIR', None, TAN), TOP())
    A(31.56, 35.0, ptag('ROCKY MOUNTAINS', (110, 85, 60)), 'rockies', dy=-40, dx=-60)
    L(33.19, 37.77, [f'rk{i}' for i in range(9)], WHITE, wd=10, grow=0.9)
    A(33.19, 37.77, ptitle('ABOUT 3,000 MILES LONG', None, RED), TOP(430))
    L(35.0, 37.77, [f'rt{i}' for i in range(13)], GOLD, wd=8, dash=True, grow=1.4)
    A(35.0, 37.77, ptag('NEW YORK', NAVY, size=34), 'ny', dy=-70)
    A(35.6, 37.77, ptag('LOS ANGELES', NAVY, size=34), 'la', dy=80)
    A(36.2, 37.77, ptitle('LONGER THAN THE DRIVE', 'from New York to Los Angeles', GOLD), TOP(610))
    A(37.78, 43.58, ptag('PACIFIC AIR', BLUE), 'pac', dy=-90, dx=60)
    A(39.68, 43.58, ptag('DROPS ITS RAIN', BLUE, size=38), 'rain', dy=110)
    A(41.7, 43.58, ptag('DRY AIR, HIGH UP', TAN, size=38), 'dry', dy=-80)
    A(42.35, 43.58, ptag('DAMP AIR, LOW DOWN', ORANGE, size=38), 'low', dy=60)
    A(43.59, 49.48, ptitle('3. THE WIND', None, BLUE), TOP())
    A(45.93, 49.48, ptag('JET STREAM', BLUE), 'jet', dy=-80)
    A(46.88, 49.48, ptag('A RIVER OF FAST WIND', NAVY, size=36), 'jet', dy=20)
    A(49.49, 55.55, ptag('HIGH UP: FAST, FROM THE WEST', BLUE, size=36), 'd_high', dy=-110)
    A(50.40, 55.55, ptag('LOW DOWN: GENTLE, FROM THE SOUTH', ORANGE, size=34), 'd_low', dy=90)
    A(52.25, 55.55, ptitle('THE AIR ROLLS', None, NAVY), TOP())
    A(53.71, 55.55, ptitle('THE ROLL BECOMES THE SPIN', None, RED), TOP(420))
    A(55.56, 64.62, ptag('GREAT PLAINS', GREEN), 'plains', dy=-120)
    L(55.56, 64.62, [f'pl{i}' for i in range(9)], GOLD, wd=7, dash=True, closed=True, grow=1.2, fill=(236, 176, 40, 40))
    L(58.4, 61.0, ['ew0', 'ew1'], RED, wd=9, dash=True, grow=0.6)
    A(58.9, 61.0, ptag('NO EAST-WEST MOUNTAINS', RED, size=38), 'ew0', dx=260, dy=90)
    A(60.98, 64.62, ptitle('THE AIRS COLLIDE', 'again and again, every spring', RED), TOP())
    A(64.63, 67.6, ptitle('THE TWIST', 'count tornadoes per patch of land', PURPLE), TOP())
    A(66.2, 69.08, ptag('ENGLAND', RED), 'eng', dy=-110)
    A(67.64, 69.08, ptitle('ENGLAND BEATS AMERICA', None, PURPLE), TOP(430))
    add(nt(69.09), nt(76.97), bars('TORNADOES A YEAR', [('ENGLAND', 2.2, RED, nt(69.6), '2.2'), ('U.S.', 1.3, NAVY, nt(74.92), '1.3')], 2.2,
                                   sub='per 10,000 sq km (a square about 60 miles wide)', w=820), TOP(330))
    A(72.97, 76.97, ptag('ABOUT 60 MILES WIDE', NAVY, size=36), 'sq1', dy=70, dx=-90)
    L(72.97, 76.97, ['sq0', 'sq1', 'sq2', 'sq3'], WHITE, wd=8, closed=True, grow=0.9)
    A(76.98, 84.11, ptitle('ENGLAND: SMALL, WEAK, SHORT', 'most are over in minutes', NAVY), TOP())
    A(82.46, 84.11, ptitle('AMERICA MAKES THE GIANTS', None, RED), TOP(430))
    A(84.12, 93.77, ptitle('WHY NOT THE REST OF EUROPE?', None, NAVY), TOP())
    A(86.82, 93.77, ptag('THE ALPS', (110, 85, 60)), 'alps', dy=-40)
    L(87.52, 93.77, ['alps0', 'alps1'], WHITE, wd=10, grow=0.6)
    A(87.52, 88.6, ptag('RUN EAST-WEST', NAVY, size=36), 'alps1', dy=80, dx=40)
    A(88.55, 93.77, ptag('WARM MEDITERRANEAN', ORANGE, size=36), 'med', dy=70)
    A(90.63, 93.77, ptag('COLD NORTHERN AIR', BLUE, size=36), 'north', dy=-150)
    A(92.06, 93.77, ptitle('THEY RARELY MEET', None, RED), TOP(430))
    A(93.78, 99.2, ptitle('1948', 'the first time anyone read the recipe', NAVY), TOP())
    A(96.68, 99.2, ptag('AIR FORCE BASE, OKLAHOMA', NAVY, size=36), 'm_base', dy=120)
    A(99.28, 104.0, ptitle('5 DAYS LATER', 'the same pattern in the sky', BLUE), TOP(195))   # desk chips sit higher: clear of the map's OKLAHOMA label
    A(104.06, 107.34, ptitle('IT HIT AGAIN', None, RED), TOP(195))
    A(104.84, 107.34, ptitle('FIRST OFFICIAL TORNADO FORECAST', None, GREEN), TOP(430))
    P.KEEP.append((nt(101.5), nt(107.35), ['m_sq0', 'm_sq1', 'm_sq2', 'm_sq3']))   # the forecast sheet: no label or caption on it
    A(107.35, 116, ptag('WARM SEA', ORANGE, size=38), 'r_gulf', dy=40)
    A(108.55, 116, ptag('DRY MOUNTAINS', TAN, size=38), 'r_rock', dy=40)
    A(109.45, 116, ptag('FAST WINDS', BLUE, size=38), 'r_jet', dy=-150)
    A(110.27, 116, ptag('FLAT LAND', GREEN, size=38), 'r_plain', dy=250)
    A(112.22, 116, ptitle('TORNADO ALLEY', None, RED, 1.3), TOP())
    A(113.62, 116, ptitle('SEEN ONE WHERE YOU LIVE?', 'tell me in the comments', TEAL), TOP(1010))

# ---------------------------------------------------------------- Short B schedule (its own voice)
def build_b():
    nx = P.nxt
    add(t0('Tornado Alley is moving'), nx('Tornado Alley is moving'), ptitle('TORNADO ALLEY IS MOVING', None, PURPLE), TOP())
    add(w("For years", 'great'), nx('For years'), ptag('GREAT PLAINS', GREEN), 'gplains')
    # every state name sits beside its own dot with a short leader (never stacked away from the map)
    for nm, tx, sd, ddx, ddy in (('tx', 'TEXAS', 'd', -60, 10), ('ok', 'OKLAHOMA', 'r', 20, 30)):
        a = w('For years', tx.lower()); add(a, nx('For years'), state_dot(NAVY), nm)
        P.side_tag(a, nx('For years'), ptag(tx, NAVY, size=40), nm, sd, dx=ddx, dy=ddy)
    add(w('But in 2018', '2018'), nx('But in 2018'), ptitle('2018 STUDY', 'almost 40 years of U.S. tornado records', NAVY), TOP())
    add(t0('Tornadoes fell in parts'), nx('And they rose'), fit(lambda k: dixie_legend()), TOP(300))
    for nm, tx, sd, ddx, ddy in (('tx', 'TEXAS', 'd', -60, 10), ('ok', 'OKLAHOMA', 'u', 110, -30), ('co', 'COLORADO', 'u', -80, -50)):
        a = w('Tornadoes fell in parts', tx.lower()); add(a, t0('And they rose'), state_dot((60, 110, 230)), nm)
        P.side_tag(a, t0('And they rose'), ptag('\u2193 ' + tx, (60, 110, 230), size=40), nm, sd, dx=ddx, dy=ddy)
    for nm, tx, sd, ddx, ddy in (('ms', 'MISSISSIPPI', 'd', -140, 20), ('al', 'ALABAMA', 'd', 140, 100), ('ar', 'ARKANSAS', 'u', -130, -40), ('tn', 'TENNESSEE', 'u', 130, -40)):
        a = w('And they rose', tx.lower()); add(a, nx('And they rose'), state_dot((225, 50, 40)), nm)
        P.side_tag(a, nx('And they rose'), ptag('\u2191 ' + tx, (225, 50, 40), size=40), nm, sd, dx=ddx, dy=ddy)
    add(w('This southern hot spot', 'dixie'), nx('This southern hot spot'), ptitle('DIXIE ALLEY', 'the southern hot spot', RED, 1.2), TOP())
    add(w('This southern hot spot', 'dixie'), nx('This southern hot spot'), ptag('DIXIE ALLEY', RED, size=44), 'dixie')
    add(w('The Plains are still', 'plains'), nx('The Plains are still'), ptag('PLAINS: STILL NO. 1', GREEN, size=38), 'gplains', dx=-80, dy=-50)   # over the Plains, clear of the Mid-South
    a = w('The Plains are still', 'southeast'); add(a, nx('The Plains are still'), state_dot((225, 50, 40)), 'se2011')
    P.side_tag(a, nx('The Plains are still'), ptag('SOUTHEAST: CLOSING THE GAP', RED, size=30), 'se2011', 'd', dx=100)
    add(t0('And tornadoes there are harder'), nx('They often come at night'), ptitle('HARDER TO SEE', None, NAVY), TOP())
    for k, (wd, tx) in enumerate((('night', 'AT NIGHT'), ('fast', 'FAST-MOVING STORMS'), ('rain', 'HIDDEN BY RAIN, HILLS, TREES'))):
        add(w('They often come at night', wd), nx('They often come at night'), ptag(tx, NAVY, size=40), TOP(450 + k * 115))
    a, b = w('On April 27, 2011', 'had') - 0.5, t1("That's almost nine every hour")
    add(t0('On April 27, 2011'), nx("It's the biggest tornado"), outbreak(a, b, hide0=True), TOP(320))   # the date shows with the voice; the count only appears once it starts (never a held 0)
    add(w("That's almost nine every hour", 'nine'), nx("That's almost nine every hour"), ptag('ALMOST 9 EVERY HOUR, ALL DAY', RED, size=40), TOP(660))
    add(t0("It's the biggest tornado"), nx("It's the biggest tornado"), ptitle('BIGGEST OUTBREAK ON RECORD', '209 tornadoes in one day', RED), TOP(680))

(build_a if MODE == 'a' else build_b)()
for e in P.E: e['chip'] = e.get('chip') or id(e['spr']) in P.CHIPS   # (ids are still valid here)
P.one_chip_at_a_time(move=True)   # one headline chip at a time: a follow-up chip replaces the one before, in its slot
add(END_T, DUR + 1, end_card(), ('c', W / 2, 1000))

# panels were drawn for a 1920-wide frame: on a phone screen make the fixed-position ones 1.3x bigger (never wider than the frame)
def _scaled(sp):
    k = min(1.3, (W - 20) / sp.width)
    return sp if k <= 1.01 else sp.resize((int(sp.width * k), int(sp.height * k)), Image.LANCZOS)
for e in P.E:
    if isinstance(e['where'], tuple) and e['t0'] < END_T - 0.01:
        s0 = e['spr']
        e['spr'] = (lambda f: (lambda t: _scaled(f(t))))(s0) if callable(s0) else _scaled(s0)

# ---------------------------------------------------------------- captions (2-4 words, word-highlighted, from the voice timings)
def groups():
    out = []; cur = []
    for i, x in enumerate(WD):
        cur.append(x)
        gap = WD[i + 1]['t0'] - x['t1'] if i + 1 < len(WD) else 9
        txt = ' '.join(y['w'] for y in cur)
        nxt_ = (txt + ' ' + WD[i + 1]['w']) if i + 1 < len(WD) else txt
        if gap > 0.22 or len(cur) >= 4 or len(nxt_) > 20 or x['w'][-1] in '.?!,':
            out.append((cur[0]['t0'], cur[-1]['t1'], [(y['w'], y['t0']) for y in cur])); cur = []
    return out
CAP = groups()
# the 1948 map shot opens with the baked TEXAS label right under the caption band: lift those two caption lines clear of it
CAP_LIFT = ([c[0] for c in CAP if MODE == 'a' and 127.6 <= c[0] < 130.3 and c[2][0][0].lower().strip('.,') in ('people', 'this')], 95)
print('caption lift', CAP_LIFT, flush=True)
def cap_at(t):
    for i, c in enumerate(CAP):
        end = CAP[i + 1][0] if i + 1 < len(CAP) else c[1] + 0.6
        if c[0] - 0.05 <= t < min(end, c[1] + 0.6): return c
def draw_caption(base, t):
    g = cap_at(t)
    if not g or t >= END_T - 0.05: return      # the end card says the end line on screen
    words = g[2]; sz = 78
    while True:
        f = F(XB, sz); sp = f.getlength(' '); tot = sum(f.getlength(x) for x, _ in words) + sp * (len(words) - 1)
        if tot < 960 or sz < 48: break
        sz -= 4
    d = ImageDraw.Draw(base); x = (W - tot) / 2
    cy = CAP_Y - (CAP_LIFT[1] if any(abs(g[0] - t0) < 0.02 for t0 in CAP_LIFT[0]) else 0)
    for wd, ta in words:
        d.text((x, cy), wd, font=f, fill=(255, 214, 60) if t >= ta else WHITE, stroke_width=8, stroke_fill=(10, 14, 30)); x += f.getlength(wd) + sp

_df = P.draw_frame
def draw_frame(base, fi):
    _df(base, fi); draw_caption(base, fi / FPS)
P.draw_frame = draw_frame

def caption_gate():
    """no label may come within 12 px of the caption text (checked every 3rd frame)"""
    bad = []
    for fi in range(0, NF, 3):
        t = fi / FPS; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); draw_caption(im, t); cb = im.getbbox()
        if not cb: continue
        for k in P.KEEP:
            kb = P.keep_box(k, fi) if k[0] <= t < k[1] else None
            if kb and cb[0] < kb[2] + 12 and kb[0] - 12 < cb[2] and cb[1] < kb[3] + 12 and kb[1] - 12 < cb[3]: bad.append((round(t, 2), 'paper'))
        for e, sp, px, py, al, b in P.placed(fi):
            if px + b[0] < cb[2] + 12 and px + b[2] > cb[0] - 12 and py + b[1] < cb[3] + 12 and py + b[3] > cb[1] - 12: bad.append((round(t, 2), e['t0']))
    return bad

if __name__ == '__main__':
    if os.environ.get('PREVIEW'):
        pd = os.environ['PREVIEW']; os.makedirs('prev', exist_ok=True)
        for fn in sorted(os.listdir(pd)):
            fi = int(fn[2:7]); im = Image.open(os.path.join(pd, fn)).convert('RGBA').resize((W, H), Image.BICUBIC)
            draw_frame(im, fi); im.convert('RGB').resize((540, 960)).save(f'prev/{fn[:-4]}.jpg', quality=85)
        sys.exit(0)
    bad = P.overlap_gate(); cb = caption_gate(); cl = [e['t0'] for e in P.E if e.get('_clamped')]; ko = P.keepout_gate(); st = P.chip_stack_gate()
    open('gate.txt', 'w').write(f'labels {len(P.E)}  overlaps {len(bad)}  caption clashes {len(cb)}  on-paper {len(ko)}  stacked-chips {len(st)}  clamped-above-band {len(cl)}\n'
                                + '\n'.join(map(str, bad[:200])) + '\ncaption: ' + str(cb[:100]) + '\non-paper: ' + str(ko[:100]) + '\nstacked: ' + str(st) + '\nclamped: ' + str(cl) + '\n')
    print(open('gate.txt').read()[:2000], flush=True)
    if os.environ.get('GATE_ONLY'): sys.exit(0)
    P.encode(0, NF, 'ov.mp4'); P.audio_and_mux('ov.mp4', OUT)
