"""The Captain's Manual's practice process (design/manual-spec.md, sections 8 and 10).

It runs apart from the game server because engine.configure changes settings shared by a whole process: here the
engine holds a lesson's pinned preset (presets/*.json), never the table's settings. It never imports server,
reads no save and writes nothing. The game server passes lesson requests on to it (manual_feed.practice).

The game server starts it and restarts it (practice_runner.py). By hand:
    python practice.py            (listens on this machine only; port from SEATRADER_PRACTICE_PORT, else any free
                                   one, which it prints)

Twelve lessons ("trouble-plea": answer the jail's plea for a big fine at the lowest real cost; "tally-runs": read a house's record and back the run that earns most each voyage; "ledger-leak": read a year's books and stop the biggest leak; "patron-shares": place earned port shares where they save the most tax; "tips-boom": act on the Registrar's hot tip before the boom ends; "fleet-yard": carry a run with enough guns at the lowest wage bill; "sea-sighting": answer a pirates' sighting and play the fight out; "storm-glass": read the forecast,
mend the fleet and pick the safer course): "market-m3" (the dealers' purse: sell a lot across two ports), "market-m2" (big orders: buy in one
port without paying far over the price), "authority-desk" (the Port Authority: declare a big hold) and "money-clock"
(the moneylender and the bank: stop the collectors and leave thieves nothing).

A request is {"lesson": id, "good": key, "base": usual price, "moves": [...], "family": bool,
"show": bool}. The game server picks the cargo and sends the table's usual price for it with a new attempt
(manual_feed.practice); the page sends both back with each move. Nothing is kept between requests: the moves are
replayed on a fresh throwaway game, so the same request always gives the same answer.
Moves, the record: {"do": "back", "run": number} once.
Moves, the books: {"do": "choose", "remedy": line} once.
Moves, the shares: {"do": "place" | "take", "port": port}, then {"do": "done"}.
Moves, the tip: {"do": "buy", "qty": n}, {"do": "wait"} (a month in harbour), then {"do": "sail", "dest": port}.
Moves, the yard: {"do": "lay_up" | "recall" | "buy_gun" | "sell_gun", "index": ship}, then {"do": "done"}.
Moves, the plea: {"do": "plea", "months": 0|1|3} once.
Moves, the sighting: {"do": "sea", "choice": a battle button} for each choice until the fight is over.
Moves, the glass: {"do": "repair"} once, then {"do": "sail", "dest": port}.
Moves, M3: {"do": "sell", "qty": n}, {"do": "sail"}, {"do": "finish"} (in the second port).
Moves, M2: {"do": "buy", "qty": n}, {"do": "finish"} (with cargo aboard).
Moves, the desk: {"do": "declare", "choice": "nothing"|"less"|"correct"|"more", "sealed": bool}, then, when a big
fine brings the jail's plea, {"do": "plea", "months": 0|1|3}. The request also carries "visit", a number that fixes
her mood, her assessment and the luck of that landing.
"""
import contextlib
import copy
import json
import math
import os
import random
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import config
import engine
import jail
import storm
import strings

ROOT = os.path.dirname(os.path.abspath(__file__))
MAX_BODY = 4096
MAX_MOVES = 40              # far more trades than a lesson needs; the body limit holds them easily

# The lesson's scenario. The rules it runs under are in its preset file; changing either one is a new version.
M3 = {"id": "market-m3", "preset": "market-m3.v1.json", "seed": 1860, "game_id": "practice-m3-v1",
      "good": "silk", "ports": ("singapore", "calcutta"), "standing": 50.0,
      "paid_share": 0.62,           # cost against usual price: dumping the lot still shows a small profit
      "lot_share": 0.8,             # the lot, against the most both ports' purses can pay between them
      "risky_up_to": 0.05}          # grade: the share of the sales' worth lost to the dealers' purse
# M2 runs under the same pinned rules. Sizes are in the cargo's depth, so every cargo behaves alike.
M2 = {"id": "market-m2", "seed": 1861, "game_id": "practice-m2-v1", "port": "singapore", "standing": 50.0,
      "hold_depths": 4.0,           # the hold takes far more than the market can bear
      "ask_depths": 2.0,            # the order the opening question asks about: about half of it sells back
      "fill_depths": 0.75,          # the least the buyer wants aboard
      "poor_back": 0.5}             # grade: sells back this share or less is a disaster
# The Port Authority desk: one landing in Manila with a big hold.
DESK = {"id": "authority-desk", "seed": 1862, "game_id": "practice-pa-v1", "port": "manila", "standing": 50.0,
        "value": 5000000,           # what the hold is worth at its usual price, about
        "cash_share": 0.2}          # silver aboard, against that
# Money: one month at home with the collectors due at the end of it. visit varies the fleet and the sums.
MONEY = {"id": "money-clock", "seed": 1863, "game_id": "practice-money-v1", "standing": 50.0,
         "ships": (1, 5), "owed": (1.4, 1.8),    # debt against the collectors' line
         "spare": (2.0, 3.5),                    # silver beyond what clears the line, in thieves' thresholds
         "saved": (0.2, 0.6)}                    # already in the bank, in thieves' thresholds
MAX_SILVER = 10 ** 12
# The Tally: four runs from a house's record. Only one earns most each voyage; the others lead on another figure.
TALLY = {"id": "tally-runs", "average": (200000, 320000),     # the best run's profit a voyage
         "steady": {"n": (11, 13), "share": (0.55, 0.68)},    # sailed most often: the biggest total
         "jackpot": {"n": (5, 6), "share": (0.35, 0.45), "once": (2.2, 3.0)},   # one great voyage, losses besides
         "bulk": {"n": (6, 7), "share": (0.15, 0.28)},        # the biggest sales, thinly paid
         "best": {"n": (4, 5)}}
# Ledger: a year's books with one cost far above the rest. Each remedy answers one line of the profit and loss.
LEDGER = {"id": "ledger-leak", "seed": 1857, "game_id": "practice-ledger-v1",
          "leaks": ("upkeep", "interest", "pa_fine", "robbed", "plundered", "wh_rent"), "shown": 4,
          "sales": (2000000, 6000000), "cost": (0.55, 0.7),   # the year's sales, and what that cargo cost as a share
          "leak": (0.35, 0.6),                                # the leak, as a share of the trading profit
          "second": (0.45, 0.65), "small": (0.06, 0.22),      # the other costs, as shares of the leak
          "dues": (0.02, 0.04)}
# Late game: a rank's worth of earned shares and a year's landings. Other houses already hold some of each port.
SHARES = {"id": "patron-shares", "seed": 1859, "game_id": "practice-shares-v1", "standing": 50.0,
          "ranks": ("senior_merchant", "merchant_prince", "taipan"),
          "ports": 5, "landed": (300000, 6000000), "close": 0.95, "fair": 0.6}  # shares of the best year's saving
# Tips: the Registrar's hot tip at home. Where it booms, and the two other courses, change each attempt.
TIPS = {"id": "tips-boom", "seed": 1861, "game_id": "practice-tips-v1", "standing": 50.0,
        "cheap": 0.7,                        # the price at home, against home's usual price
        "bird": 1.3,                         # one other port pays this much over its usual price today
        "silver_depths": 3.0, "hold_depths": 4.0, "max_waits": 2,
        "good_share": 0.8}                   # a load earning this share of the best load's profit is a good one
# Fleet: five merchantmen at home, more than the next run needs. Hulls, guns and the run change each attempt.
FLEET = {"id": "fleet-yard", "seed": 1858, "game_id": "practice-fleet-v1", "silver": 20000.0, "max_moves": 120,
         "ships": ("junk", "lorcha", "lorcha", "barque", "clipper", "barque"), "count": 5, "guns": (1, 3),
         "load": (0.4, 0.62), "want": (10, 14),   # share of the whole fleet's hold to carry, and guns to carry it with
         "saving": 0.15,                          # the cheapest fit saves at least this share of the opening bill
         "close": 1.05,                           # a bill within this of the cheapest is as good
         "names": ("Taeping", "Ariel", "Serica", "Lahloo", "Thermopylae")}
# Sea battles: one of three sightings, in each of which another opening choice is plainly best. The enemy is fixed
# by "seed"; the dice of the fight change with each attempt.
SEA = {"id": "sea-sighting", "silver": 200000.0, "trials": 150, "dest": "singapore", "standing": 50.0,
       "names": ("Taeping", "Ariel", "Serica", "Lahloo", "Thermopylae"),
       "plans": ("fight", "run", "retreat", "pay"),
       "scenes": ({"ship": "barque", "count": 2, "guns": 4, "fill": 0.15, "good": "silk", "kind": "pirates", "seed": 3},
                  {"ship": "lorcha", "count": 3, "guns": 1, "fill": 0.95, "good": "silk", "kind": "pirates", "seed": 22},
                  {"ship": "junk", "count": 5, "guns": 1, "fill": 0.95, "good": "silk", "kind": "lord", "seed": 14})}
SEA_CHOICES = ("fight", "run", "retreat", "pay", "pay_cargo", "pay_wu", "accept", "spare")
SEA_PLAN = {"pay_cargo": "pay", "pay_wu": "pay"}      # paying with cargo or on Madam Wu's books is still paying
# Trouble: the plea. Customs in a foreign port fine the house for contraband, a fine big enough for the jail's
# plea. Each scene makes another answer plainly cheapest once a month in the cell is counted: what the crew drinks,
# what spoils and what the fleet would have earned. "fine" is a share of the house's worth; silver aboard and rice
# are shares of the fine.
PLEA = {"id": "trouble-plea", "seed": 1865, "game_id": "practice-plea-v1", "standing": 50.0, "trials": 200,
        "ports": ("singapore", "manila", "calcutta"), "worth": (3000000, 6000000), "fine": (0.25, 0.4),
        "perishable": "rice",
        "scenes": ({"best": 0, "silver": (1.2, 1.6), "rice": (0.8, 1.2)},
                   {"best": 1, "silver": (0.8, 1.1), "rice": (0.3, 0.5)},
                   {"best": 3, "silver": (0.05, 0.1), "rice": (0.0, 0.0)})}
# Storms: one departure from home with a battered, loaded fleet. One course into each other sea.
GLASS = {"id": "storm-glass", "seed": 1864, "game_id": "practice-glass-v1", "standing": 50.0,
         "courses": ("shanghai", "singapore", "calcutta"),     # a near, a middling and a long run
         "levels": (1, 2, 3),                                  # fair, squalls and typhoon, dealt among them
         "ships": 3, "hull": (0.35, 0.6), "load": (0.7, 0.9), "silver": 50000.0}
