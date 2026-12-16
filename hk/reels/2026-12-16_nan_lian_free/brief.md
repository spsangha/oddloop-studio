# HK Unlocked 16 Dec 2026 (Wednesday hidden-gem slot): Nan Lian Garden and Chi Lin Nunnery, free entry
Topic: content_list item 21. A short search for a verified, non-card deal tied to a hidden gem near a famous spot found nothing usable, so the free-entry angle was used (owner rule 16 Dec: no card-only deals).
Who / proof: free for everyone, no ticket or proof needed (LCSD). When crowded, free tickets are handed out from 8am at the entrance and the Exit C2 counter (sources.md). No helper targeting.
Facts: Nan Lian Garden daily 7am–9pm (LCSD, Chi Lin); Chi Lin Nunnery daily 9am–4:30pm (Chi Lin); Golden Pavilion of Absolute Perfection + red bridges; cypress wooden halls with no nails (HKTB); keep quiet, no photos inside the halls (HKTB); no wedding/graduation gowns (LCSD FAQ); MTR Diamond Hill Exit C2, along Fung Tak Road (LCSD, MTR, OSM).
Food: Chi Lin Vegetarian and Song Cha Xie are not mentioned in the Reel because no official prices exist (hours only).
Not a repeat: no Chi Lin / Nan Lian item in hk/reels, posted lists or improve_log; norepeat.py PASS.

Method: Temple Street / Tim Ho Wan v6 ink method (blender/scene.py + ink.py), day world, plates on GitHub Actions (render_hk_plate.yml), stills first, then one full render. Look map_day, format map, row 0, route guide, opener "Place: free, open hours". Theme HARBOUR (previous five: LANTERN, FESTIVE, MARKET, TRAIL, TILE).
Drawn places (no photos, no logos, no AI images): Nan Lian lotus pond with the gold octagonal pavilion and two vermilion arched bridges, pines, rocks, one-way loop path, Diamond Hill towers behind; Chi Lin courtyard with lotus ponds and bonsai, the grey-tiled Tang-style main hall with wooden columns and bracket sets, a 請勿拍照 / NO PHOTOS sign at the door, a visitor with her phone lowered and a volunteer.
Shots: S1 pond + pavilion + bridge (0-129, headline, caveat, Free entry pill), S2 Chi Lin courtyard to the main hall (130-247, L2 hours), S3 pavilion close with red bridge (248-337, L3), S4 bracket and roof close-up (338-406, L4 no nails), S5 hall door with no-photos sign (407-524, L5 etiquette + no-gowns chip); map Diamond Hill Stn -> Exit C2 -> Fung Tak Rd footway -> Nan Lian Garden gate (L6, no minutes claimed); HARBOUR summary card with the comment question (L7).
Voice: en-US-AvaNeural +4%, fx b2, gaps 0.18, 53 words, 22.2 s spoken + tail. No music, no whoosh.
Credit: "Animation drawn in code by HK Unlocked (Blender)"; Map data © OpenStreetMap contributors (ODbL).

Hand-over: leave Add AI label off. No AI / C2PA / IPTC / XMP / JUMBF tags (exiftool: 0 hits, encoder Lavf only). Do not post from here; the owner posts. Never signed in to Meta.

## Render and QA (16 Dec 2026)
- Local 30% previews, then draft stills run 49703958376 (frames 40,190,290,370,440,500).
- Full render run 49704704317 (12 shards). One shard died on a GitHub runner apt mirror 403 (packages.microsoft.com) before Blender started; only the failed/cancelled shards were re-run in the same run.
- Encode-only re-run 49709178847 (reuse=49704704317): map view widened to fill the frame (first QA flagged a flat band under the map at 16 s), topic.category set to "free".
- Final mp4 24.63 s, 1080x1920. qa.py GATE: PASS (qa.json), using a temp copy of qa.py for the "plate frames on disk" check (plates live in CI artifacts, 0/525 on this disk).
- Full-size label transitions checked at 1.05, 1.6, 2.7, 4.6, 8.6, 11.6, 13.9, 15.6, 17.5, 18.8, 20.3, 23.8 s: no overlap or clipping; end-card footer inside the card.
Known issues: nanliangarden.org blocks robots, so LCSD and chilin.org were used; some third-party sites say the garden closes at 7pm (official: 9pm); Exit C2 position from OSM (MTR street map agrees on C2 for Chi Lin); the "red bridges" are not named on screen (the Zi Wu name is unofficial).
