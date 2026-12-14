# Hong Kong Disneyland, Penny's Bay, Lantau - by day at Christmas. Adapted from the Temple Street / Brands Expo v6 ink scenes (HK Unlocked, Blender 4.2)
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
# Sets (no characters, no logos): Main Street, USA with pastel Victorian shopfronts and the Castle of Magical Dreams at the end,
#   Town Square with the big Christmas tree, the Main Street Station building, the entrance turnstiles and fountain plaza,
#   and the MTR Disneyland Resort station (open-air platform, Victorian canopy, pink Disneyland Resort Line signs) with a train.
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(14)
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
# PARK (x across, y toward the castle):
#   y -78..-46 entrance plaza with the round fountain (y -64), turnstile row at y -44 under a long canopy
#   y -40..-30 Main Street Station: railway embankment building with clock tower, two arched tunnels (x +-6)
#   y -28..0   Town Square, Christmas tree at (0, -14)
#   y 0..74    Main Street, USA: two/three-storey pastel shopfronts, striped awnings, gas lamps, wreaths
#   y 112      Castle of Magical Dreams (spires: blue, gold, rose), green Lantau hills all round
# STATION (x offset SX0 = 420): MTR Disneyland Resort station, open-air platform along y, train on x = SX0 - 3
# plate frames 0..524 at 30 fps: S1 Main Street to the castle 0-109, S2 entrance turnstiles 110-219, S3 Town Square tree 220-309,
#   S4 Disneyland Resort station + train 310-444, S5 turnstile close-up (HKID + card) 445-524
# =====================================================================================
GROUND = bpy.data.collections.new('Ground'); sc.collection.children.link(GROUND)
ROAD_C = hx('b98d74'); WALK_C = hx('d9cbb6'); PAVE_C = hx('d6c8b2'); PLAZA_C = hx('cdbda6')
boxes_obj('mainst_road', [(0, 37, -0.05, 9.0, 80, 0.1, 0)], [ground_mat('brickroad', ROAD_C, slab=(0.24, 0.12), mortar=0.82)], coll=GROUND)
boxes_obj('mainst_walks', [(sx * 6.0, 37, 0.06, 3.0, 80, 0.12, 0) for sx in (-1, 1)], [ground_mat('walk', WALK_C, slab=(0.5, 0.5), mortar=0.78)], coll=GROUND)
boxes_obj('square', [(0, -14, 0.03, 70, 32, 0.06, 0), (0, 92, 0.03, 80, 40, 0.06, 0)], [ground_mat('square', PAVE_C, slab=(0.8, 0.8), mortar=0.8)], coll=GROUND)
boxes_obj('plaza', [(0, -66, 0.03, 90, 46, 0.06, 0)], [ground_mat('plaza', PLAZA_C, slab=(1.2, 1.2), mortar=0.78)], coll=GROUND)
boxes_obj('lawns', [(sx * 30, 40, 0.02, 40, 140, 0.04, 0) for sx in (-1, 1)] + [(0, 170, 0.02, 200, 80, 0.04, 0)], [toon('lawn', hx('8fb878'), mottle=0.12)])
SHADOW_M = None
def contact_shadow(name, parent, rx=0.42, ry=0.32, z=0.012, loc=(0, 0, 0)):
    global SHADOW_M
    if SHADOW_M is None: SHADOW_M = ground_mat('shadow', PAVE_C, slab=(0.8, 0.8), mortar=0.8, shadow=True)
    return prim('cyl', name, (loc[0], loc[1], z), (rx, ry, 0.002), SHADOW_M, coll=GROUND, seg=16, parent=parent)

WHITE = toon('trimwhite', hx('f6f1e6'), lit=0.4); CREAM = toon('cream', hx('efe3cb'))
GOLD = toon('gold', hx('d9a441'), warm=0.5); DKGREEN = toon('dkgreen', hx('2f5e4a')); GLASSD = toon('shopglass', hx('7f9aa6'))
FACADE = [hx('e9b9a5'), hx('a9cdb8'), hx('f0d88e'), hx('b9b2d6'), hx('9cc3dc'), hx('e6a6a8'), hx('f1c8a0'), hx('c4d9a0')]
AWN = [(hx('c8443a'), hx('f6f1e6')), (hx('2f6f5a'), hx('f6f1e6')), (hx('3f6fa8'), hx('f6f1e6')), (hx('d9a441'), hx('f6f1e6'))]

# ---------------- Main Street, USA: shopfront blocks both sides ----------------
def shopfront(side, y0, L, h, seed):
    rr = random.Random(seed); col = FACADE[seed % len(FACADE)]
    fx = side * 7.6                                   # facade plane (front face toward the street)
    wall = toon(f'fac{seed % len(FACADE)}', col)
    bx = [(side * 11.0, y0 + L / 2, h / 2, 6.8, L - 0.1, h, 0)]                  # block
    bx += [(fx + side * -0.05, y0 + L / 2, h + 0.25, 0.5, L, 0.5, 1)]          # cornice
    bx += [(fx + side * -0.02, y0 + L / 2, 3.55, 0.3, L, 0.25, 1)]             # first-floor string course
    nwin = max(2, int(L / 2.2))
    for k in range(nwin):
        wy = y0 + (k + 0.5) * L / nwin
        for z in ([5.3, 8.1] if h > 9 else [5.3]):
            bx += [(fx + side * -0.04, wy, z, 0.12, 0.95, 1.6, 1), (fx + side * -0.09, wy, z, 0.12, 0.72, 1.38, 2)]
            bx += [(fx + side * -0.12, wy, z + 0.95, 0.2, 1.15, 0.18, 1)]       # pediment ledge
    bx += [(fx + side * -0.06, y0 + L / 2, 1.55, 0.12, L - 1.0, 2.5, 2)]       # big shop window
    for k in range(int(L / 1.6)):                                                # window mullions
        bx += [(fx + side * -0.14, y0 + 0.5 + k * 1.6, 1.55, 0.08, 0.08, 2.5, 1)]
    boxes_obj(f'shop{seed}', bx, [wall, WHITE, GLASSD])
    a, b = AWN[seed % len(AWN)]                                                 # striped awning: stepped slope + scalloped valance
    ab = []
    for k in range(int(L / 0.6)):
        yk = y0 + 0.3 + k * 0.6
        for j in range(3):
            ab.append((fx - side * (0.3 + j * 0.5), yk, 3.25 - j * 0.16, 0.52, 0.6, 0.06, k % 2))
        ab.append((fx - side * 1.55, yk, 2.98, 0.05, 0.6, 0.32, k % 2))
    boxes_obj(f'awn{seed}', ab, [toon(f'awa{seed % 4}', a), toon('awb', b)])
    if rr.random() < 0.45:                                                       # corner turret / gable
        prim('cyl', f'tur{seed}', (fx + side * 0.6, y0 + 0.9, h + 1.0), (0.9, 0.9, 1.2), wall, seg=12)
        prim('cone', f'turr{seed}', (fx + side * 0.6, y0 + 0.9, h + 3.2), (1.05, 1.05, 1.1), toon(f'roof{seed % 3}', [hx('3f6a8a'), hx('6c4a6a'), hx('2f5e4a')][seed % 3]), seg=12)
    else:
        prim('box', f'gab{seed}', (fx + side * 0.2, y0 + L / 2, h + 0.9), (0.15, min(1.6, L / 3), 0.7), WHITE)
    # wreath with a red bow on the facade (Christmas)
    wr = prim('cyl', f'wreath{seed}', (fx - side * 0.12, y0 + L / 2, 4.3), (0.06, 0.55, 0.55), toon('wreath', hx('3f7a4a')), rot=(0, math.pi / 2, 0), seg=14)
    wr.rotation_euler = (0, math.pi / 2, 0); wr.scale = (0.55, 0.55, 0.06)
    prim('box', f'bow{seed}', (fx - side * 0.2, y0 + L / 2, 3.85), (0.05, 0.22, 0.12), toon('bowred', hx('c8323a')))

