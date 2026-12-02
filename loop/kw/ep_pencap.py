"""Kinda Wild Films - 'Why Pen Caps Have A Hole'  [HOW IT WORKS, everyday object, non-body, NO PEOPLE].  Written only with kwkit.
The hole through the top of a BIC-style cap keeps a cap that is breathed into the windpipe from sealing it: ISO 11540 asks
for a minimum air flow of 8 l/min through a lodged cap (caps on pens likely used by children up to 14).
BIC FAQ via IFLScience https://www.iflscience.com/theres-a-surprising-reason-why-pen-caps-have-holes-in-them-47723
Snopes (BIC spokeswoman, ISO 11540 1993/2014/2021) https://www.snopes.com/fact-check/holes-pen-caps-prevent-choking/
Mental Floss (8 l/min minimum flow) https://www.mentalfloss.com/science/health/surprising-reason-why-pen-caps-have-tiny-holes-top
Pen, cap and the cut-away windpipe model are ours (kwprops.pen / kwprops.airway). No person on screen.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_pencap', injury="pen cap",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_pencap.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.45)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')  # sets need a person (never on screen)
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!'").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=at, pos=(0.5, y), dur=dur, **(k or YL))
I = KW.fx.item
TZ = 0.9; PX = 62.90; R = 0.0043
HX = PX + 0.146                                  # cap top (hole) x, cap on
AX, AZ = 63.22, TZ                               # windpipe model (open side faces +X)
S_ = 2.5; CAPZ = AZ + 0.0435 * S_                     # lodged cap bottom (2.5x model)
def bench(): return I('bench', (63.0, 0.0, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def pen(keys=(), **k0): return I('pen', (PX, 0.0, TZ), keys=[(0.0, {'cap': 0.0, 'solid': 0.0, 'glow': 0.0, **k0})] + list(keys))
def aw(keys=(), **k0): return I('airway', (AX, 0.0, AZ), keys=[(0.0, {'drop': 1.0, 'solid': 0.0, 'air': 1.0, 'flow': 0.0, 'block': 0.0, **k0})] + list(keys))
def flow(t0, t1, v0=0.0, rate=0.55): return [(t0, {'flow': v0}), (t1, {'flow': v0 + rate * (t1 - t0)})]
def C(pos, look, lens): return (tuple(pos), tuple(look), float(lens))
HOLE0 = C((HX + 0.045, -0.022, TZ + R + 0.028), (HX, 0, TZ + R), 85); HOLE1 = C((HX + 0.036, -0.016, TZ + R + 0.022), (HX, 0, TZ + R), 85)
PENW0 = C((PX + 0.09, -0.24, TZ + 0.12), (PX + 0.08, 0, TZ), 45); PENW1 = C((PX + 0.10, -0.21, TZ + 0.10), (PX + 0.09, 0, TZ), 45)
TIP0 = C((PX + 0.16, -0.07, TZ + 0.04), (PX + 0.15, 0, TZ + R), 70); TIP1 = C((PX + 0.17, -0.06, TZ + 0.035), (PX + 0.16, 0, TZ + R), 70)
AWW0 = C((AX + 0.55, -0.10, AZ + 0.22), (AX, 0, AZ + 0.15), 45); AWW1 = C((AX + 0.48, -0.08, AZ + 0.20), (AX, 0, AZ + 0.15), 45)
AWC0 = C((AX + 0.30, -0.05, CAPZ + 0.10), (AX, 0, CAPZ + 0.065), 50); AWC1 = C((AX + 0.26, -0.04, CAPZ + 0.095), (AX, 0, CAPZ + 0.065), 50)
AWT0 = C((AX + 0.20, -0.03, CAPZ + 0.22), (AX, 0, CAPZ + 0.14), 50); AWT1 = C((AX + 0.18, -0.025, CAPZ + 0.20), (AX, 0, CAPZ + 0.14), 50)
AWB0 = C((AX + 0.24, -0.04, CAPZ + 0.02), (AX, 0, CAPZ - 0.005), 50); AWB1 = C((AX + 0.21, -0.035, CAPZ + 0.015), (AX, 0, CAPZ - 0.005), 50)
def shot(t, name, fx, *cam, fs=16.0): ep.shot(t, name, set='studio', fx=[bench()] + fx, cam=KW.cam.path([(0.0, *cam[0]), (2.2, *cam[-1])], fstop=fs))
ep.sound(0.0, 'pinch', 0.9); ep.sound(0.05, 'tick', 1.0)
# ---- HOOK 0-3 s: the glowing hole (macro) -> the whole pen -> the hole again, closer ------------------------------------------
shot(0.0, 'hole_macro', [pen([(0.3, {'glow': 1.0})]), lab('THIS HOLE', 0.1, 0.9)], HOLE0, HOLE1, fs=22.0)
shot(0.9, 'pen_wide', [pen(glow=1.0), lab('SAVES LIVES', 0.05, 0.9)], PENW0, PENW1)
shot(1.9, 'hole_close', [pen(glow=1.0)], HOLE1, C((HX + 0.03, -0.012, TZ + R + 0.018), (HX, 0, TZ + R), 85), fs=22.0)
# ---- 2: not for the ink: the cap comes off, the tip ---------------------------------------------------------------------------
t_nk = W(1, 'not') - 0.1
shot(L(1) - 0.1, 'cap_off', [pen([(0.2, {'cap': 0.0}), (1.0, {'cap': 1.0})]), lab('INK?', 0.1, t_nk - L(1))], PENW1, TIP0)
shot(t_nk, 'tip_close', [pen(cap=1.0), lab('NOPE', 0.1, 1.0, color='red')], TIP0, TIP1, fs=20.0)
# ---- 3: kids chew caps; one drops into the windpipe -------------------------------------------------------------------------
t_wp = W(2, 'windpipe') - 0.5
t_cw = L(2) + 0.5 * (t_wp - L(2))
shot(L(2) - 0.1, 'chewed_cap', [pen(cap=1.0), lab('KIDS CHEW', 0.1, t_wp - L(2) - 0.1)], TIP1, C((PX + 0.24, -0.08, TZ + 0.05), (PX + 0.21, 0, TZ + R), 70), fs=20.0)
shot(t_cw, 'loose_cap', [pen(cap=1.0), lab('KIDS CHEW', -1, t_wp - t_cw)], C((PX + 0.26, -0.05, TZ + 0.03), (PX + 0.215, 0, TZ + R), 85), C((PX + 0.25, -0.04, TZ + 0.025), (PX + 0.215, 0, TZ + R), 85), fs=22.0)
shot(t_wp, 'cap_drop', [aw([(0.0, {'drop': 0.0, 'air': 0.0}), (0.7, {'drop': 1.0})], drop=0.0, air=0.0), lab('WINDPIPE', 0.1, 1.4)], AWW0, AWW1)
# ---- 4: a solid cap would seal it: dots stop and pile up red -------------------------------------------------------------------
t_ps = W(3, 'past') - 0.3
t_sc = L(3) + 0.5 * (t_ps - L(3))
shot(L(3) - 0.1, 'solid_cap', [aw(flow(0.0, 4.0), solid=1.0), lab('SOLID CAP', 0.1, t_ps - L(3) - 0.1, color='red')], AWC0, AWC1, fs=18.0)
shot(t_sc, 'solid_wide', [aw(flow(0.0, 3.0, 0.5), solid=1.0), lab('SOLID CAP', -1, t_ps - t_sc, color='red')], AWW1, AWW0)
shot(t_ps, 'blocked', [aw(flow(0.0, 2.5, 0.4) + [(0.0, {'block': 0.0}), (0.25, {'block': 1.0})], solid=1.0), lab('NO AIR', 0.05, 1.3, color='red')], AWB0, AWB1, fs=18.0)
# ---- 5 (~55 %): the hole keeps air moving, 8 l/min --------------------------------------------------------------------------------
t_8 = W(4, 'eight') - 0.3
shot(L(4) - 0.1, 'hole_cap', [aw(flow(0.0, 4.0, 0.1, 0.8)), lab('WITH THE HOLE', 0.1, t_8 - L(4) - 0.1)], AWC1, AWC0, fs=18.0)
shot(t_8, 'flow_top', [aw(flow(0.0, 3.0, 0.3, 0.8)), KW.fx.counter(0, 8, ' L/MIN', at=0.05, dur=0.9, pos=(0.5, 0.80))], AWT1, AWT0, fs=18.0)
# ---- 6: enough to keep breathing until it's taken out -------------------------------------------------------------------------
t_dr = W(5, 'doctors') - 0.2
shot(L(5) - 0.1, 'breathing', [aw(flow(0.0, 3.5, 0.5, 0.8)), lab('STILL BREATHING', 0.1, t_dr - L(5) - 0.1, color='white')], AWW1, AWW0)
shot(t_dr, 'cap_out', [aw(flow(0.0, 2.5, 0.7, 0.8) + [(0.3, {'drop': 1.0}), (1.3, {'drop': 0.0})]), lab('OUT', 0.4, 1.0)], AWW0, AWW1)
# ---- 7: payoff - one safety rule, back to the hole; loop ---------------------------------------------------------------------
t_it = W(6, 'hole') - 0.3
t_rl = L(6) + 0.5 * (t_it - L(6))
shot(L(6) - 0.1, 'rule_pen', [pen(glow=0.0), lab('ISO 11540', 0.1, t_it - L(6) - 0.15, color='white')], PENW0, PENW1)
shot(t_rl, 'rule_cap', [pen(glow=0.0), lab('ISO 11540', -1, t_it - t_rl, color='white')], C((HX + 0.08, -0.06, TZ + 0.05), (HX - 0.01, 0, TZ + R), 70), C((HX + 0.065, -0.045, TZ + 0.04), (HX, 0, TZ + R), 70))
D_it = ep.duration - t_it                         # loop: glow + label clear before the last frame so it matches frame 0
ep.shot(t_it, 'loop_hole', set='studio', fx=[bench(), pen([(0.08, {'glow': 1.0}), (max(0.25, D_it - 0.45), {'glow': 1.0}), (max(0.4, D_it - 0.12), {'glow': 0.0})]),
                                              lab('THIS HOLE', 0.0, max(0.3, D_it - 0.5))], cam=KW.cam.loop())
ep.waive = {"HOOK inside the body": "lead 30 Nov ALL TYPES rule: non-body HOW Short, macro of the hole stands in",
            "HOOK frame-0 shot shows a person": "no person on screen (NO-PEOPLE Short)"}
ep.run()
