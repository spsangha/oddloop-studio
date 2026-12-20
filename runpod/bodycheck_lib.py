"""Body check measurements (18 Dec 2026, measure only, fixes nothing). Works on any Human Generator rig + its meshes, in
the sandbox HG scene (fresh preset / our cast slot) and inside the kit scene (the grafted HG person, ep_bodycheck.py).
All numbers are world space, metres in, cm / mm / deg out. Used by hg_bodycheck.py and loop/kw/ep_bodycheck.py."""
import math, os, sys
import numpy as np
import bpy
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, '..', 'loop', 'kw'), os.environ.get('KW_LOOP', '')):
    if _p and os.path.isdir(_p) and _p not in sys.path: sys.path.insert(0, _p)
import posture_metrics as PM

FINGERS = ('index', 'middle', 'ring', 'pinky')
SIDES = 'LR'


def pb(rig, n): return rig.pose.bones.get(n)
def hw(rig, n): return rig.matrix_world @ rig.pose.bones[n].head
def tw(rig, n): return rig.matrix_world @ rig.pose.bones[n].tail
def wm(rig, n): return rig.matrix_world @ rig.pose.bones[n].matrix
def rest_h(rig, n): return rig.matrix_world @ rig.data.bones[n].head_local
def rest_t(rig, n): return rig.matrix_world @ rig.data.bones[n].tail_local
def a3(v): return np.array(v, float)
def r(x, n=1): return None if x is None else round(float(x), n)


def joints(rig, rest=False):
    H = rest_h if rest else hw
    J = {'spine_mid': H(rig, 'spine.002'), 'neck': H(rig, 'neck'), 'head': H(rig, 'head')}
    for s in SIDES:
        J.update({f'clav_{s}': H(rig, f'shoulder.{s}'), f'shoulder_{s}': H(rig, f'upper_arm.{s}'), f'elbow_{s}': H(rig, f'forearm.{s}'),
                  f'wrist_{s}': H(rig, f'hand.{s}'), f'hip_{s}': H(rig, f'thigh.{s}'), f'knee_{s}': H(rig, f'shin.{s}'),
                  f'ankle_{s}': H(rig, f'foot.{s}'), f'toe_{s}': H(rig, f'toe.{s}')})
    J = {k: a3(v) for k, v in J.items()}; J['pelvis'] = (J['hip_L'] + J['hip_R']) / 2
    return J


def body_frame(J):
    up = np.array([0., 0., 1.]); l = J['hip_L'] - J['hip_R']; l[2] = 0; l /= np.linalg.norm(l); f = np.cross(l, up); return f, l, up


# ---------------------------------------------------------------- meshes
def ev(o, masks=True):
    """evaluated world vertices + normals (+ polygons). masks=False: MASK modifiers off (full skin under clothes)."""
    mm = [m for m in o.modifiers if m.type == 'MASK']; old = [m.show_viewport for m in mm]
    if not masks:
        for m in mm: m.show_viewport = False
    ps = [m for m in o.modifiers if m.type == 'PARTICLE_SYSTEM']; po = [m.show_viewport for m in ps]
    for m in ps: m.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    n = len(me.vertices); co = np.empty(n * 3); nr = np.empty(n * 3)
    me.vertices.foreach_get('co', co); me.vertices.foreach_get('normal', nr)
    polys = [tuple(p.vertices) for p in me.polygons]
    # vertex groups survive only when the topology is unchanged (no mask / subsurf): map by index when counts match
    oe.to_mesh_clear()
    for m, v in zip(mm, old): m.show_viewport = v
    for m, v in zip(ps, po): m.show_viewport = v
    bpy.context.view_layer.update()
    W = np.array(o.matrix_world); co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
    nr = nr.reshape(-1, 3) @ W[:3, :3].T; nr /= np.maximum(1e-9, np.linalg.norm(nr, axis=1))[:, None]
    return co, nr, polys


