"""The Voyage Chronicle's "voyage's end" pictures: one shared look for all 13 places, and every woman reading the
page instead of looking out of it. Used by Queue_Voyage_End_Pictures.bat and by the Media Gallery recipe
"Voyage Chronicle: voyage's end" (recipe_scenes.py), so both paint the same thing.

The look: the last evening of the voyage. One warm low light, oxblood, aged brass and lacquer black, a soft
memory-like finish, and something from the voyage in her hands. A woman on the left of the page faces right and a
woman on the right faces left (SIDES, which web/chronicle.js follows), in a tall 3:4 frame.

Default = 13 places x 2 looks (sultry + clean) = 26 pictures, tagged "chronicle", "voyage-end" and the place's
chronicle-* tag, role "portrait". Where a place has voyage-end pictures, the Chronicle shows those and leaves the
older chronicle ones aside. Nothing is replaced or deleted.

Usage (run on BIGBOX; the Pi trusts its Admin requests):
    python tools/queue_voyage_end_pictures.py --dry                        (print every prompt, queue nothing)
    python tools/queue_voyage_end_pictures.py                              (the lot)
    python tools/queue_voyage_end_pictures.py --places race,golden --count 3
Options: --places, --tiers, --count, --server, --dry, as tools/queue_chronicle_pictures.py.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.append(HERE)
import persona_prompts_v2 as pp  # noqa: E402
import queue_chronicle_pictures as base  # noqa: E402

TAG = "voyage-end"
# Which side of the page each place's woman stands on; web/chronicle.js SIDES must match
# (tests/chronicle_test.py checks it). The six fortune moments all stand on the right.
SIDES = {"breath": "left", "race": "right", "golden": "left", "night": "right", "guns": "left", "crown": "right",
         "close": "left", "beat_start": "right", "beat_debt_free": "right", "beat_night": "right",
         "beat_sale": "right", "beat_peak": "right", "beat_end": "right"}

SCENES = {
    "breath": "seated at the great cabin's chart table closing her crimson logbook, quill resting on the last page, "
              "a ship at anchor beyond the stern windows",
    "race": "standing beside her tall odds board with the chalk still in her fingers and the last line written, a "
            "wax-sealed betting slip in her other hand, shutters half open on the harbour",
    "golden": "holding one bright silver dollar up to the lamp above an open ledger, the last chest of silk beside "
              "her in the quiet godown",
    "night": "beside a rain-streaked window after the storm, a brass lamp at her shoulder and a worn sea chart "
             "spread under her hand",
    "guns": "sitting astride a cooling deck cannon on a quiet deck, the slow match burnt low, a powder-stained sea "
            "chart across her knee",
    "crown": "perched on a sealed crate in an emptying customs shed, pressing a red wax seal onto the last manifest",
    "close": "on the home wharf at last light with the harbour register open in her arms and a lantern just lit, "
             "ships riding at anchor behind her",
    "beat_start": "at her rosewood desk weighing a small first purse of silver in her palm beside an open ledger",
    "beat_debt_free": "at the brass teller's grille pressing a red wax seal onto a paid account",
    "beat_night": "alone in the great cabin by a single swinging lamp, writing a black entry in the crimson logbook, "
                  "rain on the stern windows",
    "beat_sale": "sliding the last bead across her abacus beside an open ledger while the sold chests go out into "
                 "the dusk",
    "beat_peak": "leaning on a balcony rail above the harbour with a coupe of champagne, a sea chart under her "
                 "elbow and the whole fleet glittering below",
    "beat_end": "holding the harbour-office door open onto a foggy lamplit quay, the register under her arm, "
                "watching a ship come home",
}
VIBE = ("the last evening of a long voyage, one low amber lamp against the dusk, a palette of deep oxblood, aged "
        "brass and lacquer black, soft glowing painterly finish like a fond memory")
# Anything in her usual wording that turns her eyes out of the picture.
OUTWARD = re.compile(r"\b(camera|viewer|gaze|eye contact|look|looking|glance|glancing|wink|you)\b", re.I)


def inward(text):
    """The wording without the clauses that have her looking at whoever is watching. Her identity and age stay."""
    return ", ".join(c for c in text.split(", ") if pp.ADULT in c or "(age " in c or not OUTWARD.search(c))


def gaze(side):
    to = "right" if side == "left" else "left"
    return ("placed a little {side} of centre and turned in three-quarter profile to face the {to} side of the "
            "picture, her eyes lowered towards the {to}, quietly reading a page just beyond the {to} edge of the "
            "frame").format(side=side, to=to)


def prompt_for(place, tier, saved=None):
    who = base.PLACES[place][0]
    look = pp.LOOKS[who]
    ident = pp.identity_from_prompt(who, saved) if saved else None
    costume = look["sultry_v1"] if tier == "sultry" else look[tier]
    parts = [("Vintage glamour photograph of an " if tier == "sultry" else "An ") + inward(pp._who(look, tier, ident)),
             gaze(SIDES[place]), SCENES[place], inward(costume), VIBE,
             "tall composition, her face in the upper third, the background soft and shadowed towards both side edges"]
    return (", ".join(parts) + inward(pp.TAIL[tier]))[:6000]


def tags_for(place):
    return ["chronicle", TAG, base.PLACES[place][1]]


def job_for(place, tier, count, saved=None):
    tags = tags_for(place) + [tier]
    return {"kind": "persona", "subject": base.PLACES[place][0], "roles": ["portrait"],
            "prompt": prompt_for(place, tier, saved), "aspect": "3:4", "count": count,
            "nsfw": "no" if tier == "clean" else "yes", "tags": ", ".join(tags)}


if __name__ == "__main__":
    sys.exit(base.main(job_for, "Queue the Voyage Chronicle's voyage's-end pictures on the live game."))
