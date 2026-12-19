# Shenzhen day trip from HK: East Rail over the Shenzhen River, Admiralty gates, the border clock, Luohu e-channels, paying by phone - sketch-motion ink look (Temple Street v6 method), winter day. HK Unlocked, Blender 4.2
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1219)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = 466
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

# ---------------- world: clear winter afternoon, pale haze at the horizon to blue overhead ----------------
w = bpy.data.worlds.new('day'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.02; mr.inputs['From Max'].default_value = 0.8
cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp
e.elements[0].position = 0.0; e.elements[0].color = (0.93, 0.92, 0.86, 1)
e.elements[1].position = 1.0; e.elements[1].color = (0.38, 0.60, 0.86, 1)
m = e.elements.new(0.16); m.color = (0.80, 0.87, 0.92, 1)
m = e.elements.new(0.42); m.color = (0.56, 0.72, 0.90, 1)
bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], bg.inputs['Color'])
nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

import numpy as np
GX0, GX1, GY0, GY1, GRES = -40.0, 40.0, -40.0, 40.0, 0.25
# ---------------- materials ----------------
LIGHT = Vector((0.45, -0.55, 0.70)).normalized()
BULB = (1.0, 0.851, 0.627)          # #FFD9A0 warm bare bulb
_mats = {}
POOL_IMG = bpy.data.images.new('pools', int(round((GX1 - GX0) / GRES)), int(round((GY1 - GY0) / GRES)), alpha=False, float_buffer=True)   # baked at the end, looked up by every toon + ground material
def pool_lookup(n, g):
    mp = n.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Location'].default_value = (-GX0 / (GX1 - GX0), -GY0 / (GY1 - GY0), 0)
    mp.inputs['Scale'].default_value = (1 / (GX1 - GX0), 1 / (GY1 - GY0), 1)
    im = n.nodes.new('ShaderNodeTexImage'); im.image = POOL_IMG; im.interpolation = 'Linear'; im.extension = 'EXTEND'
    n.links.new(g.outputs['Position'], mp.inputs['Vector']); n.links.new(mp.outputs['Vector'], im.inputs['Vector'])
    return im.outputs['Color']

def night_tint(n, lit):
    """dusk: everything a little cooler and dimmer (more so up high), warm #FFD9A0 light where the bulb pools are"""
    g = n.nodes.new('ShaderNodeNewGeometry'); s = n.nodes.new('ShaderNodeSeparateXYZ')
    n.links.new(g.outputs['Position'], s.inputs[0])
    mr = n.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 45.0
    rp = n.nodes.new('ShaderNodeValToRGB'); r = rp.color_ramp
    r.elements[0].position = 0.0; r.elements[0].color = (1.0, 0.98, 0.95, 1)
    r.elements[1].position = 1.0; r.elements[1].color = (0.93, 0.96, 1.02, 1)
    n.links.new(s.outputs['Z'], mr.inputs['Value']); n.links.new(mr.outputs['Result'], rp.inputs['Fac'])
    hf = n.nodes.new('ShaderNodeMapRange'); hf.inputs['From Min'].default_value = 1.5; hf.inputs['From Max'].default_value = 7.0
    hf.inputs['To Min'].default_value = 1.0; hf.inputs['To Max'].default_value = 0.15
    n.links.new(s.outputs['Z'], hf.inputs['Value'])
    pm = n.nodes.new('ShaderNodeMath'); pm.operation = 'MULTIPLY'; pm.use_clamp = True
    pc = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(pool_lookup(n, g), pc.inputs[0])
    n.links.new(pc.outputs[0], pm.inputs[0]); n.links.new(hf.outputs['Result'], pm.inputs[1])
    mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
    n.links.new(pm.outputs[0], mx.inputs['Factor']); n.links.new(rp.outputs['Color'], mx.inputs['A'])
    mx.inputs['B'].default_value = (1.12, 1.02, 0.86, 1)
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
GW, GH = int(round((GX1 - GX0) / GRES)), int(round((GY1 - GY0) / GRES))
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
    pw.inputs['A'].default_value = (1.0, 0.98, 0.96, 1); pw.inputs['B'].default_value = (1.15, 1.03, 0.86, 1)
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

GROUND = bpy.data.collections.new('Ground'); sc.collection.children.link(GROUND)
SHADOW_M = None
PATH_C = hx('d9d0bf')
def contact_shadow(name, parent, rx=0.42, ry=0.32, z=0.012, loc=(0, 0, 0)):
    global SHADOW_M
    if SHADOW_M is None: SHADOW_M = ground_mat('shadow', PATH_C, slab=(0.5, 0.5), mortar=0.85, shadow=True)
    return prim('cyl', name, (loc[0], loc[1], z), (rx, ry, 0.002), SHADOW_M, coll=GROUND, seg=16, parent=parent)
def screen(name, col, strength=1.0): return toon(name, col, mottle=0.02)
def vis(obs, f_on, f_off=None):
    """show objects only from f_on to f_off (hide_render keys are constant)"""
    for ob in obs:
        ob.hide_render = True; ob.keyframe_insert('hide_render', frame=0)
        ob.hide_render = False; ob.keyframe_insert('hide_render', frame=f_on)
        if f_off is not None:
            ob.hide_render = True; ob.keyframe_insert('hide_render', frame=f_off)
        ob.hide_render = f_on > 0
def ext_text(name, body, loc, size, mat, extrude=0.0, rot=(math.radians(90), 0, 0), align='CENTER', coll=INK):
    ob = text(name, body, loc, size, mat, rot=rot, coll=coll); ob.data.extrude = extrude; ob.data.align_x = align
    return ob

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

# ---------------- figurines: visitors in motion, staff at the gates, the hero buyer ----------------
CLO = P['cloth'] + [hx('e3a83a'), hx('8fb2d8'), hx('d65a4a'), hx('f0e6d0'), hx('6f8fb8')]
STAFF = hx('1f7fc2')
def line_walker(i, x, y0, d, sp, lo, hi, kid=False):
    rr = random.Random(300 + i)
    s = 0.62 if kid else rr.uniform(0.93, 1.04)
    p = person(f'w{i}', rr.choice(CLO), rr.choice(P['pants']), scale=s, speed=sp, phase=rr.uniform(0, 6), rr=rr,
               bag=('' if kid else None), hair=(rr.choice(['short', 'pony']) if kid else None))
    if kid: bpy.data.objects[f'w{i}_hd'].scale = (1.3, 1.3, 1.3)
    T = p['T']
    drv(p, 'location', 0, f'{x:.2f}+0.08*sin(frame*0.04+{i})')
    drv(p, 'location', 1, f'{lo:.2f}+(({y0 - lo:.2f}+{d * sp:.3f}*{T})%{hi - lo:.2f})')
    p.rotation_euler = (0, 0, 0 if d > 0 else math.pi)
    if not kid and rr.random() < 0.3: phone(f'w{i}')
    return p
