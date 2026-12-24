# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1217)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = 662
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



# =============== ODD ATLAS: Idaho panhandle ===============
import json, os
HERE = os.path.dirname(os.path.abspath([a for a in sys.argv if a.endswith('scene.py')][0]))
G = json.load(open(HERE + '/geo.json')); TM = json.load(open(HERE + '/times.json')); L = TM['L']
def wt(word, after=0.0): return next(b for a, b, c in TM['words'] if a.lower().strip('.,') == word and b >= after - .01)
fr = lambda t: int(round(t * 15))
END = 663
B = dict(a=0, s=fr(L[1]), g=fr(L[2]), m=fr(L[3]), h=fr(L[4]), k=fr(wt('smaller', L[4]) - .45), mi=fr(L[5]), e=fr(L[6]), c=fr(wt('went', L[6]) - .1), n=fr(L[7]), v=fr(L[8]), q=fr(L[9]), o=fr(wt('and', L[9]) - .05), d=fr(L[10]), z=fr(L[11]), f=fr(L[12]))
print('BEATS', B)
sky(0, *DAY)
sky(B['h'], *GOLDEN); sky(B['k'], *DAY); sky(B['o'], *GOLDEN); sky(B['d'], *SUNSET); sky(B['z'], *DAY)
AMB = toon('amb', hx('e9a93a')); MTB = toon('mtb', hx('5f97a8')); WYR = toon('wyr', hx('cf8068')); TXR = toon('txr', hx('c4513f')); CAN = toon('can', hx('c3cbb8'))
SEAM = toon('seam', hx('86b0c2'), mottle=.12); PAPERS = [toon('p%d' % i, hx(c)) for i, c in enumerate(('e2d6b6', 'd6c7a2', 'e8dfc6', 'cfc6a8'))]
SNOW = toon('snow', hx('f3f3ee')); ROCK = toon('rock', hx('8f8a86')); ROCKB = toon('rockb', hx('7c8478')); PINE = toon('pine', hx('3f6b52')); WOOD = toon('wood', hx('9a6c48')); WOODD = toon('woodd', hx('70492f')); PLANK = toon('plank', hx('b98a5e'))
COAT = [hx('34343f'), hx('4b3a30'), hx('2f4858'), hx('54503f'), hx('5a3038')]; PANT = [hx('2c2c33'), hx('4b4038'), hx('5a6472')]
def onoff(obs, spans):
    for ob in obs:
        ob.hide_render = True; ob.keyframe_insert('hide_render', frame=-1)
        for a, b in spans:
            ob.hide_render = False; ob.keyframe_insert('hide_render', frame=a); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=b)
def fam(root): return [root] + list(root.children_recursive)
def ease(ob, path, idx, keys):
    for f, v in keys:
        if idx is None: setattr(ob, path, v); ob.keyframe_insert(path, frame=f)
        else: getattr(ob, path)[idx] = v; ob.keyframe_insert(path, index=idx, frame=f)
def slab(nm, polys, z0, z1, mat, side=None, org=(0, 0), rotz=0):
    me = bpy.data.meshes.new(nm); bm = bmesh.new()
    for p in polys:
        ar = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
        q = p if ar > 0 else p[::-1]
        q = [(x - org[0], y - org[1]) for x, y in q]; q = [(x * math.cos(rotz) - y * math.sin(rotz), x * math.sin(rotz) + y * math.cos(rotz)) for x, y in q]
        t = [bm.verts.new((x, y, z1)) for x, y in q]; b = [bm.verts.new((x, y, z0)) for x, y in q]
        bm.faces.new(t); n = len(q)
        for i in range(n): f_ = bm.faces.new((b[i], b[(i + 1) % n], t[(i + 1) % n], t[i])); f_.material_index = 1
    bm.to_mesh(me); bm.free(); me.materials.append(mat); me.materials.append(side or mat)
    ob = bpy.data.objects.new(nm, me); ob.location = (org[0], org[1], 0); INK.objects.link(ob); return ob
def ribbon(nm, pts, z, r, mat, grow=None):
    cu = bpy.data.curves.new(nm, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 1; s = cu.splines.new('POLY'); s.points.add(len(pts) - 1)
    for i, p in enumerate(pts): s.points[i].co = (p[0], p[1], z, 1)
    cu.materials.append(mat); ob = bpy.data.objects.new(nm, cu); INK.objects.link(ob)
    if grow: cu.bevel_factor_end = 0; cu.keyframe_insert('bevel_factor_end', frame=grow[0]); cu.bevel_factor_end = 1; cu.keyframe_insert('bevel_factor_end', frame=grow[1])
    return ob
def peak(nm, x, y, z, r, h, parent=None, seg=6, rock=ROCK, a=0):
    b = prim('cone', nm, (x, y, z + h / 2), (r, r, h / 2), rock, seg=seg, rot=(0, 0, a), parent=parent); c = prim('cone', nm + 's', (x, y, z + h * .81), (r * .42, r * .42, h * .21), SNOW, seg=seg, rot=(0, 0, a), parent=parent)
    for o in (b, c):
        for p_ in o.data.polygons: p_.use_smooth = False
    return b
def along(pts, step):
    out = [pts[0]]; acc = 0
    for a, b in zip(pts, pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1]); acc += d
        if acc >= step: out.append(b); acc = 0
    return out
def tophat(nm, brim=True):
    h = bpy.data.objects[nm + '_hd']; m = toon('hatk', hx('2a2830')); prim('cyl', nm + '_h1', (0, -.01, .19), (.15, .16, .012), m, parent=h, seg=14); prim('cyl', nm + '_h2', (0, -.01, .28), (.098, .105, .1), m, parent=h, seg=14)
