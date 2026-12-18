"""Kinda Wild Films NEW15 - Try This: the ring finger lock (fold the middle finger under, the ring finger will not lift).
First "Try This" Short (extra, posted Fri 18 Dec 2026).  Remy leads.  Facts and sources: kindawild/new15_ringfinger/facts.md.
The hand is Remy's own HG hand (hg_motion desk pose), re-posed here per frame: wrist tilted up, middle finger folded under
with its middle phalanx on the desk, the other finger pads solved onto the desk top (bone line + pad radius), then the
lifts (thumb / index / pinky up 30-35 deg, ring only strains: 2-5 deg tremble).
X-ray shots: the same hand with a see-through skin and the extensor system drawn from the live bones each frame:
extensor digitorum belly + its four tendons (white), its own extensors for thumb / index / pinky (gold), the juncturae
tendinum bands between middle-ring and ring-pinky (pink -> red when they pin the ring finger), stylised phalanges.
"""
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
_lines = [l.strip() for l in open(os.path.join(HERE, 'ep_ringfinger.txt')) if l.strip()]
GAP = 0.18; BEAT = 1.2          # the deliberate "try it now" beat after "three, two, one" (visible countdown)
try:
    _d = json.load(open(os.path.join(HERE, 'ep_ringfinger.vo.json')))['durations']
    _t4 = sum(_d[:2]) + 1 * GAP + BEAT
except Exception: _t4 = None
ep = KW.Episode('ep_ringfinger', injury='fold your middle finger', music='ice_flow', gap=GAP,
                voice_lines=[((_t4 if i == 2 else None), l) for i, l in enumerate(_lines)])
ep.tts_say = {6: ep.lines_text[6].replace('1857', 'eighteen fifty-seven')}
remy = ep.person('Remy', 'civilian', 'cast-remy', gender='m', age='young', race='black', hair='short02', tee='skyblue')
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.strip("?.,!':").lower()) if w.strip("?.,!':").lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
def lab(t, at, dur=1.2, y=0.84, color='yellow', **k): return KW.fx.label(t, at=max(0.0, at), pos=(0.5, y), dur=max(0.35, dur), color=color, **k)
desk = lambda face='focus', **k: KW.pose('sit', at='desk', face=face, **dict(dict(head=(30, -14, 0)), **k))
ep.sound(0.0, 'thud', 1.0); ep.sound(0.04, 'tick', 0.8)

# ---- shot starts ---------------------------------------------------------------------------------------------------------
T = dict(hook_hand=0.0, xray_hook=1.0, fold_demo=1.95, knuckle=W(0, 'knuckle') - 0.1,
         lift_ip=W(1, 'lift') - 0.05, lift_pinky=W(1, 'pinky,') - 0.12,
         count=W(1, 'three,') - 0.12, try_beat=W(1, 'one!') + 0.42,
         remy_stuck=L(2) - 0.08, xray_stuck=W(2, 'has') - 0.12,
         xray_shared=L(3) - 0.08, xray_bands=W(3, 'and') - 0.08,
         xray_fold=L(4) - 0.08, xray_pin=W(4, 'and') - 0.08,
         xray_own=W(4, 'down.') + 0.05, xray_own2=W(5, 'pinky') - 0.1,
         remy_piano=L(6) - 0.08, xray_cut=W(6, 'had') - 0.1,
         friend_hand=W(6, 'ring') - 0.1)
def nx(name):
    ks = list(T); i = ks.index(name); return T[ks[i + 1]] if i + 1 < len(ks) else ep.duration
def dd(name): return nx(name) - T[name]
def rel(i, w, name): return W(i, w) - T[name]
F = lambda t: int(round(t * 24))
ep.blinks = {'Remy': [F(T['remy_stuck']) + 14, F(T['remy_piano']) + 20]}

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def pulse(t, t0, up=0.18, hold=0.32, down=0.22):
    """0 -> 1 -> 0 lift of one finger starting at absolute t0"""
    return ease((t - t0) / up) * (1 - ease((t - t0 - up - hold) / down))

HAND_SHOTS = {'hook_hand', 'fold_demo', 'knuckle', 'lift_ip', 'lift_pinky', 'count', 'try_beat', 'friend_hand'}
XRAY_SHOTS = {'xray_free', 'xray_hook', 'xray_stuck', 'xray_shared', 'xray_bands', 'xray_fold', 'xray_pin', 'xray_own', 'xray_own2', 'xray_cut'}
# camera per hand shot: (view, dist scale at start, at end, lens)
HCAM = {'hook_hand': ('demo', 1.0, 0.9, 40), 'fold_demo': ('demo', 1.0, 1.0, 40), 'knuckle': ('demo', 1.0, 1.0, 40),
        'lift_ip': ('demo', 1.0, 1.0, 40), 'lift_pinky': ('demo', 1.0, 1.0, 40), 'count': ('demo', 0.88, 0.88, 40),
        'try_beat': ('demo', 0.88, 0.88, 40), 'friend_hand': ('demo', 1.0, 1.0, 40),
        'xray_hook': ('xtop', 1.0, 0.92, 40), 'xray_stuck': ('xtop', 0.95, 0.86, 40), 'xray_shared': ('xarm', 1.0, 0.92, 35),
        'xray_bands': ('xknk', 1.0, 0.90, 45), 'xray_fold': ('xside', 1.0, 0.92, 45), 'xray_pin': ('xknk', 0.95, 0.86, 45),
        'xray_own': ('xtop', 1.0, 0.92, 40), 'xray_own2': ('xside', 1.0, 0.92, 45), 'xray_cut': ('xknk', 1.0, 0.88, 45), 'xray_free': ('xtop', 1.0, 0.92, 40)}

