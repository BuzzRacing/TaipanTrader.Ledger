"""Harbor View's spectator feed (/api/table): what the Table may show about every house at the table.

The public stream (engine.view with no seat) carries standings only. The Table also wants each house's
Captain, home port and the classes of ship in its fleet, so it can mark home ports and paint the right ship
pieces. This module reads the game and returns plain dictionaries; it never changes anything.

Visibility (Harbor View decision 1):
  open    a solo game, or a game that has ended: nothing here is secret from the one player watching
  public  rivals at the table: only what anyone looking at the harbor could see (this slice sends no more
          than that: the house's Captain, home port, and the class and state of each ship, never a ship's
          name, cash, cargo or prices)
Later slices (port prices, share rings, trades for the zoom popup) are held back at "public" until the finale.
"""
import copy
import math
import engine
import journal
import stats

# Prices at the start of the month, for "movers": kept from the last month's close (module memory; a restart
# just starts the comparison again from the first prices seen).
_BASE = {"game": None, "turn": None, "prices": {}, "last": {}}



def level(game):
    s = game.s
    if s["phase"] == "ended" or s.get("free_play") or len(s["order"]) <= 1:
        return "open"
    return "public"


def view(game, present=(), seat_view=None, resume=None):
    s = game.s
    houses = {}
    for pid in s["order"]:
        p = s["players"][pid]
        ships = []
        for sh in p["ships"]:
            spec = engine.SHIPS.get(sh["type"]) or {}
            full = max(1, int(spec.get("hull", 1) or 1))
            ships.append({"type": sh["type"], "role": engine.role_of(sh["type"]),
                          "hull": round(max(0.0, min(1.0, float(sh["hull"]) / full)), 2),
                          "crippled": bool(sh.get("crippled"))})
        houses[pid] = {"captain": p.get("captain") or "", "home": engine.home_of(p), "ships": ships}
    lvl = level(game)
    out = {"ok": True, "level": lvl, "game_id": s.get("game_id"), "turn": s["turn"], "houses": houses,
           "ports": ports(game, lvl), "activity": activity(game, lvl)}
    snapshot = seat_view or game.view(None, present)
    out["state"] = dict(snapshot, me=None, voice={"news": (snapshot.get("voice") or {}).get("news")})
    # Only a single-seat game can export a live private scene. An ended multiplayer game is still not a solo seat.
    if lvl == "open" and len(s["order"]) == 1 and snapshot.get("me"):
        me = snapshot["me"]
        fields = ("id", "name", "firm", "port", "home", "dest", "ready", "cash", "bank", "debt", "worth",
                  "ships", "storm", "battle", "fights", "jail", "legend", "robbery", "customs", "promotion", "log")
        out["focus"] = {k: me.get(k) for k in fields}
        out["voice"] = snapshot.get("voice") or {}
        out["campaign"] = campaign(game, me["id"])
        if s["phase"] == "port":
            out["current_visit"] = current_visit(game, out["focus"])
    if resume is None:
        out["events"] = story_events(game, lvl)
    else:
        out["events"], out["delivery"] = delivery(game, lvl, resume)
    return out


def campaign(game, pid):
    p = game.s["players"][pid]
    history = stats.voyage(game.s.get("game_id"), pid, running=game.s["phase"] != "ended")
    me = (history or {}).get("me") or {}
    estate = game.estate_view(p) or {}
    routes = [{k: row[k] for k in ("origin", "dest", "count")} for row in me.get("routes", [])
              if row.get("origin") in engine.PORTS and row.get("dest") in engine.PORTS and row.get("count", 0) > 0]
    routes.sort(key=lambda row: (-row["count"], row["origin"], row["dest"]))
    visits = {row["port"]: int(row["visits"]) for row in me.get("ports", [])
              if row.get("port") in engine.PORTS and row.get("visits", 0) > 0}
    completed = me.get("completed_contracts") or {}
    return {"year": game.s["turn"] // 12 + 1, "home": engine.home_of(p),
            "estate": {k: estate.get(k) for k in ("stage", "title")},
            "history_available": bool(history),
            "visits": {port: visits[port] for port in sorted(visits)},
            "routes": routes[:12],
            "contracts": {port: completed[port] for port in sorted(engine.PORTS) if completed.get(port, 0) > 0},
            "favoured": [port for port in sorted(engine.PORTS) if game.band_here(p, port) == 4]}


