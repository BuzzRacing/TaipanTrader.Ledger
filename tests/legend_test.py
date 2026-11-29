"""Legends (owner's decisions, 20 Nov 2026; project doc "SeaTrader Legends Library").

Run from the project folder:  python -m pytest tests/legend_test.py
"""
import copy
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import cast  # noqa: E402
import config  # noqa: E402
import engine  # noqa: E402
import legend  # noqa: E402
import legend_cast  # noqa: E402
import legend_tales  # noqa: E402
import strings  # noqa: E402
from engine import Game, GameError, GOODS, SHIPS  # noqa: E402


NEW = ("jonah", "bond", "hunger", "robe", "ledger")        # the second set (25 Nov 2026)


def setup(only="palace", **rules):
    """Only one Legend is on unless a test asks for another, so the first Legend's tests read as they always did."""
    cfg = config.defaults()
    for tid in ("palace",) + NEW:
        cfg["rules"]["legend"]["tale_" + tid] = (tid == only)
    cfg["rules"]["weather"]["storm_chance"] = [0, 0, 0, 0]
    cfg["rules"]["weather"].update({"offcourse": 0.0})
    cfg["rules"]["pirates"].update({"chance": 0.0})
    cfg["rules"]["liyuen"]["chance"] = 0.0
    cfg["rules"]["fleet"]["upkeep_enabled"] = False
    cfg["rules"]["bank"]["mug_chance"] = 0.0
    cfg["rules"]["customs"]["enabled"] = False
    cfg["rules"]["jail"]["enabled"] = False
    cfg["rules"]["legend"]["eager"] = True
    for path, value in rules.items():
        group, key = path.split("__")
        cfg["rules"][group][key] = value
    cfg, errors = config.validate(cfg)
    assert not errors, errors
    engine.configure(cfg)


def new_game(seed=1, cash=50000, cargo=None, port="hongkong"):
    g = Game(seed=seed)
    g.join("Ann", "")
    g.act("p1", {"type": "start"}, present=g.s["order"])
    p = g.s["players"]["p1"]
    p["port"] = port
    p["cargo"] = dict(cargo or {})
    p["basis"] = {k: GOODS[k]["base"] for k in p["cargo"]}
    p["cash"] = cash
    return g, p


def teardown_function(_fn):
    engine.configure(config.defaults())


def sail(g, p, dest):
    g.act("p1", {"type": "sail", "dest": dest, "orders": "run"}, present=["p1"])
    g.resolve("all_ready", {"p1"})


def choose(g, key):
    return g.act("p1", {"type": "legend", "choice": key}, present=["p1"])


def done(g):
    return g.act("p1", {"type": "legend", "done": True}, present=["p1"])


def hop(g, p):
    """One voyage to anywhere but Nagasaki and where she lies."""
    sail(g, p, "manila" if p["port"] != "manila" else "hongkong")


def next_chapter(g, p, limit=60):
    """Sail about until the next chapter opens."""
    for _ in range(limit):
        hop(g, p)
        if p.get("legend"):
            return p["legend"]
    raise AssertionError("the next chapter never came")


def test_the_library_is_sound():
    assert legend_tales.check() == []
    en, fam, spoken = legend_tales.text_keys()
    for key, who in spoken.items():
        assert who == legend_tales.T or who in legend_cast.TELLERS or who in cast.CHARACTERS, key
        assert not re.search(r"\d", en[key]), (key, en[key])          # no amounts in a spoken line
        assert set(re.findall(r"\{(\w+)\}", en[key])) <= {"port"}, key
        assert strings.EN[key] == en[key]
    for key in fam:
        assert strings.FAMILY[key] == fam[key] and fam[key] != en[key], key
    for cid in legend_cast.TELLERS:
        ch = cast.CHARACTERS[cid]
        assert ch["voice_id"] and ch["portrait_prompt"] and "{" not in ch["portrait_prompt"], cid
    for tid, tale in legend_tales.TALES.items():
        assert tale["teller"] in legend_cast.STORYTELLERS
        assert 2 <= len(tale["chapters"]) <= 4
        for cid in tale["cast"]:
            assert cid in cast.CHARACTERS, (tid, cid)
    assert set(NEW) | {"palace"} == set(legend_tales.TALES)
    assert config.defaults()["rules"]["legend"]["tale_" + "ledger"] is True


