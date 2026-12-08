"""Checks the Voyage Chronicle's figures (chronicle.py) against recorded bot games.

  - a finished game gives every house its chapters, agreeing with the finale's book
  - the figures add up: periods, port calls, ranks, battles, the waterfall, the worst month
  - a chapter with nothing to tell is left out (None)
  - free play after the close changes nothing, and a running game gives nothing

Run from the project folder:  python tests/chronicle_test.py
"""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chronicle  # noqa: E402
import chronicle_text  # noqa: E402
import engine  # noqa: E402
import finale  # noqa: E402
import journal  # noqa: E402
import stats  # noqa: E402
import strings  # noqa: E402
from certificate_test import play_some  # noqa: E402
from stats_test import use_folder  # noqa: E402


def fresh():
    finale._books.clear()
    chronicle._books.clear()
    stats._cache.clear()
    stats._results.clear()


def check_house(h, book, final):
    periods = len(book["periods"]["labels"])
    b = h["breath"]
    assert b["worth"] == final["final_worth"] and h["place"] == final["place"] and h["rank"] == final["final_rank"]
    curve = h["fortune"]["curve"]
    assert curve[0][1] == b["start"] and curve[-1][1] == b["worth"]
    assert [t for t, _w in curve] == sorted({t for t, _w in curve})
    beats = h["fortune"]["beats"]
    assert beats[0]["kind"] == "start" and beats[-1]["kind"] == "end"
    assert [x["turn"] for x in beats] == sorted(x["turn"] for x in beats)

    p = h["passages"]
    if b["voyages"]:
        assert p["voyages"] == b["voyages"]
        for row in p["ports"]:
            assert len(p["heat"][row["port"]]) == periods
            assert sum(p["heat"][row["port"]]) == row["calls"], row
        assert len(p["weather"]["storm"]) == periods
    else:
        assert p is None

    g = h["golden"]
    if g:
        assert g["sale"]["profit"] > 0
        assert any(t == g["sale"]["turn"] for t, _d, _v in g["prices"])
        assert g["bought"] is None or g["bought"]["turn"] <= g["sale"]["turn"]

    climb = h["climb"]
    assert [r["id"] for r in climb["ranks"]] == [r["id"] for r in engine.CFG["ranks"]]
    assert [r["worth"] for r in climb["ranks"]] == engine.rank_thresholds(book["years"])
    assert sum(r["months"] for r in climb["ranks"]) > 0 and climb["top"]

    guns = h["guns"]
    if b["battles"]:
        assert guns["count"] == b["battles"] == sum(guns["outcomes"].values()) == len(guns["fights"])
        assert guns["won"] == b["won"]
    else:
        assert guns is None

    t = h["trade"]
    if t:
        assert len(t["wins"]) == len(t["losses"]) == periods and t["spread"]

    c = h["crown"]
    if c:
        assert all(s["value"] > 0 for s in c["income"] + c["costs"])
        assert c["kept"] == c["gain"] + sum(s["value"] for s in c["income"]) - sum(s["value"] for s in c["costs"])

    n = h["night"]
    if n:
        assert n["cost"] > 0 or n["ships"]
        assert any(row[0] == n["turn"] for row in n["series"])
        assert any(x["kind"] == "night" and x["turn"] == n["turn"] for x in beats)


def test_the_worst_month_adds_its_blows_together():
    h = stats._House("p1")
    h.blow(3, "robbed", 500)
    h.blow(7, "typhoon", 300, port="manila")
    h.blow(7, "sunk_cargo", 900)
    h.blow(7, "ship_lost", 0, name="Sea Swallow", ship="lorcha")
    rows = [(t, w) for t, w in zip(range(12), (10, 20, 30, 40, 50, 60, 70, 100, 40, 80, 120, 130))]
    n = chronicle._night(h, rows)
    assert n["turn"] == 7 and n["cost"] == 1200 and n["kind"] == "typhoon" and n["port"] == "manila"
    assert n["ships"] == [{"name": "Sea Swallow", "type": "lorcha"}]
    assert (n["before"], n["after"], n["recovered"]) == (100, 40, 3)
    assert n["series"][0][0] == 4 and n["series"][-1][0] == 11
    assert chronicle._night(stats._House("p2"), rows) is None


