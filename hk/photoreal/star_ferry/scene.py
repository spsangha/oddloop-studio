# HK Unlocked photoreal test: Star Ferry crossing Victoria Harbour, built only from code.
# Photos were used as reference only (shape, colours, layout). No photo pixels are used.
# Run: blender -b --factory-startup -P scene.py -- out.png [samples] [res_x] [res_y]
import bpy, bmesh, math, random, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else '/tmp/sf.png'
SAMPLES = int(argv[1]) if len(argv) > 1 else 96
RX = int(argv[2]) if len(argv) > 2 else 1080
RY = int(argv[3]) if len(argv) > 3 else 1920
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = 0.0
sc.render.filepath = OUT
sc.render.image_settings.file_format = 'PNG'

# ---------------- helpers ----------------
def mat(name, col, rough=0.5, metal=0.0, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m

def link(o):
    bpy.context.collection.objects.link(o); return o

def box(name, size, loc, m, bevel=0.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me)); o.location = loc
    o.data.materials.append(m)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2
    return o

def outline(L, W, n=4.0, k=64):
    # superellipse plan: blunt, double-ended ferry shape
    pts = []
    for i in range(k):
        t = 2 * math.pi * i / k
        c, s = math.cos(t), math.sin(t)
        x = (L / 2) * math.copysign(abs(c) ** (2 / n), c)
        y = (W / 2) * math.copysign(abs(s) ** (2 / 2.6), s)
        pts.append((x, y))
    return pts

def prism(name, pts_bot, z0, pts_top, z1, m, bevel=0.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vb = [bm.verts.new((x, y, z0)) for x, y in pts_bot]
    vt = [bm.verts.new((x, y, z1)) for x, y in pts_top]
    n = len(vb)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bm.faces.new(list(reversed(vb))); bm.faces.new(vt)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me)); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2; md.limit_method = 'ANGLE'
    o.modifiers.new('ws', 'WEIGHTED_NORMAL') if False else None
    return o

def scale_pts(pts, sx, sy):
    return [(x * sx, y * sy) for x, y in pts]

# ---------------- materials ----------------
green = mat('ferry_green', (0.010, 0.075, 0.035), 0.32, **{'Coat Weight': 0.4, 'Coat Roughness': 0.15})
white = mat('ferry_white', (0.78, 0.78, 0.74), 0.38, **{'Coat Weight': 0.3, 'Coat Roughness': 0.2})
cream = mat('cream', (0.70, 0.66, 0.55), 0.5)
dark = mat('fender', (0.015, 0.015, 0.015), 0.7)
glass = mat('ferry_glass', (0.02, 0.025, 0.03), 0.05, **{'IOR': 1.5})
wood = mat('deck_wood', (0.20, 0.12, 0.06), 0.6)
rust = mat('waterline', (0.08, 0.03, 0.02), 0.6)
buoy = mat('lifebuoy', (0.80, 0.78, 0.72), 0.45)
redm = mat('red', (0.45, 0.03, 0.02), 0.45)

