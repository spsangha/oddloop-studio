"""Kinda Wild Films - Wild News in 3D (Tue 15 Dec 2026): the real-life "Up" house flew over California on 609 helium balloons.
News 11-13 Dec 2026: LA Times 12 Dec (Emily Woodruff), KTLA, Economic Times, Complex, Smithsonian How Things Fly (buoyancy).
Facts with source quotes: kindawild/new11_uphouse/facts.md.  Cast: Maya (HG f_young_hispanic, a resident who looks up) +
Howard (expert, HG m_old_caucasian).  The real crew (Khare, Kennell, Trappe, Eimers) is never shown: the house is seen from
outside only, windows lit warm.  Everything in the sky is built here (build_hook): the house (green / yellow / pink, blue
trim, porch, chimney, tail N878UP), a 609-balloon cluster on a load ring, rolling Temecula hills with Lake Skinner, the
Coachella desert with the Salton Sea and a school, the popped balloons at landing, and the 2010 57-balloon cluster.
Sky shots run on a Nishita sky + sun (frame_hook) far from the stage sets; the episode camera (cam_fn) frames them.
"""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_uphouse', injury='house',
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_uphouse.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.25)
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
doc = ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02', clipboard=True)
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.lower()) if w.lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
ep.label_outline = True; ep.label_maxw = 860.0
Y = 0.84
def lab(t, at, dur=1.2, y=Y, color='yellow', size=1.0):
    return KW.fx.label(t, at=max(0.0, at), pos=(0.5, y), dur=max(0.4, dur), color=color, size=size)
# ---- world places --------------------------------------------------------------------------------------------------------
HILLS = (5000.0, 0.0, 0.0); DESERT = (20000.0, 0.0, 0.0)
STREET_HOUSE = (-14.0, -52.0, 14.0)          # the house in the sky in front of Maya (she faces -y), for the street shots
LAKE = (300.0, 230.0); LAKE_Z = 2.0                                # Lake Skinner water level (hills-local)
SEA_Z = -1.0
CL_UP = 34.0; CL_R = (13.2, 13.2, 10.9); RING_Z = 11.0; BR = 1.15     # cluster centre above the house base, radii, ring, balloon r
# ---- shot starts from the vo.json word times -------------------------------------------------------------------------------
T = dict(hook_street=0.0, sky_under=0.95, sky_house=W(0, 'lifted') - 0.1, sky_cluster=W(0, 'helium') - 0.1,
         launch_lake=L(1) - 0.1, launch_wide=W(1, 'near') - 0.1, launch_rise=W(1, 'at') - 0.1,
         maya_up=L(2) - 0.1, sky_front=W(2, 'it') - 0.1, sky_porch=W(2, 'from') - 0.1,
         howard=L(3) - 0.1, balloon=W(3, 'lighter') - 0.3, pushed=W(3, 'so') - 0.1,
         crew=L(4) - 0.1, weight=W(4, '8,000 pounds') - 0.1, hours=W(4, '24 hours') - 0.1, first=W(4, 'a') - 0.1,
         climb=L(5) - 0.1, drift=W(5, 'and') - 0.1,
         salton=L(6) - 0.1, left=W(6, 'it') - 0.1, school=W(6, 'came') - 0.1,
         landed=L(7) - 0.1, popped=W(7, 'with') - 0.1,
         rec_house=L(8) - 0.1, rec_2010=W(8, 'belongs') - 0.1, rec_57=W(8, 'in 2010') - 0.1, loop_street=W(8, 'balloons') + 0.1)
def nx(name):
    ks = list(T); i = ks.index(name); return T[ks[i + 1]] if i + 1 < len(ks) else ep.duration
