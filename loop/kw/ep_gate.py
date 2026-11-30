"""KW_REAL merge gate (dev only, NEVER published). Run through render_kw as stills, cast=cast-v1.3, real='' :

    render_kw episode=ep_gate heads=humgen cast=cast-v1.3 only=1,2,3

Each 'still' number is a job (one shard each); this parent runs child blenders and renames their frames:
  1  regression: ep_yawnjaw control frames on main (git worktree) and on this branch, KW_REAL off and the v1.2 look
     (no true-res maps, no drape) -> reg_main_fNNNN / reg_branch_fNNNN + 'Saved-gate CONTROL ... mean abs diff' lines
  2  proof: ep_castcmp tiles (Ben + Maya stand / seated / face) with KW_REAL=1 and the full v1.3 cast -> cmp_fNNNN
  3  preview: ep_yawnjaw frames with KW_REAL=1 and the full v1.3 cast -> yawn_fNNNN
Full child logs go to frames/log_<job>.txt (artifact).
"""
import os, sys, glob, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
import bpy
import numpy as np

out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'frames'; os.makedirs(out, exist_ok=True)
JOBS = [int(x) for x in os.environ.get('ONLY', '1,2,3').split(',') if x.strip()]
CONTROL = os.environ.get('KW_GATE_CONTROL', '80,358')
CMP = '9,27,45,63,81,99,117,135,153,171,189,207'
YAWN = os.environ.get('KW_GATE_YAWN', '11,34,80,165,250,358,518')
OFF = ('KW_REAL', 'KW_REAL_FACE', 'KW_REAL_BODY', 'KW_REAL_BP3D', 'KW_HG_TEX', 'KW_HG_DRAPE', 'ONLY')
say = lambda *a: print('Saved-gate ' + ' '.join(str(x) for x in a), flush=True)


def child(tag, ep, only, extra, log):
    tmp = f'/tmp/gate_{tag}'; shutil.rmtree(tmp, ignore_errors=True)
    env = {k: v for k, v in os.environ.items() if k not in OFF}; env.update(extra); env['ONLY'] = only
    r = subprocess.run([bpy.app.binary_path, '-b', '-P', ep, '--', tmp, '0', '1'], env=env, cwd=os.path.dirname(ep),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log.write(f'===== {tag} {ep} ONLY={only} extra={extra} exit {r.returncode}\n' + r.stdout + '\n'); log.flush()
    for ln in r.stdout.splitlines():
        if any(k in ln for k in ('Error', 'Traceback', 'KW_REAL', 'KWRF cornea', 'humgen ', 'failed')) and len(ln) < 400: print(f'[{tag}] {ln}', flush=True)
    n = 0
    for f in sorted(glob.glob(os.path.join(tmp, 'f*.png'))):
        shutil.move(f, os.path.join(out, f'{tag}_{os.path.basename(f)}')); n += 1
    say(tag, 'exit', r.returncode, 'frames', n, '/', len(only.split(',')))
    return r.returncode


def px(path):
    im = bpy.data.images.load(path); w, h = im.size; a = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im); return a.reshape(h, w, 4)[..., :3] * 255.0


for job in JOBS:
    with open(os.path.join(out, f'log_{job}.txt'), 'w') as log:
        if job == 1:
            wt = '/tmp/kwmain'
            subprocess.run(['git', '-C', ROOT, 'fetch', '-q', '--depth', '1', 'origin', 'main'], check=True)
            subprocess.run(['git', '-C', ROOT, 'worktree', 'add', '-f', '--detach', wt, 'FETCH_HEAD'], check=True, stdout=subprocess.DEVNULL)
            sha = subprocess.run(['git', '-C', wt, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
            say('main worktree at', sha)
            child('reg_main', os.path.join(wt, 'loop', 'kw', 'ep_yawnjaw.py'), CONTROL, {}, log)
            child('reg_branch', os.path.join(HERE, 'ep_yawnjaw.py'), CONTROL, {}, log)
            for f in CONTROL.split(','):
                a, b = (os.path.join(out, f'reg_{t}_f{int(f):04d}.png') for t in ('main', 'branch'))
                if not (os.path.exists(a) and os.path.exists(b)): say('CONTROL', f, 'MISSING'); continue
                d = np.abs(px(a) - px(b))
                say(f'CONTROL frame {f}: mean abs diff {d.mean():.4f} /255, 99th pct {np.percentile(d, 99):.2f}, max {d.max():.1f}, '
                    f'pixels >1/255: {(d.max(axis=2) > 1.0).mean() * 100:.3f} %')
        elif job == 2:
            child('cmp', os.path.join(HERE, 'ep_castcmp.py'), CMP, {'KW_REAL': '1'} | {k: os.environ[k] for k in ('KW_HG_TEX', 'KW_HG_DRAPE') if k in os.environ}, log)
        elif job == 3:
            child('yawn', os.path.join(HERE, 'ep_yawnjaw.py'), YAWN, {'KW_REAL': '1'} | {k: os.environ[k] for k in ('KW_HG_TEX', 'KW_HG_DRAPE') if k in os.environ}, log)
sys.exit(0)
