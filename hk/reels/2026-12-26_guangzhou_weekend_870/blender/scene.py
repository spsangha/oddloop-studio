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
# =============== frame plan (15 fps) ===============# =============== 26 Dec shared sets: West Kowloon Station, Sky Corridor deck, high-speed train ===============
WOOD = toon('wood', hx('9a6c48')); GREEN = toon('green', hx('3f7a52')); ORG = toon('orange', hx('e2813c')); PURP = toon('purp', hx('7b6a9a')); WOODD = toon('woodd', hx('5e3c2a'))
AL = toon('alu', hx('e9ecee'), mottle=.03); AL2 = toon('alu2', hx('cbd3d9'), mottle=.03); GL2 = toon('gl2', hx('7fa3bd')); GL3 = toon('gl3', hx('9dbdd0')); GL4 = toon('gl4', hx('5d83a1'))
GRS = toon('grass', hx('7fa95f'), mottle=.12); GRS2 = toon('grass2', hx('5f9160'), mottle=.12); STEAM = wash('steam', hx('ffffff'), .33); RIP = toon('ripple', hx('b8d6df'), mottle=0)
LITW = glow('litw', hx('ffd98a'), 1.0); LITC = glow('litc', hx('fff0cf'), 1.0)
TC = [toon('tw%d' % i, hx(c)) for i, c in enumerate(('d9c7a4', 'c2ccd2', 'e2d8c4', 'a9bcc6', 'cdb59a'))]
LITOBS = []
def steam(nm, x, y, z, n=5, r=.09, h=1.1):
    for i in range(n):
        o = prim('sph', f'{nm}_st{i}', (x, y, z), (r, r, r), STEAM, coll=NOINK, seg=10); ph = i / n
        t = f'((frame*0.028+{ph:.2f})%1)'
        drv(o, 'location', 0, f'{x + (i % 3 - 1) * r * 2:.2f}+0.07*sin(frame*0.1+{i * 2})'); drv(o, 'location', 2, f'{z}+{h}*{t}')
        for a in range(3): drv(o, 'scale', a, f'{r}*(0.5+1.7*{t})*(1 if {t}<0.7 else (1-{t})/0.3)')
def tower(nm, x, y, w, d, h, a, b_, rz=0, nf=14, z0=0, lit=True):
    boxes_obj(nm, [(x, y, z0 + h / 2, w, d, h, 0, rz)] + [(x, y, z0 + (k + .6) * h / nf, w + .3, d + .3, h / nf * .42, 1, rz) for k in range(nf)], [a, b_])
    if lit:
        rr = random.Random(nm); bx = []
        for k in range(nf):
            for q in range(5):
                if rr.random() < .55:
                    dx = (-.4 + .2 * q) * w; c_, s_ = math.cos(rz), math.sin(rz); dy = -d / 2 - .3; bx.append((x + dx * c_ - dy * s_, y + dx * s_ + dy * c_, z0 + (k + .6) * h / nf, w * .15, .2, h / nf * .36, 0, rz))
        if bx: LITOBS.append(boxes_obj(nm + 'lit', bx, [LITW], coll=NOINK))
def ribbon(nm, path, w, mat, side=None, drop=.9, steps=0):
    """strip following path [(x,y,z)] with width w towards +y, vertical front fascia"""
    vs, fs, mi = [], [], []
    for (x, y, z) in path: vs += [(x, y, z), (x, y + w, z), (x, y, z - drop)]
    for i in range(len(path) - 1): a = i * 3; fs += [(a, a + 3, a + 4, a + 1), (a + 2, a + 5, a + 3, a)]; mi += [0, 1]
    return mesh(nm, vs, fs, [mat, side or AL], mi)
def ppath(x0, x1, z0, z1, yf, n=40, p=1.35):
    out = []
    for i in range(n + 1):
        t = i / n; out.append((x0 + (x1 - x0) * t, yf(t), z0 + (z1 - z0) * (t ** p if t < 1 else 1)))
    return out

def station(ox, oy=0):
    """Hong Kong West Kowloon Station from the Green Plaza: big swooping roof, glass hall, leaning columns, stepped Sky Corridor climbing the roof"""
    S_, b0 = begin('STN', (ox, oy, 0))
    prim('plane', 'stg', (0, 0, 0), (170, 90, 1), PAVE, coll=GROUND)
    hf = lambda u: 3.2 + 25 * math.exp(-((u - .22) / .52) ** 2)            # height of the roof's front edge
    fy = lambda u: -4 + 15 * (u - .22) ** 2 * 1.6
    vs, fs, mi = [], [], []; N, Mv = 48, 8
    for j in range(Mv + 1):
        v = j / Mv
        for i in range(N + 1):
            u = -1 + 2 * i / N; vs.append((u * 62, fy(u) - 8 + v * 78, hf(u) * (1 - .62 * v ** 1.2) + 1.2 * math.sin(v * 9 + u * 2) * .3))
    k = N + 1
    for j in range(Mv):
        for i in range(N): fs.append((j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i)); mi.append(j % 2)
    b_ = len(vs)
    for i in range(k): x, y, z = vs[i]; vs.append((x, y + .3, z - 1.5))
    for i in range(N): fs.append((i, b_ + i, b_ + i + 1, i + 1)); mi.append(2)
    b2 = len(vs)                                                           # timber-coloured soffit back to the glass
    for i in range(k): x, y, z = vs[i]; vs.append((x, y + 9, z - 2.2))
    for i in range(N): fs.append((b_ + i, b2 + i, b2 + i + 1, b_ + i + 1)); mi.append(3)
    mesh('stroof', vs, fs, [AL, AL2, WHITE, toon('soff', hx('d8b98e'))], mi)
    # glass hall
    vs, fs, mi = [], [], []; n = 36
    for i in range(n + 1):
        u = -.93 + 1.86 * i / n
        for q in range(6): vs.append((u * 62, fy(u) + 1.2, (hf(u) - 1.9) * q / 5))
    for i in range(n):
        for q in range(5): a = i * 6 + q; fs.append((a, a + 6, a + 7, a + 1)); mi.append((i + q) % 3)
    mesh('stgl', vs, fs, [GL2, GL3, GL4], mi)
    vs, fs = [], []
    for i in range(n):                                                     # lit hall at dusk
        u = -.93 + 1.86 * (i + .5) / n; h_ = (hf(u) - 1.9)
        for q in range(4):
            if (i * 3 + q) % 4 == 3: continue
            k_ = len(vs); a, bz = u * 62 - 1.3, h_ * (q + .15) / 5; vs += [(a, fy(u) + .9, bz), (a + 2.6, fy(u) + .9, bz), (a + 2.6, fy(u) + .9, bz + h_ * .15), (a, fy(u) + .9, bz + h_ * .15)]; fs.append((k_, k_ + 1, k_ + 2, k_ + 3))
    LITOBS.append(mesh('stlit', vs, fs, [LITW], coll=NOINK))
    for i, (x, tx) in enumerate(((-6, -14), (-2, 4), (18, 10), (22, 30), (38, 33), (42, 47))):
        u = tx / 62; rod(f'stc{i}', (x, fy(x / 62) - 2, 0), (tx, fy(u) - 6, hf(u) - 1.8), .55, WHITE, seg=10)
    boxes_obj('stent', [(14, -4.6, 5.9, 25, 1.2, 1.8, 0)] + [(4 + i * 4, -4.4, 2.5, .3, .5, 5, 0) for i in range(6)] + [(14, -4.2, 2.5, 20, .2, 5, 1)], [toon('stsign', hx('3b4a5c')), GL4])
    text('stzh', '香港西九龍站', (14, -5.4, 6.25), 1.35, BOARDW)['same_idx'] = 'stent'; text('sten', 'Hong Kong West Kowloon Station', (14, -5.4, 5.35), .72, BOARDW)['same_idx'] = 'stent'
    # Sky Corridor: planted slope, stepped path, planted slope, climbing left to the peak
    yf = lambda t: -30 + 17 * t ** .8
    P0 = ppath(-60, 9, .3, 25.5, yf); ribbon('sk1', P0, 2.2, GRS, AL, 1.4); ribbon('sk2', [(x, y + 2.2, z + .5) for x, y, z in P0], 3.2, CREAM, AL2, .5); ribbon('sk3', [(x, y + 5.4, z + 1.5) for x, y, z in P0], 3.0, GRS2, AL, 1.1); ribbon('sk4', [(x, y + 8.4, z + 2.3) for x, y, z in P0], 6, AL2, AL, .8)
    st = []
    for i in range(1, 120):
        t = i / 120; x = -60 + 69 * t; z = .3 + 25.2 * t ** 1.35; st.append((x, yf(t) + 3.8, z + .62, .28, 3.0, .22, 0))
    boxes_obj('skst', st, [toon('stepb', hx('b99a72'))], coll=NOINK)
    rr = random.Random(5)
    for i in range(34):
        t = (i + rr.random()) / 34; x = -60 + 69 * t; z = .3 + 25.2 * t ** 1.35; r_ = rr.uniform(.5, 1.0); prim('sph', f'skb{i}', (x, yf(t) + (1.0 if i % 2 else 6.8), z + (.4 if i % 2 else 1.9)), (r_, r_, r_ * .8), GRS2 if i % 2 else GRS, seg=10)
    for i in range(9):                                                     # people climbing the corridor
        t0 = .06 + i * .098; p = person(f'skp{i}', R.choice(CLO), R.choice(P['pants']), speed=1.0, phase=i, rr=random.Random(40 + i)); T = f'({t0:.3f}+0.0009*frame)'
        drv(p, 'location', 0, f'-60+69*{T}'); drv(p, 'location', 1, f'-30+17*{T}**0.8+3.6'); drv(p, 'location', 2, f'0.3+25.2*{T}**1.35+0.75'); p.rotation_euler = (0, 0, -math.pi / 2 + .2); p.scale = (1.25,) * 3
    # ICC and Union Square behind
    tower('icc', -34, 150, 30, 30, 150, GL2, toon('iccb', hx('b9cdd9')), .3, 30); boxes_obj('icct', [(-34, 150, 152, 26, 26, 6, 0, .3)], [AL])
    for i, (x, y, w, h) in enumerate(((-78, 140, 20, 82), (-104, 150, 20, 88), (6, 160, 18, 84), (34, 165, 20, 78), (64, 160, 20, 86), (94, 150, 22, 74), (-130, 140, 20, 70), (122, 150, 20, 66))): tower(f'us{i}', x, y, w, 16, h, TC[i % 5], (GL2, GL3)[i % 2], 0, 16)
    for i, x in enumerate((-40, 36, 47, 56, -52)): tree_round(f'stt{i}', x, -34 + (i % 3) * 2, 1.3)
    boxes_obj('stpl', [(30, -30, .4, 14, 3, .8, 0), (30, -30, .85, 13.4, 2.4, .2, 1), (-12, -43, .35, 9, 2.6, .7, 0), (-12, -43, .75, 8.4, 2, .2, 1)], [CONC, GRS])
    rl = random.Random(12)                                                 # Green Plaza lawns and hedges
    boxes_obj('stlw', [(-22, -38, .18, 22, 5, .36, 0, .12), (-22, -38, .4, 21.4, 4.4, .12, 1, .12), (10, -24, .18, 20, 4.4, .36, 0, -.08), (10, -24, .4, 19.4, 3.8, .12, 1, -.08), (22, -44, .18, 16, 4.6, .36, 0, .1), (22, -44, .4, 15.4, 4, .12, 1, .1), (-8, -20, .18, 13, 3.6, .36, 0, .1), (-8, -20, .4, 12.4, 3, .12, 1, .1)], [CONC, GRS])
    for i in range(26): cx_, cy_, w_ = ((-22, -38, 9), (10, -24, 8), (22, -44, 6), (-8, -20, 5))[i % 4]; q_ = rl.uniform(.5, .95); prim('sph', f'stlb{i}', (cx_ + rl.uniform(-w_, w_), cy_ + rl.uniform(-1.2, 1.2), .6), (q_, q_, q_ * .8), (GRS2, GREEN)[i % 2], seg=10)
    for i in range(5): x_walker(30 + i, -54.5 - (i % 2) * 1.1, -8 + i * 4, (1, -1)[i % 2], 1.1, -12, 14, kid=(i == 2))
    for i in range(12): x_walker(10 + i, -50 + (i % 6) * 2.4, -30 + i * 7, (1, -1)[i % 2], 1.15, -42, 46, kid=(i == 6))
    setclose(S_, b0)

