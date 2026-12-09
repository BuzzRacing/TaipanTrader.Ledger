"""Perishable cargo rots (rot.py, 20 Nov 2026).

Cargo on the perishable list (rules.jail.perishables: rice, tea, spices by default; shared with the jail)
that stays aboard too long rots. Decisions, all 20 Nov 2026:
  * Each perishable good aboard has ONE average age in months, p["age"][good]. New units come aboard at
    age 0 and blend the average down (add(), the way p["basis"] blends the price paid). Selling leaves the
    average alone; the entry is dropped when the good is gone from the hold.
  * Every month's end the age goes up by one. Once it is past the grace period (rules.rot.grace_months,
    3) a random share of that good, rules.rot.min..max (5-15%), rots and is written off at cost.
  * Only the hold ages. Warehouses and depots are safe storage.
  * While a captain is in jail the jail's own spoilage is the only hit (jail.month). The age still
    advances, and the month the captain walks out is skipped too, so there is never a double hit.
  * The player screen gets each perishable's age and the grace period (view()) so a loss is never a surprise.
Own dice (seeded from game, month and house), so ordinary games' dice are left as they were.
"""
import random

import jail

DEFAULTS = {
    "enabled": True,
    "grace_months": 3,       # safe for this many month-ends aboard; it rots from the next one
    "min": 0.05, "max": 0.15,    # then this share of the good rots each month
    # The buy preview on the Market tab (28 Nov 2026): what a lot is likely to lose before it can be sold.
    "preview": True,
    "warn_at": 0.12,             # this share likely to rot turns the row orange
    "hot_at": 0.30,              # this share (or a loss) turns it red
    "confirm": True,             # a red buy asks first, with the First Mate's picture
}
# Cargo keys with pictures and lines of their own; anything else uses the general ones. Maijiuana is porcelain
# in the older cargo table.
PRODUCTS = ("marijuana", "rice", "tea", "spices")
ALIASES = {"porcelain": "marijuana"}
LINE_BANK = "m.rot_warn"


def E():
    import engine
    return engine


def rules():
    out = dict(DEFAULTS)
    got = E().R.get("rot")
    if isinstance(got, dict):
        out.update({k: v for k, v in got.items() if k in DEFAULTS})
    return out


def on():
    return bool(rules()["enabled"])


def perishables():
    """The shared list (Admin > Perishable cargo), real cargoes only, in a steady order."""
    goods = E().GOODS
    seen = []
    for x in jail.rules().get("perishables") or ():
        if x in goods and x not in seen:
            seen.append(x)
    return seen


def _ages(p):
    a = p.get("age")
    if not isinstance(a, dict):
        a = p["age"] = {}
    return a


def age_of(p, good):
    a = p.get("age")
    return float(a.get(good, 0.0)) if isinstance(a, dict) else 0.0


def add(p, good, qty):
    """qty fresh units are about to come aboard: blend the average age down. Call BEFORE the hold count
    changes. Goods that are not perishable, or a switched-off rule, change nothing."""
    qty = int(qty)
    if qty <= 0 or not on() or good not in perishables():
        return
    a = _ages(p)
    have = max(0, int(p["cargo"].get(good, 0)))
    a[good] = float(a.get(good, 0.0)) * have / float(have + qty) if have > 0 else 0.0


def month(g, p, news=None, skip=False):
    """Month end for one House. The age always advances; the rot is skipped while skip is True (jailed).
    Returns {good: units rotted}."""
    per = perishables()
    a = _ages(p)
    for k in list(a):
        if k not in per or int(p["cargo"].get(k, 0)) <= 0:
            del a[k]                      # gone from the hold (or no longer perishable): the clock stops
    if not on():
        return {}
    for k in per:
        if int(p["cargo"].get(k, 0)) > 0:
            a[k] = float(a.get(k, 0.0)) + 1.0
    if skip:
        return {}
    r = rules()
    grace = max(0, int(r["grace_months"]))
    lo, hi = float(r["min"]), float(r["max"])
    own = random.Random("{}:{}:{}:rot".format(g.s.get("game_id", ""), g.s.get("turn", 0), p.get("id", "")))
    lost = {}
    for k in per:
        q = int(p["cargo"].get(k, 0))
        if q <= 0 or a.get(k, 0.0) <= grace:
            continue
        lose = q * own.uniform(min(lo, hi), max(lo, hi))
        lose = int(lose) + (1 if own.random() < lose - int(lose) else 0)
        lose = min(q, lose)
        if lose > 0:
            lost[k] = lose
    if lost:
        e = E()
        g._book(p, "rot", -g._cost_of(p, lost))
        for k, q in lost.items():
            p["cargo"][k] -= q
            if p["cargo"][k] <= 0:
                del p["cargo"][k]
                a.pop(k, None)
        p["log"].append(e.tx("l.rot", goods=g._goods_text(lost)))
        g._ev("rot", "rot", "{}: {} rotted in the hold (aged {})".format(
            p["name"], g._goods_text(lost),
            ", ".join("{} {:.1f} months".format(k, float(a.get(k, grace + 1))) for k in sorted(lost))), p, lost=lost)
    return lost


