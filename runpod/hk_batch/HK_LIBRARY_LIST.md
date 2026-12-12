# HK Unlocked: reusable render library (ranked by expected reuse)

This list was built on 12 Dec 2026 from posted_index.md, used_topics.json (41 posted topics), topic_bank.md, topic_bank_v2.md, playbook_v3.md, reel_standard_v3.md and research/visual_rules.md.

Look: a bold moving tilt-shift 3D miniature (diorama) of the place. Maps are support only. There are no real photos, no real video and no neon. Night scenes use warm light only.

Every subject is rendered once as a clean plate, with separate data passes so other themes can go on top later without a re-render:
- `still.png`: 1080x1920 beauty plate, Cycles, AgX Punchy, miniature depth of field.
- `loop.mp4`: a seamless 4 s loop (96 frames at 24 fps, H.264). Frame 97 equals frame 1, and check_loop.py proves this for every moving object.
- `pass_normal.exr`, `pass_depth.exr`, `pass_index.exr`: data for a sketch/ink outline theme (normal plus object-ID edges), fog or depth grading, and sky masks (sky depth is infinite).
- `pass_albedo.png`: flat colour for paper, poster or flat-colour themes, re-tinted per series.
- `meta.json`: camera, lens, frames, samples and timings, so a theme pass can be matched later.

Status for this batch: R = rendered on the 12 Dec pods (still + passes + loop); S = still + passes only; L = listed for later.

Final state (12 Dec 2026): all 21 subjects have still.png, thumb and passes in kw-assets `hk/renders_2026-12-12/`; 20 have loop.mp4. xmas_square has no loop (8.9 s/frame, cut by the pod deadline twice) - render it with LOOP_ONLY=1 on a future pod. Contact sheet: `hk/renders_2026-12-12/contact_sheet.jpg`. Three H100 pods, about US$5.43 in total.

