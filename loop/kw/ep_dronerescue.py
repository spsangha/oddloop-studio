"""Kinda Wild Films NEW12 - True Story (Thu 17 Dec 2026), told in the first person: "I escaped a Russian-occupied city
hanging under a giant drone."  A former Ukrainian paratrooper, Denys, hid in occupied Oleshky; on 7 Dec 2026 marines of the
34th Marine Brigade "Borysfen" flew him across the Dnipro to Kherson under a Heavy Shot "Ayudag-6" hexacopter (Gurzuf Defence).
First reported 13 Dec (Sky News, via ynet) and 14 Dec (brigade, Ukrinform, Independent, Zmina); LB.ua interview 15 Dec.
Facts with source quotes: kindawild/new12_dronerescue/facts.md.  Cast: Ben (HG m_young_caucasian) as Denys, dark olive top.
No fighting, no weapons, no flags, no real faces: the landing team is torch beams only.

Everything outdoors is built here (build_hook) as one night world (WR) that moves under Ben, who always stands at the studio
spot (60, 0): Oleshky (one-storey plastered houses, pitched roofs, bare trees) on the north bank, the Dnipro with drifting ice,
the Kherson bank (field, treeline, apartment blocks).  The hexacopter (six arms, 1.1 m props, battery pods, winch, thermal
gimbal) hangs above Ben on a winch line.  His hiding room (dr_room) is built around the same spot.  Two shots use a
white-hot thermal look (view-layer material override driven by an object property kwT), like the drone's own camera.
"""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
try:      # dark olive top for Denys (HG shirt colour), only this episode
    import heads_hg as _HG
    _HG.OUTFIT_COLOR['Ben'] = {'SHIRT': (0.13, 0.15, 0.09)}
except Exception as _e:
    print('dronerescue: heads_hg not loaded here', repr(_e))
ep = KW.Episode('ep_dronerescue', injury='drone',
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_dronerescue.txt')) if l.strip()],
                music='ice_flow', gap=0.25, music_gain=0.34)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='olive')
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
ep.label_outline = True; ep.label_maxw = 860.0
Y = 0.84
def lab(t, at, dur=1.2, color='yellow', size=1.1):
    return KW.fx.label(t, at=max(0.0, at), pos=(0.5, Y), dur=max(0.4, dur), color=color, size=size)
O = (60.0, 0.0, 0.0)                 # Ben's feet (studio.centre); he faces -y
# ---- world places (WR-local metres; +y = Oleshky / north bank, -y = Kherson; the river runs along x) -------------------
RW = 115.0                            # half width of the Dnipro channel here ("not very wide at this place", LB.ua)
BANK = 3.0; WATER = 0.35
P_PICK = (0.0, 232.0)                 # Denys's garden in Oleshky
P_LAND = (24.0, -205.0)               # the field on the Kherson bank
P_BANK = (-46.0, -150.0)              # Kherson riverside where he looks back
P_TEST = (190.0, -330.0)              # test field (Kherson side)
P_NEIGH = (-34.0, 262.0)
BUS_Y = 14.0 * math.sin(0.0) + 115.0 + 48 + 5 * 34.0            # a street in Oleshky (row 5)              # the neighbours' house across his street
LINE = 2.5                            # winch line, carabiner -> winch
CHEST = (O[0], O[1] - 0.16, 1.30)     # carabiner in front of his chest (refined from the rig at run time)
def yc(x): return 14.0 * math.sin(x / 190.0)
def _ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def ground(x, y):
    d = abs(y - yc(x)); k = _ease((d - RW + 18.0) / 30.0)          # 0 in the channel, 1 on the banks
    from mathutils import noise, Vector
    n = 0.35 * noise.fractal(Vector((x / 60.0, y / 60.0, 0.3)), 0.5, 2.0, 3)
    flat = 1.0
    for px, py, r in ((P_PICK[0], P_PICK[1], 14.0), (P_LAND[0], P_LAND[1], 22.0), (P_BANK[0], P_BANK[1], 10.0), (P_TEST[0], P_TEST[1], 20.0)):
        flat = min(flat, _ease((math.hypot(x - px, y - py) - r) / 12.0))
    return (BANK + n * flat) * k + (-1.2) * (1 - k)
# ---- shot timings from the vo.json word times ----------------------------------------------------------------------------
T = dict(hook_hang=0.0, hook_wide=0.95, hook_drone=2.1,
         denys_room=L(1) - 0.1, para=W(1, 'former') - 0.1, map=W(1, 'from') - 0.15,
         town_night=L(2) - 0.08, tattoos=W(2, 'army') - 0.12, hide=W(2, 'so') - 0.1,
         years=L(3) - 0.1, neighbours=W(3, 'neighbours') - 0.12,
         october=L(4) - 0.08, nofood=W(4, 'nobody') - 0.12,
         dare=L(5) - 0.08, bus=W(5, 'Russian') - 0.15,
         marines=L(6) - 0.08, drone_up=W(6, 'under') - 0.2, said=W(6, 'I') - 0.1, not_afraid=W(6, 'not') - 0.2,
         you_see=L(7) - 0.1, test_load=W(7, 'weeks') - 0.15, test_wind=W(7, 'in') - 0.15,
         dec7=L(8) - 0.08, minus11=W(8, 'minus') - 0.12, flash=W(8, 'I') - 0.08, clip=W(8, 'clipped') - 0.06, rise=W(8, 'and') - 0.05,
         rooftops=L(9) - 0.1, river=W(9, 'across') - 0.1, cover=W(9, 'while') - 0.08,
         minutes=L(10) - 0.08, landed=W(10, 'I') - 0.08, cold=W(10, 'cold,') - 0.08, free=W(10, 'but') - 0.12,
         joining=L(11) - 0.08, still_there=W(11, 'because') - 0.3, loop=W(11, 'there.') - 0.5)
def nx(name):
    ks = list(T); i = ks.index(name); return T[ks[i + 1]] if i + 1 < len(ks) else ep.duration
