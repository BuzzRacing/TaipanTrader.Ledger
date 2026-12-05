"""Picture use counter (25 Nov 2026).

Counts how many times each picture or clip is fetched from the server, so the
question "which picture has been used the most?" has an answer.

  record(path)   called by server.py for every GET of an image or clip
  looking(ref)   True when an Admin page asked for it: that is you looking, not the game showing it
  report(n)      the busiest pictures, most used first, with what the Media Library knows of each;
                 unseen=True adds the library items never fetched (n = 0)
  python picture_use.py [N]    prints the report (reads journal/picture_use.json)

Counts live in journal/picture_use.json: {"since": <epoch>, "files": {url: {"n": count, "first": t, "last": t}}}.
Each request is one fetch. A browser that revalidates a cached picture still asks the server, so it still
counts; a browser that reuses a picture with no request at all does not. Treat the numbers as a ranking.
"""
import json
import os
import re
import sys
import threading
import time
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(ROOT, "journal", "picture_use.json")
VIDEO_EXT = {".mp4", ".webm"}
EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"} | VIDEO_EXT
PREFIXES = ("/media/", "/uploads/", "/assets/")
SAVE_EVERY = 20          # fetches between saves
SAVE_SECONDS = 60        # or this long since the last save
# The pages (and their stylesheets, for background pictures) whose fetches are not counted. A browser names the
# asking page in the Referer header.
LOOKING = re.compile(r"^/(admin|pictures|theatre-stage\.html|([\w-]+-)?admin\.css)$")

_lock = threading.Lock()
_data = None
_dirty = 0
_saved_at = 0.0


def counts_path(path):
    """True when this request is for a picture or clip we count."""
    return path.startswith(PREFIXES) and os.path.splitext(path)[1].lower() in EXT


def looking(referer):
    try:
        return bool(LOOKING.match(urlparse(referer or "").path))
    except ValueError:
        return False


def _load():
    global _data
    if _data is None:
        try:
            with open(FILE, "r", encoding="utf-8") as f:
                _data = json.load(f)
            if not isinstance(_data.get("files"), dict):
                raise ValueError("bad file")
        except Exception:
            _data = {"since": int(time.time()), "files": {}}
    return _data


def _save():
    global _dirty, _saved_at
    try:
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        tmp = FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_data, f)
        os.replace(tmp, FILE)
    except OSError:
        return                       # counting must never break the game
    _dirty = 0
    _saved_at = time.time()


def record(path):
    """Add one to this picture's count. Safe to call from any thread; never raises."""
    global _dirty
    try:
        if not counts_path(path):
            return
        now = int(time.time())
        with _lock:
            d = _load()
            e = d["files"].setdefault(path, {"n": 0, "first": now, "last": now})
            e["n"] += 1
            e["last"] = now
            _dirty += 1
            if _dirty >= SAVE_EVERY or time.time() - _saved_at > SAVE_SECONDS:
                _save()
    except Exception:
        pass


def flush():
    with _lock:
        if _data is not None and _dirty:
            _save()


def _library():
    """{url: item} from the Media Library, for titles, subjects and roles."""
    try:
        with open(os.path.join(ROOT, "config", "media.json"), "r", encoding="utf-8") as f:
            items = json.load(f).get("items", [])
        return {i.get("url"): i for i in items if i.get("url")}
    except Exception:
        return {}


def report(n=20, unseen=False):
    """The n most-fetched pictures and clips (n <= 0: all of them):
    [{url, n, first, last, type, id, added, poster, title, kind, subject, roles, tags, nsfw, enabled, reviewed}].
    id is the Media Library item ("" when the file is not in the library); poster is the picture a clip was made from.
    unseen adds, after the counted ones, every library item with no fetches (n, first and last all 0);
    total and distinct still describe the counted files only."""
    with _lock:
        d = _load()
        rows = sorted(d["files"].items(), key=lambda kv: -kv[1]["n"])
        since = d.get("since")
        total = sum(e["n"] for e in d["files"].values())
        distinct = len(d["files"])
    if int(n) > 0:
        rows = rows[:int(n)]
    lib = _library()
    if unseen:
        counted = {url for url, _ in rows}
        rows += [(url, {"n": 0, "first": 0, "last": 0}) for url in lib if url not in counted and counts_path(url)]
    by_id = {i.get("id"): i for i in lib.values()}
    out = []
    for url, e in rows:
        it = lib.get(url, {})
        video = os.path.splitext(url)[1].lower() in VIDEO_EXT
        out.append({"url": url, "n": e["n"], "first": e["first"], "last": e["last"],
                    "type": "video" if video else "image", "id": it.get("id", ""), "added": it.get("added", ""),
                    "poster": by_id.get(it.get("from_item"), {}).get("url", "") if video else "",
                    "title": it.get("title", ""), "kind": it.get("kind", ""), "subject": it.get("subject", ""),
                    "roles": it.get("roles", []), "tags": it.get("tags", []), "nsfw": bool(it.get("nsfw")),
                    "enabled": bool(it.get("enabled", True)), "reviewed": bool(it.get("reviewed", True))})
    return {"since": since, "total": total, "distinct": distinct, "top": out}


def main(argv):
    n = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else 20
    r = report(n)
    if not r["total"]:
        print("No pictures counted yet. The counter starts when the server runs the new code.")
        return
    print("Counting since {}: {} fetches, {} different pictures".format(
        time.strftime("%d %b %Y %H:%M", time.localtime(r["since"])), r["total"], r["distinct"]))
    for i, row in enumerate(r["top"], 1):
        label = row["title"] or "{} / {}".format(row["kind"], row["subject"]) if (row["title"] or row["kind"]) else ""
        print("{:>3}. {:>6}  {}  {}{}".format(i, row["n"], row["url"], label, "  [NSFW]" if row["nsfw"] else ""))


if __name__ == "__main__":
    main(sys.argv)
