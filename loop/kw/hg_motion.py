"""HG motion (plans A+B+C of runpod/HUMGEN_FULL_AUDIT.md section 2): seated Human Generator people take their ARMS from
Human Generator's own poses / clips on the HG rig instead of CHILD_OF-following the MakeHuman arms; plain 2-bone IK only
where the hand really touches something.  Opt-in: env KW_HG_MOTION=1 (all seated HG people) or Pose(motion=...) per beat.
Method and mapping: runpod/HG_POSE_METHOD.md.

Per frame, after the kit (pose_all -> props -> heads_hg Graft.frame) has posed everything:
  1. read the kit result of the HG arm (follow constraints evaluated),
  2. per side pick a mode from the kit pose (sit + no hand / lap at a bed or chair -> 'lap', sit at a desk with no hand ->
     'desk', clutch_belly -> 'belly', any other hand job -> 'ik', standing -> 'kit'),
  3. build world matrices for upper_arm / forearm / hand (+ palm / fingers unless 'ik'), mute kw_follow on those bones,
     write them as pose matrices; restore the kit state before the next frame (restore()).
Shoulders, spine, neck/head (gaze), legs, the seat and the root stay on the kit follow, so placement, turns, cameras,
faces and gaze are unchanged.  Old episodes are untouched while the switch is off.
"""
import os, math, json, glob
import bpy
from mathutils import Vector as V, Matrix, Quaternion

ON = os.environ.get('KW_HG_MOTION', '0') not in ('', '0')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
# pose sources, first hit wins: KW_HG_POSE dirs (private pack: HG library poses), then the public CC0 clip bakes
POSE_DIRS = [d for d in os.environ.get('KW_HG_POSE', '').split(':') if d] + [os.path.join(REPO, 'assets', 'hg_pose')]
LAP_SRC = os.environ.get('KW_HG_LAP', 'HG_Sitting_Idle_Loop')        # CC0 HG clip (Quaternius UAL, HG retarget), baked
LAP_RATE = float(os.environ.get('KW_HG_LAP_RATE', '0.45'))           # clip playback rate (1.0 = HG speed; the loop is 1.7 s)
DESK_MODE = os.environ.get('KW_HG_DESK', 'desk')                     # desk | lap
FTW_K = 0.65            # forearm share of the hand twist (no twist bones in the HG arm; same value as heads_hg)
GAP = 0.010             # m arm skin -> torso skin
OUTER = ('COAT', 'FLANNEL', 'JACKET', 'BLAZER', 'CARDIGAN')     # open outer layers stand off the torso
OUTER_GAP = 0.020       # m extra arm clearance over an outer layer (the forearm passes OVER the coat flap)
FING = [f'{f}.0{i}' for f in ('palm',) for i in (1, 2, 3, 4)] + [f'{f}.0{i}' for f in ('thumb', 'f_index', 'f_middle', 'f_ring', 'f_pinky') for i in (1, 2, 3)]
ARMB = ('upper_arm', 'forearm', 'hand')
_SRC = {}


# ------------------------------------------------------------------ pose sources
def _load(name):
    if name in _SRC: return _SRC[name]
    for d in POSE_DIRS:
        f = os.path.join(d, name + '.json')
        if os.path.exists(f):
            rec = json.load(open(f)); break
    else:
        raise FileNotFoundError(f'hg_motion: pose {name} not in {POSE_DIRS}')
    fr = []
    for F in rec['frames']:
        fr.append({b: (Matrix(v['m']), Quaternion(v['q'])) for b, v in F.items()})
    rec['F'] = fr; rec['rest_m'] = {b: Matrix(m) for b, m in rec['rest'].items()}
    _SRC[name] = rec
    print(f'hg_motion: pose source {name} ({rec["kind"]}, {len(fr)} frames) from {f}')
    return rec


def _sample(rec, t):
    """-> {bone: (rig-space matrix, local quaternion)} at time t (loops a clip)"""
    F = rec['F']
    if len(F) == 1 or not rec.get('dur'): return F[0]
    x = (t * LAP_RATE / rec['dur']) % 1.0 * len(F); i = int(x) % len(F); j = (i + 1) % len(F); w = x - int(x)
    out = {}
    for b, (m0, q0) in F[i].items():
        m1, q1 = F[j][b]
        l = m0.to_translation().lerp(m1.to_translation(), w); r = m0.to_quaternion().slerp(m1.to_quaternion(), w)
        out[b] = (Matrix.Translation(l) @ r.to_matrix().to_4x4(), q0.slerp(q1, w))
    return out


# ------------------------------------------------------------------ small math
def _rot(M): return M.to_3x3().normalized()


def _frame(Y, X):
    """3x3 with columns X', Y, Z: Y exact, X' = X made orthogonal"""
    Y = Y.normalized(); X = (X - Y * X.dot(Y)); X = X.normalized() if X.length > 1e-6 else Y.orthogonal().normalized()
    return Matrix((X, Y, X.cross(Y))).transposed()


def _M(R3, head, s):
    M = R3.to_4x4() @ Matrix.Scale(s, 4); M.translation = head; return M


def _ik(S, W, Lu, Lf, P):
    """2-bone IK: elbow in the plane (S, W, pole point P). W is pulled in when out of reach. -> (E, W)"""
    d = W - S; D = d.length; dn = d.normalized()
    D = min(max(D, abs(Lu - Lf) * 1.02 + 1e-4), (Lu + Lf) * 0.995); W = S + dn * D
    a = (Lu * Lu + D * D - Lf * Lf) / (2 * D); h = math.sqrt(max(Lu * Lu - a * a, 0.0))
    v = (P - S); v = v - dn * v.dot(dn)
    v = v.normalized() if v.length > 1e-6 else dn.orthogonal().normalized()
    return S + dn * a + v * h, W