def lifts(t, sh):
    """finger states at absolute t: dict(fold 0..1, thumb, index, pinky 0..1 lift, ring 0..1 strain, free 0..1 ring lifts)"""
    n = sh.name; u = t - sh.t
    s = dict(fold=1.0, thumb=0.0, index=0.0, pinky=0.0, ring=0.0, free=0.0, cut=0.0)
    if n in ('hook_hand', 'xray_hook', 'friend_hand'): s['ring'] = 1.0
    if n == 'fold_demo': s['fold'] = ease((t - (T['fold_demo'] + 0.12)) / 0.6)
    if n in ('knuckle', 'lift_ip', 'lift_pinky'):
        s['thumb'] = pulse(t, W(1, 'thumb,') - 0.14, hold=0.42, down=0.2); s['index'] = pulse(t, W(1, 'index,') - 0.12, hold=0.48, down=0.2)
        s['pinky'] = pulse(t, W(1, 'pinky,') - 0.12, hold=0.5, down=0.2)
    if n == 'count': s['ring'] = ease((t - (W(1, 'one!') + 0.05)) / 0.2)
    if n in ('try_beat', 'remy_stuck', 'xray_stuck', 'xray_pin'): s['ring'] = 1.0
    if n == 'xray_fold':
        s['fold'] = 0.35 + 0.65 * ease((t - (L(4) + 0.1)) / 0.7); s['ring'] = ease((t - (L(4) + 0.8)) / 0.2)
    if n in ('xray_own', 'xray_own2'):
        s['thumb'] = pulse(t, W(5, 'thumb,') - 0.1, hold=0.4); s['index'] = pulse(t, W(5, 'index') - 0.1, hold=0.4); s['pinky'] = pulse(t, W(5, 'pinky') - 0.1, hold=0.9)
    if n == 'xray_free': s['cut'] = 1.0; s['free'] = ease((t - (W(6, 'freeing') - 0.1)) / 0.4)
    if n == 'xray_cut':
        s['cut'] = ease((t - (W(6, 'cut,') - 0.05)) / 0.25)
        s['free'] = ease((t - (W(6, 'freeing') - 0.05)) / 0.3)
    return s

R = {}
FINGERS = ('f_index', 'f_middle', 'f_ring', 'f_pinky')

def _G(rt): return rt.actors[remy].p.hg

def _base(rt):
    """the hg_motion desk hand of this frame -> (W wrist, R0 rot, s scale, zt desk top, Lp, Fp, Up)"""
    import hg_motion as H_
    G = _G(rt); st = H_._state(G); rig = G.rig
    Hc = rig.matrix_world @ rig.pose.bones['hand.R'].matrix
    s = Hc.col[1].to_3d().length; R0 = H_._rot(Hc); W0 = Hc.translation.copy()
    Lp, Fp, Up = H_._person_axes(G.p)
    if 'zt' not in R:
        cur = H_._cur(G); dk = H_._desk_top(rt, G, cur['spine.003'].translation, Fp, Up)
        R['zt'] = dk[0] if dk else W0.z - 0.03
        print('ep_ringfinger: desk top', round(R['zt'], 4), 'wrist z', round(W0.z, 4), 'scale', round(s, 3))
    return G, st, W0, R0, s, R['zt'], Lp, Fp, Up

def _rotabout(out, names, p, q):
    from mathutils import Matrix
    M = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Translation(-p)
    for nm in names: out[nm] = M @ out[nm]