def x_walker(i, y, x0, d, sp, lo, hi, kid=False):
    rr = random.Random(500 + i)
    p = person(f'xw{i}', rr.choice(CLO), rr.choice(P['pants']), scale=(0.62 if kid else rr.uniform(0.93, 1.04)), speed=sp,
               phase=rr.uniform(0, 6), rr=rr, bag=('' if kid else None))
    if kid: bpy.data.objects[f'xw{i}_hd'].scale = (1.3, 1.3, 1.3)
    T = p['T']
    drv(p, 'location', 0, f'{lo:.2f}+(({x0 - lo:.2f}+{d * sp:.3f}*{T})%{hi - lo:.2f})')
    drv(p, 'location', 1, f'{y:.2f}+0.06*sin(frame*0.05+{i})')
    p.rotation_euler = (0, 0, -math.pi / 2 if d > 0 else math.pi / 2)
    return p
def cam(name, keys, lens=24):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_end = 700; cd.clip_start = 0.05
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
# ---------------- (cameras are set per shot below) ----------------

# ---------------- materials ----------------
WHITE = toon('white', hx('f4f1ea')); RED = toon('red', hx('c8443a')); YEL = toon('yel', hx('f2c14a')); DARK = toon('dark', hx('3a3640'))
STEELW = toon('steelw', hx('dfe3e6')); GLASS = toon('glass', hx('8fb0c8')); CREAM = toon('cream', hx('f0e2c4')); BROWN = toon('brown', hx('8a5a3c'))
GOLD = toon('gold', hx('dda12c')); NAVY = toon('navy', hx('2c3e66')); BOARDW = toon('boardw', hx('f7f1e3'), mottle=0.02)
INKT = toon('inkt', hx('2a2430'), mottle=0.0); REDT = toon('redt', hx('b8322a'), mottle=0.0); TEAL = toon('teal', hx('3f9f98'))
CONC = toon('conc', hx('cfcac0')); CONCD = toon('concd', hx('a9a59c')); ROADM = toon('roadm', hx('6f6a72'), mottle=0.04)
SEA = toon('sea', hx('6f9fb5'), mottle=0.14); HILL = toon('hill', hx('7d9a86'), mottle=0.05); HILLF = toon('hillf', hx('a3b5b4'), mottle=0.03)
GRAN = toon('gran', hx('c4b296'), mottle=0.10); GRAND = toon('grand', hx('9c8a72'), mottle=0.08); SKYO = toon('skyo', hx('b7d2ec'), mottle=0.0)
BULBM = glow('bulb', BULB, 1.0); GREENL = glow('greenl', hx('7be08a'), 1.2); WAKE = wash('wake', hx('ffffff'), 1.0)
PAVE = ground_mat('pave', hx('cdc6b8'), slab=(1.0, 1.0)); FLOOR = ground_mat('floor', hx('e4dfd4'), slab=(1.2, 1.2), mortar=0.86)

def setgroup(nm, loc):
    """parent every new top-level object created in a block to one empty, so a whole set can sit far from the others"""
    root = empty(nm, loc); before = set(bpy.data.objects[:])
    return root, before
def setclose(root, before):
    for ob in bpy.data.objects:
        if ob not in before and ob.parent is None and ob is not root and ob.type != 'CAMERA': ob.parent = root

def bulb_string(nm, a, b, n, sag=0.5, pool=0.3):
    a, b = Vector(a), Vector(b)
    for i in range(n + 1):
        t = i / n; p = a + (b - a) * t; p.z -= sag * math.sin(math.pi * t)
        bb = prim('sph', f'{nm}_b{i}', tuple(p), (0.07, 0.07, 0.09), BULBM, coll=NOINK, seg=6)
        drv(bb, 'location', 2, f'{p.z:.3f}+0.03*sin(frame*0.25+{i * 0.9:.2f})')
    m_ = (a + b) / 2 - Vector((0, 0, sag * 0.64)); d_ = b - a
    w_ = prim('cyl', f'{nm}_wire', tuple(m_), (0.012, 0.012, d_.length / 2), DARK, seg=4)
    w_.rotation_mode = 'QUATERNION'; w_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d_.normalized())

def rod(nm, a, b, r, mat, coll=INK, seg=4):
    a, b = Vector(a), Vector(b); d_ = b - a
    o = prim('cyl', nm, tuple((a + b) / 2), (r, r, d_.length / 2), mat, coll=coll, seg=seg)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d_.normalized()); return o

def sign(nm, en, zh, loc, w, h, col=NAVY, txt=None, en_s=None, zh_s=None, rot=(math.radians(90), 0, 0)):
    txt = txt or BOARDW
    zs, es = zh_s or h * 0.40, en_s or h * 0.27
    w = max(w, len(zh) * zs * 1.02 + 0.5, len(en) * es * 0.56 + 0.5)
    b = prim('box', nm, loc, (w / 2, 0.06, h / 2), col, rot=(0, 0, rot[2]))
    y_off = -0.07
    cz = math.cos(rot[2]); sz = math.sin(rot[2])
    def at(dz): return (loc[0] - y_off * sz, loc[1] + y_off * cz, loc[2] + dz)
    t1 = text(nm + '_zh', zh, at(h * 0.19), zs, txt, rot=rot); t1['same_idx'] = nm
    t2 = text(nm + '_en', en, at(-h * 0.25), es, txt, rot=rot); t2['same_idx'] = nm
    return b

# ---------------- the golden bridge bus (named as text only, no logo) ----------------
def golden_bus(nm, door_open=False, pax=True):
    root = empty(nm)
    L, W, H = 12.0, 2.5, 3.4
    prim('box', nm + '_body', (0, 0, 0.45 + H / 2), (L / 2, W / 2, H / 2), GOLD, parent=root)
    prim('box', nm + '_band', (0, 0, 0.75), (L / 2 + 0.01, W / 2 + 0.01, 0.28), WHITE, parent=root)
    prim('box', nm + '_roof', (0, 0, 0.45 + H + 0.12), (L / 2 - 0.6, W / 2 - 0.15, 0.12), toon('roofw', hx('e9e4d8')), parent=root)
    for sd in (-1, 1):
        w = prim('box', f'{nm}_win{sd}', (0.2, sd * (W / 2 + 0.012), 2.65), (L / 2 - 0.9, 0.01, 0.62), GLASS, parent=root); w['same_idx'] = nm + '_body'
        for i in range(6):
            m = prim('box', f'{nm}_mul{sd}_{i}', (-4.5 + i * 1.9, sd * (W / 2 + 0.02), 2.65), (0.05, 0.01, 0.62), GOLD, parent=root); m['same_idx'] = nm + '_body'
        t = text(f'{nm}_t{sd}', '港珠澳大橋穿梭巴士  HZMB SHUTTLE', (0.0, sd * (W / 2 + 0.03), 1.6), 0.72, toon('bustxt', hx('6e2a12'), mottle=0.0),
                 rot=(math.radians(90), 0, 0 if sd < 0 else math.pi)); t['same_idx'] = nm + '_body'; t.parent = root
    prim('box', nm + '_wind', (L / 2 + 0.012, 0, 2.4), (0.01, W / 2 - 0.12, 0.95), GLASS, parent=root)['same_idx'] = nm + '_body'
    prim('box', nm + '_dest', (L / 2 + 0.02, 0, 3.55), (0.01, 0.9, 0.16), toon('dest', hx('2a2430'), mottle=0.0), parent=root)
    text(nm + '_destt', '澳門 MACAO', (L / 2 + 0.035, 0, 3.55), 0.24, glow('ledamber', hx('ffc46a'), 1.1), rot=(math.radians(90), 0, math.pi / 2))
    bpy.data.objects[nm + '_destt'].parent = root
    for i, x in enumerate((-3.9, 4.2)):
        for sd in (-1, 1):
            wh = prim('cyl', f'{nm}_wh{i}{sd}', (x, sd * 1.12, 0.5), (0.5, 0.5, 0.15), DARK, rot=(math.pi / 2, 0, 0), seg=12, parent=root)
    if door_open:
        prim('box', nm + '_door', (4.6, -(W / 2 + 0.02), 1.7), (0.55, 0.01, 1.2), DARK, parent=root)
    if pax:
        rr = random.Random(len(nm) * 7)
        for i in range(7):
            if rr.random() < 0.75:
                prim('sph', f'{nm}_pax{i}', (-4.3 + i * 1.4, -0.55, 2.62), (0.12, 0.12, 0.15), toon('hair', P['hair']), parent=root, seg=8)
                prim('sph', f'{nm}_paxb{i}', (-4.3 + i * 1.4 + 0.5, 0.55, 2.62), (0.12, 0.12, 0.15), toon('hair', P['hair']), parent=root, seg=8)
    return root

