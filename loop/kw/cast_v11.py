"""Kinda Wild Films - cast v1.1 close-view layer (kindawild/cast/v11_brief.md part B).  Only active with KW_CAST=v1.1:
the default cast (v1.0) is untouched.  Applied once per HG person at graft time (heads_hg.graft), after skin tone/outfit.

B1 eyes   off-white sclera with a little of the HG vein map, shaded corners (AO), darker limbal ring, one catch-light
          (a small disc light on the camera, light-linked to the eyes only -> same clock position in both eyes).
B2 mouth  tongue low and darker mouth inside at wide jaw (see JAW in heads_hg / kwkit FACES speak/spoon/bite).
B3 skin   red zones (nose, cheeks, ears, knuckles) + darker lips from a per-vertex mask measured on the HG mesh
          (shape-key displacement maps + landmark falloffs); fine procedural pores on the face; tighter skin SSS.
"""
import os, math
import bpy, numpy as np
from mathutils import Vector as V, Matrix

def on(): return os.environ.get('KW_CAST', 'v1.1') == 'v1.1'

SCLERA = (0.86, 0.83, 0.79)      # sclera tint (HG = pure white)
SCLERA_VEIN = 0.18               # share of the HG eye colour map (veins) kept in the white
CORNER_AO = 0.55                 # sclera brightness in the eye corners (AO = 0)
LIMBAL = 0.45                    # iris brightness at the limbal ring
CATCH = dict(size=0.16, power=6.0, off=(-0.22, 0.20, 0.0))   # disc (m), W, offset in camera space (10-11 o'clock)
RED = dict(nose=0.55, cheek=0.45, ear=0.55, knuckle=0.40)    # mask strengths
RED_TINT = (1.10, 0.80, 0.78)    # base colour multiplier at full red mask
LIP_TINT = (0.80, 0.60, 0.60)    # base colour multiplier at full lip mask
PORE = dict(scale=1600.0, strength=0.35, dist=0.0007)        # Voronoi cells per m (~0.7 mm), bump
MOUTH_IN = (0.16, 0.07, 0.07)    # mouth-inside colour multiplier (deep)
LASH = dict(children=8, radius=1.25, light=0.45, red=0.6)   # + lash/brow hair colour = head hair (HG had ginger 1.9/0.9)   # eyelash children per guide, thickness multiplier
HAND_MATCH = (0.9, 1.2)          # A3: clip of the hand -> face colour-map ratio
SSS_SCALE = 0.005                # m (HG 0.01 reads waxy at close range)


def _nodes(m): return m.node_tree.nodes, m.node_tree.links


def eyes(G):
    eye = next((o for o in G.meshes if o.name.startswith('HG_Eyes')), None)
    if eye is None: return
    for m in eye.data.materials:
        if m is None or not m.name.startswith('.HG_Eyes_Inner'): continue
        N, L = _nodes(m)
        if 'kw11_ring' in N: continue
        sc = N.get('HG_Scelera_Color'); mk = N.get('Image Texture.002'); mix = N.get('Mix'); bsdf = N.get('Principled BSDF')
        if not (sc and mk and mix and bsdf): print('cast v1.1: eye nodes missing', m.name); continue
        # sclera: off-white, a little of the veined colour map
        inv = sc.inputs['Factor'].links[0].from_node
        f = N.new('ShaderNodeMath'); f.operation = 'MULTIPLY'; f.inputs[1].default_value = 1.0 - SCLERA_VEIN
        L.new(inv.outputs[0], f.inputs[0]); L.new(f.outputs[0], sc.inputs['Factor']); sc.inputs['B'].default_value = (*SCLERA, 1.0)
        # limbal ring: darker band on the soft edge of the iris mask
        rr = N.new('ShaderNodeValToRGB'); rr.name = 'kw11_ring'; e = rr.color_ramp; e.interpolation = 'EASE'
        e.elements[0].position = 0.0; e.elements[0].color = (1, 1, 1, 1); e.elements[1].position = 1.0; e.elements[1].color = (1, 1, 1, 1)
        mid = e.elements.new(0.45); mid.color = (LIMBAL, LIMBAL, LIMBAL, 1)
        e.elements.new(0.08).color = (1, 1, 1, 1); e.elements.new(0.85).color = (1, 1, 1, 1)
        L.new(mk.outputs['Color'], rr.inputs['Fac'])
        # corners: ambient occlusion on the eyeball (lids / caruncle shade the white)
        ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = 0.006
        aor = N.new('ShaderNodeMapRange'); aor.inputs['To Min'].default_value = CORNER_AO
        L.new(ao.outputs['AO'], aor.inputs['Value'])
        m1 = N.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs['Factor'].default_value = 1.0
        m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs['Factor'].default_value = 1.0
        src = bsdf.inputs['Base Color'].links[0].from_socket
        L.new(src, m1.inputs['A']); L.new(rr.outputs['Color'], m1.inputs['B'])
        L.new(m1.outputs['Result'], m2.inputs['A']); L.new(aor.outputs['Result'], m2.inputs['B'])
        L.new(m2.outputs['Result'], bsdf.inputs['Base Color'])
    print('cast v1.1: eyes', eye.name)


