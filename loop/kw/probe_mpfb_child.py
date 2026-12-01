"""Cheap, local-only neutral face and landmark check without loading Ben."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
import ep_mpfb_child as proof


def main(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p = proof.make_child('MPFB Boy', upgrade_look=bool(os.environ.get('CHILD_UPGRADE_LOOK')))
    bpy.context.view_layer.update()
    s = bpy.context.scene
    r = p.body.data.vertices
    pos = lambda j: p.body.matrix_world @ r[p.shaping[j]].co
    chin, crown, heel = map(pos, ('chin_index', 'crown_index', 'heel_index'))
    eyes = (p.bone_world('eye.L') + p.bone_world('eye.R')) / 2
    ext = {
        'stature_m': crown.z - heel.z,
        'head_m': crown.z - chin.z,
        'eye_fraction_above_chin': (eyes.z - chin.z) / (crown.z - chin.z),
        'chin_xyz_m': list(chin),
        'crown_xyz_m': list(crown),
        'eye_centres_xyz_m': list(eyes),
        'stages': p.shaping,
        'look': p.upgrade,
    }
    out.mkdir(exist_ok=True, parents=True)
    (out / 'geometry.json').write_text(json.dumps(ext, indent=2) + '\n')
    if os.environ.get('CHILD_EXPORT_PRIVATE'):
        private_dir = Path(os.environ['CHILD_EXPORT_PRIVATE'])
        private_dir.mkdir(parents=True, exist_ok=True)
        assert os.environ.get('CHILD_UPGRADE_LOOK')
        assert all('HG_' not in o.name for o in s.objects)
        p.rig['child_private_only'] = True
        p.rig['child_asset_recipe'] = 'MPFB system assets; see report'
        bpy.ops.file.pack_all()
        packed = {i.name: list(i.size) for i in bpy.data.images
                  if i.source == 'FILE' and i.users and i.packed_file}
        assert all(i.packed_file for i in bpy.data.images if i.source == 'FILE' and i.users)
        (private_dir / 'build_audit.json').write_text(json.dumps({
            'blender': bpy.app.version_string,
            'geometry': ext,
            'packed_image_dimensions_px': packed,
            'asset_file_sha256': proof.ART,
            'objects': sorted(o.name for o in s.objects),
        }, indent=2) + '\n')
        bpy.ops.wm.save_as_mainfile(filepath=str(private_dir / 'mpfb_child.blend'), compress=True)
    if os.environ.get('CHILD_MEASURE_ONLY'):
        return
    s.render.engine = 'CYCLES'
    s.cycles.samples = 10
    s.cycles.use_denoising = True
    s.render.resolution_x = s.render.resolution_y = 500
    s.render.resolution_percentage = 100
    s.world = bpy.data.worlds.new('Child probe world')
    s.world.color = (.18, .18, .18)
    s.render.threads_mode, s.render.threads = 'FIXED', 2
    def aim(obj, target):
        obj.rotation_euler = (target - obj.location).to_track_quat('-Z', 'Y').to_euler()
    for label, power, size, offset in (('key', 93, .8, (-.7, -.75, .53)),
                                       ('fill', 43, .85, (.61, -.69, .18)),
                                       ('rim', 70, .7, (.37, .44, .45))):
        light = bpy.data.lights.new(label, 'AREA')
        light.energy, light.size = power, size
        obj = bpy.data.objects.new(label, light)
        s.collection.objects.link(obj)
        obj.location = eyes + Vector(offset)
        aim(obj, eyes)
    c = bpy.data.cameras.new('probe')
    ob = bpy.data.objects.new('probe', c)
    s.collection.objects.link(ob)
    s.camera, c.lens = ob, 65.
    for tag, x in [('front', .012), ('three_quarter', .32)]:
        ob.location = eyes + Vector((x, -.62, .014))
        aim(ob, Vector((eyes.x, eyes.y, (crown.z + chin.z) / 2)))
        s.render.filepath = str(out / ('face_' + tag + '.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main(Path(sys.argv[-1]))
