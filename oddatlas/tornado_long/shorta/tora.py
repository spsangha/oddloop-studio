# Odd Atlas - "Why do almost all the world's tornadoes hit the USA?" - code-built 3D (Blender 4.2, Cycles).
# Reusable scenes: relief globe + regional DEM patches (NA, Europe), air-stream tubes, storm clouds,
# particle tornadoes, prairie diorama, 1948 desk map. Every shot is timed to words.json (voice first).
# usage: blender -b -P tor.py -- cues OUT.json        (camera + 2D anchors only, fast)
#        blender -b -P tor.py -- frames A B [STEP]    (render frames A..B-1 into frames/)
#        blender -b -P tor.py -- stills F1,F2,...
import bpy, bmesh, json, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
A = os.environ.get('TOR_ASSETS', os.path.join(HERE, 'assets'))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['cues', 'cues.json']
MODE = argv[0]
FPS = 30; R = 10.0; MPU = R / 6371000.0
WORDS = json.load(open(os.path.join(HERE, 'words.json')))
DUR = round(WORDS[-1]['t1'] + 0.75, 2)
NF = int(round(DUR * FPS))
D0 = Vector((500, 0, 0)); MP = Vector((1000, 0, 0))
LIGHT = MODE == 'cues'
sc = bpy.context.scene

def fr(t): return int(round(t * FPS))
def ss(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, b): return ss((t - a) / (b - a)) if b > a else float(t >= a)
def pop(t, a, d=0.35):  # ease-out-back 0->1 with a small overshoot
    x = min(max((t - a) / d, 0.0), 1.0); c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def unit(lon, lat):
    lo, la = math.radians(lon), math.radians(lat)
    return Vector((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)))
def sph(lon, lat, alt=0.0): return unit(lon, lat) * (R + alt)
def east_north_up(lon, lat):
    up = unit(lon, lat); e = Vector((-math.sin(math.radians(lon)), math.cos(math.radians(lon)), 0)); nn = up.cross(e)
    return e, nn, up
def frame_at(lon, lat, alt=0.0, s=1.0, rot=0.0):
    e, nn, up = east_north_up(lon, lat)
    c, si = math.cos(rot), math.sin(rot)
    x = e * c + nn * si; y = -e * si + nn * c
    m = Matrix((x * s, y * s, up * s)).transposed().to_4x4(); m.translation = sph(lon, lat, alt)
    return m

# ---------------------------------------------------------------- shot list (times from the voice-over)
# orb keys: (t, lon, lat, alt, dist, heading, tilt) ; free keys: (t, (pos), (target))
SHOTS = [
    ('orb', [(0.0, -97, 38.0, 0, 19, 0, 12), (3.9, -97, 37.5, 0, 25, 0, 10), (6.95, -90, 34, 0, 34, 0, 6)]),
    ('orb', [(6.96, -90, 34, 0, 34, 0, 6), (9.10, -55, 28, 0, 37, 0, 4)]),
    ('orb', [(9.11, -100, 40, 0, 26, -10, 15), (11.0, -98, 39, 0, 24, -5, 18)]),
    ('orb', [(11.01, -98, 39, 0, 24, -5, 18), (13.3, -99, 35.5, 0, 9.5, 0, 46), (13.47, -99, 35.5, 0, 9.4, 0, 46)]),
    ('orb', [(13.48, -99, 35.5, 0, 9.4, 0, 46), (21.2, -97, 36.5, 0, 8.8, 8, 50)]),
    ('orb', [(21.23, -97, 36.5, 0, 8.8, 8, 50), (23.3, -91, 28.5, 0, 7.4, -4, 40), (29.9, -93, 31.5, 0, 8.6, -6, 46)]),
    ('orb', [(29.97, -93, 31.5, 0, 8.6, -6, 46), (31.6, -111, 46, 0, 10.5, 0, 20), (34.9, -110, 46, 0, 10.2, 0, 18),
             (36.6, -98, 42, 0, 15.5, 0, 10), (37.77, -98, 42, 0, 15.8, 0, 10)]),
    ('orb', [(37.78, -114, 40.0, 0.1, 8.2, 0, 56), (43.58, -108, 40.0, 0.1, 7.8, 0, 54)]),
    ('orb', [(43.59, -105, 36.5, 0.2, 10.5, 20, 58), (49.48, -101, 38.5, 0.2, 9.4, 12, 58)]),
    ('free', [(49.49, D0 + Vector((7.5, -12.5, 5.5)), D0 + Vector((0, 0, 2.0))), (52.2, D0 + Vector((6.5, -11, 4.8)), D0 + Vector((0, 0, 2.0))),
              (55.55, D0 + Vector((5.5, -10.5, 4.6)), D0 + Vector((0, 0, 2.6)))]),
    ('orb', [(55.56, -99, 35, 0, 8.4, 0, 54), (60.9, -98.5, 36.5, 0, 7.2, 0, 58), (64.62, -98, 37, 0, 6.4, 6, 61)]),
    ('orb', [(64.63, -98, 37, 0, 9.5, 0, 40), (66.3, -2.5, 53.0, 0, 13.5, 0, 16), (69.08, -2.0, 52.8, 0, 11.5, 0, 16)]),
    ('orb', [(69.09, -2.0, 52.8, 0, 11.5, 0, 16), (72.9, -1.6, 52.6, 0, 6.2, 0, 14), (76.97, -1.6, 52.4, 0, 6.8, 0, 18)]),
    ('free', [(76.98, D0 + Vector((0, -17.5, 4.2)), D0 + Vector((0, 0, 2.4))), (82.4, D0 + Vector((0.3, -16, 3.8)), D0 + Vector((0.2, 0, 2.4))),
              (84.11, D0 + Vector((2.4, -8.6, 2.6)), D0 + Vector((2.6, 1.5, 2.9)))]),
    ('orb', [(84.12, 4, 50, 0, 14, 0, 28), (86.7, 9.5, 44.0, 0, 8.6, 0, 50), (93.77, 9.5, 44.6, 0, 8.0, 0, 53)]),
    ('free', [(93.78, MP + Vector((0, -2.5, 12.5)), MP + Vector((0, 0.4, 0))), (96.6, MP + Vector((0.2, -2.2, 11.5)), MP + Vector((0.3, 0.4, 0))),
              (99.2, MP + Vector((1.1, -1.6, 6.5)), MP + Vector((1.1, 0.0, 0))), (100.3, MP + Vector((1.3, -4.4, 12.9)), MP + Vector((1.3, -3.82, 0))),
              (101.6, MP + Vector((1.3, -4.4, 12.9)), MP + Vector((1.3, -3.82, 0))), (104.7, MP + Vector((1.3, -4.35, 12.6)), MP + Vector((1.3, -3.8, 0))),
              (107.34, MP + Vector((1.3, -4.45, 13.1)), MP + Vector((1.3, -3.83, 0)))]),
    ('orb', [(107.35, -100, 38, 0, 13, 0, 34), (111.1, -99, 37, 0, 11, 0, 42), (DUR, -98, 36.2, 0, 8.4, 0, 56)]),
]
SHOT_T = [fr(s[1][0][0]) / FPS for s in SHOTS] + [DUR]  # snapped to whole frames so camera and visibility switch together
def shot_of(t):
    for i in range(len(SHOTS)):
        if SHOT_T[i] <= t < SHOT_T[i + 1]: return i
    return len(SHOTS) - 1

def look(pos, tgt, upv):
    f = (tgt - pos).normalized(); r = f.cross(upv).normalized(); u = r.cross(f)
    return Matrix((r, u, -f)).transposed()

