"""Picture use counter (25 Nov 2026).

Counts how many times each picture or clip is fetched from the server, so the
question "which picture has been used the most?" has an answer.

  record(path)   called by server.py for every GET of an image or clip
  looking(ref)   True when an Admin page or Harbor Activity (/stats) asked for it: that is you looking, not the game showing it
  daily()        every count, and the counts by calendar day, for Harbor Activity (harbor_activity.py)
  report(n)      the busiest pictures, most used first, with what the Media Library knows of each;
                 unseen=True adds the library items never fetched (n = 0)
  python picture_use.py [N]    prints the report (reads journal/picture_use.json)

Counts live in journal/picture_use.json: {"since": <epoch>, "files": {url: {"n": count, "first": t, "last": t}}}.
Since 8 Dec 2026 the file also holds "days": {"YYYY-MM-DD": {url: count}}, the same fetches by the server's day, for the
last 60 days, and "hours": {"YYYY-MM-DD": {"0".."23": {url: count}}}, the same again by the hour, kept as long.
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
KEEP_DAYS = 60           # day counts kept; Harbor Activity's ranges need 28, and the file is rewritten on every save
# The pages (and their stylesheets, for background pictures) whose fetches are not counted. A browser names the
# asking page in the Referer header.
LOOKING = re.compile(r"^/(admin|pictures|stats|harbor-activity\.css|theatre-stage\.html|([\w-]+-)?admin\.css)$")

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


def _read():
    with open(FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _count(n):
    return isinstance(n, int) and not isinstance(n, bool) and n > 0


def _load():
    """The counts, with anything a damaged or hand-edited file got wrong left out so no caller has to check."""
    global _data
    if _data is None:
        try:
            raw = _read()
            if not isinstance(raw.get("files"), dict):
                raise ValueError("bad file")
            since = raw.get("since")
            days = raw.get("days")
            hours = raw.get("hours")
            _data = {"since": since if _count(since) else None,
                     "files": {url: {"n": e["n"], "first": e.get("first", 0), "last": e.get("last", 0)}
                               for url, e in raw["files"].items() if isinstance(e, dict) and _count(e.get("n"))},
                     "days": days if isinstance(days, dict) else {},
                     "hours": hours if isinstance(hours, dict) else {}}
        except Exception:
            _data = {"since": int(time.time()), "files": {}, "days": {}, "hours": {}}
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
            days = d.get("days")
            if not isinstance(days, dict):
                days = d["days"] = {}
            hours = d.get("hours")
            if not isinstance(hours, dict):
                hours = d["hours"] = {}
            local = time.localtime(now)
            today = time.strftime("%Y-%m-%d", local)
            day = days.get(today)
            if not isinstance(day, dict):
                day = days[today] = {}
                for old in sorted(days)[:-KEEP_DAYS]:
                    del days[old]
                for old in [old for old in hours if old not in days]:
                    del hours[old]
            seen = day.get(path)
            day[path] = seen + 1 if _count(seen) else 1
            by_hour = hours.get(today)
            if not isinstance(by_hour, dict):
                by_hour = hours[today] = {}
            hour = by_hour.get(str(local.tm_hour))
            if not isinstance(hour, dict):
                hour = by_hour[str(local.tm_hour)] = {}
            seen = hour.get(path)
            hour[path] = seen + 1 if _count(seen) else 1
            _dirty += 1
            if _dirty >= SAVE_EVERY or time.time() - _saved_at > SAVE_SECONDS:
                _save()
    except Exception:
        pass


def flush():
    with _lock:
        if _data is not None and _dirty:
            _save()


def daily():
    """{"since": epoch, "files": {url: count}, "days": {"YYYY-MM-DD": {url: count}},
    "hours": {"YYYY-MM-DD": {"0".."23": {url: count}}}}, a copy safe to change."""
    with _lock:
        d = _load()
        days = d.get("days")
        hours = d.get("hours")
        since = d.get("since")
        return {"since": since if _count(since) else None,
                "files": {url: e["n"] for url, e in d["files"].items() if isinstance(e, dict) and _count(e.get("n"))},
                "days": {day: {url: n for url, n in urls.items() if _count(n)}
                         for day, urls in (days.items() if isinstance(days, dict) else ()) if isinstance(urls, dict)},
                "hours": {day: {hour: {url: n for url, n in urls.items() if _count(n)}
                                for hour, urls in by_hour.items() if isinstance(urls, dict)}
                          for day, by_hour in (hours.items() if isinstance(hours, dict) else ()) if isinstance(by_hour, dict)}}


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
