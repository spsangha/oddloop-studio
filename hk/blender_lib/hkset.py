# hkset.py - HK Unlocked shared Blender set parts (moving sketchbook look), taken from the Temple Street scene
# (2026-11-26_temple_street_v6). Use: exec(open(os.path.join(HERE, 'hkset.py')).read()) at the top of scene.py,
# set GX0/GX1/GY0/GY1 first if the set is bigger than the default, then build, then call finish(out).
import bpy, bmesh, math, random, sys
from mathutils import Vector

R = random.Random(7)
FPS = 30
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


# ---------------- world: night sky, deep ink-blue at the horizon to near-black at the top ----------------
w = bpy.data.worlds.new('night'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.02; mr.inputs['From Max'].default_value = 0.75
cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp
try: SKY
except NameError: SKY = ((0.115, 0.13, 0.25, 1), (0.045, 0.055, 0.13, 1), (0.012, 0.014, 0.035, 1))
e.elements[0].position = 0.0; e.elements[0].color = SKY[0]      # city-glow ink blue at the horizon
e.elements[1].position = 1.0; e.elements[1].color = SKY[2]    # near-black zenith
m = e.elements.new(0.30); m.color = SKY[1]
bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], bg.inputs['Color'])
nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

# ---------------- materials ----------------
LIGHT = Vector((0.45, -0.55, 0.70)).normalized()
BULB = (1.0, 0.851, 0.627)          # #FFD9A0 warm bare bulb
_mats = {}
import numpy as np
try: GX0
except NameError: GX0, GX1, GY0, GY1 = -44.0, 44.0, -24.0, 130.0
try: GRES
except NameError: GRES = 0.1
try: SLOPE
except NameError: SLOPE = None     # (k, y0, y1, x0, x1): ground rises k*(y-y0) for y0<y<y1 inside x0<x<x1
GW, GH = int((GX1 - GX0) / GRES), int((GY1 - GY0) / GRES)
POOL_IMG = bpy.data.images.new('pools', GW, GH, alpha=False, float_buffer=True)   # baked at the end, looked up by every toon + ground material
def pool_lookup(n, g):
    mp = n.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Location'].default_value = (-GX0 / (GX1 - GX0), -GY0 / (GY1 - GY0), 0)
    mp.inputs['Scale'].default_value = (1 / (GX1 - GX0), 1 / (GY1 - GY0), 1)
    im = n.nodes.new('ShaderNodeTexImage'); im.image = POOL_IMG; im.interpolation = 'Linear'; im.extension = 'EXTEND'
    n.links.new(g.outputs['Position'], mp.inputs['Vector']); n.links.new(mp.outputs['Vector'], im.inputs['Vector'])
    return im.outputs['Color']

def night_tint(n, lit):
    """night: cool dark blue everywhere, warm #FFD9A0 light only where the bulb pools are (fading with height)"""
    g = n.nodes.new('ShaderNodeNewGeometry'); s = n.nodes.new('ShaderNodeSeparateXYZ')
    n.links.new(g.outputs['Position'], s.inputs[0])
    zout = s.outputs['Z']
    if SLOPE:      # height above the local street, so a sloped lane is tinted like a flat one
        k_, y0_, y1_, x0_, x1_ = SLOPE
        cy = n.nodes.new('ShaderNodeClamp'); cy.inputs['Min'].default_value = y0_; cy.inputs['Max'].default_value = y1_
        n.links.new(s.outputs['Y'], cy.inputs['Value'])
        sb = n.nodes.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; sb.inputs[1].default_value = y0_; n.links.new(cy.outputs[0], sb.inputs[0])
        mk = n.nodes.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'; mk.inputs[1].default_value = k_; n.links.new(sb.outputs[0], mk.inputs[0])
        a_ = n.nodes.new('ShaderNodeMath'); a_.operation = 'GREATER_THAN'; a_.inputs[1].default_value = x0_; n.links.new(s.outputs['X'], a_.inputs[0])
        b_ = n.nodes.new('ShaderNodeMath'); b_.operation = 'LESS_THAN'; b_.inputs[1].default_value = x1_; n.links.new(s.outputs['X'], b_.inputs[0])
        ab = n.nodes.new('ShaderNodeMath'); ab.operation = 'MULTIPLY'; n.links.new(a_.outputs[0], ab.inputs[0]); n.links.new(b_.outputs[0], ab.inputs[1])
        m2_ = n.nodes.new('ShaderNodeMath'); m2_.operation = 'MULTIPLY'; n.links.new(mk.outputs[0], m2_.inputs[0]); n.links.new(ab.outputs[0], m2_.inputs[1])
        zr = n.nodes.new('ShaderNodeMath'); zr.operation = 'SUBTRACT'; n.links.new(s.outputs['Z'], zr.inputs[0]); n.links.new(m2_.outputs[0], zr.inputs[1])
        zout = zr.outputs[0]
    mr = n.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 3.0; mr.inputs['From Max'].default_value = 10.0
    rp = n.nodes.new('ShaderNodeValToRGB'); r = rp.color_ramp
    def L(c): return tuple(c[i] + (1 - c[i]) * lit for i in range(3)) + (1,)
    r.elements[0].position = 0.0; r.elements[0].color = L((0.38, 0.39, 0.55))
    r.elements[1].position = 1.0; r.elements[1].color = L((0.22, 0.24, 0.40))
    n.links.new(zout, mr.inputs['Value']); n.links.new(mr.outputs['Result'], rp.inputs['Fac'])
    hf = n.nodes.new('ShaderNodeMapRange'); hf.inputs['From Min'].default_value = 2.0; hf.inputs['From Max'].default_value = 6.5
    hf.inputs['To Min'].default_value = 1.0; hf.inputs['To Max'].default_value = 0.3
    n.links.new(zout, hf.inputs['Value'])
    pm = n.nodes.new('ShaderNodeMath'); pm.operation = 'MULTIPLY'; pm.use_clamp = True
    pc = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(pool_lookup(n, g), pc.inputs[0])
    n.links.new(pc.outputs[0], pm.inputs[0]); n.links.new(hf.outputs['Result'], pm.inputs[1])
    mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
    n.links.new(pm.outputs[0], mx.inputs['Factor']); n.links.new(rp.outputs['Color'], mx.inputs['A'])
    mx.inputs['B'].default_value = L((1.42, 1.04, 0.62))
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

