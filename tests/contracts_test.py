"""The Mayor's commissions (late game, 19 Nov 2026): the home Mayor offers one yearly goal and one
short contract at a time; deliveries, supply runs and standing goals; silver and home standing when
done; nothing lost when missed. Smaller, better-paid jobs and the Mayor's Commission Notification for an excellent one (27 Nov 2026)."""
import copy

import pytest

import config
import engine
import mayor_commission
import strings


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


def _offer(game, p, slot, **fields):
    o = {"id": 99, "slot": slot, "turn": game.s["turn"], "until": game.s["turn"] + 3, "got": 0,
         "rep": 3.0 if slot == "short" else 8.0, "fee": 12345}
    o.update(fields)
    p.setdefault("offers", {})[slot] = o
    return o


def test_first_offers_made_at_start(house):
    game, p = house
    offers = p.get("offers") or {}
    assert offers.get("year") and offers.get("short")
    for o in offers.values():
        assert o["kind"] in ("delivery", "supply", "standing")
        assert o["port"] != engine.home_of(p) and o["fee"] > 0
    v = game.view(p["id"])["me"]["commissions"]
    assert v["home"] and set(v["offers"]) == {"year", "short"}


def test_take_at_home_only(house):
    game, p = house
    other = next(k for k in engine.PORTS if k != engine.home_of(p))
    _offer(game, p, "short", kind="delivery", port=other, good="tea", qty=20, due=game.s["turn"] + 3)
    p["port"] = other
    with pytest.raises(engine.GameError):
        game.act(p["id"], {"type": "contract", "op": "accept", "slot": "short"})
    p["port"] = engine.home_of(p)
    game.act(p["id"], {"type": "contract", "op": "accept", "slot": "short"})
    assert [k["slot"] for k in p["contracts"]] == ["short"]
    assert p["offers"]["short"] is None


def test_delivery_pays_silver_and_home_standing(house):
    game, p = house
    home = engine.home_of(p)
    other = next(k for k in engine.PORTS if k != home and engine.sold_here(k, "tea"))
    _offer(game, p, "short", kind="delivery", port=other, good="tea", qty=20, due=game.s["turn"] + 3)
    game.act(p["id"], {"type": "contract", "op": "accept", "slot": "short"})
    p["port"] = other
    p["cargo"]["tea"] = 25
    rep0, cash0 = p["rep"][home], p["cash"]
    game.act(p["id"], {"type": "sell", "good": "tea", "qty": 10})
    assert p["contracts"][0]["got"] == 10 and p["cash"] - cash0 < 12345
    gain_cash = p["cash"]
    game.act(p["id"], {"type": "sell", "good": "tea", "qty": 10})
    assert not p["contracts"]
    assert p["cash"] - gain_cash > 12345 - 1               # the fee came with the sale
    assert p["rep"][home] == pytest.approx(min(100, rep0 + 3))
    assert p["contract_tally"]["done"] == 1


def test_selling_elsewhere_does_not_count(house):
    game, p = house
    home = engine.home_of(p)
    ports = [k for k in engine.PORTS if k != home and engine.sold_here(k, "tea")]
    _offer(game, p, "short", kind="delivery", port=ports[0], good="tea", qty=20, due=game.s["turn"] + 3)
    game.act(p["id"], {"type": "contract", "op": "accept", "slot": "short"})
    p["port"] = ports[1]
    p["cargo"]["tea"] = 30
    game.act(p["id"], {"type": "sell", "good": "tea", "qty": 30})
    assert p["contracts"][0]["got"] == 0


def test_standing_goal(house):
    game, p = house
    home = engine.home_of(p)
    other = next(k for k in engine.PORTS if k != home)
    p["rep"][other] = 50.0
    _offer(game, p, "year", kind="standing", port=other, target=60, due=game.s["turn"] + 11)
    game.act(p["id"], {"type": "contract", "op": "accept", "slot": "year"})
    assert p["contracts"]
    p["rep"][other] = 61.0
    cash0 = p["cash"]
    game._check_contracts(p)
    assert not p["contracts"] and p["cash"] == cash0 + 12345


