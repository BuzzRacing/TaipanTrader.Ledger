"""The library of Mayor's Dilemmas (29 Nov 2026; design/mayor-dilemmas.md). Data only: mayor_commission.py reads it.

One cargo, two buyers in two other ports, one deadline. Each side:
  prize   "kind" (rules.contracts.kind_prize), "silver" (silver_prize) or "high" (high_prize), shares of net worth
  perk    None, "share", "tax_holiday", "protection" or "any" (one of them, drawn when the dilemma appears)
  there   standing gained in that side's port when the job is done
  home    standing gained at home when the job is done
  snub    standing lost, the moment the side is chosen, as multiples of rules.contracts.snub_rep:
          "other" in the passed-over port, "home" in the Mayor's own
  permit  customs in that port leave this job's cargo alone
  near / far   the side's port is the closest / farthest that will do
  months  months added to (or taken from) the deadline for this side
shortage: side A's port is short of the cargo (its price is lifted this many times) while the dilemma runs.
The words are in mayor_commission_text.py under md.<key>.
"""


def side(prize, perk=None, there=0, home=0, other=0.0, snub_home=0.0, **more):
    return dict(more, prize=prize, perk=perk, there=there, home=home, snub={"other": other, "home": snub_home})


KIND = {"there": 25}                     # the side that does some good
FRIEND = side("silver", home=8, other=1.0)

DILEMMAS = [
    {"key": "famine", "good": "rice", "shortage": 2.5, "a": side("kind", "any", **KIND), "b": FRIEND},
    {"key": "fever", "good": "spices", "shortage": 2.0, "a": side("kind", "tax_holiday", **KIND), "b": FRIEND},
    {"key": "ashes", "good": "general", "shortage": 2.0, "a": side("kind", "share", **KIND), "b": FRIEND},
    {"key": "brides", "good": "silk", "a": side("kind", "share", there=15, other=1.0),
     "b": side("silver", home=8, other=1.0)},
    {"key": "garrison", "good": "tea", "shortage": 2.0, "a": side("kind", "protection", **KIND), "b": FRIEND},
    {"key": "guns", "good": "arms", "a": side("kind", "protection", **KIND), "b": side("silver", home=8, other=1.7)},
    {"key": "banquet", "good": "porcelain", "a": side("kind", "share", there=25, home=8),
     "b": side("silver", snub_home=1.0)},
    {"key": "bank", "good": "gold", "a": side("kind", "tax_holiday", perk_months=12, **KIND), "b": FRIEND},
    {"key": "festival", "good": "opium", "a": side("kind", "any", permit=True, **KIND), "b": side("high", home=8)},
    {"key": "typhoon", "good": "general", "a": side("kind", home=8, near=True),
     "b": side("silver", home=8, far=True, months=-1)},
]

BY_KEY = {d["key"]: d for d in DILEMMAS}
