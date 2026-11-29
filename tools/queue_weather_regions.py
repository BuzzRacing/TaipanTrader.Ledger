"""Queue the REGIONAL, EXTREME-weather pictures for the Newspaper's weather glass (26 Nov 2026).

The first weather batch (queue_weather_pictures.py) put Tilly Marsh, the Gazette Crier, on a Hong Kong quay for every
sea. This one stands her on each sea's own shore, in weather turned all the way up, so the forecast column for the
Yellow Sea & Japan really looks like Nagasaki and the one for the Bay of Bengal really looks like Calcutta.

    north   Yellow Sea & Japan     Nagasaki harbour: pine hills, stone lanterns, tiled roofs, steep terraces
    china   South China Sea        Hong Kong waterfront: granite quay, battened junk sails, bare green peaks
    south   Straits & Java Sea     Singapore / Batavia: palms, mangroves, stilt houses, Dutch godowns, prahus
    bengal  Bay of Bengal          Calcutta, the Hooghly: stone bathing ghats, white colonnades, country boats

The four kinds of weather are the game's four (calm, fair, squalls, typhoon) but each is pushed to its extreme:
    calm     blazing sun directly overhead, dead still, heat shimmer, the sea like hammered brass
    fair     brilliant sun and a hard fresh breeze, whitecaps, flags cracking, sails heeled over
    squalls  a howling gale blowing sideways, rain flying flat, spray torn off the wave tops, palms bent double
    typhoon  the whole sea thrown over the quay, roof tiles and timbers flying, a black-green sky

For every region x weather this queues NSFW + clean pairs (project doc "SeaTrader Image Batches"):
    NSFW    nude (completely naked), filed NSFW,       tags "weather, weather-<kind>, region-<sea>"
    clean   dressed for it, filed NOT NSFW,            tags "weather, weather-<kind>, region-<sea>, clean"
All are filed under Media Library > Personas > Tilly Marsh, role "weather", so they show behind the forecast and
nowhere else. weather-glass.js picks them by the two tags: a sea uses the pictures made for it, and falls back to
the older Hong Kong set until some are painted.

Run from BIGBOX (the Pi trusts its Admin requests): Queue_Weather_Regions.bat, or
    python tools/queue_weather_regions.py [server] [options]        (default server http://192.168.1.69:8765)
Options:
    --nsfw N       nude poses per region and weather, 0 to 4 (default 3)
    --clean N      clean poses per region and weather, 0 to 4 (default 1)
    --regions a,b  only these seas: north, china, south, bengal (default all four)
    --kinds a,b    only these weathers: calm, fair, squalls, typhoon (default all four)
    --only nsfw|clean
    --from N       start at pose N of the four (default 1); "--only nsfw --from 4" adds a fourth pose later
    --dry          print the prompts, queue nothing
    --force        queue even if the server does not have the regional weather glass yet (not advised)

Defaults make 4 seas x 4 weathers x (3 + 1) = 64 pictures. DEPLOY FIRST (Deploy_To_Pi.bat): the tool stops if the
server's weather glass does not know region tags yet.
"""
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import theme_guard  # noqa: E402
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import persona_sheet  # noqa: E402
import live_sheets  # noqa: E402

ARGV = sys.argv[1:]
ARGS, OPT, i = [], {}, 0
while i < len(ARGV):
    a = ARGV[i]
    if a in ("--nsfw", "--clean", "--kinds", "--regions", "--only", "--from") and i + 1 < len(ARGV):
        OPT[a[2:]] = ARGV[i + 1]
        i += 2
        continue
    if a.startswith("--"):
        OPT[a[2:]] = True
    else:
        ARGS.append(a)
    i += 1
SERVER = (ARGS[0] if ARGS else "http://192.168.1.69:8765").rstrip("/")
DRY, FORCE = bool(OPT.get("dry")), bool(OPT.get("force"))
WHO = "crier"
KINDS = ("calm", "fair", "squalls", "typhoon")


def _n(key, default):
    try:
        return max(0, min(4, int(OPT.get(key, default))))
    except (TypeError, ValueError):
        return default


def head(place):
    """Who she is, the same in every picture: her face from her Persona Sheet, then where she stands (place is the
    sea's own shore). Framed for the column: she stands in the middle, the sea and sky filling both sides."""
    return (persona_sheet.scene_who(WHO) + ", the Harbour Gazette's crier, a brass handbell on a lanyard, ink on her "
            "fingers, reporting the weather live from {}, standing in the centre of the frame with her face in the "
            "middle of the picture, the sea and sky filling both sides".format(place))


