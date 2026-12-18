# Body check Part A + HG pose references (18 Dec 2026, measure only, fixes nothing, free sandbox run).
#   blender -b -P hg_bodycheck.py      env: HG_CONTENT, BC_SLOT (our cast slot .blend), BC_PRESET (HG preset json),
#        BC_AGE (age the slot was built at, optional), BC_OUT (json), BC_IMG (folder for front/side renders), BC_RENDER=0 to skip
# 1 our slot as saved: rest bones, proportions, skin (rest), eyes/teeth vs head bone, clothes fit, its IA pose posture
# 2 the untouched HG preset (Human.from_preset, HG's own default), same IA pose: the same numbers
# 3 the same preset dressed by HG with OUR outfit + footwear (clothes-fit reference); the HG pose library poses that
#   match our shots (stand = Base IA Pose, sit = HG_sitting_straight, hand on object = HG_standing_talking_on_phone)
import bpy, addon_utils, os, sys, json
import numpy as np
from mathutils import Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodycheck_lib as BL
C = os.environ['HG_CONTENT'].rstrip('/') + '/'; OUT = os.environ['BC_OUT']; IMG = os.environ.get('BC_IMG', ''); RENDER = os.environ.get('BC_RENDER', '1') == '1'
IA = 'poses/DPL Base Retargeting/Base IA Pose.blend'
HGPOSE = dict(stand=IA, sit_desk='poses/Sitting/HG_sitting_straight.blend', hand_cup='poses/Socializing/HG_standing_talking_on_phone.blend')
R = dict(slot=os.path.basename(os.environ['BC_SLOT']), preset=os.environ['BC_PRESET'])
log = lambda *a: print('BC', *a, flush=True)


def hg_on():
    addon_utils.enable('HumGen3D', default_set=True); bpy.context.preferences.addons['HumGen3D'].preferences.filepath_ = C


def human_objs(rig): return [o for o in bpy.data.objects if o.type == 'MESH' and (o.parent == rig or any(m.type == 'ARMATURE' and m.object == rig for m in o.modifiers))]


def cam_setup(rig, meshes):
    S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = int(os.environ.get('BC_SPP', '12'))
    S.cycles.use_denoising = True; S.render.resolution_x, S.render.resolution_y = 540, 960; S.render.resolution_percentage = 100
    S.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in S.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
    S.cycles.max_bounces = 4
    w = S.world or bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.8, 0.8, 0.82, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
    if 'bc_key' not in bpy.data.objects:
        L = bpy.data.lights.new('bc_key', 'AREA'); L.energy = 400; L.size = 2; o = bpy.data.objects.new('bc_key', L); S.collection.objects.link(o); o.location = (1.5, -3, 3); o.rotation_euler = (0.9, 0, 0.45)
    cam = bpy.data.objects.get('bc_cam')
    if cam is None:
        cd = bpy.data.cameras.new('bc_cam'); cd.type = 'ORTHO'; cam = bpy.data.objects.new('bc_cam', cd); S.collection.objects.link(cam)
    S.camera = cam; return cam


def render_views(tag, rig, meshes, marks):
    """front + side orthographic renders, same framing for ours and HG; returns 2D positions of the marked points"""
    if not (RENDER and IMG): return {}
    os.makedirs(IMG, exist_ok=True); cam = cam_setup(rig, meshes); S = bpy.context.scene
    from bpy_extras.object_utils import world_to_camera_view
    H = float(os.environ.get('BC_FRAME_H', '2.0')); cam.data.ortho_scale = H * 1.0; zc = H / 2 - 0.03
    out = {}
    for view, loc, rot in (('front', (0, -6, zc), (1.5708, 0, 0)), ('side', (6, 0, zc), (1.5708, 0, 1.5708))):
        cam.location = loc; cam.rotation_euler = rot; bpy.context.view_layer.update()
        S.render.filepath = os.path.join(IMG, f'{tag}_{view}.png'); bpy.ops.render.render(write_still=True)
        out[view] = {k: [round(c, 4) for c in world_to_camera_view(S, cam, V(p))[:2]] for k, p in marks.items()}
    return out


def mark_points(rig):
    J = BL.joints(rig); M = {k: [float(x) for x in v] for k, v in J.items()}
    for b in ('head', 'eyeball.L', 'eyeball.R'):
        if b in rig.pose.bones: M['b_' + b] = list(BL.hw(rig, b))
    for s in 'LR': M[f'hand_{s}'] = list(BL.tw(rig, f'f_middle.01.{s}'))
    return M


def measure(tag, rig, render=True, fit=True):
    meshes = human_objs(rig); res = BL.rest_build(rig, meshes); skin = res.pop('skin_rest')
    res['ia'] = BL.measure_scene(rig, meshes, pose='IA', floor=0.0, fit=fit)
    res['hg_props'] = {k: str(v) for k, v in rig.items() if k.startswith('ACTIVE_')}
    B = BL.body_obj(meshes); sk = B.data.shape_keys
    res['shape_keys'] = {k.name: round(k.value, 4) for k in sk.key_blocks} if sk else {}
    res['marks'] = mark_points(rig)
    if render: res['img2d'] = render_views(tag, rig, meshes, res['marks'])
    return res, skin, B