def test_no_legends_when_switched_off():
    setup(legend__enabled=False)
    g, p = new_game()
    sail(g, p, "nagasaki")
    assert not p.get("legend") and g.view("p1", {"p1"})["me"]["legend"] is None
    setup(legend__tale_palace=False)
    g, p = new_game()
    sail(g, p, "nagasaki")
    assert not p.get("legend")


def test_a_legend_opens_on_the_landfall_and_takes_no_time():
    setup()
    g, p = new_game()
    sail(g, p, "manila")
    assert not p.get("legend")                      # this one begins at Nagasaki
    sail(g, p, "nagasaki")
    turn = g.s["turn"]
    v = g.view("p1", {"p1"})["me"]["legend"]
    assert v["tale"] == "palace" and v["n"] == 1 and v["of"] == 3 and v["teller"] == "teller_drowned"
    assert len(v["beats"]) == 3 and all(b["text"] and b["side"] == "left" for b in v["beats"])
    assert v["beats"][0]["text"] == engine.tx("legend.frame.teller_drowned.0")
    assert [c["key"] for c in v["choices"]] == ["free", "sell", "keep"] and not v["done"]
    assert any("Palace Beneath the Waves" in line for line in p["log"])
    cash = p["cash"]
    choose(g, "sell")
    v = g.view("p1", {"p1"})["me"]["legend"]
    assert v["done"] and v["more"] and not v["choices"] and len(v["beats"]) == 1
    stake = legend.stake(g, p)
    gained = p["cash"] - cash
    assert 0.6 * 0.70 * v["stake"] <= gained <= 0.6 * 1.30 * v["stake"], (gained, stake)
    assert {"kind": "silver", "amount": gained} in v["tally"]
    done(g)
    assert not p.get("legend") and g.s["turn"] == turn and g.s["phase"] == "port"
    run = p["legends"]["runs"]["palace"]
    assert run["ch"] == 1 and run["flags"] == ["sold"] and run["due"] > turn
    assert g.view("p1", {"p1"})["me"]["legends"] == [
        {"tale": "palace", "title": "The Palace Beneath the Waves", "state": "running", "chapter": 1, "of": 3}]


def test_wrong_answers_are_refused():
    setup()
    g, p = new_game()
    with pytest.raises(GameError):
        choose(g, "free")                           # no Legend open
    sail(g, p, "nagasaki")
    with pytest.raises(GameError):
        choose(g, "burn it")
    with pytest.raises(GameError):
        done(g)                                     # not before the story is finished
    choose(g, "free")
    with pytest.raises(GameError):
        choose(g, "sell")                           # one answer only
    done(g)


def test_the_choice_comes_back_in_the_next_chapter():
    setup()
    g, p = new_game(cargo={"tea": 40})
    sail(g, p, "nagasaki")
    choose(g, "sell")
    done(g)
    due = p["legends"]["runs"]["palace"]["due"]
    L = next_chapter(g, p)
    assert g.s["turn"] >= due and L["ch"] == 1 and L["node"] == "sold"
    v = g.view("p1", {"p1"})["me"]["legend"]
    assert v["scene"] == "deep" and [c["key"] for c in v["choices"]] == ["pay", "serve", "refuse"]
    assert {b["who"] for b in v["beats"]} == {"teller_drowned", "legend_otohime"}
    assert [b["side"] for b in v["beats"] if b["who"] == "legend_otohime"] == ["right"]
    hull = [sh["hull"] for sh in p["ships"]]
    tea = p["cargo"]["tea"]
    choose(g, "refuse")
    assert all(0 < sh["hull"] < h for sh, h in zip(p["ships"], hull))        # hurt, never sunk
    assert p["cargo"].get("tea", 0) < tea
    done(g)
    assert p["legends"]["runs"]["palace"]["flags"] == ["sold", "enemy"]
    L = next_chapter(g, p)
    assert L["ch"] == 2 and L["node"] == "grudge"                             # no box: the sea is owed
    choose(g, "offer")
    done(g)
    assert p["legends"]["done"] == ["palace"] and not p["legends"]["runs"]
    assert any("is told" in line for line in p["log"])
    for _ in range(6):                                                       # told once, never again
        sail(g, p, "nagasaki" if p["port"] != "nagasaki" else "hongkong")
        assert not p.get("legend")