def catch_light(kr, G):
    """one disc light parked on the camera; it lights (and is seen in) the eyes only"""
    cam = getattr(kr, 'CAM', None); eye = next((o for o in G.meshes if o.name.startswith('HG_Eyes')), None)
    if cam is None or eye is None: return
    coll = bpy.data.collections.get('kw11_eyes') or bpy.data.collections.new('kw11_eyes')
    if eye.name not in coll.objects: coll.objects.link(eye)
    if bpy.data.objects.get('kw11_catch') is not None: return
    ld = bpy.data.lights.new('kw11_catch', 'AREA'); ld.shape = 'DISK'; ld.size = CATCH['size']; ld.energy = CATCH['power']
    ld.use_shadow = False
    lo = bpy.data.objects.new('kw11_catch', ld); bpy.context.scene.collection.objects.link(lo)
    lo.parent = cam; lo.matrix_parent_inverse = Matrix.Identity(4); lo.location = V(CATCH['off'])
    lo.visible_camera = False
    lo.light_linking.receiver_collection = coll
    lo.light_linking.blocker_collection = coll
    print('cast v1.1: catch light on', cam.name)


def _disp(body, key):
    kb = body.data.shape_keys.key_blocks
    if key not in kb: return None
    n = len(body.data.vertices); a = np.empty(n * 3); b = np.empty(n * 3)
    kb[key].data.foreach_get('co', a); kb[0].data.foreach_get('co', b)
    return np.linalg.norm((a - b).reshape(-1, 3), axis=1)


def _norm(d):
    if d is None: return 0.0
    return np.clip(d / max(np.percentile(d[d > 1e-6], 97) if np.any(d > 1e-6) else 1.0, 1e-6), 0, 1)


def rest_co(me):
    """rest-space vertex positions WITH the active shape keys mixed in (HG keeps height/proportions in
    LIVE_KEY_PERMANENT, so the rig bones match the mix, not the bare Basis; 13 Dec: Remy at 1.99 m)"""
    n = len(me.vertices); kb = me.shape_keys.key_blocks
    def g(k): a = np.empty(n * 3); k.data.foreach_get('co', a); return a.reshape(-1, 3)
    co = g(kb[0])
    for k in kb[1:]:
        if k.value > 1e-4 and not k.mute and k.relative_key is not None and k.relative_key != k:
            co = co + k.value * (g(k) - g(k.relative_key))
    return co


