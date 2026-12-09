"""Crimson Ledger: the Voyage Chronicle's figures (design/voyage-chronicle-plan.md).

One finished game, every house, chapter by chapter: what the Chronicle page draws. It reads the same journal,
cut at game_over, as the finale's book (finale.read_closed), and takes places, closing worth and honours from that
book. A chapter with nothing to tell is None, so the page can leave it out.

Like stats.py this module never writes anything. A finished game's chronicle is worked out once and kept.
"""
import threading

import engine
import finale
import stats

_lock = threading.Lock()
_books = {}             # game id -> finished chronicle
_KEEP = 8
_CURVE = 240            # most months on a worth curve; longer voyages are thinned evenly
_SPREAD = 200           # most sales in a profit spread
_BY_YEAR_AFTER = 24     # voyages longer than this many months are charted by year, shorter ones by month
_PRICE_REACH = 12       # months of price either side of the best sale
_NIGHT_BEFORE, _NIGHT_AFTER = 3, 7

# The waterfall: what trade left the house. Each step is a group of the silver lines stats.py keeps.
INCOME = (("prizes", ("booty",)), ("commissions", ("contracts",)), ("bank_interest", ("bank_interest",)))
COSTS = (("customs", ("customs",)), ("seized", ("seized",)), ("interest", ("loan_interest",)),
         ("protection", ("protection", "parley")), ("mayor", ("dues", "gift")), ("robbery", ("robbed", "wh_robbed")),
         ("upkeep", ("upkeep", "estate_upkeep", "wh_rent", "depot", "repairs", "tips", "remit")),
         ("perils", ("cargo_lost", "plundered", "shipwreck", "rot", "jail_drink", "bankrupt")))


def _thin(seq, n):
    """Every item, or n evenly spaced ones with the first and last kept."""
    if len(seq) <= n:
        return list(seq)
    step = (len(seq) - 1) / (n - 1)
    return [seq[round(i * step)] for i in range(n)]


class _Periods:
    """The voyage cut into years (or months, for a short one)."""

    def __init__(self, first, last):
        self.by = "year" if last - first > _BY_YEAR_AFTER else "month"
        keys = {}
        for turn in range(first, last + 1):
            keys.setdefault(self.key(turn), len(keys))
        self.index = keys
        self.labels = list(keys)

    def key(self, turn):
        return stats._date(turn).split()[-1] if self.by == "year" else stats._date(turn)

    def at(self, turn):
        return self.index.get(self.key(turn))

    def count(self, turns):
        out = [0] * len(self.labels)
        for turn in turns:
            i = self.at(turn)
            if i is not None:
                out[i] += 1
        return out


def _rows(summary, closing_turn, closing_worth):
    """The monthly snapshots, ending on the figures the books closed on."""
    rows = [(m["turn"], int(m["worth"])) for m in summary["months"] if m["turn"] < closing_turn]
    rows.append((closing_turn, int(closing_worth)))
    return rows


def _sales(h):
    return [t for t in h.trades if t["side"] == "sell"]


def _golden(h, prices):
    sales = [t for t in _sales(h) if t.get("profit", 0) > 0]
    if not sales:
        return None
    best = max(sales, key=lambda t: t["profit"])
    before = h.trades[:h.trades.index(best)]
    bought = next((t for t in reversed(before) if t["side"] == "buy" and t["good"] == best["good"]), None)
    series = []
    for turn in range(best["turn"] - _PRICE_REACH, best["turn"] + _PRICE_REACH + 1):
        value = ((prices.get(turn) or {}).get(best["port"]) or {}).get(best["good"])
        if value is not None:
            series.append([turn, stats._date(turn), round(value, 2)])
    keys = ("turn", "date", "port", "good", "qty", "unit", "total", "profit", "pct")
    return {"sale": {k: best.get(k) for k in keys},
            "bought": bought and {k: bought.get(k) for k in ("turn", "date", "port", "unit", "qty")},
            "prices": series}


def _night(h, rows):
    """The month that cost the most: its blows added together, the ships it took, and the climb back."""
    months = {}
    for b in h.blows:
        months.setdefault(b["turn"], []).append(b)
    if not months:
        return None
    weight = lambda turn: (sum(b["cost"] for b in months[turn]), sum(b["kind"] == "ship_lost" for b in months[turn]))
    turn = max(sorted(months), key=weight)
    cost, ships = weight(turn)
    if cost <= 0 and not ships:
        return None
    blows = months[turn]
    worst = max(blows, key=lambda b: b["cost"])
    kinds = {b["kind"] for b in blows}
    # A foundered ship takes its cargo with it: the night is named for the weather, not the cargo that went down.
    kind = next((k for k in ("wreck", "typhoon", "storm") if k in kinds), worst["kind"])
    before = next((w for t, w in reversed(rows) if t <= turn), None)
    after = next((w for t, w in rows if t > turn), None)
    back = None
    if before is not None and after is not None and after < before:
        back = next((t - turn for t, w in rows if t > turn and w >= before), None)
    return {"turn": turn, "date": stats._date(turn), "kind": kind, "cost": cost,
            "port": worst.get("port") or next((b["port"] for b in blows if b.get("port")), None),
            "ships": [{"name": b.get("name"), "type": b.get("ship")} for b in blows if b["kind"] == "ship_lost"],
            "before": before, "after": after, "recovered": back,
            "series": [[t, stats._date(t), w] for t, w in rows
                       if turn - _NIGHT_BEFORE <= t <= turn + _NIGHT_AFTER]}


