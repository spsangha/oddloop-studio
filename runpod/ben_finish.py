"""Ben finish (v2, 9 Dec 2026): ONE build of the HumGen Ben cast file -> real-human materials -> save v2 cast ->
set + lights -> all 9 check views from that one build (no per-view rebuild).

  blender -b <cast>/m_young_caucasian.blend -P ben_finish.py
Env: BF_TEX (Poly Haven maps + HDRIs, ben_assets.sh), BF_RES (1k|2k), BF_HRES, KW_HG_TEX (4K HG maps), KW_HG_DRAPE,
     BF_OUT (render dir), BF_V2 (save v2 cast here, optional), BF_VIEWS (comma list or 'all'), BF_PCT (100),
     BF_SAMPLES (512), BF_GPU (1), BF_DEBUG (nail mask emission test)
The v2 cast keeps the rest pose and the packed maps (the kit swaps in true-res maps and the drape itself); only the
check render adds the 4K maps, the drape, the pose, the set and the lights.
"""
import bpy, os, sys, math, time
import numpy as np
from mathutils import Vector as V, Matrix

E = os.environ.get
TEX = E('BF_TEX', '/tmp/bf/tex'); RES = E('BF_RES', '1k'); HRES = E('BF_HRES', '1k')
OUT = E('BF_OUT', '/tmp/bf/out'); VIEWS = E('BF_VIEWS', 'all'); PCT = int(E('BF_PCT', '100'))
SAMPLES = int(E('BF_SAMPLES', '512')); GPU = E('BF_GPU', '0') == '1'; DEBUG = E('BF_DEBUG', '0') == '1'
T0 = time.time()
def log(*a): print(f'[bf {time.time() - T0:6.1f}s]', *a, flush=True)

S = bpy.context.scene
RIG = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
BODY = bpy.data.objects['HG_Body']
EYES = next(o for o in bpy.data.objects if o.name.startswith('HG_Eyes'))
CHAR = E('BF_CHAR', 'm_young_caucasian')      # cast slot (file stem); Ben by default
def _find(*keys): return next((o for o in bpy.data.objects if o.type == 'MESH' and any(k in o.name.upper() for k in keys)), None)
TEE = _find('TSHIRT', 'SHIRT', 'TOP', 'BLOUSE')
JEANS = _find('JEANS', 'TROUSER', 'PANTS', 'SKIRT')
SHOES = _find('SNEAKER', 'SHOE', 'BOOT', 'FOOTWEAR')


# ------------------------------------------------------------------ node helpers
def node(nt, t, loc=None, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    if loc: n.location = loc
    return n

def put(nt, sock, v):
    if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, sock)
    elif v is not None: sock.default_value = v

def M(nt, op, a, b=None, c=None, clamp=False):
    n = node(nt, 'ShaderNodeMath', operation=op, use_clamp=clamp)
    put(nt, n.inputs[0], a)
    if b is not None: put(nt, n.inputs[1], b)
    if c is not None: put(nt, n.inputs[2], c)
    return n.outputs[0]

def MR(nt, v, a, b, c, d, interp='LINEAR', clamp=True):
    n = node(nt, 'ShaderNodeMapRange', interpolation_type=interp, clamp=clamp)
    put(nt, n.inputs['Value'], v); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b
    n.inputs['To Min'].default_value = c; n.inputs['To Max'].default_value = d
    return n.outputs['Result']

def MIXC(nt, fac, a, b, blend='MIX'):
    n = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type=blend, clamp_result=True)
    put(nt, n.inputs[0], fac); put(nt, n.inputs[6], a); put(nt, n.inputs[7], b)
    return n.outputs[2]

def ATTR(nt, name):
    return node(nt, 'ShaderNodeAttribute', attribute_name=name, attribute_type='GEOMETRY').outputs['Fac']

def SEP(nt, v):
    n = node(nt, 'ShaderNodeSeparateXYZ'); put(nt, n.inputs[0], v); return n.outputs

def img(name, color=False):
    f = os.path.join(TEX, f'{name}_{RES}.jpg')
    im = bpy.data.images.load(f, check_existing=True)
    im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    return im

def TEXI(nt, name, vec, color=False):
    n = node(nt, 'ShaderNodeTexImage', image=img(name, color), interpolation='Cubic')
    put(nt, n.inputs[0], vec); return n

def principled(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def src(sock): return sock.links[0].from_socket if sock.is_linked else None

def uv_scale(o):
    """metres of surface per UV unit (so a tiled map can be set to its real-world size)"""
    me = o.data; uv = me.uv_layers.active.data
    wa = sum(p.area for p in me.polygons); ua = 0.0
    for p in me.polygons:
        l = [uv[i].uv for i in p.loop_indices]
        for k in range(1, len(l) - 1):
            ua += abs((l[k] - l[0]).cross(l[k + 1] - l[0])) / 2
    return math.sqrt(wa / max(ua, 1e-9))

def tiled_uv(nt, o, real_m):
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping')
    s = uv_scale(o) / real_m; mp.inputs['Scale'].default_value = (s, s, s)
    nt.links.new(tc.outputs['UV'], mp.inputs[0]); return mp.outputs[0]

def bump_after(nt, b, height, strength, dist):
    """micro bump chained after whatever already drives the Principled normal"""
    bn = node(nt, 'ShaderNodeBump'); bn.inputs['Strength'].default_value = strength; bn.inputs['Distance'].default_value = dist
    put(nt, bn.inputs['Height'], height)
    old = src(b.inputs['Normal'])
    if old: nt.links.new(old, bn.inputs['Normal'])
    nt.links.new(bn.outputs['Normal'], b.inputs['Normal']); return bn


# ------------------------------------------------------------------ rest-pose geometry of the body
def rest_coords(o):
    """evaluated rest-pose world coords with mask modifiers off (index = mesh vertex index)"""
    st = [(m, m.show_viewport) for m in o.modifiers if m.type in ('MASK', 'SUBSURF', 'SOLIDIFY')]
    for m, _ in st: m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    P = np.array([o.matrix_world @ v.co for v in me.vertices]); Nn = np.array([(o.matrix_world.to_3x3() @ v.normal).normalized() for v in me.vertices])
    ev.to_mesh_clear()
    for m, s in st: m.show_viewport = s
    return P, Nn

def bw(name): return RIG.matrix_world @ RIG.data.bones[name].head_local
def bt(name): return RIG.matrix_world @ RIG.data.bones[name].tail_local

def smooth01(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def seg_dist(P, a, b):
    a = np.array(a); b = np.array(b); ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)

def vgroup(o, name):
    g = o.vertex_groups.get(name); w = np.zeros(len(o.data.vertices))
    if g is None: return w
    gi = g.index
    for v in o.data.vertices:
        for e in v.groups:
            if e.group == gi: w[v.index] = e.weight
    return w

def set_attr(o, name, vals):
    a = o.data.attributes.get(name) or o.data.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.asarray(vals, dtype=np.float32))


# ------------------------------------------------------------------ 1 skin
def skin_maps():
    P, Nn = rest_coords(BODY); n = len(P)
    assert n == len(BODY.data.vertices), (n, len(BODY.data.vertices))
    eL, eR = np.array(bw('eyeball.L')), np.array(bw('eyeball.R'))
    ey = eL[1]; ez = eL[2]
    head = (P[:, 2] > 1.50)
    face = head & (P[:, 1] < ey + 0.02)
    cand = np.where((np.abs(P[:, 0]) < 0.006) & (P[:, 2] > ez - 0.09) & (P[:, 2] < ez))[0]
    nose = P[cand[np.argmin(P[cand, 1])]]
    log('nose tip', nose.round(3), 'eye', eL.round(3))
    rough = np.full(n, 0.50)
    red = np.zeros(n)
    def blend(arr, w, val): arr[:] = arr * (1 - w) + val * w
    # T-zone: forehead band + nose bridge + nose (oilier, shinier)
    fh = smooth01(1 - np.linalg.norm((P - [0, ey - 0.005, ez + 0.055]) / [0.045, 0.05, 0.03], axis=1)) * face
    blend(rough, fh, 0.37)
    nb = smooth01(1 - seg_dist(P, [0, ey - 0.01, ez + 0.01], nose) / 0.016) * face
    blend(rough, nb, 0.35)
    nt_ = smooth01(1 - np.linalg.norm(P - nose, axis=1) / 0.022) * face
    blend(rough, nt_, 0.33); red = np.maximum(red, 0.55 * nt_)
    chin = smooth01(1 - np.linalg.norm((P - [0, nose[1] + 0.02, ez - 0.12]) / [0.03, 0.04, 0.025], axis=1)) * face
    blend(rough, chin, 0.42)
    # cheeks: drier, a little flushed
    for sx in (1, -1):
        ck = smooth01(1 - np.linalg.norm((P - [sx * 0.045, ey + 0.01, ez - 0.035]) / [0.028, 0.04, 0.026], axis=1)) * face
        blend(rough, ck, 0.52); red = np.maximum(red, 0.45 * ck)
        ear = smooth01(1 - np.linalg.norm((P - [sx * 0.075, ey + 0.085, ez - 0.01]) / [0.03, 0.035, 0.04], axis=1)) * head
        red = np.maximum(red, 0.55 * ear)
    # lips: wetter
    lips = np.clip(vgroup(BODY, 'lip_upper_vg') + vgroup(BODY, 'lip_lower_vg'), 0, 1)
    blend(rough, smooth01(lips * 1.5), 0.28)
    # eyelid margin wet line + caruncle (inner corner)
    ER = max(np.linalg.norm(np.array([EYES.matrix_world @ v.co for v in EYES.data.vertices[:400]]) - eL, axis=1).max(), 0.011) if False else None
    ev = np.array([EYES.matrix_world @ v.co for v in EYES.data.vertices])
    for c in (eL, eR):
        side = ev[np.sign(ev[:, 0]) == np.sign(c[0])]
        R = np.percentile(np.linalg.norm(side - c, axis=1), 99)
        d = np.linalg.norm(P - c, axis=1) - R
        wet = smooth01(1 - d / 0.0028) * face
        blend(rough, wet, 0.07)
        inner = smooth01((np.abs(c[0]) - np.abs(P[:, 0])) / (0.55 * R) - 0.6) * wet
        red = np.maximum(red, 0.8 * inner)
        log('eye R', round(R, 4), 'wet verts', int((wet > 0.5).sum()))
    # knuckles and elbows
    for s in 'LR':
        for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky'):
            for k in ('01', '02', '03'):
                red = np.maximum(red, 0.35 * smooth01(1 - np.linalg.norm(P - np.array(bw(f'{f}.{k}.{s}')), axis=1) / 0.013))
        red = np.maximum(red, 0.25 * smooth01(1 - np.linalg.norm(P - np.array(bw(f'forearm.{s}')), axis=1) / 0.045))
        red = np.maximum(red, 0.2 * smooth01(1 - np.linalg.norm(P - np.array(bw(f'hand.{s}')), axis=1) / 0.03))
    pore = np.where(face, 1.0, 0.55)
    set_attr(BODY, 'kw_rough', rough); set_attr(BODY, 'kw_red', red); set_attr(BODY, 'kw_pore', pore)
    log('skin maps: rough', rough.min().round(2), rough.max().round(2), 'red max', red.max().round(2))
    return P, Nn