y = 2.0; si = 0
while y < 70:
    for side in (-1, 1):
        L = R.uniform(6.5, 10.5) if side < 0 else R.uniform(6.0, 10.0)
        shopfront(side, y + (0 if side < 0 else R.uniform(-1, 1)), L, R.choice([8.2, 9.4, 10.6, 11.8]), 10 + si); si += 1
    y += 9.6
# gas lamps with Christmas wreaths, and garland swags along the street
for yy in range(4, 72, 8):
    for sx in (-1, 1):
        x = sx * 4.9
        prim('cyl', f'gl{yy}{sx}', (x, yy, 1.9), (0.07, 0.07, 1.9), DKGREEN, seg=8)
        prim('cyl', f'glb{yy}{sx}', (x, yy, 0.25), (0.16, 0.16, 0.25), DKGREEN, seg=8)
        prim('frustum', f'glh{yy}{sx}', (x, yy, 4.05), (0.2, 0.2, 0.28), toon('lampglass', hx('f3ead0'), lit=0.6), seg=6, rot=(math.pi, 0, 0))
        prim('cone', f'glc{yy}{sx}', (x, yy, 4.5), (0.26, 0.26, 0.18), DKGREEN, seg=6)
        prim('cyl', f'glw{yy}{sx}', (x - sx * 0.08, yy, 3.0), (0.32, 0.32, 0.05), toon('wreath', hx('3f7a4a')), seg=12, rot=(0, math.pi / 2, 0))
        prim('box', f'glr{yy}{sx}', (x - sx * 0.16, yy, 2.75), (0.03, 0.12, 0.08), toon('bowred', hx('c8323a')))
# bunting / garland swags between the facades every 16 m
for yy in range(12, 70, 20):
    pts = [(-7.4 + k * 14.8 / 14, yy, 7.3 - 0.9 * math.sin(math.pi * k / 14)) for k in range(15)]
    bx = []
    for k in range(14):
        (x0, y0, z0), (x1, y1, z1) = pts[k], pts[k + 1]
        bx.append(((x0 + x1) / 2, yy, (z0 + z1) / 2, 1.1, 0.12, 0.12, 0))
        bx.append(((x0 + x1) / 2, yy, (z0 + z1) / 2 - 0.25, 0.3, 0.04, 0.4, 1 + k % 3))
    boxes_obj(f'swag{yy}', bx, [toon('wreath', hx('3f7a4a')), toon('bowred', hx('c8323a')), GOLD, WHITE])

# ---------------- Castle of Magical Dreams at the end of the street ----------------
CY = 100.0
CASTLE0 = len(bpy.data.objects)
CW = toon('castlewall', hx('efe6d6')); CW2 = toon('castlewall2', hx('e2d6c2'))
CBLUE = toon('castleblue', hx('3f72b5')); CBLUE2 = toon('castleblue2', hx('5f93c9')); CROSE = toon('castlerose', hx('d8a0ae'))
CGOLD = toon('castlegold', hx('e0b04a'), warm=0.6)
boxes_obj('castle_base', [(0, CY, 3.0, 46, 16, 6.0, 0), (0, CY - 8.5, 1.0, 14, 4, 2.0, 1), (0, CY - 8.7, 3.2, 5.0, 1.0, 4.2, 2),
                          (0, CY, 9.5, 26, 11, 7.0, 0), (0, CY + 1, 15.5, 14, 8, 5.0, 0)] +
          [(-23 + k * 2.0, CY - 8.1, 6.4, 1.0, 0.8, 0.8, 0) for k in range(24)] + [(-13 + k * 2.0, CY - 5.6, 13.4, 1.0, 0.8, 0.8, 0) for k in range(14)] +
          [(0, CY - 5.55, 12.4, 26.2, 0.3, 0.4, 3), (0, CY - 8.05, 5.8, 46.2, 0.3, 0.4, 3)],
          [CW, CW2, toon('castledoor', hx('5a4a6a')), CGOLD])
def ctower(name, x, y, r, h, roof_h, mat, z0=0.0, seg=14):
    prim('cyl', name, (x, y, z0 + h / 2), (r, r, h / 2), CW, seg=seg)
    prim('cyl', name + 'b', (x, y, z0 + h + 0.2), (r * 1.12, r * 1.12, 0.3), CGOLD, seg=seg)
    prim('cone', name + 'r', (x, y, z0 + h + 0.5 + roof_h / 2), (r * 1.18, r * 1.18, roof_h / 2), mat, seg=seg)
    prim('cyl', name + 'f', (x, y, z0 + h + 0.5 + roof_h + 0.6), (0.06, 0.06, 0.7), CGOLD, seg=6)
    prim('sph', name + 'k', (x, y, z0 + h + 0.5 + roof_h + 0.15), (0.22, 0.22, 0.22), CGOLD, seg=8)
