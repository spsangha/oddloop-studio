"""Kinda Wild Films NEW16 - What If: what if you drank way too much water (6 L in 3 h)?  Sat 19 Dec 2026 "What If" slot.
Sam leads (seated at his desk with a row of 1 L bottles, drinking from a clear sports bottle).  Facts: kindawild/2026-12-19/facts.md
(Scientific American 2007 "Strange but True: Drinking Too Much Water Can Kill"; Cleveland Clinic "Water Intoxication").
Inside shots (kwwater): BodyParts3D 4.0 kidneys / ureters / bladder with a ghost lumbar skeleton (water beads run down the
ureters, water rains in); inside a blood vessel (red cells, salt grains spread out as water floods in); a cluster of cells
swelling; the BodyParts3D brain inside a see-through BodyParts3D skull (swell, red pressure, headache pulse, seizure flicker).
Credit: BodyParts3D, (c) The Database Center for Life Science, CC BY 4.0.  Music: Ice Flow, Kevin MacLeod, CC BY 4.0.
"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# body check 18 Dec: the desk-rest wrist is a candy-wrapper risk -> Sam's free hands use HG's own recorded
# sitting idle clip (HG_Sitting_Idle_Loop, hands in the lap); the drinking hand keeps the mouth contact IK
os.environ.setdefault('KW_HG_DESK', 'lap')
os.environ.setdefault('KW_HG_DRINK', 'drink_bottle')   # Sam's bottle grip (named motion, assets/hg_pose/drink_bottle.json; S1/S2 20 Dec)
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_water', injury='six liters of water',
                voice_lines=[((3.05 if i == 1 else None), l) for i, l in enumerate(l.strip() for l in open(os.path.join(HERE, 'ep_water.txt')) if l.strip())],
                music='ice_flow', gap=0.2)
ep.tts_say = {}
sam = ep.person('Sam', 'civilian', 'new8-sam', gender='m', age='old', race='southasian', hair='short02', tee='skyblue')
mac = ep.macro('bone', hole=False)        # its station hosts the inside models (the tube itself is hidden)
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.strip("?.,!':").lower()) if w.strip("?.,!':").lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
def lab(t, at, dur=1.2, y=0.85, color='yellow', **k): return KW.fx.label(t, at=max(0.0, at), pos=(0.5, y), dur=max(0.4, dur), color=color, **k)
DRINK = lambda at=0.05, dur=2.4: KW.act.drink(at=at, dur=dur)
desk = lambda face='focus', **k: KW.pose('sit', at='desk', face=face, **k)
drinking = lambda face='focus', at=0.05, dur=2.4: desk(face, right=KW.hand.hold('can', where='mouth'), act=DRINK(at, dur))
ep.sound(0.0, 'thud', 1.0); ep.sound(0.05, 'tick', 0.8)

# ---- shot starts (vo.json word times) ---------------------------------------------------------------------------------------
T = dict(hook_sam=0.0, kid_hook=1.0, sam_six=W(0, 'in') - 0.12,
         kid_rate=L(1) - 0.1, kid_one=W(1, 'one') - 0.12,
         blood=L(2) - 0.1, blood2=W(2, 'waters') - 0.1,
         cells=L(3) - 0.1, cells2=W(3, 'and') - 0.1,
         sam_muscle=L(4) - 0.1, head_trap=W(4, 'but') - 0.08, head_trap2=W(4, 'trapped') - 0.12,
         sam_ache=L(5) - 0.1, head_zap=W(5, 'confusion,') - 0.12, head_kill=W(5, 'it') - 0.1,
         sam_woman=L(6) - 0.1, sam_radio=W(6, 'after') - 0.1, loop_sam=W(6, 'so') - 0.1)
def nx(name):
    ks = list(T); i = ks.index(name); return T[ks[i + 1]] if i + 1 < len(ks) else ep.duration
def dd(name): return nx(name) - T[name]
def rel(i, w, name): return W(i, w) - T[name]
F = lambda t: int(round(t * 24))

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def keyed(keys, base, u):
    full = []; cur = dict(base)
    for tk, kv in keys: cur = dict(cur, **kv); full.append((tk, dict(cur)))
    if u <= full[0][0]: return full[0][1]
    for (t0, a), (t1, b) in zip(full, full[1:]):
        if u <= t1:
            x = ease((u - t0) / max(1e-6, t1 - t0)); return {k: a[k] + (b[k] - a[k]) * x for k in a}
    return full[-1][1]

# ---- inside-model states (local shot time -> set kwargs) ---------------------------------------------------------------------
KB = dict(rate=0.6, flood=0.0, fill=0.25, glow=0.0)
KKEYS = {'kid_hook': [(0.0, dict(flood=0.6, rate=1.0, fill=0.3, glow=0.6)), (dd('kid_hook'), dict(flood=1.0, rate=1.0, fill=0.55, glow=1.0))],
         'kid_rate': [(0.0, dict(flood=0.9, rate=1.0, fill=0.6, glow=0.8)), (dd('kid_rate'), dict(flood=1.0, rate=1.0, fill=0.8, glow=1.2))],
         'kid_one': [(0.0, dict(flood=1.0, rate=1.0, fill=0.8, glow=1.2)), (dd('kid_one'), dict(flood=1.0, rate=1.0, fill=1.0, glow=1.2))]}
BB = dict(water=0.0)
BKEYS = {'blood': [(0.0, dict(water=0.05)), (rel(2, 'waters', 'blood'), dict(water=0.45)), (dd('blood'), dict(water=1.0))],
         'blood2': [(0.0, dict(water=1.0)), (dd('blood2'), dict(water=1.6))]}
CB = dict(swell=0.0, inflow=0.0)
CKEYS = {'cells': [(0.0, dict(inflow=0.3)), (rel(3, 'rushes', 'cells'), dict(inflow=1.0)), (dd('cells'), dict(inflow=1.0, swell=0.2))],
         'cells2': [(0.0, dict(inflow=1.0, swell=0.2)), (rel(3, 'swell', 'cells2') - 0.1, dict(inflow=1.0, swell=0.3)), (dd('cells2'), dict(inflow=1.0, swell=1.0))]}
HB = dict(swell=0.0, press=0.0, ache=0.0, zap=0.0)
HKEYS = {'head_trap': [(0.0, dict(swell=0.0)), (dd('head_trap'), dict(swell=0.4, press=0.2))],
         'head_trap2': [(0.0, dict(swell=0.4, press=0.3)), (dd('head_trap2'), dict(swell=1.0, press=1.0))],
         'head_zap': [(0.0, dict(swell=1.0, press=0.8, ache=0.6)), (rel(5, 'seizures,', 'head_zap') - 0.1, dict(swell=1.0, press=0.8, ache=0.3, zap=0.3)),
                      (rel(5, 'seizures,', 'head_zap') + 0.1, dict(swell=1.0, press=0.8, ache=0.2, zap=1.0)), (dd('head_zap'), dict(swell=1.0, press=0.9, zap=1.0))],
         'head_kill': [(0.0, dict(swell=1.0, press=1.0, zap=0.6)), (dd('head_kill'), dict(swell=1.0, press=1.4, zap=0.0))]}
KID_SHOTS = set(KKEYS); BLOOD_SHOTS = set(BKEYS); CELL_SHOTS = set(CKEYS); HEAD_SHOTS = set(HKEYS)
DRINK_SHOTS = {'hook_sam', 'sam_six', 'loop_sam'}
INSIDE = KID_SHOTS | BLOOD_SHOTS | CELL_SHOTS | HEAD_SHOTS
# cameras: (look0, offset0, look1, offset1, lens) in each model's local units (kidneys / head: BodyParts3D mm; blood / cells: m)
CAMS = {'kid_hook': ((0, -90, 1010), (40, -600, 90), (0, -90, 1000), (30, -540, 70), 50),
        'kid_rate': ((-20, -90, 950), (-200, -560, 60), (-20, -90, 945), (-170, -500, 50), 50),
        'kid_one': ((0, -90, 1000), (200, -575, 30), (0, -90, 995), (170, -530, 25), 50),
        'blood': ((0.6, 0.0, 0.0), (-1.25, 0.035, 0.03), (0.6, 0.0, 0.0), (-1.1, 0.03, 0.025), 30),
        'blood2': ((0.4, 0.0, 0.0), (-0.9, -0.05, 0.04), (0.4, 0.0, 0.0), (-0.8, -0.045, 0.035), 30),
        'cells': ((0, 0, 0.01), (0.02, -0.62, 0.06), (0, 0, 0.01), (0.0, -0.66, 0.05), 50),
        'cells2': ((0, 0, 0.01), (-0.08, -0.6, 0.1), (0, 0, 0.01), (-0.08, -0.72, 0.1), 50),
        'head_trap': ((0, -85, 1560), (540, -360, 100), (0, -85, 1560), (500, -335, 90), 50),
        'head_trap2': ((0, -85, 1580), (430, -195, 200), (0, -85, 1580), (390, -170, 190), 50),
        'head_zap': ((0, -85, 1575), (390, -430, 140), (0, -85, 1575), (350, -390, 130), 50),
        'head_kill': ((0, -85, 1560), (440, -390, 80), (0, -85, 1560), (390, -350, 65), 50)}
R = {}
def mcam(name, obj, u, d):
    from mathutils import Vector as V
    l0, o0, l1, o1, lens = CAMS[name]; x = ease(u / max(d, 1e-6)) * 0.4 + 0.6 * u / max(d, 1e-6)
    lk = V(l0).lerp(V(l1), x); of = V(o0).lerp(V(o1), x)
    return obj.world(lk + of), obj.world(lk), float(lens)

def build(rt):
    import bpy, kwwater as KWW, kwlib as Lb
    from mathutils import Vector as V
    M0 = V(rt.FX.macros[mac].M0)
    ck = Lb.coll('kw_kidneys'); R['ck'] = ck; R['k'] = KWW.Kidneys(ck, tuple(M0))
    chd = Lb.coll('kw_head'); R['ch'] = chd; R['h'] = KWW.Head(chd, tuple(M0 + V((3.0, 0, 0))), rz=0.0)
    cb = Lb.coll('kw_blood'); R['cb'] = cb; R['b'] = KWW.Blood(cb, tuple(M0 + V((6.0, 0, 0))))
    cc = Lb.coll('kw_cells'); R['cc'] = cc; R['c'] = KWW.Cells(cc, tuple(M0 + V((9.0, 0, 0))))
    # dark blue backdrops behind the kidneys and the head
    bgm = Lb.mat('kww_bg', (0.04, 0.10, 0.20), 0.7, emit=(0.03, 0.08, 0.17), es=0.8)
    Lb.box('kww_bg_k', (3.0, 0.02, 3.0), tuple(R['k'].world(V((0, 400, 960)))), bgm, ck, bev=0)
    Lb.box('kww_bg_h', (3.0, 3.0, 0.02), tuple(R['h'].world(V((-450, -100, 1560)))), bgm, chd, bev=0, rot=(0, 90, 0))
    # the hand bottle (replaces the kit can's look) + a row of 1 L bottles on the desk
    cbt = Lb.coll('kw_bottles'); R['cbt'] = cbt
    R['hb'] = _hand_bottle(cbt)
    R['row'] = [KWW.bottle(cbt, f'kww_pet{i}', fill=1.0) for i in range(5)]
ep.build_hook = build

def _hand_bottle(c):
    """clear blue sports bottle, the kit can's size (r 33 mm; grip centred), mouth toward the lips, water inside"""
    import bpy, kwwater as KWW, kwlib as Lb
    r = 0.033; NA = 48
    prof = [(0.0, -0.125), (r * 0.9, -0.125), (r, -0.118)] + [(r * (0.985 if k % 2 else 1.0), -0.11 + 0.01 * k) for k in range(15)] + [(r, 0.04), (r * 0.93, 0.05), (0.028, 0.056), (0.028, 0.062)]
    def lathe(nm, pr, mt):
        vs, fs = [], []
        for rr, zz in pr:
            for i in range(NA): a = math.tau * i / NA; vs.append((rr * math.cos(a), rr * math.sin(a), zz))
        for j in range(len(pr) - 1):
            for i in range(NA): fs.append((j * NA + i, j * NA + (i + 1) % NA, (j + 1) * NA + (i + 1) % NA, (j + 1) * NA + i))
        return KWW._mesh(nm, vs, fs, c, mt)
    pl = Lb.mat('kww_sb_plastic', (0.55, 0.80, 1.0), 0.04, trans=1.0, coat=0.4); Lb.bsdf(pl).inputs['IOR'].default_value = 1.49
    root = bpy.data.objects.new('kww_sb', None); c.objects.link(root)
    b = lathe('kww_sb_body', prof, pl); b.parent = root; so = b.modifiers.new('t', 'SOLIDIFY'); so.thickness = 0.0012
    ring = lathe('kww_sb_ring', [(0.0285, 0.055), (0.0305, 0.056), (0.0305, 0.062), (0.0285, 0.063)], Lb.mat('kww_sb_ring', (0.92, 0.94, 0.95), 0.3))
    ring.parent = root
    band = lathe('kww_sb_band', [(r * 1.003, -0.06), (r * 1.003, -0.02)], Lb.mat('kww_sb_band', (0.05, 0.35, 0.85), 0.35, coat=0.3)); band.parent = root
    wm = Lb.mat('kww_sb_water', (0.6, 0.85, 1.0), 0.0, trans=1.0, emit=(0.25, 0.55, 0.9), es=0.25); Lb.bsdf(wm).inputs['IOR'].default_value = 1.33
    w = lathe('kww_sb_w', [(0.0, -0.122), (r * 0.94, -0.12), (r * 0.94, 0.03), (0.0, 0.03)], wm); w.parent = root
    return root