STORY_TYPES = {"buy", "sell", "bank", "loan", "shares", "estate", "repair", "ship", "guns", "protect",
               "sail", "stay", "arrived", "depart", "offcourse", "storm", "seized", "ship_lost", "shipwreck",
               "battle", "round", "won", "ransom", "retreat", "broke_off", "plundered", "paid", "promotion", "promoted",
               "band", "patron", "jail", "released", "gift", "customs", "declare", "tax", "legend",
               "sailed", "storm_report", "battle_result", "customs_open", "customs_declare",
               "contract_taken", "contract_done", "robbery_story", "legend_story"}


def story_events(game, lvl):
    if lvl != "open":
        return []
    if not journal._cur or journal._cur.get("gid") != game.s.get("game_id"):
        return []
    with journal._lock:
        recent = list(journal._recent)
    return story_rows(game, recent)[-80:]


def story_rows(game, recent):
    rows = []
    for e in recent:
        if e.get("cat") in ("rejected", "dice", "admin") or e.get("type") not in STORY_TYPES:
            continue
        if e.get("pid") not in game.s["players"]:
            continue
        a = e.get("a") or {}
        row = {"n": e["n"], "at": e.get("t", 0), "turn": e.get("turn"), "type": e["type"],
               "pid": e["pid"], "port": e.get("port") or a.get("port"),
               "dest": e.get("dest") or a.get("dest"), "text": e.get("result") or e.get("msg") or "",
               "good": e.get("good") or a.get("good"), "qty": e.get("qty") or a.get("qty") or 0}
        if e["type"] == "promotion" and e.get("promotion_id") is not None:
            stored = next((r for r in game.s["players"][e["pid"]].get("promotions", []) if r.get("id") == e["promotion_id"]), None)
            row["milestone"] = copy.deepcopy(stored or {"id": e["promotion_id"], "title": e.get("rank"), "port": row["port"]})
        if e["type"] == "estate" and isinstance(e.get("stage"), int) and 1 <= e["stage"] <= 3:
            row["port"] = engine.home_of(game.s["players"][e["pid"]])
            row["milestone"] = {"stage": e["stage"], "title": engine.tx("estate.stage.{}".format(e["stage"])),
                                "cost": e.get("cost"), "rep": e.get("rep")}
        for k in ("cash", "bank", "debt", "total"):
            if k in e:
                row[k] = copy.deepcopy(e[k])
        if e["type"] == "ship" and isinstance(e.get("ship"), str):
            row["ship"] = e["ship"]
        if e["type"] in ("contract_taken", "contract_done") and isinstance(e.get("contract"), dict):
            row["commission"] = {k: copy.deepcopy(e["contract"][k]) for k in ("kind", "port", "good", "qty", "fee", "due") if k in e["contract"]}
        for k in ("origin", "sea", "ships", "welcome"):
            if k in e:
                row[k] = e[k]
        row["date"] = engine.date_label(e.get("turn") if e.get("turn") is not None else game.s["turn"])
        if e.get("table_report"):
            row["report"] = e["table_report"]
        if e.get("table_focus"):
            row["focus"] = copy.deepcopy(e["table_focus"])
        if e["type"] == "sailed" and len(game.s["order"]) == 1:
            row["passage"] = {k: copy.deepcopy(e[k]) for k in ("sea", "orders", "protect") if k in e}
            if e.get("table_manifest"):
                row["passage"]["manifest"] = copy.deepcopy(e["table_manifest"])
            if e.get("table_weather"):
                row["passage"]["weather"] = copy.deepcopy(e["table_weather"])
        rows.append(row)
    return rows


VISIT_KINDS = {"buy_lot": "buy", "buy_ship": "ship", "buy_gun": "guns", "buy_cannon": "guns", "fill_cannons": "guns"}
VISIT_ACTIONS = {"buy", "sell", "bank", "loan", "shares", "repair", "ship", "guns", "dues", "gift"} | VISIT_KINDS.keys()
PORT_JOURNAL_ACTIONS = VISIT_ACTIONS | {"warehouse", "depot", "sail", "stay", "customs_declare", "contract_taken", "contract_done"}
PORT_JOURNAL_LIMIT = 24


