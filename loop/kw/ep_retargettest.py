"""Retarget proof (test branch only, never published): HOLD E1 (sit on a chair, stand up) -> Human Generator rig of Ben.

    ONLY=743,839,... blender -b -P loop/kw/ep_retargettest.py -- frames 0 1     (ONLY = HOLD source frame numbers, 119.88 fps)

Motion: HOLD dataset, RAI Institute and Boston Dynamics, CC BY 4.0 (github.com/rai-opensource/hold, E1.bvh); retargeted.
The cast .blend is only READ from KW_HG_LIB (private kw-assets clone); it is never saved, copied or uploaded.
Each still: the HG character (left) and the HOLD source skeleton (right, same frame, same scale).
Method: rest-aligned world-space rotation transfer. Per mapped bone, target_world(t) = S(t) S0^-1 Swing(T0->S0) T0
(torso bones skip the swing). Hips translation from the source, scaled by leg length. No IK, no clamps (the proof
shows the raw transfer).
"""
import os, sys, gzip, math, json
import bpy, bmesh
from mathutils import Vector as V, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('KW_HG_LIB', '/tmp/kw-assets/humgen/cast')
SLOT = os.environ.get('KW_RT_SLOT', 'm_young_caucasian')      # Ben
ONLY = [int(x) for x in os.environ.get('ONLY', '743,839,935,1139,1319,1439').split(',') if x.strip()]
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'frames'
os.makedirs(OUT, exist_ok=True)
log = lambda *a: print('Saved-info', *a, flush=True)     # the workflow log keeps lines with 'Saved'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- source
bvh = '/tmp/E1.bvh'
with gzip.open(os.path.join(HERE, '_rt', 'E1.bvh.gz'), 'rb') as f, open(bvh, 'wb') as g: g.write(f.read())
bpy.ops.import_anim.bvh(filepath=bvh, axis_forward='Y', axis_up='Z', global_scale=1.0, frame_start=0,
                        use_fps_scale=False, update_scene_fps=False, update_scene_duration=True, rotate_mode='NATIVE')
src = bpy.context.object; src.name = 'SRC'

# ---------- target
with bpy.data.libraries.load(os.path.join(LIB, SLOT + '.blend'), link=False) as (a, b):
    b.objects = list(a.objects)
objs = [o for o in b.objects if o is not None]
for o in objs: sc.collection.objects.link(o)
rig = max((o for o in objs if o.type == 'ARMATURE'), key=lambda o: len(o.data.bones))
meshes = [o for o in objs if o.type == 'MESH']
ncon = 0
for pb in rig.pose.bones:
    for c in pb.constraints: c.mute = True; ncon += 1
rig.animation_data_clear() if rig.animation_data and rig.animation_data.action else None
log('rig', rig.name, 'bones', len(rig.data.bones), 'muted constraints', ncon, 'meshes', [o.name for o in meshes])
log('rig bones', [bn.name for bn in rig.data.bones if not bn.name.startswith(('f_', 'thumb', 'palm', 'DEF', 'ORG', 'MCH'))][:80])

MAP = {'spine': 'Hips', 'spine.001': 'Spine1', 'spine.002': 'Spine2', 'spine.003': 'Spine3', 'neck': 'Neck', 'head': 'Head'}
TORSO = set(MAP)
for s, S in (('L', 'Left'), ('R', 'Right')):
    MAP.update({f'shoulder.{s}': f'{S}Shoulder', f'upper_arm.{s}': f'{S}Arm', f'forearm.{s}': f'{S}ForeArm', f'hand.{s}': f'{S}Hand',
                f'thigh.{s}': f'{S}UpLeg', f'shin.{s}': f'{S}Leg', f'foot.{s}': f'{S}Foot'})
miss = [k for k, v in MAP.items() if k not in rig.data.bones or v not in src.data.bones]
log('missing map', miss)
MAP = {k: v for k, v in MAP.items() if k not in miss}

