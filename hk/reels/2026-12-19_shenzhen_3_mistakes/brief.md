# HK Unlocked Reel: 3 mistakes on your first Shenzhen day trip (Sat 19 Dec 2026, main 12:30 HKT)

Daily automation run 82327c08, Reel (A). DATED SCHEDULE Sat 19 Dec topic (Shenzhen day trip from HK) in FORMAT CYCLE week A Saturday format F7 "Mistakes to avoid". Caption tag 【深圳 SHENZHEN】. No Shenzhen deal open to everyone (and not card-only) was found: Deal none. Sketch-motion method: our own Blender scenes drawn in code (Cycles + blender/ink.py ink pass) and an OSM map beat; no photos, video, AI images, logos, neon or whoosh.

## What it shows (VO 7 lines / 97 words, Ava +4% fx b2, max pause 0.28 s)
- 0-3 s hook "Shenzhen day trip: 3 mistakes / 深圳一日遊 3個伏位" over a 3-car East Rail train crossing the Shenzhen River bridge next to the covered border footbridge; caveat "First trip from HK · by MTR"; pill "Lo Wu $52.2 / 金鐘去羅湖 八達通$52.2" (spoken "fifty-two dollars twenty"), chip "About 45 minutes".
- S2 Admiralty East Rail gates and platform ("Tap Octopus here").
- S3 Mistake 1: night border hall, the clock reaches 10:30 as the Lok Ma Chau Spur Line shutter comes down; Lo Wu gate still open ("Lok Ma Chau closes 10:30 pm", "Lo Wu: open until midnight").
- S4 Mistake 2: Luohu Port e-channels, HK residents with Home Return Permits / visitors with passports ("Visitors: 30 days visa-free?", "Check your passport"). The US is not implied visa-free; no visa-on-arrival advice.
- S5 Mistake 3: Shenzhen shop street and a milk-tea counter with a scan-to-pay QR stand, "Alipay · WeChat Pay" sign and the Octopus board crossed out.
- Map beat (OSM, credit on frame): Admiralty → East Rail → Lo Wu → Luohu Port, Lok Ma Chau branch as the alternative.
- End cheat-sheet card (6 rows) + comment question "Which mistake nearly got you?".

## Template changes (opt-in, other Reels unchanged)
- job.json "zh_min": floor for every Chinese text size (owner rule 19 Dec: Chinese labels 44 px or larger).
- map "north_land": paints land, not sea, beyond the OSM data's north edge (Shenzhen).

## Runs (spsangha/oddloop-studio, branch runpod-gpu)
- Stills 50433852658; ONE full plate render 50434246763 (16 shards, 467 frames; its first encode was cancelled because vo.wav was missing).
- Encode-only runs reusing 50434246763: 50438634997 (caption chunks per sentence, hatched Shenzhen edge on the map), 50439079418 final (chips and footnote inside x 900).

## QA
- qa.py GATE PASS (qa.json). exiftool XMP/C2PA/IPTC/JUMBF/AI tags = 0. 38.4 s, 97 words.

## Known issues
- The "Or: Lok Ma Chau" map label shows for about 1 s before the end card; the branch line and the end card keep it.
- Map lines are hand-drawn approximations of the East Rail route over OSM data; Shenzhen is beyond the map data and shown hatched.
