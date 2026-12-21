# Merry Balloon Park at Kai Tak Sports Park (East Village), sketch-motion ink look (Temple Street v6 method) - winter daytime. HK Unlocked, Blender 4.2
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1712)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; FEND = 514; sc.frame_end = FEND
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
e.elements[0].position = 0.0; e.elements[0].color = (0.97, 0.90, 0.78, 1)
e.elements[1].position = 1.0; e.elements[1].color = (0.38, 0.60, 0.86, 1)
m = e.elements.new(0.16); m.color = (0.80, 0.87, 0.92, 1)
m = e.elements.new(0.42); m.color = (0.56, 0.72, 0.90, 1)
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
# ---------------- cameras (15 fps plate, 360 frames) ----------------
# ---------------- materials for the balloon park ----------------
WHITE = toon('white', hx('f4f1ea')); RED = toon('red', hx('d0453a')); YEL = toon('yel', hx('f2c14a')); TEAL = toon('teal', hx('3f9f98'))
BLUE = toon('blue', hx('3f6fa8')); PINK = toon('pink', hx('e8798a')); PURP = toon('purp', hx('8a6ab0')); DARK = toon('dark', hx('3a3640'))
STEELW = toon('steelw', hx('dfe3e6')); GLASS = toon('glass', hx('9fc0d4')); CREAM = toon('cream', hx('f0e2c4')); BROWN = toon('brown', hx('8a5a3c'))
GOLD = toon('gold', hx('d9a441')); NAVY = toon('navy', hx('2c3e66')); BOARDW = toon('boardw', hx('f7f1e3'), mottle=0.02)
INKT = toon('inkt', hx('2a2430'), mottle=0.0); REDT = toon('redt', hx('b8322a'), mottle=0.0); GREEN = toon('green', hx('3f8a55'))
SEA = toon('sea', hx('6f9cc4'), mottle=0.12); TOWER = [toon('tw%d' % i, c) for i, c in enumerate((hx('c9cfd8'), hx('d8d2c6'), hx('b8c2cf'), hx('e2dccf'), hx('c2c8c0')))]
BULBM = glow('bulb', BULB, 1.0); ORANGE = toon('orange', hx('e88a3a')); HONEY = toon('honey', hx('d9a15a')); TMA = toon('tma', hx('923011'), mottle=0.0)
SILVER = toon('silver', hx('b9c0c8')); ROPE = toon('rope', hx('6a5a4a'))
PLUSHC = [hx('f2c14a'), hx('e8798a'), hx('8fb2d8'), hx('b07ab0'), hx('f4f1ea'), hx('7aa66a'), hx('e3a83a'), hx('c99a78')]
def seg(nm, a, b, r, mat, parent=None, coll=INK):
    a, b = Vector(a), Vector(b); d_ = b - a
    o_ = prim('cyl', nm, tuple((a + b) / 2), (r, r, d_.length / 2), mat, seg=5, parent=parent, coll=coll)
    o_.rotation_mode = 'QUATERNION'; o_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d_.normalized())
    return o_

# ---------------- ground: Kai Tak paving, Kowloon Bay to the west, Kai Tak Stadium to the north ----------------
PAVE = ground_mat('pave', hx('cfc6b6'), slab=(1.0, 1.0))
prim('plane', 'ground', (0, -5, 0), (60, 55, 1), PAVE, coll=GROUND)
prim('plane', 'far', (80, 160, -0.02), (140, 110, 1), toon('farpave', hx('cbc3b2'), mottle=0.05), coll=GROUND)
prim('plane', 'lawn', (0, 75, 0.01), (40, 20, 1), toon('lawn', hx('8fb07a'), mottle=0.1), coll=GROUND)
prim('plane', 'sea', (-370, 60, -0.4), (310, 400, 1), SEA, coll=INK)
boxes_obj('seawall', [(-60.4, 0, 0.0, 0.8, 300, 1.0, 0)], [toon('wall0', hx('b8b0a0'))])
boxes_obj('rail', [(-60.2, y, 1.0, 0.06, 0.06, 1.0, 0) for y in range(-60, 140, 2)] + [(-60.2, 40, 1.5, 0.06, 200, 0.06, 0)], [DARK])
rs = random.Random(77); bx = []
y = -200.0
while y < 300:      # skyline across the water (west)
    w_ = rs.uniform(10, 24); h_ = rs.uniform(20, 70)
    bx.append((rs.uniform(-330, -300), y, h_ / 2, 14, w_, h_, rs.randrange(5))); y += w_ + rs.uniform(1, 8)
x = -300.0
while x < 340:      # Kowloon behind the stadium (north)
    w_ = rs.uniform(10, 26); h_ = rs.uniform(25, 80)
    bx.append((x, rs.uniform(300, 330), h_ / 2, w_, 14, h_, rs.randrange(5))); x += w_ + rs.uniform(1, 8)
boxes_obj('kowloon', bx, TOWER)
prim('sph', 'hills', (0, 560, -40), (520, 60, 120), toon('hill', hx('7d9a86'), mottle=0.04), seg=24)
prim('sph', 'lionrock', (-60, 540, 40), (90, 40, 70), toon('hill2', hx('6f8c7a'), mottle=0.05), seg=16)

