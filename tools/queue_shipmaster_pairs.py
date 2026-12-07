"""Queue a clean + NSFW picture AND a clean + NSFW clip of every port's Ship master on the live game (7 Dec 2026).

Four things per port, ten ports = 40:
  1. an NSFW picture and a clean twin, from the Media Library's own Ship master prompt, worded from her card as it
     reads now on the live game (Admin > Cast & Voices > Port faces). Filed under Ports > (port), role "shipmaster".
  2. once both are painted, a 10-second looping clip of each, as a pair (same movement, same seeds), so the NSFW
     clip is filed NSFW and the clean clip is not.
Tags "shipmaster-set" (clean ones also "clean"). Nothing is replaced or switched on: tick them in Admin > Media Library.

Run on BIGBOX (the Pi trusts its Admin requests): Queue_Shipmaster_Pairs.bat, or
    python tools/queue_shipmaster_pairs.py                       everything
    python tools/queue_shipmaster_pairs.py --dry                 print the prompts, queue nothing
    python tools/queue_shipmaster_pairs.py --ports hongkong,manila
    python tools/queue_shipmaster_pairs.py --only clean          clean picture + clean clip only
    python tools/queue_shipmaster_pairs.py --no-clips            pictures only
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import picture_batch as pb  # noqa: E402
import live_sheets  # noqa: E402  (also puts the game folder on the path)
import persona_pairs  # noqa: E402
import port_faces  # noqa: E402

TAGS = "shipmaster-set"
STYLE = ("romanticized cinematic historical realism, China Seas 1860, humid salt haze, weathered maritime materials, "
         "lacquer black, oxblood silk, antique brass, imperial jade, dramatic but plausible lighting, no text")
MODEST = "fully and modestly dressed, every button fastened, nothing sheer, open or low-cut"
BOLD = "standing bold and unashamed"
# Her clean outfit when her card has no "Dress: clean" (none did on 7 Dec 2026): the same clothes, buttoned up.
CLEAN_DRESS = {
    "hongkong": "a fitted black lacquer naval coat with oxblood silk lining buttoned to the collar over a white linen blouse, sleeves pushed up over sculpted forearms",
    "shanghai": "a fitted saffron-and-black naval coat buttoned to the collar over a long silk kurti",
    "nagasaki": "a black lacquer coat over a neatly wrapped dark kimono closed high at the throat",
    "manila": "a fitted black jacket buttoned to the collar over a patterned silk blouse",
    "saigon": "a French naval coat with gold epaulettes buttoned to the collar over an indigo shirt",
    "bangkok": "a fitted baju jacket buttoned to the throat over a clean songket sarong falling to the ankle",
    "singapore": "a fitted black coat buttoned to the collar over a high-necked silk blouse",
    "batavia": "a VOC-blue coat buttoned over a laced-up linen shirt, sleeves rolled",
    "calcutta": "a black lacquer naval coat buttoned to the collar over a high-necked silk choli and a draped sari",
    "foochow": "a black quilted jacket fastened to the throat, long sleeves",
}
MOTION = ("She stands on the slipway beside the hull, slowly turns her head to the camera, narrows her eyes and lets "
          "a smug, mean smirk spread across her face, rests one hand on her hip, the harbour breeze stirring her hair, "
          "steady camera, smooth natural motion")


def prompt(w, port, name, clean):
    """The Media Library's starting prompt for a Ship master (web/media-admin.js defaultPrompt)."""
    dress = (w.get("dress_clean") or CLEAN_DRESS.get(port) or w["dress"]) if clean else w["dress"]
    glamour = "" if clean else "sweat-sheened skin, "
    tail = "" if clean else "sensual private-release erotic glamour, "
    return ("Waist-up portrait of a breathtakingly beautiful, sultry, dangerous {who}, the ship master who rules the "
            "{name} shipyard in 1860, giving the viewer a cold, wicked evil eye: narrowed kohl-lined eyes, chin slightly "
            "lowered, a mean smirk with a smug look on her face, direct eye contact, {hair}, {dress}, {glamour}a ship's "
            "hull on the slipway, rigging and coiled rope behind her, lantern glow and harbour haze, shallow depth of "
            "field, she is the centre of the frame, {tail}{style}").format(
        who=w["who"], name=name, hair=w["hair"], dress=dress, glamour=glamour, tail=tail, style=STYLE)


