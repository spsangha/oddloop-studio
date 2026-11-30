"""Kinda Wild Films - real-face layer for the Human Generator cast (KW_HEADS=humgen).  OFF by default.

    KW_REAL_FACE=1    turn the layer on (skin + capture playback + lid follows gaze)
    KW_FACECAP=0      keep the skin layer but switch every captured face off (hand-set kit acting only)
    KW_RF_PORES=0.8   scale the pore strength (all people); KW_RF_NG=1.5 force the normal gain

Use from an episode or the kit (one call, before ep.run()):
    import real_face; real_face.install(ep)
    real_face.play_capture(ben, 'yawn', start_frame=48)            # data: loop/kw/facecap/<name>.json

What it does (kindawild/face_capture/APPLY.md sections 2, 3, 7; tested on Ben + Maya):
- apply_skin(G): on the HG '.Human' material, in memory only (the cast .blend is never saved):
    normal / bump gain (by the real size of the skin normal map: 1K x2.0, 2K x1.5, 4K x1.0), procedural pores in rest space
    (Generated x rest size: they stay on the skin under the armature), roughness zones (forehead + nose shinier, cheeks
    matte) + low-frequency sheen breakup, wet lips and a wet lower-lid line / inner corner (eye centre from the evaluated
    eye mesh in the head-bone frame).  The cast v1.1 pore bump is muted while this layer is on (no double pores).
    No Random Walk SSS (APPLY.md 7: +28 % per frame for a barely visible gain).
- play_capture(): plays a cleaned capture on top of the kit expression: eased in / out over `ease` frames, clamped to
    heads_hg.KEY_MAX; while the kit is speaking ('talk' / x_gap) the mouth stays on the kit lip-sync (upper face + head only).
- lid follows gaze: eyeLookDown/Up body keys follow the eyeball pitch in the head frame (upper lid rides on the iris).
"""
import os, json, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'facecap')


def on():
    if os.environ.get('KW_REAL_FACE', '') in ('0', '1'): return os.environ['KW_REAL_FACE'] == '1'
    import kwreal; return kwreal.on('face')          # KW_REAL=1 / KW_REAL=face (default off)
def cap_on(): return on() and os.environ.get('KW_FACECAP', '1') != '0'


# ---------------- parameters (APPLY.md section 7) ----------------
NORMAL_GAIN = {1024: 2.0, 2048: 1.5, 4096: 1.0}           # by the skin normal map's real size (cast v1.0-v1.2 = 1024 packed)
PORES = {1024: 0.9, 2048: 0.7, 4096: 0.45}                # pore bump strength (true-res maps already carry pores)
PORE_SCALE, PORE_DIST = 700.0, 0.00035                    # Voronoi cells per metre (~1.4 mm), bump distance (m)
SEX_PORE = {'m': 1.0, 'f': 0.55}                          # women: finer-looking skin (Maya at 0.7 read bumpy on the forehead)
SEX_ZONE = {'m': (0.72, 1.12, (0.75, 1.25)), 'f': (1.0, 1.1, (0.9, 1.1))}   # (forehead+nose, cheeks, sheen range) roughness x
SEX_NG = {'m': 1.0, 'f': 0.62}                            # x NORMAL_GAIN (Maya's forehead rippled at x2.0)
FOREHEAD_CUT = {'m': 0.7, 'f': 1.0}                      # share of the pore bump AND the extra normal gain removed on the forehead
                                                          # (Maya's forehead highlight went wavy; Ben slightly)
ROUGH_FLOOR = 0.26                                        # never glossier than this (Maya's forehead went oily at 0.72 x HG)
AGE_PORE = {'young': 1.0, 'middle': 1.1, 'old': 1.2}
WET_COAT, WET_COAT_ROUGH, WET_ROUGH_CUT = 0.8, 0.06, 0.6
LIP_WET = 0.6                                             # lip share of the wet coat
EYE_LINE = (0.72, 0.97)                                   # shader keeps only the top of the lid-line attribute (sharp line)
GAZE = dict(down=0.8, up=0.5, deg=25.0)                   # lid-follow: key per 25 deg of eyeball pitch
HEAD_CLAMP = (15.0, 25.0, 10.0)
MOUTH = lambda k: k.startswith(('jaw', 'mouth')) or k == 'cheekPuff'

