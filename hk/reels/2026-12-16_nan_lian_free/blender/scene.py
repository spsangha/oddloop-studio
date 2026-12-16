# Nan Lian Garden and Chi Lin Nunnery, Diamond Hill - by day. Adapted from the Temple Street / Tim Ho Wan v6 ink scenes (HK Unlocked, Blender 4.2)
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(16)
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
# NAN LIAN GARDEN (origin): lotus pond r~12.5 around the octagonal gilded Pavilion of Absolute Perfection (圓滿閣) at (0,0),
#   the two vermilion Zi Wu bridges (子午橋) north and south along y, Buddhist pines, rocks, the one-way loop path at r~16,
#   a timber teahouse on the north-west shore, the Chi Lin Nunnery wooden halls up the slope behind (y~48), Diamond Hill towers and hills.
# CHI LIN NUNNERY courtyard (x offset NX = 120): four lotus ponds, the main timber hall on a stone platform (hip roof, bracket sets,
#   no-nail cypress columns), side corridors, the 'no photos' sign at the hall door.
# plate frames 0..524 at 30 fps: S1 garden hero 0-129, S2 nunnery courtyard 130-247, S3 pavilion + red bridge 248-337,
#   S4 timber brackets under the eaves 338-406, S5 hall door: no photos inside 407-524
# =====================================================================================
GROUND = bpy.data.collections.new('Ground'); sc.collection.children.link(GROUND)
NX = 120.0
SHADOW_M = None
PATH_C = hx('d9d0bf')
def contact_shadow(name, parent, rx=0.42, ry=0.32, z=0.012, loc=(0, 0, 0)):
    global SHADOW_M
    if SHADOW_M is None: SHADOW_M = ground_mat('shadow', PATH_C, slab=(0.5, 0.5), mortar=0.85, shadow=True)
    return prim('cyl', name, (loc[0], loc[1], z), (rx, ry, 0.002), SHADOW_M, coll=GROUND, seg=16, parent=parent)

WOOD = toon('cypress', hx('b88a5a'), warm=0.3); DKWOOD = toon('dkwood', hx('7a4e30'), warm=0.2)
ROOF = toon('rooftile', hx('4c5056')); RIDGE = toon('ridge', hx('3a3d42'))
PLASTER = toon('plaster', hx('efe7d6'), lit=0.3); STONE = toon('stone', hx('cfc7b6')); STONED = toon('stoned', hx('a9a296'))
GILT = toon('gilt', hx('e8b43c'), warm=0.6, lit=0.35); GILTD = toon('giltd', hx('c48d22'), warm=0.5)
VERM = toon('vermilion', hx('cf4a2e'), warm=0.2, lit=0.2); VERMD = toon('vermd', hx('9e3424'))
WATER = toon('pond', hx('6f9fa0'), mottle=0.14, lit=0.15); LEAF = toon('lotusleaf', hx('6b9550'))
PINE = toon('pine', hx('3f6c47')); PINE2 = toon('pine2', hx('557f50')); BARK = toon('bark', hx('6b5040'))
ROCK = toon('rock', hx('aaa59b')); ROCK2 = toon('rock2', hx('8f8a82')); SHRUB = toon('shrub', hx('6f9a58'))
DARKIN = glow('darkin', (0.16, 0.12, 0.10)); INK_M = glow('signink', (0.12, 0.11, 0.12)); RED_INK = glow('redink', (0.78, 0.14, 0.12))
TOWER_C = [hx('e6dfd2'), hx('d7d2c8'), hx('ece3cf'), hx('cfd5d6'), hx('e2d4bf')]
WINB = toon('towerwin', hx('8696a3'))

# ---------------- ground: lawn, the loop path, the pond ----------------
boxes_obj('lawn', [(0, 20, -0.05, 120, 140, 0.1, 0)], [ground_mat('grass', hx('a3bd7c'), slab=(7.0, 7.0), mortar=0.97)], coll=GROUND)
PR = 16.2
seg = []
for k in range(64):
    a = 2 * math.pi * k / 64
    seg.append((PR * math.cos(a), PR * math.sin(a), 0.02, 2.3, 1.62, 0.06, 0, a))