GRADES = {"correct": "good", "more": "good", "less": "risky", "nothing": "disaster"}
MOVES = {"market-m3": {"sell": {"do", "qty"}, "sail": {"do"}, "finish": {"do"}},
         "market-m2": {"buy": {"do", "qty"}, "finish": {"do"}},
         "authority-desk": {"declare": {"do", "choice", "sealed"}, "plea": {"do", "months"}},
         "money-clock": {"loan": {"do", "op", "amount"}, "bank": {"do", "op", "amount"}, "month": {"do"}},
         "storm-glass": {"repair": {"do"}, "sail": {"do", "dest"}},
         "sea-sighting": {"sea": {"do", "choice"}},
         "trouble-plea": {"plea": {"do", "months"}},
         "tally-runs": {"back": {"do", "run"}},
         "ledger-leak": {"choose": {"do", "remedy"}},
         "patron-shares": {"place": {"do", "port"}, "take": {"do", "port"}, "done": {"do"}},
         "tips-boom": {"buy": {"do", "qty"}, "wait": {"do"}, "sail": {"do", "dest"}},
         "fleet-yard": {"lay_up": {"do", "index"}, "recall": {"do", "index"}, "buy_gun": {"do", "index"},
                        "sell_gun": {"do", "index"}, "done": {"do"}}}
OPS = {"loan": ("repay", "borrow"), "bank": ("deposit", "withdraw")}
PLEA_MONTHS = (0, 1, 3)             # what the game's plea offers (jail.offer_plea)
MAX_PRICE = 10 ** 7
BASES = {}                          # the preset's usual prices, for a request that names none
ONE_AT_A_TIME = threading.Lock()    # an attempt sets its cargo's price in the engine, which all requests share


class Refused(Exception):
    """A request the lesson does not allow. code is for the page; the text is for the log."""

    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


def load_preset(spec=M3):
    """Put the lesson's pinned rules into this process's engine. Raises if the preset does not fit the game."""
    with open(os.path.join(ROOT, "presets", spec["preset"]), encoding="utf-8") as f:
        preset = json.load(f)
    if preset.get("id") != spec["id"]:
        raise ValueError("preset {} is for lesson {}".format(spec["preset"], preset.get("id")))
    for good in preset["settings"]["goods"].values():
        good["enters"] = 0                       # tiers are off here, which would leave the luxuries out of play
    for port in spec["ports"] + (DESK["port"],):  # which cargo is offered is the table's rule (manual_feed)
        preset["settings"]["ports"][port]["forbidden"] = []
    # A pirate misjudging the hold would change the price by chance; the sighting lesson leaves it out.
    rules = preset["settings"]["rules"]
    rules["battle"] = dict(rules.get("battle") or {}, lowball=False, interactive=True, parley=True)
    # A crew hiding cargo would change what a ruling costs by chance; the desk lesson leaves it out.
    rules = preset["settings"]["rules"]
    rules["hide"] = dict(rules.get("hide") or {}, enabled=False)
    cfg, errors = config.validate(dict(config.defaults(), **preset["settings"]))
    if errors:
        raise ValueError("preset {} does not fit this game: {}".format(spec["preset"], "; ".join(errors[:3])))
    cfg["content"]["rating"] = "historical"      # names are chosen per request; the numbers never depend on it
    engine.configure(cfg, strings.resolve(cfg, config.load_lang("en")))
    family = dict(cfg, content=dict(cfg["content"], rating="family"))
    WORDS.update(house=dict(engine.TEXT), family=strings.resolve(family, config.load_lang("en")))
    ODDS.clear()
    BASES.update({k: v["base"] for k, v in engine.GOODS.items()})
    return preset["version"]


def fresh(good, base, qty, spec=M3):
    """A throwaway game at the lesson's opening: this cargo at this usual price in both ports."""
    engine.GOODS[good]["base"] = base
    g = engine.Game(seed=spec["seed"])
    g.s["game_id"] = spec["game_id"]             # a new game's id is made from the clock, and some dice use it
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={},
               purse_lift={port: {good: 1.0} for port in spec["ports"]})
    for port in spec["ports"]:
        engine.PORTS[port]["mods"].pop(good, None)
        g.s["prices"][port][good] = base
    p.update(port=spec["ports"][0], cargo={good: qty},
             basis={good: float(max(1, round(base * spec["paid_share"])))}, cash=0.0, customs=None)
    p["rep"] = {port: spec["standing"] for port in engine.PORTS}
    return g, pid, p


def sell(g, pid, p, good, qty):
    """One sale through the game's own sell action, with what the dealers' purse took from it."""
    port = p["port"]
    mid, left = g.s["prices"][port][good], g.purse_left(port, good)
    _total, end = g.quote(p, good, qty, "sell")
    worth = int(math.floor(qty * (mid + end) / 2 * (1 - g.spread(p, port))))    # at the dealers' prices
    before = p["cash"]
    g.act(pid, {"type": "sell", "good": good, "qty": qty})
    paid = int(p["cash"] - before)
    return {"port": port, "qty": qty, "worth": worth, "paid": paid, "lost": max(0, worth - paid),
            "over": int(max(0, math.ceil(worth - left))), "average": round(paid / float(qty), 2)}


def max_in_purse(port, good, base, spec=M3):
    """The most units one opening sale in a port can be without running past the purse."""
    g, _pid, p = fresh(good, base, 0, spec)
    p["port"] = port
    mid, left = g.s["prices"][port][good], g.purse_left(port, good)
    low, high = 0, 20 * int(engine.GOODS[good]["depth"])
    while low < high:
        qty = (low + high + 1) // 2
        end = g.quote(p, good, qty, "sell")[1]
        if math.floor(qty * (mid + end) / 2 * (1 - g.spread(p, port))) <= left:
            low = qty
        else:
            high = qty - 1
    return low


def deal(good, base, spec=M3):
    """This cargo's lot, sized so one port cannot pay for all of it and two can, with the first-port sizes
    that leave a remainder the second port can pay in full."""
    first, second = (max_in_purse(port, good, base, spec) for port in spec["ports"])
    target = spec["lot_share"] * (first + second)
    step = 10 ** max(0, len(str(int(target))) - 2)          # a round number: two leading figures
    qty = int(round(target / step)) * step
    if not first < qty <= first + second:
        qty = int(target)
    return {"good": good, "base": base, "qty": qty,
            "better": {"first_from": max(0, qty - second), "first_to": min(qty, first)}}


def grade(sales, aboard, spec=M3):
    worth = sum(s["worth"] for s in sales)
    lost = sum(s["lost"] for s in sales)
    share = lost / float(worth) if worth else 0.0
    if lost > 0:
        word = "risky" if share <= spec["risky_up_to"] else "disaster"
    else:
        word = "unfinished" if aboard else "good"
    return {"grade": word, "lost_share": round(share, 6)}


def view(g, p, good, family, spec=M3):
    """What the page needs to draw the bar and work out a quote."""
    port = p["port"]
    item, m = engine.GOODS[good], engine.R["market"]
    return {"port": port, "port_name": engine.PORTS[port]["name"], "next_port_name":
            engine.PORTS[spec["ports"][1]]["name"], "good": good,
            "good_name": (item.get("family_name") if family else None) or item["name"],
            "base": engine.GOODS[good]["base"], "price": g.s["prices"][port][good],
            "aboard": p["cargo"].get(good, 0), "paid_each": p["basis"].get(good, 0),
            "cash": int(p["cash"]), "spread": g.spread(p, port), "impact": m["impact"], "depth": item["depth"],
            "purse_left": g.purse_left(port, good), "purse_size": g.purse_size(port, good),
            "purse_over": m["purse_over"], "avg_amber": m["avg_amber"], "avg_red": m["avg_red"]}


def check_moves(moves, lesson=M3["id"]):
    if not isinstance(moves, list):
        raise Refused("moves", "moves is not a list")
    if len(moves) > (FLEET["max_moves"] if lesson == FLEET["id"] else MAX_MOVES):
        raise Refused("too_many", "more than {} moves".format(MAX_MOVES))
    for move in moves:
        kind = move.get("do") if isinstance(move, dict) else None
        allowed = MOVES[lesson].get(kind) if isinstance(kind, str) else None
        if allowed is None or set(move) != allowed:
            raise Refused("move", "not one of this lesson's moves: {!r}".format(move)[:200])
        if "qty" in allowed and (type(move["qty"]) is not int or move["qty"] <= 0):
            raise Refused("quantity", "bad quantity: {!r}".format(move["qty"])[:200])
        if "sealed" in allowed and (move["choice"] not in engine.Game.PAY_DESK or type(move["sealed"]) is not bool):
            raise Refused("move", "not a declaration: {!r}".format(move)[:200])
        if kind == "sea" and move["choice"] not in SEA_CHOICES:
            raise Refused("move", "not a battle choice: {!r}".format(move)[:200])
        if "index" in allowed and (type(move["index"]) is not int or not 0 <= move["index"] < FLEET["count"]):
            raise Refused("move", "no such ship: {!r}".format(move)[:200])
        if "run" in allowed and (type(move["run"]) is not int or not 0 <= move["run"] < 4):
            raise Refused("move", "not a run: {!r}".format(move)[:200])
        if "remedy" in allowed and move["remedy"] not in LEDGER["leaks"]:
            raise Refused("move", "not a remedy: {!r}".format(move)[:200])
        if "port" in allowed and not isinstance(move["port"], str):
            raise Refused("move", "not a port: {!r}".format(move)[:200])
        if "dest" in allowed and lesson == TIPS["id"] and not isinstance(move["dest"], str):
            raise Refused("move", "not a port: {!r}".format(move)[:200])
        if "dest" in allowed and lesson == GLASS["id"] and move["dest"] not in GLASS["courses"]:
            raise Refused("move", "not one of this lesson's courses: {!r}".format(move)[:200])
        if "op" in allowed and (move["op"] not in OPS[kind] or type(move["amount"]) is not int
                                or not 0 < move["amount"] <= MAX_SILVER):
            raise Refused("move", "not a payment this lesson makes: {!r}".format(move)[:200])
        if "months" in allowed and (type(move["months"]) is not int or move["months"] not in PLEA_MONTHS):
            raise Refused("move", "not one of the plea's choices: {!r}".format(move)[:200])


def cargo_of(request, spec=M3):
    good = request.get("good", spec["good"])
    if not isinstance(good, str) or good not in engine.GOODS:
        raise Refused("good", "unknown cargo: {!r}".format(good)[:200])
    base = request.get("base", BASES[good])
    if type(base) not in (int, float) or not 0 < base <= MAX_PRICE:
        raise Refused("base", "bad usual price: {!r}".format(base)[:200])
    return good, float(base)


