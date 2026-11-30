# HK Unlocked — Third-Party Assets, Data & Helpers

All items in this directory are verified redistributable for the public `spsangha/oddloop-studio` repository. Each folder includes its upstream `LICENSE` and `SOURCE.md` (repository URL, commit/release, date, SPDX licence, credit line). Nothing in `hk/_template_v6/build.py` or handed-over Reels was modified.

## Index

| Category | Path | Licence | Credit Line |
|---|---|---|---|
| Handwriting Fonts (Brush) | `fonts/yisu-fonts/` (`YisuHuasha-Bold.otf`, `YisuLouhen-Bold.otf`) | `OFL-1.1` | Yisu Fonts (易書字體) by zjlgdx (SIL OFL 1.1). |
| Handwriting Font (Pen) | `fonts/yozai-font/` (`Yozai-Medium.ttf`) | `OFL-1.1` | Yozai Font (悠哉字體) by LXGW (SIL OFL 1.1). |
| HK Upright Sans (VF) | `fonts/chiron-hei-hk/` (`ChironHeiHKVF.otf`) | `OFL-1.1` | Chiron Hei HK (昭源黑體) by Chiron Fonts (SIL OFL 1.1). |
| Rounded CJK Font | `fonts/jf-openhuninn/` (`jf-openhuninn-2.1.ttf`) | `OFL-1.1` | jf open-huninn (粉圓體) by justfont (SIL OFL 1.1). |
| 3D Emoji Subset (80 PNGs) | `icons/fluentui-emoji/` | `MIT` | Fluent Emoji by Microsoft Corporation (MIT). |
| Stroke Icons (31 SVGs) | `icons/lucide/` | `ISC` | Lucide Icons (ISC). |
| Outline Icons (30 SVGs) | `icons/tabler-icons/` | `MIT` | Tabler Icons by Paweł Kuna (MIT). |
| HK Trails GPX (5 files) | `data/hk-trails-gpx/` | `CC0-1.0` | HK Trails GPX tracks by oskarols (CC0 1.0). |
| HK 18 Districts Table | `data/hk-districts/` (`all-district.json`, `all-flat.csv`) | `CC-BY-4.0` | Hong Kong administrative divisions data by open-admin-data (CC BY 4.0). |
| HK Bus Fetch-and-Cache | `data/hk-bus-crawling/fetch_hkbus.py` | `GPL-2.0` | Transit data © HKSAR Government / DATA.GOV.HK via hkbus/hk-bus-crawling. |
| Cantonese Lexicon | `cantonese_qa/rime-cantonese/jyut6ping3.words.dict.yaml` | `CC-BY-4.0` | Cantonese lexicon by CanCLID / rime-cantonese (CC BY 4.0). |
| OpenCC HK Variant Tables | `cantonese_qa/opencc-hk/` | `Apache-2.0` | OpenCC variant tables by BYVoid (Apache-2.0). |
| Cantonese QA Script & Deps | `zh_check.py`, `cantonese_qa/requirements-cantonese.txt` | Repo / `Apache-2.0` + `CC-BY-4.0` | Uses OpenCC HK tables & rime-cantonese word dictionary. |
| Tapered Freehand Stroke | `sketch_helpers/perfect_freehand/perfect_freehand.py` | `MIT` | perfect-freehand algorithm by Steve Ruiz (MIT). |
| Rough Cairo Hachure | `sketch_helpers/rough_cairo/rough_cairo.py` | `MIT` | Inspired by Rough.js by Preet Shihn (MIT). |
| Easing Curves | `sketch_helpers/easings/easings.py` | `BSD-3-Clause` | Easing equations from PyTweening by Al Sweigart (BSD-3-Clause). |

## Not Adopted / Not Copied
- **p5.brush (`acamposuribe/p5.brush`)**: Requires browser + WebGL2 (`p5.js`); our render stack is headless Python Cairo without Chromium. Replaced by `sketch_helpers/perfect_freehand/` and `sketch_helpers/rough_cairo/`.
- **neon-zenith Blender tenement scripts (`billpwchan/neon-zenith`)**: Dropped per scope trim; not copied.
- **hk-bus-crawling daily JSON**: Not committed to git (~8.2 MB daily snapshot); fetched on demand into local dated cache via `data/hk-bus-crawling/fetch_hkbus.py`.
