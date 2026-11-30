"""clothfit sheet stills (test/clothfit): before/after close-ups of method D (snugfit_kw.py, our own code).
Each still index in ONLY is one panel of PANELS: (character, ready outfit, pose, 'A' today's fit | 'D' method D).
Garments come ready-fitted from the private kw-assets branch (humgen/ready/<slot>__<outfit>.blend + .json);
nothing from Human Generator lives in this repo. Run by render_kw.yml stills mode:  ONLY=0,1 blender -b -P ep_clothfit.py -- frames 0 1
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Matrix, Vector
import snugfit_kw as SF
import heads_hg as H

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('KW_HG_LIB', '/tmp/kw-assets/humgen/cast')
READY = os.environ.get('KW_HG_READY', os.path.join(os.path.dirname(LIB), 'ready'))
POSES = json.load(open(os.path.join(HERE, 'clothfit_poses.json')))
SLOT = {'Ben': 'm_young_caucasian', 'Maya': 'f_young_hispanic', 'Howard': 'm_old_caucasian'}
FR = {'rest': 1, 'stand': 2, 'sit': 3, 'raise': 4}
PANELS = json.load(open(os.path.join(HERE, 'clothfit_panels.json')))   # [[char, outfit, pose, method, focus_garment_substring], ...]
OUT = 'frames'
PX = int(os.environ.get('CF_PX', '560')); SAMPLES = int(os.environ.get('SAMPLES', '16') or 16)
log = lambda *x: print('CF', *x, flush=True)
COL = [(0.16, 0.32, 0.62, 1), (0.55, 0.22, 0.18, 1), (0.25, 0.45, 0.28, 1), (0.6, 0.55, 0.3, 1)]   # plain cloth colours (pack textures not shipped)


def depth(b):
    k = 0
    while b.parent: b = b.parent; k += 1
    return k


def build(char, outfit, pose):
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    slot = SLOT[char]
    with bpy.data.libraries.load(os.path.join(LIB, slot + '.blend'), link=False) as (s, d): d.objects = list(s.objects)
    objs = [o for o in d.objects if o]
    for o in objs: sc.collection.objects.link(o)
    rig = next(o for o in objs if o.type == 'ARMATURE'); body = next(o for o in objs if o.type == 'MESH' and o.name.startswith('HG_Body'))
    castmats = {m.name: m for o in objs if o.type == 'MESH' and 'cloth' in o.keys() for m in o.data.materials if m}
    for o in [o for o in objs if o.type == 'MESH' and 'cloth' in o.keys()]: bpy.data.objects.remove(o)   # cast clothes off
    meta = json.load(open(os.path.join(READY, f'{slot}__{outfit}.json')))
    with bpy.data.libraries.load(os.path.join(READY, f'{slot}__{outfit}.blend'), link=False) as (s, d): d.objects = [n for n in s.objects if n in meta['garments']]
    garments = [o for o in d.objects if o]
    for g in garments:
        sc.collection.objects.link(g); g.parent = rig; g.matrix_parent_inverse = Matrix.Identity(4)
        for m in g.modifiers:
            if m.type == 'ARMATURE': m.object = rig
        for i, mn in enumerate(meta.get('materials', {}).get(g.name, [])):   # the cast's own materials where it has them
            if mn in castmats and i < len(g.data.materials): g.data.materials[i] = castmats[mn]
    for o in list(bpy.data.objects):        # the rig copy the garment blend dragged along
        if o.type == 'ARMATURE' and o is not rig and o.users_collection == (): bpy.data.objects.remove(o)
    for m in body.modifiers:                # the outfit's own body masks (as the pack set them)
        if m.type == 'MASK' and (m.vertex_group or '').startswith('mask_'): m.show_render = m.show_viewport = m.vertex_group in meta['body_masks']
    for vg in meta['body_masks']:
        if vg.startswith('mask_') and not any(m.type == 'MASK' and m.vertex_group == vg for m in body.modifiers) and body.vertex_groups.get(vg):
            m = body.modifiers.new(vg, 'MASK'); m.vertex_group = vg; m.invert_vertex_group = True
    meshes = [o for o in rig.children if o.type == 'MESH']
    class _P: name = char
    class _G: pass
    G = _G(); G.body = body; G.meshes = meshes
    try: H._hide_under(_P, G)
    except Exception as e: log('hide_under failed', repr(e))
    # pose: frame 1 rest, recorded kit pose on its frame (constant)
    pbs = sorted(rig.pose.bones, key=lambda pb: depth(pb.bone))
    for pb in rig.pose.bones:
        for c in pb.constraints: c.mute = True
    for nm, f in FR.items():
        sc.frame_set(f); rec = POSES.get(f'{char}_{nm}')
        if rec: rig.matrix_world = Matrix(rec['rig_world'])
        lv = None
        for pb in pbs:
            if rec is None: pb.matrix_basis = Matrix.Identity(4); continue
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
    return sc, rig, body, garments, meta


def render(idx):
    char, outfit, pose, meth, focus = PANELS[idx]
    t0 = time.time(); sc, rig, body, garments, meta = build(char, outfit, pose); f = FR[pose]
    vis = SF.visible_mask(body)
    hid = np.zeros(len(body.data.vertices), bool); hid[meta.get('kw_snug_hide', [])] = True
    for g in garments:
        k = g.data.shape_keys.key_blocks.get('KW_Snug') if g.data.shape_keys else None
        if k: k.value = 0.0
    fg = next((g for g in garments if focus.upper() in g.name.upper()), garments[0])
    # aim: the worst visible spot of TODAY's fit (A) for the focus garment in this pose -> same camera for the A and D panel
    CV = {}
    for g in garments:
        rig.data.pose_position = 'REST'; bco, bP = SF.evaluated(body); cco, cP = SF.evaluated(g)
        fl = SF.winding(cco, cP, SF.bvh(bco, bP)); CV[g.name] = (SF.covered(bco, bP, cco, cP, fl), fl); rig.data.pose_position = 'POSE'
    sc.frame_set(f); r = SF.measure(body, fg, CV[fg.name][0], CV[fg.name][1], vis)
    if r.get('poke_vis_at') is not None and len(r['poke_vis_at']) and r['poke_vis_mm'] >= r['worst_vis_mm']: aim = r['poke_vis_at'][int(np.argmax(r['poke_vis_e']))]
    elif r.get('worst_vis_at') is not None: aim = r['worst_vis_at']
    else: aim = SF.evaluated(fg)[0].mean(0)
    aim = np.round(np.array(aim, float), 3)
    log('A here', {k: v for k, v in r.items() if not hasattr(v, 'shape')}, 'aim', np.round(aim, 3).tolist())
    if meth == 'D':
        for g in garments:
            k = g.data.shape_keys.key_blocks.get('KW_Snug') if g.data.shape_keys else None
            if k: k.value = 1.0
        vg = body.vertex_groups.get('kw_snug_hide') or body.vertex_groups.new(name='kw_snug_hide')
        vg.add([int(i) for i in np.where(hid)[0]], 1.0, 'REPLACE')
        m = body.modifiers.new('kw_snug_hide', 'MASK'); m.vertex_group = 'kw_snug_hide'; m.invert_vertex_group = True
        visD = vis & ~hid
        for g in garments:
            if f != 1: SF.pose_pass(body, g, [f], CV[g.name][0], CV[g.name][1], visible=visD)
        sc.frame_set(f); r = SF.measure(body, fg, CV[fg.name][0], CV[fg.name][1], visD)
        log('D here', {k: v for k, v in r.items() if not hasattr(v, 'shape')})
    sc.frame_set(f)
    for i, g in enumerate(garments):
        if outfit == 'cast' and any(g.data.materials): continue
        mat = bpy.data.materials.new(f'cf{i}'); mat.use_nodes = True
        mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = COL[i % len(COL)]
        mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8
        g.data.materials.clear(); g.data.materials.append(mat)
    bc = SF.evaluated(body)[0]; band = bc[np.abs(bc[:, 2] - aim[2]) < 0.05]; ctr = band.mean(0) if len(band) else bc.mean(0)
    fwd = np.array(rig.matrix_world.to_3x3() @ Vector((0, -1, 0))); fwd[2] = 0; fwd /= np.linalg.norm(fwd)
    dv = aim - ctr; dv[2] = 0
    dv = dv / np.linalg.norm(dv) if np.linalg.norm(dv) > 0.03 else fwd
    if np.dot(dv, fwd) < -0.2: dv = dv + fwd                          # spot on the back: look from the side instead
    dv = 0.75 * dv / np.linalg.norm(dv) + 0.45 * fwd; dv = dv / np.linalg.norm(dv)
    cam = bpy.data.objects.new('cfcam', bpy.data.cameras.new('cfcam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 50; cam.location = tuple(aim + dv * 0.55 + np.array([0, 0, 0.05]))
    cam.rotation_euler = (Vector(tuple(aim)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    L = bpy.data.objects.new('cfkey', bpy.data.lights.new('cfkey', 'AREA')); sc.collection.objects.link(L)
    L.data.energy = 60; L.data.size = 1.0; L.location = cam.location + Vector((0.4, 0, 0.5)); L.rotation_euler = (Vector(tuple(aim)) - L.location).to_track_quat('-Z', 'Y').to_euler()
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.5, 0.52, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    if os.environ.get('CF_WB'): sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'MATERIAL'
    sc.render.resolution_x = sc.render.resolution_y = PX; sc.render.resolution_percentage = 100
    os.makedirs(OUT, exist_ok=True); sc.render.filepath = os.path.join(OUT, f'{idx:04d}.png'); bpy.ops.render.render(write_still=True)
    log('panel', idx, char, outfit, pose, meth, 's', round(time.time() - t0, 1))


if __name__ == '__main__':
    only = [int(x) for x in os.environ.get('ONLY', '').split(',') if x.strip()]
    for i in only:
        if i < len(PANELS): render(i)