def jobs_for(cfg, ports, only):
    faces, out = cfg.get("port_faces") or {}, []
    for port in ports:
        w = (faces.get(port) or {}).get("shipmaster") or port_faces.FACES.get(port, {}).get("shipmaster")
        if not w:
            print("{}: no Ship master card; skipped.".format(port))
            continue
        name = ((cfg.get("ports") or {}).get(port) or {}).get("name") or port
        who = w.get("name") or "Ship master"
        pair = {}
        if only != "clean":
            pair["nsfw"] = persona_pairs.nsfw_prompt(prompt(w, port, name, False), BOLD)
        if only != "nsfw":
            pair["clean"] = persona_pairs.clean_prompt(prompt(w, port, name, True), MODEST)
        for kind, text in pair.items():
            out.append({"label": "{} {} ({})".format(name, kind, who), "port": port, "kind": kind,
                        "body": {"kind": "port", "subject": port, "roles": ["shipmaster"], "prompt": text,
                                 "aspect": "3:4", "count": 1, "nsfw": "yes" if kind == "nsfw" else "no",
                                 "tags": TAGS if kind == "nsfw" else TAGS + ", clean"}})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ports", default="", help="comma-separated port keys (default every port)")
    ap.add_argument("--only", choices=("nsfw", "clean"), default="")
    ap.add_argument("--no-clips", action="store_true")
    ap.add_argument("--server", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    server, cfg, _lib = pb.load(a.server, a.dry)
    if cfg is None:
        return 1
    if server:
        cfg = live_sheets.use(server) or cfg
    if not cfg.get("port_faces"):
        port_faces.clean(cfg)
    every = list((cfg.get("ports") or {}).keys())
    ports = [p.strip() for p in a.ports.split(",") if p.strip()] or every
    unknown = [p for p in ports if p not in every]
    if unknown:
        print("Unknown port(s): {}. Ports: {}".format(", ".join(unknown), ", ".join(every)))
        return 1

    jobs = jobs_for(cfg, ports, a.only)
    if not a.no_clips:
        print("Clip movement:", MOTION)
    if a.dry:
        return pb.run(server, jobs, dry=True)
    if a.no_clips:
        return pb.run(server, jobs, keep_old=True)

    # Queue the pictures, wait for them, then make each port's clip pair from the pictures it just got.
    if pb.theme_guard.report((j["label"], j["body"]["prompt"]) for j in jobs):
        print("Nothing was queued. Fix the wording above (or her card) and run this again.")
        return 1
    queued = {}
    for j in jobs:
        try:
            res = pb.call(server, "media/generate", j["body"])
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        if res.get("ok"):
            queued[res["job"]] = j
        else:
            print("{:46} NOT QUEUED: {}".format(j["label"][:46], res.get("error")))
    if not queued:
        return 1
    print("Queued {} picture(s). Painting (watch them in Admin > Media Library)...".format(len(queued)))
    finished = pb.wait_for(server, {jid: j["label"] for jid, j in queued.items()})

    got = {}                                                       # port -> {"nsfw": id, "clean": id}
    for jid, row in finished.items():
        if row.get("items"):
            j = queued[jid]
            got.setdefault(j["port"], {})[j["kind"]] = row["items"][-1]
    print("\n{} of {} pictures painted. Queuing the clips...".format(
        sum(len(v) for v in got.values()), len(jobs)))
    clips = failed = 0
    for port in ports:
        pics = got.get(port) or {}
        if not pics:
            print("{:12} no picture painted: no clip.".format(port))
            failed += 1
            continue
        body = ({"nsfw_id": pics["nsfw"], "clean_id": pics["clean"]} if len(pics) == 2
                else {"id": next(iter(pics.values()))})
        body.update(motion=MOTION, count=1, tags=TAGS + ", motion-smirk")
        try:
            res = pb.call(server, "media/video", body)
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        print("{:12} {}".format(port, res.get("msg") if res.get("ok") else "CLIP NOT QUEUED: " + str(res.get("error"))))
        if res.get("ok"):
            clips += len(res.get("jobs") or [])
        else:
            failed += 1
    print("\n{} clip(s) queued; Wan renders them one after another on BIGBOX, so give it time.".format(clips))
    print("Tick the new pictures and clips in Admin > Media Library to put them in the game.")
    return 1 if failed or len(finished) < len(jobs) else 0


if __name__ == "__main__":
    sys.exit(main())
