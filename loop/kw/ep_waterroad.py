"""Kinda Wild Films - 'Never Drive Into Water Covering The Road'  [SURVIVAL, non-body].  Written only with kwkit.
NWS Turn Around Don't Drown https://www.weather.gov/safety/flood-turn-around-dont-drown (over half of flood drownings are
vehicles driven into flood water; 12 in of rushing water carries away most cars, 2 ft SUVs and trucks; the road may have
collapsed under the water).  NWS flash flood https://www.weather.gov/lmk/ref_ffw_warning .  No depth is shown as 'safe'.
Ben's car stops on dry road and turns back (never enters the water); toy car on the diorama shows the danger.
Ben chews gum while driving: rung 6 'Chew' (jaw, cheeks and temple move together; lips stay closed).
Diorama: road_section (Poly Haven brown_mud_02 + asphalt_02, CC0).
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_waterroad', injury="drive into water",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_waterroad.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.5)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!'").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
YL = dict(color='yellow')
def lab(t, at, dur=1.2, y=0.80, **k): return KW.fx.label(t, at=at, pos=(0.5, y), dur=dur, **(k or YL))
def drive(face='neutral', act=None, **k): return KW.pose('drive', at='driver', right='wheel', left='wheel', face=face, act=act, **k)
def chew(at=0.0, until=2.0): return KW.act.chew(at=at, until=until, rate=1.6, gap=6.0, bulge=0.3, temple=1.0)
# ---- the drive: brake to a stop at the water's edge, (what-if) roll in and float, then reverse out ---------------------------
t_in = L(2) - 0.2; t_turn = L(6) - 0.1
SPEED = [(0.0, 9.0), (2.2, 0.0), (t_turn, 0.0), (t_turn + 0.5, -2.5), (t_turn + 2.6, -2.5), (t_turn + 3.0, 0.0)]
def _dist(t, ks=SPEED, dt=1 / 48.0):
    d = 0.0; x = 0.0
    while x < t:
        a = max(k for k in ks if k[0] <= x + dt / 2) if any(k[0] <= x for k in ks) else ks[0]
        i = ks.index(a); b = ks[i + 1] if i + 1 < len(ks) else a
        v = a[1] if b is a else a[1] + (b[1] - a[1]) * ((x + dt / 2 - a[0]) / max(1e-6, b[0] - a[0]))
        d += v * dt; x += dt
    return d
WATER_AT = _dist(2.2) + 2.0                     # stops 2 m short of the edge
ep.car_drive = dict(speed=SPEED, water_at=WATER_AT, depth=0.28, flow=1.6)   # the car never enters the water (slate #12)
def pov(t, push=0.0, shake=0.0, **o):          # hood cam just outside the windscreen in front of Ben (no glass tint, no mirror over the words)
    return KW.cam.at((0.22, -1.15, -0.06), (-0.3, -14.0, -0.75), 35, rel=ben, push=push, shake=shake, fstop=8.0, **o)
def ots(**o):                                   # from the passenger seat: Ben's profile + the flooded road through the windscreen
    return KW.cam.at((0.62, 0.22, 0.02), (-0.55, -0.45, -0.10), 20, rel=ben, fstop=5.6, **o)
I = KW.fx.item
TZ = 0.9; RX = 62.75
def road(keys, toy=False): return I('road_section', (RX, 0.0, TZ), length=0.5, depth=0.2, toy=toy, keys=keys)
def bench(): return I('bench', (63.0, 0.0, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
def dio(t, name, keys, fx, c0, c1, toy=False): ep.shot(t, name, set='studio', fx=[bench(), road(keys, toy)] + fx, cam=KW.cam.path([(0.0, *c0), (2.2, *c1)], fstop=11.0))
ep.sound(0.0, 'pinch', 0.6)
# ---- HOOK 0-3 s: Ben driving, chewing (person) -> the flooded road ahead (cutaway) -> his face (close-up) ---------------------
ep.shot(0.0, 'drive_side', set='car', cast={ben: drive('calm', chew(0.0, 1.2))}, cam=ots(push=0.1))
ep.shot(0.85, 'pov_water', set='car', cast={ben: drive('focus', chew(0.0, 0.9))}, fx=[lab('FLOOD', 0.15, 1.0, y=0.70)], cam=pov(0.85, push=0.06))
ep.shot(1.75, 'face_stop', set='car', cast={ben: drive('worry', chew(0.0, 0.6))}, cam=KW.cam.face(ben, side=16, push=0.15, shake=0.3))
# ---- 2: over half of flood drownings --------------------------------------------------------------------------------------------
ep.shot(L(1) - 0.1, 'pov_edge', set='car', cast={ben: drive('focus')}, fx=[lab('OVER HALF', W(1, 'drownings') - L(1) - 0.2, 1.4, y=0.70)], cam=pov(0, push=0.04))
ep.shot(W(1, 'drives') - 0.3, 'medium_think', set='car', cast={ben: drive('worry')}, cam=KW.cam.medium(ben, side=-24, height=0.1, push=0.1))
# ---- 3 (re-hook ~9 s): one foot of rushing water carries a car (toy diorama - Ben's car stays on dry road) ------------------
TOYC = ((RX + 0.20, -0.46, TZ + 0.34), (RX + 0.20, 0.0, TZ + 0.12), 40.0)
TOYC2 = ((RX + 0.26, -0.42, TZ + 0.31), (RX + 0.26, 0.0, TZ + 0.12), 40.0)
ep.shot(L(2) - 0.1, 'pov_current', set='car', cast={ben: drive('focus')}, fx=[KW.fx.label('12 IN', at=0.5, pos=(0.5, 0.72), dur=1.4, color='yellow'),
        KW.fx.label('30 CM', at=0.5, pos=(0.5, 0.65), dur=1.4, size=0.7, color='white')], cam=pov(0, push=0.08))
t_ca = W(2, 'carry') - 0.3
dio(t_ca, 'dio_lift', [(0.0, {'water': 1.0, 'murk': 1.0, 'lift': 0.0, 'drift': 0.0, 'flow': 0.0}), (0.5, {'lift': 1.0}), (2.4, {'drift': 0.35, 'flow': 1.4})],
    [lab('LIFTED', 0.4, 1.2, color='red')], TOYC, TOYC2, toy=True)
# ---- 4: tires lose grip, it floats, steering does nothing ----------------------------------------------------------------------
ep.shot(L(3) - 0.1, 'face_grip', set='car', cast={ben: drive('fear')}, fx=[lab('NO GRIP', W(3, 'grip') - L(3) - 0.1, 1.0, color='red')],
        cam=KW.cam.face(ben, side=-14, push=0.12, shake=0.3))
dio(W(3, 'floats') - 0.2, 'dio_float', [(0.0, {'water': 1.0, 'murk': 1.0, 'lift': 1.0, 'drift': 0.35, 'flow': 0.0}), (2.4, {'drift': 0.7, 'flow': 1.4})],
    [lab('FLOATS', 0.1, 1.0, color='red')], TOYC2, ((RX + 0.32, -0.40, TZ + 0.29), (RX + 0.32, 0.0, TZ + 0.12), 40.0), toy=True)
ep.shot(W(3, 'steering') - 0.2, 'wheel_hands', set='car', cast={ben: drive('worry')}, fx=[lab('NO STEER', 0.3, 1.0, y=0.45, color='red')],
        cam=ots(push=0.15))
# ---- 5 (~55 %): the hidden washout - murky, then clear, then the slab drops ------------------------------------------------------
t_wo = W(4, 'washed') - 0.25
dio(L(4) - 0.1, 'dio_murk', [(0.0, {'water': 1.0, 'murk': 1.0, 'flow': 0.0}), (2.4, {'flow': 1.2})], [lab('HIDDEN', 0.2, 1.4)],
    ((RX + 0.25, -0.52, TZ + 0.32), (RX + 0.25, 0.0, TZ + 0.10), 40.0), ((RX + 0.25, -0.48, TZ + 0.29), (RX + 0.25, 0.0, TZ + 0.10), 40.0))
dio(t_wo, 'dio_reveal', [(0.0, {'water': 1.0, 'murk': 1.0, 'collapse': 0.0}), (0.3, {'murk': 0.0}), (0.55, {'collapse': 0.0}),
    (1.05, {'collapse': 1.0}), (2.4, {'flow': 1.5})], [lab('ROAD GONE', 0.7, 1.4, color='red')],
    ((RX + 0.25, -0.52, TZ + 0.17), (RX + 0.25, 0.0, TZ + 0.08), 40.0), ((RX + 0.25, -0.47, TZ + 0.16), (RX + 0.25, 0.0, TZ + 0.08), 40.0))
# ---- 6: two feet sweeps SUVs and trucks ---------------------------------------------------------------------------------------
ep.shot(L(5) - 0.1, 'pov_deep', set='car', cast={ben: drive('worry')}, fx=[KW.fx.label('2 FT', at=0.3, pos=(0.5, 0.72), dur=1.6, color='red'),
        KW.fx.label('60 CM', at=0.3, pos=(0.5, 0.65), dur=1.6, size=0.7, color='white')], cam=pov(0, push=0.05))
dio(W(5, 'sweep') - 0.25, 'dio_sweep', [(0.0, {'water': 1.0, 'murk': 1.0, 'lift': 1.0, 'drift': 0.2, 'flow': 0.0}), (1.6, {'drift': 1.0, 'flow': 1.6})],
    [lab('SUVS TOO', 0.1, 1.2, color='red')], ((RX + 0.25, -0.56, TZ + 0.36), (RX + 0.25, 0.0, TZ + 0.10), 38.0), ((RX + 0.28, -0.52, TZ + 0.33), (RX + 0.28, 0.0, TZ + 0.10), 38.0), toy=True)
ep.shot(W(5, 'trucks') - 0.1, 'face_sweep', set='car', cast={ben: drive('fear')}, cam=KW.cam.face(ben, side=20, push=0.1, shake=0.2))
# ---- 7: payoff - he never went in: reverses out, relief; loop -----------------------------------------------------------------
ep.shot(t_turn, 'reverse', set='car', cast={ben: drive('focus', head=(0, 0, 35))}, fx=[lab('TURN BACK', 0.15, 1.3, y=0.42, color='white')],
        cam=KW.cam.medium(ben, side=66, height=0.06, push=0.1))
ep.shot(W(6, 'find') - 0.3, 'loop_drive', set='car', cast={ben: drive('relief', chew(0.3, 2.0))}, cam=KW.cam.loop())
ep.label_dk = lambda f: 0.55 if 331 <= f < 373 else (0.66 if 556 <= f < 603 else None)   # 3 Dec: NO STEER and TURN BACK ride in front of Ben (his head hid NO STEER, his shoulder the B of TURN BACK)
ep.waive = {"HOOK inside the body": "lead 30 Nov ALL TYPES rule: non-body SURVIVAL Short, the flooded road ahead stands in"}


# NOTE 30 Nov: label_dk=0.10 here left NO STEER a DOF smear; the posted cut keeps run 46365049811 (y=0.45). Next car Short: label_dk = focus distance - 0.05 (ep_eyetransplant)
ep.run()
