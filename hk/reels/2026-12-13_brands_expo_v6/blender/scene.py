# 60th Hong Kong Brands and Products Expo (工展會), Victoria Park at night - adapted from the Temple Street v6 scene (HK Unlocked, Blender 4.2)
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(7)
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


# ---------------- world: night sky, deep ink-blue at the horizon to near-black at the top ----------------
w = bpy.data.worlds.new('night'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.02; mr.inputs['From Max'].default_value = 0.75
cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp
e.elements[0].position = 0.0; e.elements[0].color = (0.115, 0.13, 0.25, 1)      # city-glow ink blue at the horizon
e.elements[1].position = 1.0; e.elements[1].color = (0.012, 0.014, 0.035, 1)    # near-black zenith
m = e.elements.new(0.30); m.color = (0.045, 0.055, 0.13, 1)
bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], bg.inputs['Color'])
nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

# ---------------- materials ----------------
LIGHT = Vector((0.45, -0.55, 0.70)).normalized()
BULB = (1.0, 0.851, 0.627)          # #FFD9A0 warm bare bulb
_mats = {}
POOL_IMG = bpy.data.images.new('pools', 880, 1540, alpha=False, float_buffer=True)   # baked at the end, looked up by every toon + ground material
def pool_lookup(n, g):
    mp = n.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Location'].default_value = (44.0 / 88.0, 24.0 / 154.0, 0)
    mp.inputs['Scale'].default_value = (1 / 88.0, 1 / 154.0, 1)
    im = n.nodes.new('ShaderNodeTexImage'); im.image = POOL_IMG; im.interpolation = 'Linear'; im.extension = 'EXTEND'
    n.links.new(g.outputs['Position'], mp.inputs['Vector']); n.links.new(mp.outputs['Vector'], im.inputs['Vector'])
    return im.outputs['Color']

def night_tint(n, lit):
    """night: cool dark blue everywhere, warm #FFD9A0 light only where the bulb pools are (fading with height)"""
    g = n.nodes.new('ShaderNodeNewGeometry'); s = n.nodes.new('ShaderNodeSeparateXYZ')
    n.links.new(g.outputs['Position'], s.inputs[0])
    mr = n.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 3.0; mr.inputs['From Max'].default_value = 10.0
    rp = n.nodes.new('ShaderNodeValToRGB'); r = rp.color_ramp
    def L(c): return tuple(c[i] + (1 - c[i]) * lit for i in range(3)) + (1,)
    r.elements[0].position = 0.0; r.elements[0].color = L((0.38, 0.39, 0.55))
    r.elements[1].position = 1.0; r.elements[1].color = L((0.22, 0.24, 0.40))
    n.links.new(s.outputs['Z'], mr.inputs['Value']); n.links.new(mr.outputs['Result'], rp.inputs['Fac'])
    hf = n.nodes.new('ShaderNodeMapRange'); hf.inputs['From Min'].default_value = 2.0; hf.inputs['From Max'].default_value = 6.5
    hf.inputs['To Min'].default_value = 1.0; hf.inputs['To Max'].default_value = 0.3
    n.links.new(s.outputs['Z'], hf.inputs['Value'])
    pm = n.nodes.new('ShaderNodeMath'); pm.operation = 'MULTIPLY'; pm.use_clamp = True
    pc = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(pool_lookup(n, g), pc.inputs[0])
    n.links.new(pc.outputs[0], pm.inputs[0]); n.links.new(hf.outputs['Result'], pm.inputs[1])
    mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
    n.links.new(pm.outputs[0], mx.inputs['Factor']); n.links.new(rp.outputs['Color'], mx.inputs['A'])
    mx.inputs['B'].default_value = L((1.42, 1.04, 0.62))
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
GX0, GX1, GY0, GY1, GRES = -44.0, 44.0, -24.0, 130.0, 0.1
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
    pw.inputs['A'].default_value = (0.29, 0.31, 0.46, 1); pw.inputs['B'].default_value = (1.55, 1.12, 0.66, 1)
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


FX, FY = 3.0, 40.0

# =====================================================================================
# SET: 60th Hong Kong Brands and Products Expo (工展會), Victoria Park, Causeway Bay, at night
#   y < -2   Hing Fat Street (興發街) outside the park, camera S1 starts here
#   y = 0    Hing Fat Street entrance gate: big painted banner 第60屆工展會 / 60th Hong Kong Brands and Products Expo
#   y 1-5    entry point: ticket kiosk (x +5.2) with the 1 m height bar, Visitor Centre kiosk 旅客中心 (x -5.2)
#   y 8-118  the long central aisle between rows of white booths with painted fascia boards, warm bulb strings
#   park trees behind both booth rows; Causeway Bay towers with lit windows far behind the trees
# plate frames 0..579 at 30 fps: S1 gate 0-104, S2 brand aisle 105-284, S3 安記海味 dried-seafood booth 285-354, S4 families at the entry 355-489,
#   S5 Visitor Centre 490-579
# =====================================================================================
GROUND = bpy.data.collections.new('Ground'); sc.collection.children.link(GROUND)
ROAD_C = hx('8a8790'); WALK_C = hx('b9b0a4'); PAVE_C = hx('c2b8a8')
# Hing Fat Street road (runs along x), pavements, and the expo's paved ground inside the park
boxes_obj('road', [(0, -11.0, -0.05, 88, 8.0, 0.1, 0)], [ground_mat('road', ROAD_C, slab=(1.2, 0.6), mortar=0.80)], coll=GROUND)
boxes_obj('walks', [(0, -18.5, 0.06, 88, 7.0, 0.12, 0), (0, -4.5, 0.06, 88, 5.0, 0.12, 0)],
          [ground_mat('walk', WALK_C, slab=(0.4, 0.4), mortar=0.70)], coll=GROUND)
boxes_obj('expo_floor', [(0, 64, 0.04, 88, 132, 0.08, 0)], [ground_mat('pave', PAVE_C, slab=(1.0, 1.0), mortar=0.74)], coll=GROUND)
SHADOW_M = None
def contact_shadow(name, parent, rx=0.42, ry=0.32, z=0.012, loc=(0, 0, 0)):
    """opaque disc that copies the ground shader and darkens toward its centre; same pass index as the ground"""
    global SHADOW_M
    if SHADOW_M is None: SHADOW_M = ground_mat('shadow', PAVE_C, slab=(1.0, 1.0), mortar=0.74, shadow=True)
    o = prim('cyl', name, (loc[0], loc[1], z), (rx, ry, 0.002), SHADOW_M, coll=GROUND, seg=16, parent=parent)
    return o
# Hing Fat Street: zebra crossing to the gate, double yellow line, kerb rail, street lamps
boxes_obj('hf_marks', [(0, -11.0, 0.012, 88, 0.12, 0.02, 0), (0, -11.25, 0.012, 88, 0.12, 0.02, 0)] +
          [(-3.15 + k * 0.9, -11.0, 0.013, 0.5, 7.0, 0.02, 1) for k in range(8)],
          [toon('yline', hx('e8b64a')), toon('zebra', (0.93, 0.91, 0.86))])
for x in (-16.0, -6.5, 7.5, 18.0):
    prim('cyl', f'slamp{x}', (x, -2.6, 3.4), (0.07, 0.07, 3.4), toon('lamppost', hx('4c5a5e')), seg=8)
    prim('box', f'slamph{x}', (x, -3.3, 6.75), (0.12, 0.7, 0.06), toon('lamppost', hx('4c5a5e')))
    prim('box', f'slampg{x}', (x, -3.9, 6.66), (0.1, 0.18, 0.025), glow('bulb', BULB), coll=NOINK)
    POOLS.append((x, -5.0, 1.8, 1.6, 1.0))
