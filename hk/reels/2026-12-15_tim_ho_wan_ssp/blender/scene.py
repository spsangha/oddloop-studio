# Tim Ho Wan, Sham Shui Po (G/F & M/F, Ka Wui Building, 9-11 Fuk Wing Street) - by day. Adapted from the Temple Street / Brands Expo v6 ink scenes (HK Unlocked, Blender 4.2)
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
# Sets (no logos, no photos): Fuk Wing Street tenements with toy and stationery shops, the Tim Ho Wan shopfront with its 添好運點心專門店 board,
#   the queue and door staff, red taxis; inside: the dim sum dining room (steamers, baked BBQ pork buns, har gow, beef balls), cashier, wall clock at 3 pm.
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(15)
FPS = 30
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = 23 * FPS
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'; sc.cycles.samples = 6; sc.cycles.use_denoising = False
sc.cycles.max_bounces = 0; sc.cycles.diffuse_bounces = 0; sc.cycles.glossy_bounces = 0
sc.cycles.transmission_bounces = 0; sc.cycles.transparent_max_bounces = 8
sc.cycles.pixel_filter_width = 1.2
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.film_transparent = False

INK = bpy.data.collections.new('Ink'); sc.collection.children.link(INK)
NOINK = bpy.data.collections.new('NoInk'); sc.collection.children.link(NOINK)

# ---------------- world: clear winter day, pale haze at the horizon to soft blue overhead ----------------
w = bpy.data.worlds.new('day'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.02; mr.inputs['From Max'].default_value = 0.7
cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp
e.elements[0].position = 0.0; e.elements[0].color = (0.86, 0.90, 0.92, 1)
e.elements[1].position = 1.0; e.elements[1].color = (0.42, 0.63, 0.84, 1)
m = e.elements.new(0.28); m.color = (0.66, 0.79, 0.90, 1)
bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], bg.inputs['Color'])
nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

# ---------------- materials ----------------
LIGHT = Vector((0.45, -0.55, 0.70)).normalized()
BULB = (1.0, 0.851, 0.627)          # #FFD9A0 warm bare bulb
_mats = {}
POOL_IMG = bpy.data.images.new('pools', 600, 1100, alpha=False, float_buffer=True)   # baked at the end, looked up by every toon + ground material
def pool_lookup(n, g):
    mp = n.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Location'].default_value = (44.0 / 88.0, 24.0 / 154.0, 0)
    mp.inputs['Scale'].default_value = (1 / 88.0, 1 / 154.0, 1)
    im = n.nodes.new('ShaderNodeTexImage'); im.image = POOL_IMG; im.interpolation = 'Linear'; im.extension = 'EXTEND'
    n.links.new(g.outputs['Position'], mp.inputs['Vector']); n.links.new(mp.outputs['Vector'], im.inputs['Vector'])
    return im.outputs['Color']

def night_tint(n, lit):
    """day: soft even daylight, a touch cooler and lighter with height (aerial haze on tall facades)"""
    g = n.nodes.new('ShaderNodeNewGeometry'); sp = n.nodes.new('ShaderNodeSeparateXYZ')
    n.links.new(g.outputs['Position'], sp.inputs[0])
    mr = n.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 40.0
    rp = n.nodes.new('ShaderNodeValToRGB'); r = rp.color_ramp
    r.elements[0].position = 0.0; r.elements[0].color = (1.0, 0.985, 0.955, 1)
    r.elements[1].position = 1.0; r.elements[1].color = (0.97, 0.99, 1.03, 1)
    n.links.new(sp.outputs['Z'], mr.inputs['Value']); n.links.new(mr.outputs['Result'], rp.inputs['Fac'])
    return rp.outputs['Color']

def toon(name, col, bands=(0.66, 0.84, 1.0), warm=0.0, mottle=0.07, lit=0.0):
    """flat watercolour-like fill: 3 constant bands from a fixed light direction, mottled, tinted for night"""
    if name in _mats: return _mats[name]
    mt = bpy.data.materials.new(name); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear()
    g = n.nodes.new('ShaderNodeNewGeometry'); dv = n.nodes.new('ShaderNodeVectorMath'); dv.operation = 'DOT_PRODUCT'
    dv.inputs[1].default_value = LIGHT
    nz = n.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 3
    tco = n.nodes.new('ShaderNodeTexCoord')
    sub = n.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = 0.5
    mul = n.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = mottle * 2
    add = n.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    ramp = n.nodes.new('ShaderNodeValToRGB'); r = ramp.color_ramp; r.interpolation = 'CONSTANT'
    def c(k): return tuple(min(1, col[i] * k + warm * (0.06, 0.03, -0.02)[i]) for i in range(3)) + (1,)
    r.elements[0].position = 0.0; r.elements[0].color = c(bands[0])
    r.elements[1].position = 0.18; r.elements[1].color = c(bands[1])
    r.elements.new(0.52).color = c(bands[2])
    mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    em = n.nodes.new('ShaderNodeEmission'); o = n.nodes.new('ShaderNodeOutputMaterial')
    n.links.new(g.outputs['Normal'], dv.inputs[0]); n.links.new(tco.outputs['Object'], nz.inputs['Vector'])
    n.links.new(nz.outputs['Fac'], sub.inputs[0]); n.links.new(sub.outputs[0], mul.inputs[0])
    n.links.new(dv.outputs['Value'], add.inputs[0]); n.links.new(mul.outputs[0], add.inputs[1])
    n.links.new(add.outputs[0], ramp.inputs['Fac'])
    n.links.new(ramp.outputs['Color'], mx.inputs['A']); n.links.new(night_tint(n, lit), mx.inputs['B'])
    n.links.new(mx.outputs['Result'], em.inputs['Color'])
    n.links.new(em.outputs[0], o.inputs['Surface'])
    _mats[name] = mt; return mt

def glow(name, col, strength=1.0, alpha=1.0):
    if name in _mats: return _mats[name]
    mt = bpy.data.materials.new(name); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear()
    em = n.nodes.new('ShaderNodeEmission'); em.name = 'Emission'; em.inputs['Color'].default_value = tuple(col) + (1,)
    em.inputs['Strength'].default_value = strength
    o = n.nodes.new('ShaderNodeOutputMaterial')
    if alpha < 1:
        tr = n.nodes.new('ShaderNodeBsdfTransparent'); mx = n.nodes.new('ShaderNodeMixShader'); mx.name = 'Mix'
        mx.inputs[0].default_value = alpha
        n.links.new(tr.outputs[0], mx.inputs[1]); n.links.new(em.outputs[0], mx.inputs[2]); n.links.new(mx.outputs[0], o.inputs['Surface'])
        mt.blend_method = 'BLEND'
    else:
        n.links.new(em.outputs[0], o.inputs['Surface'])
    _mats[name] = mt; return mt

def wash(name, col, alpha):
    """ink-wash steam: emission mixed with transparency, per-object fade via object colour alpha (driven)"""
    if name in _mats: return _mats[name]
    mt = bpy.data.materials.new(name); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear()
    em = n.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = tuple(col) + (1,)
    tr = n.nodes.new('ShaderNodeBsdfTransparent'); mx = n.nodes.new('ShaderNodeMixShader')
    oi = n.nodes.new('ShaderNodeObjectInfo'); ml = n.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = alpha
    # soften toward the strip's side edges (uv x 0..1)
    uv = n.nodes.new('ShaderNodeUVMap'); sp = n.nodes.new('ShaderNodeSeparateXYZ')
    s1 = n.nodes.new('ShaderNodeMath'); s1.operation = 'PINGPONG'; s1.inputs[1].default_value = 0.5
    s2 = n.nodes.new('ShaderNodeMath'); s2.operation = 'MULTIPLY'; s2.inputs[1].default_value = 2.0
    s3 = n.nodes.new('ShaderNodeMath'); s3.operation = 'MULTIPLY'
    o = n.nodes.new('ShaderNodeOutputMaterial')
    n.links.new(uv.outputs['UV'], sp.inputs[0]); n.links.new(sp.outputs['X'], s1.inputs[0]); n.links.new(s1.outputs[0], s2.inputs[0])
    n.links.new(oi.outputs['Alpha'], ml.inputs[0]); n.links.new(ml.outputs[0], s3.inputs[0]); n.links.new(s2.outputs[0], s3.inputs[1])
    # and fade toward both ends of the strip (uv y 0..1), so no hard cut-offs
    t1 = n.nodes.new('ShaderNodeMath'); t1.operation = 'PINGPONG'; t1.inputs[1].default_value = 0.5
    t2 = n.nodes.new('ShaderNodeMath'); t2.operation = 'MULTIPLY'; t2.inputs[1].default_value = 2.0
    t3 = n.nodes.new('ShaderNodeMath'); t3.operation = 'POWER'; t3.inputs[1].default_value = 0.8
    t4 = n.nodes.new('ShaderNodeMath'); t4.operation = 'MULTIPLY'
    n.links.new(sp.outputs['Y'], t1.inputs[0]); n.links.new(t1.outputs[0], t2.inputs[0]); n.links.new(t2.outputs[0], t3.inputs[0])
    n.links.new(s3.outputs[0], t4.inputs[0]); n.links.new(t3.outputs[0], t4.inputs[1])
    n.links.new(t4.outputs[0], mx.inputs[0]); n.links.new(tr.outputs[0], mx.inputs[1]); n.links.new(em.outputs[0], mx.inputs[2])
    n.links.new(mx.outputs[0], o.inputs['Surface']); mt.blend_method = 'BLEND'
    _mats[name] = mt; return mt
