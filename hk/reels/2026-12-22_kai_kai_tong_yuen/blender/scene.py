# Kai Kai Dessert, 113-115 Parkes Street, Jordan, Winter Solstice evening + an office set for the quick Reel (HK Unlocked, Blender 4.2)
# Temple Street ink method; helpers from 2026-12-15_tim_ho_wan_ssp. No logos, no photos. run: blender -b -y --factory-startup -P scene.py -- <out.blend>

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
e.elements[0].position = 0.0; e.elements[0].color = (0.95, 0.66, 0.46, 1)
e.elements[1].position = 1.0; e.elements[1].color = (0.13, 0.17, 0.37, 1)
m = e.elements.new(0.28); m.color = (0.42, 0.38, 0.58, 1)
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
    gt = n.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 100.0
    n.links.new(sp.outputs['X'], gt.inputs[0])
    mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    k = min(1.0, lit * 1.7)
    mx.inputs['A'].default_value = tuple(a_ + (b_ - a_) * k for a_, b_ in zip((0.66, 0.62, 0.80), (1.0, 0.97, 0.90))) + (1,)
    mx.inputs['B'].default_value = (1.0, 0.975, 0.93, 1)
    n.links.new(gt.outputs[0], mx.inputs['Factor'])
    return mx.outputs['Result']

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
def hx(s): return tuple((int(s[i:i + 2], 16) / 255) ** 1.55 for i in (0, 2, 4))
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
    if name == 'tilefloor': br.inputs['Color1'].default_value = (1, 0.97, 0.88, 1); br.inputs['Color2'].default_value = (0.30, 0.44, 0.37, 1)
    br.inputs['Mortar'].default_value = (mortar, mortar, mortar, 1); br.offset = 0.5; br.squash = 1.0
    n.links.new(g.outputs['Position'], br.inputs['Vector'])
    nz = n.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; nz.inputs['Detail'].default_value = 4
    n.links.new(g.outputs['Position'], nz.inputs['Vector'])
    # colour = base * slabs * (night + pool * warm)
    m1 = n.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs['Factor'].default_value = 1
    m1.inputs['A'].default_value = tuple(base) + (1,)
    n.links.new(br.outputs['Color'], m1.inputs['B'])
    pw = n.nodes.new('ShaderNodeMix'); pw.data_type = 'RGBA'; pw.blend_type = 'MIX'
    pw.inputs['A'].default_value = (1.0, 0.975, 0.93, 1) if name == 'tilefloor' else (0.62, 0.58, 0.76, 1); pw.inputs['B'].default_value = (1.22, 0.98, 0.70, 1)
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
SHOPSIGN = [('茶餐廳', ''), ('藥房', ''), ('粥麵', ''), ('酒店', ''), ('燒臘', ''), ('水果', ''), ('糖水', ''), ('海味', ''), ('涼茶', ''), ('五金', '')]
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
            bx += [(fx - side * 0.03, wy, z, 0.1, L / ncol * 0.62, 1.35, 6 if rr.random() < 0.45 else 2)]          # window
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
    boxes_obj(f'ten{seed}', bx, [wall, WHITE, GLASSD, toon('acbox', hx('e8e4da')), toon('shopwarm', hx('f0cf94'), lit=0.6), SHUTTER, toon('winwarm', hx('f6cf86'), lit=0.6)])
    if shop:
        POOLS.append((side * 4.6, y0 + L / 2, 1.3, L * 0.4, 0.8))
        cn, en = SHOPSIGN[seed % len(SHOPSIGN)]
        bc = [hx('c8443a'), hx('2f5d8a'), hx('e8b64a'), hx('3f7a5c'), hx('f1e3c0')][seed % 5]
        tc = INK_M if seed % 5 in (2, 4) else glow('signwhite', (0.97, 0.96, 0.92))
        # painted shop board above the shutter (no neon), and goods spilling onto the pavement
        boxes_obj(f'tb{seed}', [(fx - side * 0.12, y0 + L / 2, 4.55, 0.1, L - 0.6, 0.9, 0)], [toon(f'tbc{seed % 5}', bc, lit=0.3)])
        text(f'tbz{seed}', cn, (fx - side * 0.19, y0 + L / 2, 4.62), 0.62, tc, rot=(math.radians(90), 0, math.radians(-90 * side)))
        # projecting vertical board facing down the street (readable from the camera at -y)
        vy = y0 + 0.6
        boxes_obj(f'vb{seed}', [(fx - side * 1.2, vy, 7.6 + (40 if side > 0 and 14 < y0 < 48 else 0), 1.7, 0.12, 3.2, 0), (fx - side * 0.2, vy, 7.6, 0.4, 0.08, 0.08, 1)],
                  [toon(f'vbc{seed % 5}', bc, lit=0.3), STEEL])
        text(f'vbz{seed}', '\n'.join(cn[:3]), (fx - side * 1.2, vy - 0.08, 7.6 + (40 if side > 0 and 14 < y0 < 48 else 0)), 0.72, tc)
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


# ---------------- Kai Kai Dessert, 113-115 Parkes Street: beige stucco wall, black raised characters, wood portal, number machine, menu screen ----------------
TY = (THW_Y0 + THW_Y1) / 2; TL = THW_Y1 - THW_Y0; FX = 6.0
STUC = toon('stucco', hx('e6cf9f'), lit=0.42, mottle=0.22); PORT = toon('portal', hx('c98f55'), lit=0.42); PORTD = toon('portald', hx('8a5a34'), lit=0.3)
BLK = toon('signblack', hx('1d1a1c'), lit=0.3); HALO = glow('halo', (1.0, 0.98, 0.93)); WARM_IN = toon('warmin', hx('f6dba4'), lit=0.6)
SLATE = toon('slate', hx('8e98a4'))
bx = [(12.0, TY, 16.5, 12.0, TL, 21.0, 0)]
for f in range(6):
    z = 8.6 + f * 2.9
    for k in range(4):
        bx += [(FX - 0.03, THW_Y0 + (k + 0.5) * TL / 4, z, 0.1, 1.3, 1.35, 2 if (f * 3 + k * 5) % 4 else 1)]
    bx += [(FX - 0.02, TY, z - 1.25, 0.18, TL, 0.14, 3)]
