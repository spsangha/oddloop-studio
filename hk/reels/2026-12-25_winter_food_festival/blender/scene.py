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
# =============== frame plan (15 fps) ===============# =============== frame plan (15 fps) ===============
F = dict(S1=0, S1b=22, S2=39, S2b=83, S3=133, S4=185, S4b=235, S5=277, S5b=318, S6=347, S7=405, S7b=456, S8=501, S9=536); END = 581
for k_, c_ in (('S1', DAY), ('S1b', DAY), ('S3', GOLDEN), ('S4', DAY), ('S8', DAY), ('S9', DUSK)): sky(F[k_], *c_)
WOOD = toon('wood', hx('9a6c48')); GREEN = toon('green', hx('3f7a52')); ORG = toon('orange', hx('e2813c')); PURP = toon('purp', hx('7b6a9a'))
BUN = toon('bunw', hx('f5e8cf')); BUNB = toon('bunb', hx('b9783a')); SES = toon('sesame', hx('3a2c20'), mottle=0); PINE = toon('pine', hx('eab34c')); PINED = toon('pined', hx('b97a26')); BUTT = toon('butt', hx('fbeaa0')); IRON = toon('iron', hx('3c3a40'))
SCAL = toon('scal', hx('6f9f56')); STEAM = wash('steam', hx('ffffff'), .33); HFL = ground_mat('hfl', hx('cfc8bc'), slab=(2.0, 2.0), mortar=.93); CARP = ground_mat('carp', hx('b9524a'), slab=(4.0, 4.0), mortar=.97)

def steam(nm, x, y, z, n=5, r=.09, h=1.1):
    for i in range(n):
        o = prim('sph', f'{nm}_st{i}', (x, y, z), (r, r, r), STEAM, coll=NOINK, seg=10); ph = i / n
        t = f'((frame*0.028+{ph:.2f})%1)'
        drv(o, 'location', 0, f'{x + (i % 3 - 1) * .22:.2f}+0.07*sin(frame*0.1+{i * 2})'); drv(o, 'location', 2, f'{z}+{h}*{t}')
        for a in range(3): drv(o, 'scale', a, f'{r}*(0.5+1.7*{t})*(1 if {t}<0.7 else (1-{t})/0.3)')

def bun(nm, x, y, z, r=.075, par=None):
    prim('sph', nm, (x, y, z + r * .55), (r, r, r * .72), BUN, seg=12, parent=par); prim('cyl', nm + 'b', (x, y, z + r * .12), (r * .93, r * .93, r * .14), BUNB, seg=12, parent=par)
    for k in range(4): prim('box', f'{nm}s{k}', (x + r * .34 * math.cos(k * 1.6), y + r * .34 * math.sin(k * 1.6), z + r * 1.2), (.007, .004, .004), SES if k % 2 else SCAL, coll=NOINK, rot=(0, 0, k), parent=par)

def pine(nm, x, y, z, r=.085, par=None):
    prim('cyl', nm + 'b', (x, y, z + r * .2), (r * .95, r * .95, r * .22), BUNB, seg=14, parent=par); prim('box', nm + 'bt', (x, y, z + r * .5), (r * .92, r * .62, r * .13), BUTT, parent=par)
    prim('sph', nm, (x, y, z + r * .62), (r, r, r * .66), PINE, seg=14, parent=par)
    for k in (-1, 0, 1):
        for q in (0, 1): prim('box', f'{nm}g{k}{q}', (x + (k * r * .42 if q == 0 else 0), y + (k * r * .42 if q else 0), z + r * (1.24 - .16 * abs(k))), ((.004, r * .62, .005) if q == 0 else (r * .62, .004, .005)), PINED, coll=NOINK, rot=(0, 0, .5), parent=par)

