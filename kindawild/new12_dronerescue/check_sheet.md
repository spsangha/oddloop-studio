# NEW12 dronerescue - check sheet (16 Dec 2026)

File: KindaWild_DroneRescue.mp4, 1080x1920, 50.6 s, -14.1 LUFS, md5 6417f212
Runs (GitHub Actions only, no RunPod spend): stills 49694906969; full 49697284424; patches 49728465790 (780-808), 49728480184 (1053-1110), 49728494255 (1190-1215), 49736953585 (1190-1215 loop fix), 49742931416 (995-1054 counter + landing, final finish)

| Check | Result |
|---|---|
| Hook gate (kwhook.py) | PASS: 10 words in 0-3 s, cuts at 0.95 / 2.1 s, thud at 0.0 s, no whoosh |
| Preflight | PASS except length 50.6 s (Thu True Story slot is 40-60 s, waived) and LOOK at 33.7-34.8 s (planned white-hot thermal shot, subject bright, no label) |
| Loop gap | 4.9 (was 20.3; loop shot now returns to frame 0's camera and world point) |
| Labels | 31 label/counter changes; frames at start+0.25 s, end-0.1 s, end+0.05 s checked full size: no overlap, no garble, all inside title-safe at Y 0.84 over sky or plain wall |
| Fixed in review | ARM TIRED hidden behind Ben's head (label depth), -11°C shot blocked by fence (camera moved into the garden), 20 MINUTES counter too small (size 1.15 -> 1.85), KHERSON over drone arms (wider landing camera), line hanging to Ben after landing (unclipped in cold/free) |
| Faces | HG Ben: worry / fear / focus / relief read clearly; no broken eyes or teeth seen |
| Hands | clutch_chest + clutch_belly while hanging; hands never pass through the line or shirt in checked frames |
| Cloth | no poke-through seen; standing only, no seated trousers in this Short |
| Openings | room window has curtains and moonlit night outside; house windows are framed glass |
| Props | proper built hexacopter (6 arms, motors, 2-blade props, batteries, winch, gimbal), no plastic-on-pole props; no body interior shown, so no anatomy assets needed |
| Music | "Ice Flow" Kevin MacLeod, CC BY 4.0, credited in description |
| Known limits | cast has no winter coat: Ben wears a tee at -11 °C (mitigated by wide, thermal and night shots); houses are simple village models; counter yellow is a little dull against the sky but readable |

## Owner fix round (16 Dec)
- 2.0-3.4 s "giant drone": re-framed drone-only from a low side angle; Denys is now fully below frame (full-size bottom strip checked at 6 fps, no head or body pokes in). Patch run 49763625757 (frames 48-84), finish in the same run.
- 32.5-33.6 s "-11°C": label now white with the dark stroke, same size (1.1) as the other big labels; readable on the sky at full size. Patch run 49749617160 (775-811).
- 2.3 s dash at the top: confirmed it is the GIANT DRONE label scaling in on its first frame, not a stray glyph.
- Preflight unchanged (PASS except length 50.6 s, Thu slot 40-60 s; planned thermal LOOK).
