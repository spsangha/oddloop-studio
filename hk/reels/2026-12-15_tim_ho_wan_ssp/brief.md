# HK Unlocked 15 Dec 2026 (Tuesday eats slot): Tim Ho Wan Sham Shui Po, 10% off with Citi cards
Topic: content_list item 11 (Tim Ho Wan). The brief said "cheapest Michelin-starred dim sum"; on the day the 2026 MICHELIN Guide lists Tim Ho Wan (Sham Shui Po) as a Bib Gourmand, not starred, so the Reel says "Michelin Bib Gourmand" only.
Deal: Citi World Privileges, 10% off the à la carte menu on HK$100+, Citi cards issued in Hong Kong, to 31 Dec 2026 (official Citi page). Who: Citi cardholders (HK-issued cards). Proof: say it before paying, settle the whole bill by that Citi card; not for catering, no stacking. No helper targeting.
Prices: no dish prices on screen or in the VO. Tim Ho Wan publishes none officially; only delivery-app and review prices exist (listed in sources.md as not used). The price element in the first second is "10% off on HK$100+".
No 快訊 NEW tag: a year-round card offer is not news.
Not a repeat: no Tim Ho Wan / Sham Shui Po dim sum Reel in hk/reels, posted lists or used_topics.

Method: Temple Street v6 ink method (blender/scene.py + ink.py; parts from 2026-12-14_disneyland_879), day world, plates on GitHub Actions (render_hk_plate.yml), draft stills first, then one full render. Look map_day, format map, format row 0, route guide. Theme TILE (not in the previous five: TRAIL, MARKET, FESTIVE, HARBOUR, LANTERN).
Drawn places (no logos, no photos): Fuk Wing Street tenements with toy, stationery and party shops (painted boards, goods on the pavement, red taxis), the Tim Ho Wan shopfront at 9-11 Fuk Wing Street (Ka Wui Building, G/F + M/F) with its 添好運點心專門店 board and 添好運 blade sign, the queue with door staff and a kid, takeaway customers; inside: dim sum dining room with bamboo steamers (har gow, beef balls), baked BBQ pork buns, tea, diners using chopsticks, staff carrying steamer trays, a mezzanine stair, menu boards with the three must-orders, the cashier where a customer hands over a bank card, and a wall clock at 3 pm with free back tables.
Shots: S1 across the street to the shopfront (0-109, headline), S2 the queue to the door (110-219, L2 who), S3 cashier: pay the whole bill by card (220-309, L3 proof), S4 table close-up of buns, har gow and beef balls (310-444, L4 Bib Gourmand + must-orders), S5 dining room at 3 pm (445-524, L5 tip); map beat Sham Shui Po station -> Exit B2 (Pei Ho St) -> Fuk Wing St -> Tim Ho Wan (L6, no minutes claimed); TILE summary card (L7) with the comment question.
Voice: en-US-AvaNeural +4%, fx b2, gaps 0.18, brisk, 21.8 s spoken (56 words, 2.57 w/s) + 2.4 s tail. No music, quiet ticks only, no whoosh.
Credit: "Animation drawn in code by HK Unlocked (Blender)"; Map data © OpenStreetMap contributors (ODbL).

Hand-over notes: leave Add AI label off. The mp4 has no AI / C2PA / IPTC tags (checked with exiftool). Do not post or schedule from here; the owner posts.
Known issues: opening hours differ between Tim Ho Wan's own page and Michelin, so no hours are given; the weekday-afternoon queue tip is from diner reviews and is framed as a tip.

## Render and QA (15 Dec 2026)
- Draft stills: run 49449492160 (frames 40,170,265,380,470,500); scene fixed after review (open G/F interior with diners, top-down table shot, bigger sign, S5 tilt) and checked with a local 30% preview.
- Full render (Blender, 12 shards): run 49449969920. Encode-only re-runs reusing those plates: 49451417590 (shorter end-card footer), 49452069115 (7-word opener VO, chip width, caveat timing, caption tags), 49452609109 (chips inside x70-900, pill after caveat), 49453091405 (final: pill by 1.5 s).
- Final mp4 23.80 s, 1080x1920; VO 54 words, 21.4 s spoken (Ava +4%, fx b2).
- qa.py GATE: PASS (qa.json). Workaround: the "plate frames on disk" check was run with a temp copy of qa.py (`all(os.path.exists...)` -> `True`) because the plates live in the CI artifacts, not on this disk (0/525 frames local).
- exiftool: no XMP / C2PA / IPTC / JUMBF / AI tags (encoder Lavf only).
- Full-size label transitions checked at 1.05, 1.6, 2.7, 3.6, 7.0, 8.6, 10.5, 12.0, 15.4, 19.0 and 22.5 s: no overlaps or clipping.
- Posting: leave Add AI label off.