boxes_obj('kerb_rail', [(-14.0, -6.9, 0.9, 16.0, 0.05, 0.05, 0), (-14.0, -6.9, 0.55, 16.0, 0.05, 0.05, 0),
                        (14.0, -6.9, 0.9, 16.0, 0.05, 0.05, 0), (14.0, -6.9, 0.55, 16.0, 0.05, 0.05, 0)] +
          [(sx * (6.5 + i * 1.6), -6.9, 0.5, 0.05, 0.05, 1.0, 0) for sx in (-1, 1) for i in range(10)], [toon('rail', hx('5d6a6e'))])
# park railings either side of the gate (green bars, Victoria Park style)
boxes_obj('park_fence', [(sx * 26, -1.2, 1.0, 38, 0.06, 0.06, 0) for sx in (-1, 1)] + [(sx * 26, -1.2, 0.15, 38, 0.3, 0.3, 1) for sx in (-1, 1)] +
          [(sx * (7.6 + i * 0.5), -1.2, 0.6, 0.04, 0.04, 1.2, 0) for sx in (-1, 1) for i in range(72)],
          [toon('fence', hx('3f6a52')), toon('stone', hx('bfb3a2'), lit=0.3)])
POOLS += [(sx * 2.5, -3.2, 2.0, 1.4, 0.8) for sx in (-1, 1)]

# ---------------- park trees (Victoria Park: big rounded crowns) ----------------
TREE_C = [hx('3f6a4a'), hx('4a7a55'), hx('35603f'), hx('557f5a')]
def tree(x, y, h, seed):
    rr = random.Random(seed)
    prim('cyl', f'trunk{seed}', (x, y, h * 0.32), (0.22, 0.22, h * 0.32), toon('trunk', hx('5a4636')), seg=8)
    for k in range(rr.randint(3, 5)):
        r_ = h * rr.uniform(0.24, 0.34)
        o = prim('ico', f'crown{seed}_{k}', (x + rr.uniform(-1, 1) * h * 0.18, y + rr.uniform(-1, 1) * h * 0.18, h * rr.uniform(0.62, 0.86)),
                 (r_, r_, r_ * 0.85), toon(f'leaf{seed % 4}', TREE_C[seed % 4]), rot=(rr.uniform(0, 3), rr.uniform(0, 3), rr.uniform(0, 3)))
        drv(o, 'rotation_euler', 2, f'{o.rotation_euler[2]:.2f}+0.025*sin(frame*0.05+{seed + k})')
ti = 0
for side in (-1, 1):
    y = -0.5
    while y < 130:
        tree(side * R.uniform(8.5, 11.0), y, R.uniform(9, 13), 900 + ti); ti += 1
        tree(side * R.uniform(14, 20), y + R.uniform(2, 5), R.uniform(10, 15), 900 + ti); ti += 1
        y += R.uniform(7, 10)
for x in (-20, -13, 13, 21):
    tree(x, -24.5, R.uniform(9, 12), 900 + ti); ti += 1
for i in range(10):     # the far end of the park behind the aisle
    tree(R.uniform(-9, 9), R.uniform(124, 134), R.uniform(10, 14), 900 + ti); ti += 1

