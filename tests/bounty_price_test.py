"""Game 9 review (27 Nov 2026): a won fight pays a rich house in proportion, and Admiral Li Yue's price
follows net worth and rises each time she is paid."""
import copy

import pytest

import engine
from battle_test import setup, new_game, sail, _win
from engine import R


def _fight(worth, seed=3, **rules):
    setup(battle__parley=False, pirates__gun_hit=1.0, pirates__hit=0.0, **rules)
    game = new_game(seed=seed, names=("Ann",), guns=20, cargo={})
    game.worth = lambda p: worth
    p = game.s["players"]["p1"]
    p["ships"] = [game._new_ship("barque", guns=12)]
    sail(game, present=["p1"])
    return game, p


def test_a_small_house_wins_what_it_always_did():
    game, p = _fight(1000)
    assert p["battle"]["bounty"] == 1.0


def test_rich_house_wins_far_more_and_the_preview_agrees():
    for seed in range(1, 11):
        poor_game, poor = _fight(1000, seed)
        rich_game, rich = _fight(500_000_000, seed)
        scale = rich["battle"]["bounty"]
        assert scale > 10
        low, high = poor_game.battle_view(poor)["reward"], rich_game.battle_view(rich)["reward"]
        assert high["silver_min"] == pytest.approx(low["silver_min"] * scale, rel=0.01)
        preview = copy.deepcopy(high)
        _win(rich_game, ["p1"])
        result = rich["fights"][-1]
        assert preview["silver_min"] <= result["booty"] <= preview["silver_max"]
        assert result["prize_worth"] == preview["cargo_worth"]


def test_silver_aimed_for_is_capped():
    _, p = _fight(500_000_000, battle__bounty_per_million=10000, battle__bounty_max_share=0.001)
    b = p["battle"]
    pi = R["pirates"]
    mean = (b["worth_n"] * (pi["booty_min"] + pi["booty_max"]) / 2 * (1 + 0 / pi["booty_growth"])
            * (R["battle"]["match_booty"] if b.get("match") else 1) * engine.Game._booty_kind(b))
    assert mean * b["bounty"] <= 500_000 * 1.1


def test_zero_turns_it_off():
    _, p = _fight(500_000_000, battle__bounty_per_million=0)
    assert p["battle"]["bounty"] == 1.0


def test_her_price_has_a_floor_in_net_worth_and_rises_when_paid():
    setup()
    game = new_game(names=("Ann",), cargo={})
    p = game.s["players"]["p1"]
    p["port"] = engine.home_of(p)
    game.worth = lambda q: 400_000_000
    first = game.protection_cost(p)
    assert first == 4_000_000
    p["cash"] = 50_000_000
    game._act_protection(p, {})
    assert p["protect_buys"] == 1
    assert game.protection_cost(p) == pytest.approx(first * 1.15, abs=1)
    p["protect_buys"] = 40
    assert game.protection_cost(p) == first * 2
    R["liyuen"].update(cost_worth_share=0.0, cost_repeat_step=0.0)
    assert game.protection_cost(p) < first