# ---------------- Kai Tak Stadium behind the park (generic: white drum, silver fins, domed roof) ----------------
SX, SY, SR = 0.0, 120.0, 44.0
prim('cyl', 'st_wall', (SX, SY, 14), (SR, SR, 14), STEELW, seg=48)
fins = []
for i in range(64):
    a_ = 2 * math.pi * i / 64
    fins.append((SX + (SR + 0.7) * math.cos(a_), SY + (SR + 0.7) * math.sin(a_), 14.5, 0.5, 1.4, 29, 0, a_))
boxes_obj('st_fins', fins, [SILVER])
prim('cyl', 'st_ring', (SX, SY, 29.4), (SR + 2.5, SR + 2.5, 0.9), WHITE, seg=48)
prim('sph', 'st_dome', (SX, SY, 29.0), (SR + 1.5, SR + 1.5, 9.0), toon('dome', hx('eef0f2')), seg=32)
boxes_obj('st_base', [(SX, SY - SR - 1.5, 2.0, 30, 3, 4, 0)], [GLASS])

# ---------------- entrance arch with painted name board (text only) ----------------
AY = -18.0
for sd_ in (-1, 1):
    for j in range(7):
        prim('cyl', f'arch_p{sd_}_{j}', (sd_ * 7.2, AY, 0.5 + j), (0.7, 0.7, 0.5), [RED, WHITE][j % 2], seg=12)
    prim('sph', f'arch_ball{sd_}', (sd_ * 7.2, AY, 7.4), (0.9, 0.9, 0.9), GOLD, seg=12)
boxes_obj('arch_board', [(0, AY, 8.2, 15.0, 0.5, 2.8, 0), (0, AY, 9.85, 6.0, 0.5, 0.7, 1)], [GREEN, RED])
ext_text('arch_zh', '大型IP氣球市集', (0, AY - 0.27, 8.85), 1.05, toon('archtxt', hx('f7e3a0'), mottle=0.0))
ext_text('arch_en', 'MERRY BALLOON PARK', (0, AY - 0.27, 7.55), 0.8, WHITE)
for i in range(19):
    x_ = -7.4 + i * 14.8 / 18
    for z_ in (6.75, 9.65):
        prim('sph', f'arch_bl{i}_{z_}', (x_, AY - 0.3, z_), (0.09, 0.09, 0.09), BULBM, coll=NOINK, seg=6)
GX = [-5.4, -3.6, -1.8, 0.0, 1.8, 3.6, 5.4]
for i, gx in enumerate(GX):
    boxes_obj(f'gate{i}', [(gx, AY + 0.4, 0.5, 0.35, 1.4, 1.0, 0), (gx, AY + 0.4, 1.02, 0.4, 1.5, 0.06, 1)], [STEELW, DARK])
    if i < len(GX) - 1:
        arm = empty(f'gate_armE{i}', (gx + 0.2, AY + 0.4, 0.85))
        prim('cyl', f'gate_arm{i}', (0.35, 0, 0), (0.025, 0.025, 0.35), STEELW, rot=(0, math.pi / 2, 0), parent=arm, seg=5)
        drv(arm, 'rotation_euler', 1, f'0.6*max(0,sin(frame*0.11+{i * 1.7:.2f}))')
for sd_ in (-1, 1):
    pan = [(sd_ * (8.2 + j * 2.2), AY, 1.1, 2.15, 0.2, 2.2, j % 4) for j in range(14)]
    boxes_obj(f'hoard{sd_}', pan, [RED, GREEN, WHITE, GOLD])
# opening-hours board right of the arch
HB = Vector((9.6, AY - 1.4, 0))
for sd_ in (-1, 1): prim('cyl', f'hb_leg{sd_}', (HB.x + sd_ * 0.9, HB.y, 0.9), (0.05, 0.05, 0.9), DARK, seg=6)
prim('box', 'hb_board', (HB.x, HB.y, 2.2), (1.05, 0.04, 0.8), BOARDW)
ext_text('hb_t', '10:00 - 20:00', (HB.x, HB.y - 0.05, 2.55), 0.3, INKT)
ext_text('hb_d', '至12月27日', (HB.x, HB.y - 0.05, 2.1), 0.26, REDT)
ext_text('hb_e', 'until 27 Dec', (HB.x, HB.y - 0.05, 1.72), 0.22, INKT)
# Christmas tree left of the arch (generic)
for j, (r_, z_) in enumerate(((2.2, 1.4), (1.7, 3.0), (1.2, 4.5), (0.7, 5.8))):
    prim('cone', f'xt{j}', (-10.8, AY - 1.0, z_), (r_, r_, 1.2), GREEN, seg=12)
prim('sph', 'xt_star', (-10.8, AY - 1.0, 7.1), (0.35, 0.15, 0.35), GOLD, seg=8)
for j in range(14):
    a_ = j * 2.4; z_ = 0.8 + j * 0.38; r_ = 2.2 - j * 0.13
    prim('sph', f'xt_orn{j}', (-10.8 + r_ * math.cos(a_), AY - 1.0 + r_ * math.sin(a_), z_), (0.14, 0.14, 0.14), [RED, GOLD, BLUE, WHITE][j % 4], seg=6)

# ---------------- ticket office outside the arch (west), painted price board ----------------
TO = Vector((-12.5, -25.0, 0))
boxes_obj('tkt_booth', [(TO.x, TO.y, 1.5, 6.0, 2.6, 3.0, 0), (TO.x, TO.y - 0.1, 3.25, 6.6, 3.2, 0.5, 1),
                        (TO.x, TO.y - 1.32, 1.05, 6.0, 0.1, 0.25, 2)], [CREAM, RED, BROWN])
