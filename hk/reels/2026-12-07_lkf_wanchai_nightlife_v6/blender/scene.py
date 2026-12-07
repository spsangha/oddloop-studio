# LKF + Wan Chai nightlife - moving sketchbook (Temple Street method), HK Unlocked, Blender 4.2
# run: blender -b -y --factory-startup -P scene.py -- <out.blend>
# Sets (shape from Wikimedia Commons reference photos, see ../assets.md):
#   A  x ~ 0    Lan Kwai Fong: D'Aguilar St crossing at the foot, the steep lane rising up, street name plate on the corner,
#               curved corner block, open bar fronts with awnings, high tables, bulb strings, red lanterns, crowd on the slope
#   B  x ~ 80   Lockhart Road, Wan Chai: wide road, tenements with projecting painted signboards, pub fronts, Exit A1,
#               yellow box junction, red taxis; a pub room (x ~ 106) for the pint + clock to 9pm
#   C  x ~ 160  Hennessy Road: tram tracks, overhead wires, green double-deck tram pulling in
# plate frames: 0-365 = 0-12.17 s, 366-556 = 14.67-21.0 s (the map beat covers 12.17-14.67 s)
import os, sys, math, random
GX0, GX1, GY0, GY1, GRES = -32.0, 196.0, -34.0, 132.0, 0.12
K, YT = 0.2, 72.0                          # LKF lane: rises 20 cm per metre from y 0 to y 72 (about 11 degrees)
SLOPE = (K, 0.0, YT, -30.0, 30.0)
SKY = ((0.30, 0.33, 0.54, 1), (0.13, 0.16, 0.34, 1), (0.035, 0.045, 0.11, 1))     # ink-blue dusk
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P') + 1]))
exec(open(os.path.join(HERE, 'hkset.py')).read())
sc.frame_end = 556
R = random.Random(12)

def zf(y): return K * min(max(y, 0.0), YT)
def zf_expr(Y): return f'{K}*min(max({Y},0),{YT})'

# ============================ A: LAN KWAI FONG ============================
street('lkf', 0.0, -4.0, 80.0, 6.0, 1.3, zf=zf)
boxes_obj('dag_x', [(0, -7.5, -0.05, 64, 7.0, 0.1, 0)], [ground_mat('road', ROAD_C, slab=(1.2, 0.6), mortar=0.80)], coll=GROUND)
boxes_obj('dag_xw', [(-18, -2.6, 0.06, 28.8, 2.8, 0.12, 0), (18, -2.6, 0.06, 28.8, 2.8, 0.12, 0), (0, -12.3, 0.06, 64, 2.6, 0.12, 0)],
          [ground_mat('walk', WALK_C, slab=(0.4, 0.4), mortar=0.70)], coll=GROUND)
boxes_obj('dag_marks', [(-6 + i * 4.0, -7.5, 0.012, 2.0, 0.14, 0.02, 0) for i in range(4)] + [(0, -10.6, 0.012, 64, 0.12, 0.02, 1), (0, -10.85, 0.012, 64, 0.12, 0.02, 1)],
          [toon('zebra', (0.93, 0.91, 0.86)), toon('yline', hx('e8b64a'))])
LKF_WORDS = ['酒吧', '蘭桂坊', '餐廳', '夜店', '酒館']
BAR_NAMES = ['TAPAS BAR', 'CRAFT BEER', 'COCKTAILS', 'PIZZA & BAR', 'WINE BAR', 'SPORTS BAR', 'IZAKAYA', 'TACOS']
CHINA_Y = 22.0
before = set(o.name for o in bpy.data.objects)
y = -1.3; k = 0
while y < 74:                         # west side of the lane (side -1)
    ln = R.uniform(5.5, 8.0)
    zb = zf(y + ln / 2) - 0.4
    pre = set(o.name for o in bpy.data.objects)
    building2(-1, y, ln, R.randint(5, 8), seed=500 + k, xc=0.0, xin=4.3, words=LKF_WORDS, board_p=0.55)
    if y <= CHINA_Y < y + ln:
        bar_front(f'lbar{k}', -1, y + 0.3, ln - 0.6, xc=0.0, xin=4.3, sign='THE CHINA BAR', awn=hx('a8352d'), seed=7, counter=True, sign_size=0.5,
                  clock=(9, 57.0, 60.0, 441, 500))
        CHINA = (y + 0.3, ln - 0.6, zb)
    else:
        bar_front(f'lbar{k}', -1, y + 0.3, ln - 0.6, xc=0.0, xin=4.3, sign=BAR_NAMES[k % len(BAR_NAMES)], seed=20 + k)
    lift_new(pre, zb)
    y += ln; k += 1
