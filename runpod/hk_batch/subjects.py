"""HK render library - scene builders. Each build_<id>() makes the scene and returns meta.
Order and ranking live in HK_LIBRARY_LIST.md and ORDER below."""
import bpy, math, os, re, random
from mathutils import Vector
import mini as K
from mini import M, boxes, cyl, sph, text, lane, walkers, place, empty, world, sun, camera, point, water

ORDER = ['harbour_day', 'tram_street', 'map_base', 'mtr_platform', 'bus_street', 'taxi_minibus', 'street_night',
         'dim_sum', 'dragons_back', 'beach_bay', 'peak_tram', 'xmas_square', 'night_market', 'island_pier',
         'escalator', 'airport_a21', 'temple_incense', 'harbour_night', 'lanterns_cny', 'lanterns_midautumn',
         'cable_car']


def ll(lon, lat):
    return ((lon - 114.17) * K.KX_, (lat - 22.29) * 110574.0)


K.KX_ = 111320.0 * math.cos(math.radians(22.29))


# ---------------------------------------------------------------- 1 harbour (day / night)
def _harbour(night):
    world('night' if night else 'day', 1.0, rot=200)
    sun(48, 210, 0.4 if night else 3.2, '#9fb3ff' if night else '#fff1dc')
    tm = K.tower_mat('tower_n' if night else 'tower', night, litfrac=0.3)
    K.city('central', 'central', (-3200, -1900, 2600, -150), tm, dem='harbour', z0=1.0)
    K.city('tst', 'tst', (-1300, 250, 1300, 1700), tm, dem='harbour', z0=1.0)
    K.terrain('land', 'harbour', K.land_mat(sea_z=1.0), clip=(-6000, -5000, 6000, 4000))
    water('sea', 16000, 16000, '#163f52' if night else '#2a7187', z=1.0, wave=0.35, scale=0.02)
    fer = K.ferry_asset(); jk = K.junk_asset()
    a = Vector(ll(114.1612, 22.2869)); b = Vector(ll(114.1688, 22.2937))
    d = b - a; rz = math.degrees(math.atan2(d.y, d.x)); mid = (a + b) / 2
    lane([fer], (mid.x - 40, mid.y + 40, 1.0), rz, d.length + 300, 140, bob=0.0)
    lane([fer], (mid.x + 40, mid.y - 40, 1.0), rz + 180, d.length + 300, 140, phase=0.5)
    lane([jk], (mid.x, mid.y + 60, 1.0), 0, 3000, 60)
    if night:
        for i in range(30):
            point((random.uniform(-2500, 1500), random.uniform(-900, -300), random.uniform(5, 40)), 600, '#ffd59a', 3)
    cam = camera((-150, 520, 230), (mid.x - 250, mid.y - 380, 60), lens=38, tilt=0.010, sway_amp=(12, 8, 0))
    return {'far': 6000, 'title': 'Victoria Harbour + Star Ferry' + (' (night)' if night else ''),
            'data': ['osm', 'terrain', 'polyhaven'] if not night else ['osm', 'terrain']}


def build_harbour_day():
    return _harbour(False)


def build_harbour_night():
    return _harbour(True)


# ---------------------------------------------------------------- 2 tram street
def _hk_street(night=False, tram=True, seed=4):
    yc = K.street('road', -170, 170, -11, 11, tram=tram, night=night)
    K.tong_lau_row('rowN', -170, 340, 11, 1, night, seed)
    K.tong_lau_row('rowS', -170, 340, -11, -1, night, seed + 1)
    K.lamp_posts(-160, 160, 8.6, 30, night)
    K.railings(-170, 170, 8.0); K.railings(-170, 170, -8.0)
    ppl = K.people_assets(8)
    walkers(ppl[:4], (0, 9.6, 0.15), 0, 340, 4.8, n_lanes=2, width=0.9, seed=1)
    walkers(ppl[4:], (0, -9.6, 0.15), 180, 340, 4.8, n_lanes=2, width=0.9, seed=2)
    return ppl


def build_tram_street():
    world('day', 1.0, rot=120); sun(52, 140, 3.4)
    _hk_street(False, True)
    t1 = K.tram_asset('tram_g'); t2 = K.tram_asset('tram_ad', body='#1f6b3a', ad='#d9473b')
    lane([t1, t2], (0, -2.2, 0.0), 0, 340, 68)
    lane([t2, t1], (0, 2.2, 0.0), 180, 340, 68, phase=0.3)
    taxi = K.car_asset('taxi_red', '#c8102e', '#c9c4b8', sign=True)
    lane([taxi], (0, -6.0, 0), 0, 340, 85); lane([taxi], (0, 6.0, 0), 180, 340, 85, phase=0.5)
    K.overhead_wires(-170, 170, (-2.2, 2.2), 6.4)
    camera((62, -5, 30), (-10, 0, 2.0), lens=30, tilt=0.02, sway_amp=(1.2, 0.8, 0))
    return {'far': 400, 'title': 'Ding Ding tram street', 'data': ['procedural']}


# ---------------------------------------------------------------- 3 map base
def build_map_base():
    world('day', 1.1, rot=40); sun(55, 200, 3.0)
    tm = K.tower_mat('tower_map', False, floor_h=6, bay=5)
    K.city('central', 'central', (-4000, -2500, 3000, -100), tm, dem='harbour', z0=1.0)
    K.city('tst', 'tst', (-1500, 200, 1500, 2000), tm, dem='harbour', z0=1.0)
    t = K.terrain('land', 'island', K.land_mat('land_map', '#a6c48a', '#6f9a5a', '#b6ad95', sand='#e8dcb5', sea_z=1.0))
    if t is None:
        K.terrain('land', 'harbour', K.land_mat(sea_z=1.0))
    water('sea', 30000, 30000, '#5fb3c9', z=1.0, wave=0.2, scale=0.01, rough=0.15)
    camera((-600, -9500, 6500), (-200, -600, 0), lens=55, tilt=0.006, sway_amp=(150, 0, 60))
    return {'far': 25000, 'title': 'HK Island + Kowloon miniature map base (route overlays)', 'data': ['osm', 'terrain', 'polyhaven']}


# ---------------------------------------------------------------- 4 MTR platform
def build_mtr_platform():
    world('night', 0.15)
    tile = M('mtr_tile', '#2b6fb3', 0.35); wall = M('mtr_wall', '#e9ecee', 0.4); floor = M('mtr_floor', '#b9b4ab', 0.5)
    boxes('plat', [(0, -2, -0.3, 120, 8.6, 0.3, 0), (0, 5.5, -1.3, 120, 5.0, 0.3, 0), (0, -6.4, 0, 120, 0.3, 4.6, 1),
                   (0, -6.2, 1.2, 120, 0.06, 1.4, 2), (0, 8.2, -1.3, 120, 0.3, 5.9, 1), (0, 8.0, 1.0, 120, 0.06, 1.6, 2)],
          [floor, wall, tile])
    boxes('tunnel', [(0, 1, -3, 140, 30, 0.2, 0), (0, 10, -3, 140, 0.3, 14, 0), (0, -8, -3, 140, 0.3, 3.0, 0)], [M('tunnel', '#15181b', 0.9)])
    # platform screen doors
    items = []
    for i in range(-24, 25):
        x = i * 2.4
        items.append((x, 2.35, 0, 0.12, 0.2, 2.4, 0))
    items.append((0, 2.35, 2.4, 116, 0.25, 0.4, 1))
    boxes('psd', items, [M('psd_frame', '#c8ccd0', 0.3, metal=0.8), M('psd_head', '#22313a', 0.4)])
    boxes('psd_glass', [(0, 2.35, 0.1, 116, 0.03, 2.25, 0)], [M('psd_glass', '#dff2ff', 0.03, transm=1.0)])
    sign = M('mtr_sign_txt', '#ffffff', 0.4)
    for x in (-30, 0, 30):
        boxes('nameplate', [(x, -6.15, 2.3, 9, 0.05, 1.4, 0)], [M('mtr_name', '#1d3f73', 0.4)])
        text('nm', '中環  Central', x, -6.1, 3.0, 0.6, sign, rx=90, rz=0)
        text('nm2', '中環  Central', x, 7.95, 1.8, 0.7, sign, rx=90, rz=180)
    boxes('bench', [(x, -5.2, 0, 3.0, 0.6, 0.45, 0) for x in (-20, -8, 12, 24)], [M('bench', '#9aa1a6', 0.3, metal=0.7)])
    boxes('yellow', [(0, 1.7, 0.0, 116, 0.25, 0.005, 0)], [M('paint_y', '#f0c419', 0.6)])
    for x in range(-50, 55, 10):
        K.area_light((x, 0, 6), (0, 0, 0), 4, 450, '#f4f8ff')
        K.area_light((x, 5.5, 6), (0, 0, 0), 3, 250, '#f4f8ff')
    car = K.mtr_car_asset('mtr_isl', '#2b6fb3')
    lane([car], (0, 5.5, -1.0), 0, 22.5 * 10, 22.5, z=0.0)
    ppl = K.people_assets(8)
    K.crowd(ppl, (-30, -3.5, 30, 1.2), 40, rz=90, seed=4)
    walkers(ppl, (0, -1.0, 0), 0, 100, 4.8, n_lanes=1, seed=8)
    camera((10, -14, 11), (-2, 1.5, 1.2), lens=30, tilt=0.02, sway_amp=(0.8, 0.4, 0))
    return {'far': 80, 'title': 'MTR platform + train (cutaway)', 'data': ['procedural']}


