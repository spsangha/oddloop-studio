
## 12 Dec 2026 - vidIQ posting loop
vidIQ YouTube publish: after the owner finishes the YouTube verify link, the vidIQ connector signs out; reconnecting asks for verify again (4 tries). Fallback: hand the owner the mp4 + title + description + pinned comment for a phone upload. Test vidIQ once per new Short; never send more than one verify link per Short.

## 14 Dec 2026 - NEW10 fishbone
- HG hair reaches 5-10 cm in front of the face focus: labels at d-3 cm hid behind his fringe/face (stills run 49135944050). Fix: person shots frame the head low (cam aim=(0,0,0.065) face / 0.14 medium) and labels sit at y 0.90 above the head.
- The lit label lacquer reads olive in the dark x-ray scan: make it self-lit (Emission 0.8) only on x-ray shots (ep_fishbone _ldk).
- An x-ray close-up of the HG pelvis (34 view) rendered jagged glass edges and a dark frame 0 (preflight 36). Open on a bright studio model close-up instead; keep x-ray by 1.2 s.
- Two item keys at 0 s (default + first key) leave frame 0 on the defaults (_key_vals returns the first): merge a 0 s key into the base.

- 14 Dec fix round (fish bone): the owner rejected the plastic teaching gut on a pole/turntable and the spiral x-ray ribs. Lessons: (1) organs go INSIDE the person - use real anatomy (BodyParts3D CC BY 4.0, loop/kw/kwanat.py fits gut + trunk skeleton to the KW rig at rest and bone-parents it); (2) the HG cast body has NO torso/hip faces under the clothes, so in x-ray shots the tee + trousers must take the glass material or the body reads as floating arms and jagged scraps; (3) profile views of the HG glass pelvis read jagged - use a front-right 45 deg view; (4) x-ray labels: DOF off and labels 7.5 cm from the lens, outline on, label_maxw 860; (5) put a real ruler next to any size claim; (6) check HG stills on GitHub before the full render (local renders use the scan body and hide HG problems). Full render with alpha anatomy took ~3.8 h on the free runners (shard with the intestines slowest).

- 14 Dec label patch (fish bone): a KW.fx.counter's dur is only the counting time; without o['end'] the number holds to the shot end and overlaps the next label. Give every counter an o['end'] (out-ease) that finishes before the next label starts, then check every label change frame by frame at full size.
- 2026-12-15 uphouse: kwkit `ep.hook_inside` is opt-in (default off), so older episodes render unchanged.
- 2026-12-15 uphouse: sky labels were hidden by near balloons, strings and the chimney. Fix: `ep.label_dk` pins the label at a set distance in front of the lens. 7.5 cm went blocky and jagged because float32 steps get coarse at x≈20 km from the origin; 3 m (still nearer than any balloon) is sharp. Check labels at full size every time.
- 2026-12-15 uphouse: Nishita terrain haze must MIX toward the sky colour (Mix Shader), not add emission, and the ground needs skirts out to the horizon (160 km) or a grey band shows.
- 2026-12-15 uphouse: pack big balloon clusters by relaxation (push overlapping spheres apart inside an ellipsoid), not random points: no intersections, and the cluster looks full.
- 2026-12-15 uphouse: rel() label times that fall outside their shot never show (the 2010 label was missing). Keep every label time inside its shot and check each one in a still.
- 2026-12-16 NEW12 dronerescue: kit now accepts any assets/music/<name>.mp3 (ep music=...), finish step reads cues.json music; label review lessons applied (full-size frames at every label change, labels pinned in front of near heads, counters >= size 1.8)
