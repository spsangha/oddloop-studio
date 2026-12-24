
# =============== label anchors -> screen positions (local only) ===============
if len(sys.argv) > sys.argv.index('--') + 2:
    from bpy_extras.object_utils import world_to_camera_view as wcv
    AN = dict(tape=((TP0 := (G['TAPE'][0][0] + G['TAPE'][1][0]) / 2), TY, 3.4), tape2=(0, -19.4, 3), idg=(15, 0, 3), txg=(20, -52, 3), mt=(24, 8, 4), wy=(33, -14, 4), ask=(-3, -5, 2), rock=(1.5, 13, 2), mis=(mx, my, 5.4), mon=(23, 7, 1.5), ida=(-2, -9, 1.5), bit=(-4.2, 7.5, 3), val=(0, 0, 0), ed=(1200 + .1, .8, 2.4), flag=(2100, 5, 5.4))
    sc.render.resolution_percentage = 100; res = {}
    MK = sorted(sc.timeline_markers, key=lambda m: m.frame)
    for f in range(END):
        sc.frame_set(f); c = [m.camera for m in MK if m.frame <= f][-1]
        res[f] = {k: [round(v.x * 1080), round((1 - v.y) * 1920)] for k, p in AN.items() for v in [wcv(sc, c, Vector(p))] if v.z > 0}
    json.dump(dict(B=B, pos=res), open(HERE + '/anchors.json', 'w')); print('ANCHORS')
