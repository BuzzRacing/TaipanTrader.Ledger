"""The Captain's Manual's server side (/Manual, 21 Nov 2026).

/api/manual      the book's layout, for anyone; a seated captain also gets their name and their own rank row
                 (27 Nov 2026; before, only a seat could open it).
/api/manual/practice  a lesson attempt, answered by the separate practice process (practice.py).
/api/manual/say  the spoken clip for one persona line, made only when the player asks to hear it, so a line is
                 paid for once and never before it is wanted (the clip is cached by voice.py).

Wording is not sent here: the page reads every "man.*" line from /api/info like the rest of the game, so
Admin > Language & Text edits it and a Family-friendly screen gets the family wording.
"""
import json
import os
import random
import urllib.request

import config
import engine
import manual_text
import practice as lessons
import strings
import voice


PRACTICE_WAIT = 5            # seconds
_dice = random.SystemRandom()          # never the game's own dice
_direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def lesson_goods(lesson=None):
    """The table's cargo that the lesson's ports trade and its pinned rules know."""
    with open(os.path.join(lessons.ROOT, "presets", lessons.M3["preset"]), encoding="utf-8") as f:
        known = json.load(f)["settings"]["goods"]
    ports = (lessons.DESK["port"],) if lesson == lessons.DESK["id"] else lessons.M3["ports"]
    return [g for g in engine.GOODS if g in known and all(engine.sold_here(port, g) for port in ports)]


def lesson_cargo(request):
    """A new attempt (no cargo named) gets one the lesson's ports trade, not the one just practised, at the
    table's usual price for it."""
    if request.get("lesson") in (lessons.MONEY["id"], lessons.GLASS["id"], lessons.SEA["id"],
                                 lessons.FLEET["id"], lessons.SHARES["id"],
                                 lessons.LEDGER["id"], lessons.TALLY["id"], lessons.PLEA["id"]):   # only which attempt
        return request if request.get("visit") else dict(request, visit=_dice.randrange(1, 10 ** 6))
    if request.get("good"):
        return request
    goods = lesson_goods(request.get("lesson"))
    good = _dice.choice([g for g in goods if g != request.get("last")] or goods)
    return dict(request, good=good, base=engine.GOODS[good]["base"], visit=_dice.randrange(1, 10 ** 6))


def practice(request):
    """Pass a lesson request to the practice process and return its reply. It needs no seat and never touches the
    game, so the server calls it without the game's lock. When the process cannot answer, say so."""
    port = os.environ.get("SEATRADER_PRACTICE_PORT")     # set by practice_runner; without it, ask nobody
    if (engine.CFG.get("content") or {}).get("rating") == "family":
        request = dict(request, family=True)
    if not port:
        print("Manual practice is unavailable: no practice process has been started", flush=True)
        return {"ok": False, "unavailable": True, "error": "unavailable"}
    request = lesson_cargo(request)
    ask = urllib.request.Request("http://127.0.0.1:{}/attempt".format(port),
                                 data=json.dumps(request).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        with _direct.open(ask, timeout=PRACTICE_WAIT) as r:
            reply = json.loads(r.read().decode("utf-8"))
        if isinstance(reply, dict):
            return reply
        raise ValueError("the reply was not an object")
    except (OSError, ValueError) as e:           # not running, too slow, failed, or nonsense back
        print("Manual practice is unavailable on port {}: {}".format(port, e), flush=True)
        return {"ok": False, "unavailable": True, "error": "unavailable"}


def seat(game, token):
    """The seat (player id) a token holds in the game now being played, or None."""
    return game.pid_for_token(token) if token else None


def view(game, token, family=False):
    """The book's layout. A seated captain also gets their name and their own row marked. family: this screen
    chose Family-friendly for itself (a Family-friendly table already has the clean names in the engine)."""
    pid = seat(game, token)
    me = game.s["players"].get(pid) or {} if pid else {}
    return {"ok": True, "seated": bool(pid), "name": me.get("name", ""), "firm": me.get("firm", ""),
            "chapters": manual_text.chapters(), "forbidden": forbidden_table(family),
            "tiers": tiers_table(me, family), "cargo": cargo_cards(family)}


def goods_name(key, family=False):
    g = engine.GOODS[key]
    return (g.get("family_name") if family else None) or g["name"]


def cargo_cards(family=False):
    """One trading card per cargo, dearest first as on the Market: usual price, how far it moves in an ordinary
    month, the lowest and highest an everyday price may reach, and whether it is contraband."""
    swing = float(engine.R["market"].get("vol_mult", 1.0))
    cards = []
    for key, g in sorted(engine.GOODS.items(), key=lambda kv: -float(kv[1]["base"])):
        low, high = engine.price_limits(key)
        cards.append({"id": key, "name": goods_name(key, family), "base": g["base"],
                      "swing": round(engine.vol_of(key) * swing * 100), "low": g["base"] * low,
                      "high": g["base"] * high, "wild": engine.is_wild(key), "contraband": bool(g.get("contraband"))})
    return cards


def family_wording(key):
    """The line as a Family-friendly screen shows it (server.family_screen resolves it the same way)."""
    cfg = engine.CFG
    clean = dict(cfg, content=dict(cfg.get("content") or {}, rating="family"))
    return strings.resolve(clean, config.load_lang(cfg["language"]["active"])).get(key)


def forbidden_table(family=False):
    """[{port, goods}] for every port that does not trade some cargo (Forbidden Cargo, 22 Nov 2026). It is the
    only place the game ever says so: outside the game world, in the Manual, never from a port."""
    return [{"port": engine.PORTS[k]["name"], "goods": [goods_name(g, family) for g in engine.GOODS if g in gone]}
            for k, gone in engine.FORBIDDEN.items() if k in engine.PORTS and gone]


def tiers_table(me, family=False):
    """[{rank, goods, here}] one row per tier while the Cargo Tiers switch is on, else [] (Cargo Tiers, 25 Nov 2026).
    rank is the rank title that opens the tier (None for the start). It is the Manual's table of what the market
    trades at each rank; the captain's own row is marked."""
    if not engine.tiers_on():
        return []
    titles = {r["id"]: r["title"] for r in engine.CFG["ranks"]}
    steps = engine.R["tiers"].get("steps") or []
    mine = engine.tier_of(me) if me else -1
    return [{"rank": titles.get(steps[t - 1]) if t else None,
             "goods": [goods_name(g, family) for g in engine.GOODS if engine.in_table(t, g)],
             "here": t == mine}
            for t in range(engine.tier_count() + 1)]


def say(game, token, key, family=False):
    """{"ok": True, "item": {c, u}} for a persona line, or {"ok": False} when there is nothing to play."""
    if not seat(game, token):
        return {"ok": False, "seat": True, "error": engine.tx("man.e_seat")}
    cid = manual_text.SPEAKER.get(key)
    if not cid or not voice.PLAN.ready():
        return {"ok": False}
    text = (family_wording(key) if family else engine.TEXT.get(key)) or strings.EN.get(key)
    item = voice.PLAN._clip(text, cid, key) if text else None
    if not item:
        return {"ok": False}
    if family and item.get("f"):
        item["u"] = item.pop("f")    # the clip with clean cargo and ship names is the only one it gets
    return {"ok": True, "item": item}
