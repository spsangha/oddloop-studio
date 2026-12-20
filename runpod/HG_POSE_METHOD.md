# HG pose method: seated arms from Human Generator poses / clips + IK contacts

Status 13 Dec 2026. Code: `loop/kw/hg_motion.py` (+ 3 hook lines in `kwrun.py`, `motion=` field on `kwkit.Pose`),
bake tool `runpod/hg_pose_bake.py`, public pose data `assets/hg_pose/`. Implements plans A+B+C of
`HUMGEN_FULL_AUDIT.md` section 2 the way Human Generator documents it (https://humgen3d.com/docs/guide/pose):
**library pose / clip first, then IK only for the contacts**. Plan D (gaze, `heads_hg` step 4) is unchanged.

## Why

Until now every HG person CHILD_OF-followed the MakeHuman arm bone by bone. The MakeHuman arm is shorter / differently
proportioned and its hand goals were solved for the MakeHuman body, so seated beats broke: elbows splayed on the desk,
hands knotted on the knees, crossed forearms with the hand cutting into the other forearm, the palm turned up into the
belly with a torn sleeve at the wrist. ARMC (pole slides) could not fix it because the source arm itself is wrong.

## Switch (opt-in, old episodes unchanged)

| how | effect |
|---|---|
| `KW_HG_MOTION=1` | every **seated** HG person gets HG arms (mapping below); standing people keep the kit arm |
| `KW.pose(..., motion='lap' / 'desk' / 'belly' / 'ik')` or `motion={'L': 'desk', 'R': 'belly'}` | per beat, works without the env switch |
| `motion='off'` | this beat keeps the kit arm even with `KW_HG_MOTION=1` |
| `KW_HG_DESK=lap` | desk beats with no hand job use the lap pose instead of the desk rest |
| `KW_HG_LAP=HG_sitting_straight` + `KW_HG_POSE=<dir>` | lap source = HG library pose (private pack `humgen/pose/`) instead of the CC0 clip |
| `KW_HG_LAP_RATE` (0.45) | playback rate of the seated idle clip (1.0 = HG speed, loop 1.7 s) |
| `KW_HG_GATE=1` | print the per-frame gate line `HG_GATE ...` (works with motion on or off, for A/B numbers) |
| `KW_HG_MOTION_DBG=1` | per-frame mode + joint positions |

Nothing in the add-on is needed at render time: the poses are baked to JSON.

## Mapping: kit pose -> HG source + IK

| kit pose (episode) | mode | HG source | IK / contact |
|---|---|---|---|
| `sit` at a bed / chair, hand None, `rest`, `lap` (hands on knees, ep_clamp bed, ep_massagescurvy bed) | `lap` | **HG_Sitting_Idle_Loop** (HG clip, CC0 Quaternius UAL, retargeted by HG's `animation.set`, baked: `assets/hg_pose/HG_Sitting_Idle_Loop.json`), alt. HG library `poses/Sitting/HG_sitting_straight` | hand position + rotation taken relative to the HG **thigh** (scaled by this body's thigh length), elbow pole = clip elbow relative to the chest; 2-bone IK from the kit shoulder; fingers = clip finger rotations |
| `sit` at `desk`, no hand ("desk rest", "arms resting") | `desk` | own authored desk rest (no HG desk pose exists; HG sitting poses all have the hands on the thighs) | desk top found by a ray in front of the chest; elbow at the near desk edge, 19 cm off the midline (not splayed); forearm 24 deg inward, wrist on the top; palm down, fingers 34 deg inward, 6 deg down; fingers = clip fingers at 40 %, splay closed 60 % toward the middle finger (`KW_HG_CLOSE`) |
| `clutch_belly` (one hand, desk or bed) | `belly` | palm-flat-on-stomach target (authored), fingers = clip fingers at 20 % (near flat), splay closed 60 % | torso-only ray (heads_hg ARMC probe: no arms in it) at 9 cm above `spine.001` (`KW_HG_BELLY_UP`, stomach not navel); wrist-end and finger-end points give the hand axis along the belly curve; palm centre 1.6 cm + outermost torso cloth (tee / open coat flap / flannel, sleeves excluded by bone weight) + 4 mm off the skin; at a desk the palm centre stays 7.5 cm above the top |
| `clutch_belly` both hands (ep_gallstones bed) | `belly` | as above, right hand 3.5 cm higher, left 3 cm lower, side by side | same |
| `KW.hand.hold('can', where='mouth')` + act DRINK (drinking from a bottle; ep_water Sam: hook_sam, sam_six, loop_sam) | `ik` + named motion **drink_bottle** (`KW_HG_DRINK=drink_bottle`, default in ep_water.py) | `assets/hg_pose/drink_bottle.json` (geometry grip on the HG rest skeleton, HG bone lengths) | bottle stays on the kit can (lips); hand rigid on the bottle at fixed roll phi 15 deg; fingers curled per joint onto the wall, thumb opposite (grid fit); 2-bone chain shoulder -> that wrist, mouth pole. Gate: grip_each_mm (5 tips) < 5, in_prop_mm ~0, palm_gap_mm < 5, wrist twist < 60, eye_clear_px > 0 |
| any other hand job (clipboard / tablet, write, hold, touch face, phone...) | `ik` | kit hand + fingers unchanged (props, finger contacts, clipboard and pen stay exact) | only upper arm + forearm re-solved: 2-bone IK shoulder -> kit wrist, pole out/down/back (elbow close to the body); out-of-reach -> keep the kit arm (never detach a prop) |
| `stand`, `walk`, `lie`, `drive` | `kit` | unchanged | unchanged |

Shoulders, spine, neck, head (gaze), legs, seat height and the root always stay on the kit follow, so placement, turns,
cameras, faces, props and gaze are exactly as before. Pose blends (`Pose.then`) blend the two solved arms (slerp/lerp
per bone) over the kit blend time.

## Step by step (per frame)

1. `kwrun.update` start: `hg_motion.restore()` puts the kit follow (CHILD_OF `kw_follow`) back on the bones it took.
2. Kit as before: `pose_all` -> props -> `pose_hook` -> `Graft.frame` (finger contacts, props, forearm twist).
3. `hg_motion.apply()` (after `Graft.frame`, before the camera): read the evaluated kit arm; per side choose the mode
   from the pose (table); build world matrices:
   - analytic 2-bone IK (`_ik`): upper arm / forearm lengths = HG bone length x the fitted scale; elbow in the plane
     (shoulder, wrist, pole);
   - arm-vs-torso clearance (`_clear`): elbow swung about the shoulder-wrist axis (6..45 deg) until the arm skin
     (ARMC radius) clears the torso probe by 1 cm (+2 cm over an open coat / flannel); the wrist never moves;
   - elbow hinge axis = plane normal, sign taken from the HG clip (bent elbow) so the arm never bends backwards;
   - forearm twist: the forearm carries 65 % of the hand's twist (no twist bones in the HG arm, same rule as heads_hg
     G6): no candy-wrapper wrist, no sleeve tear;
   - hand: from the source pose or the authored contact frame; fingers FK from the source local rotations.
