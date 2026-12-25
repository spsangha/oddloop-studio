# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1217)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = 227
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
F = dict(S1=0, S1b=21, S2=45, S2b=84, S3=126, S4=158, S5=191); END = 228
sky(0, *DAY)
WOOD = toon('wood', hx('9a6c48')); GREEN = toon('green', hx('3f7a52')); ORG = toon('orange', hx('e2813c')); PURP = toon('purp', hx('7b6a9a'))
BONE = toon('bone', hx('f3e3ba'), mottle=.06); BONED = toon('boned', hx('d6b981'), mottle=.08); HOLE = toon('hole', hx('4a3a2e'), mottle=0); TOOTH = toon('tooth', hx('f4ead0'))
WFL = ground_mat('wfl', hx('b98f66'), slab=(2.4, .3), mortar=.86); SLATE = toon('slate', hx('365662')); SLATE2 = toon('slate2', hx('3f5d6a')); REDR = toon('redrock', hx('a2563f')); CASEG = wash('caseg', hx('cfe6ea'), .16)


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

def room(nm, x0, x1, y0, y1, H, wall, floor=None):
    cx, cy, W, L = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    prim('plane', nm + 'f', (cx, cy, 0), (W / 2, L / 2, 1), floor or WFL, coll=GROUND)
    boxes_obj(nm + 'w', [(cx, y1, H / 2, W, .3, H, 0), (x0, cy, H / 2, .3, L, H, 0), (x1, cy, H / 2, .3, L, H, 0), (cx, cy, H + .1, W, L, .2, 1), (cx, y1 - .2, .12, W, .1, .24, 2)] + [(cx, y0 + 1.5 + i * 2.5, H - .12, W, .16, .2, 2) for i in range(int(L / 2.5))], [wall, toon('dceil', hx('ecdcbd')) if nm != 'gr' else toon('dceil2', hx('43606b')), WHITE])
    if nm != 'gr':
        for i in range(2 if nm in ('mr', 'kr') else 4): bunting(f'{nm}bu{i}', x0, x1, y0 + 3.2 + i * 3.0, H - .35 - .1 * (i % 2), .35, big=1.0)
    for i in range(int(L / 2.5)):
        for j in range(int(W / 3)): prim('cyl', f'{nm}l{i}_{j}', (x0 + 1.6 + j * 3, y0 + 1.5 + i * 2.5, H - .3), (.13, .13, .1), glow('lampw', hx('fff3d6'), 1.0), coll=NOINK, seg=10)

def poly(nm, pts, t, mat, parent, y=0):
    """extruded side profile (x,z), thickness t along y"""
    n = len(pts); vs = [(x, y - t, z) for x, z in pts] + [(x, y + t, z) for x, z in pts]
    fs = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh(nm, vs, fs, [mat], parent=parent); o.parent = parent; return o

