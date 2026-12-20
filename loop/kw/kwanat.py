"""kwanat - real anatomy inside a KW person (BodyParts3D, CC BY 4.0, (c) The Database Center for Life Science).

Anat(rt, ra) imports the gut (oesophagus, stomach, small intestine, colon, rectum) and the trunk skeleton (ribs,
sternum, spine, sacrum, hip bones) from third_party/bodyparts3d/trunk/*.obj.gz, fits them into the person at rest
(uniform scale from the C7 -> hip-joint height, midline x, spine y) and parents them to a spine bone.
A glowing fish bone travels the real gut centre line: stations 0 = top of the food pipe, 1 = mid stomach,
2 = ileocecal junction, 3 = top of the rectum, 4 = lower rectum.  set(bone, pierce, red, abscess, trail, glow).
BP3D: mm, Z up, front = -Y, +X = body's left (same as the KW rig at rest).
"""
import bpy, gzip, os, math
from mathutils import Vector as V, Matrix, kdtree
import kwlib as L
HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, '..', '..', 'third_party', 'bodyparts3d', 'trunk')
HIP_Z = 855.0          # BP3D hip-joint (acetabulum centre) height, mm


def _names():
    out = {}
    for ln in open(os.path.join(DIR, 'names.tsv')):
        a = ln.rstrip('\n').split('\t')
        if len(a) >= 2: out[a[0]] = a[1]
    return out


def _obj(fid):
    vs, fs = [], []
    with gzip.open(os.path.join(DIR, fid + '.obj.gz'), 'rt') as fh:
        for ln in fh:
            if ln.startswith('v '):
                a = ln.split(); vs.append((float(a[1]), float(a[2]), float(a[3])))
            elif ln.startswith('f '):
                fs.append([int(x.split('/')[0]) - 1 for x in ln.split()[1:]])
    return vs, fs


def _group(nm):
    n = nm.lower()
    if n.startswith('taenia'): return None
    if 'esophagus' in n: return 'eso'
    if n == 'stomach': return 'sto'
    if 'duodenum' in n or 'jejunum' in n or 'ileum' in n or 'ileocecal' in n: return 'small'
    if 'colon' in n: return 'colon'
    if 'rectum' in n: return 'rectum'
    if 'rib' in n or 'cartilage' in n or 'sternum' in n or 'manubrium' in n or 'xiphoid' in n: return 'ribs'
    if 'vertebra' in n or n in ('atlas', 'axis', 'sacrum'): return 'spine'
    if 'hip bone' in n: return 'pelvis'
    return None


def _cent(vs):
    s = V((0, 0, 0))
    for v in vs: s += V(v)
    return s / max(1, len(vs))


def _zslices(vs, n, down=True, axis=2):
    lo = min(v[axis] for v in vs); hi = max(v[axis] for v in vs); out = []
    for i in range(n):
        a = lo + (hi - lo) * i / n; b = lo + (hi - lo) * (i + 1) / n
        sel = [v for v in vs if a <= v[axis] <= b]
        if sel: out.append(_cent(sel))
    return out[::-1] if down else out


