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
os.environ['KW_SNUG'] = '1'                          # this episode exists to show method D: switch on here only
import wardrobe_hg as WH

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


def depth(b):
    k = 0
    while b.parent: b = b.parent; k += 1
    return k


def build(char, outfit, pose):
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    WH.WORN.clear()
    slot = SLOT[char]
    with bpy.data.libraries.load(os.path.join(LIB, slot + '.blend'), link=False) as (s, d): d.objects = list(s.objects)
    objs = [o for o in d.objects if o]
    for o in objs: sc.collection.objects.link(o)
    rig = next(o for o in objs if o.type == 'ARMATURE'); body = next(o for o in objs if o.type == 'MESH' and o.name.startswith('HG_Body'))
    class _P: pass
    class _G: pass
    p = _P(); p.name = char; p.parts = []
    G = _G(); G.rig = rig; G.body = body; G.meshes = [o for o in objs if o.type == 'MESH']; G.slot = slot
    gs = WH.wear(p, outfit, G=G, slot=slot)          # the kit's own loader (wardrobe_hg.py), as KW_SNUG=1 runs it
    p.hg = G; meta = json.load(open(os.path.join(WH.READY, f'{slot}__{outfit}.json')))
    garments = list(gs)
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
    return sc, rig, body, garments, meta, p


def _state(body, garments, on):
    for g in garments:
        kb = g.data.shape_keys.key_blocks if g.data.shape_keys else {}
        for kn in ('KW_Snug', 'KW_Cuff', 'KW_Layer'):
            if kn in kb: kb[kn].value = 1.0 if on else 0.0
        if 'KW_Snug_held' in kb and not on: kb['KW_Snug_held'].value = 0.0
    m = body.modifiers.get('kw_snug_hide')
    if m: m.show_render = m.show_viewport = on
    SF.upd()