| Rank | Subject id | What it shows | Why it is reused (topics so far plus the banks) | Themes it can carry | Batch |
|---|---|---|---|---|---|
| 1 | harbour_day | Victoria Harbour from TST: real OSM skyline on real terrain, two Star Ferries crossing, a junk | Star Ferry HK$4, A Symphony of Lights, the HK$8.30 night out, Maritime Museum, Lamma/Cheung Chau ferries, skyline vs Sky100, harbour cruises, junk boats (8+ topics) | day, sketch, flat colour, map-pin overlay | R |
| 2 | tram_street | Ding Ding tram street: tong lau, painted signboards, trams both ways, red taxis, walkers | tram pay at front, the HK$8.30 night out, LKF/Wan Chai, Happy Valley races, Causeway Bay shopping (5+ topics) | day, sketch, flat colour | R |
| 3 | map_base | Miniature map of HK Island and Kowloon (real terrain plus OSM buildings) for route lines and pins | "how to get there" and route maps in almost every Reel (map support rule) | map, route overlay, pins | R |
| 4 | mtr_platform | MTR platform cutaway: screen doors, a train sliding through, passengers | MTR exit plus fare line in most Reels; transport hacks; student series | day, flat colour | R |
| 5 | bus_street | Double-decker buses (KMB red, Citybus yellow) and a bus stop | Stanley bus 6, Big Buddha bus 23, Tai O bus 11, bus vs MTR hacks | day, sketch | R |
| 6 | taxi_minibus | Red, green and blue taxis, red and green minibuses, a taxi rank | red taxi tour, East Dam minibus 9A, airport taxi fares, Sai Kung, transport hacks | day, flat colour | R |
| 7 | street_night | Old street at night with warm painted signboards (no neon) | nightlife, Temple Street, Mong Kok, eats-after-dark, LKF | night, sketch | R |
| 8 | dim_sum | Dim sum table on a slowly turning lazy susan: siu mai, har gow, char siu bao, egg tarts, tea | One Dim Sum, Kwai Chung siu mai, Tai Cheong egg tart, Michelin cheap eats, EAT HERE series (6+ topics) | warm, flat colour, sketch | R |
| 9 | dragons_back | Dragon's Back ridge on real terrain with the real HK Trail stage 8 line and moving hikers | Dragon's Back + Big Wave Bay, the whole TRAIL GUIDE series (MacLehose, Lion Rock and others) | day, route line on the trail, sketch | R |
| 10 | beach_bay | Beach bay on real Repulse Bay terrain: umbrellas, shark-net floats, lifeguard tower | Turtle Cove, Big Wave Bay, beach season and water quality, Tai Long Wan | day, flat colour | R |
| 11 | peak_tram | Peak Tram on the slope with Central and the harbour below | Peak Circle Walk, skyline vs Sky100, the Peak on a budget | day, sketch | R |
| 12 | xmas_square | Statue Square Christmas tree (WinterFest style) with twinkling bulbs and crowds | WinterFest, Pacific Place Christmas, Christmas markets, TST lights (yearly, 4+ topics every December) | night, warm | S (no loop) |
| 13 | night_market | Night market stalls (Temple Street style) leading to a Tin Hau temple, warm bulbs | Temple Street, night markets, Ladies' Market, temple and culture topics | night, sketch | R |
| 14 | island_pier | Outlying island ferry pier: docked ferry, sampans, village houses, bikes | Lamma hike, Cheung Chau, Peng Chau, Mui Wo, Tai O, DAY TRIP series | day, flat colour | R |
| 15 | escalator | Mid-Levels escalator climbing a steep street | Mid-Levels escalator, Soho eats, Central secrets | day, sketch | R |
| 16 | airport_a21 | Airport terminal kerb, A21 airport bus, taxis, planes | A21 vs Airport Express, travel hacks, BUSINESS TRAVEL | day | R |
| 17 | temple_incense | Temple interior with turning incense coils (Man Mo style), warm light | Man Mo, Wong Tai Sin, Che Kung (CNY), culture topics | warm, sketch | R |
| 18 | harbour_night | The harbour plate at night, warm windows | A Symphony of Lights, the night out, NYE fireworks base | night | R |
| 19 | lanterns_cny | Lunar New Year red lanterns and flower-market stalls | CNY markets, flower markets, Che Kung, yearly in Jan/Feb | night, red/gold | R |
| 20 | lanterns_midautumn | Mid-Autumn lantern carnival with a moon | Mid-Autumn lanterns, Tai Hang Fire Dragon base, yearly in Sep | night, multicolour | R |
| 21 | cable_car | Cable car up to a Big Buddha (Ngong Ping style), stylised hills | NP360, Big Buddha bus 23 vs cable car, Lantau day trips | day | R |

## Listed for later (not in this batch)
- People and crowd figurine sheet with alpha: queue, hikers, tourists with luggage, students, families. Figurines already appear inside every plate (mini.people_assets), so a separate sheet comes later.
- Map pieces per district (Kowloon close-up, Lantau, Sai Kung and New Territories) on the same map_base kit: change the bbox in fetch.py TERRAIN and BUILD_AREAS.
- Seasonal sets: Halloween (LKF, Ocean Park), Dragon Boat races, Cheung Chau Bun Festival tower, Tai Hang Fire Dragon, NYE harbour fireworks (harbour_night plus a fireworks pass), summer typhoon signal.
- Places: Happy Valley racecourse, Tai O stilt houses, Ocean Park cable car, Disneyland-style castle (generic), M+/West Kowloon waterfront, Sai Kung pier and junk boats, Lion Rock (lionrock.json exists in the repo cache), Choi Hung estate colours (follow the rules), Lee Tung Avenue.
- Street furniture kit stills: bilingual street sign, MTR exit sign (generic), bus stop flag, railings, post box, taxi stand, Octopus reader (generic, no logo).

## How to re-render, add a subject or change a theme
- Add `build_<id>()` to subjects.py and put `<id>` in ORDER at its rank.
- Run `DRYRUN=1 bash runpod/hk_batch/run.sh` (free, in the sandbox), then `bash runpod/hk_batch/run.sh` (one pod; every rule is built in).
- Run `blender -b --factory-startup --python runpod/hk_batch/check_loop.py -- <id>` to prove the loop is seamless.
