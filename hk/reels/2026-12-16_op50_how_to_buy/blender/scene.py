# Ocean Park HK$50 how-to-buy, sketch-motion ink look (Temple Street / Nan Lian v6 method) - by day. HK Unlocked, Blender 4.2
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(1612)
FPS = 15
ZH_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = 23 * FPS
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

# ---------------- world: clear winter day, pale haze at the horizon to soft blue overhead ----------------
w = bpy.data.worlds.new('day'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.02; mr.inputs['From Max'].default_value = 0.7
cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp
e.elements[0].position = 0.0; e.elements[0].color = (0.86, 0.90, 0.92, 1)
e.elements[1].position = 1.0; e.elements[1].color = (0.42, 0.63, 0.84, 1)
m = e.elements.new(0.28); m.color = (0.66, 0.79, 0.90, 1)
bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], bg.inputs['Color'])
nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

# ---------------- materials ----------------
LIGHT = Vector((0.45, -0.55, 0.70)).normalized()
BULB = (1.0, 0.851, 0.627)          # #FFD9A0 warm bare bulb
_mats = {}
POOL_IMG = bpy.data.images.new('pools', 600, 1100, alpha=False, float_buffer=True)   # baked at the end, looked up by every toon + ground material
def pool_lookup(n, g):
    mp = n.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Location'].default_value = (44.0 / 88.0, 24.0 / 154.0, 0)
    mp.inputs['Scale'].default_value = (1 / 88.0, 1 / 154.0, 1)
    im = n.nodes.new('ShaderNodeTexImage'); im.image = POOL_IMG; im.interpolation = 'Linear'; im.extension = 'EXTEND'
    n.links.new(g.outputs['Position'], mp.inputs['Vector']); n.links.new(mp.outputs['Vector'], im.inputs['Vector'])
    return im.outputs['Color']

def night_tint(n, lit):
    """day: soft even daylight, a touch cooler and lighter with height (aerial haze on tall facades)"""
    g = n.nodes.new('ShaderNodeNewGeometry'); sp = n.nodes.new('ShaderNodeSeparateXYZ')
    n.links.new(g.outputs['Position'], sp.inputs[0])
    mr = n.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 40.0
    rp = n.nodes.new('ShaderNodeValToRGB'); r = rp.color_ramp
    r.elements[0].position = 0.0; r.elements[0].color = (1.0, 0.985, 0.955, 1)
    r.elements[1].position = 1.0; r.elements[1].color = (0.97, 0.99, 1.03, 1)
    n.links.new(sp.outputs['Z'], mr.inputs['Value']); n.links.new(mr.outputs['Result'], rp.inputs['Fac'])
    return rp.outputs['Color']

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
GX0, GX1, GY0, GY1, GRES = -60.0, 60.0, -90.0, 130.0, 0.2
GW, GH = int((GX1 - GX0) / GRES), int((GY1 - GY0) / GRES)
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
    pw.inputs['A'].default_value = (1.0, 0.985, 0.955, 1); pw.inputs['B'].default_value = (1.55, 1.12, 0.66, 1)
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

# ---------------- sets: Ocean Park main entrance plaza as a table-top miniature ----------------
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

PAVE = ground_mat('pave', hx('bdb4a5'), slab=(1.0, 1.0)); GRASS = ground_mat('grass', hx('a3bd7c'), slab=(7.0, 7.0), mortar=0.97)
prim('plane', 'plaza', (0, 0, 0), (90, 90, 1), PAVE, coll=GROUND)
# lawns either side of the plaza
for sx in (-1, 1):
    prim('box', f'lawn{sx}', (sx * 30, -6, 0.03), (8, 18, 0.03), GRASS, coll=GROUND)

# --- main entrance building: white base, glass band, big blue wave canopy, name letters on top ---
WHITE = toon('white', hx('f1efe9')); GLASS = toon('glass', hx('5e7f96')); BLUE = toon('opblue', hx('1f7fc2'))
NAVY = toon('navy', hx('17406b')); GOLD = toon('gold', hx('e2b13c')); RED = toon('red', hx('d8403a'))
TEAL = toon('teal', hx('2aa8a0')); GREY = toon('grey', hx('8e949b')); DARK = toon('dark', hx('26262c'))
boxes_obj('ent_base', [(0, 14, 2.2, 40, 6, 4.4, 0), (0, 10.95, 1.5, 34, 0.1, 2.4, 1)], [WHITE, GLASS])
me = bpy.data.meshes.new('canopy'); bm = bmesh.new()
NXc, NYc = 48, 6
vs = [[bm.verts.new((-22 + 44 * i / NXc, 8.5 + 9 * j / NYc, 5.2 + 1.3 * math.sin(i / NXc * 2 * math.pi * 1.5) + 0.25 * j)) for j in range(NYc + 1)] for i in range(NXc + 1)]
for i in range(NXc):
    for j in range(NYc): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
bm.to_mesh(me); bm.free(); can = bpy.data.objects.new('canopy', me); INK.objects.link(can); me.materials.append(BLUE)
sol = can.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.35
for p_ in me.polygons: p_.use_smooth = True
for k in range(9):      # canopy columns
    x = -20 + 5 * k; prim('cyl', f'col{k}', (x, 9.0, 2.8), (0.22, 0.22, 2.8), WHITE, seg=10)
# name board above the canopy (text only, no logo)
boxes_obj('signboard', [(0, 12.6, 9.7, 19, 0.5, 4.2, 0)], [WHITE])
ext_text('sign_zh', '海洋公園', (0, 12.3, 10.5), 3.4, NAVY, extrude=0.08)
ext_text('sign_en', 'OCEAN PARK HONG KONG', (0, 12.3, 8.45), 1.35, BLUE, extrude=0.06)
# 50th birthday banner on the canopy edge
boxes_obj('banner', [(-13, 8.3, 4.5, 6.4, 0.12, 1.3, 0)], [GOLD])
ext_text('banner_t', '50周年 · 50 YEARS', (-13, 8.2, 4.5), 0.55, NAVY, extrude=0.02)