# ---------------- ground: paving slabs + baked warm light pools under every bulb string ----------------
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
    pw.inputs['A'].default_value = (0.29, 0.31, 0.46, 1); pw.inputs['B'].default_value = (1.55, 1.12, 0.66, 1)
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
POOLS = []          # (x, y, sigma_x, sigma_y, strength) filled by stalls / lamps, baked at the end

ROAD_C = hx('8a8790'); WALK_C = hx('b9b0a4')
SHADOW_M = None
def contact_shadow(name, parent, rx=0.42, ry=0.32, z=0.012, loc=(0, 0, 0)):
    """opaque disc that copies the ground shader and darkens toward its centre; same pass index as the ground"""
    global SHADOW_M
    if SHADOW_M is None: SHADOW_M = ground_mat('shadow', ROAD_C, slab=(1.2, 0.6), mortar=0.80, shadow=True)
    o = prim('cyl', name, (loc[0], loc[1], z), (rx, ry, 0.002), SHADOW_M, coll=GROUND, seg=16, parent=parent)
    return o
# Jordan Road zebra stripes and kerb line (inked)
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
           face=False, bag=None, pause=0.0, skin=None, rr=None, seat=0.45, shadow=True):
    global FACE_INK
    rr = rr or random.Random(sum(ord(c_) * (k_ + 1) for k_, c_ in enumerate(name)))
    hair = hair or rr.choice(HAIRS); top = top or rr.choice(TOPS)
    if bag is None: bag = rr.choice([None, None, 'strap', 'back'])
    root = empty(name)
    s = scale
    sk = toon(f'skin{SKINS.index(skin) if skin in SKINS else 0}', skin or rr.choice(SKINS))
    hr = toon('hair', P['hair']); ct = toon(f'c_{cloth}', cloth); pt = toon(f'p_{pants}', pants)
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

def cam(name, keys, lens=24):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_end = 400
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


