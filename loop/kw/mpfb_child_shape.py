"""System-only child proportion recipe, applied before fitting any proxies."""
import math
from mathutils import Vector


FACE = {
    'head/head-round': .27, 'head/head-fat-incr': .17,
    'head/head-scale-horiz-incr': .30, 'head/head-back-scale-depth-incr': .30,
    'chin/chin-width-decr': .48, 'chin/chin-height-decr': .37,
    'chin/chin-prominent-decr': .32, 'chin/chin-bones-decr': .28,
    'chin/chin-prognathism-decr': .25, 'chin/chin-cleft-decr': .45,
    'nose/nose-scale-vert-decr': .36, 'nose/nose-hump-decr': .32,
    'nose/nose-greek-decr': .28, 'nose/nose-point-width-incr': .18,
    'nose/nose-base-up': .17, 'nose/nose-scale-depth-decr': .16,
    'eyebrows/eyebrows-trans-up': .30,
    'mouth/mouth-scale-horiz-decr': .29, 'mouth/mouth-upperlip-volume-incr': .18,
    'mouth/mouth-laugh-lines-in': .19, 'mouth/mouth-angles-up': .14,
}
BODY = {
    'torso/measure-shoulder-dist-decr': .25, 'neck/measure-neck-circ-decr': .25,
    'stomach/stomach-tone-decr': .27, 'legs/lowerlegs-height-decr': .12,
    'legs/upperlegs-height-decr': .09, 'arms/measure-lowerarm-length-decr': .11,
    'arms/measure-upperarm-length-decr': .09,
}
for side in 'lr':
    FACE.update({
        f'cheek/{side}-cheek-volume-incr': .37,
        f'cheek/{side}-cheek-bones-decr': .15,
        f'eyes/{side}-eye-scale-incr': .29,
        f'eyes/{side}-eye-bag-decr': .24,
        f'eyes/{side}-eye-eyefold-convex': .16,
    })


def smooth(x):
    q = min(1., max(0., x))
    return q*q*(3.-2.*q)


def apply(h, services, target_file, body_indexes):
    """Return persistent landmark indexes, transform, and stage measurements."""
    m = h.data
    before = [v.co.copy() for v in m.vertices]
    crown = max(body_indexes, key=lambda i: before[i].z)
    heel = min(body_indexes, key=lambda i: before[i].z)
    top, bottom = before[crown].z, before[heel].z
    # MPFB 2.0.18 system base.obj, zero-based centre-front lower chin
    # contour (under protruding chin points 495/496 and above throat 491).
    # The first proof used a generic visible-profile band and landed near
    # the lips; this stable topology landmark corrects that measurement.
    chin = 492
    assert chin in body_indexes and abs(before[chin].x) < .001
    for path, weight in {**FACE, **BODY}.items():
        services.load_target(h, target_file(path), weight=weight)
    services.bake_targets(h)
    after = [v.co.copy() for v in m.vertices]
    crown = max(body_indexes, key=lambda i: after[i].z)
    heel = min(body_indexes, key=lambda i: after[i].z)
    floor, chin_z, top = after[heel].z, after[chin].z, after[crown].z
    # Tune two vertical segments independently to hit the stature and head
    # length without stretching the adult jaw/nose. Above the inner-eye line,
    # a smooth crown lift supplies the head height the targets alone don't.
    raw_head = top - chin_z
    body_scale = (1.33 - .210) / (chin_z - floor)
    crown_lift = .210 / body_scale - raw_head
    eye_groups = {h.vertex_groups[n].index for n in ('joint-l-eye', 'joint-r-eye')}
    eye_ids = [v.index for v in m.vertices if any(g.group in eye_groups for g in v.groups)]
    raw_eyes = sum(after[i].z for i in eye_ids) / len(eye_ids)
    eye_q = (raw_eyes - chin_z) / raw_head
    eye_lift = (.210 * .46 / body_scale - (raw_eyes - chin_z)
                - crown_lift * smooth((eye_q - .20) / .80)) / math.sin(math.pi * eye_q)**2
    def reshape(co):
        x, y, z = co
        q = (z - chin_z) / raw_head
        lift = crown_lift * smooth((q - .20) / .80)
        if 0. < q < 1.:
            lift += eye_lift * math.sin(math.pi*q)**2
        # Relax the glabella ridge only (upper bridge, centered between brows).
        # Negative y is anterior: positive offset tucks the ridge back.
        glabella_z = chin_z + raw_head * .57
        gauss = max(0., 1 - abs(x) / .028) * max(0., 1 - abs(z - glabella_z) / .026)
        front = smooth((-y - .045) / .042)
        return Vector((x * body_scale, (y + .0045*gauss*front) * body_scale,
                       (z - floor + lift) * body_scale))
    for v, co in zip(m.vertices, after):
        v.co = reshape(co)
    return {
        'chin_index': chin, 'crown_index': crown, 'heel_index': heel,
        'stock_head_m': before[max(body_indexes, key=lambda i: before[i].z)].z - before[chin].z,
        'stock_stature_m': max(v.z for i, v in enumerate(before) if i in body_indexes) - bottom,
        'targeted_head_m_before_final_reshape': raw_head,
        'crown_lift_before_scale_m': crown_lift, 'body_scale': body_scale,
        'eye_band_lift_m': eye_lift,
        'rest_positions_before_sculpt': after, 'reshape': reshape,
    }
