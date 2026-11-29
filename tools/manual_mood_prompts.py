"""The mood pictures that fill the Captain's Manual's mood slots, painted from Admin > Media Library > Recipes
(recipe "Manual mood pictures"). Since 28 Nov 2026 each prompt is put together from the woman's Persona Sheet
(persona_sheet.py): her clean look or her nude look, with the mood in place of nothing else. Editing her card
changes these."""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:      # a tool run from tools/ does not have the game folder on its path
    sys.path.append(_ROOT)
import persona_sheet  # noqa: E402

# The first pose is the one used on 28 Nov 2026; a repeat run moves on to the next.
POSES = [
    "a three-quarter view glancing back over one shoulder",
    "leaning a hip against a table, hands visible",
    "seated and leaning forward with her elbows on the table",
    "a closer framing on her face and shoulders",
    "standing tall, chin lifted, hands clasped in front",
    "caught turning toward the camera mid-step",
    "one hand on her hip, head tilted, a knowing look",
    "a low camera angle looking slightly up at her",
]

# (persona, mood): the mood slots the Manual has.
LOOKS = (("lender", "sly"), ("bookkeeper", "sly"), ("bookmaker", "sly"), ("bookmaker", "happy"), ("taxlady", "sly"),
         ("mayor", "happy"), ("mayor", "sly"), ("mayor", "angry"))

MOODS = ("sly", "happy", "angry")
TAG = "manual-moods"


def prompts(who, mood, version):
    """One prompt per pose for her mood picture; version is "clean" or "nsfw"."""
    base = persona_sheet.compose(who, "nude" if version == "nsfw" else "clean", mood=mood)
    return ["{}, {}".format(base, pose) for pose in POSES]
