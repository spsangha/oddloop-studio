# AIA Carnival 2026-27 at the Central Harbourfront, sketch-motion ink look (Temple Street / Nan Lian v6 method) - at dusk. HK Unlocked, Blender 4.2
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1712)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; FEND = 273; sc.frame_end = FEND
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

# ---------------- world: winter dusk over Victoria Harbour, peach at the horizon to deep ink-blue overhead ----------------
w = bpy.data.worlds.new('dusk'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.02; mr.inputs['From Max'].default_value = 0.8
cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp
e.elements[0].position = 0.0; e.elements[0].color = (0.98, 0.62, 0.42, 1)
e.elements[1].position = 1.0; e.elements[1].color = (0.13, 0.16, 0.34, 1)
m = e.elements.new(0.16); m.color = (0.86, 0.52, 0.52, 1)
m = e.elements.new(0.42); m.color = (0.40, 0.36, 0.58, 1)
bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], bg.inputs['Color'])
nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

import numpy as np
GX0, GX1, GY0, GY1, GRES = -60.0, 60.0, -60.0, 50.0, 0.2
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
    r.elements[0].position = 0.0; r.elements[0].color = (0.76, 0.70, 0.78, 1)
    r.elements[1].position = 1.0; r.elements[1].color = (0.62, 0.64, 0.84, 1)
    n.links.new(s.outputs['Z'], mr.inputs['Value']); n.links.new(mr.outputs['Result'], rp.inputs['Fac'])
    hf = n.nodes.new('ShaderNodeMapRange'); hf.inputs['From Min'].default_value = 1.5; hf.inputs['From Max'].default_value = 7.0
    hf.inputs['To Min'].default_value = 1.0; hf.inputs['To Max'].default_value = 0.15
    n.links.new(s.outputs['Z'], hf.inputs['Value'])
    pm = n.nodes.new('ShaderNodeMath'); pm.operation = 'MULTIPLY'; pm.use_clamp = True
    pc = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(pool_lookup(n, g), pc.inputs[0])
    n.links.new(pc.outputs[0], pm.inputs[0]); n.links.new(hf.outputs['Result'], pm.inputs[1])
    mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
    n.links.new(pm.outputs[0], mx.inputs['Factor']); n.links.new(rp.outputs['Color'], mx.inputs['A'])
    mx.inputs['B'].default_value = (1.30, 1.04, 0.74, 1)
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
    pw.inputs['A'].default_value = (0.72, 0.67, 0.76, 1); pw.inputs['B'].default_value = (1.45, 1.08, 0.70, 1)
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
# ---------------- cameras (15 fps plate, 360 frames) ----------------

# ---------------- materials for the carnival ----------------
WHITE = toon('white', hx('f4f1ea')); RED = toon('red', hx('d0453a')); YEL = toon('yel', hx('f2c14a')); TEAL = toon('teal', hx('3f9f98'))
BLUE = toon('blue', hx('3f6fa8')); PINK = toon('pink', hx('e8798a')); PURP = toon('purp', hx('8a6ab0')); DARK = toon('dark', hx('3a3640'))
STEELW = toon('steelw', hx('dfe3e6')); GLASS = toon('glass', hx('8fb0c8')); CREAM = toon('cream', hx('f0e2c4')); BROWN = toon('brown', hx('8a5a3c'))
GOLD = toon('gold', hx('d9a441')); NAVY = toon('navy', hx('2c3e66')); BOARDW = toon('boardw', hx('f7f1e3'), mottle=0.02)
INKT = toon('inkt', hx('2a2430'), mottle=0.0); REDT = toon('redt', hx('b8322a'), mottle=0.0)
SEA = toon('sea', hx('5a74a0'), mottle=0.12); TOWER = [toon('tw%d' % i, c) for i, c in enumerate((hx('6f7c9a'), hx('7d84a0'), hx('5f6a88'), hx('8a8fa8'), hx('6a7290')))]
BULBM = glow('bulb', BULB, 1.0)
PLUSHC = [hx('f2c14a'), hx('e8798a'), hx('8fb2d8'), hx('b07ab0'), hx('f4f1ea'), hx('7aa66a'), hx('e3a83a'), hx('c99a78')]

# ---------------- ground: harbourfront paving, sea to the north, Kowloon skyline across the water ----------------
PAVE = ground_mat('pave', hx('bdb4a5'), slab=(1.0, 1.0))
prim('plane', 'ground', (0, -5, 0), (60, 55, 1), PAVE, coll=GROUND)
prim('plane', 'sea', (0, 290, -0.4), (700, 245, 1), SEA, coll=INK)
boxes_obj('seawall', [(0, 45.4, 0.0, 120, 0.8, 1.0, 0)], [toon('wall0', hx('a8a090'))])
boxes_obj('rail', [(x, 45.3, 1.0, 0.06, 0.06, 1.0, 0) for x in range(-58, 59, 2)] + [(0, 45.3, 1.5, 120, 0.06, 0.06, 0)], [DARK])
rs = random.Random(77); bx = []
x = -340.0
while x < 340:
    w_ = rs.uniform(10, 26); h_ = rs.uniform(25, 95) if abs(x + 120) > 20 else 150
    bx.append((x, rs.uniform(360, 380), h_ / 2, w_, 14, h_, rs.randrange(5))); x += w_ + rs.uniform(1, 8)
boxes_obj('kowloon', bx, TOWER)
prim('box', 'icc_top', (-120, 370, 152), (9, 9, 4), TOWER[3])
# hills behind Kowloon
prim('sph', 'hills', (0, 520, -40), (500, 60, 110), toon('hill', hx('55607e'), mottle=0.04), seg=24)
# a pier building along the shore (Central Piers, generic)
boxes_obj('pier10', [(-8, 52, 4, 30, 10, 8, 0), (-8, 52, 8.6, 31, 11, 1.2, 1)], [toon('pierw', hx('d7d2c4')), toon('piergreen', hx('4f8f62'))])
for i in range(8):
    prim('box', f'pierwin{i}', (-21 + i * 3.6, 46.9, 4.2), (1.2, 0.05, 1.0), glow('winw', hx('f2d08a'), 0.9), coll=NOINK)