# ======================= shared set parts added 7 Dec 2026 (LKF + Wan Chai) =======================
import os
def _font(rel, fallback=ZH_FONT):
    for base in (os.getcwd(), os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P') + 1])) if '-P' in sys.argv else os.getcwd()):
        p_ = os.path.normpath(os.path.join(base, rel))
        if os.path.exists(p_): return bpy.data.fonts.load(p_)
    return bpy.data.fonts.load(fallback)
BRUSH = _font('../../../third_party/fonts/yisu-fonts/YisuHuasha-Bold.otf')     # painted signboards (OFL, Yisu Fonts)
def text2(name, body, loc, size, mat, rz=0.0, font=None, coll=INK):
    t = text(name, body, loc, size, mat, rot=(math.radians(90), 0, rz), coll=coll)
    if font: t.data.font = font
    return t
def facing(side):        # rotation z so a board on wall 'side' (-1 left wall, +1 right wall) faces the street
    return math.radians(90 if side < 0 else -90)

def lift_new(before, dz):
    """raise every new top-level object created since 'before' (a set of names) by dz (sloped streets)"""
    for ob in bpy.data.objects:
        if ob.name not in before and ob.parent is None:
            if ob.animation_data and ob.animation_data.drivers.find('location', index=2):
                fc = ob.animation_data.drivers.find('location', index=2); fc.driver.expression = f'({fc.driver.expression})+{dz:.3f}'
            else: ob.location.z += dz

def street(name, xc, y0, y1, road_w, walk_w, zf=lambda y: 0.0, step=1.0, kerb=0.12):
    """road + two pavements as meshes that follow the ground height zf(y) (slopes); ground collection, pool lit"""
    def strip(nm, xa, xb, dz, mat):
        me = bpy.data.meshes.new(nm); bm = bmesh.new(); rows = []
        n_ = int((y1 - y0) / step) + 1
        for i in range(n_):
            y = y0 + i * (y1 - y0) / (n_ - 1); z = zf(y) + dz
            rows.append((bm.verts.new((xa, y, z)), bm.verts.new((xb, y, z)), bm.verts.new((xa, y, z - 0.3)), bm.verts.new((xb, y, z - 0.3))))
        for a, b in zip(rows[:-1], rows[1:]):
            bm.faces.new((a[0], a[1], b[1], b[0])); bm.faces.new((a[2], a[0], b[0], b[2])); bm.faces.new((a[1], a[3], b[3], b[1]))
        bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(nm, me); me.materials.append(mat); GROUND.objects.link(ob); return ob
    h = road_w / 2
    strip(name + '_road', xc - h, xc + h, 0.0, ground_mat('road', ROAD_C, slab=(1.2, 0.6), mortar=0.80))
    for s_ in (-1, 1):
        a, b = sorted((xc + s_ * h, xc + s_ * (h + walk_w)))
        strip(name + f'_walk{s_}', a, b, kerb, ground_mat('walk', WALK_C, slab=(0.4, 0.4), mortar=0.70))

BOARD_WORDS = ['茶餐廳', '藥行', '大押', '海鮮', '燒味', '酒家', '冰室', '士多']
def building2(side, y, length, floors, seed, xc=0.0, xin=5.8, z0=0.0, words=None, depth=9, h0=4.2, shop=True, board_p=0.8, wall=None):
    """Temple Street tenement (balconies, air-con boxes, laundry poles, projecting painted signboard), placed on a
    street centred at xc, wall line at xc +- xin, base height z0; shop=True leaves the ground floor open for a shopfront"""
    rr = random.Random(seed); x_in = xc + side * xin
    wall = wall or rr.choice(P['wall']); fh = 3.0
    H = h0 + floors * fh
    zb = h0 if shop else 0.0
    bx = [(x_in + side * depth / 2, y + length / 2, z0 + (zb + H) / 2, depth, length - 0.15, H - zb, 0)]
    if shop: bx.append((x_in + side * (3.2 + (depth - 3.2) / 2), y + length / 2, z0 + h0 / 2, depth - 3.2, length - 0.15, h0, 0))
    bays = max(2, int(length // 2.6)); bw = length / bays
    for f in range(floors):
        z = z0 + h0 + f * fh + 1.4
        for b in range(bays):
            yc = y + (b + 0.5) * bw
            lit = rr.random() < 0.35
            bx.append((x_in - side * 0.02, yc, z, 0.06, bw * 0.55, 1.5, 2 if lit else 1))
            if rr.random() < 0.45:
                bx.append((x_in - side * 0.32, yc + bw * 0.18, z - 1.05, 0.6, 0.7, 0.45, 3))
        if rr.random() < 0.7:
            bx.append((x_in - side * 0.55, y + length / 2, z - 1.5, 1.1, length * 0.9, 0.14, 4))
            bx.append((x_in - side * 1.08, y + length / 2, z - 1.05, 0.06, length * 0.9, 0.85, 4))
    bx.append((x_in + side * depth / 2, y + length / 2, z0 + H + 0.25, depth + 0.2, length, 0.5, 4))
    ob = boxes_obj(f'bldg_{seed}', bx, [toon(f'wall{seed % 7}', wall), toon('win', P['win'], (0.85, 0.95, 1.0)),
                                         glow('winlit', P['winlit']), toon('ac', P['ac']), toon('slab', P['slab'])])
    for f in rr.sample(range(floors), min(2, floors)):
        z = z0 + h0 + f * fh + 2.5; yc = y + length * rr.uniform(0.25, 0.75)
        prim('cyl', f'lpole{seed}{f}', (x_in - side * 1.2, yc, z), (0.03, 0.03, 1.2), toon('pole', P['pole']), rot=(0, math.radians(90), 0))
        for k in range(3):
            pv = empty(f'lpv{seed}{f}{k}', (x_in - side * (0.6 + k * 0.55), yc, z))
            prim('plane', f'cloth{seed}{f}{k}', (0, 0, -0.35), (0.22, 0.001, 0.32), toon(f'cl{k}{seed % 3}', rr.choice(P['goods'])),
                 rot=(math.radians(90), 0, 0), parent=pv)
            drv(pv, 'rotation_euler', 0, f'0.18*sin(frame*0.21+{rr.uniform(0, 6):.2f})')
    if rr.random() < board_p:      # painted signboard sticking out over the street, brush lettering, lit by bulbs (no neon)
        word = rr.choice(words or BOARD_WORDS)
        bc = rr.randrange(len(P['board'])); fg = (0.15, 0.1, 0.08) if bc in (0, 3) else (0.86, 0.82, 0.72)
        zc = z0 + h0 + rr.uniform(0.9, 2.2) * fh; yc = y + length * 0.5
        bh = 0.9 + 0.62 * len(word)
        boxes_obj(f'board{seed}', [(x_in - side * 1.9, yc, zc, 3.0, 0.18, bh, 0)], [toon(f'board{bc}', P['board'][bc], lit=0.5)])
        for s_ in (-1, 1):
            t = text(f'sign{seed}{s_}', '\n'.join(word), (x_in - side * 1.9, yc + s_ * 0.1, zc), 0.85,
                     glow(f'signink{bc}', fg), rot=(math.radians(90), 0, math.radians(0 if s_ < 0 else 180)))
            t.data.font = BRUSH; t.data.space_line = 0.95
        for k_ in range(3):        # little bulbs on a bracket above the board (how painted boards are lit)
            prim('sph', f'sbulb{seed}{k_}', (x_in - side * (0.8 + k_ * 0.9), yc, zc + bh / 2 + 0.15), (0.06, 0.06, 0.07), glow('bulb', BULB), coll=NOINK, seg=8)
    return ob

def bulb_string(name, p0, p1, n, sag=0.4, cols=None, swing=4, seed=0, r=0.065):
    """bare bulbs on a sagging wire between two points; swing in the breeze; cols cycles glow colours"""
    rr = random.Random(seed); cols = cols or [BULB]
    pv = empty(name, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2))
    for i in range(n):
        t = (i + 0.5) / n; x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
        z = p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t)
        c_ = cols[i % len(cols)]
        prim('sph', f'{name}_b{i}', (x - pv.location.x, y - pv.location.y, z - pv.location.z - 0.1), (r, r, r * 1.25),
             glow(f'bulb{cols.index(c_)}' if len(cols) > 1 else 'bulb', c_), coll=NOINK, parent=pv, seg=8)
    ax = 1 if abs(p1[0] - p0[0]) > abs(p1[1] - p0[1]) else 0
    drv(pv, 'rotation_euler', ax, f'radians({swing})*sin(frame/30*2*pi*0.5+{rr.uniform(0, 6):.2f})')
    L = math.dist(p0, p1)
    for k in range(8):      # the wire as short segments along the sag
        t0, t1 = k / 8, (k + 1) / 8
        def pt(t): return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t))
        a, b = pt(t0), pt(t1); m_ = [(a[j] + b[j]) / 2 - pv.location[j] for j in range(3)]
        d = Vector(b) - Vector(a)
        o = prim('cyl', f'{name}_w{k}', m_, (0.008, 0.008, d.length / 2), toon('wire', hx('2a2420')), parent=pv, seg=4)
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return pv

