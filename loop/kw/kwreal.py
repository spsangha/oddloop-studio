"""KW_REAL: one switch for the 'real character' layer (30 Nov "Fix all").  Default OFF = every finished Short renders as before.

    KW_REAL=1 (or 'all')         everything below
    KW_REAL=face,body            a comma list of parts:
      face   real_face.py   skin pores / roughness zones / wet lips and lower lid, captured face playback (yawn, open laugh)
      body   real_body.py   real stand + seated poses, arm hang, posture, feet 1.13x, relaxed fingers, sit/stand locks
      bp3d   BodyParts3D anatomy (CC BY 4.0) where an episode has it, e.g. ep16's X-ray cards (kwjawcard_bp3d.py)
    KW_REAL_<PART>=0 turns one part off inside KW_REAL=1.
The cast itself (true-res maps, tee drape) comes with the cast tag (render_kw input cast=v1.3), not with this switch.
"""
import os
PARTS = ('face', 'body', 'bp3d')


def on(part):
    v = os.environ.get('KW_REAL', '').strip().lower()
    if not v or v in ('0', 'off', 'no'): return False
    if os.environ.get('KW_REAL_' + part.upper(), '') == '0': return False
    return v in ('1', 'all', 'on', 'yes') or part in [x.strip() for x in v.split(',')]


def active(): return [p for p in PARTS if on(p)]