def _dress(rt):
    """first room frame: stand the bottle row on the desk; ride the hand bottle on the kit can"""
    from mathutils import Vector as V
    if R.get('dressed'): return
    st = rt.set_obj.get('room') if hasattr(rt, 'set_obj') else None
    top = getattr(st, 'desk_top', None); dy = getattr(st, 'desk_y', -0.55)
    if top is None: return
    for i, b in enumerate(R['row']):
        # the far half of the desk, clear of both resting hands (fingertips reach ~0.45 m in front of the chest)
        b.location = V((-0.36 + 0.085 * i, dy - 0.06 - 0.02 * (i % 2), top + 0.0045)); b.rotation_euler = (0, 0, 0.4 * i)
    R['dressed'] = True

def frame_hook(rt, t):
    import bpy
    sh = ep.shot_at(t); u = t - sh.t
    mm = rt.FX.macros[mac]
    if sh.set == 'macro' and not mm.coll.hide_render: mm.coll.hide_render = True
    on = {'ck': sh.name in KID_SHOTS, 'ch': sh.name in HEAD_SHOTS, 'cb': sh.name in BLOOD_SHOTS, 'cc': sh.name in CELL_SHOTS, 'cbt': sh.set == 'room'}
    for k, v in on.items():
        if R[k].hide_render == v: R[k].hide_render = not v
    if on['ck']: R['k'].set(t=t, **keyed(KKEYS[sh.name], KB, u))
    if on['ch']: R['h'].set(t=t, **keyed(HKEYS[sh.name], HB, u))
    if on['cb']: R['b'].set(t=t, **keyed(BKEYS[sh.name], BB, u))
    if on['cc']: R['c'].set(t=t, **keyed(CKEYS[sh.name], CB, u))
    if sh.set == 'room':
        _dress(rt)
        can = rt.FX.props.get('can') if hasattr(rt, 'FX') else None
        hold = sh.name in DRINK_SHOTS and can is not None
        if hold:
            R['hb'].matrix_world = can.matrix_world.normalized(); can.hide_render = True
        for ch in R['hb'].children:
            if ch.hide_render == hold: ch.hide_render = not hold
    if sh.name in INSIDE: rt.prop_lights(mm.M0, 1.0, on=False)
    rt.CAM.data.dof.use_dof = sh.name not in INSIDE