# --- turnstile gates under the canopy ---
GATES = []
for k in range(8):
    x = -6.0 + 1.6 * k
    boxes_obj(f'gate{k}', [(x, 8.6, 0.55, 0.32, 1.1, 1.1, 0), (x, 8.6, 1.13, 0.36, 1.16, 0.06, 1)], [GREY, DARK])
    gl = prim('box', f'gate_led{k}', (x, 8.05, 1.0), (0.1, 0.02, 0.06), toon('led', hx('3fd27a')), seg=4)
    if k < 7: prim('cyl', f'arm{k}', (x + 0.8, 8.6, 0.85), (0.03, 0.03, 0.55), toon('steel', hx('c9cdd2')), rot=(0, math.pi / 2, 0), seg=6)
    GATES.append(x)

# --- main entrance ticket office (left) + "not sold here" stand sign ---
boxes_obj('tix', [(-16, 7.5, 1.7, 7, 3, 3.4, 0), (-16, 5.98, 1.45, 5.8, 0.06, 1.3, 1), (-16, 7.5, 3.55, 7.6, 3.6, 0.3, 2)], [WHITE, GLASS, TEAL])
for k in range(3): prim('box', f'tixbar{k}', (-18.0 + 2 * k, 5.94, 1.45), (0.06, 0.03, 0.66), WHITE)
boxes_obj('tix_sign', [(-16, 5.68, 4.4, 5.6, 0.12, 1.1, 0)], [NAVY])
ext_text('tix_zh', '正門售票處', (-17.5, 5.6, 4.45), 0.6, WHITE, extrude=0.0)
ext_text('tix_en', 'TICKETS', (-14.2, 5.6, 4.45), 0.55, WHITE, extrude=0.0)
NS = (-13.6, 3.6)
prim('cyl', 'ns_post', (NS[0], NS[1] + 0.05, 0.75), (0.05, 0.05, 0.75), GREY, seg=8)
boxes_obj('ns_board', [(NS[0], NS[1], 1.95, 3.6, 0.06, 2.3, 0)], [toon('board', hx('fbf3df'))])
ring = prim('cyl', 'ns_ring', (NS[0], NS[1] - 0.05, 2.3), (0.55, 0.55, 0.01), RED, rot=(math.pi / 2, 0, 0), seg=28)
prim('cyl', 'ns_in', (NS[0], NS[1] - 0.065, 2.3), (0.45, 0.45, 0.01), WHITE, rot=(math.pi / 2, 0, 0), seg=28)
ext_text('ns_50', '$50', (NS[0], NS[1] - 0.08, 2.3), 0.4, NAVY)
prim('box', 'ns_slash', (NS[0], NS[1] - 0.09, 2.3), (0.52, 0.01, 0.05), RED, rot=(0, math.radians(-45), 0))
ext_text('ns_zh', '$50門票 不在此發售', (NS[0], NS[1] - 0.05, 1.32), 0.42, RED)
ext_text('ns_en', 'HK$50 tickets: not sold here', (NS[0], NS[1] - 0.05, 0.98), 0.27, NAVY)

# --- gold "50" sculpture + planters ---
fifty = ext_text('fifty', '50', (-8.5, -4, 2.3), 4.2, GOLD, extrude=0.45)
boxes_obj('fifty_base', [(-8.5, -4, 0.2, 5.6, 2.0, 0.4, 0)], [WHITE])
TREE = toon('tree', hx('4f8f52')); TRUNK = toon('trunk', hx('7a5a40'))
for k, (x, y) in enumerate([(-24, 2), (-24, -10), (24, 2), (24, -10), (-20, -18), (20, -18), (-30, 6), (30, 6), (14, 4), (-16, -20)]):
    prim('cyl', f'tr{k}', (x, y, 1.0), (0.18, 0.18, 1.0), TRUNK, seg=8)
    prim('sph', f'tc{k}', (x, y, 2.9), (1.5, 1.5, 1.35), TREE, seg=12)
    boxes_obj(f'pl{k}', [(x, y, 0.3, 2.4, 2.4, 0.6, 0)], [WHITE])

# --- hand-held phone (sketched, generic app UI, names as text only); built big, then scaled into the S3 camera's hand ---
PH = (8.0, -4.0)
ph = boxes_obj('phone_body', [(PH[0], PH[1], 3.75, 3.5, 0.42, 6.9, 0)], [DARK])
bv = ph.modifiers.new('bev', 'BEVEL'); bv.width = 0.25; bv.segments = 4
SY = PH[1] - 0.215; SY1 = SY - 0.012; SY2 = SY - 0.024
prim('box', 'screen', (PH[0], SY + 0.005, 3.75), (1.55, 0.004, 3.15), screen('scr', hx('f6f7f9'), 1.0))
UIW = screen('ui_w', hx('ffffff'), 1.0); UIT = screen('ui_teal', hx('16a39b'), 1.0); UID = screen('ui_d', hx('22262e'), 0.9)
UIG = screen('ui_g', hx('4a525c'), 1.0); UIO = screen('ui_o', hx('ff6a2a'), 1.0); UIR = screen('ui_r', hx('e0433a'), 1.0)
UIY = screen('ui_y', hx('f2c14a'), 1.0); UIL = screen('ui_l', hx('e8edf2'), 1.0)
def ui_box(name, x, z, w, h, mat, y=SY1): return prim('box', name, (PH[0] + x, y, z), (w / 2, 0.004, h / 2), mat)
def ui_txt(name, body, x, z, size, mat, align='CENTER', y=SY2, on='screen'):
    ob = text(name, body, (PH[0] + x, y, z), size * 1.25, mat); ob.data.align_x = align; ob['same_idx'] = on; return ob