def lantern(name, loc, r=0.26):
    """red paper lantern with a bulb inside (bulb-lit, never neon)"""
    prim('sph', name, loc, (r, r, r * 1.2), toon('lantern', hx('c8443a'), lit=0.85), seg=12)
    prim('cyl', name + '_cap', (loc[0], loc[1], loc[2] + r * 1.15), (r * 0.45, r * 0.45, 0.03), toon('lantcap', hx('2a2420')), seg=10)
    prim('cyl', name + '_tas', (loc[0], loc[1], loc[2] - r * 1.4), (0.02, 0.02, 0.12), toon('lantern', hx('c8443a'), lit=0.85), seg=6)
    prim('sph', name + '_b', (loc[0], loc[1], loc[2] - r * 1.18), (0.05, 0.05, 0.05), glow('bulb', BULB), coll=NOINK, seg=8)
    POOLS.append((loc[0], loc[1], 0.9, 0.9, 0.5))

def high_table(name, x, y, z0=0.0, stools=2, rr=None):
    rr = rr or random.Random(name)
    prim('cyl', name + '_leg', (x, y, z0 + 0.53), (0.035, 0.035, 0.53), toon('steelt', hx('3a3a40')), seg=8)
    prim('cyl', name + '_top', (x, y, z0 + 1.07), (0.32, 0.32, 0.025), toon('tabletop', hx('7a5236')), seg=16)
    prim('cyl', name + '_foot', (x, y, z0 + 0.02), (0.22, 0.22, 0.02), toon('steelt', hx('3a3a40')), seg=12)
    for k in range(stools):
        a = rr.uniform(0, 6.28); sx, sy = x + 0.55 * math.cos(a), y + 0.55 * math.sin(a)
        prim('cyl', f'{name}_st{k}', (sx, sy, z0 + 0.76), (0.17, 0.17, 0.03), toon('stool', hx('a8352d')), seg=12)
        prim('cyl', f'{name}_sl{k}', (sx, sy, z0 + 0.38), (0.025, 0.025, 0.38), toon('steelt', hx('3a3a40')), seg=6)
    for k in range(rr.randint(1, 3)):       # pints on the table
        a = rr.uniform(0, 6.28); pint(f'{name}_p{k}', (x + 0.15 * math.cos(a), y + 0.15 * math.sin(a), z0 + 1.095), s=0.9)

def pint(name, loc, s=1.0, parent=None):
    """pint glass of lager: tapered glass, amber beer, cream head"""
    g = empty(name, loc, parent=parent)
    b_ = prim('frustum', name + '_beer', (0, 0, 0.075 * s), (0.04 * s, 0.04 * s, 0.075 * s), toon('beer', hx('e3a23a'), lit=0.55), parent=g, seg=12, rot=(math.pi, 0, 0))
    prim('cyl', name + '_head', (0, 0, 0.16 * s), (0.041 * s, 0.041 * s, 0.014 * s), toon('foam', hx('f3ead6'), lit=0.6), parent=g, seg=12)
    return g