boxes_obj('kk_block', bx, [SLATE, GLASSD, toon('winwarm', hx('f6cf86'), lit=0.6), WHITE])
D0, D1 = 23.2, 27.6            # the open entrance
boxes_obj('kk_wall', [(FX, TY, 4.9, 0.3, TL, 2.6, 0), (FX, (D1 + THW_Y1) / 2, 1.8, 0.3, THW_Y1 - D1, 3.6, 0), (FX, (D0 + THW_Y0) / 2, 1.8, 0.3, D0 - THW_Y0, 3.6, 0),
    (FX - 0.12, D1 + 0.12, 1.75, 0.5, 0.24, 3.5, 1), (FX - 0.12, D0 - 0.12, 1.75, 0.5, 0.24, 3.5, 1), (FX - 0.12, (D0 + D1) / 2, 3.45, 0.5, D1 - D0 + 0.5, 0.26, 1),
    (FX - 0.12, TY, 6.2, 0.5, TL, 0.14, 1)], [STUC, PORT])
rz = (math.radians(90), 0, math.radians(-90))
for k, ch_ in enumerate('佳佳甜品'):
    yy = THW_Y1 - 1.35 - k * 1.78
    for q, (oy, oz) in enumerate(((0.05, 0), (-0.05, 0), (0, 0.05), (0, -0.05))): text(f'kk_h{k}{q}', ch_, (FX - 0.17 - q * 0.004, yy + oy, 5.02 + oz), 2.3, HALO, rot=rz, coll=NOINK)
    text(f'kk_z{k}', ch_, (FX - 0.24, yy, 5.02), 2.3, BLK, rot=rz)
text('kk_en', 'KAI KAI DESSERT', (FX - 0.2, TY, 3.84), 0.62, BLK, rot=rz)
# warm wall-washer light strip above the sign
boxes_obj('kk_led', [(FX - 0.38, TY, 6.12, 0.06, TL - 0.3, 0.05, 0)], [glow('led', (1.0, 0.92, 0.72))], coll=NOINK)
# number-ticket machine in a wood panel beside the door
MY = 28.75
boxes_obj('kk_mach', [(FX - 0.2, MY, 1.45, 0.12, 1.3, 2.7, 0), (FX - 0.28, MY, 1.66, 0.06, 0.62, 0.98, 1), (FX - 0.32, MY, 1.99, 0.03, 0.54, 0.26, 2), (FX - 0.3, MY, 0.98, 0.08, 0.4, 0.14, 1)] +
   [(FX - 0.325, MY + (c - 1) * 0.16, 1.72 - r * 0.14, 0.03, 0.12, 0.1, 3) for r in range(4) for c in range(3)],
   [PORT, toon('machblk', hx('24242c'), lit=0.3), toon('machscr', hx('2f3f66'), lit=0.6), toon('machkey', hx('59c3d6'), lit=0.6)])
text('kk_mn', 'A 38', (FX - 0.345, MY, 1.99), 0.3, glow('machnum', (1.0, 0.86, 0.35)), rot=rz)
text('kk_mt', '請先取飛', (FX - 0.27, MY, 2.5), 0.3, BLK, rot=rz)
tkt = prim('box', 'ticket', (FX - 0.4, MY, 0.98), (0.07, 0.055, 0.004), toon('ticketp', hx('fffdf4'), lit=0.6)); drv(tkt, 'location', 0, f'{FX - 0.36:.3f}-0.14*min(1,max(0,(frame-555)/12))')
# menu screen inside the door
boxes_obj('kk_tv', [(FX + 1.2, D0 + 0.12, 2.35, 1.5, 0.1, 0.95, 0), (FX + 1.2, D0 + 0.18, 2.35, 1.42, 0.03, 0.87, 1)], [DARK, toon('tvscr', hx('d8eef6'), lit=0.6)])
# Parkes Street name plate on a pole at the kerb
prim('cyl', 'plpole', (3.95, 21.0, 1.5), (0.04, 0.04, 1.5), STEEL, seg=8)
boxes_obj('plplate', [(3.95, 21.06, 2.8, 1.5, 0.05, 0.52, 0)], [toon('platew', hx('f8f6ee'), lit=0.5)])
text('plz', '白加士街', (3.95, 21.1, 2.92), 0.36, INK_M, rot=(math.radians(90), 0, math.radians(180)))
text('ple', 'PARKES STREET', (3.95, 21.1, 2.67), 0.2, INK_M, rot=(math.radians(90), 0, math.radians(180)))
POOLS += [(4.6, TY, 1.5, 3.6, 1.6), (3.4, TY, 1.8, 3.6, 0.7)]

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


# ================= DINING ROOM: dark wood tables, patterned tile floor, wood walls, round plaques =================
IX = 200.0
FLOOR = ground_mat('tilefloor', FLOOR_C, slab=(0.34, 0.34), mortar=0.8)
boxes_obj('in_floor', [(IX, 0, -0.05, 16, 14, 0.1, 0)], [FLOOR], coll=GROUND)
INWALL = toon('inwall', hx('f0dfbd')); INWOOD = toon('inwood', hx('b9814f')); DKW = toon('dkwood', hx('5a3326')); STOOL = toon('stoolw', hx('9a6238'))
boxes_obj('in_room', [(IX, 7.0, 1.9, 16, 0.3, 3.8, 0), (IX - 8.0, 0, 1.9, 0.3, 14, 3.8, 0), (IX + 8.0, 0, 1.9, 0.3, 14, 3.8, 0), (IX, -7.0, 1.9, 16, 0.3, 3.8, 0),
    (IX, 0, 3.85, 16.4, 14.4, 0.12, 1), (IX, 6.82, 0.6, 15.8, 0.06, 1.2, 2), (IX - 7.82, 0, 0.6, 0.06, 13.8, 1.2, 2), (IX + 7.82, 0, 0.6, 0.06, 13.8, 1.2, 2),
    (IX, 6.78, 1.24, 15.8, 0.1, 0.08, 3), (IX - 7.76, 0, 1.24, 0.1, 13.8, 0.08, 3)], [INWALL, toon('ceiling', hx('f7ecd4')), INWOOD, DKW])
for x in (-5, -1.7, 1.7, 5):
    for y_ in (-2.0, 2.0, 5.0):
        prim('cyl', f'pd{x}{y_}', (IX + x, y_, 3.3), (0.012, 0.012, 0.5), DKW, seg=6)
        prim('frustum', f'pl{x}{y_}', (IX + x, y_, 2.75), (0.3, 0.3, 0.13), toon('shade', hx('c8443a')), seg=16)
        prim('sph', f'pb{x}{y_}', (IX + x, y_, 2.62), (0.11, 0.11, 0.09), glow('bulbw', (1.0, 0.93, 0.74)), coll=NOINK, seg=10)
