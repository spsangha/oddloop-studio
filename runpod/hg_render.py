# Neutral, identical render for every HG comparison blend: CC0 Poly Haven HDRI + AgX, grey floor, 3 cameras.
# blender -b X.blend -P hg_render.py   env: HDRI, RDIR, TAG, SAMPLES(512) PCT(100) VIEWS(face_front,face_34,body_front)
#   EXPO(0) HROT(deg, 0) GPU(1)
import bpy, os, math
from mathutils import Vector
E = os.environ.get
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences
if E('GPU', '1') == '1':
    p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    sc.cycles.device = 'GPU'
else: sc.cycles.device = 'CPU'
sc.cycles.samples = int(E('SAMPLES', '512')); sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 16; sc.cycles.transparent_max_bounces = 32
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = int(E('PCT', '100'))
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(E('EXPO', '0'))
sc.render.image_settings.file_format = 'PNG'
# world: HDRI only
w = bpy.data.worlds.new('hg_neutral'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(float(E('HROT', '0')))
en = nt.nodes.new('ShaderNodeTexEnvironment'); en.image = bpy.data.images.load(E('HDRI'))
bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], en.inputs['Vector'])
nt.links.new(en.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); sc.world = w
# hide any lights/cameras/sets the blend carries; keep the human
for o in bpy.data.objects:
    if o.type in ('LIGHT',): o.hide_render = True
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0)); fl = bpy.context.object
fm = bpy.data.materials.new('hg_floor'); fm.use_nodes = True
fb = fm.node_tree.nodes['Principled BSDF']; fb.inputs['Base Color'].default_value = (0.35, 0.35, 0.35, 1); fb.inputs['Roughness'].default_value = 0.8
fl.data.materials.append(fm)
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and 'HG' in o.name or (o.type == 'ARMATURE' and o.get('HG')))
bpy.context.view_layer.update()
def bone(n):
    pb = rig.pose.bones.get(n); return rig.matrix_world @ pb.head if pb else None
eL, eR = bone('eyeball.L'), bone('eyeball.R'); eye = (eL + eR) / 2 if eL and eR else bone('head') + Vector((0, 0, 0.1))
# floor at the lowest body vertex
body = next(o for o in bpy.data.objects if o.type == 'MESH' and 'HG_Body' in o.name)
dg = bpy.context.evaluated_depsgraph_get(); me = body.evaluated_get(dg).to_mesh()
zmin = min((body.matrix_world @ v.co).z for v in me.vertices); body.evaluated_get(dg).to_mesh_clear(); fl.location.z = zmin
H = eye.z - zmin + 0.12
cam_d = bpy.data.cameras.new('hgcam'); cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36
cam = bpy.data.objects.new('hgcam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
def look(pos, tgt):
    cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
V = dict(face_front=(85, 0, 1.45, -0.07), face_34=(85, 35, 1.45, -0.07), body_front=(50, 0, None, None))
os.makedirs(E('RDIR'), exist_ok=True)
for v in E('VIEWS', 'face_front,face_34,body_front').split(','):
    lens, ang, dist, dz = V[v]; cam_d.lens = lens
    if dist is None:
        dist = (H + 0.35) / (36 / lens); tgt = Vector((eye.x, eye.y, zmin + (H + 0.1) / 2))
    else: tgt = eye + Vector((0, 0, dz))
    a = math.radians(ang); pos = tgt + Vector((-math.sin(a) * dist, -math.cos(a) * dist, 0.04 if v != 'body_front' else 0))
    look(pos, tgt)
    sc.render.filepath = os.path.join(E('RDIR'), f"{E('TAG', 'x')}_{v}.png"); bpy.ops.render.render(write_still=True)
    print('HGRENDER', sc.render.filepath, flush=True)