boxes_obj('loop_path', seg, [ground_mat('gpath', PATH_C, slab=(0.5, 0.5), mortar=0.85)], coll=GROUND)
prim('cyl', 'pond', (0, 0, 0.0), (13.2, 12.0, 0.06), WATER, seg=56)
# lotus-shaped bays: a few extra lobes of water round the rim
for k, (a, r, s) in enumerate([(0.5, 11.5, 3.2), (1.9, 11.0, 3.6), (3.0, 11.8, 3.0), (4.1, 11.2, 3.4), (5.3, 11.6, 3.1)]):
    prim('cyl', f'pond_lobe{k}', (r * math.cos(a), r * math.sin(a) * 0.92, -0.002), (s, s * 0.85, 0.06), WATER, seg=24)
rr = random.Random(16)
for k in range(70):          # shore rocks
    a = 2 * math.pi * k / 70 + rr.uniform(-0.03, 0.03); r = rr.uniform(12.9, 13.9)
    if abs(math.cos(a)) < 0.12: continue          # leave the bridge landings clear (north / south)
    sx = rr.uniform(0.35, 0.8)
    prim('ico', f'shore{k}', (r * math.cos(a) * 1.02, r * math.sin(a) * 0.93, 0.12), (sx, sx * 0.8, sx * 0.55), ROCK if k % 3 else ROCK2,
         rot=(0, 0, rr.uniform(0, 3)))
for k in range(26):          # lotus leaves (winter: a few flat green pads)
    a = rr.uniform(0, 6.28); r = rr.uniform(4.0, 11.0)
    x, y = r * math.cos(a), r * math.sin(a) * 0.9
    if abs(x) < 1.6: continue
    s = rr.uniform(0.28, 0.5); prim('cyl', f'pad{k}', (x, y, 0.07), (s, s, 0.012), LEAF, seg=10)

# ---------------- the Pavilion of Absolute Perfection: octagonal, gilded, double eaves ----------------
prim('cyl', 'pav_base', (0, 0, 0.3), (3.0, 3.0, 0.32), STONE, seg=8, rot=(0, 0, math.pi / 8))
prim('cyl', 'pav_base2', (0, 0, 0.7), (2.65, 2.65, 0.09), STONED, seg=8, rot=(0, 0, math.pi / 8))
PC = []
for k in range(8):
    a = 2 * math.pi * k / 8
    PC.append((2.15 * math.cos(a), 2.15 * math.sin(a)))
    prim('cyl', f'pav_col{k}', (2.15 * math.cos(a), 2.15 * math.sin(a), 2.55), (0.13, 0.13, 1.8), GILT, seg=8)
    # gilded lattice panels between columns (upper band) and a low railing
    b = 2 * math.pi * (k + 0.5) / 8; ln = 2 * 2.15 * math.sin(math.pi / 8)
    bx_ = 2.08 * math.cos(b); by_ = 2.08 * math.sin(b)
    if k not in (1, 5):     # door openings face the two bridges (north / south: k 2 and 6 centre on y)
        pass
    boxes_obj(f'pav_pan{k}', [(0, 0, 3.75, ln - 0.2, 0.08, 0.7, 0), (0, 0, 1.25, ln - 0.2, 0.1, 0.12, 0), (0, 0, 0.95, ln - 0.2, 0.08, 0.05, 1)],
              [GILTD, GILT], loc=(bx_, by_, 0)).rotation_euler = (0, 0, b + math.pi / 2)