def hx(s): return tuple(int(s[i:i + 2], 16) / 255 for i in (0, 2, 4))
P = dict(
    wall=[hx('d9c3a0'), hx('c9b59a'), hx('e2cfae'), hx('b9a48c'), hx('d6b79a'), hx('a8b4a6'), hx('c4a28a')],
    win=hx('4a4660'), winlit=hx('f2c879'), slab=hx('ece2cc'), ac=hx('e8e4da'), road=hx('6f6a72'), walk=hx('a39a8e'),
    red=hx('c8443a'), green=hx('4f8f62'), blue=hx('3f6fa8'), yellow=hx('e8b64a'), pole=hx('5a4a3c'), table=hx('8a6244'),
    goods=[hx('d65a4a'), hx('e3b04b'), hx('5b8fc4'), hx('7aa66a'), hx('e7e0cf'), hx('b07ab0')],
    skin=hx('d8b090'), hair=hx('2e2a2a'),
    cloth=[hx('3f5f8f'), hx('b9473f'), hx('e2d6b8'), hx('4d7a5a'), hx('7b6a9a'), hx('d9a441'), hx('5d5d66'), hx('c9826a'), hx('2f4858')],
    pants=[hx('34374a'), hx('4b4038'), hx('5a6472'), hx('2c2c30')],
    roofgreen=hx('3f7a5c'), roofgold=hx('d9a441'), templered=hx('a8352d'), stone=hx('bfb3a2'),
    steel=hx('b7bcc2'), curry=hx('d99a2b'), clay=hx('9a5a3a'), ember=hx('ff8a3a'), stage=hx('9e2a2a'),
    board=[hx('f1e3c0'), hx('c8443a'), hx('2f5d8a'), hx('e8b64a'), hx('3f7a5c')],
)

