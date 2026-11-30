"""Load-time posture/proportion fixes on a kit Person (MakeHuman rig driving the HG body). Test branch only.

Targets come from _rt/posture_real.json (HOLD + ACCAD still standing / seated frames, per-subject averages; see posture_metrics).
Everything is a world-space re-aim of MakeHuman bones after the kit pose (pose_hook), so the HG bones follow via kw_follow.
"""
import os, json, math
import numpy as np
import bpy
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.kdtree import KDTree
import posture_metrics as PM

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = json.load(open(os.path.join(HERE, '_rt', 'posture_real.json')))
HAND_K, FOOT_K = 1.12, 1.08
TOE_OUT = 8.0
UP = V((0, 0, 1))
log = lambda *a: print('Saved-' + ' '.join(str(x) for x in a), flush=True)


def upd(): bpy.context.view_layer.update()
def A(p): return p.rig.matrix_world
def hw(p, b): return A(p) @ p.pb(b).head
def tw(p, b): return A(p) @ p.pb(b).tail


def rot_about(p, b, R3, piv):
    pb = p.pb(b); Aw = A(p)
    M = Matrix.Translation(piv) @ R3.to_4x4() @ Matrix.Translation(-piv)
    pb.matrix = Aw.inverted() @ M @ Aw @ pb.matrix; upd()


def aim(p, b, get_end, T, it=3):
    """rotate bone b about its head so the point get_end() moves onto T (minimal rotation)"""
    for _ in range(it):
        h = hw(p, b); c = get_end() - h; t = T - h
        if c.length < 1e-6 or t.length < 1e-6: return
        q = c.rotation_difference(t)
        if abs(q.angle) < 1e-4: return
        rot_about(p, b, q.to_matrix(), h)


def frame_of(p):
    l = hw(p, 'upperleg01.L') - hw(p, 'upperleg01.R'); l.z = 0; l.normalize()
    f = l.cross(UP).normalized(); return f, l


def world_dir(d, f, l, side='L'):
    d = list(d)
    if side == 'R': d[1] = -d[1]
    v = f * d[0] + l * d[1] + UP * d[2]; return v.normalized()


def joints(p):
    J = {'spine_mid': hw(p, 'spine03'), 'neck': hw(p, 'neck01'), 'head': hw(p, 'head')}
    for s in 'LR':
        J.update({f'clav_{s}': hw(p, f'clavicle.{s}'), f'shoulder_{s}': hw(p, f'upperarm01.{s}'), f'elbow_{s}': hw(p, f'lowerarm01.{s}'),
                  f'wrist_{s}': hw(p, f'wrist.{s}'), f'hip_{s}': hw(p, f'upperleg01.{s}'), f'knee_{s}': hw(p, f'lowerleg01.{s}'),
                  f'ankle_{s}': hw(p, f'foot.{s}'), f'toe_{s}': (hw(p, f'toe2-1.{s}') + hw(p, f'toe3-1.{s}')) / 2})
    J['pelvis'] = (J['hip_L'] + J['hip_R']) / 2
    return {k: np.array(v) for k, v in J.items()}


