# Check sheet - NEW14 "What If You Stopped Blinking?" (for Sat 19 Dec 2026)

File: KindaWild_Blink.mp4 - 1080x1920, 24 fps, 25.55 s (613 frames), H.264 High + AAC 48 kHz.
Render: GitHub Actions run 50202292430 (render_kw.yml, ep_blink, heads=humgen, cast=hg-13dec, motion=1, samples 24, pct 100, 20 shards, all success). No RunPod used, no money spent.
Post fix (local): whole film re-encoded with saturation x0.95 (libx264 slow crf 16, audio copied) because hook item 11b read 0.54 on frame 0 (limit 0.53). After: 0.52, PASS.

## Hook gate (kwhook.py gate ep_blink.py, frames 0/4/12/24/36/48/60/72/612)
- 6a hook names it in <= 12 words: PASS ("stopped blinking" ends at word 6)
- 6b voice onset about 12 ms: PASS
- 6c 11 words in 0-3 s: PASS
- 5 caption on frame 0, 22 % up: PASS
- 7+8 2 cuts in 0-3 s, first shot 1.00 s, inside the eye by 1.0 s: PASS
- sound: thud at 0 ms, no whoosh: PASS
- 10 end cut 178 ms after last word, last shot is the loop shot: PASS
- 11b f0 saturation 0.52: PASS (after grade fix)
- LOOK items (by eye on the hook sheet): Maya's face fills frame 0, warm skin on teal wall, full-bleed, no logo/banner; last frame is Maya in the same framing as frame 0 (seamless loop). Mouth fully in frame in every Maya shot. The key prop (her open, staring eyes) is clear at frame 0.
Result: HOOK GATE automated items OK.

## Preflight (kw_preflight.py -> workspace/kindawild/preflight/new14_blink)
PREFLIGHT PASS, LOOK (1). Loudness -14.2 LUFS, true peak -2.6 dBTP, no silence gap > 0.6 s, no black frame, 7.4 cuts per 10 s, loop gap 4.4.
LOOK: dark picture 22.2-22.5 s = the planned "eyes shut" POV (eyelids close over the eye chart), the label EYES SHUT is above it and readable.

## Transcript (faster-whisper base.en on the final audio) vs on-screen text
| Time | Speech | On-screen label | Match |
|---|---|---|---|
| 0.0 | What if you just stopped blinking | STOP BLINKING | yes |
| 1.0 | and kept your eyes open? | EYES OPEN | yes |
| 2.9 | Within about 10 seconds | counter 0 -> 10 SEC | yes |
| 4.1 | the tear layer on your eye | TEAR LAYER | yes |
| 5.3 | breaks into dry spots | DRY SPOTS | yes |
| 6.8 | it stings | STINGS | yes |
| 7.5 | and feels scratchy | SCRATCHY | yes |
| 8.6 | so your brain floods it with tears | FLOODS | yes |
| 10.6 | then your vision blurs | BLURS (chart goes from sharp to blurred on the word) | yes |
| 11.9 | because that tear layer keeps the picture sharp | TEAR LAYER then SHARP | yes |
| 14.2 | hold out for hours | HOURS | yes |
| 15.2 | and sores and infections could blind you | SORES, INFECTION, BLIND | yes |
| 17.3 | but after 15 to 20 minutes | 15-20 MIN | yes |
| 18.6 | the pain forces you to blink | BLINK (cutaway lid closes) | yes |
| 20.9 | the twist | TWIST | yes |
| 21.4 | your eyes are already shut | EYES SHUT (POV goes dark) | yes |
| 22.5 | about 10 % of your waking day | counter -> 10% | yes |
| 24.2 | and your brain hides it | HIDDEN | yes (same meaning) |
Every number on screen (10 SEC, 15-20 MIN, 10%) is spoken. Script = 91 words, 7 lines, facts.md has a source quote per line.

## Gaps
Whisper word gaps: 0.72 s after "eyes open?" (line 1 is held to 3.0 s so the 0-3 s word count stays at 11 for hook rule 6c; the on-screen seconds counter keeps ticking through it), 0.64 s before "then", others 0.48-0.50 s. Preflight silence check: no gap over 0.6 s (music and ticks run under). The first one is a little over the "about 0.6 s" guide.

## Pictures checked
- contact_sheet.jpg (1 fps) and full-size frames at every label change (0.4, 1.4, 3.4, 4.5, 5.6, 7.2, 8.0, 9.4, 10.75, 11.2, 11.5, 11.8, 12.3, 13.2, 14.5, 14.8, 15.5, 16.0, 16.6, 17.8, 19.6, 21.0, 21.8, 23.2, 24.5, 24.75, 25.2 s).
- All labels inside title-safe, large, with dark outline and drop shadow. Weakest contrast: BLURS (pink on the pale grey blurred wall, 10.6-11.9 s) and EYES SHUT (cream on light grey, 21.4 s); both still readable at phone size thanks to the dark outline.
- Faces: Maya only (stare, worry, pain, twist faces); eyes, teeth and lips clean; no hands in frame; seated, framed chest up, no trousers shown.
- Cast: Maya (HG cast hg-13dec, KW_HG_MOTION=1), coral tee, at the desk. No Ben, no children.
- Sound: thud + ticks + "Sneaky Snitch" (Kevin MacLeod, CC BY 4.0). No whoosh. No AI label in the film.

## Known limits
- The eye cutaway and the cornea surface are procedural stylised models (kweye.py), not BodyParts3D (BP3D has no cornea/tear-film close-up). Eyelids in the cutaway are simplified pink slabs.
- Length 25.6 s, under the brief's 30-45 s: the script kit's 68-92 word limit and our 80-90 % short-body winners both point to about 25 s.
- His Story peer uik3oXkClCw: transcript not available, studied from keyframes only. vidIQ not available in this run.
