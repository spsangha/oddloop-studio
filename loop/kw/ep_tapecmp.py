"""Kinda Wild Films - TAPE CASE COMPARISON (never published): our tape (left) vs Poly Haven measuring_tape_01 CC0 (right). ep.dev = True."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
ep = KW.Episode('ep_tapecmp', voice_lines=["Prop test."], duration=2.0)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
I = KW.fx.item; TZ = 0.9
tbl = I('bench', (63.0, 0.0, 0.0), style='table', top=(1.2, 0.7), h=TZ, soft=True, wood=(0.27, 0.155, 0.075))
ours = I('tape', (62.90, -0.06, TZ), ext=0.05, blade_z=0.006)
ph_a = I('tape_case_ph', (63.02, -0.06, TZ), rz=0.0)
ph_b = I('tape_case_ph', (63.12, -0.06, TZ), rz=90.0)
P = [tbl, ours, ph_a, ph_b]
C1 = ((63.01, -0.50, TZ + 0.16), (63.01, -0.06, TZ + 0.035), 50.0)
C2 = ((63.30, -0.30, TZ + 0.20), (63.01, -0.06, TZ + 0.035), 50.0)
ep.shot(0.0, 'path', set='studio', fx=P, cam=KW.cam.path([(0.0, *C1), (0.9, *C1), (1.1, *C2), (2.0, *C2)], fstop=11.0))
ep.run()
