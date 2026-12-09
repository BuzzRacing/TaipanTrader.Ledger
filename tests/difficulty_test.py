"""Difficulty levels in the engine: the level and its numbers belong to the game (9 Dec 2026).

Run from the project folder:  python -m pytest tests/difficulty_test.py
"""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import config  # noqa: E402
import engine  # noqa: E402
from engine import Game, GameError  # noqa: E402

CASH, DEBT = 3500, 5000


def setup(level="normal", **dials):
    cfg = config.defaults()
    cfg["difficulty"]["level"] = level
    for key, value in dials.items():
        lv, dial = key.split("__")
        cfg["difficulty"]["presets"][lv][dial] = value
    cfg, errors = config.validate(cfg)
    assert not errors, errors
    engine.configure(cfg)
    return cfg


def lobby(level="normal", seed=1):
    setup(level)
    g = Game(seed=seed)
    g.join("Ann", "")
    return g


def start(g):
    g.act("p1", {"type": "start"}, present=g.s["order"])


def test_new_game_takes_next_game_level():
    setup("hard")
    g = Game(seed=1)
    assert g.level() == "hard"
    assert engine.MULT["name"] == "Typhoon season"


def test_lobby_change_and_lock():
    g = lobby()
    g.act("p1", {"type": "settings", "difficulty": "easy"}, present=g.s["order"])
    assert g.level() == "easy"
    assert engine.MULT["name"] == "Calm waters"
    try:
        g.act("p1", {"type": "settings", "difficulty": "nonsense"}, present=g.s["order"])
        raise AssertionError("expected an unknown level to be refused")
    except GameError:
        pass
    start(g)
    try:
        g.act("p1", {"type": "settings", "difficulty": "hard"}, present=g.s["order"])
        raise AssertionError("expected the level to be locked once the game started")
    except GameError:
        pass
    assert g.level() == "easy"


def test_settings_years_alone_keeps_level():
    g = lobby("hard")
    g.act("p1", {"type": "settings", "years": 5}, present=g.s["order"])
    assert g.level() == "hard" and g.s["years"] == 5


def test_cash_and_debt_dealt_at_start():
    g = lobby("normal")
    g.act("p1", {"type": "settings", "difficulty": "hard"}, present=g.s["order"])
    start(g)
    ann = g.s["players"]["p1"]
    assert ann["cash"] == int(CASH * 0.7)
    assert ann["debt"] == DEBT * 1.5

    g = lobby("normal", seed=2)
    g.act("p1", {"type": "settings", "difficulty": "easy"}, present=g.s["order"])
    start(g)
    ann = g.s["players"]["p1"]
    assert ann["cash"] == int(CASH * 1.5)
    assert ann["debt"] == DEBT * 0.5


def test_late_joiner_dealt_from_locked_level():
    g = lobby("hard")
    start(g)
    setup("easy")                      # the admin's next-game default changes; the running game does not
    g.use_level()
    g.join("Bea", "")
    bea = g.s["players"]["p2"]
    assert bea["cash"] == int(CASH * 0.7)
    assert bea["debt"] == DEBT * 1.5


def test_numbers_frozen_against_admin_edit():
    g = lobby("hard")
    start(g)
    assert engine.MULT["pirates"] == 1.4
    setup("hard", hard__pirates=3.0)  # Anthony tunes Typhoon mid-game; the server reconfigures on save
    g.use_level()
    assert engine.MULT["pirates"] == 1.4
    fresh = Game(seed=9)               # the next game's lobby follows the tuned numbers
    assert fresh.level() == "hard"
    assert engine.MULT["pirates"] == 3.0


def test_reload_keeps_frozen_numbers():
    g = lobby("hard")
    start(g)
    state = json.loads(json.dumps(g.s))
    setup("hard", hard__pirates=3.0)
    again = Game(state=state, seed=4)
    assert again.level() == "hard"
    assert engine.MULT["pirates"] == 1.4


def test_old_save_reads_normal():
    g = lobby("normal")
    start(g)
    state = copy.deepcopy(g.s)
    del state["difficulty"]
    setup("hard")
    old = Game(state=state, seed=3)
    assert old.level() == "normal"
    assert old.s["difficulty"]["dials"]["name"] == "Trade winds"
    assert engine.MULT["name"] == "Trade winds"