# ---------------------------------------------------------------- 5 double-decker bus street
def build_bus_street():
    world('day', 1.0, rot=60); sun(45, 80, 3.3)
    K.street('road', -170, 170, -12, 12, tram=False)
    tm = K.tower_mat('tower_bus', False)
    K.city('blkN', 'none', (-170, 22, 170, 70), tm, h_scale=0.6)
    K.city('blkS', 'none', (-170, -70, 170, -22), tm, h_scale=0.6)
    boxes('pave', [(0, 17, -0.2, 340, 10, 0.35, 0), (0, -17, -0.2, 340, 10, 0.35, 0)], [M('pave', '#bdb6aa', 0.85)])
    K.trees('trees', [(x, -14.0, 0.15) for x in range(-160, 170, 14)] + [(x, 14.0, 0.15) for x in range(-153, 170, 14)])
    kmb = K.bus_asset('bus_kmb', '#d8262e', '#f3efe2', '#f4f1ea'); ctb = K.bus_asset('bus_ctb', '#f6c900', '#e8562a', '#f4f1ea')
    lane([kmb, ctb], (0, -4, 0), 0, 340, 85)
    lane([ctb, kmb], (0, 4, 0), 180, 340, 85, phase=0.4)
    shel = M('shelter', '#5d6b70', 0.4, metal=0.6)
    boxes('stop', [(20, 10.3, 0.15, 12, 0.1, 2.6, 1), (20, 9.4, 2.7, 12, 2.2, 0.12, 0), (14.3, 9.4, 0.15, 0.12, 0.12, 2.6, 0), (25.7, 9.4, 0.15, 0.12, 0.12, 2.6, 0)],
          [shel, M('shelter_ad', '#f2f0ea', 0.5, emit=0.4)])
    text('stopname', '巴士站', 20, 10.2, 2.0, 0.6, M('stop_txt', '#1e4f7a', 0.4), rx=90, rz=180)
    ppl = K.people_assets(8)
    K.crowd(ppl, (15, 8.2, 25, 9.4), 9, z=0.15, rz=-90)
    walkers(ppl, (0, -10, 0.15), 0, 340, 4.8, seed=5)
    camera((-58, -9, 26), (10, 0, 2.5), lens=30, tilt=0.02, sway_amp=(1.2, 0.8, 0))
    return {'far': 400, 'title': 'Double-decker buses (KMB red, Citybus yellow) + stop', 'data': ['procedural']}


# ---------------------------------------------------------------- 6 taxis + minibus
def build_taxi_minibus():
    world('day', 1.0, rot=10); sun(50, 30, 3.3)
    K.street('road', -170, 170, -14, 14, tram=False)
    tm = K.tower_mat('tower_tx', False)
    K.city('blkN', 'none', (-170, 24, 170, 70), tm, h_scale=0.5)
    boxes('pave', [(0, 19, -0.2, 340, 10, 0.35, 0), (0, -19, -0.2, 340, 10, 0.35, 0)], [M('pave', '#bdb6aa', 0.85)])
    red = K.car_asset('taxi_red', '#c8102e', '#c9c4b8', sign=True)
    grn = K.car_asset('taxi_green', '#2e9b4a', '#f2f2ee', sign=True)
    blu = K.car_asset('taxi_blue', '#3aa0d8', '#f2f2ee', sign=True)
    rmb = K.minibus_asset('minibus_red', '#d42a2a'); gmb = K.minibus_asset('minibus_green', '#2c8a4b')
    lane([red, rmb, grn, red], (0, -8.5, 0), 0, 340, 85)
    lane([red, blu, gmb], (0, -4.5, 0), 0, 340, 85, phase=0.5)
    lane([red, rmb, red], (0, 4.5, 0), 180, 340, 85, phase=0.2)
    lane([gmb, red, grn], (0, 8.5, 0), 180, 340, 85, phase=0.7)
    # taxi rank
    for i in range(5):
        place(red, (-20 + i * 5.4, -12.4, 0), 0)
    boxes('rank', [(-30, -15.5, 0.15, 0.12, 0.12, 3.0, 0), (-30, -15.5, 2.4, 0.1, 1.8, 0.7, 1)],
          [M('lamp_post', '#5f6b6d', 0.5, metal=0.4), M('rank_sign', '#f2f2ee', 0.4)])
    text('ranktxt', '的士站 TAXI', -29.9, -15.5, 2.75, 0.3, M('rank_txt', '#c8102e', 0.4), rx=90, rz=90)
    ppl = K.people_assets(8)
    walkers(ppl, (0, -17, 0.15), 0, 340, 4.8, n_lanes=2, seed=6)
    walkers(ppl, (0, 17, 0.15), 180, 340, 4.8, n_lanes=2, seed=7)
    camera((26, -44, 30), (-6, -2, 1.5), lens=34, tilt=0.02, sway_amp=(1.2, 0.8, 0))
    return {'far': 400, 'title': 'Red/green/blue taxis + red/green minibus + taxi rank', 'data': ['procedural']}


# ---------------------------------------------------------------- 7 street at night (signboards)
def build_street_night():
    world('night', 1.0)
    sun(40, 120, 0.08, '#9fb3ff')
    _hk_street(True, False, seed=9)
    taxi = K.car_asset('taxi_red', '#c8102e', '#c9c4b8', sign=True); rmb = K.minibus_asset('minibus_red', '#d42a2a')
    lane([taxi, rmb, taxi], (0, -4, 0), 0, 340, 60)
    lane([taxi, taxi, rmb], (0, 4, 0), 180, 340, 60, phase=0.5)
    camera((-58, 3, 24), (10, 0, 4), lens=28, tilt=0.02, sway_amp=(1.0, 0.6, 0))
    return {'far': 400, 'title': 'Old street at night, painted signboards (warm, no neon)', 'data': ['procedural']}


