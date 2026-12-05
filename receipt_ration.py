"""Which receipts (the m.* answer to something the player did) are read aloud (voice.Planner.msg).

Receipts used to be read on every action, and they were the biggest share of everything spoken: Lau Siu-wah alone
read 40% of all voice in the 27-29 Nov 2026 games, and banks of a single line (cannons filled, repaired) played the
same clip dozens of times. Owner's decision, 29 Nov 2026: three rations, all still shown on screen as text.

  per_visit      each kind of receipt is read this many times per port visit (a visit: one captain, one month);
                 a kind is its bank without the cargo or the numbered wording, so m.sold.jade.3, m.sold.2,
                 m.sold_loss and m.sold_store are all "m.sold"
  single_gap     a bank with only one wording is read at most once in this many months per captain
  chance         receipts read on only some visits: {bank: chance}; m.customs_clean every visit was too much

Setting voice.receipts in the config changes the numbers (cast.validate keeps it clean). The memory is this
process's: after a restart the rations start over."""
import random
import re

DEFAULTS = {"per_visit": 1, "single_gap": 6, "chance": {"m.customs_clean": 0.34}}
SAME_KIND = {"m.sold_loss": "m.sold", "m.sold_store": "m.sold"}
_WORDING = re.compile(r"\.\d+$")

_state = {"gid": None, "visits": {}, "single": {}}


def rules(raw=None):
    """voice.receipts made safe: unknown keys dropped, numbers clamped, anything missing from DEFAULTS."""
    raw = raw if isinstance(raw, dict) else {}

    def whole(v, lo, hi, default):
        return v if isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi else default

    chance = {}
    given = raw.get("chance") if isinstance(raw.get("chance"), dict) else DEFAULTS["chance"]
    for bank, c in given.items():
        if isinstance(bank, str) and bank.startswith("m.") and isinstance(c, (int, float)) \
                and not isinstance(c, bool) and 0 <= c <= 1:
            chance[bank] = float(c)
    return {"per_visit": whole(raw.get("per_visit"), 0, 50, DEFAULTS["per_visit"]),
            "single_gap": whole(raw.get("single_gap"), 0, 120, DEFAULTS["single_gap"]),
            "chance": chance}


def reset():
    _state.update(gid=None, visits={}, single={})


def bank_of(key):
    """m.sold.jade.3 -> m.sold.jade; m.repaired -> m.repaired."""
    return _WORDING.sub("", key)


def kind_of(key):
    """The kind counted per visit: m.sold.jade.3 -> m.sold, m.sold_loss -> m.sold."""
    head = ".".join(key.split(".")[:2])
    return SAME_KIND.get(head, head)


def wordings(text, bank):
    """How many wordings a bank has in the live text."""
    rx = re.compile(re.escape(bank) + r"(\.\d+)?$")
    return sum(1 for k in text if rx.match(k))


def allow(cfg, text, key, visit):
    """True when this receipt is read aloud. visit: (game id, captain id, month, port), or None to read it.
    Only a receipt that is read counts against the rations."""
    if not visit or not key or not key.startswith("m."):
        return True
    gid, pid, month, port = visit
    if gid != _state["gid"]:
        reset()
        _state["gid"] = gid
    rule = rules(((cfg or {}).get("voice") or {}).get("receipts"))
    bank, kind = bank_of(key), kind_of(key)

    here = (pid, month, port)
    counts = _state["visits"].setdefault(pid, {"at": here, "n": {}})
    if counts["at"] != here:
        counts.update(at=here, n={})
    if counts["n"].get(kind, 0) >= rule["per_visit"]:
        return False

    c = rule["chance"].get(bank)
    if c is not None and random.Random("{}:{}:{}:{}:{}".format(gid, pid, month, port, bank)).random() >= c:
        return False

    single = wordings(text, bank) <= 1
    last = _state["single"].get((pid, bank)) if single else None
    if last is not None and month - last < rule["single_gap"]:
        return False

    counts["n"][kind] = counts["n"].get(kind, 0) + 1
    if single:
        _state["single"][(pid, bank)] = month
    return True
