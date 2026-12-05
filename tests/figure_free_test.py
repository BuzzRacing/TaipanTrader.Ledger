"""The voice never says a sum or a big count (29 Nov 2026): every recording with one in it is paid for once and
never heard again. Every spoken line a voice reads is figure-free, in both ratings, and the planner refuses a line
that still carries one. Run from the game folder: python tests/figure_free_test.py"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import cast          # noqa: E402
import config        # noqa: E402
import house_voice   # noqa: E402
import strings       # noqa: E402
import voice         # noqa: E402

NAMES = re.compile(r"\{(\w+)\}")
# Fields that hold silver, a quantity of cargo or a capacity: different every time.
FIGURES = {"amount", "gain", "cost", "cash", "value", "total", "price", "fee", "stake", "fine", "owed", "patron",
           "house", "wages", "idle", "silver", "qty", "tax", "declared", "debt", "worth", "paid", "lost", "suggest"}
# Read by nobody (no speaker) or never read aloud (voice.LOG_RANK 0).
SILENT_OK = {"l.upkeep_debt", "l.yearly_upkeep"}


def test_no_voiced_line_says_a_figure():
    for rating in ("historical", "family"):
        cfg = config.defaults()
        cfg["content"]["rating"] = rating
        text = strings.resolve(cfg)
        bad = []
        for key in cast.spoken_keys(text):
            if key in SILENT_OK or not cast.speaker_for(cfg, key):
                continue
            said = cast.spoken_template(cfg, text, key)
            if set(NAMES.findall(said)) & FIGURES:
                bad.append((key, said[:90]))
        assert not bad, (rating, bad)


def test_family_spoken_versions_are_clean_and_figure_free():
    for key, (spoken, clean) in house_voice.FIGURE_FREE.items():
        assert cast.SAY[key] == spoken and cast.SAY_FAMILY[key] == clean, key
        for said in (spoken, clean):
            assert not (set(NAMES.findall(said)) & FIGURES), (key, said)
            assert set(NAMES.findall(said)) <= set(NAMES.findall(strings.EN[key])), (key, said)


def test_guard():
    say = ["Sold 60 rice for $951.", "It pays $27,313,200.", "offers you 712 silk privately", "We hold 1,200 units."]
    ok = ["We lost 2 ships.", "By the end of Dec 1868.", "Placed 1 share: 15% off your tax.", "Standing 75 in Saigon."]
    assert all(voice.FIGURE.search(t) for t in say), [t for t in say if not voice.FIGURE.search(t)]
    assert not any(voice.FIGURE.search(t) for t in ok), [t for t in ok if voice.FIGURE.search(t)]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("OK: figure-free voice checks passed")
