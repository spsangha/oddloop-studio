# HK render library: licences per asset

These renders use no real photos, no real video, no AI images and nothing paid. Every model is built procedurally in Blender by our own code in this folder.

| Asset / data | Used in | Source | Licence | Attribution line |
|---|---|---|---|---|
| Building footprints + heights | harbour_day, harbour_night, map_base, peak_tram, xmas_square | OpenStreetMap via OpenFreeMap vector tiles (OpenMapTiles schema), https://openfreemap.org | ODbL 1.0 (data); tiles free | "© OpenStreetMap contributors; tiles: OpenFreeMap / OpenMapTiles" |
| Terrain (elevation) | harbour_*, map_base, dragons_back, beach_bay, peak_tram | Terrain Tiles on AWS Open Data (Mapzen terrarium), https://registry.opendata.aws/terrain-tiles/ (SRTM, GMTED, ETOPO1 and others) | Open data; attribution required | "Terrain: Mapzen Terrain Tiles / AWS Open Data (SRTM, NASA; GMTED, USGS; ETOPO1, NOAA)" |
| Hong Kong Trail GPX (Dragon's Back line) | dragons_back | hk/third_party/data/hk-trails-gpx (oskarols/hk-trails-gpx) | CC0 | none needed |
| HDRI skies: kloofendal_48d_partly_cloudy_puresky, qwantani_dusk_2_puresky, kloppenheim_02 | day/soft scenes | Poly Haven, https://polyhaven.com | CC0 | none needed |
| Font jf-openhuninn 2.1 (signboard + label text) | all scenes with text | hk/third_party/fonts/jf-openhuninn | SIL OFL 1.1 | none needed (font is not resold) |
| Vehicles, ferries, tram, buses, taxis, minibus, MTR, Peak Tram, plane, junk, sampan, cable car, people figurines, stalls, temple, food | all | our own procedural code (mini.py, subjects.py) | ours | — |
| Blender 4.2.3 | renderer | blender.org | GPL (output is ours) | — |

We checked Kenney, Quaternius and ambientCG (all CC0) first. Their low-poly cars and props are generic and not Hong Kong-shaped (no double-decker, tram, red minibus or Star Ferry), so this batch builds every vehicle itself. They are still the first place to look for future generic props such as benches, bins and plants.

What this means for any Reel using these plates:
- If a frame shows OSM-derived buildings (the harbour, map, Peak and Statue Square plates), the description needs "© OpenStreetMap contributors".
- If a frame shows real terrain (the harbour, map, Dragon's Back, beach and Peak plates), the description needs "Terrain: Mapzen / AWS Open Data".
- Liveries and signs are stylised and generic: no operator logos, and no trademarked artwork beyond plain place names and route numbers.