def _twist_y(q):
    """twist angle of quaternion q about local Y (swing-twist)"""
    return 2.0 * math.atan2(q.y, q.w)


# ------------------------------------------------------------------ per person state
class _St:
    pass


def _state(G):
    st = getattr(G, '_mot', None)
    if st is not None: return st
    st = _St(); rig = G.rig; st.snap = None
    st.rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    lib = _load(LAP_SRC)
    st.par = lib['parent']
    # hinge sign + palm normal (hand local) from the library pose (bent elbows, hands flat on the thighs)
    F = lib['F'][0]; st.sig = {}; st.pn = {}; st.pc = {}
    for sd in 'LR':
        Mu, Mf, Mh = F[f'upper_arm.{sd}'][0], F[f'forearm.{sd}'][0], F[f'hand.{sd}'][0]
        S, E, W = Mu.translation, Mf.translation, Mh.translation
        n = (E - S).cross(W - E).normalized(); st.sig[sd] = 1.0 if _rot(Mu).col[0].dot(n) >= 0 else -1.0
        r = st.rest; Hl = r[f'hand.{sd}'].inverted()
        a = (Hl @ r[f'palm.01.{sd}'].translation) - (Hl @ r[f'palm.04.{sd}'].translation)
        nl = V((0, 1, 0)).cross(a).normalized()
        if (_rot(Mh) @ nl).z > 0: nl = -nl          # palm faces DOWN onto the thigh in the library pose
        st.pn[sd] = nl
        # palm centre (hand local, unscaled): middle of the four metacarpals
        st.pc[sd] = sum((((Hl @ r[f'palm.0{k}.{sd}'].translation) + (Hl @ (r[f'palm.0{k}.{sd}'] @ V((0, rig.data.bones[f'palm.0{k}.{sd}'].length, 0))))) / 2 for k in (1, 2, 3, 4)), V()) / 4
    G._mot = st
    print(f'hg_motion {G.p.name}: hinge sign', st.sig, 'palm normal', {k: tuple(round(x, 2) for x in v) for k, v in st.pn.items()})
    return st


def _cur(G):
    """world matrices of the kit result (constraints evaluated)"""
    R = G.rig.matrix_world
    return {pb.name: R @ pb.matrix for pb in G.rig.pose.bones}


def _bones(sd, mode):
    b = [f'upper_arm.{sd}', f'forearm.{sd}']
    if mode != 'ik': b += [f'hand.{sd}'] + [f'{x}.{sd}' for x in FING]
    return b


# ------------------------------------------------------------------ mode choice
def _hand(q, sd): return getattr(q, 'left' if sd == 'L' else 'right', None)


def _is_desk(q): return isinstance(q.at, str) and q.at.split('.')[-1].startswith('desk')


def mode_of(q, sd):
    m = getattr(q, 'motion', None)
    if m in ('off', 'kit'): return 'kit'
    if isinstance(m, dict): m = m.get(sd, m.get('both'))
    if m in ('lap', 'desk', 'belly', 'ik'): return m
    if not ON and not m: return 'kit'
    if q.base != 'sit': return 'kit'
    h = _hand(q, sd)
    if h is None or h.kind in ('rest', 'lap'):
        if h is None and _is_desk(q) and DESK_MODE == 'desk': return 'desk'
        return 'lap'
    if h.kind == 'touch' and h.part == 'belly': return 'belly'
    return 'ik'


# ------------------------------------------------------------------ targets
def _person_axes(p):
    R3 = _rot(p.rig.matrix_world)
    return R3 @ V((1, 0, 0)), R3 @ V((0, -1, 0)), V((0, 0, 1))      # Lp (person's left), Fp (forward), Up


def _ray(kr, G, o, d, dist):
    """first hit on the scene that is NOT this person's own mesh -> (loc, normal, obj) or None"""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); own = set(o_.name for o_ in G.p.parts) | {G.body.name}
    oo = o.copy()
    for _ in range(6):
        hit, loc, nr, _i, ob, _m = sc.ray_cast(dg, oo, d, distance=dist)
        if not hit: return None
        if ob.name not in own and not ob.name.endswith('_kwarmc') and not ob.hide_render: return loc, nr, ob
        oo = loc + d * 0.002
    return None


def _desk_top(kr, G, C, Fp, Up):
    """desk surface in front of the chest: (top z, near edge distance from the chest along Fp) or None"""
    zs = []
    for f in (0.30, 0.40, 0.50):
        h = _ray(kr, G, C + Fp * f + Up * 0.25, V((0, 0, -1)), 0.75)
        if h and h[1].z > 0.8: zs.append(h[0].z)
    if not zs: return None
    zt = max(zs)
    edge = None
    for k in range(40):               # walk forward at 1.5 cm below the top until the slab starts
        f = 0.05 + 0.0125 * k
        h = _ray(kr, G, C + Fp * f + V((0, 0, zt + 0.02 - C.z)), V((0, 0, -1)), 0.04)
        if h: edge = f; break
    return zt, (edge if edge is not None else 0.18)