def car(nm, col, loc, L=4.4):
    root = empty(nm, loc)
    prim('box', nm + '_b', (0, 0, 0.65), (L / 2, 0.9, 0.38), toon('car_' + nm[-1], col), parent=root)
    prim('box', nm + '_c', (-0.2, 0, 1.25), (L * 0.28, 0.78, 0.26), GLASS, parent=root)
    for x in (-L * 0.32, L * 0.32):
        for sd in (-1, 1): prim('cyl', f'{nm}_w{x:.1f}{sd}', (x, sd * 0.85, 0.32), (0.32, 0.32, 0.1), DARK, rot=(math.pi / 2, 0, 0), seg=8, parent=root)
    return root

# ---------------- props in hands ----------------
def hold(nm, kind):
    """forearm raised holding a card / passport / bank note"""
    sh = bpy.data.objects[f'{nm}_sh1']; el = bpy.data.objects[f'{nm}_el1']
    for o_ in (sh, el): o_.animation_data_clear()
    sh.rotation_euler = (0.55, 0, 0.1); el.rotation_euler = (1.2, 0, 0)
    if kind == 'card': prim('box', f'{nm}_card', (0, 0.03, -0.29), (0.045, 0.006, 0.03), toon('cardc', hx('f2ead8'), mottle=0.0), parent=el)
    elif kind == 'octo': prim('box', f'{nm}_card', (0, 0.03, -0.29), (0.045, 0.006, 0.03), toon('octo', hx('e3a83a'), mottle=0.0), parent=el)
    elif kind == 'pass': prim('box', f'{nm}_card', (0, 0.03, -0.29), (0.045, 0.012, 0.063), toon('passp', hx('7a2a34'), mottle=0.0), parent=el)
    elif kind == 'permit': prim('box', f'{nm}_card', (0, 0.03, -0.29), (0.045, 0.006, 0.03), toon('permitc', hx('5f9fb0'), mottle=0.0), parent=el)
    elif kind == 'note': prim('box', f'{nm}_card', (0, 0.05, -0.3), (0.075, 0.004, 0.036), toon('note100', hx('c8443a'), mottle=0.0), parent=el)

def walker_y(nm, i, x, y0, sp, lo, hi, z_expr=None, kind=None, kid=False, d=1):
    rr = random.Random(700 + i)
    s = 0.62 if kid else rr.uniform(0.93, 1.04)
    p = person(nm, rr.choice(CLO), rr.choice(P['pants']), scale=s, speed=sp, phase=rr.uniform(0, 6), rr=rr, bag=('' if kid else None),
               hair=(rr.choice(['short', 'pony']) if kid else None))
    if kid: bpy.data.objects[f'{nm}_hd'].scale = (1.3, 1.3, 1.3)
    T = p['T']
    yexp = f'({lo:.2f}+(({y0 - lo:.2f}+{d * sp:.3f}*{T})%{hi - lo:.2f}))'
    drv(p, 'location', 0, f'{x:.2f}+0.05*sin(frame*0.04+{i})')
    drv(p, 'location', 1, yexp)
    if z_expr: drv(p, 'location', 2, z_expr.replace('Y', yexp))
    p.rotation_euler = (0, 0, 0 if d > 0 else math.pi)
    if kind and not kid: hold(nm, kind)
    return p


# ---------------- the East Rail train (named as text only, no logo): white body, blue window band, red skirt ----------------
ERW = toon('erw', hx('eef0ee')); ERB = toon('erb', hx('2f5d9a')); ERR = toon('err', hx('c8443a')); ERG = toon('erg', hx('34404e'))
def erl_train(nm, cars=3, pax=True, dest='羅湖 LO WU'):
    root = empty(nm)
    L, W, H, Z0 = 22.0, 3.1, 3.5, 1.0
    for c in range(cars):
        x = -c * (L + 0.6)
        cn = f'{nm}_c{c}'
        prim('box', cn, (x, 0, Z0 + H / 2), (L / 2, W / 2, H / 2), ERW, parent=root)
        prim('box', cn + '_skirt', (x, 0, Z0 + 0.35), (L / 2 + 0.01, W / 2 + 0.01, 0.3), ERR, parent=root)['same_idx'] = cn
        prim('box', cn + '_roof', (x, 0, Z0 + H + 0.1), (L / 2 - 0.4, W / 2 - 0.2, 0.12), toon('roofw', hx('e9e4d8')), parent=root)
        for sd in (-1, 1):
            b_ = prim('box', f'{cn}_band{sd}', (x, sd * (W / 2 + 0.012), Z0 + 2.25), (L / 2 - 0.2, 0.01, 0.75), ERB, parent=root); b_['same_idx'] = cn
            for i in range(5):
                wv = prim('box', f'{cn}_w{sd}_{i}', (x - 8.4 + i * 4.2, sd * (W / 2 + 0.02), Z0 + 2.3), (1.3, 0.01, 0.55), GLASS, parent=root); wv['same_idx'] = cn
            for i in range(4):
                dv = prim('box', f'{cn}_d{sd}_{i}', (x - 6.3 + i * 4.2, sd * (W / 2 + 0.02), Z0 + 1.65), (0.62, 0.01, 1.35), toon('erdoor', hx('d9dcdc')), parent=root); dv['same_idx'] = cn
            t = text(f'{cn}_t{sd}', '東鐵綫 EAST RAIL', (x + 6.5, sd * (W / 2 + 0.04), Z0 + 0.95), 0.42, toon('ertxt', hx('2c3e66'), mottle=0.0),
                     rot=(math.radians(90), 0, 0 if sd < 0 else math.pi)); t['same_idx'] = cn; t.parent = root
            if pax:
                rr = random.Random(len(cn) * 13 + sd)
                for i in range(5):
                    if rr.random() < 0.7:
                        prim('sph', f'{cn}_px{sd}{i}', (x - 8.4 + i * 4.2 + rr.uniform(-0.6, 0.6), sd * 0.9, Z0 + 2.2), (0.13, 0.13, 0.16), toon('hair', P['hair']), parent=root, seg=8)
        for bx in (x - 7.5, x + 7.5):
            for sd in (-1, 1):
                prim('cyl', f'{cn}_wh{bx:.0f}{sd}', (bx, sd * 0.75, 0.45), (0.42, 0.42, 0.1), DARK, rot=(math.pi / 2, 0, 0), seg=10, parent=root)
    # front cab: sloped nose, windscreen, destination LED
    prim('box', nm + '_nose', (L / 2 + 0.6, 0, Z0 + 1.6), (0.7, W / 2 - 0.05, 1.6), ERW, parent=root)['same_idx'] = f'{nm}_c0'
    prim('box', nm + '_scr', (L / 2 + 0.95, 0, Z0 + 2.6), (0.4, W / 2 - 0.25, 0.75), GLASS, rot=(0, math.radians(-22), 0), parent=root)['same_idx'] = f'{nm}_c0'
    prim('box', nm + '_dst', (L / 2 + 0.02, 0, Z0 + H - 0.2), (0.7, 1.0, 0.2), toon('dest', hx('2a2430'), mottle=0.0), parent=root)
    d_ = text(nm + '_dstt', dest, (L / 2 + 0.74, 0, Z0 + H - 0.2), 0.26, glow('ledamber', hx('ffc46a'), 1.1), rot=(math.radians(90), 0, math.pi / 2)); d_.parent = root
    for sd in (-1, 1): prim('box', f'{nm}_hl{sd}', (L / 2 + 1.31, sd * 1.0, Z0 + 0.9), (0.02, 0.22, 0.1), glow('headl', hx('fff3d6'), 1.2), parent=root, coll=NOINK)
    return root

