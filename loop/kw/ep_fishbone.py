"""Kinda Wild Films NEW10 - a 4 cm fish bone skipped a man's throat and rode his whole gut (Suining, Sichuan, China).
kwkit + kwprops.fishbone (4 cm bone: glow / gone) + kwprops.hotpot (Sichuan fish hotpot, one bone poking out: glow / bone)
+ kwprops.gut_model (see-through teaching gut: the bone travels station 0..4, pierce, red, abscess, trail)
+ kwbody organs 'rectum' and 'fishbone' (x-ray: the bone lies in the lower rectum wall, tip out).
Case (news 12-13 Dec 2026): Cover News / 封面新闻 (reporter 刘虎) 12 Dec via 163.com http://c.m.163.com/news/a/LDUTOO760514D3UH.html
same text 川观新闻 https://cbgc.scol.com.cn/news/8219909 ; Weibo trending #男子肛门痛一周真凶是4厘米鱼刺# (Suining man).
Facts: kindawild/new10_fishbone/facts.md.  Cast: Ben (HG m_young_caucasian, patient) + Howard (doctor, HG m_old_caucasian).
No blood, no open wound, no surgery gore: the abscess is a glowing pocket on the teaching model, the bone is shown in a dish.
"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_fishbone', injury="fish bone",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_fishbone.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.25)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
doc = ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True)
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=max(0.0, at), pos=(0.5, y), dur=max(0.4, dur), **(k or YL))
I = KW.fx.item
st = lambda face='neutral', **k: KW.pose('stand', at='studio.centre', face=face, **k)
desk = lambda face='neutral', **k: KW.pose('sit', at='desk', face=face, **k)
bed = lambda face='neutral', **k: KW.pose('sit', at='bed_sit', face=face, **{'left': 'lap', 'right': 'lap', **k})
DOC = lambda **k: KW.pose('stand', at='bedside_r', left='clipboard', face=k.pop('face', 'focus'), look=ben, **k)
XR = dict(set='xray', xray=ben, organs=['esophagus', 'stomach', 'intestines', 'rectum', 'fishbone'])
# ---- studio bench: hotpot (left), the hero bone + pen (middle), kidney dish (front right), see-through gut model (back right)
TZ = 0.9; PX = 62.78; HX = 63.10; DX = 63.36; DY = -0.14; MX = 63.50; MY = 0.14
def bench(): return I('bench', (63.1, 0.0, 0.0), style='table', top=(1.3, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def pot(**k0):
    k = {'glow': 0.0, 'bone': 1.0}; k.update(k0); return I('hotpot', (PX, 0.0, TZ), rz=0.0, keys=[(0.0, k)])
RZ = 90.0       # long thin props turned 90 deg so they run up the portrait frame (13 Dec lesson)
def bone(keys=(), **k0):
    k = {'glow': 0.0, 'gone': 0.0}; k.update(k0); return I('fishbone', (HX, 0.045, TZ + 0.0002), rz=RZ, keys=[(0.0, k)] + list(keys))
def pen(): return I('pen', (HX + 0.014, 0.0, TZ), rz=RZ)
def dish(): return I('kidney_dish', (DX, DY, TZ), rz=0)
def model(keys=(), **k0):
    k = {'bone': 0.0, 'pierce': 0.0, 'red': 0.0, 'abscess': 0.0, 'glow': 1.0, 'trail': 1.0, 'gone': 0.0}; k.update(k0)
    keys = list(keys)
    if keys and keys[0][0] <= 0.0: k.update(keys.pop(0)[1])     # a key at 0 s merges (two 0 s keys left frame 0 on the defaults)
    return I('gut_model', (MX, MY, TZ), rz=0.0, keys=[(0.0, k)] + keys)
def C(pos, look, lens): return (tuple(pos), tuple(look), float(lens))
def CA(look, dist, lens, elev=58.0, dx=0.01):    # high top-down bench cams
    e = math.radians(elev); return C((look[0] + dx, look[1] - dist * math.cos(e), look[2] + dist * math.sin(e)), look, lens)
def MP(z, x=0.0, y=0.0): return (MX + x, MY + y, TZ + z)       # a point on the gut model (model-local x, y, height z)
# the gut model faces -Y: near-level cams from the front
GW0 = CA(MP(0.25), 0.98, 50, elev=6); GW1 = CA(MP(0.25), 0.90, 50, elev=6, dx=0.02)
GE0 = CA(MP(0.40, 0.01), 0.36, 50, elev=8); GE1 = CA(MP(0.33, 0.04), 0.34, 50, elev=8, dx=0.02)
GS0 = CA(MP(0.29, 0.05), 0.40, 50, elev=10); GS1 = CA(MP(0.27, 0.04), 0.36, 50, elev=10, dx=-0.02)
GI0 = CA(MP(0.19, 0.0), 0.44, 50, elev=10); GI1 = CA(MP(0.13, 0.03), 0.42, 50, elev=10, dx=0.02)
GR0 = CA(MP(0.08, 0.03), 0.34, 50, elev=12); GR1 = CA(MP(0.055, 0.01), 0.26, 50, elev=12, dx=0.02)
GP0 = CA(MP(0.05, 0.015), 0.22, 50, elev=14); GP1 = CA(MP(0.05, 0.02), 0.18, 50, elev=14, dx=0.015)
HC = (HX, 0.0, TZ + 0.003); H0 = CA(HC, 0.20, 50); H1 = CA(HC, 0.17, 50, dx=0.005)
PC = (HX + 0.008, 0.046, TZ + 0.002); P0 = CA(PC, 0.16, 50, elev=72, dx=0.0); P1 = CA(PC, 0.14, 50, elev=72, dx=0.0)
KC = (PX, 0.0, TZ + 0.06); K0 = CA(KC, 0.50, 50, elev=60); K1 = CA(KC, 0.42, 50, elev=60, dx=0.015)
KB = (PX + 0.045, -0.05, TZ + 0.07); KB0 = CA(KB, 0.24, 50, elev=55); KB1 = CA(KB, 0.20, 50, elev=55, dx=0.01)
DC = (DX + 0.004, DY + 0.002, TZ + 0.014); D0 = CA(DC, 0.21, 50); D1 = CA(DC, 0.18, 50, dx=0.004)
def sshot(t, name, fx, c0, c1, dur=2.2, fs=16.0):
    ep.shot(t, name, set='studio', fx=[bench(), pot(), dish()] + fx, cam=KW.cam.path([(0.0, *c0), (dur, *c1)], fstop=fs))
GH0 = CA(MP(0.055, 0.01), 0.20, 50, elev=12, dx=0.0); GH1 = CA(MP(0.055, 0.01), 0.185, 50, elev=12, dx=0.006)
DISH_BONE = I('fishbone', (DX + 0.004, DY + 0.002, TZ + 0.012), rz=70.0, keys=[(0.0, {'glow': 0.25, 'gone': 0.0})])
ep.sound(0.0, 'thud', 1.0); ep.sound(0.05, 'tick', 0.9)
# ---- 14 Dec fix round: the organs INSIDE Ben (BodyParts3D gut + trunk skeleton, kwanat) -----------------------------------
ANAT = {}
PIERCED_A = {'bone': 4.0, 'pierce': 1.0, 'red': 1.0, 'trail': 0.0}
def _anim(name, d):
    return {'pierce_hook': [(0.0, PIERCED_A)], 'xray_hook': [(0.0, PIERCED_A)], 'loop_xray': [(0.0, PIERCED_A)],
            'model_hook': [(0.0, {'bone': 0.0}), (d - 0.1, {'bone': 4.0})],
            'xr_throat': [(0.0, {'bone': 0.0}), (d, {'bone': 0.3})],
            'model_eso': [(0.0, {'bone': 0.1}), (d - 0.05, {'bone': 0.9})],
            'model_sto': [(0.0, {'bone': 0.85}), (d - 0.05, {'bone': 1.12})],
            'model_int': [(0.0, {'bone': 1.12}), (d - 0.05, {'bone': 2.6})],
            'model_last': [(0.0, {'bone': 2.6}), (d - 0.05, {'bone': 4.0})],
            'model_pierce': [(0.0, {'bone': 4.0}), (0.3, {'bone': 4.0, 'pierce': 1.0, 'red': 1.0, 'trail': 0.0})],
            'model_pus': [(0.0, dict(PIERCED_A, abscess=0.0)), (0.6, dict(PIERCED_A, abscess=1.0))]}.get(name)
#  camera: (target 0, offset 0, target 1, offset 1, lens) in Ben's rest axes (x = his left, -y = his front); offsets in metres
SIDE = lambda k=1.0, z=0.06: (-0.40 * k, -0.40 * k, z * k)       # HG stills: front-right 45 deg (the HG glass back edge read jagged in profile)
ACAM = {'pierce_hook': ('hook', SIDE(0.72), 'hook', SIDE(0.67), 50),
        'xray_hook': ('low+', (0.08, -0.92, 0.08), 'low+', (0.05, -0.84, 0.07), 50),
        'model_hook': ('trunk', (0.12, -1.70, 0.05), 'trunk', (0.08, -1.60, 0.05), 50),
        'xr_throat': ('eso_mid', (-0.50, -0.66, 0.04), 'eso_mid', (-0.42, -0.62, 0.03), 50),
        'model_eso': ('eso_mid', (-0.40, -0.62, 0.0), 'eso_low', (-0.34, -0.60, 0.0), 50),
        'model_sto': ('sto', (0.10, -0.74, 0.04), 'sto', (0.06, -0.68, 0.04), 50),
        'model_int': ('small', (0.06, -0.92, 0.03), 'small', (0.04, -0.85, 0.03), 50),
        'model_last': ('colon', (0.05, -0.98, 0.05), 'hook', SIDE(1.25), 50),
        'model_pierce': ('hook', SIDE(0.70), 'hook', SIDE(0.63), 50),
        'model_pus': ('wall', (-0.30, -0.34, 0.03), 'wall', (-0.27, -0.30, 0.03), 50),
        'loop_xray': ('hook', SIDE(0.80), 'hook', SIDE(0.72), 50)}
AHIDE = {'pierce_hook': ('pelvis',), 'model_last': ('pelvis',), 'model_pierce': ('pelvis',), 'model_pus': ('pelvis',), 'loop_xray': ('pelvis',)}
def _tp(k):
    A = ANAT['a']
    if k == 'wall': return A.wall
    if k == 'hook': return A.wall + V3((0.005, -0.015, 0.018))
    if k == 'low+': return A.P['low'] + V3((0, 0, 0.07))
    if k == 'trunk': return (A.P['eso_top'] + A.P['low']) / 2
    if k == 'eso_low': return A.P['eso_mid'].lerp(A.P['sto'], 0.5)
    return A.P[k]
def V3(v):
    from mathutils import Vector; return Vector(v)
def _ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def _state(name, u, d):
    ks = _anim(name, d)
    if not ks: return None
    base = {'bone': 0.0, 'pierce': 0.0, 'red': 0.0, 'abscess': 0.0, 'trail': 1.0, 'glow': 1.0}
    full = []; cur = dict(base)
    for tk, kv in ks: cur = dict(cur, **kv); full.append((tk, dict(cur)))
    if u <= full[0][0]: return full[0][1]
    for (t0, a), (t1, b) in zip(full, full[1:]):
        if u <= t1:
            x = _ease((u - t0) / max(1e-6, t1 - t0)); return {k: a[k] + (b[k] - a[k]) * x for k in a}
    return full[-1][1]
RULER = []
def _ruler():
    import bpy, kwlib as Lb
    c = Lb.coll('kw_ruler'); y0 = 0.025; x0 = HX + 0.007; w = 0.026; ln = 0.15
    wood = Lb.mat('ruler_wood', (0.93, 0.89, 0.78), 0.55); Lb.bumpy(wood, 300.0, 0.05, stretch=(1, 40, 1))
    ink = Lb.mat('ruler_ink', (0.02, 0.02, 0.02), 0.6)
    RULER.append(Lb.box('ruler', (w, ln, 0.0016), (x0 + w / 2, y0 - 0.008 + ln / 2, TZ + 0.0008), wood, c, bev=0.0004))
    for mm in range(0, 131):
        L_ = 0.0065 if mm % 10 == 0 else (0.0045 if mm % 5 == 0 else 0.003)
        RULER.append(Lb.box(f'tick{mm}', (L_, 0.00028, 0.0002), (x0 + L_ / 2, y0 + mm / 1000.0, TZ + 0.0017), ink, c, bev=0))
        if mm % 10 == 0:
            o = Lb.text3d(f'cm{mm}', str(mm // 10), 0.0052, ink, c, extrude=0.02); o.rotation_euler = (0, 0, 0)
            o.location = (x0 + 0.0115, y0 + mm / 1000.0, TZ + 0.0017); RULER.append(o)
    import kwprops as KP
    from mathutils import Matrix as Mx
    bm_ = KP._bone_mat('ruler_bone_mat'); Lb.bsdf(bm_).inputs['Emission Strength'].default_value = 0.6
    piv = bpy.data.objects.new('ruler_bone_piv', None); c.objects.link(piv)
    piv.matrix_world = Mx.Translation((x0 - 0.0045, y0, TZ + 0.0028)) @ Mx.Rotation(math.atan2(0.0105, 0.04), 4, 'Z') @ Mx.Rotation(math.radians(-90), 4, 'X')
    for o in KP._bone_objs('ruler_bone', 0.04, bm_, c, thick=1.5): o.parent = piv; RULER.append(o)
    o = Lb.text3d('cm_unit', 'cm', 0.0048, ink, c, extrude=0.02); o.rotation_euler = (0, 0, 0); o.location = (x0 + 0.0195, y0 + 0.005, TZ + 0.0017); RULER.append(o)
    for o in RULER: o.hide_render = True
def build(rt):
    import bpy, kwanat
    ra = rt.actors[ben]; p = ra.p
    rt.reset(p); rt.rig_at(p, (0, 0, 0), 0); bpy.context.view_layer.update()
    ANAT['a'] = kwanat.Anat(rt, ra); rt.reset(p); bpy.context.view_layer.update()
    _ruler()
ep.build_hook = build
def frame_hook(rt, t):
    import bpy
    sh = ep.shot_at(t); A = ANAT['a']; on = sh.set == 'xray'
    if on:
        c_ = bpy.data.collections.get('kw_xray_Ben')
        if c_ is not None:
            for o in c_.all_objects:
                if not o.hide_render: o.hide_render = True
    A.show(on)
    _cloth_glass(rt, on, ben in sh.cast)
    st_ = _state(sh.name, t - sh.t, sh.length) if on else None
    A.set(hide=AHIDE.get(sh.name, ()), **(st_ or {'bone': 0.0}))
    rt.CAM.data.dof.use_dof = not on          # x-ray scans read flat: no blur on the near labels
    if os.environ.get('KW_RPROBE') and sh.name == 'bone_pen':
        for o in bpy.data.objects:
            if o.name.startswith('kwp_fb_shaft') and not o.hide_render:
                M = o.matrix_world; print('PROBE bone', o.name, tuple(round(x, 4) for x in M @ V3((0, 0, 0))), tuple(round(x, 4) for x in M @ V3((0.0105, 0, 0.04))))
    for o in RULER: o.hide_render = sh.name != 'bone_pen'
ep.frame_hook = frame_hook
CLOTH = {}
def _cloth_glass(rt, on, incast=True):
    """HG stills 14 Dec: the HG cast body has no torso / hips under the tee and trousers (faces removed in the cast file),
    so in his x-ray the tee and trousers become the glass shell (same scan material as his skin)."""
    import bpy
    ra = rt.actors[ben]; p = ra.p
    if getattr(p, 'hg', None) is None: return
    bd = rt.FX.bodies.get(ben)
    if bd is None: return
    if 'objs' not in CLOTH:
        skip = ('HG_Body', 'HG_Eye', 'HG_Teeth', 'HG_Tongue')
        CLOTH['objs'] = [o for o in p.hg.meshes if not o.name.startswith(skip) and not any(k in o.name.lower() for k in ('hair', 'brow', 'lash', 'shoe', 'sock', 'beard'))]
        CLOTH['mats'] = {o: [sl.material for sl in o.material_slots] for o in CLOTH['objs']}
        print('CLOTH glass', [o.name for o in CLOTH['objs']])
    for o in CLOTH['objs']:
        for i, sl in enumerate(o.material_slots):
            m = bd.xmat if on else CLOTH['mats'][o][i]
            if sl.material is not m: sl.material = m
        if on and o.hide_render: o.hide_render = False; CLOTH.setdefault('forced', set()).add(o)
        elif not on and o in CLOTH.get('forced', ()):
            if o.hide_render != (not incast): o.hide_render = not incast
def cam_fn(rt, t):
    sh = ep.shot_at(t); cf = ACAM.get(sh.name)
    if cf is None:
        ep.cam_fn = None
        try: return rt.cam_eval(sh, t - sh.t)
        finally: ep.cam_fn = cam_fn
    import bpy; bpy.context.view_layer.update()
    A = ANAT['a']; x = _ease((t - sh.t) / sh.length) * 0.4 + 0.6 * (t - sh.t) / sh.length
    tg = _tp(cf[0]).lerp(_tp(cf[2]), x); of = V3(cf[1]).lerp(V3(cf[3]), x)
    F = A.frame(); pos = F @ (tg + of); tw = F @ tg
    return pos, tw, V3((0, 0, 1)), float(cf[4]), 64.0, tw
ep.cam_fn = cam_fn
def xs(name, fx, face='neutral', cam=None):
    ep.shot(T[name], name, set='xray', xray=ben, organs=['fishbone'], cast={ben: st(face)}, fx=list(fx),
            cam=cam or KW.cam.xray(ben, 'intestines', view='front', dist=0.6))
# ---- shot starts from the vo.json word times -----------------------------------------------------------------------------
T = dict(pierce_hook=0.0, xray_hook=1.0, model_hook=1.9,
         hotpot=L(1) - 0.1, chew_fast=W(1, 'where') - 0.1, bone_pen=W(1, 'swallowed') - 0.1,
         xr_throat=L(2) - 0.15, model_eso=W(2, 'sliding') - 0.1, model_sto=W(2, 'through') - 0.1, model_int=W(2, 'along') - 0.1,
         model_last=L(3) - 0.1, model_pierce=W(3, 'pierced') - 0.15,
         bed_sit=L(4) - 0.1, face_piles=W(4, 'sleep,') + 0.2,
         hos_abscess=L(5) - 0.1, model_pus=W(5, 'pocket') - 0.15, dish_found=W(5, 'deep') - 0.1,
         hotpot_cb=L(6) - 0.1, loop_xray=W(6, 'sometimes') - 0.1)
def nx(name):
    ks = list(T); i = ks.index(name); return T[ks[i + 1]] if i + 1 < len(ks) else ep.duration
def dd(name): return nx(name) - T[name]
def rel(i, w, name): return W(i, w) - T[name]
# ---- 1 HOOK: x-ray, the bone lights up at the bottom of his gut 0 -> 4 CM -> his face -> it races down the whole gut ------
PIERCED = {'bone': 4.0, 'pierce': 1.0, 'red': 1.0, 'trail': 0.0}
# 14 Dec fix round: frame 0 = the 4 cm bone through the wall of HIS rectum (real BodyParts3D gut inside Ben)
xs('pierce_hook', [KW.fx.counter(0, 4, ' CM', at=0.0, dur=0.7, pos=(0.5, 0.80), size=1.5, color='yellow')])
xs('xray_hook', [], face='worry')
xs('model_hook', [lab('ENTIRE GUT', 0.05, dd('model_hook') - 0.15)])
# ---- 2: a fish hotpot in China; he ate too fast and swallowed an almost 4 cm bone --------------------------------------------
t = T['hotpot']; d = dd('hotpot'); tc = rel(1, 'china,', 'hotpot')
sshot(t, 'hotpot', [lab('FISH HOTPOT', 0.05, tc - 0.1), lab('CHINA', tc, d - tc - 0.1)], K0, K1, dur=d)
t = T['chew_fast']; ep.shot(t, 'chew_fast', set='room', cast={ben: desk('neutral', act=KW.act.chew(at=0.0, until=dd('chew_fast') - 0.1, rate=2.6))},
        fx=[lab('TOO FAST', 0.1, dd('chew_fast') - 0.2, y=0.90)], cam=KW.cam.medium(ben, side=18, push=0.08, dist=0.78, aim=(0, 0, 0.14)))
t = T['bone_pen']; d = dd('bone_pen')
sshot(t, 'bone_pen', [ KW.fx.counter(0, 4, ' CM', at=max(0.05, rel(1, 'almost', 'bone_pen')), dur=0.7, pos=(0.5, 0.80), size=1.4)], P0, P1, dur=d)
# ---- 3: "You see," it never got stuck: food pipe, stomach, intestines -------------------------------------------------------
xs('xr_throat', [lab('NOT STUCK', rel(2, 'never', 'xr_throat'), dd('xr_throat') - rel(2, 'never', 'xr_throat') - 0.1)])
xs('model_eso', [lab('FOOD PIPE', 0.05, dd('model_eso') - 0.15)])
xs('model_sto', [lab('STOMACH', 0.05, dd('model_sto') - 0.15)])
xs('model_int', [lab('INTESTINES', 0.05, dd('model_int') - 0.15)])
# ---- 4: the last stop, it pierced his lower rectum ---------------------------------------------------------------------------
xs('model_last', [lab('LAST STOP', 0.05, dd('model_last') - 0.15)])
xs('model_pierce', [lab('PIERCED', 0.2, dd('model_pierce') - 0.3, color='red')], face='pain')
ep.sound(T['model_pierce'] + 0.25, 'tick', 1.0)
# ---- 5: almost a week, couldn't sit or sleep, thought it was piles --------------------------------------------------------------
t = T['bed_sit']; ep.shot(t, 'bed_sit', set='hospital', cast={ben: bed('pain', act=KW.act.wince(at=0.15))},
        fx=[_c7 := KW.fx.counter(1, 7, ' DAYS', at=0.05, dur=rel(4, 'sit', 'bed_sit') - 0.85, pos=(0.5, 0.90), size=1.6, color='red'),
            lab("CAN'T SIT", rel(4, 'sit', 'bed_sit') - 0.15, dd('bed_sit') - rel(4, 'sit', 'bed_sit') + 0.1, y=0.90, color='red')], cam=KW.cam.medium(ben, side=-18, push=0.08, dist=0.8, aim=(0, 0, 0.14)))
_c7.o['end'] = rel(4, 'sit', 'bed_sit') - 0.45      # 14 Dec label patch: 7 DAYS out 18.69-18.94 s, CAN'T SIT in at 18.99 s (the two once overlapped)
t = T['face_piles']; tp = rel(4, 'piles.', 'face_piles'); ep.shot(t, 'face_piles', set='room', cast={ben: desk('surprise')},
        fx=[lab('PILES?', max(0.05, tp - 0.25), dd('face_piles') - max(0.05, tp - 0.25) - 0.05, y=0.90)], cam=KW.cam.face(ben, side=-14, push=0.1, aim=(0, 0, 0.065)))
# ---- 6: surgeons found a pocket of pus, and deep inside, the bone -----------------------------------------------------------------
t = T['hos_abscess']; ep.shot(t, 'hos_abscess', set='hospital', cast={ben: bed('worry', look=doc), doc: DOC()},
        fx=[lab('SURGERY', 0.05, dd('hos_abscess') - 0.1)], cam=KW.cam.two_shot(ben, doc, side=-12, push=0.06))
xs('model_pus', [lab('PUS', 0.1, dd('model_pus') - 0.2)])
t = T['dish_found']; d = dd('dish_found')
ep.shot(t, 'dish_found', set='studio', fx=[bench(), pot(), dish(), DISH_BONE, lab('FOUND IT', 0.1, d - 0.2, color='green')],
        cam=KW.cam.path([(0.0, *D0), (d, *D1)], fstop=16.0))
# ---- 7: callback to the hotpot (the bone in the slice glows): eat fish slowly, because sometimes... -> loop ----------------------
t = T['hotpot_cb']; d = dd('hotpot_cb')
ep.shot(t, 'hotpot_cb', set='studio', fx=[bench(), dish(), I('hotpot', (PX, 0.0, TZ), keys=[(0.0, {'glow': 0.0, 'bone': 1.0}), (0.4, {'glow': 1.0})]),
                                          lab('EAT SLOWLY', 0.05, d - 0.1, color='green')], cam=KW.cam.path([(0.0, *KB0), (d, *KB1)], fstop=16.0))
t = T['loop_xray']; D_lp = ep.duration - t     # loop: lands back on the frame-0 picture
xs('loop_xray', [], cam=KW.cam.loop())
ep.cap_loop = 0.25
def _fd(c):
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # every label just in front of the focus plane; x-ray labels in front of the glass body
    import bpy; c = bpy.context.scene.camera
    if c is None: return None
    for o in bpy.data.objects:
        q = o
        while q is not None and not q.name.startswith('KW Label'): q = q.parent
        if q is not None and o.visible_shadow: o.visible_shadow = False
    sh_ = ep.shot_at(f / 24.0); xr_ = sh_.set == 'xray'
    for m_ in bpy.data.materials:      # 14 Dec: the lit lacquer read olive in the dark x-ray scan; self-lit there only
        if m_.name.startswith('KW label | candy lacquer') and m_.node_tree:
            for n_ in m_.node_tree.nodes:
                if n_.type == 'BSDF_PRINCIPLED':
                    n_.inputs['Emission Color'].default_value = n_.inputs['Base Color'].default_value
                    n_.inputs['Emission Strength'].default_value = 0.8 if xr_ else 0.055      # 0.055 = gfx_kw label default
    if xr_: return 0.075      # fix round: x-ray DOF is off, so the labels sit 7.5 cm from the lens, in front of all glass     # 14 Dec: in front of the glass body but near the focus (0.06-0.12 m read blurred in NEW9)
    d = _fd(c); return d - min(0.05, 0.1 * d)      # 14 Dec stills: HG hair reaches far forward, so person shots frame the head low (aim) and the labels sit above it      # 14 Dec stills: 3 cm lead let his fringe/face cover FISH BONE and 5 DAYS
ep.label_dk = _ldk
ep.label_outline = True; ep.label_maxw = 860
ep.counter_dk = True
ep.waive = {"HOOK frame-0 shot shows a person": "frame 0 = his x-ray lower torso: the glowing 4 cm bone through the wall of his rectum (the person is a see-through scan, no face)"}
ep.run()
