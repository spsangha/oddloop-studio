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
import json, os
F = dict(Q1=0, Q1b=20, Q2=58, Q3=121, Q4=169, Q5=214, Q6=247); END = 294
SUNNY = ('eaf3ee', 'c4e2ec', '7fbfe6', '4f97d8')
for k_, c_ in (('Q1', SUNNY), ('Q5', DUSK), ('Q6', SUNNY)): sky(F[k_], *c_)
TURQ = toon('turq', hx('4fc0c0'), mottle=.10); TURQ2 = toon('turq2', hx('8adbd0'), mottle=.06); DEEP = toon('deep', hx('3a93b8'), mottle=.10)
SAND = toon('sand', hx('f3e2ba'), mottle=.05); FOAM = toon('foam', hx('fbfaf2'), mottle=0); HG = toon('hg', hx('6fa06c'), mottle=.07); HG2 = toon('hg2', hx('9dbfae'), mottle=.04)
JETW = toon('jetw', hx('f7f5ef'), mottle=.02); JETG = toon('jetg', hx('8f6bb0'), mottle=0); JETD = toon('jetd', hx('3a3f4a'), mottle=0)
WOOD = toon('wood', hx('9a6d48')); SKN = toon('hand', hx('d8b090'), mottle=.03); PHN = toon('phn', hx('26262c'), mottle=0); SCR = toon('scr', hx('fdfbf4'), mottle=0); GRN = toon('grn', hx('2f9a6a'), mottle=0); GREYT = toon('greyt', hx('7a7680'), mottle=0)
def jet(nm, loc, rz, s=1.0, gear=True):
    root = empty(nm, loc)
    root.rotation_euler = (0, 0, rz); root.scale = (s, s, s)
    prim('cyl', nm + '_fus', (0, 0, 0), (1.9, 1.9, 17), JETW, rot=(math.radians(90), 0, 0), seg=12, parent=root)
    prim('cone', nm + '_nose', (0, 18.6, 0), (1.9, 1.9, 1.8), JETW, rot=(math.radians(-90), 0, 0), seg=12, parent=root)
    prim('cone', nm + '_tailc', (0, -18.8, 0.5), (1.6, 1.6, 2.2), JETW, rot=(math.radians(90), 0, 0), seg=12, parent=root)
    prim('cyl', nm + '_stripe', (0, 0, 0), (1.93, 1.93, 15.5), JETG, rot=(math.radians(90), 0, 0), seg=12, parent=root).scale = (1.93, 0.25, 15.5)
    w = boxes_obj(nm + '_wings', [(0, 1.0, -0.6, 34, 5.5, 0.5, 0), (0, -16.5, 0.6, 12, 2.6, 0.35, 0)], [JETW]); w.parent = root
    f = boxes_obj(nm + '_fin', [(0, -17.0, 4.2, 0.4, 4.2, 6.5, 0)], [JETW]); f.parent = root
    for sx in (-7.5, 7.5):
        prim('cyl', nm + '_eng%d' % sx, (sx, 3.0, -2.0), (1.1, 1.1, 2.2), JETG, rot=(math.radians(90), 0, 0), seg=10, parent=root)
    for i, (wx, wy) in enumerate(((-0.0, 13.5), (-2.8, -0.5), (2.8, -0.5)) if gear else ()):
        prim('cyl', nm + '_leg%d' % i, (wx, wy, -3.0), (0.18, 0.18, 1.2), JETD, parent=root)
        prim('cyl', nm + '_whl%d' % i, (wx, wy, -4.2), (0.55, 0.3, 0.55), JETD, rot=(0, math.radians(90), 0), seg=10, parent=root)
    win = [(sx_, y_, 0.9, 0.12, 0.6, 0.35, 0) for sx_ in (-1.86, 1.86) for y_ in range(-13, 14, 2)]
    ww = boxes_obj(nm + '_win', win, [JETD]); ww.parent = root
    for o_ in root.children: o_['same_idx'] = nm + '_fus'
    return root