def vg_weights(o, names):
    """(n,) max weight of the named vertex groups on the ORIGINAL mesh (use with masks=False evaluation, same topology)"""
    idx = {o.vertex_groups[n].index for n in names if n in o.vertex_groups}; w = np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in idx and g.weight > w[v.index]: w[v.index] = g.weight
    return w


def bvh(co, polys): return BVHTree.FromPolygons([V(c) for c in co], polys)


def signed(points, tree, near=0.04):
    """signed distance of points to the surface (+ = outside along the surface normal), NaN when no surface within `near`"""
    out = np.full(len(points), np.nan)
    for i, p in enumerate(points):
        hit = tree.find_nearest(V(p), near)
        if hit[0] is None: continue
        loc, n = hit[0], hit[1]; d = V(p) - loc; out[i] = d.length * (1 if d.dot(n) >= 0 else -1)
    return out


def body_obj(meshes): return next(o for o in meshes if o.name.startswith('HG_Body'))
def cloth_objs(meshes):
    return [o for o in meshes if o.type == 'MESH' and not o.name.startswith(('HG_Body', 'HG_Eyes', 'HG_Teeth', 'HG_TeethUpper', 'HG_TeethLower'))
            and not o.hide_render and len(o.data.vertices) > 50]


def is_shoe(o):
    n = o.name.lower(); return any(k in n for k in ('shoe', 'sneaker', 'boot', 'loafer', 'heel', 'sandal', 'footwear'))


# ---------------------------------------------------------------- clothes fit
def clothes_fit(meshes, sample=4000):
    """per garment: cloth-to-skin gap stats (skin with masks off), cloth verts under the skin (poke-through of skin),
    visible skin (masks on) poking out through the garment."""
    B = body_obj(meshes); bco, bnr, bpo = ev(B, masks=False); bt = bvh(bco, bpo)
    vco, _, _ = ev(B, masks=True)
    out = {}
    rng = np.random.default_rng(0)
    for o in cloth_objs(meshes):
        cco, cnr, cpo = ev(o); ct = bvh(cco, cpo)
        idx = rng.choice(len(cco), min(sample, len(cco)), replace=False)
        sd = signed(cco[idx], bt, near=0.15); ok = ~np.isnan(sd)
        s = sd[ok] * 1000
        vis = vco[rng.choice(len(vco), min(sample, len(vco)), replace=False)]
        so = signed(vis, ct, near=0.02)     # visible skin within 2 cm of this garment: outside it = poking through
        so = so[~np.isnan(so)] * 1000
        out[o.name.split('.')[0]] = dict(
            kind='shoe' if is_shoe(o) else 'cloth', n=int(ok.sum()),
            gap_med_mm=r(np.median(s)) if len(s) else None, gap_p95_mm=r(np.percentile(s, 95)) if len(s) else None,
            gap_p05_mm=r(np.percentile(s, 5)) if len(s) else None,
            cloth_under_skin_pct=r(100 * float((s < -1.0).mean()), 2) if len(s) else None,
            cloth_under_skin_max_mm=r(-s.min()) if len(s) and s.min() < 0 else 0.0,
            skin_through_pct=r(100 * float((so > 1.0).mean()), 2) if len(so) else 0.0,
            skin_through_max_mm=r(so.max()) if len(so) and so.max() > 0 else 0.0, skin_near=int(len(so)))
    return out


# ---------------------------------------------------------------- feet
def floor_z(rig, meshes, x, y, z0):
    """first surface below (x, y, z0) that is not the person; None = no scene floor (HG sandbox scene: floor z = 0)"""
    S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); mine = {o.name for o in meshes} | {rig.name}
    org = V((x, y, z0)); hide = []
    for _ in range(24):      # 0.2 mm steps past the person's own hits: a 1 mm step skipped a rug top level with the sole
        hit, loc, n, i, ob, M = S.ray_cast(dg, org, V((0, 0, -1)))
        if not hit: return None
        if ob.name in mine or ob.hide_render: org = loc - V((0, 0, 0.0002)); continue
        return loc.z
    return None