PLAQ = toon('plaque', hx('b8a08c'))
for k in range(10):
    prim('cyl', f'plq{k}', (IX - 1.8 + (k % 5) * 0.62, 6.8, 2.5 - (k // 5) * 0.62), (0.25, 0.25, 0.03), PLAQ, rot=(math.pi / 2, 0, 0), seg=22)
boxes_obj('mnb', [(IX + 4.6, 6.8, 2.2, 3.4, 0.08, 1.3, 0), (IX + 4.6, 6.74, 2.2, 3.2, 0.04, 1.12, 1), (IX - 5.0, 6.8, 2.2, 2.9, 0.08, 1.3, 0), (IX - 5.0, 6.74, 2.2, 2.7, 0.04, 1.12, 1)], [DKW, toon('mnbp', hx('fbf3de'))])
text('mb1', '芝麻糊  $30\n加湯圓  $8', (IX + 4.6, 6.7, 2.2), 0.42, INK_M); text('mb2', '佳佳甜品', (IX - 5.0, 6.7, 2.2), 0.6, INK_M)
PORC = toon('porc', hx('fbf8f0')); PORC2 = toon('porcin', hx('e9e2d6')); SES = toon('sesame', hx('3b3436'), mottle=0.05, bands=(0.8, 0.92, 1.0)); SES2 = toon('sesame2', hx('5d5458'))
GIN = toon('ginger', hx('d99a3c'), mottle=0.04, bands=(0.85, 0.95, 1.0)); GIN2 = toon('ginger2', hx('efc26c')); TY_M = toon('tongyuen', hx('fdf9f0'), bands=(0.74, 0.9, 1.0), mottle=0.03); FILL = toon('filling', hx('241d20'))
SHINE = glow('shine', (1.0, 0.99, 0.95))
def lathe(name, prof, mat, loc, seg=36):
    me = bpy.data.meshes.new(name); vs = []; fs = []
    for r_, z_ in prof:
        for s_ in range(seg): a_ = 2 * math.pi * s_ / seg; vs.append((r_ * math.cos(a_), r_ * math.sin(a_), z_))
    for i in range(len(prof) - 1):
        for s_ in range(seg):
            t_ = (s_ + 1) % seg; fs.append((i * seg + s_, i * seg + t_, (i + 1) * seg + t_, (i + 1) * seg + s_))
    me.from_pydata(vs, [], fs); me.update()
    for p_ in me.polygons: p_.use_smooth = True
    me.materials.append(mat); o = bpy.data.objects.new(name, me); o.location = loc; INK.objects.link(o); return o
def swirl(name, loc, r_, a0, a1, wd, mat):
    me = bpy.data.meshes.new(name); vs = []; n_ = 22
    for i in range(n_ + 1):
        a_ = a0 + (a1 - a0) * i / n_; w_ = wd * math.sin(math.pi * i / n_)
        for q in (-1, 1): vs.append(((r_ + q * w_) * math.cos(a_), (r_ + q * w_) * math.sin(a_), 0))
    me.from_pydata(vs, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n_)]); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); o.location = loc; INK.objects.link(o); return o
def bowl(nm, x, y, z, R_, soup, seg=36, hero=False):
    lathe(nm, [(0.001, 0.0), (0.42 * R_, 0.0), (0.44 * R_, 0.07 * R_), (0.62 * R_, 0.16 * R_), (0.86 * R_, 0.42 * R_), (R_, 0.80 * R_), (1.03 * R_, 0.83 * R_), (0.96 * R_, 0.80 * R_), (0.90 * R_, 0.62 * R_)], PORC, (x, y, z), seg)
    prim('cyl', nm + '_s', (x, y, z + 0.66 * R_), (0.93 * R_, 0.93 * R_, 0.012 * R_), soup, seg=seg)
    if hero:
        hi = SES2 if soup is SES else GIN2
        for j, (q, a0, a1, w_) in enumerate(((0.80, 0.4, 2.3, 0.022), (0.62, 2.6, 4.3, 0.02), (0.84, 3.6, 5.4, 0.018), (0.45, 5.2, 6.9, 0.02))):
            o = swirl(f'{nm}_w{j}', (x, y, z + 0.679 * R_), q * R_, a0, a1, w_ * R_, hi); o['same_idx'] = nm + '_s'
            drv(o, 'rotation_euler', 2, f'0.1*sin(frame*0.03+{j})')
def tongy(nm, x, y, z, r_):
    o = prim('sph', nm, (x, y, z), (r_, r_, r_ * 0.88), TY_M, seg=24)
    s_ = prim('sph', nm + '_h', (-0.36, -0.42, 0.74), (0.17, 0.11, 0.07), SHINE, seg=8, parent=o); s_['same_idx'] = nm; return o
def spoon(nm, loc, rot=(0, 0, 0), k=1.0):
    e_ = empty(nm, loc); e_.rotation_euler = rot; e_.scale = (k, k, k)
    lathe(nm + '_b', [(0.001, -0.022), (0.03, -0.018), (0.046, 0.0), (0.049, 0.004), (0.043, 0.0), (0.028, -0.012), (0.001, -0.015)], PORC, (0, 0, 0), 22).parent = e_
    prim('box', nm + '_h', (0.105, 0, 0.022), (0.065, 0.011, 0.006), PORC, parent=e_, rot=(0, -0.32, 0)); return e_
