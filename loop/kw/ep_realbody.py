"""real_body.py proof through the kit path (test branch only, never published): the same stills rendered twice,
'kit' (kit as is) and 'module' (RB.install). Ben + Maya: stand front / side, sit front / side (street bench); Howard stand front
(stature for the cast height table, third body for the module's safety).

    ONLY=9,27,45,... KW_HEADS=humgen blender -b -P loop/kw/ep_realbody.py -- frames 0 1
    -> frames/kit_fNNNN.png and frames/module_fNNNN.png (the parent runs two child blenders)
Prints 'Saved-rb ...' (module) and 'Saved-m ...' (measurements, both modes) lines.
"""
import sys, os, json, math, subprocess, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
MODE = os.environ.get('KW_RB_MODE')

if MODE is None:      # ---------- parent: two child renders
    import bpy
    out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'frames'; os.makedirs(out, exist_ok=True)
    for m in ('kit', 'module'):
        tmp = f'/tmp/rb_{m}'; shutil.rmtree(tmp, ignore_errors=True)
        env = dict(os.environ, KW_RB_MODE=m, KW_NOCHECK='1')
        r = subprocess.run([bpy.app.binary_path, '-b', '-P', os.path.abspath(__file__), '--', tmp, '0', '1'], env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for ln in r.stdout.splitlines():
            if any(k in ln for k in ('Saved-', 'Error', 'Traceback', 'line ', 'humgen seat', 'calibrated')) or ln.startswith('frame '): print(f'[{m}] {ln}'[:3000], flush=True)
        for f in glob.glob(os.path.join(tmp, 'f*.png')): shutil.move(f, os.path.join(out, f'{m}_{os.path.basename(f)}'))
        print(f'Saved-run {m} exit {r.returncode}', flush=True)
    sys.exit(0)

import kwkit as KW
SHOT = 0.75
ep = KW.Episode('ep_realbody', voice_lines=["Body test."], duration=9 * SHOT + 0.1)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
howard = ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True)
st = KW.pose('stand', at='stand', face='calm'); si = KW.pose('sit', at='bench', face='calm')
TILES = []
for a in (ben, maya):
    TILES += [(f'{a.name}_stand_front', a, st, KW.cam.wide(a, side=0, push=0.0)), (f'{a.name}_stand_side', a, st, KW.cam.wide(a, side=90, push=0.0)),
              (f'{a.name}_sit_front', a, si, KW.cam.wide(a, side=0, push=0.0)), (f'{a.name}_sit_side', a, si, KW.cam.wide(a, side=-90, push=0.0))]
TILES.append(('Howard_stand_front', howard, st, KW.cam.wide(howard, side=0, push=0.0)))
for i, (nm, a, pose_, cam_) in enumerate(TILES):
    ep.shot(round(i * SHOT, 3), nm, set='street', cast={a: pose_}, cam=cam_)

import bpy, numpy as np
import posture_solve as PS, posture_metrics as PMX, real_body as RB
log = lambda *a: print('Saved-m ' + ' '.join(str(x) for x in a), flush=True)
if MODE == 'module': RB.install(ep)

DONE = set(); CM = {}
def measure(rt, t):
    shot = rt.ep.shot_at(t)
    for ra in rt.actors.values():
        p = ra.p; G = getattr(p, 'hg', None)
        if G is None or ra.a not in shot.cast: continue
        key = (p.name, shot.name)
        if key in DONE: continue
        DONE.add(key)
        try:
            rb = getattr(p, '_rb', None); C = rb['C'] if rb else CM.get(p.name)
            if C is None: C = CM[p.name] = RB.Contact(G)
            H = rb['H'] if rb else RB.rest_stature(p, G)
            m = dict(mode=MODE, rest_stature_cm=round(100 * H, 1))
            pm = PMX.metrics(PS.joints(p)); m.update({k: pm[k] for k in ('knee_flex_deg', 'shoulder_tilt_lat_deg', 'lumbar_sag_deg', 'thoracic_sag_deg', 'head_fwd_deg',
                                                                       'arm_abduct_deg', 'arm_flex_deg', 'elbow_flex_deg', 'wrist_out_of_hip_cm', 'shin_fwd_deg') if k in pm})
            B = C.body(); SL = C.surface('lower')
            for s in 'LR':
                g, pn = C.gap(s, 'hand', 'lower', B, SL); gt, pt = C.gap(s, 'tips', 'lower', B, SL)
                m[f'hand_cloth_mm_{s}'] = round(1000 * g, 1) if g is not None else None; m[f'hand_pen_{s}'] = pn
                m[f'tips_cloth_mm_{s}'] = round(1000 * gt, 1) if gt is not None else None; m[f'tips_pen_{s}'] = pt
                S_, E_ = PS.hw(p, f'upperarm01.{s}'), PS.hw(p, f'lowerarm01.{s}'); f, l = PS.frame_of(p)
                m[f'elbow_behind_shoulder_cm_{s}'] = round(100 * (S_ - E_).dot(f), 1)
                cv = (PS.hw(p, f'upperarm01.{s}') - PS.hw(p, f'clavicle.{s}')).normalized(); m[f'clav_elev_deg_{s}'] = round(math.degrees(math.asin(cv.z)), 1)
            m['sole_mm'] = round(1000 * RB.sole_z(C), 1) if C.shoe else None; m['lean_deg'] = RB.lean_deg(p)
            if 'stand_front' in shot.name:
                L = RB.ext_lengths(p, G, C)
                m['hand_ratio'] = round((L['hand_L'] + L['hand_R']) / 2 / H, 3); m['foot_ratio'] = round((L['foot_L'] + L['foot_R']) / 2 / H, 3)
                Bz = C.body(); m['posed_height_cm'] = round(100 * float(Bz[:, 2].max() - max(0.0, Bz[:, 2].min())), 1)
            if 'sit' in shot.name:
                hp = (PS.hw(p, 'upperleg01.L') + PS.hw(p, 'upperleg01.R')) / 2; f, l = PS.frame_of(p)
                sz = RB.find_seat((hp.x, hp.y), face=(f.x, f.y), r=0.9); m['seat'] = {k: sz[k] for k in ('obj', 'top')} if sz else None
                if sz and sz.get('top') is not None and C.lower:
                    co = np.concatenate([RB._eval(o, False)[0] for o in C.lower]); mk = np.hypot(co[:, 0] - hp.x, co[:, 1] - hp.y) < 0.14
                    m['trouser_bottom_vs_seat_mm'] = round(1000 * (float(np.percentile(co[mk, 2], 1)) - sz['top']), 1) if mk.any() else None
            log('meas', p.name, shot.name, json.dumps(m))
        except Exception as e:
            import traceback; log('meas failed', p.name, shot.name, repr(e), traceback.format_exc()[-600:].replace(chr(10), ' | '))
import kwrun
_upd = kwrun.Runtime.update          # wrapped after RB.install: measures after the module's post pass
def update(self, t):
    r = _upd(self, t); bpy.context.view_layer.update(); measure(self, t); return r
kwrun.Runtime.update = update
ep.run()
