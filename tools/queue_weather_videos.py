"""Queue 10-second looping weather clips of Tommy Marsh, the Gazette's weather reporter (Taipan Trader version of
Crimson Ledger's tool, 7 Dec 2026). Family-friendly only.

Made from his own regional weather pictures (Queue_Weather_Regions.bat): for each sea and weather, the newest clean
picture tagged "weather-<kind>" and "region-<sea>" goes to the game, which asks the farm for a clip from it. The
weather glass plays these clips instead of stills wherever a sea has one.

Each weather has its own movement, written for what the video model does well: his body, hair and the bell move;
wind and rain are steady, one-direction forces; nothing flies across the frame; the camera never moves.
The clips keep the picture's role ("weather") and get the tags "weather, weather-<kind>, region-<sea>,
motion-weather-<kind>". New clips wait for their tick in Admin > Media Library before the game shows them.

Usage:
    python tools/queue_weather_videos.py                         every sea x every weather, 1 take each
    python tools/queue_weather_videos.py --kinds typhoon --regions china --count 2
    python tools/queue_weather_videos.py --dry                   show pictures and movements, queue nothing
Options:
    --kinds    calm, fair, squalls, typhoon (comma-separated; default all four)
    --regions  north, china, south, bengal (comma-separated; default all four)
    --count    takes per picture, 1-4 (default 1)
    --server   default http://taipantrader.ledger (http://127.0.0.1:8775 for the copy on this PC)
    --dry      print what would be queued
"""
import argparse
import json
import sys
import urllib.request

WHO = "crier"
REGIONS = ("north", "china", "south", "bengal")
STEADY = ", steady locked-off camera, smooth natural motion, his face and body stay the same throughout"
MOTIONS = {
    "calm": "He stands in still, blazing heat, slowly fanning his face with his hat, then wipes his brow with the "
            "back of his hand, a lazy contented smile, chest rising with slow breaths, the sea behind him flat and "
            "glittering, a faint heat shimmer" + STEADY,
    "fair": "A bright steady breeze blows from one side, ruffling his hair and his neckerchief; he shades his eyes "
            "with one hand and looks out to sea, then turns to the camera and rings the brass handbell once with a "
            "grin, small waves sparkling behind him" + STEADY,
    "squalls": "A hard wind and rain drive in from one side; he leans into it with his shoulders hunched and his coat "
               "collar up, hair whipping across his face, rain streaking past, he squints, laughs and pushes the wet "
               "hair back with one hand, grey waves breaking behind him" + STEADY,
    "typhoon": "A roaring typhoon wind blows steadily from one side; he braces his feet and leans hard into it, "
               "one arm raised to shield his eyes, his soaked coat streaming out behind him, heavy rain sheeting "
               "past, huge dark waves heaving behind him, he shouts a warning toward the camera" + STEADY,
}


def call(server, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(server + path, data=data, method="GET" if body is None else "POST",
                                 headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def words(it):
    return {w for t in (it.get("tags") or []) for w in str(t).replace(",", " ").split()}


def newest(items):
    return sorted(items, key=lambda i: str(i.get("added") or ""))[-1] if items else None


def pick(items, kind, sea):
    mine = [i for i in items if i.get("kind") == "persona" and i.get("subject") == WHO and i.get("type") == "image"
            and i.get("enabled", True) and not i.get("missing") and not i.get("nsfw")
            and "weather" in (i.get("roles") or []) and {"weather-" + kind, "region-" + sea} <= words(i)]
    return newest(mine)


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
    ap.add_argument("--server", default="http://taipantrader.ledger")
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
            pic = pick(items, kind, sea)
            print("  {:<7} from {}".format(sea, pic["url"] if pic else "(none)"))
            if not pic:
                missing.append("{} {}".format(sea, kind))
                continue
            body = {"id": pic["id"]}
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
                queued += count
    if missing:
        print("\nNo weather pictures for: {} (run Queue_Weather_Regions.bat for those first).".format(", ".join(missing)))
    print("\n(dry run: nothing queued)" if a.dry else
          "\n{} clip(s) queued. Watch them in Admin > Media Library (jobs); each takes a while on the farm.".format(queued))


if __name__ == "__main__":
    main()