def dino(nm, loc, rz, s=1.0):
    """mounted tyrannosaur skeleton, nose toward -x"""
    root, b = setgroup(nm, loc); root.rotation_euler = (0, 0, rz); root.scale = (s,) * 3
    def rd(k, a, c, r, m=BONE): o = rod(f'{nm}_{k}', a, c, r, m, seg=8); return o
    sp = [(2.75, 1.62), (2.35, 1.56), (1.95, 1.53), (1.55, 1.53), (1.15, 1.56), (.75, 1.62), (.38, 1.68), (0, 1.72), (-.35, 1.73), (-.7, 1.75), (-1.0, 1.80), (-1.22, 1.93), (-1.38, 2.10), (-1.56, 2.22)]
    P_ = []
    for a, c in zip(sp, sp[1:]):
        for k in range(3): P_.append((a[0] + (c[0] - a[0]) * k / 3, a[1] + (c[1] - a[1]) * k / 3))
    for i, (x, z) in enumerate(P_):
        t = i / len(P_); r = .022 + .05 * math.sin(math.pi * min(1, t * 1.15) * .62) ; prim('cyl', f'{nm}_v{i}', (x, 0, z), (r, r, .043), BONE, rot=(0, math.pi / 2, 0), seg=8)
        h = .03 + .12 * math.sin(math.pi * t) ** 1.2; prim('box', f'{nm}_n{i}', (x, 0, z + r + h / 2), (.022, .012, h / 2 + .01), BONE)
        if t < .45: prim('box', f'{nm}_c{i}', (x + .02, 0, z - r - h * .35), (.014, .01, h * .35), BONED)
    # ribs
    for i, x in enumerate((-.22, -.36, -.5, -.64, -.78, -.92, -1.05)):
        d = (.42, .55, .62, .64, .6, .5, .36)[i]; z = 1.74 + max(0, -x - .7) * .28
        for sd in (-1, 1):
            q = [(x, sd * .05, z), (x - .03, sd * .20, z - d * .22), (x - .01, sd * .25, z - d * .55), (x + .06, sd * .19, z - d * .86), (x + .11, sd * .06, z - d)]
            for k in range(4): rd(f'r{i}{sd}{k}', q[k], q[k + 1], .017)
    # hips, legs mid-stride
    for sd in (-1, 1):
        poly(f'{nm}_il{sd}', [(.34, 1.70), (.16, 1.86), (-.18, 1.87), (-.32, 1.72), (-.05, 1.60), (.12, 1.58)], .025, BONE, None, sd * .10)
        rd(f'pu{sd}', (0, sd * .07, 1.6), (-.24, sd * .04, 1.16), .03); rd(f'is{sd}', (.08, sd * .07, 1.6), (.4, sd * .04, 1.24), .024); prim('sph', f'{nm}_pb{sd}', (-.26, sd * .03, 1.14), (.11, .035, .04), BONE)
        f = 1 if sd < 0 else -1; hx_, kn, an, to = (0, sd * .14, 1.62), (-.26 if f > 0 else .06, sd * .2, 1.10), (.10 if f > 0 else .50, sd * .2, .56), (-.10 if f > 0 else .36, sd * .2, .10)
        rd(f'fe{sd}', hx_, kn, .048); rd(f'ti{sd}', kn, an, .038); rd(f'fb{sd}', (kn[0] + .03, kn[1] + .05 * sd, kn[2]), (an[0] + .02, an[1] + .03 * sd, an[2] + .05), .014, BONED); rd(f'mt{sd}', an, to, .034)
        for c in (kn, an, to): prim('sph', f'{nm}_j{sd}{c[2]:.1f}', c, (.062, .062, .06), BONE)
        for k in (-1, 0, 1): e = (to[0] - .27 + .05 * abs(k), to[1] + k * .13, .045); rd(f'to{sd}{k}', to, e, .022); prim('cone', f'{nm}_cl{sd}{k}', (e[0] - .05, e[1] + k * .02, .04), (.022, .022, .05), BONED, rot=(0, -math.pi / 2, 0), seg=8)
        # tiny two-finger arms
        s0, e0, w0 = (-1.02, sd * .20, 1.42), (-.93, sd * .23, 1.24), (-1.10, sd * .23, 1.14); rd(f'sc{sd}', (-.8, sd * .17, 1.78), s0, .024); rd(f'hu{sd}', s0, e0, .019); rd(f'ra{sd}', e0, w0, .014)
        for k in (0, 1): rd(f'fi{sd}{k}', w0, (w0[0] - .07, w0[1] + .02 * k, w0[2] - .06 + .03 * k), .009)
    # skull
    H0 = empty(nm + '_sk', (-1.56, 0, 2.20)); H0.rotation_euler = (0, -.06, 0)
    poly(nm + '_skt', [(.06, .13), (-.05, .20), (-.16, .20), (-.30, .165), (-.52, .13), (-.64, .08), (-.67, .0), (-.62, -.05), (-.30, -.055), (-.08, -.06), (.05, -.09), (.09, .0)], .105, BONE, H0)
    for sd in (-1, 1):
        for k, (x, z, a, c) in enumerate(((-.10, .085, .055, .065), (-.29, .06, .085, .055), (-.57, .055, .035, .022), (.03, .03, .028, .05))): prim('cyl', f'{nm}_ho{sd}{k}', (x, sd * .102, z), (a, c, .008), HOLE, rot=(math.pi / 2, 0, 0), seg=16, parent=H0)
        prim('box', f'{nm}_br{sd}', (-.13, sd * .10, .175), (.07, .02, .018), BONE, parent=H0)
        for k in range(9): prim('cone', f'{nm}_tt{sd}{k}', (-.16 - k * .055, sd * .082, -.095 + .006 * k), (.013, .013, .042), TOOTH, rot=(math.pi, 0, 0), seg=6, parent=H0)
    J = empty(nm + '_jaw', (.05, 0, -.10), parent=H0); J.rotation_euler = (0, -.36, 0)
    poly(nm + '_jw', [(.02, .05), (-.16, .035), (-.56, .02), (-.61, -.02), (-.55, -.065), (-.22, -.095), (.0, -.055)], .085, BONE, J)
    for sd in (-1, 1):
        for k in range(8): prim('cone', f'{nm}_tb{sd}{k}', (-.20 - k * .05, sd * .066, .055), (.011, .011, .034), TOOTH, seg=6, parent=J)
    # steel mount
    for x, z in ((.02, 1.6), (-.98, 1.62), (1.55, 1.48)): rod(f'{nm}_mt{x}', (x, 0, 0), (x, 0, z), .018, DARK, seg=8)
    setclose(root, b); return root