ctower('ct_main', 0, CY + 1, 2.6, 26, 13, CBLUE)                        # tall central spire
ctower('ct_l1', -5.5, CY - 1, 1.6, 20, 7, CBLUE2); ctower('ct_r1', 5.5, CY - 1, 1.6, 20, 7, CBLUE2)
ctower('ct_l2', -10.5, CY - 3, 1.3, 15, 5.5, CROSE); ctower('ct_r2', 10.5, CY - 3, 1.3, 15, 5.5, CROSE)
ctower('ct_l3', -18, CY - 6, 1.5, 10, 5, CBLUE); ctower('ct_r3', 18, CY - 6, 1.5, 10, 5, CBLUE)
ctower('ct_g1', -2.6, CY - 4.5, 0.8, 18, 4.5, CGOLD); ctower('ct_g2', 2.6, CY - 4.5, 0.8, 18, 4.5, CGOLD)
ctower('ct_b1', -7.5, CY + 4, 1.2, 22, 5, CBLUE); ctower('ct_b2', 7.5, CY + 4, 1.2, 22, 5, CBLUE)
for k, x in enumerate((-8, -4, 4, 8)):                              # tall arched windows
    prim('box', f'cwin{k}', (x, CY - 5.6, 10.0), (0.5, 0.08, 1.4), toon('castlewin', hx('6a86b0')))
prim('box', 'cwin_c', (0, CY - 3.1, 16.0), (0.9, 0.08, 1.8), toon('castlewin', hx('6a86b0')))
CE = empty('castle_scale', (0, CY, 0))
for o_ in list(bpy.data.objects)[CASTLE0:]:
    if o_ is CE or o_.parent is not None: continue
    o_.location = o_.location - CE.location; o_.parent = CE
CE.scale = (1.45, 1.45, 1.45)
# castle forecourt: flower beds and the hub trees
for k in range(10):
    a = k / 10 * 2 * math.pi
    prim('cyl', f'bed{k}', (math.cos(a) * 9, 74 + math.sin(a) * 5, 0.25), (1.6, 1.0, 0.25), toon('flowerbed', [hx('c8443a'), hx('f0d88e'), hx('e6a6a8')][k % 3], mottle=0.2), seg=12)

# ---------------- Lantau hills behind everything (no sea in the park shots) ----------------
HILL = [hx('6f9a6a'), hx('7fa878'), hx('5f8a62'), hx('8db384')]
for k in range(22):
    a = (k / 22) * 2 * math.pi; r_ = R.uniform(210, 250)
    x, y_ = math.cos(a) * r_, 40 + math.sin(a) * r_
    s_ = R.uniform(45, 85)
    prim('ico', f'hill{k}', (x, y_, -s_ * 0.35), (s_ * 1.4, s_, s_ * R.uniform(0.6, 0.85)), toon(f'hill{k % 4}', HILL[k % 4], mottle=0.12), rot=(0, 0, R.uniform(0, 3)))

# ---------------- park trees ----------------
TREE_C = [hx('3f7a4a'), hx('4f8a55'), hx('3a6a45'), hx('5f9060')]
def tree(x, y, h, seed):
    rr = random.Random(seed)
    prim('cyl', f'trunk{seed}', (x, y, h * 0.32), (0.2, 0.2, h * 0.32), toon('trunk', hx('6a5040')), seg=8)
    for k in range(rr.randint(3, 4)):
        r_ = h * rr.uniform(0.24, 0.32)
        o = prim('ico', f'crown{seed}_{k}', (x + rr.uniform(-1, 1) * h * 0.16, y + rr.uniform(-1, 1) * h * 0.16, h * rr.uniform(0.62, 0.84)),
                 (r_, r_, r_ * 0.85), toon(f'leaf{seed % 4}', TREE_C[seed % 4]), rot=(rr.uniform(0, 3), rr.uniform(0, 3), rr.uniform(0, 3)))
        drv(o, 'rotation_euler', 2, f'{o.rotation_euler[2]:.2f}+0.02*sin(frame*0.05+{seed + k})')
ti = 0
for x, y_ in [(-20, 80), (20, 80), (-42, 96), (42, 96), (-30, 70), (30, 70), (-30, 40), (30, 40), (-30, 15), (30, 15),
              (-26, -6), (26, -6), (-26, -22), (26, -22), (-34, -58), (34, -58), (-24, -74), (24, -74), (-40, -40), (40, -40)]:
    tree(x, y_, R.uniform(7, 10), 900 + ti); ti += 1

# ---------------- Town Square: the big Christmas tree (y -14) ----------------
TX, TY = 0.0, -14.0
prim('cyl', 'xt_base', (TX, TY, 0.45), (2.6, 2.6, 0.45), toon('xtbase', hx('c8323a')), seg=20)
prim('cyl', 'xt_base2', (TX, TY, 0.95), (2.2, 2.2, 0.08), GOLD, seg=20)
XG = [hx('2f6a48'), hx('3a7a52'), hx('2a5e40')]
for k in range(7):
    z = 1.4 + k * 1.55; r_ = 3.3 - k * 0.42
    prim('cone', f'xt{k}', (TX, TY, z + 1.2), (r_, r_, 1.3), toon(f'xtg{k % 3}', XG[k % 3]), seg=16)
ORN = [toon('ornred', hx('d33a3a'), lit=0.3), toon('orngold', hx('e8b64a'), lit=0.4), toon('ornwhite', hx('f6f1e6'), lit=0.5), toon('ornblue', hx('4f86c6'), lit=0.3)]
rr = random.Random(77)
for k in range(64):
    lev = rr.uniform(0, 1); z = 1.6 + lev * 10.3; r_ = (3.2 - lev * 2.9) * 0.93; a = rr.uniform(0, 2 * math.pi)
    o = prim('sph', f'orn{k}', (TX + math.cos(a) * r_, TY + math.sin(a) * r_, z), (0.2, 0.2, 0.2), ORN[k % 4], seg=8)
    o['same_idx'] = 'xt%d' % min(6, int(lev * 7))
# gold ribbon spiral and the star
for k in range(40):
    u = k / 40; z = 1.7 + u * 10.0; r_ = (3.25 - u * 2.9) * 0.98; a = u * 4.5 * 2 * math.pi
    o = prim('box', f'rib{k}', (TX + math.cos(a) * r_, TY + math.sin(a) * r_, z), (0.28, 0.08, 0.06), GOLD, rot=(0, 0.25, a + math.pi / 2))
    o['same_idx'] = 'xt%d' % min(6, int(u * 7))
star = empty('star', (TX, TY, 13.4))
for k in range(5):
    a = k / 5 * 2 * math.pi
    o = prim('cone', f'star{k}', (math.sin(a) * 0.35, 0, math.cos(a) * 0.35), (0.18, 0.06, 0.4), toon('stargold', hx('f2c24a'), lit=0.6), seg=4,
             rot=(0, a, 0), parent=star)
