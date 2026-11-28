"""Powder's pick in a sea fight: python tests/powder_test.py   (add --report for the full table)

Checks that she names the cheap way out when it is obvious, keeps quiet on a close call, says nothing where
the odds are hidden, and never changes the game by thinking. Then she is marked against the real engine:
many fleets are put in front of the pirates, every open choice is played out through the engine itself, and
the choice she picked must come out at or near the cheapest.
"""
import copy
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
import engine
import powder
from engine import Game, GOODS, SHIPS, R

REPORT = "--report" in sys.argv


def setup(level="normal"):
    cfg = config.defaults()
    cfg["difficulty"]["level"] = level
    cfg, errors = config.validate(cfg)
    assert not errors, errors
    engine.configure(cfg)


def scene(seed, fleet, cargo, kind="pirates"):
    """A captain stopped at sea in front of a matched enemy. fleet: {ship type: how many}."""
    g = Game(seed=seed)
    g.join("Ann", "")
    g.act("p1", {"type": "start"}, present=["p1"])
    p = g.s["players"]["p1"]
    p["ships"] = [g._new_ship(k, guns=SHIPS[k]["slots"]) for k, n in fleet.items() for _ in range(n)]
    p["cargo"] = dict(cargo)
    p["basis"] = {k: GOODS[k]["base"] for k in cargo}
    p["cash"], p["bank"] = 20_000_000, 0
    p["voy"], p["orders"] = {"dest": next(k for k in engine.PORTS if k != p["port"])}, "fight"
    g.s["sea"] = {"present": ["p1"], "news": []}
    g.s["phase"] = "sea"
    muster = g._muster(p, kind, p["voy"]["dest"])
    g._battle_open(p, muster["n"], kind, muster)
    return g, p


def wealth(g, p):
    f = R["fleet"]
    ships = sum(SHIPS[s["type"]]["price"] * f["ship_resale"]
                + (s["guns"] * f["gun_price"] + s.get("cannons", 0) * engine.cannon_price()) * f["gun_resale"]
                - (SHIPS[s["type"]]["hull"] - s["hull"]) * g.repair_rate(p, s) for s in p["ships"])
    return p["cash"] + p["bank"] - p["debt"] + ships + sum(q * engine.normal_price(k) for k, q in p["cargo"].items())


def real_cost(g, choice, runs):
    """What the choice really costs, played through the engine with fresh dice each time."""
    total = 0.0
    for n in range(runs):
        g2 = copy.deepcopy(g)
        p = g2.s["players"]["p1"]
        p["battle"]["seed"] = 1_000_003 * n + 17
        before = wealth(g2, p)
        for _ in range(40):
            b = p.get("battle")
            if b is None:
                break
            way = choice
            if way == "fight" and g2.firepower(p) == 0:
                way = "run"
            g2._battle_step(p, way)
        assert "battle" not in p, "the fight never ended"
        total += before - wealth(g2, p)
    return total / runs


def test_thinking_changes_nothing():
    setup()
    g, p = scene(3, {"indiaman": 3, "gunboat": 2}, {"tea": 600, "silk": 200})
    before = json.dumps(g.s, sort_keys=True, default=str), g.rng.getstate()
    first = g.battle_view(p)["pick"]
    assert (json.dumps(g.s, sort_keys=True, default=str), g.rng.getstate()) == before
    g.__dict__.pop("_pick_cache")
    assert g.battle_view(p)["pick"] == first          # the same moment, the same answer


def test_the_rule():
    assert powder.choose({"pay": (1000.0, 0), "fight": (9000.0, 0)}, 10_000) == "pay"
    assert powder.choose({"pay": (9000.0, 0), "fight": (10_000.0, 0)}, 10_000) is None          # a close call
    assert powder.choose({"pay": (100.0, 0), "fight": (400.0, 0)}, 10_000) is None             # too little at stake
    assert powder.choose({"fight": (1000.0, 0.4), "pay": (9000.0, 0)}, 10_000) is None         # might lose the lot
    assert powder.choose({"accept": (-5000.0, 0), "fight": (2000.0, 0)}, 10_000) == "accept"
    assert powder.choose({"pay": (1000.0, 0)}, 10_000) is None


def test_hidden_with_the_odds():
    setup("hard")
    g, p = scene(3, {"indiaman": 3, "gunboat": 2}, {"tea": 600})
    v = g.battle_view(p)
    assert v["view"] == "tell" and v["pick"] is None
    setup()


def test_obvious_calls():
    setup()
    g, p = scene(5, {"indiaman": 4, "countryship": 3}, {"opium": 1500, "silk": 900})
    b = p["battle"]
    b.update(stage="parley", price=2000, lowball=None)                      # a trifle to pass a heavy fleet
    b["hp"], b["hpmax"], b["eg"] = [40] * 24, [40] * 24, [12] * 24
    b["n"] = 24
    assert g.battle_view(p)["pick"] == "pay"
    g, p = scene(6, {"gunboat": 5, "indiaman": 5}, {"opium": 1500, "silk": 900})
    b = p["battle"]
    b.update(stage="parley", price=2_000_000, lowball=None)                 # a fortune asked by two little junks
    b["hp"], b["hpmax"], b["eg"], b["n"] = [3, 3], [3, 3], [1, 1], 2
    assert g.battle_view(p)["pick"] == "fight"


def test_against_the_real_fight():
    setup()
    rng = random.Random(11)
    picked = right = 0
    asked = regret = 0.0
    scenes = 90 if REPORT else 40
    for i in range(scenes):
        fleet = {"indiaman": rng.randint(1, 5), "gunboat": rng.randint(0, 5), "countryship": rng.randint(0, 3)}
        goods = rng.sample(sorted(GOODS), 3)
        room = fleet["indiaman"] * 300 + fleet["countryship"] * 650
        cargo = {k: max(1, int(room * rng.uniform(0.05, 0.3))) for k in goods}
        g, p = scene(100 + i, fleet, cargo, "lord" if i % 4 == 0 else "pirates")
        v = g.battle_view(p)
        if not v["pick"]:
            continue
        table = powder.costs(g, p, p["battle"])
        real = {c: real_cost(g, c, 60) for c in table}
        best = min(real, key=real.get)
        cost = real[v["pick"]]
        spread = max(real.values()) - real[best]
        good = cost - real[best] <= max(0.10 * max(abs(cost), abs(real[best])), powder.worth(g, p) * powder.FLOOR_FLEET)
        picked += 1
        right += good
        regret += (cost - real[best]) / max(1.0, spread)
        if REPORT:
            print("{:3} {:6} pick {:9} best {:9} {}  {}".format(i, p["battle"]["kind"], v["pick"], best, "ok " if good else "OFF",
                                                              {c: int(x) for c, x in real.items()}))
    print("picked in {} of {} fights; right (the cheapest, or within 10% of it) in {}; average regret {:.1%}".format(
        picked, scenes, right, regret / max(1, picked)))
    assert picked >= scenes // 5, "she almost never picks"
    assert right >= 0.85 * picked, "her picks are not good enough"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("powder_test: all passed")