def dd(name): return nx(name) - T[name]
def rel(i, w, name): return W(i, w) - T[name]
# ---- per-shot world state --------------------------------------------------------------------------------------------------
# mode: fly (Ben hangs under the drone, the world slides under him) | ground (Ben on the ground, drone above) | room |
#       world (no cast: camera in WR-local coords).  p0/p1 = WR-local xy under Ben, h0/h1 = feet height above ground,
#       rz = world turn (deg).  cam = (pos0, tgt0, pos1, tgt1, lens) in 'ben' space (absolute, Ben at O) or 'world' space.
FLY = lambda p0, p1, h0, h1, cam, **k: dict(mode='fly', p0=p0, p1=p1, h0=h0, h1=h1, cam=cam, space=k.pop('space', 'ben'), **k)
B = lambda dx, dy, dz: (O[0] + dx, O[1] + dy, O[2] + dz)
ST = {
    'hook_hang': FLY((0, 222), (0, 214), 18, 18, (B(2.0, -4.6, 2.6), B(0, 0, 1.2), B(1.8, -4.2, 2.5), B(0, 0, 1.3), 18)),
    'hook_wide': FLY((10, 190), (10, 178), 20, 20, (B(8, -11, 3.5), B(0, 0, 1.6), B(7, -10, 3.8), B(0, -1, 1.8), 26)),
    'hook_drone': FLY((10, 175), (10, 168), 20, 20, (B(4.4, -1.6, 1.2), B(0, 0, 3.0), B(4.2, -1.5, 1.25), B(0, 0, 3.05), 27)),     # 16 Dec owner fix: waist-up, line clearly meets the chest clip
    'rooftops': FLY((0, 205), (0, 180), 16, 18, (B(-10, -9, 3), B(0, 0, 1.0), B(-9, -8, 3.5), B(0, -2, 1.2), 28)),
    'river': FLY((0, 40), (0, 20), 22, 22, (B(8, 6.5, 2.2), B(0, 0, 1.0), B(7.2, 5.8, 2.2), B(0, -1, 0.8), 24)),
    'cover': FLY((0, 0), (0, -14), 28, 28, (B(-6, -12, -1.5), B(0, 0, 3.5), B(-5.5, -11, -1.2), B(0, 0, 3.6), 24), cover=True),
    'minutes': FLY((0, -96), (0, -122), 24, 20, (B(10, -13, 4.5), B(0, 0, 1.8), B(9, -12, 4.0), B(0, 0, 1.6), 26)),
    'loop': FLY((0, 214), (0, 222), 18, 18, None),       # ends on frame 0's world point
    'clip': dict(mode='ground', p0=P_PICK, p1=P_PICK, h0=0, h1=0, drop=(1.0, 0.0), cam=(B(1.2, -3.2, 1.25), B(0, 0, 1.9), B(1.05, -2.9, 1.3), B(0, 0, 2.0), 28), space='ben'),
    'rise': dict(mode='ground', p0=P_PICK, p1=P_PICK, h0=0, h1=6.5, cam=((P_PICK[0] + 2.2, P_PICK[1] - 6.0, 0.5), (P_PICK[0], P_PICK[1], 2.6), (P_PICK[0] + 2.0, P_PICK[1] - 5.6, 0.6), (P_PICK[0], P_PICK[1], 5.6), 24), space='world'),
    'landed': dict(mode='ground', p0=P_LAND, p1=P_LAND, h0=3.2, h1=0.0, land=True, torches=True,
                   cam=((P_LAND[0] - 4.4, P_LAND[1] - 8.6, 1.0), (P_LAND[0], P_LAND[1], 4.6), (P_LAND[0] - 4.1, P_LAND[1] - 8.1, 1.0), (P_LAND[0], P_LAND[1], 3.6), 24), space='world'),     # 16 Dec: wider so the drone sits under the KHERSON label
    'free': dict(mode='ground', p0=P_LAND, p1=P_LAND, h0=0, h1=0, torches=True, nodrone=True, cam=None),
    'cold': dict(mode='ground', p0=P_LAND, p1=P_LAND, h0=0, h1=0, torches=True, nodrone=True, cam=None),
    'joining': dict(mode='ground', p0=P_BANK, p1=P_BANK, h0=0, h1=0, rz=180, nodrone=True, cam=(B(-1.1, -2.9, 1.5), B(0.2, 3.0, 1.45), B(-1.0, -2.7, 1.5), B(0.2, 3.0, 1.45), 30), space='ben'),
    'flash': dict(mode='ground', p0=P_PICK, p1=P_PICK, h0=0, h1=0, thermal=True, nodrone=True, flash=True,
                  cam=((P_PICK[0] - 3.0, P_PICK[1] - 11.0, 13.0), (P_PICK[0], P_PICK[1] + 1.0, 0.9), (P_PICK[0] - 2.6, P_PICK[1] - 9.5, 11.5), (P_PICK[0], P_PICK[1] + 1.0, 0.9), 55), space='world'),
    # no cast: camera in WR-local coordinates
    'map': dict(mode='world', cam=((-180, -720, 1150), (0, -90, 0), (-160, -660, 1080), (0, -70, 0), 30), pins=True),
    'town_night': dict(mode='world', cam=((40, 150, 9), (-10, 260, 4), (34, 152, 9.5), (-12, 262, 4), 26)),
    'neighbours': dict(mode='world', cam=((P_NEIGH[0] + 9, P_NEIGH[1] - 22, 3.6), (P_NEIGH[0], P_NEIGH[1] + 4, 4.6), (P_NEIGH[0] + 8, P_NEIGH[1] - 20, 3.7), (P_NEIGH[0], P_NEIGH[1] + 4, 4.7), 30), warm=True),
    'october': dict(mode='world', cam=((P_NEIGH[0] + 8, P_NEIGH[1] - 20, 3.7), (P_NEIGH[0], P_NEIGH[1] + 4, 4.7), (P_NEIGH[0] + 7.5, P_NEIGH[1] - 19, 3.7), (P_NEIGH[0], P_NEIGH[1] + 4, 4.7), 30)),
    'bus': dict(mode='world', cam=((-14, BUS_Y - 5.5, 2.2), (14, BUS_Y, 1.8), (-13, BUS_Y - 5.3, 2.2), (24, BUS_Y, 1.8), 30), bus=True),
    'marines': dict(mode='world', cam=((P_TEST[0] - 9, P_TEST[1] - 10, 2.0), (P_TEST[0], P_TEST[1], 1.0), (P_TEST[0] - 8, P_TEST[1] - 9, 2.1), (P_TEST[0], P_TEST[1], 1.0), 28), drone_at=(P_TEST[0], P_TEST[1], 0.0), prep=True),
    'drone_up': dict(mode='world', cam=((P_TEST[0] + 2.6, P_TEST[1] - 2.8, 0.4), (P_TEST[0], P_TEST[1], 1.2), (P_TEST[0] + 2.3, P_TEST[1] - 2.5, 0.45), (P_TEST[0], P_TEST[1], 2.0), 20), drone_at=(P_TEST[0], P_TEST[1], 0.0), lift=(0.0, 1.4)),
    'test_load': dict(mode='world', cam=((P_TEST[0] - 10, P_TEST[1] - 12, 2.2), (P_TEST[0], P_TEST[1], 4.0), (P_TEST[0] - 9, P_TEST[1] - 11, 2.4), (P_TEST[0], P_TEST[1], 5.0), 28), drone_at=(P_TEST[0], P_TEST[1], 6.5), lift=(0.0, 1.5), load=True),
    'test_wind': dict(mode='world', cam=((P_TEST[0] + 10, P_TEST[1] - 11, 3.0), (P_TEST[0], P_TEST[1], 5.5), (P_TEST[0] + 9, P_TEST[1] - 10, 3.2), (P_TEST[0], P_TEST[1], 5.6), 28), drone_at=(P_TEST[0], P_TEST[1], 8.0), load=True, wind=True),
    'you_see': dict(mode='world', cam=((P_TEST[0] + 5, P_TEST[1] - 7, 1.4), (P_TEST[0], P_TEST[1], 1.5), (P_TEST[0] + 4.5, P_TEST[1] - 6.4, 1.5), (P_TEST[0], P_TEST[1], 2.4), 24), drone_at=(P_TEST[0], P_TEST[1], 0.0), lift=(0.4, 1.6), load=True),
    'minus11': dict(mode='world', cam=((P_PICK[0] + 3, P_PICK[1] - 3.5, 0.7), (P_PICK[0] - 1, P_PICK[1] + 12, 3.0), (P_PICK[0] + 2.6, P_PICK[1] - 3.0, 0.8), (P_PICK[0] - 1, P_PICK[1] + 12, 3.1), 24), moon=True),     # inside the garden (the fence filled the frame from outside)
    'dec7': dict(mode='world', cam=((30, 120, 14), (-5, 240, 5), (26, 122, 14.5), (-6, 242, 5), 24), moon=True),
    'still_there': dict(mode='world', cam=((-46, -112, 1.4), (-20, 200, 4), (-46, -112, 1.4), (-26, 200, 4), 85)),
}
ROOM = ('denys_room', 'para', 'tattoos', 'hide', 'years', 'nofood', 'dare', 'said', 'not_afraid')
R = {}
# ================================================================================ building blocks
def _m(name, col, rough=0.6, **k):
    import kwlib as Lb
    return Lb.mat(name, col, rough, **k)
def _noise_mat(name, c1, c2, scale, rough=0.8, bump=0.3, lo=0.4, hi=0.6, coords='Object'):
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs[coords], nz.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (*c1, 1); rp.color_ramp.elements[1].color = (*c2, 1)
    rp.color_ramp.elements[0].position = lo; rp.color_ramp.elements[1].position = hi
    nt.links.new(nz.outputs['Fac'], rp.inputs[0]); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    if bump:
        bp_ = nt.nodes.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = bump; nt.links.new(nz.outputs['Fac'], bp_.inputs['Height']); nt.links.new(bp_.outputs['Normal'], b.inputs['Normal'])
    return m
