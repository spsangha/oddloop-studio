# Kinda Wild public builder library

These copies and opt-in setup steps are for new builds, not replacements for rendered Shorts or changes to the production workflows. No purchased Human Generator content was used. See each asset’s `SOURCE.md` and upstream licence before using it; include the applicable credits in the Short’s description.

| Item | Storage and credit |
|---|---|
| [BodyParts3D 4.0](bodyparts3d/SOURCE.md) | Original cervical, vessel and jaw/teeth OBJs; “BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International”. |
| [HOLD](hold/SOURCE.md) | Eight original-scale BVH payloads, losslessly gzip-wrapped; “HOLD: Humanoid Omniskill Loco-manipulation Dataset, RAI Institute and Boston Dynamics, CC BY 4.0.” |
| [KinemiQ Free Animations](kinemiq/SOURCE.md) | Original FBX and GLB v1.0 release ZIPs; “Quaternius animations and mannequin, distributed by KinemiQ as Free Game Animations v1.0, CC0 1.0.” |
| [Khronos glTF models](khronos/SOURCE.md) | GLB props, per-asset CC0 or allowed CC BY exception, with individual credit lines and metadata. |
| [mesh-tension](mesh-tension/SOURCE.md) | Blender add-on source, MIT; Copyright (c) 2021 Chirag Raman. |
| [Building Tools](building_tools/SOURCE.md) | Blender add-on source, MIT; Copyright (c) 2019 Ian Karanja. |
| [Oculus Audio Pack 01](oculus-foley/SOURCE.md) | 43 WAVs, “Oculus Audio Pack 01” by Oculus VR, LLC, CC BY 4.0. |
| [MolecularNodes](molecularnodes/SOURCE.md) | Runner-only, GPL-3.0-or-later; Molecular Nodes, Copyright 2022–2024 Brady Johnston. |
| [FLIP Fluids](flip-fluids/SOURCE.md) | Runner-only free-source build, GPL-3.0 and MIT; FLIP Fluids, Ryan L. Guy & Dennis Fassbaender. Opt in; not production validated. |
| [HumGen3D](humgen3d-notes/SOURCE.md) | Original notes only; HumGen3D by Oliver J. Post and contributors. Inspect/make changes on a private copy. |

## Manual smoke workflow

From a ref containing this directory and `.github/workflows/third_party_smoke.yml`, run `gh workflow run third_party_smoke.yml --ref <branch> -f molecularnodes=true -f flip_fluids=false`. The `kw-third-party-smoke` artifact contains the contact sheet, JSON report and per-item stills. A pass checks import/registration on Blender 4.2.3, not the production pipeline or compatibility with the private cast. Retargeting HOLD/KinemiQ onto that rig is the builder's later job.

For optional tools in a Short-specific job, use an isolated `BLENDER_USER_RESOURCES`, absolute `BLENDER_BIN`, and `KW_SMOKE_CACHE`. Reuse the optional cache keys and call the corresponding `setup_optional.sh` command from the workflow. This is opt-in and changes no existing workflow.