drv(star, 'rotation_euler', 2, 'frame*0.02')
# gift boxes round the tree
for k in range(10):
    a = k / 10 * 2 * math.pi + 0.2; s_ = 0.35 + (k % 3) * 0.12
    boxes_obj(f'gift{k}', [(TX + math.cos(a) * 3.2, TY + math.sin(a) * 3.2, s_ / 2 + 0.06, s_ * 2, s_ * 2, s_, 0),
                           (TX + math.cos(a) * 3.2, TY + math.sin(a) * 3.2, s_ / 2 + 0.06, s_ * 2.05, 0.1, s_ * 1.02, 1)],
              [toon(f'gb{k % 3}', [hx('c8323a'), hx('3f72b5'), hx('f6f1e6')][k % 3]), GOLD])
# Town Square buildings either side (City Hall / Fire station feel)
boxes_obj('ts_left', [(-22, -14, 5.0, 10, 22, 10, 0), (-16.9, -14, 10.3, 0.5, 22, 0.6, 1), (-16.95, -14, 1.6, 0.15, 14, 2.6, 2)],
          [toon('fac_ts1', hx('e9c9a8')), WHITE, GLASSD])
boxes_obj('ts_right', [(22, -14, 5.0, 10, 22, 10, 0), (16.9, -14, 10.3, 0.5, 22, 0.6, 1), (16.95, -14, 1.6, 0.15, 14, 2.6, 2)],
          [toon('fac_ts2', hx('c9d9c0')), WHITE, GLASSD])
prim('cyl', 'ts_flag', (0, -4, 6.0), (0.09, 0.09, 6.0), WHITE, seg=8)

# ---------------- Main Street Station (y -34): the railway building between the entrance and Town Square ----------------
ST_Y = -34.0
STW = toon('stationwall', hx('e7c79c')); STW2 = toon('stationbrick', hx('b8644a')); STROOF = toon('stationroof', hx('3f6a62'))
bx = [(sx * 14, ST_Y, 3.6, 20, 8, 7.2, 1) for sx in (-1, 1)]                    # brick embankment wings
bx += [(0, ST_Y, 5.0, 10, 9, 10.0, 0), (0, ST_Y, 10.4, 11, 9.6, 0.8, 2)]       # central pavilion
bx += [(sx * 6.0, ST_Y, 1.6, 2.8, 8.4, 3.2, 3) for sx in (-1, 1)]               # arched tunnel openings (dark)
bx += [(sx * 14, ST_Y, 7.4, 20.4, 8.4, 0.4, 0) for sx in (-1, 1)]               # stone coping on the wings
bx += [(sx * (4.5 + k * 2.4), ST_Y + fy * 4.05, 5.0, 1.0, 0.12, 1.6, 4) for sx in (-1, 1) for k in range(1) for fy in (-1, 1)]
for fy in (1,):
    for k in range(4):
        bx += [(-3.3 + k * 2.2, ST_Y + fy * 4.55, 6.8, 1.0, 0.12, 1.7, 4), (-3.3 + k * 2.2, ST_Y + fy * 4.6, 7.8, 1.25, 0.15, 0.22, 0)]
boxes_obj('station', bx, [STW, STW2, WHITE, toon('tunnel', hx('3a3440')), toon('stwin', hx('5f7a86'))])
prim('cone', 'st_roof', (0, ST_Y, 13.0), (7.8, 6.6, 2.4), STROOF, seg=4, rot=(0, 0, math.pi / 4))
boxes_obj('st_tower', [(0, ST_Y, 15.8, 3.0, 3.0, 4.2, 0), (0, ST_Y, 18.0, 3.4, 3.4, 0.3, 1)], [STW, WHITE])
prim('cone', 'st_tower_roof', (0, ST_Y, 19.6), (2.5, 2.5, 1.6), STROOF, seg=4, rot=(0, 0, math.pi / 4))
prim('cyl', 'st_fin', (0, ST_Y, 21.6), (0.06, 0.06, 0.5), GOLD, seg=6)
for fy in (-1, 1):                                                                # clock faces both sides
    prim('cyl', f'clock{fy}', (0, ST_Y + fy * 1.55, 16.2), (0.95, 0.95, 0.05), WHITE, rot=(math.pi / 2, 0, 0), seg=20)
    hh = prim('box', f'clockh{fy}', (0, ST_Y + fy * 1.62, 16.45), (0.05, 0.02, 0.32), toon('clockink', hx('2a2626')))
    mm = prim('box', f'clockm{fy}', (0.25, ST_Y + fy * 1.62, 16.2), (0.4, 0.02, 0.04), toon('clockink', hx('2a2626')))
    for o_ in (hh, mm): o_['same_idx'] = f'clock{fy}'
# railway on top of the embankment: rails and a parked old steam train
boxes_obj('rails', [(0, ST_Y + dy, 7.62, 48, 0.08, 0.06, 0) for dy in (-0.7, 0.7)], [toon('rail', hx('5d5d66'))])
# the name plate over the entrance side (plain painted lettering)
NAME_M = glow('nameink', (0.62, 0.16, 0.14))
text('st_name_zh', '香港迪士尼樂園', (0, ST_Y - 4.66, 9.35), 2.9, NAME_M)
text('st_name_en', 'HONG KONG DISNEYLAND', (0, ST_Y - 4.66, 7.95), 1.3, glow('nameink2', (0.18, 0.30, 0.28)))
boxes_obj('st_board', [(0, ST_Y - 4.6, 8.75, 9.8, 0.08, 2.6, 0)], [toon('board', hx('f6efdc'), lit=0.5)])
# flower bed embankment in front of the station (entrance side), red and white
boxes_obj('st_flowers', [(sx * 14, ST_Y - 5.0, 0.4, 18, 1.6, 0.8, k % 2) for k, sx in enumerate((-1, 1))] +
          [(sx * 14, ST_Y - 4.2, 1.2, 18, 0.4, 1.0, 2) for sx in (-1, 1)],
          [toon('fl_red', hx('cf3f3f'), mottle=0.25), toon('fl_white', hx('f3eee2'), mottle=0.2), toon('hedge', hx('3f7a4a'), mottle=0.2)])

# ---------------- entrance: turnstile row under a long canopy (y -44) ----------------
GT_Y = -44.0
TURN = toon('turnstile', hx('8a9a92')); TURNTOP = toon('turntop', hx('d8d4c8'), lit=0.3)
bx = []
for k in range(-6, 7):
    x = k * 2.0
    bx += [(x, GT_Y, 0.55, 0.55, 1.3, 1.1, 0), (x, GT_Y, 1.13, 0.6, 1.36, 0.06, 1)]