def _solve_hand(rt, t, sh):
    """-> (out world matrices, palmar vectors per bone, G, st, s, zt).  Pure math on the bone matrices (no depsgraph)."""
    import hg_motion as H_
    from mathutils import Vector as V, Matrix, Quaternion
    G, st, W0, R0, s, zt, Lp, Fp, Up = _base(rt)
    k = s / 0.873; ln = lambda b: G.rig.data.bones[f'{b}.R'].length * s
    S = lifts(t, sh)
    pn0 = (R0 @ st.pn['R']).normalized(); hz = (R0 @ st.ax['R']).normalized()
    y0 = R0.col[1].normalized()
    ax = hz if (Matrix.Rotation(0.1, 3, hz) @ y0).z > y0.z else -hz          # +tilt lifts the knuckles
    rpad = 0.0075 * k; rk = 0.0085 * k
    fold = S['fold']
    MID = (8 + 74 * fold, 10 + 96 * fold, 6 + 34 * fold)        # middle MCP / PIP / DIP flex (deg)
    def build(tau, mcp):
        Rh = Matrix.Rotation(math.radians(tau), 3, ax) @ R0
        out = {'hand.R': H_._M(Rh, W0, s)}
        fq = {b: Quaternion() for b in H_.FING}
        H_._close(st, 'R', fq, 0.55)
        H_._fk(G, st, 'R', out, Rh, fq)
        pal = {}
        pv0 = (Rh @ st.pn['R']).normalized()
        for f in FINGERS + ('thumb',):
            pv = pv0.copy() if f != 'thumb' else V((0, 0, -1))
            ang = MID if f == 'f_middle' else ((mcp[f],) + ((24, 12) if f != 'thumb' else (10, 8)))
            chain = [f'{f}.0{j}.R' for j in (1, 2, 3)]
            for j, a in enumerate(ang):
                nm = chain[j]; y = out[nm].col[1].to_3d().normalized()
                A = y.cross(pv)
                if A.length < 1e-6: continue
                q = Quaternion(A.normalized(), math.radians(a))
                _rotabout(out, chain[j:], out[nm].translation.copy(), q)
                pv = (q.to_matrix() @ pv).normalized()
                pal[nm] = pv.copy()
            for j in range(3):
                if chain[j] not in pal: pal[chain[j]] = pv.copy()
        for b in ('palm.01', 'palm.02', 'palm.03', 'palm.04'): pal[f'{b}.R'] = pv0
        pal['hand.R'] = pv0
        return out, pal
    def tip(out, pal, f):
        b = f'{f}.03.R'; M = out[b]
        return M.translation + M.col[1].to_3d() * G.rig.data.bones[b].length * 0.85 + pal[b] * rpad
    def mid_clear(out, pal):
        zs = []
        for b in ('f_middle.02.R', 'f_middle.03.R'):
            M = out[b]; y = M.col[1].to_3d()
            for x in (0.0, 0.5, 1.0):
                p = M.translation + y * G.rig.data.bones[b].length * x - pal[b] * rk
                zs.append(p.z)
        M = out['f_middle.01.R']; zs.append((M.translation + M.col[1].to_3d() * G.rig.data.bones['f_middle.01.R'].length - pal['f_middle.01.R'] * rk).z)
        return min(zs) - zt
    mcp0 = {f: 10.0 for f in FINGERS + ('thumb',)}
    # wrist tilt: the folded middle finger's knuckle / middle phalanx rests on the desk (no lower, no float)
    def clear(tau): o, p = build(tau, mcp0); return mid_clear(o, p)
    lo, hi = -12.0, 50.0
    if fold < 0.55 and clear(0.0) >= 0: tau = 0.0
    else:
        for _ in range(18):
            m = (lo + hi) / 2
            if clear(m) < 0: lo = m
            else: hi = m
        tau = hi
    # each other finger: MCP flex so its pad is on the desk top
    mcp = dict(mcp0)
    for f in ('f_index', 'f_ring', 'f_pinky', 'thumb'):
        a, b_ = -35.0, 95.0
        for _ in range(16):
            m = (a + b_) / 2; mcp[f] = m; o, p = build(tau, mcp)
            if tip(o, p, f).z > zt: a = m
            else: b_ = m
        mcp[f] = (a + b_) / 2
    if fold < 1.0 and 'f_middle' in mcp: pass
    # lifts (extension at the knuckle) and the ring finger's strain
    wob = math.sin(2 * math.pi * 7.0 * t) * 0.5 + math.sin(2 * math.pi * 11.3 * t) * 0.25
    if sh.name in HAND_SHOTS:     # demo hand: each lift raises the fingertip ~2-3 cm off the desk; the ring finger only trembles
        mcp['thumb'] -= 26 * S['thumb']; mcp['f_index'] -= 32 * S['index']; mcp['f_pinky'] -= 28 * S['pinky']
        mcp['f_ring'] -= S['ring'] * (3.2 + 2.2 * wob)
    else:
        lm = 1.55 if sh.name == 'lift_ip' else 1.0
        mcp['thumb'] -= 30 * lm * S['thumb']; mcp['f_index'] -= 34 * lm * S['index']; mcp['f_pinky'] -= 32 * lm * S['pinky']
        mcp['f_ring'] -= S['ring'] * (2.6 + 1.6 * wob) + 34 * S['free']
    out, pal = build(tau, mcp)
    return out, pal, G, st, s, zt

def pose_hand(rt, t, sh):
    out, pal, G, st, s, zt = _solve_hand(rt, t, sh)
    rig = G.rig; Ri = rig.matrix_world.inverted()
    if st.snap is None: st.snap = {}
    for nm, Mw in out.items():
        pb = rig.pose.bones[nm]
        if nm not in st.snap: st.snap[nm] = pb.matrix_basis.copy()
        for c in pb.constraints:
            if c.name == 'kw_follow': c.mute = True
        pb.matrix = Ri @ Mw
    R['out'] = out; R['pal'] = pal; R['s'] = s
    return out, pal

# ---- x-ray: see-through skin + tendons from the live bones -----------------------------------------------------------------
def _emat(name, col, strength, alpha=1.0):
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = strength
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.35
    ad = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(b.outputs[0], ad.inputs[0]); nt.links.new(e.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], o.inputs['Surface'])
    return m, e

def _skin_mat():
    import bpy
    m = bpy.data.materials.new('rf_xray_skin'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.45
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0.55, 0.78, 1.0, 1); em.inputs['Strength'].default_value = 0.9
    mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'MULTIPLY_ADD'; mt.inputs[1].default_value = 0.75; mt.inputs[2].default_value = 0.06
    nt.links.new(lw.outputs['Facing'], mt.inputs[0])
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mt.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs['Surface'])
    try: m.blend_method = 'BLEND'
    except Exception: pass
    return m

