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
PTS = {"n5000":[[-0.489,0.18],[-0.489,0.16],[-0.489,0.141],[-0.494,0.131],[-0.489,0.121],[-0.494,0.111],[-0.489,0.101],[-0.494,0.092],[-0.489,0.082],[-0.494,0.072],[-0.489,0.062],[-0.494,0.052],[-0.489,0.043],[-0.489,0.023],[-0.489,-0.114],[-0.494,-0.124],[-0.489,-0.134],[-0.494,-0.144],[-0.489,-0.153],[-0.472,0.19],[-0.477,0.18],[-0.466,0.18],[-0.483,0.17],[-0.472,0.17],[-0.477,0.16],[-0.466,0.16],[-0.483,0.15],[-0.472,0.15],[-0.477,0.141],[-0.466,0.141],[-0.483,0.131],[-0.472,0.131],[-0.477,0.121],[-0.466,0.121],[-0.483,0.111],[-0.472,0.111],[-0.477,0.101],[-0.466,0.101],[-0.483,0.092],[-0.472,0.092],[-0.477,0.082],[-0.466,0.082],[-0.483,0.072],[-0.472,0.072],[-0.477,0.062],[-0.466,0.062],[-0.483,0.052],[-0.472,0.052],[-0.477,0.043],[-0.466,0.043],[-0.483,0.033],[-0.472,0.033],[-0.477,0.023],[-0.466,0.023],[-0.483,0.013],[-0.472,0.013],[-0.472,-0.104],[-0.477,-0.114],[-0.466,-0.114],[-0.483,-0.124],[-0.472,-0.124],[-0.477,-0.134],[-0.466,-0.134],[-0.483,-0.144],[-0.472,-0.144],[-0.477,-0.153],[-0.466,-0.153],[-0.483,-0.163],[-0.472,-0.163],[-0.466,-0.173],[-0.461,0.19],[-0.449,0.19],[-0.438,0.19],[-0.455,0.18],[-0.444,0.18],[-0.461,0.17],[-0.449,0.17],[-0.438,0.17],[-0.455,0.16],[-0.444,0.16],[-0.461,0.15],[-0.449,0.15],[-0.438,0.15],[-0.455,0.141],[-0.461,0.131],[-0.455,0.121],[-0.461,0.111],[-0.455,0.101],[-0.461,0.092],[-0.455,0.082],[-0.461,0.072],[-0.455,0.062],[-0.461,0.052],[-0.449,0.052],[-0.438,0.052],[-0.455,0.043],[-0.444,0.043],[-0.461,0.033],[-0.449,0.033],[-0.438,0.033],[-0.455,0.023],[-0.444,0.023],[-0.461,0.013],[-0.449,0.013],[-0.438,0.013],[-0.455,-0.114],[-0.461,-0.124],[-0.449,-0.124],[-0.455,-0.134],[-0.444,-0.134],[-0.461,-0.144],[-0.449,-0.144],[-0.438,-0.144],[-0.455,-0.153],[-0.444,-0.153],[-0.461,-0.163],[-0.449,-0.163],[-0.438,-0.163],[-0.455,-0.173],[-0.444,-0.173],[-0.449,-0.183],[-0.438,-0.183],[-0.427,0.19],[-0.416,0.19],[-0.432,0.18],[-0.421,0.18],[-0.427,0.17],[-0.416,0.17],[-0.432,0.16],[-0.421,0.16],[-0.427,0.15],[-0.416,0.15],[-0.432,0.062],[-0.421,0.062],[-0.427,0.052],[-0.416,0.052],[-0.432,0.043],[-0.421,0.043],[-0.427,0.033],[-0.416,0.033],[-0.432,0.023],[-0.421,0.023],[-0.427,0.013],[-0.416,0.013],[-0.432,-0.134],[-0.427,-0.144],[-0.416,-0.144],[-0.432,-0.153],[-0.421,-0.153],[-0.427,-0.163],[-0.416,-0.163],[-0.432,-0.173],[-0.421,-0.173],[-0.427,-0.183],[-0.416,-0.183],[-0.421,-0.193],[-0.404,0.19],[-0.393,0.19],[-0.41,0.18],[-0.399,0.18],[-0.404,0.17],[-0.393,0.17],[-0.41,0.16],[-0.399,0.16],[-0.404,0.15],[-0.393,0.15],[-0.41,0.062],[-0.399,0.062],[-0.404,0.052],[-0.393,0.052],[-0.41,0.043],[-0.399,0.043],[-0.404,0.033],[-0.393,0.033],[-0.41,0.023],[-0.399,0.023],[-0.404,0.013],[-0.393,0.013],[-0.404,-0.144],[-0.393,-0.144],[-0.41,-0.153],[-0.399,-0.153],[-0.404,-0.163],[-0.393,-0.163],[-0.41,-0.173],[-0.399,-0.173],[-0.404,-0.183],[-0.393,-0.183],[-0.41,-0.193],[-0.399,-0.193],[-0.382,0.19],[-0.37,0.19],[-0.387,0.18],[-0.376,0.18],[-0.365,0.18],[-0.382,0.17],[-0.37,0.17],[-0.387,0.16],[-0.376,0.16],[-0.365,0.16],[-0.382,0.15],[-0.37,0.15],[-0.387,0.062],[-0.376,0.062],[-0.365,0.062],[-0.382,0.052],[-0.37,0.052],[-0.387,0.043],[-0.376,0.043],[-0.365,0.043],[-0.382,0.033],[-0.37,0.033],[-0.387,0.023],[-0.376,0.023],[-0.365,0.023],[-0.382,0.013],[-0.37,0.013],[-0.365,-0.134],[-0.382,-0.144],[-0.37,-0.144],[-0.387,-0.153],[-0.376,-0.153],[-0.365,-0.153],[-0.382,-0.163],[-0.37,-0.163],[-0.387,-0.173],[-0.376,-0.173],[-0.365,-0.173],[-0.382,-0.183],[-0.37,-0.183],[-0.387,-0.193],[-0.376,-0.193],[-0.359,0.19],[-0.354,0.18],[-0.342,0.18],[-0.359,0.17],[-0.348,0.17],[-0.354,0.16],[-0.342,0.16],[-0.359,0.15],[-0.348,0.15],[-0.354,0.141],[-0.342,0.141],[-0.359,0.052],[-0.348,0.052],[-0.354,0.043],[-0.342,0.043],[-0.359,0.033],[-0.348,0.033],[-0.354,0.023],[-0.342,0.023],[-0.359,0.013],[-0.348,0.013],[-0.354,0.003],[-0.342,0.003],[-0.348,-0.006],[-0.342,-0.016],[-0.342,-0.114],[-0.348,-0.124],[-0.354,-0.134],[-0.342,-0.134],[-0.359,-0.144],[-0.348,-0.144],[-0.354,-0.153],[-0.342,-0.153],[-0.359,-0.163],[-0.348,-0.163],[-0.354,-0.173],[-0.342,-0.173],[-0.359,-0.183],[-0.348,-0.183],[-0.331,0.18],[-0.32,0.18],[-0.337,0.17],[-0.325,0.17],[-0.314,0.17],[-0.331,0.16],[-0.32,0.16],[-0.337,0.15],[-0.325,0.15],[-0.314,0.15],[-0.331,0.141],[-0.32,0.141],[-0.331,0.043],[-0.337,0.033],[-0.325,0.033],[-0.314,0.033],[-0.331,0.023],[-0.32,0.023],[-0.337,0.013],[-0.325,0.013],[-0.314,0.013],[-0.331,0.003],[-0.32,0.003],[-0.337,-0.006],[-0.325,-0.006],[-0.314,-0.006],[-0.331,-0.016],[-0.32,-0.016],[-0.337,-0.026],[-0.325,-0.026],[-0.314,-0.026],[-0.331,-0.036],[-0.32,-0.036],[-0.325,-0.046],[-0.314,-0.046],[-0.331,-0.055],[-0.32,-0.055],[-0.325,-0.065],[-0.314,-0.065],[-0.331,-0.075],[-0.32,-0.075],[-0.325,-0.085],[-0.314,-0.085],[-0.331,-0.095],[-0.32,-0.095],[-0.337,-0.104],[-0.325,-0.104],[-0.314,-0.104],[-0.331,-0.114],[-0.32,-0.114],[-0.337,-0.124],[-0.325,-0.124],[-0.314,-0.124],[-0.331,-0.134],[-0.32,-0.134],[-0.337,-0.144],[-0.325,-0.144],[-0.314,-0.144],[-0.331,-0.153],[-0.32,-0.153],[-0.337,-0.163],[-0.325,-0.163],[-0.308,0.18],[-0.303,0.17],[-0.308,0.16],[-0.303,0.15],[-0.308,0.141],[-0.308,0.023],[-0.303,0.013],[-0.308,0.003],[-0.297,0.003],[-0.303,-0.006],[-0.308,-0.016],[-0.297,-0.016],[-0.303,-0.026],[-0.292,-0.026],[-0.308,-0.036],[-0.297,-0.036],[-0.303,-0.046],[-0.292,-0.046],[-0.308,-0.055],[-0.297,-0.055],[-0.303,-0.065],[-0.292,-0.065],[-0.308,-0.075],[-0.297,-0.075],[-0.303,-0.085],[-0.292,-0.085],[-0.308,-0.095],[-0.297,-0.095],[-0.303,-0.104],[-0.292,-0.104],[-0.308,-0.114],[-0.297,-0.114],[-0.303,-0.124],[-0.308,-0.134],[-0.286,-0.036],[-0.286,-0.055],[-0.286,-0.075],[-0.286,-0.095],[-0.241,0.082],[-0.241,0.062],[-0.247,0.052],[-0.241,0.043],[-0.247,0.033],[-0.241,0.023],[-0.247,0.013],[-0.241,0.003],[-0.247,-0.006],[-0.241,-0.016],[-0.247,-0.026],[-0.241,-0.036],[-0.247,-0.046],[-0.241,-0.055],[-0.247,-0.065],[-0.241,-0.075],[-0.241,-0.095],[-0.213,0.15],[-0.218,0.141],[-0.213,0.131],[-0.218,0.121],[-0.224,0.111],[-0.213,0.111],[-0.23,0.101],[-0.218,0.101],[-0.235,0.092],[-0.224,0.092],[-0.213,0.092],[-0.23,0.082],[-0.218,0.082],[-0.235,0.072],[-0.224,0.072],[-0.213,0.072],[-0.23,0.062],[-0.218,0.062],[-0.235,0.052],[-0.224,0.052],[-0.213,0.052],[-0.23,0.043],[-0.218,0.043],[-0.235,0.033],[-0.224,0.033],[-0.213,0.033],[-0.23,0.023],[-0.218,0.023],[-0.235,0.013],[-0.224,0.013],[-0.213,0.013],[-0.23,0.003],[-0.218,0.003],[-0.235,-0.006],[-0.224,-0.006],[-0.213,-0.006],[-0.23,-0.016],[-0.218,-0.016],[-0.235,-0.026],[-0.224,-0.026],[-0.213,-0.026],[-0.23,-0.036],[-0.218,-0.036],[-0.235,-0.046],[-0.224,-0.046],[-0.213,-0.046],[-0.23,-0.055],[-0.218,-0.055],[-0.235,-0.065],[-0.224,-0.065],[-0.213,-0.065],[-0.23,-0.075],[-0.218,-0.075],[-0.235,-0.085],[-0.224,-0.085],[-0.213,-0.085],[-0.23,-0.095],[-0.218,-0.095],[-0.235,-0.104],[-0.224,-0.104],[-0.213,-0.104],[-0.23,-0.114],[-0.218,-0.114],[-0.224,-0.124],[-0.213,-0.124],[-0.23,-0.134],[-0.218,-0.134],[-0.224,-0.144],[-0.213,-0.144],[-0.218,-0.153],[-0.19,0.17],[-0.196,0.16],[-0.201,0.15],[-0.19,0.15],[-0.207,0.141],[-0.196,0.141],[-0.201,0.131],[-0.19,0.131],[-0.207,0.121],[-0.196,0.121],[-0.201,0.111],[-0.19,0.111],[-0.207,0.101],[-0.196,0.101],[-0.201,0.092],[-0.19,0.092],[-0.207,0.082],[-0.196,0.082],[-0.201,0.072],[-0.207,0.062],[-0.201,0.052],[-0.207,0.043],[-0.201,0.033],[-0.207,0.023],[-0.207,0.003],[-0.207,-0.016],[-0.207,-0.036],[-0.201,-0.046],[-0.207,-0.055],[-0.201,-0.065],[-0.207,-0.075],[-0.196,-0.075],[-0.201,-0.085],[-0.19,-0.085],[-0.207,-0.095],[-0.196,-0.095],[-0.201,-0.104],[-0.19,-0.104],[-0.207,-0.114],[-0.196,-0.114],[-0.201,-0.124],[-0.19,-0.124],[-0.207,-0.134],[-0.196,-0.134],[-0.201,-0.144],[-0.19,-0.144],[-0.207,-0.153],[-0.196,-0.153],[-0.201,-0.163],[-0.19,-0.163],[-0.196,-0.173],[-0.173,0.18],[-0.179,0.17],[-0.168,0.17],[-0.185,0.16],[-0.173,0.16],[-0.179,0.15],[-0.168,0.15],[-0.185,0.141],[-0.173,0.141],[-0.179,0.131],[-0.185,0.121],[-0.185,-0.114],[-0.179,-0.124],[-0.185,-0.134],[-0.173,-0.134],[-0.179,-0.144],[-0.168,-0.144],[-0.185,-0.153],[-0.173,-0.153],[-0.179,-0.163],[-0.168,-0.163],[-0.185,-0.173],[-0.173,-0.173],[-0.179,-0.183],[-0.168,-0.183],[-0.156,0.19],[-0.145,0.19],[-0.162,0.18],[-0.151,0.18],[-0.14,0.18],[-0.156,0.17],[-0.145,0.17],[-0.162,0.16],[-0.151,0.16],[-0.14,0.16],[-0.156,0.15],[-0.162,-0.134],[-0.156,-0.144],[-0.145,-0.144],[-0.162,-0.153],[-0.151,-0.153],[-0.14,-0.153],[-0.156,-0.163],[-0.145,-0.163],[-0.162,-0.173],[-0.151,-0.173],[-0.14,-0.173],[-0.156,-0.183],[-0.145,-0.183],[-0.151,-0.193],[-0.14,-0.193],[-0.134,0.19],[-0.123,0.19],[-0.128,0.18],[-0.117,0.18],[-0.134,0.17],[-0.123,0.17],[-0.128,0.16],[-0.117,0.16],[-0.134,-0.144],[-0.123,-0.144],[-0.128,-0.153],[-0.117,-0.153],[-0.134,-0.163],[-0.123,-0.163],[-0.128,-0.173],[-0.117,-0.173],[-0.134,-0.183],[-0.123,-0.183],[-0.128,-0.193],[-0.117,-0.193],[-0.111,0.19],[-0.106,0.18],[-0.094,0.18],[-0.111,0.17],[-0.1,0.17],[-0.089,0.17],[-0.106,0.16],[-0.094,0.16],[-0.111,0.15],[-0.1,0.15],[-0.089,0.15],[-0.106,0.141],[-0.094,0.141],[-0.1,0.131],[-0.089,0.131],[-0.094,0.121],[-0.089,0.111],[-0.089,-0.104],[-0.094,-0.114],[-0.1,-0.124],[-0.089,-0.124],[-0.106,-0.134],[-0.094,-0.134],[-0.111,-0.144],[-0.1,-0.144],[-0.089,-0.144],[-0.106,-0.153],[-0.094,-0.153],[-0.111,-0.163],[-0.1,-0.163],[-0.089,-0.163],[-0.106,-0.173],[-0.094,-0.173],[-0.111,-0.183],[-0.1,-0.183],[-0.089,-0.183],[-0.083,0.16],[-0.072,0.16],[-0.078,0.15],[-0.066,0.15],[-0.083,0.141],[-0.072,0.141],[-0.078,0.131],[-0.066,0.131],[-0.083,0.121],[-0.072,0.121],[-0.078,0.111],[-0.066,0.111],[-0.083,0.101],[-0.072,0.101],[-0.078,0.092],[-0.066,0.092],[-0.083,0.082],[-0.072,0.082],[-0.078,0.072],[-0.066,0.072],[-0.072,0.062],[-0.078,0.052],[-0.066,0.052],[-0.072,0.043],[-0.066,0.033],[-0.072,0.023],[-0.066,0.013],[-0.072,0.003],[-0.066,-0.006],[-0.072,-0.016],[-0.066,-0.026],[-0.072,-0.036],[-0.078,-0.046],[-0.066,-0.046],[-0.072,-0.055],[-0.078,-0.065],[-0.066,-0.065],[-0.072,-0.075],[-0.078,-0.085],[-0.066,-0.085],[-0.083,-0.095],[-0.072,-0.095],[-0.078,-0.104],[-0.066,-0.104],[-0.083,-0.114],[-0.072,-0.114],[-0.078,-0.124],[-0.066,-0.124],[-0.083,-0.134],[-0.072,-0.134],[-0.078,-0.144],[-0.066,-0.144],[-0.083,-0.153],[-0.072,-0.153],[-0.078,-0.163],[-0.066,-0.163],[-0.083,-0.173],[-0.061,0.141],[-0.055,0.131],[-0.061,0.121],[-0.055,0.111],[-0.061,0.101],[-0.049,0.101],[-0.055,0.092],[-0.044,0.092],[-0.061,0.082],[-0.049,0.082],[-0.038,0.082],[-0.055,0.072],[-0.044,0.072],[-0.061,0.062],[-0.049,0.062],[-0.038,0.062],[-0.055,0.052],[-0.044,0.052],[-0.061,0.043],[-0.049,0.043],[-0.038,0.043],[-0.055,0.033],[-0.044,0.033],[-0.061,0.023],[-0.049,0.023],[-0.038,0.023],[-0.055,0.013],[-0.044,0.013],[-0.061,0.003],[-0.049,0.003],[-0.038,0.003],[-0.055,-0.006],[-0.044,-0.006],[-0.061,-0.016],[-0.049,-0.016],[-0.038,-0.016],[-0.055,-0.026],[-0.044,-0.026],[-0.061,-0.036],[-0.049,-0.036],[-0.038,-0.036],[-0.055,-0.046],[-0.044,-0.046],[-0.061,-0.055],[-0.049,-0.055],[-0.038,-0.055],[-0.055,-0.065],[-0.044,-0.065],[-0.061,-0.075],[-0.049,-0.075],[-0.038,-0.075],[-0.055,-0.085],[-0.044,-0.085],[-0.061,-0.095],[-0.049,-0.095],[-0.038,-0.095],[-0.055,-0.104],[-0.044,-0.104],[-0.061,-0.114],[-0.049,-0.114],[-0.055,-0.124],[-0.061,-0.134],[-0.055,-0.144],[-0.061,-0.153],[-0.032,0.052],[-0.032,0.033],[-0.032,0.013],[-0.032,-0.006],[-0.032,-0.026],[-0.032,-0.046],[-0.032,-0.065],[0.035,0.111],[0.029,0.101],[0.035,0.092],[0.029,0.082],[0.024,0.072],[0.035,0.072],[0.018,0.062],[0.029,0.062],[0.024,0.052],[0.035,0.052],[0.018,0.043],[0.029,0.043],[0.024,0.033],[0.035,0.033],[0.018,0.023],[0.029,0.023],[0.013,0.013],[0.024,0.013],[0.035,0.013],[0.018,0.003],[0.029,0.003],[0.013,-0.006],[0.024,-0.006],[0.035,-0.006],[0.018,-0.016],[0.029,-0.016],[0.013,-0.026],[0.024,-0.026],[0.035,-0.026],[0.018,-0.036],[0.029,-0.036],[0.024,-0.046],[0.035,-0.046],[0.018,-0.055],[0.029,-0.055],[0.024,-0.065],[0.035,-0.065],[0.018,-0.075],[0.029,-0.075],[0.024,-0.085],[0.035,-0.085],[0.029,-0.095],[0.024,-0.104],[0.035,-0.104],[0.029,-0.114],[0.035,-0.124],[0.058,0.15],[0.052,0.141],[0.046,0.131],[0.058,0.131],[0.041,0.121],[0.052,0.121],[0.046,0.111],[0.058,0.111],[0.041,0.101],[0.052,0.101],[0.046,0.092],[0.058,0.092],[0.041,0.082],[0.052,0.082],[0.046,0.072],[0.058,0.072],[0.041,0.062],[0.052,0.062],[0.046,0.052],[0.058,0.052],[0.041,0.043],[0.052,0.043],[0.046,0.033],[0.058,0.033],[0.041,0.023],[0.052,0.023],[0.046,0.013],[0.058,0.013],[0.041,0.003],[0.052,0.003],[0.046,-0.006],[0.058,-0.006],[0.041,-0.016],[0.052,-0.016],[0.046,-0.026],[0.058,-0.026],[0.041,-0.036],[0.052,-0.036],[0.046,-0.046],[0.058,-0.046],[0.041,-0.055],[0.052,-0.055],[0.046,-0.065],[0.058,-0.065],[0.041,-0.075],[0.052,-0.075],[0.046,-0.085],[0.058,-0.085],[0.041,-0.095],[0.052,-0.095],[0.046,-0.104],[0.058,-0.104],[0.041,-0.114],[0.052,-0.114],[0.046,-0.124],[0.058,-0.124],[0.041,-0.134],[0.052,-0.134],[0.046,-0.144],[0.058,-0.144],[0.052,-0.153],[0.058,-0.163],[0.086,0.18],[0.069,0.17],[0.08,0.17],[0.063,0.16],[0.075,0.16],[0.086,0.16],[0.069,0.15],[0.08,0.15],[0.063,0.141],[0.075,0.141],[0.086,0.141],[0.069,0.131],[0.08,0.131],[0.063,0.121],[0.075,0.121],[0.086,0.121],[0.069,0.111],[0.08,0.111],[0.063,0.101],[0.075,0.101],[0.069,0.092],[0.063,0.082],[0.069,0.072],[0.063,0.062],[0.063,0.043],[0.063,-0.055],[0.063,-0.075],[0.069,-0.085],[0.063,-0.095],[0.075,-0.095],[0.069,-0.104],[0.08,-0.104],[0.063,-0.114],[0.075,-0.114],[0.086,-0.114],[0.069,-0.124],[0.08,-0.124],[0.063,-0.134],[0.075,-0.134],[0.086,-0.134],[0.069,-0.144],[0.08,-0.144],[0.063,-0.153],[0.075,-0.153],[0.086,-0.153],[0.069,-0.163],[0.08,-0.163],[0.075,-0.173],[0.086,-0.173],[0.08,-0.183],[0.103,0.19],[0.097,0.18],[0.108,0.18],[0.091,0.17],[0.103,0.17],[0.097,0.16],[0.108,0.16],[0.091,0.15],[0.103,0.15],[0.097,0.141],[0.091,0.131],[0.091,-0.124],[0.097,-0.134],[0.091,-0.144],[0.103,-0.144],[0.097,-0.153],[0.108,-0.153],[0.091,-0.163],[0.103,-0.163],[0.097,-0.173],[0.108,-0.173],[0.091,-0.183],[0.103,-0.183],[0.108,-0.193],[0.114,0.19],[0.125,0.19],[0.137,0.19],[0.12,0.18],[0.131,0.18],[0.114,0.17],[0.125,0.17],[0.137,0.17],[0.12,0.16],[0.131,0.16],[0.114,0.15],[0.114,-0.144],[0.125,-0.144],[0.137,-0.144],[0.12,-0.153],[0.131,-0.153],[0.114,-0.163],[0.125,-0.163],[0.137,-0.163],[0.12,-0.173],[0.131,-0.173],[0.114,-0.183],[0.125,-0.183],[0.137,-0.183],[0.12,-0.193],[0.131,-0.193],[0.148,0.19],[0.142,0.18],[0.153,0.18],[0.148,0.17],[0.159,0.17],[0.142,0.16],[0.153,0.16],[0.148,0.15],[0.159,0.15],[0.153,-0.134],[0.148,-0.144],[0.159,-0.144],[0.142,-0.153],[0.153,-0.153],[0.148,-0.163],[0.159,-0.163],[0.142,-0.173],[0.153,-0.173],[0.148,-0.183],[0.159,-0.183],[0.142,-0.193],[0.153,-0.193],[0.165,0.18],[0.17,0.17],[0.182,0.17],[0.165,0.16],[0.176,0.16],[0.187,0.16],[0.17,0.15],[0.182,0.15],[0.165,0.141],[0.176,0.141],[0.187,0.141],[0.17,0.131],[0.182,0.131],[0.176,0.121],[0.187,0.121],[0.182,0.111],[0.176,0.101],[0.187,0.101],[0.182,0.092],[0.187,0.082],[0.182,0.072],[0.187,0.062],[0.187,0.043],[0.187,0.023],[0.187,-0.036],[0.187,-0.055],[0.187,-0.075],[0.182,-0.085],[0.187,-0.095],[0.182,-0.104],[0.176,-0.114],[0.187,-0.114],[0.17,-0.124],[0.182,-0.124],[0.165,-0.134],[0.176,-0.134],[0.187,-0.134],[0.17,-0.144],[0.182,-0.144],[0.165,-0.153],[0.176,-0.153],[0.187,-0.153],[0.17,-0.163],[0.182,-0.163],[0.165,-0.173],[0.176,-0.173],[0.187,-0.173],[0.17,-0.183],[0.193,0.15],[0.198,0.141],[0.193,0.131],[0.204,0.131],[0.198,0.121],[0.21,0.121],[0.193,0.111],[0.204,0.111],[0.198,0.101],[0.21,0.101],[0.193,0.092],[0.204,0.092],[0.198,0.082],[0.21,0.082],[0.193,0.072],[0.204,0.072],[0.198,0.062],[0.21,0.062],[0.193,0.052],[0.204,0.052],[0.198,0.043],[0.21,0.043],[0.193,0.033],[0.204,0.033],[0.198,0.023],[0.21,0.023],[0.193,0.013],[0.204,0.013],[0.198,0.003],[0.21,0.003],[0.193,-0.006],[0.204,-0.006],[0.198,-0.016],[0.21,-0.016],[0.193,-0.026],[0.204,-0.026],[0.198,-0.036],[0.21,-0.036],[0.193,-0.046],[0.204,-0.046],[0.198,-0.055],[0.21,-0.055],[0.193,-0.065],[0.204,-0.065],[0.198,-0.075],[0.21,-0.075],[0.193,-0.085],[0.204,-0.085],[0.198,-0.095],[0.21,-0.095],[0.193,-0.104],[0.204,-0.104],[0.198,-0.114],[0.21,-0.114],[0.193,-0.124],[0.204,-0.124],[0.198,-0.134],[0.21,-0.134],[0.193,-0.144],[0.204,-0.144],[0.198,-0.153],[0.193,-0.163],[0.215,0.111],[0.221,0.101],[0.215,0.092],[0.221,0.082],[0.215,0.072],[0.227,0.072],[0.221,0.062],[0.215,0.052],[0.227,0.052],[0.221,0.043],[0.232,0.043],[0.215,0.033],[0.227,0.033],[0.221,0.023],[0.232,0.023],[0.215,0.013],[0.227,0.013],[0.221,0.003],[0.232,0.003],[0.215,-0.006],[0.227,-0.006],[0.221,-0.016],[0.232,-0.016],[0.215,-0.026],[0.227,-0.026],[0.221,-0.036],[0.232,-0.036],[0.215,-0.046],[0.227,-0.046],[0.221,-0.055],[0.232,-0.055],[0.215,-0.065],[0.227,-0.065],[0.221,-0.075],[0.215,-0.085],[0.227,-0.085],[0.221,-0.095],[0.215,-0.104],[0.221,-0.114],[0.215,-0.124],[0.283,0.052],[0.283,0.033],[0.277,0.023],[0.283,0.013],[0.277,0.003],[0.283,-0.006],[0.277,-0.016],[0.283,-0.026],[0.277,-0.036],[0.283,-0.046],[0.277,-0.055],[0.283,-0.065],[0.283,-0.085],[0.311,0.141],[0.305,0.131],[0.3,0.121],[0.311,0.121],[0.305,0.111],[0.3,0.101],[0.311,0.101],[0.294,0.092],[0.305,0.092],[0.289,0.082],[0.3,0.082],[0.311,0.082],[0.294,0.072],[0.305,0.072],[0.289,0.062],[0.3,0.062],[0.311,0.062],[0.294,0.052],[0.305,0.052],[0.289,0.043],[0.3,0.043],[0.311,0.043],[0.294,0.033],[0.305,0.033],[0.289,0.023],[0.3,0.023],[0.311,0.023],[0.294,0.013],[0.305,0.013],[0.289,0.003],[0.3,0.003],[0.311,0.003],[0.294,-0.006],[0.305,-0.006],[0.289,-0.016],[0.3,-0.016],[0.311,-0.016],[0.294,-0.026],[0.305,-0.026],[0.289,-0.036],[0.3,-0.036],[0.311,-0.036],[0.294,-0.046],[0.305,-0.046],[0.289,-0.055],[0.3,-0.055],[0.311,-0.055],[0.294,-0.065],[0.305,-0.065],[0.289,-0.075],[0.3,-0.075],[0.311,-0.075],[0.294,-0.085],[0.305,-0.085],[0.289,-0.095],[0.3,-0.095],[0.311,-0.095],[0.294,-0.104],[0.305,-0.104],[0.3,-0.114],[0.311,-0.114],[0.294,-0.124],[0.305,-0.124],[0.3,-0.134],[0.311,-0.134],[0.305,-0.144],[0.311,-0.153],[0.322,0.16],[0.334,0.16],[0.317,0.15],[0.328,0.15],[0.322,0.141],[0.334,0.141],[0.317,0.131],[0.328,0.131],[0.322,0.121],[0.334,0.121],[0.317,0.111],[0.328,0.111],[0.322,0.101],[0.334,0.101],[0.317,0.092],[0.328,0.092],[0.322,0.082],[0.334,0.082],[0.317,0.072],[0.328,0.072],[0.322,0.062],[0.317,0.052],[0.328,0.052],[0.322,0.043],[0.317,0.033],[0.322,0.023],[0.317,0.013],[0.322,0.003],[0.317,-0.006],[0.322,-0.016],[0.317,-0.026],[0.322,-0.036],[0.317,-0.046],[0.322,-0.055],[0.317,-0.065],[0.328,-0.065],[0.322,-0.075],[0.334,-0.075],[0.317,-0.085],[0.328,-0.085],[0.322,-0.095],[0.334,-0.095],[0.317,-0.104],[0.328,-0.104],[0.322,-0.114],[0.334,-0.114],[0.317,-0.124],[0.328,-0.124],[0.322,-0.134],[0.334,-0.134],[0.317,-0.144],[0.328,-0.144],[0.322,-0.153],[0.334,-0.153],[0.317,-0.163],[0.328,-0.163],[0.334,-0.173],[0.345,0.18],[0.356,0.18],[0.339,0.17],[0.351,0.17],[0.362,0.17],[0.345,0.16],[0.356,0.16],[0.339,0.15],[0.351,0.15],[0.362,0.15],[0.345,0.141],[0.356,0.141],[0.339,0.131],[0.351,0.131],[0.345,0.121],[0.339,0.111],[0.339,-0.104],[0.345,-0.114],[0.339,-0.124],[0.351,-0.124],[0.345,-0.134],[0.356,-0.134],[0.339,-0.144],[0.351,-0.144],[0.362,-0.144],[0.345,-0.153],[0.356,-0.153],[0.339,-0.163],[0.351,-0.163],[0.362,-0.163],[0.345,-0.173],[0.356,-0.173],[0.351,-0.183],[0.362,-0.183],[0.373,0.19],[0.384,0.19],[0.367,0.18],[0.379,0.18],[0.373,0.17],[0.384,0.17],[0.367,0.16],[0.379,0.16],[0.373,0.15],[0.367,-0.134],[0.373,-0.144],[0.384,-0.144],[0.367,-0.153],[0.379,-0.153],[0.373,-0.163],[0.384,-0.163],[0.367,-0.173],[0.379,-0.173],[0.373,-0.183],[0.384,-0.183],[0.367,-0.193],[0.379,-0.193],[0.396,0.19],[0.407,0.19],[0.39,0.18],[0.401,0.18],[0.396,0.17],[0.407,0.17],[0.39,0.16],[0.401,0.16],[0.396,-0.144],[0.407,-0.144],[0.39,-0.153],[0.401,-0.153],[0.396,-0.163],[0.407,-0.163],[0.39,-0.173],[0.401,-0.173],[0.396,-0.183],[0.407,-0.183],[0.39,-0.193],[0.401,-0.193],[0.418,0.19],[0.413,0.18],[0.424,0.18],[0.435,0.18],[0.418,0.17],[0.429,0.17],[0.413,0.16],[0.424,0.16],[0.435,0.16],[0.418,0.15],[0.429,0.15],[0.424,0.141],[0.435,0.141],[0.429,0.131],[0.435,0.121],[0.435,-0.114],[0.429,-0.124],[0.424,-0.134],[0.435,-0.134],[0.418,-0.144],[0.429,-0.144],[0.413,-0.153],[0.424,-0.153],[0.435,-0.153],[0.418,-0.163],[0.429,-0.163],[0.413,-0.173],[0.424,-0.173],[0.435,-0.173],[0.418,-0.183],[0.429,-0.183],[0.441,0.17],[0.446,0.16],[0.441,0.15],[0.452,0.15],[0.446,0.141],[0.458,0.141],[0.441,0.131],[0.452,0.131],[0.446,0.121],[0.458,0.121],[0.441,0.111],[0.452,0.111],[0.446,0.101],[0.458,0.101],[0.452,0.092],[0.446,0.082],[0.458,0.082],[0.452,0.072],[0.458,0.062],[0.452,0.052],[0.458,0.043],[0.452,0.033],[0.458,0.023],[0.452,0.013],[0.458,0.003],[0.452,-0.006],[0.458,-0.016],[0.452,-0.026],[0.458,-0.036],[0.452,-0.046],[0.458,-0.055],[0.452,-0.065],[0.446,-0.075],[0.458,-0.075],[0.452,-0.085],[0.446,-0.095],[0.458,-0.095],[0.441,-0.104],[0.452,-0.104],[0.446,-0.114],[0.458,-0.114],[0.441,-0.124],[0.452,-0.124],[0.446,-0.134],[0.458,-0.134],[0.441,-0.144],[0.452,-0.144],[0.446,-0.153],[0.458,-0.153],[0.441,-0.163],[0.452,-0.163],[0.446,-0.173],[0.463,0.15],[0.469,0.141],[0.463,0.131],[0.469,0.121],[0.463,0.111],[0.474,0.111],[0.469,0.101],[0.48,0.101],[0.463,0.092],[0.474,0.092],[0.486,0.092],[0.469,0.082],[0.48,0.082],[0.463,0.072],[0.474,0.072],[0.486,0.072],[0.469,0.062],[0.48,0.062],[0.463,0.052],[0.474,0.052],[0.486,0.052],[0.469,0.043],[0.48,0.043],[0.463,0.033],[0.474,0.033],[0.486,0.033],[0.469,0.023],[0.48,0.023],[0.463,0.013],[0.474,0.013],[0.486,0.013],[0.469,0.003],[0.48,0.003],[0.463,-0.006],[0.474,-0.006],[0.486,-0.006],[0.469,-0.016],[0.48,-0.016],[0.463,-0.026],[0.474,-0.026],[0.486,-0.026],[0.469,-0.036],[0.48,-0.036],[0.463,-0.046],[0.474,-0.046],[0.486,-0.046],[0.469,-0.055],[0.48,-0.055],[0.463,-0.065],[0.474,-0.065],[0.486,-0.065],[0.469,-0.075],[0.48,-0.075],[0.463,-0.085],[0.474,-0.085],[0.486,-0.085],[0.469,-0.095],[0.48,-0.095],[0.463,-0.104],[0.474,-0.104],[0.486,-0.104],[0.469,-0.114],[0.48,-0.114],[0.463,-0.124],[0.474,-0.124],[0.469,-0.134],[0.463,-0.144],[0.491,0.062],[0.491,0.043],[0.497,0.033],[0.491,0.023],[0.497,0.013],[0.491,0.003],[0.497,-0.006],[0.491,-0.016],[0.497,-0.026],[0.491,-0.036],[0.497,-0.046],[0.491,-0.055],[0.491,-0.075]],"pm8":[[-0.488,0.177],[-0.488,0.156],[-0.494,0.146],[-0.488,0.135],[-0.488,0.115],[-0.488,-0.073],[-0.494,-0.083],[-0.488,-0.094],[-0.494,-0.104],[-0.488,-0.114],[-0.494,-0.125],[-0.488,-0.135],[-0.494,-0.146],[-0.488,-0.156],[-0.494,-0.167],[-0.488,-0.177],[-0.464,0.198],[-0.482,0.188],[-0.47,0.188],[-0.476,0.177],[-0.464,0.177],[-0.482,0.167],[-0.47,0.167],[-0.476,0.156],[-0.464,0.156],[-0.482,0.146],[-0.47,0.146],[-0.476,0.135],[-0.464,0.135],[-0.482,0.125],[-0.47,0.125],[-0.476,0.115],[-0.464,0.115],[-0.482,0.104],[-0.47,0.104],[-0.476,0.094],[-0.464,0.094],[-0.47,0.083],[-0.464,0.073],[-0.464,-0.031],[-0.47,-0.042],[-0.476,-0.052],[-0.464,-0.052],[-0.482,-0.062],[-0.47,-0.062],[-0.476,-0.073],[-0.464,-0.073],[-0.482,-0.083],[-0.47,-0.083],[-0.476,-0.094],[-0.464,-0.094],[-0.482,-0.104],[-0.47,-0.104],[-0.476,-0.114],[-0.464,-0.114],[-0.482,-0.125],[-0.47,-0.125],[-0.476,-0.135],[-0.464,-0.135],[-0.482,-0.146],[-0.47,-0.146],[-0.476,-0.156],[-0.464,-0.156],[-0.482,-0.167],[-0.47,-0.167],[-0.476,-0.177],[-0.464,-0.177],[-0.482,-0.187],[-0.47,-0.187],[-0.464,-0.198],[-0.44,0.219],[-0.458,0.208],[-0.446,0.208],[-0.452,0.198],[-0.44,0.198],[-0.458,0.188],[-0.446,0.188],[-0.452,0.177],[-0.44,0.177],[-0.458,0.167],[-0.446,0.167],[-0.452,0.156],[-0.44,0.156],[-0.458,0.146],[-0.446,0.146],[-0.452,0.135],[-0.458,0.125],[-0.446,0.125],[-0.452,0.115],[-0.44,0.115],[-0.458,0.104],[-0.446,0.104],[-0.452,0.094],[-0.44,0.094],[-0.458,0.083],[-0.446,0.083],[-0.452,0.073],[-0.44,0.073],[-0.458,0.063],[-0.446,0.063],[-0.452,0.052],[-0.44,0.052],[-0.446,0.042],[-0.452,-0.01],[-0.44,-0.01],[-0.458,-0.021],[-0.446,-0.021],[-0.452,-0.031],[-0.44,-0.031],[-0.458,-0.042],[-0.446,-0.042],[-0.452,-0.052],[-0.44,-0.052],[-0.458,-0.062],[-0.446,-0.062],[-0.452,-0.073],[-0.44,-0.073],[-0.458,-0.083],[-0.446,-0.083],[-0.452,-0.094],[-0.458,-0.104],[-0.452,-0.114],[-0.458,-0.125],[-0.452,-0.135],[-0.458,-0.146],[-0.446,-0.146],[-0.452,-0.156],[-0.44,-0.156],[-0.458,-0.167],[-0.446,-0.167],[-0.452,-0.177],[-0.44,-0.177],[-0.458,-0.187],[-0.446,-0.187],[-0.452,-0.198],[-0.44,-0.198],[-0.458,-0.208],[-0.446,-0.208],[-0.44,-0.219],[-0.422,0.229],[-0.428,0.219],[-0.416,0.219],[-0.434,0.208],[-0.422,0.208],[-0.428,0.198],[-0.416,0.198],[-0.434,0.188],[-0.422,0.188],[-0.428,0.177],[-0.416,0.177],[-0.434,0.167],[-0.434,0.104],[-0.428,0.094],[-0.434,0.083],[-0.422,0.083],[-0.428,0.073],[-0.416,0.073],[-0.434,0.063],[-0.422,0.063],[-0.428,0.052],[-0.416,0.052],[-0.434,0.042],[-0.422,0.042],[-0.428,0.031],[-0.416,0.031],[-0.428,0.01],[-0.416,0.01],[-0.434,0.0],[-0.422,0.0],[-0.428,-0.01],[-0.416,-0.01],[-0.434,-0.021],[-0.422,-0.021],[-0.428,-0.031],[-0.416,-0.031],[-0.434,-0.042],[-0.422,-0.042],[-0.428,-0.052],[-0.434,-0.062],[-0.434,-0.167],[-0.428,-0.177],[-0.416,-0.177],[-0.434,-0.187],[-0.422,-0.187],[-0.428,-0.198],[-0.416,-0.198],[-0.434,-0.208],[-0.422,-0.208],[-0.428,-0.219],[-0.416,-0.219],[-0.422,-0.229],[-0.41,0.229],[-0.398,0.229],[-0.404,0.219],[-0.392,0.219],[-0.41,0.208],[-0.398,0.208],[-0.404,0.198],[-0.392,0.198],[-0.41,0.188],[-0.398,0.188],[-0.41,0.083],[-0.404,0.073],[-0.41,0.063],[-0.398,0.063],[-0.404,0.052],[-0.392,0.052],[-0.41,0.042],[-0.398,0.042],[-0.404,0.031],[-0.392,0.031],[-0.41,0.021],[-0.398,0.021],[-0.404,0.01],[-0.392,0.01],[-0.41,0.0],[-0.398,0.0],[-0.404,-0.01],[-0.392,-0.01],[-0.41,-0.021],[-0.398,-0.021],[-0.404,-0.177],[-0.41,-0.187],[-0.398,-0.187],[-0.404,-0.198],[-0.392,-0.198],[-0.41,-0.208],[-0.398,-0.208],[-0.404,-0.219],[-0.392,-0.219],[-0.41,-0.229],[-0.398,-0.229],[-0.386,0.229],[-0.374,0.229],[-0.38,0.219],[-0.368,0.219],[-0.386,0.208],[-0.374,0.208],[-0.38,0.198],[-0.368,0.198],[-0.386,0.188],[-0.374,0.188],[-0.386,0.063],[-0.38,0.052],[-0.368,0.052],[-0.386,0.042],[-0.374,0.042],[-0.38,0.031],[-0.368,0.031],[-0.386,0.021],[-0.374,0.021],[-0.38,0.01],[-0.368,0.01],[-0.386,0.0],[-0.374,0.0],[-0.368,-0.01],[-0.386,-0.187],[-0.374,-0.187],[-0.38,-0.198],[-0.368,-0.198],[-0.386,-0.208],[-0.374,-0.208],[-0.38,-0.219],[-0.368,-0.219],[-0.386,-0.229],[-0.374,-0.229],[-0.362,0.229],[-0.35,0.229],[-0.338,0.229],[-0.356,0.219],[-0.344,0.219],[-0.362,0.208],[-0.35,0.208],[-0.338,0.208],[-0.356,0.198],[-0.344,0.198],[-0.362,0.188],[-0.35,0.188],[-0.338,0.188],[-0.338,0.083],[-0.356,0.073],[-0.344,0.073],[-0.362,0.063],[-0.35,0.063],[-0.338,0.063],[-0.356,0.052],[-0.344,0.052],[-0.362,0.042],[-0.35,0.042],[-0.338,0.042],[-0.356,0.031],[-0.344,0.031],[-0.362,0.021],[-0.35,0.021],[-0.338,0.021],[-0.356,0.01],[-0.344,0.01],[-0.362,0.0],[-0.35,0.0],[-0.338,0.0],[-0.356,-0.01],[-0.344,-0.01],[-0.362,-0.021],[-0.35,-0.021],[-0.338,-0.021],[-0.344,-0.031],[-0.338,-0.042],[-0.362,-0.187],[-0.35,-0.187],[-0.338,-0.187],[-0.356,-0.198],[-0.344,-0.198],[-0.362,-0.208],[-0.35,-0.208],[-0.338,-0.208],[-0.356,-0.219],[-0.344,-0.219],[-0.362,-0.229],[-0.35,-0.229],[-0.338,-0.229],[-0.332,0.219],[-0.32,0.219],[-0.326,0.208],[-0.314,0.208],[-0.332,0.198],[-0.32,0.198],[-0.326,0.188],[-0.314,0.188],[-0.332,0.177],[-0.32,0.177],[-0.314,0.167],[-0.314,0.104],[-0.332,0.094],[-0.32,0.094],[-0.326,0.083],[-0.314,0.083],[-0.332,0.073],[-0.32,0.073],[-0.326,0.063],[-0.314,0.063],[-0.332,0.052],[-0.32,0.052],[-0.326,0.042],[-0.314,0.042],[-0.332,0.031],[-0.326,0.021],[-0.332,0.01],[-0.32,0.01],[-0.326,0.0],[-0.314,0.0],[-0.332,-0.01],[-0.32,-0.01],[-0.326,-0.021],[-0.314,-0.021],[-0.332,-0.031],[-0.32,-0.031],[-0.326,-0.042],[-0.314,-0.042],[-0.332,-0.052],[-0.32,-0.052],[-0.326,-0.062],[-0.314,-0.062],[-0.32,-0.073],[-0.314,-0.083],[-0.314,-0.167],[-0.332,-0.177],[-0.32,-0.177],[-0.326,-0.187],[-0.314,-0.187],[-0.332,-0.198],[-0.32,-0.198],[-0.326,-0.208],[-0.314,-0.208],[-0.332,-0.219],[-0.32,-0.219],[-0.308,0.219],[-0.302,0.208],[-0.308,0.198],[-0.297,0.198],[-0.302,0.188],[-0.291,0.188],[-0.308,0.177],[-0.297,0.177],[-0.302,0.167],[-0.291,0.167],[-0.308,0.156],[-0.297,0.156],[-0.302,0.146],[-0.291,0.146],[-0.308,0.135],[-0.297,0.135],[-0.302,0.125],[-0.291,0.125],[-0.308,0.115],[-0.297,0.115],[-0.302,0.104],[-0.291,0.104],[-0.308,0.094],[-0.297,0.094],[-0.302,0.083],[-0.291,0.083],[-0.308,0.073],[-0.297,0.073],[-0.302,0.063],[-0.291,0.063],[-0.308,0.052],[-0.302,0.0],[-0.308,-0.01],[-0.297,-0.01],[-0.302,-0.021],[-0.291,-0.021],[-0.308,-0.031],[-0.297,-0.031],[-0.302,-0.042],[-0.291,-0.042],[-0.308,-0.052],[-0.297,-0.052],[-0.302,-0.062],[-0.291,-0.062],[-0.308,-0.073],[-0.297,-0.073],[-0.302,-0.083],[-0.291,-0.083],[-0.308,-0.094],[-0.297,-0.094],[-0.302,-0.104],[-0.291,-0.104],[-0.297,-0.114],[-0.302,-0.125],[-0.291,-0.125],[-0.308,-0.135],[-0.297,-0.135],[-0.302,-0.146],[-0.291,-0.146],[-0.308,-0.156],[-0.297,-0.156],[-0.302,-0.167],[-0.291,-0.167],[-0.308,-0.177],[-0.297,-0.177],[-0.302,-0.187],[-0.291,-0.187],[-0.308,-0.198],[-0.297,-0.198],[-0.302,-0.208],[-0.285,0.198],[-0.279,0.188],[-0.285,0.177],[-0.273,0.177],[-0.279,0.167],[-0.267,0.167],[-0.285,0.156],[-0.273,0.156],[-0.279,0.146],[-0.267,0.146],[-0.285,0.135],[-0.273,0.135],[-0.279,0.125],[-0.267,0.125],[-0.285,0.115],[-0.273,0.115],[-0.279,0.104],[-0.267,0.104],[-0.285,0.094],[-0.273,0.094],[-0.279,0.083],[-0.285,0.073],[-0.285,-0.031],[-0.279,-0.042],[-0.285,-0.052],[-0.273,-0.052],[-0.279,-0.062],[-0.267,-0.062],[-0.285,-0.073],[-0.273,-0.073],[-0.279,-0.083],[-0.267,-0.083],[-0.285,-0.094],[-0.273,-0.094],[-0.279,-0.104],[-0.267,-0.104],[-0.285,-0.114],[-0.273,-0.114],[-0.279,-0.125],[-0.267,-0.125],[-0.285,-0.135],[-0.273,-0.135],[-0.279,-0.146],[-0.267,-0.146],[-0.285,-0.156],[-0.273,-0.156],[-0.279,-0.167],[-0.267,-0.167],[-0.285,-0.177],[-0.273,-0.177],[-0.279,-0.187],[-0.285,-0.198],[-0.261,0.156],[-0.261,0.135],[-0.261,0.115],[-0.261,-0.073],[-0.261,-0.094],[-0.255,-0.104],[-0.261,-0.114],[-0.255,-0.125],[-0.261,-0.135],[-0.255,-0.146],[-0.261,-0.156],[-0.189,0.156],[-0.189,0.135],[-0.189,0.115],[-0.189,0.094],[-0.189,0.073],[-0.189,0.052],[-0.189,0.031],[-0.189,0.01],[-0.189,-0.01],[-0.189,-0.031],[-0.189,-0.052],[-0.189,-0.073],[-0.189,-0.094],[-0.165,0.219],[-0.171,0.208],[-0.177,0.198],[-0.165,0.198],[-0.183,0.188],[-0.171,0.188],[-0.177,0.177],[-0.165,0.177],[-0.183,0.167],[-0.171,0.167],[-0.177,0.156],[-0.165,0.156],[-0.183,0.146],[-0.171,0.146],[-0.177,0.135],[-0.165,0.135],[-0.183,0.125],[-0.171,0.125],[-0.177,0.115],[-0.165,0.115],[-0.183,0.104],[-0.171,0.104],[-0.177,0.094],[-0.165,0.094],[-0.183,0.083],[-0.171,0.083],[-0.177,0.073],[-0.165,0.073],[-0.183,0.063],[-0.171,0.063],[-0.177,0.052],[-0.165,0.052],[-0.183,0.042],[-0.171,0.042],[-0.177,0.031],[-0.165,0.031],[-0.183,0.021],[-0.171,0.021],[-0.177,0.01],[-0.165,0.01],[-0.183,0.0],[-0.171,0.0],[-0.177,-0.01],[-0.165,-0.01],[-0.183,-0.021],[-0.171,-0.021],[-0.177,-0.031],[-0.165,-0.031],[-0.183,-0.042],[-0.171,-0.042],[-0.177,-0.052],[-0.165,-0.052],[-0.183,-0.062],[-0.171,-0.062],[-0.177,-0.073],[-0.165,-0.073],[-0.183,-0.083],[-0.171,-0.083],[-0.177,-0.094],[-0.165,-0.094],[-0.183,-0.104],[-0.171,-0.104],[-0.177,-0.114],[-0.165,-0.114],[-0.183,-0.125],[-0.171,-0.125],[-0.177,-0.135],[-0.165,-0.135],[-0.183,-0.146],[-0.171,-0.146],[-0.177,-0.156],[-0.165,-0.156],[-0.183,-0.167],[-0.171,-0.167],[-0.177,-0.177],[-0.165,-0.177],[-0.183,-0.187],[-0.171,-0.187],[-0.177,-0.198],[-0.165,-0.198],[-0.171,-0.208],[-0.177,-0.219],[-0.165,-0.219],[-0.171,-0.229],[-0.153,0.219],[-0.141,0.219],[-0.159,0.208],[-0.147,0.208],[-0.153,0.198],[-0.141,0.198],[-0.159,0.188],[-0.147,0.188],[-0.153,0.177],[-0.141,0.177],[-0.159,0.167],[-0.147,0.167],[-0.153,0.156],[-0.141,0.156],[-0.159,0.146],[-0.147,0.146],[-0.153,0.135],[-0.141,0.135],[-0.159,0.125],[-0.147,0.125],[-0.153,0.115],[-0.141,0.115],[-0.159,0.104],[-0.147,0.104],[-0.153,0.094],[-0.141,0.094],[-0.159,0.083],[-0.147,0.083],[-0.153,0.073],[-0.141,0.073],[-0.159,0.063],[-0.147,0.063],[-0.153,0.052],[-0.141,0.052],[-0.159,0.042],[-0.147,0.042],[-0.153,0.031],[-0.141,0.031],[-0.159,0.021],[-0.147,0.021],[-0.153,0.01],[-0.141,0.01],[-0.159,0.0],[-0.147,0.0],[-0.153,-0.01],[-0.141,-0.01],[-0.159,-0.021],[-0.147,-0.021],[-0.153,-0.031],[-0.141,-0.031],[-0.159,-0.042],[-0.147,-0.042],[-0.153,-0.052],[-0.141,-0.052],[-0.159,-0.062],[-0.147,-0.062],[-0.153,-0.073],[-0.141,-0.073],[-0.159,-0.083],[-0.147,-0.083],[-0.153,-0.094],[-0.141,-0.094],[-0.159,-0.104],[-0.147,-0.104],[-0.153,-0.114],[-0.141,-0.114],[-0.159,-0.125],[-0.147,-0.125],[-0.153,-0.135],[-0.141,-0.135],[-0.159,-0.146],[-0.147,-0.146],[-0.153,-0.156],[-0.141,-0.156],[-0.159,-0.167],[-0.147,-0.167],[-0.153,-0.177],[-0.141,-0.177],[-0.159,-0.187],[-0.147,-0.187],[-0.153,-0.198],[-0.141,-0.198],[-0.159,-0.208],[-0.147,-0.208],[-0.153,-0.219],[-0.141,-0.219],[-0.123,0.229],[-0.129,0.219],[-0.117,0.219],[-0.135,0.208],[-0.123,0.208],[-0.129,0.198],[-0.117,0.198],[-0.135,0.188],[-0.123,0.188],[-0.129,0.177],[-0.117,0.177],[-0.135,0.167],[-0.135,0.146],[-0.135,0.125],[-0.135,0.104],[-0.135,0.083],[-0.135,0.063],[-0.135,0.042],[-0.129,0.031],[-0.135,0.021],[-0.123,0.021],[-0.129,0.01],[-0.117,0.01],[-0.135,0.0],[-0.123,0.0],[-0.129,-0.01],[-0.117,-0.01],[-0.135,-0.021],[-0.123,-0.021],[-0.135,-0.042],[-0.135,-0.062],[-0.135,-0.083],[-0.129,-0.094],[-0.135,-0.104],[-0.129,-0.114],[-0.135,-0.125],[-0.129,-0.135],[-0.135,-0.146],[-0.129,-0.156],[-0.135,-0.167],[-0.129,-0.177],[-0.135,-0.187],[-0.129,-0.198],[-0.135,-0.208],[-0.111,0.229],[-0.099,0.229],[-0.105,0.219],[-0.093,0.219],[-0.111,0.208],[-0.099,0.208],[-0.105,0.198],[-0.093,0.198],[-0.111,0.188],[-0.099,0.188],[-0.111,0.021],[-0.099,0.021],[-0.105,0.01],[-0.093,0.01],[-0.111,0.0],[-0.099,0.0],[-0.105,-0.01],[-0.093,-0.01],[-0.111,-0.021],[-0.099,-0.021],[-0.087,0.229],[-0.075,0.229],[-0.063,0.229],[-0.081,0.219],[-0.069,0.219],[-0.087,0.208],[-0.075,0.208],[-0.063,0.208],[-0.081,0.198],[-0.069,0.198],[-0.087,0.188],[-0.075,0.188],[-0.063,0.188],[-0.087,0.021],[-0.075,0.021],[-0.063,0.021],[-0.081,0.01],[-0.069,0.01],[-0.087,0.0],[-0.075,0.0],[-0.063,0.0],[-0.081,-0.01],[-0.069,-0.01],[-0.087,-0.021],[-0.075,-0.021],[-0.063,-0.021],[-0.051,0.229],[-0.057,0.219],[-0.045,0.219],[-0.051,0.208],[-0.039,0.208],[-0.057,0.198],[-0.045,0.198],[-0.051,0.188],[-0.039,0.188],[-0.057,0.177],[-0.045,0.177],[-0.051,0.021],[-0.039,0.021],[-0.057,0.01],[-0.045,0.01],[-0.051,0.0],[-0.039,0.0],[-0.057,-0.01],[-0.045,-0.01],[-0.051,-0.021],[-0.039,-0.021],[-0.033,0.219],[-0.021,0.219],[-0.027,0.208],[-0.015,0.208],[-0.033,0.198],[-0.021,0.198],[-0.027,0.188],[-0.015,0.188],[-0.033,0.177],[-0.021,0.177],[-0.015,0.167],[-0.021,0.031],[-0.027,0.021],[-0.015,0.021],[-0.033,0.01],[-0.021,0.01],[-0.027,0.0],[-0.015,0.0],[-0.033,-0.01],[-0.021,-0.01],[-0.027,-0.021],[-0.015,-0.021],[-0.009,0.219],[-0.003,0.208],[0.009,0.208],[-0.009,0.198],[0.003,0.198],[-0.003,0.188],[0.009,0.188],[-0.009,0.177],[0.003,0.177],[-0.003,0.167],[0.009,0.167],[0.003,0.156],[0.009,0.146],[0.009,0.063],[0.003,0.052],[-0.003,0.042],[0.009,0.042],[-0.009,0.031],[0.003,0.031],[-0.003,0.021],[0.009,0.021],[-0.009,0.01],[0.003,0.01],[-0.003,0.0],[0.009,0.0],[-0.009,-0.01],[0.003,-0.01],[0.015,0.198],[0.027,0.198],[0.021,0.188],[0.033,0.188],[0.015,0.177],[0.027,0.177],[0.021,0.167],[0.033,0.167],[0.015,0.156],[0.027,0.156],[0.021,0.146],[0.033,0.146],[0.015,0.135],[0.027,0.135],[0.021,0.125],[0.033,0.125],[0.027,0.115],[0.021,0.104],[0.033,0.104],[0.015,0.094],[0.027,0.094],[0.021,0.083],[0.033,0.083],[0.015,0.073],[0.027,0.073],[0.021,0.063],[0.033,0.063],[0.015,0.052],[0.027,0.052],[0.021,0.042],[0.033,0.042],[0.015,0.031],[0.027,0.031],[0.021,0.021],[0.033,0.021],[0.015,0.01],[0.027,0.01],[0.021,0.0],[0.033,0.0],[0.015,-0.01],[0.045,0.188],[0.039,0.177],[0.051,0.177],[0.045,0.167],[0.057,0.167],[0.039,0.156],[0.051,0.156],[0.045,0.146],[0.057,0.146],[0.039,0.135],[0.051,0.135],[0.045,0.125],[0.057,0.125],[0.039,0.115],[0.051,0.115],[0.045,0.104],[0.057,0.104],[0.039,0.094],[0.051,0.094],[0.045,0.083],[0.057,0.083],[0.039,0.073],[0.051,0.073],[0.045,0.063],[0.057,0.063],[0.039,0.052],[0.051,0.052],[0.045,0.042],[0.057,0.042],[0.039,0.031],[0.051,0.031],[0.045,0.021],[0.039,0.01],[0.063,0.156],[0.069,0.146],[0.063,0.135],[0.069,0.125],[0.063,0.115],[0.069,0.104],[0.063,0.094],[0.069,0.083],[0.063,0.073],[0.063,0.052],[0.158,0.198],[0.152,0.188],[0.158,0.177],[0.152,0.167],[0.158,0.156],[0.152,0.146],[0.158,0.135],[0.152,0.125],[0.158,0.115],[0.152,0.104],[0.158,0.094],[0.152,0.083],[0.158,0.073],[0.152,0.063],[0.158,0.052],[0.152,0.042],[0.158,0.031],[0.152,0.021],[0.158,0.01],[0.152,0.0],[0.158,-0.01],[0.152,-0.021],[0.158,-0.031],[0.152,-0.042],[0.158,-0.052],[0.152,-0.062],[0.158,-0.073],[0.152,-0.083],[0.158,-0.094],[0.152,-0.104],[0.158,-0.114],[0.152,-0.125],[0.158,-0.135],[0.152,-0.146],[0.158,-0.156],[0.152,-0.167],[0.158,-0.177],[0.152,-0.187],[0.158,-0.198],[0.152,-0.208],[0.158,-0.219],[0.17,0.219],[0.182,0.219],[0.164,0.208],[0.176,0.208],[0.17,0.198],[0.182,0.198],[0.164,0.188],[0.176,0.188],[0.17,0.177],[0.182,0.177],[0.164,0.167],[0.176,0.167],[0.17,0.156],[0.182,0.156],[0.164,0.146],[0.176,0.146],[0.17,0.135],[0.182,0.135],[0.164,0.125],[0.176,0.125],[0.17,0.115],[0.182,0.115],[0.164,0.104],[0.176,0.104],[0.17,0.094],[0.182,0.094],[0.164,0.083],[0.176,0.083],[0.17,0.073],[0.182,0.073],[0.164,0.063],[0.176,0.063],[0.17,0.052],[0.182,0.052],[0.164,0.042],[0.176,0.042],[0.17,0.031],[0.182,0.031],[0.164,0.021],[0.176,0.021],[0.17,0.01],[0.182,0.01],[0.164,0.0],[0.176,0.0],[0.17,-0.01],[0.182,-0.01],[0.164,-0.021],[0.176,-0.021],[0.17,-0.031],[0.182,-0.031],[0.164,-0.042],[0.176,-0.042],[0.17,-0.052],[0.182,-0.052],[0.164,-0.062],[0.176,-0.062],[0.17,-0.073],[0.182,-0.073],[0.164,-0.083],[0.176,-0.083],[0.17,-0.094],[0.182,-0.094],[0.164,-0.104],[0.176,-0.104],[0.17,-0.114],[0.182,-0.114],[0.164,-0.125],[0.176,-0.125],[0.17,-0.135],[0.182,-0.135],[0.164,-0.146],[0.176,-0.146],[0.17,-0.156],[0.182,-0.156],[0.164,-0.167],[0.176,-0.167],[0.17,-0.177],[0.182,-0.177],[0.164,-0.187],[0.176,-0.187],[0.17,-0.198],[0.182,-0.198],[0.164,-0.208],[0.176,-0.208],[0.17,-0.219],[0.182,-0.219],[0.194,0.219],[0.188,0.208],[0.2,0.208],[0.194,0.198],[0.206,0.198],[0.188,0.188],[0.2,0.188],[0.194,0.177],[0.206,0.177],[0.188,0.167],[0.2,0.167],[0.194,0.156],[0.206,0.156],[0.188,0.146],[0.2,0.146],[0.194,0.135],[0.206,0.135],[0.188,0.125],[0.2,0.125],[0.212,0.125],[0.194,0.115],[0.206,0.115],[0.188,0.104],[0.2,0.104],[0.212,0.104],[0.194,0.094],[0.206,0.094],[0.188,0.083],[0.2,0.083],[0.212,0.083],[0.194,0.073],[0.206,0.073],[0.188,0.063],[0.2,0.063],[0.212,0.063],[0.194,0.052],[0.206,0.052],[0.188,0.042],[0.2,0.042],[0.212,0.042],[0.194,0.031],[0.206,0.031],[0.188,0.021],[0.2,0.021],[0.212,0.021],[0.194,0.01],[0.206,0.01],[0.188,0.0],[0.2,0.0],[0.194,-0.01],[0.206,-0.01],[0.188,-0.021],[0.2,-0.021],[0.194,-0.031],[0.206,-0.031],[0.188,-0.042],[0.2,-0.042],[0.194,-0.052],[0.206,-0.052],[0.188,-0.062],[0.2,-0.062],[0.194,-0.073],[0.206,-0.073],[0.188,-0.083],[0.2,-0.083],[0.194,-0.094],[0.206,-0.094],[0.188,-0.104],[0.2,-0.104],[0.194,-0.114],[0.206,-0.114],[0.188,-0.125],[0.2,-0.125],[0.194,-0.135],[0.206,-0.135],[0.188,-0.146],[0.2,-0.146],[0.194,-0.156],[0.206,-0.156],[0.188,-0.167],[0.2,-0.167],[0.194,-0.177],[0.206,-0.177],[0.188,-0.187],[0.2,-0.187],[0.194,-0.198],[0.206,-0.198],[0.188,-0.208],[0.2,-0.208],[0.194,-0.219],[0.218,0.115],[0.218,0.094],[0.224,0.083],[0.218,0.073],[0.23,0.073],[0.224,0.063],[0.236,0.063],[0.218,0.052],[0.23,0.052],[0.224,0.042],[0.236,0.042],[0.218,0.031],[0.23,0.031],[0.224,0.021],[0.236,0.021],[0.23,0.01],[0.236,0.0],[0.248,0.063],[0.242,0.052],[0.254,0.052],[0.248,0.042],[0.26,0.042],[0.242,0.031],[0.254,0.031],[0.248,0.021],[0.26,0.021],[0.242,0.01],[0.254,0.01],[0.248,0.0],[0.26,0.0],[0.254,-0.01],[0.272,0.042],[0.284,0.042],[0.266,0.031],[0.278,0.031],[0.272,0.021],[0.284,0.021],[0.266,0.01],[0.278,0.01],[0.272,0.0],[0.284,0.0],[0.266,-0.01],[0.278,-0.01],[0.296,0.042],[0.308,0.042],[0.29,0.031],[0.302,0.031],[0.296,0.021],[0.308,0.021],[0.29,0.01],[0.302,0.01],[0.296,0.0],[0.308,0.0],[0.29,-0.01],[0.302,-0.01],[0.32,0.042],[0.332,0.042],[0.314,0.031],[0.326,0.031],[0.32,0.021],[0.332,0.021],[0.314,0.01],[0.326,0.01],[0.32,0.0],[0.332,0.0],[0.314,-0.01],[0.326,-0.01],[0.356,0.063],[0.338,0.052],[0.35,0.052],[0.362,0.052],[0.344,0.042],[0.356,0.042],[0.338,0.031],[0.35,0.031],[0.362,0.031],[0.344,0.021],[0.356,0.021],[0.338,0.01],[0.35,0.01],[0.362,0.01],[0.344,0.0],[0.356,0.0],[0.374,0.073],[0.386,0.073],[0.368,0.063],[0.38,0.063],[0.374,0.052],[0.386,0.052],[0.368,0.042],[0.38,0.042],[0.374,0.031],[0.386,0.031],[0.368,0.021],[0.38,0.021],[0.374,0.01],[0.41,0.115],[0.404,0.104],[0.398,0.094],[0.41,0.094],[0.392,0.083],[0.404,0.083],[0.398,0.073],[0.41,0.073],[0.392,0.063],[0.404,0.063],[0.398,0.052],[0.41,0.052],[0.392,0.042],[0.404,0.042],[0.398,0.031],[0.434,0.177],[0.428,0.167],[0.434,0.156],[0.428,0.146],[0.422,0.135],[0.434,0.135],[0.416,0.125],[0.428,0.125],[0.422,0.115],[0.434,0.115],[0.416,0.104],[0.428,0.104],[0.422,0.094],[0.434,0.094],[0.416,0.083],[0.428,0.083],[0.422,0.073],[0.434,0.073],[0.416,0.063],[0.428,0.063],[0.422,0.052],[0.458,0.219],[0.452,0.208],[0.446,0.198],[0.458,0.198],[0.44,0.188],[0.452,0.188],[0.446,0.177],[0.458,0.177],[0.44,0.167],[0.452,0.167],[0.446,0.156],[0.458,0.156],[0.44,0.146],[0.452,0.146],[0.446,0.135],[0.458,0.135],[0.44,0.125],[0.452,0.125],[0.446,0.115],[0.458,0.115],[0.44,0.104],[0.452,0.104],[0.446,0.094],[0.458,0.094],[0.44,0.083],[0.452,0.083],[0.446,0.073],[0.458,0.073],[0.452,0.063],[0.446,0.052],[0.458,0.052],[0.452,0.042],[0.446,0.031],[0.458,0.031],[0.452,0.021],[0.446,0.01],[0.458,0.01],[0.452,0.0],[0.446,-0.01],[0.458,-0.01],[0.452,-0.021],[0.446,-0.031],[0.458,-0.031],[0.452,-0.042],[0.446,-0.052],[0.458,-0.052],[0.452,-0.062],[0.446,-0.073],[0.458,-0.073],[0.452,-0.083],[0.446,-0.094],[0.458,-0.094],[0.452,-0.104],[0.446,-0.114],[0.458,-0.114],[0.452,-0.125],[0.446,-0.135],[0.458,-0.135],[0.452,-0.146],[0.446,-0.156],[0.458,-0.156],[0.452,-0.167],[0.446,-0.177],[0.458,-0.177],[0.452,-0.187],[0.446,-0.198],[0.458,-0.198],[0.452,-0.208],[0.446,-0.219],[0.458,-0.219],[0.464,0.229],[0.476,0.229],[0.47,0.219],[0.482,0.219],[0.464,0.208],[0.476,0.208],[0.47,0.198],[0.482,0.198],[0.464,0.188],[0.476,0.188],[0.47,0.177],[0.482,0.177],[0.464,0.167],[0.476,0.167],[0.47,0.156],[0.482,0.156],[0.464,0.146],[0.476,0.146],[0.47,0.135],[0.482,0.135],[0.464,0.125],[0.476,0.125],[0.47,0.115],[0.482,0.115],[0.464,0.104],[0.476,0.104],[0.47,0.094],[0.482,0.094],[0.464,0.083],[0.476,0.083],[0.47,0.073],[0.482,0.073],[0.464,0.063],[0.476,0.063],[0.47,0.052],[0.482,0.052],[0.464,0.042],[0.476,0.042],[0.47,0.031],[0.482,0.031],[0.464,0.021],[0.476,0.021],[0.47,0.01],[0.482,0.01],[0.464,0.0],[0.476,0.0],[0.47,-0.01],[0.482,-0.01],[0.464,-0.021],[0.476,-0.021],[0.47,-0.031],[0.482,-0.031],[0.464,-0.042],[0.476,-0.042],[0.47,-0.052],[0.482,-0.052],[0.464,-0.062],[0.476,-0.062],[0.47,-0.073],[0.482,-0.073],[0.464,-0.083],[0.476,-0.083],[0.47,-0.094],[0.482,-0.094],[0.464,-0.104],[0.476,-0.104],[0.47,-0.114],[0.482,-0.114],[0.464,-0.125],[0.476,-0.125],[0.47,-0.135],[0.482,-0.135],[0.464,-0.146],[0.476,-0.146],[0.47,-0.156],[0.482,-0.156],[0.464,-0.167],[0.476,-0.167],[0.47,-0.177],[0.482,-0.177],[0.464,-0.187],[0.476,-0.187],[0.47,-0.198],[0.482,-0.198],[0.464,-0.208],[0.476,-0.208],[0.47,-0.219],[0.482,-0.219],[0.488,0.229],[0.493,0.219],[0.488,0.208],[0.493,0.198],[0.488,0.188],[0.493,0.177],[0.488,0.167],[0.493,0.156],[0.488,0.146],[0.493,0.135],[0.488,0.125],[0.493,0.115],[0.488,0.104],[0.499,0.104],[0.493,0.094],[0.488,0.083],[0.499,0.083],[0.493,0.073],[0.488,0.063],[0.499,0.063],[0.493,0.052],[0.488,0.042],[0.499,0.042],[0.493,0.031],[0.488,0.021],[0.499,0.021],[0.493,0.01],[0.488,0.0],[0.499,0.0],[0.493,-0.01],[0.488,-0.021],[0.499,-0.021],[0.493,-0.031],[0.488,-0.042],[0.499,-0.042],[0.493,-0.052],[0.488,-0.062],[0.499,-0.062],[0.493,-0.073],[0.488,-0.083],[0.499,-0.083],[0.493,-0.094],[0.488,-0.104],[0.499,-0.104],[0.493,-0.114],[0.488,-0.125],[0.499,-0.125],[0.493,-0.135],[0.488,-0.146],[0.499,-0.146],[0.493,-0.156],[0.488,-0.167],[0.499,-0.167],[0.493,-0.177],[0.488,-0.187],[0.499,-0.187],[0.493,-0.198],[0.488,-0.208],[0.493,-0.219]],"fu":[[-0.468,-0.098],[-0.479,-0.117],[-0.468,-0.135],[-0.458,0.289],[-0.447,0.27],[-0.458,0.252],[-0.447,0.233],[-0.458,0.215],[-0.447,0.197],[-0.447,-0.098],[-0.458,-0.117],[-0.447,-0.135],[-0.458,-0.154],[-0.447,-0.172],[-0.447,-0.209],[-0.436,0.289],[-0.415,0.289],[-0.426,0.27],[-0.436,0.252],[-0.415,0.252],[-0.426,0.233],[-0.436,0.215],[-0.415,0.215],[-0.426,0.197],[-0.426,-0.062],[-0.436,-0.08],[-0.415,-0.08],[-0.426,-0.098],[-0.436,-0.117],[-0.415,-0.117],[-0.426,-0.135],[-0.436,-0.154],[-0.415,-0.154],[-0.426,-0.172],[-0.436,-0.191],[-0.415,-0.191],[-0.426,-0.209],[-0.436,-0.227],[-0.394,0.289],[-0.405,0.27],[-0.394,0.252],[-0.405,0.233],[-0.394,0.215],[-0.405,0.197],[-0.394,-0.043],[-0.405,-0.062],[-0.394,-0.08],[-0.405,-0.098],[-0.394,-0.117],[-0.405,-0.135],[-0.394,-0.154],[-0.405,-0.172],[-0.394,-0.191],[-0.373,0.289],[-0.383,0.27],[-0.373,0.252],[-0.383,0.233],[-0.373,0.215],[-0.383,0.197],[-0.383,-0.025],[-0.373,-0.043],[-0.383,-0.062],[-0.373,-0.08],[-0.383,-0.098],[-0.373,-0.117],[-0.383,-0.135],[-0.373,-0.154],[-0.383,-0.172],[-0.352,0.289],[-0.362,0.27],[-0.341,0.27],[-0.352,0.252],[-0.362,0.233],[-0.341,0.233],[-0.352,0.215],[-0.362,0.197],[-0.341,0.197],[-0.341,0.012],[-0.352,-0.006],[-0.362,-0.025],[-0.341,-0.025],[-0.352,-0.043],[-0.362,-0.062],[-0.341,-0.062],[-0.352,-0.08],[-0.362,-0.098],[-0.341,-0.098],[-0.352,-0.117],[-0.362,-0.135],[-0.341,-0.135],[-0.352,-0.154],[-0.362,-0.172],[-0.32,0.492],[-0.33,0.473],[-0.32,0.455],[-0.33,0.436],[-0.32,0.418],[-0.33,0.399],[-0.32,0.381],[-0.33,0.362],[-0.32,0.344],[-0.33,0.326],[-0.32,0.307],[-0.33,0.289],[-0.32,0.27],[-0.33,0.252],[-0.32,0.233],[-0.33,0.215],[-0.32,0.197],[-0.32,0.049],[-0.33,0.031],[-0.32,0.012],[-0.33,-0.006],[-0.32,-0.025],[-0.33,-0.043],[-0.32,-0.062],[-0.33,-0.08],[-0.32,-0.098],[-0.33,-0.117],[-0.32,-0.135],[-0.33,-0.154],[-0.32,-0.172],[-0.33,-0.191],[-0.32,-0.209],[-0.33,-0.227],[-0.32,-0.246],[-0.33,-0.264],[-0.32,-0.283],[-0.33,-0.301],[-0.32,-0.32],[-0.33,-0.338],[-0.32,-0.356],[-0.33,-0.375],[-0.32,-0.393],[-0.33,-0.412],[-0.32,-0.43],[-0.33,-0.449],[-0.32,-0.467],[-0.33,-0.486],[-0.299,0.492],[-0.309,0.473],[-0.288,0.473],[-0.299,0.455],[-0.309,0.436],[-0.288,0.436],[-0.299,0.418],[-0.309,0.399],[-0.288,0.399],[-0.299,0.381],[-0.309,0.362],[-0.288,0.362],[-0.299,0.344],[-0.309,0.326],[-0.288,0.326],[-0.299,0.307],[-0.309,0.289],[-0.288,0.289],[-0.299,0.27],[-0.309,0.252],[-0.288,0.252],[-0.299,0.233],[-0.309,0.215],[-0.288,0.215],[-0.299,0.197],[-0.288,0.068],[-0.299,0.049],[-0.309,0.031],[-0.288,0.031],[-0.299,0.012],[-0.309,-0.006],[-0.288,-0.006],[-0.299,-0.025],[-0.309,-0.043],[-0.288,-0.043],[-0.299,-0.062],[-0.309,-0.08],[-0.288,-0.08],[-0.299,-0.098],[-0.309,-0.117],[-0.288,-0.117],[-0.299,-0.135],[-0.309,-0.154],[-0.288,-0.154],[-0.299,-0.172],[-0.309,-0.191],[-0.288,-0.191],[-0.299,-0.209],[-0.309,-0.227],[-0.288,-0.227],[-0.299,-0.246],[-0.309,-0.264],[-0.288,-0.264],[-0.299,-0.283],[-0.309,-0.301],[-0.288,-0.301],[-0.299,-0.32],[-0.309,-0.338],[-0.288,-0.338],[-0.299,-0.356],[-0.309,-0.375],[-0.288,-0.375],[-0.299,-0.393],[-0.309,-0.412],[-0.288,-0.412],[-0.299,-0.43],[-0.309,-0.449],[-0.288,-0.449],[-0.299,-0.467],[-0.309,-0.486],[-0.288,-0.486],[-0.278,0.492],[-0.267,0.473],[-0.278,0.455],[-0.267,0.436],[-0.278,0.418],[-0.267,0.399],[-0.278,0.381],[-0.267,0.362],[-0.278,0.344],[-0.267,0.326],[-0.278,0.307],[-0.267,0.289],[-0.278,0.27],[-0.267,0.252],[-0.278,0.233],[-0.267,0.215],[-0.278,0.197],[-0.267,0.104],[-0.278,0.086],[-0.267,0.068],[-0.278,0.049],[-0.267,0.031],[-0.278,0.012],[-0.267,-0.006],[-0.278,-0.025],[-0.267,-0.043],[-0.278,-0.062],[-0.267,-0.08],[-0.278,-0.098],[-0.267,-0.117],[-0.278,-0.135],[-0.267,-0.154],[-0.278,-0.172],[-0.267,-0.191],[-0.278,-0.209],[-0.267,-0.227],[-0.278,-0.246],[-0.267,-0.264],[-0.278,-0.283],[-0.267,-0.301],[-0.278,-0.32],[-0.267,-0.338],[-0.278,-0.356],[-0.267,-0.375],[-0.278,-0.393],[-0.267,-0.412],[-0.278,-0.43],[-0.267,-0.449],[-0.278,-0.467],[-0.267,-0.486],[-0.256,0.492],[-0.246,0.473],[-0.256,0.455],[-0.246,0.436],[-0.256,0.418],[-0.246,0.399],[-0.256,0.381],[-0.246,0.362],[-0.256,0.344],[-0.246,0.326],[-0.256,0.307],[-0.246,0.289],[-0.256,0.27],[-0.246,0.252],[-0.256,0.233],[-0.246,0.215],[-0.256,0.197],[-0.246,0.141],[-0.256,0.123],[-0.246,0.104],[-0.256,0.086],[-0.246,0.068],[-0.256,0.049],[-0.246,0.031],[-0.256,0.012],[-0.246,-0.006],[-0.256,-0.025],[-0.246,-0.043],[-0.256,-0.062],[-0.246,-0.08],[-0.256,-0.098],[-0.246,-0.117],[-0.256,-0.135],[-0.246,-0.154],[-0.256,-0.172],[-0.246,-0.191],[-0.256,-0.209],[-0.246,-0.227],[-0.256,-0.246],[-0.246,-0.264],[-0.256,-0.283],[-0.246,-0.301],[-0.256,-0.32],[-0.246,-0.338],[-0.256,-0.356],[-0.246,-0.375],[-0.256,-0.393],[-0.246,-0.412],[-0.256,-0.43],[-0.246,-0.449],[-0.256,-0.467],[-0.246,-0.486],[-0.235,0.492],[-0.214,0.492],[-0.225,0.473],[-0.235,0.455],[-0.214,0.455],[-0.225,0.436],[-0.235,0.418],[-0.214,0.418],[-0.225,0.399],[-0.235,0.381],[-0.214,0.381],[-0.225,0.362],[-0.235,0.344],[-0.214,0.344],[-0.225,0.326],[-0.235,0.307],[-0.214,0.307],[-0.225,0.289],[-0.235,0.27],[-0.214,0.27],[-0.225,0.252],[-0.235,0.233],[-0.214,0.233],[-0.225,0.215],[-0.235,0.197],[-0.214,0.197],[-0.225,0.178],[-0.235,0.16],[-0.214,0.16],[-0.225,0.141],[-0.235,0.123],[-0.214,0.123],[-0.225,0.104],[-0.235,0.086],[-0.214,0.086],[-0.225,0.068],[-0.235,0.049],[-0.214,0.049],[-0.225,0.031],[-0.235,0.012],[-0.214,0.012],[-0.225,-0.006],[-0.235,-0.025],[-0.214,-0.025],[-0.225,-0.043],[-0.235,-0.062],[-0.214,-0.062],[-0.225,-0.08],[-0.235,-0.098],[-0.214,-0.098],[-0.225,-0.117],[-0.235,-0.135],[-0.214,-0.135],[-0.225,-0.154],[-0.235,-0.172],[-0.214,-0.172],[-0.225,-0.191],[-0.235,-0.209],[-0.214,-0.209],[-0.225,-0.227],[-0.235,-0.246],[-0.214,-0.246],[-0.225,-0.264],[-0.235,-0.283],[-0.214,-0.283],[-0.225,-0.301],[-0.235,-0.32],[-0.214,-0.32],[-0.225,-0.338],[-0.235,-0.356],[-0.214,-0.356],[-0.225,-0.375],[-0.235,-0.393],[-0.214,-0.393],[-0.225,-0.412],[-0.235,-0.43],[-0.214,-0.43],[-0.225,-0.449],[-0.235,-0.467],[-0.214,-0.467],[-0.225,-0.486],[-0.203,0.289],[-0.193,0.27],[-0.203,0.252],[-0.193,0.233],[-0.203,0.215],[-0.193,0.197],[-0.203,0.178],[-0.193,0.16],[-0.203,0.141],[-0.193,0.123],[-0.203,0.104],[-0.193,0.086],[-0.203,0.068],[-0.193,0.049],[-0.203,0.031],[-0.193,0.012],[-0.203,-0.006],[-0.193,-0.025],[-0.203,-0.043],[-0.193,-0.062],[-0.182,0.289],[-0.172,0.27],[-0.182,0.252],[-0.172,0.233],[-0.182,0.215],[-0.172,0.197],[-0.182,0.178],[-0.172,0.16],[-0.182,0.141],[-0.172,0.123],[-0.182,0.104],[-0.172,0.086],[-0.182,0.068],[-0.182,0.031],[-0.172,0.012],[-0.182,-0.006],[-0.172,-0.025],[-0.182,-0.043],[-0.172,-0.062],[-0.182,-0.08],[-0.172,-0.098],[-0.161,0.289],[-0.14,0.289],[-0.15,0.27],[-0.161,0.252],[-0.14,0.252],[-0.15,0.233],[-0.161,0.215],[-0.14,0.215],[-0.15,0.197],[-0.161,0.178],[-0.14,0.178],[-0.15,0.16],[-0.161,0.141],[-0.14,0.141],[-0.15,0.123],[-0.161,0.104],[-0.15,0.012],[-0.161,-0.006],[-0.14,-0.006],[-0.15,-0.025],[-0.161,-0.043],[-0.14,-0.043],[-0.15,-0.062],[-0.161,-0.08],[-0.14,-0.08],[-0.15,-0.098],[-0.161,-0.117],[-0.14,-0.117],[-0.15,-0.135],[-0.119,0.289],[-0.129,0.27],[-0.119,0.252],[-0.129,0.233],[-0.119,0.215],[-0.129,0.197],[-0.119,0.178],[-0.129,0.16],[-0.129,-0.025],[-0.119,-0.043],[-0.129,-0.062],[-0.119,-0.08],[-0.129,-0.098],[-0.119,-0.117],[-0.129,-0.135],[-0.119,-0.154],[-0.108,0.27],[-0.097,0.252],[-0.108,0.233],[-0.097,0.215],[-0.108,0.197],[-0.108,-0.025],[-0.097,-0.043],[-0.108,-0.062],[-0.097,-0.08],[-0.108,-0.098],[-0.097,-0.117],[-0.108,-0.135],[-0.066,0.455],[-0.076,0.436],[-0.066,0.418],[-0.076,0.399],[-0.066,0.381],[-0.076,0.362],[-0.087,0.27],[-0.076,0.252],[-0.087,0.233],[-0.066,-0.025],[-0.087,-0.062],[-0.066,-0.062],[-0.076,-0.08],[-0.087,-0.098],[-0.066,-0.098],[-0.066,-0.135],[-0.066,-0.172],[-0.066,-0.209],[-0.066,-0.246],[-0.066,-0.283],[-0.066,-0.32],[-0.066,-0.356],[-0.066,-0.393],[-0.066,-0.43],[-0.066,-0.467],[-0.044,0.455],[-0.055,0.436],[-0.044,0.418],[-0.055,0.399],[-0.044,0.381],[-0.055,0.362],[-0.044,-0.025],[-0.055,-0.043],[-0.044,-0.062],[-0.055,-0.08],[-0.044,-0.098],[-0.055,-0.117],[-0.044,-0.135],[-0.055,-0.154],[-0.044,-0.172],[-0.055,-0.191],[-0.044,-0.209],[-0.055,-0.227],[-0.044,-0.246],[-0.055,-0.264],[-0.044,-0.283],[-0.055,-0.301],[-0.044,-0.32],[-0.055,-0.338],[-0.044,-0.356],[-0.055,-0.375],[-0.044,-0.393],[-0.055,-0.412],[-0.044,-0.43],[-0.055,-0.449],[-0.044,-0.467],[-0.055,-0.486],[-0.023,0.455],[-0.034,0.436],[-0.013,0.436],[-0.023,0.418],[-0.034,0.399],[-0.013,0.399],[-0.023,0.381],[-0.034,0.362],[-0.013,0.362],[-0.013,0.289],[-0.013,0.252],[-0.013,0.215],[-0.013,0.178],[-0.013,0.141],[-0.013,0.104],[-0.013,0.068],[-0.023,-0.025],[-0.034,-0.043],[-0.013,-0.043],[-0.023,-0.062],[-0.034,-0.08],[-0.013,-0.08],[-0.023,-0.098],[-0.034,-0.117],[-0.013,-0.117],[-0.023,-0.135],[-0.034,-0.154],[-0.013,-0.154],[-0.023,-0.172],[-0.034,-0.191],[-0.013,-0.191],[-0.023,-0.209],[-0.034,-0.227],[-0.013,-0.227],[-0.023,-0.246],[-0.034,-0.264],[-0.013,-0.264],[-0.023,-0.283],[-0.034,-0.301],[-0.013,-0.301],[-0.023,-0.32],[-0.034,-0.338],[-0.013,-0.338],[-0.023,-0.356],[-0.034,-0.375],[-0.013,-0.375],[-0.023,-0.393],[-0.034,-0.412],[-0.013,-0.412],[-0.023,-0.43],[-0.034,-0.449],[-0.013,-0.449],[-0.023,-0.467],[-0.034,-0.486],[-0.013,-0.486],[-0.002,0.455],[0.009,0.436],[-0.002,0.418],[0.009,0.399],[-0.002,0.381],[0.009,0.362],[0.009,0.289],[-0.002,0.27],[0.009,0.252],[-0.002,0.233],[0.009,0.215],[-0.002,0.197],[0.009,0.178],[-0.002,0.16],[0.009,0.141],[-0.002,0.123],[0.009,0.104],[-0.002,0.086],[0.009,0.068],[-0.002,0.049],[-0.002,-0.025],[0.009,-0.043],[-0.002,-0.062],[0.009,-0.08],[-0.002,-0.098],[0.009,-0.117],[-0.002,-0.135],[0.009,-0.154],[-0.002,-0.172],[0.009,-0.191],[-0.002,-0.209],[0.009,-0.227],[-0.002,-0.246],[0.009,-0.264],[-0.002,-0.283],[0.009,-0.301],[0.009,-0.301],[-0.002,-0.32],[0.009,-0.338],[-0.002,-0.356],[0.009,-0.375],[-0.002,-0.393],[0.009,-0.412],[-0.002,-0.43],[0.009,-0.449],[-0.002,-0.467],[0.009,-0.486],[0.019,0.455],[0.03,0.436],[0.019,0.418],[0.03,0.399],[0.019,0.381],[0.03,0.362],[0.03,0.289],[0.019,0.27],[0.03,0.252],[0.019,0.233],[0.03,0.215],[0.019,0.197],[0.03,0.178],[0.019,0.16],[0.03,0.141],[0.019,0.123],[0.03,0.104],[0.019,0.086],[0.03,0.068],[0.019,0.049],[0.019,-0.025],[0.03,-0.043],[0.019,-0.062],[0.03,-0.08],[0.019,-0.098],[0.03,-0.117],[0.019,-0.135],[0.03,-0.154],[0.019,-0.172],[0.03,-0.191],[0.019,-0.209],[0.03,-0.227],[0.019,-0.246],[0.03,-0.264],[0.019,-0.283],[0.03,-0.301],[0.019,-0.32],[0.03,-0.338],[0.019,-0.356],[0.03,-0.375],[0.019,-0.393],[0.03,-0.412],[0.019,-0.43],[0.03,-0.449],[0.019,-0.467],[0.03,-0.486],[0.04,0.455],[0.062,0.455],[0.051,0.436],[0.04,0.418],[0.062,0.418],[0.051,0.399],[0.04,0.381],[0.062,0.381],[0.051,0.362],[0.051,0.289],[0.04,0.27],[0.062,0.27],[0.051,0.252],[0.04,0.233],[0.062,0.233],[0.051,0.215],[0.04,0.197],[0.062,0.197],[0.051,0.178],[0.04,0.16],[0.062,0.16],[0.051,0.141],[0.04,0.123],[0.062,0.123],[0.051,0.104],[0.04,0.086],[0.062,0.086],[0.051,0.068],[0.04,0.049],[0.062,0.049],[0.04,-0.025],[0.062,-0.025],[0.051,-0.043],[0.04,-0.062],[0.062,-0.062],[0.051,-0.08],[0.04,-0.098],[0.062,-0.098],[0.04,-0.135],[0.04,-0.172],[0.051,-0.191],[0.04,-0.209],[0.062,-0.209],[0.051,-0.227],[0.04,-0.246],[0.062,-0.246],[0.051,-0.264],[0.04,-0.283],[0.04,-0.32],[0.04,-0.356],[0.062,-0.356],[0.051,-0.375],[0.04,-0.393],[0.062,-0.393],[0.051,-0.412],[0.04,-0.43],[0.062,-0.43],[0.051,-0.449],[0.04,-0.467],[0.083,0.455],[0.072,0.436],[0.083,0.418],[0.072,0.399],[0.083,0.381],[0.072,0.362],[0.072,0.289],[0.083,0.27],[0.072,0.252],[0.083,0.233],[0.072,0.215],[0.083,0.197],[0.072,0.178],[0.083,0.16],[0.072,0.141],[0.083,0.123],[0.072,0.104],[0.083,0.086],[0.072,0.068],[0.083,0.049],[0.083,-0.025],[0.072,-0.043],[0.083,-0.062],[0.072,-0.08],[0.083,-0.098],[0.072,-0.191],[0.083,-0.209],[0.072,-0.227],[0.083,-0.246],[0.072,-0.264],[0.083,-0.356],[0.072,-0.375],[0.083,-0.393],[0.072,-0.412],[0.083,-0.43],[0.072,-0.449],[0.104,0.455],[0.093,0.436],[0.104,0.418],[0.093,0.399],[0.104,0.381],[0.093,0.362],[0.093,0.289],[0.104,0.27],[0.093,0.252],[0.104,0.233],[0.093,0.215],[0.104,0.123],[0.093,0.104],[0.104,0.086],[0.093,0.068],[0.104,0.049],[0.104,-0.025],[0.093,-0.043],[0.104,-0.062],[0.093,-0.08],[0.104,-0.098],[0.093,-0.191],[0.104,-0.209],[0.093,-0.227],[0.104,-0.246],[0.093,-0.264],[0.104,-0.356],[0.093,-0.375],[0.104,-0.393],[0.093,-0.412],[0.104,-0.43],[0.093,-0.449],[0.125,0.455],[0.114,0.436],[0.136,0.436],[0.125,0.418],[0.114,0.399],[0.136,0.399],[0.125,0.381],[0.114,0.362],[0.136,0.362],[0.114,0.289],[0.136,0.289],[0.125,0.27],[0.114,0.252],[0.136,0.252],[0.125,0.233],[0.114,0.215],[0.136,0.215],[0.125,0.123],[0.114,0.104],[0.136,0.104],[0.125,0.086],[0.114,0.068],[0.136,0.068],[0.125,0.049],[0.125,-0.025],[0.114,-0.043],[0.136,-0.043],[0.125,-0.062],[0.114,-0.08],[0.136,-0.08],[0.125,-0.098],[0.114,-0.191],[0.136,-0.191],[0.125,-0.209],[0.114,-0.227],[0.136,-0.227],[0.125,-0.246],[0.114,-0.264],[0.136,-0.264],[0.125,-0.356],[0.114,-0.375],[0.136,-0.375],[0.125,-0.393],[0.114,-0.412],[0.136,-0.412],[0.125,-0.43],[0.114,-0.449],[0.136,-0.449],[0.146,0.455],[0.157,0.436],[0.146,0.418],[0.157,0.399],[0.146,0.381],[0.157,0.362],[0.157,0.289],[0.146,0.27],[0.157,0.252],[0.146,0.233],[0.157,0.215],[0.146,0.123],[0.157,0.104],[0.146,0.086],[0.157,0.068],[0.146,0.049],[0.146,-0.025],[0.157,-0.043],[0.146,-0.062],[0.157,-0.08],[0.146,-0.098],[0.157,-0.117],[0.157,-0.154],[0.157,-0.191],[0.146,-0.209],[0.157,-0.227],[0.146,-0.246],[0.157,-0.264],[0.157,-0.301],[0.157,-0.338],[0.146,-0.356],[0.157,-0.375],[0.146,-0.393],[0.157,-0.412],[0.146,-0.43],[0.157,-0.449],[0.167,0.455],[0.178,0.436],[0.167,0.418],[0.178,0.399],[0.167,0.381],[0.178,0.362],[0.178,0.289],[0.167,0.27],[0.178,0.252],[0.167,0.233],[0.178,0.215],[0.167,0.123],[0.178,0.104],[0.167,0.086],[0.178,0.068],[0.167,0.049],[0.167,-0.025],[0.178,-0.043],[0.167,-0.062],[0.178,-0.08],[0.167,-0.098],[0.178,-0.117],[0.167,-0.135],[0.178,-0.154],[0.167,-0.172],[0.178,-0.191],[0.167,-0.209],[0.178,-0.227],[0.167,-0.246],[0.178,-0.264],[0.167,-0.283],[0.178,-0.301],[0.167,-0.32],[0.178,-0.338],[0.167,-0.356],[0.178,-0.375],[0.167,-0.393],[0.178,-0.412],[0.167,-0.43],[0.178,-0.449],[0.189,0.455],[0.21,0.455],[0.199,0.436],[0.189,0.418],[0.21,0.418],[0.199,0.399],[0.189,0.381],[0.21,0.381],[0.199,0.362],[0.199,0.289],[0.189,0.27],[0.21,0.27],[0.199,0.252],[0.189,0.233],[0.21,0.233],[0.199,0.215],[0.189,0.123],[0.21,0.123],[0.199,0.104],[0.189,0.086],[0.21,0.086],[0.199,0.068],[0.189,0.049],[0.21,0.049],[0.189,-0.025],[0.21,-0.025],[0.199,-0.043],[0.189,-0.062],[0.21,-0.062],[0.199,-0.08],[0.189,-0.098],[0.21,-0.098],[0.199,-0.117],[0.189,-0.135],[0.21,-0.135],[0.199,-0.154],[0.189,-0.172],[0.21,-0.172],[0.199,-0.191],[0.189,-0.209],[0.21,-0.209],[0.199,-0.227],[0.189,-0.246],[0.21,-0.246],[0.199,-0.264],[0.189,-0.283],[0.21,-0.283],[0.199,-0.301],[0.189,-0.32],[0.21,-0.32],[0.199,-0.338],[0.189,-0.356],[0.21,-0.356],[0.199,-0.375],[0.189,-0.393],[0.21,-0.393],[0.199,-0.412],[0.189,-0.43],[0.21,-0.43],[0.199,-0.449],[0.231,0.455],[0.22,0.436],[0.231,0.418],[0.22,0.399],[0.231,0.381],[0.22,0.362],[0.22,0.289],[0.231,0.27],[0.22,0.252],[0.231,0.233],[0.22,0.215],[0.231,0.123],[0.22,0.104],[0.231,0.086],[0.22,0.068],[0.231,0.049],[0.231,-0.025],[0.22,-0.043],[0.231,-0.062],[0.22,-0.08],[0.231,-0.098],[0.22,-0.117],[0.231,-0.135],[0.22,-0.154],[0.231,-0.172],[0.22,-0.191],[0.231,-0.209],[0.22,-0.227],[0.231,-0.246],[0.22,-0.264],[0.231,-0.283],[0.22,-0.301],[0.231,-0.32],[0.22,-0.338],[0.231,-0.356],[0.22,-0.375],[0.231,-0.393],[0.22,-0.412],[0.231,-0.43],[0.22,-0.449],[0.252,0.455],[0.242,0.436],[0.252,0.418],[0.242,0.399],[0.252,0.381],[0.242,0.362],[0.242,0.289],[0.252,0.27],[0.242,0.252],[0.252,0.233],[0.242,0.215],[0.252,0.123],[0.242,0.104],[0.252,0.086],[0.242,0.068],[0.252,0.049],[0.252,-0.025],[0.242,-0.043],[0.252,-0.062],[0.242,-0.08],[0.252,-0.098],[0.242,-0.117],[0.252,-0.135],[0.242,-0.154],[0.252,-0.172],[0.242,-0.191],[0.252,-0.209],[0.242,-0.227],[0.252,-0.246],[0.242,-0.264],[0.252,-0.283],[0.242,-0.301],[0.252,-0.32],[0.242,-0.338],[0.252,-0.356],[0.242,-0.375],[0.252,-0.393],[0.242,-0.412],[0.252,-0.43],[0.242,-0.449],[0.273,0.455],[0.263,0.436],[0.284,0.436],[0.273,0.418],[0.263,0.399],[0.284,0.399],[0.273,0.381],[0.263,0.362],[0.284,0.362],[0.263,0.289],[0.284,0.289],[0.273,0.27],[0.263,0.252],[0.284,0.252],[0.273,0.233],[0.263,0.215],[0.284,0.215],[0.273,0.123],[0.263,0.104],[0.284,0.104],[0.273,0.086],[0.263,0.068],[0.284,0.068],[0.273,0.049],[0.273,-0.025],[0.263,-0.043],[0.284,-0.043],[0.273,-0.062],[0.263,-0.08],[0.284,-0.08],[0.273,-0.098],[0.263,-0.191],[0.284,-0.191],[0.273,-0.209],[0.263,-0.227],[0.284,-0.227],[0.273,-0.246],[0.263,-0.264],[0.284,-0.264],[0.273,-0.356],[0.263,-0.375],[0.284,-0.375],[0.273,-0.393],[0.263,-0.412],[0.284,-0.412],[0.273,-0.43],[0.263,-0.449],[0.284,-0.449],[0.295,0.455],[0.305,0.436],[0.295,0.418],[0.305,0.399],[0.295,0.381],[0.305,0.362],[0.305,0.289],[0.295,0.27],[0.305,0.252],[0.295,0.233],[0.305,0.215],[0.295,0.123],[0.305,0.104],[0.295,0.086],[0.305,0.068],[0.295,0.049],[0.295,-0.025],[0.305,-0.043],[0.295,-0.062],[0.305,-0.08],[0.295,-0.098],[0.305,-0.191],[0.295,-0.209],[0.305,-0.227],[0.295,-0.246],[0.305,-0.264],[0.295,-0.356],[0.305,-0.375],[0.295,-0.393],[0.305,-0.412],[0.295,-0.43],[0.305,-0.449],[0.316,0.455],[0.337,0.455],[0.326,0.436],[0.316,0.418],[0.337,0.418],[0.326,0.399],[0.316,0.381],[0.337,0.381],[0.326,0.362],[0.326,0.289],[0.316,0.27],[0.337,0.27],[0.326,0.252],[0.316,0.233],[0.337,0.233],[0.326,0.215],[0.337,0.197],[0.337,0.16],[0.316,0.123],[0.337,0.123],[0.326,0.104],[0.316,0.086],[0.337,0.086],[0.326,0.068],[0.316,0.049],[0.337,0.049],[0.316,-0.025],[0.337,-0.025],[0.326,-0.043],[0.316,-0.062],[0.337,-0.062],[0.326,-0.08],[0.316,-0.098],[0.337,-0.098],[0.326,-0.191],[0.316,-0.209],[0.337,-0.209],[0.326,-0.227],[0.316,-0.246],[0.337,-0.246],[0.326,-0.264],[0.316,-0.356],[0.337,-0.356],[0.326,-0.375],[0.316,-0.393],[0.337,-0.393],[0.326,-0.412],[0.316,-0.43],[0.337,-0.43],[0.326,-0.449],[0.358,0.455],[0.348,0.436],[0.358,0.418],[0.348,0.399],[0.358,0.381],[0.348,0.362],[0.348,0.289],[0.358,0.27],[0.348,0.252],[0.358,0.233],[0.348,0.215],[0.358,0.197],[0.348,0.178],[0.358,0.16],[0.358,0.16],[0.348,0.141],[0.358,0.123],[0.348,0.104],[0.358,0.086],[0.348,0.068],[0.358,0.049],[0.358,-0.025],[0.348,-0.043],[0.358,-0.062],[0.348,-0.08],[0.358,-0.098],[0.348,-0.191],[0.358,-0.209],[0.348,-0.227],[0.358,-0.246],[0.348,-0.264],[0.358,-0.356],[0.348,-0.375],[0.358,-0.393],[0.348,-0.412],[0.358,-0.43],[0.348,-0.449],[0.379,0.455],[0.369,0.436],[0.379,0.418],[0.369,0.399],[0.379,0.381],[0.369,0.362],[0.369,0.289],[0.379,0.27],[0.369,0.252],[0.379,0.233],[0.369,0.215],[0.379,0.197],[0.369,0.178],[0.379,0.16],[0.369,0.141],[0.379,0.123],[0.369,0.104],[0.379,0.086],[0.369,0.068],[0.379,0.049],[0.379,-0.025],[0.369,-0.043],[0.379,-0.062],[0.369,-0.08],[0.379,-0.098],[0.379,-0.135],[0.379,-0.172],[0.369,-0.191],[0.379,-0.209],[0.369,-0.227],[0.379,-0.246],[0.369,-0.264],[0.379,-0.283],[0.379,-0.32],[0.379,-0.356],[0.369,-0.375],[0.379,-0.393],[0.369,-0.412],[0.379,-0.43],[0.369,-0.449],[0.379,-0.467],[0.401,0.455],[0.39,0.436],[0.411,0.436],[0.401,0.418],[0.39,0.399],[0.411,0.399],[0.401,0.381],[0.39,0.362],[0.411,0.362],[0.39,0.289],[0.411,0.289],[0.401,0.27],[0.39,0.252],[0.411,0.252],[0.401,0.233],[0.39,0.215],[0.411,0.215],[0.401,0.197],[0.39,0.178],[0.411,0.178],[0.401,0.16],[0.39,0.141],[0.411,0.141],[0.401,0.123],[0.39,0.104],[0.411,0.104],[0.401,0.086],[0.39,0.068],[0.411,0.068],[0.401,0.049],[0.401,-0.025],[0.39,-0.043],[0.411,-0.043],[0.401,-0.062],[0.39,-0.08],[0.411,-0.08],[0.401,-0.098],[0.39,-0.117],[0.411,-0.117],[0.401,-0.135],[0.39,-0.154],[0.411,-0.154],[0.401,-0.172],[0.39,-0.191],[0.411,-0.191],[0.401,-0.209],[0.39,-0.227],[0.411,-0.227],[0.401,-0.246],[0.39,-0.264],[0.411,-0.264],[0.401,-0.283],[0.39,-0.301],[0.411,-0.301],[0.401,-0.32],[0.39,-0.338],[0.411,-0.338],[0.401,-0.356],[0.39,-0.375],[0.411,-0.375],[0.401,-0.393],[0.39,-0.412],[0.411,-0.412],[0.401,-0.43],[0.39,-0.449],[0.411,-0.449],[0.401,-0.467],[0.39,-0.486],[0.411,-0.486],[0.422,0.455],[0.432,0.436],[0.422,0.418],[0.432,0.399],[0.422,0.381],[0.432,0.362],[0.432,0.289],[0.422,0.27],[0.432,0.252],[0.422,0.233],[0.432,0.215],[0.422,0.197],[0.432,0.178],[0.422,0.16],[0.432,0.141],[0.422,0.123],[0.432,0.104],[0.422,0.086],[0.432,0.068],[0.422,0.049],[0.422,-0.025],[0.432,-0.043],[0.422,-0.062],[0.432,-0.08],[0.422,-0.098],[0.432,-0.117],[0.422,-0.135],[0.432,-0.154],[0.422,-0.172],[0.432,-0.191],[0.422,-0.209],[0.432,-0.227],[0.422,-0.246],[0.432,-0.264],[0.422,-0.283],[0.432,-0.301],[0.422,-0.32],[0.432,-0.338],[0.422,-0.356],[0.432,-0.375],[0.422,-0.393],[0.432,-0.412],[0.422,-0.43],[0.432,-0.449],[0.422,-0.467],[0.432,-0.486],[0.443,0.455],[0.454,0.436],[0.443,0.418],[0.454,0.399],[0.443,0.381],[0.454,0.362],[0.443,0.27],[0.443,0.233],[0.443,0.197],[0.443,0.16],[0.443,0.123],[0.443,0.086],[0.443,0.049],[0.443,-0.025],[0.454,-0.043],[0.443,-0.062],[0.454,-0.08],[0.443,-0.098],[0.454,-0.117],[0.443,-0.135],[0.454,-0.154],[0.443,-0.172],[0.454,-0.191],[0.443,-0.209],[0.454,-0.227],[0.443,-0.246],[0.454,-0.264],[0.443,-0.283],[0.454,-0.301],[0.443,-0.32],[0.454,-0.338],[0.443,-0.356],[0.454,-0.375],[0.443,-0.393],[0.454,-0.412],[0.443,-0.43],[0.454,-0.449],[0.443,-0.467],[0.454,-0.486],[0.464,0.455],[0.485,0.455],[0.475,0.436],[0.464,0.418],[0.485,0.418],[0.475,0.399],[0.464,0.381],[0.485,0.381],[0.475,0.362],[0.464,-0.025],[0.485,-0.025],[0.475,-0.043],[0.464,-0.062],[0.485,-0.062],[0.475,-0.08],[0.464,-0.098],[0.485,-0.098],[0.475,-0.117],[0.464,-0.135],[0.485,-0.135],[0.475,-0.154],[0.464,-0.172],[0.485,-0.172],[0.475,-0.191],[0.464,-0.209],[0.485,-0.209],[0.475,-0.227],[0.464,-0.246],[0.485,-0.246],[0.475,-0.264],[0.464,-0.283],[0.485,-0.283],[0.475,-0.301],[0.464,-0.32],[0.485,-0.32],[0.475,-0.338],[0.464,-0.356],[0.485,-0.356],[0.475,-0.375],[0.464,-0.393],[0.485,-0.393],[0.475,-0.412],[0.464,-0.43],[0.485,-0.43],[0.475,-0.449],[0.464,-0.467],[0.485,-0.467],[0.475,-0.486],[0.496,0.436],[0.496,0.399],[0.496,0.362]],"y27":[[-0.49,-0.14],[-0.495,-0.149],[-0.49,-0.158],[-0.495,-0.166],[-0.49,-0.175],[-0.465,0.145],[-0.47,0.137],[-0.475,0.128],[-0.465,0.128],[-0.47,0.119],[-0.465,-0.097],[-0.47,-0.106],[-0.475,-0.114],[-0.465,-0.114],[-0.48,-0.123],[-0.47,-0.123],[-0.485,-0.132],[-0.475,-0.132],[-0.465,-0.132],[-0.48,-0.14],[-0.47,-0.14],[-0.485,-0.149],[-0.475,-0.149],[-0.465,-0.149],[-0.48,-0.158],[-0.47,-0.158],[-0.485,-0.166],[-0.475,-0.166],[-0.465,-0.166],[-0.48,-0.175],[-0.47,-0.175],[-0.455,0.162],[-0.445,0.162],[-0.46,0.154],[-0.45,0.154],[-0.44,0.154],[-0.455,0.145],[-0.445,0.145],[-0.46,0.137],[-0.45,0.137],[-0.44,0.137],[-0.455,0.128],[-0.445,0.128],[-0.46,0.119],[-0.45,0.119],[-0.44,0.119],[-0.44,-0.071],[-0.445,-0.08],[-0.45,-0.088],[-0.44,-0.088],[-0.455,-0.097],[-0.445,-0.097],[-0.46,-0.106],[-0.45,-0.106],[-0.44,-0.106],[-0.455,-0.114],[-0.445,-0.114],[-0.46,-0.123],[-0.45,-0.123],[-0.44,-0.123],[-0.455,-0.132],[-0.445,-0.132],[-0.46,-0.14],[-0.45,-0.14],[-0.44,-0.14],[-0.455,-0.149],[-0.445,-0.149],[-0.46,-0.158],[-0.45,-0.158],[-0.44,-0.158],[-0.455,-0.166],[-0.445,-0.166],[-0.46,-0.175],[-0.45,-0.175],[-0.44,-0.175],[-0.43,0.171],[-0.42,0.171],[-0.435,0.162],[-0.425,0.162],[-0.415,0.162],[-0.43,0.154],[-0.42,0.154],[-0.435,0.145],[-0.425,0.145],[-0.415,0.145],[-0.43,0.137],[-0.42,0.137],[-0.435,0.128],[-0.415,-0.045],[-0.42,-0.054],[-0.435,-0.062],[-0.425,-0.062],[-0.415,-0.062],[-0.43,-0.071],[-0.42,-0.071],[-0.435,-0.08],[-0.425,-0.08],[-0.415,-0.08],[-0.43,-0.088],[-0.42,-0.088],[-0.435,-0.097],[-0.425,-0.097],[-0.415,-0.097],[-0.43,-0.106],[-0.42,-0.106],[-0.435,-0.114],[-0.425,-0.114],[-0.43,-0.123],[-0.435,-0.132],[-0.43,-0.14],[-0.42,-0.14],[-0.435,-0.149],[-0.425,-0.149],[-0.415,-0.149],[-0.425,-0.149],[-0.43,-0.158],[-0.42,-0.158],[-0.435,-0.166],[-0.425,-0.166],[-0.415,-0.166],[-0.43,-0.175],[-0.42,-0.175],[-0.406,0.18],[-0.396,0.18],[-0.41,0.171],[-0.401,0.171],[-0.391,0.171],[-0.391,0.171],[-0.406,0.162],[-0.396,0.162],[-0.41,0.154],[-0.401,0.154],[-0.391,0.154],[-0.406,0.145],[-0.396,0.145],[-0.391,-0.019],[-0.396,-0.028],[-0.401,-0.037],[-0.391,-0.037],[-0.406,-0.045],[-0.396,-0.045],[-0.41,-0.054],[-0.401,-0.054],[-0.391,-0.054],[-0.406,-0.062],[-0.396,-0.062],[-0.41,-0.071],[-0.401,-0.071],[-0.391,-0.071],[-0.406,-0.08],[-0.396,-0.08],[-0.406,-0.08],[-0.41,-0.088],[-0.401,-0.088],[-0.406,-0.097],[-0.41,-0.14],[-0.401,-0.14],[-0.391,-0.14],[-0.406,-0.149],[-0.396,-0.149],[-0.41,-0.158],[-0.401,-0.158],[-0.391,-0.158],[-0.406,-0.166],[-0.396,-0.166],[-0.41,-0.175],[-0.401,-0.175],[-0.391,-0.175],[-0.386,0.18],[-0.376,0.18],[-0.366,0.18],[-0.381,0.171],[-0.371,0.171],[-0.386,0.162],[-0.376,0.162],[-0.366,0.162],[-0.381,0.154],[-0.371,0.154],[-0.386,0.145],[-0.376,0.145],[-0.366,0.145],[-0.366,0.007],[-0.371,-0.002],[-0.376,-0.011],[-0.366,-0.011],[-0.381,-0.019],[-0.371,-0.019],[-0.386,-0.028],[-0.376,-0.028],[-0.366,-0.028],[-0.381,-0.037],[-0.371,-0.037],[-0.386,-0.045],[-0.376,-0.045],[-0.366,-0.045],[-0.381,-0.054],[-0.371,-0.054],[-0.386,-0.062],[-0.376,-0.062],[-0.381,-0.071],[-0.381,-0.14],[-0.371,-0.14],[-0.386,-0.149],[-0.376,-0.149],[-0.366,-0.149],[-0.386,-0.149],[-0.381,-0.158],[-0.371,-0.158],[-0.386,-0.166],[-0.376,-0.166],[-0.366,-0.166],[-0.381,-0.175],[-0.371,-0.175],[-0.386,-0.184],[-0.376,-0.184],[-0.366,-0.184],[-0.356,0.18],[-0.361,0.171],[-0.351,0.171],[-0.341,0.171],[-0.356,0.162],[-0.346,0.162],[-0.361,0.154],[-0.351,0.154],[-0.341,0.154],[-0.356,0.145],[-0.346,0.145],[-0.361,0.137],[-0.351,0.137],[-0.341,0.137],[-0.346,0.128],[-0.341,0.119],[-0.341,0.033],[-0.346,0.024],[-0.361,0.015],[-0.351,0.015],[-0.341,0.015],[-0.356,0.007],[-0.346,0.007],[-0.361,-0.002],[-0.351,-0.002],[-0.341,-0.002],[-0.356,-0.011],[-0.346,-0.011],[-0.361,-0.019],[-0.351,-0.019],[-0.341,-0.019],[-0.356,-0.028],[-0.346,-0.028],[-0.361,-0.037],[-0.351,-0.037],[-0.356,-0.045],[-0.361,-0.054],[-0.361,-0.14],[-0.351,-0.14],[-0.341,-0.14],[-0.356,-0.149],[-0.346,-0.149],[-0.361,-0.158],[-0.351,-0.158],[-0.341,-0.158],[-0.356,-0.166],[-0.346,-0.166],[-0.361,-0.175],[-0.351,-0.175],[-0.341,-0.175],[-0.356,-0.184],[-0.346,-0.184],[-0.336,0.162],[-0.326,0.162],[-0.331,0.154],[-0.321,0.154],[-0.336,0.145],[-0.326,0.145],[-0.316,0.145],[-0.331,0.137],[-0.321,0.137],[-0.336,0.128],[-0.326,0.128],[-0.316,0.128],[-0.331,0.119],[-0.321,0.119],[-0.336,0.111],[-0.326,0.111],[-0.316,0.111],[-0.331,0.102],[-0.321,0.102],[-0.336,0.093],[-0.326,0.093],[-0.316,0.093],[-0.331,0.085],[-0.321,0.085],[-0.336,0.076],[-0.326,0.076],[-0.316,0.076],[-0.331,0.067],[-0.321,0.067],[-0.336,0.059],[-0.326,0.059],[-0.316,0.059],[-0.331,0.05],[-0.321,0.05],[-0.336,0.041],[-0.326,0.041],[-0.316,0.041],[-0.331,0.033],[-0.321,0.033],[-0.336,0.024],[-0.326,0.024],[-0.316,0.024],[-0.331,0.015],[-0.321,0.015],[-0.336,0.007],[-0.326,0.007],[-0.316,0.007],[-0.331,-0.002],[-0.321,-0.002],[-0.336,-0.011],[-0.326,-0.011],[-0.331,-0.019],[-0.331,-0.14],[-0.321,-0.14],[-0.336,-0.149],[-0.326,-0.149],[-0.316,-0.149],[-0.331,-0.158],[-0.321,-0.158],[-0.336,-0.166],[-0.326,-0.166],[-0.316,-0.166],[-0.331,-0.175],[-0.321,-0.175],[-0.336,-0.184],[-0.311,0.137],[-0.301,0.137],[-0.306,0.128],[-0.311,0.119],[-0.301,0.119],[-0.306,0.111],[-0.296,0.111],[-0.311,0.102],[-0.301,0.102],[-0.291,0.102],[-0.306,0.093],[-0.296,0.093],[-0.311,0.085],[-0.301,0.085],[-0.291,0.085],[-0.306,0.076],[-0.296,0.076],[-0.311,0.067],[-0.301,0.067],[-0.291,0.067],[-0.306,0.059],[-0.296,0.059],[-0.311,0.05],[-0.301,0.05],[-0.306,0.041],[-0.296,0.041],[-0.311,0.033],[-0.301,0.033],[-0.306,0.024],[-0.311,0.015],[-0.311,-0.14],[-0.301,-0.14],[-0.291,-0.14],[-0.306,-0.149],[-0.296,-0.149],[-0.311,-0.158],[-0.301,-0.158],[-0.291,-0.158],[-0.306,-0.166],[-0.296,-0.166],[-0.311,-0.175],[-0.301,-0.175],[-0.291,-0.175],[-0.286,-0.132],[-0.281,-0.14],[-0.271,-0.14],[-0.286,-0.149],[-0.276,-0.149],[-0.266,-0.149],[-0.281,-0.158],[-0.271,-0.158],[-0.286,-0.166],[-0.276,-0.166],[-0.281,-0.175],[-0.217,0.111],[-0.217,0.093],[-0.222,0.085],[-0.227,0.076],[-0.217,0.076],[-0.222,0.067],[-0.227,0.059],[-0.217,0.059],[-0.231,0.05],[-0.222,0.05],[-0.227,0.041],[-0.217,0.041],[-0.231,0.033],[-0.222,0.033],[-0.236,0.024],[-0.227,0.024],[-0.217,0.024],[-0.231,0.015],[-0.222,0.015],[-0.236,0.007],[-0.227,0.007],[-0.217,0.007],[-0.231,-0.002],[-0.222,-0.002],[-0.236,-0.011],[-0.227,-0.011],[-0.217,-0.011],[-0.231,-0.019],[-0.222,-0.019],[-0.236,-0.028],[-0.227,-0.028],[-0.217,-0.028],[-0.231,-0.037],[-0.222,-0.037],[-0.236,-0.045],[-0.227,-0.045],[-0.217,-0.045],[-0.231,-0.054],[-0.222,-0.054],[-0.236,-0.062],[-0.227,-0.062],[-0.217,-0.062],[-0.231,-0.071],[-0.222,-0.071],[-0.227,-0.08],[-0.217,-0.08],[-0.222,-0.088],[-0.227,-0.097],[-0.217,-0.097],[-0.222,-0.106],[-0.217,-0.114],[-0.197,0.145],[-0.202,0.137],[-0.192,0.137],[-0.207,0.128],[-0.197,0.128],[-0.212,0.119],[-0.202,0.119],[-0.192,0.119],[-0.207,0.111],[-0.197,0.111],[-0.212,0.102],[-0.202,0.102],[-0.192,0.102],[-0.207,0.093],[-0.197,0.093],[-0.212,0.085],[-0.202,0.085],[-0.192,0.085],[-0.207,0.076],[-0.197,0.076],[-0.212,0.067],[-0.202,0.067],[-0.192,0.067],[-0.212,0.067],[-0.207,0.059],[-0.197,0.059],[-0.212,0.05],[-0.202,0.05],[-0.192,0.05],[-0.207,0.041],[-0.197,0.041],[-0.212,0.033],[-0.202,0.033],[-0.192,0.033],[-0.207,0.024],[-0.197,0.024],[-0.212,0.015],[-0.202,0.015],[-0.207,0.007],[-0.197,0.007],[-0.212,-0.002],[-0.202,-0.002],[-0.207,-0.011],[-0.197,-0.011],[-0.197,-0.011],[-0.212,-0.019],[-0.202,-0.019],[-0.207,-0.028],[-0.197,-0.028],[-0.212,-0.037],[-0.202,-0.037],[-0.192,-0.037],[-0.207,-0.045],[-0.197,-0.045],[-0.212,-0.054],[-0.202,-0.054],[-0.192,-0.054],[-0.207,-0.062],[-0.197,-0.062],[-0.212,-0.071],[-0.202,-0.071],[-0.192,-0.071],[-0.207,-0.08],[-0.197,-0.08],[-0.212,-0.088],[-0.202,-0.088],[-0.192,-0.088],[-0.207,-0.097],[-0.197,-0.097],[-0.212,-0.106],[-0.202,-0.106],[-0.192,-0.106],[-0.207,-0.114],[-0.197,-0.114],[-0.212,-0.123],[-0.202,-0.123],[-0.192,-0.123],[-0.207,-0.132],[-0.197,-0.132],[-0.202,-0.14],[-0.192,-0.14],[-0.197,-0.149],[-0.192,-0.158],[-0.177,0.162],[-0.167,0.162],[-0.182,0.154],[-0.172,0.154],[-0.187,0.145],[-0.177,0.145],[-0.167,0.145],[-0.182,0.137],[-0.172,0.137],[-0.187,0.128],[-0.177,0.128],[-0.167,0.128],[-0.182,0.119],[-0.172,0.119],[-0.187,0.111],[-0.177,0.111],[-0.182,0.102],[-0.187,0.093],[-0.182,0.085],[-0.187,0.076],[-0.187,-0.062],[-0.187,-0.08],[-0.182,-0.088],[-0.187,-0.097],[-0.177,-0.097],[-0.182,-0.106],[-0.172,-0.106],[-0.187,-0.114],[-0.177,-0.114],[-0.167,-0.114],[-0.182,-0.123],[-0.172,-0.123],[-0.187,-0.132],[-0.177,-0.132],[-0.167,-0.132],[-0.182,-0.14],[-0.172,-0.14],[-0.182,-0.14],[-0.187,-0.149],[-0.177,-0.149],[-0.167,-0.149],[-0.182,-0.158],[-0.172,-0.158],[-0.177,-0.166],[-0.167,-0.166],[-0.147,0.18],[-0.162,0.171],[-0.152,0.171],[-0.142,0.171],[-0.157,0.162],[-0.147,0.162],[-0.162,0.154],[-0.152,0.154],[-0.142,0.154],[-0.152,0.154],[-0.157,0.145],[-0.147,0.145],[-0.162,0.137],[-0.152,0.137],[-0.162,-0.123],[-0.162,-0.123],[-0.157,-0.132],[-0.147,-0.132],[-0.162,-0.14],[-0.152,-0.14],[-0.142,-0.14],[-0.157,-0.149],[-0.147,-0.149],[-0.162,-0.158],[-0.152,-0.158],[-0.142,-0.158],[-0.157,-0.166],[-0.147,-0.166],[-0.162,-0.175],[-0.152,-0.175],[-0.142,-0.175],[-0.137,0.18],[-0.127,0.18],[-0.117,0.18],[-0.132,0.171],[-0.122,0.171],[-0.137,0.162],[-0.127,0.162],[-0.117,0.162],[-0.132,0.154],[-0.122,0.154],[-0.137,0.145],[-0.127,0.145],[-0.117,0.145],[-0.117,-0.132],[-0.132,-0.14],[-0.122,-0.14],[-0.137,-0.149],[-0.127,-0.149],[-0.117,-0.149],[-0.132,-0.158],[-0.122,-0.158],[-0.137,-0.166],[-0.127,-0.166],[-0.117,-0.166],[-0.132,-0.175],[-0.122,-0.175],[-0.107,0.18],[-0.112,0.171],[-0.102,0.171],[-0.092,0.171],[-0.107,0.162],[-0.097,0.162],[-0.112,0.154],[-0.102,0.154],[-0.092,0.154],[-0.107,0.145],[-0.097,0.145],[-0.102,0.137],[-0.092,0.137],[-0.097,0.128],[-0.092,0.119],[-0.097,-0.114],[-0.102,-0.123],[-0.092,-0.123],[-0.107,-0.132],[-0.097,-0.132],[-0.112,-0.14],[-0.102,-0.14],[-0.092,-0.14],[-0.107,-0.149],[-0.097,-0.149],[-0.112,-0.158],[-0.102,-0.158],[-0.092,-0.158],[-0.107,-0.166],[-0.097,-0.166],[-0.112,-0.175],[-0.102,-0.175],[-0.092,-0.175],[-0.087,0.162],[-0.082,0.154],[-0.072,0.154],[-0.087,0.145],[-0.077,0.145],[-0.067,0.145],[-0.082,0.137],[-0.072,0.137],[-0.087,0.128],[-0.077,0.128],[-0.067,0.128],[-0.082,0.119],[-0.072,0.119],[-0.087,0.111],[-0.077,0.111],[-0.067,0.111],[-0.082,0.102],[-0.072,0.102],[-0.077,0.093],[-0.067,0.093],[-0.082,0.085],[-0.072,0.085],[-0.077,0.076],[-0.067,0.076],[-0.072,0.067],[-0.077,0.059],[-0.067,0.059],[-0.072,0.05],[-0.067,0.041],[-0.072,0.033],[-0.067,0.024],[-0.072,0.015],[-0.067,0.007],[-0.072,-0.002],[-0.067,-0.011],[-0.072,-0.019],[-0.067,-0.028],[-0.072,-0.037],[-0.067,-0.045],[-0.072,-0.054],[-0.077,-0.062],[-0.067,-0.062],[-0.072,-0.071],[-0.077,-0.08],[-0.067,-0.08],[-0.082,-0.088],[-0.072,-0.088],[-0.087,-0.097],[-0.077,-0.097],[-0.067,-0.097],[-0.082,-0.106],[-0.072,-0.106],[-0.087,-0.114],[-0.077,-0.114],[-0.067,-0.114],[-0.082,-0.123],[-0.072,-0.123],[-0.087,-0.132],[-0.077,-0.132],[-0.067,-0.132],[-0.082,-0.14],[-0.072,-0.14],[-0.087,-0.149],[-0.077,-0.149],[-0.067,-0.149],[-0.082,-0.158],[-0.072,-0.158],[-0.087,-0.166],[-0.062,0.137],[-0.057,0.128],[-0.062,0.119],[-0.052,0.119],[-0.057,0.111],[-0.048,0.111],[-0.062,0.102],[-0.052,0.102],[-0.057,0.093],[-0.048,0.093],[-0.062,0.085],[-0.052,0.085],[-0.043,0.085],[-0.057,0.076],[-0.048,0.076],[-0.038,0.076],[-0.062,0.067],[-0.052,0.067],[-0.043,0.067],[-0.057,0.059],[-0.048,0.059],[-0.038,0.059],[-0.062,0.05],[-0.052,0.05],[-0.043,0.05],[-0.057,0.041],[-0.048,0.041],[-0.038,0.041],[-0.062,0.033],[-0.052,0.033],[-0.043,0.033],[-0.057,0.024],[-0.048,0.024],[-0.038,0.024],[-0.062,0.015],[-0.052,0.015],[-0.043,0.015],[-0.057,0.007],[-0.048,0.007],[-0.038,0.007],[-0.062,-0.002],[-0.052,-0.002],[-0.043,-0.002],[-0.057,-0.011],[-0.048,-0.011],[-0.038,-0.011],[-0.062,-0.019],[-0.052,-0.019],[-0.043,-0.019],[-0.057,-0.028],[-0.048,-0.028],[-0.038,-0.028],[-0.062,-0.037],[-0.052,-0.037],[-0.043,-0.037],[-0.057,-0.045],[-0.048,-0.045],[-0.038,-0.045],[-0.062,-0.054],[-0.052,-0.054],[-0.043,-0.054],[-0.057,-0.062],[-0.048,-0.062],[-0.038,-0.062],[-0.062,-0.071],[-0.052,-0.071],[-0.043,-0.071],[-0.057,-0.08],[-0.048,-0.08],[-0.038,-0.08],[-0.062,-0.088],[-0.052,-0.088],[-0.043,-0.088],[-0.057,-0.097],[-0.048,-0.097],[-0.062,-0.106],[-0.052,-0.106],[-0.043,-0.106],[-0.057,-0.114],[-0.048,-0.114],[-0.062,-0.123],[-0.052,-0.123],[-0.057,-0.132],[-0.062,-0.14],[-0.033,0.05],[-0.033,0.05],[-0.033,0.033],[-0.033,0.015],[-0.033,-0.002],[-0.033,-0.019],[-0.033,-0.037],[-0.033,-0.054],[-0.033,-0.071],[0.012,-0.149],[0.007,-0.158],[0.012,-0.166],[0.037,0.137],[0.032,0.128],[0.037,0.119],[0.037,-0.106],[0.032,-0.114],[0.017,-0.123],[0.027,-0.123],[0.037,-0.123],[0.022,-0.132],[0.032,-0.132],[0.017,-0.14],[0.027,-0.14],[0.037,-0.14],[0.022,-0.149],[0.032,-0.149],[0.017,-0.158],[0.027,-0.158],[0.037,-0.158],[0.022,-0.166],[0.032,-0.166],[0.017,-0.175],[0.027,-0.175],[0.037,-0.175],[0.052,0.162],[0.062,0.162],[0.047,0.154],[0.057,0.154],[0.042,0.145],[0.052,0.145],[0.062,0.145],[0.047,0.137],[0.057,0.137],[0.042,0.128],[0.052,0.128],[0.062,0.128],[0.047,0.119],[0.057,0.119],[0.062,-0.08],[0.047,-0.088],[0.057,-0.088],[0.042,-0.097],[0.052,-0.097],[0.062,-0.097],[0.047,-0.106],[0.057,-0.106],[0.042,-0.114],[0.052,-0.114],[0.062,-0.114],[0.047,-0.123],[0.057,-0.123],[0.042,-0.132],[0.052,-0.132],[0.062,-0.132],[0.047,-0.14],[0.057,-0.14],[0.042,-0.149],[0.052,-0.149],[0.062,-0.149],[0.047,-0.158],[0.057,-0.158],[0.042,-0.166],[0.052,-0.166],[0.062,-0.166],[0.047,-0.175],[0.057,-0.175],[0.077,0.171],[0.087,0.171],[0.072,0.162],[0.082,0.162],[0.067,0.154],[0.077,0.154],[0.087,0.154],[0.072,0.145],[0.082,0.145],[0.067,0.137],[0.077,0.137],[0.087,0.137],[0.067,0.137],[0.072,0.128],[0.087,-0.054],[0.072,-0.062],[0.082,-0.062],[0.067,-0.071],[0.077,-0.071],[0.087,-0.071],[0.072,-0.08],[0.082,-0.08],[0.067,-0.088],[0.077,-0.088],[0.087,-0.088],[0.072,-0.097],[0.082,-0.097],[0.067,-0.106],[0.077,-0.106],[0.087,-0.106],[0.072,-0.114],[0.082,-0.114],[0.067,-0.123],[0.077,-0.123],[0.072,-0.132],[0.067,-0.14],[0.077,-0.14],[0.087,-0.14],[0.072,-0.149],[0.082,-0.149],[0.067,-0.158],[0.077,-0.158],[0.087,-0.158],[0.072,-0.166],[0.082,-0.166],[0.067,-0.175],[0.077,-0.175],[0.087,-0.175],[0.102,0.18],[0.112,0.18],[0.097,0.171],[0.107,0.171],[0.092,0.162],[0.102,0.162],[0.112,0.162],[0.097,0.154],[0.107,0.154],[0.092,0.145],[0.102,0.145],[0.112,0.145],[0.112,-0.028],[0.097,-0.037],[0.107,-0.037],[0.092,-0.045],[0.102,-0.045],[0.112,-0.045],[0.097,-0.054],[0.107,-0.054],[0.092,-0.062],[0.102,-0.062],[0.112,-0.062],[0.097,-0.071],[0.107,-0.071],[0.092,-0.08],[0.102,-0.08],[0.112,-0.08],[0.097,-0.088],[0.107,-0.088],[0.092,-0.097],[0.102,-0.097],[0.097,-0.14],[0.107,-0.14],[0.092,-0.149],[0.102,-0.149],[0.112,-0.149],[0.097,-0.158],[0.107,-0.158],[0.092,-0.166],[0.102,-0.166],[0.112,-0.166],[0.097,-0.175],[0.107,-0.175],[0.122,0.18],[0.132,0.18],[0.117,0.171],[0.127,0.171],[0.136,0.171],[0.122,0.162],[0.132,0.162],[0.117,0.154],[0.127,0.154],[0.136,0.154],[0.122,0.145],[0.132,0.145],[0.136,-0.002],[0.132,-0.011],[0.117,-0.019],[0.127,-0.019],[0.136,-0.019],[0.122,-0.028],[0.132,-0.028],[0.117,-0.037],[0.127,-0.037],[0.136,-0.037],[0.122,-0.045],[0.132,-0.045],[0.117,-0.054],[0.127,-0.054],[0.136,-0.054],[0.122,-0.062],[0.132,-0.062],[0.117,-0.071],[0.127,-0.071],[0.127,-0.071],[0.117,-0.14],[0.127,-0.14],[0.136,-0.14],[0.122,-0.149],[0.132,-0.149],[0.117,-0.158],[0.127,-0.158],[0.136,-0.158],[0.122,-0.166],[0.132,-0.166],[0.117,-0.175],[0.127,-0.175],[0.136,-0.175],[0.122,-0.184],[0.132,-0.184],[0.141,0.18],[0.151,0.18],[0.146,0.171],[0.156,0.171],[0.141,0.162],[0.151,0.162],[0.161,0.162],[0.146,0.154],[0.156,0.154],[0.141,0.145],[0.151,0.145],[0.161,0.145],[0.146,0.137],[0.156,0.137],[0.161,0.128],[0.161,0.024],[0.146,0.015],[0.156,0.015],[0.141,0.007],[0.151,0.007],[0.161,0.007],[0.146,-0.002],[0.156,-0.002],[0.141,-0.011],[0.151,-0.011],[0.161,-0.011],[0.146,-0.019],[0.156,-0.019],[0.141,-0.028],[0.151,-0.028],[0.161,-0.028],[0.146,-0.037],[0.156,-0.037],[0.141,-0.045],[0.151,-0.045],[0.146,-0.14],[0.156,-0.14],[0.141,-0.149],[0.151,-0.149],[0.161,-0.149],[0.151,-0.149],[0.146,-0.158],[0.156,-0.158],[0.141,-0.166],[0.151,-0.166],[0.161,-0.166],[0.146,-0.175],[0.156,-0.175],[0.141,-0.184],[0.151,-0.184],[0.161,-0.184],[0.166,0.171],[0.171,0.162],[0.181,0.162],[0.166,0.154],[0.176,0.154],[0.186,0.154],[0.171,0.145],[0.181,0.145],[0.166,0.137],[0.176,0.137],[0.186,0.137],[0.171,0.128],[0.181,0.128],[0.166,0.119],[0.176,0.119],[0.186,0.119],[0.171,0.111],[0.181,0.111],[0.176,0.102],[0.186,0.102],[0.171,0.093],[0.181,0.093],[0.176,0.085],[0.186,0.085],[0.171,0.076],[0.181,0.076],[0.176,0.067],[0.186,0.067],[0.171,0.059],[0.181,0.059],[0.166,0.05],[0.176,0.05],[0.186,0.05],[0.171,0.041],[0.181,0.041],[0.166,0.033],[0.176,0.033],[0.186,0.033],[0.171,0.024],[0.181,0.024],[0.166,0.015],[0.176,0.015],[0.186,0.015],[0.171,0.007],[0.181,0.007],[0.166,-0.002],[0.176,-0.002],[0.186,-0.002],[0.171,-0.011],[0.181,-0.011],[0.166,-0.019],[0.176,-0.019],[0.166,-0.14],[0.176,-0.14],[0.186,-0.14],[0.171,-0.149],[0.181,-0.149],[0.166,-0.158],[0.176,-0.158],[0.186,-0.158],[0.171,-0.166],[0.181,-0.166],[0.166,-0.175],[0.176,-0.175],[0.186,-0.175],[0.171,-0.184],[0.191,0.145],[0.196,0.137],[0.191,0.128],[0.201,0.128],[0.196,0.119],[0.206,0.119],[0.191,0.111],[0.201,0.111],[0.211,0.111],[0.196,0.102],[0.206,0.102],[0.191,0.093],[0.201,0.093],[0.211,0.093],[0.196,0.085],[0.206,0.085],[0.191,0.076],[0.201,0.076],[0.211,0.076],[0.196,0.067],[0.206,0.067],[0.191,0.059],[0.201,0.059],[0.211,0.059],[0.196,0.05],[0.206,0.05],[0.191,0.041],[0.201,0.041],[0.211,0.041],[0.196,0.033],[0.206,0.033],[0.191,0.024],[0.201,0.024],[0.196,0.015],[0.191,0.007],[0.196,-0.14],[0.206,-0.14],[0.191,-0.149],[0.201,-0.149],[0.211,-0.149],[0.196,-0.158],[0.206,-0.158],[0.191,-0.166],[0.201,-0.166],[0.211,-0.166],[0.196,-0.175],[0.206,-0.175],[0.216,0.085],[0.216,0.067],[0.221,-0.132],[0.216,-0.14],[0.226,-0.14],[0.236,-0.14],[0.221,-0.149],[0.231,-0.149],[0.216,-0.158],[0.226,-0.158],[0.236,-0.158],[0.221,-0.166],[0.231,-0.166],[0.216,-0.175],[0.226,-0.175],[0.261,0.162],[0.241,-0.149],[0.271,0.18],[0.281,0.18],[0.266,0.171],[0.276,0.171],[0.286,0.171],[0.271,0.162],[0.281,0.162],[0.266,0.154],[0.276,0.154],[0.286,0.154],[0.271,0.145],[0.281,0.145],[0.291,0.18],[0.301,0.18],[0.311,0.18],[0.296,0.171],[0.306,0.171],[0.291,0.162],[0.301,0.162],[0.311,0.162],[0.296,0.154],[0.306,0.154],[0.291,0.145],[0.301,0.145],[0.311,0.145],[0.315,0.171],[0.325,0.171],[0.335,0.171],[0.32,0.162],[0.33,0.162],[0.315,0.154],[0.325,0.154],[0.335,0.154],[0.32,0.145],[0.33,0.145],[0.325,0.137],[0.335,0.137],[0.335,0.05],[0.33,0.041],[0.325,0.033],[0.335,0.033],[0.33,0.024],[0.335,0.015],[0.345,0.171],[0.355,0.171],[0.34,0.162],[0.35,0.162],[0.36,0.162],[0.345,0.154],[0.355,0.154],[0.34,0.145],[0.35,0.145],[0.36,0.145],[0.345,0.137],[0.355,0.137],[0.345,0.05],[0.355,0.05],[0.34,0.041],[0.35,0.041],[0.36,0.041],[0.345,0.033],[0.355,0.033],[0.34,0.024],[0.35,0.024],[0.36,0.024],[0.345,0.015],[0.355,0.015],[0.365,0.171],[0.37,0.162],[0.38,0.162],[0.365,0.154],[0.375,0.154],[0.385,0.154],[0.37,0.145],[0.38,0.145],[0.365,0.137],[0.375,0.137],[0.385,0.137],[0.38,0.128],[0.365,0.05],[0.375,0.05],[0.385,0.05],[0.37,0.041],[0.38,0.041],[0.365,0.033],[0.375,0.033],[0.385,0.033],[0.37,0.024],[0.38,0.024],[0.365,0.015],[0.375,0.015],[0.385,0.015],[0.39,0.162],[0.4,0.162],[0.41,0.162],[0.395,0.154],[0.405,0.154],[0.39,0.145],[0.4,0.145],[0.41,0.145],[0.395,0.137],[0.405,0.137],[0.39,0.128],[0.4,0.128],[0.41,0.128],[0.405,0.119],[0.41,0.111],[0.405,0.102],[0.41,0.093],[0.405,0.085],[0.41,0.076],[0.405,0.067],[0.41,0.059],[0.395,0.05],[0.405,0.05],[0.39,0.041],[0.4,0.041],[0.41,0.041],[0.395,0.033],[0.405,0.033],[0.39,0.024],[0.4,0.024],[0.41,0.024],[0.405,0.015],[0.4,0.007],[0.41,0.007],[0.405,-0.002],[0.4,-0.011],[0.41,-0.011],[0.395,-0.019],[0.405,-0.019],[0.4,-0.028],[0.41,-0.028],[0.395,-0.037],[0.405,-0.037],[0.4,-0.045],[0.41,-0.045],[0.395,-0.054],[0.405,-0.054],[0.4,-0.062],[0.41,-0.062],[0.395,-0.071],[0.405,-0.071],[0.4,-0.08],[0.41,-0.08],[0.395,-0.088],[0.405,-0.088],[0.4,-0.097],[0.41,-0.097],[0.395,-0.106],[0.405,-0.106],[0.4,-0.114],[0.41,-0.114],[0.395,-0.123],[0.405,-0.123],[0.395,-0.123],[0.4,-0.132],[0.41,-0.132],[0.395,-0.14],[0.405,-0.14],[0.4,-0.149],[0.41,-0.149],[0.395,-0.158],[0.405,-0.158],[0.4,-0.166],[0.41,-0.166],[0.405,-0.175],[0.42,0.162],[0.415,0.154],[0.425,0.154],[0.435,0.154],[0.42,0.145],[0.43,0.145],[0.415,0.137],[0.425,0.137],[0.435,0.137],[0.42,0.128],[0.43,0.128],[0.415,0.119],[0.425,0.119],[0.435,0.119],[0.42,0.111],[0.43,0.111],[0.415,0.102],[0.425,0.102],[0.435,0.102],[0.42,0.093],[0.43,0.093],[0.415,0.085],[0.425,0.085],[0.435,0.085],[0.42,0.076],[0.43,0.076],[0.415,0.067],[0.425,0.067],[0.435,0.067],[0.42,0.059],[0.43,0.059],[0.415,0.05],[0.425,0.05],[0.435,0.05],[0.42,0.041],[0.43,0.041],[0.415,0.033],[0.425,0.033],[0.435,0.033],[0.42,0.024],[0.43,0.024],[0.415,0.015],[0.425,0.015],[0.435,0.015],[0.42,0.007],[0.43,0.007],[0.415,-0.002],[0.425,-0.002],[0.435,-0.002],[0.42,-0.011],[0.43,-0.011],[0.415,-0.019],[0.425,-0.019],[0.435,-0.019],[0.42,-0.028],[0.43,-0.028],[0.415,-0.037],[0.425,-0.037],[0.435,-0.037],[0.42,-0.045],[0.43,-0.045],[0.415,-0.054],[0.425,-0.054],[0.435,-0.054],[0.42,-0.062],[0.43,-0.062],[0.415,-0.071],[0.425,-0.071],[0.435,-0.071],[0.42,-0.08],[0.43,-0.08],[0.415,-0.088],[0.425,-0.088],[0.42,-0.097],[0.43,-0.097],[0.415,-0.106],[0.425,-0.106],[0.42,-0.114],[0.43,-0.114],[0.415,-0.123],[0.425,-0.123],[0.42,-0.132],[0.43,-0.132],[0.415,-0.14],[0.425,-0.14],[0.42,-0.149],[0.43,-0.149],[0.415,-0.158],[0.425,-0.158],[0.42,-0.166],[0.43,-0.166],[0.415,-0.175],[0.425,-0.175],[0.44,0.145],[0.445,0.137],[0.44,0.128],[0.445,0.119],[0.44,0.111],[0.44,0.093],[0.44,0.076],[0.44,0.059],[0.445,0.05],[0.455,0.05],[0.44,0.041],[0.45,0.041],[0.46,0.041],[0.445,0.033],[0.455,0.033],[0.44,0.024],[0.45,0.024],[0.46,0.024],[0.445,0.015],[0.455,0.015],[0.465,0.05],[0.475,0.05],[0.485,0.05],[0.47,0.041],[0.48,0.041],[0.465,0.033],[0.475,0.033],[0.485,0.033],[0.47,0.024],[0.48,0.024],[0.495,0.05],[0.49,0.041],[0.499,0.041],[0.495,0.033],[0.49,0.024]],"lan":[[-0.491,0.131],[-0.491,0.1],[-0.491,0.069],[-0.491,0.038],[-0.464,0.208],[-0.473,0.192],[-0.482,0.177],[-0.464,0.177],[-0.473,0.161],[-0.482,0.146],[-0.464,0.146],[-0.473,0.131],[-0.482,0.115],[-0.464,0.115],[-0.473,0.1],[-0.482,0.084],[-0.464,0.084],[-0.473,0.069],[-0.482,0.053],[-0.464,0.053],[-0.473,0.038],[-0.482,0.022],[-0.464,0.022],[-0.473,0.007],[-0.482,-0.008],[-0.464,-0.008],[-0.473,-0.024],[-0.464,-0.039],[-0.464,-0.07],[-0.438,0.285],[-0.447,0.27],[-0.456,0.254],[-0.438,0.254],[-0.447,0.239],[-0.456,0.223],[-0.438,0.223],[-0.447,0.208],[-0.456,0.192],[-0.438,0.192],[-0.447,0.177],[-0.456,0.161],[-0.438,0.161],[-0.447,0.146],[-0.456,0.131],[-0.438,0.131],[-0.447,0.115],[-0.456,0.1],[-0.438,0.1],[-0.447,0.084],[-0.456,0.069],[-0.438,0.069],[-0.447,0.053],[-0.456,0.038],[-0.438,0.038],[-0.447,0.022],[-0.456,0.007],[-0.438,0.007],[-0.447,-0.008],[-0.456,-0.024],[-0.438,-0.024],[-0.447,-0.039],[-0.456,-0.055],[-0.438,-0.055],[-0.447,-0.07],[-0.456,-0.086],[-0.438,-0.086],[-0.447,-0.101],[-0.438,-0.117],[-0.42,0.285],[-0.429,0.27],[-0.42,0.254],[-0.429,0.239],[-0.42,0.223],[-0.429,0.208],[-0.42,0.192],[-0.429,0.177],[-0.42,0.161],[-0.429,0.146],[-0.42,0.131],[-0.429,0.115],[-0.42,0.1],[-0.429,0.084],[-0.42,0.069],[-0.429,0.053],[-0.42,0.038],[-0.429,0.022],[-0.42,0.007],[-0.429,-0.008],[-0.42,-0.024],[-0.429,-0.039],[-0.42,-0.055],[-0.429,-0.07],[-0.42,-0.086],[-0.429,-0.101],[-0.42,-0.117],[-0.393,0.331],[-0.402,0.316],[-0.411,0.3],[-0.393,0.3],[-0.402,0.285],[-0.411,0.27],[-0.393,0.27],[-0.402,0.254],[-0.411,0.239],[-0.393,0.239],[-0.402,0.223],[-0.411,0.208],[-0.393,0.208],[-0.402,0.192],[-0.411,0.177],[-0.393,0.177],[-0.402,0.161],[-0.411,0.146],[-0.393,0.146],[-0.402,0.131],[-0.411,0.115],[-0.393,0.115],[-0.402,0.1],[-0.411,0.084],[-0.393,0.084],[-0.402,0.069],[-0.411,0.053],[-0.393,0.053],[-0.402,0.038],[-0.411,0.022],[-0.393,0.022],[-0.402,0.007],[-0.411,-0.008],[-0.393,-0.008],[-0.402,-0.024],[-0.411,-0.039],[-0.393,-0.039],[-0.402,-0.055],[-0.411,-0.07],[-0.393,-0.07],[-0.402,-0.086],[-0.411,-0.101],[-0.393,-0.101],[-0.402,-0.117],[-0.411,-0.132],[-0.393,-0.132],[-0.402,-0.147],[-0.393,-0.163],[-0.393,-0.163],[-0.385,0.347],[-0.367,0.347],[-0.376,0.331],[-0.385,0.316],[-0.367,0.316],[-0.376,0.3],[-0.385,0.285],[-0.367,0.285],[-0.376,0.27],[-0.385,0.254],[-0.367,0.254],[-0.376,0.239],[-0.385,0.223],[-0.367,0.223],[-0.376,0.208],[-0.385,0.192],[-0.376,0.177],[-0.385,0.161],[-0.385,0.007],[-0.385,-0.024],[-0.376,-0.039],[-0.385,-0.055],[-0.367,-0.055],[-0.376,-0.07],[-0.385,-0.086],[-0.367,-0.086],[-0.376,-0.101],[-0.385,-0.117],[-0.367,-0.117],[-0.376,-0.132],[-0.385,-0.147],[-0.367,-0.147],[-0.376,-0.163],[-0.385,-0.178],[-0.367,-0.178],[-0.349,0.378],[-0.358,0.362],[-0.34,0.362],[-0.349,0.347],[-0.358,0.331],[-0.34,0.331],[-0.349,0.316],[-0.358,0.3],[-0.34,0.3],[-0.349,0.285],[-0.358,0.27],[-0.34,0.27],[-0.349,0.254],[-0.358,0.239],[-0.358,-0.07],[-0.349,-0.086],[-0.358,-0.101],[-0.34,-0.101],[-0.349,-0.117],[-0.358,-0.132],[-0.34,-0.132],[-0.349,-0.147],[-0.358,-0.163],[-0.34,-0.163],[-0.349,-0.178],[-0.358,-0.194],[-0.34,-0.194],[-0.349,-0.209],[-0.322,0.393],[-0.331,0.378],[-0.314,0.378],[-0.322,0.362],[-0.331,0.347],[-0.314,0.347],[-0.322,0.331],[-0.331,0.316],[-0.314,0.316],[-0.322,0.3],[-0.331,0.285],[-0.331,-0.117],[-0.322,-0.132],[-0.331,-0.147],[-0.314,-0.147],[-0.322,-0.163],[-0.331,-0.178],[-0.314,-0.178],[-0.322,-0.194],[-0.331,-0.209],[-0.314,-0.209],[-0.322,-0.225],[-0.314,-0.24],[-0.296,0.409],[-0.305,0.393],[-0.296,0.378],[-0.305,0.362],[-0.296,0.347],[-0.305,0.331],[-0.305,-0.163],[-0.296,-0.178],[-0.305,-0.194],[-0.296,-0.209],[-0.305,-0.225],[-0.296,-0.24],[-0.287,0.424],[-0.269,0.424],[-0.278,0.409],[-0.287,0.393],[-0.269,0.393],[-0.278,0.378],[-0.287,0.362],[-0.269,0.362],[-0.278,0.347],[-0.287,0.331],[-0.287,-0.163],[-0.278,-0.178],[-0.287,-0.194],[-0.269,-0.194],[-0.278,-0.209],[-0.287,-0.225],[-0.269,-0.225],[-0.278,-0.24],[-0.287,-0.256],[-0.269,-0.256],[-0.26,0.439],[-0.243,0.439],[-0.251,0.424],[-0.26,0.409],[-0.243,0.409],[-0.251,0.393],[-0.26,0.378],[-0.243,0.378],[-0.26,-0.209],[-0.243,-0.209],[-0.251,-0.225],[-0.26,-0.24],[-0.243,-0.24],[-0.251,-0.256],[-0.26,-0.271],[-0.243,-0.271],[-0.26,-0.271],[-0.216,0.455],[-0.225,0.439],[-0.234,0.424],[-0.216,0.424],[-0.225,0.409],[-0.234,0.393],[-0.216,0.393],[-0.216,0.208],[-0.216,0.177],[-0.216,0.146],[-0.225,0.131],[-0.216,0.115],[-0.225,0.1],[-0.216,0.084],[-0.225,0.069],[-0.216,0.053],[-0.225,0.038],[-0.216,0.022],[-0.216,-0.008],[-0.216,-0.039],[-0.234,-0.225],[-0.216,-0.225],[-0.225,-0.24],[-0.234,-0.256],[-0.216,-0.256],[-0.225,-0.271],[-0.216,-0.286],[-0.189,0.563],[-0.189,0.532],[-0.189,0.501],[-0.198,0.455],[-0.207,0.439],[-0.189,0.439],[-0.198,0.424],[-0.207,0.409],[-0.189,0.409],[-0.198,0.393],[-0.189,0.285],[-0.198,0.27],[-0.207,0.254],[-0.189,0.254],[-0.198,0.239],[-0.207,0.223],[-0.189,0.223],[-0.198,0.208],[-0.207,0.192],[-0.189,0.192],[-0.198,0.177],[-0.207,0.161],[-0.189,0.161],[-0.198,0.146],[-0.207,0.131],[-0.189,0.131],[-0.198,0.115],[-0.207,0.1],[-0.189,0.1],[-0.198,0.084],[-0.207,0.069],[-0.189,0.069],[-0.198,0.053],[-0.207,0.038],[-0.189,0.038],[-0.198,0.022],[-0.207,0.007],[-0.189,0.007],[-0.198,-0.008],[-0.207,-0.024],[-0.189,-0.024],[-0.198,-0.039],[-0.207,-0.055],[-0.189,-0.055],[-0.198,-0.07],[-0.207,-0.086],[-0.189,-0.086],[-0.198,-0.101],[-0.189,-0.117],[-0.189,-0.147],[-0.207,-0.24],[-0.189,-0.24],[-0.198,-0.256],[-0.207,-0.271],[-0.189,-0.271],[-0.198,-0.286],[-0.189,-0.302],[-0.189,-0.333],[-0.189,-0.364],[-0.189,-0.394],[-0.18,0.578],[-0.163,0.578],[-0.172,0.563],[-0.18,0.548],[-0.163,0.548],[-0.172,0.532],[-0.18,0.517],[-0.163,0.517],[-0.172,0.501],[-0.172,0.47],[-0.18,0.455],[-0.163,0.455],[-0.172,0.439],[-0.18,0.424],[-0.163,0.424],[-0.172,0.409],[-0.163,0.362],[-0.172,0.347],[-0.18,0.331],[-0.163,0.331],[-0.172,0.316],[-0.18,0.3],[-0.163,0.3],[-0.172,0.285],[-0.18,0.27],[-0.163,0.27],[-0.172,0.254],[-0.18,0.239],[-0.163,0.239],[-0.172,0.223],[-0.18,0.208],[-0.172,0.192],[-0.18,0.177],[-0.18,0.146],[-0.18,0.115],[-0.18,0.084],[-0.18,0.053],[-0.18,0.022],[-0.18,-0.008],[-0.172,-0.024],[-0.18,-0.039],[-0.172,-0.055],[-0.18,-0.07],[-0.163,-0.07],[-0.172,-0.086],[-0.18,-0.101],[-0.163,-0.101],[-0.172,-0.117],[-0.18,-0.132],[-0.163,-0.132],[-0.172,-0.147],[-0.172,-0.147],[-0.18,-0.163],[-0.163,-0.163],[-0.172,-0.178],[-0.163,-0.194],[-0.172,-0.24],[-0.18,-0.256],[-0.163,-0.256],[-0.172,-0.271],[-0.18,-0.286],[-0.163,-0.286],[-0.172,-0.302],[-0.172,-0.333],[-0.18,-0.348],[-0.163,-0.348],[-0.172,-0.364],[-0.18,-0.379],[-0.163,-0.379],[-0.172,-0.394],[-0.18,-0.41],[-0.163,-0.41],[-0.145,0.578],[-0.154,0.563],[-0.145,0.548],[-0.154,0.532],[-0.145,0.517],[-0.154,0.501],[-0.154,0.47],[-0.145,0.455],[-0.154,0.439],[-0.145,0.424],[-0.154,0.409],[-0.145,0.393],[-0.154,0.378],[-0.145,0.362],[-0.154,0.347],[-0.145,0.331],[-0.154,0.316],[-0.145,0.3],[-0.154,0.285],[-0.154,-0.117],[-0.145,-0.132],[-0.154,-0.147],[-0.145,-0.163],[-0.154,-0.178],[-0.145,-0.194],[-0.154,-0.209],[-0.145,-0.225],[-0.145,-0.256],[-0.145,-0.256],[-0.154,-0.271],[-0.145,-0.286],[-0.154,-0.302],[-0.154,-0.333],[-0.145,-0.348],[-0.154,-0.364],[-0.145,-0.379],[-0.154,-0.394],[-0.145,-0.41],[-0.127,0.578],[-0.136,0.563],[-0.118,0.563],[-0.127,0.548],[-0.136,0.532],[-0.118,0.532],[-0.127,0.517],[-0.136,0.501],[-0.118,0.501],[-0.127,0.486],[-0.136,0.47],[-0.118,0.47],[-0.127,0.455],[-0.136,0.439],[-0.118,0.439],[-0.127,0.424],[-0.136,0.409],[-0.118,0.409],[-0.127,0.393],[-0.136,0.378],[-0.118,0.378],[-0.127,0.362],[-0.136,0.347],[-0.136,0.316],[-0.136,-0.178],[-0.127,-0.194],[-0.136,-0.209],[-0.118,-0.209],[-0.127,-0.225],[-0.136,-0.24],[-0.118,-0.24],[-0.127,-0.256],[-0.136,-0.271],[-0.118,-0.271],[-0.127,-0.286],[-0.136,-0.302],[-0.118,-0.302],[-0.127,-0.317],[-0.136,-0.333],[-0.118,-0.333],[-0.127,-0.348],[-0.136,-0.364],[-0.118,-0.364],[-0.127,-0.379],[-0.136,-0.394],[-0.118,-0.394],[-0.127,-0.41],[-0.136,-0.425],[-0.118,-0.425],[-0.127,-0.441],[-0.136,-0.456],[-0.118,-0.456],[-0.127,-0.472],[-0.136,-0.487],[-0.118,-0.487],[-0.127,-0.503],[-0.136,-0.518],[-0.118,-0.518],[-0.127,-0.533],[-0.136,-0.549],[-0.118,-0.549],[-0.127,-0.564],[-0.136,-0.58],[-0.118,-0.58],[-0.127,-0.595],[-0.136,-0.611],[-0.118,-0.611],[-0.127,-0.626],[-0.136,-0.642],[-0.118,-0.642],[-0.127,-0.657],[-0.136,-0.672],[-0.118,-0.672],[-0.127,-0.688],[-0.136,-0.703],[-0.118,-0.703],[-0.118,-0.703],[-0.127,-0.719],[-0.136,-0.734],[-0.118,-0.734],[-0.127,-0.75],[-0.109,0.578],[-0.092,0.578],[-0.101,0.563],[-0.109,0.548],[-0.092,0.548],[-0.101,0.532],[-0.109,0.517],[-0.092,0.517],[-0.101,0.501],[-0.109,0.486],[-0.092,0.486],[-0.101,0.47],[-0.109,0.455],[-0.092,0.455],[-0.101,0.439],[-0.109,0.424],[-0.092,0.424],[-0.101,0.409],[-0.109,0.393],[-0.109,-0.225],[-0.101,-0.24],[-0.109,-0.256],[-0.092,-0.256],[-0.101,-0.271],[-0.109,-0.286],[-0.092,-0.286],[-0.101,-0.302],[-0.109,-0.317],[-0.092,-0.317],[-0.101,-0.333],[-0.109,-0.348],[-0.092,-0.348],[-0.101,-0.364],[-0.109,-0.379],[-0.092,-0.379],[-0.101,-0.394],[-0.109,-0.41],[-0.092,-0.41],[-0.109,-0.441],[-0.109,-0.472],[-0.109,-0.503],[-0.109,-0.533],[-0.109,-0.564],[-0.109,-0.595],[-0.109,-0.626],[-0.109,-0.657],[-0.109,-0.688],[-0.109,-0.719],[-0.109,-0.75],[-0.074,0.578],[-0.083,0.563],[-0.065,0.563],[-0.074,0.548],[-0.083,0.532],[-0.065,0.532],[-0.074,0.517],[-0.083,0.501],[-0.065,0.501],[-0.074,0.486],[-0.083,0.47],[-0.065,0.47],[-0.074,0.455],[-0.083,0.439],[-0.065,0.439],[-0.074,0.424],[-0.083,0.409],[-0.083,-0.24],[-0.074,-0.256],[-0.083,-0.271],[-0.065,-0.271],[-0.074,-0.286],[-0.083,-0.302],[-0.065,-0.302],[-0.074,-0.317],[-0.083,-0.333],[-0.065,-0.333],[-0.074,-0.348],[-0.083,-0.364],[-0.065,-0.364],[-0.074,-0.379],[-0.083,-0.394],[-0.065,-0.394],[-0.074,-0.41],[-0.056,0.578],[-0.038,0.578],[-0.047,0.563],[-0.056,0.548],[-0.038,0.548],[-0.047,0.532],[-0.056,0.517],[-0.038,0.517],[-0.047,0.501],[-0.056,0.486],[-0.038,0.486],[-0.047,0.47],[-0.056,0.455],[-0.038,0.455],[-0.047,0.439],[-0.047,-0.271],[-0.056,-0.286],[-0.038,-0.286],[-0.047,-0.302],[-0.056,-0.317],[-0.038,-0.317],[-0.047,-0.333],[-0.056,-0.348],[-0.038,-0.348],[-0.047,-0.364],[-0.056,-0.379],[-0.038,-0.379],[-0.047,-0.394],[-0.056,-0.41],[-0.038,-0.41],[-0.021,0.733],[-0.021,0.702],[-0.021,0.671],[-0.021,0.64],[-0.021,0.609],[-0.021,0.578],[-0.03,0.563],[-0.021,0.548],[-0.03,0.532],[-0.021,0.517],[-0.03,0.501],[-0.021,0.486],[-0.03,0.47],[-0.021,0.455],[-0.03,0.439],[-0.03,-0.271],[-0.021,-0.286],[-0.03,-0.302],[-0.021,-0.317],[-0.03,-0.333],[-0.021,-0.348],[-0.03,-0.364],[-0.021,-0.379],[-0.03,-0.394],[-0.021,-0.41],[-0.012,0.748],[0.006,0.748],[-0.003,0.733],[-0.012,0.717],[0.006,0.717],[-0.003,0.702],[-0.012,0.687],[0.006,0.687],[-0.003,0.671],[-0.012,0.656],[0.006,0.656],[-0.003,0.64],[-0.012,0.625],[0.006,0.625],[-0.003,0.609],[-0.012,0.594],[0.006,0.594],[-0.003,0.578],[-0.012,0.563],[0.006,0.563],[-0.003,0.548],[-0.012,0.532],[0.006,0.532],[-0.003,0.517],[-0.012,0.501],[0.006,0.501],[-0.003,0.486],[-0.012,0.47],[0.006,0.47],[-0.003,0.455],[-0.012,0.439],[0.006,0.439],[-0.012,-0.271],[0.006,-0.271],[-0.003,-0.286],[-0.012,-0.302],[0.006,-0.302],[-0.003,-0.317],[-0.012,-0.333],[0.006,-0.333],[-0.003,-0.348],[-0.012,-0.364],[0.006,-0.364],[-0.003,-0.379],[-0.012,-0.394],[0.006,-0.394],[-0.003,-0.41],[-0.012,-0.425],[0.006,-0.425],[-0.003,-0.441],[-0.012,-0.456],[0.006,-0.456],[-0.003,-0.472],[-0.012,-0.487],[0.006,-0.487],[-0.003,-0.503],[-0.012,-0.518],[0.006,-0.518],[-0.003,-0.533],[-0.012,-0.549],[0.006,-0.549],[-0.003,-0.564],[-0.012,-0.58],[0.006,-0.58],[-0.003,-0.595],[-0.012,-0.611],[0.006,-0.611],[-0.003,-0.626],[-0.012,-0.642],[0.006,-0.642],[-0.003,-0.657],[-0.012,-0.672],[0.006,-0.672],[-0.003,-0.688],[-0.012,-0.703],[0.006,-0.703],[-0.003,-0.719],[-0.012,-0.734],[0.006,-0.734],[-0.003,-0.75],[0.015,0.733],[0.015,0.702],[0.015,0.671],[0.015,0.64],[0.015,0.609],[0.015,0.578],[0.033,0.578],[0.024,0.563],[0.015,0.548],[0.033,0.548],[0.024,0.532],[0.015,0.517],[0.033,0.517],[0.024,0.501],[0.015,0.486],[0.033,0.486],[0.024,0.47],[0.015,0.455],[0.033,0.455],[0.024,0.439],[0.024,-0.271],[0.015,-0.286],[0.033,-0.286],[0.024,-0.302],[0.015,-0.317],[0.033,-0.317],[0.024,-0.333],[0.015,-0.348],[0.033,-0.348],[0.024,-0.364],[0.015,-0.379],[0.033,-0.379],[0.024,-0.394],[0.015,-0.41],[0.033,-0.41],[0.015,-0.441],[0.015,-0.472],[0.015,-0.503],[0.015,-0.533],[0.015,-0.564],[0.015,-0.595],[0.015,-0.626],[0.015,-0.657],[0.015,-0.688],[0.015,-0.719],[0.015,-0.75],[0.05,0.578],[0.041,0.563],[0.059,0.563],[0.05,0.548],[0.041,0.532],[0.059,0.532],[0.05,0.517],[0.041,0.501],[0.059,0.501],[0.05,0.486],[0.041,0.47],[0.059,0.47],[0.05,0.455],[0.041,0.439],[0.059,0.439],[0.041,-0.271],[0.059,-0.271],[0.05,-0.286],[0.041,-0.302],[0.059,-0.302],[0.05,-0.317],[0.041,-0.333],[0.059,-0.333],[0.05,-0.348],[0.041,-0.364],[0.059,-0.364],[0.05,-0.379],[0.041,-0.394],[0.059,-0.394],[0.05,-0.41],[0.068,0.578],[0.086,0.578],[0.077,0.563],[0.068,0.548],[0.086,0.548],[0.077,0.532],[0.068,0.517],[0.086,0.517],[0.077,0.501],[0.068,0.486],[0.086,0.486],[0.077,0.47],[0.068,0.455],[0.086,0.455],[0.077,0.439],[0.068,0.424],[0.086,0.424],[0.068,-0.256],[0.086,-0.256],[0.077,-0.271],[0.068,-0.286],[0.086,-0.286],[0.077,-0.302],[0.068,-0.317],[0.086,-0.317],[0.077,-0.333],[0.068,-0.348],[0.086,-0.348],[0.077,-0.364],[0.068,-0.379],[0.086,-0.379],[0.077,-0.394],[0.068,-0.41],[0.086,-0.41],[0.104,0.578],[0.095,0.563],[0.112,0.563],[0.104,0.548],[0.095,0.532],[0.112,0.532],[0.104,0.517],[0.095,0.501],[0.112,0.501],[0.104,0.486],[0.095,0.47],[0.112,0.47],[0.104,0.455],[0.095,0.439],[0.112,0.439],[0.104,0.424],[0.095,0.409],[0.112,0.409],[0.104,0.393],[0.112,0.378],[0.112,-0.209],[0.104,-0.225],[0.095,-0.24],[0.112,-0.24],[0.104,-0.256],[0.095,-0.271],[0.112,-0.271],[0.104,-0.286],[0.095,-0.302],[0.112,-0.302],[0.104,-0.317],[0.095,-0.333],[0.112,-0.333],[0.104,-0.348],[0.095,-0.364],[0.112,-0.364],[0.104,-0.379],[0.095,-0.394],[0.112,-0.394],[0.104,-0.41],[0.112,-0.425],[0.104,-0.441],[0.112,-0.456],[0.104,-0.472],[0.112,-0.487],[0.104,-0.503],[0.112,-0.518],[0.104,-0.533],[0.112,-0.549],[0.104,-0.564],[0.112,-0.58],[0.104,-0.595],[0.112,-0.611],[0.104,-0.626],[0.112,-0.642],[0.104,-0.657],[0.112,-0.672],[0.104,-0.688],[0.112,-0.703],[0.104,-0.719],[0.112,-0.734],[0.104,-0.75],[0.121,0.578],[0.13,0.563],[0.121,0.548],[0.13,0.532],[0.121,0.517],[0.13,0.501],[0.121,0.486],[0.13,0.47],[0.121,0.455],[0.13,0.439],[0.121,0.424],[0.13,0.409],[0.121,0.393],[0.13,0.378],[0.121,0.362],[0.13,0.347],[0.13,-0.178],[0.121,-0.194],[0.13,-0.209],[0.121,-0.225],[0.13,-0.24],[0.121,-0.256],[0.13,-0.271],[0.121,-0.286],[0.13,-0.302],[0.121,-0.317],[0.13,-0.333],[0.121,-0.348],[0.13,-0.364],[0.121,-0.379],[0.13,-0.394],[0.121,-0.41],[0.13,-0.425],[0.121,-0.441],[0.13,-0.456],[0.121,-0.472],[0.13,-0.487],[0.121,-0.503],[0.13,-0.518],[0.121,-0.533],[0.13,-0.549],[0.121,-0.564],[0.13,-0.58],[0.121,-0.595],[0.13,-0.611],[0.121,-0.626],[0.13,-0.642],[0.121,-0.657],[0.13,-0.672],[0.121,-0.688],[0.13,-0.703],[0.121,-0.719],[0.13,-0.734],[0.121,-0.75],[0.139,0.578],[0.157,0.578],[0.148,0.563],[0.139,0.548],[0.157,0.548],[0.148,0.532],[0.139,0.517],[0.157,0.517],[0.148,0.501],[0.148,0.47],[0.139,0.455],[0.157,0.455],[0.148,0.439],[0.139,0.424],[0.157,0.424],[0.139,0.393],[0.148,0.378],[0.139,0.362],[0.157,0.362],[0.148,0.347],[0.139,0.331],[0.157,0.331],[0.157,0.331],[0.148,0.316],[0.157,0.3],[0.148,0.285],[0.157,0.27],[0.157,-0.101],[0.148,-0.117],[0.157,-0.132],[0.148,-0.147],[0.139,-0.163],[0.157,-0.163],[0.148,-0.178],[0.139,-0.194],[0.157,-0.194],[0.148,-0.209],[0.139,-0.225],[0.139,-0.256],[0.157,-0.256],[0.148,-0.271],[0.139,-0.286],[0.157,-0.286],[0.148,-0.302],[0.148,-0.333],[0.139,-0.348],[0.157,-0.348],[0.148,-0.364],[0.139,-0.379],[0.157,-0.379],[0.148,-0.394],[0.139,-0.41],[0.157,-0.41],[0.139,-0.441],[0.139,-0.472],[0.139,-0.503],[0.139,-0.533],[0.139,-0.564],[0.139,-0.595],[0.139,-0.626],[0.139,-0.657],[0.139,-0.688],[0.139,-0.719],[0.139,-0.75],[0.175,0.578],[0.166,0.563],[0.183,0.563],[0.175,0.548],[0.166,0.532],[0.183,0.532],[0.175,0.517],[0.166,0.501],[0.183,0.501],[0.166,0.47],[0.183,0.47],[0.175,0.455],[0.166,0.439],[0.183,0.439],[0.175,0.424],[0.166,0.409],[0.183,0.409],[0.166,0.347],[0.175,0.331],[0.166,0.316],[0.183,0.316],[0.175,0.3],[0.166,0.285],[0.183,0.285],[0.175,0.27],[0.166,0.254],[0.183,0.254],[0.175,0.239],[0.166,0.223],[0.183,0.223],[0.175,0.208],[0.183,0.192],[0.175,0.177],[0.183,0.161],[0.175,0.146],[0.183,0.131],[0.183,0.1],[0.183,0.069],[0.183,0.038],[0.175,0.022],[0.183,0.007],[0.175,-0.008],[0.183,-0.024],[0.183,-0.024],[0.175,-0.039],[0.166,-0.055],[0.183,-0.055],[0.175,-0.07],[0.166,-0.086],[0.183,-0.086],[0.175,-0.101],[0.166,-0.117],[0.183,-0.117],[0.175,-0.132],[0.166,-0.147],[0.183,-0.147],[0.175,-0.163],[0.166,-0.178],[0.166,-0.24],[0.183,-0.24],[0.175,-0.256],[0.166,-0.271],[0.183,-0.271],[0.175,-0.286],[0.166,-0.302],[0.183,-0.302],[0.166,-0.333],[0.183,-0.333],[0.175,-0.348],[0.166,-0.364],[0.183,-0.364],[0.175,-0.379],[0.166,-0.394],[0.183,-0.394],[0.175,-0.41],[0.192,0.578],[0.192,0.548],[0.192,0.517],[0.192,0.455],[0.21,0.455],[0.201,0.439],[0.192,0.424],[0.21,0.424],[0.201,0.409],[0.21,0.393],[0.192,0.3],[0.192,0.27],[0.201,0.254],[0.192,0.239],[0.21,0.239],[0.201,0.223],[0.192,0.208],[0.21,0.208],[0.201,0.192],[0.192,0.177],[0.21,0.177],[0.201,0.161],[0.192,0.146],[0.21,0.146],[0.201,0.131],[0.192,0.115],[0.21,0.115],[0.201,0.1],[0.192,0.084],[0.21,0.084],[0.201,0.069],[0.192,0.053],[0.21,0.053],[0.201,0.038],[0.192,0.022],[0.21,0.022],[0.201,0.007],[0.192,-0.008],[0.21,-0.008],[0.201,-0.024],[0.192,-0.039],[0.21,-0.039],[0.201,-0.055],[0.192,-0.07],[0.21,-0.07],[0.201,-0.086],[0.192,-0.101],[0.192,-0.132],[0.21,-0.225],[0.201,-0.24],[0.192,-0.256],[0.21,-0.256],[0.201,-0.271],[0.192,-0.286],[0.21,-0.286],[0.192,-0.348],[0.192,-0.379],[0.192,-0.41],[0.219,0.439],[0.237,0.439],[0.228,0.424],[0.219,0.409],[0.237,0.409],[0.228,0.393],[0.237,0.378],[0.219,0.192],[0.219,0.161],[0.219,0.131],[0.219,0.1],[0.219,0.069],[0.219,0.038],[0.219,0.007],[0.219,-0.024],[0.237,-0.209],[0.228,-0.225],[0.219,-0.24],[0.237,-0.24],[0.228,-0.256],[0.219,-0.271],[0.237,-0.271],[0.228,-0.286],[0.254,0.439],[0.246,0.424],[0.254,0.409],[0.246,0.393],[0.254,0.378],[0.254,-0.209],[0.246,-0.225],[0.254,-0.24],[0.246,-0.256],[0.254,-0.271],[0.263,0.424],[0.281,0.424],[0.272,0.409],[0.263,0.393],[0.281,0.393],[0.272,0.378],[0.263,0.362],[0.281,0.362],[0.272,0.347],[0.272,-0.178],[0.263,-0.194],[0.281,-0.194],[0.272,-0.209],[0.263,-0.225],[0.281,-0.225],[0.272,-0.24],[0.263,-0.256],[0.281,-0.256],[0.29,0.409],[0.308,0.409],[0.299,0.393],[0.29,0.378],[0.308,0.378],[0.299,0.362],[0.29,0.347],[0.308,0.347],[0.299,0.331],[0.308,0.316],[0.308,-0.147],[0.299,-0.163],[0.29,-0.178],[0.308,-0.178],[0.299,-0.194],[0.29,-0.209],[0.308,-0.209],[0.299,-0.225],[0.29,-0.24],[0.308,-0.24],[0.317,0.393],[0.325,0.378],[0.317,0.362],[0.334,0.362],[0.325,0.347],[0.317,0.331],[0.334,0.331],[0.325,0.316],[0.317,0.3],[0.334,0.3],[0.325,0.285],[0.334,0.27],[0.325,-0.117],[0.317,-0.132],[0.334,-0.132],[0.325,-0.147],[0.317,-0.163],[0.334,-0.163],[0.325,-0.178],[0.317,-0.194],[0.334,-0.194],[0.325,-0.209],[0.317,-0.225],[0.334,-0.225],[0.343,0.378],[0.352,0.362],[0.343,0.347],[0.361,0.347],[0.352,0.331],[0.343,0.316],[0.361,0.316],[0.352,0.3],[0.343,0.285],[0.361,0.285],[0.352,0.27],[0.343,0.254],[0.361,0.254],[0.352,0.239],[0.361,0.223],[0.361,-0.055],[0.361,-0.086],[0.352,-0.101],[0.343,-0.117],[0.361,-0.117],[0.352,-0.132],[0.343,-0.147],[0.361,-0.147],[0.352,-0.163],[0.343,-0.178],[0.361,-0.178],[0.352,-0.194],[0.343,-0.209],[0.37,0.362],[0.379,0.347],[0.37,0.331],[0.379,0.316],[0.37,0.3],[0.379,0.285],[0.37,0.27],[0.379,0.254],[0.37,0.239],[0.379,0.223],[0.37,0.208],[0.379,0.192],[0.379,-0.024],[0.37,-0.039],[0.379,-0.055],[0.37,-0.07],[0.379,-0.086],[0.37,-0.101],[0.379,-0.117],[0.37,-0.132],[0.379,-0.147],[0.37,-0.163],[0.379,-0.178],[0.37,-0.194],[0.388,0.331],[0.396,0.316],[0.388,0.3],[0.405,0.3],[0.396,0.285],[0.388,0.27],[0.405,0.27],[0.396,0.254],[0.388,0.239],[0.405,0.239],[0.396,0.223],[0.388,0.208],[0.405,0.208],[0.396,0.192],[0.388,0.177],[0.405,0.177],[0.396,0.161],[0.388,0.146],[0.405,0.146],[0.396,0.131],[0.388,0.115],[0.405,0.115],[0.396,0.1],[0.405,0.084],[0.396,0.069],[0.388,0.053],[0.405,0.053],[0.396,0.038],[0.388,0.022],[0.405,0.022],[0.396,0.007],[0.388,-0.008],[0.405,-0.008],[0.396,-0.024],[0.388,-0.039],[0.405,-0.039],[0.396,-0.055],[0.388,-0.07],[0.405,-0.07],[0.396,-0.086],[0.388,-0.101],[0.405,-0.101],[0.396,-0.117],[0.388,-0.132],[0.405,-0.132],[0.396,-0.147],[0.388,-0.163],[0.423,0.3],[0.414,0.285],[0.432,0.285],[0.423,0.27],[0.414,0.254],[0.432,0.254],[0.423,0.239],[0.414,0.223],[0.432,0.223],[0.423,0.208],[0.414,0.192],[0.432,0.192],[0.423,0.177],[0.414,0.161],[0.432,0.161],[0.423,0.146],[0.414,0.131],[0.432,0.131],[0.423,0.115],[0.414,0.1],[0.432,0.1],[0.423,0.084],[0.414,0.069],[0.432,0.069],[0.423,0.053],[0.414,0.038],[0.432,0.038],[0.423,0.022],[0.414,0.007],[0.432,0.007],[0.423,-0.008],[0.414,-0.024],[0.432,-0.024],[0.423,-0.039],[0.414,-0.055],[0.432,-0.055],[0.423,-0.07],[0.414,-0.086],[0.432,-0.086],[0.423,-0.101],[0.414,-0.117],[0.432,-0.117],[0.423,-0.132],[0.414,-0.147],[0.441,0.27],[0.45,0.254],[0.441,0.239],[0.459,0.239],[0.45,0.223],[0.441,0.208],[0.459,0.208],[0.45,0.192],[0.441,0.177],[0.459,0.177],[0.45,0.161],[0.441,0.146],[0.459,0.146],[0.45,0.131],[0.441,0.115],[0.459,0.115],[0.45,0.1],[0.441,0.084],[0.459,0.084],[0.45,0.069],[0.441,0.053],[0.459,0.053],[0.45,0.038],[0.441,0.022],[0.459,0.022],[0.45,0.007],[0.441,-0.008],[0.459,-0.008],[0.45,-0.024],[0.441,-0.039],[0.459,-0.039],[0.45,-0.055],[0.441,-0.07],[0.459,-0.07],[0.45,-0.086],[0.441,-0.101],[0.467,0.223],[0.476,0.208],[0.467,0.192],[0.476,0.177],[0.467,0.161],[0.485,0.161],[0.476,0.146],[0.467,0.131],[0.485,0.131],[0.476,0.115],[0.467,0.1],[0.485,0.1],[0.476,0.084],[0.467,0.069],[0.485,0.069],[0.476,0.053],[0.467,0.038],[0.485,0.038],[0.476,0.022],[0.467,0.007],[0.485,0.007],[0.476,-0.008],[0.467,-0.024],[0.476,-0.039],[0.467,-0.055],[0.494,0.115],[0.494,0.084],[0.494,0.053]]}
F = dict(S1=0, S2=55, S4=123, S5=196, S6=268, S7=342, S8=404, S9=465); END = 534
sky(0, '3d4684', '28306a', '161d4c', '0b1030')
def nt_(n, c, m=.05): return toon(n, hx(c), mottle=m)
NBD = [nt_('nb%d' % i, c) for i, c in enumerate(('4a5486', '3f4a7c', '56608f', '46507f', '3a4474'))]; NBW = [nt_('nw%d' % i, c) for i, c in enumerate(('6474ac', '5a6aa4'))]
NSEA = nt_('nsea', '2f4a86', .12); NHILL = nt_('nhill', '2c3a66'); NHILL2 = nt_('nhill2', '35447a'); NPAVE = ground_mat('npave', hx('5f5d78'), slab=(1.2, 1.2), mortar=.8)
NAL = nt_('nal', 'dfe4f4'); NAL2 = nt_('nal2', 'b9c2e0'); LW = glow('litw', hx('ffd98a'), 1.0); LC = glow('litcool', hx('bcd8ff'), 1.0); PSC = glow('psc', hx('d8ecff'), 1.0); REDL = glow('redlt', hx('ff6a5a'), 1.0)
FC = [hx(c) for c in ('ffd35a', 'ff7a6a', '7fe0c4', 'ff9ad0', '8fc4ff', 'fff0c8', 'ffae4a', 'b9a0ff')]
def fmat(nm, soft=False):
    mt = bpy.data.materials.new(nm); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear()
    oi = n.nodes.new('ShaderNodeObjectInfo'); em = n.nodes.new('ShaderNodeEmission'); tr = n.nodes.new('ShaderNodeBsdfTransparent'); mx = n.nodes.new('ShaderNodeMixShader'); o = n.nodes.new('ShaderNodeOutputMaterial')
    n.links.new(oi.outputs['Color'], em.inputs['Color']); fac = oi.outputs['Alpha']
    if soft:
        tc_ = n.nodes.new('ShaderNodeTexCoord'); ln = n.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; mp = n.nodes.new('ShaderNodeMapRange'); mp.interpolation_type = 'SMOOTHSTEP'
        mp.inputs['From Min'].default_value = 0; mp.inputs['From Max'].default_value = 1; mp.inputs['To Min'].default_value = .5; mp.inputs['To Max'].default_value = 0
        ml = n.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; n.links.new(tc_.outputs['Object'], ln.inputs[0]); n.links.new(ln.outputs['Value'], mp.inputs['Value']); n.links.new(mp.outputs['Result'], ml.inputs[0]); n.links.new(fac, ml.inputs[1]); fac = ml.outputs[0]
    n.links.new(fac, mx.inputs[0]); n.links.new(tr.outputs[0], mx.inputs[1]); n.links.new(em.outputs[0], mx.inputs[2]); n.links.new(mx.outputs[0], o.inputs['Surface']); mt.blend_method = 'BLEND'; return mt