def forecast(have, age, buy, rate, grace, share, limit=120):
    """A lot of have units (average age) plus buy fresh ones, sold at rate units a month from the next landing:
    the same ageing and blending as add() and month(), with an even share of the lot rotting each month past the
    grace period. Returns {"lost", "sold": [units sold each month]}. web/market-trade.js rotForecast is the
    same sum (tests/rot_preview_test.py holds them together)."""
    left = float(have + buy)
    if left <= 0 or rate <= 0:
        return {"lost": 0.0, "sold": []}
    age = float(age) * have / left
    lost, sold = 0.0, []
    while left > 0.5 and len(sold) < limit:
        age += 1.0                                  # the month-end comes before the landing
        if age > grace:
            gone = left * share
            left -= gone
            lost += gone
        cut = min(float(rate), left)
        left -= cut
        sold.append(cut)
    return {"lost": lost, "sold": sold}


def product(good):
    good = ALIASES.get(good, good)
    return good if good in PRODUCTS else ""


def warning_line(g, p, good):
    """The First Mate's line for this cargo this month: her cargo's own bank and the general one, in turn,
    so none comes round again until all have been heard. The same all month, and no dice are used."""
    e = E()
    banks = ([LINE_BANK + "." + product(good)] if product(good) else []) + [LINE_BANK]
    keys = ["{}.{}".format(b, i) for b in banks for i in g._bank(b)]
    if not keys:
        return ""
    start = random.Random("{}:{}:{}:rotline".format(g.s.get("game_id", ""), p.get("id", ""), good)).randrange(len(keys))
    return e.tx(keys[(start + int(g.s.get("turn", 0))) % len(keys)], good=e.GOODS[good]["name"])


def dealers(g, good):
    """{port: silver} the dealers of each port carry for this cargo in an ordinary month (booms left out, so
    nothing a captain could not know). The preview turns it into units a month."""
    e = E()
    m = e.R["market"]
    depths = float(m.get("purse_depths", 0.75) or 0.75)
    return {k: int(depths * e.GOODS[good]["depth"] * e.GOODS[good]["base"] * v["mods"].get(good, 1.0)
                   * float(v.get("purse", 1.0) or 1.0) * e.mult("purse"))
            for k, v in e.PORTS.items() if good in e.goods_of(k)}


def view(g, p):
    """What the player screen shows: the grace period, the age (months) of each perishable aboard, and what the
    Market tab's buy preview needs for the perishables sold here or aboard."""
    if not on():
        return {"on": False}
    a = p.get("age") if isinstance(p.get("age"), dict) else {}
    out = {}
    for k in perishables():
        if int(p["cargo"].get(k, 0)) > 0:
            out[k] = round(float(a.get(k, 0.0)), 1)
    r = rules()
    got = {"on": True, "grace": int(r["grace_months"]), "age": out, "preview": bool(r["preview"]),
           "confirm": bool(r["confirm"]), "min": float(r["min"]), "max": float(r["max"]),
           "warn_at": float(r["warn_at"]), "hot_at": float(r["hot_at"]), "goods": {}}
    here = E().goods_of(p["port"])
    for k in perishables():
        if k in here or k in out:
            got["goods"][k] = {"product": product(k), "dealers": dealers(g, k),
                               "line": warning_line(g, p, k) if k in here else ""}
    return got
