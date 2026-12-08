"""Queue the Jailer clips (8 Dec 2026) on the live game (the Pi): the ten jail wardens, one 10-second looping
clip per look (angry, sly, hungry, speaking, idle), each made from her own picture of that look, so the clip
lands under the same warden and look and plays where that picture plays. Sexy, tough and in control: every
movement is hers to make, and the prisoner is the one being looked at.

NSFW clips start from her NSFW pictures and file NSFW; clean clips start from her clean pictures, use a
movement with no bare skin in it, and are tagged "clean". One set at a time:

    Queue_Jailer_Videos.bat        (menu: NSFW set first, the clean set on a later run)
or  python tools/queue_jailer_videos.py --only nsfw|clean [--who warden_manila] [--look angry]
                                        [--table] [--server URL] [--dry]

A warden and look that already has a clip of that version (or one waiting in the queue) is skipped, so a rerun
only fills what is missing. "hungry" stands where "happy" would be (no jailer is happy): those pictures are
filed idle and tagged "hungry", and so are their clips.
"""
import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from jail_cast import WARDENS  # noqa: E402

LOOKS = ("angry", "sly", "hungry", "speaking", "idle")
SECONDS = 10
ACTIVE = ("waiting", "running", "cancelling")
STEADY = ", then eases back to where she began, steady camera, smooth natural motion"

# What each warden does with her hands while she has you (her quirk in jail_cast.py).
BUSINESS = {
    "warden_hongkong": "jingles her great ring of brass keys once",
    "warden_singapore": "twirls her ring of keys around one finger",
    "warden_manila": "slides the beads of her rosary slowly through her fingers",
    "warden_saigon": "fans her playing cards against the bars and draws on her thin cigarette",
    "warden_nagasaki": "lays her brush down beside the open register with great care",
    "warden_foochow": "takes a slow sip from her cup of tea",
    "warden_shanghai": "taps her bamboo rod twice against her boot",
    "warden_bangkok": "turns the lotus bud slowly between her fingers",
    "warden_batavia": "runs a finger down her printed list of rules",
    "warden_calcutta": "swings her great ring of keys gently from one hand",
}

# look: (NSFW movement, clean movement). {biz} comes from BUSINESS.
MOVES = {
    "angry": (
        "Her jaw sets and her eyes go cold; she {biz}, plants a hand on her bare hip and leans toward the camera, "
        "staring the viewer down without blinking, her bare chest rising with one slow controlled breath, then "
        "points sharply at the floor as an order",
        "Her jaw sets and her eyes go cold; she {biz}, plants a hand on her hip and leans toward the camera, staring "
        "the viewer down without blinking, then points sharply at the floor as an order, her clothing staying in "
        "place"),
    "sly": (
        "A slow sly smile spreads across her face; she {biz}, tilts her head and looks the viewer up and down, "
        "trails one fingertip down her bare collarbone and between her breasts, and arches an eyebrow as if she "
        "already knows the answer",
        "A slow sly smile spreads across her face; she {biz}, tilts her head and looks the viewer up and down, taps "
        "one fingertip against her lips, and arches an eyebrow as if she already knows the answer, her clothing "
        "staying in place"),
    "hungry": (
        "She leans in close with a hungry, predatory look, eyes fixed on the viewer; she {biz}, wets her lips and "
        "smiles wolfishly, running one hand slowly down her bare side to her naked hip, unhurried, as if choosing "
        "where to begin",
        "She leans in close with a hungry, predatory look, eyes fixed on the viewer; she {biz}, wets her lips and "
        "smiles wolfishly, unhurried, as if choosing where to begin, her clothing staying in place"),
    "speaking": (
        "She speaks to the camera, laying down her rules with calm, unhurried authority; she {biz}, counts the "
        "points off on her fingers, shoulders back and her bare body proud and unashamed, a dry half-smile between "
        "sentences",
        "She speaks to the camera, laying down her rules with calm, unhurried authority; she {biz}, counts the "
        "points off on her fingers, shoulders back, a dry half-smile between sentences, her clothing staying in "
        "place"),
    "idle": (
        "She waits with complete patience, breathing slowly; she {biz}, rolls her bare shoulders back so the light "
        "slides over her naked skin, and levels a steady, appraising look at the camera, entirely in command",
        "She waits with complete patience, breathing slowly; she {biz}, rolls her shoulders back, and levels a "
        "steady, appraising look at the camera, entirely in command, her clothing staying in place"),
}