def dd(name): return nx(name) - T[name]
def rel(i, w, name): return W(i, w) - T[name]
# ---- per-shot sky state: scene, house place (scene-local), heading, rise, popped, which cluster; camera keys house-relative ---
# cam = (pos0, tgt0, pos1, tgt1, lens) in house-local metres (x right of the house front, -y = in front of the porch, z up)
SKY = {
    'sky_under': dict(sc='hills', h=(-1400, 800, 820), rz=8, cam=((7.0, -15.0, -5.0), (0.0, 0.0, 15.0), (6.2, -13.8, -4.4), (0.0, 0.0, 17.0), 18)),
    'sky_house': dict(sc='hills', h=(-1400, 800, 822), rz=8, cam=((-13.0, -21.0, 2.0), (0.0, 0.0, 8.0), (-11.5, -19.0, 2.6), (0.0, 0.0, 9.0), 30)),
    'sky_cluster': dict(sc='hills', h=(-1400, 800, 824), rz=8, cam=((-48.0, -72.0, 14.0), (0.0, 0.0, 19.0), (-44.0, -66.0, 15.0), (0.0, 0.0, 19.5), 30)),
    'launch_lake': dict(sc='hills', h=(0, 0, 0), rz=-20, cam=((-55.0, -88.0, 24.0), (0.0, 0.0, 12.0), (-50.0, -80.0, 22.0), (0.0, 0.0, 13.0), 26)),
    'launch_wide': dict(sc='hills', h=(0, 0, 0), rz=-20, cam=((140.0, -230.0, 60.0), (20.0, 0.0, 14.0), (132.0, -220.0, 62.0), (20.0, 0.0, 16.0), 30), rise=(0.0, 0.6)),
    'launch_rise': dict(sc='hills', h=(0, 0, 0), rz=-20, cam=((-26.0, -40.0, 1.6), (0.0, 0.0, 6.0), (-24.0, -37.0, 1.8), (0.0, 0.0, 16.0), 24), rise=(0.6, 14.0)),
    'sky_front': dict(sc='hills', h=(-1700, 900, 900), rz=-4, cam=((0.0, -26.0, 4.0), (0.0, 0.0, 4.5), (0.0, -23.0, 4.2), (0.0, 0.0, 5.0), 35)),
    'sky_porch': dict(sc='hills', h=(-1700, 900, 901), rz=-4, cam=((4.0, -11.0, 2.4), (-0.4, -3.2, 1.6), (3.4, -10.0, 2.3), (-0.4, -3.2, 1.7), 30)),
    'pushed': dict(sc='hills', h=(-1800, 950, 960), rz=0, cam=((0.0, -60.0, -6.0), (0.0, 0.0, 26.0), (0.0, -56.0, -4.0), (0.0, 0.0, 28.0), 35), rise=(0.0, 3.0)),
    'crew': dict(sc='hills', h=(-2000, 1000, 1100), rz=12, cam=((-55.0, -80.0, 10.0), (0.0, 0.0, 22.0), (-50.0, -74.0, 11.0), (0.0, 0.0, 22.0), 30)),
    'weight': dict(sc='hills', h=(-2000, 1000, 1101), rz=12, cam=((7.0, -13.0, -3.5), (0.0, 0.0, 2.0), (6.0, -12.0, -3.0), (0.0, 0.0, 2.2), 26)),
    'hours': dict(sc='hills', h=(-2100, 1050, 1150), rz=20, cam=((40.0, -150.0, 50.0), (0.0, 0.0, 22.0), (36.0, -140.0, 48.0), (0.0, 0.0, 22.0), 35)),
    'first': dict(sc='hills', h=(-2100, 1050, 1152), rz=20, cam=((-30.0, -38.0, -4.0), (0.0, 0.0, 16.0), (-27.0, -34.0, -3.0), (0.0, 0.0, 17.0), 24)),
    'climb': dict(sc='hills', h=(-2600, 1300, 3700), rz=30, cam=((10.0, -16.0, 26.0), (0.0, 0.0, -4.0), (9.0, -14.0, 24.0), (0.0, 0.0, -6.0), 24), rise=(0.0, 6.0)),
    'drift': dict(sc='hills', h=(-3000, 1500, 3700), rz=40, cam=((250.0, -420.0, 120.0), (0.0, 0.0, 20.0), (230.0, -400.0, 115.0), (-8.0, 0.0, 20.0), 30), drift=(0.0, -14.0)),
    'salton': dict(sc='desert', h=(-500, -900, 1400), rz=180, cam=((-20.0, -120.0, 46.0), (0.0, 0.0, 8.0), (-18.0, -110.0, 43.0), (0.0, 0.0, 8.0), 26)),
    'left': dict(sc='desert', h=(-300, -500, 900), rz=50, turn=(50, 0), cam=((-140.0, -160.0, 160.0), (0.0, 0.0, 10.0), (-130.0, -150.0, 150.0), (0.0, 0.0, 10.0), 30), drift=(0.0, 12.0)),
    'school': dict(sc='desert', h=(0, 0, 60), rz=0, cam=((-120.0, -170.0, 70.0), (40.0, 40.0, 10.0), (-110.0, -160.0, 62.0), (40.0, 40.0, 8.0), 26), rise=(0.0, -40.0)),
    'landed': dict(sc='desert', h=(0, 0, 0), rz=0, cam=((-40.0, -62.0, 3.0), (0.0, 0.0, 12.0), (-37.0, -58.0, 3.2), (0.0, 0.0, 12.0), 26), popped=True),
    'popped': dict(sc='desert', h=(0, 0, 0), rz=0, cam=((-14.0, -24.0, 4.0), (0.0, 0.0, 16.0), (-12.0, -22.0, 4.5), (0.0, 0.0, 17.0), 30), popped=True),
    'rec_house': dict(sc='desert', h=(0, 0, 0), rz=0, cam=((24.0, -40.0, 2.4), (0.0, 0.0, 10.0), (22.0, -37.0, 2.6), (0.0, 0.0, 10.5), 26), popped=True),
    'rec_2010': dict(sc='hills', h=(-1500, 700, 1200), rz=0, cl='57', cam=((0.0, -40.0, 4.0), (0.0, 0.0, 9.0), (0.0, -36.0, 4.5), (0.0, 0.0, 9.5), 35), rise=(0.0, 2.0)),
    'rec_57': dict(sc='hills', h=(-1500, 700, 1202), rz=0, cl='57', cam=((6.0, -14.0, -3.0), (0.0, 0.0, 8.0), (5.0, -12.5, -2.5), (0.0, 0.0, 8.5), 24), rise=(0.0, 1.0)),
}
STREET_CAMS = {   # absolute (the street set is around the origin; Maya stands at (0, 0) facing -y)
    'hook_street': ((0.62, 0.62, 1.05), (-0.95, -3.2, 2.55), (0.58, 0.56, 1.06), (-0.95, -3.2, 2.62), 24),
    'loop_street': ((0.62, 0.62, 1.05), (-0.95, -3.2, 2.55), (0.62, 0.62, 1.05), (-0.95, -3.2, 2.55), 24),
}
# ---- the set pieces ----------------------------------------------------------------------------------------------------------
R = {}
def _ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def _hm(name, col, rough=0.55, coat=0.0, wave=None, bump=0.15):
    import bpy, kwlib as Lb
    m = Lb.mat(name, col, rough, coat=coat)
    if wave:      # clapboard siding: horizontal board lines from object z
        nt = m.node_tree; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'FRACT'; mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 1.0 / wave
        bp_ = nt.nodes.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = 0.55; bp_.inputs['Distance'].default_value = 0.02
        nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mul.inputs[0]); nt.links.new(mul.outputs[0], mth.inputs[0])
        nt.links.new(mth.outputs[0], bp_.inputs['Height']); nt.links.new(bp_.outputs['Normal'], b.inputs['Normal'])
    elif bump: Lb.bumpy(m, 30.0, bump, dist=0.01)
    return m
def _gable(name, w, d, h, z0, mt, c, y0=0.0):
    """triangular prism gable end wall pair (x across, roof ridge along y)"""
    import bpy
    v = []; f = []
    for y in (y0 - d / 2, y0 + d / 2):
        v += [(-w / 2, y, z0), (w / 2, y, z0), (0.0, y, z0 + h)]
    f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update(); o = bpy.data.objects.new(name, me); c.objects.link(o); o.data.materials.append(mt); return o
