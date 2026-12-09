# Ben v3 layer (9 Dec 2026): face, hair, eyebrows and jeans ONLY, applied on top of the v2 cast.
# exec'd by ben_finish.py (BF_V3=1) inside its namespace: uses BODY, EYES, JEANS, RIG, helpers (node, M, MR, MIXC, ATTR, ...).
# Nails, grip, walk, tee, shoes, set and lights are untouched.

def v3_face_maps():
    P, Nn = rest_coords(BODY); n = len(P)
    eL, eR = np.array(bw('eyeball.L')), np.array(bw('eyeball.R')); ey, ez = eL[1], eL[2]
    head = P[:, 2] > 1.50
    face = head & (P[:, 1] < ey + 0.02)
    fm = smooth01((P[:, 2] - 1.50) / 0.04) * (P[:, 1] < ey + 0.045)                     # face + front of the neck top, fades at the jaw
    cand = np.where((np.abs(P[:, 0]) < 0.006) & (P[:, 2] > ez - 0.09) & (P[:, 2] < ez))[0]
    nose = P[cand[np.argmin(P[cand, 1])]]
    def ell(c, r): return smooth01(1 - np.linalg.norm((P - np.array(c)) / np.array(r), axis=1))
    # freckle field: nose bridge + both cheeks, a little on the forehead
    fr = ell([0, nose[1] + 0.012, ez - 0.02], [0.022, 0.03, 0.03])
    for sx in (1, -1): fr = np.maximum(fr, ell([sx * 0.042, ey + 0.005, ez - 0.03], [0.032, 0.04, 0.03]))
    fr = np.maximum(fr, 0.35 * ell([0, ey - 0.005, ez + 0.06], [0.06, 0.05, 0.035])) * face
    # extra redness: nostril wings, chin, cheek apples (kept on the existing kw_red attribute, max with v2 values)
    red = np.array([d.value for d in BODY.data.attributes['kw_red'].data])
    for sx in (1, -1):
        red = np.maximum(red, 0.55 * ell([sx * 0.016, nose[1] + 0.012, nose[2] - 0.004], [0.011, 0.014, 0.011]) * face)
        red = np.maximum(red, 0.38 * ell([sx * 0.04, ey - 0.004, ez - 0.045], [0.022, 0.03, 0.02]) * face)
    red = np.maximum(red, 0.35 * ell([0, nose[1] + 0.025, ez - 0.125], [0.022, 0.03, 0.018]) * face)
    set_attr(BODY, 'kw_red', red)
    # under-eye darkness + soft socket shadow (inner corner / under the brow)
    ued = np.zeros(n)
    for c in (eL, eR):
        sx = np.sign(c[0])
        ued = np.maximum(ued, ell([c[0], c[1] - 0.004, c[2] - 0.017], [0.017, 0.016, 0.008]))
        ued = np.maximum(ued, 0.8 * ell([c[0] - sx * 0.014, c[1] - 0.002, c[2] + 0.002], [0.007, 0.014, 0.012]))
        ued = np.maximum(ued, 0.45 * ell([c[0], c[1] - 0.004, c[2] + 0.012], [0.016, 0.014, 0.006]))
    ued *= face
    lw_ = vgroup(BODY, 'lip_upper_vg') + vgroup(BODY, 'lip_lower_vg') + vgroup(BODY, 'lip_upper_vg_b') + vgroup(BODY, 'lip_lower_vg_b')
    mc = (P * lw_[:, None]).sum(0) / max(lw_.sum(), 1e-6) if lw_.sum() > 0 else np.array([0, nose[1] + 0.012, nose[2] - 0.035])
    mc[0] = 0.0
    lips = ell(mc, [0.026, 0.016, 0.0115]) * face * (P[:, 1] < mc[1] + 0.008)     # vgroups are only a few verts on this head
    log('mouth centre', mc.round(3))
    scalp = vgroup(BODY, 'hair_scalp_full') * (P[:, 2] > 1.55)
    for nm, v in (('kw_v3f', fm), ('kw_freck', fr), ('kw_ued', ued), ('kw_lip', lips), ('kw_scalp', scalp)): set_attr(BODY, nm, v)
    log('v3 face maps: freck', int((fr > .3).sum()), 'ued', int((ued > .3).sum()), 'lips', int((lips > .3).sum()), 'scalp', int((scalp > .3).sum()))


