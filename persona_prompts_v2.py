"""Taipan Trader persona prompts. Since the Crimson Ledger merge of 29 Nov 2026 this only reads the Persona Sheets
(persona_sheet.py).

The look is written in persona_sheet.SHEETS and nowhere else; edit it there. Taipan Trader is family-friendly only,
so every look name (sultry, boudoir, topless, nude, clean) gives the dressed look. This module keeps the names the
picture tools already use (build, build_master, LOOKS, MASTER, TAIL ...) and passes everything to
persona_sheet.compose().

Usage (dry run, prints every prompt with its word count):
    python persona_prompts_v2.py
    python persona_prompts_v2.py --who bookkeeper,officer_batavia
    python persona_prompts_v2.py --master            (wide 16:9 wallpaper master shots)
In code:
    import persona_prompts_v2 as pp
    pp.build("bookkeeper", "clean", mood="smile")    # a full prompt string
    pp.motion("bookkeeper")                          # the Wan 2.2 movement line
"""
import argparse
from collections.abc import Mapping
import re
import sys

import persona_sheet as ps

ADULT = ps.ADULT
ALL_TIERS = ps.LOOKS + ps.OLD_LOOKS
TIERS = ALL_TIERS
TAIL = ps.STYLE["portrait"]
MASTER_TAIL = ps.STYLE["wide"]
_TAIL = TAIL["clean"]
_MASTER_TAIL = MASTER_TAIL["clean"]
SPICE_MOODS = ps.MOODS


class _Sheets(Mapping):
    """The sheets in force, read live (an edit saved in Admin shows at once), in the shape the picture tools read."""

    def __init__(self, shape):
        self._shape = shape

    def __getitem__(self, key):
        if not ps.has_home(key):
            raise KeyError(key)
        return self._shape(ps.SHEETS[key])

    def __iter__(self):
        return (k for k in ps.SHEETS if ps.has_home(k))

    def __len__(self):
        return sum(1 for _ in self)


# who is the identity with the adult anchor still to fill in. Every wardrobe name holds the clean wording.
LOOKS = _Sheets(lambda s: dict(
    who="{adult} " + "{} (age {}), {}".format(s["heritage"], s["age"], ", ".join(filter(None, (s["home"], s.get("expression"))))),
    sultry=s["clean"], sultry_v1=s["clean"], boudoir=s["clean"], topless=s["clean"],
    nude=s["clean"], clean=s["clean"], light=s["light"], pose=s.get("pose", ""), motion=s["motion"]))
MASTER = _Sheets(lambda s: s["wide"])

_IDENTITY = re.compile(r"^" + re.escape(ADULT) + r" (.+?) \(age (\d+)\), (.+)$")


def _who(look, tier="clean"):
    """The identity line."""
    return ps.soften(look["who"].format(adult=ADULT), tier)


def _with_card(key, saved):
    """The sheet with the identity typed on an older Cast & Voices prompt ("An adult X (age N), home, clothes, ..."),
    when saved is such a prompt; else the sheet as it is."""
    sheet = ps.SHEETS[key]
    text = str(saved or "").strip()
    cut = text.find(", " + sheet["clean"]) if sheet.get("clean") else -1
    if not text.startswith("An ") or cut < 0:
        return key
    m = _IDENTITY.match(text[3:cut].strip())
    if not m:
        return key
    return dict(sheet, heritage=m.group(1), age=int(m.group(2)), home=m.group(3))


def build(key, tier="clean", mood=None, saved=None):
    """A full 3:4 prompt for one persona. mood is a key of SPICE_MOODS or your own words for the expression."""
    return ps.compose(_with_card(key, saved) if saved else key, tier, "portrait", mood)


def build_master(key, tier="clean", mood=None, saved=None):
    """A wide 16:9 wallpaper master shot of one persona: the look plus the persona's own epic scene."""
    return ps.compose(_with_card(key, saved) if saved else key, tier, "wide", mood)


def motion(key):
    """The Wan 2.2 movement line for the picture (movement only; the look comes from the picture)."""
    return ps.movement(key)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--who", default="")
    ap.add_argument("--mood", default="")
    ap.add_argument("--master", action="store_true", help="wide 16:9 wallpaper master shots instead of portraits")
    a = ap.parse_args()
    keys = [k for k in (a.who.split(",") if a.who else LOOKS) if k]
    for k in keys:
        p = (build_master if a.master else build)(k, "clean", a.mood or None)
        print("== {} [{} words]\n{}\n   motion: {}\n".format(k, len(p.split()), p, motion(k)))
    print("{} prompts".format(len(keys)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