# ---------------- bulb strings (warm bulbs, no neon) with light pools below ----------------
BS = []
def bulb_string(nm, a, b, n, sag=0.6, pool=0.55, flags=False):
    a, b = Vector(a), Vector(b)
    for i in range(n + 1):
        t = i / n; p = a + (b - a) * t; p.z -= sag * math.sin(math.pi * t)
        bb = prim('sph', f'{nm}_b{i}', tuple(p), (0.07, 0.07, 0.09), BULBM, coll=NOINK, seg=6)
        drv(bb, 'location', 2, f'{p.z:.3f}+0.03*sin(frame*0.25+{i * 0.9:.2f})')
        if i % 2 == 0: POOLS.append((p.x, p.y, 1.1, 1.1, pool))
        if flags and i < n:
            q = a + (b - a) * (t + 0.5 / n); q.z -= sag * math.sin(math.pi * (t + 0.5 / n)) + 0.03
            f_ = flag_tri(f'{nm}_f{i}', [RED, YEL, TEAL, BLUE, WHITE, PINK][i % 6]); f_.location = tuple(q)
            f_.rotation_euler = (0, 0, math.atan2((b - a).y, (b - a).x))
            drv(f_, 'rotation_euler', 0, f'0.3*sin(frame*0.33+{i * 0.7:.2f})+0.1')
    m_ = (a + b) / 2 - Vector((0, 0, sag * 0.64)); d_ = b - a
    w_ = prim('cyl', f'{nm}_wire', tuple(m_), (0.012, 0.012, d_.length / 2), DARK, seg=4)
    w_.rotation_mode = 'QUATERNION'; w_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d_.normalized())
def flag_tri(nm, mat):
    me = bpy.data.meshes.new(nm); bm = bmesh.new()
    v = [bm.verts.new(c_) for c_ in ((-0.22, 0, 0), (0.22, 0, 0), (0, 0, -0.45))]; bm.faces.new(v)
    bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(nm, me); INK.objects.link(ob); me.materials.append(mat)
    ob.modifiers.new('s', 'SOLIDIFY').thickness = 0.02
    return ob
def pole(nm, x, y, h=5.6):
    prim('cyl', nm, (x, y, h / 2), (0.07, 0.07, h / 2), STEELW, seg=6)

# ---------------- Hong Kong Observation Wheel next door (generic white wheel, turning) ----------------
FW = Vector((-34.0, 40.0, 31.0)); FR = 27.0
for sd_ in (-1, 1):
    lg = prim('cyl', f'ow_leg{sd_}', (FW.x + sd_ * 7.5, FW.y + 2.0, FW.z / 2), (0.55, 0.55, FW.z / 2 + 0.6), STEELW, rot=(0, math.radians(-sd_ * 13), 0), seg=8)
boxes_obj('ow_base', [(FW.x, FW.y + 2, 1.5, 22, 8, 3, 0), (FW.x, FW.y - 1.0, 1.3, 14, 2, 2.6, 1)], [WHITE, GLASS])
whl = empty('ow_wheel', tuple(FW))
drv(whl, 'rotation_euler', 1, 'frame*0.0035')
NSEG = 42
for k in range(NSEG):
    a0 = 2 * math.pi * k / NSEG; a1 = 2 * math.pi * (k + 1) / NSEG
    p0 = Vector((FR * math.cos(a0), 0, FR * math.sin(a0))); p1 = Vector((FR * math.cos(a1), 0, FR * math.sin(a1)))
    m_ = (p0 + p1) / 2; d_ = p1 - p0
    r_ = prim('cyl', f'ow_rim{k}', tuple(m_), (0.32, 0.32, d_.length / 2 + 0.05), WHITE, parent=whl, seg=6)
    r_.rotation_mode = 'QUATERNION'; r_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d_.normalized())
    prim('sph', f'ow_bulb{k}', tuple(p0 * 1.02), (0.22, 0.22, 0.22), BULBM, coll=NOINK, parent=whl, seg=6)
    if k % 2 == 0:
        sp_ = prim('cyl', f'ow_sp{k}', (FR / 2 * math.cos(a0), 0, FR / 2 * math.sin(a0)), (0.07, 0.07, FR / 2), STEELW, parent=whl, seg=4)
        sp_.rotation_euler = (0, -a0 + math.pi / 2, 0)
        cab = empty(f'ow_cabE{k}', (FR * math.cos(a0), 0, FR * math.sin(a0)), parent=whl)
        drv(cab, 'rotation_euler', 1, '-frame*0.0035')
        prim('box', f'ow_cab{k}', (0, 0, -1.3), (1.6, 2.2, 1.9), WHITE, parent=cab)
        prim('box', f'ow_cabw{k}', (0, 0, -1.15), (1.65, 2.25, 0.9), glow('cabw', hx('f2d08a'), 0.8), parent=cab)
prim('cyl', 'ow_hub', (0, 0, 0), (1.6, 1.6, 0.9), WHITE, rot=(math.pi / 2, 0, 0), parent=whl, seg=14)

# ---------------- entrance arch with painted name board (text only) ----------------
AY = -18.0
for sd_ in (-1, 1):
    for j in range(7):
        prim('cyl', f'arch_p{sd_}_{j}', (sd_ * 7.2, AY, 0.5 + j), (0.7, 0.7, 0.5), [RED, WHITE][j % 2], seg=12)
    prim('sph', f'arch_ball{sd_}', (sd_ * 7.2, AY, 7.4), (0.9, 0.9, 0.9), GOLD, seg=12)
