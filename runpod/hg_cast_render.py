# Render worker for the HumGen cast (one Blender process renders many characters; OptiX kernels stay warm).
#   blender -b -P hg_cast_render.py     env: W (work dir), HDRI, GPU(1), WID (worker id)
# Claims $W/q/<slug>.ready, renders the views listed in $W/ctl.json at the same CC0 studio light (Poly Haven
# studio_small_09, AgX, grey floor), then two Lab skin views (hair hidden, same face camera): the character and its HumGen
# default ($W/b/<slug>_ref.blend). Packs $W/out/<slug>.tgz (blend + jpgs + settings + lab points) and logs CHAR_DONE.
import bpy, os, math, json, time, glob, tarfile
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
E = os.environ.get; W = E('W'); Q = W + '/q'; B = W + '/b'; OUT = W + '/out'; WID = E('WID', '0')
def st(m):
    with open(W + '/status.txt', 'a') as f: f.write(time.strftime('%H:%M:%S', time.gmtime()) + ' ' + m + '\n')
VIEWS = dict(front=(0, 'body'), three_quarter=(35, 'body'), left=(-90, 'body'), right=(90, 'body'), back=(180, 'body'),
             back_34=(215, 'body'), face=(0, 'face'), face_34=(35, 'face'), face_profile=(90, 'face'), face_2x=(0, 'face2x'),
             hair_back=(180, 'face'), hands=(0, 'hands'), shoes=(25, 'shoes'), clothes=(20, 'clothes'), indoor=(30, 'body'),
             smile=(0, 'face'), surprised=(0, 'face'), walking=(35, 'body'))
