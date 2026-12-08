"""Queue the Harbor Activity backstage pictures (8 Dec 2026): each chapter host caught behind the curtain.

Shot list: design/stats-backstage-shot-list.md. Nine hosts (harbor_activity_text.HOSTS), two moments each:
  ready   getting ready to go on
  off     off set, between scenes
Every moment is queued as a matched PAIR: the same moment, frame and seed, painted from her Persona Sheet twice.
  clean   her clean look     filed NOT NSFW, tags "backstage, stats, backstage-<moment>, clean"
  NSFW    her bare look      filed NSFW,     tags "backstage, stats, backstage-<moment>"
The "backstage" tag is what keeps these on Harbor Activity alone, so web/media.js must know that tag as a
one-slot scene BEFORE anything is rendered; until then other screens would pick them up as ordinary pictures.

Usage (run on BIGBOX; the Pi trusts its Admin requests):
    python tools/queue_backstage_pictures.py --dry                  print every prompt, queue nothing
    python tools/queue_backstage_pictures.py --who crier,bookmaker  only these hosts (cast keys)
    python tools/queue_backstage_pictures.py --moment ready         only one moment
    python tools/queue_backstage_pictures.py --only clean           only one half of each pair
    python tools/queue_backstage_pictures.py --take 2               another attempt: a new seed, still shared by the pair
Options: --who, --moment ready|off, --only clean|nsfw, --look boudoir|topless|nude (the NSFW half, default topless),
         --take, --server (default http://192.168.1.69:8765), --dry
"""
import argparse
import json
import os
import sys
import urllib.request
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import queue_persona_pairs as qpp        # the cast reader; it also puts the live Persona Sheets in force (read only)

persona_sheet = qpp.live_sheets.persona_sheet

# Stated as what is there: the renderer runs at CFG 1.0, where "no ..." wording plants the idea (persona_sheet.py).
SETTING = ("backstage in a gaslit 1860 playhouse on the Hong Kong waterfront, dressing mirrors ringed with gas lamps, "
           "costume rails, sea chests, rope rigging and sandbags, painted harbour scenery flats leaning on the wall, "
           "three-quarter length figure to one side of the frame with calm dark space beside her")
GAZE = "confident direct gaze, "

# (cast key, moment): what she is doing. "away" is a woman looking at something other than the viewer.
SHOTS = {
    ("bookkeeper", "ready"): {"moment": "seated at a dressing mirror pinning up her hair, a pen held between her teeth, "
                                        "a great crimson ledger propped against the glass, her eyes meeting the viewer in the mirror"},
    ("bookkeeper", "off"): {"moment": "curled in a wing chair with her spectacles pushed up into her hair, absorbed in a small "
                                      "French novel hidden inside the crimson ledger's cover", "away": True},
    ("pirate", "ready"): {"moment": "standing with one boot up on a sea chest, buckling her sword belt, her coat hanging from one shoulder, chin lifted"},
    ("pirate", "off"): {"moment": "stretched out in a canvas chair with her boots up on a sandbag, lazily fanning herself with a folded playbill"},
    ("taxlady", "ready"): {"moment": "standing at the stage door with an open brass pocket watch in one hand and a teacup in the other, "
                                     "one eyebrow raised, plainly waiting on everyone else"},
    ("taxlady", "off"): {"moment": "seated at a prop desk with her gloves off, quietly correcting a playbill with a pencil", "away": True},
    ("narrator", "ready"): {"moment": "holding a rigging rope for balance while unseen hands pull her corset laces tight from behind, "
                                      "caught mid-laugh, her tricorn hat waiting on a wig stand beside her"},
    ("narrator", "off"): {"moment": "sitting on a coil of rope with a bottle in one hand, her tricorn hat tipped over one eye, grinning at the viewer"},
    ("comprador", "ready"): {"moment": "fastening the collar of her jacket in a hand mirror, trade counters stacked on the vanity "
                                       "where the powder should be"},
    ("comprador", "off"): {"moment": "kneeling on a cushion playing mahjong against herself across a costume trunk, pleased with her own hand",
                           "away": True},
    ("gamemaster", "ready"): {"moment": "touching up her lipstick in a small hand mirror, customs stamps and ink pads scattered across the vanity"},
    ("gamemaster", "off"): {"moment": "lying back on a chaise longue with her shoes off, shuffling a deck of cards in one hand"},
    ("shipwright", "ready"): {"moment": "tying her work apron behind her back, a wooden mallet tucked under one arm, wood shavings still in her hair"},
    ("shipwright", "off"): {"moment": "asleep sitting up against a painted harbour scenery flat, eyes closed, a run-out sandglass beside her "
                                      "and a small ship model in her lap", "away": True},
    ("crier", "ready"): {"moment": "warming up her voice with one hand on her ribs and her mouth open mid-note, her brass handbell "
                                   "stuffed with a stocking to keep it quiet"},
    ("crier", "off"): {"moment": "sitting on top of a waist-high stack of bundled newspapers with her legs dangling, eating a bun from one hand, "
                                 "her eyes down on a newspaper held open in her other hand, smiling at her own notices",
                       "away": True},
    ("bookmaker", "ready"): {"moment": "seated at her dressing mirror holding one earring up to her ear, a second pair in her other hand, "
                                       "winking at the viewer through the glass"},
    ("bookmaker", "off"): {"moment": "sitting cross-legged on a costume trunk sorting a fan of her own portrait cards, "
                                     "her favourites set to one side", "away": True},
}


