"""File the Harbor Activity masthead still and queue its clean, looping persona clip."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import picture_batch as media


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


def matches(row, tag):
    return (row.get("kind") == "persona" and row.get("subject") == WHO
            and tag in (row.get("tags") or []) and not row.get("missing")
            and row.get("nsfw") not in (True, "yes"))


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


def queue(server):
    items = media.call(server, "media/library", timeout=60)
    jobs = media.call(server, "media/jobs")
    if "items" not in items or "jobs" not in jobs:
        raise ValueError(items.get("error") or jobs.get("error") or "could not read the Media Library")

    for clip in items["items"]:
        if clip.get("type") == "video" and matches(clip, CLIP_TAG):
            print("Céleste’s clip is in the Media Library:", server + clip["url"])
            return
    for job in jobs["jobs"]:
        if job.get("type") == "video" and job.get("status") in media.LIVE and matches(job, CLIP_TAG):
            print(f"Céleste’s clip is {job['status']} ({job['id']}).")
            return

    still = next((item for item in items["items"] if item.get("type") == "image" and matches(item, STILL_TAG)), None)
    if still is None:
        still = upload(server)
        print("Filed the Harbor Activity still in the Media Library for review.")

    result = media.call(server, "media/video", {"id": still["id"], "motion": MOTION, "count": 1,
                                               "seconds": 10, "tags": f"{CLIP_TAG}, clean"})
    if not result.get("ok"):
        raise ValueError(result.get("error") or "the video job was refused")
    print(f"Queued Céleste’s 10-second clip ({result['jobs'][0]}).")
    print("Watch it under Admin > Media Library > Jobs. Search for stats-masthead to find the finished clip.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", default=media.SERVERS[0])
    parser.add_argument("--dry", action="store_true", help="show the source art and motion without contacting the Pi")
    args = parser.parse_args()
    if args.dry:
        print(f"Source: {STILL}\nClip: 10 seconds, clean, tagged {CLIP_TAG}\nMotion: {MOTION}")
        if STILL.is_file():
            return 0
        print("The source art is missing.")
        return 1
    try:
        queue(args.server.rstrip("/"))
    except (OSError, ValueError, KeyError) as error:
        print(f"Could not queue the Harbor Activity clip: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
