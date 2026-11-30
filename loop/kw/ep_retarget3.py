"""HOLD E1 sit/stand on Ben through the KIT path (test branch only): kit-loaded Ben (kit clothing fit, no standalone loader),
MakeHuman bones re-aimed every frame to the HOLD segment directions, feet locked while the source foot is planted,
palms placed on the thighs while the source hand rests there, hands +12% / feet +8% (posture_solve).

    ONLY=0,2,4,... KW_HEADS=humgen blender -b -P loop/kw/ep_retarget3.py -- frames 0 1
Kit frame k (24 fps) -> HOLD frame 743 + k * 119.88 / 24. Prints 'Saved-r3' metric lines.
"""
import sys, os, json, math, gzip
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
os.environ.setdefault('KW_NOCHECK', '1')
import kwkit as KW
F0 = 743; NK = 152
ep = KW.Episode('ep_retarget3', voice_lines=["Sit test."], duration=NK / 24 + 0.05)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
ep.shot(0.0, 'clip', set='street', cast={ben: KW.pose('stand', at='stand', face='calm')}, cam=KW.cam.wide(ben, side=35, push=0.0))

import bpy
from mathutils import Vector as V, Matrix
import heads_hg as HGH, kwrun
import bodyfix_lib as BF, posture_solve as PS
log = lambda *a: print('Saved-r3 ' + ' '.join(str(x) for x in a), flush=True)

# ---------- HOLD E1 (numpy BVH reader)
def parse(txt):
    toks = txt.split(); i = 1; joints = []; stack = []; cur = None
    while toks[i] != 'MOTION':
        t = toks[i]
        if t in ('ROOT', 'JOINT'):
            j = dict(name=toks[i + 1], parent=stack[-1] if stack else None, off=np.zeros(3), ch=[]); joints.append(j); cur = j; i += 2
        elif t == 'End': i += 8
        elif t == '{': stack.append(cur); i += 1
        elif t == '}': stack.pop(); cur = stack[-1] if stack else None; i += 1
        elif t == 'OFFSET': cur['off'] = np.array([float(x) for x in toks[i + 1:i + 4]]); i += 4
        elif t == 'CHANNELS': n = int(toks[i + 1]); cur['ch'] = toks[i + 2:i + 2 + n]; i += 2 + n
        else: i += 1
    nf = int(toks[i + 2]); nch = sum(len(j['ch']) for j in joints)
    data = np.array(toks[i + 6:i + 6 + nf * nch], dtype=float).reshape(nf, nch); return joints, data
def rotm(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); R = np.zeros(a.shape + (3, 3)); R[..., 0, 0] = R[..., 1, 1] = R[..., 2, 2] = 1
    k = 'XYZ'.index(ax); u, v = [(1, 2), (2, 0), (0, 1)][k]; R[..., u, u] = c; R[..., v, v] = c; R[..., u, v] = -s; R[..., v, u] = s; return R
def fk(joints, data):
    F = len(data); col = 0; G = {}; P = {}
    for j in joints:
        pos = np.tile(j['off'], (F, 1)); R = np.tile(np.eye(3), (F, 1, 1))
        for ch in j['ch']:
            v = data[:, col]; col += 1
            if ch.endswith('position'): pos = pos.copy(); pos[:, 'XYZ'.index(ch[0])] = v
            else: R = R @ rotm(ch[0], v)
        if j['parent'] is None: Gr, Gp = R, pos
        else: pr, pp = G[j['parent']['name']]; Gp = pp + np.einsum('fij,fj->fi', pr, pos); Gr = pr @ R
        G[j['name']] = (Gr, Gp); P[j['name']] = Gp
    return P
jo, da = parse(gzip.open(os.path.join(HERE, '_rt', 'E1.bvh.gz'), 'rt').read())
SP = fk(jo, da)
M = dict(pelvis=None, spine_mid='Spine2', neck='Neck', head='Head')
for s, S in (('L', 'Left'), ('R', 'Right')):
    M.update({f'clav_{s}': f'{S}Shoulder', f'shoulder_{s}': f'{S}Arm', f'elbow_{s}': f'{S}ForeArm', f'wrist_{s}': f'{S}Hand',
              f'hip_{s}': f'{S}UpLeg', f'knee_{s}': f'{S}Leg', f'ankle_{s}': f'{S}Foot', f'toe_{s}': f'{S}ToeBase'})
def src(h):
    J = {k: SP[v][h] for k, v in M.items() if v}; J['pelvis'] = (J['hip_L'] + J['hip_R']) / 2; return J