def _curve(name, n, mat, coll):
    import bpy
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(n - 1)
    ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob

def _smooth(pts, n):
    """Catmull-Rom through pts (Vectors) -> n points"""
    from mathutils import Vector as V
    P = [pts[0] * 2 - pts[1]] + list(pts) + [pts[-1] * 2 - pts[-2]]
    out = []; m = len(pts) - 1
    for i in range(n):
        x = i / (n - 1) * m; k = min(int(x), m - 1); u = x - k
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u))
    return out

def _set(ob, pts, radii):
    sp = ob.data.splines[0]
    for i, (p, r) in enumerate(zip(pts, radii)):
        sp.points[i].co = (p.x, p.y, p.z, 1.0); sp.points[i].radius = r

NP = 28
def build(rt):
    import bpy, kwlib as Lb
    c = Lb.coll('rf_xray'); R['c'] = c
    R['skin'] = _skin_mat()
    R['m'] = {}
    for key, col, st_ in (('ed', (0.95, 0.95, 0.90), 1.6), ('ring', (0.95, 0.95, 0.90), 1.6), ('own', (1.0, 0.72, 0.12), 1.8),
                          ('band', (1.0, 0.35, 0.65), 2.0), ('belly', (0.85, 0.18, 0.16), 0.9), ('bone', (0.92, 0.88, 0.78), 0.35)):
        R['m'][key] = _emat('rf_' + key, col, st_)
    R['ed'] = {f: _curve(f'rf_ed_{f}', NP, R['m']['ring' if f == 'f_ring' else 'ed'][0], c) for f in FINGERS}
    R['own'] = {f: _curve(f'rf_own_{f}', NP, R['m']['own'][0], c) for f in ('f_index', 'f_pinky', 'thumb')}
    R['band'] = [_curve(f'rf_band{i}', 8, R['m']['band'][0], c) for i in range(4)]      # (middle-ring, ring-pinky) x 2 halves
    R['belly'] = _curve('rf_belly', NP, R['m']['belly'][0], c)
    R['bones'] = {}
    for f in FINGERS + ('thumb',):
        for j in (1, 2, 3): R['bones'][f'{f}.0{j}.R'] = _curve(f'rf_bone_{f}{j}', 6, R['m']['bone'][0], c)
    for j in (1, 2, 3, 4): R['bones'][f'palm.0{j}.R'] = _curve(f'rf_bone_palm{j}', 6, R['m']['bone'][0], c)
    c.hide_render = True
ep.build_hook = build

