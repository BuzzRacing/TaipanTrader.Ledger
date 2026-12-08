"""Queue the Voyage Chronicle's poster paintings on the live game (the Pi): the cast before a port-to-ship gun
battle, wide for screens and tall for phones. The game writes the prompt and sends each woman's own picture to the
image farm (group_shot.py); the same thing as the Media Gallery recipe "Voyage Chronicle: the poster paintings".

Usage (run on BIGBOX; the Pi trusts its Admin requests):
    python tools/queue_group_shot.py --dry                                       (print the prompts, queue nothing)
    python tools/queue_group_shot.py                                             (wide + tall, sultry + clean, default four)
    python tools/queue_group_shot.py --who lender,bosun,pirate,taxlady --count 4
    python tools/queue_group_shot.py --scene backstage --only clean              (Harbor Activity's closing picture)
Options:
    --scene    finale (the Chronicle poster, default), or one of Harbor Activity's closing pictures
               (group_shot.STATS, each with its own default cast): backstage (in the wings before the curtain),
               dock (on the quay with the crew, ready to sail) or lunch (a candid lunch break, nobody posing)
    --who      cast keys, comma-separated, left to right (2 to 6; default narrator,bosun,comprador,banker)
    --only     sultry or clean (default both)
    --shape    wide or tall (default both)
    --mood     extra wording added to the prompt
    --count    pictures per version (1-8, default 1)
    --server   default http://192.168.1.69:8765 (http://127.0.0.1:8765 for the dev server)
    --dry      print the prompts only
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.append(HERE)
import group_shot  # noqa: E402
import picture_batch  # noqa: E402


def job_for(cast, clean, count, mood="", subject=group_shot.SUBJECT):
    version = (group_shot.STATS_SUBJECTS.get(subject) or ("",))[0]
    tags = ["stats", "stats-" + version] if version else group_shot.TAGS
    return {"kind": "scene", "subject": subject, "roles": ["event"], "cast": cast, "prompt": mood,
            "aspect": group_shot.SHAPES[subject], "count": count, "nsfw": "no" if clean else "yes",
            "tags": ", ".join(tags + ["clean" if clean else "sultry"])}


def main():
    ap = argparse.ArgumentParser(description="Queue the Voyage Chronicle's poster paintings on the live game.")
    ap.add_argument("--scene", choices=["finale"] + list(group_shot.STATS), default="finale")
    ap.add_argument("--who", default="")
    ap.add_argument("--only", choices=["sultry", "clean"], default="")
    ap.add_argument("--shape", choices=["wide", "tall"], default="")
    ap.add_argument("--mood", default="")
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    server = a.server.rstrip("/")
    stats = a.scene in group_shot.STATS
    cast = [x.strip().lower() for x in (a.who or ",".join(group_shot.STATS[a.scene]["cast"] if stats
                                                          else group_shot.DEFAULT_CAST)).split(",") if x.strip()]
    wide, tall = ("stats_" + a.scene, "stats_{}_tall".format(a.scene)) if stats else (group_shot.SUBJECT, group_shot.TALL)
    count = max(1, min(8, a.count))
    try:
        cfg = picture_batch.call(server, "all", timeout=20)["config"]
    except Exception as e:
        if not a.dry:
            print("No game server at {} ({}). Is the Pi on? Nothing was queued.".format(server, e))
            return 1
        with open(picture_batch.SETTINGS, encoding="utf-8") as f:
            cfg = json.load(f)
    versions = [v for v in ("sultry", "clean") if a.only in ("", v)]
    shapes = [s for s, word in ((wide, "wide"), (tall, "tall")) if a.shape in ("", word)]
    wanted = [(s, v) for s in shapes for v in versions]
    try:
        prompts = {(s, v): group_shot.prompt(cfg, cast, v == "clean", a.mood, s) for s, v in wanted}
    except group_shot.CastError as e:
        print(e)
        print("The cast:", ", ".join(sorted(cfg.get("characters") or {})))
        return 1
    if a.dry:
        for s, v in wanted:
            print("\n== {} {} [{}]\n{}".format(s, v, ", ".join(cast), prompts[(s, v)]))
        return 0
    # A game without the group-shot code would paint from words alone and file strangers.
    library = picture_batch.call(server, "media/library", timeout=60)
    scenes = [row[0] for row in (library.get("subjects") or {}).get("scene") or []]
    if (library.get("group_max") or 0) < len(cast) or tall not in scenes:
        print("The game at {} does not have these group shots yet. Run Deploy_To_Pi.bat, then run this again."
              .format(server))
        return 1
    ok = 0
    for s, v in wanted:
        try:
            res = picture_batch.call(server, "media/generate", job_for(cast, v == "clean", count, a.mood, s))
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        print("{:12} {:8} {}".format(s, v, res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
        ok += bool(res.get("ok"))
    print("\n{} of {} jobs queued. Watch them in Admin > Media Library, Scenes > {}.".format(
        ok, len(wanted), "Harbor Activity" if stats else "Chronicle finale"))
    return 0 if ok == len(wanted) else 1


if __name__ == "__main__":
    sys.exit(main())