# status / top bar shared by all states
TOP = [ui_box('ui_top', 0, 6.7, 3.1, 0.55, UIT), ui_txt('ui_time', '15:58', -1.2, 6.72, 0.17, UIW, 'LEFT')]
# state A: search (typing) + result card
A, F_A0, F_A1 = [], 99, 140
A += [ui_txt('ui_hd', 'Search  搜尋', 0, 6.7, 0.24, UIW)]
A += [ui_box('ui_sb', 0, 6.0, 2.8, 0.5, UIL)]
q = 'Ocean Park 50th'; steps = [3, 6, 9, 12, 15]
for k, n_ in enumerate(steps):
    ob = ui_txt(f'ui_q{k}', q[:n_] + ('|' if n_ < len(q) else ''), -1.25, 6.0, 0.22, UID, 'LEFT', on='ui_sb')
    vis([ob], F_A0 + 3 * k, F_A0 + 3 * (k + 1) if k < len(steps) - 1 else F_A1)
res = [ui_box('ui_card', 0, 4.35, 2.8, 2.3, UIL), ui_box('ui_img', -0.75, 4.75, 1.1, 1.1, UIY),
       ui_txt('ui_img50', '50', -0.75, 4.72, 0.5, UIW),
       ui_txt('ui_t1', 'Ocean Park', -0.1, 5.05, 0.2, UID, 'LEFT'), ui_txt('ui_t2', '50th Anniversary', -0.1, 4.78, 0.17, UID, 'LEFT'),
       ui_txt('ui_t3', '海洋公園50周年', -0.1, 4.52, 0.17, UID, 'LEFT'), ui_txt('ui_t4', 'Special Ticket', -0.1, 4.28, 0.15, UIG, 'LEFT'),
       ui_txt('ui_price', 'HK$50', -1.2, 3.65, 0.36, UIR, 'LEFT'), ui_box('ui_book', 0.8, 3.65, 1.0, 0.42, UIO),
       ui_txt('ui_book_t', 'Book', 0.8, 3.64, 0.2, UIW)]
vis(res, 118, F_A1)
for k in range(3):
    ob = ui_box(f'ui_sk{k}', 0, 2.4 - 0.75 * k, 2.8, 0.55, UIL); A.append(ob)
tap = prim('cyl', 'ui_tap', (PH[0] + 0.8, SY - 0.03, 3.65), (0.28, 0.28, 0.004), screen('ui_tap', hx('ffb48a'), 1.0), rot=(math.pi / 2, 0, 0), seg=24)
vis([tap], 133, F_A1)
vis(A, F_A0, F_A1)
# state B: calendar, 10 Jan circled
B, F_B0, F_B1 = [], 140, 164
B += [ui_txt('ui_hdB', 'Select date  揀日子', 0, 6.7, 0.22, UIW), ui_txt('ui_mon', 'January 2027', 0, 6.05, 0.3, UID)]
for c_, d_ in enumerate('SMTWTFS'): B.append(ui_txt(f'ui_dw{c_}', d_, -1.2 + 0.4 * c_, 5.55, 0.17, UIG))
for d in range(1, 32):
    idx = d + 4; r_, c_ = idx // 7, idx % 7       # 1 Jan 2027 = Friday
    x, z = -1.2 + 0.4 * c_, 5.05 - 0.5 * r_
    if d == 10:
        B.append(prim('cyl', 'ui_c10', (PH[0] + x, SY1, z + 0.08), (0.24, 0.24, 0.004), UIR, rot=(math.pi / 2, 0, 0), seg=24))
        B.append(ui_txt('ui_d10', '10', x, z + 0.02, 0.24, UIW))
    else: B.append(ui_txt(f'ui_d{d}', str(d), x, z, 0.23, UID))
B += [ui_box('ui_selB', 0, 2.05, 2.8, 0.55, UIO), ui_txt('ui_selBt', 'Sun 10 Jan · 1月10日', 0, 2.04, 0.2, UIW)]
vis(B, F_B0, F_B1)
for nm_, on_ in (('ui_hd', 'ui_top'), ('ui_time', 'ui_top'), ('ui_img50', 'ui_img'), ('ui_book_t', 'ui_book'), ('ui_hdB', 'ui_top'),
                 ('ui_selBt', 'ui_selB'), ('ui_d10', 'ui_c10')):
    bpy.data.objects[nm_]['same_idx'] = on_
vis(TOP + [bpy.data.objects['screen'], ph], 99, 164)
# the hand holding it (big-scale coords, skin wash) + sleeve
SKIN_H = toon('hand', hx('e2b28e')); SLEEVE = toon('sleeve', hx('d65a4a'))
hand = [boxes_obj('ph_palm', [(PH[0] + 0.2, PH[1] + 0.45, 1.3, 3.9, 0.7, 2.8, 0)], [SKIN_H]),
        boxes_obj('ph_thumb', [(PH[0] - 1.95, PH[1] - 0.15, 2.3, 0.75, 0.6, 2.3, 0)], [SKIN_H]),
        boxes_obj('ph_fing', [(PH[0] + 1.95, PH[1] - 0.05, 2.0 + 0.75 * k, 0.6, 0.55, 0.62, 0) for k in range(4)], [SKIN_H]),
        boxes_obj('ph_sleeve', [(PH[0] + 0.6, PH[1] + 0.9, -2.6, 2.6, 2.0, 3.6, 0)], [SLEEVE])]
vis(hand, 99, 164)
PHONE_OBS = [o_ for o_ in bpy.data.objects if (o_.name.startswith('ui_') or o_.name.startswith('ph_') or o_.name in ('screen', 'phone_body'))]
bpy.context.view_layer.update()
PHONE_E = empty('phone_rig', (PH[0], PH[1], 3.75))
for o_ in PHONE_OBS:
    if o_.parent is None:
        o_.parent = PHONE_E; o_.matrix_parent_inverse = __import__('mathutils').Matrix.Translation((-PH[0], -PH[1], -3.75))
