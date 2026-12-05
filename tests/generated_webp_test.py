"""Generate portrait and Art Bible generate save the farm's PNG as WebP, and keep the PNG when they cannot.
Runs in a scratch copy of the folders; the image farm is faked.
Run:  python tests/generated_webp_test.py"""
import io
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config    # noqa: E402
import imagegen  # noqa: E402
import media     # noqa: E402
import server    # noqa: E402

try:
    from PIL import Image
except ImportError:
    print("SKIPPED: Pillow is not installed")
    sys.exit(0)

tmp = tempfile.mkdtemp()
media.WEB = os.path.join(tmp, "web")
media.MEDIA_DIR = os.path.join(media.WEB, "media")
media.TRASH_DIR = os.path.join(media.MEDIA_DIR, "_trash")
media.UPLOAD_DIR = config.UPLOAD_DIR = os.path.join(media.WEB, "uploads")
media.LIB_FILE = os.path.join(tmp, "config", "media.json")
server.ARTBIBLE_FILE = os.path.join(tmp, "config", "artbible_examples.json")
os.makedirs(os.path.join(tmp, "config"))
os.makedirs(media.UPLOAD_DIR)
server.journal.log = lambda *a, **k: None

buf = io.BytesIO()
gradient = Image.linear_gradient("L").resize((512, 680))
Image.merge("RGB", (gradient, gradient, gradient)).save(buf, "PNG", compress_level=0)
GOOD = buf.getvalue()
BROKEN = b"not a picture at all"

sent = []
request = object.__new__(server.Handler)
request.headers = {"X-SeaTrader": "admin"}
request._admin_ok = lambda: True
request._via = lambda: {}
request._send = lambda code, body, *a, **k: sent.append(body)


def post(what, body):
    request._body = lambda *a, **k: body
    sent.clear()
    request._admin_post(what, {})
    assert sent[-1]["ok"], sent[-1]
    return sent[-1]


try:
    for farm, ext in ((GOOD, ".webp"), (BROKEN, ".png")):
        imagegen.generate_portrait = lambda *a, data=farm, **k: data
        imagegen.generate_image = lambda *a, data=farm, **k: (data, 7)
        portrait = post("imagegen/portrait", {"character": "bosun", "prompt": "a bosun"})["url"]
        sent.clear()
        request._artbible_generate({"slot": "hero", "aspect": next(iter(imagegen.ASPECTS)), "prompt": "a harbour"})
        assert sent[-1]["ok"], sent[-1]
        example = sent[-1]["example"]["url"]
        for url in (portrait, example):
            assert url.startswith("/uploads/") and url.endswith(ext), url
            with open(media.path_for(url), "rb") as f:
                saved = f.read()
            if ext == ".webp":
                assert saved[8:12] == b"WEBP" and len(saved) < len(farm), url
            else:
                assert saved == farm, url
        with open(media.LIB_FILE, encoding="utf-8") as f:
            listed = {i["url"] for i in json.load(f)["items"]}
        assert {portrait, example} <= listed, listed
        with open(server.ARTBIBLE_FILE, encoding="utf-8") as f:
            assert json.load(f)["hero"][0]["url"] == example
    print("OK: generated portraits and Art Bible examples are saved as WebP, PNG kept when conversion fails")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
