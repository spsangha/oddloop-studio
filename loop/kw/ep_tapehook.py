"""Kinda Wild Films - 'Why Tape Measures Have A Loose Hook'  [HOW IT WORKS, non-body].  Written only with kwkit.
The riveted end hook slides in elongated slots by its own thickness: pulled over an edge it slides out (the inside face of
the lip is zero), pushed against a surface it slides in (the outside face is zero) - same reading both ways.
Stanley catalogue https://cdn.grovesindustrial.com/pdf/sds/Stanley_42_291_Catalog.pdf
Trendir https://www.trendir.com/the-loose-hook-on-your-tape-measure-has-a-purpose-and-tape-makers-build-it-that-way-ccmag44-c1/
Case: Poly Haven measuring_tape_01 (CC0); blade, ticks and the sliding hook are ours (kwprops.tape case='ph').
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_tapehook', injury="tape measure hook",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_tapehook.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.5)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')  # sets need a person (never on screen)
L = ep.line
def W(i, w):                       # word time (even-split fallback before kwvo has written the real timings)
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!'").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=at, pos=(0.5, y), dur=dur, **(k or YL))
I = KW.fx.item
# ---- geometry: bench top TZ; the tape case sits on the bench, the blade (13 mm up) runs out along +X to the hook at E ----
TZ = 0.9; TR = 0.0015; E0 = 0.22; X0 = 0.0435
TX = 62.88; E = TX + X0 + E0                          # hook lip inner face (rest) = board end
HZ = TZ + 0.0128                                      # blade height
def bench(): return I('bench', (63.0, 0.0, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def tape(keys=(), slide=-1.0, ext=E0): return I('tape', (TX, 0.0, TZ), case='ph', ext=ext, travel=TR, keys=[(0.0, {'slide': slide, 'ext': ext})] + list(keys))
def board(): return I('block', (TX + 0.047, 0.0, TZ), size=(E - TX - 0.047, 0.09, 0.0125), wood=(0.62, 0.45, 0.28))   # 1/2 in strip, end at E
def wall(): return I('block', (E + 2 * TR, 0.0, TZ), size=(0.04, 0.3, 0.2), wood=(0.78, 0.77, 0.74))                 # wall face at the pushed hook
def pull(t, dt=0.35): return [(t, {'slide': -1.0, 'ext': E0}), (t + dt, {'slide': 1.0, 'ext': E0 - TR})]           # case moves back, hook stays on the edge
def push(t, dt=0.35): return [(t, {'slide': 1.0, 'ext': E0}), (t + dt, {'slide': -1.0, 'ext': E0 + TR})]           # case moves in, hook stays on the wall
def wiggle(t0, n, dt=0.22): return [(t0 + k * dt, {'slide': 1.0 if k % 2 == 0 else -1.0}) for k in range(n)]
def C(pos, look, lens): return (tuple(pos), tuple(look), float(lens))
SIDE0, SIDE1 = C((E - 0.012, -0.15, HZ + 0.030), (E - 0.004, -0.012, HZ - 0.004), 85), C((E - 0.008, -0.13, HZ + 0.024), (E - 0.003, -0.012, HZ - 0.004), 85)
TOP0, TOP1 = C((E - 0.035, -0.055, HZ + 0.075), (E - 0.010, 0, HZ), 70), C((E - 0.030, -0.045, HZ + 0.065), (E - 0.010, 0, HZ), 70)
WIDE0, WIDE1 = C((63.01, -0.46, TZ + 0.19), (63.02, 0, TZ + 0.03), 35), C((63.03, -0.41, TZ + 0.17), (63.03, 0, TZ + 0.03), 35)
CASE0, CASE1 = C((TX + 0.10, -0.20, TZ + 0.09), (TX + 0.03, 0, TZ + 0.03), 50), C((TX + 0.11, -0.18, TZ + 0.08), (TX + 0.04, 0, TZ + 0.03), 50)
def shot(t, name, fx, *cam, fs=16.0): ep.shot(t, name, set='studio', fx=[bench()] + fx, cam=KW.cam.path([(0.0, *cam[0]), (2.2, *cam[-1])], fstop=fs))
ep.sound(0.0, 'pinch', 0.9); ep.sound(0.05, 'tick', 1.0)
# ---- HOOK 0-3 s: the loose hook already rattling (macro) -> the whole tape (cutaway) -> the slots close-up ----------------
shot(0.0, 'hook_rattle', [tape(wiggle(0.0, 5)), board(), lab('LOOSE?', 0.1, 0.85)], SIDE0, SIDE1, fs=22.0)
shot(0.8, 'tape_wide', [tape(wiggle(0.1, 4, 0.25)), board()], WIDE0, WIDE1)
shot(1.55, 'slots_top', [tape(wiggle(0.0, 5, 0.2)), board()], TOP0, TOP1, fs=22.0)
# ---- 2: people think it's broken / tighten the rivets ----------------------------------------------------------------------
t_sq = W(1, 'wiggle') - 0.05
shot(L(1) - 0.1, 'case_broken', [tape(wiggle(0.6, 3, 0.3)), board(), lab('BROKEN?', 0.1, t_sq - L(1) - 0.1)], CASE0, CASE1)
shot(t_sq, 'rivet_close', [tape(), board(), lab('NOPE', 0.5, 1.0, color='red')], TOP1, TOP0, fs=22.0)
# ---- 3 (re-hook ~9 s): hook it over the board end and pull ------------------------------------------------------------------
t_pl = W(2, 'pull') - 0.1
shot(L(2) - 0.1, 'board_wide', [tape(), board(), lab('WATCH', 0.1, 1.0)], WIDE1, WIDE0)
shot(W(2, 'end') - 0.35, 'board_end', [tape(pull(t_pl - W(2, 'end') + 0.35)), board(), lab('PULL', t_pl - W(2, 'end') + 0.3, 1.2)],
     C((E - 0.06, -0.16, HZ + 0.06), (E - 0.01, 0, HZ - 0.004), 60), C((E - 0.045, -0.14, HZ + 0.05), (E - 0.005, 0, HZ - 0.004), 60))
# ---- 4: it slides out by its own thickness ------------------------------------------------------------------------------------
t_th = W(3, 'thickness') - 0.2
shot(L(3) - 0.1, 'gap_side', [tape(pull(0.15, 0.4)), board(), lab('SLIDES OUT', 0.2, t_th - L(3) - 0.1)], SIDE0, SIDE1, fs=22.0)
shot(t_th, 'gap_top', [tape(slide=1.0, ext=E0 - TR), board(), lab('THICKNESS', 0.05, 1.3)], TOP0, TOP1, fs=22.0)
# ---- 5: push it against a wall, it slides back in ----------------------------------------------------------------------------
t_bk = W(4, 'back') - 0.2
shot(L(4) - 0.1, 'wall_wide', [tape(push(W(4, 'wall') - L(4) + 0.1), slide=1.0), wall(), lab('PUSH', W(4, 'wall') - L(4), 1.1)],
     C((E - 0.10, -0.40, TZ + 0.16), (E - 0.10, 0, TZ + 0.03), 40), C((E - 0.08, -0.36, TZ + 0.14), (E - 0.08, 0, TZ + 0.03), 40))
shot(t_bk, 'wall_side', [tape(push(0.15, 0.4), slide=1.0), wall(), lab('SLIDES IN', 0.2, 1.3)],
     C((E - 0.016, -0.15, HZ + 0.030), (E - 0.004, -0.012, HZ - 0.004), 85), C((E - 0.012, -0.13, HZ + 0.024), (E - 0.003, -0.012, HZ - 0.004), 85), fs=22.0)
# ---- 6 (~55 %): same zero both ways ---------------------------------------------------------------------------------------------
t_out = W(5, 'outside') - 0.15; t_z = W(5, 'zero') - 0.2
shot(L(5) - 0.1, 'zero_in', [tape(slide=1.0, ext=E0 - TR), board(), lab('INSIDE', 0.05, t_out - L(5) - 0.05)], SIDE1, SIDE0, fs=22.0)
shot(t_out, 'zero_out', [tape(slide=-1.0, ext=E0 + TR), wall(), lab('OUTSIDE', 0.05, t_z - t_out - 0.1)],
     C((E - 0.012, -0.13, HZ + 0.024), (E - 0.003, -0.012, HZ - 0.004), 85), C((E - 0.016, -0.15, HZ + 0.032), (E - 0.004, -0.012, HZ - 0.004), 85), fs=22.0)
shot(t_z, 'same_zero', [tape(slide=-1.0, ext=E0 + TR), wall(), lab('SAME ZERO', 0.05, 1.2, color='white')],
     C((E - 0.05, -0.12, HZ + 0.07), (E - 0.02, 0, HZ), 60), C((E - 0.04, -0.10, HZ + 0.06), (E - 0.015, 0, HZ), 60))
shot(t_z + 1.3, 'tape_wall', [tape(slide=-1.0, ext=E0 + TR), wall()], WIDE0, WIDE1)
# ---- 7: payoff - hammer it tight and it's off; leave it alone; loop ----------------------------------------------------------
t_off = W(6, 'off') - 0.3; t_lv = W(6, 'leave') - 0.2
shot(L(6) - 0.1, 'tight_top', [tape(), board(), lab('BENT', 0.1, t_off - L(6) - 0.15, color='red')], TOP0, TOP1, fs=22.0)
shot(t_off, 'off_side', [tape(), board(), lab('OFF', 0.05, t_lv - t_off - 0.1, color='red')], SIDE1, SIDE0, fs=22.0)
ep.shot(t_lv, 'loop_hook', set='studio', fx=[bench(), tape(wiggle(0.4, 6, 0.25)), board(), lab('LEAVE IT', 0.05, 1.2)], cam=KW.cam.loop())
ep.waive = {"HOOK inside the body": "lead 30 Nov ALL TYPES rule: non-body HOW Short, macro of the hook stands in",
            "HOOK frame-0 shot shows a person": "lead 29 Nov: the tape Short has no person on screen"}
ep.run()
