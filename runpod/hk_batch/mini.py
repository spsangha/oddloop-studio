"""HK render library - shared Blender 4.2 kit (tilt-shift miniature style).
Everything is procedural or built from free public data fetched by fetch.py.
Seamless loops: every animated value is a function of phase = frame/NF, so
frame NF+1 == frame 1.
"""
import bpy, bmesh, math, os, json, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
DATA = os.environ.get('HKB_DATA', os.path.join(os.getcwd(), 'data'))
NF = int(os.environ.get('NF', '96'))
FONT = os.path.join(REPO, 'hk/third_party/fonts/jf-openhuninn/jf-openhuninn-2.1.ttf')
TAU = 2 * math.pi
_mats = {}
_font = None


def reset(seed=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    global _font
    _font = None
    random.seed(seed)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, NF
    sc.render.fps = 24
    return sc


def hexc(h, a=1.0):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (c[0], c[1], c[2], a)


# ------------------------------------------------------------------ materials
def M(name, col='#cccccc', rough=0.55, metal=0.0, emit=0.0, ecol=None, transm=0.0, alpha=1.0, coat=0.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = hexc(col)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if coat:
        p.inputs['Coat Weight'].default_value = coat
    if transm:
        p.inputs['Transmission Weight'].default_value = transm
    if alpha < 1:
        p.inputs['Alpha'].default_value = alpha
    if emit:
        p.inputs['Emission Color'].default_value = hexc(ecol or col)
        p.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = hexc(col)
    _mats[name] = m
    return m


def tower_mat(name, night=False, win='#2f4a5e', lit='#ffd9a0', floor_h=3.2, bay=2.2, litfrac=0.45, wall_attr='bcol'):
    """Facade with window grid. Wall colour comes from the per-face colour attribute."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    p = N['Principled BSDF']
    geo = N.new('ShaderNodeNewGeometry')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
    add = N.new('ShaderNodeMath'); add.operation = 'ADD'
    L.new(sep.outputs[0], add.inputs[0]); L.new(sep.outputs[1], add.inputs[1])
    comb = N.new('ShaderNodeCombineXYZ'); L.new(add.outputs[0], comb.inputs[0]); L.new(sep.outputs[2], comb.inputs[1])
    br = N.new('ShaderNodeTexBrick'); L.new(comb.outputs[0], br.inputs['Vector'])
    br.offset = 0.0; br.squash = 1.0
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = bay
    br.inputs['Row Height'].default_value = floor_h
    br.inputs['Mortar Size'].default_value = 0.55
    br.inputs['Mortar Smooth'].default_value = 0.0
    br.inputs['Bias'].default_value = (litfrac - 0.5) * 2 if night else 0.0
    attr = N.new('ShaderNodeAttribute'); attr.attribute_name = wall_attr; attr.attribute_type = 'GEOMETRY'
    wc = hexc(win); lc = hexc(lit)
    br.inputs['Color1'].default_value = lc if night else wc
    br.inputs['Color2'].default_value = (0.02, 0.025, 0.03, 1) if night else (wc[0] * 1.4, wc[1] * 1.4, wc[2] * 1.5, 1)
    # roof/ground faces (normal z) -> wall colour only
    nz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], nz.inputs[0])
    ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(nz.outputs[2], ab.inputs[0])
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
    L.new(ab.outputs[0], gt.inputs[0])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
    L.new(br.outputs['Fac'], mx.inputs[0]); L.new(gt.outputs[0], mx.inputs[1])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    L.new(mx.outputs[0], mix.inputs['Factor'])
    L.new(br.outputs['Color'], mix.inputs[6])
    if night:
        dk = N.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; dk.inputs['Factor'].default_value = 1.0
        L.new(attr.outputs['Color'], dk.inputs[6]); dk.inputs[7].default_value = (0.3, 0.3, 0.34, 1)
        L.new(dk.outputs[2], mix.inputs[7])
    else:
        L.new(attr.outputs['Color'], mix.inputs[7])
    L.new(mix.outputs[2], p.inputs['Base Color'])
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    L.new(mx.outputs[0], inv.inputs[1])
    rmap = N.new('ShaderNodeMapRange'); L.new(inv.outputs[0], rmap.inputs[0])
    rmap.inputs[3].default_value = 0.7; rmap.inputs[4].default_value = 0.08
    L.new(rmap.outputs[0], p.inputs['Roughness'])
    if night:
        em = N.new('ShaderNodeMath'); em.operation = 'MULTIPLY'; em.inputs[1].default_value = 1.6
        L.new(inv.outputs[0], em.inputs[0])
        L.new(br.outputs['Color'], p.inputs['Emission Color'])
        L.new(em.outputs[0], p.inputs['Emission Strength'])
    _mats[name] = m
    return m


def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def mesh_obj(name, bm, mats, coll=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        for pl in me.polygons:
            pl.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    return link(ob, coll)


def boxes(name, items, mats, coll=None, bevel=0.0):
    """items: (x,y,z, sx,sy,sz, mat_index[, rz_deg]) - z is the BOTTOM of the box."""
    bm = bmesh.new()
    for it in items:
        x, y, z, sx, sy, sz, mi = it[:7]
        rz = math.radians(it[7]) if len(it) > 7 else 0.0
        r = bmesh.ops.create_cube(bm, size=1.0)
        vs = r['verts']
        for v in vs:
            v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
            v.co.z += sz / 2
            if rz:
                cx, cy = v.co.x, v.co.y
                v.co.x = cx * math.cos(rz) - cy * math.sin(rz); v.co.y = cx * math.sin(rz) + cy * math.cos(rz)
            v.co.x += x; v.co.y += y; v.co.z += z
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = mi
    ob = mesh_obj(name, bm, mats, coll)
    if bevel:
        bv = ob.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
    return ob


def cyl(name, x, y, z, r, h, mat, coll=None, seg=16, r2=None, axis='Z', rot=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    for v in bm.verts:
        v.co.z += h / 2
        if axis == 'X':
            v.co.x, v.co.z = v.co.z, v.co.x
        elif axis == 'Y':
            v.co.y, v.co.z = v.co.z, v.co.y
        if rot:
            cx, cy = v.co.x, v.co.y
            v.co.x = cx * math.cos(rot) - cy * math.sin(rot); v.co.y = cx * math.sin(rot) + cy * math.cos(rot)
        v.co += Vector((x, y, z))
    return mesh_obj(name, bm, [mat], coll, smooth=True)


def sph(name, x, y, z, r, mat, coll=None, sz=1.0, seg=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
    for v in bm.verts:
        v.co.z *= sz
        v.co += Vector((x, y, z))
    return mesh_obj(name, bm, [mat], coll, smooth=True)


def text(name, s, x, y, z, size, mat, coll=None, rx=90, rz=0, align='CENTER', extrude=0.02):
    global _font
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s
    if _font is None and os.path.exists(FONT):
        _font = bpy.data.fonts.load(FONT)
    if _font:
        cu.font = _font
    cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = extrude
    ob = bpy.data.objects.new(name, cu); ob.data.materials.append(mat)
    ob.location = (x, y, z); ob.rotation_euler = (math.radians(rx), 0, math.radians(rz))
    return link(ob, coll)


def ground(name, sx, sy, mat, x=0, y=0, z=0):
    return boxes(name, [(x, y, z - 0.2, sx, sy, 0.2, 0)], [mat])


# --------------------------------------------------------------- assets/instances
def asset(name):
    c = bpy.data.collections.new('A_' + name)
    return c


def place(coll, loc=(0, 0, 0), rz=0.0, s=1.0, parent=None, name=None):
    e = bpy.data.objects.new(name or ('I_' + coll.name), None)
    e.instance_type = 'COLLECTION'; e.instance_collection = coll
    e.location = loc; e.rotation_euler = (0, 0, math.radians(rz)); e.scale = (s, s, s)
    link(e)
    if parent:
        e.parent = parent
    return e


def empty(name, loc=(0, 0, 0), rz=0.0):
    e = bpy.data.objects.new(name, None); e.location = loc
    e.rotation_euler = (0, 0, math.radians(rz))
    return link(e)


def drive(ob, path, idx, expr):
    fc = ob.driver_add(path, idx) if idx is not None else ob.driver_add(path)
    fc.driver.type = 'SCRIPTED'; fc.driver.expression = expr
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    return fc


def lane(assets, start, rz, Ltot, d, sp=None, z=0.0, pitch=0.0, flip=False, bob=0.0, jy=0.0, seed=11, phase=0.0):
    """Seamless traffic lane. Every asset gets its own sub-lane of identical copies spaced `sp`
    (default d); each copy moves d metres per loop (d must be a multiple of sp) and wraps over
    Ltot (rounded to a multiple of sp). Assets are phase-shifted so they interleave.
    Root empty at `start`, heading rz (deg), pitched up by `pitch` (deg)."""
    rnd = random.Random(seed)
    sp = sp or d
    n = max(1, int(round(Ltot / sp))); Lt = n * sp
    root = empty('lane', start)
    root.rotation_euler = (0, -math.radians(pitch), math.radians(rz))
    na = len(assets)
    for j, a in enumerate(assets):
        y = rnd.uniform(-jy, jy) if jy else 0.0
        bph = rnd.random() * TAU       # one bob phase per sub-lane (copies must be identical for a seamless wrap)
        for i in range(n):
            off = i * sp + (j + phase) * sp / na
            e = place(a, (0, y, z), 180 if flip else 0, parent=root)
            drive(e, 'location', 0, '((%.4f + %.4f*frame/%d) %% %.4f) - %.4f' % (off, d, NF, Lt, Lt / 2))
            if bob:
                steps = max(1, int(round(d / 0.7)))
                drive(e, 'location', 2, '%.3f + %.4f*abs(sin(%.4f + %d*pi*frame/%d))' % (z, bob, bph + i * steps * math.pi * sp / d, steps, NF))
    return root


def walkers(people, start, rz, Ltot, d=4.8, n_lanes=1, width=1.5, seed=3, flip=False, per_lane=2):
    """People walking along a pavement: each person asset in its own sub-lane spaced d."""
    rnd = random.Random(seed)
    for k in range(n_lanes):
        sel = people[:]
        rnd.shuffle(sel)
        sel = sel[:per_lane]
        sx = start[0] + math.cos(math.radians(rz + 90)) * (k - (n_lanes - 1) / 2) * width
        sy = start[1] + math.sin(math.radians(rz + 90)) * (k - (n_lanes - 1) / 2) * width
        lane(sel, (sx, sy, start[2]), rz, Ltot, d, z=0.0, flip=flip, bob=0.04, jy=0.3, seed=seed + k, phase=rnd.random())


def sway(ob, idx, base, amp, cycles=1, ph=0.0, path='location'):
    drive(ob, path, idx, '%.5f + %.5f*sin(%.5f + %.5f*frame/%d)' % (base, amp, ph, TAU * cycles, NF))


# --------------------------------------------------------------- camera / world
def camera(loc, look, lens=50, tilt=0.012, sway_amp=(0, 0, 0), sway_cycles=1):
    """tilt = aperture radius as a fraction of focus distance (miniature / tilt-shift blur)."""
    cd = bpy.data.cameras.new('Cam'); cd.lens = lens; cd.sensor_width = 36; cd.clip_end = 20000; cd.clip_start = 0.05
    cam = link(bpy.data.objects.new('Cam', cd)); cam.location = loc
    tgt = empty('CamTarget', look)
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    tilt *= float(os.environ.get('TILT', '1'))
    if tilt:
        dist = (Vector(loc) - Vector(look)).length
        cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_blades = 6
        cd.dof.aperture_fstop = max(1e-4, (lens / 1000.0) / (2 * tilt * dist))
    for i, a in enumerate(sway_amp):
        if a:
            if i == 0:
                sway(cam, 0, loc[0], a, sway_cycles)
            elif i == 1:
                sway(cam, 1, loc[1], a, sway_cycles, ph=math.pi / 2)
            else:
                sway(cam, 2, loc[2], a, sway_cycles)
    bpy.context.scene.camera = cam
    return cam


def world(kind='day', strength=1.0, rot=0.0):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; L = nt.links
    bg = N['Background']
    hd = {'day': 'kloofendal_48d_partly_cloudy_puresky', 'dusk': 'qwantani_dusk_2_puresky', 'soft': 'kloppenheim_02'}.get(kind)
    path = None
    if hd:
        for res in ('2k', ''):
            pth = os.path.join(DATA, hd + '.hdr')
            if os.path.exists(pth):
                path = pth
        if path is None and kind != 'day':
            pth = os.path.join(DATA, 'kloofendal_48d_partly_cloudy_puresky.hdr')
            path = pth if os.path.exists(pth) else None
    if kind == 'night':
        sky = N.new('ShaderNodeTexGradient'); tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
        mp.inputs['Rotation'].default_value = (0, math.radians(-90), 0)
        L.new(tc.outputs['Generated'], mp.inputs[0]); L.new(mp.outputs[0], sky.inputs[0])
        ramp = N.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = hexc('#3a3f6b'); ramp.color_ramp.elements[1].color = hexc('#0b1230')
        L.new(sky.outputs[0], ramp.inputs[0]); L.new(ramp.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = strength * 0.25
    elif path:
        env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(path)
        tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
        mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot))
        L.new(tc.outputs['Generated'], mp.inputs[0]); L.new(mp.outputs[0], env.inputs[0])
        L.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    else:
        sk = N.new('ShaderNodeTexSky'); sk.sky_type = 'NISHITA'
        sk.sun_elevation = math.radians(4 if kind == 'dusk' else 35); sk.sun_rotation = math.radians(rot)
        L.new(sk.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength * 0.3
    return w


def sun(rx=50, rz=30, strength=3.5, col='#fff1dc', angle=2.0):
    ld = bpy.data.lights.new('Sun', 'SUN'); ld.energy = strength; ld.color = hexc(col)[:3]; ld.angle = math.radians(angle)
    s = link(bpy.data.objects.new('Sun', ld)); s.rotation_euler = (math.radians(rx), 0, math.radians(rz))
    return s


def point(loc, energy=50, col='#ffc27a', r=0.1, coll=None):
    ld = bpy.data.lights.new('Pt', 'POINT'); ld.energy = energy; ld.color = hexc(col)[:3]; ld.shadow_soft_size = r
    o = bpy.data.objects.new('Pt', ld); o.location = loc
    return link(o, coll)


def area_light(loc, rot, size, energy, col='#ffffff'):
    ld = bpy.data.lights.new('Ar', 'AREA'); ld.energy = energy; ld.size = size; ld.color = hexc(col)[:3]
    o = link(bpy.data.objects.new('Ar', ld)); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    return o


# --------------------------------------------------------------- water
def water(name, sx, sy, col='#1f6f86', z=0.0, wave=0.25, scale=0.05, x=0, y=0, rough=0.08, speed=1):
    """Plane with a looping wave bump: wave phase = speed*frame/NF*20 (Wave texture phase is
    periodic 2pi in its 'Phase Offset' input)."""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for v in bm.verts:
        v.co.x = v.co.x * sx + x; v.co.y = v.co.y * sy + y; v.co.z = z
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    p = N['Principled BSDF']; p.inputs['Base Color'].default_value = hexc(col); p.inputs['Roughness'].default_value = rough
    p.inputs['Coat Weight'].default_value = 0.3
    tc = N.new('ShaderNodeTexCoord'); bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = wave
    last = None
    for i, (sc, ang) in enumerate(((scale, 0), (scale * 2.3, 60))):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(ang))
        mp.inputs['Scale'].default_value = (sc, sc, sc)
        L.new(tc.outputs['Object'], mp.inputs[0])
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.wave_profile = 'SIN'
        wv.inputs['Distortion'].default_value = 4.0; wv.inputs['Detail'].default_value = 3.0
        L.new(mp.outputs[0], wv.inputs['Vector'])
        fc = wv.inputs['Phase Offset'].driver_add('default_value')
        fc.driver.expression = '%s*2*pi*frame/%d' % (speed * (1 if i == 0 else -2), NF)
        if last is None:
            last = wv.outputs['Fac']
        else:
            mx = N.new('ShaderNodeMath'); mx.operation = 'ADD'
            L.new(last, mx.inputs[0]); L.new(wv.outputs['Fac'], mx.inputs[1]); last = mx.outputs[0]
    L.new(last, bump.inputs['Height']); L.new(bump.outputs[0], p.inputs['Normal'])
    return mesh_obj(name, bm, [m])


# --------------------------------------------------------------- data-driven pieces
def load_json(n):
    p = os.path.join(DATA, n)
    if os.path.exists(p):
        try:
            return json.load(open(p))
        except Exception:
            return None
    return None


PASTEL = ['#e9e3d5', '#d9d4c7', '#c9d3d6', '#e6d2b8', '#b9c7c9', '#efe9de', '#cfc2ae', '#a9b8c0', '#dcc7b4', '#bfcbd0']


def city(name, area, clip, mat, h_scale=1.0, min_h=0.0, palette=PASTEL, fallback=True, max_n=12000, z0=0.0, dem=None):
    """Extrude OSM buildings (fetched) inside clip=(x0,y0,x1,y1) metres. Procedural blocks if no data."""
    d = load_json('bld_%s.json' % area)
    bm = bmesh.new(); col = bm.faces.layers.float_color.new('bcol')
    x0, y0, x1, y1 = clip; n = 0
    items = []
    if d:
        for b in d['b']:
            pts = b['p']
            cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
            if x0 <= cx <= x1 and y0 <= cy <= y1 and b['h'] >= min_h:
                items.append((pts, b['h'], b['mh']))
    if not items and fallback:
        rnd = random.Random(7)
        for i in range(int((x1 - x0) * (y1 - y0) / 1800)):
            cx, cy = rnd.uniform(x0, x1), rnd.uniform(y0, y1); w, dd = rnd.uniform(14, 34), rnd.uniform(14, 30)
            h = rnd.choice([20, 35, 50, 70, 90, 120, 160, 220]) * rnd.uniform(0.7, 1.1)
            items.append(([(cx - w / 2, cy - dd / 2), (cx + w / 2, cy - dd / 2), (cx + w / 2, cy + dd / 2), (cx - w / 2, cy + dd / 2)], h, 0))
    rnd = random.Random(3)
    D = load_json('dem_%s.json' % dem) if dem else None
    zbase = z0
    for pts, h, mh in items[:max_n]:
        if D:
            cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
            zbase = max(dem_height(D, cx, cy), z0)
        if len(pts) > 2 and pts[0] == pts[-1]:
            pts = pts[:-1]
        if len(pts) < 3:
            continue
        zt = zbase + max(h, mh + 3) * h_scale; zb = zbase + mh * h_scale
        if sum(pts[k][0] * pts[(k + 1) % len(pts)][1] - pts[(k + 1) % len(pts)][0] * pts[k][1] for k in range(len(pts))) < 0:
            pts = pts[::-1]          # counter-clockwise => outward side normals
        bot = [bm.verts.new((p[0], p[1], zb)) for p in pts]
        top = [bm.verts.new((p[0], p[1], zt)) for p in pts]
        c = hexc(rnd.choice(palette))
        try:
            fs = [bm.faces.new(top)]
            for k in range(len(pts)):
                k2 = (k + 1) % len(pts)
                fs.append(bm.faces.new((bot[k], bot[k2], top[k2], top[k])))
        except ValueError:
            continue
        for ff in fs:
            ff[col] = c
        n += 1
    ob = mesh_obj(name, bm, [mat])
    return ob, n


def terrain(name, dem, mat, clip=None, step=1, z_scale=1.0, sea=0.0, skirt=True, sink=None):
    """sink: heights below this become -6 m (SRTM sea noise sits around 0-1.5 m)."""
    d = load_json('dem_%s.json' % dem)
    if not d:
        return None
    nx, ny, Z = d['nx'], d['ny'], d['z']
    dx = (d['x1'] - d['x0']) / nx; dy = (d['y1'] - d['y0']) / ny
    bm = bmesh.new(); grid = {}
    rows = range(0, ny, step); cols = range(0, nx, step)
    for r in rows:
        for c in cols:
            x = d['x0'] + (c + 0.5) * dx; y = d['y0'] + (r + 0.5) * dy
            if clip and not (clip[0] - 2 * dx * step <= x <= clip[2] + 2 * dx * step and clip[1] - 2 * abs(dy) * step <= y <= clip[3] + 2 * abs(dy) * step):
                continue
            z = Z[r][c]
            if sink is not None and z < sink:
                z = -6.0
            z = (max(z, -8) - sea) * z_scale
            grid[(r, c)] = bm.verts.new((x, y, z))
    for r in rows:
        for c in cols:
            q = [(r, c), (r, c + step), (r + step, c + step), (r + step, c)]
            if all(k in grid for k in q):
                try:
                    bm.faces.new([grid[k] for k in q])
                except ValueError:
                    pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    ob = mesh_obj(name, bm, [mat], smooth=True)
    return ob


def dem_height(dem, x, y):
    d = load_json('dem_%s.json' % dem) if isinstance(dem, str) else dem
    if not d:
        return 0.0
    c = int((x - d['x0']) / (d['x1'] - d['x0']) * d['nx']); r = int((y - d['y0']) / (d['y1'] - d['y0']) * d['ny'])
    c = min(max(c, 0), d['nx'] - 1); r = min(max(r, 0), d['ny'] - 1)
    return d['z'][r][c]


def land_mat(name='land', low='#7fa35a', high='#5d7f45', rock='#a39a83', sand=None, sea_z=0.0):
    """Height + slope tinted land: sand at shore, grass, rock on steep slopes."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    p = N['Principled BSDF']; p.inputs['Roughness'].default_value = 0.9
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
    nz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], nz.inputs[0])
    hr = N.new('ShaderNodeMapRange'); L.new(sep.outputs[2], hr.inputs[0]); hr.inputs[1].default_value = sea_z + 2; hr.inputs[2].default_value = sea_z + 380
    cr = N.new('ShaderNodeValToRGB'); L.new(hr.outputs[0], cr.inputs[0])
    els = cr.color_ramp.elements
    els[0].color = hexc(sand or low); els[0].position = 0.0
    if sand:
        e = els.new(0.02); e.color = hexc(low)
    els[len(els) - 1].color = hexc(high)
    noise = N.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 0.08
    L.new(geo.outputs['Position'], noise.inputs['Vector'])
    mixn = N.new('ShaderNodeMix'); mixn.data_type = 'RGBA'; mixn.inputs['Factor'].default_value = 0.18
    L.new(cr.outputs[0], mixn.inputs[6]); L.new(noise.outputs['Color'], mixn.inputs[7])
    sl = N.new('ShaderNodeMapRange'); L.new(nz.outputs[2], sl.inputs[0]); sl.inputs[1].default_value = 0.72; sl.inputs[2].default_value = 0.6
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; L.new(sl.outputs[0], mix.inputs['Factor'])
    L.new(mixn.outputs[2], mix.inputs[6]); mix.inputs[7].default_value = hexc(rock)
    L.new(mix.outputs[2], p.inputs['Base Color'])
    _mats[name] = m
    return m


