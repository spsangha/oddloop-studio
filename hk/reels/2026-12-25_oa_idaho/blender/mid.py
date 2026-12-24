
# =============== ODD ATLAS: Idaho panhandle ===============
import json, os
HERE = os.path.dirname(os.path.abspath([a for a in sys.argv if a.endswith('scene.py')][0]))
G = json.load(open(HERE + '/geo.json')); TM = json.load(open(HERE + '/times.json')); L = TM['L']
def wt(word, after=0.0): return next(b for a, b, c in TM['words'] if a.lower().strip('.,') == word and b >= after - .01)
fr = lambda t: int(round(t * 15))
END = 663
B = dict(a=0, s=fr(L[1]), g=fr(L[2]), m=fr(L[3]), h=fr(L[4]), k=fr(wt('smaller', L[4]) - .45), mi=fr(L[5]), e=fr(L[6]), c=fr(wt('went', L[6]) - .1), n=fr(L[7]), v=fr(L[8]), q=fr(L[9]), o=fr(wt('and', L[9]) - .05), d=fr(L[10]), z=fr(L[11]), f=fr(L[12]))
print('BEATS', B)
sky(0, *DAY)
sky(B['h'], *GOLDEN); sky(B['k'], *DAY); sky(B['o'], *GOLDEN); sky(B['d'], *SUNSET); sky(B['z'], *DAY)
AMB = toon('amb', hx('e9a93a')); MTB = toon('mtb', hx('5f97a8')); WYR = toon('wyr', hx('cf8068')); TXR = toon('txr', hx('c4513f')); CAN = toon('can', hx('c3cbb8'))
SEAM = toon('seam', hx('86b0c2'), mottle=.12); PAPERS = [toon('p%d' % i, hx(c)) for i, c in enumerate(('e2d6b6', 'd6c7a2', 'e8dfc6', 'cfc6a8'))]
SNOW = toon('snow', hx('f3f3ee')); ROCK = toon('rock', hx('8f8a86')); ROCKB = toon('rockb', hx('7c8478')); PINE = toon('pine', hx('3f6b52')); WOOD = toon('wood', hx('9a6c48')); WOODD = toon('woodd', hx('70492f')); PLANK = toon('plank', hx('b98a5e'))
COAT = [hx('34343f'), hx('4b3a30'), hx('2f4858'), hx('54503f'), hx('5a3038')]; PANT = [hx('2c2c33'), hx('4b4038'), hx('5a6472')]
def onoff(obs, spans):
    for ob in obs:
        ob.hide_render = True; ob.keyframe_insert('hide_render', frame=-1)
        for a, b in spans:
            ob.hide_render = False; ob.keyframe_insert('hide_render', frame=a); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=b)
def fam(root): return [root] + list(root.children_recursive)
def ease(ob, path, idx, keys):
    for f, v in keys:
        if idx is None: setattr(ob, path, v); ob.keyframe_insert(path, frame=f)
        else: getattr(ob, path)[idx] = v; ob.keyframe_insert(path, index=idx, frame=f)
def slab(nm, polys, z0, z1, mat, side=None, org=(0, 0), rotz=0):
    me = bpy.data.meshes.new(nm); bm = bmesh.new()
    for p in polys:
        ar = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
        q = p if ar > 0 else p[::-1]
        q = [(x - org[0], y - org[1]) for x, y in q]; q = [(x * math.cos(rotz) - y * math.sin(rotz), x * math.sin(rotz) + y * math.cos(rotz)) for x, y in q]
        t = [bm.verts.new((x, y, z1)) for x, y in q]; b = [bm.verts.new((x, y, z0)) for x, y in q]
        bm.faces.new(t); n = len(q)
        for i in range(n): f_ = bm.faces.new((b[i], b[(i + 1) % n], t[(i + 1) % n], t[i])); f_.material_index = 1
    bm.to_mesh(me); bm.free(); me.materials.append(mat); me.materials.append(side or mat)
    ob = bpy.data.objects.new(nm, me); ob.location = (org[0], org[1], 0); INK.objects.link(ob); return ob
def ribbon(nm, pts, z, r, mat, grow=None):
    cu = bpy.data.curves.new(nm, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 1; s = cu.splines.new('POLY'); s.points.add(len(pts) - 1)
    for i, p in enumerate(pts): s.points[i].co = (p[0], p[1], z, 1)
    cu.materials.append(mat); ob = bpy.data.objects.new(nm, cu); INK.objects.link(ob)
    if grow: cu.bevel_factor_end = 0; cu.keyframe_insert('bevel_factor_end', frame=grow[0]); cu.bevel_factor_end = 1; cu.keyframe_insert('bevel_factor_end', frame=grow[1])
    return ob
def peak(nm, x, y, z, r, h, parent=None, seg=6, rock=ROCK, a=0):
    b = prim('cone', nm, (x, y, z + h / 2), (r, r, h / 2), rock, seg=seg, rot=(0, 0, a), parent=parent); c = prim('cone', nm + 's', (x, y, z + h * .81), (r * .42, r * .42, h * .21), SNOW, seg=seg, rot=(0, 0, a), parent=parent)
    for o in (b, c):
        for p_ in o.data.polygons: p_.use_smooth = False
    return b
def along(pts, step):
    out = [pts[0]]; acc = 0
    for a, b in zip(pts, pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1]); acc += d
        if acc >= step: out.append(b); acc = 0
    return out
