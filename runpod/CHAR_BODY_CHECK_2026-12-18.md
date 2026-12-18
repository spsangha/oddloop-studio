# Character body check vs Human Generator - 18 Dec 2026

Owner 18 Dec 19:17 HKT: "Check the character body parts all positioned well like human gen?" Free sandbox check (no RunPod, US$0). Measure and rank only; nothing was changed.

## Summary

| character | checks | FAIL |
|---|---|---|
| Ben | 191 | 50 |
| Maya | 185 | 41 |
| Howard | 191 | 52 |
| Ruth | 191 | 52 |
| Sam | 167 | 42 |
| Remy | 155 | 40 |

## Findings in plain words

- Rest pose / build (A): every saved slot matches its untouched HG preset - rest bones 0.00 cm, skin geometry 0.0 mm in every region, HG values equal, eyes and teeth in place. Only A fail on the slots: in HG's IA pose our shoes sit 6-15 mm below the floor (HG preset soles -5.5 to +2.1 mm).
- The large differences come from the kit (graft + MakeHuman follow + CHILD_OF follow) and show in every shot: hand and palm bones +19 to +56 %, proximal finger bones -37 to -46 % (Remy: thumb +42 %), shoulder bones -2 to -18 %, legs 3.5-15 %, forearms 2.7-17.5 %; wrists twisted 48-166 deg against the forearm (HG's own poses 0-27 deg; candy-wrapper risk); feet 11-21 mm into the floor standing; seated feet either 34-38 mm off the floor (Ben, Ruth) or 12-41 mm into it (Howard, Remy, Sam), soles rolled 5-19 deg; arm skin through the torso up to 60 mm (HG's own pose up to 24 mm).
- Clothes: our tee / lab coat sit inside the skin more than HG dressing the same outfit (Howard tee 24.8 % vs 1.9 %); Ruth chinos show skin through 26 % vs 1.8 %.
- Confidence: the "skin poking through" number is noisy (HG's own fit already scores 55-85 %), so only the gap to HG is ranked. Spine metrics on the HG skeleton have a different zero from the real-motion data, so ours is judged against HG's own matching pose there. Nothing was changed in this task.

## Method

- OURS = the saved cast slot from kw-assets tag `hg-18dec` (`humgen/cast/<slot>.blend`). HG = the untouched Human Generator preset the slot came from, built fresh with `Human.from_preset` on the same HG base (sandbox HG content), age set to the cast age, IA pose. Same HG dressed in OUR outfit + shoes = clothes reference.
- A (rest pose / build): rest bone head/tail positions per region (cm), body proportions, HG shape-key / slider values, skin geometry difference per region (mm), eyes / teeth vs the head bone, clothes on the body vs HG dressing the same outfit, shoe soles on the floor. Plus the kit graft: bone length in our kit stand vs slot rest x graft scale (MakeHuman kit follow + CHILD_OF follow), eyes / teeth in the kit.
- B (in our shots): the real kit (`loop/kw/ep_bodycheck.py`, KW_HEADS=humgen) with three Short poses - stand (street), sit at a desk, right hand gripping a cup. Posture metrics (`loop/kw/posture_metrics.py`) vs real-human ranges (HOLD + ACCAD, `loop/kw/_rt/posture_real.json`, mean +/- max(2 sd, 5 deg / 3 cm / 0.3)); where HG's own matching library pose (Base IA Pose / HG_sitting_straight / HG_standing_talking_on_phone) is itself outside that range the metric zero differs on the HG skeleton, so ours is judged against HG's pose instead (marked "HG skeleton offset"). Wrist twist <= 20 deg, bend <= 30 deg standing (70 otherwise), side bend <= 30 deg; finger spread 3-40 deg; arm skin inside the torso <= HG's own pose + 20 verts and + 10 mm; feet pitch / roll <= 5 deg, sole -5..+5 mm on the floor; hand skin inside a prop <= 2 mm; clothes: garment inside the skin <= HG + 1 pp, skin poking through <= HG + 5 pp, median gap within 3 mm.
- Wrist twist = hand-bone twist about the forearm axis vs the rest pose (HG skin on the forearm does not twist with the hand, so a large value = candy-wrapper wrist).
- Scripts: `runpod/hg_bodycheck.py`, `runpod/bodycheck_lib.py`, `runpod/bodycheck_report.py`, `runpod/bodycheck_sheet.py`, `runpod/bodycheck_md.py`, `loop/kw/ep_bodycheck.py`.

## Ben

191 checks, 141 PASS, 50 FAIL. Sheet: `/home/user/workspace/kindawild/char_fix/2026-12-18_bodycheck/KW_Ben_bodycheck_2026-12-18.jpg`.

| area | part | result | ours | HG / real value | rule |
|---|---|---|---|---|---|
| A | kit graft: hand + palm bones length change | FAIL | +39.0 % (hand both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: finger bones length change | FAIL | -37.1 % (f_pinky.01 both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: shoulder bones length change | FAIL | -11.1 % (shoulder both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: arm bones length change | FAIL | +5.0 % (forearm both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: leg bones length change | FAIL | +3.5 % (shin both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | IA pose foot L: sole to floor | FAIL | -8.1 mm | 0.0 mm | |diff| <= 5 mm |
| A | IA pose foot R: sole to floor | FAIL | -8.1 mm | 0.0 mm | |diff| <= 5 mm |
| A | kit graft: eye bones length change | PASS | -0.2 % (eyeball_lookat_master) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: foot bones length change | PASS | -0.1 % (heel.02 both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: HG_TeethLower vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: HG_TeethUpper vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: HG_Eyes vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: spine / neck / head bones length change | PASS | +0.1 % (spine.001) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: breast bones length change | PASS | -0.0 % (breast both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | rest spine / neck / head bones (max head/tail shift) | PASS | 0.00 cm (spine.003) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest eye bones (max head/tail shift) | PASS | 0.00 cm (eyeball.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest shoulder bones (max head/tail shift) | PASS | 0.00 cm (shoulder.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest arm bones (max head/tail shift) | PASS | 0.00 cm (upper_arm.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest hand + palm bones (max head/tail shift) | PASS | 0.00 cm (palm.04.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest finger bones (max head/tail shift) | PASS | 0.00 cm (thumb.03.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest leg bones (max head/tail shift) | PASS | 0.00 cm (thigh.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest foot bones (max head/tail shift) | PASS | 0.00 cm (toe.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest breast bones (max head/tail shift) | PASS | 0.00 cm (breast.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | HG_Eyes position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethLower position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethUpper position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | proportion: height | PASS | 177.1 cm | 177.1 cm | |diff| <= 1.8 cm |
| A | proportion: shoulder width | PASS | 35.4 cm | 35.4 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm L | PASS | 25.7 cm | 25.7 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm R | PASS | 25.7 cm | 25.7 cm | |diff| <= 0.5 cm |
| A | proportion: forearm L | PASS | 24.9 cm | 24.9 cm | |diff| <= 0.5 cm |
| A | proportion: forearm R | PASS | 24.9 cm | 24.9 cm | |diff| <= 0.5 cm |
| A | proportion: hand L | PASS | 17.1 cm | 17.1 cm | |diff| <= 0.5 cm |
| A | proportion: hand R | PASS | 17.1 cm | 17.1 cm | |diff| <= 0.5 cm |
| A | proportion: thigh L | PASS | 46.1 cm | 46.1 cm | |diff| <= 0.5 cm |
| A | proportion: thigh R | PASS | 46.1 cm | 46.1 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg L | PASS | 41.9 cm | 41.9 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg R | PASS | 41.9 cm | 41.9 cm | |diff| <= 0.5 cm |
| A | proportion: foot L | PASS | 24.8 cm | 24.8 cm | |diff| <= 0.5 cm |
| A | proportion: foot R | PASS | 24.8 cm | 24.8 cm | |diff| <= 0.5 cm |
| A | proportion: neck length | PASS | 11.4 cm | 11.4 cm | |diff| <= 0.5 cm |
| A | proportion: head height | PASS | 30.5 cm | 30.5 cm | |diff| <= 0.5 cm |
| A | proportion: head width | PASS | 18.2 cm | 18.2 cm | |diff| <= 0.5 cm |
| A | proportion: head depth | PASS | 22.5 cm | 22.5 cm | |diff| <= 0.5 cm |
| A | proportion: hip width | PASS | 19.7 cm | 19.7 cm | |diff| <= 0.5 cm |
| A | proportion: torso (spine-neck) | PASS | 62.7 cm | 62.7 cm | |diff| <= 0.6 cm |
| A | skin shape head (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape torso (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape arms (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape hands (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape legs (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape feet (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape all (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | rest HG_Leather_Sneakers_Male: skin poking through | PASS | 47.83 % (max 20.0 mm) | 47.83 % (max 20.0 mm) | <= HG + 5.0 pp |
| A | rest HG_Leather_Sneakers_Male: garment inside the skin | PASS | 0.00 % (max 0.6 mm) | 0.00 % (max 0.6 mm) | <= HG + 1.0 pp |
| A | rest HG_Leather_Sneakers_Male: median gap to skin | PASS | 13.7 mm | 13.7 mm | |diff| <= 3 mm |
| A | rest HG_Skinny_Jeans_Male: skin poking through | PASS | 99.02 % (max 18.7 mm) | 99.02 % (max 18.7 mm) | <= HG + 5.0 pp |
| A | rest HG_Skinny_Jeans_Male: garment inside the skin | PASS | 0.03 % (max 1.2 mm) | 0.03 % (max 1.2 mm) | <= HG + 1.0 pp |
| A | rest HG_Skinny_Jeans_Male: median gap to skin | PASS | 6.5 mm | 6.5 mm | |diff| <= 3 mm |
| A | rest HG_TSHIRT_Male: skin poking through | PASS | 73.20 % (max 19.9 mm) | 73.20 % (max 19.9 mm) | <= HG + 5.0 pp |
| A | rest HG_TSHIRT_Male: garment inside the skin | PASS | 0.27 % (max 2.5 mm) | 0.27 % (max 2.5 mm) | <= HG + 1.0 pp |
| A | rest HG_TSHIRT_Male: median gap to skin | PASS | 5.8 mm | 5.8 mm | |diff| <= 3 mm |
| B | sit_desk: wrist_twist R | FAIL | 155.6 | |x| <= 20; HG 12.8 | human wrist range |
| B | hand_cup: wrist_twist R | FAIL | -144.3 | |x| <= 20; HG -0.0 | human wrist range |
| B | sit_desk: wrist_twist L | FAIL | -144.0 | |x| <= 20; HG 1.9 | human wrist range |
| B | sit_desk: foot L sole to floor | FAIL | 34.1 mm | -5..+5 mm | on the floor |
| B | sit_desk: foot R sole to floor | FAIL | 34.1 mm | -5..+5 mm | on the floor |
| B | sit_desk: arm L inside the torso | FAIL | 12 verts, max 59.7 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | sit_desk: arm R inside the torso | FAIL | 20 verts, max 59.4 mm | HG 23 verts, max 14.1 mm | <= HG + 20 verts and + 10 mm |
| B | stand: wrist_twist L | FAIL | 70.7 | |x| <= 20; HG 0.0 | human wrist range |
| B | stand: wrist_twist R | FAIL | -70.6 | |x| <= 20; HG -0.0 | human wrist range |
| B | hand_cup: wrist_twist L | FAIL | 70.4 | |x| <= 20; HG -27.2 | human wrist range |
| B | stand: arm L inside the torso | FAIL | 87 verts, max 59.0 mm | HG 42 verts, max 24.4 mm | <= HG + 20 verts and + 10 mm |
| B | stand: arm R inside the torso | FAIL | 96 verts, max 58.4 mm | HG 42 verts, max 24.4 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: arm L inside the torso | FAIL | 90 verts, max 60.0 mm | HG 23 verts, max 58.6 mm | <= HG + 20 verts and + 10 mm |
| B | stand: foot L sole to floor | FAIL | -12.1 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot L sole to floor | FAIL | -12.1 mm | -5..+5 mm | on the floor |
| B | stand: foot R sole to floor | FAIL | -12.0 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot R sole to floor | FAIL | -12.0 mm | -5..+5 mm | on the floor |
| B | sit_desk: s_curve_deg | FAIL | -17.2 | HG -5.3 +/- 5.0 (real 31.5; HG skeleton offset) | HG matching pose |
| B | hand_cup: wrist_dev R | FAIL | 70.4 | |x| <= 30; HG -0.0 | human wrist range |
| B | sit_desk: foot L roll on the floor | FAIL | -11.6 | |x| <= 5 | foot flat |
| B | sit_desk: foot R roll on the floor | FAIL | 11.5 | |x| <= 5 | foot flat |
| B | sit_desk: wrist_dev R | FAIL | 64.7 | |x| <= 30; HG -21.1 | human wrist range |
| B | sit_desk: lumbar_sag_deg | FAIL | 13.1 | HG 2.5 +/- 5.0 (real -18.1; HG skeleton offset) | HG matching pose |
| B | sit_desk: wrist_dev L | FAIL | -52.9 | |x| <= 30; HG 34.8 | human wrist range |
| B | sit_desk: ribcage_over_pelvis_cm | FAIL | 4.1 | HG -0.8 +/- 3.0 (real -6.4; HG skeleton offset) | HG matching pose |
| B | stand: foot L roll on the floor | FAIL | -8.1 | |x| <= 5 | foot flat |
| B | stand: foot R roll on the floor | FAIL | 8.1 | |x| <= 5 | foot flat |
| B | hand_cup: foot L roll on the floor | FAIL | -8.1 | |x| <= 5 | foot flat |
| B | hand_cup: foot R roll on the floor | FAIL | 8.1 | |x| <= 5 | foot flat |
| B | hand_cup: s_curve_deg | FAIL | -18.0 | HG -7.1 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | stand: s_curve_deg | FAIL | -18.0 | HG -7.3 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | sit_desk: trunk_sag_deg | FAIL | 3.1 | real -4.4 +/- 5.0; HG -0.6 | real-human range |
| B | hand_cup: shin_fwd_deg | FAIL | 2.0 | real 9.4 +/- 5.0; HG 6.8 | real-human range |
| B | stand: lumbar_sag_deg | FAIL | 12.9 | HG 2.5 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | hand_cup: lumbar_sag_deg | FAIL | 12.9 | HG 2.5 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | hand_cup: stance_width_over_hipw | FAIL | 1.79 | real 1.3 +/- 0.4; HG 1.46 | real-human range |
| B | sit_desk: wrist_flex R | FAIL | 70.4 | |x| <= 70; HG 2.9 | human wrist range |
| B | sit_desk: HG_Skinny_Jeans_Male: garment inside the skin | FAIL | 11.53 % (max 41.0 mm) | 4.90 % (max 36.7 mm) | <= HG + 1.0 pp |
| B | stand: HG_TSHIRT_Male: garment inside the skin | FAIL | 5.73 % (max 11.4 mm) | 1.75 % (max 9.2 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_TSHIRT_Male: garment inside the skin | FAIL | 5.45 % (max 17.3 mm) | 1.70 % (max 13.1 mm) | <= HG + 1.0 pp |
| B | hand_cup: HG_TSHIRT_Male: garment inside the skin | FAIL | 4.52 % (max 11.7 mm) | 2.20 % (max 11.1 mm) | <= HG + 1.0 pp |
| B | stand: HG_TSHIRT_Male: skin poking through | FAIL | 82.58 % (max 20.0 mm) | 74.53 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | sit_desk: HG_TSHIRT_Male: skin poking through | FAIL | 80.51 % (max 19.5 mm) | 73.86 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | stand: knee_flex_deg | PASS | 6.3 | real 11.0 +/- 5.0; HG 3.1 | real-human range |
| B | hand_cup: knee_flex_deg | PASS | 6.3 | real 11.0 +/- 5.0; HG 13.9 | real-human range |
| B | stand: wrist_out_of_hip_cm | PASS | 10.6 | real 17.7 +/- 8.4; HG 18.0 | real-human range |
| B | sit_desk: wrist_flex L | PASS | 59.6 | |x| <= 70; HG -11.4 | human wrist range |
| B | stand: shoulder_level_cm | PASS | 1.5 | <= 2.0; HG 0.0 | human range |
| B | hand_cup: wrist_flex R | PASS | 50.5 | |x| <= 70; HG -0.0 | human wrist range |
| B | stand: ribcage_over_pelvis_cm | PASS | 2.4 | real -0.6 +/- 4.2; HG -1.7 | real-human range |
| B | hand_cup: ribcage_over_pelvis_cm | PASS | 2.4 | real -0.6 +/- 4.2; HG -1.6 | real-human range |
| B | stand: elbow_flex_deg | PASS | 12.1 | real 26.9 +/- 21.6; HG 28.9 | real-human range |
| B | stand: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 0.0 | real-human range |
| B | stand: arm_abduct_deg | PASS | 8.7 | real 17.0 +/- 12.4; HG 8.3 | real-human range |
| B | hand_cup: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 7.9 | real-human range |
| B | stand: trunk_sag_deg | PASS | 2.4 | real -0.7 +/- 5.0; HG -1.7 | real-human range |
| B | sit_desk: shoulder_tilt_lat_deg | PASS | 1.4 | real 4.5 +/- 5.0; HG 0.8 | real-human range |
| B | hand_cup: trunk_sag_deg | PASS | 2.4 | real -0.7 +/- 5.0; HG -1.6 | real-human range |
| B | sit_desk: head_fwd_deg | PASS | 14.3 | HG 17.2 +/- 5.0 (real 0.0; HG skeleton offset) | HG matching pose |
| B | stand: foot L pitch on the floor | PASS | 2.8 | |x| <= 5 | foot flat |
| B | stand: foot R pitch on the floor | PASS | 2.8 | |x| <= 5 | foot flat |
| B | hand_cup: foot L pitch on the floor | PASS | 2.8 | |x| <= 5 | foot flat |
| B | hand_cup: foot R pitch on the floor | PASS | 2.8 | |x| <= 5 | foot flat |
| B | sit_desk: shoulder_level_cm | PASS | 1.0 | <= 2.0; HG 0.5 | human range |
| B | hand_cup: shoulder_tilt_lat_deg | PASS | 1.2 | real 3.4 +/- 5.0; HG 8.6 | real-human range |
| B | stand: shin_fwd_deg | PASS | 2.0 | HG 4.1 +/- 5.0 (real 9.4; HG skeleton offset) | HG matching pose |
| B | hand_cup: shoulder_level_cm | PASS | 0.8 | <= 2.0; HG 5.0 | human range |
| B | sit_desk: thoracic_sag_deg | PASS | -4.1 | HG -2.8 +/- 5.0 (real 13.4; HG skeleton offset) | HG matching pose |
| B | stand: stance_width_over_hipw | PASS | 1.79 | HG 1.89 +/- 0.4 (real 1.3; HG skeleton offset) | HG matching pose |
| B | stand: arm_flex_deg | PASS | -2.5 | real -5.2 +/- 10.6; HG -10.1 | real-human range |
| B | stand: shoulder_tilt_lat_deg | PASS | 2.2 | real 3.4 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: hand R inside prop kwp_cup.001 | PASS | 0 verts, max 0.3 mm | <= 2 mm | no penetration |
| B | stand: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | sit_desk: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.5 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: thoracic_sag_deg | PASS | -5.1 | HG -4.6 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | hand_cup: hand R inside prop kw_can | PASS | 0 verts, max 0.2 mm | <= 2 mm | no penetration |
| B | hand_cup: head_tilt_lat_deg | PASS | 0.6 | <= 8.0; HG -0.9 | human range |
| B | stand: thoracic_sag_deg | PASS | -5.1 | HG -4.8 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | stand: wrist_flex L | PASS | 1.7 | |x| <= 30; HG 0.0 | human wrist range |
| B | stand: wrist_flex R | PASS | 1.6 | |x| <= 30; HG -0.0 | human wrist range |
| B | stand: wrist_dev L | PASS | -1.1 | |x| <= 30; HG -0.0 | human wrist range |
| B | stand: wrist_dev R | PASS | 1.2 | |x| <= 30; HG 0.0 | human wrist range |
| B | sit_desk: head_tilt_lat_deg | PASS | -0.3 | <= 8.0; HG -3.0 | human range |
| B | hand_cup: wrist_flex L | PASS | 1.9 | |x| <= 70; HG 7.8 | human wrist range |
| B | hand_cup: wrist_dev L | PASS | -1.0 | |x| <= 30; HG 39.7 | human wrist range |
| B | stand: head_fwd_deg | PASS | 13.4 | real 12.9 +/- 23.2; HG 13.7 | real-human range |
| B | hand_cup: head_fwd_deg | PASS | 13.4 | real 12.9 +/- 23.2; HG 13.9 | real-human range |
| B | stand: head_tilt_lat_deg | PASS | 0.1 | <= 8.0; HG -0.0 | human range |
| B | stand: hip_angle_deg_L | PASS | 171.4 | 160-190 (straight stand); HG 173.0 | human stand |
| B | stand: hip_angle_deg_R | PASS | 171.3 | 160-190 (straight stand); HG 173.0 | human stand |
| B | stand: finger spread L (index-pinky) | PASS | 17.6 | 3-40; HG 14.1 | relaxed hand |
| B | stand: elbow L side gap to torso | PASS | 10.4 cm | 0.5-12 cm; HG 10.2 cm | relaxed arm hang |
| B | stand: finger spread R (index-pinky) | PASS | 17.6 | 3-40; HG 14.1 | relaxed hand |
| B | stand: elbow R side gap to torso | PASS | 10.4 cm | 0.5-12 cm; HG 10.2 cm | relaxed arm hang |
| B | sit_desk: hip_angle_deg_L | PASS | 88.5 | 80-125 (seated); HG 97.0 | human seated range |
| B | sit_desk: knee_angle_deg_L | PASS | 85.7 | 70-130 (seated); HG 94.3 | human seated range |
| B | sit_desk: hip_angle_deg_R | PASS | 88.5 | 80-125 (seated); HG 97.6 | human seated range |
| B | sit_desk: knee_angle_deg_R | PASS | 85.7 | 70-130 (seated); HG 94.3 | human seated range |
| B | sit_desk: finger spread L (index-pinky) | PASS | 17.6 | 3-40; HG 14.1 | relaxed hand |
| B | sit_desk: foot L pitch on the floor | PASS | -0.0 | |x| <= 5 | foot flat |
| B | sit_desk: finger spread R (index-pinky) | PASS | 17.6 | 3-40; HG 29.8 | relaxed hand |
| B | sit_desk: foot R pitch on the floor | PASS | -0.0 | |x| <= 5 | foot flat |
| B | hand_cup: finger spread L (index-pinky) | PASS | 17.6 | 3-40; HG 32.3 | relaxed hand |
| B | hand_cup: finger spread R (index-pinky) | PASS | 9.6 | 3-40; HG 15.6 | relaxed hand |
| B | hand_cup: arm R inside the torso | PASS | 3 verts, max 22.1 mm | HG 5 verts, max 59.2 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: hand R inside prop kwp_lid | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | hand_cup: hand R inside prop kwp_straw | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | hand_cup: HG_TSHIRT_Male: skin poking through | PASS | 81.30 % (max 20.0 mm) | 77.38 % (max 19.8 mm) | <= HG + 5.0 pp |
| B | stand: HG_Leather_Sneakers_Male: median gap to skin | PASS | 14.8 mm | 13.7 mm | |diff| <= 3 mm |
| B | hand_cup: HG_Leather_Sneakers_Male: median gap to skin | PASS | 14.8 mm | 13.7 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Leather_Sneakers_Male: median gap to skin | PASS | 14.8 mm | 13.8 mm | |diff| <= 3 mm |
| B | stand: HG_Skinny_Jeans_Male: median gap to skin | PASS | 7.3 mm | 6.5 mm | |diff| <= 3 mm |
| B | hand_cup: HG_Skinny_Jeans_Male: median gap to skin | PASS | 7.3 mm | 6.5 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Leather_Sneakers_Male: garment inside the skin | PASS | 0.25 % (max 5.8 mm) | 0.03 % (max 1.1 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_TSHIRT_Male: median gap to skin | PASS | 4.9 mm | 5.5 mm | |diff| <= 3 mm |
| B | hand_cup: HG_TSHIRT_Male: median gap to skin | PASS | 5.1 mm | 5.7 mm | |diff| <= 3 mm |
| B | stand: HG_TSHIRT_Male: median gap to skin | PASS | 5.1 mm | 5.5 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Skinny_Jeans_Male: median gap to skin | PASS | 6.5 mm | 6.2 mm | |diff| <= 3 mm |
| B | stand: HG_Skinny_Jeans_Male: skin poking through | PASS | 92.81 % (max 20.0 mm) | 99.02 % (max 18.7 mm) | <= HG + 5.0 pp |
| B | stand: HG_Skinny_Jeans_Male: garment inside the skin | PASS | 0.03 % (max 1.2 mm) | 0.03 % (max 1.2 mm) | <= HG + 1.0 pp |
| B | stand: HG_Leather_Sneakers_Male: skin poking through | PASS | 44.57 % (max 19.9 mm) | 47.83 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | stand: HG_Leather_Sneakers_Male: garment inside the skin | PASS | 0.00 % (max 0.8 mm) | 0.00 % (max 0.6 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_Skinny_Jeans_Male: skin poking through | PASS | 89.83 % (max 20.0 mm) | 93.42 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | sit_desk: HG_Leather_Sneakers_Male: skin poking through | PASS | 43.96 % (max 20.0 mm) | 47.77 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Skinny_Jeans_Male: skin poking through | PASS | 91.60 % (max 19.9 mm) | 99.03 % (max 19.7 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Skinny_Jeans_Male: garment inside the skin | PASS | 0.05 % (max 1.3 mm) | 0.53 % (max 6.2 mm) | <= HG + 1.0 pp |
| B | hand_cup: HG_Leather_Sneakers_Male: skin poking through | PASS | 44.57 % (max 19.9 mm) | 47.34 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Leather_Sneakers_Male: garment inside the skin | PASS | 0.00 % (max 0.8 mm) | 0.00 % (max 0.7 mm) | <= HG + 1.0 pp |

## Maya

185 checks, 144 PASS, 41 FAIL. Sheet: `/home/user/workspace/kindawild/char_fix/2026-12-18_bodycheck/KW_Maya_bodycheck_2026-12-18.jpg`.

| area | part | result | ours | HG / real value | rule |
|---|---|---|---|---|---|
| A | kit graft: finger bones length change | FAIL | -41.2 % (f_pinky.01 both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: hand + palm bones length change | FAIL | +28.2 % (hand both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: shoulder bones length change | FAIL | -18.3 % (shoulder both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: leg bones length change | FAIL | -14.1 % (thigh both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: arm bones length change | FAIL | -6.7 % (forearm both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | IA pose foot L: sole to floor | FAIL | -10.4 mm | 1.3 mm | |diff| <= 5 mm |
| A | IA pose foot R: sole to floor | FAIL | -10.3 mm | 1.3 mm | |diff| <= 5 mm |
| A | kit graft: eye bones length change | PASS | +0.2 % (eyeball both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: foot bones length change | PASS | -0.2 % (toe both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: HG_TeethUpper vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: breast bones length change | PASS | -0.1 % (breast both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: spine / neck / head bones length change | PASS | -0.1 % (spine.002) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: HG_Eyes vs head bone | PASS | 0.0 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: HG_TeethLower vs head bone | PASS | 0.0 mm off | 0 mm (slot) | <= 1.5 mm |
| A | rest spine / neck / head bones (max head/tail shift) | PASS | 0.00 cm (spine.003) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest eye bones (max head/tail shift) | PASS | 0.00 cm (eyeball.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest shoulder bones (max head/tail shift) | PASS | 0.00 cm (shoulder.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest arm bones (max head/tail shift) | PASS | 0.00 cm (upper_arm.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest hand + palm bones (max head/tail shift) | PASS | 0.00 cm (palm.04.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest finger bones (max head/tail shift) | PASS | 0.00 cm (thumb.03.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest leg bones (max head/tail shift) | PASS | 0.00 cm (thigh.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest foot bones (max head/tail shift) | PASS | 0.00 cm (toe.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest breast bones (max head/tail shift) | PASS | 0.00 cm (breast.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | HG_Eyes position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethLower position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethUpper position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | proportion: height | PASS | 180.0 cm | 180.0 cm | |diff| <= 1.8 cm |
| A | proportion: shoulder width | PASS | 36.0 cm | 36.0 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm L | PASS | 26.1 cm | 26.1 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm R | PASS | 26.1 cm | 26.1 cm | |diff| <= 0.5 cm |
| A | proportion: forearm L | PASS | 25.5 cm | 25.5 cm | |diff| <= 0.5 cm |
| A | proportion: forearm R | PASS | 25.5 cm | 25.5 cm | |diff| <= 0.5 cm |
| A | proportion: hand L | PASS | 17.4 cm | 17.4 cm | |diff| <= 0.5 cm |
| A | proportion: hand R | PASS | 17.4 cm | 17.4 cm | |diff| <= 0.5 cm |
| A | proportion: thigh L | PASS | 47.8 cm | 47.8 cm | |diff| <= 0.5 cm |
| A | proportion: thigh R | PASS | 47.8 cm | 47.8 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg L | PASS | 41.5 cm | 41.5 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg R | PASS | 41.5 cm | 41.5 cm | |diff| <= 0.5 cm |
| A | proportion: foot L | PASS | 24.6 cm | 24.6 cm | |diff| <= 0.5 cm |
| A | proportion: foot R | PASS | 24.6 cm | 24.6 cm | |diff| <= 0.5 cm |
| A | proportion: neck length | PASS | 11.6 cm | 11.6 cm | |diff| <= 0.5 cm |
| A | proportion: head height | PASS | 30.0 cm | 30.0 cm | |diff| <= 0.5 cm |
| A | proportion: head width | PASS | 17.8 cm | 17.8 cm | |diff| <= 0.5 cm |
| A | proportion: head depth | PASS | 21.8 cm | 21.8 cm | |diff| <= 0.5 cm |
| A | proportion: hip width | PASS | 20.7 cm | 20.7 cm | |diff| <= 0.5 cm |
| A | proportion: torso (spine-neck) | PASS | 64.2 cm | 64.2 cm | |diff| <= 0.6 cm |
| A | skin shape head (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape torso (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape arms (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape hands (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape legs (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape feet (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape all (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | rest HG_Leather_Sneakers_Female: skin poking through | PASS | 58.71 % (max 20.0 mm) | 58.71 % (max 20.0 mm) | <= HG + 5.0 pp |
| A | rest HG_Leather_Sneakers_Female: garment inside the skin | PASS | 0.00 % (max 0.8 mm) | 0.00 % (max 0.8 mm) | <= HG + 1.0 pp |
| A | rest HG_Leather_Sneakers_Female: median gap to skin | PASS | 12.0 mm | 12.0 mm | |diff| <= 3 mm |
| A | rest HG_Skinny_Jeans_Female: skin poking through | PASS | 97.17 % (max 18.3 mm) | 97.17 % (max 18.3 mm) | <= HG + 5.0 pp |
| A | rest HG_Skinny_Jeans_Female: garment inside the skin | PASS | 0.00 % (max 0.2 mm) | 0.00 % (max 0.2 mm) | <= HG + 1.0 pp |
| A | rest HG_Skinny_Jeans_Female: median gap to skin | PASS | 6.4 mm | 6.4 mm | |diff| <= 3 mm |
| A | rest HG_TSHIRT_Female: skin poking through | PASS | 94.58 % (max 20.0 mm) | 94.58 % (max 20.0 mm) | <= HG + 5.0 pp |
| A | rest HG_TSHIRT_Female: garment inside the skin | PASS | 0.25 % (max 1.7 mm) | 0.25 % (max 1.7 mm) | <= HG + 1.0 pp |
| A | rest HG_TSHIRT_Female: median gap to skin | PASS | 6.5 mm | 6.5 mm | |diff| <= 3 mm |
| B | sit_desk: wrist_twist L | FAIL | -154.4 | |x| <= 20; HG 1.9 | human wrist range |
| B | sit_desk: wrist_twist R | FAIL | 152.7 | |x| <= 20; HG 12.9 | human wrist range |
| B | sit_desk: arm L inside the torso | FAIL | 19 verts, max 53.1 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: arm R inside the torso | FAIL | 14 verts, max 48.9 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | stand: arm R inside the torso | FAIL | 59 verts, max 58.7 mm | HG 5 verts, max 11.9 mm | <= HG + 20 verts and + 10 mm |
| B | stand: arm L inside the torso | FAIL | 59 verts, max 58.2 mm | HG 5 verts, max 11.9 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: wrist_twist L | FAIL | 81.3 | |x| <= 20; HG -27.2 | human wrist range |
| B | stand: wrist_twist L | FAIL | 80.7 | |x| <= 20; HG 0.0 | human wrist range |
| B | stand: wrist_twist R | FAIL | -80.8 | |x| <= 20; HG 0.0 | human wrist range |
| B | sit_desk: arm R inside the torso | FAIL | 18 verts, max 52.1 mm | HG 5 verts, max 23.8 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: arm L inside the torso | FAIL | 58 verts, max 57.9 mm | HG 6 verts, max 58.2 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: wrist_twist R | FAIL | -50.8 | |x| <= 20; HG -0.0 | human wrist range |
| B | sit_desk: wrist_dev R | FAIL | 66.3 | |x| <= 30; HG -21.1 | human wrist range |
| B | sit_desk: wrist_dev L | FAIL | -65.9 | |x| <= 30; HG 34.8 | human wrist range |
| B | stand: foot L sole to floor | FAIL | -10.8 mm | -5..+5 mm | on the floor |
| B | stand: foot R sole to floor | FAIL | -10.8 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot L sole to floor | FAIL | -10.8 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot R sole to floor | FAIL | -10.8 mm | -5..+5 mm | on the floor |
| B | sit_desk: s_curve_deg | FAIL | -13.5 | HG -4.5 +/- 5.0 (real 31.5; HG skeleton offset) | HG matching pose |
| B | stand: foot R roll on the floor | FAIL | 8.8 | |x| <= 5 | foot flat |
| B | hand_cup: foot R roll on the floor | FAIL | 8.8 | |x| <= 5 | foot flat |
| B | stand: foot L roll on the floor | FAIL | -8.7 | |x| <= 5 | foot flat |
| B | hand_cup: foot L roll on the floor | FAIL | -8.7 | |x| <= 5 | foot flat |
| B | hand_cup: wrist_dev R | FAIL | 42.5 | |x| <= 30; HG -0.0 | human wrist range |
| B | hand_cup: shin_fwd_deg | FAIL | 2.8 | real 9.4 +/- 5.0; HG 6.9 | real-human range |
| B | sit_desk: lumbar_sag_deg | FAIL | 7.3 | HG 1.8 +/- 5.0 (real -18.1; HG skeleton offset) | HG matching pose |
| B | hand_cup: stance_width_over_hipw | FAIL | 1.73 | real 1.3 +/- 0.4; HG 1.41 | real-human range |
| B | sit_desk: wrist_flex R | FAIL | 73.7 | |x| <= 70; HG 2.8 | human wrist range |
| B | sit_desk: wrist_flex L | FAIL | 72.2 | |x| <= 70; HG -11.4 | human wrist range |
| B | sit_desk: head_fwd_deg | FAIL | 12.6 | HG 17.7 +/- 5.0 (real 0.0; HG skeleton offset) | HG matching pose |
| B | stand: HG_TSHIRT_Female: garment inside the skin | FAIL | 3.40 % (max 6.2 mm) | 0.65 % (max 5.1 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_TSHIRT_Female: garment inside the skin | FAIL | 2.35 % (max 4.5 mm) | 0.53 % (max 5.8 mm) | <= HG + 1.0 pp |
| B | hand_cup: HG_TSHIRT_Female: skin poking through | FAIL | 92.31 % (max 19.8 mm) | 84.71 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_TSHIRT_Female: garment inside the skin | FAIL | 2.95 % (max 6.1 mm) | 1.77 % (max 4.5 mm) | <= HG + 1.0 pp |
| B | stand: elbow_flex_deg | PASS | 5.3 | real 26.9 +/- 21.6; HG 30.2 | real-human range |
| B | hand_cup: s_curve_deg | PASS | -13.0 | HG -6.3 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | stand: s_curve_deg | PASS | -12.8 | HG -6.5 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | sit_desk: trunk_sag_deg | PASS | -0.1 | real -4.4 +/- 5.0; HG -0.9 | real-human range |
| B | stand: lumbar_sag_deg | PASS | 7.4 | HG 1.8 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | hand_cup: lumbar_sag_deg | PASS | 7.4 | HG 1.8 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | sit_desk: shoulder_tilt_lat_deg | PASS | 0.7 | real 4.5 +/- 5.0; HG 0.8 | real-human range |
| B | sit_desk: thoracic_sag_deg | PASS | -6.2 | HG -2.7 +/- 5.0 (real 13.4; HG skeleton offset) | HG matching pose |
| B | stand: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 0.0 | real-human range |
| B | hand_cup: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 8.5 | real-human range |
| B | stand: arm_flex_deg | PASS | 1.8 | real -5.2 +/- 10.6; HG -10.5 | real-human range |
| B | stand: knee_flex_deg | PASS | 7.8 | real 11.0 +/- 5.0; HG 2.7 | real-human range |
| B | hand_cup: knee_flex_deg | PASS | 7.8 | real 11.0 +/- 5.0; HG 13.7 | real-human range |
| B | stand: shoulder_tilt_lat_deg | PASS | 0.3 | real 3.4 +/- 5.0; HG 0.0 | real-human range |
| B | stand: arm_abduct_deg | PASS | 9.4 | real 17.0 +/- 12.4; HG 7.7 | real-human range |
| B | stand: wrist_out_of_hip_cm | PASS | 12.6 | real 17.7 +/- 8.4; HG 17.5 | real-human range |
| B | hand_cup: shoulder_level_cm | PASS | 0.8 | <= 2.0; HG 4.9 | human range |
| B | hand_cup: shoulder_tilt_lat_deg | PASS | 1.5 | real 3.4 +/- 5.0; HG 8.2 | real-human range |
| B | sit_desk: ribcage_over_pelvis_cm | PASS | -0.2 | HG -1.1 +/- 3.0 (real -6.4; HG skeleton offset) | HG matching pose |
| B | stand: shin_fwd_deg | PASS | 2.8 | HG 4.2 +/- 5.0 (real 9.4; HG skeleton offset) | HG matching pose |
| B | hand_cup: wrist_flex R | PASS | 18.5 | |x| <= 70; HG -0.0 | human wrist range |
| B | stand: ribcage_over_pelvis_cm | PASS | 0.4 | real -0.6 +/- 4.2; HG -1.9 | real-human range |
| B | stand: trunk_sag_deg | PASS | 0.4 | real -0.7 +/- 5.0; HG -2.0 | real-human range |
| B | hand_cup: thoracic_sag_deg | PASS | -5.6 | HG -4.5 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | hand_cup: ribcage_over_pelvis_cm | PASS | 0.3 | real -0.6 +/- 4.2; HG -1.8 | real-human range |
| B | stand: stance_width_over_hipw | PASS | 1.73 | HG 1.81 +/- 0.4 (real 1.3; HG skeleton offset) | HG matching pose |
| B | sit_desk: shoulder_level_cm | PASS | 0.4 | <= 2.0; HG 0.5 | human range |
| B | hand_cup: trunk_sag_deg | PASS | 0.3 | real -0.7 +/- 5.0; HG -1.9 | real-human range |
| B | hand_cup: hand R inside prop kwp_cup.001 | PASS | 0 verts, max 0.3 mm | <= 2 mm | no penetration |
| B | stand: thoracic_sag_deg | PASS | -5.4 | HG -4.7 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | stand: wrist_flex L | PASS | 4.1 | |x| <= 30; HG -0.0 | human wrist range |
| B | stand: wrist_flex R | PASS | 4.3 | |x| <= 30; HG -0.0 | human wrist range |
| B | stand: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | stand: wrist_dev R | PASS | -3.5 | |x| <= 30; HG -0.0 | human wrist range |
| B | hand_cup: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | stand: wrist_dev L | PASS | 3.2 | |x| <= 30; HG 0.0 | human wrist range |
| B | hand_cup: head_tilt_lat_deg | PASS | -0.9 | <= 8.0; HG -1.2 | human range |
| B | stand: shoulder_level_cm | PASS | 0.2 | <= 2.0; HG 0.0 | human range |
| B | sit_desk: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.5 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: wrist_dev L | PASS | 2.9 | |x| <= 30; HG 39.6 | human wrist range |
| B | stand: foot L pitch on the floor | PASS | 0.4 | |x| <= 5 | foot flat |
| B | stand: foot R pitch on the floor | PASS | 0.4 | |x| <= 5 | foot flat |
| B | hand_cup: foot L pitch on the floor | PASS | 0.4 | |x| <= 5 | foot flat |
| B | hand_cup: foot R pitch on the floor | PASS | 0.4 | |x| <= 5 | foot flat |
| B | sit_desk: head_tilt_lat_deg | PASS | 0.5 | <= 8.0; HG -3.0 | human range |
| B | hand_cup: wrist_flex L | PASS | 4.1 | |x| <= 70; HG 7.7 | human wrist range |
| B | stand: head_fwd_deg | PASS | 13.5 | real 12.9 +/- 23.2; HG 14.2 | real-human range |
| B | stand: head_tilt_lat_deg | PASS | -0.2 | <= 8.0; HG -0.0 | human range |
| B | hand_cup: head_fwd_deg | PASS | 13.3 | real 12.9 +/- 23.2; HG 14.4 | real-human range |
| B | stand: hip_angle_deg_L | PASS | 171.7 | 160-190 (straight stand); HG 173.4 | human stand |
| B | stand: hip_angle_deg_R | PASS | 171.9 | 160-190 (straight stand); HG 173.4 | human stand |
| B | stand: finger spread L (index-pinky) | PASS | 20.5 | 3-40; HG 14.0 | relaxed hand |
| B | stand: elbow L side gap to torso | PASS | 9.1 cm | 0.5-12 cm; HG 13.4 cm | relaxed arm hang |
| B | stand: finger spread R (index-pinky) | PASS | 20.5 | 3-40; HG 14.0 | relaxed hand |
| B | stand: elbow R side gap to torso | PASS | 9.0 cm | 0.5-12 cm; HG 13.4 cm | relaxed arm hang |
| B | sit_desk: hip_angle_deg_L | PASS | 90.7 | 80-125 (seated); HG 97.6 | human seated range |
| B | sit_desk: knee_angle_deg_L | PASS | 84.4 | 70-130 (seated); HG 94.5 | human seated range |
| B | sit_desk: hip_angle_deg_R | PASS | 90.6 | 80-125 (seated); HG 98.1 | human seated range |
| B | sit_desk: knee_angle_deg_R | PASS | 84.4 | 70-130 (seated); HG 94.5 | human seated range |
| B | sit_desk: finger spread L (index-pinky) | PASS | 20.5 | 3-40; HG 14.0 | relaxed hand |
| B | sit_desk: finger spread R (index-pinky) | PASS | 20.5 | 3-40; HG 29.6 | relaxed hand |
| B | hand_cup: finger spread L (index-pinky) | PASS | 20.5 | 3-40; HG 32.1 | relaxed hand |
| B | hand_cup: finger spread R (index-pinky) | PASS | 11.2 | 3-40; HG 15.3 | relaxed hand |
| B | hand_cup: hand R inside prop kw_can | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | hand_cup: hand R inside prop kwp_lid | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | hand_cup: hand R inside prop kwp_straw | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | stand: HG_TSHIRT_Female: median gap to skin | PASS | 4.3 mm | 6.5 mm | |diff| <= 3 mm |
| B | sit_desk: HG_TSHIRT_Female: median gap to skin | PASS | 4.2 mm | 6.2 mm | |diff| <= 3 mm |
| B | hand_cup: HG_TSHIRT_Female: median gap to skin | PASS | 4.2 mm | 5.7 mm | |diff| <= 3 mm |
| B | stand: HG_Skinny_Jeans_Female: median gap to skin | PASS | 5.1 mm | 6.4 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Leather_Sneakers_Female: median gap to skin | PASS | 11.0 mm | 12.2 mm | |diff| <= 3 mm |
| B | hand_cup: HG_Skinny_Jeans_Female: median gap to skin | PASS | 5.1 mm | 6.3 mm | |diff| <= 3 mm |
| B | hand_cup: HG_Leather_Sneakers_Female: median gap to skin | PASS | 11.0 mm | 12.2 mm | |diff| <= 3 mm |
| B | stand: HG_Leather_Sneakers_Female: median gap to skin | PASS | 11.0 mm | 12.0 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Skinny_Jeans_Female: median gap to skin | PASS | 4.9 mm | 5.8 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Skinny_Jeans_Female: skin poking through | PASS | 98.00 % (max 19.9 mm) | 97.06 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | stand: HG_Skinny_Jeans_Female: garment inside the skin | PASS | 0.12 % (max 2.1 mm) | 0.00 % (max 0.2 mm) | <= HG + 1.0 pp |
| B | stand: HG_TSHIRT_Female: skin poking through | PASS | 93.38 % (max 19.8 mm) | 94.58 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | stand: HG_Skinny_Jeans_Female: skin poking through | PASS | 95.71 % (max 19.9 mm) | 97.17 % (max 18.3 mm) | <= HG + 5.0 pp |
| B | stand: HG_Leather_Sneakers_Female: skin poking through | PASS | 55.03 % (max 19.7 mm) | 58.71 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | stand: HG_Leather_Sneakers_Female: garment inside the skin | PASS | 0.00 % (max 0.8 mm) | 0.00 % (max 0.8 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_TSHIRT_Female: skin poking through | PASS | 92.62 % (max 19.2 mm) | 95.68 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | sit_desk: HG_Skinny_Jeans_Female: garment inside the skin | PASS | 4.15 % (max 27.7 mm) | 4.58 % (max 37.5 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_Leather_Sneakers_Female: skin poking through | PASS | 55.51 % (max 19.7 mm) | 57.38 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | sit_desk: HG_Leather_Sneakers_Female: garment inside the skin | PASS | 0.00 % (max 0.9 mm) | 0.05 % (max 1.9 mm) | <= HG + 1.0 pp |
| B | hand_cup: HG_Skinny_Jeans_Female: skin poking through | PASS | 95.38 % (max 19.9 mm) | 98.11 % (max 19.8 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Skinny_Jeans_Female: garment inside the skin | PASS | 0.12 % (max 2.1 mm) | 0.53 % (max 5.7 mm) | <= HG + 1.0 pp |
| B | hand_cup: HG_Leather_Sneakers_Female: skin poking through | PASS | 55.03 % (max 19.7 mm) | 58.24 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Leather_Sneakers_Female: garment inside the skin | PASS | 0.00 % (max 0.8 mm) | 0.00 % (max 0.8 mm) | <= HG + 1.0 pp |

## Howard

191 checks, 139 PASS, 52 FAIL. Sheet: `/home/user/workspace/kindawild/char_fix/2026-12-18_bodycheck/KW_Howard_bodycheck_2026-12-18.jpg`. HG same-outfit reference unavailable for `footwear/male/Office/HG_Leather_Dress_Shoe.blend` (not in the sandbox HG content), so those clothes / shoe fit rows are not scored.

| area | part | result | ours | HG / real value | rule |
|---|---|---|---|---|---|
| A | kit graft: finger bones length change | FAIL | -44.2 % (f_pinky.01 both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: hand + palm bones length change | FAIL | +22.8 % (hand both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: leg bones length change | FAIL | +14.8 % (shin both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: shoulder bones length change | FAIL | -12.6 % (shoulder both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: arm bones length change | FAIL | -6.5 % (forearm both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | IA pose foot L: sole to floor | FAIL | -9.6 mm | 1.5 mm | |diff| <= 5 mm |
| A | IA pose foot R: sole to floor | FAIL | -9.6 mm | 1.5 mm | |diff| <= 5 mm |
| A | kit graft: HG_TeethLower vs head bone | PASS | 1.5 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: eye bones length change | PASS | -0.3 % (eyeball both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: HG_Eyes vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: HG_TeethUpper vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: foot bones length change | PASS | +0.1 % (toe both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: spine / neck / head bones length change | PASS | -0.0 % (spine.002) | 0 % (slot rest x graft scale) | <= 2 % |
| A | rest spine / neck / head bones (max head/tail shift) | PASS | 0.00 cm (spine.003) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest eye bones (max head/tail shift) | PASS | 0.00 cm (eyeball.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest shoulder bones (max head/tail shift) | PASS | 0.00 cm (shoulder.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest arm bones (max head/tail shift) | PASS | 0.00 cm (upper_arm.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest hand + palm bones (max head/tail shift) | PASS | 0.00 cm (palm.04.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest finger bones (max head/tail shift) | PASS | 0.00 cm (thumb.03.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest leg bones (max head/tail shift) | PASS | 0.00 cm (thigh.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest foot bones (max head/tail shift) | PASS | 0.00 cm (toe.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest breast bones (max head/tail shift) | PASS | 0.00 cm (breast.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | HG_Eyes position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethLower position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethUpper position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | kit graft: breast bones length change | PASS | -0.0 % (breast both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | rest HG_Skinny_Jeans: skin poking through | PASS | 97.35 % (max 19.8 mm) | 95.83 % (max 19.8 mm) | <= HG + 5.0 pp |
| A | rest HG_TSHIRT: skin poking through | PASS | 96.99 % (max 19.9 mm) | 96.15 % (max 19.5 mm) | <= HG + 5.0 pp |
| A | rest HG_Skinny_Jeans: median gap to skin | PASS | 8.3 mm | 8.4 mm | |diff| <= 3 mm |
| A | proportion: height | PASS | 166.9 cm | 166.9 cm | |diff| <= 1.7 cm |
| A | proportion: shoulder width | PASS | 33.0 cm | 33.0 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm L | PASS | 24.4 cm | 24.4 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm R | PASS | 24.4 cm | 24.4 cm | |diff| <= 0.5 cm |
| A | proportion: forearm L | PASS | 23.8 cm | 23.8 cm | |diff| <= 0.5 cm |
| A | proportion: forearm R | PASS | 23.8 cm | 23.8 cm | |diff| <= 0.5 cm |
| A | proportion: hand L | PASS | 16.9 cm | 16.9 cm | |diff| <= 0.5 cm |
| A | proportion: hand R | PASS | 16.9 cm | 16.9 cm | |diff| <= 0.5 cm |
| A | proportion: thigh L | PASS | 42.7 cm | 42.7 cm | |diff| <= 0.5 cm |
| A | proportion: thigh R | PASS | 42.7 cm | 42.7 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg L | PASS | 38.7 cm | 38.7 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg R | PASS | 38.7 cm | 38.7 cm | |diff| <= 0.5 cm |
| A | proportion: foot L | PASS | 24.5 cm | 24.5 cm | |diff| <= 0.5 cm |
| A | proportion: foot R | PASS | 24.5 cm | 24.5 cm | |diff| <= 0.5 cm |
| A | proportion: neck length | PASS | 9.8 cm | 9.8 cm | |diff| <= 0.5 cm |
| A | proportion: head height | PASS | 29.1 cm | 29.1 cm | |diff| <= 0.5 cm |
| A | proportion: head width | PASS | 18.2 cm | 18.2 cm | |diff| <= 0.5 cm |
| A | proportion: head depth | PASS | 22.6 cm | 22.6 cm | |diff| <= 0.5 cm |
| A | proportion: hip width | PASS | 18.6 cm | 18.6 cm | |diff| <= 0.5 cm |
| A | proportion: torso (spine-neck) | PASS | 60.3 cm | 60.3 cm | |diff| <= 0.6 cm |
| A | skin shape head (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape torso (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape arms (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape hands (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape legs (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape feet (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape all (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | rest HG_Lab_Coat: skin poking through | PASS | 48.14 % (max 20.0 mm) | 53.21 % (max 19.9 mm) | <= HG + 5.0 pp |
| A | rest HG_Lab_Coat: garment inside the skin | PASS | 0.00 % (max 0.0 mm) | 0.00 % (max 0.0 mm) | <= HG + 1.0 pp |
| A | rest HG_Lab_Coat: median gap to skin | PASS | 21.9 mm | 21.9 mm | |diff| <= 3 mm |
| A | rest HG_Skinny_Jeans: garment inside the skin | PASS | 0.00 % (max 0.5 mm) | 0.00 % (max 0.0 mm) | <= HG + 1.0 pp |
| A | rest HG_TSHIRT: garment inside the skin | PASS | 1.01 % (max 5.0 mm) | 1.01 % (max 5.0 mm) | <= HG + 1.0 pp |
| A | rest HG_TSHIRT: median gap to skin | PASS | 6.3 mm | 6.3 mm | |diff| <= 3 mm |
| B | sit_desk: wrist_twist L | FAIL | -162.9 | |x| <= 20; HG 2.2 | human wrist range |
| B | sit_desk: wrist_twist R | FAIL | 162.0 | |x| <= 20; HG 12.7 | human wrist range |
| B | stand: foot L sole to floor | FAIL | -20.9 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot L sole to floor | FAIL | -20.9 mm | -5..+5 mm | on the floor |
| B | stand: foot R sole to floor | FAIL | -20.8 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot R sole to floor | FAIL | -20.8 mm | -5..+5 mm | on the floor |
| B | hand_cup: arm L inside the torso | FAIL | 92 verts, max 56.1 mm | HG 12 verts, max 55.0 mm | <= HG + 20 verts and + 10 mm |
| B | stand: wrist_twist R | FAIL | -78.4 | |x| <= 20; HG -0.0 | human wrist range |
| B | stand: wrist_twist L | FAIL | 77.6 | |x| <= 20; HG -0.0 | human wrist range |
| B | hand_cup: wrist_twist L | FAIL | 76.0 | |x| <= 20; HG -26.8 | human wrist range |
| B | stand: arm R inside the torso | FAIL | 96 verts, max 56.9 mm | HG 48 verts, max 25.0 mm | <= HG + 20 verts and + 10 mm |
| B | sit_desk: arm L inside the torso | FAIL | 5 verts, max 28.3 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | stand: arm L inside the torso | FAIL | 81 verts, max 53.2 mm | HG 49 verts, max 25.0 mm | <= HG + 20 verts and + 10 mm |
| B | sit_desk: foot L sole to floor | FAIL | -12.3 mm | -5..+5 mm | on the floor |
| B | sit_desk: foot R sole to floor | FAIL | -12.3 mm | -5..+5 mm | on the floor |
| B | hand_cup: wrist_twist R | FAIL | -48.4 | |x| <= 20; HG -0.0 | human wrist range |
| B | sit_desk: foot R roll on the floor | FAIL | 11.5 | |x| <= 5 | foot flat |
| B | sit_desk: s_curve_deg | FAIL | -15.8 | HG -4.4 +/- 5.0 (real 31.5; HG skeleton offset) | HG matching pose |
| B | sit_desk: foot L roll on the floor | FAIL | -11.4 | |x| <= 5 | foot flat |
| B | sit_desk: wrist_dev L | FAIL | -66.2 | |x| <= 30; HG 34.8 | human wrist range |
| B | sit_desk: wrist_dev R | FAIL | 66.4 | |x| <= 30; HG -21.3 | human wrist range |
| B | hand_cup: wrist_dev R | FAIL | 58.6 | |x| <= 30; HG -0.0 | human wrist range |
| B | sit_desk: lumbar_sag_deg | FAIL | 11.0 | HG 1.8 +/- 5.0 (real -18.1; HG skeleton offset) | HG matching pose |
| B | hand_cup: arm R inside the torso | FAIL | 3 verts, max 18.4 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | sit_desk: arm R inside the torso | FAIL | 3 verts, max 27.5 mm | HG 17 verts, max 12.3 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: s_curve_deg | FAIL | -15.9 | HG -6.3 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | stand: lumbar_sag_deg | FAIL | 11.0 | HG 1.8 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | stand: s_curve_deg | FAIL | -15.1 | HG -6.4 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | hand_cup: lumbar_sag_deg | FAIL | 11.0 | HG 1.8 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | stand: shin_fwd_deg | FAIL | 3.3 | real 9.4 +/- 5.0; HG 4.4 | real-human range |
| B | hand_cup: shin_fwd_deg | FAIL | 3.3 | real 9.4 +/- 5.0; HG 7.0 | real-human range |
| B | sit_desk: trunk_sag_deg | FAIL | 1.5 | real -4.4 +/- 5.0; HG -0.9 | real-human range |
| B | sit_desk: ribcage_over_pelvis_cm | FAIL | 2.0 | HG -1.2 +/- 3.0 (real -6.4; HG skeleton offset) | HG matching pose |
| B | stand: foot L roll on the floor | FAIL | -5.1 | |x| <= 5 | foot flat |
| B | stand: foot R roll on the floor | FAIL | 5.1 | |x| <= 5 | foot flat |
| B | hand_cup: foot L roll on the floor | FAIL | -5.1 | |x| <= 5 | foot flat |
| B | hand_cup: foot R roll on the floor | FAIL | 5.1 | |x| <= 5 | foot flat |
| B | sit_desk: HG_TSHIRT: garment inside the skin | FAIL | 24.79 % (max 13.7 mm) | 1.91 % (max 8.5 mm) | <= HG + 1.0 pp |
| B | hand_cup: HG_TSHIRT: garment inside the skin | FAIL | 22.85 % (max 10.4 mm) | 0.43 % (max 4.4 mm) | <= HG + 1.0 pp |
| B | stand: HG_TSHIRT: garment inside the skin | FAIL | 22.90 % (max 10.4 mm) | 1.04 % (max 5.0 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_Lab_Coat: garment inside the skin | FAIL | 7.65 % (max 46.5 mm) | 3.67 % (max 36.9 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_Lab_Coat: median gap to skin | FAIL | 11.9 mm | 19.8 mm | |diff| <= 3 mm |
| B | hand_cup: HG_Lab_Coat: median gap to skin | FAIL | 14.5 mm | 20.9 mm | |diff| <= 3 mm |
| B | stand: HG_Lab_Coat: median gap to skin | FAIL | 14.7 mm | 20.9 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Lab_Coat: skin poking through | FAIL | 63.23 % (max 20.0 mm) | 54.62 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | sit_desk: wrist_flex R | PASS | 68.5 | |x| <= 70; HG 2.8 | human wrist range |
| B | sit_desk: wrist_flex L | PASS | 67.3 | |x| <= 70; HG -11.5 | human wrist range |
| B | stand: elbow_flex_deg | PASS | 9.0 | real 26.9 +/- 21.6; HG 27.9 | real-human range |
| B | sit_desk: shoulder_tilt_lat_deg | PASS | 0.4 | real 4.5 +/- 5.0; HG 0.9 | real-human range |
| B | sit_desk: head_fwd_deg | PASS | 16.1 | HG 19.7 +/- 5.0 (real 0.0; HG skeleton offset) | HG matching pose |
| B | stand: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 0.0 | real-human range |
| B | hand_cup: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 7.0 | real-human range |
| B | stand: foot L pitch on the floor | PASS | 3.3 | |x| <= 5 | foot flat |
| B | stand: foot R pitch on the floor | PASS | 3.3 | |x| <= 5 | foot flat |
| B | hand_cup: foot L pitch on the floor | PASS | 3.3 | |x| <= 5 | foot flat |
| B | hand_cup: foot R pitch on the floor | PASS | 3.3 | |x| <= 5 | foot flat |
| B | stand: ribcage_over_pelvis_cm | PASS | 2.0 | real -0.6 +/- 4.2; HG -2.1 | real-human range |
| B | stand: wrist_out_of_hip_cm | PASS | 12.6 | real 17.7 +/- 8.4; HG 18.3 | real-human range |
| B | stand: stance_width_over_hipw | PASS | 1.53 | real 1.3 +/- 0.4; HG 1.94 | real-human range |
| B | hand_cup: stance_width_over_hipw | PASS | 1.53 | real 1.3 +/- 0.4; HG 1.51 | real-human range |
| B | stand: shoulder_level_cm | PASS | 1.1 | <= 2.0; HG 0.0 | human range |
| B | stand: trunk_sag_deg | PASS | 2.0 | real -0.7 +/- 5.0; HG -2.1 | real-human range |
| B | stand: arm_abduct_deg | PASS | 10.4 | real 17.0 +/- 12.4; HG 8.8 | real-human range |
| B | stand: knee_flex_deg | PASS | 8.5 | real 11.0 +/- 5.0; HG 3.5 | real-human range |
| B | hand_cup: knee_flex_deg | PASS | 8.5 | real 11.0 +/- 5.0; HG 14.2 | real-human range |
| B | hand_cup: ribcage_over_pelvis_cm | PASS | 1.5 | real -0.6 +/- 4.2; HG -2.0 | real-human range |
| B | sit_desk: thoracic_sag_deg | PASS | -4.8 | HG -2.6 +/- 5.0 (real 13.4; HG skeleton offset) | HG matching pose |
| B | hand_cup: shoulder_tilt_lat_deg | PASS | 1.2 | real 3.4 +/- 5.0; HG 9.2 | real-human range |
| B | hand_cup: trunk_sag_deg | PASS | 1.5 | real -0.7 +/- 5.0; HG -2.0 | real-human range |
| B | hand_cup: wrist_flex R | PASS | 28.9 | |x| <= 70; HG -0.0 | human wrist range |
| B | stand: arm_flex_deg | PASS | -1.0 | real -5.2 +/- 10.6; HG -9.5 | real-human range |
| B | stand: shoulder_tilt_lat_deg | PASS | 1.6 | real 3.4 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: shoulder_level_cm | PASS | 0.7 | <= 2.0; HG 5.0 | human range |
| B | stand: head_fwd_deg | PASS | 16.8 | real 12.9 +/- 23.2; HG 16.2 | real-human range |
| B | stand: head_tilt_lat_deg | PASS | -1.3 | <= 8.0; HG 0.0 | human range |
| B | stand: wrist_flex R | PASS | 4.4 | |x| <= 30; HG -0.0 | human wrist range |
| B | hand_cup: hand R inside prop kwp_cup.001 | PASS | 0 verts, max 0.3 mm | <= 2 mm | no penetration |
| B | hand_cup: head_fwd_deg | PASS | 16.0 | real 12.9 +/- 23.2; HG 16.5 | real-human range |
| B | stand: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | stand: wrist_flex L | PASS | 3.3 | |x| <= 30; HG -0.0 | human wrist range |
| B | stand: thoracic_sag_deg | PASS | -4.1 | HG -4.6 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | sit_desk: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.5 +/- 5.0; HG 0.0 | real-human range |
| B | sit_desk: shoulder_level_cm | PASS | 0.2 | <= 2.0; HG 0.6 | human range |
| B | hand_cup: thoracic_sag_deg | PASS | -4.9 | HG -4.5 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | hand_cup: head_tilt_lat_deg | PASS | 0.6 | <= 8.0; HG -0.4 | human range |
| B | hand_cup: wrist_flex L | PASS | 4.3 | |x| <= 70; HG 7.5 | human wrist range |
| B | stand: wrist_dev R | PASS | -1.4 | |x| <= 30; HG -0.0 | human wrist range |
| B | sit_desk: head_tilt_lat_deg | PASS | 0.4 | <= 8.0; HG -3.0 | human range |
| B | sit_desk: foot L pitch on the floor | PASS | 0.2 | |x| <= 5 | foot flat |
| B | sit_desk: foot R pitch on the floor | PASS | 0.2 | |x| <= 5 | foot flat |
| B | hand_cup: wrist_dev L | PASS | 1.2 | |x| <= 30; HG 40.1 | human wrist range |
| B | stand: wrist_dev L | PASS | 1.0 | |x| <= 30; HG 0.0 | human wrist range |
| B | stand: hip_angle_deg_L | PASS | 170.8 | 160-190 (straight stand); HG 172.1 | human stand |
| B | stand: hip_angle_deg_R | PASS | 171.5 | 160-190 (straight stand); HG 172.1 | human stand |
| B | stand: finger spread L (index-pinky) | PASS | 19.4 | 3-40; HG 13.7 | relaxed hand |
| B | stand: elbow L side gap to torso | PASS | 7.8 cm | 0.5-12 cm; HG 7.5 cm | relaxed arm hang |
| B | stand: finger spread R (index-pinky) | PASS | 19.4 | 3-40; HG 13.7 | relaxed hand |
| B | stand: elbow R side gap to torso | PASS | 7.2 cm | 0.5-12 cm; HG 7.5 cm | relaxed arm hang |
| B | sit_desk: hip_angle_deg_L | PASS | 89.2 | 80-125 (seated); HG 97.1 | human seated range |
| B | sit_desk: knee_angle_deg_L | PASS | 83.8 | 70-130 (seated); HG 94.2 | human seated range |
| B | sit_desk: hip_angle_deg_R | PASS | 89.2 | 80-125 (seated); HG 97.9 | human seated range |
| B | sit_desk: knee_angle_deg_R | PASS | 83.8 | 70-130 (seated); HG 94.2 | human seated range |
| B | sit_desk: finger spread L (index-pinky) | PASS | 19.4 | 3-40; HG 13.7 | relaxed hand |
| B | sit_desk: finger spread R (index-pinky) | PASS | 19.4 | 3-40; HG 29.4 | relaxed hand |
| B | hand_cup: finger spread L (index-pinky) | PASS | 19.4 | 3-40; HG 32.3 | relaxed hand |
| B | hand_cup: finger spread R (index-pinky) | PASS | 7.6 | 3-40; HG 15.7 | relaxed hand |
| B | hand_cup: hand R inside prop kw_can | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | hand_cup: hand R inside prop kwp_lid | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | hand_cup: hand R inside prop kwp_straw | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | sit_desk: HG_Skinny_Jeans: garment inside the skin | PASS | 11.03 % (max 37.3 mm) | 10.10 % (max 35.8 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_TSHIRT: skin poking through | PASS | 99.39 % (max 20.0 mm) | 95.38 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | sit_desk: HG_TSHIRT: median gap to skin | PASS | 3.9 mm | 6.1 mm | |diff| <= 3 mm |
| B | hand_cup: HG_TSHIRT: median gap to skin | PASS | 4.2 mm | 6.4 mm | |diff| <= 3 mm |
| B | hand_cup: HG_TSHIRT: skin poking through | PASS | 100.00 % (max 19.8 mm) | 96.43 % (max 19.8 mm) | <= HG + 5.0 pp |
| B | stand: HG_TSHIRT: median gap to skin | PASS | 4.2 mm | 6.3 mm | |diff| <= 3 mm |
| B | stand: HG_TSHIRT: skin poking through | PASS | 99.38 % (max 20.0 mm) | 96.92 % (max 19.5 mm) | <= HG + 5.0 pp |
| B | sit_desk: HG_Skinny_Jeans: median gap to skin | PASS | 8.9 mm | 8.4 mm | |diff| <= 3 mm |
| B | stand: HG_Skinny_Jeans: garment inside the skin | PASS | 0.15 % (max 8.0 mm) | 0.00 % (max 0.0 mm) | <= HG + 1.0 pp |
| B | stand: HG_Skinny_Jeans: median gap to skin | PASS | 8.8 mm | 8.4 mm | |diff| <= 3 mm |
| B | hand_cup: HG_Skinny_Jeans: median gap to skin | PASS | 8.8 mm | 8.4 mm | |diff| <= 3 mm |
| B | stand: HG_Skinny_Jeans: skin poking through | PASS | 92.75 % (max 19.9 mm) | 95.83 % (max 19.8 mm) | <= HG + 5.0 pp |
| B | stand: HG_Lab_Coat: skin poking through | PASS | 48.77 % (max 20.0 mm) | 51.89 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | stand: HG_Lab_Coat: garment inside the skin | PASS | 2.62 % (max 30.2 mm) | 2.90 % (max 26.5 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_Skinny_Jeans: skin poking through | PASS | 92.73 % (max 19.8 mm) | 95.67 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Skinny_Jeans: skin poking through | PASS | 92.75 % (max 19.9 mm) | 95.83 % (max 19.4 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Skinny_Jeans: garment inside the skin | PASS | 0.15 % (max 8.0 mm) | 0.40 % (max 6.4 mm) | <= HG + 1.0 pp |
| B | hand_cup: HG_Lab_Coat: skin poking through | PASS | 51.74 % (max 20.0 mm) | 52.00 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Lab_Coat: garment inside the skin | PASS | 2.45 % (max 28.0 mm) | 3.90 % (max 33.9 mm) | <= HG + 1.0 pp |

## Ruth

191 checks, 139 PASS, 52 FAIL. Sheet: `/home/user/workspace/kindawild/char_fix/2026-12-18_bodycheck/KW_Ruth_bodycheck_2026-12-18.jpg`.

| area | part | result | ours | HG / real value | rule |
|---|---|---|---|---|---|
| A | kit graft: finger bones length change | FAIL | -39.4 % (f_pinky.01 both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: hand + palm bones length change | FAIL | +33.1 % (hand both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: shoulder bones length change | FAIL | -16.2 % (shoulder both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: leg bones length change | FAIL | -11.1 % (thigh both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | IA pose foot L: sole to floor | FAIL | -14.6 mm | 1.3 mm | |diff| <= 5 mm |
| A | IA pose foot R: sole to floor | FAIL | -14.5 mm | 1.3 mm | |diff| <= 5 mm |
| A | kit graft: arm bones length change | FAIL | -2.7 % (forearm both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: HG_TeethLower vs head bone | PASS | 0.8 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: eye bones length change | PASS | -0.2 % (eyeball both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: foot bones length change | PASS | -0.1 % (toe both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: spine / neck / head bones length change | PASS | +0.1 % (neck) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: HG_Eyes vs head bone | PASS | 0.0 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: HG_TeethUpper vs head bone | PASS | 0.0 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: breast bones length change | PASS | +0.0 % (breast both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | rest spine / neck / head bones (max head/tail shift) | PASS | 0.00 cm (spine.003) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest eye bones (max head/tail shift) | PASS | 0.00 cm (eyeball.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest shoulder bones (max head/tail shift) | PASS | 0.00 cm (shoulder.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest arm bones (max head/tail shift) | PASS | 0.00 cm (upper_arm.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest hand + palm bones (max head/tail shift) | PASS | 0.00 cm (palm.04.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest finger bones (max head/tail shift) | PASS | 0.00 cm (thumb.03.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest leg bones (max head/tail shift) | PASS | 0.00 cm (thigh.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest foot bones (max head/tail shift) | PASS | 0.00 cm (toe.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest breast bones (max head/tail shift) | PASS | 0.00 cm (breast.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | HG_Eyes position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethLower position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethUpper position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | proportion: height | PASS | 180.0 cm | 180.0 cm | |diff| <= 1.8 cm |
| A | proportion: shoulder width | PASS | 34.6 cm | 34.6 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm L | PASS | 26.3 cm | 26.3 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm R | PASS | 26.3 cm | 26.3 cm | |diff| <= 0.5 cm |
| A | proportion: forearm L | PASS | 25.6 cm | 25.6 cm | |diff| <= 0.5 cm |
| A | proportion: forearm R | PASS | 25.6 cm | 25.6 cm | |diff| <= 0.5 cm |
| A | proportion: hand L | PASS | 17.4 cm | 17.4 cm | |diff| <= 0.5 cm |
| A | proportion: hand R | PASS | 17.4 cm | 17.4 cm | |diff| <= 0.5 cm |
| A | proportion: thigh L | PASS | 47.6 cm | 47.6 cm | |diff| <= 0.5 cm |
| A | proportion: thigh R | PASS | 47.6 cm | 47.6 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg L | PASS | 41.6 cm | 41.6 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg R | PASS | 41.6 cm | 41.6 cm | |diff| <= 0.5 cm |
| A | proportion: foot L | PASS | 24.6 cm | 24.6 cm | |diff| <= 0.5 cm |
| A | proportion: foot R | PASS | 24.6 cm | 24.6 cm | |diff| <= 0.5 cm |
| A | proportion: neck length | PASS | 11.5 cm | 11.5 cm | |diff| <= 0.5 cm |
| A | proportion: head height | PASS | 29.9 cm | 29.9 cm | |diff| <= 0.5 cm |
| A | proportion: head width | PASS | 17.9 cm | 17.9 cm | |diff| <= 0.5 cm |
| A | proportion: head depth | PASS | 22.1 cm | 22.1 cm | |diff| <= 0.5 cm |
| A | proportion: hip width | PASS | 19.3 cm | 19.3 cm | |diff| <= 0.5 cm |
| A | proportion: torso (spine-neck) | PASS | 64.5 cm | 64.5 cm | |diff| <= 0.6 cm |
| A | skin shape head (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape torso (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape arms (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape hands (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape legs (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape feet (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape all (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | rest HG_Chinos_Female: skin poking through | PASS | 1.79 % (max 19.4 mm) | 1.79 % (max 19.4 mm) | <= HG + 5.0 pp |
| A | rest HG_Chinos_Female: garment inside the skin | PASS | 0.03 % (max 1.2 mm) | 0.03 % (max 1.2 mm) | <= HG + 1.0 pp |
| A | rest HG_Chinos_Female: median gap to skin | PASS | 11.9 mm | 11.9 mm | |diff| <= 3 mm |
| A | rest HG_Suede_Dress_Shoe_Female: skin poking through | PASS | 60.92 % (max 17.6 mm) | 60.92 % (max 17.6 mm) | <= HG + 5.0 pp |
| A | rest HG_Suede_Dress_Shoe_Female: garment inside the skin | PASS | 0.00 % (max 0.0 mm) | 0.00 % (max 0.0 mm) | <= HG + 1.0 pp |
| A | rest HG_Suede_Dress_Shoe_Female: median gap to skin | PASS | 11.8 mm | 11.8 mm | |diff| <= 3 mm |
| A | rest HG_Sweater_1_Female: skin poking through | PASS | 96.93 % (max 20.0 mm) | 96.93 % (max 20.0 mm) | <= HG + 5.0 pp |
| A | rest HG_Sweater_1_Female: garment inside the skin | PASS | 0.80 % (max 2.8 mm) | 0.80 % (max 2.8 mm) | <= HG + 1.0 pp |
| A | rest HG_Sweater_1_Female: median gap to skin | PASS | 8.5 mm | 8.5 mm | |diff| <= 3 mm |
| B | sit_desk: wrist_twist R | FAIL | 158.1 | |x| <= 20; HG 12.8 | human wrist range |
| B | sit_desk: wrist_twist L | FAIL | -156.8 | |x| <= 20; HG 2.1 | human wrist range |
| B | sit_desk: foot R sole to floor | FAIL | 37.5 mm | -5..+5 mm | on the floor |
| B | sit_desk: foot L sole to floor | FAIL | 37.4 mm | -5..+5 mm | on the floor |
| B | stand: arm L inside the torso | FAIL | 37 verts, max 56.5 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: arm L inside the torso | FAIL | 30 verts, max 55.1 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | stand: arm R inside the torso | FAIL | 30 verts, max 54.2 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: wrist_twist L | FAIL | 98.1 | |x| <= 20; HG -27.0 | human wrist range |
| B | stand: wrist_twist L | FAIL | 94.6 | |x| <= 20; HG 0.0 | human wrist range |
| B | stand: wrist_twist R | FAIL | -93.2 | |x| <= 20; HG 0.0 | human wrist range |
| B | sit_desk: foot L roll on the floor | FAIL | -19.3 | |x| <= 5 | foot flat |
| B | sit_desk: foot R roll on the floor | FAIL | 19.1 | |x| <= 5 | foot flat |
| B | stand: foot L sole to floor | FAIL | -15.4 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot L sole to floor | FAIL | -15.4 mm | -5..+5 mm | on the floor |
| B | stand: foot R sole to floor | FAIL | -15.3 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot R sole to floor | FAIL | -15.3 mm | -5..+5 mm | on the floor |
| B | stand: foot L roll on the floor | FAIL | -14.4 | |x| <= 5 | foot flat |
| B | hand_cup: foot L roll on the floor | FAIL | -14.4 | |x| <= 5 | foot flat |
| B | stand: foot R roll on the floor | FAIL | 14.0 | |x| <= 5 | foot flat |
| B | hand_cup: foot R roll on the floor | FAIL | 14.0 | |x| <= 5 | foot flat |
| B | sit_desk: wrist_dev L | FAIL | -76.1 | |x| <= 30; HG 34.8 | human wrist range |
| B | sit_desk: wrist_dev R | FAIL | 75.5 | |x| <= 30; HG -21.2 | human wrist range |
| B | hand_cup: wrist_twist R | FAIL | -49.0 | |x| <= 20; HG 0.0 | human wrist range |
| B | sit_desk: s_curve_deg | FAIL | -13.6 | HG -2.0 +/- 5.0 (real 31.5; HG skeleton offset) | HG matching pose |
| B | sit_desk: lumbar_sag_deg | FAIL | 10.7 | HG -0.0 +/- 5.0 (real -18.1; HG skeleton offset) | HG matching pose |
| B | sit_desk: ribcage_over_pelvis_cm | FAIL | 4.4 | HG -1.6 +/- 3.0 (real -6.4; HG skeleton offset) | HG matching pose |
| B | hand_cup: wrist_dev R | FAIL | 48.1 | |x| <= 30; HG -0.0 | human wrist range |
| B | stand: s_curve_deg | FAIL | -14.6 | HG -4.0 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | hand_cup: stance_width_over_hipw | FAIL | 1.92 | real 1.3 +/- 0.4; HG 1.5 | real-human range |
| B | sit_desk: foot L pitch on the floor | FAIL | -7.7 | |x| <= 5 | foot flat |
| B | sit_desk: foot R pitch on the floor | FAIL | -7.7 | |x| <= 5 | foot flat |
| B | sit_desk: trunk_sag_deg | FAIL | 3.1 | real -4.4 +/- 5.0; HG -1.2 | real-human range |
| B | hand_cup: lumbar_sag_deg | FAIL | 10.7 | HG -0.0 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | stand: lumbar_sag_deg | FAIL | 10.5 | HG -0.0 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | hand_cup: s_curve_deg | FAIL | -13.4 | HG -3.8 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | sit_desk: wrist_flex L | FAIL | 85.1 | |x| <= 70; HG -11.4 | human wrist range |
| B | sit_desk: wrist_flex R | FAIL | 84.1 | |x| <= 70; HG 2.7 | human wrist range |
| B | hand_cup: shin_fwd_deg | FAIL | 3.5 | real 9.4 +/- 5.0; HG 6.9 | real-human range |
| B | stand: elbow_flex_deg | FAIL | 4.8 | real 26.9 +/- 21.6; HG 29.7 | real-human range |
| B | stand: HG_Chinos_Female: skin poking through | FAIL | 25.95 % (max 19.8 mm) | 1.79 % (max 19.4 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Chinos_Female: skin poking through | FAIL | 17.09 % (max 19.7 mm) | 1.82 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | sit_desk: HG_Suede_Dress_Shoe_Female: skin poking through | FAIL | 69.07 % (max 19.4 mm) | 59.77 % (max 17.3 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Suede_Dress_Shoe_Female: skin poking through | FAIL | 68.04 % (max 19.4 mm) | 59.77 % (max 17.5 mm) | <= HG + 5.0 pp |
| B | stand: HG_Suede_Dress_Shoe_Female: skin poking through | FAIL | 68.04 % (max 19.4 mm) | 60.92 % (max 17.6 mm) | <= HG + 5.0 pp |
| B | sit_desk: HG_Sweater_1_Female: garment inside the skin | FAIL | 1.35 % (max 11.0 mm) | 0.25 % (max 2.8 mm) | <= HG + 1.0 pp |
| B | hand_cup: ribcage_over_pelvis_cm | PASS | 3.3 | real -0.6 +/- 4.2; HG -2.2 | real-human range |
| B | sit_desk: shoulder_tilt_lat_deg | PASS | 0.5 | real 4.5 +/- 5.0; HG 0.9 | real-human range |
| B | stand: foot R pitch on the floor | PASS | -3.9 | |x| <= 5 | foot flat |
| B | hand_cup: trunk_sag_deg | PASS | 3.2 | real -0.7 +/- 5.0; HG -2.2 | real-human range |
| B | hand_cup: foot R pitch on the floor | PASS | -3.9 | |x| <= 5 | foot flat |
| B | stand: foot L pitch on the floor | PASS | -3.8 | |x| <= 5 | foot flat |
| B | hand_cup: foot L pitch on the floor | PASS | -3.8 | |x| <= 5 | foot flat |
| B | stand: ribcage_over_pelvis_cm | PASS | 2.5 | real -0.6 +/- 4.2; HG -2.3 | real-human range |
| B | stand: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 0.0 | real-human range |
| B | hand_cup: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 8.2 | real-human range |
| B | stand: arm_abduct_deg | PASS | 8.8 | real 17.0 +/- 12.4; HG 8.2 | real-human range |
| B | stand: wrist_out_of_hip_cm | PASS | 12.4 | real 17.7 +/- 8.4; HG 17.8 | real-human range |
| B | stand: trunk_sag_deg | PASS | 2.4 | real -0.7 +/- 5.0; HG -2.3 | real-human range |
| B | hand_cup: shoulder_tilt_lat_deg | PASS | 0.5 | real 3.4 +/- 5.0; HG 8.3 | real-human range |
| B | stand: knee_flex_deg | PASS | 8.6 | real 11.0 +/- 5.0; HG 2.6 | real-human range |
| B | sit_desk: head_fwd_deg | PASS | 15.8 | HG 18.2 +/- 5.0 (real 0.0; HG skeleton offset) | HG matching pose |
| B | hand_cup: knee_flex_deg | PASS | 8.6 | real 11.0 +/- 5.0; HG 13.5 | real-human range |
| B | stand: shoulder_level_cm | PASS | 0.9 | <= 2.0; HG 0.0 | human range |
| B | hand_cup: wrist_flex R | PASS | 31.5 | |x| <= 70; HG -0.0 | human wrist range |
| B | stand: shoulder_tilt_lat_deg | PASS | 1.7 | real 3.4 +/- 5.0; HG 0.0 | real-human range |
| B | stand: arm_flex_deg | PASS | -1.9 | real -5.2 +/- 10.6; HG -10.3 | real-human range |
| B | hand_cup: thoracic_sag_deg | PASS | -2.7 | HG -3.8 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | sit_desk: thoracic_sag_deg | PASS | -2.9 | HG -2.0 +/- 5.0 (real 13.4; HG skeleton offset) | HG matching pose |
| B | stand: head_tilt_lat_deg | PASS | 1.3 | <= 8.0; HG -0.0 | human range |
| B | stand: wrist_dev L | PASS | 4.8 | |x| <= 30; HG 0.0 | human wrist range |
| B | sit_desk: shoulder_level_cm | PASS | 0.3 | <= 2.0; HG 0.6 | human range |
| B | hand_cup: shoulder_level_cm | PASS | 0.3 | <= 2.0; HG 4.7 | human range |
| B | hand_cup: wrist_dev L | PASS | 4.5 | |x| <= 30; HG 39.9 | human wrist range |
| B | hand_cup: hand R inside prop kw_can | PASS | 0 verts, max 0.3 mm | <= 2 mm | no penetration |
| B | hand_cup: hand R inside prop kwp_cup.001 | PASS | 0 verts, max 0.3 mm | <= 2 mm | no penetration |
| B | stand: shin_fwd_deg | PASS | 3.5 | HG 4.2 +/- 5.0 (real 9.4; HG skeleton offset) | HG matching pose |
| B | stand: wrist_dev R | PASS | -4.1 | |x| <= 30; HG -0.0 | human wrist range |
| B | hand_cup: head_fwd_deg | PASS | 15.8 | real 12.9 +/- 23.2; HG 14.9 | real-human range |
| B | stand: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | sit_desk: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.5 +/- 5.0; HG 0.0 | real-human range |
| B | stand: wrist_flex L | PASS | 2.6 | |x| <= 30; HG 0.0 | human wrist range |
| B | stand: head_fwd_deg | PASS | 14.6 | real 12.9 +/- 23.2; HG 14.6 | real-human range |
| B | stand: wrist_flex R | PASS | 1.8 | |x| <= 30; HG -0.0 | human wrist range |
| B | sit_desk: head_tilt_lat_deg | PASS | -0.5 | <= 8.0; HG -3.0 | human range |
| B | hand_cup: head_tilt_lat_deg | PASS | -0.5 | <= 8.0; HG -1.2 | human range |
| B | stand: stance_width_over_hipw | PASS | 1.92 | HG 1.94 +/- 0.4 (real 1.3; HG skeleton offset) | HG matching pose |
| B | stand: thoracic_sag_deg | PASS | -4.1 | HG -4.0 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | hand_cup: wrist_flex L | PASS | 1.7 | |x| <= 70; HG 7.3 | human wrist range |
| B | stand: hip_angle_deg_L | PASS | 172.1 | 160-190 (straight stand); HG 172.4 | human stand |
| B | stand: hip_angle_deg_R | PASS | 171.3 | 160-190 (straight stand); HG 172.4 | human stand |
| B | stand: finger spread L (index-pinky) | PASS | 20.1 | 3-40; HG 13.3 | relaxed hand |
| B | stand: elbow L side gap to torso | PASS | 8.5 cm | 0.5-12 cm; HG 12.8 cm | relaxed arm hang |
| B | stand: finger spread R (index-pinky) | PASS | 20.1 | 3-40; HG 13.3 | relaxed hand |
| B | stand: elbow R side gap to torso | PASS | 8.9 cm | 0.5-12 cm; HG 12.8 cm | relaxed arm hang |
| B | sit_desk: hip_angle_deg_L | PASS | 89.0 | 80-125 (seated); HG 98.0 | human seated range |
| B | sit_desk: knee_angle_deg_L | PASS | 84.1 | 70-130 (seated); HG 94.8 | human seated range |
| B | sit_desk: hip_angle_deg_R | PASS | 89.2 | 80-125 (seated); HG 98.7 | human seated range |
| B | sit_desk: knee_angle_deg_R | PASS | 84.1 | 70-130 (seated); HG 94.8 | human seated range |
| B | sit_desk: finger spread L (index-pinky) | PASS | 20.1 | 3-40; HG 13.3 | relaxed hand |
| B | sit_desk: arm L inside the torso | PASS | 0 verts, max 0.0 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | sit_desk: finger spread R (index-pinky) | PASS | 20.1 | 3-40; HG 29.0 | relaxed hand |
| B | sit_desk: arm R inside the torso | PASS | 0 verts, max 0.0 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: finger spread L (index-pinky) | PASS | 20.1 | 3-40; HG 31.9 | relaxed hand |
| B | hand_cup: finger spread R (index-pinky) | PASS | 10.3 | 3-40; HG 15.1 | relaxed hand |
| B | hand_cup: arm R inside the torso | PASS | 0 verts, max 0.0 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: hand R inside prop kwp_lid | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | hand_cup: hand R inside prop kwp_straw | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | hand_cup: HG_Sweater_1_Female: garment inside the skin | PASS | 1.20 % (max 6.3 mm) | 0.40 % (max 4.2 mm) | <= HG + 1.0 pp |
| B | stand: HG_Sweater_1_Female: garment inside the skin | PASS | 1.73 % (max 9.7 mm) | 0.97 % (max 2.8 mm) | <= HG + 1.0 pp |
| B | hand_cup: HG_Chinos_Female: median gap to skin | PASS | 10.1 mm | 12.0 mm | |diff| <= 3 mm |
| B | stand: HG_Sweater_1_Female: median gap to skin | PASS | 6.6 mm | 8.4 mm | |diff| <= 3 mm |
| B | stand: HG_Chinos_Female: median gap to skin | PASS | 10.1 mm | 11.9 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Chinos_Female: median gap to skin | PASS | 10.1 mm | 11.9 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Sweater_1_Female: median gap to skin | PASS | 6.4 mm | 8.1 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Chinos_Female: garment inside the skin | PASS | 3.65 % (max 30.4 mm) | 3.12 % (max 36.8 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_Suede_Dress_Shoe_Female: median gap to skin | PASS | 10.8 mm | 11.9 mm | |diff| <= 3 mm |
| B | hand_cup: HG_Sweater_1_Female: median gap to skin | PASS | 6.5 mm | 7.6 mm | |diff| <= 3 mm |
| B | stand: HG_Suede_Dress_Shoe_Female: median gap to skin | PASS | 10.8 mm | 11.8 mm | |diff| <= 3 mm |
| B | hand_cup: HG_Suede_Dress_Shoe_Female: median gap to skin | PASS | 10.8 mm | 11.8 mm | |diff| <= 3 mm |
| B | stand: HG_Sweater_1_Female: skin poking through | PASS | 89.90 % (max 19.8 mm) | 96.63 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | stand: HG_Suede_Dress_Shoe_Female: garment inside the skin | PASS | 0.00 % (max 0.4 mm) | 0.00 % (max 0.0 mm) | <= HG + 1.0 pp |
| B | stand: HG_Chinos_Female: garment inside the skin | PASS | 0.00 % (max 0.9 mm) | 0.03 % (max 1.2 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_Sweater_1_Female: skin poking through | PASS | 87.41 % (max 19.9 mm) | 97.52 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | sit_desk: HG_Suede_Dress_Shoe_Female: garment inside the skin | PASS | 0.00 % (max 0.3 mm) | 0.00 % (max 0.0 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_Chinos_Female: skin poking through | PASS | 7.45 % (max 19.0 mm) | 57.63 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Sweater_1_Female: skin poking through | PASS | 93.56 % (max 20.0 mm) | 98.06 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Suede_Dress_Shoe_Female: garment inside the skin | PASS | 0.00 % (max 0.4 mm) | 0.00 % (max 0.0 mm) | <= HG + 1.0 pp |
| B | hand_cup: HG_Chinos_Female: garment inside the skin | PASS | 0.00 % (max 0.9 mm) | 0.38 % (max 4.1 mm) | <= HG + 1.0 pp |

## Sam

167 checks, 125 PASS, 42 FAIL. Sheet: `/home/user/workspace/kindawild/char_fix/2026-12-18_bodycheck/KW_Sam_bodycheck_2026-12-18.jpg`. HG same-outfit reference unavailable for `outfits/male/Casual/Relaxed_Office.blend` (not in the sandbox HG content), so those clothes / shoe fit rows are not scored.

| area | part | result | ours | HG / real value | rule |
|---|---|---|---|---|---|
| A | kit graft: finger bones length change | FAIL | -46.4 % (f_pinky.01 both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: hand + palm bones length change | FAIL | +18.7 % (hand both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: shoulder bones length change | FAIL | -15.9 % (shoulder both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: leg bones length change | FAIL | +14.5 % (shin both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: arm bones length change | FAIL | -4.2 % (forearm both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | IA pose foot L: sole to floor | FAIL | -6.1 mm | 2.1 mm | |diff| <= 5 mm |
| A | IA pose foot R: sole to floor | FAIL | -6.1 mm | 2.1 mm | |diff| <= 5 mm |
| A | kit graft: HG_Eyes vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: eye bones length change | PASS | -0.1 % (eyeball_lookat both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: HG_TeethLower vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: HG_TeethUpper vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: spine / neck / head bones length change | PASS | -0.1 % (neck) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: foot bones length change | PASS | -0.1 % (toe both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: breast bones length change | PASS | +0.0 % (breast both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | rest spine / neck / head bones (max head/tail shift) | PASS | 0.00 cm (spine.003) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest eye bones (max head/tail shift) | PASS | 0.00 cm (eyeball.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest shoulder bones (max head/tail shift) | PASS | 0.00 cm (shoulder.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest arm bones (max head/tail shift) | PASS | 0.00 cm (upper_arm.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest hand + palm bones (max head/tail shift) | PASS | 0.00 cm (palm.04.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest finger bones (max head/tail shift) | PASS | 0.00 cm (thumb.03.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest leg bones (max head/tail shift) | PASS | 0.00 cm (thigh.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest foot bones (max head/tail shift) | PASS | 0.00 cm (toe.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest breast bones (max head/tail shift) | PASS | 0.00 cm (breast.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | HG_Eyes position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethLower position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethUpper position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | rest HG_Leather_Sneakers_Male: median gap to skin | PASS | 13.5 mm | 13.6 mm | |diff| <= 3 mm |
| A | proportion: height | PASS | 162.1 cm | 162.1 cm | |diff| <= 1.6 cm |
| A | proportion: shoulder width | PASS | 33.3 cm | 33.3 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm L | PASS | 23.3 cm | 23.3 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm R | PASS | 23.3 cm | 23.3 cm | |diff| <= 0.5 cm |
| A | proportion: forearm L | PASS | 23.1 cm | 23.1 cm | |diff| <= 0.5 cm |
| A | proportion: forearm R | PASS | 23.1 cm | 23.1 cm | |diff| <= 0.5 cm |
| A | proportion: hand L | PASS | 16.7 cm | 16.7 cm | |diff| <= 0.5 cm |
| A | proportion: hand R | PASS | 16.7 cm | 16.7 cm | |diff| <= 0.5 cm |
| A | proportion: thigh L | PASS | 41.2 cm | 41.2 cm | |diff| <= 0.5 cm |
| A | proportion: thigh R | PASS | 41.2 cm | 41.2 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg L | PASS | 37.1 cm | 37.1 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg R | PASS | 37.1 cm | 37.1 cm | |diff| <= 0.5 cm |
| A | proportion: foot L | PASS | 24.4 cm | 24.4 cm | |diff| <= 0.5 cm |
| A | proportion: foot R | PASS | 24.4 cm | 24.4 cm | |diff| <= 0.5 cm |
| A | proportion: neck length | PASS | 10.5 cm | 10.5 cm | |diff| <= 0.5 cm |
| A | proportion: head height | PASS | 28.9 cm | 28.9 cm | |diff| <= 0.5 cm |
| A | proportion: head width | PASS | 18.4 cm | 18.4 cm | |diff| <= 0.5 cm |
| A | proportion: head depth | PASS | 22.2 cm | 22.2 cm | |diff| <= 0.5 cm |
| A | proportion: hip width | PASS | 19.6 cm | 19.6 cm | |diff| <= 0.5 cm |
| A | proportion: torso (spine-neck) | PASS | 57.9 cm | 57.9 cm | |diff| <= 0.6 cm |
| A | skin shape head (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape torso (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape arms (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape hands (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape legs (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape feet (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape all (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | rest HG_Leather_Sneakers_Male: skin poking through | PASS | 45.77 % (max 19.9 mm) | 48.69 % (max 19.9 mm) | <= HG + 5.0 pp |
| A | rest HG_Leather_Sneakers_Male: garment inside the skin | PASS | 0.00 % (max 0.4 mm) | 0.00 % (max 0.4 mm) | <= HG + 1.0 pp |
| B | sit_desk: wrist_twist L | FAIL | -166.3 | |x| <= 20; HG 2.2 | human wrist range |
| B | sit_desk: wrist_twist R | FAIL | 165.7 | |x| <= 20; HG 12.7 | human wrist range |
| B | sit_desk: foot R sole to floor | FAIL | -41.4 mm | -5..+5 mm | on the floor |
| B | sit_desk: foot L sole to floor | FAIL | -41.1 mm | -5..+5 mm | on the floor |
| B | sit_desk: arm L inside the torso | FAIL | 4 verts, max 50.7 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | sit_desk: arm R inside the torso | FAIL | 8 verts, max 52.9 mm | HG 2 verts, max 5.0 mm | <= HG + 20 verts and + 10 mm |
| B | stand: arm R inside the torso | FAIL | 106 verts, max 59.6 mm | HG 24 verts, max 13.4 mm | <= HG + 20 verts and + 10 mm |
| B | stand: arm L inside the torso | FAIL | 99 verts, max 58.7 mm | HG 24 verts, max 13.5 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: arm L inside the torso | FAIL | 95 verts, max 56.7 mm | HG 15 verts, max 58.2 mm | <= HG + 20 verts and + 10 mm |
| B | stand: foot L sole to floor | FAIL | -19.4 mm | -5..+5 mm | on the floor |
| B | stand: foot R sole to floor | FAIL | -19.4 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot L sole to floor | FAIL | -19.4 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot R sole to floor | FAIL | -19.4 mm | -5..+5 mm | on the floor |
| B | hand_cup: wrist_twist L | FAIL | 75.1 | |x| <= 20; HG -26.8 | human wrist range |
| B | stand: wrist_twist L | FAIL | 73.9 | |x| <= 20; HG 0.0 | human wrist range |
| B | stand: wrist_twist R | FAIL | -73.6 | |x| <= 20; HG -0.0 | human wrist range |
| B | hand_cup: wrist_twist R | FAIL | -55.2 | |x| <= 20; HG 0.0 | human wrist range |
| B | sit_desk: foot R roll on the floor | FAIL | 12.5 | |x| <= 5 | foot flat |
| B | sit_desk: s_curve_deg | FAIL | -14.3 | HG -2.2 +/- 5.0 (real 31.5; HG skeleton offset) | HG matching pose |
| B | sit_desk: foot L roll on the floor | FAIL | -12.1 | |x| <= 5 | foot flat |
| B | sit_desk: wrist_dev R | FAIL | -72.4 | |x| <= 30; HG -21.3 | human wrist range |
| B | sit_desk: wrist_dev L | FAIL | 71.9 | |x| <= 30; HG 34.8 | human wrist range |
| B | sit_desk: lumbar_sag_deg | FAIL | 9.8 | HG 0.1 +/- 5.0 (real -18.1; HG skeleton offset) | HG matching pose |
| B | stand: s_curve_deg | FAIL | -13.8 | HG -4.2 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | hand_cup: s_curve_deg | FAIL | -13.3 | HG -4.0 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | stand: lumbar_sag_deg | FAIL | 9.9 | HG 0.1 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | hand_cup: lumbar_sag_deg | FAIL | 9.9 | HG 0.1 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | stand: foot R roll on the floor | FAIL | 6.2 | |x| <= 5 | foot flat |
| B | hand_cup: foot R roll on the floor | FAIL | 6.2 | |x| <= 5 | foot flat |
| B | stand: shin_fwd_deg | FAIL | 3.3 | real 9.4 +/- 5.0; HG 4.5 | real-human range |
| B | hand_cup: shin_fwd_deg | FAIL | 3.3 | real 9.4 +/- 5.0; HG 7.2 | real-human range |
| B | stand: foot L roll on the floor | FAIL | -5.7 | |x| <= 5 | foot flat |
| B | sit_desk: trunk_sag_deg | FAIL | 1.3 | real -4.4 +/- 5.0; HG -1.2 | real-human range |
| B | hand_cup: foot L roll on the floor | FAIL | -5.7 | |x| <= 5 | foot flat |
| B | sit_desk: ribcage_over_pelvis_cm | FAIL | 1.8 | HG -1.6 +/- 3.0 (real -6.4; HG skeleton offset) | HG matching pose |
| B | sit_desk: wrist_flex R | PASS | 68.3 | |x| <= 70; HG 2.8 | human wrist range |
| B | sit_desk: wrist_flex L | PASS | 68.1 | |x| <= 70; HG -11.5 | human wrist range |
| B | hand_cup: wrist_dev R | PASS | -28.1 | |x| <= 30; HG 0.0 | human wrist range |
| B | stand: foot L pitch on the floor | PASS | 4.5 | |x| <= 5 | foot flat |
| B | stand: foot R pitch on the floor | PASS | 4.5 | |x| <= 5 | foot flat |
| B | hand_cup: foot L pitch on the floor | PASS | 4.5 | |x| <= 5 | foot flat |
| B | hand_cup: foot R pitch on the floor | PASS | 4.5 | |x| <= 5 | foot flat |
| B | sit_desk: shoulder_tilt_lat_deg | PASS | 0.2 | real 4.5 +/- 5.0; HG 0.6 | real-human range |
| B | hand_cup: wrist_flex R | PASS | 57.6 | |x| <= 70; HG -0.0 | human wrist range |
| B | stand: elbow_flex_deg | PASS | 10.2 | real 26.9 +/- 21.6; HG 29.1 | real-human range |
| B | sit_desk: head_fwd_deg | PASS | 15.8 | HG 19.6 +/- 5.0 (real 0.0; HG skeleton offset) | HG matching pose |
| B | stand: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 0.0 | real-human range |
| B | hand_cup: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 7.0 | real-human range |
| B | stand: stance_width_over_hipw | PASS | 1.56 | real 1.3 +/- 0.4; HG 1.83 | real-human range |
| B | hand_cup: stance_width_over_hipw | PASS | 1.56 | real 1.3 +/- 0.4; HG 1.43 | real-human range |
| B | stand: wrist_out_of_hip_cm | PASS | 12.3 | real 17.7 +/- 8.4; HG 17.9 | real-human range |
| B | stand: knee_flex_deg | PASS | 7.9 | real 11.0 +/- 5.0; HG 3.2 | real-human range |
| B | hand_cup: knee_flex_deg | PASS | 7.9 | real 11.0 +/- 5.0; HG 14.1 | real-human range |
| B | hand_cup: ribcage_over_pelvis_cm | PASS | 2.0 | real -0.6 +/- 4.2; HG -2.3 | real-human range |
| B | stand: ribcage_over_pelvis_cm | PASS | 1.7 | real -0.6 +/- 4.2; HG -2.4 | real-human range |
| B | stand: arm_abduct_deg | PASS | 10.2 | real 17.0 +/- 12.4; HG 8.2 | real-human range |
| B | stand: shoulder_tilt_lat_deg | PASS | 0.7 | real 3.4 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: trunk_sag_deg | PASS | 2.0 | real -0.7 +/- 5.0; HG -2.3 | real-human range |
| B | hand_cup: shoulder_tilt_lat_deg | PASS | 0.9 | real 3.4 +/- 5.0; HG 8.5 | real-human range |
| B | stand: trunk_sag_deg | PASS | 1.7 | real -0.7 +/- 5.0; HG -2.4 | real-human range |
| B | sit_desk: thoracic_sag_deg | PASS | -4.5 | HG -2.1 +/- 5.0 (real 13.4; HG skeleton offset) | HG matching pose |
| B | sit_desk: foot L pitch on the floor | PASS | 1.6 | |x| <= 5 | foot flat |
| B | sit_desk: foot R pitch on the floor | PASS | 1.5 | |x| <= 5 | foot flat |
| B | stand: arm_flex_deg | PASS | -2.1 | real -5.2 +/- 10.6; HG -9.8 | real-human range |
| B | hand_cup: shoulder_level_cm | PASS | 0.5 | <= 2.0; HG 4.6 | human range |
| B | stand: shoulder_level_cm | PASS | 0.4 | <= 2.0; HG 0.0 | human range |
| B | stand: wrist_dev L | PASS | 5.9 | |x| <= 30; HG -0.0 | human wrist range |
| B | stand: wrist_dev R | PASS | -5.5 | |x| <= 30; HG 0.0 | human wrist range |
| B | hand_cup: head_fwd_deg | PASS | 16.8 | real 12.9 +/- 23.2; HG 16.5 | real-human range |
| B | hand_cup: wrist_dev L | PASS | 5.2 | |x| <= 30; HG 40.1 | human wrist range |
| B | stand: head_fwd_deg | PASS | 16.3 | real 12.9 +/- 23.2; HG 16.1 | real-human range |
| B | hand_cup: hand R inside prop kwp_cup.001 | PASS | 0 verts, max 0.3 mm | <= 2 mm | no penetration |
| B | stand: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | stand: head_tilt_lat_deg | PASS | 0.8 | <= 8.0; HG -0.0 | human range |
| B | sit_desk: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.5 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: thoracic_sag_deg | PASS | -3.4 | HG -3.9 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | hand_cup: head_tilt_lat_deg | PASS | -0.8 | <= 8.0; HG -1.1 | human range |
| B | hand_cup: hand R inside prop kw_can | PASS | 0 verts, max 0.2 mm | <= 2 mm | no penetration |
| B | sit_desk: shoulder_level_cm | PASS | 0.1 | <= 2.0; HG 0.4 | human range |
| B | stand: thoracic_sag_deg | PASS | -3.9 | HG -4.1 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | sit_desk: head_tilt_lat_deg | PASS | 0.3 | <= 8.0; HG -3.0 | human range |
| B | stand: wrist_flex L | PASS | -0.6 | |x| <= 30; HG 0.0 | human wrist range |
| B | stand: wrist_flex R | PASS | -0.3 | |x| <= 30; HG -0.0 | human wrist range |
| B | hand_cup: wrist_flex L | PASS | -0.4 | |x| <= 70; HG 7.6 | human wrist range |
| B | stand: hip_angle_deg_L | PASS | 172.4 | 160-190 (straight stand); HG 172.3 | human stand |
| B | stand: hip_angle_deg_R | PASS | 171.6 | 160-190 (straight stand); HG 172.3 | human stand |
| B | stand: finger spread L (index-pinky) | PASS | 22.9 | 3-40; HG 14.3 | relaxed hand |
| B | stand: elbow L side gap to torso | PASS | 7.9 cm | 0.5-12 cm; HG 8.6 cm | relaxed arm hang |
| B | stand: finger spread R (index-pinky) | PASS | 23.1 | 3-40; HG 14.3 | relaxed hand |
| B | stand: elbow R side gap to torso | PASS | 7.8 cm | 0.5-12 cm; HG 8.6 cm | relaxed arm hang |
| B | sit_desk: hip_angle_deg_L | PASS | 89.6 | 80-125 (seated); HG 97.7 | human seated range |
| B | sit_desk: knee_angle_deg_L | PASS | 84.3 | 70-130 (seated); HG 94.2 | human seated range |
| B | sit_desk: hip_angle_deg_R | PASS | 89.7 | 80-125 (seated); HG 98.4 | human seated range |
| B | sit_desk: knee_angle_deg_R | PASS | 84.3 | 70-130 (seated); HG 94.2 | human seated range |
| B | sit_desk: finger spread L (index-pinky) | PASS | 22.9 | 3-40; HG 14.3 | relaxed hand |
| B | sit_desk: finger spread R (index-pinky) | PASS | 23.1 | 3-40; HG 30.1 | relaxed hand |
| B | hand_cup: finger spread L (index-pinky) | PASS | 22.9 | 3-40; HG 32.7 | relaxed hand |
| B | hand_cup: finger spread R (index-pinky) | PASS | 9.6 | 3-40; HG 16.1 | relaxed hand |
| B | hand_cup: arm R inside the torso | PASS | 11 verts, max 42.3 mm | HG 1 verts, max 59.2 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: hand R inside prop kwp_lid | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | hand_cup: hand R inside prop kwp_straw | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | stand: HG_Leather_Sneakers_Male: median gap to skin | PASS | 14.8 mm | 13.6 mm | |diff| <= 3 mm |
| B | hand_cup: HG_Leather_Sneakers_Male: median gap to skin | PASS | 14.8 mm | 13.7 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Leather_Sneakers_Male: median gap to skin | PASS | 14.7 mm | 13.7 mm | |diff| <= 3 mm |
| B | sit_desk: HG_Leather_Sneakers_Male: skin poking through | PASS | 48.77 % (max 19.9 mm) | 48.43 % (max 20.0 mm) | <= HG + 5.0 pp |
| B | stand: HG_Leather_Sneakers_Male: skin poking through | PASS | 48.70 % (max 20.0 mm) | 48.69 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | stand: HG_Leather_Sneakers_Male: garment inside the skin | PASS | 0.00 % (max 0.5 mm) | 0.00 % (max 0.4 mm) | <= HG + 1.0 pp |
| B | sit_desk: HG_Leather_Sneakers_Male: garment inside the skin | PASS | 0.00 % (max 0.6 mm) | 0.03 % (max 1.2 mm) | <= HG + 1.0 pp |
| B | hand_cup: HG_Leather_Sneakers_Male: skin poking through | PASS | 48.70 % (max 20.0 mm) | 48.78 % (max 19.9 mm) | <= HG + 5.0 pp |
| B | hand_cup: HG_Leather_Sneakers_Male: garment inside the skin | PASS | 0.00 % (max 0.5 mm) | 0.00 % (max 0.5 mm) | <= HG + 1.0 pp |

## Remy

155 checks, 115 PASS, 40 FAIL. Sheet: `/home/user/workspace/kindawild/char_fix/2026-12-18_bodycheck/KW_Remy_bodycheck_2026-12-18.jpg`. HG same-outfit reference unavailable for `outfits/male/Casual/Stylish_Casual.blend`, `footwear/male/Sneakers/HG_Suede_Sneakers_Male.blend` (not in the sandbox HG content), so those clothes / shoe fit rows are not scored.

| area | part | result | ours | HG / real value | rule |
|---|---|---|---|---|---|
| A | kit graft: hand + palm bones length change | FAIL | +55.9 % (hand both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: finger bones length change | FAIL | +42.4 % (thumb.02 both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: arm bones length change | FAIL | +17.5 % (forearm both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: leg bones length change | FAIL | -5.6 % (thigh both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | IA pose foot L: sole to floor | FAIL | -13.6 mm | -5.5 mm | |diff| <= 5 mm |
| A | IA pose foot R: sole to floor | FAIL | -13.6 mm | -5.5 mm | |diff| <= 5 mm |
| A | kit graft: shoulder bones length change | FAIL | -2.1 % (shoulder both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: HG_TeethLower vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: eye bones length change | PASS | +0.1 % (eyeball_lookat both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: foot bones length change | PASS | -0.1 % (toe both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: spine / neck / head bones length change | PASS | +0.1 % (neck) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: breast bones length change | PASS | +0.1 % (breast both sides) | 0 % (slot rest x graft scale) | <= 2 % |
| A | kit graft: HG_Eyes vs head bone | PASS | 0.1 mm off | 0 mm (slot) | <= 1.5 mm |
| A | kit graft: HG_TeethUpper vs head bone | PASS | 0.0 mm off | 0 mm (slot) | <= 1.5 mm |
| A | rest spine / neck / head bones (max head/tail shift) | PASS | 0.00 cm (spine.003) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest eye bones (max head/tail shift) | PASS | 0.00 cm (eyeball.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest shoulder bones (max head/tail shift) | PASS | 0.00 cm (shoulder.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest arm bones (max head/tail shift) | PASS | 0.00 cm (upper_arm.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest hand + palm bones (max head/tail shift) | PASS | 0.00 cm (palm.04.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest finger bones (max head/tail shift) | PASS | 0.00 cm (thumb.03.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest leg bones (max head/tail shift) | PASS | 0.00 cm (thigh.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest foot bones (max head/tail shift) | PASS | 0.00 cm (toe.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | rest breast bones (max head/tail shift) | PASS | 0.00 cm (breast.R) | 0 cm (HG preset) | <= 0.5 cm |
| A | HG_Eyes position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethLower position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | HG_TeethUpper position vs head bone (rest) | PASS | 0.0 mm off | 0 mm | <= 1 mm |
| A | proportion: height | PASS | 199.6 cm | 199.6 cm | |diff| <= 2.0 cm |
| A | proportion: shoulder width | PASS | 37.6 cm | 37.6 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm L | PASS | 29.0 cm | 29.0 cm | |diff| <= 0.5 cm |
| A | proportion: upper arm R | PASS | 29.0 cm | 29.0 cm | |diff| <= 0.5 cm |
| A | proportion: forearm L | PASS | 27.2 cm | 27.2 cm | |diff| <= 0.5 cm |
| A | proportion: forearm R | PASS | 27.2 cm | 27.2 cm | |diff| <= 0.5 cm |
| A | proportion: hand L | PASS | 17.4 cm | 17.4 cm | |diff| <= 0.5 cm |
| A | proportion: hand R | PASS | 17.4 cm | 17.4 cm | |diff| <= 0.5 cm |
| A | proportion: thigh L | PASS | 51.5 cm | 51.5 cm | |diff| <= 0.5 cm |
| A | proportion: thigh R | PASS | 51.5 cm | 51.5 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg L | PASS | 53.5 cm | 53.5 cm | |diff| <= 0.5 cm |
| A | proportion: lower leg R | PASS | 53.5 cm | 53.5 cm | |diff| <= 0.5 cm |
| A | proportion: foot L | PASS | 26.1 cm | 26.1 cm | |diff| <= 0.5 cm |
| A | proportion: foot R | PASS | 26.1 cm | 26.1 cm | |diff| <= 0.5 cm |
| A | proportion: neck length | PASS | 12.7 cm | 12.7 cm | |diff| <= 0.5 cm |
| A | proportion: head height | PASS | 32.3 cm | 32.3 cm | |diff| <= 0.5 cm |
| A | proportion: head width | PASS | 17.8 cm | 17.8 cm | |diff| <= 0.5 cm |
| A | proportion: head depth | PASS | 22.1 cm | 22.1 cm | |diff| <= 0.5 cm |
| A | proportion: hip width | PASS | 19.8 cm | 19.8 cm | |diff| <= 0.5 cm |
| A | proportion: torso (spine-neck) | PASS | 67.2 cm | 67.2 cm | |diff| <= 0.7 cm |
| A | skin shape head (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape torso (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape arms (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape hands (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape legs (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape feet (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| A | skin shape all (rest, vs preset) | PASS | p95 0.0 mm, max 0.0 mm | 0 mm | p95 <= 2 mm |
| B | sit_desk: wrist_twist L | FAIL | -152.7 | |x| <= 20; HG 1.8 | human wrist range |
| B | sit_desk: wrist_twist R | FAIL | 152.6 | |x| <= 20; HG 12.9 | human wrist range |
| B | hand_cup: wrist_twist R | FAIL | -144.1 | |x| <= 20; HG -0.0 | human wrist range |
| B | sit_desk: foot L sole to floor | FAIL | -24.5 mm | -5..+5 mm | on the floor |
| B | sit_desk: foot R sole to floor | FAIL | -24.4 mm | -5..+5 mm | on the floor |
| B | hand_cup: wrist_twist L | FAIL | 90.0 | |x| <= 20; HG -27.3 | human wrist range |
| B | stand: wrist_twist L | FAIL | 87.5 | |x| <= 20; HG 0.0 | human wrist range |
| B | stand: wrist_twist R | FAIL | -86.8 | |x| <= 20; HG -0.0 | human wrist range |
| B | sit_desk: arm L inside the torso | FAIL | 4 verts, max 33.5 mm | HG 0 verts, max 0.0 mm | <= HG + 20 verts and + 10 mm |
| B | sit_desk: s_curve_deg | FAIL | -16.4 | HG -4.7 +/- 5.0 (real 31.5; HG skeleton offset) | HG matching pose |
| B | hand_cup: wrist_dev R | FAIL | 70.0 | |x| <= 30; HG 0.0 | human wrist range |
| B | sit_desk: foot L roll on the floor | FAIL | -11.5 | |x| <= 5 | foot flat |
| B | sit_desk: foot R roll on the floor | FAIL | 11.5 | |x| <= 5 | foot flat |
| B | sit_desk: wrist_dev L | FAIL | -63.7 | |x| <= 30; HG 34.8 | human wrist range |
| B | sit_desk: wrist_dev R | FAIL | 63.7 | |x| <= 30; HG -21.0 | human wrist range |
| B | stand: elbow R side gap to torso | FAIL | 16.1 cm | 0.5-12 cm; HG 12.7 cm | relaxed arm hang |
| B | stand: arm L inside the torso | FAIL | 36 verts, max 42.8 mm | HG 36 verts, max 23.7 mm | <= HG + 20 verts and + 10 mm |
| B | sit_desk: lumbar_sag_deg | FAIL | 11.5 | HG 2.2 +/- 5.0 (real -18.1; HG skeleton offset) | HG matching pose |
| B | sit_desk: arm R inside the torso | FAIL | 4 verts, max 33.5 mm | HG 20 verts, max 14.9 mm | <= HG + 20 verts and + 10 mm |
| B | stand: foot L roll on the floor | FAIL | -8.2 | |x| <= 5 | foot flat |
| B | hand_cup: foot L roll on the floor | FAIL | -8.2 | |x| <= 5 | foot flat |
| B | stand: foot R roll on the floor | FAIL | 8.1 | |x| <= 5 | foot flat |
| B | hand_cup: foot R roll on the floor | FAIL | 8.1 | |x| <= 5 | foot flat |
| B | stand: arm R inside the torso | FAIL | 30 verts, max 38.8 mm | HG 36 verts, max 23.7 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: stance_width_over_hipw | FAIL | 1.9 | real 1.3 +/- 0.4; HG 1.5 | real-human range |
| B | hand_cup: shin_fwd_deg | FAIL | 2.0 | real 9.4 +/- 5.0; HG 6.3 | real-human range |
| B | stand: s_curve_deg | FAIL | -16.6 | HG -6.6 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | stand: elbow L side gap to torso | FAIL | 14.9 cm | 0.5-12 cm; HG 12.7 cm | relaxed arm hang |
| B | sit_desk: trunk_sag_deg | FAIL | 2.7 | real -4.4 +/- 5.0; HG -0.5 | real-human range |
| B | sit_desk: ribcage_over_pelvis_cm | FAIL | 3.6 | HG -0.6 +/- 3.0 (real -6.4; HG skeleton offset) | HG matching pose |
| B | hand_cup: s_curve_deg | FAIL | -15.6 | HG -6.5 +/- 6.8 (real 26.5; HG skeleton offset) | HG matching pose |
| B | hand_cup: lumbar_sag_deg | FAIL | 11.8 | HG 2.2 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | stand: lumbar_sag_deg | FAIL | 11.5 | HG 2.2 +/- 7.2 (real -17.8; HG skeleton offset) | HG matching pose |
| B | sit_desk: wrist_flex L | PASS | 70.0 | |x| <= 70; HG -11.4 | human wrist range |
| B | sit_desk: wrist_flex R | PASS | 70.0 | |x| <= 70; HG 2.8 | human wrist range |
| B | hand_cup: ribcage_over_pelvis_cm | PASS | 3.3 | real -0.6 +/- 4.2; HG -1.3 | real-human range |
| B | sit_desk: shoulder_tilt_lat_deg | PASS | 0.0 | real 4.5 +/- 5.0; HG 0.8 | real-human range |
| B | stand: foot L sole to floor | PASS | -4.4 mm | -5..+5 mm | on the floor |
| B | hand_cup: foot L sole to floor | PASS | -4.4 mm | -5..+5 mm | on the floor |
| B | stand: knee_flex_deg | PASS | 6.7 | real 11.0 +/- 5.0; HG 2.4 | real-human range |
| B | stand: foot R sole to floor | PASS | -4.3 mm | -5..+5 mm | on the floor |
| B | hand_cup: knee_flex_deg | PASS | 6.7 | real 11.0 +/- 5.0; HG 13.3 | real-human range |
| B | hand_cup: foot R sole to floor | PASS | -4.3 mm | -5..+5 mm | on the floor |
| B | hand_cup: trunk_sag_deg | PASS | 3.4 | real -0.7 +/- 5.0; HG -1.5 | real-human range |
| B | stand: wrist_out_of_hip_cm | PASS | 10.9 | real 17.7 +/- 8.4; HG 18.2 | real-human range |
| B | sit_desk: head_fwd_deg | PASS | 12.2 | HG 16.1 +/- 5.0 (real 0.0; HG skeleton offset) | HG matching pose |
| B | stand: ribcage_over_pelvis_cm | PASS | 2.5 | real -0.6 +/- 4.2; HG -1.4 | real-human range |
| B | hand_cup: wrist_flex R | PASS | 52.0 | |x| <= 70; HG 0.0 | human wrist range |
| B | stand: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 0.0 | real-human range |
| B | hand_cup: weight_shift_pct | PASS | 0.0 | real 6.7 +/- 10.0; HG 9.2 | real-human range |
| B | stand: trunk_sag_deg | PASS | 2.6 | real -0.7 +/- 5.0; HG -1.6 | real-human range |
| B | hand_cup: shoulder_tilt_lat_deg | PASS | 0.1 | real 3.4 +/- 5.0; HG 8.5 | real-human range |
| B | stand: foot L pitch on the floor | PASS | 2.8 | |x| <= 5 | foot flat |
| B | hand_cup: foot L pitch on the floor | PASS | 2.8 | |x| <= 5 | foot flat |
| B | stand: shoulder_tilt_lat_deg | PASS | 0.7 | real 3.4 +/- 5.0; HG 0.0 | real-human range |
| B | stand: foot R pitch on the floor | PASS | 2.7 | |x| <= 5 | foot flat |
| B | hand_cup: foot R pitch on the floor | PASS | 2.7 | |x| <= 5 | foot flat |
| B | sit_desk: thoracic_sag_deg | PASS | -4.9 | HG -2.5 +/- 5.0 (real 13.4; HG skeleton offset) | HG matching pose |
| B | hand_cup: wrist_dev L | PASS | -13.4 | |x| <= 30; HG 39.5 | human wrist range |
| B | stand: wrist_dev R | PASS | 12.0 | |x| <= 30; HG 0.0 | human wrist range |
| B | stand: shin_fwd_deg | PASS | 2.0 | HG 3.6 +/- 5.0 (real 9.4; HG skeleton offset) | HG matching pose |
| B | stand: stance_width_over_hipw | PASS | 1.9 | HG 2.02 +/- 0.4 (real 1.3; HG skeleton offset) | HG matching pose |
| B | stand: wrist_dev L | PASS | -9.0 | |x| <= 30; HG 0.0 | human wrist range |
| B | stand: shoulder_level_cm | PASS | 0.5 | <= 2.0; HG 0.0 | human range |
| B | hand_cup: hand R inside prop kw_can | PASS | 0 verts, max 0.5 mm | <= 2 mm | no penetration |
| B | hand_cup: hand R inside prop kwp_cup.001 | PASS | 0 verts, max 0.3 mm | <= 2 mm | no penetration |
| B | stand: thoracic_sag_deg | PASS | -5.1 | HG -4.4 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | stand: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | hand_cup: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.6 +/- 5.0; HG 0.0 | real-human range |
| B | stand: wrist_flex L | PASS | 3.1 | |x| <= 30; HG -0.0 | human wrist range |
| B | sit_desk: pelvis_tilt_lat_deg | PASS | 0.0 | real 0.5 +/- 5.0; HG 0.0 | real-human range |
| B | sit_desk: foot L pitch on the floor | PASS | -0.5 | |x| <= 5 | foot flat |
| B | sit_desk: foot R pitch on the floor | PASS | -0.5 | |x| <= 5 | foot flat |
| B | hand_cup: thoracic_sag_deg | PASS | -3.8 | HG -4.3 +/- 5.0 (real 8.7; HG skeleton offset) | HG matching pose |
| B | stand: wrist_flex R | PASS | 2.5 | |x| <= 30; HG 0.0 | human wrist range |
| B | stand: arm_flex_deg | PASS | -5.9 | real -5.2 +/- 10.6; HG -10.2 | real-human range |
| B | hand_cup: head_tilt_lat_deg | PASS | -0.6 | <= 8.0; HG -1.0 | human range |
| B | stand: elbow_flex_deg | PASS | 28.1 | real 26.9 +/- 21.6; HG 28.4 | real-human range |
| B | stand: head_tilt_lat_deg | PASS | 0.5 | <= 8.0; HG -0.0 | human range |
| B | hand_cup: shoulder_level_cm | PASS | 0.1 | <= 2.0; HG 5.3 | human range |
| B | stand: head_fwd_deg | PASS | 12.0 | real 12.9 +/- 23.2; HG 12.6 | real-human range |
| B | hand_cup: wrist_flex L | PASS | 2.9 | |x| <= 70; HG 7.7 | human wrist range |
| B | stand: arm_abduct_deg | PASS | 16.8 | real 17.0 +/- 12.4; HG 9.1 | real-human range |
| B | hand_cup: head_fwd_deg | PASS | 13.2 | real 12.9 +/- 23.2; HG 12.8 | real-human range |
| B | stand: hip_angle_deg_L | PASS | 171.1 | 160-190 (straight stand); HG 173.3 | human stand |
| B | stand: hip_angle_deg_R | PASS | 170.8 | 160-190 (straight stand); HG 173.3 | human stand |
| B | stand: finger spread L (index-pinky) | PASS | 19.1 | 3-40; HG 13.9 | relaxed hand |
| B | stand: finger spread R (index-pinky) | PASS | 19.1 | 3-40; HG 13.9 | relaxed hand |
| B | sit_desk: shoulder_level_cm | PASS | 0.0 | <= 2.0; HG 0.5 | human range |
| B | sit_desk: head_tilt_lat_deg | PASS | -0.0 | <= 8.0; HG -3.0 | human range |
| B | sit_desk: hip_angle_deg_L | PASS | 89.1 | 80-125 (seated); HG 97.1 | human seated range |
| B | sit_desk: knee_angle_deg_L | PASS | 85.4 | 70-130 (seated); HG 95.0 | human seated range |
| B | sit_desk: hip_angle_deg_R | PASS | 89.1 | 80-125 (seated); HG 97.6 | human seated range |
| B | sit_desk: knee_angle_deg_R | PASS | 85.4 | 70-130 (seated); HG 95.0 | human seated range |
| B | sit_desk: finger spread L (index-pinky) | PASS | 19.1 | 3-40; HG 13.9 | relaxed hand |
| B | sit_desk: finger spread R (index-pinky) | PASS | 19.1 | 3-40; HG 29.4 | relaxed hand |
| B | hand_cup: finger spread L (index-pinky) | PASS | 19.1 | 3-40; HG 32.1 | relaxed hand |
| B | hand_cup: arm L inside the torso | PASS | 26 verts, max 37.6 mm | HG 26 verts, max 59.3 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: finger spread R (index-pinky) | PASS | 8.6 | 3-40; HG 15.3 | relaxed hand |
| B | hand_cup: arm R inside the torso | PASS | 0 verts, max 0.0 mm | HG 10 verts, max 58.1 mm | <= HG + 20 verts and + 10 mm |
| B | hand_cup: hand R inside prop kwp_lid | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |
| B | hand_cup: hand R inside prop kwp_straw | PASS | 0 verts, max 0.0 mm | <= 2 mm | no penetration |

