"""Queue the Officer Mood clips (7 Dec 2026) on the live game (the Pi): the ten port customs officers, the
bookmaker and the bookkeeper are the most-seen faces in the game and almost all of their views are still
pictures. For each of them, one 10-second looping clip per mood (portrait, idle, happy, angry, sly), made from
her own picture filed under that mood, so the clip lands under the same persona and mood and plays where that
picture plays (personas play a clip 80% of the time when one exists).

Clips are made on the farm with the game's MiniMax H3 video default; the script refuses to queue if the game is
on the Wan chain. NSFW clips start from her NSFW pictures and file NSFW; clean clips start from her clean
pictures, use a movement with no undressing in it, and are tagged "clean". Run them one set at a time:

    Queue_Officer_Mood_Videos_NSFW.bat     (--only nsfw)
    Queue_Officer_Mood_Videos_Clean.bat    (--only clean, optional)

or  python tools/queue_officer_mood_videos.py --only nsfw|clean [--who officer_manila] [--mood angry]
                                              [--server URL] [--dry]

A picture already used for another of her moods in this run, or that already has a clip made from it, is used
last, so a rerun makes new clips from other pictures.
"""
import argparse
import json
import sys
import urllib.request

PORTS = ["hongkong", "shanghai", "foochow", "nagasaki", "manila", "saigon", "bangkok", "singapore", "batavia",
         "calcutta"]
WHO = ["officer_" + p for p in PORTS] + ["bookmaker", "bookkeeper"]
SECONDS = 10
STEADY = ", then eases back to where she began, steady camera, smooth natural motion"

# What each one has in her hands: (thing she works with, the act that finishes the job)
PROPS = {"bookmaker": ("her betting book", "chalks new odds on the slate beside her"),
         "bookkeeper": ("her leather ledger", "signs the ledger with a flourish of her quill")}
OFFICER = ("the customs ledger", "brings her brass stamp down on the papers with a thump")

# mood: (NSFW movement, clean movement). {thing} and {finish} come from PROPS.
MOODS = {
    "portrait": (
        "She shifts her weight onto one hip and smooths her open jacket over her bare curves, rolls her shoulders "
        "back, then lifts her eyes to the camera with a slow knowing half-smile",
        "She shifts her weight onto one hip and straightens her jacket and cuffs, rolls her shoulders back, then lifts "
        "her eyes to the camera with a slow knowing half-smile, her clothing staying in place"),
    "idle": (
        "She leafs idly through {thing}, taps a finger against her lips, stretches languidly with her back arching "
        "and her bare skin catching the light, then glances up at the camera through her lashes",
        "She leafs idly through {thing}, taps a finger against her lips, stretches with a small yawn, then glances "
        "up at the camera through her lashes, her clothing staying in place"),
    "happy": (
        "She laughs with delight, {finish}, gives a playful shimmy of her shoulders that sets her bare chest "
        "bouncing, and beams at the camera with a wink",
        "She laughs with delight, {finish}, gives a playful shimmy of her shoulders and beams at the camera with a "
        "wink, her clothing staying in place"),
    "angry": (
        "She narrows her eyes, snaps {thing} shut, plants a hand on her bare hip and leans toward the camera, "
        "jabbing a finger at the viewer with a furious scolding glare, her chest heaving",
        "She narrows her eyes, snaps {thing} shut, plants a hand on her hip and leans toward the camera, jabbing a "
        "finger at the viewer with a furious scolding glare, her clothing staying in place"),
    "sly": (
        "A slow sly smile spreads across her face; she leans in close to the camera, lets her jacket slip off one "
        "bare shoulder, raises a finger to her lips as if sharing a naughty secret and arches one eyebrow",
        "A slow sly smile spreads across her face; she leans in close to the camera, raises a finger to her lips as "
        "if sharing a secret and arches one eyebrow, her clothing staying in place"),
}


def call(server, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(server + path, data=data, method="GET" if body is None else "POST",
                                 headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def is_clean(it):
    return not it.get("nsfw") or "clean" in (it.get("tags") or [])


def motion_for(who, mood, nsfw):
    thing, finish = PROPS.get(who, OFFICER)
    return MOODS[mood][0 if nsfw else 1].format(thing=thing, finish=finish) + STEADY


def jobs(items, nsfw, who_only="", mood_only=""):
    clipped = {i.get("from_item") for i in items if i.get("type") == "video"}
    out = []
    for who in WHO:
        if who_only and who != who_only:
            continue
        pics = [i for i in items if i.get("kind") == "persona" and i.get("subject") == who and i.get("type") == "image"
                and i.get("enabled", True) and not i.get("missing") and is_clean(i) != nsfw]
        used = set()
        for mood in MOODS:
            if mood_only and mood != mood_only:
                continue
            mine = [i for i in pics if mood in (i.get("roles") or [])]
            pic = sorted(mine, key=lambda i: (i["id"] not in used, i["id"] not in clipped,
                                              str(i.get("added") or "")))[-1] if mine else None
            if pic:
                used.add(pic["id"])
            tags = "officer-moods, mood-{}".format(mood) + ("" if nsfw else ", clean")
            out.append((who, mood, pic, {"motion": motion_for(who, mood, nsfw), "count": 1, "tags": tags,
                                         "seconds": SECONDS}))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=("nsfw", "clean"), required=True)
    ap.add_argument("--who", default="", help="one of: " + ", ".join(WHO))
    ap.add_argument("--mood", default="", choices=[""] + list(MOODS))
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    server = a.server.rstrip("/")
    if a.who and a.who not in WHO:
        sys.exit("Unknown persona {}. Choose from: {}".format(a.who, ", ".join(WHO)))
    try:
        items = call(server, "/api/admin/media/library").get("items") or []
    except Exception as e:
        sys.exit("Could not read the Media Library at {} ({}). Is the game running there?".format(server, e))
    try:
        engine = (call(server, "/api/admin/bench/state").get("game_default") or {}).get("engine")
    except Exception as e:
        sys.exit("Could not read the game's video default at {} ({}).".format(server, e))
    if engine != "h3":
        sys.exit("The game makes its clips with the Wan chain, not MiniMax H3. In Admin > Video Test Bench, make a "
                 "MiniMax H3 render the game's default, then run this again.")
    nsfw = a.only == "nsfw"
    print("Officer Mood clips, {} set, {} s loops (MiniMax H3)\n".format("NSFW" if nsfw else "clean", SECONDS))
    queued = missing = failed = 0
    for who, mood, pic, body in jobs(items, nsfw, a.who, a.mood):
        label = "{:18} {:9}".format(who, mood)
        if not pic:
            print(label, "SKIPPED: no {} '{}' picture for her yet".format("NSFW" if nsfw else "clean", mood))
            missing += 1
            continue
        if a.dry:
            print(label, "from", pic["url"], "\n    " + body["motion"] + "\n")
            continue
        body["id"] = pic["id"]
        try:
            res = call(server, "/api/admin/media/video", body)
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        if res.get("ok"):
            queued += 1
            print(label, "queued from", pic["url"])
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
