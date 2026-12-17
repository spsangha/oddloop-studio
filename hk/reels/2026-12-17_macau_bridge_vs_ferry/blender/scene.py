# HK to Macau: bridge bus over the HZMB vs the ferry, arrival at the Ruins of St Paul's - sketch-motion ink look (Temple Street v6 method), clear winter afternoon. HK Unlocked, Blender 4.2
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1217)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = 289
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

# =============== SET A: HZMB viaduct over the open sea (far south of the other sets) ===============
SY = -3000.0
SA, _b = setgroup('SETA', (0, SY, 0))
prim('plane', 'seaA', (0, 0, 0), (1400, 1400, 1), SEA)
# ripples: thin pale strokes drifting
rs = random.Random(5)
for i in range(160):
    x, y = rs.uniform(-250, 250), rs.uniform(-320, 60)
    rp = prim('box', f'rip{i}', (x, y, 0.03), (rs.uniform(1.5, 5), 0.06, 0.01), toon('ripple', hx('a9cbd8'), mottle=0.0), coll=NOINK)
    drv(rp, 'location', 0, f'{x:.1f}+2*sin(frame*0.05+{i})')
RIPL = toon('ripple2', hx('c4dde5'), mottle=0.0)
for i in range(460):
    if i < 260: x, y = rs.uniform(-85, 35), rs.uniform(-46, -18)
    else: x, y = rs.uniform(-150, 110), rs.uniform(-250, -150)
    rp = prim('box', f'ripn{i}', (x, y, 0.04), (rs.uniform(0.5, 1.8), rs.uniform(0.06, 0.12), 0.01), RIPL, coll=NOINK, rot=(0, 0, rs.uniform(-0.25, 0.25)))
    drv(rp, 'location', 0, f'{x:.1f}+1.2*sin(frame*0.06+{i})')
DZ = 12.0
boxes_obj('deck', [(0, 0, DZ - 1.2, 1400, 34, 2.4, 0), (0, 0, DZ + 0.02, 1400, 31, 0.04, 1)], [CONC, ROADM])
bars = [(0, sd * 16.4, DZ + 0.6, 1400, 0.35, 1.2, 0) for sd in (-1, 1)] + [(0, 0, DZ + 0.45, 1400, 0.6, 0.9, 0)]
boxes_obj('barriers', bars, [toon('barw', hx('ecebe6'))])
lanes = []
for sd in (-1, 1):
    for ly in (8.25, 11.95):
        for x in range(-700, 700, 12): lanes.append((x, sd * ly, DZ + 0.05, 5, 0.15, 0.02, 0))
boxes_obj('lanes', lanes, [toon('lanew', hx('f2f0ea'), mottle=0.0)])
piers = []
for x in range(-690, 700, 70):
    if abs(x) < 30: continue
    for sd in (-1, 1): piers.append((x, sd * 7, (DZ - 2.4) / 2, 3.2, 4.0, DZ - 2.4, 0))
    piers.append((x, 0, DZ - 2.9, 4, 22, 1.0, 1))
boxes_obj('piers', piers, [CONCD, CONC])
for x in range(-690, 700, 35):
    prim('cyl', f'lamp{x}', (x, 0, DZ + 5), (0.12, 0.12, 5), STEELW, seg=6)
    prim('box', f'lampa{x}', (x, 0, DZ + 10), (0.12, 2.2, 0.1), STEELW)
# the 'Chinese knot' style pylon in the median (generic), cables fanning to the deck
for sd in (-1, 1):
    rod(f'pyl{sd}', (sd * 3.0, 0, DZ - 2), (sd * 1.2, 0, 125), 1.3, toon('pylw', hx('eeece6')), seg=8)
pk = prim('cyl', 'knot', (0, 0, 104), (7, 7, 1.0), toon('pylw', hx('eeece6')), rot=(math.pi / 2, 0, 0), seg=16)
prim('cyl', 'knoth', (0, -0.1, 104), (4.6, 4.6, 1.3), SKYO, rot=(math.pi / 2, 0, 0), seg=16, coll=NOINK)
prim('box', 'knotx', (0, 0, 104), (6.8, 1.2, 0.8), toon('pylw', hx('eeece6')), rot=(0, math.radians(45), 0))
prim('box', 'knotx2', (0, 0, 104), (6.8, 1.2, 0.8), toon('pylw', hx('eeece6')), rot=(0, math.radians(-45), 0))
CAB = toon('cable', hx('f6f4ef'), mottle=0.0)
for sd in (-1, 1):
    for i in range(10):
        rod(f'cab{sd}_{i}', (0, 0, 118 - i * 2.2), (sd * (28 + i * 14), 0, DZ + 0.9), 0.09, CAB)
