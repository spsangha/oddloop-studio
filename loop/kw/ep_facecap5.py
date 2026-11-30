"""Kinda Wild Films - SKIN TEST round 3c on Ben (kindawild/face_capture/APPLY.md).  NEVER published; test branch only.

    KW_HEADS=humgen blender -b -P ep_facecap5.py -- <outdir> 0 1        (render with shards=1 so frame times compare)

Prints the cast skin setup (textures + sizes, normal / bump strengths, roughness inputs, render settings), then
renders the same calm close-up under render variants (production / denoise off / tight adaptive threshold) and with a
skin fix (KW_SKIN3 env-free: per shot), at a face close-up and a Shorts medium framing.  In-memory only.
"""
import sys, os, json, math, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW

CAL = 0.75
ep = KW.Episode('ep_facecap5', voice_lines=["Skin test three."], duration=8 * CAL + 0.1)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
st = lambda **k: KW.pose('stand', at='stand', face=k.pop('face', 'calm'), **k)
FACE = lambda: KW.cam.face(ben, side=25, push=0.0)
MED = lambda: KW.cam.medium(ben, side=20, push=0.0)
SHOTS = []      # (name, t0, len, render variant, skin fix on)
def add(name, cam_, variant, fix):
    t0 = len(SHOTS) * CAL; SHOTS.append((name, t0, CAL, variant, fix))
    ep.shot(round(t0, 3), name, set='room', cast={ben: st()}, cam=cam_)
add('W_warm', FACE(), 'prod', False)
add('A_face_prod', FACE(), 'prod', False)
add('B_face_fix', FACE(), 'prod', True)
add('C_med_prod', MED(), 'prod', False)
add('D_med_fix', MED(), 'prod', True)
add('E_face_mask', FACE(), 'prod', 'mask')
add('Z_end', FACE(), 'prod', False)
MID = {s[0]: int(round((s[1] + s[2] / 2) * KW.FPS)) for s in SHOTS}

# skin fix (decided from round-3 diagnostics; values in APPLY.md section 7)
NORMAL_GAIN = float(os.environ.get('KW_S3_NG', '2.0'))      # x the cast's NormalMap / Bump strength
TZONE_ROUGH, CHEEK_ROUGH = 0.72, 1.12                        # roughness multipliers: forehead + nose shinier, cheeks matte
PORE_SCALE = float(os.environ.get('KW_S3_PS', '700'))   # Voronoi cells per metre (~1.4 mm pores)
PORE_STR, PORE_DIST = 0.9, 0.00035                         # extra bump on top of the cast's Bump.001
WET_COAT, WET_COAT_ROUGH, WET_ROUGH_CUT = 0.8, 0.06, 0.6


def _now():
    import bpy
    f = bpy.context.scene.frame_current; t = f / KW.FPS
    for s in SHOTS:
        if s[1] <= t < s[1] + s[2]: return s
    return SHOTS[0]


def _sm(x, a, b):
    import numpy as np
    s = np.clip((x - a) / (b - a), 0, 1); return s * s * (3 - 2 * s)


def _eval_co(o):
    """world vertex positions of the deformed mesh with every topology-changing modifier off (index = data index)"""
    import bpy, numpy as np
    off = [m for m in o.modifiers if m.type != 'ARMATURE' and m.show_viewport]
    for m in off: m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg); me = ev.to_mesh()
    n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    W = np.array(ev.matrix_world); ev.to_mesh_clear()
    for m in off: m.show_viewport = True
    return co @ W[:3, :3].T + W[:3, 3], n == len(o.data.vertices)