def cam_at(t):
    kind, keys = SHOTS[shot_of(t)]
    if t <= keys[0][0]: k0 = k1 = keys[0]
    else:
        k0 = keys[-1]; k1 = keys[-1]
        for a, b in zip(keys, keys[1:]):
            if a[0] <= t <= b[0]: k0, k1 = a, b; break
    w = 0.0 if k1[0] == k0[0] else ss((t - k0[0]) / (k1[0] - k0[0]))
    if kind == 'orb':
        p = [k0[i] + (k1[i] - k0[i]) * w for i in range(1, 7)]
        lon, lat, alt, dist, hd, tl = p
        e, nn, up = east_north_up(lon, lat)
        h, tt = math.radians(hd), math.radians(tl)
        hor = nn * math.cos(h) + e * math.sin(h)
        b = up * math.cos(tt) - hor * math.sin(tt)
        T = sph(lon, lat, alt); pos = T + b * dist
        upv = up * math.sin(tt) + hor * math.cos(tt)
        return pos, look(pos, T, upv)
    pos = k0[1].lerp(k1[1], w); tgt = k0[2].lerp(k1[2], w)
    return pos, look(pos, tgt, Vector((0, 0, 1)))

# ---------------------------------------------------------------- scene basics
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
reset(); sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
cd = bpy.data.cameras.new('cam'); cd.lens = 35; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.clip_start = 0.05; cd.clip_end = 400
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_mode = 'QUATERNION'
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.6; sun.data.angle = math.radians(2.5); sun.data.color = (1.0, 0.97, 0.92); sun.rotation_mode = 'QUATERNION'

def key_fn(obj, path, fn, t0, t1, idx=-1):
    """per-frame keys of fn(t) on obj.path between t0 and t1 (holds outside)"""
    for f in range(max(0, fr(t0) - 1), min(NF, fr(t1) + 2)):
        v = fn(f / FPS)
        if idx >= 0:
            getattr(obj, path)[idx] = v; obj.keyframe_insert(path, index=idx, frame=f)
        else:
            setattr(obj, path, v); obj.keyframe_insert(path, frame=f)

def vis(obj, wins):
    """visible only inside [(t0,t1),...]"""
    obj.hide_render = True; obj.keyframe_insert('hide_render', frame=0)
    for a, b in wins:
        obj.hide_render = False; obj.keyframe_insert('hide_render', frame=max(0, fr(a)))
        obj.hide_render = True; obj.keyframe_insert('hide_render', frame=fr(b))
    obj.hide_viewport = False

def wins_of(*shots):
    return [(SHOT_T[i], SHOT_T[i + 1]) for i in shots]

# camera + sun every frame
for f in range(NF):
    t = f / FPS
    pos, rm = cam_at(t)
    cam.location = pos; cam.rotation_quaternion = rm.to_quaternion()
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
    r_, u_, b_ = rm.col[0], rm.col[1], rm.col[2]
    L = (b_ * 0.45 + u_ * 0.75 - r_ * 0.55).normalized()
    if SHOTS[shot_of(t)][0] == 'free' and t > 93: L = (Vector((-0.5, -0.6, 1.0))).normalized()
    sun.rotation_quaternion = L.to_track_quat('Z', 'Y'); sun.keyframe_insert('rotation_quaternion', frame=f)

# ---------------------------------------------------------------- anchors for 2D overlays
ANCH = {}
def anchor(name, p): ANCH[name] = (Vector(p), None)
def anchor_g(name, lon, lat, alt=0.0): ANCH[name] = (sph(lon, lat, alt), unit(lon, lat))
RIDGE = [(-125.5, 59.0), (-121.5, 55.0), (-117.5, 51.5), (-114.5, 48.5), (-111.5, 45.5), (-109.0, 43.0), (-107.0, 40.0), (-106.0, 37.5), (-105.6, 35.2)]
ROUTE = [(-74.0, 40.7), (-80.0, 40.4), (-83.0, 40.0), (-86.2, 39.8), (-90.2, 38.6), (-94.6, 39.1), (-99.0, 39.0), (-105.0, 39.7), (-109.5, 38.6), (-112.5, 37.8),
         (-115.1, 36.2), (-117.3, 34.6), (-118.2, 34.05)]
PLAINS = [(-105, 49), (-97, 49), (-96.5, 44), (-96, 38), (-97.5, 32), (-100, 29.8), (-103, 31.5), (-104.5, 37), (-105, 43)]
SQ_C = (-1.55, 52.55); dla = 0.8993; dlo = dla / math.cos(math.radians(SQ_C[1]))
for i, (lo, la) in enumerate(RIDGE): anchor_g(f'rk{i}', lo + 4.0, la - 0.6, 0.15)
for i, (lo, la) in enumerate(ROUTE): anchor_g(f'rt{i}', lo, la, 0.05)
for i, (lo, la) in enumerate(PLAINS): anchor_g(f'pl{i}', lo, la, 0.05)
for i, (a, b) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]): anchor_g(f'sq{i}', SQ_C[0] + a * dlo / 2, SQ_C[1] + b * dla / 2, 0.06)
for nm, lo, la, al in [('us', -99, 39.5, 0.2), ('gulf', -90.5, 25.5, 0.02), ('rockies', -113, 47, 0.3), ('ny', -74.0, 40.7, 0.05), ('la', -118.2, 34.05, 0.05),
                       ('pac', -126, 42, 0.1), ('crest', -116, 42, 0.6), ('dry', -103, 39.5, 0.45), ('jet', -104, 41, 0.75), ('plains', -100, 40.5, 0.05),
                       ('ew0', -106, 41, 0.05), ('ew1', -92, 41, 0.05), ('storm', -98, 37.5, 0.5), ('eng', -1.6, 52.6, 0.12), ('ustw', -97, 39, 0.1),
                       ('alps', 9.5, 46.4, 0.25), ('alps0', 6.0, 45.2, 0.15), ('alps1', 13.8, 47.0, 0.15), ('med', 8, 40.5, 0.05), ('north', 10, 53.0, 0.05),
                       ('r_gulf', -90, 26, 0.02), ('r_rock', -110, 44, 0.3), ('r_jet', -103, 42, 0.8), ('r_plain', -99, 37, 0.05), ('alley', -98, 36.0, 0.6),
                       ('steam', -91, 27, 0.2), ('rain', -120, 43, 0.3), ('low', -97, 33, 0.08)]:
    anchor_g(nm, lo, la, al)
# 1948 forecast sheet: below the pin (portrait), fully clear of it and above the caption band; corners are anchors for the post gate
SH_X, SH_Y, SH_W, SH_H, SH_ROT = 1.3, -3.6, 3.9, 5.0, -4.0
def _shc(i):
    cx, cy = (-SH_W / 2, SH_W / 2, SH_W / 2, -SH_W / 2)[i], (SH_H / 2, SH_H / 2, -SH_H / 2, -SH_H / 2)[i]; a = math.radians(SH_ROT)
    return MP + Vector((SH_X + cx * math.cos(a) - cy * math.sin(a), SH_Y + cx * math.sin(a) + cy * math.cos(a), 0.03))
for i in range(4): anchor(f'm_sq{i}', _shc(i))
for nm, p in [('d_low', D0 + Vector((-2.5, -2.5, 0.6))), ('d_high', D0 + Vector((-2.5, 0, 4.4))), ('d_tube', D0 + Vector((0, 0, 2.0))),
              ('d_rope', D0 + Vector((-2.8, 1, 4.8))), ('d_wedge', D0 + Vector((2.6, 1.5, 5.6))), ('d_rope_b', D0 + Vector((-2.8, 1, 0.3))),
              ('m_base', MP + Vector((1.11, -0.09, 0.1))), ('m_sheet', MP + Vector((SH_X, SH_Y, 0.05))), ('m_map', MP + Vector((0, 0.4, 0)))]:
    anchor(nm, p)

