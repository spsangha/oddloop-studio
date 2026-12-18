# Daily character fix renderer: the 6 check views at 1080x1920, same CC0 light as the 12 Dec HG cast check
# (Poly Haven studio_small_09, AgX, grey floor; setup copied from hg_cast_render.py), for a BEFORE and an AFTER blend.
#   blender -b -P char_fix_render.py    env: JOBS="tag=/path.blend;tag2=/path2.blend" RD (out dir) HDRI GPU(1) PCT(100)
#   SAMPLES (512) SKIN_SAMPLES (256) VIEWS (default all 6) ST (status file)
import bpy, os, math, json, time, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
E = os.environ.get; RD = E('RD'); os.makedirs(RD, exist_ok=True)
VIEWS = dict(face_front=(0, 'face'), face_34=(35, 'face'), body_front=(0, 'body'), body_34=(35, 'body'), hands=(15, 'hands'), clothes=(20, 'clothes'))
WANT = (E('VIEWS') or ','.join(VIEWS)).split(',')
def st(m):
    if E('ST'):
        with open(E('ST'), 'a') as f: f.write(time.strftime('%H:%M:%S', time.gmtime()) + ' ' + m + '\n')
    print('CFR', m, flush=True)
def setup(samples):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    if E('GPU', '1') == '1':
        p.compute_device_type = 'OPTIX'; p.get_devices()
        for d in p.devices: d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    else: sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 16; sc.cycles.transparent_max_bounces = 32; sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'
    if E('BORDER'):                                                      # sandbox crop test: xmin,xmax,ymin,ymax (0-1)
        bb = [float(x) for x in E('BORDER').split(',')]; sc.render.use_border = True; sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = bb
    sc.render.resolution_percentage = int(E('PCT', '100')); sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    w = bpy.data.worlds.new('hg_studio'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    en = nt.nodes.new('ShaderNodeTexEnvironment'); en.image = bpy.data.images.load(E('HDRI'), check_existing=True)
    bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(en.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); sc.world = w
    for o in bpy.data.objects:
        if o.type == 'LIGHT': o.hide_render = True
    me = bpy.data.meshes.new('hg_floor'); me.from_pydata([(-10, -10, 0), (10, -10, 0), (10, 10, 0), (-10, 10, 0)], [], [(0, 1, 2, 3)])
    fl = bpy.data.objects.new('hg_floor', me); sc.collection.objects.link(fl)
    fm = bpy.data.materials.new('hg_floor'); fm.use_nodes = True
    fb = fm.node_tree.nodes['Principled BSDF']; fb.inputs['Base Color'].default_value = (0.35, 0.35, 0.35, 1); fb.inputs['Roughness'].default_value = 0.8
    me.materials.append(fm)
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    body = next(o for o in bpy.data.objects if o.type == 'MESH' and 'HG_Body' in o.name)
    bpy.context.view_layer.update()
    def bone(n):
        pb = rig.pose.bones.get(n); return rig.matrix_world @ pb.head if pb else None
    eL, eR = bone('eyeball.L'), bone('eyeball.R'); eye = (eL + eR) / 2
    dg = bpy.context.evaluated_depsgraph_get(); em = body.evaluated_get(dg).to_mesh()
    zmin = min((body.matrix_world @ v.co).z for v in em.vertices); body.evaluated_get(dg).to_mesh_clear(); fl.location.z = zmin
    cd = bpy.data.cameras.new('hgcam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
    cam = bpy.data.objects.new('hgcam', cd); sc.collection.objects.link(cam); sc.camera = cam
    hand = bone('hand.R') or eye
    return sc, cam, cd, body, eye, eL, eR, zmin, hand
def place(cam, cd, eye, zmin, hand, ang, kind):
    H = eye.z - zmin + 0.12; up = 0
    if kind == 'body': cd.lens = 50; dist = (H + 0.35) / (36 / 50); tgt = Vector((eye.x, eye.y, zmin + (H + 0.1) / 2))
    elif kind == 'face': cd.lens = 85; dist = 1.05; tgt = eye + Vector((0, 0, -0.07)); up = 0.03
    elif kind == 'hands': cd.lens = 85; dist = 0.85; tgt = hand + Vector((0, 0, -0.07))
    else: cd.lens = 50; dist = 1.9; tgt = Vector((eye.x, eye.y, zmin + H * 0.66))
    a = math.radians(ang); pos = tgt + Vector((-math.sin(a) * dist, -math.cos(a) * dist, up))
    cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
def skin_view(sc, cam, cd, body, eye, eL, eR, zmin, hand, path):   # hair + clothes hidden, face camera: Lab skin lock
    hid = []
    for m in body.modifiers:
        if m.type == 'PARTICLE_SYSTEM' and m.show_render: m.show_render = False; hid.append(m)
    ob = [o for o in bpy.data.objects if o.type == 'MESH' and ('cloth' in o or 'shoe' in o) and not o.hide_render]
    for o in ob: o.hide_render = True
    place(cam, cd, eye, zmin, hand, 0, 'face'); sc.cycles.samples = int(E('SKIN_SAMPLES', '256')); bpy.context.view_layer.update()
    pts = {}
    for nm, e, s in (('cheek_L', eL, 1), ('cheek_R', eR, -1)):
        c = world_to_camera_view(sc, cam, e + Vector((s * 0.008, -0.012, -0.042))); pts[nm] = (c.x, 1 - c.y)
    c = world_to_camera_view(sc, cam, (eL + eR) / 2 + Vector((0, -0.02, 0.05))); pts['forehead'] = (c.x, 1 - c.y)
    for nm, e in (('brow_L', eL), ('brow_R', eR)):
        c = world_to_camera_view(sc, cam, e + Vector((0, -0.012, 0.011))); pts[nm] = (c.x, 1 - c.y)
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    for m in hid: m.show_render = True
    for o in ob: o.hide_render = False
    return pts
res = {}
for job in E('JOBS').split(';'):
    tag, src = job.split('=', 1); T0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=src)
    sc, cam, cd, body, eye, eL, eR, zmin, hand = setup(int(E('SAMPLES', '512')))
    tim = {}
    for v in WANT:
        ang, kind = VIEWS[v]; place(cam, cd, eye, zmin, hand, ang, kind); sc.cycles.samples = int(E('SAMPLES', '512'))
        if v == 'face_front':
            bpy.context.view_layer.update(); pts = {}
            for nm, e in (('brow_L', eL), ('brow_R', eR)):
                c = world_to_camera_view(sc, cam, e + Vector((0, -0.012, 0.011))); pts[nm] = (c.x, 1 - c.y)
            c = world_to_camera_view(sc, cam, (eL + eR) / 2 + Vector((0, -0.02, 0.05))); pts['forehead'] = (c.x, 1 - c.y)
            for nm, e, s in (('cheek_L', eL, 1), ('cheek_R', eR, -1)):
                c = world_to_camera_view(sc, cam, e + Vector((s * 0.008, -0.012, -0.042))); pts[nm] = (c.x, 1 - c.y)
            c = world_to_camera_view(sc, cam, (eL + eR) / 2 + Vector((0, 0.02, 0.12))); pts['hair'] = (c.x, 1 - c.y)
            res.setdefault(tag, {})['face_points'] = pts
        t = time.time(); sc.render.filepath = os.path.join(RD, f'{tag}_{v}.png'); bpy.ops.render.render(write_still=True)
        tim[v] = round(time.time() - t, 1); st(f'VIEW_DONE {tag} {v} {tim[v]}s')
    if E('LAB', '1') == '1':
        res[tag]['lab_points'] = skin_view(sc, cam, cd, body, eye, eL, eR, zmin, hand, os.path.join(RD, f'{tag}_lab.png'))
    res[tag]['times'] = tim; res[tag]['total'] = round(time.time() - T0, 1)
    json.dump(res, open(os.path.join(RD, 'render.json'), 'w'), indent=1); st(f'JOB_DONE {tag} {res[tag]["total"]}s')
st('ALL_RENDERS_DONE')
