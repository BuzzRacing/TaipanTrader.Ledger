"""The Table must not leak a private seat or replay another game's journal."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
import engine
import harbor_view
import journal
import server


class HarborViewTests(unittest.TestCase):
    def setUp(self):
        engine.configure(config.defaults())
        self.game = engine.Game(seed=3)
        self.game.join("Anthony", "")
        self.game.admin("start", {})

    def test_solo_gets_scene_without_mutating_game(self):
        seat = self.game.view("p1", ["p1"])
        before = copy.deepcopy(self.game.s)
        feed = harbor_view.view(self.game, ["p1"], seat)
        self.assertEqual(feed["focus"]["id"], "p1")
        self.assertIsNone(feed["state"]["me"])
        self.assertNotIn("token", feed["focus"])
        self.assertEqual(self.game.s, before)

    def test_multiplayer_never_gets_a_live_private_scene(self):
        self.game.s["phase"] = "lobby"
        self.game.join("Victoria", "")
        seat = self.game.view("p1", ["p1"])
        for phase in ("port", "ended"):
            self.game.s["phase"] = phase
            feed = harbor_view.view(self.game, ["p1"], seat)
            self.assertNotIn("focus", feed)
            self.assertNotIn("current_visit", feed)
            self.assertNotIn("voice", feed)
            self.assertIsNone(feed["state"]["me"])
        self.game.s["phase"] = "port"
        feed = harbor_view.view(self.game)
        self.assertEqual(feed["events"], [])
        self.assertTrue(all("prices" not in row for row in feed["ports"].values()))

    def test_journal_is_scoped_to_game_and_filters_internal_records(self):
        rows = [{"n": 1, "pid": "p1", "type": "buy", "cat": "market", "result": "Bought tea.", "a": {"good": "tea", "qty": 20}},
                {"n": 2, "pid": "p1", "type": "buy", "cat": "rejected", "msg": "Refused"},
                {"n": 3, "pid": "p1", "type": "storm", "cat": "dice", "msg": "Hidden roll"}]
        with patch.object(journal, "_cur", {"gid": "another-game"}), patch.object(journal, "_recent", rows):
            self.assertEqual(harbor_view.story_events(self.game, "open"), [])
        with patch.object(journal, "_cur", {"gid": self.game.s["game_id"]}), patch.object(journal, "_recent", rows):
            events = harbor_view.story_events(self.game, "open")
            self.assertEqual([e["n"] for e in events], [1])
            self.assertEqual(events[0]["qty"], 20)
            self.assertEqual(harbor_view.story_events(self.game, "public"), [])

    def test_delivery_pages_disk_history_and_projects_completed_visit(self):
        gid = self.game.s["game_id"]
        resume = {"game": gid, "level": "open", "after": 0}
        rows = [dict(n=n, type="noise", cat="dice") for n in range(1, 702)]
        rows[0].update(type="arrived", cat="voyage", pid="p1", port="hongkong", table_focus={"cash": 100})
        rows[1].update(type="buy", cat="trade", pid="p1", port="hongkong", good="tea", qty=2)
        rows[2].update(type="buy_lot", cat="trade", pid="p1", port="hongkong", good="tea", qty=3)
        rows[3].update(type="buy", cat="rejected", pid="p1", port="hongkong", good="tea", qty=40)
        rows[4].update(type="dues", cat="finance", pid="p1", port="hongkong", total=5)
        rows[700].update(type="sailed", cat="voyage", pid="p1", origin="hongkong", table_focus={"cash": 42})
        with patch.object(journal, "_cur", {"gid": gid, "n": 701}), patch.object(journal, "_recent", rows[-600:]), \
             patch.object(journal, "_iter", side_effect=lambda *_: iter(rows)):
            events, state = harbor_view.delivery(self.game, "open", {})
            self.assertEqual((events, state["through"]), ([], 701))
            recovered = []
            while True:
                events, state = harbor_view.delivery(self.game, "open", resume)
                recovered.extend(events)
                self.assertFalse(state["gap"])
                resume["after"] = state["through"]
                if not state["more"]:
                    break
            self.assertEqual([r["n"] for r in recovered], [1, 701])
            visit = recovered[-1]["visit"]
            self.assertEqual((visit["buy"], visit["dues"], visit["cash"]), ({"tea": 5}, 5, [100, 42]))
            self.assertEqual(visit["start"], 1)
            self.assertEqual(harbor_view.delivery(self.game, "public", resume)[0], [])
            resume["after"] = 0
            self.assertEqual(harbor_view.delivery(self.game, "open", {**resume, "game": "previous"})[0], [])
            rows.pop(0)
            self.assertTrue(harbor_view.delivery(self.game, "open", resume)[1]["gap"])

    def test_visit_bank_flows_use_transactions_not_interest(self):
        rows = [
            dict(n=1,type="arrived",pid="p1",port="hongkong",table_focus={"bank":100}),
            dict(n=2,type="bank",pid="p1",port="hongkong",bank=[100,200]),
            dict(n=3,type="bank",pid="p1",port="hongkong",bank=[200,160]),
            dict(n=4,type="bank",cat="rejected",pid="p1",port="hongkong",bank=[160,900])
        ]
        departure = dict(n=5,type="sailed",pid="p1",origin="hongkong",focus={"bank":350})
        visit = harbor_view.port_visit(self.game,departure,rows)
        self.assertEqual(visit["bank"],[100,350])
        self.assertEqual(visit["bank_moves"],{"deposit":100,"withdraw":40})

    def test_live_port_ledger_only_counts_actions_since_arrival(self):
        seat = self.game.view("p1", ["p1"])
        port = seat["me"]["port"]
        rows = [
            dict(n=1, type="buy", pid="p1", port=port, good="tea", qty=99),
            dict(n=2, type="arrived", pid="p1", port=port),
            dict(n=3, type="buy", pid="p1", port=port, good="tea", qty=5),
            dict(n=4, type="sell", pid="p1", port=port, good="silk", qty=3),
            dict(n=5, type="repair", pid="p1", port=port),
            dict(n=6, type="bank", pid="p1", port=port, bank=[100, 150]),
            dict(n=7, type="bank", pid="p1", port=port, bank=[150, 130]),
        ]
        with patch.object(journal, "_cur", {"gid": self.game.s["game_id"], "n": 7}), \
             patch.object(journal, "_recent", rows):
            visit = harbor_view.view(self.game, ["p1"], seat)["current_visit"]
        self.assertEqual((visit["port"], visit["start"]), (port, 2))
        self.assertEqual(visit["buy"], {"tea": 5})
        self.assertEqual(visit["sell"], {"silk": 3})
        self.assertEqual(visit["counts"]["repair"], 1)
        self.assertEqual(visit["bank_moves"], {"deposit": 50, "withdraw": 20})

    def test_visit_journal_projects_recorded_amounts_and_orders(self):
        seat = self.game.view("p1", ["p1"])
        port = seat["me"]["port"]
        destination = next(key for key in engine.PORTS if key != port)
        rows = [
            dict(n=1, type="warehouse", pid="p1", port=port, good="tea", qty=99, op="store"),
            dict(n=2, type="arrived", pid="p1", port=port),
            dict(n=3, type="warehouse", pid="p1", port=port, good="tea", qty=3, op="store",
                 a={"qty": 300, "token": "private"}),
            dict(n=4, type="warehouse", pid="p1", port=port, a={"good": "tea", "qty": 300, "op": "load"}),
            dict(n=5, type="buy_ship", pid="p1", port=port, ship="clipper", name="Silver Fern",
                 cash=[1000, 100], price=900),
            dict(n=6, type="sail", pid="p1", port=port, dest=destination, orders="run"),
            dict(n=7, type="sail", pid="p1", port=port, dest=destination, orders="fight", cat="rejected"),
        ]
        with (
            patch.object(journal, "_cur", {"gid": self.game.s["game_id"], "n": 7}),
            patch.object(journal, "_recent", rows),
        ):
            visit = harbor_view.view(self.game, ["p1"], seat)["current_visit"]
        self.assertEqual(visit["entry_count"], 4)
        self.assertEqual(visit["entries"], [
            {"n": 3, "type": "warehouse", "good": "tea", "qty": 3, "op": "store"},
            {"n": 4, "type": "warehouse", "good": "tea", "op": "load"},
            {"n": 5, "type": "ship", "ship": "clipper", "name": "Silver Fern", "cash": [1000, 100], "price": 900},
            {"n": 6, "type": "sail", "dest": destination, "orders": "run"},
        ])
        rows[4]["cash"][0] = 10000
        self.assertEqual(visit["entries"][2]["cash"], [1000, 100])
        self.assertEqual(visit["counts"], {"ship": 1})

    def test_table_endpoint_resumes_after_a_disconnect(self):
        game = self.game
        gid = game.s["game_id"]
        hub = server.Hub(game, "http://127.0.0.1")
        handler = server.Handler.__new__(server.Handler)
        handler.headers = {}
        handler._send = lambda code, body: (code, body)
        recent = []
        active = {"gid": gid, "n": 0}
        with patch.object(server, "HUB", hub), patch.object(journal, "_cur", active), patch.object(journal, "_recent", recent):
            handler.path = "/api/table"
            code, first = handler._get()
            self.assertEqual((code, first["delivery"]["through"], first["events"]), (200, 0, []))
            recent.extend([
                {"n": 1, "type": "buy", "cat": "trade", "pid": "p1", "turn": 0, "port": "hongkong",
                 "good": "tea", "qty": 5},
                {"n": 2, "type": "sailed", "cat": "voyage", "pid": "p1", "turn": 1, "origin": "hongkong",
                 "dest": "singapore", "table_focus": {"cash": 6250}},
            ])
            active["n"] = 2
            handler.path = "/api/table?" + urlencode(dict(game=gid, level="open", after=0))
            code, recovered = handler._get()
            self.assertEqual((code, recovered["delivery"]["through"]), (200, 2))
            self.assertEqual(recovered["events"][0]["visit"]["buy"], {"tea": 5})
            handler.path = "/api/table?" + urlencode(dict(game=gid, level="open", after=2))
            self.assertEqual(handler._get()[1]["events"], [])


if __name__ == "__main__":
    unittest.main()