def test_sea_silk_fills_the_hold_and_the_rest_comes_as_silver():
    setup()
    g, p = new_game(cash=4000000)
    sail(g, p, "nagasaki")
    choose(g, "free")
    done(g)
    next_chapter(g, p)
    room = g.capacity(p) - g.used(p)
    cash = p["cash"]
    choose(g, "trade")
    tally = p["legend"]["tally"]
    silk = next(t for t in tally if t["kind"] == "cargo")
    assert silk["good"] == "silk" and silk["qty"] == room == p["cargo"]["silk"] and g.used(p) == g.capacity(p)
    assert p["basis"]["silk"] == 0                                           # a gift costs nothing
    assert p["cash"] > cash                                                  # what would not fit came as silver
    assert "box" in p["legends"]["runs"]["palace"]["flags"]


def test_a_price_too_big_for_the_purse_goes_to_the_bank_then_the_books():
    setup()
    g, p = new_game(cash=1000)
    sail(g, p, "nagasaki")
    choose(g, "sell")
    done(g)
    next_chapter(g, p)
    p["cash"], p["bank"], debt = 300, 500, p["debt"]
    owed_about = p["legend"]["stake"]
    choose(g, "pay")
    paid = next(t for t in p["legend"]["tally"] if t["kind"] == "silver")
    assert p["cash"] == 0 and p["bank"] == 0
    assert paid["amount"] < 0 and paid["debt"] == -paid["amount"] - 800 == round(p["debt"] - debt)
    assert 0.7 * owed_about <= -paid["amount"] <= 1.3 * owed_about


def walk(g, seen):
    """Play every road from here to the end of the chapter (on copies), collecting the end nodes."""
    L = g.s["players"]["p1"]["legend"]
    if L["done"]:
        seen.add(L["node"])
        done(g)
        return
    node = legend_tales.TALES[L["tale"]]["chapters"][L["ch"]]["nodes"][L["node"]]
    for key, _label, _to in node["choices"]:
        g2 = copy.deepcopy(g)
        choose(g2, key)
        walk(g2, seen)


def test_every_road_of_every_chapter_can_be_walked():
    setup()
    for first, second in (("free", ("stay", "home", "trade")), ("sell", ("pay", "serve", "refuse")),
                          ("keep", ("give", "ransom"))):
        for nxt in second:
            g, p = new_game(seed=3, cargo={"rice": 30})
            sail(g, p, "nagasaki")
            choose(g, first)
            done(g)
            next_chapter(g, p)
            choose(g, nxt)
            assert p["legend"]["done"]
            done(g)
            next_chapter(g, p)
            ends = set()
            walk(g, ends)
            assert ends, (first, nxt)
            assert p["cash"] >= 0 and all(sh["hull"] > 0 for sh in p["ships"])


def test_the_dice_in_the_box_are_the_legends_own():
    setup()
    outcomes = set()
    for seed in range(1, 13):
        g, p = new_game(seed=seed)
        g.s["game_id"] = "g{}".format(seed)
        sail(g, p, "nagasaki")
        choose(g, "keep")
        done(g)
        next_chapter(g, p)
        choose(g, "give")
        done(g)
        next_chapter(g, p)
        g2 = copy.deepcopy(g)
        choose(g, "open")
        choose(g2, "open")
        assert p["legend"]["node"] == g2.s["players"]["p1"]["legend"]["node"]      # the same roll every time
        outcomes.add(p["legend"]["node"])
    assert outcomes <= {"open_bad", "open_good", "open_empty"} and len(outcomes) >= 2