def track(nm, x0, x1, y, z, sleepers=True):
    bx = [(0.5 * (x0 + x1), y + sd * 0.72, z + 0.08, x1 - x0, 0.08, 0.16, 0) for sd in (-1, 1)]
    if sleepers: bx += [(x, y, z - 0.02, 0.25, 2.4, 0.06, 1) for x in range(int(x0), int(x1), 1)]
    boxes_obj(nm, bx, [STEELW, toon('sleeper', hx('8a8076'))])

# =============== SET A: the rail bridge over the Shenzhen River at Lo Wu, Shenzhen towers beyond (far south) ===============
SY = -3000.0
SA, _b = setgroup('SETA', (0, SY, 0))
RIVER = toon('river', hx('7fa6a0'), mottle=0.12); BANK = toon('bank', hx('8fae7c'), mottle=0.08); REED = toon('reed', hx('6f8f5a'), mottle=0.1)
prim('plane', 'groundA', (0, 0, -0.05), (1400, 1400, 1), BANK)
prim('plane', 'riverA', (0, 0, 0.0), (24, 700, 1), RIVER)
for sd in (-1, 1):
    boxes_obj(f'embank{sd}', [(sd * 27, 0, 0.6, 6, 1400, 1.2, 0)], [toon('embk', hx('b7ad9a'))])
rs = random.Random(5)
RIPL = toon('ripple3', hx('a9c8c2'), mottle=0.0)
for i in range(220):
    x, y = rs.uniform(-22, 22), rs.uniform(-200, 120)
    rp = prim('box', f'rip{i}', (x, y, 0.03), (rs.uniform(0.5, 1.4), 0.05, 0.01), RIPL, coll=NOINK, rot=(0, 0, rs.uniform(-0.25, 0.25)))
    drv(rp, 'location', 1, f'{y:.1f}+0.8*sin(frame*0.05+{i})')
for i in range(140):     # reeds and shrubs on the banks
    sd = rs.choice((-1, 1)); x = sd * rs.uniform(31, 70); y = rs.uniform(-120, 60)
    prim('ico', f'shrub{i}', (x, y, 0.6), (rs.uniform(0.8, 2.2), rs.uniform(0.8, 2.2), rs.uniform(0.6, 1.4)), REED)
DZ = 7.0
boxes_obj('deckA', [(0, 0, DZ - 0.6, 1400, 7.0, 1.2, 0)], [CONC])
track('trackA', -700, 700, 0, DZ)
piersA = [(x, 0, (DZ - 1.2) / 2, 2.4, 5.0, DZ - 1.2, 0) for x in range(-690, 700, 24)]
boxes_obj('piersA', piersA, [CONCD])
for x in range(-690, 700, 12):     # overhead line masts
    prim('cyl', f'mast{x}', (x, -3.2, DZ + 3.2), (0.1, 0.1, 3.2), STEELW, seg=6)
    prim('box', f'masta{x}', (x, -1.6, DZ + 6.1), (0.08, 1.7, 0.08), STEELW)
boxes_obj('wireA', [(0, 0, DZ + 5.6, 1400, 0.03, 0.03, 0)], [DARK])
# the covered footbridge where people walk across to Luohu Port, parallel to the rail bridge
FB = 16.0
boxes_obj('footA', [(0, FB, DZ - 0.3, 1400, 5.0, 0.6, 0), (0, FB, DZ + 3.6, 1400, 5.6, 0.25, 1)] +
          [(x, FB + sd * 2.6, DZ + 1.6, 0.25, 0.25, 3.8, 2) for x in range(-300, 300, 6) for sd in (-1, 1)] +
          [(x, FB, (DZ - 0.6) / 2, 1.6, 3.0, DZ - 0.6, 2) for x in range(-300, 300, 30)],
          [CONC, toon('fbroof', hx('5f7f9a')), STEELW])
boxes_obj('footArail', [(0, FB - 2.5, DZ + 0.55, 1400, 0.1, 1.1, 0)], [GLASS])
FBW = empty('fbwalk', (0, 0, DZ))
for i in range(16):
    w_ = x_walker(100 + i, FB + random.Random(i).uniform(-1.2, 1.2), random.Random(i * 3).uniform(-60, 60), (1 if i % 2 else -1), 1.0, -70.0, 70.0)
    w_.parent = FBW
sign('signA', 'Shenzhen River', '深圳河', (34, -14, 2.4), 3.4, 1.1, col=toon('green', hx('2f6f52')))
# Shenzhen towers in the haze beyond the river (generic, no landmark)
TW = [toon('tw0', hx('c9d3da'), mottle=0.03), toon('tw1', hx('b4c2cc'), mottle=0.03), toon('tw2', hx('d8dde0'), mottle=0.03), toon('tw3', hx('a7b8c4'), mottle=0.03)]
tw = random.Random(19)
twb = []
for i in range(70):
    x = tw.uniform(-420, 420); y = tw.uniform(260, 520); h = tw.uniform(30, 150) * (1.4 if abs(x) < 120 and tw.random() < 0.3 else 1.0)
    twb.append((x, y, h / 2, tw.uniform(14, 30), tw.uniform(14, 30), h, tw.randrange(4)))
boxes_obj('towers', twb, TW)
prim('sph', 'hillA', (-200, 900, -60), (700, 80, 160), HILLF, seg=24)
TRA = erl_train('trainA')
TRA.location = (0, 0, DZ + 0.1)
drv(TRA, 'location', 0, '-40+1.10*frame')
setclose(SA, _b)

