"""Kinda Wild Films NEW5 - she gulped an ice-cold drink, and an artery in her heart tore (twice).
Case: Heringer GV et al., 'Association of ice-cold drink ingestion with spontaneous coronary artery dissection: a case report',
BMC Cardiovascular Disorders 2026, https://doi.org/10.1186/s12872-026-06669-w : 46-year-old woman, no heart history, burning chest
pain into both forearms while rapidly drinking an ice-cold beverage; SCAD in a branch of the right coronary artery; back 30 h later
after another fast ice-cold drink with a STEMI and a NEW SCAD in the left circumflex; cold drink raises sympathetic tone (hypothesis,
not proven); fibromuscular dysplasia found; no further problems over 10 years.  Facts: kindawild/new5_cold_drinks/facts.md.
Fixed characters: Maya (+ Howard in the hospital).  Reused only: room / hospital / xray sets, kit cup + drink act, artery macro tear.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_colddrinks', injury="heart artery tore",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_colddrinks.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.3)
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
doc = ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True)
art = ep.macro('artery')
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
def lab(t, at, dur=1.2, y=0.80, color='yellow'): return KW.fx.label(t, at=at, pos=(0.5, y), dur=max(0.4, dur), color=color)
sip = lambda face='focus', at=0.0, dur=0.9, **k: KW.pose('stand', at='stand', right=KW.hand.grip('grip_cup', where='mouth'), face=face,
                                                       act=KW.act.drink(at=at, dur=dur), **k)
st = lambda face='neutral', **k: KW.pose('stand', at='stand', face=face, **k)
desk = lambda face='neutral', **k: KW.pose('sit', at='desk', face=face, **k)
bed = lambda face='worry', **k: KW.pose('sit', at='bed_sit', face=face, **k)
hw = lambda face='focus', **k: KW.pose('stand', at='bedside_r', left='clipboard', right='write', face=face, **k)
xr = lambda **k: KW.pose('sit', at='room.desk', **k)
XO = ['vessels', 'heart']; XT = []
def xheart(t, name, fx, face='pain', orbit=25, push=0.45):
    XT.append(t)
    ep.shot(t, name, set='xray', xray=maya, organs=XO, cast={maya: xr(face=face)}, fx=fx,
            cam=KW.cam.xray(maya, 'heart', view='34', dist=0.62, push=push, orbit=orbit, fstop=45.0))
ep.sound(0.0, 'thud', 1.0)
# ---- 1 HOOK: gulping the ice-cold drink -> x-ray heart glows -> the artery wall tears ------------------------------------
t_x = 0.9; t_t = 1.9
ep.shot(0.0, 'gulp_hook', set='room', cast={maya: sip('focus', at=0.0, dur=0.9)}, fx=[lab('ICE COLD', 0.05, t_x - 0.15, color='blue')],
        cam=KW.cam.face(maya, side=-15, push=0.15))
xheart(t_x, 'xray_hook', [KW.fx.glow(maya, 'heart', at=0.1, dur=0.8, color='red'), lab('HEART', 0.05, t_t - t_x - 0.1, color='white')])
ep.shot(t_t, 'macro_tear1', set='macro', macro=art, fx=[KW.fx.tear(at=0.15), lab('TORN', 0.1, L(1) - t_t - 0.2, color='red')],
        cam=KW.cam.macro(art, view='hole', side=10, push=0.3))
# ---- 2: 46, no heart problems, burning chest pain into both forearms ----------------------------------------------------
t_bu = W(1, 'burning') - 0.25; t_fa = W(1, 'both') - 0.2; t_nh = W(1, 'no') - 0.15
ep.shot(L(1) - 0.1, 'desk_46', set='room', cast={maya: desk('neutral')}, fx=[KW.fx.counter(0, 46, '', at=0.05, dur=0.6, pos=(0.5, 0.80))],
        cam=KW.cam.medium(maya, side=15, push=0.08))
ep.shot(t_nh, 'face_healthy', set='room', cast={maya: desk('calm')}, fx=[lab('HEALTHY HEART', 0.05, t_bu - t_nh - 0.1)],
        cam=KW.cam.face(maya, side=-18, push=0.1))
ep.shot(t_bu, 'chest_pain', set='room', cast={maya: st('pain', act=KW.act.wince(at=0.1))},
        fx=[lab('CHEST PAIN', 0.05, t_fa - t_bu - 0.15, color='red')], cam=KW.cam.medium(maya, side=-12, push=0.1))
xheart(t_fa, 'xray_arms', [KW.fx.glow(maya, 'vessels', at=0.1, dur=1.0, color='red'), lab('BOTH ARMS', 0.05, L(2) - t_fa - 0.2, color='white')],
       orbit=-20, push=0.15)
# ---- 3: scans found a tear in one heart artery ---------------------------------------------------------------------------
t_s1 = W(2, 'tear') - 0.05
ep.shot(L(2) - 0.1, 'hos_scan', set='hospital', cast={maya: bed('worry', look=doc), doc: hw(look=maya)},
        fx=[lab('SCANS', 0.05, t_s1 - L(2) - 0.1)], cam=KW.cam.two_shot(maya, doc, side=12, push=0.08))
ep.shot(t_s1, 'macro_tear1b', set='macro', macro=art, fx=[KW.fx.tear(at=0.1), lab('TEAR 1', 0.05, L(3) - t_s1 - 0.2, color='red')],
        cam=KW.cam.macro(art, view='hole', side=-20, push=0.25))
# ---- 4: 30 hours later, another ice-cold drink, the pain came back ------------------------------------------------------
t_g2 = W(3, 'gulped') - 0.2; t_pb = W(3, 'pain') - 0.3
ep.shot(L(3) - 0.1, 'desk_30h', set='room', cast={maya: desk('calm')}, fx=[KW.fx.counter(0, 30, ' HOURS', at=0.05, dur=0.8, pos=(0.5, 0.80))],
        cam=KW.cam.medium(maya, side=-15, push=0.08))
ep.shot(t_g2, 'gulp2', set='room', cast={maya: sip('calm', at=0.1, dur=1.0)}, fx=[lab('AGAIN', 0.05, t_pb - t_g2 - 0.15, color='blue')],
        cam=KW.cam.face(maya, side=18, push=0.12))
ep.shot(t_pb, 'pain_back', set='room', cast={maya: st('pain', act=KW.act.wince(at=0.05))},
        fx=[lab('PAIN', 0.05, L(4) - t_pb - 0.2, color='red')], cam=KW.cam.face(maya, side=-10, push=0.12))
# ---- 5: a heart attack, a second artery torn -----------------------------------------------------------------------------
t_s2 = W(4, 'second') - 0.3
ep.shot(L(4) - 0.1, 'hos_attack', set='hospital', cast={maya: bed('pain', act=KW.act.gasp(at=0.15))},
        fx=[lab('HEART ATTACK', 0.05, t_s2 - L(4) - 0.1, color='red')], cam=KW.cam.medium(maya, side=20, push=0.08))
xheart(t_s2, 'xray_tear2', [KW.fx.glow(maya, 'heart', at=0.05, dur=1.0, color='red'), lab('TEAR 2', 0.05, L(5) - t_s2 - 0.2, color='white')],
       orbit=-30, push=0.5)
# ---- 6: cold -> fight-or-flight nerves, not proven -----------------------------------------------------------------------
t_np = W(5, 'proven') - 0.5; t_nv = W(5, 'nerves') - 0.4
ep.shot(L(5) - 0.1, 'doc_theory', set='hospital', cast={doc: KW.pose('stand', at='bedside_r', left='clipboard', face='focus', look=maya)},
        fx=[lab('COLD', 0.05, t_nv - L(5) - 0.1, color='blue')], cam=KW.cam.medium(doc, side=-15, push=0.06))
xheart(t_nv, 'xray_nerves', [KW.fx.glow(maya, 'vessels', at=0.05, dur=1.0, color='blue'), lab('NERVES', 0.05, t_np - t_nv - 0.1)],
       face='worry', orbit=15, push=0.2)
ep.shot(t_np, 'doc_notproven', set='hospital', cast={doc: KW.pose('stand', at='bedside_r', left='clipboard', face='calm', look=maya,
        act=KW.act.shake_head(at=0.1, n=2))}, fx=[lab('NOT PROVEN', 0.05, L(6) - t_np - 0.2)], cam=KW.cam.face(doc, side=12, push=0.1))
# ---- 7: hidden artery condition, ten years later still fine; loop to the gulp ------------------------------------------
t_10 = W(6, 'ten') - 0.25; t_fn = W(6, 'fine') - 0.35
xheart(L(6) - 0.1, 'xray_hidden', [KW.fx.glow(maya, 'vessels', at=0.05, dur=1.2, color='yellow'), lab('HIDDEN CONDITION', 0.05, t_10 - L(6) - 0.05)],
       face='calm', orbit=-15, push=0.15)
D_l = ep.duration - t_10
ep.shot(t_10, 'loop_gulp', set='room', cast={maya: sip('smile', at=max(0.0, D_l - 0.9), dur=0.9)},
        fx=[KW.fx.counter(0, 10, ' YEARS', at=0.05, dur=0.6, pos=(0.5, 0.80)), lab('STILL FINE', t_fn - t_10, max(0.3, D_l - (t_fn - t_10) - 0.5), y=0.70)],
        cam=KW.cam.loop())
ep.cap_loop = 0.25
def _fd(c):
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # every label just in front of the focus plane (lead 4 Dec label rule; NEW4 precedent)
    import bpy; c = bpy.context.scene.camera
    if c is None: return None
    d = _fd(c); t = f / 24.0
    sh = ep.shot_at(t)
    if sh is not None and sh.t in XT: return 0.4 * d     # x-ray: vessels nearer than the heart hid the label
    return d - min(0.03, 0.04 * d)
ep.label_dk = _ldk
ep.waive = {"HOOK frame-0 shot shows a person": "frame 0 = Maya gulping the ice-cold drink: the event itself (rule 18d)"}
ep.run()
