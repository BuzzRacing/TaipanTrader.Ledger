"""Prompts for Powder's pick button (28 Nov 2026): her pictures built into the picked button of a sea fight.

Any woman can be painted: choose her under Subjects in the recipe. Powder's wording is written out here; everyone
else is described by persona_looks.py. The game's button still shows only Powder's pictures.

Two poses, pointing and thumbs up, each as a pair: the open-necked look (tagged NSFW, so family-friendly screens
never show it) and the buttoned-up clean one. The button fades the left side of the picture into itself, so every
prompt keeps her to the right with plain dark space on the left. Painted from Admin > Media Library > Recipes
(recipe_scenes.py).
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:      # a tool run from tools/ does not have the game folder on its path
    sys.path.append(_ROOT)
import persona_sheet  # noqa: E402

WHO = "bosun"

def head():
    """Who Powder is: her face from her Persona Sheet."""
    return persona_sheet.scene_who(WHO) + ", pirate bosun and master gunner, "


WEAR = {"nsfw": "voluptuous, tobacco-leather waistcoat laced over a low-cut cream linen shirt, oxblood sash, ",
        "clean": "tobacco-leather waistcoat buttoned over a cream linen shirt with a high closed collar, fully dressed, "
                 "no cleavage, oxblood sash, "}
TAIL = (", wide horizontal frame, tight close-up cropped at the chest, her head fills more than half the picture height, "
        "she is placed right of centre with face and hand both large, the left edge is plain dark smoky background, warm gun-flash rim light, "
        "romanticized 1860 China Seas photograph, sharp focus, five natural fingers")
POSES = {
    "point": [
        "pointing her index finger sideways toward the left edge of the picture, arm bent in front of her chest, "
        "a knowing grin and raised eyebrow, looking at the viewer as if to say pick this one",
        "leaning in and pointing firmly to the left with one finger, a confident half smile, eyes on the viewer",
        "glancing over her shoulder at the viewer while pointing left with her index finger, a sly wink",
    ],
    "thumbs": [
        "giving a clear thumbs up with one hand held beside her face, thumb straight up, a broad delighted wink and grin",
        "holding a firm thumbs up close to her shoulder, laughing with her eyes bright",
        "holding a thumbs up beside her cheek on the left of the picture, a cool satisfied smirk, one eyebrow raised",
    ],
}
LABELS = {"point": "Pick button, pointing", "thumbs": "Pick button, thumbs up"}
# Everyone else: the same two looks, around her own outer garment, and lantern light instead of Powder's gun flash.
OTHER_WEAR = {"nsfw": "voluptuous, wearing {}, open over a low-cut laced corset, ",
              "clean": "wearing {}, buttoned up over a high closed collar, fully dressed, no cleavage, "}


def prompts(pose, version, look=None):
    """One prompt per pose variation; version is "nsfw" or "clean". look is persona_looks.look() for anyone but
    Powder."""
    if look is None:
        return [head() + WEAR[version] + action + TAIL for action in POSES[pose]]
    who = look[0] + ", " + OTHER_WEAR[version].format(look[1])
    return [who + action + TAIL.replace("gun-flash", "lantern") for action in POSES[pose]]
