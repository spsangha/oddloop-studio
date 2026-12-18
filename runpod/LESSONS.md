# RunPod lessons (8 Dec 2026)
- Bottleneck is per-frame CPU scene setup (~25 s, characters rebuilt every frame); GPU draws 128 samples in ~3 s.
- Always pass `blender -t N` (TH env, default 3). Without it 18 copies each spawned ~96 threads: 80% idle, mostly system time.
- Pick the GPU with the most vCPUs: POST /v2/pods gpu.minVcpuCountPerGpu (24 got a 4090 Secure with ~54-core quota, 57 GB RAM).
- 18 copies filled 23/24 GB VRAM and 94% RAM -> ~7 frames/min, 732 frames ~105 min. Do not add copies past memory.
- Community 4090 had cuInit errors; script now fails fast on NO GPU.
- Never pkill kw_pod.sh (restarts container). To restart renders: rename runpodctl, kill blenders, relaunch.
- NEXT (biggest win): build characters once and reuse per frame (cache built scene .blend), skip frames already on disk, then ~30 copies x 2 threads or fewer copies on one card.
- Add a network volume with Blender + MPFB + cast to skip the ~4 min setup.

# Ben finish v2 lessons (9 Dec 2026)
- Saving a built scene drops datablocks with no users: the second world (indoor HDRI) vanished from ben_scene.blend and every
  render failed in 1 s. Set `use_fake_user` on spare worlds/objects before `save_as_mainfile`. Test "build, then render from the saved file" in the sandbox.
- Never `pkill` a self-remove timer written as `( sleep N; runpodctl remove )`: killing the sleep runs the remove at once (pod 1 lost after 3 min, ~US$0.23).
  Write it as `sleep N && runpodctl remove`. Also `pkill -f 'text'` inside a pod exec matches the exec's own bash command line.
- POST /v2/pods/{id}/exec with {"command":["bash","-c","..."]} works for live inspection (logs, nvidia-smi) without SSH.
- GET /v2/pods/{id} price field is `cost` (US$/h). Secure H100 80GB HBM3 (32 vCPU) came first at US$4.39/h; Ada cards had no stock at 32 vCPU.
- Blender 4.2 OptiX on H100: first "Loading render kernels" took ~5.5 min (GPU 0 % meanwhile). Budget for it, or render one tiny warm-up frame first,
  then start the parallel copies. After warm-up 6 copies x 16 threads kept the H100 at 100 % using ~30 GB VRAM, 5 % RAM.
- 1080x1920, 512 samples, OptiX denoise, hair + SSS: ~60-120 s of sampling per view with 6 copies sharing the card.
- Grip: fit the bottle INSIDE fixed natural finger curls (circle through the middle-finger segment mid-points minus 9.5 mm), not curl-until-touch.
- Hair: HumGen side-part SIMPLE children sit in 1 cm clumps (helmet look); child_radius 0.024 gives natural volume. INTERPOLATED loses volume and makes strays.
- 26 object-texture-coordinate groups overflow the Cycles SVM stack (black skin): store nail/crease frames as vector attributes instead.
- Result 9 Dec: pod 2 (H100 SXM, 256 cores) ran 788 s = ~US$0.96: setup 30 s, build once 5 s, kernel warm-up ~330 s, 18 views in 733 s total.
  Pod 1 (lost to the timer bug) ~3 min = ~US$0.23. Next time: warm the OptiX kernels with a 16x16 frame during the upload.
- Honest look vs AI target: skin still too smooth/pale at 1080p (pores invisible), brows too red and solid, jeans too skinny/smooth,
  free nail edge too white (French-manicure look), pinky squashes into the bottle. Fix these before v3.

## Ben v3 pod run (9 Dec 2026, pod p7zd0r1yg5engk, H100 80GB HBM3, 1302 s; list price 1302 s x US$4.39/h = US$1.59, actual balance drop US$1.41 (7.02 -> 5.60))
- Free pod-script dry run (DRYRUN=1) PASSED twice before renting; real run had zero script errors (build 5 s, SCENECHK 2 worlds/16 mats, warm-up 345 s, 6 workers at 100% GPU / 45 GB, 20 views in 1246 s).
- 2x face close-ups (2160x3840) with 3x hair took ~890 s each; they start first, so they set the wall time. Next time: render them at 1.5x or give them 2 workers' worth of samples budget.
- Sandbox face crops UNDER-predict tone shifts: Tone 0.2 looked fine in a small crop but the full-light renders came out far too dark/orange. Judge skin tone on a low-res FULL face view with the real world light, not a crop.
- 3x hair children made the hair denser and smoother, not more textured. Texture needs clump noise / fewer children, not more.
- Generic runner: CHAR=<stem> NAME=<Name> bash runpod/char_finish_run.sh (DRY=1 = no pod).

