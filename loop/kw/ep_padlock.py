"""Kinda Wild Films - 'Why Padlocks Have A Tiny Hole Underneath'  [HOW IT WORKS, everyday object, NO PEOPLE].  Written only with kwkit.
The small hole in the bottom of many padlocks is a drain: rain that gets in runs out instead of pooling, so the pins and springs
do not rust and trapped water cannot freeze and jam or damage the mechanism; it is also where lock oil goes in.
Twenty First Security https://twentyfirstsecurity.com.au/blog/why-padlocks-have-a-tiny-hole-at-the-bottom/
Family Handyman https://www.familyhandyman.com/article/pin-hole-in-padlock/
Monroe Engineering https://monroeengineering.com/blog/why-padlocks-have-a-small-hole-on-the-bottom/
Padlock, stand and cut-away are ours (kwprops.padlock). No person on screen, no hands.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_padlock', injury="padlock",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_padlock.txt')) if l.strip()],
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
TZ = 0.9; PX = 62.90
HX, HZ = PX + 0.012, TZ + 0.050                  # drain hole (bottom face)
BZ = TZ + 0.070                                  # body centre
def bench(): return I('bench', (63.0, 0.0, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
BASE = {'cut': 0.0, 'water': 0.0, 'freeze': 0.0, 'drain': 0.0, 'drip': 0.0, 'drips': 0.0, 'rain': 0.0, 'wet': 0.0, 'rust': 0.0, 'oil': 0.0, 'open': 0.0, 'glow': 0.0, 'sealed': 0.0}
def lock(keys=(), **k0): return I('padlock', (PX, 0.0, TZ), keys=[(0.0, {**BASE, **k0})] + list(keys))
def ph(name, t0, t1, v0=0.0, rate=0.6): return [(t0, {name: v0}), (t1, {name: v0 + rate * (t1 - t0)})]
def C(pos, look, lens): return (tuple(pos), tuple(look), float(lens))
HOLE0 = C((HX + 0.016, -0.032, TZ + 0.024), (HX, 0, HZ), 70); HOLE1 = C((HX + 0.013, -0.026, TZ + 0.027), (HX, 0, HZ), 70)
WIDE0 = C((PX + 0.06, -0.30, TZ + 0.11), (PX, 0, TZ + 0.075), 45); WIDE1 = C((PX + 0.05, -0.27, TZ + 0.10), (PX, 0, TZ + 0.075), 45)
KEY0 = C((PX + 0.03, -0.15, TZ + 0.075), (PX, -0.011, TZ + 0.066), 70); KEY1 = C((PX + 0.025, -0.13, TZ + 0.072), (PX, -0.011, TZ + 0.066), 70)
OIL0 = C((PX + 0.035, -0.12, TZ + 0.03), (HX - 0.004, 0, TZ + 0.036), 60); OIL1 = C((PX + 0.03, -0.105, TZ + 0.032), (HX - 0.004, 0, TZ + 0.036), 60)
CUTW0 = C((PX + 0.035, -0.24, BZ + 0.01), (PX, 0, BZ), 50); CUTW1 = C((PX + 0.028, -0.21, BZ + 0.008), (PX, 0, BZ), 50)
PINS0 = C((PX + 0.012, -0.10, BZ + 0.006), (PX, 0, BZ + 0.004), 60); PINS1 = C((PX + 0.008, -0.088, BZ + 0.005), (PX, 0, BZ + 0.004), 60)
LOW0 = C((PX + 0.025, -0.11, TZ + 0.062), (PX + 0.004, 0, TZ + 0.06), 60); LOW1 = C((PX + 0.02, -0.095, TZ + 0.06), (PX + 0.004, 0, TZ + 0.06), 60)
def shot(t, name, fx, *cam, fs=16.0): ep.shot(t, name, set='studio', fx=[bench()] + fx, cam=KW.cam.path([(0.0, *cam[0]), (2.2, *cam[-1])], fstop=fs))
ep.sound(0.0, 'pinch', 0.9); ep.sound(0.05, 'tick', 1.0)
# ---- HOOK 0-3 s: the glowing hole from below -> the lock on its rod -> the keyhole (not this one) -----------------------------
t_nk = W(0, 'second') - 0.15
shot(0.0, 'hole_macro', [lock([(0.3, {'glow': 1.0})]), lab('THIS HOLE', 0.1, 0.9)], HOLE0, HOLE1, fs=22.0)
shot(0.9, 'lock_wide', [lock(glow=1.0), lab('NOT A KEYHOLE', 0.05, t_nk - 0.95, color='white')], WIDE0, WIDE1)
shot(t_nk, 'keyhole', [lock(), lab('THIS IS', 0.05, 0.9, color='white')], KEY0, KEY1, fs=20.0)
# ---- 2: rain gets in through the keyhole and round the shackle ------------------------------------------------------------
t_sh = W(1, 'shackle') - 0.5
shot(L(1) - 0.1, 'rain_wide', [lock(ph('rain', 0.0, 3.0, 0.0, 0.9), wet=1.0), lab('RAIN', 0.1, t_sh - L(1))], WIDE1, WIDE0)
shot(t_sh, 'rain_inside', [lock(ph('rain', 0.0, 3.0, 0.3, 0.9) + [(0.0, {'water': 0.0}), (2.5, {'water': 0.35})], wet=1.0, cut=1.0, sealed=1.0), lab('GETS INSIDE', 0.05, 1.3)], CUTW0, CUTW1)
# ---- 3: with no way out it sits (the 'what if': no hole) -------------------------------------------------------------------
t_st = W(2, 'sits') - 0.2
shot(L(2) - 0.1, 'pool', [lock(ph('rain', 0.0, 3.0, 0.6, 0.9) + [(0.0, {'water': 0.35}), (2.0, {'water': 0.85})], wet=1.0, cut=1.0, sealed=1.0), lab('NO WAY OUT', 0.1, t_st - L(2), color='red')], LOW0, LOW1, fs=18.0)
shot(t_st, 'pool_wide', [lock(water=0.85, cut=1.0, sealed=1.0), lab('STUCK INSIDE', 0.05, 1.2, color='red')], CUTW1, CUTW0)
# ---- 4: the pins and springs rust, it jams ----------------------------------------------------------------------------------
t_jm = W(3, 'jams') - 0.35
shot(L(3) - 0.1, 'rust', [lock([(0.0, {'rust': 0.0}), (2.2, {'rust': 1.0})], water=0.85, cut=1.0, sealed=1.0), lab('RUST', 0.1, t_jm - L(3), color='red')], PINS0, PINS1, fs=18.0)
shot(t_jm, 'jammed', [lock([(0.1, {'open': 0.12}), (0.25, {'open': 0.0}), (0.45, {'open': 0.12}), (0.6, {'open': 0.0})], rust=1.0, water=0.85, sealed=1.0), lab('JAMMED', 0.05, 1.1, color='red')], WIDE0, WIDE1)
# ---- 5 (~55 %): winter: the water freezes and expands ------------------------------------------------------------------------
t_ex = W(4, 'expands') - 0.3
t_wi = L(4) + 0.45 * (t_ex - L(4))
shot(L(4) - 0.1, 'winter', [lock(water=0.85, sealed=1.0, rust=0.6), lab('WINTER', 0.1, t_wi - L(4), color='white')], KEY1, KEY0, fs=20.0)
shot(t_wi, 'freeze', [lock([(0.1, {'freeze': 0.0}), (1.0, {'freeze': 0.7})], water=0.85, cut=1.0, sealed=1.0, rust=0.6), lab('FREEZES', 0.05, t_ex - t_wi, color='white')], CUTW0, CUTW1)
shot(t_ex, 'ice_crack', [lock([(0.0, {'freeze': 0.7}), (0.5, {'freeze': 1.0})], water=0.85, cut=1.0, sealed=1.0, rust=0.6), lab('+9% ICE', 0.05, 1.2, color='white')], LOW0, LOW1, fs=18.0)
# ---- 6: the hole drains it, and oil goes in there ---------------------------------------------------------------------------
t_oi = W(5, 'oil') - 0.4
t_dw = L(5) + 0.45 * (t_oi - L(5))
shot(L(5) - 0.1, 'drain_cut', [lock(ph('drip', 0.0, 3.0, 0.0, 1.6) + [(0.0, {'drain': 0.0}), (1.8, {'drain': 1.0})], water=0.85, cut=1.0, glow=1.0), lab('DRAINS OUT', 0.1, t_oi - L(5) - 0.1)], CUTW1, CUTW0)
shot(t_dw, 'drip_macro', [lock(ph('drip', 0.0, 3.0, 0.4, 1.6), drips=1.0, glow=1.0), lab('DRAINS OUT', -1, t_oi - t_dw)], HOLE1, HOLE0, fs=22.0)
shot(t_oi, 'oil_in', [lock(ph('drip', 0.0, 3.0, 0.0, 1.2) + [(0.0, {'oil': 0.0}), (0.8, {'oil': 1.0})], cut=1.0, rust=0.5), lab('OIL HERE', 0.05, 1.4)], OIL0, OIL1, fs=18.0)
# ---- 7: payoff - where the fix goes in; the lock opens; loop to the hole -----------------------------------------------------
t_ho = W(6, 'hole') - 0.3
shot(L(6) - 0.1, 'unstuck', [lock([(0.5, {'open': 0.0}), (0.8, {'open': 1.0})], oil=1.0), lab('UNSTUCK', 0.55, t_ho - L(6) - 0.6)], WIDE1, WIDE0)
D_ho = ep.duration - t_ho                         # loop: glow + label clear before the last frame so it matches frame 0
ep.shot(t_ho, 'loop_hole', set='studio', fx=[bench(), lock([(0.08, {'glow': 1.0}), (max(0.25, D_ho - 0.45), {'glow': 1.0}), (max(0.4, D_ho - 0.12), {'glow': 0.0})]),
                                              lab('THIS HOLE', 0.0, max(0.3, D_ho - 0.5))], cam=KW.cam.loop())
ep.waive = {"HOOK inside the body": "lead 30 Nov ALL TYPES rule: non-body HOW Short, macro of the hole stands in",
            "HOOK frame-0 shot shows a person": "no person on screen (NO-PEOPLE Short)"}
ep.run()