boxes_obj('arch_board', [(0, AY, 8.2, 15.0, 0.5, 2.8, 0), (0, AY, 9.85, 6.0, 0.5, 0.7, 1)], [NAVY, RED])
ext_text('arch_zh', '友邦嘉年華', (0, AY - 0.27, 8.85), 1.25, toon('archtxt', hx('f7e3a0'), mottle=0.0))
ext_text('arch_en', 'AIA CARNIVAL', (0, AY - 0.27, 7.55), 0.95, WHITE)
for i in range(19):
    x_ = -7.4 + i * 14.8 / 18
    for z_ in (6.75, 9.65):
        prim('sph', f'arch_bl{i}_{z_}', (x_, AY - 0.3, z_), (0.09, 0.09, 0.09), BULBM, coll=NOINK, seg=6)
for j in range(8):
    for sd_ in (-1, 1):
        prim('sph', f'arch_pb{j}{sd_}', (sd_ * 7.2, AY - 0.72, 0.6 + j * 0.85), (0.08, 0.08, 0.08), BULBM, coll=NOINK, seg=6)
POOLS += [(x_, AY - 1.5, 2.2, 1.8, 0.9) for x_ in (-6, -2, 2, 6)]
# turnstile lanes under the arch + one wide accessible gate (right)
GX = [-5.4, -3.6, -1.8, 0.0, 1.8, 3.6]
for i, gx in enumerate(GX):
    boxes_obj(f'gate{i}', [(gx, AY + 0.4, 0.5, 0.35, 1.4, 1.0, 0), (gx, AY + 0.4, 1.02, 0.4, 1.5, 0.06, 1)], [STEELW, DARK])
    prim('box', f'gate_scr{i}', (gx, AY - 0.25, 1.1), (0.16, 0.03, 0.12), glow('gscr', hx('9fd0c0'), 0.8), coll=NOINK)
    if i < len(GX) - 1:
        arm = empty(f'gate_armE{i}', (gx + 0.2, AY + 0.4, 0.85))
        prim('cyl', f'gate_arm{i}', (0.35, 0, 0), (0.025, 0.025, 0.35), STEELW, rot=(0, math.pi / 2, 0), parent=arm, seg=5)
        drv(arm, 'rotation_euler', 1, f'0.6*max(0,sin(frame*0.11+{i * 1.7:.2f}))')
boxes_obj('gate_wide', [(6.6, AY + 0.4, 0.5, 0.35, 1.4, 1.0, 0), (6.6, AY + 0.4, 1.02, 0.4, 1.5, 0.06, 1)], [STEELW, DARK])
prim('box', 'gate_wsign', (4.7, AY - 0.6, 1.45), (0.5, 0.03, 0.35), toon('accb', hx('2f5d8a'), mottle=0.0))
ext_text('gate_wsign_t', '無障礙', (4.7, AY - 0.63, 1.52), 0.2, WHITE)
ext_text('gate_wsign_t2', 'ACCESS', (4.7, AY - 0.63, 1.33), 0.14, WHITE)
# hoarding either side of the arch, painted panels
for sd_ in (-1, 1):
    pan = []
    for j in range(14):
        x_ = sd_ * (8.2 + j * 2.2)
        pan.append((x_, AY, 1.1, 2.15, 0.2, 2.2, j % 4))
    boxes_obj(f'hoard{sd_}', pan, [RED, YEL, TEAL, BLUE])

# ---------------- ticket office outside the arch (west), painted price board ----------------
TO = Vector((-12.5, -25.0, 0))
boxes_obj('tkt_booth', [(TO.x, TO.y, 1.5, 6.0, 2.6, 3.0, 0), (TO.x, TO.y - 0.1, 3.25, 6.6, 3.2, 0.5, 1),
                        (TO.x, TO.y - 1.32, 1.05, 6.0, 0.1, 0.25, 2)], [CREAM, RED, BROWN])
for j in range(3):
    prim('box', f'tkt_win{j}', (TO.x - 2 + j * 2, TO.y - 1.33, 1.75), (0.75, 0.04, 0.55), glow('tktwin', hx('f6dca0'), 0.9), coll=NOINK)
ext_text('tkt_t', '售票處 TICKET OFFICE', (TO.x, TO.y - 1.75, 3.25), 0.42, WHITE)
POOLS.append((TO.x, TO.y - 2.5, 3.0, 1.5, 0.9))
# price board on legs, right of the booth
PB = Vector((TO.x + 4.6, TO.y - 1.6, 0))
for sd_ in (-1, 1): prim('cyl', f'pb_leg{sd_}', (PB.x + sd_ * 1.05, PB.y, 0.9), (0.05, 0.05, 0.9), DARK, seg=6)
prim('box', 'pb_board', (PB.x, PB.y, 2.25), (1.2, 0.04, 0.95), BOARDW)
ext_text('pb_h', '非高峰 成人 OFF-PEAK ADULT', (PB.x, PB.y - 0.05, 2.95), 0.17, INKT)
ext_text('pb_g', '現場 Gate  $160', (PB.x, PB.y - 0.05, 2.5), 0.3, INKT)
ext_text('pb_o', '網上 Online  $140', (PB.x, PB.y - 0.05, 2.05), 0.3, REDT)
ext_text('pb_n', '連10個代幣 incl. 10 tokens', (PB.x, PB.y - 0.05, 1.62), 0.15, INKT)
bulb_string('tkt_bs', (TO.x - 3.3, TO.y - 1.7, 3.6), (TO.x + 3.3, TO.y - 1.7, 3.6), 10, sag=0.25, pool=0.4)

