"""The level in the records: journal meta, the Tally Book career filter and the Chronicle (9 Dec 2026).

Run from the project folder:  python -m pytest tests/difficulty_stats_test.py
"""
import copy
import json
import os
import random
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chronicle  # noqa: E402
import engine  # noqa: E402
import journal  # noqa: E402
import stats  # noqa: E402
from engine import Game  # noqa: E402
from sim_test import trader_bot  # noqa: E402
from stats_test import use_folder  # noqa: E402

NAME = "Anthony"


def play(seed, level, years=1):
    engine.configure()
    cfg = copy.deepcopy(engine.CFG)
    game = Game(seed=seed)
    gid = journal.open_game(game, "new game", cfg, None, kind="game_start")
    rng = random.Random(seed)
    for name in (NAME, "Ada"):
        game.join(name, "", via={"address": "test"})
    order = game.s["order"]
    game.act(order[0], {"type": "settings", "difficulty": level}, present=order)
    game.admin("years", {"op": "years", "years": years})
    game.act(order[0], {"type": "start"}, present=order)
    while game.s["phase"] == "port":
        for pid in order:
            trader_bot(game, pid, rng)
        assert game.maybe_advance(set(order))
        game.fight_out(set(order))
    journal.close_game("test over")
    return gid


class Folder:
    def __enter__(self):
        self.old = (journal.DIR, journal.GAMES, journal.SERVER)
        self.tmp = tempfile.mkdtemp()
        use_folder(self.tmp)
        return self

    def __exit__(self, *exc):
        journal.DIR, journal.GAMES, journal.SERVER = self.old
        journal._index_cache.clear()
        stats._cache.clear()
        stats._results.clear()
        shutil.rmtree(self.tmp, ignore_errors=True)


def meta_of(gid):
    with open(os.path.join(journal.GAMES, gid, "meta.json"), encoding="utf-8") as f:
        return json.load(f)


def test_meta_and_career_filter():
    with Folder():
        trade = play(1, "normal")
        typhoon = play(2, "hard")
        assert meta_of(trade)["difficulty"] == "normal"
        assert meta_of(typhoon)["difficulty"] == "hard"

        whole = stats.career(NAME)
        assert {g["id"]: g["difficulty"] for g in whole["games"]} == {trade: "normal", typhoon: "hard"}
        assert sorted((a["years"], a["difficulty"]) for a in whole["all"]) == [(1, "hard"), (1, "normal")]

        only = stats.career(NAME, level="hard")
        assert [g["id"] for g in only["games"]] == [typhoon]
        assert only["totals"]["games"] == 1
        assert len(only["all"]) == 2                   # the filter's counts still see every game

        # The Voyage picker lists every game whatever the career filter: "all" carries what it needs.
        assert {a["id"] for a in only["all"]} == {trade, typhoon}
        assert all(a["first"] and "place" in a and "players" in a and "running" in a for a in only["all"])
        none = stats.career(NAME, years=50, level="hard")
        assert none["games"] == [] and none["totals"]["games"] == 0

        v = stats.voyage(typhoon, next(p["id"] for p in meta_of(typhoon)["players"] if p["name"] == NAME))
        assert v["game"]["difficulty"] == "hard"

        book = chronicle.book(typhoon)
        assert book and book["difficulty"] == "hard"


def test_old_meta_reads_normal():
    with Folder():
        gid = play(3, "hard")
        path = os.path.join(journal.GAMES, gid, "meta.json")
        m = meta_of(gid)
        del m["difficulty"]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(m, f)
        journal._index_cache.clear()
        stats._cache.clear()
        stats._results.clear()
        assert [g["difficulty"] for g in stats.career(NAME)["games"]] == ["normal"]
        assert stats.career(NAME, level="hard")["games"] == []


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("OK: difficulty stats checks passed")