# far coast: Lantau hills behind, a low island to the side
prim('sph', 'lantau', (-150, 900, -60), (700, 80, 190), HILLF, seg=24)
prim('sph', 'isle', (420, 520, -30), (180, 60, 70), HILL, seg=18)
prim('sph', 'isle2', (-420, -700, -40), (220, 60, 85), HILLF, seg=18)
# traffic: the hero golden bus + more buses and cars both ways
BUS = golden_bus('bus1')
BUS.location = (0, -10.1, DZ)
drv(BUS, 'location', 0, '-62+1.30*frame')
bus2 = golden_bus('bus2', pax=False); bus2.location = (0, 10.1, DZ); bus2.rotation_euler = (0, 0, math.pi)
drv(bus2, 'location', 0, '160-1.35*frame')
bus3 = golden_bus('bus3', pax=False); bus3.location = (0, -6.4, DZ); drv(bus3, 'location', 0, '-150+1.45*frame')
for i, (y, x0, v, c) in enumerate([(-13.8, -20, 1.6, hx('e8e4da')), (-6.4, 30, 1.5, hx('3f5f8f')), (6.4, 120, -1.55, hx('b9473f')),
                                   (13.8, 60, -1.7, hx('5d5d66')), (-13.8, -110, 1.62, hx('d9a441')), (10.1, 40, -1.5, hx('e2d6b8'))]):
    c_ = car(f'carA{i}', c, (0, y, DZ)); c_.rotation_euler = (0, 0, 0 if v > 0 else math.pi)
    drv(c_, 'location', 0, f'{x0}+{v}*frame')
# the ferry (generic white fast ferry, blue stripe, no logo) with a white wake, well south of the bridge
FER = empty('ferry')
FER.location = (0, -160, 0)
drv(FER, 'location', 0, '-100+1.05*frame'); drv(FER, 'location', 2, '0.15*sin(frame*0.4)'); drv(FER, 'rotation_euler', 0, '0.01*sin(frame*0.33)')
for sd in (-1, 1):
    prim('box', f'fhull{sd}', (0, sd * 3.6, 1.2), (19, 1.5, 1.4), WHITE, parent=FER)
    prim('cone', f'fbow{sd}', (19.8, sd * 3.6, 1.3), (1.5, 1.35, 2.2), WHITE, rot=(0, math.pi / 2, 0), parent=FER, seg=8)
prim('box', 'fdeck', (0, 0, 3.0), (19.5, 5.4, 0.6), WHITE, parent=FER)
prim('box', 'fstripe', (0, 0, 2.55), (19.6, 5.45, 0.22), BLUE if 'BLUE' in dir() else toon('blue', hx('3f6fa8')), parent=FER)
prim('box', 'fcab', (-1.5, 0, 4.6), (15, 4.8, 1.2), WHITE, parent=FER)
prim('box', 'fcabw', (-1.5, 0, 4.7), (14.6, 4.85, 0.5), toon('fwin', hx('3d4f66')), parent=FER)['same_idx'] = 'fcab'
prim('box', 'frake', (13.6, 0, 4.4), (0.15, 4.7, 1.6), WHITE, rot=(0, math.radians(-50), 0), parent=FER)
for sd in (-1, 1): prim('box', f'fwl{sd}', (0, sd * 3.6, 0.15), (19.2, 1.52, 0.18), toon('antif', hx('a8352d')), parent=FER)
text('fname', '澳門 MACAO', (0, -5.47, 2.0), 0.9, toon('fnamec', hx('2c3e66'), mottle=0.0)).parent = FER
prim('box', 'fbridge', (7.5, 0, 6.3), (4.5, 3.6, 0.7), WHITE, parent=FER)
prim('box', 'fbridgew', (11.9, 0, 6.35), (0.1, 3.4, 0.35), GLASS, parent=FER)
prim('cyl', 'fmast', (6.5, 0, 8.2), (0.12, 0.12, 1.4), STEELW, parent=FER, seg=6)
for i in range(18):
    t = i / 17
    for sd in (-1, 1):
        wk = prim('plane', f'wake{i}{sd}', (0, 0, 0.05), (3.4 + t * 4.5, 1.6 + t * 3.4, 1), WAKE, coll=NOINK); wk.data.uv_layers.new()
        wk.color = (1, 1, 1, 1 - t * 0.7)
        drv(wk, 'location', 0, f'-100+1.05*frame-21-{i * 6.5:.1f}')
        wk.location.y = -160 + sd * (3.6 + t * 9.0)
    sp = prim('plane', f'wakec{i}', (0, -160, 0.06), (3.0 + t * 3.0, 1.6 + t * 2.0, 1), WAKE, coll=NOINK); sp.data.uv_layers.new(); sp.color = (1, 1, 1, 0.9 - t * 0.8)
    drv(sp, 'location', 0, f'-100+1.05*frame-22-{i * 6.5:.1f}')
for i in range(10):
    bw = prim('plane', f'bowwave{i}', (0, -160 + (i - 4.5) * 1.4, 0.07), (1.4, 0.5, 1), WAKE, coll=NOINK); bw.data.uv_layers.new(); bw.color = (1, 1, 1, 0.8)
    drv(bw, 'location', 0, f'-100+1.05*frame+19+{abs(i - 4.5) * -1.3:.1f}')
setclose(SA, _b)