def feet(rig, meshes, J, floor=None):
    """per foot: shoe (or bare foot) sole pitch / roll vs the floor, sole gap to the floor (mm, - = sunk in)."""
    f, l, u = body_frame(J); out = {}
    shoes = [o for o in cloth_objs(meshes) if is_shoe(o)]
    pts = np.concatenate([ev(o)[0] for o in shoes]) if shoes else ev(body_obj(meshes), masks=False)[0]
    for s in SIDES:
        a = J[f'ankle_{s}']; t = J[f'toe_{s}']; fd = t - a; fd[2] = 0; fd /= max(1e-6, np.linalg.norm(fd)); sd = np.cross(u, fd)
        rel = pts - a; along = rel @ fd; side = rel @ sd
        m = (np.abs(side) < 0.07) & (along > -0.12) & (along < 0.25) & (pts[:, 2] < a[2] + 0.02)
        P = pts[m]
        if len(P) < 20: out[s] = None; continue
        al = (P - a) @ fd; sw = (P - a) @ sd; L0, L1 = np.percentile(al, 3), np.percentile(al, 97); W0, W1 = np.percentile(sw, 5), np.percentile(sw, 95)
        z = P[:, 2]; low = lambda mk: float(np.percentile(z[mk], 2)) if mk.sum() > 5 else float(z.min())
        heel = low(al < L0 + 0.3 * (L1 - L0)); toe = low(al > L1 - 0.3 * (L1 - L0)); inn = low(sw < W0 + 0.4 * (W1 - W0)); outr = low(sw > W1 - 0.4 * (W1 - W0))
        fz = floor if floor is not None else floor_z(rig, meshes, float(a[0]), float(a[1]), float(a[2]) + 0.05)
        sole = float(np.percentile(z, 1))
        out[s] = dict(pitch_deg=r(math.degrees(math.atan2(toe - heel, 0.7 * (L1 - L0)))), roll_deg=r(math.degrees(math.atan2(outr - inn, 0.6 * (W1 - W0)))),
                      sole_gap_mm=r(1000 * (sole - fz)) if fz is not None else None, floor_z=r(fz, 3) if fz is not None else None,
                      heel_gap_mm=r(1000 * (heel - fz)) if fz is not None else None, toe_gap_mm=r(1000 * (toe - fz)) if fz is not None else None)
    return out


# ---------------------------------------------------------------- arms through torso, elbow gap
TORSO = ('spine', 'spine.001', 'spine.002', 'spine.003', 'pelvis.L', 'pelvis.R', 'breast.L', 'breast.R')
def arms_torso(rig, meshes, J):
    B = body_obj(meshes); co, nr, po = ev(B, masks=False)
    if len(co) != len(B.data.vertices): return None
    wt = vg_weights(B, TORSO); keep = wt > 0.6
    tpo = [p for p in po if all(keep[i] for i in p)]; tt = bvh(co, tpo)
    out = {}
    for s in SIDES:
        wa = vg_weights(B, (f'upper_arm.{s}', f'forearm.{s}', f'hand.{s}') + tuple(f'f_{f}.0{j}.{s}' for f in FINGERS for j in (1, 2, 3)))
        P = co[wa > 0.6]
        sd = signed(P, tt, near=0.06); ins = sd[~np.isnan(sd)]
        e = J[f'elbow_{s}']; hit = tt.find_nearest(V(e), 0.5)
        gap = None
        if hit[0] is not None:
            d = V(e) - hit[0]; gap = 100 * d.length * (1 if d.dot(hit[1]) >= 0 else -1)
        out[s] = dict(arm_in_torso_verts=int((ins < -0.003).sum()), arm_in_torso_max_mm=r(-1000 * ins.min()) if len(ins) and ins.min() < 0 else 0.0,
                      elbow_to_torso_cm=r(gap))
    return out