# Short A re-voice: WARP=json with 'warp' = old-timeline time for every new output frame (new slower voice)
WARP = json.load(open(os.environ['WARP']))['warp'] if os.environ.get('WARP') else None
OUT_NF = len(WARP) if WARP else NF
def goto(k):
    if WARP is None: sc.frame_set(k); return
    x = WARP[k] * FPS; f = int(math.floor(x)); sc.frame_set(f, subframe=x - f)
def out_time(ts):
    if WARP is None: return ts
    for k, x in enumerate(WARP):
        if x >= ts - 1e-6: return k / FPS
    return OUT_NF / FPS
def export_cues(path):
    from bpy_extras.object_utils import world_to_camera_view
    W, H = 1080, 1920; sc.render.resolution_percentage = 100
    out = {n: [] for n in ANCH}
    for f in range(OUT_NF):
        goto(f); cp = cam.matrix_world.translation
        for n, (p, nrm) in ANCH.items():
            v = world_to_camera_view(sc, cam, p)
            ok = v.z > 0 and (nrm is None or nrm.dot(cp - p) > 0)
            out[n].append([round(v.x * W, 1), round((1 - v.y) * H, 1), 1 if ok else 0])
    shots = sorted(set([0.0] + [round(out_time(x), 4) for x in SHOT_T[:-1]] + [OUT_NF / FPS])) if WARP else SHOT_T
    json.dump({'fps': FPS, 'duration': OUT_NF / FPS if WARP else DUR, 'frames': OUT_NF, 'size': [1080, 1920], 'shots': shots,
               'old_shots': SHOT_T, 'anchors': out}, open(path, 'w'))
    print('cues', path, NF)

if LIGHT:
    export_cues(argv[1] if len(argv) > 1 else 'cues.json'); sys.exit(0)

# ---------------------------------------------------------------- materials
def mat(name, col, rough=0.8, emit=0.0, alpha=1.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*col, 1); p.inputs['Emission Strength'].default_value = emit
    p.inputs['Alpha'].default_value = alpha
    return m

def img_mat(name, img, water=None, emit=0.14):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    p = N['Principled BSDF']
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(A, img)); t.interpolation = 'Cubic'
    t.extension = 'EXTEND'
    Lk(t.outputs[0], p.inputs['Base Color']); Lk(t.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = emit
    p.inputs['Roughness'].default_value = 0.92; p.inputs['Specular IOR Level'].default_value = 0.25
    if water:
        w = N.new('ShaderNodeTexImage'); w.image = bpy.data.images.load(os.path.join(A, water)); w.image.colorspace_settings.name = 'Non-Color'
        mr = N.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 0.92; mr.inputs[4].default_value = 0.38
        Lk(w.outputs[0], mr.inputs[0]); Lk(mr.outputs[0], p.inputs['Roughness'])
        ms = N.new('ShaderNodeMapRange'); ms.inputs[3].default_value = 0.2; ms.inputs[4].default_value = 0.6
        Lk(w.outputs[0], ms.inputs[0]); Lk(ms.outputs[0], p.inputs['Specular IOR Level'])
    return m

def vkey(node, t_fn, t0, t1, step=1):
    for f in range(max(0, fr(t0) - 1), min(NF, fr(t1) + 2), step):
        node.outputs[0].default_value = t_fn(f / FPS); node.outputs[0].keyframe_insert('default_value', frame=f)

def lin_extrap(idblock):
    ad = idblock.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            fc.extrapolation = 'LINEAR'
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'

def new_obj(name, me, mats=()):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for m in mats: o.data.materials.append(m)
    return o

# ---------------------------------------------------------------- grid meshes on the sphere
def grid_mesh(name, lons, lats, radii, uv, keep=None):
    ny, nx = radii.shape
    LO, LA = np.meshgrid(np.radians(lons), np.radians(lats))
    U = np.stack([np.cos(LA) * np.cos(LO), np.cos(LA) * np.sin(LO), np.sin(LA)], -1)
    co = (U * radii[..., None]).reshape(-1, 3).astype(np.float32)
    ii, jj = np.meshgrid(np.arange(ny - 1), np.arange(nx - 1), indexing='ij')
    q = np.stack([ii * nx + jj, (ii + 1) * nx + jj, (ii + 1) * nx + jj + 1, ii * nx + jj + 1], -1).reshape(-1, 4)
    if keep is not None: q = q[keep.reshape(-1)]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel())
    me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel().astype(np.int32))
    me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', (np.arange(len(q)) * 4).astype(np.int32))
    try: me.polygons.foreach_set('loop_total', np.full(len(q), 4, np.int32))
    except Exception: pass
    me.update(calc_edges=True)
    ul = me.uv_layers.new(name='UV')
    uvv = uv.reshape(-1, 2)[q.ravel()]
    ul.data.foreach_set('uv', uvv.astype(np.float32).ravel())
    me.shade_smooth()
    return me, U

def set_key(o, name, radii, U):
    if not o.data.shape_keys: o.shape_key_add(name='Basis')
    k = o.shape_key_add(name=name, from_mix=False)
    k.data.foreach_set('co', (U * radii[..., None]).reshape(-1).astype(np.float32))
    return k

E0, E1 = 22.0, 55.0   # base and boosted relief exaggeration
REG = {'na': (-136, -54, 9, 63, 0.08), 'eu': (-14, 34, 33, 62, 0.05)}
def build_world():
    # globe
    gh = np.load(os.path.join(A, 'globe_h.npy'))
    lons = np.linspace(-180, 180, gh.shape[1]); lats = np.linspace(89.5, -89.5, gh.shape[0])
    LO, LA = np.meshgrid(lons, lats)
    keep = np.ones((gh.shape[0] - 1, gh.shape[1] - 1), bool)
    cl = (LO[:-1, :-1] + LO[1:, 1:]) / 2; ca = (LA[:-1, :-1] + LA[1:, 1:]) / 2
    for lo0, lo1, la0, la1, st in REG.values():
        keep &= ~((cl > lo0 + 0.6) & (cl < lo1 - 0.6) & (ca > la0 + 0.6) & (ca < la1 - 0.6))
    uv = np.stack([(LO + 180) / 360, (LA + 90) / 180], -1)
    me, U = grid_mesh('globe', lons, lats, R + gh * MPU * E0, uv, keep)
    g = new_obj('globe', me, [img_mat('globe', 'globe_col.jpg', 'globe_water.png')])
    # atmosphere rim
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=R * 1.022); at = bpy.context.object; at.name = 'atmo'
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new('atmo'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    o = N.new('ShaderNodeOutputMaterial'); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.55, 0.8, 1.0, 1); em.inputs[1].default_value = 2.2
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0
    Lk(lw.outputs['Facing'], pw.inputs[0]); Lk(pw.outputs[0], mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], o.inputs[0])
    at.data.materials.append(m); at.visible_shadow = False
    patches = {}
    for nm, (lo0, lo1, la0, la1, st) in REG.items():
        h = np.load(os.path.join(A, f'{nm}_h.npy'))
        lons = np.linspace(lo0, lo1, h.shape[1]); lats = np.linspace(la1, la0, h.shape[0])
        LO, LA = np.meshgrid(lons, lats)
        uv = np.stack([(LO - lo0) / (lo1 - lo0), (LA - la0) / (la1 - la0)], -1)
        edge = np.minimum.reduce([LO - lo0, lo1 - LO, LA - la0, la1 - LA])
        fade = np.clip(edge / 4.0, 0, 1) ** 1.5
        base = R + 0.002 + h * MPU * E0
        me, U = grid_mesh(nm, lons, lats, base, uv)
        p = new_obj(nm, me, [img_mat(nm, f'{nm}_col.jpg', f'{nm}_water.png')])
        kb = set_key(p, 'boost', base + h * MPU * (E1 - E0) * fade, U)
        if nm == 'na':
            mask = np.clip((-101.5 - LO) / 4, 0, 1) * np.clip((LA - 30) / 4, 0, 1) * np.clip((-119 - LO) / -3 + 1, 0, 1)
        else:
            mask = np.clip(1 - np.hypot((LO - 10.5) / 6.5, (LA - 46.3) / 2.2), 0, 1) ** 0.7
        kr = set_key(p, 'rise', base + h * MPU * 45.0 * mask * fade, U)
        patches[nm] = (p, kb, kr)
    return patches