ep.frame_hook = frame_hook

def cam_fn(rt, t):
    from mathutils import Vector as V
    sh = ep.shot_at(t); u = t - sh.t
    obj = R['k'] if sh.name in KID_SHOTS else R['h'] if sh.name in HEAD_SHOTS else R['b'] if sh.name in BLOOD_SHOTS else R['c'] if sh.name in CELL_SHOTS else None
    if obj is not None:
        pos, tw, lens = mcam(sh.name, obj, u, sh.length); return pos, tw, V((0, 0, 1)), lens, 64.0, tw
    ep.cam_fn = None
    try: return rt.cam_eval(sh, u)
    finally: ep.cam_fn = cam_fn
ep.cam_fn = cam_fn

MS = dict(set='macro', macro=mac)
def mshot(name, fx=()):
    ep.shot(T[name], name, fx=list(fx), cam=KW.cam.macro(mac, view='wide'), **MS)
FACE = lambda **k: KW.cam.face(sam, **dict(dict(side=-18, push=0.08, aim=(0, 0, 0.02)), **k))
MED = lambda **k: KW.cam.medium(sam, **dict(dict(side=-28, push=0.04, dist=0.95, aim=(0, 0, 0.0)), **k))
def pshot(name, pose, fx=(), cam=None):
    ep.shot(T[name], name, set='room', cast={sam: pose}, fx=list(fx), cam=cam or FACE())
