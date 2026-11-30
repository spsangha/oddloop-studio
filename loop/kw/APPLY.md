# real_body module: how to apply (branch kw-retarget-test only)

Files: `loop/kw/real_body.py`, `loop/kw/real_moves.py`, set/kit changes in `kwsets.py` + `kwrun.py`.
Motion data: `third_party/hold` (CC BY 4.0, credit HOLD), `third_party/kinemiq` (CC0, hand-keyed, optional only).

## Switch on
- In an episode: `import real_body as RB; RB.install(ep)` (or `ep.real_body = True`, or env `KW_REAL_BODY=1` with `RB.install(ep, auto=True)`).
- Parts can be switched off with env `KW_RB_FEET=0`, `KW_RB_HANDS=0`, `KW_RB_FINGERS=0`, `KW_RB_ARMS=0`.
- Moves: `mv = RB.Move(RM.Clip(RM.hold('E1')), h0, h1, seat=RB.find_seat(xy, face, hint=KW.SEAT_H[set]), face=(0, -1))`,
  then `RB.install(ep, moves={'Ben': (mv, t0)})` or call `RB.play_move(rt, ra, mv, t)` from a pose_hook.

## API
- `stand_real(p, G, ra=None, knee=11.0, rep=None, busy=())`: relaxed neutral stand. The targets are in `TUNE`:
  lumbar −10°, head forward 6°, elbows 13.5°, clavicles back 4°, thoracic solved so the shoulders sit over the hips, knees 11°.
  The arm hangs at the smallest abduction that keeps the whole hand ≥ 2 mm off the jeans; the gap stays under 1 cm.
  Fingers use `STAND_FINGERS` / `STAND_THUMB`.
- `sit_real(p, G, ra=None, seat=None, rep=None, busy=())`:
  - trouser bottom on the measured seat top;
  - real seated spine; shoulders down/back;
  - palms on the thighs at a 3 mm stand-off;
  - shins solved to the floor. A thigh perch is used only if the soles would otherwise float.
- `find_seat(xy, face=None, r=1.2, hint=None)`, `setup(p, G, ra)`, `relax_fingers(p, busy, rest)`, `play_move(rt, ra, move, t)`.
- Hands and feet are scaled only if the person's own ratio is more than 3% short of the ANSUR II p50 (capped at 1.15).
- Hands the kit is using (props/touch) are left alone.

## Kit changes (load time, this branch)
- Street bench: scaled uniformly so its measured seat top is 0.45 m, with its front edge 13 cm in front of the sitter's hip (`kwsets.BENCH_SEAT`).
- `KW.SEAT_H[set]` is overwritten with the measured top of the seat actually built (street bench, room chair, studio stool).
  The log line is `Saved-set seat_h`. The room chair change is not yet render-checked.

## Open limits (accepted for now)
- retarget4: the seated trunk sits 4–6° further forward than the HOLD source.
- retarget4: one foot dips 17 mm into the ground at frame 51; the start is shifted 0.32 m (~11% approach warp) to stay off the kerb.
- Seated upper arm: −0.5 to −11° behind the trunk line during the move; Maya −3.8° in the still (accepted).
- Tested on Ben, Maya and Howard (stand only); the other cast members are untested.