def fossilcase(nm, x, y, w=1.5, seed=1, rz=0):
    r, b = setgroup(nm, (x, y, 0)); r.rotation_euler = (0, 0, rz); rr = random.Random(seed)
    prim('box', nm + 'b', (0, 0, .42), (w / 2, .36, .42), toon('caseb', hx('e8dfcc'))); prim('box', nm + 't', (0, 0, .87), (w / 2 + .03, .39, .03), WOOD); prim('box', nm + 'g', (0, 0, 1.15), (w / 2 - .02, .34, .26), CASEG, coll=NOINK); 
    for sx in (-1, 1):
        for sy in (-1, 1): prim('box', f'{nm}e{sx}{sy}', (sx * (w / 2 - .02), sy * .34, 1.15), (.012, .012, .26), STEELW)
    boxes_obj(nm + 'top', [(0, .34, 1.41, w, .02, .02, 0), (0, -.34, 1.41, w, .02, .02, 0), (w / 2, 0, 1.41, .02, .7, .02, 0), (-w / 2, 0, 1.41, .02, .7, .02, 0)], [STEELW])
    for k in range(3):
        fx = -w / 2 + w * (k + .5) / 3; prim('ico', f'{nm}k{k}', (fx, 0, .97), (.17, .15, .08), toon('rockm', hx('b07a5c')), rot=(0, 0, rr.random() * 3)); rod(f'{nm}f{k}', (fx - .11, -.03, 1.06), (fx + .11, .04, 1.07), .035, BONE, seg=8)
        for q in (-1, 1): prim('sph', f'{nm}q{k}{q}', (fx + q * .11, q * .035, 1.065), (.05, .05, .045), BONE, seg=8)
    prim('box', nm + 'lb', (0, -.375, .62), (.26, .012, .1), BOARDW); setclose(r, b)