def _lap(G, st, sd, cur, t, s):
    lib = _sample(_load(LAP_SRC), t); r = st.rest
    Tl, Hl = lib[f'thigh.{sd}'][0], lib[f'hand.{sd}'][0]; Cl, El = lib['spine.003'][0], lib[f'forearm.{sd}'][0]
    Tw, Cw = cur[f'thigh.{sd}'], cur['spine.003']
    Rt = _rot(Tw) @ _rot(Tl).transposed()
    W = Tw.translation + Rt @ (Hl.translation - Tl.translation) * s * _ratio(G, st, sd)
    H = Rt @ _rot(Hl)
    P = Cw.translation + (_rot(Cw) @ _rot(Cl).transposed()) @ (El.translation - Cl.translation) * s
    fq = {b: lib[f'{b}.{sd}'][1] for b in FING}
    return W, H, P, fq


def _ratio(G, st, sd):
    """this body's thigh length over the library body's (the bake was made on f_young_hispanic)"""
    rm = _load(LAP_SRC)['rest_m']; b = f'thigh.{sd}'
    lib_len = _load(LAP_SRC).get('_tl', {}).get(sd)
    if lib_len is None:
        # bone length from the rest head/tail is not stored: use the thigh -> shin head distance
        lib_len = (rm[f'shin.{sd}'].translation - rm[b].translation).length; _load(LAP_SRC).setdefault('_tl', {})[sd] = lib_len
    cur_len = (st.rest[f'shin.{sd}'].translation - st.rest[b].translation).length
    return cur_len / max(lib_len, 1e-6)


def _hand_rot(st, sd, Yw, Nw):
    """hand rotation whose fingers (local Y) point along Yw and palm normal along Nw"""
    nl = st.pn[sd]; Lm = Matrix((V((0, 1, 0)), nl, V((0, 1, 0)).cross(nl))).transposed()
    Nw = (Nw - Yw.normalized() * Nw.dot(Yw.normalized())).normalized(); Yw = Yw.normalized()
    Wm = Matrix((Yw, Nw, Yw.cross(Nw))).transposed()
    return Wm @ Lm.transposed()


def _desk(kr, G, st, sd, cur, t, s, Lu, Lf):
    Lp, Fp, Up = _person_axes(G.p); sg = 1.0 if sd == 'L' else -1.0
    C = cur['spine.003'].translation; S = cur[f'upper_arm.{sd}'].translation
    dk = _desk_top(kr, G, C, Fp, Up)
    if dk is None: return None
    zt, edge = dk
    rf = 0.032 * s / 0.873        # forearm skin radius near the wrist (+ sleeve)
    # elbow: on the near desk edge (or just off it), close to the body (not splayed), at forearm height
    lib = _sample(_load(LAP_SRC), t)
    Eg = C + Lp * sg * 0.19 * s / 0.873 + Fp * (edge + 0.03)
    Eg.z = zt + rf + 0.004
    v = Eg - S
    if v.length > Lu:             # elbow cannot reach the desk -> keep it hanging under the shoulder toward the goal
        Eg = S + v.normalized() * Lu
    # forearm forward and a little inward, wrist on the desk, hands ~12 cm off the midline
    dirh = (Fp * math.cos(math.radians(24)) - Lp * sg * math.sin(math.radians(24))).normalized()
    W = Eg + dirh * Lf; W.z = zt + rf * 0.85 + 0.004
    # fingers relaxed on the top: a little more inward, tipped 6 deg down, palm down
    yf = (Fp * math.cos(math.radians(34)) - Lp * sg * math.sin(math.radians(34))); yf.z = 0; yf = yf.normalized()
    yf = (yf * math.cos(math.radians(6)) - V((0, 0, 1)) * math.sin(math.radians(6))).normalized()
    H = _hand_rot(st, sd, yf, V((0, 0, -1)))
    P = Eg + V((0, 0, -0.3))
    fq = _close(st, sd, {b: Quaternion().slerp(lib[f'{b}.{sd}'][1], 0.40) for b in FING}, CLOSE)
    return W, H, P, fq, zt


CLOSE = float(os.environ.get('KW_HG_CLOSE', '0.6'))        # finger splay closed on belly / desk contacts
BELLY_UP = float(os.environ.get('KW_HG_BELLY_UP', '0.09'))   # m above spine.001 (navel ~ +0.06, stomach +0.09)


def _close(st, sd, fq, k):
    """close the finger splay of the HG rest hand: turn index/ring/pinky .01 a share k toward the middle finger"""
    dm = st.rest[f'f_middle.01.{sd}'].col[1].to_3d().normalized()
    for f in ('f_index', 'f_ring', 'f_pinky'):
        b = f'{f}.01'; R = st.rest[f'{b}.{sd}'].to_3x3().normalized()
        d = R.col[1].normalized(); qa = d.rotation_difference(d.lerp(dm, k).normalized())
        qr = R.to_quaternion(); fq[b] = (qr.inverted() @ qa @ qr) @ fq[b]
    return fq


