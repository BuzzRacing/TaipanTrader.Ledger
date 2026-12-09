"""Contraband won in a sea battle gets one free pass through customs (owner's decision, 8 Dec 2026).

The house did not plan to carry it, so the first port it docks at after the fight lets the prize
through. Anything it bought itself is searched as usual, and the pass ends at that first port.

Run from the project folder:  python -m pytest tests/prize_pass_test.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from engine import PORTS  # noqa: E402
from hide_test import setup, new_game, teardown_function  # noqa: E402,F401


def _arrive(seed=0):
    """Sail a house carrying risky cargo into a searching port; None if blown off course."""
    setup(contraband__seize_chance=1.0, contraband__seize_banned=1.0, contraband__seize_rep_relief=0.0,
          customs__enabled=False)
    g, p = new_game(seed=seed)
    dest = next(k for k in PORTS if k != p["port"] and g.at_risk(k))
    return g, p, dest, sorted(g.at_risk(dest))


def _sail(g, p, dest):
    g.act("p1", {"type": "sail", "dest": dest, "orders": "run"}, present=["p1"])
    assert g.maybe_advance({"p1"})
    return p["port"] == dest


def test_stowed_plunder_is_tagged():
    g, p, _dest, risky = _arrive()
    g._stow_plunder(p, {risky[0]: 7})
    g._stow_plunder(p, {risky[0]: 3})
    assert p["prize_pass"] == {risky[0]: 10}
    assert p["cargo"][risky[0]] == 10


def test_prize_contraband_is_waved_through_once():
    for seed in range(30):
        g, p, dest, risky = _arrive(seed)
        g._stow_plunder(p, {k: 20 for k in risky})
        if not _sail(g, p, dest):
            continue
        assert p["cargo"] == {k: 20 for k in risky}, "nothing won at sea is seized"
        assert not any("fined you" in line for line in p["log"]), "and nothing is fined"
        assert "prize_pass" not in p, "the pass ends at the first port"
        assert any("won at sea" in line for line in p["log"])
        return
    raise AssertionError("never made port")


def test_bought_contraband_is_still_searched():
    for seed in range(30):
        g, p, dest, risky = _arrive(seed)
        p["cargo"] = {k: 20 for k in risky}           # bought before sailing
        p["basis"] = {k: 10.0 for k in risky}
        g._stow_plunder(p, {risky[0]: 5})             # then a little more won at sea
        if not _sail(g, p, dest):
            continue
        assert p["cargo"].get(risky[0], 0) >= 5, "the prize units stay aboard"
        assert sum(p["cargo"].values()) < 20 * len(risky) + 5, "the bought units were searched"
        assert any("won at sea" in line for line in p["log"])
        return
    raise AssertionError("never made port")


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
