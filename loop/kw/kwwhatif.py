"""kwwhatif - reusable props for WHAT IF Shorts (WI1 money, 7 Dec).  Same rules as kwprops: built at the origin standing on z=0,
real sizes in metres, returns a kwprops.Prop.  Picture cards come from kwwhatif_gen.py (PIL, ours).  Poly Haven (CC0):
wooden_bowl_01, rubber_boots, wooden_crate_01, wicker_basket_01.

    card(img, w, anchor='bottom'|'center', flat=False)   controls pop (0 hidden .. 1 full, small overshoot), lit (0 grey .. 1 tint), alpha
    wallet(money=True)                                    open bi-fold wallet with plain invented notes + plain coins; control gone 0..1
    tally_stick(length, notches)                          wooden stick; control n = notches cut so far (float)
    clay_tablet(w, d)                                     clay tablet with pressed wedge marks; control marks 0..1
    timeline(length)                                      long bar: little clay tablet at x=0, plain coin at x=length; controls run, coin
    vmap(w)                                               village map lying flat + the kwprops magnifier sliding over villages; control scan 0..1
    noodle_bowl / boots / crate / grain_basket            Poly Haven models fitted to real size (bowl gets noodles, basket gets grain)
"""
import bpy, math, os
from mathutils import Vector as V, Matrix
import kwlib as L
import kwprops as P

KINDS = ('card', 'wallet', 'tally_stick', 'clay_tablet', 'timeline', 'vmap', 'noodle_bowl', 'boots', 'crate', 'grain_basket')
CONTROLS = {'card': ('pop', 'lit', 'alpha'), 'wallet': ('gone',), 'tally_stick': ('n',), 'clay_tablet': ('marks',),
            'timeline': ('run', 'coin'), 'vmap': ('scan',)}
TEX = os.path.normpath(os.path.join(P.HERE, '..', '..', 'assets', 'real', 'tex', 'kw_whatif'))
_MATS = {}


def _img_mat(img, glow=0.55):
    """picture material: colour = image x object colour (rgb), alpha = image alpha x object colour alpha; part emission so it reads flat"""
    if img in _MATS: return _MATS[img]
    m = bpy.data.materials.new('kww_' + img); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); tx = N.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(os.path.join(TEX, img + '.png'), check_existing=True); tx.interpolation = 'Cubic'
    oi = N.new('ShaderNodeObjectInfo'); mul = N.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
    Lk(tx.outputs['Color'], mul.inputs[1]); Lk(oi.outputs['Color'], mul.inputs[2])
    am = N.new('ShaderNodeMath'); am.operation = 'MULTIPLY'; Lk(tx.outputs['Alpha'], am.inputs[0]); Lk(oi.outputs['Alpha'], am.inputs[1])
    b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = 0.7; Lk(mul.outputs[0], b.inputs['Base Color'])
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0; Lk(mul.outputs[0], em.inputs['Color'])
    mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = glow; Lk(b.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2])
    tr = N.new('ShaderNodeBsdfTransparent'); mx2 = N.new('ShaderNodeMixShader'); Lk(am.outputs[0], mx2.inputs[0]); Lk(tr.outputs[0], mx2.inputs[1]); Lk(mx.outputs[0], mx2.inputs[2])
    Lk(mx2.outputs[0], out.inputs['Surface'])
    try: m.blend_method = 'HASHED'
    except Exception: pass
    _MATS[img] = m; return m


