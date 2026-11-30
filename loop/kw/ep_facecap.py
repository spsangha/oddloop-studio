"""Kinda Wild Films - FACE CAPTURE TEST on Ben (kindawild/face_capture/APPLY.md).  NEVER published; test branch only.

    KW_HEADS=humgen blender -b -P ep_facecap.py -- <outdir> 0 1

Shots: captured laugh / yawn (curves from facecap_ben.json, numbers only), the hand-set laugh / yawn for comparison,
and six calibration stills (wink L, smile L, head nod / turn / tilt) that are fed back through the capture tracker
to settle the left/right and head-sign conventions.  Captured key values are written on top of heads_hg face(), on
the in-memory cast only (the cast .blend is never saved).
"""
import sys, os, json, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'facecap_ben.json')))
# kit head = (nod + chin down, turn, tilt); capture = (pitch, yaw, roll) deltas.  SIGN set from the calibration stills.
SIGN = tuple(float(x) for x in os.environ.get('KW_FC_SIGN', '-1,1,1').split(','))
CAL = 0.75
ep = KW.Episode('ep_facecap', voice_lines=["Face capture test."], duration=4.0 + 5.0 + 4.0 + 4.0 + 6 * CAL + 0.1)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
st = lambda **k: KW.pose('stand', at='stand', face=k.pop('face', 'calm'), **k)
cam = lambda: KW.cam.face(ben, side=0, push=0.0)

SHOTS = []      # (name, t0, length, capture clip | override dict | None)
def add(name, length, pose_, cap=None):
    t0 = sum(s[2] for s in SHOTS); SHOTS.append((name, t0, length, cap))
    ep.shot(round(t0, 3), name, set='room', cast={ben: pose_}, cam=cam())
add('cap_laugh', 4.0, st(face='neutral'), 'laugh')
add('cap_yawn', 5.0, st(face='neutral'), 'yawn')
add('hand_laugh', 4.0, st(face='laugh'))
add('hand_yawn', 4.0, st(face='calm', act=KW.act.yawn(at=0.3)))
add('cal_neutral', CAL, st(face='neutral'), {})
add('cal_winkL', CAL, st(face='neutral'), {'eyeBlink_L': 1.0})
add('cal_smileL', CAL, st(face='neutral'), {'mouthSmile_L': 1.0, 'jawLeft': 0.6})
add('cal_nod', CAL, st(face='neutral', head=(12, 0, 0)), {})
add('cal_turn', CAL, st(face='neutral', head=(0, 30, 0)), {})
add('cal_tilt', CAL, st(face='neutral', head=(0, 0, 15)), {})
MID = {s[0]: int(round((s[1] + s[2] / 2) * KW.FPS)) for s in SHOTS}


def _now():
    import bpy
    f = bpy.context.scene.frame_current; t = f / KW.FPS
    for name, t0, ln, cap in SHOTS:
        if t0 <= t < t0 + ln: return name, int(round((t - t0) * KW.FPS)), cap
    return None, 0, None


def _patch():
    import heads_hg as H, person as P
    face0, rot0 = H.Graft.face, P.Person.rot
    state = {'written': set(), 'told': False}

    def face(self, exprs):
        face0(self, exprs)
        name, i, cap = _now()
        if not state['told']:
            state['told'] = True
            for ob in self.meshes:
                sk = ob.data.shape_keys
                if not sk: continue
                names = [k.name for k in sk.key_blocks]
                print('Saved KWFC keys', ob.name, len(names), ' '.join(names), flush=True)
                drv = [d.data_path for d in (sk.animation_data.drivers if sk.animation_data else [])]
                print('Saved KWFC drivers', ob.name, len(drv), ' '.join(drv[:80]), flush=True)
        if isinstance(cap, str):
            c = D[cap]; i = min(i, c['n'] - 1); want = {k: v[i] for k, v in c['keys'].items()}
        elif isinstance(cap, dict): want = dict(cap)
        else: want = {}
        if cap is None:        # hand-set shot: zero only the extra keys we wrote that heads_hg does not manage
            want = {k: 0.0 for k in state['written'] if k not in H.ARK_NAMES}
        elif isinstance(cap, dict):
            want = {**{k: 0.0 for k in set(state['written']) | set(H.ARK_NAMES)}, **want}
        for ob in self.meshes:
            sk = ob.data.shape_keys
            if not sk: continue
            kb = sk.key_blocks
            for k, v in want.items():
                b = kb.get(k)
                if b is None: continue
                if sk.animation_data:          # APPLY.md: a driven key ignores .value -> drop the driver (in memory only)
                    try: b.driver_remove('value')
                    except Exception: pass
                if v > b.slider_max: b.slider_max = v
                b.value = v; state['written'].add(k)
        tg = getattr(self, 'v11_tongue', None)
        if tg is not None and isinstance(cap, str): tg.value = min(1.0, max(0.0, (want.get('jawOpen', 0.0) - 0.4) * 0.8))

    def rot(self, bone, deg, frame=None):
        name, i, cap = _now()
        if isinstance(cap, str) and bone in ('head', 'neck02'):
            c = D[cap]; h = c['head'][min(i, c['n'] - 1)]; sh = 0.65 if bone == 'head' else 0.35
            deg = (deg[0] + SIGN[0] * h[0] * sh, deg[1] + SIGN[1] * h[1] * sh, deg[2] + SIGN[2] * h[2] * sh)
        return rot0(self, bone, deg, frame)

    H.Graft.face, P.Person.rot = face, rot


if __name__ == '__main__' and '--mid' in sys.argv:
    print(json.dumps(MID)); sys.exit(0)
try:
    _patch()
except ImportError:
    pass         # cues pass outside Blender
ep.run()