CYL_C = (9.4, 4.2); CYL_R = 5.0           # the curved corner block at D'Aguilar St / Lan Kwai Fong (east corner)
y = 9.6
while y < 74:                         # east side (side +1)
    ln = R.uniform(5.5, 8.0)
    zb = zf(y + ln / 2) - 0.4
    pre = set(o.name for o in bpy.data.objects)
    building2(1, y, ln, R.randint(5, 8), seed=600 + k, xc=0.0, xin=4.3, words=LKF_WORDS, board_p=0.55)
    bar_front(f'lbar{k}', 1, y + 0.3, ln - 0.6, xc=0.0, xin=4.3, sign=BAR_NAMES[(k + 3) % len(BAR_NAMES)], seed=40 + k)
    lift_new(pre, zb)
    y += ln; k += 1
# curved corner block: rounded corner, horizontal window bands, a bar at street level
cx, cy = CYL_C
for f in range(9):
    z = 4.2 + f * 3.0
    prim('cyl', f'cyl_w{f}', (cx, cy, z + 0.75), (CYL_R, CYL_R, 0.75), toon('cylwall', hx('e2cfae')), seg=40)
    prim('cyl', f'cyl_g{f}', (cx, cy, z + 2.25), (CYL_R - 0.12, CYL_R - 0.12, 0.75), (glow('winlit', P['winlit']) if f % 3 == 1 else toon('win', P['win'], (0.85, 0.95, 1.0))), seg=40)
prim('cyl', 'cyl_top', (cx, cy, 31.4), (CYL_R + 0.1, CYL_R + 0.1, 0.2), toon('slab', P['slab']), seg=40)
prim('cyl', 'cyl_shop', (cx, cy, 2.1), (CYL_R - 0.6, CYL_R - 0.6, 2.1), toon('barwall', hx('e9c590'), lit=0.75), seg=40)
boxes_obj('cyl_mass', [(cx + 4.5, cy + 0.6, 15.8, 9.0, 10.0, 31.6, 0), (cx, cy + 4.0, 15.8, 10.0, 3.0, 31.6, 0)], [toon('cylwall', hx('e2cfae'))])
cv = empty('cyl_awnpv', (cx, cy, 3.3))
for i in range(9):                    # curved awning segments + bulbs following the corner
    a = math.radians(185 + i * 10); px, py = math.cos(a) * (CYL_R + 0.6), math.sin(a) * (CYL_R + 0.6)
    o = prim('box', f'cyl_awn{i}', (px, py, 0), (0.6, 0.48, 0.03), toon('awncorner', hx('d9822b'), lit=0.35), parent=cv)
    o.rotation_euler = (0, math.radians(-14), a)
    prim('sph', f'cyl_bulb{i}', (math.cos(a) * (CYL_R + 1.15), math.sin(a) * (CYL_R + 1.15), -0.45), (0.065, 0.065, 0.08), glow('bulb', BULB), coll=NOINK, parent=cv, seg=8)
    POOLS.append((cx + math.cos(a) * (CYL_R + 1.2), cy + math.sin(a) * (CYL_R + 1.2), 0.9, 0.9, 0.8))
text2('cyl_sign', 'BAR · 酒吧', (cx - CYL_R * 0.72 - 0.05, cy - CYL_R * 0.72 - 0.05, 3.95), 0.38, glow('sbink1', (0.9, 0.86, 0.76)), rz=math.radians(-45))
# across D'Aguilar St: low blocks facing the lane, behind the opening camera
for i, x in enumerate(range(-30, 30, 8)):
    fl = R.randint(5, 8)
    boxes_obj(f'dagS{i}', [(x + 4, -18.5, (4.2 + fl * 3) / 2, 7.8, 9, 4.2 + fl * 3, 0)] +
              [(x + 1.6 + b * 2.6, -13.95, 4.2 + f * 3 + 1.4, 1.4, 0.06, 1.5, 1 if R.random() > 0.3 else 2) for f in range(fl) for b in range(3)],
              [toon(f'wall{i % 7}', R.choice(P['wall'])), toon('win', P['win']), glow('winlit', P['winlit'])])
