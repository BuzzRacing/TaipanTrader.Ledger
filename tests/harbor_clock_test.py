"""Checks the Harbor Clock's voyage card (harbor_clock.py) and Mrs. Marlowe's clock lines (harbor_clock_text.py).
Run from the game folder: python -m pytest tests/harbor_clock_test.py"""

from datetime import date, datetime, timedelta
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import certificate  # noqa: E402
import finale  # noqa: E402
import harbor_activity  # noqa: E402
import harbor_clock  # noqa: E402
import harbor_clock_text  # noqa: E402
import journal  # noqa: E402
import picture_use  # noqa: E402
import stats  # noqa: E402
import usage  # noqa: E402


def _event(when, pid="p1", **extra):
    return dict({"t": int(when.timestamp() * 1000), "pid": pid, "type": "buy", "do": "act"}, **extra)


def _journal(folder, gid, rows):
    directory = folder / gid
    directory.mkdir()
    (directory / "meta.json").write_text(json.dumps({"id": gid}), encoding="utf-8")
    (directory / "events.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _voyage(start, count=25, over=False):
    rows = [_event(start + timedelta(seconds=25 * n), turn=1 + n * 6 // count) for n in range(count)]
    if over:
        rows.append({"t": int((start + timedelta(seconds=700)).timestamp() * 1000), "type": "game_over", "turn": 7})
    return rows


def _setup(monkeypatch, folder, voices=()):
    monkeypatch.setattr(journal, "GAMES", str(folder))
    monkeypatch.setattr(usage, "history", lambda: voices)
    monkeypatch.setattr(picture_use, "daily", lambda: {"since": None, "files": {}, "days": {}, "hours": {}})


def _noon():
    return datetime.combine(date.today(), datetime.min.time()) + timedelta(hours=12)


def test_keys_name_the_same_games_as_the_feed(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    noon = _noon()
    _journal(tmp_path, "gA", _voyage(noon, over=True))
    _journal(tmp_path, "gTiny", _voyage(noon, count=3))
    _journal(tmp_path, "gB", _voyage(noon))
    _journal(tmp_path, "gNow", _voyage(noon))
    _journal(tmp_path, "gPrivate", _voyage(noon, over=False))
    feed = harbor_activity.report("gNow", private_game="gPrivate")
    found = {voyage["id"]: harbor_clock.game_for(voyage["id"], "gNow", "gPrivate") for voyage in feed["voyages"]}
    assert sorted(found.values()) == ["gA", "gB"]
    assert len(set(found)) == 2
    # The game being played and a private multiplayer game have no key, and odd keys find nothing.
    for key in ("live", "trial", "v0", "v9", "v", "x1", None, "v1; drop"):
        assert harbor_clock.game_for(key, "gNow", "gPrivate") is None, key


def test_card_gives_certificates_voices_and_never_the_game_id(monkeypatch, tmp_path):
    noon = _noon()
    stamp = noon.timestamp()
    _setup(monkeypatch, tmp_path, voices=[[stamp, "k1", 0, "gA", 0, 0, 0], [stamp, "k1", 1, "gA", 0, 0, 0],
                                          [stamp, "k2", 0, "gA", 0, 0, 0], [stamp, "k1", 0, "gOther", 0, 0, 0]])
    _journal(tmp_path, "gA", _voyage(noon, over=True))
    monkeypatch.setattr(harbor_activity, "_speaker", lambda _cfg, key: {"k1": "taxlady", "k2": "bosun"}[key])
    monkeypatch.setattr(finale, "book", lambda gid: {"houses": [{"id": "p2", "name": "Bea", "place": 2}, {"id": "p1", "name": "Al", "place": 1}]})
    monkeypatch.setattr(stats, "career", lambda name: {"games": []})

    def facts(gid, pid, career_games=None):
        return {"ok": True, "game": gid, "id": pid, "name": pid, "recipe": {"who": "taxlady"},
                "women": [{"who": "taxlady", "text": "Saucy line", "family": "Clean line"}]}
    monkeypatch.setattr(certificate, "facts", facts)
    card = harbor_clock.card("v1", None)
    assert card["ok"] and card["closed"] and card["chronicle"]
    assert [house["id"] for house in card["houses"]] == ["p1", "p2"]
    assert card["houses"][0]["women"][0]["text"] == "Saucy line"
    assert [(voice["who"], voice["shown"], voice["heard"]) for voice in card["voices"]] == [("taxlady", 1, 1), ("bosun", 1, 0)]
    assert "gA" not in json.dumps(card)
    clean = harbor_clock.card("v1", None, family=True)
    assert clean["houses"][0]["women"][0]["text"] == "Clean line"
    assert "family" not in clean["houses"][0]["women"][0]


def test_a_voyage_stopped_early_has_no_certificate(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    _journal(tmp_path, "gQuit", _voyage(_noon()))
    monkeypatch.setattr(finale, "book", lambda gid: None)
    card = harbor_clock.card("v1", None)
    assert card == {"ok": True, "key": "v1", "houses": [], "closed": False, "voices": [], "chronicle": False}
    assert harbor_clock.card("v2", None)["ok"] is False


def test_marlowe_has_a_clean_and_a_house_line_for_every_choice():
    for family in (False, True):
        lines = harbor_clock.say(family)
        assert set(lines) == set(harbor_clock_text.PICKS)
        assert all(line and not re.search(r"\d", line) for line in lines.values())
    for key in harbor_clock_text.EN:
        assert key in harbor_clock_text.FAMILY and harbor_clock_text.EN[key] != harbor_clock_text.FAMILY[key], key