def seaside(tag, xs=0):
    """white-sand beach running away from the camera, turquoise water to the right, headland beyond"""
    prim('plane', tag + 'sea', (0, 300, -.35), (500, 420, 1), DEEP); 
    def strip(nm, off, m, z):
        n = 40; vs = []; 
        for i in range(n + 1):
            y = -40 + i * 7; x = 2 + 9 * math.sin((y + 40) / 95) + .012 * max(0, y) ** 1.6 * .2 + off + .5 * math.sin(y * .22)
            vs += [(-120, y, z), (x, y, z)]
        return mesh(tag + nm, vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], [m])
    strip('s3', 26, TURQ, -.25); strip('s2', 8, TURQ2, -.2); f = strip('foam', 1.5, FOAM, -.15); drv(f, 'location', 0, '0.6*sin(frame*0.12)'); strip('sand', 0, SAND, -.02)
    for i, (x, y, sx, sy, h, m) in enumerate(((-60, 330, 90, 40, 46, HG), (40, 420, 110, 30, 30, HG2), (150, 460, 70, 30, 40, HG2))): hill(f'{tag}h{i}', x, y, sx, sy, h, m)
def lounger(nm, x, y, rz=0):
    r = empty(nm, (x, y, 0)); r.rotation_euler = (0, 0, rz); boxes_obj(nm + 'b', [(0, 0, .32, .7, 1.4, .08, 0), (0, .85, .55, .7, .6, .08, 0), (-.3, -.6, .15, .06, .06, .3, 1), (.3, -.6, .15, .06, .06, .3, 1), (-.3, .6, .15, .06, .06, .3, 1), (.3, .6, .15, .06, .06, .3, 1)], [WHITE, WOOD]).parent = r
    prim('cyl', nm + 'p', (.75, .3, 1.15), (.03, .03, 1.15), WOOD, seg=6, parent=r); prim('cone', nm + 'c', (.75, .3, 2.35), (1.35, 1.35, .28), toon('straw', hx('d9b877')), seg=14, parent=r)
def handphone(tag, loc, s, screen_fn):
    """a real right hand holding a phone, screen facing -y"""
    r = empty(tag, loc); r.scale = (s,) * 3; r.rotation_euler = (math.radians(-6), 0, math.radians(-3))
    def rb(nm, w, h, d, y, m, rad=.09):
        import mathutils; bm = bmesh.new(); pts = []
        for cx, cz, a0 in ((w - rad, h - rad, 0), (-w + rad, h - rad, 90), (-w + rad, -h + rad, 180), (w - rad, -h + rad, 270)):
            for j in range(6): a_ = math.radians(a0 + j * 18); pts.append((cx + rad * math.cos(a_), cz + rad * math.sin(a_)))
        n = len(pts); vs = [(p[0], y - d, p[1]) for p in pts] + [(p[0], y + d, p[1]) for p in pts]; bm.free()
        return mesh(nm, vs, [tuple(range(n - 1, -1, -1))[::-1], tuple(range(n, 2 * n))[::-1]] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], [m], parent=r)
    rb(tag + '_ph', .5, 1.02, .05, 0, PHN); rb(tag + '_sc', .455, .97, .004, -.056, SCR, .07)
    # palm behind, thumb across the left edge, four fingertips round the right edge
    o = prim('sph', tag + '_palm', (.12, .2, -.55), (.5, .16, .55), SKN, parent=r, seg=16); prim('cyl', tag + '_wr', (.3, .28, -1.5), (.25, .19, .75), SKN, rot=(0, -.2, 0), parent=r, seg=14)
    prim('cyl', tag + '_slv', (.52, .32, -2.45), (.36, .28, .5), toon('slv', hx('e07a4a')), rot=(0, -.2, 0), parent=r, seg=14)
    for i, z in enumerate((.12, -.12, -.35, -.57)):
        prim('sph', f'{tag}_f{i}', (-.5, .02, z), (.1, .13, .085), SKN, parent=r, seg=10); prim('sph', f'{tag}_n{i}', (-.545, -.085, z), (.035, .03, .04), toon('nail', hx('ecc9b0'), mottle=0), parent=r, seg=8)
    prim('sph', tag + '_th', (.52, -.02, -.28), (.1, .13, .32), SKN, rot=(0, .12, 0), parent=r, seg=12); prim('sph', tag + '_tht', (.46, -.1, .0), (.085, .06, .13), SKN, rot=(0, -.35, 0), parent=r, seg=10)
    def T(nm, body, x, z, size, m, al='CENTER'):
        t = ext_text(tag + nm, body, (x, -.066, z), size, m, align=al); t.parent = r; t['same_idx'] = tag + '_sc'; return t
    def Bx(nm, x, z, w, h, m, y=-.063):
        b = prim('box', tag + nm, (x, y, z), (w / 2, .003, h / 2), m, parent=r); b['same_idx'] = tag + '_sc'; return b
    screen_fn(T, Bx); return r