hold = lambda k: min(len(da) - 1, F0 + int(round(k * 119.88 / 24)))
# contacts from the source over the clip (ankle slow + low; wrist near the knee + slow)
HF = list(range(F0 - 40, min(len(da), F0 + 800)))
def spd(name, h, w=3): a = SP[name][max(0, h - w)]; b = SP[name][min(len(da) - 1, h + w)]; return np.linalg.norm(b - a) / (2 * w)
zfloor = min(SP['LeftFoot'][:, 2].min(), SP['RightFoot'][:, 2].min())
plant = {s: {h for h in HF if spd(f'{S}Foot', h) < 0.0012 and SP[f'{S}Foot'][h, 2] < zfloor + 0.05} for s, S in (('L', 'Left'), ('R', 'Right'))}
rest = {s: {h for h in HF if np.linalg.norm(SP[f'{S}Hand'][h] - SP[f'{S}Leg'][h]) < 0.24 and spd(f'{S}Hand', h) < 0.0015} for s, S in (('L', 'Left'), ('R', 'Right'))}
def runs(S_):
    out = []; cur = []
    for h in HF:
        if h in S_: cur.append(h)
        else:
            if len(cur) > 20: out.append((cur[0], cur[-1]))
            cur = []
    if len(cur) > 20: out.append((cur[0], cur[-1]))
    return out
PLANT = {s: runs(plant[s]) for s in 'LR'}; REST = {s: runs(rest[s]) for s in 'LR'}
RAMP = 30      # source frames (~0.25 s)
def wt(sp, h):
    for a, b in sp:
        if a <= h <= b: return 1.0, a
        if a - RAMP <= h < a: return (h - a + RAMP) / RAMP, a
        if b < h <= b + RAMP: return 1.0 - (h - b) / RAMP, a
    return 0.0, None
log('spans plant', PLANT, 'rest', REST)

ST = {}
def frame_dirs(J, Rz):
    return {k: Rz @ v for k, v in J.items()}

