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
# =============== Shek O sets ===============
SAND = toon('sand', hx('ecd9ae'), mottle=.06); SANDW = toon('sandw', hx('cdb585'), mottle=.05); SEAT = toon('seat', hx('4fa3b8'), mottle=.10); SEAD = toon('sead', hx('3a7fa6'), mottle=.08); FOAM = wash('foam', hx('ffffff'), .9)
ROCK = toon('rock', hx('c9a98a'), mottle=.12); ROCKD = toon('rockd', hx('a5836a'), mottle=.12); BENCH = toon('bench', hx('b9b2a4'), mottle=.05); COAL = toon('coal', hx('3a3438')); EMB = glow('emb', P['ember'], 1.1); WING = toon('wing', hx('b8702e'), mottle=.1); WINGD = toon('wingd', hx('8a4a22'), mottle=.1)
HGR = toon('hgr', hx('6f9a68'), mottle=.08); HGR2 = toon('hgr2', hx('8fae88'), mottle=.05); FORKM = toon('forkm', hx('8d949a')); GRASS = toon('grass', hx('9dbb7a'), mottle=.08); WOODT = toon('woodt', hx('c79a6a'), mottle=.06); FLAG = toon('flag', hx('d23a30'))
def wing(nm, x, y, z, r=.075, a=0):
    prim('sph', nm + 'w1', (x, y, z), (r * 1.5, r * .8, r * .7), WING, seg=10, rot=(0, .2, a)); prim('sph', nm + 'w2', (x + r * 1.5 * math.cos(a + .9), y + r * 1.5 * math.sin(a + .9), z), (r * 1.2, r * .55, r * .55), WINGD, seg=10, rot=(0, 0, a + .9))
def pit(nm, x, y, n=5, seed=1, lit=True, wings=True, a0=.3, span=2 * math.pi, benches=True):
    prim('cyl', nm + 'r', (x, y, .3), (.62, .62, .3), BENCH, seg=8); prim('cyl', nm + 'c', (x, y, .605), (.5, .5, .02), COAL, seg=14)
    rr = random.Random(seed)
    for i in range(16):
        a, r_ = rr.uniform(0, 6.28), .44 * math.sqrt(rr.random()); prim('ico', f'{nm}k{i}', (x + r_ * math.cos(a), y + r_ * math.sin(a), .64), (.075,) * 3, EMB if lit and i % 2 else COAL)
    for i in range(7): prim('box', f'{nm}g{i}', (x - .45 + i * .15, y, .73), (.008, .48, .008), FORKM); 
    for i in range(3): prim('box', f'{nm}h{i}', (x, y - .3 + i * .3, .735), (.48, .008, .008), FORKM)
    if benches:
        for q in range(6): a = q * math.pi / 3 + .3; boxes_obj(f'{nm}b{q}', [(x + 1.42 * math.cos(a), y + 1.42 * math.sin(a), .42, 1.0, .36, .1, 0, a + math.pi / 2), (x + 1.42 * math.cos(a), y + 1.42 * math.sin(a), .19, .5, .24, .38, 0, a + math.pi / 2)], [BENCH])
    for q in range(n):
        a = a0 + q * span / n; nn = f'{nm}p{q}'; still(nn, x + 1.38 * math.cos(a), y + 1.38 * math.sin(a), a + math.pi / 2, seed=seed * 20 + q, sit=True, bag='', face=True)
        if wings:
            reach(nn, 1, .95, .35, -.15); h_ = (x + .80 * math.cos(a + .1), y + .80 * math.sin(a + .1), .92); e_ = (x + .2 * math.cos(a), y + .2 * math.sin(a), .80); rod(nn + 'f', h_, e_, .012, FORKM); rod(nn + 'fh', (x + .98 * math.cos(a + .12), y + .98 * math.sin(a + .12), .95), h_, .02, RED if q % 2 else NAVY); wing(nn, *e_, a=a)
    if lit: steam(nm + 's', x, y, .85, n=5, r=.12, h=1.5)
def house27(nm, x, y, z, w, h, c, rz=0):
    boxes_obj(nm, [(0, 0, h / 2, w, w * .8, h, 0), (0, 0, h + .12, w * 1.08, w * .88, .24, 1)] + [((i - .5) * w * .5, -w * .4 - .03, h * .3 + j * h * .42, w * .22, .08, h * .2, 2) for i in range(2) for j in range(2)], [toon('hs' + c, hx(c), mottle=.06), WHITE, GLASS], loc=(x, y, z)).rotation_euler[2] = rz
def seaset(ox, oy=0):
    prim('plane', 'sd', (0, 0, 0), (75, 19, 1), SAND, coll=GROUND); prim('plane', 'sw', (0, 20.5, .012), (75, 2.2, 1), SANDW, coll=GROUND); prim('plane', 'gb', (0, -30, .01), (75, 22, 1), GRASS, coll=GROUND); prim('plane', 'pth', (0, -7.0, .02), (75, 1.6, 1), PAVE, coll=GROUND)
    prim('plane', 'se1', (0, 40, .02), (200, 18.5, 1), SEAT, coll=GROUND); prim('plane', 'se2', (0, 258, .02), (520, 200, 1), SEAD, coll=GROUND)
    for i in range(5):
        for k in range(7):
            o = prim('box', f'fm{i}{k}', (-42 + k * 14 + i * 3, 21.6 + i * 3.1, .06), (6.2 - i * .4, .42 + (i == 0) * .2, .035), FOAM, coll=NOINK); drv(o, 'location', 1, f'{21.6 + i * 3.1:.1f}-1.1*sin(frame*0.09+{i * .9 + k * .35:.2f})')
    # headland on the left: granite, green cap, pastel village houses
    for i, (x, y, sx, sy, h) in enumerate(((-40, 62, 26, 17, 13), (-62, 50, 26, 20, 16), (-20, 76, 13, 9, 6.5))): hill(f'hl{i}', x, y, sx, sy, h, HGR, z=0); hill(f'hr{i}', x + 2, y - 3, sx * 1.04, sy * 1.02, h * .42, ROCK, z=0)
    rr = random.Random(5)
    for i in range(26): x = -46 + i * 1.6; prim('ico', f'rk{i}', (x + rr.uniform(-1, 1), 45 + (i * .8) + rr.uniform(-2, 1), .6), (rr.uniform(1.2, 2.8), rr.uniform(1, 2), rr.uniform(.8, 2.2)), (ROCK, ROCKD)[i % 2], rot=(rr.random(), rr.random(), rr.random() * 3))
    for i, (x, y, z, w, h, c) in enumerate(((-50, 40, 8, 6, 6, 'f0d9a8'), (-42, 46, 9.5, 5.5, 5, 'e9a9a0'), (-34, 50, 10.5, 5, 5.5, 'f4efe2'), (-27, 57, 9, 5, 4.5, 'a9cbd8'), (-57, 36, 9, 6, 7, 'b9d3a8'), (-46, 52, 12, 6, 5, 'f2c98a'))): house27(f'vh{i}', x, y, z, w, h, c, .25)
    # islets off the point
    for i, (x, y, s) in enumerate(((22, 170, 15), (44, 178, 10), (4, 185, 8))): hill(f'il{i}', x, y, s, s * .6, s * .52, ROCKD, z=0); hill(f'ig{i}', x, y, s * .8, s * .5, s * .6, HGR2, z=0)
    hill('fr', 95, 100, 40, 30, 22, HGR2, z=0)
def shore(seed=1, n=6):
    for i in range(n): x_walker(seed * 50 + i, 14 + (i % 3) * 1.7, -12 + i * 4.4, (1, -1)[i % 2], .9, -15, 15, kid=(i % 4 == 2))
def beachsign(x, y, z=2.6):
    rod('bsp1', (x - 1.5, y, 0), (x - 1.5, y, z), .06, DARK); rod('bsp2', (x + 1.5, y, 0), (x + 1.5, y, z), .06, DARK); sign('bsn', 'Shek O Beach', '石澳泳灘', (x, y - .1, z), 3.9, 1.5, col=toon('lcsd', hx('2f6b8a')))
def tower27(x, y):
    for sx in (-1, 1):
        for sy in (-1, 1): rod(f'lt{sx}{sy}', (x + sx * 1.0, y + sy * 1.0, 0), (x + sx * .7, y + sy * .7, 3.0), .08, WHITE)
    boxes_obj('ltb', [(x, y, 3.05, 2.0, 2.0, .15, 0), (x, y + .8, 3.6, 1.9, .08, .9, 1), (x, y - .85, 3.75, 1.9, .06, .08, 0), (x - .9, y, 3.75, .06, 1.8, .08, 0), (x + .9, y, 3.75, .06, 1.8, .08, 0), (x, y, 5.45, 2.4, 2.4, .14, 1)] + [(x + a * .95, y + b * .95, 4.3, .08, .08, 2.3, 0) for a in (-1, 1) for b in (-1, 1)] + [(x, y + .3, 3.5, .7, .6, .1, 0)], [WHITE, YEL])
    for i in range(7): rod(f'lld{i}', (x - .3, y - 1.05 + i * .02, .3 + i * .4), (x + .3, y - 1.05 + i * .02, .3 + i * .4), .035, WHITE)
def ddbus(nm, dest, no='9'):
    root = empty(nm); L, W, H = 11.2, 2.5, 4.3; YB = toon('ybus', hx('f3c22e'), mottle=.03); RB = toon('rbus', hx('d8432f'))
    def pp(k, n_, l, s, m, **kw): return prim(k, nm + n_, l, s, m, parent=root, **kw)
    pp('box', 'bd', (0, 0, .4 + H / 2 - .1), (L / 2, W / 2, H / 2 - .1), YB); pp('box', 'rf', (0, 0, 4.52), (L / 2 - .2, W / 2 - .1, .07), WHITE)
    for sd in (-1, 1):
        for z, h in ((1.95, .5), (3.55, .45)): pp('box', f'wn{sd}{z}', (-.1, sd * (W / 2 + .01), z), (L / 2 - .5, .012, h), GLASS)['same_idx'] = nm + 'bd'
        for i in range(6):
            for z, h in ((1.95, .5), (3.55, .45)): pp('box', f'mu{sd}{i}{z}', (-4.4 + i * 1.75, sd * (W / 2 + .02), z), (.045, .015, h), YB)
        pp('box', f'st{sd}', (0, sd * (W / 2 + .012), 2.72), (L / 2, .012, .13), RB)
        for x in (-3.4, 3.6): pp('cyl', f'wh{sd}{x}', (x, sd * 1.13, .5), (.5, .5, .16), DARK, rot=(math.pi / 2, 0, 0), seg=16); pp('cyl', f'hb{sd}{x}', (x, sd * 1.3, .5), (.22, .22, .02), STEELW, rot=(math.pi / 2, 0, 0), seg=10)
    F_ = L / 2
    pp('box', 'ws', (F_ + .01, 0, 1.85), (.012, W / 2 - .12, .72), GLASS); pp('box', 'wu', (F_ + .01, 0, 3.62), (.012, W / 2 - .12, .5), GLASS); pp('box', 'ds', (F_ + .02, 0, 2.86), (.012, 1.12, .27), INKT)
    for t_, y_, s_ in ((no, -.86, .42), (dest, .22, .30)): o = text(nm + 't' + t_[:2], t_, (F_ + .05, y_, 2.86), s_, YEL, rot=(math.radians(90), 0, math.pi / 2)); o.parent = root; o['same_idx'] = nm + 'ds'
    for sd in (-1, 1): pp('box', f'lm{sd}', (F_ + .02, sd * .9, .85), (.015, .2, .12), WHITE)
    pp('box', 'bp', (F_ + .02, 0, .52), (.05, 1.2, .14), DARK); pp('box', 'dr', (4.5, -W / 2 - .02, 1.5), (.55, .02, 1.05), DARK); pp('box', 'drl', (4.5, -W / 2 - .04, 1.6), (.42, .02, .85), GLASS)
    return root