def build_house(c):
    import bpy, kwlib as Lb
    root = bpy.data.objects.new('uh_house_root', None); c.objects.link(root)
    yel = _hm('uh_yellow', (0.86, 0.72, 0.36), wave=0.16); pink = _hm('uh_pink', (0.86, 0.46, 0.55), wave=0.16); grn = _hm('uh_green', (0.42, 0.62, 0.42), wave=0.16)
    blue = _hm('uh_blue', (0.12, 0.33, 0.62), 0.45); white = _hm('uh_white', (0.88, 0.86, 0.8), 0.5); roofm = _hm('uh_roof', (0.2, 0.17, 0.16), 0.8, bump=0.6)
    brick = _hm('uh_brick', (0.5, 0.2, 0.14), 0.85, bump=0.5); steel = Lb.mat('uh_steel', (0.12, 0.12, 0.13), 0.5, metal=0.7)
    glass = Lb.mat('uh_glass', (0.9, 0.7, 0.4), 0.2, emit=(1.0, 0.72, 0.38), es=3.5)
    parts = []
    W_, D_, H_ = 6.0, 7.0, 3.0
    parts.append(Lb.box('uh_base', (W_ + 0.1, D_ + 0.1, 0.35), (0, 0, 0.175), _hm('uh_floor', (0.32, 0.26, 0.2), 0.8, bump=0.3), c, bev=0.02))            # steel lifting frame under the floor
    parts.append(Lb.box('uh_front', (W_, 0.14, H_), (0, -D_ / 2, 0.35 + H_ / 2), yel, c, bev=0.0))
    parts.append(Lb.box('uh_back', (W_, 0.14, H_), (0, D_ / 2, 0.35 + H_ / 2), yel, c, bev=0.0))
    parts.append(Lb.box('uh_left', (0.14, D_, H_), (-W_ / 2, 0, 0.35 + H_ / 2), grn, c, bev=0.0))
    parts.append(Lb.box('uh_right', (0.14, D_, H_), (W_ / 2, 0, 0.35 + H_ / 2), grn, c, bev=0.0))
    zt = 0.35 + H_
    parts.append(_gable('uh_gable', W_, D_ - 0.02, 2.2, zt, pink, c))                                            # pink gable ends
    rl = math.hypot(W_ / 2 + 0.45, 2.2 + 0.3)
    for s in (-1, 1):
        a = math.degrees(math.atan2(2.2, W_ / 2)) * s
        o = Lb.box(f'uh_roof{s}', (rl, D_ + 0.7, 0.16), (s * (W_ / 4 + 0.1), 0, zt + 1.12), roofm, c, bev=0.01, rot=(0, a, 0)); parts.append(o)
    for x in (-W_ / 2, W_ / 2):           # blue corner boards
        for y in (-D_ / 2, D_ / 2): parts.append(Lb.box('uh_corner', (0.2, 0.2, H_), (x, y, 0.35 + H_ / 2), blue, c, bev=0.0))
    parts.append(Lb.box('uh_belt', (W_ + 0.12, D_ + 0.12, 0.16), (0, 0, zt), blue, c, bev=0.0))
    def window(x, y, z, w, h, side):
        if side in ('f', 'b'):
            sy = -1 if side == 'f' else 1
            parts.append(Lb.box('uh_wfr', (w + 0.24, 0.1, h + 0.24), (x, y + sy * 0.05, z), blue, c, bev=0.0))
            parts.append(Lb.box('uh_wgl', (w, 0.04, h), (x, y + sy * 0.09, z), glass, c, bev=0.0))
            parts.append(Lb.box('uh_wmv', (0.05, 0.05, h), (x, y + sy * 0.12, z), white, c, bev=0.0))
            parts.append(Lb.box('uh_wmh', (w, 0.05, 0.05), (x, y + sy * 0.12, z), white, c, bev=0.0))
            parts.append(Lb.box('uh_sill', (w + 0.36, 0.2, 0.08), (x, y + sy * 0.12, z - h / 2 - 0.14), white, c, bev=0.0))
        else:
            sx = -1 if side == 'l' else 1
            parts.append(Lb.box('uh_wfr', (0.1, w + 0.24, h + 0.24), (x + sx * 0.05, y, z), blue, c, bev=0.0))
            parts.append(Lb.box('uh_wgl', (0.04, w, h), (x + sx * 0.09, y, z), glass, c, bev=0.0))
            parts.append(Lb.box('uh_wmv', (0.05, 0.05, h), (x + sx * 0.12, y, z), white, c, bev=0.0))
            parts.append(Lb.box('uh_wmh', (0.05, w, 0.05), (x + sx * 0.12, y, z), white, c, bev=0.0))
            parts.append(Lb.box('uh_sill', (0.2, w + 0.36, 0.08), (x + sx * 0.12, y, z - h / 2 - 0.14), white, c, bev=0.0))
    zw = 0.35 + 1.7
    window(1.6, -D_ / 2, zw, 1.1, 1.3, 'f')                                   # front: one window right of the door
    window(-1.8, D_ / 2, zw, 1.1, 1.3, 'b'); window(1.8, D_ / 2, zw, 1.1, 1.3, 'b')
    for y in (-1.7, 1.7):
        window(-W_ / 2, y, zw, 1.1, 1.3, 'l'); window(W_ / 2, y, zw, 1.1, 1.3, 'r')
    window(0, -D_ / 2, zt + 0.85, 0.8, 0.8, 'f')                               # attic window in the pink gable
    # door + porch (front, -y)
    parts.append(Lb.box('uh_door', (0.95, 0.08, 2.05), (-1.2, -D_ / 2 - 0.07, 0.35 + 1.03), blue, c, bev=0.01))
    parts.append(Lb.box('uh_doorfr', (1.2, 0.06, 2.25), (-1.2, -D_ / 2 - 0.04, 0.35 + 1.12), white, c, bev=0.0))
    parts.append(Lb.box('uh_knob', (0.06, 0.06, 0.06), (-0.85, -D_ / 2 - 0.13, 0.35 + 1.0), Lb.mat('uh_brass', (0.8, 0.6, 0.25), 0.3, metal=1.0), c, bev=0.0))
    parts.append(Lb.box('uh_porch', (W_ + 0.2, 1.7, 0.16), (0, -D_ / 2 - 0.85, 0.42), white, c, bev=0.0))
    parts.append(Lb.box('uh_porchroof', (W_ + 0.3, 1.9, 0.12), (0, -D_ / 2 - 0.9, 0.35 + 2.55), roofm, c, bev=0.0, rot=(-8, 0, 0)))
    for x in (-W_ / 2 + 0.15, -0.3, W_ / 2 - 0.15):
        parts.append(Lb.cyl('uh_post', 0.07, 2.2, (x, -D_ / 2 - 1.6, 0.35 + 1.2), white, c, verts=12))
    for x in (-W_ / 2 + 0.15, W_ / 2 - 0.15):
        cx = (x + (-0.3 if x < 0 else -0.3)) / 2
    parts.append(Lb.box('uh_rail', (W_ / 2 + 0.2, 0.06, 0.06), (W_ / 4 - 0.15, -D_ / 2 - 1.6, 0.35 + 0.95), white, c, bev=0.0))
    for k in range(9):
        parts.append(Lb.box('uh_spindle', (0.04, 0.04, 0.55), (0.0 + k * 0.32, -D_ / 2 - 1.6, 0.35 + 0.68), white, c, bev=0.0))
    parts.append(Lb.box('uh_chim', (0.7, 0.7, 2.6), (1.4, 0.8, zt + 1.4), brick, c, bev=0.01))
    # tail number on the side wall (right)
    ink = Lb.mat('uh_ink', (0.05, 0.05, 0.08), 0.6)
    o = Lb.text3d('uh_tail', 'N878UP', 0.32, ink, c, extrude=0.05); o.rotation_euler = (math.radians(90), 0, math.radians(90)); o.location = (W_ / 2 + 0.09, 0.0, 0.35 + 0.55); parts.append(o)
    for o in parts:
        if o.parent is None: o.parent = root
    return root
