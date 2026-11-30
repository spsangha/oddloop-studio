"""Retarget proof 2 (test branch only, never published): HOLD E1 sit/stand on the FIXED Ben (HG rig) with
- the kit clothing fit (heads_hg._fit + corrective-driver probes) and the body fixes from bodyfix_lib (build, tee wrap,
  collar, shoes, relaxed fingers),
- analytic two-bone IK: feet locked while the source foot is planted, hands locked to the thigh while the source hand
  rests on it, the pelvis lowered when a locked leg would over-reach (leg-length difference).

    ONLY=<HOLD frames> blender -b -P loop/kw/ep_retarget2.py -- frames 0 1
    sheet frames (743,839,935,1139,1319,1439) -> frames/s_fNNNN.png at 1000 px; every frame -> frames/v_fNNNN.png at 600 px

Motion: HOLD dataset, RAI Institute and Boston Dynamics, CC BY 4.0 (github.com/rai-opensource/hold, E1.bvh); retargeted.
The cast .blend is only READ from KW_HG_LIB; it is never saved, copied or uploaded.
"""
import os, sys, gzip, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh, numpy as np
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
import heads_hg as HGH
import bodyfix_lib as BF

LIB = os.environ.get('KW_HG_LIB', '/tmp/kw-assets/humgen/cast')
SLOT = 'm_young_caucasian'      # Ben
SHEET = (743, 839, 935, 1139, 1319, 1439)
ONLY = [int(x) for x in os.environ.get('ONLY', ','.join(map(str, SHEET))).split(',') if x.strip()]
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'frames'
os.makedirs(OUT, exist_ok=True)
log = lambda *a: print('Saved-info', *a, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- source
bvh = '/tmp/E1.bvh'
with gzip.open(os.path.join(HERE, '_rt', 'E1.bvh.gz'), 'rb') as f, open(bvh, 'wb') as g: g.write(f.read())
bpy.ops.import_anim.bvh(filepath=bvh, axis_forward='Y', axis_up='Z', global_scale=1.0, frame_start=0,
                        use_fps_scale=False, update_scene_fps=False, update_scene_duration=True, rotate_mode='NATIVE')
src = bpy.context.object; src.name = 'SRC'

# ---------- target (in-memory copy)
with bpy.data.libraries.load(os.path.join(LIB, SLOT + '.blend'), link=False) as (a, b):
    b.objects = list(a.objects)
objs = [o for o in b.objects if o is not None]
for o in objs: sc.collection.objects.link(o)
rig = max((o for o in objs if o.type == 'ARMATURE'), key=lambda o: len(o.data.bones))
meshes = [o for o in objs if o.type == 'MESH']
for pb in rig.pose.bones:
    for c in pb.constraints: c.mute = True
if rig.animation_data: rig.animation_data.action = None
bpy.context.view_layer.update()


class P_: name = 'Ben'
G = HGH.Graft(P_(), objs)
G.rest_world = {bn.name: (rig.matrix_world @ bn.head_local, rig.matrix_world @ bn.tail_local, rig.matrix_world @ bn.matrix_local) for bn in rig.data.bones}

# corrective-driver probes (kit 4.12): drivers read a swing-only probe, not the twisted bone
bpy.context.view_layer.objects.active = rig; rig.select_set(True)
drv = sorted({t.bone_target for o in meshes if o.data.shape_keys and o.data.shape_keys.animation_data
              for d in o.data.shape_keys.animation_data.drivers for v in d.driver.variables for t in v.targets
              if v.type == 'TRANSFORMS' and t.bone_target})
bpy.ops.object.mode_set(mode='EDIT'); probes = {}
for hb in drv:
    eb = rig.data.edit_bones.get(hb)
    if eb is None or eb.parent is None: continue
    pr = rig.data.edit_bones.new('kwp_' + hb); pr.head, pr.tail, pr.roll = eb.head.copy(), eb.tail.copy(), eb.roll
    pr.parent = eb.parent; pr.use_deform = False; probes[hb] = pr.name
bpy.ops.object.mode_set(mode='OBJECT')
for hb, pn in probes.items():
    c = rig.pose.bones[pn].constraints.new('DAMPED_TRACK'); c.target = rig; c.subtarget = hb; c.head_tail = 1.0; c.track_axis = 'TRACK_Y'
nd = 0
for o in meshes:
    if not o.data.shape_keys or not o.data.shape_keys.animation_data: continue
    for d in o.data.shape_keys.animation_data.drivers:
        for v in d.driver.variables:
            for t in v.targets:
                if v.type == 'TRANSFORMS' and t.bone_target in probes: t.id = rig; t.bone_target = probes[t.bone_target]; nd += 1
log('probes', len(probes), 'driver targets', nd)
bpy.context.view_layer.update()
try: HGH._fit(P_(), G)
except Exception as e: log('kit fit failed', repr(e))
BF.WRAP = None          # run 2 showed the shrinkwrap creases the chest: off
BF.fix_build(P_(), G)
TEE = next((o for o in meshes if 'SHIRT' in o.name.upper()), None)
TEE_DRV = sorted(BF.driven(TEE)) if TEE else []
for k in TEE_DRV:      # test: tee pose correctives muted (suspected shoulder balloon in this standalone path); values still logged
    if k in TEE.data.shape_keys.key_blocks: TEE.data.shape_keys.key_blocks[k].mute = True
log('tee driven keys muted', TEE_DRV)

MAP = {'spine': 'Hips', 'spine.001': 'Spine1', 'spine.002': 'Spine2', 'spine.003': 'Spine3', 'neck': 'Neck', 'head': 'Head'}
TORSO = set(MAP)
for s, S in (('L', 'Left'), ('R', 'Right')):
    MAP.update({f'shoulder.{s}': f'{S}Shoulder', f'upper_arm.{s}': f'{S}Arm', f'forearm.{s}': f'{S}ForeArm', f'hand.{s}': f'{S}Hand',
                f'thigh.{s}': f'{S}UpLeg', f'shin.{s}': f'{S}Leg', f'foot.{s}': f'{S}Foot'})
TB = rig.data.bones; SB = src.data.bones
Mo = rig.matrix_world.copy(); Ro = Mo.to_quaternion().to_matrix(); Moi = Mo.inverted()
twh = lambda n: Mo @ TB[n].head_local
tleg = (twh('thigh.L') - twh('foot.L')).length
sleg = (SB['LeftUpLeg'].head_local - SB['LeftFoot'].head_local).length
k = tleg / sleg
tl = (twh('thigh.L') - twh('thigh.R')); tl.z = 0
sl = (SB['LeftUpLeg'].head_local - SB['RightUpLeg'].head_local); sl.z = 0
yaw = math.atan2(tl.y, tl.x) - math.atan2(sl.y, sl.x)
src.scale = (k, k, k); src.rotation_euler = (0, 0, yaw)
bpy.context.view_layer.update(); sc.frame_set(60); bpy.context.view_layer.update()
sh = src.matrix_world @ src.pose.bones['Hips'].head
off = twh('spine') - sh
src.location = off; bpy.context.view_layer.update()
Rs = src.matrix_world.to_quaternion().to_matrix()
CORR = {}
for t, s in MAP.items():
    T0 = (Ro @ TB[t].matrix_local.to_3x3()).normalized(); S0 = (Rs @ SB[s].matrix_local.to_3x3()).normalized()
    if t in TORSO: T0p = T0
    else: T0p = (T0 @ V((0, 1, 0))).rotation_difference(S0 @ V((0, 1, 0))).to_matrix() @ T0
    CORR[t] = S0.inverted() @ T0p
order = []
def walk(bn):
    order.append(bn)
    for c in bn.children: walk(c)
for bn in TB:
    if bn.parent is None: walk(bn)
LEN = {}
for s in 'LR':
    LEN['leg' + s] = ((twh(f'shin.{s}') - twh(f'thigh.{s}')).length, (twh(f'foot.{s}') - twh(f'shin.{s}')).length)
    LEN['arm' + s] = ((twh(f'forearm.{s}') - twh(f'upper_arm.{s}')).length, (twh(f'hand.{s}') - twh(f'forearm.{s}')).length)

# relaxed fingers on the HG bones: curl axis from the rest curl of each finger (or the parent's X)
FING = {}
for s in 'LR':
    sg = -1 if s == 'L' else 1
    for f, nm in ((2, 'f_index'), (3, 'f_middle'), (4, 'f_ring'), (5, 'f_pinky'), (1, 'thumb')):
        for j in (1, 2, 3):
            bn = TB.get(f'{nm}.0{j}.{s}')
            if bn is None: continue
            ang = BF.RELAX[f][j - 1] if f > 1 else BF.THUMB[j - 1][0]
            FING[bn.name] = math.radians(ang)
# curl sign: rotating about local X must move the fingertip toward the palm side (= the side the thumb tip is on, rest)
def palm_dir(s):
    a = twh(f'f_index.01.{s}'); p_ = twh(f'f_pinky.01.{s}'); w = twh(f'hand.{s}'); m = twh(f'f_middle.01.{s}')
    n = (a - p_).cross(m - w).normalized()
    th = Mo @ TB[f'thumb.03.{s}'].tail_local
    return n if (th - w).dot(n) > 0 else -n
PALM = {s: palm_dir(s) for s in 'LR' if TB.get(f'f_index.01.{s}')}
SIGN = {}
def curl_side(nm):
    """palm side of one finger chain from its own rest curl (tip of .03 off the line of .01); palm normal if straight"""
    base, s = nm.rsplit('.', 2)[0], nm[-1]
    b1, b3 = TB.get(f'{base}.01.{s}'), TB.get(f'{base}.03.{s}')
    if b1 is None or b3 is None: return PALM.get(s, V((0, 0, -1)))
    h = Mo @ b1.head_local; d = ((Mo @ b1.tail_local) - h).normalized(); c = (Mo @ b3.tail_local) - h
    cs = c - d * c.dot(d)
    return cs.normalized() if cs.length > 0.002 else PALM.get(s, V((0, 0, -1)))
for nm in FING:
    bn = TB[nm]; R3 = (Ro @ bn.matrix_local.to_3x3())
    tip = R3 @ V((0, bn.length, 0)); rot = R3 @ Matrix.Rotation(0.3, 3, 'X') @ R3.inverted()
    SIGN[nm] = 1 if ((rot @ tip) - tip).dot(curl_side(nm)) > 0 else -1
log('finger bones', len(FING), 'signs', sorted(set(SIGN.values())))


def chain(Rw, root):
    """Rw: bone -> desired world 3x3 (mapped bones); root: world hips position. Returns pose matrices (armature space)."""
    P = {}
    for bn in order:
        P[bn.name] = bn.matrix_local.copy() if bn.parent is None else P[bn.parent.name] @ bn.parent.matrix_local.inverted() @ bn.matrix_local
        if bn.name in FING:
            P[bn.name] = P[bn.name] @ Matrix.Rotation(SIGN[bn.name] * FING[bn.name], 4, 'X')
        if bn.name in Rw:
            loc = Moi @ root if bn.name == 'spine' else P[bn.name].to_translation()
            P[bn.name] = Matrix.LocRotScale(loc, (Ro.inverted() @ Rw[bn.name]).to_quaternion(), (1, 1, 1))
    return P
W = lambda P, n: Mo @ P[n].to_translation()
WT = lambda P, n: Mo @ (P[n] @ V((0, TB[n].length, 0)))


def fk(f):
    sc.frame_set(f)
    Sw = {s: (src.matrix_world @ src.pose.bones[s].matrix) for s in set(MAP.values())}
    Rw = {t: Sw[s].to_3x3().normalized() @ CORR[t] for t, s in MAP.items()}
    return Rw, Sw['Hips'].to_translation(), Sw


def two_bone(Rw, P, a_, b_, c_, goal, la, lb):
    H = W(P, a_); K0 = W(P, b_); d = goal - H; dl = d.length; u = d / max(dl, 1e-6)
    dl = min(max(dl, abs(la - lb) + 1e-4), la + lb - 1e-4)
    pv = (K0 - H) - u * (K0 - H).dot(u)
    pv = pv.normalized() if pv.length > 1e-5 else (Rw[a_] @ V((0, 0, 1)))
    ca = (la * la + dl * dl - lb * lb) / (2 * la * dl); sa = math.sqrt(max(0.0, 1 - ca * ca))
    K = H + u * la * ca + pv * la * sa; Gc = H + u * dl
    Rw[a_] = (Rw[a_] @ V((0, 1, 0))).rotation_difference(K - H).to_matrix() @ Rw[a_]
    Rw[b_] = (Rw[b_] @ V((0, 1, 0))).rotation_difference(Gc - K).to_matrix() @ Rw[b_]


# ---------- pre-pass: contacts from the SOURCE (feet planted, hands resting on the thighs)
F0, F1, STEP = 680, 1520, 2
for o in meshes: o.hide_viewport = True
pre = {}
for f in range(F0, F1 + 1, STEP):
    Rw, root, Sw = fk(f); P = chain(Rw, root)
    r = {}
    for s, S in (('L', 'Left'), ('R', 'Right')):
        r['sa' + s] = Sw[f'{S}Foot'].to_translation(); r['sw' + s] = Sw[f'{S}Hand'].to_translation(); r['sk' + s] = Sw[f'{S}Leg'].to_translation()
        r['ta' + s] = W(P, f'foot.{s}'); r['tw' + s] = W(P, f'hand.{s}')
    pre[f] = r
FR = sorted(pre)
def spans(test, minlen=10):
    out = []; cur = []
    for f in FR:
        if test(f): cur.append(f)
        else:
            if len(cur) * STEP >= minlen: out.append((cur[0], cur[-1]))
            cur = []
    if len(cur) * STEP >= minlen: out.append((cur[0], cur[-1]))
    return out
def speed(key, f):
    i = FR.index(f); a = pre[FR[max(0, i - 2)]][key]; b = pre[FR[min(len(FR) - 1, i + 2)]][key]
    return (b - a).length / ((FR[min(len(FR) - 1, i + 2)] - FR[max(0, i - 2)]) or 1)
FOOT = {s: spans(lambda f, s=s: speed('sa' + s, f) < 0.0012 and pre[f]['sa' + s].z < 0.16) for s in 'LR'}
# hand on the thigh: wrist within 20 cm of the source knee and slow
HAND = {s: spans(lambda f, s=s: (pre[f]['sw' + s] - pre[f]['sk' + s]).length < 0.22 and speed('sw' + s, f) < 0.0012, minlen=24) for s in 'LR'}
log('foot spans', FOOT, 'hand spans', HAND)
RAMP = 8      # source frames of blend outside each span
def weight(sp, f):
    for a_, b_ in sp:
        if a_ <= f <= b_: return 1.0, a_
        if a_ - RAMP <= f < a_: return (f - (a_ - RAMP)) / RAMP, a_
        if b_ < f <= b_ + RAMP: return 1.0 - (f - b_) / RAMP, a_
    return 0.0, None
LOCKF = {}; LOCKH = {}


def pose_at(f, ik=True):
    Rw, root, Sw = fk(f); P = chain(Rw, root)
    info = {}
    if ik:
        goals = {}
        for s in 'LR':
            w, a0 = weight(FOOT[s], f)
            if w > 0:
                if (s, a0) not in LOCKF:
                    Rw0, root0, _ = fk(a0); P0 = chain(Rw0, root0); LOCKF[(s, a0)] = (W(P0, f'foot.{s}'), Rw0.get(f'foot.{s}')); fk(f)
                goals[s] = (W(P, f'foot.{s}').lerp(LOCKF[(s, a0)][0], w), LOCKF[(s, a0)][1], w)
        # pelvis: lower when a locked leg would over-reach
        drop = 0.0
        for s, (gl, _r, _w) in goals.items():
            la, lb = LEN['leg' + s]; d = (gl - W(P, f'thigh.{s}')).length - 0.995 * (la + lb)
            drop = max(drop, d)
        if drop > 0: root = root - V((0, 0, drop * 1.05)); P = chain(Rw, root)
        info['pelvis_drop_cm'] = round(100 * drop, 1)
        for s, (gl, r0, w) in goals.items():
            two_bone(Rw, P, f'thigh.{s}', f'shin.{s}', f'foot.{s}', gl, *LEN['leg' + s])
            fb = f'foot.{s}'      # foot orientation held too (no toe swivel while planted)
            if r0 is not None and fb in Rw: Rw[fb] = Rw[fb].to_quaternion().slerp(r0.to_quaternion(), w).to_matrix()
        P = chain(Rw, root)
        for s in 'LR':
            w, a0 = weight(HAND[s], f)
            if w <= 0: continue
            if (s, a0) not in LOCKH:
                Rw0, root0, _ = fk(a0); P0 = chain(Rw0, root0)
                # (the lock frame is solved with the same leg IK so the thigh frame matches)
                Rt0 = (Mo.to_3x3() @ P0[f'thigh.{s}'].to_3x3()).normalized()
                LOCKH[(s, a0)] = Rt0.inverted() @ (W(P0, f'hand.{s}') - WT(P0, f'thigh.{s}')); fk(f)
            Rt = (Mo.to_3x3() @ P[f'thigh.{s}'].to_3x3()).normalized()
            goal = WT(P, f'thigh.{s}') + Rt @ LOCKH[(s, a0)]
            gl = W(P, f'hand.{s}').lerp(goal, w); info['hgoal' + s] = goal if w >= 1 else None
            two_bone(Rw, P, f'upper_arm.{s}', f'forearm.{s}', f'hand.{s}', gl, *LEN['arm' + s])
        P = chain(Rw, root)
    for bn in order:
        pb = rig.pose.bones[bn.name]; pb.rotation_mode = 'QUATERNION'
        Lr = bn.matrix_local if bn.parent is None else bn.parent.matrix_local.inverted() @ bn.matrix_local
        Pp = Matrix.Identity(4) if bn.parent is None else P[bn.parent.name]
        pb.matrix_basis = Lr.inverted() @ Pp.inverted() @ P[bn.name]
    info['P'] = P; info['Sw'] = Sw
    return info


# ---------- metric pass
rows = []
for ik in (False, True):
    LOCKF.clear(); LOCKH.clear()
    acc = {s: dict(slide=0.0, toe=0.0, n=0) for s in 'LR'}; herr = {s: [] for s in 'LR'}; drops = []
    prev = None
    for f in range(F0 + 20, F1 - 20, STEP):
        inf = pose_at(f, ik); P = inf['P']; drops.append(inf.get('pelvis_drop_cm', 0))
        cur = {s: (W(P, f'foot.{s}'), WT(P, f'foot.{s}')) for s in 'LR'}
        if prev is not None:
            for s in 'LR':
                if any(a_ <= f - STEP and f <= b_ for a_, b_ in FOOT[s]):
                    acc[s]['slide'] += (cur[s][0] - prev[s][0]).length; acc[s]['toe'] += (cur[s][1] - prev[s][1]).length; acc[s]['n'] += 1
        prev = cur
        for s in 'LR':
            g = inf.get('hgoal' + s)
            if g is not None: herr[s].append((W(P, f'hand.{s}') - g).length)
    m = dict(ik=ik, foot_slide_planted_cm={s: round(100 * acc[s]['slide'], 1) for s in 'LR'},
             toe_slide_planted_cm={s: round(100 * acc[s]['toe'], 1) for s in 'LR'}, planted_steps={s: acc[s]['n'] for s in 'LR'},
             hand_goal_err_cm={s: (round(100 * max(herr[s]), 2) if herr[s] else None) for s in 'LR'},
             hand_contact_frames={s: len(herr[s]) for s in 'LR'}, pelvis_drop_max_cm=max(drops))
    log('METRICS', json.dumps(m))
for o in meshes: o.hide_viewport = False
LOCKF.clear(); LOCKH.clear()

# ---------- set: floor, stool (HOLD seat-plate corners down to the floor), source stick figure, camera, light
sc.frame_set(1139); bpy.context.view_layer.update()
def mat(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Roughness'].default_value = rough
    return m
fw = src.matrix_world
hipsL = fw @ src.pose.bones['LeftUpLeg'].head; hipsR = fw @ src.pose.bones['RightUpLeg'].head
left = (hipsL - hipsR); left.z = 0; left.normalize()
fwd = left.cross(V((0, 0, 1))).normalized()
corners = [fw @ src.pose.bones[n].tail for n in src.pose.bones.keys() if n.startswith('Chair_') and 'corner' in n]
cam_dir = (fwd * math.cos(math.radians(35)) + left * math.sin(math.radians(35))).normalized()
SIDE = cam_dir.cross(V((0, 0, 1))).normalized() * -1.15
def hull(name, pts, m, shift):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for p in pts: bm.verts.new(p + shift); bm.verts.new(V((p.x, p.y, 0.0)) + shift)
    bmesh.ops.convex_hull(bm, input=bm.verts); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m); return o
if len(corners) >= 4:
    hull('chair', corners, mat('chair', (0.45, 0.3, 0.18)), V()); hull('chair_src', corners, mat('chair2', (0.45, 0.3, 0.18)), SIDE)
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0)); bpy.context.object.data.materials.append(mat('floor', (0.5, 0.5, 0.52), 0.8))
stick_m = mat('stick', (0.15, 0.35, 0.85), 0.4); stick_l = mat('stickL', (0.85, 0.2, 0.2), 0.4)
BODY = [n for n in src.pose.bones.keys() if not n.startswith(('Chair', 'Z_UP')) and 'Estimated' not in n]
def stick():
    for o in [o for o in sc.objects if o.name.startswith('stick')]: bpy.data.objects.remove(o)
    me = bpy.data.meshes.new('stick'); bm = bmesh.new()
    for n in BODY:
        pb = src.pose.bones[n]; a = fw @ pb.head + SIDE; b_ = fw @ pb.tail + SIDE
        if (b_ - a).length < 0.01: continue
        q = V((0, 0, 1)).rotation_difference((b_ - a).normalized())
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.018, radius2=0.018, depth=(b_ - a).length,
                                  matrix=Matrix.LocRotScale((a + b_) / 2, q, (1, 1, 1)))
        for v in r['verts']:
            for fc in v.link_faces: fc.material_index = 1 if n.startswith('Left') else 0
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.03 if n != 'Head' else 0.09, matrix=Matrix.Translation(b_ if n == 'Head' else a))
    bm.to_mesh(me); bm.free(); me.materials.append(stick_m); me.materials.append(stick_l)
    o = bpy.data.objects.new('stick', me); sc.collection.objects.link(o)