# =============== SET B: HZMB Hong Kong Port, shuttle-bus gates and the boarding bay ===============
BX = 3000.0
SB, _b = setgroup('SETB', (BX, 0, 0))
prim('plane', 'floorB', (0, 0, 0), (30, 30, 1), FLOOR, coll=GROUND)
boxes_obj('roofB', [(0, 0, 7.5, 60, 60, 0.4, 0)] + [(x, 0, 7.15, 0.5, 60, 0.3, 1) for x in range(-28, 29, 4)], [toon('ceil', hx('f3f0e8')), toon('ceilr', hx('d9d3c6'))])
for x in (-12, 12):
    for y in (-10, 6, 18): prim('cyl', f'colB{x}{y}', (x, y, 3.75), (0.45, 0.45, 3.75), toon('colw', hx('ebe6dc')), seg=12)
for i in range(14):
    prim('box', f'ceilL{i}', (-13 + i * 2, 2, 7.25), (0.5, 0.3, 0.03), glow('lampw', hx('fff3d6'), 1.0), coll=NOINK)
# gates: 6 lanes along x at y=0
GATES = [-5.0, -3.0, -1.0, 1.0, 3.0, 5.0]
for i, gx_ in enumerate(GATES + [7.0]):
    x = gx_ - 1.0
    prim('box', f'gcab{i}', (x, 0, 0.5), (0.2, 0.9, 0.5), toon('gatec', hx('d7dbe0')))
    prim('box', f'gtop{i}', (x, 0, 1.02), (0.22, 0.92, 0.03), DARK)
    if i < 6:
        prim('box', f'grd{i}', (x + 0.22, -0.55, 1.08), (0.12, 0.1, 0.05), INKT)
        gl = prim('box', f'grdl{i}', (x + 0.22, -0.66, 1.08), (0.1, 0.01, 0.03), GREENL, coll=NOINK)
for i, gx_ in enumerate(GATES):
    for sd in (-1, 1):
        fl = prim('box', f'flap{i}{sd}', (gx_ - 1.0 + (0.2 if sd < 0 else 1.8), 0, 0.75), (0.3, 0.02, 0.22), toon('flap', hx('b8d4e6')))
        drv(fl, 'rotation_euler', 2, f'{sd}*1.4*max(0,sin(frame*0.11+{i * 1.3}))')
sign('signB1', 'Shuttle Bus to Macao', '穿梭巴士 往澳門', (0, 0.4, 4.4), 7.0, 1.3)
sign('signB2', 'Octopus · WeChat Pay · Alipay', '八達通 · 微信 · 支付寶 拍卡入閘', (-8.5, 0.4, 3.2), 5.4, 1.0, col=toon('green', hx('2f6f52')))
sign('signB3', 'Open 24 hours', '24小時服務', (8.5, 0.4, 3.2), 3.6, 1.0, col=toon('green', hx('2f6f52')))
# boarding bay behind the gates: kerb + two golden buses, door open
boxes_obj('kerb', [(0, 9.0, 0.08, 40, 0.4, 0.16, 0)], [toon('kerb', hx('e8d14a'))])
prim('plane', 'bayroad', (0, 16, 0.01), (30, 7, 1), ROADM)
bb1 = golden_bus('busB1', door_open=True); bb1.location = (2.5, 11.0, 0.0)
bb2 = golden_bus('busB2', pax=False); bb2.location = (-12.0, 11.0, 0.0)
# back wall behind the bay with big windows onto the sea
boxes_obj('wallB', [(0, 24, 3.6, 40, 0.3, 7.2, 0)], [toon('wallb', hx('d8dde3'))])
for i in range(8): prim('box', f'winB{i}', (-14 + i * 4, 23.8, 3.6), (1.7, 0.02, 2.8), SKYO, coll=NOINK)
boxes_obj('wallBf', [(0, -22, 3.6, 40, 0.3, 7.2, 0)], [toon('wallb', hx('d8dde3'))])
setclose(SB, _b)

# =============== SET C: Macao Port arrival hall, e-channels and counters ===============
CY = 300.0
SC_, _b = setgroup('SETC', (BX, CY, 0))
prim('plane', 'floorC', (0, 0, 0), (30, 30, 1), ground_mat('floorc', hx('dcd6ca'), slab=(0.8, 0.8), mortar=0.88), coll=GROUND)
boxes_obj('roofC', [(0, 0, 6.0, 60, 60, 0.3, 0)] + [(x, 0, 5.72, 0.35, 60, 0.25, 1) for x in range(-27, 28, 3)] + [(0, y, 5.76, 60, 0.25, 0.2, 1) for y in range(-12, 10, 4)],
          [toon('ceilc', hx('f1eee6')), toon('ceilr', hx('d9d3c6'))])
for i in range(12):
    for j in range(4): prim('box', f'ceilLc{i}_{j}', (-11 + i * 2, -9 + j * 5, 5.82), (0.35, 0.35, 0.03), glow('lampw', hx('fff3d6'), 1.0), coll=NOINK)