# ---------------- carousel (west of the midway), turning ----------------
CA = Vector((-14.0, -5.0, 0))
prim('cyl', 'car_base', (CA.x, CA.y, 0.25), (6.2, 6.2, 0.25), toon('carbase', hx('c8443a')), seg=32)
car = empty('car_rot', (CA.x, CA.y, 0.5)); drv(car, 'rotation_euler', 2, 'frame*0.03')
prim('cyl', 'car_plat', (0, 0, 0.08), (5.9, 5.9, 0.08), CREAM, seg=32, parent=car)
prim('cyl', 'car_core', (0, 0, 2.2), (1.2, 1.2, 2.2), toon('carcore', hx('e8b64a')), seg=16, parent=car)
me = bpy.data.meshes.new('car_roof'); bm = bmesh.new(); NR = 20
tip = bm.verts.new((0, 0, 7.2)); rim = [bm.verts.new((6.6 * math.cos(2 * math.pi * i / NR), 6.6 * math.sin(2 * math.pi * i / NR), 4.7)) for i in range(NR)]
for i in range(NR):
    f_ = bm.faces.new((tip, rim[i], rim[(i + 1) % NR])); f_.material_index = i % 2
bm.to_mesh(me); bm.free(); roof = bpy.data.objects.new('car_roof', me); INK.objects.link(roof); roof.parent = car
me.materials.append(RED); me.materials.append(WHITE)
prim('cyl', 'car_val', (0, 0, 4.45), (6.62, 6.62, 0.28), RED, seg=NR, parent=car)
prim('cyl', 'car_ceil', (0, 0, 4.12), (6.5, 6.5, 0.02), CREAM, seg=NR, parent=car)
for i in range(NR):
    a_ = 2 * math.pi * i / NR
    prim('sph', f'car_cb{i}', (4.6 * math.cos(a_), 4.6 * math.sin(a_), 4.05), (0.08, 0.08, 0.08), BULBM, coll=NOINK, seg=6, parent=car)
prim('sph', 'car_top', (0, 0, 7.4), (0.35, 0.35, 0.35), GOLD, seg=10, parent=car)
for i in range(NR):
    a_ = 2 * math.pi * (i + 0.5) / NR
    prim('sph', f'car_bulb{i}', (6.7 * math.cos(a_), 6.7 * math.sin(a_), 4.2), (0.1, 0.1, 0.1), BULBM, coll=NOINK, seg=6, parent=car)
HORSE = [CREAM, toon('horse2', hx('8a5a3c')), WHITE, toon('horse4', hx('b9a48c'))]
for i in range(12):
    a_ = 2 * math.pi * i / 12; r_ = 4.3 if i % 2 == 0 else 2.9
    hp = empty(f'car_h{i}', (r_ * math.cos(a_), r_ * math.sin(a_), 0), parent=car); hp.rotation_euler = (0, 0, a_ + math.pi)
    prim('cyl', f'car_pole{i}', (0, 0, 2.3), (0.04, 0.04, 2.3), GOLD, seg=6, parent=hp)
    bob = empty(f'car_bob{i}', (0, 0, 0), parent=hp); bob.scale = (1.35, 1.35, 1.35); drv(bob, 'location', 2, f'0.25*sin(frame*0.2+{i * 1.3:.2f})')
    hm = HORSE[i % 4]
    boxes_obj(f'car_horse{i}', [(0, 0, 1.3, 0.34, 1.05, 0.42, 0), (0, 0.55, 1.68, 0.22, 0.25, 0.55, 0), (0, 0.72, 1.92, 0.2, 0.42, 0.22, 0),
                                (0.12, 0.38, 0.85, 0.08, 0.08, 0.55, 0), (-0.12, 0.38, 0.85, 0.08, 0.08, 0.55, 0),
                                (0.12, -0.38, 0.85, 0.08, 0.08, 0.55, 0), (-0.12, -0.38, 0.85, 0.08, 0.08, 0.55, 0),
                                (0, 0.0, 1.55, 0.36, 0.4, 0.06, 1), (0, -0.55, 1.35, 0.06, 0.18, 0.4, 2)], [hm, RED, DARK]).parent = bob
    if i in (0, 3, 6, 9):     # a rider on some of the horses
        rr = random.Random(800 + i)
        rd = person(f'rider{i}', rr.choice(CLO), rr.choice(P['pants']), scale=(0.62 if i % 2 else 0.95), walk=False, sit=True, seat=1.58, rr=rr, shadow=False, bag='')
        rd.parent = bob; rd.rotation_euler = (0, 0, 0)
        if i % 2: bpy.data.objects[f'rider{i}_hd'].scale = (1.3, 1.3, 1.3)
POOLS.append((CA.x, CA.y, 5.0, 5.0, 0.8))

# ---------------- drop tower behind the booths (80 m in real life; simplified) ----------------
DT = Vector((7.0, 28.0, 0)); DH = 52.0
for j in range(13):
    prim('cyl', f'dt_col{j}', (DT.x, DT.y, 2 + j * 4), (1.0, 1.0, 2.0), [WHITE, RED][j % 2], seg=12)
prim('cyl', 'dt_cap', (DT.x, DT.y, DH + 1.5), (1.8, 1.8, 1.0), GOLD, seg=12)
prim('cone', 'dt_tip', (DT.x, DT.y, DH + 4.5), (0.4, 0.4, 2.0), RED, seg=8)
boxes_obj('dt_base', [(DT.x, DT.y, 0.6, 8, 8, 1.2, 0)], [CREAM])
dg = empty('dt_gond', (DT.x, DT.y, 2))
drv(dg, 'location', 2, '2+44*min(1,(frame%96)/62)-44*min(1,max(0,((frame%96)-74)/7))')
prim('cyl', 'dt_ring', (0, 0, 0), (2.4, 2.4, 0.6), YEL, seg=16, parent=dg)
for i in range(10):
    a_ = 2 * math.pi * i / 10
    prim('box', f'dt_seat{i}', (2.7 * math.cos(a_), 2.7 * math.sin(a_), -0.3), (0.5, 0.5, 0.9), [BLUE, RED][i % 2], parent=dg)
for j in range(16):
    prim('sph', f'dt_bulb{j}', (DT.x, DT.y - 1.05, 3 + j * 3.2), (0.18, 0.18, 0.18), BULBM, coll=NOINK, seg=6)