for j in range(3):
    prim('box', f'tkt_win{j}', (TO.x - 2 + j * 2, TO.y - 1.33, 1.75), (0.75, 0.04, 0.55), toon('tktwin', hx('cfe2ea'), mottle=0.02), coll=NOINK)
ext_text('tkt_t', '售票處 TICKETS', (TO.x, TO.y - 1.75, 3.25), 0.42, WHITE)
PB = Vector((TO.x + 4.6, TO.y - 1.6, 0))
for sd_ in (-1, 1): prim('cyl', f'pb_leg{sd_}', (PB.x + sd_ * 1.05, PB.y, 0.9), (0.05, 0.05, 0.9), DARK, seg=6)
prim('box', 'pb_board', (PB.x, PB.y, 2.25), (1.2, 0.04, 0.95), BOARDW)
ext_text('pb_h', '市集門票 MARKET TICKET', (PB.x, PB.y - 0.05, 2.95), 0.17, INKT)
ext_text('pb_g', '一般 General  $60', (PB.x, PB.y - 0.05, 2.5), 0.28, INKT)
ext_text('pb_o', '小童 Kids 3-11  $40', (PB.x, PB.y - 0.05, 2.05), 0.25, REDT)
ext_text('pb_n', '+$8 手續費 fee', (PB.x, PB.y - 0.05, 1.62), 0.17, INKT)

# ---------------- giant balloons (generic characters, our own designs), tethered and bobbing ----------------
def balloon(nm, kind, loc, s, ph):
    rt = empty(nm, (loc[0], loc[1], 0))
    b_ = empty(nm + '_b', (0, 0, loc[2]), parent=rt)
    drv(b_, 'location', 2, f'{loc[2]:.2f}+0.35*sin(frame*0.06+{ph:.2f})')
    drv(b_, 'rotation_euler', 2, f'0.05*sin(frame*0.04+{ph:.2f})'); drv(b_, 'rotation_euler', 1, f'0.03*sin(frame*0.05+{ph + 1:.2f})')
    if kind in ('bear', 'cat', 'penguin'):
        body, belly, ear = {'bear': (HONEY, CREAM, HONEY), 'cat': (WHITE, toon('catb', hx('f6e6e0')), PINK), 'penguin': (NAVY, WHITE, NAVY)}[kind]
        prim('sph', nm + '_body', (0, 0, 1.1 * s), (0.95 * s, 0.85 * s, 1.1 * s), body, seg=20, parent=b_)
        prim('sph', nm + '_belly', (0, -0.42 * s, 1.0 * s), (0.62 * s, 0.5 * s, 0.75 * s), belly, seg=16, parent=b_)
        prim('sph', nm + '_head', (0, 0, 2.55 * s), (0.78 * s, 0.72 * s, 0.7 * s), body, seg=20, parent=b_)
        for sd_ in (-1, 1):
            if kind == 'bear':
                prim('sph', nm + f'_ear{sd_}', (sd_ * 0.55 * s, 0, 3.15 * s), (0.24 * s, 0.14 * s, 0.24 * s), ear, seg=10, parent=b_)
            elif kind == 'cat':
                prim('cone', nm + f'_ear{sd_}', (sd_ * 0.45 * s, 0, 3.2 * s), (0.22 * s, 0.14 * s, 0.25 * s), ear, seg=8, parent=b_)
            prim('sph', nm + f'_arm{sd_}', (sd_ * 0.95 * s, -0.1 * s, 1.35 * s), (0.25 * s, 0.25 * s, 0.55 * s), body, seg=10, parent=b_, rot=(0, sd_ * 0.5, 0))
            prim('sph', nm + f'_foot{sd_}', (sd_ * 0.45 * s, -0.25 * s, 0.12 * s), (0.3 * s, 0.4 * s, 0.18 * s), ORANGE if kind == 'penguin' else belly, seg=10, parent=b_)
            prim('sph', nm + f'_eye{sd_}', (sd_ * 0.25 * s, -0.64 * s, 2.68 * s), (0.08 * s, 0.04 * s, 0.1 * s), INKT, seg=8, parent=b_)
        if kind == 'penguin':
            prim('cone', nm + '_beak', (0, -0.78 * s, 2.45 * s), (0.14 * s, 0.14 * s, 0.2 * s), ORANGE, seg=8, parent=b_, rot=(math.pi / 2, 0, 0))
            prim('cyl', nm + '_scarf', (0, 0, 1.98 * s), (0.75 * s, 0.68 * s, 0.1 * s), RED, seg=16, parent=b_)
        else:
            prim('sph', nm + '_muzzle', (0, -0.6 * s, 2.4 * s), (0.3 * s, 0.18 * s, 0.22 * s), CREAM if kind == 'bear' else WHITE, seg=10, parent=b_)
            prim('sph', nm + '_nose', (0, -0.76 * s, 2.47 * s), (0.08 * s, 0.05 * s, 0.06 * s), INKT, seg=8, parent=b_)
            prim('cyl', nm + '_scarf', (0, 0, 1.98 * s), (0.75 * s, 0.68 * s, 0.1 * s), RED if kind == 'bear' else TEAL, seg=16, parent=b_)
        top = 1.8 * s
    elif kind == 'snowman':
        prim('sph', nm + '_low', (0, 0, 0.95 * s), (0.95 * s, 0.95 * s, 0.95 * s), WHITE, seg=20, parent=b_)
        prim('sph', nm + '_up', (0, 0, 2.3 * s), (0.65 * s, 0.65 * s, 0.65 * s), WHITE, seg=20, parent=b_)
        prim('cone', nm + '_nose', (0, -0.8 * s, 2.3 * s), (0.08 * s, 0.08 * s, 0.25 * s), ORANGE, seg=8, parent=b_, rot=(math.pi / 2, 0, 0))
        prim('cyl', nm + '_hat', (0, 0, 3.15 * s), (0.42 * s, 0.42 * s, 0.32 * s), DARK, seg=14, parent=b_)
        prim('cyl', nm + '_brim', (0, 0, 2.85 * s), (0.62 * s, 0.62 * s, 0.04 * s), DARK, seg=14, parent=b_)
        prim('cyl', nm + '_scarf', (0, 0, 1.72 * s), (0.62 * s, 0.62 * s, 0.1 * s), RED, seg=16, parent=b_)
        for sd_ in (-1, 1):
            prim('sph', nm + f'_eye{sd_}', (sd_ * 0.2 * s, -0.6 * s, 2.45 * s), (0.07 * s, 0.04 * s, 0.07 * s), INKT, seg=8, parent=b_)
        top = 1.5 * s
    elif kind == 'gift':
        prim('box', nm + '_box', (0, 0, 1.0 * s), (1.0 * s, 1.0 * s, 1.0 * s), PURP, parent=b_)
        prim('box', nm + '_rb1', (0, 0, 1.0 * s), (0.18 * s, 1.03 * s, 1.03 * s), GOLD, parent=b_)
        prim('box', nm + '_rb2', (0, 0, 1.0 * s), (1.03 * s, 0.18 * s, 1.03 * s), GOLD, parent=b_)
        for sd_ in (-1, 1):
            prim('sph', nm + f'_bow{sd_}', (sd_ * 0.35 * s, 0, 2.2 * s), (0.4 * s, 0.18 * s, 0.25 * s), GOLD, seg=10, parent=b_, rot=(0, sd_ * 0.5, 0))
        top = 1.0 * s
    else:   # star
        me = bpy.data.meshes.new(nm + '_star'); bm = bmesh.new()
        vs = [bm.verts.new(((1.2 if i % 2 == 0 else 0.5) * s * math.cos(math.pi / 2 + i * math.pi / 5), 0, (1.2 if i % 2 == 0 else 0.5) * s * math.sin(math.pi / 2 + i * math.pi / 5) + 1.3 * s)) for i in range(10)]
        bm.faces.new(vs); bm.to_mesh(me); bm.free()
        st_ = bpy.data.objects.new(nm + '_star', me); INK.objects.link(st_); me.materials.append(YEL); st_.parent = b_
        st_.modifiers.new('s', 'SOLIDIFY').thickness = 0.7 * s
        for sd_ in (-1, 1):
            prim('sph', nm + f'_eye{sd_}', (sd_ * 0.2 * s, -0.42 * s, 1.45 * s), (0.07 * s, 0.04 * s, 0.1 * s), INKT, seg=8, parent=b_)
        top = 1.0 * s
    # four tether ropes to sandbag blocks
    for j, (ax, ay) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        g_ = (ax * 1.6 * s, ay * 1.6 * s, 0.3)
        prim('box', nm + f'_bag{j}', g_, (0.45, 0.45, 0.3), toon('sandbag', hx('8a7a5a')), parent=rt)
        seg(nm + f'_rope{j}', g_, (ax * 0.55 * s, ay * 0.5 * s, loc[2] + top), 0.03, ROPE, parent=rt)
    return rt