def pose_hook(rt, t):
    k = int(round(t * 24)); h = hold(k)
    for ra in rt.actors.values():
        p = ra.p; G = getattr(p, 'hg', None)
        if G is None: continue
        if 'init' not in ST:
            C0 = PS.Contact(G); PS.ik_off(p); r0 = {}; PS.scale_extremities(p, G, C0, r0); log('ext', json.dumps(r0))
            f, l = PS.frame_of(p); Jb = PS.joints(p)
            ST['clav0'] = {s_: math.degrees(math.asin((PS.hw(p, f'upperarm01.{s_}') - PS.hw(p, f'clavicle.{s_}')).normalized().z)) for s_ in 'LR'}
            ST['head0'] = (PS.A(p) @ p.pb('head').matrix).to_3x3().normalized()
            # yaw: the source facing while seated (frame 1139) -> Ben's facing
            Js = src(1139); ls = Js['hip_L'] - Js['hip_R']; ls[2] = 0; ls /= np.linalg.norm(ls); fs = np.cross(ls, [0, 0, 1])
            yaw = math.atan2(f.y, f.x) - math.atan2(fs[1], fs[0]); Rz = np.array(Matrix.Rotation(yaw, 3, 'Z'))
            legB = (V(Jb['hip_R']) - V(Jb['knee_R'])).length + (V(Jb['knee_R']) - V(Jb['ankle_R'])).length
            J0 = src(F0); legS = np.linalg.norm(J0['hip_R'] - J0['knee_R']) + np.linalg.norm(J0['knee_R'] - J0['ankle_R'])
            ST.update(init=1, Rz=Rz, k=legB / legS, loc0=p.rig.location.copy(), pel0=V(Jb['pelvis']), s0=J0['pelvis'].copy(), C=C0,
                      lock={}, z0=None, yaw=math.degrees(yaw))
            # seat (attempt 5: the HOLD chair corner joints are static offsets, the box came out 0 size):
            # a plain box under the seated pelvis of HOLD frame 1139, top 10 cm below the hip joints
            Js_ = {n: Rz @ ((v - J0['pelvis']) * (legB / legS)) + np.array(Jb['pelvis']) for n, v in Js.items()}
            pz = Js_['pelvis']; lat = Js_['hip_L'] - Js_['hip_R']; lat[2] = 0; lat /= np.linalg.norm(lat)
            fw = (Js_['knee_L'] + Js_['knee_R']) / 2 - pz; fw[2] = 0; fw /= np.linalg.norm(fw)
            top = pz[2] - 0.10; ctr = pz + fw * 0.08; ctr[2] = top / 2
            bpy.ops.mesh.primitive_cube_add(size=1, location=tuple(ctr)); bx = bpy.context.active_object; bx.name = 'r3_seat'
            bx.rotation_euler = (0, 0, math.atan2(fw[1], fw[0])); bx.scale = (0.46, 0.50, max(0.05, top))
            mt = bpy.data.materials.new('r3_seat'); mt.use_nodes = True
            mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.36, 0.25, 0.16, 1); bx.data.materials.append(mt)
            ST['seat'] = [round(float(x), 3) for x in (*ctr[:2], top)]
            log('init yaw', round(ST['yaw'], 1), 'scale k', round(ST['k'], 3), 'seat', ST.get('seat'))
        PS.ik_off(p); Rz, kk = ST['Rz'], ST['k']; J = src(h)
        W = {n: V(Rz @ ((v - ST['s0']) * kk)) + ST['pel0'] for n, v in J.items()}       # source joints in Ben space
        # 1. pelvis position + hip line
        cur = V(PS.joints(p)['pelvis']); p.rig.location = p.rig.location + (W['pelvis'] - cur); PS.upd()
        if ST['z0'] is not None: pass
        hl = PS.hw(p, 'upperleg01.L') - PS.hw(p, 'upperleg01.R'); tl = W['hip_L'] - W['hip_R']
        q = hl.rotation_difference(tl); PS.rot_about(p, 'root', q.to_matrix(), V(PS.joints(p)['pelvis']))
        cur = V(PS.joints(p)['pelvis']); p.rig.location = p.rig.location + (W['pelvis'] - cur); PS.upd()
        # 2. segment directions
        J_ = lambda: PS.joints(p)
        def seg(bones, a, b, end):
            T = V(J_()[a]) + (W[b] - W[a]).normalized() * (V(J_()[b]) - V(J_()[a])).length
            for bn in bones: PS.aim(p, bn, lambda: V(J_()[end]), T, 2)
        seg(('spine05', 'spine04'), 'pelvis', 'spine_mid', 'spine_mid'); seg(('spine03', 'spine02'), 'spine_mid', 'neck', 'neck')
        seg(('neck01', 'neck02'), 'neck', 'head', 'head')
        for s in 'LR':
            # clavicle: source direction, but its slope clamped to the kit's -6 deg (HOLD clavicle joints sit lower; see posture_solve)
            a_ = PS.hw(p, f'clavicle.{s}'); e_ = lambda s=s: PS.hw(p, f'upperarm01.{s}'); d_ = (W[f'shoulder_{s}'] - W[f'clav_{s}']).normalized()
            el = max(math.degrees(math.asin(max(-1, min(1, d_.z)))), ST['clav0'][s] - PS.CLAV_MAX_DROP); hz = V((d_.x, d_.y, 0)).normalized()
            PS.aim(p, f'clavicle.{s}', e_, a_ + (hz * math.cos(math.radians(el)) + PS.UP * math.sin(math.radians(el))) * (e_() - a_).length, 2)
            seg((f'upperarm01.{s}',), f'shoulder_{s}', f'elbow_{s}', f'elbow_{s}'); seg((f'lowerarm01.{s}',), f'elbow_{s}', f'wrist_{s}', f'wrist_{s}')
            seg((f'upperleg01.{s}',), f'hip_{s}', f'knee_{s}', f'knee_{s}'); seg((f'lowerleg01.{s}',), f'knee_{s}', f'ankle_{s}', f'ankle_{s}')
            seg((f'foot.{s}',), f'ankle_{s}', f'toe_{s}', f'toe_{s}')
        PS.set_world_rot(p, 'head', ST['head0'])                 # eye-line level (kit head), neck carries the lean
        # 3. one constant floor offset (first frame: shoe sole at -3 mm)
        if ST['z0'] is None:
            sh = PS.piece(G, 'SNEAKER') or PS.piece(G, 'SHOE'); zmin = float(PS.ev(sh)[0][:, 2].min()); ST['z0'] = -0.003 - zmin
            bx = bpy.data.objects.get('r3_seat')
            if bx is not None:
                tz = ST['seat'][2] + ST['z0']; bx.location.z = tz / 2; bx.scale.z = max(0.05, tz); ST['seat'][2] = round(tz, 3); log('seat', ST['seat'])
        p.rig.location.z += ST['z0']; PS.upd()
        f, l = PS.frame_of(p); rep = {'k': k, 'hold': h}
        # 4. feet locked while planted (ankle position + foot rotation), pelvis lowered on over-reach
        goals = {}
        for s in 'LR':
            w, a0 = wt(PLANT[s], h)
            if w <= 0: continue
            if (s, a0) not in ST['lock']: ST['lock'][(s, a0)] = (PS.hw(p, f'foot.{s}'), (PS.A(p) @ p.pb(f'foot.{s}').matrix).to_3x3().normalized())
            Lp, Lr = ST['lock'][(s, a0)]; goals[s] = (PS.hw(p, f'foot.{s}').lerp(Lp, w), Lr, w)
        drop = 0.0
        for s, (g, _, _) in goals.items():
            a_ = (PS.hw(p, f'lowerleg01.{s}') - PS.hw(p, f'upperleg01.{s}')).length; b_ = (PS.hw(p, f'foot.{s}') - PS.hw(p, f'lowerleg01.{s}')).length
            drop = max(drop, (g - PS.hw(p, f'upperleg01.{s}')).length - 0.995 * (a_ + b_))
        if drop > 0: p.rig.location.z -= drop; PS.upd()
        rep['pelvis_drop_cm'] = round(100 * drop, 1)
        for s, (g, Lr, w) in goals.items():
            pole = PS.hw(p, f'lowerleg01.{s}') - PS.hw(p, f'upperleg01.{s}')
            PS.two_bone(p, f'upperleg01.{s}', f'lowerleg01.{s}', f'foot.{s}', g, f + pole * 0.5)
            Rc = (PS.A(p) @ p.pb(f'foot.{s}').matrix).to_3x3().normalized()
            PS.set_world_rot(p, f'foot.{s}', Rc.to_quaternion().slerp(Lr.to_quaternion(), w).to_matrix())
            rep[f'foot_err_cm_{s}'] = round(100 * (PS.hw(p, f'foot.{s}') - ST['lock'][(s, wt(PLANT[s], h)[1])][0]).length, 2) if w >= 1 else None
            rep[f'planted_{s}'] = w >= 1
        # 5. palms: on the thighs while the source hand rests there, otherwise facing the thighs
        for s in 'LR':
            out = l if s == 'L' else -l
            w, a0 = wt(REST[s], h)
            fa = (PS.hw(p, f'wrist.{s}') - PS.hw(p, f'lowerarm01.{s}')).normalized()
            if w <= 0:
                PS.orient_hand(p, s, fa, -f)
                sz = PS.hw(p, f'upperarm01.{s}').z; S_ = PS.hw(p, f'upperarm01.{s}'); ab = 0
                for ab in range(0, 14, 2):                       # swing the arm out until hand/upper arm clear jeans and torso
                    if ab: PS.rot_about(p, f'upperarm01.{s}', Matrix.Rotation(math.radians(2 * (1 if s == 'L' else -1)), 3, f), S_)
                    g, pn = ST['C'].measure(s, 'hand'); ga = ST['C'].arm_torso(s, sz)
                    if pn == 0 and (ga is None or ga >= 0): break
                rep[f'arm_out_deg_{s}'] = ab; continue
            H, K = PS.hw(p, f'upperleg01.{s}'), PS.hw(p, f'lowerleg01.{s}'); T = H.lerp(K, 0.62) + out * 0.015
            jz = PS.ev(ST['C'].jeans)[0]; near = jz[np.linalg.norm(jz[:, :2] - np.array(T[:2]), axis=1) < 0.04]
            top = float(near[:, 2].max()) if len(near) else T.z + 0.07
            along = (K - H).normalized(); lift = ST.get(('lift', s), 0.012)
            for it in range(3):
                palm = V((T.x, T.y, top + lift)); wr0 = palm - along * 0.05 * PS.HAND_K
                wr = PS.hw(p, f'wrist.{s}').lerp(wr0, w)
                PS.two_bone(p, f'upperarm01.{s}', f'lowerarm01.{s}', f'wrist.{s}', wr, -f * 0.7 - PS.UP * 0.5 + out * 0.25)
                a1 = fa.lerp((along - PS.UP * 0.1).normalized(), w).normalized(); c1 = (-f).lerp(out, w).normalized()
                PS.orient_hand(p, s, a1, c1)
                if w < 1: break
                g, pn = ST['C'].measure(s, 'hand')
                if pn == 0 and g < 0.03: break
                lift += 0.006 if pn else -0.004
            ST[('lift', s)] = lift
            if w >= 1: rep[f'palm_thigh_cm_{s}'] = round(100 * g, 1); rep[f'palm_pen_{s}'] = pn
        log('frame', json.dumps(rep))
ep.pose_hook = pose_hook

# relaxed fingers when not resting (posture_solve RELAX set via bodyfix_lib)
_graft = HGH.graft
def graft(kr, ra, role):
    G = _graft(kr, ra, role)
    if G is not None: BF.WRAP = None; BF.AVG = 0.0; BF.fix_build(ra.p, G)
    return G
HGH.graft = graft
ep.run()
