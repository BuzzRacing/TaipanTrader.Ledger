"""The Mayor's Dilemma (29 Nov 2026; design/mayor-dilemmas.md). It replaced the routine yearly and short commissions.

Rarely, while the house is at home and the month has no other story, the Mayor puts ONE screen in front of the Captain
(web/mayor-commission.js): one cargo, two buyers in two other ports, one deadline (the library is mayor_dilemmas.py).
The Captain answers there and then:
  "a" or "b"  takes that side: an ordinary delivery job (p["contracts"], slot "dilemma"); the passed-over side
              loses standing at once
  "decline"   she takes revenge one to two months later: ONE card drawn from the back-stab deck (CARDS), told on
              the same screen
No game time.

State on the house:
  p["mayor_commission"]      = the dilemma on screen until answered
  p["mayor_commission_turn"] = the month of the last one
  p["dilemma_seen"]          = the keys already shown, so none repeats before all have had a turn
  p["revenge_due"]           = the month a declined Captain is back-stabbed
  p["mayor_revenge"]         = the blow on screen until acknowledged
  p["gouge"]                 = {port, mult, turn}: this visit the market there charges this house many times the price
  p["shakedown"]             = {mult, least, turn}: the next sailing bill is multiplied, adding at least `least`
  p["tipped"]                = True: the pirates know the next voyage
  p["yard_gouge"]            = {mult, until}: repairs cost many times the price up to that month
Action: {"type": "mayor_commission_ack", "op": "a" | "b" | "decline" | "ok"}.
"""

import math
import random

import jail
import robbery
from mayor_dilemmas import BY_KEY, DILEMMAS

CARDS = ("standing", "robbery", "seizure", "gouge", "jail", "fire", "loan", "shakedown", "pirates", "protection",
         "shipyard", "guns")


def E():
    import engine
    return engine


def rules():
    got = E().R.get("contracts")
    return got if isinstance(got, dict) and got.get("enabled", True) else None


def _dice(g, p, what):
    return random.Random("{}:{}:{}:{}".format(what, g.s.get("seed"), p["id"], g.s["turn"]))


def _perks(g, p):
    c = rules()
    pool = [k for k, months in (("tax_holiday", "perk_tax_months"), ("protection", "perk_protect_months"))
            if int(c.get(months, 0)) > 0]
    if c.get("perk_share", True) and E().R["estates"].get("shares_enabled", True) and g.shares_earned(p) < g.share_cap():
        pool.append("share")
    return pool