# The four seas: (name, where she stands, what is behind her).
REGIONS = {
    "north": ("Yellow Sea & Japan",
              "a wooden jetty and stone steps in Nagasaki harbour",
              "steep pine-covered hills crowded with grey tiled roofs behind her, stone lanterns along the "
              "water's edge, Japanese fishing boats and a few junks at anchor in a cold grey-green sea"),
    "china": ("South China Sea",
              "a granite quay on the Hong Kong waterfront",
              "bare green mountain peaks rising behind a row of white colonial godowns, red-brown battened "
              "junk sails, sampans packed along the quay, bamboo scaffolding on the waterfront"),
    "south": ("Straits & Java Sea",
              "a palm-lined landing at Singapore on the Straits",
              "coconut palms and mangroves, atap-roofed stilt houses over the water, whitewashed Dutch "
              "godowns, Malay prahus and spice schooners at anchor, thick green jungle behind"),
    "bengal": ("Bay of Bengal",
               "the stone bathing ghats on the Hooghly at Calcutta",
               "broad stone steps down to a brown river, white colonnaded merchants' houses behind, a "
               "banyan tree and palms, country boats with square sails and a laden East Indiaman in the stream"),
}

# Each kind of weather turned all the way up: (the sky and sea, [four poses plainly at the mercy of it]).
SCENES = {
    "calm": ("a blazing white sun directly overhead in a cloudless bleached sky, dead still scorching heat, the air "
             "shimmering and rippling, the sea flat as hammered brass, every sail hanging limp, no wind at all, "
             "harsh bright light and short hard shadows",
             ["flat on her back on the baking planks with her arms flung out, a wet broadsheet draped over her "
              "face, one knee up, completely given up on the heat",
              "pouring a bucket of seawater slowly over her own head with her face tipped up to the sun, eyes shut, "
              "water streaming down her glistening skin, a long contented sigh",
              "fanning herself with her cocked hat, skin glistening with sweat, glancing at the viewer through "
              "half-closed eyes with a slow playful smile, as if it is their fault she is this hot",
              "shielding her eyes against the blinding sun with one hand, the handbell pressed against her "
              "throat to cool it, leaning on a bollard with her hip cocked, a teasing grin"]),
    "fair": ("a brilliant blazing sun in a deep blue sky, a hard fresh breeze, whitecaps racing over a "
             "sparkling sea, flags cracking straight out, every sail full and heeled over, bold clear light",
             ["arms flung wide to the wind with her face turned up to the sun, hair streaming sideways, "
              "laughing out loud, the handbell swinging",
              "running along the water's edge with the breeze at her back, hair flying out in front of her, "
              "glancing back over her shoulder at the viewer with a wicked laugh",
              "leaning back into the wind at an angle with her arms stretched behind her, letting it hold her "
              "up, eyes closed and delighted",
              "swinging the handbell high over her head as the breeze lifts every strand of her hair, "
              "grinning straight at the viewer, bold and breezy"]),
    "squalls": ("a howling gale blowing sideways, rain flying flat across the picture in grey sheets, spray torn "
                "off the wave tops and hurled across the shore, a dark churning sky, palms and masts bent "
                "double, everything straining one way",
                ["leaning at a steep angle into the howling gale with one arm hooked round a lamp-post, hair "
                 "streaming straight out sideways, shouting the forecast with wild delight",
                 "running with the gale at her back, bowled along the shore by the wind, hair streaming out "
                 "in front of her, laughing helplessly, rain flying flat past her",
                 "hugging a lamp-post with both arms and one leg hooked round it as the rain flies sideways, "
                 "looking at the viewer with a wicked, soaked, utterly shameless grin",
                 "braced wide-legged with both feet planted as the gale tries to push her over, spray bursting "
                 "behind her, wiping streaming hair from her eyes, defiantly grinning"]),
    "typhoon": ("a full typhoon at its height, a black-green sky split by lightning, rain and spray flying flat, "
                "colossal seas bursting right over the shore, roof tiles, torn sailcloth and timbers flying "
                "through the air, a ship dragging her anchors behind",
                ["clinging to a mooring post with one arm and leaning hard into the wind at a wild angle, hair "
                 "whipping straight out behind her, bellowing the warning with fierce joy",
                 "both arms wrapped round a stone post as an enormous wave explodes over the shore behind her, "
                 "drenched and wide-eyed, mouth open in a great shout",
                 "on one knee gripping an iron ring set in the stone, the handbell torn sideways on its "
                 "lanyard, squinting into flying spray with her teeth bared in a thrilled grin",
                 "bent almost double into the wind with a rope lashed round her waist to a bollard, one hand "
                 "shielding her eyes, plainly thrilled and terrified at once, blown hard against the rope"]),
}