def skin_mask(G):
    """per-vertex (red, lip, face) mask on the HG body, in the body's rest (basis) space"""
    body, rig = G.body, G.rig
    n = len(body.data.vertices); co = rest_co(body.data)
    B2M = body.matrix_world.inverted() @ rig.matrix_world
    bone = lambda nm: np.array(B2M @ rig.data.bones[nm].head_local) if nm in rig.data.bones else None
    eL, eR = bone('eyeball.L'), bone('eyeball.R'); E = (eL + eR) / 2; iod = np.linalg.norm(eL - eR)
    g = lambda c, s: np.exp(-np.sum((co - c) ** 2, axis=1) / (2 * s * s))
    # nose tip: most forward vertex on the midline below the eyes
    m = (np.abs(co[:, 0] - E[0]) < 0.008) & (co[:, 2] < E[2] - 0.01) & (co[:, 2] > E[2] - 0.07) & (np.abs(co[:, 1] - E[1]) < 0.15)
    tip = co[m][np.argmin(co[m][:, 1])]
    nose = g(tip, 0.012) + 0.6 * g(tip + np.array([0, 0.012, 0.012]), 0.010)
    cheek = np.zeros(n)
    for s in (-1, 1):
        c = E + np.array([s * 0.62 * iod, 0, -0.035]); mm = (np.abs(co[:, 0] - c[0]) < 0.006) & (np.abs(co[:, 2] - c[2]) < 0.006)
        if mm.any(): c = co[mm][np.argmin(co[mm][:, 1])]
        cheek += g(c, 0.020)
    cheek = np.maximum(cheek, 0.6 * _norm(_disp(body, 'cheekSquint_L')) + 0.6 * _norm(_disp(body, 'cheekSquint_R'))) if 'cheekSquint_L' in body.data.shape_keys.key_blocks else cheek
    ear = np.zeros(n)
    hm = (np.abs(co[:, 2] - E[2]) < 0.035) & (np.abs(co[:, 1] - E[1]) < 0.15)
    for s in (-1, 1):
        sm = hm & (s * (co[:, 0] - E[0]) > 0)
        if sm.any(): c = co[sm][np.argmax(s * (co[sm][:, 0] - E[0]))]; ear += g(c, 0.022)
    kn = np.zeros(n)
    for s in 'LR':
        for f in ('f_index.01', 'f_middle.01', 'f_ring.01', 'f_pinky.01', 'thumb.02'):
            c = bone(f'{f}.{s}')
            if c is not None: kn += g(c, 0.011)
    red = np.clip(RED['nose'] * nose + RED['cheek'] * np.clip(cheek, 0, 1) + RED['ear'] * ear + RED['knuckle'] * kn, 0, 1)
    lipd = sum(_norm(_disp(body, k)) for k in ('mouthRollLower', 'mouthRollUpper', 'mouthPucker')) / 3.0
    near_mouth = g(tip + np.array([0, 0.01, -0.035]), 0.016)
    lip = np.clip((lipd - 0.35) / 0.4, 0, 1) * np.clip(near_mouth * 2.0, 0, 1)
    face = np.clip(g(tip, 0.035) + g(E + np.array([0, -0.01, -0.03]), 0.045), 0, 1)
    # mouth inside (B2 'dark inside'): skin behind the lip line, inside the head, fading with depth
    M = tip + np.array([0, 0.012, -0.034]); lipy = co[lip > 0.5][:, 1].mean() if (lip > 0.5).any() else M[1]
    dep = co[:, 1] - (lipy + 0.004)
    box = (dep > 0) & (np.abs(co[:, 0] - M[0]) < 0.032) & (np.abs(co[:, 2] - M[2]) < 0.035) & (dep < 0.09)
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([V(c) for c in co], [tuple(pl.vertices) for pl in body.data.polygons])
    inside = np.zeros(n, bool)
    for i in np.nonzero(box)[0]:      # inside the mouth = the face is in front of it (a forward ray hits the body again)
        o_ = V(co[i]) + V((0, -0.0015, 0)); hit = bvh.ray_cast(o_, V((0, -1, 0)), 0.08)
        if hit[0] is None: continue
        # ...and the cheeks close it on both sides: the skin under the jaw has the chin in front of it too, but open air
        # to the sides (3 under-jaw verts were darkened to MOUTH_IN = the dark 'jaw slit' in throat close-ups)
        inside[i] = all(bvh.ray_cast(V(co[i]) + V((s_ * 0.0015, 0, 0)), V((s_, 0, 0)), 0.06)[0] is not None for s_ in (-1, 1))
    inner = np.clip(dep / 0.012, 0, 1) * inside
    me = body.data
    at = me.color_attributes.get('kw11_skin') or me.color_attributes.new('kw11_skin', 'FLOAT_COLOR', 'POINT')
    col = np.stack([red, lip, face, inner], axis=1).ravel()
    at.data.foreach_set('color', col)
    print(f'cast v1.1: skin mask red max {red.max():.2f} mean {red.mean():.3f} lip verts {(lip > 0.5).sum()} face verts {(face > 0.5).sum()} inner verts {(inner > 0.5).sum()}')


SCALP = {'Howard': ((0.50, 0.50, 0.50), 0.9)}     # (colour, amount) of the scalp tint under the head hair


def _scalp_mask(G):
    """float point attribute kw11_scalp = the head-hair density vertex group (where HG grows head hair)"""
    body = G.body; me = body.data
    if me.attributes.get('kw11_scalp') is not None: return True
    vgn = None
    for md in body.modifiers:
        if md.type == 'PARTICLE_SYSTEM' and 'Eye' not in md.particle_system.settings.name and 'brow' not in md.particle_system.settings.name.lower():
            vgn = md.particle_system.vertex_group_density or vgn
            if vgn: break
    vg = body.vertex_groups.get(vgn) if vgn else None
    if vg is None: print('cast v1.1: no head-hair density group for', G.p.name); return False
    w = np.zeros(len(me.vertices)); gi = vg.index
    for v in me.vertices:
        for g in v.groups:
            if g.group == gi: w[v.index] = g.weight
    at = me.attributes.new('kw11_scalp', 'FLOAT', 'POINT'); at.data.foreach_set('value', w.astype(np.float32))
    print(f'cast v1.1: scalp mask {G.p.name} group {vgn} verts {(w > 0.3).sum()}'); return True