# ---------------------------------------------------------------- 8 dim sum table
def _steamer(c, x, y, kind, r=0.09):
    bam = M('bamboo', '#c9a36a', 0.7); bam2 = M('bamboo_d', '#a8814a', 0.7)
    cyl('st', x, y, 0.0, r, 0.05, bam, c, seg=28)
    cyl('st_in', x, y, 0.045, r * 0.92, 0.006, M('paper', '#efe6d0', 0.8), c, seg=28)
    cyl('st_rim', x, y, 0.0, r * 1.02, 0.008, bam2, c, seg=28)
    pos = [(0, 0)] if kind == 'bao' and r < 0.1 else [(math.cos(a) * r * 0.48, math.sin(a) * r * 0.48) for a in [i * TAU3 for i in range(3)]] + [(0, 0)]
    if kind == 'bao':
        pos = [(math.cos(a) * r * 0.42, math.sin(a) * r * 0.42) for a in [i * TAU3 for i in range(3)]]
    for (dx, dy) in pos:
        px, py = x + dx, y + dy
        if kind == 'siumai':
            cyl('sm', px, py, 0.05, 0.022, 0.035, M('siumai', '#f0c14a', 0.45), c, seg=14, r2=0.019)
            cyl('sm_top', px, py, 0.084, 0.017, 0.004, M('siumai_pork', '#d9b48a', 0.6), c, seg=12)
            sph('roe', px, py, 0.09, 0.006, M('roe', '#f2621f', 0.3), c)
        elif kind == 'hargow':
            sph('hg', px, py, 0.05, 0.026, M('hargow', '#f3efe6', 0.25, transm=0.4), c, sz=0.85)
        elif kind == 'bao':
            sph('bao', px, py, 0.05, 0.034, M('bao', '#fbf7ef', 0.6), c, sz=0.8)


TAU3 = 2 * math.pi / 3


def build_dim_sum():
    world('soft', 0.6, rot=30)
    K.area_light((0.6, -0.6, 1.6), (35, 0, 45), 1.2, 160, '#fff0dc'); K.area_light((-0.9, 0.5, 1.2), (-35, 0, -120), 1.5, 50, '#dfe8ff')
    cyl('table', 0, 0, -0.04, 0.8, 0.04, M('cloth', '#f6f3ec', 0.85), seg=48)
    boxes('floor', [(0, 0, -0.9, 6, 6, 0.1, 0)], [M('carpet', '#7a2a2a', 0.9)])
    cyl('tableleg', 0, 0, -0.85, 0.08, 0.82, M('wood', '#5a3a22', 0.6), seg=12)
    lazy = empty('lazy_susan', (0, 0, 0.0))
    turn = K.asset('turntable')
    cyl('glass', 0, 0, 0.0, 0.42, 0.012, M('lazy_glass', '#e7f1ef', 0.05, transm=0.9), turn, seg=48)
    n = 3   # arrangement is 3-fold symmetric -> 120 deg turn per loop is seamless
    kinds = ['siumai', 'bao', 'tart', 'siumai', 'bao', 'tart']
    _steamer(turn, 0, 0, 'hargow')
    for i, k in enumerate(kinds):
        a = i * TAU / 6
        x, y = math.cos(a) * 0.29, math.sin(a) * 0.29
        if k == 'tart':
            cyl('plate', x, y, 0.012, 0.1, 0.01, M('plate', '#ffffff', 0.2), turn, seg=32)
            for j in range(3):
                b = j * TAU3; tx, ty = x + math.cos(b) * 0.045, y + math.sin(b) * 0.045
                cyl('crust', tx, ty, 0.022, 0.034, 0.022, M('crust', '#d9a14a', 0.6), turn, seg=20, r2=0.04)
                cyl('custard', tx, ty, 0.04, 0.031, 0.006, M('custard', '#f4c430', 0.25, coat=0.5), turn, seg=20)
        else:
            _steamer(turn, x, y + 0.0, k)
    pl = place(turn, (0, 0, 0.0), 0, parent=lazy)
    drive(lazy, 'rotation_euler', 2, '%.6f*frame/%d' % (TAU / n, K.NF))
    tea = M('teapot', '#f2f2f0', 0.15, coat=0.6)
    sph('teapot', 0.55, 0.32, 0.0, 0.09, tea, sz=0.85); cyl('spout', 0.62, 0.38, 0.03, 0.012, 0.09, tea, seg=8)
    for i in range(5):
        a = i * TAU / 5 + 0.3
        x, y = math.cos(a) * 0.62, math.sin(a) * 0.62
        cyl('cup', x, y, 0.0, 0.03, 0.04, tea, seg=16)
        cyl('teaw', x, y, 0.035, 0.026, 0.002, M('tea', '#8a4b16', 0.05), seg=16)
        cyl('chop', x * 1.1, y * 1.1 + 0.03, 0.006, 0.004, 0.24, M('chopstick', '#e9d8b4', 0.5), seg=6, axis='X', rot=a + 1.4)
    boxes('order', [(0.45, -0.45, 0.0, 0.18, 0.12, 0.002, 0, 20)], [M('order_card', '#f6f0d8', 0.7)])
    text('ordtxt', '點心紙', 0.45, -0.45, 0.003, 0.03, M('ord_txt', '#c9302c', 0.5), rx=0, rz=20, extrude=0.0005)
    camera((0.9, -0.95, 0.85), (0.0, 0.0, 0.03), lens=55, tilt=0.025, sway_amp=(0.03, 0.02, 0))
    return {'far': 4, 'title': 'Dim sum table: siu mai, har gow, char siu bao, egg tarts, tea', 'data': ['procedural']}


TAU = 2 * math.pi
drive = K.drive


# ---------------------------------------------------------------- 9 Dragon's Back
def _gpx(path, bbox):
    """Longest contiguous run of the track inside bbox (keeps the real walking order)."""
    runs = []; cur = []; last = -2
    try:
        s = open(path).read()
        for i, (lat, lon) in enumerate(re.findall(r'lat="([\d.]+)"\s+lon="([\d.]+)"', s)):
            lat, lon = float(lat), float(lon)
            if bbox[0] <= lon <= bbox[2] and bbox[1] <= lat <= bbox[3]:
                if i != last + 1 and cur:
                    runs.append(cur); cur = []
                cur.append(ll(lon, lat)); last = i
        if cur:
            runs.append(cur)
    except Exception:
        pass
    return max(runs, key=len) if runs else []


def _path_curve(name, pts3, mat, width=1.2):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts3) - 1)
    for i, p in enumerate(pts3):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    cu.bevel_depth = width / 2; cu.bevel_resolution = 1
    ob = bpy.data.objects.new(name, cu); ob.data.materials.append(mat); K.link(ob)
    return ob


def _follow(assets, curve, n_per, z=0.0):
    """Hikers on a path: per asset n_per evenly spaced copies; each moves exactly one spacing
    (1/n_per of the path) per loop => seamless."""
    cu = curve.data; cu.use_path = True; cu.path_duration = K.NF
    for j, a in enumerate(assets):
        for i in range(n_per):
            e = place(a, (0, 0, z))
            c = e.constraints.new('FOLLOW_PATH'); c.target = curve; c.use_fixed_location = True; c.use_curve_follow = True
            c.forward_axis = 'FORWARD_X'
            off = (i + (j + 0.5) / len(assets)) / n_per
            fc = c.driver_add('offset_factor'); fc.driver.expression = '(%.6f + %.8f*frame/%d) %% 1.0' % (off, 1.0 / n_per, K.NF)
            for m in list(fc.modifiers):
                fc.modifiers.remove(m)


