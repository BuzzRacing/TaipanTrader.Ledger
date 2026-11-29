"""Queue the rotten-cargo pictures for the First Mate's buy warning (28 Nov 2026).

Roxana Cama (cast key "narrator") is dealing with a spoiled lot: heaving it over the side, burning it, holding it at
arm's length. Her picture sits beside the sums in the pop-up that asks before a perishable buy that will not all sell
in time, and nowhere else (Media Library role "rot").

For each cargo (marijuana, rice, tea, spices) and for "general" this queues NSFW + clean pairs:
    NSFW    racy pin-up (not nude), filed NSFW,       tags "rot, rot-<cargo>"
    clean   buttoned to the throat, filed NOT NSFW,   tags "rot, rot-<cargo>, clean"

Run from BIGBOX (the Pi trusts its Admin requests): Queue_Rot_Pictures.bat, or
    python tools/queue_rot_pictures.py [server] [options]        (default server http://192.168.1.69:8765)
Options:
    --nsfw N      racy poses per cargo, 0 to 3 (default 2)
    --clean N     clean poses per cargo, 0 to 3 (default 2)
    --goods a,b   only these: general, marijuana, rice, tea, spices (default all five)
    --only nsfw|clean
    --dry         print the prompts, queue nothing
    --force       queue even if the server does not have the rot pop-up yet (not advised: see below)

DEPLOY FIRST. The "rot" role arrives with this change. A server without it would file these pictures with no role
at all, and they would turn up everywhere Roxana does. The tool checks the server and stops if it is not ready.
The Media Library recipe "Rotten cargo" paints from the same prompts and only fills what is missing.
"""
import json
import urllib.request
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:      # a tool run from tools/ does not have the game folder on its path
    sys.path.append(_ROOT)
import persona_sheet  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_sheets  # noqa: E402

WHO = "narrator"
# The recipe can paint anyone else too (persona_looks.py describes her). This command line and the game's pop-up
# stay Roxana's.
OTHER_WEAR = {
    "nsfw": "wearing {}, open and slipping from one shoulder over a deeply unlaced ivory corset, a long slit in her "
            "skirt showing her thigh",
    "clean": "wearing {}, buttoned up over a high-collared ivory blouse, long dark skirt",
}
FRAMING = "standing in the centre of the frame with her face in the upper third of the picture"

def head():
    """Who she is, the same in every picture: her face from her Persona Sheet. Framed for the pop-up: a tall picture,
    her face in the upper third."""
    return persona_sheet.scene_who(WHO) + ", pirate first mate of a China Seas trading schooner, " + FRAMING


# Each cargo: (where it is and what has gone wrong with it, [three things she is doing about it]).
SCENES = {
    "general": ("an open cargo hatch on a schooner's deck, sacks and chests below gone damp, green with mould and "
                "faintly steaming, a grey harbour behind",
                ["holding a lantern over the open hatch, nose wrinkled, one eyebrow raised straight at the viewer",
                 "kicking a split mouldy sack over the ship's rail with her boot, looking back at the viewer with a dry smile",
                 "writing the loss into her black logbook with a quill, sighing, a clothes peg on her nose"]),
    "marijuana": ("the deck of a schooner, burlap bales burst open with limp brown-green hemp leaves furred in grey mould",
                  ["heaving a burst bale of mouldy leaves over the rail into the sea, leaves scattering in the wind, nose wrinkled",
                   "standing beside a smoking iron brazier piled with burning mouldy leaves, thick pale green smoke curling round "
                   "her, a heavy-lidded amused look",
                   "holding up a limp dripping fistful of mouldy leaves at arm's length, pinching her nose, a teasing disappointed look"]),
    "rice": ("a ship's hold stacked with torn rice sacks, the spilled rice grey and clumped, weevils on the sacking",
             ["letting a handful of grey clumped rice fall through her fingers, lips pursed, looking at the viewer",
              "swinging a broom at a rat sitting very fat on a torn sack, laughing despite herself",
              "holding a split sack open with two fingers and turning her face away with a grimace"]),
    "tea": ("a ship's hold with broken tea chests, the black leaves matted, damp and bloomed with white mould",
            ["lifting a sodden clot of tea leaves from a broken chest, nose wrinkled",
             "peering into a porcelain teacup of murky brew and holding it well away from her face, one eyebrow raised",
             "tipping a whole chest of spoiled tea over the ship's rail, leaves streaming into the wind"]),
    "spices": ("a ship's hold with split spice sacks and jars, saffron, pepper and chilli clumped and furred with green mould, "
               "coloured dust in the lantern light",
               ["sneezing into the crook of her arm in a cloud of coloured spice dust, eyes screwed up",
                "holding up a mouldy clump of cinnamon and dried chillies with iron tongs, a look of mock horror",
                "shovelling spoiled spices overboard, a streak of saffron dust on her cheek, glaring playfully at the viewer"]),
}

