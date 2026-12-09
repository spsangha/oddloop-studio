# Character complete finish - reusable command for every Kinda Wild character
Owner 9 Dec 2026 21:46: "Save commands for remaining characters as well so we can reuse".
Method proven on Ben (v2 9 Dec, v3 in progress): runpod/BEN_FINISH.md + LESSONS.md. Scripts: ben_finish.py (build once), ben_finish_render.sh (18-view queue), ben_finish_pod.sh / ben_finish_run.sh (one-pod runner), ben_finish_sheet.py, ben_v3.py (face/hair/brows/jeans pass). These are being made generic with CHAR=<slot> (see "Generic scripts" below).

## Characters
| Name | Slot / file (kw-assets humgen/cast) | Look notes | Status |
|---|---|---|---|
| Ben | m_young_caucasian.blend -> _v2, _v3 | young man ~25, short brown hair, teal KINDA WILD tee, light jeans, brown shoes | v2 done, v3 running |
| Maya | f_young_hispanic.blend | woman ~28, ~166 cm, dark brown hair tied back (bun/ponytail), own outfit per cast_master | next |
| Howard | m_old_caucasian.blend | older man, grey hair, own outfit per cast_master | after Maya |
| Ruth | (not built) | woman ~70, see kindawild/cast/cast_plan.md | build straight to finished standard when a script needs her |
| Sam | (not built) | second man, darker skin, short black hair, green scrubs (doctor) | same |

## The one command (give this to a helper, change NAME and SLOT)
Finish <NAME> completely (slot <SLOT>) exactly like Ben: read runpod/CHARACTER_FINISH.md, runpod/BEN_FINISH.md and runpod/LESSONS.md fully. Step 1 photoreal AI target of <NAME> from the current renders (internal only, never publish). Fix ALL: skin (warm uneven tone, pores at 1080p, redness, no plastic shine), eyes (cornea refraction, wet line, less bright sclera), hair (thin tapered strands, many children, scalp visible, Principled Hair melanin), brows (match hair, single hairs), hands and nails (natural free edge, real grip contact), clothes (real fabric maps, seams, stitching, natural fit and folds), shoes, real CC0 HDRI light and set, everything in frame real. Sandbox low-res tests + full-res crops, up to 3 self-check rounds vs AI target, real photos and Zack frames (/tmp/zref, internal). Then ONE RunPod run on the best GPU (H100 SXM Secure first), build once, 18 views 1080x1920 512 samples + 2 face close-ups at 2x, GPU warm-up during upload, GPU near 100%. Budget about US$3, keep at least US$2 balance, download before terminate, confirm no pods. Save <SLOT>_v2.blend + maps to kw-assets (private, branch studio), sheets to studio/<name>_finish_<date>/, code + LESSONS to oddloop-studio runpod-gpu, update kit/cast_master.md + kit/NOW.md, run bash kit/backup_knowledge.sh. Not default until the owner approves. Report once: sheets, PASS/FAIL per item, gaps, time, cost, balance, commits.

## Generic scripts
Run: `CHAR=<slot> NAME=<Name> bash runpod/char_finish_run.sh` (one command: sandbox build check, one pod, 18 views, download, terminate, sheet, save). Until char_finish_run.sh exists, use the ben_finish_* scripts with the slot path changed.

## Rules (all characters)
One pod at a time; download BEFORE terminate; never pay or top up; HumGen licence: models and textures stay private; no whoosh irrelevant; owner approves each master sheet before first use in a Short.

## Free dry run before every paid pod (owner 9 Dec 22:23, after the pod-1 loss)
Before renting, run the EXACT pod script in the sandbox (or a GitHub Actions job) with DRYRUN=1: tiny resolution, 8 samples, 1 view, CPU. It must (1) load the built scene with all worlds/materials present, (2) render 1 frame, (3) write the status file, (4) serve the download, (5) exercise the self-remove timer logic without removing anything (print the command instead). Any failure = fix first, no pod rented. Log the dry-run result in the report.

