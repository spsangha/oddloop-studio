# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1217)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = 289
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

# =============== frame plan (15 fps) ===============
F = dict(S1=0, S1b=22, S2=61, S3=130, S4=184, S5=249, S6=334, S7=405, S8=455, S9=537); END = 582
WARM = GOLDEN
for k_, c_ in (('S1', WARM), ('S1b', DAY), ('S2', WARM), ('S4', DAY), ('S6', SUNSET), ('S7', DAY), ('S8', DUSK), ('S9', WARM)): sky(F[k_], *c_)
MHW = toon('mhw', hx('d6c7a6'), mottle=0.05); MHG = toon('mhg', hx('a3947a'), mottle=0.08); MHD = toon('mhd', hx('5a5049')); ROOFG = toon('roofg', hx('77716c'), mottle=0.06)
SEAG = toon('seag', hx('6fa3b4'), mottle=0.12); HILL1 = toon('hill1', hx('6f9276'), mottle=0.06); HILL2 = toon('hill2', hx('93aea6'), mottle=0.03)
SAND = toon('sand', hx('e2cfa4')); WOOD = toon('wood', hx('8a6244')); PIERG = toon('pierg', hx('5f8a78')); GREEN = toon('green', hx('3f7a52')); BLUEM = toon('bluem', hx('3f6fa8'))
def rail(nm, x0, x1, y, z=0, along='x'):
    b = [];
    for zz in (0.45, 0.8, 1.12): b.append((((x0 + x1) / 2), y, z + zz, x1 - x0, .05, .05, 0) if along == 'x' else (y, (x0 + x1) / 2, z + zz, .05, x1 - x0, .05, 0))
    n = int((x1 - x0) / 1.6)
    for i in range(n + 1):
        q = x0 + i * (x1 - x0) / n; b.append((q, y, z + .56, .09, .09, 1.14, 0) if along == 'x' else (y, q, z + .56, .09, .09, 1.14, 0))
    return boxes_obj(nm, b, [STEELW])
def murray(nm, x, y, s=1.0):
    """Murray House: heavy granite arcaded base, two verandah floors of paired columns, hipped grey roof, chimneys"""
    r = empty(nm, (x, y, 0)); r.scale = (s, s, s); W, D = 34, 15; nb = 9; bw = W / nb
    bx = [(0, D / 2 + 2.2, 7, W - 1, D - 3, 13.6, 2)]                                # dark interior behind the verandahs
    for z, h in ((4.75, .5), (9.35, .4), (13.6, .7)): bx.append((0, D / 2, z, W + .7, D + .7, h, 0 if z > 5 else 1))
    for i in range(nb + 1):
        xx = -W / 2 + i * bw; bx.append((xx, .5, 2.25, 1.25, 1.2, 4.5, 1))
        for z, h in ((7.05, 4.2), (11.45, 3.8)):
            for dx in ((-.36, .36) if 0 < i < nb else (-.2, .5) if i == 0 else (-.5, .2)): bx.append((xx + dx, .45, z, .36, .36, h, 0))
            bx.append((xx, .45, z + h / 2 - .1, 1.35, .7, .22, 0))
    for i in range(nb):
        xx = -W / 2 + (i + .5) * bw; bx.append((xx, .55, 4.1, bw - 1, .9, .8, 1))
        for z in (5.45, 9.98): bx.append((xx, .3, z, bw - 1.2, .14, .9, 0))
        for z in (6.7, 11.1): bx.append((xx, 3.6, z, 1.5, .3, 2.9, 0)); bx.append((xx, 3.4, z, 1.1, .2, 2.5, 3))
        bx.append((xx, 3.6, 1.9, 1.8, .3, 3.2, 3))
    b = boxes_obj(nm + '_b', bx, [MHW, MHG, toon('mhi', hx('8c7f6b')), MHD]); b.parent = r
    a, c, zt, zr = W / 2 + .9, D + .9, 13.95, 18.2
    mesh(nm + '_r', [(-a, -.9, zt), (a, -.9, zt), (a, c, zt), (-a, c, zt), (-a + 8, D / 2, zr), (a - 8, D / 2, zr)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], [ROOFG], parent=r)
    for i, xx in enumerate((-10, -3.5, 3.5, 10)):
        c_ = boxes_obj(f'{nm}_ch{i}', [(xx, D / 2 - 2.5, 17.6, 1.2, 1.2, 4.6, 0), (xx, D / 2 - 2.5, 19.9, 1.5, 1.5, .35, 0)], [MHW]); c_.parent = r
    return r
