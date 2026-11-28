"""The tax-desk and weather recipes (24 Nov 2026): recipe_scenes.py paints what the .bat files painted."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import recipe_scenes  # noqa: E402
import recipes  # noqa: E402
import theme_guard  # noqa: E402


def settings():
    return json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))


class RecipeScenesTest(unittest.TestCase):
    def test_every_officer_gets_four_desk_tells_as_a_pair(self):
        cfg = settings()
        prompts, labels, notes = recipe_scenes.all_prompts(cfg)
        officers = recipe_scenes.officers(cfg)
        self.assertEqual(len(officers), 10)
        for cid in officers:
            self.assertEqual(sorted(k for k in prompts[cid]), sorted(recipe_scenes.TAX_ENTRY_ROLES), cid)
            for key, e in prompts[cid].items():
                self.assertTrue(e["nsfw"] and e["clean"] and e["nsfw"] != e["clean"], (cid, key))
                self.assertEqual(e["aspect"], "3:4")
                self.assertEqual(e["need"], e["tags"])                       # the mood is the tag the desk looks for
                self.assertIn(e["role"], ("sly", "idle"))
                self.assertEqual(theme_guard.leaks(e["nsfw"] + " " + e["clean"]), [], (cid, key))
        self.assertEqual(prompts["officer_hongkong"]["tax_entry_sly"]["role"], "sly")
        self.assertEqual(prompts["officer_hongkong"]["tax_entry_hungry"]["role"], "idle")
        self.assertEqual(notes, [])

    def test_the_desk_tell_is_the_prompt_the_bat_made(self):
        import queue_persona_pairs as pairs
        cfg = settings()
        base = cfg["characters"]["officer_hongkong"]["portrait_prompt"]
        e = recipe_scenes.all_prompts(cfg)[0]["officer_hongkong"]["tax_entry_hungry"]
        want = pairs.pp.build("officer_hongkong", "nude", pairs.MOODS["hungry"], saved=base)
        self.assertEqual(e["nsfw"], want[:6000])

    def test_the_weather_set_is_twelve_looks_with_one_prompt_per_pose(self):
        prompts, labels, _notes = recipe_scenes.all_prompts(settings())
        wet = prompts["crier"]
        self.assertEqual(sorted(wet), sorted(recipe_scenes.WEATHER_ROLES))
        self.assertEqual(len(wet), 12)
        for kind in recipe_scenes.WEATHERS:
            nude, top, clean = (wet["weather_{}_{}".format(look, kind)] for look in recipe_scenes.LOOKS)
            self.assertEqual((len(nude["variants"]["nsfw"]), len(top["variants"]["nsfw"]), len(clean["variants"]["clean"])), (4, 5, 5))
            self.assertEqual(nude["not"], ["topless"])                       # nude is "weather-<kind>" without topless
            self.assertEqual(top["need"], ["weather-" + kind, "topless"])
            self.assertEqual((nude["clean"], top["clean"], clean["nsfw"]), ("", "", ""))
            self.assertEqual({e["role"] for e in (nude, top, clean)}, {"weather"})
            for e in (nude, top, clean):
                for text in e["variants"]["nsfw"] + e["variants"]["clean"]:
                    self.assertEqual(theme_guard.leaks(text), [], e["label"])
        self.assertEqual(len(labels), 12 + 4 + 5 + 2 + 12)    # weather, desk tells, rotten cargo, pick button, Chronicle

    def test_the_weather_prompts_match_the_two_weather_bats(self):
        import queue_weather_pictures as q
        import queue_weather_topless as t
        wet = recipe_scenes.all_prompts(settings())[0]["crier"]
        nude = [j for kind, ver, j in q.jobs() if kind == "calm" and ver == "nsfw"]
        self.assertEqual(wet["weather_nude_calm"]["variants"]["nsfw"], [j["prompt"] for j in nude])
        top = [j for kind, ver, j in t.jobs() if kind == "typhoon" and ver == "topless"]
        self.assertEqual(wet["weather_topless_typhoon"]["variants"]["nsfw"], [j["prompt"] for j in top])

    def test_starter_recipes_use_the_recipes_own_roles(self):
        by = {r["id"]: r for r in recipes.STARTERS}
        self.assertEqual(by["tax_desk_faces"]["roles"], recipe_scenes.TAX_ENTRY_ROLES)
        self.assertEqual(by["weather_topless_looks"]["nsfw"], 5)
        self.assertEqual(by["weather_clean_looks"]["clean"], 5)
        for rid in ("tax_desk_faces", "weather_nude_looks", "weather_topless_looks", "weather_clean_looks"):
            self.assertEqual(recipes.clean_one(by[rid])["roles"], by[rid]["roles"], rid)   # the roles survive saving

    def test_a_new_starter_reaches_a_saved_list_once(self):
        old = recipes.PATH
        with tempfile.TemporaryDirectory() as d:
            recipes.PATH = os.path.join(d, "media_recipes.json")
            try:
                with open(recipes.PATH, "w", encoding="utf-8") as f:
                    json.dump({"recipes": [{"id": "mine", "name": "Mine"}]}, f)
                self.assertEqual([r["id"] for r in recipes.load()], ["mine", "exact_count", "rot_cargo_looks",
                                                                     "powder_pick_looks", "voyage_end_looks",
                                                                     "finale_group_shot"])
                self.assertTrue(recipes.load()[1]["exact"])
                recipes.save([r for r in recipes.load() if r["id"] == "mine"])
                self.assertEqual([r["id"] for r in recipes.load()], ["mine"])   # deleted stays deleted
            finally:
                recipes.PATH = old

    def test_the_pick_button_recipe(self):
        prompts, _labels, _notes = recipe_scenes.all_prompts(settings())
        mine = {k: e for k, e in prompts["bosun"].items() if k.startswith("pick_")}
        self.assertEqual(sorted(mine), sorted(recipe_scenes.PICK_ROLES))
        for key, e in mine.items():
            self.assertEqual((e["aspect"], e["role"]), ("3:2", key.replace("pick_pose_", "pick_")))
            self.assertEqual((len(e["variants"]["nsfw"]), len(e["variants"]["clean"])), (3, 3))
            for text in e["variants"]["nsfw"] + e["variants"]["clean"]:
                self.assertEqual(theme_guard.leaks(text), [], key)
        saved = recipes.clean_one({r["id"]: r for r in recipes.STARTERS}["powder_pick_looks"])
        self.assertEqual((saved["subjects"], saved["roles"]), (["bosun"], recipe_scenes.PICK_ROLES))

    def test_the_voyage_end_recipe_paints_what_the_bat_paints(self):
        import media
        import queue_voyage_end_pictures as v
        cfg = settings()
        prompts = recipe_scenes.all_prompts(cfg)[0]
        mine = {k: (who, e) for who, rows in prompts.items() for k, e in rows.items() if k.startswith("chron_")}
        self.assertEqual(sorted(mine), sorted(recipe_scenes.CHRON_ROLES))
        for key, (who, e) in mine.items():
            place = key[len("chron_"):]
            saved = cfg["characters"][who].get("portrait_prompt")
            bat = {t: v.job_for(place, t, 1, saved) for t in ("sultry", "clean")}
            self.assertEqual((e["nsfw"], e["clean"]), (bat["sultry"]["prompt"], bat["clean"]["prompt"]), key)
            self.assertEqual(sorted(e["tags"] + ["clean"]), sorted(bat["clean"]["tags"].split(", ")), key)
            self.assertEqual((e["role"], e["aspect"], e["need"]), ("portrait", "3:4", [v.TAG, v.base.PLACES[place][1]]))
            to = "right" if v.SIDES[place] == "left" else "left"
            for text in (e["nsfw"], e["clean"]):
                self.assertIn("face the {} side".format(to), text, key)
                self.assertIn("(age ", text)
                self.assertIn(v.pp.ADULT, text)
                self.assertNotRegex(text, r"(?i)\b(camera|viewer|gaze|eye contact|wink|you)\b")
                self.assertEqual(theme_guard.leaks(text), [], key)
            self.assertIsNone(media.NSFW_WORDS.search(e["clean"]), key)    # or the recipe holds it back
        saved = recipes.clean_one({r["id"]: r for r in recipes.STARTERS}["voyage_end_looks"])
        self.assertEqual(saved["roles"], recipe_scenes.CHRON_ROLES)

    def test_the_server_command_line_is_left_alone(self):
        saved = sys.argv
        sys.argv = ["server.py", "--port", "8765", "--only", "x"]
        try:
            recipe_scenes.all_prompts(settings())
        finally:
            after, sys.argv = sys.argv, saved
        self.assertEqual(after, ["server.py", "--port", "8765", "--only", "x"])


if __name__ == "__main__":
    unittest.main()
