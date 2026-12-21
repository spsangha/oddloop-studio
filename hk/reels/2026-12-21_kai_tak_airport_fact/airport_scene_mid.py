# ================= OLD KAI TAK (code-drawn, generic): runway into Victoria Harbour, low 1990s terminal, jet on low approach over Kowloon City rooftops =================
RR = random.Random(98)
CONC = toon('conc', hx('b9b2a6')); TARMAC = toon('tarmac', hx('7b7780'), mottle=0.04); STRIPE = toon('stripe', hx('f4f1ea'), mottle=0.0)
HILL = toon('hill', hx('7f9a86'), mottle=0.12); HILL2 = toon('hill2', hx('97ab9c'), mottle=0.12)
ROOFC = [toon('rf%d' % i, c) for i, c in enumerate((hx('d9c3a0'), hx('c9b59a'), hx('e2cfae'), hx('b9a48c'), hx('d6b79a'), hx('a8b4a6'), hx('c4a28a'), hx('cfd2d0')))]
WINM = toon('winm', hx('4a4660'), mottle=0.0); TANK = toon('tank', hx('e8e4da')); RUST = toon('rust', hx('9a5a3a'))
JETW = toon('jetw', hx('f2f0ea'), mottle=0.02); JETG = toon('jetg', hx('9aa3ad'), mottle=0.0); JETD = toon('jetd', hx('3a3f4a'), mottle=0.0)
# sea: Victoria Harbour / Kowloon Bay all round the runway
prim('plane', 'sea', (0, 150, -0.3), (400, 260, 1), SEA, coll=GROUND)
# reclaimed land strip under the terminal (Kowloon side)
prim('plane', 'apron', (-10, 52, 0.0), (90, 14, 1), toon('apronm', hx('a9a49c'), mottle=0.05), coll=GROUND)
# runway jutting into the harbour (south-east), with a seawall edge and white centre dashes
RX0, RY0, ANG = 6.0, 60.0, math.radians(-38)
L_, W_ = 230.0, 9.0
def along(t, s=0.0):
    return (RX0 + t * math.sin(-ANG) + s * math.cos(ANG), RY0 + t * math.cos(ANG) + s * math.sin(-ANG) * -1)
cx, cy = along(L_ / 2)
boxes_obj('runway', [(cx, cy, 0.25, W_ * 2 + 6, L_, 0.5, 0, ANG)], [CONC])
boxes_obj('runway_top', [(cx, cy, 0.52, W_ * 2, L_ - 4, 0.04, 0, ANG)], [TARMAC])
dash = [(*along(t), 0.56, 0.5, 6.0, 0.02, 0, ANG) for t in range(8, int(L_) - 6, 14)]
ob = boxes_obj('dashes', dash, [STRIPE]); ob['same_idx'] = 'runway_top'
# runway-end approach lights on a pier
lt = [(*along(L_ + 4 + 5 * i), 0.6, 1.2, 1.2, 1.2, 0, ANG) for i in range(5)]
boxes_obj('pier_lights', lt, [RED])
# low 1990s passenger terminal: long two-storey block, glazed band, flat roof, a control tower
term = [(-14, 46, 4, 60, 12, 8, 0), (-14, 46, 8.4, 61, 12.6, 0.8, 1), (-14, 39.9, 4.2, 58, 0.3, 2.6, 2),
        (24, 44, 3, 18, 10, 6, 0), (24, 44, 6.3, 18.6, 10.6, 0.6, 1)]