# --- clock post: 3:59 -> 4:00 pm, "FRI 18 DEC" board ---
CK = (-4.0, -9.0)
prim('cyl', 'ck_pole', (CK[0], CK[1], 2.1), (0.12, 0.12, 2.1), NAVY, seg=10)
prim('cyl', 'ck_rim', (CK[0], CK[1], 4.9), (0.95, 0.95, 0.12), NAVY, rot=(math.pi / 2, 0, 0), seg=40)
prim('cyl', 'ck_face', (CK[0], CK[1] - 0.06, 4.9), (0.86, 0.86, 0.08), WHITE, rot=(math.pi / 2, 0, 0), seg=40)
for k in range(12):
    a = k * math.pi / 6
    prim('box', f'ck_tick{k}', (CK[0] + 0.72 * math.sin(a), CK[1] - 0.15, 4.9 + 0.72 * math.cos(a)), (0.03, 0.01, 0.09 if k % 3 == 0 else 0.05), DARK, rot=(0, a, 0))
hh = empty('ck_hh', (CK[0], CK[1] - 0.17, 4.9)); mh = empty('ck_mh', (CK[0], CK[1] - 0.19, 4.9))
prim('box', 'ck_hhand', (0, 0, 0.22), (0.045, 0.01, 0.24), DARK, parent=hh)
prim('box', 'ck_mhand', (0, 0, 0.32), (0.03, 0.01, 0.36), RED, parent=mh)
# minute hand: 3:59 until frame 268, ticks to 4:00 by 273 (sale opens), stays
drv(mh, 'rotation_euler', 1, '-2*pi/60*(1-min(1,max(0,(frame-268)/5)))')
hh.rotation_euler = (0, 2 * math.pi * (3 + 59 / 60) / 12, 0)
boxes_obj('ck_board', [(CK[0], CK[1] - 0.2, 3.4, 2.4, 0.1, 0.95, 0)], [RED])
ext_text('ck_b1', 'FRI 18 DEC 4PM', (CK[0], CK[1] - 0.27, 3.58), 0.3, toon('cw', hx('ffffff')))
ext_text('ck_b2', '12月18日(五) 下午4時', (CK[0], CK[1] - 0.27, 3.18), 0.24, toon('cw', hx('ffffff')))

# --- hills with the cable car line behind the park ---
HILL = toon('hill', hx('5f9a5a')); HILL2 = toon('hill2', hx('4e8a52'))
for k, (x, y, sx, sy, sz) in enumerate([(-40, 70, 45, 30, 26), (10, 85, 50, 32, 36), (60, 70, 40, 28, 24), (-10, 55, 30, 15, 12), (35, 55, 26, 14, 14)]):
    prim('sph', f'hill{k}', (x, y, -2), (sx, sy, sz), HILL if k % 2 else HILL2, seg=32)
prim('plane', 'sea', (0, 140, 0.0), (220, 60, 1), toon('sea', hx('5aa6c8')), coll=GROUND)
CA, CB = Vector((-36, 26, 9)), Vector((46, 78, 40))
for o_ in (0, 1):
    off = Vector((0, 0, 0)) if o_ == 0 else Vector((1.6, -1.0, 0))
    a, b = CA + off, CB + off; d = b - a
    cb = prim('cyl', f'cable{o_}', tuple((a + b) / 2), (0.05, 0.05, d.length / 2), DARK, seg=6)
    cb.rotation_mode = 'QUATERNION'; cb.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    for k in range(9):
        g = empty(f'gond{o_}_{k}')
        sp = 0.0016 * (1 if o_ == 0 else -1)
        t = f'(({k / 9:.3f}+{sp}*frame)%1)'
        for ax in range(3): drv(g, 'location', ax, f'{a[ax] + off[ax] * 0:.2f}+{d[ax]:.2f}*{t}')
        prim('box', f'gc{o_}_{k}', (0, 0, -1.3), (0.75, 0.6, 0.6), RED, parent=g)
        prim('box', f'gw{o_}_{k}', (0, 0, -1.15), (0.77, 0.62, 0.22), GLASS, parent=g)
        prim('cyl', f'gh{o_}_{k}', (0, 0, -0.4), (0.04, 0.04, 0.4), DARK, parent=g, seg=6)
for k in range(4):        # pylons
    t = (k + 0.5) / 4; p_ = CA + (CB - CA) * t
    prim('cyl', f'pyl{k}', (p_.x + 0.8, p_.y - 0.5, (p_.z - 2) / 2), (0.25, 0.25, max(1, (p_.z - 2) / 2) + 2), GREY, seg=8)

# --- lamp posts ---
for k, x in enumerate((-16, -9, 9, 16)):
    prim('cyl', f'lp{k}', (x, -14, 2.0), (0.07, 0.07, 2.0), NAVY, seg=8)
    prim('sph', f'lb{k}', (x, -14, 4.1), (0.25, 0.25, 0.25), WHITE, seg=10)