def _masks(G):
    """kw_wet (lips + lower-lid waterline + inner corners) and kw_tzone (forehead + nose) on HG_Body.
    Round-2 bug: HG_Eyes rest coords are not where the eyes render; now eyes AND body come from the evaluated meshes."""
    import numpy as np
    body = G.body; me = body.data; kb = me.shape_keys.key_blocks if me.shape_keys else None; n = len(me.vertices)
    cw, ok_b = _eval_co(body)
    eyes = next((o for o in G.meshes if o.name.startswith('HG_Eyes')), None)
    ew, ok_e = _eval_co(eyes)
    print(f'Saved KWS3 eval body ok {ok_b} eyes ok {ok_e} n {n}', flush=True)
    lips = np.zeros(n)
    if kb is not None:
        b0 = np.empty(n * 3); kb[0].data.foreach_get('co', b0); b0 = b0.reshape(-1, 3); dl = np.zeros(n)
        for k in ('mouthRollLower', 'mouthRollUpper'):
            if kb.get(k) is None: continue
            a = np.empty(n * 3); kb[k].data.foreach_get('co', a); dl += np.linalg.norm(a.reshape(-1, 3) - b0, axis=1)
        if dl.max() > 0: lips = _sm(dl / dl.max(), 0.5, 0.85)
    # head frame from the rig head bone (eyes may not be axis aligned in world)
    R = G.rig.matrix_world; hb = G.rig.pose.bones.get('head') or G.rig.pose.bones.get('spine.006')
    if hb is not None: M = np.array(R @ hb.matrix)
    else: M = np.eye(4); M[:3, 3] = ew.mean(0) - np.array((0, -0.05, 0))
    print('Saved KWS3 head bone', hb.name if hb else None, np.round(M[:3, :3], 2).tolist(), flush=True)
    X, Y, Z = M[:3, 0], M[:3, 1], M[:3, 2]       # Blender bone: Y along the bone (up the head)
    mid = ew.mean(0)
    side_ax = X / np.linalg.norm(X); up = Y / np.linalg.norm(Y); fwd = np.cross(side_ax, up); fwd /= np.linalg.norm(fwd)
    # forward points out of the face: the face side has the eyes in front of the head bone
    if np.dot(mid - M[:3, 3], fwd) < 0: fwd = -fwd
    L = lambda P: np.stack([(P - mid) @ side_ax, (P - mid) @ up, (P - mid) @ fwd], 1)     # head-local (x side, y up, z front)
    cl, el = L(cw), L(ew)
    lid = np.zeros(n); corner = np.zeros(n)
    for sgn in (-1, 1):
        E = el[(el[:, 0] * sgn) > 0]; c = np.median(E, 0)
        dd = np.linalg.norm(E - c, axis=1); r = float(np.percentile(dd, 60))
        d = np.linalg.norm(cl - c, axis=1) - r
        print(f'Saved KWS3 eye side {sgn} c(local mm) {np.round(c * 1000, 1)} r {r * 1000:.1f} pct {[round(float(np.percentile(dd, q)) * 1000, 1) for q in (10, 50, 90, 100)]}', flush=True)
        front = cl[:, 2] > c[2] - 0.2 * r
        near = (d > -0.002) & (d < 0.0015) & front & (np.abs(cl[:, 0] - c[0]) < 1.3 * r) & (np.abs(cl[:, 1] - c[1]) < 1.2 * r)
        low = cl[:, 1] < c[1] - 0.25 * r
        lid = np.maximum(lid, (1 - _sm(d, 0.0, 0.0007)) * near * low)
        med = (np.abs(cl[:, 0]) < np.abs(c[0]) - 0.6 * r) & (np.abs(cl[:, 0]) > np.abs(c[0]) - 1.15 * r) & (np.abs(cl[:, 1] - c[1]) < 0.35 * r)
        corner = np.maximum(corner, (1 - _sm(d, 0.0002, 0.0010)) * near * med)
        print(f'Saved KWS3 eye side {sgn} near {int(near.sum())} lid {int((lid > 0.5).sum())} corner {int((corner > 0.5).sum())}', flush=True)
    wet = np.clip(0.6 * lips, 0, 1); eyew = np.clip(np.maximum(lid, corner), 0, 1)
    ey = float(np.median(el[:, 1])); ex = float(np.abs(el[:, 0]).max())
    fr = cl[:, 2] > -0.02
    forehead = _sm(cl[:, 1], ey + 0.022, ey + 0.035) * (1 - _sm(cl[:, 1], ey + 0.075, ey + 0.09)) * (1 - _sm(np.abs(cl[:, 0]), ex * 0.9, ex * 1.2))
    nose = (1 - _sm(np.abs(cl[:, 0]), 0.010, 0.018)) * _sm(cl[:, 1], ey - 0.055, ey - 0.045) * (1 - _sm(cl[:, 1], ey + 0.005, ey + 0.02))
    tz = np.clip(np.maximum(forehead, nose) * fr, 0, 1)
    for nm, v in (('kw_wet', wet), ('kw_eyew', eyew), ('kw_tzone', tz)):
        at = me.attributes.get(nm) or me.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set('value', v.astype(np.float32))
    print(f'Saved KWS3 masks lips {int((lips > 0.5).sum())} lid {int((lid > 0.5).sum())} corner {int((corner > 0.5).sum())} tzone {int((tz > 0.5).sum())}', flush=True)