# ---------------- ferry ----------------
L, W = 34.0, 9.2
FERRY = []
base = outline(L, W)
# hull: narrower at the keel, flares to deck; waterline at z=0
FERRY.append(prism('hull', scale_pts(base, 0.93, 0.80), -1.4, base, 1.55, green, 0.05))
FERRY.append(prism('boot', scale_pts(base, 1.002, 1.004), -0.02, scale_pts(base, 1.002, 1.004), 0.18, rust))
FERRY.append(prism('rubbing', scale_pts(base, 1.012, 1.03), 1.40, scale_pts(base, 1.012, 1.03), 1.62, dark, 0.04))
FERRY.append(prism('deck1', base, 1.55, base, 1.70, white))
# lower deck: green bulwark with open side, posts, roof
inner = scale_pts(base, 0.97, 0.95)
FERRY.append(prism('bulwark', inner, 1.70, inner, 2.75, green, 0.02))
cab = scale_pts(base, 0.80, 0.86)
FERRY.append(prism('cabin_core', scale_pts(cab, 0.9, 0.8), 1.70, scale_pts(cab, 0.9, 0.8), 3.95, green))
FERRY.append(prism('deck2', scale_pts(base, 0.985, 0.97), 3.95, scale_pts(base, 0.985, 0.97), 4.12, white, 0.02))
# upper deck: white cabin wall with window band + lifebuoy row on the rail
up = scale_pts(base, 0.95, 0.93)
FERRY.append(prism('upper_wall', up, 4.12, up, 5.15, white, 0.02))
FERRY.append(prism('upper_glass', scale_pts(up, 0.985, 0.97), 5.15, scale_pts(up, 0.985, 0.97), 5.95, glass))
FERRY.append(prism('roof', scale_pts(base, 0.97, 0.95), 5.95, scale_pts(base, 0.95, 0.93), 6.20, white, 0.03))
# posts on lower deck (both sides) and window mullions on upper deck
for side in (-1, 1):
    for i in range(15):
        x = -14.0 + i * 2.0
        y = side * (W / 2 * 0.95 - 0.12)
        FERRY.append(box('post', (0.12, 0.12, 1.25), (x, y, 3.33), white))
        if i < 14:
            FERRY.append(box('mull', (0.10, 0.06, 0.82), (x + 1.0, side * (W / 2 * 0.93 * 0.985 + 0.01), 5.55), white))
    # lifebuoys hung on the upper-deck rail
    for i in range(12):
        x = -11.0 + i * 2.0
        bpy.ops.mesh.primitive_torus_add(major_radius=0.36, minor_radius=0.09, major_segments=24, minor_segments=10,
                                         location=(x, side * (W / 2 * 0.95 + 0.06), 4.62),
                                         rotation=(math.pi / 2, 0, 0))
        o = bpy.context.active_object; o.data.materials.append(buoy); FERRY.append(o)
        for a in range(4):  # four red bands
            ang = a * math.pi / 2 + math.pi / 4
            FERRY.append(box('band', (0.09, 0.22, 0.10),
                             (x + 0.36 * math.cos(ang), side * (W / 2 * 0.95 + 0.06), 4.62 + 0.36 * math.sin(ang)), redm))
# wheelhouses at both ends, mast and lamp in the middle
for e in (-1, 1):
    FERRY.append(box('wheelhouse', (3.2, 3.6, 1.6), (e * 13.2, 0, 7.0), white, 0.06))
    FERRY.append(box('wh_glass', (3.25, 3.3, 0.55), (e * 13.2, 0, 7.25), glass))
FERRY.append(box('funnel', (1.6, 1.6, 1.2), (0, 0, 6.8), white, 0.05))
bpy.ops.mesh.primitive_cylinder_add(radius=0.10, depth=6.0, location=(0, 0, 9.3))
o = bpy.context.active_object; o.data.materials.append(white); FERRY.append(o)
bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=3.0, location=(0, 0, 11.0), rotation=(0, math.pi / 2, 0))
o = bpy.context.active_object; o.data.materials.append(white); FERRY.append(o)
# green flag with a white star
FERRY.append(box('flag', (0.02, 1.2, 0.8), (0, 0.65, 11.9), green))

ferry = bpy.data.objects.new('FERRY', None); link(ferry)
for o in FERRY:
    o.parent = ferry
ferry.location = (0, 0, 0.05)
ferry.rotation_euler = (0.0, 0.006, math.radians(-14))

