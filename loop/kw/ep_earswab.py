"""Kinda Wild Films NEW13 - Mistakes Everyone Makes: never clean your ears with a cotton swab (twist: the warning is on the box).
Fri "Mistakes" slot (Zeck Felms / Zack #13 pattern), Ben leads.  Facts and sources: kindawild/new13_earswab/facts.md.
Inside shots: kwear.Ear (cut-open ear canal: lining, cartilage, bone, wax, skin flecks on the conveyor belt, eardrum,
Arnold's nerve, a proper cotton swab) and kwear.Skull (BodyParts3D skull + mandible + teeth, CC BY 4.0) on the macro station.
Studio bench: a generic (no brand) swab box with the printed warning.  No blood, no injury picture.
"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_earswab', injury="clean your ears",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_earswab.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.25)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='skyblue')
mac = ep.macro('bone', hole=False)        # its station hosts the ear model + skull (the tube itself is hidden)
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
def lab(t, at, dur=1.2, y=0.80, color='yellow', **k): return KW.fx.label(t, at=max(0.0, at), pos=(0.5, y), dur=max(0.4, dur), color=color, **k)
I = KW.fx.item
SWAB = KW.hand.hold('swab', where='ear')
desk = lambda face='neutral', **k: KW.pose('sit', at='desk', face=face, **k)
TZ = 0.9; BX = 63.10
def bench(): return I('bench', (63.1, 0.0, 0.0), style='table', top=(1.3, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def C(pos, look, lens): return (tuple(pos), tuple(look), float(lens))
def CA(look, dist, lens, elev=30.0, dx=0.0):
    e = math.radians(elev); return C((look[0] + dx, look[1] - dist * math.cos(e), look[2] + dist * math.sin(e)), look, lens)
ep.sound(0.0, 'thud', 1.0); ep.sound(0.05, 'tick', 0.9)

# ---- shot starts (vo.json word times) ---------------------------------------------------------------------------------------
T = dict(hook_ben=0.0, canal_hook=1.0, ben_wince=1.9,
         skull_where=L(1) - 0.1, canal_belt=W(1, 'the') - 0.1, canal_belt2=W(1, 'belt') - 0.1,
         ben_push=L(2) - 0.1, canal_push=W(2, 'that') - 0.1, canal_pack=W(2, 'packing') - 0.1,
         canal_wipe=L(3) - 0.1, canal_dry=W(3, 'skin') - 0.1, ben_again=W(3, 'so') - 0.1,
         ben_cough=L(4) - 0.1, canal_nerve=W(4, "that's") - 0.1,
         ben_elbow=L(5) - 0.1, elbow_rule=W(5, 'smaller') - 0.1,
         box_wide=L(6) - 0.1, box_warn=W(6, "warning's") - 0.1, loop_ben=W(6, 'on') - 0.05)
def nx(name):
    ks = list(T); i = ks.index(name); return T[ks[i + 1]] if i + 1 < len(ks) else ep.duration
def dd(name): return nx(name) - T[name]
def rel(i, w, name): return W(i, w) - T[name]

# ---- ear-model shots: state keys (local t -> Ear.set kwargs) and cameras in ear-local mm (K = 10) -------------------------
EAR = {}
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
EKEYS = {
    'canal_hook': [(0.0, dict(swab=0.15, push=1.0)), (0.6, dict(swab=0.62, push=1.0, plug=0.2)), (0.9, dict(swab=0.75, push=1.0, plug=0.7))],
    'canal_opp': [(0.0, dict(swab=0.62, push=1.0, plug=0.2)), (0.6, dict(swab=0.80, push=1.0, plug=0.9))],
    'canal_belt': [(0.0, dict(flow=0.0)), (2.0, dict(flow=4.5))],
    'canal_belt2': [(0.0, dict(flow=4.5)), (1.8, dict(flow=8.5))],
    'canal_push': [(0.0, dict(swab=0.12, push=1.0)), (1.3, dict(swab=0.66, push=1.0))],
    'canal_pack': [(0.0, dict(swab=0.66, push=1.0, plug=0.15)), (1.5, dict(swab=0.80, push=1.0, plug=1.0))],
    'canal_wipe': [(0.0, dict(swab=0.55, wax=0.35, plug=1.0, flecks=0.4)), (1.2, dict(swab=0.0, wax=0.0, plug=1.0, flecks=0.0, dry=0.2))],
    'canal_dry': [(0.0, dict(swab=0.0, wax=0.0, plug=1.0, flecks=0.0, dry=0.2)), (1.0, dict(swab=0.0, wax=0.0, plug=1.0, flecks=0.0, dry=1.0))],
    'canal_nerve': [(0.0, dict(swab=0.35, nerve=0.0, flecks=0.6)), (0.6, dict(swab=0.45, nerve=1.0, flecks=0.6)), (2.2, dict(swab=0.45, nerve=1.0, flecks=0.6))],
}
EBASE = dict(swab=0.0, push=0.0, plug=0.0, wax=1.0, flow=0.0, dry=0.0, nerve=0.0, flecks=1.0)
def estate(name, u):
    ks = EKEYS.get(name, [(0.0, {})]); full = []; cur = dict(EBASE)
    for tk, kv in ks: cur = dict(cur, **kv); full.append((tk, dict(cur)))
    if u <= full[0][0]: return full[0][1]
    for (t0, a), (t1, b) in zip(full, full[1:]):
        if u <= t1:
            x = ease((u - t0) / max(1e-6, t1 - t0)); return {k: a[k] + (b[k] - a[k]) * x for k in a}
    return full[-1][1]
# camera: (look0 mm, offset0 mm, look1, offset1, lens); offsets: -y = toward the cut face (camera side)
ECAM = {'canal_hook': ((17, 0, 0), (5, -46, 8), (15, 0, 0), (4, -41, 6), 50),
        'canal_opp': ((6, 0, 0), (3, -34, 7), (4, 0, 0), (2, -30, 6), 50),
        'canal_belt': ((13, 0, 0), (3, -56, 10), (14, 0, 0), (3, -51, 9), 50),
        'canal_belt2': ((21, 0, 0), (-5, -40, 7), (22, 0, 0), (-4, -37, 6), 50),
        'canal_push': ((17, 0, 0), (4, -46, 8), (13, 0, 0), (3, -42, 7), 50),
        'canal_pack': ((5, 0, 0), (2, -34, 7), (4, 0, 0), (2, -30, 6), 50),
        'canal_wipe': ((16, 0, 0), (4, -50, 8), (15, 0, 0), (3, -47, 7), 50),
        'canal_dry': ((12, 0, 0), (-4, -38, 7), (12, 0, 0), (-3, -35, 6), 50),
        'canal_nerve': ((12, 0, -2), (-4, -48, 5), (11, 0, -2), (-3, -44, 4), 50)}
def ecam(name, u, d):
    l0, o0, l1, o1, lens = ECAM[name]; x = ease(u / max(d, 1e-6)) * 0.4 + 0.6 * u / max(d, 1e-6)
    from mathutils import Vector as V
    lk = V(l0).lerp(V(l1), x); of = V(o0).lerp(V(o1), x)
    E = EAR['e']; return E.world(lk + of), E.world(lk), 50.0 if lens is None else float(lens)
def skcam(u, d):
    from mathutils import Vector as V
    S = EAR['s']; x = ease(u / max(d, 1e-6)) * 0.5 + 0.5 * u / max(d, 1e-6)
    P = S.world(kwear_PORUS())
    cent = S.world((0.0, -90.0, 1525.0))
    tg = cent.lerp(P, 0.25 + 0.75 * x)
    pos0 = P + V((0.52, -0.30, 0.05)); pos1 = P + V((0.11, -0.035, 0.006))
    return pos0.lerp(pos1, x ** 1.4), tg, 50.0
def kwear_PORUS():
    import kwear; return kwear.PORUS_L
EAR_SHOTS = set(ECAM)

def build(rt):
    import bpy, kwear, kwlib as Lb
    from mathutils import Vector as V
    M0 = rt.FX.macros[mac].M0
    c = Lb.coll('kw_ear')
    EAR['e'] = kwear.Ear(c, origin=tuple(M0), K=10.0)
    cs = Lb.coll('kw_skull')
    EAR['s'] = kwear.Skull(cs, porus=tuple(V(M0) + V((2.0, 0.0, 0.25))))
    EAR['c'], EAR['cs'] = c, cs
    # own lights for the ear station (the macro station lights stay, these add the raking key)
    def light(n, loc, e, s, coll, look):
        ld = bpy.data.lights.new(n, 'AREA'); ld.energy = e; ld.size = s; o = bpy.data.objects.new(n, ld); coll.objects.link(o); o.location = loc
        o.rotation_euler = (V(look) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    eL = EAR['e'].world((12, 0, 0))
    light('ear_key', eL + V((-0.45, -0.65, 0.75)), 9, 0.5, c, eL); light('ear_rim', eL + V((0.5, 0.4, 0.6)), 6, 0.4, c, eL)
    sL = EAR['s'].world(kwear.PORUS_L)
    light('skull_key', sL + V((0.6, -0.5, 0.5)), 10, 0.5, cs, sL); light('skull_rim', sL + V((-0.3, 0.6, 0.4)), 7, 0.5, cs, sL)
    _box(c=Lb.coll('kw_box'))
    _ben_swab(Lb.coll('kw_benswab'))
    # the kit's 'hold at ear' puts the palm ~12 cm off the ear; a swab is ~7.5 cm, so bring the hand in to ~6 cm
    _hg0 = rt.hand_goal
    def _hand_goal(ra, side, h, u, t):
        r = _hg0(ra, side, h, u, t)
        if h is not None and h.kind == 'hold' and getattr(h, 'at', None) == 'ear':
            pt, nr = rt.part_world(ra, 'ear_l' if side == 'L' else 'ear_r')
            D = pt + nr * 0.058 - V((0, 0, 0.025))
            r = (D,) + tuple(r[1:])
        return r
    rt.hand_goal = _hand_goal
ep.build_hook = build

BOX = {}
def _plainfont():
    """box print: a plain sans (the label font has overlapping glyph contours that show dark wedges when filled flat)"""
    import bpy, os
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '<builtin>'):
        if f == '<builtin>' or os.path.exists(f):
            try: return bpy.data.fonts.load(f, check_existing=True)
            except Exception: pass
def _box(c):
    import bpy, kwlib as Lb
    from mathutils import Vector as V
    w, d_, h = 0.115, 0.062, 0.092; x0, y0 = BX, 0.02
    card = Lb.mat('box_card', (0.80, 0.82, 0.86), 0.45, coat=0.25)
    blue = Lb.mat('box_blue', (0.01, 0.07, 0.36), 0.4, coat=0.3)
    red = Lb.mat('box_red', (0.50, 0.005, 0.005), 0.45, coat=0.3)
    ink = Lb.mat('box_ink', (0.02, 0.05, 0.20), 0.5); wink = Lb.mat('box_wink', (0.98, 0.98, 0.98), 0.5)
    objs = [Lb.box('box_body', (w, d_, h), (x0, y0, TZ + h / 2), card, c, bev=0.002),
            Lb.box('box_band', (w + 0.0008, d_ + 0.0008, 0.020), (x0, y0, TZ + h - 0.010), blue, c, bev=0.0015),
            Lb.box('box_warn', (w * 0.94, 0.0012, 0.028), (x0, y0 - d_ / 2 - 0.0003, TZ + 0.021), red, c, bev=0.0004)]
    def txt(name, body, size, mt, z, y=None):
        o = Lb.text3d(name, body, size, mt, c, extrude=0.02); o.data.bevel_depth = 0.0; o.data.extrude = 0.00025; o.data.font = _plainfont(); o.location = (x0, (y if y is not None else y0 - d_ / 2 - 0.0012), z); return o
    objs += [txt('box_t1', 'COTTON SWABS', 0.0118, ink, TZ + h - 0.036),
             txt('box_t2', '100 % COTTON TIPS', 0.0062, ink, TZ + h - 0.050),
             txt('box_t0', 'SOFT  .  GENTLE', 0.0060, wink, TZ + h - 0.010, y=y0 - d_ / 2 - 0.0012),
             txt('box_w1', 'WARNING: DO NOT INSERT', 0.0074, wink, TZ + 0.0275, y=y0 - d_ / 2 - 0.0016),
             txt('box_w2', 'SWAB INTO EAR CANAL', 0.0074, wink, TZ + 0.0145, y=y0 - d_ / 2 - 0.0016)]
    # loose swabs on the bench in front of the box
    stick = Lb.mat('bswab_stick', (0.97, 0.97, 0.98), 0.35, coat=0.3); cot = Lb.mat('bswab_cot', (0.99, 0.99, 0.99), 0.9, sss=0.3); Lb.bumpy(cot, 2600.0, 0.6, dist=0.0003)
    for i, (dx, dy, rz) in enumerate([(-0.035, -0.075, 8), (0.0, -0.088, -5), (0.04, -0.07, 14)]):
        objs += _swab_objs(c, f'bswab{i}', stick, cot, (x0 + dx, y0 + dy, TZ + 0.0026), rz)
    BOX['objs'] = objs
    for o in objs: o.hide_render = True
def _swab_objs(c, nm, stick, cot, loc, rz):
    import kwlib as Lb
    from mathutils import Matrix, Vector as V
    import bpy
    piv = bpy.data.objects.new(nm, None); c.objects.link(piv); piv.matrix_world = Matrix.Translation(V(loc)) @ Matrix.Rotation(math.radians(rz), 4, 'Z')
    s = Lb.cyl(nm + '_s', 0.00125, 0.066, (0, 0, 0), stick, c, rot=(0, 90, 0), verts=16); s.parent = piv
    out = [s, piv]
    for sg in (-1, 1):
        b = Lb.ico(nm + f'_b{sg}', 1.0, (0, 0, 0), cot, c, sub=3); b.parent = piv; b.scale = (0.0072, 0.0026, 0.0026); b.location = (sg * 0.035, 0, 0)
        out.append(b)
    return out
def _ben_swab(c):
    import kwlib as Lb
    stick = Lb.mat('benswab_stick', (0.97, 0.97, 0.98), 0.35, coat=0.3); cot = Lb.mat('benswab_cot', (0.99, 0.99, 0.99), 0.9, sss=0.3); Lb.bumpy(cot, 2600.0, 0.6, dist=0.0003)
    objs = _swab_objs(c, 'benswab', stick, cot, (0, 0, -5), 0)
    BOX['ben'] = objs[1]; BOX['ben_objs'] = objs

def _place_ben_swab(rt, on, depth=0.004):
    """the swab runs from just inside his right ear opening out toward his right hand (the kit 'swab' cylinder is hidden)"""
    import bpy
    from mathutils import Matrix, Vector as V
    for o in bpy.data.objects:
        if o.name.startswith('kw_swab') and not o.hide_render: o.hide_render = True
    for o in BOX['ben_objs']:
        if o.type == 'MESH' and o.hide_render == on: o.hide_render = not on
    if not on: return
    ra = rt.actors[ben]; bpy.context.view_layer.update()
    pt, nr = rt.part_world(ra, 'ear_r')
    try: wr = rt.bw(ra.p, 'wrist.R')
    except Exception: wr = pt + nr * 0.12 - V((0, 0, 0.06))
    tip = pt - nr * depth
    hand = wr + (pt - wr).normalized() * 0.055
    d = (hand - tip).normalized(); ctr = tip + d * 0.035
    R = d.to_track_quat('X', 'Z').to_matrix().to_4x4()
    BOX['ben'].matrix_world = Matrix.Translation(ctr) @ R

def frame_hook(rt, t):
    import bpy
    sh = ep.shot_at(t); u = t - sh.t
    ear_on = sh.name in EAR_SHOTS; sk_on = sh.name == 'skull_where'
    mm = rt.FX.macros[mac]
    if sh.set == 'macro' and not mm.coll.hide_render: mm.coll.hide_render = True
    if EAR['c'].hide_render == ear_on: EAR['c'].hide_render = not ear_on
    if EAR['cs'].hide_render == sk_on: EAR['cs'].hide_render = not sk_on
    if ear_on: EAR['e'].set(**estate(sh.name, u))
    if ear_on or sk_on: rt.prop_lights(mm.M0, 1.0, gain=0.12 if ear_on else 0.25)
    if sk_on: EAR['s'].set(ring=ease((u - 0.3) / 0.5))
    box_on = sh.name in ('box_wide', 'box_warn')
    for o in BOX['objs']:
        if o.type in ('MESH', 'FONT') and o.hide_render == box_on: o.hide_render = not box_on
    _place_ben_swab(rt, sh.name in SWAB_SHOTS)
    rt.CAM.data.dof.use_dof = not (ear_on or sk_on or box_on)
ep.frame_hook = frame_hook

def cam_fn(rt, t):
    from mathutils import Vector as V
    sh = ep.shot_at(t); u = t - sh.t
    if sh.name in EAR_SHOTS: pos, tw, lens = ecam(sh.name, u, sh.length)
    elif sh.name == 'skull_where': pos, tw, lens = skcam(u, sh.length)
    else:
        ep.cam_fn = None
        try: r = rt.cam_eval(sh, u)
        finally: ep.cam_fn = cam_fn
        if sh.name in SWAB_SHOTS and r is not None:    # slide the frame toward his right hand so the whole hand + swab show
            pos, tw, up = V(r[0]), V(r[1]), V(r[2]); rgt = (tw - pos).cross(up).normalized()
            off = -rgt * 0.045
            r = (pos + off, tw + off) + tuple(r[2:])
        return r
    return pos, tw, V((0, 0, 1)), lens, 64.0, tw
ep.cam_fn = cam_fn

MS = dict(set='macro', macro=mac)
def mshot(name, fx=()):
    ep.shot(T[name], name, fx=list(fx), cam=KW.cam.macro(mac, view='wide'), **MS)
def bshot(name, face='neutral', act=None, fx=(), cam=None, swab=True, **k):
    kw_ = dict(face=face, **k)
    if swab: kw_['right'] = SWAB
    if act is not None: kw_['act'] = act
    ep.shot(T[name], name, set='room', cast={ben: desk(**kw_)}, fx=list(fx),
            cam=cam or KW.cam.medium(ben, side=-42, push=0.06, dist=0.70, aim=(0, 0, 0.12)))
SWAB_SHOTS = {'hook_ben', 'ben_wince', 'ben_push', 'ben_again', 'ben_cough', 'loop_ben'}

# ---- 1 HOOK: Ben with a swab at his ear -> NEVER; 1.0 s the cut-open canal: the swab rams the wax in -> BACKFIRES -----------
bshot('hook_ben', face='focus', fx=[lab('NEVER', 0.05, dd('hook_ben') - 0.05, color='red', y=0.86)],
      cam=KW.cam.medium(ben, side=-46, push=0.12, dist=0.60, aim=(0, 0, 0.13)))
mshot('canal_hook', [lab('EAR CANAL', 0.08, dd('canal_hook') - 0.12, y=0.84)])
bshot('ben_wince', face='wince', fx=[lab('BACKFIRES', max(0.05, rel(0, 'backfires.', 'ben_wince') - 0.1), dd('ben_wince') - max(0.05, rel(0, 'backfires.', 'ben_wince') - 0.1) - 0.05, color='red', y=0.88)],
      cam=KW.cam.face(ben, side=-40, push=0.10, aim=(0, 0, 0.065)))
# canal_opp (plug close-up) replaced by Ben's wince: the hook gate wants a big picture change between 1 s and 2 s
ep.sound(T['canal_hook'] + 0.4, 'pressure', 0.6)
# ---- 2: your ears clean themselves (real skull, push into the ear hole); the conveyor belt carries the wax out --------------
ep.shot(T['skull_where'], 'skull_where', fx=[lab('SELF-CLEANING', rel(1, 'clean', 'skull_where') - 0.1, dd('skull_where') - rel(1, 'clean', 'skull_where') - 0.05, color='green', y=0.84)],
        cam=KW.cam.macro(mac, view='wide'), **MS)
mshot('canal_belt', [lab('CONVEYOR BELT', rel(1, 'conveyor', 'canal_belt') - 0.15, dd('canal_belt') - rel(1, 'conveyor', 'canal_belt') + 0.1, y=0.84)])
mshot('canal_belt2', [lab('WAX OUT', rel(1, 'wax', 'canal_belt2') - 0.1, dd('canal_belt2') - rel(1, 'wax', 'canal_belt2') + 0.05, color='green', y=0.84)])
# ---- 3: the swab shoves wax deeper, packing it in towards the eardrum ---------------------------------------------------------
bshot('ben_push', face='focus', fx=[])
mshot('canal_push', [lab('DEEPER', rel(2, 'deeper,', 'canal_push') - 0.1, dd('canal_push') - rel(2, 'deeper,', 'canal_push') - 0.05, color='red', y=0.84)])
mshot('canal_pack', [lab('EARDRUM', rel(2, 'eardrum.', 'canal_pack') - 0.15, dd('canal_pack') - rel(2, 'eardrum.', 'canal_pack') + 0.05, y=0.84)])
ep.sound(T['canal_pack'] + 0.6, 'pinch', 0.7)
# ---- 4: wipe the rest off -> dry, itchy -> you swab again ------------------------------------------------------------------
mshot('canal_wipe', [lab('WIPED OFF', 0.15, dd('canal_wipe') - 0.2, y=0.84)])
mshot('canal_dry', [lab('DRY + ITCHY', max(0.05, rel(3, 'dries', 'canal_dry') - 0.1), dd('canal_dry') - max(0.05, rel(3, 'dries', 'canal_dry') - 0.1) - 0.05, color='red', y=0.84)])
bshot('ben_again', face='focus', act=KW.act.scratch(at=0.1), fx=[lab('AGAIN', 0.15, dd('ben_again') - 0.2, y=0.88)])
# ---- 5: if it makes you cough, that's a nerve in your ear (Arnold's nerve) --------------------------------------------------
bshot('ben_cough', face='surprise', act=KW.act.cough(at=0.2, n=2, gap=0.35), fx=[lab('COUGH?', 0.1, dd('ben_cough') - 0.15, y=0.88)])
mshot('canal_nerve', [lab('NERVE', rel(4, 'nerve', 'canal_nerve') - 0.1, dd('canal_nerve') - rel(4, 'nerve', 'canal_nerve') - 0.05, y=0.84)])
# ---- 6: doctors: nothing smaller than your elbow --------------------------------------------------------------------------
bshot('ben_elbow', swab=False, face='neutral', fx=[lab('DOCTORS SAY', 0.05, dd('ben_elbow') - 0.1, y=0.88)],
      cam=KW.cam.face(ben, side=14, push=0.08, aim=(0, 0, 0.065)))
bshot('elbow_rule', swab=False, face='focus', act=KW.act.shake_head(at=0.15, n=2),
      fx=[lab('ELBOW RULE', rel(5, 'elbow', 'elbow_rule') - 0.15, dd('elbow_rule') - rel(5, 'elbow', 'elbow_rule') + 0.1, color='green', y=0.88)],
      cam=KW.cam.medium(ben, side=22, push=0.06, dist=0.75, aim=(0, 0, 0.12)))
# ---- 7: the twist: the warning is printed right on the box -> loop -----------------------------------------------------------
BC = (BX, 0.02 - 0.031, TZ + 0.050); BW = (BX, 0.02 - 0.031, TZ + 0.022)
B0 = CA(BC, 0.40, 50, elev=16); B0b = CA(BC, 0.34, 50, elev=15, dx=0.01); B1 = CA(BW, 0.25, 50, elev=8); B1b = CA(BW, 0.22, 50, elev=8)
ep.shot(T['box_wide'], 'box_wide', set='studio', fx=[bench(), lab('TWIST', 0.05, dd('box_wide') - 0.1, y=0.84)],
        cam=KW.cam.path([(0.0, *B0), (dd('box_wide'), *B0b)], fstop=16.0))
ep.shot(T['box_warn'], 'box_warn', set='studio', fx=[bench()], cam=KW.cam.path([(0.0, *B1), (dd('box_warn'), *B1b)], fstop=16.0))
bshot('loop_ben', face='focus', cam=KW.cam.loop())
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
    for m_ in bpy.data.materials:      # fishbone lesson: lit lacquer reads olive on a dark station -> self-lit there
        if m_.name.startswith('KW label | candy lacquer') and m_.node_tree:
            for n_ in m_.node_tree.nodes:
                if n_.type == 'BSDF_PRINCIPLED':
                    n_.inputs['Emission Color'].default_value = n_.inputs['Base Color'].default_value
                    n_.inputs['Emission Strength'].default_value = 0.8 if dark else 0.055
    if sh_.name in EAR_SHOTS or sh_.name == 'skull_where': return 0.075
    if sh_.name in ('box_wide', 'box_warn'): return 0.075
    d = _fd(c); return d - min(0.05, 0.1 * d)
ep.label_dk = _ldk
ep.label_outline = True; ep.label_maxw = 860
ep.hook_inside = ['canal_hook']
ep.run()
