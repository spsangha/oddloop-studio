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
LAP_UP = float(os.environ.get('KW_HG_LAP_UP', '0.016'))             # m: lap hands lifted onto the trouser cloth
LAP_RATE = float(os.environ.get('KW_HG_LAP_RATE', '0.45'))           # clip playback rate (1.0 = HG speed; the loop is 1.7 s)
DESK_MODE = os.environ.get('KW_HG_DESK', 'desk')                     # desk | lap
FTW_K = 0.65            # forearm share of the hand twist (no twist bones in the HG arm; same value as heads_hg)
LEG_CLEAR = float(os.environ.get('KW_HG_LEG_CLEAR', '0.004'))   # m forearm skin over the trouser cloth (0 = off)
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


def _conv(st, smp):
    """bake-rig sample -> this rig's bone conventions (see _state K)"""
    K = st.K; out = {}
    for b, (M, q) in smp.items():
        k = K.get(b)
        out[b] = (M, q) if k is None else (M @ k.to_matrix().to_4x4(), k.inverted() @ q @ k)
    return out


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
    # bone-roll conventions differ between HG rigs (Sam's hand / finger bones are rolled ~90 deg against the bake rig):
    # K[b] maps the bake rig's bone frame to this rig's, so world matrices and LOCAL finger rotations carry over
    # anatomically (curl stays curl, not spread)
    st.K = {}
    for b, Rl in lib['rest_m'].items():
        if b in st.rest: st.K[b] = (_rot(Rl).inverted() @ _rot(st.rest[b])).to_quaternion()
    kmax = {b: round(math.degrees(q.angle), 0) for b, q in st.K.items() if q.angle > math.radians(10)}
    if kmax: print(f'hg_motion {G.p.name}: bone frames differ from the bake rig (deg)', dict(list(kmax.items())[:12]), '...' if len(kmax) > 12 else '')
    F = _conv(st, lib['F'][0]); st.sig = {}; st.pn = {}; st.pc = {}; st.ax = {}
    for sd in 'LR':
        Mu, Mf, Mh = F[f'upper_arm.{sd}'][0], F[f'forearm.{sd}'][0], F[f'hand.{sd}'][0]
        S, E, W = Mu.translation, Mf.translation, Mh.translation
        n = (E - S).cross(W - E).normalized(); st.sig[sd] = 1.0 if _rot(Mu).col[0].dot(n) >= 0 else -1.0
        r = st.rest; Hl = r[f'hand.{sd}'].inverted()
        a = (Hl @ r[f'palm.01.{sd}'].translation) - (Hl @ r[f'palm.04.{sd}'].translation)
        nl = V((0, 1, 0)).cross(a).normalized()
        if (_rot(Mh) @ nl).z > 0: nl = -nl          # palm faces DOWN onto the thigh in the library pose
        st.pn[sd] = nl
        ax = a - V((0, 1, 0)) * a.dot(V((0, 1, 0))); st.ax[sd] = ax.normalized()     # across the palm = spread direction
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
    if m in ('lap', 'desk', 'belly', 'ik', 'hang'): return m
    if not ON and not m: return 'kit'
    if q.base != 'sit':
        # standing (round 3): a free hand hangs relaxed ('hang': kit arm placement, HG hand + fingers); a hand at the
        # mouth keeps the kit hand but gets a low elbow ('ik' with the mouth pole); every other hand job stays 'kit'
        h = _hand(q, sd)
        if q.base == 'stand' and HANG and (h is None or h.kind == 'rest'): return 'hang'
        if q.base == 'stand' and h is not None and h.kind == 'touch' and h.part == 'mouth': return 'ik'
        return 'kit'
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


def _ray(kr, G, o, d, dist, big=0.0, step=0.002):
    """first hit on the scene that is NOT this person's own mesh (and, with big > 0, not a small prop: both footprint
    sides under `big` m, e.g. bottles or a mug standing on the desk) -> (loc, normal, obj) or None"""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); own = set(o_.name for o_ in G.p.parts) | {G.body.name}
    oo = o.copy()
    for _ in range(6 if step >= 0.002 else 16):
        hit, loc, nr, _i, ob, _m = sc.ray_cast(dg, oo, d, distance=dist)
        if not hit: return None
        if ob.name not in own and not ob.name.endswith('_kwarmc') and not ob.hide_render and not (big and max(ob.dimensions.x, ob.dimensions.y) < big):
            return loc, nr, ob
        oo = loc + d * step
    return None


def _desk_top(kr, G, C, Fp, Up):
    """desk surface in front of the chest: (top z, near edge distance from the chest along Fp) or None"""
    zs = []
    for f in (0.30, 0.40, 0.50):
        h = _ray(kr, G, C + Fp * f + Up * 0.25, V((0, 0, -1)), 0.75, big=0.4)   # the desk, never a bottle cap
        if h and h[1].z > 0.8: zs.append(h[0].z)
    if not zs: return None
    zt = max(zs)
    edge = None
    for k in range(40):               # walk forward at 1.5 cm below the top until the slab starts
        f = 0.05 + 0.0125 * k
        h = _ray(kr, G, C + Fp * f + V((0, 0, zt + 0.02 - C.z)), V((0, 0, -1)), 0.04, big=0.4)
        if h: edge = f; break
    return zt, (edge if edge is not None else 0.18)


def _lap(G, st, sd, cur, t, s):
    lib = _conv(st, _sample(_load(LAP_SRC), t)); r = st.rest
    Tl, Hl = lib[f'thigh.{sd}'][0], lib[f'hand.{sd}'][0]; Cl, El = lib['spine.003'][0], lib[f'forearm.{sd}'][0]
    Tw, Cw = cur[f'thigh.{sd}'], cur['spine.003']
    Rt = _rot(Tw) @ _rot(Tl).transposed()
    W = Tw.translation + Rt @ (Hl.translation - Tl.translation) * s * _ratio(G, st, sd)
    if LAP_UP: W = W + _person_axes(G.p)[2] * LAP_UP * s / 0.873    # gate: palms 8+ mm into the chinos -> rest ON the cloth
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
    lib = _conv(st, _sample(_load(LAP_SRC), t))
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
    fq = _contact_fq(lib, sd, DESK_CURL, DESK_CLOSE)
    def fit(out):     # finger pads (bone line - 8 mm) stay on / above the desk top
        return max(zt + 0.008 * s / 0.873 - (out[f'{b}.{sd}'].translation + out[f'{b}.{sd}'].col[1].to_3d() * G.rig.data.bones[f'{b}.{sd}'].length).z
                   for b in TIPS)
    fq['_fit'] = fit; fq['_tilts'] = DESK_TILTS
    return W, H, P, fq, zt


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
    offs = (0.085, -0.005) if both else ((0.085, -0.055) if zmin is not None else (0.10, -0.04))   # desk: toward the midline
    for off in (offs[0] * k, offs[1] * k):     # wrist-end and finger-end belly points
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
    co = max(_cloth_off(G, Pa, n), _cloth_off(G, Pb, n), _cloth_off(G, (Pa + Pb) / 2, n))     # flat hand ON an open coat flap
    S = cur[f'upper_arm.{sd}'].translation
    Lu = G.rig.data.bones[f'upper_arm.{sd}'].length * s; Lf = G.rig.data.bones[f'forearm.{sd}'].length * s
    def place(yf):
        H = _hand_rot(st, sd, yf, -n)
        # palm centre = palm half thickness off the OUTERMOST cloth over that skin point (tee, open coat or flannel flap;
        # sleeves excluded), pressed PRESS into it (cloth pressed under the hand)
        return H, Pa + n * (0.016 * k + co - PRESS) - H @ (st.pc[sd] * s)
    # straight wrist: pole (elbow side) chosen so the forearm runs into the hand, then the hand yawed on the belly
    # toward the forearm (a person holding the stomach keeps the wrist in line, not cocked)
    H, W = place(yf); best = None
    for a in (0.0, 0.05, 0.10):              # elbows close to the body (no wings)
        for b_ in (-0.12, -0.04, 0.04, 0.10):
            P_ = S - Up * 0.45 + Lp * sg * a + Fp * b_
            E_, W_ = _ik(S, W, Lu, Lf, P_)
            dev = (W_ - E_).normalized().angle(H.col[1].normalized())
            if best is None or dev < best[0]: best = (dev, P_, E_)
    dev0, P, E_ = best
    fd = (W - E_); fd = (fd - n * fd.dot(n)).normalized()
    if fd.length > 0.5:
        yt = yf - n * yf.dot(n)
        yf2 = yt.normalized().slerp(fd, WRIST_YAW) - Up * math.sin(math.radians(14)) * 0.5
        H, W = place(yf2)
    if os.environ.get('KW_HG_MOTION_DBG'):
        E2, W2 = _ik(S, W, Lu, Lf, P); print(f'hg_motion belly {G.p.name} {sd}: wrist bend {math.degrees(dev0):.0f} -> {math.degrees((W2 - E2).angle(H.col[1])):.0f} deg')
    pc = H @ (st.pc[sd] * s)
    if os.environ.get('KW_HG_MOTION_DBG'):
        C = cur['spine.003'].translation; loc = lambda x: tuple(round(100 * (x - C).dot(a), 1) for a in (Lp, Fp, Up))
        print(f'hg_motion belly {sd}: Pa {loc(Pa)} Pb {loc(Pb)} n {tuple(round(x, 2) for x in n)} pc {tuple(round(100 * x, 1) for x in pc)} yf {tuple(round(x, 2) for x in yf)}')
    lib = _conv(st, _sample(_load(LAP_SRC), t))
    fq = _contact_fq(lib, sd, BELLY_CURL, BELLY_CLOSE)
    def fit(out):
        # finger / thumb pads (bone line - 8 mm) vs the real torso under each tip (+ the cloth there)
        pen = 0.0
        for b in TIPS:
            M = out[f'{b}.{sd}']; tip = M.translation + M.col[1].to_3d() * G.rig.data.bones[f'{b}.{sd}'].length
            h = _torso_ray(G, tip + n * 0.10, -n)
            if h is None: continue
            hp, hn = h
            pen = max(pen, ((hp + hn * co) - (tip - hn * 0.008 * k)).dot(hn))
        return pen
    fq['_fit'] = fit
    return W, H, P, fq