def attempt(request, version=1):
    """Replay one attempt of either lesson. Returns the reply for the page; raises Refused."""
    lesson = request.get("lesson") if isinstance(request, dict) else None
    spec = next((s for s in (M3, M2, DESK, MONEY, GLASS, SEA, FLEET, TIPS, SHARES, LEDGER, TALLY, PLEA) if s["id"] == lesson), None)
    if spec is None:
        raise Refused("lesson", "unknown lesson")
    moves = request.get("moves", [])
    check_moves(moves, lesson)
    family = request.get("family") is True
    if spec is TALLY:
        with ONE_AT_A_TIME:
            return replay_tally(visit_of(request), moves, family, spec, version)
    if spec is LEDGER:
        with ONE_AT_A_TIME:
            return replay_ledger(visit_of(request), moves, spec, version)
    if spec is SHARES:
        with ONE_AT_A_TIME:
            return replay_shares(visit_of(request), moves, spec, version)
    if spec is FLEET:
        with ONE_AT_A_TIME:
            return replay_fleet(visit_of(request), moves, spec, version)
    if spec is PLEA:
        with ONE_AT_A_TIME:
            return replay_plea(visit_of(request), moves, family, spec, version)
    if spec is SEA:
        with ONE_AT_A_TIME:
            with worded(family):
                return replay_sea(visit_of(request), moves, spec, version)
    if spec is GLASS:
        with ONE_AT_A_TIME:
            return replay_glass(visit_of(request), moves, spec, version)
    if spec is MONEY:
        with ONE_AT_A_TIME:
            return replay_money(visit_of(request), moves, spec, version)
    good, base = cargo_of(request)
    if spec is DESK:
        with ONE_AT_A_TIME:
            return replay_desk(good, base, visit_of(request), moves, family, spec, version)
    if spec is TIPS:
        with ONE_AT_A_TIME:
            with worded(family):
                return replay_tip(good, base, visit_of(request), moves, family, spec, version)
    run = replay if spec is M3 else replay_order
    with ONE_AT_A_TIME:
        holds = {k: ship["hold"] for k, ship in engine.SHIPS.items()}
        try:
            return run(good, base, moves, family, request.get("show") is True, spec, version)
        finally:                                  # the buying lesson resizes a hold; other lessons use the pinned one
            for k, hold in holds.items():
                engine.SHIPS[k]["hold"] = hold


def visit_of(request):
    visit = request.get("visit", 1)
    if type(visit) is not int or not 0 < visit <= 10 ** 6:
        raise Refused("visit", "bad visit: {!r}".format(visit)[:200])
    return visit


# ---------------------------------------------------------------- the tally: the runs --
def voyages_of(rng, n, total):
    """n voyages of about the same size that add up to total."""
    weights = [rng.uniform(0.8, 1.2) for _n in range(n)]
    out = [int(total * w / sum(weights)) for w in weights]
    out[-1] += total - sum(out)
    return out


def tally_record(visit, spec=TALLY):
    """Four runs, dealt in a random order: [{good, from, to, voyages (profits), sales, kind}]."""
    rng = random.Random("tally:{}".format(visit))
    top = rng.randrange(spec["average"][0], spec["average"][1], 1000)
    runs = []
    for kind in ("best", "steady", "jackpot", "bulk"):
        s = spec[kind]
        n = rng.randint(*s["n"])
        average = top if kind == "best" else int(top * rng.uniform(*s["share"]))
        if kind == "jackpot":
            once = int(top * rng.uniform(*s["once"]))
            losses = [-int(top * rng.uniform(0.15, 0.35)) for _n in range(2)]
            rest = voyages_of(rng, n - 3, average * n - once - sum(losses))
            voyages = rest + losses + [once]
            rng.shuffle(voyages)
        else:
            voyages = voyages_of(rng, n, average * n)
        sales = sum(abs(v) for v in voyages) * (rng.uniform(40, 55) if kind == "bulk" else rng.uniform(2.2, 3.2))
        runs.append({"kind": kind, "voyages": voyages, "sales": int(sales)})
    # Sailed so often that its total beats the best run's, whatever was drawn.
    best, steady = runs[0], runs[1]
    while sum(steady["voyages"]) <= 1.15 * sum(best["voyages"]):
        steady["voyages"].append(sum(steady["voyages"]) // len(steady["voyages"]))
    ports = sorted(engine.PORTS)
    for run, good in zip(runs, rng.sample(sorted(k for k in engine.GOODS if int(engine.GOODS[k].get("enters", 0) or 0) < 1), 4)):
        sold = [k for k in ports if engine.sold_here(k, good)]
        run["from"], run["to"] = rng.sample(sold if len(sold) > 1 else ports, 2)
        run["good"] = good
    rng.shuffle(runs)
    return runs


def replay_tally(visit, moves, family, spec, version):
    if len(moves) > 1:
        raise Refused("over", "one run is backed")
    runs = tally_record(visit, spec)
    name = lambda g: (engine.GOODS[g].get("family_name") if family else None) or engine.GOODS[g]["name"]
    rows = [{"run": i, "good": r["good"], "good_name": name(r["good"]), "from": r["from"], "to": r["to"],
             "voyages": len(r["voyages"]), "sales": r["sales"], "profit": sum(r["voyages"]), "best": max(r["voyages"]),
             "losses": sum(v < 0 for v in r["voyages"])} for i, r in enumerate(runs)]
    view = {"visit": visit, "runs": rows}
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "done": bool(moves)}
    if moves:
        average = lambda row: int(round(row["profit"] / float(row["voyages"])))
        ranked = sorted(rows, key=average, reverse=True)
        chosen = rows[moves[0]["run"]]
        grade_word = "good" if chosen is ranked[0] else "risky" if chosen is ranked[1] else "disaster"
        out.update(ranked=[{"run": r["run"], "average": average(r)} for r in ranked], result={
            "grade": grade_word, "chosen": chosen["run"], "best": ranked[0]["run"],
            "chosen_average": average(chosen), "best_average": average(ranked[0])})
    return out


# ---------------------------------------------------------------- ledger: the leak --
def open_ledger(visit, spec=LEDGER):
    """A throwaway house with a year written into its books by the game's own pen: (game, player, the remedies
    on offer, dearest first)."""
    rng = random.Random("ledger:{}".format(visit))
    g = engine.Game(seed=spec["seed"] + visit)
    g.s["game_id"] = "{}-{}".format(spec["game_id"], visit)
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={}, turn=11)
    ship = engine.SHIPS["barque"]
    p.update(port=engine.HOME, home=engine.HOME, cargo={}, basis={}, customs=None, books=None,
             cash=float(rng.randrange(100000, 900000, 5000)), bank=float(rng.randrange(0, 600000, 5000)),
             debt=float(rng.randrange(50000, 500000, 5000)),
             ships=[dict(p["ships"][0], type="barque", hull=ship["hull"], guns=rng.randint(2, 6), cannons=0)
                    for _n in range(rng.randint(3, 5))])
    sales = rng.randrange(spec["sales"][0], spec["sales"][1], 10000)
    cost = int(sales * rng.uniform(*spec["cost"]))
    leak = int((sales - cost) * rng.uniform(*spec["leak"]))
    remedies = rng.sample(spec["leaks"], spec["shown"])
    sizes = [leak, int(leak * rng.uniform(*spec["second"]))]
    sizes += [int(leak * rng.uniform(*spec["small"])) for _n in remedies[2:]]
    for key, amount in [("sales", sales), ("cost", -cost), ("dues", -int(sales * rng.uniform(*spec["dues"])))] \
            + [(k, -a) for k, a in zip(remedies, sizes)]:
        g._book(p, key, amount)
    return g, p, sorted(remedies, key=lambda k: g._books(p)["year"][k])


def grade_leak(choice, ranked):
    return "good" if choice == ranked[0] else "risky" if choice == ranked[1] else "disaster"


def replay_ledger(visit, moves, spec, version):
    g, p, ranked = open_ledger(visit, spec)
    if len(moves) > 1:
        raise Refused("over", "one remedy to a year")
    lines = g.books_view(p)["year"]
    goods = g.goods_value(p)
    fleet = sum(engine.ship_value(s) for s in p["ships"])
    balance = {"cash": int(p["cash"]), "bank": int(p["bank"]), "cargo": int(goods), "fleet": int(fleet),
               "debt": int(p["debt"]), "worth": int(g.worth(p))}
    offered = list(ranked)
    random.Random("ledger-order:{}".format(visit)).shuffle(offered)
    view = {"visit": visit, "port": p["port"], "ships": len(p["ships"]), "lines": lines, "balance": balance,
            "remedies": offered}
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "done": bool(moves)}
    if moves:
        choice = moves[0]["remedy"]
        if choice not in ranked:
            raise Refused("move", "not one of this year's remedies: {!r}".format(choice)[:200])
        out.update(ranked=[{"remedy": k, "amount": int(-lines[k])} for k in ranked], result={
            "grade": grade_leak(choice, ranked), "chosen": choice, "best": ranked[0],
            "chosen_amount": int(-lines[choice]), "best_amount": int(-lines[ranked[0]]),
            "net": int(sum(lines.values()))})
    return out


# ---------------------------------------------------------------- late game: the patron's shares --
def open_shares(visit, spec=SHARES):
    """A throwaway game for a ranked house: (game, player id, player, {port: a year's landed cargo}, ports shown).
    The home port lands the most and charges nothing; the dearest rate is not the biggest bill."""
    rng = random.Random("shares:{}".format(visit))
    g = engine.Game(seed=spec["seed"] + visit)
    g.s["game_id"] = "{}-{}".format(spec["game_id"], visit)
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    rival = g.pid_for_token(g.join("Rival", "Rival House"))
    p = g.s["players"][pid]
    ids = [r["id"] for r in engine.CFG["ranks"]]
    rank = rng.choice(spec["ranks"])
    p.update(port=engine.HOME, home=engine.HOME, rank_id=rank, customs=None, ready=False, tax_holiday=0,
             share_earned=min(g.share_cap(), g._rank_shares(ids.index(rank))), share_paid={})
    p["rep"] = {k: spec["standing"] for k in engine.PORTS}
    g.s.update(phase="port", tax_rates={}, shares={}, patrons={})
    taxed = [k for k in engine.PORTS if k != engine.HOME and g.tax_rate(k) > 0]
    per = int(engine.R["estates"]["shares_per_port"])
    low, high = spec["landed"]
    while True:
        ports = rng.sample(taxed, spec["ports"])
        landed = {k: rng.randrange(low, high, 50000) for k in ports}
        bills = {k: landed[k] * g.tax_rate(k) for k in ports}
        order = sorted(ports, key=lambda k: -bills[k])
        dearest = max(ports, key=g.tax_rate)
        if order[0] != dearest and len(set(round(b) for b in bills.values())) == len(ports) \
                and bills[order[0]] > 1.15 * bills[order[1]]:
            break
    # The biggest bill cannot take every share, so the rest have to go somewhere.
    left = {k: rng.randint(2, per) for k in ports}
    left[order[0]] = rng.randint(1, max(1, p["share_earned"] - 1))
    g.s["shares"] = {k: {rival: per - left[k]} for k in ports if per > left[k]}
    landed[engine.HOME] = rng.randrange(int(high), int(high * 1.5), 50000)
    return g, pid, p, landed, [engine.HOME] + ports