def _climb(summary, thresholds, periods):
    order = [r["title"] for r in engine.CFG["ranks"]]
    held = [(m["turn"], m["date"], order.index(m["rank"])) for m in summary["months"] if m["rank"] in order]
    ranks = []
    for level, (rank, worth) in enumerate(zip(engine.CFG["ranks"], thresholds)):
        # The bottom rank was held only by a house that was in it; the others count once passed.
        reached = next((date for _t, date, at in held if (at >= level if level else at == 0)), None)
        ranks.append({"id": rank["id"], "title": rank["title"], "worth": worth, "reached": reached,
                      "months": sum(1 for _t, _d, at in held if at == level)})
    last = {}
    for m in summary["months"]:
        i = periods.at(m["turn"])
        if i is not None:
            last[i] = m
    fleet = [{"label": periods.labels[i], "ships": m["ships"], "hold": m["hold"]} for i, m in sorted(last.items())]
    top = max((at for _t, _d, at in held), default=None)
    return {"ranks": ranks, "top": engine.CFG["ranks"][top]["id"] if top is not None else None, "fleet": fleet}


def _guns(summary):
    battles = summary["battles"]
    if not battles:
        return None
    outcomes = {}
    for b in battles:
        outcomes[b["result"]] = outcomes.get(b["result"], 0) + 1
    keys = ("turn", "date", "count", "sunk", "booty", "result", "lord", "ships_lost")
    return {"count": len(battles), "won": summary["kpis"]["won"], "outcomes": outcomes,
            "sunk": summary["kpis"]["enemy_sunk"], "booty": summary["kpis"]["booty"],
            "accuracy": summary["kpis"]["accuracy"], "fights": [{k: b.get(k) for k in keys} for b in battles]}


def _passages(h, summary, periods):
    if not h.legs:
        return None
    calls = [(leg["arrived"], leg["turn"]) for leg in h.legs if leg.get("arrived")]
    visits = {p["port"]: p for p in summary["ports"] if p["visits"]}
    heat = {port: periods.count(t for where, t in calls if where == port) for port in visits}
    weather = {kind: periods.count(m["turn"] for m in h.events if m["kind"] == kind) for kind in ("storm", "typhoon")}
    return {"voyages": len(h.legs),
            "ports": sorted(({"port": p, "calls": r["visits"], "profit": r["profit"]} for p, r in visits.items()),
                            key=lambda r: (-r["calls"], -r["profit"])),
            "runs": [{"from": r["origin"], "to": r["dest"], "count": r["count"]} for r in summary["routes"][:9]],
            "heat": heat, "weather": weather,
            "storms": sum(weather["storm"]), "typhoons": sum(weather["typhoon"])}


def _purse(h, summary):
    if not summary["cargo"]:
        return None
    flows = sorted(({"good": good, "port": port, "profit": int(round(v))}
                    for (port, good), v in h.port_good.items() if round(v) > 0), key=lambda f: -f["profit"])
    return {"cargo": [{"good": c["good"], "profit": c["profit"], "sold": c["sold_qty"]} for c in summary["cargo"]],
            "flows": flows[:24]}


def _trade(pid, houses, periods):
    mine = _sales(houses[pid])
    if not mine:
        return None
    rivals = [t["profit"] for other, h in houses.items() if other != pid for t in _sales(h)]
    return {"wins": periods.count(t["turn"] for t in mine if t["profit"] > 0),
            "losses": periods.count(t["turn"] for t in mine if t["profit"] <= 0),
            "spread": _thin([t["profit"] for t in mine], _SPREAD),
            "rivals": _thin(rivals, _SPREAD) if rivals else None}


def _crown(h, summary):
    """What trade left the house: trading gains, plus other income, less each kind of cost. It is not net worth:
    ships and unsold cargo are not in it."""
    gain = int(round(sum(c["profit"] + c["lost_value"] for c in h.cargo.values())))
    total = lambda keys: int(round(sum(h.lines.get(k, 0) for k in keys)))
    income = [{"key": key, "value": total(lines)} for key, lines in INCOME if total(lines) > 0]
    costs = [{"key": key, "value": -total(lines)} for key, lines in COSTS if total(lines) < 0]
    if not gain and not income and not costs:
        return None
    desk = summary["desk"]
    top = desk["ports"][0] if desk["ports"] else None
    return {"gain": gain, "income": income, "costs": costs,
            "kept": gain + sum(s["value"] for s in income) - sum(s["value"] for s in costs),
            "desk": {"visits": desk["visits"], "caught": desk["caught"], "tax": desk["tax"], "fine": desk["fine"],
                     "port": top and top["port"]}}


