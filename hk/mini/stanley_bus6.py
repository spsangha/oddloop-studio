"""HK Unlocked 7 Dec 2026: Stanley by Citybus 6, real 3D miniature (Blender 4.2 Cycles, built from papacafe.py).
blender -b -P hk/mini/stanley_bus6.py -- frames I0 I1      (writes frames/f####.png)
env: ONLY=comma frames, PCT, SAMPLES, MINI_DOF (fstop multiplier), MINI_SAVE=path.blend
Assets: Poly Haven CC0 models/textures in assets/real (boulder_01, namaqualand_boulder_02, rock_moss_set_01, shrub_01-04,
asphalt_02, Tiles043, white_plaster_02, leafy_grass, brown_mud_02). Bus, taxi, terrain, sea, trees, palms, stalls, terminus,
signs and figures are modelled procedurally here; sign textures are PIL text from make_signs_stanley.py.
World layout: coast road (origin), Exchange Square terminus (x+3000), Stanley market + end sign (x+6000)."""
import math, os, sys, random, time
FPS = 24; NF = 582
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ASSET = os.path.join(REPO, 'assets', 'real'); SIGNS = os.path.join(REPO, 'hk', 'mini', 'signs')
def lerp(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def mul(a, s): return tuple(x * s for x in a)
def length(a): return math.sqrt(sum(x * x for x in a))
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- coast road centreline (heading integrates a curvature plan)
# d > 0 = left of travel = sea side (HK drives on the left: our lanes are d = +1.9 / +5.4), d < 0 = hillside
DS = 1.0; ROAD_N = 900
def curv(s):
    if 150 <= s < 260: return math.radians(-75) / 110          # right-hand bend round the headland
    if 360 <= s < 470: return math.radians(55) / 110           # left bend, road drops towards the beach
    if 600 <= s < 700: return math.radians(-30) / 100
    return 0.0
def zroad(s): return 46.0 - 34.0 * ease((s - 260) / 420.0)
RX, RY, RH = [0.0], [0.0], [math.radians(90)]
for i in range(1, ROAD_N + 1):
    s = (i - 0.5) * DS; h = RH[-1] + curv(s) * DS
    RX.append(RX[-1] + math.cos(h) * DS); RY.append(RY[-1] + math.sin(h) * DS); RH.append(h)
def road_at(s):
    s = max(0.0, min(ROAD_N - 1e-3, s)); i = int(s / DS); u = s / DS - i
    x = RX[i] + (RX[i + 1] - RX[i]) * u; y = RY[i] + (RY[i + 1] - RY[i]) * u; h = RH[i] + (RH[i + 1] - RH[i]) * u
    return x, y, zroad(s), h
def road_pt(s, d, up=0.0):
    x, y, z, h = road_at(s); nx, ny = -math.sin(h), math.cos(h)                 # left normal
    return (x + nx * d, y + ny * d, z + up)
def local(s, a, b, c):
    """point a metres ahead, b to the left, c up from road centre at s"""
    x, y, z, h = road_at(s + a); nx, ny = -math.sin(h), math.cos(h)
    return (x + nx * b, y + ny * b, z + c)
HW = 7.6; BUS_D, TAXI_D = 5.2, 1.85
BEACH = (430.0, 640.0)

# ---------------------------------------------------------------- vehicle motion (s along the coast road)
def bus_s(f):
    if f < 106: return 138.0 + 0.36 * f                       # hook: rounding the headland bend (bend starts at s 150)
    if 221 <= f < 283: return 330.0 + 0.40 * (f - 221)         # top deck: the left bend dropping towards Repulse Bay
    if 283 <= f < 376: return 470.0 + 0.34 * (f - 283)         # two prices, beside the beach
    return 120.0
def taxi_s(f): return bus_s(f) + 0.6 + 0.4 * math.sin((f - 283) / 30.0) if 283 <= f < 376 else -999.0

EX = (3000.0, 0.0, 0.0)            # Exchange Square world origin
ST = (6000.0, 0.0, 0.0)            # Stanley world origin
B1 = add(EX, (2.0, -16.0, 0.0))   # Exit B1 pylon
STAND = add(EX, (4.0, 2.0, 0.0))   # bus 6 stand (bus parked along +x)
STOP = add(ST, (6.0, -5.0, 0.0))   # Stanley Village stop flag
def stanley_bus_x(f):              # bus heads -x (kerb on its left), pulls in and stops with its front at the flag, then leaves
    if f >= 463: return ST[0] + 11.5 - 0.26 * (f - 463)
    u = max(0.0, (f - 376) / 72.0); return ST[0] + 11.5 + 46.0 * (1 - min(1.0, u)) ** 2.2
ENDP = add(ST, (-14.0, -5.6, 0.0))  # end sign position (pole base)

# ---------------------------------------------------------------- shots: ('rel', veh, cam(a,b,c)0, 1, tgt0, tgt1, lens0, lens1) | ('abs', P0, P1, T0, T1, L0, L1) | ('abst', P0, P1, veh, tgt_off, L0, L1)
SHOTS = [
    (0,   ('rel', 'bus', (17.0, -6.5, 6.0), (14.5, -7.0, 5.6), (2.0, 0.6, 1.5), (1.0, 0.6, 1.5), 30, 30)),      # A close low 3/4 front, sea behind
    (30,  ('abst', 'bend', 'bend2', 'bus', (3.0, 0.0, 2.0), 30, 34)),                                             # B wide from above the bend
    (62,  ('rel', 'bus', (-15.0, 9.5, 8.5), (-12.0, 10.5, 7.2), (6.0, 0.0, 1.4), (8.0, 0.0, 1.2), 34, 34)),       # C high rear 3/4 over the sea
    (106, ('abs', add(B1, (-1.2, -4.6, 1.75)), add(B1, (0.8, -4.2, 1.9)), add(B1, (0.2, 0.0, 2.2)), add(B1, (0.6, 0.0, 2.3)), 34, 36)),  # Exit B1 pylon, bus behind
    (160, ('abs', add(STAND, (-26.0, -30.0, 15.0)), add(STAND, (-12.0, -32.0, 12.0)), add(STAND, (1.0, 0.0, 2.0)), add(STAND, (2.0, 0.0, 2.2)), 38, 40)),  # terminus wide
    (221, ('rel', 'bus_in', (4.55, 0.25, 3.45), (4.65, 0.2, 3.45), (30.0, 1.5, 1.7), (30.0, 3.0, 1.5), 14, 14)),    # top-deck front seat
    (283, ('rel', 'pair', (16.0, -5.0, 5.5), (12.5, -5.5, 5.8), (-0.5, 3.9, 4.6), (-0.5, 3.9, 4.7), 30, 30)),       # two prices, front 3/4
    (330, ('rel', 'pair', (24.0, -1.5, 2.6), (19.0, -2.0, 3.0), (0.0, 3.5, 4.6), (0.0, 3.5, 4.6), 36, 36)),       # two prices, from the sea side
    (376, ('abs', add(ST, (-30.0, -1.0, 4.0)), add(ST, (-24.0, -1.2, 3.6)), add(ST, (10.0, -1.5, 2.6)), add(ST, (10.0, -1.5, 2.6)), 30, 30)),  # market street wide
    (420, ('abs', add(ST, (-6.0, -7.6, 2.4)), add(ST, (-5.0, -7.4, 2.3)), add(ST, (8.0, -2.5, 2.4)), add(ST, (8.0, -2.8, 2.3)), 36, 36)),     # at the stop
    (463, ('abs', add(ENDP, (0.081, -4.95, 1.92)), add(ENDP, (0.081, -4.78, 1.94)), add(ENDP, (0.081, 0.0, 1.92)), add(ENDP, (0.081, 0.0, 1.94)), 40, 40)),  # end sign
]
CUTS = [s_[0] for s_ in SHOTS]
SCENE_OF = {0: 'coast', 30: 'coast', 62: 'coast', 106: 'board', 160: 'board', 221: 'frontseat', 283: 'prices', 330: 'prices', 376: 'arrive', 420: 'arrive', 463: 'summary'}
def shot_i(f):
    i = 0
    for k, (f0, _) in enumerate(SHOTS):
        if f >= f0: i = k
    return i
def veh_local(name, f, off):
    if name in ('bus', 'bus_in'): return local(bus_s(f), off[0], BUS_D + off[1], off[2])
    if name == 'pair': return local(bus_s(f), off[0], BUS_D + off[1] - 3.4 * 0 - 0.0, off[2]) if True else None
    raise KeyError(name)
def bus_frame(f, off):
    x, y, z, h = road_at(bus_s(f)); nx, ny = -math.sin(h), math.cos(h); fx, fy = math.cos(h), math.sin(h)
    a, b, c = off; return (x + nx * BUS_D + fx * a + nx * b, y + ny * BUS_D + fy * a + ny * b, z + c)
BEND_P = {'bend': None, 'bend2': None}
def cam(f):
    i = shot_i(f); f0 = SHOTS[i][0]; f1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else NF
    u = (f - f0) / max(1, f1 - f0); sp = SHOTS[i][1]
    if sp[0] == 'rel':
        _, v, c0, c1, t0, t1, L0, L1 = sp; c = lerp(c0, c1, u); t = lerp(t0, t1, u)
        if v == 'bus_in': return bus_frame(f, c), bus_frame(f, t), L0 + (L1 - L0) * u
        if v == 'pair': return local(bus_s(f), *c), local(bus_s(f), *t), L0 + (L1 - L0) * u   # pair: offsets from the road centre
        return veh_local('bus', f, c), veh_local('bus', f, t), L0 + (L1 - L0) * u
    if sp[0] == 'abst':
        _, p0, p1, v, toff, L0, L1 = sp
        P = lerp(local(178.0, 0.0, 10.5, 3.2), local(178.0, 0.0, 10.0, 2.6), u)
        return P, veh_local('bus', f, toff), L0 + (L1 - L0) * u
    _, P0, P1, T0, T1, L0, L1 = sp; s_ = ease(u) * 0.5 + u * 0.5
    return lerp(P0, P1, s_), lerp(T0, T1, s_), L0 + (L1 - L0) * s_
def fstop(f, P, T, lens):
    d = length(sub(T, P)); k = float(os.environ.get('MINI_DOF', '1.0'))
    return max(0.06, k * 4.6 * d ** -1.1 * (lens / 40.0) ** 0.5)

if __name__ == '__main__' and 'bpy' not in sys.modules:
    try:
        import bpy  # noqa
    except ImportError:
        for f in (0, 29, 30, 61, 62, 105, 106, 160, 221, 282, 283, 330, 376, 420, 463, 581):
            P, T, L = cam(f); print(f, [round(x, 1) for x in P], [round(x, 1) for x in T], round(L), 'N', round(fstop(f, P, T, L), 2), 'bus_s', round(bus_s(f), 1))
        for s in (0, 150, 260, 360, 470, 600, 700, 899): print('road', s, [round(v, 1) for v in road_at(s)[:3]], round(math.degrees(road_at(s)[3])))
        sys.exit(0)

import bpy, bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix
random.seed(11)
S = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
COL = bpy.context.collection

# ---------------------------------------------------------------- materials (papacafe helpers)
def mat(name, color=(0.8, 0.8, 0.8), rough=0.6, metal=0.0, emit=0.0, ecol=None, coat=0.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*(ecol or color), 1); b.inputs['Emission Strength'].default_value = emit
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.05
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    return m
def img_mat(name, path, emit=0.25, rough=0.55):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = emit; b.inputs['Roughness'].default_value = rough
    return m
def tex_mat(name, folder, scale=1.0, tint=None, rough_map=True):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    L(tc.outputs['Object'], mp.inputs['Vector'])
    fs = sorted(os.listdir(os.path.join(ASSET, 'tex', folder)))
    def pick(*keys):
        for f in fs:
            if any(k in f.lower() for k in keys): return os.path.join(ASSET, 'tex', folder, f)
    c = N.new('ShaderNodeTexImage'); c.image = bpy.data.images.load(pick('diff', 'color')); c.projection = 'BOX'; c.projection_blend = 0.3
    L(mp.outputs['Vector'], c.inputs['Vector']); col = c.outputs['Color']
    if tint:
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        L(col, mx.inputs['A']); mx.inputs['B'].default_value = (*tint, 1); col = mx.outputs['Result']
    L(col, b.inputs['Base Color'])
    r = pick('rough')
    if r and rough_map:
        ri = N.new('ShaderNodeTexImage'); ri.image = bpy.data.images.load(r); ri.image.colorspace_settings.name = 'Non-Color'; ri.projection = 'BOX'
        L(mp.outputs['Vector'], ri.inputs['Vector']); L(ri.outputs['Color'], b.inputs['Roughness'])
    n = pick('nor_gl', 'normalgl')
    if n:
        ni = N.new('ShaderNodeTexImage'); ni.image = bpy.data.images.load(n); ni.image.colorspace_settings.name = 'Non-Color'; ni.projection = 'BOX'
        nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
        L(mp.outputs['Vector'], ni.inputs['Vector']); L(ni.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], b.inputs['Normal'])
    return m