for i, x in enumerate((-6.0, -3.6, -1.2, 1.2, 3.6, 6.0)):
    # each lane: two glass gates and a kiosk between
    prim('box', f'ech{i}', (x - 0.9, 0, 1.0), (0.15, 1.4, 1.0), toon('echc', hx('cfd6dc')))
    prim('box', f'echg{i}', (x, -1.2, 0.9), (0.75, 0.03, 0.9), GLASS)
    prim('box', f'echg2{i}', (x, 1.2, 0.9), (0.75, 0.03, 0.9), GLASS)
    drv(bpy.data.objects[f'echg{i}'], 'location', 0, f'{x}+1.5*max(0,sin(frame*0.1+{i * 1.7}))')
    drv(bpy.data.objects[f'echg2{i}'], 'location', 0, f'{x}+1.5*max(0,sin(frame*0.1+{i * 1.7}+1.6))')
    prim('box', f'echr{i}', (x - 0.75, -0.9, 1.15), (0.06, 0.14, 0.1), INKT)
    prim('box', f'echrl{i}', (x - 0.68, -0.9, 1.15), (0.01, 0.1, 0.05), GREENL, coll=NOINK)
prim('box', 'echend', (6.9, 0, 1.0), (0.15, 1.4, 1.0), toon('echc', hx('cfd6dc')))
sign('signC1', 'Macao Arrival', '澳門 入境', (0, 2.2, 4.4), 6.0, 1.2, col=toon('macgreen', hx('1f6f5c')))
sign('signC2', 'HK permanent residents: HKID', '香港永久性居民 身份證', (-4.8, 1.6, 2.9), 4.6, 0.85, col=toon('macgreen', hx('1f6f5c')))
sign('signC3', 'Visitors: passport', '旅客 護照', (4.8, 1.6, 2.9), 3.8, 0.85, col=toon('macgreen', hx('1f6f5c')))
boxes_obj('wallCb', [(0, 9, 3.0, 40, 0.3, 6.0, 0)], [toon('wallc', hx('e4ddcd'))])
boxes_obj('wallCf', [(0, -14, 3.0, 40, 0.3, 6.0, 0)], [toon('wallc', hx('e4ddcd'))])
setclose(SC_, _b)

# =============== SET D: Ruins of St Paul's, the stairs and Rua de S. Paulo below (at the origin) ===============
# calçada: wavy black-and-white Portuguese paving at the foot of the stairs
def calcada(name):
    mt = bpy.data.materials.new(name); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear()
    g = n.nodes.new('ShaderNodeNewGeometry'); wv = n.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
    wv.inputs['Scale'].default_value = 0.6; wv.inputs['Distortion'].default_value = 3.0; wv.inputs['Detail'].default_value = 1.0
    wv.inputs['Detail Scale'].default_value = 0.6
    rp = n.nodes.new('ShaderNodeValToRGB'); r = rp.color_ramp; r.interpolation = 'CONSTANT'
    r.elements[0].position = 0.0; r.elements[0].color = (0.93, 0.91, 0.86, 1); r.elements[1].position = 0.9; r.elements[1].color = (0.25, 0.24, 0.26, 1)
    br = n.nodes.new('ShaderNodeTexVoronoi'); br.inputs['Scale'].default_value = 9.0
    mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.08
    em = n.nodes.new('ShaderNodeEmission'); o = n.nodes.new('ShaderNodeOutputMaterial')
    n.links.new(g.outputs['Position'], wv.inputs['Vector']); n.links.new(wv.outputs['Fac'], rp.inputs['Fac'])
    n.links.new(g.outputs['Position'], br.inputs['Vector'])
    n.links.new(rp.outputs['Color'], mx.inputs['A']); n.links.new(br.outputs['Distance'], mx.inputs['B'])
    n.links.new(mx.outputs['Result'], em.inputs['Color']); n.links.new(em.outputs[0], o.inputs['Surface']); return mt
prim('plane', 'calcada', (0, -60, 0), (14, 24, 1), calcada('calcada'), coll=GROUND)
prim('plane', 'paveD', (0, -60, -0.02), (60, 60, 1), PAVE, coll=GROUND)
# stairs: three flights with landings, 36 m from the plaza up to the facade
ST = []
def stair_z(y):
    """height of the stair surface at y (facade base at y=0, z=9; plaza at y=-36, z=0)"""
    if y >= -3: return 9.0
    if y <= -36: return 0.0
    # flights: -36..-26 (0->3.2), landing -26..-23, -23..-14 (3.2->6.2), landing -14..-11, -11..-3 (6.2->9)
    for a, b, z0, z1 in ((-36, -26, 0, 3.2), (-26, -23, 3.2, 3.2), (-23, -14, 3.2, 6.2), (-14, -11, 6.2, 6.2), (-11, -3, 6.2, 9.0)):
        if a <= y <= b: return z0 + (z1 - z0) * (y - a) / (b - a)
    return 0.0
for a, b, z0, z1 in ((-36, -26, 0, 3.2), (-23, -14, 3.2, 6.2), (-11, -3, 6.2, 9.0)):
    n = int(round((z1 - z0) / 0.16)); dy = (b - a) / n
    for k_ in range(n):
        zt = z0 + (k_ + 1) * (z1 - z0) / n; wst = 22 + (b - a) * 0.0 - (0 if a < -30 else 2) * 0
        ST.append((0, a + (k_ + 0.5) * dy, zt / 2, 22.0 - 0.06 * (a + 36), dy + 0.02, zt, 0))