# ---------------- rides on the headland (generic shapes, no logos): Ferris wheel, seaside looping coaster ----------------
YEL = toon('yel', hx('f2c14a')); WHT2 = toon('white2', hx('f4f1ea')); PINK = toon('pink', hx('e8798a')); STEELW = toon('steelw', hx('dfe3e6'))
# Ferris wheel (right, on the slope)
FW = Vector((19.0, 34.0, 22.0))
prim('sph', 'fw_hill', (19.0, 35.0, -2.0), (16.0, 11.0, 10.5), HILL2, seg=32); FR = 10.0
prim('cyl', 'fw_leg0', (FW.x - 3.0, FW.y + 0.8, (FW.z + 8) / 2), (0.28, 0.28, (FW.z - 8) / 2 + 0.6), STEELW, rot=(0, math.radians(-11), 0), seg=8)
prim('cyl', 'fw_leg1', (FW.x + 3.0, FW.y + 0.8, (FW.z + 8) / 2), (0.28, 0.28, (FW.z - 8) / 2 + 0.6), STEELW, rot=(0, math.radians(11), 0), seg=8)
boxes_obj('fw_base', [(FW.x, FW.y + 0.8, 8.3, 9, 4, 1.2, 0)], [WHT2])
whl = empty('fw_wheel', tuple(FW))
drv(whl, 'rotation_euler', 1, 'frame*0.012')
NSEG = 24
for k in range(NSEG):
    a0 = 2 * math.pi * k / NSEG; a1 = 2 * math.pi * (k + 1) / NSEG
    p0 = Vector((FR * math.cos(a0), 0, FR * math.sin(a0))); p1 = Vector((FR * math.cos(a1), 0, FR * math.sin(a1)))
    m_ = (p0 + p1) / 2; d_ = p1 - p0
    r_ = prim('cyl', f'fw_rim{k}', tuple(m_), (0.16, 0.16, d_.length / 2 + 0.05), [WHITE, PINK][k % 2], parent=whl, seg=6)
    r_.rotation_mode = 'QUATERNION'; r_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d_.normalized())
for k in range(12):
    a0 = 2 * math.pi * k / 12
    sp_ = prim('cyl', f'fw_sp{k}', (FR / 2 * math.cos(a0), 0, FR / 2 * math.sin(a0)), (0.06, 0.06, FR / 2), STEELW, parent=whl, seg=5)
    sp_.rotation_euler = (0, math.pi / 2 - a0, 0)
    sp_.rotation_euler = (0, -a0 + math.pi / 2, 0)
    # cabins hang level: counter-rotate
    cab = empty(f'fw_cabE{k}', (FR * math.cos(a0), 0, FR * math.sin(a0)), parent=whl)
    drv(cab, 'rotation_euler', 1, '-frame*0.012')
    prim('box', f'fw_cab{k}', (0, 0, -0.9), (0.7, 0.7, 0.75), [RED, YEL, TEAL, BLUE][k % 4], parent=cab)
    prim('box', f'fw_cabw{k}', (0, 0, -0.75), (0.72, 0.72, 0.26), GLASS, parent=cab)
prim('cyl', 'fw_hub', (0, 0, 0), (0.9, 0.9, 0.5), WHITE, rot=(math.pi / 2, 0, 0), parent=whl, seg=14)

