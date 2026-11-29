# Peak Circle Walk (HK Unlocked, Blender 4.2): Peak Tram vs bus 15, the flat path, Lugard Road ledge, Harlech Road trees, the lookout
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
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

# ---------------- world: warm mall daylight backdrop ----------------
w = bpy.data.worlds.new('day'); sc.world = w; w.use_nodes = True
bgn = w.node_tree.nodes['Background']; bgn.inputs['Color'].default_value = (0.93, 0.90, 0.84, 1); bgn.inputs['Strength'].default_value = 1.0
# ---------------- materials ----------------
LIGHT = Vector((0.45, -0.55, 0.70)).normalized()
BULB = (1.0, 0.851, 0.627)          # #FFD9A0 warm bare bulb
_mats = {}
POOL_IMG = bpy.data.images.new('pools', 880, 1540, alpha=False, float_buffer=True)   # baked at the end, looked up by every toon + ground material
def pool_lookup(n, g):
    mp = n.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Location'].default_value = (44.0 / 88.0, 24.0 / 154.0, 0)
    mp.inputs['Scale'].default_value = (1 / 88.0, 1 / 154.0, 1)
    im = n.nodes.new('ShaderNodeTexImage'); im.image = POOL_IMG; im.interpolation = 'Linear'; im.extension = 'EXTEND'
    n.links.new(g.outputs['Position'], mp.inputs['Vector']); n.links.new(mp.outputs['Vector'], im.inputs['Vector'])
    return im.outputs['Color']

def night_tint(n, lit):
    """day: even warm mall light (no night blues, no neon)"""
    rgb = n.nodes.new('ShaderNodeRGB')
    rgb.outputs[0].default_value = tuple(c + (1 - c) * lit for c in (1.03, 1.0, 0.93)) + (1,)
    return rgb.outputs[0]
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


GROUND = bpy.data.collections.new('Ground'); sc.collection.children.link(GROUND)
def contact_shadow(name, parent, rx=0.42, ry=0.32, z=0.012, loc=(0, 0, 0)):
    return prim('cyl', name, (loc[0], loc[1], z), (rx, ry, 0.002), toon('shadow', hx('b8ad9c'), mottle=0.02), coll=GROUND, seg=16, parent=parent)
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



# =====================================================================================
# SET: S1 Peak Tram on its steep track + bus 15 on the hairpin road (x 0) · S2 flat paved path (x 40)
#      S3 Lugard Road ledge over the harbour skyline (x 80) · S4 Harlech Road tree tunnel (x 120)
#      S5 lookout: packed at sunset, wiped to an empty clear morning (x 160)
# plate frames 0..590 at 30 fps = video time: S1 0-131, S2 132-243, S3 244-347, S4 348-495, S5 496-590
# =====================================================================================
sc.frame_end = 590
H90 = math.radians(90)
F2, F3, F4, F5 = 132, 244, 348, 496
WF0, WN = 556, 14                     # S5 wipe: sunset -> morning, frames 556-570 (on "Go on a clear morning")

def kv(ob, path, keys, interp='BEZIER'):
    for f, v in keys:
        setattr(ob, path, v); ob.keyframe_insert(path, frame=f)
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = interp

def wipe_fac(n):
    """1 on the morning side of the S5 wipe (screen x < W), 0 on the sunset side; soft 3 % edge"""
    tc = n.nodes.new('ShaderNodeTexCoord'); sp = n.nodes.new('ShaderNodeSeparateXYZ'); n.links.new(tc.outputs['Window'], sp.inputs[0])
    v = n.nodes.new('ShaderNodeValue')
    d = v.outputs[0].driver_add('default_value'); d.driver.type = 'SCRIPTED'
    u = f'min(1,max(0,(frame-{WF0})/{WN}))'
    d.driver.expression = f'-0.06+1.12*({u})*({u})*(3-2*({u}))'
    s = n.nodes.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; n.links.new(v.outputs[0], s.inputs[0]); n.links.new(sp.outputs['X'], s.inputs[1])
    m = n.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.inputs[1].default_value = 30; n.links.new(s.outputs[0], m.inputs[0])
    a = n.nodes.new('ShaderNodeMath'); a.operation = 'ADD'; a.inputs[1].default_value = 0.5; a.use_clamp = True; n.links.new(m.outputs[0], a.inputs[0])
    return a.outputs[0]

HAZE = hx('dfe8ee'); HAZE_SUN = hx('f3b98e'); HAZE_MORN = hx('e3eef5')
def mat(name, col, colm=None, bands=(0.66, 0.84, 1.0), mottle=0.07, haze=(60, 330, 0.42), hz=None, hzm=None, flat=False):
    """toon fill like toon(), plus distance haze (aerial perspective) and, for the S5 sets, a sunset->morning wipe (colm)"""
    if name in _mats: return _mats[name]
    mt = bpy.data.materials.new(name); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear()
    g = n.nodes.new('ShaderNodeNewGeometry'); dv = n.nodes.new('ShaderNodeVectorMath'); dv.operation = 'DOT_PRODUCT'; dv.inputs[1].default_value = LIGHT
    nz = n.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 3
    tco = n.nodes.new('ShaderNodeTexCoord')
    sub = n.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = 0.5
    mul = n.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = mottle * 2
    add = n.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    n.links.new(g.outputs['Normal'], dv.inputs[0]); n.links.new(tco.outputs['Object'], nz.inputs['Vector'])
    n.links.new(nz.outputs['Fac'], sub.inputs[0]); n.links.new(sub.outputs[0], mul.inputs[0])
    n.links.new(dv.outputs['Value'], add.inputs[0]); n.links.new(mul.outputs[0], add.inputs[1])
    if flat: add.inputs[0].default_value = 1.0; n.links.remove(add.inputs[0].links[0])
    def ramp(cl):
        rp = n.nodes.new('ShaderNodeValToRGB'); r = rp.color_ramp; r.interpolation = 'CONSTANT'
        c = lambda k: tuple(min(1, cl[i] * k) for i in range(3)) + (1,)
        r.elements[0].position = 0.0; r.elements[0].color = c(bands[0]); r.elements[1].position = 0.18; r.elements[1].color = c(bands[1])
        r.elements.new(0.52).color = c(bands[2]); n.links.new(add.outputs[0], rp.inputs['Fac']); return rp.outputs['Color']
    out = ramp(col); hcol = None
    fac = wipe_fac(n) if colm else None
    if colm:
        mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; n.links.new(fac, mx.inputs['Factor'])
        n.links.new(out, mx.inputs['A']); n.links.new(ramp(colm), mx.inputs['B']); out = mx.outputs['Result']
    if haze:
        cd = n.nodes.new('ShaderNodeCameraData')
        mr = n.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = haze[0]; mr.inputs['From Max'].default_value = haze[1]
        mr.inputs['To Max'].default_value = haze[2]; n.links.new(cd.outputs['View Distance'], mr.inputs['Value'])
        hc = n.nodes.new('ShaderNodeRGB'); hc.outputs[0].default_value = tuple(hz or HAZE) + (1,); hcol = hc.outputs[0]
        if colm:
            hm = n.nodes.new('ShaderNodeRGB'); hm.outputs[0].default_value = tuple(hzm or HAZE_MORN) + (1,)
            m2 = n.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; n.links.new(fac, m2.inputs['Factor'])
            n.links.new(hcol, m2.inputs['A']); n.links.new(hm.outputs[0], m2.inputs['B']); hcol = m2.outputs['Result']
        m3 = n.nodes.new('ShaderNodeMix'); m3.data_type = 'RGBA'; n.links.new(mr.outputs['Result'], m3.inputs['Factor'])
        n.links.new(out, m3.inputs['A']); n.links.new(hcol, m3.inputs['B']); out = m3.outputs['Result']
    em = n.nodes.new('ShaderNodeEmission'); o = n.nodes.new('ShaderNodeOutputMaterial')
    n.links.new(out, em.inputs['Color']); n.links.new(em.outputs[0], o.inputs['Surface'])
    _mats[name] = mt; return mt

