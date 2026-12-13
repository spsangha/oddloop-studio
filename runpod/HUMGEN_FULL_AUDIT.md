# Human Generator V4 full audit (HumGen3D 4.0.38, paid personal licence) - 13 Dec 2026

Scope: every module of the add-on (`HumGen3D_V4_0_38.zip`: human/*, common/*, backend/*, batch_generator, user_interface,
scripts/, tests/, CLAUDE.md, README, CONTENT_CHANGELOG), the full public docs at https://humgen3d.com/docs (Guide: install,
body, age, face, height, skin, hair, clothing, pose, expression; Process: every page; Batch; Custom content; API; FAQ;
release notes; 100 pages, all read), and every content pack we own (release `humgen-v4` in spsangha/kw-assets, plus the
installed content folder `/tmp/hg/content`).

"Ours" = grep of `loop/kw/heads_hg.py`, `loop/kw/cast_v11.py`, `runpod/*.py` (cast build: `hg_cast.py`, `hg_best.py`,
`ben_*.py`, `hg_cast_epslot.py`, `hg_new8_slot.py`). Note: heads_hg.py runs WITHOUT the add-on (it grafts pre-built cast
blends); every HG API call happens at cast-build time. Paths below are relative to the add-on folder `HumGen3D/`.

## 0. Content we own vs content on disk (found during the audit)

| Pack (release humgen-v4) | Size | What it holds (manifest `content_packs/*.json`) | On disk in /tmp/hg/content |
|---|---|---|---|
| Base_Humans_V4_1.hgpack | 705 MB | starting humans, models/HG_HUMAN.blend, textures (512px/1K/4K), livekeys, expressions | yes (female 512/1K/4K, male 512/4K; no 8K pack) |
| Base_Hair_V4_1.hgpack | 118 MB | 177 head-hair files, 19 face-hair files | complete (0 missing) |
| Base_Clothes_V4_1.hgpack | 1.1 GB | outfits, footwear, their textures, **34 clothing patterns** (Lines 12, Camouflage 8, Plaid 6, Geometric 6, Abstract 2) | **210 of 305 files missing**: 42 male outfit files, 14 male footwear files, 94+26 textures, **all 34 patterns** (`human.clothing.outfit.pattern.get_options()` raises "No options found") |
| Base_Poses_V4_0.hgpack | 6 MB | 52 poses: Base, Running, Sitting (8), Socializing, Sporting, Standing around, Walking | complete |
| DPL_HGV4_Collab_V6_01.hgpack | 9 MB | 58 DPL poses: Base Retargeting, **DPL Sitting (5)**, Standing, Celebration, Couples, Urban (incl. Driving), Falling, Exercise, ... | was 92 files missing; **installed by this audit** (only additive, `poses/DPL */`) |
| HG_Export.hgpack | 72 KB | Process data: recipes (blender, generic, godot, mixamo, unity, unreal), game_rig_presets, LOD edge lists | was missing (Process API raised ExportPackMissing); **installed by this audit**; `ExportSettings.from_recipe('blender')` + `preflight` now pass (0 errors) on f_old_caucasian |
| (HG animations/ library, 129 clips) | - | not shipped in any pack we have (CONTENT_CHANGELOG 2026-10-06) | replaced by 46 clips converted here from Quaternius UAL Standard (CC0), 37 kept in `assets/hg_anim/` |

Action for the owner/main agent: the missing Base_Clothes files mean male outfits beyond the 4 on disk and all patterns are
not usable until Base_Clothes is extracted on a machine with ~1.5 GB free (RunPod), using only the missing paths.

## 1. Feature table

Value = realism value for KW shorts. Effort = S (< 1 h), M (half day), L (1+ day).

### 1.1 Human, body, face, height, age

| Feature | What it does | HG instruction | Ours now | How to use in our pipeline | Value | Effort |
|---|---|---|---|---|---|---|
| Starting humans `Human.from_preset` | Builds a full human from a preset JSON (skin, eyes, teeth, age, body, face, hair colours) | docs/guide; `human/human.py` from_preset | yes (hg_cast.py) | keep | high | - |
| `Human.from_existing` | API handle on a human in a file | docs/api/human#from_existing | yes | keep; use in any post-build step (animation, gaze, process) | high | - |
| `prettify_eevee` (from_preset) / `common/render.py set_eevee_ao_and_strip` | Eevee AO on + `render.hair_type='STRIP'` for nicer hair | `human/human.py` L196; `common/render.py` | default on at build; our renders are Cycles | only matters for Eevee previews; set `scene.render.hair_type='STRIP'` in any Eevee/Workbench check render | low | S |
| Body livekeys (Arms, Head, Legs, Muscles, Torso, Special/Stylized, main: muscular/overweight/skinny) | ~45 proportion sliders, range -10..+10 | docs/guide/body; `human/body/body.py`, `livekeys/body_proportions/*` | no (preset defaults only) | `h.body.keys` -> `key.value = x` per character brief (Howard belly, Ruth narrow shoulders, Sam muscles) BEFORE outfit set so HG re-fits clothes | med | S |
| Body randomize / reset / category lock | random proportions (sd 0.1 global, 0.5 per category) | docs/guide/body | no | not for named cast; useful for background extras via batch | low | S |
| Face livekeys (cheeks, chin, ears, eyes, jaw, l_skull, mouth, nose, u_skull, special) + face presets (asian, black, caucasian, variation_1..11) | ~55 face sliders + ethnic/variation blends | docs/guide/face; `human/face/face.py`, `livekeys/face_*` | no | `h.face.keys` per cast brief (distinct silhouettes per character); `h.face.randomize(subcategory, use_locks)` for extras | med | S |
| Eye proportion keys (Eye Depth, Distance, Height, Scale) | eye placement/size | release notes V4; `livekeys/special/eyes` | no | small values only, keep realism | low | S |
| Height `h.height.set(cm)` | rescales rig + mesh 150-200 cm (type outside for more) | docs/guide/height; `human/height/height.py` | no (graft scale fits MakeHuman joints instead) | set real heights per character at build so HG rig proportions (not only uniform graft scale) match; then `h.animation.refresh()` | med | S |
| Age `h.age.set(20..80)` | aged_young/aged_male/aged_female keys + age skin layer | docs/guide/age; `human/age.py` | yes | keep | high | - |
| `age.age_color`, `age.age_wrinkles` | aged colour layer, wrinkle normal strength | `human/age.py` L20-21 | yes (hg_cast BEST) | keep | high | - |
| Age hair colour advice | lightness 3-4 for grey (hair AND eyebrows), eyebrow redness ~0.5, hair redness 0, salt&pepper for greying | docs/guide/age | partial (hair lightness set; brows not checked) | apply the same values to `h.hair.eyebrows` (lightness/redness) on old cast so brows grey with the hair | med | S |
| Keys system: livekey -> shapekey, `save_to_library`, `load_from_npz` | bake sliders, save custom keys | docs/custom-content/custom-shape-keys; `human/keys/keys.py` | no | save our kw_bloat/kw_temple/kw_air keys as HG shape keys so they survive HG refits | low | M |
| `human.duplicate()`, `delete()`, `hide_set`, `make_camera_look_at_human`, `render_thumbnail` | utilities | docs/api/human | no | `duplicate()` before destructive process steps (docs require it) | low | S |

### 1.2 Skin, eyes, teeth

| Feature | What it does | HG instruction | Ours now | How to use | Value | Effort |
|---|---|---|---|---|---|---|
| Texture sets `h.skin.texture.set`, resolution 512/1K/4K/8K | photo skin maps | docs/guide/skin | yes, Default 4K | keep; 8K pack not owned | high | - |
| Tone / Redness / Saturation | skin colour | docs/guide/skin; `human/skin/skin.py` L66-68 | yes (heads_hg _skin_tone, cast_v11) | keep HG defaults per rules | high | - |
| Normal strength, Roughness multiplier | pore depth, sheen | docs/guide/skin | yes (hg_best) | keep | med | - |
| Cavity strength | cavity darkening | `skin.py` L65 | yes | keep | med | - |
| Subsurface scattering `set_subsurface_scattering(True)` | SSS on (guide: "for the most photorealism") | docs/guide/skin | yes | keep | high | - |
| Freckles (face only), Splotches (whole body) | subtle skin variation | docs/guide/skin; `skin.py` L71-72 | yes (0.06 / 0.18) | keep; older cast can take splotches ~0.3 (age spots) | med | - |
| Beard shadow / Mustache shadow (male) | stubble tint | docs/guide/skin; `skin.py` L37-38 | yes | keep | med | - |
| Makeup (female): Foundation amount/colour, Blush opacity/colour, Eyeshadow, Lipstick, Eyeliner, Eyebrows opacity/colour | makeup layer in Gender_Group | docs/guide/skin; `user_interface/main_panel/skin_ui.py` L140-215; `skin.py` L47-56 | **no** | subtle per character: `gs=h.skin.gender_specific; gs.lipstick_opacity.value=0.15; gs.blush_opacity.value=0.1; gs.eyebrows_opacity.value` (Maya, Ruth) - adds natural lip/cheek colour that bare HG female skin lacks | med | S |
| Underwear switch `set_underwear` | censor layer | docs/guide/skin | no (clothes cover) | leave | low | - |
| Skin randomize | random tone/redness/sat | docs/guide/skin | no | extras only | low | S |
| Moles, wet skin, sagging, redness maps | **not in HG** (only the items above exist) | - | - | MakeHuman/own shader only if needed | - | - |
| Eyes: iris colour, sclera colour, `eyes.randomize()` (world statistics) | eye material | docs/guide/skin (Eyes); `human/eyes/eyes.py` L65-66 | no (preset value) | set iris per character brief; sclera very slightly warm/yellow for 70+ cast (`h.eyes.sclera_color.value`) | med | S |
| HG gaze rig: `eyeball_lookat_master` -> `eyeball_lookat.L/R` -> eyeball DAMPED_TRACK, drives `eyeLook{Up,Down,In,Out}{Left,Right}` lid keys | eyelids follow gaze (realistic) | `models/face_rig.json`; shipped rig (checked: 8 eyeLook drivers on eyeball_lookat LOC) | **no**: heads_hg.py step 4 adds its own DAMPED_TRACK on the eyeballs, bypassing eyeball_lookat, so the lid keys stay at 0 | move/constraint `eyeball_lookat_master` (COPY_LOCATION to our gaze empty) instead of a new DAMPED_TRACK, so lids follow the eyes (look-down = lid down) | **high** | S |
| Game eyes, teeth LOD | lighter eyes/teeth for export | docs/process/optimize-meshes | no | not for Cycles renders | low | - |
| Teeth | upper/lower teeth objects, 2K maps, jaw bone + jawOpen | `human/objects.py`; content `textures/teeth` | yes (jaw_for_gap) | keep | high | - |

### 1.3 Hair, brows, lashes, facial hair

| Feature | What it does | HG instruction | Ours now | How to use | Value | Effort |
|---|---|---|---|---|---|---|
| Head hair library `regular_hair.set` (36 female / male styles incl. 7 aged styles) | particle hairstyles | docs/guide/hair | yes | keep | high | - |
| Facial hair `face_hair.set` (male) | beards, mustaches | docs/guide/hair | yes | keep | high | - |
| Eyebrows `eyebrows.set`, `hg3d.eyebrowswitch` (next/prev style), `remove_unused` | brow style per human | `human/hair/eyebrows.py`; docs/guide/hair (Tab switch) | partial (ben_v3 only) | choose brow style per character instead of the preset default; `h.hair.eyebrows.set(name)` | med | S |
| Eyelashes (hair type `eyelashes`) | particle lashes + colour | `human/hair/hair.py` eyelashes | no | darken/lighten with age; keep density | low | S |
| Hair colour: Lightness, Redness, Hue, Roughness, Salt & Pepper, Roots (+ Root lightness/redness/hue) | HG_Hair node inputs | docs/guide/hair; `human/hair/basehair.py` L47-56 | yes (lightness, salt&pepper) | add Roots for dyed characters; Roughness 0.4-0.5 for oily older hair | med | S |
| Hair shader Fast/Accurate `update_hair_shader_type('accurate')` | accurate = Cycles-only realistic | docs/guide/hair | yes | keep | high | - |
| Hair quality `set_hair_quality(high/medium/low/ultralow)` | strand thickness / children | `human/hair/hair.py` L220 | yes (high) | keep | med | - |
| Hair length per particle system (child_length / "Hair length" dropdown) | shorten / remove parts of a style | docs/guide/hair | yes (child_length) | keep | med | - |
| Toggle hair children `children_set_hide` | viewport speed | `hair.py` | no | use in checks only | low | - |
| Connect/disconnect hair `set_connected` | needed after mesh edits | `hair.py` | no | call after our shape-key edits that move the scalp (kw_temple) | low | S |
| Hair cards `process.convert_to_haircards(quality)` | mesh hair for export | docs/process/haircards | no | not needed (Cycles particle hair looks better, docs say so) | low | - |

### 1.4 Clothing

| Feature | What it does | HG instruction | Ours now | How to use | Value | Effort |
|---|---|---|---|---|---|---|
| Outfit / footwear library `.set` | fitted clothing with body masks | docs/guide/clothing | yes | keep | high | - |
| Clothing colour (HG_Control "Main Color") | recolour | docs/guide/clothing | yes (_outfit_color) | keep | med | - |
| `randomize_colors(cloth_obj)` | random plausible colours | `human/clothing/base_clothing.py` | no | extras only | low | S |
| Patterns `outfit.pattern.set/set_random/remove` + 1-3 colour zones | plaid, lines, camo, geometric prints | docs/guide/clothing | **no (patterns not on disk)** | install patterns from Base_Clothes, then `h.clothing.outfit.pattern.set('patterns/Plaid/...', obj)` for shirts (Howard plaid, Ben lines) - breaks the flat-colour CG look | med | M (needs pack) |
| Clothing texture resolution `set_texture_resolution` | 4K/2K/1K clothing maps | `base_clothing.py` | no | keep high for hero shots | low | S |
| Garment fit (`human/clothing/garment_fit.py`, `fitting.py`: fit_shape, resolve_collisions, drape_envelope, loose_displacement; per-object `hg_loose` vertex group, `hg_fit_slope`, `hg_skirt`, `hg_bust_drape`) | re-fits clothes to body shape in REST pose, resolves cloth-inside-body collisions | `garment_fit.py` docstring | indirectly (runs on outfit.set); no tuning | after body-key changes (Howard belly) set `hg_fit_slope` ~0.3 on the shirt and re-set the outfit; the fit is rest-pose only, it does NOT fix pose-time arm/torso clipping | med | S |
| Corrective clothing keys (`garment_fit.corrective_deltas`, `missing_correctives`) | clothes get the body's joint correctives | `garment_fit.py` L351-398 | kept via probes in heads_hg | keep | med | - |
| Clipping metric `_calc_percentage_clipping_vertices` (test limit 0.05) | % cloth verts inside body | `base_clothing.py` L633; tests | yes (gate) | keep; run seated/animated too | med | - |
| Masks (`hg3d.add_masks`), Delete cloth (keeps masks clean) | hide skin under clothes | docs/guide/clothing (warning) | yes (MASK modifiers) | keep; never Blender-delete clothes | med | - |
| Mesh-to-cloth tools (auto weight paint, add clothing material, add masks), add object to outfit, save to library | turn any mesh into HG clothing | docs/custom-content/custom-clothing; `mesh_to_cloth.py`, `add_obj_to_clothing.py` | no | make the missing items (scrubs, hospital gown, glasses) real HG clothing: model -> `h.clothing.outfit.add_obj(obj, 'full')` -> HG weights + masks + fit | med | L |
| "Remove old clothes" preference `remove_clothes` | stack outfits | docs/guide/clothing; `preference_props.py` | no | set False to layer a coat over an outfit | low | S |

### 1.5 Expression and face rig

| Feature | What it does | HG instruction | Ours now | How to use | Value | Effort |
|---|---|---|---|---|---|---|
| 1-click expression library (33: Base Shapekeys, Expressive, Happy, Neutral, Sad) `expression.set` + strength via `expression.keys[i].value` | preset faces | docs/guide/expression | yes (build-time stills) | use as blend targets in shots where kit expressions are coarse | med | S |
| Face rig (FACS, 52 ARKit keys) `load_facial_rig`, `remove_facial_rig`; colour-coded bones (green eyes, purple mouth, yellow other) | animatable FACS | docs/guide/expression | yes (ARK map in heads_hg) | keep | high | - |
| Rule: face rig and 1-click expressions interfere; load face rig before Rigify | ordering | docs/guide/expression, docs/guide/pose | n/a | follow | - | - |
| Driver note: FACS keys have drivers, remove drivers before setting by Python | API caveat | docs/guide/expression | we write keys directly | prefer moving the FACS slider bones (`eye_blink_open_L`, `jaw_open_lt_rt_frwd`, ...) so drivers + jaw bone stay consistent | med | S |
| Prepare for ARKit (`hg3d.prepare_for_arkit`) | remove drivers + key for mocap paste (Face Cap / iFacialMocap) | docs/guide/expression | no | lip-sync / face mocap from a phone recording -> paste on HG body | med | M |
| Blink (eyeBlink driven by `eye_blink_open_*` bones) | blinks | face_rig | yes (kit blinks -> keys) | add HG-native blink cadence (every 3-6 s, 100-150 ms) on the bone | med | S |

### 1.6 Pose, rig, animation

| Feature | What it does | HG instruction | Ours now | How to use | Value | Effort |
|---|---|---|---|---|---|---|
| Pose library `h.pose.set` (Base 2, Running 8, Sitting 8, Socializing 11, Sporting 8, Standing around 7, Walking 8, DPL 58 incl. DPL Sitting 5, Urban Driving) | ready poses as regular Blender poses | docs/guide/pose | build-time checks only | keyframe library poses as shot poses / blend targets on the HG rig (see section 2) | high | S |
| Manual posing with Auto IK, X-mirror | docs-recommended manual workflow | docs/guide/pose | no | n/a headless | - | - |
| Custom pose save `pose.save_to_library` | store our own poses | docs/custom-content/custom-pose | no | save fixed seated/desk poses (with arms clear of torso) once, reuse for all cast | med | S |
| Rigify `h.pose.rigify.generate()` | Rigify control rig with IK/FK, keeps face rig if loaded first | docs/guide/pose; `human/pose/rigify.py` | no | IK hands for prop contact; **but** `animation.set` raises "Animations are not supported on Rigify humans" (verified) - see section 2 | med | M |
| Animation library `h.animation.set(preset, loop, finger_curl, as_strip, frame_start)` | rig-independent clips retargeted to this human (spine bend spread, finger blend to rest, leg-length scaled root) | `human/animation/animation.py`, `retarget.py`, `clip.py` (docs page not live yet: docs/guide/animation 404) | **no** | section 2; **verified working** on f_old_caucasian | **high** | M |
| `finger_curl` 0..1 | relax fingers to the rest hand (stops fists folding fingers into each other) | `animation.py` | no | 0.6-0.8 for idle/talk clips | high | S |
| NLA strips `as_strip=True`, `push_down`, `remove(strips=True)`, `set_scene_frame_range` | chain/layer clips on track "Human Generator" | `animation.py`; CONTENT_CHANGELOG 2026-10-07 | no | Sitting_Enter -> Sitting_Idle_Loop chain verified (strips 1-32, 32-72) | high | S |
| `animation.refresh()` | re-retarget after height/proportion/rest change | `animation.py` | no | call after any height/body change | med | S |
| Mixamo import `import_mixamo(fbx)` / `hg3d.import_mixamo` | FBX -> clip in content/animations/Mixamo | `human/animation/mixamo.py` | no | needs Adobe sign-in to download; skip unless owner provides FBX files | med | S |
| Library converter `scripts/convert_animation_library.py` | Quaternius Rigify library -> clips | script docstring | **now yes** (`runpod/hg_anim_convert.py`) | 46 clips converted from the free Standard glb | high | done |
| Corrective joint keys (cor_ElbowBend, ShoulderSide/FrontRaise, LegFrontRaise, KneeBend, FootDown) driven by bone LOCAL rotation | fixes elbow/shoulder/knee deformation | docs/process/shape-keys | yes (probes keep drivers alive) | with HG-native animation the drivers work directly, no probes | high | - |
| Animation clip export `prepare_clips` (process) | engine clips | docs/process/known-limitations (hidden, testing) | no | not needed | low | - |

### 1.7 Process, export, memory, batch, custom content

| Feature | What it does | HG instruction | Ours now | How to use | Value | Effort |
|---|---|---|---|---|---|---|
| Process `human.process.run(ExportSettings.from_recipe('blender'))` ("Blender render copy", In this file) | frozen copy with baked image materials: faster, far less memory, render-farm friendly | docs/process, docs/process/bake-textures (Baking a copy for Blender) | no (HG_Export now installed) | background/crowd humans or memory-heavy multi-person shots: bake extras to 1k/2k; keep heroes procedural | med | M |
| `bake_textures`, `set_quality`/LOD, `remove_hidden_skin`, `apply_modifiers`, `set_shape_keys`, `convert_to_game_rig`, `set_t_pose_as_rest`, `apply_names`, `merge_levels` | single process steps (on `human.duplicate()`) | docs/process/python-api; `human/process/process.py` | no | `remove_hidden_skin` + baked mats for far extras; others are for game export | low | M |
| Process scripts (STAGE hooks) | own code inside the process | docs/process/scripts | no | n/a | low | - |
| `ExportBuilder` to_fbx/to_glb/to_abc | file export | docs/api/exportbuilder | no | Alembic cache of a finished HG performance for RunPod renders without the add-on | low | M |
| Memory: `hg_delete`, `remove_broken_drivers`, `scripts/hg_purge.py`, `Remove_particle_systems.py`, `Convert_livekeys_to_shapekeys.py` | clean deletion / purge | `common/memory_management.py`; content `scripts/` | no | use `hg_delete` instead of `bpy.data.objects.remove` when dropping HG parts (removes mesh/material/image data) | low | S |
| Batch generator `BatchHumanGenerator` (+ markers, gender/ethnicity chance, height mean/sd, hair quality, clothing categories, expressions, texture resolution) | many randomized humans | docs/batch; `batch_generator/generator.py` | no | background extras (waiting room, street): markers at extra positions, `texture_resolution` low, then process 'blender' bake | med | M |
| Custom content packs, starting humans, texture sets, hairstyles, shape keys | save our cast as HG starting humans | docs/custom-content/* | no | `h.save_to_library` the approved cast (Ben, Maya, Howard, Ruth, Sam) so rebuilds are exact | med | S |
| Preferences: `sss_by_default`, `keep_all_shapekeys`, `remove_clothes`, `units`, `silence_all_console_messages` | behaviour switches | `backend/preferences/preference_props.py` | no | `keep_all_shapekeys=True` when building cast | low | S |
| Tests `tests/human/test_animation.py`, `test_rig.py`, `test_clothing.py` | intended usage | tests/ | read | use their call patterns (pass `context`) | - | - |

## 2. Motion integration plan (HG pose library + HG animation retargeter + IK)

### What was proved (13 Dec, headless Blender 4.2.3, add-on loaded from a temp scripts dir)

1. Quaternius UAL Standard (CC0, OpenGameArt `universal_animation_librarystandard.zip`, 14.5 MB) Godot glb holds the
   exact Rigify `DEF-` rig HG's converter was written for (rig "Rig", `DEF-hips`, `DEF-upper_arm.L`, ...). Rest pose = its
   A_TPose clip (0.0 deg on upper arm, forearm, hand, thigh), i.e. the palms-down T-pose the clip format requires.
2. HG's own `scripts/convert_animation_library.py`, unchanged, converted all 46 actions (`runpod/hg_anim_convert.py`:
   import glb at 30 fps, strip the glTF `_Rig` suffix, clear NLA). 37 kept in `assets/hg_anim/` (2.9 MB).
3. `Human.from_existing(rig).animation.set('<abs>/HG_Sitting_Idle_Loop.json', finger_curl=0.8)` on
   `f_old_caucasian.blend` (Laverne, HG rig, face rig present): action `Laverne_Sitting_Idle_Loop`, frames 1-40 (resampled
   30 -> 24 fps), loop on, hips at 0.46 m (seated), clothes and shoes follow. Sitting_Talking_Loop also applied.
4. NLA chain: Sitting_Enter strip 1-32 then Sitting_Idle_Loop 32-72 on track "Human Generator".
5. Pose library on the same human: `h.pose.set(...)` OK (64 poses listed before the DPL install).
6. Rigify: `h.pose.rigify.generate()` works (474 bones), after which `animation.set` raises
   "Animations are not supported on Rigify humans." So HG clips and HG Rigify are exclusive per human.
7. Evidence frame: `assets/hg_anim/check_sitting_talking_f_old_caucasian.png` (also `/tmp/hgaudit/sit_check.png`):
   seated on a box, talking gesture hands in front of the body, feet flat, no arm-torso intersection.

### Plan

A. Body motion = HG clips on the HG rig (replaces kit body keys for HG people)
- In heads_hg graft, for a person with `motion: 'hg:<clip>'`: do NOT add CHILD_OF `kw_follow` on the HG spine/limb bones
  (keep the fit pose scale only). Put the HG rig object under the kit person root (parent = MakeHuman rig object, so world
  placement/turns still come from the kit), then `h.animation.set(clip, as_strip=True, frame_start=shot_start,
  finger_curl=0.7)`; chain with more strips (Sitting_Enter -> Sitting_Idle_Loop -> Sitting_Talking_Loop -> Sitting_Exit).
- The retargeter already does what our kit lacks: spine bend spread over 4 bones (no hunch), leg-length-scaled hips
  (feet stay planted), finger relax blend, real motion-captured weight shifts, breathing-scale idle motion. Corrective
  keys fire natively (no probe bones needed).
- Needs the add-on at graft time (BLENDER_USER_SCRIPTS with addons/HumGen3D, as `ben_hair_hg.py` already does) OR bake
  once at cast-build time: apply clip, then `action` is a plain Blender action on HG bone names that can be saved into
  the cast blend / appended at render time without the add-on (`retarget.write_keys` output is ordinary fcurves).
- Seat height: clips assume a ~0.45 m seat; offset with the root (spine) location or the rig object Z per chair.

B. Holds and key poses = HG pose library
- For still or near-still beats use HG/DPL poses (`poses/Sitting/HG_sitting_*`, `poses/DPL Sitting/*`, Standing around,
  Socializing handshake/waving/arms out) keyed as poses on the HG rig, and blend to/from clips with NLA strip
  blend_in/blend_out. Save our approved desk/chair poses with `pose.save_to_library` (arms already clear of the torso).

C. Hand contacts (prop, desk, face) = IK layered on top of the clip, not Rigify
- Because Rigify blocks the animation API, use plain Blender IK on the HG rig after the clip: `forearm.L` IK constraint
  chain_count 2, target = the kit `hand_goal` empty (kwrun.hand_goal / solve_hands output), pole = an elbow empty placed
  out and back from the torso, influence keyed 0 -> 1 only during contact frames; `hand.L` COPY_ROTATION to the goal.
  The clip supplies everything else. This replaces CHILD_OF-follow of the MakeHuman arm (the source of the clipping).
- If a shot is fully hand-animated (no clip), generate Rigify (after loading the face rig, per docs) and drive the
  Rigify IK controls from the kit goals instead.

D. Gaze = HG eyeball_lookat_master
- Replace the extra DAMPED_TRACK on the eyeballs with COPY_LOCATION of `eyeball_lookat_master` to the gaze empty, so the
  shipped eyeLook lid keys follow the eyes.

What this replaces in the kit pipeline: kit body pose keys + CHILD_OF limb following for HG people (robotic motion and
arm/torso clipping source), the corrective-driver probe bones, and per-shot manual finger poses. Kept from the kit:
person placement/root path, hand goals (now IK targets), props, cameras, face expression mapping (ARK).

Risks: clips are generic (no chair-specific arm rests); root motion clips (`_RM`) need the kit root path disabled;
24 fps scene resamples 30 fps clips (fine, handled by `resample_keys`). Clip edits should be NLA layers, not edits to the
JSON.

## 3. Top 10 unused features, ranked by realism value
1. HG animation retargeter + Quaternius clips (`animation.set`, NLA strips, finger_curl) - verified working.
2. HG eyeball_lookat gaze rig (eyelid-follow keys) instead of our own eyeball DAMPED_TRACK.
3. HG pose library / DPL poses as shot holds and blend targets on the HG rig (+ `pose.save_to_library`).
4. IK on the HG rig for hand contacts layered over clips (Rigify only for clip-less shots; Rigify blocks clips).
5. Clothing patterns (34 in Base_Clothes; not on disk - install the missing files).
6. Female makeup layer (lipstick/blush/foundation/eyebrows opacity) for natural lip and cheek colour.
7. Body + face livekeys and real height `height.set` per character brief (then `animation.refresh`).
8. Eye iris/sclera per character (age-yellowed sclera) and eyebrow style/colour matched to hair (docs age advice).
9. Prepare for ARKit / HG face-rig bone animation for lip-sync and blinks on the slider bones.
10. Process 'blender' render copy (baked materials, HG_Export now installed) + batch generator for background extras.