4. Mute `kw_follow` on those bones and write `pose_bone.matrix` (the HG arm bones are unparented by the graft, so
   order does not matter); corrective-shape probes follow automatically.

Cloth fixes (only with motion on):
- graft time (`hg_motion.prepare`): jeans masked (`kw_hide_tee`) where the tee covers them in rest, keeping 1.5 cm at
  the hem (`KW_HG_JEANS_EDGE`); the tee's lower 6 cm band stands 9 mm proud (`kw_hem_out`, `KW_HG_TEE_OUT`);
- first seated frame (`_seat_mask`): of the jeans verts that were under the tee in REST (the hem margin), those the
  seated tee still covers, or that poke through it (tee within 5 cm inside them), join the mask. Do NOT test all jeans
  verts: the seated tee folds over the thighs and outward rays from visible thigh verts hit it -> holes in the jeans
  (seen on Maya f635);
- belly hands sit on the OUTERMOST torso cloth (open coat / flannel flap); arm clearance is 2 cm over a coat / flannel.

## Gates (`KW_HG_GATE=1`)

- **Cloth clipping**: HG's own metric (`base_clothing._calc_percentage_clipping_vertices`, re-implemented in
  `hg_motion.clip_fraction`: share of cloth vertices whose closest body point (body masks off) lies outside them),
  limit **0.05** on seated poses (HG `CLIPPING_THRESHOLD`). A tee under a lab coat is skipped (pushed in on purpose by
  heads_hg `kw_layer`, unseen).