# ---------------- world: day sky gradient; during S5 a sunset gradient that wipes to a clear morning ----------------
wn = w.node_tree; wn.nodes.clear()
wtc = wn.nodes.new('ShaderNodeTexCoord'); wsp = wn.nodes.new('ShaderNodeSeparateXYZ'); wn.links.new(wtc.outputs['Window'], wsp.inputs[0])
def wgrad(cols):
    rp = wn.nodes.new('ShaderNodeValToRGB'); r = rp.color_ramp
    for i, (p, c) in enumerate(cols):
        e = r.elements[i] if i < 2 else r.elements.new(p); e.position = p; e.color = tuple(c) + (1,)
    wn.links.new(wsp.outputs['Y'], rp.inputs['Fac']); return rp.outputs['Color']
DAY = wgrad([(0.0, hx('e6eef0')), (1.0, hx('8fc3e6'))])
SUNSET = wgrad([(0.0, hx('ffc98a')), (0.45, hx('f59a6a')), (1.0, hx('8a6aa8'))])
MORN = wgrad([(0.0, hx('eef4f2')), (1.0, hx('9fd0ef'))])
wf = wipe_fac(wn)
wm = wn.nodes.new('ShaderNodeMix'); wm.data_type = 'RGBA'; wn.links.new(wf, wm.inputs['Factor']); wn.links.new(SUNSET, wm.inputs['A']); wn.links.new(MORN, wm.inputs['B'])
s5 = wn.nodes.new('ShaderNodeValue'); d_ = s5.outputs[0].driver_add('default_value'); d_.driver.type = 'SCRIPTED'; d_.driver.expression = f'1 if frame>={F5} else 0'
wm2 = wn.nodes.new('ShaderNodeMix'); wm2.data_type = 'RGBA'; wn.links.new(s5.outputs[0], wm2.inputs['Factor']); wn.links.new(DAY, wm2.inputs['A']); wn.links.new(wm.outputs['Result'], wm2.inputs['B'])
wbg = wn.nodes.new('ShaderNodeBackground'); wo = wn.nodes.new('ShaderNodeOutputWorld')
wn.links.new(wm2.outputs['Result'], wbg.inputs['Color']); wn.links.new(wbg.outputs[0], wo.inputs['Surface'])

# ---------------- shared helpers ----------------
def ob_box(name, loc, size, m, rot=(0, 0, 0), coll=INK, parent=None):
    return prim('box', name, loc, (size[0] / 2, size[1] / 2, size[2] / 2), m, coll=coll, rot=rot, parent=parent)
