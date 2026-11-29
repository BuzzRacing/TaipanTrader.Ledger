"""Queue the pictures for the Mayor's Commission Notification (27 Nov 2026) on the live game (the Pi): each of the ten
port mayors asking for the Captain's help. Per mayor: ONE clean picture and TWO flirtatious ones for adult screens.
10 mayors x 3 = 30 pictures, one job each, filed into Media Library > Ports > (port) with the role "mayor_ask"
("Mayor asking for help"), which only the Notification shows. Every one of the 30 also carries the Media Library
tag "Mayor Help Please", so the set can be found as a single search in the gallery.

  clean     the earnest appeal    fully and modestly clothed, hands clasped over the sealed commission
  glamour 1 the appeal            leaning across her desk, sliding the commission toward the viewer, shoulders bare
  glamour 2 the persuasion        perched on the desk in her evening gown, beckoning the viewer closer

The two glamour pictures are sultry and clothed: no nudity. They are filed NSFW "yes", so family-friendly screens only
ever receive the clean one, which is tagged "clean" (adult screens leave it out, as on the other Mayor screens).

Each prompt starts from that port's own prompt in queue_mayor_pictures.py, so every woman keeps her own age, face,
hair and costume.

The Pi must already run the code that knows "mayor_ask" (Deploy_To_Pi.bat), or it drops the role.
Run from BIGBOX (the Pi trusts its Admin requests): Queue_Mayor_Commission_Pictures.bat, or
    python tools/queue_mayor_commission_pictures.py [--server URL] [--only nsfw|clean] [--port manila] [--dry]
      --dry    print the prompts, queue nothing
"""
import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from queue_mayor_promotion_pairs import PROMPTS, clean_style, follow_cards, pieces  # noqa: E402

SCENE = ("in her private harbour-office parlour by lamplight, a sealed commission with a red wax seal in her hand, "
         "asking the viewer for help with an urgent job")
FRAME = ", her head and her body down to her hips inside the frame with room around them"

CLEAN = ("both hands holding the commission close to her heart, an earnest hopeful expression and a warm direct gaze, "
         "her {hair}, a dignified high-necked formal gown in the colours of her usual dress with her shoulders and chest "
         "fully covered and her gold mayor's chain of office worn over it")
GLAMOUR = [
    ("the appeal",
     "leaning forward over the heavy teak desk and sliding the commission toward the camera, an imploring look through "
     "her lashes and a half smile, her {hair}, wearing {garb}, both shoulders bare, her gold mayor's "
     "chain of office, warm candlelight"),
    ("the persuasion",
     "perched on the edge of the teak desk in a fitted silk evening gown in the colours of her usual dress, one finger "
     "beckoning the viewer closer and the commission held against her hip, a playful knowing smile and unbroken eye "
     "contact, her {hair}, her gold mayor's chain of office, a decanter and two glasses beside her"),
]


def style(tail):
    """The era and light of the port's own style tail, without its erotic words."""
    return tail.split("sensual private-release erotic glamour, ", 1)[-1].lstrip(", ").rstrip(", ")


def prompt(port, doing, clean):
    who, hair, garb, tail = pieces(port)
    ending = clean_style(tail) if clean else "tasteful glamour portrait, clothed, no nudity, " + style(tail)
    return "{}, {}, {}{}, {}".format(who, SCENE, doing.format(hair=hair, garb=garb), FRAME, ending)[:6000]


def jobs(only="", port_only=""):
    out = []
    for port in PROMPTS:
        if port_only and port != port_only:
            continue
        base = {"kind": "port", "subject": port, "roles": ["mayor_ask"], "aspect": "3:4", "count": 1}
        if only != "nsfw":
            out.append((port, "clean", dict(base, prompt=prompt(port, CLEAN, True), nsfw="no",
                                            tags="mayor-set commission-ask, Mayor Help Please, clean")))
        if only != "clean":
            for i, (name, doing) in enumerate(GLAMOUR):
                out.append((port, "glamour {} {}".format(i + 1, name), dict(
                    base, prompt=prompt(port, doing, False), nsfw="yes",
                    tags="mayor-set commission-ask ask-glamour-{}, Mayor Help Please".format(i + 1))))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--only", choices=["nsfw", "clean"], default="")
    ap.add_argument("--port", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.port and a.port not in PROMPTS:
        ap.error("unknown port '{}'; choose from {}".format(a.port, ", ".join(PROMPTS)))
    server = a.server.rstrip("/")
    follow_cards(server)
    ok = total = 0
    for port, label, job in jobs(a.only, a.port):
        total += 1
        if a.dry:
            print("{:10} {:26} {}\n    {}\n".format(port, label, "NSFW" if job["nsfw"] == "yes" else "clean", job["prompt"]))
            ok += 1
            continue
        req = urllib.request.Request(server + "/api/admin/media/generate", data=json.dumps(job).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                res = json.loads(r.read().decode("utf-8"))
        except Exception as e:                      # the Pi is off, or Admin asked for a password
            res = {"ok": False, "error": str(e)}
        print("{:10} {:26} {}".format(port, label, res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
        ok += bool(res.get("ok"))
    print()
    print("{} of {} {}. Watch them in Admin > Media Library (jobs).".format(
        ok, total, "prompts printed" if a.dry else "jobs queued"))
    return 0 if ok == total and total else 1


if __name__ == "__main__":
    sys.exit(main())