boxes_obj('turnstiles', bx, [TURN, TURNTOP])
GATE_ARMS = []
for k in range(-6, 6):                                       # rotating tripod arms between units
    a = empty(f'arm{k}', (k * 2.0 + 0.45, GT_Y, 0.95))
    for j in range(3):
        o = prim('cyl', f'armb{k}_{j}', (0.32, 0, 0), (0.03, 0.03, 0.32), toon('armsteel', hx('c8cdd0'), lit=0.5), seg=6, parent=a, rot=(0, math.pi / 2, 0))
        o.parent = a; o.location = (0.3 * math.cos(j * 2.094), 0, 0.3 * math.sin(j * 2.094)); o.rotation_euler = (0, math.pi / 2 - j * 2.094, 0)
    drv(a, 'rotation_euler', 0, f'{2.094:.3f}*floor(frame/{37 + k % 4})+{2.094:.3f}*min(1,(frame%{37 + k % 4})/8)')
    GATE_ARMS.append(a)
# canopy: posts and a long green-and-cream roof
boxes_obj('canopy', [(0, GT_Y, 3.6, 28, 3.6, 0.25, 0), (0, GT_Y, 3.85, 27, 3.0, 0.25, 1), (0, GT_Y - 1.82, 3.35, 28, 0.06, 0.45, 2)] +
          [(k * 2.0 - 1.0, GT_Y + dy, 1.75, 0.14, 0.14, 3.5, 3) for k in range(-6, 8) for dy in (-1.6, 1.6)],
          [toon('canopy', hx('3f7a62')), toon('canopy2', hx('f1e8d2')), toon('valance', hx('d9a441')), DKGREEN])
for k in range(-6, 8):                                          # scalloped valance
    prim('cyl', f'scal{k}', (k * 2.0 - 1.0, GT_Y - 1.86, 3.12), (0.95, 0.04, 0.2), toon('valance', hx('d9a441')), rot=(math.pi / 2, 0, 0), seg=16)
# cast member podiums at two lanes, and an info board
for x in (-2.95, 3.6):
    boxes_obj(f'podium{x}', [(x, GT_Y - 2.4, 0.55, 0.6, 0.45, 1.1, 0), (x, GT_Y - 2.4, 1.13, 0.7, 0.55, 0.06, 1)], [toon('podium', hx('6a4a36')), GOLD])
boxes_obj('entrance_sign', [(-9, GT_Y - 3.0, 1.2, 0.12, 0.12, 2.4, 0), (-7, GT_Y - 3.0, 1.2, 0.12, 0.12, 2.4, 0), (-8, GT_Y - 3.0, 2.0, 2.4, 0.08, 1.2, 1)],
          [DKGREEN, toon('board', hx('f6efdc'), lit=0.5)])
text('es_zh', '入口', (-8, GT_Y - 3.06, 2.28), 1.0, NAME_M, rot=(math.radians(90), 0, 0))
text('es_en', 'ENTRANCE', (-8, GT_Y - 3.06, 1.72), 0.62, glow('nameink2', (0.18, 0.30, 0.28)), rot=(math.radians(90), 0, 0))
# fountain plaza (y -64): round basin, centre column, sprays
FW = wash('waterwash', (0.85, 0.93, 0.98), 0.55)
prim('cyl', 'fount_basin', (0, -64, 0.4), (7.0, 7.0, 0.4), toon('basin', hx('d8ccb6')), seg=32)
prim('cyl', 'fount_water', (0, -64, 0.62), (6.5, 6.5, 0.2), toon('water', hx('8cc0d6'), lit=0.3, mottle=0.12), seg=32)
prim('cyl', 'fount_col', (0, -64, 1.6), (0.8, 0.8, 1.2), toon('basin', hx('d8ccb6')), seg=16)
prim('cyl', 'fount_bowl', (0, -64, 2.9), (2.2, 2.2, 0.2), toon('basin', hx('d8ccb6')), seg=24)
for k in range(10):
    a = k / 10 * 2 * math.pi
    o = prim('cone', f'spray{k}', (math.cos(a) * 4.2, -64 + math.sin(a) * 4.2, 1.5), (0.18, 0.18, 0.9), toon('spray', hx('e2f0f6'), lit=0.6), seg=8)
    drv(o, 'scale', 2, f'0.8+0.2*sin(frame*0.35+{k})')
o = prim('cone', 'spray_c', (0, -64, 4.4), (0.35, 0.35, 1.5), toon('spray', hx('e2f0f6'), lit=0.6), seg=8)
drv(o, 'scale', 2, '1.35+0.25*sin(frame*0.3)')
# palms round the plaza
def palm(x, y_, h, seed):
    prim('cyl', f'ptr{seed}', (x, y_, h / 2), (0.18, 0.18, h / 2), toon('palmtrunk', hx('a08060')), seg=8)
    for k in range(7):
        a = k / 7 * 2 * math.pi
        o = prim('box', f'pfr{seed}_{k}', (x + math.cos(a) * 1.3, y_ + math.sin(a) * 1.3, h - 0.2), (1.5, 0.28, 0.05), toon('palmleaf', hx('4f8a55')), rot=(0, 0.45, a))
        drv(o, 'rotation_euler', 1, f'0.45+0.05*sin(frame*0.07+{seed + k})')
for k, (x, y_) in enumerate([(-14, -56), (14, -56), (-18, -70), (18, -70), (-10, -76), (10, -76)]):
    palm(x, y_, R.uniform(6.5, 8), 50 + k)

# =====================================================================================
# STATION SET: MTR Disneyland Resort station (open-air, Victorian canopy), x around SX0
# =====================================================================================
SX0 = 420.0
boxes_obj('drl_platform', [(SX0, 0, 0.55, 7.0, 130, 1.1, 0)], [ground_mat('platform', hx('d4cbbd'), slab=(0.6, 0.6), mortar=0.8)], coll=GROUND)
boxes_obj('drl_edge', [(SX0 - 3.3, 0, 1.115, 0.35, 130, 0.02, 0), (SX0 - 3.05, 0, 1.115, 0.08, 130, 0.02, 1)],
          [toon('edgegrey', hx('b9b2a6')), toon('yline', hx('e8c040'))])