TB = rig.data.bones; SB = src.data.bones
Mo = rig.matrix_world.copy(); Ro = Mo.to_quaternion().to_matrix()
twh = lambda n: Mo @ TB[n].head_local
# scale k: leg length (hip joint -> ankle), target / source rest
tleg = (twh('thigh.L') - twh('foot.L')).length
sleg = (SB['LeftUpLeg'].head_local - SB['LeftFoot'].head_local).length
k = tleg / sleg
# yaw: source rest left vector -> target rest left vector
tl = (twh('thigh.L') - twh('thigh.R')); tl.z = 0
sl = (SB['LeftUpLeg'].head_local - SB['RightUpLeg'].head_local); sl.z = 0
yaw = math.atan2(tl.y, tl.x) - math.atan2(sl.y, sl.x)
src.scale = (k, k, k); src.rotation_euler = (0, 0, yaw)
bpy.context.view_layer.update()
sc.frame_set(60); bpy.context.view_layer.update()
sh = src.matrix_world @ src.pose.bones['Hips'].head
off = twh('spine') - sh
off.z = twh('spine').z - sh.z
src.location = off
bpy.context.view_layer.update()
log(f'scale k {k:.3f} yaw {math.degrees(yaw):.1f} offset {tuple(round(x, 3) for x in off)} target foot z {twh("foot.L").z:.3f}')

Rs = src.matrix_world.to_quaternion().to_matrix()
def sw_rest(n): return (Rs @ SB[n].matrix_local.to_3x3()).normalized()
def tw_rest(n): return (Ro @ TB[n].matrix_local.to_3x3()).normalized()
CORR = {}
for t, s in MAP.items():
    T0 = tw_rest(t); S0 = sw_rest(s)
    if t in TORSO: T0p = T0
    else:
        dT = T0 @ V((0, 1, 0)); dS = S0 @ V((0, 1, 0))
        T0p = dT.rotation_difference(dS).to_matrix() @ T0
    CORR[t] = S0.inverted() @ T0p           # target_world = S(t) @ CORR

order = []
def walk(bn):
    order.append(bn)
    for c in bn.children: walk(c)
for bn in TB:
    if bn.parent is None: walk(bn)
Moi = Mo.inverted()

def pose_at(f):
    sc.frame_set(f)
    Sw = {s: (src.matrix_world @ src.pose.bones[s].matrix) for s in set(MAP.values())}
    P = {}
    for bn in order:
        if bn.parent is None: P[bn.name] = bn.matrix_local.copy()
        else: P[bn.name] = P[bn.parent.name] @ bn.parent.matrix_local.inverted() @ bn.matrix_local
        if bn.name in MAP:
            Rw = Sw[MAP[bn.name]].to_3x3().normalized() @ CORR[bn.name]
            Rp = (Ro.inverted() @ Rw).to_quaternion()
            loc = P[bn.name].to_translation()
            if bn.name == 'spine':
                loc = Moi @ Sw['Hips'].to_translation()
            P[bn.name] = Matrix.LocRotScale(loc, Rp, (1, 1, 1))
    for bn in order:
        pb = rig.pose.bones[bn.name]; pb.rotation_mode = 'QUATERNION'
        Lr = bn.matrix_local if bn.parent is None else bn.parent.matrix_local.inverted() @ bn.matrix_local
        Pp = Matrix.Identity(4) if bn.parent is None else P[bn.parent.name]
        pb.matrix_basis = Lr.inverted() @ Pp.inverted() @ P[bn.name]
    return P, Sw

# ---------- dense metric pass (meshes hidden so the depsgraph stays cheap)
for o in meshes: o.hide_viewport = True
rows = []
F0, F1 = 700, 1500
for f in range(F0, F1 + 1, 6):
    P, Sw = pose_at(f)
    bpy.context.view_layer.update()
    r = {'f': f}
    for s, S in (('L', 'Left'), ('R', 'Right')):
        ft = Mo @ rig.pose.bones[f'foot.{s}'].head; fs = src.matrix_world @ src.pose.bones[f'{S}Foot'].head
        ht = Mo @ rig.pose.bones[f'hand.{s}'].head; hs = src.matrix_world @ src.pose.bones[f'{S}Hand'].head
        e = rig.pose.bones[f'forearm.{s}']; u = rig.pose.bones[f'upper_arm.{s}']
        r[s] = dict(ft=list(ft), fs=list(fs), hand_err=(ht - hs).length,
                    knee=math.degrees((rig.pose.bones[f'thigh.{s}'].vector).angle(rig.pose.bones[f'shin.{s}'].vector)),
                    elbow=math.degrees(u.vector.angle(e.vector)),
                    elbow_s=math.degrees(src.pose.bones[f'{S}Arm'].vector.angle(src.pose.bones[f'{S}ForeArm'].vector)),
                    knee_s=math.degrees(src.pose.bones[f'{S}UpLeg'].vector.angle(src.pose.bones[f'{S}Leg'].vector)))
    rows.append(r)