def share_saving(g, p, port, landed, count=None):
    """A year's tax saved in a port by the shares held there (or by count of them)."""
    if g.home_free(p, port):
        return 0.0
    cut = g.share_cut(p, port) if count is None else min(1.0, count * float(engine.R["estates"]["share_cut"]))
    return landed * g.tax_rate(port) * cut


def best_shares(g, p, landed, ports):
    """({port: shares}, tax saved a year): every share where one saves the most, as far as each port has room."""
    free, best, saved = p["share_earned"], {}, 0.0
    for port in sorted(ports, key=lambda k: -(0 if g.home_free(p, k) else landed[k] * g.tax_rate(k))):
        room = int(engine.R["estates"]["shares_per_port"]) - sum(g._share_book(port).values()) + g.shares_held(p, port)
        n = 0 if g.home_free(p, port) else min(free, room)
        if n:
            best[port], free = n, free - n
            saved += share_saving(g, p, port, landed[port], n)
    return best, saved


def grade_shares(saved, best, spec=SHARES):
    return "good" if saved >= spec["close"] * best else "risky" if saved >= spec["fair"] * best else "disaster"


def replay_shares(visit, moves, spec, version):
    g, pid, p, landed, ports = open_shares(visit, spec)
    want, best_saved = best_shares(g, p, landed, ports)
    done = False
    for move in moves:
        if done:
            raise Refused("over", "a move after the placements were sealed")
        if move["do"] == "done":
            done = True
            continue
        if move["port"] not in ports:
            raise Refused("move", "not one of this attempt's ports: {!r}".format(move["port"])[:200])
        p["port"] = move["port"]                     # at the table a share is placed in the port the fleet is in
        try:
            g.act(pid, {"type": "shares", "op": "buy" if move["do"] == "place" else "sell", "n": 1})
        except engine.GameError as e:
            raise Refused("shares", str(e))
        p = g.s["players"][pid]
    p["port"] = engine.HOME
    per = int(engine.R["estates"]["shares_per_port"])
    rows = []
    for port in ports:
        here, held = g.shares_held(p, port), sum(g._share_book(port).values())
        rows.append({"port": port, "landed": landed[port], "rate": round(g.tax_rate(port), 6), "home": g.home_free(p, port),
                     "here": here, "left": per - held, "total": per, "patron": g.patron_of(port) == pid,
                     "can_place": per > held and g.shares_free(p) > 0, "can_take": here > 0})
    rank = next(r["title"] for r in engine.CFG["ranks"] if r["id"] == p["rank_id"])
    view = {"visit": visit, "rank": rank, "earned": g.shares_earned(p), "free": g.shares_free(p),
            "cut": float(engine.R["estates"]["share_cut"]), "ports": rows}
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "done": done}
    if done:
        saved = sum(share_saving(g, p, k, landed[k]) for k in ports)
        table = [{"port": k, "bill": int(round(0 if g.home_free(p, k) else landed[k] * g.tax_rate(k))),
                  "mine": g.shares_held(p, k), "best": want.get(k, 0)} for k in ports]
        out.update(table=table, result={
            "grade": grade_shares(saved, best_saved, spec), "saved": int(round(saved)), "best": int(round(best_saved)),
            "placed": g.shares_total(p), "earned": g.shares_earned(p),
            "at_home": g.shares_held(p, engine.HOME)})
    return out


# ---------------------------------------------------------------- tips: the hot tip --
def open_tip(good, base, visit, spec=TIPS):
    """A throwaway game at home with an empty hold and silver, and this attempt's tip: (game, player id, player,
    {"port": where it booms, "mult": how high, "months": how long, unsaid, "courses": three ports})."""
    rng = random.Random("tip:{}".format(visit))
    engine.GOODS[good]["base"] = base
    g = engine.Game(seed=spec["seed"] + visit)
    g.s["game_id"] = "{}-{}".format(spec["game_id"], visit)
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={}, forecasts=[])
    home = engine.HOME
    ports = [k for k in engine.PORTS if k != home and engine.sold_here(k, good)]
    courses = rng.sample(ports, 3)
    boom, bird = courses[0], courses[1]
    for port in [home] + courses:
        engine.PORTS[port]["mods"].pop(good, None)
        g.s["prices"][port][good] = base
    g.s["prices"][home][good] = base * spec["cheap"]
    g.s["prices"][bird][good] = base * spec["bird"]
    g.s["purse_lift"] = {port: {good: 1.0} for port in [home] + courses}
    r = engine.R["registrar"]
    low, high = float(r["hot_min"]), float(r["hot_max"])
    tip = {"port": boom, "mult": round(rng.uniform(low, high), 4), "months": rng.randint(*g._hot_span()),
           "after": rng.uniform(1.0, max(1.0, float(r.get("hot_after_max", 1.5)))), "line": rng.randrange(10),
           "courses": rng.sample(courses, 3)}
    depth = engine.GOODS[good]["depth"]
    ship = dict(p["ships"][0], guns=0, cannons=0)
    engine.SHIPS[ship["type"]]["hold"] = round_two(spec["hold_depths"] * depth)
    p.update(port=home, home=home, ships=[ship], cargo={}, basis={}, cash=0.0, customs=None)
    p["rep"] = {k: spec["standing"] for k in engine.PORTS}
    p["cash"] = float(g.quote(p, good, round_two(spec["silver_depths"] * depth), "buy")[0])
    return g, pid, p, tip


def sale_there(g, p, good, qty, dest, price, lift):
    """What qty fetches in dest at this price, the dealers' purse sized for how far above usual it is."""
    here, was = p["port"], g.s["prices"][dest][good]
    kept = g.s["purse_lift"].get(dest)
    p["port"], g.s["prices"][dest][good], g.s["purse_lift"][dest] = dest, price, {good: lift}
    try:
        return g.quote(p, good, qty, "sell")[0] if qty else 0
    finally:
        p["port"], g.s["prices"][dest][good], g.s["purse_lift"][dest] = here, was, kept


def best_load(good, base, visit, spec=TIPS):
    """(units, profit) of the single buy that earns most when sailed straight into the boom."""
    g, _pid, p, tip = open_tip(good, base, visit, spec)
    most = min(g.capacity(p), int(spec["silver_depths"] * engine.GOODS[good]["depth"]) + 1)
    best = (0, 0)
    for step in range(1, 201):
        qty = most * step // 200
        cost = g.quote(p, good, qty, "buy")[0] if qty else 0
        if cost > p["cash"]:
            break
        gain = sale_there(g, p, good, qty, tip["port"], base * tip["mult"], tip["mult"]) - cost
        if gain > best[1]:
            best = (qty, gain)
    return best


def grade_tip(right_port, waited, gain, best, spec=TIPS):
    if not right_port or gain is None:
        return "disaster"
    return "good" if not waited and gain >= spec["good_share"] * best else "risky"


def replay_tip(good, base, visit, moves, family, spec, version):
    best_qty, best_gain = best_load(good, base, visit, spec)
    g, pid, p, tip = open_tip(good, base, visit, spec)
    home = p["port"]
    paid, waited, dest = 0, 0, None
    for move in moves:
        if dest:
            raise Refused("over", "a move after she sailed")
        if move["do"] == "buy":
            qty = move["qty"]
            if qty > g.capacity(p) - g.used(p) or g.quote(p, good, qty, "buy")[0] > p["cash"]:
                raise Refused("quantity", "more than the hold or the silver allows")
            before = p["cash"]
            g.act(pid, {"type": "buy", "good": good, "qty": qty})
            p = g.s["players"][pid]
            paid += int(before - p["cash"])
        elif move["do"] == "wait":
            if waited >= spec["max_waits"]:
                raise Refused("wait", "no more months to wait")
            waited += 1
        else:
            if move["dest"] not in tip["courses"]:
                raise Refused("move", "not one of this attempt's courses: {!r}".format(move["dest"])[:200])
            dest = move["dest"]
    item, m = engine.GOODS[good], engine.R["market"]
    name = lambda k: engine.PORTS[k]["name"]
    good_name = (item.get("family_name") if family else None) or item["name"]
    aboard = p["cargo"].get(good, 0)
    view = {"visit": visit, "port": home, "port_name": name(home), "good": good, "good_name": good_name,
            "base": item["base"], "price": g.s["prices"][home][good], "aboard": aboard,
            "paid_each": p["basis"].get(good, 0), "cash": int(p["cash"]), "capacity": g.capacity(p),
            "spread": g.spread(p, home), "impact": m["impact"], "depth": item["depth"],
            "purse_left": g.purse_left(home, good), "purse_size": g.purse_size(home, good),
            "purse_over": m["purse_over"], "avg_amber": m["avg_amber"], "avg_red": m["avg_red"],
            "waited": waited, "max_waits": spec["max_waits"], "tip_port": tip["port"],
            "tip_text": engine.tx("l.registrar_hot.{}".format(tip["line"]), goods=good_name, where=name(tip["port"]),
                                  port=name(home), home=name(home), when=engine.tx("l.when.next")),
            "courses": [{"port": k, "price": int(round(g.s["prices"][k][good]))} for k in tip["courses"]]}
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "done": bool(dest)}
    if dest:
        right = dest == tip["port"]
        running = right and waited < tip["months"]          # she lands as a ship that sailed at once arrives
        if running:
            price, lift = base * tip["mult"], tip["mult"]
        else:
            price, lift = (base * tip["after"] if right else g.s["prices"][dest][good]), 1.0
        sale = sale_there(g, p, good, aboard, dest, price, lift)
        # Graded on the move, not the luck: what the load would earn if the boom still runs where it was promised.
        gain = sale_there(g, p, good, aboard, tip["port"], base * tip["mult"], tip["mult"]) - paid if aboard else None
        low, high = g._hot_span()
        out["result"] = {
            "grade": grade_tip(right, waited, gain, best_gain, spec), "dest": dest, "tip_port": tip["port"],
            "waited": waited, "qty": aboard, "paid": paid, "sale": sale, "profit": sale - paid, "running": running,
            "promised": gain or 0, "best_qty": best_qty, "best_profit": best_gain,
            "chances": [round(max(0, min(1.0, (high - late) / float(high - low + 1))), 4) for late in range(3)]}
    return out


