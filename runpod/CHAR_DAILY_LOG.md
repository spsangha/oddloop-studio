# Kinda Wild daily character fix log

Owner rules (18 Dec 2026): fix ONE body part per run, never a batch, biggest gap first; HumGen controls only (HGSET overrides, HG sliders, HG hair, HG outfits), one change per test; must look like a real 3D human, clothes included; checked against HumGen, no owner approval needed.
Each run: free sandbox test -> `DRYRUN=1` of runpod/char_fix_pod.sh -> balance, cap = min(US$0.30, balance - 0.05), under US$0.05 rent nothing -> ONE pod (RTX 4090 community first, then L40S, then others) -> 6 views 1080x1920 before vs after at the same light -> Lab lock (skin dE <= 6 and |dL| <= 5, hair/brows dE <= 8) -> save if better, else keep old and log why.
One command: `SLUG=named_<Name> FIX=runpod/<fix script>.py DRY_HDRI=<local studio_small_09_2k.hdr> bash runpod/char_fix_run.sh` (scripts: char_fix_run.sh, char_fix_pod.sh, char_fix_render.py, char_fix_lab.py, char_fix_brows.py).

## Movement first (owner 18 Dec 17:50 HKT: "Most of our error is on character movements")
From 19 Dec, movement gaps rank above appearance gaps. First run builds the "Movement gap list" from the last 14 days of Short frame checks and rejections, then fixes ONE movement per run: HG pose/clip library first, then free commercial-use mocap (CMU, Quaternius CC0) retargeted to the HG skeleton, then free video-to-motion from a real reference; IK only for contacts. Per-frame gate: foot slide < 1 cm, no body/clothes/prop penetration, no reversed elbow/knee, joint jump < 8 deg/frame, contact gap < 5 mm, wrist twist < 60 deg. Output: 2-4 s before/after clip from 2 angles plus an 8-frame contact sheet. Save each fixed motion to assets/hg_pose and HG_POSE_METHOD.md for every future Short.

## Ranked gap list (whole cast, 18 Dec 2026; work down this list, one per run)
| # | character | part | gap | status |
|---|---|---|---|---|
| 1 | Ben | eyebrows | ginger-orange brows under near-black hair (brow-to-hair dE 36; preset brows 1.8975/0.90 left when hair set to 0.45) | FIXED 18 Dec |
| 2 | Ben | clothes fit | HG skinny jeans and tee look painted on, no folds (also Remy, Maya, Ruth trousers) | next |
| 3 | Sam (Cole, 55) | facial hair | jet-black moustache under light-grey hair | open |
| 4 | Remy | skin | glossy, oily sheen | open |
| 5 | Ruth | hair | smooth grey helmet, no strand separation or visible scalp | open |
| 6 | Ben | skin | strong nose / T-zone shine | open |

## Log
| date | character | part fixed | before/after sheet path | cost | balance |
|---|---|---|---|---|---|
| 2026-12-18 | Ben | eyebrows: HG eyebrows lightness 1.8975->0.45, redness 0.90->0.5772, hue 0.50->0.5127 (= head hair). Lab: skin dE 0.0 dL +0.0, hair dE 0.0, brow strands to hair dE 34.1->28.8. PASS, saved as default (kw-assets studio named/Ben.blend + slots/m_young_caucasian.blend) | /home/user/workspace/kindawild/char_fix/2026-12-18_ben/KW_Ben_brows_before_after_2026-12-18.jpg; kw-assets studio/char_fix_2026-12-18_ben/ | US$0.03 (RTX 4090 community, US$0.34/h, 438 s; balance 3.3235 -> 3.2951) | US$3.30 |