def _window_mat(name, lit_frac, warm=(1.0, 0.68, 0.35), es=3.0, cells=(3.0, 2.0)):
    """apartment facade: brick-texture window grid, a few warm lit cells (blackout city)"""
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.8
    tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.0; br.squash = 1.0
    br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.35; br.inputs['Brick Width'].default_value = cells[0]; br.inputs['Row Height'].default_value = cells[1]
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0, 0, 0, 1); br.inputs['Mortar'].default_value = (0, 0, 0, 1)
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 1.0 - lit_frac
    nt.links.new(br.outputs['Color'], gt.inputs[0])
    win = nt.nodes.new('ShaderNodeMath'); win.operation = 'SUBTRACT'; win.inputs[0].default_value = 1.0; nt.links.new(br.outputs['Fac'], win.inputs[1])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['A'].default_value = (0.42, 0.42, 0.44, 1); mix.inputs['B'].default_value = (0.03, 0.04, 0.06, 1)
    nt.links.new(win.outputs[0], mix.inputs['Factor']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    em = nt.nodes.new('ShaderNodeMath'); em.operation = 'MULTIPLY'; nt.links.new(gt.outputs[0], em.inputs[0]); nt.links.new(win.outputs[0], em.inputs[1])
    ems = nt.nodes.new('ShaderNodeMath'); ems.operation = 'MULTIPLY'; ems.inputs[1].default_value = es; nt.links.new(em.outputs[0], ems.inputs[0])
    b.inputs['Emission Color'].default_value = (*warm, 1); nt.links.new(ems.outputs[0], b.inputs['Emission Strength'])
    return m
def _gable(name, w, d, h, z0, mt, c):
    import bpy
    v = []
    for y in (-d / 2, d / 2): v += [(-w / 2, y, z0), (w / 2, y, z0), (0.0, y, z0 + h)]
    f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update(); o = bpy.data.objects.new(name, me); c.objects.link(o); o.data.materials.append(mt); return o
def _excluded(name):
    """a hidden source collection for instancing (excluded from the view layer, instances still render)"""
    import bpy, kwlib as Lb
    c = Lb.coll(name)
    lc = bpy.context.view_layer.layer_collection.children.get(name)
    if lc is not None: lc.exclude = True
    return c
def _inst(src, loc, rz, c, scale=1.0, name='dr_i'):
    import bpy
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = src
    e.location = loc; e.rotation_euler = (0, 0, math.radians(rz)); e.scale = (scale, scale, scale); c.objects.link(e); return e
HOUSE_COLS = [(0.80, 0.74, 0.58), (0.86, 0.86, 0.82), (0.55, 0.68, 0.74), (0.78, 0.62, 0.48), (0.70, 0.74, 0.60), (0.84, 0.80, 0.70)]
ROOF_COLS = [(0.42, 0.14, 0.10), (0.30, 0.32, 0.34), (0.20, 0.30, 0.26), (0.46, 0.44, 0.40)]
def build_house_variant(k, lit=False):
    """one-storey plastered village house (Oleshky): walls with plinth, 4 framed windows, door, pitched metal roof with
    frost, chimney; front faces -y.  ~8.5 x 6.5 m."""
    import bpy, kwlib as Lb
    c = _excluded(f'dr_house{k}{"L" if lit else ""}')
    wall = _noise_mat(f'dr_plaster{k}', tuple(x * 0.82 for x in HOUSE_COLS[k % 6]), HOUSE_COLS[k % 6], 0.9, 0.9, 0.25, coords='Object')
    plinth = _m(f'dr_plinth{k}', (0.25, 0.24, 0.23), 0.9); roof = _noise_mat(f'dr_roof{k}', ROOF_COLS[k % 4], (0.72, 0.76, 0.82), 1.6, 0.55, 0.15, lo=0.55, hi=0.75)
    frame = _m('dr_wframe', (0.86, 0.86, 0.84), 0.5); dark = _m('dr_glass_dark', (0.02, 0.025, 0.04), 0.08)
    warm = _m('dr_glass_warm', (1.0, 0.7, 0.4), 0.3, emit=(1.0, 0.62, 0.3), es=6.0)
    W_, D_, H_ = 8.5, 6.5, 2.9
    Lb.box('h_plinth', (W_ + 0.1, D_ + 0.1, 0.5), (0, 0, 0.25), plinth, c, bev=0.0)
    Lb.box('h_walls', (W_, D_, H_), (0, 0, 0.5 + H_ / 2), wall, c, bev=0.01)
    zt = 0.5 + H_
    gh = 2.3; _gable('h_gable', W_ - 0.02, D_ - 0.02, gh, zt, wall, c)
    rl = math.hypot(W_ / 2 + 0.5, gh + 0.35)
    for s in (-1, 1):
        a = math.degrees(math.atan2(gh, W_ / 2)) * s
        Lb.box(f'h_roof{s}', (rl, D_ + 0.8, 0.08), (s * (W_ / 4 + 0.12), 0, zt + gh / 2 + 0.06), roof, c, bev=0.0, rot=(0, a, 0))
    Lb.box('h_chim', (0.55, 0.55, 1.4), (1.6, 0.8, zt + 1.6), _m('dr_chim', (0.45, 0.2, 0.15), 0.85), c, bev=0.01)
    for i, x in enumerate((-2.6, -0.4, 2.4)):
        if i == 1: continue
        Lb.box('h_wfr', (1.2, 0.12, 1.4), (x, -D_ / 2 - 0.03, 0.5 + 1.55), frame, c, bev=0.0)
        Lb.box('h_wgl', (1.0, 0.12, 1.2), (x, -D_ / 2 - 0.05, 0.5 + 1.55), warm if (lit and i == 0) else dark, c, bev=0.0)
        Lb.box('h_wmv', (0.06, 0.14, 1.2), (x, -D_ / 2 - 0.06, 0.5 + 1.55), frame, c, bev=0.0)
        Lb.box('h_shut', (0.4, 0.06, 1.42), (x - 0.82, -D_ / 2 - 0.05, 0.5 + 1.55), _m(f'dr_shut{k}', (0.16, 0.32, 0.45) if k % 2 else (0.38, 0.22, 0.14), 0.6), c, bev=0.0)
    for y in (-1.4, 1.4):
        for sx in (-1, 1):
            Lb.box('h_swfr', (0.12, 1.1, 1.3), (sx * (W_ / 2 + 0.03), y, 0.5 + 1.55), frame, c, bev=0.0)
            Lb.box('h_swgl', (0.12, 0.9, 1.1), (sx * (W_ / 2 + 0.05), y, 0.5 + 1.55), dark, c, bev=0.0)
    Lb.box('h_door', (0.95, 0.1, 2.0), (-0.4, -D_ / 2 - 0.04, 0.5 + 1.0), _m(f'dr_door{k}', (0.3, 0.2, 0.13), 0.6), c, bev=0.01)
    Lb.box('h_step', (1.5, 0.8, 0.45), (-0.4, -D_ / 2 - 0.45, 0.22), plinth, c, bev=0.0)
    return c
def build_tree_variant(k):
    """bare winter tree: trunk + forked branches as tapered tubes"""
    import bpy, kwlib as Lb
    c = _excluded(f'dr_tree{k}'); bark = _m('dr_bark', (0.13, 0.11, 0.09), 0.9); rnd = random.Random(70 + k)
    H = 7.0 + 2.0 * k
    Lb.tube('t_trunk', [(0, 0, 0), (0.1, 0.05, H * 0.45), (0.05, 0.1, H * 0.9)], 0.22, bark, c, res=2, radii=[1.0, 0.7, 0.25])
    for i in range(7):
        a = rnd.uniform(0, 6.28); z = rnd.uniform(H * 0.35, H * 0.8); ln = rnd.uniform(1.8, 3.2)
        p0 = (0.0, 0.0, z); p1 = (math.cos(a) * ln * 0.5, math.sin(a) * ln * 0.5, z + ln * 0.45); p2 = (math.cos(a) * ln, math.sin(a) * ln, z + ln * 0.95)
        Lb.tube('t_br', [p0, p1, p2], 0.09, bark, c, res=1, radii=[1.0, 0.6, 0.15])
        for j in range(3):
            b2 = a + rnd.uniform(-0.9, 0.9); l2 = rnd.uniform(0.7, 1.4); q = p1 if j == 0 else p2
            Lb.tube('t_tw', [q, (q[0] + math.cos(b2) * l2, q[1] + math.sin(b2) * l2, q[2] + l2 * 0.8)], 0.03, bark, c, res=1, radii=[1.0, 0.2])
    return c
def build_block_variant(k):
    """Kherson apartment block (5 / 9 storeys) with a blackout window grid"""
    import kwlib as Lb
    c = _excluded(f'dr_block{k}'); fl = (5, 9)[k % 2]; h = fl * 2.9
    Lb.box('b_body', (60.0, 13.0, h), (0, 0, h / 2), _window_mat(f'dr_blockwin{k}', 0.05 + 0.03 * k, cells=(3.0, 2.9)), c, bev=0.0)
    Lb.box('b_roof', (60.4, 13.4, 0.5), (0, 0, h + 0.25), _m('dr_blockroof', (0.2, 0.2, 0.21), 0.8), c, bev=0.0)
    return c
def build_hexacopter(c):
    """Heavy Shot Ayudag-6 style heavy hexacopter (~98 kg class): carbon hub with top shell, 6 tubular arms, motors with
    copper windings, 2-blade 1.1 m props (+ faint blur discs), twin battery pods, skid gear, winch box, thermal gimbal."""
    import bpy, kwlib as Lb
    root = bpy.data.objects.new('dr_hex', None); c.objects.link(root); parts = []
    carbon = _noise_mat('dr_carbon', (0.035, 0.037, 0.04), (0.07, 0.072, 0.078), 260.0, 0.32, 0.05)
    shell = _m('dr_shell', (0.16, 0.18, 0.15), 0.45, coat=0.4)                  # olive-grey top shell
    alu = _m('dr_alu', (0.55, 0.56, 0.58), 0.3, metal=1.0); copper = _m('dr_copper', (0.75, 0.38, 0.18), 0.35, metal=1.0)
    blade = _m('dr_blade', (0.03, 0.03, 0.035), 0.35); bat = _m('dr_battery', (0.08, 0.09, 0.1), 0.5); strap = _m('dr_strap', (0.55, 0.45, 0.1), 0.7)
    lens = _m('dr_lens', (0.02, 0.02, 0.05), 0.05, metal=0.4, coat=1.0)
    parts.append(Lb.box('hx_hub', (0.9, 0.9, 0.22), (0, 0, 0), carbon, c, bev=0.05))
    o = Lb.sphere('hx_dome', 0.42, (0, 0, 0.1), shell, c, seg=32, rings=16, scale=(1.0, 1.0, 0.42)); parts.append(o)
    parts.append(Lb.cyl('hx_gps', 0.08, 0.2, (0, -0.15, 0.36), alu, c, verts=20))
    parts.append(Lb.cyl('hx_gpsc', 0.11, 0.03, (0, -0.15, 0.47), shell, c, verts=24))
    R['props'] = []; R['discs'] = []
    arm = 1.45
    for i in range(6):
        a = math.radians(30 + 60 * i); ca, sa = math.cos(a), math.sin(a)
        parts.append(Lb.tube(f'hx_arm{i}', [(0.3 * ca, 0.3 * sa, 0.0), (arm * ca, arm * sa, 0.02)], 0.045, carbon, c, res=3))
        parts.append(Lb.box(f'hx_clamp{i}', (0.16, 0.16, 0.14), (0.45 * ca, 0.45 * sa, 0.0), alu, c, bev=0.02, rot=(0, 0, math.degrees(a))))
        mx, my = arm * ca, arm * sa
        parts.append(Lb.cyl(f'hx_mount{i}', 0.11, 0.06, (mx, my, 0.03), alu, c, verts=24))
        parts.append(Lb.cyl(f'hx_stator{i}', 0.15, 0.12, (mx, my, 0.12), copper, c, verts=32))
        parts.append(Lb.cyl(f'hx_bell{i}', 0.16, 0.08, (mx, my, 0.21), carbon, c, verts=32))
        parts.append(Lb.cyl(f'hx_hubcap{i}', 0.05, 0.05, (mx, my, 0.27), alu, c, verts=16))
        pr = bpy.data.objects.new(f'hx_prop{i}', None); c.objects.link(pr); pr.location = (mx, my, 0.27); pr.parent = root; R['props'].append(pr)
        for s in (-1, 1):       # one twisted, tapered blade each way (0.55 m)
            bl = Lb.box(f'hx_bl{i}{s}', (0.55, 0.075, 0.012), (s * 0.3, 0, 0), blade, None, bev=0.004, rot=(s * 9, 0, 0)); Lb.into(c, [bl])
            bl.parent = pr
        dm, _ = Lb.glow(f'dr_disc{i}', (0.5, 0.55, 0.6), 0.05, alpha=0.12, blend=0.1)
        dc = Lb.cyl(f'hx_disc{i}', 0.6, 0.004, (mx, my, 0.275), dm, c, verts=48); parts.append(dc); R['discs'].append(dc)
    for s in (-1, 1):            # twin battery pods with straps
        parts.append(Lb.box(f'hx_bat{s}', (0.62, 0.2, 0.18), (0, s * 0.16, -0.21), bat, c, bev=0.03))
        for x in (-0.18, 0.18): parts.append(Lb.box('hx_strap', (0.04, 0.22, 0.2), (x, s * 0.16, -0.21), strap, c, bev=0.0))
    for s in (-1, 1):            # skids
        parts.append(Lb.tube(f'hx_leg{s}a', [(-0.3, s * 0.3, -0.1), (-0.42, s * 0.55, -0.85)], 0.025, carbon, c, res=2))
        parts.append(Lb.tube(f'hx_leg{s}b', [(0.3, s * 0.3, -0.1), (0.42, s * 0.55, -0.85)], 0.025, carbon, c, res=2))
        parts.append(Lb.tube(f'hx_skid{s}', [(-0.7, s * 0.55, -0.86), (0.7, s * 0.55, -0.86)], 0.03, carbon, c, res=2))
    parts.append(Lb.box('hx_winch', (0.3, 0.24, 0.16), (0, 0, -0.38), alu, c, bev=0.02))
    parts.append(Lb.cyl('hx_drum', 0.07, 0.22, (0, 0, -0.44), _m('dr_drum', (0.1, 0.1, 0.1), 0.6), c, rot=(0, 90, 0), verts=20))
    parts.append(Lb.sphere('hx_gimbal', 0.11, (0, -0.48, -0.16), shell, c, seg=24, rings=12))
    parts.append(Lb.cyl('hx_lens', 0.045, 0.04, (0, -0.585, -0.16), lens, c, rot=(90, 0, 0), verts=20))
    for o in parts:
        if o.parent is None: o.parent = root
    for o in [root] + parts: o['kwT'] = 0.32
    for o in parts:
        if o.name.startswith(('hx_stator', 'hx_bell', 'hx_bat')): o['kwT'] = 0.85
    return root
def build_quad(c, k):
    """small cover drone (FPV / Mavic size) with a dim red LED"""
    import bpy, kwlib as Lb
    root = bpy.data.objects.new(f'dr_quad{k}', None); c.objects.link(root); dk = _m('dr_qbody', (0.05, 0.05, 0.055), 0.4)
    led = _m('dr_led', (1, 0.1, 0.05), 0.5, emit=(1, 0.08, 0.04), es=25)
    ps = [Lb.box('q_body', (0.2, 0.12, 0.06), (0, 0, 0), dk, c, bev=0.01)]
    for i in range(4):
        a = math.radians(45 + 90 * i); ps.append(Lb.tube('q_arm', [(0, 0, 0), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.01)], 0.012, dk, c, res=1))
        dm, _ = Lb.glow(f'dr_qdisc{k}{i}', (0.5, 0.55, 0.6), 0.05, alpha=0.15, blend=0.1)
        ps.append(Lb.cyl('q_disc', 0.12, 0.003, (0.2 * math.cos(a), 0.2 * math.sin(a), 0.03), dm, c, verts=24))
    ps.append(Lb.sphere('q_led', 0.015, (0, -0.07, -0.02), led, c, seg=8, rings=6))
    for o in ps: o.parent = root; o['kwT'] = 0.7
    return root
