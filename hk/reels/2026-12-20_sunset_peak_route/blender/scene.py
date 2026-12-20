# Sunset Peak silvergrass route: silvergrass ridge + stone huts, Tung Chung Line on the coast, the 3M bus at Pak Kung Au with the AFCD guide stand, the trailhead sunset board - sketch-motion ink look (v6 method), winter afternoon. HK Unlocked, Blender 4.2
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1220)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = 488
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
e.elements[0].position = 0.0; e.elements[0].color = (0.97, 0.90, 0.78, 1)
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
def erl_train(nm, cars=3, pax=True, dest='羅湖 LO WU', band=None, skirt=None, label='東鐵綫 EAST RAIL'):
    band = band or ERB; skirt = skirt or ERR
    root = empty(nm)
    L, W, H, Z0 = 22.0, 3.1, 3.5, 1.0
    for c in range(cars):
        x = -c * (L + 0.6)
        cn = f'{nm}_c{c}'
        prim('box', cn, (x, 0, Z0 + H / 2), (L / 2, W / 2, H / 2), ERW, parent=root)
        prim('box', cn + '_skirt', (x, 0, Z0 + 0.35), (L / 2 + 0.01, W / 2 + 0.01, 0.3), skirt, parent=root)['same_idx'] = cn
        prim('box', cn + '_roof', (x, 0, Z0 + H + 0.1), (L / 2 - 0.4, W / 2 - 0.2, 0.12), toon('roofw', hx('e9e4d8')), parent=root)
        for sd in (-1, 1):
            b_ = prim('box', f'{cn}_band{sd}', (x, sd * (W / 2 + 0.012), Z0 + 2.25), (L / 2 - 0.2, 0.01, 0.75), band, parent=root); b_['same_idx'] = cn
            for i in range(5):
                wv = prim('box', f'{cn}_w{sd}_{i}', (x - 8.4 + i * 4.2, sd * (W / 2 + 0.02), Z0 + 2.3), (1.3, 0.01, 0.55), GLASS, parent=root); wv['same_idx'] = cn
            for i in range(4):
                dv = prim('box', f'{cn}_d{sd}_{i}', (x - 6.3 + i * 4.2, sd * (W / 2 + 0.02), Z0 + 1.65), (0.62, 0.01, 1.35), toon('erdoor', hx('d9dcdc')), parent=root); dv['same_idx'] = cn
            t = text(f'{cn}_t{sd}', label, (x + 6.5, sd * (W / 2 + 0.04), Z0 + 0.95), 0.42, toon('ertxt', hx('2c3e66'), mottle=0.0),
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

# =====================================================================================================================
# Sunset Peak sets (20 Dec 2026): A ridge + silvergrass + stone huts (origin), B Tung Chung Line on the coast (y -3000),
# C Pak Kung Au: bus 3M stop, AFCD silvergrass guide stand, Lantau Trail gate (x +3000), D trailhead board, sunset clock 5:44
# =====================================================================================================================
STEM = toon('stem', hx('a8975e'), mottle=0.10); PLUME = toon('plume', hx('eee6d2'), mottle=0.05); PLUMEW = toon('plumew', hx('e2d6b6'), mottle=0.06)
SLOPE = toon('slope', hx('bba774'), mottle=0.14); SLOPEG = toon('slopeg', hx('9fa874'), mottle=0.12); SCRUB = toon('scrub', hx('6f8a5a'), mottle=0.12)
SAND = toon('sand', hx('eadcb8'), mottle=0.05); PEAKF = toon('peakf', hx('a7b09a'), mottle=0.04); FARI = toon('fari', hx('b9c6c6'), mottle=0.02)
STONE = toon('stone', hx('c9bfae'), mottle=0.10); STONED = toon('stoned', hx('9e9484'), mottle=0.08); WOOD = toon('wood', hx('8a6244'), mottle=0.08)
AFG = toon('afcdg', hx('3f7a5c')); KHAKI = hx('b59e6a')
SUNM = glow('sun', hx('ffe0a0'), 1.25)

def mesh_obj(name, verts, faces, mats, mi=None, coll=INK, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for m_ in mats: me.materials.append(m_)
    if mi is not None:
        for p_, k_ in zip(me.polygons, mi): p_.material_index = k_
    ob = bpy.data.objects.new(name, me); ob.location = loc; coll.objects.link(ob); return ob

def terrain(name, fn, x0, x1, y0, y1, step, mat, coll=INK, matfn=None, mats=None):
    nx = int((x1 - x0) / step) + 1; ny = int((y1 - y0) / step) + 1
    vs = [(x0 + i * step, y0 + j * step, fn(x0 + i * step, y0 + j * step)) for j in range(ny) for i in range(nx)]
    fs = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    mi = None
    if matfn:
        mi = [matfn(x0 + (i + 0.5) * step, y0 + (j + 0.5) * step) for j in range(ny - 1) for i in range(nx - 1)]
    return mesh_obj(name, vs, fs, mats or [mat], mi=mi, coll=coll)

# ---- silvergrass clump meshes (3 shared variants): leaning blades + feathery late-season silver plumes ----
def grass_mesh(name, seed):
    rr = random.Random(seed); vs = []; fs = []; mi = []
    for k in range(9):
        a = 2 * math.pi * k / 9 + rr.uniform(-0.3, 0.3); l = rr.uniform(0.15, 0.5); h = rr.uniform(0.7, 1.25)
        ca, sa = math.cos(a), math.sin(a); px, py = -sa * 0.035, ca * 0.035
        b = len(vs); vs += [(ca * 0.05 + px, sa * 0.05 + py, 0), (ca * 0.05 - px, sa * 0.05 - py, 0), (ca * l, sa * l, h)]
        fs.append((b, b + 1, b + 2)); mi.append(0)
    for k in range(6):
        a = 2 * math.pi * k / 6 + rr.uniform(-0.4, 0.4); l = rr.uniform(0.2, 0.45); h = rr.uniform(1.25, 1.7)
        ca, sa = math.cos(a), math.sin(a)
        tip = Vector((ca * l * 1.25, sa * l * 1.25, h)); dirv = Vector((ca * l, sa * l, h)).normalized()
        px, py = -sa * 0.012, ca * 0.012
        b = len(vs); vs += [(px, py, 0), (-px, -py, 0), tuple(tip - dirv * 0.32)]; fs.append((b, b + 1, b + 2)); mi.append(0)
        # plume: an elongated octahedron hanging a little from the stalk tip
        sidev = Vector((-sa, ca, 0)) * 0.06; upv = dirv.cross(sidev).normalized() * 0.05
        c0 = tip - dirv * 0.34; c1 = tip + Vector((0, 0, -0.06)) + dirv * 0.06; mid_ = (c0 + c1) / 2
        b = len(vs); vs += [tuple(c0), tuple(mid_ + sidev), tuple(mid_ + upv), tuple(mid_ - sidev), tuple(mid_ - upv), tuple(c1)]
        for q in range(4):
            fs.append((b, b + 1 + q, b + 1 + (q + 1) % 4)); mi.append(1 if k % 2 else 2)
            fs.append((b + 5, b + 1 + (q + 1) % 4, b + 1 + q)); mi.append(1 if k % 2 else 2)
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    for m_ in (STEM, PLUME, PLUMEW): me.materials.append(m_)
    for p_, k_ in zip(me.polygons, mi): p_.material_index = k_
    return me
GMESH = [grass_mesh(f'grassm{i}', 40 + i) for i in range(3)]
NCLUMP = [0]
CAMX = [(14, -4.2), (12, -4.0), (10, -3.9), (-8, -3.6), (-9.5, -3.6), (-11, -3.6), (-18, -12), (-19.5, -12), (-21, -12),
        (3000 + 26, -10.5), (3000 + 24.5, -10.0)]
def clump(x, y, z, s=1.0, rr=None, parent=None, wx=0.0):
    rr = rr or R
    if any((x + wx - cx) ** 2 + (y - cy) ** 2 < 9.0 for cx, cy in CAMX): return None
    NCLUMP[0] += 1; i = NCLUMP[0]
    ob = bpy.data.objects.new(f'clump{i}', GMESH[i % 3]); INK.objects.link(ob)
    ob.location = (x, y, z); ob.scale = (s, s, s * rr.uniform(0.85, 1.2)); ob.rotation_euler = (0, 0, rr.uniform(0, 6.28))
    if parent: ob.parent = parent
    ph = 0.11 * x + 0.05 * y          # a wind wave rolling along the slope
    drv(ob, 'rotation_euler', 0, f'0.07*sin(frame*0.16-{ph:.2f})')
    drv(ob, 'rotation_euler', 1, f'0.05*sin(frame*0.13-{ph:.2f}+1.1)')
    return ob

def hiker(nm, i, x0, d, sp, lo, hi, zexp, yexp, kid=False, cloth=None):
    rr = random.Random(900 + i)
    p = person(nm, cloth or rr.choice(CLO), rr.choice(P['pants']), scale=(0.66 if kid else rr.uniform(0.93, 1.04)), speed=sp,
               phase=rr.uniform(0, 6), rr=rr, bag=('' if kid else 'back'), hair=(rr.choice(['short', 'pony']) if kid else rr.choice(['cap', 'short', 'pony', 'cap'])))
    if kid: bpy.data.objects[f'{nm}_hd'].scale = (1.3, 1.3, 1.3)
    T = p['T']; xe = f'({lo:.2f}+(({x0 - lo:.2f}+{d * sp:.3f}*{T})%{hi - lo:.2f}))'
    drv(p, 'location', 0, xe)
    drv(p, 'location', 1, yexp.replace('X', xe))
    drv(p, 'location', 2, zexp.replace('X', xe))
    p.rotation_euler = (0, 0, -math.pi / 2 if d > 0 else math.pi / 2)
    return p

# =============== SET A: the silvergrass ridge of Sunset Peak, stone huts, the sea and Cheung Sha far below ===============
def Hc(x): return 6 * math.sin(0.035 * x) + 3 * math.sin(0.09 * x + 1.3)
HEXP = '(6*sin(0.035*X)+3*sin(0.09*X+1.3))'
def WY(x): return 0.8 * math.sin(0.05 * x)
def hA(x, y):
    fall = 0.0105 * y * y if y > 0 else 0.0075 * y * y
    nz = (1.6 * math.sin(0.13 * x + 0.21 * y) + 1.1 * math.sin(0.07 * y - 0.17 * x + 2.0) + 0.6 * math.sin(0.31 * x + 0.4)) * min(1.0, abs(y - WY(x)) / 9.0)
    return Hc(x) - fall + nz
def hAm(x, y):
    yy = y - WY(x)
    if abs(yy) < 1.2: return 1          # the worn path strip
    if y > 86: return 2                 # sand at the bottom (Cheung Sha)
    return 0 if (int(x * 0.07 + y * 0.05 + 3 * math.sin(0.02 * x * y * 0.01)) % 4) else 3
PATHM = toon('pathm', hx('d9cdb4'), mottle=0.08)
terrain('ridgeA', hA, -260, 120, -110, 120, 2.5, SLOPE, matfn=hAm, mats=[SLOPE, PATHM, SAND, SLOPEG])
prim('plane', 'seaA', (0, 600, -101.0), (3000, 700, 1), SEA, coll=NOINK)
boxes_obj('surfA', [(x, 93.5 + 1.5 * math.sin(x * 0.03), -100.85, 7.0, 0.5, 0.1, 0) for x in range(-300, 300, 6)], [toon('surf', hx('f4f1ea'), mottle=0.0)], coll=NOINK)
# stone steps of the Lantau Trail along the crest
steps = [(x, WY(x), Hc(x) + 0.05, 0.42, 1.3, 0.12, 0, 0.06 * math.cos(0.05 * x)) for x in [i * 0.9 for i in range(-170, 70)]]
boxes_obj('stepsA', steps, [STONE])
rk = random.Random(77)
for i in range(120):
    x = rk.uniform(-150, 60); y = WY(x) + rk.choice((-1, 1)) * rk.uniform(0.9, 2.2)
    prim('ico', f'rockA{i}', (x, y, hA(x, y) + 0.05), (rk.uniform(0.15, 0.45), rk.uniform(0.15, 0.4), rk.uniform(0.1, 0.25)), STONED)
# silvergrass: dense near the path, thinning down the slopes
gr = random.Random(2020)
for i in range(1100):
    x = gr.uniform(-170, 70)
    side = gr.choice((-1, 1)); dy = abs(gr.gauss(0, 9)) + 1.4
    y = WY(x) + side * dy
    if y > 70 or y < -60: continue
    clump(x, y, hA(x, y) - 0.05, s=gr.uniform(0.9, 1.5), rr=gr)
for i in range(160):          # scrub patches further down
    x = gr.uniform(-240, 110); y = gr.uniform(-100, 85)
    if abs(y - WY(x)) < 12: continue
    prim('ico', f'scrubA{i}', (x, y, hA(x, y)), (gr.uniform(1.5, 4.0), gr.uniform(1.5, 4.0), gr.uniform(0.6, 1.4)), SCRUB)
# the stone huts (Lantau Mountain Camp style: granite walls, pitched roofs, chimneys) on the south slope near the top
def hut(nm, x, y, rz, w=4.2, d=3.2, h=2.4):
    z = hA(x, y) - 0.2; root = empty(nm, (x, y, z)); root.rotation_euler = (0, 0, rz)
    prim('box', nm + '_w', (0, 0, h / 2), (w / 2, d / 2, h / 2), GRAN, parent=root)
    prim('box', nm + '_base', (0, 0, -0.9), (w / 2 + 0.15, d / 2 + 0.15, 1.0), GRAND, parent=root)
    for sd in (-1, 1):
        r_ = prim('box', f'{nm}_r{sd}', (0, sd * d * 0.27, h + 0.55), (w / 2 + 0.25, d * 0.33, 0.09), GRAND, rot=(sd * 0.6, 0, 0), parent=root)
    prim('box', nm + '_gab', (0, 0, h + 0.4), (w / 2 - 0.02, d * 0.36, 0.42), GRAN, parent=root)['same_idx'] = nm + '_w'
    prim('box', nm + '_door', (w * 0.18, -d / 2 - 0.01, 0.85), (0.38, 0.02, 0.85), WOOD, parent=root)['same_idx'] = nm + '_w'
    prim('box', nm + '_win', (-w * 0.22, -d / 2 - 0.01, 1.4), (0.35, 0.02, 0.3), DARK, parent=root)['same_idx'] = nm + '_w'
    prim('box', nm + '_ch', (-w * 0.35, d * 0.2, h + 1.0), (0.22, 0.22, 0.5), GRAND, parent=root)
    return root
for k_, (x, y, rz) in enumerate([(-34, 9, 0.15), (-27, 13, -0.1), (-41, 15, 0.3), (-22, 19, 0.05), (-47, 21, -0.2)]):
    hut(f'hut{k_}', x, y, rz)
# Lantau Peak to the west, islands in the sea, the low winter sun
prim('cone', 'lantauPk', (-520, 150, -150), (260, 210, 330), PEAKF, seg=9, coll=INK)
prim('cone', 'lantauPk2', (-380, 260, -160), (180, 160, 210), toon('peakf2', hx('b5bda8'), mottle=0.03), seg=8)
isl = random.Random(9)
for i in range(7):
    prim('sph', f'isl{i}', (isl.uniform(-900, 700), isl.uniform(700, 1500), -101), (isl.uniform(60, 180), isl.uniform(30, 70), isl.uniform(15, 45)), FARI, seg=12, coll=NOINK)
SUN = prim('sph', 'sunA', (-1500, 700, 160), (34, 34, 34), SUNM, seg=16, coll=NOINK)
# hikers on the crest: both directions, z follows the crest
for i, (x0, d, sp) in enumerate([(-6, -1, 1.0), (-14, -1, 0.95), (-21, -1, 1.05), (-30, 1, 0.9), (-44, 1, 1.0), (-58, -1, 1.0), (-70, 1, 0.95), (4, -1, 1.1), (-38, -1, 0.9)]):
    side = 0.35 if d > 0 else -0.35
    hiker(f'hk{i}', i, x0, d, sp, -95.0, 20.0, HEXP.replace('X', 'X') + '+0.1', f'(0.8*sin(0.05*X)+{side})', kid=(i == 4))

# =============== SET B: a Tung Chung Line train along the north Lantau coast, Tung Chung towers and hills behind ===============
SY = -3000.0
SA, _b = setgroup('SETA', (0, SY, 0))
TCLS = toon('tcls', hx('e07a2e')); TCLB = toon('tclb', hx('3a4656'))
prim('plane', 'landB', (0, 330, -0.05), (1400, 320, 1), toon('landb', hx('a8b88f'), mottle=0.08))
prim('plane', 'seaB', (0, -400, -1.0), (1400, 400, 1), SEA)
boxes_obj('wallB0', [(0, -6.0, -0.3, 1400, 1.2, 1.6, 0)], [toon('embk', hx('b7ad9a'))])
rs = random.Random(6); RIPL = toon('ripple3', hx('a9c8c2'), mottle=0.0)
for i in range(160):
    x, y = rs.uniform(-60, 60), rs.uniform(-120, -8)
    rp = prim('box', f'ripB{i}', (x, y, -0.97), (rs.uniform(0.5, 1.4), 0.05, 0.01), RIPL, coll=NOINK, rot=(0, 0, rs.uniform(-0.25, 0.25)))
    drv(rp, 'location', 0, f'{x:.1f}+0.8*sin(frame*0.05+{i})')
DZ = 2.2
boxes_obj('deckB', [(0, 0, DZ - 0.6, 1400, 8.0, 1.2, 0)], [CONC])
track('trackB', -700, 700, 0, DZ)
for x in range(-690, 700, 14):
    prim('cyl', f'mastB{x}', (x, -3.4, DZ + 3.2), (0.1, 0.1, 3.2), STEELW, seg=6)
    prim('box', f'mastBa{x}', (x, -1.7, DZ + 6.1), (0.08, 1.7, 0.08), STEELW)
boxes_obj('wireB', [(0, 0, DZ + 5.6, 1400, 0.03, 0.03, 0)], [DARK])
TWB = [toon('twb0', hx('e6dccb'), mottle=0.03), toon('twb1', hx('d3dde0'), mottle=0.03), toon('twb2', hx('ecd9c4'), mottle=0.03), toon('twb3', hx('c9d6cf'), mottle=0.03)]
tw = random.Random(20); twb = []
for i in range(46):
    x = tw.uniform(-260, 260); y = tw.uniform(90, 220); h = tw.uniform(40, 110)
    twb.append((x, y, h / 2, tw.uniform(14, 22), tw.uniform(14, 22), h, tw.randrange(4)))
boxes_obj('towersB', twb, TWB)
for i in range(60):
    x = rs.uniform(-200, 200); y = rs.uniform(12, 80)
    prim('ico', f'treeB{i}', (x, y, 1.0), (rs.uniform(2, 4.5), rs.uniform(2, 4.5), rs.uniform(1.5, 3.5)), toon('tree', hx('5f8f5a'), mottle=0.12))
prim('sph', 'hillB', (-150, 700, -80), (700, 160, 330), toon('hillb', hx('8fa98a'), mottle=0.05), seg=24)
prim('sph', 'hillB2', (400, 820, -60), (500, 140, 240), HILLF, seg=20)
TRB = erl_train('trainB', cars=3, dest='東涌 TUNG CHUNG', band=TCLB, skirt=TCLS, label='東涌綫 TUNG CHUNG LINE')
TRB.location = (0, 0, DZ + 0.1)
drv(TRB, 'location', 0, '-40+1.10*(frame-141)')
sign('signB', 'Tung Chung', '東涌', (30, -10.5, 1.6), 3.2, 1.1, col=toon('tclsign', hx('c8642a')))
setclose(SA, _b)

# =============== SET C: Pak Kung Au - the 3M stop on Tung Chung Road, the AFCD silvergrass guide stand, the Lantau Trail gate ===============
BX = 3000.0
SC_, _b = setgroup('SETC', (BX, 0, 0))
G = 0.06
def hC(x, y):
    bank = max(0.0, y - 13.0) * 0.42 + max(0.0, -y - 9.0) * -0.30
    nz = (0.9 * math.sin(0.21 * x + 0.3 * y) + 0.6 * math.sin(0.11 * y - 0.13 * x)) * min(1.0, max(0.0, abs(y) - 9.0) / 6.0)
    return G * x + bank + nz
terrain('groundC', hC, -120, 90, -70, 110, 2.0, SLOPE, matfn=lambda x, y: 0 if (abs(y) > 9) else 3, mats=[SLOPE, PATHM, SAND, SLOPEG])
# Tung Chung Road climbing to the pass
rv = []; rf = []
for i, x in enumerate(range(-120, 92, 2)):
    for yy in (-3.6, 3.6): rv.append((x, yy, G * x + 0.04))
for i in range(len(rv) // 2 - 1): rf.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
roadC = mesh_obj('roadC', rv, rf, [ROADM], coll=GROUND)
boxes_obj('roadCl', [(x, 0, G * x + 0.06, 1.2, 0.08, 0.02, 0, 0) for x in range(-118, 90, 4)], [toon('roadl', hx('f2efe6'), mottle=0.0)], coll=NOINK)
for k_, x in enumerate(range(-118, 90, 3)):     # white kerb blocks on the uphill side
    prim('box', f'kerbC{k_}', (x, 3.9, G * x + 0.15), (0.6, 0.15, 0.15), WHITE)
# the bus stop: pole, flag sign, small shelter, a short queue of hikers
STOPX = 10.0
prim('cyl', 'stoppole', (STOPX + 3.0, -4.6, G * STOPX + 1.4), (0.06, 0.06, 1.4), STEELW, seg=6)
sign('stopsign', 'Pak Kung Au', '伯公坳', (STOPX + 3.0, -4.68, G * STOPX + 2.55), 2.4, 0.9, col=toon('stopr', hx('b8322a')))
sign('stopsign2', 'Bus 3M', '3M 巴士', (STOPX + 3.0, -4.68, G * STOPX + 1.75), 1.6, 0.55, col=NAVY)
boxes_obj('shelterC', [(STOPX - 3.0, -6.4, G * STOPX + 1.25, 5.0, 0.12, 2.5, 0), (STOPX - 3.0, -5.6, G * STOPX + 2.55, 5.4, 2.0, 0.12, 1),
                       (STOPX - 3.0, -6.0, G * STOPX + 0.45, 4.4, 0.4, 0.08, 1)], [GLASS, toon('shroof', hx('5f7f9a'))])
prim('box', 'stoppad', (STOPX - 1.0, -5.6, G * STOPX - 0.05), (6.5, 1.8, 0.12), CONC)
for j in range(5):
    q = person(f'queue{j}', CLO[(j * 3 + 1) % len(CLO)], P['pants'][j % 4], walk=False, rr=random.Random(400 + j), phase=j * 0.7, bag='back',
               hair=['cap', 'short', 'pony', 'cap', 'long'][j])
    q.location = (STOPX + 1.6 - j * 1.05, -5.4, G * (STOPX + 1.6 - j * 1.05) + 0.07); q.rotation_euler = (0, 0, -math.pi / 2 + 0.25)
    if j == 2: phone(f'queue{j}')
# the 3M bus (named on the destination screen only, no logo): cream body, blue band
def bus3m(nm):
    root = empty(nm)
    L, W, H = 11.0, 2.5, 3.0
    BODY = toon('nlbbody', hx('f1e8cf')); BAND = toon('nlbband', hx('2f6fae')); TOPB = toon('nlbtop', hx('e3b04b'))
    prim('box', nm + '_body', (0, 0, 0.45 + H / 2), (L / 2, W / 2, H / 2), BODY, parent=root)
    prim('box', nm + '_band', (0, 0, 0.8), (L / 2 + 0.01, W / 2 + 0.01, 0.3), BAND, parent=root)['same_idx'] = nm + '_body'
    prim('box', nm + '_top', (0, 0, 0.45 + H - 0.15), (L / 2 + 0.01, W / 2 + 0.01, 0.16), TOPB, parent=root)['same_idx'] = nm + '_body'
    for sd in (-1, 1):
        prim('box', f'{nm}_win{sd}', (-0.3, sd * (W / 2 + 0.012), 2.35), (L / 2 - 1.2, 0.01, 0.62), GLASS, parent=root)['same_idx'] = nm + '_body'
        for i in range(5):
            prim('box', f'{nm}_mul{sd}_{i}', (-4.0 + i * 1.9, sd * (W / 2 + 0.02), 2.35), (0.05, 0.01, 0.62), BODY, parent=root)['same_idx'] = nm + '_body'
        t = text(f'{nm}_t{sd}', '3M', (-3.6, sd * (W / 2 + 0.03), 1.45), 0.7, toon('bustxt', hx('2c3e66'), mottle=0.0),
                 rot=(math.radians(90), 0, 0 if sd < 0 else math.pi)); t['same_idx'] = nm + '_body'; t.parent = root
    prim('box', nm + '_wind', (L / 2 + 0.012, 0, 2.15), (0.01, W / 2 - 0.12, 0.95), GLASS, parent=root)['same_idx'] = nm + '_body'
    prim('box', nm + '_dest', (L / 2 + 0.02, 0, 3.2), (0.01, 1.0, 0.18), toon('dest', hx('2a2430'), mottle=0.0), parent=root)
    d_ = text(nm + '_destt', '3M 梅窩 MUI WO', (L / 2 + 0.035, 0, 3.2), 0.24, glow('ledamber', hx('ffc46a'), 1.1), rot=(math.radians(90), 0, math.pi / 2)); d_.parent = root
    prim('box', nm + '_door', (L / 2 - 1.3, -(W / 2 + 0.02), 1.55), (0.55, 0.01, 1.05), DARK, parent=root)['same_idx'] = nm + '_body'
    for i, x in enumerate((-3.6, 3.7)):
        for sd in (-1, 1):
            prim('cyl', f'{nm}_wh{i}{sd}', (x, sd * 1.12, 0.5), (0.5, 0.5, 0.15), DARK, rot=(math.pi / 2, 0, 0), seg=12, parent=root)
    rr = random.Random(31)
    for i in range(6):
        if rr.random() < 0.8:
            prim('sph', f'{nm}_pax{i}', (-4.0 + i * 1.5, -0.55, 2.35), (0.12, 0.12, 0.15), toon('hair', P['hair']), parent=root, seg=8)
    for sd in (-1, 1): prim('box', f'{nm}_hl{sd}', (L / 2 + 0.03, sd * 0.9, 0.95), (0.02, 0.2, 0.1), glow('headl', hx('fff3d6'), 1.2), parent=root, coll=NOINK)
    return root
BUS = bus3m('bus3m')
BUS.rotation_euler = (0, -math.atan(G), 0)
bxe = f'({STOPX:.1f}-34*max(0,(252-frame)/45)**1.6)'
drv(BUS, 'location', 0, bxe)
BUS.location.y = -1.9
drv(BUS, 'location', 2, f'{G}*{bxe}+0.05')
# the AFCD guide stand: green canopy, table of leaflets, A-board, a guide in khaki talking to hikers
AX, AY = -6.0, 6.4
AZ = G * AX
prim('box', 'standpad', (AX, AY + 1.5, AZ - 0.02), (5.0, 3.2, 0.1), CONC)
for sx in (-1, 1):
    for sy in (-1, 1): rod(f'cleg{sx}{sy}', (AX + sx * 1.6, AY + sy * 1.6, AZ), (AX + sx * 1.6, AY + sy * 1.6, AZ + 2.4), 0.04, STEELW)
canopy = prim('box', 'canopy', (AX, AY, AZ + 2.5), (1.75, 1.75, 0.08), AFG)
for sy in (-1, 1): prim('box', f'canv{sy}', (AX, AY + sy * 1.75, AZ + 2.3), (1.75, 0.02, 0.18), AFG)
prim('cone', 'canpk', (AX, AY, AZ + 2.85), (1.75, 1.75, 0.3), AFG, seg=4, rot=(0, 0, math.pi / 4))
sign('afcdban', 'Silvergrass guide', '芒草導賞', (AX, AY - 1.8, AZ + 2.3), 3.2, 0.62, col=AFG, en_s=0.2, zh_s=0.3)
boxes_obj('tableC', [(AX, AY + 0.3, AZ + 0.72, 2.2, 0.8, 0.06, 0), (AX - 0.95, AY + 0.3, AZ + 0.36, 0.06, 0.7, 0.72, 1), (AX + 0.95, AY + 0.3, AZ + 0.36, 0.06, 0.7, 0.72, 1)],
          [toon('tabw', hx('f3efe4')), STEELW])
for j in range(6): prim('box', f'leaf{j}', (AX - 0.8 + j * 0.32, AY + 0.25, AZ + 0.77), (0.1, 0.14, 0.01), [WHITE, toon('leafg', hx('cfe3c8')), CREAM][j % 3])
ab = empty('aboard', (AX + 2.6, AY - 1.3, AZ))
for sd in (-1, 1): prim('box', f'abp{sd}', (0, sd * 0.25, 0.6), (0.5, 0.03, 0.62), WOOD, rot=(sd * 0.22, 0, 0), parent=ab)
sign('abtxt', 'Weekends', '週末', (AX + 2.6, AY - 1.62, AZ + 0.75), 1.0, 0.6, col=BOARDW, txt=INKT, en_s=0.17, zh_s=0.26)
gd = person('guide', KHAKI, hx('4b4038'), walk=False, rr=random.Random(707), hair='cap', bag='', phase=0.4)
gd.location = (AX + 0.4, AY + 1.3, AZ); gd.rotation_euler = (0, 0, math.pi)
sh = bpy.data.objects['guide_sh1']; el = bpy.data.objects['guide_el1']
for o_ in (sh, el): o_.animation_data_clear()
drv(sh, 'rotation_euler', 0, '1.0+0.35*sin(frame*0.09)'); el.rotation_euler = (0.5, 0, 0)
for j, (dx, dy, rz) in enumerate([(-1.6, -2.4, 0.3), (-0.3, -2.9, 0.0), (1.2, -2.5, -0.35), (-2.6, -1.6, 0.8)]):
    v = person(f'listen{j}', CLO[(j * 2 + 3) % len(CLO)], P['pants'][(j + 1) % 4], walk=False, rr=random.Random(720 + j), phase=j, bag='back', hair=['pony', 'cap', 'short', 'long'][j])
    v.location = (AX + dx, AY + dy, AZ + 0.05); v.rotation_euler = (0, 0, rz)
    if j == 1: phone(f'listen{j}')
# the Lantau Trail gate behind the stand: two posts and a beam board where the steps start up the slope
LX, LY = -14.0, 12.5
LZ = hC(LX, LY)
for sd in (-1, 1): rod(f'ltpost{sd}', (LX + sd * 1.4, LY, LZ - 0.3), (LX + sd * 1.4, LY, LZ + 3.0), 0.14, WOOD)
sign('ltgate', 'Lantau Trail', '鳳凰徑', (LX, LY - 0.18, LZ + 2.6), 2.8, 0.85, col=WOOD, en_s=0.22, zh_s=0.34)
stp = [(LX + 0.3 * math.sin(k * 0.4), LY + 0.6 + k * 0.75, hC(LX, LY + 0.6 + k * 0.75) + 0.05, 1.3, 0.5, 0.14, 0) for k in range(30)]
boxes_obj('ltsteps', stp, [STONE])
for i in range(3):
    rr = random.Random(950 + i)
    p_ = person(f'up{i}', rr.choice(CLO), rr.choice(P['pants']), speed=0.7, phase=rr.uniform(0, 6), rr=rr, bag='back', hair=['cap', 'pony', 'short'][i])
    T = p_['T']; ye = f'({LY + 0.5:.2f}+(({1.0 + i * 6.0:.2f}+0.7*{T})%21.0))'
    p_.location.x = LX + (0.3 if i % 2 else -0.3)
    drv(p_, 'location', 1, ye)
    drv(p_, 'location', 2, f'(0.42*max(0,{ye}-13)+{G * LX:.3f}+0.1)')
    p_.rotation_euler = (0, 0, 0)
gc = random.Random(31)
for i in range(420):
    x = gc.uniform(-110, 80); y = gc.uniform(-60, 95)
    if -10 < y < 14.5: continue
    if abs(x - LX) < 2.5 and y < 40: continue
    clump(x, y, hC(x, y) - 0.05, s=gc.uniform(0.9, 1.5), rr=gc, wx=3000.0)
prim('sph', 'peakC', (-40, 330, -40), (420, 140, 230), toon('peakc', hx('b9a774'), mottle=0.06), seg=24)
prim('sph', 'peakC2', (260, 380, -40), (300, 120, 170), toon('peakc2', hx('c2b585'), mottle=0.05), seg=20)
setclose(SC_, _b)

# =============== SET D: the trailhead board - sunset 5:44 pm clock, water, grippy shoes, no hiking in a storm warning ===============
EY = -300.0
SE, _b = setgroup('SETE', (BX, EY, 0))
terrain('groundD', lambda x, y: (max(0.0, y - 8.0) * 0.35 + 0.5 * math.sin(0.2 * x) * min(1, max(0, y - 8) / 5)), -60, 60, -30, 70, 2.0, SLOPE,
        matfn=lambda x, y: 3 if y < 8 else 0, mats=[SLOPE, PATHM, SAND, SLOPEG])
prim('box', 'padD', (0, 0, 0.02), (6.0, 5.0, 0.08), PAVE, coll=GROUND)
# pavilion
for sx in (-1, 1):
    for sy in (-1, 1): prim('box', f'pvpost{sx}{sy}', (sx * 4.2, 1.0 + sy * 2.6, 1.5), (0.14, 0.14, 1.5), toon('pvred', hx('a8352d')))
prim('box', 'pvbeam', (0, 1.0, 3.05), (4.6, 3.0, 0.14), toon('pvbeam', hx('8a3a2c')))
prim('cone', 'pvroof', (0, 1.0, 3.75), (6.4, 4.2, 0.7), toon('pvroof', hx('3f7a5c')), seg=4, rot=(0, 0, math.pi / 4))
# the board between the back posts
BRD = (0, 3.45, 1.85)
prim('box', 'boardD', BRD, (3.0, 0.08, 1.45), toon('boardd', hx('f3ead4'), mottle=0.03))
prim('box', 'boardDf', (BRD[0], BRD[1] + 0.02, BRD[2]), (3.15, 0.06, 1.58), WOOD)
for sx in (-1, 1): prim('box', f'brdleg{sx}', (sx * 2.9, BRD[1], 0.6), (0.1, 0.1, 0.6), WOOD)
text('brd_t1', '日落 SUNSET 5:44 pm', (BRD[0] + 0.9, BRD[1] - 0.1, BRD[2] + 1.0), 0.34, INKT)
text('brd_t2', '帶夠水  Water', (BRD[0] + 0.9, BRD[1] - 0.1, BRD[2] + 0.4), 0.28, toon('brdblue', hx('2f5d8a'), mottle=0.0))
text('brd_t3', '防滑鞋  Grippy shoes', (BRD[0] + 0.9, BRD[1] - 0.1, BRD[2] - 0.15), 0.28, toon('brdgrn', hx('2f6f52'), mottle=0.0))
text('brd_t4', '有警告唔好去  Storm warning: skip', (BRD[0] + 0.55, BRD[1] - 0.1, BRD[2] - 0.85), 0.24, REDT)
for k_ in range(4): bpy.data.objects[f'brd_t{k_ + 1}']['same_idx'] = 'boardD'
# clock on the board's left: 5:44
CK = (BRD[0] - 2.05, BRD[1] - 0.1, BRD[2] + 0.15)
prim('cyl', 'clockrim', CK, (0.82, 0.82, 0.06), DARK, rot=(math.pi / 2, 0, 0), seg=32)
prim('cyl', 'clockface', (CK[0], CK[1] - 0.07, CK[2]), (0.74, 0.74, 0.02), toon('clockw', hx('fbf8f0'), mottle=0.0), rot=(math.pi / 2, 0, 0), seg=32, coll=NOINK)
for k in range(12):
    a = k * math.pi / 6
    prim('box', f'tick{k}', (CK[0] + 0.62 * math.sin(a), CK[1] - 0.1, CK[2] + 0.62 * math.cos(a)), (0.025, 0.01, 0.08 if k % 3 == 0 else 0.045), INKT, rot=(0, a, 0), coll=NOINK)
HA = ((5 + 44 / 60) / 12) * 2 * math.pi; MA = (44 / 60) * 2 * math.pi
hh = empty('hourp', (CK[0], CK[1] - 0.12, CK[2])); hh.rotation_euler = (0, HA, 0)
prim('box', 'hourh', (0, 0, 0.19), (0.035, 0.01, 0.2), INKT, parent=hh, coll=NOINK)
mm = empty('minp', (CK[0], CK[1] - 0.13, CK[2]))
drv(mm, 'rotation_euler', 1, f'{MA:.4f}-0.004*max(0,440-frame)')
prim('box', 'minh', (0, 0, 0.28), (0.025, 0.01, 0.3), REDT, parent=mm, coll=NOINK)
prim('cyl', 'clockpin', (CK[0], CK[1] - 0.15, CK[2]), (0.045, 0.045, 0.01), INKT, rot=(math.pi / 2, 0, 0), seg=10, coll=NOINK)
# bench with water bottles and a pair of trail shoes; a hiker sitting, one filling up
boxes_obj('benchD', [(-2.2, -0.8, 0.45, 2.4, 0.5, 0.08, 0), (-3.2, -0.8, 0.22, 0.08, 0.45, 0.44, 0), (-1.2, -0.8, 0.22, 0.08, 0.45, 0.44, 0)], [WOOD])
for j, x in enumerate((-2.9, -2.6)):
    prim('cyl', f'bottle{j}', (x, -0.75, 0.66), (0.06, 0.06, 0.15), toon('bottle', hx('5fa0d0'), mottle=0.02), seg=10)
    prim('cyl', f'bcap{j}', (x, -0.75, 0.83), (0.035, 0.035, 0.025), toon('bcap', hx('2c3e66')), seg=8)
for j, x in enumerate((-1.75, -1.5)):
    boxes_obj(f'shoe{j}', [(x, -0.4, 0.06, 0.12, 0.3, 0.06, 0), (x, -0.43, 0.13, 0.11, 0.18, 0.05, 1)], [toon('sole', hx('3a3640')), toon('shoeup', hx('d9643a'))])
st_ = person('sitter', hx('4d7a5a'), hx('34374a'), walk=False, sit=True, rr=random.Random(811), hair='cap', bag='back', seat=0.49)
st_.location = (-1.95, -0.85, 0); st_.rotation_euler = (0, 0, 0.0)
for i, (y, x0, d) in enumerate([(-3.0, -12, 1), (-2.2, 6, -1), (-4.2, -2, 1)]):
    x_walker(70 + i, y, x0, d, 1.0, -16.0, 16.0, kid=(i == 2))
carrier('xw71', random.Random(1))
dr = random.Random(5)
for i in range(160):
    x = dr.uniform(-55, 55); y = dr.uniform(6, 60)
    clump(x, y, max(0.0, y - 8.0) * 0.35 + 0.5 * math.sin(0.2 * x) * min(1, max(0, y - 8) / 5) - 0.05, s=dr.uniform(0.9, 1.4), rr=dr)
SUND = prim('sph', 'sunD', (-140, 520, 60), (16, 16, 16), SUNM, seg=16, coll=NOINK)
drv(SUND, 'location', 2, '75-0.12*(frame-381)')
prim('sph', 'ridgeD', (40, 420, -30), (380, 90, 120), toon('ridged', hx('a99c72'), mottle=0.05), seg=20)
setclose(SE, _b)

# ---------------- cameras (15 fps plate, 489 frames) ----------------
def hAz(x, y): return hA(x, y)
C1 = cam('S1', [(0, (14, -4.2, Hc(14) + 1.9), (-60, 1.5, Hc(-60) + 2.5)), (44, (10, -3.9, Hc(10) + 1.9), (-62, 1.5, Hc(-62) + 2.5))], lens=26)          # hook: silvergrass ridge
C2 = cam('S2', [(45, (BX - 15.5, -7.5, G * -15.5 + 1.9), (BX - 5.0, 8.0, G * -5.0 + 1.5)), (140, (BX - 13.5, -7.0, G * -13.5 + 1.9), (BX - 5.0, 8.0, G * -5.0 + 1.5))], lens=24)  # AFCD guide stand
xc = lambda f: -44 + 1.04 * (f - 141)
C3 = cam('S3', [(141, (xc(141), SY - 24, 5.5), (xc(141) + 1, SY + 5, 6.0)), (206, (xc(206), SY - 23, 5.7), (xc(206) + 1, SY + 5, 6.2))], lens=28)      # Tung Chung Line
C4 = cam('S4', [(207, (BX + 26, -10.5, G * 26 + 2.0), (BX + 3.0, -1.0, G * 3 + 2.2)), (266, (BX + 24.5, -10.0, G * 24.5 + 2.0), (BX + 4.0, -1.0, G * 4 + 2.2))], lens=24)  # bus 3M at the stop
C5 = cam('S5', [(267, (-8, -3.6, Hc(-8) + 1.6), (-32, 0.6, Hc(-32) + 1.3)), (322, (-11, -3.6, Hc(-11) + 1.6), (-35, 0.6, Hc(-35) + 1.3))], lens=24)    # hikers on the steps
C6 = cam('S5b', [(323, (-18, -12, Hc(-18) + 5.5), (-36, 22, Hc(-36) - 6.0)), (380, (-21, -12, Hc(-21) + 5.7), (-38, 22, Hc(-38) - 6.0))], lens=22)  # stone huts, the sea below
C7 = cam('S6', [(381, (BX - 1.2, EY - 8.8, 1.75), (BX - 0.6, EY + 3.4, 2.0)), (488, (BX - 0.8, EY - 7.2, 1.8), (BX - 0.6, EY + 3.4, 2.0))], lens=24)  # trailhead board
for c in (C1, C3, C5, C6): c.data.clip_end = 3000
for f, c in ((0, C1), (45, C2), (141, C3), (207, C4), (267, C5), (323, C6), (381, C7)):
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
sc.frame_end = 488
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

sc.frame_end = 488
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