boxes_obj('drl_trackbed', [(SX0 - 6.2, 0, 0.1, 5.0, 200, 0.2, 0)] + [(SX0 - 6.2 + dx, 0, 0.3, 0.1, 200, 0.12, 1) for dx in (-0.72, 0.72)],
          [toon('ballast', hx('9a9286'), mottle=0.2), toon('rail', hx('5d5d66'))])
boxes_obj('drl_lawn', [(SX0 - 30, 0, 0.0, 40, 200, 0.04, 0), (SX0 + 24, 0, 0.0, 34, 200, 0.04, 0)], [toon('lawn', hx('8fb878'), mottle=0.12)])
CANW = toon('canopywhite', hx('f4f0e6'), lit=0.35); CANG = toon('canopygreen', hx('5e8f84'))
for k in range(12):
    yy = -36 + k * 6.5
    prim('cyl', f'dpost{k}', (SX0 + 0.8, yy, 2.9), (0.13, 0.13, 1.8), CANW, seg=10)
    prim('cyl', f'dpostc{k}', (SX0 + 0.8, yy, 4.75), (0.25, 0.25, 0.08), GOLD, seg=10)
    for sd in (-1, 1):                                  # curved filigree brackets
        o = prim('cyl', f'dbr{k}{sd}', (SX0 + 0.8 + sd * 1.0, yy, 4.6), (1.1, 0.05, 0.55), CANW, rot=(math.pi / 2, 0, 0), seg=16)
        o['same_idx'] = f'dpost{k}'
prim('cyl', 'drl_roof', (SX0 + 0.8, 0, 5.15), (4.2, 39, 0.55), CANG, rot=(math.pi / 2, 0, 0), seg=24)
o = bpy.data.objects['drl_roof']; o.rotation_euler = (math.pi / 2, 0, 0); o.scale = (4.4, 0.55, 39)
boxes_obj('drl_roofedge', [(SX0 + 0.8 + sd * 4.35, 0, 4.85, 0.12, 78, 0.3, 0) for sd in (-1, 1)], [CANW])
# pink Disneyland Resort Line signs hanging under the canopy + benches + a station wall at the back
PINK = toon('drlpink', hx('e276b8'), lit=0.3)
for k, yy in enumerate((-22, -2, 18)):
    boxes_obj(f'dsign{k}', [(SX0 + 0.6, yy, 4.0, 3.6, 0.08, 0.9, 0), (SX0 + 0.6, yy + 0.02, 3.62, 3.6, 0.1, 0.14, 1), (SX0 - 0.6, yy, 4.6, 0.04, 0.04, 0.4, 2), (SX0 + 1.8, yy, 4.6, 0.04, 0.04, 0.4, 2)],
              [toon('signwhite', hx('f7f5f0'), lit=0.6), PINK, toon('signrod', hx('5d5d66'))])
    for fy, rz in ((1, 180), (-1, 0)):
        text(f'dsz{k}{fy}', '迪士尼', (SX0 + 0.6, yy + fy * 0.06, 4.2), 1.05, glow('mtrink', (0.10, 0.10, 0.12)), rot=(math.radians(90), 0, math.radians(rz)))
        text(f'dse{k}{fy}', 'Disneyland Resort', (SX0 + 0.6, yy + fy * 0.06, 3.82), 0.5, glow('mtrink', (0.10, 0.10, 0.12)), rot=(math.radians(90), 0, math.radians(rz)))
for yy in (-10, 12, 30):
    boxes_obj(f'bench{yy}', [(SX0 + 2.6, yy, 1.55, 0.5, 1.8, 0.06, 0), (SX0 + 2.85, yy, 1.85, 0.06, 1.8, 0.5, 0)] + [(SX0 + 2.6, yy + d, 1.33, 0.06, 0.06, 0.45, 1) for d in (-0.8, 0.8)],
              [toon('benchwood', hx('8a6244')), DKGREEN])
boxes_obj('drl_backwall', [(SX0 + 4.2, 0, 2.4, 0.4, 80, 2.6, 0), (SX0 + 4.2, 0, 3.75, 0.5, 80, 0.15, 1)], [toon('drlwall', hx('e9d9bf')), WHITE])
for k in range(-6, 7):
    prim('sph', f'dbush{k}', (SX0 + 6.0, k * 6.0, 0.8), (1.6, 1.4, 1.1), toon('hedge', hx('3f7a4a'), mottle=0.2), seg=10)
# Penny's Bay hills and sea far beyond the tracks
boxes_obj('drl_sea', [(SX0 - 120, 0, 0.0, 160, 400, 0.04, 0)], [toon('sea', hx('7fb2c8'), lit=0.2, mottle=0.1)])
for k in range(9):
    s_ = R.uniform(40, 70)
    prim('ico', f'dhill{k}', (SX0 - R.uniform(170, 230), -120 + k * 32, -s_ * 0.35), (s_ * 1.2, s_ * 1.1, s_ * R.uniform(0.55, 0.8)), toon(f'hill{k % 4}', HILL[k % 4], mottle=0.12), rot=(0, 0, R.uniform(0, 3)))
for k in range(5):
    tree(SX0 + 9 + R.uniform(0, 4), -30 + k * 14, R.uniform(6, 8), 950 + k)

# ---------------- the train: white body, deep blue skirt, big rounded windows, rounded cab; arrives and stops ----------------
TR_BODY = toon('trainwhite', hx('f2f2ee'), lit=0.35); TR_BLUE = toon('trainblue', hx('2f4f8f')); TR_WIN = toon('trainwin', hx('3e5266'))
TR_PINK = PINK
train = empty('train', (SX0 - 6.2, 0, 0))
CAR_L = 22.0
for c in range(4):
    cy = -c * (CAR_L + 0.6)
    bx = [(0, cy, 2.35, 3.0, CAR_L, 2.9, 0), (0, cy, 0.95, 3.02, CAR_L, 0.55, 1), (0, cy, 3.85, 2.6, CAR_L - 0.4, 0.2, 0)]
    bx += [(1.51, cy - CAR_L / 2 + 2 + k * 6, 2.0, 0.04, 1.4, 2.2, 3) for k in range(4)]            # doors (platform side)
    bx += [(1.53, cy - CAR_L / 2 + 2 + k * 6, 0.7, 0.02, 1.4, 0.06, 4) for k in range(4)]
    bx += [(1.5, cy, 1.35, 0.02, CAR_L, 0.08, 4)]                                                       # pink stripe
    boxes_obj(f'car{c}', bx, [TR_BODY, TR_BLUE, TR_WIN, toon('traindoor', hx('e6e6e0'), lit=0.35), TR_PINK]).parent = train
    for k in range(3):                                                                                     # big round windows
        for sd in (-1, 1):
            o = prim('cyl', f'twin{c}_{k}_{sd}', (sd * 1.52, cy - CAR_L / 2 + 5 + k * 6, 2.55), (0.75, 0.75, 0.03), TR_WIN, rot=(0, math.pi / 2, 0), seg=20, parent=train)
            o['same_idx'] = f'car{c}'