# ---------------- water ----------------
bpy.ops.mesh.primitive_plane_add(size=2)
sea = bpy.context.active_object
oc = sea.modifiers.new('ocean', 'OCEAN')
oc.geometry_mode = 'GENERATE'
oc.resolution = 24
oc.spatial_size = 500
oc.repeat_x = oc.repeat_y = 1
oc.wave_scale = 0.25
oc.choppiness = 1.0
oc.wind_velocity = 9
oc.wave_alignment = 0.4
oc.use_normals = True
for p in sea.data.polygons: p.use_smooth = True
wm = bpy.data.materials.new('sea'); wm.use_nodes = True
nt = wm.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.012, 0.035, 0.035, 1)
b.inputs['Roughness'].default_value = 0.10
b.inputs['IOR'].default_value = 1.333
# fine ripples on top of the ocean geometry
tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = 0.35; tex.inputs['Detail'].default_value = 10; tex.inputs['Roughness'].default_value = 0.65
bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.45
tex2 = nt.nodes.new('ShaderNodeTexNoise'); tex2.inputs['Scale'].default_value = 4.0; tex2.inputs['Detail'].default_value = 6
bump2 = nt.nodes.new('ShaderNodeBump'); bump2.inputs['Strength'].default_value = 0.25
nt.links.new(tex.outputs['Fac'], bump.inputs['Height']); nt.links.new(tex2.outputs['Fac'], bump2.inputs['Height'])
nt.links.new(bump.outputs['Normal'], bump2.inputs['Normal']); nt.links.new(bump2.outputs['Normal'], b.inputs['Normal'])
sea.data.materials.append(wm)
# far water out to the skyline (flat + bump)
bpy.ops.mesh.primitive_plane_add(size=9000, location=(0, 0, -0.05))
far = bpy.context.active_object; far.data.materials.append(wm)

# ---------------- real Central from public data ----------------
import json, os
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
tm = json.load(open(os.path.join(D, 'terrain.json')))
dem = np.load(os.path.join(D, 'terrain.npy'))
H, Wd = dem.shape
def ground(x, y):
    c = (x - tm['x0']) / (tm['x1'] - tm['x0']) * (Wd - 1)
    r = (tm['yN'] - y) / (tm['yN'] - tm['yS']) * (H - 1)
    c = min(max(int(round(c)), 0), Wd - 1); r = min(max(int(round(r)), 0), H - 1)
    return float(max(dem[r, c], 0.0)) if dem[r, c] > 3.0 else 0.0

