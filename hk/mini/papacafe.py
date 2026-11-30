"""HK Unlocked look test: 3D miniature Hong Kong street corner (tilt-shift diorama).
blender -b -P hk/mini/scene.py -- frames I0 I1      (writes frames/f####.png)
env: ONLY=comma frames, PCT, SAMPLES, MINI_DOF (fstop multiplier), MINI_SAVE=path.blend
All assets CC0: Poly Haven models/textures in assets/real (CREDITS.md), procedural everything else, sign textures made with PIL (make_signs.py).
PapaCafe HK$1 truffle egg tart Reel (24.5 s, 15 shots, see SHOTS)."""
import math, os, sys, random, time
FPS = 24; NF = 588
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ASSET = os.path.join(REPO, 'assets', 'real'); SIGNS = os.path.join(REPO, 'hk', 'mini', 'signs')
def lerp(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def mul(a, s): return tuple(x * s for x in a)
def norm(a): l = math.sqrt(sum(x * x for x in a)); return tuple(x / l for x in a)
def length(a): return math.sqrt(sum(x * x for x in a))
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
TRAY = (0.55, -0.32, 1.02)                         # PapaCafe tray of truffle-pistachio tarts
HERO = (TRAY[0], TRAY[1] - 0.085, TRAY[2] + 0.012)
CAL = (-1.3, -0.36, 1.012); ETRAY = (1.9, -0.34, 1.02); MTR = (7.25, -3.05)
MAPC = (200.0, 0.0, 0.8); MW, MH = 1.6, 2.0; TS = 4.0                  # map table + tart scale on it
def mpos(px, py): return (MAPC[0] + (px / 1600 - 0.5) * MW, MAPC[1] + (0.5 - py / 2000) * MH, MAPC[2])
MAPT = {'ssp': mpos(360, 230), 'kt': mpos(1220, 510), 'np': mpos(1180, 1190), 'cb': mpos(700, 1230)}
FLAGO = (0.13, 0.03, 0.17)
def orbit(T, az, el, d):
    az, el = math.radians(az), math.radians(el)
    return add(T, (d * math.cos(el) * math.cos(az), d * math.cos(el) * math.sin(az), d * math.sin(el)))
def tl(T0, T1, a0, a1, e0, e1, d0, d1, L0, L1): return ('orb', T0, T1, a0, a1, e0, e1, d0, d1, L0, L1)
def up(v, z): return (v[0], v[1], v[2] + z)
SHOTS = [  # (start frame, spec)
    (0,   tl(up(HERO, 0.008), up(HERO, 0.008), -100, -92, 26, 30, 0.21, 0.165, 70, 70)),     # ECU truffle tart + sticker
    (36,  tl(up(TRAY, 0.02), up(TRAY, 0.02), -58, -80, 46, 42, 0.78, 0.64, 55, 55)),          # the tray
    (82,  tl((0.6, -2.4, 2.0), (0.6, -2.4, 2.0), -116, -108, 38, 37, 24, 22, 32, 32)),       # high diorama of the street
    (118, ('lin', (0.5, -24.0, 8.0), (0.5, -13.0, 3.6), (0.5, 0.0, 3.0), (0.5, 0.0, 3.3), 22, 22)),  # push-in on PapaCafe
    (158, tl((4.0, -4.6, 2.0), (4.6, -4.6, 2.0), -125, -118, 30, 30, 20, 19, 35, 35)),       # corner + tram
    (192, tl((MTR[0], MTR[1], 2.75), (MTR[0], MTR[1], 2.75), -104, -92, 6, 11, 4.4, 3.7, 40, 40)),  # MTR exit E
    (228, tl(up(CAL, 0.035), up(CAL, 0.035), -96, -86, 16, 18, 0.86, 0.74, 50, 50)),            # calendar card
    (266, tl((-2.0, -1.7, 1.0), (-2.0, -1.7, 1.0), -76, -68, 33, 32, 10.0, 8.6, 35, 35)),  # the queue, high
    (308, ('lin', (4.4, -3.5, 1.45), (3.9, -3.3, 1.5), (-1.5, -1.6, 1.45), (-1.6, -1.6, 1.45), 40, 40)),  # queue, low
    (350, tl(up(ETRAY, 0.01), up(ETRAY, 0.01), -84, -78, 44, 42, 0.95, 0.85, 50, 50)),       # missed it? empty tray
    (372, tl(up(MAPC, -0.1), up(MAPC, -0.1), -90, -90, 62, 65, 3.4, 3.1, 32, 32)),           # map table overview
    (410, tl(add(MAPT['ssp'], (0.1, 0.02, 0.1)), add(MAPT['ssp'], (0.1, 0.02, 0.1)), -98, -90, 32, 35, 1.7, 1.5, 40, 40)),
    (450, tl(add(MAPT['kt'], (0.1, 0.02, 0.1)), add(MAPT['kt'], (0.1, 0.02, 0.1)), -84, -92, 48, 50, 1.7, 1.5, 40, 40)),
    (484, tl(add(MAPT['np'], (0.1, 0.02, 0.1)), add(MAPT['np'], (0.1, 0.02, 0.1)), -98, -90, 32, 35, 1.7, 1.5, 40, 40)),
    (525, tl(up(MAPC, -0.1), up(MAPC, -0.1), -92, -88, 66, 68, 3.2, 3.6, 32, 32)),           # end card plate
]
CUTS = [s_[0] for s_ in SHOTS]
def shot_i(f):
    i = 0
    for k, (f0, _) in enumerate(SHOTS):
        if f >= f0: i = k
    return i
def cam(f):
    i = shot_i(f); f0 = SHOTS[i][0]; f1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else NF
    u = (f - f0) / max(1, f1 - f0); sp = SHOTS[i][1]; s_ = 1 - (1 - u) ** 1.6 if i == 3 else u
    if sp[0] == 'lin':
        _, P0, P1, T0, T1, L0, L1 = sp; return lerp(P0, P1, s_), lerp(T0, T1, s_), L0 + (L1 - L0) * s_
    _, T0, T1, a0, a1, e0, e1, d0, d1, L0, L1 = sp; T = lerp(T0, T1, u)
    return orbit(T, a0 + (a1 - a0) * u, e0 + (e1 - e0) * u, d0 + (d1 - d0) * u), T, L0 + (L1 - L0) * u
def fstop(f, P, T, lens):
    d = length(sub(T, P)); k = float(os.environ.get('MINI_DOF', '1.0'))
    return max(0.06, k * 4.6 * d ** -1.1 * (lens / 40.0) ** 0.5)
TRAM_Y, BUS_Y = -6.6, -9.9
def tram_x(f): return 2.0 + 0.3 * (f - 186) if 140 <= f < 200 else -80.0
def bus_x(f): return 12.0 - 0.35 * (f - 82) if 70 <= f < 130 else 80.0
def wobble(f):
    t = (f + 10) / FPS if f < 82 else 0.0; return math.exp(-2.0 * t) * math.sin(2 * math.pi * 3.0 * t) if f < 82 else 0.0
def tray_drop(f): return 0.0
A_END, B_END = 0, 82
if __name__ == '__main__' and 'bpy' not in sys.modules:
    try:
        import bpy  # noqa
    except ImportError:
        for f in (0, 20, 35, 36, 60, 95, 96, 120, 150, 180, 215):
            P, T, L = cam(f); print(f, [round(x, 2) for x in P], [round(x, 2) for x in T], round(L), 'N', round(fstop(f, P, T, L), 2))
        sys.exit(0)

import bpy, bmesh
from mathutils import Vector, Euler
random.seed(7)
S = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)