def build_dragons_back():
    world('day', 1.15, rot=300); sun(40, 300, 3.4)
    D = K.load_json('dem_dragons.json')
    t = K.terrain('land', 'dragons', K.land_mat('land_hill', '#8fae5e', '#6b8f45', '#b5a98a', sand='#e5d6ae', sea_z=1.0), z_scale=1.0, sink=1.4)
    water('sea', 16000, 16000, '#2b8aa0', z=1.0, wave=0.3, scale=0.03, x=7400, y=-6000)
    here = os.path.dirname(os.path.abspath(__file__))
    pts = _gpx(os.path.join(K.REPO, 'hk/third_party/data/hk-trails-gpx/Hong-Kong-Trail-track.gpx'), (114.2385, 22.2272, 114.2448, 22.2430))
    if len(pts) < 10:
        pts = [ll(114.2405 + 0.004 * math.sin(i / 8), 22.232 + i * 0.0004) for i in range(40)]
    # thin + drape
    th = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - th[-1][0], p[1] - th[-1][1]) > 6:
            th.append(p)
    p3 = [(x, y, (K.dem_height(D, x, y) if D else 200) + 0.4) for x, y in th]
    plen = sum((Vector(p3[i + 1]) - Vector(p3[i])).length for i in range(len(p3) - 1))
    path = _path_curve('trail', p3, M('trail', '#efe0b8', 0.95), 2.0)
    ppl = K.people_assets(6, scale=1.0)
    _follow(ppl[:2], path, max(2, int(plen / 25)))   # ~25 m apart per walker type, 25 m per loop (timelapse)
    lo = min(p3, key=lambda p: p[1]); mid = p3[len(p3) // 2]
    camera((lo[0] + 60, lo[1] - 420, lo[2] + 260), (mid[0], mid[1], mid[2]), lens=40, tilt=0.008, sway_amp=(10, 6, 0))
    return {'far': 5000, 'title': "Dragon's Back ridge, HK Trail stage 8 (real terrain + real trail line)", 'data': ['terrain', 'gpx', 'polyhaven'],
            'trail_len_m': round(plen)}


# ---------------------------------------------------------------- 10 beach
def build_beach_bay():
    world('day', 1.2, rot=120); sun(55, 150, 3.6)
    D = K.load_json('dem_cove.json')
    K.terrain('land', 'cove', K.land_mat('land_cove', '#8fae5e', '#5f8a40', '#b0a58a', sand='#f0e2b8', sea_z=1.0), sink=1.4)
    cx, cy = ll(114.1965, 22.2368)
    water('sea', 12000, 12000, '#2fa3b5', z=1.0, wave=0.5, scale=0.06, speed=2, x=cx, y=cy)
    # find shoreline south of the beach centre
    sy = cy
    if D:
        for k in range(200):
            if K.dem_height(D, cx, cy - k * 3) <= 1.4:
                sy = cy - k * 3; break
    sand_z = 1.6 if D else 1.0
    if not D:
        boxes('sand', [(cx, sy + 40, 0.0, 400, 80, 1.6, 0)], [M('sand', '#f0e2b8', 0.9)])
    rnd = random.Random(4)
    cols = ['#e85d75', '#f0c419', '#2f6fb0', '#ffffff', '#3b8f5a', '#f08a24']
    umb = []
    for i in range(22):
        ux, uy = cx + rnd.uniform(-160, 160), sy + rnd.uniform(6, 30)
        uz = (K.dem_height(D, ux, uy) if D else sand_z)
        uz = max(uz, 1.2)
        c = rnd.choice(cols)
        cyl('pole', ux, uy, uz, 0.03, 2.2, M('upole', '#eeeeee', 0.4), seg=6)
        cyl('umb', ux, uy, uz + 2.0, 1.2, 0.4, M('umb_' + c, c, 0.6), seg=12, r2=0.05)
        boxes('towel', [(ux + 1, uy, uz, 1.0, 1.9, 0.02, 0, rnd.uniform(0, 180))], [M('towel_' + c, c, 0.9)])
    ppl = K.people_assets(8)
    for i in range(40):
        px, py = cx + rnd.uniform(-170, 170), sy + rnd.uniform(-4, 30)
        pz = max(K.dem_height(D, px, py) if D else sand_z, 0.5)
        place(rnd.choice(ppl), (px, py, pz), rnd.uniform(0, 360))
    floats = K.asset('float'); sph('f', 0, 0, 0, 0.35, M('float_o', '#f2621f', 0.4), floats)
    for i in range(30):
        e = place(floats, (cx - 180 + i * 12, sy - 70 + math.sin(i / 3) * 6, 1.0))
        K.sway(e, 2, 1.0, 0.12, 2, ph=i * 0.7)
    tower = M('lifeguard', '#f6f2e7', 0.5)
    boxes('lg', [(cx, sy + 18, sand_z, 2.4, 2.4, 3.2, 0), (cx, sy + 18, sand_z + 3.2, 3.0, 3.0, 0.3, 1)], [tower, M('lg_roof', '#d9473b', 0.5)])
    camera((cx + 120, sy - 330, 150), (cx - 10, sy + 20, 2), lens=40, tilt=0.012, sway_amp=(6, 4, 0))
    return {'far': 4000, 'title': 'Beach bay (Repulse Bay terrain) - umbrellas, shark-net floats, lifeguard tower', 'data': ['terrain', 'polyhaven']}


# ---------------------------------------------------------------- 11 Peak Tram + view
def build_peak_tram():
    world('day', 1.1, rot=30); sun(45, 40, 3.2)
    D = K.load_json('dem_harbour.json')
    tm = K.tower_mat('tower', False)
    K.city('central', 'central', (-3200, -1900, 2600, -150), tm, dem='harbour', z0=1.0)
    K.city('mid', 'midlevels', (-2400, -2000, -800, -600), tm, dem='harbour', z0=1.0)
    K.city('tst', 'tst', (-1300, 250, 1300, 1700), tm, dem='harbour', z0=1.0)
    K.terrain('land', 'harbour', K.land_mat('land_peak', '#7fa35a', '#4f7a3a', '#9a937c', sea_z=1.0), clip=(-6000, -5000, 6000, 4000))
    water('sea', 16000, 16000, '#2a7187', z=1.0, wave=0.3, scale=0.02)
    a = Vector(ll(114.1497, 22.2711)); b = Vector(ll(114.1593, 22.2786))
    za = (K.dem_height(D, a.x, a.y) if D else 390) + 2; zb = (K.dem_height(D, b.x, b.y) if D else 30) + 2
    d = b - a; L2 = d.length; pitch = math.degrees(math.atan2(zb - za, L2))
    rz = math.degrees(math.atan2(d.y, d.x))
    # visible track segment near the top: 220 m long, tram climbs (moving towards a)
    seg = 220.0
    u = d.normalized(); s0 = a + u * 90
    zs0 = za + (zb - za) * (90 / L2)
    cen = s0 + u * seg / 2; zc = zs0 + (zb - za) * (seg / 2 / L2)
    track = boxes('track', [(0, 0, -0.6, seg + 40, 3.4, 0.6, 0)] + [(0, dy, 0, seg + 40, 0.12, 0.15, 1) for dy in (-0.75, 0.75)],
                  [M('trackbed', '#8c8579', 0.9), M('rail_steel', '#8c9094', 0.3, metal=1.0)])
    track.location = (cen.x, cen.y, zc); track.rotation_euler = (0, -math.radians(pitch), math.radians(rz))
    # piers under the track
    for k in range(-5, 6):
        p = cen + u * k * 20; pz = zc + (zb - za) * (k * 20 / L2)
        g = K.dem_height(D, p.x, p.y) if D else pz - 10
        if pz - g > 1:
            cyl('pier', p.x, p.y, g - 2, 0.6, pz - g + 1.4, M('concrete', '#b9b4aa', 0.8), seg=8)
    pt = K.peak_tram_asset()
    lanep = lane([pt], (cen.x, cen.y, zc + 0.05), rz + 180, seg + 40, (seg + 40) / 2)
    lanep.rotation_euler = (0, math.radians(pitch), math.radians(rz + 180))
    for side in (-1, 1):
        for k in range(2):
            p = cen + u * side * (seg / 2 + 10)
            boxes('portal', [(p.x, p.y, (zc + (zb - za) * (side * (seg / 2 + 10) / L2)) - 1, 14, 6, 6, 0, rz)], [M('portal', '#7d7a72', 0.8)])
    look = cen + u * 600
    camera((s0.x - u.y * 60 - u.x * 40, s0.y + u.x * 60 - u.y * 40, zs0 + 55), (look.x, look.y, zc - 160), lens=30, tilt=0.008, sway_amp=(3, 2, 0))
    return {'far': 6000, 'title': 'Peak Tram on the slope + view to Central and the harbour', 'data': ['osm', 'terrain', 'polyhaven']}


# ---------------------------------------------------------------- 12 Christmas Statue Square
def build_xmas_square():
    world('night', 1.0); sun(40, 0, 0.06, '#9fb3ff')
    tm = K.tower_mat('tower_n', True, litfrac=0.55)
    cx, cy = ll(114.1597, 22.2805)
    K.city('central', 'central', (cx - 900, cy - 700, cx + 900, cy + 700), tm, dem='harbour', z0=1.0, min_h=12)
    boxes('plaza', [(cx, cy, 0.6, 160, 140, 0.6, 0)], [M('plaza', '#c8bfb0', 0.6)])
    # LegCo / old Supreme Court (stylised)
    stone = M('granite', '#e7e1d3', 0.6)
    bx, by = cx + 55, cy - 10
    boxes('legco', [(bx, by, 1.2, 40, 30, 12, 0), (bx, by, 13.2, 42, 32, 1.2, 0), (bx, by, 14.4, 16, 16, 4, 0)], [stone])
    sph('dome', bx, by, 18.4, 7, M('dome', '#6f8f85', 0.5, metal=0.3), sz=0.9)
    for i in range(10):
        cyl('col', bx - 21, by - 13.5 + i * 3, 1.2, 0.6, 12, stone, seg=12)
    # tree
    tg = M('xtree', '#1f5a34', 0.7)
    tx, ty = cx - 10, cy
    for i, (r, z) in enumerate(((9, 1.2), (7.5, 6), (6, 10.5), (4.5, 14.5), (3, 18))):
        cyl('tier', tx, ty, z, r, 6, tg, seg=24, r2=0.6)
    sph('star', tx, ty, 24.6, 1.1, M('star', '#ffd97a', 0.3, emit=12, ecol='#ffd97a'))
    rnd = random.Random(9)
    bulbs = [K.asset('bulb%d' % k) for k in range(3)]
    for k, bc in enumerate(bulbs):
        bm = bpy.data.materials.new('bulb_m%d' % k); bm.use_nodes = True
        p = bm.node_tree.nodes['Principled BSDF']; col = K.hexc(['#ffd59a', '#ffb36b', '#fff2d6'][k])
        p.inputs['Base Color'].default_value = col; p.inputs['Emission Color'].default_value = col
        fc = p.inputs['Emission Strength'].driver_add('default_value')
        fc.driver.expression = '6 + 5*sin(%.3f + 4*pi*frame/%d)' % (k * 2.1, K.NF)
        sph('b', 0, 0, 0, 0.22, bm, bc, seg=8)
    for i in range(240):
        z = rnd.uniform(1.6, 22); r = 9 - (z - 1.2) * 0.37 + 0.25; a = rnd.uniform(0, TAU)
        place(bulbs[i % 3], (tx + math.cos(a) * r, ty + math.sin(a) * r, z))
    point((tx, ty - 14, 8), 6000, '#ffcf8a', 2)
    # gift boxes, lamp posts, fountains
    gc = ['#c9302c', '#f0c419', '#2e8b57', '#f2f2ee']
    boxes('gifts', [(tx + rnd.uniform(-12, 12), ty + rnd.uniform(-12, 12), 1.2, s, s, s, rnd.randint(0, 3), rnd.uniform(0, 90))
                    for s in [rnd.uniform(1.2, 2.6) for _ in range(14)]], [M('gift%d' % i, c, 0.5) for i, c in enumerate(gc)])
    for k in range(8):
        a = k * TAU / 8; x, y = tx + math.cos(a) * 30, ty + math.sin(a) * 30
        cyl('lp', x, y, 1.2, 0.12, 6, M('lamp_post', '#5f6b6d', 0.5, metal=0.4), seg=8)
        sph('lpg', x, y, 7.4, 0.45, M('lamp_globe', '#fff1d2', 0.3, emit=8, ecol='#ffd59a'))
    ppl = K.people_assets(8)
    walkers(ppl, (tx, ty - 22, 1.2), 0, 160, 4.8, n_lanes=2, seed=4)
    walkers(ppl, (tx, ty + 22, 1.2), 180, 160, 4.8, n_lanes=2, seed=5)
    K.crowd(ppl, (tx - 18, ty - 16, tx + 18, ty - 11), 26, z=1.2, rz=90)
    camera((tx - 40, ty - 75, 40), (tx + 6, ty, 9), lens=34, tilt=0.025, sway_amp=(2, 1.5, 0))
    return {'far': 2000, 'title': 'Christmas tree at Statue Square (WinterFest style), night', 'data': ['osm', 'terrain']}


# ---------------------------------------------------------------- 13 night market + temple
def build_night_market():
    world('night', 1.0); sun(40, 0, 0.05, '#9fb3ff')
    K.street('road', -120, 120, -7, 7, night=True, kerb=1.5)
    K.tong_lau_row('rowN', -120, 240, 7, 1, True, 21, floors=(4, 7))
    K.tong_lau_row('rowS', -120, 240, -7, -1, True, 22, floors=(4, 7))
    rnd = random.Random(5)
    can = [M('canvas_r', '#b3262a', 0.8), M('canvas_g', '#2e6b48', 0.8), M('canvas_b', '#2b4f7a', 0.8), M('canvas_w', '#e9e4d8', 0.8)]
    goods = [M('goods_%d' % i, c, 0.6) for i, c in enumerate(['#f0c419', '#e85d75', '#7ec4cf', '#f08a24', '#ffffff', '#8a6fd1'])]
    items = []; gitems = []
    for side in (-1, 1):
        for i in range(-16, 17):
            x = i * 3.4; y = side * 2.2
            items.append((x, y, 2.3, 3.2, 2.6, 0.08, rnd.randint(0, 3)))
            gitems.append((x, y, 0, 3.0, 2.0, 0.85, 0))
            for k in range(4):
                gitems.append((x - 1.2 + k * 0.8, y + rnd.uniform(-0.6, 0.6), 0.85, 0.6, 0.5, rnd.uniform(0.1, 0.4), 1 + rnd.randint(0, 5)))
            for (dx, dy) in ((-1.55, -1.25), (1.55, -1.25), (-1.55, 1.25), (1.55, 1.25)):
                items.append((x + dx, y + dy, 0, 0.06, 0.06, 2.3, 4))
    boxes('canopy', items, can + [M('stall_pole', '#555a5e', 0.4, metal=0.6)])
    boxes('stall_goods', gitems, [M('stall_table', '#6b4a32', 0.7)] + goods)
    bulb = K.asset('bulb'); sph('b', 0, 0, 0, 0.12, M('warm_bulb', '#ffd59a', 0.3, emit=14, ecol='#ffc27a'), bulb, seg=8)
    for side in (-1, 1):
        for i in range(-55, 56):
            place(bulb, (i * 1.0, side * 2.2 + side * 1.2, 2.25 - 0.18 * abs(math.sin(i * math.pi / 3.4))))
        for i in range(-16, 17, 2):
            point((i * 3.4, side * 2.2, 2.0), 120, '#ffc27a', 0.4)
    # temple at the end of the street (Tin Hau style)
    red = M('temple_red', '#a8322d', 0.6); grn = M('temple_tile', '#3c6e57', 0.5); stone = M('temple_stone', '#cfc6b3', 0.7)
    tx = -62
    boxes('temple', [(tx, 0, 0, 12, 16, 6, 0), (tx + 6.1, 0, 0, 0.3, 4, 3.6, 1), (tx, 0, 6, 13.5, 17.5, 0.5, 2)], [stone, red, grn])
    boxes('ridge', [(tx, 0, 8.4, 1.2, 17.5, 0.8, 0)], [grn])
    for s in (-1, 1):
        rf = boxes('roof', [(0, 0, 0, 7.6, 17.5, 0.35, 0)], [grn])
        rf.location = (tx + s * 3.3, 0, 7.0); rf.rotation_euler = (0, math.radians(s * 22), 0)
    text('tname', '天后廟', tx + 6.3, 0, 4.4, 0.9, M('gold', '#e0b04a', 0.3, metal=0.8, emit=0.6), rx=90, rz=90)
    for y in (-3, 3):
        cyl('tpillar', tx + 6.6, y, 0, 0.3, 5.5, red, seg=10)
    ppl = K.people_assets(8)
    walkers(ppl, (0, 0, 0), 0, 240, 4.8, n_lanes=3, width=0.9, seed=11)
    walkers(ppl, (0, 0.4, 0), 180, 240, 4.8, n_lanes=2, width=0.9, seed=12)
    camera((34, -2, 14), (-14, 0, 2.2), lens=30, tilt=0.02, sway_amp=(0.8, 0.5, 0))
    return {'far': 300, 'title': 'Night market stalls (Temple Street style) + Tin Hau temple, warm light', 'data': ['procedural']}


# ---------------------------------------------------------------- 14 outlying island pier
def _hills(name, cx, cy, n=7, seed=3, col='#6b8f45'):
    rnd = random.Random(seed)
    for i in range(n):
        r = rnd.uniform(120, 260)
        sph(name, cx + rnd.uniform(-400, 400), cy + rnd.uniform(-60, 200), -r * 0.55, r, K.land_mat('land_isl', '#86a85a', col, '#9a937c', sand='#e8dcb5'), sz=0.6, seg=24)


def build_island_pier():
    world('day', 1.1, rot=250); sun(42, 250, 3.3)
    water('sea', 8000, 8000, '#2f8fa5', z=0.0, wave=0.4, scale=0.05)
    _hills('hill', 0, 260, 8)
    boxes('shore', [(0, 70, -2, 500, 60, 3.2, 0)], [M('promenade', '#cfc6b3', 0.8)])
    rnd = random.Random(8)
    vh = [M('vh_%d' % i, c, 0.6) for i, c in enumerate(['#f2efe6', '#f3d9a4', '#cfe0d6', '#f2c6b4', '#d9e3ea'])]
    items = []
    for i in range(26):
        x = -230 + i * 18 + rnd.uniform(-2, 2)
        items.append((x, 80 + rnd.uniform(0, 14), 1.2, 9, 9, 3 * rnd.randint(2, 3), rnd.randint(0, 4)))
    boxes('village', items, vh, bevel=0.1)
    boxes('pier', [(0, 20, -1.0, 12, 80, 2.2, 0), (0, -18, -1.0, 40, 10, 2.2, 0), (0, -18, 1.2, 36, 6, 4.5, 1), (0, -18, 5.7, 40, 9, 0.5, 2)],
          [M('pier_c', '#bdb6aa', 0.8), M('pier_hall', '#f2efe6', 0.5), M('pier_roof', '#2c7a5a', 0.5)])
    text('piertxt', '碼頭 PIER', 0, -22.6, 4.6, 1.2, M('pier_txt', '#2c7a5a', 0.4), rx=90, rz=180)
    # ferry (bobbing, docked)
    fer = K.asset('island_ferry')
    boxes('hull', [(0, 0, -1.2, 32, 8, 2.6, 0), (0, 0, 1.4, 26, 7, 2.6, 1), (0, 0, 4.0, 18, 6, 2.0, 1), (0, 0, 1.6, 26.2, 7.2, 0.4, 2)],
          [M('ferry_hull', '#f2f2ee', 0.4), M('ferry_upper', '#f6f6f2', 0.4), M('ferry_stripe', '#1f5fa8', 0.4)], fer, bevel=0.4)
    boxes('fwin', [(0, s * 3.52, 2.1, 22, 0.04, 1.2, 0) for s in (-1, 1)] + [(0, s * 3.02, 4.5, 14, 0.04, 1.0, 0) for s in (-1, 1)],
          [M('glass_dark', '#203241', 0.08, coat=1.0)], fer)
    fe = place(fer, (24, -28, 0), 0)
    K.sway(fe, 2, 0.0, 0.25, 1); K.sway(fe, 0, 0.0, 0.02, 1, ph=1, path='rotation_euler')
    samp = K.asset('sampan'); boxes('sh', [(0, 0, -0.4, 7, 2.2, 1.0, 0), (-1, 0, 0.6, 3, 2.0, 1.1, 1)], [M('sampan', '#7a5a3a', 0.7), M('sampan_roof', '#3d6b8a', 0.6)], samp, bevel=0.3)
    for i in range(10):
        e = place(samp, (-120 + i * 18 + rnd.uniform(-4, 4), -10 + rnd.uniform(-30, 20), 0), rnd.uniform(0, 360))
        K.sway(e, 2, 0.0, 0.15, 1, ph=i); K.sway(e, 1, 0.0, 0.04, 1, ph=i * 1.3, path='rotation_euler')
    ppl = K.people_assets(8)
    walkers(ppl, (0, 10, 1.2), 90, 70, 4.8, n_lanes=2, width=1.2, seed=3)
    K.trees('trees', [(rnd.uniform(-240, 240), rnd.uniform(96, 110), 1.2) for _ in range(30)], h=(5, 10))
    bik = K.asset('bike'); cyl('wheel', 0, 0, 0.35, 0.35, 0.05, M('tyre', '#1d1d1f', 0.8), bik, seg=12, axis='Y'); cyl('wheel', 1.1, 0, 0.35, 0.35, 0.05, M('tyre', '#1d1d1f', 0.8), bik, seg=12, axis='Y')
    boxes('frame', [(0.55, 0, 0.5, 1.1, 0.05, 0.4, 0)], [M('bike_red', '#c9302c', 0.4)], bik)
    for i in range(14):
        place(bik, (-60 + i * 0.7, 56, 1.2), 90)
    camera((70, -120, 55), (0, 20, 4), lens=34, tilt=0.02, sway_amp=(2, 1.5, 0))
    return {'far': 2000, 'title': 'Outlying island ferry pier (Cheung Chau / Lamma / Peng Chau style)', 'data': ['procedural']}


# ---------------------------------------------------------------- 15 Mid-Levels escalator
def build_escalator():
    world('day', 1.0, rot=80); sun(55, 70, 3.0)
    pitch = 14.0; L = 120.0
    tp = math.tan(math.radians(pitch))
    road = boxes('slope', [(0, 0, -0.4, L + 40, 14, 0.4, 0)], [M('road', '#55595e', 0.7)])
    road.rotation_euler = (0, -math.radians(pitch), 0)
    rnd = random.Random(5)
    # tong lau steps along the slope
    for side in (-1, 1):
        x = -L / 2 - 20
        while x < L / 2 + 20:
            w = rnd.choice([8, 10, 12]); h = rnd.randint(6, 14) * 3.1 if side > 0 else rnd.randint(1, 2) * 3.1
            zb = x * tp
            boxes('blk', [(x + w / 2, side * 14, zb - 6, w - 0.3, 14, h + 6, 0)], [K.tower_mat('tong_d', False, floor_h=3.1, bay=1.7)])
            x += w
    for ob in bpy.data.objects:
        if ob.name.startswith('blk') and ob.type == 'MESH':
            a = ob.data.attributes.new('bcol', 'FLOAT_COLOR', 'FACE') if 'bcol' not in ob.data.attributes else ob.data.attributes['bcol']
            c = K.hexc(rnd.choice(K.PASTEL))
            for d in a.data:
                d.color = c
    # escalator bridge: deck + glass + roof canopy, on the slope at height 5 m
    tube = K.asset('esc_frame')
    boxes('deck', [(0, 0, 4.6, L + 20, 3.0, 0.5, 0), (0, 1.55, 5.1, L + 20, 0.08, 1.1, 1), (0, -1.55, 5.1, L + 20, 0.08, 1.1, 1),
                   (0, 0, 7.9, L + 20, 3.6, 0.15, 2), (0, 0, 5.05, L + 20, 1.1, 0.06, 3)],
          [M('esc_deck', '#c9ccce', 0.4, metal=0.5), M('esc_glass', '#d7eef2', 0.05, transm=0.8), M('esc_roof', '#2f7a68', 0.5), M('esc_tread', '#4f5559', 0.4, metal=0.6)], tube)
    for k in range(-6, 7):
        boxes('posts', [(k * 10, s * 1.7, 5.1, 0.12, 0.12, 2.8, 0) for s in (-1, 1)], [M('esc_post', '#2f7a68', 0.5)], tube)
        cyl('col', k * 10, 0, -6, 0.45, 10.8, M('concrete', '#b9b4aa', 0.8), tube, seg=10)
    fr = place(tube, (0, 0, 0)); fr.rotation_euler = (0, -math.radians(pitch), 0)
    ppl = K.people_assets(6)
    root = lane(ppl[:3], (0, -0.2, 5.1), 0, L + 20, 3.0, z=0.0, pitch=pitch, seed=2)
    root2 = lane(ppl[3:], (0, 0.25, 5.1), 0, L + 20, 3.0, z=0.0, pitch=pitch, seed=3, phase=0.5)
    for ob in bpy.data.objects:
        if ob.name.startswith('lane') and ob.type == 'EMPTY' and ob.location.z == 0:
            pass
    camera((-26, -36, 26), (6, 0, 6 + 6 * tp), lens=30, tilt=0.02, sway_amp=(1, 0.8, 0))
    return {'far': 300, 'title': 'Mid-Levels escalator on a steep street', 'data': ['procedural']}


# ---------------------------------------------------------------- 16 airport + A21
def build_airport_a21():
    world('day', 1.15, rot=200); sun(50, 200, 3.4)
    boxes('apron', [(0, 0, -0.2, 900, 700, 0.2, 0)], [M('apron', '#8d9196', 0.8)])
    boxes('road', [(0, -60, 0, 600, 18, 0.02, 0)], [M('road', '#55595e', 0.7)])
    roofm = M('terminal_roof', '#e9ecee', 0.35, metal=0.4)
    for k in range(6):
        cyl('vault', -150 + k * 60, 40, -14, 30, 58, roofm, seg=40, axis='X')
    boxes('terminal', [(0, 40, 0, 360, 56, 12, 0)], [M('terminal_glass', '#7fa4b8', 0.1, coat=1.0)])
    boxes('canopy', [(0, -40, 9, 360, 16, 0.6, 0)], [roofm])
    for x in range(-170, 180, 20):
        cyl('cpost', x, -47, 0, 0.35, 9, M('steel', '#555a5e', 0.4, metal=1), seg=8)
    text('hkia', '香港國際機場  Hong Kong International Airport', 0, 11.9, 9.5, 2.5, M('hkia_txt', '#1d3f73', 0.4), rx=90, rz=180)
    pl = K.plane_asset()
    place(pl, (-80, 140, 0), 90); place(pl, (60, 150, 0), 90)
    a21 = K.bus_asset('bus_a21', '#f6c900', '#e8562a', '#f4f1ea')
    lane([a21], (0, -64, 0), 0, 600, 100)
    lane([a21], (0, -56, 0), 180, 600, 150, phase=0.5)
    taxi = K.car_asset('taxi_red', '#c8102e', '#c9c4b8', sign=True)
    lane([taxi], (0, -52, 0), 180, 600, 75, phase=0.2)
    ppl = K.people_assets(8)
    walkers(ppl, (0, -42, 0), 0, 360, 4.8, n_lanes=3, width=1.4, seed=9)
    stop = M('stop_sign', '#f6c900', 0.5)
    boxes('busstop', [(20, -46, 0, 0.12, 0.12, 3.0, 0), (20, -46, 2.3, 0.1, 1.4, 0.8, 0)], [stop])
    text('a21txt', 'A21', 20.07, -46, 2.7, 0.45, M('a21_txt', '#1d1d1f', 0.4), rx=90, rz=90)
    camera((80, -150, 50), (0, -40, 4), lens=34, tilt=0.02, sway_amp=(2, 1.5, 0))
    return {'far': 2000, 'title': 'Airport terminal kerb + A21 airport bus + taxis', 'data': ['procedural']}


# ---------------------------------------------------------------- 17 temple incense coils
def _coil(c, x, y, z, r, turns, mat, tip):
    cu = bpy.data.curves.new('coil', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.012; cu.bevel_resolution = 1
    sp = cu.splines.new('POLY'); n = int(turns * 24); sp.points.add(n - 1)
    for i in range(n):
        t = i / n; a = t * turns * TAU; rr = r * (1 - 0.92 * t)
        sp.points[i].co = (x + math.cos(a) * rr, y + math.sin(a) * rr, z - r * 1.4 * (1 - t), 1)
    ob = bpy.data.objects.new('coil', cu); ob.data.materials.append(mat); c.objects.link(ob)
    sph('tip', x + r, y, z - r * 1.4, 0.02, tip, c, seg=6)
    cyl('hook', x, y, z, 0.006, 0.6, M('hook', '#3b2f2a', 0.6), c, seg=4)


def build_temple_incense():
    world('soft', 0.15)
    red = M('t_red', '#9e2a24', 0.6); gold = M('t_gold', '#d8a646', 0.3, metal=0.9); wood = M('t_wood', '#4a2a1a', 0.6)
    boxes('room', [(0, 0, -0.1, 16, 12, 0.1, 0), (0, 6, 0, 16, 0.3, 7, 1), (-8, 0, 0, 0.3, 12, 7, 1), (8, 0, 0, 0.3, 12, 7, 1)],
          [M('t_floor', '#6b5a4a', 0.7), M('t_wall', '#b8a58a', 0.8)])
    for x in (-4, 4):
        for y in (-3, 2):
            cyl('pillar', x, y, 0, 0.28, 6.8, red, seg=14)
    boxes('altar', [(0, 5.0, 0, 6, 1.6, 1.2, 0), (0, 5.4, 1.2, 4.2, 0.9, 2.2, 1), (0, 5.2, 3.4, 5, 1.2, 0.4, 2)], [wood, gold, red])
    cyl('urn', 0, 3.2, 0, 0.7, 0.9, M('urn', '#6b5236', 0.4, metal=0.8), seg=24, r2=0.85)
    for i in range(9):
        cyl('stick', -0.4 + i * 0.1, 3.2, 0.9, 0.008, 0.45, M('stick', '#b33a2a', 0.6), seg=4)
        sph('ember', -0.4 + i * 0.1, 3.2, 1.36, 0.012, M('ember', '#ff7a2a', 0.3, emit=18, ecol='#ff7a2a'), seg=6)
    coilm = M('coil_m', '#b0563a', 0.8); tip = M('coil_tip', '#ff7a2a', 0.3, emit=25, ecol='#ff7a2a')
    rnd = random.Random(4)
    coils = [K.asset('coil%d' % k) for k in range(3)]
    for k, c in enumerate(coils):
        _coil(c, 0, 0, 0, 0.35 + k * 0.08, 7 + k, coilm, tip)
    for i in range(40):
        x, y = rnd.uniform(-6.5, 6.5), rnd.uniform(-4.5, 4.5)
        e = place(coils[i % 3], (x, y, 6.6), rnd.uniform(0, 360))
        drive(e, 'rotation_euler', 2, '%.3f + %.6f*frame/%d' % (rnd.uniform(0, TAU), TAU * (1 if i % 2 else -1), K.NF))
    for x in range(-6, 7, 3):
        boxes('lantern', [(x, 0, 6.2, 0.4, 0.4, 0.5, 0)], [M('t_lantern', '#e0533a', 0.5, emit=4, ecol='#ffb36b')])
    K.area_light((3, -8, 9), (-50, 0, 20), 4, 5000, '#ffd8a0'); K.area_light((-4, -6, 7), (-60, 0, -30), 3, 1200, '#ffe8c8')
    point((0, 3.4, 2.2), 120, '#ffb36b', 0.3)
    ppl = K.people_assets(6)
    K.crowd(ppl, (-3, -2, 3, 1.5), 7, rz=90)
    camera((5.5, -9.5, 5.2), (0, 1.0, 3.0), lens=26, tilt=0.02, sway_amp=(0.25, 0.15, 0))
    return {'far': 40, 'title': 'Temple interior with hanging incense coils (Man Mo style), warm light', 'data': ['procedural']}


# ---------------------------------------------------------------- 18/19 lanterns (CNY / Mid-Autumn)
def _lanterns(theme):
    world('night', 1.0); sun(40, 0, 0.05, '#9fb3ff')
    boxes('ground', [(0, 0, -0.1, 80, 80, 0.1, 0)], [M('plaza', '#7a7068', 0.7)])
    if theme == 'cny':
        cols = ['#c9302c', '#c9302c', '#e0533a', '#f0c419']
    else:
        cols = ['#e85d75', '#f0c419', '#7ec4cf', '#f08a24', '#8a6fd1', '#3b8f5a', '#ffffff']
    lans = []
    for i, c in enumerate(cols):
        a = K.asset('lan%d' % i)
        m = M('lan_%s_%d' % (theme, i), c, 0.5, emit=5, ecol=c)
        if theme == 'cny':
            sph('l', 0, 0, -0.6, 0.45, m, a, sz=0.85, seg=16)
            cyl('cap', 0, 0, -0.25, 0.18, 0.1, M('lan_gold', '#d8a646', 0.3, metal=0.9), a, seg=10)
            cyl('tassel', 0, 0, -1.4, 0.05, 0.42, M('lan_tassel', '#f0c419', 0.6), a, seg=6)
        else:
            if i % 3 == 0:
                sph('l', 0, 0, -0.6, 0.35, m, a, seg=16)
            elif i % 3 == 1:
                cyl('l', 0, 0, -1.0, 0.25, 0.7, m, a, seg=6)
            else:
                sph('rabbit', 0, 0, -0.6, 0.32, m, a, sz=0.8); sph('ear', 0.1, 0, -0.2, 0.08, m, a, sz=2.0); sph('ear', -0.1, 0, -0.2, 0.08, m, a, sz=2.0)
        cyl('str', 0, 0, -0.25, 0.008, 0.3, M('string', '#222222', 0.6), a, seg=4)
        lans.append(a)
    rnd = random.Random(7)
    for row in range(8):
        y = -14 + row * 4; zz = 5.5
        cyl('wire', -20, y, zz, 0.015, 40, M('wire', '#2a2a2a', 0.5), seg=4, axis='X')
        for k in range(18):
            x = -18 + k * 2.1
            sag = 0.6 * math.sin(math.pi * (x + 20) / 40)
            e = place(lans[(k + row) % len(lans)], (x, y, zz - sag))
            K.sway(e, 0, 0.0, 0.08, 1, ph=k * 0.5 + row, path='rotation_euler')
            K.sway(e, 1, 0.0, 0.06, 2, ph=k * 0.3, path='rotation_euler')
        if row % 2 == 0:
            point((0, y, zz - 1.2), 2500, cols[0], 3)
    ppl = K.people_assets(8)
    walkers(ppl, (0, -6, 0), 0, 60, 4.8, n_lanes=3, width=2.0, seed=1)
    walkers(ppl, (0, 6, 0), 180, 60, 4.8, n_lanes=3, width=2.0, seed=2)
    if theme == 'midautumn':
        sph('moon', -60, 220, 120, 18, M('moon', '#fff4d6', 0.5, emit=6, ecol='#fff4d6'))
    else:
        for x in (-12, 12):
            boxes('stall', [(x, 15, 0, 6, 3, 1.0, 0), (x, 15, 2.6, 6.4, 3.4, 0.12, 1)], [M('flower_tbl', '#6b4a32', 0.7), M('canvas_r', '#b3262a', 0.8)])
            for k in range(10):
                sph('flower', x - 2.5 + k * 0.55, 15 + rnd.uniform(-1, 1), 1.2, 0.25, M('peach', '#f2a1b8', 0.6))
    camera((14, -22, 6), (-2, 2, 3.8), lens=28, tilt=0.025, sway_amp=(0.6, 0.4, 0))
    return {'far': 300, 'title': ('Lunar New Year red lanterns + flower stalls' if theme == 'cny' else 'Mid-Autumn lantern carnival + moon'),
            'data': ['procedural']}


def build_lanterns_cny():
    return _lanterns('cny')


def build_lanterns_midautumn():
    return _lanterns('midautumn')


# ---------------------------------------------------------------- 20 cable car + Big Buddha
def build_cable_car():
    world('day', 1.1, rot=150); sun(40, 150, 3.2)
    water('sea', 12000, 12000, '#2f8fa5', z=0.0, wave=0.3, scale=0.03)
    lm = K.land_mat('land_ngp', '#86a85a', '#5d7f45', '#9a937c', sand='#e8dcb5')
    rnd = random.Random(3)
    for i in range(10):
        r = rnd.uniform(250, 520)
        sph('mtn', rnd.uniform(-900, 900), rnd.uniform(200, 1400), -r * 0.35, r, lm, sz=0.9, seg=32)
    bz = 380
    sph('plateau', 0, 900, bz - 420, 420, lm, sz=1.0, seg=32)
    br = M('bronze', '#7b6a4e', 0.45, metal=0.8)
    boxes('podium', [(0, 900, bz - 5, 40, 40, 8, 0), (0, 900, bz + 3, 28, 28, 6, 0)], [M('podium', '#d6d0c4', 0.7)])
    cyl('lotus', 0, 900, bz + 9, 12, 4, br, seg=24, r2=9)
    sph('body', 0, 900, bz + 21, 10, br, sz=1.4, seg=24)
    sph('head', 0, 900, bz + 38, 4.4, br, seg=20)
    sph('ush', 0, 900, bz + 42.5, 1.8, br, seg=12)
    # cable line from sea level to plateau
    a = Vector((-500, -400, 30)); b = Vector((-40, 800, bz + 30))
    d = b - a; L = d.length; rz = math.degrees(math.atan2(d.y, d.x)); pitch = math.degrees(math.asin(d.z / L))
    mid = (a + b) / 2
    for dy in (-6, 6):
        c = cyl('cable', 0, 0, 0, 0.08, L, M('cable', '#2a2a2a', 0.5), seg=4, axis='X')
        c.location = (a.x + 0.0, a.y + dy * 0.0, a.z + 3.2); c.rotation_euler = (0, -math.radians(pitch), math.radians(rz))
        c.location = (a.x - math.sin(math.radians(rz)) * dy, a.y + math.cos(math.radians(rz)) * dy, a.z + 3.2)
    for t in (0.25, 0.5, 0.75):
        p = a + d * t
        boxes('tower', [(p.x, p.y, -10, 3, 3, p.z + 13, 0), (p.x, p.y, p.z + 2.8, 3, 16, 1.0, 0)], [M('tower_steel', '#d9dcdf', 0.4, metal=0.6)])
    car = K.asset('gondola')
    boxes('cab', [(0, 0, -3.6, 2.4, 2.4, 2.3, 0), (0, 0, -1.3, 2.0, 2.0, 0.25, 1)], [M('gondola', '#d9473b', 0.35, coat=0.6), M('gondola_top', '#f2f2ee', 0.4)], car, bevel=0.25)
    boxes('gwin', [(0, 0, -3.0, 2.44, 2.44, 1.0, 0)], [M('glass_dark', '#203241', 0.08, coat=1.0)], car)
    cyl('hanger', 0, 0, -1.1, 0.05, 1.1, M('steel', '#555a5e', 0.4, metal=1), car, seg=6)
    for dy, ph, rzz in ((-6, 0.0, rz), (6, 0.5, rz + 180)):
        st = a + Vector((-math.sin(math.radians(rz)) * dy, math.cos(math.radians(rz)) * dy, 3.2)) + d / 2
        ln = lane([car], (st.x, st.y, st.z), rzz, L, 50, phase=ph)
        ln.rotation_euler = (0, (-1 if dy < 0 else 1) * math.radians(pitch), math.radians(rzz))
    camera((-700, -700, 220), (-150, 400, 200), lens=40, tilt=0.008, sway_amp=(8, 5, 0))
    return {'far': 6000, 'title': 'Cable car to the Big Buddha (Ngong Ping style), stylised hills', 'data': ['procedural']}