def port_journal_entry(event):
    kind = VISIT_KINDS.get(event["type"], event["type"])
    action = event.get("a") or {}
    row = {"n": event["n"], "type": kind}
    good = event.get("good") or action.get("good")
    if isinstance(good, str) and good in engine.GOODS:
        row["good"] = good
    for field in ("qty", "total", "price", "unit"):
        value = event.get(field)
        if type(value) in (int, float) and math.isfinite(value) and value >= 0:
            row[field] = value
    for field in ("cash", "bank", "debt"):
        pair = event.get(field)
        if isinstance(pair, list) and len(pair) == 2 and all(type(value) in (int, float) and math.isfinite(value) for value in pair):
            row[field] = pair[:]
    if kind == "ship":
        ship = event.get("ship") or action.get("ship")
        if isinstance(ship, str) and ship in engine.SHIPS:
            row["ship"] = ship
        if isinstance(event.get("name"), str):
            row["name"] = event["name"]
    if kind == "warehouse":
        op = event.get("op") or action.get("op")
        if op in ("store", "load"):
            row["op"] = op
    if kind in ("sail", "stay"):
        dest = event.get("dest") if "dest" in event else action.get("dest")
        if isinstance(dest, str) and dest in engine.PORTS and dest != event.get("port"):
            row["dest"] = dest
        orders = event.get("orders") or action.get("orders")
        if orders in ("fight", "run"):
            row["orders"] = orders
    if kind in ("contract_taken", "contract_done") and isinstance(event.get("contract"), dict):
        dest = event["contract"].get("port")
        if isinstance(dest, str) and dest in engine.PORTS:
            row["dest"] = dest
    return row


def current_visit(game, focus):
    port = focus["port"]
    with journal._lock:
        if port not in engine.PORTS or not journal._cur or journal._cur.get("gid") != game.s.get("game_id"):
            return None
        end = journal._cur["n"] + 1
        recent = list(journal._recent)
    return port_visit(game, {"pid": focus["id"], "origin": port, "n": end, "focus": focus}, recent)


def port_visit(game, departure, recent):
    pid, port = departure["pid"], departure.get("origin")
    end = departure["n"]

    def collect(source):
        start, arrival, actions = None, None, []
        for event in reversed(source):
            if event["n"] >= end or event.get("pid") != pid or event.get("cat") == "rejected":
                continue
            if event["type"] in ("arrived", "sailed"):
                start = event["n"]
                if event["type"] == "arrived" and event.get("port") == port:
                    arrival = event.get("table_focus")
                break
            if event.get("port") == port and event["type"] in PORT_JOURNAL_ACTIONS:
                actions.append(event)
        return start, arrival, actions[::-1]

    start, arrival, actions = collect(recent)
    if start is None and (not recent or recent[0]["n"] > 1):
        start, arrival, actions = collect(list(journal._iter(game.s["game_id"])))
    report = {"port": port, "start": start, "end": end, "buy": {}, "sell": {}, "counts": {}, "dues": 0,
              "bank_moves": {"deposit": 0, "withdraw": 0}, "entry_count": len(actions),
              "entries": [port_journal_entry(event) for event in actions[-PORT_JOURNAL_LIMIT:]]}
    actions = [event for event in actions if event["type"] in VISIT_ACTIONS]
    for event in actions:
        kind = VISIT_KINDS.get(event["type"], event["type"])
        report["counts"][kind] = report["counts"].get(kind, 0) + 1
        if kind in ("buy", "sell"):
            good = event.get("good") or (event.get("a") or {}).get("good")
            qty = event.get("qty") or (event.get("a") or {}).get("qty")
            if good and isinstance(qty, (int, float)) and qty > 0:
                cargo = report[kind]
                cargo[good] = cargo.get(good, 0) + qty
        elif kind == "dues":
            report["dues"] += event.get("total") or 0
        elif kind == "bank":
            bank = event.get("bank")
            if isinstance(bank, list) and len(bank) == 2 and all(isinstance(v, (int, float)) and math.isfinite(v) for v in bank):
                delta = bank[1] - bank[0]
                report["bank_moves"]["deposit" if delta > 0 else "withdraw"] += abs(delta)
    for field in ("cash", "bank", "debt"):
        close = (departure.get("focus") or {}).get(field)
        opening = (arrival or {}).get(field)
        if opening is None:
            opening = next((e[field][0] for e in actions if isinstance(e.get(field), list)), None)
        report[field] = [opening, close]
    return report