def _thermal_mat():
    """white-hot thermal look: emission = ramp(object property kwT x facing) + a little noise"""
    import bpy
    m = bpy.data.materials.new('dr_thermal'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'kwT'
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.4
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    sh = nt.nodes.new('ShaderNodeMath'); sh.operation = 'MULTIPLY_ADD'; sh.inputs[1].default_value = 0.35; sh.inputs[2].default_value = 0.65; nt.links.new(inv.outputs[0], sh.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(at.outputs['Fac'], mul.inputs[0]); nt.links.new(sh.outputs[0], mul.inputs[1])
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.06; nt.links.new(nz.outputs['Fac'], ad.inputs[0]); nt.links.new(mul.outputs[0], ad.inputs[2])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = 0.05; rp.color_ramp.elements[0].color = (0.012, 0.012, 0.014, 1)
    rp.color_ramp.elements[1].position = 0.95; rp.color_ramp.elements[1].color = (1.0, 1.0, 0.98, 1)
    nt.links.new(ad.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0]); return m
def _terrain(c, mat):
    import bpy
    v = []; f = []; n = 240; size = 2400.0
    for j in range(n + 1):
        for i in range(n + 1):
            x = -size / 2 + size * i / n; y = -size / 2 + size * j / n; v.append((x, y, ground(x, y)))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i; f.append((a, a + 1, a + n + 2, a + n + 1))
    me = bpy.data.meshes.new('dr_ground'); me.from_pydata(v, [], f); me.update()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new('dr_ground', me); c.objects.link(o); o.data.materials.append(mat); o['kwT'] = 0.07; return o
def _ice(c):
    """drifting ice plates on the river: irregular flat heptagons, instanced from 6 shapes"""
    import bpy, bmesh
    rnd = random.Random(117); mt = _noise_mat('dr_ice', (0.62, 0.72, 0.8), (0.86, 0.92, 0.96), 4.0, 0.35, 0.25)
    shapes = []
    for k in range(6):
        bm = bmesh.new(); vs = []
        for i in range(7):
            a = 6.283 * i / 7 + rnd.uniform(-0.2, 0.2); r = rnd.uniform(0.6, 1.0); vs.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, 0.0)))
        fc = bm.faces.new(vs); ex = bmesh.ops.extrude_face_region(bm, geom=[fc]); 
        for e in ex['geom']:
            if isinstance(e, bmesh.types.BMVert): e.co.z = 0.12
        me = bpy.data.meshes.new(f'dr_icem{k}'); bm.to_mesh(me); bm.free(); me.materials.append(mt); shapes.append(me)
    root = bpy.data.objects.new('dr_iceroot', None); c.objects.link(root)
    for i in range(900):
        x = rnd.uniform(-700, 700); y = yc(x) + rnd.uniform(-RW + 6, RW - 6); s = rnd.uniform(1.5, 9.0) * (1.0 if rnd.random() < 0.8 else 2.2)
        o = bpy.data.objects.new('dr_ice', shapes[i % 6]); c.objects.link(o); o.parent = root
        o.location = (x, y, WATER - 0.04); o.rotation_euler = (0, 0, rnd.uniform(0, 6.28)); o.scale = (s, s * rnd.uniform(0.5, 1.0), 1.0); o['kwT'] = 0.09
    return root