# ---------------- Causeway Bay towers with lit windows, far behind the trees ----------------
TOW = [hx('8e96a6'), hx('a3a49c'), hx('7d8696'), hx('b2aa9a'), hx('9aa2a8')]
def tower(x, y, w, d, h, seed, face=-1):
    rr = random.Random(seed)
    bx = [(x, y, h / 2, w, d, h, 0), (x, y, h + 1.2, w * 0.7, d * 0.7, 2.4, 0)]
    fl = int(h // 3.4); bays = max(3, int(w // 2.6)); bw = w / bays
    for f in range(1, fl):
        z = f * 3.4 + 1.6
        for b in range(bays):
            if rr.random() < 0.42:
                bx.append((x - w / 2 + (b + 0.5) * bw, y + face * (d / 2 + 0.02), z, bw * 0.62, 0.06, 1.5, 1))
    if rr.random() < 0.6:   # lit crown band
        bx.append((x, y + face * (d / 2 + 0.03), h - 1.0, w * 0.9, 0.06, 0.5, 1))
    boxes_obj(f'tower{seed}', bx, [toon(f'tow{seed % 5}', TOW[seed % 5], lit=0.08), glow('winlit', P['winlit'])], coll=INK)
for i in range(16):
    x = -110 + i * 14 + R.uniform(-3, 3)
    tower(x, R.uniform(175, 230), R.uniform(18, 28), R.uniform(16, 24), R.uniform(70, 165), 1200 + i)
for i in range(7):
    tower(-95 + i * 30 + R.uniform(-4, 4), R.uniform(255, 285), R.uniform(22, 30), 20, R.uniform(120, 200), 1300 + i)
# behind S1's camera (Tin Hau side) and along both long sides of the park
for i in range(8):
    tower(-60 + i * 16 + R.uniform(-2, 2), -48 - R.uniform(0, 8), R.uniform(14, 18), 14, R.uniform(45, 90), 1400 + i, face=1)
for side in (-1, 1):
    for i in range(6):
        tower(side * R.uniform(48, 62), 20 + i * 24, 16, R.uniform(18, 22), R.uniform(55, 120), 1500 + i + (side > 0) * 10)

# ---------------- the Hing Fat Street entrance gate (y = 0): painted banner, no neon ----------------
RED = toon('expored', hx('c8323a'), lit=0.55); WHT = toon('expowhite', hx('f4efe4'), lit=0.6)
NAVY = toon('exponavy', hx('24406e'), lit=0.5); GOLDT = toon('expogold', hx('e3a83a'), lit=0.6)
gx = []
for sx in (-6.6, 6.6):
    gx += [(sx, 0, 3.6, 1.0, 1.0, 7.2, 1), (sx, 0, 0.25, 1.4, 1.4, 0.5, 2)]
    gx += [(sx, 0, 1.3 + k * 1.5, 1.04, 1.04, 0.18, 0) for k in range(4)]        # red bands round the white pillars
gx += [(0, 0, 8.05, 15.4, 0.7, 3.3, 0), (0, 0, 9.8, 15.8, 0.8, 0.22, 3), (0, 0, 6.25, 14.2, 0.6, 0.35, 3)]
boxes_obj('gate', gx, [RED, WHT, toon('stone', hx('bfb3a2'), lit=0.4), GOLDT])
boxes_obj('gate_band', [(0, sy * 0.36, 6.92, 14.6, 0.04, 0.95, 0) for sy in (-1, 1)], [WHT])
for sy, rz in ((-1, 0), (1, 180)):
    text(f'gate_zh{sy}', '第60屆工展會', (0, sy * 0.37, 8.25), 1.55, glow('gateink', (0.99, 0.95, 0.86)), rot=(math.radians(90), 0, math.radians(rz)))
    text(f'gate_en{sy}', '60th Hong Kong Brands and Products Expo', (0, sy * 0.39, 6.92), 0.5, glow('navyink', (0.14, 0.24, 0.43)),
         rot=(math.radians(90), 0, math.radians(rz)))
    for sx in (-1, 1):
        text(f'pil{sy}{sx}', '\n'.join('歡迎光臨' if sx < 0 else '香港製造'), (sx * 6.6, sy * 0.52, 3.6), 0.62, glow('gatered_ink', (0.70, 0.12, 0.12)),
             rot=(math.radians(90), 0, math.radians(rz))).data.space_line = 0.95
# "Hing Fat Street entrance" sign board on the left pillar
boxes_obj('hf_sign', [(-4.9, -0.62, 2.6, 1.9, 0.06, 1.0, 0)], [NAVY])
text('hf_sign_zh', '興發街入口', (-4.9, -0.66, 2.8), 0.34, glow('signwhite', (0.95, 0.93, 0.88)))
text('hf_sign_en', 'Hing Fat St Entrance', (-4.9, -0.66, 2.38), 0.17, glow('signwhite', (0.95, 0.93, 0.88)))
# "Since 1938" painted plaque on the right pillar (first Expo 4 Feb 1938, CMA)
boxes_obj('since_plq', [(4.6, -0.62, 4.4, 2.6, 0.06, 1.3, 0), (4.6, -0.64, 5.07, 2.6, 0.07, 0.07, 1), (4.6, -0.64, 3.73, 2.6, 0.07, 0.07, 1)], [RED, GOLDT])
text('since_zh', '自1938年', (4.6, -0.66, 4.62), 0.55, glow('goldink', (0.93, 0.76, 0.36)))
text('since_en', 'Since 1938', (4.6, -0.66, 4.05), 0.32, glow('goldink', (0.93, 0.76, 0.36)))
for k in range(19):          # warm bare bulbs under the banner (swinging gently)
    pv = empty(f'gbpv{k}', (-6.0 + k * 0.667, -0.4, 6.05))
    prim('cyl', f'gbw{k}', (0, 0, -0.1), (0.006, 0.006, 0.1), toon('wire', hx('2a2420')), parent=pv, seg=4)
    prim('sph', f'gatebulb{k}', (0, 0, -0.25), (0.075, 0.075, 0.09), glow('bulb', BULB), coll=NOINK, seg=8, parent=pv)
    drv(pv, 'rotation_euler', 0, f'radians(5)*sin(frame/30*2*pi*0.55+{k * 0.4:.2f})')
POOLS += [(0, -1.2, 5.5, 1.4, 0.9), (0, 1.5, 5.0, 1.6, 0.8)]
# queue barriers into the gate: steel posts + red-white belts, four lanes
QB = []
for xl in (-3.2, -1.1, 1.1, 3.2):
    for yy in (0.6, 2.6, 4.6):
        QB.append((xl, yy, 0.5, 0.07, 0.07, 1.0, 0))
    QB.append((xl, 2.6, 0.92, 0.04, 4.0, 0.08, 1))
boxes_obj('qbar', QB, [toon('steel', P['steel']), toon('belt', hx('c8323a'), lit=0.4)])

# ---------------- entry kiosks: tickets (right) and the Visitor Centre (left) ----------------
def kiosk(name, x, y, wall, trim, zh, en, side):
    bx = [(x, y, 1.3, 2.6, 3.0, 2.6, 0), (x, y, 2.75, 2.9, 3.3, 0.3, 1), (x - side * 1.33, y, 1.0, 0.1, 2.4, 0.12, 1),
          (x - side * 1.38, y, 3.35, 0.12, 3.2, 0.9, 2)]
    boxes_obj(name, bx, [wall, trim, WHT])
    text(name + '_zh', zh, (x - side * 1.45, y, 3.5), 0.42, glow(name + 'ink', (0.12, 0.2, 0.36)), rot=(math.radians(90), 0, math.radians(-90 * side)))
    text(name + '_en', en, (x - side * 1.45, y, 3.08), 0.23, glow(name + 'ink', (0.12, 0.2, 0.36)), rot=(math.radians(90), 0, math.radians(-90 * side)))
    # front sign facing up the aisle (+y) so the entry shots read it
    boxes_obj(name + '_front', [(x, y + 1.56, 3.35, 2.7, 0.08, 1.0, 0)], [WHT])
    text(name + '_fzh', zh, (x, y + 1.61, 3.6), min(1.05, 4.4 / len(zh)), glow(name + 'ink', (0.12, 0.2, 0.36)), rot=(math.radians(90), 0, math.radians(180)))
    text(name + '_fen', en, (x, y + 1.61, 3.05), 0.42, glow(name + 'ink', (0.12, 0.2, 0.36)), rot=(math.radians(90), 0, math.radians(180)))
    if name != 'tix':
        boxes_obj(name + '_win', [(x - side * 1.31, y, 1.7, 0.04, 2.2, 1.1, 0)], [toon('kwin', hx('f2d9a0'), lit=0.9)])
    else:                                     # no ticket window: e-wallet QR scan panels at the entry (pay at the gate)
        rq = random.Random(5); QR = [(x - side * 1.31, y + dy, 1.7, 0.04, 0.9, 0.9, 0) for dy in (-0.6, 0.6)]
        for dy in (-0.6, 0.6):
            for cx in range(7):
                for cz in range(7):
                    corner = (cx < 2 and cz < 2) or (cx > 4 and cz < 2) or (cx < 2 and cz > 4)
                    if corner or rq.random() < 0.45:
                        QR.append((x - side * 1.335, y + dy - 0.33 + cx * 0.11, 1.37 + cz * 0.11, 0.01, 0.1, 0.1, 1))
        boxes_obj(name + '_qr', QR, [WHT, toon('qrink', hx('1d2433'), lit=0.2)])
        text(name + '_scan', '掃碼 Scan to pay', (x - side * 1.34, y, 2.32), 0.17, glow(name + 'ink', (0.12, 0.2, 0.36)), rot=(math.radians(90), 0, math.radians(-90 * side)))
        for k_, qx in enumerate((2.15, 0.0, -2.15)):   # QR scanner posts at the queue lanes
            boxes_obj(f'scanpost{k_}', [(qx, 0.6, 0.6, 0.12, 0.12, 1.2, 0), (qx, 0.55, 1.28, 0.3, 0.06, 0.22, 1)], [toon('steel', P['steel']), toon('scanscr', hx('5bb8c4'), lit=0.9)])
    prim('sph', name + '_bulb', (x - side * 1.7, y, 2.55), (0.08, 0.08, 0.1), glow('bulb', BULB), coll=NOINK, seg=8)
    POOLS.append((x - side * 2.0, y, 1.3, 1.6, 1.0))
kiosk('tix', 5.3, 3.0, toon('tixwall', hx('c8323a'), lit=0.45), WHT, '入口 掃碼付款', 'e-wallet entry', 1)
kiosk('vc', -5.3, 3.0, toon('vcwall', hx('2f7f8a'), lit=0.45), WHT, '旅客中心', 'Visitor Centre', -1)
# ticket boards: price before 7pm and who is free all day (facts from sources.md)
boxes_obj('tix_board', [(3.7, 5.3, 1.75, 0.06, 1.3, 1.5, 0), (3.7, 5.3, 0.55, 0.05, 0.05, 1.1, 1)], [WHT, toon('pole', P['pole'])])
for (tx_, z_, s_, c_) in (('門票 $10', 2.25, 0.36, (0.75, 0.12, 0.12)), ('晚上7時後免費', 1.9, 0.24, (0.14, 0.24, 0.43)),
                          ('65歲或以上', 1.6, 0.22, (0.14, 0.24, 0.43)), ('1米以下小童 免費', 1.33, 0.2, (0.14, 0.24, 0.43))):
    text(f'tb_{z_}', tx_, (3.66, 5.3, z_), s_, glow(f'tbink{c_[0]}', c_), rot=(math.radians(90), 0, math.radians(-90)))
# the 1 m height bar beside the ticket window
boxes_obj('hbar', [(3.9, 1.4, 0.65, 0.12, 0.12, 1.3, 0), (3.9, 1.4, 1.0, 0.13, 0.13, 0.05, 1), (3.9, 1.4, 1.36, 0.05, 0.36, 0.22, 0)],
          [WHT, RED])
text('hbar_t', '1米', (3.83, 1.4, 1.36), 0.12, glow('tbink0.75', (0.75, 0.12, 0.12)), rot=(math.radians(90), 0, math.radians(-90)))
# visitor centre: big round "i", brochure rack
prim('cyl', 'vc_i_disc', (-3.92, 4.3, 2.05), (0.32, 0.32, 0.03), toon('vci', hx('2f7f8a'), lit=0.6), rot=(0, math.radians(90), 0), seg=20)
text('vc_i', 'i', (-3.88, 4.3, 2.05), 0.5, glow('signwhite', (0.95, 0.93, 0.88)), rot=(math.radians(90), 0, math.radians(90)))
boxes_obj('vc_rack', [(-3.9, 1.6, 0.6, 0.3, 0.8, 1.2, 0)] + [(-3.73, 1.35 + k * 0.25, 0.55 + j * 0.3, 0.02, 0.18, 0.24, 1 + (k + j) % 3)
                                                              for k in range(3) for j in range(3)],
          [toon('rack', hx('8a8f96')), toon('bro0', hx('e3a83a')), toon('bro1', hx('5b8fc4')), toon('bro2', hx('c8443a'))])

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

# ---------------- steam: soft ink-wash curls that rise, drift and fade (no circles) ----------------
WASH = wash('steamwash', (0.94, 0.93, 0.91), 0.45)
_wisp_meshes = []
def wisp_mesh(k):
    while len(_wisp_meshes) <= k:
        j = len(_wisp_meshes); me = bpy.data.meshes.new(f'wisp{j}'); bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
        nv = 14; H = 0.34; rows = []
        for i in range(nv + 1):
            v = i / nv
            cy = 0.045 * math.sin(v * 5.0 + j * 1.7) + 0.02 * math.sin(v * 11 + j)
            cx = 0.03 * math.sin(v * 4.0 + j * 2.3)
            wd = 0.022 + 0.05 * v * (1 - 0.55 * v)          # thin at the source, swelling, thinning at the top
            rows.append((bm.verts.new((cx, cy - wd, v * H)), bm.verts.new((cx, cy + wd, v * H)), v))
        for i in range(nv):
            a, b, va = rows[i]; c, d, vb = rows[i + 1]
            f = bm.faces.new((a, b, d, c))
            for lp, uv in zip(f.loops, ((0, va), (1, va), (1, vb), (0, vb))): lp[uvl].uv = uv
        bm.to_mesh(me); bm.free(); me.materials.append(WASH); _wisp_meshes.append(me)
    return _wisp_meshes[k]

def steam(name, base, n, rise=0.67, spread=0.12, period=60, height=0.9, coll=NOINK):
    for i in range(n):
        ph = i * period / n; u = f'(((frame+{ph:.1f})%{period})/{period})'
        o = bpy.data.objects.new(f'{name}{i}', wisp_mesh((i + len(name)) % 5)); coll.objects.link(o)
        drv(o, 'location', 2, f'{base[2]:.3f}+{u}*{height}')
        drv(o, 'location', 0, f'{base[0]:.3f}+{spread}*({u}**1.3)*sin({i}+frame*0.01)')
        drv(o, 'location', 1, f'{base[1]:.3f}+{spread}*0.8*({u}**1.2)*cos({i * 2}+frame*0.013)')
        drv(o, 'rotation_euler', 2, f'{i * 1.3:.2f}+1.2*{u}+0.3*sin(frame*0.05+{i})')
        drv(o, 'rotation_euler', 0, f'0.25*sin(frame*0.04+{i})*{u}')
        for ax in range(3):
            drv(o, 'scale', ax, f'0.7+1.0*{u}')
        drv(o, 'color', 3, f'(sin(pi*{u})**1.4)*min(1,{u}*6)')


# ---------------- booths: white aluminium frames, painted fascia boards, products, warm bulbs ----------------
FASCIA = ['李錦記', '維特健靈', '阿波羅雪糕', '南北行', '阿一鮑魚', '新同樂', '大埔振興', '港產品牌', '李錦記', '阿波羅雪糕', '維特健靈', '南北行', '阿一鮑魚', '新同樂', '大埔振興', '工展會']
GOODS = [hx('d65a4a'), hx('e3b04b'), hx('5b8fc4'), hx('7aa66a'), hx('e7e0cf'), hx('b07ab0'), hx('c8443a'), hx('2f5d8a')]
def booth(side, y, L, word, seed):
    rr = random.Random(seed); xf = side * 2.5; xb = side * 5.5; xc = (xf + xb) / 2
    bx = [(xb, y + L / 2, 1.4, 0.08, L, 2.8, 0),                                  # back wall
          (xc, y + 0.03, 1.4, 3.0, 0.06, 2.8, 0),                                 # side wall (shared)
          (xc, y + L / 2, 2.84, 3.1, L, 0.08, 0),                                 # roof
          (xf, y + 0.06, 1.4, 0.09, 0.09, 2.8, 1), (xf, y + L - 0.06, 1.4, 0.09, 0.09, 2.8, 1),
          (xf + side * 0.35, y + L / 2, 0.5, 0.6, L - 0.5, 1.0, 0),               # counter
          (xf + side * 0.35, y + L / 2, 0.95, 0.64, L - 0.4, 0.1, 2),             # red counter top strip
          (xf, y + L / 2, 3.15, 0.1, L, 0.7, 0),                                  # fascia board
          (xf - side * 0.02, y + L / 2, 3.46, 0.08, L, 0.12, 2)]                  # red top stripe
    gm = 3
    for sh in range(3):                                                           # shelves of packed goods on the back wall
        z = 0.7 + sh * 0.55
        bx.append((xb - side * 0.25, y + L / 2, z, 0.45, L - 0.4, 0.04, 1))
        n = int((L - 0.5) / 0.26)
        for i in range(n):
            hh = rr.uniform(0.18, 0.38)
            bx.append((xb - side * 0.25, y + 0.35 + i * 0.26, z + 0.02 + hh / 2, 0.3, 0.2, hh, gm + rr.randrange(8)))
    kind = rr.random()
    for i in range(int((L - 0.6) / 0.32)):                                        # goods on the counter: jars / bags / boxes
        cy = y + 0.45 + i * 0.32; h = rr.uniform(0.14, 0.28)
        bx.append((xf + side * 0.35, cy, 1.0 + h / 2, 0.22 if kind < 0.5 else 0.26, 0.22, h, gm + rr.randrange(8)))
    mats = [WHT, toon('alu', hx('cfd2d4'), lit=0.5), RED] + [toon(f'good{i}', GOODS[i], warm=1, lit=0.25) for i in range(8)]
    ob = boxes_obj(f'booth{seed}', bx, mats)
    bc = rr.random() < 0.3
    for s_ in (0,):
        t = text(f'fas{seed}', word, (xf - side * 0.06, y + L / 2, 3.12), 0.44 if len(word) <= 3 else 0.38,
                 glow('fasred' if not bc else 'fasnavy', (0.72, 0.13, 0.13) if not bc else (0.14, 0.24, 0.43)),
                 rot=(math.radians(90), 0, math.radians(-90 * side)))
    # blade sign hanging out over the aisle, painted both faces (reads straight down the aisle)
    bw = 0.36 * len(word) + 0.3; bxx = xf - side * (bw / 2 + 0.05); byy = y + 0.3
    boxes_obj(f'blade{seed}', [(bxx, byy, 3.05, bw, 0.06, 0.62, 0), (bxx, byy, 3.40, bw, 0.07, 0.08, 1)], [WHT, RED if not bc else NAVY])
    bmat = glow('fasred' if not bc else 'fasnavy', (0.72, 0.13, 0.13) if not bc else (0.14, 0.24, 0.43))
    text(f'bladeA{seed}', word, (bxx, byy - 0.04, 3.03), 0.34, bmat)
    text(f'bladeB{seed}', word, (bxx, byy + 0.04, 3.03), 0.34, bmat, rot=(math.radians(90), 0, math.radians(180)))
    text(f'fasno{seed}', f'{"AB"[side > 0]}{seed % 90 + 10}', (xf - side * 0.06, y + 0.4, 3.12), 0.16, glow('navyink', (0.14, 0.24, 0.43)),
         rot=(math.radians(90), 0, math.radians(-90 * side)))
    # warm pendant bulbs inside the booth, swinging slightly
    for i in (0.3, 0.7):
        pp = empty(f'bpp{seed}{i}', (xf + side * 0.9, y + L * i, 2.8))
        prim('cyl', f'bppw{seed}{i}', (0, 0, -0.15), (0.006, 0.006, 0.15), toon('wire', hx('2a2420')), parent=pp, seg=4)
        prim('sph', f'bppb{seed}{i}', (0, 0, -0.36), (0.075, 0.075, 0.095), glow('bulb', BULB), coll=NOINK, parent=pp, seg=8)
        drv(pp, 'rotation_euler', 0, f'radians(4)*sin(frame/30*2*pi*0.5+{rr.uniform(0, 6):.2f})')
    POOLS.append((xf - side * 0.4, y + L / 2, 0.9, L * 0.4, 0.8))
    # a stallholder behind the counter, reaching and turning
    if rr.random() < 0.75:
        st = person(f'staff{seed}', rr.choice([hx('c8323a'), hx('f4efe4'), hx('24406e')]), rr.choice(P['pants']), walk=False, rr=rr)
        st.location = (xf + side * 1.0, y + L * rr.uniform(0.3, 0.7), 0); st.rotation_euler = (0, 0, math.radians(-90 * side))
        drv(st, 'rotation_euler', 2, f'{math.radians(-90 * side):.3f}+0.3*sin(frame*0.04+{seed})')
        drv(bpy.data.objects[f'staff{seed}_sh1'], 'rotation_euler', 0, f'0.7+0.5*sin(frame*0.1+{seed})')
        drv(bpy.data.objects[f'staff{seed}_el1'], 'rotation_euler', 0, f'0.6+0.3*sin(frame*0.1+{seed}+1)')
    return ob

FOOD_Y0, FOOD_Y1 = 36.5, 43.5        # dried-seafood zone opening on the right (the abalone stall stands in it)
bi = 0
for side in (-1, 1):
    y = 8.0; k = 0
    while y < 118:
        L = 3.0
        if not (side > 0 and FOOD_Y0 - 1 < y < FOOD_Y1):
            booth(side, y, L, FASCIA[(k + (side > 0) * 5) % len(FASCIA)], 2000 + bi)
        y += L; k += 1; bi += 1

# overhead zone banners across the aisle (painted cloth, swaying)
def zone_banner(y, zh, en, col, seed):
    pv = empty(f'zb{seed}', (0, y, 5.4))
    o = boxes_obj(f'zban{seed}', [(0, 0, -0.55, 4.2, 0.04, 1.1, 0), (0, 0, 0.02, 4.4, 0.06, 0.06, 1)], [toon(f'zb{seed}', col, lit=0.45), toon('pole', P['pole'])])
    o.parent = pv
    for sy, rz in ((-1, 0), (1, 180)):
        t = text(f'zbz{seed}{sy}', zh, (0, sy * 0.03, -0.42), 0.42, glow('signwhite', (0.95, 0.93, 0.88)), rot=(math.radians(90), 0, math.radians(rz))); t.parent = pv
        t = text(f'zbe{seed}{sy}', en, (0, sy * 0.03, -0.88), 0.2, glow('signwhite', (0.95, 0.93, 0.88)), rot=(math.radians(90), 0, math.radians(rz))); t.parent = pv
    drv(pv, 'rotation_euler', 0, f'0.05*sin(frame*0.09+{seed})')
    prim('cyl', f'zbc{seed}', (0, y, 5.45), (0.01, 0.01, 2.7), toon('wire', hx('2a2420')), rot=(0, math.radians(90), 0), seg=4)
zone_banner(24.0, '港產品牌廣場', 'Hong Kong Brands Square', hx('c8323a'), 1)
zone_banner(44.6, '參茸海味湯料區', 'Dried Seafood & Soup', hx('d0892a'), 2)
zone_banner(66.0, '美食廣場', 'Food Plaza', hx('24406e'), 3)
zone_banner(86.0, '家品區', 'Household', hx('2f7f8a'), 4)
zone_banner(104.0, '零食 · 餅食', 'Snacks', hx('c8323a'), 5)
# warm bulb strings zig-zagging across the aisle, every bulb on its own swinging drop
def bulb_string(y, z, seed):
    for i in range(13):
        x = -2.45 + i * 0.41
        sag = -0.55 * (1 - ((x / 2.45) ** 2))
        pv = empty(f'bs{seed}_{i}', (x, y, z + sag))
        prim('cyl', f'bsw{seed}{i}', (0, 0, -0.06), (0.005, 0.005, 0.06), toon('wire', hx('2a2420')), parent=pv, seg=4)
        prim('sph', f'bsb{seed}{i}', (0, 0, -0.17), (0.06, 0.06, 0.075), glow('bulb', BULB), coll=NOINK, parent=pv, seg=8)
        drv(pv, 'rotation_euler', 0, f'radians(7)*sin(frame/30*2*pi*0.6+{seed * 0.9 + i * 0.25:.2f})')
    for i in range(12):   # the sagging wire itself, in straight pieces
        xa = -2.45 + i * 0.41; xb_ = xa + 0.41
        za = z - 0.55 * (1 - (xa / 2.45) ** 2); zb = z - 0.55 * (1 - (xb_ / 2.45) ** 2)
        prim('cyl', f'bsx{seed}{i}', ((xa + xb_) / 2, y, (za + zb) / 2), (0.006, 0.006, 0.21), toon('wire', hx('2a2420')),
             rot=(0, math.atan2(xb_ - xa, zb - za), 0), seg=4)
    for i in range(6):
        POOLS.append((-1.8 + i * 0.72, y, 0.55, 0.6, 0.45))
for j, yy in enumerate([10.5, 16.0, 21.0, 29.0, 34.5, 40.0, 52.0, 58.0, 63.0, 71.0, 77.0, 82.0, 91.0, 97.0, 110.0]):
    bulb_string(yy, 4.25 + (j % 2) * 0.25, j)
# ---------------- S3: dried seafood / abalone stall in the 參茸海味湯料區 (x 3-5, y 38-42) ----------------
FX, FY = 3.0, 40.0
SEA_RED = toon('giftred', hx('b8262e'), warm=0.5, lit=0.35); SEA_GOLD = toon('giftgold', hx('d9a63a'), warm=0.5, lit=0.55)
GLASS = toon('jarglass', hx('cfe0e2'), lit=0.75); LID = toon('jarlid', hx('c8323a'), lit=0.4)
FILL = [toon('mushroom', hx('6b4a32'), warm=0.6, lit=0.15), toon('scallop', hx('d8a34a'), warm=0.8, lit=0.35),
        toon('maw', hx('ead9b0'), warm=0.4, lit=0.5), toon('abalone', hx('a8743e'), warm=0.7, lit=0.3)]
SX = FX + 0.35                                    # counter centre (front edge x ~3.0, staff side x ~3.7)
BX = [(SX, FY, 0.5, 0.7, 2.8, 1.0, 0), (SX, FY, 1.02, 0.76, 2.9, 0.05, 1),               # counter + red top
      (SX - 0.36, FY, 0.5, 0.02, 2.7, 0.75, 2),                                           # gold front panel
      (FX + 2.0, FY, 1.4, 0.08, 3.6, 2.8, 3),                                             # back wall
      (FX - 0.05, FY + 1.75, 1.3, 0.09, 0.09, 2.6, 4)]   # booth posts
for t_ in range(4):                               # tiered shelves on the back wall
    z = 0.62 + t_ * 0.42; d = 0.5 - t_ * 0.06
    BX.append((FX + 1.95 - d / 2, FY, z, d, 3.3, 0.035, 0))
boxes_obj('sea_booth', BX, [WHT, RED, toon('panelgold', hx('d9a63a'), lit=0.5), toon('seawall', hx('7a2a24'), lit=0.3), toon('alu', hx('cfd2d4'), lit=0.5)])
rs = random.Random(88)
for t_ in range(4):                               # glass jars of dried mushrooms, scallops, fish maw on the shelves
    z = 0.62 + t_ * 0.42; d = 0.5 - t_ * 0.06; xj = FX + 1.95 - d / 2
    for i in range(9):
        yj = FY - 1.45 + i * 0.36 + rs.uniform(-0.03, 0.03)
        if (i + t_) % 3 == 0:                     # red/gold gift box between jars
            boxes_obj(f'shbox{t_}{i}', [(xj, yj, z + 0.13, 0.26, 0.24, 0.24, 0), (xj - 0.131, yj, z + 0.13, 0.005, 0.12, 0.12, 1)], [SEA_RED, SEA_GOLD])
            continue
        h = rs.uniform(0.13, 0.17)
        prim('cyl', f'jar{t_}{i}', (xj, yj, z + 0.02 + h), (0.09, 0.09, h), GLASS, seg=12)
        prim('cyl', f'jarf{t_}{i}', (xj, yj, z + 0.02 + h * 0.8), (0.078, 0.078, h * 0.78), FILL[rs.randrange(4)], seg=10)
        prim('cyl', f'jarl{t_}{i}', (xj, yj, z + 0.04 + 2 * h), (0.095, 0.095, 0.02), LID, seg=12)
# stacked red and gold gift boxes and round tins on the counter
GB = []
for i in range(5):
    yb = FY - 1.25 + i * 0.32
    for k in range(2 - (i % 2)):
        GB.append((SX + 0.08, yb, 1.1 + k * 0.17, 0.34, 0.28, 0.16, (i + k) % 2))
boxes_obj('giftstack', GB, [SEA_RED, SEA_GOLD])
for i in range(4):                                # tins (abalone)
    yt = FY + 1.0 + i * 0.2
    for k in range(2 if i % 2 else 3):
        prim('cyl', f'tin{i}{k}', (SX - 0.12, yt, 1.11 + k * 0.1), (0.085, 0.085, 0.045), SEA_GOLD if (i + k) % 2 else SEA_RED, seg=14)
# painted booth board 安記海味 (booth 2B50-59) (red board, gold lettering) and the hand-written 年貨 優惠 board
boxes_obj('sea_board', [(FX - 0.08, FY, 2.32, 0.06, 2.9, 0.62, 0), (FX - 0.1, FY, 2.66, 0.07, 3.0, 0.07, 1), (FX - 0.1, FY, 1.98, 0.07, 3.0, 0.05, 1)], [SEA_RED, SEA_GOLD])
text('sea_board_t', '安記海味', (FX - 0.12, FY + 0.25, 2.31), 0.5, glow('goldink', (0.93, 0.76, 0.36)), rot=(math.radians(90), 0, math.radians(-90)))
text('sea_board_no', '2B50-59', (FX - 0.12, FY - 1.05, 2.27), 0.17, glow('goldink', (0.93, 0.76, 0.36)), rot=(math.radians(90), 0, math.radians(-90)))
boxes_obj('nh_board', [(SX - 0.2, FY - 1.15, 1.5, 0.03, 0.9, 0.72, 0), (SX - 0.18, FY - 1.15, 1.12, 0.05, 0.05, 0.2, 1)], [toon('kraft', hx('f2e6c8'), lit=0.7), toon('pole', P['pole'])])
text('nh_t1', '鮑魚福袋', (SX - 0.22, FY - 1.15, 1.7), 0.2, glow('marker', (0.72, 0.1, 0.1)), rot=(math.radians(90), 0, math.radians(-90)))
text('nh_t2', '$248', (SX - 0.22, FY - 1.15, 1.47), 0.26, glow('marker2', (0.14, 0.2, 0.36)), rot=(math.radians(90), 0, math.radians(-90)))
text('nh_t3', '年貨 優惠', (SX - 0.22, FY - 1.15, 1.26), 0.13, glow('marker2', (0.14, 0.2, 0.36)), rot=(math.radians(90), 0, math.radians(-90)))
# striped canopy underside + warm bulbs (no flat colour block at the top of the frame)
boxes_obj('fb_stripes', [(FX + 1.0, FY - 1.55 + k * 0.62, 2.72, 2.1, 0.3, 0.012, 0) for k in range(6)] +
          [(FX + 1.0, FY, 2.74, 2.2, 3.6, 0.03, 1)], [WHT, RED])
for k in range(5):
    pv = empty(f'fbpv{k}', (FX + 0.5 + (k % 2) * 0.6, FY - 1.2 + k * 0.6, 2.7))
    prim('cyl', f'fbw{k}', (0, 0, -0.08), (0.005, 0.005, 0.08), toon('wire', hx('2a2420')), parent=pv, seg=4)
    prim('sph', f'fbbulb{k}', (0, 0, -0.2), (0.06, 0.06, 0.075), glow('bulb', BULB), coll=NOINK, seg=8, parent=pv)
    drv(pv, 'rotation_euler', 0, f'radians(5)*sin(frame/30*2*pi*0.6+{k * 0.9:.2f})')
POOLS.append((FX + 0.2, FY, 1.6, 1.8, 1.0))
# vendor: face, cap, apron, both arms
VX, VY = FX + 0.95, FY + 0.6
vend = person('vendor', hx('c8323a'), hx('34374a'), walk=False, hair='cap', top='tee', face=True, bag='', skin=SKINS[1])
vend.location = (VX, VY, 0); vend.rotation_euler = (0, 0, math.radians(90))
prim('box', 'apron', (0, 0.112, 1.0), (0.165, 0.008, 0.3), toon('apron', hx('ece6d6')), parent=vend)
prim('box', 'apron_n', (0, 0.1, 1.33), (0.09, 0.008, 0.04), toon('apron', hx('ece6d6')), parent=vend)
drv(bpy.data.objects['vendor_hd'], 'rotation_euler', 0, '0.08+0.05*sin(frame*0.05)')          # looking down at the tray
drv(bpy.data.objects['vendor_hd'], 'rotation_euler', 2, '0.22*sin(frame*0.035)-0.05')        # slight head turn
# human head: replace the mannequin face with jaw, ears, sketch eyes + brows, nose, mouth, cheek shading, blink
for nm in ('vendor_eye-1', 'vendor_eye1', 'vendor_nose', 'vendor_mouth'):
    bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True)