cdata = bpy.data.cameras.new('cam'); cdata.lens = 45; cam = bpy.data.objects.new('cam', cdata); sc.collection.objects.link(cam); sc.camera = cam
centre = V((hipsL.x + hipsR.x, hipsL.y + hipsR.y, 0)) / 2 + SIDE / 2; centre.z = 0.72
cam.location = centre + cam_dir * 4.4 + V((0, 0, 0.25))
cam.rotation_euler = (centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.0; so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(50), 0, math.atan2(cam_dir.y, cam_dir.x) + math.radians(110))
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = sc.world.node_tree.nodes['Background']
bg.inputs['Strength'].default_value = 0.9; bg.inputs['Color'].default_value = (0.6, 0.62, 0.66, 1)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
sc.render.image_settings.file_format = 'PNG'; sc.render.resolution_percentage = 100

# prime the locks in time order (locks are taken at the span start)
for f in sorted(ONLY):
    inf = pose_at(f); stick(); bpy.context.view_layer.update()
    if f in SHEET:
        P = inf['P']; rep = {}
        for s in 'LR':      # palm-to-thigh gap: palm centre (hand mid) to the nearest body point that is NOT the hand itself
            pc = (W(P, f'hand.{s}') + WT(P, f'hand.{s}')) / 2; th = (W(P, f'thigh.{s}') + WT(P, f'thigh.{s}')) / 2
            rep['palm_to_thigh_axis_cm' + s] = round(100 * (pc - th).length, 1)
            rep['ankle_z_cm' + s] = round(100 * W(P, f'foot.{s}').z, 1)
        if TEE is not None:
            kbt = TEE.data.shape_keys.key_blocks; rep['tee_driven'] = {k: round(kbt[k].value, 2) for k in TEE_DRV if k in kbt}
        log('frame', f, json.dumps(rep))
        sc.cycles.samples = 32; sc.render.resolution_x = sc.render.resolution_y = 1000
        sc.render.filepath = os.path.abspath(os.path.join(OUT, f's_f{f:04d}.png')); bpy.ops.render.render(write_still=True)
    sc.cycles.samples = 12; sc.render.resolution_x = sc.render.resolution_y = 600
    sc.render.filepath = os.path.abspath(os.path.join(OUT, f'v_f{f:04d}.png')); bpy.ops.render.render(write_still=True)