# test hook: switch(person_name, frame) -> True / False / 'mask' (None = on).  Production never sets it.
switch = None
_people = {}        # name -> Actor role (gender / age) from install(ep)
_cues = {}          # name -> [(clip, start_frame, opts)]
_state = {}         # name -> per-graft state


def _sm(x, a, b):
    s = np.clip((x - a) / (b - a), 0, 1); return s * s * (3 - 2 * s)


def _frame():
    import bpy
    return bpy.context.scene.frame_current


def _mode(name):
    if switch is None: return True
    return switch(name, _frame())


# ---------------- skin ----------------
def _eval_co(o):
    """world positions of the deformed mesh with every non-armature modifier off (index = data index)"""
    import bpy
    off = [m for m in o.modifiers if m.type != 'ARMATURE' and m.show_viewport]
    for m in off: m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg); me = ev.to_mesh()
    n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    W = np.array(ev.matrix_world); ev.to_mesh_clear()
    for m in off: m.show_viewport = True
    return co @ W[:3, :3].T + W[:3, 3], n == len(o.data.vertices)


def _head_frame(G, ew):
    R = G.rig.matrix_world; hb = G.rig.pose.bones.get('head') or G.rig.pose.bones.get('spine.006')
    M = np.array(R @ hb.matrix) if hb is not None else np.eye(4)
    mid = ew.mean(0); side = M[:3, 0] / np.linalg.norm(M[:3, 0]); up = M[:3, 1] / np.linalg.norm(M[:3, 1])
    fwd = np.cross(side, up); fwd /= np.linalg.norm(fwd)
    if np.dot(mid - M[:3, 3], fwd) < 0: fwd = -fwd
    return mid, side, up, fwd