def deck(ox):
    """Sky Corridor sightseeing deck: timber deck, glass rail, planters, West Kowloon and Hong Kong Island across the harbour"""
    D_, b0 = begin('DECK', (ox, 0, 0)); G = -24
    TIM = ground_mat('tim', hx('c49a68'), slab=(3.0, .28), mortar=.84)
    prim('plane', 'dk', (0, -9, 0), (16, 13, 1), TIM, coll=GROUND); prim('box', 'dkf', (0, 4.2, -.6), (16, .2, .6), AL)
    boxes_obj('dkr', [(-15 + i * 2.5, 3.7, .6, .08, .08, 1.2, 0) for i in range(13)] + [(0, 3.7, 1.22, 31, .16, .1, 0)] , [STEELW]); prim('box', 'dkg', (0, 3.75, .6), (15.5, .02, .52), wash('dglass', hx('cfe6ea'), .2), coll=NOINK)
    for s_ in (-1, 1):
        boxes_obj(f'dpl{s_}', [(s_ * 8.6, -2, .35, 3.2, 10, .7, 0), (s_ * 8.6, -2, .74, 2.9, 9.6, .12, 1)], [WOOD, GRS])
        for i in range(9): prim('sph', f'dpb{s_}{i}', (s_ * (8.6 + .9 * math.sin(i * 2.2)), -6 + i * 1.05, 1.0), (.7, .7, .55 + .15 * (i % 3)), GRS2 if i % 2 else GRS, seg=10)
        for i in range(8): rod(f'dgr{s_}{i}', (s_ * 7.4, -6 + i * 1.1, .7), (s_ * (7.2 + .3 * math.sin(i)), -5.9 + i * 1.1, 1.9), .025, toon('reed', hx('cdb878')))
    boxes_obj('dfp', [(-2.6, -2.6, .3, 2.6, .9, .6, 0), (-2.6, -2.6, .62, 2.4, .7, .1, 1)], [WOOD, GRS])
    for i in range(8): prim('sph', f'dfb{i}', (-3.6 + i * .3, -2.6 + .15 * (i % 2), .8), (.24, .22, .2 + .05 * (i % 3)), (GRS2, GRS, YEL, GRS2)[i % 4], seg=10)
    prim('box', 'dbn', (3.2, 0, .42), (1.4, .28, .06), WOOD); prim('box', 'dbn2', (3.2, 0, .2), (1.2, .2, .18), CONC)
    # Green Plaza, arts district, sea
    prim('plane', 'dgr', (0, 85, G), (300, 82, 1), toon('dpark', hx('a9bf8a')), coll=GROUND); prim('plane', 'dpv', (0, 55, G + .05), (300, 12, 1), PAVE, coll=GROUND)
    for i in range(34): prim('sph', f'dtr{i}', (R.uniform(-120, 120), 72 + R.random() * 80, G + 3), (4.5, 4.5, 4), GRS2 if i % 2 else GRS, seg=10)
    boxes_obj('mplus', [(74, 160, G + 6, 74, 26, 12, 0), (74, 160, G + 29, 80, 9, 34, 1)], [CONCD, toon('mpl', hx('7f8f92'))]); boxes_obj('mpls', [(74, 155, G + 15 + i * 3.5, 78, .4, 1.0, 0) for i in range(9)], [toon('mpld', hx('a7b4b6'))])
    LITOBS.append(boxes_obj('mplit', [(74, 154.6, G + 29, 56, .3, 18, 0)], [glow('mpg', hx('f2b8a0'), 1.0)], coll=NOINK))
    prim('box', 'xiqu', (-54, 118, G + 12), (17, 15, 12), toon('xq', hx('c3cbd0'))); prim('box', 'xiqud', (-54, 102.8, G + 7), (5, .3, 7), LITW, coll=NOINK)
    prim('plane', 'dsea', (0, 330, G - 1), (600, 165, 1), SEA, coll=GROUND)
    for i in range(70):
        x, y = R.uniform(-170, 170), 172 + R.random() * 200; o = prim('box', f'drp{i}', (x, y, G - .9), (R.uniform(3, 9), .3, .05), RIP, coll=NOINK); drv(o, 'location', 0, f'{x:.1f}+3*sin(frame*0.05+{i})')
    Y = 400
    for i in range(26): tower(f'hi{i}', -200 + i * 16 + R.uniform(-3, 3), Y + (i % 3) * 14, 13, 12, R.uniform(38, 74), TC[i % 5], (GL2, GL3)[i % 2], 0, 11, G)
    # IFC 2: tall, stepped, clawed crown
    tower('ifc', 22, Y - 14, 19, 19, 122, AL2, GL3, 0, 30, G); boxes_obj('ifcc', [(22, Y - 14, G + 126, 15, 15, 10, 0)] + [(22 + dx, Y - 14 + dy, G + 133, 1.6, 1.6, 9, 1) for dx in (-7, -3.5, 0, 3.5, 7) for dy in (-7, 7)], [AL2, WHITE])
    tower('ifc1', 48, Y - 8, 16, 16, 66, AL2, GL3, 0, 18, G); boxes_obj('ifc1c', [(48, Y - 8, G + 68, 12, 12, 5, 0)], [WHITE])
    # Bank of China: triangular prisms with white cross bracing
    BX = -46; prim('box', 'boc', (BX, Y - 10, G + 32), (8, 8, 32), GL4); prim('box', 'boc2', (BX + 3, Y - 8, G + 78), (5, 5, 15), GL4); prim('cone', 'boc3', (BX + 3, Y - 8, G + 98), (7, 7, 6), GL4, seg=4, rot=(0, 0, math.pi / 4)); rod('bocm1', (BX + 1, Y - 8, G + 100), (BX + 1, Y - 8, G + 118), .4, WHITE); rod('bocm2', (BX + 5, Y - 8, G + 100), (BX + 5, Y - 8, G + 118), .4, WHITE)
    for i in range(4):
        z = G + i * 16
        for a, b in (((-8, 0), (8, 16)), ((8, 0), (-8, 16)), ((-8, 16), (8, 16))): rod(f'bx{i}{a[0]}{a[1]}{b[1]}{b[0]}', (BX + a[0], Y - 18.6, z + a[1]), (BX + b[0], Y - 18.6, z + b[1]), .55, WHITE)
    for a, b in (((-2, 64), (8, 93)), ((8, 64), (-2, 93))): rod(f'by{a[0]}', (BX + a[0], Y - 13.6, G + a[1]), (BX + b[0], Y - 13.6, G + b[1]), .5, WHITE)
    tower('cplz', -118, Y, 17, 17, 100, toon('cpg', hx('c9a76a')), toon('cps', hx('b9c6cc')), .6, 24, G); prim('cone', 'cplt', (-118, Y, G + 107), (11, 11, 8), toon('cpg', hx('c9a76a')), seg=4, rot=(0, 0, .6 + math.pi / 4)); rod('cplm', (-118, Y, G + 114), (-118, Y, G + 132), .5, STEELW)
    for i, (x, sx, h) in enumerate(((-190, 100, 74), (-80, 90, 92), (20, 110, 112), (130, 90, 100), (210, 90, 66))): hill(f'dh{i}', x, 520, sx, 40, h, HILL if i % 2 else HILLF, G)
    prim('box', 'pktw', (24, 484, G + 106), (8, 4, 3), WHITE); prim('box', 'pktw2', (24, 484, G + 101), (3, 3, 4), WHITE)
    def fer(nm, y, x0, sp, body, s=1):
        r, b = setgroup(nm, (x0, y, G - .6)); r.scale = (s,) * 3
        boxes_obj(nm + 'h', [(0, 0, 1.0, 20, 6, 2.0, 0), (0, 0, 3.0, 17, 5.4, 2.0, 1), (0, 0, 5.0, 14, 5, 1.8, 1), (0, 0, 6.05, 15.5, 5.8, .25, 0)] + [(-7 + q * 1.75, -2.75, 3.1, 1.2, .1, 1.0, 2) for q in range(9)], [body, WHITE, GLASS]); setclose(r, b); drv(r, 'location', 0, f'{x0}+{sp}*frame/15')
    fer('df1', 210, -30, 4, GREEN, 1.3); fer('df2', 260, 70, -5, RED, 1.4)
    setclose(D_, b0)