# ---------------------------------------------------------------- props
def props_contact(rig, meshes, side='R', radius=0.18):
    """small non-person meshes near the hand: finger/palm skin inside the prop (mm), nearest pad gap (mm)"""
    B = body_obj(meshes); co, nr, po = ev(B, masks=False)
    if len(co) != len(B.data.vertices): return None
    wh = vg_weights(B, (f'hand.{side}',) + tuple(f'palm.0{i}.{side}' for i in (1, 2, 3, 4)) + tuple(f'f_{f}.0{j}.{side}' for f in FINGERS for j in (1, 2, 3)) + tuple(f'thumb.0{j}.{side}' for j in (1, 2, 3)))
    H = co[wh > 0.5]; hc = H.mean(0); mine = {o.name for o in meshes}; out = {}
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.name in mine or o.hide_render or o.name.startswith('HG_'): continue
        bb = [o.matrix_world @ V(c) for c in o.bound_box]; c = sum(bb, V()) / 8; rad = max((b - c).length for b in bb)
        if rad > 0.3 or (c - V(hc)).length > radius + rad: continue
        pco, _, ppo = ev(o)
        if not ppo: continue
        sd = signed(H, bvh(pco, ppo), near=0.05); sd = sd[~np.isnan(sd)]
        if not len(sd): continue
        out[o.name] = dict(skin_in_prop_verts=int((sd < -0.001).sum()), skin_in_prop_max_mm=r(-1000 * sd.min()) if sd.min() < 0 else 0.0,
                           nearest_gap_mm=r(1000 * sd[sd >= 0].min()) if (sd >= 0).any() else None, n_near=int(len(sd)))
    return out


# ---------------------------------------------------------------- hands / wrist / fingers
def _ang(u, v): u, v = V(u).normalized(), V(v).normalized(); return math.degrees(math.acos(max(-1, min(1, u.dot(v)))))


def swing_twist_deg(Rrel, axis=V((0, 1, 0))):
    q = Rrel.to_quaternion(); p = V((q.x, q.y, q.z)).dot(axis) * axis
    tq = V((p.x, p.y, p.z)); w = q.w; n = math.sqrt(w * w + tq.length_squared)
    if n < 1e-9: return 0.0
    ang = 2 * math.degrees(math.atan2(tq.dot(axis) / n, w / n))
    return (ang + 180) % 360 - 180


