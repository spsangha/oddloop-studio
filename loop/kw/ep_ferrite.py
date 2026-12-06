"""Kinda Wild Films - 'That Lump On Your Charger Cable'  [HOW IT WORKS, everyday object, non-body, NO PEOPLE].  Written only with kwkit.
The lump near the end of a charger cable is a ferrite bead: a ring of iron-oxide magnetic ceramic in a plastic shell.  Fast
switching puts high-frequency noise on the wire, the cable can radiate it like an antenna, and the ferrite turns that noise into heat
while the charging power passes.
Wikipedia Ferrite (magnet) https://en.wikipedia.org/wiki/Ferrite_(magnet)
Wikipedia Ferrite bead https://en.wikipedia.org/wiki/Ferrite_bead
TDK Snap-on Clamp Filters https://www.tdk.com/en/tech-mag/noise/09
Cable, bead, cut-away ring and gadget are ours (kwprops.ferrite).  No person on screen.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_ferrite', injury="lump",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_ferrite.txt')) if l.strip()],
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
TZ = 0.9; BX = 63.0; BZ = TZ + 0.0078            # bead centre (cable axis height = shell radius)
AX_ = BX - 0.09; CX = BX - 0.2                    # antenna point, charger-side cable
def bench(): return I('bench', (63.0, 0.0, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def fb(keys=(), **k0):
    k = dict(cut=0.0, glow=0.0, noise=0.0, flow=0.0, absorb=1.0, heat=0.0, power=0.0, antenna=0.0, static=0.0); k.update(k0)
    return I('ferrite', (BX, 0.0, TZ), keys=[(0.0, k)] + list(keys))
def fl(t1, v0=0.0, rate=0.6, t0=0.0): return [(t0, {'flow': v0}), (t1, {'flow': v0 + rate * (t1 - t0)})]
def C(pos, look, lens): return (tuple(pos), tuple(look), float(lens))
MAC0 = C((BX + 0.035, -0.05, BZ + 0.022), (BX, 0, BZ), 70); MAC1 = C((BX + 0.028, -0.04, BZ + 0.017), (BX, 0, BZ), 70)
WIDE0 = C((BX - 0.02, -0.40, TZ + 0.22), (BX - 0.02, 0, TZ), 32); WIDE1 = C((BX - 0.02, -0.36, TZ + 0.19), (BX - 0.02, 0, TZ), 32)
SIDE0 = C((BX + 0.06, -0.09, BZ + 0.03), (BX + 0.012, 0, BZ), 55); SIDE1 = C((BX + 0.05, -0.08, BZ + 0.026), (BX + 0.012, 0, BZ), 55)
CUT0 = C((BX + 0.012, -0.08, BZ + 0.018), (BX, 0, BZ), 60); CUT1 = C((BX + 0.008, -0.068, BZ + 0.015), (BX, 0, BZ), 60)
CHG0 = C((CX + 0.03, -0.11, TZ + 0.05), (CX, 0, BZ), 55); CHG1 = C((CX + 0.025, -0.095, TZ + 0.043), (CX, 0, BZ), 55)
ANT0 = C((AX_ + 0.02, -0.26, TZ + 0.12), (AX_, 0.025, TZ + 0.02), 40); ANT1 = C((AX_ + 0.02, -0.23, TZ + 0.105), (AX_, 0.025, TZ + 0.02), 40)
THR0 = C((BX + 0.004, -0.13, BZ + 0.06), (BX + 0.004, 0, BZ), 45); THR1 = C((BX + 0.004, -0.115, BZ + 0.052), (BX + 0.004, 0, BZ), 45)
def shot(t, name, fx, *cam, fs=16.0):
    import math as _m
    if _m.dist(cam[0][0], cam[0][1]) < 0.2: fs = 64.0       # 6 Dec: close-ups need a deep focus zone or every label is soft
    ep.shot(t, name, set='studio', fx=[bench()] + fx, cam=KW.cam.path([(0.0, *cam[0]), (2.2, *cam[-1])], fstop=fs))
ep.sound(0.0, 'pinch', 0.9); ep.sound(0.05, 'tick', 1.0)
# ---- HOOK 0-3 s: the glowing lump (macro) -> the whole cable -> the lump closer --------------------------------------------------
shot(0.0, 'bead_macro', [fb([(0.3, {'glow': 1.0})]), lab('THIS LUMP', 0.1, 0.9)], MAC0, MAC1, fs=20.0)
shot(0.9, 'cable_wide', [fb(glow=1.0), lab('CHARGER CABLE', 0.05, 0.9)], WIDE0, WIDE1)
t_cr = W(0, 'magnetic') - 0.2
shot(1.9, 'bead_close', [fb(glow=1.0), lab('CERAMIC', t_cr - 1.9, max(0.6, L(1) - t_cr - 0.2))], MAC1, MAC0, fs=20.0)
# ---- 2: not a bend guard ------------------------------------------------------------------------------------------------------
t_nt = W(1, 'not') - 0.15
t_b2 = L(1) - 0.1 + 0.55 * (L(2) - L(1))
shot(L(1) - 0.1, 'bend_guard', [fb(), lab('STOPS BENDING?', 0.1, t_nt - L(1))], SIDE0, SIDE1)
shot(t_b2, 'nope', [fb(), lab('STOPS BENDING?', -1, t_nt - t_b2), lab('NOPE', t_nt - t_b2 + 0.05, 0.9, color='red')], SIDE1, MAC0, fs=18.0)
# ---- 3: inside, the ferrite ring (cut-away) --------------------------------------------------------------------------------------
t_ir = W(2, 'iron') - 0.2
t_c2 = L(2) - 0.1 + 0.5 * (L(3) - L(2))
shot(L(2) - 0.1, 'cut_open', [fb([(0.25, {'cut': 1.0})]), lab('FERRITE', 0.35, t_c2 - L(2) - 0.3)], CUT0, CUT1, fs=18.0)
shot(t_c2, 'ring_close', [fb(cut=1.0), lab('FERRITE', -1, max(0.2, t_ir - t_c2 - 0.05)), lab('IRON OXIDE', max(0.25, t_ir - t_c2), max(0.8, L(3) - t_ir - 0.2))], CUT1, C((BX + 0.004, -0.058, BZ + 0.013), (BX, 0, BZ), 60), fs=18.0)
# ---- 4: fast switching -> noise on the wire -------------------------------------------------------------------------------------
t_ns = W(3, 'noise') - 0.4
t_h2 = L(3) - 0.1 + 0.5 * (t_ns - L(3) + 0.1); d_h = t_h2 - L(3) + 0.1
shot(L(3) - 0.1, 'charger', [fb(fl(4.0) + [(0.0, {'noise': 0.0}), (d_h, {'noise': 0.6})]), lab('ON-OFF, FAST', 0.1, t_ns - L(3) - 0.1)], CHG0, CHG1)
shot(t_h2, 'brick', [fb(fl(3.0, 0.6 * d_h) + [(0.0, {'noise': 0.6}), (0.8, {'noise': 1.0})]), lab('ON-OFF, FAST', -1, t_ns - t_h2)], C((CX - 0.03, -0.10, TZ + 0.06), (CX - 0.05, 0, TZ + 0.012), 50), C((CX - 0.025, -0.09, TZ + 0.055), (CX - 0.05, 0, TZ + 0.012), 50))
shot(t_ns, 'noise_wire', [fb(fl(3.0, 1.0), noise=1.0), lab('NOISE', 0.05, 1.1, color='red')], CHG1, C((CX + 0.05, -0.09, TZ + 0.04), (CX + 0.03, 0, BZ), 55))
# ---- 5 (~55 %): the cable as an antenna ------------------------------------------------------------------------------------------
t_ne = W(4, 'nearby') - 0.2
t_a2 = L(4) - 0.1 + 0.5 * (t_ne - L(4) + 0.1)
shot(L(4) - 0.1, 'antenna', [fb(fl(4.0, 2.0) + [(0.1, {'antenna': 0.0}), (0.6, {'antenna': 1.0})], noise=1.0), lab('ANTENNA', 0.1, t_ne - L(4) - 0.1)], ANT0, ANT1)
shot(t_a2, 'antenna_close', [fb(fl(3.0, 2.5), noise=1.0, antenna=1.0), lab('ANTENNA', -1, t_ne - t_a2)], C((AX_ + 0.05, -0.13, TZ + 0.05), (AX_, 0, BZ), 45), C((AX_ + 0.045, -0.115, TZ + 0.045), (AX_, 0, BZ), 45))
shot(t_ne, 'static', [fb(fl(3.0, 3.0) + [(0.0, {'static': 0.2}), (0.4, {'static': 1.0})], noise=1.0, antenna=1.0), lab('STATIC', 0.05, 1.1, color='red')], ANT1, C((AX_ + 0.01, -0.18, TZ + 0.08), (AX_, 0.05, TZ + 0.025), 40))
# ---- 6: through the ring the noise dies into heat ---------------------------------------------------------------------------------
t_ht = W(5, 'heat') - 0.3
t_s2 = L(5) - 0.1 + 0.5 * (t_ht - L(5) + 0.1)
shot(L(5) - 0.1, 'absorb', [fb(fl(4.0, 4.0) + [(0.0, {'absorb': 0.0}), (1.0, {'absorb': 1.0})], cut=1.0, noise=1.0), lab('SOAKED UP', 0.1, t_ht - L(5) - 0.1)], THR0, THR1, fs=18.0)
shot(t_s2, 'absorb_close', [fb(fl(3.0, 5.0), cut=1.0, noise=1.0, heat=0.2), lab('SOAKED UP', -1, t_ht - t_s2)], C((BX - 0.03, -0.07, BZ + 0.03), (BX - 0.004, 0, BZ), 60), C((BX - 0.026, -0.062, BZ + 0.026), (BX - 0.004, 0, BZ), 60), fs=18.0)
shot(t_ht, 'heat', [fb(fl(3.0, 5.0) + [(0.0, {'heat': 0.2}), (0.6, {'heat': 1.0})], cut=1.0, noise=1.0), lab('HEAT', 0.05, 1.0, color='red')], CUT1, CUT0, fs=18.0)
# ---- 7: payoff - power still flows, quiet; loop back to the lump ----------------------------------------------------------------
t_qt = W(6, 'quiet') - 0.35
t_p2 = L(6) - 0.1 + 0.5 * (t_qt - L(6) + 0.1)
shot(L(6) - 0.1, 'power_on', [fb(fl(4.0, 6.0), noise=1.0, power=1.0, heat=0.4), lab('POWER: STILL ON', 0.1, t_qt - L(6) - 0.1, color='white')], THR1, THR0)
shot(t_p2, 'power_out', [fb(fl(3.0, 7.0), noise=1.0, power=1.0, heat=0.4), lab('POWER: STILL ON', -1, t_qt - t_p2, color='white')], C((BX + 0.07, -0.10, BZ + 0.04), (BX + 0.05, 0, BZ), 50), C((BX + 0.08, -0.09, BZ + 0.036), (BX + 0.06, 0, BZ), 50))
D_q = ep.duration - t_qt                          # loop: glow + label clear before the last frame so it matches frame 0
ep.shot(t_qt, 'loop_bead', set='studio', fx=[bench(), fb([(0.08, {'glow': 1.0}), (max(0.25, D_q - 0.45), {'glow': 1.0}), (max(0.4, D_q - 0.12), {'glow': 0.0})]),
                                              lab('THIS LUMP', 0.0, max(0.3, D_q - 0.5))], cam=KW.cam.loop())
def _fd(c):        # real focus depth: a focus object wins over the stale focus_distance
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # every label just in front of the focus plane (lead 4 Dec label rule); 
    import bpy; c = bpy.context.scene.camera
    if c is None: return None
    d = _fd(c); return d - min(0.003, 0.04 * d)     # 6 Dec: just in front of the focus plane (with f/64 below 20 cm)
ep.label_dk = _ldk
ep.waive = {"HOOK inside the body": "lead 30 Nov ALL TYPES rule: non-body HOW Short, macro of the lump stands in",
            "HOOK 8-11 words spoken in 0-3 s": "lead 4 Dec: line 1 is the literal 13-word line",
            "HOOK frame-0 shot shows a person": "no person on screen (NO-PEOPLE Short)"}
ep.run()