def widehat(nm, c='8a6a48'):
    h = bpy.data.objects[nm + '_hd']; m = toon('hat' + c, hx(c)); prim('cyl', nm + '_h1', (0, -.01, .18), (.2, .21, .014), m, parent=h, seg=14); prim('frustum', nm + '_h2', (0, -.01, .24), (.105, .11, .06), m, parent=h, seg=14)
def beard(nm, c='4a3a30'):
    h = bpy.data.objects[nm + '_hd']; prim('sph', nm + '_bd', (0, .055, .035), (.066, .055, .07), toon('bd' + c, hx(c)), parent=h, seg=10)
def gent(nm, x, y, rz, i=0, hat='', **k):
    p = still(nm, x, y, rz, seed=i + 900, cloth=k.pop('cloth', COAT[i % 5]), pants=PANT[i % 3], hair='short', top='shirt', bag='', face=True, **k); prim('box', nm + '_tie', (0, .112, 1.33), (.045, .012, .02), toon('tie', hx('c8443a')), parent=p)
    if i % 2 == 0: beard(nm, ('4a3a30', '8a8078', '2f2a2a')[i % 3])
    if hat == 'top': tophat(nm)
    if hat == 'wide': widehat(nm)
    return p
def vote(nm, side, f0, ph):
    s = bpy.data.objects[f'{nm}_sh{side}']; e = bpy.data.objects[f'{nm}_el{side}']; e.animation_data_clear(); s.animation_data_clear(); e.rotation_euler = (.15, 0, 0); s.rotation_euler = (0, 0, 0)
    drv(s, 'rotation_euler', 0, f'0.1+2.75*min(1,max(0,(frame-{f0})/7))+0.06*sin(frame*0.4+{ph})')
def edgerton(nm, x, y, rz, walk=None):
    kw = dict(cloth=hx('8f2f3a'), pants=hx('2c2c33'), hair='short', top='shirt', bag='', face=True)
    p = walkto(nm, *walk, seed=5, **kw) if walk else still(nm, x, y, rz, seed=5, **kw)
    beard(nm, '3a2c26'); tophat(nm); return p
def rolled(nm):
    el = bpy.data.objects[nm + '_el1']; prim('cyl', nm + '_map', (0, .03, -.3), (.05, .05, .36), CREAM, rot=(math.pi / 2, 0, 0), parent=el, seg=10); prim('cyl', nm + '_mapb', (0, .03, -.3), (.056, .056, .05), RED, rot=(math.pi / 2, 0, 0), parent=el, seg=10)
# =============== the map (1 unit = 18.5 km, equal-area) ===============
prim('plane', 'sea', (40, -20, -.6), (420, 420, 1), SEAM, coll=GROUND)
slab('canada', G['CA'], -.6, .1, CAN)
i = 0
for k_, v in G.items():
    if k_.startswith('s_'): slab(k_, v, -.6, .1 + .02 * (i % 3), PAPERS[(i * 3) % 4] if k_ not in ('s_Montana',) else PAPERS[0], toon('pside', hx('b7a884'))); i += 1
AMBD = toon('ambd', hx('b97a26'))
ida = slab('idaho', G['ID'], 0, 1.3, AMB, AMBD)
def person_on(nm, x, y, z, rz, sd, c):
    p = still(nm, x, y, rz, seed=sd, cloth=hx(c), pants=hx('34374a'), hair=('cap', 'long')[sd % 2], top='jacket', bag='', face=True); p.location.z = z; return p
TP = toon('tape', hx('f7e06a'), mottle=0); TK = toon('tick', hx('2a2430'), mottle=0)
def tape(nm, a, b, z, w, grow=None, n=9):
    r = empty(nm, (a[0], a[1], z)); L_ = b[0] - a[0]; prim('box', nm + 'b', (L_ / 2, 0, 0), (L_ / 2, .03 * w / .16, w), TP, parent=r)
    for i in range(1, n): prim('box', f'{nm}t{i}', (L_ * i / n, -.035 * w / .16, w * .35), (.02 * w / .16, .01, w * (.6 if i % 3 == 0 else .35)), TK, parent=r)
    if grow: ease(r, 'scale', 0, [(grow[0], .02), (grow[1], 1)])
    return r
a_, b_ = G['TAPE']; TY = a_[1] - .9; TZ = 1.3
t1 = tape('tp1', (a_[0] + .42, TY), (b_[0] - .3, TY), TZ + 1.06, .16)
p1 = person_on('surW', a_[0] + .12, TY, TZ, -math.pi / 2, 4, 'c8443a'); p2 = person_on('surE', b_[0] + .02, TY, TZ, math.pi / 2, 7, '3f6fa8')
for n_ in ('surW', 'surE'):
    for s_ in (-1, 1): reach(n_, s_, .95, .45)
c_, d_ = G['TAPE2']; t2 = tape('tp2', c_, d_, 2.2, .75, (B['s'] - 2, B['s'] + 16), n=18)
onoff(fam(t2), [(B['s'] - 2, B['g'])])
onoff([o for r in (t1, p1, p2) for o in fam(r)], [(0, B['g']), (B['f'], END + 1)])
# pines on Idaho, small life
rr = random.Random(3)
from mathutils.geometry import intersect_point_tri_2d
def inside(p, poly):
    c = False; j = len(poly) - 1
    for i in range(len(poly)):
        if (poly[i][1] > p[1]) != (poly[j][1] > p[1]) and p[0] < (poly[j][0] - poly[i][0]) * (p[1] - poly[i][1]) / (poly[j][1] - poly[i][1]) + poly[i][0]: c = not c
        j = i
    return c
