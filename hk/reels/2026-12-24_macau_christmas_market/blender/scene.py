# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1217)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = 580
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
SKYE = [e.elements[i] for i in range(4)]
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
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size * FS
    cu.font = FONT; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu); ob.location = loc; ob.rotation_euler = rot
    cu.materials.append(mat); coll.objects.link(ob); return ob

FONT = bpy.data.fonts.load(ZH_FONT); FS = 1.0
_t = text('fs_probe', '國國國國', (0, 0, 0), 1.0, None); bpy.context.view_layer.update(); FS = 3.94 / _t.dimensions.x; print('FS', FS); bpy.data.objects.remove(_t)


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
        if ob not in before and ob.parent is None and ob is not root and ob.type != 'CAMERA' and not ob.name.endswith('_tgt'): ob.parent = root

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

def sky(f, *cols):
    """hold a 4-stop sky (horizon -> overhead) from frame f on"""
    for i, c in enumerate(cols):
        path = f'nodes["{cr.name}"].color_ramp.elements[{i}].color'
        SKYE_ = cr.color_ramp.elements[i]; SKYE_.color = tuple(hx(c)) + (1,)
        SKYE_.keyframe_insert('color', frame=f)
    for fc_ in nt.animation_data.action.fcurves:
        for kp in fc_.keyframe_points: kp.interpolation = 'CONSTANT'
DAY = ('f2ecdc', 'd3e2ea', '96bbe2', '6a9edb'); GOLDEN = ('fbd9a4', 'f4c79c', 'b9b4c8', '7e9ccc')
SUNSET = ('ffb067', 'f59a6e', 'b98aa6', '6b78ae'); DUSK = ('e79a78', 'b47f98', '64629a', '34406f')
def palm(nm, x, y, h, lean=0.6, z=0):
    root = empty(nm, (x, y, z)); n_ = 7
    for i in range(n_):
        t = i / n_; prim('cyl', f'{nm}_t{i}', (lean * t * t, 0, h * (t + 0.5 / n_)), (0.17 - 0.06 * t, 0.17 - 0.06 * t, h / n_ / 2 + 0.05), toon('trunk', hx('a5815c')), seg=8, parent=root)
    top = empty(nm + '_top', (lean, 0, h), parent=root); drv(top, 'rotation_euler', 1, f'0.05*sin(frame*0.09+{x:.1f})')
    for k in range(9):
        a = k * 2 * math.pi / 9
        for j, (r_, dz, L_) in enumerate(((0.75, 0.22, 0.85), (2.0, -0.12, 0.75), (2.95, -0.85, 0.6))):
            prim('box', f'{nm}_f{k}{j}', (r_ * math.cos(a), r_ * math.sin(a), dz), (L_, 0.26 - 0.06 * j, 0.03), toon('palmg%d' % (k % 2), hx(('4f9a5a', '3f8450')[k % 2])), rot=(0, (-0.25, 0.5, 0.95)[j], a), parent=top)
    return root
def reach(nm, side, a1=1.25, a2=0.25, z=0):
    for o_, r_ in ((bpy.data.objects[f'{nm}_sh{side}'], (a1, 0, z)), (bpy.data.objects[f'{nm}_el{side}'], (a2, 0, 0))):
        if o_.animation_data: o_.animation_data_clear()
        o_.rotation_euler = r_
def still(nm, x, y, rz, seed=None, **k):
    rr = random.Random(seed if seed is not None else nm)
    kid = k.pop('kid', False)
    if kid: k['scale'] = 0.64
    p = person(nm, k.pop('cloth', None) or rr.choice(CLO), k.pop('pants', None) or rr.choice(P['pants']), walk=False, rr=rr, phase=rr.uniform(0, 6), **k)
    p.location = (x, y, 0); p.rotation_euler = (0, 0, rz)
    if kid: bpy.data.objects[f'{nm}_hd'].scale = (1.3,) * 3
    return p
def tree_round(nm, x, y, s=1.0, z=0):
    prim('cyl', nm + 't', (x, y, z + 1.2 * s), (0.16 * s, 0.16 * s, 1.2 * s), toon('trunkd', hx('7a5a44')), seg=8)
    for i, (dx, dy, dz, r_) in enumerate(((0, 0, 3.2, 1.5), (0.9, 0.3, 2.8, 1.0), (-0.9, -0.2, 2.9, 1.1))):
        prim('sph', f'{nm}l{i}', (x + dx * s, y + dy * s, z + dz * s), (r_ * s, r_ * s, r_ * 0.85 * s), toon('leaf%d' % (i % 2), hx(('5f9160', '4f8154')[i % 2])), seg=12)
CUR = [0, 0, 0]; SHOTS = []
def begin(nm, loc):
    global CUR; CUR = list(loc); return setgroup(nm, loc)
def shot(nm, f0, f1, p0, l0, p1, l1, lens=24, off=None):
    o = off or CUR; a = lambda p: tuple(p[i] + o[i] for i in range(3))
    c = cam(nm, [(f0, a(p0), a(l0)), (f1, a(p1), a(l1))], lens); SHOTS.append((f0, c))
def cut():
    SHOTS.sort(key=lambda s: s[0])
    for f, c in SHOTS: sc.timeline_markers.new(c.name, frame=f).camera = c
    sc.camera = SHOTS[0][1]
def mesh(nm, vs, fs, mats, mi=None, coll=INK, parent=None):
    me = bpy.data.meshes.new(nm); me.from_pydata(vs, [], fs); me.update()
    for m_ in mats: me.materials.append(m_)
    if mi:
        for p_, i_ in zip(me.polygons, mi): p_.material_index = i_
    ob = bpy.data.objects.new(nm, me); coll.objects.link(ob)
    if parent: ob.parent = parent
    return ob
def hill(nm, x, y, sx, sy, h, m, z=-1): return prim('sph', nm, (x, y, z), (sx, sy, h), m, seg=24)
def walkto(nm, x0, y0, x1, y1, f0, f1, seed=1, **k):
    """walks x0,y0 -> x1,y1 over f0..f1 with gait"""
    rr = random.Random(seed); kid = k.pop('kid', False); d = math.hypot(x1 - x0, y1 - y0); sp = d / ((f1 - f0) / 15)
    p = person(nm, k.pop('cloth', None) or rr.choice(CLO), k.pop('pants', None) or rr.choice(P['pants']), scale=0.64 if kid else rr.uniform(0.94, 1.03), speed=sp, phase=rr.uniform(0, 6), rr=rr, bag=k.pop('bag', None), **k)
    if kid: bpy.data.objects[f'{nm}_hd'].scale = (1.3,) * 3
    drv(p, 'location', 0, f'{x0}+{(x1 - x0) / (f1 - f0):.5f}*(frame-{f0})'); drv(p, 'location', 1, f'{y0}+{(y1 - y0) / (f1 - f0):.5f}*(frame-{f0})')
    p.rotation_euler = (0, 0, math.atan2(-(x1 - x0), y1 - y0)); return p