def tableset(ox):
    """shared round table in a village cafe by the beach"""
    prim('plane', 'cg', (0, 0, 0), (14, 12, 1), FLOOR, coll=GROUND); TI = toon('tilew', hx('dfeae2'), mottle=.05); TG = toon('tileg', hx('6fa58e'), mottle=.05)
    boxes_obj('cw', [(0, 5, 6, 14, .2, 12, 0), (0, 4.86, .7, 14, .08, 1.4, 1), (-6, 1, 6, .2, 9, 12, 0), (6, 1, 6, .2, 9, 12, 0)], [TI, TG])
    for i, (zh, c) in enumerate((('奶茶', 'c8443a'), ('西多士', 'e8b64a'), ('公仔麵', '2f5d8a'))): prim('box', f'cm{i}', (-2.1 + i * 2.1, 4.8, 2.75), (.8, .05, .42), toon('cmb' + c, hx(c))); text(f'cmt{i}', zh, (-2.1 + i * 2.1, 4.72, 2.75), .46, INKT if i == 1 else BOARDW)['same_idx'] = f'cm{i}'
    for k, (x, y) in enumerate(((0, 0), (-3.6, 2.4), (3.7, 2.2))):
        prim('cyl', f'ct{k}', (x, y, .74), (.78, .78, .04), CREAM, seg=22); prim('cyl', f'cl{k}', (x, y, .36), (.09, .09, .36), DARK, seg=8)
        for q in range(4): a = q * math.pi / 2 + .35; prim('cyl', f'cs{k}{q}', (x + 1.18 * math.cos(a), y + 1.18 * math.sin(a), .44), (.2, .2, .035), RED, seg=14); prim('cyl', f'csl{k}{q}', (x + 1.18 * math.cos(a), y + 1.18 * math.sin(a), .21), (.05, .05, .21), DARK, seg=8)
        for q in range(3): a = q * math.pi / 2 + .35 + math.pi / 2; px, py = x + .48 * math.cos(a), y + .48 * math.sin(a); prim('cyl', f'cb{k}{q}', (px, py, .82), (.13, .13, .05), WHITE, seg=14); prim('cyl', f'cu{k}{q}', (px + .2, py - .12, .84), (.05, .05, .08), ORGC, seg=10)
        for q in range(1, 4):
            if k == 0 and q == 3: continue
            a = q * math.pi / 2 + .35; still(f'cp{k}{q}', x + 1.18 * math.cos(a), y + 1.18 * math.sin(a), a + math.pi / 2, seed=230 + k * 5 + q, sit=True, bag='', face=True)
        steam(f'cst{k}', x, y + .3, .9, n=4, r=.06, h=.7)
ORGC = toon('teac', hx('c98a5a'))
# =============== Peak sets (28 Dec) ===============
PTG = toon('ptg', hx('2f6a4c'), mottle=.03); PTGD = toon('ptgd', hx('234f3a')); SNOW = toon('snow', hx('fbfaf5'), mottle=.03); CHAL = toon('chal', hx('b98455'), mottle=.10); CHALD = toon('chald', hx('8a5b38'), mottle=.08)
TWR = toon('twr', hx('e6e8e6'), mottle=.03); TWRD = toon('twrd', hx('b9c6cc'), mottle=.03); LEAFD = toon('leafd', hx('3f7a4e'), mottle=.1); LEAFL = toon('leafl', hx('6fa066'), mottle=.1); SEAP = toon('seap', hx('6fa9c0'), mottle=.08)
BRASS = toon('brass', hx('d9a93a'), mottle=.05); BRASSD = toon('brassd', hx('a87a22')); VARN = toon('varn', hx('a8683a'), mottle=.10); VARND = toon('varnd', hx('6e4025'), mottle=.08); KHAKI = toon('khaki', hx('d8c79a')); ROPE = toon('rope', hx('b8322a'))
REDM = toon('redm', hx('c23a34')); TILEG = toon('tilegr', hx('3f8a66'), mottle=.06); GLOWY = glow('glowy', hx('ffdc8c'), 1.0)
def grp(nm, loc, rz, fn):
    s0 = set(bpy.data.objects[:]); r = empty(nm); fn()
    for o in [o for o in bpy.data.objects if o not in s0 and o is not r and o.parent is None]: o.parent = r
    r.location = loc; r.rotation_euler = (0, 0, rz); return r
def peaktower(nm, x, y, s=1.0):
    """the bowl-shaped Peak Tower: upturned crescent on a glazed block"""
    def f():
        n = 28; vs, fs, mi = [], [], []
        for yy in (-6.5, 6.5):
            for i in range(n + 1):
                a = math.pi + math.pi * i / n; vs.append((19.5 * math.cos(a), yy, 25.0 + 10.5 * math.sin(a)))
            for i in range(n + 1): u = -1 + 2 * i / n; vs.append((19.5 * u, yy, 25.0 - 3.2 * (1 - u * u)))
        m = n + 1
        for i in range(n):
            fs += [(i, i + 1, m + i + 1, m + i), (2 * m + i, 3 * m + i, 3 * m + i + 1, 2 * m + i + 1), (i, 2 * m + i, 2 * m + i + 1, i + 1), (m + i, m + i + 1, 3 * m + i + 1, 3 * m + i)]; mi += [0, 0, 1, 1]
        mesh(nm + 'bowl', vs, fs, [TWR, TWRD], mi)
        boxes_obj(nm + 'bd', [(0, 1, 7.6, 17, 11, 15.2, 0), (-9.6, 0, 8, 1.6, 9, 16, 1), (9.6, 0, 8, 1.6, 9, 16, 1), (0, -4.7, 4.6, 20, 1.2, .5, 1), (0, -4.7, 9.6, 20, 1.2, .5, 1)] + [(-7.2 + i * 2.4, -4.62, 2.4 + j * 4.9, 1.9, .1, 3.4, 2) for i in range(7) for j in range(3)] + [(-10 + i * 2, -6.55, 20.2, 1.5, .06, 1.5, 2) for i in range(11)], [TWR, TWRD, GLASS])
        boxes_obj(nm + 'rl', [(0, -6.3, 23.4, 30, .1, .12, 0)] + [(-14 + i * 2, -6.3, 22.7, .1, .1, 1.5, 0) for i in range(15)], [STEELW])
    r = grp(nm, (x, y, 0), 0, f); r.scale = (s, s, s); return r
def hut(nm, x, y, rz, zh, en, col, gc=('e3a83a', 'c8443a'), seed=1):
    def f():
        boxes_obj(nm + 'b', [(0, .9, 1.3, 3.0, .1, 2.6, 0), (-1.5, 0, 1.3, .1, 1.9, 2.6, 0), (1.5, 0, 1.3, .1, 1.9, 2.6, 0), (0, -.9, .5, 3.0, .12, 1.0, 0), (0, -1.0, 1.04, 3.2, .5, .08, 1), (-1.45, -.95, 1.6, .12, .12, 2.2, 1), (1.45, -.95, 1.6, .12, .12, 2.2, 1)] + [(-1.3 + i * .37, -.975, .5, .02, .02, .95, 1) for i in range(8)], [CHAL, CHALD])
        for sd in (-1, 1): prim('box', f'{nm}r{sd}', (sd * .93, -.1, 3.12), (1.15, 1.35, .06), CHALD, rot=(0, sd * .62, 0)); prim('box', f'{nm}sn{sd}', (sd * .95, -.1, 3.23), (1.1, 1.38, .07), SNOW, rot=(0, sd * .62, 0))
        mesh(nm + 'gb', [(-1.6, -.98, 2.5), (1.6, -.98, 2.5), (0, -.98, 3.62)], [(0, 1, 2)], [CHAL])
        sign(nm + 'sg', en, zh, (0, -1.12, 2.52), 2.6, .74, col=col)
        rr = random.Random(seed)
        for i in range(12): prim('sph' if i % 3 else 'box', f'{nm}g{i}', (-1.25 + i * .225, -1.02 + (i % 2) * .12, 1.17), (.085, .085, .09), toon('hg' + gc[i % 2], hx(gc[i % 2])), seg=8)
        for i in range(9): prim('sph', f'{nm}l{i}', (-1.6 + i * .4, -1.36, 2.98 - .12 * (i % 2)), (.07, .07, .08), (GLOWY, glow('gr', hx('ff7a5a')), glow('gg', hx('9be08a')))[i % 3], coll=NOINK, seg=6)
        still(nm + 'v', rr.uniform(-.5, .5), -.1, math.pi, seed=seed * 7 + 3, face=True, bag='', shadow=False)
    return grp(nm, (x, y, 0), rz, f)
def bigtree(nm, x, y):
    prim('cyl', nm + 't', (x, y, .5), (.35, .35, .5), CHALD, seg=10); BC = [RED, GOLD, SNOW, GOLD]
    for i, (z, r_, hh) in enumerate(((.9, 2.7, 2.6), (2.5, 2.15, 2.4), (4.0, 1.6, 2.2), (5.4, 1.05, 2.0))): prim('cone', f'{nm}c{i}', (x, y, z + hh / 2), (r_, r_, hh / 2), (LEAFD, GREEN)[i % 2], seg=18)
    for j in range(70):
        t = j / 70; a_ = j * 2.4; z = 1.1 + t * 5.6; r_ = 2.55 * (1 - t) + .2; prim('sph', f'{nm}b{j}', (x + r_ * math.cos(a_), y + r_ * math.sin(a_), z), (.13,) * 3, BC[j % 4] if j % 2 else GLOWY, seg=8)
    prim('ico', nm + 's', (x, y, 7.7), (.42, .42, .5), GLOWY)
def arch(nm, x, y):
    vs, fs = [], []
    for i in range(21):
        a = math.pi * i / 20
        for r_, yy in ((2.35, -.3), (2.95, -.3), (2.95, .3), (2.35, .3)): vs.append((x + r_ * math.cos(a), y + yy, 1.9 + r_ * .78 * math.sin(a)))
    for i in range(20):
        for j in range(4): fs.append((i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j))
    mesh(nm, vs, fs, [LEAFD]); boxes_obj(nm + 'p', [(x - 2.65, y, .95, .6, .6, 1.9, 0), (x + 2.65, y, .95, .6, .6, 1.9, 0)], [LEAFD])
    for i in range(30):
        a = -.45 + (math.pi + .9) * i / 29; r_ = 2.65; px = x + r_ * math.cos(a) if 0 < a < math.pi else x + (r_ if a <= 0 else -r_); pz = 1.9 + r_ * .78 * math.sin(a) if 0 < a < math.pi else 1.9 - (abs(a if a <= 0 else a - math.pi)) * 3.6
        prim('sph', f'{nm}b{i}', (px, y - .36, pz), (.12,) * 3, (RED, GLOWY, GOLD)[i % 3], seg=8)
def tramcar(nm):
    """green sixth-generation Peak Tram, long axis x, uphill = +x"""
    root = empty(nm); L = 13
    def pp(k, n_, l, s, m, **kw): return prim(k, nm + n_, l, s, m, parent=root, **kw)
    pp('box', 'b', (0, 0, 1.75), (L / 2, 1.3, 1.4), PTG); pp('box', 'rf', (0, 0, 3.2), (L / 2 - .3, 1.15, .1), SNOW); pp('box', 'sk', (0, 0, .3), (L / 2 - .5, 1.05, .2), DARK)
    for sd in (-1, 1):
        pp('box', f'w{sd}', (0, sd * 1.31, 2.25), (L / 2 - .35, .012, .62), GLASS)['same_idx'] = nm + 'b'; pp('box', f'g{sd}', (0, sd * 1.32, 1.25), (L / 2, .012, .05), BRASS)
        for i in range(7): pp('box', f'm{sd}{i}', (-5.4 + i * 1.8, sd * 1.33, 2.25), (.06, .012, .62), PTGD)
        t = text(f'{nm}t{sd}', 'THE PEAK TRAM 山頂纜車', (0, sd * 1.35, .82), .42, BRASS, rot=(math.radians(90), 0, 0 if sd < 0 else math.pi)); t.parent = root; t['same_idx'] = nm + 'b'
    for e in (-1, 1): pp('box', f'e{e}', (e * (L / 2 + .012), 0, 2.2), (.012, 1.05, .72), GLASS); pp('box', f'lp{e}', (e * (L / 2 + .02), .85, 1.0), (.012, .16, .1), YEL); pp('box', f'lq{e}', (e * (L / 2 + .02), -.85, 1.0), (.012, .16, .1), YEL)
    return root
def minibus(nm, no='1', dest='山頂'):
    root = empty(nm); L = 7.0; CR = toon('mbcr', hx('f2e9cf'), mottle=.03); GR = toon('mbgr', hx('2f9a5a'))
    def pp(k, n_, l, s, m, **kw): return prim(k, nm + n_, l, s, m, parent=root, **kw)
    pp('box', 'b', (0, 0, 1.4), (L / 2, 1.02, 1.02), CR); pp('box', 'rf', (0, 0, 2.52), (L / 2 - .05, 1.0, .14), GR); pp('box', 'st', (0, 0, .55), (L / 2 + .01, 1.03, .12), GR)
    for sd in (-1, 1):
        pp('box', f'w{sd}', (-.2, sd * 1.03, 1.85), (L / 2 - .55, .012, .42), GLASS)['same_idx'] = nm + 'b'
        for i in range(5): pp('box', f'm{sd}{i}', (-2.4 + i * 1.15, sd * 1.045, 1.85), (.05, .012, .42), CR)
        for x in (-2.2, 2.3): pp('cyl', f'wh{sd}{x}', (x, sd * .95, .4), (.4, .4, .14), DARK, rot=(math.pi / 2, 0, 0), seg=14); pp('cyl', f'hb{sd}{x}', (x, sd * 1.1, .4), (.18, .18, .02), STEELW, rot=(math.pi / 2, 0, 0), seg=10)
    F_ = L / 2; pp('box', 'ws', (F_ + .012, 0, 1.75), (.012, .9, .5), GLASS); pp('box', 'ds', (F_ + .05, 0, 2.52), (.05, .82, .24), INKT); pp('box', 'gl', (F_ + .02, 0, .95), (.012, .5, .14), DARK)
    for t_, y_, s_ in ((no, -.55, .42), (dest, .18, .34)): o = text(nm + 't' + t_[:2], t_, (F_ + .12, y_, 2.52), s_, YEL, rot=(math.radians(90), 0, math.pi / 2)); o.parent = root; o['same_idx'] = nm + 'ds'
    for sd in (-1, 1): pp('box', f'lm{sd}', (F_ + .02, sd * .78, .95), (.015, .16, .12), YEL)
    return root