def _xray(rt, t, sh, out, pal):
    from mathutils import Vector as V
    G = _G(rt); rig = G.rig; s = R['s']; k = s / 0.873
    Mw = rig.matrix_world
    Fa = Mw @ rig.pose.bones['forearm.R'].matrix
    E = Fa.translation; Wr = out['hand.R'].translation
    dors_h = -pal['hand.R']
    fa = (Wr - E); dorsal = dors_h - fa.normalized() * dors_h.dot(fa.normalized()); dorsal = dorsal.normalized()
    side = fa.normalized().cross(dorsal).normalized()          # across the forearm
    thumb_side = side if (out['thumb.01.R'].translation - Wr).dot(side) > 0 else -side
    def fpt(x, d, lat=0.0): return E + fa * x + dorsal * d * k + thumb_side * lat * k
    def bpt(b, x, d):
        M = out[b]; return M.translation + M.col[1].to_3d() * rig.data.bones[b].length * x - pal[b] * d * k
    S = lifts(t, sh); n = sh.name; u = t - sh.t
    # glow per group
    g = dict(ed=1.4, ring=1.4, own=0.9, band=1.2, belly=0.6, bone=0.30)
    ring_col = (0.95, 0.95, 0.90); band_col = (1.0, 0.35, 0.65)
    if n in ('xray_hook', 'xray_stuck', 'xray_pin', 'xray_fold'):
        ring_col = (1.0, 0.12, 0.08); g['ring'] = 2.4 + 0.8 * math.sin(t * 9)
    if n == 'xray_shared':
        g['belly'] = 1.0 + 1.4 * ease((u - 0.2) / 0.5); g['ed'] = g['ring'] = 1.4 + 1.2 * ease((u - 0.4) / 0.5)
    if n in ('xray_bands', 'xray_pin', 'xray_fold', 'xray_cut'): g['band'] = 3.2 + 0.8 * math.sin(t * 8)
    if n in ('xray_pin', 'xray_fold'): band_col = (1.0, 0.15, 0.10)
    if n in ('xray_own', 'xray_own2'): g['own'] = 3.0 + 0.6 * math.sin(t * 8); g['ed'] = g['ring'] = 0.8
    for key in g:
        R['m'][key][1].inputs['Strength'].default_value = g[key]
    R['m']['ring'][1].inputs['Color'].default_value = (*ring_col, 1); R['m']['band'][1].inputs['Color'].default_value = (*band_col, 1)
    # extensor digitorum belly on the back of the forearm
    bp = [fpt(x, 0.020 + 0.006 * math.sin(math.pi * x), -0.004) for x in [0.05 + 0.75 * i / 7 for i in range(8)]]
    sm = _smooth(bp, NP); _set(R['belly'], sm, [0.0035 * k + 0.0085 * k * math.sin(math.pi * min(1, i / (NP - 1) * 1.05)) ** 0.8 for i in range(NP)])
    # tendons: from the belly end across the wrist to each finger's middle / end bone (extensor hood)
    lat = {'f_index': 0.010, 'f_middle': 0.003, 'f_ring': -0.004, 'f_pinky': -0.011}
    knk = {}
    for f in FINGERS:
        pts = [fpt(0.78, 0.019, -0.004 + lat[f] * 0.2), fpt(0.97, 0.014, lat[f] * 0.6)]
        b1 = f'{f}.01.R'; h1 = out[b1].translation - pal[b1] * 0.0085 * k
        pts += [Wr.lerp(h1, 0.45) - pal['hand.R'] * 0.011 * k, Wr.lerp(h1, 0.82) - pal['hand.R'] * 0.010 * k, h1]
        pts += [bpt(b1, 0.5, 0.0075), bpt(f'{f}.02.R', 0.0, 0.0072), bpt(f'{f}.02.R', 0.55, 0.0065), bpt(f'{f}.03.R', 0.15, 0.006)]
        knk[f] = (Wr.lerp(h1, 0.62) - pal['hand.R'] * 0.0105 * k, Wr.lerp(h1, 0.80) - pal['hand.R'] * 0.010 * k)
        sm = _smooth(pts, NP); _set(R['ed'][f], sm, [0.0016 * k] * NP)
    # own extensors: index (extensor indicis), pinky (extensor digiti minimi), thumb (extensor pollicis longus)
    for f, x0, la in (('f_index', 0.45, 0.006), ('f_pinky', 0.25, -0.016), ('thumb', 0.40, 0.014)):
        b1 = f'{f}.01.R'
        pts = [fpt(x0, 0.016, la), fpt(0.97, 0.013, la + (0.004 if f != 'f_pinky' else -0.002))]
        h1 = out[b1].translation - pal[b1] * 0.008 * k
        if f == 'thumb': pts += [Wr.lerp(h1, 0.5) - pal['hand.R'] * 0.006 * k, h1, bpt('thumb.02.R', 0.5, 0.006), bpt('thumb.03.R', 0.2, 0.005)]
        else:
            o_ = thumb_side * (0.0022 if f == 'f_index' else -0.0022) * k
            pts += [Wr.lerp(h1, 0.45) - pal['hand.R'] * 0.0115 * k + o_, Wr.lerp(h1, 0.85) - pal['hand.R'] * 0.0105 * k + o_, h1 + o_, bpt(b1, 0.5, 0.008) + o_]
        sm = _smooth(pts, NP); _set(R['own'][f], sm, [0.0013 * k] * NP)
    # juncturae tendinum: oblique bands from the ring tendon (closer to the wrist) to the middle / pinky tendons
    cut = S['cut']
    for i, (a, b) in enumerate((('f_ring', 'f_middle'), ('f_ring', 'f_pinky'))):
        A = knk[a][0]; B = knk[b][1]
        for h in (0, 1):
            ob = R['band'][2 * i + h]
            if h == 0: p0, p1 = A, A.lerp(B, 0.5 - 0.22 * cut)
            else: p0, p1 = B, A.lerp(B, 0.5 + 0.22 * cut)
            pts = [p0.lerp(p1, j / 7) - pal['hand.R'] * 0.0004 * k * math.sin(math.pi * j / 7) for j in range(8)]
            _set(ob, pts, [0.0020 * k * (1 - 0.35 * (j / 7) * cut) for j in range(8)])
    # stylised bones (phalanges, metacarpals) along the bone lines
    for b, ob in R['bones'].items():
        M = out[b] if b in out else None
        if M is None: continue
        L_ = rig.data.bones[b].length * s; y = M.col[1].to_3d().normalized()
        pts = [M.translation + y * L_ * (0.06 + 0.88 * j / 5) for j in range(6)]
        r0 = (0.0042 if 'palm' in b else (0.0040 if b.endswith('1.R') else 0.0034)) * k
        _set(ob, pts, [r0 * (1.15 if j in (0, 5) else 0.8) for j in range(6)])

def _skin(rt, on):
    G = _G(rt); ob = G.body
    if on and 'rf_mats' not in R:
        R['rf_mats'] = [sl.material for sl in ob.material_slots]
        for sl in ob.material_slots: sl.material = R['skin']
    elif not on and 'rf_mats' in R:
        for sl, m in zip(ob.material_slots, R.pop('rf_mats')): sl.material = m

MK_COL = dict(yellow=(1.0, 0.80, 0.05), red=(1.0, 0.10, 0.06), green=(0.15, 0.95, 0.25))
def _mk_build():
    import bpy, kwlib as Lb
    c = Lb.coll('rf_marks'); R['mk'] = {}
    for key in ('a', 'b'):
        m, e = _emat('rf_mk_' + key, MK_COL['yellow'], 2.5)
        ob = _curve('rf_mk_' + key, 41, m, c); ob.visible_diffuse = ob.visible_glossy = False
        R['mk'][key] = (ob, e)
