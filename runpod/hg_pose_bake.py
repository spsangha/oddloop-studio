# Bake Human Generator library poses / HG clips into plain JSON pose assets (no add-on needed at render time).
# Run (sandbox, HG add-on, ONE Blender):
#   BLENDER_USER_SCRIPTS=/tmp/hgs HG_CONTENT=/tmp/hg/content blender -b /tmp/kwc/humgen/cast/f_young_hispanic.blend \
#       --python runpod/hg_pose_bake.py -- OUTDIR [SRC ...]
# SRC: 'pose:poses/Sitting/HG_sitting_straight.blend' (HG pose library, h.pose.set) or 'clip:<abs json>' (h.animation.set,
# finger_curl from KW_BAKE_CURL, default 0.7).  The cast blend is never saved.  Per source -> OUTDIR/<name>.json:
#   {name, source, kind, rig, fps, loop, frames: [{bone: {"m": 4x4 rig-space pose matrix, "q": local basis quaternion}}]}
# and OUTDIR/<name>.png (Workbench front + side check with a 0.45 m seat box).
# LICENCE: HG / DPL library poses are paid HG content -> their bakes go to the PRIVATE kw-assets pack (humgen/pose),
# never into this public repo.  CC0 clip bakes (Quaternius UAL) may live in assets/hg_pose/.
import bpy, addon_utils, os, sys, json, math
from mathutils import Vector as V, Matrix
addon_utils.enable('HumGen3D', default_set=True)
bpy.context.preferences.addons['HumGen3D'].preferences.filepath_ = os.environ.get('HG_CONTENT', '/tmp/hg/content').rstrip('/') + '/'
from HumGen3D import Human

KEEP = ('spine', 'neck', 'head', 'shoulder', 'upper_arm', 'forearm', 'hand', 'palm', 'f_', 'thumb', 'thigh', 'shin', 'foot')
argv = sys.argv[sys.argv.index('--') + 1:]
out = argv[0]; os.makedirs(out, exist_ok=True)
srcs = argv[1:] or ['pose:poses/Sitting/HG_sitting_straight.blend']
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
h = Human.from_existing(rig)
sc = bpy.context.scene
nframes = int(os.environ.get('KW_BAKE_N', '24'))


def snap():
    bpy.context.view_layer.update(); d = {}
    for pb in rig.pose.bones:
        if not pb.name.startswith(KEEP): continue
        d[pb.name] = {'m': [list(r) for r in pb.matrix], 'q': list(pb.matrix_basis.to_quaternion()), 'l': list(pb.matrix_basis.translation)}
    return d


def check_png(path):
    cam_d = bpy.data.cameras.new('bk'); cam = bpy.data.objects.new('bk', cam_d); sc.collection.objects.link(cam)
    box = bpy.data.objects.get('bk_seat')
    if box is None:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.1, 0.21)); box = bpy.context.object; box.name = 'bk_seat'; box.scale = (0.5, 0.45, 0.42)
    sc.camera = cam; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
    sc.render.resolution_x = 420; sc.render.resolution_y = 560; sc.render.resolution_percentage = 100
    paths = []
    for k, (loc, aim) in enumerate((((0.0, -2.6, 1.0), (0, 0, 0.8)), ((2.6, -0.4, 1.0), (0, 0, 0.8)))):
        cam.location = loc; d = V(aim) - V(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam_d.lens = 50
        sc.render.filepath = path.replace('.png', f'_{k}.png'); bpy.ops.render.render(write_still=True); paths.append(sc.render.filepath)
    bpy.data.objects.remove(cam)
    try:
        from PIL import Image
        ims = [Image.open(p) for p in paths]; W = Image.new('RGB', (sum(i.width for i in ims), ims[0].height))
        x = 0
        for im in ims: W.paste(im.convert('RGB'), (x, 0)); x += im.width
        W.save(path); [os.remove(p) for p in paths]
    except Exception as e: print('BAKE png join skipped', e)


for src in srcs:
    kind, ref = src.split(':', 1)
    name = os.path.splitext(os.path.basename(ref))[0]
    h.pose.reset() if hasattr(h.pose, 'reset') else None
    frames = []
    if kind == 'pose':
        h.pose.set(ref); frames.append(snap()); fps, loop, dur = 24, False, 0.0
    else:
        act = h.animation.set(ref, finger_curl=float(os.environ.get('KW_BAKE_CURL', '0.7')))
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1]); fps, loop = sc.render.fps, True; dur = (f1 - f0) / fps
        for i in range(nframes):
            sc.frame_set(int(round(f0 + (f1 - f0) * i / nframes))); frames.append(snap())
        sc.frame_set(int(round((f0 + f1) / 2)))
    rec = dict(name=name, source=src, kind=kind, rig=rig.name, fps=fps, loop=loop, dur=dur, frames=frames,
               rest={b.name: [list(r) for r in b.matrix_local] for b in rig.data.bones if b.name in frames[0]},
               parent={b.name: (b.parent.name if b.parent else None) for b in rig.data.bones if b.name in frames[0]})
    json.dump(rec, open(os.path.join(out, name + '.json'), 'w'))
    check_png(os.path.join(out, name + '.png'))
    print('BAKED', name, kind, len(frames), 'frames', len(frames[0]), 'bones')
    if kind == 'clip': h.animation.remove()
