# Human Generator (HumGen3D V4) manual rules for the Kinda Wild cast

Source: the HumGen3D V4 user guide (getting started, skin, hair, clothing, age, pose, expression, face, body, height, batch
generator), the add-on's own Python API (HumGen3D 4.0.38) and its test suite. These rules apply to every build made by
`runpod/hg_cast.py` and to every episode that uses the `humgen/cast_hg/` files. Nothing here is the default until the owner
approves it.

## Build steps (as the guide does them)
1. Start from a HumGen starting human: `Human.from_preset(<models/.../preset.json>)`. HumGen applies the skin, eyes, teeth,
   age, body, face and hair colours itself. We only fill the preset's own `hair`, `face_hair`, `clothing.outfit` and
   `clothing.footwear` entries from the HumGen library (method: a temporary copy of the preset JSON, deleted after loading).
2. Skin: HumGen default skin values and the **Default 4K** texture set (never 1K or 512px; the HG eye maps are natively
   1K and that is fine). No 8K: the 8K pack is not installed.
3. Subsurface scattering ON (guide: "Enable this for the most photorealism"); on Blender 4 that is Principled
   'Subsurface Weight' 1.0, which the starting humans already have.
4. Hair: HumGen library hairstyles (`hair/head/<gender>/...`) and facial hair (`hair/face_hair/...`) only. Hair shader set
   to **Accurate** for Cycles (HG_Hair node "Fast/Accurate" = 1); hair quality high. No hair edits, no custom hair materials.
5. Clothing: HumGen outfits and footwear only (Base_Clothes: 47 outfits, 24 female + 23 male, and 16 footwear). Colour
   changes only through HumGen's own colour field (the HG_Control node "Main Color" input = the colour swatch in HG's
   clothing panel). HumGen fits clothing to the body itself (its deformation and body masks); we add no custom fitting.
6. Pose: HumGen/DPL pose library (`poses/DPL Base Retargeting/Base IA Pose.blend`, falling back to `HG_A_Pose`); seated
   check with `poses/Sitting/HG_sitting_straight.blend`; walking view with `poses/Walking/HG_Walking.blend`.
7. Expressions: HumGen 1-click expressions (`shapekeys/expressions/Happy/happy_smile.npz`,
   `Neutral/slight_surprise.npz`).
8. Age: HumGen's age slider inside its range; we keep each starting human's own age (Ben: the 10 Dec approved 26).
9. No overrides: no kit skin-tone tweaks, no `skin_shader` overrides, no heavy brows, no non-HG hair or clothes.

## Gate (every file)
- Rule checks written by hg_cast.py into `<slug>_settings.json`: skin_texture_4k, hg_full_res_maps,
  skin_values_hg_default, sss_on, hair_shader_accurate, hair_quality_high, outfit_and_footwear, no_missing_images, pose,
  hg_clip_under_5pct_standing, recolor_applied.
- Clothing fit: HumGen's own clipping metric (`clothing.<cat>._calc_percentage_clipping_vertices`) with HumGen's own
  test limit (`CLIPPING_THRESHOLD = 0.05`), standing (gate) and seated (reported), plus our count of visible body
  vertices that have HG cloth within 1 cm inside the skin (`poke_standing`, `poke_seated`).
- Lab skin gate: hair-hidden, clothes-hidden face render of the character and of its untouched HumGen default
  (`_ref`, never uploaded), same light and camera; mean Lab of both cheek patches: **dE <= 6 and |dL| <= 5**.

## Light and render
Poly Haven CC0 `studio_small_09` (studio views) and `hotel_room` (indoor view), AgX, Cycles OptiX, denoised; 1080x1920
bodies, 1080x1080 faces, 2160x2160 face_2x.

## Not in HumGen (listed, not modelled)
Glasses (Howard's glasses come from the episode kit at render time), scrubs (including Sam's green scrubs), coverall,
sleepwear / nightdress, hospital gown, sportswear (only running shoes exist), the 8K skin pack.

## Episode slots (12 Dec)
- A slot blend for GitHub/render_kw must have every image packed (runpod/hg_slot_pack.py); check with
  `blender -b slot.blend` -> every bpy.data.images entry has packed_file. Unpacked maps render magenta.