def hands(rig):
    out = {}
    for s in SIDES:
        Fp = wm(rig, f'forearm.{s}').to_3x3().normalized(); Hp = wm(rig, f'hand.{s}').to_3x3().normalized()
        Fr = (rig.matrix_world.to_3x3() @ rig.data.bones[f'forearm.{s}'].matrix_local.to_3x3()).normalized()
        Hr = (rig.matrix_world.to_3x3() @ rig.data.bones[f'hand.{s}'].matrix_local.to_3x3()).normalized()
        tw_pose = swing_twist_deg(Fp.inverted() @ Hp); tw_rest = swing_twist_deg(Fr.inverted() @ Hr)
        fy = Fp.col[1]; hy = Hp.col[1]; hz = Hp.col[2]; hx = Hp.col[0]
        flex = math.degrees(math.atan2(fy.dot(hz) * -1, fy.dot(hy)))      # sign is rig-specific; magnitude matters
        dev = math.degrees(math.atan2(fy.dot(hx), fy.dot(hy)))
        flexr = math.degrees(math.atan2(Fr.col[1].dot(Hr.col[2]) * -1, Fr.col[1].dot(Hr.col[1]))); devr = math.degrees(math.atan2(Fr.col[1].dot(Hr.col[0]), Fr.col[1].dot(Hr.col[1])))
        # finger spread: angle between index and pinky proximal bones projected on the palm plane
        n_ = Hp.col[2]
        def proj(b):
            d = tw(rig, b) - hw(rig, b); return d - n_ * d.dot(n_)
        spread = _ang(proj(f'f_index.01.{s}'), proj(f'f_pinky.01.{s}'))
        def proj_r(b):
            d = rest_t(rig, b) - rest_h(rig, b); nn = Hr.col[2]; return d - nn * d.dot(nn)
        spread_r = _ang(proj_r(f'f_index.01.{s}'), proj_r(f'f_pinky.01.{s}'))
        curls = {}
        for f in FINGERS:
            mcp = _ang(tw(rig, f'palm.0{FINGERS.index(f) + 1}.{s}') - hw(rig, f'palm.0{FINGERS.index(f) + 1}.{s}'), tw(rig, f'f_{f}.01.{s}') - hw(rig, f'f_{f}.01.{s}'))
            pip = _ang(tw(rig, f'f_{f}.01.{s}') - hw(rig, f'f_{f}.01.{s}'), tw(rig, f'f_{f}.02.{s}') - hw(rig, f'f_{f}.02.{s}'))
            dip = _ang(tw(rig, f'f_{f}.02.{s}') - hw(rig, f'f_{f}.02.{s}'), tw(rig, f'f_{f}.03.{s}') - hw(rig, f'f_{f}.03.{s}'))
            curls[f] = (r(mcp), r(pip), r(dip))
        out[s] = dict(wrist_twist_deg=r(tw_pose - tw_rest), wrist_flex_deg=r(flex - flexr), wrist_dev_deg=r(dev - devr),
                      finger_spread_deg=r(spread), finger_spread_rest_deg=r(spread_r), curls=curls)
    return out


def head_neck(rig, J):
    f, l, u = body_frame(J); Hm = wm(rig, 'head').to_3x3().normalized()
    x = a3(Hm.col[0]); roll = math.degrees(math.asin(max(-1, min(1, float(x @ u)))))
    hy = a3(Hm.col[1]); pitch = math.degrees(math.atan2(float(hy @ f), float(hy @ u)))
    return dict(head_tilt_lat_deg=r(roll), head_pitch_fwd_deg=r(pitch))


def posture(rig, J):
    m = PM.metrics(J); f, l, u = body_frame(J)
    m['shoulder_level_cm'] = r(100 * abs(J['shoulder_L'][2] - J['shoulder_R'][2]))
    m['shoulder_height_cm'] = r(100 * (J['shoulder_L'][2] + J['shoulder_R'][2]) / 2)
    m['shoulder_width_cm'] = r(100 * np.linalg.norm(J['shoulder_L'] - J['shoulder_R']))
    tr = J['neck'] - J['pelvis']
    for s in SIDES:
        th = J[f'knee_{s}'] - J[f'hip_{s}']; sh = J[f'ankle_{s}'] - J[f'knee_{s}']
        m[f'hip_angle_deg_{s}'] = r(_ang(tr, th)); m[f'knee_angle_deg_{s}'] = r(180 - _ang(th, sh))
        m[f'elbow_flex_deg_{s}'] = r(180 - PM._ang(J[f'shoulder_{s}'], J[f'elbow_{s}'], J[f'wrist_{s}']))
    m.update(head_neck(rig, J))
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in m.items()}


# ---------------------------------------------------------------- parts (eyes, teeth) relative to the head bone
def parts_local(rig, meshes, rest=False):
    Hm = (rig.matrix_world @ (rig.data.bones['head'].matrix_local if rest else rig.pose.bones['head'].matrix)); Hi = Hm.inverted()
    sc = Hm.to_scale()[0]
    out = {}
    for o in meshes:
        if not o.name.startswith(('HG_Eyes', 'HG_Teeth')): continue
        co = ev(o)[0]; c = co.mean(0); lc = Hi @ V(c)
        out[o.name.split('.')[0]] = [round(100 * x * sc, 2) for x in lc]     # cm in head-bone axes (scaled back to world size)
    return out


