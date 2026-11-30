"""clothfit test harness (local, no kit, no render): one cast member + one outfit -> CSV rows for methods A / D-rest / D-pose.

blender -b -P cf_run.py -- CHAR OUTFIT CSV [SAVE_DIR]
  CHAR   Ben | Maya | Howard          OUTFIT  'cast' (the cast's own clothes, v1.3 drape) or an HG outfit .blend path
Poses come from /tmp/cf/poses.json (HG rig bone matrices recorded in the kit with real_body: stand, sit, raise).
Frames: 1 rest, 2 stand, 3 sit, 4 raise.
"""
import sys, os, json, time, csv, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import bpy, addon_utils
from mathutils import Matrix, Vector
import snugfit_kw as SF

a = sys.argv[sys.argv.index('--') + 1:]
CHAR, OUTFIT, CSV = a[0], a[1], a[2]; SAVE = a[3] if len(a) > 3 else None
SLOT = {'Ben': 'm_young_caucasian', 'Maya': 'f_young_hispanic', 'Howard': 'm_old_caucasian'}[CHAR]
LIB = os.environ.get('KW_HG_LIB', '/tmp/kw-assets/humgen/cast')
POSES = json.load(open(os.environ.get('CF_POSES', '/tmp/cf/poses.json')))
FR = {1: 'rest', 2: 'stand', 3: 'sit', 4: 'raise'}
log = lambda *x: print('CF', *x, flush=True)

sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
with bpy.data.libraries.load(os.path.join(LIB, SLOT + '.blend'), link=False) as (s, d): d.objects = list(s.objects)
objs = [o for o in d.objects if o]
for o in objs: sc.collection.objects.link(o)
rig = next(o for o in objs if o.type == 'ARMATURE'); body = next(o for o in objs if o.type == 'MESH' and o.name.startswith('HG_Body'))
oname = 'cast' if OUTFIT == 'cast' else os.path.splitext(os.path.basename(OUTFIT))[0]
t_dress = time.time()
if OUTFIT == 'cast':
    import heads_hg as H
    H._drape(objs, SLOT)
else:
    addon_utils.enable('HumGen3D', default_set=True)
    bpy.context.preferences.addons['HumGen3D'].preferences.filepath_ = '/tmp/hg/content/'
    from HumGen3D import Human
    h = Human.from_existing(rig)
    rel = os.path.relpath(OUTFIT, '/tmp/hg/content')
    h.clothing.outfit.set(rel, context=bpy.context)
    import heads_hg as H
t_dress = time.time() - t_dress
meshes = [o for o in rig.children if o.type == 'MESH'] + [o for o in sc.objects if o.type == 'MESH' and o.parent is None and o.find_armature() is rig]
meshes = list(dict.fromkeys(meshes))
garments = [o for o in meshes if 'cloth' in o.keys()]
log('garments', [(g.name, len(g.data.vertices)) for g in garments], 'dress s', round(t_dress, 1))


class _P: name = CHAR
class _G: pass
G = _G(); G.body = body; G.meshes = meshes
t_kit = time.time()
try: H._fit(_P, G); H._hide_under(_P, G)          # what the kit does today at graft time (kw_fit sleeves, kw_hide masks)
except Exception as e: log('kit fit failed', repr(e), traceback.format_exc()[-400:].replace('\n', ' | '))
t_kit = time.time() - t_kit

# ---- poses: frame 1 rest, 2-4 recorded kit poses (constant keys)
def depth(b):
    k = 0
    while b.parent: b = b.parent; k += 1
    return k
pbs = sorted(rig.pose.bones, key=lambda pb: depth(pb.bone))
for pb in rig.pose.bones:
    for c in pb.constraints: c.mute = True
for f, nm in FR.items():
    sc.frame_set(f)
    rec = POSES.get(f'{CHAR}_{nm}')
    if rec: rig.matrix_world = Matrix(rec['rig_world'])
    lv = None
    for pb in pbs:
        if rec is None: pb.matrix_basis = Matrix.Identity(4)
        else:
            m = rec['bones'].get(pb.name)
            if m is None: continue
            dp = depth(pb.bone)
            if dp != lv: SF.upd(); lv = dp
            pb.matrix = Matrix(m)
    SF.upd()
    for pb in rig.pose.bones:
        pb.keyframe_insert('location', frame=f); pb.keyframe_insert('scale', frame=f)
        pb.keyframe_insert('rotation_quaternion' if pb.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f)
    rig.keyframe_insert('location', frame=f); rig.keyframe_insert('rotation_euler', frame=f); rig.keyframe_insert('scale', frame=f)
for fc in rig.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
sc.frame_set(1)

