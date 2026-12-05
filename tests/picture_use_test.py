"""The picture counter leaves out your own looking in Admin. Run: python tests/picture_use_test.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import picture_use  # noqa: E402

HOST = "http://192.168.1.69:8765"
for page in ("/admin", "/admin?item=m1#media", "/admin.css?v=1", "/media-admin.css", "/theatre-admin.css", "/pictures",
             "/theatre-stage.html?s=1"):
    assert picture_use.looking(HOST + page), page
for page in ("/", "/board", "/table", "/dashboard", "/stats", "/manual", "/deck.css", "/?from=/admin"):
    assert not picture_use.looking(HOST + page), page
assert not picture_use.looking("") and not picture_use.looking(None) and not picture_use.looking("http://[bad")
picture_use._data = {"since": 1, "files": {"/media/a.webp": {"n": 3, "first": 1, "last": 2}}}
picture_use._library = lambda: {u: {"id": u, "url": u, "tags": ["t"], "enabled": False}
                                for u in ("/media/a.webp", "/media/b.webp")}
assert [r["url"] for r in picture_use.report(0)["top"]] == ["/media/a.webp"]
r = picture_use.report(0, unseen=True)
assert [(x["url"], x["n"]) for x in r["top"]] == [("/media/a.webp", 3), ("/media/b.webp", 0)], r
assert r["distinct"] == 1 and r["top"][1]["tags"] == ["t"] and r["top"][1]["enabled"] is False
print("picture use tests passed")