def coach(nm, body, band, side, dest, txt):
    root = empty(nm); L, W, H = 11.4, 2.5, 3.1
    def pp(*a, **k):
        o = prim(*a, parent=root, **k); return o
    pp('box', nm + '_body', (0, 0, 0.42 + H / 2), (L / 2, W / 2, H / 2), body)
    for n_, a in (('band', ((0, 0, 0.85), (L / 2 + .01, W / 2 + .012, 0.16), band)), ('roof', ((0, 0, 3.62), (L / 2 - .5, W / 2 - .15, .12), WHITE))): pp('box', nm + '_' + n_, *a)
    for sd in (-1, 1):
        a_ = pp('box', f'{nm}_win{sd}', (-0.5, sd * (W / 2 + .012), 2.72), (L / 2 - 1.1, .01, .52), GLASS); a_['same_idx'] = nm + '_body'
        for i in range(5): pp('box', f'{nm}_mu{sd}{i}', (-4.2 + i * 1.75, sd * (W / 2 + .02), 2.72), (.05, .012, .52), body)
        t = text(f'{nm}_t{sd}', side, (-0.6, sd * (W / 2 + .03), 1.94), 0.5, txt, rot=(math.radians(90), 0, 0 if sd < 0 else math.pi)); t.parent = root; t['same_idx'] = nm + '_body'
        for x in (-3.6, 3.7):
            pp('cyl', f'{nm}_wh{x}{sd}', (x, sd * 1.13, .5), (.5, .5, .16), DARK, rot=(math.pi / 2, 0, 0), seg=16); pp('cyl', f'{nm}_hb{x}{sd}', (x, sd * 1.3, .5), (.22, .22, .02), STEELW, rot=(math.pi / 2, 0, 0), seg=10)
    pp('box', nm + '_door', (4.95, W / 2 + .03, 1.75), (.48, .02, 1.25), DARK); pp('box', nm + '_doorl', (4.95, W / 2 + .06, 2.0), (.36, .02, .85), GLASS)
    pp('box', nm + '_wind', (L / 2 + .012, 0, 2.25), (.01, W / 2 - .12, .85), GLASS)
    pp('box', nm + '_dest', (L / 2 + .02, 0, 3.28), (.01, 1.05, .2), INKT)
    t = text(nm + '_dt', dest, (L / 2 + .04, 0, 3.28), .27, YEL, rot=(math.radians(90), 0, math.pi / 2)); t.parent = root; t['same_idx'] = nm + '_dest'
    for sd in (-1, 1): pp('box', f'{nm}_lamp{sd}', (L / 2 + .02, sd * .85, .95), (.015, .22, .11), YEL)
    rr = random.Random(7)
    for i in range(6): pp('sph', f'{nm}_px{i}', (-4.9 + i * 1.6, 1.29, 2.55), (.13, .02, .17), toon('hair', P['hair']), seg=8)
    return root
def car(nm, col, loc, L=4.4):
    root = empty(nm, loc)
    prim('box', nm + '_b', (0, 0, 0.65), (L / 2, 0.9, 0.38), toon('car_' + nm[-1], col), parent=root)
    prim('box', nm + '_c', (-0.2, 0, 1.25), (L * 0.28, 0.78, 0.26), GLASS, parent=root)
    for x in (-L * 0.32, L * 0.32):
        for sd in (-1, 1): prim('cyl', f'{nm}_w{x:.1f}{sd}', (x, sd * 0.85, 0.32), (0.32, 0.32, 0.1), DARK, rot=(math.pi / 2, 0, 0), seg=8, parent=root)
    return root


WOOD = toon('wood', hx('9a6c48')); GREEN = toon('green', hx('3f7a52'))
def xtree(nm, x, y, h=4.3):
    prim('cyl', nm + '_t', (x, y, .3), (.14, .14, .3), WOOD, seg=8); BC = [RED, GOLD, WHITE, TEAL]
    for i, (z, r_, hh) in enumerate(((.55, 1.35, 1.6), (1.55, 1.05, 1.45), (2.5, .72, 1.3))): prim('cone', f'{nm}_c{i}', (x, y, z + hh / 2), (r_, r_, hh / 2), GREEN, seg=14)
    for j in range(26):
        t = j / 26; a_ = j * 2.4; z = .75 + t * 2.7; r_ = 1.28 * (1 - t) + .16; prim('sph', f'{nm}_b{j}', (x + r_ * math.cos(a_), y + r_ * math.sin(a_), z), (.09,) * 3, BC[j % 4], seg=8)
    prim('ico', nm + '_star', (x, y, 4.0), (.2, .2, .24), YEL)
def hold(nm, col='f2ead8'):
    sh = bpy.data.objects[f'{nm}_sh1']; el = bpy.data.objects[f'{nm}_el1']
    for o_ in (sh, el): o_.animation_data_clear()
    sh.rotation_euler = (0.55, 0, 0.1); el.rotation_euler = (1.2, 0, 0)
    prim('box', f'{nm}_card', (0, 0.03, -0.29), (0.05, 0.006, 0.034), toon('cd' + col, hx(col), mottle=0.0), parent=el)
def wy(nm, i, x, y0, sp, lo, hi, kid=False, d=1, card=None):
    rr = random.Random(700 + i); s = 0.62 if kid else rr.uniform(0.93, 1.04)
    p = person(nm, rr.choice(CLO), rr.choice(P['pants']), scale=s, speed=sp, phase=rr.uniform(0, 6), rr=rr, bag=('' if kid else None), hair=(rr.choice(['short', 'pony']) if kid else None))
    if kid: bpy.data.objects[f'{nm}_hd'].scale = (1.3, 1.3, 1.3)
    drv(p, 'location', 0, f'{x:.2f}+0.05*sin(frame*0.04+{i})'); drv(p, 'location', 1, f'({lo:.2f}+(({y0 - lo:.2f}+{d * sp:.3f}*{p["T"]})%{hi - lo:.2f}))')
    p.rotation_euler = (0, 0, 0 if d > 0 else math.pi)
    if card and not kid: hold(nm, card)
    return p
def santahat(nm):
    h = bpy.data.objects[f'{nm}_hd']; prim('cone', nm + '_sh', (0, -.01, .27), (.1, .1, .11), RED, parent=h, seg=10); prim('cyl', nm + '_sb', (0, -.005, .17), (.108, .112, .025), WHITE, parent=h, seg=12); prim('sph', nm + '_sp', (0, -.02, .39), (.035,) * 3, WHITE, parent=h, seg=8)
