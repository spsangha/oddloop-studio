"""Kinda Wild Films - PROOF for loop/kw/real_face.py through the normal kit path (Ben + Maya).  NEVER published; test branch.

    KW_HEADS=humgen blender -b -P ep_realface.py -- <outdir> 0 1

Each person at a face close-up and a Shorts medium framing, kit as is vs real_face on (switched per shot through the
module's test hook), a wet-mask debug still on Maya, and Maya's captured yawn + laugh (real_face.play_capture).
"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('KW_REAL_FACE', '1')          # the proof turns the layer on; production default is off
import kwkit as KW
import real_face as RF

CAL = 0.75
YAWN_N, LAUGH_N = 120, 96
ep = KW.Episode('ep_realface', voice_lines=["Real face proof."], duration=12 * CAL + YAWN_N / 24 + LAUGH_N / 24 + 0.1)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
st = lambda f='calm': KW.pose('stand', at='stand', face=f)
SHOTS = []      # (name, t0, len, mode)
def add(name, who, cam_, mode, length=CAL, face='calm'):
    t0 = sum(s[2] for s in SHOTS); SHOTS.append((name, t0, length, mode))
    ep.shot(round(t0, 3), name, set='room', cast={who: st(face)}, cam=cam_)
    return int(round(t0 * KW.FPS))
add('W_warm', ben, KW.cam.face(ben, side=25, push=0.0), False)
for who, tag in ((ben, 'B'), (maya, 'M')):
    add(f'{tag}1_face_kit', who, KW.cam.face(who, side=25, push=0.0), False)
    add(f'{tag}2_face_rf', who, KW.cam.face(who, side=25, push=0.0), True)
    add(f'{tag}3_med_kit', who, KW.cam.medium(who, side=20, push=0.0), False)
    add(f'{tag}4_med_rf', who, KW.cam.medium(who, side=20, push=0.0), True)
add('M5_mask', maya, KW.cam.face(maya, side=25, push=0.0), 'mask')
fy = add('M6_yawn', maya, KW.cam.face(maya, side=10, push=0.0), True, YAWN_N / 24, 'neutral')
fl = add('M7_laugh', maya, KW.cam.face(maya, side=10, push=0.0), True, LAUGH_N / 24, 'neutral')
add('M8_face_mirror_kit', maya, KW.cam.face(maya, side=-25, push=0.0), False)
add('Z_end', maya, KW.cam.face(maya, side=25, push=0.0), False)
RF.play_capture(maya, 'yawn', fy)
RF.play_capture(maya, 'laugh', fl)
MID = {s[0]: int(round((s[1] + s[2] / 2) * KW.FPS)) for s in SHOTS}
MID['M6_yawn'] = fy + 78; MID['M7_laugh'] = fl + 40          # capture peaks (jawOpen max)


def _sw(name, f):
    t = f / KW.FPS
    for s in SHOTS:
        if s[1] <= t < s[1] + s[2]: return s[3]
    return False
RF.switch = _sw

if __name__ == '__main__' and '--mid' in sys.argv:
    print(json.dumps(MID)); sys.exit(0)
try:
    RF.install(ep)
except ImportError:
    pass
ep.run()
