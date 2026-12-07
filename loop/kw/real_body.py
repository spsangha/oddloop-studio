"""Real-body kit module (test branch kw-retarget-test only). Load-time only: acts on the in-memory scene after the kit pose,
never saves or writes cast data. Works on any kit Person with a Human Generator body (p.hg); returns quietly otherwise.

    import real_body as RB
    RB.install(ep)                                   # or env KW_REAL_BODY=1 with RB.install(ep, auto=True)
    RB.stand_real(p, G)                              # stand shots: real still-standing posture (HOLD+ACCAD), knee 11 deg
    RB.sit_real(p, G, seat=RB.find_seat(...))        # sit shots: real seated still, palms on thighs, seated on the kit seat
    RB.play_move(rt, ra, clip, t)                    # HOLD BVH / KinemiQ GLB clip on the person (feet + palm locks)

Switches (install / env): KW_REAL_BODY=1 on, KW_RB_FEET=0 no feet scaling, KW_RB_HANDS=0, KW_RB_FINGERS=0, KW_RB_ARMS=0.
Targets: _rt/posture_real.json (real means), ANSUR II 50th pct ratios (RATIO). Logs 'Saved-rb ...' lines.
"""
import os, json, math
import numpy as np
import bpy
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import posture_solve as PS
import posture_metrics as PM
import real_moves as RM
from bodyfix_lib import RELAX, THUMB

REAL = PS.REAL
UP = V((0, 0, 1))
log = lambda *a: print('Saved-rb ' + ' '.join(str(x) for x in a), flush=True)
# ANSUR II 2012 50th percentile, ratio of stature (NCSU Ergonomics Center summary table, inches):
# men stature 69.09 foot 10.67 hand 7.60; women stature 64.02 foot 9.59 hand 7.09
RATIO = {'m': dict(stature=1.755, foot=10.67 / 69.09, hand=7.60 / 69.09), 'f': dict(stature=1.626, foot=9.59 / 64.02, hand=7.09 / 64.02)}
TOL, KMAX = 0.03, 1.15                      # scale only if more than 3 % short, never more than +15 %
RELAX_REST = {2: (8, 14, 6), 3: (10, 16, 6), 4: (12, 18, 8), 5: (14, 20, 8)}      # flatter fingers for a hand resting on the thigh
# relaxed neutral stand (owner round 3): loose natural curl - MCP 15-20, PIP 30-35, DIP ~15; thumb alongside, not tucked
STAND_FINGERS = {2: (15, 30, 13), 3: (17, 32, 15), 4: (19, 34, 15), 5: (20, 35, 16)}
STAND_THUMB = ((10, 0, 6), (8, 0, 0), (8, 0, 0))
# relaxed neutral stand targets (deg): replace the real-mean head 13 / elbow 27 / lumbar -18 that read slouched and tense
TUNE = dict(lumbar=-10.0, head_fwd=6.0, elbow=13.5, clav_back=4.0, thoracic=(-8.0, 14.0), gap_max=0.009)
SURF = 0.003                               # skin stand-off from cloth (m): fingertips / palm never below the jeans surface
SW = lambda k, d='1': os.environ.get(k, d) != '0'


def upd(): bpy.context.view_layer.update()
def hw(p, b): return PS.hw(p, b)
def has(p, *bs): return all(b in p.rig.pose.bones for b in bs)


def busy_sides(rt, ra):
    """sides whose hand the kit is using this frame (prop / touch jobs): left to the kit"""
    return {j[1] for j in getattr(rt, '_hand_jobs', []) if j[0] is ra and j[8] is not None}


def ik_off(p, busy=()):
    """mute the kit arm IK on free sides (round 2: a live wrist IK kept the hands at the kit spot); busy sides keep theirs"""
    for b in p.rig.pose.bones:
        sd = b.name[-1] if b.name[-2:] in ('.L', '.R') else None
        for c in b.constraints:
            if c.type != 'IK': continue
            if sd is not None and sd in busy: c.mute = False
            else: c.influence = 0.0; c.mute = True
    upd()


# ---------------------------------------------------------------- cloth / skin surfaces with a signed distance
LOWER = ('JEANS', 'TROUSER', 'PANTS', 'SHORTS', 'SKIRT', 'LEGGING', 'DRESS')
UPPER = ('SHIRT', 'TEE', 'TOP', 'COAT', 'JACKET', 'HOODIE', 'SWEAT', 'BLOUSE', 'DRESS')


def _eval(o, polys=True):
    """world verts (+ polygons) of the evaluated mesh, SOLIDIFY off (the thickness shell gave false hits, round 2)"""
    sw = [m for m in o.modifiers if m.type == 'SOLIDIFY' and m.show_viewport]
    for m in sw: m.show_viewport = False
    upd(); dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co)
    W = np.array(o.matrix_world); co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
    P = [tuple(pl.vertices) for pl in me.polygons] if polys else None
    oe.to_mesh_clear()
    for m in sw: m.show_viewport = True
    return co, P


