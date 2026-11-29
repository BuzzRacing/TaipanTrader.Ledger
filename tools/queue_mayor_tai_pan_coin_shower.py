"""Queue one Tai-Pan of the China Seas picture for each of the ten port mayors (28 Nov 2026) that plays
differently from the standing ceremony queue_mayor_rank_pictures.py already made: not a posed portrait but a
caught-in-motion celebration, she has flung open a chest of silver dollars and is laughing as she showers the
viewer in coin and firecracker paper to crown him Tai-Pan.

10 mayors x 1 = 10 pictures, one job each, filed into Media Library > Ports > (port) as role
"mayor_tai_pan_china_seas" (the Promotion Story's picture for that rank), so it joins the standing picture in the
pool the Story rotates through rather than replacing it. Each prompt starts from that port's own congratulations
prompt in queue_mayor_pictures.py, so every woman keeps her own age, face, hair and costume.

Run from BIGBOX (the Pi trusts its Admin requests): Queue_Mayor_Tai_Pan_Coin_Shower.bat, or
    python tools/queue_mayor_tai_pan_coin_shower.py [--server URL] [--port manila] [--dry]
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

SCENE = (", flinging open a lacquered chest of silver dollars in the crimson-and-gold audience hall of her town "
         "hall and laughing with delight as she crowns the viewer Tai-Pan of the China Seas, a rank far above any "
         "Taipan: ")
DOING = ("a shower of gold coins and scarlet firecracker paper caught mid-air around her, one hand still "
         "scattering coins straight toward the camera, the other raising a carved jade seal of office high and "
         "glinting, her head thrown back in a bright, unguarded, triumphant laugh, {hair}, her {garb} swirling "
         "with the motion, crimson lacquer pillars and heavy antique gold embroidery catching the light, the "
         "harbour's own fireworks bursting through the tall windows behind her where the viewer's own ships ride "
         "at dusk, kinetic cinematic motion-blur on the falling coins, joyous, surprising, the grandest party her "
         "hall has ever thrown")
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
    return "{}{}{}{}".format(who, SCENE, DOING.format(hair="her hair " + hair, garb=garb), tail)[:6000]


def jobs(port_only=""):
    out = []
    for port in PROMPTS:
        if port_only and port != port_only:
            continue
        out.append((port, {"kind": "port", "subject": port, "roles": ["mayor_tai_pan_china_seas"],
                           "prompt": prompt(port), "aspect": "3:4", "count": 1, "nsfw": "auto",
                           "tags": "mayor-set rank-portrait tai_pan_china_seas coin-shower"}))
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