def masks(G):
    """per-vertex attributes on HG_Body: kw_rf_lips, kw_rf_eye (lower-lid line + inner corners), kw_rf_tzone"""
    body = G.body; me = body.data; kb = me.shape_keys.key_blocks if me.shape_keys else None; n = len(me.vertices)
    cw, ok_b = _eval_co(body)
    eyes = next((o for o in G.meshes if o.name.startswith('HG_Eyes')), None)
    lips = np.zeros(n); lid = np.zeros(n); corner = np.zeros(n); tz = np.zeros(n); fh = np.zeros(n)
    if kb is not None:
        b0 = np.empty(n * 3); kb[0].data.foreach_get('co', b0); b0 = b0.reshape(-1, 3); dl = np.zeros(n)
        for k in ('mouthRollLower', 'mouthRollUpper'):
            if kb.get(k) is None: continue
            a = np.empty(n * 3); kb[k].data.foreach_get('co', a); dl += np.linalg.norm(a.reshape(-1, 3) - b0, axis=1)
        if dl.max() > 0: lips = _sm(dl / dl.max(), 0.5, 0.85)
    if eyes is not None and ok_b:
        ew, _ = _eval_co(eyes)
        mid, sx, up, fw = _head_frame(G, ew)
        L = lambda P: np.stack([(P - mid) @ sx, (P - mid) @ up, (P - mid) @ fw], 1)
        cl, el = L(cw), L(ew)
        try:     # eye material per side (iris colour check)
            pm = np.array([pl.material_index for pl in eyes.data.polygons]); pc = np.array([el[list(pl.vertices)].mean(0)[0] for pl in eyes.data.polygons])
            for sg in (-1, 1):
                ids, cnt = np.unique(pm[pc * sg > 0], return_counts=True)
                print(f'Saved KWRF eyemat {G.p.name} side {sg}', [(eyes.material_slots[k].material.name if eyes.material_slots[k].material else None, int(c_)) for k, c_ in zip(ids, cnt)], flush=True)
        except Exception as e_: print('Saved KWRF eyemat skipped', repr(e_), flush=True)
        for sgn in (-1, 1):
            E = el[(el[:, 0] * sgn) > 0]
            if len(E) < 10: continue
            c = np.median(E, 0); r = float(np.percentile(np.linalg.norm(E - c, axis=1), 60))
            d = np.linalg.norm(cl - c, axis=1) - r
            front = cl[:, 2] > c[2] - 0.2 * r
            near = (d > -0.002) & (d < 0.0015) & front & (np.abs(cl[:, 0] - c[0]) < 1.3 * r) & (np.abs(cl[:, 1] - c[1]) < 1.2 * r)
            low = cl[:, 1] < c[1] - 0.25 * r
            lid = np.maximum(lid, (1 - _sm(d, 0.0, 0.0007)) * near * low)
            med = (np.abs(cl[:, 0]) < np.abs(c[0]) - 0.6 * r) & (np.abs(cl[:, 0]) > np.abs(c[0]) - 1.15 * r) & (np.abs(cl[:, 1] - c[1]) < 0.35 * r)
            corner = np.maximum(corner, (1 - _sm(d, 0.0002, 0.0010)) * near * med)
        ey = float(np.median(el[:, 1])); ex = float(np.abs(el[:, 0]).max())
        fr = cl[:, 2] > -0.02
        forehead = _sm(cl[:, 1], ey + 0.022, ey + 0.035) * (1 - _sm(cl[:, 1], ey + 0.075, ey + 0.09)) * (1 - _sm(np.abs(cl[:, 0]), ex * 0.9, ex * 1.2))
        nose = (1 - _sm(np.abs(cl[:, 0]), 0.010, 0.018)) * _sm(cl[:, 1], ey - 0.055, ey - 0.045) * (1 - _sm(cl[:, 1], ey + 0.005, ey + 0.02))
        tz = np.clip(np.maximum(forehead, nose) * fr, 0, 1)
        fh = np.clip(_sm(cl[:, 1], ey + 0.015, ey + 0.03) * (1 - _sm(np.abs(cl[:, 0]), ex * 1.1, ex * 1.5)) * fr, 0, 1)   # whole forehead (wide)
    for nm, v in (('kw_rf_lips', lips), ('kw_rf_eye', np.maximum(lid, corner)), ('kw_rf_tzone', tz), ('kw_rf_fh', fh)):
        at = me.attributes.get(nm) or me.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.clip(v, 0, 1).astype(np.float32))
    print(f'Saved KWRF masks {G.p.name} eval {ok_b} lips {int((lips > 0.5).sum())} lid {int((lid > 0.5).sum())} '
          f'corner {int((corner > 0.5).sum())} tzone {int((tz > 0.5).sum())} forehead {int((fh > 0.5).sum())}', flush=True)


def _maps(m):
    """real pixel size of the skin normal map + sex from the HG file names (male_/female_skin_norm_*)"""
    size, sex = 1024, None
    def walk(nt):
        nonlocal size, sex
        for nd in nt.nodes:
            if nd.bl_idname == 'ShaderNodeTexImage' and nd.image:
                b = os.path.basename(nd.image.filepath or nd.image.name).lower()
                if 'skin_norm' in b:
                    size = max(nd.image.size[:]) or size; sex = 'f' if b.startswith('female') else 'm'
            elif nd.bl_idname == 'ShaderNodeGroup' and nd.node_tree: walk(nd.node_tree)
    walk(m.node_tree)
    return size, sex


def _tier(tab, size):
    k = min(tab, key=lambda s: abs(math.log2(max(size, 256) / s))); return tab[k]


