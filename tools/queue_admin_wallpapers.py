"""Queue vivid wallpaper alternatives for all seven Web Admin rooms.

Run Queue_Admin_Wallpapers.bat [--server URL] [--deck game] [--count 2] [--dry].
Uses SEATRADER_SERVER or server_address.txt, otherwise the local game server.
In Media Gallery > Scenes > Admin wallpaper: (room), make a picture Primary
to choose it. Keep role background and tags admin-wallpaper, admin-<deck>.
Disabling a picture removes it from consideration. Existing art is kept.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import persona_sheet
from queue_admin_persona_headers import SCENES
import live_sheets

ACTION = {
    "game": "She flourishes the jade pencil with a delighted, conspiratorial smile as a gust lifts the register pages; behind her racing junks heel under full sail across sparkling turquoise water.",
    "identity": "She laughs triumphantly over a freshly balanced ledger, quill lifted; loose receipts spiral in a sea breeze, gold coins catch the light and sapphire harbour reflections dance across her desk.",
    "rules": "She snaps a customs seal onto a manifest with a fierce amused smile; wind catches her coat, rain beads glitter and a shaft of sunshine breaks through violet storm clouds over the customs quay.",
    "system": "She proudly sweeps brass dividers toward a magnificent new teak hull; curls of golden sawdust fly, workers raise a sail in the distance and brilliant jade water sparkles beyond the shipyard.",
    "signal": "She eagerly raises her brass spyglass as a fleet arrives; bright pennants whip overhead, sea spray glitters around the watchtower and golden sunbeams blaze across cobalt water.",
    "company": "She rings her hand bell with an infectious grin, a fresh broadsheet lifted in her other hand; papers flutter from the lively printing room into lantern light and a bustling harbour festival glows beyond.",
    "log": "She looks up from the ship's log with a daring smile as the stern cabin rolls; charts lift in the wind, brass instruments gleam and luminous teal waves burst into spray beyond the open windows.",
}
STYLE = (
    " Wide 16:9 cinematic historical game painting, China Seas circa 1860. "
    "One unmistakably adult woman, fully dressed, lively expressive face, energetic natural pose. "
    "Place her head and upper body on the right, face at 77 percent across, with generous headroom. "
    "Keep the left 40 percent softly shaded and uncluttered for dashboard controls. "
    "Vibrant imperial jade, luminous turquoise, rich sapphire and warm molten gold highlights, "
    "bold directional sunlight, sparkling reflections, wind, depth and tactile silk and teak. "
    "Keep her face bright and readable, saturated colour without muddy brown haze. "
    "Coherent perspective, credible period materials, original character, no lettering, logos, borders or modern objects."
)


def default_server():
    address = os.environ.get("SEATRADER_SERVER", "").strip()
    path = ROOT / "server_address.txt"
    if not address and path.exists():
        address = path.read_text(encoding="utf-8-sig").strip()
    if not address:
        return "http://127.0.0.1:8765"
    if "://" not in address:
        if ":" not in address and (address == "localhost" or all(c in "0123456789." for c in address)):
            address += ":8765"
        address = "http://" + address
    return address.rstrip("/")


def job(deck, count):
    who = SCENES[deck][0]
    prompt = "{}. Fully dressed in {}. {}{}".format(
        persona_sheet.scene_who(who), persona_sheet.SHEETS[who]["clean"], ACTION[deck], STYLE)
    return {"kind": "scene", "subject": "admin_" + deck, "roles": ["background"],
            "tags": "admin-wallpaper, admin-" + deck, "prompt": prompt, "aspect": "16:9",
            "count": count, "nsfw": "no"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", default=default_server())
    parser.add_argument("--deck", choices=SCENES)
    parser.add_argument("--count", type=int, choices=range(1, 9), default=2)
    parser.add_argument("--dry", action="store_true", help="Print jobs without contacting the server or farm.")
    args = parser.parse_args()
    server = args.server.rstrip("/")
    if not args.dry and live_sheets.use(server) is None:
        print("No jobs queued: could not read the live cast cards.", file=sys.stderr)
        return 1
    failed = 0
    for deck in [args.deck] if args.deck else SCENES:
        body = job(deck, args.count)
        if args.dry:
            print(json.dumps(body, ensure_ascii=True))
            continue
        req = urllib.request.Request(server + "/api/admin/media/generate", json.dumps(body).encode("utf-8"),
                                     {"Content-Type": "application/json", "X-SeaTrader": "admin"})
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.load(response)
            if not result.get("ok"):
                raise ValueError(result.get("error", "Server rejected the job"))
            print("{}: {}".format(deck, result.get("msg", "queued")))
        except (OSError, ValueError) as exc:
            failed += 1
            print("{} FAILED: {}".format(deck, exc), file=sys.stderr)
    print("Review in Media Gallery > Scenes > Admin wallpaper: (room). Make Primary to select.")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
