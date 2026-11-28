"""Which of the Table's routine voyage lines are said on a given voyage, and in which wording (server.py /api/table).

Departure, landfall and a clean customs desk come round on every voyage, so each is rationed per captain: after it
is said it rests for `gap` voyages, then is said with `chance`. News beats the ration: a captain's first landfall in
a port, and a desk passed with cargo hidden, are always said. Setting voice.table_routine in the config changes the
numbers (cast.validate keeps it clean).

On departure only one of the host and the narrator speaks, never both: the narrator in rough weather, the host otherwise.

The wording is drawn from the whole live bank (banks.pick_stable): `gm.arrival` and `gm.arrival.0`, `gm.arrival.1`,
..., with no repeat until all are heard.

A voyage is decided once and remembered by its journal event number, because the Table polls and must be told the
same thing every time. The memory is this process's: after a restart the rests start over."""
import random
from collections import OrderedDict

DEFAULTS = {
    "departure": {"chance": 0.5, "gap": 1},
    "arrival": {"chance": 0.34, "gap": 2},
    "customs_clear": {"chance": 0.25, "gap": 2},
    "narrator_sea": 2,          # sea level (0 calm .. 3 typhoon) from which the narrator takes the departure line
}
BEATS = ("departure", "arrival", "customs_clear")
# (beat, the bank its wording is drawn from), for Admin > Dialogue Results (dialogue_report.py).
BANKS = (("departure", "gm.departure"), ("departure", "l.table_underway"), ("arrival", "gm.arrival"),
         ("customs_clear", "gm.customs_clear"))
MEMO_KEEP = 600

_state = {"gid": None, "memo": OrderedDict(), "rest": {}, "ports": {}}


def rules(raw=None):
    """voice.table_routine made safe: unknown keys dropped, numbers clamped, anything missing from DEFAULTS."""
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for beat in BEATS:
        given = raw.get(beat) if isinstance(raw.get(beat), dict) else {}
        chance, gap = given.get("chance"), given.get("gap")
        ok_chance = isinstance(chance, (int, float)) and not isinstance(chance, bool) and 0 <= chance <= 1
        ok_gap = isinstance(gap, int) and not isinstance(gap, bool) and 0 <= gap <= 50
        out[beat] = {"chance": float(chance) if ok_chance else DEFAULTS[beat]["chance"],
                     "gap": gap if ok_gap else DEFAULTS[beat]["gap"]}
    sea = raw.get("narrator_sea")
    out["narrator_sea"] = sea if isinstance(sea, int) and not isinstance(sea, bool) and 0 <= sea <= 4 else DEFAULTS["narrator_sea"]
    return out


def reset():
    _state.update(gid=None, memo=OrderedDict(), rest={}, ports={})


def _rationed(rule, gid, pid, beat, n, always):
    """True when this beat is said on this voyage. Counts the voyage against the beat's rest either way."""
    slot = (pid, beat)
    rested = _state["rest"].get(slot)                 # voyages since it was last said; None = never said
    said = always or ((rested is None or rested >= rule["gap"])
                      and random.Random("{}:{}:{}:{}".format(gid, pid, beat, n)).random() < rule["chance"])
    _state["rest"][slot] = 0 if said else (rested or 0) + 1
    return said


def _draw(key, gid, n):
    import banks
    return banks.pick_stable(key, (gid, n)) or None      # a bank with every line retired says nothing


def plan(cfg, gid, event):
    """What is said for one Table event: {"host": wording key or None, "narrator": wording key or None}.
    event: a harbor_view story row of type sailed, arrived or customs_declare."""
    if _state["gid"] != gid:
        reset()
        _state["gid"] = gid
    n, kind, pid = event["n"], event["type"], event.get("pid")
    memo = _state["memo"]
    if n in memo:
        return memo[n]
    rule = rules(((cfg or {}).get("voice") or {}).get("table_routine"))
    out = {"host": None, "narrator": None}
    if kind == "sailed":
        if _rationed(rule["departure"], gid, pid, "departure", n, False):
            sea = event.get("sea")
            if isinstance(sea, int) and sea >= rule["narrator_sea"]:
                out["narrator"] = _draw("l.table_underway", gid, n)
            else:
                out["host"] = _draw("gm.departure", gid, n)
    elif kind == "arrived":
        seen = _state["ports"].setdefault(pid, set())
        first = event.get("port") not in seen
        seen.add(event.get("port"))
        if _rationed(rule["arrival"], gid, pid, "arrival", n, first):
            out["host"] = _draw("gm.arrival", gid, n)
    elif kind == "customs_declare":
        result = (event.get("report") or {}).get("result") or {}
        if result.get("caught"):
            out["host"] = "gm.customs_caught"
        elif result.get("paid"):
            out["host"] = "gm.customs_buyout"
        elif _rationed(rule["customs_clear"], gid, pid, "customs_clear", n,
                       any(line.get("hid") for line in result.get("lines") or [])):
            out["host"] = _draw("gm.customs_clear", gid, n)
    memo[n] = out
    while len(memo) > MEMO_KEEP:
        memo.popitem(last=False)
    return out
