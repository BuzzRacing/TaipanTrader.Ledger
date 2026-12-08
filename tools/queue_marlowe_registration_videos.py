"""Queue Mrs. Evelyn Marlowe's Registration clips (8 Dec 2026) on the live game (the Pi): three NSFW and three clean.

On the Registration screen she is the gamemaster: the woman who opens the register and decides when the voyage
begins. So these are not her gossiping-at-the-desk pictures; each is a new picture of her standing in command,
painted first, then turned into a 10-second looping clip of that same picture:

    open     both hands flat on the open register, holding the room
    summon   her jade-topped pencil pointed at the next captain
    declare  at her full height, pronouncing the voyage begun

Her looks come from her Cast card as it reads on the live game (clean, and boudoir / topless / nude for the
NSFW three). Everything is filed under Personas > Mrs. Evelyn Marlowe and tagged "registration-opening" (clean
ones also "clean"). Only the CLIPS carry "registration", the tag the Registration screen keeps her to: her
profile slot gives stills and clips equal turns, so a tagged still would show as often as a clip. With the
clips alone tagged, Registration always plays one of them. Every run takes "registration" back off these
stills (the first run tagged them). Nothing is switched on: tick them in Admin > Media Library.

Run on BIGBOX: Queue_Marlowe_Registration_Videos.bat, or
    python tools/queue_marlowe_registration_videos.py                 all six
    python tools/queue_marlowe_registration_videos.py --dry           print the prompts and movements, queue nothing
    python tools/queue_marlowe_registration_videos.py --only clean    (or nsfw)
    python tools/queue_marlowe_registration_videos.py --scene summon
    python tools/queue_marlowe_registration_videos.py --no-clips      pictures only

A scene and version that already has its clip is skipped, and one that has its picture but no clip gets only the
clip, so running this again fills what is missing. Leave the window open: it waits for the pictures before it
can queue the clips.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import picture_batch as pb  # noqa: E402
import live_sheets  # noqa: E402  (also puts the game folder on the path)
import persona_sheet  # noqa: E402

WHO = "taxlady"
TAGS = "registration-opening"
SCREEN_TAG = "registration"        # clips only: see the note at the top
SECONDS = 10
ACTIVE = ("waiting", "running", "cancelling")
STEADY = ", then eases back to where she began, steady camera, smooth natural motion"
KEPT = ", her clothing staying in place"

# scene: (NSFW look on her Cast card, how she holds herself, her movement in the clip)
SCENES = {
    "open": (
        "boudoir",
        "standing tall behind the great register with both hands laid flat upon its open pages, shoulders squared "
        "and chin level, a grave commanding gaze fixed on the viewer, the calm authority of the one woman who "
        "decides when the voyage begins",
        "She stands behind the open register with both hands flat on its pages, lifts her eyes slowly from the "
        "book to the camera and holds the viewer's gaze, draws one slow breath, and gives a single grave nod as if "
        "calling the room to order"),
    "summon": (
        "topless",
        "risen to her full height, one arm extended to point her jade-topped pencil straight at the viewer, "
        "summoning the next captain forward, composed and unhurried, unsmiling but for the faintest knowing curve "
        "of her mouth",
        "She raises her jade-topped pencil and points it straight at the camera, beckons once with it to summon "
        "the viewer forward, then lowers it to the register and waits, one eyebrow lifting, entirely in command"),
    "declare": (
        "nude",
        "standing at her full height before the open register, head high, looking down at the viewer with grave, "
        "stately composure, a woman about to pronounce the voyage begun",
        "She stands at her full height, lifts her chin and speaks a few slow, weighty words to the camera as if "
        "pronouncing the voyage begun, then closes her lips in a small satisfied smile and inclines her head once"),
}
VERSIONS = ("nsfw", "clean")


def scene_tag(scene):
    return "registration-" + scene


def tags_for(scene, version, clip=False):
    return ((SCREEN_TAG + ", " if clip else "") + TAGS + ", " + scene_tag(scene)
            + (", clean" if version == "clean" else ""))


def untag_stills(server, items):
    """Take the Registration tag off her opening stills, so the screen keeps to the clips. Returns how many."""
    ids = [i["id"] for i in items if i.get("kind") == "persona" and i.get("subject") == WHO
           and i.get("type") == "image" and TAGS in tags_of(i) and SCREEN_TAG in tags_of(i)]
    if ids:
        res = pb.call(server, "media/update", {"ids": ids, "remove_tags": [SCREEN_TAG]})
        if not res.get("ok"):
            raise RuntimeError(res.get("error") or "the Media Library refused the change")
    return len(ids)


def prompt_for(scene, version):
    look, mood, _motion = SCENES[scene]
    return persona_sheet.compose(WHO, look if version == "nsfw" else "clean", mood=mood)


def motion_for(scene, version):
    return SCENES[scene][2] + (KEPT if version == "clean" else "") + STEADY


def tags_of(entry):
    tags = entry.get("tags") or []
    return [t.strip() for t in tags.split(",")] if isinstance(tags, str) else tags


def version_of(entry):
    return "clean" if "clean" in tags_of(entry) else "nsfw"


def plan(items, jobs, only="", scene_only=""):
    """[(scene, version, state, picture id)]: state is "have" (its clip exists or is queued), "clip" (its picture
    is painted, the clip is still to make), "queued" (its picture is waiting to be painted by an earlier run:
    left alone) or "paint" (nothing yet)."""
    mine = lambda rows, scene, version: [e for e in rows if e.get("kind") == "persona"   # noqa: E731
                                         and e.get("subject") == WHO and scene_tag(scene) in tags_of(e)
                                         and version_of(e) == version]
    live = [i for i in items if not i.get("missing")]
    clips = [i for i in live if i.get("type") == "video"] + [j for j in jobs if j.get("source_id")
                                                              and j.get("status") in ACTIVE]
    pics = [i for i in live if i.get("type") == "image"]
    out = []
    for scene in SCENES:
        for version in VERSIONS:
            if (only and version != only) or (scene_only and scene != scene_only):
                continue
            if mine(clips, scene, version):
                out.append((scene, version, "have", ""))
                continue
            got = sorted(mine(pics, scene, version), key=lambda i: str(i.get("added") or ""))
            painting = mine([j for j in jobs if not j.get("source_id") and j.get("status") in ACTIVE], scene, version)
            out.append((scene, version, "clip" if got else "queued" if painting else "paint", got[-1]["id"] if got else ""))
    return out


def queue_clip(server, scene, version, pic):
    body = {"id": pic, "motion": motion_for(scene, version), "count": 1, "seconds": SECONDS,
            "tags": tags_for(scene, version, clip=True)}
    try:
        res = pb.call(server, "media/video", body)
    except Exception as e:
        res = {"ok": False, "error": str(e)}
    print("{:8} {:6} {}".format(scene, version, "clip queued" if res.get("ok")
                                else "CLIP NOT QUEUED: " + str(res.get("error"))))
    return bool(res.get("ok"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=VERSIONS, default="")
    ap.add_argument("--scene", choices=[""] + list(SCENES), default="")
    ap.add_argument("--no-clips", action="store_true")
    ap.add_argument("--server", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    server, cfg, items = pb.load(a.server, a.dry)
    if cfg is None:
        return 1
    jobs = []
    if server:
        live_sheets.use(server)
        try:
            jobs = pb.call(server, "media/jobs").get("jobs") or []
        except Exception as e:
            print("Could not read the Media Library queue ({}); nothing was queued.".format(e))
            return 1
    else:
        live_sheets.apply(cfg)

    todo = plan(items, jobs, a.only, a.scene)
    paint = [{"label": "Marlowe {} {}".format(scene, version), "scene": scene, "version": version,
              "body": {"kind": "persona", "subject": WHO, "roles": ["portrait"], "prompt": prompt_for(scene, version),
                       "aspect": "3:4", "count": 1, "nsfw": "yes" if version == "nsfw" else "no",
                       "tags": tags_for(scene, version)}}
             for scene, version, state, _pic in todo if state == "paint"]
    have = sum(state == "have" for _s, _v, state, _p in todo)
    if pb.theme_guard.report((j["label"], j["body"]["prompt"]) for j in paint):
        print("Nothing was queued. Fix the wording above (or her Cast card) and run this again.")
        return 1

    if a.dry:
        for scene, version, state, pic in todo:
            print("\n== Marlowe {} {} [clip: {}]".format(scene, version, tags_for(scene, version, clip=True)))
            if state in ("have", "queued"):
                print("   already has its clip: skipped" if state == "have"
                      else "   its picture is still waiting to be painted: run this again when it is done")
                continue
            print("   PICTURE: " + ("already painted ({})".format(pic) if state == "clip" else prompt_for(scene, version)))
            if not a.no_clips:
                print("   CLIP:    " + motion_for(scene, version))
        print("\n(dry run: nothing queued; {} to paint, {} already have a clip)".format(len(paint), have))
        return 0

    ready = {(scene, version): pic for scene, version, state, pic in todo if state == "clip"}
    failed = 0
    try:
        n = untag_stills(server, items)
        if n:
            print("Took the Registration tag off {} still(s), so the screen keeps to her clips.".format(n))
    except Exception as e:
        print("Could not take the Registration tag off her stills ({}); Registration may show them.".format(e))
        failed += 1
    if paint:
        queued = {}
        for j in paint:
            try:
                res = pb.call(server, "media/generate", j["body"])
            except Exception as e:
                res = {"ok": False, "error": str(e)}
            if res.get("ok"):
                queued[res["job"]] = j
            else:
                failed += 1
                print("{:46} NOT QUEUED: {}".format(j["label"], res.get("error")))
        if queued:
            print("Queued {} picture(s). Painting (watch them in Admin > Media Library)...".format(len(queued)))
            finished = pb.wait_for(server, {jid: j["label"] for jid, j in queued.items()})
            for jid, j in queued.items():
                row = finished.get(jid) or {}
                if row.get("items"):
                    ready[(j["scene"], j["version"])] = row["items"][-1]
                else:
                    failed += 1
    if a.no_clips:
        print("\n{} picture(s) painted or already there; clips left for another run.".format(len(ready)))
        return 1 if failed else 0
    if not ready:
        print("Nothing to make a clip from{}.".format("" if failed else ": all {} already have their clip".format(have)))
        return 1 if failed else 0

    print("\nQueuing the clips...")
    clips = 0
    for (scene, version), pic in ready.items():
        if queue_clip(server, scene, version, pic):
            clips += 1
        else:
            failed += 1
    print("\n{} clip(s) queued, {} already had one, {} failed. The farm renders them one after another, so give "
          "it time.\nTick the new pictures and clips in Admin > Media Library to put them on Registration.".format(
              clips, have, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
