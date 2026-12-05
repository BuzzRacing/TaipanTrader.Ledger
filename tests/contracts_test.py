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


def test_commission_asks_for_one_fifth_of_the_fleet_hold(house):
    game, p = house
    note = mayor_commission.open_dilemma(game, p, "famine")
    assert note["qty"] == int(game.capacity(p) * 0.20 // 10) * 10


def test_prizes_are_shares_of_net_worth(house):
    game, p = house
    worth = game.worth(p)
    note = mayor_commission.open_dilemma(game, p, "famine")
    assert note["sides"]["a"]["fee"] == pytest.approx(worth / 15, abs=100)
    assert note["sides"]["b"]["fee"] == pytest.approx(4 * worth / 15, abs=100)
    p.pop("mayor_commission")
    note = mayor_commission.open_dilemma(game, p, "festival")
    assert note["sides"]["b"]["fee"] == pytest.approx(worth / 3, abs=100)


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


def _ready_for_every_card(game, p):
    p["cargo"], p["wh"] = {"tea": 100}, {"tea": 90}
    p["debt"], p["protect"], p["bank"] = 400_000.0, 6, 100_000.0
    p["ships"][0].update(hull=1, guns=8)


def test_a_card_is_only_drawn_when_it_can_hurt(house):
    game, p = house
    p["cargo"], p["wh"], p["depots"] = {}, {}, {}
    p["debt"], p["protect"] = 0.0, 0
    for sh in p["ships"]:
        sh.update(hull=engine.SHIPS[sh["type"]]["hull"], guns=0, cannons=0)
    for card in ("seizure", "fire", "loan", "protection", "shipyard", "guns"):
        assert not mayor_commission._can(game, p, card), card
    _ready_for_every_card(game, p)
    for card in mayor_commission.CARDS:
        assert mayor_commission._can(game, p, card), card


@pytest.mark.parametrize("card", [c for c in mayor_commission.CARDS if c != "jail"])
def test_every_card_has_its_words_and_weight(house, card):
    game, p = house
    _ready_for_every_card(game, p)
    assert mayor_commission.strike(game, p, [], card=card)
    view = game.view(p["id"])["me"]["mayor_commission"]
    assert "{" not in view["what"] + view["say"] + p["log"][-1] and not view["what"].startswith("md.")
    assert "l.mayor_commission.revenge_" + card in strings.FAMILY
    assert engine.R["contracts"]["w_" + card] > 0


def test_the_fire_and_the_loan(house):
    game, p = house
    _ready_for_every_card(game, p)
    mayor_commission.strike(game, p, [], card="fire")
    assert p["wh"]["tea"] == 60 and p["cargo"]["tea"] == 100
    silver = p["cash"] + p["bank"]
    mayor_commission.strike(game, p, [], card="loan")
    assert p["debt"] == 300_000 and p["cash"] + p["bank"] == silver - 100_000


def test_the_shakedown_multiplies_one_sailing_bill(house):
    game, p = house
    usual = game.dues(p)["total"]
    mayor_commission.strike(game, p, [], card="shakedown")
    bill = game.dues(p)
    least = p["shakedown"]["least"]
    assert least == pytest.approx(0.05 * game.worth(p), abs=1) and least > usual * 4
    assert bill["total"] == usual + least and bill["lines"][-1]["key"] == "shakedown"
    p["cash"] = 0.0
    assert game.dues(p)["lines"][-1]["amount"] == least             # fixed when it strikes
    game.s["turn"] += 1
    mayor_commission.strike(game, p, [])
    assert not any(ln["key"] == "shakedown" for ln in game.dues(p)["lines"]) and "shakedown" not in p


def test_the_shipyard_gouge_lasts_its_months(house):
    game, p = house
    sh = p["ships"][0]
    sh["hull"] = 1
    usual = game.repair_rate(p, sh, 1.0)
    mayor_commission.strike(game, p, [], card="shipyard")
    for _ in range(3):
        assert game.repair_rate(p, sh, 1.0) == pytest.approx(usual * 3)
        game.s["turn"] += 1
        mayor_commission.strike(game, p, [])
    assert game.repair_rate(p, sh, 1.0) == pytest.approx(usual) and "yard_gouge" not in p


def test_protection_and_guns_are_taken(house):
    game, p = house
    _ready_for_every_card(game, p)
    mayor_commission.strike(game, p, [], card="protection")
    assert p["protect"] == 0
    before = sum(s["guns"] for s in p["ships"])
    mayor_commission.strike(game, p, [], card="guns")
    assert sum(s["guns"] for s in p["ships"]) == before - (before + 3) // 4
    assert all(s["guns"] >= 0 for s in p["ships"])


def test_tipped_pirates_meet_the_next_voyage(house):
    game, p = house
    p["protect"], p["cash"] = 0, 50_000
    mayor_commission.strike(game, p, [], card="pirates")
    dest = next(k for k in engine.PORTS if k != p["port"])
    events = []
    game.on_event = events.append
    game.act(p["id"], {"type": "sail", "dest": dest})
    game.resolve()
    assert {"pirates", "battle"} <= {e["type"] for e in events} and "tipped" not in p