# =============== SET A: beach, low jet, then the booking phone ===============
A_, b0 = begin('SETA', (0, 0, 0)); seaside('A')
for i, (x, y, h, l) in enumerate(((-4.6, 9, 8.5, 1.8), (-7.5, 15, 10, 2.0), (-5.5, 24, 9, 1.5), (-9, 33, 11, 2.2), (-6.5, 45, 10, 1.4), (-12, 22, 9, .8))): palm(f'pA{i}', x, y, h, l)
lounger('lA0', -2.2, 13, .1); lounger('lA1', -2.6, 19, .1)
for i, (x, y, rz) in enumerate(((1.0, 17, -.6), (1.8, 17.3, -.4))): still(f'bA{i}', x, y, rz, seed=20 + i, top='tee', bag='')
J = jet('jet', (0, 0, 0), 0, .62, gear=True); J.rotation_euler = (math.radians(4), math.radians(3), math.radians(28))
for f_, p in ((0, (17, 44, 17)), (19, (9.0, 58, 18.5)), (58, (-9, 90, 21))): J.location = p; J.keyframe_insert('location', frame=f_)
for fc_ in J.animation_data.action.fcurves:
    for kp in fc_.keyframe_points: kp.interpolation = 'LINEAR'
flip = F['Q1b'] + 13
def scA(T, Bx):
    Bx('top', 0, .82, .86, .2, GRN); T('t1', '香港 → 峴港', 0, .87, .115, WHITE); T('t2', 'HONG KONG → DA NANG', 0, .77, .068, WHITE)
    a = [T('a1', '單程 one-way fare', 0, .5, .075, GREYT), T('a2', 'HK$68', 0, .2, .235, INKT), T('a3', '未連稅 before tax', 0, -.04, .075, GREYT)]
    b = [T('b1', '來回連稅 return, with tax', 0, .5, .058, GREYT), T('b2', '約HK$959', 0, .2, .152, REDT), T('b3', 'about HK$959', 0, -.04, .095, REDT)]
    vis(a, F['Q1b'], flip); vis(b, flip, F['Q2']); Bx('btn', 0, -.62, .7, .2, YEL); T('bt', '細袋 small bag only', 0, -.62, .06, INKT)
PH = handphone('phA', (.1, -2.2, 2.05), .95, scA); vis([o for o in PH.children_recursive if not o.name.startswith(('phAa', 'phAb1', 'phAb2', 'phAb3'))], F['Q1b'], F['Q2'])
PH.rotation_euler = (math.radians(-6), 0, math.radians(-3)); drv(PH, 'location', 2, '2.05+0.015*sin(frame*0.2)')
shot('Q1', 0, 19, (1.8, -9, 2.4), (.2, 30, 7.8), (1.4, -7.6, 2.3), (-.4, 30, 7.8), 24)
shot('Q1b', F['Q1b'], F['Q2'] - 1, (.55, -5.5, 2.25), (.1, 0, 2.3), (.25, -4.85, 2.2), (.12, 0, 2.2), 26)
setclose(A_, b0)
# =============== SET B: the route on a 3D table map (Natural Earth, public domain) ===============
B_, b0 = begin('SETB', (0, -3000, 0)); K = 1.0
def pj(lon, lat, z=0): return ((lon - 109) * .961 * K, (lat - 16.5) * K, z)
prim('plane', 'seaB', (0, 0, 0), (60, 60, 1), DEEP)
here = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else '.'
GEO = json.load(open(os.path.join(here, 'region.json')))
from mathutils.geometry import tessellate_polygon
def slab(nm, rings, h, m):
    vs, fs = [], []
    for r in rings:
        P3 = [Vector(pj(*p)) for p in r]; b = len(vs); n = len(P3); vs += [(p.x, p.y, -.01) for p in P3] + [(p.x, p.y, h) for p in P3]
        for t in tessellate_polygon([P3]):
            t = [i for i in t]; A = (P3[t[1]] - P3[t[0]]).cross(P3[t[2]] - P3[t[0]]).z; fs.append(tuple(b + n + i for i in (t if A > 0 else t[::-1])))
        ar = sum(P3[i].x * P3[(i + 1) % n].y - P3[(i + 1) % n].x * P3[i].y for i in range(n))
        for i in range(n):
            j = (i + 1) % n; q = (b + i, b + j, b + n + j, b + n + i); fs.append(q if ar > 0 else q[::-1])
    return mesh(nm, vs, fs, [m])