IDP = G['ID'][0]; pn = []
for i in range(400):
    x, y = rr.uniform(-13, 12), rr.uniform(-17, 19.0)
    if inside((x, y), IDP) and all(inside((x + u, y + v), IDP) for u, v in ((.7, 0), (-.7, 0), (0, .7), (0, -.7))) and all(math.hypot(x - a, y - b) > 1.7 for a, b in pn) and (y > -6 or rr.random() < .25): pn.append((x, y))
pines = []
for i, (x, y) in enumerate(pn[:70]):
    s = rr.uniform(.55, .85); pines.append(prim('cone', f'pi{i}', (x, y, 1.3 + s * .9), (s * .5, s * .5, s * .9), PINE, seg=7))
G63 = B['g']; onoff(pines + [ida], [(0, G63), (B['n'], B['v']), (B['f'], END + 1)])
# 1863 giant + Texas
gi = slab('giant', G['G63'], 0, 2.6, AMB, AMBD); onoff([gi], [(B['g'], B['h'])]); ease(gi, 'scale', 2, [(B['g'], .4), (B['g'] + 9, 1.12), (B['g'] + 13, 1)])
tx = slab('texas', G['TX'], 0, 2.6, TXR, toon('txd', hx('8f3428')), org=(71, -80), rotz=math.radians(9)); tx.location = (71, -80, 0)
fT = fr(wt('was', L[2])); ease(tx, 'location', 0, [(fT - 6, 100), (fT + 10, 17)]); ease(tx, 'location', 1, [(fT - 6, -80), (fT + 10, -60)]); ease(tx, 'location', 2, [(fT - 6, 0), (fT + 2, 6), (fT + 10, .3)])
onoff([tx], [(B['g'], B['m'])])
mr_ = slab('mtrise', G['MT'], 0, 1, MTB, toon('mtd', hx('3f6f80'))); wr_ = slab('wyrise', G['WY63'], 0, 1, WYR, toon('wyd', hx('9a5544')))
fM, fW = fr(wt('montana', L[3])) - 4, fr(wt('almost', L[3])) - 2
ease(mr_, 'scale', 2, [(fM, 2.5), (fM + 8, 4.0)]); ease(wr_, 'scale', 2, [(fW, 2.5), (fW + 8, 4.0)]); onoff([mr_], [(fM, B['h'])]); onoff([wr_], [(fW, B['h'])])
# the line Idaho asked for
ask = slab('ask', G['ASK'], 0, 1.8, AMB, AMBD); onoff([ask], [(B['k'], B['e'])]); mt3 = slab('mt3', G['EMT'], 0, .7, MTB, toon('mtd', hx('3f6f80'))); onoff([mt3], [(B['k'], B['e'])])
DV = along(G['DIV'], 1.45); fR = fr(wt('rocky', L[4])) - 6; dvo = []
for i, (x, y) in enumerate(DV):
    r_ = random.Random(i).uniform(.8, 1.15); q = peak(f'dv{i}', x, y, 0, 1.15 * r_, 1.9 * r_ + 1.8, a=i); dvo += [q, bpy.data.objects[f'dv{i}s']]
    f0 = B['k'] - 1 + int(max(0, fR - B['k']) * .3 + i * .5)
    for o in dvo[-2:]:
        z1 = o.location.z; ease(o, 'location', 2, [(f0, z1 - 5), (f0 + 7, z1)])
onoff(dvo, [(B['k'], B['e'])])
mx, my = G['MIS']; pin = empty('pin', (mx, my, 1.8)); prim('cyl', 'pinr', (0, 0, 1.3), (.09, .09, 1.3), DARK, parent=pin, seg=8); prim('sph', 'pinb', (0, 0, 2.9), (.62, .62, .62), RED, parent=pin, seg=14)
fP = fr(wt('missoula')) - 6; ease(pin, 'location', 2, [(fP, 9), (fP + 6, 1.7), (fP + 8, 2.1), (fP + 10, 1.8)]); onoff(fam(pin), [(fP, B['e'])])
# Edgerton's line
mtn = slab('mtn', G['MT'], 0, 1.3, MTB, toon('mtd', hx('3f6f80'))); onoff([mtn], [(B['n'], B['v'])]); ease(mtn, 'scale', 2, [(B['n'], .5), (fr(wt('montana', L[7])) - 8, .5), (fr(wt('montana', L[7])), 1.15), (fr(wt('montana', L[7])) + 4, 1)])
BP = [p[:2] for p in G['BIT'] if 45.4 < p[2] < 48.1]; fB = fr(wt('border', L[7])); BM = along(BP, 1.35); bto = []
line = ribbon('bline', [p[:2] for p in G['BIT']][::3], 1.45, .2, REDT, (fB - 2, fB + 24)); onoff([line], [(fB - 2, B['v'])])
fBt = fr(wt('bitterroot')) - 22
for i, (x, y) in enumerate(BM):
    r_ = random.Random(50 + i).uniform(.8, 1.1); peak(f'bt{i}', x - .5, y - .3, 0, 1.0 * r_, 1.6 * r_ + 1.4, a=i)
    for o in (bpy.data.objects[f'bt{i}'], bpy.data.objects[f'bt{i}s']):
        bto.append(o); z1 = o.location.z; f0 = fBt + i // 2; ease(o, 'location', 2, [(f0, z1 - 5), (f0 + 7, z1)])
