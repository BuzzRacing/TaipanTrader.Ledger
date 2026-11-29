"""The Captain's Manual follows Family-friendly, whether one screen chose it (Options) or the whole table
is rated that way (Admin): wording, cargo names, pictures and the spoken clip, through the real routes.

Run from the project folder:  python tests/manual_family_test.py
"""
import json
import os
import shutil
import sys
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import config  # noqa: E402
import engine  # noqa: E402
import journal  # noqa: E402
import manual_text  # noqa: E402
import media  # noqa: E402
import server  # noqa: E402
import strings  # noqa: E402
import voice  # noqa: E402

TMP = tempfile.mkdtemp(prefix="manual-family-")
server.SAVES, server.SAVE_FILE = TMP, os.path.join(TMP, "game.json")
journal.DIR, journal.GAMES = TMP, os.path.join(TMP, "games")
media.LIB_FILE, media.MEDIA_DIR = os.path.join(TMP, "media.json"), os.path.join(TMP, "media")
media._cache.update(mtime=None, lib=None)

KEY = "man.test.cargo"      # a spoken line that names a cargo in both wordings
failed = []
said = {}                   # clip id -> the words it would read


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  " + str(detail)))
    if not ok:
        failed.append(name)


def register(params, who="", key=""):
    cid = voice.clip_id(params)
    said[cid] = json.dumps(params)
    return cid


def words(url):
    return said.get(url.rsplit("/", 1)[-1][:-4], "")


def table(rating):
    cfg = config.defaults()
    cfg["content"]["rating"] = rating
    cfg["rules"]["forbidden"] = {"enabled": True}
    line = "Nobody weighs {} like I do.".format(GOOD["name"])
    strings.EN[KEY] = line
    strings.FAMILY[KEY] = "Weigh the {} with care.".format(GOOD["name"])
    engine.configure(cfg, strings.resolve(cfg, config.load_lang("en")))
    voice.PLAN.configure(cfg, engine.TEXT)


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=10) as r:
        return json.loads(r.read())


GOODS = config.defaults()["goods"]
BANNED = config.defaults()
engine.configure(BANNED)
# a cargo with a different family name that some port forbids, so it shows in the Manual's table
CARGO = next(k for k, g in GOODS.items() if g.get("family_name") and g["family_name"] != g["name"]
             and any(k in gone for gone in engine.FORBIDDEN.values()))
GOOD = GOODS[CARGO]
NAME, CLEAN = GOOD["name"], GOOD["family_name"]

manual_text.SPEAKER[KEY] = "comprador"
voice.register = register
voice.PLAN.ready = lambda: True

table("historical")
game = engine.Game(seed=5)
token = game.join("Ann", "Bonny Traders")
server.HUB = server.Hub(game, "http://x")
httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
BASE = "http://127.0.0.1:{}".format(httpd.server_address[1])
threading.Thread(target=httpd.serve_forever, daemon=True).start()


def names(book):
    return [g for row in book["forbidden"] + book["tiers"] for g in row["goods"]]


def spoken(family):
    r = get("/api/manual/say?token={}&key={}{}".format(token, KEY, "&family=1" if family else ""))
    return r.get("item") or {}


try:
    book = get("/api/manual?token=" + token)
    check("house screen: house cargo names", NAME in names(book) and CLEAN not in names(book), names(book))
    item = spoken(False)
    check("house screen: house line", "Nobody weighs " + NAME in words(item.get("u", "")), item)
    check("house screen: clean twin offered", CLEAN in words(item.get("f", "")), item)

    book = get("/api/manual?family=1&token=" + token)
    check("family screen: clean cargo names", CLEAN in names(book) and NAME not in names(book), names(book))
    item = spoken(True)
    heard = words(item.get("u", ""))
    check("family screen: clean wording, clean cargo name", "Weigh the " + CLEAN in heard, heard)
    check("family screen: only one clip, and it is the clean one", "f" not in item and NAME not in heard, item)
    info = get("/api/info?family=1")
    check("family screen: page wording is clean", info["data"]["text"][KEY].startswith("Weigh the"), info["data"]["text"][KEY])
    check("family screen: pictures filtered", info["media"]["family"] is True, info["media"].get("family"))
    check("table untouched by a family screen", engine.GOODS[CARGO]["name"] == NAME)
    guest = get("/api/manual?token=")
    check("anyone can open the book", guest["ok"] and not guest["seated"] and not guest["name"] and guest["chapters"], guest)
    refused = get("/api/manual/say?token=&key=" + KEY)
    check("voices still need a seat", refused.get("ok") is False and refused.get("seat") is True, refused)

    table("family")                      # the rating changes while the Manual is open
    for q, label in (("", "family table"), ("&family=1", "family table, family screen")):
        book = get("/api/manual?token=" + token + q)
        check(label + ": clean cargo names", CLEAN in names(book) and NAME not in names(book), names(book))
        item = spoken(bool(q))
        heard = words(item.get("u", ""))
        check(label + ": clean clip", "Weigh the " + CLEAN in heard and NAME not in heard and "f" not in item, (item, heard))
    info = get("/api/info")
    check("family table: pictures filtered", info["media"]["family"] is True, info["media"].get("family"))

    table("historical")
    book = get("/api/manual?token=" + token)
    check("back to the house rating", NAME in names(book), names(book))

    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "manual.js"), encoding="utf-8") as f:
        js = f.read()
    check("the page never unmutes the device", "setMuted" not in js)
    check("persona pictures use the shared fallback", "Media.fallback(" in js)
    check("the page watches for a rating change", 'EventSource("/events")' in js and "seatrader_family" in js)
finally:
    httpd.shutdown()
    shutil.rmtree(TMP, ignore_errors=True)

print("\n%d failed" % len(failed) if failed else "\nall passed")
sys.exit(1 if failed else 0)
