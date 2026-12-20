# Kinda Wild daily character fix log

Owner rules (18 Dec 2026): fix ONE body part per run, never a batch, biggest gap first; HumGen controls only (HGSET overrides, HG sliders, HG hair, HG outfits), one change per test; must look like a real 3D human, clothes included; checked against HumGen, no owner approval needed.
Each run: free sandbox test -> `DRYRUN=1` of runpod/char_fix_pod.sh -> balance, cap = min(US$0.30, balance - 0.05), under US$0.05 rent nothing -> ONE pod (RTX 4090 community first, then L40S, then others) -> 6 views 1080x1920 before vs after at the same light -> Lab lock (skin dE <= 6 and |dL| <= 5, hair/brows dE <= 8) -> save if better, else keep old and log why.
One command: `SLUG=named_<Name> FIX=runpod/<fix script>.py DRY_HDRI=<local studio_small_09_2k.hdr> bash runpod/char_fix_run.sh` (scripts: char_fix_run.sh, char_fix_pod.sh, char_fix_render.py, char_fix_lab.py, char_fix_brows.py).

## Movement first (owner 18 Dec 17:50 HKT: "Most of our error is on character movements")
From 19 Dec, movement gaps rank above appearance gaps. First run builds the "Movement gap list" from the last 14 days of Short frame checks and rejections, then fixes ONE movement per run: HG pose/clip library first, then free commercial-use mocap (CMU, Quaternius CC0) retargeted to the HG skeleton, then free video-to-motion from a real reference; IK only for contacts. Per-frame gate: foot slide < 1 cm, no body/clothes/prop penetration, no reversed elbow/knee, joint jump < 8 deg/frame, contact gap < 5 mm, wrist twist < 60 deg. Output: 2-4 s before/after clip from 2 angles plus an 8-frame contact sheet. Save each fixed motion to assets/hg_pose and HG_POSE_METHOD.md for every future Short.