def tophat(nm, brim=True):
    h = bpy.data.objects[nm + '_hd']; m = toon('hatk', hx('2a2830')); prim('cyl', nm + '_h1', (0, -.01, .19), (.15, .16, .012), m, parent=h, seg=14); prim('cyl', nm + '_h2', (0, -.01, .28), (.098, .105, .1), m, parent=h, seg=14)
def widehat(nm, c='8a6a48'):
    h = bpy.data.objects[nm + '_hd']; m = toon('hat' + c, hx(c)); prim('cyl', nm + '_h1', (0, -.01, .18), (.2, .21, .014), m, parent=h, seg=14); prim('frustum', nm + '_h2', (0, -.01, .24), (.105, .11, .06), m, parent=h, seg=14)
def beard(nm, c='4a3a30'):
    h = bpy.data.objects[nm + '_hd']; prim('sph', nm + '_bd', (0, .055, .035), (.066, .055, .07), toon('bd' + c, hx(c)), parent=h, seg=10)
def gent(nm, x, y, rz, i=0, hat='', **k):
    p = still(nm, x, y, rz, seed=i + 900, cloth=k.pop('cloth', COAT[i % 5]), pants=PANT[i % 3], hair='short', top='shirt', bag='', face=True, **k); prim('box', nm + '_tie', (0, .112, 1.33), (.045, .012, .02), toon('tie', hx('c8443a')), parent=p)
    if i % 2 == 0: beard(nm, ('4a3a30', '8a8078', '2f2a2a')[i % 3])
    if hat == 'top': tophat(nm)
    if hat == 'wide': widehat(nm)
    return p
def vote(nm, side, f0, ph):
    s = bpy.data.objects[f'{nm}_sh{side}']; e = bpy.data.objects[f'{nm}_el{side}']; e.animation_data_clear(); s.animation_data_clear(); e.rotation_euler = (.15, 0, 0); s.rotation_euler = (0, 0, 0)
    drv(s, 'rotation_euler', 0, f'0.1+2.75*min(1,max(0,(frame-{f0})/7))+0.06*sin(frame*0.4+{ph})')
def edgerton(nm, x, y, rz, walk=None):
    kw = dict(cloth=hx('8f2f3a'), pants=hx('2c2c33'), hair='short', top='shirt', bag='', face=True)
    p = walkto(nm, *walk, seed=5, **kw) if walk else still(nm, x, y, rz, seed=5, **kw)
    beard(nm, '3a2c26'); tophat(nm); return p
def rolled(nm):
    el = bpy.data.objects[nm + '_el1']; prim('cyl', nm + '_map', (0, .03, -.3), (.05, .05, .36), CREAM, rot=(math.pi / 2, 0, 0), parent=el, seg=10); prim('cyl', nm + '_mapb', (0, .03, -.3), (.056, .056, .05), RED, rot=(math.pi / 2, 0, 0), parent=el, seg=10)
# =============== the map (1 unit = 18.5 km, equal-area) ===============
prim('plane', 'sea', (40, -20, -.6), (420, 420, 1), SEAM, coll=GROUND)
slab('canada', G['CA'], -.6, .1, CAN)
i = 0
for k_, v in G.items():
    if k_.startswith('s_'): slab(k_, v, -.6, .1 + .02 * (i % 3), PAPERS[(i * 3) % 4] if k_ not in ('s_Montana',) else PAPERS[0], toon('pside', hx('b7a884'))); i += 1
AMBD = toon('ambd', hx('b97a26'))
ida = slab('idaho', G['ID'], 0, 1.3, AMB, AMBD)
def person_on(nm, x, y, z, rz, sd, c):
    p = still(nm, x, y, rz, seed=sd, cloth=hx(c), pants=hx('34374a'), hair=('cap', 'long')[sd % 2], top='jacket', bag='', face=True); p.location.z = z; return p
TP = toon('tape', hx('f7e06a'), mottle=0); TK = toon('tick', hx('2a2430'), mottle=0)
def tape(nm, a, b, z, w, grow=None, n=9):
    r = empty(nm, (a[0], a[1], z)); L_ = b[0] - a[0]; prim('box', nm + 'b', (L_ / 2, 0, 0), (L_ / 2, .03 * w / .16, w), TP, parent=r)
    for i in range(1, n): prim('box', f'{nm}t{i}', (L_ * i / n, -.035 * w / .16, w * .35), (.02 * w / .16, .01, w * (.6 if i % 3 == 0 else .35)), TK, parent=r)
    if grow: ease(r, 'scale', 0, [(grow[0], .02), (grow[1], 1)])
    return r
a_, b_ = G['TAPE']; TY = a_[1] - .9; TZ = 1.3
t1 = tape('tp1', (a_[0] + .42, TY), (b_[0] - .3, TY), TZ + 1.06, .16)
p1 = person_on('surW', a_[0] + .12, TY, TZ, -math.pi / 2, 4, 'c8443a'); p2 = person_on('surE', b_[0] + .02, TY, TZ, math.pi / 2, 7, '3f6fa8')
for n_ in ('surW', 'surE'):
    for s_ in (-1, 1): reach(n_, s_, .95, .45)
c_, d_ = G['TAPE2']; t2 = tape('tp2', c_, d_, 2.2, .75, (B['s'] - 2, B['s'] + 16), n=18)
onoff(fam(t2), [(B['s'] - 2, B['g'])])
onoff([o for r in (t1, p1, p2) for o in fam(r)], [(0, B['g']), (B['f'], END + 1)])
# pines on Idaho, small life
rr = random.Random(3)
from mathutils.geometry import intersect_point_tri_2d
def inside(p, poly):
    c = False; j = len(poly) - 1
    for i in range(len(poly)):
        if (poly[i][1] > p[1]) != (poly[j][1] > p[1]) and p[0] < (poly[j][0] - poly[i][0]) * (p[1] - poly[i][1]) / (poly[j][1] - poly[i][1]) + poly[i][0]: c = not c
        j = i
    return c