def render(idx):
    P = PANELS[idx]; char, outfit, pose, meth, focus = P[:5]; dist = P[5] if len(P) > 5 else 0.55
    t0 = time.time(); sc, rig, body, garments, meta, p = build(char, outfit, pose); f = FR[pose]
    W = p.hg.snug; _state(body, garments, False); vis = SF.visible_mask(body)
    fg = next((g for g in garments if focus.upper() in g.name.upper()), garments[0])
    # aim: the worst visible spot of TODAY's fit (A) for the focus garment in this pose -> same camera for the A and D panel
    CV = W['cov']
    sc.frame_set(f); r = SF.measure(body, fg, CV[fg.name][0], CV[fg.name][1], vis)
    if dist > 0.8: aim = SF.evaluated(fg)[0].mean(0)
    elif r.get('poke_vis_at') is not None and len(r['poke_vis_at']) and r['poke_vis_mm'] >= r['worst_vis_mm']: aim = r['poke_vis_at'][int(np.argmax(r['poke_vis_e']))]
    elif r.get('worst_vis_at') is not None: aim = r['worst_vis_at']
    else: aim = SF.evaluated(fg)[0].mean(0)
    aim = np.round(np.array(aim, float), 3)
    log('A here', {k: v for k, v in r.items() if not hasattr(v, 'shape')}, 'aim', np.round(aim, 3).tolist())
    if meth == 'D':
        _state(body, garments, True); WH.WORN[-1]['last'] = None
        WH.frame()                                    # held pose -> corrective key (the kit's per-frame hook)
        r = SF.measure(body, fg, CV[fg.name][0], CV[fg.name][1], W['visible'])
        log('D here', {k: v for k, v in r.items() if not hasattr(v, 'shape')})
        WH.clip_check(p, None, f, f)
    sc.frame_set(f)
    if meth == 'D': WH.frame()
    bc = SF.evaluated(body)[0]; band = bc[np.abs(bc[:, 2] - aim[2]) < 0.05]; ctr = band.mean(0) if len(band) else bc.mean(0)
    fwd = np.array(rig.matrix_world.to_3x3() @ Vector((0, -1, 0))); fwd[2] = 0; fwd /= np.linalg.norm(fwd)
    dv = aim - ctr; dv[2] = 0
    dv = dv / np.linalg.norm(dv) if np.linalg.norm(dv) > 0.03 else fwd
    if np.dot(dv, fwd) < -0.2: dv = dv + fwd                          # spot on the back: look from the side instead
    dv = 0.75 * dv / np.linalg.norm(dv) + 0.45 * fwd; dv = dv / np.linalg.norm(dv)
    cam = bpy.data.objects.new('cfcam', bpy.data.cameras.new('cfcam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 50; cam.location = tuple(aim + dv * dist + np.array([0, 0, 0.05]))
    cam.rotation_euler = (Vector(tuple(aim)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    if os.environ.get('CF_HOLE'):   # local diag, off by default: camera rays in CF_HOLE_BOX that see through masked skin
        from mathutils.bvhtree import BVHTree
        dg = bpy.context.evaluated_depsgraph_get(); objs = [body] + list(garments); vs = []; fs = []; nb = 0
        for o in objs:
            oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world; o_ = len(vs)
            vs += [M @ v.co for v in me.vertices]; fs += [tuple(i + o_ for i in pl.vertices) for pl in me.polygons]
            if o is body: nb = len(fs)
            oe.to_mesh_clear()
        T_ = BVHTree.FromPolygons(vs, fs); fr = cam.data.view_frame(scene=sc); Mc = cam.matrix_world; cnt = {}
        X0, X1, Y0, Y1 = [float(x) for x in os.environ.get('CF_HOLE_BOX', '0.33,0.47,0.38,0.52').split(',')]; N = 40
        for yi in range(N):
            for xi in range(N):
                x = X0 + (X1 - X0) * (xi + .5) / N; y = Y0 + (Y1 - Y0) * (yi + .5) / N
                pt = Mc @ (fr[3] + (fr[0] - fr[3]) * x + (fr[2] - fr[3]) * y); d_ = (pt - Mc.translation).normalized()
                h_ = T_.ray_cast(Mc.translation, d_)
                k = 'none' if h_[0] is None else ('body' if h_[2] < nb else 'cloth') + ('_inside' if h_[1].dot(d_) > 0 else '_out')
                cnt[k] = cnt.get(k, 0) + 1
        log('holes box', cnt)
        if meth == 'D':
            bco_, bP_ = SF.evaluated(body); co_ = [bco_]; P_ = list(bP_); o_ = len(bco_)
            for g in garments:
                c_, p_ = SF.evaluated(g); P_ += [tuple(i + o_ for i in pl) for pl in p_]; co_.append(c_); o_ += len(c_)
            T2 = SF.bvh(np.concatenate(co_), P_); through = {}; nth = 0
            vgn = {g.index: g.name for g in body.vertex_groups}; mk = {m.vertex_group: m.invert_vertex_group for m in body.modifiers if m.type == 'MASK'}
            for yi in range(N):
                for xi in range(N):
                    x = X0 + (X1 - X0) * (xi + .5) / N; y = Y0 + (Y1 - Y0) * (yi + .5) / N
                    pt = Mc @ (fr[3] + (fr[0] - fr[3]) * x + (fr[2] - fr[3]) * y); d_ = (pt - Mc.translation).normalized()
                    h2 = T2.ray_cast(Mc.translation, d_); h1 = T_.ray_cast(Mc.translation, d_)
                    if h2[0] is None or h2[2] >= len(bP_): continue
                    if h1[0] is None or h1[3] > h2[3] + 0.005:
                        nth += 1
                        for v in bP_[h2[2]]:
                            for gg in body.data.vertices[v].groups:
                                nm_ = vgn[gg.group]
                                if nm_ in mk and gg.weight > 0.5: through[nm_] = through.get(nm_, 0) + 1
            log('holes see-through rays', nth, 'of', N * N, 'mask groups of the skin behind', through, 'invert', mk)
    L = bpy.data.objects.new('cfkey', bpy.data.lights.new('cfkey', 'AREA')); sc.collection.objects.link(L)
    L.data.energy = 60; L.data.size = 1.0; L.location = cam.location + Vector((0.4, 0, 0.5)); L.rotation_euler = (Vector(tuple(aim)) - L.location).to_track_quat('-Z', 'Y').to_euler()
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.5, 0.52, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    if os.environ.get('CF_WB'): sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'TEXTURE' if os.environ['CF_WB'] == 'tex' else 'MATERIAL'
    sc.render.resolution_x = sc.render.resolution_y = PX; sc.render.resolution_percentage = 100
    os.makedirs(OUT, exist_ok=True); sc.render.filepath = os.path.join(OUT, f'{idx:04d}.png'); bpy.ops.render.render(write_still=True)
    log('panel', idx, char, outfit, pose, meth, 's', round(time.time() - t0, 1))


if __name__ == '__main__':
    only = [int(x) for x in os.environ.get('ONLY', '').split(',') if x.strip()]
    for i in only:
        if i < len(PANELS): render(i)
