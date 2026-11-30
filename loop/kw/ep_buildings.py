"""TEST ONLY (branch test/building-tools): can third_party/building_tools (Building Tools 1.0.13, MIT) give Kinda Wild
Shorts real-looking background buildings? Installs the add-on headless, scripts its operators into three buildings,
logs which operators work, timings, triangle counts, scale, then renders five tiles:

  plain   - the three buildings as generated (no materials), bare ground + sky
  tex     - the same with our surfaces (assets/real/tex + procedural)
  street  - the kit street set as it is today, Ben at Shorts 9:16 framing
  streetb - the same with the buildings behind Ben
  close   - the shopfront moved up to Ben, closer camera on the facade

    ONLY=0 blender -b -P loop/kw/ep_buildings.py -- frames 0 1   ->  frames/bt_<mode>.png + frames/bt_log.txt
"""
import sys, os, json, math, time, subprocess, shutil, glob, re, resource, traceback, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TEX = os.path.join(ROOT, 'assets', 'real', 'tex')
MODE = os.environ.get('KW_BT_MODE')
import bpy, bmesh
from mathutils import Vector as V

def log(*a):
    s = 'Saved-bt ' + ' '.join(str(x) for x in a); print(s, flush=True)
    lf = os.environ.get('KW_BT_LOG')
    if lf:
        with open(lf, 'a') as fh: fh.write(s + '\n')