CVS = {}
vis = SF.visible_mask(body)                       # what today's kit shows (A)
t_h = time.time(); hidD = SF.hide_covered(body, garments); t_h = time.time() - t_h
visD = vis & ~hidD                                # what D shows: also skin buried > HEM under a garment
FIX = os.environ.get('CF_FIX') == '1'
if FIX:
    t_o = time.time(); occ = SF.hide_occluded(body, garments, [1, 2, 3, 4], already=hidD | ~vis)
    log('hide_occluded', int(occ.sum()), 'more body verts under cloth from every side, s', round(time.time() - t_o, 1))
    hidD = hidD | occ; visD = vis & ~hidD
    vg = body.vertex_groups['kw_snug_hide']; vg.add([int(i) for i in np.where(hidD)[0]], 1.0, 'REPLACE')
log('hide_covered', int(hidD.sum()), 'body verts, of them visible before', int((vis & hidD).sum()), 's', round(t_h, 1))
rows = []
def row(g, meth, f, r, extra=None):
    d = dict(char=CHAR, outfit=oname, garment=g.name, method=meth, pose=FR[f], inside=r['inside'], inside_1mm=r['inside1'], worst_mm=r['worst_mm'],
             inside_vis=r['inside_vis'], worst_vis_mm=r['worst_vis_mm'], inside_vis_free=r.get('inside_vis_free', 0), worst_vis_free_mm=r.get('worst_vis_free_mm', 0.0), body_out_vis_free=r.get('poke_vis_free', 0), body_out_vis_free_mm=r.get('poke_vis_free_mm', 0.0), contact_verts=r.get('contact_verts', 0), body_out=r['poke'], body_out_mm=r['poke_mm'], body_out_visible=r['poke_vis'], body_out_visible_mm=r['poke_vis_mm'])
    d.update(extra or {}); rows.append(d)
    if 'worst_at' in r and r['worst_mm'] > 1:
        bco_ = SF.evaluated(body)[0]; bi = int(np.argmin(np.linalg.norm(bco_ - r['worst_at'], axis=1)))
        gw = max([x for x in body.data.vertices[bi].groups if not body.vertex_groups[x.group].name.startswith(('mask', 'kw_'))], key=lambda x: x.weight, default=None)
        d['where'] = body.vertex_groups[gw.group].name if gw else '?'

for g in garments:
    try:
        sc.frame_set(1)
        for k in (g.data.shape_keys.key_blocks if g.data.shape_keys else []):
            if k.name.startswith('KW_Snug'): g.shape_key_remove(k)
        rig.data.pose_position = 'REST'
        bco, bP = SF.evaluated(body); cco, cP = SF.evaluated(g); E = SF.edges(g)
        fl = SF.winding(cco, cP, SF.bvh(bco, bP)); cov = SF.covered(bco, bP, cco, cP, fl)
        rig.data.pose_position = 'POSE'
        log(g.name, 'solidify', [(round(m.thickness, 4), m.offset) for m in g.modifiers if m.type == 'SOLIDIFY'])
        CVS[g.name] = (cov, fl)
        log(g.name, 'flip', fl, 'covered body verts', len(cov), 'visible of those', int(vis[cov].sum()))
        A = {}; posA = {}
        for f in FR:
            sc.frame_set(f); A[f] = SF.measure(body, g, cov, fl, vis); posA[f] = SF.evaluated(g)[0]; row(g, 'A', f, A[f])
        if FIX:
            tc = SF.trim_cuffs(g, rig); log(g.name, 'cuffs trimmed cm', tc)
        curv0 = SF.curvature(cco, E)
        st = SF.snug(body, g, cov=cov)
        rig.data.pose_position = 'REST'; c1, _ = SF.evaluated(g); rig.data.pose_position = 'POSE'
        curv1 = SF.curvature(c1, E)
        s_r, _, _ = SF.signed(cco, SF.bvh(bco, bP)); free = ~np.isnan(s_r) & (s_r > SF.GAP) | np.isnan(s_r)
        dfree = 1000 * float(np.linalg.norm(c1 - cco, axis=1)[free].mean())
        for f in FR:
            sc.frame_set(f); r = SF.measure(body, g, cov, fl, visD)
            row(g, 'D_rest', f, r, dict(seconds=st['s'], disp_free_mm=round(dfree, 2), curv_change_pct=round(100 * (curv1 / curv0 - 1), 1)))
        pp = SF.pose_pass(body, g, [2, 3, 4], cov, fl, visible=visD)
        for f in FR:
            sc.frame_set(f); r = SF.measure(body, g, cov, fl, visD); cf = SF.evaluated(g)[0]
            sA = A[f]; mk = np.ones(len(cf), bool)
            row(g, 'D_pose', f, r, dict(seconds=st['s'] + (pp.get(f, {}).get('s', 0)), disp_mm=round(1000 * float(np.linalg.norm(cf - posA[f], axis=1).mean()), 2)))
        cc = SF.clip_check(body, g, 1, 4, cov, fl, visible=visD)
        log(g.name, 'clip_check', {k: v for k, v in cc.items() if k != 'per_frame'})
        if SAVE:
            os.makedirs(SAVE, exist_ok=True); kb = g.data.shape_keys.key_blocks; n = len(g.data.vertices)
            b0 = np.empty(3 * n); kb[0].data.foreach_get('co', b0); k1 = np.empty(3 * n); kb['KW_Snug'].data.foreach_get('co', k1)
            np.save(os.path.join(SAVE, f'{SLOT}__{oname}__{g.name.split(".")[0]}.npy'), (k1 - b0).reshape(-1, 3).astype(np.float32))
    except Exception as e:
        log('FAILED', g.name, repr(e), traceback.format_exc()[-600:].replace('\n', ' | '))
        rows.append(dict(char=CHAR, outfit=oname, garment=g.name, method='FAILED', pose=repr(e)[:80]))

