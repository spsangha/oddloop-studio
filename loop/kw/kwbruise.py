"""kwbruise - a bruise above the knee + scurvy skin signs (red dots round the hair follicles, corkscrew hairs) ON the HumGen body.
NEW4 'massage gun scurvy'.  Reuses the kwwound skin anchor (ray cast on the evaluated body -> UV + a fitted UV->metres frame).
  bruise   0..1  purple core with a yellow-green rim, about 5 cm above the kneecap (shader layer in the body's own skin material)
  dots     0..1  red perifollicular dots on the front of the shin (tiny skin-glued discs, grow one after another)
  hairs    0..1  corkscrew hairs coming out of the dots (curves, grown along their length)
Jeans are hidden only while the layer is shown (show=True), so wide shots keep the normal outfit.
Camera: KW.cam.part(p, 'knee_r') (bruise) or KW.cam.part(p, 'shin_r') (dots / hairs).
"""
import bpy, math
from mathutils import Vector as V, Matrix
import kwlib as L
import kwwound as W

BRUISE_UP = 0.07         # bruise centre: 7 cm above the knee joint along the leg
DOTS_DN = 0.09           # dot patch centre: 9 cm below the knee joint


class Bruise(W.Wound):
    def __init__(self, rt, ra, side='R', seed=11):
        import random
        self.rt, self.ra, self.p = rt, ra, ra.p; self._pts = {}; self.rnd = random.Random(seed); self.side = side
        hg = getattr(self.p, 'hg', None)
        self.body = bpy.data.objects.get('HG_Body') if hg is None else (getattr(hg, 'body', None) or bpy.data.objects.get('HG_Body'))
        b = self.body; self.jeans = []
        for o in bpy.data.objects:
            if o.type == 'MESH' and o in self.p.parts and any(k in o.name for k in ('Jeans', 'Trousers', 'Pants', 'Shorts')):
                self.jeans.append(o)
                if o in self.p.parts: self.p.parts.remove(o)     # visibility is ours now (per shot, below)
        for md in b.modifiers:
            if md.type == 'MASK' and md.name in ('mask_lower_long', 'mask_lower_short'): md.show_render = False; md.show_viewport = False
        rt.reset(self.p); rt.rig_at(self.p, (0, 0, 0), 0); bpy.context.view_layer.update()
        vg = b.vertex_groups.get('kw_hide')
        if vg is not None:            # skin back from the ankle to mid-thigh (under the jeans in the wide shots)
            kz = max(rt.bw(self.p, 'lowerleg01.' + s_).z for s_ in 'LR') + 0.32
            az = min(rt.bw(self.p, 'foot.' + s_).z for s_ in 'LR') + 0.03
            idx = [v.index for v in b.data.vertices if az < (b.matrix_world @ v.co).z < kz]
            vg.remove(idx); bpy.context.view_layer.update()
            print(f'bruise: unmasked {len(idx)} leg verts ({az:.2f} < z < {kz:.2f})')
        self.bone = 'lowerleg01.' + side
        if getattr(b.data, 'has_custom_normals', False):
            with bpy.context.temp_override(object=b, active_object=b): bpy.ops.mesh.customdata_custom_splitnormals_clear()
        self._smooth()
        self._surface()
        kn = rt.bw(self.p, 'lowerleg01.' + side); an = rt.bw(self.p, 'foot.' + side)
        up = (kn - an).normalized(); self.UpL = up
        fwd = V((0, -1, 0)); fwd = (fwd - up * fwd.dot(up)).normalized()
        hb = self.hit(kn + up * BRUISE_UP, fwd); hd = self.hit(kn - up * DOTS_DN, fwd)
        if hb is None or hd is None: raise RuntimeError(f'bruise: no skin hit (bruise {hb is not None}, dots {hd is not None}) knee={tuple(kn)}')
        self.C, self.Nn, self.uv0 = hb
        self.Cd, self.Nd, _ = hd
        self.Up = (up - self.Nn * up.dot(self.Nn)).normalized(); self.T = self.Up.cross(self.Nn).normalized()
        self.Jinv, nb = self._fit(self.C, self.Nn, self.uv0, (-0.20, -0.15, -0.10, -0.05, 0.0, 0.03), (-0.02, 0.0, 0.02))
        hd2 = self.hit(self.Cd, self.Nd); self.uvd = hd2[2] if hd2 else hd[2]
        self.Jinvd, nd = self._fit(self.Cd, self.Nd, self.uvd, (-0.03, -0.015, 0.0, 0.015, 0.03), (-0.02, 0.0, 0.02))
        print(f'bruise anchor C={tuple(round(x, 3) for x in self.C)} dots={tuple(round(x, 3) for x in self.Cd)} uv0={tuple(round(x, 4) for x in self.uv0)} fit {nb}/{nd}')
        self.c = L.coll('kw_bruise')
        self.dot_pts = self._dot_pts(16)
        self._lights()
        self._shader()
        self.dots, self.hairs = self._build_dots()
        self.set()

    def _fit(self, P, Nn, uv0, aa, cs):
        """least-squares UV -> metres frame round P (a along the leg, c across), so the shader can draw in centimetres"""
        up = (self.UpL - Nn * self.UpL.dot(Nn)).normalized(); T = up.cross(Nn).normalized(); rows = []
        for a in aa:
            for cc in cs:
                hh = self.hit(P + up * a + T * cc, Nn)
                if hh: rows.append((a, cc, hh[2] - uv0))
        sa = sum(r[0] * r[0] for r in rows); sc = sum(r[1] * r[1] for r in rows); sac = sum(r[0] * r[1] for r in rows)
        M = Matrix(((sa, sac), (sac, sc))).inverted()
        bu = V((sum(r[0] * r[2].x for r in rows), sum(r[1] * r[2].x for r in rows))); bv = V((sum(r[0] * r[2].y for r in rows), sum(r[1] * r[2].y for r in rows)))
        ju = M @ bu; jv = M @ bv; J = Matrix(((ju.x, ju.y), (jv.x, jv.y))); return J.inverted(), len(rows)

    def _dot_pts(self, n):
        pts = []
        while len(pts) < n:                                         # dots 6-9 mm apart in a 5 x 4 cm patch
            a, c = self.rnd.uniform(-0.025, 0.025), self.rnd.uniform(-0.018, 0.018)
            if all((a - p[0]) ** 2 + (c - p[1]) ** 2 > 0.0065 ** 2 for p in pts): pts.append((a, c))
        pts.sort(key=lambda p: p[0] ** 2 + p[1] ** 2)               # grow outward from the centre
        return [(a, c, self.rnd.uniform(0.0011, 0.0016)) for a, c in pts]     # dots 2-3 mm across

    def _lights(self):
        """a soft key from the front-outer-above and a weak fill for each spot (the sets light the face, not the legs)"""
        self.lights = []
        blk = bpy.data.collections.new('kw_br_blockers'); blk.objects.link(self.body)     # shadow linking: only the body shadows these lights (no label shadows)
        for tag, P, Nn, bn in (('th', self.C, self.Nn, 'upperleg01.'), ('sh', self.Cd, self.Nd, 'lowerleg01.')):
            up = (self.UpL - Nn * self.UpL.dot(Nn)).normalized(); T = up.cross(Nn).normalized(); sx = -1 if self.side == 'R' else 1
            k_ = 1.0 if tag == 'th' else 0.55       # the shin macro washed out at the thigh level
            for nm, off, e, sz in ((f'kw_br_key_{tag}', Nn * 0.5 + up * 0.35 + T * (0.3 * sx), 26.0 * k_, 0.45), (f'kw_br_fill_{tag}', Nn * 0.6 - T * (0.45 * sx) - up * 0.1, 8.0 * k_, 0.8)):
                ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = e; ld.size = sz; ld.color = (1.0, 0.97, 0.93)
                lo = bpy.data.objects.new(nm, ld); self.c.objects.link(lo); lo.location = P + off
                lo.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
                L.bone_parent(lo, self.p.rig, bn + self.side); self.lights.append(lo)
                try: lo.light_linking.blocker_collection = blk
                except Exception as e: print('bruise: no shadow linking', e)

    # ------------------------------------------------------------------ shader: bruise in the body's own skin
    def _shader(self):
        m = self.body.active_material if self.body.active_material.name.startswith('.Human') else next(s.material for s in self.body.material_slots if s.material and s.material.name.startswith('.Human'))
        nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
        bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        def mth(op, a, b=None):
            n = N.new('ShaderNodeMath'); n.operation = op
            for i, x in enumerate((a, b)):
                if x is None: continue
                if isinstance(x, (int, float)): n.inputs[i].default_value = x
                else: Lk(x, n.inputs[i])
            return n.outputs[0]
        def sm(e0, e1, x):
            n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; n.inputs[1].default_value = e0; n.inputs[2].default_value = e1; Lk(x, n.inputs[0]); return n.outputs[0]
        def mixc(a, col, f):
            n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MIX'; n.clamp_factor = True
            Lk(f, n.inputs[0]); Lk(a, n.inputs[6]); n.inputs[7].default_value = (*col, 1.0); return n.outputs[2]
        def mulc(a, col):
            n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MULTIPLY'; n.inputs[0].default_value = 1.0
            Lk(a, n.inputs[6]); n.inputs[7].default_value = (*col, 1.0); return n.outputs[2]
        vb = N.new('ShaderNodeValue'); vb.name = vb.label = 'kw_br_bruise'; vb.outputs[0].default_value = 0.0; self.vb = vb
        tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['UV'], sp.inputs[0])
        du = mth('SUBTRACT', sp.outputs[0], self.uv0.x); dv = mth('SUBTRACT', sp.outputs[1], self.uv0.y)
        Ji = self.Jinv
        a = mth('ADD', mth('MULTIPLY', du, Ji[0][0]), mth('MULTIPLY', dv, Ji[0][1]))
        c = mth('ADD', mth('MULTIPLY', du, Ji[1][0]), mth('MULTIPLY', dv, Ji[1][1]))
        cv = N.new('ShaderNodeCombineXYZ'); Lk(a, cv.inputs[0]); Lk(c, cv.inputs[1])
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 45.0; nz.inputs['Detail'].default_value = 4.0; Lk(cv.outputs[0], nz.inputs['Vector'])
        wob = mth('MULTIPLY', mth('SUBTRACT', nz.outputs['Fac'], 0.5), 0.022)                # +-1.1 cm ragged edge
        r = mth('ADD', mth('SQRT', mth('ADD', mth('MULTIPLY', mth('POWER', a, 2.0), 0.7), mth('MULTIPLY', mth('POWER', c, 2.0), 1.25))), wob)
        core = mth('MULTIPLY', mth('SUBTRACT', 1.0, sm(0.006, 0.024, r)), vb.outputs[0])
        rim = mth('MULTIPLY', mth('SUBTRACT', 1.0, sm(0.020, 0.036, r)), vb.outputs[0])
        mo = N.new('ShaderNodeTexNoise'); mo.inputs['Scale'].default_value = 160.0; mo.inputs['Detail'].default_value = 3.0; Lk(cv.outputs[0], mo.inputs['Vector'])
        base_link = bsdf.inputs['Base Color'].links[0]; base = base_link.from_socket
        def mixs(a, b_, f):
            n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MIX'; n.clamp_factor = True
            Lk(f, n.inputs[0]); Lk(a, n.inputs[6]); Lk(b_, n.inputs[7]); return n.outputs[2]
        col = mixs(base, mulc(base, (0.92, 0.88, 0.62)), mth('MULTIPLY', rim, 0.6))           # faint yellow-green edge (older blood)
        col = mixs(col, mulc(base, (0.50, 0.26, 0.42)), mth('MULTIPLY', core, 0.9))            # red-purple core, darker than the skin
        col = mixs(col, mulc(base, (0.34, 0.18, 0.36)), mth('MULTIPLY', mth('MULTIPLY', core, sm(0.45, 0.7, mo.outputs['Fac'])), 0.8))   # blue-purple blotches
        # red perifollicular dots: drawn IN the skin (6 Dec: skin-glued discs came out pastel pink under the skin's sheen/subsurface)
        vd = N.new('ShaderNodeValue'); vd.name = vd.label = 'kw_br_dots'; vd.outputs[0].default_value = 0.0; self.vd = vd
        du2 = mth('SUBTRACT', sp.outputs[0], self.uvd.x); dv2 = mth('SUBTRACT', sp.outputs[1], self.uvd.y); Jd = self.Jinvd
        a2 = mth('ADD', mth('MULTIPLY', du2, Jd[0][0]), mth('MULTIPLY', dv2, Jd[0][1]))
        c2 = mth('ADD', mth('MULTIPLY', du2, Jd[1][0]), mth('MULTIPLY', dv2, Jd[1][1]))
        fd = None; n_ = len(self.dot_pts)
        for i, (ai, ci, rr) in enumerate(self.dot_pts):
            ri = mth('SQRT', mth('ADD', mth('POWER', mth('SUBTRACT', a2, ai), 2.0), mth('POWER', mth('SUBTRACT', c2, ci), 2.0)))
            gate = mth('GREATER_THAN', vd.outputs[0], (0.5 + 0.6 * i / n_) / 1.6)     # same pop order as the old discs
            fi = mth('MULTIPLY', mth('SUBTRACT', 1.0, sm(rr * 0.55, rr * 1.05, ri)), gate)
            fd = fi if fd is None else mth('MAXIMUM', fd, fi)
        col = mixs(col, mulc(base, (0.62, 0.16, 0.16)), mth('MULTIPLY', fd, 0.95))           # red ring of the follicle
        Lk(col, bsdf.inputs['Base Color'])
        rgh = bsdf.inputs['Roughness']                                                    # matte dots (no sheen on them)
        if rgh.links:
            rs = rgh.links[0].from_socket; Lk(mth('MAXIMUM', rs, mth('MULTIPLY', fd, 0.85)), rgh)
        else: Lk(mth('MAXIMUM', rgh.default_value, mth('MULTIPLY', fd, 0.85)), rgh)

    # ------------------------------------------------------------------ dots + corkscrew hairs on the shin
    def _sp(self, a, c, lift=0.0):
        up = (self.UpL - self.Nd * self.UpL.dot(self.Nd)).normalized(); tt = up.cross(self.Nd).normalized()
        h = self.hit(self.Cd + up * a + tt * c, self.Nd)
        if h is None: return self.Cd + up * a + tt * c + self.Nd * lift, self.Nd, up, tt
        return h[0] + h[1] * lift, h[1], up, tt

    def _build_dots(self):
        """corkscrew hairs out of every other dot (the dots themselves are in the skin shader)"""
        mh = bpy.data.materials.new('kw_br_hair'); mh.use_nodes = True; b = mh.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (0.02, 0.014, 0.01, 1); b.inputs['Roughness'].default_value = 0.85; b.inputs['Specular IOR Level'].default_value = 0.1
        self._grow_mat(mh)
        hairs = []
        for i, (a, c, rr) in enumerate(self.dot_pts):
            if i % 2: continue                                       # every other follicle: a coiled hair, 6-8 mm long, 4 turns
            p, nrm, up, tt = self._sp(a, c, 0.0)
            ln = self.rnd.uniform(0.006, 0.008); turns = 4.0; R = 0.0007; ph = self.rnd.uniform(0, 6.28)
            lean = (up * 0.55 + nrm).normalized(); s1 = lean.cross(nrm).normalized() if lean.cross(nrm).length > 1e-4 else tt; s2 = lean.cross(s1)
            q = []
            for k in range(29):
                u = k / 28.0; ang = ph + turns * 6.2832 * u; rk = R * min(1.0, u * 4)
                q.append(p + lean * (ln * u) + (s1 * math.cos(ang) + s2 * math.sin(ang)) * rk - nrm * 0.0003)
            cu = self._curve(f'kw_br_hair_{i}', q, 0.00012, mh)
            hairs.append(self._skin([cu], f'kw_br_hair_{i}'))
        return [], hairs

    def set(self, bruise=0.0, dots=0.0, hairs=0.0, show=True):
        self.vb.outputs[0].default_value = bruise if show else 0.0
        self.vd.outputs[0].default_value = dots if show else 0.0
        sm_ = self.body.modifiers.get('kw_smooth')          # 7 Dec: the x2 Catmull-Clark (357k verts) is only needed under the hair curves;
        if sm_ is not None:                                  # on in every shot it made the CI shards 2-3x slower (5 h timeout)
            on_ = bool(show and hairs > 0.01)
            if sm_.show_render != on_: sm_.show_render = on_; sm_.show_viewport = on_
        for o in self.jeans: o.hide_render = show; o.hide_viewport = show
        for o in self.lights: o.hide_render = not show
        for grp, val in ((self.dots, dots), (self.hairs, hairs)):
            n_ = max(1, len(grp))
            for i, o in enumerate(grp):
                k = min(1.0, max(0.0, val * 1.6 - i / n_ * 0.6))
                o.hide_render = not (show and k > 0.01)
                if grp is self.dots: o.hide_render = not (show and k > 0.5); o['kw_grow'] = 1.0      # world-space skinned mesh: pop, no scale
                else: o['kw_grow'] = 1.001 if k >= 1 else k
                o.update_tag()
        self.body.update_tag()