IDP = G['ID'][0]; pn = []
for i in range(400):
    x, y = rr.uniform(-13, 12), rr.uniform(-17, 19.0)
    if inside((x, y), IDP) and all(inside((x + u, y + v), IDP) for u, v in ((.7, 0), (-.7, 0), (0, .7), (0, -.7))) and all(math.hypot(x - a, y - b) > 1.7 for a, b in pn) and (y > -6 or rr.random() < .25): pn.append((x, y))
pines = []
for i, (x, y) in enumerate(pn[:70]):
    s = rr.uniform(.55, .85); pines.append(prim('cone', f'pi{i}', (x, y, 1.3 + s * .9), (s * .5, s * .5, s * .9), PINE, seg=7))
G63 = B['g']; onoff(pines + [ida], [(0, G63), (B['n'], B['v']), (B['f'], END + 1)])
# 1863 giant + Texas
gi = slab('giant', G['G63'], 0, 2.6, AMB, AMBD); onoff([gi], [(B['g'], B['h'])]); ease(gi, 'scale', 2, [(B['g'], .4), (B['g'] + 9, 1.12), (B['g'] + 13, 1)])
tx = slab('texas', G['TX'], 0, 2.6, TXR, toon('txd', hx('8f3428')), org=(71, -80), rotz=math.radians(9)); tx.location = (71, -80, 0)
fT = fr(wt('was', L[2])); ease(tx, 'location', 0, [(fT - 6, 100), (fT + 10, 17)]); ease(tx, 'location', 1, [(fT - 6, -80), (fT + 10, -60)]); ease(tx, 'location', 2, [(fT - 6, 0), (fT + 2, 6), (fT + 10, .3)])
onoff([tx], [(B['g'], B['m'])])
mr_ = slab('mtrise', G['MT'], 0, 1, MTB, toon('mtd', hx('3f6f80'))); wr_ = slab('wyrise', G['WY63'], 0, 1, WYR, toon('wyd', hx('9a5544')))
fM, fW = fr(wt('montana', L[3])) - 4, fr(wt('almost', L[3])) - 2
ease(mr_, 'scale', 2, [(fM, 2.5), (fM + 8, 4.0)]); ease(wr_, 'scale', 2, [(fW, 2.5), (fW + 8, 4.0)]); onoff([mr_], [(fM, B['h'])]); onoff([wr_], [(fW, B['h'])])
# the line Idaho asked for
ask = slab('ask', G['ASK'], 0, 1.8, AMB, AMBD); onoff([ask], [(B['k'], B['e'])]); mt3 = slab('mt3', G['EMT'], 0, .7, MTB, toon('mtd', hx('3f6f80'))); onoff([mt3], [(B['k'], B['e'])])
DV = along(G['DIV'], 1.45); fR = fr(wt('rocky', L[4])) - 6; dvo = []
for i, (x, y) in enumerate(DV):
    r_ = random.Random(i).uniform(.8, 1.15); q = peak(f'dv{i}', x, y, 0, 1.15 * r_, 1.9 * r_ + 1.8, a=i); dvo += [q, bpy.data.objects[f'dv{i}s']]
    f0 = B['k'] - 1 + int(max(0, fR - B['k']) * .3 + i * .5)
    for o in dvo[-2:]:
        z1 = o.location.z; ease(o, 'location', 2, [(f0, z1 - 5), (f0 + 7, z1)])
onoff(dvo, [(B['k'], B['e'])])
mx, my = G['MIS']; pin = empty('pin', (mx, my, 1.8)); prim('cyl', 'pinr', (0, 0, 1.3), (.09, .09, 1.3), DARK, parent=pin, seg=8); prim('sph', 'pinb', (0, 0, 2.9), (.62, .62, .62), RED, parent=pin, seg=14)
fP = fr(wt('missoula')) - 6; ease(pin, 'location', 2, [(fP, 9), (fP + 6, 1.7), (fP + 8, 2.1), (fP + 10, 1.8)]); onoff(fam(pin), [(fP, B['e'])])
# Edgerton's line
mtn = slab('mtn', G['MT'], 0, 1.3, MTB, toon('mtd', hx('3f6f80'))); onoff([mtn], [(B['n'], B['v'])]); ease(mtn, 'scale', 2, [(B['n'], .5), (fr(wt('montana', L[7])) - 8, .5), (fr(wt('montana', L[7])), 1.15), (fr(wt('montana', L[7])) + 4, 1)])
BP = [p[:2] for p in G['BIT'] if 45.4 < p[2] < 48.1]; fB = fr(wt('border', L[7])); BM = along(BP, 1.35); bto = []
line = ribbon('bline', [p[:2] for p in G['BIT']][::3], 1.45, .2, REDT, (fB - 2, fB + 24)); onoff([line], [(fB - 2, B['v'])])
fBt = fr(wt('bitterroot')) - 22
for i, (x, y) in enumerate(BM):
    r_ = random.Random(50 + i).uniform(.8, 1.1); peak(f'bt{i}', x - .5, y - .3, 0, 1.0 * r_, 1.6 * r_ + 1.4, a=i)
    for o in (bpy.data.objects[f'bt{i}'], bpy.data.objects[f'bt{i}s']):
        bto.append(o); z1 = o.location.z; f0 = fBt + i // 2; ease(o, 'location', 2, [(f0, z1 - 5), (f0 + 7, z1)])
