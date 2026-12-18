"""kweye - eye models for Kinda Wild (NEW14 "What if you stopped blinking?").

Two stylised, procedural models (no anatomy asset ships an eye with a tear film; the layer order and the clinical looks
are taken from the sources in kindawild/new14_blink/facts.md):

EyeCut   the front of the eye cut open (cut face toward the camera, -y): sclera shell with the red retina inside, the
         cornea dome, the iris, the lens, the optic nerve, both eyelids in section with lashes, and the tear film on the
         cornea.  1 unit = 1 mm x K.  E.set(lid=0..1 (1 = shut), film=0..1, dry=0..1, glow=0..1)
Surface  the cornea surface magnified: stroma (cut face shows fibres), the epithelium as a carpet of cells, the tear film
         on top (a real height field that thins and opens dry spots), corneal nerves, an ulcer + bacteria, a cloudy
         stroma, Placido rings that only show as a reflection in the film, and the cobalt-blue / fluorescein look of the
         tear break-up test.
         S.set(dry=0..1, flood=0..1, t=seconds, fluo=0..1, nerve=0..1, sore=0..1, bugs=0..1, cloud=0..1, rings=0..1)
Local axes: -y = toward the camera (the cut face), +z = up.
"""
import bpy, bmesh, math, random
from mathutils import Vector as V, Matrix, noise
import kwlib as L


def _mesh(name, vs, fs, c, mats=(), smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); me.update()
    for m in mats: me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); c.objects.link(o); return o


def _half(name, c, mt, r, loc=(0, 0, 0), scale=(1, 1, 1), keep_x=None, seg=96, rings=48):
    """UV sphere (r, loc, scale) cut at y = 0 (keeps y >= 0); keep_x=('lt'|'gt', x) also cuts at a plane x = const"""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V(loc)) @ Matrix.Diagonal(V(scale)).to_4x4(), verts=bm.verts)
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, 0), plane_no=(0, -1, 0), clear_outer=True)
    if keep_x:
        side, x0 = keep_x; g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(x0, 0, 0), plane_no=(1, 0, 0) if side == 'lt' else (-1, 0, 0), clear_outer=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    if mt: me.materials.append(mt)
    return o


def _solid(o, th, mats, offset=-1.0):
    """solidify with rim fill: mats = (outer, inner, rim)"""
    for m in mats[1:]: o.data.materials.append(m)
    md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = th; md.offset = offset; md.use_rim = True; md.use_even_offset = False
    md.material_offset = 1; md.material_offset_rim = 2; return md


def _val(nt, name, v=0.0):
    n = nt.nodes.new('ShaderNodeValue'); n.name = name; n.label = name; n.outputs[0].default_value = v; return n