def skin_shader():
    m = bpy.data.materials['.Human']; nt = m.node_tree; b = principled(m)
    # roughness: zoned map x HG micro variation (the HG map drove ~0.1 in places -> the white cheek streak)
    hg_r = src(b.inputs['Roughness'])
    zr = ATTR(nt, 'kw_rough')
    var = MR(nt, hg_r, 0.0, 1.0, 0.88, 1.12) if hg_r else 1.0
    r = M(nt, 'MULTIPLY', zr, var)
    put(nt, b.inputs['Roughness'], M(nt, 'MAXIMUM', r, 0.05))
    # specular ~0.37 (HG cavity map kept as a gentle modulation), skin IOR 1.4, no coat
    hg_s = src(b.inputs['Specular IOR Level'])
    s = MR(nt, hg_s, 0.0, 1.0, 0.30, 0.42) if hg_s else 0.37
    put(nt, b.inputs['Specular IOR Level'], s)
    b.inputs['IOR'].default_value = 1.4; b.inputs['Coat Weight'].default_value = 0.0
    if b.inputs['Sheen Weight'].is_linked: nt.links.remove(b.inputs['Sheen Weight'].links[0])
    b.inputs['Sheen Weight'].default_value = 0.0
    # random-walk SSS with real skin radii (red 3.6 mm .. blue 0.7 mm)
    try: b.subsurface_method = 'RANDOM_WALK_SKIN'
    except Exception: b.subsurface_method = 'RANDOM_WALK'
    b.inputs['Subsurface Weight'].default_value = 1.0
    if b.inputs['Subsurface Radius'].is_linked: nt.links.remove(b.inputs['Subsurface Radius'].links[0])
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.38, 0.19); b.inputs['Subsurface Scale'].default_value = 0.0036
    # colour variation: redness at nose, cheeks, ears, knuckles, elbows
    col = src(b.inputs['Base Color'])
    flush = MIXC(nt, 1.0, col, (1.0, 0.62, 0.58, 1), 'MULTIPLY')
    col2 = MIXC(nt, M(nt, 'MULTIPLY', ATTR(nt, 'kw_red'), 0.42), col, flush)
    # pores: tiled micro bump (object space, ~0.7 mm cells) + fine grain, stronger on the face
    tc = node(nt, 'ShaderNodeTexCoord')
    vor = node(nt, 'ShaderNodeTexVoronoi', feature='SMOOTH_F1'); vor.inputs['Scale'].default_value = 1400; vor.inputs['Smoothness'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    noi = node(nt, 'ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 2600; noi.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], noi.inputs['Vector'])
    h = M(nt, 'ADD', M(nt, 'MULTIPLY', vor.outputs['Distance'], 1.0), M(nt, 'MULTIPLY', noi.outputs['Fac'], 0.35))
    h = M(nt, 'MULTIPLY', h, ATTR(nt, 'kw_pore'))
    bump_after(nt, b, h, 0.22, 0.00035)
    return nt, b, col2


# ------------------------------------------------------------------ 2 nails + knuckle creases (empties on the finger bones)
FING = ('thumb', 'f_index', 'f_middle', 'f_ring', 'f_pinky')

def hand_axes(s):
    a = (bt(f'hand.{s}') - bw(f'hand.{s}')).normalized()
    across = (bw(f'f_pinky.01.{s}') - bw(f'f_index.01.{s}')).normalized()
    d = a.cross(across).normalized() * (1 if s == 'L' else -1)       # back of the hand (dorsal)
    return a, across, d

def nail_and_crease_frames(P):
    """Nail and knuckle-crease frames (x lateral, y along the finger, z dorsal, scaled to the nail / crease size).
    Every hand vertex stores its coords in the nearest frame as a vector attribute: the coords are affine in position,
    so face interpolation is exact and the shader draws a crisp nail at any mesh density, riding on the bone."""
    nails, creases = [], []
    for s in 'LR':
        ha, across, hd = hand_axes(s)
        for f in FING:
            bn = f'{f}.03.{s}'; h0 = np.array(bw(bn)); h1 = np.array(bt(bn)); L = np.linalg.norm(h1 - h0); a = (h1 - h0) / L
            d = np.array(hd)
            if f == 'thumb':     # thumb nail faces away from the palm and the index finger
                pc = np.array((bw(f'f_middle.01.{s}') + bw(f'hand.{s}')) / 2)
                d = np.array(hd) * 0.55 + (h0 - pc) / np.linalg.norm(h0 - pc)
            d = d - a * (d @ a); d /= np.linalg.norm(d); x = np.cross(a, d)
            w = vgroup(BODY, bn); sel = w > 0.5
            Q = P[sel] - h0; t = Q @ a / L
            band = (t > 0.25) & (t < 0.85)
            if band.sum() < 4: log('nail: few verts', bn, int(band.sum())); band = t > -1
            hgt = (Q[band] @ d).max(); lat = Q[band] @ x
            wid = (lat.max() - lat.min()); tip = t.max()
            nw = 0.78 * wid; nl = min(0.62 * L * max(tip, 1.0), 1.15 * nw) * (1.12 if f == 'thumb' else 1.0)
            cy = min(tip, 1.0) * L - 0.46 * nl
            c = h0 + a * cy + d * (hgt - 0.0006) + x * ((lat.max() + lat.min()) / 2)
            nails.append((bn, c, x, a, d, np.array((nw / 2, nl / 2, 0.003))))
            if f == 'thumb': continue
            for k in ('02', '03'):                # PIP / DIP dorsal creases
                j = np.array(bw(f'{f}.{k}.{s}'))
                near = np.linalg.norm(P - j, axis=1) < 0.012
                hj = ((P[near] - j) @ d).max() if near.any() else 0.007
                lj = (P[near] - j) @ x; wj = (lj.max() - lj.min()) if near.any() else 0.016
                creases.append((k, j + d * hj, x, a, d, np.array((0.45 * wj, 0.0045, 0.004))))
    def store(name, frames, reach):
        C = np.array([f[1] for f in frames]); dd = np.linalg.norm(P[:, None, :] - C[None], axis=2)
        k = dd.argmin(1); out = np.full((len(P), 3), 50.0, dtype=np.float32); out[:, 2] = -50.0
        for i, (_, c, x, a, d, sc) in enumerate(frames):
            m = (k == i) & (dd[:, i] < reach)
            q = P[m] - c; out[m] = np.stack([q @ x, q @ a, q @ d], 1) / sc
        at = BODY.data.attributes.get(name) or BODY.data.attributes.new(name, 'FLOAT_VECTOR', 'POINT')
        at.data.foreach_set('vector', out.reshape(-1))
    store('kw_nail', nails, 0.05); store('kw_crease', creases, 0.05)
    log('nails', len(nails), 'creases', len(creases))
    return nails, creases


def nail_group():
    g = bpy.data.node_groups.get('kw_nail_g')
    if g: return g
    g = bpy.data.node_groups.new('kw_nail_g', 'ShaderNodeTree')
    g.interface.new_socket('Vector', in_out='INPUT', socket_type='NodeSocketVector')
    for nm in ('Mask', 'V', 'Rim'): g.interface.new_socket(nm, in_out='OUTPUT', socket_type='NodeSocketFloat')
    gi = node(g, 'NodeGroupInput'); go = node(g, 'NodeGroupOutput')
    x, y, z = SEP(g, gi.outputs[0])
    ax = M(g, 'ABSOLUTE', x); ay = M(g, 'ABSOLUTE', y)
    # squarish oval: distal end flatter, proximal end rounder
    yy = M(g, 'MULTIPLY', ay, MR(g, y, -0.01, 0.01, 1.0, 0.92))
    r = M(g, 'POWER', M(g, 'ADD', M(g, 'POWER', ax, 3.0), M(g, 'POWER', yy, 3.0)), 1 / 3.0)
    m = MR(g, r, 0.86, 1.0, 1.0, 0.0, 'SMOOTHSTEP')
    zg = MR(g, z, -1.4, -0.7, 0.0, 1.0, 'SMOOTHSTEP')
    mask = M(g, 'MULTIPLY', m, zg)
    rim = M(g, 'MULTIPLY', MR(g, r, 0.78, 0.97, 0.0, 1.0, 'SMOOTHSTEP'), mask)
    g.links.new(mask, go.inputs['Mask']); g.links.new(y, go.inputs['V']); g.links.new(rim, go.inputs['Rim'])
    return g


def crease_group():
    g = bpy.data.node_groups.get('kw_crease_g')
    if g: return g
    g = bpy.data.node_groups.new('kw_crease_g', 'ShaderNodeTree')
    g.interface.new_socket('Vector', in_out='INPUT', socket_type='NodeSocketVector')
    g.interface.new_socket('H', in_out='OUTPUT', socket_type='NodeSocketFloat')
    gi = node(g, 'NodeGroupInput'); go = node(g, 'NodeGroupOutput')
    x, y, z = SEP(g, gi.outputs[0])
    ph = M(g, 'ADD', M(g, 'MULTIPLY', y, 1.7), M(g, 'MULTIPLY', M(g, 'MULTIPLY', x, x), 0.35))
    lines = M(g, 'POWER', M(g, 'ADD', M(g, 'MULTIPLY', M(g, 'COSINE', M(g, 'MULTIPLY', ph, 2 * math.pi)), 0.5), 0.5), 5.0)
    env = M(g, 'MULTIPLY', MR(g, M(g, 'ABSOLUTE', y), 0.4, 1.0, 1.0, 0.0, 'SMOOTHSTEP'), MR(g, M(g, 'ABSOLUTE', x), 0.6, 1.0, 1.0, 0.0, 'SMOOTHSTEP'))
    env = M(g, 'MULTIPLY', env, MR(g, z, -1.5, -0.4, 0.0, 1.0, 'SMOOTHSTEP'))
    g.links.new(M(g, 'MULTIPLY', lines, env), go.inputs['H'])
    return g


def hands_shader(nt, b, col, nails, creases):
    ng, cg = nail_group(), crease_group()
    vn = node(nt, 'ShaderNodeAttribute', attribute_name='kw_nail', attribute_type='GEOMETRY').outputs['Vector']
    vc = node(nt, 'ShaderNodeAttribute', attribute_name='kw_crease', attribute_type='GEOMETRY').outputs['Vector']
    gn = node(nt, 'ShaderNodeGroup', node_tree=ng); nt.links.new(vn, gn.inputs[0])
    mask = gn.outputs['Mask']; rim = gn.outputs['Rim']; vv = M(nt, 'MULTIPLY', mask, gn.outputs['V'])
    gc = node(nt, 'ShaderNodeGroup', node_tree=cg); nt.links.new(vc, gc.inputs[0]); ch = gc.outputs['H']
    # nail colour: pink bed (skin tone shows through), pale lunula at the base, opaque white-ish free edge
    bed = MIXC(nt, 1.0, col, (1.08, 0.80, 0.78, 1), 'MULTIPLY')
    bed = MIXC(nt, 0.25, bed, (0.92, 0.72, 0.68, 1))
    lun = M(nt, 'MULTIPLY', MR(nt, vv, -0.95, -0.55, 1.0, 0.0, 'SMOOTHSTEP'), mask)
    bed = MIXC(nt, M(nt, 'MULTIPLY', lun, 0.55), bed, (0.95, 0.86, 0.84, 1))
    free = M(nt, 'MULTIPLY', MR(nt, vv, 0.66, 0.80, 0.0, 1.0, 'SMOOTHSTEP'), mask)
    bed = MIXC(nt, free, bed, (0.93, 0.88, 0.80, 1))
    cut = MIXC(nt, M(nt, 'MULTIPLY', rim, 0.35), bed, (0.62, 0.40, 0.36, 1), 'MULTIPLY')    # cuticle / side wall shade
    final = MIXC(nt, mask, col, cut)
    if DEBUG: final = MIXC(nt, mask, col, (0, 1, 0, 1))
    put(nt, b.inputs['Base Color'], final)
    # glossier nail (coat), less SSS
    r = src(b.inputs['Roughness'])
    put(nt, b.inputs['Roughness'], node_mix_f(nt, mask, r, 0.16))
    put(nt, b.inputs['Coat Weight'], M(nt, 'MULTIPLY', mask, 0.7)); b.inputs['Coat Roughness'].default_value = 0.08
    sw = b.inputs['Subsurface Weight']
    put(nt, sw, M(nt, 'SUBTRACT', 1.0, M(nt, 'MULTIPLY', mask, 0.6)))
    # nail plate stands 0.3 mm proud with a soft edge; knuckle creases dent in
    hgt = M(nt, 'SUBTRACT', M(nt, 'MULTIPLY', mask, 1.0), M(nt, 'MULTIPLY', ch, 0.6) if ch else 0.0)
    bump_after(nt, b, hgt, 0.6, 0.0004)


def node_mix_f(nt, fac, a, b):
    n = node(nt, 'ShaderNodeMix', data_type='FLOAT'); put(nt, n.inputs[0], fac); put(nt, n.inputs[2], a); put(nt, n.inputs[3], b)
    return n.outputs[0]


# ------------------------------------------------------------------ 3 eyes
def eyes():
    m = bpy.data.materials.get('kw_cornea') or bpy.data.materials.new('kw_cornea'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = node(nt, 'ShaderNodeOutputMaterial')
    b = node(nt, 'ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Roughness'].default_value = 0.0
    b.inputs['IOR'].default_value = 1.376; b.inputs['Transmission Weight'].default_value = 1.0
    old = bpy.data.materials['.HG_Eyes_Outer_Refraction']
    on = next((n for n in old.node_tree.nodes if n.type == 'TEX_IMAGE'), None)
    if on:
        t = node(nt, 'ShaderNodeTexImage', image=on.image); nm = node(nt, 'ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
        nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    tr = node(nt, 'ShaderNodeBsdfTransparent'); lp = node(nt, 'ShaderNodeLightPath'); mx = node(nt, 'ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    EYES.material_slots[0].material = m
    # iris/sclera: slightly wet sclera, a touch of vein tint is in the HG map already
    inn = bpy.data.materials['.HG_Eyes_Inner']; bi = principled(inn)
    if not bi.inputs['Roughness'].is_linked: bi.inputs['Roughness'].default_value = 0.25
    log('eyes: cornea IOR 1.376 refraction, shadow-transparent')


# ------------------------------------------------------------------ 4 hair, brows, lashes
def hair():
    for mn in ('.HG_Hair_Head', '.HG_Hair_Face', '.HG_Hair_Eye'):
        m = bpy.data.materials.get(mn)
        if not m: continue
        g = next((n for n in m.node_tree.nodes if n.type == 'GROUP'), None)
        if g and 'Fast/Accurate' in g.inputs: g.inputs['Fast/Accurate'].default_value = 1.0      # Principled Hair BSDF path
        if g and 'Roughness' in g.inputs and mn == '.HG_Hair_Head': g.inputs['Roughness'].default_value = 0.38
        hp = [n for n in g.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfHairPrincipled'] if g else []
        for h in hp:
            if 'Random Color' in h.inputs: h.inputs['Random Color'].default_value = 0.12
            if 'Random Roughness' in h.inputs: h.inputs['Random Roughness'].default_value = 0.2
    for ps in BODY.particle_systems:
        s = ps.settings; nm = ps.name
        if nm.startswith('hair_short_fade'):
            s.rendered_child_count = 480; s.root_radius = 0.0075; s.tip_radius = 0.0012; s.shape = 0.0
            s.roughness_endpoint = 0.004; s.roughness_end_shape = 1.0
            s.roughness_2 = 0.035; s.roughness_2_size = 1.0; s.roughness_2_threshold = 0.93      # ~7% flyaways
            s.render_step = 5; s.clump_factor = 0.15; s.clump_shape = 0.3
        elif nm.startswith('hair_parted_side'):
            s.child_radius = float(E('BF_PCR', '0.024'))     # SIMPLE children were packed in 1 cm clumps (helmet look); interpolated loses volume
            s.rendered_child_count = int(E('BF_PCN', '320')); s.root_radius = 0.0075; s.tip_radius = 0.0011; s.shape = 0.0
            s.clump_factor = 0.25; s.clump_shape = 0.2; s.roughness_endpoint = 0.003; s.roughness_end_shape = 1.0
            s.roughness_1 = 0.002; s.roughness_1_size = 1.0
            s.roughness_2 = 0.03; s.roughness_2_threshold = 0.92; s.render_step = 6
        elif nm.startswith('Eyebrows'):
            s.rendered_child_count = 22; s.root_radius = 0.0045; s.tip_radius = 0.0006; s.render_step = 4
            s.roughness_endpoint = 0.0015
        elif nm.startswith('Eyelashes'):
            s.root_radius = 0.008; s.tip_radius = 0.0008; s.render_step = 4; s.clump_factor = 0.0
        s.use_close_tip = True
        log('hair', nm, s.count, 'x', s.rendered_child_count, 'r', s.root_radius, s.tip_radius)


# ------------------------------------------------------------------ 5 clothes
def tee_edges():
    """distance of every tee vertex to its nearest open edge loop (neck / hem / sleeves) and an arc-length coordinate"""
    import bmesh
    me = TEE.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bverts = {v.index for e in bm.edges if e.is_boundary for v in e.verts}
    adj = {i: set() for i in bverts}
    for e in bm.edges:
        if e.is_boundary: a, c = e.verts[0].index, e.verts[1].index; adj[a].add(c); adj[c].add(a)
    loops, seen = [], set()
    for i in bverts:
        if i in seen: continue
        st, comp = [i], []
        while st:
            k = st.pop()
            if k in seen: continue
            seen.add(k); comp.append(k); st += list(adj[k])
        loops.append(comp)
    P = np.array([v.co for v in me.vertices]); bm.free()
    loops = [l for l in loops if len(l) > 8]
    zs = [P[l, 2].mean() for l in loops]
    neck = int(np.argmax(zs)); hem = int(np.argmin(zs))
    D = np.full(len(P), 9.0); Sx = np.zeros(len(P)); C = np.zeros(len(P))
    for li, l in enumerate(loops):
        Lp = P[l]; c = Lp.mean(0); U, s, Vt = np.linalg.svd(Lp - c); e1, e2 = Vt[0], Vt[1]
        rad = np.linalg.norm(Lp - c, axis=1).mean()
        d = np.min(np.linalg.norm(P[:, None, :] - Lp[None, :, :], axis=2), axis=1)
        ang = np.arctan2((P - c) @ e2, (P - c) @ e1)
        take = d < D; D[take] = d[take]; Sx[take] = (ang * rad)[take]; C[take] = 1.0 if li == neck else 0.0
    set_attr(TEE, 'kw_edge_d', D); set_attr(TEE, 'kw_edge_s', Sx); set_attr(TEE, 'kw_collar', C)
    log('tee loops', len(loops), 'neck/hem', neck, hem, [len(l) for l in loops])


def line(nt, d, at, half):   # 1 on a thin line at distance `at` from the edge
    return MR(nt, M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', d, at)), 0.0, half, 1.0, 0.0, 'SMOOTHSTEP')

def tee():
    tee_edges()
    m = TEE.material_slots[0].material; nt = m.node_tree; b = principled(m)
    uv = tiled_uv(nt, TEE, 0.264)
    disp = TEXI(nt, 'cotton_jersey_disp', uv).outputs[0]; rgh = TEXI(nt, 'cotton_jersey_rough', uv).outputs[0]
    d = ATTR(nt, 'kw_edge_d'); s = ATTR(nt, 'kw_edge_s'); coll = ATTR(nt, 'kw_collar')
    ncol = M(nt, 'SUBTRACT', 1.0, coll)
    # 1x1 rib collar band (2.4 mm pitch, 19 mm deep) with its join seam
    rib = M(nt, 'ADD', M(nt, 'MULTIPLY', M(nt, 'SINE', M(nt, 'MULTIPLY', s, 2 * math.pi / 0.0024)), 0.5), 0.5)
    band = M(nt, 'MULTIPLY', coll, MR(nt, d, 0.017, 0.020, 1.0, 0.0, 'SMOOTHSTEP'))
    dash = MR(nt, M(nt, 'FRACT', M(nt, 'DIVIDE', s, 0.0032)), 0.55, 0.65, 1.0, 0.0)
    st_col = M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', line(nt, d, 0.0225, 0.0007), dash), coll)
    groove_col = M(nt, 'MULTIPLY', line(nt, d, 0.0195, 0.0012), coll)
    # hem + sleeves: turned 25 mm hem, twin-needle cover stitch at 16 / 22 mm
    st_hem = M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', M(nt, 'MAXIMUM', line(nt, d, 0.016, 0.0007), line(nt, d, 0.022, 0.0007)), dash), ncol)
    step = M(nt, 'MULTIPLY', MR(nt, d, 0.024, 0.027, 0.6, 0.0, 'SMOOTHSTEP'), ncol)
    stitch = M(nt, 'MAXIMUM', st_col, st_hem)
    h = M(nt, 'ADD', M(nt, 'MULTIPLY', disp, 0.6), M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', rib, band), 0.8))
    h = M(nt, 'ADD', h, M(nt, 'MULTIPLY', stitch, 0.5)); h = M(nt, 'ADD', h, step)
    h = M(nt, 'SUBTRACT', h, M(nt, 'MULTIPLY', groove_col, 0.7))
    bump_after(nt, b, h, 0.45, 0.0006)
    # colour: knit shading through the ink; white print reads as ink (matte, slightly cracked), stitches thread-tone
    col = src(b.inputs['Base Color'])
    lum = node(nt, 'ShaderNodeRGBToBW'); nt.links.new(col, lum.inputs[0])
    hsv = node(nt, 'ShaderNodeSeparateColor', mode='HSV'); nt.links.new(col, hsv.inputs[0])
    ink = M(nt, 'MULTIPLY', MR(nt, hsv.outputs[1], 0.25, 0.12, 0.0, 1.0), MR(nt, lum.outputs[0], 0.35, 0.6, 0.0, 1.0))
    shade = MR(nt, disp, 0.0, 1.0, 0.86, 1.08)
    c2 = MIXC(nt, 1.0, col, shade_rgb(nt, shade), 'MULTIPLY')
    crack = node(nt, 'ShaderNodeTexNoise'); crack.inputs['Scale'].default_value = 900.0
    nt.links.new(node(nt, 'ShaderNodeTexCoord').outputs['Object'], crack.inputs['Vector'])
    c2 = MIXC(nt, M(nt, 'MULTIPLY', ink, MR(nt, crack.outputs['Fac'], 0.55, 0.7, 0.0, 0.18)), c2, (0.1, 0.25, 0.25, 1))
    c2 = MIXC(nt, M(nt, 'MULTIPLY', stitch, 0.35), c2, (0.6, 0.6, 0.6, 1), 'MULTIPLY')
    put(nt, b.inputs['Base Color'], c2)
    r = MR(nt, rgh, 0.0, 1.0, 0.78, 0.95)
    put(nt, b.inputs['Roughness'], node_mix_f(nt, ink, r, 0.65))
    put(nt, b.inputs['Sheen Weight'], M(nt, 'SUBTRACT', 0.55, M(nt, 'MULTIPLY', ink, 0.45)))
    b.inputs['Sheen Roughness'].default_value = 0.45; b.inputs['Sheen Tint'].default_value = (1, 1, 1, 1)
    b.inputs['Specular IOR Level'].default_value = 0.3
    for md in TEE.modifiers:
        if md.type == 'SUBSURF': md.render_levels = 2


def shade_rgb(nt, f):
    n = node(nt, 'ShaderNodeCombineColor'); put(nt, n.inputs[0], f); put(nt, n.inputs[1], f); put(nt, n.inputs[2], f); return n.outputs[0]


def jeans():
    m = JEANS.material_slots[0].material; nt = m.node_tree; b = principled(m)
    uv = tiled_uv(nt, JEANS, 0.27)
    dif = TEXI(nt, 'denim_fabric_04_diff', uv, color=True).outputs[0]; rgh = TEXI(nt, 'denim_fabric_04_rough', uv).outputs[0]
    im = bpy.data.images[os.path.basename(f'denim_fabric_04_diff_{RES}.jpg')]
    px = np.empty(len(im.pixels), dtype=np.float32); im.pixels.foreach_get(px); avg = float(px.reshape(-1, 4)[:, :3].mean())
    lum = node(nt, 'ShaderNodeRGBToBW'); nt.links.new(dif, lum.inputs[0])
    tw = M(nt, 'DIVIDE', lum.outputs[0], avg)                           # twill pattern around 1.0
    tw = MR(nt, tw, 0.5, 1.5, 0.78, 1.18, clamp=True)
    col = src(b.inputs['Base Color'])
    c2 = MIXC(nt, 1.0, col, shade_rgb(nt, tw), 'MULTIPLY')
    # natural knee / hip / ankle folds (soft horizontal creases in object space, broken by noise)
    P, _ = rest_coords(JEANS)
    fold = np.zeros(len(P))
    for s in 'LR':
        k = np.array(bw(f'shin.{s}')); hp = np.array(bw(f'thigh.{s}')); an = np.array(bw(f'foot.{s}'))
        fold = np.maximum(fold, smooth01(1 - np.linalg.norm((P - k) / [0.09, 0.09, 0.09], axis=1)))
        fold = np.maximum(fold, 0.8 * smooth01(1 - np.linalg.norm((P - (hp + [0, -0.06, -0.06])) / [0.10, 0.07, 0.08], axis=1)))
        fold = np.maximum(fold, smooth01(1 - (P[:, 2] - an[2]) / 0.14) * (np.sign(P[:, 0]) == (1 if s == 'L' else -1)))
    set_attr(JEANS, 'kw_fold', fold)
    tc = node(nt, 'ShaderNodeTexCoord')
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 18.0; nz.inputs['Detail'].default_value = 2
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    x, y, z = SEP(nt, tc.outputs['Object'])
    wav = M(nt, 'SINE', M(nt, 'ADD', M(nt, 'MULTIPLY', z, 2 * math.pi / 0.032), M(nt, 'MULTIPLY', nz.outputs['Fac'], 7.0)))
    wav = M(nt, 'POWER', M(nt, 'ADD', M(nt, 'MULTIPLY', wav, 0.5), 0.5), 2.0)
    fh = M(nt, 'MULTIPLY', wav, ATTR(nt, 'kw_fold'))
    h = M(nt, 'ADD', M(nt, 'MULTIPLY', lum.outputs[0], 0.5 / max(avg, 1e-3) * 0.5), M(nt, 'MULTIPLY', fh, 1.2))
    bump_after(nt, b, h, 0.35, 0.0008)
    # crease tops catch a little fade, the folds' valleys stay darker
    c2 = MIXC(nt, M(nt, 'MULTIPLY', fh, 0.25), c2, (1.25, 1.25, 1.22, 1), 'MULTIPLY')
    put(nt, b.inputs['Base Color'], c2)
    r = src(b.inputs['Roughness'])
    put(nt, b.inputs['Roughness'], M(nt, 'MAXIMUM', MR(nt, rgh, 0, 1, 0.72, 0.95), 0.7) if r is None else M(nt, 'MAXIMUM', r, MR(nt, rgh, 0, 1, 0.72, 0.95)))
    b.inputs['Sheen Weight'].default_value = 0.25; b.inputs['Sheen Roughness'].default_value = 0.5
    b.inputs['Specular IOR Level'].default_value = 0.3
    for md in JEANS.modifiers:
        if md.type == 'SUBSURF': md.render_levels = 2


def shoes():
    m = SHOES.material_slots[0].material; nt = m.node_tree; b = principled(m)
    uv = tiled_uv(nt, SHOES, 0.40)
    g = TEXI(nt, 'brown_leather_rough', uv).outputs[0]
    bump_after(nt, b, g, 0.25, 0.0004)
    r = src(b.inputs['Roughness'])
    if r: put(nt, b.inputs['Roughness'], M(nt, 'ADD', M(nt, 'MULTIPLY', r, 0.85), MR(nt, g, 0, 1, 0.0, 0.12)))
    b.inputs['Coat Weight'].default_value = 0.25; b.inputs['Coat Roughness'].default_value = 0.25
    for md in SHOES.modifiers:
        if md.type == 'SUBSURF': md.render_levels = 2


def body_subdiv():
    if 'kw_v2_sub' not in BODY.modifiers:
        md = BODY.modifiers.new('kw_v2_sub', 'SUBSURF'); md.levels = 0; md.render_levels = 2
        md.show_viewport = False; md.uv_smooth = 'PRESERVE_BOUNDARIES'; md.boundary_smooth = 'ALL'


# ------------------------------------------------------------------ build the character (v2)
if 'kw_cam' not in bpy.data.objects and not str(BODY.get('kw_cast', '')).startswith('v'):
    log('start', bpy.data.filepath)
    SKIP = E('BF_SKIP', '').split(',')
    P, Nn = skin_maps()
    if 'skin' not in SKIP:
        nt, b, col = skin_shader()
        nails, creases = nail_and_crease_frames(P)
        if 'hands' not in SKIP: hands_shader(nt, b, col, nails, creases)
    for fn in (eyes, hair, tee, jeans, shoes, body_subdiv):
        if fn.__name__ not in SKIP and {'tee': TEE, 'jeans': JEANS, 'shoes': SHOES}.get(fn.__name__, 1) is not None: fn()
    BODY['kw_cast'] = 'v2 (ben_finish 2026-12-09)'
    V2 = E('BF_V2')
    if V2:
        bpy.ops.wm.save_as_mainfile(filepath=V2, copy=True, relative_remap=True, compress=True)
        log('saved v2', V2, os.path.getsize(V2) // 1024, 'KB')

# ------------------------------------------------------------------ v3 layer (face, hair, brows, jeans only) on top of v2
if 'kw_cam' not in bpy.data.objects and E('BF_V3') == '1' and not BODY.get('kw_v3'):
    log('v3 from', bpy.data.filepath, BODY.get('kw_cast'))
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ben_v3.py')).read())
    BODY['kw_cast'] = 'v3 (ben_v3 2026-12-09)'
    V3 = E('BF_V3PATH')
    if V3:
        bpy.ops.wm.save_as_mainfile(filepath=V3, copy=True, relative_remap=True, compress=True)
        log('saved v3', V3, os.path.getsize(V3) // 1024, 'KB')



# ------------------------------------------------------------------ check render: true-res maps, drape, pose, set, lights
if 'kw_cam' not in bpy.data.objects:
    sys.path.insert(0, E('BF_KW', '/tmp/osr/loop/kw'))
    HGT = E('KW_HG_TEX', '')
    if HGT and os.path.isdir(HGT):
        for o in (BODY, EYES, TEE, JEANS, SHOES):
            for sl in o.material_slots:
                if not sl.material: continue
                for n in sl.material.node_tree.nodes:
                    if n.type == 'TEX_IMAGE' and n.image:
                        f = os.path.join(HGT, os.path.basename(n.image.filepath.replace('\\', '/')))
                        if os.path.isfile(f) and not n.image.get('kw_true'):
                            new = bpy.data.images.load(f, check_existing=True); new.colorspace_settings.name = n.image.colorspace_settings.name
                            new.alpha_mode = n.image.alpha_mode; new['kw_true'] = 1; n.image.user_remap(new)
        log('true-res maps from', HGT)
    DR = E('KW_HG_DRAPE', '')
    f = os.path.join(DR, f'{CHAR}_tee.npy') if DR else ''
    if f and os.path.isfile(f):
        d = np.load(f)
        if TEE and len(d) == len(TEE.data.vertices):
            if not TEE.data.shape_keys: TEE.shape_key_add(name='Basis')
            k = TEE.shape_key_add(name='kw_drape', from_mix=False); base = TEE.data.shape_keys.key_blocks[0]
            co = np.empty(3 * len(d), dtype=np.float32); base.data.foreach_get('co', co); k.data.foreach_set('co', co + d.reshape(-1)); k.value = 1.0
            log('drape on')

    # kit look for Ben (heads_hg SKIN_TONE / OUTFIT_COLOR), applied at render time exactly as the kit does
    for n in bpy.data.materials['.Human'].node_tree.nodes:
        if n.type == 'GROUP' and n.node_tree and 'Skin_Tone' in n.node_tree.name:
            for k, v in (dict(Tone=float(E('BF_TONE', '0.55')), Redness=float(E('BF_RED', '0.75')), Saturation=float(E('BF_SAT', '1.6'))) if BODY.get('kw_v3') else dict(Tone=0.55, Redness=0.75, Saturation=1.6)).items():
                if k in n.inputs and not n.inputs[k].is_linked: n.inputs[k].default_value = v
    for n in (TEE.material_slots[0].material.node_tree.nodes if TEE else []):
        if CHAR == 'm_young_caucasian' and n.type == 'GROUP' and 'Main Color_C0' in n.inputs: n.inputs['Main Color_C0'].default_value = (0.62, 1.0, 0.84, 1.0)


# ---- poses (all from the one build; stored on the rig so render copies only switch them)
pb = RIG.pose.bones
def upd(): bpy.context.view_layer.update()

def aim(bone, dirw):
    """rotate a pose bone so its axis points along dirw (world), minimal twist"""
    upd(); p = pb[bone]; Mw = RIG.matrix_world @ p.matrix
    cur = (Mw.to_3x3() @ V((0, 1, 0))).normalized()
    q = cur.rotation_difference(V(dirw).normalized()); t = Mw.translation
    new = Matrix.Translation(t) @ q.to_matrix().to_4x4() @ Matrix.Translation(-t) @ Mw
    p.matrix = RIG.matrix_world.inverted() @ new; upd()

def curl(bone, deg, axis='X'):
    p = pb[bone]; p.rotation_mode = 'XYZ'; e = list(p.rotation_euler)
    e['XYZ'.index(axis)] = math.radians(deg); p.rotation_euler = e

CURL_SIGN = float(E('BF_CURL_SIGN', '1'))
RELAX = {'f_index': (10, 14, 8), 'f_middle': (13, 18, 10), 'f_ring': (16, 20, 12), 'f_pinky': (20, 24, 14), 'thumb': (6, 10, 8)}

def clear_pose():
    for p in pb:
        p.matrix_basis = Matrix(); p.rotation_mode = 'QUATERNION'
    RIG.location = (0, 0, 0); upd()

clear_pose()
FOOT_DIR = {s: (bt(f'foot.{s}') - bw(f'foot.{s}')).normalized() for s in 'LR'}

def arms(l_up, l_fo, r_up, r_fo, hand_fwd=-0.10):
    for s, up, fo in (('L', l_up, l_fo), ('R', r_up, r_fo)):
        sx = 1 if s == 'L' else -1
        aim(f'upper_arm.{s}', (up[0] * sx, up[1], up[2])); aim(f'forearm.{s}', (fo[0] * sx, fo[1], fo[2]))
        aim(f'hand.{s}', (0.6 * fo[0] * sx, fo[1] + hand_fwd, fo[2]))
        for f, a in RELAX.items():
            for k, dg in zip(('01', '02', '03'), a): curl(f'{f}.{k}.{s}', CURL_SIGN * dg)

def legs(l_th, l_sh, r_th, r_sh, l_ft=None, r_ft=None):
    for s, th, sh, ft in (('L', l_th, l_sh, l_ft), ('R', r_th, r_sh, r_ft)):
        sx = 1 if s == 'L' else -1
        aim(f'thigh.{s}', (th[0] * sx, th[1], th[2])); aim(f'shin.{s}', (sh[0] * sx, sh[1], sh[2]))
        f = FOOT_DIR[s] if ft is None else V((ft[0] * sx, ft[1], ft[2]))
        aim(f'foot.{s}', f)

def ground():
    """rig height so the lowest shoe point sits on z=0 (floor is placed at 0)"""
    upd(); dg = bpy.context.evaluated_depsgraph_get(); ev = SHOES.evaluated_get(dg); me = ev.to_mesh()
    z = min((ev.matrix_world @ v.co).z for v in me.vertices); ev.to_mesh_clear()
    RIG.location.z -= z; upd(); return -z

def pose_rest():
    clear_pose(); legs((0.012, 0.004, -1), (0.012, 0.035, -1), (0.012, 0.004, -1), (0.012, 0.035, -1))
    arms((0.13, 0.03, -1), (0.06, -0.16, -1), (0.13, 0.03, -1), (0.06, -0.16, -1)); return ground()

def pose_walk():
    clear_pose()
    legs((0.03, -0.42, -1), (0.0, -0.10, -1), (0.03, 0.30, -1), (0.0, 0.75, -1), None, (0.02, -0.25, -1))
    arms((0.12, 0.28, -1), (0.05, 0.05, -1), (0.12, -0.26, -1), (0.06, -0.55, -1)); return ground()

def pose_sit():
    clear_pose()
    legs((0.08, -1, -0.04), (0.05, -0.08, -1), (0.08, -1, -0.04), (0.05, -0.08, -1))
    arms((0.10, -0.22, -1), (0.03, -1, -0.42), (0.10, -0.22, -1), (0.03, -1, -0.42), hand_fwd=0.0)
    for s in 'LR':
        for f, a in RELAX.items():
            for k, dg in zip(('01', '02', '03'), a): curl(f'{f}.{k}.{s}', CURL_SIGN * dg * 1.3)
    return ground()

def snap():
    return {'loc': list(RIG.location), 'bones': {p.name: [list(r) for r in p.matrix_basis] for p in pb}}

def apply_pose(d):
    RIG.location = d['loc']
    for p in pb: p.rotation_mode = 'QUATERNION'; p.matrix_basis = Matrix(d['bones'][p.name])
    upd()

EXPR = {
    'calm': {},
    'smile': {'mouthSmile_L': 0.8, 'mouthSmile_R': 0.8, 'cheekSquint_L': 0.5, 'cheekSquint_R': 0.5, 'eyeSquint_L': 0.25,
              'eyeSquint_R': 0.25, 'mouthUpperUp_L': 0.15, 'mouthUpperUp_R': 0.15, 'jawOpen': 0.06, 'mouthDimple_L': 0.3, 'mouthDimple_R': 0.3},
    'talk': {'jawOpen': 0.32, 'mouthFunnel': 0.12, 'mouthUpperUp_L': 0.22, 'mouthUpperUp_R': 0.22, 'mouthLowerDown_L': 0.3,
             'mouthLowerDown_R': 0.3, 'browInnerUp': 0.2, 'mouthSmile_L': 0.12, 'mouthSmile_R': 0.12},
    'surprised': {'browInnerUp': 0.85, 'browOuterUp_L': 0.7, 'browOuterUp_R': 0.7, 'eyeWide_L': 0.6, 'eyeWide_R': 0.6,
                  'jawOpen': 0.42, 'mouthFunnel': 0.25, 'mouthStretch_L': 0.15, 'mouthStretch_R': 0.15},
}
if BODY.get('kw_v3'): EXPR['calm'] = {'eyeBlink_L': 0.14, 'eyeBlink_R': 0.12, 'eyeSquint_L': 0.08, 'eyeSquint_R': 0.1}   # v3: relaxed lids, no stare
def face(name):
    kb = BODY.data.shape_keys.key_blocks
    for ex in EXPR.values():
        for k in ex:
            if k in kb: kb[k].value = 0.0
    for k, v in EXPR[name].items():
        if k in kb: kb[k].value = v


def bottle():
    import bmesh
    me = bpy.data.meshes.new('kw_bottle'); bm = bmesh.new()
    prof = [(0.0, 0.0), (0.0335, 0.0), (0.0350, 0.004), (0.0350, 0.20), (0.033, 0.215), (0.019, 0.228), (0.019, 0.236)]
    segs = 64; rings = [[bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)] for r, z in prof]
    for a, c in zip(rings, rings[1:]):
        for i in range(segs): bm.faces.new((a[i], a[(i + 1) % segs], c[(i + 1) % segs], c[i]))
    bm.faces.new(rings[-1][::-1]); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new('kw_bottle', me); S.collection.objects.link(o)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.021, depth=0.024, location=(0, 0, 0.247))
    c = bpy.context.active_object; c.name = 'kw_bottle_cap'; c.parent = o
    for p in c.data.polygons: p.use_smooth = True
    bv = c.modifiers.new('bv', 'BEVEL'); bv.width = 0.002; bv.segments = 3
    ms = bpy.data.materials.new('kw_steel'); ms.use_nodes = True; bs = principled(ms)
    bs.inputs['Base Color'].default_value = (0.75, 0.76, 0.77, 1); bs.inputs['Metallic'].default_value = 1.0
    bs.inputs['Roughness'].default_value = 0.3; bs.inputs['Anisotropic'].default_value = 0.6
    ms2 = bpy.data.materials.new('kw_cap_black'); ms2.use_nodes = True; b2 = principled(ms2)
    b2.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1); b2.inputs['Roughness'].default_value = 0.55
    o.data.materials.append(ms); c.data.materials.append(ms2)
    return o

GRIP = {'f_index': (52, 62, 40), 'f_middle': (55, 64, 42), 'f_ring': (58, 64, 42), 'f_pinky': (62, 62, 40), 'thumb': (18, 22, 28)}
def grip(s='R'):
    """power grip: fixed natural curls, then the bottle is fitted inside the fist (circle through the middle finger's
    three segment mid-points, minus finger half-thickness)"""
    for f, a in GRIP.items():
        for k, dg in zip(('01', '02', '03'), a): curl(f'{f}.{k}.{s}', CURL_SIGN * dg * float(E('BF_GRIPX', '0.45')))
    upd()
    def J(n): return RIG.matrix_world @ pb[n].head
    def T(n): return RIG.matrix_world @ pb[n].tail
    ax = (J(f'f_index.01.{s}') - J(f'f_pinky.01.{s}')).normalized()
    pts = [(J(f'f_middle.{k}.{s}') + T(f'f_middle.{k}.{s}')) / 2 for k in ('01', '02', '03')]
    e1 = (pts[0] - pts[2]); e1 = (e1 - ax * e1.dot(ax)).normalized(); e2 = ax.cross(e1)
    q = [V((p.dot(e1), p.dot(e2))) for p in pts]
    (ax_, ay), (bx, by), (cx, cy) = q
    dd = 2 * (ax_ * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax_ ** 2 + ay ** 2) * (by - cy) + (bx ** 2 + by ** 2) * (cy - ay) + (cx ** 2 + cy ** 2) * (ay - by)) / dd
    uy = ((ax_ ** 2 + ay ** 2) * (cx - bx) + (bx ** 2 + by ** 2) * (ax_ - cx) + (cx ** 2 + cy ** 2) * (bx - ax_)) / dd
    R = (q[0] - V((ux, uy))).length
    along = sum((p.dot(ax) for p in pts)) / 3
    c = e1 * ux + e2 * uy + ax * along
    r = R - 0.0095
    log('grip fit R', round(R, 4), 'bottle r', round(r, 4))
    zax = ax; xax = e1; yax = zax.cross(xax)
    sc = r / 0.035
    Mb = Matrix((xax, yax, zax)).transposed().to_4x4() @ Matrix.Diagonal((sc, sc, 1, 1)); Mb.translation = c - zax * 0.10
    return Mb


def bench(top):
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    o = bpy.context.active_object; o.name = 'kw_bench'
    o.scale = (1.5, 0.45, top); o.location = (0, 0, top / 2)
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = 0.012; bv.segments = 4
    m = bpy.data.materials.new('kw_bench_stone'); m.use_nodes = True; nt = m.node_tree; b = principled(m)
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 1.2,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    t = node(nt, 'ShaderNodeTexImage', image=img('large_grey_tiles_diff', True), projection='BOX', projection_blend=0.3)
    nt.links.new(mp.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.8
    o.data.materials.append(m)
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    return o


def build_scene():
    global BOT
    # kit look for Ben (heads_hg SKIN_TONE / OUTFIT_COLOR), applied at render time exactly as the kit does
    for n in bpy.data.materials['.Human'].node_tree.nodes:
        if n.type == 'GROUP' and n.node_tree and 'Skin_Tone' in n.node_tree.name:
            for k, v in (dict(Tone=float(E('BF_TONE', '0.55')), Redness=float(E('BF_RED', '0.75')), Saturation=float(E('BF_SAT', '1.6'))) if BODY.get('kw_v3') else dict(Tone=0.55, Redness=0.75, Saturation=1.6)).items():
                if k in n.inputs and not n.inputs[k].is_linked: n.inputs[k].default_value = v
    for n in (TEE.material_slots[0].material.node_tree.nodes if TEE else []):
        if CHAR == 'm_young_caucasian' and n.type == 'GROUP' and 'Main Color_C0' in n.inputs: n.inputs['Main Color_C0'].default_value = (0.62, 1.0, 0.84, 1.0)
    poses = {}
    pose_walk(); poses['walk'] = snap()
    pose_sit(); poses['sit'] = snap()
    upd(); dg = bpy.context.evaluated_depsgraph_get(); ev = JEANS.evaluated_get(dg); me = ev.to_mesh()
    hip = RIG.matrix_world @ pb['thigh.L'].head
    zs = [(ev.matrix_world @ v.co).z for v in me.vertices if abs((ev.matrix_world @ v.co).x) < 0.2 and hip.y - 0.05 < (ev.matrix_world @ v.co).y < hip.y + 0.25]
    ev.to_mesh_clear(); top = min(zs) + 0.004
    B = bench(top); B.location.y = hip.y + 0.17; B['kw_top'] = top
    log('sit: bench top', round(top, 3))
    pose_rest(); poses['rest'] = snap()
    sx = -1
    aim('upper_arm.R', (0.10 * sx, -0.18, -1)); aim('forearm.R', (0.22 * sx, -1, 0.10)); aim('hand.R', (0.12 * sx, -1, 0.06))
    BOT = bottle(); Mg = grip('R'); BOT.matrix_world = Mg; poses['grip'] = snap(); poses['grip']['bottle'] = [list(r) for r in Mg]
    import json; RIG['kw_poses'] = json.dumps(poses)
    apply_pose(poses['rest'])
    # floor at z=0: 3 m grey slabs, true scale
    fl = bpy.data.meshes.new('kw_floor'); SZ = 40.0
    fl.from_pydata([(-SZ / 2, -SZ / 2, 0), (SZ / 2, -SZ / 2, 0), (SZ / 2, SZ / 2, 0), (-SZ / 2, SZ / 2, 0)], [], [(0, 1, 2, 3)])
    fl.uv_layers.new(); uvd = fl.uv_layers[0].data
    for i, uvv in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uvd[i].uv = uvv
    F = bpy.data.objects.new('kw_floor', fl); S.collection.objects.link(F)
    mf = bpy.data.materials.new('kw_floor'); mf.use_nodes = True; nt = mf.node_tree; bf = principled(mf)
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (SZ / 3.0,) * 3
    mp.inputs['Location'].default_value = (0.37, 0.21, 0); nt.links.new(tc.outputs['UV'], mp.inputs[0])
    nt.links.new(TEXI(nt, 'large_grey_tiles_diff', mp.outputs[0], color=True).outputs[0], bf.inputs['Base Color'])
    put(nt, bf.inputs['Roughness'], MR(nt, TEXI(nt, 'large_grey_tiles_rough', mp.outputs[0]).outputs[0], 0, 1, 0.55, 0.95))
    nm = node(nt, 'ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
    nt.links.new(TEXI(nt, 'large_grey_tiles_nor_gl', mp.outputs[0]).outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bf.inputs['Normal'])
    fl.materials.append(mf)
    # indoor floor: oak boards (1.7 m tile), real scale
    fi = fl.copy(); FI = bpy.data.objects.new('kw_floor_in', fi); S.collection.objects.link(FI)
    mi = bpy.data.materials.new('kw_floor_in'); mi.use_nodes = True; nt = mi.node_tree; bi = principled(mi)
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (SZ / 1.7,) * 3
    nt.links.new(tc.outputs['UV'], mp.inputs[0])
    nt.links.new(TEXI(nt, 'wood_floor_diff', mp.outputs[0], color=True).outputs[0], bi.inputs['Base Color'])
    put(nt, bi.inputs['Roughness'], MR(nt, TEXI(nt, 'wood_floor_rough', mp.outputs[0]).outputs[0], 0, 1, 0.3, 0.7))
    nm = node(nt, 'ShaderNodeNormalMap'); nt.links.new(TEXI(nt, 'wood_floor_nor_gl', mp.outputs[0]).outputs[0], nm.inputs['Color'])
    nt.links.new(nm.outputs[0], bi.inputs['Normal']); fi.materials.clear(); fi.materials.append(mi)
    def world(name, strength, rot):
        w = bpy.data.worlds.new('kw_' + name); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
        o = node(nt, 'ShaderNodeOutputWorld'); bg = node(nt, 'ShaderNodeBackground'); bg.inputs['Strength'].default_value = strength
        et = node(nt, 'ShaderNodeTexEnvironment'); et.image = bpy.data.images.load(os.path.join(TEX, f'{name}_{HRES}.hdr'), check_existing=True)
        tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot))
        nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], et.inputs[0])
        nt.links.new(et.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0]); return w
    world('canary_wharf', float(E('BF_WOUT', '1.0')), float(E('BF_WROT', '20')))
    world('cayley_interior', float(E('BF_WIN', '1.6')), float(E('BF_WIROT', '120')))
    for nm_, size, col in (('kw_key', 1.4, (1.0, 0.96, 0.92)), ('kw_rim', 0.9, (0.92, 0.96, 1.0))):
        ld = bpy.data.lights.new(nm_, 'AREA'); ld.shape = 'DISK'; ld.size = size; ld.color = col
        o = bpy.data.objects.new(nm_, ld); S.collection.objects.link(o); o.visible_camera = False
    camd = bpy.data.cameras.new('kw_cam'); C = bpy.data.objects.new('kw_cam', camd); S.collection.objects.link(C); S.camera = C
    camd.sensor_fit = 'VERTICAL'; camd.sensor_height = 24.0; camd.dof.use_dof = True
    # render settings
    S.render.engine = 'CYCLES'; cy = S.cycles
    cy.samples = SAMPLES; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01; cy.use_denoising = True
    cy.max_bounces = 16; cy.diffuse_bounces = 6; cy.glossy_bounces = 6; cy.transmission_bounces = 12; cy.transparent_max_bounces = 64
    cy.volume_bounces = 0; cy.sample_clamp_indirect = 10.0; cy.blur_glossy = 0.5
    try: S.cycles_curves.shape = 'THICK'; S.cycles_curves.subdivisions = 3
    except Exception: pass
    S.render.resolution_x = 1080; S.render.resolution_y = 1920; S.render.resolution_percentage = 100
    S.view_settings.view_transform = 'AgX'
    try: S.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_depth = '8'


BUILT = 'kw_cam' in bpy.data.objects
if not BUILT:
    build_scene()
    SC = E('BF_SCENE')
    if SC:
        for d in list(bpy.data.worlds) + [o for o in bpy.data.objects if o.name.startswith('kw_')]: d.use_fake_user = True   # unused world was dropped on save (9 Dec pod)
        bpy.ops.wm.save_as_mainfile(filepath=SC, copy=True, compress=False); log('saved scene', SC, os.path.getsize(SC) // 1048576, 'MB')
    if E('BF_MODE') == 'build': log('BUILD ONLY DONE'); sys.exit(0)
import json
POSES = json.loads(RIG['kw_poses'])
BOT = bpy.data.objects['kw_bottle']; BENCH = bpy.data.objects['kw_bench']; CAM = bpy.data.objects['kw_cam']; camd = CAM.data
KEY = bpy.data.objects['kw_key']; RIM = bpy.data.objects['kw_rim']
FLOOR = bpy.data.objects['kw_floor']; FLOOR_IN = bpy.data.objects['kw_floor_in']
W_OUT = bpy.data.worlds['kw_canary_wharf']; W_IN = bpy.data.worlds['kw_cayley_interior']
cy = S.cycles; cy.samples = SAMPLES; S.render.resolution_percentage = PCT
S.view_settings.exposure = float(E('BF_EXPO', '0.0'))
if GPU:
    pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = t; pr.get_devices()
            if any(d.type == t for d in pr.devices): break
        except Exception: pass
    for d in pr.devices: d.use = d.type != 'CPU'
    cy.device = 'GPU'; log('gpu', pr.compute_device_type, [d.name for d in pr.devices if d.use])
    try: cy.denoiser = 'OPTIX'
    except Exception: pass
else:
    cy.device = 'CPU'
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
if E('BF_BORDER'):           # cheap full-res crop test: x0,y0,x1,y1 (0..1)
    x0, y0, x1, y1 = map(float, E('BF_BORDER').split(','))
    S.render.use_border = True; S.render.use_crop_to_border = True
    S.render.border_min_x, S.render.border_min_y, S.render.border_max_x, S.render.border_max_y = x0, y0, x1, y1

def place(o, target, az, el, dist):
    t = V(target); p = t + V((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))) * dist
    o.location = p; o.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler()

def wp(n): return RIG.matrix_world @ pb[n].head
def wt(n): return RIG.matrix_world @ pb[n].tail
FB = 'fb'
# name: world, floor, pose, face, target (fn), az, el, dist, lens, fstop, focus (fn), key az offset, light scale
VIEWLIST = [
    ('01_front', 'out', 'rest', 'calm', lambda: V((0, 0, 0.93)), 0, 4, 4.6, 50, 4.0, lambda: wp('neck') + V((0, -0.06, 0)), 40, 1.0),
    ('02_back', 'out', 'rest', 'calm', lambda: V((0, 0, 0.93)), 180, 4, 4.6, 50, 4.0, lambda: wp('neck') + V((0, 0.06, 0)), 40, 1.0),
    ('03_left', 'out', 'rest', 'calm', lambda: V((0, 0, 0.93)), 90, 4, 4.6, 50, 4.0, lambda: wp('neck'), 40, 1.0),
    ('04_right', 'out', 'rest', 'calm', lambda: V((0, 0, 0.93)), -90, 4, 4.6, 50, 4.0, lambda: wp('neck'), -40, 1.0),
    ('05_threequarter', 'out', 'rest', 'calm', lambda: V((0, 0, 0.93)), 35, 4, 4.6, 50, 4.0, lambda: wp('neck') + V((0, -0.06, 0)), 40, 1.0),
    ('06_face', 'in', 'rest', 'calm', lambda: EYE() + V((0, 0, -0.035)), 12, 2, 1.50, 85, 2.4, lambda: EYE() + V((0, -0.012, 0)), 38, 0.5),
    ('07_hand_relaxed', 'in', 'rest', 'calm', lambda: wp('f_middle.02.R') + V((0, 0, 0.03)), -35, 6, 1.25, 100, 5.0, lambda: wp('f_middle.02.R'), -30, 0.5),
    ('08_hand_grip', 'in', 'grip', 'calm', lambda: Matrix(POSES['grip']['bottle']) @ V((0, 0, 0.10)), -60, 10, 1.25, 100, 5.0, lambda: wp('f_middle.02.R'), -30, 0.5),
    ('09_clothes', 'out', 'rest', 'calm', lambda: V((0, 0, 1.06)), 28, 3, 1.95, 50, 4.0, lambda: V((0, -0.11, 1.2)), 40, 0.8),
    ('10_smile', 'in', 'rest', 'smile', lambda: EYE() + V((0, 0, -0.035)), 28, 2, 1.50, 85, 2.4, lambda: EYE() + V((0, -0.012, 0)), 38, 0.5),
    ('11_talking', 'in', 'rest', 'talk', lambda: EYE() + V((0, 0, -0.035)), -25, 2, 1.50, 85, 2.4, lambda: EYE() + V((0, -0.012, 0)), -38, 0.5),
    ('12_surprised', 'in', 'rest', 'surprised', lambda: EYE() + V((0, 0, -0.035)), 15, 2, 1.50, 85, 2.4, lambda: EYE() + V((0, -0.012, 0)), 38, 0.5),
    ('13_sitting', 'out', 'sit', 'calm', lambda: V((0, -0.2, 0.68)), 32, 6, 3.9, 50, 4.0, lambda: wp('neck'), 40, 1.0),
    ('14_walking', 'out', 'walk', 'calm', lambda: V((0, 0, 0.93)), 62, 4, 4.6, 50, 4.0, lambda: wp('neck'), 40, 1.0),
    ('15_hair', 'in', 'rest', 'calm', lambda: wp('head') + V((0, 0.0, 0.15)), 35, 25, 1.10, 85, 3.5, lambda: wp('head') + V((0, -0.05, 0.16)), 30, 0.5),
    ('16_shoes', 'out', 'rest', 'calm', lambda: V((0, -0.05, 0.06)), 25, 14, 1.50, 70, 4.5, lambda: V((0.0, -0.08, 0.06)), 40, 0.7),
    ('17_neck_collar', 'in', 'rest', 'calm', lambda: wp('neck') + V((0, 0.05, 0.03)), 165, 8, 1.35, 100, 4.0, lambda: wp('neck') + V((0, 0.07, 0.02)), -40, 0.5),
    ('19_face_front_2x', 'in', 'rest', 'calm', lambda: EYE() + V((0, 0, -0.035)), 0, 2, 1.50, 85, 2.4, lambda: EYE() + V((0, -0.012, 0)), 38, 0.5),
    ('20_face_34_2x', 'in', 'rest', 'calm', lambda: EYE() + V((0, 0, -0.035)), 35, 2, 1.50, 85, 2.4, lambda: EYE() + V((0, -0.012, 0)), 38, 0.5),
    # AI-photo match step 1 (camera + light only): head-and-shoulders, 85 mm at eye height, f/2, outdoor shade HDRI, soft key front-left
    ('21_portrait_front', 'pt', 'rest', 'calm', lambda: EYE() + V((0, 0, -float(E('BF_PTDROP', '0.056')))), 0, 0, float(E('BF_PTDIST', '1.52')), 85, float(E('BF_PTF', '2.0')), lambda: EYE() + V((0, -0.012, 0)), -40, 0.5),
    ('22_portrait_34', 'pt', 'rest', 'calm', lambda: EYE() + V((0, 0, -float(E('BF_PTDROP', '0.056')))), 35, 0, float(E('BF_PTDIST', '1.52')), 85, float(E('BF_PTF', '2.0')), lambda: EYE() + V((0, -0.012, 0)), -40, 0.5),
    ('18_indoor_full', 'in', 'rest', 'calm', lambda: V((0, 0, 0.93)), 22, 4, 4.6, 50, 3.2, lambda: wp('neck') + V((0, -0.06, 0)), 40, 0.7),
]
def EYE(): return (wp('eyeball.L') + wp('eyeball.R')) / 2
_LOOK0 = S.view_settings.look
def W_PT():
    if 'kw_portrait' in bpy.data.worlds: return bpy.data.worlds['kw_portrait']
    w = bpy.data.worlds.new('kw_portrait'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    o = node(nt, 'ShaderNodeOutputWorld'); bg = node(nt, 'ShaderNodeBackground'); bg.inputs['Strength'].default_value = float(E('BF_PTW', '1.0'))
    et = node(nt, 'ShaderNodeTexEnvironment'); et.image = bpy.data.images.load(os.path.join(TEX, E('BF_PTHDR', 'killesberg_park_2k.hdr')), check_existing=True)
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(float(E('BF_PTROT', '0'))))
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], et.inputs[0]); nt.links.new(et.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0])
    log('portrait world', E('BF_PTHDR', 'killesberg_park_2k.hdr'), 'strength', bg.inputs['Strength'].default_value); return w
