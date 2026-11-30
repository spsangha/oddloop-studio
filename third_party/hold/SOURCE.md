# HOLD motion clips

- Source: [RAI Institute and Boston Dynamics](https://github.com/rai-opensource/hold/tree/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale), commit `f80b04d384d4ec8922c88deada878c88597a3cf9`, fetched 30 November 2026.
- Licence: [CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
- Credit: “HOLD: Humanoid Omniskill Loco-manipulation Dataset, RAI Institute and Boston Dynamics, CC BY 4.0.” Add the source URL, licence link and a note about trim, retarget or edits if you make them.
- Changes: original-scale, non-mirrored human BVH payloads only, with lossless gzip wrapping to save checkout space; no rescaling, trimming, filtering or LFS. `gzip -dk clip.bvh.gz` restores the original. Import BVH using Z up, then remap and bake on a duplicate of the private character. Check planted feet, hand/prop contact and retiming rather than trusting the imported action alone.

The selection includes standing reach, chair sit/stand candidates `E1` and `E2`, carrying/box handling candidates `J1`, `L1` and `L2`, a lift candidate `M1`, and `squatting_001` as a squat-to-stand candidate. The labels on the coded filenames are descriptions of candidates, not upstream action names; confirm the useful segment on the source rig before retargeting.