def _balloon_mesh(name, popped=False):
    import bpy, bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=BR)
    for v in bm.verts:
        z = v.co.z / BR
        v.co.z *= 1.12
        if z < -0.3: k = 1.0 - 0.45 * (-0.3 - z) / 0.7; v.co.x *= k; v.co.y *= k          # teardrop bottom
        if popped:
            r = random.Random(int(abs(v.co.x * 997 + v.co.y * 131 + v.co.z * 17)))
            v.co.x *= 0.32 + 0.14 * r.random(); v.co.y *= 0.32 + 0.14 * r.random(); v.co.z = v.co.z * 0.75 - 0.6
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me
def build_cluster(c, n, cr, name):
    """n balloons in an ellipsoid around (0, 0, CL_UP) house-local; strings to the load ring; straps ring -> house corners"""
    import bpy, kwlib as Lb
    root = bpy.data.objects.new(f'uh_{name}_root', None); c.objects.link(root)
    cols = [(0.92, 0.12, 0.1), (0.98, 0.62, 0.05), (0.98, 0.88, 0.12), (0.2, 0.68, 0.25), (0.1, 0.45, 0.9), (0.55, 0.22, 0.75), (0.95, 0.4, 0.62), (0.1, 0.75, 0.8)]
    mats = []
    for i, col in enumerate(cols):
        m = Lb.mat(f'uh_latex{i}', col, 0.28, coat=0.5); mats.append(m)
    me = _balloon_mesh(f'uh_bm_{name}'); me.materials.append(mats[0]); mp = _balloon_mesh(f'uh_bmp_{name}', popped=True); mp.materials.append(mats[0])
    rnd = random.Random(609 if n > 100 else 57); pts = []
    # random points in the ellipsoid, then a few relax passes so balloons touch but never sit inside each other -> a full,
    # round, packed bunch (like the real 609 cluster) instead of shells with gaps
    sc = 1.0; ax = [r * sc for r in cr]; cz = CL_UP if n > 100 else CL_UP * 0.42
    while len(pts) < n:
        q = [rnd.uniform(-1, 1) for _ in range(3)]
        if q[0] ** 2 + q[1] ** 2 + q[2] ** 2 <= 1.0: pts.append([q[0] * ax[0], q[1] * ax[1], q[2] * ax[2]])
    md = 2.0 * BR * 0.92
    for _ in range(10):
        for i in range(n):
            pi_ = pts[i]
            for j in range(i + 1, n):
                pj = pts[j]; dx = pj[0] - pi_[0]; dy = pj[1] - pi_[1]; dz = pj[2] - pi_[2]; d2 = dx * dx + dy * dy + dz * dz
                if d2 < md * md:
                    d = math.sqrt(d2) + 1e-6; k = 0.5 * (md - d) / d
                    pi_[0] -= dx * k; pi_[1] -= dy * k; pi_[2] -= dz * k; pj[0] += dx * k; pj[1] += dy * k; pj[2] += dz * k
        for q in pts:          # keep inside the ellipsoid
            e = math.sqrt((q[0] / ax[0]) ** 2 + (q[1] / ax[1]) ** 2 + (q[2] / ax[2]) ** 2)
            if e > 1.0: q[0] /= e; q[1] /= e; q[2] /= e
    pts = [(q[0], q[1], q[2] + cz) for q in pts]
    objs = []
    for i, p in enumerate(pts):
        o = bpy.data.objects.new(f'uh_{name}_b{i}', me); c.objects.link(o); o.location = p; o.parent = root
        o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mats[rnd.randrange(len(mats))]
        o.rotation_euler = (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15), rnd.uniform(0, 6.28)); objs.append(o)
    ring_z = RING_Z if n > 100 else 4.2
    cu = bpy.data.curves.new(f'uh_{name}_strings', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.006 if n > 100 else 0.006; cu.bevel_resolution = 1
    for p in pts:
        sp = cu.splines.new('POLY'); sp.points.add(1)
        a = math.atan2(p[1], p[0]); rr = 0.9 if n > 100 else 0.3
        sp.points[0].co = (p[0], p[1], p[2] - BR * 1.1, 1); sp.points[1].co = (rr * math.cos(a), rr * math.sin(a), ring_z, 1)
    if n > 100:
        for x, y in ((-3.1, -3.6), (3.1, -3.6), (-3.1, 3.6), (3.1, 3.6)):
            sp = cu.splines.new('POLY'); sp.points.add(1); sp.points[0].co = (x, y, 0.3, 1); sp.points[1].co = (0.0, 0.0, ring_z, 1)
    so = bpy.data.objects.new(f'uh_{name}_str', cu); c.objects.link(so); so.parent = root
    so.data.materials.append(Lb.mat('uh_string', (0.62, 0.62, 0.6), 0.6))
    rg = bpy.data.meshes.new(f'uh_{name}_ringm')
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.95 if n > 100 else 0.32, radius2=0.95 if n > 100 else 0.32, depth=0.12); bm.to_mesh(rg); bm.free()
    ro = bpy.data.objects.new(f'uh_{name}_ring', rg); c.objects.link(ro); ro.location = (0, 0, ring_z); ro.parent = root
    ro.data.materials.append(Lb.mat('uh_ringmat', (0.15, 0.15, 0.16), 0.4, metal=0.8))
    if n < 100:      # the 2010 load: a small seat under the ring (no person shown)
        Lb.box('uh_seat', (0.6, 0.55, 0.12), (0, 0, 0.5), Lb.mat('uh_seatm', (0.3, 0.25, 0.2), 0.6), c, bev=0.02).parent = root
        Lb.box('uh_seatb', (0.6, 0.08, 0.6), (0, 0.26, 0.8), Lb.mat('uh_seatm2', (0.3, 0.25, 0.2), 0.6), c, bev=0.02).parent = root
        cu2 = bpy.data.curves.new('uh_57_hang', 'CURVE'); cu2.dimensions = '3D'; cu2.bevel_depth = 0.01
        for x, y in ((-0.28, -0.25), (0.28, -0.25), (-0.28, 0.25), (0.28, 0.25)):
            sp = cu2.splines.new('POLY'); sp.points.add(1); sp.points[0].co = (x, y, 0.56, 1); sp.points[1].co = (0, 0, 4.2, 1)
        ho = bpy.data.objects.new('uh_57_hang', cu2); c.objects.link(ho); ho.parent = root; ho.data.materials.append(Lb.mat('uh_string2', (0.85, 0.85, 0.82), 0.6))
    return dict(root=root, balloons=objs, me=me, popped=mp, pts=pts)
def _noise2(x, y, sc, oct=4):
    from mathutils import noise, Vector
    return noise.fractal(Vector((x / sc, y / sc, 0.37)), 0.5, 2.0, oct)