def stripe_mat(name, c1, c2, width=0.5, axis='X'):
    """awning stripes in object space"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs['Vector'])
    mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 1 / (2 * width); L(sp.outputs[axis], mm.inputs[0])
    fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'; L(mm.outputs[0], fr.inputs[0])
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5; L(fr.outputs[0], gt.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(gt.outputs[0], mx.inputs['Factor']); mx.inputs['A'].default_value = (*c1, 1); mx.inputs['B'].default_value = (*c2, 1)
    L(mx.outputs['Result'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.7; b.inputs['Sheen Weight'].default_value = 0.3
    return m

# ---------------------------------------------------------------- geometry helpers
def _obj(name, bm, m, c, rot, parent, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    if smooth:
        for p_ in me.polygons: p_.use_smooth = True
    o = bpy.data.objects.new(name, me); COL.objects.link(o); o.location = c; o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def box(name, c, size, m, bevel=0.0, rot=(0, 0, 0), parent=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o = _obj(name, bm, m, c, rot, parent)
    if bevel: md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3
    return o
def cyl(name, c, r, h, m, rot=(0, 0, 0), v=24, parent=None, r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=v, radius1=r, radius2=r if r2 is None else r2, depth=h)
    return _obj(name, bm, m, c, rot, parent, smooth=False)
def sphere(name, c, r, m, sc=(1, 1, 1), sub_=2, parent=None):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub_, radius=r)
    o = _obj(name, bm, m, c, (0, 0, 0), parent, smooth=True); o.scale = sc; return o
def plane_img(name, c, w, h, path, rotz=0.0, emit=0.25, parent=None, rotx=math.pi / 2):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    me_uv = bm.loops.layers.uv.new('UVMap')
    for f_ in bm.faces:
        for l_ in f_.loops: l_[me_uv].uv = (l_.vert.co.x + 0.5, l_.vert.co.y + 0.5)
    for v in bm.verts: v.co = Vector((v.co.x * w, v.co.y * h, 0))
    return _obj(name, bm, img_mat(name, path, emit), c, (rotx, 0, rotz), parent)
def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); COL.objects.link(e); e.location = loc; return e
def gltf(name, loc, rotz=0.0, scale=1.0):
    before = set(bpy.data.objects); p = os.path.join(ASSET, 'models', name, f'{name}_1k.gltf')
    bpy.ops.import_scene.gltf(filepath=p); new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name + '_root', None); COL.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rotz); root.scale = (scale,) * 3; return root, new
def linked_copy(src, loc, rotz=0.0, scale=1.0):
    """instance of a prototype (empty with children) by Collection-free linked duplicates"""
    root = empty(src.name + '_i', loc); root.rotation_euler = (0, 0, rotz); root.scale = (scale,) * 3
    for ch in src.children:
        o = ch.copy(); COL.objects.link(o); o.parent = root; o.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
    return root
def mesh_from(name, verts, faces, m, smooth=True, cols=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); COL.objects.link(o); me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if cols is not None:
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        ca.data.foreach_set('color', np.asarray(cols, np.float32).ravel())
    return o

# ---------------------------------------------------------------- palette
SEA_C = (0.03, 0.27, 0.32); RED = (0.70, 0.03, 0.04); HILL = (0.16, 0.38, 0.12); HILL_D = (0.07, 0.22, 0.07)
M_BUSRED = mat('bus_red', RED, 0.32, coat=0.6); M_WHITE = mat('white', (0.86, 0.87, 0.86), 0.35, coat=0.3)
M_GLASS = mat('glass', (0.02, 0.035, 0.045), 0.05, coat=1.0); M_TYRE = mat('tyre', (0.025, 0.025, 0.028), 0.75)
M_HUB = mat('hub', (0.7, 0.71, 0.74), 0.25, 1.0); M_BLACK = mat('black', (0.02, 0.02, 0.022), 0.5)
M_LAMP = mat('lamp', (1.0, 0.95, 0.85), 0.2, emit=3.0); M_TAIL = mat('tail', (0.6, 0.02, 0.02), 0.3, emit=1.2)
M_SILVER = mat('silver', (0.78, 0.79, 0.82), 0.22, 1.0); M_POLE = mat('pole', (0.3, 0.32, 0.33), 0.4, 0.8)
M_YEL = mat('yellow', (0.95, 0.72, 0.05), 0.45); M_WLINE = mat('wline', (0.9, 0.9, 0.88), 0.5)

# ---------------------------------------------------------------- vehicles
def wheel(name, c, r, w, parent):
    t = cyl(name, c, r, w, M_TYRE, rot=(math.pi / 2, 0, 0), v=28, parent=parent)
    md = t.modifiers.new('b', 'BEVEL'); md.width = 0.06; md.segments = 3
    for sg in (1, -1): cyl(name + 'h', (c[0], c[1] + sg * (w / 2 + 0.005), c[2]), r * 0.58, 0.02, M_HUB, rot=(math.pi / 2, 0, 0), v=20, parent=parent)
    return t
def double_decker(name, blind=True):
    """HK tri-axle double-decker, 12 m x 2.5 m x 4.4 m, origin at road level centre, faces +X"""
    root = empty(name)
    L, Wd, Hh = 12.0, 2.5, 4.35
    box(name + '_body', (0, 0, 0.32 + (Hh - 0.32) / 2), (L, Wd, Hh - 0.32), M_BUSRED, 0.16, parent=root)
    box(name + '_roof', (0, 0, Hh - 0.02), (L - 0.3, Wd - 0.16, 0.08), M_WHITE, 0.04, parent=root)
    box(name + '_skirt', (0, 0, 0.62), (L + 0.02, Wd + 0.02, 0.18), M_WHITE, 0.03, parent=root)        # white band
    for side in (1, -1):
        y = side * (Wd / 2 + 0.006)
        box(name + '_uwin', (0.2, y, 3.35), (L - 1.3, 0.02, 0.92), M_GLASS, 0.02, parent=root)          # upper deck window band
        box(name + '_lwin', (-0.6, y, 1.85), (L - 3.4, 0.02, 0.95), M_GLASS, 0.02, parent=root)         # lower deck windows
        if side == 1: box(name + '_door', (4.6, y, 1.4), (1.25, 0.03, 2.1), M_GLASS, 0.02, parent=root)  # front door (left side, HK)
        for k in range(8): box(name + '_pil', (-5.0 + k * 1.42, y + side * 0.004, 3.35), (0.08, 0.02, 0.94), M_BUSRED, parent=root)
    fx = L / 2 + 0.006
    box(name + '_fwin_u', (fx, 0, 3.35), (0.02, Wd - 0.3, 0.95), M_GLASS, 0.03, parent=root)             # upper front window
    box(name + '_fwin_l', (fx, 0, 1.55), (0.02, Wd - 0.25, 1.35), M_GLASS, 0.03, parent=root)            # windscreen
    pth = os.path.join(SIGNS, 'st_blind.png' if blind else 'st_blind_off.png')
    plane_img(name + '_blind', (fx + 0.012, 0, 2.55), Wd - 0.4, (Wd - 0.4) * 240 / 1400, pth, rotz=math.pi / 2, emit=2.2, parent=root)
    plane_img(name + '_side6', (3.9, Wd / 2 + 0.02, 2.55), 0.75, 0.6, os.path.join(SIGNS, 'st_side6.png'), rotz=0, emit=2.0, parent=root)
    for sg in (1, -1):
        box(name + '_hl', (fx + 0.01, sg * 0.95, 0.55), (0.04, 0.32, 0.16), M_LAMP, parent=root)
        box(name + '_tl', (-fx - 0.01, sg * 1.0, 0.9), (0.04, 0.18, 0.5), M_TAIL, parent=root)
    box(name + '_bumper', (fx + 0.04, 0, 0.36), (0.12, Wd - 0.1, 0.22), M_BLACK, 0.04, parent=root)
    box(name + '_mirror', (fx + 0.3, 1.35, 2.0), (0.12, 0.06, 0.4), M_BLACK, 0.02, parent=root)
    box(name + '_mirror2', (fx + 0.3, -1.35, 2.0), (0.12, 0.06, 0.4), M_BLACK, 0.02, parent=root)
    for ax in (3.9, -2.3, -3.65):
        for sg in (1, -1): wheel(name + '_w', (ax, sg * (Wd / 2 - 0.22), 0.5), 0.5, 0.36, root)
        box(name + '_arch', (ax, 0, 0.52), (1.15, Wd + 0.015, 0.08), M_BLACK, parent=root).hide_render = True
    return root
def taxi(name):
    """HK urban taxi: red body, silver roof, roof sign; 4.7 x 1.7 x 1.5 m, faces +X"""
    root = empty(name)
    M_TR = mat('taxi_red', (0.72, 0.02, 0.03), 0.28, coat=0.8); M_TS = mat('taxi_silver', (0.8, 0.81, 0.84), 0.25, 0.9, coat=0.5)
    box(name + '_body', (0, 0, 0.62), (4.7, 1.7, 0.62), M_TR, 0.12, parent=root)
    box(name + '_bonnet', (1.55, 0, 0.95), (1.5, 1.66, 0.08), M_TR, 0.04, parent=root)
    box(name + '_cab', (-0.35, 0, 1.18), (2.35, 1.56, 0.52), M_GLASS, 0.1, parent=root)
    box(name + '_roof', (-0.38, 0, 1.47), (2.05, 1.52, 0.07), M_TS, 0.04, parent=root)
    for sx in (0.75, -0.35, -1.45): box(name + '_pil', (sx, 0, 1.18), (0.09, 1.585, 0.5), M_TS, parent=root)
    box(name + '_sign', (-0.25, 0, 1.63), (0.62, 0.2, 0.24), mat('sign_w', (0.95, 0.95, 0.93), 0.4, emit=0.4), 0.03, parent=root)
    for sg in (1, -1): plane_img(name + '_signt', (-0.25, sg * 0.105, 1.63), 0.58, 0.2, os.path.join(SIGNS, 'st_taxisign.png'), rotz=0 if sg > 0 else math.pi, emit=0.6, parent=root)
    for sg in (1, -1):
        box(name + '_hl', (2.36, sg * 0.6, 0.72), (0.04, 0.34, 0.14), M_LAMP, parent=root)
        box(name + '_tl', (-2.36, sg * 0.62, 0.78), (0.04, 0.3, 0.16), M_TAIL, parent=root)
        box(name + '_bump', (0, sg * 0.86, 0.45), (4.4, 0.04, 0.1), M_TS, parent=root)
    box(name + '_grille', (2.36, 0, 0.6), (0.04, 0.6, 0.18), M_SILVER, parent=root)
    for ax in (1.45, -1.45):
        for sg in (1, -1): wheel(name + '_w', (ax, sg * 0.72, 0.33), 0.33, 0.22, root)
    return root
def flag(name, path, w, h, mast_h, parent, base=(0, 0, 0)):
    """physical price flag on a mast (like the tart flags), attached to a vehicle roof"""
    cyl(name + '_mast', (base[0], base[1], base[2] + mast_h / 2), 0.045, mast_h, M_SILVER, v=12, parent=parent)
    piv = empty(name + '_piv'); piv.parent = parent; piv.location = (base[0], base[1], base[2] + mast_h - h / 2 - 0.05)
    p = plane_img(name, (0, 0, 0), w, h, path, rotz=0, emit=0.55, parent=piv)
    p.location = (0, 0, 0); p.rotation_euler = (math.pi / 2, 0, 0)
    bk = box(name + '_back', (0, 0.012, 0), (w + 0.08, 0.02, h + 0.08), M_WHITE, 0.01, parent=piv)
    return piv

# ---------------------------------------------------------------- coast world: terrain, road, rail, sea, islands, trees, beach
t0 = time.time()
M_ASPH = tex_mat('asphalt', 'asphalt_02', 0.25, tint=(0.62, 0.6, 0.58))
def terrain_mat():
    m = bpy.data.materials.new('terrain'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N['Principled BSDF']
    ca = N.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 6
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.75
    L(ca.outputs['Color'], mx.inputs['A']); L(nz.outputs['Color'], mx.inputs['B'])
    br = N.new('ShaderNodeBrightContrast'); br.inputs['Bright'].default_value = -0.02; br.inputs['Contrast'].default_value = 0.25; L(mx.outputs['Result'], br.inputs['Color'])
    L(br.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    bm = N.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.35; L(nz.outputs['Fac'], bm.inputs['Height']); L(bm.outputs['Normal'], b.inputs['Normal'])
    return m
M_TERR = terrain_mat()
# centreline arrays for distance queries
SS = np.arange(0, ROAD_N, 2.0); CP = np.array([road_at(s)[:2] for s in SS]); CH = np.array([road_at(s)[3] for s in SS]); CZ = np.array([zroad(s) for s in SS])
def nearest(xy):
    best = None
    for k in range(0, len(xy), 4000):
        q = xy[k:k + 4000]; d2 = ((q[:, None, :] - CP[None, :, :]) ** 2).sum(2); j = d2.argmin(1)
        best = j if best is None else np.concatenate([best, j])
    return best
def build_terrain():
    xs = np.arange(-260, 520, 2.5); ys = np.arange(-120, 720, 2.5)
    X, Y = np.meshgrid(xs, ys); xy = np.stack([X.ravel(), Y.ravel()], 1)
    j = nearest(xy); cx, cy, ch, cz = CP[j, 0], CP[j, 1], CH[j], CZ[j]; s = SS[j]
    nx, ny = -np.sin(ch), np.cos(ch); d = (xy[:, 0] - cx) * nx + (xy[:, 1] - cy) * ny
    along = (xy[:, 0] - cx) * np.cos(ch) + (xy[:, 1] - cy) * np.sin(ch)
    rng = np.random.default_rng(5)
    ph = rng.uniform(0, 6.28, 8)
    def noise(x, y):
        v = 0
        for k, (f, a) in enumerate(((0.012, 9.0), (0.031, 4.0), (0.07, 1.6), (0.16, 0.6))):
            v = v + a * np.sin(x * f + ph[k]) * np.cos(y * f * 1.3 + ph[k + 4])
        return v
    n = noise(xy[:, 0], xy[:, 1])
    z = np.empty(len(d)); col = np.zeros((len(d), 4)); col[:, 3] = 1
    hill = d < -(HW + 0.8); sea = d > HW + 0.8; flat = ~hill & ~sea
    t = -d - HW - 0.8
    z[hill] = cz[hill] + 1.2 * np.minimum(t[hill], 2.0) + 0.75 * np.maximum(t[hill] - 2.0, 0) + np.abs(n[hill]) * np.clip(t[hill] / 12, 0, 1) * 1.6
    t2 = d - HW - 0.8
    inbay = (s > BEACH[0]) & (s < BEACH[1])
    bayw = np.clip(np.minimum(s - BEACH[0], BEACH[1] - s) / 60.0, 0, 1)            # 0 at the bay ends, 1 inside
    cliff = cz - 1.0 - 1.9 * t2 + (n * 0.12 + 0.9 * np.sin(xy[:, 0] * 0.41 + xy[:, 1] * 0.17) * np.cos(xy[:, 1] * 0.37 - xy[:, 0] * 0.11)) * np.clip(t2 / 6, 0, 1)
    shore = np.where(t2 < 8, cz - 0.8 - 0.5 * t2, cz - 4.8 - (cz - 4.8 - 2.2) * np.clip((t2 - 8) / 14, 0, 1) - 0.09 * np.maximum(t2 - 22, 0) - 0.5 * np.maximum(t2 - 70, 0))
    zs = cliff * (1 - bayw) + np.maximum(cliff, shore) * bayw
    z[sea] = np.maximum(zs[sea], -6.0)
    z[flat] = cz[flat] - 0.08
    # colours: hill green (varied), rock on steep cliff, sand in the bay, dark under water
    g = np.clip(0.5 + n / 18, 0, 1)
    col[:, 0] = 0.10 + 0.08 * g; col[:, 1] = 0.30 + 0.12 * g; col[:, 2] = 0.08 + 0.03 * g
    rock = sea & (bayw < 0.6) & (z < cz - 2)
    gn = np.clip(0.5 + 0.5 * np.sin(xy[:, 0] * 0.23 + 1.3) * np.cos(xy[:, 1] * 0.19), 0, 1)
    rk = np.array([0.2, 0.18, 0.15]) * (0.8 + 0.4 * g[:, None]); gr = np.array([0.12, 0.27, 0.08]) * (0.8 + 0.4 * g[:, None])
    mixc = np.where((gn > 0.45)[:, None] & (z > 1.5)[:, None], gr, rk)
    col[rock, :3] = mixc[rock]
    sand = sea & (bayw > 0.3) & (z < 3.2) & (z > -1.5)
    col[sand, :3] = (0.78, 0.66, 0.46)
    under = z < -0.4
    col[under, :3] = (0.55, 0.52, 0.42)
    col[flat, :3] = (0.3, 0.3, 0.3)
    zz = z.reshape(X.shape); ny_, nx_ = X.shape
    verts = np.stack([X.ravel(), Y.ravel(), zz.ravel()], 1)
    idx = np.arange(nx_ * ny_).reshape(ny_, nx_)
    faces = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
    o = mesh_from('terrain', verts.tolist(), faces.tolist(), M_TERR, True, col)
    return o, xy, z, d, s, bayw
TERR, TXY, TZ, TD, TS, TBAY = build_terrain()
print('MINI terrain', round(time.time() - t0, 1), flush=True)
def ribbon(name, s0, s1, d0, d1, m, up=0.0, step=2.0):
    vs, fs = [], []
    n = int((s1 - s0) / step) + 1
    for i in range(n):
        s = s0 + i * step; vs.append(road_pt(s, d0, up)); vs.append(road_pt(s, d1, up))
        if i: fs.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    return mesh_from(name, vs, fs, m, False)
ribbon('road', 0, ROAD_N - 2, -HW, HW, M_ASPH, 0.0, 1.0)
ribbon('kerb_s', 0, ROAD_N - 2, HW, HW + 0.5, mat('kerb', (0.62, 0.6, 0.56), 0.7), 0.12)
ribbon('kerb_h', 0, ROAD_N - 2, -HW - 0.5, -HW, mat('kerb2', (0.62, 0.6, 0.56), 0.7), 0.12)
ribbon('cl1', 0, ROAD_N - 2, -0.22, -0.1, M_WLINE, 0.012); ribbon('cl2', 0, ROAD_N - 2, 0.1, 0.22, M_WLINE, 0.012)
ribbon('edge_s', 0, ROAD_N - 2, HW - 0.4, HW - 0.25, M_YEL, 0.012); ribbon('edge_h', 0, ROAD_N - 2, -HW + 0.25, -HW + 0.4, M_YEL, 0.012)
for s in np.arange(2, ROAD_N - 6, 9.0):
    for dd in (3.6, -3.6): ribbon('dash', s, s + 4, dd - 0.07, dd + 0.07, M_WLINE, 0.012, 2.0)
# sea-side guardrail: posts + two white rails
M_RAILW = mat('railw', (0.88, 0.89, 0.9), 0.3, 0.4)
ribbon('rail1', 0, ROAD_N - 2, HW + 0.3, HW + 0.36, M_RAILW, 0.62, 1.0).modifiers.new('s', 'SOLIDIFY').thickness = 0.16
ribbon('rail2', 0, ROAD_N - 2, HW + 0.3, HW + 0.36, M_RAILW, 0.95, 1.0).modifiers.new('s', 'SOLIDIFY').thickness = 0.12
post = cyl('post_proto', (0, 0, -100), 0.06, 1.0, M_RAILW, v=8)
for s in np.arange(0, ROAD_N - 2, 2.5):
    o = post.copy(); COL.objects.link(o); o.location = road_pt(s, HW + 0.33, 0.5)
# hillside retaining wall (shotcrete) along the bend: low grey wall
ribbon('wall', 100, 340, -HW - 0.6, -HW - 0.5, mat('wall', (0.55, 0.55, 0.52), 0.8), 0.0, 2.0).modifiers.new('s', 'SOLIDIFY').thickness = 1.6
# street lamps (procedural, HK style grey poles) on the hill side
lamp_m = mat('lamph', (1.0, 0.9, 0.7), 0.3, emit=0.6)
for s in np.arange(10, ROAD_N - 10, 38.0):
    b_ = road_pt(s, -HW - 0.9, 0.0); h = road_at(s)[3]
    cyl('lpole', (b_[0], b_[1], b_[2] + 4.5), 0.09, 9.0, M_POLE, v=10)
    tip = road_pt(s, -HW + 1.0, 9.0); box('larm', ((b_[0] + tip[0]) / 2, (b_[1] + tip[1]) / 2, b_[2] + 9.0), (0.12, 0.12, 0.12), M_POLE)
    box('lhead', tip, (0.7, 0.3, 0.14), lamp_m, 0.03, rot=(0, 0, h))
# sea
M_SEA = bpy.data.materials.new('sea'); M_SEA.use_nodes = True; nt = M_SEA.node_tree; N = nt.nodes; Lk = nt.links.new; b = N['Principled BSDF']
b.inputs['Base Color'].default_value = (*SEA_C, 1); b.inputs['Roughness'].default_value = 0.06
b.inputs['Specular IOR Level'].default_value = 0.32
wv = N.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 1.6; wv.inputs['Detail'].default_value = 8; wv.inputs['Roughness'].default_value = 0.6
mpn = N.new('ShaderNodeMapping'); mpn.inputs['Scale'].default_value = (0.35, 1.0, 1.0); tcn = N.new('ShaderNodeTexCoord'); Lk(tcn.outputs['Object'], mpn.inputs['Vector']); Lk(mpn.outputs['Vector'], wv.inputs['Vector'])
bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3; bp.inputs['Distance'].default_value = 0.4; Lk(wv.outputs['Fac'], bp.inputs['Height']); Lk(bp.outputs['Normal'], b.inputs['Normal'])
lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
cr_ = N.new('ShaderNodeMix'); cr_.data_type = 'RGBA'; Lk(lw.outputs['Facing'], cr_.inputs['Factor']); cr_.inputs['A'].default_value = (0.03, 0.46, 0.50, 1); cr_.inputs['B'].default_value = (0.02, 0.30, 0.38, 1)
Lk(cr_.outputs['Result'], b.inputs['Base Color'])
sea_o = box('sea', (0, 0, -0.5), (5000, 5000, 1.0), M_SEA)
# shallow turquoise in the bay: a second thin plane just under the water with a sandy colour is the terrain itself; add foam line
M_FOAM = mat('foam', (0.95, 0.97, 0.97), 0.6, emit=0.15)
# islands / headlands on the horizon (fill the frame with place, not empty sea)
M_ISL = mat('island', (0.12, 0.28, 0.13), 0.9); M_ISL2 = mat('island2', (0.2, 0.36, 0.22), 0.9)
for k, (ix, iy, r, hh) in enumerate(((420, 260, 90, 55), (650, 520, 140, 80), (380, 900, 160, 110), (-120, 900, 200, 120), (900, 120, 120, 60), (820, 820, 150, 90), (160, 980, 130, 70))):
    o = sphere('isl', (ix, iy, -hh * 0.25), r, M_ISL if k % 2 else M_ISL2, sc=(1.0, 0.75, hh / r), sub_=4)
    dm = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('islt%d' % k, 'CLOUDS'); tx.noise_scale = 0.35 * r; dm.texture = tx; dm.strength = r * 0.12
# trees (3 proto variants, linked duplicates), palms near the beach
M_LEAF = [mat('leaf%d' % k, c, 0.75) for k, c in enumerate(((0.1, 0.3, 0.07), (0.14, 0.36, 0.09), (0.08, 0.25, 0.08), (0.2, 0.4, 0.1)))]
M_TRUNK = mat('trunk', (0.22, 0.15, 0.1), 0.85)
def tree_proto(k):
    r = empty('treeP%d' % k, (0, 0, -500)); rnd = random.Random(k)
    cyl('trunk', (0, 0, 1.4), 0.18, 2.8, M_TRUNK, v=8, parent=r)
    for j in range(4 + k % 2):
        a = rnd.uniform(0, 6.28); rr = rnd.uniform(0.6, 1.3)
        sphere('crown', (math.cos(a) * rr * 0.8, math.sin(a) * rr * 0.8, 3.2 + rnd.uniform(0, 1.4)), rnd.uniform(1.3, 2.0), M_LEAF[(k + j) % 4], sc=(1, 1, 0.85), sub_=2, parent=r)
    for ch in r.children: ch.location = (ch.location[0], ch.location[1], ch.location[2] + 500) if False else ch.location
    return r
TP = [tree_proto(k) for k in range(4)]
def palm_proto():
    r = empty('palmP', (0, 0, -500)); M_PT = mat('ptrunk', (0.42, 0.33, 0.24), 0.8); M_PF = mat('pfrond', (0.16, 0.42, 0.1), 0.7)
    for j in range(7): cyl('pt', (0.06 * j, 0, 0.5 + j * 1.0), 0.2 - j * 0.012, 1.05, M_PT, rot=(0, 0.06, 0), v=10, parent=r)
    for j in range(9):
        a = j * 2 * math.pi / 9; o = box('fr', (0.4 + math.cos(a) * 1.3, math.sin(a) * 1.3, 7.1), (2.8, 0.55, 0.05), M_PF, 0.05, rot=(0, 0.35, a), parent=r)
    return r
PALM = palm_proto()
def terr_z(x, y):
    i = int((y + 120) / 2.5); j = int((x + 260) / 2.5); nx_ = len(np.arange(-260, 520, 2.5))
    k = i * nx_ + j
    if 0 <= k < len(TZ): return float(TZ[k]), float(TD[k]), float(TS[k]), float(TBAY[k])
    return -9, 0, 0, 0
rng = random.Random(3); ntree = 0; OCC = []
for _ in range(6000):
    x, y = rng.uniform(-250, 510), rng.uniform(-110, 710); z, d, s, bay = terr_z(x, y)
    if d < -(HW + 3.0) and z > 1 and rng.random() < 0.55:
        OCC.append(linked_copy(TP[rng.randrange(4)], (x, y, z - 0.3), rng.uniform(0, 6.28), rng.uniform(0.8, 1.5))); ntree += 1
    elif d > HW + 3 and bay < 0.2 and z > 2.0 and rng.random() < 0.25:
        OCC.append(linked_copy(TP[rng.randrange(4)], (x, y, z - 0.3), rng.uniform(0, 6.28), rng.uniform(0.6, 1.1))); ntree += 1
for s_c in np.arange(0.0, ROAD_N - 5, 2.2):                     # scrub on the sea cliff (green, not bare slope)
    p = road_pt(s_c, HW + 2.5 + rng.random() * 16.0, 0); z, d, _, bay = terr_z(p[0], p[1])
    if bay < 0.3 and z > 1.5 and rng.random() < 0.75:
        OCC.append(linked_copy(TP[rng.randrange(4)], (p[0], p[1], z - 0.3), rng.uniform(0, 6.28), rng.uniform(0.45, 0.85))); ntree += 1
for s in np.arange(BEACH[0] + 30, BEACH[1] - 30, 14.0):
    p = road_pt(s, HW + 4.5, 0); z, d, _, _ = terr_z(p[0], p[1]); OCC.append(linked_copy(PALM, (p[0], p[1], z - 0.2), rng.uniform(0, 6.28), rng.uniform(0.9, 1.15)))
print('MINI trees', ntree, round(time.time() - t0, 1), flush=True)
# rocks on the cliffs + shore (Poly Haven CC0 boulders)
br_, _ = gltf('boulder_01', (0, 0, -600)); br2, _ = gltf('namaqualand_boulder_02', (0, 0, -600))
def inst(src, loc, rz, sc):
    r = empty('rock_i', loc); r.rotation_euler = (0, 0, rz); r.scale = (sc,) * 3
    def rec(o, par):
        for ch in o.children:
            c2 = ch.copy(); COL.objects.link(c2); c2.parent = par; c2.matrix_parent_inverse = ch.matrix_parent_inverse.copy(); rec(ch, c2)
    rec(src, r); return r
for s in np.arange(20, BEACH[0] + 10, 7.0):
    for dd in (rng.uniform(11, 20), rng.uniform(22, 34)):
        p = road_pt(s, dd, 0); z, _, _, _ = terr_z(p[0], p[1]); OCC.append(inst(br_ if rng.random() < 0.5 else br2, (p[0], p[1], z - 0.4), rng.uniform(0, 6.28), rng.uniform(2.5, 6.0)))
# beach life: umbrellas + towels + small figures on the sand, lifeguard hut, foam line
M_UMB = [stripe_mat('umb%d' % k, c, (0.95, 0.95, 0.93), 0.35) for k, c in enumerate(((0.8, 0.1, 0.1), (0.05, 0.45, 0.55), (0.95, 0.6, 0.05)))]
for k in range(26):
    s = rng.uniform(BEACH[0] + 40, BEACH[1] - 40); dd = rng.uniform(HW + 14, HW + 26); p = road_pt(s, dd, 0); z, _, _, _ = terr_z(p[0], p[1])
    if z < 0.2: continue
    cyl('upole', (p[0], p[1], z + 1.1), 0.03, 2.2, M_WHITE, v=6)
    cyl('umb', (p[0], p[1], z + 2.2), 1.3, 0.5, M_UMB[k % 3], v=12, r2=0.0)
for s in np.arange(BEACH[0] + 20, BEACH[1] - 20, 3.0):
    for dd in np.arange(HW + 18, HW + 60, 1.5):
        p = road_pt(s, dd, 0); z, _, _, _ = terr_z(p[0], p[1])
        if -0.12 < z < 0.12: box('foam', (p[0], p[1], 0.03), (2.6, 2.6, 0.02), M_FOAM, rot=(0, 0, road_at(s)[3])); break
# ---------------------------------------------------------------- vehicles on the coast
BUS = double_decker('bus6'); TAXI = taxi('taxi')
FL_BUS = flag('flag_bus', os.path.join(SIGNS, 'st_flag_bus.png'), 3.4, 3.4 * 720 / 1000, 3.6, BUS, base=(1.5, 0.0, 4.35))
FL_TAXI = flag('flag_taxi', os.path.join(SIGNS, 'st_flag_taxi.png'), 3.4, 3.4 * 720 / 1000, 3.4, TAXI, base=(-1.0, 0.0, 1.5))
FLAGS = [FL_BUS, FL_TAXI]; FLAG_MASTS = [o for o in bpy.data.objects if o.name.startswith(('flag_bus', 'flag_taxi'))]
# other traffic: an oncoming white minibus-ish van and a green taxi far away (procedural boxes)
ONC = empty('onc'); box('onc_b', (0, 0, 1.2), (5.6, 2.0, 2.0), mat('onc_w', (0.85, 0.86, 0.84), 0.3, coat=0.5), 0.2, parent=ONC)
box('onc_g', (0.3, 0, 1.6), (5.0, 2.02, 0.7), M_GLASS, 0.05, parent=ONC); box('onc_r', (0, 0, 2.22), (5.4, 1.9, 0.06), mat('onc_red', (0.6, 0.05, 0.05), 0.4), parent=ONC)
for ax in (1.8, -1.8):
    for sg in (1, -1): wheel('onc_w', (ax, sg * 0.85, 0.36), 0.36, 0.22, ONC)
# ---------------------------------------------------------------- top-deck interior rig (rides with the bus, only in the front-seat shot)
INT = empty('interior')
M_INT = mat('int_panel', (0.42, 0.42, 0.4), 0.6); M_SEAT = mat('seat', (0.62, 0.08, 0.1), 0.7); M_SEAT2 = mat('seat2', (0.1, 0.18, 0.4), 0.7)
M_RAILY = mat('rail_y', (0.95, 0.7, 0.05), 0.3, 0.3)
# front window frame: opening 2.2 x 1.0 m at x = 5.95, z 2.85-3.85; frame members around it
FX = 5.95
box('if_bot', (FX, 0, 2.5), (0.12, 2.5, 0.5), M_INT, 0.04, parent=INT)
box('if_top', (FX, 0, 4.15), (0.12, 2.5, 0.4), M_INT, 0.04, parent=INT)
for sg in (1, -1): box('if_side', (FX, sg * 1.2, 3.35), (0.12, 0.18, 1.6), M_INT, 0.04, parent=INT)
box('ledge', (FX - 0.35, 0, 2.76), (0.7, 2.4, 0.06), mat('ledge', (0.3, 0.3, 0.32), 0.5), 0.02, parent=INT)
box('ceiling', (2.5, 0, 4.25), (7.5, 2.5, 0.06), M_INT, parent=INT)
for sg in (1, -1):
    box('side_wall', (2.5, sg * 1.25, 3.35), (7.5, 0.06, 1.9), M_INT, parent=INT)
    box('side_win', (3.5, sg * 1.21, 3.4), (4.5, 0.03, 0.85), mat('sidewin', (0.4, 0.55, 0.6), 0.05, emit=0.6, ecol=(0.6, 0.8, 0.85)), parent=INT)
box('floor', (2.5, 0, 2.4), (7.5, 2.5, 0.06), mat('floor', (0.3, 0.3, 0.32), 0.7), parent=INT)
cyl('rail_x', (FX - 0.5, 0, 2.98), 0.025, 2.3, M_RAILY, rot=(math.pi / 2, 0, 0), v=12, parent=INT)
for sg in (1, -1):
    box('seat_back', (2.9, sg * 0.62, 3.0), (0.12, 0.95, 0.75), M_SEAT if sg > 0 else M_SEAT2, 0.06, parent=INT)
il = bpy.data.lights.new('int_l', 'AREA'); il.energy = 60; il.size = 2.0; il.color = (1.0, 0.92, 0.82)
ilo = bpy.data.objects.new('int_l', il); COL.objects.link(ilo); ilo.parent = INT; ilo.location = (3.0, 0, 4.15)
INT_PARTS = [INT] + list(INT.children)
OCC = [(o, Vector(o.location), o.scale[0], [c for c in o.children_recursive]) for o in OCC]
print('MINI coast done', round(time.time() - t0, 1), flush=True)

# ---------------------------------------------------------------- Exchange Square terminus world (x + 3000)
M_PLAZA = tex_mat('plaza', 'Tiles043', 0.6, tint=(0.85, 0.82, 0.78))
box('ex_ground', add(EX, (0, 0, -0.05)), (400, 400, 0.1), M_ASPH)
box('ex_plaza', add(EX, (0, -22, 0.08)), (120, 20, 0.16), M_PLAZA)
for xx in range(-50, 60, 8):
    for dd in (-7.2, 7.2): box('bay_line', add(EX, (xx, 2.0 + dd * 0.0 + (dd), 0.005)), (5.0, 0.15, 0.01), M_YEL)
M_TOWER = [mat('tower%d' % k, c, 0.12, 0.85, coat=0.5) for k, c in enumerate(((0.62, 0.5, 0.3), (0.55, 0.6, 0.62), (0.5, 0.42, 0.28)))]
def tower(name, c, w, d, h, m):
    box(name, (c[0], c[1], h / 2), (w, d, h), m, 0.4)
    for k in range(int(h / 3.6)): box(name + '_band', (c[0], c[1], k * 3.6 + 1.0), (w + 0.12, d + 0.12, 0.35), mat('band', (0.86, 0.84, 0.8), 0.5))
tower('ex1', add(EX, (-34, 52, 0)), 34, 30, 180, M_TOWER[0]); tower('ex2', add(EX, (14, 46, 0)), 32, 30, 175, M_TOWER[1])
tower('ex3', add(EX, (60, 30, 0)), 30, 26, 120, M_TOWER[2]); tower('ex4', add(EX, (70, -20, 0)), 26, 26, 140, M_TOWER[1])
tower('ex5', add(EX, (-60, -70, 0)), 40, 30, 90, M_TOWER[2]); tower('ex6', add(EX, (40, -80, 0)), 40, 30, 110, M_TOWER[0])
# terminus canopy over the bus bays: white roof on grey columns
box('canopy', add(EX, (0, -4.2, 4.6)), (70, 3.8, 0.3), M_WHITE, 0.05)
plane_img('exsq_fascia', add(EX, (-8, -6.2, 5.5)), 12, 12 * 300 / 2400, os.path.join(SIGNS, 'st_exsq.png'), emit=0.35)
box('fascia_back', add(EX, (-8, -6.12, 5.5)), (12.3, 0.08, 1.6), mat('fasciab', (0.08, 0.27, 0.33), 0.5))
for xx in range(-32, 36, 9): cyl('col', add(EX, (xx, -5.8, 2.3)), 0.15, 4.6, mat('colg', (0.7, 0.71, 0.72), 0.4, 0.3), v=16)
for xx in range(-30, 34, 12):
    ld = bpy.data.lights.new('canl', 'AREA'); ld.energy = 120; ld.size = 2; ld.color = (1.0, 0.92, 0.8)
    lo = bpy.data.objects.new('canl', ld); COL.objects.link(lo); lo.location = add(EX, (xx, -4.2, 4.3))
# bus 6 at its stand + other buses in the bays (blind off, other colours not needed: the stand flag tells which)
BUS_EX = double_decker('bus6_ex'); BUS_EX.location = add(STAND, (0, 0, 0)); BUS_EX.rotation_euler = (0, 0, math.pi)
for k, (xx, yy) in enumerate(((-22.0, 2.0), (-20.0, 10.5), (16.0, 10.5))):
    o = double_decker('bus_o%d' % k, blind=False); o.location = add(EX, (xx, yy, 0)); o.rotation_euler = (0, 0, math.pi)
cyl('stand_pole', add(STAND, (-7.0, -2.3, 1.6)), 0.06, 3.2, M_POLE, v=12)
plane_img('stand_flag', add(STAND, (-7.0, -2.36, 3.0)), 1.6, 1.6 * 560 / 900, os.path.join(SIGNS, 'st_stand.png'), emit=0.45)
plane_img('stand_flag_b', add(STAND, (-7.0, -2.24, 3.0)), 1.6, 1.6 * 560 / 900, os.path.join(SIGNS, 'st_stand.png'), rotz=math.pi, emit=0.45)
# queue rail + bench
for xx in range(-4, 14, 2): cyl('qrail', add(STAND, (xx, -2.0, 0.55)), 0.03, 1.1, M_SILVER, v=8)
box('qbar', add(STAND, (4, -2.0, 1.08)), (18, 0.05, 0.05), M_SILVER)
# MTR-style Exit B1 pylon (foreground)
cyl('b1_pole', add(B1, (0, 0, 1.4)), 0.12, 2.8, M_POLE, v=16)
box('b1_box', add(B1, (0, 0, 2.75)), (1.0, 0.24, 1.36), M_WHITE, 0.03)
plane_img('b1_face', add(B1, (0, -0.125, 2.75)), 0.98, 1.34, os.path.join(SIGNS, 'st_b1.png'), emit=0.5)
plane_img('b1_face2', add(B1, (0, 0.125, 2.75)), 0.98, 1.34, os.path.join(SIGNS, 'st_b1.png'), rotz=math.pi, emit=0.5)
box('b1_stairs', add(B1, (-4.0, 2.0, 0.6)), (4.0, 6.0, 1.2), mat('stairg', (0.6, 0.6, 0.6), 0.7), 0.05)
for k in range(4): box('b1_step', add(B1, (-4.0, -1.2 + k * 0.5, 0.15 + k * 0.3)), (3.8, 0.5, 0.3), M_PLAZA)
# shrubs on the plaza (Poly Haven CC0)
for k, (xx, yy) in enumerate(((-14, -26), (-10, -26), (8, -27), (12, -26), (20, -27))):
    r_, _ = gltf('shrub_0%d' % (1 + k % 4), add(EX, (xx, yy, 0.16)), random.uniform(0, 6.28), 1.4)
print('MINI exchange square done', round(time.time() - t0, 1), flush=True)

# ---------------------------------------------------------------- figures (papacafe style)
SKIN = [(0.86, 0.66, 0.52), (0.74, 0.54, 0.4), (0.92, 0.74, 0.6), (0.6, 0.42, 0.3)]
SHIRT = [(0.85, 0.2, 0.2), (0.15, 0.42, 0.75), (0.95, 0.95, 0.93), (0.15, 0.55, 0.45), (0.95, 0.75, 0.2), (0.4, 0.3, 0.6), (0.9, 0.5, 0.6)]
PANTS = [(0.1, 0.12, 0.18), (0.2, 0.2, 0.22), (0.45, 0.4, 0.32), (0.1, 0.25, 0.45)]
walkers = []
def figure(loc, rz, k, walk=None):
    root = empty('fig%d' % k); root.location = loc; root.rotation_euler = (0, 0, rz)
    sk, shc, pc = mat('sk', random.choice(SKIN), 0.5), mat('sh', SHIRT[k % len(SHIRT)], 0.6), mat('pa', random.choice(PANTS), 0.7)
    box('torso', (0, 0, 1.2), (0.36, 0.22, 0.56), shc, 0.08, parent=root)
    cyl('head', (0, 0, 1.62), 0.105, 0.24, sk, v=16, parent=root); cyl('hair', (0, 0.01, 1.71), 0.11, 0.08, mat('hair', (0.04, 0.03, 0.03), 0.5), v=16, parent=root)
    legs = []
    for sx in (-0.09, 0.09):
        piv = empty('hip'); piv.parent = root; piv.location = (sx, 0, 0.92); cyl('leg', (0, 0, -0.45), 0.065, 0.9, pc, v=10, parent=piv); legs.append(piv)
    for sx in (-0.23, 0.23): cyl('arm', (sx, 0, 1.17), 0.05, 0.56, shc, v=8, parent=root)
    if walk: walkers.append(dict(root=root, legs=legs, **walk))
    return root
for k in range(7): figure(add(STAND, (-1.0 + k * 0.9, -2.9, 0.16)), -math.pi / 2 + random.uniform(-0.3, 0.3) + math.pi, k)   # queue at the stand
for k in range(10):
    figure(add(EX, (random.uniform(-20, 20), random.uniform(-28, -18), 0.16)), 0, k + 10, walk=dict(x0=random.uniform(-20, 20), y=random.uniform(-28, -17), v=random.uniform(0.04, 0.06) * random.choice([-1, 1]), base=EX, span=40, ph=random.uniform(0, 6)))

# ---------------------------------------------------------------- Stanley market world (x + 6000): street, stalls with striped awnings, stop flag, end sign
box('st_road', add(ST, (0, 0, -0.05)), (200, 8, 0.1), M_ASPH)
for xx in range(-90, 90, 9): box('st_dash', add(ST, (xx, 0, 0.005)), (4, 0.15, 0.01), M_WLINE)
box('st_yel', add(ST, (0, -3.6, 0.005)), (200, 0.14, 0.01), M_YEL)
box('st_walk_s', add(ST, (0, -18.0, 0.08)), (200, 28, 0.16), M_PLAZA)
box('st_walk_n', add(ST, (0, 18.0, 0.08)), (200, 28, 0.16), M_PLAZA)
box('st_kerb', add(ST, (0, -4.05, 0.09)), (200, 0.2, 0.18), mat('kerb3', (0.62, 0.6, 0.56), 0.7))
AWN = [stripe_mat('awn%d' % k, c, (0.95, 0.95, 0.92), 0.38) for k, c in enumerate(((0.75, 0.06, 0.08), (0.05, 0.45, 0.5), (0.2, 0.45, 0.15), (0.92, 0.55, 0.05), (0.12, 0.25, 0.6)))]
GOODS = [mat('good%d' % k, c, 0.6) for k, c in enumerate(((0.9, 0.2, 0.3), (0.1, 0.5, 0.8), (0.95, 0.8, 0.2), (0.2, 0.7, 0.4), (0.95, 0.5, 0.1), (0.7, 0.3, 0.8), (0.95, 0.95, 0.9)))]
MKT = ['st_mkt1', 'st_mkt2', 'st_mkt3', 'st_mkt4']
def stall(c, facing, k):
    """market stall 3.6 m wide: back wall, counter of goods, hanging clothes, sloped striped awning, fascia"""
    root = empty('stall%d' % k); root.location = c; root.rotation_euler = (0, 0, facing)
    wall = random.choice(((0.92, 0.88, 0.8), (0.75, 0.86, 0.8), (0.95, 0.8, 0.7), (0.8, 0.82, 0.9)))
    box('back', (0, 2.4, 2.2), (3.6, 0.2, 4.4), mat('sw%d' % k, wall, 0.8), parent=root)
    for sg in (-1, 1): box('side', (sg * 1.8, 1.2, 2.2), (0.12, 2.6, 4.4), mat('sw2', wall, 0.8), parent=root)
    box('counter', (0, 0.1, 0.5), (3.3, 0.8, 1.0), mat('cnt', (0.45, 0.3, 0.18), 0.6), parent=root)
    for j in range(9): box('good', (-1.4 + j * 0.35, 0.1 + random.uniform(-0.2, 0.2), 1.08), (0.28, 0.3, random.uniform(0.12, 0.35)), GOODS[(j + k) % 7], 0.02, parent=root)
    for j in range(6): box('cloth', (-1.3 + j * 0.52, 1.6, 2.6), (0.42, 0.05, 1.1), GOODS[(j * 3 + k) % 7], 0.02, parent=root)
    o = box('awning', (0, -0.9, 3.3), (3.75, 3.2, 0.06), AWN[k % 5], 0.0, rot=(math.radians(-18), 0, 0), parent=root)
    box('valance', (0, -2.45, 2.65), (3.75, 0.04, 0.4), AWN[k % 5], parent=root)
    plane_img('fascia', (0, 2.29, 4.05), 3.2, 3.2 * 360 / 1600, os.path.join(SIGNS, MKT[k % 4] + '.png'), emit=0.3, parent=root)
    for sg in (-1, 1): cyl('apole', (sg * 1.75, -2.4, 1.3), 0.03, 2.6, M_SILVER, v=8, parent=root)
    return root
for k, xx in enumerate(np.arange(-60, 60, 3.8)):
    stall(add(ST, (xx, 9.5, 0.16)), 0.0, k)                            # north side, awning towards the street (-y)
    if abs(xx - 12) > 9 and abs(xx + 14) > 5: stall(add(ST, (xx, -10.5, 0.16)), math.pi, k + 3)   # south side behind the stop
# buildings behind the stalls (low Stanley village blocks) and hill with trees
for k, xx in enumerate(np.arange(-80, 80, 9.0)):
    h = random.uniform(9, 16); box('stb', add(ST, (xx, 22 + random.uniform(0, 2), h / 2)), (8.6, 8, h), mat('stbm%d' % k, random.choice(((0.9, 0.86, 0.78), (0.82, 0.88, 0.86), (0.92, 0.82, 0.74), (0.86, 0.86, 0.9))), 0.85), 0.1)
    box('stbw', add(ST, (xx, 17.95, h * 0.6)), (7.0, 0.05, h * 0.5), M_GLASS)
    h = random.uniform(9, 14); box('stb2', add(ST, (xx, -26, h / 2)), (8.6, 8, h), mat('stbm2%d' % k, random.choice(((0.9, 0.86, 0.78), (0.82, 0.88, 0.86), (0.92, 0.82, 0.74))), 0.85), 0.1)
for k in range(140):
    xx = random.uniform(-110, 110); yy = random.uniform(30, 90); zz = (yy - 30) * 0.55
    linked_copy(TP[k % 4], add(ST, (xx, yy, zz - 0.3)), random.uniform(0, 6.28), random.uniform(1.2, 1.9))
box('st_hill', add(ST, (0, 70, 22.2)), (260, 92, 2), mat('sthill', HILL, 0.9), rot=(math.radians(29), 0, 0))
box('st_hill2', add(ST, (150, 0, 30)), (100, 300, 2), mat('sthill2', HILL, 0.9), rot=(0, math.radians(-34), 0))
for k in range(90): linked_copy(TP[k % 4], add(ST, (random.uniform(108, 170), random.uniform(-120, 120), 0)), random.uniform(0, 6.28), random.uniform(1.3, 2.0))
for o in [o for o in bpy.data.objects if o.name.startswith('treeP') and o.location[0] > ST[0] + 100]: o.location[2] = (o.location[0] - ST[0] - 108) * math.tan(math.radians(34)) - 0.5
for k in range(10):
    xx = random.uniform(-40, 40); figure(add(ST, (xx, random.choice([-6.0, -7.4, 6.2]), 0.16)), 0, 30 + k, walk=dict(x0=xx, y=None, v=random.uniform(0.035, 0.055) * random.choice([-1, 1]), base=ST, span=60, ph=random.uniform(0, 6)))
for w in walkers[-10:]: w['y'] = w['root'].location[1] - ST[1]
# Stanley Village stop: pole + flag + shelter
cyl('stop_pole', add(STOP, (0, 0, 1.7)), 0.06, 3.4, M_POLE, v=12)
plane_img('stop_flag', add(STOP, (0, -0.06, 3.0)), 1.6, 1.6 * 560 / 900, os.path.join(SIGNS, 'st_village.png'), emit=0.5)
plane_img('stop_flag_b', add(STOP, (0, 0.06, 3.0)), 1.6, 1.6 * 560 / 900, os.path.join(SIGNS, 'st_village.png'), rotz=math.pi, emit=0.5)
box('shelter_roof', add(STOP, (6, -1.0, 2.9)), (7, 2.2, 0.12), mat('shr', (0.12, 0.35, 0.4), 0.4), 0.03)
for xx in (2.8, 9.2): cyl('shp', add(STOP, (xx, -1.9, 1.45)), 0.05, 2.9, M_SILVER, v=8)
box('shelter_back', add(STOP, (6, -2.0, 1.6)), (6.6, 0.05, 2.0), mat('shg', (0.5, 0.65, 0.7), 0.05))
BUS_ST = double_decker('bus6_st'); BUS_ST.rotation_euler = (0, 0, math.pi)
# end sign: a tall bus-stop information board (pole + thick framed panel carrying st_end.png)
M_FRAME = mat('frame', (0.12, 0.13, 0.14), 0.35, 0.6)
cyl('end_pole', add(ENDP, (0, 0.14, 0.7)), 0.08, 1.4, M_POLE, v=16)
box('end_frame', add(ENDP, (0, 0.06, 2.15)), (1.32, 0.12, 1.82), M_FRAME, 0.03)
plane_img('end_face', add(ENDP, (0, -0.005, 2.15)), 1.2, 1.7, os.path.join(SIGNS, 'st_end.png'), emit=0.55)
print('MINI stanley done', round(time.time() - t0, 1), flush=True)

# ---------------------------------------------------------------- light: warm daylight sun + Nishita sky
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; wn = W.node_tree.nodes
sky = wn.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(30); sky.sun_rotation = math.radians(-70); sky.sun_disc = False
sky.air_density = 1.4; sky.dust_density = 1.6
W.node_tree.links.new(sky.outputs['Color'], wn['Background'].inputs['Color']); wn['Background'].inputs['Strength'].default_value = 0.32
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.9; sun.color = (1.0, 0.84, 0.66); sun.angle = math.radians(1.2)
so = bpy.data.objects.new('sun', sun); COL.objects.link(so); so.rotation_euler = Euler((math.radians(62), 0, math.radians(-110)), 'XYZ')

# ---------------------------------------------------------------- render settings
camd = bpy.data.cameras.new('cam'); camo = bpy.data.objects.new('cam', camd); COL.objects.link(camo); S.camera = camo
camd.sensor_fit = 'VERTICAL'; camd.sensor_height = 24.0; camd.dof.use_dof = True; camd.clip_start = 0.05; camd.clip_end = 3000
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = int(os.environ.get('SAMPLES', '40') or 40)
S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'; S.cycles.max_bounces = 4; S.cycles.transparent_max_bounces = 8
S.cycles.caustics_reflective = S.cycles.caustics_refractive = False; S.cycles.blur_glossy = 1.0
S.render.resolution_x, S.render.resolution_y = 1080, 1920; S.render.resolution_percentage = int(os.environ.get('PCT', '100') or 100)
S.render.fps = FPS; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'; S.view_settings.exposure = -0.3
S.render.use_persistent_data = True; S.cycles.adaptive_threshold = 0.03
S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2; S.cycles.transmission_bounces = 2
S.render.film_transparent = False

def place(obj, s, d, yaw_extra=0.0):
    x, y, z, h = road_at(s); nx, ny = -math.sin(h), math.cos(h)
    obj.location = (x + nx * d, y + ny * d, z); obj.rotation_euler = (0, 0, h + yaw_extra)
def set_frame(f):
    S.frame_set(f)
    P, T, L = cam(f); camo.location = P; camo.rotation_euler = (Vector(T) - Vector(P)).to_track_quat('-Z', 'Y').to_euler()
    camd.lens = L; camd.dof.focus_distance = length(sub(T, P)); camd.dof.aperture_fstop = fstop(f, P, T, L)
    si = shot_i(f); sc = SCENE_OF[SHOTS[si][0]]
    place(BUS, bus_s(f), BUS_D)
    if sc == 'prices': place(TAXI, taxi_s(f), TAXI_D)
    else: TAXI.location = (0, 0, -900)
    inside = sc == 'frontseat'
    for o in BUS.children: o.hide_render = o.name.startswith('bus6_arch') or (inside and (o.location[2] > 2.3 or o.name.startswith(('bus6_body', 'bus6_roof'))))
    for o in INT_PARTS: o.hide_render = not inside
    if inside: place(INT, bus_s(f), BUS_D)
    show_fl = sc == 'prices'
    for o in FLAG_MASTS: o.hide_render = not show_fl
    for pv in FLAGS:                                   # flags face the camera (yaw only), gentle sway
        bpy.context.view_layer.update(); wp = pv.matrix_world.translation; dx, dy = P[0] - wp[0], P[1] - wp[1]
        yaw = math.atan2(dy, dx) - pv.parent.rotation_euler[2] + math.pi / 2
        pv.rotation_euler = (0, 0.03 * math.sin(f * 0.21), yaw)
    Pv, Tv = Vector(P), Vector(T); seg = Tv - Pv; sl = seg.length; sd = seg / max(sl, 1e-6)
    for o, loc, sc_, ch in OCC:                         # keep the line of sight clear of trees / rocks (never block the lens)
        q = loc + Vector((0, 0, 3.0 * sc_)); u_ = max(0.0, min(sl - 4.0, (q - Pv).dot(sd))); dist = (q - (Pv + sd * u_)).length
        hide = dist < 3.2 * sc_ + 1.5 and P[0] < 2500
        for c in ch: c.hide_render = hide
    place(ONC, 232 - 0.5 * f if si < 3 else 590 - 0.45 * (f - 283), -3.6, math.pi)
    BUS_ST.location = (stanley_bus_x(f), ST[1] - 2.0, 0.0)
    for wk in walkers:
        b0 = wk['base']; x_ = wk['x0'] + wk['v'] * f; x_ = (x_ + wk['span'] / 2) % wk['span'] - wk['span'] / 2; ph = wk['ph'] + f * abs(wk['v']) * 5.2
        r = wk['root']; r.location = (b0[0] + x_, b0[1] + wk['y'], 0.16 + 0.025 * abs(math.sin(ph))); r.rotation_euler = (0, 0, -math.pi / 2 if wk['v'] > 0 else math.pi / 2)
        sw = math.radians(26) * math.sin(ph); wk['legs'][0].rotation_euler = (sw, 0, 0); wk['legs'][1].rotation_euler = (-sw, 0, 0)
        if length(sub(tuple(r.location), P)) < (7.0 if sc == 'summary' else 2.5): r.scale = (1e-4,) * 3
        else: r.scale = (1, 1, 1)
    return P

def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if os.environ.get('MINI_SAVE'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['MINI_SAVE'])
    only = [int(x) for x in os.environ.get('ONLY', '').split(',') if x.strip()]
    if only: fr = only
    elif argv and argv[0] == 'frames': fr = range(int(argv[1]), int(argv[2]))
    else: fr = range(NF)
    os.makedirs('frames', exist_ok=True)
    for f in fr:
        t1 = time.time(); set_frame(f)
        if os.environ.get('MINI_DBG'):
            bpy.context.view_layer.update()
            for o in [camo] + INT_PARTS[:4]: print('DBG', o.name, [round(v, 2) for v in o.matrix_world.translation], o.hide_render)
            continue
        S.render.filepath = os.path.abspath(f'frames/f{f:04d}.png'); bpy.ops.render.render(write_still=True)
        print(f'MINI frame {f} {time.time() - t1:.1f}s', flush=True)
main()