# ---------------------------------------------------------------- pieces (extruded country shapes on the sphere)
def piece(name, rings, top, col, step=1):
    bm = bmesh.new()
    for ring in rings:
        pts = ring[:-1][::step]
        if len(pts) < 4: continue
        vs = [bm.verts.new((x, y, 0)) for x, y in pts]
        try: bm.faces.new(vs)
        except ValueError: pass
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    ex = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    new = set(e for e in ex['geom'] if isinstance(e, bmesh.types.BMVert))
    for v in bm.verts:
        if v not in new: v.co.z = -1
    for v in bm.verts:
        lon, lat, z = v.co.x, v.co.y, v.co.z
        v.co = sph(lon, lat, top + z * (top + 0.06))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return new_obj(name, me, [mat(name, col, 0.55, 0.18)])

# ---------------------------------------------------------------- geometry-node helpers
def gn_group(name):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
    return ng, gi, go
class G:
    def __init__(s, ng): s.ng = ng; s.N = ng.nodes; s.L = ng.links.new
    def m(s, op, a, b=None, c=None):
        n = s.N.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: s.L(x, n.inputs[i])
        return n.outputs[0]
    def rnd(s, idx, seed):  # hash 0..1
        return s.m('FRACT', s.m('MULTIPLY', s.m('SINE', s.m('ADD', s.m('MULTIPLY', idx, 12.9898), seed * 78.233)), 43758.5453))
    def xyz(s, x, y, z):
        n = s.N.new('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: s.L(v, n.inputs[i])
        return n.outputs[0]

def gn_points(name, count, pos_fn, scale_fn, radius, mat_, subdiv=1):
    """object whose GN makes `count` instanced ico-spheres; pos_fn(g, idx, time)->vector socket, scale_fn->float socket"""
    ng, gi, go = gn_group(name); g = G(ng)
    idx = g.N.new('GeometryNodeInputIndex').outputs[0]
    tm = g.N.new('GeometryNodeInputSceneTime').outputs['Seconds']
    pts = g.N.new('GeometryNodePoints'); pts.inputs['Count'].default_value = count
    g.L(pos_fn(g, idx, tm), pts.inputs['Position'])
    ico = g.N.new('GeometryNodeMeshIcoSphere'); ico.inputs['Radius'].default_value = radius; ico.inputs['Subdivisions'].default_value = subdiv
    ins = g.N.new('GeometryNodeInstanceOnPoints'); g.L(pts.outputs[0], ins.inputs['Points']); g.L(ico.outputs['Mesh'], ins.inputs['Instance'])
    g.L(scale_fn(g, idx, tm), ins.inputs['Scale'])
    sm = g.N.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = mat_
    g.L(ins.outputs[0], sm.inputs['Geometry']); g.L(sm.outputs[0], go.inputs[0])
    me = bpy.data.meshes.new(name); o = new_obj(name, me)
    md = o.modifiers.new('gn', 'NODES'); md.node_group = ng
    return o

def vortex(name, count, H, r0, r1, spin, rise, dot, mat_, jitter=0.25, seed=1, p=1.6):
    def pos(g, idx, tm):
        s = g.m('FRACT', g.m('ADD', g.rnd(idx, seed), g.m('MULTIPLY', tm, rise)))
        rr = g.m('ADD', r0, g.m('MULTIPLY', r1 - r0, g.m('POWER', s, p)))
        rr = g.m('MULTIPLY', rr, g.m('ADD', 1 - jitter / 2, g.m('MULTIPLY', g.rnd(idx, seed + 2), jitter)))
        th = g.m('ADD', g.m('MULTIPLY', g.rnd(idx, seed + 1), 6.2832), g.m('MULTIPLY', tm, g.m('MULTIPLY', spin, g.m('SUBTRACT', 1.6, s))))
        return g.xyz(g.m('MULTIPLY', rr, g.m('COSINE', th)), g.m('MULTIPLY', rr, g.m('SINE', th)), g.m('MULTIPLY', s, H))
    def scl(g, idx, tm):
        s = g.m('FRACT', g.m('ADD', g.rnd(idx, seed), g.m('MULTIPLY', tm, rise)))
        return g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', s, 3.1416)), g.m('ADD', 0.5, g.rnd(idx, seed + 3)))
    return gn_points(name, count, pos, scl, dot, mat_)

def fall(name, count, X, Y, H, speed, dot, mat_, up=False, seed=5, stretch=False):
    def pos(g, idx, tm):
        s = g.m('FRACT', g.m('ADD', g.rnd(idx, seed), g.m('MULTIPLY', tm, speed)))
        z = g.m('MULTIPLY', s, H) if up else g.m('MULTIPLY', g.m('SUBTRACT', 1, s), H)
        wob = g.m('MULTIPLY', g.m('SINE', g.m('ADD', g.m('MULTIPLY', s, 6), g.m('MULTIPLY', g.rnd(idx, seed + 4), 6.28))), 0.15 * X if up else 0)
        return g.xyz(g.m('ADD', g.m('MULTIPLY', g.m('SUBTRACT', g.rnd(idx, seed + 1), 0.5), X), wob), g.m('MULTIPLY', g.m('SUBTRACT', g.rnd(idx, seed + 2), 0.5), Y), z)
    def scl(g, idx, tm):
        s = g.m('FRACT', g.m('ADD', g.rnd(idx, seed), g.m('MULTIPLY', tm, speed)))
        k = g.m('SINE', g.m('MULTIPLY', s, 3.1416))
        if up: k = g.m('MULTIPLY', k, g.m('ADD', 0.4, g.m('MULTIPLY', s, 1.4)))
        return g.xyz(k, k, g.m('MULTIPLY', k, 5.0)) if stretch else k
    return gn_points(name, count, pos, scl, dot, mat_)

# ---------------------------------------------------------------- flowing air streams (tubes)
def catmull(P, n):
    P = [Vector(p) for p in P]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out

def flow_mat(name, c0, c1=None, dashes=14, speed=1.0, t_on=0.0, t_full=1.0, base=0.35, strength=1.1, t_off=None):
    c1 = c1 or c0
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    o = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ')
    uvm = N.new('ShaderNodeUVMap'); Lk(uvm.outputs[0], sp.inputs[0])
    tv = N.new('ShaderNodeValue'); rv = N.new('ShaderNodeValue')
    def M(op, a, b=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: Lk(x, n.inputs[i])
        return n.outputs[0]
    u = sp.outputs[0]
    d = M('FRACT', M('SUBTRACT', M('MULTIPLY', u, dashes), tv.outputs[0]))
    dash = M('MULTIPLY', M('SMOOTH_MIN', M('MULTIPLY', d, 6), 1.0) if False else M('MINIMUM', M('MULTIPLY', d, 5), 1.0), M('MINIMUM', M('MULTIPLY', M('SUBTRACT', 0.62, d), 5), 1.0))
    dash = M('MAXIMUM', dash, 0)
    a = M('ADD', base, M('MULTIPLY', dash, 1 - base))
    rev = M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', rv.outputs[0], u), 25), 0), 1)
    ends = M('MINIMUM', M('MINIMUM', M('MULTIPLY', u, 12), 1), 1)
    a = M('MULTIPLY', M('MULTIPLY', a, rev), ends)
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    cr.color_ramp.elements[0].position = 0.38; cr.color_ramp.elements[1].position = 0.55; Lk(u, cr.inputs[0])
    em = N.new('ShaderNodeEmission'); Lk(cr.outputs[0], em.inputs[0]); em.inputs[1].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    Lk(a, mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], o.inputs[0])
    tv.outputs[0].default_value = 0; tv.outputs[0].keyframe_insert('default_value', frame=0)
    tv.outputs[0].default_value = speed * 10; tv.outputs[0].keyframe_insert('default_value', frame=300)
    def rf(t):
        if t_off and t > t_off: return 1.0 + 1.2 * ramp(t, t_off, t_off + 0.8)
        return ramp(t, t_on, t_full) * 1.02
    vkey(rv, rf, 0, DUR, 2)
    lin_extrap(nt)
    return m

def tube(name, pts_geo, radius, mat_, n=10, ring=10, taper=True):
    P = catmull([sph(lo, la, al) for lo, la, al in pts_geo], n)
    L = [0]; [L.append(L[-1] + (P[i] - P[i - 1]).length) for i in range(1, len(P))]
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV')
    prev = None; rings = []
    t0 = (P[1] - P[0]).normalized(); nrm = P[0].normalized().cross(t0).normalized()
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        nrm = (nrm - t * nrm.dot(t)).normalized(); bi = t.cross(nrm)
        u = L[i] / L[-1]
        rr = radius * (min(1, u * 8) if taper else 1) * (0.55 + 0.45 * min(1, (1 - u) * 6))
        rings.append([bm.verts.new(p + (nrm * math.cos(a) + bi * math.sin(a)) * rr) for a in np.linspace(0, 2 * math.pi, ring, endpoint=False)])
    for i in range(len(rings) - 1):
        for k in range(ring):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % ring], rings[i + 1][(k + 1) % ring], rings[i + 1][k]))
            for lp, (uu, vv) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))):
                lp[uvl].uv = (L[uu] / L[-1], vv / ring)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    o = new_obj(name, me, [mat_]); o.visible_shadow = False
    tip = P[-1]; tdir = (P[-1] - P[-4]).normalized()
    return o, tip, tdir