# ---------------------------------------------------------------- fleet: the yard --
def cheapest_fit(g, p, ships, need, want):
    """(wage bill, the ships that sail) at its lowest: every way of laying some of the fleet up, the sailing
    ships carrying just the guns asked for."""
    f = engine.R["fleet"]
    best = None
    for pick in range(1, 2 ** len(ships)):
        sail = [s for i, s in enumerate(ships) if pick >> i & 1]
        rest = [s for i, s in enumerate(ships) if not pick >> i & 1]
        mounts = sum(engine.SHIPS[s["type"]]["slots"] for s in sail)
        hold = sum(engine.SHIPS[s["type"]]["hold"] for s in sail) - engine.gun_hold() * want
        if mounts < want or hold < need:
            continue
        armed = [dict(s, guns=0) for s in sail]
        armed[0]["guns"] = want                       # the bill is the same however the guns are shared
        bill = g.upkeep(dict(p, ships=armed, laid_up=rest))
        if best is None or bill < best[0]:
            best = (bill, [s["name"] for s in sail])
    return best


def open_fleet(visit, spec=FLEET):
    """A throwaway game at home with five merchantmen, and a run and a number of guns they can be fitted to."""
    rng = random.Random("fleet:{}".format(visit))
    g = engine.Game(seed=spec["seed"] + visit)
    g.s["game_id"] = "{}-{}".format(spec["game_id"], visit)
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={})
    start = dict(p["ships"][0])
    while True:
        ships = [dict(start, type=t, name=spec["names"][i], hull=engine.SHIPS[t]["hull"], guns=rng.randint(*spec["guns"]),
                      cannons=0) for i, t in enumerate(rng.sample(spec["ships"], spec["count"]))]
        p.update(port=engine.HOME, home=engine.HOME, cargo={}, basis={}, cash=spec["silver"], customs=None,
                 ships=ships, laid_up=[], ready=False)
        whole = sum(engine.ship_hold(s) for s in ships)
        need = int(round(whole * rng.uniform(*spec["load"]) / 10.0)) * 10
        want = rng.randint(*spec["want"])
        best = cheapest_fit(g, p, ships, need, want)
        if best and best[0] <= (1 - spec["saving"]) * g.upkeep(p):
            return g, pid, p, {"need": need, "want": want, "bill": g.upkeep(p), "best": best}


def grade_fleet(meets, bill, best, spec=FLEET):
    return "disaster" if not meets else "good" if bill <= best * spec["close"] else "risky"


def replay_fleet(visit, moves, spec, version):
    g, pid, p, start = open_fleet(visit, spec)
    order = [s["name"] for s in p["ships"]]
    done = False
    for move in moves:
        if done:
            raise Refused("over", "a move after the month was settled")
        if move["do"] == "done":
            done = True
            continue
        # The page names a ship by her place in the opening list; the game by her place in its own two lists.
        name = order[move["index"]]
        where = p.get("laid_up", []) if move["do"] == "recall" else p["ships"]
        at = next((i for i, s in enumerate(where) if s["name"] == name), None)
        if at is None:
            raise Refused("yard", "{} is not there to {}".format(name, move["do"]))
        try:
            g.act(pid, {"type": move["do"], "index": at})
        except engine.GameError as e:
            raise Refused("yard", str(e))
        p = g.s["players"][pid]
    mult, rate = g.upkeep_rank_mult(p), float(engine.R["fleet"]["laid_up_wage"])
    sailing = {s["name"]: s for s in p["ships"]}
    every = dict(sailing, **{s["name"]: s for s in p.get("laid_up") or ()})
    ships = []
    for index, name in enumerate(order):
        s, laid = every[name], name not in sailing
        kind, wage = engine.SHIPS[s["type"]], g.ship_wage(s) * mult
        last = len(p["ships"]) <= 1
        ships.append({"index": index, "name": name, "type": s["type"], "kind": kind["name"], "laid": laid,
                      "guns": s["guns"], "slots": kind["slots"], "hold": engine.ship_hold(s), "full_hold": kind["hold"],
                      "wage": int(round(wage)), "laid_wage": int(round(wage * rate)),
                      "can_lay_up": not laid and not last,
                      "can_arm": not laid and s["guns"] < kind["slots"] and p["cash"] >= engine.R["fleet"]["gun_price"],
                      "can_disarm": not laid and s["guns"] > 0})
    hold, guns, bill = g.capacity(p), g.guns(p), g.upkeep(p)
    view = {"visit": visit, "port": p["port"], "silver": int(p["cash"]), "need": start["need"], "want": start["want"],
            "hold": hold, "guns": guns, "bill": bill, "opening": start["bill"], "ships": ships,
            "gun_price": engine.R["fleet"]["gun_price"], "laid_rate": rate}
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "done": done}
    if done:
        best_bill, best_ships = start["best"]
        meets = hold >= start["need"] and guns >= start["want"]
        out["result"] = {"grade": grade_fleet(meets, bill, best_bill, spec), "meets": meets, "bill": bill,
                         "opening": start["bill"], "saved": (start["bill"] - bill) * 12, "hold": hold, "guns": guns,
                         "best": best_bill, "best_ships": best_ships}
    return out


# ---------------------------------------------------------------- sea battles: the sighting --
WORDS, ODDS = {}, {}          # the engine's wording for each rating; each sighting's table, once worked out


@contextlib.contextmanager
def worded(family):
    """The engine's own captions and spoken lines in the screen's rating, for one request."""
    engine.TEXT.clear()
    engine.TEXT.update(WORDS["family" if family else "house"])
    try:
        yield
    finally:
        engine.TEXT.clear()
        engine.TEXT.update(WORDS["house"])


def open_sea(scene, dice, spec=SEA):
    """A throwaway game whose fleet has just sighted the enemy, with this attempt's dice for the fight."""
    g = engine.Game(seed=1000 + scene["seed"])
    g.s["game_id"] = "sea-{}".format(scene["seed"])
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={})
    ship, good = engine.SHIPS[scene["ship"]], scene["good"]
    fleet = [dict(p["ships"][0], type=scene["ship"], name=spec["names"][i], hull=ship["hull"], guns=scene["guns"], cannons=0)
             for i in range(scene["count"])]
    qty = int(scene["count"] * (ship["hold"] - engine.gun_hold() * scene["guns"]) * scene["fill"])
    p.update(port=engine.HOME, home=engine.HOME, cash=spec["silver"], bank=0.0, debt=0.0, customs=None, protect=0, fame=0,
             ships=fleet, cargo={good: qty}, basis={good: float(engine.GOODS[good]["base"])}, orders="fight", log=[],
             voy={"dest": spec["dest"], "origin": engine.HOME})
    p["rep"] = {k: spec["standing"] for k in engine.PORTS}
    enemy = g._muster(p, scene["kind"], spec["dest"])
    g.s["sea"] = {"present": [pid], "news": []}
    g._battle_open(p, enemy["n"], scene["kind"], enemy)
    p["battle"]["seed"] = random.Random("sea-dice:{}".format(dice)).getrandbits(48)
    return g, pid, p


def sea_worth(g, p):
    """Silver, cargo at its usual price, and the fleet as it would sell, less what mending it costs."""
    f = engine.R["fleet"]
    total = p["cash"] + p["bank"] - p["debt"] + sum(q * engine.GOODS[k]["base"] for k, q in p["cargo"].items())
    for sh in p["ships"]:
        ship = engine.SHIPS[sh["type"]]
        total += ship["price"] * f["ship_resale"] + sh["guns"] * f["gun_price"] * f["gun_resale"]
        total -= (ship["hull"] - sh["hull"]) * (f["repair_base"] + ship["price"] / float(f["repair_price_div"]))
    return total


def sea_choose(g, p, choice):
    """One choice, refused as the table would refuse it (engine._act_sea), without sailing on."""
    b = p["battle"]
    way = {"pay": "can_pay", "pay_cargo": "can_cargo", "pay_wu": "can_wu"}.get(choice)
    if ((way and (b["stage"] != "parley" or not g.toll_plan(p, b["price"])[way]))
            or (choice == "fight" and not g.firepower(p))
            or (choice == "spare" and not g.can_spare(b))
            or (choice == "accept" and not g.battle_offer(p, b))):
        raise Refused("choice", "{!r} is not open now".format(choice))
    g._battle_step(p, choice)


