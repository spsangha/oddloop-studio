"""HK Unlocked 12 Dec 2026 EXTRA: Ocean Park HK$50 on its 50th birthday + Christmas gala. Real 3D miniature (Blender 4.2 Cycles).
blender -b -y --factory-startup -P scene.py -- scene.blend     (builds + saves; render with -s A -e E -a -> pass/img_####.png)
Reuses the HK render library kit (runpod/hk_batch/mini.py: materials, figurines, lanes, water, terrain, tong lau) and the
cable_car subject, adapted to Ocean Park's cable cars over the sea. Real terrain of the Nam Long Shan headland (Mapzen/AWS
terrain tiles, fetched at build time). Everything else is modelled here; no photos, no logos, no character faces.
One world, 14 sets/shots; the camera cuts between them with keys (24 fps, frames 0-687 = 28.6 s, retimed by build.py keys)."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
os.environ.setdefault('NF', '688'); os.environ.setdefault('HKB_DATA', os.path.join(HERE, 'data'))
sys.path.insert(0, os.path.join(REPO, 'runpod', 'hk_batch'))
import bpy
from mathutils import Vector
import mini as K
from mini import M, boxes, cyl, sph, text, place, empty, drive, lane, walkers, sway, hexc, link
import fetch as FX
FPS = 24; NF = 688
PCT = int(os.environ.get('PCT', '100')); SPP = int(os.environ.get('SAMPLES', '24'))

# ---------------------------------------------------------------- data (free): terrain of the Ocean Park headland + HDRIs
OP_BBOX = (114.163, 22.229, 114.192, 22.252)
try:
    FX.fetch_terrain('oceanpark', OP_BBOX, 14)
    for h in ('kloofendal_48d_partly_cloudy_puresky', 'qwantani_dusk_2_puresky'):
        FX.fetch_hdri(h, '2k')
except Exception as e:
    print('FETCH failed', e)

sc = K.reset(50)
sc.frame_start, sc.frame_end = 0, NF - 1
K.world('day', 1.0, rot=140)
SUN = K.sun(48, 140, 3.4)
SHOTS = []          # (name, t0, t1, cam0, look0, cam1, look1, lens, tilt, light)  light: 'day' | 'dusk' | 'indoor'

def shot(name, t0, t1, c0, l0, c1=None, l1=None, lens=35, tilt=0.010, light='day'):
    SHOTS.append((name, t0, t1, c0, l0, c1 or c0, l1 or l0, lens, tilt, light))

def mat_text(name, col, emit=0.0):
    return M(name, col, 0.5, emit=emit)

PEOPLE = K.people_assets(10)
KIDS = []
for i in range(4):
    c = K.asset('kid%d' % i); s = 0.62
    cyl('legs', 0, 0, 0, 0.12 * s, 0.82 * s, M('kpants%d' % i, ['#2b2d42', '#3c6e71', '#b56576', '#355070'][i], 0.7), c, seg=10)
    cyl('body', 0, 0, 0.8 * s, 0.2 * s, 0.6 * s, M('kshirt%d' % i, ['#ffd23f', '#ee4266', '#3bceac', '#ffffff'][i], 0.7), c, seg=12, r2=0.17 * s)
    sph('head', 0, 0, 1.58 * s, 0.15 * s, M('skin0', '#f1c9a5', 0.6), c)
    sph('hair', -0.02 * s, 0, 1.66 * s, 0.15 * s, M('hair0', '#1b1b1b', 0.6), c, sz=0.7)
    KIDS.append(c)
FAM = PEOPLE + KIDS

# ================================================================ SET A: cable cars over the sea (real headland terrain)
lm = K.land_mat('op_land', '#7fae58', '#4f7d3f', '#9c937a', sand='#e6d7ad')
terr = K.terrain('headland', 'oceanpark', lm, step=1, sink=1.2)
K.water('sea', 9000, 9000, '#1f8fa0', z=0.0, wave=0.35, scale=0.03, x=600, y=-5300, speed=7)
dem = K.load_json('dem_oceanpark.json')
def hz(x, y): return K.dem_height(dem, x, y) if dem else 0.0
def ll(lon, lat): return FX.to_xy(lon, lat)
# cable car line: Waterfront (lowland, north) -> Summit (headland, south), real end points (approx.)
CA = Vector((*ll(114.1748, 22.2462), 0)); CB = Vector((*ll(114.1807, 22.2368), 0))
CA.z = max(hz(CA.x, CA.y), 4) + 26
if dem:   # snap the Summit end to the highest real ground near it, then keep the span clear of the hill
    best = max(((CB.x + i * 10, CB.y + j * 10) for i in range(-30, 31) for j in range(-30, 31)), key=lambda q: hz(*q))
    CB = Vector((best[0], best[1], hz(*best) + 24))
    lift = max(hz(*(CA + (CB - CA) * (k / 100)).xy) + 16 - (CA + (CB - CA) * (k / 100)).z for k in range(1, 100))
    if lift > 0: CA.z += lift; CB.z += lift
else:
    CB.z = 120
print('CABLE', tuple(round(v) for v in CA), tuple(round(v) for v in CB))
rnd = random.Random(7)
if dem:   # toy trees on the headland
    pts = []
    for _ in range(6000):
        x = rnd.uniform(dem['x0'], dem['x1']); y = rnd.uniform(min(dem['y0'], dem['y1']), max(dem['y0'], dem['y1'])); z = hz(x, y)
        if 8 < z < 260 and (Vector((x, y, 0)) - Vector((CA.x, CA.y, 0))).length > 60: pts.append((x, y, z - 0.5))
    K.trees('op_trees', pts, col='#4e8a3e', h=(5, 10), seed=8)
# park pieces on the summit: a ferris wheel (turning), a tower, coloured roofs
sm = Vector((*ll(114.1822, 22.2350), 0)); sm.z = hz(sm.x, sm.y)
fw = empty('ferris', (sm.x + 40, sm.y - 30, sm.z + 24))
fw.rotation_euler = (math.radians(90), 0, math.radians(20))
rim = M('fw_rim', '#f4f1ea', 0.4, metal=0.3)
for k in range(16):
    a = k / 16 * 2 * math.pi
    c = cyl('spoke', 0, 0, 0, 0.25, 20, rim, seg=6); c.parent = fw; c.rotation_euler = (0, a, 0)
    g = sph('fw_cab', 20 * math.cos(a), 20 * math.sin(a), 0, 1.6, M('fwc%d' % (k % 4), ['#e94f37', '#f6c90e', '#3a86ff', '#2ec4b6'][k % 4], 0.4))
    g.parent = fw; g.location = (20 * math.cos(a), 0, 20 * math.sin(a))
drive(fw, 'rotation_euler', 1, '2*pi*frame/%d*0.6' % NF)
boxes('fw_leg', [(sm.x + 40, sm.y - 30, sm.z, 1.2, 1.2, 24, 0)], [rim])
cyl('op_tower', sm.x - 60, sm.y + 40, sm.z, 3.0, 70, M('tower_w', '#e8e4da', 0.5), seg=12)
sph('op_tower_top', sm.x - 60, sm.y + 40, sm.z + 72, 7, M('tower_r', '#d1495b', 0.4), sz=0.5)
for i in range(14):
    x = sm.x + rnd.uniform(-160, 160); y = sm.y + rnd.uniform(-120, 120); z = hz(x, y)
    if z > 20: boxes('op_bld', [(x, y, z - 2, rnd.uniform(10, 24), rnd.uniform(10, 20), rnd.uniform(6, 12), 0, rnd.uniform(0, 90))],
                     [M('opb%d' % (i % 5), ['#f2e8cf', '#a7c957', '#ffd166', '#ef476f', '#8ecae6'][i % 5], 0.6)])
# the line: two cables, towers on the ground below
d = CB - CA; L = d.length; rz = math.degrees(math.atan2(d.y, d.x)); pitch = math.degrees(math.asin(d.z / L))
cab_m = M('cable', '#26292c', 0.5)
side = Vector((-math.sin(math.radians(rz)), math.cos(math.radians(rz)), 0))
for dy in (-5, 5):
    c = cyl('cable', 0, 0, 0, 0.06, L, cab_m, seg=4, axis='X')
    c.location = CA + side * dy + Vector((0, 0, 3.0)); c.rotation_euler = (0, -math.radians(pitch), math.radians(rz))
tw_m = M('tower_steel', '#dfe3e6', 0.4, metal=0.5)
for t in (0.12, 0.3, 0.48, 0.66, 0.84):
    p = CA + d * t; gz = hz(p.x, p.y)
    boxes('ctower', [(p.x, p.y, gz - 2, 2.2, 2.2, p.z - gz + 5, 0, rz), (p.x, p.y, p.z + 2.4, 2.0, 13, 0.9, 0, rz)], [tw_m])
CAB = []
for i, col in enumerate(['#e63946', '#ffb703', '#219ebc', '#2a9d8f', '#fb8500', '#8338ec']):
    a = K.asset('cabin%d' % i)
    body = M('cabin%d' % i, col, 0.3, coat=0.7)
    sph('cab', 0, 0, -3.2, 1.25, body, a, sz=1.05, seg=20)
    cyl('cwin', 0, 0, -3.55, 1.29, 0.6, M('glass_dark', '#1c2f3d', 0.08, coat=1.0), a, seg=20)   # window band all round (no 'eyes')
    cyl('roof', 0, 0, -2.2, 0.55, 0.3, M('cab_roof', '#f4f1ea', 0.4), a, seg=12)
    cyl('hanger', 0, 0, -1.95, 0.05, 2.0, M('steel', '#555a5e', 0.4, metal=1), a, seg=6)
    CAB.append(a)
for dy, ph, flip in ((-5, 0.0, False), (5, 0.5, True)):
    st = CA + side * dy + Vector((0, 0, 3.0)) + d / 2
    ln = lane(CAB, (st.x, st.y, st.z), rz, L, 120, sp=120, phase=ph, flip=flip)
    ln.rotation_euler = (0, -math.radians(pitch), math.radians(rz))
dn = d.normalized()
off = Vector((math.cos(math.radians(rz + 90)), math.sin(math.radians(rz + 90)), 0))
# the real span crosses open sea between t=0.45 and t=0.95 (DEM probe), so both shots sit there
pa = CA + d * 0.6
shot('cable_wide', 0.0, 1.6, pa + off * 20 - dn * 4 + Vector((0, 0, 17)), pa + dn * 26 + Vector((0, 0, -9)),
     pa + off * 18 + dn * 6 + Vector((0, 0, 16)), pa + dn * 36 + Vector((0, 0, -9)), lens=30, tilt=0.006)
p2 = CA + d * 0.52
shot('cable_close', 1.6, 3.4, p2 + off * 14 + Vector((0, 0, 3)), p2 + dn * 34 + Vector((0, 0, -16)),
     p2 + off * 13 + dn * 6 + Vector((0, 0, 3.5)), p2 + dn * 40 + Vector((0, 0, -16)), lens=26, tilt=0.010)

# ================================================================ SET B: desk (calendar + cake, ID card, phone)  origin (20000, 0)
OX = Vector((20000, 0, 0))
def B(x, y, z): return OX + Vector((x, y, z))
wood = M('desk', '#c89f73', 0.55)
boxes('desk', [(OX.x, OX.y, -0.05, 6, 4, 0.05, 0)], [wood])
boxes('wall', [(OX.x, OX.y + 1.4, -0.05, 6, 0.05, 3, 0)], [M('wall_mint', '#bfe3dc', 0.8)])
K.area_light(B(0.6, -1.2, 1.6), (50, 0, 20), 1.6, 160, '#fff4e6')
K.point(B(-0.7, -0.3, 0.9), 25, '#ffd8a8', 0.3)
# calendar: pages hinge at the top edge and flip 8 -> 9 -> 10 JAN
cal_base = boxes('cal_base', [(OX.x - 0.15, OX.y + 0.15, 0, 0.36, 0.12, 0.03, 0)], [M('cal_base', '#264653', 0.5)])
red = M('cal_red', '#d62828', 0.5); white = M('page', '#fbf8f1', 0.7); ink = M('ink', '#1d2d35', 0.5)
def page(day, wd, z_off, fl0, fl1):
    hinge = empty('cal_hinge', B(-0.15, 0.17 - z_off, 0.44))
    hinge.rotation_euler = (math.radians(-12), 0, 0)
    boxes('pg', [(0, 0, -0.40, 0.34, 0.004, 0.40, 0)], [white]).parent = hinge
    boxes('pg_top', [(0, -0.003, -0.10, 0.34, 0.004, 0.10, 0)], [red]).parent = hinge
    t1 = text('pg_m', 'JAN 1月', 0, -0.007, -0.05, 0.055, M('white_t', '#ffffff', 0.5), extrude=0.001); t1.parent = hinge
    t2 = text('pg_d', day, 0, -0.007, -0.24, 0.17, ink, extrude=0.002); t2.parent = hinge
    t3 = text('pg_w', wd, 0, -0.007, -0.36, 0.04, red, extrude=0.001); t3.parent = hinge
    if fl0 is not None:
        for f, a in ((fl0, -12), (fl1, 200)):
            hinge.rotation_euler = (math.radians(a), 0, 0); hinge.keyframe_insert('rotation_euler', index=0, frame=f)
    return hinge
page('10', 'SUN 星期日', 0.006, None, None)
page('9', 'SAT 星期六', 0.0, int(3.95 * FPS), int(4.25 * FPS))
page('8', 'FRI 星期五', -0.006, int(3.55 * FPS), int(3.85 * FPS))
# birthday cake with a "50" candle
cyl('plate', OX.x + 0.42, OX.y - 0.05, 0, 0.27, 0.02, M('plate', '#ffffff', 0.3), seg=32)
cyl('cake1', OX.x + 0.42, OX.y - 0.05, 0.02, 0.22, 0.12, M('cake_w', '#fff3e0', 0.6), seg=32)
cyl('cake2', OX.x + 0.42, OX.y - 0.05, 0.14, 0.15, 0.09, M('cake_p', '#f7a1c4', 0.6), seg=32)
for k in range(12):
    a = k / 12 * 2 * math.pi
    sph('berry', OX.x + 0.42 + 0.19 * math.cos(a), OX.y - 0.05 + 0.19 * math.sin(a), 0.145, 0.022, M('berry', '#d62828', 0.3))
c50 = text('c50', '50', OX.x + 0.42, OX.y - 0.05, 0.30, 0.13, M('candle', '#4cc9f0', 0.4), extrude=0.012)
for k, dx in enumerate((-0.035, 0.035)):
    fl = sph('flame', OX.x + 0.42 + dx, OX.y - 0.05, 0.395, 0.013, M('flame%d' % k, '#ffb703', 0.3, emit=12, ecol='#ffb347'), sz=1.8)
    drive(fl, 'scale', 2, '1+0.25*sin(frame*1.7+%d)' % k)
K.point(B(0.42, -0.05, 0.45), 2.0, '#ffb347', 0.02)
shot('calendar', 3.4, 5.3, B(0.05, -1.05, 0.55), B(0.12, 0.08, 0.26), B(0.1, -0.92, 0.52), B(0.14, 0.08, 0.26), lens=40, tilt=0.010, light='indoor')
# ID-style card: blank, no real data (photo block is a plain silhouette), slides in across the desk
card = empty('idcard', B(1.6, -0.2, 0.012))
boxes('id_body', [(0, 0, 0, 0.43, 0.27, 0.006, 0)], [M('id_card', '#d8eef0', 0.35, coat=0.6)], bevel=0.01).parent = card
boxes('id_band', [(0, 0.10, 0.006, 0.43, 0.05, 0.001, 0)], [M('id_band', '#e07a8f', 0.5)]).parent = card
boxes('id_photo', [(-0.13, -0.03, 0.006, 0.11, 0.14, 0.001, 0)], [M('id_photo', '#9fb7c0', 0.6)]).parent = card
sph('id_head', -0.13, -0.01, 0.006, 0.03, M('id_sil', '#6f8a95', 0.6), sz=0.08).parent = card
for k in range(3):
    boxes('id_line', [(0.07, -0.0 - k * 0.04, 0.006, 0.2, 0.012, 0.001, 0)], [M('id_line', '#9fb7c0', 0.6)]).parent = card
t = text('id_t', 'ID', 0.13, 0.10, 0.008, 0.035, M('white_t', '#ffffff', 0.5), rx=0, extrude=0.001); t.parent = card
for f, x, r in ((int(5.3 * FPS), 1.6, 25), (int(5.85 * FPS), 0.75, -8), (int(7.2 * FPS), 0.72, -10)):
    card.location.x = OX.x + x; card.rotation_euler.z = math.radians(r)
    card.keyframe_insert('location', index=0, frame=f); card.keyframe_insert('rotation_euler', index=2, frame=f)
coin = cyl('coin', OX.x + 1.05, OX.y + 0.12, 0, 0.06, 0.012, M('coin', '#c9b37e', 0.3, metal=0.9), seg=32)
shot('idcard', 5.3, 7.2, B(0.78, -0.55, 0.62), B(0.78, -0.12, 0.0), B(0.74, -0.5, 0.56), B(0.75, -0.13, 0.0), lens=42, tilt=0.008, light='indoor')
# phone with a generic ticket card + a SAVE bookmark that pulses
ph = empty('phone', B(-1.2, -0.1, 0.0)); ph.rotation_euler = (math.radians(-35), 0, math.radians(6))
boxes('ph_body', [(0, 0, 0, 0.36, 0.03, 0.74, 0)], [M('ph_body', '#1b1f24', 0.3, coat=0.8)], bevel=0.03).parent = ph
boxes('ph_screen', [(0, -0.016, 0.03, 0.33, 0.002, 0.68, 0)], [M('ph_screen', '#1f8fa0', 0.4, emit=1.2, ecol='#2aa6b8')]).parent = ph
boxes('ph_ticket', [(0, -0.019, 0.20, 0.28, 0.002, 0.40, 0)], [M('ph_ticket', '#fffaf0', 0.5, emit=0.9, ecol='#fffaf0')]).parent = ph
boxes('ph_stub', [(0, -0.020, 0.20, 0.28, 0.002, 0.08, 0)], [M('ph_red', '#e63946', 0.5, emit=0.9, ecol='#e63946')]).parent = ph
glow_ink = M('ph_ink', '#12303a', 0.5, emit=0.4, ecol='#12303a')
for s, z, sz in (('HK$50', 0.47, 0.085), ('TICKET 門票', 0.38, 0.032), ('On sale late Dec', 0.32, 0.03), ('12月底開賣', 0.285, 0.03)):
    tt = text('ph_t', s, 0, -0.022, z, sz, glow_ink, extrude=0.0005); tt.parent = ph
bm_ = empty('bookmark', (0.11, -0.024, 0.64)); bm_.parent = ph
boxes('bm', [(0, 0, -0.06, 0.05, 0.002, 0.08, 0)], [M('bm_y', '#ffd23f', 0.4, emit=1.5, ecol='#ffd23f')]).parent = bm_
drive(bm_, 'scale', 0, '1+0.18*abs(sin(frame*0.26))'); drive(bm_, 'scale', 2, '1+0.18*abs(sin(frame*0.26))')
K.point(B(-1.2, -0.6, 0.6), 6, '#e0fbfc', 0.2)
shot('phone', 7.2, 9.7, B(-1.1, -1.0, 0.62), B(-1.2, 0.1, 0.30), B(-1.14, -0.86, 0.58), B(-1.2, 0.1, 0.31), lens=45, tilt=0.008, light='indoor')

# ================================================================ SET C: MTR (South Island line), Exit B, footbridge to the gate   origin (40000, 0)
MX = Vector((40000, 0, 0))
def C_(x, y, z): return MX + Vector((x, y, z))
SIL = '#b5bd00'     # South Island line colour (lime)
boxes('plat_floor', [(MX.x, MX.y, -0.2, 120, 14, 0.2, 0)], [M('plat_floor', '#d9d6cf', 0.5)])
boxes('plat_edge', [(MX.x, MX.y + 4.6, 0, 120, 0.3, 0.005, 0)], [M('plat_yellow', '#f2c94c', 0.5)])
boxes('plat_ceiling', [(MX.x, MX.y, 4.2, 120, 14, 0.2, 0)], [M('ceil', '#f1efe9', 0.6)])
boxes('plat_wall', [(MX.x, MX.y - 7, 0, 120, 0.2, 4.2, 0)], [M('wall_sil', '#e9ecd2', 0.6)])
boxes('plat_band', [(MX.x, MX.y - 6.85, 2.3, 120, 0.05, 0.5, 0)], [M('sil_band', SIL, 0.5)])
for k in range(-8, 9):
    boxes('psd', [(MX.x + k * 6, MX.y + 5.2, 0, 0.25, 0.2, 2.6, 0)], [M('psd_frame', '#b9c0c4', 0.4, metal=0.5)])
    boxes('psd_glass', [(MX.x + k * 6 + 3, MX.y + 5.2, 0, 3.0 if k % 2 else 5.6, 0.04, 2.5, 0)], [M('psd_glass', '#cfe6ea', 0.05, transm=0.9)])
    K.area_light(C_(k * 6, 0, 4.05), (180, 0, 0), 1.2, 70, '#f6fbff')
tr = boxes('train', [(MX.x, MX.y + 7.2, 0.1, 100, 3.0, 3.4, 0)], [M('train_w', '#eef1f3', 0.35, coat=0.4)], bevel=0.2)
boxes('train_stripe', [(MX.x, MX.y + 5.68, 1.0, 100, 0.04, 0.35, 0)], [M('sil_stripe', SIL, 0.4)])
boxes('train_win', [(MX.x, MX.y + 5.68, 1.7, 100, 0.03, 0.9, 0)], [M('glass_dark', '#1c2f3d', 0.08, coat=1.0)])
text('plat_sign', '海洋公園 Ocean Park', MX.x - 6, MX.y - 6.8, 3.0, 0.42, M('sign_ink', '#1d2d35', 0.5), rz=0, extrude=0.01)
text('plat_sign2', '南港島綫 South Island Line', MX.x + 14, MX.y - 6.8, 3.0, 0.32, M('sil_ink', '#6b7000', 0.5), extrude=0.01)
walkers(PEOPLE, (MX.x + 10, MX.y + 2.2, 0), 180, 80, d=36, n_lanes=3, width=1.3, seed=21)
walkers(PEOPLE, (MX.x + 10, MX.y - 1.6, 0), 180, 80, d=30, n_lanes=2, width=1.3, seed=22)
shot('mtr', 9.7, 11.2, C_(-13, -4.5, 1.8), C_(-2, 3.2, 1.4), C_(-11, -4.5, 1.8), C_(0, 3.2, 1.4), lens=24, tilt=0.010, light='indoor')
# Exit B portal + escalator up to daylight (y offset -60)
EB = C_(0, -60, 0)
boxes('eb_floor', [(EB.x, EB.y, -0.2, 40, 30, 0.2, 0)], [M('plat_floor', '#d9d6cf', 0.5)])
boxes('eb_walls', [(EB.x - 6, EB.y + 4, 0, 0.3, 20, 4.5, 0), (EB.x + 6, EB.y + 4, 0, 0.3, 20, 4.5, 0)], [M('wall_sil', '#e9ecd2', 0.6)])
boxes('eb_ceiling', [(EB.x, EB.y + 4, 4.5, 12.3, 20, 0.2, 0)], [M('ceil', '#f1efe9', 0.6)])
boxes('eb_sign', [(EB.x, EB.y + 2.0, 3.0, 4.6, 0.12, 1.1, 0)], [M('exit_board', '#1d2d35', 0.4)])
boxes('eb_letter_bg', [(EB.x - 1.6, EB.y + 1.92, 3.12, 0.9, 0.05, 0.86, 0)], [M('exit_yel', '#ffd23f', 0.4, emit=0.6)])
text('eb_B', 'B', EB.x - 1.6, EB.y + 1.88, 3.55, 0.7, M('sign_ink', '#1d2d35', 0.5), extrude=0.01)
text('eb_t', '出口 Exit', EB.x + 0.6, EB.y + 1.92, 3.75, 0.36, M('white_e', '#ffffff', 0.5, emit=0.8), extrude=0.01)
text('eb_t2', '海洋公園 Ocean Park', EB.x + 0.6, EB.y + 1.92, 3.3, 0.24, M('white_e', '#ffffff', 0.5, emit=0.8), extrude=0.01)
for k in range(10):   # escalator steps rising to a bright opening
    boxes('esc', [(EB.x, EB.y + 9 + k * 0.6, k * 0.42, 2.0, 0.6, 0.42, 0)], [M('esc_steel', '#a9b1b6', 0.3, metal=0.7)])
boxes('eb_daylight', [(EB.x, EB.y + 15.2, 0, 11.6, 0.1, 9, 0)], [M('daylight', '#ffffff', 0.5, emit=4.0, ecol='#e8f6ff')])
for k in range(3):
    K.area_light(EB + Vector((0, 2 + k * 5, 4.3)), (180, 0, 0), 2.0, 140, '#f6fbff')
walkers(PEOPLE, (EB.x - 1.4, EB.y + 2, 0), 90, 24, d=30, n_lanes=2, width=1.2, seed=31)
walkers(PEOPLE, (EB.x + 2.0, EB.y + 2, 0), 90, 24, d=26, n_lanes=1, width=1.2, seed=32)
shot('exit_b', 11.2, 12.4, EB + Vector((0.4, -9.5, 1.7)), EB + Vector((0, 2.0, 2.2)), EB + Vector((0.3, -8.0, 1.7)), EB + Vector((0, 2.0, 2.3)), lens=26, tilt=0.008, light='indoor')
# footbridge to the main entrance gate (outdoor, y offset -200)
FB = C_(0, -260, 6)
boxes('fb_deck', [(FB.x, FB.y, FB.z - 0.3, 5, 70, 0.3, 0)], [M('fb_deck', '#cfc8bb', 0.6)])
boxes('fb_roof', [(FB.x, FB.y, FB.z + 3.6, 6, 70, 0.2, 0)], [M('fb_roof', '#f4f6f6', 0.4)])
for k in range(-6, 7):
    boxes('fb_post', [(FB.x - 2.8, FB.y + k * 5.5, FB.z, 0.15, 0.15, 3.6, 0), (FB.x + 2.8, FB.y + k * 5.5, FB.z, 0.15, 0.15, 3.6, 0)], [M('fb_post', '#2a9d8f', 0.4)])
boxes('fb_glass', [(FB.x - 2.8, FB.y, FB.z, 0.04, 70, 1.2, 0), (FB.x + 2.8, FB.y, FB.z, 0.04, 70, 1.2, 0)], [M('psd_glass', '#cfe6ea', 0.05, transm=0.9)])
boxes('fb_legs', [(FB.x, FB.y - 20, FB.z - 6.3, 1.2, 1.2, 6, 0), (FB.x, FB.y + 15, FB.z - 6.3, 1.2, 1.2, 6, 0)], [M('fb_post2', '#9aa5a8', 0.5)])
boxes('fb_ground', [(FB.x, FB.y + 20, FB.z - 6.5, 300, 260, 0.2, 0)], [M('plaza_tile', '#d7cdbd', 0.7)])
K.trees('fb_trees', [(FB.x + rnd.choice((-1, 1)) * rnd.uniform(9, 60), FB.y + rnd.uniform(-60, 120), FB.z - 6.3) for _ in range(90)], col='#4e8a3e', h=(5, 9), seed=9)
G = FB + Vector((0, 52, -6.3))     # main gate plaza
for gx in (-11, 11):
    cyl('gate_pillar', G.x + gx, G.y, G.z, 1.4, 10, M('gate_w', '#f7f3ea', 0.5), seg=16)
boxes('gate_beam', [(G.x, G.y, G.z + 9.5, 26, 2.4, 2.4, 0)], [M('gate_teal', '#1f8fa0', 0.4)], bevel=0.3)
text('gate_t', '海洋公園  OCEAN PARK', G.x, G.y - 1.25, G.z + 10.7, 1.15, M('white_t', '#ffffff', 0.5), extrude=0.05)
for k in range(9):
    sph('gate_ball', G.x - 12 + k * 3, G.y - 1.3, G.z + 9.3, 0.35, M('gb%d' % (k % 3), ['#e63946', '#ffd23f', '#3bceac'][k % 3], 0.4))
for k in range(6):
    sph('fb_hill', G.x + rnd.uniform(-260, 260), G.y + rnd.uniform(260, 420), G.z - 60, rnd.uniform(110, 190), lm, sz=0.75, seg=32)
walkers(PEOPLE, (FB.x - 0.9, FB.y, FB.z), 90, 70, d=36, n_lanes=3, width=0.9, seed=41)
walkers(PEOPLE, (G.x, G.y - 14, G.z), 90, 30, d=24, n_lanes=5, width=2.0, seed=42)
shot('footbridge', 12.4, 13.6, FB + Vector((0.6, -28, 1.8)), FB + Vector((0, 40, 2.8)), FB + Vector((0.6, -24, 1.8)), FB + Vector((0, 44, 2.9)), lens=28, tilt=0.006)

# ================================================================ SET D: Waterfront Plaza at dusk, 8 m tree, Santa, families   origin (60000, 0)
PX = Vector((60000, 0, 0))
def P_(x, y, z): return PX + Vector((x, y, z))
boxes('pz_ground', [(PX.x, PX.y, -0.2, 160, 160, 0.2, 0)], [M('pz_tile', '#cbbfae', 0.6)])
K.water('pz_sea', 1200, 900, '#23506b', z=-1.0, wave=0.3, scale=0.05, x=PX.x, y=PX.y + 520, speed=6)
for k in range(5):
    sph('pz_hill', PX.x + (k - 2) * 220 + rnd.uniform(-40, 40), PX.y + 900, -80, rnd.uniform(160, 240), M('dusk_hill', '#2f4b3c', 0.9), sz=0.8, seg=32)
tree_g = M('xtree', '#1f5e3a', 0.7)
for k, (r, h, z) in enumerate(((2.9, 3.2, 0.6), (2.3, 2.8, 2.9), (1.7, 2.4, 4.8), (1.0, 2.0, 6.4))):
    cyl('xtree%d' % k, PX.x, PX.y, z, r, h, tree_g, seg=24, r2=0.15)
cyl('xtrunk', PX.x, PX.y, 0, 0.5, 0.7, M('trunk', '#6b4a32', 0.8))
star = sph('xstar', PX.x, PX.y, 8.75, 0.45, M('star', '#ffd23f', 0.3, emit=6, ecol='#ffd166'), seg=12)
drive(star, 'scale', 2, '1+0.12*sin(frame*0.3)')
BULB = [M('bulb%d' % k, c, 0.3, emit=8, ecol=c) for k, c in enumerate(('#ffd166', '#ff6b6b', '#ffffff', '#8be9fd'))]
for k, m in enumerate(BULB):    # twinkle: each colour group pulses on its own phase
    nd = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    fc = nd.driver_add('default_value'); fc.driver.expression = '5+5*abs(sin(frame*0.21+%d))' % (k * 2)
rb = random.Random(5)
for i in range(240):
    z = rb.uniform(0.8, 7.6); rr = (1 - (z - 0.6) / 8.2) * 2.95 + 0.05; a = rb.uniform(0, 2 * math.pi)
    sph('bulb', PX.x + rr * math.cos(a), PX.y + rr * math.sin(a), z, 0.07, BULB[i % 4], seg=8)
for i in range(10):
    a = i / 10 * 2 * math.pi + 0.3
    boxes('gift', [(PX.x + 3.5 * math.cos(a), PX.y + 3.5 * math.sin(a), 0, 0.6, 0.6, 0.5, 0, rb.uniform(0, 90))],
          [M('gift%d' % (i % 3), ['#e63946', '#ffd23f', '#3a86ff'][i % 3], 0.5)])
K.point(P_(0, -4, 3), 400, '#ffcf8a', 1.5)
for k in range(-3, 4):    # warm lamp posts and a light arch along the front
    x = PX.x + k * 9
    cyl('lp', x, PX.y - 14, 0, 0.12, 4.5, M('lp', '#2b2d42', 0.4))
    sph('lp_lamp', x, PX.y - 14, 4.6, 0.32, M('lamp_warm', '#ffd8a8', 0.3, emit=10, ecol='#ffcf8a'))
    K.point((x, PX.y - 14, 4.4), 120, '#ffcf8a', 0.3)
for k in range(30):
    a = k / 29 * math.pi
    sph('arch_b', PX.x - 12 * math.cos(a), PX.y - 22, 6 * math.sin(a) + 0.5, 0.12, BULB[k % 4], seg=8)
# generic Santa figurine (no character, no face detail), waving
sa = empty('santa', P_(4.6, -5.5, 0)); sa.rotation_euler.z = math.radians(-20)
red_s = M('santa_red', '#c1121f', 0.6); wht = M('santa_white', '#f8f9fa', 0.8)
for nm, (x, y, z, r, h, m, r2) in {'s_legs': (0, 0, 0, 0.22, 0.8, M('boots', '#1b1b1b', 0.6), None), 's_body': (0, 0, 0.75, 0.42, 0.75, red_s, 0.3),
                                   's_belt': (0, 0, 1.0, 0.43, 0.1, M('belt', '#1b1b1b', 0.5), None), 's_hat': (0, 0, 1.78, 0.2, 0.42, red_s, 0.02)}.items():
    cyl(nm, x, y, z, r, h, m, seg=16, r2=r2).parent = sa
sph('s_head', 0, 0, 1.66, 0.19, M('skin0', '#f1c9a5', 0.6)).parent = sa
sph('s_beard', 0, -0.08, 1.55, 0.2, wht, sz=1.2).parent = sa
sph('s_pom', 0, 0, 2.22, 0.07, wht).parent = sa
cyl('s_trim', 0, 0, 1.76, 0.21, 0.07, wht, seg=16).parent = sa
arm = empty('s_arm', (0.4, 0, 1.38)); arm.parent = sa
cyl('s_armc', 0, 0, 0, 0.08, 0.55, red_s, seg=10).parent = arm
sph('s_glove', 0, 0, 0.58, 0.09, wht).parent = arm
drive(arm, 'rotation_euler', 1, '0.5+0.45*sin(frame*0.42)')
cyl('s_arm2', -0.44, 0, 0.9, 0.08, 0.5, red_s, seg=10).parent = sa
walkers(FAM, (PX.x + 30, PX.y - 9, 0), 180, 60, d=24, n_lanes=3, width=1.5, seed=51)
walkers(FAM, (PX.x - 30, PX.y + 7, 0), 0, 60, d=22, n_lanes=2, width=1.5, seed=52)
K.crowd(FAM, (PX.x + 2.5, PX.y - 8.5, PX.x + 7.5, PX.y - 6.2), 9, seed=53, rz=90)
shot('plaza_wide', 13.6, 15.3, P_(-6, -30, 5.5), P_(0, 0, 4.0), P_(-4, -27, 5.0), P_(0, 0, 4.2), lens=32, tilt=0.008, light='dusk')
shot('tree_close', 15.3, 16.9, P_(-2.2, -6.8, 2.2), P_(0, 0, 5.8), P_(-1.4, -6.2, 2.4), P_(0, 0, 6.4), lens=24, tilt=0.006, light='dusk')
shot('santa', 16.9, 18.4, P_(2.9, -8.1, 2.7), P_(4.6, -5.5, 1.1), P_(3.3, -7.7, 2.6), P_(4.6, -5.5, 1.15), lens=30, tilt=0.010, light='dusk')

# ================================================================ SET E: Old Hong Kong street + kindergarten; six ride robots   origin (80000, 0)
SX = Vector((80000, 0, 0))
K.street('oh_street', SX.x - 60, SX.x + 60, SX.y - 6, SX.y + 6)
K.tong_lau_row('oh_row_l', SX.x - 60, 120, SX.y + 9, side=1, seed=61, floors=(3, 4))
K.tong_lau_row('oh_row_r', SX.x - 60, 46, SX.y - 9, side=-1, seed=62, floors=(3, 4))
KG = Vector((SX.x + 12, SX.y - 10, 0))   # the kindergarten facade (pastel, flowers, plain sign)
boxes('kg_bld', [(KG.x, KG.y - 5, 0, 18, 10, 8.5, 0)], [M('kg_wall', '#fff1c1', 0.7)])
boxes('kg_band', [(KG.x, KG.y - 0.02, 3.6, 18, 0.1, 0.4, 0)], [M('kg_pink', '#f7a1c4', 0.6)])
boxes('kg_door', [(KG.x, KG.y + 0.02, 0, 2.6, 0.1, 2.8, 0)], [M('kg_door', '#6fb3b8', 0.5)])
for k in (-6, -3, 3, 6):
    boxes('kg_win', [(KG.x + k, KG.y + 0.02, 1.2, 1.8, 0.1, 1.6, 0), (KG.x + k, KG.y + 0.02, 5.0, 1.8, 0.1, 1.6, 0)], [M('kg_glass', '#bde0fe', 0.1, coat=1)])
boxes('kg_sign', [(KG.x, KG.y + 0.1, 6.9, 8.2, 0.12, 1.4, 0)], [M('kg_sign', '#ffffff', 0.5)])
_t = text('kg_t', '幼稚園', KG.x, KG.y + 0.18, 7.6, 1.0, M('kg_ink', '#d1495b', 0.5), extrude=0.03); _t.rotation_euler.z += math.pi
_t = text('kg_t2', 'KINDERGARTEN', KG.x, KG.y + 0.18, 4.0, 0.36, M('kg_ink2', '#3a86ff', 0.5), extrude=0.02); _t.rotation_euler.z += math.pi
for k in range(14):
    sph('kg_flower', KG.x - 8.5 + k * 1.3, KG.y + 0.5, 0.4, 0.28, M('fl%d' % (k % 3), ['#ff006e', '#ffbe0b', '#fb5607'][k % 3], 0.5))
boxes('kg_bunting', [(KG.x, KG.y + 0.3, 8.6, 18, 0.05, 0.08, 0)], [M('rope', '#555555', 0.6)])
for k in range(12):
    f = sph('flag', KG.x - 8 + k * 1.45, KG.y + 0.32, 8.35, 0.26, M('bf%d' % (k % 4), ['#e63946', '#ffd23f', '#3bceac', '#3a86ff'][k % 4], 0.5), sz=1.4, seg=6)
    sway(f, 0, f.location.x, 0.06, cycles=9, ph=k)
walkers(FAM, (SX.x + 40, SX.y - 4.6, 0), 180, 80, d=26, n_lanes=2, width=1.0, seed=71)
walkers(FAM, (SX.x - 40, SX.y + 5, 0), 0, 80, d=24, n_lanes=2, width=1.0, seed=72)
shot('kindergarten', 18.4, 20.2, KG + Vector((-7, 13, 2.4)), KG + Vector((0.5, 0, 5.0)), KG + Vector((-4.5, 12, 2.6)), KG + Vector((0.5, 0, 5.1)), lens=26, tilt=0.008)
# six giant robots built from classic ride parts (mine-train car, cable-car cabin, coaster car, teacup, ferris cab, flume log)
RB = Vector((SX.x, SX.y - 80, 0))
boxes('rb_ground', [(RB.x, RB.y, -0.2, 120, 60, 0.2, 0)], [M('pz_tile', '#cbbfae', 0.6)])
for k in range(5):
    sph('rb_hill', RB.x + (k - 2) * 120, RB.y + 260, -40, rnd.uniform(90, 140), lm, sz=0.8, seg=32)
RC = ['#e63946', '#ffb703', '#219ebc', '#2a9d8f', '#fb8500', '#8338ec']
for i in range(6):
    r0 = empty('robot%d' % i, (RB.x + (i - 2.5) * 7.0, RB.y, 0)); col = M('rb%d' % i, RC[i], 0.35, coat=0.5)
    steel = M('rb_steel', '#9aa5a8', 0.3, metal=0.8)
    for lx in (-0.8, 0.8):
        boxes('rb_leg', [(lx, 0, 0, 0.7, 0.9, 2.4, 0)], [steel]).parent = r0
        boxes('rb_foot', [(lx, -0.2, 0, 1.0, 1.4, 0.4, 0)], [col]).parent = r0
    if i % 3 == 0:   # torso = mine-train car with wheels
        boxes('rb_torso', [(0, 0, 2.4, 2.8, 1.8, 1.9, 0)], [col], bevel=0.12).parent = r0
        for wx in (-1, 1): cyl('rb_wheel', wx, -0.95, 2.6, 0.38, 0.2, M('tyre', '#222222', 0.7), seg=16, axis='Y').parent = r0
    elif i % 3 == 1:  # torso = coaster car
        boxes('rb_torso', [(0, 0, 2.4, 2.6, 2.0, 1.6, 0), (0, -0.3, 4.0, 2.6, 1.2, 0.5, 0)], [col], bevel=0.2).parent = r0
    else:            # torso = flume log
        cyl('rb_torso', 0, 0, 2.4, 1.2, 2.0, col, seg=16).parent = r0
    # head = a cable-car cabin
    sph('rb_head', 0, 0, 5.2, 0.9, M('rbh%d' % i, RC[(i + 2) % 6], 0.3, coat=0.7), sz=1.05, seg=16).parent = r0
    boxes('rb_visor', [(0, -0.7, 5.0, 1.4, 0.3, 0.5, 0)], [M('glass_dark', '#1c2f3d', 0.08, coat=1.0)]).parent = r0
    cyl('rb_ant', 0, 0, 6.0, 0.05, 0.8, steel, seg=6).parent = r0
    sph('rb_ant_l', 0, 0, 6.85, 0.14, M('rb_led', '#ff595e', 0.3, emit=5)).parent = r0
    for s_ in (-1, 1):
        sh_ = empty('rb_arm', (s_ * 1.7, 0, 4.0)); sh_.parent = r0
        boxes('rb_armc', [(0, 0, -2.0, 0.6, 0.6, 2.0, 0)], [steel]).parent = sh_
        boxes('rb_hand', [(0, 0, -2.5, 0.9, 0.8, 0.5, 0)], [col]).parent = sh_
        if i == 2 and s_ == 1:      # the waving one
            drive(sh_, 'rotation_euler', 1, '-2.4+0.45*sin(frame*0.45)')
        else:
            drive(sh_, 'rotation_euler', 0, '0.08*sin(frame*0.12+%d)' % (i * 2 + s_))
walkers(FAM, (RB.x + 30, RB.y - 9, 0), 180, 70, d=24, n_lanes=3, width=1.4, seed=81)
shot('robots', 20.2, 22.0, RB + Vector((-10, -30, 4.5)), RB + Vector((0, 0, 3.6)), RB + Vector((-6, -27, 4.0)), RB + Vector((0, 0, 3.7)), lens=30, tilt=0.008)

# ================================================================ SET F: ticket booth (the cheat sheet sits on its board)   origin (100000, 0)
TX = Vector((100000, 0, 0))
boxes('tb_ground', [(TX.x, TX.y, -0.2, 200, 200, 0.2, 0)], [M('pz_tile', '#cbbfae', 0.6)])
boxes('tb_kiosk', [(TX.x, TX.y, 0, 8, 3.4, 3.0, 0)], [M('tb_body', '#1f8fa0', 0.5)], bevel=0.08)
for k in range(3):
    boxes('tb_window', [(TX.x - 2.6 + k * 2.6, TX.y - 1.72, 1.1, 1.8, 0.05, 1.3, 0)], [M('glass_dark', '#1c2f3d', 0.08, coat=1.0)])
boxes('tb_counter', [(TX.x, TX.y - 1.9, 1.0, 8.2, 0.5, 0.12, 0)], [M('tb_white', '#f7f3ea', 0.5)])
boxes('tb_board', [(TX.x, TX.y - 1.0, 3.0, 7.8, 0.3, 6.6, 0)], [M('tb_board', '#fff8ec', 0.6)], bevel=0.05)
boxes('tb_board_frame', [(TX.x, TX.y - 0.92, 2.9, 8.4, 0.25, 6.9, 0)], [M('tb_red', '#d62828', 0.5)], bevel=0.05)
for k in range(9):   # striped scalloped canopy on top of the board
    cyl('tb_canopy', TX.x - 4.0 + k * 1.0, TX.y - 1.3, 9.75, 0.52, 0.5, M('tbc%d' % (k % 2), ['#d62828', '#ffffff'][k % 2], 0.5), seg=12, axis='Y')
boxes('tb_roof', [(TX.x, TX.y - 0.7, 9.9, 8.8, 1.6, 0.4, 0)], [M('tb_red', '#d62828', 0.5)])
text('tb_title', '售票處 TICKETS', TX.x, TX.y - 1.55, 10.85, 0.7, M('white_t', '#ffffff', 0.5), extrude=0.04)
boxes('tb_title_bg', [(TX.x, TX.y - 1.45, 10.3, 7.0, 0.1, 1.1, 0)], [M('tb_red', '#d62828', 0.5)])
for k, x in enumerate((-5.2, 5.2)):
    for j in range(3):
        b = sph('balloon', TX.x + x + j * 0.45 - 0.45, TX.y - 1.5, 8.6 + j * 0.5, 0.42, M('bal%d' % ((k + j) % 3), ['#e63946', '#ffd23f', '#3bceac'][(k + j) % 3], 0.3, coat=0.6), sz=1.2)
        sway(b, 0, b.location.x, 0.15, cycles=5, ph=j + k * 3)
        cyl('bal_str', TX.x + x + j * 0.45 - 0.45, TX.y - 1.5, 4.0, 0.01, 4.2 + j * 0.5, M('rope', '#555555', 0.6), seg=4)
K.area_light(TX + Vector((0, -12, 9)), (60, 0, 0), 8, 900, '#fff4e6')
walkers(FAM, (TX.x - 2.0, TX.y - 4.8, 0), 0, 50, d=8, n_lanes=1, width=1.0, seed=91)      # the queue shuffles forward
walkers(FAM, (TX.x + 30, TX.y - 10, 0), 180, 70, d=22, n_lanes=3, width=1.6, seed=92)
K.trees('tb_trees', [(TX.x + rnd.choice((-1, 1)) * rnd.uniform(9, 40), TX.y + rnd.uniform(4, 40), 0) for _ in range(40)], col='#4e8a3e', h=(5, 9), seed=19)
shot('booth', 22.0, NF / FPS, TX + Vector((0, -24.5, 5.6)), TX + Vector((0, -1, 6.1)), TX + Vector((0, -23.2, 5.6)), TX + Vector((0, -1, 6.1)), lens=36, tilt=0.004)

# ================================================================ camera: keyed shots, light keyed per shot
cd = bpy.data.cameras.new('Cam'); cd.sensor_width = 36; cd.clip_start = 0.02; cd.clip_end = 30000
cam = link(bpy.data.objects.new('Cam', cd)); tgt = empty('CamTarget'); sc.camera = cam
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_blades = 6
bg = sc.world.node_tree.nodes['Background']
def key_const(ob, path, f):
    ob.keyframe_insert(path, frame=f)
for (nm, t0, t1, c0, l0, c1, l1, lens, tilt, light) in SHOTS:
    f0 = int(round(t0 * FPS)); f1 = max(f0, int(round(t1 * FPS)) - 1)
    for f, c, l in ((f0, c0, l0), (f1, c1, l1)):
        cam.location = c; tgt.location = l; cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f)
        cd.lens = lens; cd.keyframe_insert('lens', frame=f)
        dist = (Vector(c) - Vector(l)).length
        cd.dof.aperture_fstop = max(0.02, (lens / 1000.0) / (2 * max(tilt, 1e-4) * dist)); cd.dof.keyframe_insert('aperture_fstop', frame=f)
        bg.inputs[1].default_value = {'day': 1.0, 'dusk': 0.16, 'indoor': 0.35}[light]; bg.inputs[1].keyframe_insert('default_value', frame=f)
        SUN.data.energy = {'day': 3.4, 'dusk': 0.05, 'indoor': 0.6}[light]; SUN.data.keyframe_insert('energy', frame=f)
for idb in (cam, tgt, cd, sc.world.node_tree, SUN.data):
    ad = idb.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT' if fc.data_path.endswith(('aperture_fstop', 'default_value', 'energy', 'lens')) else 'LINEAR'
K.finish()
sc_ = K.setup_render(SPP, passes=False); sc_.render.resolution_percentage = PCT
sc_.view_settings.exposure = -0.2
sc_.render.image_settings.file_format = 'PNG'; sc_.render.image_settings.color_mode = 'RGB'
sc_.render.filepath = os.path.join(HERE, 'pass', 'img_')
sc.render.fps = FPS
json_out = [dict(name=s[0], t0=s[1], t1=s[2], light=s[9]) for s in SHOTS]
import json; json.dump(json_out, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)
out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(HERE, 'scene.blend')
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, 'shots', len(SHOTS))
sc.frame_end = 687
