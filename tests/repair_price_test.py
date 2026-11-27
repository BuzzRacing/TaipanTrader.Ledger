"""Game 9 review (27 Nov 2026): repairs cost more for a big, rich house, and a Mayor's standing offer
whose target is already met is withdrawn instead of paying out the moment it is taken."""
import pytest

import config
import engine


@pytest.fixture
def house():
    original = engine.CFG
    cfg = config.defaults()
    cfg["rules"]["start"]["where"] = "home"
    engine.configure(cfg)
    game = engine.Game(seed=8)
    pid = game.pid_for_token(game.join("Sun", "Golden Tide"))
    game.act(pid, {"type": "start"})
    try:
        yield game, game.s["players"][pid]
    finally:
        engine.configure(original)


def _fleet(game, p, n):
    while len(p["ships"]) < n:
        p["ships"].append(game._new_ship(p["ships"][0]["type"]))


def _worth(game, monkeypatch, value):
    monkeypatch.setattr(game, "worth", lambda p: value)


def test_small_poor_house_pays_the_old_price(house, monkeypatch):
    game, p = house
    _fleet(game, p, 3)
    _worth(game, monkeypatch, 5_000_000)
    assert game.repair_scale(p) == 1.0


def test_price_grows_with_ships_and_wealth_up_to_the_cap(house, monkeypatch):
    game, p = house
    _fleet(game, p, 10)
    _worth(game, monkeypatch, 90_000_000)
    assert game.repair_scale(p) == pytest.approx(1.7 * 3.0)
    _worth(game, monkeypatch, 10 ** 12)
    assert game.repair_scale(p) == pytest.approx(1.7 * 8.0)


def test_laid_up_ships_do_not_count(house, monkeypatch):
    game, p = house
    _fleet(game, p, 5)
    _worth(game, monkeypatch, 0)
    p["laid_up"] = [game._new_ship(p["ships"][0]["type"])]
    assert game.repair_scale(p) == pytest.approx(1.2)


def test_repair_all_charges_the_quoted_price(house):
    game, p = house
    _fleet(game, p, 8)
    p["port"] = next(k for k in engine.PORTS if engine.port_has(p, k, "shipyard"))
    p["cash"] = 400_000_000.0
    for sh in p["ships"]:
        sh["hull"] = 10
    quoted = sum(s["repair"] for s in game.view(p["id"])["me"]["ships"])
    cash = p["cash"]
    game._act_repair(p, {"index": "all"})
    assert cash - p["cash"] == quoted
    assert all(sh["hull"] == engine.SHIPS[sh["type"]]["hull"] for sh in p["ships"])


def _standing_offer(game, p, rep):
    port = next(k for k in engine.PORTS if k != engine.home_of(p))
    p["port"] = engine.home_of(p)
    p["rep"][port] = rep
    p.setdefault("offers", {})["short"] = {
        "id": 99, "slot": "short", "kind": "standing", "port": port, "target": 60, "turn": game.s["turn"],
        "until": game.s["turn"] + 3, "due": game.s["turn"] + 3, "got": 0, "rep": 3.0, "fee": 12345}
    return port


def test_met_standing_offer_cannot_be_taken(house):
    game, p = house
    _standing_offer(game, p, 60.0)
    cash = p["cash"]
    assert "short" not in game.view(p["id"])["me"]["commissions"]["offers"]
    with pytest.raises(engine.GameError):
        game.act(p["id"], {"type": "contract", "op": "accept", "slot": "short"})
    assert p["cash"] == cash and not p.get("contracts")


def test_met_standing_offer_is_replaced_at_month_end(house):
    game, p = house
    _standing_offer(game, p, 75.0)
    game._contracts_month(p)
    new = p["offers"]["short"]
    assert new is None or new["id"] != 99
    assert not game._met_already(p, new) if new else True


def test_unmet_standing_offer_is_still_taken(house):
    game, p = house
    _standing_offer(game, p, 50.0)
    game.act(p["id"], {"type": "contract", "op": "accept", "slot": "short"})
    assert [k["id"] for k in p["contracts"]] == [99]