def trees(name, pts, coll=None, col='#4f7a3a', h=(4, 9), seed=5):
    """Lollipop / cone toy trees - one mesh."""
    rnd = random.Random(seed); bm = bmesh.new()
    for (x, y, z) in pts:
        s = rnd.uniform(*h)
        r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s * 0.42)
        for v in r['verts']:
            v.co.z *= 1.15; v.co += Vector((x, y, z + s * 0.62))
        r2 = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=s * 0.06, radius2=s * 0.05, depth=s * 0.5)
        for v in r2['verts']:
            v.co += Vector((x, y, z + s * 0.25))
        for f in {f for v in r2['verts'] for f in v.link_faces}:
            f.material_index = 1
    return mesh_obj(name, bm, [M('tree_' + col, col, 0.8), M('trunk', '#6b4a32', 0.8)], coll)


# --------------------------------------------------------------- people (figurines)
SHIRTS = ['#d9473b', '#2f6fb0', '#f0c419', '#ffffff', '#3b8f5a', '#222831', '#e78fb3', '#8a6fd1', '#f08a24', '#7ec4cf']


def people_assets(n=8, scale=1.0):
    out = []
    for i in range(n):
        c = asset('person%d' % i)
        sh = M('shirt%d' % i, SHIRTS[i % len(SHIRTS)], 0.7)
        pt = M('pants%d' % (i % 3), ['#2b2d42', '#5c5470', '#b8a88a'][i % 3], 0.7)
        sk = M('skin%d' % (i % 3), ['#f1c9a5', '#d9a77e', '#b07a55'][i % 3], 0.6)
        hr = M('hair%d' % (i % 2), ['#1b1b1b', '#3d2b1f'][i % 2], 0.6)
        s = scale * random.uniform(0.92, 1.06)
        cyl('legs', 0, 0, 0, 0.13 * s, 0.82 * s, pt, c, seg=10)
        cyl('body', 0, 0, 0.8 * s, 0.2 * s, 0.6 * s, sh, c, seg=12, r2=0.17 * s)
        sph('head', 0, 0, 1.58 * s, 0.13 * s, sk, c)
        sph('hair', -0.02 * s, 0, 1.64 * s, 0.135 * s, hr, c, sz=0.7)
        if i % 4 == 1:
            boxes('bag', [(-0.18 * s, 0, 1.0 * s, 0.14 * s, 0.3 * s, 0.4 * s, 0)], [M('bag', '#c7a26b', 0.6)], c)
        if i % 5 == 2:
            cyl('umb', 0.15 * s, 0, 1.75 * s, 0.55 * s, 0.25 * s, M('umb', '#e85d75', 0.5), c, seg=12, r2=0.03)
        out.append(c)
    return out


