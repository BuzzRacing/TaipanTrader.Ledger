"""Queue the Captain's Manual's pictures of the Comprador, Lau Siu-wah, on the live game (the Pi): the four
faces the Market lessons need, each as a house picture and a family-friendly twin.

    portrait  the lesson opens        happy  a good choice
    sly       a risky choice          angry  a bad choice

House pictures use the art bible's first tier (sultry, clothed) and are filed NSFW, so family-friendly
screens never get them. Family pictures use her fully dressed look and are filed NOT NSFW. All are tagged
"manual". Look at them in Admin > Media Library before keeping them: delete or re-mark any family picture
that is not fully modest. The game's other screens draw on the same library, so kept pictures show there too.

Run on BIGBOX (the Pi trusts its Admin requests): Queue_Manual_Pictures.bat
    python tools/queue_manual_pictures.py [--count 2] [--only nsfw|clean] [--server URL] [--dry]
"""
import argparse
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import persona_prompts_v2 as pp  # noqa: E402
from queue_persona_pairs import cast_prompts  # noqa: E402

WHO = "comprador"
# role -> her expression
FACES = [
    ("portrait", "a shrewd welcoming half-smile, abacus in hand, looking straight at the viewer as a lesson begins"),
    ("happy", "a broad delighted smile, eyes bright, snapping the last abacus bead across as a deal comes good"),
    ("sly", "one eyebrow raised and a doubtful sideways look, abacus beads held still between her fingers"),
    ("angry", "narrowed eyes and a tight mouth, one hand slapped flat on the counting table, plainly scolding a bad deal"),
]
# the Media Library calls the two versions nsfw and clean; the prompt builder calls the house tier sultry
VERSIONS = [("nsfw", "sultry"), ("clean", "clean")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=2)
    ap.add_argument("--only", choices=["nsfw", "clean"], default="")
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--dry", action="store_true", help="print the prompts, queue nothing")
    a = ap.parse_args()
    server = a.server.rstrip("/")
    count = max(1, min(8, a.count))
    prompts, _names = cast_prompts(server)
    saved = prompts.get(WHO) or ""
    if len(saved) < 20:
        print("The Comprador has no portrait prompt; nothing queued.")
        return 1
    ok = total = 0
    for role, mood in FACES:
        for version, tier in VERSIONS:
            if a.only and version != a.only:
                continue
            prompt = pp.build(WHO, tier, mood, saved=saved)
            job = {"kind": "persona", "subject": WHO, "roles": [role], "prompt": prompt[:6000], "aspect": "3:4",
                   "count": count, "nsfw": "yes" if version == "nsfw" else "no",
                   "tags": "manual, " + role + (", clean" if version == "clean" else "")}
            total += 1
            if a.dry:
                print("\n== {} {} x{}\n{}".format(role, version, count, prompt))
                ok += 1
                continue
            req = urllib.request.Request(server + "/api/admin/media/generate", data=json.dumps(job).encode("utf-8"),
                                         headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    res = json.loads(r.read().decode("utf-8"))
            except Exception as e:                  # the Pi is off, or Admin asked for a password
                res = {"ok": False, "error": str(e)}
            print("{:9} {:5} x{}  {}".format(role, version, count,
                                             res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
            ok += bool(res.get("ok"))
    print()
    print("{} of {} jobs ({} pictures) {}.".format(ok, total, total * count,
                                                   "shown" if a.dry else "queued. Watch them in Admin > Media Library (jobs)"))
    return 0 if ok == total and total else 1


if __name__ == "__main__":
    sys.exit(main())