## Ben v3.1 live session (10 Dec 2026, pod k8ezq2d2gysulj, H100 SXM, SESSION=1)
- One pod for tests AND finals: warm-up during upload 337 s; each 4-view test (face front, 3/4, full body, hair) at 128 spp / 50% = 27-58 s on the GPU. 10 tests in ~12 min.
- RunPod exec kills child processes when the call returns: detach remote jobs with `setsid nohup ... < /dev/null & disown` (first launch lost 3 tests). Parallel exec calls must not share one JSON file (race) - mktemp per call.
- 4 tests in parallel on one H100 dropped a 2x view; keep to 2-3 parallel tests.
- Lab lock (char_lab.py) caught v3 at skin dE 19.8; v3.1 dE 1.3. HG hair 'Lightness': LOWER = darker (brows 0.6 dark brown, 4.0/6.0 pale). Clump 0.35 + noise 0.6 = flyaway tuft; 0.15/0.25 safe.
- The 20-min approval wait does not fit a US$3 cap on an H100 together with tests + finals (~44 min guard); ask for approval early or budget the wait.

## 10 Dec 2026 - pure HumGen pod
- A bare `wait` in a pod script also waits for the self-remove timer subshell and the OptiX warm-up: the pod sat idle after the
  pack downloads. Always `wait $PIDS`. The DRYRUN could not catch it (its timer is 3 s, and the download branch is pod-only).
- `pkill -f "<text>"` inside a RunPod exec kills the exec's own `bash -c` (its command line contains the text) and, if the text
  matches the container's start command, restarts the container. Never pkill by a pattern that appears in the exec command.
- `gh auth token` cannot be used with plain curl here (401). A signed release-asset link comes from
  `GH_DEBUG=api gh api -H 'Accept: application/octet-stream' repos/<o>/<r>/releases/assets/<id>` (read the `< Location:` line,
  kill gh at once); the link lives ~5 min, so make it right before the upload.
- Our cast blends pack HumGen maps at 1k; ben_finish only swaps back the files in humgen/tex (skin colour/normal/cavity, teeth,
  aged layer). Eyes, freckle/facial-hair masks and HG clothing maps stay 1k in every v2/v3 render.
- HumGen's default hair shader is "fast" (Eevee-safe), which renders near-black in Cycles at lightness 0.45; the guide says the
  "accurate" shader is the realistic one for Cycles.
- Sandbox RAM (7 GB) runs out with 4 Blender renders: render 2 blends at a time (same on the H100).

## 12 Dec 2026 - HG cast check pod (z3vhh7zny0zk9g, 223 packs, ~US$11.06)
- The pod CPU quota starves Cycles' OptiX kernel warm-up while 8 Blender builds run: SIGSTOP the builds until warm-up ends.
- The RunPod HTTP proxy answers Python urllib with 403: fetch with curl (hg_cast_sync.py does).
- `pkill -f` self-matches the exec command: run every pod script through px.sh (base64, no text on the command line).
- The H100 GPU, not the CPU, is the bottleneck: 8 render workers finish about as fast as 4.
- The pod exec API rejects command[2] longer than 4,096 chars: PUT bigger scripts to the drop (`$U/up?n=`) and run them.
- curl downloads through the proxy can stop short with exit 0 (epslots.tgz 49.97 of 51.65 MB): always check size + md5.
- Slots saved on the pod keep EXTERNAL HG map paths (//../hg/content/...) and render magenta off the pod: run
  runpod/hg_slot_pack.py (pack every map, >1024 px down-sized; true-res skin/teeth/aged maps into humgen/tex) before any
  render_kw use. Cast tag hg-12dec is unpacked (do not use); hg-12dec2 is the packed one.
- `out?n=` on the drop server serves flat names only (no sub-folders).

## 13 Dec 2026 - HG face bones and scale (NEW9 clamp)
- Human Generator ships jaw, jaw_upper, eyeballs, breasts and toes with inherit_scale NONE. heads_hg fits each HG human to the kit with a global scale; for Ruth (0.877) the teeth and eyes stayed full size, so the incisors sat 11 mm proud and covered her lips in every expression. Fix in heads_hg.graft: all deform bones get inherit_scale FULL after the fit pose (facs_control untouched). Any HG slot with scale far from 1.0 showed it; Howard (1.015) did not.
- Debug route that found it in 15 min, free: local Blender render of one face frame, KW_FACEDBG=save to dump the posed .blend, then measure incisor front vs lip front in the raw cast blend vs the posed blend.
- heads_hg belly-touch: when there is no 'SHIRT' mesh use the outermost ray hit over all outfit meshes.
- kwkit item rz is in degrees. Long thin props (16 cm clamp) read best turned 90 deg with high top-down cams (55-60 deg) in portrait.
- Red labels go dim on the dark x-ray set; use yellow there. ep.counter_dk = True makes counters follow ep.label_dk.
- Daily char fix 18 Dec (Ben brows): the whole one-pod run (packs 42 s, build 33 s, 12 views 1080x1920 at 512 spp, about 20-30 s each) took 438 s on a community RTX 4090 = US$0.04. Rebuild on the pod from the HG packs with hg_cast.py HG_NOVAR=1 rather than uploading packed blends (sandbox disk is ~200 MB).
- HG brow colour is separate from head hair: changing hair lightness in a preset leaves the preset's eyebrow lightness/redness, so brows go ginger under dark hair. A centre-of-brow Lab ROI mostly reads skin between strands; measure the darkest 20% of brow pixels (34.1 -> 28.8 to hair) and judge the crop.
- In the pod polling loop, grep for the pod's own status lines only; the dry-run log line contains "download 200".