def crowd(assets, area, n, z=0.0, seed=2, rz=None):
    rnd = random.Random(seed); x0, y0, x1, y1 = area
    for i in range(n):
        place(rnd.choice(assets), (rnd.uniform(x0, x1), rnd.uniform(y0, y1), z), rnd.uniform(0, 360) if rz is None else rz + rnd.uniform(-30, 30))


# --------------------------------------------------------------- vehicles (toy scale, metres)
def _wheels(c, L, W, r=0.45, xs=None):
    tyre = M('tyre', '#1d1d1f', 0.8)
    for x in (xs or (-L * 0.32, L * 0.32)):
        for y in (-W / 2 + 0.12, W / 2 - 0.12):
            cyl('wheel', x, y - 0.15, r, r, 0.3, tyre, c, seg=14, axis='Y')


def bus_asset(name='bus', body='#d8262e', stripe='#f3d23a', roof='#f4f1ea', double=True, L=12.0):
    c = asset(name); W = 2.5; H = 4.4 if double else 3.1
    win = M('glass_dark', '#203241', 0.08, coat=1.0)
    boxes('body', [(0, 0, 0.35, L, W, H - 0.45, 0), (0, 0, H - 0.1, L - 0.2, W - 0.1, 0.1, 2)],
          [M(name + '_body', body, 0.35, coat=0.6), win, M(name + '_roof', roof, 0.5)], c, bevel=0.12)
    rows = [(1.25, 1.0), (3.05, 0.95)] if double else [(1.45, 1.05)]
    items = []
    for z, h in rows:
        items += [(0, W / 2 + 0.01, z, L - 0.9, 0.04, h, 0), (0, -W / 2 - 0.01, z, L - 0.9, 0.04, h, 0),
                  (L / 2 + 0.01, 0, z, 0.04, W - 0.3, h, 0)]
    items += [(0, W / 2 + 0.02, 0.72, L - 0.3, 0.03, 0.22, 1), (0, -W / 2 - 0.02, 0.72, L - 0.3, 0.03, 0.22, 1)]
    boxes('win', items, [win, M(name + '_stripe', stripe, 0.4)], c)
    text('dest', 'A21' if 'a21' in name else ('6' if double else '9A'), L / 2 + 0.05, 0, H - 0.55, 0.42, M('led', '#ffb23a', 0.4, emit=3, ecol='#ffb23a'), c, rx=90, rz=90)
    _wheels(c, L, W, 0.5, (-L * 0.32, L * 0.25, L * 0.36))
    return c