def portrait_look(on):
    vs = S.view_settings
    try: vs.look = E('BF_PTLOOK', 'AgX - Base Contrast') if on else _LOOK0
    except Exception: pass
    vs.use_curve_mapping = on
    if on:   # slight warm white balance like the photo: white level >1 on blue, <1 on red
        wb = [float(x) for x in E('BF_PTWB', '0.97,1.0,1.06').split(',')]
        vs.curve_mapping.white_level = wb; vs.curve_mapping.update()
os.makedirs(OUT, exist_ok=True)
for (nm, wn, pose, fc, tg, az, el, dist, lens, fs, fo, kaz, lx) in VIEWLIST:
    if VIEWS != 'all' and not any(v in nm for v in VIEWS.split(',')): continue
    S.world = W_OUT if wn == 'out' else (W_PT() if wn == 'pt' else W_IN)
    FLOOR.hide_render = wn != 'out'; FLOOR_IN.hide_render = wn != 'in'
    portrait_look(wn == 'pt')
    apply_pose(POSES[pose]); face(fc)
    BOT.hide_render = pose != 'grip'; BENCH.hide_render = pose != 'sit'
    for c in BOT.children: c.hide_render = BOT.hide_render
    if pose == 'grip': BOT.matrix_world = Matrix(POSES['grip']['bottle'])
    upd()
    tgt = tg(); foc = fo()
    camd.lens = lens; camd.dof.aperture_fstop = fs
    place(CAM, tgt, az, el, dist); camd.dof.focus_distance = (CAM.location - V(foc)).length
    close = lens >= 85
    place(KEY, tgt, az + kaz, 30 if close else 35, 2.2 if close else 3.4)
    place(RIM, tgt, az + (165 if kaz > 0 else -165), 25, 2.4 if close else 3.6)
    KEY.data.energy = 320.0 * lx * float(E('BF_KEYX', '1')); RIM.data.energy = 260.0 * lx * float(E('BF_RIMX', '1'))
    KEY.data.size = 1.4; RIM.data.size = 0.9; KEY.data.color = (1.0, 0.96, 0.92); RIM.data.color = (0.92, 0.96, 1.0)
    if wn == 'pt':   # soft daylight key front-left (camera left), gentle broad fill front-right, NO rim
        place(KEY, tgt, az + kaz, 22, 2.0); KEY.data.size = 2.6; KEY.data.color = (1.0, 0.95, 0.88); KEY.data.energy = float(E('BF_PTKEY', '150'))
        place(RIM, tgt, az + 55, 5, 2.6); RIM.data.size = 3.0; RIM.data.color = (1.0, 0.98, 0.95); RIM.data.energy = float(E('BF_PTFILL', '40'))
    S.render.resolution_percentage = PCT * (2 if nm.endswith('_2x') else 1)
    S.render.filepath = os.path.join(OUT, nm + '.png')
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    log('rendered', nm, f'{time.time() - t0:.1f}s')
log('ALL VIEWS DONE')
