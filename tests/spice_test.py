"""Checks the second helping of banked lines (spice_text.py): every line joins the end of its bank, uses
only that bank's {names}, has a family version, is read by the bank's own speaker, and its spoken version
carries no amounts. Run from the game folder: python tests/spice_test.py"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import banks         # noqa: E402
import cast          # noqa: E402
import config        # noqa: E402
import mandarin_text  # noqa: E402
import spice_text    # noqa: E402
import strings       # noqa: E402
import voice         # noqa: E402

NAMES = re.compile(r"\{(\w+)\}")


def names(t):
    return set(NAMES.findall(t))


def old_rows(stem):
    return [k for k in banks._stem_rows(stem) if k not in spice_text.EN]


def test_banks_run_without_gaps():
    for stem in set(spice_text.STEMS.values()):
        new = sorted((k for k, s in spice_text.STEMS.items() if s == stem), key=lambda k: int(k.rsplit(".", 1)[1]))
        rows = [k for k in banks._stem_rows(stem) if k not in mandarin_text.EN]   # added after the spice
        assert rows[-len(new):] == new, stem
        assert len(rows) <= banks.MAX_BANK, stem


def test_names_family_and_length():
    seen = {}
    for key, stem in spice_text.STEMS.items():
        allowed = set(banks.GLOBAL_TOKENS)
        for k in old_rows(stem) + [stem] * (stem in strings.EN):     # a new bank takes its plain line's names
            allowed |= names(strings.EN[k]) | names(strings.FAMILY.get(k, ""))
        line, clean = strings.EN[key], strings.FAMILY[key]
        assert line.strip() and clean.strip(), key
        assert names(line) <= allowed and names(clean) <= allowed, (key, line)
        assert names(line) == names(clean), (key, line, clean)
        assert len(line) <= banks.LONG_SPOKEN and len(clean) <= banks.LONG_SPOKEN, (key, len(line))
        assert line not in seen, (key, seen.get(line))
        seen[line] = key


def test_spoken_versions_have_no_amounts():
    for key in spice_text.STEMS:
        for shown, said in ((strings.EN[key], cast.SAY.get(key)), (strings.FAMILY[key], cast.SAY_FAMILY.get(key))):
            if names(shown) & banks.AMOUNTS:
                assert said, key
            if said:
                assert not (names(said) & banks.AMOUNTS), (key, said)
                assert names(said) <= names(shown), (key, said)


def test_each_line_keeps_the_banks_speaker():
    cfg = config.defaults()
    for key, stem in spice_text.STEMS.items():
        first = stem + ".0"
        assert cast.speaker_for(cfg, key) == cast.speaker_for(cfg, first) != "", key
        assert (key in cast.OFFICER_KEYS) == (first in cast.OFFICER_KEYS), key
        assert (key in cast.MAYOR_KEYS) == (first in cast.MAYOR_KEYS), key


def test_the_voice_recognises_each_line():
    for rating in ("historical", "family"):
        cfg = config.defaults()
        cfg["content"]["rating"] = rating
        text = strings.resolve(cfg)
        plan = voice.Planner()
        plan.configure(cfg, text)
        for key in spice_text.STEMS:
            shown = NAMES.sub(lambda m: "27" if m.group(1) in banks.AMOUNTS else "Rice", text[key])
            for token in banks.GLOBAL_TOKENS:
                shown = shown.replace("{%s}" % token, "Rice")
            found, _fields = plan.matcher.match(shown)
            assert found == key, (rating, key, found, shown)


def main():
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("OK: {} new lines".format(len(spice_text.STEMS)))


if __name__ == "__main__":
    main()
