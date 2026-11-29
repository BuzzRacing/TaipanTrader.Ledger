"""persona_sheet.py (28 Nov 2026): the Persona Sheets give word for word the prompts the old tables gave.

tests/fixtures/persona_prompts_golden.json was written from persona_prompts_v2.py and tools/persona_looks.py
before their tables moved into the sheets. When a sheet is reworded on purpose, this test will say so; write the
fixture again from the new wording once the change has been looked at.
"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import persona_looks  # noqa: E402
import persona_prompts_v2 as pp  # noqa: E402
import persona_sheet as ps  # noqa: E402

GOLD = json.loads((ROOT / "tests" / "fixtures" / "persona_prompts_golden.json").read_text(encoding="utf-8"))


def args(spec):
    key, look, *mood = spec.split("|")
    return key, look, (mood[0] if mood else None)


class PersonaSheetTest(unittest.TestCase):
    def test_portraits_are_word_for_word(self):
        for spec, want in GOLD["build"].items():
            key, look, mood = args(spec)
            self.assertEqual(ps.compose(key, look, "portrait", mood), want, spec)
            self.assertEqual(pp.build(key, look, mood), want, spec)

    def test_wide_shots_are_word_for_word(self):
        for spec, want in GOLD["master"].items():
            key, look, mood = args(spec)
            self.assertEqual(ps.compose(key, look, "wide", mood), want, spec)
            self.assertEqual(pp.build_master(key, look, mood), want, spec)

    def test_a_card_saved_before_sheets_keeps_an_identity_edited_in_its_old_prompt_box(self):
        import cast
        import config
        cfg = config.defaults()
        for key, want in GOLD["saved"].items():
            card = cfg["characters"][key]
            del card["look"]
            card["portrait_prompt"] = pp.build(key, "topless").replace(" (age ", " from the far side of the moon (age ", 1)
        cfg, problems = config.validate(cfg)
        self.assertEqual(problems, [])
        try:
            ps.apply(cast.sheets(cfg))
            for key, want in GOLD["saved"].items():
                self.assertEqual(pp.build(key, "clean"), want["clean"], key)
                self.assertEqual(pp.build_master(key, "nude"), want["master_nude"], key)
        finally:
            ps.apply({k: dict(s) for k, s in ps.DEFAULTS.items()})

    def test_a_costume_reworded_in_the_old_prompt_box_becomes_her_topless_look(self):
        import config
        cfg = config.defaults()
        card = cfg["characters"]["narrator"]
        shipped = ps.DEFAULTS["narrator"]["topless"]
        reworded = pp.build("narrator", "topless").replace(shipped, "bare-breasted under the open frock coat")
        del card["look"]
        card["portrait_prompt"] = reworded
        cfg, _problems = config.validate(cfg)
        self.assertEqual(cfg["characters"]["narrator"]["look"]["topless"], "bare-breasted under the open frock coat")
        self.assertEqual(cfg["characters"]["narrator"]["portrait_prompt"], reworded)
        self.assertEqual(cfg["characters"]["narrator"]["prompt_before_sheet"], "")

    def test_a_card_the_first_conversion_set_aside_is_converted_again(self):
        import config
        cfg = config.defaults()
        shipped = ps.DEFAULTS["narrator"]["topless"]
        reworded = pp.build("narrator", "topless").replace(shipped, "bare-breasted under the open frock coat")
        cfg["characters"]["narrator"]["prompt_before_sheet"] = reworded      # as the first conversion left her
        magpie = cfg["characters"]["thieves"]                                # style swept into her home field
        magpie["look"]["home"] = "Kamala Pillai, a thief, her own costume, her own light, romanticized 1860 photograph"
        cfg, _problems = config.validate(cfg)
        self.assertEqual(cfg["characters"]["narrator"]["look"]["topless"], "bare-breasted under the open frock coat")
        self.assertEqual(cfg["characters"]["narrator"]["prompt_before_sheet"], "")
        self.assertEqual(cfg["characters"]["thieves"]["look"]["home"], ps.DEFAULTS["thieves"]["home"])
        self.assertIn("Kamala Pillai, a thief", cfg["characters"]["thieves"]["prompt_before_sheet"])
        again, _problems = config.validate(json.loads(json.dumps(cfg)))
        self.assertEqual(again["characters"], cfg["characters"])

    def test_a_reworked_old_prompt_is_kept_for_reference_not_lost(self):
        import config
        cfg = config.defaults()
        card = cfg["characters"]["crier"]
        del card["look"]
        card["portrait_prompt"] = "A hand-written prompt nobody could parse, auburn hair"
        cfg, _problems = config.validate(cfg)
        self.assertEqual(cfg["characters"]["crier"]["prompt_before_sheet"], "A hand-written prompt nobody could parse, auburn hair")
        self.assertEqual(cfg["characters"]["crier"]["portrait_prompt"], GOLD["build"]["crier|topless"])

    def test_the_old_tables_read_the_same(self):
        # Her sultry pose is now the opening of her sultry wording (29 Nov 2026); everything else reads as before.
        want = {k: dict(v, sultry=v["pose"] + ", " + v["sultry"], pose="") for k, v in GOLD["looks"].items()}
        self.assertEqual(pp.LOOKS, want)
        self.assertEqual(pp.MASTER, GOLD["master_scene"])
        self.assertEqual({k: pp.motion(k) for k in pp.LOOKS}, GOLD["motion"])
        self.assertEqual({k: list(persona_looks.look(k)) for k in ps.SHEETS}, GOLD["portable"])
        self.assertEqual({"TAIL": pp.TAIL, "MASTER_TAIL": pp.MASTER_TAIL, "SPICE_MOODS": pp.SPICE_MOODS}, GOLD["tails"])

    def test_every_prompt_carries_the_adult_anchor(self):
        for key in ps.SHEETS:
            self.assertGreaterEqual(ps.SHEETS[key]["age"], 18, key)
            self.assertIn(ps.ADULT, ps.portable(key)[0], key)
            if not ps.has_home(key):
                continue
            for shot in ps.SHOTS:
                for look in ps.LOOKS:
                    prompt = ps.compose(key, look, shot)
                    self.assertIn(ps.ADULT, prompt, (key, look, shot))
                    self.assertIn("(age {})".format(ps.SHEETS[key]["age"]), prompt, (key, look, shot))

    def test_every_home_sheet_is_complete(self):
        fields = {"heritage", "age", "face", "home", "light", "clean", "sultry", "sultry_plain", "boudoir",
                  "topless", "nude", "garment", "pose", "wide", "motion"}
        for key, sheet in ps.SHEETS.items():
            if ps.has_home(key):
                self.assertTrue(fields <= set(sheet) <= fields | {"battle", "battle_clean"}, key)
                self.assertTrue(all(sheet[f] for f in fields - {"face", "pose"}), key)

    def test_a_pose_goes_into_every_look_and_shot(self):
        sheet = dict(ps.DEFAULTS["taxlady"], pose="she is riding a motorcycle")
        for shot in ps.SHOTS:
            for look in ps.LOOKS:
                self.assertIn(", she is riding a motorcycle, ", ps.compose(sheet, look, shot), (look, shot))

    def test_a_place_paints_her_somewhere_else(self):
        s = ps.DEFAULTS["taxlady"]
        prompt = ps.compose("taxlady", "clean", "portrait", place="riding a motorcycle along the desert roads of Nevada")
        self.assertIn("riding a motorcycle along the desert roads of Nevada, " + s["clean"], prompt)
        self.assertTrue(prompt.startswith("An unmistakably adult English woman (age 36), " + s["face"]))
        for gone in (s["home"], s["light"], s["wide"]):
            self.assertNotIn(gone, prompt)
        self.assertTrue(prompt.endswith(ps.STYLE["portrait"]["clean"]))
        self.assertEqual(ps.used("clean", "portrait", "x"), ("heritage", "face", "pose", "clean"))
        self.assertEqual(ps.used("nude", "wide"), ("heritage", "home", "pose", "nude", "wide", "light"))

    def test_a_card_saved_when_pose_meant_the_sultry_pose_keeps_its_sultry_picture(self):
        import config
        cfg = config.defaults()
        card = cfg["characters"]["taxlady"]
        old_pose = GOLD["looks"]["taxlady"]["pose"]
        card["look"]["pose"], card["look"]["sultry"] = old_pose, GOLD["looks"]["taxlady"]["sultry"]
        del card["look_version"]
        cfg, _problems = config.validate(cfg)
        look = cfg["characters"]["taxlady"]["look"]
        self.assertEqual((look["pose"], look["sultry"]), ("", old_pose + ", " + GOLD["looks"]["taxlady"]["sultry"]))
        self.assertEqual(ps.compose(dict(look, age=36), "sultry"), GOLD["build"]["taxlady|sultry"])
        again, _problems = config.validate(json.loads(json.dumps(cfg)))
        self.assertEqual(again["characters"]["taxlady"]["look"], look)

    def test_a_wrong_look_or_shot_is_refused(self):
        with self.assertRaises(ValueError):
            ps.compose("narrator", "risque")
        with self.assertRaises(ValueError):
            ps.compose("narrator", "clean", "billboard")


if __name__ == "__main__":
    unittest.main()