HANG = os.environ.get('KW_HG_HANG', '1') not in ('', '0')     # standing free hands relax (with KW_HG_MOTION)
HANG_CURL = (0.6, 0.45, 0.3, 0.15)       # shares of the lap clip's finger curl tried on a hanging hand (first that clears)
HANG_TILTS = (0.0, 5.0, 10.0, 15.0, 20.0)   # deg the hand swings out off the thigh about the forward axis (wrist fixed)
# NEW17 gate (20 Dec): the first-that-clears search can switch curl / tilt between two frames (16 deg finger jump);
# KW_HG_HANG_CURL / KW_HG_HANG_TILTS pin ONE value for the whole render (no switching, same in every shard)
if os.environ.get('KW_HG_HANG_CURL'): HANG_CURL = tuple(float(x) for x in os.environ['KW_HG_HANG_CURL'].split(','))
if os.environ.get('KW_HG_HANG_TILTS'): HANG_TILTS = tuple(float(x) for x in os.environ['KW_HG_HANG_TILTS'].split(','))
HANG_CLOSE = float(os.environ.get('KW_HG_HANG_CLOSE', '0.8'))
HANG_BEND = 8.0          # deg the fingers' line bends forward off the forearm (relaxed wrist)
MOUTH_FWD = float(os.environ.get('KW_HG_MOUTH_FWD', '0.20'))  # m pole forward of the shoulder for a hand at the mouth
MOUTH_TILT = float(os.environ.get('KW_HG_MOUTH_TILT', '35'))   # deg off vertical of the tip -> wrist line (wrist under the chin, a bit forward / out)
# G1 (owner rule 18 Dec 2026): recorded-motion sip pose.  KW_HG_MOUTH_SRC=cmu80_40 takes the tip -> wrist line and the
# upper-arm direction (person frame: out, forward, up; mean over the sip phase) from CMU mocap 80_40 'drinking from
# bottle' (subject 80, 120 fps, sip 4.1-6.0 s; mocap.cs.cmu.edu, free for use in our videos, files never resold).
# Contacts stay IK (fingertip on the lips); fingers stay on the kit grip (CMU has no finger data).
CMU_MOUTH = {'cmu80_40': dict(vd=(0.34, -0.20, -0.78), ua=(0.39, 0.80, 0.16)),
             'cmu79_38': dict(vd=(0.27, -0.45, -0.70), ua=(0.79, 0.52, -0.20))}
MOUTH_SRC = os.environ.get('KW_HG_MOUTH_SRC', '')
_tl = os.environ.get('KW_HG_MOUTH_TWLO', '')
FTW_MOUTH = float(os.environ.get('KW_HG_FTW_MOUTH', '0.72'))   # forearm share of the hand twist at the mouth (wrist twist < 60 deg)
MOUTH_TWLO = math.radians(float(_tl)) if _tl else None   # forearm twist branch for the hand at the mouth (no 110 deg flip)
MOUTH_OUT = float(os.environ.get('KW_HG_MOUTH_OUT', '0.06'))  # m pole outward of the shoulder (elbow stays outside the chest line)