# Looping coaster by the sea (left): closed track with one vertical loop, a train following it
CO = Vector((-24.0, 33.0, 0.0))
L = 28.0
out_ = [(-L / 2 + L * i / 39, 1.4 if i < 20 else 4.2, 9.0) for i in range(40)]
loop = [(6 * math.sin(2 * math.pi * i / 36) * 0.9, 1.4 + 2.8 * i / 36, 9.0 + 6 * (1 - math.cos(2 * math.pi * i / 36))) for i in range(1, 36)]
pts = out_[:20] + loop + out_[20:]
turn1 = [(L / 2 + 2.1 * math.sin(math.pi * i / 10), 4.2 + 2.1 * (1 - math.cos(math.pi * i / 10)), 9 - 4 * i / 10) for i in range(1, 10)]
ret = [(L / 2 - L * i / 39, 8.4, 5.0 + 5.0 * math.sin(math.pi * i / 39) ** 2) for i in range(40)]
turn2 = [(-L / 2 - 3.5 * math.sin(math.pi * i / 10), 8.4 - 3.5 * (1 - math.cos(math.pi * i / 10)), 5 + 4 * i / 10) for i in range(1, 10)]
allp = pts + turn1 + ret + turn2
cu = bpy.data.curves.new('coaster', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.22; cu.bevel_resolution = 1
spl = cu.splines.new('POLY'); spl.points.add(len(allp) - 1); spl.use_cyclic_u = True
for i, p in enumerate(allp): spl.points[i].co = (p[0], p[1], p[2], 1)
trk = bpy.data.objects.new('coaster_track', cu); trk.location = tuple(CO); INK.objects.link(trk); cu.materials.append(YEL)
cu.path_duration = 1000
for i, p in enumerate(allp[::5]):        # support columns
    if p[2] > 1.0: prim('cyl', f'co_sup{i}', (CO.x + p[0], CO.y + p[1], (p[2] - 0.2) / 2), (0.14, 0.14, (p[2] - 0.2) / 2), toon('cosup', hx('3f7fb8')), seg=6)
for k in range(5):
    car = empty(f'co_car{k}')
    fp = car.constraints.new('FOLLOW_PATH'); fp.target = trk; fp.use_curve_follow = True; fp.use_fixed_location = True
    fp.forward_axis = 'FORWARD_X'; fp.up_axis = 'UP_Z'
    drv(fp, 'offset_factor', None, f'((frame*0.0042)+{k * 0.0085:.4f})%1')
    prim('box', f'co_cb{k}', (0, 0, 0.55), (0.7, 0.5, 0.3), [RED, BLUE][k % 2], parent=car)
    prim('box', f'co_rider{k}', (0, 0, 1.0), (0.25, 0.4, 0.25), WHT2, parent=car)

# ---------------- bunting over the plaza and flags at the entrance (moving in the breeze) ----------------
FLAGC = [RED, YEL, TEAL, BLUE, WHITE, PINK]
def flag_tri(nm, mat):
    me = bpy.data.meshes.new(nm); bm = bmesh.new()
    v = [bm.verts.new(c_) for c_ in ((-0.28, 0, 0), (0.28, 0, 0), (0, 0, -0.6))]; bm.faces.new(v)
    bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(nm, me); INK.objects.link(ob); me.materials.append(mat)
    ob.modifiers.new('s', 'SOLIDIFY').thickness = 0.02
    return ob
fk = 0
for (xa, xb, y, z) in ((-16, -9, -14, 4.3), (-9, 9, -14, 4.3), (9, 16, -14, 4.3), (-18, 18, 3.2, 5.0), (-16, 16, -26, 4.6)):
    n_ = int(abs(xb - xa) / 0.9)
    for i in range(n_ + 1):
        t = i / n_; x = xa + (xb - xa) * t; zz = z - 0.9 * math.sin(math.pi * t)
        f_ = flag_tri(f'bunt{fk}', FLAGC[fk % len(FLAGC)]); f_.location = (x, y, zz)
        drv(f_, 'rotation_euler', 0, f'0.35*sin(frame*0.33+{fk * 0.7:.2f})+0.12'); fk += 1
    a_, b_ = Vector((xa, y, z)), Vector((xb, y, z))
    st_ = prim('cyl', f'bstr{fk}', tuple((a_ + b_) / 2 - Vector((0, 0, 0.55))), (0.015, 0.015, (b_ - a_).length / 2), DARK, rot=(0, math.pi / 2, 0), seg=4)
for k, x in enumerate((-18, 18)):
    if True:
        prim('cyl', f'fp{k}', (x, 3.2, 3.0), (0.07, 0.07, 3.0), STEELW, seg=8)
for k, x in enumerate((-28, -23, 23, 28)):           # tall flags on poles
    prim('cyl', f'fpole{k}', (x, -3.0, 4.0), (0.08, 0.08, 4.0), STEELW, seg=8)
    for j in range(4):
        seg_ = empty(f'flag{k}_{j}', (x + 0.02, -3.0, 7.0))
        drv(seg_, 'rotation_euler', 2, f'0.25*sin(frame*0.4+{k + 0.9 * j:.2f})')
        prim('box', f'flagp{k}_{j}', (0.3 + 0.6 * j, 0, 0), (0.3, 0.02, 0.6), [RED, BLUE, YEL, TEAL][k], parent=seg_)

# ---------------- Ocean Park MTR station forecourt (south of the plaza; names as text only, no logo) ----------------
ST = (0.0, -46.0)
boxes_obj('stn', [(ST[0], ST[1] - 3, 3.0, 30, 8, 6.0, 0), (ST[0], ST[1] + 1.05, 2.0, 26, 0.1, 3.0, 1), (ST[0], ST[1] + 1.6, 6.3, 32, 3.4, 0.35, 2),
                  (ST[0], ST[1] - 3, 7.6, 34, 3.2, 1.0, 3)], [WHITE, GLASS, TEAL, GREY])
for k in range(7): prim('cyl', f'stc{k}', (ST[0] - 15 + 5 * k, ST[1] + 3.1, 3.1), (0.18, 0.18, 3.1), WHITE, seg=10)
boxes_obj('stn_sign', [(ST[0], ST[1] + 3.35, 5.15, 10.5, 0.15, 1.5, 0)], [NAVY])
ext_text('stn_zh', '海洋公園站', (ST[0] + 2.4, ST[1] + 3.45, 5.15), 0.85, WHITE, extrude=0.02, rot=(math.radians(90), 0, math.pi))
ext_text('stn_en', 'OCEAN PARK STATION', (ST[0] - 2.7, ST[1] + 3.45, 5.15), 0.42, WHITE, extrude=0.02, rot=(math.radians(90), 0, math.pi))
tr = empty('train')
drv(tr, 'location', 0, '-60+((frame*0.9)%120)'); tr.location = (0, ST[1] - 3, 8.9)
drv(tr, 'location', 1, f'{ST[1] - 3:.2f}'); drv(tr, 'location', 2, '8.9')
for k in range(4):
    prim('box', f'trc{k}', (-9.6 * k, 0, 0), (4.6, 1.4, 1.2), WHT2, parent=tr)
    prim('box', f'trw{k}', (-9.6 * k, -1.42, 0.25), (4.2, 0.02, 0.4), GLASS, parent=tr)
    prim('box', f'trs{k}', (-9.6 * k, -1.43, -0.5), (4.5, 0.02, 0.1), RED, parent=tr)
for k, x in enumerate((-12, -6, 6, 12)):
    boxes_obj(f'spl{k}', [(x, ST[1] + 8, 0.35, 2.6, 2.6, 0.7, 0)], [WHITE])
    prim('sph', f'sbush{k}', (x, ST[1] + 8, 1.4), (1.2, 1.2, 0.9), TREE, seg=12)
# painted lettering shares its board's ink id (no ink ring round every glyph)
for t_, b_ in (('ck_b1', 'ck_board'), ('ck_b2', 'ck_board'), ('ns_zh', 'ns_board'), ('ns_en', 'ns_board'), ('stn_zh', 'stn_sign'), ('stn_en', 'stn_sign'),
               ('tix_zh', 'tix_sign'), ('tix_en', 'tix_sign'), ('banner_t', 'banner'), ('sign_zh', 'signboard'), ('sign_en', 'signboard')):
    bpy.data.objects[t_]['same_idx'] = b_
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

def walker(i, x, y0, direction, speed, lo, hi, pause=0.0):
    rr = random.Random(100 + i)
    p = person(f'w{i}', rr.choice(P['cloth']), rr.choice(P['pants']), scale=rr.uniform(0.93, 1.05), speed=speed,
               phase=rr.uniform(0, 6), pause=pause, rr=rr)
    span = hi - lo; T = p['T']
    Y = f'{lo:.2f}+(({y0 - lo:.2f}+{direction * speed:.3f}*{T})%{span:.2f})'
    dodge = f'-{x - 0.25:.2f}*exp(-(({Y})-{FY - 2.5:.2f})**2/2.2)' if x > 0.25 else ''      # step round the S3 camera (behind it)
    drv(p, 'location', 0, f'{x:.2f}+0.12*sin(frame*0.02+{i}){dodge}')
    drv(p, 'location', 1, Y)
    p.rotation_euler = (0, 0, 0 if direction > 0 else math.pi)
    if rr.random() < 0.3: carrier(f'w{i}', rr)
    elif rr.random() < 0.15: phone(f'w{i}')
    return p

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
k = 0
for x, y0, d, sp in [(-21, -20, 1, 1.0), (-18.5, -4, -1, 0.9), (-12.5, -22, 1, 1.1), (-1.0, -18, 1, 1.0), (1.8, -6, 1, 0.9),
                     (3.6, -24, 1, 1.05), (12.0, -10, -1, 0.95), (16.0, -20, 1, 1.0), (19.5, -2, -1, 0.9), (-15.5, -12, -1, 1.0),
                     (0.4, -12, -1, 0.85), (13.5, -26, 1, 1.1)]:
    line_walker(k, x, y0, d, sp, -42.0, 5.5); k += 1
# families: an adult and a kid walking side by side (same pace) from the station to the gates
for x, y0, sp in [(-1.4, -14, 0.9), (16.6, -22, 0.95), (-20.3, -10, 0.9), (9.0, -34, 0.9), (-8.0, -30, 0.95)]:
    line_walker(k, x, y0, 1, sp, -42.0, 5.5); k += 1
    line_walker(k, x + 0.72, y0 + 0.1, 1, sp, -42.0, 5.5, kid=True); k += 1
# through the turnstiles (lanes between gates), slow
for j, x in enumerate((-5.2, -3.6, 1.6, 3.2, 4.8)):
    line_walker(k, x, 6.0 + 2.5 * j, 1, 0.7, 5.6, 13.0); k += 1
# staff behind the gates
for j, x in enumerate((-4.4, 0.8, 4.0)):
    s_ = person(f'staff{j}', STAFF, hx('2c2c30'), walk=False, face=False, hair='short', rr=random.Random(60 + j))
    s_.location = (x, 10.2, 0); s_.rotation_euler = (0, 0, math.pi + 0.2 * (j - 1))
# S5 hero: visitor holds a blank ID-style card (no data) up to the staff member
hero_st = person('hstaff', STAFF, hx('2c2c30'), walk=False, face=False, hair='bun', rr=random.Random(71))
hero_st.location = (-2.0, 9.9, 0); hero_st.rotation_euler = (0, 0, math.pi)
hero = person('hero', hx('d65a4a'), hx('34374a'), walk=False, face=False, hair='pony', bag='strap', rr=random.Random(72))
hero.location = (-2.0, 7.3, 0); hero.rotation_euler = (0, 0, 0.35)
sh = bpy.data.objects['hero_sh1']; el = bpy.data.objects['hero_el1']
for o_ in (sh, el): o_.animation_data_clear()
sh.rotation_euler = (0.9, 0, 0.15); el.rotation_euler = (0.9, 0, 0)
cd = empty('hero_card', (0, 0.02, -0.33), parent=el); cd.rotation_euler = (-1.8, 0, -0.9)
prim('box', 'card', (0, 0, 0), (0.12, 0.004, 0.077), toon('card', hx('bfe0f2')), parent=cd)
prim('box', 'card_ph', (-0.07, -0.005, 0.0), (0.03, 0.002, 0.04), toon('cardph', hx('8fa8b8')), parent=cd)
for r_ in range(3): prim('box', f'card_l{r_}', (0.035, -0.005, 0.03 - 0.025 * r_), (0.06, 0.002, 0.006), toon('cardl', hx('6f8fa8')), parent=cd)
drv(bpy.data.objects['hstaff_hd'], 'rotation_euler', 0, '0.25')        # staff looks down at the card
kidc = person('herokid', hx('e3a83a'), hx('3f5f8f'), scale=0.62, walk=False, face=False, hair='pony', bag='', rr=random.Random(73))
bpy.data.objects['herokid_hd'].scale = (1.3, 1.3, 1.3)
kidc.location = (-1.25, 7.55, 0); kidc.rotation_euler = (0, 0, 0.15)
ksh = bpy.data.objects['herokid_sh1']; kel = bpy.data.objects['herokid_el1']
for o_ in (ksh, kel): o_.animation_data_clear()
ksh.rotation_euler = (1.2, 0, 0.1); kel.rotation_euler = (0.7, 0, 0)
kcd = empty('kid_card', (0, 0.02, -0.33), parent=kel); kcd.rotation_euler = (-1.8, 0, -0.6)
prim('box', 'kcard', (0, 0, 0), (0.12, 0.004, 0.077), toon('card', hx('bfe0f2')), parent=kcd)
prim('box', 'kcard_ph', (-0.07, -0.005, 0.0), (0.03, 0.002, 0.04), toon('cardph', hx('8fa8b8')), parent=kcd)
# second staff member checks the kid's card
st2 = person('hstaff2', STAFF, hx('2c2c30'), walk=False, face=False, hair='short', rr=random.Random(74))
st2.location = (-0.6, 9.9, 0); st2.rotation_euler = (0, 0, math.pi + 0.3)
# S2: a visitor reads the "not sold here" sign, another turns away from the ticket office
rd = person('reader', hx('4d7a5a'), hx('4b4038'), walk=False, hair='cap', rr=random.Random(81))
rd.location = (NS[0] + 1.7, NS[1] - 0.9, 0); rd.rotation_euler = (0, 0, 0.6)
line_walker(k, -16.2, 4.8, -1, 0.8, -12.0, 5.0); k += 1
# S4: a family of four (two adults, two kids) walking to the gates
for j, (dx, s_, hr) in enumerate([(0, 1.0, 'short'), (0.7, 0.62, 'pony'), (1.35, 0.98, 'long'), (2.0, 0.66, 'short')]):
    rr_ = random.Random(90 + j)
    f_ = person(f'fam{j}', [hx('3f5f8f'), hx('e3a83a'), hx('d65a4a'), hx('4d9a7a')][j], P['pants'][j % len(P['pants'])], scale=s_, speed=0.9,
                phase=j * 1.3, face=False, hair=hr, bag='', rr=rr_)
    if s_ < 0.9: bpy.data.objects[f'fam{j}_hd'].scale = (1.3, 1.3, 1.3)
    drv(f_, 'location', 0, f'{2.0 + dx:.2f}')
    drv(f_, 'location', 1, '-9.4+0.062*(frame-164)')
    f_.rotation_euler = (0, 0, 0)
# S6: a buyer by the clock, phone up, ready before 4
cb_ = person('ready', hx('7b6a9a'), hx('34374a'), walk=False, face=False, hair='long', rr=random.Random(95))
cb_.location = (CK[0] + 1.1, CK[1] - 1.0, 0); cb_.rotation_euler = (0, 0, math.pi - 0.5)
phone('ready')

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
for i, (y, x0, d, sp) in enumerate([(2.4, -22, 1, 0.95), (1.6, -12, -1, 0.9), (2.9, -17, 1, 1.0), (0.9, -9, -1, 1.05), (2.0, -20, 1, 0.9)]):
    x_walker(i, y, x0, d, sp, -26.0, -6.0)
x_walker(9, 2.0, -19.3, 1, 0.9, -26.0, -6.0, kid=True)
for j, (x, y0) in enumerate([(-5.6, -15), (-2.8, -13), (-4.6, -17), (-3.2, -19), (-6.2, -12.5)]):
    line_walker(k, x, y0, 1, 1.05, -24.0, 4.0); k += 1
# station forecourt: people coming out of the station toward the plaza (short loop so the S1b shot is always busy)
for j, (x, y0, kid) in enumerate([(-3.0, -44, False), (-2.3, -43.9, True), (1.5, -40, False), (4.2, -37, False), (-5.5, -38, False),
                                  (0.2, -35, False), (0.9, -34.9, True), (-1.5, -41, False)]):
    line_walker(k, x, y0, 1, 1.0, -46.5, -31.0, kid=kid); k += 1
def cam(name, keys, lens=24):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_end = 400; cd.clip_start = 0.05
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
# ---------------- cameras (15 fps plate, 360 frames) ----------------
C1 = cam('S1', [(0, (7.0, -25.0, 7.0), (2.0, 14.0, 9.0)), (28, (5.6, -23.0, 6.8), (2.0, 14.0, 9.0))], lens=24)          # plaza + sign + rides behind
C1b = cam('S1b', [(29, (5.0, -32.0, 2.3), (-0.5, -44.5, 4.6)), (50, (4.2, -32.8, 2.3), (-0.5, -44.5, 4.6))], lens=24)  # MTR forecourt, crowd out
C2 = cam('S2', [(51, (-11.6, -2.2, 2.0), (-15.2, 5.4, 2.1)), (98, (-12.0, -1.5, 2.0), (-15.2, 5.4, 2.1))], lens=28)    # ticket windows + board
C3 = cam('S3', [(99, (2.2, -16.0, 1.65), (0.0, 9.0, 4.4)), (163, (1.6, -14.6, 1.65), (0.0, 9.0, 4.4))], lens=30)       # phone over the plaza
C4 = cam('S4', [(164, (7.4, -13.0, 1.8), (3.0, -8.4, 1.0)), (205, (7.2, -10.5, 1.8), (3.0, -5.9, 1.0))], lens=30)      # family walking in
C5 = cam('S5', [(206, (1.4, 4.4, 2.0), (-1.6, 8.6, 1.3)), (248, (1.0, 4.9, 2.0), (-1.6, 8.6, 1.3))], lens=32)          # HKID at the turnstiles
C6 = cam('S6', [(249, (-4.9, -14.6, 2.6), (-2.6, -9.0, 4.6)), (291, (-4.7, -14.0, 2.6), (-2.6, -9.0, 4.6))], lens=24)  # clock + crowd + rides
C7 = cam('S7', [(292, (8.0, -46.0, 24.0), (0.0, 10.0, 5.0)), (359, (4.0, -40.0, 21.0), (0.0, 10.0, 5.0))], lens=28)
for f, c in ((0, C1), (29, C1b), (51, C2), (99, C3), (164, C4), (206, C5), (249, C6), (292, C7)):
    mk = sc.timeline_markers.new(c.name, frame=f); mk.camera = c
sc.camera = C1
# the phone sits in the S3 camera's hand: screen to the lens, lower right, slight hand sway
PHONE_E.parent = C3; PHONE_E.matrix_parent_inverse.identity()
PHONE_E.location = (0.045, -0.07, -0.5); PHONE_E.scale = (0.04, 0.04, 0.04)
PHONE_E.rotation_euler = (math.radians(-90 + 8), math.radians(-6), 0)
drv(PHONE_E, 'rotation_euler', 1, f'{math.radians(-6):.4f}+0.03*sin(frame*0.21)')
drv(PHONE_E, 'location', 2, '-0.5+0.004*sin(frame*0.17)')
# ---------------- 15 fps plate: person gait drivers were written for frame/30 ----------------
nd = 0
for ob in bpy.data.objects:
    ad = ob.animation_data
    if not ad: continue
    for fc in ad.drivers:
        e = fc.driver.expression
        if 'frame/30' in e: fc.driver.expression = e.replace('frame/30', 'frame/15'); nd += 1
print('DRIVERS', nd)
sc.frame_end = 359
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

sc.frame_end = 359
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, len(bpy.data.objects), 'objects')