def coat_inside(G):
    """B4: the coat's inside faces (seen through the side vents) went black in the shade -> a little self light on back faces"""
    for o in G.meshes:
        if 'Coat' not in o.name: continue
        for m in o.data.materials:
            if m is None or not m.use_nodes or m.get('kw11_in'): continue
            N, L = _nodes(m); bsdf = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
            if bsdf is None: continue
            gm = N.new('ShaderNodeNewGeometry'); bc = bsdf.inputs['Base Color']
            if bc.links: L.new(bc.links[0].from_socket, bsdf.inputs['Emission Color'])
            else: bsdf.inputs['Emission Color'].default_value = bc.default_value
            mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = COAT_IN
            L.new(gm.outputs['Backfacing'], mul.inputs[0]); L.new(mul.outputs[0], bsdf.inputs['Emission Strength'])
            m['kw11_in'] = 1; print('cast v1.1: coat inside', G.p.name, m.name)


COAT_IN = 0.35


def skin(G):
    skin_mask(G)
    for m in G.body.data.materials:
        if m is None or not m.use_nodes or not m.name.startswith('.Human'): continue
        N, L = _nodes(m)
        if 'kw11_attr' in N: continue
        bsdf = N.get('Principled BSDF')
        at = N.new('ShaderNodeAttribute'); at.name = 'kw11_attr'; at.attribute_name = 'kw11_skin'
        sp = N.new('ShaderNodeSeparateColor'); L.new(at.outputs['Color'], sp.inputs['Color'])
        src = bsdf.inputs['Base Color'].links[0].from_socket
        r = N.new('ShaderNodeMix'); r.data_type = 'RGBA'; r.blend_type = 'MULTIPLY'; r.inputs['B'].default_value = (*RED_TINT, 1)
        L.new(sp.outputs[0], r.inputs['Factor']); L.new(src, r.inputs['A'])
        lp = N.new('ShaderNodeMix'); lp.data_type = 'RGBA'; lp.blend_type = 'MULTIPLY'; lp.inputs['B'].default_value = (*LIP_TINT, 1)
        L.new(sp.outputs[1], lp.inputs['Factor']); L.new(r.outputs['Result'], lp.inputs['A'])
        dk = N.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; dk.inputs['B'].default_value = (*MOUTH_IN, 1)
        L.new(at.outputs['Alpha'], dk.inputs['Factor']); L.new(lp.outputs['Result'], dk.inputs['A'])
        L.new(dk.outputs['Result'], bsdf.inputs['Base Color'])
        sc_ = SCALP.get(G.p.name)
        if sc_ and _scalp_mask(G):     # B4: the skin under the head hair takes the hair colour (Howard read brown-headed in wide shots)
            sa = N.new('ShaderNodeAttribute'); sa.attribute_name = 'kw11_scalp'; sa.attribute_type = 'GEOMETRY'
            sm = N.new('ShaderNodeMath'); sm.operation = 'MULTIPLY'; sm.inputs[1].default_value = sc_[1]; L.new(sa.outputs['Fac'], sm.inputs[0])
            mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'; mx.inputs['B'].default_value = (*sc_[0], 1)
            L.new(sm.outputs[0], mx.inputs['Factor']); L.new(dk.outputs['Result'], mx.inputs['A']); L.new(mx.outputs['Result'], bsdf.inputs['Base Color'])
        # pores: fine Voronoi pits in object space, face only
        tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'F1'; vo.inputs['Scale'].default_value = PORE['scale']
        vo.inputs['Randomness'].default_value = 0.9
        L.new(tc.outputs['Object'], vo.inputs['Vector'])
        pr = N.new('ShaderNodeMapRange'); pr.inputs['From Min'].default_value = 0.0; pr.inputs['From Max'].default_value = 0.35
        L.new(vo.outputs['Distance'], pr.inputs['Value'])
        st = N.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = PORE['strength']
        L.new(sp.outputs[2], st.inputs[0])
        bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = PORE['dist']
        L.new(st.outputs[0], bp.inputs['Strength']); L.new(pr.outputs['Result'], bp.inputs['Height'])
        nsrc = bsdf.inputs['Normal'].links[0].from_socket
        L.new(nsrc, bp.inputs['Normal']); L.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
        bsdf.inputs['Subsurface Scale'].default_value = SSS_SCALE
        hr = _hand_ratio(G, m)
        if hr is not None:     # A3: the HG colour map is darker / more orange on the hands than on the face -> bring the hands to the face
            ha = N.new('ShaderNodeAttribute'); ha.attribute_name = 'kw11_hand'; ha.attribute_type = 'GEOMETRY'
            hm = N.new('ShaderNodeMix'); hm.data_type = 'RGBA'; hm.blend_type = 'MULTIPLY'; hm.inputs['B'].default_value = (*hr, 1)
            src_ = bsdf.inputs['Base Color'].links[0].from_socket
            L.new(ha.outputs['Fac'], hm.inputs['Factor']); L.new(src_, hm.inputs['A']); L.new(hm.outputs['Result'], bsdf.inputs['Base Color'])
    print('cast v1.1: skin', G.p.name)
    if os.environ.get('KW_V11_DBG'): _skin_dbg(G)


