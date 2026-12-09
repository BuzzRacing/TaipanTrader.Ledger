"""A handful of full games on the shipped defaults must finish cleanly, with zero stalls, at every
player count the Balance Lab offers. Catches the next mechanic (jail, customs, a new rule) quietly
leaving balance_bots.py's captains unable to finish a game, the way jail and forbidden cargo once did.

Run from the project folder:  python tests/balance_lab_test.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import balance_lab  # noqa: E402
import config  # noqa: E402

CFG = config.defaults()


def check(record):
    assert not record["error"], "seed {}: {}".format(record["seed"], record["error"])
    assert not record["stalled"], "seed {}: stalled at turn {}".format(record["seed"], record["turn"])
    assert record["phase"] == "ended", "seed {}: ended in phase {!r}".format(record["seed"], record["phase"])
    assert record["players"], "seed {}: no players in the final record".format(record["seed"])
    for p in record["players"]:
        assert p["cash"] >= 0 and p["bank"] >= 0 and p["debt"] >= 0, (record["seed"], p["name"])


def check_aggregate(records):
    a = balance_lab.aggregate(records)
    for key in ("games", "worth", "winners", "winning_cargo", "bankruptcy_rate", "ship_loss_rate",
                "debt", "port_traffic", "unused_actions", "rank_timing", "outliers"):
        assert key in a, key
    assert a["games"] == len(records)
    assert set(a["worth"]) == {p["name"] for r in records for p in r["players"]}
    # "settings"/"start" are the host's own setup calls, never a captain's; they must not show as
    # "mechanics nobody used" just because no bot ever issues them.
    assert "settings" not in a["unused_actions"] and "start" not in a["unused_actions"]


def check_replay():
    """"Saved" against "proposed" only means something if the same seed on the same settings replays
    the same game."""
    for seed in range(1, 4):
        first, second = (balance_lab.play(CFG, seed, years=10, n_players=4) for _ in range(2))
        assert first == second, "seed {} did not replay identically".format(seed)


def check_runner():
    """The runner must isolate each sweep in child processes (play() mutates engine's globals) and
    support a mid-run cancel without leaving a run "stuck" for the next one to start."""
    r = balance_lab.Runner()
    r.start(CFG, CFG, years=5, n_players=4, games=4)
    t0 = time.time()
    while r.busy() and time.time() - t0 < 60:
        time.sleep(0.2)
    assert not r.busy(), "the run never finished"
    res = r.result()
    assert len(res["normal"]["saved"]) == 4 and len(res["normal"]["proposed"]) == 4

    r.start(CFG, CFG, years=20, n_players=8, games=60)
    time.sleep(0.5)
    assert r.cancel()
    assert not r.busy()
    r.start(CFG, CFG, years=5, n_players=4, games=2)      # must be free to start again right away
    t0 = time.time()
    while r.busy() and time.time() - t0 < 60:
        time.sleep(0.2)
    assert r.status()["state"] == "done"


def test_play_at_a_level():
    """The bots sail on the level asked for, and the record says which (9 Dec 2026)."""
    import engine
    rec = balance_lab.play(CFG, 1, years=5, n_players=2, level="hard")
    assert rec["level"] == "hard"
    assert engine.MULT["name"] == "Typhoon season"
    assert balance_lab.play(CFG, 1, years=5, n_players=2)["level"] == "normal"


def test_runner_runs_each_level_on_the_same_seeds():
    r = balance_lab.Runner()
    r.start(CFG, CFG, years=5, n_players=2, games=3, levels=["easy", "hard"])
    t0 = time.time()
    while r.busy() and time.time() - t0 < 120:
        time.sleep(0.2)
    assert r.status()["state"] == "done", r.status()
    res = r.result()
    assert sorted(res) == ["easy", "hard"]
    for level in ("easy", "hard"):
        for side in ("saved", "proposed"):
            assert sorted(x["seed"] for x in res[level][side]) == [1, 2, 3]
            assert {x["level"] for x in res[level][side]} == {level}


if __name__ == "__main__":
    test_play_at_a_level()
    test_runner_runs_each_level_on_the_same_seeds()
    print("OK: the bots sail at a chosen level, and a run covers each level on the same seeds")
    games = 0
    for years in (5, 10, 20):
        for n_players in (2, 4, 6, 8):
            for seed in range(1, 4):
                check(balance_lab.play(CFG, seed, years=years, n_players=n_players))
                games += 1
    print("OK: {} games (5/10/20 years, 2/4/6/8 players) finished without a stall".format(games))

    check_aggregate([balance_lab.play(CFG, seed, years=5, n_players=4) for seed in range(1, 6)])
    print("OK: aggregate() covers the report's fields")

    check_replay()
    print("OK: the same seed replays the same game")

    check_runner()
    print("OK: Runner runs, cancels mid-flight, and is free to start again")