balloon('bal_bear', 'bear', (-12.0, 27.0, 1.0), 5.0, 0.0)
balloon('bal_cat', 'cat', (13.0, 31.0, 1.0), 4.5, 1.7)
balloon('bal_star', 'star', (0.5, 42.0, 9.0), 4.0, 3.1)
balloon('bal_snow', 'snowman', (-25.0, 30.0, 1.0), 3.6, 4.2)
balloon('bal_gift', 'gift', (26.0, 20.0, 1.0), 3.0, 5.0)

# ---------------- Christmas bounce house + 7 m giant slide ----------------
BH = Vector((13.0, -4.0, 0))
boxes_obj('bh_floor', [(BH.x, BH.y, 0.4, 7.0, 6.0, 0.8, 0)], [RED])
bw = []
for sd_ in (-1, 1):
    bw.append((BH.x + sd_ * 3.3, BH.y, 1.8, 0.5, 6.0, 2.0, 1))
bw += [(BH.x, BH.y + 2.8, 1.8, 7.0, 0.5, 2.0, 1), (BH.x - 2.4, BH.y - 2.8, 1.5, 2.2, 0.5, 1.4, 2), (BH.x + 2.4, BH.y - 2.8, 1.5, 2.2, 0.5, 1.4, 2)]
boxes_obj('bh_walls', bw, [RED, GREEN, WHITE])
for j, (cx, cy) in enumerate(((-3.3, -2.8), (3.3, -2.8), (-3.3, 2.8), (3.3, 2.8))):
    prim('cyl', f'bh_post{j}', (BH.x + cx, BH.y + cy, 2.2), (0.55, 0.55, 2.2), WHITE, seg=12)
    prim('cone', f'bh_hat{j}', (BH.x + cx, BH.y + cy, 5.0), (0.6, 0.6, 0.7), RED, seg=12)
    prim('sph', f'bh_pom{j}', (BH.x + cx, BH.y + cy, 5.75), (0.22, 0.22, 0.22), WHITE, seg=8)
