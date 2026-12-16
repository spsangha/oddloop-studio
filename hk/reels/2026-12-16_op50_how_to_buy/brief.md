# HK Unlocked Reel: How to get Ocean Park HK$50 tickets (16 Dec 2026)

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
