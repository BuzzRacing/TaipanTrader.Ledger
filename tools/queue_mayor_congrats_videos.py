"""Queue the Mayor Congratulations clips (7 Dec 2026) on the live game (the Pi): for each of the ten port mayors,
FIVE 15-second, 24 fps looping clips, one per level of the Captain's promotion, each a bigger celebration than the
last. Every clip is made on the farm with the game's MiniMax H3 video default (24 fps; the script refuses to queue
if the game is on the Wan chain, whose clips are 16 fps and a fixed length), from one of her own library pictures,
preferably the one filed for that
rank, so the clip lands under the same Mayor role and shows on that rank's certificate.

  level 1  Trader, Merchant                      pleased gasp and applause
  level 2  Senior Merchant, Merchant Prince      a toast with a glass of Madeira
  level 3  Taipan                                a twirling dance on the spot
  level 4  Tai-Pan of the China Seas, M. Lord    showers the Captain in silver coin and red confetti
  level 5  Hong Master                           fireworks, a leap of joy, runs to embrace the viewer

NSFW clips start from her NSFW pictures and file NSFW; clean clips start from her clean pictures, use a movement
with no undressing in it, and are tagged "clean". Run NSFW first and clean later with --only.
Where several fallback pictures fit, the promotion-story steps are matched to the levels (gasp, confession, swoon,
topless, surrender) so the five clips also get bolder in the NSFW set. A picture is used once per mayor where possible.

Run from BIGBOX (the Pi trusts its Admin requests): Queue_Mayor_Congratulations_Videos.bat, or
    python tools/queue_mayor_congrats_videos.py --only nsfw|clean [--port manila] [--level 3] [--server URL] [--dry]
"""
import argparse
import json
import sys
import urllib.request

PORTS = ["hongkong", "shanghai", "foochow", "nagasaki", "manila", "saigon", "bangkok", "singapore", "batavia",
         "calcutta"]
SECONDS = 15
FPS = 24
STEADY = ", then eases back to where she began, steady camera, smooth natural motion"

# (name, ranks, source roles in order of preference, words that mark the matching promotion-story step,
#  NSFW movement, clean movement)
LEVELS = [
    ("applause", "trader merchant", ["mayor_trader", "mayor_merchant", "mayor_congrats"], "gasps",
     "She gasps with delight and claps her hands together, rising onto her toes, her shoulders giving a playful "
     "shimmy, her bare skin glowing in the candlelight, a slow sultry smile and a wink at the camera" + STEADY,
     "She gasps with delight and claps her hands together, rising onto her toes, her gown staying in place, a warm "
     "proud smile and a wink at the camera" + STEADY),
    ("toast", "senior-merchant merchant-prince", ["mayor_merchant_prince", "mayor_senior_merchant", "mayor_congrats"],
     "confesses",
     "She raises a crystal glass of Madeira toward the camera in a toast, takes a slow sip, laughs with her head "
     "tilted back and her hips swaying, then looks over her bare shoulder at the camera with a teasing smile" + STEADY,
     "She raises a crystal glass of Madeira toward the camera in a toast, takes a slow sip and laughs with her head "
     "tilted back, then smiles warmly at the camera, her gown staying in place" + STEADY),
    ("dance", "taipan", ["mayor_taipan", "mayor_congrats"], "swoons",
     "She dances a slow delighted twirl on the spot with her arms raised above her head, hips rolling, silk and loose "
     "hair swirling around her bare skin, laughing, and comes back round to face the camera with a breathless smile "
     "and blows a kiss" + STEADY,
     "She dances a slow delighted twirl on the spot with her arms raised above her head, her gown and hair swirling "
     "around her, laughing, and comes back round to face the camera with a breathless smile and blows a kiss" + STEADY),
    ("coin shower", "tai-pan-china-seas merchant-lord",
     ["mayor_tai_pan_china_seas", "mayor_merchant_lord", "mayor_congrats"], "topless",
     "She flings both arms wide and showers handfuls of glittering silver coins and red firecracker paper over the "
     "camera, laughing with abandon and bouncing on her heels, her chest heaving with excitement, coins tumbling and "
     "glinting through the air" + STEADY,
     "She flings both arms wide and showers handfuls of glittering silver coins and red firecracker paper over the "
     "camera, laughing with abandon and bouncing on her heels, coins tumbling and glinting through the air, her gown "
     "staying in place" + STEADY),
    ("fireworks", "hong-master", ["mayor_hong_master", "mayor_congrats"], "completely naked",
     "Golden fireworks burst behind her as she throws her head back in ecstatic triumph, arms flung skyward, spins "
     "once with her hair flying loose, leaps for joy with her bare body bouncing, then rushes toward the camera with "
     "her arms open wide as if to embrace the viewer" + STEADY,
     "Golden fireworks burst behind her as she throws her head back in ecstatic triumph, arms flung skyward, spins "
     "once with her hair flying loose and leaps for joy, then rushes toward the camera with her arms open wide as if "
     "to embrace the viewer, her gown staying in place" + STEADY),
]