def apply_skin(G, role=None):
    """build the real-face skin nodes on this person's '.Human' material (values start OFF; set_skin() switches)"""
    import bpy
    role = role or _people.get(G.p.name, {})
    mat = next((s.material for s in G.body.material_slots if s.material and s.material.name.startswith('.Human')), None)
    if mat is None or not mat.use_nodes: print('Saved KWRF no .Human on', G.p.name, flush=True); return None
    nt = mat.node_tree; N, Lk = nt.nodes, nt.links
    b = next((n for n in N if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    if b is None: return None
    if 'kw_rf_K' in N: return _state.get(G.p.name, {}).get('skin')
    masks(G)
    size, sex = _maps(mat)
    sex = {'male': 'm', 'female': 'f'}.get(role.get('gender'), role.get('gender')) or sex or 'm'
    ng = float(os.environ.get('KW_RF_NG', 0) or max(1.0, _tier(NORMAL_GAIN, size) * SEX_NG.get(sex, 1.0)))
    pore = _tier(PORES, size) * SEX_PORE.get(sex, 1.0) * AGE_PORE.get(role.get('age', 'young'), 1.0) * float(os.environ.get('KW_RF_PORES', 1.0))
    ins = b.inputs
    st = dict(b=b, nt=nt, norm=[], v11=[], ng=ng, pore=pore, zone=SEX_ZONE.get(sex, SEX_ZONE['m']), fcut=FOREHEAD_CUT.get(sex, 0.7))

    def coll(t):
        for nd in t.nodes:
            if nd.bl_idname in ('ShaderNodeNormalMap', 'ShaderNodeBump') and not nd.inputs['Strength'].is_linked:
                st['norm'].append((nd, nd.inputs['Strength'].default_value))
            elif nd.bl_idname == 'ShaderNodeGroup' and nd.node_tree: coll(nd.node_tree)
    coll(nt)
    st['top'] = [(nd, v) for nd, v in st['norm'] if nd.bl_idname == 'ShaderNodeNormalMap' and nd.id_data == nt]
    st['norm'] = [(nd, v) for nd, v in st['norm'] if (nd, v) not in st['top']]
    # cast v1.1 pore bump (Voronoi -> Bump, strength from a mask x PORE) -> muted while on
    for bp in [n for n in N if n.bl_idname == 'ShaderNodeBump' and n.inputs['Strength'].is_linked]:
        src = bp.inputs['Strength'].links[0].from_node
        if (src.bl_idname == 'ShaderNodeMath' and not src.inputs[1].is_linked and src.inputs[0].is_linked
                and src.inputs[0].links[0].from_node.bl_idname == 'ShaderNodeSeparateColor'):
            st['v11'].append((src, src.inputs[1].default_value))
    attr = lambda nm: (lambda a: (setattr(a, 'attribute_name', nm), setattr(a, 'attribute_type', 'GEOMETRY'), a)[2])(N.new('ShaderNodeAttribute'))
    def math_(op, a=None, b_=None, c=None):
        m = N.new('ShaderNodeMath'); m.operation = op
        for i, v in enumerate((a, b_, c)):
            if v is None: continue
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: Lk.new(v, m.inputs[i])
        return m
    LA, EA, TA, FA = attr('kw_rf_lips'), attr('kw_rf_eye'), attr('kw_rf_tzone'), attr('kw_rf_fh')
    FC = math_('MULTIPLY_ADD', FA.outputs['Fac'], 0.0, 1.0)             # 1 - cut * forehead (set in set_skin)
    st['FC'] = FC; st['NMG'] = []
    for nd, v in st['top']:                                              # strength = v * (1 + (gain - 1) * FC)
        g1 = math_('MULTIPLY_ADD', FC.outputs[0], 0.0, 1.0); g2 = math_('MULTIPLY', g1.outputs[0], v)
        Lk.new(g2.outputs[0], nd.inputs['Strength']); st['NMG'].append((g1, v))
    EM = N.new('ShaderNodeMapRange'); EM.inputs['From Min'].default_value, EM.inputs['From Max'].default_value = EYE_LINE
    Lk.new(EA.outputs['Fac'], EM.inputs['Value'])
    WL = math_('MULTIPLY', LA.outputs['Fac'], LIP_WET)
    WX = math_('MAXIMUM', WL.outputs[0], EM.outputs[0])
    K = math_('MULTIPLY', WX.outputs[0], 0.0); K.name = 'kw_rf_K'
    if not ins['Coat Weight'].is_linked:
        CW = math_('MULTIPLY', K.outputs[0], WET_COAT); Lk.new(CW.outputs[0], ins['Coat Weight'])
    st['coat0'] = (ins['Coat Roughness'].default_value, ins['Coat IOR'].default_value)
    R1 = math_('MULTIPLY_ADD', K.outputs[0], -WET_ROUGH_CUT, 1.0)
    ZT = math_('MULTIPLY_ADD', TA.outputs['Fac'], 0.0, 1.0)
    rin = ins['Roughness']
    R2 = math_('MULTIPLY', rin.links[0].from_socket if rin.is_linked else rin.default_value, R1.outputs[0])
    R3 = math_('MULTIPLY', R2.outputs[0], ZT.outputs[0])
    # rest-space coordinates in metres (Generated x rest bounding box)
    co = np.empty(len(G.body.data.vertices) * 3); G.body.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    TC = N.new('ShaderNodeTexCoord'); VM = N.new('ShaderNodeVectorMath'); VM.operation = 'MULTIPLY'
    VM.inputs[1].default_value = tuple(float(x) for x in (co.max(0) - co.min(0))); Lk.new(TC.outputs['Generated'], VM.inputs[0])
    NZ = N.new('ShaderNodeTexNoise'); NZ.inputs['Scale'].default_value = 40.0; NZ.inputs['Detail'].default_value = 3.0; Lk.new(VM.outputs[0], NZ.inputs['Vector'])
    RN = N.new('ShaderNodeMapRange'); RN.inputs['From Min'].default_value = 0.35; RN.inputs['From Max'].default_value = 0.65
    RN.inputs['To Min'].default_value = RN.inputs['To Max'].default_value = 1.0; Lk.new(NZ.outputs['Fac'], RN.inputs['Value'])
    R4 = math_('MULTIPLY', R3.outputs[0], RN.outputs[0])
    FL = math_('MAXIMUM', R4.outputs[0], 0.0); Lk.new(FL.outputs[0], rin)
    VO = N.new('ShaderNodeTexVoronoi'); VO.feature = 'SMOOTH_F1'; VO.inputs['Scale'].default_value = PORE_SCALE; VO.inputs['Randomness'].default_value = 1.0
    Lk.new(VM.outputs[0], VO.inputs['Vector'])
    PB = N.new('ShaderNodeBump'); PB.inputs['Distance'].default_value = PORE_DIST
    PS = math_('MULTIPLY', FC.outputs[0], 0.0); Lk.new(PS.outputs[0], PB.inputs['Strength']); st['PS'] = PS
    Lk.new(VO.outputs['Distance'], PB.inputs['Height'])
    nin = ins['Normal']
    if nin.is_linked: Lk.new(nin.links[0].from_socket, PB.inputs['Normal'])
    Lk.new(PB.outputs['Normal'], nin)
    st.update(K=K, ZT=ZT, PB=PB, RN=RN, WX=WX, FL=FL, on=None)
    print(f'Saved KWRF skin {G.p.name} mat {mat.name} normal map {size}px sex {sex} age {role.get("age")} gain {ng} pores {pore:.2f} '
          f'zone {st["zone"]} normal nodes {[(n.name, round(v, 2)) for n, v in st["norm"]]} v11 pore nodes {len(st["v11"])}', flush=True)
    return st


def set_skin(st, mode):
    """mode: False (kit as is) / True (real face) / 'mask' (debug: wet mask as white emission)"""
    if st is None or st['on'] == mode: return
    on_ = bool(mode); ins = st['b'].inputs; nt = st['nt']
    for nd, v in st['norm']: nd.inputs['Strength'].default_value = min(v * st['ng'], 3.0) if on_ else v
    for nd, v in st['v11']: nd.inputs[1].default_value = 0.0 if on_ else v
    st['K'].inputs[1].default_value = 1.0 if on_ else 0.0
    ins['Coat Roughness'].default_value, ins['Coat IOR'].default_value = (WET_COAT_ROUGH, 1.33) if on_ else st['coat0']
    tzr, chr_, sheen = st['zone']
    st['ZT'].inputs[1].default_value = (tzr - chr_) if on_ else 0.0; st['ZT'].inputs[2].default_value = chr_ if on_ else 1.0
    st['FL'].inputs[1].default_value = ROUGH_FLOOR if on_ else 0.0
    st['PS'].inputs[1].default_value = st['pore'] if on_ else 0.0
    st['FC'].inputs[1].default_value = -st['fcut'] if on_ else 0.0
    for g1, v in st['NMG']: g1.inputs[1].default_value = (min(v * st['ng'], 3.0) / max(v, 1e-3) - 1.0) if on_ else 0.0
    st['RN'].inputs['To Min'].default_value, st['RN'].inputs['To Max'].default_value = sheen if on_ else (1.0, 1.0)
    em = ins['Emission Color']
    if mode == 'mask' and not em.is_linked: nt.links.new(st['WX'].outputs[0], em); ins['Emission Strength'].default_value = 3.0
    elif mode != 'mask' and em.is_linked and em.links[0].from_node is st['WX']: nt.links.remove(em.links[0]); ins['Emission Strength'].default_value = 0.0
    st['on'] = mode


# ---------------- capture playback ----------------
_clips = {}
def clip(name):
    if name not in _clips: _clips[name] = json.load(open(os.path.join(DATA, name + '.json')))
    return _clips[name]


YAWN_LIDS = dict(blink=0.55, squint=0.3, brow=0.35, cheek=0.4, on=(0.6, 0.9))   # at the jaw peak (capture lids stay ~0.2)


def _yawn_rule(c, i, vals):
    """a yawn closes the eyes at the jaw peak: lids 60-80 % closed, brows down, cheeks up (the captured lids stay open)"""
    j = c['keys']['jawOpen']; e = float(_sm(np.array(j[i] / max(max(j), 1e-3)), *YAWN_LIDS['on']))
    for s_ in ('L', 'R'):
        for k, a in ((f'eyeBlink_{s_}', 'blink'), (f'eyeSquint_{s_}', 'squint'), (f'browDown_{s_}', 'brow'), (f'cheekSquint_{s_}', 'cheek')):
            vals[k] = max(vals.get(k, 0.0), YAWN_LIDS[a] * e)


RULES = {'yawn': _yawn_rule}


def play_capture(person, name, start_frame, gain=1.0, jaw_gain=1.0, head_gain=1.0, ease=7, mouth=None, upper=True):
    """queue a captured face on `person` (kit Actor or name) from `start_frame` (scene frame).
    gain / jaw_gain / head_gain multiply the cleaned curves (already tuned on Ben); clamps = heads_hg.KEY_MAX.
    mouth=None: mouth follows the capture except while the kit speaks; True: always; False: never (upper face + head).
    No-op unless KW_REAL_FACE=1; KW_FACECAP=0 turns it off."""
    nm = getattr(person, 'name', person)
    c = clip(name)
    _cues.setdefault(nm, []).append((name, int(start_frame), dict(gain=gain, jaw_gain=jaw_gain, head_gain=head_gain, ease=max(1, int(ease)),
                                                                    mouth=mouth, upper=upper)))
    return c['n']


def _cue(nm, f):
    for name, f0, o in _cues.get(nm, ()):
        c = clip(name); i = f - f0
        if 0 <= i < c['n']:
            e = o['ease']; w = float(_sm(np.array(i / e), 0, 1) * _sm(np.array((c['n'] - 1 - i) / e), 0, 1))
            return c, i, w, o
    return None


def _capture(G, exprs, st):
    import heads_hg as H
    tch = st.setdefault('touched', set())
    for kb in G.keys:                    # keys the kit does not reset itself (not in ARK) go back to 0 before each frame
        for k in tch:
            b = kb.get(k)
            if b is not None and k not in H.ARK_NAMES and b.value != 0.0: b.value = 0.0
    cu = _cue(G.p.name, _frame())
    if cu is None: return
    c, i, w, o = cu
    speaking = exprs.get('talk', 0) > 0.05 or exprs.get('x_gap', 0) > 0
    use_mouth = o['mouth'] if o['mouth'] is not None else not speaking
    vals = {k: v[i] for k, v in c['keys'].items()}
    rule = RULES.get(c.get('name'))
    if rule: rule(c, i, vals)
    for kb in G.keys:
        for k, v in vals.items():
            b = kb.get(k)
            if b is None: continue
            if MOUTH(k) and not use_mouth: continue
            if not MOUTH(k) and not o['upper']: continue
            g = o['jaw_gain'] if k == 'jawOpen' else o['gain']
            mx = H.KEY_MAX.get(k, 0.8 if k == 'cheekPuff' else 1.0) if H.V11 else 1.0
            cv = min(mx, v * g); tch.add(k)
            if mx > 1.0 and b.slider_max < mx: b.slider_max = mx
            b.value = (1 - w) * b.value + w * cv
    tg = getattr(G, 'v11_tongue', None)
    if tg is not None and use_mouth:
        jb = next((kb.get('jawOpen') for kb in G.keys if kb.get('jawOpen') is not None), None)
        if jb is not None: tg.value = min(1.0, max(0.0, (jb.value - 0.4) * 0.8))


def _capture_off(G, st):
    import heads_hg as H
    ks = set(st.get('touched', ())) | {f'eyeLook{d}{a}' for d in ('Down', 'Up') for a in ('Left', 'Right')}
    for kb in G.keys:
        for k in ks:
            b = kb.get(k)
            if b is not None and k not in H.ARK_NAMES and b.value != 0.0: b.value = 0.0


def _head(name, bone, deg):
    cu = _cue(name, _frame())
    if cu is None: return deg
    c, i, w, o = cu
    h = c['head'][i]; sh = 0.65 if bone == 'head' else 0.35
    d = [max(-HEAD_CLAMP[j], min(HEAD_CLAMP[j], h[j] * o['head_gain'])) * w * sh for j in range(3)]
    return (deg[0] + d[0], deg[1] + d[1], deg[2] + d[2])


# ---------------- eye life: lid follows gaze ----------------
def _gaze(G, st):
    rig = G.rig; R = rig.matrix_world
    hb = rig.pose.bones.get('head')
    if hb is None: return
    up = np.array((R @ hb.matrix).to_3x3().col[1]); up /= np.linalg.norm(up)
    for s, ap in (('L', 'Left'), ('R', 'Right')):
        eb = rig.pose.bones.get(f'eyeball.{s}')
        if eb is None: continue
        g = np.array((R @ eb.matrix).to_3x3().col[1]); g /= np.linalg.norm(g)
        p = math.degrees(math.asin(max(-1, min(1, float(np.dot(g, up))))))
        p0 = st.setdefault('gaze0', {}).setdefault(s, p)          # rest pitch at first frame = straight ahead
        dp = p - p0
        dn = min(1.0, max(0.0, -dp / GAZE['deg'])) * GAZE['down']; upv = min(1.0, max(0.0, dp / GAZE['deg'])) * GAZE['up']
        for kb in G.keys:
            for k, v in ((f'eyeLookDown{ap}', dn), (f'eyeLookUp{ap}', upv)):
                b = kb.get(k)
                if b is not None and abs(b.value - v) > 1e-4: b.value = v


# ---------------- install (monkey-patch the kit's HG face + head rotation; nothing else changes) ----------------
CORNEA = dict(refl=0.12)    # 30 Nov lead: the blue wall in the cornea turned Maya's brown irises blue (cornea reflectance x refl)


def cornea_fix(G):
    """Cut the cornea's environment reflection, keep the lamp catch light. The cast eyes (HG) have two outer materials:
    .HG_Eyes_Outer_FAST = Mix(Layer Weight, Transparent, Glossy) and .HG_Eyes_Outer_Refraction = Glass BSDF (x2). Every
    Glossy / Anisotropic colour is scaled by CORNEA['refl']; every Glass BSDF becomes Mix(Fresnel, Refraction, Glossy x refl)
    (same colour / roughness / IOR / normal), so the refraction through to the iris is kept and only the mirror part drops.
    A lamp is far brighter than a wall, so at x0.12 the catch light still clips white while the wall / sky tint goes.
    Every cast member; in memory only.  KW_RF_EYE=0 turns it off."""
    if os.environ.get('KW_RF_EYE', '1') == '0': return
    eye = next((o for o in G.meshes if o.name.startswith('HG_Eyes')), None)
    if eye is None: return
    k = CORNEA['refl']; done = []
    for m in eye.data.materials:
        if m is None or not m.name.startswith('.HG_Eyes_Outer') or not m.use_nodes or m.get('kw_rf_cornea'): continue
        nt = m.node_tree; N, Lk = nt.nodes, nt.links.new; n_g = n_x = 0
        for b in [n for n in N if n.type in ('BSDF_GLOSSY', 'BSDF_ANISOTROPIC')]:
            c = b.inputs['Color']
            if c.is_linked:
                mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
                si_ = {x.identifier: x for x in mul.inputs}; so_ = {x.identifier: x for x in mul.outputs}
                si_['Factor_Float'].default_value = 1.0; si_['B_Color'].default_value = (k, k, k, 1)
                Lk(c.links[0].from_socket, si_['A_Color']); Lk(so_['Result_Color'], c)
            else: c.default_value = tuple(v * k for v in c.default_value[:3]) + (1.0,)
            n_g += 1
        for g in [n for n in N if n.type == 'BSDF_GLASS']:
            if not g.outputs['BSDF'].is_linked: continue
            rf = N.new('ShaderNodeBsdfRefraction'); gl = N.new('ShaderNodeBsdfGlossy'); fr = N.new('ShaderNodeFresnel'); mx = N.new('ShaderNodeMixShader')
            for nm in ('Roughness', 'IOR', 'Normal'):
                si = g.inputs.get(nm)
                if si is None: continue
                for dst in [x for x in (rf.inputs.get(nm), gl.inputs.get(nm), fr.inputs.get(nm)) if x is not None]:
                    if si.is_linked: Lk(si.links[0].from_socket, dst)
                    elif hasattr(dst, 'default_value'): dst.default_value = si.default_value
            if g.inputs['Color'].is_linked: Lk(g.inputs['Color'].links[0].from_socket, rf.inputs['Color'])
            else: rf.inputs['Color'].default_value = g.inputs['Color'].default_value
            gl.inputs['Color'].default_value = (k, k, k, 1)
            if hasattr(g, 'distribution') and hasattr(gl, 'distribution'):
                try: gl.distribution = g.distribution; rf.distribution = g.distribution
                except Exception: pass
            Lk(fr.outputs['Fac'], mx.inputs['Fac']); Lk(rf.outputs['BSDF'], mx.inputs[1]); Lk(gl.outputs['BSDF'], mx.inputs[2])
            for l_ in list(g.outputs['BSDF'].links): Lk(mx.outputs['Shader'], l_.to_socket)
            n_x += 1
        m['kw_rf_cornea'] = 1; done.append(f'{m.name}: glossy {n_g}, glass {n_x}')
    print('Saved KWRF cornea', G.p.name, done, flush=True)


def install(ep=None):
    if not on(): return False
    import heads_hg as H, person as P
    if getattr(H.Graft, '_kw_rf', False): return True
    for a in getattr(ep, 'people', ()) if ep is not None else ():
        _people[a.name] = dict(a.role)
    face0, rot0 = H.Graft.face, P.Person.rot

    def face(self, exprs):
        st = _state.setdefault(self.p.name, {})
        if 'skin' not in st: st['skin'] = apply_skin(self)          # first call: kit keys still at the cast rest
        if 'cornea' not in st:
            st['cornea'] = True
            try: cornea_fix(self)
            except Exception as e: print('Saved KWRF cornea skipped', repr(e), flush=True)
        face0(self, exprs)
        mode = _mode(self.p.name)
        set_skin(st['skin'], mode)
        if mode:
            if cap_on(): _capture(self, exprs, st)
            try: _gaze(self, st)
            except Exception as e: print('Saved KWRF gaze skipped', repr(e), flush=True)
        else:
            _capture_off(self, st)

    def rot(self, bone, deg, frame=None):
        if bone in ('head', 'neck02') and cap_on() and getattr(self, 'hg', None) is not None and _mode(self.name):
            deg = _head(self.name, bone, deg)
        return rot0(self, bone, deg, frame)

    H.Graft.face, P.Person.rot = face, rot; H.Graft._kw_rf = True
    print('Saved KWRF installed (KW_REAL_FACE=1, capture', 'on' if cap_on() else 'off', ')', flush=True)
    return True
