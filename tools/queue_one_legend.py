"""Queue the pictures ONE Legend story needs, on the live game (the Pi). See Queue_Legend_Story_Pictures.bat.

  1. One background per chapter (16:9, nobody in it), from the descriptions in queue_legend_pictures.SCENES.
  2. CLEAN pictures only of the story's own characters (cast keys starting legend_): portrait x3, speaking x3,
     sly x2. This tool queues no adult-rated pictures.

Everything is checked before anything is queued: the story's wiring, a Media Library scene and a description for
every chapter, a cast card for every character, modest wording in every clean prompt, and (unless --dry) that the
live game already knows the new characters. When a live card is not modest, this folder's card words the clean
pictures instead; the live card is left as it is.

    python tools/queue_one_legend.py <tale> [--dry] [--count N] [--server URL] [--scenes-only | --people-only]
                                     [--who legend_a,teller_b]
      --dry     print the prompts, queue nothing
      --count   pictures per background (default 2)
      --who     queue these people instead of the story's own (a new storyteller, or a re-run for one person)
"""
import argparse
import json
import os
import re
import sys
import urllib.request

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TOOLS))
sys.path.insert(0, TOOLS)
import cast                        # noqa: E402
import config                      # noqa: E402
import legend_tales                # noqa: E402
import media                       # noqa: E402
import persona_pairs               # noqa: E402
import queue_legend_pictures as scenes_tool      # noqa: E402
import queue_persona_pairs as pairs_tool         # noqa: E402

# (mood passed to queue_persona_pairs, tag, role, pictures)
LOOKS = [
    ("looking straight at the viewer as she begins her story, a slow knowing smile", "portrait", "portrait", 3),
    ("speaking", "speaking", "speaking", 3),
    ("sly", "sly", "sly", 2),
]
NOT_MODEST = re.compile(r"(?i)\b(barely|bare|off-shoulder|"
                        r"slipping|clings|clinging|split high)\b")


def story_problems(tid):
    tale = legend_tales.TALES[tid]
    bad = list(legend_tales.check())
    known = {k for k, _label in media.SCENES}
    described = {row[0] for row in scenes_tool.SCENES}
    for ch in tale["chapters"]:
        key = "legend_{}_{}".format(tid, ch["id"])
        if not media.ID_RE.match(key):
            bad.append("{}: not a usable scene key (a-z, 0-9, _, 48 at most)".format(key))
        if key not in known:
            bad.append("{}: no entry in media.SCENES".format(key))
        if key not in described:
            bad.append("{}: no description in tools/queue_legend_pictures.py SCENES".format(key))
    if "tale_" + tid not in config.defaults()["rules"]["legend"]:
        bad.append("rules.legend.tale_{}: no default in config.py".format(tid))
    return bad


def live_cast(server):
    """The cast keys the live game knows, or None when it cannot be read."""
    try:
        req = urllib.request.Request(server + "/api/admin/all", headers={"X-SeaTrader": "admin"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return set(json.loads(r.read().decode("utf-8"))["config"]["characters"])
    except Exception as e:                      # the Pi is off, or Admin asked for a password
        print("Could not read the live game at {}: {}".format(server, e))
        return None


def looks_for(cid, base):
    """(jobs, undressed words) for one person's clean pictures, worded from this portrait prompt."""
    jobs, leaked = [], set()
    for mood, tag, role, count in LOOKS:
        text = pairs_tool.MOODS.get(mood, mood)
        v2 = pairs_tool.pp
        if v2 and cid in v2.LOOKS:
            prompt = v2.build(cid, "clean", text, saved=base)
        else:
            prompt = persona_pairs.clean_prompt(base, text)
        leaked.update(m.lower() for m in NOT_MODEST.findall(persona_pairs.split(prompt)[0]))
        jobs.append({"kind": "persona", "subject": cid, "roles": [role], "prompt": prompt[:6000], "aspect": "3:4",
                     "count": count, "nsfw": "no", "tags": tag + ", clean"})
    return jobs, leaked


def clean_jobs(people, server):
    """(jobs, problems): the clean picture jobs, worded as queue_persona_pairs words them. The live game's card is
    used when it is modest, otherwise this folder's card; the live card is only read, never changed."""
    prompts, _names = pairs_tool.cast_prompts(server)
    jobs, bad = [], []
    for cid in people:
        live, folder = prompts.get(cid) or "", cast.CHARACTERS[cid].get("portrait_prompt") or ""
        cards = [c for c in (live, folder) if len(c) >= 20]
        if not cards:
            bad.append("{}: no portrait prompt".format(cid))
            continue
        for base in cards:
            made, leaked = looks_for(cid, base)
            if not leaked:
                if base != cards[0]:
                    print("{}: the live card is not modest, so the clean pictures use this folder's card.".format(cid))
                jobs += made
                break
        else:
            bad.append("{}: the clean prompt still says {}. Reword the portrait prompt in this folder's cast file."
                       .format(cid, ", ".join(sorted(leaked))))
    return jobs, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tale")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--count", type=int, default=2)
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    only = ap.add_mutually_exclusive_group()
    only.add_argument("--scenes-only", action="store_true")
    only.add_argument("--people-only", action="store_true")
    ap.add_argument("--who", default="")
    a = ap.parse_args()
    tid, server = a.tale, a.server.rstrip("/")
    if tid not in legend_tales.TALES:
        ap.error("unknown story '{}'; choose from {}".format(tid, ", ".join(legend_tales.TALES)))

    asked = [w.strip() for w in a.who.split(",") if w.strip()]
    people = asked or [c for c in legend_tales.TALES[tid]["cast"] if c.startswith("legend_")]
    if a.scenes_only:
        people = []

    bad = story_problems(tid)
    bad += ["{}: not in the cast (legend_cast.py)".format(c) for c in people if c not in cast.CHARACTERS]
    jobs = []
    if not bad and people:
        jobs, bad = clean_jobs(people, server)
    if not bad and people and not a.dry:
        known = live_cast(server)
        if known is None:
            bad.append("the live game must be reachable (Pi on, run from BIGBOX)")
        else:
            bad += ["{}: unknown to the live game. Run Deploy_To_Pi.bat first.".format(c)
                    for c in people if c not in known]
    if bad:
        print("Nothing was queued:")
        for line in bad:
            print("  -", line)
        return 1

    if not a.people_only:
        wanted = {"legend_{}_{}".format(tid, ch["id"]) for ch in legend_tales.TALES[tid]["chapters"]}
        jobs = [{"kind": "scene", "subject": key, "roles": ["background"], "prompt": desc + scenes_tool.TAIL,
                 "aspect": "16:9", "count": max(1, min(8, a.count)), "nsfw": "no", "tags": tags}
                for key, tags, desc in scenes_tool.SCENES if key in wanted] + jobs
    scenes_tool.SERVER = server
    failed = 0
    for job in jobs:
        label = "{:28} {:10} x{}".format(job["subject"], job["roles"][0], job["count"])
        if a.dry:
            print("== {}\n{}\n".format(label, job["prompt"]))
            continue
        res = scenes_tool.post(job)
        print("{} {}".format(label, res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
        failed += not res.get("ok")
    pictures = sum(job["count"] for job in jobs)
    print()
    if failed:
        print("{} of {} jobs FAILED. Read the lines above before running it again.".format(failed, len(jobs)))
        return 1
    print("{} jobs, {} pictures {}".format(
        len(jobs), pictures, "(dry run: nothing was queued)." if a.dry else "queued. Watch them in Admin > Media Library."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