def drinker(name, x, y, rz, z0=0.0, rr=None, sip=True):
    """adult standing at a high table or bar, glass in hand, chatting; slow sip now and then (never drunk)"""
    rr = rr or random.Random(name)
    p = person(name, rr.choice(P['cloth']), rr.choice(P['pants']), walk=False, rr=rr, scale=rr.uniform(0.95, 1.05))
    p.location = (x, y, z0); p.rotation_euler = (0, 0, rz)
    sh = bpy.data.objects[f'{name}_sh1']; el = bpy.data.objects[f'{name}_el1']
    ph = rr.uniform(0, 6)
    if sip:
        drv(sh, 'rotation_euler', 0, f'0.45+0.25*max(0,sin(frame*0.035+{ph:.2f}))**6')
        drv(el, 'rotation_euler', 0, f'1.25+0.6*max(0,sin(frame*0.035+{ph:.2f}))**6')
    else:
        sh.rotation_euler = (0.45, 0, 0); el.rotation_euler = (1.25, 0, 0)
    pint(f'{name}_glass', (0, 0.03, -0.31), s=0.85, parent=el).rotation_euler = (-1.6, 0, 0)
    sh0 = bpy.data.objects[f'{name}_sh-1']; drv(sh0, 'rotation_euler', 0, f'0.15+0.2*max(0,sin(frame*0.06+{ph + 2:.2f}))')   # talking hand
    return p

def bar_front(name, side, y, L, xc=0.0, xin=5.8, z0=0.0, sign=None, awn=None, seed=0, counter=False, clock=None, lanterns=True, deep=3.2, h0=4.2, sign_size=None):
    """open bar front in the ground floor of building2(shop=True): warm lit room, back bar with bottles, awning with a
    bulb string, painted name board (plain lettering, no logo), optional front counter and wall clock"""
    rr = random.Random(seed); xw = xc + side * xin; xb = xw + side * deep
    awn = awn or rr.choice([hx('c8443a'), hx('d9822b'), hx('3f7a5c'), hx('2f4858'), hx('e2cfae')])
    bx = [(xb - side * 0.1, y + L / 2, z0 + h0 / 2, 0.2, L - 0.2, h0, 0),                 # lit back wall
          (xw + side * deep / 2, y + 0.1, z0 + h0 / 2, deep, 0.2, h0, 1), (xw + side * deep / 2, y + L - 0.1, z0 + h0 / 2, deep, 0.2, h0, 1),
          (xw + side * deep / 2, y + L / 2, z0 + h0 - 0.1, deep, L, 0.2, 1),             # ceiling
          (xw + side * deep / 2, y + L / 2, z0 + 0.03, deep, L, 0.06, 3),                # floor boards
          (xb - side * 0.75, y + L / 2, z0 + 0.55, 0.6, L - 0.6, 1.1, 2),               # back bar counter
          (xb - side * 0.25, y + L / 2, z0 + 1.65, 0.3, L - 0.5, 0.04, 2), (xb - side * 0.25, y + L / 2, z0 + 2.15, 0.3, L - 0.5, 0.04, 2), (xb - side * 0.25, y + L / 2, z0 + 2.65, 0.3, L - 0.5, 0.04, 2)]
    if counter: bx.append((xw + side * 0.45, y + L / 2, z0 + 0.55, 0.55, L - 0.8, 1.1, 2))   # front bar counter on the street
    boxes_obj(name, bx, [toon('barwall', hx('e9c590'), lit=0.75), toon(f'barside{seed % 3}', hx('8a5a3c'), lit=0.4),
                         toon('barwood', hx('6b4228'), lit=0.35), toon('barfloor', hx('5a3c2a'), lit=0.3)])
    bot = []
    for sh_ in (1.68, 2.18, 2.68):
        for i in range(int((L - 0.8) / 0.16)):
            bot.append((xb - side * 0.25, y + 0.45 + i * 0.16, z0 + sh_ + 0.14, 0.07, 0.07, 0.24 + rr.uniform(-0.04, 0.06), rr.randrange(4)))
    boxes_obj(name + '_bottles', bot, [toon('bt0', hx('3f7a5c'), lit=0.5), toon('bt1', hx('b8732e'), lit=0.5), toon('bt2', hx('e2d6b8'), lit=0.5), toon('bt3', hx('7a2a2a'), lit=0.5)])
    for i in range(max(1, int(L / 2.2))):       # pendant bulbs inside
        yy = y + (i + 0.5) * L / max(1, int(L / 2.2))
        prim('sph', f'{name}_pb{i}', (xw + side * deep * 0.5, yy, z0 + h0 - 0.9), (0.08, 0.08, 0.1), glow('bulb', BULB), coll=NOINK, seg=8)
        prim('cyl', f'{name}_pw{i}', (xw + side * deep * 0.5, yy, z0 + h0 - 0.5), (0.006, 0.006, 0.35), toon('wire', hx('2a2420')), seg=4)
    # awning, tilted down toward the street
    a_ = boxes_obj(name + '_awn', [(0, L / 2, 0, 1.7, L, 0.05, 0)], [toon(f'awn{seed}', awn, lit=0.35)], loc=(xw - side * 0.85, y, z0 + 3.35))
    a_.rotation_euler = (0, math.radians(-14 * side), 0)
    boxes_obj(name + '_val', [(xw - side * 1.7, y + L / 2, z0 + 3.05, 0.03, L, 0.32, 0)], [toon(f'awn{seed}', awn, lit=0.35)])
    bulb_string(name + '_bs', (xw - side * 1.72, y + 0.2, z0 + 2.88), (xw - side * 1.72, y + L - 0.2, z0 + 2.88), max(3, int(L / 0.55)), sag=0.12, seed=seed)
    if sign:     # painted name board above the awning, plain lettering
        ss = sign_size or (0.36 if len(sign) < 14 else 0.3)
        boxes_obj(name + '_sb', [(xw - side * 0.06, y + L / 2, z0 + 3.9, 0.1, L * 0.86, max(0.55, ss * 1.5), 0)], [toon(f'sb{seed % 4}', P['board'][seed % 4], lit=0.5)])
        fg = (0.15, 0.1, 0.08) if seed % 4 in (0, 3) else (0.9, 0.86, 0.76)
        text2(name + '_st', sign, (xw - side * 0.12, y + L / 2, z0 + 3.9), ss, glow(f'sbink{seed % 4}', fg), rz=facing(side))
    if lanterns:
        for yy in (y + 0.5, y + L - 0.5): lantern(f'{name}_lt{int(yy * 10)}', (xw - side * 1.5, yy, z0 + 2.4), r=0.2)
    if clock: wall_clock(name + '_clk', (xb - side * 0.22, y + L * 0.72, z0 + 2.95), side, clock)
    for i in range(int(L / 0.9) + 1):
        POOLS.append((xw - side * 0.6, y + i * 0.9, 0.9, 0.8, 0.8))
    POOLS.append((xw + side * deep / 2, y + L / 2, deep / 2, L / 2.5, 1.0))

