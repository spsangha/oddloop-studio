# WestK Christmas 2026 at the West Kowloon Art Park, sketch-motion ink look (Temple Street / AIA v6 method) - at dusk. HK Unlocked, Blender 4.2
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1812)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; FEND = 247; sc.frame_end = FEND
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


# ---------------- materials for WestK Christmas ----------------
WHITE = toon('white', hx('f4f1ea')); RED = toon('red', hx('c8443a')); YEL = toon('yel', hx('f2c14a')); TEAL = toon('teal', hx('3f9f98'))
BLUE = toon('blue', hx('3f6fa8')); DARK = toon('dark', hx('3a3640')); STEELW = toon('steelw', hx('dfe3e6')); CREAM = toon('cream', hx('f0e2c4'))
BROWN = toon('brown', hx('8a5a3c')); WOOD = toon('wood', hx('b07a4c')); GOLD = toon('gold', hx('d9a441')); NAVY = toon('navy', hx('2c3e66'))
PINE = toon('pine', hx('2f6b4a')); PINE2 = toon('pine2', hx('3f7f56')); FERRYG = toon('ferryg', hx('3f7a5c'))
GLASS = toon('glass', hx('8fb0c8')); INKT = toon('inkt', hx('2a2430'), mottle=0.0)
SEA = toon('sea', hx('5a74a0'), mottle=0.12); TOWER = [toon('tw%d' % i, c) for i, c in enumerate((hx('6f7c9a'), hx('7d84a0'), hx('5f6a88'), hx('8a8fa8'), hx('6a7290')))]
MPLUS = toon('mplus', hx('6c6a72'), mottle=0.03)
BULBM = glow('bulb', BULB, 1.0); STARM = glow('star', hx('ffe2a0'), 1.2); WINW = glow('winw', hx('f2d08a'), 0.9)
CLO = P['cloth'] + [hx('e3a83a'), hx('8fb2d8'), hx('d65a4a'), hx('f0e6d0'), hx('6f8fb8')]

# ---------------- ground: Art Park lawns + harbourside promenade, Victoria Harbour, HK Island skyline ----------------
LAWN = ground_mat('lawn', hx('7f9c62'), slab=(2.6, 2.6), mortar=0.94)
PAVE = ground_mat('pave', hx('bdb4a5'), slab=(1.0, 1.0))
prim('plane', 'ground', (0, -5, 0), (140, 60, 1), LAWN, coll=GROUND)
prim('plane', 'prom', (0, 40.5, 0.01), (140, 5.0, 1), PAVE, coll=GROUND)
prim('plane', 'path1', (0, -5.0, 0.008), (60, 2.2, 1), PAVE, coll=GROUND)          # market lane / main path
prim('plane', 'sea', (0, 290, -0.4), (700, 245, 1), SEA, coll=INK)
boxes_obj('seawall', [(0, 45.6, 0.0, 280, 0.8, 1.0, 0)], [toon('wall0', hx('a8a090'))])
boxes_obj('rail', [(x, 45.4, 0.55, 0.06, 0.06, 1.1, 0) for x in range(-90, 91, 2)] + [(0, 45.4, 1.1, 180, 0.06, 0.06, 0)], [DARK])
rs = random.Random(77); bx = []
x = -340.0
while x < 340:
    w_ = rs.uniform(10, 24); h_ = rs.uniform(25, 90)
    if abs(x - 40) < 14: h_ = 175          # IFC-like tallest tower
    bx.append((x, rs.uniform(360, 380), h_ / 2, w_, 14, h_, rs.randrange(5))); x += w_ + rs.uniform(1, 8)
boxes_obj('island', bx, TOWER)
prim('box', 'ifc_top', (40, 370, 178), (6, 6, 4), TOWER[3])
for i in range(70):          # warm office windows across the water (dots, no neon)
    b = bx[rs.randrange(len(bx))]
    prim('box', f'iswin{i}', (b[0] + rs.uniform(-b[3] / 3, b[3] / 3), b[1] - 7.1, rs.uniform(4, b[5] - 3)), (0.9, 0.05, 0.5), WINW, coll=NOINK)
prim('sph', 'peak', (-40, 520, -40), (500, 60, 150), toon('hill', hx('55607e'), mottle=0.04), seg=24)
# a Star Ferry style boat crossing the harbour (generic green and white)
fb = empty('ferry', (0, 140, 0)); drv(fb, 'location', 0, '-90+frame*0.18')
boxes_obj('ferry_b', [(0, 0, 0.6, 22, 6, 2.2, 0), (0, 0, 2.6, 18, 5.4, 1.8, 1), (0, 0, 3.8, 16, 5.8, 0.4, 0)], [FERRYG, WHITE]).parent = fb
for i in range(6): prim('box', f'ferw{i}', (-7 + i * 2.8, -2.8, 2.6), (0.8, 0.05, 0.4), WINW, coll=NOINK, parent=fb)