# =============== SET B: Admiralty concourse, East Rail gates, the platform with a train waiting ===============
BX = 3000.0
SB, _b = setgroup('SETB', (BX, 0, 0))
prim('plane', 'floorB', (0, 0, 0), (30, 30, 1), FLOOR, coll=GROUND)
boxes_obj('roofB', [(0, 0, 5.2, 60, 60, 0.4, 0)] + [(x, 0, 4.9, 0.5, 60, 0.25, 1) for x in range(-28, 29, 4)], [toon('ceil', hx('f3f0e8')), toon('ceilr', hx('d9d3c6'))])
for x in (-12, 12):
    for y in (-10, 6): prim('cyl', f'colB{x}{y}', (x, y, 2.6), (0.45, 0.45, 2.6), toon('colw', hx('ebe6dc')), seg=12)
for i in range(14):
    prim('box', f'ceilL{i}', (-13 + i * 2, 2, 4.95), (0.5, 0.3, 0.03), glow('lampw', hx('fff3d6'), 1.0), coll=NOINK)
GATES = [-5.0, -3.0, -1.0, 1.0, 3.0, 5.0]
for i, gx_ in enumerate(GATES + [7.0]):
    x = gx_ - 1.0
    prim('box', f'gcab{i}', (x, 0, 0.5), (0.2, 0.9, 0.5), toon('gatec', hx('d7dbe0')))
    prim('box', f'gtop{i}', (x, 0, 1.02), (0.22, 0.92, 0.03), DARK)
    if i < 6:
        prim('box', f'grd{i}', (x + 0.22, -0.55, 1.08), (0.12, 0.1, 0.05), INKT)
        prim('box', f'grdl{i}', (x + 0.22, -0.66, 1.08), (0.1, 0.01, 0.03), GREENL, coll=NOINK)
for i, gx_ in enumerate(GATES):
    for sd in (-1, 1):
        fl = prim('box', f'flap{i}{sd}', (gx_ - 1.0 + (0.2 if sd < 0 else 1.8), 0, 0.75), (0.3, 0.02, 0.22), toon('flap', hx('b8d4e6')))
        drv(fl, 'rotation_euler', 2, f'{sd}*1.4*max(0,sin(frame*0.11+{i * 1.3}))')
sign('signB1', 'East Rail Line to Lo Wu', '東鐵綫 往羅湖', (0, 0.4, 3.6), 7.0, 1.2, col=toon('erlb', hx('3f8fd0')))
sign('signB2', 'Tap Octopus here', '八達通 拍卡入閘', (-8.5, 0.4, 2.7), 4.6, 0.95, col=NAVY)
sign('signB3', 'Admiralty', '金鐘', (8.5, 0.4, 2.7), 3.4, 0.95, col=NAVY)
# platform beyond the gates: yellow edge line, screen doors, a train waiting
boxes_obj('platB', [(0, 9.0, 0.02, 40, 0.3, 0.04, 0)], [toon('kerb', hx('e8d14a'))])
prim('plane', 'trackbedB', (0, 15, -0.9), (30, 5, 1), toon('ballast', hx('8a8076')))
psd = [(x, 10.0, 1.1, 1.4, 0.06, 2.2, 0) for x in range(-14, 15, 3)] + [(x + 1.5, 10.0, 1.1, 0.12, 0.25, 2.2, 1) for x in range(-14, 15, 3)]
boxes_obj('psdB', psd, [GLASS, STEELW])
trb = erl_train('trainB', cars=2, dest='羅湖 LO WU'); trb.location = (10.0, 12.2, -0.9)
boxes_obj('wallB', [(0, 18, 2.6, 40, 0.3, 5.2, 0)], [toon('wallb', hx('d8dde3'))])
boxes_obj('wallBf', [(0, -22, 2.6, 40, 0.3, 5.2, 0)], [toon('wallb', hx('d8dde3'))])
setclose(SB, _b)

# =============== SET E: the boundary hall late at night - the big clock at 10:30, Lok Ma Chau shutter coming down, Lo Wu still open ===============
EY = -300.0
SE, _b = setgroup('SETE', (BX, EY, 0))
prim('plane', 'floorE', (0, 0, 0), (30, 30, 1), ground_mat('floore', hx('d6d0c4'), slab=(0.9, 0.9), mortar=0.86), coll=GROUND)
boxes_obj('roofE', [(0, 0, 7.0, 60, 60, 0.3, 0)], [toon('ceile', hx('ece8de'))])
for i in range(10):
    for j in range(3): prim('box', f'ceilLe{i}_{j}', (-9 + i * 2, -8 + j * 4, 6.82), (0.3, 0.3, 0.03), glow('lampw', hx('fff3d6'), 1.0), coll=NOINK)
boxes_obj('wallE', [(0, 6, 3.5, 40, 0.3, 7.0, 0)], [toon('walle', hx('e6dfd0'))])
NIGHT = toon('nightwin', hx('26324f'), mottle=0.04)
for i in range(6): prim('box', f'winE{i}', (-12.5 + i * 5, 5.82, 5.6), (1.8, 0.02, 0.8), NIGHT, coll=NOINK)
# left gateway: Lok Ma Chau, a roller shutter rolls down
boxes_obj('gwL', [(-4.5, 5.7, 3.4, 5.8, 0.4, 0.3, 0), (-7.3, 5.7, 1.7, 0.3, 0.4, 3.4, 0), (-1.7, 5.7, 1.7, 0.3, 0.4, 3.4, 0)], [toon('gwf', hx('9aa3ab'))])
prim('box', 'gwLin', (-4.5, 5.9, 1.65), (2.5, 0.02, 1.65), toon('gwin', hx('4a4f5a')), coll=NOINK)
shut = boxes_obj('shutter', [(0, 0, -0.085 - k * 0.17, 5.2, 0.05, 0.15, k % 2) for k in range(20)], [toon('shut', hx('b9bec4')), toon('shut2', hx('a5abb2'))], loc=(-4.5, 5.45, 3.3))
drv(shut, 'scale', 2, '0.04+0.62*min(1,max(0,(frame-150)/55))')
sign('signE1', 'Lok Ma Chau Spur Line', '落馬洲支線', (-4.5, 5.4, 4.3), 5.6, 1.3, col=REDT)
prim('box', 'lampRed', (-4.5, 5.35, 3.75), (0.6, 0.02, 0.12), glow('redl', hx('ff5a4a'), 1.3), coll=NOINK)
# right gateway: Lo Wu, open, people walking through
boxes_obj('gwR', [(4.5, 5.7, 3.4, 5.8, 0.4, 0.3, 0), (1.7, 5.7, 1.7, 0.3, 0.4, 3.4, 0), (7.3, 5.7, 1.7, 0.3, 0.4, 3.4, 0)], [toon('gwf', hx('9aa3ab'))])
prim('box', 'gwRin', (4.5, 6.4, 1.65), (2.5, 0.02, 1.65), toon('gwlit', hx('f4e7c4')), coll=NOINK)
sign('signE2', 'Lo Wu', '羅湖', (4.5, 5.4, 4.3), 3.6, 1.3, col=toon('green', hx('2f6f52')))
prim('box', 'lampGrn', (4.5, 5.35, 3.75), (0.6, 0.02, 0.12), glow('grnl', hx('7be08a'), 1.3), coll=NOINK)
# the big clock between the gateways: 10:30 (hour hand halfway 10 -> 11, minute hand on 6)
CK = (0, 5.4, 5.3)
prim('cyl', 'clockrim', CK, (1.25, 1.25, 0.08), DARK, rot=(math.pi / 2, 0, 0), seg=32)
prim('cyl', 'clockface', (CK[0], CK[1] - 0.09, CK[2]), (1.12, 1.12, 0.02), toon('clockw', hx('fbf8f0'), mottle=0.0), rot=(math.pi / 2, 0, 0), seg=32, coll=NOINK)
for k in range(12):
    a = k * math.pi / 6
    prim('box', f'tick{k}', (CK[0] + 0.95 * math.sin(a), CK[1] - 0.12, CK[2] + 0.95 * math.cos(a)), (0.03, 0.01, 0.11 if k % 3 == 0 else 0.06), INKT, rot=(0, a, 0), coll=NOINK)
