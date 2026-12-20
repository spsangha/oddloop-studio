"""Drink test (20 Dec 2026, owner: prove the bottle grip + wrist fixes on every character).
One 3 s seated shot at the desk: the character drinks from the clear sports bottle of ep_water (named motion drink_bottle),
free hand in the lap (HG sitting idle).  KW_DT_WHO=<Ben|Howard|Maya|Remy|Ruth|Sam>, KW_DT_SIDE = extra camera angle (deg).
    blender -b -P loop/kw/ep_drinktest.py -- frames 0 1     (KW_HG_MOTION=1, KW_HEADS=humgen)
"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('KW_HG_DESK', 'lap')
os.environ.setdefault('KW_HG_DRINK', 'drink_bottle')
import kwkit as KW
ROSTER = dict(
    Ben=dict(role='civilian', look='eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal'),
    Howard=dict(role='scientist', look='eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True),
    Maya=dict(role='civilian', look='cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red'),
    Ruth=dict(role='civilian', look='cast-ruth', gender='f', age='old', race='caucasian', hair='short02', tee='skyblue'),
    Sam=dict(role='civilian', look='new8-sam', gender='m', age='old', race='southasian', hair='short02', tee='skyblue'),
    Remy=dict(role='civilian', look='cast-remy', gender='m', age='young', race='black', hair='short02', tee='skyblue'))
WHO = os.environ.get('KW_DT_WHO', 'Sam'); SIDE = float(os.environ.get('KW_DT_SIDE', '0'))
ep = KW.Episode('ep_drinktest', voice_lines=['Drink test.'], duration=3.0); ep.dev = True
r = dict(ROSTER[WHO]); r.pop('clipboard', None)
p = ep.person(WHO, r.pop('role'), r.pop('look'), **r)
pose = KW.pose('sit', at='desk', face='focus', right=KW.hand.hold('can', where='mouth'), act=KW.act.drink(at=0.0, dur=3.0))
ep.shot(0.0, 'drink', set='room', cast={p: pose}, cam=KW.cam.medium(p, side=-50 + SIDE, push=0.04, dist=0.95, aim=(0, 0, 0.0)))
R = {}


def build(rt):
    import kwlib as Lb, kwwater as KWW
    cbt = Lb.coll('kw_bottles'); R['cbt'] = cbt; R['hb'] = _hand_bottle(cbt)
ep.build_hook = build


def _hand_bottle(c):
    """the ep_water sports bottle (kit can size, r 33 mm)"""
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
    ring = lathe('kww_sb_ring', [(0.0285, 0.055), (0.0305, 0.056), (0.0305, 0.062), (0.0285, 0.063)], Lb.mat('kww_sb_ring', (0.92, 0.94, 0.95), 0.3)); ring.parent = root
    band = lathe('kww_sb_band', [(r * 1.003, -0.06), (r * 1.003, -0.02)], Lb.mat('kww_sb_band', (0.05, 0.35, 0.85), 0.35, coat=0.3)); band.parent = root
    wm = Lb.mat('kww_sb_water', (0.6, 0.85, 1.0), 0.0, trans=1.0, emit=(0.25, 0.55, 0.9), es=0.25); Lb.bsdf(wm).inputs['IOR'].default_value = 1.33
    w = lathe('kww_sb_w', [(0.0, -0.122), (r * 0.94, -0.12), (r * 0.94, 0.03), (0.0, 0.03)], wm); w.parent = root
    return root


def frame_hook(rt, t):
    can = rt.FX.props.get('can') if hasattr(rt, 'FX') else None
    hold = can is not None
    if hold: R['hb'].matrix_world = can.matrix_world.normalized(); can.hide_render = True
    for ch in R['hb'].children:
        if ch.hide_render == hold: ch.hide_render = not hold
ep.frame_hook = frame_hook
ep.run()