class Anat:
    def __init__(self, rt, ra, bone='spine02', item='bone'):
        self.rt, self.ra = rt, ra; p = ra.p; self.p = p; self.item = item
        self.c = L.coll(f'kw_anat_{p.name}')
        names = _names(); parts = {}
        for fid, nm in sorted(names.items()):
            g = _group(nm)
            if g is None: continue
            vs, fs = _obj(fid); parts.setdefault(g, []).append((fid, nm, vs, fs))
        self.parts = parts
        # ---- fit: BP3D landmarks -> the person at rest
        c7 = _cent(next(x for x in parts['spine'] if 'seventh cervical' in x[1].lower())[2])
        l3 = _cent(next(x for x in parts['spine'] if 'third lumbar' in x[1].lower())[2])
        bpy.context.view_layer.update()
        hl, hr = rt.bw(p, 'upperleg01.L'), rt.bw(p, 'upperleg01.R'); hip = (hl + hr) / 2
        nk = rt.bw(p, 'neck01'); sp = rt.bw(p, 'spine02')
        s = float(os.environ.get('KW_ANAT_S', 0)) or (nk.z - hip.z) / ((c7.z - HIP_Z) / 1000.0)
        dy = float(os.environ.get('KW_ANAT_DY', -0.035)); dz = float(os.environ.get('KW_ANAT_DZ', 0.0))
        # HG stills 14 Dec: at spine02 y the sacrum touched the skin of his back -> 3.5 cm forward
        self.O = V((hip.x, sp.y + dy, hip.z + dz)); self.c_bp = V((0.0, l3.y, HIP_Z)) / 1000.0; self.s = s; self.kxy = float(os.environ.get('KW_ANAT_KXY', 0.93))
        print('ANAT fit s', round(s, 3), 'hip', tuple(round(x, 3) for x in hip), 'neck', tuple(round(x, 3) for x in nk),
              'spine02', tuple(round(x, 3) for x in sp), 'c7', tuple(round(x) for x in c7), 'l3', tuple(round(x) for x in l3))
        self.root = bpy.data.objects.new('kw_anat_root', None); self.c.objects.link(self.root); self.root.location = self.O
        # ---- materials
        def om(nm, col, es=0.22, alpha=0.55):
            m = L.mat(nm, col, 0.35, emit=col, es=es, sss=0.2, coat=0.25, alpha=alpha); L.bumpy(m, 160.0, 0.15, dist=0.001); return m
        self.m = {'eso': om('bp_eso', (0.80, 0.24, 0.26)), 'sto': om('bp_sto', (0.82, 0.28, 0.30)),
                  'small': om('bp_small', (0.86, 0.40, 0.36)), 'colon': om('bp_colon', (0.74, 0.34, 0.24)),
                  'rectum': om('bp_rectum', (0.80, 0.26, 0.24), alpha=0.6),
                  'ribs': L.mat('bp_ribs', (0.88, 0.84, 0.74), 0.45, emit=(0.88, 0.84, 0.74), es=0.12, alpha=0.30),
                  'spine': L.mat('bp_spine', (0.88, 0.84, 0.74), 0.45, emit=(0.88, 0.84, 0.74), es=0.15, alpha=0.85),
                  'pelvis': L.mat('bp_pelvis', (0.88, 0.84, 0.74), 0.45, emit=(0.88, 0.84, 0.74), es=0.12, alpha=0.28)}
        rb = L.bsdf(self.m['rectum']); self.rect_col = (rb.inputs['Base Color'], rb.inputs['Emission Color'], rb.inputs['Emission Strength'])
        self.objs = {}
        for g, lst in parts.items():
            vv, ff = [], []
            for fid, nm, vs, fs in lst:
                o0 = len(vv); vv += [self.W(v) for v in vs]; ff += [[o0 + i for i in f] for f in fs]
            me = bpy.data.meshes.new('bp_' + g); me.from_pydata(vv, [], ff); me.update()
            for pl in me.polygons: pl.use_smooth = True
            o = bpy.data.objects.new('bp_' + g, me); self.c.objects.link(o); me.materials.append(self.m[g])
            if g in ('eso', 'sto', 'small', 'colon', 'rectum'):
                md = o.modifiers.new('ss', 'SUBSURF'); md.levels = 0; md.render_levels = 1
            o.visible_shadow = False
            self.objs[g] = o
        # ---- the travel path (BP3D mm -> world)
        P = {g: [v for x in lst for v in x[2]] for g, lst in parts.items()}
        eso = _zslices(P['eso'], 9)
        sto = P['sto']; st_c = _cent([v for v in sto if v[2] < _cent(sto).z + 10])
        duo = next(x for x in parts['small'] if 'duodenum' in x[1].lower())[2]
        kd = kdtree.KDTree(len(sto))
        for i, v in enumerate(sto): kd.insert(v, i)
        kd.balance()
        pyl = min(duo, key=lambda v: kd.find(v)[2]); pyl = V(pyl)
        sto_path = [eso[-1], st_c.lerp(eso[-1], 0.5) + V((0, 0, -8)), st_c, st_c.lerp(pyl, 0.55), pyl]
        order = ['duodenum', 'proximal part of jejunum', 'middle part of jejunum', 'distal part of jejunum',
                 'proximal part of ileum', 'middle part of ileum', 'distal part of ileum', 'ileocecal']
        small = [pyl]; cur = pyl
        for key in order:
            cs = [_cent(x[2]) for x in parts['small'] if key in x[1].lower()]
            while cs:
                j = min(range(len(cs)), key=lambda i: (cs[i] - cur).length); cur = cs.pop(j); small.append(cur)
        col = {x[1].lower(): x[2] for x in parts['colon']}
        asc = _zslices(col['ascending colon'], 6, down=False)
        tra = _zslices(col['transverse colon'], 7, down=False, axis=0)
        des = _zslices(col['descending colon'], 7)
        rec = _zslices(P['rectum'], 6)
        segs = [eso, sto_path[1:], small[1:], asc + tra + des, rec]
        # stations: 0 eso top | 1 mid stomach (st_c) | 2 ileocecal | 3 rectum top | 4 lower rectum (75 %)
        pts_mm = eso + sto_path[1:3]; st = [0, len(pts_mm) - 1]
        pts_mm += sto_path[3:] + small[1:]; st.append(len(pts_mm) - 1)
        pts_mm += asc + tra + des + rec[:1]; st.append(len(pts_mm) - 1)
        pts_mm += rec[1:5]; st.append(len(pts_mm) - 1)
        self.pts_mm = pts_mm
        W = [self.W(v) for v in pts_mm]
        acc = [0.0]
        for i in range(1, len(W)): acc.append(acc[-1] + (W[i] - W[i - 1]).length)
        self.Wp, self.acc, self.st = W, acc, [acc[i] for i in st]
        self.P = {'eso_top': W[0], 'eso_mid': W[len(eso) // 2], 'sto': self.W(st_c), 'small': self.W(_cent(P['small'])),
                  'colon': self.W(_cent(P['colon'])), 'rect': W[st[3]], 'low': W[st[4]], 'gut': self.W(_cent(P['small'] + P['colon'] + P['sto'])),
                  'chest': self.W(_cent(P['ribs'])), 'hip': self.O.copy()}
        # rectal wall: from the lower-rectum centre line toward the back wall (sacrum side, +Y) and a little down
        rv = [V(v) for v in P['rectum']]; c4 = pts_mm[st[4]]
        near = [v for v in rv if abs(v.z - c4.z) < 12]
        back = max(near, key=lambda v: -0.8 * (v.x - c4.x) + 0.45 * (v.y - c4.y)); self.wall_mm = back     # his right side wall, a little back: the tip pokes toward a front-right camera's left
        self.out = (self.W(back) - W[st[4]]).normalized(); self.wall = self.W(back)
        # ---- the bone, its halo, the trail, the abscess
        bm = L.mat('bp_fishbone', (1.0, 0.72, 0.10), 0.35, emit=(1.0, 0.55, 0.02), es=9.0)
        self.bm = L.bsdf(bm)
        import kwprops as KP
        self.piv = bpy.data.objects.new('bp_fb_piv', None); self.c.objects.link(self.piv)
        if item == 'ring':      # NEW17: a 4-carat marquise engagement ring (about 17.5 x 8.8 mm stone) instead of the fish bone
            self.bone_objs, self.gem_bsdf = _ring_objs(self.c)
        else:
            self.bone_objs = KP._bone_objs('bp_fb', 0.04, bm, self.c, thick=2.2); self.gem_bsdf = None
        for o in self.bone_objs: o.parent = self.piv; o.visible_shadow = False
        hm, self.hem = L.glow('bp_fb_halo', (1.0, 0.75, 0.12), 0.6 if item == 'ring' else 6.0, alpha=0.10, blend=0.7)
        if item == 'ring':      # NEW17 final check: with persistent data a per-frame material value change only reached Cycles every 6th frame,
            for g_, a_ in (('eso', 0.40), ('sto', 0.30), ('small', 0.22), ('colon', 0.24), ('rectum', 0.26), ('ribs', 0.17), ('pelvis', 0.15)):
                L.bsdf(self.m[g_]).inputs['Alpha'].default_value = a_     # so the ghost X-ray walls are built in at creation (never changed per frame)
        self.halo = L.sphere('bp_fb_halo', 0.0065, (0, 0, 0), hm, self.c, seg=24, rings=12); self.halo.scale = (1.0, 1.0, 3.4)
        self.halo.parent = self.piv; self.halo.location = (0, 0, 0.02); self.halo.visible_shadow = False
        tm, self.tem = L.glow('bp_trail', (1.0, 0.78, 0.15), 5.0, alpha=0.7, blend=0.4)
        self.trail = L.tube('bp_trail', L.smooth_path(W, 3), 0.0024, tm, self.c, res=3); self.trail.visible_shadow = False
        self.trail.data.bevel_factor_mapping_end = 'SPLINE'
        am = L.mat('bp_abscess', (0.95, 0.86, 0.22), 0.3, emit=(0.95, 0.82, 0.15), es=2.6, sss=0.4, alpha=0.92)
        L.bumpy(am, 140.0, 0.5, dist=0.002)
        self.abs = L.ico('bp_abscess', 0.015, self.wall, am, self.c, sub=3); self.abs.visible_shadow = False
        dm = self.abs.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('bp_abs_tx', 'CLOUDS'); tx.noise_scale = 0.4; dm.texture = tx; dm.strength = 0.003
        # parent everything (rest pose now) to one spine bone: the anatomy rides his idle motion rigidly
        for o in list(self.objs.values()) + [self.root, self.piv, self.trail, self.abs]:
            L.bone_parent(o, p.rig, bone)
        self.Mrest_inv = (rt.wmat(p, bone)).inverted(); self.bone = bone
        self.show(False)

    def W(self, v):
        d = V(v) / 1000.0 - self.c_bp; k = self.s * self.kxy
        return self.O + V((d.x * k, d.y * k, d.z * self.s))

    def frame(self):
        """rest -> now (the spine bone's motion)"""
        return self.rt.wmat(self.p, self.bone) @ self.Mrest_inv

    def at(self, b):
        """rest-pose point + tangent at station value b (0..4)"""
        b = max(0.0, min(4.0, b)); k = min(3, int(b)); d = self.st[k] + (self.st[k + 1] - self.st[k]) * (b - k)
        A = self.acc; i = max(0, min(len(A) - 2, next((j for j in range(len(A) - 1) if A[j + 1] >= d), len(A) - 2)))
        u = (d - A[i]) / max(1e-9, A[i + 1] - A[i]); P0, P1 = self.Wp[i], self.Wp[i + 1]
        j0, j1 = max(0, i - 1), min(len(A) - 1, i + 2)
        tg = (self.Wp[j1] - self.Wp[j0]).normalized()
        return P0.lerp(P1, u), tg, d / A[-1]

    def show(self, on):
        for o in self.c.objects:
            if o.hide_render == on: o.hide_render = not on
        self.on = on

    def set(self, bone=0.0, pierce=0.0, red=0.0, abscess=0.0, trail=1.0, glow=1.0, hide=()):
        pos, tg, fr = self.at(bone)
        if pierce > 0:        # the tip rotates out through the back wall of the lower rectum
            tg = tg.lerp(self.out, 0.75 * pierce).normalized()
            pos = pos.lerp(self.wall - tg * 0.006, pierce)     # tip 1.4 cm out through the wall
        z = tg; x = z.cross(V((0, 0, 1)) if abs(z.z) < 0.95 else V((1, 0, 0))).normalized(); y = z.cross(x)
        if self.item == 'ring':     # NEW17: the band always faces the front of the body (local x = body front/back axis), never edge-on
            fb = V((0, 1, 0)); x = (fb - z * fb.dot(z))
            if x.length < 1e-4: x = V((1, 0, 0)) - z * z.x
            x = x.normalized(); y = z.cross(x)
        R = Matrix((x, y, z)).transposed().to_4x4()
        base = pos - tg * 0.02          # the bone's middle rides the path
        self.piv.matrix_world = self.frame() @ (Matrix.Translation(base) @ R)
        self.bm.inputs['Emission Strength'].default_value = 9.0 * glow
        if self.item != 'ring': self.hem.inputs['Strength'].default_value = 6.0 * glow
        k_ = 1.0 + 1.3 * (1.0 - pierce); self.halo.scale = (k_, k_, 3.4 * k_ ** 0.5)     # travel shots: a wider glow so the bone reads among the loops
        if self.item == 'ring':
            for b_, e_ in self.gem_bsdf: b_.inputs['Emission Strength'].default_value = e_ * glow
            self.halo.scale = (2.2, 2.2, 2.2); self.halo.location = (0.0, 0.0, 0.02)     # a soft rim of glow just past the band (r 14 mm), the ring shape stays readable
            self.hem.inputs['Strength'].default_value = 0.6 * glow     # stills 20 Dec: 1.6 drew a visible bubble round the ring
        self.trail.data.bevel_factor_end = max(0.0, min(1.0, fr)); self.trail.hide_render = (not self.on) or trail <= 0.01 or fr < 0.01
        self.tem.inputs['Strength'].default_value = 5.0 * trail
        bc, ec, es = self.rect_col; c0 = V((0.80, 0.26, 0.24)); c1 = V((0.95, 0.06, 0.05)); c = c0.lerp(c1, red)
        bc.default_value = (*c, 1); ec.default_value = (*c, 1); es.default_value = 0.22 + 1.2 * red
        self.abs.scale = (max(1e-4, abscess),) * 3; self.abs.hide_render = (not self.on) or abscess <= 0.01
        for g, o in self.objs.items():
            h = (not self.on) or g in hide
            if o.hide_render != h: o.hide_render = h

    def cam(self, tgt, off, lens=50.0):
        """camera at rest-local target + offset (metres, rest axes), riding the spine bone"""
        F = self.frame(); t = F @ V(tgt); p = F @ (V(tgt) + V(off)); return p, t, lens


def _ring_objs(c):
    """gold band (centre radius 9.5 mm, wire 1.25 mm) in the piv's local y-z plane around (0, 0, 0.02) = the path point,
    marquise brilliant on top (+y): girdle 17.5 x 8.8 mm, long axis along the band (local z).  Self-lit (x-ray scan look)."""
    gold = L.mat('bp_ring_gold', (1.0, 0.70, 0.22), 0.22, metal=1.0, emit=(1.0, 0.62, 0.16), es=3.0)
    gem = L.mat('bp_ring_gem', (0.92, 0.97, 1.0), 0.04, emit=(0.80, 0.92, 1.0), es=6.0, coat=1.0)
    C0 = V((0.0, 0.0, 0.02)); R = 0.0095; n = 64
    pts = [tuple(C0 + V((0.0, R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n)))) for i in range(n)]
    import kwprops as KP
    band = KP.ring_tube('bp_ring_band', pts, 0.00125, gold, res=4)
    for cc in list(band.users_collection): cc.objects.unlink(band)
    c.objects.link(band)
    # setting: four little prongs (short gold cylinders) holding the stone
    a, b = 0.00875, 0.0044; yg = R + 0.0012 + 0.0016; hc, hp = 0.0016, 0.0040; m = 28
    def outl(k, y):
        out = []
        for i in range(m):
            t = 2 * math.pi * i / m; zz = a * math.cos(t) * k; xx = b * math.sin(t) * math.sqrt(max(0.0, 1 - abs(math.cos(t)))) * 1.25 * k
            out.append(C0 + V((xx, y, zz)))
        return out
    g0 = outl(1.0, yg); g1 = outl(0.58, yg + hc); apex = C0 + V((0.0, yg - hp, 0.0))
    vs = [tuple(v) for v in g0 + g1] + [tuple(apex)]; fs = []
    for i in range(m):
        j = (i + 1) % m
        fs.append((i, j, m + j, m + i))           # crown facets
        fs.append((j, i, 2 * m))                  # pavilion
    fs.append(tuple(range(m, 2 * m)))            # table
    me = bpy.data.meshes.new('bp_ring_gem'); me.from_pydata(vs, [], fs); me.update()
    stone = bpy.data.objects.new('bp_ring_gem', me); c.objects.link(stone); me.materials.append(gem)
    prongs = []
    for k_, zz in enumerate((a * 0.92, -a * 0.92)):
        o = L.cyl(f'bp_ring_prong{k_}', 0.0006, 0.0028, tuple(C0 + V((0.0, yg - 0.0004, zz))), gold, c, rot=(90, 0, 0), verts=12); prongs.append(o)
    for k_, xx in enumerate((b * 0.9, -b * 0.9)):
        o = L.cyl(f'bp_ring_prongx{k_}', 0.0005, 0.0026, tuple(C0 + V((xx, yg - 0.0004, 0.0))), gold, c, rot=(90, 0, 0), verts=12); prongs.append(o)
    return [band, stone] + prongs, [(L.bsdf(gold), 3.0), (L.bsdf(gem), 6.0)]