def tram_asset(name='tram', body='#1f6b3a', ad='#f2c14e', L=12.0):
    c = asset(name); W = 2.1
    win = M('glass_dark', '#203241', 0.08, coat=1.0)
    cream = M('tram_cream', '#efe6cf', 0.45)
    boxes('body', [(0, 0, 0.35, L, W, 1.6, 0), (0, 0, 1.95, L, W, 2.25, 1), (0, 0, 4.2, L - 0.3, W - 0.2, 0.22, 2),
                   (0, 0, 1.55, L + 0.04, W + 0.04, 0.12, 3)],
          [M(name + '_ad', ad, 0.4, coat=0.5), M(name + '_body', body, 0.4, coat=0.5), M('tram_roof', '#9fa7a3', 0.6), cream], c, bevel=0.06)
    items = []
    for i in range(7):
        x = -L / 2 + 0.9 + i * (L - 1.8) / 6.0
        for side in (1, -1):
            items += [(x, side * (W / 2 + 0.01), 0.95, 1.1, 0.04, 0.55, 0), (x, side * (W / 2 + 0.01), 2.6, 1.15, 0.04, 0.9, 0)]
    items += [(L / 2 + 0.01, 0, 2.55, 0.04, 1.6, 1.0, 0), (L / 2 + 0.01, 0, 1.0, 0.04, 1.4, 0.6, 0)]
    boxes('win', items, [win], c)
    text('tno', '88', L / 2 + 0.05, 0, 3.75, 0.34, cream, c, rz=90)
    cyl('pole', -L * 0.2, 0, 4.4, 0.04, 2.0, M('steel', '#555a5e', 0.4, metal=1), c, seg=6, axis='X')
    _wheels(c, L, W, 0.38)
    return c