# ---------------- M+ (landside, east): inverted-T slab, dark facade, a few warm windows (facade screen OFF: no neon) ----------------
MX = 98.0
boxes_obj('mplus', [(MX, -10, 7.5, 20, 110, 15, 0), (MX, -10, 15 + 32, 13, 70, 64, 0), (MX - 9.5, -10, 15.2, 2, 112, 0.6, 1)], [MPLUS, toon('mplusb', hx('8a8690'))])
for i in range(26):
    prim('box', f'mpw{i}', (MX - 10.1, -40 + (i % 13) * 5, 3 + (i // 13) * 5), (0.05, 1.6, 0.9), WINW, coll=NOINK)

# ---------------- bulb strings (warm bulbs, no neon) with light pools below ----------------
def bulb_string(nm, a, b, n, sag=0.6, pool=0.55, wobble=True):
    a, b = Vector(a), Vector(b)
    for i in range(n + 1):
        t = i / n; p = a + (b - a) * t; p.z -= sag * math.sin(math.pi * t)
        bb = prim('sph', f'{nm}_b{i}', tuple(p), (0.07, 0.07, 0.09), BULBM, coll=NOINK, seg=6)
        if wobble: drv(bb, 'location', 2, f'{p.z:.3f}+0.03*sin(frame*0.25+{i * 0.9:.2f})')
        if i % 2 == 0: POOLS.append((p.x, p.y, 1.1, 1.1, pool))
    m_ = (a + b) / 2 - Vector((0, 0, sag * 0.64)); d_ = b - a
    w_ = prim('cyl', f'{nm}_wire', tuple(m_), (0.012, 0.012, d_.length / 2), DARK, seg=4)
    w_.rotation_mode = 'QUATERNION'; w_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d_.normalized())
def pole(nm, x, y, h=5.6):
    prim('cyl', nm, (x, y, h / 2), (0.07, 0.07, h / 2), STEELW, seg=6)

# ---------------- the 12-metre WestK Christmas Tree (Harbourside West Lawn) ----------------
TR = Vector((0.0, 22.0, 0))
prim('cyl', 'tree_base', (TR.x, TR.y, 0.4), (2.6, 2.6, 0.4), toon('treebase', hx('c8443a')), seg=24)
prim('cyl', 'tree_trunk', (TR.x, TR.y, 1.2), (0.45, 0.45, 0.8), BROWN, seg=10)
tiers = [(1.4, 4.2, 4.4), (4.2, 3.4, 3.8), (6.8, 2.6, 3.4), (9.0, 1.7, 3.0)]     # (z base, radius, height): top ~12 m
for k, (zb, r_, h_) in enumerate(tiers):
    prim('cone', f'tree_t{k}', (TR.x, TR.y, zb + h_ / 2), (r_, r_, h_ / 2), [PINE, PINE2][k % 2], seg=18)
# spiral of warm bulbs round the tree, twinkling
nb = 150
for i in range(nb):
    t = i / nb; z_ = 1.6 + t * 10.0
    rr_ = 4.25 * (1 - (z_ - 1.4) / 11.4) + 0.15
    a_ = t * 2 * math.pi * 7.0
    bb = prim('sph', f'tree_b{i}', (TR.x + rr_ * math.cos(a_), TR.y + rr_ * math.sin(a_), z_), (0.11, 0.11, 0.11), BULBM, coll=NOINK, seg=6)
    drv(bb, 'scale', 0, f'0.11*(0.75+0.35*max(0,sin(frame*0.35+{i * 2.1:.2f})))'); drv(bb, 'scale', 1, f'0.11*(0.75+0.35*max(0,sin(frame*0.35+{i * 2.1:.2f})))')
    drv(bb, 'scale', 2, f'0.11*(0.75+0.35*max(0,sin(frame*0.35+{i * 2.1:.2f})))')
for i in range(26):          # baubles
    rs2 = random.Random(i); z_ = rs2.uniform(1.8, 10.5); rr_ = 4.25 * (1 - (z_ - 1.4) / 11.4) + 0.05; a_ = rs2.uniform(0, 6.28)
    prim('sph', f'tree_ba{i}', (TR.x + rr_ * math.cos(a_), TR.y + rr_ * math.sin(a_), z_), (0.24, 0.24, 0.24), [RED, GOLD, WHITE][i % 3], seg=8)
star = empty('tree_star', (TR.x, TR.y, 12.3)); drv(star, 'rotation_euler', 2, 'frame*0.04')
for k in range(5):
    a_ = 2 * math.pi * k / 5
    prim('cone', f'star{k}', (0.45 * math.cos(a_), 0, 0.45 * math.sin(a_)), (0.22, 0.22, 0.45), STARM, coll=NOINK, rot=(0, -a_ + math.pi / 2, 0), seg=4, parent=star)
prim('sph', 'star_c', (0, 0, 0), (0.3, 0.12, 0.3), STARM, coll=NOINK, parent=star, seg=8)
POOLS.append((TR.x, TR.y, 4.8, 4.8, 1.6))
# gift boxes round the base
for i in range(10):
    a_ = 2 * math.pi * i / 10 + 0.2; s_ = 0.35 + 0.15 * (i % 3)
    prim('box', f'gift{i}', (TR.x + 3.2 * math.cos(a_), TR.y + 3.2 * math.sin(a_), s_), (s_, s_, s_), [RED, GOLD, BLUE, WHITE, TEAL][i % 5], rot=(0, 0, a_))
# low fence ring with a bulb rope
for i in range(28):
    a_ = 2 * math.pi * i / 28
    prim('cyl', f'tf{i}', (TR.x + 5.4 * math.cos(a_), TR.y + 5.4 * math.sin(a_), 0.45), (0.05, 0.05, 0.45), GOLD, seg=6)
    prim('sph', f'tfb{i}', (TR.x + 5.4 * math.cos(a_ + 0.11), TR.y + 5.4 * math.sin(a_ + 0.11), 0.85), (0.07, 0.07, 0.07), BULBM, coll=NOINK, seg=6)

# ---------------- Christmas Wishing Bell (arch with a gold bell) ----------------
WB = Vector((-8.5, 15.0, 0))
for sd_ in (-1, 1): prim('cyl', f'wb_leg{sd_}', (WB.x + sd_ * 1.4, WB.y, 1.7), (0.12, 0.12, 1.7), WHITE, seg=8)
prim('cyl', 'wb_bar', (WB.x, WB.y, 3.45), (0.1, 0.1, 1.6), WHITE, rot=(0, math.pi / 2, 0), seg=8)
bell = empty('wb_bellE', (WB.x, WB.y, 3.35)); drv(bell, 'rotation_euler', 1, '0.25*sin(frame*0.3)')
prim('frustum', 'wb_bell', (0, 0, -0.55), (0.55, 0.55, 0.5), GOLD, seg=14, parent=bell)
prim('sph', 'wb_clap', (0, 0, -1.1), (0.12, 0.12, 0.12), BROWN, seg=8, parent=bell)
for j in range(13):
    a_ = math.pi * j / 12
    prim('sph', f'wb_bl{j}', (WB.x + 1.55 * math.cos(a_), WB.y - 0.15, 3.45 + 0.9 * math.sin(a_)), (0.08, 0.08, 0.08), BULBM, coll=NOINK, seg=6)
POOLS.append((WB.x, WB.y, 2.0, 1.8, 0.9))

# ---------------- Wishing Lighthouse (white and red, warm lamp turning) ----------------
LH = Vector((15.0, 30.0, 0))
for j in range(6):
    r0 = 1.6 - j * 0.16
    prim('cyl', f'lh_s{j}', (LH.x, LH.y, 0.7 + j * 1.4), (r0, r0, 0.7), [WHITE, RED][j % 2], seg=16)
prim('cyl', 'lh_gal', (LH.x, LH.y, 8.85), (1.25, 1.25, 0.12), DARK, seg=16)
prim('cyl', 'lh_lamp', (LH.x, LH.y, 9.6), (0.75, 0.75, 0.65), glow('lhlamp', hx('ffd9a0'), 1.3), coll=NOINK, seg=12)
prim('cone', 'lh_roof', (LH.x, LH.y, 10.75), (1.0, 1.0, 0.55), RED, seg=16)
lb = empty('lh_rot', (LH.x, LH.y, 9.6)); drv(lb, 'rotation_euler', 2, 'frame*0.12')
prim('box', 'lh_beam', (0.95, 0, 0), (0.25, 0.32, 0.38), glow('lhb', hx('fff0c8'), 1.6), coll=NOINK, parent=lb)
POOLS.append((LH.x, LH.y, 2.6, 2.6, 1.0))

# ---------------- Wishing Ferry photo spot (green and white boat-shaped set) ----------------
WF = Vector((9.0, 12.0, 0))
boxes_obj('wf', [(WF.x, WF.y, 0.5, 6.0, 2.4, 1.0, 0), (WF.x, WF.y, 1.6, 4.4, 2.0, 1.2, 1), (WF.x, WF.y, 2.3, 4.8, 2.4, 0.18, 0)], [FERRYG, WHITE])
for j in range(5): prim('box', f'wfw{j}', (WF.x - 1.6 + j * 0.8, WF.y - 1.02, 1.6), (0.25, 0.04, 0.3), WINW, coll=NOINK)
bulb_string('wf_bs', (WF.x - 3, WF.y - 1.25, 2.45), (WF.x + 3, WF.y - 1.25, 2.45), 10, sag=0.0, pool=0.4, wobble=False)

# ---------------- AIA Rethink Healthy Glass Cottage (glowing glass house) ----------------
GC = Vector((-15.0, 26.0, 0))
boxes_obj('gc', [(GC.x, GC.y, 1.6, 5.0, 4.0, 3.2, 0), (GC.x, GC.y, 0.08, 5.4, 4.4, 0.16, 1)], [glow('gcglass', hx('f6dca0'), 0.95), WOOD])
me = bpy.data.meshes.new('gc_roof'); bm = bmesh.new()
v = [bm.verts.new(c_) for c_ in ((-2.8, -2.3, 3.2), (2.8, -2.3, 3.2), (2.8, 2.3, 3.2), (-2.8, 2.3, 3.2), (-2.8, 0, 4.9), (2.8, 0, 4.9))]
for f_ in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)): bm.faces.new([v[i] for i in f_])
bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('gc_roof', me); ob.location = tuple(GC); INK.objects.link(ob); me.materials.append(WHITE)
for j in range(4): prim('box', f'gc_mul{j}', (GC.x - 1.9 + j * 1.27, GC.y - 2.02, 1.6), (0.05, 0.03, 1.6), WHITE)
POOLS.append((GC.x, GC.y - 2.5, 3.0, 2.0, 1.1))

