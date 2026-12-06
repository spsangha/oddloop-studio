"""Kinda Wild Films ep26 - 'What Happens When You Step On A Rusty Nail'.  Written only with kwkit.
Template B (myth loop): it's not the rust - the nail drives soil (Clostridium tetani spores) deep into a low-oxygen puncture;
spores germinate and make tetanospasmin; symptoms 3-21 days (avg ~8): lockjaw first, then spasms, trouble swallowing.
Prevention: wound care + tetanus vaccine, booster every 10 years.
CDC https://www.cdc.gov/tetanus/about/index.html ; Snopes https://www.snopes.com/fact-check/stepping-rusty-nail-cause-tetanus/
Wikipedia https://en.wikipedia.org/wiki/Tetanus
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_rustynail', injury="rusty nail",
                voice_lines=[(3.1, l.strip()) if i == 1 else l.strip() for i, l in enumerate(x for x in open(os.path.join(HERE, 'ep_rustynail.txt')) if x.strip())],
                music='sneaky_snitch', gap=0.4)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal', barefoot=True)
doc = ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True)
L = ep.line
def W(i, w):                       # word time (falls back to an even split before kwvo has written the real timings)
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!'").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
D = lambda i: ep.vo_dur[i]
st = lambda face='neutral', **k: KW.pose('stand', at='stand', face=face, **k)
xr = lambda **k: KW.pose('stand', at='street.stand', **k)
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=at, pos=(0.5, y), dur=dur, **(k or YL))
NAIL = lambda at: KW.fx.nail(ben, side='R', at=at)
ep.sound(0.0, 'thud', 0.6)
# ---- HOOK 0-3 s: the foot comes down on the nail (person) -> inside the sole (cutaway) -> his face (close-up) -----------
ep.shot(0.0, 'foot_step', set='street', cast={ben: st(act=KW.act.step(at=0.45))}, fx=[NAIL(0.45), lab('RUSTY NAIL', -1.0, 1.9)],
        cam=KW.cam.part(ben, 'foot_r', dist=0.55, push=0.12, fstop=11.0))
ep.shot(1.0, 'sole_nail', set='graphic', world='sky', fx=[KW.fx.skin_block(at=None, nail_at=0.05, dirt_at=0.1), lab('IN DEEP', 0.15, 0.8, color='red')],
        cam=KW.cam.prop(push=0.25))
ep.shot(2.0, 'face_ouch', set='street', cast={ben: st(face='pain', act=KW.act.flinch(at=0.05))}, cam=KW.cam.face(ben, side=18, push=0.14, dist=0.62))
# ---- 2 (3-6 s, myth loop): rust? NOPE. metal? NOPE. the dirt --------------------------------------------------------
t_m = W(1, 'metal') - 0.05; t_d = W(1, 'dirt') - 0.15
ep.shot(L(1) - 0.1, 'foot_in', set='street', cast={ben: st(face='pain', act=KW.act.step(at=0.0, recoil=0.6))}, fx=[NAIL(-1.0),
        lab('RUST?', 0.05, 0.55), lab('NOPE', 0.65, t_m - L(1) - 0.75, color='red')],
        cam=KW.cam.part(ben, 'foot_r', dist=0.45, side=-25, push=0.1, fstop=11.0))
ep.shot(t_m, 'medium_hurt', set='street', cast={ben: st(face='pain', act=KW.act.wince(at=0.2))},
        fx=[lab('METAL?', 0.05, 0.55), lab('NOPE', 0.65, t_d - t_m - 0.7, color='red'), lab('DIRT', t_d - t_m + 0.05, 1.0)], cam=KW.cam.medium(ben, side=24, push=0.1))
# ---- 3 (~6 s): inside the sole - dirt rides the nail down, spores in it  (sole shots: absolute times -> one continuous block)
N_IN, N_OUT, DIRT, SPORE, TOX = 1.05, L(2) + 1.0, L(2) + 0.0, L(3) + 1.0, W(3, 'make') - 0.05
def sole(t0, name, push, *labels):
    r = lambda x: None if x is None else x - t0
    ep.shot(t0, name, set='graphic', world='sky', cam=KW.cam.prop(push=push),
            fx=[KW.fx.skin_block(at=None, nail_at=r(N_IN), nail_out=r(N_OUT), dirt_at=r(DIRT), spores_at=r(SPORE), toxin_at=r(TOX))] + list(labels))
t_dp = W(2, 'deep') - 0.15; t_sp = W(2, 'tetanus') - 0.15
sole(L(2) - 0.1, 'sole_dirt', 0.2, lab('DIRT', 0.1, t_dp - L(2) - 0.05))
sole(t_dp, 'sole_deep', 0.35, lab('DEEP', 0.05, t_sp - t_dp - 0.1, color='red'))
sole(t_sp, 'sole_spores', 0.25, lab('SPORES', 0.05, 1.4, color='green'))
# ---- 4 (~9 s re-hook): no air down there - the spores wake and make toxin -------------------------------------------------
t_wk = W(3, 'spores') - 0.15; t_tx = W(3, 'make') - 0.2
sole(L(3) - 0.1, 'sole_air', 0.3, lab('NO AIR', 0.1, t_wk - L(3) - 0.05))
sole(t_wk, 'sole_wake', 0.4, lab('WAKE UP', 0.05, t_tx - t_wk - 0.1, color='green'))
sole(t_tx, 'sole_toxin', 0.22, lab('TOXIN', 0.15, 1.4, color='white'))
# ---- 5 (~55 %): a week later the toxin reaches the jaw; spasms ---------------------------------------------------------
t_l = W(4, 'locks') - 0.15; t_s = W(4, 'spasms') - 0.2
ep.shot(L(4) - 0.1, 'xray_climb', set='xray', xray=ben, organs=['vessels', 'brain', 'skull'], cast={ben: xr(face='worry')},
        fx=[KW.fx.flow(ben, 'toxin_up_R', at=0.0, color='purple', count=90, speed=1.2), KW.fx.counter(0, 7, 'DAYS', at=0.1, dur=0.9, pos=(0.5, 0.82))],
        cam=KW.cam.xray(ben, 'heart', view='front', dist=1.3, push=0.15))
ep.shot(t_l, 'face_lock', set='street', cast={ben: st(face='pain', act=KW.act.wince(at=0.2))}, fx=[lab('LOCKJAW', 0.05, t_s - t_l - 0.1, color='red')],
        cam=KW.cam.face(ben, side=-20, push=0.15))
ep.shot(t_s, 'medium_spasm', set='street', cast={ben: st(face='pain', act=KW.act.flinch(at=0.15))},
        fx=[lab('SPASMS', 0.05, 1.3, color='red')], cam=KW.cam.medium(ben, side=-22, push=0.1))
# ---- 6: the doctor - clean it, tetanus shot, booster every 10 years ---------------------------------------------------
t_b = W(5, 'booster') - 0.3; t_st = W(5, 'stops') - 0.15
ep.shot(L(5) - 0.1, 'hos_exam', set='hospital',
        cast={ben: KW.pose('sit', at='bed_sit', face='worry', look=doc),
              doc: KW.pose('stand', at='bedside_l', left='clipboard', right='rest', face='focus', look=ben)},
        fx=[lab('CLEAN IT', 0.2, 1.2)], cam=KW.cam.two_shot(ben, doc, side=-10, push=0.08))
ep.shot(t_b, 'hos_doc', set='hospital',
        cast={ben: KW.pose('sit', at='bed_sit', face='relief', look=doc),
              doc: KW.pose('stand', at='bedside_l', left='clipboard', right='write', face='calm', look=ben)},
        fx=[KW.fx.counter(0, 10, 'YEARS', at=0.1, dur=0.8, pos=(0.5, 0.82))], cam=KW.cam.two_shot(ben, doc, side=12, push=0.08))
ep.shot(t_st, 'hos_face', set='hospital', cast={ben: KW.pose('sit', at='bed_sit', face='relief', look=doc)},
        fx=[lab('BOOSTER', 0.05, 1.0)], cam=KW.cam.face(ben, side=-25, push=0.12, fstop=8.0))
# ---- 7: payoff + loop -----------------------------------------------------------------------------------------------
t_n = W(6, 'nail') - 0.25
ep.shot(L(6) - 0.1, 'cta', set='street', cast={ben: st(face='calm')},
        fx=[KW.fx.label('LAST SHOT?', at=0.1, pos=(0.5, 0.80), dur=t_n - L(6) - 0.1, color='yellow'),
            KW.fx.label('COMMENT BELOW', at=0.25, pos=(0.5, 0.735), dur=t_n - L(6) - 0.25, color='white', size=0.5)],
        cam=KW.cam.medium(ben, side=10, push=0.06))
ep.shot(t_n, 'street_loop', set='street', cast={ben: st(act=KW.act.step(at=1.75))}, fx=[NAIL(1.75), lab('RUSTY NAIL', 0.0, 2.0)], cam=KW.cam.loop())
def _fd(c):        # real focus depth: a focus object (part / face cams) wins over the stale focus_distance
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # 6 Dec fixed-character re-render: lead 4 Dec label rule (street / hospital labels ride just in front of the focus plane)
    import bpy; c = bpy.context.scene.camera
    sh = ep.shot_at(f / 24.0)
    if c is None or sh.set not in ('street', 'hospital'): return None
    d = _fd(c)
    near = {'foot_step': 0.78, 'foot_in': 0.78, 'street_loop': 0.78, 'hos_face': 0.86}.get(sh.name)    # jeans / back of the head sit nearer than the focus
    if near: return d * near
    return max(0.08, d - min(0.03, 0.04 * d))
ep.label_dk = _ldk
ep.waive = {"HOOK inside the body": "brief: vidIQ rule 1 person -> sole cut-away (skin block) at 1.0 s -> face close-up"}
ep.run()
