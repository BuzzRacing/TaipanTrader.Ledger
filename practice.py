"""The Captain's Manual's practice process (design/manual-spec.md, sections 8 and 10).

It runs apart from the game server because engine.configure changes settings shared by a whole process: here the
engine holds a lesson's pinned preset (presets/*.json), never the table's settings. It never imports server,
reads no save and writes nothing. The game server passes lesson requests on to it (manual_feed.practice).

The game server starts it and restarts it (practice_runner.py). By hand:
    python practice.py            (listens on this machine only; port from SEATRADER_PRACTICE_PORT, else any free
                                   one, which it prints)

Six lessons ("sea-sighting": answer a pirates' sighting and play the fight out; "storm-glass": read the forecast,
mend the fleet and pick the safer course): "market-m3" (the dealers' purse: sell a lot across two ports), "market-m2" (big orders: buy in one
port without paying far over the price), "authority-desk" (the Port Authority: declare a big hold) and "money-clock"
(the moneylender and the bank: stop the collectors and leave thieves nothing).

A request is {"lesson": id, "good": key, "base": usual price, "moves": [...], "family": bool,
"show": bool}. The game server picks the cargo and sends the table's usual price for it with a new attempt
(manual_feed.practice); the page sends both back with each move. Nothing is kept between requests: the moves are
replayed on a fresh throwaway game, so the same request always gives the same answer.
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
# Sea battles: one of three sightings, in each of which another opening choice is plainly best. The enemy is fixed
# by "seed"; the dice of the fight change with each attempt.
SEA = {"id": "sea-sighting", "silver": 200000.0, "trials": 150, "dest": "singapore", "standing": 50.0,
       "names": ("Taeping", "Ariel", "Serica", "Lahloo", "Thermopylae"),
       "plans": ("fight", "run", "retreat", "pay"),
       "scenes": ({"ship": "barque", "count": 2, "guns": 4, "fill": 0.15, "good": "silk", "kind": "pirates", "seed": 3},
                  {"ship": "lorcha", "count": 3, "guns": 1, "fill": 0.95, "good": "silk", "kind": "pirates", "seed": 22},
                  {"ship": "junk", "count": 5, "guns": 1, "fill": 0.95, "good": "silk", "kind": "lord", "seed": 14})}
SEA_CHOICES = ("fight", "run", "retreat", "pay", "accept", "spare")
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
         "sea-sighting": {"sea": {"do", "choice"}}}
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
    if len(moves) > MAX_MOVES:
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
        if "dest" in allowed and move["dest"] not in GLASS["courses"]:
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
    spec = next((s for s in (M3, M2, DESK, MONEY, GLASS, SEA) if s["id"] == lesson), None)
    if spec is None:
        raise Refused("lesson", "unknown lesson")
    moves = request.get("moves", [])
    check_moves(moves, lesson)
    family = request.get("family") is True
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
    if ((choice == "pay" and (b["stage"] != "parley" or not g.toll_plan(p, b["price"])["can_pay"]))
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
    if moves and moves[0]["choice"] not in spec["plans"]:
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
            "grade": grade_sea(moves[0]["choice"], table), "opening": moves[0]["choice"],
            "best": max(table, key=lambda r: r["average"])["plan"], "outcome": fight["outcome"],
            "net": int(sea_worth(g, p) - before), "afloat": sum(not s["lost"] for s in fight["ships"]),
            "ships": len(fight["ships"]), "sunk": fight["sunk"], "n": fight["n"]})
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