def test_missed_is_only_a_missed_chance(house):
    game, p = house
    home = engine.home_of(p)
    other = next(k for k in engine.PORTS if k != home)
    _offer(game, p, "short", kind="delivery", port=other, good="tea", qty=20, due=game.s["turn"])
    game.act(p["id"], {"type": "contract", "op": "accept", "slot": "short"})
    rep, cash, debt = dict(p["rep"]), p["cash"], p["debt"]
    game.s["turn"] += 1
    game._contracts_month(p)
    assert not p["contracts"] and p["contract_tally"]["missed"] == 1
    assert p["rep"] == rep and p["cash"] == cash and p["debt"] == debt
    assert p["offers"]["short"]                              # and a new offer follows


def test_one_of_each_at_a_time(house):
    game, p = house
    home = engine.home_of(p)
    other = next(k for k in engine.PORTS if k != home)
    _offer(game, p, "short", kind="delivery", port=other, good="tea", qty=20, due=game.s["turn"] + 3)
    game.act(p["id"], {"type": "contract", "op": "accept", "slot": "short"})
    game._contracts_month(p)
    assert p["offers"].get("short") is None                  # no second contract while one is open


def test_decline_and_reload(house):
    game, p = house
    game.act(p["id"], {"type": "contract", "op": "decline", "slot": "year"})
    assert p["offers"]["year"] is None
    again = engine.Game(copy.deepcopy(game.s), seed=1)
    assert again.view(p["id"])["me"]["commissions"]["offers"].keys() == {"short"}


def test_offers_survive_a_full_year_of_play(house):
    game, p = house
    for _ in range(14):
        if engine.jail.jailed(p) or engine.jail.pending(p):    # a seeded year can end in gaol
            break
        game.act(p["id"], {"type": "sail", "dest": engine.home_of(p)})
        game.resolve()
        if game.s["phase"] == "sea":
            game._sea_force()
        if engine.jail.jailed(p) or engine.jail.pending(p):
            continue
        for slot, o in (p.get("offers") or {}).items():
            if o and not any(k["slot"] == slot for k in p.get("contracts") or []) and p["port"] == engine.home_of(p):
                game.act(p["id"], {"type": "contract", "op": "accept", "slot": slot})
    assert len([k for k in p.get("contracts") or [] if k["slot"] == "year"]) <= 1
    assert len([k for k in p.get("contracts") or [] if k["slot"] == "short"]) <= 1


def _quiet(p):
    for key in ("robbery", "promotions", "fights", "storm", "legend", "honour_queue", "mayor_commission", "mayor_commission_turn"):
        p.pop(key, None)
    p["battle"] = None


def _tea_job(game, p, **fields):
    home = engine.home_of(p)
    other = next(k for k in engine.PORTS if k != home and engine.sold_here(k, "tea"))
    base = dict(kind="delivery", port=other, good="tea", qty=20, due=game.s["turn"] + 3)
    base.update(fields)
    return other, _offer(game, p, "short", **base)


def test_jobs_are_a_slice_of_the_hold_with_a_perk(house):
    game, p = house
    p["cash"] = 50_000_000
    hold = game.capacity(p)
    floor = engine.R["contracts"]["min_qty"]
    for turn in range(40):
        game.s["turn"] = turn
        for slot, share in (("short", 0.35), ("year", 0.6)):
            o = game._new_offer(p, slot)
            if not o:
                continue
            assert o.get("perk")
            if slot == "short":
                assert o["perk"] in ("tax_holiday", "protection") and o["perk_months"] == 3
            if o["kind"] != "standing":
                assert o["qty"] <= max(floor, int(round(hold * share / 10.0)) * 10)


def test_nothing_is_due_after_the_game_ends(house):
    game, p = house
    last = game.s["years"] * 12 - 1
    for turn in (last - 3, last - 1, last):
        game.s["turn"] = turn
        for slot in ("short", "year"):
            o = game._new_offer(p, slot)
            assert o is None if turn == last else (o is None or o["due"] <= last)