def car_asset(name, body, roof=None, L=4.7, W=1.8, H=1.5, sign=None):
    c = asset(name)
    win = M('glass_dark', '#203241', 0.08, coat=1.0)
    boxes('body', [(0, 0, 0.3, L, W, 0.75, 0), (-0.15, 0, 1.03, L * 0.55, W - 0.12, 0.5, 1)],
          [M(name + '_b', body, 0.3, coat=0.8), M(name + '_r', roof or body, 0.3, coat=0.8)], c, bevel=0.1)
    boxes('glass', [(-0.15, 0, 1.08, L * 0.55 + 0.02, W - 0.08, 0.38, 0)], [win], c)
    if sign:
        boxes('sign', [(-0.1, 0, 1.53, 0.35, 0.6, 0.18, 0)], [M('taxi_sign', '#f6f2e7', 0.4, emit=1.2, ecol='#fff4d6')], c)
    boxes('lights', [(L / 2, W * 0.36, 0.7, 0.04, 0.3, 0.12, 0), (L / 2, -W * 0.36, 0.7, 0.04, 0.3, 0.12, 0)],
          [M('headl', '#fffbe8', 0.2, emit=2.0)], c)
    _wheels(c, L, W, 0.33)
    return c


def minibus_asset(name='minibus', roof='#d42a2a', body='#f3efe2'):
    c = asset(name); L, W, H = 7.0, 2.1, 2.7
    win = M('glass_dark', '#203241', 0.08, coat=1.0)
    boxes('body', [(0, 0, 0.35, L, W, 1.2, 0), (0, 0, 1.55, L, W, 0.85, 1), (0.1, 0, 2.4, L - 0.4, W - 0.1, 0.32, 2)],
          [M(name + '_lo', body, 0.35, coat=0.6), win, M(name + '_roof', roof, 0.35, coat=0.6)], c, bevel=0.14)
    boxes('stripe', [(0, W / 2 + 0.01, 1.0, L - 0.4, 0.03, 0.18, 0), (0, -W / 2 - 0.01, 1.0, L - 0.4, 0.03, 0.18, 0)],
          [M(name + '_st', roof, 0.4)], c)
    boxes('board', [(L / 2 - 0.4, 0, 1.6, 0.04, 1.2, 0.36, 0)], [M('mb_board', '#fbfaf2', 0.5)], c)
    _wheels(c, L, W, 0.36)
    return c


