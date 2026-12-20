# HK Unlocked Quick Reel: Say it in Cantonese, ask the way on a trail (Sun 20 Dec 2026, quick 20:30 HKT)

Daily automation run 82327c08, Reel (B). FORMAT CYCLE quick Sunday F17 "Say it in Cantonese" (format_row 5: one question, one answer), week A. It reuses the main Reel's Blender plates (ridge, AFCD stand, hikers, bus 3M, huts) and the same voice setup, with a new hook and angle: how to ask the way to Sunset Peak in Cantonese. It is not a re-cut. Theme LANTERN. Deal: none. No map, so the credit is Blender only.

## What it shows (VO 6 lines / 49 words, 17.7 s, 2.37 words/s)
- 0-3 s: hook "Say it in Cantonese / 廣東話點講", caveat "Ask the way on a trail / 行山問路", pill "M goi / 唔該 = excuse me" from 1.3 s.
- The phrase "M goi, Daai Dung Saan dim haang? / 唔該，大東山點行？" is heard twice from a native Cantonese voice (zh-HK-HiuMaanNeural -12%). The other lines are Ava +4% b2, max pause 0.28 s.
- Breakdown chips: "M goi = excuse me", "Dim haang = which way?", "Any place: ___ dim haang?". You can also ask the AFCD guides at Pak Kung Au.
- End card with three phrase rows, plus the comment question "Which phrase next? / 下次想學邊句？".

## Runs
- Encode-only from the main Reel's plates (reuse 50572481103 + 50573499706): 50573884377 (QA failed: 10-word opener, 51 words, no second state by 1.6 s, long chip past x 900), then 50574513159, then the final run 50575144301.

## Template changes
- build.py: opt-in multi-voice lines (lines[].voice / rate, b588aa2); opt-in chip "size" for long phrase chips (7219589).

## QA
- qa.py GATE PASS. exiftool XMP/C2PA/IPTC/JUMBF/AI tags = 0.

## Known issues
- The Cantonese lines use a Jyutping-style spelling (M goi, Daai Dung Saan, dim haang) without tone numbers.