def _belly(kr, G, st, sd, cur, t, s, both, zmin=None):
    """palm flat on the tee over the stomach (just above the navel), fingers across toward the other side; both hands:
    the right one higher, the left one lower, side by side.  At a desk the palm centre stays >= zmin (above the top)."""
    Lp, Fp, Up = _person_axes(G.p); sg = 1.0 if sd == 'L' else -1.0
    A = cur['spine.001'].translation; k = s / 0.873
    zoff = (0.035 if sd == 'R' else -0.03) * k if both else 0.0
    base = A + Up * (BELLY_UP * k + zoff)
    if zmin is not None and base.z < zmin + zoff: base.z = zmin + zoff
    pts = []
    for off in ((0.105 if both else 0.10) * k, (0.0 if both else -0.04) * k):     # wrist-end and finger-end belly points
        h = None
        for sh in (0.0, -0.015, 0.015, -0.03, 0.03):     # holes in the torso-only probe: nudge inward / up / down
            o = base + Lp * sg * (off + (sh if abs(sh) < 0.02 else 0) * -1) + Up * (sh if abs(sh) >= 0.02 else 0) + Fp * 0.45
            h = _torso_ray(G, o, -Fp)
            if h is not None: break
        if h is None:
            print(f'hg_motion belly {G.p.name} {sd}: no torso hit at {off:.3f}'); return None
        pts.append(h)
    (Pa, na), (Pb, nb) = pts
    n = (na + nb).normalized()
    yf = (Pb - Pa); yf = yf - n * yf.dot(n); yf = yf.normalized() * math.cos(math.radians(14)) - Up * math.sin(math.radians(14))
    H = _hand_rot(st, sd, yf, -n)
    # palm centre 1.6 cm (palm half thickness) + 4 mm off the OUTERMOST cloth over that skin point (tee, open coat or
    # flannel flap: torso parts of the cloth only, sleeves excluded); CLOTH off the skin when no cloth is found
    pc = H @ (st.pc[sd] * s)
    co = max(_cloth_off(G, Pa, n), _cloth_off(G, Pb, n), _cloth_off(G, (Pa + Pb) / 2, n))     # flat hand ON an open coat flap
    W = Pa + n * (0.016 * k + co) - pc
    if os.environ.get('KW_HG_MOTION_DBG'):
        C = cur['spine.003'].translation; loc = lambda x: tuple(round(100 * (x - C).dot(a), 1) for a in (Lp, Fp, Up))
        print(f'hg_motion belly {sd}: Pa {loc(Pa)} Pb {loc(Pb)} n {tuple(round(x, 2) for x in n)} pc {tuple(round(100 * x, 1) for x in pc)} yf {tuple(round(x, 2) for x in yf)}')
    S = cur[f'upper_arm.{sd}'].translation
    P = S - Up * 0.45 + Lp * sg * 0.10 - Fp * 0.12
    lib = _sample(_load(LAP_SRC), t)
    fq = _close(st, sd, {b: Quaternion().slerp(lib[f'{b}.{sd}'][1], 0.20) for b in FING}, CLOSE)     # near-flat, together
    return W, H, P, fq


CLOTH = float(os.environ.get('KW_HG_CLOTH', '0.011'))      # m skin -> outside of a tee / top over the belly


def _cloth_torso(G):
    """per cloth mesh: polygons whose vertices are NOT arm-weighted (no sleeves) - cached"""
    c = getattr(G, '_mot_cloth', None)
    if c is not None: return c
    c = []
    for o in G.meshes:
        nm = o.name.upper()
        if o is G.body or o.hide_render or any(k in nm for k in ('HAIR', 'EYE', 'TEETH', 'BROW', 'LASH', 'TONGUE', 'SHOE', 'SNEAKER', 'BOOT', 'JEANS', 'TROUSER', 'CHINO', 'PANTS')): continue
        vg = {g.index: g.name for g in o.vertex_groups}
        arm = [sum(g.weight for g in v.groups if vg.get(g.group, '').split('.')[0] in ('upper_arm', 'forearm', 'hand', 'shoulder')) > 0.3 for v in o.data.vertices]
        polys = [list(p.vertices) for p in o.data.polygons if not any(arm[i] for i in p.vertices)]
        if polys: c.append((o, len(o.data.vertices), polys))
    G._mot_cloth = c
    print(f'hg_motion {G.p.name}: belly cloth layers', [(o.name, len(pl)) for o, _, pl in c])
    return c


def _cloth_bvh(G):
    """cloth torso BVHs (sleeves excluded by bone weight), cached per frame.  Topology modifiers (subsurf, mask, weld...)
    are switched off while reading so the vertex order matches the weights; armature + displace stay."""
    from mathutils.bvhtree import BVHTree
    key = bpy.context.scene.frame_current; c = getattr(G, '_mot_cbvh', None)
    if c is not None and c[0] == key: return c[1]
    lay = _cloth_torso(G); off = []
    for o, _nv, _pl in lay:
        for m in o.modifiers:
            if m.type not in ('ARMATURE', 'DISPLACE') and m.show_viewport: m.show_viewport = False; off.append(m)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []
    try:
        for o, nv, polys in lay:
            ev = o.evaluated_get(dg); me = ev.to_mesh(); W = ev.matrix_world
            if len(me.vertices) == nv: out.append((o.name, BVHTree.FromPolygons([W @ v.co for v in me.vertices], polys)))
            else: print('hg_motion cloth skip (topology)', o.name, len(me.vertices), nv)
            ev.to_mesh_clear()
    finally:
        for m in off: m.show_viewport = True
        if off: bpy.context.view_layer.update()
    G._mot_cbvh = (key, out); return out


def _seg_d(q, a, b):
    ab = b - a; x = max(0.0, min(1.0, (q - a).dot(ab) / max(ab.dot(ab), 1e-9))); return (q - (a + ab * x)).length


def _cloth_off(G, P, n):
    """m from skin point P (outward normal n) to just outside the outermost torso cloth within 7 cm (sleeves are
    not in the torso cloth, see _cloth_torso)"""
    best = CLOTH - 0.004
    for nm, bv in _cloth_bvh(G):
        loc, _nr, _i, _d = bv.ray_cast(P + n * 0.07, -n, 0.072); hit = loc
        if hit is not None: best = max(best, (hit - P).dot(n))
        if os.environ.get('KW_HG_MOTION_DBG'): print('hg_motion cloth', nm, None if hit is None else round(1000 * (hit - P).dot(n), 1), 'mm')
    return best + 0.004