def test_a_house_that_never_traded_leaves_chapters_out():
    engine.configure()
    h = stats._House("p1")
    assert chronicle._golden(h, {}) is None
    assert chronicle._trade("p1", {"p1": h}, chronicle._Periods(0, 3)) is None
    assert chronicle._guns({"battles": []}) is None
    assert chronicle._purse(h, {"cargo": []}) is None


def test_every_bank_of_lines_has_both_wordings():
    import re
    says = {k: v for k, v in chronicle_text.EN.items() if k.startswith("chron.say.")}
    assert set(says) == set(chronicle_text.FAMILY)
    names = lambda text: sorted(re.findall(r"\{(\w+)\}", text))
    for key, text in says.items():
        stem, n = key.rsplit(".", 1)
        assert {stem + ".0", stem + ".1"} <= set(says) and n in "01", key      # the page picks between two
        assert strings.EN[key] == text and strings.FAMILY[key] == chronicle_text.FAMILY[key], key
        assert names(chronicle_text.FAMILY[key]) == names(text), key
        assert not names(text) or stem == "chron.say.golden.any", key


def test_the_picture_queue_paints_the_places_the_page_reads():
    import re
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    sys.path.insert(0, os.path.join(root, "tools"))
    import queue_chronicle_pictures as q
    with open(os.path.join(root, "web", "chronicle.js"), encoding="utf-8") as f:
        slots = f.read().split("const SLOTS = {", 1)[1].split("};", 1)[0]
    page = {k: (who, tag) for k, who, tag in re.findall(r'(\w+): \["(\w+)", "([\w-]+)"\]', slots)}
    assert page == {k: v[:2] for k, v in q.PLACES.items()}
    import queue_voyage_end_pictures as v
    with open(os.path.join(root, "web", "chronicle.js"), encoding="utf-8") as f:
        sides = dict(re.findall(r'(\w+): "(left|right)"', f.read().split("const SIDES = {", 1)[1].split("};", 1)[0]))
    assert set(v.SIDES) == set(v.SCENES) == set(q.PLACES)
    assert v.SIDES == dict(sides, **{k: "right" for k in q.PLACES if k.startswith("beat_")})
    for place in q.PLACES:
        for tier in q.pp.ALL_TIERS:
            job = q.job_for(place, tier, 1)
            assert q.pp.ADULT in job["prompt"] and "(age " in job["prompt"]
            assert (job["nsfw"] == "no") == (tier == "clean")
            assert {"chronicle", q.PLACES[place][1]} <= set(job["tags"].split(", "))


