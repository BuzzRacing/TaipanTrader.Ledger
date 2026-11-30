"""The Mayor's Dilemma (29 Nov 2026): rare, at home, one cargo and two buyers with a deadline; a side taken is a
delivery job; declining brings one blow from the back-stab deck."""
import config
import engine
import mayor_commission
import pytest
import strings
from mayor_dilemmas import DILEMMAS


@pytest.fixture
def house():
    original = engine.CFG
    cfg = config.defaults()
    cfg["rules"]["start"]["where"] = "home"
    engine.configure(cfg)
    game = engine.Game(seed=8)
    pid = game.pid_for_token(game.join("Sun", "Golden Tide"))
    game.act(pid, {"type": "start"})
    p = game.s["players"][pid]
    p["port"], p["cash"], p["customs"] = engine.home_of(p), 2_000_000, None
    game.s["turn"] = 20
    _quiet(p)
    try:
        yield game, p
    finally:
        engine.configure(original)


def _quiet(p):
    for key in ("robbery", "promotions", "fights", "storm", "legend", "honour_queue", "mayor_commission",
                "mayor_commission_turn", "mayor_revenge", "revenge_due"):
        p.pop(key, None)
    p["battle"] = None


def _take(game, p, key="famine", op="b"):
    note = mayor_commission.open_dilemma(game, p, key)
    assert note
    game.act(p["id"], {"type": "mayor_commission_ack", "op": op})
    return note


@pytest.mark.parametrize("key", [d["key"] for d in DILEMMAS])
def test_every_dilemma_can_be_staged_and_shown(house, key):
    game, p = house
    note = mayor_commission.open_dilemma(game, p, key)
    assert note, key
    a, b = note["sides"]["a"], note["sides"]["b"]
    assert len({a["port"], b["port"], engine.home_of(p)}) == 3
    for side in (a, b):
        assert engine.sold_here(side["port"], note["good"]) and side["fee"] > 0 and side["due"] > game.s["turn"]
    assert note["qty"] * engine.normal_price(note["good"]) <= engine.R["contracts"]["cost_cap"] * game.worth(p) + 1
    view = game.view(p["id"])["me"]["mayor_commission"]
    assert view["say"] == engine.tx("l.mayor_commission." + key) and view["sides"]["a"]["buy"] is not None
    for part in ("title", "story", "a", "b"):
        assert "md.{}.{}".format(key, part) in strings.EN
    assert "l.mayor_commission." + key in strings.FAMILY


def test_prizes_are_shares_of_net_worth(house):
    game, p = house
    worth = game.worth(p)
    note = mayor_commission.open_dilemma(game, p, "famine")
    assert note["sides"]["a"]["fee"] == pytest.approx(0.10 * worth, abs=100)
    assert note["sides"]["b"]["fee"] == pytest.approx(0.40 * worth, abs=100)


def test_the_famine_lifts_the_price_where_it_strikes(house):
    game, p = house
    before = {k: v.get("rice") for k, v in game.s["prices"].items()}
    note = mayor_commission.open_dilemma(game, p, "famine")
    port = note["sides"]["a"]["port"]
    assert game.s["prices"][port]["rice"] > before[port]
    assert any(sh["port"] == port and sh["good"] == "rice" for sh in game.s["shocks"])


def test_it_appears_rarely_at_home_and_without_repeats(house):
    game, p = house
    note = mayor_commission.settle(game, p)
    assert note
    assert mayor_commission.settle(game, p) is None                   # one is already on screen
    p.pop("mayor_commission")
    game.s["turn"] += 11
    assert mayor_commission.settle(game, p) is None                   # too soon
    game.s["turn"] += 1
    again = mayor_commission.settle(game, p)
    assert again and again["dilemma"] != note["dilemma"]


def test_not_early_away_from_home_or_in_a_busy_month(house):
    game, p = house
    game.s["turn"] = 3
    assert mayor_commission.settle(game, p) is None
    game.s["turn"] = 20
    p["storm"] = {"card": True}
    assert mayor_commission.settle(game, p) is None
    p.pop("storm")
    p["port"] = next(k for k in engine.PORTS if k != engine.home_of(p))
    assert mayor_commission.settle(game, p) is None
    p["port"] = engine.home_of(p)
    assert mayor_commission.settle(game, p)


def test_taking_a_side_snubs_the_other_and_pays_on_delivery(house):
    game, p = house
    note = mayor_commission.open_dilemma(game, p, "famine")
    other, mine = note["sides"]["a"]["port"], note["sides"]["b"]
    was = p["rep"][other]
    game.act(p["id"], {"type": "mayor_commission_ack", "op": "b"})
    assert p["rep"][other] == pytest.approx(was - 15)
    assert [k["slot"] for k in p["contracts"]] == ["dilemma"]
    game.s["turn"] += 12
    assert mayor_commission.settle(game, p) is None                   # not while a job is open
    p["port"], p["cargo"] = mine["port"], {"rice": note["qty"]}
    cash, home = p["cash"], p["rep"][engine.home_of(p)]
    game.act(p["id"], {"type": "sell", "good": "rice", "qty": note["qty"]})
    assert not p["contracts"] and p["cash"] - cash >= mine["fee"]
    assert p["rep"][engine.home_of(p)] > home