def bone_lengths(rig, rest=False):
    H, T = (rest_h, rest_t) if rest else (hw, tw)
    return {b.name: (H(rig, b.name) - T(rig, b.name)).length for b in rig.data.bones if b.use_deform or b.name in ('head', 'neck')}


def measure_scene(rig, meshes, pose='', extra=None, floor=None, fit=True):
    bpy.context.view_layer.update()
    J = joints(rig); res = dict(pose=pose, extra=extra or {})
    res['joints_cm'] = {k: [round(100 * x, 2) for x in v] for k, v in J.items()}
    res['posture'] = posture(rig, J)
    res['hands'] = hands(rig)
    res['feet'] = feet(rig, meshes, J, floor=floor)
    try: res['arms_torso'] = arms_torso(rig, meshes, J)
    except Exception as e: res['arms_torso'] = dict(error=repr(e))
    try: res['props'] = props_contact(rig, meshes, 'R')
    except Exception as e: res['props'] = dict(error=repr(e))
    if fit: res['clothes'] = clothes_fit(meshes)
    res['parts_head_cm'] = parts_local(rig, meshes)
    res['bone_len_cm'] = {k: round(100 * v, 2) for k, v in bone_lengths(rig).items()}
    res['rig_scale'] = round(rig.matrix_world.to_scale()[0], 4)
    return res


# ---------------------------------------------------------------- rest build (Part A)
PROP = dict(shoulder_width=('upper_arm.L', 'upper_arm.R'), upper_arm_L=('upper_arm.L', 'forearm.L'), upper_arm_R=('upper_arm.R', 'forearm.R'),
            forearm_L=('forearm.L', 'hand.L'), forearm_R=('forearm.R', 'hand.R'), thigh_L=('thigh.L', 'shin.L'), thigh_R=('thigh.R', 'shin.R'),
            shin_L=('shin.L', 'foot.L'), shin_R=('shin.R', 'foot.R'), neck=('neck', 'head'), hip_width=('thigh.L', 'thigh.R'), torso=('spine', 'neck'))


def rest_build(rig, meshes):
    """bones (rest, world cm), proportions (cm), mesh sizes from the rest-pose skin"""
    out = dict(bones={b.name: dict(h=[round(100 * x, 2) for x in rest_h(rig, b.name)], t=[round(100 * x, 2) for x in rest_t(rig, b.name)]) for b in rig.data.bones})
    P = {k: 100 * (rest_h(rig, a) - rest_h(rig, b)).length for k, (a, b) in PROP.items()}
    for s in SIDES:
        P[f'hand_{s}'] = 100 * (rest_t(rig, f'f_middle.03.{s}') - rest_h(rig, f'hand.{s}')).length
    old = rig.data.pose_position; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    B = body_obj(meshes); co, nr, po = ev(B, masks=False)
    P['height'] = 100 * float(co[:, 2].max() - co[:, 2].min())
    wh = vg_weights(B, ('head', 'Head')) if len(co) == len(B.data.vertices) else None
    if wh is not None:
        Hd = co[wh > 0.5]; P['head_height'] = 100 * float(Hd[:, 2].max() - Hd[:, 2].min()); P['head_width'] = 100 * float(Hd[:, 0].max() - Hd[:, 0].min())
        P['head_depth'] = 100 * float(Hd[:, 1].max() - Hd[:, 1].min())
        for s in SIDES:
            wf = vg_weights(B, (f'foot.{s}', f'toe.{s}', f'heel.{s}')); F = co[wf > 0.4]
            P[f'foot_{s}'] = 100 * float(F[:, 1].max() - F[:, 1].min()) if len(F) else None
    out['skin_rest'] = co; out['parts_rest_cm'] = parts_local(rig, meshes, rest=True)
    out['clothes_rest'] = clothes_fit(meshes)
    rig.data.pose_position = old; bpy.context.view_layer.update()
    out['prop_cm'] = {k: (round(v, 2) if v is not None else None) for k, v in P.items()}
    return out
