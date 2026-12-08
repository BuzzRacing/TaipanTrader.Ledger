"""Freeze the Harbor Activity figures for the design mock-up in design/stats-operator-preview.

    python tools/harbor_snapshot.py                 this PC's journals
    python tools/harbor_snapshot.py D:/SeaTrader_PiBackup/2026-12-08_0839      a copy of the Pi

Writes snapshot.js (the feed's answer, house and family wording), theme.css and fonts.css beside the
mock-up, so it opens without a game server. Nothing in the game reads these files.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import config  # noqa: E402
import engine  # noqa: E402
import fonts  # noqa: E402
import harbor_activity  # noqa: E402
import journal  # noqa: E402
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


def main():
    source = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ROOT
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
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "snapshot.js"), "w", encoding="utf-8") as out:
        out.write("window.HARBOR_SNAPSHOT = " + json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")) + ";\n")
    with open(os.path.join(OUT, "theme.css"), "w", encoding="utf-8") as out:
        out.write(config.theme_css(engine.CFG))
    with open(os.path.join(OUT, "fonts.css"), "w", encoding="utf-8") as out:
        out.write(config.fonts_css(engine.CFG, fonts.local_css()).replace('url("/fonts/', 'url("../../web/fonts/'))
    print("Source: {}".format(source))
    print("{} journals, {} with play, {} voyages listed, {} brief trials, {} days".format(
        house["journalCount"], house["games"], len(house["voyages"]), house["trials"], len(house["days"])))


if __name__ == "__main__":
    main()