hdv = bpy.data.objects['vendor_hd']; headv = bpy.data.objects['vendor_head']; skv = headv.active_material
headv.scale = (0.084, 0.094, 0.108)
jaw = prim('sph', 'vendor_jaw', (0, 0.026, 0.05), (0.07, 0.075, 0.062), skv, parent=hdv, seg=14); jaw['same_idx'] = 'vendor_head'
for sd_ in (-1, 1):
    prim('sph', f'vendor_ear{sd_}', (sd_ * 0.086, -0.004, 0.098), (0.014, 0.024, 0.03), skv, parent=hdv, seg=8)
    ck = prim('sph', f'vendor_cheek{sd_}', (sd_ * 0.047, 0.07, 0.064), (0.018, 0.012, 0.012), toon('cheek', hx('b98a70')), parent=hdv, seg=8); ck['same_idx'] = 'vendor_head'
    for j_ in range(3):        # eye: a short curved upper-lid stroke (3 tiny segments) + pupil dot that blinks
        ex = sd_ * (0.022 + 0.01 * j_); ez = 0.112 + (0.003 if j_ == 1 else 0)
        e_ = prim('box', f'vendor_lid{sd_}{j_}', (ex, 0.098 - 0.004 * abs(j_ - 1), ez), (0.0056, 0.003, 0.0018), FACE_INK, parent=hdv, rot=(0, sd_ * (j_ - 1) * 0.35, 0)); e_['same_idx'] = 'vendor_head'
    pu = prim('sph', f'vendor_pupil{sd_}', (sd_ * 0.032, 0.099, 0.106), (0.0055, 0.003, 0.0055), FACE_INK, parent=hdv, seg=6); pu['same_idx'] = 'vendor_head'
    drv(pu, 'scale', 2, '0.0007 if (frame%95)<4 else 0.0055')                                  # blink
    br = prim('box', f'vendor_brow{sd_}', (sd_ * 0.033, 0.094, 0.133), (0.016, 0.003, 0.0028), toon('hair', P['hair']), parent=hdv, rot=(0, -sd_ * 0.12, 0)); br['same_idx'] = 'vendor_head'