def booth(nm, x, y, rz, zh, en, no, col, w=3.4, d=3.0, staff=2, food=None, seed=1):
    """shell-scheme booth, open side facing -y before rotation"""
    root, b = setgroup(nm, (x, y, 0)); root.rotation_euler = (0, 0, rz)
    boxes_obj(nm + 'w', [(0, d / 2, 1.35, w, .08, 2.7, 0), (-w / 2, .4, 1.35, .08, d - .8, 2.7, 0), (w / 2, .4, 1.35, .08, d - .8, 2.7, 0), (-w / 2, -d / 2, 1.35, .09, .09, 2.7, 1), (w / 2, -d / 2, 1.35, .09, .09, 2.7, 1),
        (0, -d / 2 + .35, .5, w - .3, .7, 1.0, 2), (0, -d / 2 + .33, 1.02, w - .2, .8, .06, 3), (0, d / 2 - .3, 1.0, w - .8, .4, .06, 3), (0, d / 2 - .3, 1.6, w - .8, .4, .06, 3)], [WHITE, STEELW, col, CREAM])
    prim('box', nm + 'f', (0, -d / 2, 2.72), (w / 2 + .05, .07, .34), col)
    zs = min(.36, (w - 1.2) / max(1, len(zh)) / 1.05); text(nm + 'fz', zh, (-.35, -d / 2 - .09, 2.8), zs, BOARDW)['same_idx'] = nm + 'f'; text(nm + 'fe', en, (-.35, -d / 2 - .09, 2.51), min(.17, (w - 1.1) / len(en) / .56), BOARDW)['same_idx'] = nm + 'f'
    prim('box', nm + 'n', (w / 2 - .45, -d / 2 - .06, 2.72), (.4, .05, .24), BOARDW); text(nm + 'nt', no, (w / 2 - .45, -d / 2 - .13, 2.72), .24, INKT)['same_idx'] = nm + 'n'
    prim('box', nm + 'l', (0, -d / 2 + .5, 2.42), (w / 2 - .3, .05, .03), glow('lampw', hx('fff3d6'), 1.0), coll=NOINK)
    rr = random.Random(seed)
    for k in range(7): prim(rr.choice(['box', 'cyl']), f'{nm}g{k}', (-w / 2 + .75 + k * (w - 1.5) / 6, d / 2 - .3, 1.16 + .6 * (k % 2)), (.12, .1, .13), [RED, YEL, TEAL, ORG, WHITE][rr.randrange(5)], seg=8)
    if food == 'jars':
        for k in range(6): prim('cyl', f'{nm}j{k}', (-w / 2 + .55 + k * (w - 1.1) / 5, -d / 2 + .3, 1.17), (.13, .13, .12), [RED, YEL, GREEN, ORG, WHITE, PURP][(k + seed) % 6], seg=10)
    if food == 'steam':
        for k in range(3): prim('cyl', f'{nm}j{k}', (-.9 + k * .9, -d / 2 + .3, 1.17), (.3, .3, .11), WOOD, seg=14); prim('cyl', f'{nm}jt{k}', (-.9 + k * .9, -d / 2 + .3, 1.3), (.28, .28, .03), CREAM, seg=14)
        steam(nm, 0, -d / 2 + .3, 1.35, 4)
    for k in range(staff):
        p = still(f'{nm}p{k}', -w / 4 + k * w / 2 / max(1, staff - 1) if staff > 1 else 0, -d / 2 + 1.05, math.pi, seed=seed * 9 + k, cloth=hx('f0ece2'), top='tee', bag='', face=True, hair='cap'); prim('box', f'{nm}ap{k}', (0, .108, 1.05), (.13, .012, .24), col, parent=p)
        el, sh = bpy.data.objects[f'{nm}p{k}_el1'], bpy.data.objects[f'{nm}p{k}_sh1']; drv(sh, 'rotation_euler', 0, f'.55+.18*sin(frame*0.22+{k * 2 + seed})'); drv(el, 'rotation_euler', 0, f'.75+.25*sin(frame*0.22+{k + seed})')
    setclose(root, b); return root


def bunting(nm, x0, x1, y, z, sag=.8, n=None, big=1.0):
    """string of pennants plus hanging baubles across a hall"""
    n = n or int((x1 - x0) / (.62 * big)); C_ = [RED, YEL, TEAL, ORG, WHITE, GREEN]; vs, fs, mi = [], [], []
    zz = lambda t: z - sag * 4 * t * (1 - t)
    for i in range(n):
        a, b = i / n, (i + .86) / n; k = len(vs); xa, xb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * b
        vs += [(xa, y, zz(a)), (xb, y, zz(b)), ((xa + xb) / 2, y, (zz(a) + zz(b)) / 2 - .62 * big)]; fs.append((k, k + 1, k + 2)); mi.append(i % 6)
    o = mesh(nm + 'p', vs, fs, C_, mi); drv(o, 'rotation_euler', 0, '0'); o.driver_remove('rotation_euler', 0)
    for i in range(12): rod(f'{nm}s{i}', (x0 + (x1 - x0) * i / 12, y, zz(i / 12)), (x0 + (x1 - x0) * (i + 1) / 12, y, zz((i + 1) / 12)), .015, DARK)
def baubles(nm, x0, x1, y, z, H, n):
    C_ = [RED, GOLD, TEAL, WHITE, ORG]
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n; zz = z + .55 * math.sin(i * 2.1); r = .26 + .1 * (i % 3); o = prim('sph', f'{nm}b{i}', (x, y + .5 * (i % 2), zz), (r, r, r), C_[i % 5], seg=16); prim('cyl', f'{nm}c{i}', (x, y + .5 * (i % 2), zz + r), (.06, .06, .05), GOLD, seg=8); rod(f'{nm}w{i}', (x, y + .5 * (i % 2), zz + r), (x, y + .5 * (i % 2), H), .012, DARK)

def hall(nm, x0, x1, y0, y1, H=9.0):
    prim('plane', nm + 'f', ((x0 + x1) / 2, (y0 + y1) / 2, 0), ((x1 - x0) / 2, (y1 - y0) / 2, 1), HFL, coll=GROUND)
    W = x1 - x0; L = y1 - y0; cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
    boxes_obj(nm + 'c', [(cx, cy, H + .2, W, L, .2, 0)] + [(cx, y0 + 3 + i * 6, H - .1, W, .2, .2, 1) for i in range(int(L / 6))], [toon('hceil', hx('ecdcbd')), WHITE])
    for i in range(0 if nm == 'tl' else 1 if nm == 'hl' else int(L / 5)): bunting(f'{nm}bu{i}', x0, x1, y0 + 3.6 + i * 5, H * .80 - .1 * (i % 2), H * .07, big=1.25)
    if L < 40 and nm != 'tl': baubles(nm + 'ba', x0 + 2, x1 - 2, y0 + 7.6, H * .74, H, int(W / 1.5))
    boxes_obj(nm + 'w', [(cx, y1, H / 2, W, .3, H, 0), (x0, cy, H / 2, .3, L, H, 0), (x1, cy, H / 2, .3, L, H, 0)] + [(cx, y1 - .2, H * .62, W, .1, .5, 1)], [toon('hwall', hx('e6dfd0')), toon('hband', hx('c8443a'))])
    for i in range(int(L / 6)):
        for j in range(int(W / 6)): prim('cyl', f'{nm}l{i}_{j}', (x0 + 3 + j * 6, y0 + 6 + i * 6, H - .3), (.5, .5, .06), glow('lampw', hx('fff3d6'), 1.0), coll=NOINK, seg=12)

