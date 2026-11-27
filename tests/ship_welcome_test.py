"""A new ship: the shipwright speaks on every other purchase, from a bank that does not repeat, in both the
spicy and the family wording. Run from the game folder: python tests/ship_welcome_test.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import cast          # noqa: E402
import config        # noqa: E402
import engine        # noqa: E402
import strings       # noqa: E402
import voice         # noqa: E402

BANK = [k for k in strings.EN if k.startswith("m.ship_joined.")]
FIELDS = {"ship": "Lorcha", "name": "Kingfisher"}


def test_every_line_has_a_clean_twin():
    assert len(BANK) >= 10
    for k in BANK:
        assert strings.FAMILY[k] and strings.FAMILY[k] != strings.EN[k], k
        for text in (strings.EN[k], strings.FAMILY[k]):
            assert "{ship}" in text and "{name}" in text, k
            assert "ride her gently" not in text.lower(), k


def test_bank_is_hers_and_the_receipt_is_silent():
    for rating in ("historical", "family"):
        cfg = config.defaults()
        cfg["content"]["rating"] = rating
        text = strings.resolve(cfg)
        plan = voice.Planner()
        plan.configure(cfg, text)
        for k in BANK + ["m.ship_joined"]:
            found, _f = plan.matcher.match(text[k].format(**FIELDS))
            assert found == k, (rating, k, found)
            assert cast.speaker_for(cfg, k) == ("" if k == "m.ship_joined" else "shipwright"), k


def test_speaks_every_other_purchase_without_repeats():
    cfg, errors = config.validate(config.defaults())
    assert not errors, errors
    engine.configure(cfg)
    game = engine.Game(seed=1)
    game.join("Ann", "")
    game.act("p1", {"type": "start"}, present=["p1"])
    house = game.s["players"]["p1"]
    house["port"] = next(k for k in engine.PORTS if engine.PORTS[k]["shipyard"])
    said = []
    for _ in range(len(BANK) * 2):
        house["cash"], house["ships"] = 10 ** 7, house["ships"][:1]
        msg = game.act("p1", {"type": "buy_ship", "ship": "junk"}, present=["p1"])
        sh = house["ships"][-1]
        said.append(next(k for k in BANK + ["m.ship_joined"]
                         if engine.tx(k, ship=engine.SHIPS["junk"]["name"], name=sh["name"]) == msg))
    assert said[1::2] == ["m.ship_joined"] * len(BANK), said
    assert sorted(said[0::2]) == sorted(BANK), said


def main():
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("OK: ship welcome checks passed")


if __name__ == "__main__":
    main()
