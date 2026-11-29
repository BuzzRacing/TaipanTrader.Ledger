"""How each woman looks, for recipes that can paint anyone: Powder's pick poses and the rotten-cargo pictures.

Since 28 Nov 2026 her look is read from her Persona Sheet (persona_sheet.py, fields face and garment); edit it
there, then restart the game server. Each entry here is (who she is, what she wears). "wears" is an outer
garment, because the prompts open it for the NSFW version and button it for the clean one. Powder's pick poses
and Roxana's rot pictures keep their own hand-written wording in pick_pose_prompts.py and queue_rot_pictures.py.

A woman added in Admin who has no sheet is described from her saved portrait prompt.
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:      # a tool run from tools/ does not have the game folder on its path
    sys.path.append(_ROOT)
import persona_sheet  # noqa: E402

ADULT = "An unmistakably adult "
BARE = ("topless", "nude", "naked", "breast", "robe fallen", "pooled", "open ")


def look(who, portrait_prompt=""):
    """(who she is, what she wears), or None when nothing describes her as an adult."""
    if who in persona_sheet.SHEETS:
        return persona_sheet.portable(who)
    parts = [p.strip() for p in str(portrait_prompt or "").split(",")]
    if not parts[0].startswith(ADULT):
        return None
    hair = [p for p in parts[1:] if "hair" in p.lower() and not any(w in p.lower() for w in BARE)]
    return ", ".join([parts[0]] + hair[:2]), "an 1860 silk jacket"
