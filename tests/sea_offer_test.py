"""Game 9 review (27 Nov 2026): outmatched pirates offer to buy their way out, the battle screen is told
what is in their holds, and the round countdown has a limit."""
import pytest

import engine
import server
from battle_test import setup, new_game, sail
from engine import GameError, R


def _fight(seed=3, **rules):
    rules.setdefault("battle__parley", False)
    rules.setdefault("pirates__hit", 0.0)
    rules.setdefault("battle__offer_match", 0.0)
    setup(**rules)
    game = new_game(seed=seed, names=("Ann",), guns=20, cargo={})
    p = game.s["players"]["p1"]
    p["ships"] = [game._new_ship("barque", guns=12)]
    sail(game, present=["p1"])
    p["battle"]["kind"] = "pirates"
    return game, p


def _hurt(b, left):
    """Leave this share of their hull afloat."""
    total = sum(b["hp"])
    b["enemy_hull"] = int(round(total / left))


def test_no_offer_from_a_fresh_even_fight():
    game, p = _fight()
    assert game.battle_view(p)["offer"] is None
    with pytest.raises(GameError):
        game.act("p1", {"type": "sea", "choice": "accept"}, ["p1"])


def test_beaten_pirates_offer_less_than_winning_and_it_is_paid():
    game, p = _fight()
    _hurt(p["battle"], 0.4)
    view = game.battle_view(p)
    offer, win = view["offer"], view["reward"]
    assert offer and 0 < offer["silver"] < win["silver_max"]
    assert offer["worth"] <= view["hold"]["worth"]
    cash, cargo = p["cash"], sum(p["cargo"].values())
    game.act("p1", {"type": "sea", "choice": "accept"}, ["p1"])
    fight = p["fights"][-1]
    assert fight["outcome"] == "ransomed" and fight["booty"] == offer["silver"]
    assert p["cash"] == cash + offer["silver"]
    assert sum(p["cargo"].values()) == cargo + sum(offer["goods"].values())


def test_the_more_of_them_sunk_the_bigger_the_share():
    game, p = _fight(battle__offer_hull=1.0)
    b = p["battle"]
    _hurt(b, 0.9)
    small = game.battle_offer(p, b)["silver"]
    _hurt(b, 0.1)
    assert game.battle_offer(p, b)["silver"] > small


def test_a_lopsided_fight_offers_from_the_start():
    game, p = _fight(battle__offer_match=5.0, battle__match=True)
    assert p["battle"].get("match")
    assert game.battle_view(p)["offer"]


def test_never_the_pirate_queen_and_never_without_guns():
    game, p = _fight()
    b = p["battle"]
    _hurt(b, 0.2)
    b["kind"] = "lord"
    assert game.battle_offer(p, b) is None
    b["kind"] = "pirates"
    for sh in p["ships"]:
        sh["guns"] = sh["cannons"] = 0
    assert game.battle_offer(p, b) is None


def test_offer_can_be_switched_off():
    game, p = _fight(battle__offer=False)
    _hurt(p["battle"], 0.2)
    assert game.battle_offer(p, p["battle"]) is None


def test_an_offer_takes_the_parley_place_too():
    game, p = _fight(battle__parley=True, battle__offer_match=5.0, battle__match=True)
    assert p["battle"]["stage"] == "parley"
    game.act("p1", {"type": "sea", "choice": "accept"}, ["p1"])
    assert p["fights"][-1]["outcome"] == "ransomed" and p["fights"][-1]["paid"] == 0


def test_countdown_has_a_limit():
    game, p = _fight()
    hub = server.Hub(game, "")
    hub.present = lambda: {"p1"}
    _key, deadline, secs = hub._deadline("p1", p, 1000.0)
    assert secs == R["battle"]["round_max_secs"] == 15 and deadline == 1015.0
    R["battle"]["round_max_secs"] = 0
    hub.clock.clear()
    assert hub._deadline("p1", p, 1000.0)[2] > 15