def _hand_ratio(G, m):
    """per-channel face / hand mean of the HG colour map (hand = hand, palm and finger bones), clipped to HAND_MATCH;
    writes the kw11_hand point attribute (hand-bone weight, 0..1). None if no colour map."""
    body = G.body; me = body.data
    tex = next((nd.image for nd in m.node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image is not None and nd.image.colorspace_settings.name == 'sRGB'
                and 'freckle' not in nd.image.name.lower() and 'aged' not in nd.image.name.lower() and nd.image.size[0] > 0), None)
    at = me.color_attributes.get('kw11_skin')
    if tex is None or at is None: return None
    gi = {g.index for g in body.vertex_groups if g.name.startswith(('hand', 'palm', 'f_', 'thumb'))}
    hw = np.array([min(1.0, sum(g.weight for g in v.groups if g.group in gi)) for v in me.vertices])
    c = np.empty(len(me.vertices) * 4); at.data.foreach_get('color', c); face = c.reshape(-1, 4)[:, 2] > 0.5
    a = me.attributes.get('kw11_hand') or me.attributes.new('kw11_hand', 'FLOAT', 'POINT'); a.data.foreach_set('value', hw.astype(np.float32))
    W, H = tex.size; px = np.array(tex.pixels[:]).reshape(H, W, -1)[:, :, :3]
    uvl = me.uv_layers.active; uv = np.empty(len(me.loops) * 2); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) % 1.0
    vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi)
    def mean(sel):
        u = uv[sel][:: max(1, sel.sum() // 2000)]; return px[(u[:, 1] * (H - 1)).astype(int), (u[:, 0] * (W - 1)).astype(int)].mean(0)
    h_, f_ = mean(hw[vi] > 0.9), mean(face[vi])
    r = tuple(float(x) for x in np.clip(f_ / np.maximum(h_, 1e-3), *HAND_MATCH))
    print(f'cast v1.1: hand match {G.p.name} map {tex.name} hand {np.round(h_, 3).tolist()} face {np.round(f_, 3).tolist()} x {np.round(r, 3).tolist()}')
    return r


def _skin_dbg(G):
    """A3: hand vs face - mask values and every skin image sampled at the hand / face UVs"""
    body = G.body; me = body.data
    hg_ = {g.index for g in body.vertex_groups if g.name.startswith(('hand', 'palm', 'f_', 'thumb'))}
    hand = np.array([any(g.group in hg_ and g.weight > 0.5 for g in v.groups) for v in me.vertices])
    at = me.color_attributes.get('kw11_skin'); c = np.empty(len(me.vertices) * 4); at.data.foreach_get('color', c); c = c.reshape(-1, 4)
    face = c[:, 2] > 0.5
    print(f'V11DBG skin {G.p.name} hand verts {hand.sum()} red {c[hand,0].mean():.3f} lip {c[hand,1].mean():.3f} inner {c[hand,3].mean():.3f} | face verts {face.sum()} red {c[face,0].mean():.3f} lip {c[face,1].mean():.3f} inner {c[face,3].mean():.3f}')
    sc = me.attributes.get('kw11_scalp')
    if sc is not None:
        w = np.empty(len(me.vertices)); sc.data.foreach_get('value', w); print(f'V11DBG scalp {G.p.name} hand {w[hand].mean():.3f} max {w[hand].max():.3f} face {w[face].mean():.3f}')
    uvl = me.uv_layers.active; uvs = {0: [], 1: []}
    for pl in me.polygons:
        for li in pl.loop_indices:
            vi = me.loops[li].vertex_index
            if hand[vi]: uvs[0].append(uvl.data[li].uv[:])
            elif face[vi]: uvs[1].append(uvl.data[li].uv[:])
    vg_ = {g.index: g.name for g in body.vertex_groups}
    print('V11DBG body materials', [(i, m.name if m else None) for i, m in enumerate(me.materials)],
          'hand faces by mat', np.bincount([pl.material_index for pl in me.polygons if all(hand[v] for v in pl.vertices)]).tolist(),
          'face faces by mat', np.bincount([pl.material_index for pl in me.polygons if all(face[v] for v in pl.vertices)]).tolist())
    for m in me.materials:
        if m is None or not m.use_nodes: continue
        for nd in m.node_tree.nodes:
            if nd.type != 'TEX_IMAGE' or nd.image is None: continue
            im = nd.image; W, H = im.size
            if W == 0: continue
            px = np.array(im.pixels[:]).reshape(H, W, -1)
            out = []
            for k in (0, 1):
                u = np.array(uvs[k]) % 1.0
                if not len(u): out.append(None); continue
                sel = u[:: max(1, len(u) // 400)]
                out.append(np.round(px[(sel[:, 1] * (H - 1)).astype(int), (sel[:, 0] * (W - 1)).astype(int), :3].mean(0), 3).tolist())
            print('V11DBG tex', m.name, nd.name, im.name, im.colorspace_settings.name, 'hand', out[0], 'face', out[1])


# B4: Howard's grey hair read dark brown from behind in the wide street tile (shadow side + salt-and-pepper dark strands)
HAIR = {'Howard': {'Lightness': 3.0, 'Pepper & Salt': 0.35, 'Fast/Accurate': 1.0, 'Roughness': 0.6}}
UNDER_COAT = dict(near=0.015, push=0.006, hide=0.6)     # trousers within 1.5 cm of the coat are pushed 6 mm in, and within 6 mm hidden (B4: dark patches at the coat hem)


def hair(G):
    want = HAIR.get(G.p.name)
    if not want: return
    for m in G.body.data.materials:
        if m is not None and m.name.startswith('.HG_Hair_Head') and m.node_tree:
            g = m.node_tree.nodes.get('HG_Hair')
            if g:
                for k, v in want.items():
                    if k in g.inputs: g.inputs[k].default_value = v
                print('cast v1.1: hair', G.p.name, want)
                # the nape strands (ps_ponytail_strands_thin) shade with .HG_Hair_Face, which HG left brown (0.78) on Howard:
                # that was the dark brown back of the head in T4 -> face/nape hair takes the head hair colour
                for m2 in G.body.data.materials:
                    if m2 is not None and m2.name.startswith('.HG_Hair_Face') and m2.node_tree and m2.node_tree.nodes.get('HG_Hair'):
                        g2 = m2.node_tree.nodes['HG_Hair']
                        for k in ('Lightness', 'Redness', 'Pepper & Salt', 'Hue', 'Roughness', 'Fast/Accurate'):
                            if k in g2.inputs and k in g.inputs: g2.inputs[k].default_value = g.inputs[k].default_value


def under_coat(G):
    coat = next((o for o in G.meshes if 'Coat' in o.name), None)
    if coat is None: return
    for o in G.meshes:
        if not any(k in o.name for k in ('Jeans', 'Trousers', 'Pants', 'Chino')) or o.get('kw11_uc'): continue
        vg = o.vertex_groups.new(name='kw11_prox'); vg.add(list(range(len(o.data.vertices))), 0.0, 'REPLACE')
        mp = o.modifiers.new('kw11_prox', 'VERTEX_WEIGHT_PROXIMITY'); mp.vertex_group = vg.name; mp.target = coat
        mp.proximity_mode = 'GEOMETRY'; mp.proximity_geometry = {'FACE'}; mp.min_dist = UNDER_COAT['near']; mp.max_dist = 0.0
        md = o.modifiers.new('kw11_push', 'DISPLACE'); md.vertex_group = vg.name; md.direction = 'NORMAL'; md.mid_level = 0.0; md.strength = -UNDER_COAT['push']
        mk = o.modifiers.new('kw11_hide', 'MASK'); mk.mode = 'VERTEX_GROUP'; mk.vertex_group = vg.name; mk.invert_vertex_group = True; mk.threshold = UNDER_COAT['hide']
        o['kw11_uc'] = 1; print('cast v1.1: under coat', G.p.name, o.name)


def lashes(G):
    for md in G.body.modifiers:
        if md.type != 'PARTICLE_SYSTEM' or 'Eyelash' not in md.particle_system.settings.name: continue
        st = md.particle_system.settings
        if st.get('kw11'): continue
        st.rendered_child_count = LASH['children']; st.child_percent = LASH['children']; st.radius_scale *= LASH['radius']
        if os.environ.get('KW_LASH2') == '1':     # B (owed): tips gather into small clumps so the lashes read as lashes, not dots (probe first)
            st.clump_factor = float(os.environ.get('KW_LASH_CLUMP', 0.55)); st.clump_shape = -0.35
            st.child_radius = 0.6 * st.child_radius if st.child_radius else st.child_radius; st.roughness_endpoint = 0.0
        st['kw11'] = 1
        head = next((m.node_tree.nodes.get('HG_Hair') for m in G.body.data.materials if m is not None and m.name.startswith('.HG_Hair_Head')
                     and m.node_tree and m.node_tree.nodes.get('HG_Hair')), None)
        for m in G.body.data.materials:
            if m is not None and m.name.startswith('.HG_Hair_Eye'):
                g = m.node_tree.nodes.get('HG_Hair')
                if not g: continue
                if head is not None:      # brows and lashes take the head hair colour (Ben brown, Howard grey); HG gave every cast member ginger brows
                    for k in ('Lightness', 'Redness', 'Pepper & Salt', 'Hue'):
                        if k in g.inputs and k in head.inputs: g.inputs[k].default_value = head.inputs[k].default_value * (LASH['light'] / 0.45 if k == 'Lightness' else 1.0)
                else:
                    g.inputs['Lightness'].default_value = LASH['light']; g.inputs['Redness'].default_value = LASH['red']
        print('cast v1.1: lashes', st.name, st.rendered_child_count, round(st.radius_scale, 4))


def _dump(G):
    import os
    if not os.environ.get('KW_V11_DBG'): return
    for m in G.body.data.materials:
        if m is None or not m.node_tree: continue
        for n in m.node_tree.nodes:
            if n.type == 'GROUP' and ('Hair' in n.name or 'Hair' in (n.node_tree.name if n.node_tree else '')):
                print('V11DBG hairmat', G.p.name, m.name, n.name, {i.name: (round(i.default_value, 3) if isinstance(i.default_value, float) else None)
                                                                 for i in n.inputs if hasattr(i, 'default_value')})
    hm = next((m for m in G.body.data.materials if m and m.name.startswith('.HG_Hair_Head')), None)
    if hm:
        g = hm.node_tree.nodes.get('HG_Hair')
        if g and g.node_tree:
            for n in g.node_tree.nodes:
                print('V11DBG hairgrp node', n.name, n.type, {i.name: (tuple(round(x, 3) for x in i.default_value) if hasattr(i.default_value, '__len__') else round(i.default_value, 3))
                                                         for i in n.inputs if hasattr(i, 'default_value') and not i.is_linked and i.type in ('VALUE', 'RGBA')})
            for l in g.node_tree.links: print('V11DBG hairgrp link', l.from_node.name, l.from_socket.name, '->', l.to_node.name, l.to_socket.name)
    mine = set(G.meshes) | {G.body}
    print('V11DBG other visible', G.p.name, sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o not in mine and
                                                  (o.matrix_world.translation - G.body.matrix_world.translation).length < 1.5)[:60])
    for o in G.meshes:
        print('V11DBG mesh', G.p.name, o.name, [m.name for m in o.data.materials if m][:4])
    for md in G.body.modifiers:
        if md.type == 'PARTICLE_SYSTEM': st = md.particle_system.settings; print('V11DBG psys', G.p.name, st.name, st.count, st.rendered_child_count, st.material_slot)


NAIL = dict(tint=(0.96, 0.80, 0.76), amt=0.45, edge=(0.97, 0.93, 0.88), rough=0.28, bump=0.5, crease=0.6)
def nails(G):
    """ladder rung 9 (behind KW_NAILS=1 until proven): fingernail plates (lighter, pinker, glossier, a pale free edge, a raised rim)
    and dorsal knuckle creases, from the HG finger bones + vertex groups, rest space"""
    if os.environ.get('KW_NAILS') != '1': return
    body, rig = G.body, G.rig; me = body.data; n = len(me.vertices)
    co = rest_co(me)
    nr = np.empty(n * 3); me.vertices.foreach_get('normal', nr); nr = nr.reshape(-1, 3)
    B2M = np.array(body.matrix_world.inverted() @ rig.matrix_world)
    P = lambda v: B2M[:3, :3] @ np.array(v) + B2M[:3, 3]
    gidx = {g.name: g.index for g in body.vertex_groups}
    W = {}
    want = {gidx[k] for s in 'LR' for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky', 'thumb') for k in (f'{f}.03.{s}',) if k in gidx}
    for v in me.vertices:
        for g in v.groups:
            if g.group in want and g.weight > 0.5: W.setdefault(g.group, []).append(v.index)
    nail = np.zeros(n); edge = np.zeros(n); crease = np.zeros(n); cnt = 0
    for s in 'LR':
        B = rig.data.bones
        if f'f_index.01.{s}' not in B: continue
        i1, p1, hh = P(B[f'f_index.01.{s}'].head_local), P(B[f'f_pinky.01.{s}'].head_local), P(B[f'hand.{s}'].head_local) if f'hand.{s}' in B else None
        if hh is None: continue
        nd = np.cross(p1 - i1, hh - i1); nd /= np.linalg.norm(nd) + 1e-9
        if np.dot(P(B[f'thumb.01.{s}'].head_local) - i1, nd) > 0: nd = -nd            # dorsal = away from the thumb base (palm side)
        for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky', 'thumb'):
            k = f'{f}.03.{s}'
            if k not in gidx or gidx[k] not in W: continue
            h, t = P(B[k].head_local), P(B[k].tail_local); ax = t - h; L_ = np.linalg.norm(ax); ax /= L_ + 1e-9
            dn = nd if f != 'thumb' else (lambda d: d / (np.linalg.norm(d) + 1e-9))(nd - np.dot(nd, ax) * ax)
            idx = np.array(W[gidx[k]]); u = ((co[idx] - h) @ ax) / L_
            dors = nr[idx] @ dn
            m = np.clip((dors - 0.45) / 0.25, 0, 1) * np.clip((u - 0.30) / 0.12, 0, 1)
            nail[idx] = np.maximum(nail[idx], m); edge[idx] = np.maximum(edge[idx], m * np.clip((u - 0.92) / 0.08, 0, 1)); cnt += int((m > 0.5).sum())
            for jk in (f'{f}.02.{s}', f'{f}.03.{s}'):          # creases across the back of the two finger joints
                if jk not in B: continue
                j = P(B[jk].head_local); d = (co - j) @ ax; r = np.linalg.norm((co - j) - np.outer(d, ax), axis=1)
                wv = np.exp(-(d / 0.0022) ** 2) * (np.abs(np.sin(d / 0.0011 * math.pi)) ** 0.5) * (r < 0.013) * np.clip(((nr @ dn) - 0.3) / 0.3, 0, 1)
                crease = np.maximum(crease, wv)
    at = me.color_attributes.get('kw11_nail') or me.color_attributes.new('kw11_nail', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', np.stack([nail, edge, crease, np.ones(n)], 1).astype(np.float32).ravel())
    for mt in me.materials:
        if mt is None or not mt.use_nodes or not mt.name.startswith('.Human'): continue
        N, L = _nodes(mt)
        if 'kw11_nail' in N: continue
        bs = N.get('Principled BSDF'); a = N.new('ShaderNodeAttribute'); a.name = 'kw11_nail'; a.attribute_name = 'kw11_nail'
        sp = N.new('ShaderNodeSeparateColor'); L.new(a.outputs['Color'], sp.inputs[0])
        src = bs.inputs['Base Color'].links[0].from_socket
        fm = N.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = NAIL['amt']; L.new(sp.outputs[0], fm.inputs[0])
        m1 = N.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'SCREEN'; m1.inputs['B'].default_value = (*NAIL['tint'], 1)
        L.new(fm.outputs[0], m1.inputs['Factor']); L.new(src, m1.inputs['A'])
        m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.inputs['B'].default_value = (*NAIL['edge'], 1)
        L.new(sp.outputs[1], m2.inputs['Factor']); L.new(m1.outputs['Result'], m2.inputs['A']); L.new(m2.outputs['Result'], bs.inputs['Base Color'])
        ri = bs.inputs['Roughness']; rm = N.new('ShaderNodeMix'); rm.data_type = 'FLOAT'; L.new(sp.outputs[0], rm.inputs['Factor'])
        if ri.is_linked: L.new(ri.links[0].from_socket, rm.inputs['A'])
        else: rm.inputs['A'].default_value = ri.default_value
        rm.inputs['B'].default_value = NAIL['rough']; L.new(rm.outputs['Result'], ri)
        hs = N.new('ShaderNodeMath'); hs.operation = 'SUBTRACT'; L.new(sp.outputs[0], hs.inputs[0])
        cm = N.new('ShaderNodeMath'); cm.operation = 'MULTIPLY'; cm.inputs[1].default_value = NAIL['crease']; L.new(sp.outputs[2], cm.inputs[0]); L.new(cm.outputs[0], hs.inputs[1])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = NAIL['bump']; bp.inputs['Distance'].default_value = 0.0006
        L.new(hs.outputs[0], bp.inputs['Height']); ni = bs.inputs['Normal']
        if ni.is_linked: L.new(ni.links[0].from_socket, bp.inputs['Normal'])
        L.new(bp.outputs['Normal'], ni)
    print(f'cast v1.1: nails {G.p.name} nail verts {cnt} crease verts {(crease > 0.4).sum()}')


def apply(kr, p, G):
    if not on(): return
    _dump(G)
    eyes(G); skin(G); nails(G); hair(G); lashes(G); under_coat(G); coat_inside(G)      # B1 catch-light: the kit key light already gives one per eye at the same clock position (catch_light() kept, unused)
    tl = next((o for o in G.meshes if o.name.startswith('HG_TeethLower')), None)
    G.v11_tongue = tl.data.shape_keys.key_blocks.get('tongue_down') if tl is not None and tl.data.shape_keys else None
