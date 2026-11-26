"""Queue a fresh set of portraits for the whole Taipan Trader cast, fully dressed and family-friendly.

Each character is painted from the portrait prompt on their own Cast & Voices card on the server (Admin > Voices >
Cast & Voices), so an edit made there is what gets painted, and every character's look matches who they are now
(sixteen of the cast are men). Filed to Media Library > Personas > (name) with the "portrait" role, 3:4, tagged
"fresh-portrait". They join the pictures already there; pick favourites and set primary in the Media Library.
Nothing is replaced or deleted.

Every prompt is checked twice before anything is queued: tools/theme_guard.py (no modern wording) and an adult-word
check (Taipan Trader is clean only). If either finds a problem, nothing is queued.

Run from BIGBOX (the Taipan Trader server trusts its Admin requests): Queue_Persona_Portraits.bat, or
    python tools/queue_persona_portraits.py [server] [count] [only] [--dry]
      server  default http://taipantrader.ledger (use http://127.0.0.1:8775 for the copy on this PC)
      count   portraits per character, 1-8 (default 3)
      only    one character key (e.g. bosun), or "men", "women", "core" (the main cast, no officers, wardens or
              legend characters), "officers", "wardens" or "legends"
      --dry   print the prompts and queue nothing
"""
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import theme_guard  # noqa: E402
import cast  # noqa: E402

ARGS = [a for a in sys.argv[1:] if a != "--dry"]
DRY = "--dry" in sys.argv[1:]
SERVER = (ARGS[0] if len(ARGS) > 0 else "http://taipantrader.ledger").rstrip("/")
try:
    COUNT = max(1, min(8, int(ARGS[1]))) if len(ARGS) > 1 else 3
except ValueError:
    COUNT = 3
ONLY = ARGS[2].lower() if len(ARGS) > 2 else ""
HEADERS = {"Content-Type": "application/json", "X-SeaTrader": "admin"}
ADULT = re.compile(r"\b(nude|nudity|naked|topless|bare[- ]breast\w*|breasts?|cleavage|buttocks|genital\w*|erotic\w*|"
                   r"sensual\w*|seduct\w*|voluptu\w*|lingerie|boudoir|corset\w*|kink\w*|sultry|nsfw)\b", re.I)


def characters():
    """{key: card} from the server's own settings, so Cast & Voices edits are what gets painted."""
    req = urllib.request.Request(SERVER + "/api/admin/all", headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return (json.loads(r.read().decode("utf-8")).get("config") or {}).get("characters") or {}


def wanted(key):
    if not ONLY:
        return True
    groups = {
        "men": key in cast.MEN,
        "women": key not in cast.MEN,
        "officers": key.startswith("officer_"),
        "wardens": key.startswith("warden_"),
        "legends": key.startswith(("legend_", "teller_")),
        "core": not key.startswith(("officer_", "warden_", "legend_", "teller_")),
    }
    return groups.get(ONLY, key == ONLY)


def main():
    try:
        cards = characters()
    except Exception as e:                          # the server is off, or Admin asked for a password
        print("Could not read the cast from {}: {}".format(SERVER, e))
        print("Run this on BIGBOX, with the Taipan Trader server running.")
        return 1
    jobs, skipped = [], []
    for key, card in cards.items():
        if not wanted(key):
            continue
        prompt = " ".join(str(card.get("portrait_prompt") or "").split())
        if len(prompt) < 40:
            skipped.append("{} ({}): no portrait prompt on the Cast card".format(card.get("name") or key, key))
            continue
        jobs.append((key, card.get("name") or key, prompt))
    if not jobs:
        print("Nobody to paint for '{}'. Use a character key, or men, women, core, officers, wardens, legends.".format(ONLY))
        return 1
    adult = [(key, sorted(set(m.lower() for m in ADULT.findall(p)))) for key, _n, p in jobs if ADULT.search(p)]
    for key, words in adult:
        print("NOT CLEAN: {} has {} in its portrait prompt".format(key, ", ".join(words)))
    if adult or theme_guard.report((key, p) for key, _n, p in jobs):
        print("Nothing was queued. Fix the wording on the Cast card(s) above and run this again.")
        return 1
    print("Checks passed: {} prompt(s), clean and in period.".format(len(jobs)))
    for line in skipped:
        print("skipped: " + line)
    if DRY:
        for key, name, prompt in jobs:
            print("\n== {} ({}){} x{}\n{}".format(name, key, ", man" if key in cast.MEN else "", COUNT, prompt))
        return 0

    ok = total = 0
    for key, name, prompt in jobs:
        job = {"kind": "persona", "subject": key, "roles": ["portrait"], "prompt": prompt, "aspect": "3:4",
               "count": COUNT, "nsfw": "no", "tags": "fresh-portrait"}
        req = urllib.request.Request(SERVER + "/api/admin/media/generate", data=json.dumps(job).encode("utf-8"),
                                     headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                res = json.loads(r.read().decode("utf-8"))
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        print("{:34} x{}  {}".format(name[:34], COUNT, res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
        total += COUNT
        ok += COUNT if res.get("ok") else 0
    print()
    print("{} of {} portraits queued. Watch them in Admin > Media Library (jobs).".format(ok, total))
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())