def pier(nm, x0, y, L):
    """Blake Pier: deck on piles with an open pitched-roof pavilion"""
    r = empty(nm, (x0, y, 0)); bx = [(-L / 2, 0, .6, L, 7, .5, 0)]
    for i in range(int(L / 5)):
        for yy in (-3, 3): bx.append((-2.5 - i * 5, yy, -.4, .5, .5, 2, 0))
    for i in range(8):
        for yy in (-2.8, 2.8): bx.append((-L * .4 - i * 4, yy, 2.9, .26, .26, 4.2, 1))
    boxes_obj(nm + '_d', bx, [CONC, PIERG]).parent = r
    xa, xb = -L * .4 + 1.5, -L * .4 - 29.5
    mesh(nm + '_r', [(xa, -4, 4.9), (xb, -4, 4.9), (xb, 4, 4.9), (xa, 4, 4.9), (xa - 1.5, 0, 7), (xb + 1.5, 0, 7)], [(0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5)], [toon('pierr', hx('8f5a48'))], parent=r)
    return r
def xtree(nm, x, y, h=4.3):
    prim('cyl', nm + '_t', (x, y, .3), (.14, .14, .3), WOOD, seg=8); BC = [RED, GOLD, WHITE, TEAL]
    for i, (z, r_, hh) in enumerate(((.55, 1.35, 1.6), (1.55, 1.05, 1.45), (2.5, .72, 1.3))): prim('cone', f'{nm}_c{i}', (x, y, z + hh / 2), (r_, r_, hh / 2), GREEN, seg=14)
    for j in range(26):
        t = j / 26; a_ = j * 2.4; z = .75 + t * 2.7; r_ = 1.28 * (1 - t) + .16; prim('sph', f'{nm}_b{j}', (x + r_ * math.cos(a_), y + r_ * math.sin(a_), z), (.09,) * 3, BC[j % 4], seg=8)
    prim('ico', nm + '_star', (x, y, 4.0), (.2, .2, .24), YEL)
STALLN = [('聖誕禮物', 'GIFTS', RED), ('手作飾物', 'JEWELLERY', TEAL), ('甜品', 'DESSERTS', YEL), ('香薰蠟燭', 'CANDLES', NAVY), ('木製玩具', 'TOYS', GREEN), ('寵物用品', 'PETS', BLUEM), ('手繪卡片', 'CARDS', RED), ('陶瓷', 'CERAMICS', TEAL)]
def stall(k, x, y, face, n):
    """canvas market stall: pitched canopy with a striped valance, table of goods; face=+1 opens toward +x"""
    zh, en, col = STALLN[n % 8]; r = empty(f'st{k}', (x, y, 0)); r.rotation_euler = (0, 0, -math.pi / 2 if face > 0 else math.pi / 2); q = f'st{k}'
    boxes_obj(q + '_f', [(sx * 1.6, sy * 1.1, 1.25, .07, .07, 2.5, 0) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 1.0, .45, 3.1, .8, .9, 1), (0, 1.0, .93, 3.3, .95, .06, 2)], [STEELW, BOARDW, WOOD]).parent = r
    mesh(q + '_c', [(-1.8, -1.3, 2.5), (1.8, -1.3, 2.5), (1.8, 1.3, 2.5), (-1.8, 1.3, 2.5), (0, 0, 3.55)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], [col], parent=r)
    boxes_obj(q + '_v', [(-1.65 + i * .3, 1.31, 2.34, .3, .04, .36, i % 2) for i in range(12)], [col, WHITE]).parent = r
    boxes_obj(q + '_bk', [(0, -1.12, 1.3, 3.2, .04, 2.4, 0)], [WHITE]).parent = r
    b = prim('box', q + '_s', (0, 1.52, .5), (1.2, .03, .34), col, parent=r)
    for dz, bd, sz in ((.1, zh, .34), (-.2, en, .2)):
        t = text(f'{q}_t{sz}', bd, (0, 1.56, .5 + dz), sz, WHITE, rot=(math.radians(90), 0, math.pi)); t.parent = r; t['same_idx'] = q + '_s'
    rr = random.Random(k * 3 + 1); GM = [toon('gd%d' % i, c) for i, c in enumerate(P['goods'])]
    for j in range(11):
        gx = -1.4 + j * .28; hh = rr.uniform(.06, .17)
        (prim('box', f'{q}_g{j}', (gx, .95 + .2 * (j % 2), .96 + hh), (.1, .1, hh), GM[(k + j) % 6], parent=r) if j % 3 else prim('sph', f'{q}_g{j}', (gx, 1.0, 1.05), (.11, .11, .11), GM[(k + j) % 6], parent=r, seg=10))
    v = still(q + '_ven', 0, 0, 0, seed=700 + k, bag='', shadow=False); v.parent = r; v.location = (rr.uniform(-.7, .7), .1, 0)
    return r
