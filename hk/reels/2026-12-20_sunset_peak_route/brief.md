# HK Unlocked Reel: Sunset Peak silvergrass, the route from MTR (Sun 20 Dec 2026, main 12:30 HKT)

Daily automation run 82327c08, Reel (A). DATED SCHEDULE Sun 20 Dec topic (Sunset Peak silvergrass) in FORMAT CYCLE week A Sunday format F24 (our own route guide). Caption tag 【大東山 SUNSET PEAK】. Topic kept (no swap): official sources show the silvergrass is past its early-December peak, but AFCD runs a silvergrass interpretation point at Pak Kung Au on weekends until 1 Jan 2027, so the Reel says "late season" on screen and in the VO. Fresh deal search: nothing open to everyone that is not card-only (UnionPay transit offer is card-only, excluded), so Deal is none. Sketch-motion method: our own Blender scenes drawn in code (Cycles + blender/ink.py ink pass) and an OSM map beat. No photos, video, AI images, logos, neon or whoosh.

## What it shows (VO 8 lines / 104 words, Ava +4% fx b2, max pause 0.28 s, 42.4 s)
- 0-3 s hook "Sunset Peak: route from MTR / 大東山芒草 港鐵出發路線" over the silvergrass ridge with hikers. Caveat "Late season · hike 6.5 km / 芒草季尾 · 行山6.5公里". Pill "Bus 3M / 3M巴士 → 伯公坳 Pak Kung Au".
- AFCD stand at Pak Kung Au ("AFCD guides: weekends / 漁護署導賞 週末至1月1日").
- Tung Chung station and the NLB 3M bus, seen head-on down the road ("Tung Chung Line: $24.3", "Bus 3M: $19.6 on Sundays").
- Trailhead board, the ridge, the stone huts and the 869 m top ("Lantau Trail Stage 2", "Over the 869 m top", "6.5 km, about 3 hours").
- Safety beat: "Sunset 5:44 pm: start by noon", "Water + grippy shoes", "Storm warning? Skip it".
- Map beat (OSM, credit on frame): MTR Tung Chung Line from Central to Tung Chung, the 3M road to Pak Kung Au and the trail over Sunset Peak to Nam Shan.
- End cheat sheet (6 rows, "Checked 20 Dec 2026 · AFCD · MTR · NLB · HKO · OSM") and the comment question "Pak Kung Au or Nam Shan: which way would you climb?".
- Every on-screen number is spoken: 24.3, 19.6, 869, 6.5, 3 hours, 5:44, 1 January.

## Runs (spsangha/oddloop-studio, branch runpod-gpu)
- Stills 50571954514.
- ONE full plate render 50572481103 (16 shards, 489 frames). Shard 3's Blender stopped silently after frame 99, so its encode failed.
- Patch stills 50573499706 rendered the missing frames 100-121 only (same scene, same settings).
- Encode-only runs that reuse those plates: 50573866150 (its QA found the bus pill running off the right edge and caption chunks that were too wide), then 50574511261 (QA: two chips ran past x 900), then the final run 50575005364.

## Template and workflow changes
- render_hk_plate.yml: new reuse2 input. A shard now fails if Blender stops early (the plate count must equal E-A+1). The final job writes plates_manifest.txt.
- qa.py: the plate-frame check accepts the CI manifest, because the 1.4 GB of plates stay in CI.
- job.json: caption chunk word counts corrected (they must add up to the words in each line, otherwise build.py ignores them), and the pill is shortened.

## QA
- qa.py GATE PASS (qa.json). exiftool XMP/C2PA/IPTC/JUMBF/AI tags = 0.

## Known issues
- The trail and 3M road lines are drawn over OSM data, and the summit position is approximate.
- Silvergrass is past its peak. The Reel says so instead of promising a full display.