# ====================================================================== parent
if MODE is None:
    out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'frames'; os.makedirs(out, exist_ok=True)
    lf = os.path.abspath(os.path.join(out, 'bt_log.txt')); open(lf, 'w').close(); os.environ['KW_BT_LOG'] = lf
    log('blender', bpy.app.version_string, 'python', sys.version.split()[0])
    # -- install route 1: the normal add-on installer from a zip of the folder
    src = os.path.join(ROOT, 'third_party', 'building_tools'); zp = '/tmp/building_tools.zip'
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(src):
            for f in fs:
                if '__pycache__' in d: continue
                p = os.path.join(d, f); z.write(p, os.path.join('building_tools', os.path.relpath(p, src)))
    try:
        r1 = bpy.ops.preferences.addon_install(filepath=zp, overwrite=True); r2 = bpy.ops.preferences.addon_enable(module='building_tools')
        bpy.ops.wm.save_userpref()
        log('install addon_install+addon_enable', r1, r2, 'btools ops:', len([o for o in dir(bpy.ops.btools)]))
    except Exception as e: log('install addon_install FAILED', repr(e)[:300])
    try:
        import building_tools.btools.api as API; log('python api import OK')
    except Exception as e: log('python api (btools/api) import FAILED', type(e).__name__, str(e)[:200])
    for m in ('plain', 'tex', 'street', 'streetb', 'close'):
        tmp = f'/tmp/bt_{m}'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
        env = dict(os.environ, KW_BT_MODE=m, KW_NOCHECK='1', ONLY='0', KW_CAMCHECK='0')
        t0 = time.time()
        r = subprocess.run([bpy.app.binary_path, '-b', '-P', os.path.abspath(__file__), '--', tmp, '0', '1'], env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        wall = time.time() - t0
        peaks = [float(x) for x in re.findall(r'Peak ([0-9.]+)M', r.stdout)]
        tb = [ln for ln in r.stdout.splitlines() if 'Traceback' in ln or 'Error' in ln or ln.startswith('  File')]
        for ln in tb[:40]: log(f'[{m}] {ln}'[:400])
        for f in glob.glob(os.path.join(tmp, '*.png')): shutil.move(f, os.path.join(out, f'bt_{m}.png'))
        log(f'run {m} exit {r.returncode} wall {wall:.1f}s cycles_peak_mem {max(peaks) if peaks else -1:.0f}M')
        if r.returncode != 0 or not glob.glob(os.path.join(out, f'bt_{m}.png')):
            open(os.path.join(out, f'bt_{m}_tail.txt'), 'w').write('\n'.join(r.stdout.splitlines()[-200:]))
    sys.exit(0)

# ====================================================================== child: shared parts
def enable_addon():
    try:
        import addon_utils; addon_utils.enable('building_tools', default_set=True, persistent=True)
    except Exception as e: log('enable via addon_utils failed', repr(e)[:200])
    if not hasattr(bpy.types, 'BTOOLS_OT_add_floorplan') and 'add_floorplan' not in dir(bpy.ops.btools):
        sys.path.insert(0, os.path.join(ROOT, 'third_party')); import building_tools; building_tools.register()
        log('install fallback: sys.path + building_tools.register()')
    return 'add_floorplan' in dir(bpy.ops.btools)

OPLOG = {}
def _note(op, ok, how):
    OPLOG.setdefault(op, []).append(how if ok else 'FAIL ' + how)

def _faces(obj): return len(bmesh.from_edit_mesh(obj.data).faces)

DIRECT = {   # op -> (module of build(), property class module, class name)
    'add_floors': ('floor.floor_ops', 'floor', 'FloorProperty'), 'add_window': ('window.window_ops', 'window', 'WindowProperty'),
    'add_door': ('door.door_ops', 'door', 'DoorProperty'), 'add_roof': ('roof.roof_ops', 'roof', 'RoofProperty'),
    'add_balcony': ('balcony.balcony_ops', 'balcony', 'BalconyProperty'), 'add_stairs': ('stairs.stairs_ops', 'stairs', 'StairsProperty'),
    'add_multigroup': ('multigroup.multigroup_ops', 'multigroup', 'MultigroupProperty')}

def _apply(pg, d):
    for k, v in d.items():
        if isinstance(v, dict): _apply(getattr(pg, k), v)
        else: setattr(pg, k, v)

def op(obj, name, props, tag):
    """run bpy.ops.btools.<name>(props=...); if that raises or changes nothing, try the module build() with a Scene pointer"""
    import importlib
    nf0 = _faces(obj) if obj else 0; t = time.perf_counter(); res = None
    try:
        res = getattr(bpy.ops.btools, name)(props=props)
        nf1 = _faces(obj) if obj else 0
        ok = 'FINISHED' in res and (obj is None or nf1 > nf0)
        _note(name, ok, f'{tag}: bpy.ops {sorted(res)} faces {nf0}->{nf1}')
        if ok: return True
    except Exception as e:
        _note(name, False, f'{tag}: bpy.ops raised {type(e).__name__}: {str(e)[:160]}')
    if name not in DIRECT: return False
    try:
        mb, mp, cn = DIRECT[name]
        B = importlib.import_module('building_tools.btools.building.' + mb); P = importlib.import_module('building_tools.btools.building.' + mp)
        bpy.types.Scene.bt_tmp = bpy.props.PointerProperty(type=getattr(P, cn)); pg = bpy.context.scene.bt_tmp
        _apply(pg, props)
        if hasattr(pg, 'init') and name not in ('add_floors', 'add_roof'):
            from building_tools.btools.utils import get_selected_face_dimensions
            pg.init(get_selected_face_dimensions(bpy.context))
        r = B.build(bpy.context, pg); del bpy.types.Scene.bt_tmp
        nf1 = _faces(obj); ok = nf1 > nf0
        _note(name, ok, f'{tag}: direct build() {r} faces {nf0}->{nf1}'); return ok
    except Exception as e:
        _note(name, False, f'{tag}: direct build raised {type(e).__name__}: {str(e)[:160]}'); return False

def groups(obj):
    return {m.index: m.name for m in obj.bt_materials}

def select_faces(obj, pick):
    me = obj.data; bm = bmesh.from_edit_mesh(me); bm.faces.ensure_lookup_table()
    lay = bm.faces.layers.int.get('.bt_material_group_index'); gn = groups(obj)
    for f in bm.faces: f.select_set(False)
    fs = pick(bm, lambda f: gn.get(f[lay], '?') if lay else '?')
    for f in fs: f.select_set(True)
    if not fs: log('select_faces: 0 faces for', obj.name, getattr(pick, 'desc', pick.__name__), 'groups', sorted(gn.values()))
    bm.select_flush(True); bmesh.update_edit_mesh(me); return len(fs)

def wall(d, z0, z1, grp=('walls',)):
    d = V(d)
    def pick(bm, g):
        c = [f for f in bm.faces if abs(f.normal.z) < 0.05 and f.normal.dot(d) > 0.95 and z0 < f.calc_center_median().z < z1 and g(f) in grp]
        return sorted(c, key=lambda f: -f.calc_area())[:1]
    pick.desc = f'wall {tuple(d)} z {z0:.2f}..{z1:.2f}'
    return pick

def top(bm, g):
    up = [f for f in bm.faces if f.normal.z > 0.9]; zm = max(f.calc_center_median().z for f in up)
    return [f for f in up if abs(f.calc_center_median().z - zm) < 1e-3]

FH, SLAB = 2.75, 0.2          # floor height + slab -> storey ~2.95 m

def building(name, w, l, nfl, plan):
    """floorplan -> floors -> plan(obj) (openings, balconies, stairs) -> roof. returns obj, seconds"""
    t0 = time.perf_counter()
    bpy.context.scene.cursor.location = (0, 0, 0)
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    n0 = set(bpy.data.objects)
    try: r = bpy.ops.btools.add_floorplan(props=dict(type='RECTANGULAR', width=w, length=l)); _note('add_floorplan', True, f'{name}: bpy.ops {sorted(r)}')
    except Exception as e: _note('add_floorplan', False, f'{name}: {type(e).__name__}: {str(e)[:160]}'); return None, 0
    obj = (set(bpy.data.objects) - n0).pop(); obj.name = name
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.mode_set(mode='EDIT')
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.mesh.select_all(action='SELECT')
    op(obj, 'add_floors', dict(floor_count=nfl, floor_height=FH, add_slab=True, slab_thickness=SLAB), name)
    plan(obj)
    bpy.ops.object.mode_set(mode='OBJECT')
    return obj, time.perf_counter() - t0

def zb(k): return (k * (FH + SLAB) + 0.25, (k + 1) * (FH + SLAB) - 0.05)    # z band of storey k wall faces

def plan_house(o):          # 2 storeys, door + stairs, windows, gable (pitched) roof
    F, S_ = (0, -1, 0), [(1, 0, 0), (-1, 0, 0)]
    if select_faces(o, wall(F, *zb(0))): op(o, 'add_door', dict(size_offset=dict(size=(1.0, 2.1), offset=(-2.0, 0.0)), fill_type='PANELS', frame_thickness=0.08), 'house door')
    if select_faces(o, wall(F, *zb(0))): op(o, 'add_window', dict(size_offset=dict(size=(1.3, 1.4), offset=(1.2, 0.2)), fill_type='GLASS_PANES', glass_fill=dict(pane_count_x=2, pane_count_y=2, pane_margin=0.06, pane_depth=0.03), frame_thickness=0.08), 'house ground window')
    if select_faces(o, wall(F, *zb(1))): op(o, 'add_window', dict(size_offset=dict(size=(1.1, 1.4), offset=(0.0, 0.2)), array=dict(count=3), fill_type='GLASS_PANES', glass_fill=dict(pane_count_x=2, pane_count_y=2, pane_margin=0.06, pane_depth=0.03), frame_thickness=0.08), 'house upper windows x3')
    for d in S_:
        for k in (0, 1):
            if select_faces(o, wall(d, *zb(k))): op(o, 'add_window', dict(size_offset=dict(size=(1.0, 1.3), offset=(0.0, 0.2)), array=dict(count=2), frame_thickness=0.08), f'house side windows {d[0]:+d} s{k}')
    if select_faces(o, lambda bm, g: sorted([f for f in bm.faces if g(f) in ('auto', 'door') and f.normal.y < -0.9], key=lambda f: -f.calc_area())[:1]):
        op(o, 'add_stairs', dict(step_count=2, step_height=0.1, step_width=0.3, landing=False), 'house stairs at door')
    else: _note('add_stairs', False, 'house: no door face found to put stairs on')
    if select_faces(o, top): op(o, 'add_roof', dict(type='GABLE', height=2.2, thickness=0.12, outset=0.35, gable_type='BOX'), 'house gable roof')

def plan_block(o):          # 3 storeys, shop doors below, balconies + railings above, flat roof
    F = (0, -1, 0)
    if select_faces(o, wall(F, *zb(0))): op(o, 'add_door', dict(size_offset=dict(size=(1.3, 2.2), offset=(0.0, 0.0)), array=dict(count=2), fill_type='GLASS_PANES', double_door=True, frame_thickness=0.08), 'block shop doors x2')
    for k in (1, 2):
        if select_faces(o, wall(F, *zb(k))): op(o, 'add_balcony', dict(size_offset=dict(size=(4.2, 0.18)), depth=1.1, has_railing=True), f'block balcony s{k}')
        if select_faces(o, wall(F, *zb(k))): op(o, 'add_window', dict(size_offset=dict(size=(1.2, 1.5), offset=(0.0, 0.2)), array=dict(count=2), fill_type='GLASS_PANES', glass_fill=dict(pane_count_x=2, pane_count_y=1, pane_margin=0.06, pane_depth=0.03), frame_thickness=0.08), f'block windows s{k}')
    for d in ((1, 0, 0), (-1, 0, 0)):
        for k in (0, 1, 2):
            if select_faces(o, wall(d, *zb(k))): op(o, 'add_window', dict(size_offset=dict(size=(1.0, 1.4), offset=(0.0, 0.2)), array=dict(count=3), frame_thickness=0.08), f'block side windows {d[0]:+d} s{k}')
    if select_faces(o, top): op(o, 'add_roof', dict(type='FLAT', thickness=0.15, outset=0.1, add_border=True, border=0.25), 'block flat roof')

def plan_shop(o):           # 1 storey shopfront: window-door-window multigroup, flat roof
    if select_faces(o, wall((0, -1, 0), *zb(0))): op(o, 'add_multigroup', dict(components='wdw', size_offset=dict(size=(5.2, 2.2), offset=(0.0, 0.0)), window_height=1.7, fill_type_door='GLASS_PANES', frame_thickness=0.08), 'shop multigroup wdw')
    for d in ((1, 0, 0), (-1, 0, 0)):
        if select_faces(o, wall(d, *zb(0))): op(o, 'add_window', dict(size_offset=dict(size=(1.0, 1.2), offset=(0.0, 0.3)), array=dict(count=2), frame_thickness=0.08), f'shop side windows {d[0]:+d}')
    if select_faces(o, top): op(o, 'add_roof', dict(type='FLAT', thickness=0.15, outset=0.15, add_border=True, border=0.2), 'shop flat roof')

SPECS = [('bt_house', 7.0, 7.0, 2, plan_house), ('bt_block', 6.5, 8.0, 3, plan_block), ('bt_shop', 6.0, 6.0, 1, plan_shop)]

def tris(o):
    dg = bpy.context.evaluated_depsgraph_get(); m = o.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); n = len(m.loop_triangles); o.evaluated_get(dg).to_mesh_clear(); return n