def test_legends_are_rare_in_a_real_game():
    setup(legend__eager=False)
    g, p = new_game()
    sail(g, p, "nagasaki")
    assert not p.get("legend")                      # none before the first month set in Admin
    while g.s["turn"] < 100 and not p.get("legend"):
        sail(g, p, "nagasaki" if p["port"] != "nagasaki" else "hongkong")
    assert p.get("legend") and g.s["turn"] >= legend.rules()["first_month"]
    setup(legend__eager=False, legend__max_ten=0)
    g, p = new_game()
    for _ in range(30):
        sail(g, p, "nagasaki" if p["port"] != "nagasaki" else "hongkong")
        assert not p.get("legend")


@pytest.mark.parametrize("years,most", [(5, 2), (9, 2), (10, 3), (11, 4), (20, 4), (39, 4), (40, 5), (50, 5)])
def test_the_most_legends_follows_the_game_length(years, most):
    setup()
    g, _ = new_game()
    g.s["years"] = years
    assert legend.per_game(g) == most


def test_no_more_legends_begin_than_the_game_length_allows():
    setup(legend__eager=False, legend__max_ten=1)
    g, p = new_game()
    p["legends"] = {"started": 1}
    for _ in range(30):
        sail(g, p, "nagasaki" if p["port"] != "nagasaki" else "hongkong")
        assert not p.get("legend")


def test_the_storyteller_follows_the_admin_setting():
    setup(legend__teller="teller_tavern")
    g, p = new_game()
    sail(g, p, "nagasaki")
    assert p["legend"]["teller"] == "teller_tavern"
    beats = g.view("p1", {"p1"})["me"]["legend"]["beats"]
    assert all(b["who"] == "teller_tavern" for b in beats)
    assert beats[0]["text"] == engine.tx("legend.frame.teller_tavern.0")
    setup(legend__teller="random")
    g, p = new_game()
    sail(g, p, "nagasaki")
    assert p["legend"]["teller"] in legend_cast.STORYTELLERS


def test_every_road_is_told_quickly():
    """Owner's decision, 21 Nov 2026: the Legends ran about half too long. An opening is at most 3 lines and no
    road through a chapter, from the bell stopping to the Reckoning card, is more than 6."""
    def longest(nodes, name):
        node = nodes[name]
        n = len(node.get("beats") or ())
        nxt = [c[2] for c in node.get("choices") or ()] + ([node["goto"]] if node.get("goto") else [])
        nxt += [t for _w, t in node.get("roll") or ()]
        for opts in (node.get("roll_if") or {}).values():
            nxt += [t for _w, t in opts]
        return n + max([longest(nodes, t) for t in nxt] or [0])
    for tid, tale in legend_tales.TALES.items():
        for ch in tale["chapters"]:
            for _flag, start in ch["start"]:
                assert len(ch["nodes"][start]["beats"]) <= 3, (tid, ch["id"], start)
                assert longest(ch["nodes"], start) <= 6, (tid, ch["id"], start)


# ---- the second set (25 Nov 2026; legend_tales_more.py) -------------------------------------------------------
START = {"jonah": None, "ledger": None, "bond": "singapore", "hunger": "saigon", "robe": "foochow"}


def begin(tid, seed, **rules):
    """A new game with only this Legend on, and its first chapter open."""
    import random as _r
    setup(only=tid, **rules)
    g, p = new_game(seed=seed, cash=200000, cargo={"tea": 20})
    g.s["game_id"] = "g{}".format(seed)
    sail(g, p, START[tid] or "manila")
    assert p.get("legend") and p["legend"]["tale"] == tid, tid
    return g, p, _r.Random("{}:{}".format(tid, seed))