onoff(bto, [(B['n'], B['v'])])
# the valleys leave
val = slab('valleys', G['WMT'], 0, 1.3, AMB, AMBD); fV = fr(wt('took', L[12])); ease(val, 'location', 2, [(fV, 0), (fV + 5, 2.6), (fV + 18, 2.2)]); ease(val, 'location', 0, [(fV + 3, 0), (fV + 20, 24)])
ease(val, 'location', 0, [(-3, .3), (3, 3.2), (9, 12), (16, 34), (B['f'], 0)]); ease(val, 'location', 2, [(-3, .6), (4, 3.2), (16, 5), (B['f'], 0)]); ease(val, 'rotation_euler', 2, [(-3, 0), (4, -.05), (16, -.5), (B['f'], 0)])   # hook: the lost land tears off at frame 0
onoff([val], [(0, 17), (B['f'], fr(wt('left')))])
CUR = [0, 0, 0]
def path(nm, f0, keys, lens=24):
    c = cam(nm, keys, lens); SHOTS.append((f0, c))
    for ob in (c, bpy.data.objects[nm + '_tgt']):
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
HOOK = ((-4.6, -23.0, 44), (-3.0, 4.6, 0))
CLOSE = ((-9.4, 11.2, 6.6), (-10.1, 19.6, 2.0)); DIVE = tuple(tuple(a + (b - a) * .1 for a, b in zip(p, q)) for p, q in zip(HOOK, CLOSE))
path('A', 0, [(-7, *HOOK), (0, *DIVE), (22, *CLOSE), (B['s'], (-9.9, 11.6, 6.1), (-10.1, 19.6, 2.1))])
shot('As', B['s'], B['g'] - 1, (-.2, -39, 33), (-.2, -8.5, 0), (-.2, -41, 36), (-.2, -7.5, 0))
path('G', B['g'], [(B['g'], (16, -34, 84), (16, -14, 0)), (fT - 8, (16, -32, 80), (16, -13, 0)), (fT + 9, (16, -45, 112), (16, -32, 0)), (B['m'], (16, -44, 109), (16, -32, 0))])
shot('M', B['m'], B['h'] - 1, (15, -50, 66), (15.5, -3, 0), (15, -47, 62), (15.5, -3, 0))
shot('K', B['k'], B['mi'] - 1, (4, -21, 36), (-.5, 5.5, 0), (3, -17, 31), (-1, 6.5, 0))
path('Mi', B['mi'], [(B['mi'], (3, -17, 31), (-1, 6.5, 0)), (B['mi'] + 13, (1.5, -7, 15), (-.6, 8.6, 1.4)), (B['e'], (1.2, -6.4, 14.4), (-.6, 8.6, 1.4))])
path('N', B['n'], [(B['n'], (12, -38, 60), (13, 1, 0)), (fB - 10, (10, -36, 56), (12, 1, 0)), (fB + 16, (1, -20, 31), (-1.5, 6, 0)), (B['v'], (-.5, -16, 26), (-2.5, 6.6, 0))])
path('F', B['f'], [(B['f'], (-3, -24, 47), (-1, 4.6, 0)), (fV + 14, (-4, -24, 46), (-3, 4.8, 0)), (END - 9, *HOOK), (END, *DIVE)])
# =============== hall: Idaho lawmakers, Lewiston ===============
def flag(nm, x, y, z, w=2.4, p=None):
    h = w * .6; r = empty(nm, (x, y, z)); 
    boxes_obj(nm + 's', [(0, 0, h / 2 - h / 13 * (i + .5), w, .04, h / 13, i % 2) for i in range(13)] + [(-w * .29, -.02, h * .23, w * .42, .05, h * .54, 2)], [RED, WHITE, NAVY]).parent = r
    for i in range(12): prim('sph', f'{nm}st{i}', (-w * .45 + (i % 4) * w * .105, -.055, h * .42 - (i // 4) * h * .18), (.035, .01, .035), WHITE, coll=NOINK, parent=r, seg=6)
    return r
def wallmap(nm, x, y, z, s, key, p=None):
    r = empty(nm, (x, y, z)); prim('box', nm + 'b', (0, 0, 0), (2.1, .05, 1.7), CREAM, parent=r); boxes_obj(nm + 'f', [(0, 0, 1.75, 4.4, .16, .12, 0), (0, 0, -1.75, 4.4, .16, .12, 0), (-2.15, 0, 0, .12, .16, 3.6, 0), (2.15, 0, 0, .12, .16, 3.6, 0)], [WOODD]).parent = r
    for k_, m in key:
        o = slab(nm + k_, G[k_], 0, 1, m); o.parent = r; o.rotation_euler = (math.pi / 2, 0, 0); o.scale = (s, s, .04); o.location = (-15 * s, -.05, 0)
    return r
H_, b0 = begin('HALL', (1000, 0, 0))
prim('plane', 'hfl', (0, 0, 0), (9, 12, 1), PLANK, coll=GROUND)
boxes_obj('hw', [(0, 6, 3, 16, .3, 6, 0), (-6, 0, 3, .3, 14, 6, 0), (6, 0, 3, .3, 14, 6, 0)] + [(0, 5.8, .3 + i * .5, 12, .06, .05, 1) for i in range(12)] + [(-5.8, 0, .3 + i * .5, .06, 14, .05, 1) for i in range(12)] + [(5.8, 0, .3 + i * .5, .06, 14, .05, 1) for i in range(12)] + [(0, -4 + i * 3.2, 5.9, 12, .35, .35, 1) for i in range(4)] + [(0, 0, 6.15, 12, 14, .1, 0)], [WOOD, WOODD])
wallmap('hm', 0, 5.6, 3.55, .062, (('G63', AMB),))
for s_ in (-1, 1): boxes_obj(f'hwin{s_}', [(s_ * 4.2, 5.75, 3.4, 1.5, .12, 2.1, 0), (s_ * 4.2, 5.7, 3.4, 1.3, .12, 1.9, 1), (s_ * 4.2, 5.62, 3.4, .08, .1, 1.9, 0), (s_ * 4.2, 5.62, 3.4, 1.3, .1, .08, 0)], [CREAM, glow('winl', hx('ffe2a0'))])
boxes_obj('htb', [(0, 1.0, .86, 5.4, 1.7, .1, 0), (0, 1.0, .45, 4.8, 1.2, .75, 1)] + [(-1.5 + i * 1.1, .8 + .3 * (i % 2), .93, .55, .4, .02, 2) for i in range(4)], [WOOD, WOODD, CREAM])
gent('sp', 0, 4.6, math.pi, 1); reach('sp', 1, 1.3, .3)
for i, x in enumerate((-2.3, -.9, .9, 2.3)): gent(f'hb{i}', x, 2.5, math.pi, i + 2); vote(f'hb{i}', 1, B['h'] + 10 + i * 4, i)
for i, (x, y) in enumerate(((-3.5, 1.6), (-3.7, .2), (3.5, 1.6), (3.7, .2))): gent(f'hs{i}', x, y, -math.pi / 2 if x < 0 else math.pi / 2, i + 6, hat=('', 'top')[i % 2]); vote(f'hs{i}', 1 if x > 0 else -1, B['h'] + 14 + i * 4, i)
for i, x in enumerate((-2.0, 1.9)): gent(f'hf{i}', x, -1.3, 0, i + 11, hat='wide'); vote(f'hf{i}', 1, B['h'] + 18 + i * 5, i)
shot('H', B['h'], B['k'] - 1, (1.0, -6.6, 2.75), (0, 3, 2.5), (.4, -5.2, 2.65), (0, 3.4, 2.65), 24)
setclose(H_, b0)
# =============== snow: Edgerton leaves for Congress ===============
def mountains(nm, y, n, w, h, seed, rock=ROCK):
    r_ = random.Random(seed)
    for i in range(n): peak(f'{nm}{i}', -w / 2 + w * i / (n - 1) + r_.uniform(-2, 2), y + r_.uniform(-5, 5), -.5, h * r_.uniform(.75, 1.05), h * r_.uniform(.9, 1.4), seg=7, a=i, rock=rock)
def fir(nm, x, y, s, snow=True):
    prim('cyl', nm + 't', (x, y, .3 * s), (.12 * s, .12 * s, .35 * s), WOODD, seg=7)
    for j in range(3): prim('cone', f'{nm}c{j}', (x, y, (1.2 + j * .85) * s), ((1.05 - j * .25) * s, (1.05 - j * .25) * s, .75 * s), PINE, seg=9); 
    if snow:
        for j in range(3): prim('cone', f'{nm}w{j}', (x, y, (1.55 + j * .85) * s), ((.6 - j * .14) * s, (.6 - j * .14) * s, .43 * s), SNOW, seg=9)
S_, b0 = begin('SNOW', (1200, 0, 0))
prim('plane', 'sfl', (0, 20, 0), (90, 90, 1), SNOW, coll=GROUND); mountains('smt', 42, 9, 90, 13, 2); mountains('smf', 60, 8, 120, 20, 3, ROCKB)
for i, (x, y, s) in enumerate(((-5, 7, 1.3), (-3.4, 10, 1.1), (4.8, 6.5, 1.4), (6.3, 10, 1.2), (3.2, 13, 1.0), (-8, 12, 1.4), (-1.2, 17, 1.0), (8.6, 13, 1.3), (-11, 15, 1.2))): fir(f'fr{i}', x, y, s)
boxes_obj('cab', [(-2.1, 15, 1.1, 4, 3, 2.2, 0)] + [(-2.1, 13.45, .2 + i * .36, 4.2, .12, .1, 1) for i in range(6)] + [(-2.9, 13.4, .8, .8, .1, 1.6, 1), (-1.2, 13.4, 1.2, .7, .1, .6, 2)], [WOOD, WOODD, BULBM]); mesh('cabr', [(-4.5, 13, 2.1), (.3, 13, 2.1), (.3, 17, 2.1), (-4.5, 17, 2.1), (-4.5, 15, 3.6), (.3, 15, 3.6)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], [SNOW, WOOD], [0, 0, 1, 1])
edgerton('ed', 0, 0, 0, walk=(-1.5, 2.8, .7, -1.0, B['e'], B['c'] + 3)); rolled('ed')
for i in range(9): prim('sph', f'ft{i}', (-1.6 - i * .13 + (.13 if i % 2 else -.13), 3.2 + i * .75, .02), (.09, .16, .012), toon('foot', hx('c5ccd2')), coll=GROUND, seg=8)
for i in range(70):
    r_ = random.Random(i); x, y, z = r_.uniform(-6, 6), r_.uniform(-4, 12), r_.uniform(0, 8); o = prim('sph', f'fl{i}', (x, y, z), (.045,) * 3, glow('flk', (1, 1, 1)), coll=NOINK, seg=6); drv(o, 'location', 2, f'({z:.2f}-0.11*frame)%8'); drv(o, 'location', 0, f'{x:.2f}+0.3*sin(frame*0.1+{i})')
shot('E', B['e'], B['c'] - 1, (1.1, -4.2, 1.6), (-.4, 3, 1.95), (1.0, -3.9, 1.6), (.1, 3, 1.85), 25)
setclose(S_, b0)
# =============== the Capitol, Washington ===============
C_, b0 = begin('CAP', (1500, 0, 0)); MARB = toon('marb', hx('f1ece0')); MARD = toon('mard', hx('cfc8b8'))
prim('plane', 'cfl', (0, 10, 0), (80, 80, 1), toon('lawn', hx('a9b58a')), coll=GROUND); boxes_obj('cpath', [(0, -4, .02, 5, 26, .04, 0)], [toon('cpth', hx('dccfb4'))])
boxes_obj('cb', [(0, 26, 4.5, 14, 9, 9, 0), (-13, 27, 3.8, 13, 8, 7.6, 0), (13, 27, 3.8, 13, 8, 7.6, 0), (0, 21, 9.2, 15, 1.6, .7, 1), (0, 26, 9.6, 15, 10, .5, 1), (-13, 27, 7.8, 13.6, 8.6, .5, 1), (13, 27, 7.8, 13.6, 8.6, .5, 1)] + [(0, 19 - i * .55, 1.7 - i * .21, 10, .6, .22, 1) for i in range(8)] + [(s * (8.4 + j * 2.1), 22.9, 2.4 + 3.0 * k, .9, .1, 1.7, 2) for s in (-1, 1) for j in range(5) for k in range(2)], [MARB, MARD, toon('cwin', hx('7f8fa3'))])
mesh('cped', [(-7.4, 20.2, 9.5), (7.4, 20.2, 9.5), (0, 20.2, 12)], [(0, 1, 2)], [MARB])
for i in range(8): prim('cyl', f'cc{i}', (-6.3 + i * 1.8, 20.6, 5.4), (.42, .42, 3.6), WHITE, seg=12)
prim('cyl', 'cd0', (0, 27, 11.5), (5.2, 5.2, 1.8), MARB, seg=24); prim('cyl', 'cd1', (0, 27, 15), (3.9, 3.9, 2.4), MARD, seg=24)
for i in range(20): a = i * math.pi / 10; prim('cyl', f'cdc{i}', (4.5 * math.cos(a), 27 + 4.5 * math.sin(a), 15), (.24, .24, 2.0), WHITE, seg=8)
prim('cyl', 'cd2', (0, 27, 17.4), (4.9, 4.9, .35), MARB, seg=24); prim('sph', 'cd3', (0, 27, 17.8), (4.3, 4.3, 5.4), MARB, seg=24); prim('cyl', 'cd4', (0, 27, 23.7), (.95, .95, 1.2), WHITE, seg=12); prim('cone', 'cd5', (0, 27, 25.5), (.8, .8, .8), MARD, seg=12); prim('cyl', 'cd6', (0, 27, 26.8), (.2, .2, .8), toon('bronze', hx('6f7a68')), seg=8)
for i, (x, y, s) in enumerate(((-9, 8, 1.3), (9, 8, 1.3), (-13, 13, 1.5), (13, 13, 1.5))): tree_round(f'ct{i}', x, y, s)
edgerton('ec', 0, 0, 0, walk=(-1.0, -2.6, -.35, 1.7, B['c'], B['n'] + 2)); rolled('ec')
for i, (x, y, r_) in enumerate(((2.6, 3, 1.0), (3.3, 3.2, -1.2), (-3.2, 5, .4), (2.2, 9, 2.6), (-2.2, 10, 3.0))): gent(f'cg{i}', x, y, r_, i + 20, hat='top')
shot('C', B['c'], B['n'] - 1, (.9, -8.2, 1.7), (.1, 10, 6.2), (.7, -6.9, 1.7), (.1, 10, 6.4), 21)
setclose(C_, b0)
# =============== Congress votes ===============
V_, b0 = begin('CONG', (1800, 0, 0)); CARP = toon('carp', hx('a8483f')); WALL = toon('vwall', hx('e6d9bb'))
prim('plane', 'vfl', (0, 4, 0), (12, 16, 1), CARP, coll=GROUND)
boxes_obj('vw', [(0, 9, 5, 18, .3, 10, 0), (-7.5, 2, 5, .3, 16, 10, 0), (7.5, 2, 5, .3, 16, 10, 0), (0, 8.8, 5.6, 15, .4, .35, 1), (0, 8.8, .5, 15, .3, 1, 1), (0, 2, 7.6, 15, 16, .2, 0), (0, 8.7, 7.3, 15, .5, .4, 1)], [WALL, WOOD])
for s_ in (-1, 1):
    for x in (2.7, 6.2): prim('cyl', f'vc{s_}{x}', (s_ * x, 8.5, 2.9), (.32, .32, 2.8), WHITE, seg=14)
wallmap('vm', 0, 8.55, 3.45, .062, (('ID', AMB), ('MT', MTB)))
flag('vf1', -4.4, 8.5, 3.6, 2.2); flag('vf2', 4.4, 8.5, 3.6, 2.2)
boxes_obj('vd', [(0, 6.7, .75, 4.2, 1.1, 1.5, 0), (0, 6.6, 1.55, 4.5, 1.4, .12, 1)], [WOOD, WOODD]); sp_ = gent('vs', 0, 7.5, math.pi, 3); sp_.location.z = .55
n_ = 0
for r_, (y, k, st) in enumerate(((3.6, 5, 1.55), (1.4, 5, 1.7), (-.9, 4, 1.9))):
    for j in range(k):
        x = (j - (k - 1) / 2) * st; boxes_obj(f'vdk{r_}{j}', [(x, y + .65, .8, 1.15, .6, .08, 0), (x, y + .75, .4, 1.0, .4, .75, 1), (x + .1, y + .6, .86, .35, .25, .02, 2)], [WOOD, WOODD, CREAM]); gent(f'vg{r_}{j}', x, y, .06 * (j - 2), n_ + 30, cloth=COAT[(r_ * 2 + j) % 5]); vote(f'vg{r_}{j}', 1, B['v'] + 9 + (j * 5 + r_ * 7) % 16, n_); n_ += 1
shot('V', B['v'], B['q'] - 1, (.9, -6.8, 3.5), (0, 5, 2.4), (.4, -5.4, 3.3), (0, 5.4, 2.55), 24)
setclose(V_, b0)
# =============== Governor of Montana ===============
Q_, b0 = begin('GOV', (2100, 0, 0)); GRASS = toon('grass', hx('9fb07a'))
prim('plane', 'gfl', (0, 20, 0), (90, 90, 1), GRASS, coll=GROUND); mountains('gmt', 40, 9, 90, 13, 7); mountains('gmf', 58, 8, 120, 19, 8, ROCKB)
boxes_obj('gst', [(0, 4, .55, 6, 3, 1.1, 0), (0, 4, 1.12, 6.3, 3.3, .1, 1), (-2.9, 5.2, 3.2, .16, .16, 4.2, 1), (2.9, 5.2, 3.2, .16, .16, 4.2, 1)], [WOOD, WOODD])
prim('box', 'gban', (0, 5.1, 4.7), (3.0, .06, .55), NAVY); t = text('gbt', 'MONTANA', (0, 5.02, 4.7), .72, WHITE); t['same_idx'] = 'gban'
for i in range(6): prim('cyl', f'gbn{i}', (-2.5 + i, 2.38, .98), (.5, .03, .5), (RED, WHITE, NAVY)[i % 3], rot=(0, 0, 0), seg=16) if False else mesh(f'gbn{i}', [(-2.5 + i + .5 * math.cos(math.pi + math.pi * k / 10), 2.4, 1.05 + .55 * math.sin(math.pi + math.pi * k / 10)) for k in range(11)], [tuple(range(11))], [(RED, WHITE, NAVY)[i % 3]])
flag('gf', 2.0, 5.0, 2.95, 1.5); e_ = edgerton('eg', -.2, 3.4, math.pi); e_.location.z = 1.17
for s_ in (-1, 1):
    o = bpy.data.objects[f'eg_sh{s_}']; o.animation_data_clear(); drv(o, 'rotation_euler', 0, f'2.5+0.25*sin(frame*0.45+{s_})'); o.rotation_euler = (2.5, s_ * -.35, 0)
for i in range(13):
    x = (-3.3, -2.0, -.8, .7, 1.9, 3.2)[i % 6] + (.5 if i // 6 == 1 else 0); y = .9 - (i // 6) * 1.25
    w_ = i % 4 == 2; q = still(f'gc{i}', x, y, .05 * (i % 3 - 1), seed=70 + i, cloth=(hx('c9826a') if w_ else COAT[i % 5]), hair='bun' if w_ else 'short', bag='', top='shirt', kid=(i % 6 == 5)); 
    if not w_ and i % 6 != 5: (widehat if i % 2 else tophat)(f'gc{i}')
    if i % 3 != 1: vote(f'gc{i}', (1, -1)[i % 2], B['q'] + 4 + i % 5, i)
for i, (x, y, s) in enumerate(((-7, 12, 1.5), (-5, 15, 1.2), (6.5, 12, 1.6), (8.5, 15, 1.3))): fir(f'gfr{i}', x, y, s, False)
shot('Q', B['q'], B['o'] - 1, (.8, -5.6, 2.2), (0, 4, 2.9), (.4, -4.4, 2.2), (0, 4, 2.9), 24)
setclose(Q_, b0)
# =============== Idaho finds out too late (the same hall, evening) ===============
O_, b0 = begin('LATE', (2400, 0, 0))
prim('plane', 'ofl', (0, 0, 0), (9, 12, 1), PLANK, coll=GROUND)
boxes_obj('ow', [(0, 4.5, 3, 16, .3, 6, 0), (-5, 0, 3, .3, 14, 6, 0), (5, 0, 3, .3, 14, 6, 0)] + [(0, 4.3, .3 + i * .5, 12, .06, .05, 1) for i in range(12)] + [(-4.8, 0, .3 + i * .5, .06, 14, .05, 1) for i in range(12)] + [(4.8, 0, .3 + i * .5, .06, 14, .05, 1) for i in range(12)] + [(0, 0, 6.15, 12, 14, .1, 0), (0, 2, 5.9, 12, .35, .35, 1)], [WOOD, WOODD]); wallmap('om', 0, 4.15, 3.5, .062, (('ID', AMB), ('MT', MTB)))
boxes_obj('otb', [(0, .5, .86, 3.0, 1.3, .1, 0), (0, .5, .45, 2.6, .9, .75, 1)], [WOOD, WOODD])
prim('box', 'onp', (0, .3, 1.08), (.5, .015, .26), CREAM, rot=(-.7, 0, 0)); 
for i in range(5): prim('box', f'onl{i}', (0, .27 - .02 + (.13 - i * .065) * .64, 1.09 + (.13 - i * .065) * .77 + .0), (.4, .008, .010 if i else .028), DARK, coll=NOINK, rot=(-.7, 0, 0))
for i, x in enumerate((-1.0, .0, 1.05)):
    gent(f'og{i}', x, 1.65, math.pi, i + 60, hat=('top', '', 'wide')[i]); h = bpy.data.objects[f'og{i}_hd']; h.animation_data_clear(); h.rotation_euler = (.25, 0, 0); 
    for s_ in (-1, 1): reach(f'og{i}', s_, 1.05 if i == 1 else 2.35, .5 if i == 1 else 1.9); 
    if i != 1: drv(bpy.data.objects[f'og{i}'], 'rotation_euler', 1, f'0.07*sin(frame*0.8+{i})')
shot('O', B['o'], B['d'] - 1, (.7, -3.6, 2.0), (0, 2.4, 2.15), (.3, -2.7, 1.95), (0, 2.4, 2.1), 24)
setclose(O_, b0)
# =============== the legend, and the real survey ===============
def tripod(nm, x, y):
    for i in range(3): a = i * 2.09 + .5; rod(f'{nm}l{i}', (x + .45 * math.cos(a), y + .45 * math.sin(a), 0), (x, y, 1.25), .03, WOOD, seg=6)
    prim('cyl', nm + 'h', (x, y, 1.3), (.13, .13, .06), GOLD, seg=12); prim('cyl', nm + 's', (x, y, 1.45), (.06, .06, .26), GOLD, rot=(math.pi / 2, 0, .2), seg=10)
D_, b0 = begin('DRK', (2700, 0, 0))
prim('plane', 'dfl', (0, 20, 0), (90, 90, 1), GRASS, coll=GROUND); mountains('dmt', 34, 9, 80, 12, 11); mountains('dmf', 52, 8, 120, 19, 12, ROCKB)
tripod('dt', -.2, 1.0)
for i, (x, y, r_) in enumerate(((-1.35, 1.2, 2.6), (1.0, 1.3, 3.5), (2.1, 2.6, 3.0))):
    gent(f'dg{i}', x, y, r_, i + 80, hat='wide'); drv(bpy.data.objects[f'dg{i}'], 'rotation_euler', 1, f'0.2*sin(frame*0.33+{i * 1.7})'); reach(f'dg{i}', 1, 1.9, 1.3); el = bpy.data.objects[f'dg{i}_el1']
    prim('cyl', f'dbo{i}', (0, .06, -.36), (.05, .05, .13), toon('bot', hx('5a7f4a')), rot=(1.2, 0, 0), parent=el, seg=10); prim('cyl', f'dbn{i}', (0, -.1, -.3), (.02, .02, .07), toon('bot', hx('5a7f4a')), rot=(1.2, 0, 0), parent=el, seg=8)
ribbon('drl', [(-3 + i * .5 + .5 * math.sin(i * 1.3), -.6 + .55 * math.sin(i * .9)) for i in range(14)], .05, .05, REDT)
for i, (x, y, s) in enumerate(((-6, 9, 1.5), (-4.2, 12, 1.2), (5.5, 9, 1.6), (7.4, 12, 1.3))): fir(f'dfr{i}', x, y, s, False)
shot('D', B['d'], B['z'] - 1, (.6, -4.9, 1.7), (.2, 3, 2.1), (.3, -4.2, 1.65), (.2, 3, 2.1), 25)
setclose(D_, b0)
Z_, b0 = begin('SUR', (3000, 0, 0))
prim('plane', 'zfl', (0, 20, 0), (90, 90, 1), GRASS, coll=GROUND); mountains('zmt', 30, 8, 70, 12, 21); mountains('zmf', 48, 8, 110, 20, 22, ROCKB)
tripod('zt', -1.2, 0); z0_ = gent('zg', -1.25, -.75, -.1, 91, hat='wide'); reach('zg', 1, 1.1, .8)
for i in range(6): y = 2.5 + i * 3; prim('box', f'zp{i}', (.55 + i * .12, y, .55), (.13, .13, .55), WHITE); prim('box', f'zpc{i}', (.55 + i * .12, y, 1.13), (.16, .16, .06), RED)
q = gent('zr', 1.5, 2.6, math.pi, 92, hat='wide'); prim('box', 'zrod', (1.12, 2.45, 1.3), (.05, .03, 1.3), WHITE); boxes_obj('zrt', [(1.12, 2.41, .2 + i * .4, .1, .02, .2, 0) for i in range(6)], [RED]); reach('zr', -1, 1.0, .5)
for i, (x, y, s) in enumerate(((-5.5, 8, 1.5), (-4, 11, 1.2), (5.4, 8, 1.6), (6.6, 12, 1.3))): fir(f'zfr{i}', x, y, s, False)
shot('Z', B['z'], B['f'] - 1, (.9, -5.2, 2.0), (0, 4, 1.9), (.5, -4.5, 1.95), (0, 4, 1.95), 24)
setclose(Z_, b0)

for o_ in [o for o in bpy.data.objects if o.name.endswith('_shd')]: bpy.data.objects.remove(o_)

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
sc.frame_end = 662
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

sc.frame_end = 662
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')


# =============== label anchors -> screen positions (local only) ===============
if len(sys.argv) > sys.argv.index('--') + 2:
    from bpy_extras.object_utils import world_to_camera_view as wcv
    AN = dict(tape=((TP0 := (G['TAPE'][0][0] + G['TAPE'][1][0]) / 2), TY, 3.4), tape2=(0, -19.4, 3), idg=(15, 0, 3), txg=(20, -52, 3), mt=(24, 8, 4), wy=(33, -14, 4), ask=(-3, -5, 2), rock=(1.5, 13, 2), mis=(mx, my, 5.4), mon=(23, 7, 1.5), ida=(-2, -9, 1.5), bit=(-4.2, 7.5, 3), val=(0, 0, 0), ed=(1200 + .1, .8, 2.4), flag=(2100, 5, 5.4))
    sc.render.resolution_percentage = 100; res = {}
    MK = sorted(sc.timeline_markers, key=lambda m: m.frame)
    for f in range(END):
        sc.frame_set(f); c = [m.camera for m in MK if m.frame <= f][-1]
        res[f] = {k: [round(v.x * 1080), round((1 - v.y) * 1920)] for k, p in AN.items() for v in [wcv(sc, c, Vector(p))] if v.z > 0}
    json.dump(dict(B=B, pos=res), open(HERE + '/anchors.json', 'w')); print('ANCHORS')
