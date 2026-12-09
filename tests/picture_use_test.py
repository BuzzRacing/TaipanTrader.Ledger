"""The picture counter leaves out your own looking in Admin. Run: python tests/picture_use_test.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import picture_use  # noqa: E402

HOST = "http://192.168.1.69:8765"
for page in ("/admin", "/admin?item=m1#media", "/admin.css?v=1", "/media-admin.css", "/theatre-admin.css", "/pictures",
             "/theatre-stage.html?s=1", "/stats", "/stats#gallery", "/harbor-activity.css?v=1"):
    assert picture_use.looking(HOST + page), page
for page in ("/", "/board", "/table", "/dashboard", "/tally", "/manual", "/deck.css", "/?from=/admin"):
    assert not picture_use.looking(HOST + page), page
assert not picture_use.looking("") and not picture_use.looking(None) and not picture_use.looking("http://[bad")
picture_use._data = {"since": 1, "files": {"/media/a.webp": {"n": 3, "first": 1, "last": 2}}}
picture_use._library = lambda: {u: {"id": u, "url": u, "tags": ["t"], "enabled": False}
                                for u in ("/media/a.webp", "/media/b.webp")}
assert [r["url"] for r in picture_use.report(0)["top"]] == ["/media/a.webp"]
r = picture_use.report(0, unseen=True)
assert [(x["url"], x["n"]) for x in r["top"]] == [("/media/a.webp", 3), ("/media/b.webp", 0)], r
assert r["distinct"] == 1 and r["top"][1]["tags"] == ["t"] and r["top"][1]["enabled"] is False
# Each fetch is also counted under the day it happened, for Harbor Activity's date ranges.
import time  # noqa: E402
picture_use._save = lambda: None
picture_use._data = {"since": 1, "files": {"/media/a.webp": {"n": 3, "first": 1, "last": 2}}}
picture_use.record("/media/a.webp")
picture_use.record("/media/a.webp")
picture_use.record("/media/c.mp4")
picture_use.record("/admin.css")
today = time.strftime("%Y-%m-%d")
d = picture_use.daily()
assert d == {"since": 1, "files": {"/media/a.webp": 5, "/media/c.mp4": 1},
             "days": {today: {"/media/a.webp": 2, "/media/c.mp4": 1}},
             "hours": {today: {str(time.localtime().tm_hour): {"/media/a.webp": 2, "/media/c.mp4": 1}}}}, d
d["days"][today]["/media/a.webp"] = 99
d["hours"][today][str(time.localtime().tm_hour)]["/media/a.webp"] = 99
assert picture_use.daily()["days"][today]["/media/a.webp"] == 2
assert picture_use.daily()["hours"][today][str(time.localtime().tm_hour)]["/media/a.webp"] == 2
# A damaged or older file never stops the count or the report, and old days are let go.
picture_use._data = None
picture_use._read = lambda: {"since": "soon", "files": {"/media/a.webp": 5, "/media/b.webp": {"n": 2, "first": 1, "last": 1}}, "days": [1], "hours": {"2026-01-01": [1]}}
assert picture_use.daily() == {"since": None, "files": {"/media/b.webp": 2}, "days": {}, "hours": {}}, picture_use.daily()
picture_use.record("/media/b.webp")
assert picture_use.daily()["days"] == {today: {"/media/b.webp": 1}} and picture_use.daily()["files"]["/media/b.webp"] == 3
picture_use._data = {"since": 1, "files": {}, "days": {"2026-01-%02d" % n: {"/media/a.webp": 1, "bad": "x"} for n in range(1, 29)}}
picture_use._data["days"].update({"2026-02-%02d" % n: {"/media/a.webp": 1} for n in range(1, 29)})
picture_use._data["days"].update({"2026-03-%02d" % n: [] for n in range(1, 20)})
picture_use._data["hours"] = {day: {"9": {"/media/a.webp": 1, "bad": "x"}, "10": []} for day in picture_use._data["days"]}
picture_use.record("/media/a.webp")
kept = picture_use.daily()["days"]
assert len(kept) <= picture_use.KEEP_DAYS and today in kept and "2026-01-01" not in kept, sorted(kept)[:3]
assert all(isinstance(n, int) for urls in kept.values() for n in urls.values())
hours = picture_use.daily()["hours"]
assert len(hours) <= picture_use.KEEP_DAYS and today in hours and "2026-01-01" not in hours, sorted(hours)[:3]
assert hours["2026-02-01"] == {"9": {"/media/a.webp": 1}}, hours["2026-02-01"]
print("picture use tests passed")