def _mk_plan(t, sh):
    """-> list of (point name, colour) circles for this frame (hand shots only)"""
    n = sh.name; S = lifts(t, sh); o = []
    if n in ('hook_hand', 'count', 'try_beat', 'friend_hand'):
        if n != 'count' or t > W(1, 'three,') - 0.1: o.append(('ring', 'red'))
    if n == 'fold_demo' and t > T['fold_demo'] + 0.5: o.append(('mid', 'yellow'))
    if n == 'knuckle':
        o.append(('mid', 'yellow'))
    if n == 'lift_ip' and S['thumb'] > 0.05: o.append(('thumb', 'green'))
    if n == 'lift_pinky' and t > W(1, 'ring') - 0.15: o.append(('ring', 'yellow'))
    if n in ('lift_ip', 'lift_pinky'):
        if S['index'] > 0.05: o.append(('f_index', 'green'))
        if S['pinky'] > 0.05: o.append(('f_pinky', 'green'))
    return o[:2]
def _mk_place(rt, t, sh, out):
    import bpy
    from mathutils import Vector as V
    G = _G(rt); rig = G.rig; cam = bpy.context.scene.camera
    plan = _mk_plan(t, sh) if cam is not None else []
    keys = ('a', 'b')
    for i, key in enumerate(keys):
        ob, e = R['mk'][key]
        if i >= len(plan): ob.hide_render = True; continue
        nm, col = plan[i]
        if nm == 'mid': C = out['f_middle.02.R'].translation.copy()
        else:
            f = 'f_ring' if nm == 'ring' else nm; b = f + '.03.R'; M = out[b]
            C = M.translation + M.col[1].to_3d() * rig.data.bones[b].length * R['s'] * 0.55
        Mc = cam.matrix_world; P0 = Mc.translation; rx = Mc.col[0].to_3d().normalized(); uy = Mc.col[1].to_3d().normalized()
        kk = 0.85; Cn = P0 + (C - P0) * kk; dist = (C - P0).length
        r = (0.017 if nm == 'mid' else 0.013) * kk * (1.0 + 0.06 * math.sin(t * 10))
        pts = [Cn + (rx * math.cos(2 * math.pi * j / 40) + uy * math.sin(2 * math.pi * j / 40)) * r for j in range(41)]
        _set(ob, pts, [r * 0.11] * 41)
        e.inputs['Color'].default_value = (*MK_COL[col], 1); ob.hide_render = False
        R['mk_' + key + '_m'] = ob.data.materials[0]
        bm = [n_ for n_ in ob.data.materials[0].node_tree.nodes if n_.type == 'BSDF_PRINCIPLED']
        if bm: bm[0].inputs['Base Color'].default_value = (*MK_COL[col], 1)
def _clothes(rt, hide):
    import bpy
    G = _G(rt)
    if 'cl' not in R:
        R['cl'] = [o for o in bpy.data.objects if o.type == 'MESH' and o is not G.body and
                   any(m.type == 'ARMATURE' and m.object is G.rig for m in o.modifiers)]
        print('ep_ringfinger: x-ray hides', [o.name for o in R['cl']])
    for o in R['cl']:
        if o.hide_render != hide: o.hide_render = hide

def _matte(rt, on):
    """demo-hand shots: tone down the skin's specular / coat so the knuckles don't flare white"""
    if 'sp' not in R:
        R['sp'] = []
        for sl in _G(rt).body.material_slots:
            m = sl.material
            if m is None or not m.node_tree: continue
            for nd in m.node_tree.nodes:
                if nd.type != 'BSDF_PRINCIPLED': continue
                for k in ('Specular IOR Level', 'Coat Weight', 'Roughness'):
                    i = nd.inputs.get(k)
                    if i is not None and not i.is_linked: R['sp'].append((i, k, i.default_value))
        print('ep_ringfinger: matte inputs', len(R['sp']))
    for i, k, v in R['sp']:
        i.default_value = (v * 0.35 if k == 'Specular IOR Level' else 0.0 if k == 'Coat Weight' else max(v, 0.6)) if on else v
    R['matte'] = on

def frame_hook(rt, t):
    import bpy
    sh = ep.shot_at(t)
    out, pal = pose_hand(rt, t, sh)
    xr = sh.name in XRAY_SHOTS
    if 'mk' not in R: _mk_build()
    _mk_place(rt, t, sh, out)
    cam = bpy.context.scene.camera
    if cam is not None and (sh.name in HAND_SHOTS or xr):
        cam.data.dof.aperture_fstop = max(cam.data.dof.aperture_fstop, 11.0 if not xr else 4.5)
    _clothes(rt, xr)
    _skin(rt, xr)
    if sh.name not in XRAY_SHOTS and R.get('matte') != (sh.name in HAND_SHOTS): _matte(rt, sh.name in HAND_SHOTS)
    if R['c'].hide_render == xr: R['c'].hide_render = not xr
    if xr: _xray(rt, t, sh, out, pal)
ep.frame_hook = frame_hook

