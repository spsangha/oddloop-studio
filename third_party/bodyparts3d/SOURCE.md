# BodyParts3D 4.0

- Source: [DBCLS release](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html), [is-a OBJ ZIP](https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/isa_BP3D_4.0_obj_99.zip), compatibility release 4.0. Fetched by byte range on 30 November 2026. [human-atlas](https://github.com/ashemag/human-atlas) was used only to locate parts; no index code or repacked meshes were copied.
- Licence: [CC BY 4.0](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html). Credit exactly: “BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International”.
- Changes: 40 unmodified OBJ entries were extracted, with no remeshing or origin changes. Smoke-test scale, shader and subdivision are not written back. Retain the common atlas origin if assembling parts. OBJ comments identify coordinates in millimetres.

| Parts | IDs |
|---|---|
| Cervical C1 through C7 | FJ3176, FJ3177, FJ3161, FJ3164, FJ3167, FJ3170, FJ3172 |
| Right and left vertebral arteries | FJ1725, FJ1725M |
| Mandible | FJ3289 |
| Upper and lower gingiva | FJ1252, FJ1253 |
| 28 individual teeth, no wisdom teeth | FJ1254–FJ1281 |

## trunk/ (14 Dec 2026, NEW10 fish-bone fix round)
154 OBJ parts (gzipped) from BodyParts3D 4.0 "partof" 99 % reduced set
(https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/partof_BP3D_4.0_obj_99.zip): esophagus, stomach,
duodenum, jejunum and ileum parts, ileocecal junction, ascending / transverse / descending colon, rectum, ribs and
costal cartilages, sternum, all vertebrae, sacrum, both hip bones. names.tsv = FJ id, English name, vertex count.
Used by loop/kw/kwanat.py (real anatomy inside a KW person).
Licence: CC BY 4.0. Credit: "BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution 4.0 International".

## skull/ (17 Dec 2026, NEW13 ear-swab Short)
11 OBJ parts (gzipped) from the same BodyParts3D 4.0 "partof" 99 % reduced set
(https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/partof_BP3D_4.0_obj_99.zip): cranial and facial bones
FJ3200, FJ3309, FJ3394, FJ3386, FJ3281 (temporal), FJ3380, FJ3274, FJ3392, FJ3287, FJ3375, FJ3269. Used with obj/FJ3289
(mandible) and the 28 teeth by loop/kw/kwear.py (Skull class: the ear opening on a real skull).
Licence: CC BY 4.0. Credit: "BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution 4.0 International".

## organs/ (18 Dec 2026, NEW16 water Short)
64 OBJ parts (gzipped) from the same BodyParts3D 4.0 "partof" 99 % reduced set
(https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/partof_BP3D_4.0_obj_99.zip): right / left kidney FJ3147 /
FJ3145, right / left ureter FJ3146 / FJ3144, urinary bladder FJ3149, and the 59 brain parts listed in brain_ids.txt.
Used by loop/kw/kwwater.py (Kidneys and Brain classes: real organs inside a KW person).
Licence: CC BY 4.0. Credit: "BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution 4.0 International".