for a, b, z in ((-26, -23, 3.2), (-14, -11, 6.2), (-3, 2.5, 9.0)):
    ST.append((0, (a + b) / 2, z / 2, 22.0, b - a, z, 1))
boxes_obj('stairs', ST, [toon('step', hx('cdbfa8'), mottle=0.06), toon('landing', hx('c4b59c'), mottle=0.06)])
# terraces either side of the stairs, stepping up with the flights, trees on top
for sd in (-1, 1):
    for j, (y0, y1, h) in enumerate(((-38, -24, 2.0), (-24, -12, 5.0), (-12, 2, 8.0))):
        boxes_obj(f'terr{sd}{j}', [(sd * 18.6, (y0 + y1) / 2, h / 2, 13.2, y1 - y0, h, 0)], [toon('terr', hx('b9a88e'))])
        for k_, y in enumerate((y0 + 3.5, y1 - 3.5)):
            prim('cyl', f'trk{sd}{j}{k_}', (sd * 15.5, y, h + 1.6), (0.18, 0.18, 1.6), BROWN, seg=6)
            prim('ico', f'tree{sd}{j}{k_}', (sd * 15.5, y, h + 4.2), (2.4, 2.4, 2.0), toon('tree', hx('5f8f5a'), mottle=0.12))
# the facade: granite, five tiers tapering to a triangular pediment; the openings show sky (only the facade survives)
FZ = 9.0; FY = 0.6
def facade_tier(z0, h, w, nm, cols, openings):
    bx = [(0, FY, z0 + h / 2, w, 1.2, h, 0)]
    boxes_obj(nm, bx, [GRAN])
    for x in cols:   # engaged columns
        prim('cyl', f'{nm}_c{x:.1f}', (x, FY - 0.6, z0 + h / 2), (0.32, 0.32, h / 2 - 0.15), GRAND if False else GRAN, seg=10)
    boxes_obj(nm + '_cor', [(0, FY - 0.15, z0 + h - 0.15, w + 0.8, 1.6, 0.3, 0)], [GRAN])
    for (x, wo, ho, zb, kind) in openings:
        o_ = prim('box', f'{nm}_o{x:.1f}', (x, FY - 0.62, z0 + zb + ho / 2), (wo / 2, 0.01, ho / 2), SKYO if kind == 'sky' else toon('niche', hx('6f6250'), mottle=0.03), coll=NOINK)
        if kind == 'sky':
            ar = prim('cyl', f'{nm}_a{x:.1f}', (x, FY - 0.62, z0 + zb + ho), (wo / 2, 0.01, wo / 2), SKYO, rot=(math.pi / 2, 0, 0), seg=14, coll=NOINK)
        if kind == 'statue':
            prim('cyl', f'{nm}_s{x:.1f}', (x, FY - 0.75, z0 + zb + 0.55), (0.16, 0.12, 0.55), GRAND, seg=8)
            prim('sph', f'{nm}_sh{x:.1f}', (x, FY - 0.75, z0 + zb + 1.2), (0.12, 0.12, 0.14), GRAND, seg=8)
facade_tier(FZ, 7.0, 23.0, 'f1', [-10.4, -6.2, -2.4, 2.4, 6.2, 10.4], [(0, 2.6, 4.0, 0.3, 'sky'), (-4.3, 1.7, 3.4, 0.3, 'sky'), (4.3, 1.7, 3.4, 0.3, 'sky'),
                                                                     (-8.3, 1.0, 2.0, 1.5, 'statue'), (8.3, 1.0, 2.0, 1.5, 'statue')])
facade_tier(FZ + 7.0, 6.0, 23.0, 'f2', [-10.4, -6.2, -2.4, 2.4, 6.2, 10.4], [(0, 1.8, 2.8, 1.2, 'sky'), (-4.3, 1.4, 2.4, 1.2, 'sky'), (4.3, 1.4, 2.4, 1.2, 'sky'),
                                                                           (-8.3, 1.0, 1.8, 1.4, 'statue'), (8.3, 1.0, 1.8, 1.4, 'statue')])
facade_tier(FZ + 13.0, 5.4, 20.0, 'f3', [-9.0, -5.4, -1.9, 1.9, 5.4, 9.0], [(0, 1.4, 2.0, 1.2, 'statue'), (-3.6, 1.0, 1.8, 1.2, 'statue'), (3.6, 1.0, 1.8, 1.2, 'statue'),
                                                                           (-7.2, 1.0, 1.8, 1.2, 'statue'), (7.2, 1.0, 1.8, 1.2, 'statue')])
facade_tier(FZ + 18.4, 4.2, 12.0, 'f4', [-5.2, -1.8, 1.8, 5.2], [(0, 1.0, 1.8, 1.0, 'statue'), (-3.5, 0.9, 1.6, 1.0, 'statue'), (3.5, 0.9, 1.6, 1.0, 'statue')])
# scroll volutes beside tiers 3 and 4
for sd in (-1, 1):
    prim('cyl', f'vol{sd}', (sd * 7.4, FY, FZ + 19.4), (1.0, 1.0, 0.55), GRAN, rot=(math.pi / 2, 0, 0), seg=14)
    prim('cone', f'obel{sd}', (sd * 10.3, FY, FZ + 19.4), (0.45, 0.45, 1.2), GRAN, seg=4)
