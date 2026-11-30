"""HOLD E1 (CC BY 4.0, third_party/hold) walk-up, sit on the street bench, stand up - on Ben through the kit path with
real_body.play_move (test branch only). Starts and ends on the source's own standing stills (0.5 s held each end).

    ONLY=... KW_HEADS=humgen blender -b -P loop/kw/ep_retarget4.py -- frames 0 1
    -> frames/q_fNNNN.png (three-quarter, every frame) + frames/side_fNNNN.png (side view, sheet frames)
"""
import sys, os, json, math, subprocess, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
MODE = os.environ.get('KW_R4_MODE')
H0, H1, LEAD, TAIL = 290, 1465, 0.5, 0.5
DUR = LEAD + (H1 - H0) / 119.88 + TAIL
SIDE_T = [0.0, 2.0, 4.6, 5.6, 6.6, 9.4, 10.2, DUR - 0.05]
SIDE = sorted({int(round(t * 24)) for t in SIDE_T})

if MODE is None:      # ---------- parent: three-quarter (all frames of this shard) + side (sheet frames)
    import bpy
    out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'frames'; os.makedirs(out, exist_ok=True)
    ALL = [int(x) for x in os.environ.get('ONLY', '').split(',') if x.strip()] or list(range(int(DUR * 24)))
    for m in ('q', 'side'):
        mine = ALL if m == 'q' else [f for f in ALL if f in SIDE]
        if not mine: continue
        tmp = f'/tmp/r4_{m}'; shutil.rmtree(tmp, ignore_errors=True)
        env = dict(os.environ, KW_R4_MODE=m, KW_NOCHECK='1', ONLY=','.join(map(str, mine)))
        r = subprocess.run([bpy.app.binary_path, '-b', '-P', os.path.abspath(__file__), '--', tmp, '0', '1'], env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for ln in r.stdout.splitlines():
            if any(k in ln for k in ('Saved-', 'Error', 'Traceback', 'line ', 'humgen seat')): print(f'[{m}] {ln}'[:3000], flush=True)
        for f in glob.glob(os.path.join(tmp, 'f*.png')): shutil.move(f, os.path.join(out, f'{m}_{os.path.basename(f)}'))
        print(f'Saved-run {m} exit {r.returncode}', flush=True)
    sys.exit(0)

import kwkit as KW
ep = KW.Episode('ep_retarget4', voice_lines=["Sit test."], duration=DUR + 0.05)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
# camera follows the hips (render 3: fixed cameras cut him off at the start; the side view was blocked by the bench end
# and the trash can). Eased from the walk start (logged hip, render 3) to the seat; side view from -x, clear of the lamp.
A_, B_ = (-0.9, -1.07), (0.0, 1.22)
OFF = dict(q=((2.4, -2.4), 1.35, 0.95, 30), side=((-3.2, -0.5), 1.0, 0.85, 30))[MODE or 'q']
def _k(t, xy, lz):
    (ox, oy), cz, _, ln = OFF; return (t, (xy[0] + ox, xy[1] + oy, cz), (xy[0], xy[1], lz), ln)
cam = KW.cam.path([_k(0.5, A_, OFF[2]), _k(5.5, B_, OFF[2] - 0.15)])
ep.shot(0.0, 'clip', set='street', cast={ben: KW.pose('stand', at='stand', face='calm')}, cam=cam)

import bpy, numpy as np
import posture_solve as PS, real_body as RB, real_moves as RM
log = lambda *a: print('Saved-r4 ' + ' '.join(str(x) for x in a), flush=True)
CLIP = RM.Clip(RM.hold('E1')); log('clip', json.dumps(CLIP.summary(), default=str))
ST = {}

def pose_hook(rt, t):
    for ra in rt.actors.values():
        if getattr(ra.p, 'hg', None) is None: continue
        if 'mv' not in ST:
            f, l = PS.frame_of(ra.p)
            seat = RB.find_seat(KW.SPOTS['street']['bench'][1], face=(0, -1), r=1.0, hint=KW.SEAT_H['street']); log('seat', json.dumps(seat, default=str))
            ST['mv'] = RB.Move(CLIP, H0, H1, seat=seat, face=(0, -1), start_shift=(0.0, 0.32))
        tt = max(0.0, t - LEAD); rep = RB.play_move(rt, ra, ST['mv'], tt)
        ra.p._rb_kind = 'move'; ra.p._rb_busy = ()
        if rep is not None:
            rep['seat_obj'] = (ST['mv'].seat or {}).get('obj')
            hz = (PS.hw(ra.p, 'upperleg01.L') + PS.hw(ra.p, 'upperleg01.R')) / 2; rep['hip_xyz'] = [round(x, 3) for x in hz]
        log('frame', int(round(t * 24)), json.dumps(rep))
ep.pose_hook = pose_hook
RB.install(ep, who=('-',))        # no still poses; only the after-kit-pass finger relax + fingertip clearance on the move
ep.run()