o = prim('sph', 'cab', (0, CAR_L / 2, 2.2), (1.5, 1.8, 1.5), TR_BODY, seg=16, parent=train)
prim('sph', 'cabwin', (0, CAR_L / 2 + 0.5, 2.9), (1.25, 1.3, 0.7), TR_WIN, seg=16, parent=train)
prim('box', 'cabskirt', (0, CAR_L / 2 + 0.6, 0.95), (1.5, 1.1, 0.3), TR_BLUE, parent=train)
# arrives from +y (towards camera direction -y... we look along +y), decelerates, stops at frame 392 with the cab at y 28
drv(train, 'location', 1, '-130+137*min(1,max(0,(frame-300)/92))*(2-min(1,max(0,(frame-300)/92)))')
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
FX = 0.0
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
    x = rr.choice([rr.uniform(-4.0, -1.0), rr.uniform(2.0, 4.0), rr.uniform(-6.8, -5.2), rr.uniform(5.2, 6.8)])
    p = mover(f'm{i}', rr.choice(CLO), x, rr.uniform(4, 74), rr.uniform(0.85, 1.3), d, 3.0, 78.0, scale=rr.uniform(0.93, 1.05), rr=rr)
    if i % 7 == 3: balloon(f'm{i}', ['d33a3a', 'e8b64a', '4f86c6'][i % 3])
for k in range(6):                                           # families with small kids walking up the street toward the castle
    rr = random.Random(260 + k); x = [-2.6, 2.6, -3.4, 3.2, -1.8, 2.2][k]; y0 = 9 + k * 4.5; sp = 0.8
    mover(f'fa{k}', rr.choice(CLO), x, y0, sp, 1, 3.0, 78.0, hair=rr.choice(['long', 'short']))
    kd = mover(f'fk{k}', rr.choice(CLO), x + (0.55 if x < 0 else -0.55), y0, sp, 1, 3.0, 78.0, kid=True)
    if k % 2 == 0: balloon(f'fk{k}', ['e8b64a', 'd33a3a', '4f86c6'][k % 3])
