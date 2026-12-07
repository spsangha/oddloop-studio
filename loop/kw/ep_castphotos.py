"""Kinda Wild Films WI1 - 'What If Money Was Never Invented?'  [WHAT IF imagination Short: pure imagination, not a true story].
Owner 7 Dec: what-if Shorts need no research.  Cast: Ben, Howard (cashier, job chef), Maya.  Props: kwwhatif (cards, wallet) +
kwprops (burger, sweet_potato, sprout) + Poly Haven CC0 (wooden_crate_01).  Sounds: real CC0 (assets/sfx/real/SOURCE.md).
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_nomoney', injury="money", voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_nomoney.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.4)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
cook = ep.person('Howard', 'chef', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02')
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=999.0, pos=(0.5, y), dur=0.1, **(k or YL))  # cast photos: no captions
I = KW.fx.item
st = lambda spot, face='neutral', **k: KW.pose('stand', at=spot, face=face, **k)
# ---- the street stall (reusable layout: counter in front of the cook at stand_r, crates behind) ------------------------------------
CTR = (-0.75, -0.55); CZ = 0.9
def stall(bowl=True, shoes=True):
    f = [I('bench', (CTR[0], CTR[1], 0.0), style='table', top=(1.1, 0.5), h=CZ, soft=True, wood=(0.36, 0.22, 0.11)),
         I('crate', (-1.45, 0.55, 0.0), rz=8, w=0.5), I('crate', (-1.45, 0.55, 0.36), rz=-4, w=0.46)]
    if bowl: f.append(I('noodle_bowl', (CTR[0] - 0.12, CTR[1] + 0.02, CZ), w=0.17))
    if shoes: f.append(I('boots', (CTR[0] + 0.42, CTR[1] + 0.14, CZ), rz=-20, w=0.24))
    return f
HEAD = {ben: (0.7, 0.05, 1.76), cook: (-0.7, 0.05, 1.59), maya: (0.0, 0.0, 1.48)}     # head centres from the cast statures (188 / 170 / 159 cm)
def bubble(p, icon, at, side=1, w=0.26, dz=0.12):
    x, y, z = HEAD[p]
    return I('card', (x + side * 0.27, y - 0.06, z + dz), img='bubble_' + icon, w=w, anchor='center',
             keys=[(0.0, {'pop': 0.0})])  # cast photos: no bubbles
# ---- studio bench (table-top graphics) --------------------------------------------------------------------------------------------
TZ = 0.9; BX = 63.0
def bench(): return I('bench', (BX, 0.0, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def C(pos, look, lens): return (tuple(pos), tuple(look), float(lens))
def shot(t, name, fx, c0, c1, fs=16.0):
    import math as _m
    if _m.dist(c0[0], c0[1]) < 0.2: fs = 64.0
    ep.shot(t, name, set='studio', fx=[bench()] + fx, cam=KW.cam.path([(0.0, *c0), (2.2, *c1)], fstop=fs))
def wal(keys=(), **k0): return I('wallet', (BX, 0.0, TZ), keys=[(0.0, {'gone': 0.0, **k0})] + list(keys))
WM0 = C((BX + 0.02, -0.33, TZ + 0.32), (BX, 0, TZ + 0.01), 50); WM1 = C((BX + 0.015, -0.30, TZ + 0.29), (BX, 0, TZ + 0.01), 50)
WW0 = C((BX - 0.06, -0.47, TZ + 0.42), (BX, 0, TZ), 40); WW1 = C((BX - 0.05, -0.43, TZ + 0.39), (BX, 0, TZ), 40)
ep.sound(0.0, 'thud', 0.7); ep.sound(0.02, 'tick', 0.8); ep.sound(0.18, 'rec_coins', 0.9)
def two(i, a, b, frac=0.5): return L(i) - 0.1 + frac * (L(i + 1) - L(i)) if i + 1 < 8 else None
def ends(i): return (L(i + 1) - 0.1) if i + 1 < 8 else ep.duration
# ---- HOOK: money vanishes -> empty wallet -> Ben puzzled ---------------------------------------------------------------------------
shot(0.0, 'money_gone', [wal([(0.18, {'gone': 0.0}), (0.85, {'gone': 1.0})]), lab('NO MONEY', 0.1, 0.85, color='red')], WM0, WM1)
shot(0.95, 'wallet_empty', [wal(gone=1.0), lab('NO MONEY', 0.02, 0.9, color='red')], WW0, WW1)
ep.shot(1.9, 'ben_puzzled', set='street', cast={ben: st('stand_l', 'worry', act=KW.act.look_around(at=0.1))}, fx=stall(shoes=False),
        cam=KW.cam.face(ben, side=-15, push=0.12, dist=0.62))
def stb(): return stall(bowl=False, shoes=False) + [I('burger', (CTR[0] + 0.1, CTR[1] + 0.05, CZ))]
# ---- 2 burger / live chicken --------------------------------------------------------------------------------------------------------
t_b = L(1) + 1.0; m = t_b + 0.45 * (ends(1) - t_b)
ep.shot(t_b, 'burger', set='street', cast={ben: st('stand_l', 'smile', look=cook), cook: st('stand_r', 'neutral', look=ben)},
        fx=stb() + [lab('BURGER?', 0.05, m - t_b - 0.1)], cam=KW.cam.two_shot(ben, cook, side=0, push=0.06))
ep.shot(m, 'cashier', set='street', cast={cook: st('stand_r', 'smile', look=ben, act=KW.act.nod(at=0.3, n=2))},
        fx=stb() + [bubble(cook, 'chicken', 0.1, side=1), lab('LIVE CHICKEN', 0.2, ends(1) - m - 0.3)], cam=KW.cam.medium(cook, side=15, push=0.06))
ep.sound(m + 0.2, 'rec_chicken', 0.7)
# ---- 3 rent ---------------------------------------------------------------------------------------------------------------------------
m = two(2, 0, 0, 0.4)
ep.shot(L(2) - 0.1, 'rent', set='room', cast={maya: KW.pose('sit', at='desk', face='worry')}, fx=[lab('RENT?', 0.1, m - L(2) - 0.1)], cam=KW.cam.face(maya, side=18, push=0.12))
ep.shot(m, 'goats', set='room', cast={maya: KW.pose('sit', at='desk', face='shock', act=KW.act.gasp(at=0.2))}, fx=[lab('GOATS + SOFA', 0.1, ends(2) - m - 0.3)],
        cam=KW.cam.medium(maya, side=-20, push=0.1))
# ---- 4 potatoes, sprouted --------------------------------------------------------------------------------------------------------------
m = two(3, 0, 0, 0.55); PT = (BX, 0.0, TZ)
PC0 = C((BX + 0.03, -0.30, TZ + 0.20), (BX, 0, TZ + 0.03), 45); PC1 = C((BX + 0.02, -0.26, TZ + 0.17), (BX, 0, TZ + 0.03), 45)
shot(L(3) - 0.1, 'potatoes', [I('sweet_potato', PT), I('sweet_potato', (BX - 0.09, 0.05, TZ), rz=40), lab('PAID IN POTATOES', 0.1, m - L(3) - 0.1)], PC0, PC1)
shot(m, 'sprouted', [I('sweet_potato', PT), I('sweet_potato', (BX - 0.09, 0.05, TZ), rz=40), I('sprout', (BX, 0.0, TZ + 0.035), scale=1.2), lab('SPROUTED', 0.1, ends(3) - m - 0.3, color='green')], PC1, PC0)
# ---- 5 banks are barns, robbers steal cows ---------------------------------------------------------------------------------------------
m = two(4, 0, 0)
ep.shot(L(4) - 0.1, 'bank_barn', set='street', cast={cook: st('stand_r', 'focus', look=maya), maya: st('stand', 'neutral', look=cook)},
        fx=stall(bowl=False, shoes=False) + [lab('BANK = BARN', 0.1, m - L(4) - 0.1)], cam=KW.cam.two_shot(maya, cook, side=0, push=0.06))
ep.shot(m, 'cow_robbers', set='street', cast={ben: st('stand_l', 'shock', act=KW.act.gasp(at=0.2))}, fx=stall(bowl=False, shoes=False) + [lab('COW ROBBERS', 0.1, ends(4) - m - 0.3, color='red')],
        cam=KW.cam.medium(ben, side=-15, push=0.1))
# ---- 6 rich people carry a farm ---------------------------------------------------------------------------------------------------------
m = two(5, 0, 0)
ep.shot(L(5) - 0.1, 'rich', set='street', cast={ben: st('stand_l', 'strain', act=KW.act.breathe_hard(at=0.1))}, fx=stall(bowl=False, shoes=False) + [lab('RICH?', 0.1, m - L(5) - 0.1, color='white')],
        cam=KW.cam.face(ben, side=15, push=0.12, dist=0.62))
ep.shot(m, 'farm_back', set='street', cast={ben: st('stand_l', 'strain', act=KW.act.breathe_hard(at=0.0))}, fx=stall(bowl=False, shoes=False) + [lab('A WHOLE FARM', 0.1, ends(5) - m - 0.3)],
        cam=KW.cam.wide(ben, push=0.05, height=0.1))
# ---- 7 piggy bank = a pig ---------------------------------------------------------------------------------------------------------------
m = two(6, 0, 0)
ep.shot(L(6) - 0.1, 'piggy', set='room', cast={maya: KW.pose('sit', at='desk', face='neutral')}, fx=[lab('PIGGY BANK?', 0.1, m - L(6) - 0.1)], cam=KW.cam.medium(maya, side=20, push=0.1))
ep.shot(m, 'actual_pig', set='room', cast={maya: KW.pose('sit', at='desk', face='surprise', act=KW.act.gasp(at=0.15))}, fx=[lab('AN ACTUAL PIG', 0.1, ends(6) - m - 0.3, color='red')],
        cam=KW.cam.face(maya, side=-18, push=0.12))
# ---- 8 would you survive? -> CTA -> loop to the wallet ----------------------------------------------------------------------------------
t_q = ep.duration - 1.5; t_lp = ep.duration - 0.6
def cta(t0, d): return [lab('WHAT WOULD YOU', t0, d, y=0.36, color='white'), lab('PAY WITH?', t0, d, y=0.30, color='white')]
ep.shot(L(7) - 0.1, 'survive', set='street', cast={ben: st('stand_l', 'worry', act=KW.act.look_around(at=0.2))}, fx=stall(bowl=False, shoes=False) + [lab('SURVIVE?', 0.1, t_lp - L(7))] + cta(t_q - L(7) + 0.1, t_lp - t_q - 0.1),
        cam=KW.cam.medium(ben, side=10, push=0.08))
D_q = ep.duration - t_lp
ep.shot(t_lp, 'loop_wallet', set='studio', fx=[bench(), wal([(0.0, {'gone': 1.0}), (0.3, {'gone': 0.0})])] + cta(0.0, D_q - 0.12), cam=KW.cam.loop())
def _fd(c):
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):
    import bpy; c = bpy.context.scene.camera
    if c is None: return None
    d = _fd(c); return d - min(0.003, 0.04 * d)
ep.label_dk = _ldk
ep.waive = {"script has 66 words": "owner 7 Dec 21:26 HKT: the new what-if script is fixed",
            "voice line 3 must be exactly one sentence": "owner 7 Dec 21:26 HKT script",
            "voice line 7 must be exactly one sentence": "owner 7 Dec 21:26 HKT script",
            "script has 8 sentences": "lead 7 Dec WI1 brief: the 8-line script is fixed",
            "voice line 2 must be exactly one sentence": "lead 7 Dec WI1 brief: line text fixed",
            "voice line 8 must be exactly one sentence": "lead 7 Dec WI1 brief: line text fixed",
            "HOOK inside the body": "WHAT IF Short (lead 7 Dec brief): the vanishing money stands in",
            "HOOK sentence 1 is 8-24 words": "lead 7 Dec WI1 brief: line 1 is exactly \"What if money was never invented?\"",
            "HOOK 8-11 words spoken in 0-3 s": "lead 7 Dec: line 1 is the literal 6-word what-if question",
            "HOOK frame-0 shot shows a person": "lead 7 Dec brief: hook opens on the money, Ben's face at 1.9 s"}
ep.run()
