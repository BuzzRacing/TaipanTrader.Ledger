"""Queue the Voyage Chronicle's persona CLIPS on the live game (the Pi): 10-second looping videos of each woman doing
the thing her chapter is about (writing the journal, reading her notes, checking the figures, counting the abacus).

The Chronicle (web/chronicle.js) has 12 places for a woman, and each shows only that persona's pictures AND clips
carrying the place's chronicle-* tag. So for every place this takes the newest picture carrying that tag (voyage-end
pictures first, which is what the page shows when it has any), asks the farm (Wan 2.2 in ComfyUI on BIGBOX) for a
clip from it, and files the clip with the same tags. A sultry picture gives an NSFW clip and its clean twin gives a
clean clip, with the same movement and seeds, like tools/queue_video_pairs.py. Nothing is replaced or deleted.

The movements are motion only (her look and clothes come from the picture), return to where they began so the loop
is seamless, and keep her eyes on her work: the voyage-end pictures face inward, towards the words.

Usage (run on BIGBOX; the Pi trusts its Admin requests):
    python tools/queue_chronicle_videos.py --dry                          (show pictures and movements, queue nothing)
    python tools/queue_chronicle_videos.py                                (every place that has a picture)
    python tools/queue_chronicle_videos.py --places breath,beat_sale --count 3
Options:
    --places   comma-separated, from PLACES below (default all)
    --count    takes per version, 1-4 (default 1)
    --only     nsfw or clean (default both)
    --server   default http://192.168.1.69:8765 (http://127.0.0.1:8765 for the dev server)
    --dry      print what would be queued
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import queue_video_pairs as qv  # noqa: E402

# place: (persona, Media Library tag, the movement). Persona and tag must match SLOTS in web/chronicle.js and
# PLACES in tools/queue_chronicle_pictures.py (tests/chronicle_test.py checks the tags).
PLACES = {
    "breath": ("narrator", "chronicle-breath",
               "She writes the last lines in the crimson logbook with a feathered quill, pausing to read them back "
               "with a small private smile, then dips the quill and writes again, steady camera, smooth natural "
               "motion, her eyes on the page"),
    "race": ("bookmaker", "chronicle-race",
             "She chalks a number onto the tall odds board, blows the dust from her fingertips, steps back to read "
             "the standings and nods, then lifts the chalk to the board again, steady camera, smooth natural motion"),
    "golden": ("comprador", "chronicle-golden",
               "She turns a bright silver dollar in her fingers, holds it up to the lamp to check it, nods "
               "approvingly and sets it down on the ledger, then reaches for the next, steady camera, smooth "
               "natural motion"),
    "night": ("lender", "chronicle-night",
              "She lifts the brass lamp at the rain-streaked window, watches the storm beyond the glass as the "
              "light flickers across her face, then lowers the lamp and smooths the sea chart, steady camera, "
              "smooth natural motion"),
    "guns": ("bosun", "chronicle-guns",
             "She sits easy on the cooling cannon, blows on the slow match until the end glows, then lets out a "
             "short satisfied laugh and runs a thumb along the powder-stained chart, steady camera, smooth "
             "natural motion"),
    "crown": ("customs", "chronicle-crown",
              "She melts a bead of red sealing wax, presses the seal firmly onto the manifest, lifts it to check "
              "the impression, then taps the page and reads down the next line, steady camera, smooth natural "
              "motion"),
    "beat_start": ("lender", "chronicle-beat-purse",
                   "She weighs the small purse of silver in her palm, gives it a soft jingle beside her ear, then "
                   "reads a line in the open ledger and weighs the purse again, steady camera, smooth natural motion"),
    "beat_debt_free": ("banker", "chronicle-beat-debt",
                       "She runs a finger down the paid account, checks the figures against her notes, then presses "
                       "the red seal down onto it and lifts it away, steady camera, smooth natural motion"),
    "beat_night": ("narrator", "chronicle-beat-night",
                   "She writes a slow entry in the black logbook by the swinging lamp, stops to read the line back "
                   "to herself, then goes on writing, the lamplight swaying across the page, steady camera, smooth "
                   "natural motion, her eyes on the page"),
    "beat_sale": ("comprador", "chronicle-beat-sale",
                  "She flicks beads across her abacus with quick practised fingers, counting under her breath, "
                  "slides the last bead home with a flourish, then glances at the ledger and starts counting again, "
                  "steady camera, smooth natural motion"),
    "beat_peak": ("bookmaker", "chronicle-beat-crest",
                  "She raises the coupe of champagne to the glittering fleet below, takes a slow sip with a pleased "
                  "smile, then lowers it to the rail beside the sea chart, steady camera, smooth natural motion"),
    "beat_end": ("taxlady", "chronicle-beat-home",
                 "She turns the pages of the harbour register to check an entry, taps it with her pen, then looks "
                 "up the foggy quay for the ship coming home and back to the page, steady camera, smooth natural "
                 "motion"),
}
END_TAG = "voyage-end"


def sources(items, who, tag):
    """(NSFW picture, clean picture) for a place: its own tagged pictures, voyage-end ones first when there are any."""
    mine = [i for i in items if i.get("kind") == "persona" and i.get("subject") == who and i.get("type") == "image"
            and i.get("enabled", True) and not i.get("missing") and tag in (i.get("tags") or [])]
    ended = [i for i in mine if END_TAG in (i.get("tags") or [])]
    mine = ended or mine
    return (qv.newest([i for i in mine if not qv.is_clean(i)]), qv.newest([i for i in mine if qv.is_clean(i)]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--places", default="")
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--only", choices=("nsfw", "clean"), default="")
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    server = a.server.rstrip("/")
    places = [x.strip().lower() for x in a.places.split(",") if x.strip()] or list(PLACES)
    bad = [p for p in places if p not in PLACES]
    if bad:
        print("Unknown:", ", ".join(bad))
        print("  places:", ", ".join(PLACES))
        return 1
    count = max(1, min(4, a.count))
    try:
        items = qv.call(server, "/api/admin/media/library").get("items") or []
    except Exception as e:
        print("Could not read the Media Library at {} ({}). Is the game running there?".format(server, e))
        return 1

    queued = jobs = 0
    missing = []
    for place in places:
        who, tag, motion = PLACES[place]
        n_pic, c_pic = sources(items, who, tag)
        if a.only == "nsfw":
            c_pic = None
        if a.only == "clean":
            n_pic = None
        print("\n{} ({}, {}):\n  NSFW  from {}\n  clean from {}".format(
            place, who, tag, n_pic["url"] if n_pic else "(none)", c_pic["url"] if c_pic else "(none)"))
        if not n_pic and not c_pic:
            missing.append(place)
            continue
        src = [p for p in (n_pic, c_pic) if p]
        ended = all(END_TAG in (p.get("tags") or []) for p in src)
        tags = "chronicle, {}{}, motion-{}".format(tag, ", " + END_TAG if ended else "", place.replace("_", "-"))
        body = {"nsfw_id": n_pic["id"], "clean_id": c_pic["id"]} if n_pic and c_pic else {"id": src[0]["id"]}
        body.update(motion=motion, count=count, tags=tags)
        jobs += 1
        if a.dry:
            print("  movement:", motion, "\n  tags:", tags)
            continue
        try:
            res = qv.call(server, "/api/admin/media/video", body)
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        print("  " + (res.get("msg") if res.get("ok") else "NOT QUEUED: " + str(res.get("error"))))
        if res.get("ok"):
            queued += count * (2 if "nsfw_id" in body else 1)

    if missing:
        print("\nNo tagged picture yet for: {}.\nRun Queue_Voyage_End_Pictures.bat first, and run this again once "
              "those have finished.".format(", ".join(missing)))
    if a.dry:
        print("\n(dry run: {} place(s) would be queued, nothing was)".format(jobs))
    else:
        print("\n{} clip(s) queued. Watch them in Admin > Media Library (jobs); each takes a while on the farm.".format(
            queued))
    return 0 if jobs and not (not a.dry and queued == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
