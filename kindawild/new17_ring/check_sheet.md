# NEW17 ring — check sheet (Sun 20 Dec 2026 build, Mon 21 Dec "Body Wild" slot)

## Gate tick list (owner rule 19:20)
- [PASS] G1 Movement source: seated Maya is driven by the recorded HG clip HG_Sitting_Idle_Loop (CC0 Quaternius UAL mocap, HG retarget) for body and free hands. Standing Howard keeps the kit's standing pose with relaxed hanging arms (KW_HG_HANG_CURL 0.3, KW_HG_HANG_TILTS 15); he has no scripted arm gestures, so no hand-keyed motion is shown. IK is used for contacts only (feet, Maya's forearm on the armrest in maya_sieve). Nobody holds or grips a prop on camera (19 Dec lesson: the grip fix runs only at 14:00 today), so hands are relaxed, resting or out of frame in every shot.
- [PASS] G2 Per-frame numbers: 693 frames × people, every frame of the film, all checks PASS (table below). Worst: body joint jump 3.5°, fingers 0.59°, soles −1.0 mm, wrist twist 38.5° (Howard), seated elbow splay 24.7°, no reversed joints, 0 mm penetration.
- [PASS] G3 Character look: cast tag hg-18dec (latest saved default), Lab-locked Maya and Howard, KW_HG_MOTION=1.
- [PASS] G4 Continuity: same tee, glasses, coat and hair across all shots. FIXED in the final check: a one-frame X-ray flicker at the start of every 6-frame render process (frames 0, 24, 30, 36, 42, 142, 173, 207, 242, 277, 336, 346, 580, 589, 623, 677). Cause: kwrun placed the key and rim lights from the previous frame's pose, so the first frame of each process lit the X-ray body from the studio origin (darker ghost look). Fix: `ep.relight_after_pose = True`, then those 16 frames were re-rendered and merged. Final per-frame scan: no single-frame spikes, no bright or dark first frame after any cut, frame 0 → 1 diff 1.9.
- [PASS] G5 Full-size frames checked (faces and hands at every action and label change): f12, 34, 48, 54, 60, 81, 88, 115, 123, 151, 166, 200, 216, 252, 261, 291, 293, 315, 320, 330, 345, 349, 373, 389, 425, 440, 475, 490, 500, 508, 512, 515, 526, 534, 562, 566, 589, 605, 641, 653, 684, 686, 692. Eyes on target, glasses seated, mouth moves with the voice, no label over any face, captions on the chest, hands out of frame (Maya's forearm rests on the armrest in maya_sieve). f515 is the one-frame zoom-blur cut transition (post effect, silent).
- [PASS] G6 This list.

## G2 HG_GATE summary (merged rows: full run + 5 patches + 2 still runs, gate=1, 693 rows)
| Check (every frame, every character) | Worst value | Limit | Result |
|---|---|---|---|
| Planted feet slide (mm) | 0.0 (Maya, ring_hook, t=0.0) | 10.0 | PASS |
| Joint jump per frame, body (deg) | 3.5 (Maya, model_eso, t=10.917) | 8.0 | PASS |
| Joint jump per frame, fingers (deg) | 0.59 (Maya, maya_joke, t=4.125) | 8.0 | PASS |
| Reversed elbows (frames) | 0 | 0 | PASS |
| Reversed knees (frames) | 0 | 0 | PASS |
| Hand / finger / forearm inside torso (mm) | 0.0 | 3.0 | PASS |
| Finger inside held prop (mm) | n/a (no held props) | 3.0 | - |
| Hand / finger inside a desk prop (mm) | 0.0 | 3.0 | PASS |
| Grip contact gap (mm) | n/a (no grips) | 5.0 | - |
| Shoe sole to floor, lowest (mm) | -1.0 (Maya, maya_gasp, t=1.875) | -5.0 | PASS |
| Shoe sole to floor, highest (mm) | -1.0 | 5.0 | PASS |
| Wrist twist (deg) | 38.5 (Howard, doc_tear, t=21.458) | 60.0 | PASS |
| Seated elbow splay (deg) | 24.7 (Maya, maya_joke, t=3.167) | 40.0 | PASS |
| Skin showing through clothes, on camera (skin vertices) | 0 | 0 | PASS |
| Skin showing through clothes, on camera, deepest (mm) | 0.0 | 1.5 | PASS |
| Hand inside trousers / shirt (mm) | 0.0 | 3.0 | PASS |

Info: skin through clothes incl. hidden spots: worst 29 vertices (model_int, hidden under the X-ray glass shell, not on camera).
Info: HG clip metric with the skin masks OFF: worst 0.0432 (under the old 0.05 rule).

frames x people gated: 693; G2 PASS

## Render (GitHub Actions only, render_kw.yml, samples 24, 100 %)
- Full render: run 50566590389.
- Patches: 50587026026 (24-72), 50587034771 (106-142), 50587043094 (416-466), 50587051031 (553-580), 50589471281 (632-677).
- Flicker fix (code 30549c7, relight_after_pose): stills run 50595561806 (16 frames), stills run 50597092923 (24, 30, 36, 42 with the hook look matched to the neighbours), merge/finish run 50597674412.
- Final mp4: KindaWild_ring.mp4, 1080x1920, 24 fps, 28.875 s, 693 frames, md5 8211b4c19851f2333c3190afba96f414.

## Preflight (kw_preflight.py): PREFLIGHT PASS
- Every item PASS. Loop gap 3.7 (was 34.2 before the flicker fix, because the last shot's first frame was a dark one). Voice at 0.00 s, -14.2 LUFS, -3.8 dBTP, 6.2 cuts per 10 s, darkest frame 86.

## Hook gate (kwhook.py): automated items OK
- Hook names the injury in 8 words; voice onset about 12 ms; 8 words in 0-3 s; 3 cuts in 0-3 s; inside the body from frame 0; physical thud at 0 ms, no whoosh; f0000 -> f0012 MAE 16.3; 0-1 s / 1-2 s change 65.3 / 94.8; loop MAE 4.3; graded luma 0.52, saturation 0.39. LOOK items checked by eye on hook_sheet.jpg: the ring fills the frame on frame 0, full-bleed, no rig lines, last frame echoes frame 0.

## Transcript (91 words, matches the script)
She swallowed her best friend's four-carat engagement ring. As a joke over drinks, she put it in her mouth, sipped some wine, and it slipped down. Small and smooth, it slid through her food pipe, stomach and intestines. The X-ray found it down near her pelvis. Most swallowed things pass within a week, but sharp ones, batteries and magnets can tear or burn the gut. She caught every toilet trip in a kitchen sieve, and three days later, it came out. She scrubbed it with dish soap and gave it back.

## Known issues (info only)
- Peer study: yt-dlp was blocked on the runners ("Sign in to confirm you're not a bot"), so timed transcripts came from the public Shorts pages and keyframes from the cover thumbnails (peer_study.md).
- No whoosh sounds. No AI label. Poll is text only (in copy.md); no poll images made.
