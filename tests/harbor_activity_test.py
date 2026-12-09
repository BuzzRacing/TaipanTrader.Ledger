"""Checks the real-world numbers and route split for Harbor Activity."""

from datetime import date, datetime, timedelta
import json
import os
import re
from threading import RLock
from types import SimpleNamespace

import engine
import harbor_activity
import harbor_activity_text
import journal
import media
import picture_use
import server
import strings
import usage


def _event(when, pid="p1", action="buy", **extra):
    return dict({"t": int(when.timestamp() * 1000), "pid": pid, "type": action, "do": "act"}, **extra)


def _journal(folder, gid, rows):
    directory = folder / gid
    directory.mkdir()
    (directory / "meta.json").write_text(json.dumps({"id": gid}), encoding="utf-8")
    (directory / "events.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _setup(monkeypatch, folder, voices=()):
    monkeypatch.setattr(journal, "GAMES", str(folder))
    monkeypatch.setattr(usage, "history", lambda: voices)
    monkeypatch.setattr(picture_use, "daily", lambda: {"since": None, "files": {}, "days": {}, "hours": {}})


def test_actions_sessions_and_midnight(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    today = datetime.combine(date.today(), datetime.min.time())
    earlier = today - timedelta(seconds=20)
    _journal(tmp_path, "gHistory", [
        _event(earlier), _event(today + timedelta(seconds=10), action="unmapped-action"),
        _event(today + timedelta(seconds=12), pid="p2", action="sail"),
        _event(today + timedelta(seconds=14), do="", cat="market"),
        _event(today + timedelta(seconds=16), do="", cat="rejected", a={"type": "buy"}),
        _event(today + timedelta(seconds=310), action="bank"),
    ])
    report = harbor_activity.report("gHistory")
    yesterday, current = report["days"]
    assert (yesterday["a"], yesterday["s"], yesterday["t"], yesterday["h"][23]) == (1, 1, 20, 1)
    assert (current["a"], current["s"], current["t"], current["r"]) == (3, 2, 10, 1)
    assert yesterday["gaps"] == {30: 1}
    assert current["h"][0] == 3
    assert current["c"][report["categories"].index("Other")] == 1
    assert current["d"] == [2, 0, 0, 0]
    assert report["journalCount"] == report["games"] == 1


def _noon():
    return datetime.combine(date.today(), datetime.min.time()) + timedelta(hours=12)


def test_action_types_refusals_and_session_lengths(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    noon = _noon()
    _journal(tmp_path, "gTypes", [
        _event(noon), _event(noon + timedelta(seconds=10)), _event(noon + timedelta(seconds=20), action="bank"),
        _event(noon + timedelta(seconds=25), action="buy_ship", do="", cat="rejected", a={"type": "buy_ship"}),
        _event(noon + timedelta(seconds=26), action="sell", do="", cat="rejected"),
        _event(noon + timedelta(seconds=420), action="sail"),
    ])
    report = harbor_activity.report(None)
    day = report["days"][-1]
    assert day["at"] == {"buy": 2, "bank": 1, "sail": 1}
    assert day["rt"] == {"buy_ship": 1}
    assert sorted(day["sl"]) == [0, 20]
    assert report["actionAreas"]["Market"] == ["buy", "sell", "buy_lot", "counter", "depot"]
    json.dumps(report)


def test_hour_buckets(monkeypatch, tmp_path):
    noon = _noon()
    stamp = int((noon + timedelta(seconds=5)).timestamp())
    _setup(monkeypatch, tmp_path, voices=[[stamp, "k.one", 0, "g1", "", "", ""], [stamp, "k.one", 1, "g1", "", "", ""]])
    _journal(tmp_path, "gHours", [
        _event(noon), _event(noon + timedelta(seconds=10), action="bank"),
        _event(noon + timedelta(seconds=12), do="", cat="rejected", a={"type": "buy"}),
        _event(noon + timedelta(hours=2)),
    ])
    day = harbor_activity.report(None)["days"][-1]
    assert set(day["hx"]) == {"12", "14"}
    assert day["hx"]["12"]["a"] == 2 and day["hx"]["12"]["r"] == 1
    assert day["hx"]["12"]["at"] == {"buy": 1, "bank": 1} and day["hx"]["12"]["rt"] == {"buy": 1}
    assert day["hx"]["12"]["t"] == 10
    assert (day["hx"]["12"]["shown"], day["hx"]["12"]["heard"]) == (1, 1)
    assert sum(b["a"] for b in day["hx"].values()) == day["a"]
    json.dumps(day)


def test_active_time_splits_at_the_hour_and_midnight(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    today = datetime.combine(date.today(), datetime.min.time())
    _journal(tmp_path, "gEdge", [_event(today - timedelta(seconds=40)), _event(today + timedelta(seconds=20)),
                                 _event(today + timedelta(minutes=59, seconds=50)),   # idle gap: not counted
                                 _event(today + timedelta(hours=1, seconds=30))])
    yesterday, current = harbor_activity.report(None)["days"]
    assert yesterday["hx"]["23"]["t"] == 40                       # 60 s gap across midnight: 40 s / 20 s
    assert current["hx"]["0"]["t"] == 20 + 10                     # 40 s gap across 01:00: 10 s / 30 s
    assert current["hx"]["1"]["t"] == 30
    for day in (yesterday, current):
        assert sum(b.get("t", 0) for b in day["hx"].values()) == day["t"]


def _voyage(start, seats=("p1",), turns=6, count=25):
    return [_event(start + timedelta(seconds=25 * n), pid=seats[n % len(seats)], turn=1 + n * turns // count)
            for n in range(count)]


def test_voyage_rows_trials_and_the_game_in_progress(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    noon = _noon()
    over = {"t": int((noon + timedelta(seconds=700)).timestamp() * 1000), "type": "game_over", "turn": 14}
    _journal(tmp_path, "gDone", _voyage(noon, seats=("p1", "p2"), turns=13) + [over])
    _journal(tmp_path, "gQuit", _voyage(noon) + [{k: v for k, v in _event(noon + timedelta(seconds=630)).items()}])
    with open(tmp_path / "gQuit" / "events.jsonl", "a", encoding="utf-8") as cut:
        cut.write('{"t": 12, "pid": "p1", "do": "ac')
    _journal(tmp_path, "gTiny", _voyage(noon, count=3))
    _journal(tmp_path, "gNow", _voyage(noon))
    report = harbor_activity.report("gNow")
    assert {(v["months"], v["seats"], v["finished"]) for v in report["voyages"]} == {(14, 2, True), (6, 1, False)}
    assert report["trials"] == 1
    today = date.today().isoformat()
    keys = {"id", "start", "end", "active", "actions", "months", "seats", "finished", "years", "worth", "rank", "refused",
            "fights", "won", "lost", "storms", "caught", "promotions", "legends", "spark"}
    assert all(set(v) == keys and v["start"] == today
               for v in report["voyages"])
    assert sorted(v["actions"] for v in report["voyages"]) == [25, 26]
    assert "p1" not in json.dumps(report["voyages"])
    sittings = report["days"][-1]["ss"]
    ids = {v["id"] for v in report["voyages"]}
    assert {s["v"] for s in sittings} == ids | {"live", "trial"}
    assert "gNow" not in json.dumps(report["days"])


def test_each_sitting_has_its_start_length_actions_and_months(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    noon = _noon()
    _journal(tmp_path, "gSit", [_event(noon, turn=3), _event(noon + timedelta(seconds=40), turn=4),
                                _event(noon + timedelta(seconds=400), turn=5)])
    day = harbor_activity.report(None)["days"][-1]
    assert sorted((s["b"], s["l"], s["a"], s["m"]) for s in day["ss"]) == [(43200, 40, 2, [3, 4]), (43600, 0, 1, [5, 5])]


def _snapshot(when, turn, firms):
    return {"t": int(when.timestamp() * 1000), "cat": "snapshot", "type": "turn_begin", "turn": turn, "firms": firms}


def _years(folder, gid, years):
    (folder / gid / "meta.json").write_text(json.dumps({"id": gid, "years": years, "players": [{"name": "Anthony"}]}),
                                            encoding="utf-8")


def test_voyage_story_figures_and_month_curves(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    noon = _noon()
    mark = lambda seconds, cat, kind: dict(_event(noon + timedelta(seconds=seconds), action=kind, do="", cat=cat))
    fleet = lambda worth, ships, rank: {"id": "p1", "name": "Anthony", "firm": "Silver Fern", "worth": worth, "rank": rank,
                                        "ships": [{"name": "Moist Maiden"}] * ships}
    rival = {"id": "p2", "name": "Rival", "firm": "Black Flag", "worth": 9000, "rank": "Clerk", "ships": [{}, {}, {}]}
    rows = _voyage(noon, turns=13) + [
        _snapshot(noon + timedelta(seconds=60), 1, [fleet(500, 1, "Clerk"), rival]),
        _snapshot(noon + timedelta(seconds=130), 2, [fleet(20000, 2, "Trader"), rival]),
        {"t": 5, "cat": "snapshot", "type": "turn_begin", "turn": 3, "firms": "damaged"},
        mark(70, "battle", "battle"), mark(71, "battle", "battle"), mark(72, "battle", "won"),
        mark(73, "voyage", "ship_lost"), mark(74, "voyage", "storm_damage"), mark(75, "customs", "caught_fine"),
        mark(76, "players", "promotion"), mark(77, "legend", "told"),
        mark(78, "rejected", "buy") | {"a": {"type": "buy"}},
        {"t": int((noon + timedelta(seconds=700)).timestamp() * 1000), "type": "game_over", "turn": 14,
         "standings": [{"id": "p1", "name": "Anthony", "firm": "Silver Fern", "worth": 31000, "rank": "Tai-Pan"}]},
        # free play after the close: none of it counts toward the voyage
        _snapshot(noon + timedelta(seconds=800), 15, [fleet(90000, 5, "Tai-Pan"), rival]),
        _event(noon + timedelta(seconds=810), turn=15), _event(noon + timedelta(seconds=820), turn=16),
    ]
    _journal(tmp_path, "gStory", rows)
    _years(tmp_path, "gStory", 10)
    for n in range(5):
        _journal(tmp_path, "gLater%d" % n, _voyage(noon + timedelta(days=1 + n)))
        _years(tmp_path, "gLater%d" % n, 10)
    _journal(tmp_path, "gLong", _voyage(noon))
    _years(tmp_path, "gLong", 20)
    _journal(tmp_path, "gUnknown", _voyage(noon))
    report = harbor_activity.report(None)
    story = [voyage for voyage in report["voyages"] if voyage["finished"]][0]
    assert story["years"] == 10 and (story["worth"], story["rank"]) == (31000, "Tai-Pan") and story["months"] == 14
    assert (story["fights"], story["won"], story["lost"], story["storms"]) == (2, 1, 1, 1)
    assert (story["caught"], story["promotions"], story["legends"], story["refused"]) == (1, 1, 1, 1)
    assert story["picks"] == ["best"] and "curve" in story    # the only finished ten-year voyage is the best one
    assert [voyage["years"] for voyage in report["voyages"]].count(10) == 6
    tens = [voyage for voyage in report["voyages"] if voyage["years"] == 10]
    assert tens[0]["picks"] == ["latest"] and sum("curve" in voyage for voyage in tens) == 2
    assert all(("picks" in voyage) == ("curve" in voyage) for voyage in report["voyages"])
    assert sum("curve" in voyage for voyage in report["voyages"] if voyage["years"] == 20) == 1
    assert [voyage for voyage in report["voyages"] if voyage["years"] is None][0].get("curve") is None
    assert "Anthony" not in json.dumps(report) and "Silver Fern" not in json.dumps(report) and "Maiden" not in json.dumps(report)
    for n in range(5):
        (tmp_path / ("gLater%d" % n) / "events.jsonl").unlink()
    harbor_activity._cached_report.cache_clear()
    story = [voyage for voyage in harbor_activity.report(None)["voyages"] if voyage["finished"]][0]
    # the leading house each month: the rival at 9000, then ours at 20000 with two ships; play is the time moved so far
    assert story["curve"] == {"m": [1, 2], "w": [9000, 20000], "s": [3, 2], "p": [50, 125]}


def test_no_journals_gives_empty_voyages(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    report = harbor_activity.report(None)
    assert (report["voyages"], report["trials"], report["days"]) == ([], 0, [])


def test_lines_by_speaker_and_unknown_keys(monkeypatch, tmp_path):
    stamp = int(_noon().timestamp())
    _setup(monkeypatch, tmp_path, [
        [stamp, "k.one", 0, "g1", "", "", ""], [stamp, "k.one", 0, "g1", "", "", ""],
        [stamp, "k.one", 1, "g1", "", "", ""], [stamp, "gone.key", 0, "g1", "", "", ""],
    ])
    cfg = {"voice": {"lines": {"k.one": "crier"}}, "characters": {"crier": {"name": "Tilly Marsh"}}}
    report = harbor_activity.report(None, cfg=cfg)
    day = report["days"][-1]
    assert day["sp"] == {"crier": [2, 1], "": [1, 0]}
    assert report["castNames"] == {"crier": "Tilly Marsh"}
    assert (day["shown"], day["heard"]) == (3, 1)
    bare = harbor_activity.report(None)
    assert bare["days"][-1]["sp"] == {"": [3, 1]} and bare["castNames"] == {}


def test_host_lines_follow_the_family_switch(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    chapters = {"health", "tide", "clock", "voyages", "used", "catches", "sittings", "voices", "gallery"}
    house = harbor_activity.report(None, cfg=engine.CFG)
    family = harbor_activity.report(None, cfg=engine.CFG, family=True)
    assert set(house["say"]) == set(house["hosts"]) == chapters
    for chapter in chapters:
        assert set(house["say"][chapter]) == {"busy", "quiet", "none"} | set(harbor_activity_text.MOODS.get(chapter, ()))
        assert house["hosts"][chapter] in engine.CFG["characters"]
        for mood, line in house["say"][chapter].items():
            key = "ha.say.{}.{}".format(chapter, mood)
            assert line == strings.EN[key] and line and not any(c.isdigit() for c in line), key
            assert family["say"][chapter][mood] == strings.FAMILY[key] != line, key
            assert not any(c.isdigit() for c in strings.FAMILY[key]), key


def test_most_viewed_pictures_by_day_and_family(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    today = date.today().isoformat()
    _journal(tmp_path, "gPlayed", [_event(_noon())])
    items = [
        {"id": "m1", "url": "/media/a.webp", "type": "image", "kind": "port", "subject": "macao", "title": "Macao", "nsfw": False},
        {"id": "m2", "url": "/media/b.webp", "type": "image", "kind": "persona", "subject": "crier", "title": "", "nsfw": True},
        {"id": "m3", "url": "/media/c.mp4", "type": "video", "kind": "persona", "subject": "crier", "title": "Tilly", "nsfw": False,
         "from_item": "m1"},
        {"id": "m5", "url": "/assets/favicon.png", "type": "image", "kind": "brand", "subject": "favicon", "title": "", "nsfw": False},
        {"id": "m6", "url": "/media/sheet.webp", "type": "image", "kind": "reference", "subject": "", "title": "", "nsfw": False},
        {"id": "m7", "url": "/media/captain/c_000001/face.webp", "type": "image", "kind": "captain", "subject": "c_000001",
         "title": "c_000001", "nsfw": False},
        {"id": "m8", "url": "/media/house/h_000001/crest.webp", "type": "image", "kind": "house", "subject": "h_000001",
         "title": "", "nsfw": False},
        {"id": "m4", "url": "/media/never.webp", "type": "image", "kind": "port", "subject": "macao", "title": "", "nsfw": False},
    ]
    monkeypatch.setattr(media, "load", lambda cfg=None: {"items": items})
    monkeypatch.setattr(media, "family", lambda cfg: False)
    monkeypatch.setattr(picture_use, "daily", lambda: {
        "since": 1764288000,
        "files": {"/media/a.webp": 9, "/media/b.webp": 4, "/media/c.mp4": 2, "/assets/not-in-library.webp": 50,
                  "/assets/favicon.png": 800, "/media/sheet.webp": 30, "/media/captain/c_000001/face.webp": 60,
                  "/media/house/h_000001/crest.webp": 70},
        "days": {today: {"/media/a.webp": 3, "/media/b.webp": 1, "/media/c.mp4": 2, "/assets/not-in-library.webp": 7,
                         "/assets/favicon.png": 90},
                 "not-a-date": {"/media/a.webp": 5}},
        "hours": {}})
    house = harbor_activity.report(None, cfg=engine.CFG)
    assert house["media"] == {
        "m1": {"u": "/media/a.webp", "t": "image", "title": "Macao", "kind": "port", "subject": "macao", "b": 0},
        "m2": {"u": "/media/b.webp", "t": "image", "title": "", "kind": "persona", "subject": "crier", "b": 0},
        "m3": {"u": "/media/c.mp4", "t": "video", "title": "Tilly", "kind": "persona", "subject": "crier", "b": 0, "po": "/media/a.webp"}}
    assert house["mediaAll"] == {"m1": 9, "m2": 4, "m3": 2}
    # Macao is not a port of the game, so it keeps its key; the crier is named.
    assert house["mediaNames"] == {"persona": {"crier": harbor_activity.cast.character(engine.CFG, "crier")["name"]}, "port": {}}
    assert harbor_activity._media_names(engine.CFG, {"x": {"kind": "port", "subject": "hongkong"},
                                                     "y": {"kind": "service", "subject": "lender"}}) == {
        "persona": {}, "port": {"hongkong": engine.CFG["ports"]["hongkong"]["name"]}}
    assert house["days"][-1]["mv"] == {"m1": 3, "m2": 1, "m3": 2}
    assert house["mediaSince"] == date.fromtimestamp(1764288000).isoformat() and house["mediaDailySince"] == today
    assert "c_000001" not in json.dumps(house) and "h_000001" not in json.dumps(house)
    family = harbor_activity.report(None, cfg=engine.CFG, family=True)
    assert set(family["media"]) == set(family["mediaAll"]) == set(family["days"][-1]["mv"]) == {"m1", "m3"}
    bare = harbor_activity.report(None)
    assert bare["media"] == {} and bare["mediaAll"] == {} and bare["mediaSince"] is None
    assert all(day["mv"] == {} for day in bare["days"])


def test_most_viewed_carries_file_sizes_and_library_disk(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    _journal(tmp_path, "gPlayed", [_event(_noon())])
    (tmp_path / "a.webp").write_bytes(b"x" * 1500)
    (tmp_path / "c.mp4").write_bytes(b"x" * 40000)
    (tmp_path / "unseen.webp").write_bytes(b"x" * 700)
    files = {"/media/a.webp": "a.webp", "/media/c.mp4": "c.mp4", "/media/unseen.webp": "unseen.webp",
             "/media/nsfw.webp": "unseen.webp"}
    monkeypatch.setattr(media, "path_for", lambda url: str(tmp_path / files[url]) if url in files else None)
    items = [
        {"id": "m1", "url": "/media/a.webp", "type": "image", "kind": "port", "subject": "macao", "title": "", "nsfw": False},
        {"id": "m3", "url": "/media/c.mp4", "type": "video", "kind": "persona", "subject": "crier", "title": "", "nsfw": False},
        {"id": "m4", "url": "/media/unseen.webp", "type": "image", "kind": "port", "subject": "macao", "title": "", "nsfw": False},
        {"id": "m5", "url": "/media/gone.webp", "type": "image", "kind": "port", "subject": "macao", "title": "", "nsfw": False},
        {"id": "m6", "url": "/media/nsfw.webp", "type": "image", "kind": "port", "subject": "macao", "title": "", "nsfw": True},
        {"id": "m7", "url": "/assets/favicon.png", "type": "image", "kind": "brand", "subject": "favicon", "title": "", "nsfw": False},
    ]
    monkeypatch.setattr(media, "load", lambda cfg=None: {"items": items})
    monkeypatch.setattr(media, "family", lambda cfg: False)
    monkeypatch.setattr(picture_use, "daily", lambda: {
        "since": 1764288000, "files": {"/media/a.webp": 9, "/media/c.mp4": 2}, "days": {}, "hours": {}})
    house = harbor_activity.report(None, cfg=engine.CFG)
    assert house["media"]["m1"]["b"] == 1500 and house["media"]["m3"]["b"] == 40000
    # Shown or not, every game picture counts on disk; a missing file counts as nothing, page furniture not at all.
    assert house["mediaDisk"] == {"image": {"n": 4, "b": 1500 + 700 + 700}, "video": {"n": 1, "b": 40000}}
    family = harbor_activity.report(None, cfg=engine.CFG, family=True)
    assert family["mediaDisk"]["image"] == {"n": 3, "b": 1500 + 700}
    assert harbor_activity.report(None)["mediaDisk"] == {}


def test_pictures_of_a_live_multiplayer_game_stay_out_and_make_no_days(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    noon = _noon()
    today, yesterday = date.today(), date.today() - timedelta(days=1)
    items = [{"id": "m1", "url": "/media/a.webp", "type": "image", "kind": "port", "subject": "macao", "title": "", "nsfw": False}]
    monkeypatch.setattr(media, "load", lambda cfg=None: {"items": items})
    monkeypatch.setattr(media, "family", lambda cfg: False)
    monkeypatch.setattr(picture_use, "daily", lambda: {
        "since": 1764288000, "files": {"/media/a.webp": 9},
        "days": {yesterday.isoformat(): {"/media/a.webp": 2}, today.isoformat(): {"/media/a.webp": 3}},
        "hours": {yesterday.isoformat(): {"9": {"/media/a.webp": 2}}, today.isoformat(): {"9": {"/media/a.webp": 3}}}})
    _journal(tmp_path, "gPrivate", [_event(noon), _event(noon + timedelta(seconds=5), pid="p2")])
    alone = harbor_activity.report("gPrivate", "gPrivate", cfg=engine.CFG)
    assert alone["days"] == [] and alone["mediaAll"] == {"m1": 6}
    _journal(tmp_path, "gEarlier", [_event(noon - timedelta(days=2))])
    harbor_activity._cached_report.cache_clear()
    masked = harbor_activity.report("gPrivate", "gPrivate", cfg=engine.CFG)
    assert [day["mv"] for day in masked["days"]] == [{}, {"m1": 2}, {}]
    assert [day["hx"].get("9", {}).get("mv") for day in masked["days"]] == [None, {"m1": 2}, None]
    assert masked["mediaAll"] == {"m1": 6} and masked["mediaHourlySince"] == yesterday.isoformat()
    public = harbor_activity.report("gPrivate", cfg=engine.CFG)
    assert public["days"][-1]["mv"] == {"m1": 3} and public["mediaAll"] == {"m1": 9}
    assert public["days"][-1]["hx"]["9"]["mv"] == {"m1": 3}


def test_picture_views_by_hour(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    today = date.today().isoformat()
    _journal(tmp_path, "gPlayed", [_event(_noon())])
    items = [
        {"id": "m1", "url": "/media/a.webp", "type": "image", "kind": "port", "subject": "macao", "title": "", "nsfw": False},
        {"id": "m2", "url": "/media/b.webp", "type": "image", "kind": "persona", "subject": "crier", "title": "", "nsfw": True},
        {"id": "m5", "url": "/assets/favicon.png", "type": "image", "kind": "brand", "subject": "favicon", "title": "", "nsfw": False},
    ]
    monkeypatch.setattr(media, "load", lambda cfg=None: {"items": items})
    monkeypatch.setattr(media, "family", lambda cfg: False)
    monkeypatch.setattr(picture_use, "daily", lambda: {
        "since": 1764288000, "files": {"/media/a.webp": 9, "/media/b.webp": 4, "/assets/favicon.png": 80},
        "days": {today: {"/media/a.webp": 4, "/media/b.webp": 1, "/assets/favicon.png": 80}},
        "hours": {today: {"12": {"/media/a.webp": 3, "/media/b.webp": 1, "/assets/favicon.png": 70, "/elsewhere.webp": 2},
                          "15": {"/media/a.webp": 1}, "24": {"/media/a.webp": 5}, "x": {"/media/a.webp": 5}},
                  "not-a-date": {"12": {"/media/a.webp": 5}}}})
    house = harbor_activity.report(None, cfg=engine.CFG)
    day = house["days"][-1]
    assert day["hx"]["12"]["mv"] == {"m1": 3, "m2": 1} and day["hx"]["12"]["a"] == 1
    assert day["hx"]["15"] == {"mv": {"m1": 1}} and set(day["hx"]) == {"12", "15"}
    assert house["mediaHourlySince"] == today
    family = harbor_activity.report(None, cfg=engine.CFG, family=True)
    assert family["days"][-1]["hx"]["12"]["mv"] == {"m1": 3}
    bare = harbor_activity.report(None)
    assert "mv" not in bare["days"][-1]["hx"]["12"] and bare["mediaHourlySince"] is None


def test_live_multiplayer_actions_and_voices_are_omitted(monkeypatch, tmp_path):
    today = datetime.combine(date.today(), datetime.min.time()) + timedelta(hours=12)
    _setup(monkeypatch, tmp_path, [
        [int(today.timestamp()), "test-line", 0, "gEarlier", "", "old-seat", "port"],
        [int(today.timestamp()), "test-line", 1, "gPrivate", "", "private-seat", "port"],
    ])
    _journal(tmp_path, "gEarlier", [_event(today, pid="old-seat")])
    _journal(tmp_path, "gPrivate", [_event(today, pid="private-seat"), _event(today, pid="second-seat")])
    masked = harbor_activity.report("gPrivate", "gPrivate")
    assert masked["privateGame"]
    assert masked["journalCount"] == 1
    assert masked["days"][0]["a"] == masked["days"][0]["shown"] == 1
    assert masked["days"][0]["heard"] == 0
    assert "seat" not in json.dumps(masked)
    public = harbor_activity.report("gPrivate")
    assert public["days"][0]["a"] == 3
    assert public["days"][0]["heard"] == 1


def test_the_page_names_every_chapter_and_keeps_colours_in_the_theme():
    web = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
    with open(os.path.join(web, "harbor-activity.html"), encoding="utf-8") as page:
        html = page.read()
    for section in ("health", "daily", "harbor-clock", "voyages", "used", "catches", "sessions", "voices-chapter", "gallery"):
        assert 'id="{}"'.format(section) in html, section
    for chapter in harbor_activity_text.HOSTS:
        assert 'data-say="{}"'.format(chapter) in html, chapter
    assert "/media.js" in html and "snapshot" not in html and "../" not in html
    with open(os.path.join(web, "harbor-activity.js"), encoding="utf-8") as script:
        code = script.read()
    assert not re.search(r"#[0-9a-fA-F]{3,8}", code)
    assert "/api/harbor-activity" in code and "HARBOR_SNAPSHOT" not in code


def test_routes_keep_tally_links_and_feed(monkeypatch):
    handler = object.__new__(server.Handler)
    handler._file = lambda name: name
    handler._send = lambda code, data, **options: (code, data, options)
    handler._stats_get = lambda query: query
    calls = []
    options = []
    monkeypatch.setattr(harbor_activity, "report",
                        lambda *scope, **more: calls.append(scope) or options.append(more) or {"ok": True})
    state = {"game_id": "gCurrent", "phase": "port", "order": ["p1", "p2"]}
    monkeypatch.setattr(server, "HUB", SimpleNamespace(cond=RLock(), game=SimpleNamespace(s=state)))
    handler.path = "/stats"
    assert handler._get() == "harbor-activity.html"
    handler.path = "/stats?embed=1&scope=career&game=gEarlier"
    assert handler._get() == (302, "", {"headers": {"Location": "/tally?embed=1&scope=career&game=gEarlier"}})
    handler.path = "/tally?embed=1"
    assert handler._get() == "stats.html"
    handler.path = "/api/stats?scope=career"
    assert handler._get() == {"scope": ["career"]}
    handler.path = "/api/harbor-activity"
    code, feed, _options = handler._get()
    assert code == 200 and feed["ok"] is True and set(feed["clockSay"]) == {"small", "dawn", "morning", "afternoon", "evening", "late", "weekday", "weekend"}
    assert calls[-1] == ("gCurrent", "gCurrent")
    assert options[-1] == {"cfg": engine.CFG, "family": False}
    handler.path = "/api/harbor-activity?family=1"
    assert handler._get()[0] == 200 and options[-1]["family"] is True
    handler.path = "/api/harbor-activity"
    state["phase"] = "ended"
    assert handler._get()[0] == 200
    assert calls[-1] == ("gCurrent", None)


def test_compared_voyages_are_latest_best_worst_and_typical():
    voyages = [{"years": 10, "worth": worth, "finished": finished, "curve": {}} for worth, finished in
               [(None, False), (50, True), (900, True), (10, False), (300, True), (200, True), (5, True), (250, True), (100, True)]]
    voyages.append({"years": None, "worth": 1, "finished": True, "curve": {}})
    harbor_activity._pick_compared(voyages)
    picks = {voyage["worth"]: voyage.get("picks") for voyage in voyages}
    assert picks[None] == ["latest"] and picks[900] == ["best"] and picks[5] == ["worst"]
    assert picks[10] is None                        # stopped early: not ranked beside finished voyages
    assert sorted(worth for worth, pick in picks.items() if pick == ["typical"]) == [100, 200, 250]
    assert "curve" not in voyages[-1] and "curve" not in voyages[3]


def test_next_moves_pair_up_within_a_sitting(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    noon = _noon()
    _journal(tmp_path, "gNext", [
        _event(noon), _event(noon + timedelta(seconds=10), action="sell"),
        _event(noon + timedelta(seconds=12), pid="p2", action="bank"),
        _event(noon + timedelta(seconds=14), action="sell", do="", cat="rejected", a={"type": "sail"}),
        _event(noon + timedelta(seconds=20), action="sail"),
        _event(noon + timedelta(seconds=20 + 301), action="buy"),
        _event(noon + timedelta(hours=1, seconds=5), action="buy"),
    ])
    day = harbor_activity.report(None)["days"][-1]
    assert day["nx"] == {"buy>sell": 1, "sell>sail": 1}
    assert day["hx"]["12"]["nx"] == {"buy>sell": 1, "sell>sail": 1}
    assert "nx" not in day["hx"]["13"]
    json.dumps(day)


def test_lau_has_a_line_for_each_area_in_the_lead(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    house = harbor_activity.report(None, cfg=engine.CFG)
    family = harbor_activity.report(None, cfg=engine.CFG, family=True)
    assert set(house["sayLead"]) == set(harbor_activity.CATEGORIES)
    for area, line in house["sayLead"].items():
        key = "ha.say.used.lead.{}".format(area.lower())
        assert line == strings.EN[key] and not any(c.isdigit() for c in line), key
        assert family["sayLead"][area] == strings.FAMILY[key] != line, key
