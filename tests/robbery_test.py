"""The Robbery Story (owner's request, 22 Nov 2026; robbery.py).

One screen when the Captain is robbed, but ONLY when the month has no other story (no Sea Battle, jail, storm, Legend,
honour story or promotion). Run from the project folder:  python -m pytest tests/robbery_test.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import config  # noqa: E402
import engine  # noqa: E402
import robbery  # noqa: E402
import strings  # noqa: E402
from engine import Game, GOODS, PORTS  # noqa: E402


def setup(**rules):
    cfg = config.defaults()
    cfg["rules"]["weather"]["storm_chance"] = [0, 0, 0, 0]
    cfg["rules"]["pirates"].update({"chance": 0.0})
    cfg["rules"]["liyuen"]["chance"] = 0.0
    cfg["rules"]["fleet"]["upkeep_enabled"] = False
    cfg["rules"]["customs"]["enabled"] = False
    cfg["rules"]["jail"]["hostile_chance"] = 0.0
    cfg["rules"]["bank"].update({"mug_chance": 0.0, "mug_threshold": 100})
    cfg["rules"]["bank"]["whrob_chance"] = 0.0
    for path, value in rules.items():
        group, key = path.split("__")
        cfg["rules"][group][key] = value
    cfg, errors = config.validate(cfg)
    assert not errors, errors
    engine.configure(cfg)


def new_game(seed=1, cash=5000):
    """A started game, one quiet month in: the first month brings the Captain's first promotion, so it is played and
    closed here; the months the tests care about then have no story of their own."""
    g = Game(seed=seed)
    g.join("Ann", "")
    g.act("p1", {"type": "start"}, present=g.s["order"])
    p = g.s["players"]["p1"]
    g.resolve("all_ready", {"p1"})
    p["promotions"] = []
    p.pop("robbery", None)
    p.pop("mayor_commission", None)          # nor the Mayor's Commission Notification (mayor_commission.py), which also takes the month
    p["cash"] = cash
    return g, p


def hot(**rules):
    """Switch a rule on once the game is past its first month (engine.R is read live)."""
    for path, value in rules.items():
        group, key = path.split("__")
        engine.R[group][key] = value


def teardown_function(_fn):
    engine.configure(config.defaults())


def told(p, bank):
    """True when the Captain's Log holds one of Magpie's lines for this bank: the single line or any of bank.N."""
    import voice
    matcher = voice.Matcher(engine.TEXT)
    keys = [matcher.match(line)[0] or "" for line in p["log"]]
    return any(k == bank or k.startswith(bank + ".") for k in keys)


def month(g):
    g.resolve("all_ready", {"p1"})


def test_a_mugging_is_told_as_one_screen():
    setup()
    g, p = new_game(cash=3000)
    hot(bank__mug_chance=1.0)
    month(g)
    r = p.get("robbery")
    assert r and r["kind"] == "street" and r["silver"] > 0 and r["port"] == p["port"]
    assert r["left"] == int(p["cash"]) and "rob_cand" not in p
    v = g.view("p1")["me"]["robbery"]
    assert v and v["id"] == r["id"] and v["silver"] == r["silver"]
    assert told(p, "l.robbed"), "the Captain's Log still has her line"
    g.act("p1", {"type": "robbery_ack"}, present=["p1"])
    assert "robbery" not in p and g.view("p1")["me"]["robbery"] is None


def test_a_warehouse_break_in_names_what_was_taken():
    setup()
    g, p = new_game()
    hot(bank__whrob_chance=1.0)
    p["wh"] = {"rice": 100, "silk": 20}
    month(g)
    r = p.get("robbery")
    assert r and r["kind"] == "house" and r["goods"] and r["qty"] == sum(r["goods"].values())
    assert r["value"] > 0 and 0 < r["pct"] <= 100
    assert set(r["goods"]) <= {"rice", "silk"} and p["wh"]["rice"] < 100


def test_no_robbery_story_when_the_month_has_another_story():
    for other in ({"storm": {"card": True}}, {"legend": {"tale": "x"}}, {"jail_freed": {"port": "x"}},
                  {"honour_queue": [{"id": 1}]}, {"promotions": [{"id": 1}]}, {"robbery": {"id": 9}}):
        setup()
        g, p = new_game(cash=3000)
        hot(bank__mug_chance=1.0)
        p.update(other)
        month(g)
        mine = p.get("robbery")
        assert mine is None or mine == other.get("robbery"), other
        assert told(p, "l.robbed"), "it is still in the log: " + str(other)


def test_a_sea_battle_this_month_keeps_the_robbery_in_the_log():
    setup()
    g, p = new_game()
    p["rob_cand"] = [{"kind": "street", "port": p["port"], "value": 500, "silver": 500, "left": 100}]
    p["fights"] = [{"outcome": "won"}]
    assert robbery.settle(g, p) is None and "robbery" not in p and "rob_cand" not in p


def test_a_jailed_captain_is_not_told_a_robbery_story():
    setup()
    g, p = new_game()
    p["rob_cand"] = [{"kind": "house", "port": p["port"], "value": 500, "goods": {"rice": 5}, "qty": 5, "pct": 10}]
    p["jail"] = {"port": p["port"], "months": 3, "left": 2, "charge": "slip", "charges": ["slip"], "since": 0, "served": 1}
    assert robbery.settle(g, p) is None and "robbery" not in p


def test_the_bigger_loss_is_the_one_told_and_a_quiet_month_opens_it():
    setup()
    g, p = new_game()
    p["rob_cand"] = [{"kind": "street", "port": p["port"], "value": 300, "silver": 300, "left": 10},
                     {"kind": "house", "port": p["port"], "value": 900, "goods": {"rice": 5}, "qty": 5, "pct": 10}]
    s = robbery.settle(g, p)
    assert s and s["kind"] == "house" and s["id"] == 1 and p["robbery"] == s and "rob_cand" not in p
    g.act("p1", {"type": "robbery_ack"}, present=["p1"])
    p["rob_cand"] = [{"kind": "street", "port": p["port"], "value": 1, "silver": 1, "left": 0}]
    assert robbery.settle(g, p)["id"] == 2


def test_switched_off():
    setup()
    engine.R["robbery"] = {"enabled": False}
    try:
        g, p = new_game(cash=3000)
        hot(bank__mug_chance=1.0)
        month(g)
        assert "robbery" not in p and "rob_cand" not in p
    finally:
        engine.R.pop("robbery", None)


def test_the_wording_is_there_and_family_twins_keep_their_names():
    import re
    names = lambda t: sorted(set(re.findall(r"\{(\w+)\}", t)))   # noqa: E731
    for key in ("rob.eyebrow.street", "rob.eyebrow.house", "rob.title.street", "rob.title.house", "rob.btn",
                "rob.tile.silver", "rob.tile.left", "rob.tile.units", "rob.tile.value", "rob.taken", "m.robbery_ack"):
        assert key in strings.EN, key
    assert any(k.startswith("rob.cap.street.") for k in strings.EN) and any(k.startswith("rob.cap.house.") for k in strings.EN)
    for key, clean in strings.FAMILY.items():
        if key.startswith("rob."):
            assert names(clean) == names(strings.EN[key]), key


# ---- Magpie's dialogue bank (26 Nov 2026): l.robbed.N (street) and l.wh_robbed.N (warehouse) -----------------------
def _bank(prefix):
    keys, i = [], 0
    while "{}.{}".format(prefix, i) in strings.EN:
        keys.append("{}.{}".format(prefix, i))
        i += 1
    return keys


def test_the_banks_are_whole_and_hers():
    import re
    import cast
    names = lambda t: sorted(set(re.findall(r"\{(\w+)\}", t)))   # noqa: E731
    for prefix, fields in (("l.robbed", ["lost"]), ("l.wh_robbed", ["goods", "pct", "port"])):
        keys = _bank(prefix)
        assert len(keys) >= 8, prefix
        assert len({strings.EN[k] for k in keys}) == len(keys), "no two lines alike: " + prefix
        for k in keys:
            assert names(strings.EN[k]) == fields == names(strings.FAMILY[k]), k
            assert strings.FAMILY[k] != "" and cast.SAY[k] and cast.SAY_FAMILY[k], k
            assert not names(cast.SAY[k]) and not names(cast.SAY_FAMILY[k]), "spoken lines carry no amounts: " + k
            assert len(cast.SAY[k]) < 240 and len(strings.EN[k]) < 600, k
            assert cast.LINE_DEFAULTS[k] == "thieves", k
    # Line 0 is the line she has always said, so its recorded clip still plays.
    assert strings.EN["l.robbed.0"] == strings.EN["l.robbed"] and cast.SAY["l.robbed.0"] == cast.SAY["l.robbed"]
    assert strings.EN["l.wh_robbed.0"] == strings.EN["l.wh_robbed"] and cast.SAY["l.wh_robbed.0"] == cast.SAY["l.wh_robbed"]


def test_every_line_is_found_again_by_the_voice_in_both_ratings():
    import voice
    for rating in ("historical", "family"):
        cfg = config.defaults()
        cfg["content"]["rating"] = rating
        text = strings.resolve(cfg)
        matcher = voice.Matcher(text)
        for prefix, fields in (("l.robbed", {"lost": "$1,250"}),
                               ("l.wh_robbed", {"port": "Singapore", "pct": "25", "goods": "40 Rice, 10 Silk"})):
            for k in _bank(prefix):
                shown = text[k].format(**fields)
                key, got = matcher.match(shown)
                assert key and (key == prefix or key.startswith(prefix + ".")), (rating, k, key)
                assert text[key] == text[k], (rating, k, key)      # a twin of line 0 may answer to the old key
                assert got == fields, (rating, k, got)


def test_a_bank_line_is_drawn_without_repeating_until_all_are_heard():
    setup()
    g, p = new_game()
    for prefix in ("l.robbed", "l.wh_robbed"):
        n = len(_bank(prefix))
        first = [g._draw(p, prefix) for _ in range(n)]
        assert sorted(first) == sorted(_bank(prefix)), "every line once before any repeats: " + prefix
        again = [g._draw(p, prefix) for _ in range(n * 3)]
        assert all(a != b for a, b in zip([first[-1]] + again, again)), "never the same line twice running"
        assert all(again.count(k) == 3 for k in _bank(prefix))


def test_a_blanked_bank_falls_back_to_the_single_line():
    setup()
    g, p = new_game()
    saved = {k: engine.TEXT[k] for k in _bank("l.robbed")}
    try:
        for k in saved:
            engine.TEXT[k] = ""
        assert g._draw(p, "l.robbed") is None
        assert engine.tx(g._draw(p, "l.robbed") or "l.robbed", lost="$5") == engine.TEXT["l.robbed"].format(lost="$5")
    finally:
        engine.TEXT.update(saved)


def test_a_mugging_and_a_break_in_log_a_banked_line_and_the_story_finds_it():
    import voice
    import server
    setup()
    g, p = new_game(cash=3000)
    hot(bank__mug_chance=1.0)
    month(g)
    line = next(l for l in p["log"] if (voice.Matcher(engine.TEXT).match(l)[0] or "").startswith("l.robbed"))
    cfg = config.defaults()
    voice.PLAN.configure(cfg, engine.TEXT)
    story = server.Hub._robbery_story(None, {"robbery": p["robbery"], "log": [line], "port": p["port"]})
    assert story["text"] == line, "her story screen shows the line that is on the log"
    setup()
    g, p = new_game()
    hot(bank__whrob_chance=1.0)
    p["wh"] = {"rice": 100, "silk": 20}
    month(g)
    assert told(p, "l.wh_robbed")
    line = next(l for l in p["log"] if (voice.Matcher(engine.TEXT).match(l)[0] or "").startswith("l.wh_robbed"))
    story = server.Hub._robbery_story(None, {"robbery": p["robbery"], "log": [line], "port": p["port"]})
    assert story["text"] == line


def test_a_season_of_muggings_hears_all_eight_lines():
    import voice
    setup()
    g, p = new_game(cash=3000)
    seen = []
    for _ in range(8):
        p["cash"] = 3000
        p.pop("robbery", None)
        p["rob_cand"] = []
        hot(bank__mug_chance=1.0)
        month(g)
        m = voice.Matcher(engine.TEXT)
        seen += [l for l in p["log"] if (m.match(l)[0] or "").startswith("l.robbed")]   # the log holds the month's lines
    assert len(seen) == 8 and len(set(seen)) == 8, "eight muggings, eight different lines (a deck of eight)"
