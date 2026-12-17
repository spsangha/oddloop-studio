"""kwear - a cut-open human ear canal for Kinda Wild (ear-swab Short).

The cut face shows the canal from the eardrum (left, x=0) to the ear opening (right): skin lining, a cartilage band
round the outer third, a procedural spongy-bone cut round the inner two thirds (stylised; the Skull class below is the
real BodyParts3D 4.0 skull used for the "where" shot), earwax, skin flecks that ride the "conveyor belt" outward, the eardrum, a cotton swab and Arnold's nerve.
Built at K x real size (K = 10: 1 mm -> 1 cm) so close cameras and depth of field behave.

Canal facts used for the shape (adult): ~25 mm long, ~7 mm wide, outer third cartilage, inner two thirds bone, a narrow
isthmus near the bone junction, eardrum set at an angle.  (Nursing Times 2022, AAO-HNS cerumen guideline 2017.)

Credit: BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution 4.0 International.

    E = Ear(c, origin=(x, y, z), K=10.0)       # local axes: +x = toward the ear opening, -y = toward the camera (cut face), +z = up
    E.set(swab=0..1 (insert depth), plug=0..1 (wax packed at the drum), wax=0..1 (natural wax film/clumps), flow=phase (m),
          dry=0..1, nerve=0..1, drum_glow=0..1, flecks=0..1)
"""
import bpy, bmesh, math, os, random
from mathutils import Vector as V, Matrix
import kwlib as L

HERE = os.path.dirname(os.path.abspath(__file__))
BP = os.path.join(HERE, '..', '..', 'third_party', 'bodyparts3d')
SKULL = ['FJ3200', 'FJ3309', 'FJ3394', 'FJ3386', 'FJ3281', 'FJ3380', 'FJ3274', 'FJ3392', 'FJ3287', 'FJ3375', 'FJ3269']   # skull/ (gz)
JAW = ['FJ3289'] + [f'FJ{n}' for n in range(1254, 1282)]      # obj/: mandible + 28 teeth
PORUS_L = (70.0, -82.0, 1500.0)     # left external acoustic meatus (BP3D mm, probed on the 99 % mesh)
LEN = 27.0            # mm, eardrum (x=0) -> ear opening (x=LEN)
BONE_X = 17.0         # mm, bone (medial) / cartilage (lateral) junction


def cl(x):
    """canal centre line at x mm (local, mm)"""
    return V((x, 0.0, 1.3 * math.sin(math.pi * x / LEN) - 0.6 * math.sin(2 * math.pi * x / LEN)))


def rad(x):
    """canal radius (mm): 3.4 at the drum, isthmus 2.8 near the bone junction, 3.7 in the cartilage part, flared opening"""
    if x < 0: return 3.4
    if x < 14: return 3.4 - 0.6 * math.sin(math.pi * min(1.0, x / 14.0) / 2) ** 2
    if x < 24: return 2.8 + 0.9 * (x - 14) / 10.0
    u = (x - 24) / (LEN + 4 - 24); return 3.7 + 4.8 * u ** 1.7


def _obj(path):
    import gzip
    vs, fs = [], []
    for ln in (gzip.open(path, 'rt') if path.endswith('.gz') else open(path)):
        if ln.startswith('v '):
            a = ln.split(); vs.append((float(a[1]), float(a[2]), float(a[3])))
        elif ln.startswith('f '):
            fs.append([int(x.split('/')[0]) - 1 for x in ln.split()[1:]])
    return vs, fs


def _mesh(name, vs, fs, c, mt=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    if mt: me.materials.append(mt)
    return o


def _tube_mesh(name, c, xs, rfn, seg=48, ext=0.0, cap=True, ry=1.0):
    """closed tube along cl(x) (mm), radius rfn(x)*(1+ext)"""
    vs, fs = [], []
    for i, x in enumerate(xs):
        p = cl(x); r = rfn(x) * (1 + ext)
        for j in range(seg):
            a = 2 * math.pi * (j + 0.5) / seg; vs.append((p.x, p.y + r * ry * math.cos(a), p.z + r * math.sin(a)))
    n = len(xs)
    for i in range(n - 1):
        for j in range(seg):
            a = i * seg + j; b = i * seg + (j + 1) % seg; fs.append([a, b, b + seg, a + seg])
    if cap:
        fs.append(list(range(seg))[::-1]); fs.append([(n - 1) * seg + j for j in range(seg)])
    return _mesh(name, vs, fs, c, smooth=True)


def _bool(o, cutter, op='DIFFERENCE'):
    md = o.modifiers.new('b', 'BOOLEAN'); md.operation = op; md.object = cutter; md.solver = 'EXACT'; md.material_mode = 'TRANSFER'
    bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier=md.name)


