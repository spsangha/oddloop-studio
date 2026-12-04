"""Kinda Wild Films NEW1 - dental air (air-powder polishing -> air under the skin).  Written only with kwkit.
Case: JAMA 2025 (Ulas, Aydin, Egilmez) https://jamanetwork.com/journals/jama/fullarticle/2834044 - 37-year-old woman, no lung
disease; minutes into air-powder polishing (high-pressure water, air and powder) sudden tearing jaw pain, then swelling of the
face, neck and chest with chest tightness; ED pulse 130, crepitus of chest wall, neck and around the eyes; CT: air in the soft
tissue of the face and neck and in the neck planes and mediastinum.  No outcome is stated, so the Short ends on the scan.
Mechanism: PMC6509900 (air in through the gingival sulcus, along the fascial spaces of the neck) and JDAPM 2024 24(6):421.
Fixed characters: Maya (patient), Howard (white-coat dentist; stands beside her in the polishing shot with a hand tool, never touches her).
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_dentalair', injury="puffed up with air",
                voice_lines=[((3.05 if i == 1 else None), l) for i, l in enumerate(l.strip() for l in open(os.path.join(HERE, 'ep_dentalair.txt')) if l.strip())],   # line 2 after 3 s (hook)
                music='sneaky_snitch', gap=0.4)
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
ben = ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True)   # 4 Dec lead: the white-coat doctor (as in nose picking) reads as the dentist at once
L = ep.line; E = ep.line_end
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!'").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=at, pos=(0.5, y), dur=dur, **(k or YL))
ORG = ['airway', 'skull', 'lungs']
S0 = {'air_l': 0.45, 'air_r': 0.26, 'air_neck': 0.2}          # frame-0 swelling (the loop returns to it)
S1 = {'air_l': 1.3, 'air_r': 0.78, 'air_neck': 1.17}            # full swelling
def chair(face='neutral', swell=None, **k): return KW.pose('sit', at='bed_sit', face=face, swell=swell or {}, **k)
def xr(face='pain'): return KW.pose('sit', at='hospital.bed_sit', face=face)
ep.sound(0.0, 'thud', 0.8)

# ---- HOOK 0-3 s: her cheek and neck puff up in the chair, then the air under the skin (x-ray) ----------------------------
ep.shot(0.0, 'puff_face', set='hospital', cast={maya: chair('worry', S0).then(0.05, face='fear', swell={'air_l': 1.3, 'air_r': 0.72, 'air_neck': 0.6})},   # 4 Dec: swell reads by 0.5 s
        fx=[lab('AIR', -1.0, 1.0)], cam=KW.cam.face(maya, side=-22, push=0.14))
ep.shot(2.0, 'puff_neck', set='hospital', cast={maya: chair('fear', {'air_l': 1.3, 'air_r': 0.72, 'air_neck': 0.6}).then(0.1, swell=S1)},
        cam=KW.cam.part(maya, 'neck_l', dist=0.42, side=-35, push=0.12))
ep.shot(1.1, 'xray_hook', set='xray', xray=maya, organs=ORG, cast={maya: xr('fear')},
        fx=[KW.fx.swell_air(maya, 'cheek_l', at=0.0, dur=0.5), KW.fx.swell_air(maya, 'neck_l', at=0.3, dur=0.6), KW.fx.swell_air(maya, 'chest', at=0.6, dur=0.6)],
        cam=KW.cam.xray(maya, 'airway', view='34', dist=0.75, push=0.2))
# ---- 2: air-powder polishing (Ben's fingers on her cheek, the jet at her teeth) ---------------------------------------------
ep.shot(L(1) - 0.1, 'polish', set='hospital',
        cast={maya: chair('neutral', {}, look=ben), ben: KW.pose('stand', at='bedside_r', face='focus', look=maya, left='clipboard', right=KW.hand.grip('grip_tool', item='penlight', where='chest'))},   # 4 Dec lead: dentist in a coat, clinic, hand-piece held away, no touching
        cam=KW.cam.two_shot(maya, ben, side=12, push=0.08))   # 4 Dec: label dropped (at the focus plane his head cut it); WATER + AIR + POWDER follows
ep.shot(L(1) + 1.9, 'jet', set='hospital', cast={maya: chair('spoon', {}, left='lap', right='lap')},
        fx=[lab('WATER + AIR + POWDER', 0.1, 1.6, size=0.75)], cam=KW.cam.face(maya, side=25, push=0.12))
ep.shot(L(1) + 3.55, 'jet_close', set='hospital', cast={maya: chair('spoon', {}, left='lap', right='lap')},
        cam=KW.cam.part(maya, 'mouth', dist=0.32, side=-30, push=0.12))
# ---- 3: tearing jaw pain (first swelling) --------------------------------------------------------------------------------
ep.shot(L(2) - 0.1, 'jaw_pain', set='hospital', cast={maya: chair('pain', {}, left=KW.hand.touch(maya, 'cheek_l', shape='press2')).then(0.5, swell={'air_l': 0.52})},
        fx=[lab('TEARING PAIN', 0.3, 1.5, color='red')], cam=KW.cam.face(maya, side=-18, push=0.15))
# ---- 4: face, neck and chest swell; tight chest ------------------------------------------------------------------------
ep.shot(L(2) + 1.66, 'jaw_clutch', set='hospital', cast={maya: chair('pain', {'air_l': 0.52}, left=KW.hand.clutch('cheek_l')).then(0.3, swell={'air_l': 0.78})},
        cam=KW.cam.medium(maya, side=20, push=0.1))
ep.shot(L(3) - 0.1, 'swell_face', set='hospital', cast={maya: chair('fear', {'air_l': 0.78}).then(0.2, swell={'air_l': 1.17, 'air_r': 0.65, 'air_neck': 0.39})},
        cam=KW.cam.face(maya, side=-24, push=0.12))
ep.shot(L(3) + 1.85, 'tight_chest', set='hospital', cast={maya: chair('pain', {'air_l': 1.17, 'air_r': 0.65, 'air_neck': 0.39}, left='lap', right='lap', act=KW.act.breathe_hard(at=0.1)).then(0.2, swell=S1)},
        fx=[lab('TIGHT CHEST', 0.2, 1.4, color='red')], cam=KW.cam.medium(maya, side=-15, push=0.1))
# ---- 5: the air path: gum line -> neck -> chest (x-ray cutaway) -------------------------------------------------------------
ep.shot(L(4) - 0.1, 'xray_gum', set='xray', xray=maya, organs=ORG, cast={maya: xr()},
        fx=[KW.fx.swell_air(maya, 'cheek_l', at=0.1, dur=0.8), lab('GUM LINE', 0.1, 1.2, y=0.74)],
        cam=KW.cam.xray(maya, 'airway', view='34', dist=0.45, push=0.15))
ep.shot(L(4) + 1.6, 'xray_path', set='xray', xray=maya, organs=ORG, cast={maya: xr()},
        fx=[KW.fx.swell_air(maya, 'cheek_l', at=-2.0, dur=0.1), KW.fx.swell_air(maya, 'neck_l', at=0.0, dur=0.7), KW.fx.swell_air(maya, 'neck_r', at=0.2, dur=0.7),
            KW.fx.swell_air(maya, 'chest', at=0.7, dur=0.8)],
        cam=KW.cam.xray(maya, 'airway', view='front', dist=0.8, push=0.1))
# ---- 6: hospital: heart racing, crackling skin ---------------------------------------------------------------------------
ep.shot(L(5) - 0.1, 'er_heart', set='hospital', cast={maya: chair('worry', S1, left='lap', right='lap', act=KW.act.breathe_hard(at=0.0))},
        fx=[lab('PULSE 130', 0.2, 1.4, color='red')], cam=KW.cam.medium(maya, side=18, push=0.1))
ep.shot(L(5) + 1.7, 'crackle', set='hospital', cast={maya: chair('worry', S1)},
        fx=[KW.fx.crackle(maya.part('neck_l'), times=(0.25, 0.65, 1.05)), lab('CRACKLE', 0.2, 1.1)], cam=KW.cam.part(maya, 'neck_l', dist=0.45, side=-30, push=0.1))
# ---- 7: the scan: air under the skin and deep in the chest (ends on the diagnosis) --------------------------------------
ep.shot(L(6) - 0.1, 'xray_scan', set='xray', xray=maya, organs=ORG, cast={maya: xr('worry')},
        fx=[KW.fx.swell_air(maya, 'cheek_l', at=-2.0, dur=0.1), KW.fx.swell_air(maya, 'neck_l', at=-2.0, dur=0.1), KW.fx.swell_air(maya, 'neck_r', at=-2.0, dur=0.1),
            KW.fx.swell_air(maya, 'chest', at=0.0, dur=0.6), lab('AIR UNDER THE SKIN', 0.1, 1.9, size=0.8)],
        cam=KW.cam.xray(maya, 'airway', view='front', dist=0.95, push=0.12))
ep.shot(L(6) + 1.9, 'chest_air', set='xray', xray=maya, organs=ORG, cast={maya: xr('worry')},
        fx=[KW.fx.swell_air(maya, 'chest', at=-2.0, dur=0.1), lab('AND IN THE CHEST', 0.0, 1.6, size=0.8)],
        cam=KW.cam.xray(maya, 'lungs', view='34', dist=0.7, push=0.12))
LOOPT = ep.duration - 0.8
ep.shot(LOOPT, 'loop', set='hospital', cast={maya: chair('worry', S1).then(0.3, swell=S0)}, fx=[lab('AIR', 0.0, 1.0)], cam=KW.cam.loop())
ep.cap_loop = 0.25
def _fd(c):        # real focus depth: a focus object (part / face cams) wins over the stale focus_distance
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # 4 Dec lead: every label rides just in front of the focus plane (sharp, like face demon)
    import bpy; c = bpy.context.scene.camera
    if c is None or ep.shot_at(f / 24.0).set != 'hospital': return None     # x-ray shots unchanged
    return max(0.08, _fd(c) - 0.03)
ep.label_dk = _ldk
ep.mouth_fix = True; ep.eyes_fix = True; ep.relight_after_pose = True
ep.run()
