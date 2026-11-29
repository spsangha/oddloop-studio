"""Kinda Wild Films - NON-BODY PROP TEST (never published): tape measure + edge block on the studio bench.  ep.dev = True."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
ep = KW.Episode('ep_proptest', voice_lines=["Prop test."], duration=4.1)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')   # sets need a reference person (hidden)
I = KW.fx.item; TZ = 0.9
tbl = I('bench', (63.0, 0.0, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
blk = I('block', (62.75, 0.0, TZ), size=(0.4, 0.09, 0.02))
tp = I('tape', (62.856, 0.0, TZ + 0.02), ext=0.25, blade_z=0.006,
       keys=[(0.0, {'slide': -1.0}), (1.6, {'slide': -1.0}), (2.2, {'slide': 1.0}), (3.2, {'slide': 1.0}), (3.6, {'slide': -1.0})])
P = [tbl, blk, tp]
END = (63.15, 0.0, TZ + 0.026)
ep.shot(0.0, 'wide', set='studio', fx=P, cam=KW.cam.at((62.95, -0.55, TZ + 0.25), (62.98, 0.0, TZ + 0.03), lens=45))
ep.shot(1.4, 'hook', set='studio', fx=P, cam=KW.cam.at((63.21, -0.16, TZ + 0.07), END, lens=60))
ep.shot(2.8, 'rivet', set='studio', fx=P, cam=KW.cam.at((63.14, -0.05, TZ + 0.12), (63.137, 0.0, TZ + 0.028), lens=70))
ep.run()
