# HK Unlocked Reel: How to get Ocean Park HK$50 tickets (16 Dec 2026) - v2 sketch-motion

Urgent extra job (in addition to the daily Reel). The owner must post BEFORE Fri 18 Dec 2026 4:00pm.
Same method and look as 2026-12-12_ocean_park_50_3d: our own 3D miniature drawn in Blender code (Cycles, tilt-shift pass), no photos/video/AI images, no whoosh, no neon.

## What it shows (24.0 s, 1080x1920, 30 fps, VO 21.6 s, 53 words, Ava +4% fx b2)
- 0-2.6 s red 快訊 NEW tag + "Ocean Park HK$50 / 海洋公園$50門票"; 0.6 s "FRI 18 DEC 4PM · Klook / Trip.com"; 1.5 s "How to buy / 搶飛教學".
- Ocean Park entrance and the ticket office with a "HK$50 tickets: not sold here" sign; chips "Klook / Trip.com only", "NOT at gate / official site".
- Generic phone UI (no copied logos): 1 open app and search "Ocean Park 50th"; 2 pick Sun 10 Jan (calendar); 3 adult or child HK$50 (Total HK$100); kids 11 and under with someone 15+; 4 pay, and every person shows HKID; no HKID = pay the difference.
- Clock ticking 3:59 to 4:00: limited, first come; no refunds or resale; tip: log in before 4pm.
- End cheat-sheet card (8 rows) + comment question "Who are you taking?".
- HKID holders only; no card-only deal; nobody singled out.

## Facts
All from the official Ocean Park offer page (T&C), matched by The Standard, Sing Tao and DotDotNews; see sources.md. No quota number and no per-person/per-account limit have been announced, so neither is stated.

## Runs (spsangha/oddloop-studio, branch runpod-gpu)
- Stills: 49774641245. Full plate render (360 frames): 49775964633.
- Encode-only re-runs reusing 49775964633: 49783897495 (new chips), 49784430324 (end-card title), 49785150533 (final: vignette + card y300).

## QA
- qa.py GATE: PASS (all items), see qa.json. The plates-on-disk check used the usual temp-copy workaround because the plates live in the CI artifact, not the repo.
- First QA flagged smooth sky/phone-screen areas as "flat bands" and the end-card footer 23 px below y1400. Fixed with an opt-in plate "vignette": 0.22 (gentle lens falloff, new build.py option, off by default) and summary y 330 to 300.
- Every label transition checked at full size; end-card footer inside the card; exiftool xmp|c2pa|iptc|jumbf|artificial|digitalsource = 0.

## Hand-over
- Post with caption.txt; pin comment_reply.txt.
- Leave "Add AI label" OFF (drawn in code, no AI imagery).
- Post before Fri 18 Dec 4pm.

## v2 (owner 7:32pm + 7:34pm): rebuilt in the Temple Street / Nan Lian sketch-motion method
- Only the pictures changed: VO, timing, chips, end card, caption.txt and comment_reply.txt are identical to v1.
- Every frame: our own ink pass (blender/ink.py, the Nan Lian ink.py): ink outlines from ID/depth/normal breaks that wobble every 2 frames, watercolour toon fills, cream paper grain, no depth of field or tilt-shift.
- Drawn places (no photos, logos or AI images): the Ocean Park entrance plaza with the 海洋公園 / OCEAN PARK HONG KONG sign, blue wave canopy, gates and turnstiles; the Ocean Park MTR station forecourt (海洋公園站, names as text only) with a train passing; the main entrance ticket windows (正門售票處 TICKETS) with a painted "$50門票 不在此發售 / HK$50 tickets: not sold here" board and people walking past.
- Rides in motion: cable cars gliding over the headland, a Ferris wheel turning (cabins stay level), a looping seaside coaster with a moving train. Seen behind the opening hook (0-2 s), the HKID-less pay/limited beat at the clock (16.6-19.5 s) and the end card.
- Motion from frame 0: 30+ faceless walkers including families with kids, bunting and flags swaying, cable cars, wheel, coaster, train.
- One short app beat (6.6-10.9 s): a sketched hand-held phone over the live plaza (search "Ocean Park 50th", then the January 2027 calendar with 10 circled). No full-screen app UI.
- Shots: S1 plaza + rides 0-1.9 s, S1b MTR forecourt 1.9-3.4 s, S2 ticket windows + board 3.4-6.6 s, S3 hand-held phone 6.6-10.9 s, S4 family of four walking to the gates 10.9-13.7 s, S5 adult + child showing cards to staff at the turnstiles 13.7-16.6 s, S6 plaza clock 3:59 to 4:00 with the Ferris wheel and crowd 16.6-19.5 s, S7 wide plaza under the cheat-sheet card 19.5-24 s.
- Runs: full ink plate render 49788406622 (the first encode stopped because look "sketch" needs a photo source; plates were fine), encode-only 49789580211 (reuse=49788406622, look map_day with no_photo_reason, as Nan Lian).
- QA: qa.py GATE PASS (same temp-copy workaround for plate frames on disk); every label change checked at full size; end-card footer inside the card; exiftool AI/C2PA/IPTC/XMP/JUMBF = 0; 24.0 s.
- v1 (3D miniature) kept as HKUnlocked_op50_how_to_buy_v1_3d.mp4.
- Known: bunting overhead dips into the top of the clock shot (16.6-19.5 s), above the chips, which stay readable.
- Leave "Add AI label" OFF.