- **Fingertips vs desk**: lowest fingertip minus desk top (mm), printed for desk beats.
- **Arm vs torso**: `_clear` result (penetration <= 0 after the swing) - inspect with `KW_HG_MOTION_DBG`.
- Visual: every result image inspected (hands, wrists, elbows, cuffs, arm vs torso / desk, fingers).

## Test results (13 Dec, sandbox CPU, PCT 40, 4 samples)

| frame | person / beat | result |
|---|---|---|
| ep_massagescurvy 90, 390 | Maya desk rest | forearms on the desk, elbows close, wrists flat; fixed |
| ep_massagescurvy 635, cast T17 | Maya bed sit, hands on thighs | hands on thighs, natural; a small (~2 cm) jeans patch still shows through the tee at her left hip (also in the kit-arm render) |
| ep_gallstones 180 | Sam desk + right hand clutch_belly | left forearm on desk, right hand on the stomach above the desk; reads as pain, fingers a bit fanned |
| ep_gallstones 225 | Sam bed, both hands on belly | both palms on the stomach; fingers a bit fanned |
| ep_gallstones 610, 708 | Sam bed sit + Howard (standing, tablet) | Sam hands on thighs; Howard unchanged ('kit', tablet in hand) |
| ep_clamp 150 | Ruth bed sit + doctor with clipboard | Ruth hands on thighs; doctor unchanged |
| ep_clamp 408 | Ruth desk + belly | left forearm on desk, right hand on stomach |