def _torso_ray(G, o, d):
    """hit on this person's torso skin only (heads_hg ARMC probe: no arms, no hands) -> (loc, normal)"""
    import heads_hg as HH
    HH._armc_setup(G); bv = HH._armc_bvh(G)
    loc, nr, _i, _d = bv.ray_cast(o, d.normalized(), 1.0)
    if loc is None: return None
    if nr.dot(d) > 0: nr = -nr
    return loc, nr.normalized()


def _body_ray(G, o, d):
    """hit on this person's evaluated body + clothes (the tee surface) -> (loc, normal)"""
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for ob in [G.body] + [m for m in G.meshes if m is not G.body and not m.hide_render]:
        nm = ob.name.lower()
        if any(k in nm for k in ('hair', 'eye', 'teeth', 'brow', 'lash', 'tongue', 'shoe')): continue
        ev = ob.evaluated_get(dg); Mi = ev.matrix_world.inverted()
        ok, loc, nr, _ = ev.ray_cast(Mi @ o, (Mi.to_3x3() @ d).normalized())
        if ok:
            lw = ev.matrix_world @ loc; nw = (Mi.to_3x3().transposed() @ nr).normalized()
            if best is None or (lw - o).length < (best[0] - o).length: best = (lw, nw)
    return best


# ------------------------------------------------------------------ arm build
def _chain(G, st, sd, S, W, H, P, Lu, Lf, s, fq, cur):
    W0 = W.copy()
    E, W = _ik(S, W, Lu, Lf, P)
    E, W = _clear(G, sd, S, E, W, Lu, Lf)
    if os.environ.get('KW_HG_MOTION_DBG'):
        Lp, Fp, Up = _person_axes(G.p); C = cur['spine.003'].translation
        loc = lambda x: tuple(round(100 * (x - C).dot(a), 1) for a in (Lp, Fp, Up))
        print(f'hg_motion chain {G.p.name} {sd}: S {loc(S)} E {loc(E)} W {loc(W)} goal {loc(W0)} (cm: left, fwd, up of chest) Lu {Lu:.3f} Lf {Lf:.3f}')
    n = (E - S).cross(W - E)
    if n.length < 1e-6: n = _rot(cur[f'upper_arm.{sd}']).col[0]
    n = n.normalized() * st.sig[sd]
    Ru = _frame(E - S, n); Rf0 = _frame(W - E, n)
    out = {f'upper_arm.{sd}': _M(Ru, S, s)}
    rr = (st.rest[f'forearm.{sd}'].to_3x3().inverted() @ st.rest[f'hand.{sd}'].to_3x3()).to_quaternion()
    if H is None: H = _rot(cur[f'hand.{sd}'])
    rel = (Rf0 @ rr.to_matrix()).inverted() @ H
    tw = _twist_y(rel.to_quaternion())
    Rf = Rf0 @ Matrix.Rotation(FTW_K * tw, 3, 'Y')
    out[f'forearm.{sd}'] = _M(Rf, E, s)
    if fq is None: return out, E, W
    out[f'hand.{sd}'] = _M(H, W, s)
    for b in FING:                       # FK under the new hand, local rotations from the pose source
        nm = f'{b}.{sd}'; pn = st.par[nm]; Mp = out[pn]
        Ml = st.rest[pn].inverted() @ st.rest[nm]
        out[nm] = Mp @ Ml @ fq[b].to_matrix().to_4x4()
    return out, E, W


def _clear(G, sd, S, E, W, Lu, Lf):
    """swing the elbow about the shoulder-wrist axis (outward first, then back) until the upper arm and forearm skin
    clear the torso by GAP; the wrist never moves (contacts stay)"""
    try:
        import heads_hg as HH
        A = HH._armc_setup(G); bv = HH._armc_bvh(G)
    except Exception as e:
        print('hg_motion clear skipped', repr(e)); return E, W
    gp = GAP + (OUTER_GAP if any(any(k in o.name.upper() for k in OUTER) for o, _, _ in _cloth_torso(G)) else 0.0)
    ru = A['rad'][(sd, 'upper_arm')] + gp; rf = A['rad'][(sd, 'forearm')] + gp

    def pen(Ec):
        worst = -1.0
        for a, b, r, lo, hi in ((S, Ec, ru, 0.35, 1.0), (Ec, W, rf, 0.0, 0.55)):
            for i in range(6):
                x = lo + (hi - lo) * i / 5; q = a.lerp(b, x)
                nr = bv.find_nearest(q)
                if nr[0] is None: continue
                loc, nrm = nr[0], nr[1]; dv = q - loc; inside = dv.dot(nrm) < 0
                d = -dv.length if inside else dv.length
                worst = max(worst, r - d)
        return worst
    p0 = pen(E)
    if p0 <= 0: return E, W
    ax = (W - S).normalized(); best = (p0, E)
    for deg in (6, -6, 12, -12, 18, 24, 30, 36, 45):
        Ec = S + Matrix.Rotation(math.radians(deg), 3, ax) @ (E - S)
        pc = pen(Ec)
        if pc < best[0]: best = (pc, Ec)
        if pc <= 0: break
    return best[1], W


