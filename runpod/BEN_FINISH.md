# Ben complete finish (owner order 9 Dec 2026 20:27 HKT) - one brief, done right first time

Owner words: "Complete Ben completely" / "it must look like real 3d human nothing less" / "Everything need to match real human, cloths etc. too" / "Everything not just these" / "don't keep checking".
Goal: a FINISHED Ben master that reads as a real human from every side at phone and close-up size, at least equal to Zack D. Films characters. Saved once, reused in every Short with no rebuild.

## Start state (9 Dec test, kw-assets branch `studio` 189aae4, folder studio/ben_2026-12-09)
- Source: /tmp/kw-assets/humgen/cast/m_young_caucasian.blend (HumGen, HG_Body 25,286 verts, 4K textures, hair_short_fade 1000 guides x150 children). Code: /tmp/osr (repo spsangha/oddloop-studio, branch runpod-gpu) loop/kw/heads_hg.py (`_true_res`, `_studio`, `_drape`), loop/kw/ep_castsheet.py.
- KW_STUDIO (subsurf 2, hair x1.6, 512 samples) = small gain only. Faults seen: waxy over-shiny skin + white specular streak on left cheek (f0081), flat eyes, helmet-like hair, rubbery fingers + nails barely visible, plain tee/jeans with no weave or real folds, flat blue backdrop, smeared stretched floor texture (f0027). Per-frame character rebuild cost ~3.5 min/frame.

## Work list (all must pass)
1. Skin: find and remove the cheek streak (check clearcoat/wet layer, normal map seam, flipped normals). Roughness map with zones (T-zone ~0.35, cheeks ~0.5, lips wetter), specular ~0.35-0.4, random-walk SSS with real skin radius, tiled micro-normal pores at close range, colour variation (redness at nose, ears, cheeks, knuckles, elbows), fine vellus hair if cheap. No plastic look.
2. Eyes: cornea IOR ~1.376 with refraction, wet tear line and caruncle, soft eyelid shadow, natural catchlight, lashes separated.
3. Hair: Principled Hair BSDF (melanin brown, slight random), render children x3+, root-to-tip taper, a few flyaways, natural hairline density. Brows strand-level.
4. Hands: real fingernails (geometry or proper material: glossier than skin, lunula, lighter free edge), knuckle creases, natural relaxed finger pose (no rubber bends), check every joint at rest and gripping.
5. Clothes: tee = cotton jersey knit (CC0 normal+roughness from Poly Haven/ambientCG), sheen, ribbed collar, hem stitching, settled cloth folds; jeans = denim twill texture, seams, rivets/stitch, slight fade, natural knee/hip folds; shoes = leather/canvas with real laces and soles. "KINDA WILD" print must look printed on fabric.
6. Light and set for the check sheet: CC0 HDRI (Poly Haven) outdoor and indoor, AgX view, soft key + rim; no flat blue. Floor with correct texture scale (no smearing). Everything in frame must look real (owner: "Everything not just these").
7. Build ONCE, render all views from that one build (no per-frame rebuild). Views 1080x1920, 512 samples + denoise: front, back, left, right, 3/4, face close, hands close (relaxed + gripping), clothes close. 9 images.

## Self-check (no owner checks in between)
- FIRST make the target: generate a photoreal AI image of Ben (same face, hair, teal KINDA WILD tee, light jeans, brown shoes; front + 3/4 + face close + hand close) from /tmp/bs/now/f0081.png and f0027.png as references (owner 20:28: "You can generate ai image for Ben for comparison"). Internal target only, never published. Match the renders to it.
- Compare each view with real human photo refs (download CC0/Unsplash portraits for INTERNAL comparison only) and Zack frames in /tmp/zref (INTERNAL ONLY, never publish). Tick each work-list item PASS/FAIL. Up to 3 fix rounds on your own. Do cheap material tests at low res in the sandbox Blender /tmp/blender-4.2.3-linux-x64 first; use RunPod only for the finals.

## RunPod rules
- One Secure pod, best value fast GPU (L40S/4090), `blender -t` thread cap, use the machine fully. Credential handle custom-cred:82b568b8-93c9-412c-aa78-55b3b9ffc446@api.runpod.io, API https://api.runpod.io/v2 (see runpod/LESSONS.md, ben_studio_run.sh, ben_studio.sh, recv.py for the working pattern; exec body is {"command":["bash","-c","..."]}).
- ALWAYS download results BEFORE terminating; terminate the moment a job ends; confirm GET /v2/pods is empty. Pod self-remove timer. Max machine spend for the whole job US$1.50 (balance US$8.19). Never pay or top up.

## Save
- kw-assets (private, HumGen licence: never public): humgen/cast/m_young_caucasian_v2.blend + any new textures on branch `studio`; check sheets in studio/ben_finish_2026-12-09/.
- Code to oddloop-studio runpod-gpu; method notes to runpod/LESSONS.md; update /home/user/workspace/kit/cast_master.md and kit/NOW.md; run `bash kit/backup_knowledge.sh` in /home/user/workspace.
- v2 is NOT the default until the owner approves the sheet.

## Limits
Sandbox disk ~300 MB free: keep big files on the pod/GitHub, delete temp files. Never sign in to Google/Meta, never upload to YouTube, never touch HK Unlocked, Odd Atlas or Decor China. Commits end with trailer `Co-authored-by: Perplexity <noreply@perplexity.ai>`.