def pair(who, moment, look="topless", take=1):
    """(the clean job, the NSFW job) for one moment: the same place, frame and seed, in her two looks."""
    shot = SHOTS[who, moment]
    place = "{}, {}".format(shot["moment"], SETTING)
    seed = zlib.crc32("backstage-{}-{}-{}".format(who, moment, take).encode("utf-8"))
    # The moment is what she is doing here, so her card's Pose (what she does in every other picture) stays out.
    sheet = dict(persona_sheet.SHEETS[who], pose="")
    jobs = []
    for dress, nsfw in (("clean", "no"), (look, "yes")):
        prompt = persona_sheet.compose(sheet, look=dress, place=place)
        if shot.get("away"):
            prompt = prompt.replace(GAZE, "")
        jobs.append({"kind": "persona", "subject": who, "roles": ["backstage"], "prompt": prompt[:6000], "aspect": "3:4",
                     "count": 1, "seed": seed, "nsfw": nsfw,
                     "tags": "backstage, stats, backstage-{}{}".format(moment, ", clean" if dress == "clean" else "")})
    return tuple(jobs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--who", default="")
    ap.add_argument("--moment", choices=["ready", "off"], default="")
    ap.add_argument("--only", choices=["clean", "nsfw"], default="")
    ap.add_argument("--look", choices=["boudoir", "topless", "nude"], default="topless")
    ap.add_argument("--take", type=int, default=1)
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    server = a.server.rstrip("/")
    _prompts, names = qpp.cast_prompts(server)
    who = [w.strip() for w in a.who.split(",") if w.strip()]
    unknown = [w for w in who if not any(w == key for key, _moment in SHOTS)]
    if unknown:
        print("Not a Harbor Activity host: {}".format(", ".join(unknown)))
        return 1
    ok = total = 0
    for (cid, moment) in SHOTS:
        if (who and cid not in who) or (a.moment and moment != a.moment):
            continue
        try:
            jobs = pair(cid, moment, a.look, a.take)
        except (KeyError, ValueError) as e:      # her Persona Sheet has a gap; say which and carry on with the rest
            total += 1
            print("{:12} {:6} SKIPPED: {}".format(cid, moment, e))
            continue
        for job in jobs:
            half = "clean" if job["nsfw"] == "no" else "nsfw"
            if a.only and half != a.only:
                continue
            total += 1
            if a.dry:
                print("\n== {} ({}) {} {} seed {}\n{}".format(cid, names.get(cid, ""), moment, half.upper(), job["seed"], job["prompt"]))
                ok += 1
                continue
            req = urllib.request.Request(server + "/api/admin/media/generate", data=json.dumps(job).encode("utf-8"),
                                         headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    res = json.loads(r.read().decode("utf-8"))
            except Exception as e:                  # the Pi is off, or Admin asked for a password
                res = {"ok": False, "error": str(e)}
            print("{:12} {:28} {:6} {:5} {}".format(cid, names.get(cid, "")[:28], moment, half.upper(),
                                                   res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
            ok += bool(res.get("ok"))
    print()
    print("{} of {} jobs {}.".format(ok, total, "shown" if a.dry else "queued. Watch them in Admin > Media Library (jobs)"))
    return 0 if ok == total and total else 1


if __name__ == "__main__":
    sys.exit(main())