for x0, x1 in ((-30, -4.3), (13.0, 30)):      # D'Aguilar St frontages either side of the lane mouth (facing -y)
    for j, x in enumerate(range(int(x0), int(x1) - 5, 7)):
        fl = R.randint(6, 9)
        boxes_obj(f'dagN{x}', [(x + 3.5, 3.5, (4.2 + fl * 3) / 2, 6.8, 9.6, 4.2 + fl * 3, 0)] +
                  [(x + 1.3 + b * 2.2, -1.32, 4.2 + f * 3 + 1.4, 1.3, 0.06, 1.5, 1 if R.random() > 0.3 else 2) for f in range(fl) for b in range(3)] +
                  [(x + 3.5, -1.3, 2.0, 6.0, 0.06, 2.8, 3)],
                  [toon(f'wall{j % 7}', R.choice(P['wall'])), toon('win', P['win']), glow('winlit', P['winlit']), toon('barwall', hx('e9c590'), lit=0.75)])
        POOLS.append((x + 3.5, -2.2, 2.4, 0.9, 0.8))
# top of the lane: block across the turn + tall towers of Wyndham St behind (silhouettes with lit windows)
boxes_obj('lkf_end', [(0, 82, zf(80) + 12, 16, 8, 24, 0)] + [(-4.5 + b * 3, 77.95, zf(80) + 5.4 + f * 3, 1.6, 0.06, 1.5, 1 + (b + f) % 2) for f in range(6) for b in range(4)],
          [toon('wall3', P['wall'][3]), toon('win', P['win']), glow('winlit', P['winlit'])])