def _hcam(rt, t, sh):
    """camera around the desk hand (hg_motion pose, before this frame's re-pose; the wrist does not move)"""
    from mathutils import Vector as V
    import hg_motion as H_
    G, st, W0, R0, s, zt, Lp, Fp, Up = _base(rt)
    P = W0 + R0 @ (st.pc['R'] * s); P.z = zt + 0.035
    yh = R0.col[1].to_3d().normalized(); yh.z = 0; yh = yh.normalized()            # wrist -> fingers on the desk
    th = yh.cross(V((0, 0, 1))).normalized()                                          # across the hand
    if (W0 + R0 @ (st.pc['R'] * s) - (W0)).dot(th) < 0: pass
    view, d0, d1, lens = HCAM[sh.name]; u = (t - sh.t) / max(sh.length, 1e-6); d = d0 + (d1 - d0) * (0.6 * u + 0.4 * ease(u))
    sw = 0.0 if HCAM[sh.name][0] == 'demo' else 0.004 * math.sin(t * 1.3)
    tsd = th if (Lp.dot(th) > 0) else -th        # toward the thumb (person's left for the right hand)
    if view == 'front':  off = yh * 0.30 + tsd * 0.10 + V((0, 0, 0.10)); look = P + V((0, 0, -0.004))
    elif view == 'demo': off = yh * 0.29 - tsd * 0.015 + V((0, 0, 0.175)); look = P - yh * 0.005 + tsd * 0.014 + V((0, 0, -0.016))
    elif view == 'ftop': off = yh * 0.24 + tsd * 0.01 + V((0, 0, 0.14)); look = P + yh * 0.01 + tsd * 0.012
    elif view == 'lowf': off = yh * 0.22 - tsd * 0.13 + V((0, 0, 0.055)); look = P + V((0, 0, -0.012)) + yh * 0.01
    elif view == 'pov':  off = -yh * 0.20 + tsd * 0.05 + V((0, 0, 0.26)); look = P + yh * 0.05
    elif view == 'low':  off = yh * 0.16 - tsd * 0.24 + V((0, 0, 0.045)); look = P + V((0, 0, -0.012)) + yh * 0.02
    elif view == 'pinky': off = yh * 0.12 - tsd * 0.30 + V((0, 0, 0.09)); look = P + V((0, 0, -0.004))
    elif view == 'xtop': off = yh * 0.10 + tsd * 0.10 + V((0, 0, 0.30)); look = P - yh * 0.04
    elif view == 'xarm': off = yh * 0.02 + tsd * 0.20 + V((0, 0, 0.34)); look = P - yh * 0.11
    elif view == 'xknk': off = yh * 0.14 + tsd * 0.05 + V((0, 0, 0.17)); look = P - yh * 0.01
    elif view == 'xside': off = yh * 0.06 - tsd * 0.28 + V((0, 0, 0.12)); look = P - yh * 0.02
    pos = look + off * d + V((sw, 0, sw * 0.5))
    return pos, look, V((0, 0, 1)), float(lens), (8.0 if sh.name in XRAY_SHOTS else 5.6), look

def cam_fn(rt, t):
    sh = ep.shot_at(t)
    if sh.name in HAND_SHOTS or sh.name in XRAY_SHOTS: return _hcam(rt, t, sh)
    ep.cam_fn = None
    try: return rt.cam_eval(sh, t - sh.t)
    finally: ep.cam_fn = cam_fn
ep.cam_fn = cam_fn

FACE = lambda **k: KW.cam.face(remy, **dict(dict(side=-22, push=0.08, aim=(0, 0, 0.02)), **k))
MED = lambda **k: KW.cam.medium(remy, **dict(dict(side=-35, push=0.06, dist=0.80, aim=(0, 0, 0.05)), **k))
def hshot(name, fx=(), face='focus', **pk):
    if name in HAND_SHOTS: pk.setdefault('motion', {'L': 'lap', 'R': 'desk'})      # demo-hand shots: the other hand rests in the lap, out of frame
    ep.shot(T[name], name, set='room', cast={remy: desk(face=face, **pk)}, fx=list(fx), cam=FACE())
def pshot(name, fx=(), face='focus', cam=None, **pk):
    ep.shot(T[name], name, set='room', cast={remy: desk(face=face, **pk)}, fx=list(fx), cam=cam or FACE())
def at_w(i, w, name, lead=0.1): return max(0.05, rel(i, w, name) - lead)
def lw(t_, i, w, name, color='yellow', lead=0.1, tail=0.05, y=0.84):
    a = at_w(i, w, name, lead); return lab(t_, a, dd(name) - a - tail, color=color, y=y)

# ---- 1 HOOK: Remy's hand on the desk, middle finger folded under, ring finger straining -> TRY THIS; 1.0 s x-ray ------------
hshot('hook_hand', [lab('TRY THIS', 0.04, dd('hook_hand') - 0.06, color='red')])
hshot('xray_hook', [lab('LOCKED', 0.08, dd('xray_hook') - 0.12, color='red')])
# ---- 2: the numbered steps; the viewer does it with us ---------------------------------------------------------------------
hshot('fold_demo', [lab('1 FOLD UNDER', 0.05, dd('fold_demo') - 0.08, color='green')])
hshot('knuckle', [lab('2 KNUCKLE', 0.03, dd('knuckle') - 0.06, color='green')])
hshot('lift_ip', [lab('3 LIFT THUMB', 0.04, rel(1, 'index,', 'lift_ip') - 0.12 - 0.04, color='green'),
                  lab('4 LIFT INDEX', at_w(1, 'index,', 'lift_ip', 0.05), rel(1, 'pinky,', 'lift_ip') - at_w(1, 'index,', 'lift_ip', 0.05) - 0.12, color='green'),
                  ])
