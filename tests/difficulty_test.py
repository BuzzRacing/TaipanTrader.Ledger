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


def test_mult_default():
    setup()
    assert engine.mult("nonexistent") == 1.0
    assert engine.mult("pirates") == 1.0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("OK: difficulty checks passed")