VARIANT = {'smile': 'smile', 'surprised': 'surprised', 'walking': 'walking'}     # rendered from <slug>__<tag>.blend (built by hg_cast.py)
PLAN = {c['slug']: c for c in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hg_cast_plan.json')))}
def setup(samples, hdri=None):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    if E('GPU', '1') == '1':
        p.compute_device_type = 'OPTIX'; p.get_devices()
        for d in p.devices: d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    else: sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 16; sc.cycles.transparent_max_bounces = 32
    sc.render.use_persistent_data = True                                   # camera-only changes keep the BVH
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
    sc.render.resolution_percentage = int(E('PCT', '100'))
    w = bpy.data.worlds.new('hg_studio'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    en = nt.nodes.new('ShaderNodeTexEnvironment'); en.image = bpy.data.images.load(hdri or E('HDRI'), check_existing=True)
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
    global HAND, FOOT
    HAND = bone('hand.R') or bone('hand_r') or eye; FOOT = bone('foot.R') or bone('foot_r') or Vector((eye.x, eye.y, zmin + 0.1))
    return sc, cam, cd, body, eye, eL, eR, zmin
def place(sc, cam, cd, eye, zmin, ang, kind):
    H = eye.z - zmin + 0.12
    if kind in ('hands', 'shoes', 'clothes'):
        cd.lens = 85; sc.render.resolution_x, sc.render.resolution_y = 1080, 1080
        if kind == 'hands': tgt, dist = Vector((eye.x, eye.y, zmin + H * 0.47)), 1.7
        elif kind == 'shoes': tgt, dist = Vector((eye.x, eye.y, zmin + 0.12)), 1.6
        else: tgt, dist = Vector((eye.x, eye.y, zmin + H * 0.62)), 3.0
        a = math.radians(ang); pos = tgt + Vector((-math.sin(a) * dist, -math.cos(a) * dist, 0.05))
        cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler(); return
    if kind == 'face2x':
        place(sc, cam, cd, eye, zmin, ang, 'face'); sc.render.resolution_x = sc.render.resolution_y = 2160; return
    if kind == 'body':
        cd.lens = 50; sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
        dist = (H + 0.35) / (36 / 50); tgt = Vector((eye.x, eye.y, zmin + (H + 0.1) / 2)); up = 0
    else:
        cd.lens = 85; sc.render.resolution_x, sc.render.resolution_y = 1080, 1080
        dist = 1.30; tgt = eye + Vector((0, 0, -0.06)); up = 0.03
    a = math.radians(ang); pos = tgt + Vector((-math.sin(a) * dist, -math.cos(a) * dist, up))
    cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
def skin_view(path, tag, rd):
    bpy.ops.wm.open_mainfile(filepath=path)
    sc, cam, cd, body, eye, eL, eR, zmin = setup(int(E('SKIN_SAMPLES', '128')))
    for m in body.modifiers:
        if m.type == 'PARTICLE_SYSTEM': m.show_render = False                # hair hidden: skin only
    for o in bpy.data.objects:
        if o.type == 'MESH' and ('cloth' in o or 'shoe' in o): o.hide_render = True
    place(sc, cam, cd, eye, zmin, 0, 'face'); sc.render.resolution_x = sc.render.resolution_y = 540
    bpy.context.view_layer.update()
    pts = {}
    for nm, e, s in (('cheek_L', eL, 1), ('cheek_R', eR, -1)):
        q = e + Vector((s * 0.008, -0.012, -0.042)); c = world_to_camera_view(sc, cam, q); pts[nm] = (c.x, 1 - c.y)
    sc.render.filepath = os.path.join(rd, f'{tag}.jpg'); bpy.ops.render.render(write_still=True)
    return pts
while True:
    rd_list = sorted(glob.glob(Q + '/*.ready'))
    if not rd_list:
        if os.path.exists(Q + '/builds.done') and not glob.glob(Q + '/*.ready'): break
        time.sleep(2); continue
    f = rd_list[0]; slug = os.path.basename(f)[:-6].split('__', 1)[-1]; cl = f'{Q}/{slug}.claim{WID}'
    try: os.rename(f, cl)
    except OSError: continue
    T0 = time.time(); ctl = json.load(open(W + '/ctl.json')); rd = f'{W}/r/{slug}'; os.makedirs(rd, exist_ok=True)
    try:
        pe = PLAN.get(slug, {}); grp = pe.get('group', 'start')
        views = pe.get('views') if grp != 'start' else ctl['views']
        sb = ctl.get(f'samples_body_{grp}', ctl['samples_body']); sf = ctl.get(f'samples_face_{grp}', ctl['samples_face'])
        tim = {}; order = [v for v in views if v not in VARIANT and v != 'indoor'] + [v for v in views if v == 'indoor'] + [v for v in views if v in VARIANT]
        cur = None
        for v in order:
            src = f'{B}/{slug}__{VARIANT[v]}.blend' if v in VARIANT else f'{B}/{slug}.blend'
            key = (src, v == 'indoor')
            if not os.path.exists(src): st(f'VIEW_MISSING {slug} {v}'); continue
            if key != cur:
                bpy.ops.wm.open_mainfile(filepath=src); cur = key
                sc, cam, cd, body, eye, eL, eR, zmin = setup(sb, E('HDRI_INDOOR') if v == 'indoor' else None)
            ang, kind = VIEWS[v]; sc.cycles.samples = sf if kind in ('face', 'face2x', 'hands') else sb
            place(sc, cam, cd, eye, zmin, ang, kind); t = time.time()
            sc.render.filepath = os.path.join(rd, f'{slug}_{v}.jpg'); bpy.ops.render.render(write_still=True); tim[v] = round(time.time() - t, 1)
        lab = {'char': skin_view(f'{B}/{slug}.blend', 'lab_char', rd)}
        refb = f'{B}/{slug}_ref.blend' if grp != 'outfit' else ''
        if os.path.exists(refb): lab['ref'] = skin_view(refb, 'lab_ref', rd)
        json.dump(dict(times=tim, lab_points=lab, ctl=ctl, worker=WID, total=round(time.time() - T0, 1)), open(f'{rd}/{slug}_render.json', 'w'))
        tp = f'{OUT}/{slug}.tgz'
        with tarfile.open(tp + '.part', 'w:gz', compresslevel=1) as tf:
            tf.add(f'{B}/{slug}.blend', f'{slug}/{slug}.blend'); tf.add(f'{B}/{slug}_settings.json', f'{slug}/{slug}_settings.json')
            for x in sorted(glob.glob(rd + '/*')): tf.add(x, f'{slug}/{os.path.basename(x)}')
        os.replace(tp + '.part', tp)
        st(f'CHAR_DONE {slug} {round(time.time() - T0)}s views {json.dumps(tim)}')
    except Exception as e:
        st(f'CHAR_FAILED {slug} {e!r}'[:300])
    os.remove(cl)
st(f'render worker {WID} finished')