def over_boards(prefix, xc, xin, ys, words, seed=0, zr=(5.0, 10.5)):
    """painted signboards hung out OVER the road on steel arms, perpendicular to the facade (Hong Kong style; bulb-lit, no neon)"""
    rr = random.Random(seed)
    for i, (side, y) in enumerate(ys):
        w = rr.choice(words); h = 0.62 * len(w) + 0.5; bw = rr.uniform(1.3, 1.9); z = rr.uniform(*zr)
        xw = xc + side * xin; xo = xw - side * (rr.uniform(2.2, 4.2) + bw / 2)
        col = rr.randrange(len(P['board'])); fg = (0.15, 0.1, 0.08) if col in (0, 3) else (0.95, 0.9, 0.8)
        boxes_obj(f'{prefix}{i}', [(xo, y, z, bw, 0.14, h, 0), (xo, y, z, bw + 0.12, 0.1, h + 0.12, 1),
                                   ((xo + xw) / 2, y, z + h / 2 - 0.1, abs(xw - xo), 0.06, 0.06, 2), ((xo + xw) / 2, y, z - h / 2 + 0.1, abs(xw - xo), 0.06, 0.06, 2)],
                  [toon(f'ob{col}', P['board'][col], lit=0.55), toon('obedge', hx('2a2420')), toon('steelt', hx('3a3a40'))])
        for s_ in (-1, 1):
            text2(f'{prefix}{i}_t{s_}', '\n'.join(w), (xo, y + s_ * 0.08, z + h / 2 - 0.65), 0.55, glow(f'obink{col}', fg), rz=0 if s_ < 0 else math.pi, font=BRUSH)
        prim('sph', f'{prefix}{i}_bulb', (xo, y - 0.5, z + h / 2 + 0.15), (0.07, 0.07, 0.07), glow('bulb', BULB), coll=NOINK, seg=8)