## 13 Dec lessons (cast sheet v6 run)
- HG facial rig drivers override every ARKit key value: kit expressions, blinks and jaw were silently 0 on all HG people
  (measured 0.0 mm for smile+blink). heads_hg.Graft._unrig_face removes the face-rig drivers on the keys the kit sets
  (eyeLook* stay on HG's gaze rig). KW_HG_FACERIG=1 keeps them. Always check T8-T14 of the cast sheet differ.
- HG keeps height/proportions in LIVE_KEY_PERMANENT; the rig matches the shape-key MIX, not bare Basis. Read rest
  positions with cast_v11.rest_co (Remy, HG preset height 199 cm, crashed the skin mask on Basis).
- New race key 'black' (HG Black slot, MakeHuman proxy african).
- A muted constraint still makes a depsgraph cycle: remove it. Never use a bare `wait` with the MAXMIN guard running.
  The sandbox OOMs with two Blenders. The cast sheet with KW_SHEET_WHO renumbers frames: run `--tiles` with the same WHO.
- Seated / desk / hand-contact arms from CHILD_OF-following the MakeHuman arm are not fixable by ARMC: replace with HG
  poses/clips + IK (runpod/HG_POSE_METHOD.md).

## 13 Dec lessons (HG pose method, loop/kw/hg_motion.py)
- Seated HG arms: body pose from HG's own content (CC0 clip `HG_Sitting_Idle_Loop`, baked with finger_curl 0.7 by
  runpod/hg_pose_bake.py), IK only for real contacts (desk top, belly, held props). Opt-in: KW_HG_MOTION=1 or
  Pose(motion=...) per beat; default off so old episodes build unchanged. Standing poses stay 'kit'.
- Clip hand targets are stored RELATIVE to the thigh and scaled by the thigh-length ratio; world-space clip positions
  put Remy's (199 cm) hands inside his legs.
- Desk contact: find the top with a scene ray that ignores the person's own meshes; forearm on the top, elbow 3 cm in
  from the edge and ~19 cm off the midline (elbows close), forearm turned 24 deg inward, fingertip >= 25 mm above the top.
- Belly contact: aim with torso-only rays (arms excluded), then lift the palm off the OUTERMOST cloth over that point
  (tee, open coat or flannel flap; sleeves filtered by arm weights, topology modifiers off while sampling). Using a
  fixed skin offset buried Howard's and Remy's hands inside the coat flap.
- Fingers on a belly: clip curl x0.2 (near flat); on a desk x0.4; on a thigh the clip's own curl.
- Jeans/chinos poking through the tee hem when seated: mask jeans verts covered by the tee in the FIRST seated frame
  (rest-pose masking is not enough) and push the tee hem band 9 mm out over 6 cm.
- Gate: KW_HG_GATE=1 prints HG's own clip metric per cloth (limit 0.05) and fingertip height over the desk. Residual
  trouser clip seated comes from the kit leg/seat pose, not the arms: Sam chinos 0.052-0.054 with motion OFF vs
  0.052-0.061 with motion on (ep_gallstones f225/f610).
- HG rigs do NOT share bone rolls: retarget every baked clip through K = rot(bake rest)^-1 @ rot(target rest) per bone
  (matrices M @ K, local quats K^-1 q K) or palms face the wrong way and finger curl becomes spread (Sam, 57-96 deg).
- Finger splay must be closed in world space along the rig's own across-palm axis; HG's rest hand is splayed, so a
  clip curl alone leaves an open "explaining" hand on the belly.
- A flat hand on a desk: lift the knuckles about the wrist (tilt) rather than flattening the fingers past rest; HG's
  rest fingers are pre-curled and dig ~2 cm into the top otherwise.
- Belly hands go on the FRONT of the stomach (wrist end <= 8.5 cm off the midline); 10+ cm reads as hand-on-hip.
- Standing HG hands: the kit's rest hand plus HG's rest splay reads as a claw. Turn the hand palm-to-thigh, curl from
  the clip, close the splay, and test the finger pads against the trousers with a bone-line inside test.
- Hand to mouth: keep the fingertip on the lips and move the WRIST under the chin; an elbow pole alone cannot lower the
  elbow while the kit wrist sits far in front of the face.
- Cast-sheet hand close-ups need a clear set (street) and an aim at the HG hand bone; the room 'stand' spot is behind
  the desk and the camera lands in it for shorter people.
- The trousers are an inner layer for the top's fit (shape key kw_fit): a fit to the skin alone pulls the tee sides
  inside the waistband and the jeans show through at the hips. Mask the trousers under the top at graft time for every
  episode (heads_hg._hide_jeans), including rim / belt-loop / tag verts whose normal ray misses the top.
