"""Fill missing Table compositions using the game's existing AI-farm queue and Media Library."""
import argparse
import json
from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
import live_sheets  # noqa: E402  (also puts the game folder on the path)
import persona_sheet  # noqa: E402

TABLE_DIRECTION = ("period-correct materials and dress, salt-dark teak, oxblood silk, antique brass, imperial jade, "
                   "ivory, warm lantern light against cool sea light, head and hands fully in frame, generous headroom")


def scene(place):
    return dict(look="clean", mode="family", place=place, direction=TABLE_DIRECTION)


def jobs():
    gm = "the croupier-auctioneer mistress of a trading game aboard an 1860 ship, knees-up portrait, "
    return [
        ("persona", "gamemaster", ["wallpaper", "speaking"], "table-host", "3:4",
         scene(gm + "at the head of the captain's gaming table, signaling the start of play with a gloved hand")),
        ("persona", "gamemaster", ["sly"], "table-sly", "3:4",
         scene(gm + "leaning one gloved hand on the teak table, eyebrow raised at the viewer, poised to unveil a wager")),
        ("persona", "gamemaster", ["happy"], "table-happy", "3:4",
         scene(gm + "with a delighted cutting smile, presenting a fan of sealed House orders to a successful captain")),
        ("persona", "narrator", ["storm"], "table-storm", "3:4",
         scene("gripping a wet brass rail and black logbook, brass chronometer, rain and wind on the quarterdeck, "
               "defiant steady gaze, knees-up portrait")),
        ("persona", "bosun", ["angry", "speaking"], "table-angry", "3:4",
         scene("fierce delighted grin beside a smoking brass cannon, slow match in one hand, powder marks on her sleeves, "
               "knees-up portrait")),
        ("scene", "loading", ["background"], "table-cabin", "16:9",
         "The sumptuous stern cabin of an 1860 China Seas merchant clipper, no people, broad polished dark "
         "teak gaming table in the foreground, rich jade and oxblood silk at its edges, antique brass lanterns, "
         "stern windows revealing cold moonlit sea and rigging, restrained carved cabinetry, quiet dark centre "
         "for a separate game board, cinematic depth, no map or board painted into the picture"),
    ]


def request(server, path, body=None):
    req = urllib.request.Request(server + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--server", required=True)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    server = args.server.rstrip("/")
    live_sheets.use(server)
    library = request(server, "/api/info")["media"]["items"]
    receipts = []
    for kind, subject, roles, tag, aspect, brief in jobs():
        if any(tag in item.get("g", []) for item in library.get(kind, {}).get(subject, [])):
            print(tag + ": gallery already has this composition")
            continue
        job = dict(kind=kind, subject=subject, roles=roles, tags="table-story, " + tag, aspect=aspect, nsfw="no", count=1)
        if kind == "persona":
            job["selection"] = brief
            if args.dry:
                job["prompt"] = persona_sheet.compose(subject, **{k: brief[k] for k in ("look", "place", "direction")})
        else:
            job["prompt"] = brief + ", " + TABLE_DIRECTION
        result = {"ok": True, "dry": True} if args.dry else request(server, "/api/admin/media/generate", job)
        receipts.append({"tag": tag, "job": job, "result": result})
        print(tag + ": " + json.dumps(result, ensure_ascii=True))
        if not result.get("ok"):
            raise SystemExit("The farm queue rejected " + tag)
    if not args.dry:
        path = Path(__file__).resolve().parents[1] / "design" / "table-concepts-v01" / "farm-queue.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(receipts, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