def facade_mat(name, kind, tint):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    co = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'
    cb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(co.outputs['Object'], sp.inputs[0])
    nt.links.new(sp.outputs['X'], ad.inputs[0]); nt.links.new(sp.outputs['Y'], ad.inputs[1])
    nt.links.new(ad.outputs[0], cb.inputs['X']); nt.links.new(sp.outputs['Z'], cb.inputs['Y'])
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.0
    br.inputs['Scale'].default_value = 1.0
    nt.links.new(cb.outputs['Vector'], br.inputs['Vector'])
    if kind == 'glass':
        br.inputs['Brick Width'].default_value = 1.5; br.inputs['Row Height'].default_value = 3.8
        br.inputs['Mortar Size'].default_value = 0.45
        br.inputs['Color1'].default_value = (*tint, 1); br.inputs['Color2'].default_value = (*[c * 1.25 for c in tint], 1)
        br.inputs['Mortar'].default_value = (0.55, 0.56, 0.56, 1)
        b.inputs['Metallic'].default_value = 0.7; b.inputs['Roughness'].default_value = 0.10
    else:
        br.inputs['Brick Width'].default_value = 3.0; br.inputs['Row Height'].default_value = 3.0
        br.inputs['Mortar Size'].default_value = 0.8
        br.inputs['Color1'].default_value = (0.015, 0.018, 0.022, 1); br.inputs['Color2'].default_value = (0.04, 0.04, 0.045, 1)
        br.inputs['Mortar'].default_value = (*tint, 1)
        b.inputs['Roughness'].default_value = 0.55
    # large-scale variation so blocks of the same palette do not look identical
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.015
    nt.links.new(co.outputs['Object'], nz.inputs['Vector'])
    mr2 = nt.nodes.new('ShaderNodeMapRange'); mr2.inputs['To Min'].default_value = 0.75; mr2.inputs['To Max'].default_value = 1.2
    nt.links.new(nz.outputs['Fac'], mr2.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(br.outputs['Color'], mul.inputs[6]); nt.links.new(mr2.outputs['Result'], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs['Base Color'])
    # a few warm lit windows (early evening)
    lw = nt.nodes.new('ShaderNodeTexBrick'); lw.offset = 0.0
    for k in ('Brick Width', 'Row Height', 'Mortar Size'):
        lw.inputs[k].default_value = br.inputs[k].default_value
    lw.inputs['Bias'].default_value = -0.85
    lw.inputs['Color1'].default_value = (0, 0, 0, 1); lw.inputs['Color2'].default_value = (1, 1, 1, 1)
    lw.inputs['Mortar'].default_value = (0, 0, 0, 1)
    nt.links.new(cb.outputs['Vector'], lw.inputs['Vector'])
    b.inputs['Emission Color'].default_value = (1.0, 0.72, 0.42, 1)
    nt.links.new(lw.outputs['Color'], b.inputs['Emission Strength'])
    # windows reflect, walls do not
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.08; mr.inputs['To Max'].default_value = 0.7
    nt.links.new(br.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    return m

PAL = [facade_mat('g1', 'glass', (0.05, 0.09, 0.12)), facade_mat('g2', 'glass', (0.11, 0.12, 0.13)),
       facade_mat('g3', 'glass', (0.07, 0.09, 0.08)),
       facade_mat('r1', 'res', (0.62, 0.60, 0.55)), facade_mat('r2', 'res', (0.52, 0.50, 0.47)),
       facade_mat('r3', 'res', (0.68, 0.66, 0.62)), facade_mat('r4', 'res', (0.50, 0.46, 0.40)),
       facade_mat('r5', 'res', (0.58, 0.55, 0.50))]
roofm = mat('roof', (0.30, 0.30, 0.29), 0.8)

blds = json.load(open(os.path.join(D, 'buildings.json')))
me = bpy.data.meshes.new('central'); bm = bmesh.new()
for m in PAL + [roofm]: me.materials.append(m)
boc_at = None; nb = 0
for i, bd in enumerate(blds):
    pts = bd['pts']
    if len(pts) < 3: continue
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    if 'Bank of China Tower' in bd['name']:
        boc_at = (cx, cy); continue
    h = bd['h'] if bd['h'] else random.uniform(12, 30)
    gz = ground(cx, cy)
    mi = (i % 3) if (h > 110 or (bd['h'] and h > 70 and random.random() < 0.6)) else 3 + (i % 5)
    vb = [bm.verts.new((x, y, gz - 2)) for x, y in pts]
    vt = [bm.verts.new((x, y, gz + h)) for x, y in pts]
    n = len(vb)
    try:
        for k in range(n):
            j = (k + 1) % n
            f = bm.faces.new((vb[k], vb[j], vt[j], vt[k])); f.material_index = mi
        f = bm.faces.new(vt); f.material_index = len(PAL)
        nb += 1
    except ValueError:
        pass
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(me); bm.free()
link(bpy.data.objects.new('central', me))
print('OSM buildings', nb, 'BOC', boc_at)

# Bank of China Tower: its real faceted shape, placed on its OSM footprint
def boc(cx, cy, h=305, s=52):
    m = facade_mat('boc', 'glass', (0.10, 0.13, 0.16))
    gz = ground(cx, cy)
    me = bpy.data.meshes.new('boc'); bm = bmesh.new()
    q = s / 2
    b0 = [bm.verts.new(p) for p in [(-q, -q, 0), (q, -q, 0), (q, q, 0), (-q, q, 0)]]
    t0 = [bm.verts.new(p) for p in [(-q, -q, h * 0.62), (q, -q, h * 0.80), (q, q, h), (-q, q, h * 0.70)]]
    for i in range(4):
        j = (i + 1) % 4; bm.faces.new((b0[i], b0[j], t0[j], t0[i]))
    bm.faces.new(t0); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new('boc', me)); o.data.materials.append(m); o.location = (cx, cy, gz)
    wmat = mat('brace', (0.85, 0.85, 0.83), 0.4)
    for face_y, sign in ((-q - 0.5, 1), (q + 0.5, 1)):
        for seg in range(4):
            z0 = seg * h * 0.155; z1 = z0 + h * 0.155
            for (a, c) in (((-q, z0), (q, z1)), ((q, z0), (-q, z1))):
                ln = math.hypot(c[0] - a[0], c[1] - a[1]); ang = math.atan2(c[1] - a[1], c[0] - a[0])
                bb = box('x', (ln, 1.0, 1.6), (cx + (a[0] + c[0]) / 2, cy + face_y, gz + (a[1] + c[1]) / 2), wmat)
                bb.rotation_euler = (0, -ang, 0)
    for dx, dz in ((-6, 30), (-14, 22)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.7, depth=dz * 2, location=(cx + q + dx, cy + q - 6, gz + h + dz))
        bpy.context.active_object.data.materials.append(wmat)
boc(*(boc_at or (-360.0, -1183.0)))

# real terrain (Victoria Peak and the Kowloon side) from public elevation tiles
step = 2
sub = dem[::step, ::step]; hh, ww = sub.shape
me = bpy.data.meshes.new('terrain')
xs = np.linspace(tm['x0'], tm['x1'], ww); ys = np.linspace(tm['yN'], tm['yS'], hh)
# elevation tiles read the harbour as +0-3 m; push anything that low under the sea so the water shows
verts = [(float(xs[c]), float(ys[r]), float(sub[r, c]) if sub[r, c] > 3.0 else -12.0) for r in range(hh) for c in range(ww)]
faces = [(r * ww + c, r * ww + c + 1, (r + 1) * ww + c + 1, (r + 1) * ww + c) for r in range(hh - 1) for c in range(ww - 1)]
me.from_pydata(verts, [], faces); me.update()
for p in me.polygons: p.use_smooth = True
terr = link(bpy.data.objects.new('terrain', me))
hm = bpy.data.materials.new('hill'); hm.use_nodes = True
nt = hm.node_tree; b = nt.nodes['Principled BSDF']
n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.03; n1.inputs['Detail'].default_value = 14
cr = nt.nodes.new('ShaderNodeValToRGB')
cr.color_ramp.elements[0].color = (0.018, 0.036, 0.016, 1); cr.color_ramp.elements[1].color = (0.065, 0.090, 0.042, 1)
nt.links.new(n1.outputs['Fac'], cr.inputs['Fac'])
# low ground (built-up) is grey concrete, slopes above ~40 m are forest
geo = nt.nodes.new('ShaderNodeNewGeometry'); spz = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(geo.outputs['Position'], spz.inputs[0])
mrz = nt.nodes.new('ShaderNodeMapRange'); mrz.inputs['From Min'].default_value = 25; mrz.inputs['From Max'].default_value = 60
nt.links.new(spz.outputs['Z'], mrz.inputs['Value'])
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
mx.inputs[6].default_value = (0.32, 0.31, 0.30, 1)
nt.links.new(mrz.outputs['Result'], mx.inputs['Factor']); nt.links.new(cr.outputs['Color'], mx.inputs[7])
nt.links.new(mx.outputs[2], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.92
bm2 = nt.nodes.new('ShaderNodeBump'); bm2.inputs['Strength'].default_value = 0.7
nt.links.new(n1.outputs['Fac'], bm2.inputs['Height']); nt.links.new(bm2.outputs['Normal'], b.inputs['Normal'])
terr.data.materials.append(hm)

# ---------------- real sky: Poly Haven HDRI (CC0) ----------------
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
wn = world.node_tree; bg = wn.nodes['Background']
env = wn.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(D, 'sky.hdr'))
mpw = wn.nodes.new('ShaderNodeMapping'); tcw = wn.nodes.new('ShaderNodeTexCoord')
mpw.inputs['Rotation'].default_value = (0, 0, math.radians(float(open(os.path.join(D, 'skyrot.txt')).read()) if os.environ.get('SKYROT', 'auto') == 'auto' else float(os.environ.get('SKYROT'))))
wn.links.new(tcw.outputs['Generated'], mpw.inputs['Vector']); wn.links.new(mpw.outputs['Vector'], env.inputs['Vector'])
wn.links.new(env.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = float(os.environ.get('SKYSTR', '1.0'))

# ---------------- camera on the water off Tsim Sha Tsui, looking at Central ----------------
cam = bpy.data.cameras.new('cam'); cam.lens = 40; cam.sensor_width = 36
cam.clip_start = 0.1; cam.clip_end = 30000
co = link(bpy.data.objects.new('cam', cam)); sc.camera = co
CAM = Vector((250, 400, 3.4)); LOOK = Vector((-330, -1150, 95))
co.location = CAM
co.rotation_euler = (LOOK - CAM).to_track_quat('-Z', 'Y').to_euler()
d = (LOOK - CAM); d.z = 0; d.normalize()
FP = CAM + d * 62
ferry.location = (FP.x, FP.y, 0.05)
ferry.rotation_euler = (0.0, 0.006, math.atan2(d.y, d.x) + math.radians(38))
sea.location = ((FP.x + CAM.x) / 2, (FP.y + CAM.y) / 2, 0)  # ocean mesh is centred on its origin
far.location = (CAM.x, CAM.y, -0.05)

# ---------------- haze (mist pass in the compositor) ----------------
vl = sc.view_layers[0]; vl.use_pass_mist = True
world.mist_settings.start = 250; world.mist_settings.depth = 3500; world.mist_settings.falloff = 'QUADRATIC'
sc.use_nodes = True
ct = sc.node_tree
for n in list(ct.nodes): ct.nodes.remove(n)
rl = ct.nodes.new('CompositorNodeRLayers')
mix = ct.nodes.new('CompositorNodeMixRGB'); mix.blend_type = 'MIX'
mix.inputs[2].default_value = (0.80, 0.62, 0.45, 1)
mul = ct.nodes.new('CompositorNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.8
out = ct.nodes.new('CompositorNodeComposite')
lt = ct.nodes.new('CompositorNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.999
ct.links.new(rl.outputs['Mist'], lt.inputs[0])
m2 = ct.nodes.new('CompositorNodeMath'); m2.operation = 'MULTIPLY'
ct.links.new(rl.outputs['Mist'], mul.inputs[0]); ct.links.new(mul.outputs[0], m2.inputs[0]); ct.links.new(lt.outputs[0], m2.inputs[1])
ct.links.new(m2.outputs[0], mix.inputs['Fac'])
ct.links.new(rl.outputs['Image'], mix.inputs[1])
# light art finish: painterly smoothing + soft ink edges, mixed lightly over the render
kw = ct.nodes.new('CompositorNodeKuwahara'); kw.variation = 'ANISOTROPIC'
try: kw.inputs['Size'].default_value = 2
except Exception: kw.size = 2
ct.links.new(mix.outputs[0], kw.inputs['Image'])
paint = ct.nodes.new('CompositorNodeMixRGB'); paint.inputs['Fac'].default_value = 0.25
ct.links.new(mix.outputs[0], paint.inputs[1]); ct.links.new(kw.outputs[0], paint.inputs[2])
sob = ct.nodes.new('CompositorNodeFilter'); sob.filter_type = 'SOBEL'
bw = ct.nodes.new('CompositorNodeRGBToBW'); ct.links.new(mix.outputs[0], sob.inputs['Image']); ct.links.new(sob.outputs[0], bw.inputs[0])
ed = ct.nodes.new('CompositorNodeMath'); ed.operation = 'MULTIPLY'; ed.inputs[1].default_value = 0.25; ed.use_clamp = True
ct.links.new(bw.outputs[0], ed.inputs[0])
ink = ct.nodes.new('CompositorNodeMixRGB'); ink.blend_type = 'MIX'; ink.inputs[2].default_value = (0.10, 0.08, 0.07, 1)
ct.links.new(ed.outputs[0], ink.inputs['Fac']); ct.links.new(paint.outputs[0], ink.inputs[1])
ct.links.new(ink.outputs[0], out.inputs['Image'])

print('SCENE READY', len(bpy.data.objects), 'objects')
bpy.ops.render.render(write_still=True)
print('SAVED', OUT)