def train(nm, L=78, band=None):
    """white high-speed train along x, nose at +x; returns root"""
    root, b = setgroup(nm, (0, 0, 0)); band = band or toon('trblue', hx('2f5d9a'))
    ring = [(-1.62, .55), (-1.72, 1.2), (-1.74, 1.55), (-1.72, 2.3), (-1.6, 2.95), (-1.25, 3.5), (-.6, 3.78), (.6, 3.78), (1.25, 3.5), (1.6, 2.95), (1.72, 2.3), (1.74, 1.55), (1.72, 1.2), (1.62, .55)]
    NZ = 8.5; xs = [(-L / 2, 1, 1)] + [(L / 2 - NZ, 1, 1)]
    for i in range(1, 11): t = i / 10; xs.append((L / 2 - NZ + NZ * t, max(.12, (1 - t ** 2.6) ** .5), max(.16, (1 - t ** 1.7))))
    vs, fs, mi = [], [], []; k = len(ring); TW = WHITE; WS = toon('wshield', hx('2f3f55')); GD = toon('trgold', hx('d9a441'))
    for x, w, h in xs:
        for (y, z) in ring: vs.append((x, y * w, .55 + (z - .55) * h))
    for i in range(len(xs) - 1):
        for q in range(k - 1):
            a = i * k + q; fs.append((a, a + k, a + k + 1, a + 1)); m = 0
            if q in (1, 11): m = 1
            if q in (0, 12): m = 2
            if 3 <= i <= 6 and q in (5, 6, 7): m = 3
            mi.append(m)
    mesh(nm + 'body', vs, fs, [TW, band, GD, WS], mi)
    wb = []
    for s_ in (-1, 1): wb += [(-L / 2 + 2 + i * 2.1, s_ * 1.72, 2.35, 1.35, .06, .72, 0) for i in range(int((L - NZ - 4) / 2.1)) if i % 11 not in (0, 10)] + [(-L / 2 + 2 + i * 2.1, s_ * 1.73, 1.95, .95, .06, 1.9, 1) for i in range(int((L - NZ - 4) / 2.1)) if i % 11 in (0, 10)]
    boxes_obj(nm + 'w', wb, [WS, AL2]); boxes_obj(nm + 'u', [(-4, 0, .3, L - 10, 2.6, .5, 0)], [DARK])
    for s_ in (-1, 1): prim('sph', f'{nm}hl{s_}', (L / 2 - 2.6, s_ * .98, 1.35), (.5, .16, .16), LITC, coll=NOINK, rot=(0, 0, -s_ * .32))
    setclose(root, b); return root

def platform(ox, no, dest_en, dest_zh, stn_en, stn_zh, f0, f1, arrive=True, seed=1):
    """station platform at x offset ox; the train runs along x, nose to camera"""
    t_ = f'pf{seed}'; A_, b0 = begin(t_.upper(), (ox, 0, 0))
    prim('plane', t_ + 'p', (0, -6.6, 0), (60, 4.4, 1), FLOOR, coll=GROUND); prim('box', t_ + 'pe', (0, -2.35, -.6), (60, .15, .6), CONCD); prim('box', t_ + 'yl', (0, -3.0, .012), (60, .12, .012), YEL, coll=GROUND)
    prim('plane', t_ + 'tr', (0, 0, -1.2), (60, 2.4, 1), CONCD, coll=GROUND); prim('plane', t_ + 'p2', (0, 7, 0), (60, 4.6, 1), FLOOR, coll=GROUND)
    boxes_obj(t_ + 'w', [(0, 11.4, 3.6, 120, .3, 7.2, 0), (0, 11.2, 5.2, 120, .1, .5, 1), (0, 0, 7.3, 120, 24, .3, 2)] + [(-55 + i * 8, 8.6, 3.6, .7, .7, 7.2, 1) for i in range(15)] + [(-55 + i * 8, -10.4, 3.6, .7, .7, 7.2, 1) for i in range(15)] + [(-56 + i * 4, 0, 7.05, .3, 24, .3, 1) for i in range(29)], [toon('pwall', hx('d9d2c4')), WHITE, toon('pceil', hx('c9cdd0'))])
    for i in range(14): boxes_obj(f'{t_}l{i}', [(-52 + i * 8, -6.2, 6.9, 5, .3, .1, 0), (-52 + i * 8, 5.8, 6.9, 5, .3, .1, 0)], [LITC], coll=NOINK)
    r = train(t_ + 'tn'); r.location = (0, 0, -1.0)
    if arrive: drv(r, 'location', 0, f'-36.5-13.0*max(0,1-(frame-{f0})/{(f1 - f0) * .8:.1f})**2')
    else: drv(r, 'location', 0, f'-37.5+0.9*(max(0,frame-{f0})/15)**2')
    sign(t_ + 'sg', dest_en, dest_zh, (5.0, -4.6, 4.55), 4.0, 1.3, toon('sgn', hx('27415f')), rot=(math.radians(90), 0, math.pi / 2)); rod(t_ + 'r1', (5.0, -5.8, 5.1), (5.0, -5.8, 7), .04, DARK); rod(t_ + 'r2', (5.0, -3.4, 5.1), (5.0, -3.4, 7), .04, DARK)
    for i in range(6): wy_ = x_walker(60 * seed + i, -5.0 - (i % 3) * 1.5, -14 + i * 4.2, (1, -1)[i % 2], 1.1, -22, 14, kid=(i == 3))
    setclose(A_, b0)
