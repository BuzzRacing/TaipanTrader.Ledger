"""Checks the banks for once-single lines (single_text.py): 25 lines each, only the plain line's {names}, a
family version, read by the plain line's speaker, no amounts spoken, drawn by the engine without repeats, and a
banked log line ranks as its bank. Run from the game folder: python tests/single_text_test.py"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import banks         # noqa: E402
import cast          # noqa: E402
import config        # noqa: E402,F401
import single_text   # noqa: E402
import strings       # noqa: E402
import voice         # noqa: E402

NAMES = re.compile(r"\{(\w+)\}")
STEMS = sorted(set(single_text.STEMS.values()))


def names(t):
    return set(NAMES.findall(t))


def test_twenty_five_each():
    assert STEMS == ["l.protect_low", "m.bought_lot", "m.cannons_filled", "m.contract_taken", "m.protected",
                     "m.repaired"], STEMS
    for stem in STEMS:
        rows = [k for k in banks._stem_rows(stem) if k != stem]
        assert rows == ["{}.{}".format(stem, i) for i in range(25)], (stem, rows[:3])


def test_names_family_speaker_and_length():
    seen = {}
    for key, stem in single_text.STEMS.items():
        allowed = set(banks.GLOBAL_TOKENS) | names(strings.EN[stem]) | names(strings.FAMILY.get(stem, ""))
        line, clean = strings.EN[key], strings.FAMILY[key]
        assert names(line) <= allowed and names(line) == names(clean), (key, line, clean)
        assert len(line) <= banks.LONG_SPOKEN and len(clean) <= banks.LONG_SPOKEN, (key, len(line))
        assert line not in seen and clean != "", (key, seen.get(line))
        seen[line] = key
        assert cast.LINE_DEFAULTS.get(key) == cast.LINE_DEFAULTS.get(stem), key
        for shown, said in ((line, cast.SAY.get(key)), (clean, cast.SAY_FAMILY.get(key))):
            if names(shown) & banks.AMOUNTS:
                assert said, key
            if said:
                assert not (names(said) & banks.AMOUNTS) and names(said) <= names(shown), (key, said)


def test_engine_draws_every_line_before_repeating():
    import engine
    g = engine.Game.__new__(engine.Game)
    p = {"name": "Test House"}
    drawn = [g._trade_say(p, "m.repaired") for _ in range(25)]
    assert sorted(drawn) == sorted("m.repaired.{}".format(i) for i in range(25)), drawn


def test_banked_log_line_keeps_its_rank():
    voice.PLAN.configure(config.load() if hasattr(config, "load") else {"voice": {}, "characters": {}}, strings.EN)
    key = "l.protect_low.3"
    assert voice.LOG_RANK.get(key) is None and voice.LOG_RANK["l.protect_low"] == 50
    shown = strings.EN[key].format(pirate="Li Yue", months=2, s="s", home="Hong Kong")
    assert voice.PLAN.matcher.key(shown) == key, voice.PLAN.matcher.key(shown)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("OK: single-line banks checks passed")