for nm_, loc_, sc_, rot_ in (('vendor_nose', (0.004, 0.103, 0.088), (0.0035, 0.004, 0.017), (0, 0.15, 0)),
                             ('vendor_nosetip', (0.009, 0.1, 0.073), (0.008, 0.004, 0.0025), (0, 0, 0)),
                             ('vendor_mouth', (0, 0.1, 0.042), (0.017, 0.004, 0.0025), (0, 0, 0))):
    o_ = prim('box', nm_, loc_, sc_, FACE_INK, parent=hdv, rot=rot_); o_['same_idx'] = 'vendor_head'
# staff hands a red shopping bag across the counter (both arms reach, bag swings), the shopper takes it
K = '(0.5+0.5*sin(frame/30*2*pi/2.4-pi/2))'
for sd_ in (1, -1):
    drv(bpy.data.objects[f'vendor_sh{sd_}'], 'rotation_euler', 0, f'0.35+0.85*{K}')
    drv(bpy.data.objects[f'vendor_el{sd_}'], 'rotation_euler', 0, f'0.55-0.35*{K}')
bagpv = empty('redbag_pv', (0, 0.0, -0.3), parent=bpy.data.objects['vendor_el1'])
boxes_obj('redbag', [(0, 0.02, -0.16, 0.26, 0.12, 0.3, 0), (0, 0.02, 0.02, 0.012, 0.012, 0.1, 1)], [SEA_RED, SEA_GOLD], loc=(0, 0, 0)).parent = bagpv
text('redbag_t', '福', (0, 0.085, -0.15), 0.12, glow('goldink', (0.93, 0.76, 0.36)), rot=(math.radians(90), 0, math.radians(180))).parent = bagpv
shp = person('shopper0', hx('e3a83a'), hx('34374a'), walk=False, rr=random.Random(901), bag='')
shp.location = (FX - 0.25, FY + 0.6, 0); shp.rotation_euler = (0, 0, math.radians(-90))
drv(bpy.data.objects['shopper0_sh-1'], 'rotation_euler', 0, f'0.3+0.9*{K}')
drv(bpy.data.objects['shopper0_el-1'], 'rotation_euler', 0, f'0.4-0.2*{K}')
for k in range(3):                                # a small queue waiting their turn, shuffling and looking around
    rr = random.Random(910 + k)
    q = person(f'queue{k}', rr.choice(P['cloth']), rr.choice(P['pants']), walk=False, rr=rr)
    q.location = (FX - 0.45 - 0.08 * k, FY + 1.3 + k * 0.62, 0); q.rotation_euler = (0, 0, math.radians(-160 + k * 8))
    drv(q, 'rotation_euler', 2, f'{math.radians(-160 + k * 8):.3f}+0.25*sin(frame*0.05+{k * 2})')
    drv(bpy.data.objects[f'queue{k}_sh1'], 'rotation_euler', 0, f'0.15+0.25*max(0,sin(frame*0.06+{k * 3}))')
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

