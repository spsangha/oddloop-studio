"""Kinda Wild Films NEW3 - an umbrella rod hid in her foot for 40 years.  kwkit + kwprops.xray_screen(film='foot').
Case: Cruz, Seara, Goncalves, Cureus 2025;17(9):e91451 https://pmc.ncbi.nlm.nih.gov/articles/PMC12489519/ (CC BY 4.0)
71-year-old woman, days of pain in the distal sole of the right foot, no recent trauma; ultrasound + X-ray: linear metallic foreign
body 6.5 cm at the base of the second metatarsal with a granuloma at its distal end; she then recalled an umbrella-rod injury more
than 40 years earlier, 'removed' by a traditional healer.  Surgery: extensively corroded rod, metallosis in the tissue, the rod had
split in two; one part removed, the proximal ~3 cm left (unsafe to remove).  Two years of follow-up: walks up to 10 km, no problems.
No puncture shot (lead brief).  Fixed character: Maya (+ Howard in the clinic).  The foot X-ray film is ours (kwprops._foot_pixels).
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_umbrellarod', injury="umbrella rod",
                voice_lines=[((3.05 if i == 1 else None), l) for i, l in enumerate(l.strip() for l in open(os.path.join(HERE, 'ep_umbrellarod.txt')) if l.strip())],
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
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=at, pos=(0.5, y), dur=dur, **(k or YL))
desk = lambda face='neutral', **k: KW.pose('sit', at='desk', face=face, **k)
st = lambda face='neutral', **k: KW.pose('stand', at='stand', face=face, **k)
I = KW.fx.item
# ---- the X-ray film on its monitor (studio bench) ---------------------------------------------------------------------------
TZ = 0.9; SX = 63.0; WS = 0.44
SW, SH = 0.883 * WS, 0.835 * 0.68 * WS; SY = -0.091 * WS - 0.003; SZ = TZ + 0.681 * WS + 0.005 * 0.68 * WS
def film(u, v): return (SX + (u - 0.5) * SW, SY, SZ + (v - 0.5) * SH)
ROD0, ROD1 = (0.432, 0.33), (0.487, 0.565)
RM = film((ROD0[0] + ROD1[0]) / 2, (ROD0[1] + ROD1[1]) / 2); RT = film(*ROD1); FC = film(0.5, 0.5)
def bench(): return I('bench', (SX, 0.25, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def scr(keys=(), **k0): return I('xray_screen', (SX, 0.0, TZ), width=WS, film='foot',
                                  keys=[(0.0, {'power': 1.0, 'ring': 0.0, 'path': 1.0, 'pulse': 0.0, 'glow': 0.0, **k0})] + list(keys))
def C(look, d, lens=50, dx=0.0, dz=0.0): return ((look[0] + dx, look[1] - d, look[2] + dz), tuple(look), float(lens))
def shot(t, name, fx, c0, c1, fs=16.0): ep.shot(t, name, set='studio', fx=[bench()] + fx, cam=KW.cam.path([(0.0, *c0), (2.2, *c1)], fstop=fs))
ROD_C0 = C(RM, 0.30, 50, 0.01, 0.01); ROD_C1 = C(RM, 0.24, 50, 0.005, 0.005)
FOOT_W0 = C(FC, 0.62, 50); FOOT_W1 = C(FC, 0.55, 50)
TIP_C0 = C(RT, 0.22, 60); TIP_C1 = C(RT, 0.18, 60)
ep.sound(0.0, 'thud', 1.0); ep.sound(0.05, 'tick', 0.9)
# ---- HOOK 0-3 s: the glowing rod on the X-ray -> her (worried) -> the whole foot --------------------------------------------
shot(0.0, 'rod_hook', [scr([(0.0, {'glow': 0.45}), (0.5, {'glow': 0.7})], glow=0.45), lab('UMBRELLA ROD', 0.1, 0.9)], ROD_C0, ROD_C1)
ep.shot(1.0, 'face_hook', set='room', cast={maya: desk('worry', act=KW.act.wince(at=0.2))}, fx=[lab('IN HER FOOT', 0.05, 0.95, color='red')],
        cam=KW.cam.face(maya, side=18, push=0.14, dist=0.62))
# ---- 2: sore sole -> X-ray -> a metal line, 6.5 cm --------------------------------------------------------------------------
t_xr = W(1, 'x-ray') - 0.3; t_ml = W(1, 'metal') - 0.15; t_6 = W(1, 'six') - 0.15
ep.shot(2.35, 'medium_sore', set='room', cast={maya: desk('pain', act=KW.act.flinch(at=0.3))}, fx=[lab('SORE SOLE', 0.1, t_xr - 2.45)],
        cam=KW.cam.medium(maya, side=24, push=0.1))
shot(t_xr, 'xray_on', [scr([(0.0, {'power': 0.0}), (0.3, {'power': 1.0}), (t_ml - t_xr, {'path': 0.0}), (t_ml - t_xr + 0.45, {'path': 1.0})], power=0.0, path=0.0),
                       lab('X-RAY', 0.05, t_ml - t_xr - 0.1), lab('METAL', t_ml - t_xr + 0.05, t_6 - t_ml - 0.05)], FOOT_W0, ROD_C0)
shot(t_6, 'rod_len', [scr(), KW.fx.counter(0, 6.5, ' CM', at=0.05, dur=0.9, pos=(0.5, 0.80), decimals=1)], ROD_C0, ROD_C1)
# ---- 3: forty years ago, an umbrella rod ---------------------------------------------------------------------------------------
t_fy = W(2, 'forty') - 0.25; t_um = W(2, 'umbrella') - 0.2
ep.shot(L(2) - 0.1, 'face_remember', set='room', cast={maya: desk('surprise', act=KW.act.gasp(at=0.3))}, fx=[lab('THEN...', 0.1, t_fy - L(2) - 0.15)],
        cam=KW.cam.face(maya, side=-18, push=0.12))
ep.shot(t_fy, 'medium_years', set='room', cast={maya: desk('worry')}, fx=[KW.fx.counter(0, 40, '+ YEARS', at=0.05, dur=0.8, pos=(0.5, 0.80))],
        cam=KW.cam.medium(maya, side=-24, push=0.1))
ep.shot(t_um, 'medium_umbrella', set='street', cast={maya: st('worry')}, fx=[lab('UMBRELLA ROD', 0.05, 1.4)],
        cam=KW.cam.medium(maya, side=-20, push=0.1))
# ---- 4: a healer pulled it out, a piece stayed (ring at the tip) -------------------------------------------------------------
t_pc = W(3, 'piece') - 0.2
ep.shot(L(3) - 0.1, 'foot_street', set='street', cast={maya: st('neutral')}, fx=[lab('PULLED OUT?', 0.1, t_pc - L(3) - 0.15)],
        cam=KW.cam.part(maya, 'foot_r', dist=0.55, push=0.12))
shot(t_pc, 'piece_left', [scr([(0.05, {'ring': 0.0}), (0.6, {'ring': 1.0})]), lab('STILL INSIDE', 0.05, 1.3, color='red')], TIP_C0, TIP_C1)
# ---- 5 (~55 %): surgery - rusted, shedding metal, snapped in two ---------------------------------------------------------------
t_rs = W(4, 'rusted') - 0.2; t_sn = W(4, 'snapped') - 0.25
ep.shot(L(4) - 0.1, 'hos_exam', set='hospital',
        cast={maya: KW.pose('sit', at='bed_sit', face='worry', look=doc),
              doc: KW.pose('stand', at='bedside_r', left='clipboard', right=KW.hand.grip('grip_tool', item='penlight', where='chest'), face='focus', look=maya)},
        fx=[lab('SURGERY', 0.1, t_rs - L(4) - 0.15)], cam=KW.cam.two_shot(maya, doc, side=12, push=0.08))
shot(t_rs, 'rod_rusted', [scr([(0.0, {'glow': 0.6}), (0.5, {'glow': 1.0})], glow=0.6), lab('RUSTED', 0.05, t_sn - t_rs - 0.1, color='red')], ROD_C1, ROD_C0)
shot(t_sn, 'rod_snap', [scr([(0.1, {'pulse': 0.0}), (0.35, {'pulse': 1.0})], glow=1.0), lab('SNAPPED IN TWO', 0.05, 1.1, color='red')], TIP_C0, TIP_C1)
# ---- 6: one piece out, the last 3 cm stays ------------------------------------------------------------------------------------
t_3 = W(5, 'three') - 0.3; t_rk = W(5, 'risky') - 0.2
shot(L(5) - 0.1, 'piece_out', [scr([(0.2, {'path': 1.0}), (1.0, {'path': 0.46})], glow=1.0, pulse=1.0), lab('ONE PIECE OUT', 0.1, t_3 - L(5) - 0.15)],
     FOOT_W1, ROD_C0)
shot(t_3, 'piece_stays', [scr(glow=1.0, path=0.46, pulse=1.0), KW.fx.counter(0, 3, ' CM LEFT', at=0.05, dur=0.8, pos=(0.5, 0.80))], ROD_C0, ROD_C1)
ep.shot(t_rk, 'hos_risky', set='hospital', cast={maya: KW.pose('sit', at='bed_sit', face='worry', look=doc)},
        fx=[lab('TOO RISKY', 0.05, 1.0, color='red')], cam=KW.cam.face(maya, side=-25, push=0.12))
# ---- 7: payoff - walks 10 km; loop back to the rod --------------------------------------------------------------------------
t_10 = W(6, 'ten') - 0.25; t_rd = W(6, 'rod') - 0.35
ep.shot(L(6) - 0.1, 'hos_ok', set='hospital', cast={maya: KW.pose('sit', at='bed_sit', face='relief')},
        fx=[KW.fx.counter(0, 2, ' YEARS', at=0.1, dur=0.6, pos=(0.5, 0.80))], cam=KW.cam.medium(maya, side=20, push=0.08))
ep.shot(t_10, 'street_walk', set='street', cast={maya: st('smile')}, fx=[KW.fx.counter(0, 10, ' KM', at=0.05, dur=0.8, pos=(0.5, 0.80))],
        cam=KW.cam.medium(maya, side=10, push=0.06))
D_rd = ep.duration - t_rd
ep.shot(t_rd, 'loop_rod', set='studio', fx=[bench(), scr([(0.0, {'path': 0.46, 'glow': 1.0}), (0.35, {'path': 1.0, 'glow': 0.6}), (max(0.5, D_rd - 0.5), {'glow': 0.6}), (max(0.6, D_rd - 0.1), {'glow': 0.45})]),
                                            lab('UMBRELLA ROD', 0.3, max(0.3, D_rd - 0.6))], cam=KW.cam.loop())
ep.cap_loop = 0.25
def _fd(c):        # real focus depth: a focus object (part / face cams) wins over the stale focus_distance
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # every label just in front of the focus plane (lead 4 Dec label rule)
    import bpy; c = bpy.context.scene.camera
    if c is None: return None
    if ep.shot_at(f / 24.0).set == 'studio': return max(0.06, _fd(c) - 0.006)   # film close-ups: on the film plane
    d = _fd(c); return max(0.08, d - min(0.03, 0.04 * d))   # close-ups: 3 cm is outside the DOF at 0.3 m
ep.label_dk = _ldk
ep.waive = {"HOOK inside the body": "true case: the foot X-ray with the glowing rod is the event (frame 0)",
            "HOOK frame-0 shot shows a person": "frame 0 = the X-ray of her foot; her face follows at 1.25 s"}
ep.run()
