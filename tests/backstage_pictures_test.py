"""The Harbor Activity backstage picture jobs (tools/queue_backstage_pictures.py).

Run: python -m pytest tests/backstage_pictures_test.py -q
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
import harbor_activity_text  # noqa: E402
import queue_backstage_pictures as backstage  # noqa: E402


def test_every_chapter_host_has_both_moments():
    assert {who for who, _moment in backstage.SHOTS} == set(harbor_activity_text.HOSTS.values())
    assert sorted(moment for _who, moment in backstage.SHOTS) == sorted(["ready", "off"] * 9)


def test_a_pair_is_the_same_moment_seed_and_frame_filed_apart():
    for (who, moment), shot in backstage.SHOTS.items():
        clean, bare = backstage.pair(who, moment)
        assert clean["seed"] == bare["seed"] and isinstance(clean["seed"], int)
        assert clean["aspect"] == bare["aspect"] == "3:4" and clean["count"] == bare["count"] == 1
        assert (clean["nsfw"], bare["nsfw"]) == ("no", "yes")
        assert clean["subject"] == bare["subject"] == who and clean["kind"] == "persona"
        assert clean["tags"] == "backstage, stats, backstage-{}, clean".format(moment)
        assert bare["tags"] == "backstage, stats, backstage-{}".format(moment)
        for job in (clean, bare):
            assert shot["moment"] in job["prompt"] and backstage.SETTING in job["prompt"]
        assert "fully dressed" in clean["prompt"] and "fully dressed" not in bare["prompt"]


def test_no_two_shots_share_a_seed_and_another_take_changes_it():
    seeds = [backstage.pair(who, moment)[0]["seed"] for who, moment in backstage.SHOTS]
    assert len(set(seeds)) == len(seeds)
    assert backstage.pair("crier", "ready", take=2)[0]["seed"] != backstage.pair("crier", "ready")[0]["seed"]


def test_a_woman_looking_elsewhere_is_not_told_to_face_the_viewer():
    for job in backstage.pair("shipwright", "off"):
        assert "direct gaze" not in job["prompt"]
    assert "direct gaze" in backstage.pair("bookmaker", "ready")[0]["prompt"]


def test_a_card_pose_stays_out_because_the_moment_is_her_pose(monkeypatch):
    sheets = dict(backstage.persona_sheet.SHEETS)
    sheets["crier"] = dict(sheets["crier"], pose="standing on a bollard ringing her bell")
    monkeypatch.setattr(backstage.persona_sheet, "SHEETS", sheets)
    for job in backstage.pair("crier", "off"):
        assert "bollard ringing" not in job["prompt"] and "eating a bun" in job["prompt"]


def test_the_coverage_report_knows_backstage_pictures_fill_one_slot():
    import coverage
    assert coverage._slot_only({"tags": ["backstage", "stats"], "roles": []})
    assert not coverage._slot_only({"tags": ["stats"], "roles": ["idle"]})


def test_screens_are_told_a_backstage_picture_s_seed_and_no_other(monkeypatch):
    import media
    def item(ident, tags, seed):
        return {"id": ident, "url": "/media/persona/crier/{}.webp".format(ident), "type": "image", "kind": "persona",
                "subject": "crier", "roles": [], "tags": tags, "nsfw": False, "weight": 3, "primary": False, "seed": seed,
                "enabled": True, "reviewed": True}
    monkeypatch.setattr(media, "load", lambda cfg: {"items": [item("m1", ["backstage", "stats"], 77), item("m2", ["idle"], 88)],
                                                    "rules": {}, "options": {}})
    monkeypatch.setattr(media, "approved", lambda it: True)
    monkeypatch.setattr(media, "_exists", lambda url: True)
    monkeypatch.setattr(media, "family", lambda cfg: False)
    monkeypatch.setattr(media, "_casting", lambda cfg: {})
    monkeypatch.setattr(media, "_family_rules", lambda lib, cfg=None: (frozenset(), frozenset()))
    media._public_cache.clear()
    media._cache["mtime"] = "backstage-test"
    sent = {entry["id"]: entry for entry in media.public({})["items"]["persona"]["crier"]}
    media._public_cache.clear()
    assert sent["m1"]["sd"] == 77 and "sd" not in sent["m2"]