def _beats(h, summary, rows, golden, night):
    """The moments told beside the worth curve, in order."""
    worth = dict(rows)
    out = [{"kind": "start", "turn": rows[0][0]}]
    months = summary["months"]
    if months and months[0]["debt"] > 0:
        clear = next((m for m in months if m["debt"] <= 0), None)
        if clear:
            out.append({"kind": "debt_free", "turn": clear["turn"]})
    if night:
        out.append({"kind": "night", "turn": night["turn"]})
    if golden:
        out.append({"kind": "sale", "turn": golden["sale"]["turn"]})
    peak = max(rows, key=lambda r: r[1])
    if peak[0] not in (rows[0][0], rows[-1][0]):
        out.append({"kind": "peak", "turn": peak[0]})
    out.append({"kind": "end", "turn": rows[-1][0]})
    for b in out:
        b["date"] = stats._date(b["turn"])
        b["worth"] = worth.get(b["turn"], next((w for t, w in reversed(rows) if t <= b["turn"]), rows[0][1]))
    return sorted(out, key=lambda b: b["turn"])


def _work(gid):
    book = finale.book(gid)
    read = finale.read_closed(gid)
    if not book or not read:
        return None
    colors, events, ps, houses, prices = read
    goods, ports = list(engine.GOODS), list(engine.PORTS)
    total = max((len(h.months) for h in houses.values()), default=0)
    summaries = {p["id"]: stats._house_summary(houses[p["id"]], p, prices, True, goods, ports, total) for p in ps}
    closing = events[-1].get("turn", 0)
    rows = {h["id"]: _rows(summaries[h["id"]], closing, h["final_worth"]) for h in book["houses"]}
    first = min(r[0][0] for r in rows.values())
    periods = _Periods(first, closing)
    years = book.get("years")
    thresholds = engine.rank_thresholds(years)
    turns = sorted({t for r in rows.values() for t, _w in r})
    turns = _thin(turns, _CURVE)
    race = []
    out = []
    for hb in book["houses"]:
        pid = hb["id"]
        h, s = houses[pid], summaries[pid]
        mine = dict(rows[pid])
        at, held = [], rows[pid][0][1]
        for turn in turns:
            held = mine.get(turn, held)
            at.append(held)
        race.append({"id": pid, "name": hb["name"], "firm": hb["firm"], "color": hb["color"], "worth": at})
        golden, night = _golden(h, prices), _night(h, rows[pid])
        k = s["kpis"]
        out.append({
            "id": pid, "name": hb["name"], "firm": hb["firm"], "color": hb["color"], "place": hb["place"],
            "epithet": hb["epithet"], "home": hb["home"], "rank": hb["final_rank"], "rank_id": hb["final_rank_id"],
            "breath": {"months": book["months"], "voyages": k["voyages"], "ports": k["ports_visited"],
                       "trades": k["trades"], "win_rate": k["win_rate"], "score": k["score"],
                       "battles": k["battles"], "won": k["won"], "accuracy": k["accuracy"],
                       "start": rows[pid][0][1], "worth": hb["final_worth"]},
            "fortune": {"curve": [[t, mine[t]] for t in _thin([t for t, _w in rows[pid]], _CURVE)],
                        "beats": _beats(h, s, rows[pid], golden, night)},
            "passages": _passages(h, s, periods),
            "golden": golden,
            "purse": _purse(h, s),
            "night": night,
            "climb": _climb(s, thresholds, periods),
            "guns": _guns(s),
            "trade": _trade(pid, houses, periods),
            "crown": _crown(h, s),
        })
    compare = [{"id": h["id"], "firm": h["firm"], "color": h["color"], "place": h["place"], "voyages": h["voyages"],
                "won": h["won"], "storms": h["storms"] + h["typhoons"], "worth": h["final_worth"]}
               for h in book["houses"]]
    return {"ok": True, "game": gid, "years": years, "difficulty": book.get("difficulty") or "normal", "first": stats._date(first), "last": stats._date(closing),
            "periods": {"by": periods.by, "labels": periods.labels},
            "race": {"turns": turns, "dates": [stats._date(t) for t in turns], "houses": race} if len(race) > 1 else None,
            "houses": out, "honours": book["honours"], "compare": compare}


def book(gid):
    """The finished game's chronicle, or None while the game is still running (or not found)."""
    if not gid:
        return None
    with _lock:
        hit = _books.get(gid)
    if hit is not None:
        return hit
    out = _work(gid)
    if out is not None:
        with _lock:
            if len(_books) >= _KEEP:
                _books.pop(next(iter(_books)))
            _books[gid] = out
    return out