if SAVE:   # ready-to-wear: the fitted garments (kit fit + KW_Snug rest key, pose keys stripped) + which body masks to switch on
    for g in garments:
        kb = g.data.shape_keys.key_blocks if g.data.shape_keys else []
        for k in [k for k in kb if k.name.startswith('KW_Snug_f')]: g.shape_key_remove(k)
        if g.data.shape_keys and g.data.shape_keys.animation_data: g.data.shape_keys.animation_data_clear()
    bpy.data.libraries.write(os.path.join(SAVE, f'{SLOT}__{oname}.blend'), set(garments), compress=True)
    json.dump(dict(slot=SLOT, outfit=oname, garments=[g.name for g in garments],
                   body_masks=[m.vertex_group for m in body.modifiers if m.type == 'MASK' and m.show_render],
                   kw_snug_hide=[int(i) for i in np.where(hidD)[0]],
                   fix=dict(gap=SF.GAP, iso=SF.ISO, pull=SF.PULL, hem_keep=SF.HEM_KEEP, occluded=FIX, cuffs=FIX)),
              open(os.path.join(SAVE, f'{SLOT}__{oname}.json'), 'w'))
new = not os.path.isfile(CSV)
keys = ['char', 'outfit', 'garment', 'method', 'pose', 'inside', 'inside_1mm', 'worst_mm', 'inside_vis', 'worst_vis_mm', 'inside_vis_free', 'worst_vis_free_mm', 'body_out_vis_free', 'body_out_vis_free_mm', 'contact_verts', 'body_out', 'body_out_mm', 'body_out_visible',
        'body_out_visible_mm', 'seconds', 'disp_free_mm', 'curv_change_pct', 'disp_mm', 'where']
with open(CSV, 'a', newline='') as fh:
    w = csv.DictWriter(fh, keys, extrasaction='ignore')
    if new: w.writeheader()
    for r in rows: w.writerow(r)
if os.environ.get('CF_SHOT'):
    f = int(os.environ['CF_SHOT']); sc.frame_set(f); g = [x for x in garments if os.environ.get('CF_SHOTG', 'SHIRT') in x.name.upper()][0]
    for ff in (1, 2, 2, 3, 2):
        sc.frame_set(ff); r = SF.measure(body, g, CVS[g.name][0], CVS[g.name][1], visD); print('CF remeasure', ff, r['inside_vis'], r['worst_vis_mm'], r['poke_vis'], r['poke_vis_mm'])
    for k in g.data.shape_keys.key_blocks: print('CF key', k.name, round(k.value, 2)) if k.name.startswith('KW') else None
    pts = r.get('poke_vis_at', np.zeros((0, 3)))
    gm = bpy.data.materials.new('blue'); gm.diffuse_color = (0.2, 0.4, 1, 1)
    for x in garments: x.data.materials.clear(); x.data.materials.append(gm)
    print('CF shot pts', len(pts), np.round(pts[:5], 3).tolist(), np.round(r.get('poke_vis_e', [])[:5], 3).tolist())
    mat = bpy.data.materials.new('red'); mat.diffuse_color = (1, 0, 0, 1)
    for p_ in pts:
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.003, location=tuple(p_)); bpy.context.object.data.materials.append(mat)
    c = pts.mean(0) if len(pts) else np.array(SF.evaluated(g)[0]).mean(0)
    for ob in list(sc.objects):
        if ob.type == 'CAMERA' or ob.type == 'LIGHT': pass
    cam = bpy.data.objects.new('cfcam', bpy.data.cameras.new('cfcam')); sc.collection.objects.link(cam); sc.camera = cam
    for i, dv in enumerate([(0, -0.7, 0.1), (0.7, 0, 0.1), (-0.7, 0, 0.1)]):
        cam.location = tuple(c + np.array(dv)); d = Vector(tuple(c)) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'MATERIAL'; sc.display.shading.show_xray = os.environ.get('CF_XRAY') == '1'; sc.display.shading.xray_alpha = 0.6; sc.render.resolution_x = 360; sc.render.resolution_y = 360
        sc.render.filepath = os.environ.get('CF_SHOTP', '/tmp/cf/shot') + f'_{i}.png'; bpy.ops.render.render(write_still=True)
if os.environ.get('CF_BLEND'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['CF_BLEND'], compress=True)
log('done', len(rows), 'rows')