slab('landB', GEO['land'], .12, toon('mapl', hx('efe2bf'), mottle=.05)); slab('vnB', GEO['vn'], .17, toon('mapv', hx('7dbb74'), mottle=.05))
# Phu Quoc shown at its true place, drawn a little larger so it can be seen
prim('cyl', 'pqB', pj(104.0, 10.2, .09), (.16, .26, .09), toon('mapv', hx('7dbb74')), seg=12)
HKG, DAD, HAN, PQC = (113.915, 22.309), (108.20, 16.044), (105.807, 21.221), (103.993, 10.17)
def pin(nm, ll, m): 
    x, y, _ = pj(*ll); prim('cone', nm + 'c', (x, y, .42), (.17, .17, .26), m, rot=(math.pi, 0, 0), seg=14); prim('sph', nm + 's', (x, y, .72), (.2, .2, .2), m, seg=14)
CT = math.radians(52)
def lab(nm, zh, en, ll, dx, dy, m, s=.62):
    x, y, _ = pj(*ll); w = max(len(zh) * s * 1.04, len(en) * s * .40) + .4; b = prim('box', nm, (x + dx, y + dy, 1.0), (w / 2, .03, s * .98), m, rot=(CT - math.pi / 2, 0, 0))
    for dz, bd, sz in ((s * .36, zh, s * .92), (-s * .46, en, s * .6)): t = text(nm + 't%.2f' % sz, bd, (x + dx, y + dy + dz * math.cos(CT) - .05 * math.sin(CT), 1.0 + dz * math.sin(CT) + .05 * math.cos(CT) - .02), sz, WHITE, rot=(CT, 0, 0)); t['same_idx'] = nm
pin('pH', HKG, RED); pin('pD', DAD, RED); lab('lH', '香港', 'HONG KONG', HKG, -.6, 1.5, NAVY); lab('lD', '峴港', 'DA NANG', DAD, -2.35, -.1, RED)
a_, b_ = Vector(pj(*HKG, .5)), Vector(pj(*DAD, .5)); f0, f1 = F['Q2'] + 5, F['Q2'] + 54; N = 34
def arc(t): q = a_ + (b_ - a_) * t; q.z = .5 + 1.9 * math.sin(math.pi * t); return q
for i in range(N):
    if i % 2: continue
    o = rod(f'arc{i}', arc(i / N), arc((i + 1.2) / N), .055, WHITE, seg=6); vis([o], f0 + int((f1 - f0) * i / N) + 1, F['Q3'])
J2 = jet('jm', (0, 0, 0), 0, .065, gear=False); J2.rotation_mode = 'QUATERNION'
for k_ in range(0, 26):
    t = k_ / 25; q = arc(t); d_ = (arc(min(1, t + .02)) - arc(max(0, t - .02))).normalized(); J2.location = q + Vector((0, 0, .12)); J2.rotation_quaternion = d_.to_track_quat('Y', 'Z')
    f_ = f0 + (f1 - f0) * t; J2.keyframe_insert('location', frame=f_); J2.keyframe_insert('rotation_quaternion', frame=f_)