boxes_obj('bh_arch', [(BH.x, BH.y + 2.8, 4.1, 4.0, 0.5, 1.2, 0)], [GREEN])
ext_text('bh_t', '聖誕彈床 BOUNCE', (BH.x, BH.y + 2.5, 4.1), 0.42, WHITE)
for k_ in range(3):
    rr = random.Random(1500 + k_)
    kb = person(f'bk{k_}', rr.choice(CLO), rr.choice(P['pants']), scale=0.62, walk=False, rr=rr, hair=rr.choice(['short', 'pony']), bag='', shadow=False)
    bpy.data.objects[f'bk{k_}_hd'].scale = (1.3, 1.3, 1.3)
    kb.location = (BH.x - 1.8 + k_ * 1.8, BH.y - 0.4 + (k_ % 2) * 0.8, 0.8)
    drv(kb, 'location', 2, f'0.8+0.65*abs(sin(frame*0.22+{k_ * 1.1:.2f}))')
    kb.rotation_euler = (0, 0, math.pi + (k_ - 1) * 0.4)
    for sd_ in (-1, 1):
        sh = bpy.data.objects[f'bk{k_}_sh{sd_}']; sh.animation_data_clear() if sh.animation_data else None
        drv(sh, 'rotation_euler', 0, f'2.2+0.6*sin(frame*0.22+{k_ * 1.1 + sd_:.2f})')
SL = Vector((23.0, -2.0, 0)); SH_ = 7.0
boxes_obj('sl_tower', [(SL.x, SL.y, SH_ / 2, 3.2, 3.2, SH_, 0), (SL.x, SL.y, SH_ + 0.6, 3.4, 3.4, 1.2, 1)], [GREEN, RED])
L_ = math.hypot(10.5, SH_ - 0.8); a_ = math.atan2(SH_ - 0.8, 10.5)
boxes_obj('sl_lane', [(0, 0, 0, 2.6, L_, 0.35, 0), (-1.35, 0, 0.45, 0.4, L_, 0.9, 1), (1.35, 0, 0.45, 0.4, L_, 0.9, 1)], [YEL, RED],
          loc=(SL.x, SL.y - 1.6 - 10.5 / 2, 0.8 + (SH_ - 0.8) / 2)).rotation_euler = (a_, 0, 0)
ext_text('sl_t', '7米滑梯 7 m SLIDE', (SL.x, SL.y - 1.65, SH_ + 0.6), 0.36, WHITE)
for k_ in range(2):
    rr = random.Random(1600 + k_)
    e_ = empty(f'slk{k_}')
    t_ = f'((frame*0.018+{k_ * 0.5})%1)'
    drv(e_, 'location', 0, f'{SL.x:.2f}'); drv(e_, 'location', 1, f'{SL.y - 1.6:.2f}-10.5*{t_}')
    drv(e_, 'location', 2, f'{SH_ + 0.25:.2f}-{SH_ - 0.8:.2f}*{t_}')
    e_.rotation_euler = (a_, 0, math.pi)
    sk_ = person(f'slkid{k_}', rr.choice(CLO), rr.choice(P['pants']), scale=0.62, walk=False, sit=True, seat=0.0, rr=rr, bag='', shadow=False)
    sk_.parent = e_; bpy.data.objects[f'slkid{k_}_hd'].scale = (1.3, 1.3, 1.3)
    for sd_ in (-1, 1):
        sh = bpy.data.objects[f'slkid{k_}_sh{sd_}']; sh.animation_data_clear() if sh.animation_data else None
        sh.rotation_euler = (2.6, -sd_ * 0.3, 0)

# ---------------- game booths with prize plush (row facing the arch) ----------------
BOOTHS = [('套圈', 'RING TOSS', RED), ('釣魚', 'FISHING', BLUE), ('投籃', 'HOOPS', TEAL), ('擲波', 'BALL TOSS', PURP)]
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
    for j in range(8):
        prim('box', f'awn{k}_{j}', (bx0 - 1.75 + j * 0.5, BY - 0.6, 3.25), (0.25, 0.9, 0.04), [WHITE, col][j % 2], rot=(-0.35, 0, 0))
    ext_text(f'booth_zh{k}', zh, (bx0, BY - 1.35, 3.72), 0.36, WHITE)
    ext_text(f'booth_en{k}', en, (bx0, BY - 1.35, 3.33), 0.22, WHITE)
    for r_ in range(3):
        prim('box', f'shelf{k}_{r_}', (bx0, BY + 0.95, 1.1 + r_ * 0.7), (3.5, 0.35, 0.04), BROWN)
        for c_ in range(6):
            plush(f'pl{k}_{r_}_{c_}', (bx0 - 1.45 + c_ * 0.58, BY + 0.9, 1.33 + r_ * 0.7), PLUSHC[(k * 3 + r_ * 2 + c_) % 8], s=0.17)
    rr = random.Random(900 + k)
    at = person(f'att{k}', hx('d0453a') if k % 2 else hx('2f5d8a'), P['pants'][0], walk=False, rr=rr, bag='', phase=k * 1.3)
    at.location = (bx0 + (0.6 if k != 1 else -0.6), BY - 0.1, 0); at.rotation_euler = (0, 0, math.pi)