def cityview(nm, y0=60, zb=-60, n=46, seed=4):
    """Central's towers below, the harbour and Kowloon beyond"""
    rr = random.Random(seed); prim('plane', nm + 'sea', (0, y0 + 260, zb + 2), (420, 170, 1), SEAP); bx = []; wn = []
    for i in range(n):
        x = -75 + i * 150 / n + rr.uniform(-2, 2); y = y0 + rr.uniform(0, 42); h = rr.uniform(26, 58) - (y - y0) * .2; w = rr.uniform(4, 7.5); bx.append((x, y, zb + h / 2, w, w, h, i % 5))
        for q in range(int(h // 5)): bx.append((x, y - w / 2 - .06, zb + 3 + q * 5, w * .82, .1, 2.0, 5))
    bx += [(16, y0 + 24, zb + 41, 9, 9, 82, 1), (16, y0 + 24, zb + 84, 6, 6, 6, 1), (-14, y0 + 8, zb + 33, 9, 9, 66, 3)]
    boxes_obj(nm + 'c', bx, TC + [GLASS]); k = []
    for i in range(60): x = -190 + i * 6.4; h = rr.uniform(8, 24); k.append((x, y0 + 230 + rr.uniform(0, 14), zb + 2 + h / 2, 5.2, 5, h, i % 5))
    k += [(-46, y0 + 226, zb + 32, 9, 9, 60, 1)]; boxes_obj(nm + 'k', k, TC)
    for i, (x, sx, h) in enumerate(((-150, 90, 34), (-30, 80, 42), (80, 90, 48), (190, 80, 36))): hill(f'{nm}h{i}', x, y0 + 330, sx, 40, h, (HILLF, HILL)[i % 2], z=zb)
    for i, (x, y) in enumerate(((-30, 150), (24, 176), (50, 140))):
        o = prim('box', f'{nm}f{i}', (x, y0 + y - 40, zb + 3), (3.6, 1.1, .8), (WHITE, GREEN)[i % 2], coll=NOINK); drv(o, 'location', 0, f'{x}+{(1, -1)[i % 2] * .12}*(frame%600)')
def seat2(nm, x, y, z, m=None, w=.98, plaque=False):
    m = m or VARN
    boxes_obj(nm, [(x, y, z + .45, w, .46, .06, 0), (x - w / 2 + .05, y, z + .22, .06, .4, .44, 1), (x + w / 2 - .05, y, z + .22, .06, .4, .44, 1)] + [(x, y + .25, z + .60 + i * .135, w, .05, .10, 0) for i in range(4)] + [(x - w / 2 + .04, y + .25, z + .75, .06, .07, .75, 1), (x + w / 2 - .04, y + .25, z + .75, .06, .07, .75, 1)], [m, VARND])
# 29 Dec: food models, shop counters, mall atrium
CHOC = toon('choc', hx('5b3524'), mottle=.05); CHOCL = toon('chocl', hx('7d4a30'), mottle=.05); CONEM = toon('conem', hx('43281c'), mottle=.05); PIG = toon('pig', hx('b0592a'), mottle=.12); PIGD = toon('pigd', hx('8a3f1e'), mottle=.12)
SOUPM = toon('soupm', hx('c08a45'), mottle=.12); SHRED = toon('shred', hx('ecdcb4')); LEAFS = toon('leafs', hx('5d9a4e')); RICEM = toon('ricem', hx('d9b98a'), mottle=.14); SAUS = toon('saus', hx('b03a34')); BLUER = toon('bluer', hx('3f6fa8')); CRISP = toon('crisp', hx('eec15c'))
MWALL = toon('mwall29', hx('e6dfd0'), mottle=.05); TILEW = toon('tilew29', hx('e8ede6'), mottle=.05); GODB = toon('godb', hx('4a2e22'), mottle=.04); GODC = toon('godc', hx('f1e2c6'), mottle=.03); CDCR = toon('cdcr', hx('c9403a'), mottle=.03); SSO = toon('sso', hx('d97a2b'), mottle=.03)
def at(nm, loc, s, fn, rz=0):
    b = set(bpy.data.objects[:]); r = empty(nm, loc); fn(); r.scale = (s,) * 3; r.rotation_euler = (0, 0, rz)
    for o in bpy.data.objects:
        if o not in b and o is not r and o.parent is None: o.parent = r
    return r
def pigeon(nm, loc, s=1.0, rz=0, plate=True):
    def f():
        if plate:
            prim('cyl', nm + 'pl', (0, 0, .012), (.34, .27, .012), WHITE, seg=26); prim('cyl', nm + 'pl2', (0, 0, .027), (.27, .205, .004), BLUER, seg=26); prim('cyl', nm + 'pl3', (0, 0, .031), (.255, .19, .004), WHITE, seg=26)
            for i in range(7): a = 2.2 + i * .33; prim('sph', f'{nm}lt{i}', (.24 * math.cos(a), .17 * math.sin(a), .05), (.055, .045, .02), LEAFS, seg=8)
        prim('sph', nm + 'bd', (0, 0, .125), (.175, .115, .1), PIG, seg=18); prim('sph', nm + 'br', (.06, -.01, .165), (.11, .085, .075), PIG, seg=16)
        for q in (-1, 1):
            prim('sph', f'{nm}th{q}', (-.10, q * .09, .115), (.085, .05, .06), PIGD, seg=12); rod(f'{nm}lg{q}', (-.15, q * .1, .12), (-.27, q * .085, .16), .014, PIGD, seg=7); prim('sph', f'{nm}ft{q}', (-.28, q * .083, .163), (.024, .022, .02), PIG, seg=8)
            prim('sph', f'{nm}wg{q}', (.03, q * .115, .13), (.1, .028, .045), PIGD, seg=12, rot=(0, .25, q * .2))
        rod(nm + 'nk', (.15, 0, .16), (.25, .02, .23), .026, PIG, seg=8); prim('sph', nm + 'hd', (.27, .025, .245), (.045, .034, .034), PIGD, seg=10); prim('cone', nm + 'bk', (.325, .03, .238), (.012, .012, .025), CRISP, rot=(0, 1.57, 0), seg=6)
    return at(nm, loc, s, f, rz)
def bowl(nm, loc, s=1.0, kind='soup', rz=0):
    def f():
        prim('frustum', nm + 'bw', (0, 0, .07), (.19, .19, .07), WHITE, rot=(math.pi, 0, 0), seg=24); prim('cyl', nm + 'rm', (0, 0, .137), (.195, .195, .007), BLUER, seg=24); prim('cyl', nm + 'ct', (0, 0, .141), (.175, .175, .008), SOUPM if kind == 'soup' else RICEM, seg=24)
        rr = random.Random(nm)
        if kind == 'soup':
            for i in range(16): a = rr.uniform(0, 6.3); r = rr.uniform(0, .13); b = rr.uniform(0, 3.1); x, y = r * math.cos(a), r * math.sin(a); rod(f'{nm}s{i}', (x - .035 * math.cos(b), y - .035 * math.sin(b), .152), (x + .035 * math.cos(b), y + .035 * math.sin(b), .156), .006, (SHRED, SHRED, LEAFS)[i % 3], seg=5)
            for i in range(5): prim('box', f'{nm}c{i}', (.07 * math.cos(i * 1.3), .07 * math.sin(i * 1.3), .168), (.03, .02, .006), CRISP, rot=(.3 * (i % 2), .3, i))
        else:
            prim('sph', nm + 'dm', (0, 0, .14), (.165, .165, .07), RICEM, seg=16)
            for i in range(9): a = i * .7; r = .04 + .075 * (i % 2); prim('cyl', f'{nm}s{i}', (r * math.cos(a), r * math.sin(a), .212 - .25 * r), (.032, .024, .008), (SAUS, SAUS, PIGD)[i % 3], rot=(.3 * math.sin(a), .3, a), seg=12)
            for i in range(6): prim('box', f'{nm}g{i}', (.1 * math.cos(i * 1.1 + .4), .1 * math.sin(i * 1.1 + .4), .195), (.012, .008, .005), LEAFS, rot=(0, 0, i))
    return at(nm, loc, s, f, rz)
def cone(nm, loc, s=1.0, stand=True, parent=None):
    def f():
        prim('cone', nm + 'cn', (0, 0, .11), (.062, .062, .12), CONEM, rot=(math.pi, 0, 0), seg=16); prim('cyl', nm + 'cr', (0, 0, .225), (.07, .07, .018), CONEM, seg=16)
        for i, (r, z) in enumerate(((.085, .262), (.075, .305), (.058, .345), (.038, .38), (.018, .408))): prim('sph', f'{nm}sw{i}', (.006 * (-1) ** i, 0, z), (r, r, .031), (CHOC, CHOCL)[i % 2], seg=16)
        for i in range(5): prim('box', f'{nm}sv{i}', (.055 * math.cos(i * 1.9), -.045 + .01 * i, .30 + .018 * i), (.014, .004, .008), CREAM, rot=(0, .6, i))
        if stand: prim('cyl', nm + 'st', (0, 0, .05), (.085, .085, .05), GOLD, seg=16)
    r = at(nm, loc, s, f)
    if parent: r.parent = parent
    return r
def held(nm, side=1, s=.95):    # cone in a raised hand (person seen from the front)
    p = bpy.data.objects[nm]; reach(nm, side, 1.2, 1.0); c = cone(nm + 'co', (side * .19, .43, 1.22), s, stand=False, parent=p); return c
def counter(tag, zh, en, col, wall, menus, w=5.2, top=None, drop=None):
    prim('plane', tag + 'g', (0, 0, 0), (12, 14, 1), FLOOR, coll=GROUND)
    boxes_obj(tag + 'w', [(0, 4.6, 3, 2 * w, .2, 6, 0), (-w, 3, 3, .3, 3.4, 6, 1), (w, 3, 3, .3, 3.4, 6, 1), (0, 1.55, .5, 2 * w, .7, 1.0, 1), (0, 1.5, 1.03, 2 * w + .1, .9, .07, 2), (0, 2.6, 4.62, 2 * w, 3.6, .15, 1), (0, 1.35, 5.4, 2 * w, .2, 1.5, 1), (0, 4.45, 1.0, 2 * w - .4, .3, 2.0, 2)] + [(-w + .5 + i * .62, 1.19, .5, .04, .03, .9, 2) for i in range(int(3.2 * w))], [wall, col, top or CREAM])
    boxes_obj(tag + 'sf', [(0, 1.5, 8.1, 2 * w + 6, .3, 4.2, 0), (0, 1.3, 6.25, 2 * w + 6, .12, .12, 1)], [MWALL, GOLD])
    sign(tag + 's', en, zh, (0, 1.18, 4.0), 5.4, 1.35, col=drop or col)
    for i, (t, c) in enumerate(menus): x = (i - (len(menus) - 1) / 2) * 2.0; prim('box', f'{tag}m{i}', (x, 4.45, 2.75), (.88, .05, .42), toon('mb' + c, hx(c))); text(f'{tag}mt{i}', t, (x, 4.37, 2.75), .40 if len(t) < 5 else .31, BOARDW)['same_idx'] = f'{tag}m{i}'
    for i in range(9): x = -w + .8 + i * (2 * w - 1.6) / 8; prim('cyl', f'{tag}lr{i}', (x, 1.7, 4.42), (.02, .02, .2), DARK, seg=6); prim('sph', f'{tag}l{i}', (x, 1.7, 4.18), (.12, .12, .13), GLOWY, coll=NOINK, seg=10)
def godshop(tag, w=5.2):
    counter(tag, 'GODIVA', '朱古力 軟雪糕', GODB, GODC, (('軟雪糕', '6b4028'), ('買一送一', 'a87a22'), ('朱古力', '6b4028')), w=w, top=GOLD)
    boxes_obj(tag + 'cs', [(2.4, 1.45, 1.35, 2.6, .5, .5, 0)], [GLASS]); 
    for i in range(14): prim('box' if i % 2 else 'sph', f'{tag}ch{i}', (1.3 + i * .17, 1.12, 1.18 + .24 * (i % 2)), (.05, .05, .04), (CHOC, CHOCL, GOLD)[i % 3], seg=8)
    for q in (-1, 1): boxes_obj(f'{tag}mc{q}', [(-2.0 + q * .5, 4.1, 1.7, .7, .6, 1.3, 0), (-2.0 + q * .5, 3.75, 1.55, .3, .2, .3, 1)], [STEELW, DARK])
# =============== 31 Dec shared: Tsim Sha Tsui Clock Tower, Cultural Centre, harbour skyline, bell ===============
BRK = toon('brk', hx('b4533c'), mottle=.12); BRKD = toon('brkd', hx('94402f'), mottle=.08); GRW = toon('grw', hx('f3ead8'), mottle=.04); GRWD = toon('grwd', hx('d9ccb4'), mottle=.06); DOMEM = toon('domem', hx('e9e0cc'), mottle=.05)
CCT = toon('cct', hx('d9b7a0'), mottle=.03); CCT2 = toon('cct2', hx('cda68f'), mottle=.03); CCD = toon('ccd', hx('8a6a5c')); PINKP = ground_mat('pinkp', hx('d8b7a4'), slab=(1.0, 1.0)); POOLW = toon('poolw', hx('7fc0cf'), mottle=.10); HARB = toon('harb', hx('5f9cb5'), mottle=.12)
BRZ = toon('brz', hx('a9762f'), mottle=.12); BRZD = toon('brzd', hx('7d5320'), mottle=.08); BRZL = toon('brzl', hx('d9a850'), mottle=.05); TEAKM = toon('teakm', hx('8a5633'), mottle=.1); TEAKD = toon('teakd', hx('653c22'), mottle=.08); FACEW = toon('facew', hx('fbf8ee'), mottle=0)
ROM = ['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
def adopt(before, root):
    for ob in bpy.data.objects:
        if ob not in before and ob is not root and ob.parent is None and ob.type != 'CAMERA' and not ob.name.endswith('_tgt'): ob.parent = root
def dial(nm, x, y, z, R_, rz, h, m, num=False, he=None, me=None):
    r = empty(nm, (x, y, z)); r.scale = (R_,) * 3; r.rotation_euler = (0, 0, rz); X = (math.pi / 2, 0, 0)
    prim('cyl', nm + 'r', (0, .02, 0), (1.14, 1.14, .08), GRWD, rot=X, seg=36, parent=r); prim('cyl', nm + 'f', (0, -.08, 0), (1, 1, .02), FACEW, rot=X, seg=36, parent=r); prim('cyl', nm + 'r2', (0, -.06, 0), (1.04, 1.04, .02), INKT, rot=X, seg=36, parent=r)
    for k in range(12):
        a = k * math.pi / 6
        if num:
            t = text(f'{nm}n{k}', ROM[k], (.74 * math.sin(a), -.115, .74 * math.cos(a)), .24, INKT, rot=(math.pi / 2, a, 0)); t.parent = r; t['same_idx'] = nm + 'f'
        else: prim('box', f'{nm}t{k}', (.78 * math.sin(a), -.11, .78 * math.cos(a)), (.045 if k % 3 else .06, .01, .13), INKT, rot=(0, a, 0), parent=r)['same_idx'] = nm + 'f'
    for q, a, L_, w_, ex in (('h', (h % 12 + m / 60) / 12 * 2 * math.pi, .27, .055, he), ('m', m / 60 * 2 * math.pi, .42, .038, me)):
        e_ = empty(nm + q, (0, -.14, 0), parent=r); e_.rotation_euler = (0, a, 0)
        if ex: drv(e_, 'rotation_euler', 1, ex)
        prim('box', nm + q + 'b', (0, 0, L_ - .08), (w_, .012, L_), INKT, parent=e_)['same_idx'] = nm + 'f'
    prim('cyl', nm + 'p', (0, -.16, 0), (.07, .07, .012), INKT, rot=X, seg=12, parent=r)['same_idx'] = nm + 'f'; return r
def flat(o):
    for p in o.data.polygons: p.use_smooth = False
    return o
def ctower(nm, x, y, h=12, m=0, num=False, hands=(None,) * 4, times=None, rz=0):
    b0_ = set(bpy.data.objects[:]); root = empty(nm, (x, y, 0)); root.rotation_euler = (0, 0, rz); B, D, G, GD, W, GL_ = range(6); bx = []
    bx += [(0, 0, .5, 9.0, 9.0, 1.0, GD), (0, 0, 1.2, 8.5, 8.5, .5, G), (0, 0, 3.8, 7.7, 7.7, 4.8, B), (0, 0, 6.4, 8.3, 8.3, .55, G), (0, 0, 16.6, 6.9, 6.9, 20, B), (0, 0, 26.7, 7.7, 7.7, .6, G), (0, 0, 30.2, 7.0, 7.0, 6.6, B), (0, 0, 33.6, 8.0, 8.0, .5, G), (0, 0, 34.1, 8.8, 8.8, .5, G), (0, 0, 34.5, 7.6, 7.6, .4, GD)]
    for k in range(20): bx.append((0, 0, 7.4 + k * .97, 6.98, 6.98, .07, D))
    for k in range(4): bx.append((0, 0, 2.4 + k * .97, 7.78, 7.78, .07, D))
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx += [(sx * 3.1, sy * 3.1, 16.6, 1.15, 1.15, 20, B), (sx * 3.1, sy * 3.1, 30.2, 1.2, 1.2, 6.6, G)] + [(sx * 3.5, sy * 3.5, 2.0 + k * 1.1, 1.1, 1.1, .7, G) for k in range(4)]
            bx += [(sx * 3.3, sy * 3.3, 35.6, 1.2, 1.2, 2.0, G), (sx * 2.85, sy * 2.85, 36.7, 1.0, 1.0, 1.8, G), (sx * 2.5, sy * 2.5, 37.9, .7, .7, 1.4, G)]
    for q in range(4):
        a = q * math.pi / 2; c_, s_ = round(math.cos(a)), round(math.sin(a)); odd = q % 2
        def f_(u, dep, z, su, sz, mi, th=.3): px, py = u * c_ + dep * s_, u * s_ - dep * c_; bx.append((px, py, z, th if odd else su, su if odd else th, sz, mi))
        for i in range(4): z = 10.2 + i * 4.3; f_(0, 3.5, z, 1.9, 2.9, G); f_(0, 3.62, z, 1.25, 2.3, GL_); f_(0, 3.75, z, .1, 2.3, W, .06); f_(0, 3.75, z, 1.25, .1, W, .06); f_(0, 3.62, z + 1.55, 2.3, .3, G, .4)
        f_(0, 3.86, 3.1, 2.2, 3.9, G, .4); f_(0, 4.02, 2.8, 1.5, 3.2, GL_, .2); f_(0, 4.1, 2.8, .12, 3.2, W, .1); f_(0, 3.62, 30.2, 3.7, 4.6, G, .3); f_(0, 3.95, 34.95, 6.6, .16, G, .2)
        for k in range(9): f_(-3 + k * .75, 3.95, 34.6, .16, .6, G, .16)
    boxes_obj(nm + 'b', bx, [BRK, BRKD, GRW, GRWD, WHITE, GLASS])
    flat(prim('cyl', nm + 'o1', (0, 0, 37.4), (2.75, 2.75, 2.9), BRK, seg=8)); flat(prim('cyl', nm + 'o2', (0, 0, 40.5), (3.55, 3.55, .28), GRW, seg=8)); flat(prim('cyl', nm + 'o3', (0, 0, 41.4), (2.5, 2.5, .8), BRK, seg=8)); flat(prim('cyl', nm + 'o4', (0, 0, 42.3), (2.85, 2.85, .16), GRW, seg=8))
    prim('sph', nm + 'dm', (0, 0, 42.4), (2.45, 2.45, 1.9), DOMEM, seg=18); prim('cyl', nm + 'dm2', (0, 0, 44.4), (.55, .55, .3), GRW, seg=10)
    for i in range(8):
        a = i * math.pi / 4; b = a + math.pi / 8; prim('cyl', f'{nm}cl{i}', (3.05 * math.cos(b), 3.05 * math.sin(b), 37.4), (.26, .26, 2.8), GRW, seg=10)
        prim('box', f'{nm}ar{i}', (2.56 * math.cos(a), 2.56 * math.sin(a), 37.1), (.12, .52, 1.6), DARK, rot=(0, 0, a)); prim('cyl', f'{nm}at{i}', (2.56 * math.cos(a), 2.56 * math.sin(a), 38.7), (.52, .52, .12), DARK, rot=(0, math.pi / 2, a), seg=14)
        prim('box', f'{nm}dw{i}', (2.32 * math.cos(a), 2.32 * math.sin(a), 41.4), (.36, .36, .12), WHITE, rot=(0, 0, 0)) if False else None
    for sx in (-1, 1):
        for sy in (-1, 1): rod(f'{nm}lr{sx}{sy}', (sx * .4, sy * .4, 44.6), (0, 0, 48.2), .06, DARK)
    rod(nm + 'rod', (0, 0, 44.6), (0, 0, 51), .07, DARK)
    for q in range(4):
        a = q * math.pi / 2; hh, mm = (times[q] if times else (h, m)); dial(f'{nm}d{q}', 3.86 * math.sin(a), -3.86 * math.cos(a), 30.2, 1.62, a, hh, mm, num, *(hands[q] or (None, None)))
    adopt(b0_, root); return root
def cultural(nm, x, y, L=78, rz=0):
    """Cultural Centre: windowless tiled wall with the ski-jump roofline, leaning triangular columns at the foot; local wall runs along x, faces -y"""
    def f():
        n = 52; vs, fs, mi = [], [], []; hf = lambda t: 13 + 25 * abs(2 * t - .86) ** 1.7
        for i in range(n + 1):
            t = i / n; X = -L / 2 + L * t; h = hf(t); vs += [(X, 0, 5.0), (X, -2.4 * (h / 38), h), (X, 16, h * .9)]
        for i in range(n): a = i * 3; fs += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]; mi += [i % 2, 2]
        for e in (0, n): a = e * 3; k = len(vs); vs.append((vs[a][0], 16, 5.0)); fs.append((a, a + 1, a + 2, k)); mi.append(1)
        mesh(nm + 'w', vs, fs, [CCT, CCT2, CCD], mi); boxes_obj(nm + 'b', [(0, 8, 2.5, L - 4, 13, 5, 0)] + [(-L / 2 + 3 + i * 6, 1.4, 2.4, 3.6, .3, 4.2, 1) for i in range(int(L / 6))], [CCD, GLASS])
        for i in range(int(L / 6) + 1): X = -L / 2 + 1 + i * 6; mesh(f'{nm}c{i}', [(X - .5, -5.4, 0), (X + .5, -5.4, 0), (X + .5, .6, 0), (X - .5, .6, 0), (X - .5, .5, 7.2), (X + .5, .5, 7.2)], [(0, 1, 5, 4), (1, 2, 5), (3, 0, 4), (2, 3, 4, 5)], [CCT])
    return grp(nm, (x, y, 0), rz, f)
def island(nm, x, y, rz=0, grow=None, s=1.0, dense=17):
    """Hong Kong Island across the harbour; local +y is away from the viewer. grow=(f0,f1) makes the towers rise"""
    b0_ = set(bpy.data.objects[:]); root = empty(nm, (x, y, -1)); root.rotation_euler = (0, 0, rz); root.scale = (s,) * 3; rr = random.Random(31); TW = []
    def tw(n_, X, Y, w, d, h, a, b_, nf):
        q = set(bpy.data.objects[:]); tower(n_, 0, 0, w, d, h, a, b_, 0, nf, 0, lit=True); e = empty(n_ + 'e', (X, Y, 0)); adopt(q, e); TW.append(e)
    for i in range(dense):
        X = -150 + i * 300 / dense + rr.uniform(-3, 3)
        if abs(X - 60) < 13 or abs(X - 20) < 10: continue
        tw(f'{nm}a{i}', X, (i % 3) * 13, 12.5, 11, rr.uniform(34, 74), TC[i % 5], (GL2, GL3, GL4)[i % 3], 11)
    tw(nm + 'ifc', 60, -14, 17, 17, 122, AL2, GL3, 26); tw(nm + 'ifc1', 86, 6, 14, 14, 66, AL2, GL3, 14)
    q = set(bpy.data.objects[:]); NB = toon('bocm', hx('6f93b5')); prim('box', nm + 'bc1', (0, 0, 30), (8, 8, 32), NB); prim('box', nm + 'bc2', (3, 2, 76), (5, 5, 15), NB); flat(prim('cone', nm + 'bc3', (3, 2, 96), (7, 7, 6), NB, seg=4, rot=(0, 0, math.pi / 4)))
    for k_ in (1, 5): rod(f'{nm}bm{k_}', (k_, 2, 98), (k_, 2, 114), .4, WHITE)
    for i in range(4):
        z = -2 + i * 16
        for k, (a, b) in enumerate((((-8, 0), (8, 16)), ((8, 0), (-8, 16)), ((-8, 16), (8, 16)))): rod(f'{nm}bx{i}{k}', (a[0], -8.4, z + a[1]), (b[0], -8.4, z + b[1]), .55, WHITE)
    e = empty(nm + 'boce', (20, 0, 0)); adopt(q, e); TW.append(e)
    for i, (X, sx, h) in enumerate(((-170, 95, 62), (-70, 90, 82), (30, 105, 98), (130, 90, 84), (215, 90, 58))): hill(f'{nm}h{i}', X, 105, sx, 40, h, HILL if i % 2 else HILLF, -2)
    if grow:
        f0, f1 = grow; o_ = list(range(len(TW))); random.Random(4).shuffle(o_)
        for k, e in enumerate(TW): d_ = (f1 - f0) * .35; s0 = f0 + (f1 - f0 - d_) * o_[k] / len(TW); drv(e, 'scale', 2, f'max(.02,min(1,(frame-{s0:.1f})/{d_:.1f}))')
    adopt(b0_, root); return root
def ferry(nm, x, y, rz=0, v=0, ax=0):
    r, b = setgroup(nm, (x, y, -.9)); GS = toon('sfg', hx('2f7a55'), mottle=.04)
    boxes_obj(nm + 'h', [(0, 0, .7, 26, 7, 1.8, 0), (0, 0, 2.6, 25, 6.8, 2.2, 1), (0, 0, 3.9, 26, 7.2, .3, 0), (0, 0, 5.2, 21, 6.2, 2.2, 1), (0, 0, 6.5, 23, 6.8, .3, 2), (0, 0, 7.4, 3, 3, 1.6, 1), (3, 0, 8.4, 1.6, 1.6, 3.2, 0)] + [(-10 + i * 2.5, s_ * 3.42, 2.8, 1.5, .1, 1.1, 3) for i in range(9) for s_ in (-1, 1)] + [(-8.4 + i * 2.4, s_ * 3.12, 5.3, 1.5, .1, 1.1, 3) for i in range(8) for s_ in (-1, 1)], [GS, WHITE, CREAM, DARK]); setclose(r, b); r.rotation_euler = (0, 0, rz)
    if v: drv(r, 'location', ax, f'{(x, y)[ax]}+{v}*frame')
    return r
def lathe(nm, pr, mat, n=28, parent=None):
    vs, fs = [], []
    for r_, z in pr:
        for i in range(n): a = 2 * math.pi * i / n; vs.append((r_ * math.cos(a), r_ * math.sin(a), z))
    for j in range(len(pr) - 1):
        for i in range(n): fs.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    o = mesh(nm, vs, fs, [mat], parent=parent)
    for p in o.data.polygons: p.use_smooth = True
    return o
def bell(nm, x, y, z, s=1.0, swing=None, clap=True):
    """big bronze bell, mouth radius .6 m at s=1, hung from its crown at z"""
    r = empty(nm, (x, y, z)); r.scale = (s,) * 3
    lathe(nm + 'b', [(.0, -.02), (.20, -.03), (.31, -.09), (.345, -.2), (.36, -.42), (.40, -.66), (.48, -.86), (.59, -1.0), (.62, -1.06), (.60, -1.09), (.50, -1.05), (.40, -.86), (.3, -.5)], BRZ, parent=r)
    for i, (rr_, zz) in enumerate(((.352, -.24), (.357, -.30), (.445, -.78), (.60, -1.03))): lathe(f'{nm}g{i}', [(rr_ + .002, zz - .016), (rr_ + .018, zz), (rr_ + .002, zz + .016)], BRZL, parent=r)
    boxes_obj(nm + 'cr', [(0, 0, .07, .12, .34, .22, 0), (0, 0, .07, .34, .12, .22, 0)], [BRZD]).parent = r
    t = text(nm + 'tx', 'TAYLOR 1919', (0, -.405, -.50), .10, BRZD, rot=(math.radians(84), 0, 0)); t.parent = r; t['same_idx'] = nm + 'b'
    if clap: rod(nm + 'cp', (0, 0, -.3), (0, 0, -1.12), .025, DARK).parent = r; prim('sph', nm + 'cb', (0, 0, -1.14), (.08, .08, .1), DARK, seg=10, parent=r)
    if swing: drv(r, 'rotation_euler', 1, swing)
    return r
def look(nm, up=.35):   # face turned up
    bpy.data.objects[f'{nm}_hd'].rotation_euler[0] = up
def phone(nm, s=1.0):
    reach(nm, 1, 2.15, .6); a = bpy.data.objects[nm + '_el1']; prim('box', nm + '_ph', (0, .03 * s, -.31 * s), (.045, .009, .085), toon('phone', hx('26262c')), parent=a)
def gull(nm, x, y, z, vx, ph=0, m=None):
    r = empty(nm, (x, y, z)); drv(r, 'location', 0, f'{x}+{vx}*(frame-{ph})'); drv(r, 'location', 2, f'{z}+.5*sin(frame*.13+{ph})+.05*(frame-{ph})'); prim('sph', nm + 'b', (0, 0, 0), (.34, .12, .12), WHITE, parent=r, seg=8)
    for s_ in (-1, 1): e = empty(f'{nm}w{s_}', (0, 0, 0), parent=r); prim('box', f'{nm}wb{s_}', (0, s_ * .42, 0), (.13, .42, .02), m or STEELW, parent=e); drv(e, 'rotation_euler', 0, f'{s_}*.6*sin(frame*1.1+{ph})')
def look_crowd(tag, pts, seed, up=.3, f=False):
    for i, (x, y, rz) in enumerate(pts):
        k = i % 5; nm = f'{tag}{i}'; still(nm, x, y, rz, seed=seed + i, kid=(k == 3), face=f); look(nm, up)
        if k == 1: phone(nm)
        if k == 4: reach(nm, 1, 2.3, .3)
# =============== 31 Dec quick: five January dates ===============
END = 303
sky(0, *DAY); sky(144, *GOLDEN); sky(174, *DAY); sky(231, *SUNSET)
XR = (math.radians(90), 0, 0)
def cheer(nm, k=1):
    reach(nm, 1, 2.6, .2); drv(bpy.data.objects[nm + '_sh1'], 'rotation_euler', 2, f'.25*sin(frame*.5+{k})')
# --- A: tear-off wall calendar in a cha chaan teng
A_, b0 = begin('CAL', (0, 0, 0)); prim('plane', 'cf', (0, -4, 0), (8, 6, 1), FLOOR, coll=GROUND); TG = toon('tgr', hx('7fae97'), mottle=.05); TW = toon('twh', hx('eef0e4'), mottle=.03)
boxes_obj('cwl', [(0, .2, 3, 12, .2, 6, 0), (0, .08, .75, 12, .1, 1.5, 1), (0, .05, 1.54, 12, .14, .09, 2)] + [(-6 + i * .5, .07, 3, .012, .02, 6, 3) for i in range(25)] + [(0, .07, 1.6 + i * .5, 12, .02, .012, 3) for i in range(10)], [TW, TG, WOOD, toon('grt', hx('cfd6c8'))])
boxes_obj('cbk', [(0, -.02, 2.42, 1.72, .08, 2.7, 0), (0, -.08, 3.52, 1.66, .06, .42, 1)], [toon('cboard', hx('c23a2e'), mottle=.05), toon('cboard2', hx('f2c14a'), mottle=.03)]); text('cyr', '2027', (0, -.13, 3.52), .36, REDT)['same_idx'] = 'cbk'
PG = [('31', '年宵市場', '31 JAN'), ('23', '帆船賽', '23 JAN'), ('17', '馬拉松', '17 JAN'), ('3', '網球賽', '3 JAN'), ('1', '舞獅', '1 JAN')]; TEAR = [None, 31, 24, 17, 10]
PAPER = toon('paper', hx('fdfaf0'), mottle=0); REDN = toon('redn', hx('d03227'), mottle=0); GRNN = toon('grnn', hx('1f7a4d'), mottle=0)
for i, (n_, z_, e_) in enumerate(PG):
    y = -.08 - i * .022; r = empty(f'pg{i}', (0, y, 3.24)); c = REDN if n_ in ('31', '17', '3', '1') else GRNN
    prim('box', f'pg{i}p', (0, 0, -.98), (.78, .008, .98), PAPER, parent=r)
    for b, s_, z in ((n_, .98, -.86), ('1月', .24, -.17), (z_, .27, -1.56), (e_, .15, -1.83)): t = text(f'pg{i}{b}', b, (0, -.018, z), s_, c if b != z_ else INKT); t.parent = r; t['same_idx'] = f'pg{i}p'
    prim('box', f'pg{i}l', (0, -.012, -1.34), (.68, .004, .008), c, parent=r)['same_idx'] = f'pg{i}p'
    f = TEAR[i]
    if f is not None:
        u = f'max(0,frame-{f})'; drv(r, 'rotation_euler', 0, f'-.5*min(1,{u}/4)'); drv(r, 'rotation_euler', 1, f'.05*{u}'); drv(r, 'location', 0, f'.10*{u}*{(1, -1)[i % 2] * -1}'); drv(r, 'location', 1, f'{y}-.05*{u}'); drv(r, 'location', 2, f'3.24+.03*{u}-.045*{u}*{u}')
p = still('hnd', .98, -.95, .12, seed=33, bag='', cloth=hx('3f6fa8'), top='shirt'); reach('hnd', -1, 2.0, .35, .25); drv(bpy.data.objects['hnd_sh-1'], 'rotation_euler', 0, '1.95+.35*abs(sin((frame-10)*3.1416/7))'); drv(bpy.data.objects['hnd_hd'], 'rotation_euler', 0, '.25+.05*sin(frame*.4)')
k_ = still('kd1', -.95, -1.15, -.3, seed=35, kid=True, bag=''); look('kd1', .45); cheer('kd1')
boxes_obj('ctb', [(-2.0, -.8, .75, 1.2, .8, .06, 0), (-2.0, -.8, .37, .12, .12, .74, 1), (2.3, -.7, .75, 1.2, .8, .06, 0), (2.3, -.7, .37, .12, .12, .74, 1)], [CREAM, DARK])
for i, x in enumerate((-2.1, -1.8, 2.2)): prim('cyl', f'mug{i}', (x, -.95, .85), (.06, .06, .07), (WHITE, RED, WHITE)[i], seg=12); prim('cyl', f'mgt{i}', (x, -.95, .921), (.05, .05, .003), toon('mtea', hx('b97a45')), seg=12); steam(f'mg{i}', x, -.95, .98, n=4, r=.04, h=.5)
shot('Q1', 0, 39, (.1, -4.3, 2.3), (.05, 0, 2.35), (.05, -3.75, 2.4), (.05, 0, 2.4), 24); setclose(A_, b0)
# --- B: lion dance at the Cultural Centre
FURW = toon('furw', hx('fbf6ea'), mottle=.04)
def lion(nm, c1, c2, ph=0):
    r = empty(nm); A1 = toon('ln' + c1, hx(c1), mottle=.05); A2 = toon('ln' + c2, hx(c2), mottle=.04); hd = empty(nm + 'H', (0, 1.0, 1.55), parent=r)
    def q(kind, n_, l, s, m, **k): return prim(kind, nm + n_, l, s, m, parent=hd, **k)
    q('sph', 'h', (0, 0, .1), (.52, .46, .42), A1, seg=18); q('sph', 'fh', (0, .22, .34), (.36, .28, .2), A2, seg=14); q('cone', 'hn', (0, .12, .66), (.09, .09, .2), GOLD, seg=8, rot=(.3, 0, 0)); q('sph', 'ns', (0, .50, .08), (.13, .1, .09), A2, seg=10); q('cyl', 'mir', (0, .47, .38), (.1, .1, .02), STEELW, seg=16, rot=(math.pi / 2 - .5, 0, 0))
    for s_ in (-1, 1):
        q('sph', f'e{s_}', (s_ * .24, .38, .24), (.15, .1, .15), FURW, seg=14); q('sph', f'p{s_}', (s_ * .245, .47, .24), (.07, .04, .07), INKT, seg=10); q('sph', f'ew{s_}', (s_ * .26, .36, .42), (.17, .09, .05), FURW, seg=10, rot=(0, s_ * .3, 0))
        er = empty(f'{nm}er{s_}', (s_ * .48, -.02, .34), parent=hd); prim('sph', f'{nm}eb{s_}', (s_ * .1, 0, .04), (.16, .05, .1), A2, parent=er, seg=10); drv(er, 'rotation_euler', 1, f'.5*sin(frame*1.2+{ph})')
    for i in range(16): a = math.pi * 2 * i / 16; q('sph', f'mn{i}', (.52 * math.cos(a), -.12, .1 + .44 * math.sin(a)), (.13, .13, .13), FURW if i % 2 else A2, seg=8)
    for i in range(9): a = math.pi + math.pi * i / 8; q('sph', f'lp{i}', (.36 * math.cos(a), .32 + .10 * abs(math.sin(a)), -.06 + .02 * i % 2 * .02), (.075, .075, .06), FURW, seg=8)
    jw = empty(nm + 'J', (0, .1, -.14), parent=hd); prim('box', nm + 'jb', (0, .2, -.04), (.3, .24, .05), REDT, parent=jw); prim('sph', nm + 'jt', (0, .28, .02), (.14, .18, .03), toon('tng', hx('f08a8a')), parent=jw, seg=10); [prim('sph', f'{nm}jf{i}', (-.3 + i * .1, .40 - abs(i - 3) * .04, -.09), (.08, .07, .08), FURW, parent=jw, seg=8) for i in range(7)]; drv(jw, 'rotation_euler', 0, f'-.25-.3*abs(sin(frame*.55+{ph}))')
    drv(hd, 'location', 2, f'1.6+.28*abs(sin(frame*.32+{ph}))'); drv(hd, 'rotation_euler', 1, f'.22*sin(frame*.4+{ph})'); drv(hd, 'rotation_euler', 2, f'.35*sin(frame*.21+{ph})'); drv(hd, 'rotation_euler', 0, f'.18*sin(frame*.64+{ph})')
    for i in range(8):   # scaled cloth body
        t = i / 7; o = prim('sph', f'{nm}bd{i}', (0, .62 - t * 2.1, 1.35 - .12 * t), (.40, .27, .34), A1 if i % 2 == 0 else A2, parent=r, seg=14); drv(o, 'location', 2, f'{1.36 - .12 * t:.2f}+.10*sin(frame*.4+{ph}-{t * 3:.2f})'); drv(o, 'location', 0, f'.10*sin(frame*.25+{ph}-{t * 3:.2f})')
        for s_ in (-1, 0, 1): prim('sph', f'{nm}bf{i}{s_}', (s_ * .34, .62 - t * 2.1, 1.02 if s_ else 1.67 - .12 * t), (.1, .15, .08), FURW, parent=r, seg=8)
    tl = empty(nm + 'T', (0, -1.6, 1.35), parent=r); prim('sph', nm + 'tb', (0, -.16, .12), (.1, .24, .1), FURW, parent=tl, seg=10); drv(tl, 'rotation_euler', 2, f'.6*sin(frame*.8+{ph})')
    for j, y in enumerate((.55, -1.2)):   # two dancers' legs
        for s_ in (-1, 1):
            hp = empty(f'{nm}l{j}{s_}', (s_ * .19, y, .98), parent=r); prim('cyl', f'{nm}th{j}{s_}', (0, 0, -.24), (.13, .13, .25), A1, parent=hp, seg=10); kn = empty(f'{nm}k{j}{s_}', (0, 0, -.46), parent=hp); prim('cyl', f'{nm}sh{j}{s_}', (0, 0, -.2), (.11, .1, .2), A2, parent=kn, seg=10); [prim('sph', f'{nm}cf{j}{s_}{k}', (.1 * math.cos(k * 1.26), .1 * math.sin(k * 1.26), -.36), (.07, .07, .06), FURW, parent=kn, seg=6) for k in range(5)]; prim('sph', f'{nm}ft{j}{s_}', (0, .07, -.46), (.09, .17, .06), A2, parent=kn, seg=10)
            drv(hp, 'rotation_euler', 0, f'.35+.4*sin(frame*.5+{ph + (0 if s_ > 0 else 3.14) + j})'); drv(kn, 'rotation_euler', 0, f'-.5-.3*sin(frame*.5+{ph + 1 + (0 if s_ > 0 else 3.14) + j})')
    return r
A_, b0 = begin('LIONS', (400, 0, 0)); prim('plane', 'lg', (0, 0, 0), (60, 34, 1), PINKP, coll=GROUND); cultural('lcc', 12, 15, 84, 0)
L1 = lion('L1', 'd23a2e', 'f0b93a'); L1.location = (-1.25, -1.2, 0); drv(L1, 'location', 2, '.32*abs(sin((frame-40)*.27))'); drv(L1, 'location', 0, '-1.3+.35*sin(frame*.11)'); L1.rotation_euler = (0, 0, math.pi - .35)
L2 = lion('L2', 'e9a51f', 'd23a2e', 1.7); L2.location = (1.45, .5, 0); drv(L2, 'location', 2, '.32*abs(sin((frame-40)*.27+1.2))'); drv(L2, 'location', 0, '1.5-.35*sin(frame*.11)'); L2.rotation_euler = (0, 0, math.pi + .4)
def drum(x, y):
    prim('cyl', 'dr', (x, y, .95), (.55, .55, .36), RED, seg=22); prim('cyl', 'drt', (x, y, 1.32), (.56, .56, .025), CREAM, seg=22); prim('cyl', 'drb', (x, y, 1.27), (.58, .58, .03), GOLD, seg=22); boxes_obj('drs', [(x - .4, y, .3, .08, .8, .6, 0), (x + .4, y, .3, .08, .8, .6, 0)], [WOOD])
    still('dmr', x, y + .85, math.pi, seed=12, bag='', cloth=hx('c8443a'), face=True)
    for s_ in (-1, 1): reach('dmr', s_, 1.2, .5); drv(bpy.data.objects[f'dmr_sh{s_}'], 'rotation_euler', 0, f'1.25+.45*sin(frame*.95{"+3.14" if s_ > 0 else ""})'); prim('cyl', f'dst{s_}', (0, .12, -.34), (.018, .018, .2), WOOD, parent=bpy.data.objects[f'dmr_el{s_}'], rot=(1.1, 0, 0), seg=6)
drum(0, 3.9)
for i, x in enumerate((-1.7, 1.7)): nm = f'cy{i}'; still(nm, x, 4.6, math.pi, seed=14 + i, bag='', cloth=hx('c8443a'), face=True); [(reach(nm, s_, 1.15, 1.0), drv(bpy.data.objects[f'{nm}_sh{s_}'], 'rotation_euler', 2, f'{s_}*(.3+.25*sin(frame*.95))'), prim('cyl', f'{nm}c{s_}', (0, .05, -.33), (.15, .15, .012), GOLD, parent=bpy.data.objects[f'{nm}_el{s_}'], rot=(0, math.pi / 2, 0), seg=16)) for s_ in (-1, 1)]
rr = random.Random(5)
for i in range(26):
    s_ = (-1, 1)[i % 2]; x = s_ * (3.7 + (i // 2 % 3) * .8 + rr.uniform(-.1, .1)); y = -3.4 + (i // 2) * .75; nm = f'lc{i}'; still(nm, x, y, s_ * 1.5 + rr.uniform(-.2, .2), seed=60 + i, face=True, kid=(i % 5 == 1)); (phone(nm) if i % 4 == 0 and i % 5 != 1 else cheer(nm, i) if i % 4 == 1 else None)
for i in range(7): x = -5.4 + i * 1.8; prim('sph', f'lnt{i}', (x, 5.6, 4.6 - .22 * (1 - ((i - 3) / 3) ** 2)), (.3, .3, .26), toon('lntr', hx('dd3b2c'), mottle=.03), seg=14); prim('cyl', f'lntb{i}', (x, 5.6, 4.32 - .22 * (1 - ((i - 3) / 3) ** 2)), (.1, .1, .03), GOLD, seg=8)
rod('lnw', (-6, 5.6, 4.95), (6, 5.6, 4.95), .02, DARK); [rod(f'lnp{s_}', (s_ * 6, 5.6, 0), (s_ * 6, 5.6, 5.1), .08, RED) for s_ in (-1, 1)]
shot('Q2', 40, 72, (.25, -9.0, 1.6), (0, 1, 2.0), (-.2, -8.0, 1.6), (0, 1, 2.05), 24)
shot('Q2b', 73, 104, (-2.7, -5.2, 1.25), (-.6, 0, 1.9), (-2.1, -4.9, 1.2), (-.4, 0, 1.95), 24); setclose(A_, b0)
# --- C: tennis at Victoria Park
A_, b0 = begin('TEN', (900, 0, 0)); prim('plane', 'tg', (0, 4, 0), (26, 30, 1), toon('tgn', hx('4f8f6e'), mottle=.03), coll=GROUND); prim('plane', 'tb', (0, 0, .01), (5.5, 11.9, 1), toon('tbl', hx('3d6fb0'), mottle=.03), coll=GROUND)
boxes_obj('tl', [(s_ * a, 0, .02, .07, 23.8, .01, 0) for s_ in (-1, 1) for a in (5.45, 4.1)] + [(0, y, .02, 10.9, .07, .01, 0) for y in (-11.85, 11.85)] + [(0, y, .02, 8.2, .07, .01, 0) for y in (-6.4, 6.4)] + [(0, 0, .02, .07, 12.8, .01, 0)], [WHITE], coll=GROUND)
boxes_obj('tn', [(0, 0, .98, 11.8, .04, .1, 0), (-5.9, 0, .55, .1, .1, 1.1, 1), (5.9, 0, .55, .1, .1, 1.1, 1)] + [(-5.8 + i * .58, 0, .5, .015, .015, .95, 1) for i in range(21)] + [(0, 0, .15 + i * .25, 11.7, .015, .015, 1) for i in range(4)], [WHITE, DARK])
def player(nm, x, y, rz, c, ph):
    still(nm, x, y, rz, seed=3 + ph, bag='', cloth=hx(c), pants=hx('f4f1ea'), top='shirt', scale=1.0); reach(nm, 1, 1.0, .5); a = bpy.data.objects[nm + '_el1']; rod(nm + 'rh', (0, .02, -.3), (0, .12, -.62), .02, DARK).parent = a; k = prim('cyl', nm + 'rk', (0, .2, -.84), (.17, .24, .012), toon('rkt', hx('f2d14a')), parent=a, rot=(1.2, 0, 0), seg=18); prim('cyl', nm + 'rs', (0, .2, -.84), (.14, .21, .016), WHITE, parent=a, rot=(1.2, 0, 0), seg=18)['same_idx'] = nm + 'rk'
    drv(bpy.data.objects[nm + '_sh1'], 'rotation_euler', 0, f'.7+1.5*max(0,cos((frame-105-{ph})*6.2832/26))**3'); drv(bpy.data.objects[nm + '_sh1'], 'rotation_euler', 2, f'-.9*sin((frame-105-{ph})*6.2832/26)'); drv(bpy.data.objects[nm], 'location', 0, f'{x}+.8*sin((frame-105-{ph})*6.2832/52)'); drv(bpy.data.objects[nm], 'location', 2, f'.10*abs(sin(frame*.6+{ph}))'); return bpy.data.objects[nm]
player('pl1', .6, -9.4, 0, 'e0503c', 0); player('pl2', -.8, 9.6, math.pi, 'f2c14a', 13)
bl = prim('sph', 'ball', (0, 0, 1), (.13, .13, .13), toon('bally', hx('dff04a'), mottle=0), seg=12); t_ = '(((frame-105)%26)/26)'; drv(bl, 'location', 1, f'-8.8+18*(1-abs(2*{t_}-1))'); drv(bl, 'location', 0, '.9-1.6*(1-abs(2*' + t_ + '-1))'); drv(bl, 'location', 2, f'1.2+1.9*abs(sin({t_}*6.2832))')
def stand(nm, x, y, rz, W, rows, seed):
    def f():
        rr = random.Random(seed); boxes_obj(nm + 's', [(0, k * .9, .35 + k * .28, W, .9, .7 + k * .56, k % 2) for k in range(rows)] + [(0, -.6, .6, W, .1, 1.2, 2)], [CONC, CONCD, toon('stb', hx('2f5d9a'))]); C_ = [toon('sc%d' % i, c) for i, c in enumerate(P['cloth'])]
        for k in range(rows):
            for i in range(int(W / .62)):
                if rr.random() < .12: continue
                xx = -W / 2 + .4 + i * .62 + rr.uniform(-.06, .06); z = .72 + k * .56; b = prim('torso', f'{nm}b{k}{i}', (xx, k * .9, z + .32), (.19, .13, .3), rr.choice(C_), seg=8, coll=NOINK); h = prim('sph', f'{nm}h{k}{i}', (xx, k * .9 - .02, z + .8), (.13, .13, .16), toon('skin0', SKINS[0]), seg=8, coll=NOINK); prim('sph', f'{nm}hr{k}{i}', (xx, k * .9 + .02, z + .85), (.137, .137, .15), toon('hair', P['hair']), seg=8, coll=NOINK); drv(h, 'location', 0, f'{xx:.2f}+.03*sin((frame-105)*6.2832/26)')
    return grp(nm, (x, y, 0), rz, f)
stand('st1', 0, 16.5, 0, 22, 6, 1); stand('st2', 10.2, 0, -math.pi / 2, 24, 5, 2); stand('st3', -10.2, 0, math.pi / 2, 24, 5, 3)
boxes_obj('ump', [(-6.9, 0, 1.0, .7, .7, 2.0, 0), (-6.9, 0, 2.05, .8, .8, .1, 1)], [WHITE, GREEN]); still('umpp', -6.9, 0, -math.pi / 2, seed=8, sit=True, bag='', shadow=False).location.z = 1.6
prim('box', 'tbn', (0, 15.7, .95), (8, .05, .5), NAVY); text('tbt', '維多利亞公園 VICTORIA PARK', (0, 15.6, .95), .62, BOARDW)['same_idx'] = 'tbn'
for i in range(12): tree_round(f'tt{i}', -20 + i * 3.7, 25 + (i % 2) * 2, 1.6)
for i in range(11): tower(f'tcb{i}', -60 + i * 12, 60 + (i % 3) * 14, 11, 10, 38 + (i * 17) % 40, TC[i % 5], (GL2, GL3)[i % 2], 0, 14, lit=False)
shot('Q3', 105, 143, (2.6, -14.6, 4.0), (-.2, 3, 2.0), (1.9, -14.0, 3.8), (-.2, 3, 2.1), 24); setclose(A_, b0)
# --- D: marathon on Nathan Road
A_, b0 = begin('MAR', (1400, 0, 0)); prim('plane', 'mr', (0, 30, 0), (9, 70, 1), ground_mat('mroad', hx('8a8690'), slab=(40, 40), mortar=1.0), coll=GROUND); [prim('box', f'mp{s_}', (s_ * 11.5, 30, .07), (3, 70, .08), PAVE, coll=GROUND) for s_ in (-1, 1)]
boxes_obj('ml', [(x, -12 + i * 5, .012, .14, 2.4, .01, 0) for i in range(24) for x in (-3, 3)], [WHITE], coll=GROUND); q = random.Random(8); SG = ['c8443a', '2f6f8a', 'd9a441', '3f7a5c', '7b5a9a', 'b5563a']; NM = ['茶餐廳', '藥房', '麵家', '金行', '酒樓', '鐘錶', '眼鏡', '涼茶']
for i in range(9):
    for s_ in (-1, 1):
        h = q.uniform(24, 44); y = 2 + i * 9; tower(f'mb{i}{s_}', s_ * 19, y, 8.6, 9.4, h, TC[(i + (s_ > 0) * 2) % 5], GL3, 0, int(h / 3.2), lit=False); prim('box', f'ms{i}{s_}', (s_ * 14.6, y - 4.75, 2.1), (.1, .1, .1), WHITE); nm = NM[(i * 2 + (s_ > 0)) % 8]; col = SG[(i + (s_ > 0) * 3) % 6]; boxes_obj(f'msf{i}{s_}', [(s_ * 14.55, y, 1.7, .2, 8.4, 3.2, 0), (s_ * 14.5, y, 3.8, .5, 9, .7, 1)], [GLASS, toon('sg' + col, hx(col))])
        H = .85 * len(nm) + .3; prim('box', f'mg{i}{s_}', (s_ * 12.6, y - 1, 9.2), (1.15, .12, H), toon('sg' + col, hx(col)))
        for k, ch in enumerate(nm): text(f'mt{i}{s_}{k}', ch, (s_ * 12.6, y - 1.16, 9.2 + (len(nm) - 1) * .82 - k * 1.64), 1.35, BOARDW)['same_idx'] = f'mg{i}{s_}'
boxes_obj('gan', [(-7.2, 6, 2.9, .7, .7, 5.8, 0), (7.2, 6, 2.9, .7, .7, 5.8, 0), (0, 6, 6.3, 15.4, .9, 1.7, 1)], [toon('gnb', hx('2f5d9a')), toon('gng', hx('3f9a63'))]); text('gnt', '起點 START', (0, 5.5, 6.3), 1.15, BOARDW)['same_idx'] = 'gan'
BIB = toon('bib', hx('fbf8f0'), mottle=0)
for i in range(30):
    x = -5.4 + (i % 7) * 1.75 + q.uniform(-.25, .25); y0 = -2 + (i // 7) * 3.0 + q.uniform(-.7, .7) + (i % 2) * 1.1; nm = f'rn{i}'; p = person(nm, q.choice([hx(c) for c in ('e0503c', 'f2c14a', '3f8fc4', '4fae7a', 'e2813c', 'c85a9a', '2f4858')]), hx(('2c2c30', '34374a')[i % 2]), scale=q.uniform(.95, 1.05), speed=2.3, phase=q.uniform(0, 6), bag='', rr=random.Random(80 + i), top='shirt', face=True)
    drv(p, 'location', 0, f'{x:.2f}'); drv(p, 'location', 1, f'{y0 - 6.6:.2f}-.10*(frame-144)'); drv(p, 'location', 2, f'.09*abs(sin(frame*.7+{i}))'); p.rotation_euler = (.06, 0, math.pi); b = prim('box', nm + 'bb', (0, .125, 1.16), (.12, .012, .085), BIB, parent=p); t = text(nm + 'bt', str(1027 + i * 137), (0, .142, 1.15), .10, INKT, rot=(math.pi / 2, 0, math.pi)); t.parent = p; t['same_idx'] = nm + 'bb'
    for s_ in (-1, 1): reach(nm, s_, 0, 1.5); drv(bpy.data.objects[f'{nm}_sh{s_}'], 'rotation_euler', 0, f'{s_}*.7*sin(frame*.55+{i})')
for i in range(20): s_ = (-1, 1)[i % 2]; nm = f'mc{i}'; still(nm, s_ * (9.3 + (i % 3) * .5), -4 + i * .9, s_ * 1.5 + .5 * s_, seed=140 + i, kid=(i % 6 == 2)); cheer(nm, i)
shot('Q4', 144, 173, (-.6, -15.5, 1.9), (0, 8, 3.9), (-.3, -16.6, 1.8), (0, 8, 4.0), 23); setclose(A_, b0)
# --- E: foiling catamarans off Kai Tak, then the same race on a living-room TV
def f50(nm, c1, c2, no, s=1.0):
    r = empty(nm); r.scale = (s,) * 3; M1 = toon('fb' + c1, hx(c1), mottle=.03); M2 = toon('fb' + c2, hx(c2), mottle=.03)
    for s_ in (-1, 1):
        vs = [(-7.4, s_ * 4, 1.6), (-7.4, s_ * 4 + .45, 1.6), (-7.4, s_ * 4 + .4, .7), (-7.4, s_ * 4 + .05, .7), (5.0, s_ * 4 - .1, 1.75), (5.0, s_ * 4 + .55, 1.75), (4.6, s_ * 4 + .35, .7), (4.6, s_ * 4 + .1, .7), (8.0, s_ * 4 + .22, 1.7)]; mesh(f'{nm}hl{s_}', vs, [(0, 1, 2, 3), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2), (4, 8, 5), (5, 8, 6), (6, 8, 7), (7, 8, 4)], [M1], parent=r)
        boxes_obj(f'{nm}fo{s_}', [(.6, s_ * 4.1, -.4, .5, .12, 2.6, 0), (.6, s_ * 3.4, -1.6, .6, 1.8, .1, 0), (-7.0, s_ * 4.2, -.5, .3, .1, 2.6, 0), (-7, s_ * 4.2, -1.7, .4, 1.4, .08, 0)], [DARK]).parent = r
    boxes_obj(nm + 'bm', [(1.2, 0, 1.7, .5, 8, .35, 0), (-5.6, 0, 1.7, .5, 8, .35, 0), (-2.2, 0, 1.55, 6.6, 7.2, .06, 1), (4, 0, 1.75, 7, .25, .25, 0)], [DARK, toon('net', hx('5a6470'))]).parent = r
    vs = [(1.9, 0, 2.0), (-3.6, 0, 2.2), (1.7, 0, 12), (-3.3, 0, 12), (.6, 0, 24), (-1.6, 0, 23.2)]; w = [(x, s_ * .16, z) for s_ in (-1, 1) for (x, y, z) in vs]
    mesh(nm + 'wg', w, [(0, 1, 3, 2), (2, 3, 5, 4), (6, 8, 9, 7), (8, 10, 11, 9), (0, 2, 8, 6), (2, 4, 10, 8), (1, 7, 9, 3), (3, 9, 11, 5), (4, 5, 11, 10)], [M1, M2], [0, 1, 0, 1, 0, 1, 0, 1, 1], parent=r)
    boxes_obj(nm + 'wl', [(-.9, 0, 6 + i * 4.2, 4.6 - i * .75, .36, .12, 0) for i in range(4)], [WHITE]).parent = r; mesh(nm + 'jb', [(7.4, 0, 2.0), (1.9, .1, 2.4), (1.5, .1, 17)], [(0, 1, 2)], [WHITE], parent=r)
    for s_ in (-1, 1): t = text(f'{nm}n{s_}', no, (-.8, s_ * .2, 8.6), 2.3, WHITE, rot=(math.radians(90), 0, 0 if s_ < 0 else math.pi)); t.parent = r; t['same_idx'] = nm + 'wg'
    for i in range(5): prim('sph', f'{nm}cr{i}', (-5.4 + i * 1.1, 3.95, 2.1), (.26, .2, .26), (YEL, WHITE)[i % 2], parent=r, seg=8); prim('torso', f'{nm}cb{i}', (-5.4 + i * 1.1, 3.95, 1.75), (.28, .2, .3), M2, parent=r, seg=8)
    for i in range(12): o = prim('sph', f'{nm}sp{i}', (-7 - i * .8, (-1) ** i * 4.1, -1.8), (.5, .3, .3), FOAM, parent=r, seg=8); drv(o, 'location', 2, f'-2.0+.9*abs(sin(frame*.9+{i * 1.3}))*{1 - i / 14:.2f}')
    return r
def race(ox, tag, f0, ppl=True):
    A_, b0 = begin(tag, (ox, 0, 0)); prim('plane', tag + 's', (0, 150, -2.6), (420, 190, 1), HARB, coll=GROUND)
    for i in range(60): x, y = R.uniform(-90, 90), 8 + R.random() * 150; o = prim('box', f'{tag}rp{i}', (x, y, -2.55), (R.uniform(1.5, 4), .16, .02), RIP, coll=NOINK); drv(o, 'location', 0, f'{x:.1f}+1.5*sin(frame*.07+{i})')
    for k, (c1, c2, no, x, y, v, s) in enumerate((('d8432f', 'f2c14a', '1', -12, 34, .42, 1.0), ('2f6fb5', 'e9ecee', '2', -34, 54, .46, 1.0), ('2f9a6a', 'f2c14a', '3', 8, 78, .40, 1.0))):
        b = f50(f'{tag}b{k}', c1, c2, no, s); b.location = (x, y, 0); drv(b, 'location', 0, f'{x}+{v}*(frame-{f0})'); drv(b, 'location', 2, f'.5+.3*sin(frame*.17+{k * 2})'); drv(b, 'rotation_euler', 0, f'-.16+.05*sin(frame*.12+{k})'); b.rotation_euler[2] = -.12
    boxes_obj(tag + 'kt', [(26, 178, 3, 130, 16, 8, 0), (26, 176, 9, 138, 20, 2.2, 1), (26, 178, 14, 126, 16, 6, 0), (26, 176, 18.6, 136, 20, 2.4, 1), (26, 178, 21.4, 80, 12, 3, 2)] + [(-34 + i * 5, 167.6, 14, 2.6, .4, 3.4, 3) for i in range(25)], [WHITE, toon('ktr', hx('eceff0'), mottle=.02), GRS, GLASS])
    for i in range(20): tower(f'{tag}tw{i}', -150 + i * 15, 214 + (i % 3) * 12, 12, 10, 26 + (i * 13) % 30, TC[i % 5], GL3, 0, 12, -2, lit=False)
    for i, (x, sx, h) in enumerate(((-120, 90, 62), (-30, 60, 74), (60, 90, 66), (150, 90, 58))): hill(f'{tag}h{i}', x, 285, sx, 36, h, (HILL, HILLF)[i % 2], -2)
    hill(tag + 'lr', -34, 268, 17, 14, 90, HILL, -2)
    if ppl:
        prim('plane', tag + 'g', (0, -5, 0), (30, 8, 1), PAVE, coll=GROUND); boxes_obj(tag + 'rl', [(-20 + i * 2, 2.6, .55, .08, .08, 1.1, 0) for i in range(21)] + [(0, 2.6, 1.12, 42, .14, .1, 0), (0, 2.6, .6, 42, .06, .06, 0)], [STEELW])
        for i in range(15): nm = f'{tag}p{i}'; still(nm, -5.4 + i * .78, 1.7 - (i % 2) * .8, (.15, -.1, .05)[i % 3], seed=260 + i, kid=(i % 5 == 2)); (cheer(nm, i) if i % 3 == 0 else phone(nm) if i % 5 == 1 else None)
    return A_, b0
A_, b0 = race(1900, 'RA', 174)
shot('Q5', 174, 202, (1.0, -7.8, 3.0), (-1, 40, 8.6), (1.6, -7.2, 3.0), (3, 40, 9.0), 24); setclose(A_, b0)
A_, b0 = begin('HOME', (2500, 0, 0)); prim('plane', 'hf', (0, 0, 0), (5, 5, 1), ground_mat('hfl', hx('c99b6a'), slab=(1.6, .22), mortar=.85), coll=GROUND); prim('box', 'hrg', (0, -.6, .02), (1.9, 1.2, .015), toon('hrug', hx('c8604a'), mottle=.12), coll=GROUND)
boxes_obj('hw', [(0, 2.5, 2.6, 8, .2, 5.4, 0), (-3.2, 0, 2.6, .2, 8, 5.4, 1), (3.2, 0, 2.6, .2, 8, 5.4, 1), (0, 2.1, .3, 3.2, .6, .5, 2), (0, 1.78, .3, 3.1, .02, .4, 3)], [toon('hwl', hx('ead9bd')), toon('hwl2', hx('dfc9a6')), WOOD, WOODD])
boxes_obj('tv', [(0, 2.15, 1.75, 3.0, .1, 1.78, 0), (0, 2.09, 1.76, 2.86, .02, 1.64, 1), (0, 2.075, 1.33, 2.86, .02, .78, 2)], [DARK, SKYO, HARB])
for k, (c1, c2, no, x, v) in enumerate((('d8432f', 'f2c14a', '1', -.85, .017), ('2f6fb5', 'e9ecee', '2', -.05, .021))): b = f50(f'tvb{k}', c1, c2, no, .05); b.scale = (.05, .003, .05); b.location = (x, 2.045 - k * .012, 1.34 - k * .1); drv(b, 'location', 0, f'{x}+{v}*(frame-203)'); drv(b, 'rotation_euler', 1, f'-.05+.05*sin(frame*.2+{k})')
prim('box', 'tvk', (.95, 2.05, 1.62), (.44, .01, .06), WHITE)
boxes_obj('sof', [(0, -1.7, .32, 3.0, .9, .4, 0), (0, -2.12, .72, 3.0, .22, .8, 0), (-1.5, -1.7, .5, .25, .95, .7, 0), (1.5, -1.7, .5, .25, .95, .7, 0)] + [(-.95 + i * .95, -1.65, .56, .88, .8, .12, 1) for i in range(3)], [toon('sofa', hx('3f7a7a'), mottle=.05), toon('sofc', hx('5a9a94'), mottle=.05)])
for i, (x, kid) in enumerate(((-.95, 0), (0, 1), (.95, 0))): p = still(f'fm{i}', x, -1.62, (-.12, 0, .12)[i], seed=300 + i, sit=True, kid=bool(kid), bag='', shadow=False); p.location.z = .62 - .86 * (.64 if kid else 1); (cheer(f'fm{i}', i * 2) if i < 2 else None)
boxes_obj('hpic', [(-2.2, 2.38, 2.7, .7, .05, .9, 0), (-2.2, 2.34, 2.7, .56, .03, .76, 1), (2.3, 2.38, 2.9, .06, .05, .9, 0)], [WOODD, REDT]); text('hfu', '福', (-2.2, 2.31, 2.7), .5, GOLD); prim('cyl', 'hpt', (2.35, 1.9, .3), (.26, .26, .3), WHITE, seg=14); [prim('sph', f'hpl{i}', (2.35 + .22 * math.cos(i * 1.3), 1.9 + .2 * math.sin(i * 1.3), .95 + .16 * (i % 4)), (.25, .22, .24), (GRS2, GRS)[i % 2], seg=8) for i in range(9)]
shot('Q5b', 203, 230, (.55, -5.1, 2.35), (0, 1.5, 1.42), (.3, -4.6, 2.3), (0, 1.5, 1.45), 25); setclose(A_, b0)
# --- F: Lunar New Year flower market
A_, b0 = begin('FLW', (3000, 0, 0)); prim('plane', 'fg', (0, 10, 0), (14, 40, 1), PAVE, coll=GROUND); PK = [toon('pk%d' % i, hx(c), mottle=.03) for i, c in enumerate(('f28fb0', 'f7b6c9', 'e8638f'))]; KUM = toon('kum', hx('f39a2a'), mottle=.03); NARL = toon('narl', hx('5fa860'))
def peach(nm, x, y, h=2.6, seed=1):
    rr = random.Random(seed); prim('frustum', nm + 'pt', (x, y, .25), (.3, .3, .25), toon('ptb', hx('3f6fa8')), rot=(math.pi, 0, 0), seg=14); n = 0; rod(nm + 't', (x, y, .4), (x, y, h * .5), .05, WOODD, seg=6)
    for i in range(9):
        a = i * 2.4; L = h * .5 * rr.uniform(.75, 1.1); z0 = h * (.28 + .03 * i); e = (x + math.cos(a) * L * .55, y + math.sin(a) * L * .55, z0 + L); rod(f'{nm}r{i}', (x, y, z0), e, .022, WOODD, seg=5)
        for k in range(8): t = .3 + .7 * k / 7; prim('ico', f'{nm}f{n}', (x + (e[0] - x) * t + rr.uniform(-.07, .07), y + (e[1] - y) * t + rr.uniform(-.07, .07), z0 + L * t + rr.uniform(-.05, .05)), (rr.uniform(.07, .115),) * 3, PK[n % 3], coll=NOINK); n += 1
def kumquat(nm, x, y, s=1.0):
    prim('frustum', nm + 'p', (x, y, .22 * s), (.27 * s, .27 * s, .22 * s), RED, rot=(math.pi, 0, 0), seg=14); prim('cone', nm + 'c', (x, y, 1.05 * s), (.46 * s, .46 * s, .66 * s), GREEN, seg=14)
    for i in range(24): t = i / 24; a = i * 2.4; r_ = .46 * (1 - t) * s; prim('sph', f'{nm}k{i}', (x + r_ * math.cos(a), y + r_ * math.sin(a), (.46 + t * 1.15) * s), (.06 * s,) * 3, KUM, seg=8)
for i in range(6):
    for s_ in (-1, 1):
        y = 1 + i * 4.4; x = s_ * 4.3; cn = ('c8443a', '3f7a9a', 'd9a441')[(i + (s_ > 0)) % 3]; boxes_obj(f'fs{i}{s_}', [(x, y, .42, 1.5, 3.6, .84, 0), (x, y, 2.95, 2.5, 4.1, .12, 1), (x - s_ * 1.2, y, 2.75, .06, 4.1, .34, 2)] + [(x + dx, y + dy, 1.5, .08, .08, 3.0, 3) for dx in (-1.1, 1.1) for dy in (-1.9, 1.9)], [toon('fst', hx('9a5a3a')), toon('fcn' + cn, hx(cn)), CREAM, STEELW])
        nm = ('桃花', '水仙', '年桔', '蘭花', '揮春', '風車')[(i * 2 + (s_ > 0)) % 6]; t = text(f'fst{i}{s_}', nm, (x - s_ * 1.26, y, 2.75), .34, REDT, rot=(math.pi / 2, 0, -s_ * math.pi / 2)); prim('sph', f'fsl{i}{s_}', (x - s_ * .6, y, 2.6), (.14, .14, .14), LITW, coll=NOINK, seg=10)
        for k in range(9):
            px, py = x - s_ * (.15 + .4 * (k % 2)), y - 1.5 + k * .37; w = (i * 2 + (s_ > 0) + k // 3) % 3
            if w == 0: prim('cyl', f'fp{i}{s_}{k}', (px, py, .95), (.13, .13, .11), WHITE, seg=10); [rod(f'fl{i}{s_}{k}{j}', (px, py, 1.0), (px + .1 * math.cos(j * 1.6), py + .1 * math.sin(j * 1.6), 1.42), .014, NARL) for j in range(4)]; [prim('ico', f'fw{i}{s_}{k}{j}', (px + .11 * math.cos(j * 1.6), py + .11 * math.sin(j * 1.6), 1.45), (.06,) * 3, (WHITE, YEL)[j % 2]) for j in range(4)]
            elif w == 1: prim('cyl', f'fp{i}{s_}{k}', (px, py, .95), (.12, .12, .11), toon('ptb', hx('3f6fa8')), seg=10); [prim('ico', f'fw{i}{s_}{k}{j}', (px + .09 * math.cos(j), py + .09 * math.sin(j), 1.15 + .09 * j), (.075,) * 3, (PK[2], toon('orch', hx('b65fc0')), PK[0])[(i + j) % 3]) for j in range(5)]
            else: prim('cyl', f'fp{i}{s_}{k}', (px, py, .93), (.11, .11, .09), RED, seg=10); prim('sph', f'fq{i}{s_}{k}', (px, py, 1.17), (.17, .17, .19), GREEN, seg=10); [prim('sph', f'fw{i}{s_}{k}{j}', (px + .16 * math.cos(j * 1.05), py + .16 * math.sin(j * 1.05), 1.1 + .05 * (j % 4)), (.04,) * 3, KUM, seg=6) for j in range(7)]
        still(f'fv{i}{s_}', x + s_ * .95, y + .3, s_ * math.pi / 2, seed=330 + i * 2 + (s_ > 0), bag='', face=True, shadow=False)
for i, (x, y) in enumerate(((-1.75, -1.7), (1.8, -1.2), (-2.6, 5.6), (2.6, 7.8), (-2.6, 12), (2.6, 14))): peach(f'pe{i}', x, y, 2.7 + .2 * (i % 2), 7 + i)
for i, (x, y) in enumerate(((-1.15, -2.7), (1.2, -2.5), (2.4, 3.2), (-2.4, 3.4), (-2.3, 9.4), (2.4, 11))): kumquat(f'kq{i}', x, y, 1.0)
for i in range(4): boxes_obj(f'far{i}', [(-3.2, 3 + i * 7, 2.6, .16, .16, 5.2, 0), (3.2, 3 + i * 7, 2.6, .16, .16, 5.2, 0)], [RED]) if i == 0 else None; [prim('sph', f'fln{i}{j}', (-2.8 + j * 1.12, 3 + i * 7, 4.35 - .2 * (1 - ((j - 2.5) / 2.5) ** 2)), (.27, .27, .23), toon('lntr', hx('dd3b2c'), mottle=.03), seg=12) for j in range(6)]; rod(f'flw{i}', (-3.3, 3 + i * 7, 4.65), (3.3, 3 + i * 7, 4.65), .02, DARK)
prim('box', 'fsg', (0, 2.9, 5.35), (3.5, .12, .62), RED); text('fsgt', '年宵市場', (0, 2.75, 5.52), .62, YEL)['same_idx'] = 'fsg'; text('fsgu', 'LUNAR NEW YEAR FAIR', (0, 2.75, 5.0), .30, BOARDW)['same_idx'] = 'fsg'
for i in range(16): p = wy(f'fc{i}', 740 + i, -1.65 + (i % 5) * .82, i * 1.35, .75, -1, 22, kid=(i % 6 == 3), d=(-1, 1)[i % 2], card=None)
for i in range(3):   # shoppers carrying peach branches home
    nm = f'fh{i}'; p = walkto(nm, (-.9, .3, 1.2)[i], 6 + i * 1.6, (-1.1, .2, 1.4)[i], 0 + i * 1.6, 231, 320, seed=370 + i, bag='', face=True); reach(nm, 1, .9, 1.4); e = bpy.data.objects[nm + '_el1']; q_ = set(bpy.data.objects[:]); rod(nm + 'st', (0, .02, -.2), (.06, .5, -.95), .018, WOODD, seg=5); [prim('ico', f'{nm}bl{j}', (.05 * math.sin(j * 2), .22 + j * .035, -.5 - j * .055), (.055,) * 3, PK[j % 3]) for j in range(10)]; adopt(q_, e)
for i in range(8): tower(f'ftw{i}', -46 + i * 13, 62 + (i % 2) * 10, 11, 10, 30 + (i * 17) % 34, TC[i % 5], (GL2, GL3)[i % 2], 0, 12)
shot('Q6', 231, 266, (.2, -8.0, 1.7), (0, 6, 2.6), (.1, -7.0, 1.7), (0, 6, 2.7), 24)
shot('Q7', 267, END, (0, -8.4, 3.0), (0, 6, 2.2), (0, -7.4, 3.1), (0, 6, 2.4), 23); setclose(A_, b0)
cut()
for o in LITOBS: drv(o, 'hide_render', None, '0 if frame>=231 else 1')
# ---------------- 15 fps plate: person gait drivers were written for frame/30 ----------------
nd = 0
for ob in bpy.data.objects:
    ad = ob.animation_data
    if not ad: continue
    for fc in ad.drivers:
        e = fc.driver.expression
        if 'frame/30' in e: fc.driver.expression = e.replace('frame/30', 'frame/15'); nd += 1
print('DRIVERS', nd)
sc.frame_end = 303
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

sc.frame_end = 303
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

