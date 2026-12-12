"""blender -b --factory-startup --python check_loop.py -- [subjects...]
Seamless-loop proof without rendering: for every subject compare the multiset of
(object kind, world position, rotation) at frame 1 and frame NF+1 (copies may swap places)."""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini as K, subjects as S
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bad = 0
SYM = {'A_turntable': 3, 'lazy_susan': 3}   # 3-fold symmetric dim sum turntable
for s in (argv or S.ORDER):
    K.reset(); getattr(S, 'build_' + s)()
    sc = bpy.context.scene
    def snap(f):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); out = []
        for ob in sc.objects:
            e = ob.evaluated_get(dg); m = e.matrix_world
            kind = ob.instance_collection.name if ob.instance_collection else (ob.data.name if ob.data else ob.name)
            rz = SYM.get(kind)
            if rz:
                import math
                eu = m.to_euler(); eu.z = round(eu.z % (2 * math.pi / rz), 2) % round(2 * math.pi / rz, 2)
                out.append((kind, tuple(round(v, 2) for v in m.translation), (round(eu.x, 2), round(eu.y, 2), eu.z))); continue
            out.append((kind, tuple(round(v, 2) for v in m.translation), tuple(round(v, 2) for v in m.to_euler())))
        return sorted(out)
    a, b = snap(1), snap(K.NF + 1)
    bs = set(b)
    def near(x):
        if x in bs:
            return True
        return any(y[0] == x[0] and max(abs(p - q) for p, q in zip(x[1] + x[2], y[1] + y[2])) < 0.06 for y in b)
    diff = [x for x in a if not near(x)]   # tolerance 6 cm / 0.06 rad (float rounding on long paths)
    mv = sum(1 for x, y in zip(snap(1), snap(K.NF // 2)) if x != y)
    print('LOOPCHECK %-20s %s  (%d objects, %d differ, %d move mid-loop)' % (s, 'SEAMLESS' if not diff else 'BROKEN', len(a), len(diff), mv), flush=True)
    if diff:
        bad += 1; print('   e.g.', diff[:3])
print('LOOPCHECK_RESULT', 'PASS' if not bad else 'FAIL %d' % bad)
