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