# =============== frame plan (15 fps) ===============
F = dict(S1=0, S1b=22, S2=38, S3=102, S3b=131, S4=161, S5=202, S5b=253, S6=304, S7=388, S8=439, S8b=476, S9=509, S10=531); END = 581
for k_, c_ in (('S1', DUSK), ('S2', GOLDEN), ('S3', DAY), ('S4', GOLDEN), ('S5', GOLDEN), ('S5b', DUSK), ('S6', DAY), ('S8b', DUSK), ('S10', DUSK)): sky(F[k_], *c_)
WOOD = toon('wood', hx('9a6c48')); WOODD = toon('woodd', hx('74503a')); GREEN = toon('green', hx('3f7a52')); SNOW = toon('snow', hx('f7f6f2'), mottle=.03); HEDGE = toon('hedge', hx('4f8a58'), mottle=.12)
MAR = toon('maroon', hx('b4483f')); OCH = toon('ochre', hx('eebc55')); PINKM = toon('pinkm', hx('eaa99c')); PALE = toon('pale', hx('f6ead0')); MINT = toon('mint', hx('9cc4a8')); SHUTG = toon('shutg', hx('3d6b58')); WIND = toon('wind', hx('5b6478')); WLIT = glow('wlit', hx('ffd890'), 1.0)
TERR = toon('terr', hx('b06a4a'))
def facade(nm, x, y, w, h, col, floors=2, bays=5, rz=0, arcade=False, ped=True, lit=.35):
    """Macau neoclassical front (facing -y): coloured render, white pilasters, cornices, arched windows with green shutters"""
    r = empty(nm, (x, y, 0)); r.rotation_euler = (0, 0, rz); fh = h / floors; bw = w / bays; b = [(0, 4, h / 2, w, 8, h, 0)]; rr = random.Random(nm)
    for i in range(floors + 1): b.append((0, -.12, max(.25, i * fh), w + .3, .5, .4 if i else .5, 1))
    for i in range(bays + 1): b.append((-w / 2 + i * bw, -.1, h / 2, .34, .34, h, 1))
    for f in range(floors):
        for i in range(bays):
            xx = -w / 2 + (i + .5) * bw; zz = f * fh + fh * .47
            if f == 0 and arcade: b.append((xx, -.06, fh * .42, bw * .68, .1, fh * .84, 3)); continue
            b.append((xx, -.06, zz, bw * .56, .12, fh * .68, 1)); b.append((xx, -.14, zz - .05, bw * .3, .1, fh * .56, 4 if rr.random() < lit else 3))
            for s in (-1, 1): b.append((xx + s * bw * .235, -.18, zz - .05, bw * .13, .08, fh * .56, 2))
            if f: b.append((xx, -.4, f * fh + .55, bw * .62, .5, .1, 1)); b.append((xx, -.62, f * fh + .85, bw * .62, .06, .5, 2))
    boxes_obj(nm + '_b', b, [col, WHITE, SHUTG, WIND, WLIT]).parent = r
    for f in range(floors):
        for i in range(bays):
            xx = -w / 2 + (i + .5) * bw; o = prim('cyl', f'{nm}_a{f}{i}', (xx, -.03, (f * fh + fh * .84)), (bw * (.34 if f == 0 and arcade else .28), bw * (.34 if f == 0 and arcade else .28), .1), WIND if f == 0 and arcade else WHITE, rot=(math.pi / 2, 0, 0), seg=16, parent=r)
    if ped:
        mesh(nm + '_p', [(-w * .22, -.3, h + .2), (w * .22, -.3, h + .2), (0, -.3, h + 2), (-w * .22, .5, h + .2), (w * .22, .5, h + .2), (0, .5, h + 2)], [(0, 1, 2), (4, 3, 5), (1, 4, 5, 2), (3, 0, 2, 5)], [WHITE], parent=r)
    mesh(nm + '_r', [(-w / 2, 0, h + .2), (w / 2, 0, h + .2), (w / 2, 8, h + .2), (-w / 2, 8, h + .2), (-w / 2 + 3, 4, h + 2.2), (w / 2 - 3, 4, h + 2.2)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], [TERR], parent=r)
    return r