def measure(o):
    """door / storey from geometry: z extent of door-group faces facing -y, top of walls / storeys"""
    me = o.data; att = me.attributes.get('.bt_material_group_index'); gn = groups(o); M = o.matrix_world; rep = {}
    if att:
        dz = {}
        for p in me.polygons:
            g = gn.get(att.data[p.index].value, '?')
            if g in ('auto', 'door', 'door_panels', 'door_panes') and p.normal.y < -0.9:
                for vi in p.vertices: dz.setdefault(g, []).append(me.vertices[vi].co.z)
        rep['door_faces_z'] = {g: (round(min(z), 3), round(max(z), 3)) for g, z in dz.items()}
        wz = [me.vertices[vi].co.z for p in me.polygons if gn.get(att.data[p.index].value) == 'walls' for vi in p.vertices]
        rep['walls_top'] = round(max(wz), 3) if wz else None
    rep['height_total'] = round(max((M @ V(c)).z for c in o.bound_box), 3); rep['dims'] = [round(x, 2) for x in o.dimensions]
    rep['groups'] = sorted(gn.values())
    return rep

# ---------------------------------------------------------------------- our surfaces
def _img(nt, path, coord, scale, noncolor=False):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.projection = 'BOX'; t.projection_blend = 0.25
    if noncolor: t.image.colorspace_settings.name = 'Non-Color'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,) * 3
    nt.links.new(coord, mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); return t

