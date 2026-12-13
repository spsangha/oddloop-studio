"""Kinda Wild Films NEW9 - surgeons left a 16 cm clamp inside a 70-year-old woman's belly (Volos, Greece).
kwkit + kwprops.clamp (16 cm Kelly haemostat: open / glow / gone) + kwprops.tray('clinic') + kwprops.pen (size compare)
+ kwbody organ 'clamp' (x-ray: steel clamp lying in the lower belly, in front of the gut).
Case (news 9-13 Dec 2026): MEGA TV 10 Dec https://www.megatv.com/2026/12/10/volos-mou-eipan-oti-vrethike-kseno-soma-den-mou-eksigisan-tipota-peripeteia-gia-70xroni-meta-apo-xeirourgeio/
EfSyn 10 Dec https://www.efsyn.gr/ellada/1527365/volos-xehasan-heiroyrgiki-lavida-16-ekatoston-stin-koilia-70hronis-ekana-dyo-heiroyrgeia-mesa-se-enan-mina/
CNN Greece 11 Dec https://www.cnn.gr/ellada/story/566458/volos-ksexasan-xeirourgiko-psalidi-16-ekatoston-stin-koilia-70xronis-dierevnatai-i-ypothesi
To Brief (EN) 10 Dec https://tobrief.eu/en/article/volos-ergaleio-16-ekatoston-xechastike-koilia-70chronis
Facts: kindawild/new9_clamp/facts.md.  Cast: Ruth (HG f_old_caucasian, ~70) + Howard (surgeon, HG Jack).
No blood, no open wound, no operating-table gore: the bleeding is a label on the clamp close-up.
"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_clamp', injury="16 cm clamp",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_clamp.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.25)
ruth = ep.person('Ruth', 'civilian', 'cast-ruth', gender='f', age='old', race='caucasian', hair='short02', tee='skyblue')
doc = ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True)
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=max(0.0, at), pos=(0.5, y), dur=max(0.4, dur), **(k or YL))
I = KW.fx.item
st = lambda face='neutral', **k: KW.pose('stand', at='studio.centre', face=face, **k)
desk = lambda face='neutral', **k: KW.pose('sit', at='desk', face=face, **k)
bed = lambda face='neutral', **k: KW.pose('sit', at='bed_sit', face=face, **{'left': 'lap', 'right': 'lap', **k})   # 13 Dec: hands in the lap (bed rest hands read as claws)
DOC = lambda **k: KW.pose('stand', at='bedside_r', left='clipboard', face=k.pop('face', 'focus'), look=ruth, **k)
# ---- studio bench: steel tray of tools (left), the hero clamp (middle), kidney dish (right) ------------------------------
TZ = 0.9; TX = 62.80; HX = 63.12; DX = 63.42
def bench(): return I('bench', (63.1, 0.0, 0.0), style='table', top=(1.3, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def tray(): return I('tray', (TX, 0.0, TZ), style='clinic', w=0.30, d=0.20)
TRAY_X = (-0.07, 0.0, 0.07)     # 13 Dec: tools turned 90 deg (tip toward +Y) so the 16 cm clamp runs up the portrait frame
RZ = 90.0       # degrees
def tools(miss=None):
    """three clamps on the tray (+ tweezers, probe); miss = keys for the clamp that goes missing (the front one)"""
    out = []
    for k, x in enumerate(TRAY_X):
        keys = [(0.0, {'open': 0.0, 'glow': 0.0, 'gone': 0.0})] + (list(miss) if (miss and k == 0) else [])
        out.append(I('clamp', (TX + x, 0.0, TZ + 0.021), rz=RZ, keys=keys))
    out.append(I('tweezers', (TX + 0.115, 0.0, TZ + 0.021), rz=RZ)); return out
def hero(keys=(), **k0):
    k = {'open': 0.0, 'glow': 0.0, 'gone': 0.0}; k.update(k0)
    return I('clamp', (HX, 0.0, TZ + 0.001), rz=RZ, keys=[(0.0, k)] + list(keys))
def pen(): return I('pen', (HX + 0.04, 0.0, TZ), rz=RZ)
def dish(): return I('kidney_dish', (DX, 0.0, TZ), rz=0)
def C(pos, look, lens): return (tuple(pos), tuple(look), float(lens))
def CA(look, dist, lens, elev=58.0, dx=0.01):    # 13 Dec: high top-down bench cams, the clamp runs vertical in frame
    e = math.radians(elev); return C((look[0] + dx, look[1] - dist * math.cos(e), look[2] + dist * math.sin(e)), look, lens)
HC = (HX, 0.0, TZ + 0.004); HJ = (HX, 0.034, TZ + 0.004); TC = (TX + 0.02, 0.0, TZ + 0.02)
H0 = CA(HC, 0.31, 50); H1 = CA(HC, 0.27, 50, dx=0.005)
J0 = CA(HJ, 0.19, 60, elev=55, dx=0.02); J1 = CA(HJ, 0.155, 60, elev=55, dx=0.015)
PC = (HX + 0.02, 0.0, TZ + 0.005)
P0 = CA(PC, 0.36, 50); P1 = CA(PC, 0.32, 50, dx=0.005)
T0 = CA(TC, 0.50, 50, elev=60); T1 = CA(TC, 0.44, 50, elev=60, dx=0.015)
TMC = (TX - 0.07, 0.0, TZ + 0.02)
TM0 = CA(TMC, 0.32, 50, dx=0.02); TM1 = CA(TMC, 0.28, 50, dx=0.015)
DC = (DX, 0.0, TZ + 0.03)
D0 = CA(DC, 0.37, 50); D1 = CA(DC, 0.33, 50, dx=0.005)
def sshot(t, name, fx, c0, c1, dur=2.2, fs=16.0):
    ep.shot(t, name, set='studio', fx=[bench(), tray(), dish()] + fx, cam=KW.cam.path([(0.0, *c0), (dur, *c1)], fstop=fs))
XR = dict(set='xray', xray=ruth, organs=['intestines', 'clamp'])
ep.sound(0.0, 'thud', 1.0); ep.sound(0.05, 'tick', 0.9)
# ---- shot starts from the vo.json word times -----------------------------------------------------------------------------
T = dict(xray_hook=0.0, face_hook=1.0, clamp_hook=1.9,
         hos_70=L(1) - 0.1, hos_routine=W(1, 'routine') - 0.2, clamp_bleed=W(1, 'vessel') - 0.15, clamp_shut=W(1, 'surgeon') - 0.1,
         tray_10=L(2) - 0.1, tray_shift=W(2, 'counting') - 0.1,
         tray_missing=L(3) - 0.1, xray_closed=W(3, 'and') - 0.05,
         desk_month=L(4) - 0.1, face_nausea=W(4, 'nausea') - 0.35, xray_scan=W(4, 'scan') - 0.2, clamp_pen=W(4, 'steel') - 0.1,
         hos_second=L(5) - 0.1, dish_out=W(5, 'pulled') - 0.1,
         tray_four=L(6) - 0.1, loop_xray=W(6, 'counted') - 0.1)
def nx(name):
    ks = list(T); i = ks.index(name); return T[ks[i + 1]] if i + 1 < len(ks) else ep.duration
def dd(name): return nx(name) - T[name]
# ---- 1 HOOK: x-ray, the clamp lights up in her belly, 0 -> 16 CM -> her face ---------------------------------------------
t = T['xray_hook']; ep.shot(t, 'xray_hook', **XR, cast={ruth: st('worry')},
        fx=[KW.fx.glow(ruth, 'clamp', at=0.05, dur=dd('xray_hook') - 0.05, color='yellow'), KW.fx.counter(0, 16, ' CM', at=0.0, dur=0.8, pos=(0.5, 0.80), color='yellow')],
        cam=KW.cam.xray(ruth, 'clamp', view='front', push=0.35, dist=0.55))
t = T['face_hook']; ep.shot(t, 'face_hook', set='hospital', cast={ruth: bed('pain', act=KW.act.wince(at=0.1))},
        fx=[lab('INSIDE HER', 0.05, dd('face_hook') - 0.15, color='red')], cam=KW.cam.face(ruth, side=-15, push=0.12))
t = T['clamp_hook']; d = dd('clamp_hook')
sshot(t, 'clamp_hook', [hero([(0.0, {'glow': 0.3}), (0.4, {'glow': 0.8})], glow=0.3), lab('16 CM', 0.05, d - 0.15, color='red')], H0, H1, dur=d)
# ---- 2: seventy, a routine operation in Greece ----------------------------------------------------------------------------
t = T['hos_70']; ep.shot(t, 'hos_70', set='hospital', cast={ruth: bed('calm')},
        fx=[KW.fx.counter(0, 70, ' YEARS', at=W(1, 'seventy') - t, dur=0.6, pos=(0.5, 0.80))], cam=KW.cam.medium(ruth, side=20, push=0.08, dist=0.78))
t = T['hos_routine']; ep.shot(t, 'hos_routine', set='hospital', cast={ruth: bed('calm', look=doc), doc: DOC()},
        fx=[lab('ROUTINE', 0.05, W(1, 'greece') - t - 0.1), lab('GREECE', W(1, 'greece') - t, dd('hos_routine') - (W(1, 'greece') - t) - 0.1)],
        cam=KW.cam.two_shot(ruth, doc, side=-12, push=0.06))
# ---- 3: a vessel bled, the surgeon clamped it (the clamp opens, then snaps shut) ------------------------------------------
t = T['clamp_bleed']; d = dd('clamp_bleed')
sshot(t, 'clamp_bleed', [hero([(0.0, {'open': 0.0}), (0.5, {'open': 1.0})]), lab('BLEEDING', W(1, 'bled') - t, d - (W(1, 'bled') - t) - 0.1, color='red')], H0, J0, dur=d)
t = T['clamp_shut']; d = dd('clamp_shut'); tc_ = W(1, 'clamped') - t
sshot(t, 'clamp_shut', [hero([(0.0, {'open': 1.0}), (tc_, {'open': 1.0}), (tc_ + 0.12, {'open': 0.0})], open=1.0), lab('CLAMPED', tc_, d - tc_ - 0.1)], J0, J1, dur=d, fs=20.0)
ep.sound(T['clamp_shut'] + tc_ + 0.1, 'tick', 1.0)
# ---- 4: ten minutes before the end, the nurses counting the tools changed shift -------------------------------------------
t = T['tray_10']; d = dd('tray_10')
sshot(t, 'tray_10', tools() + [hero(gone=1.0), KW.fx.counter(10, 0, ' MIN', at=0.1, dur=d - 0.2, pos=(0.5, 0.80))], T0, T1, dur=d)
t = T['tray_shift']; d = dd('tray_shift')
sshot(t, 'tray_shift', tools() + [hero(gone=1.0), lab('COUNTING', 0.05, W(2, 'changed') - t - 0.1), lab('NEW SHIFT', W(2, 'changed') - t, d - (W(2, 'changed') - t) - 0.1, color='red')], T1, TM0, dur=d)
# ---- 5: nobody noticed one clamp missing -> x-ray: closed up with it inside -----------------------------------------------
t = T['tray_missing']; d = dd('tray_missing'); tm_ = W(3, 'missing') - t
sshot(t, 'tray_missing', tools([(max(0.05, tm_ - 0.35), {'gone': 0.0}), (tm_, {'gone': 1.0})]) + [hero(gone=1.0), lab('1 MISSING', tm_, d - tm_ - 0.1, color='red')], TM0, TM1, dur=d)
t = T['xray_closed']; ep.shot(t, 'xray_closed', **XR, cast={ruth: st('neutral')},
        fx=[KW.fx.glow(ruth, 'clamp', at=0.1, dur=dd('xray_closed') - 0.2, color='yellow'), lab('CLOSED UP', W(3, 'closed') - t, dd('xray_closed') - (W(3, 'closed') - t) - 0.1)],
        cam=KW.cam.xray(ruth, 'clamp', view='34', push=0.25, orbit=20, dist=0.6))
# ---- 6: a month of pain, nausea, feared cancer ----------------------------------------------------------------------------
t = T['desk_month']; ep.shot(t, 'desk_month', set='room', cast={ruth: desk('pain')},   # 13 Dec: no hand-on-belly contact (HG forearm went through the torso/desk); chest-up so hands stay out of frame
        fx=[lab('1 MONTH', W(4, 'month') - t - 0.1, dd('desk_month') - (W(4, 'month') - t) - 0.05, y=0.42)], cam=KW.cam.medium(ruth, side=15, push=0.04, dist=0.7))
t = T['face_nausea']; ep.shot(t, 'face_nausea', set='room', cast={ruth: desk('pain', right='clutch_belly', act=KW.act.wince(at=0.2))},
        fx=[lab('NAUSEA', 0.15, dd('face_nausea') - 0.25)], cam=KW.cam.face(ruth, side=18, push=0.1))
# ---- 7: the scan shows it -> steel clamp longer than a pen ----------------------------------------------------------------
t = T['xray_scan']; ep.shot(t, 'xray_scan', **XR, cast={ruth: st('worry')},
        fx=[KW.fx.glow(ruth, 'clamp', at=0.15, dur=dd('xray_scan') - 0.2, color='yellow'), lab('SCAN', 0.05, dd('xray_scan') - 0.15)],
        cam=KW.cam.xray(ruth, 'clamp', view='front', push=0.3, dist=0.42))
t = T['clamp_pen']; d = dd('clamp_pen')
sshot(t, 'clamp_pen', [hero(), pen(), KW.fx.counter(0, 16, ' CM', at=0.05, dur=0.7, pos=(0.5, 0.80)),
                       lab('VS A PEN', W(4, 'pen') - t - 0.2, d - (W(4, 'pen') - t) + 0.1)], P0, P1, dur=d)
# ---- 8: a second operation pulled it out; she hopes it's over -------------------------------------------------------------
t = T['hos_second']; ep.shot(t, 'hos_second', set='hospital', cast={ruth: bed('worry', look=doc), doc: DOC()},
        fx=[lab('SURGERY 2', 0.1, dd('hos_second') - 0.2)], cam=KW.cam.two_shot(ruth, doc, side=14, push=0.06))
t = T['dish_out']; d = dd('dish_out')
ep.shot(t, 'dish_out', set='studio', fx=[bench(), tray(), dish(), I('clamp', (DX + 0.012, 0.004, TZ + 0.012), rz=8.0, keys=[(0.0, {'open': 0.15, 'glow': 0.0})]),
                                         lab('OUT', 0.1, d - 0.2, color='green')], cam=KW.cam.path([(0.0, *D0), (d, *D1)], fstop=16.0))
# ---- 9: every tool counted four times -> loop to the x-ray ----------------------------------------------------------------
t = T['tray_four']; d = dd('tray_four')
sshot(t, 'tray_four', tools() + [hero(gone=1.0), KW.fx.counter(1, 4, ' COUNTS', at=W(6, 'counted') - t - 0.6, dur=0.8, pos=(0.5, 0.80))], T0, T1, dur=d)
t = T['loop_xray']; D_lp = ep.duration - t
ep.shot(t, 'loop_xray', **XR, cast={ruth: st('worry')}, fx=[KW.fx.glow(ruth, 'clamp', at=0.1, dur=max(0.3, D_lp - 0.1), color='yellow'),
                                                          lab('4 TIMES', 0.05, max(0.3, D_lp - 0.4))], cam=KW.cam.loop())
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
    if ep.shot_at(f / 24.0).set == 'xray': return max(0.06, min(0.12, 0.4 * _fd(c)))    # 13 Dec: x-ray labels in front of the glass body (they rendered dim behind it)
    d = _fd(c); return d - min(0.03, 0.04 * d)
ep.label_dk = _ldk
ep.counter_dk = True
ep.waive = {"HOOK frame-0 shot shows a person": "frame 0 = her x-ray body with the clamp glowing (umbrella-rod precedent); her face follows at 1.0 s"}
ep.run()