# =============== frame plan (15 fps) MAIN: Guangzhou weekend ===============
F = dict(S1=0, S1b=21, S2=38, S2b=95, S3=142, S4=180, S5=225, S5b=258, S6=290, S7=335, S7b=370, S8=398, S8b=429, S9=456, S9b=499, S10=533); END = 610
for k_, c_ in (('S1', DAY), ('S6', DUSK), ('S7', DAY), ('S10', SUNSET)): sky(F[k_], *c_)
BRK = toon('gbrick', hx('a3a69c'), mottle=.12); BRKD = toon('gbrickd', hx('7f837c'), mottle=.12); TILEG = toon('rooft', hx('59645f'), mottle=.12); TILEG2 = toon('rooft2', hx('6d7973'), mottle=.12); STO = toon('gstone', hx('d2c8b4'), mottle=.1); DOORB = toon('doorb', hx('2f2a2c'))
MOS = [toon(f'mos{i}', hx(c)) for i, c in enumerate(('c8443a', 'e8b64a', '3f7a5c', '2f5d8a', 'f1e3c0', 'd9764a', '5b8fc4'))]
def qwin(nm, x, y, z, w, h, n=3, m=4):
    """Manchuria window: coloured glass grid in a dark timber frame"""
    boxes_obj(nm, [(x, y, z, w, .1, h, 0)] + [(x - w / 2 + w * (i + .5) / n, y - .06, z - h / 2 + h * (j + .5) / m, w / n * .78, .04, h / m * .78, 1 + (i * 2 + j * 3) % 5) for i in range(n) for j in range(m)], [WOODD, MOS[0], MOS[1], MOS[2], MOS[3], MOS[4]])
def lantern(nm, x, y, z, r=.32):
    o = prim('sph', nm, (x, y, z), (r, r, r * .86), glow('lanr', hx('e0503c'), 1.0), seg=12); prim('cyl', nm + 'c', (x, y, z + r * .86), (r * .4, r * .4, .04), GOLD, seg=8); prim('cyl', nm + 'd', (x, y, z - r * .86), (r * .4, r * .4, .04), GOLD, seg=8); prim('box', nm + 't', (x, y, z - r * 1.5), (.03, .03, r * .5), RED); rod(nm + 'w', (x, y, z + r), (x, y, z + r + .8), .012, DARK)
# =============== CANTON: Canton Tower across the Pearl River, train on its viaduct ===============
C_, b0 = begin('CANTON', (0, 0, 0))
prim('plane', 'cg', (0, -20, 0), (170, 50, 1), GRS, coll=GROUND); prim('plane', 'cr', (0, 95, -.6), (260, 66, 1), SEA, coll=GROUND); prim('plane', 'cb', (0, 260, 0), (300, 105, 1), GRS2, coll=GROUND)
for i in range(40):
    x, y = R.uniform(-90, 90), 36 + R.random() * 100; o = prim('box', f'crp{i}', (x, y, -.5), (R.uniform(1.5, 4), .15, .03), RIP, coll=NOINK); drv(o, 'location', 0, f'{x:.1f}+1.5*sin(frame*0.05+{i})')
TX, TY, TH = 9, 178, 118; LAT = toon('lat', hx('8fa9c2')); NT = 26
ell = lambda a, z: (lambda s: (TX + (5.2 + 7.6 * (abs(s - .62) / .62) ** 1.7) * math.cos(a + s * 1.0), TY + (4.6 + 5.6 * (abs(s - .62) / .62) ** 1.7) * math.sin(a + s * 1.0), z))(z / TH)
for i in range(NT):
    a = i * 2 * math.pi / NT
    for q in range(8): rod(f'ct{i}_{q}', ell(a, TH * q / 8), ell(a, TH * (q + 1) / 8), .62, LAT, seg=5, coll=INK if i % 2 else NOINK)
for q in range(1, 25):
    z = TH * q / 24
    for i in range(16): rod(f'cr{q}_{i}', ell(i * math.pi / 8, z), ell((i + 1) * math.pi / 8, z), .24, toon('lat2', hx('6d8aa6')), seg=4, coll=NOINK)