# pediment triangle with a cross on top
me = bpy.data.meshes.new('ped'); bm = bmesh.new()
vv = [bm.verts.new(c_) for c_ in ((-4.6, 0, 0), (4.6, 0, 0), (0, 0, 3.4))]; bm.faces.new(vv); bm.to_mesh(me); bm.free()
ped = bpy.data.objects.new('ped', me); ped.location = (0, FY, FZ + 22.6); me.materials.append(GRAN); INK.objects.link(ped)
ped.modifiers.new('s', 'SOLIDIFY').thickness = 1.2
prim('box', 'crossv', (0, FY, FZ + 27.0), (0.12, 0.12, 1.0), GRAND); prim('box', 'crossh', (0, FY, FZ + 27.3), (0.5, 0.12, 0.12), GRAND)
# behind the facade: the hill, a few trees, and the old fortress wall (generic)
prim('ico', 'treeb1', (-16, 10, 14), (5, 5, 4), toon('tree', hx('5f8f5a'), mottle=0.12)); prim('ico', 'treeb2', (17, 8, 15), (5, 5, 4), toon('tree', hx('5f8f5a'), mottle=0.12))
prim('sph', 'monte', (8, 120, -10), (70, 40, 38), HILL, seg=16)
boxes_obj('fort', [(10, 70, 26, 40, 4, 6, 0)], [toon('fortw', hx('b9a88e'))])
# Rua de S. Paulo: pastel shophouses with green shutters, arcades, shop counters, warm bulb strings across
SHOPC = [hx('f1d27a'), hx('eab6a6'), hx('f4f1ea'), hx('a9cbb7'), hx('f2c39a'), hx('d9c3e0')]
for sd in (-1, 1):
    for i in range(6):
        y = -40 - i * 7.2; c_ = SHOPC[(i * 2 + (sd > 0)) % 6]
        x = sd * 13.2
        boxes_obj(f'shop{sd}_{i}', [(x, y, 6.0, 4.0, 7.0, 12.0, 0), (x - sd * 2.05, y, 3.3, 0.2, 7.2, 0.4, 1), (x - sd * 2.1, y, 12.1, 0.3, 7.2, 0.3, 1)],
                  [toon(f'shopc{(i * 2 + (sd > 0)) % 6}', c_), WHITE])
        for fl in (5.0, 8.4):
            for k_ in (-2.2, 0, 2.2):
                prim('box', f'shut{sd}{i}{fl}{k_}', (x - sd * 2.02, y + k_, fl + 0.9), (0.02, 0.6, 0.9), toon('shutter', hx('3f7a5c')), coll=INK)['same_idx'] = f'shop{sd}_{i}'
        prim('box', f'awn{sd}{i}', (x - sd * 2.5, y, 3.05), (0.5, 3.0, 0.05), [RED, toon('awng', hx('3f7a5c')), toon('awny', hx('e3b04b'))][i % 3], rot=(0, -sd * 0.3, 0))
        prim('box', f'sopen{sd}{i}', (x - sd * 2.01, y, 1.4), (0.01, 2.8, 1.4), toon('shopin', hx('7a5a44')), coll=NOINK)
        sign(f'ssign{sd}{i}', ['Almond cookies', 'Pork jerky', 'Egg tarts', 'Serradura', 'Almond cookies', 'Souvenirs'][i], ['杏仁餅', '豬肉乾', '葡撻', '木糠布甸', '杏仁餅', '手信'][i],
             (x - sd * 2.15, y, 4.3), 3.0, 0.9, col=[REDT, toon('green', hx('2f6f52')), NAVY][i % 3], rot=(math.radians(90), 0, -sd * math.pi / 2))
for i in range(5):
    bulb_string(f'bsD{i}', (-11.0, -42 - i * 7.2, 6.2), (11.0, -45 - i * 7.2, 6.2), 16, sag=0.7)
# the hero snack shop counter (left side, first shop) where a visitor pays in HK dollars
HX_, HY_ = -9.9, -47.2
boxes_obj('counter', [(HX_, HY_, 0.5, 1.0, 3.6, 1.0, 0), (HX_, HY_, 1.03, 1.1, 3.7, 0.06, 1)], [toon('ctr', hx('8a5a3c')), toon('ctrt', hx('e9dcc0'))])
for j in range(8):
    tr = prim('box', f'tray{j}', (HX_ - 0.15, HY_ - 1.5 + j * 0.42, 1.1), (0.3, 0.18, 0.03), STEELW)
    for k_ in range(3):
        prim('cyl', f'ck{j}{k_}', (HX_ - 0.3 + k_ * 0.15, HY_ - 1.5 + j * 0.42, 1.15), (0.06, 0.06, 0.025), toon('cookie', hx('d9a86a')), seg=8)