def v3_skin():
    m = bpy.data.materials['.Human']; nt = m.node_tree; b = principled(m)
    tc = node(nt, 'ShaderNodeTexCoord'); OB = tc.outputs['Object']
    F = ATTR(nt, 'kw_v3f')
    col = src(b.inputs['Base Color'])
    # 1 uneven tone: low-frequency mottling + a warmer cast on the face
    mo = node(nt, 'ShaderNodeTexNoise'); mo.inputs['Scale'].default_value = 22; mo.inputs['Detail'].default_value = 5; mo.inputs['Roughness'].default_value = 0.6
    nt.links.new(OB, mo.inputs['Vector'])
    mv = MR(nt, mo.outputs['Fac'], 0.3, 0.7, 0.90, 1.07)
    warm = MIXC(nt, 1.0, col, shade3(nt, M(nt, 'MULTIPLY', mv, 1.03), M(nt, 'MULTIPLY', mv, 0.985), M(nt, 'MULTIPLY', mv, 0.95)), 'MULTIPLY')
    c = MIXC(nt, F, col, warm)
    # 2 freckles: ~1.2 mm cells, ~8 % lit, density broken by noise
    fv = node(nt, 'ShaderNodeTexVoronoi'); fv.inputs['Scale'].default_value = 620; fv.inputs['Randomness'].default_value = 1.0
    nt.links.new(OB, fv.inputs['Vector'])
    rnd = SEP(nt, fv.outputs['Color'])[0]
    dn = node(nt, 'ShaderNodeTexNoise'); dn.inputs['Scale'].default_value = 60; nt.links.new(OB, dn.inputs['Vector'])
    spot = M(nt, 'MULTIPLY', M(nt, 'GREATER_THAN', rnd, M(nt, 'SUBTRACT', 0.95, M(nt, 'MULTIPLY', dn.outputs['Fac'], 0.12))),
             MR(nt, fv.outputs['Distance'], 0.12, 0.42, 1.0, 0.0, 'SMOOTHSTEP'))
    fk = M(nt, 'MULTIPLY', spot, M(nt, 'MULTIPLY', ATTR(nt, 'kw_freck'), float(E('BF_FRECK', '0.9'))))
    c = MIXC(nt, fk, c, (0.68, 0.47, 0.34, 1), 'MULTIPLY')
    # 3 a few small blemishes (red, slightly raised): ~6 mm cells, 1.5 % lit, face only
    bv = node(nt, 'ShaderNodeTexVoronoi'); bv.inputs['Scale'].default_value = 150; nt.links.new(OB, bv.inputs['Vector'])
    bl = M(nt, 'MULTIPLY', M(nt, 'GREATER_THAN', SEP(nt, bv.outputs['Color'])[1], 0.985), MR(nt, bv.outputs['Distance'], 0.05, 0.22, 1.0, 0.0, 'SMOOTHSTEP'))
    bl = M(nt, 'MULTIPLY', bl, F)
    c = MIXC(nt, M(nt, 'MULTIPLY', bl, 0.55), c, (0.86, 0.52, 0.48, 1), 'MULTIPLY')
    # 4 under-eye darkness / socket shadow (cool brown), lips: patchy colour
    c = MIXC(nt, M(nt, 'MULTIPLY', ATTR(nt, 'kw_ued'), float(E('BF_UED', '0.55'))), c, (0.80, 0.70, 0.72, 1), 'MULTIPLY')
    ln = node(nt, 'ShaderNodeTexNoise'); ln.inputs['Scale'].default_value = 260; ln.inputs['Detail'].default_value = 3; nt.links.new(OB, ln.inputs['Vector'])
    LIP = ATTR(nt, 'kw_lip')
    c = MIXC(nt, M(nt, 'MULTIPLY', LIP, MR(nt, ln.outputs['Fac'], 0.35, 0.65, 0.0, 0.6)), c, (0.88, 0.80, 0.80, 1), 'MULTIPLY')
    # 5 scalp under the hair: root shadow + stubble dots (visible at the parting / hairline)
    sv = node(nt, 'ShaderNodeTexVoronoi'); sv.inputs['Scale'].default_value = 1500; nt.links.new(OB, sv.inputs['Vector'])
    stub = MR(nt, sv.outputs['Distance'], 0.05, 0.25, 1.0, 0.0, 'SMOOTHSTEP')
    SC_ = ATTR(nt, 'kw_scalp')
    c = MIXC(nt, M(nt, 'MULTIPLY', SC_, 0.45), c, (0.62, 0.55, 0.52, 1), 'MULTIPLY')
    c = MIXC(nt, M(nt, 'MULTIPLY', SC_, M(nt, 'MULTIPLY', stub, 0.7)), c, (0.16, 0.11, 0.08, 1))
    put(nt, b.inputs['Base Color'], c)
    # roughness break-up (face): pore-scale + patch-scale noise, lips a little wetter in patches
    rn = node(nt, 'ShaderNodeTexNoise'); rn.inputs['Scale'].default_value = 900; rn.inputs['Detail'].default_value = 4; nt.links.new(OB, rn.inputs['Vector'])
    rp = node(nt, 'ShaderNodeTexNoise'); rp.inputs['Scale'].default_value = 45; rp.inputs['Detail'].default_value = 2; nt.links.new(OB, rp.inputs['Vector'])
    fac = M(nt, 'MULTIPLY', MR(nt, rn.outputs['Fac'], 0.3, 0.7, 0.78, 1.25), MR(nt, rp.outputs['Fac'], 0.3, 0.7, 0.9, 1.1))
    r = src(b.inputs['Roughness'])
    put(nt, b.inputs['Roughness'], M(nt, 'ADD', r, M(nt, 'MULTIPLY', F, M(nt, 'SUBTRACT', M(nt, 'MULTIPLY', r, fac), r))))
    # micro-normal: pores (~0.45 mm pits) + fine grain, face strength x2 of v2; lip vertical lines; blemish bumps
    pv = node(nt, 'ShaderNodeTexVoronoi', feature='SMOOTH_F1'); pv.inputs['Scale'].default_value = 2200; pv.inputs['Smoothness'].default_value = 0.4
    nt.links.new(OB, pv.inputs['Vector'])
    pits = MR(nt, pv.outputs['Distance'], 0.0, 0.35, 0.0, 1.0, 'SMOOTHSTEP')
    gr = node(nt, 'ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 5200; gr.inputs['Detail'].default_value = 2; nt.links.new(OB, gr.inputs['Vector'])
    x, y, z = SEP(nt, OB)
    lw = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X'); lw.inputs['Scale'].default_value = 900
    lw.inputs['Distortion'].default_value = 6; lw.inputs['Detail'].default_value = 2; nt.links.new(OB, lw.inputs['Vector'])
    lines = M(nt, 'MULTIPLY', M(nt, 'POWER', lw.outputs['Fac'], 6.0), LIP)
    h = M(nt, 'ADD', M(nt, 'MULTIPLY', pits, 1.0), M(nt, 'MULTIPLY', gr.outputs['Fac'], 0.4))
    h = M(nt, 'SUBTRACT', M(nt, 'MULTIPLY', h, M(nt, 'MULTIPLY', F, M(nt, 'SUBTRACT', 1.0, LIP))), M(nt, 'MULTIPLY', lines, 1.2))
    h = M(nt, 'ADD', h, M(nt, 'MULTIPLY', bl, 2.0))
    bump_after(nt, b, h, float(E('BF_PORE', '0.8')), 0.0003)
    log('v3 skin: tone mottling, freckles, blemishes, under-eye, lips, scalp, roughness break-up, pores x2')


def shade3(nt, r, g, b_):
    n = node(nt, 'ShaderNodeCombineColor'); put(nt, n.inputs[0], r); put(nt, n.inputs[1], g); put(nt, n.inputs[2], b_); return n.outputs[0]


def v3_eyes():
    # sclera: less bright, faint veins, pink towards the corners; lids slightly relaxed (calm face) to stop the stare
    E_ = EYES; P = np.array([v.co for v in E_.data.vertices]); n = len(P)
    ang = np.zeros(n)
    for sx in (1, -1):
        sel = np.sign(P[:, 0]) == sx
        c = P[sel].mean(0); d = P[sel] - c; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        fw = np.array([0, -1.0, 0]); ang[sel] = np.degrees(np.arccos(np.clip(d @ fw, -1, 1)))
    rim = smooth01((ang - 28) / 30)
    set_attr(E_, 'kw_erim', rim)
    m = bpy.data.materials['.HG_Eyes_Inner']; nt = m.node_tree; b = principled(m)
    inv = next(nn for nn in nt.nodes if nn.type == 'INVERT')                    # sclera factor (inverted iris mask)
    scl = inv.outputs['Color']
    sf = SEP(nt, scl)[0]
    col = src(b.inputs['Base Color'])
    c = MIXC(nt, sf, col, MIXC(nt, 1.0, col, (0.86, 0.83, 0.80, 1), 'MULTIPLY'))
    RIM = ATTR(nt, 'kw_erim')
    tc = node(nt, 'ShaderNodeTexCoord')
    vv = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); vv.inputs['Scale'].default_value = 260
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90; nz.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mp = MIXC(nt, 0.35, tc.outputs['Object'], nz.outputs['Color'], 'LINEAR_LIGHT'); nt.links.new(mp, vv.inputs['Vector'])
    vein = MR(nt, vv.outputs['Distance'], 0.0, 0.035, 1.0, 0.0, 'SMOOTHSTEP')
    vf = M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', vein, sf), M(nt, 'ADD', M(nt, 'MULTIPLY', RIM, 0.55), 0.08))
    c = MIXC(nt, M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', RIM, sf), 0.45), c, (0.92, 0.66, 0.62, 1), 'MULTIPLY')
    c = MIXC(nt, vf, c, (0.62, 0.22, 0.20, 1))
    put(nt, b.inputs['Base Color'], c)
    log('v3 eyes: sclera x0.83, veins, pink rim, calm lids 0.12-0.14')


def v3_hair():
    hh = bpy.data.materials['.HG_Hair_Head']; g = next(n for n in hh.node_tree.nodes if n.type == 'GROUP')
    g.inputs['Lightness'].default_value = float(E('BF_HAIRL', '0.45')); g.inputs['Redness'].default_value = float(E('BF_HAIRR', '0.75')); g.inputs['Roughness'].default_value = float(E('BF_HAIRRO', '0.33'))
    he = bpy.data.materials['.HG_Hair_Eye']; ge = next(n for n in he.node_tree.nodes if n.type == 'GROUP')
    ge.inputs['Lightness'].default_value = float(E('BF_BROWL', '0.6')); ge.inputs['Redness'].default_value = float(E('BF_BROWR', '0.7'))
    for mat in (hh, he):
        gg = next(n for n in mat.node_tree.nodes if n.type == 'GROUP')
        for h in [n for n in gg.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfHairPrincipled']:
            if 'Random Color' in h.inputs: h.inputs['Random Color'].default_value = float(E('BF_HAIRRC', '0.18'))
            if 'Random Roughness' in h.inputs: h.inputs['Random Roughness'].default_value = 0.25
    kx = float(E('BF_HAIRX', '1.5'))
    for ps in BODY.particle_systems:
        s = ps.settings; nm = ps.name
        if nm.startswith('hair_short_fade'):
            s.rendered_child_count = int(480 * kx); s.root_radius = 0.0036; s.tip_radius = 0.0007; s.shape = -0.25
            s.clump_factor = 0.05; s.roughness_1 = 0.0018; s.roughness_1_size = 1.0
            s.roughness_2 = 0.03; s.roughness_2_threshold = 0.95; s.roughness_endpoint = 0.003
        elif nm.startswith('hair_parted_side'):
            s.rendered_child_count = int(320 * kx); s.root_radius = 0.0036; s.tip_radius = 0.0007; s.shape = -0.25
            s.clump_factor = 0.08; s.roughness_1 = 0.0025; s.roughness_1_size = 1.0
            s.roughness_2 = 0.035; s.roughness_2_threshold = 0.95; s.roughness_endpoint = 0.004
        elif nm.startswith('Eyebrows'):
            s.rendered_child_count = int(E('BF_BROWC', '30')); s.root_radius = 0.0030; s.tip_radius = 0.0004; s.clump_factor = 0.0
            s.roughness_endpoint = 0.001; s.roughness_2 = 0.0
        else: continue
        if not nm.startswith('Eyebrows') and E('BF_CLN', '0.25'):   # v3.1 textured cut: clump noise + kink, fewer children
            s.clump_factor = float(E('BF_CLUMP', '0.15')); s.clump_shape = float(E('BF_CLSHAPE', '-0.2'))
            s.use_clump_noise = True; s.clump_noise_size = float(E('BF_CLN', '0.25'))
            s.roughness_1 = float(E('BF_R1', '0.004')); s.roughness_endpoint = float(E('BF_RE', '0.006'))
            if E('BF_KINK', ''): s.kink = 'WAVE'; s.kink_amplitude = float(E('BF_KINK', '0.004')); s.kink_frequency = 6.0; s.kink_shape = 0.0
            s.root_radius = float(E('BF_HROOT', str(s.root_radius))); s.tip_radius = float(E('BF_HTIP', str(s.tip_radius)))
        log('v3 hair', nm, s.count, 'x', s.rendered_child_count, 'r', s.root_radius, s.tip_radius)


def v3_jeans():
    # relaxed straight fit (shape key), mid-indigo wash with whiskers/fades, stronger twill, copper rivets, gold stitching
    me = JEANS.data; kb = me.shape_keys.key_blocks
    base = kb[0]; n = len(me.vertices)
    B = np.empty(3 * n, dtype=np.float32); base.data.foreach_get('co', B); B = B.reshape(-1, 3)
    Mw = np.array(JEANS.matrix_world); W = B @ Mw[:3, :3].T + Mw[:3, 3]
    crotch = max(float(bw('thigh.L')[2]) - 0.11, float(W[:, 2].min()) + 0.3)
    kz = float(bw('shin.L')[2]); az = float(W[:, 2].min())
    S_ = np.ones(n); C_ = np.zeros((n, 3)); bands = np.arange(az - 0.005, crotch + 0.02, 0.02)
    log('jeans: crotch z', round(crotch, 3), 'knee z', round(kz, 3), 'hem z', round(az, 3))
    rad_log = []
    for sx in (1, -1):
        leg = (np.sign(W[:, 0]) == sx) & (W[:, 2] < crotch + 0.02)
        for z0 in bands:
            sel = leg & (W[:, 2] >= z0) & (W[:, 2] < z0 + 0.02)
            if sel.sum() < 6: continue
            c = W[sel].mean(0); rm = np.linalg.norm((W[sel] - c)[:, :2], axis=1).mean()
            zc = z0 + 0.01
            if zc < kz: tgt = 0.060 + (0.066 - 0.060) * (zc - az) / max(kz - az, 1e-3)    # straight leg: hem ~38 cm, knee ~41 cm round
            else: tgt = rm + 0.006
            ease = 0.006 + 0.002 * (zc < kz)
            s = max(1.0 + ease / rm, tgt / rm)
            top = smooth01((crotch - zc) / 0.06)                                     # no change at the crotch / seat
            S_[sel] = 1.0 + (s - 1.0) * top; C_[sel] = c
            if sx == 1: rad_log.append((round(zc, 2), round(rm * 100, 1), round(rm * s * 100, 1)))
    log('jeans L radius cm (z, before, after):', rad_log[::4])
    off = np.zeros((n, 3)); m3 = S_ != 1.0
    d = W - C_; d[:, 2] = 0
    off[m3] = d[m3] * (S_[m3, None] - 1.0)
    # hem stacking: soft radial ripples in the bottom 11 cm
    ang = np.arctan2(d[:, 1], d[:, 0])
    hm = smooth01(1 - (W[:, 2] - az) / 0.11) * m3
    rip = 0.0035 * np.sin((W[:, 2] - az) * 2 * math.pi / 0.032 + 1.7 * np.sin(ang * 2 + W[:, 0] * 40)) * hm
    rn = d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9)
    off += rn * rip[:, None]
    inv = np.linalg.inv(Mw[:3, :3])
    k = JEANS.shape_key_add(name='kw_v3_relax', from_mix=False)
    K = np.empty(3 * n, dtype=np.float32); k.data.foreach_get('co', K)
    k.data.foreach_set('co', (K.reshape(-1, 3) + off @ inv.T).astype(np.float32).reshape(-1)); k.value = 1.0
    # whiskers + fades as vertex attributes
    fade = np.zeros(n); wh = np.zeros(n)
    yfront = W[:, 1] < C_[:, 1] - 0.01
    for sx in (1, -1):
        leg = (np.sign(W[:, 0]) == sx)
        th = leg & yfront & (W[:, 2] > kz + 0.06) & (W[:, 2] < crotch)
        fade[th] = np.maximum(fade[th], 0.7 * smooth01(1 - np.abs(np.abs(W[th, 0]) - 0.09) / 0.05))
        kn = leg & yfront & (np.abs(W[:, 2] - kz) < 0.07)
        fade[kn] = np.maximum(fade[kn], 0.8 * smooth01(1 - np.abs(W[kn, 2] - kz) / 0.07))
    seat = (W[:, 1] > 0.02) & (W[:, 2] > crotch - 0.05)
    fade[seat] = np.maximum(fade[seat], 0.5)
    wz = (W[:, 2] - (crotch + 0.01)); wx = np.abs(W[:, 0])
    whm = yfront & (wz < 0.04) & (wz > -0.13) & (wx > 0.015) & (wx < 0.16)
    wh[whm] = smooth01(1 - np.abs(wz[whm] + 0.035) / 0.08)
    set_attr(JEANS, 'kw_fade', fade); set_attr(JEANS, 'kw_wh', wh)
    m = JEANS.material_slots[0].material; nt = m.node_tree; b = principled(m)
    g = next(nn for nn in nt.nodes if nn.type == 'GROUP' and 'Main Color_C0' in nn.inputs)
    g.inputs['Main Color_C0'].default_value = tuple(float(v) for v in E('BF_DENIM', '0.045,0.085,0.21').split(',')) + (1.0,)
    g.inputs['Stitches'].default_value = (0.62, 0.40, 0.16, 1); g.inputs['Buttons'].default_value = (0.42, 0.25, 0.13, 1)
    g.inputs['Wear Amount'].default_value = 0.55; g.inputs['Normal Strength'].default_value = 2.2
    for bn in nt.nodes:
        if bn.type == 'BUMP' and abs(bn.inputs['Strength'].default_value - 0.35) < 1e-3: bn.inputs['Strength'].default_value = 0.65
    tc = node(nt, 'ShaderNodeTexCoord'); OB = tc.outputs['Object']
    x, y, z = SEP(nt, OB)
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 30; nz.inputs['Detail'].default_value = 3; nt.links.new(OB, nz.inputs['Vector'])
    # whiskers: thin bands that fan out from the crotch, broken by noise
    a_ = M(nt, 'ARCTAN2', M(nt, 'SUBTRACT', z, crotch + 0.02), M(nt, 'ABSOLUTE', x))
    st = M(nt, 'POWER', M(nt, 'ADD', M(nt, 'MULTIPLY', M(nt, 'SINE', M(nt, 'ADD', M(nt, 'MULTIPLY', a_, 26.0), M(nt, 'MULTIPLY', nz.outputs['Fac'], 3.0))), 0.5), 0.5), 6.0)
    wf = M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', st, ATTR(nt, 'kw_wh')), 0.55)
    fd = M(nt, 'MULTIPLY', ATTR(nt, 'kw_fade'), MR(nt, nz.outputs['Fac'], 0.3, 0.7, 0.25, 0.6))
    col = src(b.inputs['Base Color'])
    c = MIXC(nt, fd, col, MIXC(nt, 1.0, col, (1.6, 1.6, 1.5, 1), 'MULTIPLY'))
    c = MIXC(nt, wf, c, MIXC(nt, 1.0, c, (2.1, 2.1, 1.9, 1), 'MULTIPLY'))
    dk = tuple(float(v) for v in E('BF_DENIMX', '0.40,0.44,0.56').split(',')) + (1.0,)
    c = MIXC(nt, 1.0, c, dk, 'MULTIPLY')   # darker mid-indigo over the HG/texture base
    put(nt, b.inputs['Base Color'], c)
    log('v3 jeans: straight fit shape key, indigo', g.inputs['Main Color_C0'].default_value[:3], 'whiskers, fades, twill 0.65')


v3_face_maps(); v3_skin(); v3_eyes(); v3_hair()
if JEANS is not None: v3_jeans()
BODY['kw_v3'] = 1