HA = (10.5 / 12) * 2 * math.pi
hh = empty('hourp', (CK[0], CK[1] - 0.14, CK[2])); hh.rotation_euler = (0, HA, 0)
prim('box', 'hourh', (0, 0, 0.28), (0.045, 0.01, 0.3), INKT, parent=hh, coll=NOINK)
mm = empty('minp', (CK[0], CK[1] - 0.15, CK[2]))
drv(mm, 'rotation_euler', 1, f'{math.pi:.4f}-0.004*max(0,205-frame)')
prim('box', 'minh', (0, 0, 0.42), (0.03, 0.01, 0.44), REDT, parent=mm, coll=NOINK)
prim('cyl', 'clockpin', (CK[0], CK[1] - 0.17, CK[2]), (0.06, 0.06, 0.01), INKT, rot=(math.pi / 2, 0, 0), seg=10, coll=NOINK)
boxes_obj('wallEf', [(0, -16, 3.5, 40, 0.3, 7.0, 0)], [toon('walle', hx('e6dfd0'))])
setclose(SE, _b)

# =============== SET C: Luohu arrival hall, e-channels; residents with the Home Return Permit, visitors with passports ===============
CY = 300.0
SC_, _b = setgroup('SETC', (BX, CY, 0))
prim('plane', 'floorC', (0, 0, 0), (30, 30, 1), ground_mat('floorc', hx('dcd6ca'), slab=(0.8, 0.8), mortar=0.88), coll=GROUND)
boxes_obj('roofC', [(0, 0, 6.0, 60, 60, 0.3, 0)] + [(x, 0, 5.72, 0.35, 60, 0.25, 1) for x in range(-27, 28, 3)] + [(0, y, 5.76, 60, 0.25, 0.2, 1) for y in range(-12, 10, 4)],
          [toon('ceilc', hx('f1eee6')), toon('ceilr', hx('d9d3c6'))])
for i in range(12):
    for j in range(4): prim('box', f'ceilLc{i}_{j}', (-11 + i * 2, -9 + j * 5, 5.82), (0.35, 0.35, 0.03), glow('lampw', hx('fff3d6'), 1.0), coll=NOINK)
for i, x in enumerate((-6.0, -3.6, -1.2, 1.2, 3.6, 6.0)):
    prim('box', f'ech{i}', (x - 0.9, 0, 1.0), (0.15, 1.4, 1.0), toon('echc', hx('cfd6dc')))
    prim('box', f'echg{i}', (x, -1.2, 0.9), (0.75, 0.03, 0.9), GLASS)
    prim('box', f'echg2{i}', (x, 1.2, 0.9), (0.75, 0.03, 0.9), GLASS)
    drv(bpy.data.objects[f'echg{i}'], 'location', 0, f'{x}+1.5*max(0,sin(frame*0.1+{i * 1.7}))')
    drv(bpy.data.objects[f'echg2{i}'], 'location', 0, f'{x}+1.5*max(0,sin(frame*0.1+{i * 1.7}+1.6))')
    prim('box', f'echr{i}', (x - 0.75, -0.9, 1.15), (0.06, 0.14, 0.1), INKT)
    prim('box', f'echrl{i}', (x - 0.68, -0.9, 1.15), (0.01, 0.1, 0.05), GREENL, coll=NOINK)
prim('box', 'echend', (6.9, 0, 1.0), (0.15, 1.4, 1.0), toon('echc', hx('cfd6dc')))
SZB = toon('szblue', hx('24518a'))
for k_, xs_ in enumerate((-2.7, 2.7)): sign(f'signC1{k_}', 'Luohu Port', '羅湖口岸', (xs_, 2.2, 4.5), 3.6, 1.2, col=SZB)   # one over each side: each shot sees a whole sign
sign('signC2', 'HK residents: Home Return Permit', '香港居民 回鄉證', (-5.0, 1.6, 3.0), 5.0, 1.1, col=SZB)
sign('signC3', 'Visitors: passport', '旅客 護照', (4.8, 1.6, 3.0), 3.8, 1.1, col=SZB)
boxes_obj('wallCb', [(0, 9, 3.0, 40, 0.3, 6.0, 0)], [toon('wallc', hx('e4ddcd'))])
boxes_obj('wallCf', [(0, -14, 3.0, 40, 0.3, 6.0, 0)], [toon('wallc', hx('e4ddcd'))])
setclose(SC_, _b)

# =============== SET D: a Shenzhen shop street (at the origin), the hero milk-tea counter where a visitor pays by phone ===============
prim('plane', 'paveD', (0, -60, -0.02), (60, 60, 1), PAVE, coll=GROUND)
prim('plane', 'roadD', (0, -60, -0.01), (5.5, 60, 1), ROADM, coll=GROUND)
SHOPC = [hx('e9e4da'), hx('cfd8de'), hx('f2e2c8'), hx('d7e2d2'), hx('e8d2c8'), hx('dcd4e6')]
NAMES = [('Milk tea', '奶茶'), ('Dumplings', '餃子'), ('Phone cases', '手機殼'), ('Noodles', '麵館'), ('Fruit', '水果'), ('Bakery', '麵包')]
for sd in (-1, 1):
    for i in range(6):
        y = -40 - i * 7.2; c_ = SHOPC[(i * 2 + (sd > 0)) % 6]
        x = sd * 13.2
        boxes_obj(f'shop{sd}_{i}', [(x, y, 9.0, 4.0, 7.0, 18.0, 0), (x - sd * 2.05, y, 3.3, 0.2, 7.2, 0.4, 1), (x - sd * 2.1, y, 18.1, 0.3, 7.2, 0.3, 1)],
                  [toon(f'shopc{(i * 2 + (sd > 0)) % 6}', c_), WHITE])
        for fl in (5.0, 8.4, 11.8, 15.2):
            prim('box', f'swin{sd}{i}{fl}', (x - sd * 2.02, y, fl + 0.9), (0.02, 2.8, 0.9), GLASS, coll=INK)['same_idx'] = f'shop{sd}_{i}'
        prim('box', f'awn{sd}{i}', (x - sd * 2.5, y, 3.05), (0.5, 3.0, 0.05), [RED, toon('awng', hx('3f7a5c')), toon('awny', hx('e3b04b'))][i % 3], rot=(0, -sd * 0.3, 0))
        prim('box', f'sopen{sd}{i}', (x - sd * 2.01, y, 1.4), (0.01, 2.8, 1.4), toon('shopin', hx('7a5a44')), coll=NOINK)
        en_, zh_ = NAMES[(i + (sd > 0) * 3) % 6]
        sign(f'ssign{sd}{i}', en_, zh_, (x - sd * 2.15, y, 4.3), 3.0, 0.9, col=[REDT, toon('green', hx('2f6f52')), NAVY][i % 3], rot=(math.radians(90), 0, -sd * math.pi / 2))
