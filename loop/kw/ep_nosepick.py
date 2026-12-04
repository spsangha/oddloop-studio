"""Kinda Wild Films ep23 - 'She Picked Her Nose Too Much' (DOUBLE DOWN on 'She Blew Her Nose Too Hard').  Written only with kwkit.
Case: 53-year-old woman, compulsive nose picking of the right nostril since age 10 -> large nasal septal perforation and a
right-sided self-induced ethmoidectomy (cavity next to the orbit and the cribriform plate).
Caruso RD et al., AJNR 1997;18(10):1949-50  https://pmc.ncbi.nlm.nih.gov/articles/PMC8337379/
Template A + RULES 28 Nov: line 1 = action + violent visible injury (<3 s); line 2 = the moment on screen (no setup);
inside the body by ~6 s; re-hook ~9 s (43 YEARS); consequence ~55 % (sinus); scan; payoff; loop to the finger at the nose.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_nosepick', injury="dug a hole through it",
                voice_lines=[(3.1, l.strip()) if i == 1 else l.strip() for i, l in enumerate(x for x in open(os.path.join(HERE, 'ep_nosepick.txt')) if x.strip())],
                music='sneaky_snitch', gap=0.4)
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
doc = ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True)
lining = ep.macro('sinus')
L = ep.line; W = ep.word
pick = lambda face='focus', **k: KW.pose('sit', at='desk', right=KW.hand.touch(maya, 'nose', shape='point', rub=0.25), face=face, **k)
xr = lambda **k: KW.pose('sit', at='room.desk', **k)
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=at, pos=(0.5, y), dur=dur, **(k or YL))
ep.sound(0.0, 'thud', 0.9)
# ---- HOOK 0-3 s: finger in the nose (person) -> inside: the lining rips (cutaway) -> the hole (close-up) -----------------
ep.shot(0.0, 'face_pick', set='room', cast={maya: pick(act=KW.act.wince(at=0.55))},
        fx=[lab('PICK', -1.0, 1.9)], cam=KW.cam.face(maya, push=0.14, side=16, dist=0.62, follow=0.0))   # 3 Dec: no live follow -> the loop cam lands on frame 0 (gap 17.2)
ep.shot(1.0, 'macro_rip', set='macro', macro=lining, fx=[KW.fx.tear(at=0.25), KW.fx.leak(at=0.5, rate=0.9, kind='blood')],
        cam=KW.cam.macro(lining, view='hole', push=0.3, hits=[0.25]))
ep.shot(2.0, 'xray_hole', set='xray', xray=maya, organs=['airway', 'sinus', 'skull'], cast={maya: xr(face='pain')},
        fx=[KW.fx.glow(maya, 'airway', at=0.0, dur=0.9, color='red', gain=1.6), lab('HOLE', 0.05, L(1) - 2.0 - 0.15, color='red')],
        cam=KW.cam.xray(maya, 'sinus', view='front', dist=0.42, push=0.12))
# ---- 2 (3-6 s): the moment happening - the finger scraping, the nostril red --------------------------------------------
ep.shot(L(1) - 0.1, 'medium_pick', set='room', cast={maya: pick(face='focus', flush=0.35)},
        fx=[lab('EVERY DAY', 0.1, 1.3)], cam=KW.cam.medium(maya, side=24, push=0.1))
ep.shot(L(1) + 1.3, 'part_nose', set='room', cast={maya: pick(face='pain', flush=0.5, act=KW.act.sniff(at=0.3))},
        fx=[lab('CRUSTS', 0.05, 1.2)], cam=KW.cam.part(maya, 'nose', dist=0.30, side=-35, push=0.12))
ep.shot(L(1) + 2.6, 'face_sore', set='room', cast={maya: KW.pose('sit', at='desk', face='pain', flush=0.55, act=KW.act.wince(at=0.1))},
        cam=KW.cam.face(maya, side=20, push=0.12))
# ---- 3 (~6 s): inside the nose - each scrape tears the lining, it bleeds, it crusts --------------------------------------
ep.shot(L(2) - 0.1, 'macro_scrape', set='macro', macro=lining, fx=[KW.fx.tear(at=0.3, size=0.6), KW.fx.leak(at=0.45, rate=1.2, kind='blood')],
        cam=KW.cam.macro(lining, view='wide', push=0.25, hits=[0.3]))
ep.shot(L(2) + 1.8, 'face_bleed', set='room', cast={maya: KW.pose('sit', at='desk', face='worry', flush=0.45, act=KW.act.sniff(at=0.2))},
        fx=[lab('BLEEDS', 0.05, 1.0, color='red')], cam=KW.cam.face(maya, side=-18, push=0.12))
ep.shot(L(2) + 3.0, 'pick_again', set='room', cast={maya: pick(face='focus', flush=0.45)},
        fx=[lab('AGAIN', 0.05, 0.9)], cam=KW.cam.face(maya, side=-15, push=0.1))
# ---- 4 (~9 s re-hook): 43 years, the wall wears through --------------------------------------------------------------
ep.shot(L(3) - 0.1, 'xray_years', set='xray', xray=maya, organs=['airway', 'sinus', 'skull'], cast={maya: xr(face='focus')},
        fx=[KW.fx.counter(0, 43, 'YEARS', at=0.1, dur=1.2, pos=(0.5, 0.80))],
        cam=KW.cam.xray(maya, 'sinus', view='34', dist=0.55, push=0.2, orbit=20))
ep.shot(L(3) + 2.05, 'macro_through', set='macro', macro=lining, fx=[KW.fx.tear(at=0.2, size=1.4), lab('THROUGH', 0.1, 1.5, color='red', size=0.85)],
        cam=KW.cam.macro(lining, view='hole', push=0.35, hits=[0.2]))
# ---- 5 (~55 %): into the sinus beside her eye ---------------------------------------------------------------------------
ep.shot(L(4) - 0.1, 'xray_sinus', set='xray', xray=maya, organs=['airway', 'sinus', 'skull', 'eyes'], cast={maya: xr(face='pain')},
        fx=[KW.fx.pressure(maya, 'sinus', at=0.2, dur=1.4, swell=0.4), KW.fx.glow(maya, 'sinus', at=0.4, dur=1.4, color='red', gain=1.6),
            lab('SINUS', 0.3, 1.6, color='red')],
        cam=KW.cam.xray(maya, 'sinus', view='front', dist=0.48, push=0.15))
ep.shot(L(4) + 2.0, 'xray_eye', set='xray', xray=maya, organs=['sinus', 'skull', 'eyes'], cast={maya: xr(face='pain')},
        fx=[KW.fx.crack_line(maya, 'eye_r', at=0.1), lab('BESIDE EYE', 0.05, 1.3, color='red')],
        cam=KW.cam.xray(maya, 'eyes', view='front', dist=0.38, push=0.1))
# ---- 6: the scan ----------------------------------------------------------------------------------------------------
ep.shot(L(5) - 0.1, 'hos_exam', set='hospital',
        cast={maya: KW.pose('sit', at='bed_sit', face='worry', look=doc),
              doc: KW.pose('stand', at='bedside_r', left='clipboard', face='focus', look=maya)},   # 3 Dec: no pointing finger at her nose (read as touching)
        cam=KW.cam.two_shot(maya, doc, side=-10, push=0.08))
ep.shot(L(5) + 1.3, 'scan', set='graphic', world='hospital', fx=[KW.fx.scan('head', heal=False, title='CT: SINUS CAVITY'), lab('NEAR BRAIN', 0.5, 1.3, y=0.86, color='red')],
        cam=KW.cam.prop(push=0.2))
ep.shot(L(5) + 2.7, 'hos_doc', set='hospital',
        cast={maya: KW.pose('sit', at='bed_sit', face='shock', look=doc),
              doc: KW.pose('stand', at='bedside_r', left='clipboard', right='write', face='focus', look=maya)},
        cam=KW.cam.two_shot(maya, doc, side=12, push=0.08))
# ---- 7: payoff + loop -----------------------------------------------------------------------------------------------
ep.shot(L(6) - 0.1, 'hos_face', set='hospital', cast={maya: KW.pose('sit', at='bed_sit', face='worry', look=doc)},
        fx=[lab('SELF-MADE', 0.1, 1.6)], cam=KW.cam.face(maya, side=-25, push=0.15))
ep.shot(L(6) + 1.6, 'cta', set='room', cast={maya: KW.pose('sit', at='desk', face='calm')},
        fx=[KW.fx.label('DO YOU PICK?', at=0.1, pos=(0.5, 0.80), dur=1.4, color='yellow'),
            KW.fx.label('COMMENT BELOW', at=0.25, pos=(0.5, 0.735), dur=1.25, color='white', size=0.5)],
        cam=KW.cam.medium(maya, side=10, push=0.06))
ep.shot(L(6) + 3.1, 'room_loop', set='room', cast={maya: pick(face='focus')}, fx=[lab('PICK', 0.0, 2.0)], cam=KW.cam.loop())
ep.pick_angled = True     # 4 Dec lead: picking finger comes up from in front of the mouth, joined to the hand (was a stub at the nose)
def _fd(c):        # real focus depth: a focus object (part / face cams) wins over the stale focus_distance
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # 4 Dec lead: PICK / CRUSTS soft -> room labels ride just in front of the focus plane
    import bpy; c = bpy.context.scene.camera
    if c is None or ep.shot_at(f / 24.0).set not in ('room', 'hospital'): return None   # SELF-MADE (hospital) was soft
    d = _fd(c)
    return max(0.08, d - min(0.03, 0.04 * d))   # close-ups: 3 cm is outside the DOF at 0.3 m
ep.label_dk = _ldk
ep.run()
