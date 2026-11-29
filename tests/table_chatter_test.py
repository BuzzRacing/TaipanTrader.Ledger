"""The Table's routine voyage lines are rationed, never doubled up, and drawn from their banks without repeats."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import banks
import config
import strings
import table_chatter


def cfg_with(**routine):
    return {"voice": {"table_routine": routine}}


def sail(n, sea=0, pid="p1"):
    return {"n": n, "type": "sailed", "pid": pid, "dest": "manila", "sea": sea}


def land(n, port, pid="p1"):
    return {"n": n, "type": "arrived", "pid": pid, "port": port}


def desk(n, pid="p1", **result):
    return {"n": n, "type": "customs_declare", "pid": pid, "port": "manila", "report": {"result": result}}


class TableChatterTests(unittest.TestCase):
    def setUp(self):
        table_chatter.reset()
        banks._DECKS.clear()

    def test_departure_is_one_voice_never_two(self):
        always = cfg_with(departure={"chance": 1.0, "gap": 0})
        calm, rough = table_chatter.plan(always, "g", sail(1, sea=1)), table_chatter.plan(always, "g", sail(2, sea=3))
        self.assertTrue(calm["host"].startswith("gm.departure") and calm["narrator"] is None, calm)
        self.assertTrue(rough["narrator"].startswith("l.table_underway") and rough["host"] is None, rough)

    def test_a_line_rests_after_it_is_said(self):
        rule = cfg_with(departure={"chance": 1.0, "gap": 2})
        said = [bool(table_chatter.plan(rule, "g", sail(n))["host"]) for n in range(1, 8)]
        self.assertEqual(said, [True, False, False, True, False, False, True])

    def test_default_ration_thins_the_lines_out(self):
        cfg = {"voice": {}}
        runs = [table_chatter.plan(cfg, "g", land(n, "manila")) for n in range(1, 301)]
        said = sum(bool(r["host"]) for r in runs)
        self.assertTrue(runs[0]["host"])
        self.assertTrue(30 <= said <= 90, said)                 # every landfall was 300; a third with rests is ~60
        gaps = [b - a for a, b in zip([i for i, r in enumerate(runs) if r["host"]], [i for i, r in enumerate(runs) if r["host"]][1:])]
        self.assertTrue(min(gaps) > 2, gaps)

    def test_first_landfall_in_a_port_is_always_said(self):
        never = cfg_with(arrival={"chance": 0.0, "gap": 9})
        said = [bool(table_chatter.plan(never, "g", land(n, port))["host"]) for n, port in enumerate(["manila", "saigon", "manila", "saigon", "bangkok"], 1)]
        self.assertEqual(said, [True, True, False, False, True])
        self.assertTrue(table_chatter.plan(never, "g", land(9, "manila", pid="p2"))["host"])

    def test_customs_news_is_never_rationed(self):
        never = cfg_with(customs_clear={"chance": 0.0, "gap": 9})
        self.assertEqual(table_chatter.plan(never, "g", desk(1, caught=True))["host"], "gm.customs_caught")
        self.assertEqual(table_chatter.plan(never, "g", desk(2, paid=500))["host"], "gm.customs_buyout")
        self.assertIsNone(table_chatter.plan(never, "g", desk(3, lines=[{"good": "tea"}]))["host"])
        self.assertTrue(table_chatter.plan(never, "g", desk(4, lines=[{"good": "opium", "hid": 3}]))["host"].startswith("gm.customs_clear"))

    def test_polling_gets_the_same_answer_and_a_new_game_starts_over(self):
        rule = cfg_with(departure={"chance": 0.5, "gap": 1})
        first = [table_chatter.plan(rule, "g", sail(n)) for n in range(1, 40)]
        again = [table_chatter.plan(rule, "g", sail(n)) for n in range(1, 40)]
        self.assertEqual(first, again)
        self.assertTrue(any(r["host"] for r in first) and not all(r["host"] for r in first))
        never = cfg_with(arrival={"chance": 0.0, "gap": 9})
        self.assertTrue(table_chatter.plan(never, "g", land(50, "manila"))["host"])
        self.assertTrue(table_chatter.plan(never, "g2", land(1, "manila"))["host"])

    def test_wording_comes_from_the_whole_bank_without_repeats(self):
        always = cfg_with(arrival={"chance": 1.0, "gap": 0})
        bank = [k for k in strings.EN if k == "gm.arrival" or k.startswith("gm.arrival.")]
        self.assertGreaterEqual(len(bank), 12)
        with patch.object(banks, "apply", lambda: None):
            keys = [table_chatter.plan(always, "g", land(n, "manila"))["host"] for n in range(1, 2 * len(bank) + 1)]
            self.assertEqual(set(keys[:len(bank)]), set(bank))
            self.assertEqual(set(keys[len(bank):]), set(bank))
            self.assertTrue(all(a != b for a, b in zip(keys, keys[1:])), keys)
            with patch.dict(strings.EN, {k: "" for k in bank}):          # the whole bank retired: she says nothing
                self.assertIsNone(table_chatter.plan(always, "g", land(999, "manila"))["host"])

    def test_every_routine_line_has_a_clean_twin_and_is_cast(self):
        import cast
        cfg = config.defaults()
        for prefix, who in (("gm.departure", "gamemaster"), ("gm.arrival", "gamemaster"), ("gm.customs_clear", "gamemaster"), ("l.table_underway", "narrator")):
            keys = banks.live_keys(prefix, strings.EN)
            self.assertEqual(keys[0], prefix)
            self.assertGreaterEqual(len(keys), 8, prefix)
            self.assertEqual(len({strings.EN[k] for k in keys}), len(keys), prefix)
            for k in keys:
                self.assertTrue(strings.FAMILY.get(k) and strings.FAMILY[k] != strings.EN[k], k)
                self.assertEqual(cast.speaker_for(cfg, k), who, k)
                strings.EN[k].format(port="Manila", name="Ann"); strings.FAMILY[k].format(port="Manila", name="Ann")

    def test_the_report_lists_every_bank_a_beat_draws_from(self):
        always = cfg_with(departure={"chance": 1.0, "gap": 0}, arrival={"chance": 1.0, "gap": 0}, customs_clear={"chance": 1.0, "gap": 0})
        events = [sail(1, sea=0), sail(2, sea=3), land(3, "manila"), desk(4, lines=[])]
        drawn = {(e["type"], banks.bank_id(k)) for e in events for k in table_chatter.plan(always, "g", e).values() if k}
        beat = {"sailed": "departure", "arrived": "arrival", "customs_declare": "customs_clear"}
        self.assertEqual({(beat[kind], bank) for kind, bank in drawn}, set(table_chatter.BANKS))

    def test_settings_are_cleaned_and_defaulted(self):
        self.assertEqual(table_chatter.rules(None), table_chatter.DEFAULTS)
        dirty = table_chatter.rules({"arrival": {"chance": 7, "gap": -1}, "departure": {"chance": 0.2, "gap": 3}, "narrator_sea": "x", "junk": 1})
        self.assertEqual(dirty["arrival"], table_chatter.DEFAULTS["arrival"])
        self.assertEqual(dirty["departure"], {"chance": 0.2, "gap": 3})
        self.assertEqual(dirty["narrator_sea"], 2)
        self.assertNotIn("junk", dirty)
        cfg = config.defaults()
        cfg["voice"]["table_routine"] = {"arrival": {"chance": 0.1, "gap": 4}}
        cfg, _errors = config.validate(cfg)
        self.assertEqual(cfg["voice"]["table_routine"]["arrival"], {"chance": 0.1, "gap": 4})
        self.assertEqual(cfg["voice"]["table_routine"]["departure"], table_chatter.DEFAULTS["departure"])


if __name__ == "__main__":
    unittest.main()