# ---------------- swing ride (right of the midway), spinning with chairs flung out ----------------
SW = Vector((15.0, 1.0, 0))
prim('cyl', 'sw_tower', (SW.x, SW.y, 6.0), (0.5, 0.5, 6.0), STEELW, seg=10)
boxes_obj('sw_base', [(SW.x, SW.y, 0.3, 3.0, 3.0, 0.6, 0)], [CREAM])
tilt = empty('sw_tilt', (SW.x, SW.y, 11.5)); drv(tilt, 'rotation_euler', 0, '0.12*sin(frame*0.05)')
spin = empty('sw_spin', (0, 0, 0), parent=tilt); drv(spin, 'rotation_euler', 2, 'frame*0.11')
prim('frustum', 'sw_can', (0, 0, 0.6), (4.2, 4.2, 0.6), PURP, seg=16, parent=spin, rot=(math.pi, 0, 0))
prim('cone', 'sw_cap', (0, 0, 1.8), (3.2, 3.2, 0.9), GOLD, seg=16, parent=spin)
for i in range(16):
    a_ = 2 * math.pi * i / 16
    pv = empty(f'sw_pv{i}', (4.0 * math.cos(a_), 4.0 * math.sin(a_), 0), parent=spin); pv.rotation_euler = (0, 0, a_)
    ch = empty(f'sw_ch{i}', (0, 0, 0), parent=pv); ch.rotation_euler = (0, -0.62, 0)
    prim('cyl', f'sw_chain{i}', (0, 0, -2.2), (0.02, 0.02, 2.2), DARK, seg=4, parent=ch)
    prim('box', f'sw_seat{i}', (0, 0, -4.5), (0.5, 0.45, 0.12), [RED, YEL, TEAL, BLUE][i % 4], parent=ch)
    if i % 2 == 0:
        prim('box', f'sw_rider{i}', (0, 0, -4.1), (0.3, 0.26, 0.6), random.Random(i).choice([WHITE, RED, BLUE, YEL, TEAL]), parent=ch)
        prim('sph', f'sw_rhead{i}', (0, 0, -3.65), (0.14, 0.14, 0.16), toon('skin0', SKINS[0]), parent=ch, seg=8)
    prim('sph', f'sw_bulb{i}', (4.25 * math.cos(a_), 4.25 * math.sin(a_), 0.1), (0.12, 0.12, 0.12), BULBM, coll=NOINK, seg=6, parent=spin)
POOLS.append((SW.x, SW.y, 5.0, 5.0, 0.7))

# ---------------- game booths with prize plush (row facing the arch) ----------------
BOOTHS = [('套圈', 'RING TOSS', RED), ('射擊', 'SHOOTING', BLUE), ('投籃', 'HOOPS', TEAL), ('擲波', 'BALL TOSS', PURP)]
BY = 10.0
def plush(nm, loc, col, s=0.22, parent=None):
    m_ = toon('pl_%s' % '%02x%02x%02x' % tuple(int(c * 255) for c in col), col)
    b_ = prim('sph', nm, loc, (s, s * 0.8, s), m_, seg=8, parent=parent)
    prim('sph', nm + '_hd', (loc[0], loc[1], loc[2] + s * 1.35), (s * 0.75, s * 0.7, s * 0.7), m_, seg=8, parent=parent)
    for e in (-1, 1): prim('sph', nm + f'_e{e}', (loc[0] + e * s * 0.5, loc[1], loc[2] + s * 1.95), (s * 0.25, s * 0.15, s * 0.25), m_, seg=6, parent=parent)
    return b_
for k, (zh, en, col) in enumerate(BOOTHS):
    bx0 = -6.0 + k * 4.0
    boxes_obj(f'booth{k}', [(bx0, BY + 1.2, 1.6, 3.8, 0.2, 3.2, 0), (bx0, BY - 0.9, 0.55, 3.8, 0.6, 1.1, 1),
                            (bx0 - 1.85, BY, 1.6, 0.12, 2.6, 3.2, 0), (bx0 + 1.85, BY, 1.6, 0.12, 2.6, 3.2, 0),
                            (bx0, BY - 1.25, 3.55, 3.9, 0.15, 0.75, 2)], [CREAM, col, col])
    for j in range(8):    # striped awning
        prim('box', f'awn{k}_{j}', (bx0 - 1.75 + j * 0.5, BY - 0.6, 3.25), (0.25, 0.9, 0.04), [WHITE, col][j % 2], rot=(-0.35, 0, 0))
    ext_text(f'booth_zh{k}', zh, (bx0, BY - 1.35, 3.72), 0.36, WHITE)
    ext_text(f'booth_en{k}', en, (bx0, BY - 1.35, 3.33), 0.22, WHITE)
    for r_ in range(3):   # plush shelves on the back wall
        prim('box', f'shelf{k}_{r_}', (bx0, BY + 0.95, 1.1 + r_ * 0.7), (3.5, 0.35, 0.04), BROWN)
        for c_ in range(6):
            plush(f'pl{k}_{r_}_{c_}', (bx0 - 1.45 + c_ * 0.58, BY + 0.9, 1.33 + r_ * 0.7), PLUSHC[(k * 3 + r_ * 2 + c_) % 8], s=0.17)
    for j in range(9):
        prim('sph', f'booth_b{k}_{j}', (bx0 - 1.8 + j * 0.45, BY - 1.36, 3.98), (0.07, 0.07, 0.08), BULBM, coll=NOINK, seg=6)
    POOLS.append((bx0, BY - 2.2, 1.8, 1.6, 0.9))
    # attendant behind the counter
    rr = random.Random(900 + k)
    at = person(f'att{k}', hx('d0453a') if k % 2 else hx('2f5d8a'), P['pants'][0], walk=False, rr=rr, bag='', phase=k * 1.3)
    at.location = (bx0 + (0.6 if k != 1 else -0.6), BY - 0.1, 0); at.rotation_euler = (0, 0, math.pi)