def at_w(i, w, name, lead=0.1): return max(0.05, rel(i, w, name) - lead)
def lw(t_, i, w, name, color='yellow', lead=0.1, tail=0.05, y=0.85):
    a = at_w(i, w, name, lead); return lab(t_, a, dd(name) - a - tail, color=color, y=y)

# ---- 1 HOOK: Sam gulping from a bottle, the empties lined up -> 6 LITERS; 1.0 s inside: water floods the kidneys ----------
pshot('hook_sam', drinking('focus', 0.0, 3.0), fx=[lab('6 LITERS', 0.05, dd('hook_sam') - 0.05, color='red')], cam=MED(side=2, dist=1.08, aim=(0, 0, -0.06)))
mshot('kid_hook', [lab('WATER', 0.0, dd('kid_hook') - 0.05)])
pshot('sam_six', drinking('focus', 0.0, dd('sam_six')), fx=[lab('IN 3 HOURS', 0.05, dd('sam_six') - 0.1, color='red')], cam=MED(side=12, dist=0.86, aim=(0, 0, 0.04)))
# ---- 2: the kidneys only flush ~1 L an hour ----------------------------------------------------------------------------------
mshot('kid_rate', [lw('KIDNEYS', 1, 'kidneys', 'kid_rate', lead=0.05)])
mshot('kid_one', [lab('1 L AN HOUR', 0.05, dd('kid_one') - 0.1, color='green')])
# ---- 3: the rest stays in the blood and waters down its salt ----------------------------------------------------------------
mshot('blood', [lw('BLOOD', 2, 'blood', 'blood', lead=0.1)])
mshot('blood2', [lw('SALT', 2, 'salt.', 'blood2', lead=0.15)])
# ---- 4: water rushes into the cells; they swell like balloons ---------------------------------------------------------------
mshot('cells', [lw('CELLS', 3, 'cells,', 'cells', lead=0.1)])
mshot('cells2', [lw('SWELL', 3, 'swell', 'cells2', color='red', lead=0.1)])
# ---- 5: muscles can stretch, the brain is trapped in the skull ---------------------------------------------------------------
pshot('sam_muscle', desk('nausea'), fx=[lw('MUSCLES STRETCH', 4, 'muscles', 'sam_muscle', lead=0.05)], cam=MED(side=24, dist=0.85))
mshot('head_trap', [lw('BRAIN', 4, 'brain', 'head_trap', lead=0.1)])
mshot('head_trap2', [lw('TRAPPED', 4, 'trapped', 'head_trap2', color='red', lead=0.05)])
# ---- 6: headache, confusion, seizures, it can kill ----------------------------------------------------------------------------
pshot('sam_ache', desk('pain', act=KW.act.wince(at=0.15, hard=1.0)), fx=[lw('HEADACHE', 5, 'headache,', 'sam_ache', color='red', lead=0.12)], cam=FACE(side=-14, push=0.10))
mshot('head_zap', [lab('CONFUSION', 0.05, rel(5, 'seizures,', 'head_zap') - 0.2, color='red'),
                   lw('SEIZURES', 5, 'seizures,', 'head_zap', color='red', lead=0.1)])
mshot('head_kill', [lab('CAN KILL', 0.05, dd('head_kill') - 0.1, color='red')])
# ---- 7: a radio water contest (2007); drink when you're thirsty -> loop --------------------------------------------------------
pshot('sam_woman', desk('worry'), cam=FACE(side=18, push=0.08))
pshot('sam_radio', desk('nausea'), fx=[lw('RADIO CONTEST', 6, 'radio', 'sam_radio', lead=0.1)], cam=MED(side=-20, dist=0.9))
pshot('loop_sam', drinking('focus', 0.0, 3.0), fx=[lw('DRINK WHEN THIRSTY', 6, 'drink', 'loop_sam', color='green', lead=0.15, tail=0.25, y=0.925)], cam=KW.cam.loop())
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
    if sh_.name == 'blood2': return 0.025      # SALT in front of the drops (no DOF inside; clip 0.01)
    if sh_.name in INSIDE: return 0.075
    d = _fd(c); return d - min(0.05, 0.1 * d)
ep.label_dk = _ldk
ep.label_outline = True; ep.label_maxw = 860
ep.hook_inside = ['kid_hook']
ep.run()