def _math(nt, op, a=None, b=None, va=None, vb=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, (x, vx) in enumerate(((a, va), (b, vb))):
        if x is not None: nt.links.new(x, n.inputs[i])
        elif vx is not None: n.inputs[i].default_value = vx
    return n.outputs[0]


def _mixc(nt, fac, c1, c2):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MIX'
    nt.links.new(fac, n.inputs['Factor'])
    for sock, c in ((n.inputs[6], c1), (n.inputs[7], c2)):
        if isinstance(c, tuple): sock.default_value = (*c, 1)
        else: nt.links.new(c, sock)
    return n.outputs[2]


def _light(n, loc, e, s, coll, look, col=(1, 1, 1)):
    ld = bpy.data.lights.new(n, 'AREA'); ld.energy = e; ld.size = s; ld.color = col
    o = bpy.data.objects.new(n, ld); coll.objects.link(o); o.location = loc
    o.rotation_euler = (V(look) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); return o


def ss(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


# =====================================================================================================================
class EyeCut:
    R = 12.0          # eyeball radius (units)
    CX = 5.84         # cornea sphere centre (x); cornea r 7.8 -> apex x 13.64; meets the sclera at x = 10

    def __init__(self, c, origin=(0, 0, 0), K=10.0):
        self.c = c; s = K / 1000.0
        self.root = bpy.data.objects.new('eye_root', None); c.objects.link(self.root)
        self.root.matrix_world = Matrix.Translation(V(origin)) @ Matrix.Scale(s, 4)
        R = self.root
        m_scl = L.mat('eye_sclera', (0.93, 0.90, 0.86), 0.35, sss=0.15, coat=0.4)
        L.bumpy(m_scl, 3.0, 0.08, dist=0.02)
        m_ret = L.mat('eye_retina', (0.55, 0.10, 0.07), 0.5, sss=0.2)
        m_rim = L.mat('eye_scl_cut', (0.90, 0.80, 0.74), 0.6, sss=0.2)
        self._veins(m_scl)
        m_cor = L.mat('eye_cornea', (0.80, 0.92, 1.0), 0.03, trans=0.92, coat=0.6); L.bsdf(m_cor).inputs['IOR'].default_value = 1.376
        m_corc = L.mat('eye_cornea_cut', (0.70, 0.85, 0.95), 0.25, alpha=0.85, sss=0.1)
        m_iris = L.mat('eye_iris', (0.22, 0.10, 0.04), 0.45, sss=0.1); L.bumpy(m_iris, 9.0, 0.3, dist=0.02, stretch=(1, 1, 6))
        m_lens = L.mat('eye_lens', (0.97, 0.93, 0.78), 0.05, trans=0.75, coat=0.3)
        m_lensc = L.mat('eye_lens_cut', (0.92, 0.86, 0.66), 0.3, alpha=0.9)
        m_nerve = L.mat('eye_nerve', (0.95, 0.85, 0.55), 0.5, sss=0.2)
        self.m_film = self._film_mat()
        # sclera: shell cut at y = 0 and at x = 10 (where the cornea sits)
        self.scl = _half('eye_sclera', c, m_scl, self.R, keep_x=('lt', 10.0)); _solid(self.scl, 0.9, (m_scl, m_ret, m_rim))
        self.cor = _half('eye_cornea', c, m_cor, 7.8, loc=(self.CX, 0, 0), keep_x=('gt', 10.0)); _solid(self.cor, 0.6, (m_cor, m_cor, m_corc))
        self.film = _half('eye_film', c, self.m_film, 8.15, loc=(self.CX, 0, 0), keep_x=('gt', 10.0)); _solid(self.film, 0.45, (self.m_film, self.m_film, self.m_film), offset=1.0)
        # iris: an annulus in the plane x = 10.3 (pupil r 2.4), lens behind it
        vs, fs = [], []; n = 64; th = 0.55
        for i in range(n + 1):
            a = -math.pi / 2 + math.pi * i / n          # half ring, y >= 0
            for r_ in (2.4, 6.5):
                for dx in (0.0, th):
                    vs.append((10.3 - dx, max(0.0, r_ * math.cos(a)), r_ * math.sin(a)))
        for i in range(n):
            a0, a1 = i * 4, (i + 1) * 4
            for (p, q) in ((0, 2), (1, 3), (0, 1), (2, 3)):
                fs.append([a0 + p, a0 + q, a1 + q, a1 + p])
        fs.append([0, 1, 3, 2]); fs.append([n * 4 + 0, n * 4 + 2, n * 4 + 3, n * 4 + 1])
        self.iris = _mesh('eye_iris', vs, fs, c, (m_iris,))
        self.lens = _half('eye_lens', c, m_lens, 4.6, loc=(8.0, 0, 0), scale=(0.42, 1, 1)); _solid(self.lens, 0.4, (m_lens, m_lens, m_lensc))
        self.nerve = L.cyl('eye_optic', 1.7, 7.0, (-14.8, 1.8, -0.8), m_nerve, c, rot=(0, 90, 0), verts=32)
        # eyelids in section (+ skin cap), lashes; the lid pieces are built with the edge at angle 0 and rotated about y
        m_skin = L.mat('eye_lid_skin', (0.68, 0.45, 0.33), 0.45, sss=0.35); L.bumpy(m_skin, 18.0, 0.15, dist=0.02)
        m_conj = L.mat('eye_lid_conj', (0.86, 0.45, 0.42), 0.3, sss=0.3, coat=0.5)
        m_lcut = L.mat('eye_lid_cut', (0.74, 0.30, 0.26), 0.5, sss=0.3)
        m_lash = L.mat('eye_lash', (0.05, 0.035, 0.03), 0.45)
        self.up = self._lid('eye_lid_up', c, (m_skin, m_conj, m_lcut), +1); self.lo = self._lid('eye_lid_lo', c, (m_skin, m_conj, m_lcut), -1)
        self.lashes = []
        rnd = random.Random(3)
        for lid, sg in ((self.up, 1), (self.lo, -1)):
            for i in range(9 if sg > 0 else 6):
                y = 0.8 + i * (10.5 / (9 if sg > 0 else 6)) + rnd.uniform(-0.3, 0.3); r0 = 15.0
                ln = (4.6 if sg > 0 else 3.0) * rnd.uniform(0.85, 1.1)
                p0 = V((r0, y, 0.25 * sg)); p1 = p0 + V((ln * 0.55, 0, 0.35 * ln * sg)); p2 = p0 + V((ln * 0.85, 0, 0.9 * ln * sg))
                o = L.tube(f'eye_lash{len(self.lashes)}', [p0, p1, p2], 0.2, m_lash, c, res=2, radii=[1.0, 0.7, 0.25]); o.parent = lid
                self.lashes.append(o)
        for o in (self.scl, self.cor, self.film, self.iris, self.lens, self.nerve, self.up, self.lo): o.parent = R
        self.set()

    def _veins(self, m):
        """a few faint red vessels on the white (noise ridges)"""
        nt = m.node_tree; b = L.bsdf(m)
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; nz.inputs['Detail'].default_value = 6; nz.inputs['Distortion'].default_value = 1.5
        ridge = _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', nz.outputs['Fac'], None, vb=0.5))
        v = _math(nt, 'LESS_THAN', ridge, None, vb=0.018)
        self.red = _val(nt, 'red', 0.35)
        f = _math(nt, 'MULTIPLY', v, self.red.outputs[0])
        nt.links.new(_mixc(nt, f, (0.93, 0.90, 0.86), (0.75, 0.12, 0.10)), b.inputs['Base Color'])

    def _film_mat(self):
        m = bpy.data.materials.new('eye_film'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (0.55, 0.85, 1.0, 1); b.inputs['Roughness'].default_value = 0.02
        b.inputs['Transmission Weight'].default_value = 0.6; b.inputs['IOR'].default_value = 1.336
        b.inputs['Emission Color'].default_value = (0.25, 0.75, 1.0, 1)
        self.f_glow = _val(nt, 'glow', 2.5); self.f_film = _val(nt, 'film', 1.0); self.f_dry = _val(nt, 'dry', 0.0)
        nt.links.new(self.f_glow.outputs[0], b.inputs['Emission Strength'])
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.45; nz.inputs['Detail'].default_value = 2
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        # alpha = film * (noise > 0.3 + 0.45 * dry)
        thr = nt.nodes.new('ShaderNodeMath'); thr.operation = 'MULTIPLY_ADD'; nt.links.new(self.f_dry.outputs[0], thr.inputs[0]); thr.inputs[1].default_value = 0.42; thr.inputs[2].default_value = 0.12
        k2 = _math(nt, 'GREATER_THAN', nz.outputs['Fac'], thr.outputs[0])
        a = _math(nt, 'MULTIPLY', k2, self.f_film.outputs[0])
        nt.links.new(a, b.inputs['Alpha'])
        m.blend_method = 'HASHED' if hasattr(m, 'blend_method') else None
        return m

    def _lid(self, name, c, mats, sg):
        """curved lid slab: angles 0..sg*52 deg about y (edge at 0), radii 14.1..16.6, y 0..12; rounded margin"""
        vs, fs = [], []
        na, ny = 30, 6
        prof = []
        for i in range(na + 1):
            a = math.radians(52.0 * i / na) * sg
            prof.append((a, 13.85, 16.2))
        # rounded margin: shrink thickness toward the edge
        for i, (a, ri, ro) in enumerate(prof[:5]):
            k = (i + 1) / 5.0; mid = (ri + ro) / 2; h = (ro - ri) / 2 * (0.55 + 0.45 * math.sqrt(k)); prof[i] = (a, mid - h, mid + h)
        ys = [12.0 * j / ny for j in range(ny + 1)]
        idx = {}
        for i, (a, ri, ro) in enumerate(prof):
            for j, y in enumerate(ys):
                for k, r in enumerate((ri, ro)):
                    idx[(i, j, k)] = len(vs); vs.append((r * math.cos(a), y, r * math.sin(a)))
        mi = []
        for i in range(na):
            for j in range(ny):
                f = [idx[(i, j, 0)], idx[(i + 1, j, 0)], idx[(i + 1, j + 1, 0)], idx[(i, j + 1, 0)]]; fs.append(f if sg > 0 else f[::-1]); mi.append(1)   # inner (conjunctiva)
                f = [idx[(i, j, 1)], idx[(i, j + 1, 1)], idx[(i + 1, j + 1, 1)], idx[(i + 1, j, 1)]]; fs.append(f if sg > 0 else f[::-1]); mi.append(0)   # skin
        for i in range(na):
            f = [idx[(i, 0, 0)], idx[(i, 0, 1)], idx[(i + 1, 0, 1)], idx[(i + 1, 0, 0)]]; fs.append(f if sg > 0 else f[::-1]); mi.append(2)           # cut face
            f = [idx[(i, ny, 0)], idx[(i + 1, ny, 0)], idx[(i + 1, ny, 1)], idx[(i, ny, 1)]]; fs.append(f if sg > 0 else f[::-1]); mi.append(0)
        for j in range(ny):
            f = [idx[(0, j, 0)], idx[(0, j + 1, 0)], idx[(0, j + 1, 1)], idx[(0, j, 1)]]; fs.append(f if sg > 0 else f[::-1]); mi.append(0)              # margin
            f = [idx[(na, j, 0)], idx[(na, j, 1)], idx[(na, j + 1, 1)], idx[(na, j + 1, 0)]]; fs.append(f if sg > 0 else f[::-1]); mi.append(0)
        o = _mesh(name, vs, fs, c, mats)
        for p, k in zip(o.data.polygons, mi): p.material_index = k
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
        md = o.modifiers.new('sub', 'SUBSURF'); md.levels = 1; md.render_levels = 2
        return o

    def set(self, lid=0.0, film=1.0, dry=0.0, glow=2.5, red=0.35):
        up_open, lo_open = 27.0, -30.0
        au = up_open * (1 - lid) + 1.0 * lid; al = lo_open * (1 - lid) - 1.0 * lid
        self.up.rotation_euler = (0, -math.radians(au), 0); self.lo.rotation_euler = (0, -math.radians(al), 0)
        self.f_film.outputs[0].default_value = film; self.f_dry.outputs[0].default_value = dry; self.f_glow.outputs[0].default_value = glow
        self.red.outputs[0].default_value = red

    def world(self, p): return self.root.matrix_world @ V(p)


# =====================================================================================================================
X0, X1, Y0, Y1 = -16.0, 16.0, 0.0, 14.0
SORE = (0.0, 7.5)


def hsurf(x, y): return -(x * x + (y - 7.0) ** 2) / 180.0


def nfield(x, y):
    """0..1 noise that sets where the film breaks first"""
    v = noise.noise(V((x * 0.21 + 3.1, y * 0.21 - 1.7, 0.37)))
    v2 = noise.noise(V((x * 0.55 - 7.0, y * 0.55 + 2.0, 1.3)))
    return max(0.0, min(1.0, 0.5 + 0.55 * v + 0.18 * v2))


class Surface:
    FILM = 1.1         # tear film thickness (units)
    EPI = 1.7          # epithelium thickness

    def __init__(self, c, origin=(0, 0, 0), K=10.0):
        self.c = c; s = K / 1000.0
        self.root = bpy.data.objects.new('cs_root', None); c.objects.link(self.root)
        self.root.matrix_world = Matrix.Translation(V(origin)) @ Matrix.Scale(s, 4)
        R = self.root; rnd = random.Random(5)
        # ---- stroma block (front face y = 0 is the cut)
        self.m_str, self.m_strc = self._stroma_mats()
        nx, ny = 64, 28; vs = []; fs = []; mi = []
        top = lambda x, y: hsurf(x, y) - self.EPI
        zb = -10.5
        grid = [[(X0 + (X1 - X0) * i / nx, Y0 + (Y1 - Y0) * j / ny) for j in range(ny + 1)] for i in range(nx + 1)]
        T = {}; B = {}
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = grid[i][j]; T[i, j] = len(vs); vs.append((x, y, top(x, y))); B[i, j] = len(vs); vs.append((x, y, zb))
        for i in range(nx):
            for j in range(ny):
                fs.append([T[i, j], T[i + 1, j], T[i + 1, j + 1], T[i, j + 1]]); mi.append(0)
                fs.append([B[i, j], B[i, j + 1], B[i + 1, j + 1], B[i + 1, j]]); mi.append(0)
        for i in range(nx):
            fs.append([T[i, 0], B[i, 0], B[i + 1, 0], T[i + 1, 0]]); mi.append(1)          # front cut
            fs.append([T[i, ny], T[i + 1, ny], B[i + 1, ny], B[i, ny]]); mi.append(0)
        for j in range(ny):
            fs.append([T[0, j], T[0, j + 1], B[0, j + 1], B[0, j]]); mi.append(1)
            fs.append([T[nx, j], B[nx, j], B[nx, j + 1], T[nx, j + 1]]); mi.append(1)
        self.stroma = _mesh('cs_stroma', vs, fs, c, (self.m_str, self.m_strc), smooth=False)
        for p, k in zip(self.stroma.data.polygons, mi): p.material_index = k
        bm = bmesh.new(); bm.from_mesh(self.stroma.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(self.stroma.data); bm.free()
        # ---- epithelium: one mesh of flattened cells; per-vertex attributes: nz (film noise at the cell), cd (distance to the ulcer)
        self.m_epi = self._epi_mat()
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0); ico_v = [tuple(v.co) for v in bm.verts]; ico_f = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
        vs, fs, nzs, cds, rnds = [], [], [], [], []
        sp = 1.05
        for layer in range(2):
            yy = 0.45 + layer * 0.0
            j = 0
            while True:
                y = 0.45 + j * sp * 0.87
                if y > Y1 - 0.3: break
                xo = (sp / 2) * (j % 2)
                i = 0
                while True:
                    x = X0 + 0.5 + xo + i * sp
                    if x > X1 - 0.5: break
                    jx, jy = rnd.uniform(-0.12, 0.12), rnd.uniform(-0.1, 0.1)
                    cx, cy = x + jx, y + jy
                    if layer == 0:
                        cz = hsurf(cx, cy) - 0.55; sc = (0.62 * rnd.uniform(0.9, 1.1), 0.58 * rnd.uniform(0.9, 1.1), 0.40)
                    else:
                        cz = hsurf(cx, cy) - 1.25; sc = (0.50, 0.50, 0.42)
                    base = len(vs)
                    for (a, b, c_) in ico_v: vs.append((cx + a * sc[0], cy + b * sc[1], cz + c_ * sc[2]))
                    for f in ico_f: fs.append([base + k for k in f])
                    nv = nfield(cx, cy); cd = math.hypot(cx - SORE[0], cy - SORE[1]) + rnd.uniform(-0.3, 0.3); rr = rnd.random()
                    nzs += [nv] * len(ico_v); cds += [cd] * len(ico_v); rnds += [rr] * len(ico_v)
                    i += 1
                j += 1
        self.epi = _mesh('cs_epi', vs, fs, c, (self.m_epi,))
        for nm, arr in (('nz', nzs), ('cd', cds), ('rr', rnds)):
            at = self.epi.data.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set('value', arr)
        # ---- tear film: height field (top grid + front skirt), updated per frame
        self.m_film = self._film_mat()
        fx, fy = 150, 66
        self.fgrid = [(X0 + (X1 - X0) * i / fx, Y0 + (Y1 - Y0) * j / fy) for i in range(fx + 1) for j in range(fy + 1)]
        self.fn = [nfield(x, y) for x, y in self.fgrid]; self.fh = [hsurf(x, y) for x, y in self.fgrid]
        vs = [(x, y, h) for (x, y), h in zip(self.fgrid, self.fh)]
        sk0 = len(vs)
        for i in range(fx + 1):
            x, y = self.fgrid[i * (fy + 1)]; vs.append((x, y, hsurf(x, y) - 0.45))
        fs = []
        for i in range(fx):
            for j in range(fy):
                a = i * (fy + 1) + j; fs.append([a, a + fy + 1, a + fy + 2, a + 1])
            fs.append([sk0 + i, sk0 + i + 1, (i + 1) * (fy + 1), i * (fy + 1)])
        self.filmo = _mesh('cs_film', vs, fs, c, (self.m_film,))
        bm = bmesh.new(); bm.from_mesh(self.filmo.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(self.filmo.data); bm.free()
        self.fdim = (fx, fy); self.sk0 = sk0
        # ---- corneal nerves: trunks rise through the stroma, branch, end just under the cells
        nm_, self.nerve_em = L.glow('cs_nerve', (1.0, 0.85, 0.25), 0.0, alpha=0.95, blend=0.15)
        self.m_nerve = nm_
        self.nerves = []
        for k, (x, y) in enumerate([(-11, 1.2), (-6.5, 1.0), (-2, 1.4), (3, 1.1), (7.5, 1.3), (12, 1.0), (-9, 6), (5, 8)]):
            z0 = -9.0; top_ = hsurf(x, y) - 1.9
            pts = [V((x, y, z0)), V((x + 0.6, y + 0.2, (z0 + top_) / 2)), V((x + 1.4, y + 0.1, top_))]
            o = L.tube(f'cs_nerve{k}', L.smooth_path(pts, 4), 0.16, nm_, c, res=2); self.nerves.append(o)
            for b_ in range(3):
                dx = rnd.uniform(-2.2, 2.2); q = pts[-1]
                tip = V((q.x + dx, q.y + rnd.uniform(-0.2, 0.5), hsurf(q.x + dx, q.y) - 0.7))
                o = L.tube(f'cs_nerve{k}_{b_}', [q, q.lerp(tip, 0.5) + V((0, 0, -0.3)), tip], 0.07, nm_, c, res=2); self.nerves.append(o)
        # ---- ulcer crater + bacteria
        m_ulc = L.mat('cs_ulcer', (0.86, 0.84, 0.78), 0.75, sss=0.1); L.bumpy(m_ulc, 2.5, 0.6, dist=0.05)
        vs, fs = [], []; nr, na = 10, 48
        for i in range(nr + 1):
            r = 3.4 * i / nr
            for j in range(na):
                a = 2 * math.pi * j / na; x, y = SORE[0] + r * math.cos(a), SORE[1] + r * math.sin(a)
                depth = 1.1 * (1 - (r / 3.4) ** 2) + 0.15
                vs.append((r * math.cos(a), r * math.sin(a), hsurf(x, y) - self.EPI * 0.35 - depth - hsurf(*SORE)))
        for i in range(nr):
            for j in range(na):
                a = i * na + j; b = i * na + (j + 1) % na; fs.append([a, b, b + na, a + na])
        self.ulcer = _mesh('cs_ulcer', vs, fs, c, (m_ulc,)); self.ulcer.location = (SORE[0], SORE[1], hsurf(*SORE))
        m_bug = L.mat('cs_bug', (0.42, 0.85, 0.22), 0.35, emit=(0.30, 0.9, 0.15), es=0.35, sss=0.2)
        self.bugs = []
        for k in range(42):
            o = L.ico(f'cs_bug{k}', 1.0, (0, 0, 0), m_bug, c, sub=2); o.scale = (0.55, 0.22, 0.22)
            a0 = rnd.uniform(0, 2 * math.pi); r0 = rnd.uniform(6.0, 12.0); x0 = SORE[0] + r0 * math.cos(a0); y0 = min(Y1 - 0.5, max(0.6, SORE[1] + r0 * math.sin(a0) * 0.6))
            a1 = rnd.uniform(0, 2 * math.pi); r1 = rnd.uniform(0.0, 2.6); x1 = SORE[0] + r1 * math.cos(a1); y1 = SORE[1] + r1 * math.sin(a1) * 0.8
            o['p0'] = (x0, y0, hsurf(x0, y0) + rnd.uniform(1.5, 4.5)); o['p1'] = (x1, y1, hsurf(x1, y1) - 1.0 - 0.6 * (1 - r1 / 2.6))
            o['ph'] = rnd.uniform(0, 6.28); o['rz'] = rnd.uniform(0, 180); o['dl'] = rnd.uniform(0, 0.35)
            self.bugs.append(o)
        # ---- Placido rings: seen only as a reflection in the wet film
        m_ring, self.ring_em = L.emis('cs_ring', (1.0, 0.98, 0.92), 6.0)
        self.rings = []
        for k, r in enumerate((4.0, 8.0, 12.0, 16.0, 20.0, 24.0)):
            bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.55, location=(0, 0, 0), major_segments=96, minor_segments=8)
            o = bpy.context.object; o.name = f'cs_ring{k}'; L.into(c, [o]); o.data.materials.append(m_ring)
            o.location = (0.0, 7.0, 34.0); o.visible_camera = False; o.visible_diffuse = False; o.visible_transmission = False; o.visible_volume_scatter = False; o.visible_shadow = False
            self.rings.append(o)
        for o in [self.stroma, self.epi, self.filmo, self.ulcer] + self.nerves + self.bugs + self.rings: o.parent = R
        for o in self.nerves + self.bugs + self.rings + [self.filmo]: o.visible_shadow = False
        self.set()

    # ---- materials -------------------------------------------------------------------------------------------------
    def _stroma_mats(self):
        m = bpy.data.materials.new('cs_stroma'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = 0.35; b.inputs['Subsurface Weight'].default_value = 0.3; b.inputs['Coat Weight'].default_value = 0.2
        self.cloud = _val(nt, 'cloud', 0.0)
        nt.links.new(_mixc(nt, self.cloud.outputs[0], (0.36, 0.55, 0.82), (0.93, 0.93, 0.90)), b.inputs['Base Color'])
        tw = _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', None, self.cloud.outputs[0], va=1.0), None, vb=0.0)
        nt.links.new(tw, b.inputs['Transmission Weight'])
        mc = bpy.data.materials.new('cs_stroma_cut'); mc.use_nodes = True; nt = mc.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = 0.45; b.inputs['Subsurface Weight'].default_value = 0.2
        tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
        wv.inputs['Scale'].default_value = 0.9; wv.inputs['Distortion'].default_value = 2.5; wv.inputs['Detail'].default_value = 3
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        c1 = _mixc(nt, wv.outputs['Fac'], (0.30, 0.48, 0.78), (0.55, 0.72, 0.92))
        c2 = _mixc(nt, self.cloud.outputs[0], c1, (0.94, 0.94, 0.91))
        nt.links.new(c2, b.inputs['Base Color'])
        return m, mc

    def _epi_mat(self):
        m = bpy.data.materials.new('cs_epi'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = 0.28; b.inputs['Subsurface Weight'].default_value = 0.35; b.inputs['Subsurface Radius'].default_value = (0.4, 0.3, 0.3)
        b.inputs['Coat Weight'].default_value = 0.5
        self.e_dry = _val(nt, 'dry', 0.0); self.e_sore = _val(nt, 'sore_r', 0.0); self.e_fluo = _val(nt, 'fluo', 0.0)
        an = nt.nodes.new('ShaderNodeAttribute'); an.attribute_name = 'nz'
        ac = nt.nodes.new('ShaderNodeAttribute'); ac.attribute_name = 'cd'
        ar = nt.nodes.new('ShaderNodeAttribute'); ar.attribute_name = 'rr'
        # dry where the film is gone: nz < thr(dry)
        thr = nt.nodes.new('ShaderNodeMath'); thr.operation = 'MULTIPLY_ADD'; nt.links.new(self.e_dry.outputs[0], thr.inputs[0]); thr.inputs[1].default_value = 1.05; thr.inputs[2].default_value = -0.05
        dmask = _math(nt, 'LESS_THAN', an.outputs['Fac'], thr.outputs[0])
        base = _mixc(nt, ar.outputs['Fac'], (0.92, 0.60, 0.55), (0.82, 0.48, 0.46))
        dry_c = _mixc(nt, ar.outputs['Fac'], (0.74, 0.70, 0.62), (0.66, 0.62, 0.55))
        col = _mixc(nt, dmask, base, dry_c)
        col = _mixc(nt, self.e_fluo.outputs[0], col, (0.05, 0.07, 0.16))       # cobalt light: the cells read dark blue
        nt.links.new(col, b.inputs['Base Color'])
        rough = _math(nt, 'MULTIPLY_ADD', dmask, None, va=None, vb=0.45); rough.node.inputs[2].default_value = 0.25
        nt.links.new(rough, b.inputs['Roughness'])
        cw = _math(nt, 'SUBTRACT', None, dmask, va=0.6); nt.links.new(cw, b.inputs['Coat Weight'])
        keep = _math(nt, 'GREATER_THAN', ac.outputs['Fac'], self.e_sore.outputs[0])
        nt.links.new(keep, b.inputs['Alpha'])
        return m

    def _film_mat(self):
        m = bpy.data.materials.new('cs_film'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = 0.01; b.inputs['IOR'].default_value = 1.336; b.inputs['Transmission Weight'].default_value = 1.0
        self.f_fluo = _val(nt, 'fluo', 0.0); self.f_glow = _val(nt, 'glow', 0.3)
        nt.links.new(_mixc(nt, self.f_fluo.outputs[0], (0.45, 0.80, 1.0), (0.25, 1.0, 0.35)), b.inputs['Base Color'])
        nt.links.new(_mixc(nt, self.f_fluo.outputs[0], (0.30, 0.65, 1.0), (0.20, 1.0, 0.28)), b.inputs['Emission Color'])
        es = _math(nt, 'MULTIPLY_ADD', self.f_fluo.outputs[0], None, vb=3.2); nt.links.new(self.f_glow.outputs[0], es.node.inputs[2])
        nt.links.new(es, b.inputs['Emission Strength'])
        return m

    # ---- per frame ---------------------------------------------------------------------------------------------------
    def set(self, dry=0.0, flood=0.0, t=0.0, fluo=0.0, nerve=0.0, sore=0.0, bugs=0.0, cloud=0.0, rings=0.0, glow=0.3):
        import numpy as np
        fx, fy = self.fdim; n = (fx + 1) * (fy + 1)
        if not hasattr(self, '_np'):
            self._np = (np.array(self.fn), np.array(self.fh), np.array([p[0] for p in self.fgrid]), np.array([p[1] for p in self.fgrid]))
        nz, hh, xx, yy = self._np
        thr = -0.05 + 1.05 * dry
        k = np.clip((nz - thr) / 0.10, 0.0, 1.0); k = k * k * (3 - 2 * k)
        th = self.FILM * (1.0 + 2.6 * flood) * k
        rip = flood * 0.35 * np.sin(xx * 0.9 - t * 7.0) * np.sin(yy * 0.7 + t * 3.0)
        z = np.where(th > 0.03, hh + th + rip * (th > 0.03), hh - 0.45)
        co = np.empty((n + fx + 1) * 3); self.filmo.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        co[:n, 2] = z
        front = np.arange(fx + 1) * (fy + 1)
        co[n:, 2] = np.where(th[front] > 0.03, hh[front] - 0.45, hh[front] - 0.6)
        self.filmo.data.vertices.foreach_set('co', co.ravel()); self.filmo.data.update()
        self.e_dry.outputs[0].default_value = dry; self.e_fluo.outputs[0].default_value = fluo
        self.f_fluo.outputs[0].default_value = fluo; self.f_glow.outputs[0].default_value = glow
        self.e_sore.outputs[0].default_value = 3.6 * sore
        self.ulcer.scale = (max(0.02, sore), max(0.02, sore), max(0.02, sore))
        self.ulcer.hide_render = sore < 0.02
        self.nerve_em.inputs['Strength'].default_value = 6.0 * nerve
        for o in self.nerves:
            h_ = nerve < 0.02
            if o.hide_render != h_: o.hide_render = h_
        self.cloud.outputs[0].default_value = cloud
        for o in self.rings:
            h_ = rings < 0.02
            if o.hide_render != h_: o.hide_render = h_
        self.ring_em.inputs['Strength'].default_value = 6.0 * rings
        for o in self.bugs:
            u = ss((bugs - o['dl']) / 0.65)
            p0, p1 = V(o['p0']), V(o['p1']); p = p0.lerp(p1, u)
            w = 0.25 * math.sin(t * 6 + o['ph'])
            o.location = p + V((w, 0.2 * math.cos(t * 5 + o['ph']), 0))
            o.rotation_euler = (0, 0, math.radians(o['rz'] + 40 * math.sin(t * 3 + o['ph'])))
            h_ = bugs < 0.02
            if o.hide_render != h_: o.hide_render = h_

    def world(self, p): return self.root.matrix_world @ V(p)