# ring-toss pegs + bottles on the counter
for j in range(7): prim('cyl', f'peg{j}', (-7.4 + j * 0.45, BY - 0.9, 1.25), (0.05, 0.05, 0.14), GOLD, seg=6)

# ---------------- food stalls along the west side ----------------
FOOD = [('雞蛋仔', 'EGG WAFFLES', YEL), ('熱狗', 'HOT DOGS', RED), ('小食', 'SNACKS', TEAL)]
for k, (zh, en, col) in enumerate(FOOD):
    fy = -12.0 + k * 5.0; fx = -27.0
    boxes_obj(f'food{k}', [(fx, fy, 1.4, 2.6, 4.0, 2.8, 0), (fx + 1.4, fy, 0.55, 0.5, 3.8, 1.1, 1), (fx + 1.42, fy, 3.15, 0.15, 4.1, 0.7, 2),
                           (fx, fy, 2.9, 2.8, 4.2, 0.2, 1)], [WHITE, col, col])
    ext_text(f'food_zh{k}', zh, (fx + 1.52, fy, 3.27), 0.34, WHITE, rot=(math.radians(90), 0, math.radians(90)))
    ext_text(f'food_en{k}', en, (fx + 1.52, fy, 2.93), 0.2, WHITE, rot=(math.radians(90), 0, math.radians(90)))
    prim('box', f'food_win{k}', (fx + 1.31, fy, 1.75), (0.03, 1.6, 0.55), glow('tktwin', hx('f6dca0'), 0.9), coll=NOINK)
    POOLS.append((fx + 2.6, fy, 1.6, 2.2, 0.8))
    rr = random.Random(950 + k)
    cook = person(f'cook{k}', hx('f0e6d0'), P['pants'][0], walk=False, rr=rr, bag='', phase=k)
    cook.location = (fx + 0.6, fy - 0.6, 0); cook.rotation_euler = (0, 0, -math.pi / 2)
# big top tent behind (circus, ticketed separately)
BT = Vector((-14.0, 30.0, 0))
me = bpy.data.meshes.new('bigtop'); bm = bmesh.new(); NR = 24
tip = bm.verts.new((0, 0, 14.0)); rim = [bm.verts.new((10 * math.cos(2 * math.pi * i / NR), 10 * math.sin(2 * math.pi * i / NR), 6.0)) for i in range(NR)]
bot = [bm.verts.new((10 * math.cos(2 * math.pi * i / NR), 10 * math.sin(2 * math.pi * i / NR), 0.0)) for i in range(NR)]
for i in range(NR):
    f_ = bm.faces.new((tip, rim[i], rim[(i + 1) % NR])); f_.material_index = i % 2
    f_ = bm.faces.new((bot[i], bot[(i + 1) % NR], rim[(i + 1) % NR], rim[i])); f_.material_index = (i + 1) % 2
bm.to_mesh(me); bm.free(); bt = bpy.data.objects.new('bigtop', me); INK.objects.link(bt); bt.location = tuple(BT)
me.materials.append(RED); me.materials.append(CREAM)
prim('cyl', 'bt_flagp', (BT.x, BT.y, 15.5), (0.06, 0.06, 1.6), STEELW, seg=5)
fl = empty('bt_flag', (BT.x, BT.y, 16.8)); drv(fl, 'rotation_euler', 2, '0.3*sin(frame*0.4)')
prim('box', 'bt_flagc', (0.5, 0, 0), (0.5, 0.02, 0.3), YEL, parent=fl)
for i in range(NR):
    a_ = 2 * math.pi * i / NR
    prim('sph', f'bt_b{i}', (BT.x + 10.15 * math.cos(a_), BT.y + 10.15 * math.sin(a_), 6.0), (0.12, 0.12, 0.12), BULBM, coll=NOINK, seg=6)

# ---------------- bulb strings + bunting over the midway ----------------
for k, (x, y) in enumerate([(-9, -16), (9, -16), (-9, -7), (9, -7), (-9, 3), (9, 3), (-20, -16), (-20, 3), (20, -16), (20, 3)]):
    pole(f'mp{k}', x, y)
for k, (a, b) in enumerate([((-9, -16), (9, -16)), ((-9, -7), (9, -7)), ((-9, 3), (9, 3)), ((-9, -16), (-9, 3)), ((9, -16), (9, 3)),
                            ((-9, -16), (9, -7)), ((-9, -7), (9, 3)), ((-20, -16), (-9, -16)), ((-20, 3), (-9, 3)), ((9, -16), (20, -16)), ((9, 3), (20, 3))]):
    L_ = math.dist(a, b)
    bulb_string(f'bs{k}', (a[0], a[1], 5.5), (b[0], b[1], 5.5), max(6, int(L_ / 0.9)), sag=0.8, flags=(k < 3))

# ---------------- crowds in motion ----------------
k = 0
# visitors coming through the turnstile lanes and on up the midway (vanish behind the booth row)
for x in (-4.5, -2.7, 2.7):
    for j in range(4):
        line_walker(k, x + random.Random(k).uniform(-0.15, 0.15), -46 + j * 14 + random.Random(k + 9).uniform(0, 5), 1, random.Random(k).uniform(0.95, 1.15), -46.0, 9.6, kid=(j == 2 and x > 0)); k += 1