def mtr_car_asset(name='mtr', stripe='#d62f2f', L=22.0):
    c = asset(name); W = 3.1; H = 3.8
    win = M('glass_lit', '#cfe7f2', 0.08, emit=0.8, ecol='#e9f6ff')
    boxes('body', [(0, 0, 0.3, L, W, H, 0)], [M('mtr_steel', '#d7dbde', 0.25, metal=0.8)], c, bevel=0.2)
    items = []
    for i in range(5):
        x = -L / 2 + 2.2 + i * (L - 4.4) / 4
        for s in (1, -1):
            items.append((x, s * (W / 2 + 0.01), 0.55, 1.4, 0.04, 2.3, 1))
            if i < 4:
                items.append((x + (L - 4.4) / 8, s * (W / 2 + 0.01), 1.5, 2.3, 0.04, 1.1, 2))
    items += [(0, W / 2 + 0.02, 3.2, L - 0.6, 0.03, 0.22, 0), (0, -W / 2 - 0.02, 3.2, L - 0.6, 0.03, 0.22, 0)]
    boxes('trim', items, [M(name + '_stripe', stripe, 0.4), M('mtr_door', '#9aa3aa', 0.3, metal=0.6), win], c)
    return c


def ferry_asset(name='star_ferry', L=34.0):
    """Star Ferry: green lower hull, white upper deck, green roof rails, twin-ended."""
    c = asset(name); W = 9.0
    green = M('sf_green', '#1d6b4a', 0.4, coat=0.5); white = M('sf_white', '#f2efe6', 0.45)
    hull = bmesh.new()
    for i, (hw, z) in enumerate(((W / 2 - 0.8, -1.2), (W / 2, 1.2))):
        pass
    r = bmesh.ops.create_cube(hull, size=1.0)
    for v in r['verts']:
        v.co.x *= L; v.co.y *= W; v.co.z = (v.co.z + 0.5) * 2.4 - 1.2
        if v.co.z < 0:
            v.co.y *= 0.8; v.co.x *= 0.9
    hob = mesh_obj('hull', hull, [green], c)
    bv = hob.modifiers.new('bv', 'BEVEL'); bv.width = 1.2; bv.segments = 3
    win = M('glass_dark', '#203241', 0.08, coat=1.0)
    boxes('decks', [(0, 0, 1.2, L - 4, W - 0.6, 2.4, 0), (0, 0, 3.6, L - 5, W - 1.2, 2.3, 0),
                    (0, 0, 5.9, L - 4, W - 0.2, 0.25, 1), (0, 0, 6.15, 3.5, 3.0, 1.6, 0)],
          [white, green], c, bevel=0.15)
    items = []
    for i in range(10):
        x = -L / 2 + 4 + i * (L - 8) / 9
        for s in (1, -1):
            items += [(x, s * ((W - 0.6) / 2 + 0.01), 1.9, 1.6, 0.04, 1.0, 0), (x, s * ((W - 1.2) / 2 + 0.01), 4.3, 1.7, 0.04, 1.1, 0)]
    boxes('win', items, [win], c)
    text('star', '天星', 0, W / 2 - 0.55, 5.45, 0.8, M('sf_text', '#f2efe6', 0.4), c, rz=0)
    text('star2', '天星', 0, -W / 2 + 0.55, 5.45, 0.8, M('sf_text', '#f2efe6', 0.4), c, rz=180)
    return c