def build(g, p, d, rng):
    """Dilemma d fitted to this house now, or None if it cannot be done (cargo, silver, ports or time)."""
    e, c = E(), rules()
    good, home = d["good"], e.home_of(p)
    if good not in e.table_of(p):
        return None
    worth, normal = float(g.worth(p)), float(e.normal_price(good))
    want = max(int(c["min_qty"]), int(g.capacity(p) * float(c["hold_share"]) // 10) * 10)
    qty = min(want, int(float(c["cost_cap"]) * max(0.0, worth) / normal // 10) * 10)
    if qty < int(c["min_qty"]) or max(0, qty - int(p["cargo"].get(good, 0))) * normal > p["cash"] + p["bank"]:
        return None
    ports = [k for k in e.PORTS if k != home and e.sold_here(k, good) and good not in g.banned(k)]
    if len(ports) < 2:
        return None
    chosen = {}
    for key in ("a", "b"):
        spec = d[key]
        free = [k for k in ports if k not in chosen.values()]
        if spec.get("near"):
            chosen[key] = min(free, key=lambda k: e.distance(home, k))
        elif spec.get("far"):
            chosen[key] = max(free, key=lambda k: e.distance(home, k))
        else:
            chosen[key] = rng.choice(free)
    turn, last, sides = int(g.s["turn"]), g._last_month(), {}
    for key in ("a", "b"):
        spec, port = d[key], chosen[key]
        other = chosen["b" if key == "a" else "a"]
        due = turn + max(2, int(c["months"]) + int(spec.get("months", 0))) - 1
        if last is not None and due > last:
            return None
        perk = spec.get("perk")
        if perk:
            pool = _perks(g, p)
            if perk == "any" or perk not in pool:
                perk = rng.choice(pool) if pool else None
        snubs = []
        for who, where in (("other", other), ("home", home)):
            points = int(round(float(spec["snub"][who]) * float(c["snub_rep"])))
            if points > 0:
                snubs.append({"port": where, "points": points})
        side = {"port": port, "due": due, "fee": max(100, int(round(float(c[spec["prize"] + "_prize"]) * worth, -2))),
                "rep": spec["home"], "rep_there": spec["there"], "snubs": snubs, "permit": bool(spec.get("permit"))}
        if perk:
            side["perk"] = perk
            if perk != "share":
                side["perk_months"] = int(spec.get("perk_months") or c[
                    "perk_tax_months" if perk == "tax_holiday" else "perk_protect_months"])
        sides[key] = side
    return {"dilemma": d["key"], "good": good, "qty": qty, "sides": sides}


def _shortage(g, d, note):
    """Side A's port runs short of the cargo, on the same market shock the monthly news uses."""
    e = E()
    mult = float(d.get("shortage") or 0)
    if mult <= 1:
        return
    s, side, good = g.s, note["sides"]["a"], note["good"]
    port = side["port"]
    s["shocks"] = [sh for sh in s["shocks"] if (sh["port"], sh["good"]) != (port, good)]
    s["shocks"].append({"port": port, "good": good, "mult": mult, "turns": side["due"] - int(s["turn"]) + 1})
    s["prices"][port][good] *= mult ** 0.7
    if not e.R["events"].get("stack_booms", False):
        s["prices"][port][good] = g._clamp(port, good, s["prices"][port][good])


def open_dilemma(g, p, key):
    """Put dilemma `key` on screen if it can be built for this house. Returns it or None."""
    e = E()
    got = build(g, p, BY_KEY[key], _dice(g, p, "dilemma:" + key))
    if not got:
        return None
    turn = int(g.s["turn"])
    serial = int(p.get("mayor_commission_serial", 0)) + 1
    p["mayor_commission_serial"], p["mayor_commission_turn"] = serial, turn
    note = dict(got, id=serial, turn=turn, port=p["port"], line="l.mayor_commission." + key)
    p["mayor_commission"] = note
    p.setdefault("dilemma_seen", []).append(key)
    _shortage(g, BY_KEY[key], note)
    g._ev("players", "mayor_commission", "Mayor's Dilemma \"{}\": the Mayor of {} put {} {} to {}: {} or {}".format(
        key, e.PORTS[p["port"]]["name"], note["qty"], e.GOODS[note["good"]]["name"], p["name"],
        *("{} for {}".format(e.PORTS[s["port"]]["name"], e.money(s["fee"])) for s in note["sides"].values())),
        p, dilemma=note)
    return note


def settle(g, p):
    """The month is done: time for a dilemma? Returns it or None."""
    c = rules()
    if c is None or p.get("mayor_commission") or p.get("revenge_due") is not None:
        return None
    e, turn = E(), int(g.s["turn"])
    if p["port"] != e.home_of(p) or turn < int(c["first_turn"]) \
            or turn - int(p.get("mayor_commission_turn", -10**6)) < int(c["gap"]):
        return None
    if any(k["slot"] == "dilemma" for k in p.get("contracts") or []) or robbery.other_story(g, p):
        return None
    rng = _dice(g, p, "dilemma_deck")
    seen = p.get("dilemma_seen") or []
    fresh = [d["key"] for d in DILEMMAS if d["key"] not in seen]
    if not fresh:
        p["dilemma_seen"] = seen = []
        fresh = [d["key"] for d in DILEMMAS]
    rng.shuffle(fresh)
    again = [k for k in seen if k in BY_KEY]
    rng.shuffle(again)
    for key in fresh + again:
        note = open_dilemma(g, p, key)
        if note:
            return note
    return None


def act_ack(g, p, a):
    """The Captain's answer to what is on screen."""
    e = E()
    op = a.get("op")
    if op == "ok":
        p.pop("mayor_revenge", None)
        return e.tx("m.revenge_ack")
    note = p.get("mayor_commission")
    if not note or op not in ("a", "b", "decline"):
        raise e.GameError(e.tx("e.dilemma_gone"))
    if p.get("ready"):
        raise e.GameError(e.tx("e.mayor_commission_ready"))
    p.pop("mayor_commission")
    c, turn = rules(), int(g.s["turn"])
    if op == "decline":
        if c and c.get("revenge", True):
            lo, hi = sorted((max(1, int(c["revenge_min"])), max(1, int(c["revenge_max"]))))
            p["revenge_due"] = turn + _dice(g, p, "revenge_when").randint(lo, hi)
        g._ev("players", "contract_declined", "{} declined the Mayor's Dilemma \"{}\"".format(p["name"], note["dilemma"]),
              p, dilemma=note["dilemma"])
        return e.tx("m.dilemma_declined")
    side = note["sides"][op]
    g.s["contract_seq"] = int(g.s.get("contract_seq", 0)) + 1
    job = {k: v for k, v in side.items() if k != "snubs"}
    job.update(id=g.s["contract_seq"], slot="dilemma", kind="delivery", dilemma=note["dilemma"], side=op,
               good=note["good"], qty=note["qty"], got=0, taken=turn)
    p.setdefault("contracts", []).append(job)
    for snub in side["snubs"]:
        if g.standing_on():
            g._standing(p, snub["port"], -float(snub["points"]), "snubbed", roll=False)
        else:
            g._gain_rep(p, snub["port"], -float(snub["points"]))
    g._ev("players", "contract_taken", "{} took side {} of the Mayor's Dilemma \"{}\" ({}), due {}".format(
        p["name"], op.upper(), note["dilemma"], g._contract_text(job), e.date_label(job["due"])), p, contract=job)
    return e.tx(g._trade_say(p, "m.contract_taken"), what=g._contract_text(job), due=e.date_label(job["due"]),
                fee=e.money(job["fee"]))


# ------------------------------------------------------------ the back-stab deck --
def _can(g, p, card):
    if card == "standing":
        return float(p["rep"].get(E().home_of(p), 0.0)) > 0
    if card == "robbery":
        return p["cash"] + p["bank"] >= 100
    if card == "seizure":
        return sum(p["cargo"].values()) > 0
    if card == "jail":
        return jail.on()
    if card == "fire":
        return bool(_stores(p))
    if card == "loan":
        return min(p["debt"] * float(rules()["loan_share"]), p["cash"] + p["bank"]) >= 100
    if card == "protection":
        return p["protect"] > 0
    if card == "shipyard":
        return any(sh["hull"] < E().SHIPS[sh["type"]]["hull"] for sh in p["ships"])
    if card == "guns":
        return any(sh["guns"] or sh.get("cannons", 0) for sh in p["ships"])
    return True


def _stores(p):
    """The warehouses with cargo in them: [(port, goods), ...], the home one and every depot."""
    e = E()
    stores = [(e.home_of(p), p["wh"])] + [(k, d.get("goods", {})) for k, d in sorted(e.depots_of(p).items())]
    return [(port, goods) for port, goods in stores if port in e.PORTS and sum(goods.values()) > 0]


def _pay(p, amount):
    """Take silver from the purse, then the bank."""
    from_cash = min(int(p["cash"]), amount)
    p["cash"] -= from_cash
    p["bank"] = max(0.0, p["bank"] - (amount - from_cash))


def _blow(g, p, card, rng, news):
    """Strike with one card. Returns the words' fill-ins for the screen and the log."""
    e, c = E(), rules()
    if card == "standing":
        home, points = e.home_of(p), float(c["revenge_standing"])
        if g.standing_on():
            g._standing(p, home, -points, "revenge", roll=False)
        else:
            g._gain_rep(p, home, -points)
        return {"points": int(round(points)), "home": e.PORTS[home]["name"]}
    if card == "robbery":
        share = rng.uniform(*sorted((float(c["rob_min"]), float(c["rob_max"]))))
        lost = int((p["cash"] + p["bank"]) * share)
        _pay(p, lost)
        g._book(p, "robbed", -lost)
        return {"lost": e.money(lost)}
    if card == "seizure":
        taken = {k: min(q, int(math.ceil(q * float(c["seize_share"])))) for k, q in sorted(p["cargo"].items()) if q > 0}
        taken = {k: q for k, q in taken.items() if q > 0}
        g._book(p, "seized", -g._cost_of(p, taken))
        for k, q in taken.items():
            p["cargo"][k] -= q
            if not p["cargo"][k]:
                del p["cargo"][k]
        return {"goods": g._goods_text(taken)}
    if card == "gouge":
        mult = float(c["gouge_mult"])
        p["gouge"] = {"port": p["port"], "mult": mult, "turn": int(g.s["turn"])}
        p.pop("lot", None)
        return {"mult": "{:g}".format(mult), "port": e.PORTS[p["port"]]["name"]}
    if card == "fire":
        port, goods = max(_stores(p), key=lambda s: g._cost_of(p, s[1]))       # the dearest stock burns
        burnt = {k: min(q, int(math.ceil(q * float(c["fire_share"])))) for k, q in sorted(goods.items()) if q > 0}
        burnt = {k: q for k, q in burnt.items() if q > 0}
        g._book(p, "wh_robbed", -g._cost_of(p, burnt))
        for k, q in burnt.items():
            goods[k] -= q
            if not goods[k]:
                del goods[k]
        return {"goods": g._goods_text(burnt), "port": e.PORTS[port]["name"]}
    if card == "loan":
        paid = int(min(p["debt"] * float(c["loan_share"]), p["cash"] + p["bank"]))
        _pay(p, paid)
        p["debt"] = max(0.0, p["debt"] - paid)
        return {"paid": e.money(paid)}
    if card == "shakedown":
        # The least it adds is fixed now, so spending the silver before sailing doesn't shrink it.
        least = int(math.ceil(max(0.0, float(g.worth(p))) * float(c["dues_worth"])))
        p["shakedown"] = {"mult": float(c["dues_mult"]), "least": least, "turn": int(g.s["turn"])}
        return {"mult": "{:g}".format(float(c["dues_mult"])), "least": e.money(least)}
    if card == "pirates":
        p["tipped"] = True
        return {}
    if card == "protection":
        p["protect"] = 0
        return {}
    if card == "shipyard":
        months = max(1, int(c["yard_months"]))
        p["yard_gouge"] = {"mult": float(c["yard_mult"]), "until": int(g.s["turn"]) + months - 1}
        return {"mult": "{:g}".format(float(c["yard_mult"])), "months": months, "s": "" if months == 1 else "s"}
    if card == "guns":
        took = {}
        for kind in ("guns", "cannons"):
            total = sum(sh.get(kind, 0) for sh in p["ships"])
            took[kind] = int(math.ceil(total * float(c["guns_share"])))
            for _ in range(took[kind]):                          # from the best armed ship, one at a time
                sh = max(p["ships"], key=lambda s: s.get(kind, 0))
                sh[kind] -= 1
        return {"guns": took["guns"], "cannons": took["cannons"]}
    months = max(1, int(c["jail_months"]))
    jail.lock_up(g, p, months, "mayor", news, p["port"])
    g._settle_customs(p)
    return {"months": months, "s": "" if months == 1 else "s", "port": e.PORTS[p["port"]]["name"]}


def strike(g, p, news, card=None):
    """The month is done: end last month's gouging, and if a declined Captain's time has come, deal one card.
    card: force that one (the Scene Theatre). Returns the notice or None."""
    e, turn = E(), int(g.s["turn"])
    for key in ("gouge", "shakedown"):                     # one visit's price, one sailing bill
        if p.get(key) and turn > int(p[key]["turn"]):
            p.pop(key)
    if p.get("yard_gouge") and turn > int(p["yard_gouge"]["until"]):
        p.pop("yard_gouge")
    c = rules()
    due = p.get("revenge_due")
    if c is None or (card is None and (due is None or turn < int(due) or jail.jailed(p) or jail.pending(p))):
        return None
    rng = _dice(g, p, "revenge")
    if card is None:
        deck = [k for k in CARDS if float(c.get("w_" + k, 0)) > 0 and _can(g, p, k)]
        if not deck:
            p.pop("revenge_due", None)
            return None
        card = rng.choices(deck, weights=[float(c["w_" + k]) for k in deck])[0]
    p.pop("revenge_due", None)
    words = _blow(g, p, card, rng, news)
    serial = int(p.get("mayor_commission_serial", 0)) + 1
    p["mayor_commission_serial"] = serial
    notice = {"id": serial, "turn": turn, "port": e.home_of(p), "card": card, "words": words,
              "line": "l.mayor_commission.revenge_" + card}
    if card != "jail":                       # the jail's own story tells that one
        p["mayor_revenge"] = notice
    p["log"].append(e.tx("l.revenge." + card, **words))
    g._ev("players", "mayor_revenge", "The Mayor's revenge on {}: {} ({})".format(
        p["name"], card, ", ".join("{} {}".format(k, v) for k, v in words.items() if k != "s")), p, card=card, words=words)
    return notice


def gouge(p, port):
    """How many times the market's price this house pays here this visit (1 when nobody is leaning on it)."""
    got = p.get("gouge")
    return float(got["mult"]) if got and got["port"] == port else 1.0


def yard_gouge(p, turn):
    """How many times the shipyards' price this house pays for repairs this month."""
    got = p.get("yard_gouge")
    return float(got["mult"]) if got and turn <= int(got["until"]) else 1.0


def permitted(p, port, good):
    """Customs leave this cargo alone: a job in hand carries the port's licence for it."""
    return any(k.get("permit") and k["port"] == port and k["good"] == good for k in p.get("contracts") or [])


# ------------------------------------------------------------ the screen --
def view(g, p):
    """What is on screen: the dilemma, or the blow that followed a refusal; None for neither."""
    e = E()
    notice = p.get("mayor_revenge")
    if notice:
        return dict(notice, say=e.tx(notice["line"]), what=e.tx("md.revenge." + notice["card"], **notice["words"]))
    note = p.get("mayor_commission")
    if not note:
        return None
    good = note["good"]
    sides = {}
    for key, side in note["sides"].items():
        price = float(g.s["prices"][side["port"]].get(good) or e.normal_price(good))
        perk = side.get("perk")
        sides[key] = dict(
            side, due_date=e.date_label(side["due"]), months=max(0, side["due"] - int(g.s["turn"]) + 1),
            times=int(round(side["fee"] / max(1.0, note["qty"] * price))),
            perk_text=e.tx("contract.perk." + perk, months=side.get("perk_months", 0)) if perk else "",
            buy=g._job_buy(p, {"kind": "delivery", "good": good, "qty": note["qty"], "port": side["port"]}))
    c = rules() or {}
    return dict(note, sides=sides, say=e.tx(note["line"]), revenge=bool(c.get("revenge", True)))