# ---------------- Harbour of Light Walk: a tunnel of warm bulb arches ----------------
TU = Vector((-30.0, 6.0, 0)); NA = 12
for k in range(NA):
    x_ = TU.x + k * 1.4
    for j in range(15):
        a_ = math.pi * j / 14
        bb = prim('sph', f'tu{k}_{j}', (x_, TU.y + 2.3 * math.cos(a_), 2.9 * math.sin(a_) + 0.1), (0.07, 0.07, 0.07), BULBM, coll=NOINK, seg=6)
        drv(bb, 'scale', 0, f'0.07*(0.7+0.5*max(0,sin(frame*0.3-{k * 0.6:.2f})))'); drv(bb, 'scale', 1, f'0.07*(0.7+0.5*max(0,sin(frame*0.3-{k * 0.6:.2f})))')
        drv(bb, 'scale', 2, f'0.07*(0.7+0.5*max(0,sin(frame*0.3-{k * 0.6:.2f})))')
    for j in range(12):
        a0 = math.pi * j / 12; a1 = math.pi * (j + 1) / 12
        p0 = Vector((x_, TU.y + 2.25 * math.cos(a0), 2.85 * math.sin(a0))); p1 = Vector((x_, TU.y + 2.25 * math.cos(a1), 2.85 * math.sin(a1)))
        r_ = prim('cyl', f'tua{k}_{j}', tuple((p0 + p1) / 2), (0.035, 0.035, (p1 - p0).length / 2 + 0.02), STEELW, seg=5)
        r_.rotation_mode = 'QUATERNION'; r_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((p1 - p0).normalized())
    POOLS.append((x_, TU.y, 1.0, 2.0, 0.7))
