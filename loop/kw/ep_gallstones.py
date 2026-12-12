"""Kinda Wild Films NEW8 - doctors pulled 836 stones out of one man's gallbladder.  kwkit + kwprops.gallstones (pour into the
kidney dish) + kwprops.gallbladder (2x teaching model: stones escape into the bile duct and jam it, a stent slides in, the
gallbladder is lifted out) + kwbody organ 'gallbladder' (x-ray: green pear under the liver packed with stones).
Case: The New Indian Express, 5 Dec 2026, "Doctors extract 836 gallstones from 55-yr-old man in Karimnagar"
https://www.newindianexpress.com/states/telangana/2026/Dec/05/doctors-extract-836-gallstones-from-55-yr-old-man-in-karimnagar
Sakshi (Telugu) https://www.sakshi.com/telugu-news/telangana/karimnagar-836-gallstones-rare-surgery-telangana-incident-2979351
Facts: kindawild/new8_gallstones/facts.md.  Script: kindawild/new8_gallstones/script.txt (final v2; words are locked).
Cast (HG cast 12 Dec): patient = 'Sam' role of the brief, South Asian look about 55 -> HumGen starting human Middle Eastern
'Cole' at age 55 (slot m_old_southasian, runpod/hg_new8_slot.py); doctor = Howard (HG Jack, Lab Tech).
No blood, no open wound: the 'small cuts' line is a label on the hospital shot; the gallbladder leaves the model whole.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_gallstones', injury="836 stones",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_gallstones.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.25)
sam = ep.person('Sam', 'civilian', 'new8-sam', gender='m', age='old', race='southasian', hair='short02', tee='skyblue')
doc = ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True)
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=at, pos=(0.5, y), dur=max(0.4, dur), **(k or YL))
I = KW.fx.item
st = lambda face='neutral', **k: KW.pose('stand', at='studio.centre', face=face, **k)
desk = lambda face='neutral', **k: KW.pose('sit', at='desk', face=face, **k)
bed = lambda face='neutral', **k: KW.pose('sit', at='bed_sit', face=face, **k)
DOC = lambda **k: KW.pose('stand', at='bedside_r', left='clipboard', face=k.pop('face', 'focus'), look=sam, **k)
# ---- studio bench: the kidney dish (stones pour in) and the 2x gallbladder model --------------------------------------
TZ = 0.9; DX = 62.86; MX = 63.22
def bench(): return I('bench', (63.0, 0.0, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def dish(): return I('kidney_dish', (DX, 0.0, TZ), rz=0)
def stones(d, keys=(), **k0): return I('gallstones', (0, 0, 0), on=d, point='gauze', keys=[(0.0, {'pour': 1.0, **k0})] + list(keys))
def gb(keys=(), **k0):
    k = {'escape': 0.0, 'block': 0.0, 'bile': 1.0, 'flow': 0.0, 'stent': 0.0, 'lift': 0.0, 'glow': 0.0}; k.update(k0)
    return I('gallbladder', (MX, 0.0, TZ), keys=[(0.0, k)] + list(keys))
def flow(t0, t1, v0=0.0, rate=0.45): return [(t0, {'flow': v0}), (t1, {'flow': v0 + rate * (t1 - t0)})]
def C(pos, look, lens): return (tuple(pos), tuple(look), float(lens))
GBW = (MX - 0.044, -0.04, TZ + 0.186)          # gallbladder centre (model 2x)
PLG = (MX + 0.058, -0.026, TZ + 0.160)         # the plug in the common bile duct
DK0 = C((DX + 0.03, -0.30, TZ + 0.24), (DX, 0.0, TZ + 0.035), 50); DK1 = C((DX + 0.02, -0.27, TZ + 0.21), (DX, 0.0, TZ + 0.03), 50)
DKC = C((DX + 0.05, -0.17, TZ + 0.13), (DX, 0.0, TZ + 0.02), 60)
MW0 = C((MX - 0.02, -0.66, TZ + 0.27), (MX, 0.0, TZ + 0.19), 50); MW1 = C((MX - 0.01, -0.60, TZ + 0.26), (MX, 0.0, TZ + 0.19), 50)
GB0 = C((GBW[0] - 0.03, -0.36, GBW[2] + 0.05), GBW, 60); GB1 = C((GBW[0] - 0.02, -0.30, GBW[2] + 0.04), GBW, 60)
DC0 = C((PLG[0] + 0.04, -0.32, PLG[2] + 0.04), PLG, 60); DC1 = C((PLG[0] + 0.03, -0.27, PLG[2] + 0.03), PLG, 60)
NKW = (MX + 0.0, -0.035, TZ + 0.215)
ES0 = C((NKW[0] - 0.02, -0.40, NKW[2] + 0.04), (MX + 0.02, -0.03, TZ + 0.19), 55); ES1 = C((NKW[0] - 0.0, -0.36, NKW[2] + 0.03), (MX + 0.03, -0.03, TZ + 0.18), 55)
def mshot(t, name, fx, c0, c1, dur=2.2, fs=16.0):
    ep.shot(t, name, set='studio', fx=[bench(), dish()] + fx, cam=KW.cam.path([(0.0, *c0), (dur, *c1)], fstop=fs))
def dshot(t, name, fx, c0, c1, keys, dur=2.2, fs=18.0, k0=None):
    d = dish(); ep.shot(t, name, set='studio', fx=[bench(), d, stones(d, keys, **(k0 or {}))] + fx, cam=KW.cam.path([(0.0, *c0), (dur, *c1)], fstop=fs))
ep.sound(0.0, 'thud', 1.0); ep.sound(0.05, 'tick', 0.9)
# ---- shot starts (s), from ep_gallstones.vo.json word times: 19 shots, each <= 2.2 s ------------------------------------------
T = dict(xray_hook=0.95, face_man=2.20, xray_organ=4.35, desk_days=6.50, belly_hard=8.60, xray_gb=10.30, model_packed=11.95,
         model_escape=14.00, model_bile=15.90, model_jam=17.20, desk_digest=19.35, hos_doc=21.20, model_stent=22.35, hos_cuts=24.55,
         model_lift=26.70, hos_surgery=28.60, dish_count=30.75, loop_dish=32.95)
def nx(name):     # start of the shot after `name`
    ks = list(T); i = ks.index(name); return T[ks[i + 1]] if i + 1 < len(ks) else ep.duration
def w(i, word): return W(i, word)
XR = dict(set='xray', xray=sam, organs=['liver', 'gallbladder', 'intestines'])
P0 = 0.25                                       # the dish already holds a quarter at frame 0 (the loop shot ends there)
# ---- 1 HOOK: stones pouring into the dish, counter to 836 -> x-ray: the gallbladder glows -> his face ------------------
dshot(0.0, 'dish_hook', [KW.fx.counter(0, 836, '', at=0.0, dur=0.85, pos=(0.5, 0.80), color='red')], DK0, DK1,
      [(0.0, {'pour': P0}), (T['xray_hook'], {'pour': 0.62})], dur=T['xray_hook'], k0={'pour': P0})
t = T['xray_hook']; ep.shot(t, 'xray_hook', **XR, cast={sam: st('pain')},
        fx=[KW.fx.glow(sam, 'gallbladder', at=0.1, dur=0.9, color='yellow'), lab('836 STONES', 0.0, nx('xray_hook') - t - 0.15, color='red')],
        cam=KW.cam.xray(sam, 'gallbladder', view='34', push=0.5, orbit=25, dist=0.62))
t = T['face_man']; ep.shot(t, 'face_man', set='hospital', cast={sam: bed('pain', act=KW.act.wince(at=0.15))}, fx=[lab('ONE MAN', 0.15, w(0, 'body.') - t + 0.4)],
        cam=KW.cam.face(sam, side=-15, push=0.12))
# ---- 2: every one hiding inside one small organ ----------------------------------------------------------------------------
t = T['xray_organ']; ep.shot(t, 'xray_organ', **XR, cast={sam: st('worry')},
        fx=[KW.fx.glow(sam, 'gallbladder', at=0.3, dur=1.6, color='yellow'), lab('HIDING', w(1, 'hiding') - t, w(1, 'small') - w(1, 'hiding') - 0.1),
            lab('ONE SMALL ORGAN', w(1, 'small') - t, nx('xray_organ') - w(1, 'small') - 0.1)],
        cam=KW.cam.xray(sam, 'gallbladder', view='front', push=0.2, dist=0.45))
# ---- 3: for days, his belly hurt, rock hard ----------------------------------------------------------------------------------
t = T['desk_days']; ep.shot(t, 'desk_days', set='room', cast={sam: desk('pain', right='clutch_belly')}, fx=[lab('FOR DAYS', w(2, 'For') - t, nx('desk_days') - w(2, 'For') - 0.1)],
        cam=KW.cam.medium(sam, side=15, push=0.08))
t = T['belly_hard']; ep.shot(t, 'belly_hard', set='room', cast={sam: desk('pain', right='clutch_belly', left='clutch_belly')},
        fx=[lab('ROCK HARD', w(2, 'rock') - t, nx('belly_hard') - w(2, 'rock') - 0.1, color='red')], cam=KW.cam.part(sam, 'belly', dist=0.42, side=-12, push=0.1))
# ---- 4: scans -> his gallbladder, packed full of stones -----------------------------------------------------------------------
t = T['xray_gb']; ep.shot(t, 'xray_gb', **XR, cast={sam: st('worry')},
        fx=[KW.fx.glow(sam, 'gallbladder', at=w(3, 'gallbladder') - t, dur=0.7, color='yellow'), lab('SCANS', 0.1, w(3, 'gallbladder') - t - 0.2),
            lab('GALLBLADDER', w(3, 'gallbladder') - t, nx('xray_gb') - w(3, 'gallbladder') - 0.1)],
        cam=KW.cam.xray(sam, 'gallbladder', view='34', push=0.25, dist=0.38))
t = T['model_packed']; mshot(t, 'model_packed', [gb([(0.0, {'glow': 0.6})], bile=0.0), lab('PACKED', 0.05, nx('model_packed') - t - 0.2, color='red')],
      GB1, C((GBW[0] - 0.01, -0.24, GBW[2] + 0.03), GBW, 60), dur=nx('model_packed') - t, fs=20.0)
# ---- 5: some escaped into the bile tube and jammed it shut ----------------------------------------------------------------
t = T['model_escape']; d = nx('model_escape') - t
mshot(t, 'model_escape', [gb([(0.2, {'escape': 0.0}), (d, {'escape': 0.6})] + flow(0.0, d)), lab('ESCAPED', w(4, 'escaped') - t, w(4, 'tube') - w(4, 'escaped') - 0.1, color='red'),
                          lab('THE TUBE', w(4, 'tube') - t, nx('model_escape') - w(4, 'tube') - 0.1)], ES0, ES1, dur=d)
t = T['model_bile']; d = nx('model_bile') - t
mshot(t, 'model_bile', [gb([(0.0, {'escape': 0.6}), (d, {'escape': 0.85})] + flow(0.0, d, 0.9)), lab('BILE', w(4, 'bile') - t, d - (w(4, 'bile') - t) - 0.1)], MW0, MW1, dur=d)
t = T['model_jam']; d = nx('model_jam') - t
mshot(t, 'model_jam', [gb([(0.0, {'escape': 0.85}), (0.3, {'escape': 1.0, 'block': 0.0}), (0.45, {'block': 1.0})] + flow(0.0, d, 1.5)),
                       lab('JAMMED', w(4, 'jammed') - t, w(5, 'No') - w(4, 'jammed') - 0.2, color='red'), lab('NO BILE', w(5, 'No') - t, d - (w(5, 'No') - t) - 0.1, color='red')],
      DC0, DC1, dur=d, fs=20.0)
# ---- 6: no bile -> can't digest food ------------------------------------------------------------------------------------
t = T['desk_digest']; ep.shot(t, 'desk_digest', set='room', cast={sam: desk('worry', right='clutch_belly')},
        fx=[lab("CAN'T DIGEST", w(5, 'digest') - t - 0.1, nx('desk_digest') - w(5, 'digest') - 0.05, color='red')], cam=KW.cam.face(sam, side=18, push=0.1))
# ---- 7: doctors slid a tiny tube inside to force it open (stent) -----------------------------------------------------------
t = T['hos_doc']; ep.shot(t, 'hos_doc', set='hospital', cast={sam: bed('worry', look=doc), doc: DOC()}, fx=[lab('DOCTORS', 0.1, nx('hos_doc') - t - 0.2)],
        cam=KW.cam.medium(doc, side=-15, push=0.06))
t = T['model_stent']; d = nx('model_stent') - t; t_op = w(6, 'open.')
mshot(t, 'model_stent', [gb([(0.0, {'stent': 0.0}), (t_op - t, {'stent': 1.0})] + flow(0.0, d, 2.0, 0.55), escape=1.0, block=1.0),
                         lab('TINY TUBE', w(6, 'tiny') - t, t_op - w(6, 'tiny') - 0.15), lab('OPEN', t_op - t, d - (t_op - t) - 0.05, color='green')],
      C((PLG[0] + 0.03, -0.36, PLG[2] - 0.0), (PLG[0], 0, PLG[2] - 0.02), 55), DC1, dur=d, fs=20.0)
# ---- 8: small cuts, the whole gallbladder out, nearly three hours ---------------------------------------------------------
t = T['hos_cuts']; ep.shot(t, 'hos_cuts', set='hospital', cast={sam: bed('calm', look=doc), doc: DOC()},
        fx=[lab('SMALL CUTS', w(7, 'small') - t, nx('hos_cuts') - w(7, 'small') - 0.1)], cam=KW.cam.two_shot(sam, doc, side=-12, push=0.06))
t = T['model_lift']; d = nx('model_lift') - t
mshot(t, 'model_lift', [gb([(0.15, {'lift': 0.0}), (min(1.6, d), {'lift': 1.0})] + flow(0.0, d, 3.0, 0.6), escape=1.0, block=1.0, stent=1.0),
                        lab('WHOLE GALLBLADDER', w(7, 'whole') - t, d - (w(7, 'whole') - t) - 0.1)], MW1, C((MX - 0.04, -0.70, TZ + 0.32), (MX - 0.03, 0.0, TZ + 0.23), 50), dur=d)
t = T['hos_surgery']; ep.shot(t, 'hos_surgery', set='hospital', cast={sam: bed('calm', look=doc), doc: DOC(face='calm')},
        fx=[lab('SURGERY', 0.15, w(7, 'three') - t - 0.25), KW.fx.counter(0, 3, ' HOURS', at=w(7, 'three') - t, dur=0.5, pos=(0.5, 0.80))], cam=KW.cam.medium(sam, side=20, push=0.08))
# ---- 9: they counted the stones one by one... -> loop to the dish --------------------------------------------------------
t = T['dish_count']; d = nx('dish_count') - t
dshot(t, 'dish_count', [KW.fx.counter(1, 836, '', at=w(8, 'counted') - t, dur=d - (w(8, 'counted') - t) - 0.1, pos=(0.5, 0.80), color='red')], DKC,
      C((DX + 0.04, -0.15, TZ + 0.11), (DX, 0.0, TZ + 0.02), 60), [(0.0, {'pour': 1.0})], dur=d)
t = T['loop_dish']; D_lp = ep.duration - t; d_ = dish()
ep.shot(t, 'loop_dish', set='studio', fx=[bench(), d_, stones(d_, [(0.0, {'pour': 0.0}), (D_lp, {'pour': P0})], pour=0.0), lab('ONE BY ONE', w(8, 'one') - t, max(0.3, D_lp - (w(8, 'one') - t) - 0.4))],
        cam=KW.cam.loop())
ep.cap_loop = 0.25
def _fd(c):
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # every label just in front of the focus plane (lead 4 Dec label rule; 6 Dec ferrite fix)
    import bpy; c = bpy.context.scene.camera
    if c is None: return None
    for o in bpy.data.objects:
        q = o
        while q is not None and not q.name.startswith('KW Label'): q = q.parent
        if q is not None and o.visible_shadow: o.visible_shadow = False
    d = _fd(c); return d - min(0.03, 0.04 * d)
ep.label_dk = _ldk
ep.waive = {"HOOK frame-0 shot shows a person": "no person in frame 0: stones pouring into the dish (lead 30 Nov ALL TYPES rule)",
            "script has 106 words": "script.txt is the owner's final v2 script (changing words is a STOP rule)",
            "script has 9 sentences": "script.txt is the owner's final v2 script (9 lines, locked)"}
ep.run()