def wall_clock(name, loc, side, spec, r=0.3):
    """round wall clock facing the street; spec = (h, m0, m1, f0, f1): minute hand sweeps m0 -> m1 between frames f0..f1"""
    h, m0, m1, f0, f1 = spec
    rz = facing(side)
    root = empty(name, loc); root.rotation_euler = (0, 0, rz)
    prim('cyl', name + '_rim', (0, 0.0, 0), (r * 1.08, r * 1.08, 0.03), toon('clkrim', hx('2a2420')), parent=root, seg=24, rot=(math.radians(90), 0, 0))
    prim('cyl', name + '_face', (0, -0.035, 0), (r, r, 0.01), toon('clkface', hx('f4eedf'), lit=0.9), parent=root, seg=24, rot=(math.radians(90), 0, 0))
    for k in range(12):
        a = k * math.pi / 6; L = 0.05 if k % 3 else 0.08
        o = prim('box', f'{name}_tk{k}', (math.sin(a) * r * 0.85, -0.05, math.cos(a) * r * 0.85), (0.012, 0.004, L / 2), toon('clkrim', hx('2a2420')), parent=root)
        o.rotation_euler = (0, a, 0)
    M = f'({m0}+({m1}-{m0})*min(max((frame-{f0})/{f1 - f0},0),1))'
    for nm, ln, w, expr in (('min', 0.82, 0.014, f'2*pi*{M}/60'), ('hr', 0.52, 0.022, f'2*pi*({h}+{M}/60)/12')):
        pv = empty(f'{name}_{nm}pv', (0, -0.05 if nm == 'min' else -0.045, 0), parent=root)
        prim('box', f'{name}_{nm}', (0, 0, r * ln / 2), (w, 0.004, r * ln / 2), toon('clkhand', hx('1a1612')), parent=pv)
        drv(pv, 'rotation_euler', 1, expr)
    return root

def set_down(g, f0, f1, lift=0.22, slide=(0, 0)):
    """animate a pint (or anything) being set down: comes in raised and offset, lands at its rest place at f1"""
    x, y, z = g.location
    g.location = (x + slide[0], y + slide[1], z + lift); g.keyframe_insert('location', frame=f0)
    g.location = (x, y, z + 0.02); g.keyframe_insert('location', frame=f1 - 4)
    g.location = (x, y, z); g.keyframe_insert('location', frame=f1)

def taxi(name, loc, rz=0.0):
    """HK urban taxi (red body, silver roof, roof sign), 4.7 x 1.7 x 1.5 m, nose along +y before rz"""
    root = empty(name, loc); root.rotation_euler = (0, 0, rz)
    R_ = toon('taxired', hx('c0262a'), lit=0.2); S_ = toon('taxisilver', hx('c9ccd2'), lit=0.2); G_ = toon('taxiglass', hx('2c3440'))
    boxes_obj(name + '_b', [(0, 0, 0.62, 1.7, 4.7, 0.62, 0), (0, 1.55, 0.97, 1.66, 1.5, 0.1, 0), (0, -0.35, 1.18, 1.56, 2.35, 0.5, 1),
                            (0, -0.38, 1.47, 1.52, 2.05, 0.08, 2), (0, -0.25, 1.63, 0.62, 0.2, 0.24, 3)],
              [R_, G_, S_, toon('taxisign', hx('f4eedf'), lit=0.8)]).parent = root
    for ax in (1.45, -1.45):
        for sg in (1, -1):
            prim('cyl', f'{name}_w{ax}{sg}', (sg * 0.74, ax, 0.33), (0.33, 0.33, 0.11), toon('tyre', hx('1e1e22')), parent=root, seg=12, rot=(0, math.radians(90), 0))
    for sg in (1, -1):
        prim('box', f'{name}_hl{sg}', (sg * 0.6, 2.36, 0.72), (0.17, 0.02, 0.07), glow('headlamp', (1.0, 0.95, 0.85)), coll=NOINK, parent=root)
        prim('box', f'{name}_tl{sg}', (sg * 0.62, -2.36, 0.78), (0.15, 0.02, 0.08), glow('taillamp', (0.9, 0.15, 0.1)), coll=NOINK, parent=root)
    t = text(name + '_txt', 'TAXI', (0, -0.36, 1.63), 0.14, glow('taxiink', (0.75, 0.1, 0.1)), rot=(math.radians(90), 0, math.radians(180)))
    t.parent = root
    return root

def tram(name, loc, rz=0.0, ad=None):
    """Hong Kong double-deck tram (green, cream band, two rows of windows, trolley pole), 12 x 2.4 x 4.5 m, along y"""
    root = empty(name, loc); root.rotation_euler = (0, 0, rz)
    G_ = toon('tramgreen', hx('1f6b3c'), lit=0.2); C_ = toon('tramcream', hx('efe4c8'), lit=0.3); W_ = toon('tramwin', hx('3a4656'))
    WL = glow('tramwinlit', (0.95, 0.85, 0.6))
    bx = [(0, 0, 1.25, 2.4, 12, 2.1, 0), (0, 0, 2.35, 2.42, 12.02, 0.25, 1), (0, 0, 3.45, 2.4, 12, 1.95, 0), (0, 0, 4.48, 2.2, 11.6, 0.14, 1),
          (0, 0, 0.18, 2.3, 11.8, 0.3, 3)]
    for z_ in (1.6, 3.55):
        for yi in range(8):
            for sg in (1, -1): bx.append((sg * 1.21, -4.4 + yi * 1.26, z_, 0.03, 0.95, 0.8, 2))
        bx.append((0, 6.01, z_, 1.8, 0.03, 0.8, 2))      # front windows
    bx.append((0, 6.02, 4.15, 1.4, 0.03, 0.32, 4))          # destination blind
    boxes_obj(name + '_b', bx, [G_, C_, WL, toon('tramdark', hx('2a2c2e')), toon('blind', hx('1e1e22'))]).parent = root
    text(name + '_dest', '西環 Western Market', (0, 6.06, 4.15), 0.15, glow('blindink', (0.95, 0.9, 0.75)), rot=(math.radians(90), 0, math.radians(180))).parent = root
    o = prim('cyl', name + '_pole', (0, -2.0, 5.3), (0.03, 0.03, 1.6), toon('steelt', hx('3a3a40')), parent=root, seg=6)
    o.rotation_euler = (math.radians(-55), 0, 0)
    prim('box', name + '_hl', (0, 6.03, 0.7), (0.25, 0.02, 0.1), glow('headlamp', (1.0, 0.95, 0.85)), coll=NOINK, parent=root)
    return root