shot('Q2', F['Q2'], F['Q3'] - 1, (2.0, -7.6, 15.5), (1.6, 2.4, 0), (.4, -9.0, 14.6), (.5, 1.2, 0), 26)
setclose(B_, b0)
# =============== SET C: Dragon Bridge over the Han River, passport and e-visa ===============
C_, b0 = begin('SETC', (0, -6000, 0)); prim('plane', 'rvC', (0, 200, 0), (400, 230, 1), toon('river', hx('5fa9c4'), mottle=.12))
DG = toon('dg', hx('f0b52e'), mottle=.05); DGD = toon('dgd', hx('d08a1e')); DR = toon('dr', hx('d2553a'))
by = 62; boxes_obj('deckC', [(0, by, 9, 220, 9, 1.0, 0), (0, by - 4.6, 9.9, 220, .15, .8, 1)] + [(x, by, 4, 3, 7, 9, 0) for x in (-58, -20, 20, 58)], [CONC, STEELW])
def dz(x): return 10.2 + 12.5 * abs(math.sin((x + 20) * math.pi / 40)) if abs(x) < 60 else 10.2
def tube(nm, pts, rad, m, seg=10):
    vs, fs = [], []; n = len(pts)
    for i, p in enumerate(pts):
        d_ = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized(); u = Vector((0, 1, 0)); v = d_.cross(u); r_ = rad(i / (n - 1)) if callable(rad) else rad
        for k_ in range(seg): a = 2 * math.pi * k_ / seg; vs.append(tuple(p + u * r_ * math.cos(a) + v * r_ * math.sin(a)))
    for i in range(n - 1):
        for k_ in range(seg): fs.append((i * seg + k_, i * seg + (k_ + 1) % seg, (i + 1) * seg + (k_ + 1) % seg, (i + 1) * seg + k_))
    fs += [tuple(range(seg))[::-1], tuple((n - 1) * seg + k_ for k_ in range(seg))]; o = mesh(nm, vs, fs, [m]); [setattr(p_, 'use_smooth', True) for p_ in o.data.polygons]; return o
pts = [Vector((x, by, 10.5 + 9.5 * (0.5 - 0.5 * math.cos((x + 60) * 2 * math.pi / 40)))) for x in [(-64 + i * 1.6) for i in range(78)]]
pts += [Vector((61.5, by, 11.4)), Vector((64, by, 14.5)), Vector((65.6, by, 18.2)), Vector((68.6, by, 20.4)), Vector((72, by, 20.2))]
tube('dragon', pts, lambda t: .35 + 1.5 * min(1, t * 6), DG)
for i in range(0, 77, 2):
    p = pts[i]; sc_ = mesh(f'fin{i}', [(p.x - .9, by, p.z + 1.2), (p.x + .9, by, p.z + 1.2), (p.x - .3, by, p.z + 2.9), (p.x, by - .4, p.z + 1.4)], [(0, 1, 2), (0, 3, 2), (3, 1, 2)], [DGD])
    if p.z > 13 : rod(f'hg{i}', (p.x, by - 2.6, 9.6), (p.x, by - .5, p.z - 1), .1, WHITE)
prim('sph', 'dh', (72.5, by, 20.6), (3.4, 2.2, 2.3), DG, seg=14); prim('sph', 'djaw', (75.6, by, 19.2), (2.6, 1.5, .8), DGD, rot=(0, .25, 0), seg=12); prim('sph', 'dsn', (76, by, 21.1), (2.4, 1.5, 1.0), DG, rot=(0, -.1, 0), seg=12)
prim('sph', 'dey', (73.6, by - 1.9, 21.9), (.6, .5, .6), WHITE, seg=10); prim('sph', 'dey2', (73.9, by - 2.35, 21.9), (.25, .2, .28), INKT, seg=8)
for i, (dx, dzz) in enumerate(((-1.2, 3.6), (-3.0, 3.0), (-4.2, 1.6))): mesh(f'horn{i}', [(72 + dx, by - .5, 21.6), (73 + dx, by + .5, 21.6), (70 + dx * 1.6, by, 22 + dzz)], [(0, 1, 2), (1, 0, 2)], [DGD if i else DR])
for o in list(bpy.data.objects):
    if o.name.startswith(('dragon', 'fin', 'hg', 'dh', 'djaw', 'dsn', 'dey', 'horn')) and o not in b0: o.location.x -= 52