def test_the_kind_side_earns_standing_there_and_a_perk(house):
    game, p = house
    note = _take(game, p, "ashes", "a")
    side = note["sides"]["a"]
    assert side["perk"] in ("share", "tax_holiday")
    p["port"], p["cargo"] = side["port"], {"general": note["qty"]}
    p["rep"][side["port"]] = 40.0
    game.act(p["id"], {"type": "sell", "good": "general", "qty": note["qty"]})
    assert not p["contracts"] and p["rep"][side["port"]] >= 64


def test_a_missed_job_costs_home_standing_and_pays_nothing(house):
    game, p = house
    note = _take(game, p)
    rep, cash = p["rep"][engine.home_of(p)], p["cash"]
    game.s["turn"] = note["sides"]["b"]["due"] + 1
    game._contracts_month(p)
    assert not p["contracts"] and p["cash"] == cash and p["rep"][engine.home_of(p)] < rep


def test_declining_brings_one_blow_one_or_two_months_later(house):
    game, p = house
    _take(game, p, op="decline")
    assert not p.get("contracts")
    due = p["revenge_due"]
    assert due - game.s["turn"] in (1, 2)
    assert mayor_commission.strike(game, p, []) is None               # not yet
    assert mayor_commission.settle(game, p) is None                   # nothing new while one hangs over you
    game.s["turn"] = due
    blow = mayor_commission.strike(game, p, [])
    assert blow["card"] in mayor_commission.CARDS and "revenge_due" not in p
    assert mayor_commission.strike(game, p, []) is None               # one blow, never two


@pytest.mark.parametrize("card", ["standing", "robbery", "seizure", "gouge"])
def test_each_blow_does_its_harm_and_says_so(house, card):
    game, p = house
    p["cargo"] = {"tea": 100}
    rep, silver = p["rep"][engine.home_of(p)], p["cash"] + p["bank"]
    mayor_commission.strike(game, p, [], card=card)
    view = game.view(p["id"])["me"]["mayor_commission"]
    assert view["card"] == card and view["what"] and view["say"]
    if card == "standing":
        assert p["rep"][engine.home_of(p)] == pytest.approx(rep - 15)
    if card == "robbery":
        assert 0.09 * silver <= silver - p["cash"] - p["bank"] <= 0.26 * silver
    if card == "seizure":
        assert p["cargo"]["tea"] == 75
    game.act(p["id"], {"type": "mayor_commission_ack", "op": "ok"})
    assert game.view(p["id"])["me"]["mayor_commission"] is None


def test_the_gouge_lasts_one_visit_and_touches_only_buying(house):
    game, p = house
    good = next(g for g in engine.goods_of(p["port"]) if g in engine.table_of(p))
    buy, sell = game.quote(p, good, 10, "buy")[0], game.quote(p, good, 10, "sell")[0]
    mayor_commission.strike(game, p, [], card="gouge")
    assert game.quote(p, good, 10, "buy")[0] == buy * 4
    assert game.quote(p, good, 10, "sell")[0] == sell
    assert game.view(p["id"])["me"]["gouge"] == 4
    game.s["turn"] += 1
    mayor_commission.strike(game, p, [])
    assert game.quote(p, good, 10, "buy")[0] == buy


def test_the_jail_blow_locks_the_captain_up(house):
    game, p = house
    mayor_commission.strike(game, p, [], card="jail")
    assert engine.jail.jailed(p) and p["jail"]["charge"] == "mayor" and not p.get("mayor_revenge")


def test_a_licensed_cargo_is_marked_for_customs(house):
    game, p = house
    note = _take(game, p, "festival", "a")
    port = note["sides"]["a"]["port"]
    assert mayor_commission.permitted(p, port, "opium") and not mayor_commission.permitted(p, port, "tea")


def test_an_old_save_sheds_the_routine_offers(house):
    game, p = house
    p["offers"], p["year_goal"] = {"year": {"id": 1}}, 1
    p["mayor_commission"] = {"id": 1, "slot": "year", "offer": 1}
    again = engine.Game(game.s, seed=1)
    q = again.s["players"][p["id"]]
    assert "offers" not in q and "year_goal" not in q and "mayor_commission" not in q


def test_a_year_of_play_runs_through_dilemmas_and_blows(house):
    game, p = house
    for month in range(30):
        if engine.jail.jailed(p) or engine.jail.pending(p):
            break
        note = p.get("mayor_commission")
        if note:
            game.act(p["id"], {"type": "mayor_commission_ack", "op": "decline" if month % 2 else "a"})
        if p.get("mayor_revenge"):
            game.act(p["id"], {"type": "mayor_commission_ack", "op": "ok"})
        game.act(p["id"], {"type": "sail", "dest": engine.home_of(p)})
        game.resolve()
        if game.s["phase"] == "sea":
            game._sea_force()