prim('cyl', 'pav_core', (0, 0, 2.5), (1.75, 1.75, 1.75), GILTD, seg=8, rot=(0, 0, math.pi / 8))
# lower eave (wide, flared) + upper roof (tall) + finial
prim('frustum', 'pav_eave1', (0, 0, 4.55), (3.35, 3.35, 0.42), GILT, seg=8, rot=(0, 0, math.pi / 8))
prim('cyl', 'pav_drum', (0, 0, 5.25), (1.6, 1.6, 0.4), GILTD, seg=8, rot=(0, 0, math.pi / 8))
prim('cone', 'pav_roof', (0, 0, 6.85), (2.75, 2.75, 1.3), GILT, seg=8, rot=(0, 0, math.pi / 8))
prim('sph', 'pav_fin1', (0, 0, 8.25), (0.32, 0.32, 0.32), GILT, seg=10)
prim('cone', 'pav_fin2', (0, 0, 8.95), (0.12, 0.12, 0.55), GILT, seg=8)
for k in range(8):           # upturned eave tips at the 8 corners
    a = 2 * math.pi * k / 8 + math.pi / 8
    prim('cone', f'pav_tip{k}', (3.45 * math.cos(a), 3.45 * math.sin(a), 4.3), (0.12, 0.12, 0.34), GILT, seg=6,
         rot=(math.sin(a) * 0.9, -math.cos(a) * 0.9, 0))
    prim('cone', f'pav_tip2{k}', (2.75 * math.cos(a), 2.75 * math.sin(a), 5.6), (0.09, 0.09, 0.26), GILT, seg=6,
         rot=(math.sin(a) * 0.9, -math.cos(a) * 0.9, 0))

# ---------------- the Zi Wu bridges: vermilion timber, gently arched, north and south ----------------
def bridge(nm, sgn):
    bx = []
    y0, y1 = 3.0 * sgn, 13.6 * sgn; n = 22
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n; tm = (t0 + t1) / 2
        y = y0 + (y1 - y0) * tm; z = 0.55 + 0.75 * math.sin(math.pi * tm)
        L = abs(y1 - y0) / n + 0.03; sl = 0.75 * math.pi * math.cos(math.pi * tm) / abs(y1 - y0)
        bx.append((0, y, z, 1.7, L, 0.14, 0))                     # deck
        bx.append((0, y, z - 0.16, 1.5, L, 0.18, 1))              # fascia
        for sx in (-0.82, 0.82):
            bx.append((sx, y, z + 0.82, 0.07, L, 0.07, 0))          # hand rail
            bx.append((sx, y, z + 0.38, 0.05, L, 0.05, 0))          # mid rail
            if k % 2 == 0: bx.append((sx, y, z + 0.45, 0.1, 0.1, 0.9, 0))   # posts
    for k in range(5):                                             # piers in the water
        y = y0 + (y1 - y0) * (k + 0.5) / 5
        bx.append((0, y, 0.25, 1.2, 0.22, 0.5, 1))
    boxes_obj(nm, bx, [VERM, VERMD])
bridge('ziwu_n', 1); bridge('ziwu_s', -1)

# ---------------- Buddhist pines, shrubs and rocks round the pond ----------------
def pine(nm, x, y, h, rr):
    lean = rr.uniform(-0.25, 0.25)
    prim('cyl', nm + '_tr', (x, y, h * 0.45), (0.16, 0.16, h * 0.45), BARK, seg=7, rot=(lean, rr.uniform(-0.2, 0.2), 0))
    for k in range(4):
        z = h * (0.55 + 0.15 * k); s = (1.9 - 0.32 * k) * h / 5
        prim('ico', f'{nm}_f{k}', (x + lean * -z * 0.3 + rr.uniform(-0.3, 0.3), y + rr.uniform(-0.3, 0.3), z), (s, s * 0.9, s * 0.38),
             PINE if k % 2 == 0 else PINE2, rot=(0, 0, rr.uniform(0, 3)))
PINES = []
for k in range(14):
    a = 2 * math.pi * (k + 0.5) / 14 + rr.uniform(-0.1, 0.1); r = rr.uniform(18.6, 21.5)
    x, y = r * math.cos(a), r * math.sin(a)
    if y < -14 and abs(x) < 9: continue          # keep the S1 view open
    pine(f'pine{k}', x, y, rr.uniform(4.0, 6.0), rr); PINES.append((x, y))
for k in range(30):
    a = rr.uniform(0, 6.28); r = rr.uniform(17.8, 24)
    x, y = r * math.cos(a), r * math.sin(a)
    if y < -15 and abs(x) < 8: continue
    s = rr.uniform(0.6, 1.3)
    prim('ico', f'shrub{k}', (x, y, s * 0.45), (s * 1.3, s, s * 0.7), SHRUB, rot=(0, 0, rr.uniform(0, 3)))
