"""kwwater - inside models for the water-intoxication Short (NEW16 "What If You Drank Too Much Water?").

Kidneys(c, origin)  BodyParts3D 4.0 kidneys, ureters and bladder (real size) with the lumbar spine, lower ribs, sacrum and
                    hip bones as a ghost skeleton; blue water beads run down the ureters into the bladder (rate), water
                    rains in from above (flood), the bladder fills (fill).
Head(c, origin)     BodyParts3D 4.0 skull (11 bones + mandible + teeth, as kwear.Skull) as a see-through ghost and the
                    whole BodyParts3D brain (59 parts) inside it; set(swell, press, ache, zap, t): the brain grows a few %
                    against the skull, glows red where it presses, a headache pulse at the front, seizure flicker.
Blood(c, origin)    inside a blood vessel (stylised): red blood cells, yellow salt grains (sodium) and blue water beads
                    flow past; set(t, water): water beads multiply and the salt grains spread out (diluted).
Cells(c, origin)    a cluster of body cells (stylised): membrane, nucleus, organelles; blue water beads stream in and the
                    cells swell like balloons (set(t, swell)).
Credit: BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution 4.0 International.
"""
import bpy, bmesh, math, os, random, gzip
from mathutils import Vector as V, Matrix
import kwlib as L

HERE = os.path.dirname(os.path.abspath(__file__))
BP = os.path.join(HERE, '..', '..', 'third_party', 'bodyparts3d')
URINARY = {'kid_r': 'FJ3147', 'kid_l': 'FJ3145', 'ure_r': 'FJ3146', 'ure_l': 'FJ3144', 'bladder': 'FJ3149'}
BRAIN_DIR = os.path.join(BP, 'organs')


