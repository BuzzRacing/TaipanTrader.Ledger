"""Receipts are rationed: one of each kind per port visit, single-wording banks rest, customs_clean by chance."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cast
import receipt_ration as rr

TEXT = {"m.sold": "", "m.sold.0": "", "m.sold.1": "", "m.sold.jade.0": "", "m.sold.jade.1": "", "m.sold_loss": "",
        "m.bought": "", "m.bought.0": "", "m.repaired": "", "m.customs_clean": "", "m.customs_clean.0": ""}


def cfg(**receipts):
    return {"voice": {"receipts": receipts}}


class ReceiptRationTests(unittest.TestCase):
    def setUp(self):
        rr.reset()

    def test_one_of_each_kind_per_visit(self):
        c, v = cfg(), ("g", "p1", 5, "manila")
        self.assertTrue(rr.allow(c, TEXT, "m.sold.1", v))
        self.assertFalse(rr.allow(c, TEXT, "m.sold.jade.0", v))     # cargo variants are the same kind
        self.assertFalse(rr.allow(c, TEXT, "m.sold_loss", v))
        self.assertTrue(rr.allow(c, TEXT, "m.bought.0", v))         # another kind still speaks
        self.assertTrue(rr.allow(c, TEXT, "m.sold.0", ("g", "p1", 6, "saigon")))   # next visit
        self.assertTrue(rr.allow(c, TEXT, "m.sold.0", ("g", "p2", 5, "manila")))   # another captain

    def test_single_wording_rests(self):
        c = cfg(single_gap=6)
        self.assertTrue(rr.allow(c, TEXT, "m.repaired", ("g", "p1", 1, "manila")))
        self.assertFalse(rr.allow(c, TEXT, "m.repaired", ("g", "p1", 4, "saigon")))
        self.assertTrue(rr.allow(c, TEXT, "m.repaired", ("g", "p1", 7, "saigon")))

    def test_chance_and_errors(self):
        never, always = cfg(chance={"m.customs_clean": 0.0}), cfg(chance={"m.customs_clean": 1.0})
        self.assertFalse(rr.allow(never, TEXT, "m.customs_clean.0", ("g", "p1", 1, "manila")))
        self.assertTrue(rr.allow(always, TEXT, "m.customs_clean.0", ("g", "p1", 2, "manila")))
        self.assertTrue(rr.allow(never, TEXT, "e.no_room", ("g", "p1", 1, "manila")))
        self.assertTrue(rr.allow(never, TEXT, "m.customs_clean", None))
        hits = sum(rr.allow(cfg(), TEXT, "m.customs_clean", ("g", "p1", m, "manila")) for m in range(300))
        self.assertTrue(60 < hits < 150, hits)

    def test_new_game_starts_over(self):
        v = ("g1", "p1", 1, "manila")
        self.assertTrue(rr.allow(cfg(), TEXT, "m.sold", v))
        self.assertTrue(rr.allow(cfg(), TEXT, "m.sold", ("g2", "p1", 1, "manila")))

    def test_rules_are_clamped(self):
        r = rr.rules({"per_visit": -3, "single_gap": True, "chance": {"m.x": 2, "m.y": 0.5, "l.z": 0.5}, "junk": 1})
        self.assertEqual(r, {"per_visit": 1, "single_gap": 6, "chance": {"m.y": 0.5}})
        self.assertEqual(cast.VOICE_DEFAULTS["receipts"], rr.DEFAULTS)


if __name__ == "__main__":
    unittest.main()
