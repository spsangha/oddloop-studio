# Odd Atlas 3D helpers (shared by the tornado long video and Shorts). Blender 4.2.
# Module globals FPS, NF, DUR, R, MPU, A and sc are set by setup().
import bpy, bmesh, json, math, os
import numpy as np
from mathutils import Vector, Matrix
FPS = 30; NF = 1; DUR = 1.0; R = 10.0; MPU = R / 6371000.0; A = '.'; sc = None
def setup(fps, nf, dur, assets):
    global FPS, NF, DUR, A, sc
    FPS, NF, DUR, A = fps, nf, dur, assets; sc = bpy.context.scene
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
def look(pos, tgt, upv):
    f = (tgt - pos).normalized(); r = f.cross(upv).normalized(); u = r.cross(f)
    return Matrix((r, u, -f)).transposed()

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
    vkey(rv, rf, t_on - 0.5, t_full + 0.5, 1)
    if t_off: vkey(rv, rf, t_off - 0.2, t_off + 1.0, 1)
    lin_extrap(nt)
    for fc in nt.animation_data.action.fcurves:
        if 'nodes["%s"]' % rv.name in fc.data_path: fc.extrapolation = 'CONSTANT'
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
    o.rotation_euler[2] = 0; o.keyframe_insert('rotation_euler', index=2, frame=0)
    o.rotation_euler[2] = rate * 100; o.keyframe_insert('rotation_euler', index=2, frame=int(100 * FPS))
    for fc in o.animation_data.action.fcurves:
        if fc.data_path == 'rotation_euler':
            fc.extrapolation = 'LINEAR'
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'