prim('cyl', 'ctc', (TX, TY, TH / 2), (3.0, 3.0, TH / 2), toon('ctcore', hx('4f7090')), seg=14)
for z, r in ((26, 6.8), (58, 4.8), (84, 5.4), (108, 7.6)): prim('cyl', f'ctp{z}', (TX, TY, z), (r, r * .8, 3.5), toon('ctpod', hx('7e9ab4')), seg=16)
rod('ctm', (TX, TY, TH), (TX, TY, TH + 20), 1.0, LAT, seg=6); rod('ctm2', (TX, TY, TH + 20), (TX, TY, TH + 36), .5, RED, seg=6)
for i, (x, w, h) in enumerate(((-82, 18, 60), (-62, 16, 84), (-42, 16, 96), (-23, 13, 70), (36, 15, 62), (54, 17, 78), (74, 18, 56), (94, 18, 70), (-104, 18, 50), (114, 18, 48))): tower(f'zj{i}', x, 205 + (i % 3) * 12, w, 14, h, TC[i % 5], (GL2, GL3)[i % 2], 0, 14)
boxes_obj('viad', [(0, 8, 5.6, 320, 6.4, 1.1, 0), (0, 4.9, 6.6, 320, .25, 1.0, 1), (0, 11.1, 6.6, 320, .25, 1.0, 1)] + [(-150 + i * 20, 8, 2.6, 3, 3.6, 5.2, 0) for i in range(16)], [CONC, STEELW])
hk = train('ctr', 84); hk.location = (0, 8, 6.0); drv(hk, 'location', 0, f'-34+15*frame/15')
for i, x in enumerate((-22, -13, 22, 29, 36)): tree_round(f'cty{i}', x, -1 + (i % 2) * 2, 1.0)
prim('plane', 'cpr', (0, -16, .03), (170, 7.5, 1), PAVE, coll=GROUND); boxes_obj('chd', [(0, -7.6, .5, 200, 1.4, 1.0, 0)], [GREEN]); boxes_obj('cbn', [(2, -9.6, .5, 2.6, .5, .1, 0), (2, -9.35, .95, 2.6, .08, .5, 0), (1, -9.6, .25, .1, .4, .5, 1), (3, -9.6, .25, .1, .4, .5, 1)], [WOOD, DARK])
for i in range(9): x_walker(200 + i, -11 - (i % 4) * 2.4, -8 + i * 4, (1, -1)[i % 2], 1.1, -14, 30, kid=(i == 4))
tn2 = train('ctr2', 84); tn2.location = (0, 8, 6.0); drv(tn2, 'location', 0, f'-36+5*max(0,frame-{F["S10"]})/15'); vis([o for o in bpy.data.objects if o.name.startswith('ctr2') and o.type == 'MESH'], F['S10']); vis([o for o in bpy.data.objects if o.name.startswith('ctr') and not o.name.startswith('ctr2') and o.type == 'MESH'], 0, F['S1b'])
shot('S1', 0, 20, (21, -31, 3.2), (6, 30, 26), (19.5, -30, 3.2), (6, 30, 26.5), 20)
shot('S10', F['S10'], 609, (17, -40, 6), (-13, 40, 14), (14, -37, 6), (-14, 40, 14.5), 25)
setclose(C_, b0)
# =============== BOARD: departures at the ticket hall ===============
B_, b0 = begin('BOARD', (900, 0, 0)); prim('plane', 'bf', (0, 0, 0), (20, 16, 1), FLOOR, coll=GROUND)
boxes_obj('bw', [(0, 8, 5, 40, .3, 10, 0), (0, 7.8, 9.2, 40, .2, .5, 1), (0, 0, 10, 40, 18, .3, 1)], [toon('pwall', hx('d9d2c4')), WHITE])
BD = toon('brd', hx('20303f'), mottle=.03); prim('box', 'bb', (0, 7.2, 5.2), (3.3, .14, 2.9), BD); prim('box', 'bbh', (0, 7.1, 7.55), (3.3, .1, .56), toon('brdh', hx('2f5d9a')))
def bt(nm, s, x, z, sz, m, par='bb'): text(nm, s, (x, 6.98, z), sz, m)['same_idx'] = par
bt('bt1', '廣州南 → 香港', 0, 7.72, .52, BOARDW, 'bbh'); bt('bt2', 'Guangzhou South to Hong Kong', 0, 7.27, .29, BOARDW, 'bbh')
prim('box', 'brw', (0, 7.08, 5.75), (3.1, .06, .85), toon('brow', hx('f2c14a'))); bt('bt3', 'T5607', -1.75, 5.95, .66, INKT, 'brw'); bt('bt4', '13:20', -1.75, 5.32, .46, INKT, 'brw'); o = text('bt5', 'HK$218', (1.2, 6.95, 5.72), .8, REDT); o['same_idx'] = 'brw'
for a in range(3): drv(o, 'scale', a, '1+0.05*sin(frame*0.5)')
bt('bt6', '其他班次', -1.55, 4.15, .5, BOARDW); bt('bt7', 'Other trains', -1.55, 3.62, .36, BOARDW); bt('bt8', 'HK$251', 1.4, 3.9, .7, toon('greyt', hx('b8c2ca'), mottle=0)); bt('bt9', '二等座 2nd class', 0, 2.8, .34, YEL)
for i, (x, k_) in enumerate(((-1.5, 0), (-.7, 0), (1.5, 0), (2.4, 1), (-2.6, 0))): still(f'bp{i}', x, 3.8 - (i % 2) * .5, (i - 2) * .12, seed=70 + i, kid=bool(k_), bag='back' if i % 2 else 'strap')
for i, x in enumerate((-1.1, 2.0)): boxes_obj(f'bsu{i}', [(x, 3.6, .42, .4, .26, .62, 0), (x, 3.72, .9, .28, .04, .36, 1)], [(RED, TEAL)[i], DARK])
for i in range(4): x_walker(80 + i, 5.4 - i * .5, -8 + i * 4, (1, -1)[i % 2], 1.1, -9, 9)
shot('S1b', 21, 37, (.4, -5.4, 2.6), (0, 7, 4.9), (.3, -4.6, 2.8), (0, 7, 5.0), 27)
shot('S2b', 95, 141, (0, -3.6, 3.6), (0, 7, 4.6), (0, -2.6, 3.9), (0, 7, 4.8), 26)
setclose(B_, b0)
platform(1800, 'T5607', 'T5607 to Hong Kong', 'T5607 往香港西九龍', 'Guangzhou South', '廣州南站', 38, 94, True, 1)
CUR[:] = [1800, 0, 0]; shot('S2', 38, 94, (14.6, -5.2, 1.9), (0, -3.0, 2.7), (13.8, -5.0, 1.9), (0, -3.2, 2.8), 26)
platform(2700, 'T5607', 'Guangzhou South', '廣州南站', '', '', 499, 532, False, 2)
CUR[:] = [2700, 0, 0]; shot('S9b', 499, 532, (15.0, -6.6, 2.4), (0, -1.4, 2.9), (14.4, -6.4, 2.4), (0, -1.4, 3.0), 26)
station(3600); 
shot('S3', 142, 179, (4, -74, 5), (1, 0, 13), (3, -66, 5), (1, 0, 14), 23)
# =============== DOCS: the counter ===============
O_, b0 = begin('DOCS', (4500, 0, 0)); prim('plane', 'of', (0, 6, 0), (14, 14, 1), FLOOR, coll=GROUND)
boxes_obj('ow', [(0, 14, 4, 28, .3, 8, 0), (0, 13.7, 4.9, 9, .2, 1.4, 1)], [toon('pwall', hx('d9d2c4')), toon('sgn', hx('27415f'))]); text('ot1', '出境 Departures', (0, 13.55, 4.9), .8, BOARDW)['same_idx'] = 'ow'
boxes_obj('ogt', [(-6 + i * 2.4, 9, .55, .5, 2.6, 1.1, 0) for i in range(6)] + [(-6 + i * 2.4, 7.68, 1.0, .3, .05, .12, 1) for i in range(6)], [STEELW, glow('greenl', hx('7be08a'), 1.2)])
prim('box', 'oc', (0, 0, .5), (2.4, .85, .5), CREAM); prim('box', 'oct', (0, 0, 1.03), (2.5, .95, .05), WOOD)
FL = (0, 0, 0)
def item(nm, x, y, rz, w, h, col, t0):
    r, b = setgroup(nm, (x, y, 1.09)); prim('box', nm + 'b', (0, 0, 0), (w / 2, h / 2, .022), col); return r, b
r, b = item('pm', -.62, -.12, .12, .74, .48, toon('pmb', hx('cfe0ea')), 0); prim('box', 'pmh', (0, .16, .024), (.35, .055, .004), toon('sgn', hx('27415f')), coll=NOINK); text('pmt', '回鄉證', (.1, .04, .03), .13, INKT, rot=FL)['same_idx'] = 'pmb'; text('pmt2', 'Travel Permit', (.1, -.09, .03), .074, INKT, rot=FL)['same_idx'] = 'pmb'; prim('box', 'pmp', (-.25, -.03, .024), (.075, .1, .004), toon('tee0', hx('e9e4d8')), coll=NOINK); prim('sph', 'pmf', (-.25, -.01, .03), (.04, .05, .005), toon('skin1', SKINS[1]), coll=NOINK); setclose(r, b)
r, b = item('pp', .2, .02, -.1, .54, .74, toon('ppb', hx('7d2f3a')), 0); text('ppt', '護照', (0, .1, .03), .16, YEL, rot=FL)['same_idx'] = 'ppb'; text('ppt2', 'PASSPORT', (0, -.12, .03), .085, YEL, rot=FL)['same_idx'] = 'ppb'; setclose(r, b)
r, b = item('ph', .94, -.08, .06, .44, .84, DARK, 0); prim('box', 'phs', (0, 0, .024), (.195, .39, .004), toon('phb', hx('2f77c9'), mottle=0), coll=NOINK); text('pht', '支付寶', (0, .28, .034), .11, BOARDW, rot=FL)['same_idx'] = 'phb'; text('pht2', 'Alipay', (0, .17, .034), .09, BOARDW, rot=FL)['same_idx'] = 'phb'; prim('box', 'phq', (0, -.12, .028), (.16, .16, .004), BOARDW, coll=NOINK); rq = random.Random(4)
boxes_obj('phqq', [(-.13 + i * .037, -.25 + j * .037, .034, .034, .034, .004, 0) for i in range(8) for j in range(8) if rq.random() < .5 or (i < 2 and j < 2) or (i > 5 and j > 5) or (i < 2 and j > 5)], [INKT], coll=NOINK); setclose(r, b); drv(r, 'location', 1, f'-.08-.9*max(0,1-(frame-{F["S4"] + 22})/8)*(frame<{F["S4"] + 30})')
p = still('od0', -.15, 1.35, math.pi, seed=5, bag='strap', face=True, cloth=hx('4d7a5a')); reach('od0', 1, .75, .55); reach('od0', -1, .75, .55)
for i in range(5): wy(f'ow{i}', 90 + i, -5 + i * 2.4, 3 + i * 1.3, 1.0, 2.6, 12.5, kid=(i == 2))
shot('S4', 180, 224, (.15, -2.6, 3.35), (.13, .5, 1.05), (.15, -2.35, 3.15), (.13, .5, 1.05), 25)
setclose(O_, b0)
# =============== CHEN: Chen Clan Ancestral Hall ===============
N_, b0 = begin('CHEN', (5400, 0, 0)); prim('plane', 'nf', (0, -10, 0), (70, 30, 1), PAVE, coll=GROUND); rc = random.Random(8)
def ridge(nm, x, y, z, w, h, n):
    prim('box', nm + 'b', (x, y, z + h * .5), (w / 2, .35, h * .5), STO); bx = []
    for i in range(int(n * 2.2)):
        for q in range(4): xx = x - w / 2 + w * (i + .5) / int(n * 2.2); bx.append((xx, y - .4 - .05 * rc.random(), z + h * (.14 + .24 * q), w / n * .36, .14 + .1 * rc.random(), h * rc.uniform(.13, .2), rc.randrange(7)))
    boxes_obj(nm + 'm', bx, MOS)
    for i in range(int(n * .8)): xx = x - w / 2 + w * (i + .5) / int(n * .8); prim(rc.choice(['cone', 'sph', 'cyl']), f'{nm}f{i}', (xx, y, z + h + .28), (w / n * .42, .2, .3 + .25 * rc.random()), MOS[rc.randrange(7)], seg=8)
    for s in (-1, 1):
        for q in range(3): prim('box', f'{nm}e{s}{q}', (x + s * (w / 2 + .2 + q * .42), y, z + h * .7 + q * .5), (.36, .28, .3 + .12 * q), MOS[(q + 1) % 7], rot=(0, -s * .5, 0))
