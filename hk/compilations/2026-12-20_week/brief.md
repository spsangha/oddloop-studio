# HK Unlocked weekly Facebook compilation, 14-20 Dec 2026 (Sun 20 Dec, post 20:00 HKT, Facebook only, F25)

Revision 20 Dec 12:30-13:10 HKT, after two owner reports: (1) Ocean Park HK$50 is SOLD OUT; (2) no sound at the start, about 5 s of silence at each chapter card.

- File: HKUnlocked_week_2026-12-14_20_facebook.mp4, 4:39 (279.2 s), 1080x1920, 30 fps, H.264 1.5 Mbps + AAC 128k. Integrated loudness -14.3 LUFS, true peak -2.9 dBFS. exiftool XMP/C2PA/IPTC/JUMBF/AI = 0.
- Every card is spoken (Ava +4% b2, the same voice setup as the Reels, pauses inside each line capped at 0.14 s). The voice starts at about 0.03 s. Intro card 3.9 s: "This week on HK Unlocked: ten ways to save in Hong Kong." Chapter cards 1.8-2.9 s: "One. Disneyland, two visits." ... "Ten. Say it in Cantonese." End card 2.3 s: "Which one helped you most? Comment below." No music bed, because the voice covers every card.
- Each Reel's silent end-card tail is cut to 0.35 s after its last sound, with a 0.15 s fade.
- silencedetect n=-45dB d=0.4 on the whole file finds only 4 gaps: 27.02-27.43 (0.42 s), 51.60-52.05 (0.46 s), 76.16-76.59 (0.43 s), 102.68-103.10 (0.42 s). All are natural pauses inside a Reel, all under 0.6 s, and there is none at the start.
- Card notes: Ocean Park "SOLD OUT / 已售罄"; Disneyland "Some dates have ended / 部分日期已過". Card text keeps only numbers that are spoken.
- Left out: 15 Dec Tim Ho Wan (Citi card-only deal).
- Built by hk/_template_v6/compile.py from hk/compilations/2026-12-20_week/comp.json (card voices in vo/). Run 50581790700 (an earlier fix run, 50581250288, still had the Reel tails). First version: 50575687356.
