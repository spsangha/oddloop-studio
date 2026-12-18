"""Kinda Wild Films NEW14 - What If: what if you just stopped blinking? (twist: you already spend ~10 % of your waking day
with your eyes shut and your brain hides the darkness).  Sat "What If" slot (Zack #6 + #18), Maya leads.
Facts and sources: kindawild/new14_blink/facts.md.
Inside shots: kweye.EyeCut (the front of the eye cut open: cornea, tear film, iris, lens, both lids in section) and
kweye.Surface (the cornea surface magnified: tear film on the epithelium cells, dry spots, nerves, ulcer, bacteria,
cloudy stroma) on the macro station; the cobalt-blue fluorescein look is the tear break-up test.  POV shots: what Maya
sees, an eye chart on a wall (blur / sharp / the eyelids sweeping shut).  Stylised models; no blood, no injury picture.
"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_blink', injury="stopped blinking",
                voice_lines=[((3.0 if i == 1 else None), l) for i, l in enumerate(l.strip() for l in open(os.path.join(HERE, 'ep_blink.txt')) if l.strip())],
                music='sneaky_snitch', gap=0.25)
ep.tts_say = {1: ep.lines_text[1].replace('seconds,', 'seconds'), 3: ep.lines_text[3].replace('blurs,', 'blurs'),
              4: ep.lines_text[4].replace('hours,', 'hours'), 5: ep.lines_text[5].replace('minutes,', 'minutes'),
              6: ep.lines_text[6].replace('twist:', 'twist').replace('day,', 'day')}
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
mac = ep.macro('bone', hole=False)        # its station hosts the eye models + the POV wall (the tube itself is hidden)
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
def lab(t, at, dur=1.2, y=0.85, color='yellow', **k): return KW.fx.label(t, at=max(0.0, at), pos=(0.5, y), dur=max(0.4, dur), color=color, **k)
KW.FACES['stare'] = {'wide': 1.0, 'worry': 0.3}
KW.FACES['stare_worry'] = {'x_fear': 0.75, 'wide': 0.4}
KW.FACES['stare_pain'] = {'x_fear': 0.55, 'frown': 0.45, 'wide': 0.3}
desk = lambda face='stare', **k: KW.pose('sit', at='desk', face=face, **k)
ep.sound(0.0, 'thud', 1.0); ep.sound(0.05, 'tick', 0.9)

# ---- shot starts (vo.json word times) ---------------------------------------------------------------------------------------
T = dict(hook_face=0.0, eye_hook=1.0, maya_count=1.9,
         film_thin=W(1, 'seconds,') + 0.25, fluo_dry=W(1, 'breaks') - 0.12,
         maya_sting=L(2) - 0.1, nerve_scratch=W(2, 'scratchy,') - 0.3, flood=W(2, 'brain') - 0.12,
         pov_blur=L(3) - 0.1, film_sharp=W(3, 'that') - 0.1,
         maya_hours=L(4) - 0.1, ulcer=W(4, 'sores') - 0.12,
         maya_pain=L(5) - 0.1, eye_blink=W(5, 'pain') - 0.15,
         maya_twist=L(6) - 0.1, pov_shut=W(6, 'eyes') - 0.04, maya_ten=W(6, 'about') - 0.1, pov_hidden=W(6, 'and') - 0.1,
         loop_maya=W(6, 'hides') + 0.08)
def nx(name):
    ks = list(T); i = ks.index(name); return T[ks[i + 1]] if i + 1 < len(ks) else ep.duration
def dd(name): return nx(name) - T[name]
def rel(i, w, name): return W(i, w) - T[name]
F = lambda t: int(round(t * 24))
# Maya never blinks while she stares (0 .. the blink at "blink"); then natural blinks; none in the last 14 frames (loop)
ep.blinks = {'Maya': [F(W(5, 'blink.')) - 1, F(T['maya_twist']) + 6, F(W(6, 'ten')) - 3]}

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def keyed(keys, base, u):
    full = []; cur = dict(base)
    for tk, kv in keys: cur = dict(cur, **kv); full.append((tk, dict(cur)))
    if u <= full[0][0]: return full[0][1]
    for (t0, a), (t1, b) in zip(full, full[1:]):
        if u <= t1:
            x = ease((u - t0) / max(1e-6, t1 - t0)); return {k: a[k] + (b[k] - a[k]) * x for k in a}
    return full[-1][1]

# ---- eye-model states (local t -> set kwargs) and cameras in model units (K = 10: 1 unit = 1 cm) ---------------------------
EB = dict(lid=0.0, film=1.0, dry=0.0, glow=2.5, red=0.35)
EKEYS = {'eye_hook': [(0.0, dict()), (0.8, dict(dry=0.35, glow=2.0))],
         'eye_blink': [(0.0, dict(dry=0.75, glow=1.2, red=0.9)), (rel(5, 'blink.', 'eye_blink') - 0.12, dict(dry=0.8, glow=1.2, red=0.9, lid=0.0)),
                       (rel(5, 'blink.', 'eye_blink') + 0.05, dict(dry=0.8, glow=1.2, red=0.9, lid=1.0)),
                       (rel(5, 'blink.', 'eye_blink') + 0.2, dict(dry=0.0, glow=2.8, red=0.6, lid=1.0)),
                       (rel(5, 'blink.', 'eye_blink') + 0.4, dict(dry=0.0, glow=2.8, red=0.6, lid=0.0))]}
SB = dict(dry=0.0, flood=0.0, fluo=0.0, nerve=0.0, sore=0.0, bugs=0.0, cloud=0.0, glow=0.15)
SKEYS = {'film_thin': [(0.0, dict()), (dd('film_thin'), dict(dry=0.22))],
         'fluo_dry': [(0.0, dict(fluo=1.0, glow=0.08, dry=0.12)), (rel(1, 'dry', 'fluo_dry') + 0.3, dict(fluo=1.0, glow=0.08, dry=0.5)), (dd('fluo_dry'), dict(fluo=1.0, glow=0.08, dry=0.55))],
         'nerve_scratch': [(0.0, dict(dry=0.55)), (0.35, dict(dry=0.55, nerve=1.0))],
         'flood': [(0.0, dict(dry=0.55, nerve=0.6)), (rel(2, 'floods', 'flood') + 0.2, dict(dry=0.0, flood=0.6, nerve=0.2, glow=0.5)), (dd('flood'), dict(flood=1.0, glow=0.6))],
         'film_sharp': [(0.0, dict(dry=0.5)), (rel(3, 'keeps', 'film_sharp'), dict(dry=0.5)), (rel(3, 'sharp.', 'film_sharp'), dict(dry=0.0))],
         'ulcer': [(0.0, dict(dry=0.6)), (rel(4, 'infections', 'ulcer') - 0.15, dict(dry=0.6, sore=1.0)),
                   (rel(4, 'blind', 'ulcer') - 0.1, dict(dry=0.6, sore=1.0, bugs=1.0)), (dd('ulcer'), dict(dry=0.6, sore=1.0, bugs=1.0, cloud=0.85))]}
# (look0, offset0, look1, offset1, lens): offsets -y = toward the camera side
ECAM = {'eye_hook': ((9, 0, 1), (-2, -50, 5), (10, 0, 1), (-1, -44, 4), 50),
        'eye_blink': ((6, 0, 0), (0, -66, 4), (6, 0, 0), (0, -60, 3), 50)}
SCAM = {'film_thin': ((0, 3, -2), (0, -16, 9), (0, 3, -2), (0, -13, 7.5), 50),
        'fluo_dry': ((0, 7, 0), (0, -1.5, 34), (0, 7, 0), (0, -1.2, 28), 50),
        'nerve_scratch': ((-1, 0, -4), (-1, -17, 3), (-1, 0, -4), (-1, -14.5, 2.5), 50),
        'flood': ((0, 3, -1), (0, -16, 9), (0, 3, -1), (0, -14, 8), 50),
        'film_sharp': ((0, 4, -1), (2, -18, 12), (0, 4, -1), (2, -15, 10), 50),
        'ulcer': ((0, 7.5, -1), (0, -14, 16), (0, 7.5, -1), (0, -9, 11), 50)}
POV_LENS = 32.0
POV_SHOTS = {'pov_blur', 'pov_sharp', 'pov_shut', 'pov_hidden'}
EYE_SHOTS = set(ECAM); SURF_SHOTS = set(SCAM)
R = {}
def mcam(tab, obj, name, u, d):
    from mathutils import Vector as V
    l0, o0, l1, o1, lens = tab[name]; x = ease(u / max(d, 1e-6)) * 0.4 + 0.6 * u / max(d, 1e-6)
    lk = V(l0).lerp(V(l1), x); of = V(o0).lerp(V(o1), x)
    return obj.world(lk + of), obj.world(lk), float(lens)

def build(rt):
    import bpy, kweye, kwlib as Lb
    from mathutils import Vector as V, Matrix
    M0 = V(rt.FX.macros[mac].M0)
    ce = Lb.coll('kw_eyecut'); R['ce'] = ce; R['e'] = kweye.EyeCut(ce, origin=tuple(M0), K=10.0)
    cs = Lb.coll('kw_cornea'); R['cs'] = cs; R['s'] = kweye.Surface(cs, origin=tuple(M0 + V((1.4, 0, 0))), K=10.0)
    e0 = R['e'].world((6, 0, 0)); s0 = R['s'].world((0, 7, 0))
    kweye._light('eye_key', e0 + V((-0.35, -0.6, 0.5)), 9, 0.5, ce, e0); kweye._light('eye_fill', e0 + V((0.4, -0.5, 0.1)), 4, 0.5, ce, e0)
    kweye._light('eye_rim', e0 + V((0.3, 0.5, 0.4)), 5, 0.4, ce, e0)
    R['sl'] = [kweye._light('cs_key', s0 + V((-0.2, -0.5, 0.5)), 2.5, 0.5, cs, s0), kweye._light('cs_rim', s0 + V((0.3, 0.5, 0.3)), 2.0, 0.5, cs, s0)]
    R['sl_col'] = [(1, 1, 1), (1, 1, 1)]
    # ---- POV wall with an eye chart (what Maya sees)
    cp = Lb.coll('kw_pov'); R['cp'] = cp
    W0 = M0 + V((-1.6, 2.4, 0.0)); R['W0'] = W0
    plaster = Lb.mat('pov_wall', (0.80, 0.76, 0.70), 0.8); Lb.bumpy(plaster, 30.0, 0.08, dist=0.002)
    Lb.box('pov_wallbox', (4.0, 0.1, 3.0), tuple(W0 + V((0, 0.05, 0.2))), plaster, cp, bev=0)
    board = Lb.mat('pov_chart', (0.97, 0.97, 0.95), 0.6); frame = Lb.mat('pov_frame', (0.12, 0.08, 0.05), 0.4)
    Lb.box('pov_chartframe', (0.66, 0.03, 0.96), tuple(W0 + V((0, -0.012, 0.15))), frame, cp, bev=0.006)
    Lb.box('pov_chartboard', (0.60, 0.03, 0.90), tuple(W0 + V((0, -0.022, 0.15))), board, cp, bev=0.002)
    ink = Lb.mat('pov_ink', (0.02, 0.02, 0.02), 0.6)
    rows = [('E', 0.19), ('F P', 0.11), ('T O Z', 0.08), ('L P E D', 0.06), ('P E C F D', 0.045)]
    z = W0.z + 0.15 + 0.33
    for i, (txt, sz) in enumerate(rows):
        o = Lb.text3d(f'pov_row{i}', txt, sz, ink, cp, extrude=0.02); o.data.font = _plainfont(); o.data.bevel_depth = 0; o.data.extrude = 0.0005
        o.location = (W0.x, W0.y - 0.04, z); z -= sz * 1.0 + 0.06
    plant = Lb.mat('pov_plant', (0.10, 0.30, 0.10), 0.6); pot = Lb.mat('pov_pot', (0.55, 0.30, 0.18), 0.5)
    shelf = Lb.mat('pov_shelf', (0.35, 0.22, 0.12), 0.5)
    Lb.box('pov_shelfb', (0.7, 0.22, 0.03), tuple(W0 + V((0.85, -0.12, -0.05))), shelf, cp, bev=0.004)
    Lb.cyl('pov_pot1', 0.06, 0.12, tuple(W0 + V((0.72, -0.12, 0.03))), pot, cp)
    for k in range(7):
        a = k * 0.9; Lb.ico(f'pov_leaf{k}', 0.05, tuple(W0 + V((0.72 + 0.05 * math.cos(a), -0.12 + 0.03 * math.sin(a), 0.14 + 0.03 * (k % 3)))), plant, cp, sub=2).scale = (1.0, 0.5, 1.6)
    Lb.box('pov_book1', (0.05, 0.16, 0.20), tuple(W0 + V((0.98, -0.12, 0.06))), Lb.mat('pov_bk1', (0.10, 0.20, 0.45), 0.5), cp, bev=0.003)
    Lb.box('pov_book2', (0.04, 0.16, 0.17), tuple(W0 + V((1.03, -0.12, 0.045))), Lb.mat('pov_bk2', (0.55, 0.12, 0.10), 0.5), cp, bev=0.003)
    kweye._light('pov_key', W0 + V((-0.6, -1.6, 1.0)), 45, 1.5, cp, W0 + V((0, 0, 0.15)))
    kweye._light('pov_fill', W0 + V((0.8, -1.8, 0.3)), 15, 1.5, cp, W0 + V((0, 0, 0.15)))
    R['pov_cam'] = W0 + V((0.05, -1.45, 0.18)); R['pov_look'] = W0 + V((0.0, 0.0, 0.12))
    # eyelids seen from inside (POV blink): two dark shapes in front of the lens, edge curved, moved per frame
    lidm = bpy.data.materials.new('pov_lid'); lidm.use_nodes = True; nt = lidm.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.012, 0.004, 0.003, 1); b.inputs['Roughness'].default_value = 1.0
    b.inputs['Emission Color'].default_value = (0.08, 0.01, 0.005, 1); b.inputs['Emission Strength'].default_value = 0.12
    R['lid_alpha'] = b.inputs['Alpha']
    R['lids'] = []
    for sg in (1, -1):
        vs, fs = [], []; n = 24
        for i in range(n + 1):
            x = -0.05 + 0.1 * i / n; edge = -sg * 0.006 * (1 - (x / 0.05) ** 2)
            vs += [(x, 0.0, edge), (x, 0.0, sg * 0.12)]
        for i in range(n): fs.append([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1])
        o = kweye._mesh(f'pov_lid{sg}', vs, fs, cp, (lidm,)); o.visible_shadow = False; R['lids'].append(o)
    # blur glass: a thin rough water slab right in front of the lens (labels sit in front of it and stay sharp)
    gm = bpy.data.materials.new('pov_blurglass'); gm.use_nodes = True; b = gm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.33
    b.inputs['Roughness'].default_value = 0.0; R['glass_rough'] = b.inputs['Roughness']
    R['glass'] = Lb.box('pov_glass', (0.2, 0.002, 0.3), (0, 0, -5), gm, cp, bev=0); R['glass'].visible_shadow = False
    # a tear for Maya's close-up
    wet = Lb.mat('maya_tear', (0.85, 0.92, 1.0), 0.02, trans=0.95, coat=0.6); Lb.bsdf(wet).inputs['IOR'].default_value = 1.33
    R['tear'] = Lb.sphere('maya_tear', 1.0, (0, 0, -5), wet, Lb.coll('kw_tear'), seg=24, rings=12); R['tear'].scale = (0.0024, 0.0022, 0.0034)
    R['tear'].hide_render = True
ep.build_hook = build

def _plainfont():
    import bpy
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '<builtin>'):
        if f == '<builtin>' or os.path.exists(f):
            try: return bpy.data.fonts.load(f, check_existing=True)
            except Exception: pass

def _pov(rt, t):
    """camera pos/look/focus for the POV shots"""
    from mathutils import Vector as V
    sh = ep.shot_at(t); u = t - sh.t; P = R['pov_cam']; Lk = R['pov_look']
    drift = V((0.01 * math.sin(t * 1.3), 0, 0.006 * math.sin(t * 1.7)))
    return P + drift, Lk + drift * 0.5

def _lids(t, sh, u):
    """POV eyelids: (closure 0..1, opacity)"""
    if sh.name == 'pov_shut':
        k = rel(6, 'shut', 'pov_shut'); c = ease((u - (k - 0.3)) / 0.25) * (1 - ease((u - (k + 0.25)) / 0.2)); return c, 1.0
    if sh.name == 'pov_hidden':
        k = rel(6, 'hides', 'pov_hidden'); c = ease((u - (k - 0.4)) / 0.12) * (1 - ease((u - (k - 0.05)) / 0.12)); return c, 0.18
    return 0.0, 1.0

def _blur(sh, u):
    """POV blur glass roughness"""
    if sh.name == 'pov_blur': return 0.22 * ease((u - (rel(3, 'blurs', 'pov_blur') - 0.35)) / 0.5)
    return 0.0

def frame_hook(rt, t):
    import bpy
    from mathutils import Vector as V, Matrix
    sh = ep.shot_at(t); u = t - sh.t
    mm = rt.FX.macros[mac]
    if sh.set == 'macro' and not mm.coll.hide_render: mm.coll.hide_render = True
    eye_on = sh.name in EYE_SHOTS; surf_on = sh.name in SURF_SHOTS; pov_on = sh.name in POV_SHOTS
    for k, on in (('ce', eye_on), ('cs', surf_on), ('cp', pov_on)):
        if R[k].hide_render == on: R[k].hide_render = not on
    if eye_on: R['e'].set(**keyed(EKEYS.get(sh.name, [(0.0, {})]), EB, u))
    if surf_on:
        st = keyed(SKEYS.get(sh.name, [(0.0, {})]), SB, u); R['s'].set(t=t, **st)
        f = st['fluo']                                        # cobalt-blue light for the fluorescein test
        for lo in R['sl']: lo.data.color = (1 - 0.75 * f, 1 - 0.65 * f, 1.0); lo.data.energy = (2.5 if lo.name == 'cs_key' else 2.0) * (1 + 1.2 * f)
    if eye_on or surf_on: rt.prop_lights(mm.M0, 1.0, gain=0.10 if eye_on else 0.03)
    if pov_on:
        c, a = _lids(t, sh, u); R['lid_alpha'].default_value = a
        P, Lk = _pov(rt, t); fwd = (Lk - P).normalized(); rgt = fwd.cross(V((0, 0, 1))).normalized(); up = rgt.cross(fwd)
        g = _blur(sh, u); R['glass_rough'].default_value = g
        Mg = Matrix((rgt, fwd, up)).transposed().to_4x4(); Mg.translation = P + fwd * 0.046; R['glass'].matrix_world = Mg
        if R['glass'].hide_render == (g > 0.001): R['glass'].hide_render = not (g > 0.001)
        d = 0.056; half = d * 18.0 / POV_LENS                    # lens 26 mm: half the frame height at distance d
        for o, sg in zip(R['lids'], (1, -1)):
            off = sg * (half * 1.25 * (1 - c) + 0.0004)
            M = Matrix((rgt, fwd, up)).transposed().to_4x4(); M.translation = P + fwd * d + up * off
            o.matrix_world = M
            if o.hide_render == (c > 0.001): o.hide_render = not (c > 0.001)
    on_t = sh.name == 'maya_tear'
    if R['tear'].hide_render == on_t: R['tear'].hide_render = not on_t
    if on_t: _place_tear(rt, u)
    rt.CAM.data.dof.use_dof = sh.name not in EYE_SHOTS | SURF_SHOTS | POV_SHOTS
ep.frame_hook = frame_hook

def _place_tear(rt, u):
    """a tear wells at the outer corner of her left lower lid and runs down the cheek (ray cast onto the skin)"""
    import bpy
    from mathutils import Vector as V
    hg = rt.actors[maya].p.hg; rg = hg.rig
    E = rg.matrix_world @ rg.pose.bones['eyeball.L'].head; Er = rg.matrix_world @ rg.pose.bones['eyeball.R'].head
    side = (E - Er).normalized(); fwd = side.cross(V((0, 0, 1))).normalized()
    if fwd.y > 0: fwd = -fwd
    x = ease((u - 0.25) / 0.9)
    q = E + side * 0.004 - V((0, 0, 0.013 + 0.028 * x))
    dg = bpy.context.evaluated_depsgraph_get(); R['tear'].hide_render = True
    src = q + fwd * 0.08
    hit, loc, nor, idx, ob, mw = bpy.context.scene.ray_cast(dg, src, -fwd, distance=0.2)
    R['tear'].hide_render = False
    if hit: R['tear'].location = loc + nor * 0.0012
    else: R['tear'].location = q + fwd * 0.012
    s = 0.6 + 0.4 * ease(u / 0.3); R['tear'].scale = (0.0024 * s, 0.0022 * s, 0.0034 * s)

def cam_fn(rt, t):
    from mathutils import Vector as V
    sh = ep.shot_at(t); u = t - sh.t
    if sh.name in EYE_SHOTS: pos, tw, lens = mcam(ECAM, R['e'], sh.name, u, sh.length); return pos, tw, V((0, 0, 1)), lens, 64.0, tw
    if sh.name in SURF_SHOTS:
        pos, tw, lens = mcam(SCAM, R['s'], sh.name, u, sh.length)
        up = V((0, 1, 0)) if sh.name == 'fluo_dry' else V((0, 0, 1))
        return pos, tw, up, lens, 64.0, tw
    if sh.name in POV_SHOTS:
        P, Lk = _pov(rt, t)
        return P, Lk, V((0, 0, 1)), POV_LENS, 64.0, Lk
    ep.cam_fn = None
    try: return rt.cam_eval(sh, u)
    finally: ep.cam_fn = cam_fn
ep.cam_fn = cam_fn

MS = dict(set='macro', macro=mac)
def mshot(name, fx=()):
    ep.shot(T[name], name, fx=list(fx), cam=KW.cam.macro(mac, view='wide'), **MS)
FACE = lambda **k: KW.cam.face(maya, **dict(dict(side=-18, push=0.08, aim=(0, 0, 0.02)), **k))
MED = lambda **k: KW.cam.medium(maya, **dict(dict(side=-30, push=0.06, dist=0.72, aim=(0, 0, 0.12)), **k))
def mshot_p(name, face='stare', fx=(), cam=None, act=None):
    kw_ = dict(face=face)
    if act is not None: kw_['act'] = act
    ep.shot(T[name], name, set='room', cast={maya: desk(**kw_)}, fx=list(fx), cam=cam or FACE())
def at_w(i, w, name, lead=0.1): return max(0.05, rel(i, w, name) - lead)
def lw(t_, i, w, name, color='yellow', lead=0.1, tail=0.05, y=0.85):
    a = at_w(i, w, name, lead); return lab(t_, a, dd(name) - a - tail, color=color, y=y)

# ---- 1 HOOK: Maya staring, eyes wide -> STOP BLINKING; 1.0 s the cut-open eye: lids open, the tear film glows -----------------
mshot_p('hook_face', 'stare', fx=[lab('STOP BLINKING', 0.05, dd('hook_face') - 0.05, color='red')], cam=FACE(push=0.10))
mshot('eye_hook', [lw('EYES OPEN', 0, 'eyes', 'eye_hook', lead=0.25)])
# ---- 2: ten seconds -> the tear film thins and breaks into dry spots (fluorescein / cobalt-blue view) -------------------------
mshot_p('maya_count', 'stare', fx=[KW.fx.counter(0, 10, unit='SEC', size=1.35, at=rel(1, 'about', 'maya_count'), dur=rel(1, 'seconds,', 'maya_count') - rel(1, 'about', 'maya_count'), pos=(0.5, 0.84))],
        cam=FACE(side=16, push=0.10, aim=(0, 0, 0.025)))
mshot('film_thin', [lw('TEAR LAYER', 1, 'tear', 'film_thin', lead=0.05)])
mshot('fluo_dry', [lw('DRY SPOTS', 1, 'dry', 'fluo_dry', color='red')])
# ---- 3: it stings, feels scratchy (nerves), the brain floods it with tears -----------------------------------------------------
mshot_p('maya_sting', 'stare_worry', fx=[lw('STINGS', 2, 'stings', 'maya_sting', color='red')], cam=FACE(side=-24, push=0.10))
mshot('nerve_scratch', [lw('SCRATCHY', 2, 'scratchy,', 'nerve_scratch', color='red', lead=0.15)])
mshot('flood', [lw('FLOODS', 2, 'floods', 'flood')])
# ---- 4: vision blurs (POV chart) because the tear layer keeps the picture sharp ---------------------------------------------
ep.shot(T['pov_blur'], 'pov_blur', fx=[lw('BLURS', 3, 'blurs,', 'pov_blur', color='red')], cam=KW.cam.macro(mac, view='wide'), **MS)
mshot('film_sharp', [lab('TEAR LAYER', at_w(3, 'tear', 'film_sharp'), rel(3, 'picture', 'film_sharp') - at_w(3, 'tear', 'film_sharp') - 0.1),
                     lw('SHARP', 3, 'sharp.', 'film_sharp', color='green', lead=0.2)])
# ---- 5: hours -> sores on the cornea, infection, blindness ---------------------------------------------------------------------
mshot_p('maya_hours', 'stare_pain', fx=[lw('HOURS', 4, 'hours,', 'maya_hours')], cam=MED(side=20))
ep.shot(T['ulcer'], 'ulcer', fx=[lab('SORES', at_w(4, 'sores', 'ulcer'), rel(4, 'infections', 'ulcer') - at_w(4, 'sores', 'ulcer') - 0.15, color='red'),
                                 lab('INFECTION', rel(4, 'infections', 'ulcer') - 0.1, rel(4, 'blind', 'ulcer') - rel(4, 'infections', 'ulcer') - 0.1, color='red'),
                                 lab('BLIND', rel(4, 'blind', 'ulcer') - 0.1, dd('ulcer') - rel(4, 'blind', 'ulcer') + 0.05, color='red')],
        cam=KW.cam.macro(mac, view='wide'), **MS)
# ---- 6: after 15-20 min the pain forces you to blink ---------------------------------------------------------------------------
mshot_p('maya_pain', 'stare_pain', fx=[lw('15-20 MIN', 5, 'fifteen', 'maya_pain')], cam=FACE(side=-14, push=0.12))
mshot('eye_blink', [lw('BLINK', 5, 'blink.', 'eye_blink', color='green', lead=0.15)])
# ---- 7: the twist: ~10 % of your waking day with your eyes shut; your brain hides it -> loop ----------------------------------
mshot_p('maya_twist', 'neutral', fx=[lab('TWIST', 0.05, dd('maya_twist') - 0.1)], cam=MED(side=-20))
ep.shot(T['pov_shut'], 'pov_shut', fx=[lw('EYES SHUT', 6, 'eyes', 'pov_shut', lead=0.02)], cam=KW.cam.macro(mac, view='wide'), **MS)
mshot_p('maya_ten', 'neutral', fx=[KW.fx.counter(0, 10, unit='%', size=1.35, at=at_w(6, 'ten', 'maya_ten', 0.3), dur=0.5, pos=(0.5, 0.84))], cam=FACE(side=18, push=0.08))
ep.shot(T['pov_hidden'], 'pov_hidden', fx=[lw('HIDDEN', 6, 'brain', 'pov_hidden', color='green', lead=0.1, tail=-0.3)], cam=KW.cam.macro(mac, view='wide'), **MS)
mshot_p('loop_maya', 'stare', cam=KW.cam.loop())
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
    sh_ = ep.shot_at(f / 24.0); dark = sh_.set == 'macro'
    for m_ in bpy.data.materials:
        if m_.name.startswith('KW label | candy lacquer') and m_.node_tree:
            for n_ in m_.node_tree.nodes:
                if n_.type == 'BSDF_PRINCIPLED':
                    n_.inputs['Emission Color'].default_value = n_.inputs['Base Color'].default_value
                    n_.inputs['Emission Strength'].default_value = 0.8 if dark else 0.055
    if sh_.name in EYE_SHOTS or sh_.name in SURF_SHOTS: return 0.075
    if sh_.name in POV_SHOTS: return 0.036
    d = _fd(c); return d - min(0.05, 0.1 * d)
ep.label_dk = _ldk
ep.label_outline = True; ep.label_maxw = 860
ep.hook_inside = ['eye_hook']
ep.run()