onoff(bto, [(B['n'], B['v'])])
# the valleys leave
val = slab('valleys', G['WMT'], 0, 1.3, AMB, AMBD); fV = fr(wt('took', L[12])); ease(val, 'location', 2, [(fV, 0), (fV + 5, 2.6), (fV + 18, 2.2)]); ease(val, 'location', 0, [(fV + 3, 0), (fV + 20, 24)])
ease(val, 'location', 0, [(-3, .3), (3, 3.2), (9, 12), (16, 34), (B['f'], 0)]); ease(val, 'location', 2, [(-3, .6), (4, 3.2), (16, 5), (B['f'], 0)]); ease(val, 'rotation_euler', 2, [(-3, 0), (4, -.05), (16, -.5), (B['f'], 0)])   # hook: the lost land tears off at frame 0
onoff([val], [(0, 17), (B['f'], fr(wt('left')))])
CUR = [0, 0, 0]
def path(nm, f0, keys, lens=24):
    c = cam(nm, keys, lens); SHOTS.append((f0, c))
    for ob in (c, bpy.data.objects[nm + '_tgt']):
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
HOOK = ((-4.6, -23.0, 44), (-3.0, 4.6, 0))
CLOSE = ((-9.4, 11.2, 6.6), (-10.1, 19.6, 2.0)); DIVE = tuple(tuple(a + (b - a) * .1 for a, b in zip(p, q)) for p, q in zip(HOOK, CLOSE))
path('A', 0, [(-7, *HOOK), (0, *DIVE), (22, *CLOSE), (B['s'], (-9.9, 11.6, 6.1), (-10.1, 19.6, 2.1))])
shot('As', B['s'], B['g'] - 1, (-.2, -39, 33), (-.2, -8.5, 0), (-.2, -41, 36), (-.2, -7.5, 0))
path('G', B['g'], [(B['g'], (16, -34, 84), (16, -14, 0)), (fT - 8, (16, -32, 80), (16, -13, 0)), (fT + 9, (16, -45, 112), (16, -32, 0)), (B['m'], (16, -44, 109), (16, -32, 0))])
shot('M', B['m'], B['h'] - 1, (15, -50, 66), (15.5, -3, 0), (15, -47, 62), (15.5, -3, 0))
shot('K', B['k'], B['mi'] - 1, (4, -21, 36), (-.5, 5.5, 0), (3, -17, 31), (-1, 6.5, 0))
path('Mi', B['mi'], [(B['mi'], (3, -17, 31), (-1, 6.5, 0)), (B['mi'] + 13, (1.5, -7, 15), (-.6, 8.6, 1.4)), (B['e'], (1.2, -6.4, 14.4), (-.6, 8.6, 1.4))])
path('N', B['n'], [(B['n'], (12, -38, 60), (13, 1, 0)), (fB - 10, (10, -36, 56), (12, 1, 0)), (fB + 16, (1, -20, 31), (-1.5, 6, 0)), (B['v'], (-.5, -16, 26), (-2.5, 6.6, 0))])
path('F', B['f'], [(B['f'], (-3, -24, 47), (-1, 4.6, 0)), (fV + 14, (-4, -24, 46), (-3, 4.8, 0)), (END - 9, *HOOK), (END, *DIVE)])
# =============== hall: Idaho lawmakers, Lewiston ===============
def flag(nm, x, y, z, w=2.4, p=None):
    h = w * .6; r = empty(nm, (x, y, z)); 
    boxes_obj(nm + 's', [(0, 0, h / 2 - h / 13 * (i + .5), w, .04, h / 13, i % 2) for i in range(13)] + [(-w * .29, -.02, h * .23, w * .42, .05, h * .54, 2)], [RED, WHITE, NAVY]).parent = r
    for i in range(12): prim('sph', f'{nm}st{i}', (-w * .45 + (i % 4) * w * .105, -.055, h * .42 - (i // 4) * h * .18), (.035, .01, .035), WHITE, coll=NOINK, parent=r, seg=6)
    return r
def wallmap(nm, x, y, z, s, key, p=None):
    r = empty(nm, (x, y, z)); prim('box', nm + 'b', (0, 0, 0), (2.1, .05, 1.7), CREAM, parent=r); boxes_obj(nm + 'f', [(0, 0, 1.75, 4.4, .16, .12, 0), (0, 0, -1.75, 4.4, .16, .12, 0), (-2.15, 0, 0, .12, .16, 3.6, 0), (2.15, 0, 0, .12, .16, 3.6, 0)], [WOODD]).parent = r
    for k_, m in key:
        o = slab(nm + k_, G[k_], 0, 1, m); o.parent = r; o.rotation_euler = (math.pi / 2, 0, 0); o.scale = (s, s, .04); o.location = (-15 * s, -.05, 0)
    return r
H_, b0 = begin('HALL', (1000, 0, 0))
prim('plane', 'hfl', (0, 0, 0), (9, 12, 1), PLANK, coll=GROUND)
boxes_obj('hw', [(0, 6, 3, 16, .3, 6, 0), (-6, 0, 3, .3, 14, 6, 0), (6, 0, 3, .3, 14, 6, 0)] + [(0, 5.8, .3 + i * .5, 12, .06, .05, 1) for i in range(12)] + [(-5.8, 0, .3 + i * .5, .06, 14, .05, 1) for i in range(12)] + [(5.8, 0, .3 + i * .5, .06, 14, .05, 1) for i in range(12)] + [(0, -4 + i * 3.2, 5.9, 12, .35, .35, 1) for i in range(4)] + [(0, 0, 6.15, 12, 14, .1, 0)], [WOOD, WOODD])
wallmap('hm', 0, 5.6, 3.55, .062, (('G63', AMB),))
for s_ in (-1, 1): boxes_obj(f'hwin{s_}', [(s_ * 4.2, 5.75, 3.4, 1.5, .12, 2.1, 0), (s_ * 4.2, 5.7, 3.4, 1.3, .12, 1.9, 1), (s_ * 4.2, 5.62, 3.4, .08, .1, 1.9, 0), (s_ * 4.2, 5.62, 3.4, 1.3, .1, .08, 0)], [CREAM, glow('winl', hx('ffe2a0'))])
boxes_obj('htb', [(0, 1.0, .86, 5.4, 1.7, .1, 0), (0, 1.0, .45, 4.8, 1.2, .75, 1)] + [(-1.5 + i * 1.1, .8 + .3 * (i % 2), .93, .55, .4, .02, 2) for i in range(4)], [WOOD, WOODD, CREAM])
gent('sp', 0, 4.6, math.pi, 1); reach('sp', 1, 1.3, .3)
for i, x in enumerate((-2.3, -.9, .9, 2.3)): gent(f'hb{i}', x, 2.5, math.pi, i + 2); vote(f'hb{i}', 1, B['h'] + 10 + i * 4, i)
for i, (x, y) in enumerate(((-3.5, 1.6), (-3.7, .2), (3.5, 1.6), (3.7, .2))): gent(f'hs{i}', x, y, -math.pi / 2 if x < 0 else math.pi / 2, i + 6, hat=('', 'top')[i % 2]); vote(f'hs{i}', 1 if x > 0 else -1, B['h'] + 14 + i * 4, i)
for i, x in enumerate((-2.0, 1.9)): gent(f'hf{i}', x, -1.3, 0, i + 11, hat='wide'); vote(f'hf{i}', 1, B['h'] + 18 + i * 5, i)
shot('H', B['h'], B['k'] - 1, (1.0, -6.6, 2.75), (0, 3, 2.5), (.4, -5.2, 2.65), (0, 3.4, 2.65), 24)
setclose(H_, b0)
# =============== snow: Edgerton leaves for Congress ===============
def mountains(nm, y, n, w, h, seed, rock=ROCK):
    r_ = random.Random(seed)
    for i in range(n): peak(f'{nm}{i}', -w / 2 + w * i / (n - 1) + r_.uniform(-2, 2), y + r_.uniform(-5, 5), -.5, h * r_.uniform(.75, 1.05), h * r_.uniform(.9, 1.4), seg=7, a=i, rock=rock)
def fir(nm, x, y, s, snow=True):
    prim('cyl', nm + 't', (x, y, .3 * s), (.12 * s, .12 * s, .35 * s), WOODD, seg=7)
    for j in range(3): prim('cone', f'{nm}c{j}', (x, y, (1.2 + j * .85) * s), ((1.05 - j * .25) * s, (1.05 - j * .25) * s, .75 * s), PINE, seg=9); 
    if snow:
        for j in range(3): prim('cone', f'{nm}w{j}', (x, y, (1.55 + j * .85) * s), ((.6 - j * .14) * s, (.6 - j * .14) * s, .43 * s), SNOW, seg=9)
S_, b0 = begin('SNOW', (1200, 0, 0))
prim('plane', 'sfl', (0, 20, 0), (90, 90, 1), SNOW, coll=GROUND); mountains('smt', 42, 9, 90, 13, 2); mountains('smf', 60, 8, 120, 20, 3, ROCKB)
for i, (x, y, s) in enumerate(((-5, 7, 1.3), (-3.4, 10, 1.1), (4.8, 6.5, 1.4), (6.3, 10, 1.2), (3.2, 13, 1.0), (-8, 12, 1.4), (-1.2, 17, 1.0), (8.6, 13, 1.3), (-11, 15, 1.2))): fir(f'fr{i}', x, y, s)
boxes_obj('cab', [(-2.1, 15, 1.1, 4, 3, 2.2, 0)] + [(-2.1, 13.45, .2 + i * .36, 4.2, .12, .1, 1) for i in range(6)] + [(-2.9, 13.4, .8, .8, .1, 1.6, 1), (-1.2, 13.4, 1.2, .7, .1, .6, 2)], [WOOD, WOODD, BULBM]); mesh('cabr', [(-4.5, 13, 2.1), (.3, 13, 2.1), (.3, 17, 2.1), (-4.5, 17, 2.1), (-4.5, 15, 3.6), (.3, 15, 3.6)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], [SNOW, WOOD], [0, 0, 1, 1])
edgerton('ed', 0, 0, 0, walk=(-1.5, 2.8, .7, -1.0, B['e'], B['c'] + 3)); rolled('ed')
for i in range(9): prim('sph', f'ft{i}', (-1.6 - i * .13 + (.13 if i % 2 else -.13), 3.2 + i * .75, .02), (.09, .16, .012), toon('foot', hx('c5ccd2')), coll=GROUND, seg=8)
for i in range(70):
    r_ = random.Random(i); x, y, z = r_.uniform(-6, 6), r_.uniform(-4, 12), r_.uniform(0, 8); o = prim('sph', f'fl{i}', (x, y, z), (.045,) * 3, glow('flk', (1, 1, 1)), coll=NOINK, seg=6); drv(o, 'location', 2, f'({z:.2f}-0.11*frame)%8'); drv(o, 'location', 0, f'{x:.2f}+0.3*sin(frame*0.1+{i})')
shot('E', B['e'], B['c'] - 1, (1.1, -4.2, 1.6), (-.4, 3, 1.95), (1.0, -3.9, 1.6), (.1, 3, 1.85), 25)
setclose(S_, b0)
# =============== the Capitol, Washington ===============
C_, b0 = begin('CAP', (1500, 0, 0)); MARB = toon('marb', hx('f1ece0')); MARD = toon('mard', hx('cfc8b8'))
prim('plane', 'cfl', (0, 10, 0), (80, 80, 1), toon('lawn', hx('a9b58a')), coll=GROUND); boxes_obj('cpath', [(0, -4, .02, 5, 26, .04, 0)], [toon('cpth', hx('dccfb4'))])
boxes_obj('cb', [(0, 26, 4.5, 14, 9, 9, 0), (-13, 27, 3.8, 13, 8, 7.6, 0), (13, 27, 3.8, 13, 8, 7.6, 0), (0, 21, 9.2, 15, 1.6, .7, 1), (0, 26, 9.6, 15, 10, .5, 1), (-13, 27, 7.8, 13.6, 8.6, .5, 1), (13, 27, 7.8, 13.6, 8.6, .5, 1)] + [(0, 19 - i * .55, 1.7 - i * .21, 10, .6, .22, 1) for i in range(8)] + [(s * (8.4 + j * 2.1), 22.9, 2.4 + 3.0 * k, .9, .1, 1.7, 2) for s in (-1, 1) for j in range(5) for k in range(2)], [MARB, MARD, toon('cwin', hx('7f8fa3'))])
mesh('cped', [(-7.4, 20.2, 9.5), (7.4, 20.2, 9.5), (0, 20.2, 12)], [(0, 1, 2)], [MARB])
for i in range(8): prim('cyl', f'cc{i}', (-6.3 + i * 1.8, 20.6, 5.4), (.42, .42, 3.6), WHITE, seg=12)
prim('cyl', 'cd0', (0, 27, 11.5), (5.2, 5.2, 1.8), MARB, seg=24); prim('cyl', 'cd1', (0, 27, 15), (3.9, 3.9, 2.4), MARD, seg=24)
for i in range(20): a = i * math.pi / 10; prim('cyl', f'cdc{i}', (4.5 * math.cos(a), 27 + 4.5 * math.sin(a), 15), (.24, .24, 2.0), WHITE, seg=8)
prim('cyl', 'cd2', (0, 27, 17.4), (4.9, 4.9, .35), MARB, seg=24); prim('sph', 'cd3', (0, 27, 17.8), (4.3, 4.3, 5.4), MARB, seg=24); prim('cyl', 'cd4', (0, 27, 23.7), (.95, .95, 1.2), WHITE, seg=12); prim('cone', 'cd5', (0, 27, 25.5), (.8, .8, .8), MARD, seg=12); prim('cyl', 'cd6', (0, 27, 26.8), (.2, .2, .8), toon('bronze', hx('6f7a68')), seg=8)
for i, (x, y, s) in enumerate(((-9, 8, 1.3), (9, 8, 1.3), (-13, 13, 1.5), (13, 13, 1.5))): tree_round(f'ct{i}', x, y, s)
edgerton('ec', 0, 0, 0, walk=(-1.0, -2.6, -.35, 1.7, B['c'], B['n'] + 2)); rolled('ec')
for i, (x, y, r_) in enumerate(((2.6, 3, 1.0), (3.3, 3.2, -1.2), (-3.2, 5, .4), (2.2, 9, 2.6), (-2.2, 10, 3.0))): gent(f'cg{i}', x, y, r_, i + 20, hat='top')
shot('C', B['c'], B['n'] - 1, (.9, -8.2, 1.7), (.1, 10, 6.2), (.7, -6.9, 1.7), (.1, 10, 6.4), 21)
setclose(C_, b0)
# =============== Congress votes ===============
V_, b0 = begin('CONG', (1800, 0, 0)); CARP = toon('carp', hx('a8483f')); WALL = toon('vwall', hx('e6d9bb'))
prim('plane', 'vfl', (0, 4, 0), (12, 16, 1), CARP, coll=GROUND)
boxes_obj('vw', [(0, 9, 5, 18, .3, 10, 0), (-7.5, 2, 5, .3, 16, 10, 0), (7.5, 2, 5, .3, 16, 10, 0), (0, 8.8, 5.6, 15, .4, .35, 1), (0, 8.8, .5, 15, .3, 1, 1), (0, 2, 7.6, 15, 16, .2, 0), (0, 8.7, 7.3, 15, .5, .4, 1)], [WALL, WOOD])
for s_ in (-1, 1):
    for x in (2.7, 6.2): prim('cyl', f'vc{s_}{x}', (s_ * x, 8.5, 2.9), (.32, .32, 2.8), WHITE, seg=14)
wallmap('vm', 0, 8.55, 3.45, .062, (('ID', AMB), ('MT', MTB)))
flag('vf1', -4.4, 8.5, 3.6, 2.2); flag('vf2', 4.4, 8.5, 3.6, 2.2)
boxes_obj('vd', [(0, 6.7, .75, 4.2, 1.1, 1.5, 0), (0, 6.6, 1.55, 4.5, 1.4, .12, 1)], [WOOD, WOODD]); sp_ = gent('vs', 0, 7.5, math.pi, 3); sp_.location.z = .55
n_ = 0
for r_, (y, k, st) in enumerate(((3.6, 5, 1.55), (1.4, 5, 1.7), (-.9, 4, 1.9))):
    for j in range(k):
        x = (j - (k - 1) / 2) * st; boxes_obj(f'vdk{r_}{j}', [(x, y + .65, .8, 1.15, .6, .08, 0), (x, y + .75, .4, 1.0, .4, .75, 1), (x + .1, y + .6, .86, .35, .25, .02, 2)], [WOOD, WOODD, CREAM]); gent(f'vg{r_}{j}', x, y, .06 * (j - 2), n_ + 30, cloth=COAT[(r_ * 2 + j) % 5]); vote(f'vg{r_}{j}', 1, B['v'] + 9 + (j * 5 + r_ * 7) % 16, n_); n_ += 1
shot('V', B['v'], B['q'] - 1, (.9, -6.8, 3.5), (0, 5, 2.4), (.4, -5.4, 3.3), (0, 5.4, 2.55), 24)
setclose(V_, b0)
# =============== Governor of Montana ===============
Q_, b0 = begin('GOV', (2100, 0, 0)); GRASS = toon('grass', hx('9fb07a'))
prim('plane', 'gfl', (0, 20, 0), (90, 90, 1), GRASS, coll=GROUND); mountains('gmt', 40, 9, 90, 13, 7); mountains('gmf', 58, 8, 120, 19, 8, ROCKB)
boxes_obj('gst', [(0, 4, .55, 6, 3, 1.1, 0), (0, 4, 1.12, 6.3, 3.3, .1, 1), (-2.9, 5.2, 3.2, .16, .16, 4.2, 1), (2.9, 5.2, 3.2, .16, .16, 4.2, 1)], [WOOD, WOODD])
prim('box', 'gban', (0, 5.1, 4.7), (3.0, .06, .55), NAVY); t = text('gbt', 'MONTANA', (0, 5.02, 4.7), .72, WHITE); t['same_idx'] = 'gban'
for i in range(6): prim('cyl', f'gbn{i}', (-2.5 + i, 2.38, .98), (.5, .03, .5), (RED, WHITE, NAVY)[i % 3], rot=(0, 0, 0), seg=16) if False else mesh(f'gbn{i}', [(-2.5 + i + .5 * math.cos(math.pi + math.pi * k / 10), 2.4, 1.05 + .55 * math.sin(math.pi + math.pi * k / 10)) for k in range(11)], [tuple(range(11))], [(RED, WHITE, NAVY)[i % 3]])
flag('gf', 2.0, 5.0, 2.95, 1.5); e_ = edgerton('eg', -.2, 3.4, math.pi); e_.location.z = 1.17
for s_ in (-1, 1):
    o = bpy.data.objects[f'eg_sh{s_}']; o.animation_data_clear(); drv(o, 'rotation_euler', 0, f'2.5+0.25*sin(frame*0.45+{s_})'); o.rotation_euler = (2.5, s_ * -.35, 0)
for i in range(13):
    x = (-3.3, -2.0, -.8, .7, 1.9, 3.2)[i % 6] + (.5 if i // 6 == 1 else 0); y = .9 - (i // 6) * 1.25
    w_ = i % 4 == 2; q = still(f'gc{i}', x, y, .05 * (i % 3 - 1), seed=70 + i, cloth=(hx('c9826a') if w_ else COAT[i % 5]), hair='bun' if w_ else 'short', bag='', top='shirt', kid=(i % 6 == 5)); 
    if not w_ and i % 6 != 5: (widehat if i % 2 else tophat)(f'gc{i}')
    if i % 3 != 1: vote(f'gc{i}', (1, -1)[i % 2], B['q'] + 4 + i % 5, i)
for i, (x, y, s) in enumerate(((-7, 12, 1.5), (-5, 15, 1.2), (6.5, 12, 1.6), (8.5, 15, 1.3))): fir(f'gfr{i}', x, y, s, False)
shot('Q', B['q'], B['o'] - 1, (.8, -5.6, 2.2), (0, 4, 2.9), (.4, -4.4, 2.2), (0, 4, 2.9), 24)
setclose(Q_, b0)
# =============== Idaho finds out too late (the same hall, evening) ===============
O_, b0 = begin('LATE', (2400, 0, 0))
prim('plane', 'ofl', (0, 0, 0), (9, 12, 1), PLANK, coll=GROUND)
boxes_obj('ow', [(0, 4.5, 3, 16, .3, 6, 0), (-5, 0, 3, .3, 14, 6, 0), (5, 0, 3, .3, 14, 6, 0)] + [(0, 4.3, .3 + i * .5, 12, .06, .05, 1) for i in range(12)] + [(-4.8, 0, .3 + i * .5, .06, 14, .05, 1) for i in range(12)] + [(4.8, 0, .3 + i * .5, .06, 14, .05, 1) for i in range(12)] + [(0, 0, 6.15, 12, 14, .1, 0), (0, 2, 5.9, 12, .35, .35, 1)], [WOOD, WOODD]); wallmap('om', 0, 4.15, 3.5, .062, (('ID', AMB), ('MT', MTB)))
boxes_obj('otb', [(0, .5, .86, 3.0, 1.3, .1, 0), (0, .5, .45, 2.6, .9, .75, 1)], [WOOD, WOODD])
prim('box', 'onp', (0, .3, 1.08), (.5, .015, .26), CREAM, rot=(-.7, 0, 0)); 
for i in range(5): prim('box', f'onl{i}', (0, .27 - .02 + (.13 - i * .065) * .64, 1.09 + (.13 - i * .065) * .77 + .0), (.4, .008, .010 if i else .028), DARK, coll=NOINK, rot=(-.7, 0, 0))
for i, x in enumerate((-1.0, .0, 1.05)):
    gent(f'og{i}', x, 1.65, math.pi, i + 60, hat=('top', '', 'wide')[i]); h = bpy.data.objects[f'og{i}_hd']; h.animation_data_clear(); h.rotation_euler = (.25, 0, 0); 
    for s_ in (-1, 1): reach(f'og{i}', s_, 1.05 if i == 1 else 2.35, .5 if i == 1 else 1.9); 
    if i != 1: drv(bpy.data.objects[f'og{i}'], 'rotation_euler', 1, f'0.07*sin(frame*0.8+{i})')
shot('O', B['o'], B['d'] - 1, (.7, -3.6, 2.0), (0, 2.4, 2.15), (.3, -2.7, 1.95), (0, 2.4, 2.1), 24)
setclose(O_, b0)
# =============== the legend, and the real survey ===============
def tripod(nm, x, y):
    for i in range(3): a = i * 2.09 + .5; rod(f'{nm}l{i}', (x + .45 * math.cos(a), y + .45 * math.sin(a), 0), (x, y, 1.25), .03, WOOD, seg=6)
    prim('cyl', nm + 'h', (x, y, 1.3), (.13, .13, .06), GOLD, seg=12); prim('cyl', nm + 's', (x, y, 1.45), (.06, .06, .26), GOLD, rot=(math.pi / 2, 0, .2), seg=10)
D_, b0 = begin('DRK', (2700, 0, 0))
prim('plane', 'dfl', (0, 20, 0), (90, 90, 1), GRASS, coll=GROUND); mountains('dmt', 34, 9, 80, 12, 11); mountains('dmf', 52, 8, 120, 19, 12, ROCKB)
tripod('dt', -.2, 1.0)
for i, (x, y, r_) in enumerate(((-1.35, 1.2, 2.6), (1.0, 1.3, 3.5), (2.1, 2.6, 3.0))):
    gent(f'dg{i}', x, y, r_, i + 80, hat='wide'); drv(bpy.data.objects[f'dg{i}'], 'rotation_euler', 1, f'0.2*sin(frame*0.33+{i * 1.7})'); reach(f'dg{i}', 1, 1.9, 1.3); el = bpy.data.objects[f'dg{i}_el1']
    prim('cyl', f'dbo{i}', (0, .06, -.36), (.05, .05, .13), toon('bot', hx('5a7f4a')), rot=(1.2, 0, 0), parent=el, seg=10); prim('cyl', f'dbn{i}', (0, -.1, -.3), (.02, .02, .07), toon('bot', hx('5a7f4a')), rot=(1.2, 0, 0), parent=el, seg=8)
ribbon('drl', [(-3 + i * .5 + .5 * math.sin(i * 1.3), -.6 + .55 * math.sin(i * .9)) for i in range(14)], .05, .05, REDT)
for i, (x, y, s) in enumerate(((-6, 9, 1.5), (-4.2, 12, 1.2), (5.5, 9, 1.6), (7.4, 12, 1.3))): fir(f'dfr{i}', x, y, s, False)
shot('D', B['d'], B['z'] - 1, (.6, -4.9, 1.7), (.2, 3, 2.1), (.3, -4.2, 1.65), (.2, 3, 2.1), 25)
setclose(D_, b0)
Z_, b0 = begin('SUR', (3000, 0, 0))
prim('plane', 'zfl', (0, 20, 0), (90, 90, 1), GRASS, coll=GROUND); mountains('zmt', 30, 8, 70, 12, 21); mountains('zmf', 48, 8, 110, 20, 22, ROCKB)
tripod('zt', -1.2, 0); z0_ = gent('zg', -1.25, -.75, -.1, 91, hat='wide'); reach('zg', 1, 1.1, .8)
for i in range(6): y = 2.5 + i * 3; prim('box', f'zp{i}', (.55 + i * .12, y, .55), (.13, .13, .55), WHITE); prim('box', f'zpc{i}', (.55 + i * .12, y, 1.13), (.16, .16, .06), RED)
q = gent('zr', 1.5, 2.6, math.pi, 92, hat='wide'); prim('box', 'zrod', (1.12, 2.45, 1.3), (.05, .03, 1.3), WHITE); boxes_obj('zrt', [(1.12, 2.41, .2 + i * .4, .1, .02, .2, 0) for i in range(6)], [RED]); reach('zr', -1, 1.0, .5)
for i, (x, y, s) in enumerate(((-5.5, 8, 1.5), (-4, 11, 1.2), (5.4, 8, 1.6), (6.6, 12, 1.3))): fir(f'zfr{i}', x, y, s, False)
shot('Z', B['z'], B['f'] - 1, (.9, -5.2, 2.0), (0, 4, 1.9), (.5, -4.5, 1.95), (0, 4, 1.95), 24)
setclose(Z_, b0)

for o_ in [o for o in bpy.data.objects if o.name.endswith('_shd')]: bpy.data.objects.remove(o_)