Gates: Maya and Ruth PASS (all cloth <= 0.05). Sam chinos 0.052-0.061 FAIL marginally, but 0.052-0.054 with motion OFF
too: the trouser clip comes from the kit leg/seat pose, not from the arms (other men's jeans 0.07-0.12, same cause).

## Round 2 (13 Dec): contact hands (belly, desk)

- Rig convention: HG rigs differ in bone rolls. Sam's upper_arm / forearm / hand rest frames differ 57 / 79 / 96 deg
  from the bake rig (f_young_hispanic). Per bone K = rot(bake rest)^-1 @ rot(this rest); clip matrices become M @ K and
  local finger quats K^-1 q K (`_conv`). Without it Sam's palm faced out and "curl" turned into spread.
- Contact fingers (`_contact_fq`): palm bones at rest, clip finger curl at a fixed weight, splay closed in WORLD space
  along the rig's own across-palm axis (palm.01 - palm.04): index/ring/pinky .01 turned so their spread matches the
  middle finger (belly 100 %, desk 85 %); thumb.01 35 % toward the index (relaxed along it).
- Belly: palm centre pressed 4 mm into the outermost cloth; pole searched on a small grid for the straightest wrist
  with the elbow close; hand yawed 50 % toward the forearm (wrist not cocked); curl 0.4 (the per-tip torso-ray fit
  is only an estimate on cloth, so it is reported, not used). Offsets: both hands 8.5 cm lateral (wrist end) to 0.5 cm
  past the midline (finger end); desk + belly 8.5 cm to 5.5 cm across; the belly hand may go down to 3 cm above the
  desk top (`KW_HG_BELLY_DESK_UP`).
- Desk: curl tried 0.4 -> 0.0, then the hand tilted knuckles-up about the wrist 0 -> 25 deg until every finger pad is
  above the desk top (heel of the hand stays on it).

| frame | result r2 | gate |
|---|---|---|
| ep_gallstones 225 | both hands pressed on the front of the stomach, fingers together, gently curled | PASS-ish: chinos 0.051 (kit legs) |
| ep_gallstones 180 | belly hand flat on the front of the stomach just above the desk; desk hand palm down, fingers together | chinos 0.052 (kit legs); desk pads +9.8 mm |
| ep_clamp 408 | unchanged look, desk hand fingers together | PASS 0.033; pads +13 mm |
| ep_massagescurvy 90 | both forearms on the desk as round 1 | PASS 0.039; pads +10.5 / +8.5 mm |
| cast T25 Ben / Maya | desk + belly clutch | Maya PASS; Ben jeans 0.100 (kit legs, same with lap arms) |
| cast T26 Ben / Maya | both hands on the front of the stomach | Maya PASS; Ben jeans 0.100 (kit legs) |

## Round 3 (13 Dec): standing hands, hand at the mouth, cast-sheet hand tiles

- Standing free hands (`hang`, base 'stand', no hand job or 'rest'; opt-in with KW_HG_MOTION, off with KW_HG_HANG=0,
  or Pose(motion='hang')): the kit keeps shoulder, elbow plane and wrist; the hand continues the forearm bent 8 deg
  forward, palm toward the thigh (a little back), lap-clip finger curl 0.6 (converted per rig), splay closed 80 %,
  thumb 35 % toward the index. Fit: finger pads 7 mm off the trousers (inside = closer to the thigh bone line than the
  trouser surface; cloth normals are not reliable), tried curl 0.6 -> 0.15, then the hand swung out 0-20 deg about the
  forward axis (wrist fixed). Hands holding props (clipboard, tablet ...) stay 'kit'.
- Hand at the mouth (`ik` with hand.part 'mouth'; standing, and seated people already in 'ik'; driving stays 'kit'): the kit index fingertip stays on the lips; the
  hand (with the kit finger shape) turns about that tip so the wrist sits under the chin, 35 deg off vertical toward
  forward / out (KW_HG_MOUTH_TILT); elbow pole 45 cm down, 20 cm forward, 6 cm out of the shoulder (KW_HG_MOUTH_FWD /
  _OUT). With the kit wrist (21 cm in front of the chest at mouth height) no elbow could get lower than ~25 deg below
  horizontal: the hand itself had to move. Howard: upper arm 33 deg below horizontal, no coat tear.
- Cast sheet T15 / T16 on the street set (the room 'stand' spot is behind the desk: black / desk tiles for the women),
  camera aimed at the HG hand (hand head -> f_middle.01 tail, `hg_hand='R'|'L'` on cam.part).
- Seated trouser clip (Ben jeans 0.10, Sam chinos 0.05-0.066): not attempted. The clip's thigh / shin rotations would
  move the knees and feet off the kit's seat and floor contacts, so it needs a seated leg solve with foot IK, not a
  quick change.

## Round 4 (13 Dec): Maya's jeans patches through the tee at both hips

Root cause (not the pose): `heads_hg._fit` (shape key `kw_fit`) pulls tee verts with |x - cx| > FIT_X0 (12 cm: arms,
shoulders, torso sides) to FIT_GAP 4 mm off the nearest BODY SKIN. The trousers were not an inner surface, so at Maya's
hips (x ~ 0.16 m) the tee sides were pulled INSIDE the jeans waistband (raw blend: tee 7.9 mm over the jeans; after the
fit they coincide, 0.7 mm out / 1.3 mm in). That is why the old rest-pose jeans mask (rest_hid False) never caught it.

Fix, at graft time in `heads_hg.py`, for every HG person in every episode (kit poses and KW_HG_MOTION alike):
1. `_fit`: the trousers (`_trousers(G)`: JEANS / TROUSER / PANTS / CHINOS) are an inner layer, so the tee stays FIT_GAP
   off the jeans, as in the HG preset. Same tee, same jeans, same look.
2. `_hide_jeans` (moved from `hg_motion.prepare`, switch `KW_HG_HIDE_JEANS`, default on): MASK modifier `kw_hide_tee` on
   the trousers where the top covers them in rest, the same way HG hides the body under clothes. "Covered" = the normal
   ray hits the top, or (waistband rim / belt loops) a horizontal ray out from the spine axis does, or (the jeans side
   tag that stood 1-2 mm OUT through the tee at Maya's left hip) the top is within 1 cm and the vert is 3+ cm inside the
   top's openings. Eroded 1.5 cm, never within JEANS_EDGE 1.5 cm of the hem: Maya 283 / 4797 verts masked.
3. The tee hem band (DISPLACE `kw_hem_out`, 9 mm over 6 cm) only with KW_HG_MOTION (`hg_motion.prepare` calls
   `_hide_jeans(band=True)`). On the kit poses the mask alone is clean and the band pushed the hem into the kit's crossed
   forearms (Maya T26 kit tee 0.045 -> 0.050, over the gate).

Results (sandbox, PCT 40; before = ac0039c cast sheet stills): see the round-4 report and
`/tmp/kws/pose_ab/maya_hips_r4.jpg`. No visible jeans through the tee on Maya on T1, T15-T18, T25-T27 (kit and
KW_HG_MOTION), a scratch walk test (street, 3 sides) and ep_massagescurvy 30/90/390/635. Ben T25 and Howard
ep_gallstones f708 gates unchanged.

## drink_bottle (20 Dec, owner 19 Dec 11:15 HKT: bad bottle grip in the water Short 0-3 s and 24-25.5 s)

Old mouth hand: kit grip (MakeHuman finger lengths) rotated about the index tip to the lips, then thumb / finger patches:
hand over the eye, grip at the neck, back of the hand to the camera, fingers floating or inside the bottle (frame 600:
twist 41.6 deg, thumb/index/middle 3.3/2.4/1.2 mm, ring and pinky not checked). New named motion `drink_bottle`
(`hg_motion._drink_bottle`, `_drink_pose`, `_wrap`, `_thumb_fit`):
1. bottle frame from the kit can (`kw_hg_can`): centre c0, axis az (toward the opening), radius `GRIP['can'][0]`.
2. hand frame: index -> pinky along az, palm normal = -n with n at roll `phi` round the bottle (0 = below), palm centre
   at r + `dpalm` from the axis, `zg` along the axis; arm by `_chain` (HG lengths, MOUTH pole, FTW_MOUTH forearm twist).
3. fingers: each joint in turn rotates (with the bones after it) about the bottle-axis direction until its bone line is
   r + `fing_pad` from the axis (bisection, -90..115 deg).
4. thumb: swung round the bottle the other way (opposite the fingers, `thumb_beta` toward the opening), then a grid
   search (base swing -40..40, flexion of thumb.02 / .03 -15..90 about their X axis toward the bottle): no bone line
   inside its pad (`thumb_base_pad`, `thumb_pad`), tip on its pad.
5. scores for the roll search (`KW_HG_DRINK_SEARCH=1`, phi_deg list): wrist twist vs the forearm, eye clearance (hand
   bone lines in front of each eye), palm -> mid-eyes angle, elbow height. Fixed `phi` 15 written to the JSON.
kwgate (holding side): `grip_each_mm` = thumb + 4 fingertips, `palm_gap_mm` (heel + metacarpal skin), `palm_hollow_mm`,
`eye_clear_px` (camera: hand verts nearer than the eye, px at 1080 wide).
Result Sam (10 frames over the three drinking shots): tips 0.0-4.1 mm, skin in bottle 0.2 mm, palm 4.9 mm, wrist twist
27-37 deg, eyes clear by 121-326 px, lips 0.4-1.7 mm. Other characters / bottles: same JSON, check the gate first.

## Not right yet

- Trouser (jeans/chinos) clip on seated men 0.05-0.12 is from the kit's seated legs; needs a seated HG leg pose or a
  seated cloth bake, out of scope for the arm fix.
- Maya's jeans patches at the hips: fixed in round 4 (below), every episode, no KW_HG_MOTION needed.
- Desk forearms are a static rest (no idle motion); the lap pose uses the clip at 0.45 speed.

## Baking more poses / clips (sandbox, ONE Blender)

```
BLENDER_USER_SCRIPTS=/tmp/hgs HG_CONTENT=/tmp/hg/content /tmp/blender-4.2.3-linux-x64/blender -b \
  /tmp/kwc/humgen/cast/f_young_hispanic.blend --python runpod/hg_pose_bake.py -- OUTDIR \
  pose:poses/Sitting/HG_sitting_straight.blend clip:/tmp/osr/assets/hg_anim/Sitting/HG_Sitting_Idle_Loop.json
```
The cast blend is never saved. Output: `<name>.json` (per frame per bone rig-space matrix + local quaternion, rest,
parents) and a Workbench front/side check. **Licence**: HG / DPL library poses are paid content -> bake into the
private pack (`/tmp/kwc/humgen/pose/` -> kwa `humgen/pose/`), never into this public repo; CC0 clip bakes may go to
`assets/hg_pose/`.

## GPU pod

`runpod/kw_session_pod.sh` exports `KW_HG_POSE=$W/kwa/humgen/pose` and passes `KW_HG_MOTION` through (default off).
`runpod/kw_session_run.sh` puts `KW_HG_MOTION` from the sandbox env into the pod env. The private poses must be in
the cast pack: `tar czf /tmp/kwa_cast.tgz -C /tmp/kwc humgen/cast humgen/tex humgen/drape humgen/pose` (only needed for
`KW_HG_LAP=HG_sitting_*`; the default CC0 clip ships in the repo). To render with it:

```
KW_HG_MOTION=1 bash runpod/kw_session_run.sh start      # then drop commands as usual, e.g.
#   stills ep_gallstones:180,225,610,708;ep_clamp:150,408;ep_massagescurvy:90,390,635
```
