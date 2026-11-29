"""Queue one Merchant Lord picture for each of the ten port mayors (28 Nov 2026) that plays differently from the
standing ceremony queue_mayor_rank_pictures.py already made: the news has simply flattened her. She has swooned
backward onto a luohan ta (罗汉榻, a low carved rosewood daybed) in her reception hall, one hand pressed to her
brow, catching her breath - not hurt, just theatrically, deliciously overcome and worn out with disbelief that
the viewer is now a Merchant Lord.

10 mayors x 1 = 10 pictures, one job each, filed into Media Library > Ports > (port) as role "mayor_merchant_lord"
(the Promotion Story's picture for that rank), so it joins the standing picture in the pool the Story rotates
through rather than replacing it. Each prompt starts from that port's own congratulations prompt in
queue_mayor_pictures.py, so every woman keeps her own age, face, hair and costume.

Run from BIGBOX (the Pi trusts its Admin requests): Queue_Mayor_Merchant_Lord_Swoon.bat, or
    python tools/queue_mayor_merchant_lord_swoon.py [--server URL] [--port manila] [--dry]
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

SCENE = (", the news has simply flattened her: in the grand lantern-lit reception hall where she meant to greet "
         "the viewer as a Merchant Lord, a lord of the China Seas trade, she has swooned clean backward onto a "
         "luohan ta, a low carved rosewood daybed strewn with silk bolster cushions, overcome - not hurt, just "
         "deliciously, theatrically worn out with disbelief: ")
DOING = ("draped across the daybed with one arm flung back over its lattice armrest and the other hand pressed "
         "weakly to her own brow, her head tipped back against the cushions, chest rising and falling as she "
         "catches her breath, eyes half-closed in blissful exhaustion rather than distress, a helpless, "
         "astonished half-smile, {hair} come loose and spilling over the bolster, her {garb} rumpled and "
         "slipping from the fall, the heavy ceremonial gold chain of office hanging slack from her limp "
         "fingers, warm lantern light pooling over her, tall carved windows behind her framing the viewer's own "
         "fleet riding at anchor under the evening stars, a hand-fan dropped to the floor beside the daybed, "
         "surprising, swooning, utterly spent")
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
    return "{}{}{}{}".format(who, SCENE, DOING.format(hair=hair, garb=garb), tail)[:6000]


def jobs(port_only=""):
    out = []
    for port in PROMPTS:
        if port_only and port != port_only:
            continue
        out.append((port, {"kind": "port", "subject": port, "roles": ["mayor_merchant_lord"],
                           "prompt": prompt(port), "aspect": "3:4", "count": 1, "nsfw": "auto",
                           "tags": "mayor-set rank-portrait merchant_lord luohan-swoon"}))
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