def h_hills(x, y):
    h = 120.0 * _noise2(x, y, 900.0) + 40.0 * _noise2(x + 77, y - 31, 260.0, 3) + 60.0
    d0 = math.hypot(x, y); h = h * _ease((d0 - 60.0) / 400.0) + 6.0 * (1 - _ease((d0 - 60.0) / 400.0))     # flat launch field
    dl = math.hypot((x - LAKE[0]) / 1.6, y - LAKE[1]); h = min(h, LAKE_Z - 8.0 + 0.01 * dl * dl / 30.0)   # Lake Skinner basin east of the field
    e = _ease((max(abs(x), abs(y)) - 3300.0) / 1000.0); h = h * (1 - e) + 1.0 * e
    return h
def h_desert(x, y):
    h = 6.0 * _noise2(x, y, 300.0, 3) + 2.0
    m = max(0.0, abs(x + 300.0) - 2600.0); h += 0.25 * m + 900.0 * _ease((abs(x + 300.0) - 2600.0) / 2500.0) * (0.6 + 0.4 * _noise2(x, y, 700.0))   # ranges on both sides
    k = _ease((-1500.0 - y) / 300.0); h = h * (1 - k) + (SEA_Z - 4.0) * k        # the Salton Sea basin to the south (-y)
    e = _ease((max(abs(x), abs(y)) - 5000.0) / 900.0); h = h * (1 - e) + (SEA_Z - 4.0 if y < -1500 else 2.0) * e
    return h
def _terrain(name, fn, c, size, n, mat, org):
    import bpy
    v = []; f = []
    for j in range(n + 1):
        for i in range(n + 1):
            x = -size / 2 + size * i / n; y = -size / 2 + size * j / n; v.append((x, y, fn(x, y)))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i; f.append((a, a + 1, a + n + 2, a + n + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); c.objects.link(o); o.location = org; o.data.materials.append(mat); return o
HAZE_NODES = []
def _ground_mat(name, c_low, c_high, hz, haze=None, scale=0.004):
    """two-tone terrain + aerial perspective: mix toward the Nishita sky seen just above the horizon in the same direction,
    by camera distance (Light Path ray length) -> far ground melts into the real horizon colour, never a white add"""
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.95
    out = nt.nodes['Material Output']
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale * 1000; nz.inputs['Detail'].default_value = 8
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.001, 0.001, 0.001)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (*c_low, 1); rp.color_ramp.elements[1].color = (*c_high, 1)
    rp.color_ramp.elements[0].position = 0.35; rp.color_ramp.elements[1].position = 0.65
    nt.links.new(nz.outputs['Fac'], rp.inputs[0]); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    nz2 = nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 900.0; nz2.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
    bp_ = nt.nodes.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = 0.35; nt.links.new(nz2.outputs['Fac'], bp_.inputs['Height']); nt.links.new(bp_.outputs['Normal'], b.inputs['Normal'])
    lp = nt.nodes.new('ShaderNodeLightPath'); dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = -hz
    ex = nt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(lp.outputs['Ray Length'], dv.inputs[0]); nt.links.new(dv.outputs[0], ex.inputs[0]); nt.links.new(ex.outputs[0], inv.inputs[1])
    k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 0.94; nt.links.new(inv.outputs[0], k.inputs[0])
    # haze colour = the sky radiance just above the horizon along the view ray (direction = -Incoming, z flattened)
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Incoming'], sp.inputs[0])
    cb = nt.nodes.new('ShaderNodeCombineXYZ'); nx_ = nt.nodes.new('ShaderNodeMath'); nx_.operation = 'MULTIPLY'; nx_.inputs[1].default_value = -1.0
    ny_ = nt.nodes.new('ShaderNodeMath'); ny_.operation = 'MULTIPLY'; ny_.inputs[1].default_value = -1.0
    nt.links.new(sp.outputs['X'], nx_.inputs[0]); nt.links.new(sp.outputs['Y'], ny_.inputs[0]); nt.links.new(nx_.outputs[0], cb.inputs['X']); nt.links.new(ny_.outputs[0], cb.inputs['Y'])
    cb.inputs['Z'].default_value = 0.05
    vn = nt.nodes.new('ShaderNodeVectorMath'); vn.operation = 'NORMALIZE'; nt.links.new(cb.outputs[0], vn.inputs[0])
    sk = nt.nodes.new('ShaderNodeTexSky'); sk.sky_type = 'NISHITA'; sk.sun_disc = False; sk.altitude = 300.0; sk.air_density = 1.2; sk.dust_density = 1.6
    nt.links.new(vn.outputs[0], sk.inputs['Vector']); HAZE_NODES.append(sk)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 0.22; nt.links.new(sk.outputs['Color'], em.inputs['Color'])
    ms = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(k.outputs[0], ms.inputs[0]); nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(em.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs['Surface'])
    return m
def _water(name, col, c):
    import kwlib as Lb
    m = Lb.mat(name, col, 0.06, coat=0.0); Lb.bumpy(m, 2.0, 0.08, dist=0.5); return m