# ---------------------------------------------------------------- materials
def mat(name, color=(0.8, 0.8, 0.8), rough=0.6, metal=0.0, emit=0.0, ecol=None, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*(ecol or color), 1); b.inputs['Emission Strength'].default_value = emit
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.05
    return m
def img_mat(name, path, emit=0.25, rough=0.55):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = emit; b.inputs['Roughness'].default_value = rough
    return m
def tex_mat(name, folder, stem, scale=1.0, tint=None, rough_map=True):
    """Poly Haven / ambientCG texture on object-space XY (ground) or XZ."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    L(tc.outputs['Object'], mp.inputs['Vector'])
    fs = sorted(os.listdir(os.path.join(ASSET, 'tex', folder)))
    def pick(*keys):
        for f in fs:
            if any(k in f.lower() for k in keys): return os.path.join(ASSET, 'tex', folder, f)
    c = N.new('ShaderNodeTexImage'); c.image = bpy.data.images.load(pick('diff', 'color')); c.projection = 'BOX'; c.projection_blend = 0.3
    L(mp.outputs['Vector'], c.inputs['Vector'])
    col = c.outputs['Color']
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
def facade_mat(name, wall):
    """tinted plaster with a window grid (dark glass, a few warm lit), above the shop floor"""
    m = tex_mat(name, 'white_plaster_02', '', 0.5, tint=wall); nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N['Principled BSDF']
    geo = N.new('ShaderNodeNewGeometry'); sp = N.new('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], sp.inputs['Vector'])
    def M(op, a, bb=None, v=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        (L(a, n.inputs[0]) if not isinstance(a, float) else n.inputs[0].__setattr__('default_value', a))
        if bb is not None: (L(bb, n.inputs[1]) if not isinstance(bb, float) else n.inputs[1].__setattr__('default_value', bb))
        return n.outputs[0]
    hx = M('MULTIPLY', M('ADD', sp.outputs['X'], sp.outputs['Y']), 1 / 1.55); vz = M('MULTIPLY', sp.outputs['Z'], 1 / 3.05)
    fx, fz = M('FRACT', hx), M('FRACT', vz)
    mk = M('MULTIPLY', M('MULTIPLY', M('GREATER_THAN', fx, 0.18), M('LESS_THAN', fx, 0.82)), M('MULTIPLY', M('GREATER_THAN', fz, 0.22), M('LESS_THAN', fz, 0.78)))
    mk = M('MULTIPLY', mk, M('GREATER_THAN', sp.outputs['Z'], 4.6))
    cxz = N.new('ShaderNodeCombineXYZ'); L(M('FLOOR', hx), cxz.inputs['X']); L(M('FLOOR', vz), cxz.inputs['Y'])
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L(cxz.outputs['Vector'], wn.inputs['Vector'])
    lit = M('MULTIPLY', M('GREATER_THAN', wn.outputs['Value'], 0.86), mk)
    glass = N.new('ShaderNodeBsdfPrincipled'); glass.inputs['Base Color'].default_value = (0.05, 0.08, 0.11, 1); glass.inputs['Roughness'].default_value = 0.08
    glass.inputs['Emission Color'].default_value = (1.0, 0.62, 0.3, 1); L(M('MULTIPLY', lit, 2.5), glass.inputs['Emission Strength'])
    out = N['Material Output']; mix = N.new('ShaderNodeMixShader'); L(mk, mix.inputs['Fac']); L(b.outputs['BSDF'], mix.inputs[1]); L(glass.outputs['BSDF'], mix.inputs[2])
    L(mix.outputs['Shader'], out.inputs['Surface']); b.inputs['Roughness'].default_value = 0.8
    return m

# ---------------------------------------------------------------- geometry helpers
def box(name, c, size, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel: md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2
    o.data.materials.append(m); return o
def cyl(name, c, r, h, m, rot=(0, 0, 0), v=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=c, rotation=rot); o = bpy.context.object; o.name = name
    o.data.materials.append(m); return o
def plane_img(name, c, w, h, path, rotz=0.0, emit=0.25):
    bpy.ops.mesh.primitive_plane_add(size=1, location=c, rotation=(math.pi / 2, 0, rotz)); o = bpy.context.object; o.name = name
    o.scale = (w, h, 1); o.data.materials.append(img_mat(name, path, emit)); return o
def lathe(name, prof, m, seg=128, flute=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for (r, z) in prof:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; rr = r * (1 + (flute(r) * math.cos(18 * a) if flute else 0))
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(seg): bm.faces.new((r0[i], r0[(i + 1) % seg], r1[(i + 1) % seg], r1[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    md = o.modifiers.new('s', 'SUBSURF'); md.levels = 1; md.render_levels = 2
    return o
def gltf(name, loc, rotz=0.0, scale=1.0):
    before = set(bpy.data.objects); p = os.path.join(ASSET, 'models', name, f'{name}_1k.gltf')
    bpy.ops.import_scene.gltf(filepath=p); new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name + '_root', None); bpy.context.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rotz); root.scale = (scale,) * 3; return root

# ---------------------------------------------------------------- ground: road, tracks, sidewalk, kerb, markings
M_ASPH = tex_mat('asphalt', 'asphalt_02', '', 0.35, tint=(0.55, 0.52, 0.5))
M_TILE = tex_mat('tiles', 'Tiles043', '', 0.9, tint=(0.95, 0.78, 0.62))
M_KERB = mat('kerb', (0.62, 0.6, 0.56), 0.7)
M_RAIL = mat('rail', (0.55, 0.55, 0.58), 0.25, 1.0)
M_YEL = mat('yellow_line', (0.95, 0.72, 0.05), 0.5); M_WHT = mat('white_line', (0.9, 0.9, 0.88), 0.5)
box('road', (0, -14, -0.05), (140, 22, 0.1), M_ASPH)
box('sidewalk', (0, -1.8, 0.075), (140, 3.6, 0.15), M_TILE)
box('kerb', (0, -3.6, 0.08), (140, 0.22, 0.17), M_KERB)
for yy in (TRAM_Y - 0.72, TRAM_Y + 0.72):
    box('rail', (0, yy, 0.012), (140, 0.07, 0.025), M_RAIL)
for x in range(-60, 61, 6): box('dash', (x, -12.2, 0.005), (3.0, 0.15, 0.01), M_WHT)
box('yel1', (0, -3.95, 0.005), (140, 0.12, 0.01), M_YEL); box('yel2', (0, -4.15, 0.005), (140, 0.12, 0.01), M_YEL)
for x in (-1.6, -0.8, 0.0, 0.8, 1.6): box('zebra', (x + 10.3, -8.0, 0.006), (0.45, 7.6, 0.01), M_WHT)
box('side_road', (10.3, 20, -0.04), (5.0, 40, 0.1), M_ASPH)

# ---------------------------------------------------------------- buildings (tong lau colours), shop floors, signs
PAL = [(0.62, 0.86, 0.72), (0.98, 0.62, 0.52), (0.98, 0.84, 0.42), (0.55, 0.72, 0.92), (0.94, 0.7, 0.8), (0.75, 0.9, 0.55),
       (0.98, 0.76, 0.5), (0.66, 0.8, 0.86)]
M_INT = tex_mat('shop_inside', 'Tiles043', '', 2.2, tint=(0.45, 0.75, 0.62))
M_WINE = mat('wine', (0.35, 0.02, 0.06), 0.25, coat=0.8); M_SILVER = mat('silver', (0.86, 0.87, 0.9), 0.22, 1.0)
M_SHUT = mat('shutter', (0.55, 0.56, 0.58), 0.4, 0.6); M_AC = mat('ac', (0.88, 0.88, 0.84), 0.5); M_LEDGE = mat('ledge', (0.85, 0.83, 0.78), 0.7)
M_DARK = mat('dark', (0.06, 0.06, 0.07), 0.4); M_POLE = mat('pole', (0.25, 0.27, 0.28), 0.4, 0.8)
FASCIAS = ['f_store', 'f_hw', 'f_stat', 'f_congee']; VERT = ['v_bakery', 'v_tea', 'v_pharm', 'v_gold', 'v_bread', 'v_noodle']
x = -42.0; bi = 0; hero_done = False
while x < 42:
    w = random.uniform(5.0, 7.5)
    if x < 12.8 and x + w > 7.8 and x >= 7.8 - 7.5:
        if x < 7.8: w = 7.8 - x
        else: x = 12.8; continue
    if not hero_done and x + w > -3.2: x, w = -3.2, 7.4; hero = True; hero_done = True
    else: hero = False
    cx = x + w / 2; H = 46.0 if hero else random.uniform(30, 52); col = PAL[bi % len(PAL)]
    bld_ = box(f'bld{bi}', (cx, 6.0, 4.4 + (H - 4.4) / 2), (w - 0.06, 12, H - 4.4), facade_mat(f'fac{bi}', (0.5, 0.12, 0.16) if hero else col))
    box(f'shopback{bi}', (cx, 7.4, 2.2), (w - 0.06, 12, 4.4), M_WINE if hero else M_INT)                       # recessed shop floor (1.4 m deep)
    for sx in (x + 0.18, x + w - 0.18): box('pillar', (sx, 0.7, 2.2), (0.36, 1.4, 4.4), M_SILVER if hero else M_KERB)
    for k in range(6, int(H / 3.05)):                                                    # floor ledges + AC units
        box('ledge', (cx, -0.08, k * 3.05 + 0.1), (w - 0.1, 0.22, 0.1), M_LEDGE)
        for j in range(int(w / 1.55)):
            if random.random() < 0.35: box('ac', (x + 0.5 + j * 1.55 + 0.4, -0.3, k * 3.05 + 0.5), (0.7, 0.5, 0.45), M_AC, 0.02)
    if hero:
        plane_img('hero_sign', (cx, -0.12, 3.85), w - 0.2, (w - 0.2) * 520 / 2400, os.path.join(SIGNS, 'papacafe.png'), emit=0.35)
    else:
        plane_img(f'fascia{bi}', (cx, -0.06, 3.9), w - 0.4, (w - 0.4) * 420 / 1800, os.path.join(SIGNS, FASCIAS[bi % 4] + '.png'))
        if random.random() < 0.5: box('shutter', (cx, 1.2, 1.4), (w - 0.8, 0.05, 2.8), M_SHUT)
    for k in range(2):                                                                    # hanging vertical signs, angled to the street
        vz = 6.2 + k * 4.2 + random.uniform(-0.5, 0.5); vx = x + random.uniform(0.8, w - 0.8)
        o = plane_img(f'vs{bi}_{k}', (vx, -1.35, vz), 1.0, 2.6, os.path.join(SIGNS, VERT[(bi * 2 + k) % len(VERT)] + '.png'),
                      rotz=math.radians(random.choice([-28, 28])))
        box('bracket', (vx, -0.7, vz + 1.35), (0.06, 1.4, 0.06), M_POLE)
    x += w; bi += 1

# ---------------------------------------------------------------- hero shop front: counter, tray of egg tarts, bread, crates
M_CNT = M_SILVER; M_GLASSTOP = mat('wood_top', (0.62, 0.38, 0.2), 0.45)
box('counter', (0.0, -0.3, 0.5), (4.8, 0.62, 1.0), M_CNT, 0.01); box('counter_top', (0.0, -0.3, 1.005), (4.9, 0.7, 0.012), M_GLASSTOP)
box('cnt_band', (0.0, -0.615, 0.62), (4.82, 0.01, 0.16), M_WINE)
for k in range(5):
    lm = bpy.data.lights.new('pend', 'POINT'); lm.energy = 25; lm.color = (1.0, 0.72, 0.42); lm.shadow_soft_size = 0.08
    lo = bpy.data.objects.new('pend', lm); bpy.context.collection.objects.link(lo); lo.location = (-2.6 + k * 1.3, 0.8, 3.2)
    cyl('lampshade', (-2.6 + k * 1.3, 0.8, 3.32), 0.16, 0.16, mat('shade', (0.85, 0.86, 0.9), 0.3, emit=1.5, ecol=(1.0, 0.8, 0.45)), v=16)
M_TRAY = mat('tray', (0.72, 0.7, 0.66), 0.55, 1.0)
tray = box('tray', (TRAY[0], TRAY[1], TRAY[2] - 0.004), (0.30, 0.30, 0.008), M_TRAY, 0.003)
# egg tart: fluted short-crust shell + glossy custard (lathe), 3x3 on the tray
sh = bpy.data.materials.new('shell'); sh.use_nodes = True; nt = sh.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.78, 0.42, 0.12, 1); b.inputs['Roughness'].default_value = 0.65
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 6
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.0008
nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
cu = bpy.data.materials.new('custard'); cu.use_nodes = True; nt = cu.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = 0.18; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.04
n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 140; n2.inputs['Detail'].default_value = 4
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.56; cr.color_ramp.elements[0].color = (1.0, 0.55, 0.0, 1)
cr.color_ramp.elements[1].position = 0.66; cr.color_ramp.elements[1].color = (0.55, 0.2, 0.02, 1)
nt.links.new(n2.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
SHELL = [(0.0, 0.0), (0.024, 0.0), (0.03, 0.003), (0.0345, 0.015), (0.0365, 0.0195), (0.0345, 0.0215), (0.031, 0.019), (0.028, 0.008), (0.0, 0.007)]
CUST = [(0.0, 0.0182), (0.012, 0.0181), (0.021, 0.0176), (0.027, 0.0166), (0.0302, 0.0148), (0.0308, 0.009)]
tarts = []; shells = []; hero_custard = None
for i in range(3):
    for j in range(3):
        p = (TRAY[0] + (i - 1) * 0.088, TRAY[1] + (j - 1) * 0.088, TRAY[2])
        s_ = lathe(f'shell{i}{j}', SHELL, sh, flute=lambda r: 0.045 if r > 0.029 else 0.0); s_.location = p
        c_ = lathe(f'cust{i}{j}', CUST, cu); c_.location = p
        s_.rotation_euler[2] = c_.rotation_euler[2] = random.uniform(0, 6.28)
        tarts.append(c_); shells.append(s_)
        if i == 1 and j == 0: hero_custard = c_
M_TRUF = mat('truffle', (0.07, 0.045, 0.03), 0.45)
tn = M_TRUF.node_tree; tb = tn.nodes['Principled BSDF']; tz = tn.nodes.new('ShaderNodeTexWave'); tz.inputs['Scale'].default_value = 5; tz.inputs['Distortion'].default_value = 9; tz.wave_type = 'RINGS'
tr_ = tn.nodes.new('ShaderNodeValToRGB'); tr_.color_ramp.elements[0].color = (0.025, 0.015, 0.01, 1); tr_.color_ramp.elements[1].color = (0.36, 0.28, 0.21, 1)
tr_.color_ramp.elements[0].position = 0.55; tr_.color_ramp.elements[1].position = 0.75; tn.links.new(tz.outputs['Fac'], tr_.inputs['Fac']); tn.links.new(tr_.outputs['Color'], tb.inputs['Base Color'])
M_PIST = mat('pistachio', (0.32, 0.55, 0.12), 0.5)
tops = []
def topping(c, r_scale=1.0, n_truf=4):
    out = []
    for k in range(n_truf):
        a = random.uniform(0, 6.28); rr = random.uniform(0.0, 0.012) * r_scale
        o = cyl('truf', (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2] + (0.0186 + 0.0007 * k) * r_scale), 0.0075 * r_scale, 0.0005 * r_scale, M_TRUF,
                rot=(random.uniform(-0.12, 0.12), random.uniform(-0.12, 0.12), 0), v=24); out.append(o)
    for k in range(9):
        a = random.uniform(0, 6.28); rr = random.uniform(0.004, 0.02) * r_scale
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.0017 * r_scale, location=(c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2] + 0.0192 * r_scale))
        o = bpy.context.object; o.scale = (1.3, 0.9, 0.7); o.data.materials.append(M_PIST); out.append(o)
    return out
bpy.context.view_layer.update()
for c_ in tarts:
    for o in topping(tuple(c_.location)):
        bpy.context.view_layer.update(); o.parent = c_; o.matrix_parent_inverse = c_.matrix_world.inverted(); tops.append(o)
# empty tray with crumbs ('missed it?')
box('etray', (ETRAY[0], ETRAY[1], ETRAY[2] - 0.004), (0.30, 0.30, 0.008), M_TRAY, 0.003)
for k in range(26):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(0.0015, 0.004), location=(ETRAY[0] + random.uniform(-0.12, 0.12), ETRAY[1] + random.uniform(-0.12, 0.12), ETRAY[2] + 0.001))
    bpy.context.object.data.materials.append(sh)
for sx, sy, w_, h_ in ((0, 0.15, 0.31, 0.012), (0, -0.15, 0.31, 0.012), (0.15, 0, 0.012, 0.31), (-0.15, 0, 0.012, 0.31)):
    box('erim', (ETRAY[0] + sx, ETRAY[1] + sy, ETRAY[2] + 0.004), (w_, h_, 0.016), M_TRAY)
# calendar desk card (leans back on the counter)
cal = plane_img('calendar', (CAL[0], CAL[1], CAL[2] + 0.088), 0.16, 0.178, os.path.join(SIGNS, 'calendar.png'), emit=0.15); cal.rotation_euler[0] = math.radians(76)
box('cal_foot', (CAL[0], CAL[1] + 0.03, CAL[2] + 0.004), (0.16, 0.06, 0.008), M_SILVER)
# MTR exit E pylon on the corner
cyl('mtr_pole', (MTR[0], MTR[1], 1.2), 0.06, 2.4, M_SILVER)
box('mtr_box', (MTR[0], MTR[1], 2.85), (0.86, 0.14, 1.06), mat('mtr_frame', (0.15, 0.16, 0.2), 0.4), 0.02)
plane_img('mtr_e_f', (MTR[0], MTR[1] - 0.075, 2.85), 0.8, 1.0, os.path.join(SIGNS, 'mtr_e.png'), emit=0.6)
plane_img('mtr_e_b', (MTR[0], MTR[1] + 0.075, 2.85), 0.8, 1.0, os.path.join(SIGNS, 'mtr_e.png'), rotz=math.pi, emit=0.6)
# map table set (far away from the street at x=200)
box('mt_floor', (MAPC[0], MAPC[1], -0.01), (12, 12, 0.02), mat('floor', (0.45, 0.26, 0.14), 0.5))
box('mt_wall', (MAPC[0], MAPC[1] + 3.0, 2.0), (12, 0.1, 4.0), mat('mt_wall', (0.12, 0.42, 0.4), 0.7))
box('mt_top', (MAPC[0], MAPC[1], MAPC[2] - 0.025), (MW + 0.16, MH + 0.16, 0.05), mat('mt_wood', (0.55, 0.32, 0.16), 0.4, coat=0.5), 0.01)
for sx in (-1, 1):
    for sy in (-1, 1): box('mt_leg', (MAPC[0] + sx * (MW / 2 - 0.05), MAPC[1] + sy * (MH / 2 - 0.05), 0.39), (0.06, 0.06, 0.78), M_POLE if 'M_POLE' in dir() else M_SILVER)
bpy.ops.mesh.primitive_plane_add(size=1, location=(MAPC[0], MAPC[1], MAPC[2] + 0.001)); mo = bpy.context.object; mo.scale = (MW, MH, 1)
mo.data.materials.append(img_mat('map', os.path.join(SIGNS, 'map.png'), 0.0))
M_PICK = mat('pick', (0.85, 0.7, 0.45), 0.6)
for key in ('ssp', 'kt', 'np', 'cb'):
    c = MAPT[key]; s_ = lathe('mshell' + key, [(r * TS, z * TS) for r, z in SHELL], sh, flute=lambda r: 0.045 if r > 0.029 * TS else 0.0); s_.location = c
    c2 = lathe('mcust' + key, [(r * TS, z * TS) for r, z in CUST], cu); c2.location = c
    if key == 'cb': topping(c, TS, 6)
    else:
        fx, fy = c[0] + 0.11, c[1] + 0.03
        cyl('pick', (fx, fy, c[2] + 0.17), 0.005, 0.34, M_PICK, v=8)
        fl = plane_img('flag_' + key, (fx + 0.12, fy, c[2] + 0.28), 0.24, 0.137, os.path.join(SIGNS, 'flag_' + key + '.png'), emit=0.2); fl.rotation_euler[0] = math.radians(62)
ml = bpy.data.lights.new('map_key', 'AREA'); ml.energy = 140; ml.size = 2.2; ml.color = (1.0, 0.86, 0.7)
mlo = bpy.data.objects.new('map_key', ml); bpy.context.collection.objects.link(mlo); mlo.location = (MAPC[0] - 0.6, MAPC[1] - 1.4, 3.2)
mlo.rotation_euler = (Vector(MAPC) - mlo.location).to_track_quat('-Z', 'Y').to_euler()
# steam: soft rising wisps (alpha noise planes) over the hero tart
M_STEAM = bpy.data.materials.new('steam'); M_STEAM.use_nodes = True; nt = M_STEAM.node_tree; N = nt.nodes; Lk = nt.links.new
N.clear(); out = N.new('ShaderNodeOutputMaterial'); tr = N.new('ShaderNodeBsdfTransparent'); em = N.new('ShaderNodeBsdfTranslucent')
em.inputs['Color'].default_value = (1, 0.98, 0.95, 1); mx = N.new('ShaderNodeMixShader')
tc = N.new('ShaderNodeTexCoord'); sn = N.new('ShaderNodeTexNoise'); sn.noise_dimensions = '4D'; sn.inputs['Scale'].default_value = 4.0; sn.inputs['Detail'].default_value = 3
Lk(tc.outputs['UV'], sn.inputs['Vector']); gr = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['UV'], gr.inputs['Vector'])
def MM(op, a, b_):
    n = N.new('ShaderNodeMath'); n.operation = op
    for k, v in enumerate((a, b_)):
        if isinstance(v, float): n.inputs[k].default_value = v
        else: Lk(v, n.inputs[k])
    return n.outputs[0]
vfade = MM('MULTIPLY', MM('SINE', MM('MULTIPLY', gr.outputs['Y'], 3.14159), 0.0), 1.0)
hfade = MM('SINE', MM('MULTIPLY', gr.outputs['X'], 3.14159), 0.0)
dens = MM('MULTIPLY', MM('MULTIPLY', MM('MINIMUM', MM('MAXIMUM', MM('MULTIPLY', MM('SUBTRACT', sn.outputs['Fac'], 0.40), 4.0), 0.0), 1.0), MM('MULTIPLY', vfade, hfade)), 0.45)
fadeN = N.new('ShaderNodeValue'); fadeN.name = 'steam_fade'; dens = MM('MULTIPLY', dens, fadeN.outputs[0])
Lk(MM('MINIMUM', dens, 0.8), mx.inputs['Fac']); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], out.inputs['Surface'])
M_STEAM.blend_method = 'BLEND'
steam = []
for k in range(3):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(HERO[0] + (k - 1) * 0.012, HERO[1], HERO[2] + 0.07)); o = bpy.context.object
    o.scale = (0.08, 0.16, 1); o.data.materials.append(M_STEAM); o.visible_shadow = False; steam.append(o)
for nm, loc, rz in (('croissant', (-0.55, -0.32, 1.012), 0.4), ('croissant', (-0.78, -0.25, 1.012), 2.1), ('hamburger_buns', (1.25, -0.3, 1.012), 0.0),
                    ('tea_set_01', (-1.6, -0.3, 1.012), 0.8)):
    try: gltf(nm, loc, rz)
    except Exception as e: print('gltf fail', nm, e)
for k, (cx, cy) in enumerate(((2.9, -1.2), (2.9, -1.55), (-2.7, -1.3))):
    try: gltf('plastic_crate_01', (cx, cy, 0.15 + (0.27 if k == 1 else 0)), 0.1 * k, 1.6)
    except Exception as e: print('gltf fail crate', e)
# awning over the hero shop (red/white stripes)
aw = bpy.data.materials.new('awning'); aw.use_nodes = True; nt = aw.node_tree; b = nt.nodes['Principled BSDF']
wv = nt.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 7; wv.inputs['Distortion'].default_value = 0
rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'; rp.color_ramp.elements[0].color = (0.35, 0.02, 0.06, 1); rp.color_ramp.elements[1].position = 0.5
rp.color_ramp.elements[1].color = (0.8, 0.81, 0.84, 1); tcx = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tcx.outputs['Generated'], wv.inputs['Vector'])
nt.links.new(wv.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
a_ = box('awning', (0.5, -0.9, 3.1), (7.2, 1.7, 0.05), aw); a_.rotation_euler[0] = math.radians(-16)

# ---------------------------------------------------------------- tram (HK double-decker, green), minibus (red/cream), overhead wire
def vehicle(kind):
    root = bpy.data.objects.new(kind, None); bpy.context.collection.objects.link(root)
    def part(o): o.parent = root; return o
    if kind == 'tram':
        G = mat('tram_green', (0.02, 0.42, 0.18), 0.35, coat=0.8); C = mat('tram_cream', (0.95, 0.9, 0.75), 0.4); Gl = mat('tram_glass', (0.06, 0.09, 0.1), 0.05)
        part(box('t_low', (0, 0, 1.25), (12, 2.4, 2.1), G, 0.05)); part(box('t_band', (0, 0, 2.35), (12.02, 2.42, 0.25), C))
        part(box('t_up', (0, 0, 3.45), (12, 2.4, 1.95), G, 0.05)); part(box('t_roof', (0, 0, 4.48), (11.6, 2.2, 0.14), C, 0.04))
        for z_ in (1.55, 3.55):
            for xi in range(9): part(box('t_win', (-5.0 + xi * 1.25, -1.21, z_), (0.95, 0.02, 0.8), Gl))
        ad = mat('tram_ad', (0.98, 0.78, 0.1), 0.4); part(box('t_ad', (0, -1.215, 2.85), (6.0, 0.02, 0.55), ad))
        part(cyl('t_pole', (1.5, 0, 5.3), 0.03, 2.2, M_POLE, rot=(0, math.radians(60), 0)))
        part(box('t_skirt', (0, 0, 0.18), (11.8, 2.3, 0.3), M_DARK))
    else:
        R = mat('mb_red', (0.78, 0.04, 0.04), 0.3, coat=0.8); C = mat('mb_cream', (0.96, 0.93, 0.84), 0.35, coat=0.6); Gl = mat('mb_glass', (0.06, 0.09, 0.1), 0.05)
        part(box('m_body', (0, 0, 1.1), (6.8, 2.1, 1.6), C, 0.18)); part(box('m_roof', (0, 0, 2.05), (6.4, 2.0, 0.35), R, 0.12))
        part(box('m_stripe', (0, 0, 0.62), (6.82, 2.12, 0.2), R)); part(box('m_win', (0.2, -1.06, 1.5), (5.6, 0.02, 0.6), Gl))
        part(box('m_wind', (-3.41, 0, 1.45), (0.02, 1.9, 0.75), Gl))
        for wx in (-2.3, 2.3):
            for wy in (-1.0, 1.0): part(cyl('m_wheel', (wx, wy, 0.36), 0.36, 0.28, M_DARK, rot=(math.pi / 2, 0, 0)))
    return root
tram = vehicle('tram'); bus = vehicle('minibus')
for x_ in range(-60, 61, 14):
    cyl('wire_pole', (x_, -3.85, 3.2), 0.09, 6.4, M_POLE)
    box('wire_arm', (x_, -5.2, 6.15), (0.08, 2.8, 0.08), M_POLE)
cyl('wire', (0, TRAM_Y, 6.1), 0.012, 140, M_POLE, rot=(0, math.pi / 2, 0), v=8)

# ---------------------------------------------------------------- walkers: simple stylised figures, no faces
SKIN = [(0.85, 0.62, 0.45), (0.72, 0.5, 0.36), (0.9, 0.72, 0.56)]
SHIRT = [(0.95, 0.25, 0.2), (0.15, 0.45, 0.9), (0.98, 0.8, 0.1), (0.2, 0.7, 0.45), (0.95, 0.5, 0.75), (0.98, 0.98, 0.95), (0.4, 0.3, 0.8)]
PANTS = [(0.1, 0.12, 0.2), (0.25, 0.22, 0.2), (0.55, 0.5, 0.42), (0.08, 0.08, 0.08)]
walkers = []
for k in range(14):
    root = bpy.data.objects.new(f'walker{k}', None); bpy.context.collection.objects.link(root)
    sk, shc, pc = mat('sk', random.choice(SKIN), 0.5), mat('sh', SHIRT[k % len(SHIRT)], 0.6), mat('pa', random.choice(PANTS), 0.7)
    hc = mat('hair', (0.04, 0.03, 0.03), 0.5)
    t = box('torso', (0, 0, 1.2), (0.36, 0.22, 0.56), shc, 0.08); t.parent = root
    h = cyl('head', (0, 0, 1.62), 0.105, 0.24, sk, v=20); h.parent = root
    hr = cyl('hair', (0, 0.01, 1.71), 0.11, 0.08, hc, v=20); hr.parent = root
    legs = []
    for sx in (-0.09, 0.09):
        piv = bpy.data.objects.new('hip', None); bpy.context.collection.objects.link(piv); piv.parent = root; piv.location = (sx, 0, 0.92)
        lg = cyl('leg', (0, 0, -0.45), 0.065, 0.9, pc, v=12); lg.parent = piv; legs.append(piv)
    arms = []
    for sx in (-0.23, 0.23):
        piv = bpy.data.objects.new('sho', None); bpy.context.collection.objects.link(piv); piv.parent = root; piv.location = (sx, 0, 1.44)
        ar = cyl('arm', (0, 0, -0.27), 0.05, 0.56, shc, v=10); ar.parent = piv; arms.append(piv)
    d = random.choice([-1, 1]); y = random.uniform(-3.4, -2.6)
    walkers.append(dict(root=root, legs=legs, arms=arms, d=d, y=y, x0=random.uniform(-16, 16), v=random.uniform(0.045, 0.062), ph=random.uniform(0, 6.28), sc=random.uniform(0.92, 1.06)))

queue = []
for k in range(9):                                     # the queue: facing the counter end (+x), idle sway
    root = bpy.data.objects.new(f'q{k}', None); bpy.context.collection.objects.link(root)
    sk, shc, pc = mat('sk', random.choice(SKIN), 0.5), mat('sh', SHIRT[(k * 3 + 1) % len(SHIRT)], 0.6), mat('pa', random.choice(PANTS), 0.7)
    t = box('torso', (0, 0, 1.2), (0.36, 0.22, 0.56), shc, 0.08); t.parent = root
    h = cyl('head', (0, 0, 1.62), 0.105, 0.24, sk, v=20); h.parent = root
    hr = cyl('hair', (0, 0.01, 1.71), 0.11, 0.08, mat('hair', (0.04, 0.03, 0.03), 0.5), v=20); hr.parent = root
    for sx in (-0.09, 0.09): lg = cyl('leg', (sx, 0, 0.47), 0.065, 0.9, pc, v=12); lg.parent = root
    for sx in (-0.23, 0.23): ar = cyl('arm', (sx, 0, 1.17), 0.05, 0.56, shc, v=10); ar.parent = root
    if k % 3 == 1: bg = box('bag', (0.0, 0.16, 1.15), (0.26, 0.1, 0.32), mat('bag', (0.9, 0.85, 0.7), 0.6), 0.02); bg.parent = root
    root.location = (0.9 - 0.72 * k + random.uniform(-0.08, 0.08), -1.62 + random.uniform(-0.1, 0.1), 0.15)
    root.rotation_euler = (0, 0, -math.pi / 2 + random.uniform(-0.25, 0.25)); s_ = random.uniform(0.9, 1.06); root.scale = (s_,) * 3
    queue.append(dict(root=root, ph=random.uniform(0, 6.28), rz=root.rotation_euler[2]))

# ---------------------------------------------------------------- light: warm late-afternoon sun + Nishita sky + shop glow
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; wn = W.node_tree.nodes
sky = wn.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(14); sky.sun_rotation = math.radians(-35); sky.sun_disc = False
sky.air_density = 2.0; sky.dust_density = 3.0
W.node_tree.links.new(sky.outputs['Color'], wn['Background'].inputs['Color']); wn['Background'].inputs['Strength'].default_value = 0.32
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.6; sun.color = (1.0, 0.7, 0.45); sun.angle = math.radians(1.5)
so = bpy.data.objects.new('sun', sun); bpy.context.collection.objects.link(so); so.rotation_euler = Euler((math.radians(72), 0, math.radians(-35)), 'XYZ')
for lx in (-1.8, 0.0, 1.8):
    ld = bpy.data.lights.new('shopl', 'AREA'); ld.energy = 90; ld.size = 1.2; ld.color = (1.0, 0.74, 0.48)
    lo = bpy.data.objects.new('shopl', ld); bpy.context.collection.objects.link(lo); lo.location = (lx, 0.6, 3.9)
kd = bpy.data.lights.new('key_tart', 'AREA'); kd.energy = 2.2; kd.size = 0.3; kd.color = (1.0, 0.88, 0.72)
ko = bpy.data.objects.new('key_tart', kd); bpy.context.collection.objects.link(ko); ko.location = (HERO[0] + 0.05, HERO[1] + 0.32, HERO[2] + 0.36)
ko.rotation_euler = (Vector(HERO) - ko.location).to_track_quat('-Z', 'Y').to_euler()

# ---------------------------------------------------------------- render settings
camd = bpy.data.cameras.new('cam'); camo = bpy.data.objects.new('cam', camd); bpy.context.collection.objects.link(camo); S.camera = camo
camd.sensor_fit = 'VERTICAL'; camd.sensor_height = 24.0; camd.dof.use_dof = True; camd.clip_start = 0.01; camd.clip_end = 400
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = int(os.environ.get('SAMPLES', '40') or 40)
S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'; S.cycles.max_bounces = 4; S.cycles.transparent_max_bounces = 12
S.cycles.caustics_reflective = S.cycles.caustics_refractive = False; S.cycles.blur_glossy = 1.0
S.render.resolution_x, S.render.resolution_y = 1080, 1920; S.render.resolution_percentage = int(os.environ.get('PCT', '100') or 100)
S.render.fps = FPS; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'; S.view_settings.exposure = -0.35
S.render.use_persistent_data = True; S.cycles.adaptive_threshold = 0.03
S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2; S.cycles.transmission_bounces = 2
S.render.film_transparent = False

def set_frame(f):
    S.frame_set(f)
    P, T, L = cam(f); camo.location = P; camo.rotation_euler = (Vector(T) - Vector(P)).to_track_quat('-Z', 'Y').to_euler()
    camd.lens = L; camd.dof.focus_distance = length(sub(T, P)); camd.dof.aperture_fstop = fstop(f, P, T, L)
    tram.location = (tram_x(f), TRAM_Y, 0.0); bus.location = (bus_x(f), BUS_Y, 0.0); bus.rotation_euler[2] = 0.0
    dz = tray_drop(f); tray.location[2] = TRAY[2] - 0.004 + dz
    for o_ in tarts + shells: o_.location[2] = TRAY[2] + dz
    wv_ = wobble(f)
    for c_ in tarts:
        a = wv_ * (1.0 if c_ is hero_custard else 0.7); c_.scale = (1 - 0.035 * a, 1 - 0.035 * a, 1 + 0.16 * a)
    tsec = f / FPS
    for k, o in enumerate(steam):
        o.location = (HERO[0] + (k - 1) * 0.014 + 0.004 * math.sin(tsec * 2 + k), HERO[1], HERO[2] + 0.075 + 0.012 * ((tsec * 0.6 + k * 0.33) % 1))
        o.rotation_euler = (Vector(P) - o.location).to_track_quat('Z', 'Y').to_euler()
    M_STEAM.node_tree.nodes['steam_fade'].outputs[0].default_value = 1.0 if f < 82 else 0.0
    for q in queue: q['root'].rotation_euler = (0.025 * math.sin(f * 0.11 + q['ph']), 0, q['rz'] + 0.06 * math.sin(f * 0.05 + q['ph']))
    for n in M_STEAM.node_tree.nodes:
        if n.type == 'TEX_NOISE': n.inputs['W'].default_value = tsec * 0.7
    for wk in walkers:
        x_ = wk['x0'] + wk['d'] * wk['v'] * f; x_ = (x_ + 16) % 32 - 16; ph = wk['ph'] + f * wk['v'] * 5.2
        r = wk['root']; r.location = (x_, wk['y'], 0.15 + 0.025 * abs(math.sin(ph))); r.rotation_euler = (0, 0, 0 if wk['d'] > 0 else math.pi)
        r.rotation_euler[2] += math.pi / 2 * (-1); r.scale = (wk['sc'],) * 3
        sw = math.radians(26) * math.sin(ph)
        wk['legs'][0].rotation_euler = (sw, 0, 0); wk['legs'][1].rotation_euler = (-sw, 0, 0)
        wk['arms'][0].rotation_euler = (-sw * 0.8, 0, 0); wk['arms'][1].rotation_euler = (sw * 0.8, 0, 0)
        if length(sub(tuple(r.location), P)) < 2.0: r.scale = (1e-4,) * 3      # never block the lens
        if shot_i(f) == 8 and x_ > -0.8: r.scale = (1e-4,) * 3                  # low queue shot: keep the foreground clear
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
        t0 = time.time(); set_frame(f); S.render.filepath = os.path.abspath(f'frames/f{f:04d}.png'); bpy.ops.render.render(write_still=True)
        print(f'MINI frame {f} {time.time() - t0:.1f}s', flush=True)
main()
