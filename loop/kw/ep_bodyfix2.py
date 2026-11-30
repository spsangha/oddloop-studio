"""(round 2) Ben body realism test (test branch only, never published): the same 5 stills rendered twice, 'now' (kit as is) and 'fixed'
(load-time changes on the in-memory copy only; the cast .blend is never saved, no cast data is written to the repo).

    ONLY=9,27,45,63,81 KW_HEADS=humgen blender -b -P loop/kw/ep_bodyfix.py -- frames 0 1
    -> frames/now_fNNNN.png and frames/fixed_fNNNN.png (the parent runs two child blenders)

Tiles: standing front, standing three-quarter, seated front, seated three-quarter, right hand close.
Prints 'Saved-diag' (shape keys, modifiers, shoe material) and 'Saved-meas' (body ratios) lines for the notes.
"""
import sys, os, json, math, subprocess, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
MODE = os.environ.get('KW_BF_MODE')
log = lambda *a: print('Saved-' + ' '.join(str(x) for x in a), flush=True)

if MODE is None:      # ---------- parent: two child renders
    import bpy
    out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'frames'; os.makedirs(out, exist_ok=True)
    ALL = [int(x) for x in os.environ.get('ONLY', '').split(',') if x.strip()]
    for m in ('now', 'fixed', 'teeA', 'teeB'):
        mine = ALL if m in ('now', 'fixed') else [f for f in ALL if f == 63]
        if not mine: continue
        tmp = f'/tmp/bf_{m}'; shutil.rmtree(tmp, ignore_errors=True)
        env = dict(os.environ, KW_BF_MODE=m, KW_NOCHECK='1', ONLY=','.join(map(str, mine)))
        r = subprocess.run([bpy.app.binary_path, '-b', '-P', os.path.abspath(__file__), '--', tmp, '0', '1'], env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for ln in r.stdout.splitlines():
            if any(k in ln for k in ('Saved-', 'Error', 'Traceback', 'line ', 'humgen fit')) or ln.startswith('frame '): print(f'[{m}] {ln}'[:3000], flush=True)
        for f in glob.glob(os.path.join(tmp, 'f*.png')): shutil.move(f, os.path.join(out, f'{m}_{os.path.basename(f)}'))
        print(f'Saved-run {m} exit {r.returncode}', flush=True)
    sys.exit(0)

import kwkit as KW
SHOT = 0.75
ep = KW.Episode('ep_bodyfix2', voice_lines=["Body test."], duration=8 * SHOT + 0.1)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
st = KW.pose('stand', at='stand', face='calm')
TILES = [('stand_front', 'street', st, KW.cam.wide(ben, side=0, push=0.0)),
         ('stand_3q', 'street', st, KW.cam.wide(ben, side=35, push=0.0)),
         ('stand_side', 'street', st, KW.cam.wide(ben, side=90, push=0.0)),
         ('sit_front', 'hospital', KW.pose('sit', at='bed_sit', face='calm'), KW.cam.medium(ben, side=0, push=0.0)),
         ('sit_3q', 'hospital', KW.pose('sit', at='bed_sit', face='calm'), KW.cam.medium(ben, side=35, push=0.0)),
         ('sit_side', 'hospital', KW.pose('sit', at='bed_sit', face='calm'), KW.cam.wide(ben, side=90, push=0.0)),
         ('hand_r', 'street', st, KW.cam.part(ben, 'wrist_r', push=0.0, aim_dz=-0.10, dist=0.62, fstop=5.6, front=True, side=-40)),
         ('foot_r', 'street', st, KW.cam.part(ben, 'foot_r', push=0.0))]
for i, (nm, set_, pose_, cam_) in enumerate(TILES):
    ep.shot(round(i * SHOT, 3), nm, set=set_, cast={ben: pose_}, cam=cam_)

import bpy, bmesh, numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
import heads_hg as HGH, kwrun

import bodyfix_lib as BF
from bodyfix_lib import RELAX, THUMB, diag
import posture_solve as PS, posture_metrics as PMX, tee_variants as TV
FIXED = MODE in ('fixed', 'teeA', 'teeB')


_graft = HGH.graft
def graft(kr, ra, role):
    G = _graft(kr, ra, role)
    if G is not None:
        diag(G); TV.mat_diag(next((o for o in G.meshes if 'SHIRT' in o.name.upper()), G.body))
        if FIXED:
            BF.WRAP = None; BF.AVG = 0.0
            BF.fix_build(ra.p, G)      # AVG 0 / WRAP off: shoe colour only
            if MODE == 'fixed': TV.fold_tee(G)
            if MODE == 'teeB':
                try: TV.stock_top(G)
                except Exception as e: log('stock top failed', repr(e))
    return G
HGH.graft = graft


REP = {}
def pose_hook(rt, t):
    if not FIXED: return
    shot = rt.ep.shot_at(t).name
    busy = {(j[0].p.name, j[1]) for j in getattr(rt, '_hand_jobs', []) if j[4] not in ('relaxed', 'open')}
    for ra in rt.actors.values():
        p = ra.p; G = getattr(p, 'hg', None)
        if G is None: continue
        PS.undo_offset(p)
        if not hasattr(p, '_bf_C'):
            p._bf_C = PS.Contact(G)
            log('diag mh constraints', {b.name: [c.type for c in b.constraints] for b in p.rig.pose.bones if b.constraints and any(k in b.name for k in ('arm', 'leg', 'foot', 'wrist', 'spine', 'neck'))})
        for side in 'LR':
            if (p.name, side) in busy: continue
            sg = -1 if side == 'L' else 1
            for f, ang in RELAX.items():
                for j in (1, 2, 3): p.rot(f'finger{f}-{j}.{side}', (ang[j - 1], 0, 0))
            for j in (1, 2, 3):
                a_ = THUMB[j - 1]; p.rot(f'finger1-{j}.{side}', (a_[0], a_[1] * sg, a_[2] * sg))
        bpy.context.view_layer.update()
        rep = {}
        try:
            if shot.startswith('sit'): PS.sit(p, G, p._bf_C, rep)
            else: PS.stand(p, G, p._bf_C, rep)
        except Exception as e:
            import traceback; log('posture failed', shot, repr(e), traceback.format_exc()[-600:].replace(chr(10), ' | '))
        PS.done(p); REP[shot] = rep
        log('posture', MODE, shot, json.dumps(rep))
ep.pose_hook = pose_hook


def local(p):
    return p.rig.matrix_world.inverted()


def toe_out(p, side):
    G = getattr(p, 'hg', None)
    if G is None: return None
    Mi = local(p); W = G.rig.matrix_world
    a = Mi @ (W @ G.rig.pose.bones[f'foot.{side}'].head); b = Mi @ (W @ G.rig.pose.bones[f'toe.{side}'].head)
    fs = fwd_sign(p); ls = left_sign(p)
    d = b - a; out = d.x * ls * (1 if side == 'L' else -1); fw = d.y * fs
    return math.degrees(math.atan2(out, fw))


def fwd_sign(p):
    G = p.hg; Mi = local(p); W = G.rig.matrix_world
    e = Mi @ (W @ G.rig.pose.bones['eyeball.L'].head); h = Mi @ (W @ G.rig.pose.bones['head'].head)
    return 1 if e.y > h.y else -1


def left_sign(p):
    G = p.hg; Mi = local(p); W = G.rig.matrix_world
    return 1 if (Mi @ (W @ G.rig.pose.bones['thigh.L'].head)).x > (Mi @ (W @ G.rig.pose.bones['thigh.R'].head)).x else -1


REAL = dict(src='ANSUR II (2012 US Army survey, Gordon et al. 2014) 50th percentile men, via NCSU Ergonomics Center summary table',
            stature_cm=175.5, biacromial=41.5 / 175.5, bideltoid=50.9 / 175.5, chest_depth=25.3 / 175.5, hand_len=19.3 / 175.5,
            foot_len=27.1 / 175.5, head_h='~0.13 (artists canon 1/7.5; not in ANSUR)')


def measure(rt, t):
    shot = rt.ep.shot_at(t).name
    if shot not in ('stand_front', 'sit_front'): return
    for ra in rt.actors.values():
        p = ra.p; G = getattr(p, 'hg', None)
        if G is None: continue
        pm = PMX.metrics(PS.joints(p)); log('posture metrics', MODE, shot, json.dumps(pm))
        if not hasattr(p, '_bf_Cm'): p._bf_Cm = PS.Contact(G)
        gp = {s_: p._bf_Cm.measure(s_, 'hand') for s_ in 'LR'}
        log('hand gap', MODE, shot, json.dumps({s_: (round(100 * g_, 1) if g_ is not None else None, n_) for s_, (g_, n_) in gp.items()}))
        if shot != 'stand_front': continue
        BF.masks(G, False); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get(); Mi = np.array(local(p))
        def loc(w): return w @ Mi[:3, :3].T + Mi[:3, 3]
        B = loc(HGH._verts_world(G.body, dg)); fs = fwd_sign(p)
        W = G.rig.matrix_world; L_ = lambda b: np.array(local(p) @ (W @ G.rig.pose.bones[b].head))
        sz = max(L_('upper_arm.L')[2], L_('upper_arm.R')[2]); zmin, zmax = B[:, 2].min(), B[:, 2].max(); H = zmax - zmin
        cx = (L_('upper_arm.L')[0] + L_('upper_arm.R')[0]) / 2
        acro = B[(B[:, 2] > sz - 0.005) & (B[:, 2] < sz + 0.04) & (np.abs(B[:, 1] - L_('upper_arm.L')[1]) < 0.05)]
        delt = B[(B[:, 2] > sz - 0.10) & (B[:, 2] < sz - 0.02)]
        chest = B[(np.abs(B[:, 0] - cx) < 0.08) & (B[:, 2] > sz - 0.20) & (B[:, 2] < sz - 0.10)]
        prof = B[np.abs(B[:, 0] - cx) < 0.012]
        nk = prof[np.abs(prof[:, 2] - (sz + 0.07)) < 0.01]; yn = (nk[:, 1] * fs).max() if len(nk) else None
        chin = prof[(prof[:, 2] > sz + 0.03) & (prof[:, 1] * fs > yn + 0.03)] if yn is not None else prof[:0]
        side = left_sign(p)
        foot = B[(B[:, 2] < zmin + 0.10) & ((B[:, 0] - cx) * side > 0.02)]
        shoe = next((o for o in G.meshes if any(k in o.name.upper() for k in ('SHOE', 'SNEAKER'))), None)
        S = loc(HGH._verts_world(shoe, dg)) if shoe else None
        shoeL = S[(S[:, 0] - cx) * side > 0.02] if S is not None else None
        rw = G.rest_world
        RB = G.rig.pose.bones; Wg = G.rig.matrix_world
        hand = (Wg @ RB['f_middle.01.R'].head - Wg @ RB['hand.R'].head).length + sum((Wg @ RB[f'f_middle.0{k}.R'].tail - Wg @ RB[f'f_middle.0{k}.R'].head).length for k in (1, 2, 3))
        m = dict(stature_cm=round(100 * H, 1), biacromial=round(float(np.ptp(acro[:, 0])) / H, 3) if len(acro) else None,
                 bideltoid=round(float(np.ptp(delt[:, 0])) / H, 3), chest_depth=round(float(np.ptp(chest[:, 1])) / H, 3),
                 hand_len=round(hand / H, 3) if hand else None, foot_len=round(float(np.ptp(foot[:, 1])) / H, 3) if len(foot) else None,
                 shoe_over_foot=round(float(np.ptp(shoeL[:, 1])) / float(np.ptp(foot[:, 1])), 3) if shoeL is not None and len(foot) else None,
                 head_h=round(float(zmax - chin[:, 2].min()) / H, 3) if len(chin) else None,
                 toe_out_deg={s: round(toe_out(p, s), 1) for s in 'LR'},
                 shoe_min_z_mm=round(1000 * float(S[:, 2].min()), 1) if S is not None else None)
        tee = next((o for o in G.meshes if 'SHIRT' in o.name.upper()), None)
        if tee is not None:
            T = loc(HGH._verts_world(tee, dg))
            bt = BVHTree.FromPolygons([V(x) for x in B], [list(pl.vertices) for pl in G.body.data.polygons])
            sel = T[(np.abs(T[:, 0] - cx) > 0.12) & (T[:, 2] > sz - 0.12) & (T[:, 2] < sz + 0.04)]
            d = [bt.find_nearest(V(x))[3] for x in sel]; d = [x for x in d if x is not None]
            pen = sum(1 for x in sel if (lambda q: q[0] is not None and (V(x) - q[0]).dot(q[1]) < 0)(bt.find_nearest(V(x))))
            m['tee_delt_standoff_mm'] = dict(median=round(1000 * float(np.median(d)), 1), p95=round(1000 * float(np.percentile(d, 95)), 1),
                                            max=round(1000 * float(np.max(d)), 1), inside_body=pen, n=len(sel))
            tw_ = float(np.ptp(T[(T[:, 2] > sz - 0.10) & (T[:, 2] < sz - 0.02)][:, 0])); m['tee_over_body_width'] = round(tw_ / float(np.ptp(delt[:, 0])), 3)
        # finger thickness: middle finger at the PIP (f_middle.02 head), body verts within 1.2 cm of the joint
        try:
            jb = G.rig.pose.bones['f_middle.02.R']; j = np.array(local(p) @ (W @ jb.head)); ax_ = np.array(local(p).to_3x3() @ (W.to_3x3() @ (jb.tail - jb.head))).ravel(); ax_ /= np.linalg.norm(ax_)
            near = B[np.linalg.norm(B - j, axis=1) < 0.012]; r_ = near - j; r_ = r_ - np.outer(r_ @ ax_, ax_)
            m['middle_finger_width_mm'] = round(2000 * float(np.percentile(np.linalg.norm(r_, axis=1), 90)), 1)
        except Exception as e: m['middle_finger_width_mm'] = repr(e)[:60]
        BF.masks(G, True); bpy.context.view_layer.update()
        log('meas', MODE, p.name, json.dumps(m)); log('meas real', json.dumps(REAL))


_upd = kwrun.Runtime.update
def update(self, t):
    r = _upd(self, t)
    bpy.context.view_layer.update()
    if FIXED:
        for ra in self.actors.values():           # re-ground after hg.frame (attempt 1: shoe ended 14 mm under the floor)
            G = getattr(ra.p, 'hg', None)
            if G is None or self.ep.shot_at(t).name.startswith('sit'): continue
            r2 = {}; PS.ground(ra.p, G, r2); PS.done(ra.p); bpy.context.view_layer.update(); log('reground', ra.p.name, json.dumps(r2))
    try: measure(self, t)
    except Exception as e: log('meas failed', repr(e))
    return r
kwrun.Runtime.update = update

ep.run()