def calcada(name, sc_=1.0):
    """Portuguese wave paving: alternating black and white sine bands"""
    mt = bpy.data.materials.new(name); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear(); L = n.links.new
    g = n.nodes.new('ShaderNodeNewGeometry'); s = n.nodes.new('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], s.inputs[0])
    def M(op, a, b=None):
        m = n.nodes.new('ShaderNodeMath'); m.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: L(v, m.inputs[i])
        return m.outputs[0]
    wv = M('MULTIPLY', M('SINE', M('MULTIPLY', s.outputs['X'], 1.5 * sc_)), .42 / sc_); u = M('FRACT', M('MULTIPLY', M('ADD', s.outputs['Y'], wv), .42 * sc_)); st = M('GREATER_THAN', u, .72)
    mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(st, mx.inputs['Factor']); mx.inputs['A'].default_value = hx('efe6d4') + (1,); mx.inputs['B'].default_value = hx('6d6870') + (1,)
    em = n.nodes.new('ShaderNodeEmission'); o = n.nodes.new('ShaderNodeOutputMaterial'); L(mx.outputs['Result'], em.inputs['Color']); L(em.outputs[0], o.inputs['Surface']); return mt
CALC = calcada('calc', 1.5)
def carousel(nm, x, y, s=1.0):
    r = empty(nm, (x, y, 0)); r.scale = (s,) * 3; t = empty(nm + '_t', (0, 0, 0), parent=r); drv(t, 'rotation_euler', 2, 'frame*0.055')
    prim('cyl', nm + 'b0', (0, 0, .15), (4.3, 4.3, .15), RED, parent=r, seg=40); prim('cyl', nm + 'b1', (0, 0, .36), (4.0, 4.0, .08), GOLD, parent=t, seg=40); prim('cyl', nm + 'b2', (0, 0, .46), (3.85, 3.85, .04), CREAM, parent=t, seg=40)
    n = 16; pts = lambda R_, z: [(R_ * math.cos(2 * math.pi * i / n), R_ * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    mesh(nm + 'roof', pts(4.35, 4.3) + [(0, 0, 6.3)], [(i, (i + 1) % n, n) for i in range(n)], [RED, WHITE], [i % 2 for i in range(n)], parent=t)
    mesh(nm + 'val', pts(4.38, 4.35) + pts(4.38, 3.75), [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], [GOLD, TEAL], [i % 2 for i in range(n)], parent=t)
    for i in range(n):
        a = 2 * math.pi * i / n; prim('sph', f'{nm}bl{i}', (4.42 * math.cos(a), 4.42 * math.sin(a), 3.75), (.12,) * 3, BULBM, coll=NOINK, parent=t, seg=8); prim('sph', f'{nm}sc{i}', (4.42 * math.cos(a), 4.42 * math.sin(a), 4.36), (.1,) * 3, BULBM, coll=NOINK, parent=t, seg=8)
    prim('sph', nm + 'fin', (0, 0, 6.45), (.22, .22, .3), GOLD, parent=t, seg=12)
    prim('cyl', nm + 'core', (0, 0, 2.1), (1.15, 1.15, 1.7), CREAM, parent=t, seg=12)
    for i in range(6):
        a = i * math.pi / 3; prim('box', f'{nm}pn{i}', (1.17 * math.cos(a), 1.17 * math.sin(a), 2.2), (.05, .42, 1.0), (PINKM, TEAL)[i % 2], rot=(0, 0, a), parent=t)
    HC = [WHITE, toon('hb', hx('b98a5f')), toon('hg', hx('c9ccd2')), PINKM, toon('hy', hx('f2d58a'))]; rr = random.Random(5)
    for i in range(10):
        a = 2 * math.pi * i / 10; h = empty(f'{nm}h{i}', (3.05 * math.cos(a), 3.05 * math.sin(a), 1.35), parent=t); h.rotation_euler = (0, 0, a + math.pi / 2); m = HC[i % 5]; q = f'{nm}h{i}'
        drv(h, 'location', 2, f'1.4+0.22*sin(frame*0.2+{i * 2.1:.1f})')
        prim('cyl', q + 'pole', (0, 0, .7), (.04, .04, 2.0), GOLD, parent=h, seg=8)
        prim('sph', q + 'bd', (0, 0, 0), (.62, .24, .28), m, parent=h, seg=14); prim('cyl', q + 'nk', (.55, 0, .33), (.13, .12, .34), m, rot=(0, .55, 0), parent=h, seg=10); prim('sph', q + 'hd', (.85, 0, .62), (.27, .12, .14), m, rot=(0, .45, 0), parent=h, seg=12)
        prim('box', q + 'mn', (.45, 0, .45), (.06, .05, .36), WOODD, rot=(0, .55, 0), parent=h); prim('sph', q + 'tl', (-.68, 0, -.08), (.1, .08, .3), WOODD, rot=(0, .3, 0), parent=h, seg=8); prim('box', q + 'sd', (-.02, 0, .22), (.24, .26, .08), (RED, TEAL)[i % 2], parent=h)
        for lx, ro in ((.46, -.32), (.3, .22), (-.36, .3), (-.52, -.16)): prim('cyl', f'{q}l{lx}', (lx + .12 * (1 if ro < 0 else -1), .1 if lx > .35 or lx < -.45 else -.1, -.42), (.055, .055, .27), m, rot=(0, ro, 0), parent=h, seg=8)
        if i % 5 != 3:
            k = person(q + 'k', CLO[(i * 3 + 1) % len(CLO)], P['pants'][i % 4], scale=.62, walk=False, sit=True, rr=random.Random(i + 9), bag='', hair=('short', 'pony', 'bun')[i % 3], top='jacket', face=True); k.parent = h; k.location = (-.05, 0, -.3); k.rotation_euler = (0, 0, -math.pi / 2); bpy.data.objects[q + 'k_hd'].scale = (1.3,) * 3
            if i % 2 == 0: santahat(q + 'k')
            for s_ in (-1, 1): reach(q + 'k', s_, .9, .5)
    return r
CHN = [('聖誕禮物', 'GIFTS', RED), ('葡撻小食', 'SNACKS', YEL), ('手作', 'CRAFTS', TEAL), ('熱飲', 'HOT DRINKS', NAVY), ('玩具', 'TOYS', GREEN), ('甜品', 'SWEETS', MAR)]
def chalet(k, x, y, rz, n):
    """timber market hut with a snowy pitched roof, counter facing -y"""
    zh, en, col = CHN[n % 6]; q = f'ch{k}'; r = empty(q, (x, y, 0)); r.rotation_euler = (0, 0, rz)
    boxes_obj(q + 'b', [(0, .9, 1.3, 3.2, .1, 2.6, 0), (-1.55, 0, 1.3, .1, 1.9, 2.6, 0), (1.55, 0, 1.3, .1, 1.9, 2.6, 0), (0, -.95, .5, 3.2, .1, 1.0, 1), (0, -1.05, 1.03, 3.4, .6, .08, 2)] + [(sx * 1.55, -.95, 1.3, .16, .16, 2.6, 1) for sx in (-1, 1)] + [(-1.2 + i * .6, -1.02, .5, .05, .04, .95, 0) for i in range(5)], [WOOD, WOODD, CREAM]).parent = r
    mesh(q + 'r', [(-1.95, -1.6, 2.5), (1.95, -1.6, 2.5), (1.95, 1.2, 2.5), (-1.95, 1.2, 2.5), (-1.95, -.2, 3.75), (1.95, -.2, 3.75)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], [SNOW, WOOD], [0, 0, 1, 1], parent=r)
    b = prim('box', q + 's', (0, -1.62, 2.52), (1.75, .05, .33), col, parent=r)
    for dx, bd, sz in ((-.75, zh, .36), (.85, en, .25)):
        t = text(f'{q}t{sz}', bd, (dx, -1.69, 2.52), sz, WHITE if col is not YEL else INKT, rot=(math.radians(90), 0, 0)); t.parent = r; t['same_idx'] = q + 's'
    for i in range(7): prim('sph', f'{q}bl{i}', (-1.6 + i * .53, -1.66, 2.08), (.07,) * 3, BULBM, coll=NOINK, parent=r, seg=8)
    GM = [toon('gd%d' % i, c) for i, c in enumerate(P['goods'])]; rr = random.Random(k)
    for j in range(10):
        hh = rr.uniform(.07, .19); gx = -1.35 + j * .3
        prim('box', f'{q}g{j}', (gx, -1.05 + .12 * (j % 2), 1.07 + hh), (.11, .11, hh), GM[(k + j) % 6], parent=r)
        if j % 2: prim('box', f'{q}gr{j}', (gx, -1.05 + .12, 1.07 + hh), (.025, .115, hh + .005), WHITE, parent=r)
    v = still(q + 'v', 0, 0, math.pi, seed=700 + k, bag='', shadow=False, face=True); v.parent = r; v.location = (rr.uniform(-.7, .7), -.35, 0); santahat(q + 'v'); return r
# =============== SET T: Tap Seac Square ===============
T_, b0 = begin('TAP', (0, 0, 0))
prim('plane', 'tpave', (0, 0, 0), (70, 60, 1), CALC, coll=GROUND)
facade('tf0', -25, 24, 15, 9, OCH, 2, 5); facade('tf1', -8.5, 24, 15, 9.6, MAR, 2, 5); facade('tf2', 8.5, 24, 15, 9, OCH, 2, 5); facade('tf3', 25, 24, 15, 9.6, MAR, 2, 5)
facade('tf4', -36, 6, 22, 10, PALE, 2, 7, math.pi / 2); facade('tf5', 36, 6, 22, 10, OCH, 2, 7, -math.pi / 2)
boxes_obj('twr', [(-34, 66, 16, 16, 12, 32, 0), (-12, 66, 21, 14, 12, 42, 1), (12, 66, 17, 17, 12, 34, 0), (34, 66, 23, 14, 12, 46, 1)] + [(cx - 6 + i * 2.6, 59.6, 5 + j * 3.4, 1.4, .3, 1.7, 2 + (i * 7 + j * 5) % 3 // 2) for cx, m in ((-34, 8), (-12, 11), (12, 9), (34, 12)) for i in range(5) for j in range(m)], [toon('tw1', hx('d9cbb8')), toon('tw2', hx('c5bfc4')), WIND, WLIT])
carousel('car', 0, 0)
xtree('xt', -13, 10, 4.3); bpy.data.objects['xt_c0'].scale.x *= 1
for i, x in enumerate((-15, 15)): tree_round(f'tr{i}', x, 18, 1.5)
# entrance arch
boxes_obj('arch', [(-4.6, 12.7, 4, .5, .5, 8, 0), (4.6, 12.7, 4, .5, .5, 8, 0)], [RED]); sign('archs', 'Tap Seac Square Christmas Market', '塔石廣場 聖誕市集', (0, 12, 8.4), 10.5, 2.3, col=RED)
for k, (x, y, rz, n) in enumerate(((-10.5, 14.5, 0, 0), (-6.6, 14.5, 0, 1), (6.6, 14.5, 0, 2), (10.5, 14.5, 0, 3), (-13.5, 4, math.pi / 2, 4), (13.5, 4, -math.pi / 2, 5), (13.5, 0, -math.pi / 2, 0))): chalet(k, x, y, rz, n)
for i, (a, b) in enumerate((((-16, 11, 6.6), (-5, 11, 7.4)), ((5, 11, 7.4), (16, 11, 6.6)))): bulb_string(f'ts{i}', a, b, 14, sag=1.0)
for i in range(14): x_walker(i, (6.6, 8.2, 9.6, 10.8)[i % 4], -14 + i * 2.1, (1, -1)[i % 2], .8 + .05 * (i % 4), -15, 15, kid=(i % 5 == 3))
for i, (x, y, rz, kid) in enumerate(((-5.4, -1.8, -1.0, 0), (-5.9, -.9, -1.2, 1), (5.5, -1.5, 1.0, 0), (5.2, -2.5, .8, 1), (6.1, .3, 1.5, 0), (-3.2, -5.2, -.4, 0), (-2.5, -5.4, -.2, 1), (3.4, -5.0, .5, 0))):
    q = still(f'tw{i}', x, y, rz, seed=40 + i, kid=bool(kid), top='jacket')
    if i in (2, 5): phone(f'tw{i}')
santa = still('santa', -4.6, 6.2, math.pi + .3, cloth=hx('c8443a'), pants=hx('c8443a'), bag='', hair='short', top='jacket', face=True, scale=1.12, seed=3); santahat('santa'); prim('sph', 'sbeard', (0, .07, .02), (.1, .07, .11), WHITE, parent=bpy.data.objects['santa_hd'], seg=10); drv(bpy.data.objects['santa_sh1'], 'rotation_euler', 0, '2.5+0.3*sin(frame*0.5)')
shot('S1', 0, 21, (1.8, -11.6, 1.9), (0, 0, 3.6), (1.0, -10.6, 1.95), (0, 0, 3.5), 24)
shot('S1b', 22, 37, (3.2, -6.6, 2.1), (.4, -1.5, 2.0), (2.7, -6.3, 2.1), (.2, -1.5, 2.05), 26)
shot('S2', 38, 101, (-9.5, -13.5, 7.2), (-1.2, 8, 4.6), (-5.0, -12.5, 6.4), (-.6, 9, 5.0), 23)
shot('S10', F['S10'], END - 1, (7.0, -15.5, 4.6), (0, 6, 4.8), (5.6, -15.0, 4.5), (0, 6, 4.7), 24)
setclose(T_, b0)
# =============== SET R: the little train and the maze, same square ===============
R_, b0 = begin('RIDE', (400, 0, 0))
prim('plane', 'rpave', (0, -20, 0), (60, 100, 1), CALC, coll=GROUND)
for i, (x, c) in enumerate(((-25, MAR), (-8.5, OCH), (8, MAR), (24.5, OCH))): facade(f'rf{i}', x, 22, 15, 9.3, c, 2, 5)
boxes_obj('rtrk', [(0, 2 + s * .5, .06, 44, .08, .1, 0) for s in (-1, 1)] + [(-21 + i * .8, 2, .03, .22, 1.5, .05, 1) for i in range(54)], [STEELW, WOODD])
tr = empty('ltr'); drv(tr, 'location', 0, '-1.5+0.17*(frame-102)'); tr.location = (0, 2, .05)
prim('cyl', 'lboil', (1.0, 0, .95), (.42, .42, .8), RED, rot=(0, math.pi / 2, 0), parent=tr, seg=16); prim('cyl', 'lband', (1.5, 0, .95), (.44, .44, .06), GOLD, rot=(0, math.pi / 2, 0), parent=tr, seg=16); prim('cyl', 'lnose', (1.83, 0, .95), (.36, .36, .04), DARK, rot=(0, math.pi / 2, 0), parent=tr, seg=16)
boxes_obj('lcab', [(-.25, 0, .9, 1.0, 1.1, 1.0, 0), (-.25, 0, 2.15, 1.3, 1.35, .1, 1), (.9, 0, .4, 2.6, 1.0, .2, 2), (2.2, 0, .3, .3, 1.0, .3, 1)] + [(-.25 + a * .45, b * .5, 1.7, .07, .07, .9, 2) for a in (-1, 1) for b in (-1, 1)], [GREEN, GOLD, DARK]).parent = tr
prim('cyl', 'lch', (1.4, 0, 1.6), (.13, .13, .32), DARK, parent=tr, seg=10); prim('cone', 'lch2', (1.4, 0, 1.95), (.25, .25, .15), GOLD, rot=(math.pi, 0, 0), parent=tr, seg=12)
for i, x in enumerate((-.4, .5, 1.4)):
    for s in (-1, 1): prim('cyl', f'lw{i}{s}', (x, s * .55, .33), (.3, .3, .06), GOLD, rot=(math.pi / 2, 0, 0), parent=tr, seg=14)
for c in range(4):
    x = -2.1 - c * 2.0; m = (TEAL, YEL, RED, BLUEM if 'BLUEM' in globals() else NAVY)[c]
    boxes_obj(f'lcar{c}', [(x, 0, .55, 1.7, 1.15, .14, 1), (x, -.55, .85, 1.7, .08, .55, 0), (x, .55, .85, 1.7, .08, .55, 0), (x - .85, 0, 1.0, .08, 1.15, .85, 0), (x + .85, 0, .85, .08, 1.15, .55, 0), (x + 1.05, 0, .42, .5, .1, .08, 1)], [m, DARK]).parent = tr
    for sx in (-.5, .5):
        for s in (-1, 1): prim('cyl', f'lcw{c}{sx}{s}', (x + sx, s * .55, .27), (.22, .22, .05), DARK, rot=(math.pi / 2, 0, 0), parent=tr, seg=12)
    for j, sx in enumerate((-.4, .35)):
        k = person(f'lk{c}{j}', CLO[(c * 2 + j * 5) % len(CLO)], P['pants'][c % 4], scale=.68 if (c + j) % 3 else .95, walk=False, sit=True, seat=.45, rr=random.Random(c * 3 + j), bag='', top='jacket', face=True, hair=('short', 'pony', 'bun', 'long')[(c + j) % 4]); k.parent = tr; k.location = (x + sx, 0, k.location.z + .12); k.rotation_euler = (0, 0, -math.pi / 2 - .5)
        if (c + j) % 2: santahat(f'lk{c}{j}')
        drv(bpy.data.objects[f'lk{c}{j}_sh1'], 'rotation_euler', 0, f'2.2+0.4*sin(frame*0.5+{c + j})')
sign('trs', 'Free little train', '免費小火車', (4.6, 5.4, 3.4), 4.2, 1.3, col=GREEN); boxes_obj('trp', [(2.9, 5.5, 1.4, .14, .14, 2.8, 0), (6.3, 5.5, 1.4, .14, .14, 2.8, 0)], [WOODD])
for i in range(9): x_walker(60 + i, (6.8, 8.5, 10)[i % 3], -12 + i * 3, (1, -1)[i % 2], .8, -14, 14, kid=(i % 4 == 1))
for i, x in enumerate((-10, -5.8, 0, 9.5)): chalet(20 + i, x, 14, 0, i + 1)
bulb_string('rs0', (-14, 9, 6), (0, 10, 6.4), 14, sag=1); bulb_string('rs1', (0, 10, 6.4), (14, 9, 6), 14, sag=1)
shot('S3', 102, 130, (3.4, -5.4, 1.9), (-1.5, 3, 2.1), (4.6, -5.0, 1.85), (.4, 3, 2.1), 24)
# maze: candy-cane capped hedge walls, seen from above
MZ = (0, -40); mb = []; mc = []
def wal(x0, y0, x1, y1):
    mb.append(((x0 + x1) / 2 + MZ[0], (y0 + y1) / 2 + MZ[1], .65, abs(x1 - x0) + .35, abs(y1 - y0) + .35, 1.3, 0)); L_ = max(abs(x1 - x0), abs(y1 - y0)); n = max(2, int(L_ / .55))
    for i in range(n + 1): mc.append((x0 + (x1 - x0) * i / n + MZ[0], y0 + (y1 - y0) * i / n + MZ[1], 1.36, .38, .38, .12, i % 2))
for q in ((-6, -6, -1, -6), (1, -6, 6, -6), (6, -6, 6, 6), (6, 6, 1, 6), (-1, 6, -6, 6), (-6, 6, -6, -6), (-4, -4, 4, -4), (4, -4, 4, 1), (4, 3, 4, 4), (4, 4, -4, 4), (-4, 4, -4, -2), (-2, -2, 2, -2), (2, -2, 2, 2), (0, 2, -2, 2), (-2, 2, -2, 0), (-6, 1, -4, 1), (0, 4, 0, 2), (2, 0, 4, 0)): wal(*q)
boxes_obj('mzw', mb, [HEDGE]); boxes_obj('mzc', mc, [RED, WHITE])
xtree('mzt', 0, -40.2)
sign('mzs', 'Free maze', '免費迷宮', (0, -33.2, 3.3), 4.4, 1.5, col=RED); boxes_obj('mzp', [(-1.9, -33.1, 1.3, .14, .14, 2.6, 0), (1.9, -33.1, 1.3, .14, .14, 2.6, 0)], [WOODD])
for i, (x0, y0, x1, y1) in enumerate(((-5, -5, 5, -5), (5, -5, 5, 5), (3, -3, -3, -3), (-3, -3, -3, 3), (3, 3, 3, -2), (-5, 5, -5, 2), (5, 5, -5, 5), (0, -7, 0, -5))):
    d_ = math.hypot(x1 - x0, y1 - y0); k_ = min(1, 2.8 / d_); walkto(f'mw{i}', x0 + MZ[0], y0 + MZ[1], x0 + (x1 - x0) * k_ + MZ[0], y0 + (y1 - y0) * k_ + MZ[1], 128, 164, seed=60 + i, kid=(i % 2 == 0), bag='', top='jacket')
for i, (x, c) in enumerate(((-17, OCH), (0, MAR), (17, OCH))): facade(f'mf{i}', x, -22, 15.5, 9, c, 2, 5)
for i, x in enumerate((-9.5, 9.5)): chalet(30 + i, x, -31, 0, i + 2)
shot('S3b', 131, 160, (-3.4, -52.5, 9.2), (0, -38.5, 1.2), (-1.6, -51.8, 8.8), (0, -38.5, 1.2), 25)
# number-tag counter (S4)
Q = -80
facade('qf0', -9, Q + 14, 15, 9, MAR, 2, 5); facade('qf1', 7.5, Q + 14, 15, 9, OCH, 2, 5)
boxes_obj('qb', [(0, Q + 3.2, .55, 4.2, .9, 1.1, 0), (0, Q + 3.1, 1.13, 4.5, 1.1, .08, 1), (-2.1, Q + 3.7, 1.7, .14, .14, 3.4, 2), (2.1, Q + 3.7, 1.7, .14, .14, 3.4, 2)], [RED, CREAM, WOODD])
sign('qs', 'Book a number online', '網上預約取籌', (0, Q + 3.6, 3.55), 5.0, 1.35, col=NAVY)
still('qst', -.5, Q + 3.95, math.pi, seed=8, cloth=hx('4d7a5a'), face=True, bag='', shadow=False); santahat('qst')
a = still('qm', .55, Q + .5, .35, seed=21, cloth=hx('e3a83a'), pants=hx('34374a'), hair='long', bag='', top='jacket', scale=1.0); phone('qm'); prim('box', 'qmscr', (0, .021, -.29), (.03, .003, .06), glow('scr', hx('cfeaff')), parent=bpy.data.objects['qm_el1'], coll=NOINK)
still('qk', -.3, Q + .7, .1, seed=22, kid=True, cloth=hx('c8443a'), top='jacket', bag=''); santahat('qk')
for i in range(4): still(f'qq{i}', 3.4 + i * .8, Q + 1.9 + i * .1, 1.2, seed=26 + i, kid=(i == 2), top='jacket')
for i in range(5): x_walker(80 + i, Q + (6.5, 8, 9.5)[i % 3], -9 + i * 4, (1, -1)[i % 2], .8, -12, 12, kid=(i == 2))
carousel('qcar', -7.5, Q + 7.5, .8)
shot('S4', 161, 201, (2.4, Q - 3.5, 2.15), (.1, Q + 2.5, 2.05), (1.7, Q - 2.9, 2.1), (0, Q + 2.5, 2.1), 25)
setclose(R_, b0)
# =============== SET L: the stall lane ===============
L_, b0 = begin('LANE', (800, 0, 0))
prim('plane', 'lpave', (0, 0, 0), (50, 60, 1), CALC, coll=GROUND)
for i in range(6):
    chalet(40 + i, -4.6, -4 + i * 4.3, math.pi / 2, i); chalet(50 + i, 4.6, -4 + i * 4.3, -math.pi / 2, i + 3)
facade('lf', 0, 27, 17, 10, MAR, 2, 5); facade('lf1', -17, 27, 16, 9, OCH, 2, 5); facade('lf2', 17, 27, 16, 9, OCH, 2, 5); xtree('lxt', 0, 21)
for i in range(8): bulb_string(f'ls{i}', (-4, -4 + i * 3.4, 4.7), (4, -2.5 + i * 3.4, 4.7), 9, sag=.7)
for i in range(16): line_walker(100 + i, (-1.9, -.8, .5, 1.7)[i % 4], -6 + i * 1.7, (1, -1)[i % 2], .75 + .05 * (i % 5), -7, 20, kid=(i % 5 == 2))
for i, (x, y, rz) in enumerate(((-2.55, .5, 1.5), (-2.6, 5.0, 1.6), (2.55, .2, -1.5), (2.6, 4.4, -1.6), (2.5, 8.8, -1.4), (-2.6, 9.2, 1.4))):
    still(f'lb{i}', x, y, rz, seed=120 + i, top='jacket'); reach(f'lb{i}', 1, 1.1, .3)
    if i % 2: carrier(f'lb{i}', random.Random(i))
shot('S5', 202, 252, (.3, -10.5, 2.5), (-.2, 6, 2.7), (.1, -8.0, 2.4), (-.1, 6, 2.7), 24)
shot('S5b', 253, 303, (-1.6, -8.2, 5.6), (.6, 10, 2.6), (-.9, -7.0, 5.0), (.4, 10, 2.8), 24)
setclose(L_, b0)
# =============== reuse: bridge and Macao arrival hall (own scenes, 17 Dec), new cameras ===============
BX = 3000.0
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
for i in range(560):
    if i < 360: x, y = rs.uniform(-85, 35), rs.uniform(-46, -13)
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
drv(BUS, 'location', 0, '-62+1.30*(frame-304)')
bus2 = golden_bus('bus2', pax=False); bus2.location = (0, 10.1, DZ); bus2.rotation_euler = (0, 0, math.pi)
drv(bus2, 'location', 0, '160-1.35*(frame-304)')
bus3 = golden_bus('bus3', pax=False); bus3.location = (0, -6.4, DZ); drv(bus3, 'location', 0, '-150+1.45*(frame-304)')
for i, (y, x0, v, c) in enumerate([(-13.8, -20, 1.6, hx('e8e4da')), (-6.4, 30, 1.5, hx('3f5f8f')), (6.4, 120, -1.55, hx('b9473f')),
                                   (13.8, 60, -1.7, hx('5d5d66')), (-13.8, -110, 1.62, hx('d9a441')), (10.1, 40, -1.5, hx('e2d6b8'))]):
    c_ = car(f'carA{i}', c, (0, y, DZ)); c_.rotation_euler = (0, 0, 0 if v > 0 else math.pi)
    drv(c_, 'location', 0, f'{x0}+{v}*(frame-304)')
# the ferry (generic white fast ferry, blue stripe, no logo) with a white wake, well south of the bridge
FER = empty('ferry')
FER.location = (0, -160, 0)
drv(FER, 'location', 0, '-100+1.05*(frame-304)'); drv(FER, 'location', 2, '0.15*sin(frame*0.4)'); drv(FER, 'rotation_euler', 0, '0.01*sin(frame*0.33)')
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
        drv(wk, 'location', 0, f'-100+1.05*(frame-304)-21-{i * 6.5:.1f}')
        wk.location.y = -160 + sd * (3.6 + t * 9.0)
    sp = prim('plane', f'wakec{i}', (0, -160, 0.06), (3.0 + t * 3.0, 1.6 + t * 2.0, 1), WAKE, coll=NOINK); sp.data.uv_layers.new(); sp.color = (1, 1, 1, 0.9 - t * 0.8)
    drv(sp, 'location', 0, f'-100+1.05*(frame-304)-22-{i * 6.5:.1f}')
for i in range(10):
    bw = prim('plane', f'bowwave{i}', (0, -160 + (i - 4.5) * 1.4, 0.07), (1.4, 0.5, 1), WAKE, coll=NOINK); bw.data.uv_layers.new(); bw.color = (1, 1, 1, 0.8)
    drv(bw, 'location', 0, f'-100+1.05*(frame-304)+19+{abs(i - 4.5) * -1.3:.1f}')
setclose(SA, _b)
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
CUR = [0, SY, 0]
shot('S6', 304, 387, (-40, -35, 21), (-55, -9, 17.5), (69, -33, 20), (53, -9, 17.5), 24)
bpy.data.cameras['S6'].clip_end = 1600
for li, x in enumerate((-6.0, -3.6, -1.2, 1.2, 3.6, 6.0)):
    for j in range(2): wy(f'pc{li}{j}', 150 + li * 5 + j, BX + x - .15, CY - 6.5 + j * 6.5 + li % 3, 1.0, CY - 7.2, CY + 7.0, card=('f2ead8' if x < 0 else '7a2a34'))
h1 = still('hid', -1.35, -4.4, -.2, seed=31, cloth=hx('3f5f8f'), top='jacket', bag='back'); h2 = still('hpp', 1.25, -4.2, .2, seed=32, cloth=hx('d9a441'), top='jacket', bag='', hair='long')
for o_ in (h1, h2): o_.location.x += BX; o_.location.y += CY
hold('hid'); hold('hpp', '7a2a34')
CUR = [BX, CY, 0]
for q_, x_ in (('signC2', -2.45), ('signC3', 2.3)):
    for o_ in bpy.data.objects:
        if o_.name.startswith(q_): o_.location.x += x_ - (-4.8 if q_ == 'signC2' else 4.8)
shot('S7', 388, 438, (.7, -10.2, 2.4), (0, 1, 2.75), (.2, -8.9, 2.3), (0, 1, 2.75), 24)
# =============== SET P: outside Macao Port, bus 101 at the stop ===============
P_, b0 = begin('PORT', (1200, 0, 0))
prim('plane', 'pgr', (0, 0, -.02), (90, 90, 1), ROADM, coll=GROUND); boxes_obj('ppv', [(0, 7.5, .08, 90, 9, .16, 0), (0, -9, .08, 90, 6, .16, 0)], [CONC]); boxes_obj('pln', [(-40 + i * 5, -1.8, .02, 2.4, .14, .02, 0) for i in range(17)], [WHITE])
boxes_obj('pbd', [(0, 24, 5, 70, 14, 10, 0)] + [(-33 + i * 4.4, 16.9, 4.6, 3.6, .2, 7, 1) for i in range(16)] + [(0, 15, 10.6, 78, 24, .9, 2), (0, 15, 11.7, 70, 20, .7, 2)] + [(-32 + i * 8, 5.6, 5.1, .5, .5, 10.2, 2) for i in range(9)], [CREAM, GLASS, WHITE])
sign('ps', 'Macao Port', '港珠澳大橋 澳門口岸', (0, 5.0, 8.8), 14, 2.6, col=toon('macgreen', hx('1f6f5c')))
bs = coach('b101', toon('busb', hx('3f9fc8')), YEL, '101', '101', WHITE); bs.location = (0, 1.2, 0); drv(bs, 'location', 0, '-9+7.5*(1-pow(1-min(1,max(0,(frame-435)/30)),2))')
rod('stp', (6.6, 3.6, 0), (6.6, 3.6, 3.4), .06, STEELW, seg=8); sign('sts', 'To Senado Square', '101 往議事亭前地', (5.6, 3.4, 3.5), 3.6, 1.2, col=RED)
for i in range(5): still(f'pq{i}', 5.0 + i * .75, 4.0 + .15 * (i % 2), 1.4, seed=140 + i, kid=(i == 3), top='jacket', bag=('back' if i % 2 else 'strap'))
for i in range(5): x_walker(180 + i, 7.5 + i % 3, -12 + i * 5, (1, -1)[i % 2], 1.0, -16, 16)
shot('S8', 439, 475, (8.6, -10.8, 2.7), (2.6, 4, 4.4), (7.6, -9.8, 2.6), (3.0, 4, 4.3), 23)
setclose(P_, b0)
# =============== SET N: Senado Square, the tree of luminous cubes and the light tunnel ===============
N_, b0 = begin('SEN', (1600, 0, 0))
prim('plane', 'npave', (0, 10, 0), (30, 70, 1), CALC, coll=GROUND)
for i, (y, w_, h_, c) in enumerate(((-6, 14, 10.5, OCH), (9.5, 15, 11, PINKM), (25.5, 15, 10.5, OCH), (41, 14, 11, MINT))): facade(f'nl{i}', -11, y, w_, h_, c, 3, 5, math.pi / 2, arcade=True)
for i, (y, w_, h_, c) in enumerate(((-6, 14, 11, MINT), (9.5, 15, 10.5, WHITE), (25.5, 15, 11, OCH), (41, 14, 10.5, PINKM))): facade(f'nr{i}', 11, y, w_, h_, c, 3, 5, -math.pi / 2, arcade=True)
facade('nend', 0, 56, 20, 13, OCH, 3, 5)
CB = [glow('cb0', hx('fff0c8')), glow('cb1', hx('ffd27a')), glow('cb2', hx('ff9c86')), glow('cb3', hx('9fe0d4')), glow('cb4', hx('ffffff'))]; rr = random.Random(4)
for lv in range(11):
    R0 = 3.9 * (1 - lv / 11.5); n = max(3, int(2 * math.pi * R0 / 1.05)); s = .5 - .012 * lv
    for i in range(n):
        a = 2 * math.pi * i / n + lv * .4; o = prim('box', f'cu{lv}_{i}', (R0 * math.cos(a), 14 + R0 * math.sin(a), .55 + lv * .93), (s, s, s * .96), CB[(i * 3 + lv * 2 + rr.randrange(2)) % 5], rot=(0, 0, a + .15)); 
        drv(o, 'scale', 2, f'{s * .96:.3f}*(1+0.05*sin(frame*0.35+{lv + i}))')
prim('ico', 'cstar', (0, 14, 11.5), (.85, .85, 1.0), glow('cst', hx('ffe27a')))
for i in range(12):
    a = i * math.pi / 6; s = .32 + .1 * (i % 3); x, y = 4.9 * math.cos(a), 14 + 4.9 * math.sin(a); prim('box', f'gf{i}', (x, y, s), (s, s, s), (RED, TEAL, GOLD, WHITE)[i % 4]); prim('box', f'gfr{i}', (x, y, s + .01), (.07, s + .01, s + .01), (WHITE, GOLD, RED, RED)[i % 4])
for j in range(7):   # light tunnel beyond the tree
    for i in range(17):
        a = math.pi * i / 16; prim('sph', f'tn{j}_{i}', (3.6 * math.cos(a), 26 + j * 2.6, .3 + 4.4 * math.sin(a)), (.15,) * 3, CB[(j + i) % 2], coll=NOINK, seg=8)
sign('ns', 'Senado Square', '議事亭前地', (-3.4, 5.6, 3.2), 3.6, 1.3, col=NAVY); boxes_obj('nsp', [(-4.6, 5.7, 1.3, .12, .12, 2.6, 0), (-2.2, 5.7, 1.3, .12, .12, 2.6, 0)], [DARK])
for i in range(16): line_walker(200 + i, (-5.6, -3.0, 7.6, 5.2, 6.4)[i % 5] * (1 if i % 5 != 1 else 1.7), -4 + i * 1.3, (1, -1)[i % 2], .8, -5, 26 if i % 5 not in (1, 2) else 8, kid=(i % 5 == 3))
for i, (x, y, rz) in enumerate(((-1.6, 6.8, 0), (-.9, 6.7, .2), (2.2, 7.2, .3), (3.0, 7.0, .2))): still(f'nw{i}', x, y, rz, seed=220 + i, kid=(i == 1), top='jacket'); (phone(f'nw{i}') if i == 2 else None)
STARM = glow('starm', hx('ffeebc'), 1.2); rs_ = random.Random(31)
for i in range(90): prim('sph', f'stA{i}', (rs_.uniform(-40, 40), 75, rs_.uniform(26, 95)), (rs_.uniform(.2, .42),) * 3, STARM, coll=NOINK, seg=8)
shot('S8b', 476, 508, (3.6, -7.5, 2.2), (-.6, 14, 5.8), (2.6, -6.4, 2.2), (-.5, 14, 5.8), 22)
shot('S9', 509, 530, (3.4, .6, 1.9), (.1, 14, 5.6), (2.8, 1.6, 1.9), (.1, 14, 5.8), 22)
setclose(N_, b0)

cut()
# ---------------- 15 fps plate: person gait drivers were written for frame/30 ----------------
nd = 0
for ob in bpy.data.objects:
    ad = ob.animation_data
    if not ad: continue
    for fc in ad.drivers:
        e = fc.driver.expression
        if 'frame/30' in e: fc.driver.expression = e.replace('frame/30', 'frame/15'); nd += 1
print('DRIVERS', nd)
sc.frame_end = 580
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

sc.frame_end = 580
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