WEAR = {
    "nsfw": "wearing her lacquer-black frock coat open and slipping from one shoulder over a deeply unlaced ivory corset, "
            "oxblood sash, a long slit in her skirt showing her thigh",
    "clean": "wearing her lacquer-black frock coat buttoned over a high-collared ivory blouse, long dark skirt and oxblood sash",
}
TAIL = {
    "nsfw": ", she is the only person in the picture, romanticized 1860 China Seas pin-up photograph, sultry and playful, "
            "natural skin, rich lantern light and shadow, knees-up 3:4 portrait, no text",
    "clean": ", she is the only person in the picture, romanticized 1860 China Seas photograph, fully dressed styling, "
             "high neckline, natural skin, rich lantern light and shadow, knees-up 3:4 portrait, no text",
}


def prompts(good, ver, look=None):
    """The three prompts for one cargo, ver "nsfw" or "clean" (recipe_scenes.py paints from these too). look is
    persona_looks.look() for anyone but Roxana."""
    place, poses = SCENES[good]
    who, wear = head(), WEAR[ver]
    if look is not None:
        who, wear = look[0] + ", " + FRAMING, OTHER_WEAR[ver].format(look[1])
    return [", ".join((who, place, pose, wear)) + TAIL[ver] for pose in poses]


def options(argv):
    args, opt, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a in ("--nsfw", "--clean", "--goods", "--only") and i + 1 < len(argv):
            opt[a[2:]] = argv[i + 1]
            i += 2
            continue
        if a.startswith("--"):
            opt[a[2:]] = True
        else:
            args.append(a)
        i += 1
    return (args[0] if args else "http://192.168.1.69:8765").rstrip("/"), opt


def jobs(opt):
    goods = [x.strip() for x in str(opt.get("goods") or ",".join(SCENES)).split(",") if x.strip() in SCENES]
    only = opt.get("only") if opt.get("only") in ("nsfw", "clean") else ""
    out = []
    for good in goods:
        for ver in ("nsfw", "clean"):
            if only and ver != only:
                continue
            try:
                n = max(0, min(3, int(opt.get(ver, 2))))
            except (TypeError, ValueError):
                n = 2
            tags = "rot, rot-" + good + ("" if ver == "nsfw" else ", clean")
            for prompt in prompts(good, ver)[:n]:
                out.append((good, ver, {"kind": "persona", "subject": WHO, "roles": ["rot"], "prompt": prompt,
                                        "aspect": "3:4", "count": 1, "nsfw": "yes" if ver == "nsfw" else "no",
                                        "tags": tags}))
    return out


def fetch(server, path, data=None):
    req = urllib.request.Request(server + path, data=json.dumps(data).encode("utf-8") if data is not None else None,
                                 headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def ready(server):
    """True when the server's picture picker knows the "rot" scene, so these stay in the pop-up."""
    try:
        return 'return "rot"' in fetch(server, "/media.js")
    except Exception:
        return False


def main(argv):
    server, opt = options(argv)
    dry = bool(opt.get("dry"))
    live_sheets.use(server)
    todo = jobs(opt)
    if not todo:
        print("Nothing to queue with those options.")
        return 1
    if not dry and not opt.get("force") and not ready(server):
        print("The game at {} does not have the rot pop-up yet (or cannot be reached).".format(server))
        print("Run Deploy_To_Pi.bat first, then run this again. Nothing was queued.")
        return 1
    ok = 0
    for i, (good, ver, job) in enumerate(todo, 1):
        if dry:
            print("\n== {:2}. {} {} [{}]\n{}".format(i, good, ver.upper(), job["tags"], job["prompt"]))
            ok += 1
            continue
        try:
            res = json.loads(fetch(server, "/api/admin/media/generate", job))
        except Exception as e:                      # the Pi is off, or Admin asked for a password
            res = {"ok": False, "error": str(e)}
        print("{:2}. {:10} {:5}  {}".format(i, good, ver, res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
        ok += bool(res.get("ok"))
    print()
    print("{} of {} jobs {}.".format(ok, len(todo), "shown" if dry else
                                     "queued. Watch them in Admin > Media Library (jobs); filter the gallery by the tag rot"))
    return 0 if ok == len(todo) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