def delivery(game, lvl, resume):
    gid = game.s.get("game_id")
    with journal._lock:
        if not journal._cur or journal._cur.get("gid") != gid:
            return [], {"from": 0, "through": 0, "latest": 0, "more": False, "gap": False}
        latest = journal._cur["n"]
        recent = list(journal._recent)
    requested = resume.get("after") if resume.get("game") == gid and resume.get("level") == lvl else None
    after = latest if requested is None else min(requested, latest)
    cursor = after
    gap = requested is not None and requested > latest
    page = []
    if lvl == "open" and after < latest:
        source = recent if recent and after >= recent[0]["n"] - 1 else journal._iter(gid)
        for event in source:
            if not after < event["n"] <= latest:
                continue
            gap |= event["n"] != cursor + 1
            cursor = event["n"]
            page.append(event)
            if len(page) == 80:
                break
        if len(page) < 80 and cursor < latest:
            gap, cursor = True, latest
    else:
        cursor = latest
    solo = len(game.s["order"]) == 1
    rows = story_rows(game, [e for e in page if not solo or e["type"] not in VISIT_ACTIONS])
    for row in rows:
        if row["type"] == "sailed" and solo:
            row["visit"] = port_visit(game, row, recent)
    return rows, {"from": after, "through": cursor, "latest": latest, "more": cursor < latest, "gap": gap}


# What counts as a big deal for the Table's zoom: a trade or money move of at least half the cash the captain
# held before it (and at least 1,000). Read from the game journal's recent events (journal.py): each action
# event carries the silver, bank and debt before and after.
BIG_SHARE = 0.5
BIG_MIN = 1000
_ACTS = ("buy", "sell", "bank", "loan", "shares", "estate")


def activity(game, lvl, keep=12):
    if lvl != "open":
        return []                                   # with rivals at the table, nothing about deals leaves the Table
    if not journal._cur or journal._cur.get("gid") != game.s.get("game_id"):
        return []
    with journal._lock:
        recent = list(journal._recent)[-300:]
    players = game.s["players"]
    out = []
    for e in recent:
        kind = e.get("type")
        if e.get("do") != "act" or kind not in _ACTS or e.get("pid") not in players:
            continue
        cash = e.get("cash")
        if not cash:
            continue
        moves = [abs(d[1] - d[0]) for d in (cash, e.get("bank"), e.get("debt")) if d]
        value = float(e.get("total") or 0) if kind in ("buy", "sell") else float(max(moves) if moves else 0)
        before = float(cash[0])
        if value < BIG_MIN or value < BIG_SHARE * before:
            continue
        out.append({"n": e.get("n", 0), "pid": e["pid"], "port": e.get("port"), "type": kind, "value": int(value),
                    "cash_out": cash[1] < cash[0], "qty": int(e.get("qty") or 0), "good": e.get("good") or ""})
    return out[-keep:]


def ports(game, lvl):
    """Per port: who holds its shares (public: it is on every Port screen), and at the open level the cargo
    prices now and at the start of the month."""
    s = game.s
    e = engine.R.get("estates") or {}
    total = int(e.get("shares_per_port", 10) or 10)
    book = s.get("shares") or {}
    out = {}
    cur = {k: {g: round(float(v), 2) for g, v in (s["prices"].get(k) or {}).items()} for k in engine.PORTS}
    if _BASE["game"] != s.get("game_id"):
        _BASE.update(game=s.get("game_id"), turn=s["turn"], prices=cur, last=cur)
    elif _BASE["turn"] != s["turn"]:
        _BASE.update(turn=s["turn"], prices=_BASE["last"] or cur)
    _BASE["last"] = cur
    for k in engine.PORTS:
        held = {pid: int(n) for pid, n in (book.get(k) or {}).items() if pid in s["players"] and int(n) > 0}
        row = {"shares": held, "total": total}
        if lvl == "open":
            row["prices"] = cur[k]
            row["base"] = _BASE["prices"].get(k) or cur[k]
        out[k] = row
    return out
