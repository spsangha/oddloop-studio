# Apply one HG clip to an HG cast blend with HumGen's AnimationSettings.set and render one Workbench check frame.
# Run: BLENDER_USER_SCRIPTS=<dir with addons/HumGen3D> blender -b CAST.blend --python runpod/hg_anim_check.py -- CLIP.json OUT.png
import bpy, addon_utils, os, sys, json
addon_utils.enable('HumGen3D', default_set=True)
bpy.context.preferences.addons['HumGen3D'].preferences.filepath_ = os.environ.get('HG_CONTENT', '/tmp/hg/content').rstrip('/') + '/'
from HumGen3D import Human
rigs=[o for o in bpy.data.objects if o.type=='ARMATURE']
print('RIGS',[r.name for r in rigs], [o.name for o in bpy.data.objects][:30])
h=Human.from_existing(rigs[0])
print('HUMAN',h.name,h.gender,'rigify',h.pose.rigify.is_rigify,'facerig',h.expression.has_facial_rig)
clip=sys.argv[sys.argv.index('--')+1]
act=h.animation.set(clip, finger_curl=0.8)
sc=bpy.context.scene
print('ACTION',act.name,'frames',sc.frame_start,sc.frame_end,'is_active',h.animation.is_active,'loop',h.animation.loop,'count',h.animation.frame_count)
# evidence: bone motion over the clip
pb=h.pose_bones
def snap(f):
    sc.frame_set(f); return {b:tuple(round(x,3) for x in (rigs[0].matrix_world@pb[b].head)) for b in ('spine','thigh.L','hand.L','head')}
f0,f1=sc.frame_start,sc.frame_end
print('F0',snap(f0)); print('FMID',snap((f0+f1)//2))
# NLA chain test: Sit enter as strip then idle
json.dump({'action':act.name,'frames':[f0,f1]},open('/tmp/hgaudit/apply_result.json','w'))
# render check frame
sc.frame_set((f0+f1)//2)
r=rigs[0]
import mathutils
cam_data=bpy.data.cameras.new('chk'); cam=bpy.data.objects.new('chk',cam_data); sc.collection.objects.link(cam)
loc=r.matrix_world.translation
cam.location=loc+mathutils.Vector((2.4,-2.8,1.1)); 
d=(loc+mathutils.Vector((0,0,0.75)))-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
sc.camera=cam
# simple box seat so a sitting clip reads
bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0.35,0.21)); bpy.context.object.scale=(0.6,0.5,0.42)
print('VIS',[(o.name,o.hide_render,o.hide_viewport,[m.type for m in o.modifiers]) for o in r.children])

sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='RANDOM'
sc.render.resolution_x=640; sc.render.resolution_y=640; sc.render.resolution_percentage=100
sc.render.filepath=sys.argv[sys.argv.index('--')+2]
bpy.ops.render.render(write_still=True)
print('RENDERED',sc.render.filepath)
