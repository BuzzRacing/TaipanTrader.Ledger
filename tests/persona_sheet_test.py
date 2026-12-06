"""Persona prompt assembly, settings migration, and shared generation workflows."""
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


class PersonaSheetTest(unittest.TestCase):
    def test_look_shot_and_mood_are_composed_for_every_full_sheet(self):
        for key in pp.LOOKS:
            sheet = ps.SHEETS[key]
            for look in ps.LOOKS:
                for shot, aspect in ps.SHOTS.items():
                    with self.subTest(key=key, look=look, shot=shot):
                        plain = ps.compose(key, look, shot)
                        wink = ps.compose(key, look, shot, "wink")
                        self.assertIn(sheet[look], wink)
                        self.assertIn(aspect, wink)
                        self.assertIn(ps.MOODS["wink"], wink)
                        if sheet.get("expression"):
                            self.assertIn(sheet["expression"], plain)
                            self.assertNotIn(sheet["expression"], wink)
                        if shot == "wide":
                            self.assertIn(sheet["wide"], wink)
                        else:
                            self.assertNotIn(sheet["wide"], wink)
                        build = pp.build_master if shot == "wide" else pp.build
                        self.assertEqual(build(key, look, "wink"), wink)

    def test_a_card_saved_before_sheets_keeps_an_identity_edited_in_its_old_prompt_box(self):
        import cast
        import config
        cfg = config.defaults()
        keys = [k for k in pp.LOOKS if not k.startswith("mayor_")]     # a Mayor's card was born with her sheet, topless written
        for key in keys:
            card = cfg["characters"][key]
            del card["look"]
            card["portrait_prompt"] = pp.build(key, "topless").replace(" (age ", " from the far side of the moon (age ", 1)
        cfg, problems = config.validate(cfg)
        self.assertEqual(problems, [])
        try:
            ps.apply(cast.sheets(cfg))
            for key in keys:
                self.assertIn("from the far side of the moon", pp.build(key, "clean"), key)
                self.assertIn("from the far side of the moon", pp.build_master(key, "nude"), key)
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
        self.assertEqual(cfg["characters"]["crier"]["portrait_prompt"], pp.build("crier", "topless"))

    def test_existing_tools_read_the_same_sheets(self):
        for key in ps.SHEETS:
            self.assertEqual(persona_looks.look(key), ps.portable(key), key)
            if key in pp.LOOKS:
                self.assertEqual(pp.MASTER[key], ps.SHEETS[key]["wide"], key)
                self.assertEqual(pp.motion(key), ps.movement(key), key)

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
                self.assertTrue(fields <= set(sheet) <= fields | {"battle", "battle_clean", "props", "style", "expression"}, key)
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
        self.assertEqual(ps.used("clean", "portrait", "x"), ("heritage", "face", "pose", "clean", "style"))
        self.assertEqual(ps.used("nude", "wide"), ("heritage", "home", "expression", "pose", "nude", "wide", "light", "style"))

    def test_a_card_saved_when_pose_meant_the_sultry_pose_keeps_its_sultry_picture(self):
        import config
        cfg = config.defaults()
        card = cfg["characters"]["taxlady"]
        old_pose = "perched on the desk edge with one shoe dangling"
        wardrobe = card["look"]["sultry_plain"]
        card["look"]["pose"], card["look"]["sultry"] = old_pose, wardrobe
        del card["look_version"]
        cfg, _problems = config.validate(cfg)
        look = cfg["characters"]["taxlady"]["look"]
        self.assertEqual((look["pose"], look["sultry"]), ("", old_pose + ", " + wardrobe))
        self.assertIn(old_pose, ps.compose(dict(look, age=36), "sultry"))
        self.assertNotIn(old_pose, ps.compose(dict(look, age=36), "clean"))
        again, _problems = config.validate(json.loads(json.dumps(cfg)))
        self.assertEqual(again["characters"]["taxlady"]["look"], look)

    def test_legacy_bell_mentions_move_to_one_prop_and_deletion_survives_saving(self):
        import config
        from server import persona_image
        from tools.queue_table_story_art import jobs

        cfg = config.defaults()
        cfg["content"]["rating"] = "historical"
        legacy = cfg["characters"]["gamemaster"]["look"]
        del legacy["props"]
        legacy["home"] += ", jewelled brass bell and ivory gavel before her"
        legacy["sultry"] += ", one gloved hand on the gavel, the other raising the bell beside her ear"
        legacy["topless"] += ", the jewelled bell held up to cover very little"
        cfg, problems = config.validate(cfg)
        self.assertEqual(problems, [])
        card = cfg["characters"]["gamemaster"]
        self.assertEqual(sum("bell" in p["name"] for p in card["look"]["props"]), 1)
        for look in ps.LOOKS:
            for shot in ps.SHOTS:
                spec = persona_image(cfg, "gamemaster", {"look": look, "shot": shot, "mood": "wink"})
                self.assertEqual(spec["prompt"].count("bell"), 1)
        card["look"]["props"] = []
        cfg, problems = config.validate(json.loads(json.dumps(cfg)))
        self.assertEqual(problems, [])
        for _, key, _, _, _, brief in jobs():
            if key == "gamemaster":
                self.assertNotIn("bell", persona_image(cfg, key, brief)["prompt"])
        self.assertNotIn("bell", ps.movement(cfg["characters"]["gamemaster"]["look"]))

    def test_styles_and_prop_placement_are_shared_across_mode_and_scene(self):
        import config
        from server import persona_image

        cfg = config.defaults()
        card = cfg["characters"]["gamemaster"]
        card["look"]["style"] = "hand-colored historical lithograph"
        card["look"]["props"] = [
            {"name": "a blue porcelain cup", "placement": "held", "away": True},
            {"name": "a framed map", "placement": "nearby", "away": False},
        ]
        home = persona_image(cfg, "gamemaster", {"mode": "family", "look": "nude", "mood": "wink"})
        self.assertEqual((home["look"], home["nsfw"]), ("clean", "no"))
        self.assertIn("a framed map beside her", home["prompt"])
        away = persona_image(cfg, "gamemaster", {"mode": "family", "look": "clean", "shot": "wide", "place": "on deck"})
        self.assertEqual(away["aspect"], "16:9")
        self.assertNotIn("map", away["prompt"])
        for spec in (home, away):
            self.assertIn("holding a blue porcelain cup", spec["prompt"])
            self.assertIn("hand-colored historical lithograph", spec["prompt"])
            self.assertNotIn("photograph", spec["prompt"])

    def test_queue_rebuilds_the_same_prompt_as_the_preview(self):
        from unittest.mock import Mock, patch
        import config
        import server

        cfg = config.defaults()
        card = cfg["characters"]["gamemaster"]
        card["look"]["props"] = []
        selection = {"look": "clean", "mood": "wink", "shot": "wide"}
        expected = server.persona_image(cfg, "gamemaster", selection)
        handler = Mock()
        handler._via.return_value = {}
        with patch.object(server.engine, "CFG", cfg), patch.object(server.media.JOBS, "add", return_value={"id": "job"}) as add, patch.object(server.journal, "log"):
            server.Handler._media_post(handler, "generate", {"kind": "persona", "subject": "gamemaster", "selection": selection})
        self.assertEqual(add.call_args.args[3], expected["prompt"])
        self.assertEqual(add.call_args.args[7], "no")
        self.assertEqual(add.call_args.kwargs["aspect"], "16:9")

    def test_clip_uses_the_current_cast_motion_and_props(self):
        from unittest.mock import Mock, patch
        import config
        import server

        cfg = config.defaults()
        cfg["characters"]["gamemaster"]["look"]["props"] = []
        image = {"id": "still", "type": "image", "kind": "persona", "subject": "gamemaster", "url": "/media/still.webp"}
        handler = Mock()
        handler._via.return_value = {}
        with (patch.object(server.engine, "CFG", cfg), patch.object(server.media, "load", return_value={"items": [image]}),
              patch.object(server.media.JOBS, "add_video", return_value={"id": "clip"}) as add,
              patch.object(server.journal, "log")):
            server.Handler._media_post(handler, "video", {"id": "still", "persona_motion": True, "motion": "old wording"})
        self.assertEqual(add.call_args.args[1], ps.movement(cfg["characters"]["gamemaster"]["look"]))
        self.assertNotIn("bell", add.call_args.args[1])

    def test_a_wrong_look_or_shot_is_refused(self):
        with self.assertRaises(ValueError):
            ps.compose("narrator", "risque")
        with self.assertRaises(ValueError):
            ps.compose("narrator", "clean", "billboard")


if __name__ == "__main__":
    unittest.main()