# ================================================================================ build
def build(rt):
    import bpy, kwlib as Lb
    from mathutils import Vector as V
    c = Lb.coll('dr_world'); R['coll'] = c
    WR = bpy.data.objects.new('dr_WR', None); c.objects.link(WR); R['WR'] = WR
    def P(o):
        o.parent = WR; return o
    frost = _noise_mat('dr_frost', (0.22, 0.25, 0.25), (0.52, 0.57, 0.62), 0.015, 0.85, 0.1, lo=0.35, hi=0.65)
    R['ground'] = P(_terrain(c, frost))
    for nm, sz, lc in (('n', (40000.0, 19400.0), (0, 10890.0)), ('s', (40000.0, 19400.0), (0, -10890.0)), ('e', (19400.0, 2400.0), (10890.0, 0)), ('w', (19400.0, 2400.0), (-10890.0, 0))):
        skirt = Lb.box('dr_skirt' + nm, (sz[0], sz[1], 1.0), (lc[0], lc[1], BANK - 0.55), frost, c, bev=0.0); P(skirt); skirt['kwT'] = 0.07     # ring around the 2.4 km terrain (never over the river)
    wm = _m('dr_water', (0.015, 0.035, 0.06), 0.06); Lb.bumpy(wm, 0.4, 0.12, dist=0.3)
    R['water'] = P(Lb.box('dr_water', (40000.0, 2 * RW + 40, 0.2), (0, 0, WATER - 0.1), wm, c, bev=0.0)); R['water']['kwT'] = 0.04
    R['ice'] = P(_ice(c))
    # Oleshky: streets of village houses on the north bank (+y), Denys's house behind his garden at P_PICK
    hv = [build_house_variant(k) for k in range(6)]; hl = build_house_variant(0, lit=True); R['hv_lit'] = hl
    tv = [build_tree_variant(k) for k in range(3)]
    for src in hv + [hl] + tv:
        for o in src.objects: o['kwT'] = 0.17 if src in hv + [hl] else 0.1
    rnd = random.Random(2022); town = []
    CAMXY = [(q[0], q[1]) for s_ in ST.values() if s_.get('cam') and (s_['mode'] == 'world' or s_.get('space') == 'world') for q in (s_['cam'][0], s_['cam'][2]) if abs(q[2]) < 60]
    for row in range(14):
        y = yc(0) + RW + 48 + row * 34.0
        for col in range(-12, 13):
            x = col * 24.0 + rnd.uniform(-2, 2)
            for side in (-1, 1):
                yy = y + side * 9.0 + rnd.uniform(-1, 1)
                if math.hypot(x - P_PICK[0], yy - P_PICK[1]) < 14 or rnd.random() < 0.12: continue
                if math.hypot(x - P_NEIGH[0], yy - P_NEIGH[1]) < 9: continue
                if any(math.hypot(x - cx, yy - cy) < 11 for cx, cy in CAMXY): continue
                k = rnd.randrange(6); lit = rnd.random() < 0.07
                e = P(_inst(hl if lit else hv[k], (x, yy, ground(x, yy) - 0.05), (0 if side < 0 else 180) + rnd.uniform(-4, 4), c, name='dr_house'))
                town.append(e)
                if rnd.random() < 0.6:
                    tx, ty = x + rnd.uniform(-10, 10), yy + side * rnd.uniform(5, 7)
                    if math.hypot(tx - P_PICK[0], ty - P_PICK[1]) > 9: P(_inst(tv[rnd.randrange(3)], (tx, ty, ground(tx, ty) - 0.1), rnd.uniform(0, 360), c, rnd.uniform(0.8, 1.2), name='dr_tree'))
    R['home'] = P(_inst(hv[2], (P_PICK[0], P_PICK[1] + 12.0, ground(P_PICK[0], P_PICK[1] + 12.0) - 0.05), 0, c, name='dr_home'))
    R['neigh'] = P(_inst(hv[3], (P_NEIGH[0], P_NEIGH[1], ground(*P_NEIGH) - 0.05), 0, c, name='dr_neigh'))
    R['neigh_lit'] = P(_inst(hl, (P_NEIGH[0], P_NEIGH[1], ground(*P_NEIGH) - 0.05), 0, c, name='dr_neighL'))
    for k, (dx, dy) in enumerate(((-7, 6), (6.5, 7), (-8, -4))):
        P(_inst(tv[k], (P_PICK[0] + dx, P_PICK[1] + dy, ground(P_PICK[0] + dx, P_PICK[1] + dy) - 0.1), k * 80, c, name='dr_tree'))
    # fence along Denys's garden (weathered pickets)
    fw = _noise_mat('dr_fence', (0.24, 0.2, 0.16), (0.4, 0.34, 0.27), 3.0, 0.9, 0.3)
    for i in range(-14, 15):
        x = P_PICK[0] + i * 0.55
        if abs(x - P_PICK[0]) < 1.2: continue
        o = P(Lb.box('dr_picket', (0.09, 0.03, 1.2), (x, P_PICK[1] - 7.0, ground(x, P_PICK[1] - 7) + 0.6), fw, c, bev=0.0)); o['kwT'] = 0.14
    for z in (0.35, 0.95):
        o = P(Lb.box('dr_rail', (16.0, 0.05, 0.08), (P_PICK[0], P_PICK[1] - 6.97, ground(*P_PICK) + z), fw, c, bev=0.0)); o['kwT'] = 0.14
    # dirt roads between the rows
    road = _noise_mat('dr_road', (0.08, 0.075, 0.07), (0.22, 0.24, 0.26), 0.2, 0.9, 0.3)
    for row in range(14):
        y = yc(0) + RW + 48 + row * 34.0
        o = P(Lb.box('dr_street', (620.0, 7.0, 0.1), (0, y, BANK + 0.02), road, c, bev=0.0)); o['kwT'] = 0.12
    # Kherson bank (-y): treeline along the shore, a field, apartment blocks far back
    for i in range(160):
        x = rnd.uniform(-600, 600); y = yc(x) - RW - rnd.uniform(25, 55)
        if math.hypot(x - P_LAND[0], y - P_LAND[1]) < 40 or math.hypot(x - P_BANK[0], y - P_BANK[1]) < 12 or math.hypot(x - P_TEST[0], y - P_TEST[1]) < 30: continue
        P(_inst(tv[i % 3], (x, y, ground(x, y) - 0.1), rnd.uniform(0, 360), c, rnd.uniform(0.9, 1.4), name='dr_tree'))
    bv = [build_block_variant(k) for k in range(2)]
    for src in bv:
        for o in src.objects: o['kwT'] = 0.2
    for i in range(36):
        x = -900 + (i % 9) * 220 + rnd.uniform(-30, 30); y = -560 - (i // 9) * 160 + rnd.uniform(-20, 20)
        P(_inst(bv[i % 2], (x, y, BANK - 0.2), rnd.choice((0, 90, 0, 0)), c, name='dr_block'))
    # the hexacopter + winch line + carabiner + sling + load crate
    dc = Lb.coll('dr_drone'); R['dcoll'] = dc
    R['hex'] = build_hexacopter(dc)
    rope = _m('dr_rope', (0.62, 0.5, 0.12), 0.7)
    cu = bpy.data.curves.new('dr_line', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.007; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(1); lo = bpy.data.objects.new('dr_line', cu); dc.objects.link(lo); lo.data.materials.append(rope); R['line'] = lo; lo['kwT'] = 0.3
    steel = _m('dr_steel', (0.7, 0.72, 0.75), 0.25, metal=1.0)
    bm = bpy.data.meshes.new('dr_carab')
    import bmesh
    b = bmesh.new(); bmesh.ops.create_circle(b, cap_ends=False, radius=0.035, segments=20); b.to_mesh(bm); b.free()
    ca = bpy.data.objects.new('dr_carab', bm); dc.objects.link(ca); sk = ca.modifiers.new('sk', 'SKIN'); ca.scale = (0.75, 1.0, 1.45)
    for vv in bm.skin_vertices[0].data: vv.radius = (0.006, 0.006)
    ca.data.materials.append(steel); R['carab'] = ca; ca['kwT'] = 0.4
    crate = _noise_mat('dr_crate', (0.22, 0.2, 0.12), (0.36, 0.32, 0.2), 6.0, 0.8, 0.4)
    R['load'] = Lb.box('dr_load', (0.7, 0.55, 0.6), (0, 0, 0), crate, dc, bev=0.02); R['load']['kwT'] = 0.2
    for i, z in enumerate((0.31, -0.31)):
        o = Lb.box('dr_loadband', (0.72, 0.57, 0.04), (0, 0, z * 0.6), _m('dr_band', (0.1, 0.1, 0.1), 0.5), dc, bev=0.0); o.parent = R['load']
    R['quads'] = [build_quad(dc, k) for k in range(4)]
    # blowing snow streaks (test_wind) + breath puffs are not used: kept simple and readable
    snow = _m('dr_snow', (0.9, 0.93, 0.98), 0.6, emit=(0.8, 0.85, 0.95), es=0.6)
    R['snow'] = []; rs = random.Random(9)
    for i in range(160):
        o = Lb.box('dr_flake', (0.25, 0.012, 0.012), (0, 0, 0), snow, dc, bev=0.0); o['seed'] = (rs.uniform(-9, 9), rs.uniform(-9, 9), rs.uniform(0, 10), rs.uniform(0.6, 1.4)); R['snow'].append(o)
    # flashlight (thermal 'flash' shot): a hot point at his hand that blinks
    R['torch'] = Lb.sphere('dr_torch', 0.11, (0, 0, 0), _m('dr_torchm', (1, 1, 0.9), 0.3, emit=(1, 0.97, 0.85), es=40), dc, seg=12, rings=8); R['torch']['kwT'] = 1.4
    # map pins + dotted flight path
    pin = _m('dr_pin', (1.0, 0.82, 0.1), 0.35, emit=(1.0, 0.75, 0.1), es=4.0); pinr = _m('dr_pinr', (0.95, 0.2, 0.12), 0.35, emit=(1.0, 0.18, 0.08), es=4.0)
    R['pins'] = []
    for (px, py), m_ in (((0, 300), pinr), ((0, -560), pin)):
        h = ground(px, py)
        for o in (Lb.sphere('dr_pinhead', 14.0, (px, py, h + 62), m_, c, seg=24, rings=12), Lb.cyl('dr_pinstem', 3.0, 48, (px, py, h + 30), m_, c, verts=12)):
            P(o); R['pins'].append(o)
    dots = _m('dr_dots', (1, 0.95, 0.6), 0.3, emit=(1, 0.9, 0.5), es=8.0)
    for i in range(26):
        u = i / 25.0; x = P_PICK[0] + (P_LAND[0] - P_PICK[0]) * u; y = P_PICK[1] + (P_LAND[1] - P_PICK[1]) * u
        o = P(Lb.sphere('dr_dot', 3.0, (x, y, BANK + 40 + 8 * math.sin(math.pi * u)), dots, c, seg=12, rings=8)); R['pins'].append(o)
    # evacuation bus on the road out of town (the October convoy)
    bc = Lb.coll('dr_buscoll'); R['buscoll'] = bc
    busm = _m('dr_bus', (0.78, 0.76, 0.7), 0.45, coat=0.3); bwin = _m('dr_buswin', (1.0, 0.8, 0.5), 0.3, emit=(1.0, 0.72, 0.4), es=2.5)
    tail = _m('dr_tail', (1, 0.05, 0.02), 0.4, emit=(1, 0.04, 0.02), es=30.0)
    bus = bpy.data.objects.new('dr_bus', None); bc.objects.link(bus); R['bus'] = bus; P(bus)
    for o in (Lb.box('bus_body', (2.5, 11.0, 2.8), (0, 0, 1.8), busm, bc, bev=0.08), Lb.box('bus_win', (2.56, 9.0, 0.9), (0, -0.3, 2.3), bwin, bc, bev=0.0),
              Lb.box('bus_tl', (0.3, 0.06, 0.25), (-0.95, 5.52, 1.0), tail, bc, bev=0.0), Lb.box('bus_tr', (0.3, 0.06, 0.25), (0.95, 5.52, 1.0), tail, bc, bev=0.0)):
        o.parent = bus
    for x in (-1.2, 1.2):
        for y in (-3.5, 3.5): Lb.cyl('bus_wheel', 0.5, 0.3, (x, y, 0.5), _m('dr_tyre', (0.03, 0.03, 0.03), 0.8), bc, rot=(0, 90, 0), verts=24).parent = bus
    # night world: deep blue gradient sky (bright enough for the Zack look), stars, a big moon
    w = bpy.data.worlds.new('dr_night'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = 0.5; rp.color_ramp.elements[0].color = (0.10, 0.26, 0.55, 1)
    rp.color_ramp.elements[1].position = 0.78; rp.color_ramp.elements[1].color = (0.012, 0.05, 0.16, 1)
    nt.links.new(sep.outputs['Z'], rp.inputs[0])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 420.0; nt.links.new(tc.outputs['Generated'], vo.inputs['Vector'])
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'LESS_THAN'; st.inputs[1].default_value = 0.03; nt.links.new(vo.outputs['Distance'], st.inputs[0])
    hz = nt.nodes.new('ShaderNodeMath'); hz.operation = 'MULTIPLY'; nt.links.new(st.outputs[0], hz.inputs[0])
    up = nt.nodes.new('ShaderNodeMath'); up.operation = 'GREATER_THAN'; up.inputs[1].default_value = 0.56; nt.links.new(sep.outputs['Z'], up.inputs[0]); nt.links.new(up.outputs[0], hz.inputs[1])
    add = nt.nodes.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; nt.links.new(hz.outputs[0], add.inputs['Factor'])
    nt.links.new(rp.outputs['Color'], add.inputs['A']); add.inputs['B'].default_value = (0.8, 0.85, 1.0, 1)
    nt.links.new(add.outputs['Result'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0; nt.links.new(bg.outputs[0], out.inputs[0])
    R['world'] = w; R['bg'] = bg
    wt = bpy.data.worlds.new('dr_thermal_w'); wt.use_nodes = True; wt.node_tree.nodes['Background'].inputs[0].default_value = (0.03, 0.03, 0.032, 1); R['tworld'] = wt
    md = bpy.data.lights.new('dr_moon', 'SUN'); md.energy = 1.1; md.angle = math.radians(1.0); md.color = (0.62, 0.76, 1.0)
    mo = bpy.data.objects.new('dr_moon', md); c.objects.link(mo); mo.rotation_euler = (math.radians(58), 0, math.radians(-35)); R['moon'] = mo
    R['moondisc'] = Lb.sphere('dr_moondisc', 60.0, (0, 0, 0), _m('dr_moonm', (1, 1, 1), 0.9, emit=(0.85, 0.9, 1.0), es=6.0), c, seg=32, rings=16)
    tl = bpy.data.lights.new('dr_torchlight', 'POINT'); tl.energy = 30.0; tl.color = (1.0, 0.92, 0.75); tl.shadow_soft_size = 0.05
    R['tlight'] = bpy.data.objects.new('dr_torchlight', tl); dc.objects.link(R['tlight'])
    R['beams'] = []
    for k in range(3):      # the landing team's torches (spots from off frame, no people shown)
        sd = bpy.data.lights.new(f'dr_beam{k}', 'SPOT'); sd.energy = 900.0; sd.spot_size = math.radians(22); sd.spot_blend = 0.5; sd.color = (1.0, 0.95, 0.85); sd.shadow_soft_size = 0.05
        so = bpy.data.objects.new(f'dr_beam{k}', sd); dc.objects.link(so); R['beams'].append(so)
    wl = bpy.data.lights.new('dr_winwarm', 'AREA'); wl.energy = 120.0; wl.size = 1.0; wl.color = (1.0, 0.65, 0.35)
    R['winwarm'] = bpy.data.objects.new('dr_winwarm', wl); c.objects.link(R['winwarm']); P(R['winwarm'])
    R['winwarm'].location = (P_NEIGH[0] - 2.6, P_NEIGH[1] - 3.6, ground(*P_NEIGH) + 2.05); R['winwarm'].rotation_euler = (math.radians(-90), 0, 0)
    build_room()
    R['thermal'] = _thermal_mat()
    print('dronerescue build: town', len(town), 'objects', len(bpy.data.objects), flush=True)
def build_room():
    """Denys's hiding room around O: plastered walls with faded wallpaper, curtained window (moonlight), table with an empty
    bowl, candle, old wardrobe, a wall calendar.  Ben stands at O facing -y; the back wall is behind him (+y)."""
    import bpy, kwlib as Lb
    c = Lb.coll('dr_room'); R['room'] = c
    x0, y0 = O[0], O[1]; YB, XL, XR, ZC = 1.55, -2.1, 2.1, 2.6
    paper = _noise_mat('dr_wallpaper', (0.36, 0.33, 0.25), (0.52, 0.47, 0.34), 18.0, 0.9, 0.15, lo=0.3, hi=0.7)
    side = _noise_mat('dr_wall2', (0.30, 0.31, 0.27), (0.44, 0.45, 0.4), 6.0, 0.9, 0.2)
    floor = _noise_mat('dr_floor', (0.17, 0.11, 0.07), (0.3, 0.2, 0.12), 3.0, 0.7, 0.3)
    Lb.box('rm_floor', (6, 7, 0.05), (x0, y0 - 1, -0.025), floor, c, 0)
    Lb.box('rm_ceil', (6, 7, 0.05), (x0, y0 - 1, ZC + 0.025), _m('dr_ceil', (0.36, 0.36, 0.34), 0.9), c, 0)
    # back wall with a window opening on the left (x < 0): build it from 4 boxes around the hole
    wx0, wx1, wz0, wz1 = x0 - 1.75, x0 - 0.55, 0.9, 2.1
    for nm, sx, cx, sz, cz in (('rm_bwl', (wx0 - (x0 + XL)), (x0 + XL + wx0) / 2, ZC, ZC / 2), ('rm_bwr', (x0 + XR - wx1), (wx1 + x0 + XR) / 2, ZC, ZC / 2),
                               ('rm_bwb', wx1 - wx0, (wx0 + wx1) / 2, wz0, wz0 / 2), ('rm_bwt', wx1 - wx0, (wx0 + wx1) / 2, ZC - wz1, (ZC + wz1) / 2)):
        Lb.box(nm, (sx, 0.12, sz), (cx, y0 + YB + 0.06, cz), paper, c, 0)
    Lb.box('rm_wl', (0.12, 7, ZC), (x0 + XL - 0.06, y0 - 1, ZC / 2), side, c, 0)
    Lb.box('rm_wr', (0.12, 7, ZC), (x0 + XR + 0.06, y0 - 1, ZC / 2), side, c, 0)
    Lb.box('rm_wf', (6, 0.12, ZC), (x0, y0 - 4.3, ZC / 2), side, c, 0)
    fr = _m('dr_rmframe', (0.75, 0.74, 0.7), 0.5)
    for nm, sz, lc in (('rm_wint', (1.3, 0.1, 0.07), ((wx0 + wx1) / 2, y0 + YB + 0.02, wz1)), ('rm_winb', (1.4, 0.22, 0.07), ((wx0 + wx1) / 2, y0 + YB - 0.04, wz0)),
                       ('rm_winl', (0.07, 0.1, wz1 - wz0), (wx0, y0 + YB + 0.02, (wz0 + wz1) / 2)), ('rm_winr', (0.07, 0.1, wz1 - wz0), (wx1, y0 + YB + 0.02, (wz0 + wz1) / 2)),
                       ('rm_winm', (0.05, 0.08, wz1 - wz0), ((wx0 + wx1) / 2, y0 + YB + 0.02, (wz0 + wz1) / 2))):
        Lb.box(nm, sz, lc, fr, c, 0.005)
    # outside: moonlit night card (emissive gradient blue) + a dark house silhouette
    nm_, _ = Lb.emis('dr_rm_night', (0.12, 0.28, 0.6), 1.2)
    Lb.box('rm_night', (4.0, 0.02, 3.0), (x0 - 1.15, y0 + YB + 1.6, 1.5), nm_, c, 0)
    Lb.box('rm_sil', (2.2, 0.02, 0.9), (x0 - 1.5, y0 + YB + 1.5, 0.75), _m('dr_sil', (0.01, 0.015, 0.03), 0.9), c, 0)
    # curtains: two folded drapes (sine-pleated planes) half closed
    cm = _noise_mat('dr_curtain', (0.32, 0.12, 0.1), (0.45, 0.2, 0.15), 30.0, 0.85, 0.2, coords='Object')
    for s, cx in ((-1, wx0 + 0.18), (1, wx1 - 0.2)):
        v = []; f = []; nx_, nz_ = 22, 2
        for j in range(nz_):
            for i in range(nx_):
                u = i / (nx_ - 1); v.append((cx + (u - 0.5) * 0.55, y0 + YB - 0.12 + 0.035 * math.sin(u * 6.28 * 3.5), 0.75 + j * 1.62))
        for i in range(nx_ - 1): f.append((i, i + 1, nx_ + i + 1, nx_ + i))
        me = bpy.data.meshes.new('dr_curtm'); me.from_pydata(v, [], f); me.update()
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new('rm_curtain', me); c.objects.link(o); o.data.materials.append(cm); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.01
    Lb.cyl('rm_rod', 0.012, 1.9, ((wx0 + wx1) / 2, y0 + YB - 0.12, 2.4), fr, c, rot=(0, 90, 0), verts=12)
    lm = bpy.data.lights.new('dr_rm_moon', 'AREA'); lm.energy = 140.0; lm.size = 1.2; lm.color = (0.55, 0.72, 1.0)
    lo = bpy.data.objects.new('dr_rm_moon', lm); c.objects.link(lo); lo.location = ((wx0 + wx1) / 2, y0 + YB - 0.05, 1.5)
    lo.rotation_euler = (math.radians(-80), 0, math.radians(-25))
    # table (right of Ben, behind) with an empty bowl, a spoon and a candle
    wood = _noise_mat('dr_table', (0.24, 0.15, 0.08), (0.38, 0.25, 0.14), 4.0, 0.6, 0.2)
    tx, ty = x0 + 1.25, y0 + 0.75
    Lb.box('rm_tabletop', (1.0, 0.75, 0.05), (tx, ty, 0.76), wood, c, 0.01)
    for dx in (-0.44, 0.44):
        for dy in (-0.32, 0.32): Lb.box('rm_tleg', (0.05, 0.05, 0.74), (tx + dx, ty + dy, 0.37), wood, c, 0.005)
    bowl = _m('dr_bowl', (0.85, 0.83, 0.78), 0.3, coat=0.5)
    b = Lb.sphere('rm_bowl', 0.09, (tx - 0.15, ty - 0.1, 0.83), bowl, c, seg=32, rings=16, scale=(1.0, 1.0, 0.45))
    sl = b.modifiers.new('cut', 'SOLIDIFY'); sl.thickness = 0.006
    Lb.box('rm_spoon', (0.16, 0.02, 0.006), (tx + 0.05, ty - 0.18, 0.79), _m('dr_spoon', (0.7, 0.7, 0.72), 0.3, metal=1.0), c, 0.003, (0, 0, 20))
    Lb.cyl('rm_candle', 0.022, 0.14, (tx + 0.3, ty + 0.15, 0.86), _m('dr_wax', (0.92, 0.88, 0.78), 0.5, sss=0.3), c, verts=16)
    fl = Lb.sphere('rm_flame', 0.012, (tx + 0.3, ty + 0.15, 0.95), _m('dr_flame', (1, 0.7, 0.3), 0.5, emit=(1.0, 0.6, 0.2), es=60), c, seg=10, rings=8); fl.scale = (1, 1, 1.9)
    cl = bpy.data.lights.new('dr_candle', 'POINT'); cl.energy = 9.0; cl.color = (1.0, 0.62, 0.3); cl.shadow_soft_size = 0.03
    co = bpy.data.objects.new('dr_candle', cl); c.objects.link(co); co.location = (tx + 0.3, ty + 0.15, 0.97); R['candle'] = co
    # wardrobe (right wall) and a wall calendar (left of the window)
    Lb.box('rm_wardrobe', (0.6, 1.2, 2.0), (x0 + XR - 0.32, y0 - 0.9, 1.0), wood, c, 0.01)
    cal = _m('dr_cal', (0.9, 0.88, 0.82), 0.7)
    Lb.box('rm_cal', (0.32, 0.01, 0.42), (x0 + 0.55, y0 + YB - 0.01, 1.62), cal, c, 0.002)
    Lb.box('rm_calhead', (0.32, 0.012, 0.09), (x0 + 0.55, y0 + YB - 0.015, 1.8), _m('dr_calred', (0.6, 0.1, 0.08), 0.6), c, 0.002)
    for i in range(5):
        for j in range(4): Lb.box('rm_calx', (0.035, 0.012, 0.035), (x0 + 0.43 + i * 0.06, y0 + YB - 0.02, 1.68 - j * 0.07), _m('dr_calgrid', (0.3, 0.3, 0.3), 0.7), c, 0)
    for o in c.all_objects: o.hide_render = True
# ================================================================================ per frame
def _st(sh):
    return ST.get(sh.name) if sh.name not in ROOM else None      # 'loop' has its own state (world 214 -> 222, camera back to frame 0's)
def _wr_place(s, u, L_):
    """-> (WR location, rz rad) so that the WR-local point under Ben (s p0->p1, height h0->h1) sits at O"""
    from mathutils import Vector as V, Matrix
    x = u / max(L_, 1e-3); xe = _ease(x) * 0.35 + 0.65 * x
    if s.get('land'): xe = _ease(min(1.0, x / 0.6))
    if s['mode'] == 'world': return V((O[0], O[1], -BANK)), 0.0, (0.0, 0.0)
    p = (s['p0'][0] + (s['p1'][0] - s['p0'][0]) * xe, s['p0'][1] + (s['p1'][1] - s['p0'][1]) * xe)
    h = s['h0'] + (s['h1'] - s['h0']) * (_ease(x) if s['mode'] == 'ground' else xe)
    rz = math.radians(s.get('rz', 0.0)); Rz = Matrix.Rotation(rz, 3, 'Z')
    loc = V(O) - Rz @ V((p[0], p[1], ground(*p) + h))
    return loc, rz, p
def _w2abs(WRl, rz, q):
    from mathutils import Vector as V, Matrix
    return WRl + Matrix.Rotation(rz, 3, 'Z') @ V(q)
def _chest(rt):
    from mathutils import Vector as V
    try:
        a = rt.actors[ben]; p = rt.bw(a.p, 'spine05'); h = rt.bw(a.p, 'head')
        return V((p.x, p.y - 0.17, p.z + 0.06)), h
    except Exception:
        return V(CHEST), V((O[0], O[1], 1.62))
def frame_hook(rt, t):
    import bpy
    from mathutils import Vector as V, Euler
    S = bpy.context.scene; sh = ep.shot_at(t); u = t - sh.t; s = _st(sh); room = sh.name in ROOM
    stc = bpy.data.collections.get('kw_studio')
    if stc:
        for o in stc.all_objects: o.hide_render = True
    for o in R['room'].all_objects:
        if o.type != 'LIGHT' or o.name.startswith('dr_rm_moon') or o.name.startswith('dr_candle'): o.hide_render = not room
    R['coll'].hide_render = room
    R['dcoll'].hide_render = room
    R['buscoll'].hide_render = room or not (s and s.get('bus'))
    S.world = R['world']; rt.CAM.data.clip_end = 6000.0 if not room else 60.0
    S.view_layers[0].material_override = None
    if room:
        S.view_settings.exposure = 0.15; _label_glow(0.055)
        R['candle'].data.energy = 9.0 * (1.0 + 0.08 * math.sin(t * 23.0) + 0.05 * math.sin(t * 37.0))
        return
    WRl, rz, p = _wr_place(s, u, sh.length)
    R['WR'].location = WRl; R['WR'].rotation_euler = (0, 0, rz)
    R['moon'].rotation_euler = (math.radians(62), 0, math.radians(-35) + rz)
    md = V((0, 0, 1)); md.rotate(R['moon'].rotation_euler); R['moondisc'].location = V(O) + md * 4200.0
    R['bg'].inputs['Strength'].default_value = 1.0
    S.view_settings.exposure = 0.35 if s['mode'] == 'world' else 0.25
    _label_glow(0.75)
    # town state: the neighbours' lit house (neighbours shot) vs dark (october)
    warm = bool(s.get('warm'))
    R['neigh_lit'].hide_render = not warm; R['neigh'].hide_render = warm; R['winwarm'].hide_render = not warm
    for o in R['pins']: o.hide_render = not s.get('pins')
    R['ice'].location.x = 0.35 * t
    if s.get('bus'):
        x = u / sh.length; R['bus'].location = (8.0 + 10.0 * x, BUS_Y, BANK + 0.05); R['bus'].rotation_euler = (0, 0, math.radians(90))
    # drone: above Ben (fly / ground) or at a WR-local spot (world shots)
    chest, head = _chest(rt)
    hexo = R['hex']; dvis = not s.get('nodrone') and (s['mode'] != 'world' or 'drone_at' in s)
    for o in R['dcoll'].all_objects: o.hide_render = not dvis
    R['torch'].hide_render = not s.get('flash'); R['tlight'].hide_render = True
    for b in R['beams']: b.hide_render = not s.get('torches')
    for q in R['quads']: q.hide_render = True; [setattr(ch, 'hide_render', True) for ch in q.children]
    for f in R['snow']: f.hide_render = not s.get('wind')
    R['load'].hide_render = not s.get('load'); [setattr(ch, 'hide_render', not s.get('load')) for ch in R['load'].children]
    spin = t * 24.0 * math.radians(41.0)
    for i, pr in enumerate(R['props']): pr.rotation_euler = (0, 0, spin * (1 if i % 2 else -1) + i)
    if dvis:
        if s['mode'] == 'world':
            da = s['drone_at']; lf = s.get('lift', (0.0, 0.0)); x = _ease(u / sh.length); z = da[2] + lf[0] + (lf[1] - lf[0]) * x
            base = _w2abs(WRl, rz, (da[0], da[1], ground(da[0], da[1]) + 0.86 + z))
            tilt = (math.radians(9.0 * math.sin(t * 2.3)), math.radians(12.0 + 3 * math.sin(t * 1.7)), 0) if s.get('wind') else (math.radians(0.6 * math.sin(t * 1.9)), math.radians(0.5 * math.sin(t * 1.3)), 0)
            hexo.location = base; hexo.rotation_euler = Euler(tilt)
            spinning = not s.get('prep') and not (sh.name == 'drone_up' and u < 0.25)
            for pr in R['props']: pr.rotation_euler.z = pr.rotation_euler.z if spinning else 0.4
            for dsc in R['discs']: dsc.hide_render = not spinning
            if s.get('load'):
                sw = math.sin(t * 2.1) * (0.5 if s.get('wind') else 0.08)
                lp = base + V((0.6 * sw, 0.0, -0.45 - 2.6)); R['load'].location = lp; R['load'].rotation_euler = (0, sw * 0.2, 0)
                _line(base + V((0, 0, -0.5)), lp + V((0, 0, 0.3))); R['carab'].location = lp + V((0, 0, 0.36)); R['carab'].rotation_euler = (0, 0, 0)
            else:
                R['line'].hide_render = True; R['carab'].hide_render = True
            if s.get('wind'):
                for f in R['snow']:
                    a, b_, ph, sp = f['seed']; k = (t * 9.0 * sp + ph) % 20.0 - 10.0
                    f.location = base + V((k, a, -3.0 + b_ * 0.45)); f.rotation_euler = (0, math.radians(-8), 0)
        else:
            drop = s.get('drop'); top = chest + V((0, 0.16, LINE + 0.45))
            sway = V((0.05 * math.sin(t * 1.3), 0.04 * math.sin(t * 0.9 + 1), 0.06 * math.sin(t * 1.1)))
            hexo.location = top + sway + V((0, 0, 0.0)); hexo.rotation_euler = Euler((math.radians(-4.0 if s['mode'] == 'fly' else 0.0), math.radians(1.2 * math.sin(t)), 0))
            for dsc in R['discs']: dsc.hide_render = False
            bot = chest
            if drop:       # 'clip': the line comes down to his chest during the first part of the shot
                k = _ease(u / max(0.2, sh.length * 0.45)); bot = chest + V((0, 0, (1 - k) * 1.4))
            _line(hexo.location + V((0, 0, -0.5)), bot + V((0, 0, 0.05))); R['carab'].location = bot; R['carab'].rotation_euler = (0, 0, math.radians(90))
            R['line'].hide_render = False; R['carab'].hide_render = False
            if s.get('cover'):
                for k, q in enumerate(R['quads']):
                    a = t * 0.6 + k * 1.57; q.location = V(O) + V((7.0 * math.cos(a) + (k - 1.5) * 3, -6.0 + 3.0 * math.sin(a), 6.0 + 2.5 * k)); q.rotation_euler = (0.2, 0.1, a)
                    q.hide_render = False; [setattr(ch, 'hide_render', False) for ch in q.children]
    if s.get('torches'):
        for k, b in enumerate(R['beams']):
            off = (V((-4.5, -6.0, 1.3)), V((4.0, -5.0, 1.4)), V((1.2, -7.5, 1.5)))[k]
            b.location = V(O) + off + V((0.25 * math.sin(t * 2.0 + k), 0.0, 0.1 * math.sin(t * 2.7 + k)))
            b.rotation_euler = (V((O[0], O[1], 1.2)) - b.location).to_track_quat('-Z', 'Y').to_euler()
    if s.get('flash'):
        on = (int(u * 3.2) % 2) == 0
        R['torch'].location = chest + V((0.3, -0.25, 0.2)); R['torch']['kwT'] = 1.6 if on else 0.3
        R['torch'].hide_render = False
    if s.get('thermal'):
        S.view_layers[0].material_override = R['thermal']; S.world = R['tworld']; S.view_settings.exposure = -0.9
        for o in _ben_objs(rt): o['kwT'] = 1.0
        for o in bpy.data.objects:          # HG body / hair / clothes are not all rig children: anything untagged is the warm body
            if o.type == 'MESH' and 'kwT' not in o.keys(): o['kwT'] = 1.0
    rt.CAM.data.dof.use_dof = False
def _label_glow(es):
    import bpy      # the kit labels are lit lacquer: at night they went olive / grey -> a little self-glow outdoors
    for m in bpy.data.materials:
        if m.name.startswith('KW label | candy') and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value = es
def _ben_objs(rt):
    import bpy
    if 'benobjs' not in R:
        try:
            rig = rt.actors[ben].p.rig
            R['benobjs'] = [o for o in bpy.data.objects if o.type == 'MESH' and _under(o, rig)]
        except Exception: R['benobjs'] = []
    return R['benobjs']
def _under(o, rig):
    p = o.parent
    while p is not None:
        if p is rig: return True
        p = p.parent
    return False
def _line(a, b):
    sp = R['line'].data.splines[0]; sp.points[0].co = (a.x, a.y, a.z, 1); sp.points[1].co = (b.x, b.y, b.z, 1)
ep.build_hook = build
ep.frame_hook = frame_hook
def cam_fn(rt, t):
    from mathutils import Vector as V
    sh = ep.shot_at(t); u = t - sh.t; s = _st(sh)
    if s is not None and s.get('cam') is not None:
        p0, t0, p1, t1, lens = s['cam']; x = u / sh.length; x = _ease(x) * 0.4 + 0.6 * x
        if s.get('space', 'ben') == 'world' or s['mode'] == 'world':
            WRl, rz, _ = _wr_place(s, u, sh.length)
            if s['mode'] == 'world':
                q0 = V((p0[0], p0[1], p0[2] + ground(p0[0], p0[1]) if abs(p0[2]) < 200 else p0[2])); q1 = V((p1[0], p1[1], p1[2] + ground(p1[0], p1[1]) if abs(p1[2]) < 200 else p1[2]))
                g0 = V((t0[0], t0[1], t0[2] + ground(t0[0], t0[1]))); g1 = V((t1[0], t1[1], t1[2] + ground(t1[0], t1[1])))
            else:
                # camera fixed to the ground (WR at the shot start for 'rise' would lift Ben out of frame; we want the ground fixed)
                q0 = V((p0[0], p0[1], p0[2] + ground(p0[0], p0[1]))); q1 = V((p1[0], p1[1], p1[2] + ground(p1[0], p1[1])))
                g0 = V((t0[0], t0[1], t0[2] + ground(t0[0], t0[1]))); g1 = V((t1[0], t1[1], t1[2] + ground(t1[0], t1[1])))
            pos = _w2abs(WRl, rz, q0.lerp(q1, x)); tg = _w2abs(WRl, rz, g0.lerp(g1, x))
        else:
            pos = V(p0).lerp(V(p1), x); tg = V(t0).lerp(V(t1), x)
        return pos, tg, V((0, 0, 1)), float(lens), 64.0, tg
    if sh.name == 'loop':
        p0, t0, p1, t1, lens = ST['hook_hang']['cam']; x = min(1.0, u / max(0.3, sh.length))
        a = V(p1).lerp(V(p0), x); b = V(t1).lerp(V(t0), x)
        return a, b, V((0, 0, 1)), float(lens), 64.0, b
    ep.cam_fn = None
    try: return rt.cam_eval(sh, u)
    finally: ep.cam_fn = cam_fn
ep.cam_fn = cam_fn
# ================================================================================ shots
hang = lambda face='focus', **k: KW.pose('stand', at='studio.centre', face=face, left='clutch_belly', right='clutch_chest', **k)
stand = lambda face='neutral', **k: KW.pose('stand', at='studio.centre', face=face, **k)
def world(name, fx=()):
    ep.shot(T[name], name, set='studio', fx=list(fx), cam=KW.cam.path([(0.0, (0, 0, 0), (0, 1, 0), 30.0), (1.0, (0, 0, 0), (0, 1, 0), 30.0)]))
def withben(name, pose, fx=(), cam=None):
    ep.shot(T[name], name, set='studio', cast={ben: pose}, fx=list(fx), cam=cam or KW.cam.path([(0.0, (0, 0, 0), (0, 1, 0), 30.0), (1.0, (0, 0, 0), (0, 1, 0), 30.0)]))
ep.sound(0.0, 'thud', 1.0)
ep.sound(0.0, 'engine', 0.55)
# 1 HOOK (0-3.4 s): already hanging under the hexacopter at night -> wide over the river -> up at the six rotors
withben('hook_hang', hang('focus', look=(60.0, -6.0, 1.2)), [])
withben('hook_wide', hang('focus', look=(60.0, -6.0, 1.2)), [lab('OCCUPIED CITY', max(0.05, rel(0, 'Russian-occupied', 'hook_wide') - 0.1), dd('hook_wide') - max(0.05, rel(0, 'Russian-occupied', 'hook_wide') - 0.1) - 0.1, color='red')])
withben('hook_drone', hang('focus', head=(-18, 0, 0)), [lab('GIANT DRONE', max(0.05, rel(0, 'giant', 'hook_drone') - 0.1), dd('hook_drone') - max(0.05, rel(0, 'giant', 'hook_drone') - 0.1) - 0.1)])
ep.sound(T['hook_drone'] + 0.1, 'engine', 0.6)
# 2 who: Denys in his hiding room; the map: Oleshky across the Dnipro from Kherson
withben('denys_room', stand('worry', look=(59.0, -3.0, 1.55)), [lab('DENYS', 0.1, dd('denys_room') - 0.2, color='white')], cam=KW.cam.medium(ben, push=0.06, side=12))
withben('para', stand('focus', look=(60.0, -3.0, 1.6)), [lab('EX-PARATROOPER', max(0.05, rel(1, 'paratrooper', 'para') - 0.25), dd('para') - max(0.05, rel(1, 'paratrooper', 'para') - 0.25) - 0.1)],
        cam=KW.cam.medium(ben, push=0.05, side=-20))
world('map', [lab('OLESHKY', 0.05, dd('map') - 0.1, color='red')])
# 3 Russia took his city; army tattoos; he hid
world('town_night', [lab('2022', 0.05, dd('town_night') - 0.15, color='red')])
withben('tattoos', stand('worry', look=(59.0, -3.0, 1.5)), [lab('ARMY TATTOOS', max(0.05, rel(2, 'tattoos', 'tattoos') - 0.2), dd('tattoos') - max(0.05, rel(2, 'tattoos', 'tattoos') - 0.2) - 0.1)],
        cam=KW.cam.face(ben, push=0.08, side=-15))
withben('hide', stand('fear', look=(58.85, 3.0, 1.5), head=(0, 35, 0)), [lab('HIDING', 0.1, dd('hide') - 0.2)], cam=KW.cam.medium(ben, side=-35, push=0.05))
# 4 almost five years; neighbours helped him survive
withben('years', stand('worry', head=(10, 0, 0)), [lab('ALMOST 5 YEARS', 0.1, dd('years') - 0.2)], cam=KW.cam.medium(ben, side=25, push=0.06))
world('neighbours', [lab('NEIGHBOURS', max(0.05, rel(3, 'neighbours', 'neighbours') - 0.05), dd('neighbours') - max(0.05, rel(3, 'neighbours', 'neighbours') - 0.05) - 0.1, color='green')])
# 5 October: they left, nobody brought food
world('october', [lab('OCTOBER', 0.05, dd('october') - 0.1, color='white')])
withben('nofood', stand('worry', look=(61.1, 0.65, 0.8), head=(25, -30, 0)), [lab('NO FOOD', max(0.05, rel(4, 'food.', 'nofood') - 0.2), dd('nofood') - max(0.05, rel(4, 'food.', 'nofood') - 0.2) - 0.1, color='red')],
        cam=KW.cam.medium(ben, side=-30, push=0.05))
# 6 he didn't dare leave: Russian screening
withben('dare', stand('fear', look=(59.2, -3.0, 1.6)), [], cam=KW.cam.face(ben, push=0.1, side=10))
world('bus', [lab('SCREENING', max(0.05, rel(5, 'screening', 'bus') - 0.15), dd('bus') - max(0.05, rel(5, 'screening', 'bus') - 0.15) - 0.1, color='red')])
# 7 the marines' offer; the heavy drone; "I'm a paratrooper, I'm not afraid"
world('marines', [lab('MARINES', max(0.05, rel(6, 'marines', 'marines') - 0.15), dd('marines') - max(0.05, rel(6, 'marines', 'marines') - 0.15) - 0.1, color='white')])
world('drone_up', [lab('6 ROTORS', 0.3, dd('drone_up') - 0.4)])
ep.sound(T['drone_up'] + 0.25, 'engine', 0.7)
withben('said', stand('focus', look=(60.4, -3.0, 1.62)), [lab('PARATROOPER', max(0.05, rel(6, 'paratrooper,', 'said') - 0.2), dd('said') - max(0.05, rel(6, 'paratrooper,', 'said') - 0.2) - 0.1, color='white')],
        cam=KW.cam.medium(ben, push=0.05, side=20))
withben('not_afraid', stand('focus', look=(60.4, -3.0, 1.62)), [lab('NOT AFRAID', 0.1, dd('not_afraid') - 0.15, color='green')],
        cam=KW.cam.face(ben, push=0.12))
# 8 "You see," weeks of tests: heavy loads, strong wind
world('you_see', [])
world('test_load', [lab('WEEKS OF TESTS', max(0.05, rel(7, 'weeks', 'test_load') - 0.1), dd('test_load') - max(0.05, rel(7, 'weeks', 'test_load') - 0.1) - 0.1)])
world('test_wind', [lab('STRONG WIND', max(0.05, rel(7, 'strong', 'test_wind') - 0.15), dd('test_wind') - max(0.05, rel(7, 'strong', 'test_wind') - 0.15) - 0.1, color='white')])
# 9 7 December, minus 11: the flashlight signal (thermal), the harness, he rises
world('dec7', [lab('DEC 7', 0.05, dd('dec7') - 0.1)])
world('minus11', [lab('-11°C', 0.05, dd('minus11') - 0.1, color='white')])
withben('flash', stand('focus', look=(60.0, -8.0, 4.0)), [])
withben('clip', stand('focus', look=(60.0, -0.1, 3.6), head=(-25, 0, 0), right='clutch_chest', left='clutch_belly'), [lab('HARNESS', max(0.05, rel(8, 'harness,', 'clip') - 0.2), dd('clip') - max(0.05, rel(8, 'harness,', 'clip') - 0.2) - 0.1)])
withben('rise', hang('focus', look=(60.0, -6.0, 1.0)), [])
ep.sound(T['rise'] + 0.05, 'engine', 0.8)
# 10 over the rooftops, across the Dnipro, cover drones
withben('rooftops', hang('focus', look=(60.0, -6.0, 0.6)), [lab('ROOFTOPS', 0.15, dd('rooftops') - 0.3, color='white')])
withben('river', hang('focus', look=(60.0, -6.0, 0.4)), [lab('DNIPRO RIVER', max(0.05, rel(9, 'Dnipro,', 'river') - 0.2), dd('river') - max(0.05, rel(9, 'Dnipro,', 'river') - 0.2) - 0.1)])
withben('cover', hang('worry', look=(57.0, -6.0, 6.0)), [lab('COVER DRONES', max(0.05, rel(9, 'drones', 'cover') - 0.2), dd('cover') - max(0.05, rel(9, 'drones', 'cover') - 0.2) - 0.1, color='white')])
# 11 twenty minutes; landed in Kherson; cold, arm tired, but free
withben('minutes', hang('focus'), [KW.fx.counter(0, 20, ' MINUTES', at=0.1, dur=0.8, pos=(0.5, Y), size=1.85, color='yellow')])
withben('landed', hang('relief', look=(60.0, -6.0, 1.0)), [lab('KHERSON', max(0.05, rel(10, 'Kherson,', 'landed') - 0.15), dd('landed') - max(0.05, rel(10, 'Kherson,', 'landed') - 0.15) - 0.1, color='white')])
ep.sound(T['landed'] + 0.75, 'thud', 0.7)
withben('cold', stand('relief', look=(60.6, -3.0, 1.5), head=(12, 0, 0), right='clutch_chest'), [lab('ARM TIRED', max(0.05, rel(10, 'arm', 'cold') - 0.15), dd('cold') - max(0.05, rel(10, 'arm', 'cold') - 0.15) - 0.1, color='white')], cam=KW.cam.medium(ben, side=-25, push=0.05))
withben('free', stand('relief', look=(60.6, -3.0, 1.62)), [lab('FREE', max(0.05, rel(10, 'free.', 'free') - 0.15), dd('free') - max(0.05, rel(10, 'free.', 'free') - 0.15) - 0.05, color='green', size=1.3)],
        cam=KW.cam.face(ben, push=0.1, side=8))
# 12 he joins the marines who saved him; many like him are still there -> loop to the hook
withben('joining', stand('focus', look=(60.2, -30.0, 3.0)), [lab('JOINING THEM', max(0.05, rel(11, 'joining', 'joining') - 0.15), dd('joining') - max(0.05, rel(11, 'joining', 'joining') - 0.15) - 0.1, color='green')])
world('still_there', [lab('MANY STILL THERE', max(0.05, rel(11, 'many', 'still_there') - 0.15), dd('still_there') - max(0.05, rel(11, 'many', 'still_there') - 0.15) - 0.05, color='red', size=1.0)])
withben('loop', hang('focus', look=(60.0, -6.0, 1.2)), [], cam=KW.cam.loop())
ep.cap_loop = 0.25
def _ldk(f):       # labels 3 m in front of the lens outdoors (the drone, its line and props are close to the lens)
    sh = ep.shot_at(f / 24.0); return None if sh.name in ROOM + ('cold', 'free') else 3.0     # 16 Dec: in cold/free Ben's head is nearer than 3 m and hid ARM TIRED
ep.label_dk = _ldk; ep.counter_dk = True
ep.hook_inside = ['hook_wide']     # True Story: the 'inside the event' beat is the wide over the river at 0.95 s
ep.waive = {
    'duration': 'owner weekly_plan.md: Thu "True Story" runs 40-60 s (this one about 52 s)',
}
ep.waive['script has'] = 'owner weekly_plan.md 40-60 s Thu slot: about 150 words in 12 first-person lines'
ep.waive[f'{len(ep.shots)} shots'] = 'owner weekly_plan.md 40-60 s Thu slot: a ~52 s story needs more than 19 cuts at Zack pace'
ep.run()