# =============== SET EXT: HKCEC phase 2 on the harbour ===============
E_, b0 = begin('EXT', (0, 0, 0))
prim('plane', 'esea', (0, -160, -1.4), (500, 170, 1), SEA, coll=GROUND)
RIP = toon('ripple', hx('b8d6df'), mottle=0)
for i in range(60):
    x, y = R.uniform(-130, 130), -26 - R.random() ** 1.6 * 110; o = prim('box', f'rp{i}', (x, y, -1.36), (R.uniform(1.2, 3.6), .12, .02), RIP, coll=NOINK); drv(o, 'location', 0, f'{x:.1f}+1.2*sin(frame*0.05+{i})')
prim('box', 'quay', (0, 10, -.8), (170, 27, .75), CONCD); prim('plane', 'eprom', (0, 10, 0), (170, 27, 1), PAVE, coll=GROUND)
boxes_obj('erail', [(-90 + i * 3, -16.6, .55, .1, .1, 1.1, 0) for i in range(61)] + [(0, -16.6, 1.1, 180, .1, .1, 0), (0, -16.6, .6, 180, .06, .06, 0)], [STEELW])
AL = toon('alu', hx('e9ecee'), mottle=.03); AL2 = toon('alu2', hx('cfd6db'), mottle=.03); GL2 = toon('gl2', hx('7fa3bd')); GL3 = toon('gl3', hx('9dbdd0'))
def shell(nm, cy, z0, span, depth, h, bow, tip, n=36, m=7):
    vs, fs, mi = [], [], []
    for j in range(m + 1):
        v = j / m
        for i in range(n + 1):
            u = 2 * i / n - 1; x = u * span / 2 * (1 - .14 * v); y = cy + bow * u * u * depth + v * depth
            prof = .50 + .62 * math.sin(math.pi * min(.5, v * .62)) - .10 * v
            z = z0 + h * max(0, math.cos(u * math.pi / 2)) ** .8 * prof + tip * abs(u) ** 3.2
            vs.append((x, y, z))
    k = n + 1
    for j in range(m):
        for i in range(n): fs.append((j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i)); mi.append((i // 2) % 2)
    # thick front lip
    b_ = len(vs)
    for i in range(k): x, y, z = vs[i]; vs.append((x, y + .4, z - 1.3))
    for i in range(n): fs.append((i, b_ + i, b_ + i + 1, i + 1)); mi.append(2)
    return mesh(nm, vs, fs, [AL, AL2, WHITE], mi)
def curt(nm, cy, span, bow_d, z0, zf, n=40):
    """curved glass curtain wall following the front of the roof"""
    vs, fs, mi = [], [], []
    for i in range(n + 1):
        u = 2 * i / n - 1; x = u * span / 2; y = cy + bow_d * u * u; vs += [(x, y, z0), (x, y, (z0 + zf(u)) / 2), (x, y, zf(u))]
    for i in range(n):
        for r in (0, 1): a = i * 3 + r; fs.append((a, a + 3, a + 4, a + 1)); mi.append((i + r) % 2)
    return mesh(nm, vs, fs, [GL2, GL3], mi)
cs = lambda u, p=.8: max(0, math.cos(u * math.pi / 2)) ** p
curt('g1', 8, 104, 24, 0, lambda u: 11 + 5.5 * cs(u)); curt('g2', 15, 74, 18, 14, lambda u: 19 + 7 * cs(u)); curt('g3', 22, 44, 12, 22, lambda u: 25.5 + 6 * cs(u))
shell('r1', 3, 12.5, 132, 36, 11, .74, 6.5); shell('r2', 11, 20.5, 92, 32, 13, .62, 5.5); shell('r3', 19, 27, 56, 28, 14, .5, 4)
boxes_obj('eband', [(0, 7.6, 5.2, 60, .5, .7, 0)] + [(-28 + i * 4, 7.4 + 24 * ((-28 + i * 4) / 52) ** 2, 5.5, .5, .5, 11, 0) for i in range(15)], [WHITE])
# behind: hotels, Central Plaza with its pyramid top and mast
def tower(nm, x, y, w, d, h, a, b_, rz=0, nf=14):
    boxes_obj(nm, [(x, y, h / 2, w, d, h, 0, rz)] + [(x, y, (k + .6) * h / nf, w + .3, d + .3, h / nf * .42, 1, rz) for k in range(nf)], [a, b_])
TC = [toon('tw%d' % i, hx(c)) for i, c in enumerate(('d9c7a4', 'c2ccd2', 'e2d8c4', 'a9bcc6', 'cdb59a'))]
tower('gh', -34, 78, 34, 14, 58, TC[0], GL2, .25); tower('rh', 34, 78, 34, 14, 60, TC[2], GL3, -.25)
tower('cp', 6, 120, 26, 26, 104, toon('cpg', hx('c9a76a')), toon('cps', hx('b9c6cc')), .6, 22); prim('cone', 'cpt', (6, 120, 114), (15, 15, 11), toon('cpg', hx('c9a76a')), seg=4, rot=(0, 0, .6 + math.pi / 4)); rod('cpm', (6, 120, 122), (6, 120, 146), .5, STEELW)
for i, (x, y, w, h) in enumerate(((-120, 90, 22, 66), (-94, 110, 20, 86), (-68, 100, 18, 72), (66, 104, 20, 84), (92, 96, 22, 68), (118, 110, 20, 90), (146, 95, 22, 60), (-148, 100, 24, 58), (-24, 128, 16, 78), (36, 130, 18, 88))): tower(f'bt{i}', x, y, w, 16, h, TC[i % 5], (GL2, GL3)[i % 2], 0, 12)
for i, (x, sx, h) in enumerate(((-150, 90, 86), (-40, 100, 112), (70, 100, 98), (170, 90, 80))): hill(f'eh{i}', x, 240, sx, 40, h, HILL if i % 2 else HILLF)
# Golden Bauhinia on its red granite drum
prim('cyl', 'gbb', (-22, -8, .5), (3.0, 3.0, .5), toon('gbr', hx('b4483f')), seg=24); prim('cyl', 'gbc', (-22, -8, 1.5), (1.6, 1.6, .6), toon('gbr2', hx('8f3a34')), seg=24); prim('cone', 'gbs', (-22, -8, 3.0), (.55, .55, 1.0), GOLD, rot=(math.pi, 0, 0))
for i in range(5):
    a = i * 2 * math.pi / 5; prim('sph', f'gbp{i}', (-22 + 1.15 * math.cos(a), -8 + 1.15 * math.sin(a), 4.7), (.62, 1.0, 1.5), GOLD, rot=(0, .45, a), seg=12)
prim('sph', 'gbk', (-22, -8, 4.6), (.7, .7, 1.3), GOLD, seg=12)
for i, x in enumerate((-44, -36, 30, 38, 46, 54)): tree_round(f'et{i}', x, -9 + (i % 2) * 2, 1.2)
for i in range(11): x_walker(10 + i, -13 + (i % 5) * 1.7, -40 + i * 8, (1, -1)[i % 2], 1.1, -52, 52, kid=(i == 6))
def ferry(nm, y, x0, sp, body, s=1):
    r, b = setgroup(nm, (x0, y, -1.2)); r.scale = (s,) * 3
    boxes_obj(nm + 'h', [(0, 0, 1.0, 20, 6, 2.0, 0), (0, 0, 3.0, 17, 5.4, 2.0, 1), (0, 0, 5.0, 14, 5, 1.8, 1), (0, 0, 6.05, 15.5, 5.8, .25, 0), (0, 0, 6.8, 2.4, 2.2, 1.3, 1)] + [(-7 + k * 1.75, -2.75, 3.1, 1.2, .1, 1.0, 2) for k in range(9)] + [(-5.6 + k * 1.6, -2.55, 5.1, 1.1, .1, .9, 2) for k in range(8)], [body, WHITE, GLASS])
    prim('cyl', nm + 'fn', (0, 0, 8), (.55, .55, .8), DARK, seg=12); setclose(r, b); drv(r, 'location', 0, f'{x0}+{sp}*frame/15'); drv(r, 'location', 2, '-1.2+0.12*sin(frame*0.12)')
ferry('fe1', -40, -13, -3.0, GREEN, .8)
fe2_ = ferry('fe3', -38, -96, 3.4, GREEN, .8); ferry('fe2', -88, -70, 5, RED, .8)
shot('S1', 0, 21, (-47, -70, 9), (-4, 10, 15.5), (-40, -63, 8.5), (-4, 10, 16.5), 25)
shot('S3', 133, 184, (-34, -29, 3.6), (-8, 10, 13), (-25.5, -30, 3.8), (-1, 10, 13.5), 19)
shot('S9', 536, 580, (30, -74, 20), (2, 14, 14), (24, -70, 19), (2, 14, 14.5), 25)
setclose(E_, b0)
# =============== SET HALL: Hall 3, food festival ===============
H_, b0 = begin('HALL', (600, 0, 0)); hall('hl', -21, 21, -16, 46)
boxes_obj('acarp', [(0, 14, .012, 5.6, 58, .02, 0)], [CARP], coll=GROUND)
NM = [('生煎包', 'PAN-FRIED BUNS', RED, None), ('海味', 'DRIED SEAFOOD', NAVY, 'jars'), ('魚蛋燒賣', 'FISH BALLS', ORG, 'steam'), ('茶葉', 'TEA', GREEN, 'jars'), ('甜品', 'DESSERTS', PURP, 'jars'), ('點心', 'DIM SUM', TEAL, 'steam'), ('麵食', 'NOODLES', RED, 'steam'), ('曲奇', 'COOKIES', YEL, 'jars'), ('涼果', 'SNACKS', GREEN, 'jars'), ('湯包', 'SOUPS', NAVY, 'steam')]
for i in range(10):
    s_ = (-1, 1)[i % 2]; j = i // 2; z_, e_, c_, f_ = NM[i]
    booth(f'hb{i}', s_ * 5.0, -6 + j * 5.2, -s_ * math.pi / 2 * -1 if False else (math.pi / 2 if s_ < 0 else -math.pi / 2), z_, e_, '3%s%02d' % ('BC'[i % 2], 11 + j), c_, 4.4, 3.4, 2, f_ or 'steam', seed=i + 2)
sign('hban', 'WINTER FOOD FESTIVAL', '香港冬日美食節', (0, 1, 5.9), 6.4, 1.9, col=RED); rod('hbr1', (-2.6, 1, 6.8), (-2.6, 1, 9), .03, DARK); rod('hbr2', (2.6, 1, 6.8), (2.6, 1, 9), .03, DARK); bunting('hx0', -12, 12, 9, 7.6, .7, big=1.3)
for i in range(4): bulb_string(f'hs{i}', (-3.2, 4 + i * 6, 4.6), (3.2, 7 + i * 6, 4.6), 9, .5)
for i in range(16): wy(f'hw{i}', 20 + i, -2.3 + (i * 1.37) % 4.6, -10 + i * 2.2, 1.0 + (i % 3) * .15, -11, 34, kid=(i % 6 == 3), d=(1, -1)[i % 2])
for i in range(8): still(f'hq{i}', (-1, 1)[i % 2] * 2.65, -6.5 + (i // 2) * 5.2 + .5 * (i % 3), (math.pi / 2, -math.pi / 2)[i % 2], seed=60 + i, bag=('back', 'strap', '')[i % 3])
shot('S1b', 22, 38, (-1.2, -13.8, 3.5), (.2, 8, 3.0), (-.7, -12.2, 3.2), (.2, 8, 3.1), 21)
setclose(H_, b0)
# =============== SET TICKET: ticket office, early queue ===============
T_, b0 = begin('TIX', (1000, 0, 0)); hall('tl', -12, 12, -13, 8, 5.4)
boxes_obj('tcn', [(0, 3.2, .55, 11.6, 1.0, 1.1, 0), (0, 3.1, 1.13, 11.9, 1.2, .08, 1), (0, 3.4, 3.9, 12.4, .6, 1.3, 2)] + [(-5.8 + i * 2.9, 3.3, 2.2, .12, .5, 2.2, 1) for i in range(5)], [TEAL, CREAM, toon('tband', hx('1f5f66'))])
boxes_obj('tgl', [(-4.35 + i * 2.9, 3.35, 2.35, 2.75, .05, 1.8, 0) for i in range(4)], [toon('tgl', hx('bcd6dc'))])
text('tz', '售票處', (-2.0, 3.05, 4.1), .72, BOARDW)['same_idx'] = 'tcn'; text('te', 'TICKET OFFICE', (-2.0, 3.05, 3.5), .34, BOARDW)['same_idx'] = 'tcn'; text('tz2', '售票處', (2.8, 3.05, 4.1), .6, BOARDW)['same_idx'] = 'tcn'; text('te2', 'TICKETS', (2.8, 3.05, 3.55), .34, BOARDW)['same_idx'] = 'tcn'; boxes_obj('tcar', [(0, -.6, .012, 12, 3.9, .02, 0)], [toon('cart', hx('d8a24a'))], coll=GROUND)
for i in range(4):
    st = still(f'ts{i}', -4.35 + i * 2.9, 2.75 + .0, math.pi, seed=80 + i, cloth=hx('2f5d8a'), top='jacket', bag='', face=True); st.location.y = 4.2; sh, el = bpy.data.objects[f'ts{i}_sh1'], bpy.data.objects[f'ts{i}_el1']; drv(sh, 'rotation_euler', 0, f'.6+.15*sin(frame*.2+{i})'); drv(el, 'rotation_euler', 0, '.7')
# standing price board
prim('box', 'tbd', (-4.3, -1.6, 1.75), (1.32, .06, 1.35), BOARDW, rot=(0, 0, .22)); 
def tb(n, s, dx, z, sz, m): c_, s_ = math.cos(.22), math.sin(.22); t = text(n, s, (-4.3 + dx * c_ + .09 * s_, -1.6 + dx * s_ - .09 * c_, z), sz, m, rot=(math.radians(90), 0, .22)); t['same_idx'] = 'tbd'
tb('tb1', '早場門票', 0, 2.78, .38, REDT); tb('tb2', 'HK$15', 0, 2.15, .72, REDT); tb('tb3', '10:00-11:30', 0, 1.55, .38, INKT); tb('tb4', '正價 HK$30', 0, 1.0, .32, INKT); prim('box', 'tbx', (-4.3 + .1, -1.72, .98), (.72, .015, .02), RED, rot=(0, 0, .22)); rod('tbl', (-4.3, -1.55, 0), (-4.3, -1.55, .5), .06, DARK)
# clock reads 10:05
prim('cyl', 'tck', (4.7, 2.95, 4.75 - 1.95 + .9), (.001, .001, .001), WHITE)
r_, b_ = setgroup('tclock', (5.0, 3.0, 3.95)); prim('cyl', 'tc0', (0, 0, 0), (.56, .56, .06), DARK, rot=(math.pi / 2, 0, 0), seg=28); prim('cyl', 'tc1', (0, -.05, 0), (.49, .49, .05), BOARDW, rot=(math.pi / 2, 0, 0), seg=28)
for i in range(12): a = i * math.pi / 6; prim('box', f'tcm{i}', (.41 * math.sin(a), -.115, .41 * math.cos(a)), (.012, .006, .035), INKT, coll=NOINK, rot=(0, a, 0))
for n_, a, l_, w_ in (('h', math.radians(302.5), .24, .024), ('m', math.radians(30), .36, .016)): prim('box', 'tch' + n_, (l_ / 2 * math.sin(a), -.13, l_ / 2 * math.cos(a)), (w_, .008, l_ / 2), INKT, coll=NOINK, rot=(0, a, 0))
setclose(r_, b_)
for i in range(4):
    x = -4.35 + i * 2.9
    for j in range(3): still(f'tq{i}{j}', x + (.75 if i == 0 else 0) + .1 * math.sin(i + j), 1.75 - j * 1.05, .12 * math.sin(i * 3 + j), seed=100 + i * 3 + j, kid=(i == 2 and j == 1), bag=('back', '', 'strap')[(i + j) % 3], top=('jacket', 'tee')[j % 2])
    if i != 0: rod(f'trp{i}', (x - 1.45, 1.6, 0), (x - 1.45, 1.6, 1.0), .04, GOLD, seg=8); rod(f'trq{i}', (x - 1.45, -1.2, 0), (x - 1.45, -1.2, 1.0), .04, GOLD, seg=8); rod(f'trr{i}', (x - 1.45, 1.6, .9), (x - 1.45, -1.2, .9), .03, RED)
for i in range(4): wy(f'tw{i}', 40 + i, (-1.6, 1.0, 9.0, -8.5)[i], -9 + i, 1.0, -11, -1, kid=(i == 2))
bunting('tbx1', -12, 12, -2.0, 5.25, .25, big=.9)
shot('S2', 39, 82, (-3.6, -9.0, 2.3), (-3.3, 2, 2.1), (-3.4, -7.6, 2.2), (-3.0, 2, 2.1), 22)
shot('S2b', 83, 132, (5.6, -4.6, 2.6), (3.4, 3, 2.6), (5.2, -3.6, 2.5), (3.4, 3, 2.65), 22)
setclose(T_, b0)
# =============== SET BUN: 3J29 pan-fried bun stall ===============
B_, b0 = begin('BUN', (1400, 0, 0)); hall('bl', -14, 14, -10, 14)
boxes_obj('bcar', [(0, -3.6, .012, 22, 4.0, .02, 0)], [toon('carb', hx('d8a24a'))], coll=GROUND)
booth('bz', 0, 0, 0, '生煎包 $1', 'PAN-FRIED BUN HK$1', '3J29', RED, 5.2, 3.2, 2, None, seed=5)
for p_ in range(2):
    px = -1.05 + p_ * 2.1; prim('cyl', f'pan{p_}', (px, -1.27, 1.11), (.52, .52, .06), IRON, seg=28); prim('cyl', f'pani{p_}', (px, -1.27, 1.165), (.47, .47, .012), toon('pani', hx('6a5a4a')), seg=28)
    rod(f'panh{p_}', (px + .5, -1.4, 1.12), (px + .85, -1.6, 1.14), .035, IRON, seg=8)
    n_ = 0
    for rr_, k_ in ((0, 1), (.185, 6), (.36, 12)):
        for k in range(k_): a = k * 2 * math.pi / k_ + rr_; bun(f'bn{p_}_{n_}', px + rr_ * math.cos(a), -1.27 + rr_ * math.sin(a), 1.175, .086); n_ += 1
    steam(f'bs{p_}', px, -1.2, 1.35, 5, .07, .9)
prim('box', 'bpl', (0, -1.6, 1.13), (.32, .16, .015), WHITE)
for k in range(3): bun(f'bp{k}', -.2 + k * .2, -1.6, 1.145, .085)
prim('box', 'btg', (2.05, -1.66, 1.35), (.42, .02, .24), YEL); text('btt', 'HK$1', (2.05, -1.69, 1.36), .27, REDT)['same_idx'] = 'btg'
for i, (x, y, kid) in enumerate(((-2.2, -2.5, 0), (-1.5, -3.3, 0), (.75, -2.6, 0), (1.5, -2.5, 1), (2.4, -3.2, 0), (3.2, -3.9, 0), (-3.1, -3.9, 0))): still(f'bq{i}', x, y, -.12 * x, seed=130 + i, kid=bool(kid), bag=('strap', 'back', '')[i % 3])
booth('bza', -6.3, .2, .12, '點心', 'DIM SUM', '3J27', TEAL, 4.4, 3.2, 2, 'steam', 21); booth('bzb', 6.3, .2, -.12, '甜品', 'DESSERTS', '3J31', PURP, 4.4, 3.2, 2, 'jars', 22)
for i in range(4): x_walker(60 + i, -4.8 - (i % 2) * .7, -6 + i * 4, (1, -1)[i % 2], 1.0, -9, 9)
shot('S4', 185, 234, (-.6, -8.6, 2.2), (.25, 0, 1.75), (0, -7.4, 2.1), (.25, 0, 1.75), 23)
shot('S4b', 235, 276, (-1.75, -2.75, 2.12), (-.62, -1.32, 1.27), (-1.35, -2.65, 1.98), (-.55, -1.32, 1.27), 26)
setclose(B_, b0)
# =============== SET BAKERY: 3U19 sourdough pineapple buns ===============
K_, b0 = begin('BAK', (1800, 0, 0)); hall('kl', -14, 14, -10, 14)
boxes_obj('kcar', [(0, -3.6, .012, 22, 4.0, .02, 0)], [toon('cark', hx('5f9a94'))], coll=GROUND)
booth('kz', 0, 0, 0, '酸種菠蘿油', 'SOURDOUGH PINEAPPLE BUN', '3U19', toon('bakc', hx('b5763a')), 5.2, 3.2, 2, None, seed=8)
for t_ in range(3):
    tx = -1.5 + t_ * 1.5; prim('box', f'ktr{t_}', (tx, -1.3, 1.08), (.62, .34, .025), WOOD)
    for a in range(5):
        for c in range(3): pine(f'kp{t_}{a}{c}', tx - .46 + a * .23, -1.52 + c * .22, 1.105, .098)
prim('box', 'ktg', (2.1, -1.67, 1.42), (.46, .02, .3), YEL); text('ktt', 'HK$10', (2.1, -1.70, 1.5), .26, REDT)['same_idx'] = 'ktg'; text('ktt2', '半價', (2.1, -1.70, 1.25), .18, INKT)['same_idx'] = 'ktg'
for i, (x, y, kid) in enumerate(((-2.3, -2.5, 0), (-.9, -2.9, 0), (-.3, -2.6, 1), (1.1, -2.6, 0), (2.3, -3.1, 0), (3.2, -3.9, 0))): still(f'kq{i}', x, y, -.1 * x, seed=160 + i, kid=bool(kid), bag=('back', 'strap', '')[i % 3])
booth('kza', -6.3, .2, .12, '咖啡', 'COFFEE', '3U17', NAVY, 4.4, 3.2, 2, 'jars', 31); booth('kzb', 6.3, .2, -.12, '曲奇', 'COOKIES', '3U21', GREEN, 4.4, 3.2, 2, 'jars', 32)
for i in range(4): x_walker(80 + i, -4.8 - (i % 2) * .7, -6 + i * 4, (1, -1)[i % 2], 1.0, -9, 9)
shot('S5', 277, 317, (1.0, -8.6, 2.2), (.25, 0, 1.75), (.4, -7.5, 2.1), (.25, 0, 1.75), 23)
shot('S5b', 318, 346, (1.75, -2.6, 1.85), (.72, -1.3, 1.2), (1.45, -2.45, 1.75), (.6, -1.3, 1.2), 26)
setclose(K_, b0)
# =============== SET FREE: 3T38 free food ===============
G_, b0 = begin('FREE', (2200, 0, 0)); hall('gl', -14, 14, -12, 14)
boxes_obj('gcar', [(0, -4.4, .012, 24, 5.4, .02, 0)], [toon('carg', hx('d9836a'))], coll=GROUND)
booth('gz', 0, 0, 0, '免費派美食', 'FREE FOOD 2 PM + 5 PM', '3T38', GREEN, 6.0, 3.2, 3, None, seed=11)
for k in range(9): prim('cyl', f'gc{k}', (-2.2 + k * .55, -1.35, 1.12), (.1, .1, .07), WHITE, seg=12); prim('sph', f'gcf{k}', (-2.2 + k * .55, -1.35, 1.2), (.075, .075, .05), [ORG, PINE, BUN][k % 3], seg=8)
r_, b_ = setgroup('gclock', (-3.75, -1.8, 2.9)); prim('cyl', 'gc0', (0, 0, 0), (.62, .62, .06), DARK, rot=(math.pi / 2, 0, 0), seg=28); prim('cyl', 'gc1x', (0, -.05, 0), (.54, .54, .05), BOARDW, rot=(math.pi / 2, 0, 0), seg=28)
for i in range(12): a = i * math.pi / 6; prim('box', f'gcm{i}', (.45 * math.sin(a), -.115, .45 * math.cos(a)), (.014, .006, .04), INKT, coll=NOINK, rot=(0, a, 0))
for n_, a, l_, w_ in (('h', math.radians(60), .27, .028), ('m', 0, .42, .018)): prim('box', 'gch' + n_, (l_ / 2 * math.sin(a), -.13, l_ / 2 * math.cos(a)), (w_, .008, l_ / 2), INKT, coll=NOINK, rot=(0, a, 0))
setclose(r_, b_); rod('gcp', (-3.75, -1.72, 0), (-3.75, -1.72, 2.35), .06, STEELW, seg=8)
for i in range(4): still(f'gt{i}', -1.7 + i * 1.15, -2.4 - .1 * (i % 2), 0, seed=190 + i, kid=(i == 2), bag=('strap', '', 'back')[i % 3]); reach(f'gt{i}', 1, 1.1 + .1 * (i % 2), .35)
for i in range(7): still(f'gu{i}', 2.6 + .35 * math.sin(i), -3.0 - i * .85, .1, seed=200 + i, kid=(i == 3), bag=('back', '', 'strap')[i % 3])
booth('gza', -7.6, .6, .1, '茶葉', 'TEA', '3T36', TEAL, 4.0, 3.2, 1, 'jars', 41); booth('gzb', 7.0, .6, -.1, '麵食', 'NOODLES', '3T40', ORG, 4.4, 3.2, 2, 'steam', 42)
for i in range(3): walkto(f'ga{i}', -1.2 + i * .7, -3.4 - i * .3, -5.5 - i, -7.5, 347, 404 + 20 * i, seed=210 + i, bag='')
shot('S6', 347, 404, (-2.0, -9.6, 2.4), (-.45, 0, 1.85), (-1.4, -8.4, 2.3), (-.45, 0, 1.85), 22)
setclose(G_, b0)
# =============== SET GATE: one ticket, four fairs ===============
A_, b0 = begin('GATE', (2600, 0, 0)); hall('al', -18, 18, -14, 16, 8.4)
boxes_obj('acar', [(-5.4 + i * 3.6, -3, .012, 2.7, 20, .02, i) for i in range(4)], [toon('ac%d' % i, hx(c)) for i, c in enumerate(('dd8f82', 'eab27c', '8fc2bb', '8c9bb8'))], coll=GROUND)
FR = [('冬季購物節', 'SHOPPING', RED), ('冬日美食節', 'FOOD', ORG), ('家居博覽', 'HOME', TEAL), ('數碼車品', 'DIGITAL + AUTO', NAVY)]
for i, (z_, e_, c_) in enumerate(FR):
    x = -5.4 + i * 3.6; boxes_obj(f'ar{i}', [(x - 1.55, 0, 2.0, .44, .7, 4.0, 0), (x + 1.55, 0, 2.0, .44, .7, 4.0, 0), (x, 0, 4.45, 3.54, .8, 1.3, 0)], [c_]); text(f'arz{i}', z_, (x, -.45, 4.66), .56, BOARDW)['same_idx'] = f'ar{i}'; text(f'are{i}', e_, (x, -.45, 4.08), .30, BOARDW)['same_idx'] = f'ar{i}'
    prim('box', f'agt{i}', (x + 1.05, -.9, .5), (.12, .35, .5), STEELW); prim('box', f'agl{i}', (x + 1.05, -1.0, 1.02), (.1, .16, .02), GREENL, coll=NOINK)
    for j in range(3): wy(f'aw{i}{j}', 230 + i * 3 + j, x - .55 + .6 * (j % 2), -9 + j * 4.2 + i, 1.05, -10, 9, kid=(j == 1 and i == 1))
    booth(f'ab{i}', x, 7.5, 0, FR[i][0], e_, str(i + 1), c_, 3.4, 3, 1, 'jars', 50 + i)
fa = still('fgran', -.9, -5.9, -.25, seed=71, cloth=hx('7b6a9a'), top='jacket', hair='bun', hair_col=hx('d8d6d2'), bag='', face=True); fb = still('fdad', .0, -5.6, .15, seed=72, cloth=hx('3f5f8f'), bag='', face=True); fc = still('fkid', .62, -5.8, .3, seed=73, kid=True, cloth=hx('e3a83a'), bag='', hair='short', face=True)
for o_ in (fa, fb, fc): o_.rotation_euler = (0, 0, math.pi + o_.rotation_euler[2]); 
hold('fgran', 'f2ead8'); drv(bpy.data.objects['fkid_sh1'], 'rotation_euler', 0, '2.5+.25*sin(frame*.5)'); prim('box', 'ftix', (0, .03, -.31), (.09, .006, .05), toon('tick', hx('f2c14a')), parent=bpy.data.objects['fdad_el1']); sh = bpy.data.objects['fdad_sh1']; sh.rotation_euler = (1.0, 0, 0); bpy.data.objects['fdad_el1'].rotation_euler = (1.0, 0, 0)
shot('S7', 405, 455, (0, -13.4, 2.9), (0, 0, 2.5), (.2, -12.6, 2.8), (0, 0, 2.55), 16)
shot('S7b', 456, 500, (.9, -9.3, 1.75), (-.1, -4.2, 1.6), (.4, -8.7, 1.7), (-.1, -4.2, 1.6), 26)
setclose(A_, b0)
# =============== SET BRIDGE: covered footbridge from Exit B3 ===============
O_, b0 = begin('BRG', (3000, 0, 0))
prim('plane', 'obf', (0, 20, 0), (2.6, 40, 1), FLOOR, coll=GROUND); prim('plane', 'obg', (0, 20, -7), (160, 160, 1), ROADM, coll=GROUND)
boxes_obj('obr', [(0, 20, 3.5, 6.0, 80, .2, 0)] + [(s_ * 2.7, -18 + i * 3, 1.75, .16, .16, 3.5, 1) for i in range(26) for s_ in (-1, 1)] + [(s_ * 2.7, 20, z, .1, 80, .1, 1) for s_ in (-1, 1) for z in (1.1, .12)] + [(0, -18 + i * 3, 3.3, 5.6, .14, .2, 1) for i in range(26)], [WHITE, toon('brst', hx('5f9a94'))])
boxes_obj('obgl', [(s_ * 2.72, -16.5 + i * 3, .6, .04, 2.8, .9, 0) for i in range(26) for s_ in (-1, 1)], [toon('brgl', hx('b9d5dc'))])
for i in range(10): prim('box', f'obl{i}', (0, -16 + i * 6, 3.37), (.6, .1, .03), glow('lampw', hx('fff3d6'), 1.0), coll=NOINK)
boxes_obj('otac', [(0, 20, .015, .4, 80, .02, 0)], [YEL], coll=GROUND)
sign('obs', 'HKCEC  straight on', '會議展覽中心 直行', (0, 1.0, 2.95), 3.9, .82, col=NAVY)
prim('box', 'ob3', (-1.35, -4.4, 2.75), (.52, .06, .36), YEL); text('ob3t', 'B3', (-1.35, -4.49, 2.75), .5, INKT)['same_idx'] = 'ob3'
for i, (x, y, w, h) in enumerate(((-16, 10, 14, 30), (-18, 34, 14, 44), (17, 16, 14, 34), (19, 40, 14, 50), (-17, 58, 14, 36))): tower(f'obt{i}', x, y, w, 16, h, TC[i % 5], (GL2, GL3)[i % 2], 0, 12)
curt('og', 66, 60, 10, -7, lambda u: 9 + 5 * cs(u)); shell('ors', 62, 6, 80, 26, 12, .5, 4)
for i in range(4): c_ = car(f'oc{i}', [hx('c8443a'), hx('f4f1ea'), hx('2c3e66'), hx('3f7a52')][i], (-10, 14 + i * 8, -7)); drv(c_, 'location', 0, f'{-26 + i * 9}+{(6, -6)[i % 2]}*frame/15+{(-200, 200)[i % 2]}') if c_ else None
for i in range(9): wy(f'ow{i}', 260 + i, -1.8 + (i * .93) % 3.6, -9 + i * 3.6, 1.15, -11, 26, kid=(i == 4), d=(1, 1, -1)[i % 3])
shot('S8', 501, 535, (.4, -9.6, 1.9), (-.1, 8, 1.75), (.2, -8.3, 1.85), (-.1, 8, 1.75), 22)
setclose(O_, b0)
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