def _diag(G, S):
    import bpy
    c = S.cycles
    print('Saved KWS3 render', dict(samples=c.samples, adaptive=c.use_adaptive_sampling, thr=c.adaptive_threshold, minS=c.adaptive_min_samples,
          dn=c.use_denoising, denoiser=c.denoiser, dn_input=getattr(c, 'denoising_input_passes', None), dn_pre=getattr(c, 'denoising_prefilter', None),
          dn_q=getattr(c, 'denoising_quality', None), texlim=getattr(c, 'texture_limit_render', None), simplify=S.render.use_simplify,
          pct=S.render.resolution_percentage, filt=getattr(c, 'filter_width', None)), flush=True)
    print('Saved KWS3 body mods', [(m.type, m.name, getattr(m, 'render_levels', None), m.show_render) for m in G.body.modifiers], flush=True)
    m = G.body.material_slots[0].material
    print('Saved KWS3 mat slots', [s.material.name if s.material else None for s in G.body.material_slots], flush=True)
    def walk(nt, pre=''):
        for nd in nt.nodes:
            if nd.bl_idname == 'ShaderNodeTexImage' and nd.image:
                im = nd.image; print(f'Saved KWS3 img {pre}{nd.name} {im.name} {tuple(im.size)} cs={im.colorspace_settings.name} interp={nd.interpolation} file={os.path.basename(im.filepath)} packed={bool(im.packed_file)}', flush=True)
            elif nd.bl_idname == 'ShaderNodeNormalMap':
                print(f'Saved KWS3 normalmap {pre}{nd.name} strength={nd.inputs["Strength"].default_value} linked_strength={nd.inputs["Strength"].is_linked} out_used={[l.to_node.name + ":" + l.to_socket.name for l in nd.outputs[0].links]}', flush=True)
            elif nd.bl_idname == 'ShaderNodeBump':
                print(f'Saved KWS3 bump {pre}{nd.name} strength={nd.inputs["Strength"].default_value} dist={nd.inputs["Distance"].default_value} height_linked={nd.inputs["Height"].is_linked} out_used={[l.to_node.name + ":" + l.to_socket.name for l in nd.outputs[0].links]}', flush=True)
            elif nd.bl_idname == 'ShaderNodeBsdfPrincipled':
                ins = nd.inputs
                def src(i):
                    return [(l.from_node.name, l.from_node.bl_idname[10:], l.from_socket.name) for l in ins[i].links] or ins[i].default_value if not hasattr(ins[i].default_value, '__len__') else [(l.from_node.name, l.from_socket.name) for l in ins[i].links]
                print(f'Saved KWS3 principled {pre}{nd.name} rough={src("Roughness")} normal={src("Normal")} specIOR={src("Specular IOR Level")} coat={ins["Coat Weight"].default_value}', flush=True)
            elif nd.bl_idname == 'ShaderNodeGroup' and nd.node_tree:
                print(f'Saved KWS3 group {pre}{nd.name} -> {nd.node_tree.name} inputs={[(i.name, round(i.default_value, 3) if isinstance(i.default_value, float) else "") for i in nd.inputs if not i.is_linked][:12]}', flush=True)
                walk(nd.node_tree, pre + nd.name + '/')
    walk(m.node_tree)
    # what drives Roughness (one level up)
    b = next(n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
    for l in b.inputs['Roughness'].links:
        fn = l.from_node; print('Saved KWS3 roughsrc', fn.name, fn.bl_idname, [(i.name, (i.default_value if isinstance(i.default_value, float) else ''), [x.from_node.name for x in i.links]) for i in fn.inputs][:8], flush=True)


def _setup(G):
    import bpy
    S = bpy.context.scene; _diag(G, S); _masks(G)
    m = G.body.material_slots[0].material; nt = m.node_tree
    b = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'); ins = b.inputs
    st = dict(b=b, nt=nt, norm=[], orig={})
    def coll(t):
        for nd in t.nodes:
            if nd.bl_idname in ('ShaderNodeNormalMap', 'ShaderNodeBump') and not nd.inputs['Strength'].is_linked:
                st['norm'].append((nd, nd.inputs['Strength'].default_value))
            elif nd.bl_idname == 'ShaderNodeGroup' and nd.node_tree: coll(nd.node_tree)
    coll(nt)
    A = nt.nodes.new('ShaderNodeAttribute'); A.attribute_name = 'kw_wet'; A.attribute_type = 'GEOMETRY'
    T = nt.nodes.new('ShaderNodeAttribute'); T.attribute_name = 'kw_tzone'; T.attribute_type = 'GEOMETRY'
    EA = nt.nodes.new('ShaderNodeAttribute'); EA.attribute_name = 'kw_eyew'; EA.attribute_type = 'GEOMETRY'
    EM = nt.nodes.new('ShaderNodeMapRange'); EM.inputs['From Min'].default_value = 0.72; EM.inputs['From Max'].default_value = 0.97
    nt.links.new(EA.outputs['Fac'], EM.inputs['Value'])     # vertex values blur across a whole lid polygon: keep only the top
    WX = nt.nodes.new('ShaderNodeMath'); WX.operation = 'MAXIMUM'; nt.links.new(A.outputs['Fac'], WX.inputs[0]); nt.links.new(EM.outputs[0], WX.inputs[1])
    K = nt.nodes.new('ShaderNodeMath'); K.operation = 'MULTIPLY'; K.inputs[1].default_value = 0.0; nt.links.new(WX.outputs[0], K.inputs[0])
    CW = nt.nodes.new('ShaderNodeMath'); CW.operation = 'MULTIPLY'; CW.inputs[1].default_value = WET_COAT; nt.links.new(K.outputs[0], CW.inputs[0])
    nt.links.new(CW.outputs[0], ins['Coat Weight']); ins['Coat Roughness'].default_value = WET_COAT_ROUGH; ins['Coat IOR'].default_value = 1.33
    # roughness' = rough * (1 - cut*wet) * zone ; zone = mix(1, cheek, on) + (tzone_rough - cheek) * tz * on
    R1 = nt.nodes.new('ShaderNodeMath'); R1.operation = 'MULTIPLY_ADD'; R1.inputs[1].default_value = -WET_ROUGH_CUT; R1.inputs[2].default_value = 1.0; nt.links.new(K.outputs[0], R1.inputs[0])
    ZT = nt.nodes.new('ShaderNodeMath'); ZT.operation = 'MULTIPLY_ADD'; ZT.inputs[1].default_value = 0.0; ZT.inputs[2].default_value = 1.0; nt.links.new(T.outputs['Fac'], ZT.inputs[0])
    R2 = nt.nodes.new('ShaderNodeMath'); R2.operation = 'MULTIPLY'; rin = ins['Roughness']
    if rin.is_linked: nt.links.new(rin.links[0].from_socket, R2.inputs[0])
    else: R2.inputs[0].default_value = rin.default_value
    nt.links.new(R1.outputs[0], R2.inputs[1])
    R3 = nt.nodes.new('ShaderNodeMath'); R3.operation = 'MULTIPLY'; nt.links.new(R2.outputs[0], R3.inputs[0]); nt.links.new(ZT.outputs[0], R3.inputs[1])
    nt.links.new(R3.outputs[0], rin)
    # procedural pores in rest-space metres (Generated coords x rest bbox size: stable under the armature)
    import numpy as np
    co = np.empty(len(G.body.data.vertices) * 3); G.body.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    dim = co.max(0) - co.min(0)
    TC = nt.nodes.new('ShaderNodeTexCoord')
    VM = nt.nodes.new('ShaderNodeVectorMath'); VM.operation = 'MULTIPLY'; VM.inputs[1].default_value = tuple(float(x) for x in dim)
    nt.links.new(TC.outputs['Generated'], VM.inputs[0])
    VO = nt.nodes.new('ShaderNodeTexVoronoi'); VO.feature = 'SMOOTH_F1'; VO.inputs['Scale'].default_value = PORE_SCALE
    VO.inputs['Randomness'].default_value = 1.0; nt.links.new(VM.outputs[0], VO.inputs['Vector'])
    NZ = nt.nodes.new('ShaderNodeTexNoise'); NZ.inputs['Scale'].default_value = 40.0; NZ.inputs['Detail'].default_value = 3.0
    nt.links.new(VM.outputs[0], NZ.inputs['Vector'])
    PB = nt.nodes.new('ShaderNodeBump'); PB.inputs['Distance'].default_value = PORE_DIST; PB.inputs['Strength'].default_value = 0.0
    nt.links.new(VO.outputs['Distance'], PB.inputs['Height'])
    nin = ins['Normal']
    if nin.is_linked: nt.links.new(nin.links[0].from_socket, PB.inputs['Normal'])
    nt.links.new(PB.outputs['Normal'], nin)
    # sheen breakup: roughness x (0.85 .. 1.15) from low-frequency noise, and pores slightly rougher
    RN = nt.nodes.new('ShaderNodeMapRange'); RN.inputs['To Min'].default_value = 1.0; RN.inputs['To Max'].default_value = 1.0
    nt.links.new(NZ.outputs['Fac'], RN.inputs['Value']); RN.inputs['From Min'].default_value = 0.35; RN.inputs['From Max'].default_value = 0.65
    R4 = nt.nodes.new('ShaderNodeMath'); R4.operation = 'MULTIPLY'; nt.links.new(R3.outputs[0], R4.inputs[0]); nt.links.new(RN.outputs[0], R4.inputs[1])
    nt.links.new(R4.outputs[0], rin)
    st.update(A=A, K=K, ZT=ZT, PB=PB, RN=RN, WX=WX)
    print('Saved KWS3 pores dim', np.round(dim, 3).tolist(), 'scale', PORE_SCALE, flush=True)
    print('Saved KWS3 normal nodes', [(n.name, v) for n, v in st['norm']], flush=True)
    return st


def _mode(st, fix):
    on = bool(fix); ins = st['b'].inputs
    for nd, v in st['norm']: nd.inputs['Strength'].default_value = min(v * NORMAL_GAIN, 3.0) if on else v
    st['K'].inputs[1].default_value = 1.0 if on else 0.0
    st['PB'].inputs['Strength'].default_value = PORE_STR if on else 0.0
    st['RN'].inputs['To Min'].default_value = 0.75 if on else 1.0; st['RN'].inputs['To Max'].default_value = 1.25 if on else 1.0
    # zone: ZT = tz * a + b ; on: a = TZONE - CHEEK, b = CHEEK ; off: a = 0, b = 1
    st['ZT'].inputs[1].default_value = (TZONE_ROUGH - CHEEK_ROUGH) if on else 0.0; st['ZT'].inputs[2].default_value = CHEEK_ROUGH if on else 1.0
    em = ins['Emission Color']; nt = st['nt']
    if fix == 'mask' and not em.is_linked: nt.links.new(st['WX'].outputs[0], em); ins['Emission Strength'].default_value = 3.0
    elif fix != 'mask' and em.is_linked and em.links[0].from_node is st['WX']: nt.links.remove(em.links[0]); ins['Emission Strength'].default_value = 0.0


def _variant(S, v, base):
    c = S.cycles
    if base.get('thr') is None: base.update(thr=c.adaptive_threshold, minS=c.adaptive_min_samples, dn=c.use_denoising)
    c.use_denoising = base['dn'] if v != 'nodn' else False
    c.adaptive_threshold = 0.02 if v == 'adapt' else base['thr']
    c.adaptive_min_samples = 0 if v == 'adapt' else base['minS']


def _patch():
    import bpy
    import heads_hg as H
    face0 = H.Graft.face
    state = {'st': None, 'key': None, 'base': {}}

    def face(self, exprs):
        face0(self, exprs)
        S = bpy.context.scene; s = _now(); name, _, _, variant, fix = s
        f_ = S.frame_current
        if state.get('f') != f_:
            now_ = time.time()
            if state.get('f') is not None: print(f"Saved KWTIME frame {state['f']} {state['n']} {now_ - state['t']:.1f}s", flush=True)
            state.update(f=f_, t=now_, n=name)
        if state['st'] is None: state['st'] = _setup(self)
        _variant(S, variant, state['base']); _mode(state['st'], fix)
        print(f'Saved KWS3 shot {name} thr={S.cycles.adaptive_threshold} dn={S.cycles.use_denoising} fix={fix}', flush=True)

    H.Graft.face = face


if __name__ == '__main__' and '--mid' in sys.argv:
    print(json.dumps(MID)); sys.exit(0)
try:
    _patch()
except ImportError:
    pass
ep.run()
