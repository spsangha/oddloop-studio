"""Kinda Wild Films NEW2 - eyelids flipped inside out (floppy eyelid syndrome + sleep apnea).  kwkit + kweyelid.
Case: Shinder & Shinder, NEJM 2026;394(6):e10 (5 Feb 2026) https://pubmed.ncbi.nlm.nih.gov/41885974/ ; Ars Technica (Beth Mole,
5 Feb 2026) https://arstechnica.com/health/2026/02/a-womans-eyelids-flipped-inside-out-on-their-own-the-fix-was-sleep/
39-year-old woman, 6 weeks of watery eyes / something-in-the-eye, worst on waking, snoring, daytime tiredness; upper lids everted,
limp, curled more when lifted; sleep study 27 breathing stops an hour (moderate OSA); CPAP + lubricants + night eye patches ->
after two weeks the lids were no longer inside out and she could close her eyes.  Mechanism: StatPearls NBK592408 (hedged).
Loop: frame 0 = normal lids that flip in the first second; the end = normal lids again (true: they recovered).
Fixed character: Maya only.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_eyelids', injury="flipped inside out",
                voice_lines=[((3.05 if i == 1 else None), l) for i, l in enumerate(l.strip() for l in open(os.path.join(HERE, 'ep_eyelids.txt')) if l.strip())],   # line 2 after 3 s (hook)
                music='sneaky_snitch', gap=0.4)
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
L = ep.line; E = ep.line_end
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=at, pos=(0.5, y), dur=dur, **(k or YL))
def desk(face='neutral', **k): return KW.pose('sit', at='desk', face=face, **k)
def xr(face='worry'): return KW.pose('sit', at='room.desk', face=face)
ep.sound(0.0, 'thud', 0.8)

# ---- everted lids (kweyelid): roll(t) 0 = normal, 1 = inside out, 1.2 = curled more when lifted -----------------------------
R = {}
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
T_LIFT = L(3) - 0.1; T_HEAL = L(6) + 3.1
def roll(t):
    if t < 0.25: return 0.0
    if t < 0.75: return ease((t - 0.25) / 0.5)
    if t < T_LIFT + 0.3: return 1.0
    if t < L(5) + 2.0: return 1.0 + 0.2 * ease((t - T_LIFT - 0.3) / 0.6)
    if t < T_HEAL + 0.3: return 1.2
    return 1.2 * (1 - ease((t - T_HEAL - 0.3) / 0.7))
def build(rt):
    import kweyelid
    R['lids'] = kweyelid.Lids(rt.actors[maya].p.hg)
ep.build_hook = build
def frame_hook(rt, t):
    sh = rt.ep.shot_at(t)
    R['lids'].set(0.0 if sh.set == 'xray' else roll(t))
ep.frame_hook = frame_hook
ep.blinks = {'Maya': []}     # the first full blink comes when the lids are back (she can close her eyes)

# ---- HOOK 0-3 s: her upper lids flip inside out -> x-ray of the eyes -> eye close --------------------------------------------
ep.shot(0.0, 'flip_face', set='room', cast={maya: desk('worry')}, fx=[lab('INSIDE OUT', 0.45, 1.6, color='red')],
        cam=KW.cam.face(maya, side=-15, push=0.14, follow=0.0))   # 3 Dec: no live follow -> the loop cam lands exactly on frame 0
ep.shot(1.1, 'xray_eyes', set='xray', xray=maya, organs=['eyes', 'skull'], cast={maya: xr()},
        fx=[KW.fx.glow(maya, 'eyes', at=0.1, dur=0.7, color='red')], cam=KW.cam.xray(maya, 'eyes', view='front', dist=0.38, push=0.15))
ep.shot(2.0, 'flip_close', set='room', cast={maya: desk('worry')}, cam=KW.cam.face(maya, side=-20, lens=135, push=0.12))
# ---- 2: six weeks of watery, gritty eyes ---------------------------------------------------------------------------------
ep.shot(L(1) - 0.1, 'rub', set='room', cast={maya: desk('worry', act=KW.act.sniff(at=0.8))},
        fx=[lab('6 WEEKS', 0.2, 1.5)], cam=KW.cam.face(maya, side=20, push=0.1))
ep.shot(L(1) + 1.85, 'watery', set='room', cast={maya: desk('worry', act=KW.act.sniff(at=0.4))},   # 3 Dec: no label on a 135 close-up (it blurred over the eye)
        cam=KW.cam.face(maya, side=25, lens=135, push=0.12))
# ---- 3: worst on waking; snoring, tired --------------------------------------------------------------------------------------
ep.shot(L(2) - 0.1, 'wake', set='room', cast={maya: desk('neutral').then(0.9, face='worry')}, fx=[lab('WORST ON WAKING', 0.9, 1.0, size=0.65)],
        cam=KW.cam.face(maya, side=-25, push=0.1))
ep.shot(L(2) + 1.77, 'tired', set='room', cast={maya: desk('neutral', act=KW.act.yawn(at=0.2))}, fx=[lab('SNORING', 0.1, 0.8, size=0.9, color='yellow'), lab('TIRED', 1.0, 0.9, size=1.0, color='yellow')],   # 4 Dec: 1.3 overflowed the frame as the label grows; 0.9/1.0 fits
        cam=KW.cam.medium(maya, side=-12, push=0.1))
# ---- 4: so limp that a gentle lift curls them more ------------------------------------------------------------------------
ep.shot(L(3) - 0.1, 'lift', set='room', cast={maya: desk('worry')}, fx=[lab('LIMP', 0.3, 1.3, color='red')],   # 4 Dec lead: CURLS MORE (red on the shirt under the caption) dropped
        cam=KW.cam.face(maya, side=-22, push=0.12))
ep.shot(L(3) + 1.61, 'lift_close', set='room', cast={maya: desk('worry')},
        cam=KW.cam.face(maya, side=-35, lens=135, push=0.1))
# ---- 5: sleep test: 27 breathing stops an hour ------------------------------------------------------------------------------
ep.shot(L(4) - 0.1, 'xray_airway', set='xray', xray=maya, organs=['airway', 'lungs', 'skull'], cast={maya: xr('sleep')},
        fx=[KW.fx.seal(maya, ('nose', 'mouth'), at=0.3), KW.fx.counter(0, 27, unit='', at=0.3, dur=1.3, pos=(0.5, 0.80)), lab('STOPS AN HOUR', 0.3, 1.5, y=0.73, size=0.7)],
        cam=KW.cam.xray(maya, 'airway', view='profile', push=0.12))
ep.shot(L(4) + 1.81, 'xray_lungs', set='xray', xray=maya, organs=['airway', 'lungs', 'skull'], cast={maya: xr('sleep')},
        fx=[KW.fx.glow(maya, 'lungs', at=0.2, dur=0.9, color='blue')], cam=KW.cam.xray(maya, 'lungs', view='front', push=0.12))
# ---- 6: oxygen drops can break down the stretchy fibres in the lids ---------------------------------------------------------
ep.shot(L(5) - 0.1, 'xray_lid', set='xray', xray=maya, organs=['eyes', 'skull', 'vessels'], cast={maya: xr()},
        fx=[KW.fx.glow(maya, 'eyes', at=0.1, dur=1.0, color='red'), lab('LOW OXYGEN', 0.2, 1.4, color='red')],
        cam=KW.cam.xray(maya, 'eyes', view='34', dist=0.42, push=0.15))
ep.shot(L(5) + 1.85, 'fibers', set='room', cast={maya: desk('worry')},   # 3 Dec: label moved to fibers_face (blurred over the eye at 135)
        cam=KW.cam.face(maya, side=25, lens=135, push=0.12))
ep.shot(L(5) + 3.35, 'fibers_face', set='room', cast={maya: desk('worry')}, fx=[lab('STRETCHY FIBERS', 0.05, 0.9, size=0.8)], cam=KW.cam.face(maya, side=-10, push=0.1))
# ---- 7: two weeks of night breathing machine, drops and patches -> she can close her eyes ------------------------------------
ep.shot(L(6) - 0.1, 'calendar', set='graphic', world='room', fx=[KW.fx.calendar(weeks=2, at=0.05, dur=0.7)], cam=KW.cam.prop())
ep.shot(L(6) + 1.2, 'night', set='room', cast={maya: desk('relief')}, fx=[lab('BREATHING MACHINE', 0.05, 0.9, size=0.5), lab('DROPS + PATCHES', 1.0, 0.85, size=0.55)],
        cam=KW.cam.face(maya, side=20, push=0.08))
ep.shot(T_HEAL, 'heal', set='room', cast={maya: desk('worry').then(0.8, face='relief').then(1.0, face='sleep').then(1.75, face='relief')}, fx=[lab('CLOSED', 1.25, 0.6)],
        cam=KW.cam.face(maya, side=-18, push=0.1))
LOOPT = ep.duration - 0.9
ep.shot(LOOPT, 'loop', set='room', cast={maya: desk('relief').then(0.4, face='worry')}, cam=KW.cam.loop())
ep.cap_loop = 0.25
def _fd(c):        # real focus depth: a focus object (part / face cams) wins over the stale focus_distance
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # 4 Dec lead: room-shot labels ride just in front of the focus plane (sharp); x-ray shots unchanged
    import bpy; c = bpy.context.scene.camera
    if c is None or ep.shot_at(f / 24.0).set != 'room': return None
    return max(0.08, _fd(c) - 0.03)
ep.label_dk = _ldk
ep.mouth_fix = True; ep.eyes_fix = True; ep.relight_after_pose = True
ep.run()