# zone fascia over the opening: 參茸海味湯料區
boxes_obj('fp_wall', [(2.5, (FOOD_Y0 + FOOD_Y1) / 2, 3.15, 0.1, FOOD_Y1 - FOOD_Y0, 0.7, 0), (2.48, (FOOD_Y0 + FOOD_Y1) / 2, 3.46, 0.08, FOOD_Y1 - FOOD_Y0, 0.12, 1),
                      (5.6, (FOOD_Y0 + FOOD_Y1) / 2, 1.4, 0.1, FOOD_Y1 - FOOD_Y0, 2.8, 2)], [WHT, RED, toon('seawall', hx('7a2a24'), lit=0.3)])
text('fp_fas', '參茸海味湯料區', (2.44, (FOOD_Y0 + FOOD_Y1) / 2, 3.12), 0.42, glow('fasred', (0.72, 0.13, 0.13)), rot=(math.radians(90), 0, math.radians(-90)))

# ---------------- the crowd: walking both ways down the aisle and through the gate ----------------
wi = 0
def lane():        # walkers keep off the camera line (x about -0.4..0.6) so nobody walks through the lens
    return R.uniform(-2.0, -0.45) if R.random() < 0.5 else R.uniform(0.7, 2.0)
for i in range(56):                          # the evening crowd along the whole aisle
    d = 1 if i % 2 else -1
    walker(wi, lane(), R.uniform(10, 116), d, R.uniform(0.9, 1.4), 9.0, 118, pause=R.choice([0, 0, 0.85, 0.95])); wi += 1
