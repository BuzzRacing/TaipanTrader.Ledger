"""Checks the real-world numbers and route split for Harbor Activity."""

from datetime import date, datetime, timedelta
import json
from threading import RLock
from types import SimpleNamespace

import harbor_activity
import journal
import server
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
    monkeypatch.setattr(harbor_activity, "report", lambda *scope: calls.append(scope) or {"ok": True})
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
    state["phase"] = "ended"
    assert handler._get()[0] == 200
    assert calls[-1] == ("gCurrent", None)