rc = random.Random(4); tb = [(x, 210 + rc.uniform(-10, 20), h / 2, rc.uniform(9, 16), 10, h, rc.randrange(4)) for x in range(-150, 170, 15) for h in [rc.choice((14, 18, 24, 32, 46, 60))]]
boxes_obj('cityC', tb, [toon('ct%d' % i, hx(c)) for i, c in enumerate(('e8d6b8', 'c9d6da', 'e2b9a0', 'b5c4c0'))]); boxes_obj('cityCw', [(b[0], b[1] - 5.2, z, b[3] * .8, .2, 1.2, 0) for b in tb for z in range(4, int(b[5]) - 1, 4)], [toon('ctw', hx('7b93a5'))]); boxes_obj('bankC', [(0, 196, .6, 420, 4, 2, 0)], [CONC])
for i, (x, y, sx, sy, h) in enumerate(((-120, 420, 120, 30, 70), (80, 430, 140, 30, 54))): hill(f'hC{i}', x, y, sx, sy, h, HG2)
boxes_obj('ledge', [(0, 2.2, -1.5, 14, 1.6, 5.0, 0), (0, 1.35, 1.04, 14, .3, .1, 0)], [toon('ledge', hx('e6dccb'))])
PP = empty('pp', (-.55, 1.75, 1.0)); PP.rotation_euler = (math.radians(-12), 0, math.radians(9)); prim('box', 'ppb', (0, 0, .68), (.48, .035, .68), NAVY, parent=PP)
for dz_, bd, s_, m in ((1.12, '香港特別行政區', .115, GOLD), (.98, 'HONG KONG', .1, GOLD), (.34, '護照', .2, GOLD), (.16, 'PASSPORT', .115, GOLD)): t = text(f'pp{dz_}', bd, (0, -.045, dz_), s_, m); t.parent = PP; t['same_idx'] = 'ppb'
r_ = prim('cyl', 'ppr', (0, -.04, .68), (.15, .15, .006), GOLD, rot=(math.pi / 2, 0, 0), seg=24, parent=PP)
EV = empty('ev', (.62, 1.85, 1.0)); EV.rotation_euler = (math.radians(-12), 0, math.radians(-7)); prim('box', 'evb', (0, 0, .78), (.58, .012, .78), SCR, parent=EV)
b = prim('box', 'evh', (0, -.016, 1.36), (.54, .004, .13), GRN, parent=EV); b['same_idx'] = 'evb'
for dz_, bd, s_, m in ((1.36, '越南電子簽證', .14, WHITE), (1.1, 'VIETNAM E-VISA', .12, INKT), (.8, 'US$25', .26, REDT), (.52, '約 about HK$195', .115, INKT)): t = text(f'ev{dz_}', bd, (0, -.024, dz_), s_, m); t.parent = EV; t['same_idx'] = 'evb'
boxes_obj('evl', [(-.05, -.016, .3 - i * .1, .8 - i * .15, .006, .025, 0) for i in range(2)], [GREYT]).parent = EV
for f_, z_ in ((F['Q3'], 2.4), (F['Q3'] + 17, 2.4), (F['Q3'] + 22, 1.0)): EV.location = (.62, 1.85, z_ if z_ < 2 else 1.0); EV.scale = (1, 1, 1 if z_ < 2 else .001); EV.keyframe_insert('scale', frame=f_)
boat = boxes_obj('boatC', [(0, 0, .5, 9, 2.6, 1.0, 0), (-.5, 0, 1.7, 6, 2.2, 1.4, 1), (-.5, 0, 2.6, 7, 2.6, .2, 0)], [RED, WHITE]); drv(boat, 'location', 0, '-6+0.12*(frame-121)'); boat.location.y = 36
shot('Q3', F['Q3'], F['Q4'] - 1, (-.5, -2.5, 2.5), (7, 40, 8.4), (-.05, -2.1, 2.45), (4, 40, 8.4), 22)
setclose(C_, b0)
# =============== SET D: Phu Quoc, white beach and the island cable car ===============
D_, b0 = begin('SETD', (0, -9000, 0)); seaside('D')
for i, (x, y, h, l) in enumerate(((-6.8, 12, 9, 2.0), (-9, 18, 10, 1.6), (-6.4, 27, 9.5, 2.0), (-10, 38, 11, 1.2))): palm(f'pD{i}', x, y, h, l)
for i, (x, y, sx, sy, h) in enumerate(((34, 150, 16, 12, 8), (66, 215, 26, 16, 14), (20, 260, 22, 14, 9))): hill(f'iD{i}', x, y, sx, sy, h, HG, z=-1); hill(f'iDs{i}', x, y, sx * 1.08, sy * 1.08, 1.4, SAND, z=-.4)
TW = [Vector((13, 60, 25)), Vector((30, 148, 36)), Vector((58, 212, 42)), Vector((22, 262, 40))]
for i, t_ in enumerate(TW[:3]):
    for s_ in (-1, 1): rod(f'tw{i}{s_}', (t_.x + s_ * 2.6, t_.y, 0), (t_.x + s_ * .7, t_.y, t_.z), .5, CONC, seg=6)
    boxes_obj(f'twc{i}', [(t_.x, t_.y, t_.z, 6.5, 1.2, .8, 0), (t_.x, t_.y, t_.z * .5, 4, .8, .8, 0)], [CONC])