def call(server, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(server + path, data=data, method="GET" if body is None else "POST",
                                 headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def is_clean(it):
    return not it.get("nsfw") or "clean" in (it.get("tags") or [])


def pick(pics, roles, step_words, used):
    """Her picture for one level: the first source role that has one, the matching promotion-story step first,
    a picture not yet used for this mayor next, newest last."""
    for role in roles:
        mine = [i for i in pics if role in (i.get("roles") or [])]
        if mine:
            return sorted(mine, key=lambda i: (step_words in (i.get("prompt") or ""), i["id"] not in used,
                                               str(i.get("added") or "")))[-1]
    return None


def jobs(items, nsfw, port_only="", level_only=0):
    out = []
    for port in PORTS:
        if port_only and port != port_only:
            continue
        pics = [i for i in items if i.get("kind") == "port" and i.get("subject") == port and i.get("type") == "image"
                and i.get("enabled", True) and not i.get("missing") and is_clean(i) != nsfw]
        used = set()
        for n, (name, ranks, roles, step_words, n_motion, c_motion) in enumerate(LEVELS, 1):
            if level_only and n != level_only:
                continue
            pic = pick(pics, roles, step_words, used)
            if pic:
                used.add(pic["id"])
            tags = "mayor-set, mayor-celebration, celebrate-level-{}, {}".format(n, ranks.replace(" ", ", "))
            if not nsfw:
                tags += ", clean"
            out.append((port, n, name, pic, {"motion": n_motion if nsfw else c_motion, "count": 1, "tags": tags,
                                              "seconds": SECONDS}))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=("nsfw", "clean"), required=True)
    ap.add_argument("--port", default="")
    ap.add_argument("--level", type=int, default=0, choices=range(0, 6))
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    server = a.server.rstrip("/")
    if a.port and a.port not in PORTS:
        sys.exit("Unknown port {}. Ports: {}".format(a.port, ", ".join(PORTS)))
    try:
        items = call(server, "/api/admin/media/library").get("items") or []
    except Exception as e:
        sys.exit("Could not read the Media Library at {} ({}). Is the game running there?".format(server, e))
    try:
        engine = (call(server, "/api/admin/bench/state").get("game_default") or {}).get("engine")
    except Exception as e:
        sys.exit("Could not read the game's video default at {} ({}).".format(server, e))
    if engine != "h3":
        sys.exit("The game makes its clips with the Wan chain (16 fps, fixed length), not {} s at {} fps. In Admin > "
                 "Video Test Bench, make a MiniMax H3 render the game's default, then run this again.".format(SECONDS, FPS))
    nsfw = a.only == "nsfw"
    print("Mayor Congratulations clips, {} set, {} s at {} fps (MiniMax H3)\n".format(
        "NSFW" if nsfw else "clean", SECONDS, FPS))
    queued = missing = failed = 0
    for port, n, name, pic, body in jobs(items, nsfw, a.port, a.level):
        label = "{:10} level {} {:12}".format(port, n, name)
        if not pic:
            print(label, "SKIPPED: no {} Mayor picture for this port yet".format("NSFW" if nsfw else "clean"))
            missing += 1
            continue
        role = next((r for r in pic.get("roles") or [] if r.startswith("mayor_")), "?")
        if a.dry:
            print(label, "from", pic["url"], "({})".format(role), "\n    " + body["motion"] + "\n")
            continue
        body["id"] = pic["id"]
        try:
            res = call(server, "/api/admin/media/video", body)
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        if res.get("ok"):
            queued += 1
            print(label, "queued from", pic["url"], "({})".format(role))
        else:
            failed += 1
            print(label, "FAILED:", res.get("error"))
    if a.dry:
        print("(dry run: nothing queued)")
    else:
        print("\n{} clip(s) queued, {} failed, {} skipped. Watch them in Admin > Media Library (jobs); each takes a "
              "while on the farm.".format(queued, failed, missing))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
