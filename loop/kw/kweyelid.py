"""kweyelid - everted ('flipped inside out') upper eyelids on a HumGen head (NEW2 floppy eyelid syndrome).
The everted lid is a wet red-pink roll (tarsal conjunctiva, fine papillae bump) along the upper lid margin of each eye,
a bevelled curve parented to the head bone.  Lid.set(roll) grows it: 0 = normal lids (hidden), 1 = fully everted.
Placement: eye bone heads at build time (rest pose, person faces -y), offsets in metres, tuned on stills.
"""
import bpy
from mathutils import Vector as V

# arc of the upper lid margin around the eye-bone head: lateral half-span, forward, up (centre), corner drop, corner back
SPAN, FWD, UP, DROP, BACK = 0.0150, 0.0150, 0.0060, 0.0045, 0.0050
R_MAX = 0.0042          # roll radius at the middle at roll = 1
DEBUG = False
LIFT = 0.0030           # the roll sits this much above the margin (on the lid skin)


def _mat():
    m = bpy.data.materials.get('kw_evert')
    if m: return m
    m = bpy.data.materials.new('kw_evert'); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (0.55, 0.075, 0.07, 1.0)
    bs.inputs['Roughness'].default_value = 0.28
    for k, v in (('Subsurface Weight', 0.35), ('Subsurface Radius', (0.9, 0.25, 0.15)), ('Coat Weight', 0.5), ('Coat Roughness', 0.12)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexVoronoi'); nz.inputs['Scale'].default_value = 2600.0
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.0004
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(nz.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    return m


class Lids:
    def __init__(self, hg, coll=None):
        rig = hg.rig; self.objs = []
        bpy.context.view_layer.update()
        eb = {n: rig.matrix_world @ rig.pose.bones[n].head for n in ('eyeball.L', 'eyeball.R')}
        mid = (eb['eyeball.L'] + eb['eyeball.R']) / 2
        hb = 'head' if 'head' in rig.pose.bones else next(b.name for b in rig.pose.bones if 'head' in b.name.lower())
        c = coll or bpy.context.scene.collection; m = _mat()
        for nm, e in eb.items():
            lat = 1.0 if e.x > mid.x else -1.0
            cu = bpy.data.curves.new(f'kw_evert_{nm}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0; cu.bevel_resolution = 4
            cu.use_fill_caps = True; sp = cu.splines.new('NURBS'); n = 9; sp.points.add(n - 1); sp.use_endpoint_u = True; sp.order_u = 4
            for i in range(n):
                s = -1.0 + 2.0 * i / (n - 1)
                p = e + V((lat * 0.0015 + s * SPAN, -FWD + BACK * s * s, UP + LIFT - DROP * s * s))
                sp.points[i].co = (*p, 1.0); sp.points[i].radius = 0.25 + 0.75 * (1 - s * s) ** 0.7
            ob = bpy.data.objects.new(f'kw_evert_{nm}', cu); c.objects.link(ob); cu.materials.append(m)
            mw = ob.matrix_world.copy(); ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = hb
            bpy.context.view_layer.update(); ob.matrix_world = mw
            ob.visible_shadow = False; ob.hide_render = True; self.objs.append(ob)
        print('kweyelid: lids built on', hb, [round(v, 3) for v in mid], flush=True)

    def set(self, roll):
        r = max(0.0, min(1.2, float(roll)))
        for ob in self.objs:
            ob.data.bevel_depth = R_MAX * r; ob.hide_render = r < 0.02
        if DEBUG:
            rig = self.objs[0].parent; e = rig.matrix_world @ rig.pose.bones['eyeball.L'].head
            print('kweyelid set', round(r, 2), [tuple(round(x, 3) for x in o.matrix_world.translation) for o in self.objs], 'eyeL', tuple(round(x, 3) for x in e),
                  [o.hide_render for o in self.objs], [o.name in bpy.context.view_layer.objects for o in self.objs], flush=True)