W0 = Vector((-9, -6, 17))
for s_ in (-1, 1):
    rod(f'cb{s_}', W0 + Vector((s_ * 2.8, 0, 0)), TW[0] + Vector((s_ * 2.8, 0, .2)), .06, DARK); 
    for i in range(2): rod(f'cb{s_}{i}', TW[i] + Vector((s_ * 2.8, 0, .2)), TW[i + 1] + Vector((s_ * 2.8, 0, .2)), .09, DARK)
CAB = [toon('cab%d' % i, hx(c)) for i, c in enumerate(('d2453a', 'f0b52e', '3f7fc0'))]
for i in range(6):
    g = empty(f'cab{i}'); s_ = 1 if i % 2 else -1; prim('box', f'cab{i}b', (0, 0, -3.1), (1.3, 1.1, 1.15), CAB[i % 3], parent=g); prim('box', f'cab{i}w', (0, 0, -2.8), (1.33, 1.13, .55), GLASS, parent=g); prim('box', f'cab{i}r', (0, 0, -1.9), (1.1, .9, .12), WHITE, parent=g); prim('box', f'cab{i}h', (0, 0, -1.0), (.09, .09, .95), DARK, parent=g)
    A0, A1 = (W0, TW[0]) if i < 3 else (TW[0], TW[1]); u = (.45, .68, .9, .2, .5, .8)[i]; d_ = A1 - A0
    for ax in range(3): drv(g, 'location', ax, f'{A0[ax] + (s_ * 2.8 if ax == 0 else 0):.2f}+{d_[ax]:.2f}*({u}+{s_ * -.0011:.5f}*(frame-190))')