def prism(name, pts, y0, y1, m, coll=INK):
    """polygon in the x-z plane (list of (x, z)), extruded from y0 to y1"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts]; b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); me.materials.append(m); coll.objects.link(ob); return ob
LEAF = [mat('leaf0', hx('4f8f52')), mat('leaf1', hx('3f7a48')), mat('leaf2', hx('6aa25a')), mat('leaf3', hx('2f6a44'))]
TRUNK = mat('trunk', hx('6a5040'))
def tree(name, x, y, z, s=1.0, rr=None, coll=INK, leaves=LEAF, trunk=TRUNK, sway=0.0):
    rr = rr or R
    root = empty(name, (x, y, z), coll=coll)
    prim('cyl', name + '_tr', (0, 0, 1.2 * s), (0.16 * s, 0.16 * s, 1.2 * s), trunk, coll=coll, seg=7, parent=root)
    for k in range(rr.randint(3, 5)):
        r_ = rr.uniform(0.9, 1.5) * s
        prim('sph', f'{name}_c{k}', (rr.uniform(-0.8, 0.8) * s, rr.uniform(-0.6, 0.6) * s, (2.6 + rr.uniform(0, 1.3)) * s), (r_, r_ * 0.95, r_ * 0.8),
             leaves[rr.randrange(len(leaves))], coll=coll, seg=10, parent=root)
    if sway: drv(root, 'rotation_euler', 1, f'{sway}*sin(frame*0.05+{x * 0.7 + y:.2f})')
    return root
def railing(prefix, x0, y0, x1, y1, z=0.0, h=1.05, step=1.6, m=None, coll=INK):
    m = m or mat('railw', hx('eef0ec'), haze=None)
    L = math.hypot(x1 - x0, y1 - y0); a = math.atan2(y1 - y0, x1 - x0); n_ = max(1, int(L / step))
    for i in range(n_ + 1):
        t = i / n_; ob_box(f'{prefix}_p{i}', (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z + h / 2), (0.07, 0.07, h), m, coll=coll)
    for k, hh in enumerate((h, h * 0.52)):
        ob_box(f'{prefix}_r{k}', ((x0 + x1) / 2, (y0 + y1) / 2, z + hh), (L, 0.06, 0.06), m, rot=(0, 0, a), coll=coll)
def walker(name, x, y, heading, speed, f0, f1, hair='cap', cloth=hx('2f8f8a'), coll=INK):
    """our guide: teal top, gold cap, backpack; walks from (x, y) along heading (0 = +y, pi = -y) during f0-f1"""
    p = person(name, cloth, hx('34374a'), speed=speed, hair=hair, top='tee', bag='back', face=False, rr=random.Random(5), coll=coll)
    if hair == 'cap':
        for o_ in p.children_recursive:
            if o_.name.endswith(('_cap', '_brim')): o_.data.materials[0] = toon('capgold', hx('e2b54a'), lit=0.2)
    p.rotation_euler = (0, 0, heading); dx, dy = -math.sin(heading), math.cos(heading)
    drv(p, 'location', 0, f'{x}+{dx * speed:.3f}*max(0,frame-{f0})/30'); drv(p, 'location', 1, f'{y}+{dy * speed:.3f}*max(0,frame-{f0})/30')
    return p

# ---------------- S1: red Peak Tram crawling up its steep track · Citybus 15 double-decker climbing the hairpin road ----------------
SLOPE = math.radians(32); TX, TZ = 5.0, 10.8            # tram centre at frame 0 (y 2): screen ~ (760, 840) from the wide camera
def on_track(s): return (TX + s * math.cos(SLOPE), TZ + s * math.sin(SLOPE))
HILL = mat('hill', hx('5f9a5a'), mottle=0.1); HILL2 = mat('hill2', hx('4b8450'), mottle=0.1)
xa, za = on_track(-30); xb, zb = on_track(22)
prism('hill1', [(xa, za - 0.7), (xb, zb - 0.7), (xb, -40), (xa, -40)], 2.8, 14, HILL)
prism('hill_far', [(-40, 14), (-20, 19), (-6, 22), (10, 26), (40, 30), (40, 0), (-40, 0)], 60, 70, mat('hillfar', hx('8db58a'), mottle=0.05))
BED = mat('trackbed', hx('8d877c')); RAIL = mat('rail', hx('4a4644'))
ob_box('track_bed', (TX + (-4) * math.cos(SLOPE), 2.0, TZ + (-4) * math.sin(SLOPE) - 1.75), (52, 3.0, 0.6), BED, rot=(0, -SLOPE, 0))
for k_, yy in enumerate((1.3, 2.7)):
    ob_box(f'rail{k_}', (TX + (-4) * math.cos(SLOPE), yy, TZ + (-4) * math.sin(SLOPE) - 1.38), (52, 0.12, 0.16), RAIL, rot=(0, -SLOPE, 0))
for i in range(-14, 12):
    xs, zs = on_track(i * 1.5); ob_box(f'sleeper{i}', (xs, 2.0, zs - 1.48), (0.35, 3.2, 0.12), mat('sleeper', hx('6a5a4a')), rot=(0, -SLOPE, 0))
# tram car: red body, cream roof band, big windows, parallelogram ends (the car leans with the slope)
TRAM = empty('tram', (TX, 2.0, TZ)); TRAM.rotation_euler = (0, -SLOPE, 0)
TRED = mat('tramred', hx('c8302a'), haze=None); TCREAM = mat('tramcream', hx('f1e6cc'), haze=None); TWIN = mat('tramwin', hx('3e4a5c'), haze=None)
ob_box('tram_body', (0, 0, 0), (9.0, 2.6, 2.6), TRED, parent=TRAM)
ob_box('tram_roof', (0, 0, 1.5), (9.0, 2.5, 0.4), TCREAM, parent=TRAM)
ob_box('tram_skirt', (0, 0, -1.25), (8.6, 2.4, 0.3), mat('tramdark', hx('5a2420')), parent=TRAM)
for i in range(6):
    ob_box(f'tram_win{i}', (-3.6 + i * 1.44, -1.32, 0.35), (1.1, 0.05, 1.0), TWIN, parent=TRAM)
for xb_ in (-2.6, 2.6):
    ob_box(f'tram_bogie{xb_}', (xb_, 0, -1.55), (2.0, 2.0, 0.4), mat('bogie', hx('3a3434')), parent=TRAM)
    for xw_ in (-0.6, 0.6): prim('cyl', f'tram_wh{xb_}{xw_}', (xb_ + xw_, -1.05, -1.6), (0.36, 0.36, 0.08), mat('bogie', hx('3a3434')), rot=(H90, 0, 0), seg=12, parent=TRAM)
for s_ in (-1, 1):
    ob_box(f'tram_end{s_}', (s_ * 4.55, 0, 0.4), (0.06, 2.3, 1.5), TWIN, parent=TRAM)
    prim('sph', f'tram_lamp{s_}', (s_ * 4.56, -0.7, -0.75), (0.08, 0.16, 0.16), mat('tlamp', hx('fff2c8'), haze=None, flat=True), seg=8, parent=TRAM)
ob_box('tram_stripe', (0, -1.33, -0.55), (8.9, 0.04, 0.16), TCREAM, parent=TRAM)
drv(TRAM, 'location', 0, f'{TX}+{math.cos(SLOPE):.4f}*0.55*frame/30'); drv(TRAM, 'location', 2, f'{TZ}+{math.sin(SLOPE):.4f}*0.55*frame/30')
# trees along the top of the cutting, behind the track, and bushes on the bank below it
for i in range(16):
    xs, zs = on_track(-22 + i * 2.9 + R.uniform(-0.6, 0.6)); tree(f'tt{i}', xs, R.uniform(5.5, 9), zs - 0.5, s=R.uniform(1.0, 1.5), rr=random.Random(i), sway=0.01)
for i in range(14):
    xs, zs = on_track(-24 + i * 3.4); prim('sph', f'bush{i}', (xs + R.uniform(-1, 1), R.uniform(0.5, 1.2), zs - R.uniform(3.6, 8)), (R.uniform(1.0, 1.8),) * 2 + (1.0,), LEAF[i % 4], seg=10)
for i in range(10):
    tree(f'tfar{i}', -22 + i * 5 + R.uniform(-1, 1), R.uniform(30, 50), 12 + i * 1.3, s=1.8, rr=random.Random(50 + i))
# Peak Road: Citybus 15 climbing in the foreground, a hairpin bend at the right with a chevron sign
RSL = math.radians(8.5); RX0, RZ0 = 0.0, 2.4           # road surface centre at x 0 (y -6)
def on_road(x): return RZ0 + (x - RX0) * math.tan(RSL)
ROAD = mat('road', hx('77737a')); KERB = mat('kerb', hx('d8d2c6')); WALLS = mat('stonewall', hx('a69a88'), mottle=0.12)
ob_box('road', (RX0, -6.0, RZ0 - 0.25), (40 / math.cos(RSL), 7.0, 0.5), ROAD, rot=(0, -RSL, 0), coll=GROUND)
ob_box('road_kerb', (RX0, -2.45, RZ0 + 0.05), (40 / math.cos(RSL), 0.25, 0.3), KERB, rot=(0, -RSL, 0))
ob_box('road_wall', (RX0, -9.4, RZ0 - 6.2), (40 / math.cos(RSL), 0.4, 12), WALLS, rot=(0, -RSL, 0))
for r_ in range(7):           # dressed-stone retaining wall under the road
    for c_ in range(16):
        xs = -16 + c_ * 2.1 + (r_ % 2) * 1.05; zz = on_road(xs) - 0.9 - r_ * 1.05
        ob_box(f'stone{r_}_{c_}', (xs, -9.65, zz), (1.95, 0.1, 0.95), mat(f'stone{(r_ + c_) % 3}', [hx('b3a692'), hx('a89a86'), hx('bdb09c')][(r_ + c_) % 3], mottle=0.1))
for i in range(26):          # creepers on the wall face
    xs = R.uniform(-15, 15); prim('sph', f'ivy{i}', (xs, -9.75, on_road(xs) - R.uniform(1.2, 7.5)), (R.uniform(0.6, 1.3), 0.3, R.uniform(0.5, 1.0)), LEAF[i % 4], seg=8)
for i in range(12):
    prim('sph', f'fgbush{i}', (-12 + i * 2.3 + R.uniform(-0.5, 0.5), -10.6, on_road(-12 + i * 2.3) - 8.2 + R.uniform(0, 1.2)), (R.uniform(1.4, 2.0), 0.9, R.uniform(1.1, 1.6)), LEAF[i % 4], seg=10)
for i in range(9):
    xs = -13 + i * 3.2; ob_box(f'barrier{i}', (xs, -9.3, on_road(xs) + 0.45), (0.12, 0.12, 0.9), KERB)
ob_box('barrier_rail', (RX0, -9.3, RZ0 + 0.8), (40 / math.cos(RSL), 0.1, 0.2), KERB, rot=(0, -RSL, 0))
# hairpin bend: the road curls back behind on the right (a curved kerb + yellow chevrons)
for k in range(9):
    a = -H90 + k * math.pi / 8; cx, cy = 10.8 + 3.2 * math.cos(a), -4.0 + 3.2 * math.sin(a)
    ob_box(f'bend{k}', (cx, cy, on_road(10.8) + 0.3), (0.9, 0.25, 0.35), KERB, rot=(0, 0, a + H90))
SIGNY = mat('signy', hx('f2c230'), haze=None); SIGNK = mat('signk', hx('2a2626'), haze=None)
ob_box('chev_post', (9.4, -3.2, on_road(9.4) + 1.0), (0.12, 0.12, 2.0), KERB)
ob_box('chev', (9.4, -3.3, on_road(9.4) + 2.2), (1.6, 0.08, 0.7), SIGNY)
for k in range(3):
    for s_ in (-1, 1):
        ob_box(f'chev{k}{s_}', (9.0 + k * 0.4 + s_ * 0.0, -3.36, on_road(9.4) + 2.2 + s_ * 0.13), (0.34, 0.03, 0.09), SIGNK, rot=(0, s_ * 0.8, 0))
# the bus (yellow / red-band double-decker, route 15 on the blind), climbing faster than the tram and overtaking it
BUS = empty('bus', (-8.5, -5.0, on_road(-8.5))); BUS.rotation_euler = (0, -RSL, 0)
BY = mat('busyel', hx('f2c230'), haze=None); BR = mat('busred', hx('d9442e'), haze=None); BW = mat('buswin', hx('34404e'), haze=None)
ob_box('bus_body', (0, 0, 2.35), (11.2, 2.5, 3.9), BY, parent=BUS)
ob_box('bus_roof', (0, 0, 4.4), (11.0, 2.4, 0.2), mat('busroof', hx('f6e6b0'), haze=None), parent=BUS)
ob_box('bus_band', (0, -1.27, 1.0), (11.2, 0.04, 0.45), BR, parent=BUS)
for deck, zc in ((0, 1.95), (1, 3.55)):
    for i in range(5):
        ob_box(f'bus_w{deck}{i}', (-4.2 + i * 1.95, -1.27, zc), (1.6, 0.04, 0.95), BW, parent=BUS)
ob_box('bus_front', (5.62, 0, 2.6), (0.05, 2.3, 3.0), BW, parent=BUS)
ob_box('bus_blind', (5.64, 0, 4.0), (0.04, 1.9, 0.5), mat('blind', hx('2a2626'), haze=None), parent=BUS)
text('bus_no', '15', (4.2, -1.30, 4.02), 0.44, mat('blindtxt', hx('ffb43a'), haze=None)).parent = BUS
for xw in (-3.6, 3.4):
    prim('cyl', f'bus_wh{xw}', (xw, -1.2, 0.5), (0.55, 0.55, 0.15), SIGNK, rot=(H90, 0, 0), seg=14, parent=BUS)
    prim('cyl', f'bus_hub{xw}', (xw, -1.36, 0.5), (0.22, 0.22, 0.02), KERB, rot=(H90, 0, 0), seg=10, parent=BUS)
contact_shadow('bus_shd', BUS, rx=5.8, ry=1.5, z=0.05)
BUSV = 3.6
drv(BUS, 'location', 0, f'-8.5+{BUSV * math.cos(RSL):.4f}*frame/30')
drv(BUS, 'location', 2, f'{on_road(-8.5):.3f}+{BUSV * math.sin(RSL):.4f}*frame/30')
# the tram's price stamp: "HK$116 return", thumps on at 1.2 s, struck through in red at 1.45 s (rides with the tram)
STP = empty('tramstamp', (TX - 1.2, -2.2, TZ - 3.8))
drv(STP, 'location', 0, f'{TX - 1.2}+{math.cos(SLOPE):.4f}*0.55*frame/30'); drv(STP, 'location', 2, f'{TZ - 3.8}+{math.sin(SLOPE):.4f}*0.55*frame/30')
CARD = mat('card', hx('fbf6ea'), haze=None, flat=True); CINK = mat('cink', hx('2a2626'), haze=None, flat=True); STRIKE = mat('strike', hx('d42a22'), haze=None, flat=True)
ob_box('tstamp_bg', (0, 0, 0), (5.8, 0.12, 2.3), CARD, parent=STP)
ob_box('tstamp_rim', (0, 0.05, 0), (6.1, 0.08, 2.6), mat('rimred', hx('c8302a'), haze=None, flat=True), parent=STP)
text('tstamp_t', 'HK$116', (0, -0.09, 0.25), 2.3, CINK).parent = STP
text('tstamp_s', 'Peak Tram, return', (0, -0.09, -0.75), 0.75, CINK).parent = STP
SK = ob_box('tstamp_strike', (0, -0.14, 0.15), (5.4, 0.05, 0.22), STRIKE, rot=(0, -0.22, 0), parent=STP)
kv(STP, 'scale', [(0, (0.001,) * 3), (34, (0.001,) * 3), (39, (1.12,) * 3), (43, (0.96,) * 3), (46, (1.0,) * 3), (131, (1.0,) * 3)])
kv(STP, 'rotation_euler', [(34, (0, 0.35, 0)), (41, (0, -0.06, 0)), (46, (0, -0.06, 0))])
kv(SK, 'scale', [(0, (0.001, 0.025, 0.11)), (43, (0.001, 0.025, 0.11)), (49, (2.7, 0.025, 0.11)), (131, (2.7, 0.025, 0.11))])

# ---------------- S2: flat paved path with railings and trees, our walker strolling along (x 40) ----------------
X2 = 600.0
PAVE = mat('pave', hx('cbbfa9'), mottle=0.05); VERGE = mat('verge', hx('6f9a5c'), mottle=0.1)
ob_box('s2_path', (X2, 25, -0.05), (3.0, 80, 0.1), PAVE, coll=GROUND)
for i in range(40):
    ob_box(f's2_joint{i}', (X2, -8 + i * 2.0, 0.003), (3.0, 0.04, 0.004), mat('joint', hx('b3a790')), coll=GROUND)
ob_box('s2_kerbL', (X2 - 1.6, 25, 0.06), (0.2, 80, 0.12), KERB); ob_box('s2_kerbR', (X2 + 1.6, 25, 0.06), (0.2, 80, 0.12), KERB)
railing('s2_rail', X2 - 1.62, -8, X2 - 1.62, 62, step=1.8, m=mat('railgreen', hx('3f6a52'), haze=None))
prism('s2_bank', [(X2 + 1.7, 0), (X2 + 1.7, 0.5), (X2 + 4, 1.4), (X2 + 12, 2.2), (X2 + 12, -1), (X2 + 1.7, -1)], -10, 70, VERGE)
prism('s2_drop', [(X2 - 1.75, -0.02), (X2 - 1.75, -0.5), (X2 - 14, -8), (X2 - 14, -0.5)], -10, 70, mat('drop', hx('5d8a55'), mottle=0.1))
for i in range(18):
    tree(f's2r{i}', X2 + R.uniform(2.6, 6), -6 + i * 4 + R.uniform(-1, 1), R.uniform(0.6, 1.6), s=R.uniform(1.1, 1.5), rr=random.Random(100 + i), sway=0.012)
for i in range(16):
    tree(f's2l{i}', X2 - R.uniform(3.5, 9), -6 + i * 4.5 + R.uniform(-1, 1), R.uniform(-6.5, -3.5), s=R.uniform(1.2, 1.7), rr=random.Random(200 + i), sway=0.01)
for i in range(6):     # old lamp posts along the railing
    yy = -2 + i * 9; ob_box(f's2_lp{i}', (X2 - 1.4, yy, 1.6), (0.1, 0.1, 3.2), mat('lamppost', hx('3a4a44'), haze=None))
    prim('sph', f's2_lamp{i}', (X2 - 1.2, yy, 3.25), (0.16, 0.16, 0.2), toon('lampoff', hx('f3ead2'), lit=0.4), seg=8)
for i in range(2):
    ob_box(f's2_bench{i}', (X2 + 1.25, 10 + i * 16, 0.45), (0.5, 1.8, 0.08), mat('benchwood', hx('8a6244')))
    ob_box(f's2_benchb{i}', (X2 + 1.45, 10 + i * 16, 0.75), (0.08, 1.8, 0.5), mat('benchwood', hx('8a6244')))
prim('sph', 's2_farhills', (X2 - 60, 200, -20), (90, 12, 30), mat('farhill2', hx('9fb8a4')), seg=16)
W2 = walker('guide2', X2 + 0.25, 1.2, 0.0, 1.25, F2, F3)

# ---------------- skyline: Central + Victoria Harbour + Kowloon, drawn as simple towers (used by S3 and both S5 sets) ----------------
def skyline(prefix, ox, oy, oz, colm=False, sun=False, f0=0):
    rr = random.Random(77)
    def M(nm, c_day, c_sun=None, c_morn=None, **kw):
        if not colm: return mat(f'{prefix}{nm}', c_day, **kw)
        return mat(f'{prefix}{nm}', c_sun or c_day, colm=c_morn or c_day, hz=HAZE_SUN, hzm=HAZE_MORN, **kw)
    TW = [M(f'tw{i}', c, cs, cm) for i, (c, cs, cm) in enumerate([
        (hx('dfe3e6'), hx('f0c8a8'), hx('e6ecf0')), (hx('b9c4cc'), hx('d9a890'), hx('c3d0d8')), (hx('cdd4d0'), hx('e8b898'), hx('d4dedb')),
        (hx('9fb0bc'), hx('c49080'), hx('a9bccb')), (hx('e8e2d6'), hx('f4cfa8'), hx('eee8de'))])]
    GL = M('twglass', hx('7f98ac'), hx('c27e6a'), hx('86a6be'))
    WATER = M('water', hx('5f9fc0'), hx('d88a70'), hx('6fb2d4'), mottle=0.03)
    SHORE = M('shore', hx('a9a9a2'), hx('c99a86'), hx('b3b5ae'))
    KHILL = M('khill', hx('7f9f8c'), hx('a87a78'), hx('8aab98'), mottle=0.04)
    ob_box(prefix + 'base', (ox, oy + 50, oz - 0.5), (320, 110, 1), SHORE, coll=GROUND)
    ob_box(prefix + 'water', (ox, oy + 135, oz - 0.6), (420, 60, 1), WATER, coll=GROUND)
    ob_box(prefix + 'kbase', (ox, oy + 200, oz - 0.5), (420, 70, 1), SHORE, coll=GROUND)
    # Central / Admiralty / Wan Chai: dense, tallest near the waterfront (IFC-like spire, a faceted bank tower)
    for i in range(70):
        x = rr.uniform(-130, 130); y = rr.uniform(10, 95); h = rr.uniform(6, 18) * (1 + 0.8 * (y / 95))
        w_ = rr.uniform(6, 13); d_ = rr.uniform(6, 13)
        ob_box(f'{prefix}c{i}', (ox + x, oy + y, oz + h / 2), (w_, d_, h), TW[i % 5] if i % 3 else GL)
    ob_box(prefix + 'ifc', (ox - 18, oy + 100, oz + 24), (9, 9, 48), GL)
    ob_box(prefix + 'ifc_top', (ox - 18, oy + 100, oz + 50), (6, 6, 4), TW[0])
    prim('cone', prefix + 'boc', (ox + 22, oy + 92, oz + 21), (6, 6, 21), TW[1], seg=4, rot=(0, 0, 0.4))
    ob_box(prefix + 'cp', (ox + 48, oy + 98, oz + 17), (8, 8, 34), TW[4])
    prim('cone', prefix + 'cp_top', (ox + 48, oy + 98, oz + 36.5), (4, 4, 3), TW[4], seg=4)
    # Kowloon side: ICC tower on the left, a lower band of blocks, Lion Rock ridge behind in the haze
    ob_box(prefix + 'icc', (ox - 70, oy + 205, oz + 26), (10, 10, 52), GL)
    for i in range(40):
        x = rr.uniform(-170, 170); h = rr.uniform(6, 16)
        ob_box(f'{prefix}k{i}', (ox + x, oy + rr.uniform(180, 225), oz + h / 2), (rr.uniform(7, 14), 8, h), TW[(i + 2) % 5])
    prism(prefix + 'ridge', [(ox - 220, oz), (ox - 150, oz + 38), (ox - 60, oz + 52), (ox + 10, oz + 44), (ox + 40, oz + 60), (ox + 90, oz + 47), (ox + 220, oz + 34), (ox + 220, oz)], oy + 255, oy + 262, KHILL)
    # Star Ferry: green hull, white deck, crossing the harbour
    FB = empty(prefix + 'ferry', (ox - 40, oy + 130, oz + 0.2))
    ob_box(prefix + 'ferry_hull', (0, 0, 0.9), (20, 7, 2.2), M('ferryg', hx('3f7a5c'), hx('6a6a50'), hx('3f8a62')), parent=FB)
    ob_box(prefix + 'ferry_deck', (0, 0, 2.6), (13, 5.4, 1.8), M('ferryw', hx('f4f1ea'), hx('f6d2b4'), hx('f6f4ee')), parent=FB)
    ob_box(prefix + 'ferry_roof', (0, 0, 3.7), (14, 6, 0.4), M('ferryg', hx('3f7a5c')), parent=FB)
    drv(FB, 'location', 0, f'{ox - 55}+0.3*(frame-{f0})')
    ob_box(prefix + 'wake', (-14, 0, 0.05), (14, 2.4, 0.1), M('wake', hx('e9f2f5'), hx('f6c8a8'), hx('eef6f8'), flat=True), coll=NOINK, parent=FB)
    if sun:
        SUNM = mat(prefix + 'sunm', hx('ffe08a'), colm=hx('bfe0f4'), haze=None, flat=True)
        prim('sph', prefix + 'sun', (ox + 95, oy + 275, oz + 40), (13, 2, 13), SUNM, coll=NOINK, seg=24)

# ---------------- S3: Lugard Road, the cantilevered ledge, harbour skyline below (x 80) ----------------
X3 = 1200.0
LEDGE = mat('ledge', hx('d8cdb8'), mottle=0.05); CONC = mat('concrete', hx('b8ad9a'))
for i in range(22):           # the ledge deck, curving gently left as it hugs the hill
    y0 = -6 + i * 2.2; cx = X3 - 0.006 * (y0 + 6) ** 2 / 2; a = -math.atan(0.006 * (y0 + 6))
    ob_box(f'l_deck{i}', (cx, y0 + 1.1, -0.1), (2.6, 2.25, 0.25), LEDGE, rot=(0, 0, a), coll=GROUND)
    ob_box(f'l_edge{i}', (cx - 1.35, y0 + 1.1, -0.35), (0.25, 2.25, 0.6), CONC, rot=(0, 0, a))
    ob_box(f'l_brk{i}', (cx - 0.9, y0 + 1.1, -1.6), (0.25, 0.3, 2.6), CONC, rot=(0.0, -0.55, a))
    ob_box(f'l_post{i}', (cx - 1.32, y0, 0.55), (0.08, 0.08, 1.1), mat('railw', hx('eef0ec'), haze=None))
    ob_box(f'l_rail{i}', (cx - 1.32, y0 + 1.1, 1.08), (0.07, 2.3, 0.07), mat('railw', hx('eef0ec'), haze=None), rot=(0, 0, a))
    ob_box(f'l_rail2{i}', (cx - 1.32, y0 + 1.1, 0.6), (0.06, 2.3, 0.06), mat('railw', hx('eef0ec'), haze=None), rot=(0, 0, a))
prism('l_hill', [(X3 + 1.3, -0.2), (X3 + 1.3, 0.8), (X3 + 4, 3), (X3 + 12, 8), (X3 + 12, -3), (X3 + 1.3, -3)], -8, 50, HILL2)
for i in range(20):          # shrubs on the hill face beside the ledge
    prim('sph', f'l_sh{i}', (X3 + R.uniform(1.6, 3.5), -5 + i * 2.6, R.uniform(0.4, 2.2)), (R.uniform(0.8, 1.3), R.uniform(0.9, 1.4), R.uniform(0.7, 1.1)), LEAF[i % 4], seg=10)
for i in range(12):
    tree(f'l_tr{i}', X3 + R.uniform(2.5, 7), -4 + i * 4.2, R.uniform(2.5, 6), s=R.uniform(1.0, 1.4), rr=random.Random(300 + i), sway=0.01)
for i in range(14):           # tree tops below the ledge on the drop side
    tree(f'l_tb{i}', X3 - R.uniform(5, 16), -4 + i * 4, R.uniform(-17, -15), s=R.uniform(1.6, 2.3), rr=random.Random(400 + i))
skyline('a_', X3 - 20, 40, -46, f0=F3)
W3 = walker('guide3', X3 + 0.2, 2.0, 0.0, 0.8, F3, F4)

# ---------------- S4: Harlech Road, a tree tunnel with light flickering through the leaves (x 120) ----------------
X4 = 1800.0
TPATH = mat('tpath', hx('b9ae98'), mottle=0.06)
ob_box('t_path', (X4, 25, -0.05), (3.4, 80, 0.1), TPATH, coll=GROUND)
ob_box('t_vL', (X4 - 3.2, 25, -0.04), (3.0, 80, 0.12), mat('tverge', hx('557f4a'), mottle=0.12), coll=GROUND)
ob_box('t_vR', (X4 + 3.2, 25, -0.04), (3.0, 80, 0.12), mat('tverge', hx('557f4a')), coll=GROUND)
TL = [mat('tleaf0', hx('2f6a44')), mat('tleaf1', hx('3f7a48')), mat('tleaf2', hx('4f8a4e')), mat('tleaf3', hx('27583a'))]
for i in range(14):
    for s_ in (-1, 1):
        y_ = -3 + i * 4 + R.uniform(-0.8, 0.8); x_ = X4 + s_ * R.uniform(2.3, 3.2)
        T_ = empty(f't_tree{i}{s_}', (x_, y_, 0)); T_.rotation_euler = (0, s_ * -0.12, 0)
        prim('cyl', f't_trunk{i}{s_}', (0, 0, 2.6), (0.3, 0.3, 2.6), TRUNK, seg=8, parent=T_)
        for k in range(4):
            r_ = R.uniform(1.4, 2.2)
            prim('sph', f't_can{i}{s_}{k}', (-s_ * R.uniform(0.4, 2.2), R.uniform(-1.2, 1.2), R.uniform(4.6, 6.2)), (r_, r_, r_ * 0.7), TL[(i + k) % 4], seg=10, parent=T_)
        drv(T_, 'rotation_euler', 0, f'0.012*sin(frame*0.06+{i * 1.3 + s_:.2f})')
for i in range(10):            # canopy roof joining over the path, with gaps where the light gets through
    prim('sph', f't_roof{i}', (X4 + R.uniform(-1.0, 1.0), -2 + i * 5.2, 6.6 + R.uniform(-0.3, 0.4)), (2.6, 2.2, 0.9), TL[i % 4], seg=10)
for i in range(18):            # ferns along the verges
    s_ = 1 if i % 2 else -1; prim('sph', f't_fern{i}', (X4 + s_ * R.uniform(1.9, 2.6), -2 + i * 2.8, 0.25), (0.6, 0.9, 0.35), LEAF[i % 4], seg=8)
DAP = glow('dapple', (0.98, 0.93, 0.74), 1.0)
for i in range(46):            # sun dapples on the path: flicker as the leaves move
    x_ = X4 + R.uniform(-1.5, 1.5); y_ = R.uniform(-2, 30); r_ = R.uniform(0.07, 0.2)
    dp = prim('cyl', f't_dap{i}', (x_, y_, 0.012), (r_, r_ * 1.5, 0.003), DAP, coll=NOINK, seg=12)
    ph = R.uniform(0, 6.28); sp_ = R.uniform(0.18, 0.4)
    for ax in (0, 1): drv(dp, 'scale', ax, f'{r_ * (1.5 if ax else 1):.3f}*max(0.05,0.55+0.6*sin(frame*{sp_:.2f}+{ph:.2f}))')
    drv(dp, 'location', 0, f'{x_:.2f}+0.06*sin(frame*0.05+{ph:.2f})')
RAY = glow('ray', (1.0, 0.95, 0.75), 1.0, alpha=0.16)
for i in range(5):             # soft light shafts through the canopy gaps
    y_ = 3 + i * 5.5; ry = prim('plane', f't_ray{i}', (X4 + R.uniform(-0.8, 0.8), y_, 4.0), (0.35, 0.01, 4.2), RAY, coll=NOINK, rot=(H90, 0.25, 0))
    drv(ry, 'scale', 0, f'0.35*(0.7+0.3*sin(frame*0.09+{i}))')
W4 = walker('guide4', X4 - 0.3, 13.0, math.pi, 1.15, F4, F5)

# ---------------- S5: the Lugard Road lookout: packed at an orange sunset, wiped to the same view, empty, on a clear morning (x 160) ----------------
X5 = 2400.0
def M5(nm, c_sun, c_morn, **kw): return mat('s5' + nm, c_sun, colm=c_morn, hz=HAZE_SUN, hzm=HAZE_MORN, **kw)
DECK5 = M5('deck', hx('b98f78'), hx('aaa190'), mottle=0.05)
ob_box('v_deck', (X5, -1.5, -0.1), (18, 9, 0.25), DECK5, coll=GROUND)
for i in range(12): ob_box(f'v_joint{i}', (X5, -5.8 + i * 0.75, 0.03), (18, 0.04, 0.01), M5('joint', hx('9a7462'), hx('948a7a')), coll=GROUND)
ob_box('v_edge', (X5, 3.1, -0.4), (16, 0.3, 0.7), M5('edge', hx('b89a88'), hx('b8ad9a')))
RW5 = M5('rail', hx('f6dcc6'), hx('eef0ec'), haze=None)
for i in range(11):
    ob_box(f'v_post{i}', (X5 - 7.5 + i * 1.5, 3.0, 0.55), (0.08, 0.08, 1.1), RW5)
for k, hh in enumerate((1.08, 0.6)):
    ob_box(f'v_rail{k}', (X5, 3.0, hh), (15.2, 0.07, 0.07), RW5)
LEAF5 = [M5('leaf0', hx('7a7a4a'), hx('4f8f52')), M5('leaf1', hx('6a6a44'), hx('3f7a48')), M5('leaf2', hx('8a804e'), hx('6aa25a'))]
for i in range(9):
    tree(f'v_tb{i}', X5 - 18 + i * 4.5, R.uniform(8, 14), R.uniform(-17, -15), s=R.uniform(1.6, 2.2), rr=random.Random(500 + i), leaves=LEAF5, trunk=M5('trunk', hx('6a4a40'), hx('6a5040')))
for s_ in (-1, 1):
    tree(f'v_side{s_}', X5 + s_ * 7.4, -1.0, 0, s=1.5, rr=random.Random(600 + s_), leaves=LEAF5, trunk=M5('trunk', hx('6a4a40'), hx('6a5040')))
skyline('b_', X5 - 10, 40, -46, colm=True, sun=True, f0=F5)
CROWD = []
for i in range(16):            # the sunset crowd at the railing, phones up
    rr = random.Random(700 + i); row = i // 8
    p = person(f'crowd{i}', rr.choice(P['cloth']), rr.choice(P['pants']), scale=rr.uniform(0.93, 1.05), walk=False, rr=rr, face=False)
    p.location = (X5 - 5.8 + (i % 8) * 1.6 + row * 0.8 + rr.uniform(-0.25, 0.25), 2.3 - row * 1.3 + rr.uniform(-0.2, 0.2), 0); p.rotation_euler = (0, 0, rr.uniform(-0.25, 0.25))
    if i % 3 != 1:          # arm up holding a phone
        sh_ = bpy.data.objects[f'crowd{i}_sh1']; el_ = bpy.data.objects[f'crowd{i}_el1']
        sh_.rotation_euler = (2.5, 0, -0.1); el_.rotation_euler = (0.35, 0, 0)
        prim('box', f'crowd{i}_phone', (0, 0.03, -0.33 * p.scale[0]), (0.035, 0.008, 0.06), glow('phone', (0.85, 0.92, 1.0), 1.0), parent=el_)
    CROWD.append(p)
def cam(name, keys, lens=24, interp='BEZIER'):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_end = 400
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
    tgt = bpy.data.objects.new(name + '_tgt', None); sc.collection.objects.link(tgt)
    con = c.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    for f, pos, look in keys:
        c.location = pos; c.keyframe_insert('location', frame=f)
        tgt.location = look; tgt.keyframe_insert('location', frame=f)
    for ob in (c, tgt):
        for fcu in ob.animation_data.action.fcurves:
            for kp in fcu.keyframe_points: kp.interpolation = interp
    return c

# S1: wide on both, punch-in on the tram at "hype" (0.85 s), punch-in on the bus at "Bus 15" (1.6 s), ease back out wide for "HK$13"
C1 = cam('S1', [(0, (0.0, -30.0, 8.0), (0, 0, 8.0)), (23, (0.2, -29.6, 8.05), (0.2, 0, 8.05)),
                (28, (4.6, -21.0, 9.4), (4.8, 0, 9.0)), (44, (4.8, -20.6, 9.5), (5.0, 0, 9.1)),
                (50, (-0.4, -23.0, 5.4), (-0.2, 0, 5.0)), (82, (0.4, -22.6, 5.5), (0.6, 0, 5.1)),
                (96, (0.6, -28.0, 7.6), (0.8, 0, 7.6)), (131, (0.9, -27.4, 7.8), (1.1, 0, 7.8))], lens=26)
C2 = cam('S2', [(F2, (X2 + 0.7, -4.0, 1.75), (X2 - 0.3, 14, 1.5)), (F3 - 1, (X2 + 0.7, -4.0 + 1.15 * (F3 - F2) / 30, 1.75), (X2 - 0.3, 14 + 1.15 * (F3 - F2) / 30, 1.5))], lens=28, interp='LINEAR')
C3 = cam('S3', [(F3, (X3 + 1.5, -6.0, 3.0), (X3 - 30, 110, -24)), (F4 - 1, (X3 + 1.1, -2.6, 2.8), (X3 - 30, 110, -24.5))], lens=26, interp='LINEAR')
C4 = cam('S4', [(F4, (X4 + 0.2, -1.5, 1.55), (X4, 20, 2.6)), (F5 - 1, (X4 + 0.2, 0.6, 1.6), (X4, 22, 2.7))], lens=24, interp='LINEAR')
C5 = cam('S5', [(F5, (X5 + 0.3, -4.4, 3.4), (X5 + 1.5, 120, -26)), (590, (X5 + 0.3, -3.7, 3.3), (X5 + 1.5, 120, -26.3))], lens=26, interp='LINEAR')
for f, c in ((0, C1), (F2, C2), (F3, C3), (F4, C4), (F5, C5)):
    mk = sc.timeline_markers.new(c.name, frame=f); mk.camera = c
sc.camera = C1
# the crowd leaves as the wipe passes each person (wipe edge W(f) in screen x 0..1)
from bpy_extras.object_utils import world_to_camera_view
sc.frame_set(WF0)
def Wf(f):
    u = min(1, max(0, (f - WF0) / WN)); return -0.06 + 1.12 * u * u * (3 - 2 * u)
for p in CROWD:
    vx = world_to_camera_view(sc, C5, p.matrix_world.translation + Vector((0, 0, 1.2))).x
    fw = next((f for f in range(WF0, WF0 + WN + 1) if Wf(f) >= vx), WF0 + WN)
    s0 = p.scale[0]
    kv(p, 'scale', [(0, (s0,) * 3), (fw, (s0,) * 3), (fw + 1, (0.001,) * 3)], interp='CONSTANT')
sc.frame_set(0)

# --- birds: little flapping flocks so the sky is never still ---
BIRDM = mat('bird', hx('4a4640'), haze=None, flat=True)
def flock(prefix, x0, y0, z0, vx, n=4, seed=0, F=0, vy=0.0):
    rr = random.Random(seed)
    for i in range(n):
        bx, by, bz = x0 + rr.uniform(-2.5, 2.5), y0 + rr.uniform(-2, 2), z0 + rr.uniform(-1.0, 1.0)
        B = empty(f'{prefix}{i}', (bx, by, bz))
        ph = rr.uniform(0, 6.28); k = rr.uniform(0.85, 1.15)
        drv(B, 'location', 0, f'{bx}+{vx * k:.3f}*(frame-{F})/30'); drv(B, 'location', 1, f'{by}+{vy * k:.3f}*(frame-{F})/30')
        drv(B, 'location', 2, f'{bz}+0.25*sin(frame*0.05+{ph:.2f})')
        for side in (-1, 1):
            P = empty(f'{prefix}{i}p{side}', (0, 0, 0), parent=B)
            ob_box(f'{prefix}{i}w{side}', (side * 0.36, 0, 0), (0.75, 0.16, 0.05), BIRDM, parent=P)
            drv(P, 'rotation_euler', 1, f'{-side}*0.55*sin(frame*0.62+{ph:.2f})')
flock('s2_bird', X2 - 7.8, 30, 11.3, 2.2, 5, 1, F2)
flock('s3_bird', X3 - 17.5, 26.9, 7.1, 1.9, 5, 2, F3, 0.5)
flock('s5_bird', X5 - 5.9, 20.4, 8.3, 1.9, 5, 3, F5)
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
# ---- framing check printed in the log: screen position of the key items per shot (key items inside x 60-1020, y 250-1400) ----
from bpy_extras.object_utils import world_to_camera_view
for f, cn, names in ((0, 'S1', ['tram', 'bus', 'tramstamp']), (30, 'S1', ['tram', 'tramstamp', 'bus']), (48, 'S1', ['tramstamp', 'bus', 'tram']),
                     (70, 'S1', ['bus', 'tram', 'tramstamp']), (120, 'S1', ['bus', 'tram', 'tramstamp']),
                     (150, 'S2', ['guide2_head', 'guide2']), (240, 'S2', ['guide2_head']),
                     (260, 'S3', ['guide3_head', 'guide3', 'a_ifc', 'a_ferry', 'a_icc']), (340, 'S3', ['guide3_head', 'a_ifc', 'a_ferry']),
                     (360, 'S4', ['guide4_head', 'guide4']), (490, 'S4', ['guide4_head', 'guide4']),
                     (520, 'S5', ['crowd3_head', 'crowd0_head', 'crowd6_head', 'b_ifc', 'b_sun', 'b_ferry']), (585, 'S5', ['b_ifc', 'b_ferry', 'b_icc'])):
    sc.frame_set(f); cobj = bpy.data.objects[cn]
    for nm in names:
        ob = bpy.data.objects[nm]; v = world_to_camera_view(sc, cobj, ob.matrix_world.translation)
        print(f'FRAME {f} {cn} {nm:12s} x={v.x * 1080:6.0f} y={(1 - v.y) * 1920:6.0f} d={v.z:5.2f}')
for f in (40, 48, 100):
    sc.frame_set(f); stp = bpy.data.objects['tramstamp']; cobj = bpy.data.objects['S1']
    for dx, dz in ((-2.95, 0), (2.95, 0), (0, 1.2), (0, -1.2)):
        p = stp.matrix_world @ Vector((dx, 0, dz)); v = world_to_camera_view(sc, cobj, p)
        print(f'STAMP f{f} edge x={v.x * 1080:6.0f} y={(1 - v.y) * 1920:6.0f}')
print('SAVED')