def slide(key):
    out = {}
    for s in 'LR':
        tr = [(V(rows[i][s][key]), V(rows[i + 1][s][key]), V(rows[i][s]['fs']), V(rows[i + 1][s]['fs'])) for i in range(len(rows) - 1)]
        planted = [(a, b) for a, b, c, d in tr if (d - c).length < 0.004 and c.z < 0.15]
        out[s] = dict(planted_steps=len(planted), drift_cm=round(100 * sum(((b - a).to_2d()).length for a, b in planted), 1),
                      min_z_cm=round(100 * min(V(r[s][key]).z for r in rows), 1))
    return out
summ = dict(src_feet=slide('fs'), tgt_feet=slide('ft'),
            foot_err_cm={s: round(100 * max((V(r[s]['ft']) - V(r[s]['fs'])).length for r in rows), 1) for s in 'LR'},
            hand_err_cm={s: round(100 * max(r[s]['hand_err'] for r in rows), 1) for s in 'LR'},
            elbow_diff_deg={s: round(max(abs(r[s]['elbow'] - r[s]['elbow_s']) for r in rows), 1) for s in 'LR'},
            knee_diff_deg={s: round(max(abs(r[s]['knee'] - r[s]['knee_s']) for r in rows), 1) for s in 'LR'},
            knee_max_deg={s: round(max(r[s]['knee'] for r in rows), 1) for s in 'LR'})
log('METRICS', json.dumps(summ))
for o in meshes: o.hide_viewport = False

# ---------- set: floor, chair (HOLD prop corners), source stick figure, camera, light
sc.frame_set(1139); bpy.context.view_layer.update()
def mat(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Roughness'].default_value = rough
    return m
fw = src.matrix_world
hipsL = fw @ src.pose.bones['LeftUpLeg'].head; hipsR = fw @ src.pose.bones['RightUpLeg'].head
left = (hipsL - hipsR); left.z = 0; left.normalize()
fwd = left.cross(V((0, 0, 1))).normalized()        # character forward when seated
corners = [fw @ src.pose.bones[n].tail for n in src.pose.bones.keys() if n.startswith('Chair_') and 'corner' in n]
SIDE = None
def hull(name, pts, m, shift):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for p in pts: bm.verts.new(p + shift); bm.verts.new(V((p.x, p.y, 0.0)) + shift)   # seat plate down to the floor
    bmesh.ops.convex_hull(bm, input=bm.verts); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m); return o
cam_dir = (fwd * math.cos(math.radians(35)) + left * math.sin(math.radians(35))).normalized()
SIDE = cam_dir.cross(V((0, 0, 1))).normalized() * -1.15      # screen-right of the character
if len(corners) >= 4:
    hull('chair', corners, mat('chair', (0.45, 0.3, 0.18)), V()); hull('chair_src', corners, mat('chair2', (0.45, 0.3, 0.18)), SIDE)
log('chair corners', len(corners), 'seat top z', round(max(c.z for c in corners), 3) if corners else None)
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0)); bpy.context.object.data.materials.append(mat('floor', (0.5, 0.5, 0.52), 0.8))
stick_m = mat('stick', (0.15, 0.35, 0.85), 0.4); stick_l = mat('stickL', (0.85, 0.2, 0.2), 0.4)
BODY = [n for n in src.pose.bones.keys() if not n.startswith(('Chair', 'Z_UP')) and 'Estimated' not in n]

def stick(f):
    for o in [o for o in sc.objects if o.name.startswith('stick')]: bpy.data.objects.remove(o)
    me = bpy.data.meshes.new('stick'); bm = bmesh.new()
    for n in BODY:
        pb = src.pose.bones[n]; a = fw @ pb.head + SIDE; b_ = fw @ pb.tail + SIDE
        if (b_ - a).length < 0.01: continue
        mid = (a + b_) / 2; d = b_ - a
        q = V((0, 0, 1)).rotation_difference(d.normalized())
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.018, radius2=0.018, depth=d.length,
                                  matrix=Matrix.LocRotScale(mid, q, (1, 1, 1)))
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
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.6, 0.62, 0.66, 1)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('KW_SAMPLES', '24'))
sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 900, 900; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.film_transparent = False

for f in ONLY:
    pose_at(f); stick(f); bpy.context.view_layer.update()
    sc.render.filepath = os.path.abspath(os.path.join(OUT, f'f{f:04d}.png'))
    bpy.ops.render.render(write_still=True)
    log('frame', f, 't', round(f * 0.008342, 2))
