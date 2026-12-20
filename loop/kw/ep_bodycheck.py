"""Body check 18 Dec 2026 (NEVER published, measure only, fixes nothing): one cast character in 3 poses we use in Shorts
(stand, sit at the desk, right hand on a cup), through the real kit path (MakeHuman kit -> HG graft -> CHILD_OF follow).
    KW_BC_WHO=Ben KW_BC_OUT=/tmp/bc/Ben_kit.json NORENDER=1 KW_NOCHECK=1 KW_HEADS=humgen KW_HG_LIB=<slots> \
        blender -b -P loop/kw/ep_bodycheck.py -- /tmp/bc/fr 0 1      (ONLY=<frames>; frames printed as BCFRAME)
Measurements: runpod/bodycheck_lib.py (env KW_BC_LIB = its folder) -> json per shot."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
ROSTER = dict(
    Ben=dict(role='civilian', look='eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal'),
    Howard=dict(role='scientist', look='eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True),
    Maya=dict(role='civilian', look='cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red'),
    Ruth=dict(role='civilian', look='cast-ruth', gender='f', age='old', race='caucasian', hair='short02', tee='skyblue'),
    Sam=dict(role='civilian', look='new8-sam', gender='m', age='old', race='southasian', hair='short02', tee='skyblue'),
    Remy=dict(role='civilian', look='cast-remy', gender='m', age='young', race='black', hair='short02', tee='skyblue'))
WHO = os.environ.get('KW_BC_WHO', 'Ben'); SHOT = 0.75
SA = float(os.environ.get('KW_BC_SIDE_ADD', '0'))     # second camera angle for movement clips (20 Dec)
r = dict(ROSTER[WHO]); ep = KW.Episode('ep_bodycheck', voice_lines=["Body check."], duration=3 * SHOT + 0.1); ep.dev = True
p = ep.person(WHO, r.pop('role'), r.pop('look'), **r)
TILES = [('stand', 'street', KW.pose('stand', at='stand', face='calm'), KW.cam.wide(p, side=0 + SA, push=0.0)),
         ('sit_desk', 'room', KW.pose('sit', at='desk', face='calm'), KW.cam.medium(p, side=25 + SA, push=0.0)),
         ('hand_cup', 'room', KW.pose('stand', at='stand', face='calm', right=KW.hand.grip('grip_cup')), KW.cam.medium(p, side=-30 + SA, push=0.0))]
FR = {}
for i, (nm, set_, pose_, cam_) in enumerate(TILES):
    ep.shot(round(i * SHOT, 3), nm, set=set_, cast={p: pose_}, cam=cam_); FR[nm] = int(round((i * SHOT + SHOT / 2) * KW.FPS)); print('BCFRAME', nm, FR[nm])
if __name__ == '__main__' and '--tiles' in sys.argv: print(json.dumps(FR)); sys.exit(0)
import bpy, kwrun
sys.path.insert(0, os.environ.get('KW_BC_LIB', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'runpod')))
import bodycheck_lib as BL
RES = {}; OUT = os.environ.get('KW_BC_OUT', '/tmp/bc/kit.json')
_upd = kwrun.Runtime.update
def update(self, t):
    res = _upd(self, t); bpy.context.view_layer.update()
    shot = self.ep.shot_at(t)
    for ra in self.actors.values():
        G = getattr(ra.p, 'hg', None)
        if G is None or ra.a not in shot.cast or shot.name in RES: continue
        try:
            RES[shot.name] = BL.measure_scene(G.rig, G.meshes, pose=shot.name, extra=dict(scale=getattr(G, 'scale', None)))
            print('BCMEAS', shot.name, json.dumps(RES[shot.name].get('posture')), flush=True)
            if os.environ.get('KW_BC_SAVE'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['KW_BC_SAVE'].replace('#', shot.name), copy=True, compress=True)
        except Exception as e:
            import traceback; traceback.print_exc(); RES[shot.name] = dict(error=repr(e))
        json.dump(RES, open(OUT, 'w'), indent=1)
    return res
kwrun.Runtime.update = update
ep.run()