def hallr(nm, x, y, w, d, hw, hr, rh):
    vs = [(x - w / 2 - .5, y - d / 2 - 1.2, hw - .15), (x + w / 2 + .5, y - d / 2 - 1.2, hw - .15), (x + w / 2 + .5, y, hr), (x - w / 2 - .5, y, hr), (x - w / 2 - .5, y + d / 2 + 1, hw), (x + w / 2 + .5, y + d / 2 + 1, hw)]
    mesh(nm + 'r', vs, [(0, 1, 2, 3), (3, 2, 5, 4)], [TILEG]); boxes_obj(nm + 'rf', [(x, y - d / 2 - 1.2, hw - .2, w + 1, .16, .24, 0)], [GREEN])
    for i in range(int(w / .55)): xx = x - w / 2 + (i + .5) * .55; rod(f'{nm}t{i}', (xx, y - d / 2 - 1.2, hw - .05), (xx, y, hr + .1), .1, TILEG2, seg=6)
    ridge(nm + 'g', x, y, hr, w - .6, rh, max(8, int(w * 1.2)))
    boxes_obj(nm + 'w', [(x, y + .3, hw / 2, w, d - 2.4, hw, 0), (x, y - d / 2 + 1.4, .35, w, d * .5, .7, 1)], [BRK, STO])
hallr('hm', 0, 0, 17, 9, 7.4, 11.2, 2.2); hallr('hl', -17.5, 1, 13, 8, 6.4, 9.4, 1.5); hallr('hr', 17.5, 1, 13, 8, 6.4, 9.4, 1.5)
for i, x in enumerate((-8, -4.2, 4.2, 8)): boxes_obj(f'ncl{i}', [(x, -4.6, 3.6, .55, .55, 7.2, 0), (x, -4.6, .5, .9, .9, 1.0, 0)], [STO])
boxes_obj('nbm', [(0, -4.6, 6.7, 17, .5, .55, 0)] + [(-6.1 + i * 4.07, -4.5, 6.25, .5, .4, .7, 1 + i % 4) for i in range(4)], [STO] + MOS[:4])
boxes_obj('ndr', [(0, -3.05, 3.2, 4.2, .2, 5.0, 0), (0, -3.18, 3.2, .1, .1, 5.0, 1)], [DOORB, GOLD])
for s in (-1, 1):                                                          # painted door gods
    prim('sph', f'dgb{s}', (s * 1.05, -3.2, 2.9), (.7, .06, 1.5), MOS[0 if s < 0 else 3], seg=14); prim('sph', f'dgh{s}', (s * 1.05, -3.26, 4.55), (.34, .06, .4), toon('skin0', SKINS[0]), seg=12); prim('cone', f'dgc{s}', (s * 1.05, -3.26, 5.1), (.5, .06, .32), GOLD, seg=8); prim('box', f'dgs{s}', (s * 1.6, -3.28, 3.2), (.05, .04, 1.9), GOLD); prim('box', f'dgt{s}', (s * 1.05, -3.3, 2.7), (.55, .04, .12), GOLD)
prim('box', 'nsn', (0, -4.95, 6.15), (2.1, .1, .55), toon('nsnb', hx('5e2a22'))); text('nst', '陳氏書院', (0, -5.08, 6.15), .86, YEL)['same_idx'] = 'nsn'
for s in (-1, 1):
    prim('cyl', f'nd{s}', (s * 3.3, -3.9, 1.5), (.75, .75, .16), STO, rot=(math.pi / 2, 0, 0), seg=20); prim('box', f'ndb{s}', (s * 3.3, -3.9, .45), (.7, .4, .45), STO); qwin(f'nq{s}', s * 17.5, -2.8, 3.4, 2.2, 2.6); prim('box', f'nfr{s}', (s * 17.5, -2.75, 5.4), (5.4, .1, .4), MOS[4])
    for q in range(12): prim('sph', f'nfm{s}{q}', (s * 17.5 - 4.9 + q * .9, -2.9, 5.4), (.35, .06, .26), MOS[q % 7], seg=8)
    boxes_obj(f'ngp{s}', [(s * 10.9, -3.2, 3.4, 1.0, 5.4, 6.8, 0)], [BRKD])
for i, x in enumerate((-24, -13, 13.5, 24)): tree_round(f'ntr{i}', x, -13 - (i % 2), 1.25)
for i in range(9): x_walker(100 + i, -9 - (i % 4) * 2.0, -12 + i * 3, (1, -1)[i % 2], .95, -15, 15, kid=(i == 3))
still('nv0', -2.0, -12, .2, seed=91, bag='back'); still('nv1', -1.1, -12.2, -.1, seed=92, bag=''); phone('nv0'); reach('nv0', 1, 1.9, .4)
shot('S5', 225, 257, (-3.5, -25, 2.4), (0, 0, 7.4), (-2.5, -22.5, 2.4), (0, 0, 7.6), 24)
shot('S5b', 258, 289, (-6, -15.5, 8), (1, 0, 10.8), (-1.5, -15.0, 8), (4, 0, 10.8), 30)
setclose(N_, b0)
# =============== LANE: Yongqing Fang ===============
L_, b0 = begin('LANE', (6300, 0, 0)); prim('plane', 'lf', (0, 14, 0), (14, 30, 1), ground_mat('lanef', hx('b9b2a6'), slab=(1.6, .5), mortar=.8), coll=GROUND)
def house(nm, s, y, w, h, col, k):
    x = s * 5.2; fx = s * 2.95
    boxes_obj(nm, [(x, y, h / 2, 4.4, w, h, 0), (x - s * .1, y, h + .15, 4.8, w + .1, .3, 1), (x - s * .05, y, h + .8, 4.4, w * .9, 1.0, 0)], [col, STO])
    bx = []
    for f in range(2):
        z = 1.5 + f * 3.1
        for q in (-1, 1):
            yy = y + q * w * .25; bx.append((fx, yy, z + .1, .12, w * .3, 2.2, 0))
            for a in range(3):
                for c in range(4): bx.append((fx - s * .07, yy - w * .15 + w * .3 * (a + .5) / 3, z - 1.0 + 2.2 * (c + .5) / 4, .04, w * .08, .42, 1 + (a * 2 + c + k) % 5))
    boxes_obj(nm + 'q', bx, [WOODD, glow('g1', hx('f0b04a'), 1.0), glow('g2', hx('e0664a'), 1.0), glow('g3', hx('6fb08a'), 1.0), glow('g4', hx('6f9fd0'), 1.0), glow('g5', hx('fbe3a8'), 1.0)])
    if h > 6.5: boxes_obj(nm + 'bal', [(fx - s * .45, y, 3.35, .9, w * .8, .14, 0), (fx - s * .85, y, 3.9, .06, w * .8, .08, 0)] + [(fx - s * .85, y - w * .38 + i * w * .095, 3.6, .05, .05, .6, 0) for i in range(9)], [DARK])
for i in range(6):
    for s in (-1, 1): house(f'lh{i}{s}', s, 1.5 + i * 5.2 + (s > 0) * 1.2, 5.0, (7.0, 6.2, 7.6)[(i + (s > 0)) % 3], (BRK, toon('lhc1', hx('d8b48a')), BRKD, toon('lhc2', hx('c9a08a')))[(i + (s > 0) * 2) % 4], i + (s > 0))
