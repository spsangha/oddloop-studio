# Ben studio test - full brief (9 Dec 2026)
Goal: show the owner, side by side, Ben as he renders in daily Shorts (NOW) and Ben with studio detail (STUDIO), same shots.
Shots (ep_castsheet.py tiles, Ben only): T2 standing 3/4, T5 face front, T6 face 3/4, T7 profile, T9 smile, T12 worry,
T13 mouth open, T15 right hand, T16 left hand.  Frames 27,81,99,117,153,207,225,261,279.
NOW    = cast-v1.3, 128 samples, KW_STUDIO=0 (what posts today).
STUDIO = KW_STUDIO=1 (heads_hg._studio): render-only subdivision level 2 on the body (smoother knuckles, fingers, jaw and
         ears; viewport off so code reads keep the base mesh), hair/brow/lash children x1.6 and smoother strands, clothes
         subdivision 2, 512 samples.  4K skin, normal and pore maps are already on (cast v1.3 true-res).
Machine: one Secure GPU pod, most vCPUs first (32 -> 24 -> 16), 4090 first.  6 Blender copies, 8 threads each.
Single command: bash runpod/ben_studio_run.sh  (create pod -> upload cast -> wait in one loop -> download -> DELETE pod ->
sheet -> save stills + sheet to kw-assets studio/ben_2026-12-09).
Pass check (by eye, at full size, every tile): hands - knuckles round, no faceting, nails visible, fingers separate;
face - no plastic shine, pores at close range, eyes wet, lashes and brows full; hair - no gaps at the hairline;
no new problems (clipping, dark artefacts, noise).  Owner judges the difference.
Next if it passes: make KW_STUDIO the default for close-ups (face/hand shots) in daily Shorts, then Maya.