sign('priceD', 'HK$ accepted · change in MOP', '收港幣 · 找續或用澳門元', (HX_ - 1.15, HY_ + 0.3, 2.25), 2.8, 0.8, col=BOARDW, txt=INKT,
     rot=(math.radians(90), 0, math.pi / 2))

# ---------------- props in hands ----------------
def hold(nm, kind):
    """forearm raised holding a card / passport / bank note"""
    sh = bpy.data.objects[f'{nm}_sh1']; el = bpy.data.objects[f'{nm}_el1']
    for o_ in (sh, el): o_.animation_data_clear()
    sh.rotation_euler = (0.55, 0, 0.1); el.rotation_euler = (1.2, 0, 0)
    if kind == 'card': prim('box', f'{nm}_card', (0, 0.03, -0.29), (0.045, 0.006, 0.03), toon('cardc', hx('f2ead8'), mottle=0.0), parent=el)
    elif kind == 'octo': prim('box', f'{nm}_card', (0, 0.03, -0.29), (0.045, 0.006, 0.03), toon('octo', hx('e3a83a'), mottle=0.0), parent=el)
    elif kind == 'pass': prim('box', f'{nm}_card', (0, 0.03, -0.29), (0.045, 0.012, 0.063), toon('passp', hx('7a2a34'), mottle=0.0), parent=el)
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

# ---------------- SET B crowd: passengers tapping through the gates to the bus ----------------
k = 0
for li, gx_ in enumerate(GATES):
    for j in range(3):
        rr = random.Random(40 + k)
        walker_y(f'pb{k}', k, BX + gx_ + rr.uniform(-0.1, 0.1), -10 + j * 6.0 + rr.uniform(0, 3), rr.uniform(0.95, 1.1), -10.5, 8.0,
                 kind=('octo' if (k % 3) else 'card'), kid=(k % 7 == 5)); k += 1
