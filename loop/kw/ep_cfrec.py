"""clothfit test: record the HG rig pose (armature-space bone matrices) for stand / sit / raise per cast member -> JSON."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kwkit as KW
SHOT = 0.75
ep = KW.Episode('ep_cfrec', voice_lines=["Rec."], duration=9 * SHOT + 0.1)
ep.dev = True
P = [ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal'),
     ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red'),
     ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02')]
st = KW.pose('stand', at='stand', face='calm'); si = KW.pose('sit', at='bench', face='calm')
TILES = []
for a in P: TILES += [(a, 'stand', st), (a, 'sit', si), (a, 'raise', st)]
for i, (a, k, ps) in enumerate(TILES):
    ep.shot(round(i * SHOT, 3), f'{a.name}_{k}', set='street', cast={a: ps}, cam=KW.cam.wide(a, side=0, push=0.0))
import bpy, real_body as RB, posture_solve as PS, kwrun
from mathutils import Vector as V
RB.install(ep, seats={('street', 'bench'): {'obj': 'bench', 'top': KW.SEAT_H['street']}})
OUT = {}; _upd = kwrun.Runtime.update
def raise_arms(p):
    RB.ik_off(p); f, l = PS.frame_of(p); up = V((0, 0, 1))
    for s, sg in (('L', 1), ('R', -1)):
        S = PS.hw(p, f'upperarm01.{s}'); a = (PS.hw(p, f'lowerarm01.{s}') - S).length + (PS.hw(p, f'wrist.{s}') - PS.hw(p, f'lowerarm01.{s}')).length
        T = S + up * 0.9 * a + l * sg * 0.12 - f * 0.04
        PS.two_bone(p, f'upperarm01.{s}', f'lowerarm01.{s}', f'wrist.{s}', T, S + l * sg * 0.5 + f * 0.1)
    bpy.context.view_layer.update()
def update(self, t):
    r = _upd(self, t); bpy.context.view_layer.update(); shot = self.ep.shot_at(t)
    for ra in self.actors.values():
        G = getattr(ra.p, 'hg', None)
        if G is None or ra.a not in shot.cast or shot.name in OUT: continue
        if shot.name.endswith('_raise'): raise_arms(ra.p)
        rig = G.rig
        OUT[shot.name] = dict(slot=rig.name, rig_world=[list(r_) for r_ in rig.matrix_world],
                              bones={pb.name: [list(r_) for r_ in pb.matrix] for pb in rig.pose.bones},
                              rep=getattr(ra.p, '_rb_rep', None) and str(ra.p._rb_rep)[:300])
        print('Saved-rec', shot.name, len(OUT[shot.name]['bones']), flush=True)
    json.dump(OUT, open('/tmp/cf/poses.json', 'w'))
    return r
kwrun.Runtime.update = update
ep.run()