def _box(name, c, x0, x1, y0, y1, z0, z1):
    vs = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    fs = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    return _mesh(name, vs, fs, c, smooth=False)


def _skin_mat(name, col, sss=0.6, rough=0.42, coat=0.0, bump=(90.0, 0.25)):
    m = L.mat(name, col, rough, sss=sss, coat=coat)
    b = L.bsdf(m); b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2); b.inputs['Subsurface Scale'].default_value = 0.02
    L.bumpy(m, bump[0], bump[1], dist=0.002)
    return m


class Ear:
    def __init__(self, c, origin=(0, 0, 0), K=10.0, rz=0.0):
        self.c = c; self.K = K; s = K / 1000.0; self.s = s
        self.root = bpy.data.objects.new('ear_root', None); c.objects.link(self.root)
        self.root.matrix_world = Matrix.Translation(V(origin)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Scale(s, 4)
        R = self.root
        # ---- materials
        self.m_skin = _skin_mat('ear_lining', (0.80, 0.42, 0.38), sss=0.5, rough=0.32, coat=0.45, bump=(35.0, 0.55))
        self.m_flesh = _skin_mat('ear_flesh', (0.62, 0.16, 0.15), sss=0.35, rough=0.5, bump=(60.0, 0.35))
        self.m_cart = _skin_mat('ear_cartilage', (0.90, 0.82, 0.74), sss=0.4, rough=0.35, bump=(80.0, 0.12))
        self.m_bone = L.mat('ear_bone', (0.88, 0.82, 0.70), 0.55, sss=0.1); L.bumpy(self.m_bone, 220.0, 0.45, dist=0.003)
        self.m_bonecut = L.mat('ear_bone_cut', (0.80, 0.70, 0.56), 0.7); L.bumpy(self.m_bonecut, 340.0, 0.9, dist=0.004)
        self.m_outer = _skin_mat('ear_skin_out', (0.80, 0.55, 0.45), sss=0.5, rough=0.45, bump=(120.0, 0.2))
        self.m_wax = L.mat('ear_wax', (0.62, 0.36, 0.06), 0.25, sss=0.3, coat=0.6); L.bumpy(self.m_wax, 50.0, 0.4, dist=0.003)
        self.m_waxold = L.mat('ear_wax_old', (0.36, 0.20, 0.05), 0.45, coat=0.3); L.bumpy(self.m_waxold, 70.0, 0.6, dist=0.003)
        self.m_drum = L.mat('ear_drum', (0.78, 0.76, 0.74), 0.25, alpha=0.82, sss=0.3, coat=0.8)
        self.m_fleck = L.mat('ear_fleck', (0.93, 0.86, 0.70), 0.5)
        self.m_stick = L.mat('swab_stick', (0.97, 0.97, 0.98), 0.35, coat=0.3)
        self.m_cotton = L.mat('swab_cotton', (0.99, 0.99, 0.99), 0.9, sss=0.4); L.bumpy(self.m_cotton, 260.0, 0.9, dist=0.004)
        nm, self.nerve_em = L.glow('ear_nerve', (1.0, 0.86, 0.25), 0.0, alpha=0.9, blend=0.2); self.m_nerve = nm
        self.m_hair = L.mat('ear_hair', (0.25, 0.16, 0.10), 0.5)
        self._lining_cols()
        # ---- the canal, carved out of a slab whose front face is the cut (y = 0); materials are set before the boolean so
        # the canal faces keep the lining and the cut face keeps the layered cut material
        xs = [-1.0 + i * 0.5 for i in range(int((LEN + 5) / 0.5) + 1)]
        cutter = _tube_mesh('ear_cutter', c, xs, rad, seg=64)
        cutter.data.materials.append(self.m_skin)
        slab = _box('ear_slab', c, -24.0, LEN + 3.0, 0.0, 16.0, -48.0, 48.0)
        self.m_cut = self._cut_mat()
        for m in (self.m_flesh, self.m_cut, self.m_outer): slab.data.materials.append(m)
        for p in slab.data.polygons:
            n = p.normal
            p.material_index = 1 if n.y < -0.9 else (2 if n.x > 0.9 else 0)
        _bool(slab, cutter); cutter.hide_render = True; cutter.hide_viewport = True
        slab.parent = R
        me = slab.data; me.materials.clear()
        for m in (self.m_flesh, self.m_cut, self.m_outer, self.m_skin): me.materials.append(m)
        for p in me.polygons:
            (cx, cy, cz), n = p.center, p.normal
            dr = (V((0, cy, cz)) - V((0, 0, cl(cx).z))).length
            if cy < 0.02 and n.y < -0.95: p.material_index = 1
            elif cx > LEN + 2.98 and n.x > 0.95: p.material_index = 2
            elif -1.1 < cx < LEN + 3.1 and dr < rad(cx) + 0.3: p.material_index = 3
            else: p.material_index = 0
            p.use_smooth = p.material_index == 3
        self.slab = slab
        self.bone = None
        # ---- eardrum: a shallow cone tilted ~45 deg to the canal floor, with the malleus handle
        self.drum = self._drum(); self.drum.parent = R
        # ---- hairs at the opening (outer third only, the canal hairs point outward)
        rnd = random.Random(7); self.hairs = []
        for i in range(60):
            x = rnd.uniform(BONE_X + 1.5, LEN + 1.0); a = rnd.uniform(0.15 * math.pi, 1.85 * math.pi)
            if math.sin(a) * 0 + math.cos(a) < -0.2: pass
            p = cl(x); r = rad(x) * 0.99; base = V((x, r * abs(math.cos(a)) + 0.05, p.z + r * math.sin(a)))
            if base.y < 0.15: continue
            inward = (V((x, 0, p.z)) - V((x, base.y, base.z))).normalized()
            tip = base + inward * rnd.uniform(0.9, 1.7) + V((rnd.uniform(0.8, 1.6), 0, 0))
            h = L.tube(f'ear_hair{i}', [base, base.lerp(tip, 0.5) + V((0.1, 0, 0.1)), tip], 0.045, self.m_hair, c, res=2); h.parent = R
            self.hairs.append(h)
        # ---- wax: a film on the outer third + clumps; the PLUG is the clump that the swab rams in
        self.wax = []
        for i, (x, a, sz) in enumerate([(21.5, 1.15, 1.25), (24.0, 0.6, 0.9), (19.5, -0.7, 1.0), (23.0, -1.2, 0.8), (26.0, 0.9, 0.7)]):
            o = L.ico(f'ear_wax{i}', 1.0, (0, 0, 0), self.m_wax, c, sub=3); o.parent = R
            d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new(f'ear_wax_tx{i}', 'CLOUDS'); tx.noise_scale = 0.45; d.texture = tx; d.strength = 0.35
            o['x0'] = x; o['a'] = a; o['sz'] = sz; self.wax.append(o)
        self.plug = L.ico('ear_plug', 1.0, (0, 0, 0), self.m_waxold, c, sub=3); self.plug.parent = R
        d = self.plug.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('ear_plug_tx', 'CLOUDS'); tx.noise_scale = 0.5; d.texture = tx; d.strength = 0.45
        # ---- skin flecks riding the conveyor belt
        self.flecks = []
        for i in range(38):
            o = L.ico(f'ear_fleck{i}', 1.0, (0, 0, 0), self.m_fleck, c, sub=1); o.parent = R
            o['u0'] = rnd.random(); o['a'] = rnd.uniform(0.25, 2.9) * (1 if rnd.random() < 0.5 else -1); o['sz'] = rnd.uniform(0.18, 0.36)
            o.scale = (o['sz'] * 1.6, o['sz'] * 0.5, o['sz']); self.flecks.append(o)
        # ---- Arnold's nerve (auricular branch of the vagus) along the back wall of the canal
        pts = [V((x, 0.2 + rad(x) * 0.97 * math.cos(-1.9 + 0.02 * x) * 0 + rad(x) * 0.55, cl(x).z - rad(x) * 0.80)) for x in (2.0, 6.0, 10.0, 14.0, 18.0, 22.0)]
        self.nerve = L.tube('ear_nerve', L.smooth_path(pts, 3), 0.28, self.m_nerve, c, res=3); self.nerve.parent = R
        self.nerve_root = L.tube('ear_nerve_root', [pts[0], pts[0] + V((-6, 6, -8)), pts[0] + V((-12, 10, -22))], 0.32, self.m_nerve, c, res=3); self.nerve_root.parent = R
        # ---- the swab (stick + cotton bud), points along -x into the canal
        self.swab = bpy.data.objects.new('ear_swab', None); c.objects.link(self.swab); self.swab.parent = R
        st = L.cyl('ear_swab_stick', 0.62, 70.0, (0, 0, 0), self.m_stick, c, rot=(0, 90, 0), verts=24)
        st.parent = self.swab; st.location = (4.0 + 35.0, 0, 0)
        bud = L.ico('ear_swab_bud', 1.0, (0, 0, 0), self.m_cotton, c, sub=4); bud.parent = self.swab
        bud.scale = (4.4, 2.25, 2.25); bud.location = (3.2, 0, 0)
        dm = bud.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('ear_bud_tx', 'STUCCI'); tx.noise_scale = 0.12; dm.texture = tx; dm.strength = 0.18
        self.bud = bud; self.stick = st
        for o in c.all_objects: o.visible_shadow = o.name.startswith(('ear_slab', 'ear_plug', 'ear_wax', 'ear_swab'))
        self.set()

    def _cut_mat(self):
        """cut face: porous bone round the inner two thirds, a cartilage ring round the outer third, red flesh outside it"""
        m = bpy.data.materials.new('ear_cut'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
        b = N['Principled BSDF']; b.inputs['Roughness'].default_value = 0.55
        tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Object'], sp.inputs[0])
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 3; Lk(tc.outputs['Object'], nz.inputs['Vector'])
        wob = N.new('ShaderNodeMath'); wob.operation = 'MULTIPLY_ADD'; wob.inputs[1].default_value = 2.4; wob.inputs[2].default_value = -1.2
        Lk(nz.outputs['Fac'], wob.inputs[0])
        xw = N.new('ShaderNodeMath'); xw.operation = 'ADD'; Lk(sp.outputs['X'], xw.inputs[0]); Lk(wob.outputs[0], xw.inputs[1])
        bm = N.new('ShaderNodeMath'); bm.operation = 'LESS_THAN'; bm.inputs[1].default_value = BONE_X; Lk(xw.outputs[0], bm.inputs[0])
        az = N.new('ShaderNodeMath'); az.operation = 'ABSOLUTE'; Lk(sp.outputs['Z'], az.inputs[0])
        zw = N.new('ShaderNodeMath'); zw.operation = 'ADD'; Lk(az.outputs[0], zw.inputs[0]); Lk(wob.outputs[0], zw.inputs[1])
        cm = N.new('ShaderNodeMath'); cm.operation = 'LESS_THAN'; cm.inputs[1].default_value = 8.0; Lk(zw.outputs[0], cm.inputs[0])
        vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 0.9; vor.inputs['Randomness'].default_value = 1.0
        wv = N.new('ShaderNodeVectorMath'); wv.operation = 'ADD'; Lk(tc.outputs['Object'], wv.inputs[0]); Lk(nz.outputs['Color'], wv.inputs[1])
        Lk(wv.outputs[0], vor.inputs['Vector']); vor.inputs['Scale'].default_value = 0.8
        bc = N.new('ShaderNodeMix'); bc.data_type = 'RGBA'; bc.inputs[6].default_value = (0.20, 0.06, 0.04, 1); bc.inputs[7].default_value = (0.40, 0.30, 0.17, 1)
        vr = N.new('ShaderNodeMapRange'); vr.inputs['From Min'].default_value = 0.22; vr.inputs['From Max'].default_value = 0.42; Lk(vor.outputs['Distance'], vr.inputs['Value']); Lk(vr.outputs['Result'], bc.inputs['Factor'])
        fn = N.new('ShaderNodeTexWave'); fn.inputs['Scale'].default_value = 0.25; fn.inputs['Distortion'].default_value = 6; Lk(tc.outputs['Object'], fn.inputs['Vector'])
        fc = N.new('ShaderNodeMix'); fc.data_type = 'RGBA'; fc.inputs[6].default_value = (0.40, 0.07, 0.07, 1); fc.inputs[7].default_value = (0.52, 0.12, 0.10, 1); Lk(fn.outputs['Fac'], fc.inputs['Factor'])
        m1 = N.new('ShaderNodeMix'); m1.data_type = 'RGBA'; Lk(cm.outputs[0], m1.inputs['Factor']); Lk(fc.outputs[2], m1.inputs[6]); m1.inputs[7].default_value = (0.66, 0.74, 0.86, 1)
        m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; Lk(bm.outputs[0], m2.inputs['Factor']); Lk(m1.outputs[2], m2.inputs[6]); Lk(bc.outputs[2], m2.inputs[7])
        Lk(m2.outputs[2], b.inputs['Base Color'])
        bp_ = N.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = 0.6; bp_.inputs['Distance'].default_value = 0.002
        bpm = N.new('ShaderNodeMath'); bpm.operation = 'MULTIPLY'; Lk(vr.outputs['Result'], bpm.inputs[0]); Lk(bm.outputs[0], bpm.inputs[1]); Lk(bpm.outputs[0], bp_.inputs['Height']); Lk(bp_.outputs['Normal'], b.inputs['Normal'])
        return m

    def _lining_cols(self):
        b = L.bsdf(self.m_skin); self.lin_base = b.inputs['Base Color']; self.lin_coat = b.inputs['Coat Weight']; self.lin_rough = b.inputs['Roughness']

    def _drum(self):
        seg, rings = 48, 10; vs, fs = [], []; R0 = 3.6
        for i in range(rings + 1):
            u = i / rings
            for j in range(seg):
                a = -math.pi / 2 + math.pi * j / (seg - 1); r = R0 * u
                vs.append((-1.6 * (1 - u) ** 1.6, 0.02 + r * math.cos(a), r * math.sin(a) * 1.15))   # cone: the umbo pulled inward
        for i in range(rings):
            for j in range(seg - 1):
                a = i * seg + j; b = a + 1; fs.append([a, b, b + seg, a + seg])
        o = _mesh('ear_drum', vs, fs, self.c, self.m_drum)
        mh = L.tube('ear_malleus', [V((-1.6, 0.05, 0.0)), V((-0.8, 0.05, 2.0)), V((-0.2, 0.05, 3.6))], 0.32, self.m_bone, self.c, res=2); mh.parent = o
        # tilt: the drum leans outward at the top (about 45 deg to the canal floor)
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.location = cl(0.4); o.rotation_euler = (0, math.radians(-40), 0)
        return o

    def wall(self, x, a, inset=0.0):
        """point on the canal wall at x, angle a (0 = back wall (+y), +pi/2 = roof), mm local"""
        p = cl(x); r = rad(x) - inset; return V((x, max(0.05, r * math.cos(a)), p.z + r * math.sin(a)))

    def set(self, swab=0.0, plug=0.0, wax=1.0, flow=0.0, dry=0.0, nerve=0.0, flecks=1.0, swab_out=None, push=0.0):
        """swab: 0 = bud outside the opening, 1 = bud at x~8 mm (deep, near the drum).  push: how much of the natural wax
        rides in front of the bud (0..1).  plug: packed wax at the drum.  flow: conveyor phase (mm travelled outward)."""
        bx = LEN + 8.0 - (LEN + 8.0 - 8.0) * max(0.0, swab)          # bud tip x
        p = cl(max(0.0, min(LEN, bx)))
        self.swab.location = (bx, 0.35, p.z * (1.0 if bx < LEN else 0.6)); self.swab.rotation_euler = (0, math.radians(-3), 0)
        self.swab.hide_render = swab <= 0.0 and swab_out is None
        # natural wax: clumps in the outer third, swept inward in front of the bud when push > 0
        for o in self.wax:
            x0 = o['x0'] + flow * 0.35
            x = x0
            if push > 0 and bx < x0 + 2.0: x = min(x0, bx - 2.4 - 0.8 * (o['sz'] - 0.7))
            x = max(1.6, x)
            k = o['sz'] * max(0.0, wax) * (0.55 if push > 0 and bx < o['x0'] else 1.0)
            o.location = self.wall(x, o['a'], inset=0.55 * o['sz'])
            o.scale = (max(1e-4, k * 1.3), max(1e-4, k * 0.7), max(1e-4, k * 0.8))
            o.hide_render = k <= 0.01
        pk = max(0.0, min(1.0, plug))
        self.plug.location = cl(2.1) + V((0, 0.6, 0)); self.plug.scale = (max(1e-4, 2.1 * pk), max(1e-4, 2.6 * pk), max(1e-4, 2.9 * pk)); self.plug.hide_render = pk <= 0.01
        for o in self.flecks:
            u = (o['u0'] + flow / LEN) % 1.0; x = 0.6 + u * (LEN - 0.4)
            o.location = self.wall(x, o['a'], inset=0.12); o.hide_render = flecks <= 0.01 or (x < 3.5 and pk > 0.3)
            fade = min(1.0, u / 0.08, (1 - u) / 0.08); k = max(1e-4, o['sz'] * flecks * fade)
            o.scale = (k * 1.6, k * 0.5, k)
        d = max(0.0, min(1.0, dry))
        c0 = V((0.80, 0.42, 0.38)); c1 = V((0.93, 0.40, 0.36))
        self.lin_base.default_value = (*c0.lerp(c1, d), 1); self.lin_coat.default_value = 0.45 * (1 - d); self.lin_rough.default_value = 0.36 + 0.4 * d
        self.nerve_em.inputs['Strength'].default_value = 7.0 * nerve
        for o in (self.nerve, self.nerve_root): o.hide_render = nerve <= 0.01

    def world(self, v):
        """local mm -> world"""
        return self.root.matrix_world @ V(v)


class Skull:
    """BodyParts3D skull (11 cranial / facial bones + mandible + 28 teeth), real size, placed so the LEFT ear hole sits at
    `porus` (world).  The skull faces -Y, its left side (+X) is the ear we push into.  ring: glowing ring round the ear hole."""
    def __init__(self, c, porus, rz=0.0):
        self.root = bpy.data.objects.new('skull_root', None); c.objects.link(self.root)
        self.root.matrix_world = Matrix.Translation(V(porus)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Scale(0.001, 4) @ Matrix.Translation(-V(PORUS_L))
        m = L.mat('skull_bone', (0.58, 0.52, 0.42), 0.5, sss=0.15); L.bumpy(m, 900.0, 0.25, dist=0.0004)
        b = L.bsdf(m); b.inputs['Subsurface Radius'].default_value = (1.0, 0.6, 0.4); b.inputs['Subsurface Scale'].default_value = 0.002
        tm = L.mat('skull_teeth', (0.93, 0.90, 0.82), 0.3, coat=0.4)
        self.objs = []
        for f in SKULL + JAW:
            pth = os.path.join(BP, 'skull', f + '.obj.gz') if f in SKULL else os.path.join(BP, 'obj', f + '.obj')
            if not os.path.exists(pth): print('skull: missing', pth); continue
            vs, fs = _obj(pth); o = _mesh('skull_' + f, vs, fs, c, m if not f.startswith('FJ12') else tm); o.parent = self.root
            sm = o.modifiers.new('s', 'SMOOTH'); sm.factor = 0.5; sm.iterations = 2
            self.objs.append(o)
        em, self.ring_em = L.glow('skull_ring', (1.0, 0.82, 0.2), 0.0, alpha=0.95, blend=0.15)
        bpy.ops.mesh.primitive_torus_add(major_radius=7.5, minor_radius=0.9, location=PORUS_L, rotation=(0, math.radians(90), 0))
        r = bpy.context.active_object; r.name = 'skull_ring'
        for cc in r.users_collection: cc.objects.unlink(r)
        c.objects.link(r); r.data.materials.append(em); r.parent = self.root; r.location = (PORUS_L[0] + 2.0, PORUS_L[1], PORUS_L[2])
        self.ring = r; self.objs.append(r)

    def set(self, ring=0.0):
        self.ring_em.inputs['Strength'].default_value = 14.0 * ring; self.ring.hide_render = ring <= 0.01

    def world(self, v):
        return self.root.matrix_world @ V(v)
