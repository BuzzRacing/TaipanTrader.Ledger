"""Unit tests for the windfall-reaction helpers every captain in balance_bots.py shares
(Bot.sell_into_boom, Bot.chase_boom), added 28 Nov 2026 after a Balance Lab dig found only the
Speculator reacted to windfalls at all -- which let her win almost every sweep regardless of
leverage or cargo settings (see balance_lab.py and tests/balance_lab_test.py). These test the
mechanism directly against a lightweight fake game, rather than inferring it from win-rate
statistics over a full sweep.

Run from the project folder:  python tests/balance_bots_test.py
"""
import collections
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import balance_bots  # noqa: E402
import config  # noqa: E402
import engine  # noqa: E402

engine.configure(config.defaults())


class FakeGame:
    """Just enough of engine.Game for Bot.sell_into_boom/chase_boom/buy to run against a single
    captain, with no board and no other players: acts are recorded, never applied."""

    def __init__(self, p, windfalls=(), prices=None):
        self.s = {"order": ["p1"], "players": {"p1": p}, "windfalls": list(windfalls),
                  "prices": prices or {}}
        self.acted = []

    def act(self, pid, a, present=None):
        self.acted.append(a)

    def sealed(self, p, g):
        return 0

    def capacity(self, p):
        return 500

    def used(self, p):
        return 0

    def banned(self, port):
        return []

    def quote(self, p, g, qty, kind):
        return (0, 0)                  # free, in this harness: buy() never needs to shrink qty


def _player(port, cargo=None):
    return {"port": port, "cargo": cargo or {}, "cash": 100000}


def _bot(cls, game):
    bot = cls.__new__(cls)
    bot.g, bot.pid, bot.rng = game, "p1", random.Random(1)
    bot.refused = collections.Counter()
    bot.refused_msgs = collections.Counter()
    bot.counts = collections.Counter()
    return bot


def check_sell_into_boom():
    """Every archetype sells cargo she's holding of a good that's booming right where she's standing."""
    for cls in balance_bots.BOTS:
        p = _player("shanghai", cargo={"silk": 40})
        game = FakeGame(p, windfalls=[{"port": "shanghai", "good": "silk", "kind": "boom", "turns": 1}],
                        prices={"shanghai": {"silk": 9999}})
        bot = _bot(cls, game)
        bot.sell_into_boom()
        sells = [a for a in game.acted if a["type"] == "sell" and a["good"] == "silk"]
        assert sells and sells[0]["qty"] == 40, "{}: did not sell into the boom under her own bow".format(cls.name)


def check_chase_boom():
    """Every archetype changes course for a remote boom that will still be running when she lands."""
    for cls in balance_bots.BOTS:
        p = _player("shanghai", cargo={})
        game = FakeGame(p, windfalls=[{"port": "manila", "good": "silk", "kind": "boom", "turns": 3}],
                        prices={"shanghai": {"silk": 500}})
        bot = _bot(cls, game)
        assert bot.chase_boom(), "{}: did not chase a remote boom with no goods filter".format(cls.name)
        sails = [a for a in game.acted if a["type"] == "sail" and a.get("dest") == "manila"]
        assert sails, "{}: chase_boom returned True but never sailed for the boom port".format(cls.name)
        buys = [a for a in game.acted if a["type"] == "buy" and a["good"] == "silk"]
        assert buys, "{}: chased the boom but sailed empty-handed".format(cls.name)

    # A boom with one turn left to run would be over before she arrived: not worth the detour.
    game = FakeGame(_player("shanghai"),
                     windfalls=[{"port": "manila", "good": "silk", "kind": "boom", "turns": 1}])
    bot = _bot(balance_bots.Merchant, game)
    assert not bot.chase_boom(), "a boom with one turn left should not be worth chasing"
    assert not game.acted, "a boom not worth chasing should not cost her a sail either"

    # A boom under her own bow is a sale (sell_into_boom's job), not a detour (chase_boom's).
    game = FakeGame(_player("shanghai"),
                     windfalls=[{"port": "shanghai", "good": "silk", "kind": "boom", "turns": 3}])
    bot = _bot(balance_bots.Merchant, game)
    assert not bot.chase_boom(), "a boom at her own port is not a 'remote' one to chase"

    # goods_ok fences a bot off a boom outside her specialty (the Smuggler ignores a tea boom).
    game = FakeGame(_player("shanghai"),
                     windfalls=[{"port": "manila", "good": "tea", "kind": "boom", "turns": 3}])
    bot = _bot(balance_bots.Smuggler, game)
    assert not bot.chase_boom(goods_ok=["opium", "gold", "silk"]), \
        "the Smuggler should not chase a tea boom when fenced to opium/gold/silk"

    # A crash is a buying opportunity for whoever's standing there (sell_into_boom/chase_boom are
    # boom-only); it must never be mistaken for something to chase.
    game = FakeGame(_player("shanghai"),
                     windfalls=[{"port": "manila", "good": "silk", "kind": "crash", "turns": 3}])
    bot = _bot(balance_bots.Merchant, game)
    assert not bot.chase_boom(), "chase_boom must not chase a crash"


if __name__ == "__main__":
    check_sell_into_boom()
    print("OK: every captain sells into a boom under her own bow")

    check_chase_boom()
    print("OK: every captain chases a worthwhile remote boom; goods_ok, range and kind are respected")
