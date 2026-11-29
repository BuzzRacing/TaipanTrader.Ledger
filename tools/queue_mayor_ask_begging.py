"""Queue one extra "Mayor asking for help" picture for each of the ten port mayors (28 Nov 2026): the two glamour
pictures queue_mayor_commission_pictures.py already made have her composed, leaning across the desk or perched on
its edge. This one is past composed: she has climbed up onto the desk itself, swept the ledgers aside, and is on
her knees begging outright, both hands pressed together as if in prayer.

10 mayors x 1 = 10 pictures, one job each, filed into Media Library > Ports > (port) with the role "mayor_ask"
(the Mayor's Commission Notification's picture; only that screen shows it), joining the clean and two glamour
pictures already in that role's pool rather than replacing them. Filed NSFW "yes" (sultry and clothed, no
nudity, same as the other two glamour pictures), so family-friendly screens never see it, only the clean one.
Each prompt starts from that port's own prompt in queue_mayor_pictures.py, so every woman keeps her own age,
face, hair and costume.

Run from BIGBOX (the Pi trusts its Admin requests): Queue_Mayor_Ask_Begging.bat, or
    python tools/queue_mayor_ask_begging.py [--server URL] [--port manila] [--dry]
      --dry    print the prompts, queue nothing
"""
import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from queue_mayor_commission_pictures import PROMPTS, SCENE, FRAME, follow_cards, style, pieces  # noqa: E402

BEG = ("up on the heavy teak desk itself, having swept her ledgers and papers aside to kneel there amid the "
       "scattered pages, both hands pressed together in front of her chest as if in prayer, leaning in and "
       "begging the viewer outright for his help, an utterly desperate, imploring look and her lips parted "
       "around a plea, her {hair}, wearing {garb} dishevelled and slipping loose from the scramble, both "
       "shoulders bare, her gold mayor's chain of office swinging loose, the sealed commission dropped and "
       "forgotten among the papers beneath her knees, warm lamplight catching the desperation on her face")


def prompt(port):
    who, hair, garb, tail = pieces(port)
    ending = "tasteful glamour portrait, clothed, no nudity, " + style(tail)
    return "{}, {}, {}{}, {}".format(who, SCENE, BEG.format(hair=hair, garb=garb), FRAME, ending)[:6000]


def jobs(port_only=""):
    out = []
    for port in PROMPTS:
        if port_only and port != port_only:
            continue
        out.append((port, {"kind": "port", "subject": port, "roles": ["mayor_ask"], "prompt": prompt(port),
                           "aspect": "3:4", "count": 1, "nsfw": "yes",
                           "tags": "mayor-set commission-ask ask-glamour-begging, Mayor Help Please"}))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--port", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.port and a.port not in PROMPTS:
        ap.error("unknown port '{}'; choose from {}".format(a.port, ", ".join(PROMPTS)))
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