def mtr_exit(name, loc, label, rz=0.0):
    """free-standing station exit sign: dark panel, white 'Exit 出口' and the exit letter-number (plain text, no logo)"""
    root = empty(name, loc); root.rotation_euler = (0, 0, rz)
    prim('cyl', name + '_post', (0, 0, 1.3), (0.06, 0.06, 1.3), toon('steelt', hx('3a3a40')), parent=root, seg=8)
    boxes_obj(name + '_p', [(0, 0, 2.75, 1.25, 0.12, 0.62, 0), (0.36, -0.065, 2.75, 0.5, 0.01, 0.5, 1)],
              [toon('exitpanel', hx('2b2f3a'), lit=0.2), toon('exitbox', hx('f4eedf'), lit=0.9)]).parent = root
    text(name + '_l', label, (0.36, -0.075, 2.75), 0.34, glow('exitlab', (0.12, 0.12, 0.16)), rot=(math.radians(90), 0, 0)).parent = root
    text(name + '_e', '出口\nExit', (-0.24, -0.075, 2.75), 0.17, glow('exitink', (0.95, 0.95, 0.92)), rot=(math.radians(90), 0, 0)).parent = root
    return root

def street_sign(name, loc, en, zh, rz=0.0, w=1.15):
    """Hong Kong street name plate: white plate, black edge, English over Chinese, on a post"""
    root = empty(name, loc); root.rotation_euler = (0, 0, rz)
    prim('cyl', name + '_post', (0, 0.06, 1.2), (0.04, 0.04, 1.2), toon('steelt', hx('3a3a40')), parent=root, seg=8)
    k_ = w / 1.15; zc = 2.35 + 0.25 * k_       # plate and lettering scale with the plate width
    boxes_obj(name + '_pl', [(0, 0.02, zc, w + 0.06, 0.03, 0.56 * k_, 0), (0, 0, zc, w, 0.03, 0.5 * k_, 1)],
              [toon('plateedge', hx('1a1a1e')), toon('platewhite', hx('f6f4ee'), lit=0.95)]).parent = root
    prim('cyl', name + '_post2', (0, 0.06, zc), (0.04, 0.04, 0.3 * k_), toon('steelt', hx('3a3a40')), parent=root, seg=8)
    for s_ in (-1, 1):
        rot = (math.radians(90), 0, 0 if s_ < 0 else math.pi); yy = -0.02 if s_ < 0 else 0.04
        text(name + f'_en{s_}', en, (0, yy, zc + 0.1 * k_), 0.15 * k_, glow('plateink', (0.06, 0.06, 0.08)), rot=rot).parent = root
        text(name + f'_zh{s_}', zh, (0, yy, zc - 0.11 * k_), 0.17 * k_, glow('plateink', (0.06, 0.06, 0.08)), rot=rot).parent = root
    return root

def walker2(i, xc, x, y0, direction, speed, lo, hi, zf_expr=None, pause=0.0, shadow=True, prefix='w'):
    """Temple Street walker on any street: loops lo..hi; zf_expr(Y) gives the ground height for slopes"""
    rr = random.Random(100 + i)
    p = person(f'{prefix}{i}', rr.choice(P['cloth']), rr.choice(P['pants']), scale=rr.uniform(0.93, 1.05), speed=speed,
               phase=rr.uniform(0, 6), pause=pause, rr=rr, shadow=shadow)
    span = hi - lo; T = p['T']
    Y = f'({lo:.2f}+(({y0 - lo:.2f}+{direction * speed:.3f}*{T})%{span:.2f}))'
    drv(p, 'location', 0, f'{xc + x:.2f}+0.12*sin(frame*0.02+{i})')
    drv(p, 'location', 1, Y)
    if zf_expr:
        fc = p.animation_data.drivers.find('location', index=2); fc.driver.expression = f'({fc.driver.expression})+{zf_expr(Y)}'
    p.rotation_euler = (0, 0, 0 if direction > 0 else math.pi)
    if rr.random() < 0.15: phone(f'{prefix}{i}')
    return p

def mark(cams):
    for f, c in cams:
        mk = sc.timeline_markers.new(c.name, frame=f); mk.camera = c
    sc.camera = cams[0][1]

def finish():
    global acc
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
        if ob.type in ('MESH', 'FONT'):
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
    
    out = sys.argv[sys.argv.index('--') + 1]
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('SAVED', out, len(bpy.data.objects), 'objects')