def arrowhead(name, tip, tdir, size, col, t_on):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=size, radius2=0, depth=size * 2.2)
    c = bpy.context.object; c.name = name; c.data.materials.append(mat(name, col, 0.5, 1.0))
    c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = tdir.to_track_quat('Z', 'Y'); c.location = tip
    key_fn(c, 'scale', lambda t: (pop(t, t_on),) * 3, t_on - 0.1, t_on + 0.5)
    c.visible_shadow = False
    return c

def stream(name, pts, radius, c0, c1=None, t_on=0, t_full=1, speed=1.0, dashes=14, wins=None, head=True, strength=1.1, t_off=None):
    m = flow_mat(name, c0, c1, dashes, speed, t_on, t_full, strength=strength, t_off=t_off)
    o, tip, tdir = tube(name, pts, radius, m)
    objs = [o]
    if head: objs.append(arrowhead(name + '_h', tip + tdir * radius * 1.5, tdir, radius * 2.4, c1 or c0, t_full))
    for x in objs: vis(x, wins or [(t_on - 0.05, DUR)])
    return objs

# ---------------------------------------------------------------- clouds, funnels
CLOUD = None
def cloud_mat():
    global CLOUD
    if CLOUD is None: CLOUD = mat('cloud', (0.97, 0.97, 1.0), 1.0, 0.18)
    return CLOUD
def storm(name, M_, seed, t_on, grow=1.4, anvil=1.0, wins=None, dark=False, tower=9, nanv=14):
    """cartoon storm cloud: cluster of soft spheres (tower + flat anvil)"""
    rng = np.random.default_rng(seed); bm = bmesh.new()
    def ball(c, r, sz=(1, 1, 1)):
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*sz, 1)))
    for k in range(tower):
        ball((rng.normal(0, 0.22), rng.normal(0, 0.22), 0.45 + k * 0.36), 0.75 - k * 0.03)
    for k in range(nanv):
        a = rng.uniform(0, 6.28); r = rng.uniform(0.2, 1.5) * anvil
        ball((math.cos(a) * r + 0.45 * anvil, math.sin(a) * r * 0.75, 3.35 + rng.normal(0, 0.1)), 0.62, (1.5, 1.2, 0.5))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    o = new_obj(name, me, [mat('stormdark', (0.6, 0.62, 0.68), 1.0, 0.12) if dark else cloud_mat()])
    o.matrix_world = M_
    s3 = M_.to_scale()
    key_fn(o, 'scale', lambda t: s3 * max(0.001, ss((t - t_on) / grow)), t_on - 0.1, t_on + grow + 0.1)
    vis(o, wins or [(t_on, DUR)])
    return o