# people coming in through the gate and going out (lanes avoid the S4/S5 camera line at x ~0)
for i in range(18):
    d = 1 if i % 3 else -1
    x = R.choice([-2.6, -2.1, -0.75, 0.85, 1.9, 2.6]) + R.uniform(-0.15, 0.15)
    walker(wi, x, R.uniform(-6, 14), d, R.uniform(0.95, 1.3), -6.5, 15.0); wi += 1
# Hing Fat Street pavement walkers (walk along x)
for i in range(10):
    rr = random.Random(300 + i)
    sp = rr.uniform(1.05, 1.45)
    p = person(f'x{i}', rr.choice(P['cloth']), rr.choice(P['pants']), speed=sp, phase=rr.uniform(0, 6), rr=rr)
    d = 1 if i % 2 else -1
    drv(p, 'location', 0, f'-22+(({rr.uniform(0, 44):.2f}+{d * sp:.2f}*frame/30)%44)')
    p.location.y = rr.choice([rr.uniform(-6.2, -3.0), rr.uniform(-21.5, -16.0)])
    p.rotation_euler = (0, 0, math.radians(-90 if d > 0 else 90))
# S1 foreground: people crossing Hing Fat Street to the gate (backs to us), keeping pace with the dolly
for i, (x, off, sp) in enumerate([(-1.45, 4.4, 1.3), (-0.85, 4.5, 1.3), (1.5, 5.6, 1.45), (0.9, 7.8, 1.35), (-2.6, 6.4, 1.5), (2.4, 3.6, 1.35)]):
    rr = random.Random(600 + i)
    p = person(f'f{i}', rr.choice(P['cloth']), rr.choice(P['pants']), speed=sp, phase=rr.uniform(0, 6) if i != 1 else 2.2, rr=rr,
               bag='strap' if i == 2 else None)
    drv(p, 'location', 0, f'{x:.2f}')
    drv(p, 'location', 1, f'-23+{off:.2f}+{sp:.2f}*frame/30')
    p.rotation_euler = (0, 0, 0)
    if i in (0, 1):
        sg = -1 if i == 0 else 1
        drv(bpy.data.objects[f'f{i}_hd'], 'rotation_euler', 2, f'{sg}*(0.25+0.35*max(0,sin(frame*0.07+{i * 2.4})))')
    if i == 3: phone('f3')
    if i == 4: carrier('f4', rr)
# browsers standing at booth counters: turn, lean, reach for goods
for i, (x, y) in enumerate([(1.7, 12), (-1.7, 14), (1.7, 19), (-1.7, 22), (1.75, 27), (-1.7, 31), (-1.7, 46), (1.7, 50), (-1.7, 55),
                            (1.7, 61), (-1.7, 68), (1.7, 74), (-1.7, 80), (1.7, 88), (-1.7, 95), (1.7, 33)]):
    rr = random.Random(400 + i)
    p = person(f'b{i}', rr.choice(P['cloth']), rr.choice(P['pants']), walk=False, rr=rr)
    p.location = (x, y, 0); p.rotation_euler = (0, 0, math.radians(90 if x > 0 else -90))
    drv(p, 'rotation_euler', 2, f'{math.radians(90 if x > 0 else -90):.3f}+0.25*sin(frame*0.05+{i})')
    drv(bpy.data.objects[f'b{i}_sh1'], 'rotation_euler', 0, f'0.6+0.5*sin(frame*0.12+{i})')
    drv(bpy.data.objects[f'b{i}_el1'], 'rotation_euler', 0, f'0.5+0.3*sin(frame*0.12+{i}+1)')
    if i % 3 == 0: carrier(f'b{i}', rr)

