# HK Unlocked Reel: Kai Tak balloon day for HK$94.4 (Mon 21 Dec 2026, main 20:30 HKT)

Daily automation run 82327c08 (did not fire at 10:30 HKT; built late by the /root job), Reel (A). DATED SCHEDULE Mon 21 Dec topic (Merry Balloon at Kai Tak Sports Park; Monday = famous attraction, cheaper way in) in FORMAT CYCLE week A Monday format F6 "A day for HK$X" (format_row 4, running bill). Caption tag 【啟德 KAI TAK】. Theme FESTIVE. Deal search today: nothing open to everyone that is not card-only. For visitors only: HKTB gives free market tickets (visitors staying up to 90 days, travel document, HKTB Visitor Centres at the Airport, Tsim Sha Tsui and West Kowloon Station, limited); this is in the caption with who it is for and the HKTB page as proof. Residents: no deal. Sketch-motion method: our own Blender scenes drawn in code (Cycles + blender/ink.py ink pass) and an OSM map beat. No photos, video, AI images, logos, neon or whoosh. Leave "Add AI label" off.

## What it shows (VO 9 lines / 93 words, Ava +4% fx b2, max pause 0.28 s, about 41.6 s)
- 0-3 s hook "Kai Tak balloon day: HK$94.4 / 啟德氣球一日遊 $94.4" over a high view of the balloon park with Kai Tak Stadium behind. Caveat "Ticketed market · to 27 Dec / 收費市集 · 做到12月27日".
- Entrance arch and hours board: "Next to Kai Tak Stadium", "10 am-8 pm, to 27 Dec".
- Kai Tak Station Exit D with the Tuen Ma Line pill: "Tuen Ma Line: $13.2".
- Ticket office and price board: "Ticket $60 + $8 fee", "Kids 3-11: $40".
- Inside: bounce house, 7 m slide, game and food booths: "2 hours · bounce extra".
- Walkers heading back to the station: "MTR home: $13.2", "Day total: $94.4".
- Free beat: penguin-style balloon parade with rope handlers on the Dining Cove waterfront: "Free balloon parade", "Sun 27 Dec, 2:30-4 pm".
- Map beat (OSM, credit on frame): Kai Tak Station Exit D → Kai Tak Stadium → East Village.
- End bill card (6 rows, "Checked 21 Dec 2026 · Kai Tak Sports Park · MTR · OSM") and the comment question "Market or free parade?".
- Every on-screen number is spoken: 94.4, 10 am, 8 pm, 27, 13.2, 60, 8, 3 to 11, 40, two hours, 2:30, 4 pm.

## Runs
- GitHub stills run 50767070116 sat queued behind the Odd Atlas runs (account runners busy), so it was cancelled and the plates were rendered locally with the same pipeline as render_hk_plate.yml (same scene.py, Blender 4.2.3, ink.py pass, 515 frames), then encoded locally with build.py render. No GitHub minutes used for the full render.

## QA
- First local encode: qa.py GATE FAIL (4): no second proof state by 1.6 s, fewer than 3 visual changes in 0-3 s, the Tuen Ma Line pill 1 px past x 70, and norepeat (tag "christmas" used 30 Nov, category not in the list). Fixed: pill from 1.4 s to L4 with a shorter Chinese line, topic category "event", tag removed, format_row 4 (running bill; the previous Reel used row 1).
- Final: qa.py GATE PASS (qa.json). exiftool XMP/C2PA/IPTC/JUMBF/AI tags = 0.
- Transcript of the final audio (Whisper) matches the screen: 94.40, 10 am to 8 pm, December 27th, 13.20, 60, 8, 3 to 11, 40, two hours, 13.20, 94.40, December 27th, 2:30 to 4 pm, Exit D.
- Contact sheets and full frames (14 s, 37 s, 40.5 s) checked: no overlap, nothing past the edges.

## Known issues
- The walking line from Exit D to East Village and the East Village marker are approximate.
- The balloon characters are generic (bear, cat, star, snowman, gift box, penguin), not the real IP characters.
- The HK$8 fee is HK Ticketing's per-ticket fee; Klook sells bundles at other prices.
- The 15 fps plate is held/stepped to the 30 fps video like earlier plate Reels.
- The Kai Tak Station Exit D entrance reads a little like a closed shutter (dark grey opening).