prim('plane', 'tu_floor', (TU.x + 7.7, TU.y, 0.012), (8.6, 1.6, 1), PAVE, coll=GROUND)

# ---------------- outdoor waterfront stage: Saturday Rockin' Night band ----------------
SG = Vector((-36.0, 26.0, 0))
boxes_obj('stage', [(SG.x, SG.y, 0.6, 12, 6, 1.2, 0), (SG.x, SG.y + 3.0, 4.2, 12, 0.3, 6.0, 1), (SG.x - 6.1, SG.y, 3.6, 0.3, 6.0, 7.2, 2),
                    (SG.x + 6.1, SG.y, 3.6, 0.3, 6.0, 7.2, 2), (SG.x, SG.y, 7.3, 12.5, 6.4, 0.4, 2)], [DARK, NAVY, DARK])
ext_text('stage_zh', '西九聖誕', (SG.x, SG.y + 2.75, 5.6), 1.7, glow('signtxt', hx('f7e3a0'), 1.0), coll=NOINK)
ext_text('stage_en', 'WESTK CHRISTMAS', (SG.x, SG.y + 2.75, 3.95), 0.95, glow('signw', hx('f4f1ea'), 1.0), coll=NOINK)
for j in range(25): prim('sph', f'stg_b{j}', (SG.x - 6 + j * 0.5, SG.y - 3.25, 7.05), (0.09, 0.09, 0.09), BULBM, coll=NOINK, seg=6)
for sd_ in (-1, 1):
    boxes_obj(f'spk{sd_}', [(SG.x + sd_ * 7.3, SG.y - 1, 1.6, 1.2, 1.0, 3.2, 0)], [DARK])
    prim('cyl', f'spkc{sd_}', (SG.x + sd_ * 7.3, SG.y - 1.52, 2.2), (0.4, 0.4, 0.02), toon('cone', hx('55505a')), rot=(math.pi / 2, 0, 0), seg=14)