# ------------------------------------------------------------------ frame hooks
def restore(kr):
    """before the kit poses the next frame: give the arm bones back to the kit follow"""
    for ra in kr.actors.values():
        G = getattr(ra.p, 'hg', None); st = getattr(G, '_mot', None) if G is not None else None
        if st is None or not st.snap: continue
        for nm, mb in st.snap.items():
            pb = G.rig.pose.bones[nm]; pb.matrix_basis = mb
            for c in pb.constraints:
                if c.name == 'kw_follow': c.mute = False
        st.snap = None
    bpy.context.view_layer.update()


def apply(kr, shot, u, t):
    """after Graft.frame: HG arms for the motion people"""
    any_ = False
    for a, ps in shot.cast.items():
        ra = kr.actors[a]; G = getattr(ra.p, 'hg', None)
        if G is None: continue
        qa, qb, w = ps.at_time(u)
        modes = {sd: (mode_of(qa, sd), mode_of(qb, sd)) for sd in 'LR'}
        if all(m == ('kit', 'kit') for m in modes.values()): continue
        any_ |= _apply_person(kr, ra, G, qa, qb, w, modes, t)
    if any_: bpy.context.view_layer.update()


def _solve(kr, G, st, sd, q, mode, cur, t):
    if mode == 'kit': return None
    s = _rot_scale(cur[f'upper_arm.{sd}'])
    Lu = G.rig.data.bones[f'upper_arm.{sd}'].length * s
    Lf = G.rig.data.bones[f'forearm.{sd}'].length * s
    S = cur[f'upper_arm.{sd}'].translation
    if mode == 'desk':
        r = _desk(kr, G, st, sd, cur, t, s, Lu, Lf)
        if r is None: mode = 'lap'
        else:
            W, H, P, fq, zt = r; out, E, W = _chain(G, st, sd, S, W, H, P, Lu, Lf, s, fq, cur)
            return out
    if mode == 'belly':
        both = all(_hand(q, x) is not None and _hand(q, x).kind == 'touch' and _hand(q, x).part == 'belly' for x in 'LR')
        zmin = None
        if _is_desk(q):
            Lp, Fp, Up = _person_axes(G.p); dk = _desk_top(kr, G, cur['spine.003'].translation, Fp, Up)
            if dk is not None: zmin = dk[0] + 0.075      # palm centre above the desk top (heads_hg ARMC_DESK_UP)
        r = _belly(kr, G, st, sd, cur, t, s, both, zmin)
        if r is None: mode = 'ik'
        else:
            W, H, P, fq = r; out, E, W = _chain(G, st, sd, S, W, H, P, Lu, Lf, s, fq, cur); return out
    if mode == 'lap':
        W, H, P, fq = _lap(G, st, sd, cur, t, s)
        out, E, W = _chain(G, st, sd, S, W, H, P, Lu, Lf, s, fq, cur); return out
    # 'ik': the kit hand (and its props / finger contacts) stays exactly where it is; only the elbow is re-solved
    Lp, Fp, Up = _person_axes(G.p); sg = 1.0 if sd == 'L' else -1.0
    W = cur[f'hand.{sd}'].translation
    P = S + Lp * sg * 0.20 - Up * 0.50 - Fp * 0.10
    out, E, W2 = _chain(G, st, sd, S, W, None, P, Lu, Lf, s, None, cur)
    if (W2 - W).length > 0.003:          # out of reach: keep the kit arm (never detach a held prop from the hand)
        return None
    return out


def _rot_scale(M): return M.to_3x3().col[1].length


def _blend(A, B, w):
    out = {}
    for k in set(A) | set(B):
        a, b = A.get(k), B.get(k)
        if a is None or b is None: out[k] = a or b; continue
        la, lb = a.translation, b.translation; s = _rot_scale(a)
        r = a.to_quaternion().slerp(b.to_quaternion(), w)
        out[k] = _M(r.to_matrix(), la.lerp(lb, w), s)
    return out


def _apply_person(kr, ra, G, qa, qb, w, modes, t):
    if qb.base == 'sit' and getattr(G, '_jeans_masked', False) and not getattr(G, '_seat_masked', False): _seat_mask(G)
    st = _state(G); cur = _cur(G); rig = G.rig; Ri = rig.matrix_world.inverted()
    res = {}
    for sd in 'LR':
        ma, mb = modes[sd]
        B = _solve(kr, G, st, sd, qb, mb, cur, t)
        if w < 1.0 and (ma != mb):
            A = _solve(kr, G, st, sd, qa, ma, cur, t)
            names = set(_bones(sd, ma if A is not None else 'ik')) | set(_bones(sd, mb if B is not None else 'ik'))
            kitc = {nm: cur[nm] for nm in names}
            A = dict(kitc, **(A or {})); B = dict(kitc, **(B or {}))
            res.update(_blend(A, B, w))
        elif B is not None: res.update(B)
    if not res: return False
    if st.snap is None: st.snap = {}
    for nm in res:
        pb = rig.pose.bones[nm]
        if nm not in st.snap: st.snap[nm] = pb.matrix_basis.copy()
        for c in pb.constraints:
            if c.name == 'kw_follow': c.mute = True
    # parents are gone (heads_hg unparents every mapped bone), so the order does not matter
    for nm, Mw in res.items(): rig.pose.bones[nm].matrix = Ri @ Mw
    if os.environ.get('KW_HG_MOTION_DBG'):
        print('hg_motion', G.p.name, round(t, 2), {sd: modes[sd] for sd in 'LR'}, 'w', round(w, 2))
    return True


