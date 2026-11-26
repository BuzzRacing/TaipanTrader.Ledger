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
      --profile  also make each character's first new portrait their profile picture on Admin > Cast & Voices,
                 as soon as it is painted (Make_Cast_Profile_Pictures.bat). The window stays open and waits for the
                 farm; closing it early is safe, and running it again with "missing" paints only who still has none.
              "missing" (with --profile) means only characters with no profile picture yet; one who already has a
              fresh portrait from an earlier run gets that one instead of a new painting
"""
import json
import os
import time
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import theme_guard  # noqa: E402
import cast  # noqa: E402

ARGS = [a for a in sys.argv[1:] if a not in ("--dry", "--profile")]
DRY = "--dry" in sys.argv[1:]
PROFILE = "--profile" in sys.argv[1:]
SERVER = (ARGS[0] if len(ARGS) > 0 else "http://taipantrader.ledger").rstrip("/")
try:
    COUNT = max(1, min(8, int(ARGS[1]))) if len(ARGS) > 1 else (1 if PROFILE else 3)
except ValueError:
    COUNT = 1 if PROFILE else 3
ONLY = ARGS[2].lower() if len(ARGS) > 2 else ""
HEADERS = {"Content-Type": "application/json", "X-SeaTrader": "admin"}
ADULT = re.compile(r"\b(nude|nudity|naked|topless|bare[- ]breast\w*|breasts?|cleavage|buttocks|genital\w*|erotic\w*|"
                   r"sensual\w*|seduct\w*|voluptu\w*|lingerie|boudoir|corset\w*|kink\w*|sultry|nsfw)\b", re.I)


def characters():
    """{key: card} from the server's own settings, so Cast & Voices edits are what gets painted."""
    req = urllib.request.Request(SERVER + "/api/admin/all", headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return (json.loads(r.read().decode("utf-8")).get("config") or {}).get("characters") or {}


def wanted(key, card=None):
    if not ONLY or ONLY == "all":
        return True
    if ONLY == "missing":
        return not (card or {}).get("portrait")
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
        if not wanted(key, card):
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

    if PROFILE and ONLY == "missing":
        jobs = use_painted(jobs)
        if not jobs:
            return 0

    ok = total = 0
    queued = []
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
        if res.get("ok") and res.get("job"):
            queued.append((res["job"], key, name))
    print()
    print("{} of {} portraits queued. Watch them in Admin > Media Library (jobs).".format(ok, total))
    if PROFILE and queued:
        return set_profiles(queued)
    return 0 if ok == total else 1


def post(what, body):
    req = urllib.request.Request(SERVER + "/api/admin/" + what, data=json.dumps(body).encode("utf-8"), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def use_painted(jobs):
    """A character who already has a fresh portrait from an earlier run (the window was closed before it was set)
    gets that one as their profile picture instead of a new painting. Returns the jobs still to paint."""
    try:
        req = urllib.request.Request(SERVER + "/api/admin/media/library", headers=HEADERS)
        with urllib.request.urlopen(req, timeout=60) as r:
            items = json.loads(r.read().decode("utf-8")).get("items") or []
    except Exception as e:
        print("Could not read the Media Library ({}); painting everyone.".format(e))
        return jobs
    ready = {}
    for it in sorted(items, key=lambda i: str(i.get("added"))):
        if (it.get("kind") == "persona" and it.get("type") == "image" and "fresh-portrait" in (it.get("tags") or [])
                and it.get("enabled") and not it.get("nsfw") and not it.get("missing")):
            ready.setdefault(it.get("subject"), it["id"])
    left = []
    for key, name, prompt in jobs:
        if key not in ready:
            left.append((key, name, prompt))
            continue
        try:
            res = post("media/profile", {"ids": [ready[key]]})
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        if res.get("ok"):
            print("{:34} profile picture set from the portrait already painted".format(name[:34]))
        else:
            print("{:34} could not use the painted portrait ({}); painting a new one".format(name[:34], res.get("error")))
            left.append((key, name, prompt))
    if not left:
        print("Everyone has a profile picture now. Nothing to paint.")
    return left


def set_profiles(queued):
    """Wait for each job and make its first picture that character's profile picture (Admin > Cast & Voices)."""
    print()
    print("Waiting for the farm. Each portrait becomes its character's profile picture as soon as it is painted.")
    print("This can take a while; leave the window open (closing it is safe, see the top of this script).")
    waiting = {jid: (key, name) for jid, key, name in queued}
    done = failed = 0
    while waiting:
        try:
            req = urllib.request.Request(SERVER + "/api/admin/media/jobs", headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                jobs = {j["id"]: j for j in json.loads(r.read().decode("utf-8")).get("jobs") or []}
        except Exception as e:
            print("  (could not ask the server about the jobs: {}; trying again)".format(e))
            time.sleep(30)
            continue
        for jid, (key, name) in list(waiting.items()):
            job = jobs.get(jid)
            if job is None:
                del waiting[jid]
                failed += 1
                print("  {:34} the job is gone from the queue; run again with 'missing'".format(name[:34]))
                continue
            if job.get("items"):
                try:
                    res = post("media/profile", {"ids": [job["items"][0]]})
                except Exception as e:
                    res = {"ok": False, "error": str(e)}
                del waiting[jid]
                if res.get("ok"):
                    done += 1
                    print("  {:34} profile picture set ({} of {})".format(name[:34], done, len(queued)))
                else:
                    failed += 1
                    print("  {:34} FAILED to set: {}".format(name[:34], res.get("error")))
            elif job.get("status") not in ("waiting", "running", "cancelling"):
                del waiting[jid]
                failed += 1
                print("  {:34} not painted: {}".format(name[:34], job.get("error") or job.get("status")))
        if waiting:
            time.sleep(20)
    print()
    print("{} profile picture(s) set{}.".format(done, ", {} not done".format(failed) if failed else ""))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
