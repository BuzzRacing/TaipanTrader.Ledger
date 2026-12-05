"""Paint the keeper pictures at the top of each Admin room (web/assets/branding/admin-persona-<room>-v01.webp)
through Taipan Trader's configured ComfyUI farm. Each keeper is painted from his or her Persona Sheet, always in
the clean wardrobe. Taipan's customs inspector, shipwright and town crier are men, so their rooms need Taipan's
own pictures; Queue_Admin_Keepers.bat paints just those three.

    python tools/queue_admin_persona_headers.py [--deck rules --deck system ...] [--replace] [--server URL] [--dry]
"""

import argparse
from io import BytesIO
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import cast  # noqa: E402
import imagegen  # noqa: E402
import persona_sheet  # noqa: E402
sys.path.insert(0, str(ROOT / "tools"))
import live_sheets  # noqa: E402

OUTPUT = ROOT / "web" / "assets" / "branding"
MEN_ROOMS = ("rules", "system", "company")   # rooms whose keeper is a man in Taipan Trader
# room: (who, what they are doing and where). Face and clean costume come from the Persona Sheet.
SCENES = {
    "game": ("taxlady", "{He} looks up from marking the harbour register with a jade-topped pencil. Hong Kong wharf "
                        "office, amber oil lanterns and red-sailed junks in cool blue dusk beyond the window."),
    "identity": ("bookkeeper", "{He} reviews an open ledger bound in blue cloth and holds a quill in ink-stained "
                               "fingers. Lamplight, blue-and-white porcelain on the shelf, a lacquer desk and jade seal."),
    "rules": ("customs", "{He} inspects a ship's manifest beside a brass sealing press in the Shanghai customs office, "
                         "rain on the windows and the customs quay beyond."),
    "system": ("shipwright", "{He} checks a teak half-hull model with brass dividers in the yard office, golden "
                             "sawdust in the light and a junk on the slip outside."),
    "signal": ("mayor", "{He} holds a brass spyglass at the rail of the harbour watchtower, signal flags and a brass "
                        "lantern beside {him}, the anchorage full of junks at blue dusk beyond."),
    "company": ("crier", "{He} reads aloud from a fresh broadsheet in the gazette room, a hand bell at {his} hip, "
                         "type cases and a printing press in warm lamplight."),
    "log": ("narrator", "{He} writes in a great black ship's log at the chart table of a stern cabin, brass dividers "
                        "and rolled charts about {him}, a lantern lit, deep teal night through the stern windows."),
}


def words(who):
    """He/him/his or she/her/her for this keeper, as Taipan Trader casts them."""
    man = who in cast.MEN
    return {"He": "He" if man else "She", "him": "him" if man else "her", "his": "his" if man else "her",
            "one": "man" if man else "woman"}


def doing(deck, text=None):
    who = SCENES[deck][0]
    return (text or SCENES[deck][1]).format(**words(who))


def scene(deck):
    who = SCENES[deck][0]
    return "{}. Fully dressed in {}. {}".format(persona_sheet.scene_who(who), persona_sheet.SHEETS[who]["clean"],
                                                doing(deck))


STYLE = (
    " Wide 16:9 cinematic environment portrait, China Seas circa 1860. The single {one} fills the right half "
    "of the image, head to waist, face at the 77 percent horizontal mark with room above the head. "
    "The left 45 percent is quiet deep indigo shadow, with no object or figure in that area. "
    "Keep the right edge richly coloured and lit: jade, porcelain blue and white, warm brass highlights. "
    "Premium historical game concept art, family-friendly, credible period materials and natural mature faces, "
    "no lettering, no logo, no graphical frame, no modern objects."
)


def prompt(deck):
    return scene(deck) + STYLE.format(**words(SCENES[deck][0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deck", action="append", choices=SCENES,
                        help="Paint just this room (repeat for more). Defaults to every room.")
    parser.add_argument("--replace", action="store_true", help="Paint over a room's picture that already exists.")
    parser.add_argument("--dry", action="store_true", help="Print the planned outputs and prompts.")
    parser.add_argument("--server", default="", help="Read the cast cards from this game (e.g. "
                                                     "http://127.0.0.1:8775). Left out, the sheets here are used.")
    args = parser.parse_args()
    if args.server:
        live_sheets.use(args.server)
    decks = args.deck or list(SCENES)
    if not args.dry:
        try:
            from PIL import Image
        except ImportError:
            parser.exit(1, "Pillow is required to export the headers. Install it with python -m pip install Pillow.\n")

    failed = False
    for deck in decks:
        stem = f"admin-persona-{deck}-v01"
        path = OUTPUT / f"{stem}.webp"
        text = prompt(deck)
        if args.dry:
            print(f"{path.name}\n{text}\n")
            continue
        if path.exists() and not args.replace:
            print(f"Already exists: {path.name} (add --replace to paint it again)")
            continue
        print(f"Painting the {deck} room's keeper on the image farm...")
        try:
            data, seed = imagegen.generate_image(text, f"taipantrader/{stem}", *imagegen.ASPECTS["16:9"])
            with Image.open(BytesIO(data)) as source, BytesIO() as output:
                source.convert("RGB").save(output, format="WEBP", quality=85)
                path.write_bytes(output.getvalue())
            print(f"Saved {path.name} ({path.stat().st_size:,} bytes, seed {seed})")
        except (imagegen.ImageGenError, OSError) as exc:
            print(f"{deck} failed: {exc}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