def started(level="normal", **dials):
    setup(level, **dials)
    g = Game(seed=5)
    g.join("Ann", "")
    start(g)
    return g


def test_spread_scales():
    g = started("normal")
    p = g.s["players"]["p1"]
    base = g.spread(p, p["port"])
    engine.MULT["spread"] = 1.3
    assert abs(g.spread(p, p["port"]) - (base - g.band_effects(p, p["port"])["margin"]) * 1.3
               - g.band_effects(p, p["port"])["margin"]) < 1e-9


def test_purse_scales():
    g = started("normal")
    port, good = "hongkong", next(iter(engine.goods_of("hongkong")))
    base = g.purse_size(port, good)
    engine.MULT["purse"] = 0.75
    assert abs(g.purse_size(port, good) - base * 0.75) < 1e-6


def month_odds(level, seed=11):
    """The logged odds of the monthly market events in one month at this level's shock dial."""
    g = started(level)
    g.s["seed0"] = seed
    events = []
    g.on_event = events.append
    g.resolve("admin", g.s["order"])
    return {e["type"]: e["odds"] for e in events if e.get("cat") == "dice" and e["type"] in ("shock", "ban", "windfall")}


def test_event_chances_scale():
    calm, typhoon = month_odds("easy"), month_odds("hard")
    ev = engine.R["events"]
    assert calm and typhoon
    for kind, rule in (("shock", ev["shock_chance"]), ("ban", ev["ban_chance"]), ("windfall", ev["windfall_chance"])):
        if kind in typhoon:
            assert abs(typhoon[kind] - min(1.0, rule * 1.3)) < 1e-4, (kind, typhoon[kind])
        if kind in calm:
            assert abs(calm[kind] - rule * 0.75) < 1e-4, (kind, calm[kind])


def first_month_prices(level, **dials):
    g = started(level, **dials)
    before = copy.deepcopy(g.s["prices"])
    g.s["shocks"], g.s["windfalls"] = [], []
    g.resolve("admin", g.s["order"])
    return before, g.s["prices"]


def test_swings_scale():
    import math
    b1, a1 = first_month_prices("normal", normal__shocks=0.0, normal__swings=1.0)
    b2, a2 = first_month_prices("normal", normal__shocks=0.0, normal__swings=2.0)
    port, good = "hongkong", next(iter(a1["hongkong"]))
    assert b1 == b2
    assert a1[port][good] != a2[port][good]


def test_captain_screen_gets_spread_dial():
    g = started("hard")
    v = g.view("p1")
    assert v["difficulty"] == {"key": "hard", "name": "Typhoon season", "spread": 1.3}


def test_theatre_scene_keeps_the_running_games_numbers():
    """A Theatre scene builds a throwaway Game in the server process; the running game's numbers must survive it."""
    import theatre
    g = lobby("normal")                      # the next game would start on Trade winds...
    g.act("p1", {"type": "settings", "difficulty": "hard"}, present=g.s["order"])
    start(g)                                 # ...but this one sails on Typhoon
    before = dict(engine.MULT)
    assert before["name"] == "Typhoon season"
    kind = next(k for k in theatre.BUILD)
    try:
        theatre.play({"kind": kind})
    except theatre.TheatreError:
        pass
    assert engine.MULT == before, (engine.MULT.get("name"), before.get("name"))
    try:
        theatre.play({"kind": "opening"})
    except theatre.TheatreError:
        pass
    assert engine.MULT == before
    assert g.view("p1")["difficulty"]["name"] == "Typhoon season"


def test_perishables_preview_scales_with_purse():
    """The Market tab's 'units a month the dealers take' (rot.dealers) uses the same purse as the dealers do."""
    import rot
    g = started("normal")
    good = next(k for k, v in engine.GOODS.items() if any(k in engine.goods_of(p) for p in engine.PORTS))
    base = rot.dealers(g, good)
    engine.MULT["purse"] = 0.75
    scaled = rot.dealers(g, good)
    assert base and all(abs(scaled[k] - int(base[k] * 0.75)) <= 1 for k in base), (base, scaled)


def test_mult_default():
    setup()
    assert engine.mult("nonexistent") == 1.0
    assert engine.mult("pirates") == 1.0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("OK: difficulty checks passed")