def hg_values(h):
    v = {}
    for part in ('body', 'face'):
        try:
            for k in getattr(h, part).keys: v[f'{part}:{k.name}'] = round(float(k.value), 4)
        except Exception as e: v[f'{part}:error'] = repr(e)[:120]
    for k, f in (('age', lambda: h.age.value), ('height_cm', lambda: h.height.centimeters)):
        try: v[k] = round(float(f()), 3)
        except Exception as e: v[k] = repr(e)[:80]
    return v


# ---------- 1 ours
bpy.ops.wm.open_mainfile(filepath=os.environ['BC_SLOT']); hg_on()
from HumGen3D import Human
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and 'HG' in o.keys())
R['ours'], skin_o, B = measure('ours', rig)
try: R['ours']['hg_values'] = hg_values(Human.from_existing(rig))
except Exception as e: R['ours']['hg_values'] = {'error': repr(e)[:200]}
outfit = rig.get('ACTIVE_OutfitSettings'); shoes = rig.get('ACTIVE_FootwearSettings')
wb = BL.vg_weights(B, [g.name for g in B.vertex_groups if g.name not in ('Hair_Eyebrows',) and not g.name.startswith(('mask', 'lip', 'mouth', 'hair'))])
groups = {}
for reg, names in dict(head=('head', 'Head', 'neck'), torso=BL.TORSO + ('shoulder.L', 'shoulder.R'), arms=('upper_arm.L', 'upper_arm.R', 'forearm.L', 'forearm.R'),
                       hands=tuple(f'{p}.{s}' for s in 'LR' for p in ('hand', 'palm.01', 'palm.02', 'palm.03', 'palm.04') + tuple(f'f_{f}.0{j}' for f in BL.FINGERS for j in (1, 2, 3)) + tuple(f'thumb.0{j}' for j in (1, 2, 3))),
                       legs=('thigh.L', 'thigh.R', 'shin.L', 'shin.R'), feet=('foot.L', 'foot.R', 'toe.L', 'toe.R', 'heel.L', 'heel.R')).items():
    groups[reg] = BL.vg_weights(B, names) > 0.5
json.dump(R, open(OUT, 'w'), indent=1, default=str); log('ours done')

# ---------- 2 untouched preset (HG default), same IA pose as our cast build
bpy.ops.wm.read_factory_settings(use_empty=True); hg_on()
from HumGen3D import Human
h = Human.from_preset(R['preset'], context=bpy.context)
if os.environ.get('BC_AGE'):
    try: h.age.set(int(os.environ['BC_AGE'])); R['hg_age_set'] = int(os.environ['BC_AGE'])
    except Exception as e: R['hg_age_err'] = repr(e)
try: h.pose.set(IA)
except Exception as e: R['hg_pose_err'] = repr(e)
rig = h.objects.rig if hasattr(h, 'objects') else h.rig_obj
R['hg'], skin_h, Bh = measure('hg', rig)
R['hg']['hg_values'] = hg_values(h)
# skin geometry difference per region, rest pose, masks off (same topology: HG base mesh)
if skin_h.shape == skin_o.shape:
    d = np.linalg.norm(skin_o - skin_h, axis=1) * 1000
    R['skin_diff_mm'] = {reg: dict(mean=round(float(d[m].mean()), 2), max=round(float(d[m].max()), 2), p95=round(float(np.percentile(d[m], 95)), 2)) for reg, m in groups.items() if m.any()}
    R['skin_diff_mm']['all'] = dict(mean=round(float(d.mean()), 2), max=round(float(d.max()), 2), p95=round(float(np.percentile(d, 95)), 2))
else: R['skin_diff_mm'] = dict(error=f'vertex counts differ {skin_o.shape} {skin_h.shape}')
json.dump(R, open(OUT, 'w'), indent=1, default=str); log('hg done')

# ---------- 3 HG dressed in OUR outfit + shoes (clothes-fit reference) and HG's own matching poses
R['hg_same_outfit'] = {}
try:
    if outfit and os.path.isfile(C + outfit): h.clothing.outfit.set(outfit, context=bpy.context)
    else: R['hg_same_outfit']['outfit_missing'] = outfit
    if shoes and os.path.isfile(C + shoes): h.clothing.footwear.set(shoes, context=bpy.context)
    else: R['hg_same_outfit']['footwear_missing'] = shoes
    bpy.context.view_layer.update(); ms = human_objs(rig)
    R['hg_same_outfit']['ia_clothes'] = BL.clothes_fit(ms)
    old = rig.data.pose_position; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    R['hg_same_outfit']['rest_clothes'] = BL.clothes_fit(ms); rig.data.pose_position = old
except Exception as e:
    import traceback; R['hg_same_outfit']['error'] = traceback.format_exc()[-500:]
R['hg_poses'] = {}
for k, pth in HGPOSE.items():
    try:
        h.pose.set(pth); bpy.context.view_layer.update()
        R['hg_poses'][k] = BL.measure_scene(rig, human_objs(rig), pose=pth, floor=None, fit=True)
        R['hg_poses'][k]['joints_min_z_cm'] = round(100 * min(BL.hw(rig, b).z for b in ('foot.L', 'foot.R', 'toe.L', 'toe.R')), 1)
    except Exception as e:
        import traceback; R['hg_poses'][k] = dict(error=traceback.format_exc()[-400:])
json.dump(R, open(OUT, 'w'), indent=1, default=str); log('ALL DONE', OUT)
