"""Freeze the Harbor Activity figures for the design mock-up in design/stats-operator-preview.

    python tools/harbor_snapshot.py                 this PC's journals
    python tools/harbor_snapshot.py D:/SeaTrader_PiBackup/2026-12-08_0839      a copy of the Pi
    python tools/harbor_snapshot.py <folder> --look-from http://crimson.ledger   and the Pi's Look & Style

Writes snapshot.js (the feed's answer, house and family wording), theme.css and fonts.css beside the
mock-up, so it opens without a game server. Nothing in the game reads these files.
"""

import json
import os
import random
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import config  # noqa: E402
import engine  # noqa: E402
import fonts  # noqa: E402
import harbor_activity  # noqa: E402
import journal  # noqa: E402
import media  # noqa: E402
import usage  # noqa: E402

OUT = os.path.join(ROOT, "design", "stats-operator-preview")


def _history_rows(path):
    rows = []
    with open(path, encoding="utf-8") as lines:
        for raw in lines:
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            if isinstance(row, list) and len(row) == 7:
                rows.append(row)
    return rows


def _look(site):
    """The theme and font sheets, from this PC's settings or as a running game serves them."""
    if not site:
        return config.theme_css(engine.CFG), config.fonts_css(engine.CFG, fonts.local_css())
    sheets = []
    for name in ("theme.css", "fonts.css"):
        with urllib.request.urlopen("{}/{}".format(site.rstrip("/"), name), timeout=15) as answer:
            sheets.append(answer.read().decode("utf-8"))
    return sheets


def _sample_views(days):
    """Made-up counts of pictures and clips shown, in the shape the feed will send once the game records them:
    media {id: {u, t, title, kind, subject}} and, per day, mv {id: times shown}. Uses this PC's library,
    family-safe items only. The game keeps no such record yet, so the mock-up says the counts are a sample."""
    dice = random.Random(1860)
    items = [it for it in media.load(engine.CFG)["items"]
             if not it["nsfw"] and it["kind"] in ("persona", "port", "scene", "ship") and it["subject"]
             and os.path.isfile(os.path.join(ROOT, "web", it["url"].lstrip("/")))]
    dice.shuffle(items)
    items = items[:60]
    library = {}
    for place, it in enumerate(items):
        clip = it["type"] == "video" or place % 4 == 0
        library[it["id"]] = {"u": it["url"], "t": "video" if clip else "image", "title": it["title"] or it["subject"],
                             "kind": it["kind"], "subject": it["subject"], "pull": dice.random() ** 3}
    for day in days:
        day["mv"] = {}
        for key, entry in library.items():
            seen = int(day["a"] * entry["pull"] * (.12 if entry["t"] == "video" else .3) * dice.uniform(.6, 1.4))
            if seen:
                day["mv"][key] = seen
    for entry in library.values():
        del entry["pull"]
    return library


def main():
    args = sys.argv[1:]
    site = args.pop(args.index("--look-from") + 1) if "--look-from" in args else ""
    args = [arg for arg in args if arg != "--look-from"]
    source = os.path.abspath(args[0]) if args else ROOT
    games = os.path.join(source, "journal", "games")
    history = os.path.join(source, "config", "banks", "usage_history.jsonl")
    if not os.path.isdir(games):
        sys.exit("No journals at {}".format(games))
    journal.GAMES = games
    if os.path.isfile(history):
        rows = _history_rows(history)
    else:
        print("No dialogue history at {}: the Voices figures will be empty.".format(history))
        rows = []
    usage.history = lambda: rows

    house = harbor_activity.report(None, cfg=engine.CFG)
    family = harbor_activity.report(None, cfg=engine.CFG, family=True)
    snapshot = dict(house, sayFamily=family["say"], source=source.replace("\\", "/"))
    snapshot["media"] = _sample_views(snapshot["days"])
    snapshot["mediaSample"] = True
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "snapshot.js"), "w", encoding="utf-8") as out:
        out.write("window.HARBOR_SNAPSHOT = " + json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")) + ";\n")
    theme, faces = _look(site)
    with open(os.path.join(OUT, "theme.css"), "w", encoding="utf-8") as out:
        out.write(theme)
    with open(os.path.join(OUT, "fonts.css"), "w", encoding="utf-8") as out:
        out.write(faces.replace('url("/fonts/', 'url("../../web/fonts/'))
    print("Source: {}".format(source))
    print("Look & Style: {}".format(site or "this PC"))
    print("{} journals, {} with play, {} voyages listed, {} brief trials, {} days".format(
        house["journalCount"], house["games"], len(house["voyages"]), house["trials"], len(house["days"])))


if __name__ == "__main__":
    main()