def funnel(name, H, r0, r1, col, bend=0.3, alpha=0.9, seg=40, rows=48, pw=2.2):
    bm = bmesh.new(); rings = []
    for i in range(rows + 1):
        z = i / rows; r = r0 + (r1 - r0) * z ** pw
        cx = bend * math.sin(z * 2.6) * (1 - z) * H * 0.2
        rings.append([bm.verts.new((cx + r * math.cos(a), r * math.sin(a), z * H)) for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    for i in range(rows):
        for k in range(seg):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    p = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.0, 2.0, 0.25)
    Lk(tc.outputs['Object'], mp.inputs[0]); Lk(mp.outputs[0], nz.inputs[0]); nz.inputs['Scale'].default_value = 2.5; nz.inputs['Detail'].default_value = 4
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (col[0] * 0.6, col[1] * 0.6, col[2] * 0.6, 1); cr.color_ramp.elements[1].color = (*col, 1)
    Lk(nz.outputs[0], cr.inputs[0]); Lk(cr.outputs[0], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 1.0; p.inputs['Alpha'].default_value = alpha
    o = new_obj(name, me, [m]); o.visible_shadow = True
    return o

def spin(o, rate, t0=0, t1=None):
    o.rotation_mode = 'XYZ'
    t1 = t1 or DUR
    key_fn(o, 'rotation_euler', lambda t: t * rate, t0, t1, idx=2)

# ---------------------------------------------------------------- BUILD
patches = build_world()
napatch, na_boost, na_rise = patches['na']; eupatch, eu_boost, eu_rise = patches['eu']
key_fn(na_boost, 'value', lambda t: ramp(t, 11.9, 13.4), 11.5, 14)
key_fn(na_rise, 'value', lambda t: ramp(t, 31.5, 33.0) * (1 - 0.5 * ramp(t, 55.6, 57.5)), 31, 58)
key_fn(eu_boost, 'value', lambda t: ramp(t, 84.1, 85.6), 84, 86)
key_fn(eu_rise, 'value', lambda t: ramp(t, 86.6, 88.0), 86.4, 88.5)
GLOBE_SH = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 16]
# pieces
PC = json.load(open(os.path.join(A, 'pieces.json')))
usa = piece('usa', PC['usa'], 0.10, (1.0, 0.6, 0.08), step=2)
usa_s = lambda t: 1.0 - (0.10 + 0.07) / R * ramp(t, 11.2, 12.4)
key_fn(usa, 'scale', lambda t: (usa_s(t),) * 3, 11, 12.6)
vis(usa, [(0, 12.5)])
eng = piece('eng', PC['eng'], 0.08, (0.92, 0.16, 0.2), step=1)
key_fn(eng, 'scale', lambda t: ((1 - 0.09 / R) + 0.09 / R * pop(t, 66.0, 0.5),) * 3, 65.8, 66.8)
vis(eng, [(65.9, 84.12)])
# tornado dots (real 2015 SPC start points) parented to the US piece
dots = json.load(open(os.path.join(A, 'dots.json')))
rng = np.random.default_rng(7)
me = bpy.data.meshes.new('dots'); me.vertices.add(len(dots))
me.vertices.foreach_set('co', np.array([list(sph(lo, la, 0.112)) for lo, la in dots], np.float32).ravel())
t0s = np.where(rng.random(len(dots)) < 0.3, -1.0, rng.uniform(0.15, 3.4, len(dots))).astype(np.float32)
at_ = me.attributes.new('t0', 'FLOAT', 'POINT'); at_.data.foreach_set('value', t0s)
dmat = mat('dot', (0.9, 0.05, 0.05), 0.4, 1.2)
ng, gi, go = gn_group('dots'); g = G(ng)
m2p = g.N.new('GeometryNodeMeshToPoints'); g.L(gi.outputs[0], m2p.inputs[0])
na_ = g.N.new('GeometryNodeInputNamedAttribute'); na_.data_type = 'FLOAT'; na_.inputs['Name'].default_value = 't0'
tm = g.N.new('GeometryNodeInputSceneTime').outputs['Seconds']
x = g.m('MULTIPLY', g.m('SUBTRACT', tm, na_.outputs['Attribute']), 5.0)
sc_ = g.m('MULTIPLY', g.m('MINIMUM', g.m('MAXIMUM', x, 0), 1), g.m('ADD', 1, g.m('MULTIPLY', 0.6, g.m('SINE', g.m('MULTIPLY', g.m('MINIMUM', g.m('MAXIMUM', x, 0), 1), 3.1416)))))
ico = g.N.new('GeometryNodeMeshIcoSphere'); ico.inputs['Radius'].default_value = 0.075; ico.inputs['Subdivisions'].default_value = 2
ins = g.N.new('GeometryNodeInstanceOnPoints'); g.L(m2p.outputs[0], ins.inputs['Points']); g.L(ico.outputs['Mesh'], ins.inputs['Instance']); g.L(sc_, ins.inputs['Scale'])
sm = g.N.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = dmat; g.L(ins.outputs[0], sm.inputs['Geometry']); g.L(sm.outputs[0], go.inputs[0])
do = new_obj('dots', me); md = do.modifiers.new('gn', 'NODES'); md.node_group = ng
do.parent = usa; vis(do, [(0, 12.5)])

ORANGE = (1.0, 0.32, 0.02); TAN = (0.85, 0.55, 0.22); BLUE = (0.05, 0.3, 1.0); COOL = (0.3, 0.65, 1.0)
NA_W = [(SHOT_T[i], SHOT_T[i + 1]) for i in (4, 5, 6, 7, 8, 10, 16)]
def nwin(t_on): return [(max(a, t_on - 0.05), b) for a, b in NA_W if b > t_on]
# Gulf warm glow (disc on the sea)
bpy.ops.mesh.primitive_circle_add(vertices=96, radius=1.0, fill_type='NGON'); gd = bpy.context.object; gd.name = 'gulfglow'
gm = bpy.data.materials.new('gulfglow'); gm.use_nodes = True; nt = gm.node_tree; N = nt.nodes; Lk = nt.links.new
for n in list(N): N.remove(n)
o_ = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord'); gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (1.0, 0.42, 0.1, 1); em.inputs[1].default_value = 2.0
tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); gv = N.new('ShaderNodeValue')
mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
Lk(tc.outputs['Object'], gr.inputs[0]); Lk(gr.outputs[1], mm.inputs[0]); Lk(gv.outputs[0], mm.inputs[1])
Lk(mm.outputs[0], mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], o_.inputs[0])
vkey(gv, lambda t: 0.75 * ramp(t, 23.3, 24.6) * (0.85 + 0.15 * math.sin(t * 4)) * (1 - 0.5 * ramp(t, 30, 31)), 23, 116, 2)
gd.data.materials.append(gm); gd.matrix_world = frame_at(-90.5, 25.3, 0.012) @ Matrix.Diagonal((7.5 * 0.1745, 4.2 * 0.1745, 1, 1)); gd.visible_shadow = False
vis(gd, nwin(23.2))
# Gulf streams (warm, wet, low)
GS = [[(-92, 24, 0.06), (-94, 28.5, 0.07), (-96.5, 32.5, 0.08), (-97.5, 36.5, 0.09), (-97, 40, 0.1)],
      [(-88, 24.5, 0.06), (-90.5, 29.5, 0.07), (-93, 33.5, 0.08), (-94.5, 37.5, 0.09)],
      [(-95.5, 23.5, 0.06), (-97.5, 27.5, 0.07), (-99.5, 31.5, 0.08), (-100, 35.5, 0.09), (-99.5, 39, 0.1)]]
for i, pth in enumerate(GS):
    stream(f'gulf{i}', pth, 0.075, ORANGE, None, 26.8 + i * 0.25, 28.6 + i * 0.25, speed=0.9, dashes=9, wins=nwin(26.6))
steam_m = mat('steam', (1, 1, 1), 1.0, 0.6, alpha=0.55)
st = fall('steam', 160, 9.0, 5.0, 0.55, 0.35, 0.05, steam_m, up=True)
st.matrix_world = frame_at(-91, 26, 0.0, 1.0)
vis(st, [(28.35, SHOT_T[6])])
# Pacific air over the Rockies (cool -> dry tan, high)
PAC = [[(-131, 42, 0.08), (-124.5, 42.2, 0.12), (-119, 42.4, 0.42), (-114.5, 42.0, 0.62), (-110, 41, 0.55), (-105, 40, 0.48), (-99, 39, 0.46), (-95, 38.5, 0.45)],
       [(-131, 46.5, 0.08), (-124.5, 46.5, 0.14), (-119, 46.2, 0.45), (-114.5, 45.5, 0.64), (-110, 44.3, 0.56), (-104.5, 42.8, 0.5), (-98, 41.6, 0.48)]]
for i, pth in enumerate(PAC):
    stream(f'pac{i}', pth, 0.085, COOL, TAN, 37.8 + i * 0.3, 41.6 + i * 0.3, speed=0.8, dashes=12, wins=nwin(37.7))
rain_m = mat('rain', (0.1, 0.4, 1.0), 0.3, 0.8)
rn = fall('rain', 500, 5.0, 4.0, 0.55, 1.4, 0.02, rain_m, stretch=True)
rn.matrix_world = frame_at(-120.5, 44, 0.05)
vis(rn, [(39.6, SHOT_T[8])])
# jet stream (fast, very high)
JET = [(-135, 47, 0.85), (-124, 43, 0.85), (-112, 39.5, 0.85), (-101, 38.5, 0.85), (-90, 40.5, 0.85), (-80, 44, 0.85), (-70, 47, 0.85)]
stream('jet', JET, 0.17, BLUE, (0.2, 0.55, 1.0), 45.9, 48.4, speed=3.2, dashes=16, wins=nwin(45.8), strength=1.3)
# storm cells over the Plains (crash together, again and again)
CELLS = [(-98.5, 36.5, 61.0), (-96.8, 38.8, 61.4), (-100.2, 34.2, 62.5), (-95.5, 35.2, 63.0), (-99.4, 39.8, 63.4)]
for i, (lo, la, t) in enumerate(CELLS):
    storm(f'cell{i}', frame_at(lo, la, 0.0, 0.27, i), 11 + i, t, 1.2, wins=[(t, SHOT_T[11])] + [(SHOT_T[16], DUR)])
