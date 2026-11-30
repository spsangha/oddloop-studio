# MolecularNodes (runner-only)

- Source: [MolecularNodes v4.2.12, Linux x64 release](https://github.com/BradyAJohnston/MolecularNodes/releases/tag/v4.2.12), pinned 30 November 2026. Licence: GPL-3.0-or-later. Notice: “Molecular Nodes, Copyright 2022–2024 Brady Johnston.”
- Changes: no source, release archive or molecular coordinates stored in Git. The optional workflow caches the checksum-verified archive and enables it under an isolated Blender profile. The smoke test fetches [PDB 1BNA](https://www.rcsb.org/structure/1BNA), a double-stranded DNA dodecamer, into its temporary output.
- Use: run `bash third_party/setup_optional.sh molecularnodes` with absolute `BLENDER_BIN`, `BLENDER_USER_RESOURCES` and `KW_SMOKE_CACHE` paths. Use the same Blender profile to create the Short's molecule scene. Fetch only the required public structure. Cite the specific data record in a Short using it.