boxes_obj('terminal', term, [CREAM, BOARDW, GLASS])
prim('cyl', 'tower_shaft', (-44, 48, 9), (1.6, 1.6, 9), CREAM)
prim('cyl', 'tower_cab', (-44, 48, 19.5), (3.2, 3.2, 1.6), GLASS, seg=8)
prim('cone', 'tower_roof', (-44, 48, 21.9), (3.6, 3.6, 0.8), DARK, seg=8)
# parked jets at the gates (generic white, no logos, no livery)
def jet(nm, loc, rz, s=1.0, gear=True):
    root = empty(nm, loc)
    root.rotation_euler = (0, 0, rz); root.scale = (s, s, s)
    prim('cyl', nm + '_fus', (0, 0, 0), (1.9, 1.9, 17), JETW, rot=(math.radians(90), 0, 0), seg=12, parent=root)
    prim('cone', nm + '_nose', (0, 18.6, 0), (1.9, 1.9, 1.8), JETW, rot=(math.radians(-90), 0, 0), seg=12, parent=root)
    prim('cone', nm + '_tailc', (0, -18.8, 0.5), (1.6, 1.6, 2.2), JETW, rot=(math.radians(90), 0, 0), seg=12, parent=root)
    prim('cyl', nm + '_stripe', (0, 0, 0), (1.93, 1.93, 15.5), JETG, rot=(math.radians(90), 0, 0), seg=12, parent=root).scale = (1.93, 0.25, 15.5)
    w = boxes_obj(nm + '_wings', [(0, 1.0, -0.6, 34, 5.5, 0.5, 0), (0, -16.5, 0.6, 12, 2.6, 0.35, 0)], [JETW]); w.parent = root
    f = boxes_obj(nm + '_fin', [(0, -17.0, 4.2, 0.4, 4.2, 6.5, 0)], [JETW]); f.parent = root
    for sx in (-7.5, 7.5):
        prim('cyl', nm + '_eng%d' % sx, (sx, 3.0, -2.0), (1.1, 1.1, 2.2), JETG, rot=(math.radians(90), 0, 0), seg=10, parent=root)
    for i, (wx, wy) in enumerate(((-0.0, 13.5), (-2.8, -0.5), (2.8, -0.5)) if gear else ()):
        prim('cyl', nm + '_leg%d' % i, (wx, wy, -3.0), (0.18, 0.18, 1.2), JETD, parent=root)
        prim('cyl', nm + '_whl%d' % i, (wx, wy, -4.2), (0.55, 0.3, 0.55), JETD, rot=(0, math.radians(90), 0), seg=10, parent=root)
    win = [(sx_, y_, 0.9, 0.12, 0.6, 0.35, 0) for sx_ in (-1.86, 1.86) for y_ in range(-13, 14, 2)]
    ww = boxes_obj(nm + '_win', win, [JETD]); ww.parent = root
    for o_ in root.children: o_['same_idx'] = nm + '_fus'
    return root
jet('gate1', (-34, 31, 4.6), math.radians(90), 0.9)
jet('gate2', (4, 31, 4.6), math.radians(90), 0.9)
# hills across the harbour (Hong Kong Island ridge) and Kowloon hills to the left
for i, (x, y, sx, sy, h, m) in enumerate(((-150, 260, 110, 30, 55, HILL), (-40, 275, 90, 25, 70, HILL2), (70, 268, 100, 28, 48, HILL), (180, 255, 80, 26, 40, HILL2))):
    prim('sph', 'hill%d' % i, (x, y, -5), (sx, sy, h), m, seg=16)
prim('plane', 'city_ground', (0, -40, 0.02), (120, 46, 1), toon('street', hx('8d8790'), mottle=0.05), coll=GROUND)
# Kowloon City rooftops in the foreground (low-rise, water tanks, AC boxes, rooftop huts, washing poles)
roofs = []; extras = []
for gx_ in range(-8, 9):
    for gy_ in range(0, 6):
        x = gx_ * 11 + RR.uniform(-1.5, 1.5); y = -52 + gy_ * 10.5 + RR.uniform(-1, 1)
        if y > 4: continue
        h = RR.choice((8, 10, 12, 14, 16, 18)); sx = RR.uniform(8.5, 10.5); sy = RR.uniform(8, 9.5)
        roofs.append((x, y, h / 2, sx, sy, h, RR.randrange(8)))
        # window rows on the street-facing (south) side
        for r_ in range(3, int(h) - 1, 3):
            extras.append((x, y - sy / 2 - 0.05, r_, sx * 0.8, 0.1, 1.1, 0))
        if RR.random() < 0.7: extras.append((x + RR.uniform(-2, 2), y + RR.uniform(-2, 2), h + 1.0, 2.2, 2.2, 2.0, 1))
        if RR.random() < 0.5: extras.append((x + RR.uniform(-3, 3), y + RR.uniform(-3, 3), h + 1.2, 3.2, 2.4, 2.4, 2))
        if RR.random() < 0.6: extras.append((x + RR.uniform(-3, 3), y - sy / 2 + 0.6, h + 0.35, 1.0, 0.7, 0.7, 3))
bo = boxes_obj('roofs', roofs, ROOFC)
boxes_obj('roof_bits', extras, [WINM, TANK, ROOFC[2], RUST])
# the famous low approach: a generic white jet, gear down, descending over the rooftops toward the runway (frames 348-424)
J = jet('approach', (-15, -3, 39.5), math.radians(-69), 1.0)
J.rotation_euler = (math.radians(3), math.radians(4), math.radians(-69))
J.keyframe_insert('location', frame=348); J.location = (22, 12, 31); J.keyframe_insert('location', frame=424)
for fcu in J.animation_data.action.fcurves:
    for kp in fcu.keyframe_points: kp.interpolation = 'LINEAR'
C5 = cam('S5', [(348, (-10.0, -70.0, 45.0), (10.0, 80.0, 2.0)), (424, (-9.0, -68.5, 45.0), (11.0, 80.0, 2.0))], lens=20)
sc.camera = C5
sc.frame_start = 348