for i in range(5):
    bulb_string(f'lb{i}', (-2.9, 1 + i * 4.6, 5.6), (2.9, 2.6 + i * 4.6, 5.4), 9, .6)
    for q in (-1, 0, 1): lantern(f'll{i}{q}', q * 1.5, 2.2 + i * 4.6, 5.0 - .25 * (q == 0), .3)
boxes_obj('larc', [(-2.6, -.8, 2.4, .5, .5, 4.8, 0), (2.6, -.8, 2.4, .5, .5, 4.8, 0), (0, -.8, 4.95, 6.2, .7, .3, 1)], [STO, TILEG]); prim('box', 'lsn', (0, -.95, 4.2), (2.1, .1, .56), WOODD); text('lst', '永慶坊', (0, -1.08, 4.36), .6, YEL)['same_idx'] = 'lsn'; text('lst2', 'Yongqing Fang', (0, -1.08, 3.86), .32, BOARDW)['same_idx'] = 'lsn'
for i in range(9): wy(f'lw{i}', 120 + i, -1.9 + (i * 1.37) % 3.8, 1 + i * 2.1, .8, -1.2, 20, kid=(i == 4), d=(1, -1)[i % 2])
still('ls0', -2.0, 1.0, .6, seed=130, bag='strap'); still('ls1', 1.9, 2.4, -.9, seed=131)
shot('S6', 290, 334, (.5, -7.2, 1.9), (0, 6, 4.6), (.3, -5.8, 1.9), (0, 6, 4.4), 25)
wk = [walkto('lgo', -.3, 1.0, -.1, -3.6, 456, 498, seed=140, bag='back', face=True), walkto('lgo2', .75, 1.6, .7, -3.0, 456, 498, seed=141, bag='strap', face=True)]
for nm, x, c in (('lsu1', .28, RED), ('lsu2', 1.15, TEAL)):
    r, b = setgroup(nm, (0, 0, 0)); boxes_obj(nm + 'b', [(0, 0, .42, .38, .26, .62, 0), (0, 0, .9, .26, .04, .36, 1)], [c, DARK]); setclose(r, b); drv(r, 'location', 0, f'{x - (.45 if nm == "lsu1" else 0)}'); drv(r, 'location', 1, f'{1.45 if nm == "lsu1" else 2.05}-{4.6 / 42:.4f}*(frame-456)'); wk.append(r)
vis([o for o in bpy.data.objects if o.name.startswith(('lgo', 'lsu')) and o.type == 'MESH'], 456, 499)
shot('S9', 456, 498, (1.0, -8.0, 1.7), (0, 4, 4.4), (.8, -7.6, 1.7), (0, 4, 4.4), 26)
setclose(L_, b0)
# =============== ROOM ===============
M_, b0 = begin('ROOM', (7200, 0, 0)); RF = ground_mat('rfl', hx('b98f66'), slab=(2.4, .3), mortar=.86); prim('plane', 'rf', (0, 0, 0), (3.4, 4, 1), RF, coll=GROUND)
boxes_obj('rw', [(0, 4, 1.6, 6.8, .2, 3.2, 0), (-3.4, 0, 1.6, .2, 8, 3.2, 1), (3.4, 0, 1.6, .2, 8, 3.2, 1), (0, 0, 3.25, 6.8, 8, .1, 2), (0, 3.86, .1, 6.8, .06, .2, 2)], [toon('rwl', hx('a9c4b4')), toon('rwl2', hx('d8dfd0')), WHITE])
boxes_obj('rwd', [(0, 3.85, 1.95, 2.0, .1, 1.7, 0), (0, 3.78, 1.95, 1.84, .06, 1.54, 1), (0, 3.74, 1.95, .07, .06, 1.54, 0)] + [(-.75 + i * .38, 3.72, 1.45 + .12 * (i % 3), .3, .03, .5 + .24 * (i % 3), 2 + i % 2) for i in range(5)], [WHITE, toon('rsky', hx('a9cbe8')), TC[0], TC[2]])
for s in (-1, 1):
    boxes_obj(f'rcu{s}', [(s * 1.25 + q * .12 * s, 3.66, 1.75, .11, .1, 2.3, q % 2) for q in range(4)], [toon('cu1', hx('d9764a')), toon('cu2', hx('c9653c'))])
    x = s * 1.55; boxes_obj(f'rbd{s}', [(x, 1.7, .25, 1.35, 2.9, .3, 0), (x, 1.7, .5, 1.3, 2.8, .26, 1), (x, 1.1, .66, 1.36, 1.7, .1, 2), (x, .45, .72, 1.38, .5, .05, 3), (x, 3.3, .75, 1.45, .14, 1.3, 0)], [WOOD, WHITE, BOARDW, TEAL]); prim('sph', f'rpl{s}', (x, 2.75, .74), (.46, .26, .12), WHITE, seg=12)
    prim('box', f'rpi{s}', (s * 1.9, 3.84, 2.45), (.3, .04, .22), WOODD); prim('box', f'rpj{s}', (s * 1.9, 3.78, 2.45), (.25, .02, .17), MOS[2 if s < 0 else 5])
boxes_obj('rns', [(0, 3.2, .3, .7, .6, .6, 0)], [WOOD]); prim('cyl', 'rlb', (0, 3.2, .75), (.05, .05, .15), GOLD, seg=8); prim('frustum', 'rls', (0, 3.2, 1.02), (.2, .2, .15), LITC, seg=12)
walkto('rp0', -.25, -2.8, 0, -.3, 330, 372, seed=151, bag='back'); still('rp1', -1.5, .1, math.pi * .92, seed=152, sit=True, seat=.7, bag='', face=True); 
boxes_obj('rsu', [(1.0, -.35, .36, .42, .28, .64, 0), (1.0, -.23, .8, .28, .04, .3, 1)], [RED, DARK]); prim('box', 'rkc', (2.3, -.4, .9), (.55, .5, .04), WOOD); prim('cyl', 'rke', (2.2, -.4, 1.05), (.12, .12, .12), STEELW, seg=10)
shot('S7', 335, 369, (.6, -4.6, 2.0), (0, 2, 1.25), (.4, -4.0, 1.95), (0, 2, 1.2), 23)
shot('S7b', 370, 397, (2.2, -2.6, 2.1), (-.7, 2.4, .95), (1.9, -2.4, 2.05), (-.7, 2.4, .95), 25)
setclose(M_, b0)
# =============== DIM SUM: Tao Tao Ju ===============
T_, b0 = begin('TEA', (8100, 0, 0)); prim('plane', 'tf', (0, 3, 0), (8, 9, 1), ground_mat('teaf', hx('8a5a44'), slab=(1.2, 1.2), mortar=.86), coll=GROUND)
boxes_obj('tw', [(0, 7, 2.6, 16, .2, 5.2, 0), (0, 6.85, .7, 16, .12, 1.4, 1), (0, 2, 5.2, 16, 12, .2, 1)], [toon('twl', hx('e8d2a4')), WOODD])
for i in range(5): qwin(f'tq{i}', -5.2 + i * 2.6, 6.82, 2.6, 1.7, 2.2, 3, 4)
prim('box', 'tsn', (0, 6.7, 4.35), (2.3, .1, .5), toon('nsnb', hx('5e2a22'))); text('tst', '陶陶居', (0, 6.56, 4.35), .8, YEL)['same_idx'] = 'tsn'
for q in (-1, 1): lantern(f'tl{q}', q * 3.1, 4.6, 4.1, .4); lantern(f'tm{q}', q * 1.5, 5.6, 4.35, .3)
prim('cyl', 'ttb', (0, 0, .74), (1.5, 1.5, .04), WHITE, seg=36); prim('cyl', 'ttc', (0, 0, .5), (1.44, 1.44, .24), toon('tcl', hx('e8dcc4')), seg=36); prim('cyl', 'tls', (0, 0, .82), (.85, .85, .025), toon('lazy', hx('b9814e')), seg=32)
SMC = toon('smc', hx('f0c86a')); HGC = toon('hgc', hx('f6e4dc'), mottle=.03); PKC = toon('pkc', hx('e58f6a'))
def basket(nm, x, y, z, kind, r=.33):
    prim('cyl', nm, (x, y, z + .07), (r, r, .07), WOOD, seg=20); prim('cyl', nm + 'i', (x, y, z + .142), (r * .88, r * .88, .008), CREAM, seg=20, coll=NOINK)
    for k in range(4):
        a = k * math.pi / 2 + .5; xx, yy = x + .16 * math.cos(a), y + .16 * math.sin(a)
        if kind == 'sm': prim('cyl', f'{nm}s{k}', (xx, yy, z + .2), (.085, .085, .06), SMC, seg=10); prim('sph', f'{nm}t{k}', (xx, yy, z + .265), (.03, .03, .02), ORG, coll=NOINK)
        elif kind == 'hg': prim('sph', f'{nm}s{k}', (xx, yy, z + .19), (.115, .08, .07), HGC, rot=(0, 0, a), seg=10); prim('sph', f'{nm}t{k}', (xx, yy, z + .235), (.06, .035, .03), PKC, coll=NOINK, rot=(0, 0, a))
        else: prim('sph', f'{nm}s{k}', (xx, yy, z + .2), (.11, .11, .09), WHITE, seg=10); prim('sph', f'{nm}t{k}', (xx, yy, z + .28), (.045, .045, .02), REDT, coll=NOINK)