for sd in (-1, 1):
    for i in range(5):
        y = -38 - i * 9
        prim('cyl', f'trkD{sd}{i}', (sd * 7.5, y, 1.6), (0.18, 0.18, 1.6), BROWN, seg=6)
        prim('ico', f'treeDD{sd}{i}', (sd * 7.5, y, 4.2), (2.0, 2.0, 1.8), toon('tree', hx('5f8f5a'), mottle=0.12))
prim('sph', 'hillD', (0, -300, -20), (200, 40, 60), HILLF, seg=16)
# hero counter (left, first shop)
HX_, HY_ = -9.9, -47.2
boxes_obj('counter', [(HX_, HY_, 0.5, 1.0, 3.6, 1.0, 0), (HX_, HY_, 1.03, 1.1, 3.7, 0.06, 1)], [toon('ctr', hx('8a5a3c')), toon('ctrt', hx('e9dcc0'))])
for j in range(6):   # milk-tea cups on the counter
    prim('cyl', f'cup{j}', (HX_ - 0.2, HY_ - 1.4 + j * 0.3, 1.2), (0.06, 0.06, 0.12), toon('cup', hx('d9b48a')), seg=8)
# QR stand on the counter (no logo: a square of dark modules)
qr = empty('qrstand', (HX_ + 0.35, HY_ + 0.6, 1.06))
prim('box', 'qrb', (0, 0, 0.17), (0.02, 0.12, 0.17), WHITE, parent=qr)
qrr = random.Random(7)
for a in range(7):
    for b in range(7):
        if qrr.random() < 0.5 or (a in (0, 6) and b in (0, 6)):
            prim('box', f'qr{a}{b}', (0.025, -0.084 + a * 0.028, 0.08 + b * 0.028), (0.003, 0.012, 0.012), INKT, parent=qr)['same_idx'] = 'qrb'
sign('payD', 'Alipay · WeChat Pay', '支付寶 · 微信支付', (HX_ - 1.15, HY_ + 0.3, 2.5), 2.6, 0.8, col=BOARDW, txt=INKT, rot=(math.radians(90), 0, math.pi / 2))
sign('noOcto', 'Octopus', '八達通', (HX_ + 0.57, HY_ + 0.9, 0.55), 1.6, 0.75, col=toon('nored', hx('f6e6e2'), mottle=0.0), txt=INKT, rot=(math.radians(90), 0, math.pi / 2))
# the red cross over the Octopus board: not taken here
for k_, a in enumerate((0.38, -0.38)):
    prim('box', f'xout{k_}', (HX_ + 0.68, HY_ + 0.9, 0.55), (0.012, 0.95, 0.04), glow('xred', hx('e0362a'), 1.0), rot=(a, 0, 0), coll=NOINK)


def payphone(nm, reach=1.05, wob=0.0, side=1):
    """forearm raised forward holding a phone out (scan to pay)"""
    sh = bpy.data.objects[f'{nm}_sh{side}']; el = bpy.data.objects[f'{nm}_el{side}']
    for o_ in (sh, el): o_.animation_data_clear()
    if wob: drv(sh, 'rotation_euler', 0, f'{reach:.2f}+{wob:.2f}*sin(frame*0.12)')
    else: sh.rotation_euler = (reach, 0, 0.1)
    el.rotation_euler = (0.35, 0, 0)
    prim('box', f'{nm}_phone', (0, 0.03, -0.3), (0.035, 0.008, 0.07), toon('phone', hx('26262c')), parent=el)
    prim('box', f'{nm}_phs', (0, 0.04, -0.3), (0.03, 0.002, 0.06), glow('phscr', hx('cfe6f2'), 1.0), parent=el, coll=NOINK)

# ---------------- SET A: the hero train crossing; footbridge walkers were placed above ----------------
# ---------------- SET B crowd: passengers tapping Octopus through the gates to the platform ----------------
k = 0
for li, gx_ in enumerate(GATES):
    for j in range(3):
        rr = random.Random(40 + k)
        walker_y(f'pb{k}', k, BX + gx_ + rr.uniform(-0.1, 0.1), -10 + j * 6.0 + rr.uniform(0, 3), rr.uniform(0.95, 1.1), -10.5, 8.0,
                 kind='octo', kid=(k % 7 == 5)); k += 1
