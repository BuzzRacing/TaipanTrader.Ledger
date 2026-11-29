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
    who="{adult} " + "{} (age {}), {}".format(s["heritage"], s["age"], s["home"]),
    sultry=s["sultry"], sultry_v1=s["sultry_plain"] or s["sultry"], boudoir=s["boudoir"], topless=s["topless"],
    nude=s["nude"], clean=s["clean"], light=s["light"], pose=s["pose"], motion=s["motion"]))
MASTER = _Sheets(lambda s: s["wide"])


def _who(look, tier, identity=None):
    """Her identity line. In the clean tier a body-emphasis phrase is softened so a modest costume stays modest.
    identity is her identity as edited in Cast & Voices (see identity_from_prompt); without it the sheet's own is used."""
    return ps.soften(identity or look["who"].format(adult=ADULT), tier)


def identity_from_prompt(key, saved):
    """Her identity as written in her Cast & Voices portrait prompt (25 Nov 2026: the Cast card is the one place a
    persona is edited). The saved prompt is her default look: "An <identity>, <topless costume>, <light><tail>".
    Everything between the leading "An " and her costume is her identity, so editing her face, age, origin or
    setting on the Cast card carries into every look (nude, clean, boudoir, master shots). Returns None, and the
    sheet's own identity is used, when the prompt has been rewritten beyond recognition (no costume boundary found,
    or the adult anchor and age are missing), so a look can never lose its adult anchor."""
    text = str(saved or "").strip()
    if key not in LOOKS or not text.startswith("An "):
        return None
    cut = text.find(", " + LOOKS[key]["topless"])
    if cut < 0:
        cut = text.find(", completely topless")
    if cut < 0:
        return None
    ident = text[3:cut].strip()
    if len(ident) < 40 or ADULT not in ident or "(age " not in ident:
        return None
    return ident


def build(key, tier="boudoir", mood=None, saved=None):
    """A full 3:4 prompt for one persona. mood is a key of SPICE_MOODS or your own words for her expression.
    saved is her Cast & Voices portrait prompt; her identity is taken from it (identity_from_prompt)."""
    return ps.compose(key, tier, "portrait", mood, identity_from_prompt(key, saved) if saved else None)


def build_master(key, tier="boudoir", mood=None, saved=None):
    """A wide 16:9 wallpaper master shot of one persona: her look + her own epic scene."""
    return ps.compose(key, tier, "wide", mood, identity_from_prompt(key, saved) if saved else None)


def motion(key):
    """The Wan 2.2 movement line for her picture (movement only; the look comes from the picture)."""
    return ps.SHEETS[key]["motion"]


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