basket('b1', -.4, -.38, .845, 'hg'); basket('b2', .4, -.4, .845, 'sm'); basket('b3', 0, .3, .845, 'bao'); basket('b4', -.62, .32, .845, 'sm', .24); steam('ts', 0, -.1, 1.1, 7, .1, 1.0)
prim('sph', 'tpt', (1.12, .15, .92), (.18, .18, .15), toon('pot', hx('e9ecee')), seg=14); rod('tps', (1.0, .1, .92), (.84, .02, 1.02), .03, toon('pot', hx('e9ecee')), seg=6); prim('sph', 'tpk', (1.12, .15, 1.09), (.03,) * 3, RED)
for i in range(6): a = i * math.pi / 3 + .3; prim('cyl', f'tcu{i}', (1.18 * math.cos(a) * (1.02), 1.18 * math.sin(a), .81), (.07, .07, .05), WHITE, seg=10)
for i, (x, y, rz) in enumerate(((-1.75, .75, -1.9 - .2), (-.75, 1.75, math.pi + .3), (.75, 1.75, math.pi - .3), (1.8, .8, 1.9 + .2))):
    p = still(f'tp{i}', x, y, rz, seed=160 + i, sit=True, bag='', face=True); prim('cyl', f'tst{i}', (x, y, .22), (.25, .25, .22), WOODD, seg=12)
    drv(bpy.data.objects[f'tp{i}_hd'], 'rotation_euler', 0, f'.12+.1*sin(frame*0.13+{i * 1.7})')
for i, (x, y) in enumerate(((-4.6, 3.4), (4.6, 3.4))):
    prim('cyl', f't2{i}', (x, y, .72), (1.1, 1.1, .05), WHITE, seg=24); prim('cyl', f't2c{i}', (x, y, .45), (1.0, 1.0, .25), toon('tcl', hx('e8dcc4')), seg=24); basket(f't2b{i}', x, y, .78, 'sm')
    for q in range(3): still(f't2p{i}{q}', x + 1.35 * math.cos(q * 1.6 + .4), y + 1.35 * math.sin(q * 1.6 + .4), q * 1.6 + .4 + math.pi / 2, seed=170 + i * 3 + q, sit=True, bag='')
x_walker(180, 3.6, -3, 1, .9, -5, 5)
shot('S8', 398, 428, (.35, -3.3, 2.65), (0, .9, 1.25), (.2, -2.8, 2.5), (0, .9, 1.25), 24)
setclose(T_, b0)
# =============== SHAMIAN ===============
A_, b0 = begin('SHAM', (9000, 0, 0)); prim('plane', 'af', (0, 0, 0), (50, 30, 1), PAVE, coll=GROUND)
CY = toon('coly', hx('eccb82'), mottle=.08); CW = WHITE
def colonial(nm, x, y, w, col, nb, H=11.4):
    boxes_obj(nm, [(x, y + 3, H / 2, w, 6, H, 0), (x, y - .8, H + .3, w + .8, 9, .6, 1), (x, y - 1.2, H + 1.1, w, .5, 1.1, 1), (x, y - .9, 3.9, w + .3, 2.4, .35, 1), (x, y - .9, 7.6, w + .3, 2.4, .35, 1), (x, y - 1.2, H + 2.0, w * .28, .5, 1.2, 0)] + [(x - w / 2 + w * i / nb, y - 1.8, H / 2, .55, .55, H, 1) for i in range(nb + 1)], [col, CW])
    bx = []
    for i in range(nb):
        cx = x - w / 2 + w * (i + .5) / nb
        for f in range(3): bx.append((cx, y - .05, 1.8 + f * 3.75, w / nb * .5, .12, 2.5, 0)); bx.append((cx, y - .12, 1.8 + f * 3.75, w / nb * .4, .1, 2.3, 1))
        for f in range(3):
            for s in (-1, 1): prim('box', f'{nm}a{i}{f}{s}', (cx + s * (w / nb * .33), y - 1.8, 3.35 + f * 3.75), (w / nb * .2, .16, .13), CW, rot=(0, s * .75, 0))
        for f in (1, 2): boxes_obj(f'{nm}r{i}{f}', [(cx, y - 1.85, .85 + f * 3.75, w / nb - .5, .1, .1, 0)] + [(cx - w / nb * .4 + q * w / nb * .16, y - 1.85, .5 + f * 3.75, .09, .09, .7, 0) for q in range(6)], [CW])
    boxes_obj(nm + 'w', bx, [GREEN, GL4])
colonial('ac1', -5, 6, 18, CY, 5); colonial('ac2', 17, 7, 17, toon('colr', hx('cf8f74'), mottle=.08), 5, 11.4)
for i, (x, y) in enumerate(((-9.5, -3), (7.4, -1.5), (15, -4))):
    prim('cyl', f'abt{i}', (x, y, 2.6), (.55, .55, 2.6), toon('trunkd', hx('7a5a44')), seg=10)
    for q in range(7): a = q * .9; rod(f'abr{i}{q}', (x + 1.3 * math.cos(a), y + .9 * math.sin(a), 5.2), (x + .75 * math.cos(a), y + .55 * math.sin(a), 0), .07, toon('trunkd', hx('7a5a44')), seg=5)
    for q, (dx, dy, dz, r_) in enumerate(((0, 0, 7, 3.0), (2.4, .4, 6.4, 2.1), (-2.5, 0, 6.5, 2.2), (.8, -1, 8.3, 2.0))): prim('sph', f'abl{i}{q}', (x + dx, y + dy, dz), (r_, r_ * .8, r_ * .7), toon('leaf%d' % (q % 2), hx(('5f9160', '4f8154')[q % 2])), seg=14)
boxes_obj('abn', [(-3.2, -3.2, .5, 2.4, .5, .1, 0), (-3.2, -2.95, .9, 2.4, .08, .5, 0), (-4.2, -3.2, .25, .1, .4, .5, 1), (-2.2, -3.2, .25, .1, .4, .5, 1)], [WOOD, DARK]); boxes_obj('afl', [(2, -1.8, .3, 6, 1.4, .6, 0)], [CONC])
for i in range(16): prim('sph', f'afb{i}', (-.6 + i * .35, -1.8 + .3 * (i % 2), .72), (.2, .2, .18), [RED, YEL, WHITE, ORG][i % 4], seg=8)
prim('box', 'asn', (3.5, -6.2, 2.3), (.95, .06, .42), toon('asnb', hx('2f6b52'))); rod('asp', (3.5, -6.15, 0), (3.5, -6.15, 2), .05, DARK); text('ast', '沙面', (3.5, -6.3, 2.43), .42, BOARDW)['same_idx'] = 'asn'; text('ast2', 'Shamian Island', (3.5, -6.3, 2.05), .22, BOARDW)['same_idx'] = 'asn'
for i in range(7): x_walker(190 + i, -5 - (i % 3) * 1.4, -9 + i * 3, (1, -1)[i % 2], .95, -12, 12, kid=(i == 2))
shot('S8b', 429, 455, (2.2, -16, 2.1), (.4, 4, 5.8), (1.4, -14.6, 2.1), (.4, 4, 5.9), 24)
setclose(A_, b0)
for o in LITOBS: vis([o], F['S10'] if True else 0)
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
sc.frame_end = 609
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

sc.frame_end = 609
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

