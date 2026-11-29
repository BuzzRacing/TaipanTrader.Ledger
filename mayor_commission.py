"""Mayor's Commission Notification (27 Nov 2026, Anthony: "if the offer is excellent, I would like an event").

When one of the home Mayor's commissions on offer is excellent, it gets ONE screen (web/mayor-commission.js and
.css): her picture, one line aloud, the offer, and three answers. No game time. It started as a copy of the Robbery
Story's layout and has its own files, so either can change without touching the other. The one thing they share is the
rule of one story a month (robbery.other_story).

EXCELLENT: the fee is at least rules.contracts.notify_worth of the house's net worth and, for a cargo job, the house
can pay for what is still to buy (silver in hand and in the bank); or the perk is a free port share. At most one
notification every notify_gap months, and one per offer.

Shown only at home, in a month with no other story. The offer stands for months, so a busy month only puts it off.

State on the house:
  p["mayor_commission"]      = {id, turn, slot, offer, port, line} on screen until answered
  p["mayor_commission_turn"] = the month of the last notification
Action: {"type": "mayor_commission_ack", "op": "accept" | "decline" | "later"}.
"""

import robbery

BANK = "l.mayor_commission"            # her spoken lines, BANK.0, BANK.1, ... (mayor_commission_text.py)


def E():
    import engine
    return engine


def rules():
    got = E().R.get("contracts")
    return got if isinstance(got, dict) and got.get("enabled", True) and got.get("notify", True) else None


def _offer(p, slot, oid):
    o = (p.get("offers") or {}).get(slot)
    return o if o and o.get("id") == oid else None


def excellent(g, p, o):
    c = rules()
    if c is None:
        return False
    if o.get("perk") == "share":
        return True
    worth = max(1.0, float(g.worth(p)))
    if float(o.get("fee", 0)) < float(c.get("notify_worth", 0.08)) * worth:
        return False
    buy = g._job_buy(p, o)
    return buy is None or buy["cost"] <= p["cash"] + p["bank"]


def settle(g, p):
    """The month is done and the Mayor has made her offers: is one worth a notification? Returns it or None."""
    c = rules()
    old = p.get("mayor_commission")
    if old and not _offer(p, old.get("slot"), old.get("offer")):
        p.pop("mayor_commission", None)
    if c is None or p.get("mayor_commission"):
        return None
    e = E()
    turn = int(g.s["turn"])
    if p["port"] != e.home_of(p) or turn - int(p.get("mayor_commission_turn", -10**6)) < int(c.get("notify_gap", 6)):
        return None
    fine = [(slot, o) for slot, o in sorted((p.get("offers") or {}).items())
            if o and not o.get("called") and not g._met_already(p, o) and excellent(g, p, o)]
    if not fine or robbery.other_story(g, p):
        return None
    slot, o = max(fine, key=lambda x: float(x[1].get("fee", 0)))
    serial = int(p.get("mayor_commission_serial", 0)) + 1
    p["mayor_commission_serial"], p["mayor_commission_turn"], o["called"] = serial, turn, True
    note = {"id": serial, "turn": turn, "slot": slot, "offer": o["id"], "port": p["port"],
            "line": g._draw(p, BANK) or BANK + ".0"}
    p["mayor_commission"] = note
    g._ev("players", "mayor_commission", "Mayor's Commission Notification: the Mayor of {} to {} about a {} ({}), fee {}".format(
        e.PORTS[p["port"]]["name"], p["name"], slot, g._contract_text(o), e.money(o["fee"])), p, contract=o)
    return note


def act_ack(g, p, a):
    """The Captain's answer. "later" leaves the offer on her card on the Port screen."""
    e = E()
    note = p.get("mayor_commission")
    op = a.get("op")
    if note and op in ("accept", "decline") and _offer(p, note["slot"], note["offer"]):
        if p.get("ready"):
            raise e.GameError(e.tx("e.mayor_commission_ready"))
        said = g._act_contract(p, {"op": op, "slot": note["slot"]})
    else:
        said = e.tx("m.mayor_commission_later")
    p.pop("mayor_commission", None)
    return said


def view(g, p):
    """The notification on screen, with the offer as the card shows it; None once the offer is gone."""
    note = p.get("mayor_commission")
    if not note:
        return None
    cm = g.contracts_view(p)
    o = (cm or {}).get("offers", {}).get(note["slot"])
    if not o or o.get("id") != note["offer"]:
        return None
    return dict(note, job=o, say=E().tx(note["line"]))
