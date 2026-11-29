"""Queue one epic Hong Master picture for each of the ten port mayors (28 Nov 2026): overwhelmed with gratitude,
down on both knees before the Captain, arms and face raised to the heavens in praise of his ascension to Hong
Master, the highest rank in all the China Seas. This is the capstone of the rank ladder, so it plays bigger than
the standing "mayor_hong_master" picture queue_mayor_rank_pictures.py already made: the same terrace-at-night
setting and finery, but her pose turned from honouring him to worshipping him.

10 mayors x 1 = 10 pictures, one job each, filed into Media Library > Ports > (port) as role "mayor_hong_master"
(the Promotion Story's picture for that rank), so it joins the standing picture in the pool the Story rotates
through rather than replacing it. Each prompt starts from that port's own congratulations prompt in
queue_mayor_pictures.py, so every woman keeps her own age, face, hair and costume.

Run from BIGBOX (the Pi trusts its Admin requests): Queue_Mayor_Hong_Master_Kneeling.bat, or
    python tools/queue_mayor_hong_master_kneeling.py [--server URL] [--port manila] [--dry]
      --dry    print the prompts, queue nothing
"""
import argparse
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from queue_mayor_pictures import PROMPTS, follow_cards  # noqa: E402  (each port's mayor, as the Media Library writes her)

OLD_SETTING = ", standing in her harbour-office parlour and congratulating the viewer on a hard-won promotion: "
LOOK = re.compile(r"direct eye contact, (.*?), worn open at the throat")
STYLE_AT = ", sensual private-release"

SCENE = (", falling to her knees on the great terrace of her town hall at night, the whole harbour lit for the "
         "occasion, utterly overcome with gratitude at the Captain's ascension to Hong Master, the highest rank "
         "in all the China Seas: down on both knees before the camera, her head tilted back and both arms raised "
         "high toward the night sky as if praising the heavens themselves for sending him, ")
DOING = ("tears of joy streaming down a face lit with overwhelmed, reverent devotion, her lips parted in a "
         "wordless prayer of thanks, {garb} falling open at her knees, a jewelled civic chain blazing on her bare "
         "décolletage, a gilded commission left open on a lacquer table beside her, hundreds of red lanterns and "
         "golden fireworks bursting over the bay behind her, the single grandest, most awe-struck moment of her "
         "life, epic, operatic scale")
TAIL_FALLBACK = ", sensual private-release erotic glamour, romanticized cinematic historical realism, China Seas 1860, no text"


def pieces(port):
    congrats = PROMPTS[port]["mayor_congrats"]
    who = congrats.split(OLD_SETTING, 1)[0]                       # her age, face, build and who she is
    look = LOOK.search(congrats).group(1)                          # her hair and her costume
    hair, _, garb = look.partition(", a ")
    garb = ("a " + garb) if garb else look
    at = congrats.find(STYLE_AT)
    tail = congrats[at:] if at > 0 else TAIL_FALLBACK
    return who, hair, garb, tail


def prompt(port):
    who, hair, garb, tail = pieces(port)
    return "{}{}her {}, {}{}".format(who, SCENE, hair, DOING.format(garb="her " + garb), tail)[:6000]


def jobs(port_only=""):
    out = []
    for port in PROMPTS:
        if port_only and port != port_only:
            continue
        out.append((port, {"kind": "port", "subject": port, "roles": ["mayor_hong_master"], "prompt": prompt(port),
                           "aspect": "3:4", "count": 1, "nsfw": "auto",
                           "tags": "mayor-set rank-portrait hong_master kneeling-gratitude"}))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--port", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    server = a.server.rstrip("/")
    follow_cards(server)
    ok = total = 0
    for port, job in jobs(a.port):
        total += 1
        if a.dry:
            print("{:10} {}\n".format(port, job["prompt"]))
            ok += 1
            continue
        req = urllib.request.Request(server + "/api/admin/media/generate", data=json.dumps(job).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                res = json.loads(r.read().decode("utf-8"))
        except Exception as e:                      # the Pi is off, or Admin asked for a password
            res = {"ok": False, "error": str(e)}
        print("{:10} {}".format(port, res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
        ok += bool(res.get("ok"))
    print()
    print("{} of {} {}. Watch them in Admin > Media Library (jobs).".format(
        ok, total, "prompts printed" if a.dry else "jobs queued"))
    return 0 if ok == total and total else 1


if __name__ == "__main__":
    sys.exit(main())