hshot('lift_pinky', [lab('5 LIFT PINKY', 0.03, rel(1, 'and', 'lift_pinky') - 0.05, color='green'),
                     lw('6 RING', 1, 'ring', 'lift_pinky', color='green', lead=0.12)])
hshot('count', [lab('3', at_w(1, 'three,', 'count', 0.06), rel(1, 'two,', 'count') - at_w(1, 'three,', 'count', 0.06) - 0.08, y=0.80, size=1.6),
                lab('2', at_w(1, 'two,', 'count', 0.06), rel(1, 'one!', 'count') - at_w(1, 'two,', 'count', 0.06) - 0.08, y=0.80, size=1.6),
                lab('1', at_w(1, 'one!', 'count', 0.06), dd('count') - at_w(1, 'one!', 'count', 0.06) - 0.02, y=0.80, size=1.6)])
ep.sound(W(1, 'three,'), 'tick', 0.8); ep.sound(W(1, 'two,'), 'tick', 0.8); ep.sound(W(1, 'one!'), 'tick', 0.9)
hshot('try_beat', [lab('LIFT IT!', 0.03, dd('try_beat') - 0.05, color='green'),
                   KW.fx.counter(dd('try_beat'), 0, unit='S', at=0.05, dur=dd('try_beat') - 0.12, pos=(0.5, 0.74), size=1.1, decimals=1)])
# ---- 3: stuck -> why: no lifter of its own; one shared muscle; bands; the folded middle finger pins it ------------------------
pshot('remy_stuck', [lab('STUCK?', 0.05, dd('remy_stuck') - 0.08, color='red')], face='surprise', cam=FACE(side=-14, push=0.10))
hshot('xray_stuck', [lw('NO OWN MUSCLE', 2, 'no', 'xray_stuck', color='red', lead=0.2)])
hshot('xray_shared', [lw('ONE SHARED MUSCLE', 3, 'shares', 'xray_shared', lead=0.1)])
hshot('xray_bands', [lw('BANDS', 3, 'bands', 'xray_bands', lead=0.1)])
hshot('xray_fold', [lab('FOLD MIDDLE', 0.05, dd('xray_fold') - 0.08)])
hshot('xray_pin', [lw('PINNED DOWN', 4, 'pin', 'xray_pin', color='red', lead=0.12)])
hshot('xray_own', [lw('OWN LIFTERS', 5, 'thumb,', 'xray_own', color='green', lead=0.05, tail=-0.3)])
hshot('xray_own2', [lab('OWN LIFTERS', -0.3, dd('xray_own2') - 0.05, color='green')])
# ---- 4: 1857: a pianist had the bands cut -> the ring finger lifts; try it on a friend -> loop -----------------------------------
pshot('remy_piano', [lw('1857', 6, 'eighteen', 'remy_piano', lead=0.05)], face='smile', cam=FACE(side=20, push=0.05))
hshot('xray_cut', [lab('BANDS CUT', at_w(6, 'cut,', 'xray_cut', 0.15), rel(6, 'freeing', 'xray_cut') - at_w(6, 'cut,', 'xray_cut', 0.15) - 0.06, color='green'),
                   lw('RING FREE', 6, 'freeing', 'xray_cut', color='green', lead=0.0, tail=0.03)])
ep.sound(W(6, 'cut,'), 'pinch', 0.8)
ep.shot(T['friend_hand'], 'friend_hand', set='room', cast={remy: desk(face='smile', motion={'L': 'lap', 'R': 'desk'})}, cam=KW.cam.loop(),
        fx=[lw('TRY IT ON A FRIEND', 6, 'try', 'friend_hand', color='green', lead=0.15, tail=0.02)])
ep.cap_loop = 0.25

def _fd(c):
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):
    import bpy; c = bpy.context.scene.camera
    if c is None: return None
    for o in bpy.data.objects:
        q = o
        while q is not None and not q.name.startswith('KW Label'): q = q.parent
        if q is not None and o.visible_shadow: o.visible_shadow = False
    sh_ = ep.shot_at(f / 24.0); dark = sh_.name in XRAY_SHOTS
    for m_ in bpy.data.materials:
        if m_.name.startswith('KW label | candy lacquer') and m_.node_tree:
            for n_ in m_.node_tree.nodes:
                if n_.type == 'BSDF_PRINCIPLED':
                    n_.inputs['Emission Color'].default_value = n_.inputs['Base Color'].default_value
                    n_.inputs['Emission Strength'].default_value = 0.5 if dark else 0.055
    d = _fd(c)
    if sh_.name in HAND_SHOTS or sh_.name in XRAY_SHOTS: return max(0.06, d * 0.86)
    return d - min(0.05, 0.1 * d)
ep.label_dk = _ldk
ep.label_outline = True; ep.label_maxw = 860
ep.hook_inside = ['xray_hook']
ep.run()
