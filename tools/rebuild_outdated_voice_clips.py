"""Rebuild only outdated clips through the running game's Admin API.

Run on the game host. Default is a read-only preview; --apply records the clips.
The Windows batch launcher runs this over SSH on the Pi, without deploying code.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def request(server, route, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        server.rstrip("/") + "/api/admin/voice/clips" + route,
        data=data, headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
    with urllib.request.urlopen(req, timeout=120) as response:
        result = json.load(response)
    if not result.get("ok"):
        raise RuntimeError(result.get("error") or "The game refused the request.")
    return result


def rebuild(server, apply=False, limit=None):
    audit = request(server, "")
    stale = [c for c in audit["clips"] if c["status"] == "stale" and not c["binned"]]
    # The single-clip action cannot fill names into a changed wording template.
    skipped = [c for c in stale if c["names"] and "wording" in c["diffs"]]
    work = [c for c in stale if c not in skipped]
    if limit is not None:
        work = work[:limit]
    print("Outdated clips: {:,}. Selected: {:,}. Changed wording with names skipped: {:,}.".format(
        len(stale), len(work), len(skipped)), flush=True)
    chars = sum(c["chars"] for c in work)
    print("Up to {:,} text characters; existing replacement files are reused.".format(chars), flush=True)
    print("New recordings use Inworld credit. Old takes are kept in the Voice Clips Bin.", flush=True)
    if not apply:
        print("CHECK ONLY: no recordings or files changed. Use --apply to rebuild.", flush=True)
        return 0
    for i, clip in enumerate(work, 1):
        print("[{}/{}] {} / {} ({})".format(
            i, len(work), clip["persona"], clip["key"] or clip["id"], ", ".join(clip["diffs"])), flush=True)
        # Passing a key forces today's adult wording in the existing action, even for a family take.
        result = request(server, "/record", {"id": clip["id"]})
        print("  Saved: " + result["clip"], flush=True)
    after = request(server, "")
    remaining = after["totals"]["stale"]
    print("Finished: {:,} replaced; {:,} outdated clips remain. Refresh the Admin page.".format(
        len(work), remaining), flush=True)
    return 0 if not skipped else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", default=os.environ.get("SEATRADER_LOCAL_URL", "http://127.0.0.1:8775"))
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--limit", type=int, help="Replace at most this many outdated clips.")
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least 1")
    try:
        return rebuild(args.server, args.apply, args.limit)
    except (OSError, ValueError, RuntimeError, urllib.error.URLError) as exc:
        print("STOPPED: {}. Completed clips are kept; rerun to resume. "
              "If a request timed out, let it finish on the server before rerunning.".format(exc),
              file=sys.stderr, flush=True)
        return 1
    except KeyboardInterrupt:
        print("Stopped. Let the current server request finish before rerunning.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
