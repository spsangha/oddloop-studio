# HG animation clips (Quaternius UAL Standard, CC0)

Universal Animation Library [Standard] by Quaternius (CC0 1.0), https://opengameart.org/content/universal-animation-library,
converted to Human Generator clip JSON by HG's own `scripts/convert_animation_library.py` (unchanged), run through
`runpod/hg_anim_convert.py` (glTF import at 30 fps, `_Rig` suffix stripped from action names, NLA tracks cleared).
The glb rig is the Rigify `DEF-` rig the converter expects; its rest pose equals its A_TPose clip (0.0 deg on arms and legs).

Apply to any HG human (HG add-on enabled, any content folder; an absolute path works as the preset):

    h.animation.set('/abs/path/assets/hg_anim/Sitting/HG_Sitting_Idle_Loop.json', context, finger_curl=0.8)
    h.animation.set(path, context, as_strip=True)   # chain clips on the "Human Generator" NLA track

Check: `runpod/hg_anim_check.py` (one Workbench frame). Evidence: `check_sitting_talking_f_old_caucasian.png`.
Left out (not useful for KW): Weapons, Magic, Swimming.