# ---------------- mesh helpers ----------------
def boxes_obj(name, boxes, mats, coll=INK, loc=(0, 0, 0)):
    """one object from many boxes: (cx,cy,cz, sx,sy,sz, mat_index[, rot_z])"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for b in boxes:
        cx, cy, cz, sx, sy, sz, mi = b[:7]; rz = b[7] if len(b) > 7 else 0
        res = bmesh.ops.create_cube(bm, size=1.0)
        vs = res['verts']
        for v in vs:
            x, y, z = v.co.x * sx, v.co.y * sy, v.co.z * sz
            if rz: x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
            v.co = Vector((x + cx, y + cy, z + cz))
        fs = {f for v in vs for f in v.link_faces}
        for f in fs: f.material_index = mi
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = loc
    for mt in mats: me.materials.append(mt)
    coll.objects.link(ob); return ob

def prim(kind, name, loc, scale, mat, coll=INK, rot=(0, 0, 0), seg=10, parent=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    if kind == 'cyl': bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=1, radius2=1, depth=2)
    elif kind == 'cone': bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=1, radius2=0.0001, depth=2)
    elif kind == 'torso': bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=0.8, radius2=1, depth=2)
    elif kind == 'frustum': bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=1, radius2=0.6, depth=2)
    elif kind == 'sph': bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(4, seg // 2 + 1), radius=1)
    elif kind == 'ico': bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
    elif kind == 'box': bmesh.ops.create_cube(bm, size=2)
    elif kind == 'plane':
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = kind in ('sph', 'cyl', 'frustum', 'cone', 'torso')
    ob = bpy.data.objects.new(name, me); ob.location = loc; ob.scale = scale; ob.rotation_euler = rot
    me.materials.append(mat); coll.objects.link(ob)
    if parent: ob.parent = parent
    return ob

def empty(name, loc=(0, 0, 0), parent=None, coll=INK):
    ob = bpy.data.objects.new(name, None); ob.location = loc; coll.objects.link(ob)
    if parent: ob.parent = parent
    return ob

def drv(ob, path, idx, expr):
    fc = ob.driver_add(path, idx) if idx is not None else ob.driver_add(path)
    fc.driver.type = 'SCRIPTED'; fc.driver.expression = expr
    return fc

def text(name, body, loc, size, mat, rot=(math.radians(90), 0, 0), coll=INK):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size
    cu.font = FONT; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu); ob.location = loc; ob.rotation_euler = rot
    cu.materials.append(mat); coll.objects.link(ob); return ob

FONT = bpy.data.fonts.load(ZH_FONT)


# ---------------- ground: paving slabs + baked warm light pools under every bulb string ----------------
import numpy as np
GX0, GX1, GY0, GY1, GRES = -60.0, 60.0, -90.0, 130.0, 0.2
GW, GH = int((GX1 - GX0) / GRES), int((GY1 - GY0) / GRES)
POOLS = []          # (x, y, sigma_x, sigma_y, strength) filled by stalls / lamps, baked at the end

def ground_mat(name, base, slab=(0.9, 0.45), mortar=0.72, shadow=False):
    if name in _mats: return _mats[name]
    mt = bpy.data.materials.new(name); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear()
    g = n.nodes.new('ShaderNodeNewGeometry')
    # pool lookup in world xy
    mp = n.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Location'].default_value = (-GX0 / (GX1 - GX0), -GY0 / (GY1 - GY0), 0)
    mp.inputs['Scale'].default_value = (1 / (GX1 - GX0), 1 / (GY1 - GY0), 1)
    im = n.nodes.new('ShaderNodeTexImage'); im.image = POOL_IMG; im.interpolation = 'Linear'; im.extension = 'EXTEND'
    n.links.new(g.outputs['Position'], mp.inputs['Vector']); n.links.new(mp.outputs['Vector'], im.inputs['Vector'])
    # paving slabs
    br = n.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = slab[0]; br.inputs['Row Height'].default_value = slab[1]
    br.inputs['Mortar Size'].default_value = 0.014; br.inputs['Mortar Smooth'].default_value = 0.3
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.93, 0.93, 0.95, 1)
    br.inputs['Mortar'].default_value = (mortar, mortar, mortar, 1); br.offset = 0.5; br.squash = 1.0
    n.links.new(g.outputs['Position'], br.inputs['Vector'])
    nz = n.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; nz.inputs['Detail'].default_value = 4
    n.links.new(g.outputs['Position'], nz.inputs['Vector'])
    # colour = base * slabs * (night + pool * warm)
    m1 = n.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs['Factor'].default_value = 1
    m1.inputs['A'].default_value = tuple(base) + (1,)
    n.links.new(br.outputs['Color'], m1.inputs['B'])
    pw = n.nodes.new('ShaderNodeMix'); pw.data_type = 'RGBA'; pw.blend_type = 'MIX'
    pw.inputs['A'].default_value = (1.0, 0.985, 0.955, 1); pw.inputs['B'].default_value = (1.55, 1.12, 0.66, 1)
    cl = n.nodes.new('ShaderNodeMath'); cl.operation = 'MINIMUM'; cl.inputs[1].default_value = 1.0
    n.links.new(im.outputs['Color'], cl.inputs[0]); n.links.new(cl.outputs[0], pw.inputs['Factor'])
    m2 = n.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs['Factor'].default_value = 1
    n.links.new(m1.outputs['Result'], m2.inputs['A']); n.links.new(pw.outputs['Result'], m2.inputs['B'])
    m3 = n.nodes.new('ShaderNodeMix'); m3.data_type = 'RGBA'; m3.blend_type = 'MULTIPLY'; m3.inputs['Factor'].default_value = 0.12
    n.links.new(m2.outputs['Result'], m3.inputs['A']); n.links.new(nz.outputs['Fac'], m3.inputs['B'])
    last = m3.outputs['Result']
    if shadow:     # soft contact shadow: darker in the middle of the disc, exactly the ground colour at its rim
        tco = n.nodes.new('ShaderNodeTexCoord'); ln = n.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
        sm = n.nodes.new('ShaderNodeMapRange'); sm.interpolation_type = 'SMOOTHSTEP'
        sm.inputs['From Min'].default_value = 0.15; sm.inputs['From Max'].default_value = 1.0
        sm.inputs['To Min'].default_value = 0.42; sm.inputs['To Max'].default_value = 1.0
        n.links.new(tco.outputs['Object'], ln.inputs[0]); n.links.new(ln.outputs['Value'], sm.inputs['Value'])
        m4 = n.nodes.new('ShaderNodeMix'); m4.data_type = 'RGBA'; m4.blend_type = 'MULTIPLY'; m4.inputs['Factor'].default_value = 1
        n.links.new(last, m4.inputs['A']); n.links.new(sm.outputs['Result'], m4.inputs['B']); last = m4.outputs['Result']
    em = n.nodes.new('ShaderNodeEmission'); o = n.nodes.new('ShaderNodeOutputMaterial')
    n.links.new(last, em.inputs['Color']); n.links.new(em.outputs[0], o.inputs['Surface'])
    _mats[name] = mt; return mt

# =====================================================================================
# STREET (y along Fuk Wing Street, x across): road x -3.6..3.6, pavements to x +-6.0, tenement facades at x = +-6.0
#   Tim Ho Wan (G/F + M/F, Ka Wui Building, 9-11 Fuk Wing Street) on the right side, shopfront y 22..30, queue along y 30..40
# DINING ROOM (x offset IX = 200): two-floor dim sum shop, square tables with bamboo steamers, cashier counter at the front
# plate frames 0..524 at 30 fps: S1 street dolly to the shop 0-109, S2 shopfront sign + queue 110-219, S3 cashier: pay by card 220-309,
#   S4 table close-up: baked BBQ pork buns, har gow, beef balls 310-444, S5 dining room at 3 pm (weekday afternoon, empty seats) 445-524
# =====================================================================================
GROUND = bpy.data.collections.new('Ground'); sc.collection.children.link(GROUND)
ROAD_C = hx('7d7a7e'); WALK_C = hx('c9c0b2'); FLOOR_C = hx('d9cdb8')
boxes_obj('road', [(0, 40, -0.05, 7.2, 200, 0.1, 0)], [ground_mat('asphalt', ROAD_C, slab=(3.0, 3.0), mortar=0.96)], coll=GROUND)
boxes_obj('walks', [(sx * 4.8, 40, 0.06, 2.4, 200, 0.12, 0) for sx in (-1, 1)], [ground_mat('walk', WALK_C, slab=(0.4, 0.4), mortar=0.8)], coll=GROUND)
boxes_obj('kerbs', [(sx * 3.62, 40, 0.07, 0.12, 200, 0.14, 0) for sx in (-1, 1)] +
          [(0, 40 + k * 6.0, 0.002, 0.14, 3.0, 0.006, 1) for k in range(-9, 14)],
          [toon('kerb', hx('d8d2c6')), toon('roadline', hx('f2efe6'), lit=0.4)])
SHADOW_M = None
def contact_shadow(name, parent, rx=0.42, ry=0.32, z=0.012, loc=(0, 0, 0)):
    global SHADOW_M
    if SHADOW_M is None: SHADOW_M = ground_mat('shadow', WALK_C, slab=(0.4, 0.4), mortar=0.8, shadow=True)
    return prim('cyl', name, (loc[0], loc[1], z), (rx, ry, 0.002), SHADOW_M, coll=GROUND, seg=16, parent=parent)

WHITE = toon('trimwhite', hx('f4efe4'), lit=0.4); CREAM = toon('cream', hx('efe3cb'))
GOLD = toon('gold', hx('d9a441'), warm=0.5); DKGREEN = toon('dkgreen', hx('2f5e4a')); GLASSD = toon('shopglass', hx('7f98a2'))
STEEL = toon('steel', hx('b7bcc2')); DARK = toon('dark', hx('3a3640')); SHUTTER = toon('shutter', hx('a9aaa6'))
TENE = [hx('d9c3a0'), hx('c9b59a'), hx('e2cfae'), hx('b9a48c'), hx('d6b79a'), hx('a8b4a6'), hx('c4a28a'), hx('cfc6b6'), hx('b8c4c8')]
INK_M = glow('signink', (0.12, 0.11, 0.12)); RED_INK = glow('redink', (0.72, 0.13, 0.12))

# ---------------- tenement blocks: 6-9 storeys, balconies, window grid, AC boxes, laundry poles, ground-floor shops ----------------
SHOPSIGN = [('玩具', 'TOYS'), ('文具', 'STATIONERY'), ('批發', 'WHOLESALE'), ('派對用品', 'PARTY'), ('模型', 'MODELS'), ('精品', 'GIFTS'),
            ('茶餐廳', 'CAFE'), ('藥房', 'PHARMACY'), ('五金', 'HARDWARE'), ('涼茶', 'HERBAL TEA')]
GOODS_C = P['goods']
def tenement(side, y0, L, floors, seed, shop=True):
    rr = random.Random(seed); col = TENE[seed % len(TENE)]
    fx = side * 6.0; H = 3.9 + floors * 2.9
    wall = toon(f'ten{seed % len(TENE)}', col)
    bx = [(side * 12.0, y0 + L / 2, H / 2, 12.0, L - 0.08, H, 0)]
    bx += [(fx - side * 0.04, y0 + L / 2, 3.95, 0.3, L, 0.22, 1)]                 # ground-floor canopy slab
    ncol = max(2, int(L / 1.9))
    for f in range(floors):
        z = 3.9 + f * 2.9 + 1.5
        for k in range(ncol):
            wy = y0 + (k + 0.5) * L / ncol
            bx += [(fx - side * 0.03, wy, z, 0.1, L / ncol * 0.62, 1.35, 2)]          # window
            bx += [(fx - side * 0.07, wy, z, 0.05, 0.05, 1.35, 1)]                    # mullion
            if rr.random() < 0.35:                                                     # AC box
                bx += [(fx - side * 0.3, wy + rr.uniform(-0.4, 0.4), z - 0.95, 0.55, 0.7, 0.45, 3)]
        bx += [(fx - side * 0.02, y0 + L / 2, z - 1.25, 0.18, L, 0.14, 1)]           # floor band
        if f % 2 == 1 and rr.random() < 0.5:                                           # laundry pole with clothes
            bx += [(fx - side * 0.75, y0 + L / 2, z - 0.35, 1.5, 0.04, 0.04, 3)]
    bx += [(fx, y0 + L / 2, H + 0.6, 0.25, L, 1.2, 1)]                                # parapet
    if shop:
        bx += [(fx - side * 0.02, y0 + L / 2, 1.8, 0.08, L - 0.6, 3.0, 4)]             # shop opening (dark interior)
        bx += [(fx - side * 0.05, y0 + L / 2, 3.45, 0.12, L - 0.4, 0.55, 5)]           # rolled shutter box
    boxes_obj(f'ten{seed}', bx, [wall, WHITE, GLASSD, toon('acbox', hx('e8e4da')), toon('shopdark', hx('7a6c62')), SHUTTER])
    if shop:
        cn, en = SHOPSIGN[seed % len(SHOPSIGN)]
        bc = [hx('c8443a'), hx('2f5d8a'), hx('e8b64a'), hx('3f7a5c'), hx('f1e3c0')][seed % 5]
        tc = INK_M if seed % 5 in (2, 4) else glow('signwhite', (0.97, 0.96, 0.92))
        # painted shop board above the shutter (no neon), and goods spilling onto the pavement
        boxes_obj(f'tb{seed}', [(fx - side * 0.12, y0 + L / 2, 4.55, 0.1, L - 0.6, 0.9, 0)], [toon(f'tbc{seed % 5}', bc, lit=0.3)])
        text(f'tbz{seed}', cn, (fx - side * 0.19, y0 + L / 2, 4.62), 0.62, tc, rot=(math.radians(90), 0, math.radians(-90 * side)))
        # projecting vertical board facing down the street (readable from the camera at -y)
        vy = y0 + 0.6
        boxes_obj(f'vb{seed}', [(fx - side * 1.2, vy, 7.6, 1.7, 0.12, 3.2, 0), (fx - side * 0.2, vy, 7.6, 0.4, 0.08, 0.08, 1)],
                  [toon(f'vbc{seed % 5}', bc, lit=0.3), STEEL])
        text(f'vbz{seed}', '\n'.join(cn[:3]), (fx - side * 1.2, vy - 0.08, 7.6), 0.72, tc)
        gx = []
        for k in range(int(L / 0.7)):
            gy = y0 + 0.5 + k * 0.7
            if rr.random() < 0.7:
                hgt = rr.uniform(0.3, 1.2)
                gx.append((fx - side * rr.uniform(0.5, 1.4), gy, hgt / 2 + 0.12, rr.uniform(0.35, 0.6), rr.uniform(0.35, 0.6), hgt, rr.randrange(6)))
        if gx and seed % len(SHOPSIGN) in (0, 1, 2, 3, 4, 5):
            boxes_obj(f'goods{seed}', gx, [toon(f'gd{i}', GOODS_C[i], mottle=0.15) for i in range(6)])
            hang = [(fx - side * 0.5, y0 + 0.6 + k * 0.55, 3.0, 0.08, 0.42, 0.55, rr.randrange(6)) for k in range(int(L / 0.55) - 1)]
            boxes_obj(f'hang{seed}', hang, [toon(f'gd{i}', GOODS_C[i], mottle=0.15) for i in range(6)])

THW_Y0, THW_Y1 = 22.0, 30.0
for side in (-1, 1):
    y = -30.0; si = 0
    while y < 110:
        L = R.uniform(5.5, 8.5)
        if side > 0 and y < THW_Y1 and y + L > THW_Y0:      # leave the Tim Ho Wan frontage for its own building
            L = THW_Y0 - y
            if L > 1.5: tenement(side, y, L, R.choice([6, 7, 8]), 40 + si + (0 if side < 0 else 100), shop=L > 4)
            y = THW_Y1; si += 1; continue
        tenement(side, y, L, R.choice([6, 7, 8, 9]), 40 + si + (0 if side < 0 else 100)); si += 1
        y += L
# far end of the street: the block across the T-junction closes the view; hills of Kowloon behind
boxes_obj('endblock', [(0, 118, 14, 40, 10, 28, 0)], [toon('ten2', TENE[2])])
for k in range(7):
    s_ = R.uniform(60, 90)
    prim('ico', f'hill{k}', (-160 + k * 55, 320, -s_ * 0.3), (s_ * 1.3, s_, s_ * 0.6), toon(f'hill{k % 3}', [hx('7f9a80'), hx('8aa88a'), hx('6f8f74')][k % 3], mottle=0.12))

# ---------------- Tim Ho Wan: Ka Wui Building, G/F + M/F shopfront, 9-11 Fuk Wing Street ----------------
TY = (THW_Y0 + THW_Y1) / 2; TL = THW_Y1 - THW_Y0; FX = 6.0
KAWUI = toon('kawui', hx('d8cdb8')); THW_FRAME = toon('thwframe', hx('f3ecdc'), lit=0.4)
THW_GREEN = toon('thwgreen', hx('2f6a4f')); THW_WOOD = toon('thwwood', hx('9a6a42'))
WARM_IN = toon('warmin', hx('f0d9a8'), lit=0.6)
bx = [(12.0, TY, 15.45, 12.0, TL, 23.1, 0)]                                             # Ka Wui Building block above the G/F
for f in range(7):
    z = 8.6 + f * 2.9
    for k in range(4):
        bx += [(FX - 0.03, THW_Y0 + (k + 0.5) * TL / 4, z, 0.1, 1.3, 1.35, 3)]
    bx += [(FX - 0.02, TY, z - 1.25, 0.18, TL, 0.14, 1)]
bx += [(FX - 0.08, THW_Y0 + 0.35 + k * (TL - 0.7) / 6, 2.0, 0.08, 0.1, 3.3, 1) for k in range(7)]   # glazing mullions
bx += [(FX - 0.05, TY, 5.9, 0.12, TL - 0.5, 1.6, 2)]                                     # M/F windows
bx += [(FX - 0.08, THW_Y0 + 0.35 + k * (TL - 0.7) / 8, 5.9, 0.08, 0.1, 1.6, 1) for k in range(9)]
bx += [(FX - 0.1, TY, 3.8, 0.2, TL, 0.2, 1), (FX - 0.1, TY, 6.85, 0.2, TL, 0.2, 1)]
boxes_obj('kawui', bx, [KAWUI, THW_FRAME, WARM_IN, GLASSD, toon('door', hx('e6c890'), lit=0.6)])
# the big signboard between G/F and M/F: 添好運點心專門店 + TIM HO WAN
boxes_obj('thw_board', [(FX - 0.25, TY, 4.75, 0.3, TL - 0.1, 1.75, 0), (FX - 0.42, TY, 4.75, 0.06, TL - 0.4, 1.52, 1)], [THW_FRAME, THW_GREEN])
text('thw_zh', '添好運點心專門店', (FX - 0.47, TY, 4.98), 0.92, glow('thwgold', (0.98, 0.86, 0.52)), rot=(math.radians(90), 0, math.radians(-90)))
text('thw_en', 'TIM HO WAN  THE DIM-SUM SPECIALISTS', (FX - 0.47, TY, 4.28), 0.34, glow('thwcream', (0.97, 0.95, 0.88)), rot=(math.radians(90), 0, math.radians(-90)))
# vertical blade sign at the corner, readable down the street from both ways
boxes_obj('thw_blade', [(FX - 1.3, THW_Y0 + 0.4, 8.6, 1.9, 0.16, 4.6, 0), (FX - 1.3, THW_Y0 + 0.4, 8.6, 1.7, 0.2, 4.4, 1), (FX - 0.25, THW_Y0 + 0.4, 8.6, 0.5, 0.1, 0.1, 2)],
          [THW_FRAME, THW_GREEN, STEEL])
for fy, rz in ((-1, 0), (1, 180)):
    text(f'thw_bz{fy}', '添\n好\n運', (FX - 1.3, THW_Y0 + 0.4 + fy * 0.11, 8.75), 1.15, glow('thwgold', (0.98, 0.86, 0.52)), rot=(math.radians(90), 0, math.radians(rz)))
    text(f'thw_be{fy}', 'DIM SUM', (FX - 1.3, THW_Y0 + 0.4 + fy * 0.11, 6.7), 0.3, glow('thwcream', (0.97, 0.95, 0.88)), rot=(math.radians(90), 0, math.radians(rz)))
# street number plate and a standing menu board at the door
boxes_obj('thw_num', [(FX - 0.1, THW_Y1 - 0.3, 3.2, 0.06, 0.5, 0.3, 0)], [toon('numplate', hx('f6f1e6'), lit=0.5)])
text('thw_numt', '9-11', (FX - 0.14, THW_Y1 - 0.3, 3.2), 0.18, INK_M, rot=(math.radians(90), 0, math.radians(-90)))
boxes_obj('thw_menu', [(FX - 1.2, THW_Y1 - 2.6, 0.75, 0.06, 0.7, 1.1, 0), (FX - 1.15, THW_Y1 - 2.6, 0.75, 0.04, 0.6, 0.9, 1), (FX - 1.0, THW_Y1 - 2.6, 0.38, 0.4, 0.06, 0.76, 2)],
          [THW_WOOD, toon('menupaper', hx('f6efdc'), lit=0.5), THW_WOOD])
text('thw_menut', '點心\n即叫即蒸', (FX - 1.25, THW_Y1 - 2.6, 0.85), 0.14, glow('greenink', (0.14, 0.36, 0.26)), rot=(math.radians(90), 0, math.radians(-90)))
# queue rail posts along the pavement
boxes_obj('qposts', [(FX - 1.9, THW_Y1 + 0.5 + k * 2.2, 0.5, 0.06, 0.06, 1.0, 0) for k in range(5)] +
          [(FX - 1.9, THW_Y1 + 1.6 + k * 2.2, 0.92, 0.03, 2.2, 0.06, 1) for k in range(4)], [STEEL, toon('qtape', hx('2f6a4f'))])
# street lamps, bollards, a red taxi parked and one moving down the street
for yy in range(-9, 110, 22):
    for sx in (-1, 1):
        prim('cyl', f'lp{yy}{sx}', (sx * 3.85, yy, 4.0), (0.07, 0.07, 4.0), toon('lamppole', hx('8a8f94')), seg=8)
        prim('box', f'lph{yy}{sx}', (sx * 3.2, yy, 7.9), (0.6, 0.14, 0.08), toon('lamppole', hx('8a8f94')))
def taxi(name, x, y, rz=0.0):
    t = empty(name, (x, y, 0))
    boxes_obj(name + '_b', [(0, 0, 0.62, 1.7, 4.4, 0.75, 0), (0, -0.2, 1.25, 1.55, 2.4, 0.55, 1), (0, -0.2, 1.25, 1.6, 2.2, 0.42, 2), (0, -0.2, 1.62, 0.5, 0.3, 0.16, 3),
                              (0, 2.21, 0.6, 1.3, 0.04, 0.2, 4), (0, -2.21, 0.65, 1.3, 0.04, 0.2, 5)],
              [toon('taxired', hx('c8323a')), toon('taxicream', hx('efe3cb')), toon('taxiwin', hx('3e5266')), toon('taxisign', hx('f6f1e6'), lit=0.5), toon('headl', hx('f6f1e6'), lit=0.6), toon('taill', hx('b02020'))]).parent = t
    for dx in (-0.82, 0.82):
        for dy in (-1.4, 1.4):
            prim('cyl', f'{name}_w{dx}{dy}', (dx, dy, 0.33), (0.33, 0.33, 0.12), toon('tyre', hx('2a2626')), rot=(0, math.pi / 2, 0), parent=t, seg=12)
    t.rotation_euler = (0, 0, rz); return t
taxi('taxi1', 2.4, 62.0)
tx2 = taxi('taxi2', -1.8, 0.0, math.pi)
drv(tx2, 'location', 1, '90-((frame*0.16)%140)')

# =====================================================================================
# DINING ROOM (inside, x around IX)
# =====================================================================================
IX = 200.0
FLOOR = ground_mat('tilefloor', FLOOR_C, slab=(0.6, 0.6), mortar=0.86)
boxes_obj('in_floor', [(IX, 0, -0.05, 16, 14, 0.1, 0)], [FLOOR], coll=GROUND)
INWALL = toon('inwall', hx('efe2c8')); INWOOD = toon('inwood', hx('a87a52')); INGREEN = toon('ingreen', hx('3a6e55'))
boxes_obj('in_room', [(IX, 7.0, 1.9, 16, 0.3, 3.8, 0), (IX - 8.0, 0, 1.9, 0.3, 14, 3.8, 0), (IX + 8.0, 0, 1.9, 0.3, 14, 3.8, 0), (IX, -7.0, 1.9, 16, 0.3, 3.8, 0),
                      (IX, 0, 3.85, 16.4, 14.4, 0.12, 1),
                      (IX, 6.82, 0.55, 15.8, 0.06, 1.1, 2), (IX - 7.82, 0, 0.55, 0.06, 13.8, 1.1, 2), (IX + 7.82, 0, 0.55, 0.06, 13.8, 1.1, 2),
                      (IX, 6.8, 2.6, 15.6, 0.05, 0.12, 3), (IX - 7.8, 0, 2.6, 0.05, 13.6, 0.12, 3)],
         [INWALL, toon('ceiling', hx('f6f0e2'), lit=0.5), INWOOD, INGREEN])
# ceiling lights (flat panels), wall menu boards with the dish names, the wall clock at 3 o'clock
for x in (-5, 0, 5):
    for y_ in (-4, 0, 4):
        prim('box', f'cl{x}{y_}', (IX + x, y_, 3.77), (0.32, 0.32, 0.02), glow('panel', (1.0, 0.97, 0.9), 1.0), coll=NOINK)
MB = toon('menuboard', hx('2f5e4a'))
boxes_obj('in_menuboards', [(IX - 4.0 + k * 3.0, 6.8, 2.05, 2.6, 0.06, 0.95, 0) for k in range(3)], [MB])
for k, (zh, en) in enumerate((('酥皮焗叉燒包', 'BAKED BBQ PORK BUNS'), ('晶瑩鮮蝦餃', 'SHRIMP DUMPLINGS'), ('陳皮牛肉球', 'BEEF BALLS'))):
    text(f'mbz{k}', zh, (IX - 4.0 + k * 3.0, 6.75, 2.2), 0.36, glow('thwgold', (0.98, 0.86, 0.52)))
    text(f'mbe{k}', en, (IX - 4.0 + k * 3.0, 6.75, 1.8), 0.15, glow('thwcream', (0.97, 0.95, 0.88)))
prim('cyl', 'clock', (IX + 5.2, 6.8, 2.85), (0.42, 0.42, 0.04), WHITE, rot=(math.pi / 2, 0, 0), seg=24)
prim('cyl', 'clockrim', (IX + 5.2, 6.83, 2.85), (0.47, 0.47, 0.03), INWOOD, rot=(math.pi / 2, 0, 0), seg=24)
ch = prim('box', 'clockh', (IX + 5.2 + 0.13, 6.74, 2.85), (0.13, 0.01, 0.025), toon('clockink', hx('2a2626')))
cm_ = prim('box', 'clockm', (IX + 5.2, 6.74, 2.85 + 0.17), (0.018, 0.01, 0.18), toon('clockink', hx('2a2626')))
for o_ in (ch, cm_): o_['same_idx'] = 'clock'
for k in range(12):
    a = k / 12 * 2 * math.pi
    o = prim('box', f'clt{k}', (IX + 5.2 + math.sin(a) * 0.36, 6.745, 2.85 + math.cos(a) * 0.36), (0.012, 0.008, 0.035), toon('clockink', hx('2a2626')), rot=(0, a, 0))
    o['same_idx'] = 'clock'
# mezzanine stair (two floors) at the back-left
boxes_obj('in_stair', [(IX - 6.6, 3.2 + k * 0.32, 0.1 + k * 0.2, 1.4, 0.32, 0.2 + k * 0.4, 0) for k in range(10)] + [(IX - 5.85, 4.6, 1.6, 0.05, 3.4, 0.06, 1)],
          [INWOOD, STEEL])
# dim sum: bamboo steamer, baked BBQ pork buns, har gow, beef balls, tea
BAMBOO = toon('bamboo', hx('c9a46a')); BAMBOO2 = toon('bamboo2', hx('a8844e'))
BUN = toon('bun', hx('e2a948'), warm=0.6); BUNTOP = toon('buntop', hx('f0c870'), warm=0.6)
HARGOW = toon('hargow', hx('f4f0ea'), lit=0.5); HGPINK = toon('hgpink', hx('efc2b0'))
BEEF = toon('beef', hx('8a5a44')); CRESS = toon('cress', hx('6f9a50'))
PLATE = toon('plate', hx('f7f5ef'), lit=0.5); TEA = toon('teapot', hx('e9e4da'), lit=0.4); TEAL = toon('tea', hx('a8743a'))
def steamer(nm, x, y, kind, z=0.8):
    prim('cyl', nm, (x, y, z + 0.06), (0.17, 0.17, 0.06), BAMBOO, seg=18)
    prim('cyl', nm + '_r', (x, y, z + 0.125), (0.172, 0.172, 0.008), BAMBOO2, seg=18)
    if kind == 'hargow':
        for k in range(4):
            a = k / 4 * 2 * math.pi + 0.4
            o = prim('sph', f'{nm}_hg{k}', (x + math.cos(a) * 0.075, y + math.sin(a) * 0.075, z + 0.15), (0.058, 0.046, 0.045), HARGOW, seg=10)
            o2 = prim('sph', f'{nm}_hgp{k}', (x + math.cos(a) * 0.075, y + math.sin(a) * 0.075, z + 0.185), (0.022, 0.018, 0.012), HGPINK, seg=8)
            o2['same_idx'] = f'{nm}_hg{k}'
    elif kind == 'beef':
        prim('cyl', nm + '_cr', (x, y, z + 0.12), (0.14, 0.14, 0.01), CRESS, seg=14)
        for k in range(3):
            a = k / 3 * 2 * math.pi
            prim('sph', f'{nm}_bf{k}', (x + math.cos(a) * 0.065, y + math.sin(a) * 0.065, z + 0.17), (0.05, 0.05, 0.045), BEEF, seg=10)
def buns(nm, x, y, z=0.8):
    prim('cyl', nm, (x, y, z + 0.01), (0.17, 0.17, 0.012), PLATE, seg=20)
    for k in range(3):
        a = k / 3 * 2 * math.pi + 0.3
        o = prim('sph', f'{nm}_b{k}', (x + math.cos(a) * 0.07, y + math.sin(a) * 0.07, z + 0.05), (0.06, 0.06, 0.042), BUN, seg=12)
        o2 = prim('sph', f'{nm}_bt{k}', (x + math.cos(a) * 0.07, y + math.sin(a) * 0.07, z + 0.07), (0.05, 0.05, 0.026), BUNTOP, seg=12)
        o2['same_idx'] = f'{nm}_b{k}'
def table(k, x, y):
    boxes_obj(f'tb{k}', [(x, y, 0.765, 0.95, 0.95, 0.03, 0), (x, y, 0.38, 0.08, 0.08, 0.75, 1)], [toon('tabletop', hx('f2eee6'), lit=0.4), STEEL])
    rr = random.Random(900 + k)
    steamer(f'st{k}a', x - 0.2, y + 0.18, 'hargow'); buns(f'bn{k}', x + 0.2, y + 0.18)
    steamer(f'st{k}b', x - 0.18, y - 0.2, 'beef')
    prim('sph', f'tp{k}', (x + 0.36, y - 0.3, 0.84), (0.06, 0.06, 0.05), TEA, seg=10)
    for c_ in range(2):
        prim('cyl', f'cup{k}{c_}', (x + 0.05 + c_ * 0.12, y - 0.32, 0.81), (0.03, 0.03, 0.03), TEA, seg=10)
    for sd_ in (-1, 1):
        boxes_obj(f'stool{k}{sd_}', [(x + sd_ * 0.75, y, 0.44, 0.4, 0.4, 0.05, 0), (x + sd_ * 0.75, y, 0.22, 0.05, 0.05, 0.44, 1)], [INWOOD, STEEL])
TABLES = [(-4.5, -3.5), (-1.5, -3.5), (1.5, -3.5), (4.5, -3.5), (-4.5, 0.2), (-1.5, 0.2), (1.5, 0.2), (4.5, 0.2), (-1.5, 3.6), (1.5, 3.6), (4.5, 3.6)]
for k, (x, y_) in enumerate(TABLES): table(k, IX + x, y_)
# cashier counter at the front (y -6), card terminal and receipt roll
boxes_obj('cashier', [(IX + 5.0, -5.8, 0.55, 2.6, 0.7, 1.1, 0), (IX + 5.0, -5.8, 1.12, 2.7, 0.8, 0.05, 1), (IX + 5.0, -5.45, 0.55, 2.6, 0.02, 0.9, 2)],
          [INWOOD, toon('countertop', hx('f2eee6'), lit=0.4), INGREEN])
boxes_obj('terminal', [(IX + 4.6, -5.75, 1.2, 0.1, 0.18, 0.09, 0), (IX + 4.6, -5.8, 1.255, 0.07, 0.1, 0.01, 1)], [DARK, toon('termscreen', hx('9fc8d8'), lit=0.6)])
text('cash_zh', '收銀 CASHIER', (IX + 5.0, -5.43, 0.6), 0.16, glow('thwcream', (0.97, 0.95, 0.88)), rot=(math.radians(90), 0, math.radians(180)))

# ---------------- Tim Ho Wan G/F seen through the open shopfront: tables, steamers and diners inside ----------------
boxes_obj('gf_floor', [(FX + 2.3, TY, 0.0, 4.6, TL, 0.04, 0)], [FLOOR], coll=GROUND)
boxes_obj('gf_room', [(FX + 4.7, TY, 1.95, 0.2, TL, 3.9, 0), (FX + 2.3, TY, 3.78, 4.6, TL, 0.08, 1), (FX + 4.58, TY, 0.5, 0.04, TL - 0.2, 1.0, 2),
                      (FX + 4.57, TY, 2.4, 0.04, TL - 1.0, 0.8, 3)],
          [INWALL, toon('ceiling', hx('f6f0e2'), lit=0.5), INWOOD, MB])
text('gf_mb', '酥皮焗叉燒包   晶瑩鮮蝦餃   陳皮牛肉球', (FX + 4.54, TY, 2.4), 0.3, glow('thwgold', (0.98, 0.86, 0.52)), rot=(math.radians(90), 0, math.radians(-90)))
GF_TABLES = [(FX + 1.4, 23.6), (FX + 1.4, 26.2), (FX + 3.2, 23.6), (FX + 3.2, 26.2), (FX + 3.2, 28.6)]
for k, (x, y_) in enumerate(GF_TABLES): table(100 + k, x, y_)
# ---------------- people: real proportions (head ~1/7.5 of height), necks, shoulders, hair, varied clothes ----------------
HAIRS = ['short', 'short', 'pony', 'cap', 'long', 'short', 'bun']
TOPS = ['tee', 'tee', 'jacket', 'shirt', 'tee', 'jacket']
SKINS = [hx('d8b090'), hx('c99a78'), hx('e0bc9c'), hx('b98a68')]
FACE_INK = None
def ik2(Y, Z, l1, l2):
    """2-bone planar IK in the (forward Y, up Z) plane from the shoulder; returns (upper angle, forearm relative angle)
    where angle 0 = hanging straight down and positive = swung forward/up."""
    d = min(math.hypot(Y, Z), l1 + l2 - 1e-4)
    a_t = math.atan2(Y, -Z)                          # angle of target from 'down'
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); b = math.acos(max(-1, min(1, c)))
    a1 = a_t - b                                       # elbow stays low/behind, like a real reach
    c2 = (l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2); e = math.pi - math.acos(max(-1, min(1, c2)))
    return a1, e

def person(name, cloth, pants, scale=1.0, walk=True, speed=1.25, phase=0.0, sit=False, coll=INK, hair=None, top=None,
           face=False, bag=None, pause=0.0, skin=None, rr=None, seat=0.45, shadow=True, hair_col=None):
    global FACE_INK
    rr = rr or random.Random(sum(ord(c_) * (k_ + 1) for k_, c_ in enumerate(name)))
    hair = hair or rr.choice(HAIRS); top = top or rr.choice(TOPS)
    if bag is None: bag = rr.choice([None, None, 'strap', 'back'])
    root = empty(name)
    s = scale
    sk = toon(f'skin{SKINS.index(skin) if skin in SKINS else 0}', skin or rr.choice(SKINS))
    hr = toon('hair', P['hair']) if hair_col is None else toon('hairg%d' % int(hair_col[0] * 255), hair_col); ct = toon(f'c_{cloth}', cloth); pt = toon(f'p_{pants}', pants)
    dk = toon(f'cd_{cloth}', tuple(c_ * 0.62 for c_ in cloth))
    # torso (wider at the shoulders), pelvis, neck, head
    prim('torso', name + '_torso', (0, 0, 1.17 * s), (0.18 * s, 0.105 * s, 0.25 * s), ct, parent=root, seg=10)
    prim('sph', name + '_shl', (0, 0, 1.385 * s), (0.2 * s, 0.11 * s, 0.05 * s), ct, parent=root, seg=10)
    prim('frustum', name + '_pelvis', (0, 0, 0.95 * s), (0.155 * s, 0.1 * s, 0.07 * s), pt, parent=root, seg=10, rot=(math.pi, 0, 0))
    prim('cyl', name + '_neck', (0, 0, 1.45 * s), (0.045 * s, 0.045 * s, 0.05 * s), sk, parent=root, seg=8)
    hd = empty(name + '_hd', (0, 0, 1.49 * s), parent=root)
    prim('sph', name + '_head', (0, 0.008 * s, 0.1 * s), (0.088 * s, 0.098 * s, 0.112 * s), sk, parent=hd, seg=12)
    if hair in ('short', 'pony', 'long', 'bun'):
        prim('sph', name + '_hair', (0, -0.012 * s, 0.135 * s), (0.094 * s, 0.1 * s, 0.09 * s), hr, parent=hd, seg=12)
    if hair == 'pony':
        prim('sph', name + '_pony', (0, -0.11 * s, 0.09 * s), (0.035 * s, 0.05 * s, 0.09 * s), hr, parent=hd, seg=8, rot=(0.5, 0, 0))
    if hair == 'bun':
        prim('sph', name + '_bun', (0, -0.08 * s, 0.2 * s), (0.045 * s, 0.045 * s, 0.045 * s), hr, parent=hd, seg=8)
    if hair == 'long':
        prim('box', name + '_long', (0, -0.06 * s, 0.0), (0.09 * s, 0.04 * s, 0.12 * s), hr, parent=hd)
    if hair == 'cap':
        cc = toon(f'cap{rr.randrange(3)}', [hx('c8443a'), hx('2f4858'), hx('e9e4d8')][rr.randrange(3)])
        prim('sph', name + '_cap', (0, -0.005 * s, 0.14 * s), (0.096 * s, 0.103 * s, 0.075 * s), cc, parent=hd, seg=12)
        prim('box', name + '_brim', (0, 0.1 * s, 0.135 * s), (0.07 * s, 0.05 * s, 0.008 * s), cc, parent=hd)
    if face:
        if FACE_INK is None: FACE_INK = glow('faceink', (0.16, 0.10, 0.07))
        for sd_ in (-1, 1):
            prim('box', name + f'_eye{sd_}', (sd_ * 0.032 * s, 0.1 * s, 0.115 * s), (0.016 * s, 0.006 * s, 0.004 * s), FACE_INK, parent=hd)
        prim('box', name + '_nose', (0.006 * s, 0.108 * s, 0.085 * s), (0.004 * s, 0.006 * s, 0.022 * s), FACE_INK, parent=hd)
        prim('box', name + '_mouth', (0, 0.098 * s, 0.045 * s), (0.018 * s, 0.006 * s, 0.003 * s), FACE_INK, parent=hd)
    if top == 'jacket':     # open front: darker lapel strip + zip line
        prim('box', name + '_zip', (0, 0.1 * s, 1.17 * s), (0.035 * s, 0.012 * s, 0.24 * s), toon('tee0', hx('e9e4d8')), parent=root)
    if top == 'shirt':
        prim('box', name + '_collar', (0, 0.075 * s, 1.41 * s), (0.07 * s, 0.03 * s, 0.025 * s), dk, parent=root)
    if bag == 'strap':
        st = toon('strap', hx('3a2a22'))
        prim('box', name + '_strap', (0, 0.108 * s, 1.2 * s), (0.016 * s, 0.006 * s, 0.27 * s), st, parent=root, rot=(0, 0.75, 0))
        prim('box', name + '_bag', (-0.19 * s, 0.03 * s, 0.98 * s), (0.04 * s, 0.11 * s, 0.09 * s), st, parent=root)
    if bag == 'back':
        prim('box', name + '_pack', (0, -0.15 * s, 1.18 * s), (0.13 * s, 0.06 * s, 0.17 * s), toon(f'pack{rr.randrange(3)}', [hx('2f4858'), hx('4d7a5a'), hx('3a3a40')][rr.randrange(3)]), parent=root)
    hips, arms = [], []
    arm_lo = sk if top == 'tee' else ct
    for sd_ in (-1, 1):
        hip = empty(name + f'_hip{sd_}', (sd_ * 0.085 * s, 0, 0.93 * s), parent=root)
        prim('cyl', name + f'_thigh{sd_}', (0, 0, -0.215 * s), (0.062 * s, 0.066 * s, 0.215 * s), pt, parent=hip, seg=8)
        kn = empty(name + f'_kn{sd_}', (0, 0, -0.44 * s), parent=hip)
        prim('cyl', name + f'_shin{sd_}', (0, 0, -0.2 * s), (0.048 * s, 0.05 * s, 0.21 * s), pt, parent=kn, seg=8)
        prim('box', name + f'_shoe{sd_}', (0, 0.045 * s, -0.43 * s), (0.048 * s, 0.11 * s, 0.032 * s), toon('shoe', hx('2a2626')), parent=kn)
        sh = empty(name + f'_sh{sd_}', (sd_ * 0.205 * s, 0, 1.38 * s), parent=root)
        prim('cyl', name + f'_arm{sd_}', (0, 0, -0.14 * s), (0.045 * s, 0.045 * s, 0.145 * s), ct, parent=sh, seg=8)
        el = empty(name + f'_el{sd_}', (0, 0, -0.29 * s), parent=sh)
        prim('cyl', name + f'_fore{sd_}', (0, 0, -0.125 * s), (0.036 * s, 0.036 * s, 0.13 * s), arm_lo, parent=el, seg=8)
        prim('sph', name + f'_hand{sd_}', (0, 0.008 * s, -0.29 * s), (0.032 * s, 0.045 * s, 0.06 * s), sk, parent=el, seg=8)
        hips.append((hip, kn, sd_)); arms.append((sh, el, sd_))
    if walk:
        w = 2 * math.pi * speed / (1.45 * s)            # gait cycle = 2 steps of ~0.72 m
        if pause > 0:   # stop-and-go browsing walk: speed factor 1 + a*cos(Ωt), gait phase integrates it
            Om = 2 * math.pi / rr.uniform(5, 9); ph2 = rr.uniform(0, 6)
            T = f'(frame/30+{pause:.2f}*sin(frame/30*{Om:.3f}+{ph2:.2f})/{Om:.3f})'
            amp = f'(0.25+0.75*(1+{pause:.2f}*cos(frame/30*{Om:.3f}+{ph2:.2f}))/{1 + pause:.2f})'
        else:
            T = '(frame/30)'; amp = '1'
        for hip, kn, sd_ in hips:
            p = f'({w:.3f}*{T}+{phase + (0 if sd_ < 0 else math.pi):.3f})'
            drv(hip, 'rotation_euler', 0, f'{amp}*0.40*sin({p})')
            drv(kn, 'rotation_euler', 0, f'-{amp}*(0.08+0.62*max(0,cos({p})))')
        for sh, el, sd_ in arms:
            p = f'({w:.3f}*{T}+{phase + (0 if sd_ < 0 else math.pi):.3f})'
            drv(sh, 'rotation_euler', 0, f'-{amp}*0.34*sin({p})')
            drv(sh, 'rotation_euler', 1, f'{-sd_ * 0.06:.3f}')
            drv(el, 'rotation_euler', 0, f'0.22+{amp}*0.18*max(0,-sin({p}))')
        drv(root, 'location', 2, f'{amp}*0.03*abs(sin({w:.3f}*{T}+{phase:.3f}))')
        drv(hd, 'rotation_euler', 0, f'0.05*sin(2*{w:.3f}*{T}+{phase + 0.6:.3f})')
        root['T'] = T     # walkers reuse the same time warp for their position
    else:
        for sh, el, sd_ in arms:
            sh.rotation_euler = (0.05, -sd_ * 0.06, 0); el.rotation_euler = (0.25, 0, 0)
        drv(hd, 'rotation_euler', 2, f'0.25*sin(frame*0.03+{phase:.2f})')
    if sit:
        for hip, kn, sd_ in hips:
            hip.rotation_euler = (1.5, 0, 0); kn.rotation_euler = (-1.5, 0, 0)
        root.location.z = seat + 0.07 * s - 0.93 * s
    if shadow and not sit:
        contact_shadow(name + '_shd', root, rx=0.32 * s, ry=0.26 * s, z=0.014)
    return root

BAGC = [hx('e9e4d8'), hx('c8443a'), hx('d9a441'), hx('4d7a5a')]
def carrier(nm, rr):
    """plastic carrier bag swinging from one hand"""
    el = bpy.data.objects[f'{nm}_el1']; c_ = rr.choice(BAGC)
    prim('box', f'{nm}_cbag', (0, 0.0, -0.42), (0.11, 0.05, 0.13), toon(f'cbag{BAGC.index(c_)}', c_), parent=el)
    prim('box', f'{nm}_cbagh', (0, 0.0, -0.31), (0.012, 0.012, 0.03), toon(f'cbag{BAGC.index(c_)}', c_), parent=el)
def phone(nm):
    """one forearm raised, looking at a phone"""
    sh = bpy.data.objects[f'{nm}_sh1']; el = bpy.data.objects[f'{nm}_el1']
    for o_ in (sh, el): o_.animation_data_clear()
    sh.rotation_euler = (0.35, 0, 0.1); el.rotation_euler = (1.55, 0, 0)
    prim('box', f'{nm}_phone', (0, 0.03, -0.29), (0.035, 0.008, 0.07), toon('phone', hx('26262c')), parent=el)
    hd = bpy.data.objects[f'{nm}_hd']; hd.animation_data_clear(); hd.rotation_euler = (0.35, 0, 0)

def walker(i, x, y0, direction, speed, lo, hi, pause=0.0):
    rr = random.Random(100 + i)
    p = person(f'w{i}', rr.choice(P['cloth']), rr.choice(P['pants']), scale=rr.uniform(0.93, 1.05), speed=speed,
               phase=rr.uniform(0, 6), pause=pause, rr=rr)
    span = hi - lo; T = p['T']
    Y = f'{lo:.2f}+(({y0 - lo:.2f}+{direction * speed:.3f}*{T})%{span:.2f})'
    dodge = f'-{x - 0.25:.2f}*exp(-(({Y})-{FY - 2.5:.2f})**2/2.2)' if x > 0.25 else ''      # step round the S3 camera (behind it)
    drv(p, 'location', 0, f'{x:.2f}+0.12*sin(frame*0.02+{i}){dodge}')
    drv(p, 'location', 1, Y)
    p.rotation_euler = (0, 0, 0 if direction > 0 else math.pi)
    if rr.random() < 0.3: carrier(f'w{i}', rr)
    elif rr.random() < 0.15: phone(f'w{i}')
    return p

FY = -999.0
# ---------------- crowd helpers ----------------
def mover(name, cloth, x, y0, sp, direction=1, lo=-10.0, hi=10.0, z=0.0, scale=1.0, kid=False, hair=None, hair_col=None, bag=None, rr=None):
    rr = rr or random.Random(sum(ord(c_) * (k_ + 1) for k_, c_ in enumerate(name)))
    s = 0.58 if kid else scale
    p = person(name, cloth, rr.choice(P['pants']), scale=s, speed=sp, phase=rr.uniform(0, 6), rr=rr,
               bag=('' if kid else bag), hair=hair or (rr.choice(['short', 'pony', 'cap']) if kid else None), hair_col=hair_col)
    if kid: bpy.data.objects[name + '_hd'].scale = (1.35, 1.35, 1.35)
    T = p['T']
    drv(p, 'location', 0, f'{x:.2f}+0.08*sin(frame*0.02+{len(name)})')
    drv(p, 'location', 1, f'{lo:.2f}+(({y0 - lo:.2f}+{direction * sp:.3f}*{T})%{hi - lo:.2f})')
    p.rotation_euler = (0, 0, 0 if direction > 0 else math.pi)
    if z:
        base = empty(name + '_base', (0, 0, z)); p.parent = base
    return p
def balloon(nm, col):
    el = bpy.data.objects[f'{nm}_el1']; sh = bpy.data.objects[f'{nm}_sh1']
    for o_ in (sh, el): o_.animation_data_clear()
    sh.rotation_euler = (1.0, 0, 0); el.rotation_euler = (0.9, 0, 0)
    pv = empty(f'{nm}_blpv', (0, 0.02, -0.3), parent=el)
    st = prim('cyl', f'{nm}_blst', (0, 0, 0.55), (0.006, 0.006, 0.55), toon('string', hx('f6f1e6')), parent=pv, seg=4)
    b = prim('sph', f'{nm}_bl', (0, 0, 1.3), (0.24, 0.24, 0.29), toon(f'bal{col}', hx(col), lit=0.3), parent=pv, seg=12)
    drv(pv, 'rotation_euler', 1, f'0.12*sin(frame*0.06+{len(nm)})')
CLO = P['cloth'] + [hx('e3a83a'), hx('8fb2d8'), hx('d65a4a'), hx('f0e6d0')]

# ---------------- S1: Main Street crowd (both directions), families, balloons ----------------
for i in range(46):
    rr = random.Random(200 + i)
    d = 1 if i % 2 else -1

# ---------------- S1/S2: Fuk Wing Street - the queue outside Tim Ho Wan, people walking both ways ----------------
QX = FX - 1.3
for i in range(10):
    rr = random.Random(200 + i)
    p = person(f'q{i}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, bag=rr.choice(['', 'strap', 'back']), hair=('long' if i % 3 == 0 else None))
    p.location = (QX + rr.uniform(-0.15, 0.15), THW_Y1 + 0.9 + i * 0.95, 0)
    drv(p, 'rotation_euler', 2, f'{math.pi + rr.uniform(-0.3, 0.3):.3f}+0.25*sin(frame*0.03+{i})')
    if i % 3 == 1: phone(f'q{i}')
    if i == 6:   # a kid in the queue with a parent
        k_ = person('qkid', hx('e3b04b'), hx('34374a'), scale=0.58, walk=False, bag='', hair='pony', rr=random.Random(260))
        bpy.data.objects['qkid_hd'].scale = (1.35, 1.35, 1.35)
        k_.location = (QX - 0.55, THW_Y1 + 0.9 + i * 0.95, 0); drv(k_, 'rotation_euler', 2, f'{math.pi:.3f}+0.5*sin(frame*0.05)')
# staff at the door calling numbers, with a clipboard
stf = person('staff', hx('2f5e4a'), hx('2c2c30'), walk=False, bag='', hair='short', rr=random.Random(270))
stf.location = (QX + 0.1, THW_Y1 - 0.3, 0); stf.rotation_euler = (0, 0, 0)
drv(bpy.data.objects['staff_sh1'], 'rotation_euler', 0, '0.9+0.1*sin(frame*0.07)')
bpy.data.objects['staff_el1'].animation_data_clear(); bpy.data.objects['staff_el1'].rotation_euler = (0.9, 0, 0)
prim('box', 'staff_clip', (0, 0.04, -0.3), (0.09, 0.01, 0.12), toon('clip', hx('f6efdc'), lit=0.5), parent=bpy.data.objects['staff_el1'])
drv(bpy.data.objects['staff_hd'], 'rotation_euler', 2, '0.4*sin(frame*0.04)')
# walkers: left pavement full length, right pavement only below the shop, a few on the road edge (narrow street)
for i in range(22):
    rr = random.Random(300 + i); d = 1 if i % 2 else -1
    mover(f'wl{i}', rr.choice(CLO), rr.uniform(-5.5, -4.2), rr.uniform(-20, 90), rr.uniform(0.85, 1.3), d, -25.0, 95.0, rr=rr, kid=(i % 9 == 4))
for i in range(10):
    rr = random.Random(340 + i); d = 1 if i % 2 else -1
    p = mover(f'wr{i}', rr.choice(CLO), rr.uniform(4.0, 5.2), rr.uniform(-20, 20), rr.uniform(0.85, 1.2), d, -25.0, 21.0, rr=rr)
    if i % 3 == 0: carrier(f'wr{i}', rr)
for i in range(8):
    rr = random.Random(360 + i); d = 1 if i % 2 else -1
    mover(f'wd{i}', rr.choice(CLO), rr.choice([-2.9, -2.4, 2.9]) + rr.uniform(-0.2, 0.2), rr.uniform(-10, 80), rr.uniform(0.9, 1.25), d, -25.0, 95.0, rr=rr)
# people leaving with takeaway bags, walking away from the door
for i in range(3):
    rr = random.Random(380 + i)
    p = mover(f'tk{i}', rr.choice(CLO), 3.9 + i * 0.15, 29.0 - i * 4.0, 0.9, -1, 0.0, 29.5, rr=rr)
    carrier(f'tk{i}', rr)
# shopkeepers standing at the toy shops on the left
for i, y_ in enumerate((8.0, 19.0, 33.0, 46.0)):
    rr = random.Random(400 + i)
    p = person(f'sk{i}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr); p.location = (-5.6, y_, 0)
    drv(p, 'rotation_euler', 2, f'{math.radians(-90):.3f}+0.5*sin(frame*0.03+{i})')

# ---------------- dining room: diners at 6 tables (the back tables stay free: weekday 3 pm), staff with steamer trays ----------------
OCC = (0, 1, 2, 3, 5, 6)
GF = [(100 + k, x - IX, y_) for k, (x, y_) in enumerate(GF_TABLES)]
for k, x, y_ in [(k, TABLES[k][0], TABLES[k][1]) for k in OCC] + GF:
    for sd_ in (-1, 1):
        rr = random.Random(500 + k * 2 + (sd_ > 0))
        nm = f'd{k}{"r" if sd_ > 0 else "l"}'
        p = person(nm, rr.choice(CLO), rr.choice(P['pants']), walk=False, sit=True, seat=0.47, rr=rr, bag='', shadow=False)
        p.location.x = IX + x + sd_ * 0.72; p.location.y = y_
        p.rotation_euler = (0, 0, math.radians(90 if sd_ > 0 else -90))
        sh = bpy.data.objects[f'{nm}_sh1']; el = bpy.data.objects[f'{nm}_el1']
        for o_ in (sh, el): o_.animation_data_clear()
        per = rr.uniform(70, 110); ph = rr.uniform(0, 6)
        drv(sh, 'rotation_euler', 0, f'0.55+0.35*max(0,sin(frame*{2 * math.pi / per:.4f}+{ph:.2f}))')
        drv(el, 'rotation_euler', 0, f'1.0+0.6*max(0,sin(frame*{2 * math.pi / per:.4f}+{ph:.2f}))')
        prim('cyl', f'{nm}_chop', (0, 0.1, -0.29), (0.006, 0.006, 0.12), toon('chopstick', hx('c9a46a')), parent=el, rot=(1.3, 0, 0), seg=4)
        hd = bpy.data.objects[f'{nm}_hd']; hd.animation_data_clear()
        drv(hd, 'rotation_euler', 0, f'0.25+0.12*max(0,sin(frame*{2 * math.pi / per:.4f}+{ph + 0.4:.2f}))')
        drv(hd, 'rotation_euler', 2, f'0.2*sin(frame*0.02+{ph:.2f})')
TRAY = toon('tray', hx('c0c4c8'))
for i, (x, lo, hi, d) in enumerate(((-3.0, -5.5, 5.5, 1), (0.0, -5.5, 5.5, -1), (3.0, -5.5, 5.5, 1))):
    rr = random.Random(560 + i)
    p = mover(f'ws{i}', hx('2f5e4a'), IX + x, rr.uniform(lo, hi), 0.75, d, lo, hi, rr=rr, hair='short')
    sh = bpy.data.objects[f'ws{i}_sh1']; el = bpy.data.objects[f'ws{i}_el1']
    for o_ in (sh, el): o_.animation_data_clear()
    sh.rotation_euler = (0.25, 0, 0); el.rotation_euler = (1.45, 0, 0)
    tr = prim('box', f'ws{i}_tray', (0, 0.1, -0.31), (0.22, 0.17, 0.01), TRAY, parent=el, rot=(-1.6, 0, 0))
    for j in range(2):
        o = prim('cyl', f'ws{i}_st{j}', (-0.09 + j * 0.18, 0.0, 0.07), (0.08, 0.08, 0.05), BAMBOO, parent=tr, seg=12)
# cashier: staff behind the counter, a customer handing over the bank card, the next customer waiting
cs = person('cashier_p', hx('2f5e4a'), hx('2c2c30'), walk=False, bag='', hair='bun', rr=random.Random(600))
cs.location = (IX + 5.0, -6.5, 0); cs.rotation_euler = (0, 0, 0)
drv(bpy.data.objects['cashier_p_sh-1'], 'rotation_euler', 0, '0.75+0.15*sin(frame*0.08)')
bpy.data.objects['cashier_p_el-1'].rotation_euler = (0.8, 0, 0)
drv(bpy.data.objects['cashier_p_hd'], 'rotation_euler', 0, '0.3+0.06*sin(frame*0.05)')
cu = person('customer', hx('c8443a'), hx('34374a'), walk=False, bag='strap', hair='long', rr=random.Random(601))
cu.location = (IX + 4.65, -4.95, 0); cu.rotation_euler = (0, 0, math.pi)
sh = bpy.data.objects['customer_sh1']; el = bpy.data.objects['customer_el1']
for o_ in (sh, el): o_.animation_data_clear()
drv(sh, 'rotation_euler', 0, '1.05+0.08*sin(frame*0.06)'); el.rotation_euler = (0.5, 0, 0)
prim('box', 'citicard', (0, 0.05, -0.31), (0.075, 0.006, 0.048), toon('bankcard', hx('2a6fc0'), lit=0.4), parent=el)
prim('box', 'receipt', (IX + 5.25, -5.8, 1.152), (0.08, 0.14, 0.003), toon('receipt', hx('fbfaf4'), lit=0.6))
nx = person('nextc', hx('4d7a5a'), hx('4b4038'), walk=False, bag='back', rr=random.Random(602))
nx.location = (IX + 4.2, -3.9, 0); nx.rotation_euler = (0, 0, math.pi + 0.3)
phone('nextc')
def cam(name, keys, lens=24):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_end = 400
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
    tgt = bpy.data.objects.new(name + '_tgt', None); sc.collection.objects.link(tgt)
    con = c.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    for f, pos, look in keys:
        c.location = pos; c.keyframe_insert('location', frame=f)
        tgt.location = look; tgt.keyframe_insert('location', frame=f)
    for ob in (c, tgt):
        for fcu in ob.animation_data.action.fcurves:
            for kp in fcu.keyframe_points: kp.interpolation = 'LINEAR'
    return c
# ---------------- cameras ----------------
C1 = cam('S1', [(0, (-1.6, 22.6, 1.6), (6.0, 25.8, 3.7)), (109, (-1.4, 24.6, 1.6), (6.0, 26.6, 3.7))], lens=18)
C2 = cam('S2', [(110, (1.6, 46.0, 1.7), (5.3, 27.0, 3.0)), (219, (1.8, 43.0, 1.7), (5.3, 27.0, 3.0))], lens=24)
C3 = cam('S3', [(220, (IX + 2.6, -3.5, 1.6), (IX + 4.7, -5.5, 1.2)), (309, (IX + 2.9, -3.8, 1.55), (IX + 4.7, -5.5, 1.2))], lens=32)
C4 = cam('S4', [(310, (IX - 1.5, -0.42, 1.62), (IX - 1.5, 0.22, 0.8)), (444, (IX - 1.5, -0.3, 1.5), (IX - 1.5, 0.22, 0.8))], lens=26)
C5 = cam('S5', [(445, (IX - 6.8, -6.4, 1.8), (IX + 3.0, 5.0, 0.7)), (524, (IX - 6.4, -6.0, 1.8), (IX + 3.3, 5.1, 0.7))], lens=20)
for f, c in ((0, C1), (110, C2), (220, C3), (310, C4), (445, C5)):
    mk = sc.timeline_markers.new(c.name, frame=f); mk.camera = c
sc.camera = C1
sc.frame_end = 524
# ---------------- bake the light pools into the ground texture ----------------
gx = GX0 + (np.arange(GW) + 0.5) * GRES; gy = GY0 + (np.arange(GH) + 0.5) * GRES
acc = np.zeros((GH, GW), np.float32)
for (px, py, sx, sy, st) in POOLS:
    x0, x1 = np.searchsorted(gx, px - 3 * sx), np.searchsorted(gx, px + 3 * sx)
    y0, y1 = np.searchsorted(gy, py - 3 * sy), np.searchsorted(gy, py + 3 * sy)
    if x1 <= x0 or y1 <= y0: continue
    ex = np.exp(-0.5 * ((gx[x0:x1] - px) / sx) ** 2); ey = np.exp(-0.5 * ((gy[y0:y1] - py) / sy) ** 2)
    acc[y0:y1, x0:x1] += st * np.outer(ey, ex)
acc = 1 - np.exp(-1.1 * acc)            # soft saturation
px_ = np.repeat(acc[..., None], 4, axis=2); px_[..., 3] = 1
POOL_IMG.pixels.foreach_set(px_.astype(np.float32).ravel()); POOL_IMG.pack()
print('POOLS', len(POOLS), float(acc.mean()))
# ---------------- passes for our own ink pass (Freestyle is 138 s/frame on this box) ----------------
sc.render.use_freestyle = False
vl = sc.view_layers[0]; vl.use_pass_z = True; vl.use_pass_normal = True; vl.use_pass_object_index = True
k = 3
for ob in bpy.data.objects:
    if ob.type in ('MESH', 'FONT'):
        cn = [c_.name for c_ in ob.users_collection]
        if 'NoInk' in cn: ob.pass_index = 1
        elif 'Ground' in cn: ob.pass_index = 2          # road, pavements and contact shadows share one id: no lines between them
        else: ob.pass_index = k; k += 1
for ob in bpy.data.objects:           # face details / highlights share their parent's id, so no ink ring round them
    if 'same_idx' in ob and ob['same_idx'] in bpy.data.objects:
        ob.pass_index = bpy.data.objects[ob['same_idx']].pass_index
print('INDEXED', k)
sc.use_nodes = True; ct = sc.node_tree; ct.nodes.clear()
rl = ct.nodes.new('CompositorNodeRLayers'); comp = ct.nodes.new('CompositorNodeComposite')
ct.links.new(rl.outputs['Image'], comp.inputs['Image'])
fo = ct.nodes.new('CompositorNodeOutputFile'); fo.base_path = '//pass/'
fo.format.file_format = 'PNG'; fo.format.color_depth = '16'; fo.format.color_mode = 'RGB'
fo.format.color_management = 'OVERRIDE'; fo.format.view_settings.view_transform = 'Raw'
fo.file_slots.clear()
for nm in ('nrm_', 'dep_', 'idx_'): fo.file_slots.new(nm)
a1 = ct.nodes.new('CompositorNodeMixRGB'); a1.blend_type = 'ADD'; a1.inputs[0].default_value = 1; a1.inputs[2].default_value = (1, 1, 1, 1)
a2 = ct.nodes.new('CompositorNodeMixRGB'); a2.blend_type = 'MULTIPLY'; a2.inputs[0].default_value = 1; a2.inputs[2].default_value = (0.5, 0.5, 0.5, 1)
ct.links.new(rl.outputs['Normal'], a1.inputs[1]); ct.links.new(a1.outputs[0], a2.inputs[1]); ct.links.new(a2.outputs[0], fo.inputs['nrm_'])
dd = ct.nodes.new('CompositorNodeMath'); dd.operation = 'DIVIDE'; dd.inputs[1].default_value = 300; dd.use_clamp = True
ct.links.new(rl.outputs['Depth'], dd.inputs[0]); ct.links.new(dd.outputs[0], fo.inputs['dep_'])
di = ct.nodes.new('CompositorNodeMath'); di.operation = 'DIVIDE'; di.inputs[1].default_value = 65535
ct.links.new(rl.outputs['IndexOB'], di.inputs[0]); ct.links.new(di.outputs[0], fo.inputs['idx_'])
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'
sc.render.filepath = '//pass/img_'

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')