class Contact:
    """skin parts (body vertex groups) vs cloth surfaces; signed distance >0 outside the cloth, <0 = skin inside it"""
    def __init__(self, G):
        self.G = G; b = G.body; vg = PS.vg_idx
        fing = ('hand', 'palm', 'f_index', 'f_middle', 'f_ring', 'f_pinky', 'thumb')
        self.hand = {s: vg(b, lambda n, s=s: n.endswith('.' + s) and n.split('.')[0] in fing) for s in 'LR'}
        self.tips = {s: vg(b, lambda n, s=s: n.endswith('.' + s) and n.split('.')[0] in ('f_index', 'f_middle', 'f_ring', 'f_pinky') and '03' in n, 0.5) for s in 'LR'}
        self.fore = {s: vg(b, lambda n, s=s: n == f'forearm.{s}') for s in 'LR'}
        self.upper = {s: vg(b, lambda n, s=s: n == f'upper_arm.{s}', 0.6) for s in 'LR'}
        self.torso = vg(b, lambda n: n.startswith('spine') or n.split('.')[0] in ('chest', 'ribs', 'breast', 'torso'), 0.5)
        self.foot = {s: vg(b, lambda n, s=s: n.endswith('.' + s) and n.split('.')[0].startswith(('foot', 'toe', 'heel')), 0.3) for s in 'LR'}
        up = lambda o, keys: any(k in o.name.upper() for k in keys)
        self.lower = [o for o in G.meshes if o is not b and up(o, LOWER)]
        self.top = [o for o in G.meshes if o is not b and up(o, UPPER) and o not in self.lower]
        self.shoe = next((o for o in G.meshes if up(o, ('SNEAKER', 'SHOE', 'BOOT', 'HEEL', 'FLAT'))), None)
        self._flip = {}
        log('contact', G.body.name, 'lower', [o.name for o in self.lower], 'top', [o.name for o in self.top], 'shoe', self.shoe.name if self.shoe else None,
            'hand verts', {s: len(self.hand[s]) for s in 'LR'}, 'tips', {s: len(self.tips[s]) for s in 'LR'})

    def body(self):
        PS.masks(self.G, False); co, _ = _eval(self.G.body, False); PS.masks(self.G, True); upd(); return co

    def surface(self, which):
        objs = self.lower if which == 'lower' else self.top if which == 'top' else self.lower + self.top
        if not objs: return None
        V_ = []; P_ = []; off = 0
        for o in objs:
            co, P = _eval(o); V_.append(co); P_ += [tuple(i + off for i in pl) for pl in P]; off += len(co)
        co = np.concatenate(V_); bt = BVHTree.FromPolygons([V(x) for x in co], P_)
        if which not in self._flip:                   # cloth winding: outward if most nearest normals point away from the body
            B = self.body(); kd = KDTree(len(B)); [kd.insert(B[i], i) for i in range(0, len(B))]; kd.balance(); s_ = []
            for x in co[::max(1, len(co) // 400)]:
                q = bt.find_nearest(V(x));
                if q[0] is None: continue
                s_.append(q[1].dot(V(x) - V(kd.find(x)[0])))
            self._flip[which] = -1.0 if np.mean(np.sign(s_)) < 0 else 1.0
            log('cloth winding', which, 'flip' if self._flip[which] < 0 else 'ok', round(float(np.mean(np.sign(s_))), 2))
        return bt, self._flip[which]

    def signed(self, pts, surf, near=0.03):
        if surf is None: return np.full(len(pts), 9.0)
        bt, fl = surf; out = np.full(len(pts), 9.0)
        for i, x in enumerate(pts):
            q = bt.find_nearest(V(x), near)
            if q[0] is not None: out[i] = q[3] * (1.0 if fl * q[1].dot(V(x) - q[0]) >= 0 else -1.0)
        return out

    def gap(self, side, part='hand', against='lower', B=None, S=None):
        """(min signed distance m, verts inside the cloth by > 1 mm)"""
        B = self.body() if B is None else B; S = self.surface(against) if S is None else S
        idx = getattr(self, part)[side]
        if S is None or not len(idx): return None, 0
        d = self.signed(B[idx], S); return float(d.min()), int((d < -0.001).sum())


# ---------------------------------------------------------------- per-person setup: stature, extremities, fingers
def gender(ra_or_p):
    a = getattr(ra_or_p, 'a', None); g = (getattr(a, 'role', {}) or {}).get('gender', 'm') if a is not None else 'm'
    return 'f' if str(g).lower().startswith('f') else 'm'


def rest_stature(p, G):
    """mesh height in the rig's rest pose (matrix_basis identity), pose restored after"""
    keep = {b.name: b.matrix_basis.copy() for b in p.rig.pose.bones}
    for b in p.rig.pose.bones: b.matrix_basis = Matrix.Identity(4)
    upd(); C = PS.masks(G, False); co, _ = _eval(G.body, False); PS.masks(G, True)
    for b in p.rig.pose.bones: b.matrix_basis = keep[b.name]
    upd(); return float(co[:, 2].max() - co[:, 2].min())


def ext_lengths(p, G, C, B=None):
    fb = [b for b in p.rig.pose.bones if b.name.startswith(('finger', 'metacarpal'))]
    keep = {b.name: b.matrix_basis.copy() for b in fb}
    for b in fb: b.matrix_basis = Matrix.Identity(4)
    upd(); B = C.body()
    for b in fb: b.matrix_basis = keep[b.name]
    upd(); out = {}
    for s in 'LR':
        w = np.array(hw(p, f'wrist.{s}')); ax = np.array(hw(p, f'finger3-1.{s}')) - w; ax /= np.linalg.norm(ax)
        out[f'hand_{s}'] = float(((B[C.hand[s]] - w) @ ax).max()) if len(C.hand[s]) else None
        a = np.array(hw(p, f'foot.{s}')); t = np.array((hw(p, f'toe2-1.{s}') + hw(p, f'toe3-1.{s}')) / 2); fx = t - a; fx[2] = 0; fx /= np.linalg.norm(fx)
        pr = (B[C.foot[s]] - a) @ fx if len(C.foot[s]) else np.zeros(1); out[f'foot_{s}'] = float(pr.max() - pr.min())
    return out


def setup(p, G, ra=None):
    """once per person: contact groups, rest stature, own hand/foot ratios -> scale factors (only if short)"""
    if getattr(p, '_rb', None) is not None: return p._rb
    ik_off(p); C = Contact(G); g = gender(ra) if ra is not None else 'm'; T = RATIO[g]
    H = rest_stature(p, G)
    for s in 'LR':
        p.pb(f'wrist.{s}').scale = (1, 1, 1); p.pb(f'foot.{s}').scale = (1, 1, 1)
    upd(); L0 = ext_lengths(p, G, C)
    hand = np.mean([L0['hand_L'], L0['hand_R']]) / H; foot = np.mean([L0['foot_L'], L0['foot_R']]) / H
    def k_for(cur, tgt, on): return 1.0 if (not on or cur >= tgt * (1 - TOL)) else min(KMAX, tgt / cur)
    K = dict(hand=k_for(hand, T['hand'], SW('KW_RB_HANDS')), foot=k_for(foot, T['foot'], SW('KW_RB_FEET')))
    rb = dict(C=C, g=g, H=H, K=K, ratio0=dict(hand=round(hand, 3), foot=round(foot, 3)), target=dict(hand=round(T['hand'], 3), foot=round(T['foot'], 3)))
    p._rb = rb; apply_scale(p)
    if K['foot'] > 1 or K['hand'] > 1:              # skin near the wrist / heel follows unscaled bones: one correction step
        L1 = ext_lengths(p, G, C); h1 = np.mean([L1['hand_L'], L1['hand_R']]) / H; f1 = np.mean([L1['foot_L'], L1['foot_R']]) / H
        if K['hand'] > 1: K['hand'] = min(KMAX, K['hand'] * T['hand'] / h1)
        if K['foot'] > 1: K['foot'] = min(KMAX, K['foot'] * T['foot'] / f1)
        apply_scale(p); L1 = ext_lengths(p, G, C)
        rb['ratio1'] = dict(hand=round(np.mean([L1['hand_L'], L1['hand_R']]) / H, 3), foot=round(np.mean([L1['foot_L'], L1['foot_R']]) / H, 3))
    log('person', p.name, json.dumps(dict(gender=g, rest_stature_cm=round(100 * H, 1), ansur_p50_cm=round(100 * T['stature'], 1),
                                          ratio_before=rb['ratio0'], target=rb['target'], k={k: round(v, 3) for k, v in K.items()}, ratio_after=rb.get('ratio1'))))
    return rb


def apply_scale(p):
    K = p._rb['K']
    for s in 'LR':
        p.pb(f'wrist.{s}').scale = (K['hand'],) * 3; p.pb(f'foot.{s}').scale = (K['foot'],) * 3
    upd()


def relax_fingers(p, busy=(), rest=False):
    """relaxed resting cascade (RELAX) or flatter fingers for a hand lying on the thigh (rest=True); 'busy' sides skipped"""
    if not SW('KW_RB_FINGERS'): return
    R = RELAX_REST if rest else STAND_FINGERS; TH = THUMB if rest else STAND_THUMB
    for side in 'LR':
        if side in busy or not has(p, f'finger3-1.{side}'): continue
        sg = -1 if side == 'L' else 1
        for f, ang in R.items():
            for j in (1, 2, 3): p.rot(f'finger{f}-{j}.{side}', (ang[j - 1], 0, 0))
        for j in (1, 2, 3):
            a_ = TH[j - 1]; k = 0.6 if rest else 1.0; p.rot(f'finger1-{j}.{side}', (a_[0] * k, a_[1] * sg, a_[2] * sg))
    upd()


# ---------------------------------------------------------------- offsets (the kit may keep our rig move between frames)
def lift(p, dz):
    p.rig.location.z += dz; p._rb_off = getattr(p, '_rb_off', V()) + V((0, 0, dz)); upd()


def undo(p):
    off = getattr(p, '_rb_off', None); mark = getattr(p, '_rb_mark', None)
    if off is not None and mark is not None and (p.rig.location - mark).length < 1e-6: p.rig.location -= off
    p._rb_off = V()


def mark(p): p._rb_mark = p.rig.location.copy()


def sole_z(C):
    return float(_eval(C.shoe, False)[0][:, 2].min()) if C.shoe is not None else None


def knee_deg(p, s):
    H, K, A_ = hw(p, f'upperleg01.{s}'), hw(p, f'lowerleg01.{s}'), hw(p, f'foot.{s}')
    return math.degrees((K - H).angle(A_ - K))


# ---------------------------------------------------------------- arms (shared by stand / move)
def hang_arm(p, C, s, f, l, phi, el, rep=None, a_max=28, B_S=None):
    """upper arm flexion phi (rad), elbow el (rad); abduction = smallest angle (1 deg steps) with the whole hand >= 2 mm
    outside the jeans, forearm outside jeans + top"""
    lat = l if s == 'L' else -l
    def arm(alpha):
        v = (f * math.tan(phi) + lat * math.tan(math.radians(alpha)) - UP).normalized()
        S = hw(p, f'upperarm01.{s}'); E = lambda: hw(p, f'lowerarm01.{s}'); Wr = lambda: hw(p, f'wrist.{s}')
        PS.aim(p, f'upperarm01.{s}', E, S + v * (E() - S).length, 2)
        n = (f - v * f.dot(v)).normalized(); w = v * math.cos(el) + n * math.sin(el)
        PS.aim(p, f'lowerarm01.{s}', Wr, E() + w * (Wr() - E()).length, 2)
        PS.orient_hand(p, s, (w - lat * 0.08).normalized(), -f)
    SL, SB = C.surface('lower'), C.surface('both')
    got = None
    for alpha in range(0, a_max + 1):
        arm(alpha); B = C.body()
        g, pn = C.gap(s, 'hand', 'lower', B, SL); gf, pf = C.gap(s, 'fore', 'both', B, SB) if SB is not None else (None, 0)
        if g is None or (pn == 0 and pf == 0 and g >= 0.002): got = (alpha, g, gf); break
    if got is None: got = (a_max, g, gf)
    if rep is not None:
        rep[f'arm_abduct_deg_{s}'] = got[0]; rep[f'hand_cloth_mm_{s}'] = round(1000 * got[1], 1) if got[1] is not None else None
        rep[f'forearm_cloth_mm_{s}'] = round(1000 * got[2], 1) if got[2] is not None else None
    return got


def clav_back(p, s, f, deg):
    """retract the clavicle (shoulder back) by deg about the vertical through its head"""
    a = hw(p, f'clavicle.{s}'); sg = 1 if s == 'L' else -1
    PS.rot_about(p, f'clavicle.{s}', Matrix.Rotation(math.radians(-deg * sg), 3, UP), a)


def lean_deg(p):
    f, l = PS.frame_of(p); J = PS.joints(p); d = V(J['neck']) - V(J['pelvis'])
    return round(math.degrees(math.atan2(d.dot(f), d.z)), 1)


# ---------------------------------------------------------------- stand
def stand_real(p, G, ra=None, knee=11.0, rep=None, busy=()):
    rep = {} if rep is None else rep
    rb = setup(p, G, ra); C = rb['C']; ik_off(p, busy); apply_scale(p)
    R = REAL['stand']; D = R['dirs']; m = R['mean']; f, l = PS.frame_of(p)
    foot_rot = {s: (PS.A(p) @ p.pb(f'foot.{s}').matrix).to_3x3().normalized() for s in 'LR'}
    ank = {s: hw(p, f'foot.{s}') for s in 'LR'}
    head_rot = (PS.A(p) @ p.pb('head').matrix).to_3x3().normalized()
    sag = lambda a: [math.sin(math.radians(a)), 0.0, math.cos(math.radians(a))]
    D = dict(D); D['lumbar'] = sag(TUNE['lumbar']); D['neckhead'] = sag(TUNE['head_fwd'])
    PS.spine(p, D, f, l, only=('lumbar',))
    PS.clavicles(p, D, f, l, rep)
    for s in 'LR':
        if s not in busy: clav_back(p, s, f, TUNE['clav_back'])        # shoulders back a little (round 2 read rolled forward)
    # thoracic solved so the shoulder joints sit over the hip joints (ear over shoulder over hip), lumbar fixed
    hip = lambda: (hw(p, 'upperleg01.L') + hw(p, 'upperleg01.R')) / 2; sho = lambda: (hw(p, 'upperarm01.L') + hw(p, 'upperarm01.R')) / 2
    def off(a): D['thoracic'] = sag(a); PS.spine(p, D, f, l, only=('thoracic',)); return (sho() - hip()).dot(f)
    lo, hi = TUNE['thoracic']; flo, fhi = off(lo), off(hi)
    if flo * fhi < 0:
        for _ in range(9):
            mid = (lo + hi) / 2; fm = off(mid)
            if fm * flo > 0: lo, flo = mid, fm
            else: hi, fhi = mid, fm
        off((lo + hi) / 2)
    else: off(lo if abs(flo) < abs(fhi) else hi)
    rep['thoracic_deg'] = round(math.degrees(math.atan2(D['thoracic'][0], D['thoracic'][2])), 1)
    PS.shoulder_tilt(p, f, l, m['shoulder_tilt_lat_deg']); PS.spine(p, D, f, l, only=('neckhead',))
    PS.set_world_rot(p, 'head', head_rot)
    rep['shoulder_over_hip_cm'] = round(100 * (sho() - hip()).dot(f), 1); rep['head_over_shoulder_cm'] = round(100 * (hw(p, 'head') - sho()).dot(f), 1)
    # legs: stance width / weight shift from the real means; knee flex solved with the shoe sole on the floor
    hwid = (hw(p, 'upperleg01.L') - hw(p, 'upperleg01.R')).dot(l); st = m['stance_width_over_hipw'] * hwid
    pel = (hw(p, 'upperleg01.L') + hw(p, 'upperleg01.R')) / 2; shift = m['weight_shift_pct'] / 100 * st
    fw0 = sum(((ank[s] - pel).dot(f) for s in 'LR')) / 2; z0 = (ank['L'].z + ank['R'].z) / 2
    mid = V((pel.x, pel.y, 0)) + l * shift + f * fw0
    goal = {'L': mid + l * (st / 2), 'R': mid - l * (st / 2)}
    for s in 'LR': goal[s].z = z0
    for it in range(4):
        # rig height for the knee target on both legs (mean hip->ankle distance)
        dz = 0.0
        for s in 'LR':
            a = (hw(p, f'lowerleg01.{s}') - hw(p, f'upperleg01.{s}')).length; b = (hw(p, f'foot.{s}') - hw(p, f'lowerleg01.{s}')).length
            c = math.sqrt(a * a + b * b + 2 * a * b * math.cos(math.radians(knee))); Hh = hw(p, f'upperleg01.{s}'); hor = goal[s] - Hh; hor.z = 0
            dz += (goal[s].z + math.sqrt(max(1e-6, c * c - hor.length ** 2)) - Hh.z) / 2
        lift(p, dz)
        for s in 'LR':
            PS.two_bone(p, f'upperleg01.{s}', f'lowerleg01.{s}', f'foot.{s}', goal[s], f)
            PS.set_world_rot(p, f'foot.{s}', foot_rot[s]); PS.toe_out(p, s, f, l)
        sz = sole_z(C)
        if sz is None: break
        err = -0.003 - sz                          # sole 3 mm into the ground plane (contact)
        if abs(err) < 0.0015: break
        for s in 'LR': goal[s].z += err             # move the feet, not the rig: re-solve (the old rig lift straightened the knees)
    rep['knee_deg'] = [round(knee_deg(p, s), 1) for s in 'LR']; rep['sole_mm'] = round(1000 * sole_z(C), 1) if C.shoe else None
    if SW('KW_RB_ARMS'):
        ud = D['upperarm']; phi = math.atan2(ud[0], -ud[2]); el = math.radians(TUNE['elbow'])
        for s in 'LR':
            if s not in busy: hang_arm(p, C, s, f, l, phi, el, rep)
    relax_fingers(p, busy)
    rep['lean_deg'] = lean_deg(p); rep['stature_cm'] = round(100 * rb['H'], 1)
    return rep


def reground(p, G, rep=None):
    """after the HG frame pass: sole back to -3 mm by moving the rig (small) - knee re-checked"""
    rb = getattr(p, '_rb', None)
    if rb is None or rb['C'].shoe is None: return
    dz = -0.003 - sole_z(rb['C']); lift(p, dz)
    if rep is not None: rep['reground_mm'] = round(1000 * dz, 1)


# ---------------------------------------------------------------- seat
SEAT_WORDS = ('bench', 'chair', 'seat', 'stool', 'sofa', 'couch')


def find_seat(xy, face=None, r=1.2, hint=None):
    """the real kit seat object near xy: top z (upward faces 0.25-0.75 m), seat depth range along 'face' (person forward)"""
    best = None
    for o in bpy.data.objects:
        if o.type != 'MESH' or not any(w in o.name.lower() for w in SEAT_WORDS) or o.hide_render: continue
        bb = [o.matrix_world @ V(c) for c in o.bound_box]; ctr = sum(bb, V()) / 8
        d = math.hypot(ctr.x - xy[0], ctr.y - xy[1])
        if d < r and (best is None or d < best[0]): best = (d, o)
    if best is None: return None
    o = best[1]; co, P = _eval(o); cz = []; cs = []; ar = []
    for pl in P:
        q = co[list(pl)]; n = np.cross(q[1] - q[0], q[2] - q[0]); a = np.linalg.norm(n)
        if a < 1e-9: continue
        n /= a; c = q.mean(0)
        if abs(n[2]) > 0.85 and 0.25 < c[2] < 0.75 and math.hypot(c[0] - xy[0], c[1] - xy[1]) < 0.45: cz.append(c[2]); cs.append(c); ar.append(a)
    if not cz: return dict(obj=o.name, top=None)
    cz = np.array(cz); ar = np.array(ar); bins = np.round(cz / 0.01).astype(int); acc = {}
    for b_, a_ in zip(bins, ar): acc[b_] = acc.get(b_, 0.0) + a_
    # the biggest flat area at a real sitting height (0.33-0.56 m; near 'hint' if the kit knows it) = the seat,
    # not the arm / side-panel tops (run 2: the bench side tops at 0.651 won on area)
    lo, hi = (hint - 0.06, hint + 0.06) if hint else (0.33, 0.56)
    pick = {b_: a_ for b_, a_ in acc.items() if lo <= b_ * 0.01 <= hi} or acc
    zb = max(pick, key=pick.get) * 0.01
    sel = np.abs(cz - zb) < 0.012; top = float(np.percentile(cz[sel], 90)); cs = np.array(cs)[sel]
    out = dict(obj=o.name, top=round(top, 4), xy=tuple(round(float(x), 3) for x in cs[:, :2].mean(0)))
    if face is not None:
        fv = np.array([face[0], face[1]]) / np.hypot(face[0], face[1]); pr = cs[:, :2] @ fv
        out.update(front=float(pr.max()), back=float(pr.min()), face=tuple(fv))
    return out


# ---------------------------------------------------------------- sit
def sit_real(p, G, ra=None, seat=None, rep=None, busy=()):
    """real seated still: trunk from the real seated dirs (pelvis roll back), shoulders down + back, upper arms near the ribs,
    forearms along the thighs, palms on the top-outer thigh (cloth stand-off), shins ~8 deg, soles on the floor, head level."""
    rep = {} if rep is None else rep
    rb = setup(p, G, ra); C = rb['C']; ik_off(p, busy); apply_scale(p)
    R = REAL['sit']; D = R['dirs']; f, l = PS.frame_of(p)
    foot_rot = {s: (PS.A(p) @ p.pb(f'foot.{s}').matrix).to_3x3().normalized() for s in 'LR'}
    head_rot = (PS.A(p) @ p.pb('head').matrix).to_3x3().normalized()
    # seat contact: trouser bottom under the hips onto the seat top (3 mm sink)
    if seat and seat.get('top') is not None and seat.get('face') is not None:
        # render 3/4: the kit seats people at KW.SEAT_H (street 0.46) in front of its bench, whose real top is 0.651 -
        # slide the hips back onto the seat (12 cm behind its front edge, max 0.35 m) before the height match
        fv = V((seat['face'][0], seat['face'][1], 0)); hp = (hw(p, 'upperleg01.L') + hw(p, 'upperleg01.R')) / 2
        pr = hp.x * fv.x + hp.y * fv.y; want = seat['front'] - 0.12
        if pr > want:
            d_ = min(0.35, pr - want); p.rig.location -= fv * d_; p._rb_off = getattr(p, '_rb_off', V()) - fv * d_; upd()
            rep['seat_slide_cm'] = round(100 * d_, 1)
    if seat and seat.get('top') is not None and C.lower:
        co = np.concatenate([_eval(o, False)[0] for o in C.lower]); hp = (hw(p, 'upperleg01.L') + hw(p, 'upperleg01.R')) / 2
        m_ = np.hypot(co[:, 0] - hp.x, co[:, 1] - hp.y) < 0.14
        if m_.any():
            bot = float(np.percentile(co[m_, 2], 1)); dz = seat['top'] - 0.003 - bot
            rep['seat_gap_mm_before'] = round(-1000 * dz, 1)
            if abs(dz) < 0.25: lift(p, dz)              # the 0.46 -> 0.651 bench gap is 0.19
    PS.spine(p, D, f, l)
    PS.clavicles(p, D, f, l, rep)
    for s in 'LR': clav_back(p, s, f, 8.0)           # shoulders back (round 2: hunched)
    PS.set_world_rot(p, 'head', head_rot)
    # shins ~8 deg forward of vertical, soles on the floor (shin angle solved; knee height is the seat's)
    for s in 'LR':
        K = hw(p, f'lowerleg01.{s}'); Af = lambda s=s: hw(p, f'foot.{s}'); Lg = (Af() - K).length; lat = (Af() - K).dot(l)
        ang = 8.0
        for it in range(3):
            d = (f * math.sin(math.radians(ang)) - UP * math.cos(math.radians(ang)))
            T = K + d * math.sqrt(max(1e-6, Lg * Lg - lat * lat)) + l * lat
            PS.aim(p, f'lowerleg01.{s}', Af, T, 2); PS.set_world_rot(p, f'foot.{s}', foot_rot[s])
            sz = sole_z(C)
            if sz is None or abs(sz + 0.003) < 0.002: break
            # sole too high -> straighten the shin is impossible past vertical; tilt more forward lowers nothing: use cos
            c = max(0.5, min(1.0, math.cos(math.radians(ang)) * (1 + (sz + 0.003) / Lg)))
            ang = max(0.0, min(30.0, math.degrees(math.acos(c))))
        rep[f'shin_deg_{s}'] = round(ang, 1)
    sz = sole_z(C)
    if sz is not None and sz > 0.004:
        # legs too short for this seat (shins already vertical): perch - thighs slope down, hips forward toward the seat edge
        Lt = (hw(p, 'lowerleg01.L') - hw(p, 'upperleg01.L')).length; th = math.degrees(math.asin(min(0.26, (sz + 0.003) / Lt)))
        for s in 'LR':
            PS.rot_about(p, f'upperleg01.{s}', Matrix.Rotation(math.radians(th), 3, l), hw(p, f'upperleg01.{s}'))
            PS.set_world_rot(p, f'foot.{s}', foot_rot[s])
        fwd = 0.0
        if seat and seat.get('front') is not None:
            hp = (hw(p, 'upperleg01.L') + hw(p, 'upperleg01.R')) / 2; fv = V((seat['face'][0], seat['face'][1], 0))
            room = seat['front'] - hp.dot(fv); need = 0.015 / max(1e-3, math.tan(math.radians(th)))
            fwd = max(0.0, min(0.12, room - need)); p.rig.location += f * fwd; p._rb_off = getattr(p, '_rb_off', V()) + f * fwd; upd()
        rep['perch'] = dict(thigh_down_deg=round(th, 1), hips_fwd_cm=round(100 * fwd, 1))
        for s in 'LR':
            K = hw(p, f'lowerleg01.{s}'); Af = lambda s=s: hw(p, f'foot.{s}'); Lg = (Af() - K).length; lat = (Af() - K).dot(l)
            d = (f * math.sin(math.radians(4)) - UP * math.cos(math.radians(4))); T = K + d * math.sqrt(max(1e-6, Lg * Lg - lat * lat)) + l * lat
            PS.aim(p, f'lowerleg01.{s}', Af, T, 2); PS.set_world_rot(p, f'foot.{s}', foot_rot[s])
    rep['sole_mm'] = round(1000 * sole_z(C), 1) if C.shoe else None
    relax_fingers(p, busy, rest=True)
    if SW('KW_RB_ARMS'):
        for s in 'LR':
            if s not in busy: rest_palm(p, C, s, f, l, rep)
    rep['lean_deg'] = lean_deg(p)
    return rep


def thigh_top(C, x, y, z0):
    """top of the trouser surface under (x, y): downward ray onto the lower cloth"""
    S = C.surface('lower')
    if S is None: return None
    bt, _ = S; hit = bt.ray_cast(V((x, y, z0 + 0.4)), V((0, 0, -1)), 0.8)
    return hit[0]


FLEX_MIN = 1.5          # seated upper-arm flexion floor (deg); run 2 Maya -6.5 at t 0.75


def rest_palm(p, C, s, f, l, rep, w=1.0, keep=None):
    """palm on the top-outer thigh: target along hip->knee picked so the elbow bend is near the real seated 94 deg;
    elbow pole back + out (near the ribs); lift solved on the signed cloth distance of every hand vertex (fingertips too)"""
    out = l if s == 'L' else -l
    H, K = hw(p, f'upperleg01.{s}'), hw(p, f'lowerleg01.{s}'); along = (K - H); along.z = min(along.z, 0); along.normalize()
    S_ = hw(p, f'upperarm01.{s}'); a = (hw(p, f'lowerarm01.{s}') - S_).length; b = (hw(p, f'wrist.{s}') - hw(p, f'lowerarm01.{s}')).length
    el_real = REAL['sit']['mean']['elbow_flex_deg']; fl_real = REAL['sit']['mean']['arm_flex_deg']; best = None; hk = p._rb['K']['hand']
    keep_m = {b: p.pb(b).matrix_basis.copy() for b in (f'upperarm01.{s}', f'lowerarm01.{s}')}
    for t, pf in [(t_, pf_) for pf_ in (-0.2, 0.0, 0.2, 0.45, 0.7, 1.0) for t_ in np.arange(0.40, 1.01, 0.05)]:   # pole fwd variants: elbow not behind the trunk (1 Dec: wider, Maya was -3 to -5 deg)
        pole = f * pf + out * 0.4 - UP * 0.8
        T = H.lerp(K, float(t)) + out * 0.02; top = thigh_top(C, T.x, T.y, T.z)
        top = top.z if top is not None else T.z + 0.07
        wr = V((T.x, T.y, top + 0.02)) - along * 0.055 * hk; d = (wr - S_).length
        if d >= 0.995 * (a + b): continue
        PS.two_bone(p, f'upperarm01.{s}', f'lowerarm01.{s}', f'wrist.{s}', wr, pole)
        E_ = hw(p, f'lowerarm01.{s}'); u_ = E_ - S_; flex = math.degrees(math.atan2(u_.dot(f), -u_.z))
        el = math.degrees(u_.angle(hw(p, f'wrist.{s}') - E_))
        sc = abs(flex - fl_real) + 0.3 * abs(el - el_real) + 10.0 * max(0.0, FLEX_MIN - flex) + (1000.0 if flex < FLEX_MIN + 0.2 else 0.0)   # 1 Dec lead: the floor is hard   # upper arm never behind the trunk line: slide the palm along the thigh instead
        if best is None or sc < best[0]: best = (sc, float(t), T, top, el, pole.copy())
        for b_, m_ in keep_m.items(): p.pb(b_).matrix_basis = m_
        upd()
    if best is None: t = 0.75; T = H.lerp(K, t) + out * 0.02; top = T.z + 0.07; el = None; pole = -f * 0.2 + out * 0.4 - UP * 0.8
    else: _, t, T, top, el, pole = best
    lift_ = keep if keep is not None else 0.02
    g = pn = None
    for it in range(5):
        wr0 = V((T.x, T.y, top + lift_)) - along * 0.055 * hk
        wr = hw(p, f'wrist.{s}').lerp(wr0, w)
        PS.two_bone(p, f'upperarm01.{s}', f'lowerarm01.{s}', f'wrist.{s}', wr, pole)
        PS.orient_hand(p, s, (along + out * 0.12 * (-1) - UP * 0.08).normalized().lerp((hw(p, f'wrist.{s}') - hw(p, f'lowerarm01.{s}')).normalized(), 1 - w).normalized(), out)
        if w < 1: break
        g, pn = C.gap(s, 'hand', 'lower')
        if g is None: break
        err = SURF - g                            # Newton step on the lowest hand vertex
        if abs(err) < 0.0015 and pn == 0: break
        lift_ += err
    if w >= 1:                                    # 1 Dec: hard floor after the lift; swing the elbow forward (wrist fixed)
        wr_f = hw(p, f'wrist.{s}').copy(); k_ = 0
        while k_ < 8:
            u_ = hw(p, f'lowerarm01.{s}') - S_
            if math.degrees(math.atan2(u_.dot(f), -u_.z)) >= FLEX_MIN: break
            pole = pole + f * 0.3; k_ += 1
            PS.two_bone(p, f'upperarm01.{s}', f'lowerarm01.{s}', f'wrist.{s}', wr_f, pole)
            PS.orient_hand(p, s, (along + out * 0.12 * (-1) - UP * 0.08).normalized(), out); upd()
        if rep is not None and k_: rep[f'flex_floor_steps_{s}'] = k_
    if rep is not None and w >= 1:
        rep[f'palm_t_{s}'] = round(t, 2); rep[f'palm_cloth_mm_{s}'] = round(1000 * g, 1) if g is not None else None; rep[f'palm_pen_{s}'] = pn
        E_, W_ = hw(p, f'lowerarm01.{s}'), hw(p, f'wrist.{s}'); rep[f'elbow_deg_{s}'] = round(math.degrees((E_ - S_).angle(W_ - E_)), 1)
        rep[f'elbow_behind_shoulder_cm_{s}'] = round(100 * (S_ - E_).dot(f), 1); u_ = E_ - S_; rep[f'arm_flex_deg_{s}'] = round(math.degrees(math.atan2(u_.dot(f), -u_.z)), 1)
    return lift_


# ---------------------------------------------------------------- moves
def _loc(J, P):
    """person frame from the hips (fwd, left, up) of a joint dict"""
    l = J['hip_L'] - J['hip_R']; l = np.array([l[0], l[1], 0.0]); l /= np.linalg.norm(l); u = np.array([0, 0, 1.0]); f = np.cross(l, u)
    return np.stack([f, l, u])


SEGS = dict(lumbar=('pelvis', 'spine_mid', ('spine05', 'spine04'), 'spine03'), thoracic=('spine_mid', 'neck', ('spine03', 'spine02'), 'neck01'),
            neckhead=('neck', 'head', ('neck01', 'neck02'), 'head'))
for _s in 'LR':
    SEGS.update({f'clav_{_s}': (f'clav_{_s}', f'shoulder_{_s}', (f'clavicle.{_s}',), f'upperarm01.{_s}'),
                 f'upper_{_s}': (f'shoulder_{_s}', f'elbow_{_s}', (f'upperarm01.{_s}',), f'lowerarm01.{_s}'),
                 f'fore_{_s}': (f'elbow_{_s}', f'wrist_{_s}', (f'lowerarm01.{_s}',), f'wrist.{_s}'),
                 f'thigh_{_s}': (f'hip_{_s}', f'knee_{_s}', (f'upperleg01.{_s}',), f'lowerleg01.{_s}'),
                 f'shin_{_s}': (f'knee_{_s}', f'ankle_{_s}', (f'lowerleg01.{_s}',), f'foot.{_s}'),
                 f'foot_{_s}': (f'ankle_{_s}', f'toe_{_s}', (f'foot.{_s}',), None)})
DELTA = ('lumbar', 'thoracic', 'neckhead', 'clav_L', 'clav_R', 'upper_L', 'upper_R', 'fore_L', 'fore_R')   # on top of the person's own stand


def _dirs(J):
    B = _loc(J, None); return {k: (B @ (J[b] - J[a])) / max(1e-9, np.linalg.norm(J[b] - J[a])) for k, (a, b, _, _) in SEGS.items()}


def _rot_between(a, b):
    a = V(a).normalized(); b = V(b).normalized(); return a.rotation_difference(b).to_matrix()


class Move:
    """one clip window mapped onto one person. clip: real_moves.Clip; h0/h1 source frames (start on a standing still);
    seat: find_seat() dict (the seated source pelvis lands on it); start_xy/face: where a standing start goes when no seat"""
    def __init__(self, clip, h0, h1, fps=24.0, seat=None, start_xy=None, face=(0, -1), locks=('feet', 'palms'), still=0.5, ramp=0.25, start_shift=None):
        self.c = clip; self.h0, self.h1 = h0, h1; self.fps = fps; self.seat = seat; self.start_xy = start_xy; self.face = face
        self.locks = locks; self.still = still; self.shift = start_shift; self.ramp = int(ramp / clip.dt); self.st = {}
        J = clip.J; S = [h for a, b in clip.stills_stand for h in range(a, b + 1)] or [h0]
        D = [_dirs(clip.at(h)) for h in S]; self.src_stand = {k: np.mean([d[k] for d in D], 0) for k in DELTA}
        self.sit_h = int(np.mean(clip.stills_sit[0])) if clip.stills_sit else None
        self.nk = int((h1 - h0) * clip.dt * fps) + 1
        # approach warp: start_shift (m, world xy) applied fully at h0, faded out (smoothstep) by the frame the sit begins
        self.h_arr = next((h for h in range(h0, h1) if clip.sit_weight(h) > 0.05), h1)

    def h(self, t):
        return self.h0 + t / self.c.dt

    def init(self, p, G, ra):
        st = self.st; rb = setup(p, G, ra)
        f, l = PS.frame_of(p)
        rep = stand_real(p, G, ra)                         # the person's own real stand = the delta base
        Jb = PS.joints(p); st['ben_stand'] = _dirs({k: np.array(v) for k, v in Jb.items()})
        st['head0'] = (PS.A(p) @ p.pb('head').matrix).to_3x3().normalized()
        legB = (V(Jb['hip_R']) - V(Jb['knee_R'])).length + (V(Jb['knee_R']) - V(Jb['ankle_R'])).length
        J0 = self.c.at(self.h0); legS = np.linalg.norm(J0['hip_R'] - J0['knee_R']) + np.linalg.norm(J0['knee_R'] - J0['ankle_R'])
        k = legB / legS
        # yaw + translation: the seated source pelvis -> seat (facing 'face'); else the start pelvis -> start_xy
        href = self.sit_h if (self.seat and self.seat.get('top') is not None and self.sit_h is not None) else self.h0
        Js = self.c.at(href); fs = _loc(Js, None)[0]; ft = np.array([self.face[0], self.face[1], 0.0]); ft /= np.linalg.norm(ft)
        yaw = math.atan2(ft[1], ft[0]) - math.atan2(fs[1], fs[0]); Rz = np.array(Matrix.Rotation(yaw, 3, 'Z'))
        if href == self.sit_h:
            sz = self.seat; back = sz['back'] if 'back' in sz else 0.0
            # hip joints ~12 cm in front of the seat's back edge, 8.5 cm above its top (HG trouser bottom then solved on the seat)
            fv = np.array(sz['face']); xy = np.array(sz['xy']); pr = xy @ fv; xy = xy + fv * ((back + 0.14) - pr)
            tgt = np.array([xy[0], xy[1], sz['top'] + 0.085])
        else:
            tgt = np.array([*(self.start_xy or (Jb['pelvis'][0], Jb['pelvis'][1])), 0.0])
        off = tgt - Rz @ (Js['pelvis'] * k)
        st.update(Rz=Rz, k=k, off=off, yaw=math.degrees(yaw), lock={}, lift={})
        # standing height: the person's own real stand pelvis at the (standing) window start; planted ankle height = own stand
        W0 = self.W(self.c.at(self.h0), self.h0); st['zs'] = Jb['pelvis'][2] - W0['pelvis'].z
        st['ank_z'] = float((Jb['ankle_L'][2] + Jb['ankle_R'][2]) / 2)
        st['foot0'] = {s: ((PS.A(p) @ p.pb(f'foot.{s}').matrix).to_3x3().normalized(), V(Jb[f'toe_{s}']) - V(Jb[f'ankle_{s}'])) for s in 'LR'}
        # vertical: standing by the source floor (ankle height kept), seated by the seat
        log('move init', p.name, json.dumps(dict(k=round(k, 3), yaw=round(math.degrees(yaw), 1), tgt=[round(float(x), 3) for x in tgt],
                                                 sit_h=self.sit_h, stand_rep=rep, src_stills=self.c.stills_stand)))

    def W(self, J, h=None):
        st = self.st; off = st['off']
        if self.shift is not None and h is not None:
            x = min(1.0, max(0.0, (h - self.h0) / max(1, self.h_arr - self.h0))); w = 1 - x * x * (3 - 2 * x)
            off = off + np.array([self.shift[0], self.shift[1], 0.0]) * w
        return {n: V(st['Rz'] @ (v * st['k']) + off) for n, v in J.items()}

    def pose(self, rt, ra, t):
        p = ra.p; G = getattr(p, 'hg', None)
        if G is None or not has(p, 'upperarm01.L', 'upperleg01.L', 'foot.L', 'spine05'): return None
        if not self.st: self.init(p, G, ra)
        st = self.st; C = p._rb['C']; ik_off(p); apply_scale(p)
        h = min(self.h1, self.h(t)); hi = int(round(h)); J = self.c.at(h); Wd = self.W(J, h)
        sw = self.c.sit_weight(hi)
        rep = dict(t=round(t, 3), h=round(h, 1), sit_w=round(sw, 2))
        Wd['pelvis'] = Wd['pelvis'] + V((0, 0, (1 - sw) * st['zs']))       # standing part: own stand height; seated part: seat (step 3)
        # 1. pelvis position + hip line
        cur = V(PS.joints(p)['pelvis']); p.rig.location = p.rig.location + (Wd['pelvis'] - cur); upd()
        hl = hw(p, 'upperleg01.L') - hw(p, 'upperleg01.R'); tl = Wd['hip_L'] - Wd['hip_R']
        PS.rot_about(p, 'root', hl.rotation_difference(tl).to_matrix(), V(PS.joints(p)['pelvis']))
        cur = V(PS.joints(p)['pelvis']); p.rig.location = p.rig.location + (Wd['pelvis'] - cur); upd()
        # 2. segments: legs absolute (source), trunk/clavicles/arms = person's own stand + (source - source stand mean)
        f, l = PS.frame_of(p); Bp = np.stack([np.array(f), np.array(l), np.array(UP)])
        Bs = _loc(J, None); sd = _dirs(J)
        for key in ('lumbar', 'thoracic', 'neckhead', 'thigh_L', 'thigh_R', 'shin_L', 'shin_R', 'foot_L', 'foot_R', 'clav_L', 'clav_R', 'upper_L', 'upper_R', 'fore_L', 'fore_R'):
            a, b, bones, end = SEGS[key]
            if key in DELTA and SW('KW_RB_ARMS'):
                d = np.array(_rot_between(self.src_stand[key], sd[key]) @ V(st['ben_stand'][key]))
            else: d = sd[key]
            wd = V(Bp.T @ d).normalized(); Jn = PS.joints(p)
            A_ = V(Jn[a]); Lg = (V(Jn[b]) - A_).length
            if end is None:
                PS.aim(p, bones[0], lambda: V(PS.joints(p)[b]), A_ + wd * Lg, 2); continue
            for bn in bones: PS.aim(p, bn, (lambda b=b: V(PS.joints(p)[b])), A_ + wd * Lg, 2)
        PS.set_world_rot(p, 'head', st['head0'])
        # 3. vertical: seated part onto the seat (trouser bottom 3 mm into the seat top)
        if self.seat and self.seat.get('top') is not None and sw > 0 and C.lower:
            co = np.concatenate([_eval(o, False)[0] for o in C.lower]); hp = (hw(p, 'upperleg01.L') + hw(p, 'upperleg01.R')) / 2
            m_ = np.hypot(co[:, 0] - hp.x, co[:, 1] - hp.y) < 0.14
            if m_.any():
                bot = float(np.percentile(co[m_, 2], 1)); dz = (self.seat['top'] - 0.003 - bot) * sw
                p.rig.location.z += dz; upd(); rep['seat_dz_mm'] = round(1000 * dz, 1); rep['seat_gap_mm'] = round(1000 * (bot + dz - self.seat['top']), 1)
        # 4. feet locked while planted; pelvis lowered on over-reach
        goals = {}
        for s in 'LR':
            w, a0 = RM.wt(self.c.plant[s], hi, self.ramp)
            if w <= 0 or 'feet' not in self.locks: continue
            if (s, a0) not in st['lock']:
                # deterministic per span (shards start anywhere): mapped source ankle at the span start, own planted ankle height,
                # own stand foot rotation turned by the source toe direction
                Wa = self.W(self.c.at(a0), a0); Lp = V((Wa[f'ankle_{s}'].x, Wa[f'ankle_{s}'].y, st['ank_z']))
                R0, t0 = st['foot0'][s]; ts = Wa[f'toe_{s}'] - Wa[f'ankle_{s}']; t0 = V((t0.x, t0.y, 0)); ts = V((ts.x, ts.y, 0))
                ang = math.atan2(t0.cross(ts).z, t0.dot(ts)); st['lock'][(s, a0)] = (Lp, Matrix.Rotation(ang, 3, 'Z') @ R0)
            Lp, Lr = st['lock'][(s, a0)]; goals[s] = (hw(p, f'foot.{s}').lerp(Lp, w), Lr, w, a0)
        drop = 0.0
        for s, (g, _, _, _) in goals.items():
            a_ = (hw(p, f'lowerleg01.{s}') - hw(p, f'upperleg01.{s}')).length; b_ = (hw(p, f'foot.{s}') - hw(p, f'lowerleg01.{s}')).length
            drop = max(drop, (g - hw(p, f'upperleg01.{s}')).length - 0.995 * (a_ + b_))
        if drop > 0: p.rig.location.z -= drop; upd()
        rep['pelvis_drop_cm'] = round(100 * drop, 1)
        for s, (g, Lr, w, a0) in goals.items():
            pole = hw(p, f'lowerleg01.{s}') - hw(p, f'upperleg01.{s}')
            PS.two_bone(p, f'upperleg01.{s}', f'lowerleg01.{s}', f'foot.{s}', g, f + pole * 0.5)
            Rc = (PS.A(p) @ p.pb(f'foot.{s}').matrix).to_3x3().normalized()
            PS.set_world_rot(p, f'foot.{s}', Rc.to_quaternion().slerp(Lr.to_quaternion(), w).to_matrix())
            if w >= 1: rep[f'foot_err_cm_{s}'] = round(100 * (hw(p, f'foot.{s}') - st['lock'][(s, a0)][0]).length, 2)
        # 5. hands: resting on the thighs while the source rests them there, otherwise the delta arm + cloth clearance
        resting = set(); p._rb_resting = resting
        for s in 'LR':
            w, a0 = RM.wt(self.c.rest[s], hi, self.ramp)
            if w > 0 and 'palms' in self.locks:
                resting.add(s); relax_fingers(p, busy=tuple(x for x in 'LR' if x != s), rest=True)
                st['lift'][s] = rest_palm(p, C, s, f, l, rep if w >= 1 else None, w=w, keep=st['lift'].get(s))
            else:
                relax_fingers(p, busy=tuple(x for x in 'LR' if x != s))
                S_ = hw(p, f'upperarm01.{s}'); sg = 1 if s == 'L' else -1; ab = 0
                SL = C.surface('lower')
                for ab in range(0, 16, 1):           # 1 deg out until the whole hand is >= 2 mm outside the jeans
                    if ab: PS.rot_about(p, f'upperarm01.{s}', Matrix.Rotation(math.radians(sg), 3, f), S_)
                    g, pn = C.gap(s, 'hand', 'lower', None, SL)
                    if g is None or (pn == 0 and g >= 0.002): break
                rep[f'arm_out_deg_{s}'] = ab; rep[f'hand_cloth_mm_{s}'] = round(1000 * g, 1) if g is not None else None
        rep['lean_deg'] = lean_deg(p); rep['src_lean_deg'] = round(float(math.degrees(math.atan2(*(Bs @ (J['neck'] - J['pelvis']))[[0, 2]]))), 1)
        rep['sole_mm'] = round(1000 * sole_z(C), 1) if C.shoe else None
        return rep


def play_move(rt, ra, move, t):
    """pose ra.p from a Move at clip time t (seconds from the window start). Returns the per-frame report."""
    try: return move.pose(rt, ra, t)
    except Exception as e:
        import traceback; log('move failed', ra.p.name, repr(e), traceback.format_exc()[-700:].replace('\n', ' | ')); return None


def post_clear(p, G, rep, busy=()):
    """after the HG frame pass (it re-curls the fingers): swing a free arm out 1 deg at a time until the whole hand,
    fingertips included, is >= 2 mm outside the trousers (max 10 deg)"""
    if not SW('KW_RB_ARMS'): return
    C = p._rb['C']; SL = C.surface('lower'); f, l = PS.frame_of(p)
    if SL is None: return
    for s in 'LR':
        if s in busy: continue
        S_ = hw(p, f'upperarm01.{s}'); sg = 1 if s == 'L' else -1; g0 = None
        R_ = lambda d: PS.rot_about(p, f'upperarm01.{s}', Matrix.Rotation(math.radians(sg * d), 3, f), S_)
        for ab in range(0, 21):                    # out 0.5 deg at a time until the whole hand is >= 2 mm off
            if ab: R_(0.5)
            g, pn = C.gap(s, 'hand', 'lower', None, SL)
            if g0 is None: g0 = g
            if g is None or (pn == 0 and g >= 0.002): break
        out = ab * 0.5
        for _ in range(20):                        # arm gap under 1 cm: back in 0.5 deg while it stays >= 2 mm
            if g is None or g <= TUNE['gap_max']: break
            R_(-0.5); g2, pn2 = C.gap(s, 'hand', 'lower', None, SL)
            if g2 is None or pn2 or g2 < 0.002: R_(0.5); break
            g = g2; out -= 0.5
        rep[f'post_{s}'] = dict(before_mm=round(1000 * g0, 1) if g0 is not None else None, after_mm=round(1000 * g, 1) if g is not None else None, out_deg=out)


# ---------------------------------------------------------------- kit install
def _seat_hint(st):
    try:
        import kwkit as KW; return KW.SEAT_H.get(st)
    except Exception: return None


def pose_base(rt, ra, t):
    shot = rt.ep.shot_at(t)
    for a, ps in shot.cast.items():
        if a is ra.a or getattr(a, 'name', None) == ra.p.name: return ps.keys[0][1].base, ps.keys[0][1], shot
    return None, None, shot


def install(ep, auto=False, who=None, moves=None, seats=None):
    """chain onto ep.pose_hook: stand shots -> stand_real, sit shots -> sit_real (seat found near the person), moves:
    {person name: (Move, t0)} played from absolute time t0. who: names to touch (default all HG people)."""
    if auto and os.environ.get('KW_REAL_BODY', '0') != '1' and not getattr(ep, 'real_body', False): return False
    prev = getattr(ep, 'pose_hook', None); moves = moves or {}; REP = {}

    def hook(rt, t):
        if prev: prev(rt, t)
        resolve = False; shot = rt.ep.shot_at(t)
        for ra in rt.actors.values():
            p = ra.p; G = getattr(p, 'hg', None)
            if G is None or (who and p.name not in who) or not has(p, 'upperarm01.L', 'upperleg01.L', 'foot.L', 'spine05', 'head'): continue
            base, pose_, shot = pose_base(rt, ra, t)
            if base is None: continue
            undo(p); rep = {}; bz = busy_sides(rt, ra); p._rb_busy = bz
            try:
                if p.name in moves:
                    mv, t0 = moves[p.name]; rep = play_move(rt, ra, mv, max(0.0, t - t0)) or {}; p._rb_kind = 'move'
                elif base == 'stand':
                    stand_real(p, G, ra, rep=rep, busy=bz); p._rb_kind = 'stand'
                elif base == 'sit':
                    f, l = PS.frame_of(p); hp = (hw(p, 'upperleg01.L') + hw(p, 'upperleg01.R')) / 2
                    key = (shot.set, getattr(pose_, 'at', None))
                    if seats is not None and key in seats: sz = seats[key]
                    else: sz = find_seat((hp.x, hp.y), face=(f.x, f.y), r=0.9, hint=_seat_hint(shot.set))
                    rep['seat'] = {k: v for k, v in (sz or {}).items() if k in ('obj', 'top')}
                    if not sz or sz.get('top') is None:
                        # 1 Dec (ep16 hospital bed): no measured seat near the hips -> keep the kit's seated pose; the real seated
                        # still assumes soles on the floor (a high bed lifted Ben ~20 cm, off the doctor's hand on his chin)
                        rep['skipped'] = 'no seat found'; p._rb_kind = None; undo(p)
                        for s_ in 'LR':           # setup() muted the kit arm IK: hand it back (the kit sets its influence per frame)
                            for c_ in p.pb(f'lowerarm02.{s_}').constraints:
                                if c_.type == 'IK':
                                    if c_.mute: resolve = True
                                    c_.mute = False
                    else:
                        sit_real(p, G, ra, seat=sz, rep=rep, busy=bz); p._rb_kind = 'sit'
                else: p._rb_kind = None
            except Exception as e:
                import traceback; log('failed', p.name, base, repr(e), traceback.format_exc()[-700:].replace('\n', ' | '))
            mark(p); REP[(p.name, shot.name)] = rep
            log('pose', p.name, shot.name, round(t, 3), json.dumps(rep))
        if resolve:
            # 7 Dec (ep18): a stand shot before this sit shot left the kit arm IK muted, so the kit solved this frame's hands
            # with a dead IK (arms forward, tee ballooned); the IK is live again -> solve the hands once more
            upd(); rt.solve_hands(shot, t - shot.t, t)
    ep.pose_hook = hook; ep.resolve_contacts = True     # kwrun: contact hand jobs re-solved after this hook

    import kwrun
    if not getattr(kwrun.Runtime, '_rb_wrapped', False):
        _upd = kwrun.Runtime.update
        def update(self, t):
            r = _upd(self, t); upd()
            for ra in self.actors.values():         # the HG frame pass moves the shoes a little: soles back on the floor
                p = ra.p; G = getattr(p, 'hg', None)
                kind = getattr(p, '_rb_kind', None)
                if G is None or kind not in ('stand', 'sit', 'move'): continue
                busy = tuple(getattr(p, '_rb_busy', ())); r2 = {}
                # the kit's hand-shape pass re-curls the fingers after pose_hook: relaxed fingers back on the free hands
                rest_s = set('LR') if kind == 'sit' else set(getattr(p, '_rb_resting', ())) if kind == 'move' else set()
                for s in 'LR':
                    if s not in busy: relax_fingers(p, busy=tuple(x for x in 'LR' if x != s), rest=s in rest_s)
                if kind == 'stand': reground(p, G, r2); mark(p); upd(); r2['knee_deg'] = [round(knee_deg(p, s), 1) for s in 'LR']
                try: post_clear(p, G, r2, busy + tuple(rest_s))          # resting palms keep their thigh contact
                except Exception as e: r2['post_failed'] = repr(e)
                if kind == 'move': mark(p)
                log('reground', p.name, kind, json.dumps(r2))
            return r
        kwrun.Runtime.update = update; kwrun.Runtime._rb_wrapped = True
    return True