# =============== SET GAL: dinosaur gallery ===============
G_, b0 = begin('GAL', (0, 0, 0)); room('gr', -9, 9, -9, 6, 5.2, SLATE)
# wall mural: Port Island, red rock and sea
boxes_obj('mur', [(0, 5.78, 2.35, 13.6, .06, 3.1, 0), (0, 5.74, 1.35, 13.4, .06, 1.0, 1)], [toon('mursky', hx('6f97a3')), toon('mursea', hx('4a7787'))])
poly('muri', [(-5.8, 1.7), (-4.6, 2.35), (-3.2, 2.6), (-1.9, 3.15), (-.6, 2.75), (.9, 2.95), (2.2, 2.4), (3.6, 2.2), (5.2, 1.75), (5.4, 1.62), (-5.9, 1.62)], .02, REDR, None, 5.69); poly('muri2', [(-4.4, 1.9), (-3.0, 2.25), (-1.8, 2.7), (-.8, 2.35), (.8, 2.5), (2.0, 2.1), (3.0, 1.95), (3.0, 1.8), (-4.4, 1.8)], .02, toon('murg', hx('4f7a5c')), None, 5.65)
text('mt1', '香港恐龍化石', (0, 5.55, 4.45), .72, BOARDW)['same_idx'] = 'grw'; text('mt2', 'HONG KONG DINOSAUR FOSSILS', (0, 5.55, 3.92 + .06), .30, BOARDW)['same_idx'] = 'grw'
prim('cyl', 'plin', (.35, 1.4, .12), (3.1, 1.45, .14), toon('plint', hx('e4d8bf')), seg=40); prim('cyl', 'plin2', (.35, 1.4, .27), (2.95, 1.3, .02), toon('sand', hx('cda877'), mottle=.12), seg=40)
D1 = dino('dn', (.25, 1.4, .27), -.16, 1.28)
prim('box', 'pls', (1.35, -.25, .62), (.72, .03, .24), BOARDW, rot=(-.35, 0, 0)); text('pls1', '亞洲暴龍', (1.35, -.29, .70), .2, INKT, rot=(math.radians(70), 0, 0))['same_idx'] = 'pls'; text('pls2', 'ASIATYRANNUS', (1.35, -.25, .52), .13, INKT, rot=(math.radians(70), 0, 0))['same_idx'] = 'pls'
rod('plsl', (1.35, -.2, 0), (1.35, -.2, .5), .03, DARK, seg=8)
for i, (x, y, rz) in enumerate(((-7.2, 2.8, math.pi / 2), (-7.2, 0, math.pi / 2), (7.2, 2.8, -math.pi / 2), (7.2, 0, -math.pi / 2), (-3.2, -5.4, 0), (7.2, -3.2, -math.pi / 2))): fossilcase(f'fc{i}', x, y, 1.9, i, rz)
for i, (x, y, rz, k) in enumerate(((-3.1, -.7, -.5, 0), (-2.55, -1.0, -.35, 1), (-.25, -1.1, .1, 1), (.6, -1.2, .1, 0), (3.3, -.9, .6, 0), (-5.9, 1.6, 1.3, 0), (5.8, 1.5, -1.3, 1), (4.0, 3.6, 1.8, 0))): still(f'gv{i}', x, y, rz, seed=20 + i, kid=bool(k), bag=('back', 'strap', '')[i % 3])
drv(bpy.data.objects['gv2_sh1'], 'rotation_euler', 0, '2.1+.15*sin(frame*.35)'); phone('gv4')
for i in range(4): x_walker(10 + i, -3.0 - i * .45, -7 + i * 4, (1, -1)[i % 2], .9, -8, 8, kid=(i == 1))
# close: visitors over a case of local fossils
for i, (x, y, rz, k) in enumerate(((-4.0, -4.6, math.pi + .2, 0), (-3.25, -4.55, math.pi, 1), (-2.5, -4.6, math.pi - .2, 0))): p = still(f'gc{i}', x, y, rz, seed=50 + i, kid=bool(k), bag='', face=True); drv(bpy.data.objects[f'gc{i}_hd'], 'rotation_euler', 0, f'-.42+.05*sin(frame*.1+{i})')
shot('S1', 0, 20, (-2.1, -4.2, 1.15), (-1.25, 1.4, 3.1), (-1.8, -3.3, 1.2), (-1.3, 1.4, 3.15), 23)
shot('S1b', 21, 44, (-3.8, -7.7, 2.1), (-3.2, -4.7, 1.0), (-3.45, -7.2, 2.0), (-3.2, -4.7, 1.0), 25)
shot('S5', 191, 227, (3.4, -5.2, 2.2), (-.2, 1.4, 1.35), (2.7, -4.8, 2.1), (-.3, 1.4, 1.4), 21)
setclose(G_, b0)
# =============== SET GAME: fossil matching and badge tables, photo spot ===============
K_, b0 = begin('GAME', (400, 0, 0)); room('kr', -9, 9, -9, 5, 4.4, toon('wallk', hx('ead9b8')), FLOOR); boxes_obj('krug', [(0, 0, .012, 14, 5.4, .02, 0)], [toon('krug', hx('8fc2bb'))], coll=GROUND)
sign('ks1', 'FOSSIL MATCHING GAME', '化石配對遊戲', (-2.6, 4.7, 3.1), 4.6, 1.1, col=TEAL); sign('ks2', 'BADGE MAKING', '襟章製作', (3.0, 4.7, 3.1), 3.6, 1.1, col=RED)
for x, n_ in ((-2.6, 'a'), (3.0, 'b')): boxes_obj('ktb' + n_, [(x, 1.2, .74, 3.6, 1.3, .08, 0)] + [(x + a * 1.65, 1.2 + c * .55, .36, .1, .1, .72, 0) for a in (-1, 1) for c in (-1, 1)], [WOOD])
for i in range(10):
    x, y = -3.95 + (i % 5) * .62, .92 + (i // 5) * .5; prim('box', f'kc{i}', (x, y, .795), (.23, .18, .012), BOARDW); m_ = [BONED, REDR, GREEN, NAVY, ORG][(i * 3) % 5]
    if i % 2: prim('sph', f'kcs{i}', (x, y, .81), (.12, .07, .012), m_, coll=NOINK, seg=12)
    else: prim('box', f'kcs{i}', (x, y, .81), (.13, .035, .01), m_, coll=NOINK, rot=(0, 0, .5)); [prim('sph', f'kce{i}{q}', (x + q * .115, y + q * .06, .81), (.05, .05, .012), m_, coll=NOINK, seg=8) for q in (-1, 1)]
prim('box', 'kpr', (3.4, 1.2, .98), (.2, .2, .2), RED); prim('cyl', 'kpr2', (3.4, 1.2, 1.28), (.1, .1, .1), STEELW, seg=12); ha = empty('kprh', (3.4, 1.35, 1.36)); rod('kprl', (0, 0, 0), (0, -.62, .22), .03, DARK, seg=8).parent = ha; drv(ha, 'rotation_euler', 0, '.25*sin(frame*.25)')
for i in range(8): prim('cyl', f'kbg{i}', (1.65 + (i % 4) * .34, .95 + (i // 4) * .42, .80), (.13, .13, .015), [YEL, TEAL, ORG, GREEN][i % 4], seg=18); prim('sph', f'kbd{i}', (1.65 + (i % 4) * .34, .95 + (i // 4) * .42, .82), (.07, .04, .01), BOARDW, coll=NOINK, seg=10)
for i, (x, k) in enumerate(((-3.7, 0), (-2.6, 1), (-1.6, 1), (2.0, 1), (3.5, 0), (4.4, 0))): p = still(f'kp{i}', x, 2.25, math.pi, seed=70 + i, kid=bool(k), face=True, bag='', cloth=(STAFF if i in (0, 4) else None)); s_ = bpy.data.objects[f'kp{i}_sh1']; drv(s_, 'rotation_euler', 0, f'.9+.22*sin(frame*.25+{i})'); bpy.data.objects[f'kp{i}_el1'].rotation_euler = (.6, 0, 0); drv(bpy.data.objects[f'kp{i}_hd'], 'rotation_euler', 0, '-.3')
for i, (x, k) in enumerate(((-4.1, 1), (-1.1, 0), (1.5, 1), (4.6, 0))): still(f'kq{i}', x, .15, 0, seed=80 + i, kid=bool(k), bag=('back', 'strap', '')[i % 3]); drv(bpy.data.objects[f'kq{i}_sh1'], 'rotation_euler', 0, f'.9+.2*sin(frame*.2+{i})')
for i in range(3): x_walker(30 + i, -2.2 - i * .6, -6 + i * 4, (1, -1)[i % 2], .9, -8, 8)
shot('S2', 45, 83, (-2.4, -2.3, 2.25), (-2.5, 1.4, 1.15), (2.5, -2.3, 2.25), (2.9, 1.4, 1.15), 21)
setclose(K_, b0)
def sauropod(nm, loc, s, m, m2):
    r, b = setgroup(nm, loc); r.scale = (s, s * .35, s)
    prim('sph', nm + 'b', (0, 0, 1.55), (1.15, .5, .72), m, seg=24); q = [(-.85, 1.8), (-1.35, 2.35), (-1.65, 3.0), (-1.95, 3.5), (-2.3, 3.72)]
    for i in range(4): rod(f'{nm}n{i}', (q[i][0], 0, q[i][1]), (q[i + 1][0], 0, q[i + 1][1]), (.34, .27, .21, .17)[i], m, seg=14); prim('sph', f'{nm}nj{i}', (q[i + 1][0], 0, q[i + 1][1]), ((.27, .21, .17, .17)[i],) * 3, m, seg=12)
    prim('sph', nm + 'h', (-2.48, 0, 3.72), (.32, .24, .2), m, seg=14); prim('sph', nm + 'e', (-2.5, -.22, 3.8), (.05, .05, .05), INKT, coll=NOINK, seg=10); prim('box', nm + 'm', (-2.62, -.24, 3.65), (.1, .03, .012), INKT, coll=NOINK, rot=(0, .2, 0))
    t = [(1.0, 1.6), (1.6, 1.35), (2.2, 1.0), (2.9, .85), (3.5, 1.0)]
    for i in range(4): rod(f'{nm}t{i}', (t[i][0], 0, t[i][1]), (t[i + 1][0], 0, t[i + 1][1]), (.36, .25, .16, .08)[i], m, seg=12); prim('sph', f'{nm}tj{i}', (t[i + 1][0], 0, t[i + 1][1]), ((.25, .16, .08, .06)[i],) * 3, m, seg=10)
    for i, x in enumerate((-.7, -.3, .4, .8)): prim('cyl', f'{nm}l{i}', (x, (-.2, .2)[i % 2], .6), (.24, .24, .62), (m, m2)[i % 2], seg=12)
    for i in range(6): prim('sph', f'{nm}s{i}', (-.6 + i * .25, -.44, 1.75 + .12 * (i % 2)), (.1, .05, .07), m2, coll=NOINK, seg=8)
    setclose(r, b); return r
# =============== SET PHOTO ===============
O_, b0 = begin('PHO', (800, 0, 0)); room('or', -9, 9, -9, 5, 5.2, toon('wallo', hx('ead9b8')), FLOOR); boxes_obj('orug', [(0, -.6, .012, 12, 5.6, .02, 0)], [toon('orug', hx('e0a35c'))], coll=GROUND)
boxes_obj('obd', [(0, 3.4, 2.1, 9.4, .12, 4.2, 0), (0, 3.32, .5, 9.2, .06, 1.0, 1), (0, 3.4, 4.25, 9.7, .22, .16, 2), (-4.75, 3.4, 2.1, .16, .22, 4.3, 2), (4.75, 3.4, 2.1, .16, .22, 4.3, 2)], [toon('bdsky', hx('f3cf94')), toon('bdg', hx('86a866')), WOOD])
prim('cyl', 'osun', (3.0, 3.31, 3.2), (.62, .62, .02), toon('osun', hx('ef8f52'), mottle=0), rot=(math.pi / 2, 0, 0), seg=30); poly('ovol', [(.9, 1.0), (2.2, 2.35), (2.6, 2.35), (4.1, 1.0)], .02, toon('ovol', hx('b9795c')), None, 3.28)
sauropod('sau', (.35, 2.75, 0), .98, toon('saug', hx('6fa37a')), toon('saug2', hx('4f8160')))
for i in range(9): prim('cone', f'ofn{i}', (-4 + i, 2.0 + .2 * (i % 2), .28), (.3, .3, .3), GREEN, seg=7)
r1 = still('of1', -1.05, 1.1, math.pi - .1, seed=91, face=True, bag='', cloth=hx('c8443a')); r2 = still('of2', -.25, .95, math.pi, seed=92, kid=True, face=True, bag='', cloth=hx('e3a83a'), hair='short'); r3 = still('of3', .5, 1.1, math.pi + .1, seed=93, face=True, bag='', cloth=hx('3f5f8f'), hair='long')
for n_, a in (('of1', 0), ('of2', 1.4), ('of3', .8)): drv(bpy.data.objects[n_ + '_sh1'], 'rotation_euler', 0, f'2.55+.22*sin(frame*.42+{a})')
drv(bpy.data.objects['of2'], 'location', 2, '.10*abs(sin(frame*.32))')
still('oph', 1.35, -2.4, .25, seed=94, bag='back', top='jacket'); phone('oph')
for i in range(4): still(f'oq{i}', 3.4 + .3 * (i % 2), -1.2 - i * .8, .7, seed=95 + i, kid=(i % 2 == 1), bag='')
shot('S2b', 84, 125, (-1.3, -4.1, 1.75), (-.75, 2, 1.85), (-1.0, -3.2, 1.7), (-.75, 2, 1.95), 21)
setclose(O_, b0)
# =============== SET MAGIC ===============
M_, b0 = begin('MAG', (1200, 0, 0)); room('mr', -9, 9, -10, 5, 5.4, toon('wallm', hx('d8c6a2')), FLOOR); boxes_obj('mrug', [(0, -2.6, .012, 13, 6, .02, 0)], [toon('mrug', hx('8c9bb8'))], coll=GROUND)
prim('box', 'mst', (0, 2.6, .28), (4.4, 1.9, .28), WOOD); CUR1 = toon('cur1', hx('a8352d')); CUR2 = toon('cur2', hx('c4493c'))
for i in range(24): prim('cyl', f'mcu{i}', (-4.4 + i * .383, 4.4, 2.5), (.2, .16, 2.0), (CUR1, CUR2)[i % 2], seg=10)
prim('box', 'mpel', (0, 4.1, 4.55), (4.75, .12, .42), CUR1); text('mpt', '魔術表演 MAGIC SHOW', (0, 3.95, 4.55), .5, YEL)['same_idx'] = 'mpel'
mg = still('mag', 0, 2.3, math.pi, seed=5, cloth=hx('2a2a34'), pants=hx('2a2a34'), top='jacket', hair='short', bag='', face=True); mg.location.z = .56
prim('cyl', 'mh1', (0, 0, .2), (.17, .17, .012), INKT, parent=bpy.data.objects['mag_hd'], seg=20); prim('cyl', 'mh2', (0, 0, .33), (.105, .105, .13), INKT, parent=bpy.data.objects['mag_hd'], seg=20); prim('box', 'mbow', (0, .118, 1.38), (.06, .015, .03), RED, parent=mg)
for sd in (-1, 1): bpy.data.objects[f'mag_sh{sd}'].animation_data_clear(); drv(bpy.data.objects[f'mag_sh{sd}'], 'rotation_euler', 0, f'1.75+.18*sin(frame*.2+{sd})'); bpy.data.objects[f'mag_sh{sd}'].rotation_euler[2] = -sd * .5; bpy.data.objects[f'mag_el{sd}'].rotation_euler = (.35, 0, 0)
rod('mwand', (0, .02, -.30), (0, .30, -.42), .014, WHITE).parent = bpy.data.objects['mag_el1']
for i in range(12):
    c_ = prim('box', f'mcd{i}', (0, 0, 0), (.09, .008, .13), BOARDW); a = f'(frame*.07+{i * math.pi / 6:.3f})'
    drv(c_, 'location', 0, f'1.25*cos({a})'); drv(c_, 'location', 1, f'1.75+.35*sin({a})'); drv(c_, 'location', 2, f'2.55+.62*sin({a})'); drv(c_, 'rotation_euler', 1, a); prim('box', f'mcp{i}', (0, -1.2, 0), (.4, .3, .3), (RED, INKT)[i % 2], coll=NOINK, parent=c_, rot=(0, .78, 0))
prim('cyl', 'mtb', (-1.9, 2.2, 1.0), (.4, .4, .45), TEAL, seg=20); prim('cyl', 'mth', (-1.9, 2.2, 1.62), (.21, .21, .18), INKT, seg=20); prim('cyl', 'mthb', (-1.9, 2.2, 1.79), (.3, .3, .015), INKT, seg=20)
rb = empty('rab', (-1.9, 2.2, 1.8)); prim('sph', 'rbh', (0, 0, .1), (.13, .12, .13), WHITE, parent=rb, seg=14); [prim('sph', f'rbe{s_}', (s_ * .055, 0, .32), (.035, .03, .15), WHITE, parent=rb, seg=10) for s_ in (-1, 1)]; [prim('sph', f'rby{s_}', (s_ * .05, -.11, .13), (.016,) * 3, INKT, parent=rb, coll=NOINK, seg=8) for s_ in (-1, 1)]; drv(rb, 'location', 2, '1.72+.14*sin(frame*.22)')
for i in (0, 3, 4, 5, 6, 8, 9, 10, 11):
    r_ = i // 6; still(f'mv{i}', -3.6 + (i % 6) * 1.35 + .35 * (r_ % 2), -.7 - r_ * 1.2, .05 * math.sin(i), seed=110 + i, kid=(i % 3 == 0), bag='')
    if i % 4 == 1: [drv(bpy.data.objects[f'mv{i}_sh{s_}'], 'rotation_euler', 0, f'2.5+.2*sin(frame*.5+{i})') for s_ in (-1, 1)]
shot('S3', 126, 157, (.6, -4.9, 2.7), (-.5, 2.6, 2.0), (.2, -3.8, 2.6), (-.5, 2.6, 2.05), 21)
setclose(M_, b0)
# =============== SET PARK: Heritage Discovery Centre, former barracks blocks ===============
Q_, b0 = begin('PARK', (1700, 0, 0))
prim('plane', 'qg', (0, 10, -.01), (90, 60, 1), toon('lawn', hx('8fb070')), coll=GROUND); prim('plane', 'qp', (0, -4, 0), (70, 6.5, 1), PAVE, coll=GROUND); prim('plane', 'qp2', (0, -14, 0), (3.2, 16, 1), PAVE, coll=GROUND)
WAL = toon('bwal', hx('f0e4cc')); BRK = toon('bbrk', hx('b4654c')); TIL = toon('btil', hx('9a5a44')); SHD = toon('bshd', hx('8a7a6a')); DOR = toon('bdor', hx('3f6a5a'))
def block(nm, x, w):
    n = int(w / 3); bw = w / n; bx = [(x, 9.5, 4.0, w, 7, 8.0, 3), (x, 4.6, 4.1, w + .4, 3.6, .3, 0), (x, 4.6, 7.95, w + .6, 4.0, .35, 0), (x, 4.6, .15, w + .4, 3.8, .3, 0), (x, 9.5, .5, w + .2, 7.1, 1.0, 1)]
    for i in range(n + 1): bx += [(x - w / 2 + i * bw, 3.1, 2.1, .55, .55, 4.0, 1), (x - w / 2 + i * bw, 3.1, 6.0, .5, .5, 3.7, 1), (x - w / 2 + i * bw, 3.1, 3.85, .75, .75, .25, 0), (x - w / 2 + i * bw, 3.1, 7.6, .7, .7, .25, 0)]
    for i in range(n):
        c = x - w / 2 + (i + .5) * bw; bx += [(c, 5.95, 1.7, 1.2, .1, 2.8, 2), (c, 5.95, 5.8, 1.2, .1, 2.8, 2), (c, 3.1, 5.2, bw - .5, .12, .12, 0), (c, 3.1, 4.75, bw - .5, .08, .08, 0)] + [(c + (k - 2.5) * .42, 3.1, 4.75, .06, .06, .85, 0) for k in range(6)] + [(c, 3.1, 3.55, bw - .5, .4, .35, 1), (c, 3.1, 7.35, bw - .5, .4, .35, 1)]
    boxes_obj(nm, bx, [WHITE, BRK, DOR, WAL])
    x0, x1 = x - w / 2 - .7, x + w / 2 + .7; mesh(nm + 'rf', [(x0, 2.2, 8.1), (x1, 2.2, 8.1), (x1, 13.6, 8.1), (x0, 13.6, 8.1), (x0 + 2.6, 7.9, 11.4), (x1 - 2.6, 7.9, 11.4)], [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], [TIL])
    for k in range(int(w / .8)): a = x0 + 1 + k * .8; tt = min(1, (a - x0) / 2.6, (x1 - a) / 2.6); rod(f'{nm}rr{k}', (a, 2.2, 8.16), (a, 2.2 + 5.7 * tt, 8.16 + 3.3 * tt), .06, toon('btil2', hx('b87258')), seg=5)
block('qb1', -11, 15); block('qb2', 11, 15)
boxes_obj('qlk', [(0, 6.5, 3.6, 7.2, 5, 7.2, 0), (0, 3.9, 7.35, 7.6, .5, .35, 1)] + [(-3.5 + i * 1.4, 3.9, 3.6, .14, .14, 7.2, 1) for i in range(6)] + [(0, 3.9, 3.7, 7.2, .14, .14, 1)], [toon('lkg', hx('a9cdd6')), WHITE])
sign('qsg', 'HERITAGE DISCOVERY CENTRE', '香港文物探知館', (0, 3.5, 5.45), 7.0, 1.5, col=toon('hdc', hx('7a3a30')))
for i, x in enumerate((-4.6, 4.6)): prim('box', f'qbn{i}', (x, 2.5, 3.1), (.62, .04, 1.9), (TEAL, ORG)[i]); text(f'qbt{i}', '免\n費', (x, 2.44, 3.15), .8, BOARDW)['same_idx'] = f'qbn{i}'
for i, (x, y, s_) in enumerate(((-17, -1, 1.7), (17.5, -1.5, 1.8), (-8.6, -9.5, 1.5), (9.4, -9.5, 1.6), (-24, 6, 2.2), (24, 6, 2.2), (-13, 18, 3.4), (3, 20, 3.8), (15, 19, 3.5))): tree_round(f'qt{i}', x, y, s_)
for i, (x, h) in enumerate(((-34, 44), (-16, 58), (4, 50), (22, 66), (40, 48))): boxes_obj(f'qtw{i}', [(x, 62, h / 2, 13, 12, h, 0)] + [(x, 62, (k + .6) * h / 14, 13.2, 12.2, h / 34, 1) for k in range(14)], [toon('qta%d' % (i % 3), hx(('d9c7a4', 'c2ccd2', 'cdb59a')[i % 3])), GLASS])
FLW = [toon('fl0', hx('d9634f')), toon('fl1', hx('e9b646'))]
for i in range(44): prim('sph', f'qfl{i}', ((-1, 1)[i % 2] * (3.9 + .5 * (i % 3)), -14 + i * .28, .3), (.28, .24, .22), FLW[(i // 2) % 2] if i % 3 else GREEN, seg=8)
for i in range(7): wy(f'qw{i}', 130 + i, -2.2 + (i * 1.3) % 4.4, -20 + i * 3.2, 1.1, -22, 1.6, kid=(i % 3 == 1), d=(1, 1, -1)[i % 3])
for i in range(6): x_walker(150 + i, -1.0 - (i % 3) * 1.6, -14 + i * 5.5, (1, -1)[i % 2], 1.0, -18, 18, kid=(i == 2))
shot('S4', 158, 190, (-1.9, -13.6, 2.6), (-.3, 4, 3.9), (-1.2, -11.6, 2.5), (-.3, 4, 4.0), 21)
setclose(Q_, b0)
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
sc.frame_end = 227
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

sc.frame_end = 227
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