for j in range(7): prim('cyl', f'peg{j}', (-7.4 + j * 0.45, BY - 0.9, 1.25), (0.05, 0.05, 0.14), GOLD, seg=6)

# ---------------- food and coffee stalls along the west side ----------------
FOOD = [('咖啡', 'COFFEE', BROWN), ('雞蛋仔', 'EGG WAFFLES', YEL), ('熱狗', 'HOT DOGS', RED), ('小食', 'SNACKS', TEAL)]
for k, (zh, en, col) in enumerate(FOOD):
    fy = -14.0 + k * 5.0; fx = -27.0
    boxes_obj(f'food{k}', [(fx, fy, 1.4, 2.6, 4.0, 2.8, 0), (fx + 1.4, fy, 0.55, 0.5, 3.8, 1.1, 1), (fx + 1.42, fy, 3.15, 0.15, 4.1, 0.7, 2),
                           (fx, fy, 2.9, 2.8, 4.2, 0.2, 1)], [WHITE, col, col])
    ext_text(f'food_zh{k}', zh, (fx + 1.52, fy, 3.27), 0.34, WHITE, rot=(math.radians(90), 0, math.radians(90)))
    ext_text(f'food_en{k}', en, (fx + 1.52, fy, 2.93), 0.2, WHITE, rot=(math.radians(90), 0, math.radians(90)))
    prim('box', f'food_win{k}', (fx + 1.31, fy, 1.75), (0.03, 1.6, 0.55), toon('tktwin', hx('cfe2ea'), mottle=0.02), coll=NOINK)
    rr = random.Random(950 + k)
    cook = person(f'cook{k}', hx('f0e6d0'), P['pants'][0], walk=False, rr=rr, bag='', phase=k)
    cook.location = (fx + 0.6, fy - 0.6, 0); cook.rotation_euler = (0, 0, -math.pi / 2)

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

# ---------------- bunting over the midway ----------------
def pole(nm, x, y, h=5.6):
    prim('cyl', nm, (x, y, h / 2), (0.07, 0.07, h / 2), STEELW, seg=6)
for k, (x, y) in enumerate([(-9, -16), (9, -16), (-9, -7), (9, -7), (-9, 3), (9, 3), (-20, -16), (-20, 3)]):
    pole(f'mp{k}', x, y)
for k, (a, b) in enumerate([((-9, -16), (9, -16)), ((-9, -7), (9, -7)), ((-9, 3), (9, 3)), ((-9, -16), (-9, 3)),
                            ((-20, -16), (-9, -16)), ((-20, 3), (-9, 3))]):
    L2_ = math.dist(a, b)
    bulb_string(f'bs{k}', (a[0], a[1], 5.5), (b[0], b[1], 5.5), max(6, int(L2_ / 0.9)), sag=0.8, flags=True)

# ---------------- crowds in motion (some kids with small hand balloons) ----------------
HB_C = [RED, YEL, BLUE, PINK, TEAL]
def hand_balloon(nm, col):
    el = bpy.data.objects[f'{nm}_el1']
    for o_ in (bpy.data.objects[f'{nm}_sh1'], el): o_.animation_data_clear()
    bpy.data.objects[f'{nm}_sh1'].rotation_euler = (0.9, 0, 0.1); el.rotation_euler = (1.2, 0, 0)
    seg(f'{nm}_hbs', (0, 0.0, -0.3), (0, -0.9, -1.5), 0.006, DARK, parent=el)
    prim('sph', f'{nm}_hbb', (0, -1.0, -1.75), (0.22, 0.22, 0.27), col, seg=10, parent=el)
k = 0
for x in (-4.5, -2.7, 2.7):
    for j in range(4):
        w_ = line_walker(k, x + random.Random(k).uniform(-0.15, 0.15), -46 + j * 14 + random.Random(k + 9).uniform(0, 5), 1, random.Random(k).uniform(0.95, 1.15), -46.0, 9.6, kid=(j == 2))
        k += 1
for i, (y, x0, d, sp, kid) in enumerate([(-13.6, -18, 1, 0.95, False), (-12.9, 6, -1, 0.9, False), (-13.2, 5, -1, 1.0, True), (3.6, -15, 1, 1.0, False),
                                         (4.4, 4, -1, 0.9, False), (3.9, -2, 1, 1.05, True), (6.8, -6, 1, 0.85, False),
                                         (-36.5, -30, 1, 1.0, False), (-37.5, 10, -1, 0.95, False), (-31.0, -20, 1, 1.05, False), (-34.0, 5, -1, 0.9, False),
                                         (-33.4, 20, -1, 1.0, True), (-38.2, -8, 1, 0.9, False)]):
    lo, hi = ((-23.0, 8.0) if y > -15 else (-42.0, 32.0))
    if y > 6: lo, hi = -9.0, 9.0
    xw = x_walker(i, y, x0, d, sp, lo, hi, kid=kid)
    if kid: hand_balloon(f'xw{i}', HB_C[i % 5])
    elif i % 4 == 1: carrier(f'xw{i}', random.Random(i))
for j, (x, y) in enumerate([(-14.5, -27.0), (-14.6, -27.9), (-14.4, -28.8), (-12.5, -27.0), (-12.6, -27.9), (-10.5, -27.0), (-10.6, -27.9)]):
    rr = random.Random(1200 + j)
    q = person(f'q{j}', rr.choice(CLO), rr.choice(P['pants']), walk=False, rr=rr, phase=j * 0.9, scale=(0.62 if j == 4 else 1.0))
    if j == 4: bpy.data.objects['q4_hd'].scale = (1.3, 1.3, 1.3)
    q.location = (x, y, 0); drv(q, 'rotation_euler', 2, f'0.08*sin(frame*0.05+{j})')