def play(g, p, pick):
    """Play a Legend to its end, choosing with pick(question node, choices); returns the nodes met."""
    met, tid = [], p["legend"]["tale"]
    for _ in range(8):
        if not p.get("legend"):
            break
        while not p["legend"]["done"]:
            L = p["legend"]
            node = legend_tales.TALES[tid]["chapters"][L["ch"]]["nodes"][L["node"]]
            choose(g, pick(L, node))
        met.append((p["legend"]["ch"], p["legend"]["node"]))
        done(g)
        if tid in p["legends"]["done"]:
            break
        next_chapter(g, p)
    return met


@pytest.mark.parametrize("tid", NEW)
def test_every_new_legend_opens_where_it_should_and_can_be_played(tid):
    g, p, _r = begin(tid, 1)
    v = g.view("p1", {"p1"})["me"]["legend"]
    assert v["of"] == 3 and v["n"] == 1 and v["teller"] == legend_tales.TALES[tid]["teller"]
    assert 1 <= len(v["beats"]) <= 3 and all(b["text"] for b in v["beats"]) and v["choices"]
    assert v["scene"] in ("port", "sea", "deep") and set(v["cast"]) <= set(cast.CHARACTERS)
    play(g, p, lambda L, node: node["choices"][0][0])
    assert tid in p["legends"]["done"] and p["cash"] >= 0 and all(sh["hull"] > 0 for sh in p["ships"])


@pytest.mark.parametrize("tid", NEW)
def test_every_road_of_every_new_legend_is_met(tid):
    """Random choices over many games: every node of every chapter is reached, and nobody is ever sunk or left
    with a negative purse."""
    seen = set()
    tale = legend_tales.TALES[tid]
    for seed in range(1, 70):
        g, p, rnd = begin(tid, seed)
        for ch, node in play(g, p, lambda L, node: rnd.choice(node["choices"])[0]):
            seen.add((ch, node))
        assert p["cash"] >= 0 and all(sh["hull"] > 0 for sh in p["ships"])
    every = {(i, n) for i, ch in enumerate(tale["chapters"]) for n, nd in ch["nodes"].items() if nd.get("end")}
    assert every <= seen, sorted(every - seen)


@pytest.mark.parametrize("tid", NEW)
def test_the_right_answers_earn_the_share_and_a_wrong_one_does_not(tid):
    def right(L, node):
        marked = legend_tales.TALES[tid]["chapters"][L["ch"]]["right"][L["node"]]
        return marked[0]

    def wrong(L, node):
        marked = legend_tales.TALES[tid]["chapters"][L["ch"]]["right"].get(L["node"], ())
        return next(c[0] for c in node["choices"] if c[0] not in marked)

    g, p, _r = begin(tid, 2)
    play(g, p, right)
    assert "legend" in (p.get("honours") or {}), tid
    assert p["honours"]["legend"]["tale"] == tid and len(p["honours"]["legend"]["right"]) >= 2
    g, p, _r = begin(tid, 2)
    play(g, p, wrong)
    assert "legend" not in (p.get("honours") or {}), tid


@pytest.mark.parametrize("tid", NEW)
def test_the_right_answer_costs_the_bigger_prize(tid):
    """Owner's rule: the right answer is the generous one and costs the Captain the bigger prize. At the first
    question every wrong road pays at least as much silver as the right one."""
    tale = legend_tales.TALES[tid]
    ch = tale["chapters"][0]
    node = ch["nodes"][ch["start"][-1][1]]
    marked = ch["right"][ch["start"][-1][1]]

    def pay(name):
        return sum(fx[1] for fx in ch["nodes"][name].get("fx", ()) if fx[0] == "silver")
    right = max(pay(c[2]) for c in node["choices"] if c[0] in marked)
    other = max(pay(c[2]) for c in node["choices"] if c[0] not in marked)
    assert other >= right, tid