def build(rt):
    import bpy, kwlib as Lb
    c = Lb.coll('uh_sky'); R['coll'] = c
    R['house'] = build_house(c); R['cl'] = build_cluster(c, 609, CL_R, '609'); R['cl']['root'].parent = R['house']
    R['c57'] = build_cluster(c, 57, (5.8, 5.8, 5.0), '57')
    # popped balloons: 22 balloons near the cluster bottom turn into shrivelled skins hanging below it at landing
    bs = sorted(R['cl']['balloons'], key=lambda o: o.location.z)[:60]; rnd = random.Random(5); R['popset'] = rnd.sample(bs, 22)
    for o in R['popset']: o['p0'] = tuple(o.location)
    g = _ground_mat('uh_hills_mat', (0.2, 0.22, 0.1), (0.36, 0.31, 0.16), 9000.0)          # Temecula winter hills: dry gold-green
    R['hills'] = _terrain('uh_hills', h_hills, c, 9000.0, 220, g, HILLS)
    R['lake'] = Lb.box('uh_lake', (900.0, 700.0, 0.2), (HILLS[0] + LAKE[0], HILLS[1] + LAKE[1], LAKE_Z), _water('uh_lake_mat', (0.08, 0.2, 0.28), c), c, bev=0.0)
    gd = _ground_mat('uh_desert_mat', (0.42, 0.34, 0.24), (0.55, 0.46, 0.33), 12000.0)
    R['desert'] = _terrain('uh_desert', h_desert, c, 12000.0, 200, gd, DESERT)
    # ground skirts to the horizon (no Nishita 'below horizon' black past the terrain edge)
    R['skirt_h'] = Lb.box('uh_skirt_h', (160000.0, 160000.0, 1.0), (HILLS[0], HILLS[1], 0.0), g, c, bev=0.0)
    R['skirt_d'] = Lb.box('uh_skirt_d', (160000.0, 160000.0, 1.0), (DESERT[0], DESERT[1] - 1450.0 + 80000.0, 1.0), gd, c, bev=0.0)
    R['sea'] = Lb.box('uh_sea', (160000.0, 80000.0, 0.2), (DESERT[0], DESERT[1] - 1550.0 - 40000.0, SEA_Z), _water('uh_sea_mat', (0.14, 0.3, 0.36), c), c, bev=0.0)
    # field shrubs near the launch site and the landing site (scale: people-size bushes)
    sh = Lb.mat('uh_shrub', (0.12, 0.2, 0.08), 0.9); Lb.bumpy(sh, 8.0, 0.8, dist=0.1); rs = random.Random(11)
    shm = None
    for i in range(160):
        x = rs.uniform(-260, 260); y = rs.uniform(-260, 260)
        if math.hypot(x, y) < 30 or math.hypot((x - LAKE[0]) / 1.6, y - LAKE[1]) < 200: continue
        if shm is None: o = Lb.ico('uh_shrub0', 1.0, (0, 0, 0), sh, c, sub=2); shm = o.data
        else: o = bpy.data.objects.new('uh_shrub', shm); c.objects.link(o)
        s = rs.uniform(0.9, 2.2); o.scale = (s, s, s * 0.7); o.location = (HILLS[0] + x, HILLS[1] + y, h_hills(x, y) + s * 0.3)
    # the school near the landing (Desert Mirage High School, Thermal): low beige blocks, a sports field, a road
    beige = Lb.mat('uh_school', (0.78, 0.7, 0.58), 0.8); roofs = Lb.mat('uh_schoolroof', (0.55, 0.55, 0.55), 0.7)
    for (x, y, w, d) in ((70, 60, 60, 22), (70, 95, 60, 18), (140, 70, 24, 50), (30, 120, 30, 30)):
        Lb.box('uh_sch', (w, d, 5.0), (DESERT[0] + x, DESERT[1] + y, h_desert(x, y) + 2.5), beige, c, bev=0.0)
        Lb.box('uh_schr', (w + 1, d + 1, 0.4), (DESERT[0] + x, DESERT[1] + y, h_desert(x, y) + 5.2), roofs, c, bev=0.0)
    turf = Lb.mat('uh_turf', (0.18, 0.38, 0.14), 0.85)
    Lb.box('uh_field', (100.0, 60.0, 0.3), (DESERT[0] + 80, DESERT[1] - 20, h_desert(80, -20) + 0.2), turf, c, bev=0.0)
    lines = Lb.mat('uh_lines', (0.92, 0.92, 0.9), 0.6)
    for k in range(-4, 5): Lb.box('uh_line', (0.25, 54.0, 0.32), (DESERT[0] + 80 + k * 11, DESERT[1] - 20, h_desert(80, -20) + 0.22), lines, c, bev=0.0)
    asph = Lb.mat('uh_road', (0.08, 0.08, 0.085), 0.7)
    Lb.box('uh_road', (12.0, 3000.0, 0.3), (DESERT[0] - 95, DESERT[1], h_desert(-95, 0) + 0.1), asph, c, bev=0.0)
    palm_t = Lb.mat('uh_palmt', (0.3, 0.22, 0.14), 0.9); palm_c = Lb.mat('uh_palmc', (0.15, 0.24, 0.1), 0.85); Lb.bumpy(palm_c, 6.0, 0.9, dist=0.15)
    for i in range(10):        # a row of date palms along the road (Coachella Valley)
        x = -107.0; y = -120.0 + i * 24.0; z = h_desert(x, y)
        Lb.cyl('uh_palm', 0.3, 11.0, (DESERT[0] + x, DESERT[1] + y, z + 5.5), palm_t, c, verts=8)
        o = Lb.ico('uh_palmtop', 2.6, (DESERT[0] + x, DESERT[1] + y, z + 11.6), palm_c, c, sub=2); o.scale = (1.0, 1.0, 0.55)
    # Howard's studio balloon: one red helium balloon on a ribbon, tied to a balloon weight on the studio floor
    rm = Lb.mat('uh_red', (0.9, 0.06, 0.05), 0.28, coat=0.8, sss=0.1)
    bo = Lb.sphere('uh_sb', 0.15, (60.62, -0.12, 1.62), rm, None, seg=32, rings=16, scale=(1, 1, 1.15)); R['sb'] = bo
    Lb.into(Lb.coll('uh_studio'), [bo])
    wt = Lb.cyl('uh_sbw', 0.05, 0.07, (60.62, -0.12, 0.035), Lb.mat('uh_sbwm', (0.85, 0.75, 0.1), 0.3, metal=0.6), Lb.coll('uh_studio'), verts=24)
    rib = Lb.tube('uh_sbr', [(60.62, -0.12, 1.45), (60.625, -0.118, 0.8), (60.62, -0.12, 0.07)], 0.0025, Lb.mat('uh_ribbon', (0.95, 0.95, 0.95), 0.5), Lb.coll('uh_studio'), res=2)
    R['studio'] = [bo, wt, rib]
    # the Nishita sky world for the sky shots
    w = bpy.data.worlds.new('uh_world'); w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
    sk = nt.nodes.new('ShaderNodeTexSky'); sk.sky_type = 'NISHITA'; sk.sun_disc = False; sk.altitude = 300.0; sk.air_density = 1.2; sk.dust_density = 1.6
    nt.links.new(sk.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.22; R['world'] = w; R['sky'] = sk
    sd = bpy.data.lights.new('uh_sun', 'SUN'); sd.energy = 4.2; sd.angle = math.radians(0.6); sd.color = (1.0, 0.93, 0.82)
    so = bpy.data.objects.new('uh_sun', sd); c.objects.link(so); R['sun'] = so
    # the same house + cluster for the street shots: a linked copy (instance) placed in the sky in front of Maya
    ic = Lb.coll('uh_inst'); R['icoll'] = ic
    R['house'].hide_render = False
    print('uphouse build: balloons', len(R['cl']['balloons']), flush=True)
ep.build_hook = build
SUN = {'hills': (math.radians(19.0), math.radians(128.0)), 'desert': (math.radians(9.0), math.radians(232.0)), 'street': (math.radians(30.0), math.radians(150.0))}
def _sky_state(sh, u):
    s = SKY[sh.name]; org = HILLS if s['sc'] == 'hills' else DESERT
    x = _ease(u / sh.length) * 0.45 + 0.55 * u / sh.length
    hx, hy, hz = s['h']
    if s['h'][2] < 1.0:       # on the ground: base on the terrain
        hz = (h_hills if s['sc'] == 'hills' else h_desert)(hx, hy)
    if 'rise' in s: hz += s['rise'][0] + (s['rise'][1] - s['rise'][0]) * x
    if 'drift' in s: hx += s['drift'][0] * x; hy += s['drift'][1] * x
    rz = s['rz'] + (s['turn'][1] - s['turn'][0]) * _ease(u / sh.length) if 'turn' in s else s['rz']
    if s['sc'] == 'desert' and sh.name == 'school': hz = max(h_desert(hx, hy), hz)
    return s, org, (org[0] + hx, org[1] + hy, org[2] + hz), rz
def frame_hook(rt, t):
    import bpy
    from mathutils import Vector as V, Euler
    sh = ep.shot_at(t); u = t - sh.t; sky = sh.name in SKY; street = sh.name in STREET_CAMS; S = bpy.context.scene
    show = sky or street
    for o in R['coll'].all_objects:
        pass
    R['coll'].hide_render = not show
    for o in R['studio']: o.hide_render = sh.set != 'studio'
    rt.CAM.data.clip_end = 30000.0 if sky else (2000.0 if street else 200.0)
    if sky:
        s, org, P, rz = _sky_state(sh, u)
        house = R['house']; house.location = P; house.rotation_euler = (0.0, 0.0, math.radians(rz))
        sway = 0.6 * math.sin(t * 0.9); house.rotation_euler.x = math.radians(0.4 * sway)
        R['c57']['root'].location = P if s.get('cl') == '57' else (P[0], P[1], P[2] - 5000.0)
        if s.get('cl') == '57': house.location = (P[0], P[1], P[2] - 5000.0)
        pop = bool(s.get('popped'))
        for o in R['popset']:
            o.data = R['cl']['popped'] if pop else R['cl']['me']
            p0 = V(o['p0']); rg = V((0.0, 0.0, RING_Z)); dv = (rg - p0).normalized() * (7.0 if pop else 0.0); o.location = p0 + dv   # slide down its own string
        S.world = R['world']; el, az = SUN[s['sc']]; R['sky'].sun_elevation = el; R['sky'].sun_rotation = az
        for hn in HAZE_NODES: hn.sun_elevation = el; hn.sun_rotation = az; hn.altitude = R['sky'].altitude
        R['sun'].rotation_euler = Euler((math.pi / 2 - el, 0.0, az + math.pi / 2), 'XYZ'); R['sun'].hide_render = False
        for o, _, _ in rt.PL: o.hide_render = True
        for o, _, _ in getattr(rt, 'ML', []): o.hide_render = True
        S.view_settings.exposure = -0.2 if s['sc'] == 'hills' else -0.1
        rt.CAM.data.dof.use_dof = False
    elif street:
        house = R['house']; house.location = STREET_HOUSE; house.rotation_euler = (0.0, 0.0, math.radians(155.0)); house.rotation_euler.x = math.radians(0.3 * math.sin(t))
        R['c57']['root'].location = (0, 0, -5000.0)
        for o in R['popset']: o.data = R['cl']['me']; o.location = o['p0']
        el, az = SUN['street']; R['sun'].rotation_euler = Euler((math.pi / 2 - el, 0.0, az + math.pi / 2), 'XYZ'); R['sun'].hide_render = False
        for o in (R['hills'], R['desert'], R['lake'], R['sea'], R['skirt_h'], R['skirt_d']): o.hide_render = True
    hs = sky and SKY[sh.name]['sc'] == 'hills'; ds = sky and SKY[sh.name]['sc'] == 'desert'
    for o in (R['hills'], R['lake'], R['skirt_h']): o.hide_render = not hs          # one terrain at a time (the skirts are 160 km)
    for o in (R['desert'], R['sea'], R['skirt_d']): o.hide_render = not ds
ep.frame_hook = frame_hook
def cam_fn(rt, t):
    from mathutils import Vector as V, Matrix
    sh = ep.shot_at(t); u = t - sh.t
    if sh.name in SKY:
        s, org, P, rz = _sky_state(sh, u); p0, t0, p1, t1, lens = s['cam']
        x = _ease(u / sh.length) * 0.4 + 0.6 * u / sh.length
        Rz = Matrix.Rotation(math.radians(rz), 3, 'Z'); Pv = V(P)
        pos = Pv + Rz @ V(p0).lerp(V(p1), x); tg = Pv + Rz @ V(t0).lerp(V(t1), x)
        return pos, tg, V((0, 0, 1)), float(lens), 64.0, tg
    if sh.name in STREET_CAMS:
        p0, t0, p1, t1, lens = STREET_CAMS[sh.name]; x = u / sh.length
        if sh.name == 'loop_street':     # the loop lands on the frame-0 camera
            p0 = STREET_CAMS['hook_street'][2]; t0 = STREET_CAMS['hook_street'][3]; p1 = STREET_CAMS['hook_street'][0]; t1 = STREET_CAMS['hook_street'][1]
        pos = V(p0).lerp(V(p1), x); tg = V(t0).lerp(V(t1), x)
        return pos, tg, V((0, 0, 1)), float(lens), 5.6, V((0.0, -0.05, 1.6))
    ep.cam_fn = None
    try: return rt.cam_eval(sh, u)
    finally: ep.cam_fn = cam_fn
ep.cam_fn = cam_fn
# ---- shots ---------------------------------------------------------------------------------------------------------------------
LOOK_HOUSE = (STREET_HOUSE[0], STREET_HOUSE[1], STREET_HOUSE[2] + 8.0)
mstand = lambda face='surprise', **k: KW.pose('stand', at='street.walk', face=face, look=LOOK_HOUSE, **k)
def sky(name, fx=()):
    ep.shot(T[name], name, set='studio', fx=list(fx), cam=KW.cam.path([(0.0, (0, 0, 0), (0, 1, 0), 30.0), (1.0, (0, 0, 0), (0, 1, 0), 30.0)]))
ep.sound(0.0, 'thud', 1.0)
# 1 HOOK (0-4.8 s): Maya on her street, the house flying over her -> under the 609 balloons -> the house up close
ep.shot(0.0, 'hook_street', set='street', cast={maya: mstand('surprise')}, fx=[lab('REAL HOUSE', 0.05, dd('hook_street') - 0.05)],
        cam=KW.cam.path([(0.0, (0, 0, 0), (0, 1, 0), 24.0), (1.0, (0, 0, 0), (0, 1, 0), 24.0)]))
sky('sky_under', [lab('CALIFORNIA', max(0.05, rel(0, 'California,', 'sky_under') - 0.2), dd('sky_under') - max(0.05, rel(0, 'California,', 'sky_under') - 0.2) - 0.05)])
_c609 = KW.fx.counter(0, 609, ' BALLOONS', at=max(0.05, rel(0, '609', 'sky_house') - 0.1), dur=0.6, pos=(0.5, Y), size=1.2, color='yellow'); sky('sky_house', [_c609])
sky('sky_cluster', [lab('609 BALLOONS', 0.0, dd('sky_cluster') - 0.05, size=1.2)])
# 2 the launch: Lake Skinner, near Temecula, 8 a.m. Friday
sky('launch_lake', [lab('LAKE SKINNER', 0.05, dd('launch_lake') - 0.1)])
sky('launch_wide', [lab('TEMECULA', 0.05, dd('launch_wide') - 0.1)])
sky('launch_rise', [lab('FRIDAY 8 AM', 0.05, dd('launch_rise') - 0.1)])
ep.sound(T['launch_rise'] + 0.1, 'tick', 0.8)
# 3 people looked up; designed like the house from Pixar's Up
ep.shot(T['maya_up'], 'maya_up', set='street', cast={maya: mstand('surprise', head=(-22, 0, 0))}, fx=[lab('LOOK UP', 0.05, dd('maya_up') - 0.1)],
        cam=KW.cam.low_hero(maya, push=0.06))
sky('sky_front', [])
sky('sky_porch', [lab("PIXAR'S UP", max(0.05, rel(2, "Pixar's", 'sky_porch') - 0.15), dd('sky_porch') - max(0.05, rel(2, "Pixar's", 'sky_porch') - 0.15) - 0.05)])
# 4 "You see," Howard with one balloon: helium is seven times lighter than air -> each balloon is pushed up
ep.shot(T['howard'], 'howard', set='studio', cast={doc: KW.pose('stand', at='studio.centre', face='focus', left='clipboard', look=(60.62, -0.12, 1.62))},
        fx=[lab('HELIUM', max(0.05, rel(3, 'helium', 'howard') - 0.1), dd('howard') - max(0.05, rel(3, 'helium', 'howard') - 0.1) - 0.05)],
        cam=KW.cam.path([(0.0, (60.05, -1.95, 1.6), (60.3, -0.06, 1.52), 35.0), (dd('howard'), (60.08, -1.8, 1.6), (60.3, -0.06, 1.54), 35.0)], fstop=5.6))
ep.shot(T['balloon'], 'balloon', set='studio', cast={doc: KW.pose('stand', at='studio.centre', face='focus', left='clipboard', look=(60.62, -0.12, 1.62))}, fx=[lab('7X LIGHTER', 0.05, dd('balloon') - 0.1)],
        cam=KW.cam.path([(0.0, (60.62 - 0.5, -0.12 - 1.5, 1.45), (60.62, -0.12, 1.3), 50.0), (dd('balloon'), (60.62 - 0.45, -0.12 - 1.35, 1.47), (60.62, -0.12, 1.32), 50.0)], fstop=8.0))
sky('pushed', [lab('PUSHED UP', max(0.05, rel(3, 'pushed', 'pushed') - 0.2), dd('pushed') - max(0.05, rel(3, 'pushed', 'pushed') - 0.2) - 0.05, color='green')])
# 5 the goal: over 8,000 pounds for 24 hours, a world first
sky('crew', [lab('THE GOAL', 0.05, dd('crew') - 0.1)])
sky('weight', [lab('8,000 LB', 0.05, dd('weight') - 0.1)])
sky('hours', [lab('24 HOURS', 0.05, dd('hours') - 0.1)])
sky('first', [lab('WORLD FIRST', 0.05, dd('first') - 0.1, color='green')])
# 6 past 12,000 feet, 82 miles
sky('climb', [lab('12,000 FT', max(0.05, rel(5, '12,000 feet', 'climb') - 0.1), dd('climb') - max(0.05, rel(5, '12,000 feet', 'climb') - 0.1) - 0.05)])
sky('drift', [lab('82 MILES', max(0.05, rel(5, '82 miles', 'drift') - 0.15), dd('drift') - max(0.05, rel(5, '82 miles', 'drift') - 0.15) - 0.05)])
# 7 north of the Salton Sea, a sharp left, down near a high school
sky('salton', [lab('SALTON SEA', max(0.05, rel(6, 'Salton', 'salton') - 0.1), dd('salton') - max(0.05, rel(6, 'Salton', 'salton') - 0.1) - 0.05)])
sky('left', [lab('SHARP LEFT', 0.05, dd('left') - 0.1, color='red')])
ep.sound(T['left'] + 0.1, 'tick', 0.9)
sky('school', [lab('HIGH SCHOOL', max(0.05, rel(6, 'high', 'school') - 0.2), dd('school') - max(0.05, rel(6, 'high', 'school') - 0.2) - 0.05)])
# 8 landed safely after eight hours, several balloons popped
sky('landed', [lab('8 HOURS', max(0.05, rel(7, 'eight', 'landed') - 0.2), dd('landed') - max(0.05, rel(7, 'eight', 'landed') - 0.2) - 0.05)])
ep.sound(T['landed'] + 0.05, 'thud', 0.8)
sky('popped', [lab('POPPED', max(0.05, rel(7, 'popped.', 'popped') - 0.25), dd('popped') - max(0.05, rel(7, 'popped.', 'popped') - 0.25) - 0.05, color='red')])
# 9 the record still belongs to its pilot: 2010, just 57 balloons -> loop to Maya's street
sky('rec_house', [lab('NO RECORD', 0.05, dd('rec_house') - 0.1, color='red')])
sky('rec_2010', [lab('HIS RECORD', 0.05, dd('rec_2010') - 0.1)])
_57 = max(0.6, rel(8, '57', 'rec_57') - 0.15)          # '2010' cuts out, then 'JUST 57' pops in: sequential, never both
sky('rec_57', [lab('2010', 0.05, _57 - 0.1), lab('JUST 57', _57, dd('rec_57') - _57 - 0.05, color='green')])
ep.shot(T['loop_street'], 'loop_street', set='street', cast={maya: mstand('surprise')}, fx=[], cam=KW.cam.loop())
ep.cap_loop = 0.25
def _ldk(f):       # 15 Dec stills: in sky shots the 3D labels sat behind near balloons / strings / the chimney -> pin them 3 m in front of the lens (DOF is off there; 7.5 cm went jagged: float32 steps at x=20 km)
    sh = ep.shot_at(f / 24.0); return 3.0 if sh.name in SKY else None
ep.label_dk = _ldk; ep.counter_dk = True
ep.hook_inside = ['sky_under']      # Wild News has no body: the 'inside' beat is under the 609 balloons at 0.95 s
ep.waive = {
    'duration': 'owner weekly_plan.md: Tue "Wild News in 3D" runs 35-50 s (this one about 40.7 s)',
}
ep.waive['script has'] = 'owner weekly_plan.md 35-50 s Tue slot: about 120 words in 9 one-sentence lines'
ep.waive[f'{len(ep.shots)} shots'] = 'owner weekly_plan.md 35-50 s Tue slot: a ~41 s news Short needs more than 19 cuts at Zack pace (1.5 s per shot)'
ep.run()
