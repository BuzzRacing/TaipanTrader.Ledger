"""The Market tab's rot preview (28 Nov 2026): the forecast, its JavaScript twin, the First Mate's lines and
her picture batch.

Run from the project folder:  python -m pytest tests/rot_preview_test.py
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cast  # noqa: E402
import config  # noqa: E402
import engine  # noqa: E402
import media  # noqa: E402
import queue_rot_pictures as pictures  # noqa: E402
import recipe_scenes  # noqa: E402
import rot  # noqa: E402
import strings  # noqa: E402

CASES = [(0, 0, 900, 320, 3, .10), (0, 0, 6400, 320, 3, .10), (1480, 2.4, 600, 250, 3, .05),
         (600, 5.0, 0, 90, 3, .15), (100, 0, 100, 1000, 0, .10), (0, 0, 0, 100, 3, .10)]


def teardown_function(_fn):
    engine.configure(config.defaults())


def test_a_lot_sold_inside_the_grace_period_loses_nothing():
    got = rot.forecast(0, 0, 900, 320, 3, .10)
    assert got["lost"] == 0 and len(got["sold"]) == 3 and sum(got["sold"]) == 900


def test_a_big_lot_loses_a_share_and_every_unit_is_accounted_for():
    got = rot.forecast(0, 0, 6400, 320, 3, .10)
    assert .30 < got["lost"] / 6400 < .40
    assert abs(got["lost"] + sum(got["sold"]) - 6400) < 1


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_the_screen_does_the_same_sum():
    script = ("const fs=require('fs');eval(fs.readFileSync('web/market-trade.js','utf8')+"
              "';globalThis.f=rotForecast');console.log(JSON.stringify(%s.map(c=>f(...c))))" % json.dumps(CASES))
    out = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    for case, js in zip(CASES, json.loads(out)):
        py = rot.forecast(*case)
        assert abs(py["lost"] - js["lost"]) < 1e-6, case
        assert py["sold"] == pytest.approx(js["sold"]), case


def test_every_spoiling_cargo_has_lines_in_both_versions_read_by_the_first_mate():
    cfg = config.defaults()
    for good in rot.PRODUCTS + ("",):
        bank = ".".join(x for x in (rot.LINE_BANK, good) if x)
        keys = [k for k in strings.EN if k.startswith(bank + ".") and k[len(bank) + 1:].isdigit()]
        assert len(keys) >= 5, bank
        for k in keys:
            assert strings.FAMILY[k] and strings.FAMILY[k] != strings.EN[k], k
            assert cast.speaker_for(cfg, k) == "narrator", k


def test_the_line_draws_on_the_cargos_bank_and_the_general_one():
    engine.configure(config.defaults())
    g = engine.Game(seed=2)
    g.join("Ann", "")
    g.act("p1", {"type": "start"}, present=g.s["order"])
    p = g.s["players"]["p1"]
    heard = set()
    for turn in range(30):
        g.s["turn"] = turn
        heard.add(rot.warning_line(g, p, "tea"))
    assert len(heard) == 5 + 8


def test_the_pictures_are_filed_only_for_the_pop_up():
    assert "rot" in [r[0] for r in media.KINDS["persona"]["roles"]]
    todo = pictures.jobs({})
    assert len(todo) == 20
    for good, ver, job in todo:
        assert job["roles"] == ["rot"] and "rot-" + good in job["tags"] and job["nsfw"] == ("yes" if ver == "nsfw" else "no")
    found = recipe_scenes.rot_prompts(config.defaults(), [])["narrator"]
    assert sorted(found) == sorted(recipe_scenes.ROT_ROLES)