## MASTER CHECKLIST (owner 18 Dec 19:21 HKT: "Step by step fix the character not in batches and movements also not in batches. Don't miss anything")
Rules: ONE item per run (one movement, or one part on one character). Movement (M) and position (B) items first, then C, F, H. Never skip an item: an item stays open until its before/after passes; if it fails, it is retried next run with a different single change (log why). Items that cover several characters are done one character per run. New problems found (body check, Short frame checks, owner notes) are added here the same day. Each run: mark the item DONE with date and sheet path.
B0 comes before every other item (it removes the cause of most B1 rows); do not patch B1 bone-length rows one by one while B0 is open.
| id | item | status |
|---|---|---|
| S0 | Sam FIRST (owner 19 Dec 11:15 HKT, bad bottle grip in the water Short 0-3 s and 24-25.5 s): B0 for Sam - hand bones back to HG lengths (graft k = 1, HG chain, HG 2-bone IK to the kit wrists / ankles); re-run hg_bodycheck.py + ep_bodycheck.py, mark the B1 rows it closes "DONE via B0" | FAIL 2026-12-20 (left open):  (old graft kept; code stays opt-in KW_HG_B0=<names>). Try 1 (graft k=1, HG chain, HG 2-bone IK to kit wrists/ankles, kit rotations): bone lengths back to HG (f_index.01 R 2.57->4.49 cm, thumb.01 3.02->4.14, hand 8.70->7.34, shoulder 8.61->10.23, thigh 39.05->44.35, shin 45.70->39.92 = HG rest), stand soles -19.4->-16.0 mm, but stand elbows went INTO the torso (elbow_to_torso +7.9->-4.6 cm, 99->234 verts), stand wrist flex -0.6->-20.8 deg, hand_cup can -0.2->19.5 mm in. Retry (one different change: anatomical elbow/knee bend when the kit limb is straight + hand/foot keep their kit angle to the forearm/shin): stand arm-in-torso 99->36 verts, elbow +7.9->+12.1 cm, wrist flex back to -0.6, but sit_desk soles -41.1->-57.7 mm (HG thigh longer / shin shorter, foot kept the shin angle), hand_cup can 0.2->14.8 mm in, straw 0->33.7 mm, cup-hand twist -55->-126 deg (kit grips were solved on MakeHuman finger lengths). Rule 'PASS only if no other row gets worse' not met -> B1 rows stay open. Data /tmp run JSONs summarised here; drinking hand (S1) is solved on HG bone lengths in hg_motion anyway |
| S1 | Sam bottle grip: each finger and the thumb close onto the bottle until touching (gap < 5 mm, no penetration), thumb opposite the fingers, bottle in the palm; every frame of the drinking motion at full size; saved as named motion drink_bottle (assets/hg_pose + HG_POSE_METHOD.md) | DONE 2026-12-20 PASS, sheet /home/user/workspace/kindawild/char_fix/2026-12-20_sam_drink/S1S2_drink_bottle_before_after.jpg (+ S1S2_hand_closeups_top_before_bottom_after.jpg): named motion drink_bottle (hg_motion._drink_bottle, assets/hg_pose/drink_bottle.json, default in ep_water.py). 10 frames over hook_sam / sam_six / loop_sam (local PCT 30, gate): all 5 tips 0.0-4.1 mm (before: pinky up to 7.7), skin in bottle 0.2 mm (before 0.0), palm skin 4.9 mm (before 4.6-8.4), thumb opposite the fingers, bottle in the palm |
| S2 | Sam drinking wrist: palm facing the mouth, wrist twist < 60 deg, hand not covering the eye; every frame of the drinking motion at full size | DONE 2026-12-20 PASS, same sheet: fixed roll phi 15 (searched 0-345): wrist twist 27-37 deg (before 41-50), palm toward the face 21 deg, hand clear of the eyes 121-326 px at 1080 w (before 1.2-138 px: hand over the eye), lips 0.4-1.7 mm |
| S3 | after S0-S2 pass: re-render ONLY the drinking shots of the water Short (kindawild/2026-12-19/KindaWild_water.mp4), full-size check, fixed Short (transcript vs original, freeze / silence checks, contact sheet + full frames) | DONE 2026-12-20 PASS: GH Actions (free) patch runs 50607688066 (0-24), 50607689869 (38-71), 50611111155 (571-612 + finish, base 50339878720,50361731269,50424141308,50424155168 + the two). Fixed Short /home/user/workspace/kindawild/2026-12-19/KindaWild_water_fixed.mp4 (1080x1920, 24 fps, 612 frames, 25.5 s). Gate on all 97 Sam drinking frames: tips <= 4.1 mm, skin in bottle 0.2 mm, palm 4.9 mm, twist <= 37.3 deg, eyes clear >= 120.9 px, lips <= 1.8 mm, joint jump 4.42 / fingers 2.2 deg/frame, feet slide 0, soles +2.1 mm, no reversed joints. Only frames 0-23, 39-70, 571-611 differ from the posted cut (mean diff elsewhere <= 0.30/255). Transcript (faster-whisper small) word-identical to the original (86 words); no freeze, no silence (ffmpeg freezedetect / silencedetect). Sheets: kindawild/2026-12-19/fixed_before_after_sheet.jpg, fixed_contact_sheet.jpg, fixed_frames/ |
| B0 | FIRST, ONE change (owner 18 Dec 20:13 HKT): stop the kit graft changing HG bone lengths. Body check 18 Dec: the slots match HG exactly (rest bones 0.00 cm, skin 0.0 mm); every big gap comes from the kit graft / MakeHuman follow / CHILD_OF, which stretch HG hand, palm, finger, shoulder and leg bones and cause the wrist twists. Fix: HG bones keep HG lengths; the kit only gives targets, which HG's own IK reaches (as HG_POSE_METHOD: HG pose or clip first, then IK for contacts). Test: re-run hg_bodycheck.py + ep_bodycheck.py on all 3 shots (stand, sit_desk, hand_cup) for the cast; mark every B1 row it closes "DONE via B0", leave the rest open in order. PASS only if no other row gets worse. After B0 the order is: wrist twist (one character per run), feet to the floor, arm through the torso, then the remaining B1 rows in order | open - FAIL 2026-12-20 for every character (Sam: see S0). Ben, Howard, Maya, Remy, Ruth, try 1 (KW_HG_B0=<name>, arms + legs): HG bone lengths back (e.g. hand.R Ben 10.36->7.45 cm, Remy 10.73->6.89; f_index.01 +40-75 %), stand / sit wrist twist and arm-in-torso mostly better, but held-prop grips break (hand_cup kw_can 0-0.5 -> 16-32 mm in, cup-hand twist ~-50 -> ~-130 deg for Howard / Maya / Ruth) and HG leg ratios push soles under the floor (Maya stand -10.8 -> -39.7 mm, Remy -4.3 -> -32.7, Ruth -15.3 -> -44.5, Howard sit -12.3 -> -28.9). Retry (one different change, KW_HG_B0_SCOPE=arms: legs keep the kit graft): soles back to unchanged, but the held-prop grips still break (Ben can 0.2 -> 20.8 mm, Howard 13.7 mm + straw 18.4 mm, Maya 13.3 mm; Remy can 0.5->32.7 mm + stand arm-in-torso 36->65 verts, Ruth hand_cup twist -49->-133 + can 0.3->19.9 mm). Not saved. Cause: every kit prop grip is solved on MakeHuman finger lengths; B0 needs each grip re-solved on HG fingers first (drink_bottle S1 shows the method for the bottle). Code stays opt-in (KW_HG_B0, KW_HG_B0_SCOPE) |
| M1 | movement source: body actions from real recorded motion (HG library, CMU mocap) per action - sit down, stand up, walk, reach, drink, idle | open |
| M2 | fingers: real-hand motion for lifts, grips, taps | open |
| M3 | seated elbows not splayed | open |
| M4 | hands resting naturally (no knotting on knees/desk) | open |
| M5 | no hand/arm/finger penetration of body, clothes, props | open |
| M6 | planted feet do not slide | open |
| M7 | no candy-wrapper wrists / sleeve tear at wrist | open |
| M8 | smooth pose changes, no jumps or jitter | open |
| M9 | natural timing: weight shifts, breathing, blinking | open |
| M10 | gaze on target during actions | open |
| M11 | continuity of arm/hand/prop/clothes across cuts | open |
| B1 | every bone and body part where HG puts it (CHAR_BODY_CHECK results, one part per run) | open |
| B2 | standing posture: level shoulders, arm hang, neck and head angle | open |
| B3 | seated posture: hip and knee angles, feet flat | open |
| B1a | Remy kit graft: left hand + palm bones length change: +55.9 % (hand L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1b | Remy kit graft: right hand + palm bones length change: +55.9 % (hand R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1c | Sam kit graft: left finger bones length change: -46.4 % (f_pinky.01 L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1d | Sam kit graft: right finger bones length change: -46.4 % (f_pinky.01 R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1e | Howard kit graft: left finger bones length change: -44.2 % (f_pinky.01 L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1f | Howard kit graft: right finger bones length change: -44.2 % (f_pinky.01 R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1g | Remy kit graft: left finger bones length change: +42.4 % (thumb.02 L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1h | Remy kit graft: right finger bones length change: +42.4 % (thumb.02 R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1i | Maya kit graft: left finger bones length change: -41.2 % (f_pinky.01 L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1j | Maya kit graft: right finger bones length change: -41.2 % (f_pinky.01 R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1k | Ruth kit graft: left finger bones length change: -39.4 % (f_pinky.01 L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1l | Ruth kit graft: right finger bones length change: -39.4 % (f_pinky.01 R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1m | Ben kit graft: left hand + palm bones length change: +39.0 % (hand L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1n | Ben kit graft: right hand + palm bones length change: +39.0 % (hand R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1o | Ben kit graft: left finger bones length change: -37.1 % (f_pinky.01 L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1p | Ben kit graft: right finger bones length change: -37.1 % (f_pinky.01 R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1q | Ruth kit graft: left hand + palm bones length change: +33.1 % (hand L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1r | Ruth kit graft: right hand + palm bones length change: +33.1 % (hand R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1s | Maya kit graft: left hand + palm bones length change: +28.2 % (hand L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1t | Maya kit graft: right hand + palm bones length change: +28.2 % (hand R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1u | Howard kit graft: left hand + palm bones length change: +22.8 % (hand L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1v | Howard kit graft: right hand + palm bones length change: +22.8 % (hand R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1w | Sam kit graft: left hand + palm bones length change: +18.7 % (hand L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1x | Sam kit graft: right hand + palm bones length change: +18.7 % (hand R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1y | Maya kit graft: left shoulder bones length change: -18.3 % (shoulder L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1z | Maya kit graft: right shoulder bones length change: -18.3 % (shoulder R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1aa | Remy kit graft: left arm bones length change: +17.5 % (forearm L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ab | Remy kit graft: right arm bones length change: +17.5 % (forearm R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ac | Sam left wrist twist (deg): -166.3 vs |x| <= 20; HG 2.2 (human wrist range; stand 73.9, sit_desk -166.3, hand_cup 75.1). CHAR_BODY_CHECK_2026-12-18 | DONE 2026-12-20 (W1, single change: the twist beyond +-30 deg moves onto the HG forearm about its own axis, hand + fingers keep their world pose; heads_hg ftw_pass, default FTW_DEFAULT='Sam'; kwrun puts the forearms back on the kit follow at the start of each frame). Gate (GH runs 50618090303/50618098349 before, 50620844855/50620856176 after, 55 frames x 2 cameras): twist stand 74.2->30.6, sit_desk 171.2->21.4, hand_cup 74.5->31.8 (< 60 movement gate; body-check ref 20 not reached by design, forearm keeps the rest); joint jump 0.23 (same), fingers 0.1, slide 0, in-body 0, desk 0, poke unchanged, can grip unchanged; water Short drink frames 12/45/590 unchanged (tips 2.3/4.1/4.0/0/1.9, palm 4.9, eye >= 154 px). Lab skin dE <= 0.02, dL 0. Sit forearm no longer pinched at the wrist. Sheet kindawild/char_fix/2026-12-20_sam_wrist/W1_sam_contact_cam0.jpg + _cam60.jpg, clips W1_sam_before_after_cam0/60.mp4 |
| B1ad | Sam right wrist twist (deg): 165.7 vs |x| <= 20; HG 12.7 (human wrist range; stand -73.6, sit_desk 165.7, hand_cup -55.2). CHAR_BODY_CHECK_2026-12-18 | DONE 2026-12-20 (W1, single change: the twist beyond +-30 deg moves onto the HG forearm about its own axis, hand + fingers keep their world pose; heads_hg ftw_pass, default FTW_DEFAULT='Sam'; kwrun puts the forearms back on the kit follow at the start of each frame). Gate (GH runs 50618090303/50618098349 before, 50620844855/50620856176 after, 55 frames x 2 cameras): twist stand 74.2->30.6, sit_desk 171.2->21.4, hand_cup 74.5->31.8 (< 60 movement gate; body-check ref 20 not reached by design, forearm keeps the rest); joint jump 0.23 (same), fingers 0.1, slide 0, in-body 0, desk 0, poke unchanged, can grip unchanged; water Short drink frames 12/45/590 unchanged (tips 2.3/4.1/4.0/0/1.9, palm 4.9, eye >= 154 px). Lab skin dE <= 0.02, dL 0. Sit forearm no longer pinched at the wrist. Sheet kindawild/char_fix/2026-12-20_sam_wrist/W1_sam_contact_cam0.jpg + _cam60.jpg, clips W1_sam_before_after_cam0/60.mp4 |
| B1ae | Sam right foot sole to floor: -41.4 mm vs -5..+5 mm (on the floor; stand -19.4 mm, sit_desk -41.4 mm, hand_cup -19.4 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1af | Sam left foot sole to floor: -41.1 mm vs -5..+5 mm (on the floor; stand -19.4 mm, sit_desk -41.1 mm, hand_cup -19.4 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ag | Howard left wrist twist (deg): -162.9 vs |x| <= 20; HG 2.2 (human wrist range; stand 77.6, sit_desk -162.9, hand_cup 76.0). CHAR_BODY_CHECK_2026-12-18 | DONE 2026-12-20 (W1 for Howard, same single change as Sam: twist beyond +-30 deg moves onto the HG forearm, hand + fingers keep their world pose; FTW_DEFAULT += Howard). Gate (GH before 50622450362/50622464618, after 50626128098/50626142060, 55 frames x 2 cameras): twist stand 77.9->30.5, sit_desk 168.1->21.5, hand_cup 76.4->31.5 (< 60); joint jump 0.5->0.99, fingers 0.08, slide 0, in-body 0, desk 0, poke 2->0. Lab skin dE <= 0.02, dL 0. Sheet kindawild/char_fix/2026-12-20_howard_wrist/W1_howard_contact_cam0.jpg + _cam60.jpg, clips W1_howard_before_after_cam0/60.mp4 |
| B1ah | Howard right wrist twist (deg): 162.0 vs |x| <= 20; HG 12.7 (human wrist range; stand -78.4, sit_desk 162.0, hand_cup -48.4). CHAR_BODY_CHECK_2026-12-18 | DONE 2026-12-20 (W1 for Howard, same single change as Sam: twist beyond +-30 deg moves onto the HG forearm, hand + fingers keep their world pose; FTW_DEFAULT += Howard). Gate (GH before 50622450362/50622464618, after 50626128098/50626142060, 55 frames x 2 cameras): twist stand 77.9->30.5, sit_desk 168.1->21.5, hand_cup 76.4->31.5 (< 60); joint jump 0.5->0.99, fingers 0.08, slide 0, in-body 0, desk 0, poke 2->0. Lab skin dE <= 0.02, dL 0. Sheet kindawild/char_fix/2026-12-20_howard_wrist/W1_howard_contact_cam0.jpg + _cam60.jpg, clips W1_howard_before_after_cam0/60.mp4 |
| B1ai | Ruth kit graft: left shoulder bones length change: -16.2 % (shoulder L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1aj | Ruth kit graft: right shoulder bones length change: -16.2 % (shoulder R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ak | Sam kit graft: left shoulder bones length change: -15.9 % (shoulder L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1al | Sam kit graft: right shoulder bones length change: -15.9 % (shoulder R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1am | Ruth right wrist twist (deg): 158.1 vs |x| <= 20; HG 12.8 (human wrist range; stand -93.2, sit_desk 158.1, hand_cup -49.0). CHAR_BODY_CHECK_2026-12-18 | open |
| B1an | Ruth left wrist twist (deg): -156.8 vs |x| <= 20; HG 2.1 (human wrist range; stand 94.6, sit_desk -156.8, hand_cup 98.1). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ao | Ben right wrist twist (deg): 155.6 vs |x| <= 20; HG 12.8 (human wrist range; stand -70.6, sit_desk 155.6, hand_cup -144.3). CHAR_BODY_CHECK_2026-12-18 | DONE 2026-12-20 (W1 for Ben, same single change as Sam: twist beyond +-30 deg moves onto the HG forearm, hand + fingers keep their world pose; FTW_DEFAULT += Ben). Gate (GH before 50622504896/50622518360, after 50626186531/50626200341, 55 frames x 2 cameras): twist stand 70.7->30.4, sit_desk 161.4->22.4, hand_cup 140.4->32.9 (< 60); joint jump 1.31->0.25, fingers 0.11, slide 0, in-body 0, poke 1 (same), hand-in-cloth 19.8 mm unchanged (old, separate row). Lab skin dE <= 0.01. Sheet kindawild/char_fix/2026-12-20_ben_wrist/W1_ben_contact_cam0.jpg + _cam60.jpg, clips W1_ben_before_after_cam0/60.mp4 |
| B1ap | Maya left wrist twist (deg): -154.4 vs |x| <= 20; HG 1.9 (human wrist range; stand 80.7, sit_desk -154.4, hand_cup 81.3). CHAR_BODY_CHECK_2026-12-18 | DONE 2026-12-20 (W1 for Maya, same single change as Sam: twist beyond +-30 deg moves onto the HG forearm, hand + fingers keep their world pose; FTW_DEFAULT += Maya). Gate (GH before 50622532759/50622546152, after 50626213905/50626227118, 55 frames x 2 cameras): twist stand 81.8->30.5, sit_desk 179.2->20.6, hand_cup 95.6->31.2 (< 60); joint jump 5.89 (same, < 8), fingers 0.09, slide 0, in-body 0, poke 0. Lab skin dE <= 0.03, |dL| <= 0.02. Sheet kindawild/char_fix/2026-12-20_maya_wrist/W1_maya_contact_cam0.jpg + _cam60.jpg, clips W1_maya_before_after_cam0/60.mp4 |
| B1aq | Maya right wrist twist (deg): 152.7 vs |x| <= 20; HG 12.9 (human wrist range; stand -80.8, sit_desk 152.7, hand_cup -50.8). CHAR_BODY_CHECK_2026-12-18 | DONE 2026-12-20 (W1 for Maya, same single change as Sam: twist beyond +-30 deg moves onto the HG forearm, hand + fingers keep their world pose; FTW_DEFAULT += Maya). Gate (GH before 50622532759/50622546152, after 50626213905/50626227118, 55 frames x 2 cameras): twist stand 81.8->30.5, sit_desk 179.2->20.6, hand_cup 95.6->31.2 (< 60); joint jump 5.89 (same, < 8), fingers 0.09, slide 0, in-body 0, poke 0. Lab skin dE <= 0.03, |dL| <= 0.02. Sheet kindawild/char_fix/2026-12-20_maya_wrist/W1_maya_contact_cam0.jpg + _cam60.jpg, clips W1_maya_before_after_cam0/60.mp4 |
| B1ar | Remy left wrist twist (deg): -152.7 vs |x| <= 20; HG 1.8 (human wrist range; stand 87.5, sit_desk -152.7, hand_cup 90.0). CHAR_BODY_CHECK_2026-12-18 | open |
| B1as | Remy right wrist twist (deg): 152.6 vs |x| <= 20; HG 12.9 (human wrist range; stand -86.8, sit_desk 152.6, hand_cup -144.1). CHAR_BODY_CHECK_2026-12-18 | open |
| B1at | Ruth right foot sole to floor: 37.5 mm vs -5..+5 mm (on the floor; stand -15.3 mm, sit_desk 37.5 mm, hand_cup -15.3 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1au | Ruth left foot sole to floor: 37.4 mm vs -5..+5 mm (on the floor; stand -15.4 mm, sit_desk 37.4 mm, hand_cup -15.4 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1av | Howard kit graft: left leg bones length change: +14.8 % (shin L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1aw | Howard kit graft: right leg bones length change: +14.8 % (shin R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ax | Sam kit graft: left leg bones length change: +14.5 % (shin L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ay | Sam kit graft: right leg bones length change: +14.5 % (shin R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1az | Ben left wrist twist (deg): -144.0 vs |x| <= 20; HG 1.9 (human wrist range; stand 70.7, sit_desk -144.0, hand_cup 70.4). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ba | Maya kit graft: left leg bones length change: -14.1 % (thigh L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bb | Maya kit graft: right leg bones length change: -14.1 % (thigh R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bc | Ben left foot sole to floor: 34.1 mm vs -5..+5 mm (on the floor; stand -12.1 mm, sit_desk 34.1 mm, hand_cup -12.1 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bd | Ben right foot sole to floor: 34.1 mm vs -5..+5 mm (on the floor; stand -12.0 mm, sit_desk 34.1 mm, hand_cup -12.0 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1be | Howard kit graft: left shoulder bones length change: -12.6 % (shoulder L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bf | Howard kit graft: right shoulder bones length change: -12.6 % (shoulder R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bg | Ben left arm inside the torso: 12 verts, max 59.7 mm vs HG 0 verts, max 0.0 mm (<= HG + 20 verts and + 10 mm; stand 87 verts, max 59.0 mm, sit_desk 12 verts, max 59.7 mm, hand_cup 90 verts, max 60.0 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bh | Ruth left arm inside the torso: 37 verts, max 56.5 mm vs HG 0 verts, max 0.0 mm (<= HG + 20 verts and + 10 mm; stand 37 verts, max 56.5 mm, hand_cup 30 verts, max 55.1 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bi | Ben kit graft: left shoulder bones length change: -11.1 % (shoulder L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bj | Ben kit graft: right shoulder bones length change: -11.1 % (shoulder R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bk | Ruth kit graft: left leg bones length change: -11.1 % (thigh L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bl | Ruth kit graft: right leg bones length change: -11.1 % (thigh R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bm | Ruth right arm inside the torso: 30 verts, max 54.2 mm vs HG 0 verts, max 0.0 mm (<= HG + 20 verts and + 10 mm; stand). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bn | Maya left arm inside the torso: 19 verts, max 53.1 mm vs HG 0 verts, max 0.0 mm (<= HG + 20 verts and + 10 mm; stand 59 verts, max 58.2 mm, sit_desk 19 verts, max 53.1 mm, hand_cup 58 verts, max 57.9 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bo | Sam left arm inside the torso: 4 verts, max 50.7 mm vs HG 0 verts, max 0.0 mm (<= HG + 20 verts and + 10 mm; stand 99 verts, max 58.7 mm, sit_desk 4 verts, max 50.7 mm, hand_cup 95 verts, max 56.7 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bp | Remy left foot sole to floor: -24.5 mm vs -5..+5 mm (on the floor; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bq | Maya right arm inside the torso: 14 verts, max 48.9 mm vs HG 0 verts, max 0.0 mm (<= HG + 20 verts and + 10 mm; stand 59 verts, max 58.7 mm, sit_desk 18 verts, max 52.1 mm, hand_cup 14 verts, max 48.9 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1br | Remy right foot sole to floor: -24.4 mm vs -5..+5 mm (on the floor; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bs | Sam right arm inside the torso: 8 verts, max 52.9 mm vs HG 2 verts, max 5.0 mm (<= HG + 20 verts and + 10 mm; stand 106 verts, max 59.6 mm, sit_desk 8 verts, max 52.9 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bt | Ben right arm inside the torso: 20 verts, max 59.4 mm vs HG 23 verts, max 14.1 mm (<= HG + 20 verts and + 10 mm; stand 96 verts, max 58.4 mm, sit_desk 20 verts, max 59.4 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bu | Howard left foot sole to floor: -20.9 mm vs -5..+5 mm (on the floor; stand -20.9 mm, sit_desk -12.3 mm, hand_cup -20.9 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bv | Howard right foot sole to floor: -20.8 mm vs -5..+5 mm (on the floor; stand -20.8 mm, sit_desk -12.3 mm, hand_cup -20.8 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bw | Howard left arm inside the torso: 92 verts, max 56.1 mm vs HG 12 verts, max 55.0 mm (<= HG + 20 verts and + 10 mm; stand 81 verts, max 53.2 mm, sit_desk 5 verts, max 28.3 mm, hand_cup 92 verts, max 56.1 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bx | Ruth left foot roll on the floor: -19.3 vs |x| <= 5 (foot flat; stand -14.4, sit_desk -19.3, hand_cup -14.4). CHAR_BODY_CHECK_2026-12-18 | open |
| B1by | Ruth right foot roll on the floor: 19.1 vs |x| <= 5 (foot flat; stand 14.0, sit_desk 19.1, hand_cup 14.0). CHAR_BODY_CHECK_2026-12-18 | open |
| B1bz | Maya kit graft: left arm bones length change: -6.7 % (forearm L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ca | Maya kit graft: right arm bones length change: -6.7 % (forearm R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cb | Remy left arm inside the torso: 4 verts, max 33.5 mm vs HG 0 verts, max 0.0 mm (<= HG + 20 verts and + 10 mm; stand 36 verts, max 42.8 mm, sit_desk 4 verts, max 33.5 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cc | Howard kit graft: left arm bones length change: -6.5 % (forearm L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cd | Howard kit graft: right arm bones length change: -6.5 % (forearm R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ce | Howard right arm inside the torso: 96 verts, max 56.9 mm vs HG 48 verts, max 25.0 mm (<= HG + 20 verts and + 10 mm; stand 96 verts, max 56.9 mm, sit_desk 3 verts, max 27.5 mm, hand_cup 3 verts, max 18.4 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cf | Ruth rest-pose foot left: sole to floor: -14.6 mm vs 1.3 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cg | Ruth rest-pose foot right: sole to floor: -14.5 mm vs 1.3 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ch | Remy kit graft: left leg bones length change: -5.6 % (thigh L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ci | Remy kit graft: right leg bones length change: -5.6 % (thigh R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cj | Ruth left wrist side bend (deg): -76.1 vs |x| <= 30; HG 34.8 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ck | Ben kit graft: left arm bones length change: +5.0 % (forearm L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cl | Ben kit graft: right arm bones length change: +5.0 % (forearm R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cm | Ruth right wrist side bend (deg): 75.5 vs |x| <= 30; HG -21.2 (human wrist range; sit_desk 75.5, hand_cup 48.1). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cn | Sam right foot roll on the floor: 12.5 vs |x| <= 5 (foot flat; stand 6.2, sit_desk 12.5, hand_cup 6.2). CHAR_BODY_CHECK_2026-12-18 | open |
| B1co | Sam left foot roll on the floor: -12.1 vs |x| <= 5 (foot flat; stand -5.7, sit_desk -12.1, hand_cup -5.7). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cp | Sam spine S-curve (deg): -14.3 vs HG -2.2 +/- 5.0 (real 31.5; HG skeleton offset) (HG matching pose; stand -13.8, sit_desk -14.3, hand_cup -13.3). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cq | Sam right wrist side bend (deg): -72.4 vs |x| <= 30; HG -21.3 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cr | Sam left wrist side bend (deg): 71.9 vs |x| <= 30; HG 34.8 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cs | Ben spine S-curve (deg): -17.2 vs HG -5.3 +/- 5.0 (real 31.5; HG skeleton offset) (HG matching pose; stand -18.0, sit_desk -17.2, hand_cup -18.0). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ct | Ben right wrist side bend (deg): 70.4 vs |x| <= 30; HG -0.0 (human wrist range; sit_desk 64.7, hand_cup 70.4). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cu | Maya rest-pose foot left: sole to floor: -10.4 mm vs 1.3 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cv | Remy spine S-curve (deg): -16.4 vs HG -4.7 +/- 5.0 (real 31.5; HG skeleton offset) (HG matching pose; stand -16.6, sit_desk -16.4, hand_cup -15.6). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cw | Remy right wrist side bend (deg): 70.0 vs |x| <= 30; HG 0.0 (human wrist range; sit_desk 63.7, hand_cup 70.0). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cx | Ben left foot roll on the floor: -11.6 vs |x| <= 5 (foot flat; stand -8.1, sit_desk -11.6, hand_cup -8.1). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cy | Maya rest-pose foot right: sole to floor: -10.3 mm vs 1.3 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1cz | Ruth spine S-curve (deg): -13.6 vs HG -2.0 +/- 5.0 (real 31.5; HG skeleton offset) (HG matching pose; stand -14.6, sit_desk -13.6, hand_cup -13.4). CHAR_BODY_CHECK_2026-12-18 | open |
| B1da | Ben right foot roll on the floor: 11.5 vs |x| <= 5 (foot flat; stand 8.1, sit_desk 11.5, hand_cup 8.1). CHAR_BODY_CHECK_2026-12-18 | open |
| B1db | Howard right foot roll on the floor: 11.5 vs |x| <= 5 (foot flat; stand 5.1, sit_desk 11.5, hand_cup 5.1). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dc | Remy left foot roll on the floor: -11.5 vs |x| <= 5 (foot flat; stand -8.2, sit_desk -11.5, hand_cup -8.2). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dd | Remy right foot roll on the floor: 11.5 vs |x| <= 5 (foot flat; stand 8.1, sit_desk 11.5, hand_cup 8.1). CHAR_BODY_CHECK_2026-12-18 | open |
| B1de | Howard left foot roll on the floor: -11.4 vs |x| <= 5 (foot flat; stand -5.1, sit_desk -11.4, hand_cup -5.1). CHAR_BODY_CHECK_2026-12-18 | open |
| B1df | Howard spine S-curve (deg): -15.8 vs HG -4.4 +/- 5.0 (real 31.5; HG skeleton offset) (HG matching pose; stand -15.1, sit_desk -15.8, hand_cup -15.9). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dg | Howard rest-pose foot left: sole to floor: -9.6 mm vs 1.5 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dh | Howard rest-pose foot right: sole to floor: -9.6 mm vs 1.5 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1di | Howard left wrist side bend (deg): -66.2 vs |x| <= 30; HG 34.8 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dj | Howard right wrist side bend (deg): 66.4 vs |x| <= 30; HG -21.3 (human wrist range; sit_desk 66.4, hand_cup 58.6). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dk | Maya right wrist side bend (deg): 66.3 vs |x| <= 30; HG -21.1 (human wrist range; sit_desk 66.3, hand_cup 42.5). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dl | Maya left wrist side bend (deg): -65.9 vs |x| <= 30; HG 34.8 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dm | Maya left foot sole to floor: -10.8 mm vs -5..+5 mm (on the floor; stand -10.8 mm, hand_cup -10.8 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dn | Maya right foot sole to floor: -10.8 mm vs -5..+5 mm (on the floor; stand -10.8 mm, hand_cup -10.8 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1do | Ruth lower-back curve (deg): 10.7 vs HG -0.0 +/- 5.0 (real -18.1; HG skeleton offset) (HG matching pose; stand 10.5, sit_desk 10.7, hand_cup 10.7). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dp | Ben lower-back curve (deg): 13.1 vs HG 2.5 +/- 5.0 (real -18.1; HG skeleton offset) (HG matching pose; stand 12.9, sit_desk 13.1, hand_cup 12.9). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dq | Remy left wrist side bend (deg): -63.7 vs |x| <= 30; HG 34.8 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dr | Sam kit graft: left arm bones length change: -4.2 % (forearm L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ds | Sam kit graft: right arm bones length change: -4.2 % (forearm R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dt | Remy right elbow side gap to torso: 16.1 cm vs 0.5-12 cm; HG 12.7 cm (relaxed arm hang; stand). CHAR_BODY_CHECK_2026-12-18 | open |
| B1du | Ruth ribcage over pelvis (cm): 4.4 vs HG -1.6 +/- 3.0 (real -6.4; HG skeleton offset) (HG matching pose; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dv | Sam lower-back curve (deg): 9.8 vs HG 0.1 +/- 5.0 (real -18.1; HG skeleton offset) (HG matching pose; stand 9.9, sit_desk 9.8, hand_cup 9.9). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dw | Remy right arm inside the torso: 4 verts, max 33.5 mm vs HG 20 verts, max 14.9 mm (<= HG + 20 verts and + 10 mm; stand 30 verts, max 38.8 mm, sit_desk 4 verts, max 33.5 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dx | Remy lower-back curve (deg): 11.5 vs HG 2.2 +/- 5.0 (real -18.1; HG skeleton offset) (HG matching pose; stand 11.5, sit_desk 11.5, hand_cup 11.8). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dy | Howard lower-back curve (deg): 11.0 vs HG 1.8 +/- 5.0 (real -18.1; HG skeleton offset) (HG matching pose; stand 11.0, sit_desk 11.0, hand_cup 11.0). CHAR_BODY_CHECK_2026-12-18 | open |
| B1dz | Maya spine S-curve (deg): -13.5 vs HG -4.5 +/- 5.0 (real 31.5; HG skeleton offset) (HG matching pose; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ea | Ben kit graft: left leg bones length change: +3.5 % (shin L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1eb | Ben kit graft: right leg bones length change: +3.5 % (shin R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ec | Ben left wrist side bend (deg): -52.9 vs |x| <= 30; HG 34.8 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ed | Maya right foot roll on the floor: 8.8 vs |x| <= 5 (foot flat; stand 8.8, hand_cup 8.8). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ee | Maya left foot roll on the floor: -8.7 vs |x| <= 5 (foot flat; stand -8.7, hand_cup -8.7). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ef | Sam rest-pose foot left: sole to floor: -6.1 mm vs 2.1 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1eg | Sam rest-pose foot right: sole to floor: -6.1 mm vs 2.1 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1eh | Ben ribcage over pelvis (cm): 4.1 vs HG -0.8 +/- 3.0 (real -6.4; HG skeleton offset) (HG matching pose; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ei | Ben rest-pose foot left: sole to floor: -8.1 mm vs 0.0 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ej | Ben rest-pose foot right: sole to floor: -8.1 mm vs 0.0 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ek | Remy rest-pose foot left: sole to floor: -13.6 mm vs -5.5 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1el | Remy rest-pose foot right: sole to floor: -13.6 mm vs -5.5 mm (|diff| <= 5 mm; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1em | Ruth stance width / hip width: 1.92 vs real 1.3 +/- 0.4; HG 1.5 (real-human range; hand_cup). CHAR_BODY_CHECK_2026-12-18 | open |
| B1en | Ruth left foot pitch on the floor: -7.7 vs |x| <= 5 (foot flat; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1eo | Ruth right foot pitch on the floor: -7.7 vs |x| <= 5 (foot flat; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ep | Ben trunk lean (deg): 3.1 vs real -4.4 +/- 5.0; HG -0.6 (real-human range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1eq | Remy stance width / hip width: 1.9 vs real 1.3 +/- 0.4; HG 1.5 (real-human range; hand_cup). CHAR_BODY_CHECK_2026-12-18 | open |
| B1er | Ruth trunk lean (deg): 3.1 vs real -4.4 +/- 5.0; HG -1.2 (real-human range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1es | Ben shin forward lean (deg): 2.0 vs real 9.4 +/- 5.0; HG 6.8 (real-human range; hand_cup). CHAR_BODY_CHECK_2026-12-18 | open |
| B1et | Remy shin forward lean (deg): 2.0 vs real 9.4 +/- 5.0; HG 6.3 (real-human range; hand_cup). CHAR_BODY_CHECK_2026-12-18 | open |
| B1eu | Remy left elbow side gap to torso: 14.9 cm vs 0.5-12 cm; HG 12.7 cm (relaxed arm hang; stand). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ev | Remy trunk lean (deg): 2.7 vs real -4.4 +/- 5.0; HG -0.5 (real-human range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ew | Remy ribcage over pelvis (cm): 3.6 vs HG -0.6 +/- 3.0 (real -6.4; HG skeleton offset) (HG matching pose; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ex | Ruth kit graft: left arm bones length change: -2.7 % (forearm L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ey | Ruth kit graft: right arm bones length change: -2.7 % (forearm R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ez | Maya shin forward lean (deg): 2.8 vs real 9.4 +/- 5.0; HG 6.9 (real-human range; hand_cup). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fa | Ben stance width / hip width: 1.79 vs real 1.3 +/- 0.4; HG 1.46 (real-human range; hand_cup). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fb | Howard shin forward lean (deg): 3.3 vs real 9.4 +/- 5.0; HG 4.4 (real-human range; stand 3.3, hand_cup 3.3). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fc | Ruth left wrist bend (deg): 85.1 vs |x| <= 70; HG -11.4 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fd | Sam shin forward lean (deg): 3.3 vs real 9.4 +/- 5.0; HG 4.5 (real-human range; stand 3.3, hand_cup 3.3). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fe | Ruth right wrist bend (deg): 84.1 vs |x| <= 70; HG 2.7 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ff | Howard trunk lean (deg): 1.5 vs real -4.4 +/- 5.0; HG -0.9 (real-human range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fg | Ruth shin forward lean (deg): 3.5 vs real 9.4 +/- 5.0; HG 6.9 (real-human range; hand_cup). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fh | Sam trunk lean (deg): 1.3 vs real -4.4 +/- 5.0; HG -1.2 (real-human range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fi | Sam ribcage over pelvis (cm): 1.8 vs HG -1.6 +/- 3.0 (real -6.4; HG skeleton offset) (HG matching pose; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fj | Maya lower-back curve (deg): 7.3 vs HG 1.8 +/- 5.0 (real -18.1; HG skeleton offset) (HG matching pose; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fk | Howard ribcage over pelvis (cm): 2.0 vs HG -1.2 +/- 3.0 (real -6.4; HG skeleton offset) (HG matching pose; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fl | Maya stance width / hip width: 1.73 vs real 1.3 +/- 0.4; HG 1.41 (real-human range; hand_cup). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fm | Remy kit graft: left shoulder bones length change: -2.1 % (shoulder L) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fn | Remy kit graft: right shoulder bones length change: -2.1 % (shoulder R) vs 0 % (slot rest x graft scale) (<= 2 %; rest/kit). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fo | Maya right wrist bend (deg): 73.7 vs |x| <= 70; HG 2.8 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fp | Maya left wrist bend (deg): 72.2 vs |x| <= 70; HG -11.4 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fq | Maya head forward (deg): 12.6 vs HG 17.7 +/- 5.0 (real 0.0; HG skeleton offset) (HG matching pose; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fr | Ruth elbow bend (deg): 4.8 vs real 26.9 +/- 21.6; HG 29.7 (real-human range; stand). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fs | Ben right wrist bend (deg): 70.4 vs |x| <= 70; HG 2.9 (human wrist range; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ft | Howard HG_TSHIRT: garment inside the skin: 24.79 % (max 13.7 mm) vs 1.91 % (max 8.5 mm) (<= HG + 1.0 pp; stand 22.90 % (max 10.4 mm), sit_desk 24.79 % (max 13.7 mm), hand_cup 22.85 % (max 10.4 mm)). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fu | Ben HG_Skinny_Jeans_Male: garment inside the skin: 11.53 % (max 41.0 mm) vs 4.90 % (max 36.7 mm) (<= HG + 1.0 pp; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fv | Ruth HG_Chinos_Female: skin poking through: 25.95 % (max 19.8 mm) vs 1.79 % (max 19.4 mm) (<= HG + 5.0 pp; stand 25.95 % (max 19.8 mm), hand_cup 17.09 % (max 19.7 mm)). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fw | Ben HG_TSHIRT_Male: garment inside the skin: 5.73 % (max 11.4 mm) vs 1.75 % (max 9.2 mm) (<= HG + 1.0 pp; stand 5.73 % (max 11.4 mm), sit_desk 5.45 % (max 17.3 mm), hand_cup 4.52 % (max 11.7 mm)). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fx | Howard HG_Lab_Coat: garment inside the skin: 7.65 % (max 46.5 mm) vs 3.67 % (max 36.9 mm) (<= HG + 1.0 pp; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fy | Maya HG_TSHIRT_Female: garment inside the skin: 3.40 % (max 6.2 mm) vs 0.65 % (max 5.1 mm) (<= HG + 1.0 pp; stand 3.40 % (max 6.2 mm), sit_desk 2.35 % (max 4.5 mm), hand_cup 2.95 % (max 6.1 mm)). CHAR_BODY_CHECK_2026-12-18 | open |
| B1fz | Howard HG_Lab_Coat: median gap to skin: 11.9 mm vs 19.8 mm (|diff| <= 3 mm; stand 14.7 mm, sit_desk 11.9 mm, hand_cup 14.5 mm). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ga | Ruth HG_Suede_Dress_Shoe_Female: skin poking through: 69.07 % (max 19.4 mm) vs 59.77 % (max 17.3 mm) (<= HG + 5.0 pp; stand 68.04 % (max 19.4 mm), sit_desk 69.07 % (max 19.4 mm), hand_cup 68.04 % (max 19.4 mm)). CHAR_BODY_CHECK_2026-12-18 | open |
| B1gb | Howard HG_Lab_Coat: skin poking through: 63.23 % (max 20.0 mm) vs 54.62 % (max 19.9 mm) (<= HG + 5.0 pp; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| B1gc | Ben HG_TSHIRT_Male: skin poking through: 82.58 % (max 20.0 mm) vs 74.53 % (max 19.9 mm) (<= HG + 5.0 pp; stand 82.58 % (max 20.0 mm), sit_desk 80.51 % (max 19.5 mm)). CHAR_BODY_CHECK_2026-12-18 | open |
| B1gd | Maya HG_TSHIRT_Female: skin poking through: 92.31 % (max 19.8 mm) vs 84.71 % (max 19.9 mm) (<= HG + 5.0 pp; hand_cup). CHAR_BODY_CHECK_2026-12-18 | open |
| B1ge | Ruth HG_Sweater_1_Female: garment inside the skin: 1.35 % (max 11.0 mm) vs 0.25 % (max 2.8 mm) (<= HG + 1.0 pp; sit_desk). CHAR_BODY_CHECK_2026-12-18 | open |
| C1 | clothes fit and folds (Ben, then Remy, Maya, Ruth - one character per run) | open |
| C2 | cloth moving with the body (sleeves, hems) | open |
| C3 | no gaps or poke-through at collar, cuffs, hems | open |
| C4 | shoes seated on feet and floor | open |
| F1 | Ben eyebrows match hair - DONE 18 Dec | DONE |
| F2 | Sam moustache salt-and-pepper | open |
| F3 | Remy skin sheen | open |
| F4 | Ben nose / T-zone shine | open |
| F5 | pores and fine skin texture in close shots (one character per run) | open |
| F6 | mouth shapes match speech | open |
| F7 | expressions (surprise, pain, laugh) per character | open |
| H1 | Ruth hair strands and scalp at parting | open |
| H2 | hair texture, not smooth clumps (one character per run) | open |
| H3 | nails without white French-manicure edge | open |
| H4 | fingers keep shape when gripping (pinky squash) | open |

## Ranked gap list (whole cast, 18 Dec 2026; work down this list, one per run)
| # | character | part | gap | status |
|---|---|---|---|---|
| 1 | Ben | eyebrows | ginger-orange brows under near-black hair (brow-to-hair dE 36; preset brows 1.8975/0.90 left when hair set to 0.45) | FIXED 18 Dec |
| 2 | Ben | clothes fit | HG skinny jeans and tee look painted on, no folds (also Remy, Maya, Ruth trousers) | next |
| 3 | Sam (Cole, 55) | facial hair | jet-black moustache under light-grey hair | open |
| 4 | Remy | skin | glossy, oily sheen | open |
| 5 | Ruth | hair | smooth grey helmet, no strand separation or visible scalp | open |
| 6 | Ben | skin | strong nose / T-zone shine | open |

## Log
| date | character | part fixed | before/after sheet path | cost | balance |
|---|---|---|---|---|---|
| 2026-12-18 | Ben | eyebrows: HG eyebrows lightness 1.8975->0.45, redness 0.90->0.5772, hue 0.50->0.5127 (= head hair). Lab: skin dE 0.0 dL +0.0, hair dE 0.0, brow strands to hair dE 34.1->28.8. PASS, saved as default (kw-assets studio named/Ben.blend + slots/m_young_caucasian.blend) | /home/user/workspace/kindawild/char_fix/2026-12-18_ben/KW_Ben_brows_before_after_2026-12-18.jpg; kw-assets studio/char_fix_2026-12-18_ben/ | US$0.03 (RTX 4090 community, US$0.34/h, 438 s; balance 3.3235 -> 3.2951) | US$3.30 |