for k, (x, y, s) in enumerate([(-9, -17.8, 1.2), (8.5, -18.4, 0.9), (-14, 9, 1.5), (13, 11, 1.3), (-18.5, -4, 1.1)]):
    prim('ico', f'bigrock{k}', (x, y, s * 0.6), (s, s * 0.8, s * 1.1), ROCK2, rot=(0.2, 0.1, k))

# ---------------- timber halls: hip roof with upturned corners, columns, bracket sets ----------------
def hip_roof(nm, cx, cy, z0, W, D, H, up=0.45, mat=None, n=9):
    """hip roof: eave rectangle W x D at z0 (corners lifted by up), ridge along x at z0 + H"""
    me = bpy.data.meshes.new(nm); bm = bmesh.new()
    def ez(t): return z0 + up * (abs(2 * t - 1) ** 3)
    front, back, left, right = [], [], [], []
    for k in range(n + 1):
        t = k / n
        front.append(bm.verts.new((cx - W / 2 + W * t, cy - D / 2, ez(t))))
        back.append(bm.verts.new((cx + W / 2 - W * t, cy + D / 2, ez(t))))
    for k in range(1, n):
        t = k / n
        right.append(bm.verts.new((cx + W / 2, cy - D / 2 + D * t, ez(t))))
        left.append(bm.verts.new((cx - W / 2, cy + D / 2 - D * t, ez(t))))
    rL = bm.verts.new((cx - (W - D) / 2, cy, z0 + H)); rR = bm.verts.new((cx + (W - D) / 2, cy, z0 + H))
    bm.faces.new(front + [rR, rL]); bm.faces.new(back + [rL, rR])
    bm.faces.new([front[-1]] + right + [back[0], rR]); bm.faces.new([back[-1]] + left + [front[0], rL])
    ring = front + right + back + left
    bm.faces.new(list(reversed(ring)))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nm, me); me.materials.append(mat or ROOF); INK.objects.link(ob)
    # ridge beam with raised ends
    boxes_obj(nm + '_ridge', [(cx, cy, z0 + H + 0.12, W - D + 0.6, 0.35, 0.3, 0),
                              (cx - (W - D) / 2 - 0.2, cy, z0 + H + 0.45, 0.35, 0.3, 0.7, 0), (cx + (W - D) / 2 + 0.2, cy, z0 + H + 0.45, 0.35, 0.3, 0.7, 0)],
              [RIDGE]).parent = ob
    return ob