for j, (x, y) in enumerate([(BX - 9.5, 6.5), (BX + 9.5, 7.0), (BX - 7.5, 5.8)]):
    rr = random.Random(90 + j); q = person(f'pbw{j}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, phase=j)
    q.location = (x, y, 0); drv(q, 'rotation_euler', 2, f'0.1*sin(frame*0.05+{j})')
for i, (y, x0, d) in enumerate([(-6.5, -10, 1), (-8.0, 8, -1), (-4.0, 2, 1), (5.2, -12, 1), (6.0, 4, 1)]):
    xw = x_walker(40 + i, y, BX + x0, d, 1.0, BX - 15.0, BX + 15.0)
    if i % 2 == 0: carrier(f'xw{40 + i}', random.Random(i))
stf = person('staffB', hx('2f8f5a'), hx('2c2c30'), walk=False, rr=random.Random(77), hair='short', bag='')
stf.location = (BX + 7.4, -1.6, 0); stf.rotation_euler = (0, 0, 2.6)

# ---------------- SET E crowd: late travellers heading for the open Lo Wu gate; two stuck at the Lok Ma Chau shutter ----------------
for j in range(6):
    rr = random.Random(220 + j)
    walker_y(f'pe{j}', 220 + j, BX + 3.2 + (j % 3) * 1.3, EY - 12 + j * 3.0, rr.uniform(1.0, 1.15), EY - 13.0, EY + 5.0, kind=(None if j % 2 else 'pass'))
for j, x in enumerate((-5.4, -3.6)):
    rr = random.Random(260 + j); q = person(f'stuck{j}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, phase=j * 1.7, bag='back')
    q.location = (BX + x, EY + 3.2, 0); q.rotation_euler = (0, 0, math.pi + (0.3 if j else -0.3))
    if j == 0: phone(f'stuck{j}')
for i, (y, x0, d) in enumerate([(EY - 6.0, -8, 1), (EY - 9.0, 6, -1)]):
    x_walker(70 + i, y, BX + x0, d, 1.1, BX - 14.0, BX + 14.0)

# ---------------- SET C crowd: residents with the Home Return Permit on the left, visitors with passports on the right ----------------
for li, x in enumerate((-6.0, -3.6, -1.2, 1.2, 3.6, 6.0)):
    for j in range(2):
        rr = random.Random(150 + li * 5 + j)
        walker_y(f'pc{li}{j}', 150 + li * 5 + j, BX + x - 0.15, CY - 6.5 + j * 6.5 + rr.uniform(0, 2.5), rr.uniform(0.95, 1.08), CY - 7.2, CY + 7.0,
                 kind=('permit' if x < 0 else 'pass'))
for i, (y, x0, d) in enumerate([(CY - 4.0, -6, 1), (CY - 5.5, 9, -1), (CY + 4.5, -2, 1), (CY + 5.5, 8, -1)]):
    xw = x_walker(60 + i, y, BX + x0, d, 1.0, BX - 15.0, BX + 15.0)
    if i % 2 == 1: carrier(f'xw{60 + i}', random.Random(i + 3))
for j, x in enumerate((-8.4, 8.4)):
    o_ = person(f'officer{j}', hx('2c3e66'), hx('2c2c30'), walk=False, rr=random.Random(300 + j), hair='short', bag='')
    o_.location = (BX + x, CY - 1.8, 0); o_.rotation_euler = (0, 0, math.pi + (0.4 if j else -0.4))

# ---------------- SET D crowd: the shop street, the hero paying by phone at the milk-tea counter ----------------
for i, (x, y0, d) in enumerate([(-4.5, -70, 1), (-2.5, -55, 1), (3.0, -48, -1), (5.0, -66, -1), (0.5, -60, 1), (-6.2, -52, -1), (6.6, -45, 1), (-5.6, -62, 1), (4.2, -58, -1)]):
    w_ = walker_y(f'st{i}', 500 + i, x, y0, random.Random(i).uniform(0.85, 1.05), -80.0, -36.0, d=d)
    if i % 3 == 0: carrier(f'st{i}', random.Random(i + 11))
    elif i % 3 == 1: phone(f'st{i}')
for i, (y, x0, d) in enumerate([(-38.5, -9, 1), (-41.5, 6, -1), (-44.2, 0, 1)]):
    x_walker(80 + i, y, x0, d, 0.95, -10.5, 10.5, kid=(i == 2))
cust = person('cust', hx('8fb2d8'), hx('34374a'), walk=False, rr=random.Random(611), hair='long', bag='strap', phase=0.3)
cust.location = (HX_ + 1.05, HY_ - 0.75, 0); cust.rotation_euler = (0, 0, math.pi / 2 - 0.15)
payphone('cust', 1.15, 0.08, side=-1)
keep = person('keeper', hx('f0e6d0'), hx('2c2c30'), walk=False, rr=random.Random(612), hair='bun', bag='', phase=1.1)
keep.location = (HX_ - 0.95, HY_ - 0.2, 0); keep.rotation_euler = (0, 0, -math.pi / 2)
sh = bpy.data.objects['keeper_sh-1']; el = bpy.data.objects['keeper_el-1']
for o_ in (sh, el): o_.animation_data_clear()
drv(sh, 'rotation_euler', 0, '0.8+0.25*sin(frame*0.12+2.4)'); el.rotation_euler = (0.6, 0, 0)
prim('cyl', 'keepcup', (0, 0.05, -0.3), (0.06, 0.06, 0.12), toon('cup', hx('d9b48a')), parent=el, seg=8)
fr = person('friend', hx('d65a4a'), hx('4b4038'), walk=False, rr=random.Random(613), hair='cap', bag='back', phase=2.2)
fr.location = (HX_ + 2.0, HY_ + 2.6, 0); fr.rotation_euler = (0, 0, math.pi / 2 + 0.5)
sh = bpy.data.objects['friend_sh1']; el = bpy.data.objects['friend_el1']
for o_ in (sh, el): o_.animation_data_clear()
sh.rotation_euler = (0.55, 0, 0.1); el.rotation_euler = (1.2, 0, 0)
prim('box', 'friend_card', (0, 0.03, -0.29), (0.045, 0.006, 0.03), toon('octo', hx('e3a83a'), mottle=0.0), parent=el)

# ---------------- cameras (15 fps plate, 467 frames) ----------------
xc = lambda f: -44 + 1.04 * f
C1 = cam('S1', [(0, (xc(0), SY - 22, 6.5), (xc(0) + 1, SY + 5, 9.6)), (40, (xc(40), SY - 21, 6.7), (xc(40) + 1, SY + 5, 9.8))], lens=28)          # East Rail over the Shenzhen River
C2 = cam('S2', [(41, (BX - 1.2, -12.5, 1.7), (BX + 0.4, 2.0, 1.9)), (119, (BX - 0.2, -11.4, 1.7), (BX + 0.6, 2.0, 1.9))], lens=22)          # tap Octopus, Admiralty
C3 = cam('S3', [(120, (BX, EY - 10.5, 2.2), (BX, EY + 5, 4.0)), (223, (BX, EY - 8.6, 2.3), (BX, EY + 5, 4.1))], lens=22)                       # the clock at 10:30
C4 = cam('S4', [(224, (BX - 2.8, CY - 8.0, 1.7), (BX - 4.6, CY + 2.0, 2.2)), (294, (BX - 3.2, CY - 7.0, 1.7), (BX - 4.6, CY + 2.0, 2.2))], lens=22)  # residents: permit
C5 = cam('S4b', [(295, (BX + 2.8, CY - 8.0, 1.7), (BX + 4.4, CY + 2.0, 2.2)), (359, (BX + 3.2, CY - 7.0, 1.7), (BX + 4.4, CY + 2.0, 2.2))], lens=22)  # visitors: passport
C6 = cam('S5', [(360, (0.5, -86.0, 2.0), (-1.0, -40.0, 3.2)), (382, (0.5, -83.0, 2.0), (-1.2, -40.0, 3.2))], lens=22)                           # the shop street
C7 = cam('S5b', [(383, (HX_ + 3.6, HY_ - 2.9, 1.8), (HX_ - 0.1, HY_ + 0.5, 1.45)), (466, (HX_ + 3.2, HY_ - 2.5, 1.75), (HX_ - 0.1, HY_ + 0.5, 1.45))], lens=24)  # paying by phone
for c in (C1,): c.data.clip_end = 1600
for f, c in ((0, C1), (41, C2), (120, C3), (224, C4), (295, C5), (360, C6), (383, C7)):
    mk = sc.timeline_markers.new(c.name, frame=f); mk.camera = c
sc.camera = C1

# ---------------- 15 fps plate: person gait drivers were written for frame/30 ----------------
nd = 0
for ob in bpy.data.objects:
    ad = ob.animation_data
    if not ad: continue
    for fc in ad.drivers:
        e = fc.driver.expression
        if 'frame/30' in e: fc.driver.expression = e.replace('frame/30', 'frame/15'); nd += 1
print('DRIVERS', nd)
sc.frame_end = 466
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
    if ob.type in ('MESH', 'FONT', 'CURVE'):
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

sc.frame_end = 466
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