def test_the_group_shot_is_painted_from_its_cast():
    import config
    import group_shot
    import media
    import recipes
    cfg = config.defaults()
    cast = group_shot.DEFAULT_CAST
    for clean in (True, False):
        for tall in (False, True):
            text = group_shot.prompt(cfg, cast, clean, subject=group_shot.TALL if tall else group_shot.SUBJECT)
            assert "exactly four women" in text and "<image 4>" in text and "<image 5>" not in text
            assert text.count(group_shot.pp.ADULT) == 4 and text.count("(age ") == 4 and "gun battle" in text
            assert ("phone poster" in text) == tall
            for version, scene in group_shot.STATS.items():
                subject = "stats_{}{}".format(version, "_tall" if tall else "")
                text = group_shot.prompt(cfg, scene["cast"], clean, subject=subject)
                assert group_shot.SHAPES[subject] == ("13:28" if tall else "30:17")
                assert "exactly six women" in text and "<image 6>" in text and text.count("(age ") == 6
                assert scene["place"] in text and "gun battle" not in text and ("phone poster" in text) == tall
    import imagegen
    assert imagegen.ASPECTS["30:17"] == (1920, 1088) and imagegen.ASPECTS["13:28"] == (832, 1792)
    assert set(group_shot.SHAPES) <= {k for k, _name in media.SCENES}
    for n in range(2, 7):
        group_shot.prompt(cfg, list(cfg["characters"])[:n], True, subject=group_shot.TALL)
    assert not media.NSFW_WORDS.search(group_shot.prompt(cfg, list(cfg["characters"])[:6], True))
    for bad in (cast[:1], cast + ["lender", "taxlady", "customs"], ["bosun", "bosun"], ["bosun", "nobody"]):
        try:
            group_shot.prompt(cfg, bad, True)
            raise AssertionError(bad)
        except group_shot.CastError:
            pass
    picture = lambda url, nsfw, roles: {"kind": "persona", "subject": "bosun", "type": "image", "url": url, "nsfw": nsfw,
                                        "roles": roles, "tags": [], "enabled": True}
    items = [picture("/media/a.webp", True, ["portrait"]), picture("/media/w.webp", False, ["wallpaper"]),
             picture("/media/b.webp", False, ["idle"]), picture("/media/c.webp", False, ["portrait"])]
    cfg["characters"]["narrator"]["portrait"] = "/uploads/n.webp"
    assert group_shot.reference_urls(cfg, items, ["bosun", "narrator"]) == ["/media/c.webp", "/uploads/n.webp"]
    assert "finale" in [k for k, _name in media.SCENES]
    saved = recipes.clean_one({r["id"]: r for r in recipes.STARTERS}["finale_group_shot"])
    assert saved["cast"] == cast and saved["exact"] and saved["subjects"] == ["finale", "finale_tall"]
    old, path = dict(saved, subjects=["finale"], name="old"), recipes.PATH
    with tempfile.TemporaryDirectory() as d:          # a list saved before there were two shapes is brought along
        recipes.PATH = os.path.join(d, "r.json")
        try:
            recipes.save([old])
            assert recipes.load()[0]["subjects"] == ["finale", "finale_tall"]
        finally:
            recipes.PATH = path


def test_periods_are_months_for_a_short_voyage_and_years_for_a_long_one():
    engine.configure()
    short, long_ = chronicle._Periods(0, 12), chronicle._Periods(0, 59)
    assert short.by == "month" and len(short.labels) == 13
    assert long_.by == "year" and len(long_.labels) == 5
    assert long_.count([0, 11, 12, 59, 99]) == [2, 1, 0, 0, 1]


def test_a_finished_game_has_its_chronicle():
    tmp = tempfile.mkdtemp(prefix="chronicle_test_")
    try:
        use_folder(tmp)
        for years, seeds in ((5, range(1, 13)), (10, range(41, 53))):
            fresh()
            gid, game = play_some(seeds, years=years)
            assert game.s["phase"] == "ended"
            book, base = chronicle.book(gid), finale.book(gid)
            json.dumps(book)
            assert book["ok"] and book["years"] == years
            assert [h["id"] for h in book["houses"]] == [h["id"] for h in base["houses"]]
            for h, final in zip(book["houses"], base["houses"]):
                check_house(h, book, final)
            race = book["race"]
            assert len(race["houses"]) == len(book["houses"])
            for row in race["houses"]:
                assert len(row["worth"]) == len(race["turns"]) == len(race["dates"])
                assert row["worth"][-1] == next(h["breath"]["worth"] for h in book["houses"] if h["id"] == row["id"])
            assert book["honours"] == base["honours"]
            # anything journalled after the close (free play) changes nothing
            with open(journal.events_path(gid), "a", encoding="utf-8") as f:
                f.write(json.dumps({"turn": 999, "cat": "finance", "type": "robbed", "pid": book["houses"][0]["id"],
                                    "lost": 10 ** 9}) + "\n")
            fresh()
            assert chronicle.book(gid) == book
        fresh()
        running, _game = play_some(range(21, 33), years=5, stop_at=5)
        assert chronicle.book(running) is None
        assert chronicle.book("no-such-game") is None and chronicle.book("") is None
        import theatre                                # Admin > Scene Theatre offers only the finished games
        listed = {g["id"]: g["name"] for g in theatre.catalog()["chronicle"]["games"]}
        assert gid in listed and running not in listed and "10 years" in listed[gid]
    finally:
        fresh()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("all chronicle checks passed")