def junk_asset(name='junk'):
    c = asset(name)
    wood = M('junk_wood', '#5a3a22', 0.6); sail = M('junk_sail', '#b3262a', 0.75)
    boxes('hull', [(0, 0, -0.6, 16, 4.5, 2.2, 0), (-6.5, 0, 1.6, 3.5, 4.2, 1.2, 0)], [wood], c, bevel=0.5)
    for x, h in ((-2.5, 12), (3.5, 10)):
        cyl('mast', x, 0, 1.5, 0.12, h, wood, c, seg=6)
        sail_items = [(x + 2.2, 0, 2.5 + i * (h - 3) / 5, 4.4 - i * 0.25, 0.08, (h - 3) / 5 - 0.12, 0) for i in range(5)]
        boxes('sail', sail_items, [sail], c)
    return c


def peak_tram_asset(name='peak_tram'):
    c = asset(name); L = 13.0; W = 2.5
    red = M('pt_red', '#b3262a', 0.35, coat=0.6); cream = M('pt_cream', '#f1e7d0', 0.45)
    win = M('glass_lit', '#cfe7f2', 0.08, emit=0.6, ecol='#e9f6ff')
    boxes('body', [(0, 0, 0.3, L, W, 1.2, 0), (0, 0, 1.5, L, W, 1.4, 1), (0, 0, 2.9, L - 0.2, W - 0.1, 0.3, 0)], [red, cream], c, bevel=0.12)
    items = []
    for i in range(6):
        x = -L / 2 + 1.3 + i * (L - 2.6) / 5
        for s in (1, -1):
            items.append((x, s * (W / 2 + 0.01), 1.65, 1.5, 0.04, 1.05, 0))
    boxes('win', items, [win], c)
    _wheels(c, L, W, 0.3)
    return c


def plane_asset(name='plane'):
    c = asset(name)
    w = M('plane_w', '#f4f5f7', 0.3, coat=0.6); t = M('plane_tail', '#1f6e5a', 0.35)
    cyl('fus', -18, 0, 3.0, 2.0, 36, w, c, seg=20, axis='X')
    sph('nose', 18, 0, 3.0, 2.0, w, c, seg=16)
    boxes('wings', [(-1, 0, 2.2, 7, 34, 0.35, 0), (-16, 0, 3.2, 3.5, 12, 0.25, 0), (-16.5, 0, 4.5, 4, 0.35, 6, 1)], [w, t], c)
    for y in (-8, 8):
        cyl('eng', -2, y, 1.0, 1.0, 4, M('eng', '#c9ccd1', 0.3, metal=0.6), c, seg=14, axis='X')
    return c


# --------------------------------------------------------------- HK street set
SIGN_COLS = ['#c9302c', '#f0c419', '#1f6b8f', '#2e8b57', '#f28c28', '#e9e4d8', '#8e3b8f']
SIGN_WORDS = ['茶餐廳', '大押', '藥房', '金行', '涼茶', '粥麵', '雲吞', '燒臘', '士多', '海味', '五金', '眼鏡', '時裝', '找換', '麻雀', '酒家']


def tong_lau_row(name, x0, length, y, side=1, night=False, seed=4, depth=12, floors=(5, 9), signs=True, base_col=None):
    """Row of tong lau / old tenement blocks along X at y (front faces -side*Y)."""
    rnd = random.Random(seed); x = x0; parts = []
    bm = bmesh.new(); col = bm.faces.layers.float_color.new('bcol')
    while x < x0 + length:
        w = rnd.choice([6, 7, 8, 10, 12]); fl = rnd.randint(*floors); h = fl * 3.1 + 4.5
        r = bmesh.ops.create_cube(bm, size=1.0)
        c = hexc(base_col or rnd.choice(['#e8dcc4', '#d6c7a8', '#c9d1c8', '#e4c9b0', '#bcc6cc', '#efe7d6', '#d9b99b', '#a9bfb0']))
        for v in r['verts']:
            v.co.x = v.co.x * (w - 0.1) + x + w / 2; v.co.y = v.co.y * depth + y + side * depth / 2; v.co.z = (v.co.z + 0.5) * h
        for f in {f for v in r['verts'] for f in v.link_faces}:
            f[col] = c
        parts.append((x, w, h))
        x += w
    ob = mesh_obj(name, bm, [tower_mat('tong_' + ('n' if night else 'd'), night, floor_h=3.1, bay=1.7, litfrac=0.55, win='#3d4f55')])
    # shopfront band + balconies + signs
    shop = []; bal = []
    for (sx, w, h) in parts:
        shop.append((sx + w / 2, y - side * 0.05, 0, w - 0.2, 0.3, 4.2, rnd.randint(0, 2)))
        for f in range(1, int((h - 4.5) / 3.1)):
            if rnd.random() < 0.6:
                bal.append((sx + w / 2, y - side * 0.45, 4.5 + f * 3.1 - 0.1, w - 0.8, 0.9, 0.12, 0))
                bal.append((sx + w / 2, y - side * 0.88, 4.5 + f * 3.1, w - 0.8, 0.05, 1.0, 1))
    boxes(name + '_shop', shop, [M('shop_a', '#40382f', 0.6, emit=(1.6 if night else 0), ecol='#ffcf8a'),
                                 M('shop_b', '#6b4a32', 0.6, emit=(1.4 if night else 0), ecol='#ffd9a0'),
                                 M('shop_c', '#2e3a3f', 0.6, emit=(1.2 if night else 0), ecol='#fff0c8')])
    boxes(name + '_bal', bal, [M('bal', '#d8d4ca', 0.7), M('rail', '#7d8a8c', 0.5, metal=0.5)])
    if signs:
        for i, (sx, w, h) in enumerate(parts):
            if rnd.random() < 0.85:
                sc = rnd.choice(SIGN_COLS); word = rnd.choice(SIGN_WORDS)
                ht = rnd.uniform(2.6, 4.2); z = rnd.uniform(5.5, min(h - 4, 14))
                ext = rnd.uniform(1.8, 3.4)
                mb = M('sign_' + sc, sc, 0.45, emit=(0.8 if night else 0.0), ecol=sc)
                boxes('sign', [(sx + w / 2, y - side * (ext / 2 + 0.3), z, 0.25, ext, ht, 0)], [mb])
                tm = M('sign_txt_' + sc, '#ffffff' if sc not in ('#f0c419', '#e9e4d8') else '#c9302c', 0.4, emit=(2.5 if night else 0.2))
                for s2 in (1, -1):
                    t = text('stxt', '\n'.join(word), sx + w / 2 + s2 * 0.14, y - side * (ext / 2 + 0.3), z + ht / 2,
                             min(0.95, ht / (len(word) + 0.5)), tm, rx=90, rz=90 if s2 > 0 else -90, extrude=0.01)
                    t.data.space_line = 0.95
                if night:
                    point((sx + w / 2 + 0.8, y - side * (ext / 2 + 0.3), z + ht / 2), 60, sc, 0.8)
    return ob, parts