# =============== SET M: the market lane, Murray House and the bay ===============
M_, b0 = begin('SETM', (0, 0, 0))
prim('plane', 'groundM', (22, 20, 0), (38, 60, 1), PAVE, coll=GROUND); prim('plane', 'seaM', (-316, 100, -1.4), (300, 400, 1), SEAG); prim('plane', 'seaM2', (0, 290, -1.4), (400, 210, 1), SEAG)
boxes_obj('quay', [(-16.2, 20, -.7, .6, 120, 1.5, 0)], [CONC]); rail('railM', -30, 72, -15.6, along='y')
murray('mur', 6, 40); pier('pierM', -16, 60, 62)
for i, (x, y, sx, sy, h, m) in enumerate(((-150, 330, 110, 30, 40, HILL2), (-60, 350, 90, 30, 30, HILL2), (-230, 290, 80, 30, 52, HILL1), (95, 190, 70, 40, 46, HILL1), (30, 330, 90, 30, 38, HILL2))): hill('hM%d' % i, x, y, sx, sy, h, m)
for i in range(14):
    s_ = 1 if i % 2 else -1; stall(i, s_ * 4.6, 3 + (i // 2) * 4.3, -s_, i)
for i in range(6):
    y_ = 1 + i * 5.4
    for s_ in (-1, 1): rod(f'pl{i}{s_}', (s_ * 2.9, y_, 0), (s_ * 2.9, y_, 4.5), .05, WOOD, seg=6)
    bulb_string(f'bs{i}', (-2.9, y_, 4.4), (2.9, y_, 4.4), 10, sag=.5)
for i, (x, y) in enumerate(((-11, 14), (-11.5, 27), (13, 16), (14, 30))): tree_round(f'trM{i}', x, y, 1.35)
# painted headphone arch over the lane mouth
hv, hf = [], []
for i in range(25):
    a_ = math.pi * i / 24
    for r_, yy in ((2.35, -.25), (2.65, -.25), (2.65, .25), (2.35, .25)): hv.append((r_ * math.cos(a_), -3 + yy, 2.1 + 1.25 * r_ / 2.5 * math.sin(a_) * 1.05))
for i in range(24):
    for j in range(4): hf.append((i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j))
mesh('hpband', hv, hf, [RED]); [setattr(p_, 'use_smooth', False) for p_ in bpy.data.objects['hpband'].data.polygons]
for s_ in (-1, 1):
    boxes_obj(f'hpst{s_}', [(s_ * 2.5, -3, 1.5, .3, .36, 1.5, 0)], [RED])
    prim('cyl', f'hpc{s_}', (s_ * 2.42, -3, .95), (.92, .92, .3), NAVY, rot=(0, math.pi / 2, 0), seg=20); prim('cyl', f'hpp{s_}', (s_ * 2.08, -3, .95), (.8, .8, .12), CREAM, rot=(0, math.pi / 2, 0), seg=20); prim('cyl', f'hpo{s_}', (s_ * 2.75, -3, .95), (.5, .5, .06), YEL, rot=(0, math.pi / 2, 0), seg=16)
sign('hpsign', 'UPBEAT BY THE SEA', '海濱節拍', (0, -2.6, 4.2), 4.3, 1.45, col=NAVY, zh_s=.74, en_s=.4)
xtree('xt', -7.6, -1.0)
# people in the lane
for i, (x, y0, d, sp) in enumerate(((-1.5, 6, 1, 1.0), (.2, 14, -1, 1.1), (1.5, 9, 1, .9), (-.8, 22, -1, 1.0), (1.2, 27, -1, .95), (-1.7, 31, 1, 1.05), (.6, 34, 1, 1.0), (-.3, 18, 1, .9))): line_walker(i, x, y0, d, sp, 0.5, 32)
line_walker(20, 1.0, 20.5, -1, 1.0, .5, 32, kid=True)
for k_, (x, y, rz) in enumerate(((-2.45, 2.6, 1.57), (-2.5, 7.8, 1.4), (-2.4, 11.2, 1.7), (-2.45, 12.2, 1.5), (2.45, 3.4, -1.57), (2.4, 12, -1.5), (-2.5, 16, 1.6), (2.4, 20.6, -1.5))):
    p_ = still(f'cs{k_}', x, y, rz, seed=40 + k_, top='jacket')
    if k_ % 2 == 0: reach(f'cs{k_}', 1, .9, .5)
# people at the bay rail for the sunset (S6)
for k_, (x, y, rz) in enumerate(((-14.8, 40, 1.3), (-14.8, 40.9, 1.5), (-14.7, 43.6, 1.4), (-14.8, 46, 1.2))): still(f'ry{k_}', x, y, rz, seed=60 + k_, top='jacket')
still('rykid', -14.9, 41.7, 1.4, seed=66, kid=True)
SUN = prim('sph', 'sun', (-215, 175, 27), (9, 9, 9), glow('sunm', hx('ffe3a0'), 1.0), coll=NOINK, seg=24)
gl = boxes_obj('sungl', [(-60 - i * 9 + (i % 3) * 2, 80 + i * 6 * .8, -1.3, 7 - i * .2, 1.0, .04, 0, .1) for i in range(16)], [glow('sungm', hx('ffd08a'), 1.0)], coll=NOINK); vis([SUN, gl], F['S6'], F['S7'])
# the end group walks toward the camera
for k_, (x, kid, sd) in enumerate(((-.95, False, 81), (-.2, True, 82), (.5, False, 83), (1.35, False, 84))):
    p_ = walkto(f'gr{k_}', x, 4.6 + .2 * k_, x, 1.6 + .2 * k_, F['S9'], END, seed=sd, kid=kid, face=True, bag='', top='jacket'); OB = [p_] + list(p_.children_recursive); vis([o for o in OB if o.type == 'MESH'], F['S9'])
sm = [o for i in range(3) for o in ()]
shot('S1', 0, 21, (-1.6, -1.5, 5.0), (.8, 40, 9.2), (-1.0, 1.2, 4.9), (1.4, 40, 9.0), 22)
shot('S2', F['S2'], F['S3'] - 1, (-1.5, -13.0, 1.7), (0, 0, 3.6), (.4, -8.2, 2.0), (.3, 6, 3.6), 24)
shot('S3', F['S3'], F['S4'] - 1, (1.6, 2.4, 2.0), (-4.4, 11.0, 1.4), (1.5, 6.6, 2.0), (-4.2, 16.0, 1.5), 22)
shot('S6', F['S6'], F['S7'] - 1, (-8.4, 34.3, 2.5), (-35, 58, 4.4), (-9.0, 35.3, 2.4), (-36, 58, 4.6), 22)
shot('S9', F['S9'], END, (.2, -3.0, 1.55), (.2, 10, 4.6), (.2, -3.6, 1.55), (.2, 10, 4.6), 22)
setclose(M_, b0)
# =============== SET P: Harcourt Road kerb outside Admiralty Centre ===============
P_, b0 = begin('SETP', (0, -3000, 0))
prim('plane', 'gndP', (0, -8, .02), (70, 9.5, 1), PAVE, coll=GROUND); prim('plane', 'rdP', (0, 14, 0), (90, 13, 1), ROADM, coll=GROUND); prim('plane', 'gndP2', (0, 90, .01), (200, 63, 1), toon('lawn', hx('9db07a')), coll=GROUND)
boxes_obj('kerb', [(0, 1.6, .07, 140, .3, .16, 0), (0, 27.3, .2, 160, .5, .5, 0)] , [CONC]); boxes_obj('lanes', [(-60 + i * 7, y, .02, 3, .16, .02, 0) for i in range(18) for y in (8.5, 13.5, 18.5)], [WHITE], coll=GROUND)
CGO = toon('cgo', hx('d5dde0'), mottle=.03); CGG = toon('cgg', hx('88a7b8'), mottle=.04)
# Central Government Offices, Tamar: the 'open door' block across Harcourt Road
cb = [(-20, 95, 27, 20, 18, 54, 0), (24, 95, 27, 20, 18, 54, 0), (2, 95, 49, 26, 18, 14, 0)]
for z in range(5, 53, 4):
    for x in (-20, 24): cb.append((x, 85.9, z, 18, .3, 2.3, 1))
for z in (45, 49, 53): cb.append((2, 85.9, z, 23, .3, 2.3, 1))
boxes_obj('tamar', cb, [CGO, CGG]); boxes_obj('towers', [(-62, 100, 35, 22, 20, 70, 0), (64, 92, 44, 20, 20, 88, 1), (-95, 120, 50, 20, 20, 100, 1), (96, 120, 32, 24, 20, 64, 0)], [toon('tw1', hx('c3b49c')), toon('tw2', hx('a9bcc9'))])
boxes_obj('twb', [(x, y - 10.2, z, w_, .3, 1.8, 0) for x, y, w_, h_ in ((-62, 100, 20, 68), (64, 92, 18, 86), (96, 120, 22, 62)) for z in range(6, h_, 4)], [CGG])
for i, x in enumerate((-30, -22, -12, 11, 20, 31)): tree_round(f'trP{i}', x, 31, 1.7)
BUS = coach('bus', toon('busw', hx('f3efe4'), mottle=.03), TEAL, '免費穿梭巴士  FREE SHUTTLE', '赤柱 STANLEY', toon('bustx', hx('1f6f69'), mottle=0)); BUS.rotation_euler = (0, 0, math.pi)
for f_, x_ in ((F['S1b'], 4.2), (F['S1b'] + 26, .3), (F['S2'], 0), (F['S4'], 1.2), (F['S4'] + 20, 0)): BUS.location = (x_, 3.2, 0); BUS.keyframe_insert('location', frame=f_)
for i, (c_, x, y, v) in enumerate(((hx('c8443a'), -4, 11, -.55), (hx('5b8fc4'), 14, 16, -.6), (hx('e9e4d8'), 30, 11, -.55))):
    c0 = car(f'carP{i}', c_, (x, y, 0)); drv(c0, 'location', 0, f'{x}+{v}*((frame-{F["S1b"]})%90)*.5')
# MTR exit canopy sign + Admiralty Centre sign on the kerb side
for s_ in (-1, 1): rod(f'ex{s_}', (-4.3 + s_ * 1.2, -1.3, 0), (-4.3 + s_ * 1.2, -1.3, 3.2), .06, STEELW, seg=8)
sign('exs', 'Admiralty Station · Exit A', '金鐘站 A出口', (-4.3, -1.35, 3.25), 3.2, 1.05, col=RED, zh_s=.42, en_s=.23)
rod('sg', (4.0, -1.2, 0), (4.0, -1.2, 2.6), .06, STEELW, seg=8); sign('sgs', 'ADMIRALTY CENTRE', '海富中心', (4.0, -1.3, 3.2), 2.6, 1.05, col=NAVY, zh_s=.46, en_s=.25)
Q_ = [(-3.75, .35), (-2.95, .3), (-2.05, .4), (-1.25, .3), (-.35, .38), (.5, .3), (1.35, .36)]
for i, (x, y) in enumerate(Q_):
    p_ = still(f'q{i}', x, y, 1.57 + (.12 if i % 2 else -.1), seed=120 + i, top='jacket', bag=('back' if i % 3 == 0 else 'strap'))
still('qkid', -1.65, -.2, 1.5, seed=140, kid=True)
# S5: staff member hands paper tokens to the queue (own strip of pavement further along)
TOK = toon('tok', hx('ffe08a'), mottle=.02)
TX = 0
st_ = person('staff', TEAL and hx('2f8f88'), P['pants'][0], walk=False, hair='cap', top='shirt', face=True, bag='', rr=random.Random(5)); st_.location = (-1.15, -6.3, 0); st_.rotation_euler = (0, 0, -1.45)
g1 = person('guest', hx('d9a441'), P['pants'][1], walk=False, hair='long', top='jacket', face=True, bag='', rr=random.Random(9)); g1.location = (.12, -6.2, 0); g1.rotation_euler = (0, 0, 1.45)
for nm_, sd_ in (('staff', 1), ('guest', -1)):
    a1, a2 = (1.02, .5)
    sh_, el_ = bpy.data.objects[f'{nm_}_sh{sd_}'], bpy.data.objects[f'{nm_}_el{sd_}']; el_.rotation_euler = (a2, 0, 0)
    for f_, v in ((F['S5'], .35), (F['S5'] + 16, a1), (F['S5'] + 60, a1), (F['S5'] + 80, .5 if nm_ == 'staff' else .8)): sh_.rotation_euler = (v, 0, 0); sh_.keyframe_insert('rotation_euler', frame=f_)
tk = empty('tokh', (0, .03, -.36), parent=bpy.data.objects['staff_el1']); t0 = prim('box', 'tokc', (0, .0, -.05), (.1, .008, .15), TOK, parent=tk)
tk2 = empty('tokh2', (0, .03, -.36), parent=bpy.data.objects['guest_el-1']); t1 = prim('box', 'tokc2', (0, .0, -.02), (.1, .008, .15), TOK, parent=tk2); vis([t0], F['S5'], F['S5'] + 40); vis([t1], F['S5'] + 40, F['S6'])
boxes_obj('pad', [(0, .05, -.33, .2, .26, .03, 0)], [TOK]).parent = bpy.data.objects['staff_el-1']; reach('staff', -1, .5, 1.05)
for i in range(4): still(f'tq{i}', .95 + i * .72, -6.15 + .1 * (i % 2), 1.57, seed=160 + i, top='jacket', bag='strap', face=True)
sign('toks', 'ONE TOKEN PER PERSON', '每人限取一張籌', (.75, -4.7, 2.8), 2.6, .8, col=TEAL, zh_s=.3, en_s=.17); rod('tokp', (.75, -4.65, 0), (.75, -4.65, 2.4), .05, STEELW, seg=8)
for o in [q_ for q_ in bpy.data.objects if q_.type in ('MESH', 'FONT') and q_.name.startswith(('staff', 'guest', 'tq', 'toks', 'tokp', 'pad'))]: vis([o], F['S5'], F['S6'])
for o in [q_ for q_ in bpy.data.objects if q_.type in ('MESH', 'FONT') and q_.name.startswith(('sgs', 'sg', 'ex'))]: vis([o], F['S1b'], F['S5'])
shot('S1b', F['S1b'], F['S2'] - 1, (-3.2, -12.8, 2.2), (-1.5, 6, 4.0), (-2.4, -11.8, 2.1), (-1.4, 6, 3.6), 24)
shot('S4', F['S4'], F['S5'] - 1, (-4.8, -11.4, 1.9), (-2.6, 4, 3.2), (2.2, -11.6, 1.9), (1.4, 4, 3.2), 24)
shot('S5', F['S5'], F['S6'] - 1, (-1.0, -10.6, 1.62), (-.3, -5, 1.75), (-.5, -9.9, 1.6), (-.2, -5, 1.7), 26)
setclose(P_, b0)
# =============== SET V: Cantopop vinyl exhibition inside Murray House ===============
V_, b0 = begin('SETV', (0, -6000, 0))
VW = toon('vw', hx('efe3cb'), mottle=.03); prim('plane', 'flV', (0, 0, 0), (9, 9, 1), toon('woodfl', hx('b98d63'), mottle=.1), coll=GROUND)
boxes_obj('wallV', [(0, 5, 3, 16, .3, 6, 0), (-5.2, 0, 3, .3, 14, 6, 0), (5.2, 0, 3, .3, 14, 6, 0), (0, 0, 6.05, 16, 14, .2, 1), (0, 4.8, .25, 16, .12, .5, 1)], [VW, WOOD])
rv = random.Random(12); SL = [toon(f'sl{i}', hx(c)) for i, c in enumerate(('c8443a', '2c3e66', 'e3a83a', '3f9f98', 'b07ab0', 'efe9da', '3a3640', '7aa66a'))]
for r_ in range(4):
    for c_ in range(6):
        x = -2.6 + c_ * 1.04; z = 1.35 + r_ * .92; i = r_ * 6 + c_; prim('box', f'sv{i}', (x, 4.76, z), (.4, .03, .4), SL[(i * 5 + r_) % 8])
        k_ = i % 4; m_ = SL[(i * 3 + 2 + r_) % 8]
        if k_ == 0: prim('cyl', f'svd{i}', (x, 4.7, z), (.26, .26, .02), DARK, rot=(math.pi / 2, 0, 0), seg=20); prim('cyl', f'svl{i}', (x, 4.67, z), (.09, .09, .02), m_, rot=(math.pi / 2, 0, 0), seg=12)
        elif k_ == 1: prim('cyl', f'svd{i}', (x, 4.71, z - .05), (.2, .2, .02), m_, rot=(math.pi / 2, 0, 0), seg=16)
        elif k_ == 2: boxes_obj(f'svd{i}', [(x, 4.71, z - .2 + j * .16, .6, .03, .07, 0) for j in range(4)], [m_])
        else: boxes_obj(f'svd{i}', [(x, 4.71, z, .36, .03, .36, 0, 0)], [m_])
sign('vs', 'CANTOPOP VINYL', '廣東歌黑膠展', (0, 4.65, 5.25), 4.6, .95, col=RED, zh_s=.5, en_s=.27)
boxes_obj('plinth', [(0, 0, .5, 2.3, 1.7, 1.0, 0), (0, 0, 1.1, 2.1, 1.55, .2, 1)], [BOARDW, WOOD]); prim('cyl', 'plat', (-.25, 0, 1.24), (.68, .68, .04), STEELW, seg=40)
rec = empty('rec', (-.25, 0, 1.3)); drv(rec, 'rotation_euler', 2, '-frame*0.23'); prim('cyl', 'recd', (0, 0, 0), (.64, .64, .015), DARK, seg=40, parent=rec); prim('cyl', 'recl', (0, 0, .02), (.22, .22, .01), RED, seg=24, parent=rec); boxes_obj('recm', [(.12, 0, .035, .12, .06, .01, 0), (.44, 0, .02, .3, .02, .01, 1), (-.44, 0, .02, .3, .02, .01, 1)], [WHITE, toon('groove', hx('6a6470'))]).parent = rec
prim('cyl', 'arm0', (.72, .5, 1.32), (.12, .12, .12), STEELW, seg=16); rod('arm1', (.72, .5, 1.43), (.3, -.32, 1.36), .025, STEELW, seg=8); boxes_obj('arm2', [(.28, -.36, 1.34, .1, .16, .06, 0, .4)], [DARK])
for k_, (x, y, rz) in enumerate(((-1.7, 3.1, .15), (1.5, 3.3, -.2), (2.2, 2.9, .3))): still(f'vv{k_}', x, y, rz, seed=210 + k_, top='jacket', shadow=False)
shot('S7', F['S7'], F['S8'] - 1, (-1.0, -4.0, 2.75), (0, 3.2, 2.35), (.5, -3.6, 2.6), (0, 3.2, 2.45), 22)
setclose(V_, b0)
# =============== SET T: return coach on the Stanley Plaza platform at dusk ===============
T_, b0 = begin('SETT', (0, -9000, 0))
prim('plane', 'gndT', (0, -4, 0), (60, 12, 1), PAVE, coll=GROUND); prim('plane', 'seaT', (0, 340, -16), (600, 320, 1), toon('sead', hx('5f7f9c'), mottle=.1)); rail('railT', -40, 40, 7.4); boxes_obj('edgeT', [(0, 7.7, -1, 120, .8, 2, 0)], [CONC])
for i, (x, y, sx, sy, h, m) in enumerate(((-90, 260, 110, 30, 34, 0), (50, 300, 120, 30, 26, 0), (150, 220, 80, 30, 48, 1), (-190, 200, 70, 40, 58, 1))): hill('hT%d' % i, x, y, sx, sy, h, (toon('hd2', hx('7f8ba0')), toon('hd1', hx('5f7378')))[m], z=-17)
m2 = murray('mur2', 14, 62, .9); m2.location.z = -14; p2 = pier('pier2', -8, 78, 62); p2.location.z = -14.6; prim('plane', 'landT', (22, 42, -13.9), (34, 34, 1), toon('landt', hx('8f9a86')))
B2 = coach('busr', toon('busw', hx('f3efe4')), TEAL, '免費穿梭巴士  FREE SHUTTLE', '金鐘 ADMIRALTY', toon('bustx', hx('1f6f69'))); B2.rotation_euler = (0, 0, math.pi); B2.location = (1.2, 3.4, 0)
for f_, x_ in ((F['S8'], 1.6), (F['S8'] + 22, .6), (END, .6)): B2.location.x = x_; B2.keyframe_insert('location', frame=f_)
rod('ptT', (-4.4, -.9, 0), (-4.4, -.9, 3.0), .07, STEELW, seg=8); sign('psT', 'STANLEY PLAZA 5/F', '赤柱廣場 5樓平台', (-4.4, -1.0, 3.3), 3.4, 1.1, col=NAVY, zh_s=.42, en_s=.27)
for k_, (x, y) in enumerate(((-3.5, .7), (-2.7, .55), (-1.8, .7), (-1.0, .6), (.1, .65))): 
    still(f'tb{k_}', x, y, 1.5, seed=230 + k_, top='jacket', bag=('' if k_ % 2 else 'back'));
    if k_ % 2: carrier(f'tb{k_}', random.Random(k_))
walkto('tw1', 6, -1.6, 1.2, -1.2, F['S8'], F['S9'], seed=241, top='jacket', bag=''); walkto('tw2', 6.8, -1.9, 2.0, -1.5, F['S8'], F['S9'], seed=242, bag='')
for k_, x in enumerate((-9, 0, 9)): rod(f'lpT{k_}', (x, 7, 0), (x, 7, 5.2), .07, DARK, seg=8); prim('sph', f'lpTb{k_}', (x, 7, 5.4), (.3, .3, .3), BULBM, coll=NOINK, seg=12)
shot('S8', F['S8'], F['S9'] - 1, (-4.0, -10.8, 4.9), (-2.4, 6, 3.4), (-3.2, -10.4, 4.8), (-2.3, 6, 3.3), 24)
setclose(T_, b0)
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
sc.frame_end = 582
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

sc.frame_end = 582
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