POOLS.append((SG.x, SG.y - 2.0, 6.0, 3.0, 1.0))
def guitar(nm, parent, col):
    g = empty(nm, (0.0, 0.16, 1.02), parent=parent); g.rotation_euler = (0, 0.9, 0)
    prim('sph', nm + '_body', (0, 0, -0.1), (0.2, 0.06, 0.25), toon(f'gt_{col}', hx(col)), seg=10, parent=g)
    prim('box', nm + '_neck', (0, 0, 0.32), (0.025, 0.02, 0.3), BROWN, parent=g)
    return g
band = []
for j, (x_, col, hair) in enumerate([(-3.2, 'c8443a', 'long'), (0.0, '2f4858', 'short'), (3.2, 'e9e4d8', 'cap')]):
    rr = random.Random(1300 + j)
    pm = person(f'band{j}', [hx('2c2c30'), hx('b9473f'), hx('3f5f8f')][j], hx('2c2c30'), walk=False, rr=rr, hair=hair, bag='', shadow=False, face=True)
    pm.location = (SG.x + x_, SG.y + 0.3, 1.2); pm.rotation_euler = (0, 0, math.pi)
    drv(pm, 'location', 2, f'1.2+0.05*abs(sin(frame*0.42+{j}))')
    band.append(pm)
    if j != 1:
        guitar(f'gtr{j}', pm, col)
        sh = bpy.data.objects[f'band{j}_sh1']; sh.animation_data_clear() if sh.animation_data else None
        drv(sh, 'rotation_euler', 0, f'0.7+0.25*sin(frame*0.9+{j})')