# ------------------------------------------------------------------ gates (test only: KW_HG_GATE=1)
def clip_fraction(G):
    """HG's own clipping metric (base_clothing._calc_percentage_clipping_vertices): share of cloth vertices whose
    closest body point lies in FRONT of them (angle to the body normal < 90 deg).  Body masks off while measuring."""
    from mathutils.bvhtree import BVHTree
    masks = [m for m in G.body.modifiers if m.type == 'MASK' and m.show_viewport]
    for m in masks: m.show_viewport = False
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    try:
        ev = G.body.evaluated_get(dg); me = ev.to_mesh(); W = ev.matrix_world
        bv = BVHTree.FromPolygons([W @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); ev.to_mesh_clear()
        out = {}
        for o in G.meshes:
            if o is G.body or o.hide_render: continue
            nm = o.name.lower()
            if any(k in nm for k in ('hair', 'eye', 'teeth', 'brow', 'lash', 'tongue', 'kwarmc')): continue
            if 'COAT' not in o.name.upper() and any('COAT' in m_.name.upper() for m_ in G.meshes if not m_.hide_render) and \
                    any(k in o.name.upper() for k in ('SHIRT', 'TOP', 'SWEATER')): continue     # under a coat: pushed in on purpose (heads_hg kw_layer), unseen
            e2 = o.evaluated_get(dg); m2 = e2.to_mesh(); W2 = e2.matrix_world; n = 0; k = 0
            for v in m2.vertices:
                q = W2 @ v.co; loc, nr, _i, d = bv.find_nearest(q, 0.05)
                if loc is None: continue
                k += 1
                if (loc - q).dot(nr) > 0 and d > 0.0015: n += 1       # body surface is outside the cloth vertex
            e2.to_mesh_clear(); out[o.name] = n / max(k, 1)
        return out
    finally:
        for m in masks: m.show_viewport = True
        bpy.context.view_layer.update()


def gate(kr, shot, t):
    """per frame print: cloth clipping (<= 0.05 on seated poses), arm-in-torso, fingertips below a desk top"""
    for a, ps in shot.cast.items():
        ra = kr.actors[a]; G = getattr(ra.p, 'hg', None)
        if G is None: continue
        qa, qb, w = ps.at_time(t - shot.t)
        try: cf = clip_fraction(G)
        except Exception as e: cf = {'err': repr(e)}
        worst = max([v for v in cf.values() if isinstance(v, float)] or [0.0])
        tips = {}
        Lp, Fp, Up = _person_axes(G.p); C = (G.rig.matrix_world @ G.rig.pose.bones['spine.003'].head)
        dk = _desk_top(kr, G, C, Fp, Up) if _is_desk(qb) else None
        if dk is not None:
            for sd in 'LR':
                z = min((G.rig.matrix_world @ G.rig.pose.bones[f'{f}.03.{sd}'].tail).z for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky'))
                tips[sd] = round(1000 * (z - dk[0]), 1)
        print(f'HG_GATE {G.p.name} t={t:.2f} base={qb.base} at={qb.at} modes={[mode_of(qb, s_) for s_ in "LR"]} '
              f'clip={round(worst, 4)} {"PASS" if worst <= 0.05 or qb.base != "sit" else "FAIL"} cloth={ {k: round(v, 4) for k, v in cf.items() if isinstance(v, float)} } '
              f'tip_above_desk_mm={tips}', flush=True)


# ------------------------------------------------------------------ graft-time cloth fix (seated hips)
JEANS_EDGE = float(os.environ.get('KW_HG_JEANS_EDGE', '0.015'))     # m: jeans stay visible this close to a tee opening (hem)


TEE_OUT = float(os.environ.get('KW_HG_TEE_OUT', '0.009'))
TEE_BAND = 0.06
SEAT_EDGE = 0.012


def prepare(kr):
    """Seated HG people: the jeans waistband poked through the tee at the hip (bed sit, Maya).  Mask the jeans where
    the tee covers it in the rest pose (outward ray hits the tee), eroded, and never within JEANS_EDGE of a tee opening,
    the same way heads_hg._hide_under masks the skin under the clothes."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    import heads_hg as HH
    for ra in kr.actors.values():
        G = getattr(ra.p, 'hg', None)
        if G is None or getattr(G, '_jeans_masked', False): continue
        tee = next((o for o in G.meshes if any(k in o.name.upper() for k in ('SHIRT', 'TOP', 'SWEATER', 'BLOUSE'))), None)
        jeans = next((o for o in G.meshes if any(k in o.name.upper() for k in ('JEANS', 'TROUSER', 'PANTS'))), None)
        if tee is None or jeans is None: continue
        tw = HH._mix_world(tee); tp = [list(pl.vertices) for pl in tee.data.polygons]
        bv = BVHTree.FromPolygons([V(x) for x in tw], tp)
        cnt = {}
        for pl in tee.data.polygons:
            for k in pl.edge_keys: cnt[k] = cnt.get(k, 0) + 1
        edge = [tw[v] for v in sorted({v for k, c in cnt.items() if c == 1 for v in k})]
        ke = KDTree(len(edge)); [ke.insert(x, j) for j, x in enumerate(edge)]; ke.balance()
        jw = HH._mix_world(jeans); nr = HH._vnorm(jw, [list(pl.vertices) for pl in jeans.data.polygons]); n = len(jw)
        hid = np.array([bv.ray_cast(V(jw[i]) + V(nr[i]) * 0.0005, V(nr[i]), 0.05)[0] is not None for i in range(n)])
        kd = KDTree(n); [kd.insert(c, i) for i, c in enumerate(jw)]; kd.balance()
        keep = np.array([hid[i] and all(hid[j] for _, j, _ in kd.find_range(jw[i], 0.015)) and ke.find(jw[i])[2] > JEANS_EDGE for i in range(n)])
        G._jeans_rest_hid = hid
        vg = jeans.vertex_groups.get('kw_hide_tee') or jeans.vertex_groups.new(name='kw_hide_tee')
        vg.add([int(i) for i in np.where(keep)[0]], 1.0, 'REPLACE')
        m = jeans.modifiers.new('kw_hide_tee', 'MASK'); m.vertex_group = 'kw_hide_tee'; m.invert_vertex_group = True
        jeans.modifiers.move(jeans.modifiers.find('kw_hide_tee'), 0)
        G._jeans_masked = True
        print(f'hg_motion {G.p.name}: {int(keep.sum())} of {n} {jeans.name} verts masked under {tee.name}')
        # the seated hip pushes the jeans OUT through the lower tee (outside the rest cover, so the mask cannot help):
        # the tee's lower band stands TEE_OUT proud along its posed normals, full at the hem, 0 at TEE_BAND above it
        zw = (G.rig.matrix_world @ G.rig.data.bones['spine.001'].head_local).z
        hem = [x for x in edge if x[2] < zw]
        if hem and TEE_OUT > 0:
            kh = KDTree(len(hem)); [kh.insert(x, j) for j, x in enumerate(hem)]; kh.balance()
            vt = tee.vertex_groups.get('kw_hem') or tee.vertex_groups.new(name='kw_hem')
            for i in range(len(tw)):
                d = kh.find(tw[i])[2]; wv = max(0.0, 1.0 - d / TEE_BAND) if tw[i][2] < zw + 0.02 else 0.0
                if wv > 0: vt.add([i], wv, 'REPLACE')
            md = tee.modifiers.new('kw_hem_out', 'DISPLACE'); md.direction = 'NORMAL'; md.mid_level = 0.0; md.strength = TEE_OUT; md.vertex_group = 'kw_hem'
            print(f'hg_motion {G.p.name}: tee hem band {TEE_OUT * 1000:.0f} mm out over {TEE_BAND * 100:.0f} cm')


def _eval_np(objs):
    """{obj: (world coords, world normals)} with topology modifiers off (vertex order = mesh data)"""
    import numpy as np
    off = []
    for o in objs:
        for m in o.modifiers:
            if m.type not in ('ARMATURE', 'DISPLACE') and m.show_viewport: m.show_viewport = False; off.append(m)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = {}
    try:
        for o in objs:
            ev = o.evaluated_get(dg); me = ev.to_mesh(); W = ev.matrix_world; R3 = W.to_3x3()
            out[o] = (np.array([tuple(W @ v.co) for v in me.vertices]), np.array([tuple((R3 @ v.normal).normalized()) for v in me.vertices]))
            ev.to_mesh_clear()
    finally:
        for m in off: m.show_viewport = True
        bpy.context.view_layer.update()
    return out


def _seat_mask(G):
    """first seated frame: jeans vertices the tee covers IN THIS POSE (the hip flexes the jeans up under / through the
    tee side) join the kw_hide_tee mask; 1.2 cm kept at the tee openings"""
    if getattr(G, '_seat_masked', False): return
    G._seat_masked = True
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    tee = next((o for o in G.meshes if any(k in o.name.upper() for k in ('SHIRT', 'TOP', 'SWEATER', 'BLOUSE'))), None)
    jeans = next((o for o in G.meshes if any(k in o.name.upper() for k in ('JEANS', 'TROUSER', 'PANTS'))), None)
    if tee is None or jeans is None or jeans.vertex_groups.get('kw_hide_tee') is None: return
    E = _eval_np([tee, jeans]); tw, _tn = E[tee]; jw, jn = E[jeans]
    bv = BVHTree.FromPolygons([V(x) for x in tw], [list(p.vertices) for p in tee.data.polygons])
    cnt = {}
    for pl in tee.data.polygons:
        for k in pl.edge_keys: cnt[k] = cnt.get(k, 0) + 1
    edge = [tw[v] for v in sorted({v for k, c in cnt.items() if c == 1 for v in k})]
    ke = KDTree(len(edge)); [ke.insert(x, j) for j, x in enumerate(edge)]; ke.balance()
    n = len(jw)
    # covered (tee outside within 5 cm), or poking: under the tee in REST but now the tee is just INSIDE it (within
    # 2 cm).  The rest condition matters: below the hem the seated tee tucks under the jeans, those stay visible.
    rh = getattr(G, '_jeans_rest_hid', None)
    # only verts that were under the tee in REST (the hem margin kept by JEANS_EDGE): a seated tee folds over the thighs
    # and an outward ray from a visible thigh vertex can hit it -> holes in the jeans (tested, Maya f635)
    if rh is None: return
    hid = np.array([bool(rh[i]) and (bv.ray_cast(V(jw[i]) - V(jn[i]) * 0.002, V(jn[i]), 0.05)[0] is not None or
                    bv.ray_cast(V(jw[i]) + V(jn[i]) * 0.0005, -V(jn[i]), 0.05)[0] is not None) for i in range(n)])
    kd = KDTree(n); [kd.insert(c, i) for i, c in enumerate(jw)]; kd.balance()
    keep = [i for i in range(n) if hid[i] and ke.find(jw[i])[2] > SEAT_EDGE]
    jeans.vertex_groups['kw_hide_tee'].add(keep, 1.0, 'REPLACE')
    print(f'hg_motion {G.p.name}: seated pose, {len(keep)} {jeans.name} verts under the tee masked')
