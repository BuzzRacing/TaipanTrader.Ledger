"""Checks the real-world numbers and route split for Harbor Activity."""

from datetime import date, datetime, timedelta
import json
from threading import RLock
from types import SimpleNamespace

import engine
import harbor_activity
import journal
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
    assert all(set(v) == {"start", "end", "active", "actions", "months", "seats", "finished"} and v["start"] == today
               for v in report["voyages"])
    assert sorted(v["actions"] for v in report["voyages"]) == [25, 26]
    assert "p1" not in json.dumps(report["voyages"])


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
    chapters = {"health", "tide", "clock", "voyages", "used", "catches", "sittings", "voices"}
    house = harbor_activity.report(None, cfg=engine.CFG)
    family = harbor_activity.report(None, cfg=engine.CFG, family=True)
    assert set(house["say"]) == set(house["hosts"]) == chapters
    for chapter in chapters:
        assert set(house["say"][chapter]) == {"busy", "quiet", "none"}
        assert house["hosts"][chapter] in engine.CFG["characters"]
        for mood, line in house["say"][chapter].items():
            key = "ha.say.{}.{}".format(chapter, mood)
            assert line == strings.EN[key] and line and not any(c.isdigit() for c in line), key
            assert family["say"][chapter][mood] == strings.FAMILY[key] != line, key
            assert not any(c.isdigit() for c in strings.FAMILY[key]), key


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
    assert handler._get()[0:2] == (200, {"ok": True})
    assert calls[-1] == ("gCurrent", "gCurrent")
    assert options[-1] == {"cfg": engine.CFG, "family": False}
    handler.path = "/api/harbor-activity?family=1"
    assert handler._get()[0] == 200 and options[-1]["family"] is True
    handler.path = "/api/harbor-activity"
    state["phase"] = "ended"
    assert handler._get()[0] == 200
    assert calls[-1] == ("gCurrent", None)