# singer with a mic stand
prim('cyl', 'mic', (SG.x, SG.y - 0.3, 1.95), (0.015, 0.015, 0.75), STEELW, seg=5)
sh = bpy.data.objects['band1_sh-1']; sh.animation_data_clear() if sh.animation_data else None
drv(sh, 'rotation_euler', 0, '2.4+0.3*sin(frame*0.2)')
# audience on picnic mats + standing, swaying
k = 0
for r_ in range(3):
    for c_ in range(7):
        rr = random.Random(1400 + k)
        x_ = SG.x - 7.5 + c_ * 2.5 + rr.uniform(-0.4, 0.4); y_ = SG.y - 7.5 - r_ * 2.6 + rr.uniform(-0.3, 0.3)
        if (r_ + c_) % 3 == 0:
            prim('box', f'mat{k}', (x_, y_ + 0.3, 0.02), (0.9, 0.7, 0.01), toon(f'mat{k % 4}', [hx('c8443a'), hx('e8b64a'), hx('3f6fa8'), hx('f0e2c4')][k % 4]))
            a = person(f'aud{k}', rr.choice(CLO), rr.choice(P['pants']), walk=False, sit=True, seat=0.1, rr=rr, shadow=False)
        else:
            a = person(f'aud{k}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, phase=k)
            drv(a, 'rotation_euler', 1, f'0.06*sin(frame*0.42+{k * 0.7:.2f})')
            if k % 4 == 1:
                for sd_ in (-1, 1):
                    sh = bpy.data.objects[f'aud{k}_sh{sd_}']; sh.animation_data_clear() if sh.animation_data else None
                    drv(sh, 'rotation_euler', 0, f'2.6+0.3*sin(frame*0.42+{k})'); sh.rotation_euler[1] = -sd_ * 0.3
        a.location.x = x_; a.location.y = y_; a.rotation_euler[2] = 0.0
        k += 1

# ---------------- WestK Christmas Market (Harbourside East Lawn): wooden huts facing a lane ----------------
STALLS = [('熱朱古力', 'HOT COCOA', RED), ('葡撻', 'EGG TARTS', YEL), ('雪糕', 'ICE CREAM', TEAL), ('聖誕禮物', 'GIFTS', BLUE),
          ('寵物小食', 'PET TREATS', toon('purp', hx('8a6ab0'))), ('越南小食', 'VIET FOOD', FERRYG), ('手作', 'CRAFTS', RED), ('啤酒', 'CRAFT BEER', GOLD)]
GOODS = [toon('g%d' % i, c) for i, c in enumerate(P['goods'])]
for k, (zh, en, col) in enumerate(STALLS):
    side = -1 if k % 2 == 0 else 1
    sx_ = 20.0 + (k // 2) * 6.0; sy_ = -5.0 + side * 3.6
    fy = -side       # the counter faces the lane
    hut = empty(f'hut{k}', (sx_, sy_, 0)); hut.rotation_euler = (0, 0, 0 if side < 0 else math.pi)
    boxes_obj(f'hutb{k}', [(0, -0.9, 1.4, 4.0, 0.15, 2.8, 0), (-1.95, 0, 1.4, 0.12, 2.0, 2.8, 0), (1.95, 0, 1.4, 0.12, 2.0, 2.8, 0),
                           (0, 0.8, 0.55, 3.9, 0.5, 1.1, 1), (0, 0.95, 2.95, 4.0, 0.12, 0.6, 2)], [WOOD, col, col]).parent = hut
    me = bpy.data.meshes.new(f'hutr{k}'); bm = bmesh.new()
    v = [bm.verts.new(c_) for c_ in ((-2.3, -1.2, 2.8), (2.3, -1.2, 2.8), (2.3, 1.5, 2.8), (-2.3, 1.5, 2.8), (-2.3, 0.15, 3.9), (2.3, 0.15, 3.9))]
    for f_ in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)): bm.faces.new([v[i] for i in f_])
    bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(f'hutr{k}', me); INK.objects.link(ob); me.materials.append(WHITE); ob.parent = hut
    t1 = ext_text(f'hut_zh{k}', zh, (0, 1.03, 3.08), 0.32, WHITE); t1.parent = hut; t1.rotation_euler = (math.radians(90), 0, math.pi)
    t2 = ext_text(f'hut_en{k}', en, (0, 1.03, 2.78), 0.2, WHITE); t2.parent = hut; t2.rotation_euler = (math.radians(90), 0, math.pi)
    for j in range(9):
        b_ = prim('sph', f'hut_b{k}_{j}', (-2.0 + j * 0.5, 1.55, 2.72), (0.07, 0.07, 0.08), BULBM, coll=NOINK, seg=6, parent=hut)
    for j in range(6):
        prim('box', f'good{k}_{j}', (-1.5 + j * 0.6, 0.75, 1.18), (0.18, 0.18, 0.08 + 0.05 * (j % 2)), GOODS[(k + j) % len(GOODS)], parent=hut)
    prim('box', f'hut_win{k}', (0, 0.6, 1.9), (1.6, 0.03, 0.5), WINW, coll=NOINK, parent=hut)
    POOLS.append((sx_, sy_ - side * 1.8, 2.0, 1.4, 0.95))
    rr = random.Random(950 + k)
    v_ = person(f'vend{k}', rr.choice([hx('f0e6d0'), hx('c8443a'), hx('2f4858')]), P['pants'][0], walk=False, rr=rr, bag='', phase=k, shadow=False)
    v_.parent = hut; v_.location = (rr.uniform(-0.8, 0.8), 0.1, 0); v_.rotation_euler = (0, 0, 0)
    # a customer at the counter
    if k % 3 != 2:
        c = person(f'cust{k}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, phase=k + 2)
        c.parent = hut; c.location = (rr.uniform(-1.0, 1.0), 1.75, 0); c.rotation_euler = (0, 0, math.pi)
# bulb strings zig-zag over the market lane
for k in range(5):
    x_ = 18.0 + k * 6.0
    pole(f'mp{k}a', x_, -9.6); pole(f'mp{k}b', x_, -0.4)
    bulb_string(f'mbs{k}', (x_, -9.6, 5.4), (x_, -0.4, 5.4), 12, sag=0.7)
    if k < 4: bulb_string(f'mbz{k}', (x_, -9.6, 5.4), (x_ + 6, -0.4, 5.4), 14, sag=0.9)
# market arch sign
for sd_ in (-1, 1): prim('cyl', f'ma_p{sd_}', (15.5, -5 + sd_ * 2.6, 2.3), (0.12, 0.12, 2.3), WOOD, seg=8)
boxes_obj('ma_board', [(15.5, -5, 4.8, 0.3, 6.0, 1.1, 0)], [toon('maboard', hx('2f5d3a'))])
t_ = ext_text('ma_zh', '西九聖誕市集', (15.25, -5, 5.02), 0.72, glow('signtxt', hx('f7e3a0'), 1.0), coll=NOINK); t_.rotation_euler = (math.radians(90), 0, -math.pi / 2)
t_ = ext_text('ma_en', 'CHRISTMAS MARKET', (15.25, -5, 4.5), 0.42, glow('signw', hx('f4f1ea'), 1.0), coll=NOINK); t_.rotation_euler = (math.radians(90), 0, -math.pi / 2)
for j in range(13): prim('sph', f'ma_b{j}', (15.3, -8 + j * 0.5, 5.45), (0.08, 0.08, 0.08), BULBM, coll=NOINK, seg=6)

# ---------------- lamp posts along the promenade ----------------
for k, x_ in enumerate(range(-50, 51, 10)):
    prim('cyl', f'lp{k}', (x_, 38.0, 2.2), (0.08, 0.08, 2.2), DARK, seg=6)
    prim('sph', f'lpb{k}', (x_, 38.0, 4.5), (0.28, 0.28, 0.28), BULBM, coll=NOINK, seg=8)
    POOLS.append((x_, 38.0, 2.0, 2.0, 0.8))

# ---------------- crowds in motion ----------------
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
# promenade strollers both ways
for i, (y, x0, d, sp, kid) in enumerate([(39.2, -40, 1, 1.0, False), (40.4, 20, -1, 0.95, False), (41.6, -5, 1, 1.05, True), (39.8, 35, -1, 0.9, False),
                                         (42.2, -25, 1, 0.95, False), (40.9, 5, -1, 1.0, False), (38.6, 12, 1, 0.9, False), (41.2, -48, -1, 1.0, False)]):
    x_walker(i, y, x0, d, sp, -55.0, 55.0, kid=kid)
# market lane, both ways, some carrying bags
for i, (y, x0, d, sp, kid) in enumerate([(-5.6, 16, 1, 0.85, False), (-4.4, 44, -1, 0.8, False), (-5.0, 30, 1, 0.9, True), (-4.0, 22, -1, 0.85, False),
                                         (-6.0, 38, -1, 0.8, False), (-4.8, 26, 1, 0.9, False), (-5.4, 40, 1, 0.85, False), (-4.2, 34, -1, 0.8, False)]):
    xw = x_walker(20 + i, y, x0, d, sp, 12.0, 48.0, kid=kid)
    if i % 3 == 1: carrier(f'xw{20 + i}', random.Random(i))
# lawn crossers round the tree and through the light tunnel
for i, (y, x0, d, sp) in enumerate([(9.5, -10, 1, 1.0), (10.6, 10, -1, 0.95), (13.2, -20, 1, 0.9), (30.5, 0, -1, 1.0), (33.0, -30, 1, 0.9)]):
    x_walker(40 + i, y, x0, d, sp, -30.0, 30.0)
for i, (y, x0, d, sp, kid) in enumerate([(5.4, -31, 1, 0.7, False), (6.6, -26, 1, 0.7, True), (6.0, -20, -1, 0.75, False), (5.2, -16, 1, 0.65, False), (6.8, -29, -1, 0.7, False)]):
    x_walker(50 + i, y, x0, d, sp, -33.0, -13.0, kid=kid)
for x, y0, d in [(4.0, -20, 1), (-4.5, -2, 1), (6.5, 0, -1), (-2.0, -30, 1)]:
    line_walker(int(x * 10) + 100, x, y0, d, 1.0, -40.0, 14.0)
# photo takers round the tree: a couple posing, a friend with a phone
pose = [(-2.4, 15.2, 0.2, 'long'), (-1.6, 15.1, -0.2, 'short'), (2.6, 15.6, 0.5, 'bun')]
for j, (x_, y_, r_, hair) in enumerate(pose):
    rr = random.Random(1500 + j)
    p = person(f'pose{j}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, hair=hair, phase=j, face=True)
    p.location = (x_, y_, 0); p.rotation_euler = (0, 0, math.pi + r_)
    if j == 1:
        sh = bpy.data.objects['pose1_sh1']; sh.animation_data_clear() if sh.animation_data else None
        drv(sh, 'rotation_euler', 0, '2.7+0.15*sin(frame*0.3)')            # waving / peace sign
for j, (x_, y_) in enumerate([(-2.0, 11.2), (3.2, 11.6)]):
    rr = random.Random(1600 + j)
    p = person(f'snap{j}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, phase=j + 3)
    p.location = (x_, y_, 0); p.rotation_euler = (0, 0, 0.0); phone(f'snap{j}')
    bpy.data.objects[f'snap{j}_sh1'].rotation_euler = (1.45, 0, 0.2); bpy.data.objects[f'snap{j}_el1'].rotation_euler = (0.3, 0, 0)
    bpy.data.objects[f'snap{j}_hd'].rotation_euler = (-0.05, 0, 0)
# family ringing the wishing bell
for j, (x_, y_, s_) in enumerate([(-9.4, 13.6, 1.0), (-8.0, 13.5, 0.62), (-7.2, 13.9, 0.98)]):
    rr = random.Random(1700 + j)
    p = person(f'fam{j}', rr.choice(CLO), rr.choice(P['pants']), walk=False, scale=s_, rr=rr, phase=j, bag='' if s_ < 1 else None)
    p.location = (x_, y_, 0); p.rotation_euler = (0, 0, 0.0)
    if s_ < 1:
        bpy.data.objects[f'fam{j}_hd'].scale = (1.3, 1.3, 1.3)
        sh = bpy.data.objects[f'fam{j}_sh1']; sh.animation_data_clear() if sh.animation_data else None
        drv(sh, 'rotation_euler', 0, '2.5+0.4*sin(frame*0.3)')
# picnic groups on the lawn
for g_, (gx, gy) in enumerate([(-20, 16), (22, 18), (28, 10), (-24, -12), (6, -16)]):
    prim('box', f'pmat{g_}', (gx, gy, 0.02), (1.2, 0.9, 0.01), toon(f'mat{g_ % 4}', [hx('c8443a'), hx('e8b64a'), hx('3f6fa8'), hx('f0e2c4')][g_ % 4]))
    for j in range(3):
        rr = random.Random(1800 + g_ * 5 + j)
        a_ = 2 * math.pi * j / 3
        p = person(f'pic{g_}_{j}', rr.choice(CLO), rr.choice(P['pants']), walk=False, sit=True, seat=0.1, rr=rr, shadow=False, phase=j)
        p.location.x = gx + 0.8 * math.cos(a_); p.location.y = gy + 0.6 * math.sin(a_); p.rotation_euler = (0, 0, a_ + math.pi / 2)
    prim('cyl', f'pcup{g_}', (gx, gy, 0.1), (0.05, 0.05, 0.08), WHITE, seg=6)

# ---------------- cameras (15 fps plate, 248 frames) ----------------
C1 = cam('S1', [(0, (9.0, -1.5, 3.4), (-1.0, 26.0, 7.0)), (43, (7.6, 0.8, 3.3), (-1.0, 26.0, 7.0))], lens=20)          # dusk lawn: tree, harbour, island skyline
C2 = cam('S2', [(44, (-4.6, 6.0, 1.6), (0.0, 22.0, 6.5)), (101, (-1.0, 5.4, 1.6), (0.0, 22.0, 6.8))], lens=22)               # under the 12 m tree, bell, photo takers
C3 = cam('S3', [(102, (6.0, -4.7, 1.75), (40.0, -5.2, 2.6)), (162, (10.5, -4.8, 1.75), (44.0, -5.2, 2.6))], lens=22)       # market lane
C4 = cam('S4', [(163, (-36.0, 4.0, 2.2), (-36.0, 26.0, 3.8)), (209, (-34.8, 6.0, 2.1), (-36.0, 26.0, 3.8))], lens=24)       # stage: rock night crowd
C5 = cam('S5', [(210, (-35.5, 6.0, 1.6), (-12.0, 6.0, 1.6)), (247, (-33.5, 6.0, 1.6), (-12.0, 6.0, 1.7))], lens=20)          # inside the Harbour of Light Walk
for f, c in ((0, C1), (44, C2), (102, C3), (163, C4), (210, C5)):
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
sc.frame_end = 247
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

sc.frame_end = 247
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

