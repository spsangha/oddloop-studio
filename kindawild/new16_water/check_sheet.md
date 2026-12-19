# NEW16 water — check sheet (Sat 19 Dec 2026, "What If" slot)

## Gate tick list (owner rule 19:20)
- [PASS] G1 Movement source: real recorded motion tested first. CMU 80_40 mocap A/B (runs 50291496592 vs 50291511895, 2 s, hook_sam 0-47) FAILED the gate (elbow "wing" splay 35 deg, fingers 15.8 mm into the bottle, 6.4 mm grip gap) and looked less natural, so it was not used. Kept: HG's own recorded clip HG_Sitting_Idle_Loop for the body and free hands (lap, no desk wrists) plus contact-IK for the drink (hand on bottle, bottle to lips). Fingers on our grip method.
- [PASS] G2 Per-frame numbers: 240 Sam frames, every frame of every Sam shot, all checks PASS (table below).
- [PASS] G3 Character look: cast tag hg-18dec (latest saved default). Sam's file is byte-identical to the Lab-locked hg-13dec Sam.
- [PASS] G4 Continuity: same right hand, same blue bottle, same tee across hook_sam / sam_six / loop_sam. No pose jump at any render-shard boundary (frame-diff at the boundary = its neighbours: f61 3.24/3.24, f337 0.42/0.42, f428 1.12/1.41, f520 1.13/1.13, f551 0.52/0.53, f581 3.98/3.67).
- [PASS] G5 Full-size frames checked (hands and faces at every action and label change): f0, 12, 48, 60, 330, 412, 505, 540, 600, 611. Five fingers wrap the bottle, no squashed pinky, bottle ring on the lips, no sleeve poke-through, feet on the floor (soles +2.1 mm), gaze on the bottle/camera, mouth moves with the voice.
- [PASS] G6 This list.

## G2 HG_GATE summary (final run 50339878720, gate=1, 240 rows)
| Check (every frame, every character) | Worst value | Limit | Result |
|---|---|---|---|
| Planted feet slide (mm) | 0.0 (Sam, hook_sam, t=0.0) | 10.0 | PASS |
| Joint jump per frame, body (deg) | 3.99 (Sam, sam_six, t=1.917) | 8.0 | PASS |
| Joint jump per frame, fingers (deg) | 2.47 (Sam, sam_six, t=1.75) | 8.0 | PASS |
| Reversed elbows (frames) | 0 | 0 | PASS |
| Reversed knees (frames) | 0 | 0 | PASS |
| Hand / finger / forearm inside torso (mm) | 0.0 (Sam, hook_sam, t=0.0) | 3.0 | PASS |
| Finger inside held prop (mm) | 0.0 (Sam, hook_sam, t=0.0) | 3.0 | PASS |
| Hand / finger inside a desk prop (mm) | 0.0 (Sam, hook_sam, t=0.0) | 3.0 | PASS |
| Grip contact gap (mm) | 3.3 (Sam, sam_six, t=2.083) | 5.0 | PASS |
| Bottle mouth to lips gap (mm) | 1.8 (Sam, hook_sam, t=0.167) | 5.0 | PASS |
| Shoe sole to floor, lowest (mm) | 2.1 (Sam, hook_sam, t=0.0) | -5.0 | PASS |
| Shoe sole to floor, lowest R (mm) | 2.1 (Sam, hook_sam, t=0.0) | -5.0 | PASS |
| Shoe sole to floor, highest L (mm) | 2.1 (Sam, hook_sam, t=0.0) | 5.0 | PASS |
| Shoe sole to floor, highest R (mm) | 2.1 (Sam, hook_sam, t=0.0) | 5.0 | PASS |
| Wrist twist (deg) | 49.9 (Sam, sam_six, t=1.75) | 60.0 | PASS |
| Seated elbow splay (deg) | 35.6 (Sam, sam_six, t=2.083) | 40.0 | PASS |
| Fingertip bone vs desk top (mm, lowest; skin = bone - 8) | n/a | 5.0 | - |
| Skin showing through clothes, on camera (skin vertices) | 0 (Sam, hook_sam, t=0.0) | 0 | PASS |
| Skin showing through clothes, on camera, deepest (mm) | 0.0 (Sam, hook_sam, t=0.0) | 1.5 | PASS |
| Hand inside trousers / shirt (mm, cloth above the hand skin) | 0.0 (Sam, hook_sam, t=0.0) | 3.0 | PASS |

Info: skin through clothes incl. hidden spots (armpit, under the desk): worst 5 vertices (hook_sam, t=0.0).
Info: HG clip metric with the skin masks OFF (hidden skin counted): worst 0.0701 (Sam, sam_radio, t=22.458); the old 0.05 rule.

frames x people gated: 240; G2 PASS

## Render
- Full render: run 50339878720 (commit fc82b04), samples 24, 100 %, 20 shards.
- Patch: run 50361731269 (commit d6108216), frames 183-216 (blood2 shot) re-rendered on top of the full run. Bug found at the final check: blood2 had no blood-model keys and rendered near-black. Fixed and re-checked.
- Label fix round (owner review 19 Dec): SALT is drawn 2.5 cm from the lens, in front of the drops (run 50424141308, frames 200-216); DRINK WHEN THIRSTY is moved to Y 0.925, above Sam's hair and the bottle, inside the 90 % title-safe area (run 50424155168, frames 574-611); finish run 50430669376 (code 5dddc57). Every letter is readable on every frame.
- Final mp4: KindaWild_water.mp4, 1080x1920, 24 fps, 25.5 s, md5 d2172f456057f9f75a197a16d5f17487 (was ba1ed890 before the label fix).

## Preflight (kw_preflight.py)
- All PASS except "C loop gap 20.0" (end frame is the same drink action from a wider angle; the hook gate's own loop check passes at 21.7 <= 55).
- Voice at 0.00 s, -14.2 LUFS, -3.2 dBTP, 6.7 cuts per 10 s, no black frame after the patch.

## Hook gate (kwhook.py): automated items OK
- f0000 -> f0012 MAE 21.1; 0-1 s / 1-2 s change 52.7 / 53.2; graded luma 0.55, saturation 0.36; LOOK items checked by eye: Sam + bottle fill the frame, full-bleed, no rig lines, last frame echoes frame 0.

## Transcript (86 words, matches the script)
What if you drank 6 liters of water in 3 hours? Your kidneys can only flush out about 1 liter an hour, the rest piles up in your blood and waters down its salt, so water rushes into your cells, and they swell up like balloons. Your muscles have room to stretch, but your brain is trapped inside your skull, first a headache, then confusion, seizures, and it can kill. A woman died like this after a radio water contest, so just drink when you're thirsty.

## Known issues (info only)
- Hidden armpit sleeve vertices (worst 5, not on camera).
- HG clip metric with masks off 0.07 (counts hidden skin; info).
- No whoosh sounds. No AI label. Poll is text only (in copy.md); no poll images made.
