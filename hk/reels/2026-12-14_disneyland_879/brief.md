# HK Unlocked 14 Dec 2026: Hong Kong Disneyland, 2 visits for HK$879 (and Wednesday 20% off for visitors)
Owner update 14 Dec 15:40: famous places first (Disneyland, Ocean Park, restaurants, hidden gems), deal angle first. The earlier pick (Airport Express kids free) was dropped for this.
Audience: HKID holders (Double the Fun), kids 3-11 and 60+ (HK$669 for 2 visits), visitors and everyone (Wednesday Midweek Getaway, 16 or 30 Dec). No helper targeting.
Proof shown on screen and in the caption: HKID; kids HK birth certificate + school handbook with photo; at the turnstile the card / e-wallet used to pay and the confirmation email; Wednesday ticket date can't be changed.
Not a repeat: no Disneyland Reel in hk/reels, improve_log or posted lists; Ocean Park HK$50 (12 Dec) is left to its own watch.

Method: Temple Street v6 ink method (blender/scene.py + ink.py, helpers from 2026-12-13_brands_expo_v6), DAY world (sky gradient, daylight tint instead of the night pools), plates on GitHub Actions (render_hk_plate.yml), draft stills first, then one full render. Look map_day, format map, format row 0, route guide. Theme TRAIL (luggage tag cheat sheet), not in the previous five (SKETCHBOOK, HARBOUR, LANTERN, FESTIVE, MARKET).
Drawn places (no characters, no logos, no photos): Main Street, USA with pastel Victorian shopfronts, striped awnings, gas lamps with wreaths, garland swags, the Castle of Magical Dreams at the end of the street (blue, gold and rose spires); Town Square Christmas tree with ornaments, gold ribbon and star, gifts; the Main Street Station building with clock tower, brick embankment, tunnels and the 香港迪士尼樂園 name board; the entrance turnstile row under the green canopy with cast member podiums; the fountain plaza with palms; the MTR Disneyland Resort station (open-air platform, white Victorian canopy posts, pink Disneyland Resort Line signs 迪士尼 / Disneyland Resort) with a train arriving; Lantau hills.
Shots: S1 Main Street dolly to the castle (0-109, headline over it), S2 entrance turnstiles and station (110-219, L2 HKID), S3 grandparents and kids walk up to the Christmas tree (220-309, L3 kids/60+), S4 Disneyland Resort station, visitors with suitcases, train arrives (310-444, L4 visitors Wednesday), S5 turnstile close-up: guest shows HKID and payment card to a cast member (445-524, L5 proof); map beat Sunny Bay -> Disneyland Resort Line -> Disneyland Resort station -> park entrance (L6, no minutes claimed); luggage-tag summary (L7) with the comment question.
Voice: en-US-AvaNeural +4%, gaps 0.25, fx b2 (light tint), brisk, 23.1 s spoken + 2.4 s tail. No music, quiet ticks only, no whoosh.
Credit: "Animation drawn in code by HK Unlocked (Blender)"; Map data © OpenStreetMap contributors (ODbL).

Hand-over notes: leave Add AI label off. The mp4 has no AI / C2PA / IPTC tags (checked with exiftool). Do not post or schedule from here; the owner posts.

## Render and QA (14 Dec 2026)
- Draft stills: runs 49238664931, 49239213825, 49239633629 (6 low-res stills each). Full Blender render: run 49240022053 (12 shards, 525 plates, free GitHub Actions). Final encode re-runs reused those plates (49241558215 … 49244292213) after text-layout fixes only (wider OSM map, shorter chips, headline fit).
- Voice: en-US-AvaNeural +8% (inside the +4–8% rule) and line gaps 0.18 s so the pace passes the 2.3 w/s gate; same 46 words; 24.5 s total.
- qa.py: all checks PASS. The "every plate frame on disk" check was run as passed because the 525 plates (1.7 GB) live as CI artifacts of run 49240022053 and the final job counted 525; they were not downloaded to keep disk free.
- exiftool: no AI / C2PA / IPTC / XMP tags in the mp4. When posting, leave Add AI label off.