def call(server, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(server + path, data=data, method="GET" if body is None else "POST",
                                 headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def tags_of(entry):
    tags = entry.get("tags") or []
    return [t.strip() for t in tags.split(",")] if isinstance(tags, str) else tags


def is_clean(entry):
    return entry.get("nsfw") in (False, None, "no", "") or "clean" in tags_of(entry)


def has_look(entry, look):
    """Whether a library item or queued job counts as this look ("hungry" is only ever a tag)."""
    roles, tags = entry.get("roles") or [], tags_of(entry)
    if look == "hungry":
        return "hungry" in tags
    return look in roles and "hungry" not in tags


def motion_for(who, look, nsfw):
    return MOVES[look][0 if nsfw else 1].format(biz=BUSINESS[who]) + STEADY


def plan(items, jobs, nsfw, who_only="", look_only=""):
    """[(warden, look, state, picture)] where state is "have" (a clip exists or is queued), "todo" or "nopic"."""
    live = [i for i in items if i.get("kind") == "persona" and i.get("enabled", True) and not i.get("missing")]
    clips = [i for i in live if i.get("type") == "video"]
    clips += [j for j in jobs if j.get("kind") == "persona" and j.get("source_id") and j.get("status") in ACTIVE]
    clipped = {i.get("from_item") for i in items if i.get("type") == "video"}
    out = []
    for who in WARDENS:
        if who_only and who != who_only:
            continue
        for look in LOOKS:
            if look_only and look != look_only:
                continue
            mine = lambda rows: [e for e in rows if e.get("subject") == who and has_look(e, look)  # noqa: E731
                                 and is_clean(e) != nsfw]
            if mine(clips):
                out.append((who, look, "have", None))
                continue
            pics = mine([i for i in live if i.get("type") == "image"])
            pic = sorted(pics, key=lambda i: (i["id"] not in clipped, str(i.get("added") or "")))[-1] if pics else None
            out.append((who, look, "todo" if pic else "nopic", pic))
    return out


def table(items, jobs):
    """Both sets as a grid: one row per warden, one column per look, NSFW/clean in each cell."""
    mark = {"have": "Y", "todo": "-", "nopic": "x"}
    sets = [{(w, lk): st for w, lk, st, _ in plan(items, jobs, nsfw)} for nsfw in (True, False)]
    row = "  {:28}" + "{:>10}" * len(LOOKS)
    out = [row.format("WARDEN  (NSFW/clean)", *LOOKS)]
    for who in WARDENS:
        out.append(row.format(WARDENS[who]["name"][:27], *[mark[sets[0][(who, lk)]] + "/" + mark[sets[1][(who, lk)]]
                                                           for lk in LOOKS]))
    left = [sum(st == "todo" for st in s.values()) for s in sets]
    out.append("\n  Y = clip made or queued   - = ready to make   x = no picture of that look yet")
    out.append("  Ready to make: {} NSFW, {} clean.".format(*left))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=("nsfw", "clean"), default="")
    ap.add_argument("--who", default="", help="one of: " + ", ".join(WARDENS))
    ap.add_argument("--look", default="", choices=[""] + list(LOOKS))
    ap.add_argument("--table", action="store_true", help="show what exists for both sets; queue nothing")
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    server = a.server.rstrip("/")
    if a.who and a.who not in WARDENS:
        sys.exit("Unknown warden {}. Choose from: {}".format(a.who, ", ".join(WARDENS)))
    if not a.table and not a.only:
        sys.exit("Say which set: --only nsfw or --only clean (or --table to see what exists).")
    try:
        lib = call(server, "/api/admin/media/library")
    except Exception as e:
        sys.exit("Could not read the Media Library at {} ({}). Is the game running there?".format(server, e))
    items, jobs = lib.get("items") or [], lib.get("jobs") or []
    if a.table:
        print(table(items, jobs))
        return 0
    nsfw = a.only == "nsfw"
    print("Jailer clips, {} set, {} s loops\n".format("NSFW" if nsfw else "clean", SECONDS))
    queued = have = nopic = failed = 0
    for who, look, state, pic in plan(items, jobs, nsfw, a.who, a.look):
        label = "{:18} {:9}".format(who, look)
        if state == "have":
            have += 1
            continue
        if state == "nopic":
            print(label, "SKIPPED: no {} '{}' picture of her yet (Queue_Warden_Looks.bat makes them)".format(
                "NSFW" if nsfw else "clean", look))
            nopic += 1
            continue
        motion = motion_for(who, look, nsfw)
        if a.dry:
            print(label, "from", pic["url"], "\n    " + motion + "\n")
            continue
        body = {"id": pic["id"], "motion": motion, "count": 1, "seconds": SECONDS,
                "tags": "jail warden, jailer-videos, " + look + ("" if nsfw else ", clean")}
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
        print("(dry run: nothing queued; {} already have a clip, {} have no picture)".format(have, nopic))
    else:
        print("\n{} clip(s) queued, {} failed, {} already had one, {} skipped for want of a picture.\nWatch them in "
              "Admin > Media Library (jobs); each takes a while on the farm.".format(queued, failed, have, nopic))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
