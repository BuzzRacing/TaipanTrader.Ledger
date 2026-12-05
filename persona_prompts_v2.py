"""Crimson Ledger persona prompts, v2. Since 28 Nov 2026 this only reads the Persona Sheets (persona_sheet.py).

Her look is written in persona_sheet.SHEETS and nowhere else; edit it there. This module keeps the names the
picture tools already use (build, build_master, LOOKS, MASTER, TAIL ...) and passes everything to
persona_sheet.compose().

Usage (dry run, prints every prompt with its word count):
    python persona_prompts_v2.py
    python persona_prompts_v2.py --tier topless --who bookkeeper,officer_batavia
    python persona_prompts_v2.py --master --tier boudoir            (wide 16:9 wallpaper master shots)
In code:
    import persona_prompts_v2 as pp
    pp.build("bookkeeper", "boudoir", mood="ledger_sly")      # a full prompt string
    pp.motion("bookkeeper")                                   # the Wan 2.2 movement line
"""
import argparse
from collections.abc import Mapping
import sys

import persona_sheet as ps

ADULT = ps.ADULT
ALL_TIERS = ps.LOOKS
TAIL = ps.STYLE["portrait"]
MASTER_TAIL = ps.STYLE["wide"]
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


# who is her identity with the adult anchor still to fill in; sultry_v1 is her sultry costume without a pose.
LOOKS = _Sheets(lambda s: dict(
    who="{adult} " + "{} (age {}), {}".format(s["heritage"], s["age"], ", ".join(filter(None, (s["home"], s.get("expression"))))),
    sultry=s["sultry"], sultry_v1=s["sultry_plain"] or s["sultry"], boudoir=s["boudoir"], topless=s["topless"],
    nude=s["nude"], clean=s["clean"], light=s["light"], pose=s.get("pose", ""), motion=s["motion"]))
MASTER = _Sheets(lambda s: s["wide"])


def _who(look, tier):
    """Her identity line. In the clean tier a body-emphasis phrase is softened so a modest costume stays modest."""
    return ps.soften(look["who"].format(adult=ADULT), tier)


def build(key, tier="boudoir", mood=None):
    """A full 3:4 prompt for one persona. mood is a key of SPICE_MOODS or your own words for her expression."""
    return ps.compose(key, tier, "portrait", mood)


def build_master(key, tier="boudoir", mood=None):
    """A wide 16:9 wallpaper master shot of one persona: her look + her own epic scene."""
    return ps.compose(key, tier, "wide", mood)


def motion(key):
    """The Wan 2.2 movement line for her picture (movement only; the look comes from the picture)."""
    return ps.movement(key)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=ALL_TIERS, default="boudoir")
    ap.add_argument("--who", default="")
    ap.add_argument("--mood", default="")
    ap.add_argument("--master", action="store_true", help="wide 16:9 wallpaper master shots instead of portraits")
    a = ap.parse_args()
    keys = [k for k in (a.who.split(",") if a.who else LOOKS) if k]
    bad = 0
    for k in keys:
        p = (build_master if a.master else build)(k, a.tier, a.mood or None)
        ok = ADULT in p and "(age " in p
        bad += not ok
        print("== {} [{} words{}]\n{}\n   motion: {}\n".format(k, len(p.split()), "" if ok else ", MISSING ADULT ANCHOR", p, motion(k)))
    print("{} prompts, tier {}, {} missing the adult anchor".format(len(keys), a.tier, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
