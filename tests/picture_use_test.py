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
print("picture use tests passed")