def ss(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def _obj(path):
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


def _light(n, loc, e, s, coll, look, col=(1, 1, 1)):
    ld = bpy.data.lights.new(n, 'AREA'); ld.energy = e; ld.size = s; ld.color = col
    o = bpy.data.objects.new(n, ld); coll.objects.link(o); o.location = loc
    o.rotation_euler = (V(look) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); return o


def _ghost(name, col, alpha=0.22, edge=0.75, es=0.0):
    """see-through x-ray material: mostly clear face-on, denser at the silhouette (bone / skin ghost)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); pb = nt.nodes.new('ShaderNodeBsdfPrincipled')
    pb.inputs['Base Color'].default_value = (*col, 1); pb.inputs['Roughness'].default_value = 0.45
    pb.inputs['Coat Weight'].default_value = 0.3
    if es: pb.inputs['Emission Color'].default_value = (*col, 1); pb.inputs['Emission Strength'].default_value = es
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'MULTIPLY_ADD'; mth.inputs[1].default_value = edge; mth.inputs[2].default_value = alpha
    cl = nt.nodes.new('ShaderNodeClamp'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lw.outputs['Facing'], mth.inputs[0]); nt.links.new(mth.outputs[0], cl.inputs[0]); nt.links.new(cl.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(pb.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    return m


def _organ(name, col, rough=0.32, sss=0.25, coat=0.55, bump=(70.0, 0.25, 4.0, 0.0006)):
    m = L.mat(name, col, rough, sss=sss, coat=coat); L.bumpy(m, *bump)
    b = L.bsdf(m); b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.25); b.inputs['Subsurface Scale'].default_value = 0.004
    b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = 0.0
    return m


def _water_mat(name='kww_water', es=1.6):
    m = L.mat(name, (0.35, 0.72, 1.0), 0.05, trans=0.6, coat=0.6, emit=(0.18, 0.55, 1.0), es=es)
    L.bsdf(m).inputs['IOR'].default_value = 1.33
    return m


def _centreline(vs, n=18):
    """ureter centre line: mean of the vertices in n height bins, top (kidney) -> bottom (bladder)"""
    z0 = min(v[2] for v in vs); z1 = max(v[2] for v in vs); out = []
    for i in range(n):
        a = z1 - (z1 - z0) * i / n; b = z1 - (z1 - z0) * (i + 1) / n
        sl = [v for v in vs if b <= v[2] <= a]
        if sl: out.append(V((sum(v[0] for v in sl) / len(sl), sum(v[1] for v in sl) / len(sl), sum(v[2] for v in sl) / len(sl))))
    return out


def _along(pts, u):
    """point at fraction u (0..1) of a polyline"""
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]; tot = sum(seg); d = max(0.0, min(1.0, u)) * tot
    for i, s in enumerate(seg):
        if d <= s or i == len(seg) - 1: return pts[i].lerp(pts[i + 1], min(1.0, d / max(s, 1e-9)))
        d -= s
    return pts[-1]


# =====================================================================================================================
class Kidneys:
    C = V((0.0, -90.0, 960.0))      # BP3D mm: between the kidneys
    def __init__(self, c, origin, k=1.0):
        self.c = c; self.root = bpy.data.objects.new('kid_root', None); c.objects.link(self.root)
        self.root.matrix_world = Matrix.Translation(V(origin)) @ Matrix.Scale(0.001 * k, 4) @ Matrix.Translation(-self.C)
        self.kmat = _organ('kww_kidney', (0.42, 0.07, 0.06), 0.30, 0.3, 0.6)
        um = _organ('kww_ureter', (0.85, 0.70, 0.52), 0.35, 0.3, 0.5, (90.0, 0.2, 3.0, 0.0004))
        self.bmat = _organ('kww_bladder', (0.80, 0.50, 0.42), 0.30, 0.35, 0.6)
        bone = _ghost('kww_bone', (0.80, 0.86, 0.95), 0.03, 0.32)
        self.objs = {}; self.lines = []
        for k_, f in URINARY.items():
            vs, fs = _obj(os.path.join(BRAIN_DIR, f + '.obj.gz'))
            o = _mesh('kid_' + k_, vs, fs, c, self.kmat if k_.startswith('kid') else um if k_.startswith('ure') else self.bmat); o.parent = self.root
            sm = o.modifiers.new('s', 'SMOOTH'); sm.factor = 0.5; sm.iterations = 2
            self.objs[k_] = o
            if k_.startswith('ure'): self.lines.append(_centreline(vs))
        # ghost skeleton round them (trunk/ parts: lumbar vertebrae, ribs 11-12, sacrum, hip bones)
        names = {}
        for ln in open(os.path.join(BP, 'trunk', 'names.tsv')):
            a = ln.rstrip('\n').split('\t')
            if len(a) >= 2: names[a[0]] = a[1]
        want = ('lumbar vertebra', 'Sacrum', 'hip bone', 'Eleventh rib', 'Twelfth rib', 'Tenth rib', 'Twelfth thoracic', 'Eleventh thoracic')
        for fid, nm in names.items():
            if any(w.lower() in nm.lower() for w in want):
                p = os.path.join(BP, 'trunk', fid + '.obj.gz')
                if not os.path.exists(p): continue
                vs, fs = _obj(p); o = _mesh('kid_bone_' + fid, vs, fs, c, bone); o.parent = self.root
                o.visible_shadow = False
        # bladder water (a shrunken copy of the bladder, blue)
        self.wmat = _water_mat('kww_bladder_water', 2.0)
        bo = self.objs['bladder']; me = bo.data.copy(); w = bpy.data.objects.new('kid_bwater', me); c.objects.link(w); w.parent = self.root
        me.materials.clear(); me.materials.append(self.wmat)
        cb = sum((v.co for v in me.vertices), V()) / len(me.vertices); self.bc = cb
        for v in me.vertices: v.co = cb + (v.co - cb) * 0.82
        self.bwater = w
        # beads: 14 per ureter + 40 rain drops
        dm = _water_mat('kww_bead', 2.4)
        self.beads = [L.sphere(f'kid_bead{i}', 1.0, (0, 0, 0), dm, c, 16, 8) for i in range(28)]
        self.rain = [L.sphere(f'kid_rain{i}', 1.0, (0, 0, 0), dm, c, 16, 8) for i in range(40)]
        rnd = random.Random(5); self.rp = [(rnd.uniform(-130, 130), rnd.uniform(-170, -40), rnd.random(), rnd.uniform(0.7, 1.3)) for _ in self.rain]
        for o in self.beads + self.rain: o.visible_shadow = False
        lc = self.world(V((0, -90, 960)))
        _light('kid_key', lc + V((-0.35, -0.55, 0.35)), 60, 0.5, c, lc); _light('kid_fill', lc + V((0.45, -0.45, -0.1)), 25, 0.6, c, lc)
        _light('kid_rim', lc + V((0.2, 0.5, 0.3)), 45, 0.5, c, lc)

    def world(self, v): return self.root.matrix_world @ V(v)

    def set(self, t=0.0, rate=1.0, flood=0.0, fill=0.3, glow=0.0):
        b = L.bsdf(self.kmat); b.inputs['Emission Color'].default_value = (0.25, 0.6, 1.0, 1)
        b.inputs['Emission Strength'].default_value = glow * (0.6 + 0.4 * math.sin(t * 9))
        sc = self.root.matrix_world.to_scale().x
        n = len(self.beads) // 2
        for j, line in enumerate(self.lines):
            for i in range(n):
                o = self.beads[j * n + i]; u = ((t * 0.32 * max(rate, 0.05)) + i / n) % 1.0
                on = rate > 0.01 and i < int(round(n * min(1.0, rate)))
                o.hide_render = not on
                if on:
                    o.location = self.world(_along(line, u)); r = 3.2 * sc; o.scale = (r, r, r * 1.5)
        for o, (x, y, ph, s) in zip(self.rain, self.rp):
            on = flood > 0.01 and ph < flood
            o.hide_render = not on
            if on:
                u = (t * 0.55 * s + ph) % 1.0; o.location = self.world(V((x, y, 1180 - 330 * u))); r = 5.0 * sc * s; o.scale = (r, r, r * 1.6)
        f = max(0.05, min(1.0, fill))
        for v, v0 in zip(self.bwater.data.vertices, self._b0()):
            v.co = self.bc + (v0 - self.bc) * (0.55 + 0.4 * f)
        L.bsdf(self.wmat).inputs['Emission Strength'].default_value = 1.2 + 1.4 * f

    def _b0(self):
        if not hasattr(self, '_b0v'): self._b0v = [v.co.copy() for v in self.objs['bladder'].data.vertices]
        return self._b0v


# =====================================================================================================================
class Head:
    C = V((0.0, -80.0, 1560.0))      # BP3D mm, middle of the brain
    def __init__(self, c, origin, rz=0.0):
        import kwear
        self.c = c; self.root = bpy.data.objects.new('head_root', None); c.objects.link(self.root)
        self.root.matrix_world = Matrix.Translation(V(origin)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Scale(0.001, 4) @ Matrix.Translation(-self.C)
        sk = _ghost('kww_skull', (0.80, 0.86, 0.95), 0.05, 0.42)
        tm = _ghost('kww_teeth', (0.90, 0.92, 0.95), 0.12, 0.45)
        for f in kwear.SKULL + kwear.JAW:
            pth = os.path.join(BP, 'skull', f + '.obj.gz') if f in kwear.SKULL else os.path.join(BP, 'obj', f + '.obj')
            if not os.path.exists(pth): print('kwwater skull: missing', pth); continue
            vs, fs = _obj(pth); o = _mesh('head_' + f, vs, fs, c, sk if not f.startswith('FJ12') else tm); o.parent = self.root
            o.visible_shadow = False
            sm = o.modifiers.new('s', 'SMOOTH'); sm.factor = 0.5; sm.iterations = 2
        # the brain: every BP3D brain part, joined into one mesh
        ids = [ln.strip() for ln in open(os.path.join(BRAIN_DIR, 'brain_ids.txt')) if ln.strip()]
        VS, FS = [], []
        for f in ids:
            vs, fs = _obj(os.path.join(BRAIN_DIR, f + '.obj.gz')); o0 = len(VS); VS += vs; FS += [[i + o0 for i in p] for p in fs]
        self.bmat = self._brain_mat()
        self.brain = _mesh('head_brain', VS, FS, c, self.bmat); self.brain.parent = self.root
        sm = self.brain.modifiers.new('s', 'SMOOTH'); sm.factor = 0.4; sm.iterations = 1
        cb = sum((V(v) for v in VS), V()) / len(VS); self.bcen = cb
        self.brain.location = cb; me = self.brain.data
        for v in me.vertices: v.co = v.co - cb
        lc = self.world(self.C)
        _light('head_key', lc + V((0.45, -0.4, 0.35)), 14, 0.4, c, lc); _light('head_fill', lc + V((-0.5, -0.35, 0.0)), 5, 0.5, c, lc)
        _light('head_rim', lc + V((0.0, 0.5, 0.4)), 16, 0.4, c, lc)

    def _brain_mat(self):
        m = _organ('kww_brain', (0.78, 0.40, 0.44), 0.38, 0.25, 0.35, (160.0, 0.35, 5.0, 0.0008))
        nt = m.node_tree; b = L.bsdf(m)
        # emission = press (red, strongest at the outer surface) + zap (flickering yellow-white noise, seizure) + ache (front pulse)
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'
        nz.inputs['Scale'].default_value = 0.06; nz.inputs['Detail'].default_value = 3.0; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        self.zap_w = nz.inputs['W']
        cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.55; cr.color_ramp.elements[0].color = (0, 0, 0, 1)
        cr.color_ramp.elements[1].position = 0.62; cr.color_ramp.elements[1].color = (1.0, 0.85, 0.35, 1); nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
        mz = nt.nodes.new('ShaderNodeMixRGB'); mz.blend_type = 'MULTIPLY'; mz.inputs[0].default_value = 1.0; nt.links.new(cr.outputs[0], mz.inputs[1])
        self.zap = mz.inputs[2]; self.zap.default_value = (0, 0, 0, 1)
        # front (ache): object y < -40 mm (the brain is centred) -> mask
        sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -30.0; mr.inputs['From Max'].default_value = -75.0
        nt.links.new(sx.outputs['Y'], mr.inputs['Value'])
        ma = nt.nodes.new('ShaderNodeMixRGB'); ma.blend_type = 'MULTIPLY'; ma.inputs[0].default_value = 1.0; nt.links.new(mr.outputs[0], ma.inputs[1])
        self.ache = ma.inputs[2]; self.ache.default_value = (0, 0, 0, 1)
        lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.45
        mp = nt.nodes.new('ShaderNodeMixRGB'); mp.blend_type = 'MULTIPLY'; mp.inputs[0].default_value = 1.0; nt.links.new(lw.outputs['Fresnel'], mp.inputs[1])
        self.press = mp.inputs[2]; self.press.default_value = (0, 0, 0, 1)
        a1 = nt.nodes.new('ShaderNodeMixRGB'); a1.blend_type = 'ADD'; a1.inputs[0].default_value = 1.0
        a2 = nt.nodes.new('ShaderNodeMixRGB'); a2.blend_type = 'ADD'; a2.inputs[0].default_value = 1.0
        nt.links.new(mz.outputs[0], a1.inputs[1]); nt.links.new(ma.outputs[0], a1.inputs[2]); nt.links.new(a1.outputs[0], a2.inputs[1]); nt.links.new(mp.outputs[0], a2.inputs[2])
        nt.links.new(a2.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
        return m

    def world(self, v): return self.root.matrix_world @ V(v)

    def set(self, t=0.0, swell=0.0, press=0.0, ache=0.0, zap=0.0):
        s = 1.0 + 0.045 * swell; self.brain.scale = (s, s, s)
        pr = press * (0.75 + 0.25 * math.sin(t * 7)); self.press.default_value = (3.0 * pr, 0.12 * pr, 0.08 * pr, 1)
        ac = ache * (0.5 + 0.5 * max(0.0, math.sin(t * 8))); self.ache.default_value = (2.5 * ac, 0.25 * ac, 0.1 * ac, 1)
        self.zap_w.default_value = t * 6.0
        z = zap * (0.6 + 0.4 * (math.sin(t * 31) > 0)); self.zap.default_value = (3.0 * z, 2.3 * z, 0.4 * z, 1)


# =====================================================================================================================
def _rbc_mesh(name, r=0.024):
    """biconcave red-blood-cell disc (lathe of the Evans-Fung profile)"""
    vs, fs = [], []; NA, NR = 40, 14
    prof = []
    for i in range(NR + 1):
        x = i / NR; rr = r * x
        h = r * 0.5 * math.sqrt(max(0.0, 1 - x * x)) * (0.21 + 2.0 * x * x - 1.12 * x ** 4)
        prof.append((rr, max(h, 0.0004 if i < NR else 0.0)))
    top = [(rr, h) for rr, h in prof]; bot = [(rr, -h) for rr, h in reversed(prof[:-1])]
    ring = top + bot
    for j, (rr, z) in enumerate(ring):
        for i in range(NA):
            a = math.tau * i / NA; vs.append((rr * math.cos(a), rr * math.sin(a), z))
    nr = len(ring)
    for j in range(nr - 1):
        for i in range(NA): fs.append((j * NA + i, j * NA + (i + 1) % NA, (j + 1) * NA + (i + 1) % NA, (j + 1) * NA + i))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me


class Blood:
    R = 0.16; LEN = 2.4
    def __init__(self, c, origin):
        self.c = c; self.O = V(origin); rnd = random.Random(9)
        wall = L.mat('kwb_wall', (0.55, 0.06, 0.07), 0.28, sss=0.3, coat=0.6); L.bumpy(wall, 18.0, 0.35, 4.0, 0.004, stretch=(0.3, 1, 1))
        L.bsdf(wall).inputs['Subsurface Radius'].default_value = (1.0, 0.2, 0.15); L.bsdf(wall).inputs['Subsurface Scale'].default_value = 0.02
        vs, fs = [], []; NA, NL = 64, 120
        for j in range(NL + 1):
            x = -self.LEN / 2 + self.LEN * j / NL
            for i in range(NA):
                a = math.tau * i / NA; r = self.R * (1 + 0.04 * math.sin(a * 3 + x * 5) + 0.03 * math.sin(a * 7 - x * 11))
                vs.append((x, r * math.sin(a), r * math.cos(a)))
        for j in range(NL):
            for i in range(NA): fs.append((j * NA + i, (j + 1) * NA + i, (j + 1) * NA + (i + 1) % NA, j * NA + (i + 1) % NA))
        t = _mesh('kwb_tube', vs, fs, c, wall); t.location = self.O
        rm = L.mat('kwb_rbc', (0.62, 0.03, 0.03), 0.3, sss=0.4, coat=0.7); L.bsdf(rm).inputs['Subsurface Radius'].default_value = (1.0, 0.15, 0.1)
        L.bsdf(rm).inputs['Subsurface Scale'].default_value = 0.01
        me = _rbc_mesh('kwb_rbc')
        self.rbc = []
        for i in range(26):
            o = bpy.data.objects.new(f'kwb_rbc{i}', me); c.objects.link(o)
            self.rbc.append((o, rnd.uniform(0, 1), rnd.uniform(0, math.tau), rnd.uniform(0.15, 0.85), (rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(0, 6))))
        me.materials.append(rm)
        sm = L.mat('kwb_salt', (1.0, 0.82, 0.15), 0.25, emit=(1.0, 0.75, 0.1), es=3.0, coat=0.5)
        self.salt = []
        for i in range(70):
            o = L.ico(f'kwb_salt{i}', 1.0, (0, 0, 0), sm, c, 1); o.scale = (0.0065,) * 3; o.visible_shadow = False
            self.salt.append((o, rnd.uniform(0, 1), rnd.uniform(0, math.tau), math.sqrt(rnd.uniform(0.0, 0.8)), rnd.uniform(0, 6)))
        wm = _water_mat('kwb_water', 1.4)
        self.water = []
        for i in range(260):
            o = L.sphere(f'kwb_w{i}', 1.0, (0, 0, 0), wm, c, 14, 7); o.visible_shadow = False
            self.water.append((o, rnd.uniform(0, 1), rnd.uniform(0, math.tau), math.sqrt(rnd.uniform(0.0, 0.85)), rnd.random(), rnd.uniform(0.7, 1.2)))
        lc = self.O
        _light('kwb_key', lc + V((-0.9, -0.02, 0.06)), 14, 0.12, c, lc + V((0.5, 0, 0)), (1.0, 0.92, 0.88))
        _light('kwb_far', lc + V((0.9, 0.0, 0.0)), 8, 0.2, c, lc - V((0.5, 0, 0)), (1.0, 0.6, 0.5))

    def world(self, v): return self.O + V(v)

    def _pos(self, u, a, rf, span=1.8):
        x = -span / 2 + span * (u % 1.0); r = self.R * 0.88 * rf
        return self.O + V((x, r * math.sin(a), r * math.cos(a)))

    def set(self, t=0.0, water=0.0, flow=0.12):
        for o, u0, a, rf, sp in self.rbc:
            o.location = self._pos(u0 + t * flow / 1.8, a + 0.2 * math.sin(t + sp[0]), rf)
            o.rotation_euler = (sp[0] + t * 0.7, sp[1] + t * 0.5, sp[2])
        # salt: spread along x by (1 + 1.6 water) -> fewer grains in the same stretch (diluted)
        k = 1.0 + 1.6 * water
        for o, u0, a, rf, ph in self.salt:
            u = (u0 * k + t * flow / 1.8) ; x = -0.9 + 1.8 * (u % k)
            o.hide_render = x > 0.9
            if not o.hide_render:
                r = self.R * 0.85 * rf; o.location = self.O + V((x, r * math.sin(a + 0.3 * math.sin(t * 2 + ph)), r * math.cos(a)))
                o.rotation_euler = (ph + t, ph * 2 + t * 1.3, 0)
        nw = int(25 + 235 * water)
        for i, (o, u0, a, rf, ph, s) in enumerate(self.water):
            on = i < nw; o.hide_render = not on
            if on:
                o.location = self._pos(u0 + t * flow * 1.1 / 1.8, a + 0.4 * math.sin(t * 1.5 + ph * 6), rf)
                r = 0.0055 * s; o.scale = (r, r, r)


# =====================================================================================================================
class Cells:
    def __init__(self, c, origin):
        self.c = c; self.O = V(origin); rnd = random.Random(3)
        self.cells = []
        pos = [(0, 0, 0), (0.11, 0.0, 0.035), (-0.105, 0.01, 0.045), (0.06, 0.02, -0.095), (-0.06, 0.025, -0.1), (0.05, 0.03, 0.115),
               (-0.065, 0.02, 0.125), (0.17, 0.05, -0.07), (-0.17, 0.05, -0.04)]
        for i, p in enumerate(pos):
            mm = L.mat(f'kwc_mem{i}', (0.90, 0.45, 0.42), 0.25, sss=0.25, coat=0.8, alpha=1.0)
            b = L.bsdf(mm); b.inputs['Subsurface Radius'].default_value = (1.0, 0.5, 0.4); b.inputs['Subsurface Scale'].default_value = 0.03
            b.inputs['Transmission Weight'].default_value = 0.55
            L.bumpy(mm, 30.0, 0.2, 3.0, 0.002)
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.052)
            for v in bm.verts:
                n = v.co.normalized(); d = 1 + 0.07 * math.sin(n.x * 4 + i) * math.cos(n.y * 3 + 2 * i) + 0.04 * math.sin(n.z * 6 + i * 3)
                v.co = n * 0.052 * d
            me = bpy.data.meshes.new(f'kwc_cell{i}'); bm.to_mesh(me); bm.free()
            for pp in me.polygons: pp.use_smooth = True
            o = bpy.data.objects.new(f'kwc_cell{i}', me); c.objects.link(o); me.materials.append(mm); o.location = self.O + V(p)
            o.scale = (1.0, 0.85, 0.92)
            nm = L.mat(f'kwc_nuc{i}', (0.36, 0.12, 0.42), 0.35, sss=0.3, coat=0.5); L.bumpy(nm, 60.0, 0.3, 3.0, 0.002)
            nu = L.sphere(f'kwc_nuc{i}', 0.019, (0, 0, 0), nm, c, 32, 16); nu.parent = o; nu.location = (0.008, -0.004, 0.004)
            orgs = []
            for k in range(6):
                om = L.mat(f'kwc_org{i}_{k}', (0.9, 0.45, 0.2) if k % 2 else (0.85, 0.75, 0.3), 0.3, sss=0.2)
                a = rnd.uniform(0, math.tau); e = rnd.uniform(-0.8, 0.8); rr = 0.032
                og = L.sphere(f'kwc_org{i}_{k}', 1.0, (0, 0, 0), om, c, 16, 8); og.parent = o
                og.location = (rr * math.cos(a) * math.cos(e), rr * math.sin(e), rr * math.sin(a) * math.cos(e)); og.scale = (0.006, 0.0035, 0.003)
                og.rotation_euler = (a, e, 0); orgs.append(og)
            self.cells.append((o, V(p), mm))
        wm = _water_mat('kwc_water', 1.8)
        self.beads = []
        for i in range(120):
            o = L.sphere(f'kwc_w{i}', 1.0, (0, 0, 0), wm, c, 14, 7); o.visible_shadow = False
            ci = i % len(pos); a = rnd.uniform(0, math.tau); e = rnd.uniform(-1.2, 1.2)
            d = V((math.cos(a) * math.cos(e), math.sin(e) * 0.6 - 0.4, math.sin(a) * math.cos(e))).normalized()
            self.beads.append((o, ci, d, rnd.random(), rnd.uniform(0.8, 1.2)))
        bg = L.mat('kwc_bg', (0.10, 0.18, 0.30), 0.6, emit=(0.05, 0.12, 0.25), es=0.6)
        L.box('kwc_back', (1.2, 0.02, 1.0), tuple(self.O + V((0, 0.24, 0))), bg, c, bev=0)
        lc = self.O
        _light('kwc_key', lc + V((-0.3, -0.45, 0.35)), 7, 0.3, c, lc); _light('kwc_fill', lc + V((0.4, -0.4, -0.1)), 3, 0.4, c, lc)
        _light('kwc_back', lc + V((0.0, 0.3, 0.3)), 6, 0.4, c, lc, (0.7, 0.85, 1.0))

    def world(self, v): return self.O + V(v)

    def set(self, t=0.0, swell=0.0, inflow=0.0):
        s = 1.0 + 0.42 * swell
        for o, p, mm in self.cells:
            o.location = self.O + V(p) * (1.0 + 0.18 * swell); o.scale = (s, 0.85 * s, 0.92 * s)
            b = L.bsdf(mm); b.inputs['Base Color'].default_value = (0.90 - 0.05 * swell, 0.45 + 0.10 * swell, 0.42 + 0.25 * swell, 1)
            b.inputs['Transmission Weight'].default_value = 0.55 + 0.25 * swell
        n = int(len(self.beads) * min(1.0, inflow))
        for i, (o, ci, d, ph, sp) in enumerate(self.beads):
            on = i < n; o.hide_render = not on
            if not on: continue
            co, p, mm = self.cells[ci]; R = 0.052 * s
            u = (t * 0.6 * sp + ph) % 1.0
            dist = R * (2.3 - 1.4 * u)
            o.location = co.location + d * dist; r = 0.0042 * (1.0 - 0.6 * max(0.0, u - 0.8) / 0.2); o.scale = (r, r, r)


# =====================================================================================================================
def bottle(c, name='kww_pet', h=0.25, r=0.04, fill=1.0, cap=(0.15, 0.45, 0.95)):
    """1 L PET water bottle (lathe): ribbed body, label band, shoulder, neck, ribbed cap; water inside up to `fill`"""
    prof = [(0.0, 0.0), (r * 0.80, 0.0), (r * 0.97, 0.006), (r, 0.02)]
    z = 0.02
    while z < h * 0.66:
        prof.append((r * (0.955 if int((z - 0.02) / 0.012) % 2 else 1.0), z)); z += 0.006
    prof += [(r, h * 0.68), (r * 0.82, h * 0.78), (r * 0.5, h * 0.86), (r * 0.36, h * 0.9), (r * 0.36, h * 0.935)]
    NA = 48
    def lathe(nm, pr, mt):
        vs, fs = [], []
        for rr, zz in pr:
            for i in range(NA): a = math.tau * i / NA; vs.append((rr * math.cos(a), rr * math.sin(a), zz))
        for j in range(len(pr) - 1):
            for i in range(NA): fs.append((j * NA + i, j * NA + (i + 1) % NA, (j + 1) * NA + (i + 1) % NA, (j + 1) * NA + i))
        return _mesh(nm, vs, fs, c, mt)
    pet = L.mat(name + '_pet', (0.92, 0.97, 1.0), 0.03, trans=1.0, coat=0.3); L.bsdf(pet).inputs['IOR'].default_value = 1.5
    root = bpy.data.objects.new(name, None); c.objects.link(root)
    body = lathe(name + '_body', prof, pet); body.parent = root
    so = body.modifiers.new('t', 'SOLIDIFY'); so.thickness = 0.0006
    lab = L.mat(name + '_label', (0.12, 0.45, 0.85), 0.35, coat=0.3)
    lb = lathe(name + '_lab', [(r * 1.004, h * 0.30), (r * 1.004, h * 0.48)], lab); lb.parent = root
    cm = L.mat(name + '_cap', cap, 0.35, coat=0.2)
    cp = lathe(name + '_cap', [(0.0, h * 0.935), (r * 0.40, h * 0.935)] + [(r * (0.40 if k % 2 else 0.385), h * 0.935 + 0.0025 * k) for k in range(8)] + [(0.0, h * 0.935 + 0.02)], cm); cp.parent = root
    if fill > 0.01:
        wm = L.mat(name + '_water', (0.60, 0.85, 1.0), 0.0, trans=1.0, emit=(0.25, 0.55, 0.9), es=0.3); L.bsdf(wm).inputs['IOR'].default_value = 1.33
        top = h * 0.66 * fill
        wp = [(0.0, 0.002), (r * 0.94, 0.004)] + [(r * 0.94, top), (0.0, top)]
        w = lathe(name + '_w', wp, wm); w.parent = root
    return root