def _plane(name, w, h, mt, flat=False, anchor='bottom'):
    z0 = 0.0 if anchor == 'bottom' else -h / 2
    if flat: vs = [(-w / 2, -h / 2, 0.0005), (w / 2, -h / 2, 0.0005), (w / 2, h / 2, 0.0005), (-w / 2, h / 2, 0.0005)]
    else: vs = [(-w / 2, 0, z0), (w / 2, 0, z0), (w / 2, 0, z0 + h), (-w / 2, 0, z0 + h)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(mt); return o


def card(c, K=None, img='bubble_chicken', w=0.3, anchor='bottom', flat=False, tint=(1.0, 1.0, 1.0), grey=0.45, glow=0.55, **_):
    pr = P.Prop('card', c); mt = _img_mat(img, glow)
    im = mt.node_tree.nodes['Image Texture'].image; asp = im.size[1] / max(1, im.size[0])
    o = pr.add(_plane('kww_card_' + img, w, w * asp, mt, flat, anchor)); h = w * asp
    pr.pts['top'] = (0, 0, h if anchor == 'bottom' else h / 2); pr.pts['centre'] = (0, 0, h / 2 if anchor == 'bottom' else 0)
    def _s(pop=1.0, lit=1.0, alpha=1.0, **_):
        p = max(0.0, min(1.0, pop)); s = p * (1.0 + 0.12 * math.sin(math.pi * p)) if p < 1 else 1.0
        o.scale = (max(1e-4, s),) * 3
        col = [grey + (t - grey) * max(0.0, min(1.0, lit)) for t in tint]
        o.color = (*col, max(0.0, min(1.0, alpha))); P._show(o, p > 0.01 and alpha > 0.01)
    pr._set = _s; _s(); return pr


def _gold():
    return L.mat('kww_coin', (0.80, 0.62, 0.24), 0.32, 1.0)


def _coin(name, r=0.012, t=0.0022, mt=None):
    o = L.cyl(name, r, t, (0, 0, t / 2), mt or _gold(), verts=40)
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = 0.0005; bv.segments = 2; return o


def wallet(c, K=None, money=True, **_):
    """open bi-fold wallet (0.2 x 0.09) lying on the table, notes fanned out of the left half, a coin pile on the right half"""
    pr = P.Prop('wallet', c); lea = L.bumpy(L.mat('kww_leather', (0.20, 0.10, 0.05), 0.55), 90.0, 0.12)
    st = L.mat('kww_stitch', (0.55, 0.42, 0.28), 0.6)
    for sx in (-1, 1):
        o = pr.add(P._box(f'kww_wal_{sx}', (0.099, 0.09, 0.007), (sx * 0.0505, 0, 0.0035), lea, None, 0.002))
        o.rotation_euler = (0, math.radians(-4 * sx), 0)
        pr.add(P._box(f'kww_wal_pk_{sx}', (0.09, 0.05, 0.003), (sx * 0.0505, -0.017, 0.0085), lea, None, 0.0012))
        pr.add(P._box(f'kww_wal_st_{sx}', (0.088, 0.0012, 0.0006), (sx * 0.0505, 0.0085, 0.0102), st, None, 0))
    pieces = []
    if money:
        nm = _img_mat('note', 0.15)
        for k in range(3):
            o = pr.add(_plane(f'kww_note_{k}', 0.13, 0.06, nm, flat=True)); o.location = (-0.045 + 0.006 * k, 0.012 + 0.004 * k, 0.0105 + 0.0006 * k)
            o.rotation_euler = (math.radians(6), 0, math.radians(8 - 9 * k)); o.color = (1, 1, 1, 1); pieces.append((o, o.location.copy()))
        for k in range(6):
            o = pr.add(_coin(f'kww_coin_{k}')); a = k * 1.7
            o.location = (0.05 + 0.012 * math.cos(a) * (k > 2), -0.002 + 0.012 * math.sin(a) * (k > 2), 0.0105 + 0.0023 * (k if k <= 2 else k - 3))
            pieces.append((o, o.location.copy()))
    def _s(gone=0.0, **_):
        n = max(1, len(pieces))
        for i, (o, loc) in enumerate(pieces):
            a = (i / n) * 0.5; q = max(0.0, min(1.0, (gone - a) / 0.5)); s = 1.0 - q
            o.scale = (max(1e-4, s),) * 3; o.location = loc + V((0, 0, 0.02 * q)); P._show(o, s > 0.02)
    pr._set = _s; _s(); pr.pts['money'] = (0, 0, 0.012); return pr


def _wood(name='kww_wood', col=(0.50, 0.33, 0.17)):
    return L.bumpy(L.mat(name, col, 0.7), 40.0, 0.2, stretch=(10, 1, 1))


def tally_stick(c, K=None, length=0.32, notches=8, **_):
    """square wooden stick lying along X (0..length) with V notches on its top face cut one by one (control n)"""
    pr = P.Prop('tally_stick', c); s = 0.024
    pr.add(P._box('kww_tally', (length, s, s), (length / 2, 0, s / 2), _wood(), None, 0.003))
    dk = L.mat('kww_notch', (0.10, 0.06, 0.03), 0.9); cut = []
    for k in range(notches):
        x = length * (0.15 + 0.7 * k / max(1, notches - 1))
        o = pr.add(P._box(f'kww_notch_{k}', (0.004, s * 1.02, 0.006), (x, 0, s - 0.0025), dk, None, 0)); o.rotation_euler = (0, math.radians(18), 0); cut.append(o)
    def _s(n=0.0, **_):
        for k, o in enumerate(cut):
            q = max(0.0, min(1.0, n - k)); o.scale = (1, 1, max(1e-3, q)); P._show(o, q > 0.02)
    pr._set = _s; _s(); pr.pts['top'] = (length / 2, 0, s); return pr


def clay_tablet(c, K=None, w=0.12, d=0.085, t=0.024, rows=5, cols=7, **_):
    """unbaked clay tablet (pillow-shaped slab) with rows of pressed wedge marks on top (control marks reveals them row by row)"""
    pr = P.Prop('clay_tablet', c)
    clay = L.bumpy(L.mat('kww_clay', (0.56, 0.40, 0.27), 0.92), 55.0, 0.35, detail=6.0)
    o = pr.add(P._box('kww_tablet', (w, d, t), (0, 0, t / 2), clay, None, 0.007))
    sb = o.modifiers.new('sub', 'SUBSURF'); sb.levels = 2; sb.render_levels = 2
    dk = L.mat('kww_wedge', (0.28, 0.18, 0.11), 0.95); marks = []
    for r in range(rows):
        for k in range(cols):
            x = -w * 0.38 + w * 0.76 * k / (cols - 1) + 0.002 * ((r * 7 + k * 3) % 3 - 1); y = d * 0.32 - d * 0.64 * r / (rows - 1)
            m = pr.add(L.prim('cone', f'kww_wedge_{r}_{k}', dk, None, vertices=3, radius1=0.0045, depth=0.004, location=(x, y, t + 0.0001)))
            m.rotation_euler = (math.radians(90), 0, math.radians(90 + 25 * ((r + k) % 2))); m.scale = (1, 0.6, 1.8); marks.append((r, m))
    def _s(marks=1.0, **_):
        for r, m in marks_:
            P._show(m, marks * rows > r + 0.01)
    marks_ = marks; pr._set = _s; _s(); pr.pts['top'] = (0, 0, t); return pr


def timeline(c, K=None, length=0.9, **_):
    """long dark bar along +X: a small clay tablet at x=0, a plain coin standing at x=length; run grows a yellow line, coin pops"""
    pr = P.Prop('timeline', c)
    bar = pr.add(P._box('kww_tl_bar', (length, 0.012, 0.004), (length / 2, 0, 0.002), L.mat('kww_tl_dark', (0.06, 0.06, 0.07), 0.5), None, 0.001))
    ym = L.mat('kww_tl_run', (1.0, 0.82, 0.05), 0.4, emit=(1.0, 0.82, 0.05), es=0.6)
    run = pr.add(P._box('kww_tl_run', (1.0, 0.014, 0.005), (0, 0, 0.0025), ym, None, 0))
    for k in range(9):
        pr.add(P._box(f'kww_tl_tick_{k}', (0.003, 0.03, 0.006), (length * k / 8, 0, 0.003), L.mat('kww_tl_dark', (0.06, 0.06, 0.07), 0.5), None, 0))
    tb = clay_tablet(c, K, w=0.06, d=0.045, t=0.014, rows=3, cols=5); tb.root.parent = pr.root; tb.root.location = (0, 0.06, 0)
    for o in tb.objs: pr.objs.append(o)
    cn = _coin('kww_tl_coin', 0.02, 0.004); pr.add(cn); cn.rotation_euler = (math.radians(90), 0, 0); cn.location = (length, 0.0, 0.021)
    def _s(run=0.0, coin=0.0, **_):
        r = max(1e-4, min(1.0, run)) * length; run_.scale = (r, 1, 1); run_.location = (r / 2, 0, 0.0025); P._show(run_, run > 0.005)
        q = max(0.0, min(1.0, coin)); cn.scale = (max(1e-4, q),) * 3; P._show(cn, q > 0.02)
    run_ = run; pr._set = _s; _s(); pr.pts['coin'] = (length, 0, 0.021); pr.pts['tablet'] = (0, 0.06, 0.01); return pr


def vmap(c, K=None, w=0.6, **_):
    """the village map lying flat (w wide) and the kwprops magnifier gliding from village to village (scan 0..1)"""
    pr = P.Prop('vmap', c); mt = _img_mat('map', 0.25); h = w * 1000 / 1600
    o = pr.add(_plane('kww_map', w, h, mt, flat=True)); o.color = (1, 1, 1, 1)
    vil = [tuple(float(v) for v in p.split(',')) for p in open(os.path.join(TEX, 'map_villages.txt')).read().split()]
    pts = [V(((u - 0.5) * w, (v - 0.5) * h, 0.0)) for u, v in vil]
    mg = P.make('magnifier', c, K, length=0.2); mg.root.parent = pr.root
    for x in mg.objs: pr.objs.append(x)
    def _s(scan=0.0, **_):
        f = max(0.0, min(1.0, scan)) * (len(pts) - 1); i = min(len(pts) - 2, int(f)); u = f - i; u = u * u * (3 - 2 * u)
        p = pts[i].lerp(pts[i + 1], u); mg.root.location = (p.x, p.y, 0.012)
    pr._set = _s; _s(); pr.pts['centre'] = (0, 0, 0); return pr


def _fit(pr, model, dim_x=None, rz=0.0, dim_axis='x', dim=None):
    objs = P._gltf(model); ms = [o for o in objs if o.type == 'MESH']
    for o in objs:
        if o.parent is None or o.parent not in objs: o.parent = pr.root
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ V(b) for o in ms for b in o.bound_box]
    mn = V((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = V((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    s = (dim / max(1e-6, (mx - mn)['xyz'.index(dim_axis)])) if dim else 1.0
    tops = [o for o in objs if o.parent is pr.root]
    M = Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation(-V(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
    for o in tops: o.matrix_world = M @ o.matrix_world
    for o in objs:
        for u in list(o.users_collection): u.objects.unlink(o)
        pr.coll.objects.link(o); pr.objs.append(o)
    bpy.context.view_layer.update(); return s * (mx - mn)


def noodle_bowl(c, K=None, w=0.17, **_):
    pr = P.Prop('noodle_bowl', c); sz = _fit(pr, 'wooden_bowl_01', dim=w); h = sz.z
    broth = L.mat('kww_broth', (0.55, 0.32, 0.12), 0.15, coat=0.6); nd = L.mat('kww_noodle', (0.93, 0.80, 0.45), 0.45, sss=0.2)
    pr.add(L.cyl('kww_broth', w * 0.40, 0.004, (0, 0, h * 0.72), broth, verts=48))
    for k in range(9):
        a0 = k * 0.7; pts = [((w * 0.30 * (j / 11 - 0.5)) * math.cos(a0) - 0.02 * math.sin(j * 1.3 + k) * math.sin(a0),
                              (w * 0.30 * (j / 11 - 0.5)) * math.sin(a0) + 0.02 * math.sin(j * 1.3 + k) * math.cos(a0), h * 0.74 + 0.004 * math.sin(j + k)) for j in range(12)]
        pr.add(L.tube(f'kww_noodle_{k}', pts, 0.0022, nd))
    pr.pts['top'] = (0, 0, h); return pr


def boots(c, K=None, w=0.24, rz=0.0, **_):
    """the 'shoes': Poly Haven rubber_boots scaled so the boots stand w metres tall"""
    pr = P.Prop('boots', c); _fit(pr, 'rubber_boots', dim=w, rz=rz, dim_axis='z'); return pr


def crate(c, K=None, w=0.45, rz=0.0, **_):
    pr = P.Prop('crate', c); sz = _fit(pr, 'wooden_crate_01', dim=w, rz=rz); pr.pts['top'] = (0, 0, sz.z); return pr


def grain_basket(c, K=None, w=0.26, **_):
    pr = P.Prop('grain_basket', c); sz = _fit(pr, 'wicker_basket_01', dim=w)
    gr = L.bumpy(L.mat('kww_grain', (0.78, 0.62, 0.32), 0.85), 260.0, 0.6, detail=3.0)
    o = pr.add(L.sphere('kww_grain', 1.0, (0, 0, sz.z * 0.78), gr, scale=(sz.x * 0.42, sz.y * 0.42, sz.z * 0.35))); pr.pts['top'] = (0, 0, sz.z); return pr


def make(kind, c, K=None, **params):
    return globals()[kind](c, K, **params)