def _hang(G, st, sd, cur, t, s):
    """standing free hand: the kit keeps the arm where it is (shoulder, elbow plane, wrist); the hand continues the
    forearm with a slight forward bend, palm toward the thigh, fingers from the lap clip's curl, splay closed, thumb
    along the index"""
    Lp, Fp, Up = _person_axes(G.p); sg = 1.0 if sd == 'L' else -1.0
    S = cur[f'upper_arm.{sd}'].translation; E = cur[f'forearm.{sd}'].translation; W = cur[f'hand.{sd}'].translation.copy()
    fd = (W - E).normalized()
    yf = (fd * math.cos(math.radians(HANG_BEND)) + Fp * math.sin(math.radians(HANG_BEND))).normalized()
    H = _hand_rot(st, sd, yf, -Lp * sg * 0.94 - Fp * 0.34)     # palm to the thigh, a little toward the back
    off = E - (S + W) / 2
    P = E + off.normalized() * 0.3 if off.length > 1e-3 else E - Fp * 0.3
    lib = _conv(st, _sample(_load(LAP_SRC), t))
    fq = _contact_fq(lib, sd, HANG_CURL, HANG_CLOSE)
    bv = _legs_bvh(G); k = s / 0.873
    Ta = cur[f'thigh.{sd}'].translation; Tb = cur[f'shin.{sd}'].translation
    if bv is not None:
        def fit(out):     # finger pads (bone line + 7 mm skin) stay out of the trousers
            pen = 0.0
            for b in TIPS + [f'{f}.02' for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky')]:
                M = out[f'{b}.{sd}']; L = G.rig.data.bones[f'{b}.{sd}'].length
                for x in (0.5, 1.0):
                    q = M.translation + M.col[1].to_3d() * L * x
                    loc, nr, _i, d = bv.find_nearest(q)
                    if loc is None: continue
                    # inside = closer to the thigh bone line than the trouser surface is (cloth normals are not
                    # reliable: Howard's jeans read 11 cm 'inside')
                    sdist = d if _seg_d(q, Ta, Tb) >= _seg_d(loc, Ta, Tb) else -d
                    pen = max(pen, 0.007 * k - sdist)
            return pen
        fq['_fit'] = fit; fq['_tilts'] = HANG_TILTS; fq['_tilt_ax'] = Fp.copy(); fq['_away'] = Lp * sg
    return W, H, P, fq


def _legs_bvh(G):
    """evaluated trousers / jeans / skirt of this person (kit legs), cached per frame"""
    from mathutils.bvhtree import BVHTree
    key = bpy.context.scene.frame_current; c = getattr(G, '_mot_lbvh', None)
    if c is not None and c[0] == key: return c[1]
    ob = next((o for o in G.meshes if any(k in o.name.upper() for k in ('JEANS', 'TROUSER', 'PANTS', 'CHINOS', 'SKIRT'))), None)
    bv = None
    if ob is not None:
        dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); me = ev.to_mesh(); Wm = ev.matrix_world
        bv = BVHTree.FromPolygons([Wm @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); ev.to_mesh_clear()
    G._mot_lbvh = (key, bv); return bv


BELLY_DESK_UP = float(os.environ.get('KW_HG_BELLY_DESK_UP', '0.03'))   # m palm centre over the desk top (was 7.5 cm)
PRESS = float(os.environ.get('KW_HG_PRESS', '0.004'))          # m palm pressed into the cloth on a belly contact
WRIST_YAW = float(os.environ.get('KW_HG_WRIST_YAW', '0.5'))    # share the belly hand turns toward the forearm
BELLY_CURL = (0.4,)                      # fixed clip curl for belly (tip fit on cloth is an estimate only)
DESK_CURL = (0.4, 0.3, 0.2, 0.1, 0.0)
DESK_TILTS = (0.0, 4.0, 8.0, 12.0, 16.0, 20.0, 25.0)            # deg knuckles up (heel of the hand stays on the top)
BELLY_CLOSE = float(os.environ.get('KW_HG_BELLY_CLOSE', '1.0'))
DESK_CLOSE = float(os.environ.get('KW_HG_DESK_CLOSE', '0.85'))


def _contact_fq(lib, sd, ws, close):
    """contact-hand fingers: palm (metacarpal) bones at rest (the clip spreads them), finger curl from the clip at the
    first weight in ws that keeps the tips out of the surface, splay closed `close`, thumb relaxed along the index"""
    L = {b: lib[f'{b}.{sd}'][1] for b in FING}
    fq = {b: Quaternion() for b in FING if b.startswith('palm')}
    fq.update({b: Quaternion().slerp(L[b], ws[0]) for b in FING if not b.startswith('palm')})
    fq.update({'_close': close, '_thumb': 0.35, '_lib': L, '_ws': ws})
    return fq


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
def _chain(G, st, sd, S, W, H, P, Lu, Lf, s, fq, cur, tw_lo=None, ftw=None):
    W0 = W.copy()
    E, W = _ik(S, W, Lu, Lf, P)
    E, W = _clear(G, sd, S, E, W, Lu, Lf)
    E = _swing_limit(st, sd, S, E, W)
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
    q_ = rel.to_quaternion()
    if q_.w < 0: q_.negate()
    tw = _twist_y(q_)                 # (-180, 180]
    if tw_lo is not None: tw = (tw - tw_lo) % math.tau + tw_lo     # one fixed branch (mouth: the twist sits at ~180 deg)
    Rf = Rf0 @ Matrix.Rotation((FTW_K if ftw is None else ftw) * tw, 3, 'Y')
    out[f'forearm.{sd}'] = _M(Rf, E, s)
    if fq is None: return out, E, W
    out[f'hand.{sd}'] = _M(H, W, s)
    fit = fq.get('_fit')
    if fit is None:
        _fk(G, st, sd, out, H, fq); return out, E, W
    # contact hands: strongest curl (of the clip's own finger rotations) whose finger / thumb tips stay out of the cloth
    lib, ws = fq['_lib'], fq['_ws']
    ax = (H @ st.ax[sd]).normalized() if fq.get('_tilt_ax') is None else fq['_tilt_ax'].normalized()
    y0 = H.col[1].normalized(); away = fq.get('_away', V((0, 0, 1)))
    if (Matrix.Rotation(0.1, 3, ax) @ y0).dot(away) < y0.dot(away): ax = -ax   # +tilt lifts the tips (desk) / swings them off the thigh (hang)
    ok = False
    for tl in fq.get('_tilts', (0.0,)):
        Ht = H if tl == 0.0 else (Matrix.Rotation(math.radians(tl), 3, ax) @ H)
        out[f'hand.{sd}'] = _M(Ht, W, s)
        for w in ws:
            fw = dict(fq); fw.update({b: Quaternion().slerp(lib[b], w) for b in FING if not b.startswith('palm')})
            _fk(G, st, sd, out, Ht, fw)
            pen = fit(out)
            if pen <= FIT_TOL: ok = True; break
        if ok: break
    H = Ht
    if os.environ.get('KW_HG_MOTION_DBG'): print(f'hg_motion fingers {G.p.name} {sd}: curl {w:.2f} tilt {tl:.0f} tip pen {1000 * pen:.1f} mm (belly: probe estimate)')
    if os.environ.get('KW_HG_MOTION_DBG'):
        hz = (H @ st.ax[sd]).normalized()
        print('hg_motion spread', sd, {f: round(out[f'{f}.01.{sd}'].col[1].to_3d().normalized().dot(hz), 3) for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky', 'thumb')})
    return out, E, W


FIT_TOL = 0.003      # m: finger pads may press 3 mm into the cloth (cloth pressed under the hand)
TIPS = [f'{f}.03' for f in ('thumb', 'f_index', 'f_middle', 'f_ring', 'f_pinky')]


def _fk(G, st, sd, out, H, fq):
    """finger FK under the new hand from local rotations, then (contact hands) in world space:
    _close k: index / ring / pinky .01 turned about their own spread axis until their spread component (along the hand's
    local Z = the HG spread direction) matches the middle finger's (k=1: fingers together);
    _thumb t: thumb.01 turned a share t toward the index direction (relaxed along the index, not abducted)"""
    k = fq.get('_close', 0.0); tk = fq.get('_thumb', 0.0)
    hz = (H @ st.ax[sd]).normalized()
    def put(b):
        nm = f'{b}.{sd}'; pn = st.par[nm]
        out[nm] = out[pn] @ (st.rest[pn].inverted() @ st.rest[nm]) @ fq[b].to_matrix().to_4x4()
    def turn(b, target):
        nm = f'{b}.{sd}'; M = out[nm]; y = M.col[1].to_3d().normalized()
        q = y.rotation_difference(target.normalized()); R = q.to_matrix() @ M.to_3x3()
        out[nm] = _M(R.normalized(), M.translation, M.col[1].to_3d().length)
    for b in FING:
        put(b)
    if k > 0 or tk > 0:
        ym = out[f'f_middle.01.{sd}'].col[1].to_3d().normalized()
        for f in ('f_index', 'f_ring', 'f_pinky'):
            if k <= 0: break
            b = f'{f}.01'; y = out[f'{b}.{sd}'].col[1].to_3d().normalized()
            turn(b, y + hz * (k * (ym.dot(hz) - y.dot(hz))))
            put(f'{f}.02'); put(f'{f}.03')
        if tk > 0:
            yi = out[f'f_index.01.{sd}'].col[1].to_3d().normalized(); yt = out[f'thumb.01.{sd}'].col[1].to_3d().normalized()
            turn('thumb.01', yt.lerp(yi, tk)); put('thumb.02'); put('thumb.03')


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
    lb = _legs_bvh(G) if LEG_CLEAR else None; rl = A['rad'][(sd, 'forearm')] + LEG_CLEAR

    def pen(Ec, extra=0.0):
        worst = -1.0
        if lb is not None:          # forearm over the thigh: on the trouser cloth, never in it (gate 18 Dec)
            for i in range(6):
                q = Ec.lerp(W, 0.15 + 0.7 * i / 5); nr = lb.find_nearest(q, 0.08)
                if nr[0] is not None: worst = max(worst, rl + extra - nr[3])
        for a, b, r, lo, hi in ((S, Ec, ru + extra, 0.35, 1.0), (Ec, W, rf + extra, 0.0, 0.55)):
            for i in range(6):
                x = lo + (hi - lo) * i / 5; q = a.lerp(b, x)
                nr = bv.find_nearest(q)
                if nr[0] is None: continue
                loc, nrm = nr[0], nr[1]; dv = q - loc; inside = dv.dot(nrm) < 0
                d = -dv.length if inside else dv.length
                worst = max(worst, r - d)
        return worst
    # one swing direction only (the elbow moves AWAY from the torso centre line), smallest clearing angle (1 deg scan +
    # bisection), averaged with the angle for a 2.5 cm wider clearance: the swing starts earlier and grows at half the
    # rate, so the elbow never jumps (old 6/-6/12.. list: 57 deg in one frame; plain smallest angle: 9 deg)
    ax = (W - S).normalized(); Lp, Fp, Up = _person_axes(G.p); sg = 1.0 if sd == 'L' else -1.0
    rot = lambda deg: S + Matrix.Rotation(math.radians(deg), 3, ax) @ (E - S)
    sgn = 1.0 if (rot(5.0) - E).dot(Lp * sg) >= 0 else -1.0
    def need(extra):
        if pen(E, extra) <= 0: return 0.0
        lo = 0.0
        for k in range(1, 61):
            if pen(rot(sgn * k), extra) <= 0:
                hi = float(k)
                for _ in range(5):
                    mid = 0.5 * (lo + hi)
                    if pen(rot(sgn * mid), extra) <= 0: hi = mid
                    else: lo = mid
                return hi
            lo = float(k)
        return 60.0
    a1 = need(0.0)
    if a1 == 0.0 and pen(E, 0.025) <= 0: return E, W
    a = 0.5 * (a1 + need(0.025))
    return rot(sgn * max(a, a1)), W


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


SWING_MAX = math.radians(float(os.environ.get('KW_HG_SWING_MAX', '3.5')))   # elbow swing about the shoulder-wrist line per frame


def _swing_limit(st, sd, S, E, W):
    """the elbow's free swing about the shoulder-wrist line (IK pole, torso clearance, shrugs) may change at most
    SWING_MAX per frame vs the previous frame of the same solve (gate: 9-10 deg upper-arm steps); the wrist and every
    contact stay exactly where they are. First frame of a shard / a new solve: no limit."""
    try:
        f = bpy.context.scene.frame_current; key = (sd, getattr(st, '_tag', None))
        pv = getattr(st, 'swing', None)
        if pv is None: pv = st.swing = {}
        ax = (W - S).normalized(); foot = S + ax * (E - S).dot(ax); o = E - foot
        prev = pv.get(key)
        if prev is not None and prev[0] == f - 1 and o.length > 1e-6:
            op = prev[1] - ax * prev[1].dot(ax)
            if op.length > 1e-6:
                a = op.normalized().angle(o.normalized()); sg = 1.0 if op.cross(o).dot(ax) >= 0 else -1.0
                if a > SWING_MAX:
                    o = Matrix.Rotation(-sg * (a - SWING_MAX), 3, ax) @ o; E = foot + o
        if prev is None or prev[0] != f: pv[key] = (f, o.copy())
    except Exception as e:
        print('hg_motion swing', repr(e), flush=True)
    return E


def _solve(kr, G, st, sd, q, mode, cur, t):
    st._tag = mode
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
            if dk is not None: zmin = dk[0] + BELLY_DESK_UP   # palm centre above the desk top
        r = _belly(kr, G, st, sd, cur, t, s, both, zmin)
        if r is None: mode = 'ik'
        else:
            W, H, P, fq = r; out, E, W = _chain(G, st, sd, S, W, H, P, Lu, Lf, s, fq, cur); return out
    if mode == 'hang':
        W, H, P, fq = _hang(G, st, sd, cur, t, s)
        out, E, W = _chain(G, st, sd, S, W, H, P, Lu, Lf, s, fq, cur); return out
    if mode == 'lap':
        W, H, P, fq = _lap(G, st, sd, cur, t, s)
        out, E, W = _chain(G, st, sd, S, W, H, P, Lu, Lf, s, fq, cur); return out
    # 'ik': the kit hand (and its props / finger contacts) stays exactly where it is; only the elbow is re-solved
    Lp, Fp, Up = _person_axes(G.p); sg = 1.0 if sd == 'L' else -1.0
    W = cur[f'hand.{sd}'].translation
    h = _hand(q, sd)
    if h is not None and h.part == 'mouth':
        if DRINK and getattr(h, 'prop', None) == 'can':
            r_ = _drink_bottle(G, st, sd, cur, S, Lu, Lf, s)
            if r_ is not None: return r_
        return _mouth(G, st, sd, cur, S, Lu, Lf, s)
    else:
        P = S + Lp * sg * 0.20 - Up * 0.50 - Fp * 0.10
    out, E, W2 = _chain(G, st, sd, S, W, None, P, Lu, Lf, s, None, cur)
    if os.environ.get('KW_HG_MOTION_DBG') and (W2 - W).length > 0.003: print(f'hg_motion ik {sd}: out of reach -> kit arm')
    if (W2 - W).length > 0.003:          # out of reach: keep the kit arm (never detach a held prop from the hand)
        return None
    return out


def _mouth(G, st, sd, cur, S, Lu, Lf, s):
    """hand to mouth: the kit fingertip stays on the lips; the whole hand (with the kit's finger shape) turns about that
    tip so the wrist sits BELOW and in front of the chin (hand pointing up to the lips), then the elbow is solved low and
    in front of the chest (upper arm ~30-45 deg forward and down), not a raised wing"""
    Lp, Fp, Up = _person_axes(G.p); sg = 1.0 if sd == 'L' else -1.0
    tb = f'f_index.03.{sd}'; Mt = cur[tb]
    T = Mt.translation + Mt.col[1].to_3d().normalized() * G.rig.data.bones[tb].length * s
    W0 = cur[f'hand.{sd}'].translation; v = W0 - T
    vd = (-Up * math.cos(math.radians(MOUTH_TILT)) + (Fp * 0.85 + Lp * sg * 0.5).normalized() * math.sin(math.radians(MOUTH_TILT))).normalized()
    R = v.normalized().rotation_difference(vd).to_matrix()
    R4 = Matrix.Translation(T) @ R.to_4x4() @ Matrix.Translation(-T)
    W = T + R @ v; H = R @ _rot(cur[f'hand.{sd}'])
    P = S - Up * 0.45 + Fp * MOUTH_FWD + Lp * sg * MOUTH_OUT
    if MOUTH_SRC in CMU_MOUTH:
        c = CMU_MOUTH[MOUTH_SRC]; X = lambda a: (Lp * sg * a[0] + Fp * a[1] + Up * a[2]).normalized()
        vd = X(c['vd']); R = v.normalized().rotation_difference(vd).to_matrix()
        R4 = Matrix.Translation(T) @ R.to_4x4() @ Matrix.Translation(-T)
        W = T + R @ v; H = R @ _rot(cur[f'hand.{sd}'])
        P = S + X(c['ua']) * 0.45
    D = _slide(G)
    if D is not None: W = W + D; R4 = Matrix.Translation(D) @ R4
    out, E, W2 = _chain(G, st, sd, S, W, H, P, Lu, Lf, s, None, cur, tw_lo=MOUTH_TWLO, ftw=FTW_MOUTH)
    if (W2 - W).length > 0.003:
        if os.environ.get('KW_HG_MOTION_DBG'): print(f'hg_motion mouth {sd}: out of reach by {1000 * (W2 - W).length:.0f} mm -> kit arm')
        return None
    out[f'hand.{sd}'] = _M(H, W, s)
    for b in FING: out[f'{b}.{sd}'] = R4 @ cur[f'{b}.{sd}']
    _thumb_to_can(G, sd, out, s)
    _fingers_off_can(G, sd, out, s)
    if os.environ.get('KW_HG_MOTION_DBG'):
        u = (E - S).normalized(); print(f'hg_motion mouth {G.p.name} {sd}: upper arm {math.degrees(math.asin(max(-1, min(1, -u.dot(Up))))):.0f} deg below horizontal, fwd {u.dot(Fp):.2f}')
    return out


# ------------------------------------------------------------------ named motion drink_bottle (assets/hg_pose/drink_bottle.json)
DRINK = os.environ.get('KW_HG_DRINK', '')          # 'drink_bottle' = the bottle grip below for KW.hand.hold('can', where='mouth')
_DB = {}


def _db():
    if not _DB:
        for d in POSE_DIRS:
            f = os.path.join(d, DRINK + '.json')
            if os.path.isfile(f): _DB.update(json.load(open(f))); break
    return _DB


def _wrap(chain, piv_axis, goal, c0, az, lo=-90.0, hi=115.0):
    """curl one finger: for each joint in order, turn that bone and the ones after it about the bottle axis direction
    (through the joint head) until the bone line comes within `goal` of the bottle axis (bisection, smallest angle)"""
    def radial(p_): v = p_ - c0; return (v - az * v.dot(az)).length
    def seg_min(M, ln): return min(radial(M @ V((0, ln * x, 0))) for x in (0.25, 0.5, 0.75, 1.0))
    for j in range(len(chain)):
        nm, ln = chain[j][0], chain[j][2]; gj = goal[j] if isinstance(goal, (list, tuple)) else goal
        Mj = chain[j][1]; piv = Mj.translation.copy(); y = Mj.col[1].to_3d().normalized()
        h = (az - y * az.dot(y))
        if h.length < 1e-6: continue
        h.normalize()
        if seg_min(Matrix.Translation(piv) @ Matrix.Rotation(math.radians(3), 4, h) @ Matrix.Translation(-piv) @ Mj, ln) > seg_min(Mj, ln): h = -h
        def rotd(a): return Matrix.Translation(piv) @ Matrix.Rotation(math.radians(a), 4, h) @ Matrix.Translation(-piv)
        f = lambda a: seg_min(rotd(a) @ Mj, ln) - gj
        if f(0.0) <= 0:
            a_lo, a_hi = lo, 0.0
            if f(a_lo) <= 0: a = a_lo
            else:
                for _ in range(16):
                    m = 0.5 * (a_lo + a_hi)
                    if f(m) > 0: a_lo = m
                    else: a_hi = m
                a = a_lo
        else:
            a_lo, a_hi = 0.0, hi
            if f(a_hi) > 0: a = a_hi
            else:
                for _ in range(16):
                    m = 0.5 * (a_lo + a_hi)
                    if f(m) > 0: a_lo = m
                    else: a_hi = m
                a = a_lo
        Rm = rotd(a)
        for k in range(j, len(chain)): chain[k] = (chain[k][0], Rm @ chain[k][1], chain[k][2])
    return chain


def _thumb_fit(chain, goals, c0, az):
    """thumb onto the bottle by a small grid search: swing of the whole thumb about the bottle-axis direction at its base
    (-40..40 deg), then flexion of thumb.02 and thumb.03 about their own bone X axis (-15..90 deg, sign = toward the
    bottle); cost = bone lines inside their goal radius (penetration, heavy) + tip off its goal radius (touch)"""
    def radial(p_): v = p_ - c0; return (v - az * v.dot(az)).length
    def rot_about(M, piv, ax, a): return Matrix.Translation(piv) @ Matrix.Rotation(math.radians(a), 4, ax) @ Matrix.Translation(-piv) @ M
    M1, M2, M3 = (c[1] for c in chain); l1, l2, l3 = (c[2] for c in chain)
    piv1 = M1.translation.copy(); y1 = M1.col[1].to_3d().normalized(); h1 = az - y1 * az.dot(y1)
    h1 = h1.normalized() if h1.length > 1e-6 else M1.col[0].to_3d().normalized()
    def tip(M, ln): return M @ V((0, ln, 0))
    def fsign(M, ln, sub):          # flexion sign about local X: the one that brings this bone's tip toward the axis
        x = M.col[0].to_3d().normalized(); piv = M.translation.copy()
        rp = radial(tip(rot_about(M, piv, x, 8.0), ln)); rm = radial(tip(rot_about(M, piv, x, -8.0), ln))
        return 1.0 if rp < rm else -1.0
    sg2 = fsign(M2, l2, None); sg3 = fsign(M3, l3, None)
    best = None
    for a1 in range(-40, 41, 5):
        R1 = Matrix.Translation(piv1) @ Matrix.Rotation(math.radians(a1), 4, h1) @ Matrix.Translation(-piv1)
        A1, A2, A3 = R1 @ M1, R1 @ M2, R1 @ M3
        pen1 = max(0.0, goals[0] - min(radial(A1 @ V((0, l1 * x, 0))) for x in (0.5, 0.75, 1.0)))
        for a2 in range(-15, 91, 7):
            x2 = A2.col[0].to_3d().normalized(); p2 = A2.translation.copy()
            B2 = rot_about(A2, p2, x2, sg2 * a2); B3 = rot_about(A3, p2, x2, sg2 * a2)
            pen2 = max(0.0, goals[1] - min(radial(B2 @ V((0, l2 * x, 0))) for x in (0.5, 1.0)))
            for a3 in range(-15, 91, 7):
                x3 = B3.col[0].to_3d().normalized(); p3 = B3.translation.copy()
                C3 = rot_about(B3, p3, x3, sg3 * a3)
                rs = [radial(C3 @ V((0, l3 * x, 0))) for x in (0.5, 1.0)]
                pen3 = max(0.0, goals[2] - min(rs))
                cost = 1e4 * (pen1 ** 2 + pen2 ** 2 + pen3 ** 2) + 1e3 * (rs[-1] - goals[2]) ** 2 + 1e-6 * (a2 * a2 + a3 * a3 + a1 * a1)
                if best is None or cost < best[0]: best = (cost, A1, B2, C3)
    _, A1, B2, C3 = best
    return [(chain[0][0], A1, l1), (chain[1][0], B2, l2), (chain[2][0], C3, l3)]


def _drink_pose(G, st, sd, cur, S, Lu, Lf, s, ob, phi, P, D):
    """hand + fingers for one roll angle phi (deg) of the hand round the bottle -> (out, info) or None (out of reach)"""
    import heads_hg as HH
    r = HH.GRIP['can'][0]; M = ob.matrix_world.normalized(); c0 = M.translation.copy(); az = M.to_3x3().col[2].normalized()
    Lp, Fp, Up = _person_axes(G.p); sg = 1.0 if sd == 'L' else -1.0
    ud = (-Up - az * (-Up).dot(az)).normalized(); uo = az.cross(ud).normalized()
    if uo.dot(Lp * sg) < 0: uo = -uo
    n = (ud * math.cos(math.radians(phi)) + uo * math.sin(math.radians(phi))).normalized()
    axL, yL, pnL = st.ax[sd], V((0, 1, 0)), st.pn[sd]
    Ml = Matrix((axL, yL, pnL)).transposed(); hs = 1.0 if Ml.determinant() > 0 else -1.0
    axW = az; pnW = -n; yW = (pnW.cross(axW) * hs).normalized()
    H = Matrix((axW, yW, pnW)).transposed() @ Ml.inverted()
    W = c0 + az * float(os.environ.get('KW_HG_DRINK_ZG', D['zg'])) + n * (r + D['dpalm'] * s / 0.873) - H @ (st.pc[sd] * s)
    out, E, W2 = _chain(G, st, sd, S, W, H, P, Lu, Lf, s, None, cur, tw_lo=MOUTH_TWLO, ftw=FTW_MOUTH)
    if (W2 - W).length > 0.003: return None
    out[f'hand.{sd}'] = _M(H, W, s)
    for b in FING:
        nm = f'{b}.{sd}'; pn_ = st.par[nm]; out[nm] = out[pn_] @ (st.rest[pn_].inverted() @ st.rest[nm])
    ln = lambda nm: G.rig.data.bones[nm].length * s
    gf = r + D['fing_pad'] * s / 0.873; gt = r + D['thumb_pad'] * s / 0.873
    for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky'):
        ch = [(f'{f}.0{k}.{sd}', out[f'{f}.0{k}.{sd}'], ln(f'{f}.0{k}.{sd}')) for k in (1, 2, 3)]
        for nm, Mx, _ in _wrap(ch, None, gf, c0, az): out[nm] = Mx
    if os.environ.get('KW_HG_DRINK_DBG'):
        def rad_(p_): v = p_ - c0; return (v - az * v.dot(az)).length
        for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky'):
            print('drinkdbg', phi, f, [(round(1000 * rad_(out[f'{f}.0{k}.{sd}'].translation)), round(1000 * rad_(out[f'{f}.0{k}.{sd}'] @ V((0, ln(f'{f}.0{k}.{sd}'), 0))))) for k in (1, 2, 3)], 'goal', round(1000 * gf), 'c0', tuple(round(x, 3) for x in c0), 'az', tuple(round(x, 3) for x in az))
    # thumb: the whole thumb first swung to run round the bottle the OTHER way (opposite the fingers), a little toward
    # the opening, then each joint curls onto the bottle
    t1 = f'thumb.01.{sd}'; piv = out[t1].translation.copy(); yt = out[t1].col[1].to_3d().normalized()
    rv = piv - c0; rv = (rv - az * rv.dot(az)).normalized(); tg = az.cross(rv).normalized()
    if tg.dot(yW) > 0: tg = -tg
    bt = math.radians(D['thumb_beta']); dt = (tg * math.cos(bt) + az * math.sin(bt)).normalized()
    Rt = Matrix.Translation(piv) @ yt.rotation_difference(dt).to_matrix().to_4x4() @ Matrix.Translation(-piv)
    for k in (1, 2, 3): out[f'thumb.0{k}.{sd}'] = Rt @ out[f'thumb.0{k}.{sd}']
    ch = [(f'thumb.0{k}.{sd}', out[f'thumb.0{k}.{sd}'], ln(f'thumb.0{k}.{sd}')) for k in (1, 2, 3)]
    for nm, Mx, _ in _thumb_fit(ch, [r + D.get('thumb_base_pad', 0.02) * s / 0.873, gt, gt], c0, az): out[nm] = Mx
    if os.environ.get('KW_HG_DRINK_DBG'):
        print('drinkdbg thumb dt.az', round(dt.dot(az), 2), 'tg.yW', round(tg.dot(yW), 2), [(round(out[f'thumb.0{k}.{sd}'].col[1].to_3d().normalized().dot(az), 2), round(out[f'thumb.0{k}.{sd}'].col[1].to_3d().normalized().dot(tg), 2)) for k in (1, 2, 3)])
    # scores: wrist twist vs the forearm (gate maths), eyes covered (bone lines inside a cone in front of each eye),
    # palm toward the mouth (palm normal vs palm -> mouth), elbow height
    bf, bh = G.rig.data.bones[f'forearm.{sd}'], G.rig.data.bones[f'hand.{sd}']
    R0 = bf.matrix_local.to_3x3().normalized().transposed() @ bh.matrix_local.to_3x3().normalized()
    q = (R0.transposed() @ (_rot(out[f'forearm.{sd}']).transposed() @ H)).to_quaternion()
    tw = abs(math.degrees(2 * math.atan2(q.y, q.w) if q.w >= 0 else 2 * math.atan2(-q.y, -q.w)))
    pts = [out[nm] @ V((0, ln(nm) * x, 0)) for nm in out if nm.endswith('.' + sd) and nm.split('.')[0] in ('hand', 'palm', 'f_index', 'f_middle', 'f_ring', 'f_pinky', 'thumb') for x in (0.0, 0.5, 1.0)]
    eye = 1.0
    for e in ('eyeball.L', 'eyeball.R'):
        if e not in cur: continue
        ec = cur[e].translation; g = Fp
        for p_ in pts:
            dv = p_ - ec; fw = dv.dot(g)
            if fw <= 0: continue
            eye = min(eye, (dv - g * fw).length)
    pcw = W + H @ (st.pc[sd] * s)        # palm toward the face: palm normal vs palm -> mid-eyes, both square to the bottle
    ey = [cur[e].translation for e in ('eyeball.L', 'eyeball.R') if e in cur]
    Hc = (sum(ey, V()) / len(ey)) if ey else (c0 + az * 0.06)
    tf = Hc - pcw; tf = tf - az * tf.dot(az)
    pm = math.degrees(pnW.angle(tf.normalized())) if tf.length > 1e-6 else 0.0
    Ew = out[f'forearm.{sd}'].translation
    return out, dict(phi=phi, tw=tw, eye=eye, pm=pm, elb_up=(Ew - S).dot(Up))


def _drink_bottle(G, st, sd, cur, S, Lu, Lf, s):
    """named motion drink_bottle: the hand is rigid on the bottle (see assets/hg_pose/drink_bottle.json)"""
    D = _db(); ob = next((o for o in bpy.data.objects if o.get('kw_hg_can')), None)
    if not D or ob is None: return None
    Lp, Fp, Up = _person_axes(G.p); sg = 1.0 if sd == 'L' else -1.0
    P = S - Up * 0.45 + Fp * MOUTH_FWD + Lp * sg * MOUTH_OUT
    if D.get('phi') is not None and not os.environ.get('KW_HG_DRINK_SEARCH'):
        # fixed roll (same on every frame and every shard: no pop at a shard edge)
        r_ = _drink_pose(G, st, sd, cur, S, Lu, Lf, s, ob, float(D['phi']), P, D)
        if r_ is not None: _drink_dbg(G, sd, r_[1]); return r_[0]
    best = None
    for phi in D['phi_deg']:
        r_ = _drink_pose(G, st, sd, cur, S, Lu, Lf, s, ob, float(phi), P, D)
        if r_ is None: continue
        i = r_[1]
        cost = max(0.0, D['eye_r'] - i['eye']) * 400 + max(0.0, i['tw'] - D['twist_soft']) / 10 + (0 if i['pm'] < 90 else (i['pm'] - 90) / 10) \
            + max(0.0, i['elb_up'] + 0.05) * 20
        if os.environ.get('KW_HG_MOTION_DBG'): print(f"hg_motion drink {sd} phi {phi}: cost {cost:.2f} tw {i['tw']:.0f} eye {1000 * i['eye']:.0f} mm palm-mouth {i['pm']:.0f} elbow {100 * i['elb_up']:.0f} cm")
        if best is None or cost < best[0]: best = (cost, float(phi), r_)
    if best is None: return None
    _drink_dbg(G, sd, best[2][1])
    return best[2][0]


def _drink_dbg(G, sd, i):
    if os.environ.get('KW_HG_MOTION_DBG'):
        print(f"hg_motion drink_bottle {G.p.name} {sd}: phi {i['phi']:.0f} wrist twist {i['tw']:.1f} eye clear {1000 * i['eye']:.0f} mm palm->mouth {i['pm']:.0f} deg", flush=True)


MOUTH_SLIDE = float(os.environ.get('KW_HG_MOUTH_SLIDE', '0.04'))   # m: the drinking hand slides down the bottle body


def _slide(G):
    """the kit grip holds the bottle right at its neck, so the fingers cover the lips and nose: slide the whole hand
    MOUTH_SLIDE along the bottle axis toward its base (the bottle itself stays at the lips); grip radii are unchanged
    on the straight body"""
    if MOUTH_SLIDE <= 0: return None
    ob = next((o for o in bpy.data.objects if o.get('kw_hg_can')), None)
    if ob is None: return None
    return -ob.matrix_world.to_3x3().col[2].normalized() * MOUTH_SLIDE


THUMB_PAD = float(os.environ.get('KW_HG_THUMB_PAD', '0.0099'))   # m thumb bone line -> skin (8.4 mm, gate) + 1.5 mm gap


def _thumb_to_can(G, sd, out, s):
    """the mouth hand turns about the index tip, so the kit thumb ends ~10 mm off the bottle (gate, real skin): swing
    the whole thumb about its base toward the bottle axis until the pad sits THUMB_PAD (bone line) off the wall"""
    try:
        import heads_hg as HH
        ob = next((o for o in bpy.data.objects if o.get('kw_hg_can')), None)
        if ob is None: return
        r = HH.GRIP['can'][0]; M = ob.matrix_world; c0 = M.translation; az = M.to_3x3().col[2].normalized()
        b1, b3 = f'thumb.01.{sd}', f'thumb.03.{sd}'
        if b1 not in out or b3 not in out: return
        piv = out[b1].translation.copy(); ln = G.rig.data.bones[b3].length * s
        def pad(o_): m = o_[b3]; return m.translation + m.col[1].to_3d().normalized() * ln * 0.5
        def radial(p_): v = p_ - c0; return (v - az * v.dot(az)).length
        p0 = pad(out); r0 = radial(p0); goal = r + THUMB_PAD * s / 0.873
        if r0 <= goal + 0.001: return
        v = p0 - c0; foot = c0 + az * v.dot(az); n = (p0 - piv).cross(foot - p0)
        if n.length < 1e-9: return
        n.normalize()
        def rotd(a): return Matrix.Translation(piv) @ Matrix.Rotation(a, 4, n) @ Matrix.Translation(-piv)
        lo, hi = 0.0, math.radians(40)
        if radial(rotd(hi) @ p0) > goal: a = hi
        else:
            for _ in range(14):
                mid = 0.5 * (lo + hi)
                if radial(rotd(mid) @ p0) > goal: lo = mid
                else: hi = mid
            a = hi
        Rm = rotd(a)
        for k in (1, 2, 3):
            nm = f'thumb.0{k}.{sd}'
            if nm in out: out[nm] = Rm @ out[nm]
        if os.environ.get('KW_HG_MOTION_DBG'): print(f'hg_motion thumb {sd}: {1000 * (r0 - r):.1f} -> {1000 * (goal - r):.1f} mm off the axis wall, swing {math.degrees(a):.1f} deg')
    except Exception as e:
        print('hg_motion thumb', repr(e), flush=True)


FING_PAD = float(os.environ.get('KW_HG_FING_PAD', '0.006'))   # m finger bone line -> skin (~8.5 mm) + 0.5 mm


def _fingers_off_can(G, sd, out, s):
    """no finger may sink into the bottle (gate: middle / ring skin 3-7 mm inside the wall): open each finger chain about
    its base just enough that its .02/.03 bone line stays FING_PAD off the wall"""
    try:
        ob = next((o for o in bpy.data.objects if o.get('kw_hg_can')), None)
        if ob is None: return
        import heads_hg as HH
        r = HH.GRIP['can'][0]; M = ob.matrix_world; Mi = M.inverted(); c0 = M.translation; az = M.to_3x3().col[2].normalized()
        goal = r + FING_PAD * s / 0.873
        for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky'):
            nms = [f'{f}.0{k}.{sd}' for k in (1, 2, 3)]
            if any(n_ not in out for n_ in nms): continue
            piv = out[nms[0]].translation.copy()
            def pts(R4=None):
                ps = []
                for n_ in nms[1:]:
                    m = out[n_]; ln = G.rig.data.bones[n_].length * s; h = m.translation; tl = h + m.col[1].to_3d().normalized() * ln
                    for x in (0.0, 0.5, 1.0): ps.append(h.lerp(tl, x) if R4 is None else R4 @ h.lerp(tl, x))
                return ps
            def low(ps):
                best = None
                for p_ in ps:
                    z = (Mi @ p_).z
                    if z < -0.13 or z > 0.07: continue
                    v = p_ - c0; rr = (v - az * v.dot(az)).length
                    if best is None or rr < best[0]: best = (rr, p_)
                return best
            b0 = low(pts())
            if b0 is None or b0[0] >= goal: continue
            p0 = b0[1]; v = p0 - c0; outd = (v - az * v.dot(az)).normalized(); n = (p0 - piv).cross(outd)
            if n.length < 1e-9: continue
            n.normalize()
            rotd = lambda a: Matrix.Translation(piv) @ Matrix.Rotation(a, 4, n) @ Matrix.Translation(-piv)
            lo, hi = 0.0, math.radians(35)
            for _ in range(14):
                mid = 0.5 * (lo + hi); b = low(pts(rotd(mid)))
                if b is not None and b[0] < goal: lo = mid
                else: hi = mid
            Rm = rotd(hi)
            for n_ in nms: out[n_] = Rm @ out[n_]
            if os.environ.get('KW_HG_MOTION_DBG'): print(f'hg_motion finger {f}.{sd}: {1000 * (b0[0] - r):.1f} mm bone line off the wall, opened {math.degrees(hi):.1f} deg')
    except Exception as e:
        print('hg_motion fingers', repr(e), flush=True)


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
    # legs first: the seated leg fix turns the thighs, and the lap hands ride on the FIXED thighs (gate: thumb / forearm
    # skin inside the chinos when the hands followed the old thighs)
    legs = {}
    if qb.base == 'sit' and LEG_FIX:
        try: legs = _legs_on_floor(kr, G, cur)
        except Exception as e: print('hg_motion legs', repr(e), flush=True)
    if legs: cur = dict(cur, **legs)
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
    res.update(legs)
    if not res: return False
    if CARRY: _carry_props(kr, G, cur, res)
    if st.snap is None: st.snap = {}
    for nm in res:
        pb = rig.pose.bones[nm]
        if nm not in st.snap: st.snap[nm] = pb.matrix_basis.copy()
        for c in pb.constraints:
            if c.name == 'kw_follow': c.mute = True
    # parents are gone (heads_hg unparents every mapped bone), so the order does not matter
    for nm, Mw in res.items(): rig.pose.bones[nm].matrix = Ri @ Mw
    if os.environ.get('KW_HG_MOTION_DBG'):
        bpy.context.view_layer.update()
        for sd in 'LR':
            if f'f_index.01.{sd}' not in res: continue
            Hw = rig.matrix_world @ rig.pose.bones[f'hand.{sd}'].matrix; hz = (Hw.to_3x3().normalized() @ st.ax[sd]).normalized()
            print('hg_motion spread after write', sd, {f: round((rig.matrix_world.to_3x3() @ rig.pose.bones[f'{f}.01.{sd}'].matrix.to_3x3().col[1]).normalized().dot(hz), 3) for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky')},
                  'cons', [(c.name, c.type, c.mute, round(c.influence, 2)) for c in rig.pose.bones[f'f_ring.01.{sd}'].constraints])
    if os.environ.get('KW_HG_MOTION_DBG'):
        print('hg_motion', G.p.name, round(t, 2), {sd: modes[sd] for sd in 'LR'}, 'w', round(w, 2))
    return True


CARRY = os.environ.get('KW_HG_CARRY', '') == '1'          # off: heads_hg's can grip already matches the mouth hand (gate: carry broke the grip)
LEG_FIX = os.environ.get('KW_HG_LEGS', '1') == '1'      # seated: soles onto the floor (body check 18 Dec: Sam 12-45 mm into it)
SOLE_UP = -0.001                                          # m sole above the floor after the fix


def _soles(kr, G):
    """lowest shoe point per side minus the floor under that foot (m; negative = into the floor), from the evaluated
    HG shoe meshes in the current (kit) pose"""
    import numpy as np
    Lp, Fp, Up = _person_axes(G.p); dg = bpy.context.evaluated_depsgraph_get()
    C = G.rig.matrix_world @ G.rig.pose.bones['spine'].head; out = {}
    zs = {'L': [], 'R': []}
    for o in G.meshes:
        if o.hide_render or not any(k in o.name.upper() for k in ('SHOE', 'SNEAKER', 'BOOT', 'FOOTWEAR', 'SANDAL', 'LOAFER', 'HEEL')): continue
        e2 = o.evaluated_get(dg); m2 = e2.to_mesh(); W2 = np.array(e2.matrix_world)
        c2 = np.empty(len(m2.vertices) * 3); m2.vertices.foreach_get('co', c2); e2.to_mesh_clear()
        Y = c2.reshape(-1, 3) @ W2[:3, :3].T + W2[:3, 3]; side = (Y - np.array(C)) @ np.array(Lp)
        for sd, msk in (('L', side > 0), ('R', side <= 0)):
            if msk.any(): zs[sd].append(float(Y[msk, 2].min()))
    for sd in 'LR':
        if not zs[sd]: continue
        fh = G.rig.matrix_world @ G.rig.pose.bones[f'foot.{sd}'].head
        import heads_hg as _hh_          # F1 on: fine ray steps (a 2 mm step skipped a rug top level with the sole)
        h = _ray(kr, G, fh + V((0, 0, 0.05)), V((0, 0, -1)), 0.6, big=0.8, step=0.0002 if _hh_.fp_on(G.p.name) else 0.002)
        if h is not None: out[sd] = min(zs[sd]) - h[0].z
    return out


def _legs_on_floor(kr, G, cur):
    """seated legs: two-bone IK (hip fixed, knee kept on its side) moves the ankle up / down so the shoe sole sits
    SOLE_UP above the floor; foot keeps its orientation, toe / heel bones ride along"""
    out = {}; so = _soles(kr, G); s = _rot_scale(cur['thigh.L']) if 'thigh.L' in cur else 1.0
    for sd, z in so.items():
        dz = SOLE_UP - z
        if abs(dz) < 0.003: continue
        H0, K0, A0 = cur[f'thigh.{sd}'].translation, cur[f'shin.{sd}'].translation, cur[f'foot.{sd}'].translation
        Lu, Lf = (K0 - H0).length, (A0 - K0).length
        A1 = A0 + V((0, 0, dz)); mid = (H0 + A0) * 0.5; P = K0 + (K0 - mid).normalized() * 0.3
        E, W = _ik(H0, A1, Lu, Lf, P)
        qt = (K0 - H0).rotation_difference(E - H0).to_matrix(); qs = (A0 - K0).rotation_difference(W - E).to_matrix()
        out[f'thigh.{sd}'] = _M(qt @ _rot(cur[f'thigh.{sd}']), H0, s)
        out[f'shin.{sd}'] = _M(qs @ qt @ _rot(cur[f'shin.{sd}']), E, s)
        d = W - A0
        for nm in cur:
            if nm.endswith(f'.{sd}') and nm.split('.')[0] in ('foot', 'toe', 'heel'):
                M = cur[nm].copy(); M.translation = M.translation + d; out[nm] = M
        if os.environ.get('KW_HG_MOTION_DBG'): print(f'hg_motion legs {G.p.name} {sd}: sole {1000 * z:.1f} mm -> ankle {1000 * dz:+.1f} mm, reach {1000 * (W - A1).length:.1f} mm short')
    return out


def _carry_props(kr, G, cur, res):
    """a prop held by a hand that hg_motion moved follows that hand rigidly (heads_hg placed it on the kit wrist):
    the grip solved on the real HG skin stays a grip"""
    fx = getattr(kr, 'FX', None)
    if fx is None: return
    for pr, ob in getattr(fx, 'props', {}).items():
        if ob is None or not (pr == 'can' or pr.startswith('g_')): continue      # hand-carried kit props only (heads_hg re-seats them on the wrist every frame)
        best = None
        for sd in 'LR':
            nm = f'hand.{sd}'
            if nm not in res: continue
            d = (ob.matrix_world.translation - cur[nm].translation).length
            if d < 0.16 and (best is None or d < best[0]): best = (d, sd)
        if best is None: continue
        nm = f'hand.{best[1]}'
        ob.matrix_world = res[nm] @ cur[nm].inverted() @ ob.matrix_world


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
        dk = _desk_top(kr, G, C, Fp, Up) if _is_desk(qb) and DESK_MODE == 'desk' else None
        if dk is not None:
            for sd in 'LR':
                z = min((G.rig.matrix_world @ G.rig.pose.bones[f'{f}.03.{sd}'].tail).z for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky'))
                tips[sd] = round(1000 * (z - dk[0]), 1)
        print(f'HG_GATE {G.p.name} t={t:.2f} base={qb.base} at={qb.at} modes={[mode_of(qb, s_) for s_ in "LR"]} '
              f'clip={round(worst, 4)} {"PASS" if worst <= 0.05 or qb.base != "sit" else "FAIL"} cloth={ {k: round(v, 4) for k, v in cf.items() if isinstance(v, float)} } '
              f'tip_above_desk_mm={tips}', flush=True)
        try:
            import kwgate; kwgate.frame(kr, shot, t, cloth=worst, tips=tips, only=G, cloth_each={k: round(v, 4) for k, v in cf.items() if isinstance(v, float)})
        except Exception as e: print('KW_GATE_ERR', repr(e), flush=True)
    if os.environ.get('KW_HG_PROBE_PX'): _probe_px(kr)


def _probe_px(kr):
    """debug: KW_HG_PROBE_PX='u,v[;u,v]' (0..1 from the top-left): what the camera sees there, and for a masked-jeans
    candidate the rest / seated tee tests of the nearest jeans vertex"""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; cam = sc.camera; dg = bpy.context.evaluated_depsgraph_get()
    fr = cam.data.view_frame(scene=sc); tr, br, bl, tl = fr; o = cam.matrix_world.translation
    for it in os.environ['KW_HG_PROBE_PX'].split(';'):
        u, v = (float(x) for x in it.split(','))
        p = cam.matrix_world @ (tl + (tr - tl) * u + (bl - tl) * v); d = (p - o).normalized()
        hit, loc, nrm, idx, ob, M = sc.ray_cast(dg, o, d)
        print(f'HG_PROBE {u},{v}: hit={hit} obj={getattr(ob, "name", None)} loc={tuple(round(x, 3) for x in loc)}', flush=True)
        if not hit: continue
        for ra in kr.actors.values():
            G = getattr(ra.p, 'hg', None)
            if G is None or ob not in G.meshes: continue
            tee = next((x for x in G.meshes if any(k in x.name.upper() for k in ('SHIRT', 'TOP', 'SWEATER', 'BLOUSE'))), None)
            jeans = next((x for x in G.meshes if any(k in x.name.upper() for k in ('JEANS', 'TROUSER', 'PANTS'))), None)
            if tee is None or jeans is None: continue
            E = _eval_np([tee, jeans]); tw, _ = E[tee]; jw, jn = E[jeans]
            bv = BVHTree.FromPolygons([V(x) for x in tw], [list(pl.vertices) for pl in tee.data.polygons])
            i = int(np.argmin(((jw - np.array(loc)) ** 2).sum(1))); dist = float(np.sqrt(((jw[i] - np.array(loc)) ** 2).sum()))
            rh = getattr(G, '_jeans_rest_hid', None); vg = jeans.vertex_groups.get('kw_hide_tee'); wv = None
            if vg is not None:
                try: wv = vg.weight(i)
                except RuntimeError: wv = 0.0
            out = bv.ray_cast(V(jw[i]) - V(jn[i]) * 0.002, V(jn[i]), 0.10); inn = bv.ray_cast(V(jw[i]), -V(jn[i]), 0.10)
            print(f'HG_PROBE   nearest {jeans.name} v{i} at {1000 * dist:.1f} mm: rest_hid={None if rh is None else bool(rh[i])} '
                  f'mask_w={wv} out_hit={None if out[0] is None else round(1000 * out[3], 1)}mm '
                  f'in_hit={None if inn[0] is None else round(1000 * inn[3], 1)}mm', flush=True)


# ------------------------------------------------------------------ graft-time cloth fix (seated hips)
JEANS_EDGE = float(os.environ.get('KW_HG_JEANS_EDGE', '0.015'))     # m: jeans stay visible this close to a tee opening (hem)


TEE_OUT = float(os.environ.get('KW_HG_TEE_OUT', '0.009'))
TEE_BAND = 0.06
SEAT_EDGE = 0.012


def prepare(kr):
    """Seated HG people: trousers masked under the top + the top's hem band out.  Since r4 heads_hg masks the trousers for
    every HG person at graft time (_hide_jeans, KW_HG_HIDE_JEANS); here the hem band is added (motion only)."""
    import heads_hg as HH
    for ra in kr.actors.values():
        G = getattr(ra.p, 'hg', None)
        if G is not None: HH._hide_jeans(ra.p, G, band=True)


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
