"""Queue NSFW + clean PAIRS of 10-second looping weather clips of Tilly Marsh, the Gazette Crier (7 Dec 2026).

Made from her own regional weather pictures (tools/queue_weather_regions.py): for each sea and weather, the newest
NSFW picture and the newest clean picture tagged "weather-<kind>" and "region-<sea>" go to the live game, which asks
the farm (Wan 2.2 on BIGBOX) for a clip from each, same movement and same seeds, for Compare in the Media Library.

Each weather has its own movement, written for what Wan does well: her body, hair and the bell move; the wind and
rain are described as steady, one-direction forces; nothing flies across the frame; the camera never moves. The
movement says nothing about clothes, so the same words serve the nude and the dressed picture.

The clips keep the picture's role ("weather") and get the tags "weather, weather-<kind>, region-<sea>,
motion-weather-<kind>" (", clean" is added to the clean one by the server).

Usage (run on BIGBOX; the Pi trusts its Admin requests):
    python tools/queue_weather_videos.py                         every sea x every weather, 1 take each
    python tools/queue_weather_videos.py --kinds typhoon --regions china --count 2
    python tools/queue_weather_videos.py --dry                   show pictures and movements, queue nothing
Options:
    --kinds    calm, fair, squalls, typhoon (comma-separated; default all four)
    --regions  north, china, south, bengal (comma-separated; default all four)
    --count    takes per version, 1-4 (default 1)
    --only     nsfw or clean (default both)
    --server   default http://192.168.1.69:8765 (http://127.0.0.1:8765 for the dev server)
    --dry      print what would be queued
"""
import argparse
import json
import sys
import urllib.request

WHO = "crier"
REGIONS = ("north", "china", "south", "bengal")
STEADY = ", steady locked-off camera, smooth natural motion, her face and body stay the same throughout"
MOTIONS = {
    "calm": "She stands in still, blazing heat, slowly fanning her face with one hand, then lifts her hair off her "
            "neck and lets it fall, a lazy contented smile, chest rising with slow breaths, the sea behind her flat "
            "and glittering, a faint heat shimmer" + STEADY,
    "fair": "A bright steady breeze blows from one side, lifting her hair and streaming it out sideways; she shades "
            "her eyes with one hand and looks out to sea, then turns to the camera and rings the brass handbell "
            "once with a grin, small waves sparkling behind her" + STEADY,
    "squalls": "A hard wind and rain drive in from one side; she leans into it with her shoulders hunched, hair "
               "whipping across her face, rain streaking past and running down her skin, she squints, laughs and "
               "pushes the wet hair back with one hand, grey waves breaking behind her" + STEADY,
    "typhoon": "A roaring typhoon wind blows steadily from one side; she braces her feet and leans hard into it, "
               "one arm raised to shield her eyes, her soaked hair streaming straight out behind her, heavy rain "
               "sheeting past, huge dark waves heaving behind her, she shouts a warning toward the camera" + STEADY,
}


def call(server, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(server + path, data=data, method="GET" if body is None else "POST",
                                 headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def words(it):
    return {w for t in (it.get("tags") or []) for w in str(t).replace(",", " ").split()}


def is_clean(it):
    return not it.get("nsfw") or "clean" in words(it)


def newest(items):
    return sorted(items, key=lambda i: str(i.get("added") or ""))[-1] if items else None


def pick(items, kind, sea):
    mine = [i for i in items if i.get("kind") == "persona" and i.get("subject") == WHO and i.get("type") == "image"
            and i.get("enabled", True) and not i.get("missing") and "weather" in (i.get("roles") or [])
            and {"weather-" + kind, "region-" + sea} <= words(i)]
    return newest([i for i in mine if not is_clean(i)]), newest([i for i in mine if is_clean(i)])


def listed(text, allowed, what):
    got = [x.strip() for x in text.split(",") if x.strip()]
    bad = [x for x in got if x not in allowed]
    if bad:
        sys.exit("Unknown {}: {} (use {})".format(what, ", ".join(bad), ", ".join(allowed)))
    return got


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kinds", default=",".join(MOTIONS))
    ap.add_argument("--regions", default=",".join(REGIONS))
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--only", choices=("nsfw", "clean"), default="")
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    server = a.server.rstrip("/")
    kinds = listed(a.kinds, tuple(MOTIONS), "weather")
    seas = listed(a.regions, REGIONS, "sea")
    count = max(1, min(4, a.count))
    try:
        items = call(server, "/api/admin/media/library").get("items") or []
    except Exception as e:
        sys.exit("Could not read the Media Library at {} ({}). Is the game running there?".format(server, e))
    queued, missing = 0, []
    for kind in kinds:
        print("\n=== {} ===\nMovement: {}".format(kind.upper(), MOTIONS[kind]))
        for sea in seas:
            n_pic, c_pic = pick(items, kind, sea)
            if a.only == "nsfw":
                c_pic = None
            if a.only == "clean":
                n_pic = None
            print("  {:<7} NSFW  from {}\n          clean from {}".format(
                sea, n_pic["url"] if n_pic else "(none)", c_pic["url"] if c_pic else "(none)"))
            if not n_pic and not c_pic:
                missing.append("{} {}".format(sea, kind))
                continue
            body = {"nsfw_id": n_pic["id"], "clean_id": c_pic["id"]} if n_pic and c_pic else {"id": (n_pic or c_pic)["id"]}
            body.update(motion=MOTIONS[kind], count=count,
                        tags="weather, weather-{0}, region-{1}, motion-weather-{0}".format(kind, sea))
            if a.dry:
                continue
            try:
                res = call(server, "/api/admin/media/video", body)
            except Exception as e:
                print("          not queued:", e)
                continue
            print("          " + (res.get("msg") if res.get("ok") else "not queued: " + str(res.get("error"))))
            if res.get("ok"):
                queued += count * (2 if "nsfw_id" in body else 1)
    if missing:
        print("\nNo weather pictures for: {} (run Queue_Weather_Regions.bat for those first).".format(", ".join(missing)))
    print("\n(dry run: nothing queued)" if a.dry else
          "\n{} clip(s) queued. Watch them in Admin > Media Library (jobs); each takes a while on the farm.".format(queued))


if __name__ == "__main__":
    main()
