# HK Unlocked weekly Facebook compilation, 14-20 Dec 2026 (Sun 20 Dec, post 20:00 HKT, Facebook only, F25)

Revision 3, 20 Dec 13:30-14:10 HKT (owner: "We need it continuously running"). No static cards at all: the nine Reels play back to back.
Revision 2 (13:00): the Ocean Park HK$50 chapter (card + Reel) was removed, SOLD OUT. Revision 1 (12:30): spoken cards, Reel tails cut.

- File: HKUnlocked_week_2026-12-14_20_facebook.mp4, 3:20 (200.5 s), 1080x1920, 30 fps, H.264 1.6 Mbps + AAC 128k. Integrated -14.0 LUFS, LRA 1.4 LU, true peak -1.6 dBFS. exiftool XMP/C2PA/IPTC/JUMBF/AI = 0.
- Opens straight on Reel 1's animation (its own voice from 0.03 s). Intro overlay banner, top, 0-3.0 s: "This week on HK Unlocked: 9 ways to save / 本週9個慳錢方法". No extra voice is added.
- Each Reel gets a small top banner (slides in and out, 2.5 s) at its start: "k/9 title / 中文", placed above the Reel's own text boxes.
- Each Reel is cut in the pause before its last line (the "Comment below" CTA), so its CTA, end card and held last frames never play. The join to the next Reel is a 0.3 s video crossfade plus a 0.3 s audio overlap.
- Short holds inside the Reels (map and summary pauses) get a slow 0.6 %/s push-in only while they hold, so motion never stops.
- Ending: the last Reel (Cantonese) ends on motion with the CTA overlay "Which one helped you most? Comment below / 邊條最幫到你？留言話我知" at the bottom for the last 3 s. No white card, no black frame.
- Checks (qa/checks.txt): freezedetect n=0.003 d=0.6 found none. silencedetect n=-45dB d=0.4 found none, and the first sound is at 0.03 s. qa/contact_5s.jpg has a frame every 5 s; qa/frames_joins_banners.jpg has frames at every join, banner, the end CTA and the last frame. No banner covers Reel text.
- Left out: 15 Dec Tim Ho Wan (Citi card-only deal); 16 Dec Ocean Park HK$50 (SOLD OUT, never repost).
- Built by hk/_template_v6/compile_cont.py ("mode": "continuous" in comp.json). Run 50584162092 (commit abf93b3). Earlier runs: 50582613290, 50581790700, 50575687356.
