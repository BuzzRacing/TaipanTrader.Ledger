"""The lobby level pictures in the Media Library (9 Dec 2026): a slot per level, and a family screen never gets
the adult picture, even when that is the only one the slot has. Runs in a scratch copy of the folders.
Run:  python tests/waters_media_test.py"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
import media   # noqa: E402

PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000020000000308020000000000000000")


def scratch():
    tmp = tempfile.mkdtemp()
    media.WEB = os.path.join(tmp, "web")
    media.MEDIA_DIR = os.path.join(media.WEB, "media")
    media.TRASH_DIR = os.path.join(media.MEDIA_DIR, "_trash")
    media.UPLOAD_DIR = os.path.join(media.WEB, "uploads")
    media.LIB_FILE = os.path.join(tmp, "config", "media.json")
    os.makedirs(media.UPLOAD_DIR)
    media._cache["mtime"] = None
    media._public_cache.clear()
    return tmp


def urls(cfg, subject):
    return [e["u"] for e in media.public(cfg)["items"].get("scene", {}).get(subject, [])]


def test_level_slots_exist():
    cfg = config.defaults()
    keys = [k for k, _label in media.subjects(cfg)["scene"]]
    for level in ("waters_easy", "waters_normal", "waters_hard"):
        assert level in keys, level


def test_family_never_gets_the_adult_picture():
    tmp = scratch()
    try:
        cfg = config.defaults()
        adult = media.add_bytes(PNG, ".png", "scene", "waters_hard", ["background"], (), True, "upload", reviewed=True)
        cfg["content"]["rating"] = "family"
        media._public_cache.clear()
        assert urls(cfg, "waters_hard") == [], "only an adult picture: a family screen gets none"
        clean = media.add_bytes(PNG, ".png", "scene", "waters_hard", ["background"], (), False, "upload", reviewed=True)
        media._public_cache.clear()
        assert urls(cfg, "waters_hard") == [clean["url"]]
        cfg["content"]["rating"] = "historical"
        media._public_cache.clear()
        assert urls(cfg, "waters_hard") == [clean["url"]], "Taipan Trader never shows the adult picture"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    test_level_slots_exist()
    test_family_never_gets_the_adult_picture()
    print("OK: lobby level picture checks passed")
