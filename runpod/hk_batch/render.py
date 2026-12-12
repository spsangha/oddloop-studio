"""blender -b --factory-startup --python render.py -- <subject> <outdir>
Env: GPU=1, PCT (res %), STILL_SPP, LOOP_SPP, NF, LOOP_FRAMES (limit, dry run), DEADLINE (epoch s),
     STILL_ONLY=1, HKB_DATA.
Writes <outdir>/<subject>/: still.png (beauty), pass_normal.exr, pass_depth.exr, pass_index.exr,
pass_albedo.png (flat colour), frames/####.png (loop), meta.json."""
import bpy, sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini as K
import subjects as S

argv = sys.argv[sys.argv.index('--') + 1:]
subj, outroot = argv[0], argv[1]
od = os.path.join(outroot, subj); os.makedirs(od, exist_ok=True)
STILL_SPP = int(os.environ.get('STILL_SPP', '128')); LOOP_SPP = int(os.environ.get('LOOP_SPP', '24'))
DEADLINE = float(os.environ.get('DEADLINE', '0') or 0)
t0 = time.time()
import zlib
K.reset(seed=zlib.crc32(subj.encode()) % 1000)
meta = getattr(S, 'build_' + subj)()
K.finish()
sc = K.setup_render(STILL_SPP)
t_build = time.time() - t0

# ---- compositor: data passes for later themes (sketch / ink / flat colour / re-light)
sc.use_nodes = True
nt = sc.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
rl = nt.nodes.new('CompositorNodeRLayers')
comp = nt.nodes.new('CompositorNodeComposite'); nt.links.new(rl.outputs['Image'], comp.inputs[0])
fo = nt.nodes.new('CompositorNodeOutputFile'); fo.base_path = od
fo.file_slots.clear()
spec = [('pass_normal', 'Normal', 'OPEN_EXR', 'DWAA', 'HALF'), ('pass_depth', 'Depth', 'OPEN_EXR', 'ZIP', 'HALF'),
        ('pass_index', 'IndexOB', 'OPEN_EXR', 'ZIP', 'HALF'), ('pass_albedo', 'DiffCol', 'PNG', None, '8')]
for name, sock, ff, codec, depth in spec:
    fo.file_slots.new(name)
    sl = fo.file_slots[name]; sl.use_node_format = False
    f = sl.format; f.file_format = ff
    if ff == 'OPEN_EXR':
        f.exr_codec = codec; f.color_depth = '16' if depth == 'HALF' else '32'
        f.color_mode = 'RGB'
    else:
        f.color_mode = 'RGB'; f.color_depth = '8'
        try:
            f.color_management = 'OVERRIDE'; f.view_settings.view_transform = 'Standard'
        except Exception:
            pass
    nt.links.new(rl.outputs[sock], fo.inputs[name])

sc.frame_set(1)
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'; sc.render.image_settings.color_mode = 'RGB'
sc.render.filepath = os.path.join(od, 'still.png')
t1 = time.time()
if os.environ.get('LOOP_ONLY') != '1':      # LOOP_ONLY=1: still + passes already exist (second pod for cut loops)
    bpy.ops.render.render(write_still=True)
t_still = time.time() - t1
for name, *_ in spec:
    for ext in ('.exr', '.png'):
        src = os.path.join(od, name + '0001' + ext)
        if os.path.exists(src):
            os.replace(src, os.path.join(od, name + ext))
print('[render] %s still %.1fs (build %.1fs)' % (subj, t_still, t_build), flush=True)

# ---- loop
loop_info = {'frames': 0, 'skipped': None}
if os.environ.get('STILL_ONLY') != '1':
    sc.use_nodes = False
    sc.render.use_compositing = False
    vl = sc.view_layers[0]
    vl.use_pass_z = vl.use_pass_normal = vl.use_pass_object_index = vl.use_pass_diffuse_color = False
    sc.cycles.samples = LOOP_SPP
    nfr = min(K.NF, int(os.environ.get('LOOP_FRAMES', K.NF)))
    fd = os.path.join(od, 'frames'); os.makedirs(fd, exist_ok=True)
    tl = time.time()
    for f in range(1, nfr + 1):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(fd, '%04d.png' % f)
        bpy.ops.render.render(write_still=True)
        loop_info['frames'] = f
        if f == 1:
            t2 = time.time()                       # frame 1 may include kernel compile: estimate from frames 2+
        if DEADLINE and f >= 3:
            per = (time.time() - t2) / (f - 1)
            if time.time() + per * (nfr - f) > DEADLINE:
                loop_info['skipped'] = 'deadline: est %.1fs/frame' % per
                print('[render] %s loop aborted (%s)' % (subj, loop_info['skipped']), flush=True)
                break
    loop_info['sec_per_frame'] = round((time.time() - tl) / max(1, loop_info['frames']), 2)
    loop_info['complete'] = loop_info['frames'] == nfr and not loop_info['skipped']
    print('[render] %s loop %d frames %.2fs/frame' % (subj, loop_info['frames'], loop_info['sec_per_frame']), flush=True)

cam = sc.camera
meta.update({'subject': subj, 'res': [sc.render.resolution_x * sc.render.resolution_percentage // 100,
                                       sc.render.resolution_y * sc.render.resolution_percentage // 100],
             'fps': sc.render.fps, 'loop_frames': K.NF, 'still_spp': STILL_SPP, 'loop_spp': LOOP_SPP,
             'lens_mm': cam.data.lens, 'cam': list(cam.location), 'look': list(bpy.data.objects['CamTarget'].location),
             'passes': {'pass_normal.exr': 'world-space normal (half, DWAA)', 'pass_depth.exr': 'camera Z metres (half; sky = inf)',
                        'pass_index.exr': 'object index 1-2000 (half, exact ints) for outline/ink themes',
                        'pass_albedo.png': 'flat diffuse colour, Standard view (for flat-colour / paper themes)'},
             'time_build_s': round(t_build, 1), 'time_still_s': round(t_still, 1), 'loop': loop_info,
             'seamless': 'every animated value is periodic in frame/%d; frame %d == frame 1' % (K.NF, K.NF + 1)})
json.dump(meta, open(os.path.join(od, 'meta.json'), 'w'), indent=1)
