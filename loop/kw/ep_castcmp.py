"""Kinda Wild Films - cast v1.2 vs v1.3 comparison stills (NEVER published).  Ben + Maya: standing, seated, face close-up.
Render once per cast tag (render_kw cast=v1.2 / cast=v1.3, heads=humgen, only=<frames from --tiles>), same frames.

    python3 ep_castcmp.py --tiles        tile -> frame map (json)
"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW

SHOT = 0.75
ep = KW.Episode('ep_castcmp', voice_lines=["Cast comparison."], duration=2 * 6 * SHOT + 0.1)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
ep.dev = True     # never published: no publish checks


def tiles(p):
    return [
        ('S1', 'standing front', 'street', KW.pose('stand', at='stand', face='calm'), KW.cam.wide(p, side=0, push=0.0)),
        ('S2', 'standing three-quarter', 'street', KW.pose('stand', at='stand', face='calm'), KW.cam.medium(p, side=35, push=0.0)),
        ('S3', 'seated at the desk', 'room', KW.pose('sit', at='desk', face='calm'), KW.cam.medium(p, side=25, push=0.0)),
        ('S4', 'face close-up front', 'room', KW.pose('stand', at='stand', face='calm'), KW.cam.face(p, side=0, push=0.0)),
        ('S5', 'face close-up three-quarter', 'room', KW.pose('stand', at='stand', face='smile'), KW.cam.face(p, side=35, push=0.0)),
    ]


MAP = []
t = 0.0
for p in (ben, maya):
    for tid, label, set_, pose_, cam_ in tiles(p):
        name = f'{p.name}_{tid}'
        ep.shot(round(t, 3), name, set=set_, cast={p: pose_}, cam=cam_)
        MAP.append(dict(tile=tid, who=p.name, label=label, shot=name, frame=int(round((t + SHOT / 2) * KW.FPS))))
        t += SHOT

for p in (ben, maya):     # S6 after both (S1-S5 frames unchanged): seated on the street bench (KW_REAL body bench check)
    name = f'{p.name}_S6'
    ep.shot(round(t, 3), name, set='street', cast={p: KW.pose('sit', at='bench', face='calm')}, cam=KW.cam.wide(p, side=25, push=0.0))
    MAP.append(dict(tile='S6', who=p.name, label='seated on the street bench', shot=name, frame=int(round((t + SHOT / 2) * KW.FPS))))
    t += SHOT

if __name__ == '__main__' and '--tiles' in sys.argv:
    print(json.dumps(MAP)); sys.exit(0)
ep.run()