# ---------------- S4: family winning a plush at the ring toss ----------------
mum = person('mum', hx('8fb2d8'), hx('34374a'), walk=False, rr=random.Random(61), hair='long', bag='strap', phase=0.4)
mum.location = (-6.8, 7.9, 0); mum.rotation_euler = (0, 0, -0.5)
dad = person('dad', hx('4d7a5a'), hx('2c2c30'), walk=False, rr=random.Random(62), hair='short', bag='', phase=1.7)
dad.location = (-4.9, 7.6, 0); dad.rotation_euler = (0, 0, 0.6)
for sd_, ph_ in ((-1, 0.0), (1, 0.6)):
    sh = bpy.data.objects[f'dad_sh{sd_}']; el = bpy.data.objects[f'dad_el{sd_}']
    for o_ in (sh, el): o_.animation_data_clear()
    drv(sh, 'rotation_euler', 0, f'1.1+0.5*max(0,sin(frame*0.35+{ph_}))'); el.rotation_euler = (0.6, 0, 0)
kid = person('kid', hx('e3a83a'), hx('3f5f8f'), scale=0.62, walk=False, rr=random.Random(63), hair='pony', bag='', phase=2.0)
bpy.data.objects['kid_hd'].scale = (1.3, 1.3, 1.3)
kid.location = (-5.9, 7.2, 0); kid.rotation_euler = (0, 0, math.pi * 0.85)
drv(kid, 'location', 2, '0.12*abs(sin(frame*0.33))')
for sd_ in (-1, 1):
    sh = bpy.data.objects[f'kid_sh{sd_}']; el = bpy.data.objects[f'kid_el{sd_}']
    for o_ in (sh, el): o_.animation_data_clear()
    drv(sh, 'rotation_euler', 0, '2.75+0.12*sin(frame*0.33)'); sh.rotation_euler[1] = -sd_ * 0.25; el.rotation_euler = (0.25, 0, 0)
pz = empty('prize', (0, 0, 0), parent=bpy.data.objects['kid_el1']); pz.location = (-0.12, 0.05, -0.33)
plush('prize_b', (0, 0, 0), hx('e8798a'), s=0.16, parent=pz)

# ---------------- MTR Kai Tak Station exit (text-only sign), people coming and going ----------------
ST = Vector((36.0, -42.0, 0))
boxes_obj('stn', [(ST.x, ST.y, 2.0, 9.0, 6.0, 4.0, 0), (ST.x, ST.y - 0.6, 4.3, 10.5, 7.6, 0.4, 1), (ST.x + 3.6, ST.y - 3.05, 2.0, 1.6, 0.1, 4.0, 1),
                  (ST.x - 3.6, ST.y - 3.05, 2.0, 1.6, 0.1, 4.0, 1)], [GLASS, WHITE])
prim('box', 'stn_door', (ST.x, ST.y - 3.02, 1.4), (2.6, 0.05, 1.4), toon('stndoor', hx('3f4a58'), mottle=0.02))
prim('box', 'stn_sign', (ST.x - 1.0, ST.y - 4.45, 5.25), (3.6, 0.08, 0.65), WHITE)
prim('box', 'stn_tma', (ST.x - 1.0, ST.y - 4.5, 4.66), (3.6, 0.06, 0.07), TMA)
ext_text('stn_zh', '啟德站', (ST.x - 1.6, ST.y - 4.55, 5.5), 0.7, INKT)
ext_text('stn_en', 'Kai Tak Station', (ST.x - 1.6, ST.y - 4.55, 4.95), 0.42, INKT)
prim('box', 'stn_exit', (ST.x + 2.0, ST.y - 4.55, 5.25), (0.55, 0.06, 0.55), toon('exitbg', hx('f2c14a'), mottle=0.0))
ext_text('stn_d', 'D', (ST.x + 2.0, ST.y - 4.63, 5.25), 0.85, INKT)
prim('cyl', 'stn_pole', (ST.x - 7.0, ST.y - 4.0, 1.6), (0.06, 0.06, 1.6), STEELW, seg=6)
prim('box', 'stn_ps', (ST.x - 7.0, ST.y - 4.06, 2.9), (1.2, 0.05, 0.55), TMA)
ext_text('stn_ps_t', '屯馬綫', (ST.x - 7.0, ST.y - 4.13, 3.08), 0.4, WHITE)
ext_text('stn_ps_t2', 'Tuen Ma Line', (ST.x - 7.0, ST.y - 4.13, 2.62), 0.3, WHITE)
for i, (y, x0, d, sp) in enumerate([(-47.5, 30, -1, 1.1), (-48.4, 18, -1, 1.0), (-49.2, 4, -1, 0.95), (-50.4, -6, 1, 1.05),
                                    (-51.2, 10, 1, 0.95), (-49.8, 26, 1, 1.0), (-48.9, -2, -1, 1.15), (-51.9, 22, 1, 1.1)]):
    xw = x_walker(60 + i, y, 12.0 + (x0 + 14) % 24, d, sp, 10.0, ST.x, kid=(i in (2, 5)))
    if i in (2, 5): hand_balloon(f'xw{60 + i}', HB_C[i % 5])