# ---------- mesh helpers (HG)
def ev(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    n = len(me.vertices); co = np.empty(n * 3); nr = np.empty(n * 3)
    me.vertices.foreach_get('co', co); me.vertices.foreach_get('normal', nr); oe.to_mesh_clear()
    W = np.array(o.matrix_world); co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
    nr = nr.reshape(-1, 3) @ W[:3, :3].T; nr /= np.maximum(1e-9, np.linalg.norm(nr, axis=1))[:, None]
    return co, nr


def masks(G, on):
    for m in G.body.modifiers:
        if m.type == 'MASK': m.show_viewport = on


def vg_idx(o, pred, wmin=0.3):
    gi = {g.index for g in o.vertex_groups if pred(g.name)}
    return np.array([v.index for v in o.data.vertices if any(g.group in gi and g.weight > wmin for g in v.groups)], dtype=int)


def piece(G, tag):
    return next((o for o in G.meshes if tag in o.name.upper()), None)


class Contact:
    """hand/forearm skin vs jeans/tee: gap (m, >0 = clear) and penetration count"""
    def __init__(self, G):
        self.G = G; b = G.body
        self.hand = {s: vg_idx(b, lambda n, s=s: n.endswith('.' + s) and n.split('.')[0] in ('hand', 'palm', 'f_index', 'f_middle', 'f_ring', 'f_pinky', 'thumb')) for s in 'LR'}
        self.fore = {s: vg_idx(b, lambda n, s=s: n == f'forearm.{s}') for s in 'LR'}
        self.upper = {s: vg_idx(b, lambda n, s=s: n == f'upper_arm.{s}', 0.6) for s in 'LR'}
        self.torso = vg_idx(b, lambda n: n.split('.')[0] in ('spine', 'chest', 'ribs', 'breast', 'torso') or n.startswith('spine'), 0.5)
        self.foot = {s: vg_idx(b, lambda n, s=s: n.endswith('.' + s) and (n.startswith('foot') or n.startswith('toe') or n.startswith('heel')), 0.3) for s in 'LR'}
        log('contact groups', {k: (len(v) if not isinstance(v, dict) else {a: len(b_) for a, b_ in v.items()}) for k, v in
                               (('hand', self.hand), ('fore', self.fore), ('upper', self.upper), ('torso', self.torso), ('foot', self.foot))},
            'vg sample', [g.name for g in b.vertex_groups][:60])
        self.jeans = piece(G, 'JEANS'); self.tee = piece(G, 'SHIRT')

    def measure(self, side, part='hand', against=('jeans',)):
        masks(self.G, False); upd()
        B, _ = ev(self.G.body)
        P = []; N = []
        for nm in against:
            o = getattr(self, nm)
            if o is None: continue
            c, n = ev(o); P.append(c); N.append(n)
        masks(self.G, True); upd()
        if not P: return None, 0
        P = np.concatenate(P); N = np.concatenate(N)
        kd = KDTree(len(P)); [kd.insert(P[i], i) for i in range(len(P))]; kd.balance()
        idx = self.hand[side] if part == 'hand' else self.fore[side]
        gmin = 9.0; pen = 0
        for i in idx:
            h = B[i]; c, j, d = kd.find(h)
            s_ = float(np.dot(h - P[j], N[j]))
            if d < 0.02 and s_ < 0: pen += 1; d = -d
            gmin = min(gmin, d)
        return gmin, pen

    def arm_torso(self, side, shoulder_z):
        """min skin distance upper arm (below the armpit) -> torso"""
        if not len(self.upper[side]) or not len(self.torso): return None
        masks(self.G, False); upd(); B, _ = ev(self.G.body); masks(self.G, True); upd()
        U = B[self.upper[side]]; U = U[U[:, 2] < shoulder_z - 0.12]; T = B[self.torso]
        if not len(U): return None
        kd = KDTree(len(T)); [kd.insert(T[i], i) for i in range(len(T))]; kd.balance()
        return min(kd.find(u)[2] for u in U)


# ---------- pieces of the solve
STATURE = 1.882                      # Ben, mesh, kit stand (Saved-meas now)
HAND_T, FOOT_T = 0.110, 0.154        # ANSUR II 50th pct men, ratio of stature


def ext_lengths(p, G, C):
    """skin hand length (wrist joint -> middle fingertip, along the hand) and foot length (heel -> toe, along the foot)"""
    fb = [b for b in p.rig.pose.bones if b.name.startswith('finger') or b.name.startswith('metacarpal')]
    keep = {b.name: b.matrix_basis.copy() for b in fb}
    for b in fb: b.matrix_basis = Matrix.Identity(4)          # straight fingers for the length (attempt 2: relaxed curl shortened it)
    masks(G, False); upd(); B, _ = ev(G.body); masks(G, True)
    for b in fb: b.matrix_basis = keep[b.name]
    upd()
    out = {}
    for s in 'LR':
        w = np.array(hw(p, f'wrist.{s}')); ax = np.array(hw(p, f'finger3-1.{s}')) - w; ax /= np.linalg.norm(ax)
        out[f'hand_{s}'] = float(((B[C.hand[s]] - w) @ ax).max())
        a = np.array(hw(p, f'foot.{s}')); t = np.array((hw(p, f'toe2-1.{s}') + hw(p, f'toe3-1.{s}')) / 2); fx = t - a; fx[2] = 0; fx /= np.linalg.norm(fx)
        pr = (B[C.foot[s]] - a) @ fx; out[f'foot_{s}'] = float(pr.max() - pr.min())
    return out


def scale_extremities(p, G=None, C=None, rep=None):
    global HAND_K, FOOT_K
    if G is not None and not hasattr(p, '_bf_K'):
        for s in 'LR': p.pb(f'wrist.{s}').scale = (1, 1, 1); p.pb(f'foot.{s}').scale = (1, 1, 1)
        upd(); L0 = ext_lengths(p, G, C)
        h = (L0['hand_L'] + L0['hand_R']) / 2; ft = (L0['foot_L'] + L0['foot_R']) / 2
        p._bf_K = (min(1.2, max(1.0, HAND_T * STATURE / h)), min(1.2, max(1.0, FOOT_T * STATURE / ft)))
        p._bf_L0 = {k: round(v / STATURE, 3) for k, v in L0.items()}
        for s in 'LR': p.pb(f'wrist.{s}').scale = (p._bf_K[0],) * 3; p.pb(f'foot.{s}').scale = (p._bf_K[1],) * 3
        upd(); L1 = ext_lengths(p, G, C)                          # second step: heel/wrist skin weighted to unscaled bones
        h1 = (L1['hand_L'] + L1['hand_R']) / 2; f1 = (L1['foot_L'] + L1['foot_R']) / 2
        p._bf_K = (p._bf_K[0] if p._bf_K[0] == 1.0 else min(1.2, p._bf_K[0] * HAND_T * STATURE / h1),
                   p._bf_K[1] if p._bf_K[1] == 1.0 else min(1.2, p._bf_K[1] * FOOT_T * STATURE / f1))
    if hasattr(p, '_bf_K'): HAND_K, FOOT_K = p._bf_K
    for s in 'LR':
        p.pb(f'wrist.{s}').scale = (HAND_K,) * 3; p.pb(f'foot.{s}').scale = (FOOT_K,) * 3
    upd()
    if G is not None and rep is not None:
        L1 = ext_lengths(p, G, C)
        rep['ext_before'] = p._bf_L0; rep['ext_after'] = {k: round(v / STATURE, 3) for k, v in L1.items()}; rep['hand_k'] = round(HAND_K, 3); rep['foot_k'] = round(FOOT_K, 3)


def spine(p, D, f, l, only=None):
    pel = lambda: (hw(p, 'upperleg01.L') + hw(p, 'upperleg01.R')) / 2
    for bones, a_, b_, key in ((('spine05', 'spine04'), pel, lambda: hw(p, 'spine03'), 'lumbar'),
                               (('spine03', 'spine02'), lambda: hw(p, 'spine03'), lambda: hw(p, 'neck01'), 'thoracic'),
                               (('neck01', 'neck02'), lambda: hw(p, 'neck01'), lambda: hw(p, 'head'), 'neckhead')):
        if only and key not in only: continue
        Lg = (b_() - a_()).length; T = a_() + world_dir(D[key], f, l) * Lg
        for bn in bones:
            if bn in p.rig.pose.bones: aim(p, bn, b_, T, 2)


def shoulder_tilt(p, f, l, deg):
    """left shoulder higher (right lower) by deg (weight on the right leg), head re-levelled after"""
    for _ in range(2):
        a, b = hw(p, 'upperarm01.L'), hw(p, 'upperarm01.R'); w = (a - b).dot(l)
        cur = math.degrees(math.atan2(a.z - b.z, w)); d = deg - cur
        if abs(d) < 0.3: break
        rot_about(p, 'spine02', Matrix.Rotation(math.radians(d), 3, f), hw(p, 'spine02'))


CLAV_MAX_DROP = 6.0


def clavicles(p, D, f, l, rep=None):
    """HOLD/ACCAD clavicle joints sit lower on the shoulder than MakeHuman's (skeleton definitions differ), so the
    absolute real slope (-32 deg) crushes the deltoid into the ribs (attempt 1). Drop towards it by at most 6 deg."""
    for s in 'LR':
        a = hw(p, f'clavicle.{s}'); e = lambda s=s: hw(p, f'upperarm01.{s}'); v = (e() - a).normalized()
        cur = math.degrees(math.asin(max(-1, min(1, v.z)))); tgt = world_dir(D['clav'], f, l, s)
        real = math.degrees(math.asin(tgt.z)); new = max(real, cur - CLAV_MAX_DROP)
        hz = V((v.x, v.y, 0)).normalized(); d = hz * math.cos(math.radians(new)) + UP * math.sin(math.radians(new))
        aim(p, f'clavicle.{s}', e, a + d * (e() - a).length, 2)
        if rep is not None: rep[f'clav_elev_deg_{s}'] = [round(cur, 1), round(new, 1), round(real, 1)]


def two_bone(p, b1, b2, end, G_, pole):
    H = hw(p, b1); a = (hw(p, b2) - H).length; b = (hw(p, end) - hw(p, b2)).length
    d = G_ - H; dl = min(max(d.length, abs(a - b) + 1e-4), a + b - 1e-4); u = d.normalized()
    pv = pole - u * pole.dot(u); pv = pv.normalized() if pv.length > 1e-6 else u.orthogonal().normalized()
    ca = (a * a + dl * dl - b * b) / (2 * a * dl); sa = math.sqrt(max(0.0, 1 - ca * ca))
    K = H + u * a * ca + pv * a * sa
    aim(p, b1, lambda: hw(p, b2), K, 3); aim(p, b2, lambda: hw(p, end), H + u * dl, 3)


def set_world_rot(p, b, R3):
    pb = p.pb(b); Mw = A(p) @ pb.matrix; sc = Mw.to_scale()
    Mn = Matrix.LocRotScale(Mw.translation, R3.to_quaternion(), sc); pb.matrix = A(p).inverted() @ Mn; upd()


def hand_axes(p, s):
    w = hw(p, f'wrist.{s}'); along = (hw(p, f'finger3-1.{s}') - w).normalized()
    ac = hw(p, f'finger5-1.{s}') - hw(p, f'finger2-1.{s}'); ac = (ac - along * ac.dot(along)).normalized()
    return along, ac


def orient_hand(p, s, along_t, across_t):
    along_t = along_t.normalized(); across_t = (across_t - along_t * across_t.dot(along_t)).normalized()
    a, c = hand_axes(p, s)
    Fc = Matrix((a, c, a.cross(c))).transposed(); Ft = Matrix((along_t, across_t, along_t.cross(across_t))).transposed()
    rot_about(p, f'wrist.{s}', Ft @ Fc.inverted(), hw(p, f'wrist.{s}'))


def toe_out(p, s, f, l):
    for _ in range(2):
        d = hw(p, f'toe2-1.{s}') - hw(p, f'foot.{s}'); d.z = 0
        out = d.dot(l) * (1 if s == 'L' else -1); cur = math.degrees(math.atan2(out, d.dot(f)))
        dd = TOE_OUT - cur
        if abs(dd) < 0.5: return cur
        rot_about(p, f'foot.{s}', Matrix.Rotation(math.radians(dd * (1 if s == 'L' else -1)), 3, UP), hw(p, f'foot.{s}'))
    return cur


def ik_off(p):
    """attempt 1 bug: only the elbow IK was zeroed, the wrist IK kept the hands at the kit spot"""
    for b in p.rig.pose.bones:
        for c in b.constraints:
            if c.type == 'IK': c.influence = 0.0; c.mute = True
    upd()


# ---------- whole poses
def stand(p, G, C, rep):
    R = REAL['stand']; D = R['dirs']; m = R['mean']
    ik_off(p); scale_extremities(p, G, C, rep); f, l = frame_of(p)
    foot_rot = {s: (A(p) @ p.pb(f'foot.{s}').matrix).to_3x3().normalized() for s in 'LR'}
    ank = {s: hw(p, f'foot.{s}') for s in 'LR'}
    head_rot = (A(p) @ p.pb('head').matrix).to_3x3().normalized()
    spine(p, D, f, l); shoulder_tilt(p, f, l, m['shoulder_tilt_lat_deg']); spine(p, D, f, l, only=('neckhead',))
    set_world_rot(p, 'head', head_rot)                       # chin level: the kit's head/eye-line kept, the neck carries the forward head
    clavicles(p, D, f, l, rep)
    # legs: stance width, weight on the right leg (pelvis over it), right knee soft, left freer
    hwid = (hw(p, 'upperleg01.L') - hw(p, 'upperleg01.R')).dot(l); st = m['stance_width_over_hipw'] * hwid
    pel = (hw(p, 'upperleg01.L') + hw(p, 'upperleg01.R')) / 2; shift = m['weight_shift_pct'] / 100 * st
    fw0 = sum(((ank[s] - pel).dot(f) for s in 'LR')) / 2; z0 = (ank['L'].z + ank['R'].z) / 2
    mid = V((pel.x, pel.y, 0)) + l * shift + f * fw0
    goal = {'L': mid + l * (st / 2), 'R': mid - l * (st / 2)}
    for s in 'LR': goal[s].z = z0
    a = (hw(p, 'lowerleg01.R') - hw(p, 'upperleg01.R')).length; b = (hw(p, 'foot.R') - hw(p, 'lowerleg01.R')).length
    kf = math.radians(m['knee_flex_deg'] - 4)                   # stance knee a little straighter than the mean
    c = math.sqrt(a * a + b * b + 2 * a * b * math.cos(kf)); H = hw(p, 'upperleg01.R'); hor = V((goal['R'] - H)); hor.z = 0
    dz = goal['R'].z + math.sqrt(max(1e-6, c * c - hor.length ** 2)) - H.z
    p.rig.location.z += dz; p._bf_off = getattr(p, '_bf_off', V()) + V((0, 0, dz)); upd()
    for s in 'LR':
        two_bone(p, f'upperleg01.{s}', f'lowerleg01.{s}', f'foot.{s}', goal[s], f)
        set_world_rot(p, f'foot.{s}', foot_rot[s]); toe_out(p, s, f, l)
    # arms: real flexion / elbow bend; abduction = smallest angle at which hand and forearm clear the jeans and tee
    ud = D['upperarm']; phi = math.atan2(ud[0], -ud[2]); el = math.radians(m['elbow_flex_deg'])
    def arm(s, alpha):
        lat = l if s == 'L' else -l
        v = (f * math.tan(phi) + lat * math.tan(math.radians(alpha)) - UP).normalized()
        S = hw(p, f'upperarm01.{s}'); E = lambda: hw(p, f'lowerarm01.{s}'); Wr = lambda: hw(p, f'wrist.{s}')
        aim(p, f'upperarm01.{s}', E, S + v * (E() - S).length, 2)
        n = (f - v * f.dot(v)).normalized(); w = v * math.cos(el) + n * math.sin(el)
        aim(p, f'lowerarm01.{s}', Wr, E() + w * (Wr() - E()).length, 2)
        orient_hand(p, s, (w - lat * 0.08).normalized(), -f)      # palm faces the thigh (index->pinky points back), slight wrist flexion
    for s in 'LR':
        g0, p0 = C.measure(s, 'hand'); rep[f'hand_thigh_gap_before_cm_{s}'] = round(100 * g0, 1) if g0 is not None else None; rep[f'hand_pen_before_{s}'] = p0
        best = None; sz = hw(p, f'upperarm01.{s}').z
        for alpha in range(0, 29):
            arm(s, alpha); g, pn = C.measure(s, 'hand'); gf, pf = C.measure(s, 'fore', ('jeans', 'tee')); ga = C.arm_torso(s, sz)
            if pn == 0 and pf == 0 and g is not None and g >= 0.002 and (ga is None or ga >= 0.0): best = (alpha, g, gf, ga); break
        if best is None: best = (28, g, gf, ga)
        rep[f'arm_abduct_used_deg_{s}'] = best[0]; rep[f'hand_thigh_gap_after_cm_{s}'] = round(100 * best[1], 1)
        rep[f'forearm_clear_cm_{s}'] = round(100 * best[2], 1) if best[2] is not None else None
        rep[f'upperarm_torso_skin_cm_{s}'] = round(100 * best[3], 1) if best[3] is not None else None
        E_, W_ = hw(p, f'lowerarm01.{s}'), hw(p, f'wrist.{s}'); S_ = hw(p, f'upperarm01.{s}')
        rep[f'elbow_flex_got_deg_{s}'] = round(math.degrees((E_ - S_).angle(W_ - E_)), 1)
    ground(p, G, rep)


def ground(p, G, rep, target=-0.003):
    sh = piece(G, 'SNEAKER') or piece(G, 'SHOE')
    if sh is None: return
    zmin = float(ev(sh)[0][:, 2].min()); dz = target - zmin
    p.rig.location.z += dz; p._bf_off = getattr(p, '_bf_off', V()) + V((0, 0, dz)); upd(); rep['ground_shift_mm'] = round(1000 * dz, 1)


def sit(p, G, C, rep, floor_z=0.0):
    R = REAL['sit']; D = R['dirs']; m = R['mean']
    ik_off(p); scale_extremities(p, G, C, rep); f, l = frame_of(p)
    foot_rot = {s: (A(p) @ p.pb(f'foot.{s}').matrix).to_3x3().normalized() for s in 'LR'}
    head_rot = (A(p) @ p.pb('head').matrix).to_3x3().normalized()
    spine(p, D, f, l); clavicles(p, D, f, l, rep)
    set_world_rot(p, 'head', head_rot)                       # attempt 3: chin tipped up after the trunk leaned back
    # feet flat under the knees (shin ~5 deg, kit knee kept), foot rotation restored
    for s in 'LR':
        K = hw(p, f'lowerleg01.{s}'); Af = lambda s=s: hw(p, f'foot.{s}'); Lg = (Af() - K).length
        lat = (Af() - K).dot(l)
        d = (-f * math.sin(math.radians(5)) - UP * math.cos(math.radians(5))); T = K + d * math.sqrt(max(1e-6, Lg * Lg - lat * lat)) + l * lat
        aim(p, f'lowerleg01.{s}', Af, T, 2); set_world_rot(p, f'foot.{s}', foot_rot[s])
    sh = piece(G, 'SNEAKER') or piece(G, 'SHOE')
    if sh is not None: rep['sit_sole_min_z_mm'] = round(1000 * float(ev(sh)[0][:, 2].min()), 1)
    # palms resting on the thighs, elbows back near the ribs
    jz = ev(C.jeans)[0] if C.jeans is not None else None
    for s in 'LR':
        g0, p0 = C.measure(s, 'hand'); rep[f'palm_thigh_gap_before_cm_{s}'] = round(100 * g0, 1) if g0 is not None else None
        H, K = hw(p, f'upperleg01.{s}'), hw(p, f'lowerleg01.{s}'); T = H.lerp(K, 0.6)
        out = l if s == 'L' else -l; T = T + out * 0.015
        top = T.z + 0.07
        if jz is not None:
            near = jz[np.linalg.norm(jz[:, :2] - np.array(T[:2]), axis=1) < 0.04]
            if len(near): top = float(near[:, 2].max())
        along = (K - H); along.z = min(along.z, 0); along.normalize()
        lift = 0.012
        for it in range(10):
            palm = V((T.x, T.y, top + lift)); wr = palm - along * 0.05 * HAND_K
            two_bone(p, f'upperarm01.{s}', f'lowerarm01.{s}', f'wrist.{s}', wr, -f * 0.7 - UP * 0.5 + out * 0.25)
            orient_hand(p, s, (along - UP * 0.1).normalized(), out)
            g, pn = C.measure(s, 'hand')
            if pn == 0 and g is not None and g < 0.03: break
            lift += (0.008 if pn > 10 else 0.004) if pn else -0.004
        rep[f'palm_thigh_gap_after_cm_{s}'] = round(100 * g, 1) if g is not None else None; rep[f'palm_pen_after_{s}'] = pn


def undo_offset(p):
    """the kit may not reset the rig location every frame: take our own lift back first"""
    off = getattr(p, '_bf_off', None); mark = getattr(p, '_bf_mark', None)
    if off is not None and mark is not None and (p.rig.location - mark).length < 1e-6: p.rig.location -= off
    p._bf_off = V()


def done(p): p._bf_mark = p.rig.location.copy()
