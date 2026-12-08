"""File the Harbor Activity masthead still and queue its looping persona clip.

Clean (the default): files design/stats-preview/celeste.webp and animates it.
--nsfw: the same counting room in her bare look. Run it twice: the first run paints NSFW stills from her Persona
Sheet (Media Library, tagged stats-masthead-source); once one has landed, the next run animates the newest. Delete
any you don't want in the Media Library first. The page plays the NSFW clip when its switch is on NSFW."""

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import picture_batch as media
import queue_persona_pairs as qpp       # reading the cast puts the live Persona Sheets in force

persona_sheet = qpp.live_sheets.persona_sheet

WHO = "bookkeeper"
STILL = Path(media.ROOT) / "design" / "stats-preview" / "celeste.webp"
STILL_TAG = "stats-masthead-source"
CLIP_TAG = "stats-masthead"
MOTION = (
    "A quiet ten-second loop in a Hong Kong counting room at dusk. Céleste checks the brass pocket watch, "
    "lowers her gaze to the open crimson harbor register and makes one neat stroke with her quill. "
    "She glances back at the watch with a small knowing smile and settles into her opening pose. "
    "The oil-lamp flame flickers gently and the harbor lights shimmer through the window. "
    "Locked camera, subtle natural movement, with her high-neck blouse and waistcoat staying in place. "
    "Keep the desk, hands, watch, register and window stable. No speech or captions."
)
NSFW_MOTION = MOTION.replace(", with her high-neck blouse and waistcoat staying in place", "")
# Where she sits matches the clean masthead: the page crops to her on the right and lays its title over the left.
NSFW_PLACE = ("seated at her desk in a Hong Kong counting room at dusk, a brass pocket watch open in one hand and her quill "
              "poised over an open crimson harbor register, an oil lamp glowing beside her and harbor lights shimmering "
              "through the tall window behind her, she sits on the right of the frame with calm dark space on the left")
NSFW_STILLS = 2


def matches(row, tag, nsfw=False):
    tags = row.get("tags") or []
    # A clip job made from one picture says "auto" (it takes the picture's rating); its "clean" tag tells them apart.
    bare = "clean" not in tags if row.get("nsfw") == "auto" else row.get("nsfw") in (True, "yes")
    return (row.get("kind") == "persona" and row.get("subject") == WHO
            and tag in tags and not row.get("missing") and bare == nsfw)


def nsfw_still_job(look):
    sheet = dict(persona_sheet.SHEETS[WHO], pose="")
    prompt = persona_sheet.compose(sheet, look=look, shot="wide", place=NSFW_PLACE)
    return {"kind": "persona", "subject": WHO, "roles": [], "prompt": prompt[:6000], "aspect": "16:9",
            "count": NSFW_STILLS, "nsfw": "yes", "tags": STILL_TAG}


def upload(server):
    query = urlencode({"name": "celeste-harbor-activity.webp", "kind": "persona", "subject": WHO,
                       "tags": f"{STILL_TAG}, clean"})
    request = Request(f"{server}/api/admin/media/upload?{query}", data=STILL.read_bytes(),
                      headers={**media.HEADERS, "Content-Type": "image/webp"})
    with urlopen(request, timeout=60) as response:
        result = json.load(response)
    if not result.get("ok"):
        raise ValueError(result.get("error") or "the still upload was refused")
    return result["item"]


def queue(server, nsfw=False, look="topless"):
    items = media.call(server, "media/library", timeout=60)
    jobs = media.call(server, "media/jobs")
    if "items" not in items or "jobs" not in jobs:
        raise ValueError(items.get("error") or jobs.get("error") or "could not read the Media Library")
    half = "NSFW" if nsfw else "clean"

    for clip in items["items"]:
        if clip.get("type") == "video" and matches(clip, CLIP_TAG, nsfw):
            print(f"Céleste’s {half} clip is in the Media Library:", server + clip["url"])
            return
    for job in jobs["jobs"]:
        if job.get("type") == "video" and job.get("status") in media.LIVE and matches(job, CLIP_TAG, nsfw):
            print(f"Céleste’s {half} clip is {job['status']} ({job['id']}).")
            return

    stills = [item for item in items["items"] if item.get("type") == "image" and matches(item, STILL_TAG, nsfw)]
    still = max(stills, key=lambda item: item.get("added") or item.get("id") or "", default=None)
    if still is None and nsfw:
        painting = [job for job in jobs["jobs"] if job.get("type") != "video" and job.get("status") in media.LIVE
                    and matches(job, STILL_TAG, True)]
        if painting:
            print(f"Céleste’s NSFW counting-room stills are {painting[0]['status']} ({painting[0]['id']}). "
                  "Run this again once one has landed.")
            return
        result = media.call(server, "media/generate", nsfw_still_job(look))
        if not result.get("ok"):
            raise ValueError(result.get("error") or "the still job was refused")
        print(f"Queued {NSFW_STILLS} NSFW counting-room stills of Céleste ({look}). {result.get('msg') or ''}".rstrip())
        print("Once one has landed (Admin > Media Library, search stats-masthead-source), delete any you don't want "
              "and run this again to animate the newest.")
        return
    if still is None:
        still = upload(server)
        print("Filed the Harbor Activity still in the Media Library for review.")

    tags = f"{CLIP_TAG}" if nsfw else f"{CLIP_TAG}, clean"
    result = media.call(server, "media/video", {"id": still["id"], "motion": NSFW_MOTION if nsfw else MOTION,
                                               "count": 1, "seconds": 10, "tags": tags})
    if not result.get("ok"):
        raise ValueError(result.get("error") or "the video job was refused")
    print(f"Queued Céleste’s 10-second {half} clip from {still.get('url')} ({result['jobs'][0]}).")
    print("Watch it under Admin > Media Library > Jobs. Search for stats-masthead to find the finished clip.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--server", default=media.SERVERS[0])
    parser.add_argument("--nsfw", action="store_true", help="the NSFW masthead: paint its stills, then animate one")
    parser.add_argument("--look", choices=["boudoir", "topless", "nude"], default="topless",
                        help="her look in the NSFW stills (default topless)")
    parser.add_argument("--dry", action="store_true", help="show the source art and motion without queueing anything")
    args = parser.parse_args()
    server = args.server.rstrip("/")
    if args.dry and args.nsfw:
        qpp.cast_prompts(server)
        job = nsfw_still_job(args.look)
        print(f"Stills: {NSFW_STILLS} at 16:9, NSFW, tagged {STILL_TAG}\nPrompt: {job['prompt']}")
        print(f"Clip: 10 seconds, NSFW, tagged {CLIP_TAG}\nMotion: {NSFW_MOTION}")
        return 0
    if args.dry:
        print(f"Source: {STILL}\nClip: 10 seconds, clean, tagged {CLIP_TAG}\nMotion: {MOTION}")
        if STILL.is_file():
            return 0
        print("The source art is missing.")
        return 1
    try:
        if args.nsfw:
            qpp.cast_prompts(server)
        queue(server, args.nsfw, args.look)
    except (OSError, ValueError, KeyError) as error:
        print(f"Could not queue the Harbor Activity clip: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
