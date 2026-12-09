"""Difficulty presets in the settings: the five economy dials and the three fixed levels (9 Dec 2026).

Run from the project folder:  python -m pytest tests/difficulty_config_test.py
"""
import copy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import config  # noqa: E402

NEW = ("start_debt", "spread", "purse", "swings", "shocks")


def saved_style():
    """Settings shaped like config/settings.json before the economy dials (and before jail)."""
    cfg = config.defaults()
    for row in cfg["difficulty"]["presets"].values():
        for k in NEW + ("jail",):
            row.pop(k, None)
    return cfg


def test_new_dials_filled_from_shipped_values():
    cfg, errors = config.validate(saved_style())
    assert not errors, errors
    p = cfg["difficulty"]["presets"]
    assert p["hard"]["spread"] == 1.3
    assert p["easy"]["purse"] == 1.3
    assert p["normal"]["shocks"] == 1.0
    assert p["hard"]["jail"] == 1.5
    assert (p["easy"]["start_debt"], p["normal"]["start_debt"], p["hard"]["start_debt"]) == (0.5, 1.0, 1.5)
    assert (p["easy"]["swings"], p["hard"]["swings"]) == (0.8, 1.25)
    assert (p["easy"]["shocks"], p["hard"]["shocks"]) == (0.75, 1.3)
    assert (p["easy"]["spread"], p["hard"]["purse"]) == (0.75, 0.75)


def test_saved_dial_kept():
    cfg = saved_style()
    cfg["difficulty"]["presets"]["hard"]["spread"] = 2.0
    cfg, errors = config.validate(cfg)
    assert not errors, errors
    assert cfg["difficulty"]["presets"]["hard"]["spread"] == 2.0


def test_presets_fixed_to_three_keys():
    extra = config.defaults()
    extra["difficulty"]["presets"]["brutal"] = copy.deepcopy(extra["difficulty"]["presets"]["hard"])
    _cfg, errors = config.validate(extra)
    assert any("Difficulty levels" in e for e in errors), errors

    missing = config.defaults()
    del missing["difficulty"]["presets"]["hard"]
    missing["difficulty"]["level"] = "normal"
    _cfg, errors = config.validate(missing)
    assert any("Difficulty levels" in e for e in errors), errors

    renamed = config.defaults()
    renamed["difficulty"]["presets"]["hard"]["name"] = "Monsoon"
    cfg, errors = config.validate(renamed)
    assert not errors, errors
    assert cfg["difficulty"]["presets"]["hard"]["name"] == "Monsoon"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("OK: difficulty config checks passed")