for j, (x, y) in enumerate([(BX - 9.5, 6.5), (BX + 9.5, 7.0), (BX - 7.5, 5.8)]):
    rr = random.Random(90 + j); q = person(f'pbw{j}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, phase=j)
    q.location = (x, y, 0); drv(q, 'rotation_euler', 2, f'0.1*sin(frame*0.05+{j})')
for i, (y, x0, d) in enumerate([(-6.5, -10, 1), (-8.0, 8, -1), (-4.0, 2, 1), (5.2, -12, 1), (6.0, 4, 1)]):
    xw = x_walker(40 + i, y, BX + x0, d, 1.0, BX - 15.0, BX + 15.0)
    if i % 2 == 0: carrier(f'xw{40 + i}', random.Random(i))
# staff in a green vest by the gates
stf = person('staffB', hx('2f8f5a'), hx('2c2c30'), walk=False, rr=random.Random(77), hair='short', bag='')
stf.location = (BX + 7.4, -1.6, 0); stf.rotation_euler = (0, 0, 2.6)

# ---------------- SET C crowd: residents with HKID on the left, visitors with passports on the right ----------------
for li, x in enumerate((-6.0, -3.6, -1.2, 1.2, 3.6, 6.0)):
    for j in range(2):
        rr = random.Random(150 + li * 5 + j)
        walker_y(f'pc{li}{j}', 150 + li * 5 + j, BX + x - 0.15, CY - 12 + j * 9 + rr.uniform(0, 3), rr.uniform(0.95, 1.08), CY - 13.0, CY + 7.0,
                 kind=('card' if x < 0 else 'pass'))
for i, (y, x0, d) in enumerate([(CY - 5.0, -6, 1), (CY - 7.0, 9, -1), (CY + 4.5, -2, 1), (CY + 5.5, 8, -1)]):
    xw = x_walker(60 + i, y, BX + x0, d, 1.0, BX - 15.0, BX + 15.0)
    if i % 2 == 1: carrier(f'xw{60 + i}', random.Random(i + 3))
for j, x in enumerate((-8.4, 8.4)):
    o_ = person(f'officer{j}', hx('2c3e66'), hx('2c2c30'), walk=False, rr=random.Random(300 + j), hair='short', bag='')
    o_.location = (BX + x, CY - 1.8, 0); o_.rotation_euler = (0, 0, math.pi + (0.4 if j else -0.4))

# ---------------- SET D crowd: climbing the stairs, crossing the calçada, strolling the snack street ----------------
STZ = '(3.2*min(1,max(0,(Y+36)/10))+3.0*min(1,max(0,(Y+23)/9))+2.8*min(1,max(0,(Y+11)/8)))'
k = 0
for x in (-7.5, -4.2, -1.0, 2.2, 5.4, 8.0):
    for j in range(2):
        rr = random.Random(400 + k)
        d = 1 if (k % 3) else -1
        walker_y(f'sd{k}', 400 + k, x + rr.uniform(-0.4, 0.4), -36 + j * 15 + rr.uniform(0, 6), rr.uniform(0.55, 0.75), -37.0, -3.5, z_expr=STZ, d=d,
                 kind=('card' if k % 5 == 2 else None), kid=(k % 6 == 4)); k += 1
for i, (y, x0, d) in enumerate([(-38.5, -9, 1), (-40.0, 6, -1), (-41.5, 0, 1), (-39.2, -3, -1), (-43.0, 9, -1), (-44.2, -4, 1), (-42.6, 3, -1)]):
    x_walker(80 + i, y, x0, d, 0.95, -10.5, 10.5, kid=(i == 2))
for i, (x, y0, d) in enumerate([(-4.5, -70, 1), (-2.5, -55, 1), (3.0, -48, -1), (5.0, -66, -1), (0.5, -60, 1), (-6.2, -52, -1), (6.6, -45, 1)]):
    w_ = walker_y(f'st{i}', 500 + i, x, y0, random.Random(i).uniform(0.85, 1.05), -80.0, -38.0, d=d)
    if i % 3 == 0: carrier(f'st{i}', random.Random(i + 11))
# hero: visitor paying at the almond-cookie counter with a HK$100 note, the shopkeeper hands back change
cust = person('cust', hx('8fb2d8'), hx('34374a'), walk=False, rr=random.Random(611), hair='long', bag='strap', phase=0.3)
cust.location = (HX_ + 1.05, HY_ - 0.2, 0); cust.rotation_euler = (0, 0, math.pi / 2)
sh = bpy.data.objects['cust_sh1']; el = bpy.data.objects['cust_el1']
for o_ in (sh, el): o_.animation_data_clear()
drv(sh, 'rotation_euler', 0, '0.9+0.25*sin(frame*0.12)'); el.rotation_euler = (0.5, 0, 0)
prim('box', 'cust_note', (0, 0.05, -0.31), (0.075, 0.004, 0.036), toon('note100', hx('c8443a'), mottle=0.0), parent=el)
keep = person('keeper', hx('f0e6d0'), hx('2c2c30'), walk=False, rr=random.Random(612), hair='bun', bag='', phase=1.1)
keep.location = (HX_ - 0.95, HY_ - 0.2, 0); keep.rotation_euler = (0, 0, -math.pi / 2)
sh = bpy.data.objects['keeper_sh-1']; el = bpy.data.objects['keeper_el-1']
for o_ in (sh, el): o_.animation_data_clear()
drv(sh, 'rotation_euler', 0, '0.8+0.25*sin(frame*0.12+2.4)'); el.rotation_euler = (0.6, 0, 0)
for c_ in range(3):
    prim('cyl', f'coin{c_}', (0.02 * c_, 0.05, -0.29), (0.014, 0.014, 0.003), toon('coin', hx('d9c27a'), mottle=0.0), parent=el, rot=(math.pi / 2, 0, 0), seg=10)
fr = person('friend', hx('d65a4a'), hx('4b4038'), walk=False, rr=random.Random(613), hair='cap', bag='back', phase=2.2)
fr.location = (HX_ + 1.7, HY_ - 1.5, 0); fr.rotation_euler = (0, 0, math.pi / 2 + 0.6); phone('friend')

# ---------------- cameras (15 fps plate, 290 frames) ----------------
bx_ = lambda f: -62 + 1.30 * f
C1 = cam('S1', [(0, (bx_(0) + 10, SY - 34, 19.0), (bx_(0) + 2, SY - 9, 15.6)), (58, (bx_(58) - 2, SY - 33, 19.5), (bx_(58) + 1, SY - 9, 15.6))], lens=26)       # bridge bus over the sea
fx_ = lambda f: -100 + 1.05 * f
C2 = cam('S2', [(59, (fx_(59) - 58, SY - 196, 10.0), (fx_(59) - 8, SY - 158, 3.5)), (116, (fx_(116) - 62, SY - 194, 10.5), (fx_(116) - 8, SY - 158, 3.5))], lens=26)  # ferry + wake, bridge behind
C3 = cam('S3', [(117, (BX - 1.2, -12.5, 1.7), (BX + 0.4, 2.0, 1.9)), (176, (BX - 0.2, -11.6, 1.7), (BX + 0.6, 2.0, 1.9))], lens=22)          # tap Octopus at the bus gates
C4 = cam('S4', [(177, (BX + 0.6, CY - 12.0, 1.7), (BX - 0.2, CY + 2.0, 1.9)), (239, (BX - 0.4, CY - 11.2, 1.7), (BX - 0.2, CY + 2.0, 1.9))], lens=22)  # Macao arrival e-channels
C5 = cam('S5', [(240, (1.5, -50.0, 1.75), (0.0, 0.0, 15.0)), (265, (1.0, -48.0, 1.75), (0.0, 0.0, 15.3))], lens=20)                           # Ruins of St Paul's from the street
C6 = cam('S5b', [(266, (HX_ + 2.4, HY_ + 2.6, 1.6), (HX_ - 0.1, HY_ - 0.4, 1.4)), (289, (HX_ + 2.2, HY_ + 2.3, 1.6), (HX_ - 0.1, HY_ - 0.4, 1.4))], lens=26)  # paying in HK$
for c in (C1, C2): c.data.clip_end = 1600
for f, c in ((0, C1), (59, C2), (117, C3), (177, C4), (240, C5), (266, C6)):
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
sc.frame_end = 289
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

sc.frame_end = 289
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