# crowd crossing the midway (both ways) and the plaza outside the arch
for i, (y, x0, d, sp, kid) in enumerate([(-13.6, -18, 1, 0.95, False), (-12.9, 6, -1, 0.9, False), (-13.2, 15, -1, 1.0, True), (3.6, -15, 1, 1.0, False),
                                         (4.4, 10, -1, 0.9, False), (3.9, -2, 1, 1.05, False), (4.6, 18, -1, 0.95, True), (6.8, -6, 1, 0.85, False),
                                         (-36.5, -30, 1, 1.0, False), (-37.5, 10, -1, 0.95, False), (-31.0, -20, 1, 1.05, False), (-34.0, 5, -1, 0.9, False),
                                         (-33.4, 20, -1, 1.0, True), (-38.2, -8, 1, 0.9, False)]):
    lo, hi = ((-23.0, 24.0) if y > -15 else (-42.0, 32.0))
    if y > 6: lo, hi = -9.0, 9.0
    xw = x_walker(i, y, x0, d, sp, lo, hi, kid=kid)
    if i % 4 == 1: carrier(f'xw{i}', random.Random(i))
# ticket-office queue (idle, weight shifting) + a phone user walking past to the online-ticket gates
for j, (x, y) in enumerate([(-14.5, -27.0), (-14.6, -27.9), (-14.4, -28.8), (-12.5, -27.0), (-12.6, -27.9), (-10.5, -27.0)]):
    rr = random.Random(1200 + j)
    q = person(f'q{j}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, phase=j * 0.9)
    q.location = (x, y, 0); drv(q, 'rotation_euler', 2, f'0.08*sin(frame*0.05+{j})')
pw = x_walker(30, -29.8, -26, 1, 1.15, -34.0, 6.0); phone('xw30')
pw2 = x_walker(31, -30.6, -12, 1, 1.05, -34.0, 6.0); phone('xw31')

# ---------------- S4: family winning a plush at the ring toss ----------------
mum = person('mum', hx('8fb2d8'), hx('34374a'), walk=False, rr=random.Random(61), hair='long', bag='strap', phase=0.4)
mum.location = (-6.8, 7.9, 0); mum.rotation_euler = (0, 0, -0.5)
dad = person('dad', hx('4d7a5a'), hx('2c2c30'), walk=False, rr=random.Random(62), hair='short', bag='', phase=1.7)
dad.location = (-4.9, 7.6, 0); dad.rotation_euler = (0, 0, 0.6)
sh = bpy.data.objects['dad_sh-1']; el = bpy.data.objects['dad_el-1']
for o_ in (sh, el): o_.animation_data_clear()
drv(sh, 'rotation_euler', 0, '1.1+0.5*max(0,sin(frame*0.35))'); el.rotation_euler = (0.6, 0, 0)     # dad claps
sh = bpy.data.objects['dad_sh1']; el = bpy.data.objects['dad_el1']
for o_ in (sh, el): o_.animation_data_clear()
drv(sh, 'rotation_euler', 0, '1.1+0.5*max(0,sin(frame*0.35+0.6))'); el.rotation_euler = (0.6, 0, 0)
kid = person('kid', hx('e3a83a'), hx('3f5f8f'), scale=0.62, walk=False, rr=random.Random(63), hair='pony', bag='', phase=2.0)
bpy.data.objects['kid_hd'].scale = (1.3, 1.3, 1.3)
kid.location = (-5.9, 7.2, 0); kid.rotation_euler = (0, 0, math.pi * 0.85)
drv(kid, 'location', 2, '0.12*abs(sin(frame*0.33))')           # hopping with joy
for sd_ in (-1, 1):
    sh = bpy.data.objects[f'kid_sh{sd_}']; el = bpy.data.objects[f'kid_el{sd_}']
    for o_ in (sh, el): o_.animation_data_clear()
    drv(sh, 'rotation_euler', 0, '2.75+0.12*sin(frame*0.33)'); sh.rotation_euler[1] = -sd_ * 0.25; el.rotation_euler = (0.25, 0, 0)
pz = empty('prize', (0, 0, 0), parent=bpy.data.objects['kid_el1']); pz.location = (-0.12, 0.05, -0.33)
plush('prize_b', (0, 0, 0), hx('e8798a'), s=0.16, parent=pz)
# attendant at the ring toss hands over a second plush
at = bpy.data.objects['att0']; at.location = (-6.4, BY - 0.2, 0)
sh = bpy.data.objects['att0_sh1']; sh.animation_data_clear() if sh.animation_data else None
drv(sh, 'rotation_euler', 0, '1.25+0.15*sin(frame*0.12)')
pz2 = empty('prize2', (0, 0.05, -0.33), parent=bpy.data.objects['att0_el1'])
plush('prize2_b', (0, 0, 0), hx('8fb2d8'), s=0.15, parent=pz2)

# ---------------- S5: free entry at the turnstiles ----------------
st1 = person('staff1', STAFF, hx('2c2c30'), walk=False, rr=random.Random(71), hair='bun', bag='')
st1.location = (0.9, AY + 1.7, 0); st1.rotation_euler = (0, 0, math.pi)
drv(bpy.data.objects['staff1_hd'], 'rotation_euler', 0, '0.22')
st2 = person('staff2', STAFF, hx('2c2c30'), walk=False, rr=random.Random(74), hair='cap', bag='')
st2.location = (5.4, AY + 1.9, 0); st2.rotation_euler = (0, 0, math.pi + 0.3)
sh = bpy.data.objects['staff2_sh1']; el = bpy.data.objects['staff2_el1']
for o_ in (sh, el): o_.animation_data_clear()
sh.rotation_euler = (1.2, 0, 0.5); drv(el, 'rotation_euler', 0, '0.8+0.4*sin(frame*0.3)')      # waves the wheelchair user through
# senior (grey hair) shows an ID-style card (blank, no data)
sen = person('senior', hx('7b6a9a'), hx('5a6472'), walk=False, rr=random.Random(75), hair='short', bag='strap', hair_col=(0.82, 0.82, 0.80))
sen.location = (0.9, AY - 1.0, 0); sen.rotation_euler = (0, 0, 0.1)
bpy.data.objects['senior_hd'].rotation_euler = (0.12, 0, 0)
sh = bpy.data.objects['senior_sh1']; el = bpy.data.objects['senior_el1']
for o_ in (sh, el): o_.animation_data_clear()
sh.rotation_euler = (0.9, 0, 0.15); el.rotation_euler = (0.9, 0, 0)
cd = empty('sen_card', (0, 0.02, -0.33), parent=el); cd.rotation_euler = (-1.8, 0, -0.9)
prim('box', 'card', (0, 0, 0), (0.12, 0.004, 0.077), toon('card', hx('bfe0f2')), parent=cd)
prim('box', 'card_ph', (-0.07, -0.005, 0.0), (0.03, 0.002, 0.04), toon('cardph', hx('8fa8b8')), parent=cd)
# parent carrying a toddler on the hip, walking up to the next lane
par = person('parent', hx('d65a4a'), hx('34374a'), walk=True, speed=0.8, rr=random.Random(76), hair='pony', bag='back')
drv(par, 'location', 0, '-0.9'); drv(par, 'location', 1, f'min({AY - 0.9:.2f},{AY - 5.6:.2f}+max(0,frame-212)*0.05)')
sh = bpy.data.objects['parent_sh-1']; el = bpy.data.objects['parent_el-1']
for o_ in (sh, el): o_.animation_data_clear()
sh.rotation_euler = (0.5, 0, -0.6); el.rotation_euler = (1.3, 0, 0)
tod = person('toddler', hx('f2c14a'), hx('8fb2d8'), scale=0.42, walk=False, rr=random.Random(77), hair='short', bag='', shadow=False)
bpy.data.objects['toddler_hd'].scale = (1.35, 1.35, 1.35)
tod.parent = par; tod.location = (-0.2, 0.06, 0.62); tod.rotation_euler = (0, 0, 0.3)
for sd_ in (-1, 1):
    bpy.data.objects[f'toddler_hip{sd_}'].rotation_euler = (1.3, 0, sd_ * 0.35); bpy.data.objects[f'toddler_kn{sd_}'].rotation_euler = (-1.1, 0, 0)
# wheelchair user through the wide gate
wc = empty('wchair', (4.7, AY - 4.5, 0)); drv(wc, 'location', 1, f'{AY - 4.6:.2f}+max(0,frame-200)*0.045')
CH = toon('chair', hx('3a3a44'))
boxes_obj('wc_frame', [(0, 0, 0.5, 0.48, 0.45, 0.06, 0), (0, -0.22, 0.78, 0.46, 0.05, 0.55, 0), (0, 0.32, 0.18, 0.36, 0.06, 0.04, 0)], [CH]).parent = wc
for sd_ in (-1, 1):
    wh = empty(f'wc_wh{sd_}', (sd_ * 0.28, -0.05, 0.31), parent=wc); drv(wh, 'rotation_euler', 0, f'-(max(0,frame-200)*0.045)/0.31')
    prim('cyl', f'wc_tyre{sd_}', (0, 0, 0), (0.31, 0.31, 0.02), CH, rot=(0, math.pi / 2, 0), seg=16, parent=wh)
    for j in range(3):
        prim('box', f'wc_spk{sd_}{j}', (0, 0, 0), (0.01, 0.58, 0.02), STEELW, rot=(j * math.pi / 3, 0, 0), parent=wh)
    prim('cyl', f'wc_cast{sd_}', (sd_ * 0.2, 0.3, 0.07), (0.07, 0.07, 0.02), CH, rot=(0, math.pi / 2, 0), seg=10, parent=wc)
wu = person('wcuser', hx('3f9f98'), hx('34374a'), walk=False, sit=True, seat=0.53, rr=random.Random(78), hair='short', bag='', shadow=False)
wu.parent = wc; wu.location = (0, 0.0, wu.location.z)
for sd_ in (-1, 1):
    sh = bpy.data.objects[f'wcuser_sh{sd_}']; el = bpy.data.objects[f'wcuser_el{sd_}']
    for o_ in (sh, el): o_.animation_data_clear()
    drv(sh, 'rotation_euler', 0, f'0.25+0.35*sin(frame*0.3)'); el.rotation_euler = (0.5, 0, 0)
contact_shadow('wc_shd', wc, rx=0.42, ry=0.48, z=0.014)

# ---------------- cameras (15 fps plate, 274 frames) ----------------
C1 = cam('S1', [(0, (7.5, -38.0, 4.6), (-5.0, 8.0, 15.0)), (39, (6.8, -35.0, 4.4), (-5.0, 8.0, 15.0))], lens=20)          # dusk harbourfront, wheel + arch + rides
C1b = cam('S1b', [(40, (-3.6, -16.4, 2.4), (-14.0, -4.5, 3.8)), (82, (-4.8, -16.8, 2.4), (-14.5, -4.0, 3.8))], lens=24)   # carousel turning
C2 = cam('S2', [(83, (-7.6, -35.6, 1.8), (-10.6, -26.4, 2.1)), (120, (-8.1, -35.1, 1.8), (-10.8, -26.4, 2.1))], lens=22)  # ticket office + board + queue
C3 = cam('S3', [(121, (1.0, -9.0, 1.7), (12.0, 4.0, 6.0)), (169, (2.4, -9.4, 1.7), (12.5, 4.0, 6.0))], lens=20)         # swing ride + booths
C4 = cam('S4', [(170, (-3.0, 4.2, 1.45), (-6.3, 9.3, 1.6)), (211, (-3.3, 4.6, 1.45), (-6.3, 9.3, 1.6))], lens=28)          # family wins a plush
C5 = cam('S5', [(212, (4.0, -26.4, 1.75), (2.2, -18.3, 1.4)), (273, (3.9, -25.8, 1.75), (2.2, -18.3, 1.4))], lens=22)     # free entry at the gates
for f, c in ((0, C1), (40, C1b), (83, C2), (121, C3), (170, C4), (212, C5)):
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
sc.frame_end = FEND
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

sc.frame_end = FEND
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