# What she wears. The weather does the rest: the clean looks are dressed for it, the nude ones have lost the lot to it.
CLEAN_WEAR = {
    "calm": "wearing a wide straw hat, a thin high-collared ivory cotton blouse with the sleeves rolled and a long pale skirt, "
            "damp with sweat from the heat",
    "fair": "wearing a small cocked hat, her short tobacco-leather jacket buttoned over a high-collared ivory blouse and an oxblood skirt "
            "that snaps in the breeze",
    "squalls": "wearing a long oilskin coat buttoned to the throat over her blouse and oxblood skirt, everything "
               "streaming wet and blown flat",
    "typhoon": "wearing a long oilskin coat buttoned to the throat and a sou'wester strap under her chin, everything "
               "streaming wet and flattened by the wind",
}
NUDE_WEAR = {
    "calm": "completely naked in the heat, the sun has driven her out of her clothes which lie in a heap beside her, breasts and body shown openly, only her cocked hat and a garter left on",
    "fair": "completely naked, the wind has carried her clothes off down the shore, breasts and body shown openly, only her cocked hat, a garter and the handbell left to her",
    "squalls": "completely naked and streaming wet, the gale has stripped her to her boots, breasts and body shown openly, rain running down her skin",
    "typhoon": "completely naked and streaming wet, the typhoon has torn every stitch off her, breasts and body shown openly, only her boots and the handbell's lanyard left",
}
# The style tails follow persona_prompts_v2.py (state what is wanted; nothing the renderer could take as a request).
NUDE_TAIL = (", she is the only person in the picture, romanticized 1860 Far East glamour photograph, completely naked, bold vintage-centerfold styling, tasteful and playful, artful composition, natural skin, dramatic "
             "weather and atmosphere, knees-up 3:4 portrait")
CLEAN_TAIL = (", she is the only person in the picture, romanticized 1860 Far East photograph, fully dressed "
              "styling, high neckline, natural skin, dramatic weather and atmosphere, knees-up 3:4 portrait")


def fetch(path, data=None):
    req = urllib.request.Request(SERVER + path, data=json.dumps(data).encode("utf-8") if data is not None else None,
                                 headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def ready():
    """True when the server's weather glass knows region tags (so these pictures are shown by sea)."""
    try:
        js = fetch("/weather-glass.js")
        return "WeatherGlass" in js and "region-" in js
    except Exception:
        return False


def pick(key, allowed, label):
    words = [w.strip() for w in str(OPT.get(key) or ",".join(allowed)).split(",") if w.strip()]
    bad = [w for w in words if w not in allowed]
    if bad:
        print("Unknown {}: {}. Choose from: {}".format(label, ", ".join(bad), ", ".join(allowed)))
        sys.exit(2)
    return [w for w in allowed if w in words]


def jobs():
    regions, kinds = pick("regions", tuple(REGIONS), "sea"), pick("kinds", KINDS, "weather")
    only = OPT.get("only") if OPT.get("only") in ("nsfw", "clean") else ""
    try:
        start = max(1, min(4, int(OPT.get("from", 1)))) - 1
    except (TypeError, ValueError):
        start = 0
    out = []
    for region in regions:
        name, place, backdrop = REGIONS[region]
        for kind in kinds:
            sky, poses = SCENES[kind]
            for ver, n in (("nsfw", _n("nsfw", 3)), ("clean", _n("clean", 1))):
                if only and ver != only:
                    continue
                for k, pose in enumerate(poses[start:start + n], start + 1):
                    wear, tail = (NUDE_WEAR[kind], NUDE_TAIL) if ver == "nsfw" else (CLEAN_WEAR[kind], CLEAN_TAIL)
                    tags = "weather, weather-{}, region-{}".format(kind, region) + ("" if ver == "nsfw" else ", clean")
                    prompt = ", ".join((head(place), sky, backdrop, pose, wear)) + tail
                    out.append(("{} {} {} #{}".format(region, kind, ver, k), tags,
                                {"kind": "persona", "subject": WHO, "roles": ["weather"], "prompt": prompt,
                                 "aspect": "3:4", "count": 1, "nsfw": "yes" if ver == "nsfw" else "no", "tags": tags}))
    return out


def main():
    live_sheets.use(SERVER)
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    todo = jobs()
    if not todo:
        print("Nothing to queue with those options.")
        return 1
    if theme_guard.report((label, job["prompt"]) for label, _t, job in todo):
        print("Nothing was queued. Fix the wording above and run this again.")
        return 1
    if not DRY and not FORCE and not ready():
        print("The game at {} does not have the regional weather glass yet (or cannot be reached).".format(SERVER))
        print("Run Deploy_To_Pi.bat first, then run this again. Nothing was queued.")
        return 1
    ok = 0
    for n, (label, tags, job) in enumerate(todo, 1):
        if DRY:
            print("\n== {:2}. {} [{}]\n{}".format(n, label, tags, job["prompt"]))
            ok += 1
            continue
        try:
            res = json.loads(fetch("/api/admin/media/generate", job))
        except Exception as e:                      # the Pi is off, or Admin asked for a password
            res = {"ok": False, "error": str(e)}
        print("{:2}. {:28} {}".format(n, label, res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
        ok += bool(res.get("ok"))
    print()
    print("{} of {} jobs {}.".format(ok, len(todo), "shown" if DRY else
                                     "queued. Watch them in Admin > Media Library (jobs); filter the gallery by the tag weather"))
    return 0 if ok == len(todo) else 1


if __name__ == "__main__":
    sys.exit(main())
