# Check sheet - NEW15 Try This: ring finger, v2 (Fri 18 Dec 2026)

File: KindaWild_ringfinger.mp4 (v2) - 1080x1920, 24 fps, 31.46 s, md5 067aec3e224780ff83e33d1a61acc965
Replaces v1 (md5 25a70d97, 30.51 s), which did not pass the owner review.
Render: GitHub Actions only (no RunPod). New frames 0-270 (run 50257190081), 615-754 (run 50257205608), 0-106 again + finish (run 50269278525, hook-gate fix). Frames 271-614 (lines 2-6, unchanged) reused from v1 runs 50227889336 / 50247398780 / 50247423795.
Cast: Remy (HG cast hg-13dec, KW_HG_MOTION=1). Music: Ice Flow (Kevin MacLeod, CC BY 4.0). No whoosh. No AI label.

## v2 fixes (owner list 15:55)
1. Demo hand: one steady front-top camera (about 31 deg, no sway) for every demo shot, all five fingers in frame, fingertips on the table; the other hand rests in the lap during demo shots so it never covers the hand. Middle finger folded under with its knuckle on the table from frame 0. Thumb, index and pinky each lift about 2-3 cm and go back down on their word (thumb 26 deg, index 32 deg, pinky 28 deg at the knuckle); the ring finger only trembles.
2. Step labels all the same size and green treatment: 1 FOLD UNDER, 2 KNUCKLE, 3 LIFT THUMB, 4 LIFT INDEX, 5 LIFT PINKY, 6 RING.
3. Payoff line: "In 1857, a pianist had the bands cut, freeing his ring finger; try it on a friend." Source: Forbes 1884, "The liberation of the ring finger was complete." X-ray labels BANDS CUT then RING FREE. ("now" dropped to stay at 92 words.)
4. Knuckle shine: skin specular cut to 35 %, coat off and roughness at least 0.6 in the demo shots; the new camera angle also avoids the low-front highlight.

| Gate | Result |
|---|---|
| Hook gate (kwhook.py) | PASS, all automated items (voice at 0.000 s, 10 words in 0-3 s, caption on frame 0, 2 cuts in 0-3 s, inside the hand by 1.0 s, f0-f12 MAE 15.2, 0-1 s / 1-2 s change 67.1 / 68.2, loop MAE 3.6, thud at 0 ms, no whoosh, tail 176 ms) |
| Preflight (kw_preflight.py) | PASS on all items (loop gap 3.1, -14.1 LUFS, -2.4 dBTP, no silence gap over 0.6 s inside the film) |
| Voice gaps | Only gap over 0.6 s: 1.16 s deliberate "try it now" beat at 10.1-11.2 s, with 3-2-1 and the "LIFT IT!" countdown on screen |
| Transcript vs labels | Whisper transcript matches every label: TRY THIS / LOCKED / 1 FOLD UNDER / 2 KNUCKLE / 3 LIFT THUMB / 4 LIFT INDEX / 5 LIFT PINKY / 6 RING / 3 2 1 / LIFT IT! / STUCK? / NO OWN MUSCLE / ONE SHARED MUSCLE / BANDS / FOLD MIDDLE / PINNED DOWN / OWN LIFTERS / 1857 / BANDS CUT / RING FREE / TRY IT ON A FRIEND |
| Labels | All inside title-safe, same size per step; full-size frame at each label change in label_frames.jpg |
| Fingers | 5 counted in every demo-hand frame (pinky, ring, folded middle, index, thumb) |
| Face / clothes | Remy face shots clean; seated, no trouser issue visible |
| Contact sheet | contact_sheet.jpg (1 fps) |

Known issues
- The X-ray hand is a stylised procedural model (tendons, bands, bones), not BodyParts3D; described as a simplified diagram.
- The pinky sits close to the left edge of the demo frame (fully visible, not cut).
- Remy's left arm is on the desk in the face and X-ray shots, in the lap in the demo-hand shots (the demo camera never shows both at once).