FM = fmat('fwm'); FH = fmat('fwh', True); OFF = '1'
RF = random.Random(77)
def raymesh(nm, n, r0, w, seed, head=.03, willow=0):
    rr = random.Random(seed); vs, fs = [], []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n; a = i * 2.39996 + rr.uniform(-.1, .1); q = math.sqrt(max(0, 1 - z * z)); d = Vector((q * math.cos(a), q * math.sin(a), z)); L = rr.uniform(.82, 1.0)
        u = d.cross(Vector((0.3, .9, .2))).normalized(); v = d.cross(u); pts = [(r0, .3), ((r0 + 1) / 2, .75), (1, 1)]; k = len(vs)
        for (t, ww) in pts:
            c = d * t * L - Vector((0, 0, willow * t * t))
            for j in range(3): an = j * 2.0944; vs.append(tuple(c + (u * math.cos(an) + v * math.sin(an)) * w * ww))
        for s_ in range(2):
            for j in range(3): a_ = k + s_ * 3 + j; b_ = k + s_ * 3 + (j + 1) % 3; fs.append((a_, b_, b_ + 3, a_ + 3))
        c = d * L * 1.02 - Vector((0, 0, willow)); k = len(vs); h = head
        vs += [tuple(c + Vector(p) * h) for p in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        fs += [(k + a1, k + b1, k + c1) for a1 in (0, 1) for b1 in (2, 3) for c1 in (4, 5)]
    return mesh(nm, vs, fs, [FM], coll=NOINK)
def burst(nm, x, y, z, R_, c1, c2, per, ph, n=46, willow=0):
    t = f'(((frame+{ph})%{per})/{per})'; al = f'min(1,{t}*9)*min(1,max(0,(1-{t})*2.0))*{OFF}'
    g = f'(1-(1-min(1,{t}*1.9))**3)'
    for k, (o, s, c) in enumerate(((raymesh(nm + 'a', n, .42, .011, ph, .028, willow), 1.0, c1), (raymesh(nm + 'b', n // 2, .3, .013, ph + 1, .034), .56, c2), (prim('sph', nm + 'h', (0, 0, 0), (1, 1, 1), FH, coll=NOINK, seg=16), 1.15, c1))):
        o.location = (x, y, z); o.color = (*c, 1)
        for a in range(3): drv(o, 'scale', a, f'{R_ * s:.2f}*(.04+.96*{g})')
        drv(o, 'location', 2, f'{z}-{R_ * .22:.1f}*{t}*{t}'); drv(o, 'color', 3, f'{al}*{(1, 1, .55)[k]}')
    # launch comet
    lt = f'max(0,min(1,({t}-.80)/.2))'; o = prim('sph', nm + 'l', (x, y, 0), (.55, .55, 2.6), FM, coll=NOINK, seg=6); o.color = (*c1, 0); drv(o, 'location', 2, f'2+{z - 2:.1f}*{lt}'); drv(o, 'color', 3, f'(1 if {lt}>0.02 else 0)*{OFF}')
    for i in range(9):   # reflection on the water
        yy = y - 12 - i * 15; o = prim('box', f'{nm}r{i}', (x + RF.uniform(-6, 6), yy, -1.9), (RF.uniform(3, 9), .35 + .1 * i, .02), FM, coll=NOINK); o.color = (*(c1 if i % 2 else c2), 0); drv(o, 'color', 3, f'.8*{al}*(.6+.4*sin(frame*.7+{i * 2}))')
def lit(nm, x, y, w, d, h, nf, z0, face=-1, p=.6, col=None, nq=6):
    rr = random.Random(nm); bx = []
    for k in range(nf):
        for q in range(nq):
            if rr.random() < p: bx.append((x + (-.42 + .84 * q / (nq - 1)) * w, y + face * (d / 2 + .35), z0 + (k + .6) * h / nf, w * .09, .2, h / nf * .36, 0))
    if bx: boxes_obj(nm + 'li', bx, [col or LW], coll=NOINK)
def nt(nm, x, y, w, d, h, i=0, nf=12, z0=-2, face=-1, col=None, p=.55): tower(nm, x, y, w, d, h, NBD[i % 5], NBW[i % 2], 0, nf, z0, lit=False); lit(nm, x, y, w, d, h, nf, z0, face, p, col)
H_, b0 = begin('HARB', (0, 0, 0))
prim('plane', 'hsea', (0, 145, -2), (420, 150, 1), NSEA, coll=GROUND); prim('plane', 'hkg', (0, -45, 0), (420, 45, 1), NPAVE, coll=GROUND); prim('box', 'hqw', (0, .3, -1.1), (420, .3, 1.1), nt_('nq', '6a6a86'))
prim('plane', 'hig', (0, 360, -.2), (420, 66, 1), nt_('nig', '3a4468'), coll=GROUND)
boxes_obj('hrl', [(-120 + i * 2.4, -.5, .55, .09, .09, 1.1, 0) for i in range(120)] + [(23, -.5, 1.12, 288, .16, .1, 0), (23, -.5, .62, 288, .07, .06, 0)], [nt_('nrail', 'c9cfe6')])
for i in range(90):
    x, y = R.uniform(-210, 210), 6 + R.random() * 280; o = prim('box', f'hrp{i}', (x, y, -1.95), (R.uniform(2, 6), .22, .02), nt_('nrip', '5f7cc0', 0), coll=NOINK); drv(o, 'location', 0, f'{x:.1f}+2*sin(frame*0.05+{i})')
# --- Hong Kong Island: west is to the right when seen from Kowloon
rr = random.Random(9)
for i in range(30):
    x = -215 + i * 15 + rr.uniform(-3, 3)
    if abs(x + 8) < 74 and i % 2: continue
    nt(f'hi{i}', x, 372 + (i % 3) * 12, 13, 12, rr.uniform(44, 86), i, 11, col=(LC if i % 4 == 0 else None))
for i, (x, sx, h) in enumerate(((-190, 100, 84), (-80, 90, 104), (30, 110, 124), (130, 90, 112), (215, 90, 78))): hill(f'hh{i}', x, 480, sx, 40, h, NHILL if i % 2 else NHILL2, -2)
nt('ifc', 118, 345, 19, 19, 128, 2, 30); boxes_obj('ifcc', [(118, 345, 131, 15, 15, 10, 0)] + [(118 + dx, 345 + dy, 138, 1.6, 1.6, 9, 1) for dx in (-7, -3.5, 0, 3.5, 7) for dy in (-7, 7)], [NBD[2], NAL])
BX = 78; nm4 = nt_('nboc', '4f6aa6'); prim('box', 'boc', (BX, 350, 30), (8, 8, 32), nm4); prim('box', 'boc2', (BX + 3, 352, 76), (5, 5, 15), nm4); prim('cone', 'boc3', (BX + 3, 352, 96), (7, 7, 6), nm4, seg=4, rot=(0, 0, math.pi / 4))
for q in (1, 5): rod(f'bom{q}', (BX + q, 352, 98), (BX + q, 352, 116), .4, NAL)
for i in range(4):
    z = -2 + i * 16
    for k, (a, b) in enumerate((((-8, 0), (8, 16)), ((8, 0), (-8, 16)), ((-8, 16), (8, 16)))): rod(f'bx{i}{k}', (BX + a[0], 341.4, z + a[1]), (BX + b[0], 341.4, z + b[1]), .6, PSC, coll=NOINK)
for a, b in (((-2, 64), (8, 93)), ((8, 64), (-2, 93))): rod(f'by{a[0]}', (BX + a[0], 346.4, -2 + a[1]), (BX + b[0], 346.4, -2 + b[1]), .5, PSC, coll=NOINK)
tower('cp', 8, 420, 26, 26, 112, nt_('ncp', '8a6f4c'), nt_('ncps', '7a86b4'), .6, 22, -2, lit=False); prim('cone', 'cpt', (8, 420, 120), (15, 15, 11), nt_('ncpt', 'c99a4a'), seg=4, rot=(0, 0, .6 + math.pi / 4)); rod('cpm', (8, 420, 128), (8, 420, 154), .6, LW, coll=NOINK)
lit('cp', 8, 406, 22, 2, 108, 20, 0, -1, .5)
# --- Convention and Exhibition Centre: winged roof, glass front, countdown clock
def cec():
    def shell(nm, cy, z0, span, depth, h, bow, tip, n=36, m=7):
        vs, fs, mi = [], [], []
        for j in range(m + 1):
            v = j / m
            for i in range(n + 1):
                u = 2 * i / n - 1; vs.append((u * span / 2 * (1 - .14 * v), cy + bow * u * u * depth + v * depth, z0 + h * max(0, math.cos(u * math.pi / 2)) ** .8 * (.50 + .62 * math.sin(math.pi * min(.5, v * .62)) - .10 * v) + tip * abs(u) ** 3.2))
        k = n + 1
        for j in range(m):
            for i in range(n): fs.append((j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i)); mi.append((i // 2) % 2)
        b_ = len(vs)
        for i in range(k): x, y, z = vs[i]; vs.append((x, y + .4, z - 1.3))
        for i in range(n): fs.append((i, b_ + i, b_ + i + 1, i + 1)); mi.append(2)
        return mesh(nm, vs, fs, [NAL, NAL2, toon('white', hx('f4f1ea'))], mi)
    def curt(nm, cy, span, bow_d, z0, zf, n=40):
        vs, fs, mi = [], [], []
        for i in range(n + 1): u = 2 * i / n - 1; x = u * span / 2; y = cy + bow_d * u * u; vs += [(x, y, z0), (x, y, (z0 + zf(u)) / 2), (x, y, zf(u))]
        for i in range(n):
            for r in (0, 1): a = i * 3 + r; fs.append((a, a + 3, a + 4, a + 1)); mi.append((i * 5 + r * 3) % 3)
        return mesh(nm, vs, fs, [glow('cg1', hx('e8b868'), 1), glow('cg2', hx('c99a5c'), 1), nt_('cg3', '7f90c4')], mi)
    cs = lambda u: max(0, math.cos(u * math.pi / 2)) ** .8
    curt('g1', 8, 104, 24, 0, lambda u: 11 + 5.5 * cs(u)); curt('g2', 15, 74, 18, 14, lambda u: 19 + 7 * cs(u)); curt('g3', 22, 44, 12, 22, lambda u: 25.5 + 6 * cs(u))
    shell('r1', 3, 12.5, 132, 36, 11, .74, 6.5); shell('r2', 11, 20.5, 92, 32, 13, .62, 5.5); shell('r3', 19, 27, 56, 28, 14, .5, 4)
grp('CEC', (-8, 318, -1), 0, cec); nt('gh', -46, 392, 34, 14, 58, 0, 12); nt('rh', 34, 392, 34, 14, 62, 2, 12)
def crowd(nm, x, y, rz, k, seed, **kw):
    p = still(nm, x, y, rz, seed=seed, top='jacket', **kw); kid = kw.get('kid')
    if k == 1:
        reach(nm, 1, 2.05, .75); prim('box', nm + '_ph', (0, .03, -.31), (.045, .009, .085), toon('phone', hx('26262c')), parent=bpy.data.objects[nm + '_el1']); prim('box', nm + '_ps', (0, .03, -.31), (.038, .013, .074), PSC, parent=bpy.data.objects[nm + '_el1'], coll=NOINK)
    elif k == 2: reach(nm, 1, 2.75, .15, .12); reach(nm, -1, 2.75, .15, -.12); drv(bpy.data.objects[nm + '_sh1'], 'rotation_euler', 1, f'.2*sin(frame*.5+{seed})')
    elif k == 3: reach(nm, 1, 1.9, .1); drv(bpy.data.objects[nm + '_sh1'], 'rotation_euler', 0, f'1.95+.08*sin(frame*.3)')
    return p
def ride(nm, host, seed):   # child on a parent's shoulders
    h = bpy.data.objects[host].location; p = still(nm, h.x, h.y - .06, bpy.data.objects[host].rotation_euler[2], seed=seed, kid=True, sit=True, bag='', top='jacket', shadow=False); p.location.z = .98; reach(nm, 1, 2.6, .2); reach(nm, -1, 2.4, .2)
def lampp(nm, x, y, h=5.2):
    rod(nm + 'p', (x, y, 0), (x, y, h), .07, nt_('nlp', '7a80a0'), seg=8); prim('sph', nm + 'l', (x, y, h + .2), (.3, .3, .3), LC if False else LW, coll=NOINK, seg=12); o = prim('sph', nm + 'g', (x, y, h + .2), (1.4, 1.4, 1.4), FH, coll=NOINK, seg=14); o.color = (1, .85, .55, .8)
def nsign(nm, en, zh, x, y, z, w, col='23508a', rz=0, h=1.25, post=True):
    sign(nm, en, zh, (x, y, z), w, h, col=toon('ns' + col, hx(col)), txt=glow('nstx', hx('fff6e2'), 1), rot=(math.radians(90), 0, rz))
    if post:
        for s_ in (-1, 1): rod(f'{nm}p{s_}', (x + s_ * w * .4 * math.cos(rz), y + .1 + s_ * w * .4 * math.sin(rz), 0), (x + s_ * w * .4 * math.cos(rz), y + .1 + s_ * w * .4 * math.sin(rz), z), .06, nt_('nlp', '7a80a0'), seg=6)
END = 503
NDECK = ground_mat('ndeck', hx('7d6a62'), slab=(4.0, .32), mortar=.72)
prim('plane', 'hdeck', (0, -11, .015), (17, 11, 1), NDECK, coll=GROUND)
def dmat(nm, c0, c1, z0, z1):
    mt = bpy.data.materials.new(nm); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear()
    g = n.nodes.new('ShaderNodeNewGeometry'); s = n.nodes.new('ShaderNodeSeparateXYZ'); mp = n.nodes.new('ShaderNodeMapRange'); r = n.nodes.new('ShaderNodeValToRGB'); e = n.nodes.new('ShaderNodeEmission'); o = n.nodes.new('ShaderNodeOutputMaterial')
    n.links.new(g.outputs['Position'], s.inputs[0]); n.links.new(s.outputs['Z'], mp.inputs['Value']); mp.inputs['From Min'].default_value = z0; mp.inputs['From Max'].default_value = z1
    r.color_ramp.elements[0].color = (*hx(c0), 1); r.color_ramp.elements[1].color = (*hx(c1), 1); n.links.new(mp.outputs['Result'], r.inputs[0]); n.links.new(r.outputs[0], e.inputs['Color']); e.inputs['Strength'].default_value = 1.15; n.links.new(e.outputs[0], o.inputs[0]); return mt
OCT = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)); OF = [(a, b, c) for a in (0, 1) for b in (2, 3) for c in (4, 5)]
def vis(o, f0, f1):
    o.hide_render = True; o.keyframe_insert('hide_render', frame=-1); o.hide_render = f0 > 0; o.keyframe_insert('hide_render', frame=0); o.hide_render = False; o.keyframe_insert('hide_render', frame=f0); o.hide_render = True; o.keyframe_insert('hide_render', frame=f1 + 1)
def form(nm, seq, x, y, z, W, f0, f1, cols, rot=0, dot=.0042, hs=None):
    """seq: [(shape, morph start frame)] - 1,500 lights that fly from shape to shape"""
    hs = hs or [1] * len(seq); rt = empty(nm, (x, y, z)); drv(rt, 'location', 2, f'{z}+.8*sin(frame*.07)'); rt.rotation_euler[2] = rot; r = W * dot; rr = random.Random(5)
    dep = [rr.uniform(-1, 1) for _ in range(1500)]
    def co(s, k): return [(p[0] * W * k + o[0] * r, dep[i] + o[1] * r, p[1] * W * k + o[2] * r) for i, p in enumerate(PTS[s]) for o in OCT]
    fs = [(i * 6 + a, i * 6 + b, i * 6 + c) for i in range(1500) for a, b, c in OF]
    ob = mesh(nm + 'd', co(seq[0][0], hs[0]), fs, [dmat(nm + 'm', *cols, z - W * .24, z + W * .24)], coll=NOINK); ob.parent = rt; ob.shape_key_add(name='B')
    for j, (s, f) in enumerate(seq[1:]):
        k = ob.shape_key_add(name=f'k{j}')
        for v, c in zip(k.data, co(s, hs[j + 1])): v.co = c
        nx = seq[j + 2][1] if j + 2 < len(seq) else 9999
        t = f'max(0,min(1,(frame-{f})/15))'; u = f'max(0,min(1,(frame-{nx})/15))'
        fc = k.driver_add('value'); fc.driver.expression = f'({t}*{t}*(3-2*{t}))*(1-{u}*{u}*(3-2*{u}))'
    vis(ob, f0, f1)
    for i in range(26):
        yy = y - 26 - i * 7; o = prim('box', f'{nm}rf{i}', (x + RF.uniform(-.34, .34) * W, yy, -1.9), (RF.uniform(2, 7), .3 + .05 * i * .5, .02), FM, coll=NOINK); o.color = (*hx(cols[i % 2]), .6); drv(o, 'color', 3, f'.45+.35*sin(frame*.5+{i * 2})'); vis(o, f0, f1)
    o = prim('sph', nm + 'gl', (x, y + 8, z), (W * .8, 4, W * .5), FH, coll=NOINK, seg=20); o.color = (*hx(cols[0]), .34); vis(o, f0, f1); return rt
def pyro(nm, x, y, z, R_, c1, c2, per, ph, f0, f1, n=40, willow=.35):
    t = f'(((frame+{ph})%{per})/{per})'; al = f'min(1,{t}*9)*min(1,max(0,(1-{t})*2.0))'; g = f'(1-(1-min(1,{t}*1.9))**3)'
    for k, (o, s, c) in enumerate(((raymesh(nm + 'a', n, .42, .013, ph, .034, willow), 1.0, c1), (raymesh(nm + 'b', n // 2, .3, .015, ph + 1, .04), .56, c2), (prim('sph', nm + 'h', (0, 0, 0), (1, 1, 1), FH, coll=NOINK, seg=16), 1.15, c1))):
        o.location = (x, y, z); o.color = (*c, 1); drv(o, 'color', 3, f'{al}*{(1, 1, .6)[k]}'); drv(o, 'location', 2, f'{z}-{R_ * .25:.1f}*{t}*{t}'); vis(o, f0, f1)
        for a in range(3): drv(o, 'scale', a, f'{R_ * s:.2f}*(.04+.96*{g})')
def ring(nm, x, y, z, w, h, f0, f1, n=12, R_=13):
    for i in range(n):
        a = -.15 + i * (math.pi + .3) / (n - 1); pyro(f'{nm}{i}', x + w * math.cos(a), y - 3, z + h * math.sin(a), R_ * (1, .8, 1.15)[i % 3], FC[(0, 5, 1)[i % 3]], FC[(6, 0, 3)[i % 3]], (30, 34, 27)[i % 3], (i * 11) % 30 + 8, f0, f1)
GP = ('ff8a4a', 'ffe27a'); PK = ('ff6f9a', 'ffd08a'); BL = ('6fd0ff', 'e8f4ff'); RD = ('ff5a4a', 'ffb04a')
FY = 205
form('fA', [('n5000', 0), ('pm8', 30)], 0, FY, 104, 140, 0, 69, GP, hs=[1, .86]); ring('pA', 0, FY, 108, 68, 46, 44, 69)
form('fB', [('fu', 0), ('lan', 100)], -2, FY, 106, 84, 70, 123, RD, dot=.0064, hs=[1, .78])
form('fC', [('lan', 0), ('y27', 138)], 0, FY, 106, 70, 124, 221, GP, dot=.0078, hs=[1, 1.85]); ring('pC', 0, FY, 110, 66, 46, 156, 221)
form('fD', [('y27', 0)], 0, FY, 102, 136, 222, 265, BL)
# same picture seen from the side, then from behind
rt = form('fE', [('y27', 0)], -96, 150, 84, 108, 266, 339, BL); drv(rt, 'rotation_euler', 2, '(1.22 if frame<304 else 1.22+1.92*max(0,min(1,(frame-304)/12))**2*(3-2*max(0,min(1,(frame-304)/12))))')
form('fF', [('fu', 0)], 0, FY, 106, 86, 440, 503, RD, dot=.0064); ring('pF', 0, FY, 108, 58, 48, 440, 503, R_=15)
# --- Hung Hom waterfront: crowd at the rail
rr = random.Random(21); n_ = 0
for row in range(5):
    for i in range(14):
        x = -7.6 + i * 1.13 + (row % 2) * .5 + rr.uniform(-.18, .18); y = -1.25 - row * 1.15 + rr.uniform(-.15, .15)
        if row >= 3 and abs(x + .2) < 1.3: continue
        k = rr.choice((0, 0, 1, 1, 0, 2, 3)); kid = rr.random() < .12 and k != 1; crowd(f'ca{n_}', x, y, rr.uniform(-.25, .25), k, 300 + n_, kid=kid); n_ += 1
        if row in (2, 3) and i % 7 == 3 and not kid: ride(f'car{n_}', f'ca{n_ - 1}', 500 + n_)
nsign('hhs', 'Hung Hom waterfront', '紅磡新海濱', 2.6, -6.9, 3.1, 4.0, '8a2f3a'); [vis(o, *((70, 99))) for o in bpy.data.objects if o.name.startswith('hhs')]
for i, x in enumerate((-13, 13, 25, -26)): lampp(f'la{i}', x, -3)
for i, x in enumerate((-17, -11.5, 17, 22)): tree_round(f'tt{i}', x, -6.6, 1.2)
# wind flags along the rail
def flag(nm, x, y, h, c, s=1.0):
    rod(nm + 'p', (x, y, 0), (x, y, h), .05, nt_('nlp', '7a80a0'), seg=8); par = empty(nm + 'e', (x, y, h - .75 * s)); m = toon('fl' + c, hx(c)); w = .34 * s
    vis(bpy.data.objects[nm+'p'],364,439)
    for i in range(8):
        e = empty(f'{nm}e{i}', (0 if i == 0 else w, 0, 0), parent=par); drv(e, 'rotation_euler', 2, f'.42*sin(frame*.95-{i}*.95+{x:.1f})'); o = prim('box', f'{nm}b{i}', (w / 2, 0, 0), (w * .53, .012, .62 * s), m, parent=e); par = e
        vis(o, 364, 439)
        if i: o['same_idx'] = nm + 'b0'
for i, x in enumerate((-8.6, -4.4, .2, 4.8)): flag(f'fg{i}', x, -.7, 4.6 + .3 * (i % 2), ('d8433a', 'f2c14a', '2f8f8a', 'd8433a')[i], 1.15)
shot('S1', 0, 29, (.2, -12.2, 2.5), (0, FY, 78), (.2, -11.4, 2.5), (0, FY, 79), 24)
shot('S1b', 30, 69, (-.6, -10.6, 2.7), (0, FY, 80), (-.4, -9.4, 2.7), (0, FY, 82), 23)
shot('S2', 70, 99, (2.6, -14.2, 2.4), (5, 60, 17), (2.0, -13.4, 2.4), (4, 60, 17.5), 24)
shot('S2b', 100, 123, (-3.4, -8.2, 2.9), (0, FY, 78), (-3.0, -7.4, 2.9), (0, FY, 80), 24)
shot('S3', 124, 155, (0, -5, 9), (0, FY, 82), (0, -2, 9.6), (0, FY, 84), 24)
shot('S3b', 156, 199, (1.0, -11.8, 2.6), (0, FY, 82), (.6, -10.4, 2.6), (0, FY, 83), 23)
shot('S4', 200, 221, (10, -40, 24), (0, 80, 28), (4, -42, 24), (0, 80, 29), 22)
shot('S5', 222, 265, (-.2, -11.6, 2.5), (0, FY, 78), (-.1, -10.2, 2.5), (0, FY, 80), 24)
# --- K11 Musea terrace (x around -96)
KX = -96; FIN = nt_('nfin', 'a8764e'); FIND = nt_('nfind', '7c5238'); kb = []
for i in range(15): kb.append((KX + 4.3 + .10 * (i - 7) ** 2 * .12, -13 + i * .85, 5.2, .34, .42, 10.4, i % 2))
boxes_obj('k11', kb + [(KX + 6.9, -7, 5, 3.6, 13, 10, 2), (KX + 4.7, -7, 3.3, 1.4, 13, .3, 0)], [FIN, FIND, nt_('nkb', '4a4266')]); boxes_obj('k11l', [(KX + 5.05, -12.6 + i * .85, 1.6, .1, .4, 2.6, 0) for i in range(14)], [LW], coll=NOINK)
nsign('k11s', 'K11 MUSEA', '尖沙咀 K11', KX + 1.9, -3.4, 2.9, 3.0, '6b4a2e'); [vis(o, 266, 303) for o in bpy.data.objects if o.name.startswith('k11s')]; rr = random.Random(4)
for i in range(18):
    x = KX - 4.2 + (i % 9) * .98 + rr.uniform(-.15, .15); y = -1.3 - (i // 9) * 1.2
    crowd(f'ck{i}', x, y, rr.uniform(-.3, .3), (1, 0, 0, 1, 3)[i % 5], 640 + i, kid=(i % 7 == 5))
p = crowd('ckz', KX - 1.5, -6.8, -.1, 0, 691); reach('ckz', 1, 1.2, .9, .5); drv(bpy.data.objects['ckz_hd'], 'rotation_euler', 1, '.35*sin(frame*.16)')
boxes_obj('kpl', [(KX - 6.5, -4, .4, 1.6, 5, .8, 0)], [nt_('npl', '8a8298')]); [tree_round(f'kt{i}', KX - 6.5, -5.5 + i * 3, .8) for i in range(2)]
shot('S6', 266, 303, (KX + .4, -12.8, 2.5), (KX + 8, 150, 62), (KX + .6, -11.8, 2.5), (KX + 8, 150, 63), 24)
shot('S6b', 304, 339, (KX - .3, -10.6, 2.6), (KX, 150, 62), (KX - .2, -9.6, 2.6), (KX, 150, 63), 24)
# --- Hung Hom Station Exit C3 (x around 160)
SX = 190; WT = nt_('nst', 'c9bda6'); WTD = nt_('nstd', '8c8294')
boxes_obj('stw', [(SX, -2, 5.6, 22, .8, 4.6, 0), (SX - 7.2, -2, 1.7, 7.6, .8, 3.4, 0), (SX + 7.2, -2, 1.7, 7.6, .8, 3.4, 0), (SX, -3.4, 3.5, 8.6, 3.4, .28, 1), (SX, 4, 1.7, 6.6, .3, 3.4, 2)] + [(SX + s * 3.9, -4.8, 1.75, .26, .26, 3.5, 1) for s in (-1, 1)] + [(SX + s * 3.3, 1, 1.7, .2, 6, 3.4, 2) for s in (-1, 1)], [WT, WTD, glow('stin', hx('ffe9bf'), .9)])
prim('plane', 'stf', (SX, .9, .02), (3.3, 3.2, 1), ground_mat('stfl', hx('e6dcc8'), slab=(.8, .8)), coll=GROUND)
prim('box', 'srd', (SX, -5.1, 4.4), (4.3, .1, .5), toon('mtrr', hx('b5262f'), mottle=0)); t = text('srt', '紅磡 Hung Hom', (SX - .8, -5.24, 4.22), .62, glow('nstx', hx('fff6e2'), 1)); t['same_idx'] = 'srd'
prim('cyl', 'src', (SX + 3.2, -5.22, 4.4), (.58, .58, .06), glow('c3y', hx('ffd25e'), 1), rot=(math.pi / 2, 0, 0), seg=26); t = text('srct', 'C3', (SX + 3.2, -5.34, 4.18), .6, toon('inkt2', hx('1c1c28'), mottle=0)); t['same_idx'] = 'src'
for i in range(9): wy(f'sw{i}', 720 + i, SX - 2.6 + (i % 4) * 1.6, -1 - i * 1.15, 1.1, -14, 3.5, kid=(i == 4), d=-1)
for s in (-1, 1): lampp(f'ls{s}', SX + s * 6.2, -7)
shot('S7', 340, 363, (SX + .6, -15.2, 2.1), (SX + .2, 0, 2.9), (SX + .4, -14.2, 2.1), (SX + .2, 0, 3.0), 24)
# --- arriving in jackets, hat in the wind
for i in range(7): wy(f'aw{i}', 760 + i, -3.0 + (i % 4) * 1.15 + .3 * (i % 2), -14 + i * 1.0, 1.0, -14.8, -7.2, kid=(i in (2, 5)), d=1)
shot('S9', 364, 400, (.4, -17.6, 2.3), (0, 60, 17), (.2, -16.8, 2.3), (0, 60, 18), 24)
hat = empty('hat', (0, 0, 0)); prim('cyl', 'hatb', (0, 0, 0), (.24, .24, .012), toon('hatm', hx('f2c14a')), parent=hat, seg=18); prim('sph', 'hatc', (0, 0, .03), (.15, .15, .12), toon('hatm', hx('f2c14a')), parent=hat, seg=14)
u = 'max(0,frame-408)'; drv(hat, 'location', 0, f'-1.6+.14*{u}'); drv(hat, 'location', 1, '-5.9'); drv(hat, 'location', 2, f'1.95+.085*{u}-.0009*{u}*{u}+.1*sin(frame*.6)'); drv(hat, 'rotation_euler', 1, f'.35*{u}')
crowd('ht', -1.6, -5.9, 0, 0, 801); reach('ht', 1, 2.5, .2)
shot('S9b', 401, 439, (-1.0, -10.4, 2.0), (.2, 0, 3.5), (-.8, -9.8, 2.0), (.4, 0, 3.7), 24)
shot('S10', 440, END, (0, -11.0, 2.7), (0, FY, 76), (0, -8.0, 3.2), (0, FY, 80), 23)
setclose(H_, b0)
cut()
sc.cycles.transparent_max_bounces = 64
SHN = ground_mat('shadowN', hx('5f5d78'), slab=(1.2, 1.2), mortar=.8, shadow=True)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.name.endswith('_shd') and o.matrix_world.translation.x < 700: o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(SHN)
n = SHN.node_tree
# night tint for everything outdoors (world x < 700), normal light inside the station
for mt in _mats.values():
    n = mt.node_tree; rp = [x for x in n.nodes if x.type == 'VALTORGB' and x.color_ramp.interpolation == 'LINEAR' and len(x.color_ramp.elements) == 2]; sp = [x for x in n.nodes if x.type == 'SEPXYZ']
    if not rp or not sp: continue
    for r in rp:
        mr_ = r.inputs[0].links[0].from_node; n.links.new(sp[0].outputs['X'], mr_.inputs['Value']); mr_.inputs['From Min'].default_value = 700; mr_.inputs['From Max'].default_value = 701
        r.color_ramp.elements[0].color = (.62, .64, .84, 1); r.color_ramp.elements[1].color = (1, .98, .95, 1)


# ---------------- 15 fps plate: person gait drivers were written for frame/30 ----------------
nd = 0
for ob in bpy.data.objects:
    ad = ob.animation_data
    if not ad: continue
    for fc in ad.drivers:
        e = fc.driver.expression
        if 'frame/30' in e: fc.driver.expression = e.replace('frame/30', 'frame/15'); nd += 1
print('DRIVERS', nd)
sc.frame_end = 503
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

sc.frame_end = 503
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