for i, (x, yy, h) in enumerate([(-14, 100, 70), (6, 108, 85), (24, 96, 60), (-30, 90, 55)]):
    boxes_obj(f'tower{i}', [(x, yy, h / 2 + 10, 14, 12, h, 0)] + [(x - 5 + b * 2.5, yy - 6.05, 12 + f * 3.2, 1.4, 0.06, 1.6, 1 + (b * 7 + f * 3) % 3 // 2) for f in range(int(h / 3.2) - 1) for b in range(5)],
              [toon('tower', hx('8f93a8')), toon('win', P['win']), glow('winlit', P['winlit'])])
# the street name plate on the corner (west kerb at the foot of the lane) + Exit D2 sign on D'Aguilar St
street_sign('lkf_sign', (-3.75, -1.2, 0.12), 'Lan Kwai Fong', '蘭桂坊', rz=math.radians(14), w=2.3)
mtr_exit('exit_d2', (3.2, -11.7, 0.12), 'D2', rz=math.radians(-12))
# festive lights across the lane every 7 m + red lanterns (theme LANTERN, all bulb-lit, no neon)
FEST = [BULB, (0.95, 0.35, 0.25), (1.0, 0.8, 0.35), (0.55, 0.85, 0.5)]
for j, yy in enumerate(range(2, 72, 7)):
    z = zf(yy) + 6.2 + (j % 2) * 0.5
    bulb_string(f'fest{j}', (-4.2, yy, z), (4.2, yy + 1.5, z), 16, sag=0.7, cols=FEST, seed=j, swing=5)
bulb_string('fest_dag', (-12, -4.6, 6.4), (12, -4.6, 6.4), 30, sag=0.9, cols=FEST, seed=33, swing=4)
for k_, yy in enumerate(range(5, 70, 9)):
    lantern(f'lan_lkf{k_}', (2.4 if k_ % 2 else -2.4, yy, zf(yy) + 5.0), r=0.3)
# high tables and drinkers on the pavement, crowd walking up and down the slope
DRINK = []
for i, (x, yy) in enumerate([(-3.4, 8), (3.4, 14), (-3.4, 17), (3.4, 27), (-3.3, 33), (3.4, 38), (-3.4, 45), (3.4, 52)]):
    rr = random.Random(900 + i); z0 = zf(yy) + 0.12
    high_table(f'ht{i}', x, yy, z0, stools=1, rr=rr)
    for j in range(rr.choice((1, 2, 2))):
        a = rr.uniform(0, 6.28); px, py = x + 0.62 * math.cos(a), yy + 0.62 * math.sin(a)
        if abs(px) < 2.6: px = math.copysign(2.6, x)
        DRINK.append(drinker(f'dr{i}{j}', px, py, math.atan2(x - px, -(yy - py)) + math.pi, z0=z0, rr=rr))
wi = 0
for i in range(26):
    d = 1 if i % 2 else -1
    walker2(wi, 0.0, R.uniform(-2.3, 2.3) if R.random() < 0.7 else R.choice((-3.3, 3.3)), R.uniform(-6, 70), d, R.uniform(0.85, 1.25),
            -6.0, 74.0, zf_expr=zf_expr, pause=R.choice([0, 0, 0.8]), shadow=False, prefix='a'); wi += 1
for i, (x, off, sp) in enumerate([(-1.3, 4.8, 1.15), (-0.7, 5.0, 1.15), (1.6, 6.2, 1.2), (0.6, 8.8, 1.1)]):     # going up ahead of the S1 camera
    rr = random.Random(700 + i)
    p = person(f'f{i}', rr.choice(P['cloth']), rr.choice(P['pants']), speed=sp, phase=rr.uniform(0, 6), rr=rr, shadow=False)
    Y = f'(-8.0+{off:.2f}+{sp * 0.85:.3f}*frame/30)'
    drv(p, 'location', 0, f'{x:.2f}'); drv(p, 'location', 1, Y)
    fc = p.animation_data.drivers.find('location', index=2); fc.driver.expression = f'({fc.driver.expression})+{zf_expr(Y)}'
    if i in (0, 1):
        drv(bpy.data.objects[f'f{i}_hd'], 'rotation_euler', 2, f'{-1 if i == 0 else 1}*(0.25+0.35*max(0,sin(frame*0.07+{i * 2.4})))')
for i in range(8):                         # D'Aguilar St crossers
    rr = random.Random(300 + i); sp = rr.uniform(1.0, 1.4); d = 1 if i % 2 else -1
    p = person(f'x{i}', rr.choice(P['cloth']), rr.choice(P['pants']), speed=sp, phase=rr.uniform(0, 6), rr=rr)
    drv(p, 'location', 0, f'-16+(({rr.uniform(0, 32):.2f}+{d * sp:.2f}*frame/30)%32)')
    p.location.y = rr.uniform(-12.0, -3.2); p.rotation_euler = (0, 0, math.radians(-90 if d > 0 else 90))
# The China Bar: two pints set down on the front counter at 17.5 s (frames 452-468), clock behind runs to 10:00
cy0, cl, cz = CHINA
cxf = -4.3 - 0.45
for j, (dy, f0) in enumerate(((cl * 0.42, 450), (cl * 0.55, 462))):
    g = pint(f'china_p{j}', (cxf, cy0 + dy, cz + 1.105), s=1.25); set_down(g, f0, f0 + 14, lift=0.25, slide=(-0.25, 0.1))
bt = person('bartender', hx('2a2c34'), hx('2c2c30'), walk=False, hair='short', top='shirt')
bt.location = (-4.3 - 1.4, cy0 + cl * 0.5, cz); bt.rotation_euler = (0, 0, math.radians(-90))
drv(bpy.data.objects['bartender_sh1'], 'rotation_euler', 0, '0.5+0.35*sin(frame*0.09)')
for k_ in range(6):
    prim('cyl', f'china_tap{k_}', (cxf, cy0 + cl * 0.2 + k_ * 0.12, cz + 1.25), (0.015, 0.015, 0.14), toon('steel', P['steel']), seg=6)
POOLS += [(-4.0, CHINA[0] + CHINA[1] / 2, 1.4, 2.0, 1.0)]
for j, fy in enumerate((0.06, 0.24, 0.68, 0.84, 0.97)):            # adults drinking at the open front counter
    yy_ = cy0 + cl * fy; drinker(f'china_d{j}', -3.75, yy_, math.radians(90), z0=zf(yy_), rr=random.Random(900 + j))
boxes_obj('china_val', [(-2.62, cy0 + cl / 2, cz + 2.98, 0.05, cl * 0.92, 0.5, 0)], [toon('chinaval', hx('f1e3c0'), lit=0.6)])   # painted name on the awning
text2('china_valt', 'THE CHINA BAR', (-2.57, cy0 + cl / 2, cz + 2.98), 0.3, glow('chinavalink', (0.55, 0.12, 0.1)), rz=math.radians(90))
for j in range(7):                                      # stools along the front counter
    yy_ = cy0 + cl * (0.1 + j * 0.13)
    prim('cyl', f'china_st{j}', (-3.95, yy_, zf(yy_) + 0.76), (0.17, 0.17, 0.03), toon('stool', hx('a8352d')), seg=12)
    prim('cyl', f'china_sl{j}', (-3.95, yy_, zf(yy_) + 0.38), (0.025, 0.025, 0.38), toon('steelt', hx('3a3a40')), seg=6)
# street lamps
for yy in (3, 24, 46, 66):
    x = 4.0
    prim('cyl', f'slamp{yy}', (x, yy, zf(yy) + 3.4), (0.07, 0.07, 3.4), toon('lamppost', hx('4c5a5e')), seg=8)
    prim('box', f'slamph{yy}', (x - 0.6, yy, zf(yy) + 6.75), (0.7, 0.12, 0.06), toon('lamppost', hx('4c5a5e')))
    prim('box', f'slampg{yy}', (x - 1.2, yy, zf(yy) + 6.66), (0.18, 0.1, 0.025), glow('bulb', BULB), coll=NOINK)
    POOLS.append((x - 1.5, yy, 1.6, 1.6, 0.9))

# ============================ B: LOCKHART ROAD, WAN CHAI ============================
XB = 80.0
street('lock', XB, -30.0, 120.0, 15.0, 2.6)
LOCK_WORDS = ['駱克道', '酒吧', '灣仔', '大藥房', '茶餐廳', '酒家', '麻雀館', '海鮮', '雲吞麵', '冰室', '按摩']
PUBS = ['PUB', 'SPORTS BAR', 'BAR & GRILL', 'LIVE BAND', 'HAPPY HOUR']
k = 0
for side in (-1, 1):
    y = -26.0
    while y < 112:
        ln = R.uniform(6.5, 10.0)
        if 22 < y + ln / 2 < 32: y += ln; continue          # cross street (the yellow box junction)
        building2(side, y, ln, R.randint(6, 9), seed=1000 + k, xc=XB, xin=10.1, words=LOCK_WORDS, board_p=0.9)
        if R.random() < 0.7: bar_front(f'pub{k}', side, y + 0.3, ln - 0.6, xc=XB, xin=10.1, sign=R.choice(PUBS), seed=60 + k, lanterns=R.random() < 0.4)
        else:
            bar_front(f'shop{k}', side, y + 0.3, ln - 0.6, xc=XB, xin=10.1, sign=None, seed=60 + k, lanterns=False)
        y += ln; k += 1
boxes_obj('ob_rd', [(XB, 27, -0.04, 60, 8, 0.1, 0)], [ground_mat('road', ROAD_C, slab=(1.2, 0.6), mortar=0.80)], coll=GROUND)
yb = []                                    # yellow box junction criss-cross + edges, double yellow lines, lane lines
for i in range(-7, 8):
    yb.append((XB + i * 1.0, 27, 0.013, 0.12, 11.3, 0.02, 0, math.radians(45))); yb.append((XB + i * 1.0, 27, 0.014, 0.12, 11.3, 0.02, 0, math.radians(-45)))
yb += [(XB, 23.1, 0.015, 15, 0.16, 0.02, 0), (XB, 30.9, 0.015, 15, 0.16, 0.02, 0), (XB - 7.4, 27, 0.015, 0.16, 8, 0.02, 0), (XB + 7.4, 27, 0.015, 0.16, 8, 0.02, 0)]
for s_ in (-1, 1):
    yb += [(XB + s_ * 7.2, 0.0, 0.012, 0.12, 46, 0.02, 0, 0), (XB + s_ * 7.45, 0.0, 0.012, 0.12, 46, 0.02, 0, 0),
           (XB + s_ * 7.2, 70.0, 0.012, 0.12, 76, 0.02, 0, 0), (XB + s_ * 7.45, 70.0, 0.012, 0.12, 76, 0.02, 0, 0)]
for yy in range(-28, 120, 6):
    if 21 < yy < 33: continue
    for xx in (-2.5, 2.5): yb.append((XB + xx, yy, 0.012, 0.14, 2.8, 0.02, 1, 0))
yb += [(XB - 6.0 + i * 1.0, 20.6, 0.013, 0.5, 2.6, 0.02, 1, 0) for i in range(13)]       # zebra before the junction
boxes_obj('lock_marks', yb, [toon('yline', hx('e8b64a')), toon('zebra', (0.93, 0.91, 0.86))])
mtr_exit('exit_a1', (XB + 9.0, -2.0, 0.12), 'A1', rz=math.radians(-25))
for yy in (-10, 12, 40, 62, 84):
    for s_ in (-1, 1):
        x = XB + s_ * 8.6
        prim('cyl', f'lslamp{yy}{s_}', (x, yy, 4.2), (0.08, 0.08, 4.2), toon('lamppost', hx('4c5a5e')), seg=8)
        prim('box', f'lslamph{yy}{s_}', (x - s_ * 1.0, yy, 8.35), (1.1, 0.12, 0.06), toon('lamppost', hx('4c5a5e')))
        prim('box', f'lslampg{yy}{s_}', (x - s_ * 1.9, yy, 8.25), (0.22, 0.12, 0.03), glow('bulb', BULB), coll=NOINK)
        POOLS.append((x - s_ * 2.2, yy, 2.4, 2.2, 0.85))
for j, yy in enumerate((6, 48, 76)):
    bulb_string(f'lfest{j}', (XB - 9.5, yy, 7.2), (XB + 9.5, yy + 2, 7.2), 34, sag=1.0, cols=FEST, seed=50 + j, swing=3)
T1 = taxi('taxi1', (XB + 2.2, 0, 0)); T1.rotation_euler = (0, 0, math.pi)          # towards the camera, passes at ~ frame 225
drv(T1, 'location', 1, '45-0.42*(frame-140)')
T2 = taxi('taxi2', (XB - 3.6, 0, 0))
drv(T2, 'location', 1, '-12+0.30*(frame-140)')
T3 = taxi('taxi3', (XB + 6.0, 0, 0)); T3.rotation_euler = (0, 0, math.pi)
drv(T3, 'location', 1, '110-0.36*(frame-140)')
for i in range(30):
    d = 1 if i % 2 else -1; sd_ = -1 if i % 3 == 0 else 1
    walker2(wi, XB, sd_ * R.uniform(7.8, 8.6), R.uniform(-26, 110), d, R.uniform(0.9, 1.35), -28.0, 114.0, pause=R.choice([0, 0, 0.8]), prefix='b'); wi += 1
for i, (x, yy) in enumerate([(9.4, 5), (9.3, 14), (-9.4, 9), (9.2, 38), (-9.3, 44), (9.4, 58)]):
    rr = random.Random(950 + i)
    DRINK.append(drinker(f'ld{i}', XB + x, yy, math.radians(90 if x < 0 else -90) + rr.uniform(-0.6, 0.6), z0=0.12, rr=rr))
over_boards('lob', XB, 10.1, [((-1, 1)[i % 2], 2.0 + i * 3.6 + R.uniform(-0.8, 0.8)) for i in range(12)], LOCK_WORDS, seed=77, zr=(5.2, 11.0))
for i, yy in enumerate((1.5, 6.5, 11.0, 16.5, 35.0, 40.5)):     # standing tables outside the pubs
    sd_ = -1 if i % 2 else 1; rr = random.Random(970 + i)
    high_table(f'lht{i}', XB + sd_ * 9.45, yy, z0=0.12, stools=1, rr=rr)
    for q in (-0.6, 0.6):
        DRINK.append(drinker(f'lhd{i}{q > 0}', XB + sd_ * 9.45, yy + q, math.radians(0 if q < 0 else 180) + rr.uniform(-0.4, 0.4), z0=0.12, rr=rr))
for i in range(14):                                              # busy pavements in the S2 shot
    d = 1 if i % 2 else -1; sd_ = -1 if i % 3 else 1
    walker2(wi, XB, sd_ * R.uniform(7.8, 8.6), R.uniform(-4, 44), d, R.uniform(0.9, 1.3), -6.0, 46.0, pause=R.choice([0, 0.8]), prefix='b'); wi += 1
T4 = taxi('taxi4', (XB - 5.8, 0, 0))
drv(T4, 'location', 1, '-4+0.26*(frame-140)')
# the pub room (S3): long bar, back shelves, wall clock running to 9:00, two pints set down
RX, RY = 112.0, 60.0
boxes_obj('room', [(RX, RY, -0.05, 10, 10, 0.1, 0), (RX + 4.0, RY, 2.0, 0.2, 10, 4.0, 1), (RX, RY + 4.5, 2.0, 10, 0.2, 4.0, 2),
                   (RX, RY - 4.5, 2.0, 10, 0.2, 4.0, 2), (RX, RY, 4.0, 10, 10, 0.2, 2),
                   (RX + 1.2, RY, 0.55, 0.7, 6.0, 1.1, 3), (RX + 1.2, RY, 1.13, 0.85, 6.2, 0.06, 4),
                   (RX + 3.75, RY, 1.55, 0.35, 6.5, 0.05, 3), (RX + 3.75, RY, 2.1, 0.35, 6.5, 0.05, 3), (RX + 3.6, RY, 0.5, 0.6, 7, 1.0, 3)],
          [toon('barfloor', hx('5a3c2a'), lit=0.3), toon('barwall', hx('e9c590'), lit=0.75), toon('roomwall', hx('9a5a3c'), lit=0.5),
           toon('barwood', hx('6b4228'), lit=0.35), toon('bartop', hx('3a2418'), lit=0.4)])
bot = [(RX + 3.75, RY - 3.0 + i * 0.17, z + 0.14, 0.07, 0.07, 0.24 + random.Random(i).uniform(-0.04, 0.06), i % 4) for z in (1.58, 2.13) for i in range(36)]
boxes_obj('room_bottles', bot, [toon('bt0', hx('3f7a5c'), lit=0.5), toon('bt1', hx('b8732e'), lit=0.5), toon('bt2', hx('e2d6b8'), lit=0.5), toon('bt3', hx('7a2a2a'), lit=0.5)])
wall_clock('room_clk', (RX + 3.86, RY + 0.9, 2.95), 1, (8, 57.5, 60.0, 282, 335), r=0.34)
text2('room_board', 'HAPPY HOUR\n至9點', (RX + 3.88, RY - 1.6, 3.0), 0.26, glow('chalk', (0.92, 0.9, 0.84)), rz=facing(1), font=BRUSH)
boxes_obj('room_chalk', [(RX + 3.9, RY - 1.6, 3.0, 0.04, 1.6, 0.9, 0)], [toon('chalkboard', hx('2b3a33'), lit=0.3)])
for k_ in range(8):
    prim('cyl', f'room_tap{k_}', (RX + 1.0, RY - 0.8 + k_ * 0.16, 1.33), (0.016, 0.016, 0.16), toon('steel', P['steel']), seg=6)
for i in range(4):
    prim('sph', f'room_pb{i}', (RX + 1.6, RY - 2.4 + i * 1.6, 3.1), (0.09, 0.09, 0.11), glow('bulb', BULB), coll=NOINK, seg=8)
    prim('cyl', f'room_pw{i}', (RX + 1.6, RY - 2.4 + i * 1.6, 3.55), (0.006, 0.006, 0.42), toon('wire', hx('2a2420')), seg=4)
for j, (dy, f0) in enumerate(((0.05, 286), (0.32, 300))):
    g = pint(f'room_p{j}', (RX + 1.0, RY + dy, 1.16), s=1.25); set_down(g, f0, f0 + 14, lift=0.3, slide=(0.35, 0.12))
bt2 = person('barman', hx('2f4858'), hx('2c2c30'), walk=False, hair='short', top='tee')
bt2.location = (RX + 2.3, RY - 1.0, 0); bt2.rotation_euler = (0, 0, math.radians(90))
drv(bpy.data.objects['barman_sh1'], 'rotation_euler', 0, '0.6+0.4*sin(frame*0.08)')
for i, (x, yy, rz) in enumerate([(RX + 0.2, RY - 2.2, -90), (RX + 0.25, RY + 1.6, -95), (RX - 0.3, RY - 3.0, -60)]):
    DRINK.append(drinker(f'rd{i}', x, yy, math.radians(rz), rr=random.Random(980 + i)))
POOLS += [(RX + 1.2, RY, 2.0, 3.0, 0.9)]

# ============================ C: HENNESSY ROAD TRAM ============================
XC = 160.0
street('henn', XC, -30.0, 120.0, 19.0, 3.0)
k = 0
for side in (-1, 1):
    y = -26.0
    while y < 112:
        ln = R.uniform(6.5, 10.0)
        building2(side, y, ln, R.randint(7, 11), seed=2000 + k, xc=XC, xin=12.5, words=LOCK_WORDS, board_p=0.85)
        bar_front(f'hshop{k}', side, y + 0.3, ln - 0.6, xc=XC, xin=12.5, sign=None, seed=80 + k, lanterns=False)
        y += ln; k += 1
tr = []
for xx in (-1.6, 1.6):
    for r_ in (-0.72, 0.72): tr.append((XC + xx + r_, 45, 0.015, 0.09, 150, 0.03, 0))
for s_ in (-1, 1): tr += [(XC + s_ * 9.2, 45, 0.012, 0.12, 150, 0.02, 1), (XC + s_ * 9.45, 45, 0.012, 0.12, 150, 0.02, 1)]
boxes_obj('henn_marks', tr, [toon('rail', hx('5d6a6e')), toon('yline', hx('e8b64a'))])
for xx in (-1.6, 1.6):                     # overhead wires + poles
    prim('cyl', f'owire{xx}', (XC + xx, 45, 6.2), (0.012, 0.012, 75), toon('wire', hx('2a2420')), seg=4, rot=(math.radians(90), 0, 0))
for yy in range(-24, 118, 18):
    for s_ in (-1, 1):
        prim('cyl', f'opole{yy}{s_}', (XC + s_ * 4.2, yy, 3.3), (0.1, 0.1, 3.3), toon('tpole', hx('2f5d4a')), seg=8)
    prim('cyl', f'ospan{yy}', (XC, yy, 6.4), (0.03, 0.03, 4.2), toon('wire', hx('2a2420')), seg=4, rot=(0, math.radians(90), 0))
boxes_obj('tstop', [(XC + 4.0, 10, 0.12, 1.6, 22, 0.24, 0), (XC + 4.0, 10, 1.05, 0.06, 22, 0.05, 1), (XC + 4.0, 10, 2.6, 1.6, 6, 0.08, 1)],
          [ground_mat('walk', WALK_C, slab=(0.4, 0.4), mortar=0.70), toon('tpole', hx('2f5d4a'))], coll=GROUND)
TR = tram('tram1', (XC - 1.6, 0, 0)); TR.rotation_euler = (0, 0, math.pi)       # coming towards the camera, stops at y ~ 12
drv(TR, 'location', 1, '12+30*(1-min(max((frame-366)/40,0),1))**2')
TR2 = tram('tram2', (XC + 1.6, 0, 0))
drv(TR2, 'location', 1, '-30+0.2*(frame-366)')
for i in range(18):
    d = 1 if i % 2 else -1; sd_ = -1 if i % 2 else 1
    walker2(wi, XC, sd_ * R.uniform(10.2, 12.0), R.uniform(-20, 100), d, R.uniform(0.9, 1.35), -28.0, 114.0, prefix='c'); wi += 1
for i, yy in enumerate((5, 7.5, 9, 13, 16)):           # waiting at the tram stop
    rr = random.Random(990 + i)
    p = person(f'ts{i}', rr.choice(P['cloth']), rr.choice(P['pants']), walk=False, rr=rr)
    p.location = (XC + 4.0 + rr.uniform(-0.4, 0.4), yy, 0.24); p.rotation_euler = (0, 0, math.radians(90 + rr.uniform(-30, 30)))
for j, yy in enumerate((10, 50)):
    bulb_string(f'hfest{j}', (XC - 12, yy, 7.8), (XC + 12, yy + 2, 7.8), 40, sag=1.0, cols=FEST, seed=70 + j, swing=3)
for yy in (-6, 26, 58):
    for s_ in (-1, 1):
        POOLS.append((XC + s_ * 9.0, yy, 2.4, 2.2, 0.8))

# ============================ cameras ============================
C1 = cam('S1', [(0, (-1.6, -12.5, 1.65), (-2.4, 22, zf(22) + 3.0)), (60, (-1.9, -6.6, 1.65), (-2.4, 22, zf(22) + 3.0)), (140, (0.5, 0.8, 1.7 + zf(0.8)), (-0.2, 28, zf(28) + 2.6))], lens=22)
C2 = cam('S2', [(140, (XB + 5.2, -9.0, 1.5), (XB + 2.0, 30, 12.0)), (282, (XB + 4.4, 7.0, 1.5), (XB - 0.5, 48, 12.5))], lens=22)
C3 = cam('S3', [(282, (RX - 0.9, RY - 0.25, 1.62), (RX + 3.9, RY + 0.55, 1.9)), (366, (RX - 0.55, RY - 0.05, 1.55), (RX + 3.9, RY + 0.6, 2.0))], lens=26)
C4 = cam('S4', [(366, (XC + 5.2, -7.0, 2.1), (XC - 1.2, 22, 3.8)), (400, (XC + 5.0, -5.6, 2.1), (XC - 1.4, 22, 3.6))], lens=24)
C5 = cam('S5a', [(400, (2.0, -13.0, 1.7), (-0.2, 14, zf(14) + 3.0)), (441, (1.2, -6.0, 1.7), (-0.6, 18, zf(18) + 2.7))], lens=22)
cy0, cl, cz = CHINA
C6 = cam('S5b', [(441, (-0.2, cy0 - 1.2, zf(cy0 - 1.2) + 1.3), (-6.6, cy0 + cl * 0.62, cz + 2.7)), (556, (-0.8, cy0 + cl * 0.08, zf(cy0 + cl * 0.08) + 1.3), (-6.6, cy0 + cl * 0.6, cz + 2.6))], lens=22)
mark([(0, C1), (140, C2), (282, C3), (366, C4), (400, C5), (441, C6)])
finish()