# wooden swing on the sand + basket boat
for s_ in (-1, 1): rod(f'sw{s_}', (s_ * 1.3 - .8, 12, 0), (s_ * 1.3 - .8, 12, 3.4), .09, WOOD, seg=8); 
rod('swt', (-2.4, 12, 3.4), (.8, 12, 3.4), .09, WOOD, seg=8); SW = empty('swg', (-.8, 12, 3.4)); drv(SW, 'rotation_euler', 0, '0.3*sin(frame*0.13)')
for s_ in (-1, 1): prim('cyl', f'swr{s_}', (s_ * .38, 0, -1.35), (.02, .02, 1.35), WOOD, parent=SW, seg=5)
prim('box', 'swb', (0, 0, -2.72), (.5, .2, .04), WOOD, parent=SW); sp_ = person('swp', hx('d65a4a'), hx('f0e6d0'), walk=False, sit=True, hair='long', top='tee', bag='', shadow=False, rr=random.Random(3)); sp_.parent = SW; sp_.location = (0, -.12, -3.58)
prim('sph', 'bskt', (4.6, 15, .25), (1.2, 1.2, .55), WOOD, seg=16); prim('cyl', 'bskti', (4.6, 15, .5), (1.05, 1.05, .05), toon('bski', hx('c49a68')), seg=16)
lounger('lD0', -3.6, 17.5, .15); lounger('lD1', -4.0, 22, .15)
walkto('wD1', 2.3, 7.4, 3.0, 12.4, F['Q6'], END, seed=31, top='tee', bag=''); walkto('wD2', 1.5, 7.4, 2.2, 12.4, F['Q6'], END, seed=35, top='tee', bag='')
for n_ in ('wD1', 'wD2'): vis([o for o in bpy.data.objects[n_].children_recursive if o.type == 'MESH'], F['Q6'])
shot('Q4', F['Q4'], F['Q5'] - 1, (.2, -2.6, 2.0), (3.0, 40, 9.5), (.8, -.6, 2.1), (3.6, 40, 9.2), 23)
shot('Q6', F['Q6'], END, (1.9, .2, 1.8), (1.0, 30, 9.2), (1.9, 1.0, 1.8), (1.0, 30, 9.2), 22)
setclose(D_, b0)
# =============== SET E: tonight, 11:45 pm: phone on the desk, suitcase, window ===============
E_, b0 = begin('SETE', (0, -12000, 0)); prim('plane', 'flE', (0, 0, 0), (12, 8, 1), toon('fle', hx('b98d63')), coll=GROUND)
ROOM = toon('room', hx('8f86a8'), mottle=.04); boxes_obj('wE', [(-5.9, 3, 3, 7, .3, 6, 0), (5.9, 3, 3, 7, .3, 6, 0), (0, 3, .55, 6, .3, 1.7, 0), (0, 3, 8, 18, .3, 6.0, 0)] + [(0, 2.95, 1.45, 5.2, .5, .12, 1), (0, 2.95, 5.0, 5.0, .3, .12, 1), (-2.45, 2.95, 3.2, .12, .3, 3.6, 1), (2.45, 2.95, 3.2, .12, .3, 3.6, 1), (0, 2.95, 3.2, .08, .2, 3.6, 1)], [ROOM, WHITE])
re_ = random.Random(8); nb = [(x, 60 + re_.uniform(0, 15), h / 2 - 20, 6.5, 6, h, re_.randrange(2)) for x in range(-45, 50, 8) for h in [re_.choice((24, 30, 36, 44))]]
boxes_obj('ntE', nb, [toon('nb1', hx('4d5478')), toon('nb2', hx('5e6388'))]); boxes_obj('ntw', [(b[0] + dx, b[1] - 3.1, z, 1.1, .1, 1.3, 0) for b in nb for dx in (-2, 0, 2) for z in range(-16, int(b[5] - 21), 3) if re_.random() < .5], [glow('nw', hx('ffd9a0'))], coll=NOINK); hill('nh', 0, 130, 80, 20, 34, toon('nhl', hx('565c86')), z=-10)
boxes_obj('dsk', [(0, .6, .95, 7, 2.6, .14, 0), (-3, .6, .45, .16, 2.2, .9, 0), (3, .6, .45, .16, 2.2, .9, 0)], [WOOD])
sg = empty('sg', (-1.62, 1.1, 1.02)); boxes_obj('sgb', [(0, 0, .72, 1.05, .5, 1.25, 0)] + [(x, -.26, .72, .06, .03, 1.15, 1) for x in (-.35, -.12, .12, .35)] + [(-.22, 0, 1.62, .04, .04, .6, 2), (.22, 0, 1.62, .04, .04, .6, 2), (0, 0, 1.92, .5, .06, .06, 2)], [toon('sc1', hx('e07a4a')), toon('sc2', hx('c0603a')), DARK]).parent = sg
prim('cyl', 'mug', (1.5, .4, 1.18), (.16, .16, .17), TEAL, seg=16); prim('cyl', 'lampb', (1.9, 1.2, 1.05), (.25, .25, .04), DARK, seg=16); prim('cyl', 'lamps', (1.9, 1.2, 1.7), (.03, .03, .65), DARK, seg=8); prim('frustum', 'lampc', (1.9, 1.2, 2.5), (.42, .42, .26), glow('lampg', hx('ffdca0')), seg=18)
cl = empty('clk', (.1, .2, 1.02)); cl.rotation_euler = (math.radians(-10), 0, 0); prim('box', 'ckb', (0, 0, .98), (.62, .05, .98), PHN, parent=cl); prim('box', 'cks', (0, -.054, .98), (.56, .004, .9), toon('ckn', hx('22284a'), mottle=0), parent=cl)
def ct(nm, bd, z, s_, m): t = text(nm, bd, (0, -.066, z), s_, m); t.parent = cl; t['same_idx'] = 'cks'; return t
ct('c0', '今晚截止', 1.62, .2, WHITE); ct('c0e', 'ENDS TONIGHT', 1.42, .115, WHITE); vis([ct('c1', '11:44', 1.0, .34, YEL)], F['Q5'], F['Q5'] + 15); vis([ct('c2', '11:45', 1.0, .34, YEL)], F['Q5'] + 15, F['Q6']); ct('c3', 'PM 晚上', .7, .15, WHITE); prim('box', 'ckbtn', (0, -.06, .33), (.44, .004, .13), GRN, parent=cl)['same_idx'] = 'cks'; ct('c4', '搶先訂 BOOK', .33, .115, WHITE)
shot('Q5', F['Q5'], F['Q6'] - 1, (.4, -3.3, 2.5), (0, 1, 2.3), (.2, -2.7, 2.4), (.05, 1, 2.2), 26)
setclose(E_, b0)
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
sc.frame_end = 294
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

sc.frame_end = 294
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')