# people standing at the shop windows
for i, (x, y_) in enumerate([(-5.9, 12), (5.9, 18), (-5.9, 27), (5.9, 33), (-5.9, 44), (5.9, 51)]):
    rr = random.Random(300 + i)
    p = person(f'sw{i}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr); p.location = (x, y_, 0)
    p.rotation_euler = (0, 0, math.radians(-90 if x < 0 else 90))
    drv(p, 'rotation_euler', 2, f'{math.radians(-90 if x < 0 else 90):.3f}+0.3*sin(frame*0.04+{i})')

# ---------------- S3: Town Square - grandparents and kids walking up to the tree, people taking photos ----------------
gp = mover('grandpa', hx('5d5d66'), 1.9, -3.0, 0.55, -1, -12.0, 2.0, hair='short', hair_col=hx('c9c6c0'))
prim('cyl', 'cane', (0, 0.06, -0.42), (0.012, 0.012, 0.42), toon('cane', hx('6c4a36')), parent=bpy.data.objects['grandpa_el1'], seg=6)
mover('granny', hx('b07ab0'), 2.65, -3.3, 0.55, -1, -12.0, 2.0, hair='bun', hair_col=hx('d6d2cc'))
mover('kidA', hx('e3b04b'), 1.25, -3.6, 0.55, -1, -12.0, 2.0, kid=True)
mover('kidB', hx('c8443a'), 3.25, -3.9, 0.55, -1, -12.0, 2.0, kid=True)
balloon('kidB', 'd33a3a')
o = bpy.data.objects['granny_sh1']; o.animation_data_clear(); o.rotation_euler = (0.15, -0.35, 0)
o = bpy.data.objects['kidB_sh-1']; o.animation_data_clear(); o.rotation_euler = (0.2, 1.0, 0)
for i, (x, y_, rz) in enumerate([(-4.5, -8.0, 200), (-6.2, -10.5, 230), (5.5, -9.0, 150), (6.4, -18.5, 60), (-5.0, -20.0, -20), (3.6, -21.5, 10)]):
    rr = random.Random(400 + i)
    p = person(f'ph{i}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr); p.location = (x, y_, 0); p.rotation_euler = (0, 0, math.radians(rz))
    if i % 2 == 0:
        sh = bpy.data.objects[f'ph{i}_sh1']; el = bpy.data.objects[f'ph{i}_el1']
        sh.rotation_euler = (1.35, 0, 0.15); el.rotation_euler = (0.35, 0, 0)
        prim('box', f'ph{i}_phone', (0, 0.03, -0.29), (0.035, 0.008, 0.07), toon('phone', hx('26262c')), parent=el)
for i in range(16):                                          # people crossing the square
    rr = random.Random(450 + i); d = 1 if i % 2 else -1
    x = rr.choice([rr.uniform(-12, -5), rr.uniform(6, 12)])
    mover(f'sq{i}', rr.choice(CLO), x, rr.uniform(-28, 0), rr.uniform(0.9, 1.25), d, -29.0, 3.0, rr=rr)

# ---------------- S2: entrance plaza - guests heading in through the turnstiles ----------------
for i in range(22):
    rr = random.Random(500 + i)
    x = rr.choice([-7.0, -5.0, 5.0, 7.0, -11.0, 11.0]) + rr.uniform(-0.2, 0.2)
    lo, hi = (-74.0, -31.0) if abs(x) < 8 else (-74.0, -46.0)
    mover(f'en{i}', rr.choice(CLO), x, rr.uniform(lo, hi), rr.uniform(0.85, 1.2), 1, lo, hi, rr=rr, kid=(i % 6 == 2))
for i in range(10):                                          # plaza strollers round the fountain
    rr = random.Random(540 + i); d = 1 if i % 2 else -1
    mover(f'pz{i}', rr.choice(CLO), rr.choice([-12.5, -9.5, 9.5, 12.5]), rr.uniform(-76, -50), rr.uniform(0.8, 1.1), d, -78.0, -48.0, rr=rr)
# guests waiting at the lanes (x -3, 1, 3), each with a phone ready
for i, (x, y_) in enumerate([(-3.0, -45.6), (1.0, -45.7), (3.0, -45.5), (-3.0, -46.6), (1.0, -46.8)]):
    rr = random.Random(560 + i)
    p = person(f'q{i}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr); p.location = (x, y_, 0); p.rotation_euler = (0, 0, 0)
    drv(p, 'rotation_euler', 2, f'0.2*sin(frame*0.04+{i})')

# ---------------- S5: lane -1 close-up: guest shows HKID card + the payment card to a cast member ----------------
cm = person('castm', hx('2f6f5a'), hx('2c2c30'), walk=False, bag='', hair='short', rr=random.Random(601))
cm.location = (-2.35, -45.75, 0); cm.rotation_euler = (0, 0, math.radians(-90))
prim('box', 'castm_hat', (0, 0, 0.21), (0.11, 0.11, 0.03), toon('boater', hx('e8d6a0')), parent=bpy.data.objects['castm_hd'])
prim('box', 'castm_vest', (0, 0.1, 1.17), (0.12, 0.012, 0.2), toon('vest', hx('c8443a')), parent=cm)
drv(bpy.data.objects['castm_sh-1'], 'rotation_euler', 0, '0.7+0.25*sin(frame*0.09)')
drv(bpy.data.objects['castm_el-1'], 'rotation_euler', 0, '0.6+0.2*sin(frame*0.09+1)')
drv(bpy.data.objects['castm_hd'], 'rotation_euler', 0, '0.25+0.08*sin(frame*0.05)')
prim('box', 'scanner', (0, 0.05, -0.31), (0.05, 0.02, 0.09), toon('phone', hx('26262c')), parent=bpy.data.objects['castm_el-1'])
gs = person('guest', hx('3f6fa8'), hx('34374a'), walk=False, bag='back', hair='long', rr=random.Random(602))
gs.location = (-0.85, -46.05, 0); gs.rotation_euler = (0, 0, math.radians(95))
for sd_, (a1, a2) in ((1, (1.15, 0.45)), (-1, (1.0, 0.6))):
    sh = bpy.data.objects[f'guest_sh{sd_}']; el = bpy.data.objects[f'guest_el{sd_}']
    for o_ in (sh, el): o_.animation_data_clear()
    drv(sh, 'rotation_euler', 0, f'{a1}+0.05*sin(frame*0.08+{sd_})'); el.rotation_euler = (a2, 0, 0)
prim('box', 'hkid', (0, 0.05, -0.31), (0.075, 0.006, 0.048), toon('hkidcard', hx('cfe4f2'), lit=0.6), parent=bpy.data.objects['guest_el1'])
prim('box', 'paycard', (0, 0.05, -0.31), (0.075, 0.006, 0.048), toon('paycard', hx('d9a441'), lit=0.3), parent=bpy.data.objects['guest_el-1'])
gk = person('guestkid', hx('e3b04b'), hx('34374a'), scale=0.58, walk=False, bag='', hair='pony', rr=random.Random(603))
bpy.data.objects['guestkid_hd'].scale = (1.35, 1.35, 1.35)
gk.location = (-0.45, -46.6, 0); gk.rotation_euler = (0, 0, math.radians(120))
drv(gk, 'rotation_euler', 2, f'{math.radians(120):.3f}+0.3*sin(frame*0.05)')

# ---------------- S4: Disneyland Resort station - visitors with suitcases and backpacks on the platform ----------------
def suitcase(nm, col):
    el = bpy.data.objects[f'{nm}_el1']; sh = bpy.data.objects[f'{nm}_sh1']
    for o_ in (sh, el): o_.animation_data_clear()
    sh.rotation_euler = (-0.35, 0, 0); el.rotation_euler = (0.1, 0, 0)
    pv = empty(f'{nm}_scpv', (0, 0, -0.3), parent=el)
    boxes_obj(f'{nm}_case', [(0, -0.45, -0.55, 0.38, 0.24, 0.58, 0), (0, -0.2, -0.12, 0.03, 0.03, 0.5, 1)],
              [toon(f'case{col}', hx(col), lit=0.3), toon('alu', hx('cfd2d4'), lit=0.5)]).parent = pv
    pv.rotation_euler = (0.45, 0, 0)
PZ = 1.1
for i in range(18):
    rr = random.Random(700 + i); d = -1 if i % 3 else 1
    x = SX0 + rr.choice([-1.9, -1.2, -0.5, 0.3, 2.9])
    p = mover(f'dv{i}', rr.choice(CLO), x, rr.uniform(-40, 46), rr.uniform(0.85, 1.2), d, -42.0, 46.0, z=PZ, rr=rr, bag=rr.choice(['back', 'back', 'strap']),
              kid=(i % 7 == 4))
    if i % 3 == 0 and i % 7 != 4: suitcase(f'dv{i}', ['2f5d8a', 'c8443a', 'e8b64a', '4d7a5a'][i % 4])
# waiting at the platform edge for the train
for i, y_ in enumerate((8.0, 12.5, 16.0, 21.0)):
    rr = random.Random(760 + i)
    p = person(f'dw{i}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, bag='back')
    base = empty(f'dw{i}_base', (SX0 - 2.0 - 0.2 * (i % 2), y_, PZ)); p.parent = base; p.rotation_euler = (0, 0, math.radians(-90 + 25 * (i % 2)))
    drv(p, 'rotation_euler', 2, f'{math.radians(-90 + 25 * (i % 2)):.3f}+0.35*sin(frame*0.03+{i})')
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
C1 = cam('S1', [(0, (0.6, 6.0, 1.75), (0, 112, 13.0)), (109, (0.6, 17.0, 1.75), (0, 112, 12.5))], lens=22)
C2 = cam('S2', [(110, (9.5, -59.0, 1.9), (0, -41, 3.4)), (219, (7.2, -56.0, 1.9), (-0.5, -41, 3.2))], lens=24)
C3 = cam('S3', [(220, (4.6, -0.8, 1.5), (0, -14, 6.2)), (309, (3.3, -2.4, 1.5), (0, -14, 6.0))], lens=22)
C4 = cam('S4', [(310, (SX0 + 1.2, 56.0, 2.7), (SX0 - 3.5, 0, 3.4)), (444, (SX0 + 1.2, 52.0, 2.7), (SX0 - 3.5, 0, 3.3))], lens=26)
C5 = cam('S5', [(445, (0.7, -49.6, 1.6), (-1.6, -45.9, 1.3)), (524, (0.45, -49.1, 1.55), (-1.6, -45.9, 1.3))], lens=30)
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