def steam(nm, x, y, z, n_=3, h=0.55, w_=0.05, a_=0.34):
    mt = wash('steam', (1.0, 0.98, 0.94), a_)
    for j in range(n_):
        me = bpy.data.meshes.new(f'{nm}{j}'); N_ = 18; vs = []
        for i in range(N_ + 1):
            v_ = i / N_; cx = 0.035 * math.sin(v_ * 7 + j * 2) * (0.4 + v_)
            for q in (-1, 1): vs.append((cx + q * w_ * (0.5 + 0.9 * v_), 0, v_ * h))
        me.from_pydata(vs, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(N_)])
        uv = me.uv_layers.new(name='UVMap')
        for lp in me.loops: uv.data[lp.index].uv = (lp.vertex_index % 2, (lp.vertex_index // 2) / N_)
        me.materials.append(mt); o = bpy.data.objects.new(f'{nm}{j}', me); NOINK.objects.link(o)
        o.location = (x + (j - (n_ - 1) / 2) * w_ * 2.0, y + 0.01 * j, z)
        drv(o, 'location', 2, f'{z:.3f}+0.05*sin(frame*0.05+{j * 2})'); drv(o, 'rotation_euler', 1, f'0.1*sin(frame*0.045+{j * 1.7:.2f})')
def table(k, x, y, stools=True, big=False):
    sx = 1.5 if big else 0.95
    boxes_obj(f'tb{k}', [(x, y, 0.755, sx, 0.95, 0.05, 0), (x, y, 0.38, 0.1, 0.1, 0.74, 1), (x, y, 0.02, 0.5, 0.5, 0.04, 1)], [DKW, STEEL])
    for sd_ in (-1, 1):
        bowl(f'bw{k}{sd_}', x + sd_ * 0.24, y + 0.05 * sd_, 0.78, 0.085, SES if (k + sd_) % 3 else GIN, seg=18)
        for j in range(3): prim('sph', f'bt{k}{sd_}{j}', (x + sd_ * 0.24 + 0.034 * math.cos(j * 2.1), y + 0.05 * sd_ + 0.034 * math.sin(j * 2.1), 0.842), (0.021, 0.021, 0.018), TY_M, seg=8)
        if stools: boxes_obj(f'stool{k}{sd_}', [(x + sd_ * 0.75, y, 0.44, 0.4, 0.4, 0.05, 0), (x + sd_ * 0.75, y, 0.22, 0.05, 0.05, 0.44, 1)], [STOOL, STEEL])
TABLES = [(-4.7, -2.6), (-1.6, -2.6), (1.6, -2.6), (4.7, -2.6), (-4.7, 0.6), (1.6, 0.6), (4.7, 0.6), (-4.7, 3.8), (-1.6, 3.8), (1.6, 3.8), (4.7, 3.8)]
for k, (x, y_) in enumerate(TABLES): table(k, IX + x, y_)
# ---- hero bowls on three front tables (y -5.0), cameras look over them into the busy room ----
HY = -5.0; HZ = 0.78; HR = 0.17
for k, hx_ in enumerate((-3.2, 0.0, 3.2)):
    boxes_obj(f'ht{k}', [(IX + hx_, HY, 0.755, 1.3, 1.0, 0.05, 0), (IX + hx_, HY, 0.38, 0.1, 0.1, 0.74, 1)] + [(IX + hx_, HY - 0.4 + j * 0.2, 0.7815, 1.28, 0.006, 0.002, 2) for j in range(5)], [toon('herowood', hx('7a4a34')), STEEL, toon('herograin', hx('653a28'))])
H1, H2, H3 = IX - 3.2, IX, IX + 3.2; SZ = HZ + 0.66 * HR
bowl('h1', H1, HY, HZ, HR, SES, hero=True); bowl('h2', H2, HY, HZ, HR, SES, hero=True); bowl('h3', H3, HY, HZ, HR, GIN, hero=True)
for h_, x_ in ((1, H1), (3, H3)): bowl(f'h{h_}b', x_ + 0.36, HY + 0.32, HZ, 0.12, GIN if h_ == 1 else SES)
for j, (dx, dy) in enumerate(((-0.075, 0.02), (0.02, 0.075), (0.0, -0.065))):
    o = tongy(f'h1t{j}', H1 + dx, HY + dy, SZ + 0.016, 0.043)
    o = tongy(f'h2t{j}', H2 + dx, HY + dy, SZ + 0.016, 0.043); f0 = 326 + j * 14
    drv(o, 'location', 2, f'{SZ + 0.016:.4f}+(0.8-0.8*min(1,max(0,(frame-{f0})/9))**2 if frame<{f0 + 9} else 0.02*exp(-(frame-{f0 + 9})/5)*cos((frame-{f0 + 9})*0.9))')
    # ripple ring where it lands
    rg = swirl(f'h2r{j}', (H2 + dx, HY + dy, SZ + 0.008), 0.06, 0, 2 * math.pi, 0.004, SES2); rg['same_idx'] = 'h2_s'
    for ax in (0, 1): drv(rg, 'scale', ax, f'0.01+min(1.0,max(0,(frame-{f0 + 8})/14))*(1 if frame<{f0 + 24} else 0)')
for j, (dx, dy) in enumerate(((-0.08, 0.0), (0.0, 0.07), (0.075, -0.01), (-0.005, -0.07))): tongy(f'h3t{j}', H3 + dx, HY + dy, SZ + 0.014, 0.04)
for j, (dx, dy, a_) in enumerate(((0.105, 0.075, 0.5), (-0.1, -0.085, 1.4))):
    o = prim('cyl', f'gsl{j}', (H3 + dx, HY + dy, SZ + 0.008), (0.026, 0.017, 0.004), GIN2, rot=(0, 0, a_), seg=12)
# the lifted spoon with an opened tong yuen (sesame filling showing)
sp = spoon('sp1', (H1 + 0.03, HY - 0.05, SZ + 0.08), rot=(0, 0, -0.35), k=1.5)
drv(sp, 'location', 2, f'{SZ + 0.03:.3f}+0.17*(0.5-0.5*cos(3.1416*min(1,frame/26)))'); drv(sp, 'location', 1, f'{HY - 0.02:.3f}-0.1*min(1,frame/26)')
tb = prim('sph', 'sp1t', (0, 0, 0.016), (0.034, 0.034, 0.031), TY_M, seg=22, parent=sp); fl = prim('sph', 'sp1f', (-0.006, -0.0205, 0.0275), (0.0185, 0.0145, 0.0125), FILL, seg=14, parent=sp)
sp3 = spoon('sp3', (H3 + 0.13, HY - 0.1, SZ + 0.05), rot=(0, 0, -0.5), k=1.5); drv(sp3, 'rotation_euler', 2, '-0.5+0.15*sin(frame*0.09)'); drv(sp3, 'location', 0, f'{H3 + 0.12:.3f}+0.02*sin(frame*0.09)')
for h_, x_ in ((1, H1), (2, H2), (3, H3)): steam(f'stm{h_}', x_ - 0.03, HY + 0.06, SZ + 0.06)
# ---- family table (three generations sharing) ----
FTX, FTY = IX - 1.6, 0.6
table(50, FTX, FTY, stools=False, big=True)
# ---------------- G/F seen through the open door ----------------
boxes_obj('gf_floor', [(FX + 2.3, TY, 0.0, 4.6, TL, 0.04, 0)], [FLOOR], coll=GROUND)
boxes_obj('gf_room', [(FX + 4.7, TY, 1.95, 0.2, TL, 3.9, 0), (FX + 2.3, TY, 3.78, 4.6, TL, 0.08, 1), (FX + 4.58, TY, 0.6, 0.04, TL - 0.2, 1.2, 2), (FX + 2.3, THW_Y0 + 0.1, 1.95, 4.6, 0.1, 3.9, 0), (FX + 2.3, THW_Y1 - 0.1, 1.95, 4.6, 0.1, 3.9, 0)],
   [WARM_IN, toon('ceilL', hx('fbe9c0'), lit=0.6), toon('inwoodL', hx('c98f55'), lit=0.5)])
GF_TABLES = [(FX + 1.6, 24.4), (FX + 1.6, 26.6), (FX + 3.4, 24.0), (FX + 3.4, 26.4)]
for k, (x, y_) in enumerate(GF_TABLES): table(100 + k, x, y_)

# ================= OFFICE for the skit (x around IO) =================
IO = 300.0
OW = toon('offwall', hx('cfdbe0'), mottle=0.02); ODESK = toon('odesk', hx('d9b483')); OCH = toon('ochair', hx('3a4a63')); OSC = toon('oscreen', hx('9fd0e6')); PLANT = toon('plant', hx('4f8f5a'))
boxes_obj('off_floor', [(IO, 0, -0.05, 12, 12, 0.1, 0)], [toon('offcarpet', hx('8b9aa8'), mottle=0.12)], coll=GROUND)
boxes_obj('off_room', [(IO, 4.0, 1.7, 12, 0.2, 3.4, 0), (IO, -5.0, 1.7, 12, 0.2, 3.4, 0), (IO - 5, 0, 1.7, 0.2, 10, 3.4, 0), (IO + 5, 0, 1.7, 0.2, 10, 3.4, 0), (IO, 0, 3.45, 12, 10, 0.1, 1)], [OW, toon('offceil', hx('eef1ee'))])
for x in (-2, 2):
    for y_ in (-2.5, 1.5): boxes_obj(f'opl{x}{y_}', [(IO + x, y_, 3.38, 1.3, 0.5, 0.03, 0)], [glow('panel', (1.0, 0.98, 0.93))], coll=NOINK)
# window behind the worker: dusk towers with lit windows
boxes_obj('owin', [(IO - 0.6, -4.86, 1.95, 4.6, 0.06, 1.9, 0), (IO - 0.6, -4.8, 1.95, 4.8, 0.05, 0.08, 1), (IO - 0.6, -4.8, 2.94, 4.8, 0.08, 0.08, 1), (IO - 0.6, -4.8, 0.96, 4.8, 0.12, 0.08, 1)] +
   [(IO - 0.6 + q * 1.15, -4.8, 1.95, 0.07, 0.05, 1.9, 1) for q in (-2, -1, 0, 1, 2)], [toon('duskglass', hx('6f6a98')), WHITE])
rw = random.Random(4); tb_ = []
for q in range(9):
    h_ = rw.uniform(0.6, 1.5); cx = IO - 2.7 + q * 0.52; tb_.append((cx, -4.81, 1.0 + h_ / 2, 0.44, 0.03, h_, 0))
    for r_ in range(int(h_ / 0.16)):
        for c_ in range(3):
            if rw.random() < 0.6: tb_.append((cx - 0.13 + c_ * 0.13, -4.79, 1.1 + r_ * 0.16, 0.07, 0.02, 0.08, 1))
boxes_obj('otow', tb_, [toon('towdusk', hx('4a4c78')), toon('towlit', hx('ffd98a'))])
def desk(nm, x, y, rz_=0.0, screen=True):
    e_ = empty(nm, (x, y, 0)); e_.rotation_euler = (0, 0, rz_)
    boxes_obj(nm + '_d', [(0, 0, 0.74, 1.7, 0.75, 0.05, 0), (-0.78, 0, 0.36, 0.06, 0.7, 0.72, 1), (0.78, 0, 0.36, 0.06, 0.7, 0.72, 1), (0, 0.3, 0.45, 1.5, 0.03, 0.5, 0)], [ODESK, STEEL]).parent = e_
    if screen: boxes_obj(nm + '_m', [(0.5, 0.1, 1.08, 0.5, 0.04, 0.34, 0), (0.5, 0.075, 1.08, 0.46, 0.02, 0.3, 1), (0.5, 0.12, 0.84, 0.06, 0.05, 0.18, 0), (0.45, -0.18, 0.775, 0.4, 0.13, 0.02, 2)], [DARK, OSC, WHITE]).parent = e_
    boxes_obj(nm + '_p', [(-0.45, 0.02, 0.79, 0.3, 0.22, 0.06, 0), (-0.45, 0.02, 0.83, 0.28, 0.2, 0.02, 1)], [toon('files', hx('c8443a')), WHITE]).parent = e_
    return e_
# boss: sits at y 1.9 facing -y; worker stands at y -0.3 facing +y; calendar on the wall behind the boss (y 3.9)
desk('bdesk', IO, 1.15, math.pi)
boxes_obj('bchair', [(IO, 2.35, 0.95, 0.62, 0.12, 1.0, 0), (IO, 2.05, 0.46, 0.55, 0.5, 0.1, 0), (IO, 2.05, 0.2, 0.08, 0.08, 0.4, 1)], [OCH, STEEL])
prim('cyl', 'mug', (IO + 0.1, 1.0, 0.82), (0.045, 0.045, 0.055), toon('mug', hx('c8443a')), seg=14)
desk('wdesk1', IO - 3.0, -2.6, 0.3); desk('wdesk2', IO + 2.8, -2.8, -0.2)
prim('frustum', 'pot', (IO + 1.75, 3.3, 0.25), (0.22, 0.22, 0.25), toon('pot', hx('c98a5a')), rot=(math.pi, 0, 0), seg=14)
for j in range(9): prim('sph', f'lf{j}', (IO + 1.75 + 0.22 * math.cos(j * 0.7), 3.3 + 0.18 * math.sin(j * 0.7), 0.75 + (j % 4) * 0.2), (0.05, 0.16, 0.24), PLANT, rot=(0.5 * math.sin(j), 0.6 * math.cos(j), j), seg=8)
# December 2026 calendar (1 Dec is a Tuesday)
CX, CZ, CWY = IO - 0.75, 2.0, 3.88
boxes_obj('cal', [(CX, CWY, CZ, 1.5, 0.04, 1.36, 0), (CX, CWY - 0.03, CZ + 0.53, 1.5, 0.03, 0.3, 1)], [toon('calp', hx('fffdf5')), toon('calred', hx('c8443a'))])
text('calt', '12月  DECEMBER 2026', (CX, CWY - 0.055, CZ + 0.53), 0.2, glow('calw', (1, 0.99, 0.95)))
for d_ in range(1, 32):
    c_ = (d_ + 1) % 7; r_ = (d_ + 1) // 7; x_ = CX - 0.6 + c_ * 0.2; z_ = CZ + 0.27 - r_ * 0.19
    hot = d_ in (22, 25)
    if hot: prim('cyl', f'cald{d_}', (x_, CWY - 0.03, z_), (0.088, 0.088, 0.012), toon('calhot', hx('f2c14a')), rot=(math.pi / 2, 0, 0), seg=22)
    text(f'caln{d_}', str(d_), (x_, CWY - 0.05, z_), 0.115 if hot else 0.09, RED_INK if (c_ == 0 or hot) else INK_M)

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
            prim('sph', name + f'_eye{sd_}', (sd_ * 0.034 * s, 0.097 * s, 0.112 * s), (0.0095 * s, 0.006 * s, 0.013 * s), FACE_INK, parent=hd, seg=10)['same_idx'] = name + '_head'
            prim('box', name + f'_brow{sd_}', (sd_ * 0.035 * s, 0.094 * s, 0.139 * s), (0.015 * s, 0.006 * s, 0.003 * s), FACE_INK, parent=hd, rot=(0, sd_ * 0.12, 0))['same_idx'] = name + '_head'
            prim('sph', name + f'_chk{sd_}', (sd_ * 0.052 * s, 0.085 * s, 0.078 * s), (0.015 * s, 0.008 * s, 0.010 * s), toon('cheek', hx('e59a80')), parent=hd, seg=8)['same_idx'] = name + '_head'
            prim('sph', name + f'_ear{sd_}', (sd_ * 0.088 * s, 0.0, 0.095 * s), (0.014 * s, 0.02 * s, 0.026 * s), sk, parent=hd, seg=8)
        prim('sph', name + '_nose', (0, 0.106 * s, 0.088 * s), (0.010 * s, 0.012 * s, 0.013 * s), sk, parent=hd, seg=8)
        prim('sph', name + '_mouth', (0, 0.094 * s, 0.050 * s), (0.021 * s, 0.006 * s, 0.0045 * s), toon('mouthc', hx('8e2f2a')), parent=hd, seg=10)['same_idx'] = name + '_head'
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


SK = SKINS
def talk(nm, f0, f1):
    """mouth opens and closes while the line is spoken"""
    m_ = bpy.data.objects[nm + '_mouth']; b_ = m_.scale[2]
    drv(m_, 'scale', 2, f'{b_:.5f}+({b_ * 2.6:.5f}*abs(sin(frame*0.55))*(0.6+0.4*sin(frame*0.23)) if {f0}<=frame<={f1} else 0)')
def pose(nm, sd_, sh=(0, 0, 0), el=(0, 0, 0), dr=None):
    s_ = bpy.data.objects[f'{nm}_sh{sd_}']; e_ = bpy.data.objects[f'{nm}_el{sd_}']
    for o_ in (s_, e_): o_.animation_data_clear()
    s_.rotation_euler = sh; e_.rotation_euler = el
    if dr: drv(s_, 'rotation_euler', 0, dr[0]); drv(e_, 'rotation_euler', 0, dr[1])
CW = [hx('3f5f8f'), hx('b9473f'), hx('e2d6b8'), hx('4d7a5a'), hx('7b6a9a'), hx('d9a441'), hx('c9826a'), hx('2f4858'), hx('8fb2d8'), hx('f0e6d0')]
QX = FX - 1.05
# queue along the wall from the machine toward the camera
for i in range(9):
    rr = random.Random(720 + i)
    p = person(f'q{i}', CW[(i * 3 + 1) % 10], rr.choice(P['pants']), walk=False, rr=rr, face=True, top='jacket' if i % 2 else 'shirt', bag=rr.choice(['', 'strap', 'back']), hair=['long', 'short', 'pony', 'short', 'bun', 'cap', 'long', 'short', 'pony'][i], skin=SK[i % 4])
    p.location = (QX + rr.uniform(-0.2, 0.15), THW_Y1 + 0.5 + i * 0.85, 0)
    drv(p, 'rotation_euler', 2, f'{(0.5 if i % 3 else 2.6) + rr.uniform(-0.3, 0.3):.3f}+0.3*sin(frame*0.035+{i})')
    if i % 4 == 1: phone(f'q{i}')
k_ = person('qkid', hx('e3b04b'), hx('34374a'), scale=0.6, walk=False, bag='', hair='pony', face=True, rr=random.Random(260)); bpy.data.objects['qkid_hd'].scale = (1.35, 1.35, 1.35)
k_.location = (QX - 0.6, THW_Y1 + 2.0, 0); drv(k_, 'rotation_euler', 2, '0.6+0.5*sin(frame*0.06)')
# a group waiting at the door, and people walking in and out
for i, (dx, y_, rz_) in enumerate(((-0.7, 24.3, -1.2), (-1.2, 25.1, -2.2), (-0.6, 26.0, -1.6))):
    rr = random.Random(760 + i); p = person(f'g{i}', CW[(i * 2 + 3) % 10], rr.choice(P['pants']), walk=False, rr=rr, face=True, bag='', hair=['short', 'long', 'bun'][i]); p.location = (FX + dx, y_, 0)
    drv(p, 'rotation_euler', 2, f'{rz_}+0.3*sin(frame*0.04+{i * 2})')
# the person at the number machine, pressing a key then taking the ticket
u = person('mp', hx('c8443a'), hx('34374a'), walk=False, bag='back', hair='short', face=True, top='jacket', rr=random.Random(5)); u.location = (FX - 0.86, MY + 0.1, 0); u.rotation_euler = (0, 0, math.radians(-90))
pose('mp', 1, dr=('1.02+0.10*sin(frame*0.35)*(1 if frame<552 else 0)-0.32*min(1,max(0,(frame-552)/10))', '0.72-0.1*min(1,max(0,(frame-552)/10))'))
for i in range(20):
    rr = random.Random(300 + i); d = 1 if i % 2 else -1
    mover(f'wl{i}', rr.choice(CLO), rr.uniform(-5.4, -4.2), rr.uniform(0, 70), rr.uniform(0.85, 1.3), d, -15.0, 75.0, rr=rr, kid=(i % 9 == 4))
for i in range(6):
    rr = random.Random(340 + i); d = 1 if i % 2 else -1
    mover(f'wr{i}', rr.choice(CLO), rr.uniform(4.0, 4.4), rr.uniform(0, 21), rr.uniform(0.85, 1.2), d, -15.0, 21.0, rr=rr)
for i in range(5):
    rr = random.Random(380 + i); p = mover(f'tk{i}', rr.choice(CLO), 3.75 - (i % 2) * 0.5, 22.0 + i * 5.0, 0.9, 1 if i % 2 else -1, 10.0, 48.0, rr=rr); carrier(f'tk{i}', rr)
# diners with spoons
GF = [(100 + k, x - IX, y_) for k, (x, y_) in enumerate(GF_TABLES)]
def diner(nm, x, y_, rz_, rr, face=True, col=None, **kw):
    p = person(nm, col or rr.choice(CLO), rr.choice(P['pants']), walk=False, sit=True, seat=0.47, rr=rr, bag='', shadow=False, face=face, **kw)
    p.location.x = x; p.location.y = y_; p.rotation_euler = (0, 0, rz_)
    per = rr.uniform(60, 90); ph = rr.uniform(0, 6); w_ = 2 * math.pi / per
    pose(nm, 1, dr=(f'0.6+0.5*max(0,sin(frame*{w_:.4f}+{ph:.2f}))', f'0.95+0.95*max(0,sin(frame*{w_:.4f}+{ph:.2f}))'))
    pose(nm, -1, sh=(0.6, 0, 0.1), el=(0.9, 0, 0))
    prim('cyl', f'{nm}_spn', (0, 0.05, -0.31), (0.007, 0.007, 0.06), PORC, parent=bpy.data.objects[f'{nm}_el1'], rot=(1.3, 0, 0), seg=6)
    hd = bpy.data.objects[f'{nm}_hd']; hd.animation_data_clear(); drv(hd, 'rotation_euler', 0, f'-0.18-0.14*max(0,sin(frame*{w_:.4f}+{ph:.2f}))'); drv(hd, 'rotation_euler', 2, f'0.25*sin(frame*0.025+{ph:.2f})')
    return p
for k, x, y_ in [(k, *TABLES[k]) for k in range(len(TABLES))] + GF:
    for sd_ in (-1, 1):
        rr = random.Random(500 + k * 2 + (sd_ > 0)); diner(f'd{k}{"r" if sd_ > 0 else "l"}', IX + x + sd_ * 0.72, y_, math.radians(90 if sd_ > 0 else -90), rr)
# family of five round the big table: grandparents, parents, a girl
GREY = hx('b9b6b2')
fam = (('fgm', -0.42, 0.68, math.pi, hx('7b4a6a'), 'bun', GREY, 0.93), ('fgp', 0.42, 0.68, math.pi, hx('4d7a5a'), 'short', GREY, 0.97), ('fmo', -1.02, 0.02, -math.pi / 2, hx('d9a441'), 'long', None, 0.95), ('fda', 1.02, 0.02, math.pi / 2, hx('3f5f8f'), 'short', None, 1.0))
for i, (nm, dx, dy, rz_, c_, hr_, hc, s_) in enumerate(fam):
    diner(nm, FTX + dx, FTY + dy, rz_, random.Random(810 + i), col=c_, hair=hr_, hair_col=hc, scale=s_, top='shirt')
    boxes_obj(nm + '_st', [(FTX + dx, FTY + dy, 0.44, 0.42, 0.42, 0.05, 0), (FTX + dx, FTY + dy, 0.22, 0.05, 0.05, 0.44, 1)], [STOOL, STEEL])
kd = person('fkid', hx('e0533f'), hx('34374a'), scale=0.68, walk=False, face=True, bag='', hair='pony', rr=random.Random(77), sit=True, seat=0.66, shadow=False); kd.location.x = FTX; kd.location.y = FTY + 0.66; kd.rotation_euler = (0, 0, math.pi)
bpy.data.objects['fkid_hd'].scale = (1.3, 1.3, 1.3); pose('fkid', 1, dr=('1.2+0.5*sin(frame*0.16)', '0.8+0.3*sin(frame*0.16)')); pose('fkid', -1, dr=('1.2-0.5*sin(frame*0.16)', '0.8-0.3*sin(frame*0.16)'))
bowl('fam_b', FTX, FTY, 0.78, 0.13, SES)
for j in range(5): tongy(f'famt{j}', FTX + 0.06 * math.cos(j * 1.26), FTY + 0.06 * math.sin(j * 1.26), 0.88, 0.028)
steam('stmf', FTX, FTY + 0.05, 0.92, 2, 0.4, 0.04)
# servers with trays of bowls
for i, (x, d) in enumerate(((-3.1, 1), (3.1, -1))):
    rr = random.Random(560 + i); p = mover(f'ws{i}', hx('8a2f2a'), IX + x, -1.0 + i * 3, 0.75, d, -3.5, 5.8, rr=rr, hair='short')
    for sd_ in (1, -1): pose(f'ws{i}', sd_, sh=(0.25, 0, 0), el=(1.45, 0, 0))
    tr = prim('box', f'ws{i}_tray', (-0.2, 0.1, -0.31), (0.24, 0.17, 0.01), DKW, parent=bpy.data.objects[f'ws{i}_el1'], rot=(-1.6, 0, 0))
    for j in range(2): prim('frustum', f'ws{i}_b{j}', (-0.1 + j * 0.2, 0, 3.0), (0.3, 0.35, 3.0), PORC, parent=tr, rot=(math.pi, 0, 0), seg=14).scale = (0.33, 0.4, 3.5)
# ---- office people ----
WK = person('wk', hx('8fb2d8'), hx('34374a'), walk=False, bag='', hair='long', face=True, top='shirt', skin=SK[0], rr=random.Random(3)); WK.location = (IO + 0.05, -0.15, 0)
for sd_ in (-1, 1): pose('wk', sd_, sh=(0.5, sd_ * 0.0, -sd_ * 0.42), el=(1.75, 0, 0))
drv(bpy.data.objects['wk_sh1'], 'rotation_euler', 0, '0.5+0.06*sin(frame*0.3)'); drv(bpy.data.objects['wk_sh-1'], 'rotation_euler', 0, '0.5+0.06*sin(frame*0.3)')
bpy.data.objects['wk_hd'].animation_data_clear(); drv(bpy.data.objects['wk_hd'], 'rotation_euler', 0, '0.04*sin(frame*0.22)'); drv(bpy.data.objects['wk_hd'], 'rotation_euler', 1, '0.12*sin(frame*0.09)')
BO = person('bo', hx('2f3a56'), hx('2c2c30'), walk=False, sit=True, seat=0.5, bag='', hair='short', face=True, top='shirt', skin=SK[1], hair_col=hx('6a6668'), shadow=False, rr=random.Random(9)); BO.location.x = IO; BO.location.y = 2.0; BO.rotation_euler = (0, 0, math.pi)
prim('box', 'bo_tie', (0, 0.108, 1.2), (0.022, 0.008, 0.17), toon('tie', hx('c8443a')), parent=BO); prim('box', 'bo_sh', (0, 0.1, 1.33), (0.06, 0.008, 0.06), WHITE, parent=BO)
for sd_ in (-1, 1): prim('cyl', f'bo_gl{sd_}', (sd_ * 0.034, 0.108, 0.112), (0.028, 0.026, 0.002), STEEL, parent=bpy.data.objects['bo_hd'], rot=(math.pi / 2, 0, 0), seg=16)['same_idx'] = 'bo_head'
for sd_ in (-1, 1): bpy.data.objects[f'bo_eye{sd_}'].location.y = 0.113
pose('bo', -1, sh=(0.55, 0, 0.15), el=(1.0, 0, 0)); pose('bo', 1, sh=(1.15, 0, 0), el=(1.35, 0, 0)); drv(bpy.data.objects['bo_el1'], 'rotation_euler', 1, '0.45*sin(frame*0.42)')
bpy.data.objects['bo_hd'].animation_data_clear(); drv(bpy.data.objects['bo_hd'], 'rotation_euler', 2, '0.34*sin(frame*0.36)*(1 if frame<748 else 0.15)')
for i, (x, y_, rz_) in enumerate(((-3.0, -3.3, 0.3), (2.8, -3.5, -0.2))):
    p = diner(f'ow{i}', IO + x, y_, rz_, random.Random(830 + i))
    pose(f'ow{i}', 1, dr=('0.62+0.05*sin(frame*0.5)', '1.0+0.06*sin(frame*0.7)')); bpy.data.objects[f'ow{i}_spn'].hide_render = True
# pointing hand for the calendar shot (frames 780-849): moves from 22 to 25
ha = empty('ptr', (CX, CWY - 0.2, CZ)); d22 = (CX - 0.6 + 2 * 0.2, CZ + 0.27 - 3 * 0.19); d25 = (CX - 0.6 + 5 * 0.2, CZ + 0.27 - 3 * 0.19)
drv(ha, 'location', 0, f'{d22[0]:.3f}+{d25[0] - d22[0]:.3f}*(0.5-0.5*cos(3.1416*min(1,max(0,(frame-808)/14))))+0.004*sin(frame*0.4)'); ha.location.z = d22[1] - 0.10
prim('cyl', 'ptr_f', (0.0, 0.07, 0.055), (0.0125, 0.0125, 0.05), toon('skinp', SK[1]), rot=(0.25, 0, 0), parent=ha, seg=10); prim('sph', 'ptr_h', (0.012, 0.05, -0.03), (0.048, 0.03, 0.052), toon('skinp', SK[1]), parent=ha, seg=14)
for j in range(3): prim('sph', f'ptr_k{j}', (0.018 + j * 0.016, 0.03, 0.006), (0.012, 0.016, 0.022), toon('skinp', SK[1]), parent=ha, seg=8)
prim('cyl', 'ptr_a', (0.05, 0.02, -0.24), (0.05, 0.05, 0.18), toon('sleeve', hx('2f3a56')), rot=(0.1, -0.2, 0), parent=ha, seg=14); prim('cyl', 'ptr_c', (0.022, 0.035, -0.085), (0.044, 0.044, 0.018), WHITE, rot=(0.1, -0.2, 0), parent=ha, seg=14)
for o_ in bpy.data.objects:
    if o_.name.startswith('ptr_'):
        for f_, v_ in ((0, True), (780, False), (850, True)): o_.hide_render = v_; o_.keyframe_insert('hide_render', frame=f_)
talk('wk', 670, 719); talk('bo', 720, 779)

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
SH = [
 ('S1', 0, 59, [(H1 + 0.02, HY - 0.66, 1.46), (H1 + 0.02, HY - 0.02, 0.95)], [(H1 + 0.02, HY - 0.60, 1.40), (H1 + 0.02, HY - 0.02, 0.97)], 30),
 ('S2', 60, 139, [(-3.2, 27.6, 1.6), (6.0, 26.6, 3.3)], [(-1.6, 27.2, 1.6), (6.0, 26.5, 3.2)], 22),
 ('S3', 140, 249, [(-1.6, 37.2, 1.7), (5.7, 26.6, 3.0)], [(-1.2, 34.4, 1.7), (5.8, 26.3, 3.1)], 24),
 ('S4', 250, 319, [(H2 - 0.10, HY - 0.70, 1.42), (H2, HY + 0.04, 0.92)], [(H2 + 0.04, HY - 0.60, 1.36), (H2, HY + 0.04, 0.92)], 28),
 ('S5', 320, 399, [(H2, HY - 0.44, 1.50), (H2, HY + 0.02, 0.88)], [(H2, HY - 0.40, 1.42), (H2, HY + 0.02, 0.88)], 28),
 ('S6', 400, 459, [(FTX - 0.25, FTY - 1.75, 1.62), (FTX, FTY + 0.3, 1.02)], [(FTX + 0.1, FTY - 1.5, 1.58), (FTX, FTY + 0.3, 1.0)], 19),
 ('S7', 460, 529, [(H3 + 0.12, HY - 0.68, 1.40), (H3, HY + 0.02, 0.92)], [(H3 - 0.02, HY - 0.60, 1.34), (H3, HY + 0.02, 0.92)], 29),
 ('S8', 530, 599, [(FX - 2.5, MY - 1.5, 1.62), (FX - 0.4, MY + 0.05, 1.5)], [(FX - 2.2, MY - 1.3, 1.62), (FX - 0.4, MY + 0.02, 1.5)], 30),
 ('S9', 600, 669, [(IX - 6.2, -4.0, 2.0), (IX + 1.4, 4.6, 0.95)], [(IX - 5.7, -3.4, 1.95), (IX + 1.6, 4.6, 0.95)], 22),
 ('S10', 670, 719, [(IO + 0.45, 1.55, 1.55), (IO + 0.03, -0.3, 1.42)], [(IO + 0.35, 1.35, 1.53), (IO + 0.03, -0.3, 1.44)], 36),
 ('S11', 720, 779, [(IO + 0.35, 0.15, 1.38), (IO - 0.12, 2.4, 1.36)], [(IO + 0.25, 0.35, 1.38), (IO - 0.12, 2.4, 1.38)], 33),
 ('S12', 780, 849, [(CX + 0.12, CWY - 2.1, CZ), (CX, CWY, CZ - 0.05)], [(CX + 0.04, CWY - 1.8, CZ - 0.05), (CX, CWY, CZ - 0.12)], 29),
]
CO = {}
for nm, a_, b_, k0, k1, ln in SH:
    CO[nm] = cam(nm, [(a_, *k0), (b_, *k1)], lens=ln); mk = sc.timeline_markers.new(nm, frame=a_); mk.camera = CO[nm]
sc.camera = CO['S1']
sc.frame_end = 849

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
