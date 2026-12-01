"""Adapt the real-body standing clearance and seated contact rules to MPFB."""
import math
import bpy
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree


def points(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    m = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in m.vertices]
    polygons = [tuple(f.vertices) for f in m.polygons]
    ev.to_mesh_clear()
    return co, polygons


def aim(p, bone, end, target):
    h = p.bone_world(bone)
    for _ in range(2):
        cur = p.bone_world(end) - h
        if cur.length < .0001 or (target - h).length < .0001:
            break
        q = cur.rotation_difference(target - h)
        if q.angle < .0002:
            break
        w = p.rig.matrix_world
        r = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h)
        p.pb(bone).matrix = w.inverted() @ r @ w @ p.pb(bone).matrix
        bpy.context.view_layer.update()


def settle(p, ra, seated=False, seat=None):
    """Keep the kit base pose, but give stand/sit a child-scale hand clearance."""
    p.rot('spine03', (-2.4 if seated else -1.6, 0, 0))
    for side in 'LR':
        ra.ik[side][1].influence = 0.
    bpy.context.view_layer.update()
    cloth = p.assets['male_casualsuit04']
    contact = None
    if seated and seat and seat.get('top') is not None:
        pelvis = (p.bone_world('upperleg01.L') + p.bone_world('upperleg01.R')) / 2
        co, _ = points(cloth)
        z = sorted(v.z for v in co if abs(v.x - pelvis.x) < .16
                   and abs(v.y - pelvis.y) < .08 and v.z > pelvis.z - .12)
        if z:
            hip_z = z[len(z) // 20]
            dz = min(.23, max(-.23, seat['top'] - hip_z - .003))
            p.rig.location.z += dz
            p.rig.location.y += min(.20, max(-.10, seat['xy'][1] - pelvis.y))
            bpy.context.view_layer.update()
            shoe_points, _ = points(p.assets['shoes01'])
            contact = {'hip_cloth_p05_minus_seat_mm': round((hip_z + dz - seat['top'])*1000, 1),
                       'shoe_bottom_z_m': round(min(v.z for v in shoe_points), 4)}
    details = {}
    for side in 'LR':
        sg = 1 if side == 'L' else -1
        for finger, bend in enumerate(((15, 30, 13), (17, 32, 15), (19, 34, 15), (20, 35, 16)), 2):
            for k, angle in enumerate(bend, 1):
                p.rot(f'finger{finger}-{k}.{side}', (angle * (.53 if seated else .86), 0, 0))
        bpy.context.view_layer.update()
        sf, pl = points(cloth)
        tree = BVHTree.FromPolygons(sf, pl)
        upper, elbow, wr = (f'{b}.{side}' for b in ('upperarm01', 'lowerarm01', 'wrist'))
        if seated:
            thigh = p.bone_world(f'upperleg01.{side}').lerp(p.bone_world(f'lowerleg01.{side}'), .66)
            palm_guess = thigh + V((.018*sg, 0, .12))
            hit = tree.ray_cast(palm_guess, V((0, 0, -1.)), .19)
            if hit[0]:
                palm_guess = hit[0] + V((0, 0, .018))
            target_wr = palm_guess + V((0, .063, 0))
            shu = p.bone_world(upper)
            elbow_want = shu.lerp(target_wr, .53) + V((sg*.045, .081, -.043))
            aim(p, upper, elbow, elbow_want)
            aim(p, elbow, wr, target_wr)
        else:
            # Search from the body outward one 2-degree step at a time as in
            # real_body.hang_arm, using this proxy's signed cloth distance.
            best = None
            for a in range(3, 26, 2):
                sh = p.bone_world(upper)
                direction = V((sg * math.tan(math.radians(a)), -.09, -1.)).normalized()
                aim(p, upper, elbow, sh + direction)
                y = p.bone_world(elbow)
                aim(p, elbow, wr, y + direction + V((0, -.19, 0)))
                samples = (p.bone_world(wr),
                           p.bone_world(f'finger3-1.{side}'),
                           p.bone_world(f'finger3-3.{side}', tail=True))
                signed = []
                for x in samples:
                    c, n, _, d = tree.find_nearest(x)
                    signed.append(d if (x - c).dot(n) >= 0 else -d)
                best = (a, min(signed))
                # Bone centre to cloth, with ~8 mm reserved for palm thickness.
                if best[1] >= .010:
                    break
            details[side] = {'upper_arm_abduction_deg': best[0],
                             'hand_bone_to_cloth_min_mm': round(1000 * best[1], 1)}
    details['seated'] = seated
    details['bench_contact_reference'] = seat
    if contact is not None:
        details['seated_contact_proxy'] = contact
    return details


def expressions(p, look):
    for key in p.capture.values():
        key.value = 0.
    p.rot('jaw', (0., 0., 0.))
    if look in ('smile', 'surprise') and not hasattr(p, 'jaw_sign'):
        # Determine opening direction from the rig's fitted lower-teeth mesh,
        # rather than assuming a Blender bone roll or mirroring direction.
        teeth = p.assets['teeth_base']
        neutral, _ = points(teeth)
        p.rot('jaw', (9., 0., 0.))
        bpy.context.view_layer.update()
        moved, _ = points(teeth)
        dz = sum((b.z - a.z) for a, b in zip(neutral, moved))
        p.jaw_sign = 1. if dz < 0 else -1.
    if look == 'smile':
        p.capture['mouthSmile_bilateral_approximation'].value = .55
        p.rot('jaw', (3.5*p.jaw_sign, 0., 0.))
    elif look == 'surprise':
        p.capture['jawOpen'].value = .26
        for k in ('eyeWideLeft', 'eyeWideRight', 'browInnerUpLeft', 'browInnerUpRight'):
            p.capture[k].value = .48
        p.rot('jaw', (11.0*p.jaw_sign, 0., 0.))
    bpy.context.view_layer.update()