## Generic one-pod runner (Ben v3, 9 Dec 2026)
`CHAR=<slot stem> NAME=<Name> bash runpod/char_finish_run.sh` (DRY=1 = no pod). STAGE auto: v2 from the base cast, v3 (face/hair/brows/jeans pass, runpod/ben_v3.py) when `<CHAR>_v2.blend` exists.
Step 1 is ALWAYS the free pod-script dry run: `DRYRUN=1 W=<sandbox dir> bash runpod/char_finish_pod.sh` with local repo/Blender/textures, CPU, 1 view, 8 samples, 4% res; it checks build -> saved scene (SCENECHK worlds >= 2) -> 1 frame -> status file -> drop-server upload + download -> self-remove timer (printed, never run). Fail = exit 3, no pod.
Then: cap = min(CAP 3.00, balance - KEEP 2.00); ONE Secure pod (H100 SXM -> H200 -> RTX 6000 Ada -> L40S -> H100 PCIe -> 4090; 32/24/16 vCPU); build once, one GPU warm-up frame, 6 workers (+ more if GPU < 85%), 20 views (18 + 2 face close-ups at 2x); download, terminate, confirm no pods, save to kw-assets studio/<name>_<stage>_finish_<date>/.
Dry-run tested on Ben: PASS (build 33 s, worlds kw_canary_wharf|kw_cayley_interior, mats 16, upload/download 200/200, timer printed).

## Anti-mistake rules (owner 10 Dec 00:37 "Why you are making mistakes again and again?", after v3 skin-tone overshoot)
1. Free tests use the EXACT final light (same HDRIs, AgX, exposure) and judge FULL-face + FULL-body views, never crops alone.
2. One change per test image; never stack face+hair+brows+clothes untested.
3. Measured lock: sample mean Lab of forehead/cheek skin, hair, brows from the approved reference render; FAIL automatically if skin dE>6 or L drifts >5 (hair/brows dE>8). Script prints the numbers.
4. Separate check against these fixed rules, not the maker's opinion.
5. Owner sees the free full-view test sheet and approves BEFORE any pod is rented.

## Pure Human Generator baseline and "HumGen tools only" method (owner 10 Dec 01:21 / 01:35)
Goal: the best result Human Generator itself can give (we paid for it), not a copy of the AI image and not our overrides.
- `bash runpod/hg_best_run.sh` = free DRYRUN of `hg_best_pod.sh`, then ONE H100 SXM Secure pod. The pod downloads the HumGen V4
  packs (kw-assets release humgen-v4) over 5-minute signed links (no token leaves the sandbox), installs the add-on, builds with
  HumGen's API (`hg_best.py`) and renders `hg_render.py` (CC0 Poly Haven studio_small_09 HDRI, AgX, grey floor, 85 mm face front,
  85 mm 3/4, 50 mm full body, 1080x1920, 512 spp). `hg_sheet.py` makes the comparison sheet.
- HGMODE=pure: Nico preset, age 26, Short Side Part (Ben's HG hair, lightness 0.45), no face hair, HG Casual Weekday + HG leather
  sneakers, 4K Male 03 skin set, HG SSS on, HG accurate (Cycles) hair shader, hair quality high, HG A-Pose. Nothing of ours.
- HGMODE=best: pure + HumGen controls only (HGSET json overrides): hairstyle from the HG pack (Pixie Messy / Short Combed),
  HG "Hair length" (child_length 0.9), skin cavity 0.25, normal 2.0, roughness 1.3, freckles 0.06, splotches 0.18, age wrinkles
  0.15, age colour 0.05, beard shadow 0.35, moustache shadow 0.3, 1-click expression happy_smile at 0.3.
- HGMODE=v31: our m_young_caucasian_v3_1 with exactly what ben_finish does at render time (true-res maps from humgen/tex, kit
  Tone 0.55/Red 0.75/Sat 1.6), same pose and light, for a fair comparison.
- Steps after approval (one change per test, on the pod): 1 hairstyle + HG hair length, 2 face shape with HG face sliders,
  3 skin with HG skin/age sliders, 4 camera/light. Only HG controls; no BF_* or KW_STUDIO edits unless the owner asks.