def sea_table(index, spec=SEA):
    """Each opening choice kept to over many fights: the average result, the worst in ten and how often a ship
    is lost. Where a plan is no longer open (paying after the first shot, fighting with every gun gone) the fleet runs."""
    if index not in ODDS:
        scene, rows = spec["scenes"][index], []
        for plan in spec["plans"]:
            nets, losses = [], 0
            for trial in range(spec["trials"]):
                g, _pid, p = open_sea(scene, "trial-{}".format(trial), spec)
                before = sea_worth(g, p)
                while p.get("battle"):
                    shut = (plan == "pay" and p["battle"]["stage"] != "parley") or (plan == "fight" and not g.firepower(p))
                    sea_choose(g, p, "run" if shut else plan)
                nets.append(sea_worth(g, p) - before)
                losses += any(s["lost"] for s in p["fights"][-1]["ships"])
            nets.sort()
            rows.append({"plan": plan, "average": int(sum(nets) / len(nets)), "bad": int(nets[len(nets) // 10]),
                         "lost": round(losses / float(spec["trials"]), 4)})
        ODDS[index] = rows
    return ODDS[index]


def grade_sea(opening, table):
    """The best average is good; the worst, or an opening that loses a ship half the time, a disaster."""
    ranked = sorted(table, key=lambda r: r["average"])
    if opening == ranked[-1]["plan"]:
        return "good"
    mine = next((r for r in table if r["plan"] == opening), None)
    return "disaster" if not mine or opening == ranked[0]["plan"] or mine["lost"] >= 0.5 else "risky"


def replay_sea(visit, moves, spec, version):
    index = visit % len(spec["scenes"])
    g, _pid, p = open_sea(spec["scenes"][index], visit, spec)
    before = sea_worth(g, p)
    shown = p["battle"]["beat"]["frames"]
    enemy = {"n": p["battle"]["n"], "label": p["battle"]["label"], "kind": p["battle"]["kind"]}
    opening = SEA_PLAN.get(moves[0]["choice"], moves[0]["choice"]) if moves else None
    if moves and opening not in spec["plans"]:
        raise Refused("choice", "not an opening: {!r}".format(moves[0]["choice"])[:200])
    for move in moves:
        if not p.get("battle"):
            raise Refused("over", "a choice after the fight ended")
        sea_choose(g, p, move["choice"])
        shown = (p["battle"] if p.get("battle") else p["fights"][-1])["beat"]["frames"]
    battle = g.battle_view(p)
    if battle:
        battle.pop("beat")
    view = {"visit": visit, "scene": index, "battle": battle, "frames": shown, "enemy": enemy,
            "silver": int(p["cash"]), "bank": int(p["bank"]),
            "ships": [{k: s.get(k, 0) for k in ("name", "type", "hull", "guns", "cannons")} for s in p["ships"]],
            "cargo": dict(p["cargo"]), "specs": {k: dict(engine.SHIPS[k]) for k in {s["type"] for s in p["ships"]}},
            "goods": {k: engine.GOODS[k]["name"] for k in p["cargo"]}, "cannon_slots": engine.cannon_slots()}
    done = not battle
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "done": done}
    if done:
        fight, table = p["fights"][-1], sea_table(index, spec)
        out.update(table=table, trials=spec["trials"], result={
            "grade": grade_sea(opening, table), "opening": opening,
            "best": max(table, key=lambda r: r["average"])["plan"], "outcome": fight["outcome"],
            "net": int(sea_worth(g, p) - before), "afloat": sum(not s["lost"] for s in fight["ships"]),
            "ships": len(fight["ships"]), "sunk": fight["sunk"], "n": fight["n"]})
    return out


# ---------------------------------------------------------------- trouble: the plea --
def open_plea(visit, spec=PLEA):
    """A throwaway game in a foreign port with the jail's plea waiting: customs found contraband and the fine is
    big. The plea's shares are the game's own roll (jail.offer_plea), fixed by the visit."""
    rng = random.Random("plea:{}".format(visit))
    scene = spec["scenes"][visit % len(spec["scenes"])]
    port = spec["ports"][(visit // len(spec["scenes"])) % len(spec["ports"])]
    g = engine.Game(seed=spec["seed"] + visit)
    g.s["game_id"] = "{}-{}".format(spec["game_id"], visit)
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={})
    worth = rng.uniform(*spec["worth"])
    fine = int(round(worth * rng.uniform(*spec["fine"]), -3))
    good = spec["perishable"]
    rice = int(fine * rng.uniform(*scene["rice"]) / engine.GOODS[good]["base"])
    cash = float(int(round(fine * rng.uniform(*scene["silver"]), -3)))
    p.update(port=port, home=engine.HOME, cash=cash, debt=0.0, customs=None, protect=0,
             cargo={good: rice} if rice else {}, basis={good: float(engine.GOODS[good]["base"])} if rice else {})
    p["bank"] = float(max(0, int(round(worth - cash - rice * engine.GOODS[good]["base"], -3))))
    p["rep"] = {k: spec["standing"] for k in engine.PORTS}
    if not jail.offer_plea(g, p, fine, "contraband", port, "fines"):
        raise ValueError("the plea lesson's fine of {} is not big enough for a plea".format(fine))
    return g, pid, p, scene


def plea_value(p):
    """Silver, the bank and the cargo at its usual price: what the cell can eat."""
    return p["cash"] + p["bank"] - p["debt"] + sum(q * engine.GOODS[k]["base"] for k, q in p["cargo"].items())


def plea_serve(g, pid, p, months, luck):
    """Answer the plea through the game's own action and serve the months by the jail's own month end. luck seeds
    what the crew drinks and what spoils. Returns what the house is poorer by, the fine included."""
    before = plea_value(p)
    g.act(pid, {"type": "plea", "months": months})
    g.rng = random.Random(luck)
    for _month in range(months):
        jail.month(g, p, [])
    return int(round(before - plea_value(p)))


def plea_earning(scene, opts, inside, fine):
    """What the fleet earns in a month at sea, set so the scene's answer is plainly the cheapest. inside[m] is the
    average cost of answer m before the months idle are counted (the fine paid and what the cell ate)."""
    c0, c1, c3 = inside[0], inside[1], inside[3]
    if scene["best"] == 0:
        earn = 1.25 * max(c0 - c1, (c0 - c3) / 3.0)
    elif scene["best"] == 3:
        earn = 0.75 * min((c1 - c3) / 2.0, (c0 - c3) / 3.0)
    else:
        earn = (max(0.0, (c1 - c3) / 2.0) + (c0 - c1)) / 2.0
    return int(round(max(earn, fine * 0.01), -3))


def plea_table(visit, spec=PLEA):
    """Each answer, played out many times: the fine paid, what the cell ate on average, the months the fleet sat
    idle at the scene's earning, and the total. Worked out once a visit."""
    key = ("plea", visit)
    if key not in ODDS:
        g, _pid, p, scene = open_plea(visit, spec)
        opts = {o["months"]: o["pay"] for o in p["plea"]["opts"]}
        inside = {}
        for months in PLEA_MONTHS:
            costs = []
            for trial in range(spec["trials"]):
                g, pid, p, _scene = open_plea(visit, spec)
                costs.append(plea_serve(g, pid, p, months, "plea-trial:{}:{}:{}".format(visit, months, trial)))
            inside[months] = sum(costs) / float(len(costs))
        earn = plea_earning(scene, opts, inside, opts[0])
        rows = [{"months": m, "pay": opts[m], "inside": int(round(inside[m] - opts[m])), "idle": m * earn,
                 "total": int(round(inside[m])) + m * earn} for m in PLEA_MONTHS]
        ODDS[key] = {"earn": earn, "rows": rows}
    return ODDS[key]


def grade_plea(months, rows):
    """The cheapest answer is good, the dearest a disaster, the one between risky."""
    ranked = sorted(rows, key=lambda r: r["total"])
    return "good" if months == ranked[0]["months"] else "disaster" if months == ranked[-1]["months"] else "risky"


def replay_plea(visit, moves, family, spec, version):
    if len(moves) > 1:
        raise Refused("over", "the plea is answered once")
    g, pid, p, _scene = open_plea(visit, spec)
    good = spec["perishable"]
    table = plea_table(visit, spec)
    plea = p["plea"]
    view = {"visit": visit, "port": plea["port"], "port_name": engine.PORTS[plea["port"]]["name"],
            "fine": plea["amount"], "silver": int(p["cash"]), "bank": int(p["bank"]), "earn": table["earn"],
            "good": good, "good_name": (engine.GOODS[good].get("family_name") if family else None) or engine.GOODS[good]["name"],
            "qty": int(p["cargo"].get(good, 0)),
            "opts": [{k: o[k] for k in ("months", "share", "pay")} for o in plea["opts"]]}
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "done": bool(moves)}
    if moves:
        months = moves[0]["months"]
        drank, spoiled = p["cash"], p["cargo"].get(good, 0)
        cost = plea_serve(g, pid, p, months, "plea-play:{}".format(visit))
        pay = next(o["pay"] for o in plea["opts"] if o["months"] == months)
        best = min(table["rows"], key=lambda r: r["total"])["months"]
        out.update(table=table["rows"], trials=spec["trials"], result={
            "grade": grade_plea(months, table["rows"]), "months": months, "best": best, "paid": pay,
            "inside": cost - pay, "idle": months * table["earn"], "total": cost + months * table["earn"],
            "drunk": int(max(0, drank - min(pay, drank) - p["cash"])),
            "spoiled": int(spoiled - p["cargo"].get(good, 0))})
    return out


# ---------------------------------------------------------------- storms: the glass --
def open_glass(visit, spec=GLASS):
    """A throwaway game at home about to sail: a battered, loaded fleet and a different sea on each course."""
    rng = random.Random("glass:{}".format(visit))
    g = engine.Game(seed=spec["seed"] + visit)
    g.s["game_id"] = "{}-{}".format(spec["game_id"], visit)
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={})
    full = int(engine.SHIPS[p["ships"][0]["type"]]["hull"])
    p.update(port=engine.HOME, home=engine.HOME, cargo={}, basis={}, cash=spec["silver"], customs=None, protect=0,
             ships=[dict(p["ships"][0], hull=max(1, int(full * rng.uniform(*spec["hull"])))) for _ in range(spec["ships"])])
    p["rep"] = {k: spec["standing"] for k in engine.PORTS}
    p["cargo"] = {"general": int(g.capacity(p) * rng.uniform(*spec["load"]))}
    here = engine.PORTS[engine.HOME]["region"]
    weather = {r: 0 for r in engine.REGIONS}                 # home waters are calm: each course is its far sea
    levels = list(spec["levels"])
    rng.shuffle(levels)
    for port, level in zip(spec["courses"], levels):
        weather[engine.PORTS[port]["region"]] = level
    weather[here] = 0
    g.s["weather"] = weather
    return g, pid


class Even:
    """Storm dice held at one value."""
    def __init__(self, value):
        self.value = value

    def uniform(self, _low, _high):
        return self.value


def storm_odds(g, p, dest):
    """For a course on the forecast: the voyage's chance of a storm (engine.resolve) and of a heavy or savage one
    (storm.severity over its dice, which run evenly between dice_min and dice_max)."""
    w, r = engine.R["weather"], storm.rules()
    origin = p["port"]
    risk = max(w["risk_min"], min(w["risk_max"], engine.distance(origin, dest) / float(w["risk_div"])))
    level = max(g.s["weather"][engine.PORTS[origin]["region"]], g.s["weather"][engine.PORTS[dest]["region"]])
    caught = min(1.0, w["storm_chance"][level] * min(risk, 1.4) * engine.MULT["storms"])
    unit = storm.severity(g, p, level, risk, Even(1.0))[0]
    low, high = float(r["dice_min"]), float(r["dice_max"])
    bad = 0.0 if unit <= 0 else max(0.0, min(1.0, (high - float(r["heavy_at"]) / unit) / (high - low)))
    return {"port": dest, "level": level, "caught": round(caught, 6), "damaging": round(caught * bad, 6)}


def courses(g, p, spec=GLASS):
    return [storm_odds(g, p, port) for port in spec["courses"]]


def safest(table):
    return min(table, key=lambda c: (c["damaging"], c["caught"]))["port"]


