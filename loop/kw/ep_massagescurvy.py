"""Kinda Wild Films NEW4 - her massage gun bruise was actually scurvy.  kwkit + kwprops.massage_gun + kwbruise (knee bruise, skin dots).
Case: Jain, Berna, Hejazi, Pugliese, Djulbegovic, 'A Fruitful Workup', N Engl J Med 2025;393:907-914 (DOI 10.1056/NEJMcps2500075,
PubMed 40902167): 37-year-old woman, a bruise above the knee after using a massage gun that would not heal, then anaemia and ICU care;
perifollicular haemorrhages, corkscrew hairs, gum swelling; years of avoiding citrus (hives); vitamin C undetectable; after 48 hours
of vitamin C she left the ICU, full recovery.  Facts: kindawild/new4_massage_scurvy/facts.md.
Fixed characters: Maya (+ Howard in the hospital).  No blood (YouTube first-frame rule); the gun never touches her on screen.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_massagescurvy', injury="massage gun bruise",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_massagescurvy.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.3)
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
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
st = lambda face='neutral', **k: KW.pose('stand', at='stand', face=face, **k)
desk = lambda face='neutral', **k: KW.pose('sit', at='desk', face=face, **k)
I = KW.fx.item
def br(keys): return KW.fx.bruise(maya, keys)
# ---- the massage gun on the studio bench --------------------------------------------------------------------------------
TZ = 0.9; GX = 62.95
def bench(): return I('bench', (63.0, 0.0, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def gun(keys=()): return I('massage_gun', (GX, 0.0, TZ), keys=[(0.0, {'run': 1.0, 'beat': 0.0, 'glow': 0.6})] + list(keys))
HEAD = (GX + 0.19, 0.0, TZ + 0.15)
G_M0 = ((GX + 0.36, -0.42, TZ + 0.26), (GX + 0.07, 0.0, TZ + 0.10), 40.0)     # the whole gun, 3/4 from the head end (reads as a massage gun)
G_M1 = ((GX + 0.33, -0.37, TZ + 0.24), (GX + 0.08, 0.0, TZ + 0.11), 40.0)
def gshot(t, name, fx, c0, c1, dur=2.2):
    ep.shot(t, name, set='studio', fx=[bench(), gun([(dur, {'beat': dur * 9.0})])] + fx,
            cam=KW.cam.path([(0.0, *c0), (dur, *c1)], fstop=22.0))
THIGH = dict(dist=0.25, lens=50, fstop=8.0, aim_dz=0.015)
SHIN = dict(dist=0.16, lens=60, fstop=11.0)
ep.sound(0.0, 'thud', 1.0); ep.sound(0.05, 'tick', 0.9)
# ---- 1 HOOK: the massage gun -> the bruise above her knee -> SCURVY ----------------------------------------------------------
t_br = 0.9; t_sc = 1.9
gshot(0.0, 'gun_hook', [lab('MASSAGE GUN', 0.05, t_br - 0.15)], G_M0, G_M1, dur=t_br)
ep.shot(t_br, 'bruise_hook', set='street', cast={maya: st('worry')}, fx=[br([(0.0, {'bruise': 0.85}), (1.0, {'bruise': 1.0})]),
        lab('BRUISE', 0.05, t_sc - t_br - 0.1)], cam=KW.cam.part(maya, 'thigh_r', **THIGH))
ep.shot(t_sc, 'face_scurvy', set='room', cast={maya: st('shock', act=KW.act.gasp(at=0.2))},
        fx=[lab('SCURVY', 0.05, L(1) - t_sc - 0.2, color='red')], cam=KW.cam.face(maya, side=-15, push=0.12))
# ---- 2: 37, the bruise would not heal --------------------------------------------------------------------------------------
t_kn = W(1, 'bruise') - 0.2
ep.shot(L(1) - 0.1, 'medium_37', set='room', cast={maya: desk('worry')}, fx=[KW.fx.counter(0, 37, '', at=0.05, dur=0.8, pos=(0.5, 0.80))],
        cam=KW.cam.medium(maya, side=15, push=0.08))
ep.shot(t_kn, 'bruise_stays', set='street', cast={maya: st('worry')}, fx=[br([(0.0, {'bruise': 1.0})]), lab("WON'T HEAL", 0.4, L(2) - t_kn - 0.6, color='red')],
        cam=KW.cam.part(maya, 'thigh_r', side=15, orbit=-10, **THIGH))
# ---- 3: blood low -> intensive care --------------------------------------------------------------------------------------
t_ic = W(2, 'intensive') - 0.3
ep.shot(L(2) - 0.1, 'hos_low', set='hospital', cast={maya: KW.pose('sit', at='bed_sit', face='pain')},
        fx=[lab('LOW BLOOD', 0.1, t_ic - L(2) - 0.1, color='red')], cam=KW.cam.medium(maya, side=20, push=0.08))
ep.shot(t_ic, 'hos_icu', set='hospital',
        cast={maya: KW.pose('sit', at='bed_sit', face='worry', look=doc),
              doc: KW.pose('stand', at='bedside_r', left='clipboard', right=KW.hand.grip('grip_tool', item='penlight', where='chest'), face='focus', look=maya)},
        fx=[lab('INTENSIVE CARE', 0.05, L(3) - t_ic - 0.2)], cam=KW.cam.two_shot(maya, doc, side=12, push=0.08))
# ---- 4: red dots round the hairs, corkscrew hairs, swollen gums -------------------------------------------------------------
t_ch = W(3, 'corkscrew') - 0.4; t_gm = W(3, 'swollen') - 0.25
ep.shot(L(3) - 0.1, 'shin_dots', set='street', cast={maya: st('neutral')}, fx=[br([(0.0, {'dots': 0.0}), (0.9, {'dots': 1.0})]),
        lab('RED DOTS', 0.1, t_ch - L(3) - 0.2, color='red')], cam=KW.cam.part(maya, 'shin_r', **SHIN))
ep.shot(t_ch, 'shin_hairs', set='street', cast={maya: st('neutral')}, fx=[br([(0.0, {'dots': 1.0, 'hairs': 0.0}), (0.7, {'hairs': 1.0})]),
        lab('CORKSCREW HAIRS', 0.1, t_gm - t_ch - 0.2)], cam=KW.cam.part(maya, 'shin_r', side=-20, push=0.15, **SHIN))
ep.shot(t_gm, 'face_gums', set='hospital', cast={maya: KW.pose('sit', at='bed_sit', face='pain')},
        fx=[lab('SWOLLEN GUMS', 0.05, L(4) - t_gm - 0.2, color='red')], cam=KW.cam.face(maya, side=10, push=0.12))
# ---- 5: no citrus for years (hives) -> vitamin C undetectable ---------------------------------------------------------------
t_hv = W(4, 'hives') - 0.25; t_vc = W(4, 'vitamin') + 0.05; t_ud = W(4, 'undetectable') - 0.3
ep.shot(L(4) - 0.1, 'no_citrus', set='room', cast={maya: desk('disgust', act=KW.act.shake_head(at=0.2, n=2))},
        fx=[lab('NO CITRUS', 0.1, t_hv - L(4) - 0.2)], cam=KW.cam.medium(maya, side=-10, push=0.06))
ep.shot(t_hv, 'hives', set='room', cast={maya: desk('worry')}, fx=[lab('HIVES', 0.05, t_vc - t_hv - 0.15)], cam=KW.cam.face(maya, side=20, push=0.1))
ep.shot(t_vc, 'doc_vitc', set='hospital', cast={doc: KW.pose('stand', at='bedside_r', left='clipboard', face='focus', look=maya)},
        fx=[lab('VITAMIN C', 0.05, t_ud - t_vc - 0.1, y=0.91), lab('UNDETECTABLE', t_ud - t_vc, L(5) - t_ud - 0.25, y=0.91, color='red')], cam=KW.cam.medium(doc, side=-15, push=0.06))
# ---- 6: no vitamin C -> no collagen -> bruised and bled ---------------------------------------------------------------------
t_bl = W(5, 'bruised') - 0.25; t_co = W(5, 'collagen') - 0.3
ep.shot(L(5) - 0.1, 'no_vitc', set='street', cast={maya: st('worry')}, fx=[br([(0.0, {'dots': 1.0, 'hairs': 1.0})]),
        lab('NO VITAMIN C', 0.1, t_co - L(5) - 0.2, color='red')], cam=KW.cam.part(maya, 'shin_r', side=10, **SHIN))
ep.shot(t_co, 'no_collagen', set='street', cast={maya: st('worry')}, fx=[br([(0.0, {'dots': 1.0, 'hairs': 1.0})]),
        lab('NO COLLAGEN', 0.05, t_bl - t_co - 0.15, color='red')], cam=KW.cam.part(maya, 'shin_r', side=-25, push=0.12, **SHIN))
ep.shot(t_bl, 'bruise_bled', set='street', cast={maya: st('pain')}, fx=[br([(0.0, {'bruise': 1.0})]), lab('BRUISED', 0.1, L(6) - t_bl - 0.25, color='red')],
        cam=KW.cam.part(maya, 'thigh_r', side=-15, **THIGH))
# ---- 7: payoff - 48 hours of vitamin C, out of intensive care, full recovery; loop to the gun --------------------------------
t_rc = W(6, 'recovered') - 0.3; t_lf = W(6, 'left') - 0.25; t_gl = W(6, 'fully') - 0.2
ep.shot(L(6) - 0.1, 'hos_48', set='hospital', cast={maya: KW.pose('sit', at='bed_sit', face='relief')},
        fx=[KW.fx.counter(0, 48, ' HOURS', at=0.1, dur=0.7, pos=(0.5, 0.80))], cam=KW.cam.medium(maya, side=20, push=0.08))
ep.shot(t_lf, 'hos_left', set='hospital', cast={maya: KW.pose('sit', at='bed_sit', face='smile', look=doc),
              doc: KW.pose('stand', at='bedside_r', left='clipboard', face='calm', look=maya)},
        fx=[lab('OUT OF ICU', 0.05, t_rc - t_lf - 0.1), lab('RECOVERED', t_rc - t_lf, t_gl - t_rc - 0.1)], cam=KW.cam.two_shot(maya, doc, side=-12, push=0.06))
D_gl = ep.duration - t_gl
ep.shot(t_gl, 'loop_gun', set='studio', fx=[bench(), gun([(D_gl, {'beat': D_gl * 9.0})]), lab('MASSAGE GUN', 0.2, max(0.3, D_gl - 0.5))], cam=KW.cam.loop())
ep.cap_loop = 0.25
def _fd(c):
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # every label just in front of the focus plane (lead 4 Dec label rule; 6 Dec ferrite fix)
    import bpy; c = bpy.context.scene.camera
    if c is None: return None
    for o in bpy.data.objects:       # macro skin shots: the street sun threw the label's shadow on the shin -> labels cast none here
        q = o
        while q is not None and not q.name.startswith('KW Label'): q = q.parent
        if q is not None and o.visible_shadow: o.visible_shadow = False
    d = _fd(c); return d - min(0.03, 0.04 * d)
ep.label_dk = _ldk
ep.waive = {"HOOK inside the body (xray/macro) by 1.2 s": "skin close-up of the bruise at 0.9 s stands in (no-blood rule; NEW3 / F1 precedent)",
            "HOOK frame-0 shot shows a person": "no person in frame 0: the massage gun macro (lead 30 Nov ALL TYPES rule)"}
ep.run()