def hall(nm, cx, cy, W=20.0, D=8.0, colh=4.8, plat=1.2, cols=10, door=True, z=0.0, brackets=True):
    """Tang-style cypress hall on a stone platform: front porch columns, lattice doors, bracket sets, hip roof"""
    pz = z + plat
    boxes_obj(nm + '_plat', [(cx, cy, z + plat / 2, W + 3.0, D + 3.2, plat, 0), (cx, cy - D / 2 - 1.6 - 0.75, z + plat * 0.25, 4.0, 1.5, plat * 0.5, 0),
                             (cx, cy - D / 2 - 1.6 - 0.38, z + plat * 0.62, 4.0, 0.75, plat * 0.5, 0)], [STONE])
    yf = cy - D / 2                                   # front wall
    bx = [(cx, cy, pz + colh / 2, W, D, colh, 0)]          # walls (plaster)
    # lattice doors across the front
    nb = cols - 1; bw = W / nb
    for k in range(nb):
        x = cx - W / 2 + bw * (k + 0.5)
        if door and k == nb // 2: continue
        bx.append((x, yf - 0.02, pz + colh * 0.42, bw - 0.25, 0.06, colh * 0.78, 1))
        for j in range(5):
            bx.append((x, yf - 0.06, pz + 0.5 + j * colh * 0.17, bw - 0.3, 0.04, 0.05, 2))
    if door:                                           # open middle door: dark inside
        x = cx - W / 2 + bw * (nb // 2 + 0.5)
        bx.append((x, yf - 0.01, pz + colh * 0.4, bw - 0.4, 0.05, colh * 0.8, 3))
    boxes_obj(nm + '_body', bx, [PLASTER, WOOD, DKWOOD, DARKIN])
    cb = []
    for k in range(cols):
        x = cx - W / 2 + W * k / (cols - 1)
        for yy in (yf - 1.1, cy + D / 2 + 0.2):
            cb.append((x, yy, pz + colh / 2, 0.34, 0.34, colh, 0))
            if brackets:                               # 3-tier bracket set (dougong) on each column
                cb.append((x, yy, pz + colh + 0.14, 0.62, 0.62, 0.28, 1))
                cb.append((x, yy, pz + colh + 0.42, 1.25, 0.42, 0.24, 0)); cb.append((x, yy, pz + colh + 0.42, 0.42, 1.25, 0.24, 0))
                cb.append((x, yy, pz + colh + 0.66, 1.9, 0.5, 0.22, 1)); cb.append((x, yy, pz + colh + 0.66, 0.5, 1.9, 0.22, 1))
    cb.append((cx, yf - 1.1, pz + colh + 0.06, W + 0.4, 0.3, 0.3, 1))        # architrave beams
    cb.append((cx, cy + D / 2 + 0.2, pz + colh + 0.06, W + 0.4, 0.3, 0.3, 1))
    boxes_obj(nm + '_cols', cb, [WOOD, DKWOOD])
    # rafter ends under the eave
    re_ = []
    for k in range(int(W / 0.55)):
        x = cx - W / 2 - 0.6 + k * 0.55 + 0.3
        re_.append((x, yf - 1.95, pz + colh + 0.85, 0.16, 1.5, 0.16, 0))
    boxes_obj(nm + '_rafters', re_, [DKWOOD])
    hip_roof(nm + '_roof', cx, cy - 0.45, pz + colh + 0.88, W + 5.2, D + 4.6, 0.36 * (D + 4.6), up=0.7)

# garden teahouse on the north-west shore (timber, small)
hall('tea', -15.5, 15.5, W=7.0, D=4.0, colh=3.0, plat=0.5, cols=4, door=False, brackets=False)
# Chi Lin Nunnery halls up the slope behind the garden (seen over the pavilion in S1 / S3)
boxes_obj('slope', [(0, 52, 3.5, 90, 30, 7.0, 0)], [ground_mat('slopegrass', hx('9bb676'), slab=(7.0, 7.0), mortar=0.97)], coll=GROUND)
hall('cl_main', 0, 50, W=22, D=9, colh=5.0, plat=1.2, cols=10, z=7.0)
hall('cl_w', -24, 46, W=12, D=6, colh=4.0, plat=1.0, cols=6, z=7.0)
hall('cl_e', 24, 46, W=12, D=6, colh=4.0, plat=1.0, cols=6, z=7.0)
boxes_obj('cl_corr', [(0, 40.5, 7.0 + 1.6, 64, 1.0, 3.2, 0)], [PLASTER])
hip_roof('cl_corr_roof', 0, 40.5, 7.0 + 3.2, 66, 3.2, 1.0, up=0.25)

# ---------------- Diamond Hill towers and the hills behind ----------------
def tower(nm, x, y, w, d, h, ci):
    bx = [(x, y, h / 2, w, d, h, 0)]
    for f in range(int(h / 3.0) - 1):
        bx.append((x, y - d / 2 - 0.05, 3.0 * f + 2.4, w - 1.2, 0.12, 0.9, 1))
    bx.append((x, y, h + 1.2, w * 0.6, d * 0.6, 2.4, 0))
    boxes_obj(nm, bx, [toon(f'tower{ci}', TOWER_C[ci]), WINB])
for k, (x, y, h) in enumerate([(-52, 95, 78), (-30, 108, 96), (-8, 120, 88), (16, 104, 104), (38, 112, 84), (60, 98, 72), (-70, 120, 90), (78, 125, 95)]):
    tower(f'tw{k}', x, y, 17, 14, h, k % len(TOWER_C))
HILL = [toon('hill1', hx('7f9f6a')), toon('hill2', hx('93ad7c'))]
for k, (x, y, s, h) in enumerate([(-120, 260, 120, 95), (-20, 290, 140, 135), (110, 270, 130, 105), (220, 300, 120, 80)]):
    prim('ico', f'hill{k}', (x, y, 0), (s, 60, h), HILL[k % 2], rot=(0, 0, 0.3 * k))

# ---------------- CHI LIN NUNNERY COURTYARD (x offset NX) ----------------
boxes_obj('cy_floor', [(NX, 2, -0.05, 60, 50, 0.1, 0)], [ground_mat('court', hx('ddd5c4'), slab=(0.9, 0.9), mortar=0.82)], coll=GROUND)
for k, (px, py) in enumerate([(-6.5, -6.0), (6.5, -6.0), (-6.5, 2.0), (6.5, 2.0)]):
    boxes_obj(f'lotus_pond{k}', [(NX + px, py, 0.25, 8.6, 5.6, 0.5, 0), (NX + px, py, 0.46, 7.8, 4.8, 0.1, 1)], [STONE, WATER])
    for j in range(7):
        prim('cyl', f'lp{k}_{j}', (NX + px + rr.uniform(-3.2, 3.2), py + rr.uniform(-1.8, 1.8), 0.53), (0.3, 0.3, 0.01), LEAF, seg=10)
for k, (px, py) in enumerate([(-11.5, -6), (11.5, -6), (-11.5, 2), (11.5, 2), (0, -1.9), (-2.2, 5.2), (2.2, 5.2)]):     # bonsai in pots
    prim('cyl', f'pot{k}', (NX + px, py, 0.3), (0.45, 0.45, 0.3), STONED, seg=10)
    prim('cyl', f'bon{k}_tr', (NX + px, py, 0.85), (0.08, 0.08, 0.35), BARK, seg=6, rot=(0.3, 0, 0))
    prim('ico', f'bon{k}_f', (NX + px + 0.15, py, 1.3), (0.7, 0.55, 0.28), PINE)
hall('mh', NX, 14.0, W=20.0, D=8.0, colh=4.8, plat=1.2, cols=10, door=True)
for sx in (-1, 1):                        # side corridors with their own long roofs
    boxes_obj(f'corr{sx}', [(NX + sx * 18.5, -2, 1.6, 1.0, 26, 3.2, 0)] + [(NX + sx * 16.8, -14 + k * 2.4, 1.6, 0.26, 0.26, 3.2, 1) for k in range(11)],
              [PLASTER, WOOD])
    ob = hip_roof(f'corr{sx}_roof', 0, 0, 3.2, 27, 4.0, 1.1, up=0.2)
    ob.location = (NX + sx * 17.6, -2, 0); ob.rotation_euler = (0, 0, math.pi / 2)      # ridge along y
for k, (x, y, h) in enumerate([(NX - 34, 70, 92), (NX - 10, 82, 100), (NX + 14, 76, 86), (NX + 38, 72, 96)]):
    tower(f'ntw{k}', x, y, 17, 14, h, (k + 2) % len(TOWER_C))
for k, (x, y, s, h) in enumerate([(NX - 90, 240, 120, 100), (NX + 30, 270, 150, 140), (NX + 160, 250, 120, 90)]):
    prim('ico', f'nhill{k}', (x, y, 0), (s, 60, h), HILL[k % 2], rot=(0, 0, 0.4 * k))
# 'no photos' sign stand at the hall door (bilingual, with a crossed-out camera)
SIGNX, SIGNY, SIGNZ = NX + 2.15, 9.15, 1.2
boxes_obj('sign', [(SIGNX, SIGNY, SIGNZ + 0.55, 0.06, 0.06, 1.1, 1), (SIGNX, SIGNY - 0.04, SIGNZ + 1.35, 1.0, 0.06, 1.0, 0)],
          [toon('signboard', hx('f4ecd8'), lit=0.4), DKWOOD])
text('sign_zh', '請勿拍照', (SIGNX, SIGNY - 0.08, SIGNZ + 1.62), 0.2, INK_M)
text('sign_en', 'NO PHOTOS', (SIGNX, SIGNY - 0.08, SIGNZ + 1.42), 0.13, INK_M)
prim('cyl', 'sign_ring', (SIGNX, SIGNY - 0.09, SIGNZ + 1.1), (0.17, 0.17, 0.008), RED_INK, rot=(math.radians(90), 0, 0), seg=20)
prim('cyl', 'sign_ringin', (SIGNX, SIGNY - 0.1, SIGNZ + 1.1), (0.13, 0.13, 0.008), toon('signboard', hx('f4ecd8'), lit=0.4), rot=(math.radians(90), 0, 0), seg=20)
prim('box', 'sign_cam', (SIGNX, SIGNY - 0.11, SIGNZ + 1.09), (0.075, 0.01, 0.05), INK_M)
prim('box', 'sign_bar', (SIGNX, SIGNY - 0.12, SIGNZ + 1.1), (0.16, 0.01, 0.018), RED_INK, rot=(0, math.radians(45), 0))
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

# ---------------- visitors: garden loop (one-way, anticlockwise), nunnery courtyard, at the hall door ----------------
FY = -999.0
CLO = P['cloth'] + [hx('e3a83a'), hx('8fb2d8'), hx('d65a4a'), hx('f0e6d0'), hx('6f8fb8')]
def loop_walker(i, R0, th0, sp, kid=False):
    rr = random.Random(500 + i)
    s = 0.6 if kid else rr.uniform(0.93, 1.04)
    p = person(f'gw{i}', rr.choice(CLO), rr.choice(P['pants']), scale=s, speed=sp, phase=rr.uniform(0, 6), rr=rr,
               bag=('' if kid else None), hair=(rr.choice(['short', 'pony']) if kid else None))
    if kid: bpy.data.objects[f'gw{i}_hd'].scale = (1.35, 1.35, 1.35)
    T = p['T']; R = R0 + rr.uniform(-0.35, 0.35)
    th = f'({th0:.3f}+{sp / R:.4f}*{T})'
    drv(p, 'location', 0, f'{R:.2f}*cos({th})'); drv(p, 'location', 1, f'{R:.2f}*sin({th})')
    drv(p, 'rotation_euler', 2, f'{th}')            # facing along +theta: local +y -> tangent
    if not kid and rr.random() < 0.25: phone(f'gw{i}')
    return p
for i in range(16):
    loop_walker(i, PR, 2 * math.pi * i / 16 + 0.17 * (i % 3), random.Random(i).uniform(0.9, 1.2), kid=(i in (4, 11)))
# two visitors stopped at the south shore taking a photo of the pavilion (outdoors is fine)
for i, (x, y, rz) in enumerate([(-2.4, -15.0, 0.15), (2.6, -15.3, -0.2)]):
    rr = random.Random(700 + i)
    p = person(f'ph{i}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, phase=i)
    p.location = (x, y, 0); p.rotation_euler = (0, 0, rz)
    for sd_ in (-1, 1):
        sh = bpy.data.objects[f'ph{i}_sh{sd_}']; el = bpy.data.objects[f'ph{i}_el{sd_}']
        for o_ in (sh, el): o_.animation_data_clear()
        sh.rotation_euler = (1.25, 0, sd_ * -0.35); el.rotation_euler = (0.55, 0, 0)
    prim('box', f'ph{i}_phone', (0, 0.42, 1.52), (0.07, 0.008, 0.035), toon('phone', hx('26262c')), parent=p)
    contact_shadow(f'ph{i}_shd', p, rx=0.32, ry=0.26, z=0.014)
# garden ambassador at the south bridge landing
amb = person('amb', hx('3f5f8f'), hx('34374a'), walk=False, face=True, hair='short', rr=random.Random(77))
amb.location = (2.3, -16.6, 0); amb.rotation_euler = (0, 0, 2.6)
contact_shadow('amb_shd', amb, rx=0.32, ry=0.26, z=0.014)

# nunnery courtyard: quiet walkers along the paved axes, both directions
def court_walker(i, x, y0, d, sp, lo, hi):
    rr = random.Random(900 + i)
    p = person(f'cw{i}', rr.choice(CLO), rr.choice(P['pants']), scale=rr.uniform(0.93, 1.04), speed=sp, phase=rr.uniform(0, 6), rr=rr)
    T = p['T']
    drv(p, 'location', 0, f'{x:.2f}+0.06*sin(frame*0.02+{i})')
    drv(p, 'location', 1, f'{lo:.2f}+(({y0 - lo:.2f}+{d * sp:.3f}*{T})%{hi - lo:.2f})')
    p.rotation_euler = (0, 0, 0 if d > 0 else math.pi)
    return p
for i, (x, y0, d, sp) in enumerate([(NX - 0.8, -12, 1, 0.9), (NX + 0.9, 4, -1, 0.85), (NX - 13.6, -8, 1, 1.0), (NX + 13.5, 0, -1, 0.95),
                                    (NX + 0.2, -2, 1, 0.8), (NX - 1.4, 6.0, -1, 0.9), (NX + 14.2, -12, 1, 0.9), (NX - 14.4, 4, -1, 0.8)]):
    court_walker(i, x, y0, d, sp, -16.0, 6.6)
# walkers crossing in front of the hall steps (x direction), seen in S4 / S5
def cross_walker(i, y, x0, d, sp, lo, hi):
    rr = random.Random(950 + i)
    p = person(f'xw{i}', rr.choice(CLO), rr.choice(P['pants']), scale=rr.uniform(0.94, 1.03), speed=sp, phase=rr.uniform(0, 6), rr=rr)
    T = p['T']
    drv(p, 'location', 0, f'{NX + lo:.2f}+(({x0 - lo:.2f}+{d * sp:.3f}*{T})%{hi - lo:.2f})')
    drv(p, 'location', 1, f'{y:.2f}+0.05*sin(frame*0.02+{i})')
    p.rotation_euler = (0, 0, -math.pi / 2 if d > 0 else math.pi / 2)
    return p
for i, (y, x0, d, sp) in enumerate([(6.2, -6, 1, 0.85), (5.4, 5, -1, 0.9), (6.6, 9, -1, 0.8), (5.0, -10, 1, 0.95)]):
    cross_walker(i, y, x0, d, sp, -13.0, 13.0)
# at the door: a visitor who has put the phone away (hand down, phone at the hip), and a volunteer by the sign
v = person('vis', hx('d65a4a'), hx('34374a'), walk=False, face=True, hair='pony', rr=random.Random(31))
v.location = (NX + 0.45, 9.5, 1.2); v.rotation_euler = (0, 0, math.pi)
prim('box', 'vis_phone', (0, 0.0, -0.3), (0.035, 0.008, 0.07), toon('phone', hx('26262c')), parent=bpy.data.objects['vis_el1'])
contact_shadow('vis_shd', v, rx=0.32, ry=0.26, z=0.014)
vol = person('vol', hx('6a6a72'), hx('4b4038'), walk=False, face=True, hair='short', rr=random.Random(33))
vol.location = (NX - 1.9, 9.5, 1.2); vol.rotation_euler = (0, 0, math.pi - 0.4)
contact_shadow('vol_shd', vol, rx=0.32, ry=0.26, z=0.014)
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
C1 = cam('S1', [(0, (-3.5, -27.0, 2.3), (0.0, 0.0, 4.2)), (129, (-2.4, -23.0, 2.2), (0.0, 0.0, 4.2))], lens=36)
C2 = cam('S2', [(130, (NX - 3.0, -17.5, 1.7), (NX, 12.0, 4.6)), (247, (NX - 1.6, -14.0, 1.7), (NX, 12.0, 4.6))], lens=22)
C3 = cam('S3', [(248, (12.5, 6.5, 2.2), (0.0, 2.0, 3.6)), (337, (10.0, 9.8, 2.2), (0.0, 2.0, 3.6))], lens=30)
C4 = cam('S4', [(338, (NX + 5.2, 5.2, 1.6), (NX + 6.6, 9.0, 5.4)), (406, (NX + 5.6, 5.4, 1.6), (NX + 6.8, 9.0, 7.0))], lens=22)
C5 = cam('S5', [(407, (NX + 1.7, 5.2, 1.75), (NX + 1.5, 9.4, 2.15)), (524, (NX + 1.7, 5.9, 1.75), (NX + 1.5, 9.4, 2.15))], lens=32)
for f, c in ((0, C1), (130, C2), (248, C3), (338, C4), (407, C5)):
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
