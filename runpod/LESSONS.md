# RunPod lessons (8 Dec 2026)
- Bottleneck is per-frame CPU scene setup (~25 s, characters rebuilt every frame); GPU draws 128 samples in ~3 s.
- Always pass `blender -t N` (TH env, default 3). Without it 18 copies each spawned ~96 threads: 80% idle, mostly system time.
- Pick the GPU with the most vCPUs: POST /v2/pods gpu.minVcpuCountPerGpu (24 got a 4090 Secure with ~54-core quota, 57 GB RAM).
- 18 copies filled 23/24 GB VRAM and 94% RAM -> ~7 frames/min, 732 frames ~105 min. Do not add copies past memory.
- Community 4090 had cuInit errors; script now fails fast on NO GPU.
- Never pkill kw_pod.sh (restarts container). To restart renders: rename runpodctl, kill blenders, relaunch.
- NEXT (biggest win): build characters once and reuse per frame (cache built scene .blend), skip frames already on disk, then ~30 copies x 2 threads or fewer copies on one card.
- Add a network volume with Blender + MPFB + cast to skip the ~4 min setup.