# recap tornado on the Plains
tf = funnel('bigfunnel', 3.0, 0.08, 0.85, (0.45, 0.45, 0.5), bend=0.5, alpha=0.95)
tfroot = bpy.data.objects.new('tfroot', None); sc.collection.objects.link(tfroot); tfroot.matrix_world = frame_at(-98, 36.2, 0.0, 1.0)
tf.parent = tfroot; tf.location = (0, 0, 0)
spin(tf, 2.6, SHOT_T[16], DUR)
key_fn(tf, 'scale', lambda t: (0.42 * ss((t - 111.1) / 1.2) + 1e-4,) * 3, 111.0, 112.5)
vis(tf, [(111.05, DUR)])
dm = mat('dust', (0.55, 0.42, 0.3), 1.0, 0.1)
dv = vortex('recapdebris', 300, 1.4, 0.2, 0.75, 3.5, 0.25, 0.022, dm, 0.5, 3, 0.8)
dv.matrix_world = frame_at(-98, 36.2, 0.0, 0.3); key_fn(dv, 'scale', lambda t: (0.3 * ss((t - 111.4) / 1.0) + 1e-4,) * 3, 111.3, 112.6)
vis(dv, [(111.3, DUR)])
storm('alleycloud', frame_at(-98.3, 36.3, 1.0, 0.36, 0.4), 31, 110.6, 1.2, anvil=1.7)
# Europe: Mediterranean warm air and northern cold air both stopped by the Alps
EU_W = [(SHOT_T[14], SHOT_T[15])]
for i, pth in enumerate([[(4.5, 39.5, 0.06), (6.5, 42, 0.07), (8.5, 44.2, 0.1), (9.5, 45.1, 0.14)], [(11.5, 39.0, 0.06), (11.0, 42.0, 0.07), (10.6, 44.4, 0.12), (10.5, 45.3, 0.15)]]):
    stream(f'med{i}', pth, 0.075, ORANGE, None, 88.6 + i * 0.2, 90.2 + i * 0.2, speed=0.8, dashes=7, wins=EU_W)
for i, pth in enumerate([[(8.5, 55.5, 0.06), (8.8, 52, 0.07), (9.4, 49.5, 0.1), (9.8, 47.8, 0.15)], [(13.5, 55, 0.06), (13, 52, 0.07), (12.2, 49.5, 0.1), (11.8, 48.0, 0.15)]]):
    stream(f'nor{i}', pth, 0.075, BLUE, None, 90.7 + i * 0.2, 92.0 + i * 0.2, speed=0.8, dashes=7, wins=EU_W)
for nm in [o.name for o in bpy.data.objects if o.name in ('globe', 'atmo', 'na', 'eu')]:
    vis(bpy.data.objects[nm], wins_of(*GLOBE_SH))

# ---------------------------------------------------------------- prairie diorama
DSH = wins_of(9, 13)
def dobj(o): vis(o, DSH); return o
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=128, radius1=6.5, radius2=6.5, depth=0.7); bm.normal_update()
for f in bm.faces: f.material_index = 0 if f.normal.z > 0.5 else 1
me = bpy.data.meshes.new('ground'); bm.to_mesh(me); bm.free()
field = bpy.data.materials.new('field'); field.use_nodes = True; nt = field.node_tree; N = nt.nodes; Lk = nt.links.new
p = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 0.9
Lk(tc.outputs['Object'], vo.inputs[0]); cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
cols = [(0.45, 0.72, 0.25), (0.78, 0.74, 0.32), (0.36, 0.62, 0.22), (0.6, 0.78, 0.3), (0.86, 0.68, 0.3)]
cr.color_ramp.elements[0].color = (*cols[0], 1); cr.color_ramp.elements[1].color = (*cols[1], 1); cr.color_ramp.elements[1].position = 0.2
for k, c in enumerate(cols[2:]):
    e = cr.color_ramp.elements.new(0.4 + 0.2 * k); e.color = (*c, 1)
Lk(vo.outputs['Color'], cr.inputs[0]); Lk(cr.outputs[0], p.inputs['Base Color']); Lk(cr.outputs[0], p.inputs['Emission Color'])
p.inputs['Emission Strength'].default_value = 0.05; p.inputs['Roughness'].default_value = 0.95
gnd = dobj(new_obj('ground', me, [field, mat('soil', (0.42, 0.28, 0.18), 1.0, 0.05)]))
gnd.location = D0 + Vector((0, 0, -0.35))
rng = np.random.default_rng(3)
wall = mat('wall', (0.96, 0.93, 0.86), 0.8, 0.1); roof = mat('roof', (0.75, 0.25, 0.2), 0.7, 0.08)
leaf = mat('leaf', (0.2, 0.52, 0.22), 0.9, 0.08); bark = mat('bark', (0.4, 0.27, 0.16), 0.9)
for k, (x, y) in enumerate([(-4.2, -2.6), (-1.4, -3.9), (3.6, -3.4), (4.6, 2.9), (-4.5, 2.6), (0.9, 4.4), (-2.8, -0.6)]):
    bpy.ops.mesh.primitive_cube_add(size=1, location=D0 + Vector((x, y, 0.16))); h = bpy.context.object; h.scale = (0.38, 0.28, 0.32); h.data.materials.append(wall); dobj(h)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.33, depth=0.22, location=D0 + Vector((x, y, 0.43))); r_ = bpy.context.object; r_.rotation_euler.z = math.pi / 4; r_.scale = (1.15, 0.85, 1); r_.data.materials.append(roof); dobj(r_)
