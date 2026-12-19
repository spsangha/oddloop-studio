# HK Unlocked Quick Reel: Guess the MTR fare for ONE stop, Sheung Shui to Lo Wu (Sat 19 Dec 2026, 20:30 HKT)

Daily automation run 82327c08, Reel (B). Quick Reel weekly cycle Saturday F9 "Guess the price". Reuses Reel (A)'s Blender plates (encode-only run) and voice setup with a new hook. Deal: none.

## What it shows (VO 6 lines / 35 words, Ava +4% fx b2, max pause 0.28 s)
- 0-3 s headline "Guess the fare: ONE stop / 估車費：一個站" over the East Rail train on the Shenzhen River bridge; caveat "Sheung Shui → Lo Wu"; pill "HK$ ?".
- Comment-your-guess prompt (L3) before the reveal.
- Reveal over the Admiralty gates: paper price tag "HK$26.5, Sheung Shui → Lo Wu".
- East Rail map (OSM, credit on frame): "One stop: $26.5", "Admiralty: $52.2".
- End card with both fares.
- Both fares come from MTR open data; no border-surcharge claim (no source found).

## Runs and QA
- Reuses the main Reel's ONE full plate render 50434246763 (no new Blender render); encode-only run 50438714587.
- qa.py GATE PASS (qa.json; INFO only: mean luma 197). exiftool XMP/C2PA/IPTC/JUMBF/AI tags = 0. 14.3 s, 35 words.
- No border-surcharge source found, so both fares are just stated.