def street(name, x0, x1, y0, y1, tram=False, night=False, kerb=2.8):
    road = M('road_n' if night else 'road', '#3a3d42' if night else '#55595e', 0.7)
    pave = M('pave', '#bdb6aa', 0.85)
    yel = M('paint_y', '#f0c419', 0.6); wht = M('paint_w', '#f2f2ee', 0.6)
    L = x1 - x0; cx = (x0 + x1) / 2
    items = [(cx, (y0 + y1) / 2, -0.2, L, y1 - y0, 0.2, 0), (cx, y0 + kerb / 2, -0.2, L, kerb, 0.35, 1), (cx, y1 - kerb / 2, -0.2, L, kerb, 0.35, 1)]
    boxes(name, items, [road, pave])
    paint = []
    yc = (y0 + y1) / 2
    for i in range(int(L / 6)):
        paint.append((x0 + 3 + i * 6, yc, 0.0, 3.0, 0.15, 0.01, 1))
    paint += [(cx, y0 + kerb + 0.3, 0.0, L, 0.12, 0.01, 0), (cx, y0 + kerb + 0.5, 0.0, L, 0.12, 0.01, 0),
              (cx, y1 - kerb - 0.3, 0.0, L, 0.12, 0.01, 0), (cx, y1 - kerb - 0.5, 0.0, L, 0.12, 0.01, 0)]
    if tram:
        rail = M('rail_steel', '#8c9094', 0.3, metal=1.0)
        for ty in (yc - 2.2, yc + 2.2):
            for d in (-0.72, 0.72):
                paint.append((cx, ty + d, 0.0, L, 0.08, 0.02, 2))
    boxes(name + '_paint', paint, [yel, wht] + ([M('rail_steel', '#8c9094', 0.3, metal=1.0)] if tram else []))
    return yc


def overhead_wires(x0, x1, ys, z=6.2):
    st = M('wire', '#2a2a2a', 0.5)
    for y in ys:
        cyl('wire', x0, y, z, 0.025, x1 - x0, st, seg=4, axis='X')


def lamp_posts(x0, x1, y, step=24, night=False, h=8.0):
    st = M('lamp_post', '#5f6b6d', 0.5, metal=0.4)
    for x in range(int(x0), int(x1), step):
        cyl('lp', x, y, 0, 0.12, h, st, seg=8)
        boxes('lph', [(x, y, h, 0.4, 1.4, 0.25, 0)], [M('lamp_head', '#e8e2c8', 0.4, emit=(8 if night else 0), ecol='#ffd59a')])
        if night:
            point((x, y, h - 0.4), 300, '#ffcf8a', 0.3)


def railings(x0, x1, y):
    m = M('hk_rail', '#6f8a7c', 0.5, metal=0.4)
    items = [((x0 + x1) / 2, y, 0.95, x1 - x0, 0.06, 0.08, 0)]
    for x in range(int(x0), int(x1), 2):
        items.append((x, y, 0, 0.06, 0.06, 1.0, 0))
    boxes('rail', items, [m])


# --------------------------------------------------------------- render settings
def setup_render(samples, res=(1080, 1920), pct=None, passes=True):
    sc = bpy.context.scene; r = sc.render
    r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = res
    r.resolution_percentage = pct or int(os.environ.get('PCT', '100'))
    cy = sc.cycles
    gpu = os.environ.get('GPU') == '1'
    if gpu:
        pr = bpy.context.preferences.addons['cycles'].preferences
        pr.compute_device_type = 'OPTIX'; pr.refresh_devices()
        for d in pr.devices:
            d.use = d.type == 'OPTIX'
        cy.device = 'GPU'; cy.denoiser = 'OPTIX'
    else:
        cy.device = 'CPU'; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.samples = samples; cy.use_denoising = True; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
    cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 3; cy.transmission_bounces = 4; cy.transparent_max_bounces = 6
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    r.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
    sc.view_settings.exposure = float(os.environ.get('EXPOSURE', getattr(sc, '_hkb_expo', -0.35)))
    vl = sc.view_layers[0]
    vl.use_pass_z = vl.use_pass_normal = vl.use_pass_object_index = vl.use_pass_diffuse_color = passes
    r.film_transparent = False
    return sc


def finish():
    """Unique pass index per object (for object-ID outline passes)."""
    for i, ob in enumerate(bpy.data.objects):
        ob.pass_index = (i % 2000) + 1   # exact in half-float EXR