def test_cargo_bought_in_the_jobs_port_delivers_nothing(house):
    game, p = house
    other, _ = _tea_job(game, p)
    game.act(p["id"], {"type": "contract", "op": "accept", "slot": "short"})
    p["port"], p["cash"] = other, 10_000_000
    p["cargo"] = {}
    game.act(p["id"], {"type": "buy", "good": "tea", "qty": 10})
    game.act(p["id"], {"type": "sell", "good": "tea", "qty": 10})
    assert p["contracts"][0]["got"] == 0
    p["cargo"]["tea"] = 20
    game.act(p["id"], {"type": "sell", "good": "tea", "qty": 20})
    assert not p["contracts"]


def test_buy_estimate_uses_only_prices_the_house_has_seen(house):
    game, p = house
    other, o = _tea_job(game, p)
    p["known"], p["tips"], p["cargo"] = {}, {}, {"tea": 5}
    p["port"] = other                                      # the only live price is the job's own port
    buy = game._job_buy(p, o)
    assert buy["have"] == 5 and buy["need"] == 15 and buy["port"] is None and buy["cost"] > 0
    source = next(k for k in engine.PORTS if k != other and engine.sold_here(k, "tea"))
    p["known"] = {source: {"turn": game.s["turn"] - 2, "prices": {"tea": 100}}}
    buy = game._job_buy(p, o)
    assert buy["port"] == source and buy["age"] == 2 and 1500 <= buy["cost"] < 2500


def test_an_excellent_offer_raises_the_notification(house):
    game, p = house
    _quiet(p)
    p["port"], p["cash"] = engine.home_of(p), 10_000_000
    p["offers"] = {}
    _, o = _tea_job(game, p, fee=int(game.worth(p) * 0.2))
    call = mayor_commission.settle(game, p)
    assert call and call["offer"] == o["id"]
    view = game.view(p["id"])["me"]["mayor_commission"]
    assert view["job"]["text"] and view["say"] == engine.tx(call["line"])
    game.act(p["id"], {"type": "mayor_commission_ack", "op": "later"})
    assert "mayor_commission" not in p and p["offers"]["short"]
    assert mayor_commission.settle(game, p) is None              # once per offer, and not again so soon


def test_every_line_is_heard_before_one_comes_round_again(house):
    game, p = house
    lines = ["l.mayor_commission.{}".format(i) for i in game._bank(mayor_commission.BANK)]
    assert len(lines) == 14 and all(k in strings.FAMILY for k in lines)
    assert sorted(game._draw(p, mayor_commission.BANK) for _ in lines) == sorted(lines)


def test_accepting_the_notification_takes_the_job(house):
    game, p = house
    _quiet(p)
    p["port"], p["cash"] = engine.home_of(p), 10_000_000
    p["offers"] = {}
    _tea_job(game, p, fee=int(game.worth(p) * 0.2))
    assert mayor_commission.settle(game, p)
    game.act(p["id"], {"type": "mayor_commission_ack", "op": "accept"})
    assert [k["slot"] for k in p["contracts"]] == ["short"] and "mayor_commission" not in p


def test_no_notification_for_a_plain_offer_a_busy_month_or_away_from_home(house):
    game, p = house
    _quiet(p)
    p["port"], p["cash"] = engine.home_of(p), 10_000_000
    p["offers"] = {}
    _, o = _tea_job(game, p, fee=100)
    assert mayor_commission.settle(game, p) is None              # a small fee
    o["fee"] = int(game.worth(p) * 0.2)
    p["storm"] = {"card": True}
    assert mayor_commission.settle(game, p) is None              # the month has its story
    p.pop("storm")
    p["port"] = o["port"]
    assert mayor_commission.settle(game, p) is None              # away
    p["port"] = engine.home_of(p)
    assert mayor_commission.settle(game, p)