for j in range(5):
    xw = line_walker(80 + j, ST.x - 1.2 + j * 0.6, -48 + j * 1.3, -1, 1.0, -58.0, ST.y - 3.0)

# ---------------- S6: free balloon parade at Dining Cove (waterfront, 27 Dec) ----------------
for j in range(4):
    boxes_obj(f'dc{j}', [(-33.0, 22 + j * 7, 2.2, 5.0, 6.0, 4.4, 0), (-33.0, 22 + j * 7, 4.6, 5.8, 6.8, 0.4, 1)], [toon('dcw', hx('e8e0d0')), [TEAL, RED, GOLD, BLUE][j]])
boxes_obj('dc_sign', [(-35.8, 32.5, 6.2, 0.2, 9.0, 1.4, 0)], [GREEN])
ext_text('dc_zh', '美食海灣', (-35.95, 32.5, 6.45), 0.6, WHITE, rot=(math.radians(90), 0, -math.radians(90)))
ext_text('dc_en', 'DINING COVE', (-35.95, 32.5, 5.85), 0.4, WHITE, rot=(math.radians(90), 0, -math.radians(90)))
PG = empty('parade', (-50.0, 0, 0))
drv(PG, 'location', 1, '4.0+max(0,frame-425)*0.07')
pb_ = balloon('bal_peng', 'penguin', (0, 9.0, 3.2), 2.6, 2.2)
pb_.parent = PG; pb_.location = (0, 9.0, 0)
HANDLERS = [(-2.4, 4.5), (2.4, 4.5), (-2.8, 7.0), (2.8, 7.0), (-2.6, 9.5), (2.6, 9.5), (-2.2, 12.0), (2.2, 12.0)]
for j, (hx_, hy_) in enumerate(HANDLERS):
    rr = random.Random(1700 + j)
    hd_ = person(f'hdl{j}', hx('c8443a'), hx('2c2c30'), walk=True, speed=1.05, phase=j * 0.8, rr=rr, bag='', hair=rr.choice(['cap', 'short', 'pony']))
    hd_.parent = PG; drv(hd_, 'location', 0, f'{hx_:.2f}'); drv(hd_, 'location', 1, f'{hy_:.2f}')
    seg(f'hdl_rope{j}', (hx_ + (0.25 if hx_ < 0 else -0.25), hy_ + 0.3, 1.25), (hx_ * 0.35, 9.0 + (hy_ - 9.0) * 0.25, 5.5), 0.03, ROPE, parent=PG)
for j in range(12):
    rr = random.Random(1800 + j); kid_ = j in (3, 8)
    sp_ = person(f'spec{j}', rr.choice(CLO), rr.choice(P['pants']), scale=(0.62 if kid_ else rr.uniform(0.93, 1.04)), walk=False, rr=rr, phase=j)
    if kid_: bpy.data.objects[f'spec{j}_hd'].scale = (1.3, 1.3, 1.3)
    sp_.location = (-42.5 - (j % 2) * 0.9, 6 + j * 2.2, 0); sp_.rotation_euler = (0, 0, math.pi / 2 + rr.uniform(-0.3, 0.3))
    if j % 3 == 0:
        sh = bpy.data.objects[f'spec{j}_sh-1']; sh.animation_data_clear() if sh.animation_data else None
        drv(sh, 'rotation_euler', 0, f'2.4+0.4*sin(frame*0.3+{j})')        # waving
    if kid_: hand_balloon(f'spec{j}', HB_C[j % 5])

# ---------------- cameras (15 fps plate, 515 frames; keys tied to the voice line markers) ----------------
C1 = cam('S1', [(0, (4.0, -40.0, 14.0), (0.0, 25.0, 7.0)), (35, (3.6, -38.0, 13.6), (0.0, 25.0, 7.0))], lens=20)            # hook: park, balloons, stadium
C1b = cam('S1b', [(36, (0.8, -48.0, 2.4), (0.5, -10.0, 6.5)), (133, (0.6, -43.0, 2.4), (0.5, -10.0, 6.5))], lens=22)       # arch, hours board, stadium behind
C2 = cam('S2', [(134, (28.5, -55.5, 1.7), (35.0, -44.0, 3.4)), (188, (29.2, -54.8, 1.7), (35.0, -44.0, 3.4))], lens=22)    # Kai Tak Station exit D
C3 = cam('S3', [(189, (-7.6, -35.6, 1.8), (-10.6, -26.4, 2.1)), (276, (-8.1, -35.1, 1.8), (-10.8, -26.4, 2.1))], lens=22)  # ticket office + price board
C4 = cam('S4', [(277, (-4.0, -14.0, 1.8), (14.0, 2.0, 4.0)), (347, (-3.0, -14.4, 1.9), (14.5, 2.0, 4.0))], lens=18)        # bounce, slide, booths, balloons
C5 = cam('S5', [(348, (14.0, -56.0, 1.9), (34.0, -44.0, 3.2)), (424, (15.5, -55.5, 1.9), (34.0, -44.0, 3.2))], lens=20)      # heading home to the station
C6 = cam('S6', [(425, (-40.0, 1.0, 2.2), (-52.0, 20.0, 5.5)), (514, (-40.2, 3.5, 2.2), (-52.0, 23.0, 5.5))], lens=22)     # parade at Dining Cove
for f, c in ((0, C1), (36, C1b), (134, C2), (189, C3), (277, C4), (348, C5), (425, C6)):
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
sc.frame_end = 514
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

sc.frame_end = 514
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

