"""Queue the Voyage Chronicle's persona pictures on the live game (the Pi). See design/voyage-chronicle-plan.md.

The Chronicle (web/chronicle.js) has 13 places for a woman: seven chapters and six moments beside the fortune
line. Each place shows only one persona's pictures carrying its own chronicle-* tag in the Media Library, so this
paints every place its own scene, in a tall 3:4 frame with her in the middle (the page fades the inner edge).
Her face, age and origin come from the live game's Cast & Voices card, her costume and light from
persona_prompts_v2.

Default = 13 places x 2 looks (sultry + clean) = 26 pictures. The clean one is filed NOT NSFW with the extra tag
"clean", so it is the only one a family-friendly screen sees. Every picture is tagged "chronicle" and its place's
tag, role "portrait". The tags are shared: these pictures also take their turn as her portrait elsewhere in the
game. Nothing is replaced or deleted.

Usage (run on BIGBOX; the Pi trusts its Admin requests):
    python tools/queue_chronicle_pictures.py --dry                         (print every prompt, queue nothing)
    python tools/queue_chronicle_pictures.py                               (the lot)
    python tools/queue_chronicle_pictures.py --places race,golden --count 3
Options:
    --places   comma-separated, from: breath, race, golden, night, guns, crown, close, beat_start,
               beat_debt_free, beat_night, beat_sale, beat_peak, beat_end (default all)
    --tiers    looks, comma-separated: sultry, boudoir, topless, nude, clean (default sultry,clean)
    --count    pictures per place and look (1-8, default 1)
    --server   default http://192.168.1.69:8765 (http://127.0.0.1:8765 for the dev server)
    --dry      print the prompts only
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import persona_prompts_v2 as pp  # noqa: E402
import picture_batch  # noqa: E402
import theme_guard  # noqa: E402
from queue_persona_pairs import cast_prompts  # noqa: E402

# place: (persona, Media Library tag, the scene). The persona and tag must match SLOTS in web/chronicle.js
# (tests/chronicle_test.py checks it).
PLACES = {
    "breath": ("narrator", "chronicle-breath",
               "seated at the great cabin's chart table writing the last page of a crimson logbook, quill lifted, "
               "stern windows open on a harbour at dawn, glancing up at the viewer with a knowing half-smile"),
    "race": ("bookmaker", "chronicle-race",
             "chalking the final standings on her tall odds board in a lantern-lit gambling house, looking back over "
             "her shoulder, stacks of silver dollars and paper slips on the table beside her"),
    "golden": ("comprador", "chronicle-golden",
               "weighing a heavy fistful of silver dollars over an open tea chest piled with bolts of silk, golden "
               "light pouring across the godown, a delighted shrewd smile for the viewer"),
    "night": ("lender", "chronicle-night",
              "standing at a rain-streaked window on a storm night, a brass lamp raised in one hand, lightning over "
              "a tossing harbour beyond the glass, a tender and amused look as if waiting up for the viewer"),
    "guns": ("bosun", "chronicle-guns",
             "astride the barrel end of a smoking deck cannon after the fight, slow match raised in triumph, torn "
             "sails and drifting powder smoke behind her, laughing straight at the viewer"),
    "crown": ("customs", "chronicle-crown",
              "one boot planted on a pried-open contraband crate in a customs shed, manifest in hand and an iron bar "
              "over her shoulder, a hard triumphant stare at the viewer"),
    "close": ("taxlady", "chronicle-farewell",
              "waiting on the home wharf at golden evening with the closed harbour register held to her side and a "
              "lantern just lit, ships riding at anchor behind her, a warm welcoming smile"),
    "beat_start": ("lender", "chronicle-beat-purse",
                   "sliding a small drawstring purse of silver across her rosewood desk towards the viewer, one "
                   "eyebrow raised, morning light through carved shutters"),
    "beat_debt_free": ("banker", "chronicle-beat-debt",
                       "stamping a paid account closed at the brass teller's grille, a torn promissory note in her "
                       "other hand, peering over her spectacles with a reluctant smile"),
    "beat_night": ("narrator", "chronicle-beat-night",
                   "alone in the great cabin by a single swinging lamp at night, the black logbook open in front of "
                   "her, rain on the stern windows, a grave and intimate look at the viewer"),
    "beat_sale": ("comprador", "chronicle-beat-sale",
                  "clicking the last bead across her abacus with a flourish on a busy godown floor, porters carrying "
                  "sold chests out into the sunlight behind her, winking at the viewer"),
    "beat_peak": ("bookmaker", "chronicle-beat-crest",
                  "raising a coupe of champagne on a balcony above the harbour at sunset, paper lanterns and the "
                  "whole fleet glittering below, a dazzled approving smile"),
    "beat_end": ("taxlady", "chronicle-beat-home",
                 "opening the harbour-office door onto a foggy lamplit quay, spectacles pushed up into her hair, "
                 "beckoning the viewer in with a conspiratorial smile"),
}
DEFAULT_TIERS = "sultry,clean"
FRAMING = ("tall composition with her in the middle of the frame, her face in the upper third, the background soft "
           "and shadowed towards both side edges")


def prompt_for(place, tier, saved=None):
    who, _tag, scene = PLACES[place]
    look = pp.LOOKS[who]
    ident = pp.identity_from_prompt(who, saved) if saved else None
    # sultry_v1 is her costume alone; the newer "sultry" brings a pose of its own, which would fight the scene
    parts = [("Vintage glamour photograph of an " if tier == "sultry" else "An ") + pp._who(look, tier, ident),
             scene, look["sultry_v1"] if tier == "sultry" else look[tier], look["light"], FRAMING]
    return (", ".join(parts) + pp.TAIL[tier])[:6000]


def job_for(place, tier, count, saved=None):
    who, tag, _scene = PLACES[place]
    tags = "chronicle, " + tag + (", clean" if tier == "clean" else ", " + tier)
    return {"kind": "persona", "subject": who, "roles": ["portrait"], "prompt": prompt_for(place, tier, saved),
            "aspect": "3:4", "count": count, "nsfw": "no" if tier == "clean" else "yes", "tags": tags}


def main(make=job_for, about="Queue the Voyage Chronicle's persona pictures on the live game."):
    """make(place, tier, count, saved prompt) -> the job; queue_voyage_end_pictures.py passes its own."""
    ap = argparse.ArgumentParser(description=about)
    ap.add_argument("--places", default="")
    ap.add_argument("--tiers", default=DEFAULT_TIERS)
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    server = a.server.rstrip("/")
    split = lambda s: [x.strip().lower() for x in s.split(",") if x.strip()]  # noqa: E731
    places, tiers = split(a.places) or list(PLACES), split(a.tiers)
    bad = [p for p in places if p not in PLACES] + [t for t in tiers if t not in pp.ALL_TIERS]
    if bad or not tiers:
        print("Unknown:", ", ".join(bad) or "(no looks given)")
        print("  places:", ", ".join(PLACES))
        print("  looks:", ", ".join(pp.ALL_TIERS))
        return 1
    count = max(1, min(8, a.count))
    saved, names = cast_prompts(server)
    jobs = [(p, t, make(p, t, count, saved.get(PLACES[p][0]))) for p in places for t in tiers]

    lost = [p for p, t, j in jobs if pp.ADULT not in j["prompt"] or "(age " not in j["prompt"]]
    if lost:                                                  # never queue a woman's picture without it
        print("Nothing was queued: the adult anchor is missing for", ", ".join(sorted(set(lost))))
        return 1
    if theme_guard.report(("{} {}".format(p, t), j["prompt"]) for p, t, j in jobs):
        print("Nothing was queued. Fix the wording (or the cast member's portrait prompt) and run this again.")
        return 1

    ok = 0
    for place, tier, job in jobs:
        who = job["subject"]
        if a.dry:
            print("\n== {} [{}] {}  tags: {}\n{}".format(place, tier, names.get(who, who), job["tags"], job["prompt"]))
            ok += 1
            continue
        try:
            res = picture_batch.call(server, "media/generate", job)
        except Exception as e:                      # the Pi is off, or Admin asked for a password
            res = {"ok": False, "error": str(e)}
        print("{:16} {:8} {:26} {}".format(place, tier, names.get(who, who)[:26],
                                           res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
        ok += bool(res.get("ok"))
    print("\n{} of {} jobs {} ({} pictures).".format(ok, len(jobs), "shown" if a.dry else "queued", ok * count))
    if not a.dry:
        print("Watch them in Admin > Media Library (jobs), tag chronicle.")
    return 0 if ok == len(jobs) else 1


if __name__ == "__main__":
    sys.exit(main())