# ---------------- S4: families at the entry point (camera inside, looking back at the ticket kiosk) ----------------
def kid(name, cloth, x, y0, sp, direction=1, lo=-6.5, hi=15.0):
    rr = random.Random(sum(map(ord, name)))
    p = person(name, cloth, rr.choice(P['pants']), scale=0.56, speed=sp, phase=rr.uniform(0, 6), rr=rr, bag='', hair=rr.choice(['short', 'pony', 'cap']))
    bpy.data.objects[name + '_hd'].scale = (1.35, 1.35, 1.35)                    # children: bigger head for the body
    T = p['T']; drv(p, 'location', 0, f'{x:.2f}')
    drv(p, 'location', 1, f'{lo:.2f}+(({y0 - lo:.2f}+{direction * sp:.3f}*{T})%{hi - lo:.2f})')
    p.rotation_euler = (0, 0, 0 if direction > 0 else math.pi)
    return p
def adult(name, cloth, x, y0, sp, direction=1, lo=-6.5, hi=15.0, hair_col=None, hair=None, scale=1.0):
    rr = random.Random(sum(map(ord, name)))
    p = person(name, cloth, rr.choice(P['pants']), scale=scale, speed=sp, phase=rr.uniform(0, 6), rr=rr, bag='', hair=hair, hair_col=hair_col)
    T = p['T']; drv(p, 'location', 0, f'{x:.2f}')
    drv(p, 'location', 1, f'{lo:.2f}+(({y0 - lo:.2f}+{direction * sp:.3f}*{T})%{hi - lo:.2f})')
    p.rotation_euler = (0, 0, 0 if direction > 0 else math.pi)
    return p
# family 1: mum + small child holding hands, walking in through lane 3 (x ~2.1)
adult('mum1', hx('c9826a'), 2.35, -0.5, 0.85, hair='long')
kid('kid1', hx('e3b04b'), 1.85, -0.5, 0.85)
o = bpy.data.objects['mum1_sh-1']; o.animation_data_clear(); o.rotation_euler = (0.15, 0.35, 0)        # hand down to the child
o = bpy.data.objects['kid1_sh1']; o.animation_data_clear(); o.rotation_euler = (0.2, -1.0, 0)
# family 2: grandpa (grey hair, slower, walking stick) + dad + child, lane 1 (x ~ -2.2)
gp = adult('grandpa', hx('5d5d66'), -2.55, 1.0, 0.62, hair='short', hair_col=hx('c9c6c0'))
cane = prim('cyl', 'cane', (0, 0.06, -0.42), (0.012, 0.012, 0.42), toon('cane', hx('6c4a36')), parent=bpy.data.objects['grandpa_el1'], seg=6)
adult('dad2', hx('24406e'), -1.95, 1.6, 0.62)
kid('kid2', hx('c8443a'), -1.5, 1.4, 0.62)
# an older lady coming in through the next lane, and a couple leaving
adult('granny', hx('b07ab0'), -0.95, -2.0, 0.7, hair='bun', hair_col=hx('d6d2cc'))
adult('out1', hx('4d7a5a'), 1.0, 9.0, 1.1, direction=-1)
adult('out2', hx('e2d6b8'), 0.75, 10.0, 1.1, direction=-1)
carrier('out1', random.Random(5))
# ticket kiosk: staff inside, two people at the window, one paying
stf = person('tixstaff', hx('c8323a'), hx('2c2c30'), walk=False, face=False, bag='')
stf.location = (5.6, 3.0, 0); stf.rotation_euler = (0, 0, math.radians(90))
drv(bpy.data.objects['tixstaff_sh1'], 'rotation_euler', 0, '0.9+0.4*sin(frame*0.11)')
for k, (yq, rz) in enumerate(((2.6, -90), (3.6, -80))):
    q = person(f'queue{k}', [hx('5b8fc4'), hx('d9a441')][k], hx('34374a'), walk=False, bag='strap' if k else None)
    q.location = (3.3 - 0.5 * k, yq, 0); q.rotation_euler = (0, 0, math.radians(rz))
drv(bpy.data.objects['queue0_sh1'], 'rotation_euler', 0, '1.1+0.35*max(0,sin(frame*0.09))')            # handing over the money
drv(bpy.data.objects['queue0_el1'], 'rotation_euler', 0, '0.5+0.3*max(0,sin(frame*0.09))')
prim('box', 'note', (0, 0.05, -0.3), (0.06, 0.004, 0.035), toon('note', hx('7aa66a')), parent=bpy.data.objects['queue0_el1'])

# ---------------- S5: Visitor Centre (tourist with a suitcase showing a passport) ----------------
vcs = person('vcstaff', hx('2f7f8a'), hx('2c2c30'), walk=False, bag='')
vcs.location = (-5.6, 3.1, 0); vcs.rotation_euler = (0, 0, math.radians(-90))
drv(bpy.data.objects['vcstaff_sh-1'], 'rotation_euler', 0, '0.8+0.35*sin(frame*0.1)')
drv(bpy.data.objects['vcstaff_hd'], 'rotation_euler', 2, '0.2*sin(frame*0.04)')
tour = person('tourist', hx('e9e4d8'), hx('5a6472'), walk=False, bag='back', hair='cap')
tour.location = (-3.45, 3.2, 0); tour.rotation_euler = (0, 0, math.radians(90))
sh = bpy.data.objects['tourist_sh1']; el = bpy.data.objects['tourist_el1']
drv(sh, 'rotation_euler', 0, '0.85+0.08*sin(frame*0.07)'); el.rotation_euler = (1.1, 0, 0)
prim('box', 'passport', (0, 0.05, -0.31), (0.05, 0.007, 0.07), toon('passport', hx('7a2230'), lit=0.3), parent=el)
boxes_obj('suitcase', [(-3.3, 3.85, 0.38, 0.42, 0.26, 0.62, 0), (-3.3, 3.85, 0.85, 0.03, 0.03, 0.34, 1), (-3.3, 3.85, 1.03, 0.2, 0.03, 0.03, 1)],
          [toon('case', hx('2f5d8a'), lit=0.3), toon('alu', hx('cfd2d4'), lit=0.5)])
tour2 = person('tourist2', hx('d65a4a'), hx('34374a'), walk=False, bag='strap', hair='long')
tour2.location = (-3.0, 2.3, 0); tour2.rotation_euler = (0, 0, math.radians(70))
phone('tourist2')

# ---------------- cameras ----------------
C1 = cam('S1', [(0, (0.3, -23.0, 1.6), (0, 4, 4.7)), (104, (0.3, -12.5, 1.6), (0, 4, 5.4))], lens=22)
C2 = cam('S2', [(105, (0.1, 9.6, 1.75), (0, 40, 3.1)), (284, (0.1, 21.5, 1.75), (0.3, 52, 2.9))], lens=22)
C3 = cam('S3', [(285, (0.55, FY - 2.9, 1.62), (FX + 0.9, FY + 0.15, 1.75)), (354, (0.85, FY - 2.1, 1.6), (FX + 0.9, FY + 0.25, 1.72))], lens=27)
C4 = cam('S4', [(355, (-0.6, 10.2, 1.6), (3.6, 3.0, 1.7)), (489, (-0.4, 7.4, 1.6), (3.4, 2.4, 1.6))], lens=26)
C5 = cam('S5', [(490, (-0.1, 10.2, 1.65), (-4.4, 3.2, 1.5)), (579, (-0.1, 7.9, 1.65), (-4.0, 2.6, 1.6))], lens=26)
for f, c in ((0, C1), (105, C2), (285, C3), (355, C4), (490, C5)):
    mk = sc.timeline_markers.new(c.name, frame=f); mk.camera = c
sc.camera = C1
sc.frame_end = 579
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