for k in range(34):
    a = rng.uniform(0, 6.28); rr = rng.uniform(1.5, 6.0); x, y = math.cos(a) * rr, math.sin(a) * rr
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.2, depth=0.6, location=D0 + Vector((x, y, 0.42))); c = bpy.context.object; c.data.materials.append(leaf); dobj(c)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.04, depth=0.2, location=D0 + Vector((x, y, 0.1))); c = bpy.context.object; c.data.materials.append(bark); dobj(c)
bpy.ops.mesh.primitive_cube_add(size=1, location=D0 + Vector((0, -1.8, 0.005))); rd = bpy.context.object; rd.scale = (12.6, 0.35, 0.02); rd.data.materials.append(mat('road', (0.35, 0.35, 0.38), 0.9)); dobj(rd)
# wind arrows
def arrow_mesh(name, L, r, col):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=L * 0.7, matrix=Matrix.Translation((0, 0, L * 0.35)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r * 2.4, radius2=0, depth=L * 0.35, matrix=Matrix.Translation((0, 0, L * 0.7 + L * 0.17)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    me.materials.append(mat(name, col, 0.5, 0.45)); return me
lowA = arrow_mesh('lowA', 1.0, 0.08, ORANGE); highA = arrow_mesh('highA', 1.8, 0.13, BLUE)
t_a, t_b = SHOT_T[9], SHOT_T[10]
for k in range(9):
    o = new_obj(f'la{k}', lowA); o.rotation_mode = 'XYZ'; o.rotation_euler = (-math.pi / 2, 0, 0)
    x0 = -3 + (k % 3) * 3; y0 = -4 + (k // 3) * 2.6
    def lf(t, x0=x0, y0=y0): y = (y0 + 0.55 * (t - t_a) + 4) % 8 - 4; return Vector((x0, y, 0.55)) + D0
    def ls(t, x0=x0, y0=y0):
        y = (y0 + 0.55 * (t - t_a) + 4) % 8 - 4; s = min(1, (4 - abs(y)) / 1.0) * pop(t, 50.3 + k * 0.05); return (max(s, 0.001),) * 3
    key_fn(o, 'location', lf, t_a, t_b); key_fn(o, 'scale', ls, t_a, t_b); vis(o, [(t_a, t_b)])
for k in range(8):
    o = new_obj(f'ha{k}', highA); o.rotation_mode = 'XYZ'; o.rotation_euler = (0, math.pi / 2, 0)
    y0 = -3 + (k % 4) * 2; x0 = -5 + (k // 4) * 5
    def hf(t, x0=x0, y0=y0): x = (x0 + 2.6 * (t - t_a) + 5) % 10 - 5; return Vector((x, y0, 4.3 + 0.2 * (k % 2))) + D0
    def hs(t, x0=x0, y0=y0):
        x = (x0 + 2.6 * (t - t_a) + 5) % 10 - 5; s = min(1, (5 - abs(x)) / 1.2); return (max(s, 0.001),) * 3
    key_fn(o, 'location', hf, t_a, t_b); key_fn(o, 'scale', hs, t_a, t_b); vis(o, [(t_a, t_b)])
# rolling tube -> tilts up into the storm's spin
tube_m = mat('tube', (0.85, 0.92, 1.0), 0.5, 1.6)
rt = vortex('rolltube', 700, 7.0, 0.75, 0.75, 5.0, 0.06, 0.05, tube_m, 0.35, 9, 1.0)
rt.rotation_mode = 'XYZ'
key_fn(rt, 'location', lambda t: D0 + Vector((0, -3.5 + 1.2 * ramp(t, 53.7, 55.3), 2.1 + 0.2 * ramp(t, 53.7, 55.3))), 52, 55.6)
key_fn(rt, 'rotation_euler', lambda t: (math.radians(-90 + 62 * ramp(t, 53.7, 55.3)), 0, 0), 52, 55.6)
key_fn(rt, 'scale', lambda t: (max(0.001, ss((t - 52.2) / 0.8)),) * 3, 52, 53.2)
vis(rt, [(52.15, t_b)])
storm('upcloud', Matrix.Translation(D0 + Vector((0.2, 2.5, 3.0))) @ Matrix.Scale(1.0, 4), 41, 54.4, 1.0, anvil=1.4, wins=[(54.3, t_b)])
# two tornadoes: small weak English rope vs American giant
rope = funnel('rope', 4.0, 0.05, 0.32, (0.78, 0.78, 0.84), bend=0.9, alpha=0.8, pw=2.6)
rope.location = D0 + Vector((-2.8, 1, 0)); spin(rope, 3.0, SHOT_T[13], SHOT_T[14])
key_fn(rope, 'scale', lambda t: (1 - ss((t - 81.3) / 1.1) + 0.001, 1 - ss((t - 81.3) / 1.1) + 0.001, 1.0 - 0.7 * ss((t - 81.3) / 1.1)), 81, 82.6)
vis(rope, [(SHOT_T[13], 82.45)])
wedge = funnel('wedge', 4.6, 0.95, 2.1, (0.42, 0.42, 0.48), bend=0.15, alpha=0.96, pw=1.6)
wedge.location = D0 + Vector((2.6, 1.5, 0)); spin(wedge, 1.6, SHOT_T[13], SHOT_T[14]); vis(wedge, [(SHOT_T[13], SHOT_T[14])])
wd = vortex('wedgedebris', 900, 1.8, 1.2, 2.6, 2.4, 0.18, 0.05, dm, 0.5, 4, 0.9)
wd.location = D0 + Vector((2.6, 1.5, 0)); vis(wd, [(SHOT_T[13], SHOT_T[14])])
storm('deck', Matrix.Translation(D0 + Vector((0.0, 2.0, 4.7 - 3.35 * 0.55))) @ Matrix.Diagonal((2.2, 1.6, 0.55, 1)), 50, SHOT_T[13] - 1.5, 0.2,
      anvil=2.6, wins=[(SHOT_T[13], SHOT_T[14])], dark=True, tower=0, nanv=60)

# ---------------------------------------------------------------- 1948 desk map
MSH = wins_of(15)
def mobj(o): vis(o, MSH); return o
bpy.ops.mesh.primitive_plane_add(size=1, location=MP + Vector((0, 0, -0.01))); desk = mobj(bpy.context.object); desk.scale = (40, 30, 1)
wood = bpy.data.materials.new('wood'); wood.use_nodes = True; nt = wood.node_tree; N = nt.nodes; Lk = nt.links.new
p = N['Principled BSDF']; wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 0.4; wv.inputs['Distortion'].default_value = 6
cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.28, 0.15, 0.07, 1); cr.color_ramp.elements[1].color = (0.5, 0.3, 0.15, 1)
Lk(wv.outputs[1], cr.inputs[0]); Lk(cr.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.55
desk.data.materials.append(wood)
bpy.ops.mesh.primitive_plane_add(size=1, location=MP); mp_ = mobj(bpy.context.object); mp_.scale = (12, 8, 1)
mp_.data.materials.append(img_mat('map1948', 'map1948.jpg', None, 0.12))
bpy.ops.mesh.primitive_plane_add(size=1); sh = mobj(bpy.context.object); sh.scale = (SH_W, SH_H, 1); sh.rotation_euler.z = math.radians(SH_ROT)
sh.data.materials.append(img_mat('forecast', 'forecast.jpg', None, 0.12))
key_fn(sh, 'location', lambda t: MP + Vector((SH_X + 10 * (1 - ss((t - 100.3) / 0.9)), SH_Y, 0.02)), 100, 101.5)
pin_m = mat('pin', (0.9, 0.12, 0.1), 0.35, 0.3)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16); pn = mobj(bpy.context.object); pn.data.materials.append(pin_m)
bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=0.5); nd = mobj(bpy.context.object); nd.data.materials.append(mat('steel', (0.8, 0.8, 0.82), 0.3, 0, metal=1))
key_fn(pn, 'location', lambda t: MP + Vector((1.11, -0.09, 0.5 + 4 * (1 - ss((t - 96.7) / 0.5)))), 96.4, 97.4)
key_fn(nd, 'location', lambda t: MP + Vector((1.11, -0.09, 0.25 + 4 * (1 - ss((t - 96.7) / 0.5)))), 96.4, 97.4)
for o_ in (pn, nd): key_fn(o_, 'scale', lambda t: (1, 1, 1) if t >= 96.4 else (0, 0, 0), 96.25, 96.45)   # hidden until it starts to fall (no hovering pin over the map)

# ---------------------------------------------------------------- world, render
wd_ = bpy.data.worlds.new('w'); sc.world = wd_; wd_.use_nodes = True
bg = wd_.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.56, 0.78, 0.95, 1); bg.inputs[1].default_value = 0.85
r = sc.render
if os.environ.get('ENGINE', 'EEVEE') == 'EEVEE':   # Short A re-render: Eevee Next, same look settings as the long video
    r.engine = 'BLENDER_EEVEE_NEXT'; ee = sc.eevee; ee.taa_render_samples = int(os.environ.get('SAMPLES', '8'))
    try: ee.use_shadows = True; ee.shadow_ray_count = 1; ee.shadow_step_count = 4
    except Exception: pass
    for m in bpy.data.materials:
        try:
            if m.blend_method in ('BLEND', 'HASHED') or m.name.startswith(('atmo', 'gulfglow')): m.surface_render_method = 'BLENDED'
        except Exception: pass
else: r.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'; cy.samples = int(os.environ.get('SAMPLES', '24')); cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 16
cy.use_adaptive_sampling = True; r.use_persistent_data = True
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.0
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.film_transparent = False
os.makedirs(os.environ.get('FRAMES', 'frames'), exist_ok=True)

def render(f):
    goto(f); r.filepath = os.path.abspath(os.path.join(os.environ.get('FRAMES', 'frames'), f'f_{f:05d}.png')); bpy.ops.render.render(write_still=True)
    print('Saved', f, flush=True)
if MODE == 'frames':
    a, b = int(argv[1]), int(argv[2]); step = int(argv[3]) if len(argv) > 3 else 1
    for f in range(((a + step - 1) // step) * step, min(b, OUT_NF), step): render(f)
elif MODE == 'stills':
    for f in [int(x) for x in argv[1].split(',')]: render(f)
elif MODE == 'blend':
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(argv[1]))