def replay_glass(visit, moves, spec, version):
    g, pid = open_glass(visit, spec)
    p = g.s["players"][pid]
    worn = courses(g, p, spec)                    # as she lies, before any mending
    mended, dest, paid = False, None, 0
    for move in moves:
        if dest:
            raise Refused("over", "a move after she sailed")
        if move["do"] == "repair":
            before = p["cash"]
            try:
                g.act(pid, {"type": "repair"})
            except engine.GameError as e:
                raise Refused("repair", str(e))
            mended, paid = True, int(before - p["cash"])
            p = g.s["players"][pid]
        else:
            dest = move["dest"]
    full = [int(engine.SHIPS[sh["type"]]["hull"]) for sh in p["ships"]]
    cost = sum(int(math.ceil(g.repair_need(p, sh) * g.repair_rate(p, sh))) for sh in p["ships"])   # the yard's quote
    view = {"port": p["port"], "port_name": engine.PORTS[p["port"]]["name"], "visit": visit,
            "hull": int(round(100 * storm.fleet_hull(p))), "ships": len(full), "silver": int(p["cash"]),
            "repair": cost, "mended": mended, "used": g.used(p), "capacity": g.capacity(p),
            "accuracy": engine.R["weather"]["forecast_accuracy"],
            "courses": [{"port": k, "name": engine.PORTS[k]["name"],
                         "level": g.s["weather"][engine.PORTS[k]["region"]],
                         "distance": round(engine.distance(p["port"], k))} for k in spec["courses"]]}
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "done": bool(dest)}
    if dest:
        spare, sid = open_glass(visit, spec)
        if cost or mended:                        # the same fleet, mended, for the other half of the table
            q = spare.s["players"][sid]
            q["cash"] = spec["silver"]
            spare.act(sid, {"type": "repair"})
        sound = courses(spare, spare.s["players"][sid], spec)
        now = sound if mended else worn
        mine = next(c for c in now if c["port"] == dest)
        best = safest(sound)
        right, whole = dest == best, mended
        grade_word = "good" if right and whole else "risky" if right or whole else "disaster"
        out.update(result=dict(mine, grade=grade_word, mended=mended, paid=paid, best=best), worn=worn, sound=sound)
    return out


# ---------------------------------------------------------------- money: the debt clock --
def open_money(visit, spec=MONEY):
    """A throwaway game at home: in debt past the collectors' line, who call at this month's end."""
    rng = random.Random("money:{}".format(visit))
    g = engine.Game(seed=spec["seed"] + visit)
    g.s["game_id"] = "{}-{}".format(spec["game_id"], visit)
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={})
    safe = float(engine.R["bank"]["mug_threshold"])
    p.update(port=engine.HOME, home=engine.HOME, cargo={}, basis={}, cash=0.0, bank=0.0, debt=0.0, customs=None,
             ships=[dict(p["ships"][0]) for _ in range(rng.randint(*spec["ships"]))])
    p["rep"] = {k: spec["standing"] for k in engine.PORTS}
    owed = round_two(g.collectors_line(p) * rng.uniform(*spec["owed"]))
    p["debt"] = float(owed)
    p["bank"] = float(round_two(safe * rng.uniform(*spec["saved"])))
    p["cash"] = float(owed)                      # enough to price the line with silver aboard
    need = g.collectors(p)["to_clear"]
    p["cash"] = float(round_two(need + safe * rng.uniform(*spec["spare"])))
    p["debt_over"] = int(engine.R["bank"]["debt_grace_months"])    # the grace is spent: this month they call
    return g, pid


def thief_odds(g, p):
    """The month-end chance of being robbed ashore (engine.resolve), 0 with too little to tempt anyone."""
    b = engine.R["bank"]
    if p["cash"] <= b["mug_threshold"]:
        return 0.0
    standing = float(p["rep"].get(p["port"], 50.0))
    odds = b["mug_chance"] * max(0.0, 1 + b.get("mug_rep", 0.0) * (50.0 - standing) / 50.0)
    return round(odds * (1.0 - g.house_rob_cut(p)), 6)


def month_end(g, pid):
    """What the month's end does to this house's money and standing, by the game's own sums and in its order.
    No dice: thieves are shown as a chance, never rolled. Changes the throwaway game."""
    p = g.s["players"][pid]
    debt, bank, standing = p["debt"], p["bank"], p["rep"][p["port"]]
    odds = thief_odds(g, p)
    if p["bank"] > 0:
        p["bank"] += g.bank_interest(p, extra=g.house_bank_bonus(p))
    called = False
    if p["debt"] > 0:
        p["debt"] = g._debt_after_interest(p)
        if p["debt"] > g.collectors_line(p):
            b = engine.R["bank"]
            p["debt_over"] = int(p.get("debt_over", 0)) + 1
            grace, every = max(0, int(b["debt_grace_months"])), max(1, int(b["debt_call_every"]))
            if p["debt_over"] > grace and (p["debt_over"] - grace - 1) % every == 0:
                called = True
                if g.standing_on():
                    st = engine.R["standing"]
                    for k in engine.PORTS:
                        g._standing(p, k, -float(st["collect_home" if k == p["port"] else "collect_away"]), "collectors")
                else:
                    g._gain_rep(p, p["port"], -b["debt_rep_penalty"])
    line = g.collectors_line(p)
    return {"debt": int(round(p["debt"])), "line": int(line), "over": p["debt"] > line, "called": called,
            "interest": int(round(p["debt"] - debt)), "bank_interest": int(round(p["bank"] - bank)),
            "silver": int(p["cash"]), "bank": int(round(p["bank"])), "thieves": odds,
            "standing": round(p["rep"][p["port"]] - standing, 2)}


def grade_money(month):
    if month["called"] or month["over"]:
        return "disaster"
    return "risky" if month["thieves"] > 0 else "good"


def replay_money(visit, moves, spec, version):
    g, pid = open_money(visit, spec)
    start = copy.deepcopy(g.s)
    done = False
    for move in moves:
        if done:
            raise Refused("over", "a move after the month ended")
        if move["do"] == "month":
            done = True
            continue
        try:
            g.act(pid, {"type": move["do"], "op": move["op"], "amount": move["amount"]})
        except engine.GameError as e:              # the game's own refusal: nothing to repay, no room to borrow
            raise Refused("money", str(e))
    p = g.s["players"][pid]
    b, clock = engine.R["bank"], g.collectors(p)
    view = {"port": p["port"], "port_name": engine.PORTS[p["port"]]["name"], "visit": visit,
            "silver": int(p["cash"]), "bank": int(p["bank"]), "debt": int(round(p["debt"])),
            "line": int(g.collectors_line(p)), "calls_in": clock["calls_in"] if clock else None,
            "to_clear": clock["to_clear"] if clock else 0,
            "room": max(0, int(g.loan_limit(p) - p["debt"])), "loan_rate": engine.loan_rate(),
            "bank_rate": b["bank_rate"], "next_interest": int(round(p["debt"] * engine.loan_rate())),
            "next_bank": int(round(g.bank_interest(p))), "thieves": thief_odds(g, p),
            "safe": b["mug_threshold"], "thief_lo": b["mug_min"], "thief_hi": b["mug_max"]}
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "done": done}
    if done:
        yours = month_end(g, pid)
        g.s = start
        alone = month_end(g, pid)
        first = open_money(visit, spec)
        need = first[0].collectors(first[0].s["players"][first[1]])["to_clear"]
        out.update(result=dict(yours, grade=grade_money(yours)), alone=alone,
                   better={"repay": need, "keep": int(b["mug_threshold"])})
    return out


# ---------------------------------------------------------------- the Port Authority desk --
class Fixed:
    """The game's dice with the desk's one roll set, to see what each ruling would cost."""
    def __init__(self, roll, real):
        self.roll, self.real = roll, real

    def random(self):
        return self.roll

    def __getattr__(self, name):
        return getattr(self.real, name)


def open_desk(good, base, visit, spec=DESK):
    """A throwaway game just arrived with a big hold, with the desk open."""
    engine.GOODS[good]["base"] = base
    port = spec["port"]
    engine.PORTS[port]["mods"].pop(good, None)
    g = engine.Game(seed=spec["seed"] + visit)
    g.s["game_id"] = "{}-{}".format(spec["game_id"], visit)
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={})
    g.s["prices"][port][good] = base
    qty = max(1, round_two(spec["value"] / base))
    p.update(port=port, home=engine.HOME, cargo={good: qty}, basis={good: float(max(1, round(base * M3["paid_share"])))},
             cash=float(round(spec["value"] * spec["cash_share"])), customs=None)
    p["rep"] = {k: spec["standing"] for k in engine.PORTS}
    g._open_customs(p)
    if not p.get("customs") or p["customs"]["status"] != "declare":
        raise RuntimeError("the practice desk did not open for {}".format(good))
    return g, pid


def rule(g, pid, good, base, choice, sealed, roll=None):
    """One declaration through the game's own desk, with what it cost. roll sets the dice."""
    real = g.rng
    if roll is not None:
        g.rng = Fixed(roll, real)
    try:
        g.act(pid, {"type": "customs_declare", "choice": choice, "sealed": [good] if sealed else []})
    finally:
        g.rng = real
    result = g.s["players"][pid]["customs"]["result"]
    line = result["lines"][0]
    lost = max(0, int(round(line["units"] * base - line["paid"])))
    outcome = "buyout" if line["units"] else line["outcome"] if line["outcome"] in ("caught", "sealed") else "tax"
    return {"choice": choice, "outcome": outcome, "tax": result["tax"], "fine": result["fine"], "units": line["units"],
            "paid": line["paid"], "lost": lost, "cost": result["tax"] + result["fine"] + lost,
            "standing": result["rep"], "share": None if sealed else line.get("share")}


def odds(g, pid, good, choice):
    """The game's own chances (she buys, she catches) for one button on this landing."""
    if choice in ("correct", "more"):
        return 0.0, 0.0
    p = g.s["players"][pid]
    cu = p["customs"]
    line = cu["lines"][0]
    assessed = line.get("assessed", line["value"])
    declared = int(assessed * g.pay_share(p, cu, good, choice))
    return g.customs_odds(cu["cx"], dict(line, value=assessed), declared)


def four_buttons(g, pid, good, base):
    """What each button costs on this landing: when she waves it through, on average, and at worst."""
    start, dice = copy.deepcopy(g.s), g.rng.getstate()
    table = []
    for choice in engine.Game.PAY_DESK:
        buy, audit = odds(g, pid, good, choice)
        cases = [(1.0 - buy - audit, 0.999999)] + ([(buy, 0.0)] if buy else []) + ([(audit, buy + audit / 2)] if audit else [])
        seen = []
        for chance, roll in cases:
            seen.append((chance, rule(g, pid, good, base, choice, False, roll)))
            g.s = copy.deepcopy(start)
            g.rng.setstate(dice)
        table.append({"choice": choice, "usual": seen[0][1]["cost"],
                      "average": int(round(sum(chance * r["cost"] for chance, r in seen))),
                      "worst": max(r["cost"] for _chance, r in seen)})
    return table


