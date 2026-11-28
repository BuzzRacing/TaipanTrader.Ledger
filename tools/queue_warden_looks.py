"""Queue the wardens' missing looks (27 Nov 2026) on the live game (the Pi).

The jail screens swap a warden between angry, sly, hungry, speaking and idle pictures ("hungry" stands where
"happy" used to: no jailer is happy). This reads the live Media Library, and for every warden and look with no
picture queues the missing half of the usual pair (persona_pairs.py): NSFW, and NOT NSFW tagged "clean".
Pictures already there, or already waiting in the queue, are not queued again, so it is safe to run twice.

Run on BIGBOX: Queue_Warden_Looks.bat, or
    python tools/queue_warden_looks.py [--table] [--dry] [--only nsfw|clean] [--look LOOK] [--server URL]
"""
import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import queue_persona_pairs as pairs  # noqa: E402  (also puts the project folder on the path)

LOOKS = ("angry", "sly", "hungry", "speaking", "idle")
MOODS = dict(pairs.MOODS, hungry="leaning in close to the iron bars with a hungry, predatory look, eyes fixed on the "
                                 "viewer, lips parted in a wolfish smile, the cell keys twisting slowly in one hand, "
                                 "as if this prisoner is the best thing brought in all month")
ACTIVE = ("waiting", "running", "cancelling")


def has_look(entry, look):
    """Whether a library item or queued job counts as this look."""
    roles, tags = entry.get("roles") or [], entry.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",")]
    if look == "hungry":
        return "hungry" in tags
    return look in roles and not (look == "idle" and "hungry" in tags)


def missing(wardens, items, jobs):
    """[(warden, look, "nsfw" or "clean")] with neither a picture nor a queued job."""
    have = [i for i in items if i.get("kind") == "persona" and i.get("enabled", True) and not i.get("missing")]
    have += [j for j in jobs if j.get("kind") == "persona" and j.get("status") in ACTIVE]
    out = []
    for cid in wardens:
        for look in LOOKS:
            mine = [e for e in have if e.get("subject") == cid and has_look(e, look)]
            for version in ("nsfw", "clean"):
                clean = version == "clean"
                if not any((e.get("nsfw") in (False, "no")) == clean for e in mine):
                    out.append((cid, look, version))
    return out


def table(wardens, names, todo):
    """The gaps as a grid: one row per warden, one column per look."""
    gaps = set(todo)
    row = "  {:26}" + "{:>9}" * len(LOOKS) + "{:>7}"
    out = [row.format("WARDEN", *LOOKS, "gaps")]
    for cid in sorted(wardens, key=lambda c: -sum(t[0] == c for t in todo)):
        cells = []
        for look in LOOKS:
            need = [v for v in ("nsfw", "clean") if (cid, look, v) in gaps]
            cells.append("both" if len(need) == 2 else need[0] if need else ".")
        out.append(row.format(names.get(cid, cid)[:25], *cells, sum(t[0] == cid for t in todo)))
    out.append(row.format("ALL WARDENS", *[sum(t[1] == look for t in todo) for look in LOOKS], len(todo)))
    return "\n".join(out)


def call(url, job=None):
    req = urllib.request.Request(url, data=json.dumps(job).encode("utf-8") if job else None,
                                 headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--only", choices=["nsfw", "clean"], default="")
    ap.add_argument("--dry", action="store_true", help="list what is missing and its prompt; queue nothing")
    ap.add_argument("--look", choices=LOOKS, default="", help="only this look")
    ap.add_argument("--table", action="store_true", help="show the gaps as a grid; queue nothing")
    a = ap.parse_args()
    server = a.server.rstrip("/")
    try:
        lib = call(server + "/api/admin/media/library")
        items, jobs = lib["items"], lib["jobs"]
    except Exception as e:                              # without the library there is no telling what is missing
        print("Could not read the Media Library at {}: {}\nNothing was queued.".format(server, e))
        return 1
    prompts, names = pairs.cast_prompts(server)
    wardens = sorted(k for k in prompts if k.startswith("warden_"))
    todo = [t for t in missing(wardens, items, jobs)
            if (not a.only or t[2] == a.only) and (not a.look or t[1] == a.look)]
    if a.table:
        print("\n" + table(wardens, names, todo))
        print("\n  both / nsfw / clean = that picture is missing and not queued.   . = covered")
        return 0
    if not todo:
        print("Nothing missing there (or it is already queued). Nothing to queue.")
        return 0
    ok = 0
    for cid, look, version in todo:
        base, mood = prompts[cid], MOODS[look]
        if len(base) < 20:
            print("{:20} has no portrait prompt; skipped".format(cid))
            continue
        prompt = pairs.nsfw_prompt(base, mood) if version == "nsfw" else pairs.clean_prompt(base, mood)
        if pairs.pp and cid in pairs.pp.LOOKS:
            prompt = pairs.pp.build(cid, "nude" if version == "nsfw" else "clean", mood, saved=base)
        job = {"kind": "persona", "subject": cid, "roles": ["idle" if look == "hungry" else look],
               "prompt": prompt[:6000], "aspect": "3:4", "count": 1, "nsfw": "yes" if version == "nsfw" else "no",
               "tags": "jail warden, " + look + (", clean" if version == "clean" else "")}
        if a.dry:
            print("\n== {} ({}) {} {}\n{}".format(cid, names.get(cid, ""), look, version.upper(), prompt))
            ok += 1
            continue
        try:
            res = call(server + "/api/admin/media/generate", job)
        except Exception as e:                          # the Pi is off, or Admin asked for a password
            res = {"ok": False, "error": str(e)}
        print("{:20} {:9} {:5} {}".format(cid, look, version,
                                          res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
        ok += bool(res.get("ok"))
    print("\n{} of {} jobs {}.".format(ok, len(todo), "shown; nothing queued" if a.dry
                                       else "queued. Watch them in Admin > Media Library (jobs)"))
    return 0 if ok == len(todo) else 1


if __name__ == "__main__":
    sys.exit(main())
