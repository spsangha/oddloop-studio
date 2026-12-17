# HK Unlocked Reel: HK to Macau the cheapest way, HZMB bridge bus vs ferry (17 Dec 2026)

Thursday Macau Reel (content_list.md section 4, item 31). No fresh Macau deal open to everyone was found today (the Cotai Water Jet app HK$165 fare is conditional, so it is left out; no card-only deals). Sketch-motion method: our own Blender scenes drawn in code (Cycles + blender/ink.py ink pass); no photos, video, AI images, logos, neon or whoosh.

## What it shows (26.0 s, 1080x1920, VO 7 lines / 54 words, ends 25.0 s, Ava +4% fx b2)
- 0-3 s hook "HK → Macau HK$65 / 香港去澳門 金巴$65" over a golden bridge bus crossing the HZMB viaduct (cable-stayed pylon, cars, sea ripples); caveat "HZMB bridge bus · day fare"; pill "Night $70 / 夜間 00:00–05:59 $70".
- S2 a fast ferry with its wake, the bridge behind: "Ferry: Sheung Wan, ~1 hour", "Cotai $192 · TurboJET $194".
- S3 HK Port departure hall: people tapping Octopus at the gates, golden buses: "Adult: Octopus/WeChat/Alipay", "Kids, 65+, disabled: $33" (at the counter, with proof).
- S4 Macao Port arrival e-channels: "HK permanent ID: no passport", "Visitors: check visa-free rules".
- S5 Ruins of St Paul's with the stairs and calçada; S5b an almond-cookie counter on Rua de S. Paulo with a "HK$ accepted · change in MOP" sign: "MOP 103.2 = HK$100", "Patacas don't work in HK".
- Map beat HK to Macau (OSM, credit on frame): bus A11 Central / A21 Hung Hom to HZMB HK Port, the bridge to Macao Port, the ferry line from Sheung Wan, Ruins of St Paul's.
- End cheat-sheet card (7 rows) + comment question "Bus or ferry?".

## Who / proof
- Bridge bus adult fare: anyone, tap Octopus / WeChat Pay / Alipay. Concession HK$33 (night HK$35): under 12 or under 1.2 m, people with disabilities, 65+; buy at the counter with proof.
- Entry: HK permanent residents with the HK permanent ID card; visitors with a passport, check Macau PSP visa-free rules.

## Runs (spsangha/oddloop-studio, branch runpod-gpu)
- Stills 49966555193; ONE full plate render 49967346995.
- Encode-only re-runs reusing 49967346995: 49968645746 (chips inside x900, 7-row card), 49969479835 (drawn sea texture on the maps via new opt-in map "waves" in build.py, map framed inside the OSM data, opening line split into a 5-word question), 49971442607 (re-voice), 49971894519 (captions split at sentence ends), 49972697769 ("Sheung Wan" back to the plain say-form), 49974261915 + 49974808106 (final: voice says both ferry fares and "by day"; chips cut to spoken claims and timed to their words; "Day fare $65" pill replaces the unspoken "Night $70" pill; map label "Bus A11 · A21"; tail 0.85 s).
- Re-voice 17 Dec (owner check): every pause capped at 0.28 s (new opt-in voice "max_silence" in build.py, was a 1.0 s gap after "for $65?"); "HK$192" now spoken "a hundred and ninety-two dollars"; the bridge-bus and ID rules split into four short sentences; "Macau patacas"; say-forms "A-eleven", "A-twenty-one"; "Sheung Wan" plain (Ava's normal reading). Final voice 25.05 s + 0.85 s tail (measured silent tail 0.99 s; longest pause 0.28 s). Line 2 now: "Sheung Wan ferry: Cotai, one-ninety-two dollars. TurboJET, one-ninety-four." (194 at 8.50 s).
- Rule from 17 Dec: every chip number or claim is spoken. The end card stays the fuller cheat sheet (night $70, $33, B4, ~1 hr, TST note), all matching caption.txt.

## QA
- qa.py GATE PASS (qa.json). Every label change checked at full size. exiftool XMP/C2PA/IPTC/JUMBF/AI tags = 0. 25.9 s.

## Known issues
- No Macau ferries from TST at the moment, so the brief's TST option is shown as a note, not a route.
- The bridge bus journey time is not stated (no official figure); map lines are hand-drawn approximations of the routes.
- "Change may come in Macau patacas" is a practical note (MGTO says HK$ is widely accepted).
- faster-whisper base.en writes "Sheung Wan" as "Xiong Wan" and "patacas" as "Pitakas" (spelling only; owner accepted the plain reading).
- After the render the first VO line changed only in punctuation ("HK to Macau for HK$65? Take the bridge bus.") so it passes the 8-word first-sentence gate; same words, re-voiced, encode only.
- The "Day fare $65" pill (1.4-4.8 s) covers the lower half of the bus for about a second.

## Hand-over
- Post with caption.txt; pin comment_reply.txt. Leave "Add AI label" OFF (drawn in code, no AI imagery).