def replay_desk(good, base, visit, moves, family, spec, version):
    if len(moves) > 2:
        raise Refused("over", "a move after the attempt ended")
    if moves and moves[0]["do"] != "declare":
        raise Refused("plea", "a plea before any declaration")
    g, pid = open_desk(good, base, visit, spec)
    p = g.s["players"][pid]
    cu, desk = p["customs"], g.customs_view(p)
    item, line = engine.GOODS[good], desk["lines"][0]
    view = {"port": spec["port"], "port_name": engine.PORTS[spec["port"]]["name"], "good": good, "base": item["base"],
            "good_name": (item.get("family_name") if family else None) or item["name"], "visit": visit,
            "qty": line["qty"], "rate": cu["rate"], "usual_rate": cu["base"],
            "tax": {"nothing": 0, "less": line["tax"], "correct": line["tax"], "more": line["tax_more"]},
            "more_share": desk["rules"]["pay_more_share"]}           # the desk never shows what the hold is worth
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "done": False}
    if not moves:
        return out
    move = moves[0]
    table = four_buttons(g, pid, good, base)
    ruling = rule(g, pid, good, base, move["choice"], move["sealed"])
    plea = g.s["players"][pid].get("plea")            # a big fine waits for the captain's answer
    ruling["jail"] = None
    if len(moves) == 2:
        if not plea or moves[1]["do"] != "plea":
            raise Refused("plea", "no plea to answer")
        months = moves[1]["months"]
        paid = next(o["pay"] for o in plea["opts"] if o["months"] == months)
        g.act(pid, {"type": "plea", "months": months})
        ruling.update(fine=paid, cost=ruling["tax"] + paid + ruling["lost"], jail={"months": months, "paid": paid},
                      standing=round(g.s["players"][pid]["rep"][spec["port"]] - spec["standing"], 2))
        plea = None
    if plea:
        out["plea"] = {"amount": plea["amount"], "tax": ruling["tax"],
                       "opts": [{k: o[k] for k in ("months", "share", "pay")} for o in plea["opts"]]}
        return out
    grade_word = "unfinished" if move["sealed"] else GRADES[move["choice"]]
    out.update(done=True, result=dict(ruling, grade=grade_word, sealed=move["sealed"]), table=table)
    return out


# ---------------------------------------------------------------- M2: big orders --
def round_two(n):
    """n to two leading figures."""
    step = 10 ** max(0, len(str(int(n))) - 2)
    return int(round(n / float(step))) * step


def order_sizes(good, spec=M2):
    depth = engine.GOODS[good]["depth"]
    return {k: round_two(spec[k + "_depths"] * depth) for k in ("hold", "ask", "fill")}


def open_order(good, base, spec=M2):
    """A throwaway game with an empty hold, silver to fill it, and this cargo at its usual price."""
    engine.GOODS[good]["base"] = base
    g = engine.Game(seed=spec["seed"])
    g.s["game_id"] = spec["game_id"]
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    port = spec["port"]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={},
               purse_lift={port: {good: 1.0}})
    engine.PORTS[port]["mods"].pop(good, None)
    g.s["prices"][port][good] = base
    ship = dict(p["ships"][0], guns=0, cannons=0)
    engine.SHIPS[ship["type"]]["hold"] = order_sizes(good, spec)["hold"]
    p.update(port=port, ships=[ship], cargo={}, basis={}, cash=0.0, customs=None)
    p["rep"] = {k: spec["standing"] for k in engine.PORTS}
    p["cash"] = float(g.quote(p, good, g.capacity(p), "buy")[0])
    return g, pid, p


def sells_back(g, p, good):
    """What everything aboard would fetch if sold straight back here."""
    qty = p["cargo"].get(good, 0)
    return g.quote(p, good, qty, "sell")[0] if qty else 0


def largest_good_order(good, base, spec=M2):
    """The biggest single buy that still sells back more than the game's big-buy warning line."""
    g, _pid, p = open_order(good, base, spec)
    port, keep = p["port"], engine.R["market"]["buy_confirm_share"]
    low, high = 0, g.capacity(p)
    while low < high:
        qty = (low + high + 1) // 2
        cost, end = g.quote(p, good, qty, "buy")
        g.s["prices"][port][good] = end
        back = g.quote(p, good, qty, "sell")[0]
        g.s["prices"][port][good] = base
        if back > keep * cost:
            low = qty
        else:
            high = qty - 1
    return low


def grade_order(qty, share, fill, keep, spec=M2):
    if share <= spec["poor_back"]:
        return "disaster"
    if share <= keep:
        return "risky"
    return "good" if qty >= fill else "unfinished"


def replay_order(good, base, moves, family, show, spec, version):
    sizes = order_sizes(good, spec)
    best = {"from": sizes["fill"], "to": largest_good_order(good, base, spec)}
    g, pid, p = open_order(good, base, spec)
    port = p["port"]
    orders, done = [], False
    for move in moves:
        if done:
            raise Refused("over", "a move after the attempt ended")
        if move["do"] == "buy":
            qty = move["qty"]
            if qty > g.capacity(p) - g.used(p) or g.quote(p, good, qty, "buy")[0] > p["cash"]:
                raise Refused("quantity", "more than the hold or the silver allows")
            before = p["cash"]
            g.act(pid, {"type": "buy", "good": good, "qty": qty})
            cost = int(before - p["cash"])
            orders.append({"qty": qty, "cost": cost, "average": round(cost / float(qty), 2)})
        else:
            if not p["cargo"].get(good, 0):
                raise Refused("finish", "finish with nothing bought")
            done = True
    item, m = engine.GOODS[good], engine.R["market"]
    aboard = p["cargo"].get(good, 0)
    paid = sum(o["cost"] for o in orders)
    back = sells_back(g, p, good)
    position = {"qty": aboard, "paid": paid, "back": back, "share": round(back / float(paid), 6) if paid else 0.0,
                "average": round(paid / float(aboard), 2) if aboard else 0.0,
                "times": round(paid / float(aboard) / base, 4) if aboard else 0.0}
    view = {"port": port, "port_name": engine.PORTS[port]["name"], "good": good,
            "good_name": (item.get("family_name") if family else None) or item["name"], "base": item["base"],
            "price": g.s["prices"][port][good], "aboard": aboard, "paid_each": p["basis"].get(good, 0),
            "cash": int(p["cash"]), "capacity": g.capacity(p), "spread": g.spread(p, port),
            "impact": m["impact"], "depth": item["depth"], "purse_left": g.purse_left(port, good),
            "purse_size": g.purse_size(port, good), "purse_over": m["purse_over"], "avg_amber": m["avg_amber"],
            "avg_red": m["avg_red"], "sellback_depths": m["sellback_depths"],
            "buy_confirm_share": m["buy_confirm_share"], "ask": sizes["ask"], "fill": sizes["fill"]}
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view, "orders": orders,
           "position": position, "done": done}
    if done:
        out["result"] = dict(position, grade=grade_order(aboard, position["share"], sizes["fill"],
                                                         m["buy_confirm_share"], spec))
    if done or show:
        out["better"] = best
    return out


def replay(good, base, moves, family, show, spec, version):
    lot = deal(good, base, spec)
    second = spec["ports"][1]
    g, pid, p = fresh(good, base, lot["qty"], spec)
    basis = p["basis"][good]
    sales, done = [], False
    for move in moves:
        if done:
            raise Refused("over", "a move after the attempt ended")
        if move["do"] == "sell":
            if move["qty"] > p["cargo"].get(good, 0):
                raise Refused("quantity", "selling more than is aboard")
            sales.append(sell(g, pid, p, good, move["qty"]))
        elif move["do"] == "sail":
            if p["port"] == second:
                raise Refused("sail", "already in the second port")
            # One practice step: a new month in the next port, whose purse is its own. No voyage, desk or dice.
            g.s["turn"] += 1
            p.update(port=second, net={}, tab=g._new_tab())
        else:
            if p["port"] != second:
                raise Refused("finish", "finish before reaching the second port")
            done = True
        done = done or not p["cargo"].get(good, 0)
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view(g, p, good, family, spec),
           "sales": [dict(s, port_name=engine.PORTS[s["port"]]["name"]) for s in sales], "done": done}
    if done:
        paid = sum(s["paid"] for s in sales)
        sold = sum(s["qty"] for s in sales)
        out["result"] = dict(grade(sales, p["cargo"].get(good, 0), spec), paid=paid,
                             worth=sum(s["worth"] for s in sales), lost=sum(s["lost"] for s in sales),
                             profit=int(paid - basis * sold))
    if done or show:
        out["better"] = lot["better"]
    return out


class Server(ThreadingHTTPServer):
    # On Windows "reuse" would let two copies share the port; elsewhere it lets a restart take it back at once.
    allow_reuse_address = os.name != "nt"


def leave_with_parent():
    """Started by the game server (practice_runner.py), which holds our input open: when it ends, so do we."""
    def wait():
        sys.stdin.buffer.read()
        os._exit(0)
    threading.Thread(target=wait, daemon=True).start()


class Handler(BaseHTTPRequestHandler):
    version_number = 1

    def _send(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if self.path != "/attempt":
                return self._send(404, {"ok": False, "error": "not_found"})
            if not 0 < size <= MAX_BODY:
                return self._send(200, {"ok": False, "error": "size"})
            try:
                request = json.loads(self.rfile.read(size).decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return self._send(200, {"ok": False, "error": "json"})
            return self._send(200, attempt(request, version=self.version_number))
        except Refused as e:
            print("practice: refused ({}): {}".format(e.code, e), file=sys.stderr, flush=True)
            return self._send(200, {"ok": False, "error": e.code})
        except Exception:
            print("practice: an attempt failed\n" + traceback.format_exc(), file=sys.stderr, flush=True)
            return self._send(500, {"ok": False, "error": "failed"})

    def log_message(self, *args):
        pass


def main():
    port = int(os.environ.get("SEATRADER_PRACTICE_PORT") or 0)
    Handler.version_number = load_preset()
    httpd = Server(("127.0.0.1", port), Handler)
    port = httpd.server_address[1]
    if os.environ.get("SEATRADER_PRACTICE_PARENT"):
        leave_with_parent()
    print("Practice process: lesson {} version {}, on 127.0.0.1:{}".format(M3["id"], Handler.version_number, port),
          flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