def mat_basic(name, col, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m, m.node_tree, b

def mat_plaster(name, tint, scale=0.5):
    m, nt, b = mat_basic(name, tint, 0.85); tc = nt.nodes.new('ShaderNodeTexCoord'); d = os.path.join(TEX, 'white_plaster_02')
    c = _img(nt, os.path.join(d, 'white_plaster_02_diff_1k.jpg'), tc.outputs['Object'], scale)
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    nt.links.new(c.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    n = _img(nt, os.path.join(d, 'white_plaster_02_nor_gl_1k.jpg'), tc.outputs['Object'], scale, True)
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
    nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); return m

def _wall_uv(nt):
    """(x + y, z) so brick-like 2D patterns wrap both wall orientations"""
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
    ad = nt.nodes.new('ShaderNodeMath'); nt.links.new(sp.outputs[0], ad.inputs[0]); nt.links.new(sp.outputs[1], ad.inputs[1])
    cb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(ad.outputs[0], cb.inputs[0]); nt.links.new(sp.outputs[2], cb.inputs[1]); return cb.outputs[0]

def mat_brick(name, c1, c2, mortar, bw=0.215, rh=0.075, ms=0.008, rough=0.8, bump=0.4):
    m, nt, b = mat_basic(name, c1, rough); uv = _wall_uv(nt)
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.5
    for k, v in (('Scale', 1.0), ('Mortar Size', ms), ('Brick Width', bw), ('Row Height', rh), ('Bias', 0.0)): br.inputs[k].default_value = v
    br.inputs['Color1'].default_value = (*c1, 1); br.inputs['Color2'].default_value = (*c2, 1); br.inputs['Mortar'].default_value = (*mortar, 1)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nt.links.new(uv, nz.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = 0.25
    nt.links.new(uv, br.inputs['Vector']); nt.links.new(br.outputs['Color'], mx.inputs[6]); nt.links.new(nz.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.invert = True
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal']); return m

def mat_tiles_tex(name, scale=1 / 0.9):
    m, nt, b = mat_basic(name, (0.6, 0.6, 0.6), 0.6); tc = nt.nodes.new('ShaderNodeTexCoord'); d = os.path.join(TEX, 'Tiles043')
    c = _img(nt, os.path.join(d, 'Tiles043_1K-JPG_Color.jpg'), tc.outputs['Object'], scale); nt.links.new(c.outputs['Color'], b.inputs['Base Color'])
    n = _img(nt, os.path.join(d, 'Tiles043_1K-JPG_NormalGL.jpg'), tc.outputs['Object'], scale, True); nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); return m

def surfaces():
    S = {}
    S['glass'] = mat_basic('bt_glass', (0.015, 0.018, 0.022), 0.04)[0]                     # dark interior + sky reflection
    m, nt, b = mat_basic('bt_glass_shop', (0.04, 0.035, 0.03), 0.05); b.inputs['Emission Color'].default_value = (1.0, 0.85, 0.6, 1); b.inputs['Emission Strength'].default_value = 0.15; S['glass_shop'] = m
    S['frame'] = mat_basic('bt_frame', (0.85, 0.85, 0.82), 0.35)[0]
    S['door'] = mat_basic('bt_door', (0.05, 0.22, 0.16), 0.3)[0]                            # painted door
    S['metal'] = mat_basic('bt_metal', (0.05, 0.05, 0.05), 0.4, 0.8)[0]
    S['concrete'] = mat_basic('bt_concrete', (0.55, 0.54, 0.52), 0.85)[0]
    S['roof'] = mat_brick('bt_rooftiles', (0.42, 0.14, 0.08), (0.3, 0.1, 0.06), (0.16, 0.06, 0.04), bw=0.3, rh=0.2, ms=0.012, rough=0.7, bump=0.8)
    S['brick'] = mat_brick('bt_brick', (0.38, 0.16, 0.1), (0.3, 0.13, 0.09), (0.55, 0.53, 0.5))
    S['plaster_house'] = mat_plaster('bt_plaster_cream', (0.93, 0.86, 0.72))
    S['plaster_shop'] = mat_plaster('bt_plaster_blue', (0.55, 0.68, 0.78))
    S['tiles'] = mat_tiles_tex('bt_tiles043')
    return S

GMAP = {'walls': 'W', 'slabs': 'concrete', 'columns': 'concrete', 'frame': 'frame', 'window': 'glass', 'window_panes': 'glass',
        'window_bars': 'frame', 'window_louvers': 'frame', 'auto': 'door', 'door': 'door', 'door_panes': 'glass', 'door_panels': 'door',
        'door_louvers': 'door', 'stairs': 'tiles', 'balcony': 'concrete', 'railing_posts': 'metal', 'railing_walls': 'metal',
        'railing_rails': 'metal', 'roof': 'R', 'roof_hangs': 'frame', 'custom': 'concrete'}

def dress(o, S, wallmat, roofmat, glass='glass'):
    me = o.data; me.materials.clear(); att = me.attributes.get('.bt_material_group_index'); gn = groups(o); slot = {}
    for p in me.polygons:
        k = GMAP.get(gn.get(att.data[p.index].value, '?') if att else '?', 'concrete')
        k = wallmat if k == 'W' else roofmat if k == 'R' else glass if k == 'glass' else k
        if k not in slot: slot[k] = len(me.materials); me.materials.append(S[k])
        p.material_index = slot[k]
    # flat roof tops: concrete-ish rather than tiles
    if roofmat == 'concrete': pass

def make_all(textured):
    ok = enable_addon(); log('addon ready', ok)
    out = {}
    S = surfaces() if textured else None
    for name, w, l, n, plan in SPECS:
        o, dt = building(name, w, l, n, plan)
        if o is None: continue
        out[name] = o
        log('gen', name, f'{dt:.2f}s', 'tris', tris(o), json.dumps(measure(o)))
        if textured:
            dress(o, S, {'bt_house': 'plaster_house', 'bt_block': 'brick', 'bt_shop': 'plaster_shop'}[name],
                  'roof' if name == 'bt_house' else 'concrete', 'glass_shop' if name == 'bt_shop' else 'glass')
    for k, v in OPLOG.items(): log('op', k, json.dumps(v))
    return out

def place(B, mode):
    # front faces at y = 5.0 on the grass behind the shrubs; a terrace left to right: house, block (behind Ben), shopfront
    pos = {'bt_house': (-7.0, 5.0 + 3.5), 'bt_block': (0.0, 5.0 + 4.0), 'bt_shop': (6.5, 5.0 + 3.0)}
    if mode == 'close': pos = {'bt_shop': (1.2, 1.0 + 3.0)}
    for n, o in B.items():
        if n not in pos: o.hide_render = True; continue
        o.location = (*pos[n], 0.0)

render_t = {}
bpy.app.handlers.render_pre.append(lambda *a: render_t.__setitem__('t0', time.perf_counter()))
bpy.app.handlers.render_post.append(lambda *a: log('render_s', MODE, f"{time.perf_counter() - render_t['t0']:.1f}", 'maxrss_MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024))

# ====================================================================== child: bare tiles
if MODE in ('plain', 'tex'):
    out = sys.argv[-3]
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    S = bpy.context.scene
    B = make_all(MODE == 'tex')
    for k, (n, o) in enumerate(B.items()): o.location = ((k - 1) * 9.0, 0, 0)
    g, gn_ = mat_basic('bt_ground', (0.32, 0.32, 0.3), 0.9)[0], None
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0)); bpy.context.object.data.materials.append(g)
    w = S.world or bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(35); sky.sun_rotation = math.radians(200)
    nt.links.new(sky.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = 0.25
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5; sun.data.angle = math.radians(2)
    S.collection.objects.link(sun); sun.rotation_euler = (math.radians(55), 0, math.radians(-20))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 32
    cam.location = (6.0, -22.0, 5.5); cam.rotation_euler = (V((0, 0, 3.6)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    S.render.engine = 'CYCLES'; S.cycles.samples = int(os.environ.get('SAMPLES', '16')); S.cycles.use_denoising = True
    S.render.resolution_x, S.render.resolution_y = 1920, 1080; S.render.resolution_percentage = int(os.environ.get('PCT', '50'))
    S.view_settings.view_transform = 'AgX'
    S.render.filepath = os.path.join(out, 'f0000.png'); bpy.ops.render.render(write_still=True)
    sys.exit(0)

# ====================================================================== child: kit street (KW_REAL off, normal kit path)
import kwkit as KW
ep = KW.Episode('ep_buildings', voice_lines=["Buildings test."], duration=1.0)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
if MODE == 'close':
    cam = KW.cam.at((-1.9, -3.3, 1.45), (0.9, 1.0, 1.45), lens=32)
else:
    cam = KW.cam.wide(ben, side=12)
ep.shot(0.0, 'clip', set='street', cast={ben: KW.pose('stand', at='stand', face='calm')}, cam=cam)

def build_hook(rt):
    if MODE == 'street': return
    t = time.perf_counter(); B = make_all(True); place(B, MODE); log('buildings in kit scene', f'{time.perf_counter() - t:.2f}s')
    if MODE == 'close':      # clear the bench / bin / lamp / shrubs that would sit inside the moved shopfront
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.name.startswith('bt_') or o.name.startswith('s_'): continue
            bb = [o.matrix_world @ V(c) for c in o.bound_box]; c = sum(bb, V()) / 8
            if 0.55 < c.y < 9.0 and abs(c.x) < 6.5 and max(b.z for b in bb) < 4.5: o.hide_render = True; log('hid', o.name)
ep.build_hook = build_hook

def frame_hook(rt, t):
    dg = bpy.context.evaluated_depsgraph_get(); best = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name.startswith('bt_'): continue
        bb = [o.matrix_world @ V(c) for c in o.bound_box]; c = sum(bb, V()) / 8; zt = max(b.z for b in bb)
        if c.xy.length < 0.5 and 1.4 < zt < 2.2: best.append((round(zt, 3), o.name))
    log('ben_top_candidates', MODE, sorted(best)[-6:])
ep.frame_hook = frame_hook
ep.run()
