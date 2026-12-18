# Check sheet - NEW15 Try This: ring finger (Fri 18 Dec 2026)

File: KindaWild_ringfinger.mp4 - 1080x1920, 24 fps, 30.51 s, md5 25a70d971432a02759dcb31a5a9b91cc
Render: GitHub Actions only (no RunPod). Full run 50227889336 (shard 18 hung, cancelled) + patch 50247398780 (frames 658-694) + patch/finish 50247423795 (frames 113-166, stronger lifts, full Short).
Cast: Remy (HG cast hg-13dec, KW_HG_MOTION=1). Music: Ice Flow (Kevin MacLeod, CC BY 4.0). No whoosh.

| Gate | Result |
|---|---|
| Hook gate (kwhook.py) | PASS, all automated items (hook words, voice at 0.000 s, 10 words in 0-3 s, caption on frame 0, 2 cuts in 0-3 s, inside the hand by 1.0 s, thud at 0 ms, no whoosh, end tail 176 ms, frame-0 saturation 0.45) |
| Preflight (kw_preflight.py) | PASS on 12 of 13; FIX on loop gap 15.4. Last frame is the same lowf camera and hand pose as frame 0 (only the "TRY IT ON A FRIEND" label and idle motion differ); seamless by eye |
| Loudness | -14.0 LUFS, true peak -2.4 dBTP |
| Voice gaps | Only gap over 0.6 s: 1.16 s deliberate "try it now" beat at 10.1-11.2 s, with the 3-2-1 count and the "LIFT IT!" 1.0 s countdown on screen |
| Transcript vs labels | Whisper transcript matches every label: TRY THIS / LOCKED / 1 FOLD MIDDLE FINGER / 2 KNUCKLE DOWN / 3 LIFT THUMB / 4 INDEX / 5 PINKY / 6 RING FINGER / 3 2 1 / LIFT IT! / STUCK? / NO OWN MUSCLE / ONE SHARED MUSCLE / BANDS / FOLD MIDDLE / PINNED DOWN / OWN LIFTERS / 1857 / BANDS CUT / TRY IT ON A FRIEND |
| Labels | All inside title-safe; full-size frame at each label change in label_frames.jpg |
| Fingers | 5 per hand counted in hook, knuckle, lift and friend frames; middle finger folded, ring finger pinned |
| Face / clothes | Remy face shots clean; seated, no trouser issue visible (hand and torso framing) |
| Contact sheet | contact_sheet.jpg (1 fps) |

Known issues
- Thumb-side knuckles catch a bright specular highlight in the low front shots (frame 0); reads as skin shine, left as is.
- The X-ray hand is a stylised procedural model (tendons, bands, bones), not BodyParts3D; described as a simplified diagram in the description.
- Lift markers (coloured rings) added so each finger reads at phone size.
- "5 PINKY" frame: pinky lift is near the left edge of the frame.
