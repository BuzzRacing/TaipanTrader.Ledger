"""Render the admin deck headers through SeaTrader's configured ComfyUI farm."""

import argparse
from io import BytesIO
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import imagegen
import persona_sheet
sys.path.insert(0, str(ROOT / "tools"))
import live_sheets

OUTPUT = ROOT / "web" / "assets" / "branding"
# deck: (who, what she is doing and where). Her face and her clean costume come from her Persona Sheet.
SCENES = {
    "game": ("taxlady", "She looks up from marking the harbour register with a jade-topped pencil. Hong Kong wharf "
                        "office, amber oil lanterns and red-sailed junks in cool blue dusk beyond the window."),
    "identity": ("bookkeeper", "She reviews an open crimson ledger and holds a quill in ink-stained fingers. Amber "
                               "lamplight, purple dusk, a lacquer desk and jade seal."),
    "rules": ("customs", "She inspects a ship's manifest beside a sealing press in the Shanghai customs office, rain "
                         "outside."),
    "system": ("shipwright", "She checks a teak half-hull model with brass dividers in the yard office, golden "
                             "sawdust in the light."),
    "signal": ("mayor", "She holds a brass spyglass at the rail of the harbour watchtower, signal flags and a brass "
                        "lantern beside her, the anchorage full of junks at blue dusk beyond."),
    "company": ("crier", "She reads aloud from a fresh broadsheet in the gazette room, a hand bell by her hip, type "
                         "cases and a printing press in warm lamplight, plum-dark shadows."),
    "log": ("narrator", "She writes in a great black ship's log at the chart table of a stern cabin, brass dividers "
                        "and rolled charts about her, a lantern lit, deep teal night through the stern windows."),
}


def scene(deck):
    key, doing = SCENES[deck]
    return "{}. Fully dressed in {}. {}".format(persona_sheet.scene_who(key), persona_sheet.SHEETS[key]["clean"], doing)


STYLE = (
    " Wide 16:9 cinematic environment portrait, China Seas circa 1860. The single woman fills the right half "
    "of the image, head to waist, her face at the 77 percent horizontal mark with room above her head. "
    "The left 45 percent is quiet near-black lacquer and soft shadow, with no object or figure in that area. "
    "Keep the right edge richly colored and lit, with warm antique brass and deep blue or jade shadows. "
    "Premium historical game concept art with credible period materials and natural mature faces, no lettering, "
    "no logo, no graphical frame, no modern objects."
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deck", choices=SCENES, help="Render just this deck. Defaults to every room's keeper.")
    parser.add_argument("--dry", action="store_true", help="Print the planned outputs and prompts.")
    parser.add_argument("--server", default="", help="Read the cast cards from this game (e.g. the Pi). "
                                                     "Left out, the sheets in this folder are used.")
    args = parser.parse_args()
    if args.server:
        live_sheets.use(args.server)
    decks = [args.deck] if args.deck else SCENES
    if not args.dry:
        try:
            from PIL import Image
        except ImportError:
            parser.exit(1, "Pillow is required to export the headers. Install it with python -m pip install Pillow.\n")

    failed = False
    for deck in decks:
        stem = f"admin-persona-{deck}-v01"
        path = OUTPUT / f"{stem}.webp"
        prompt = scene(deck) + STYLE
        if args.dry:
            print(f"{path.name}\n{prompt}\n")
            continue
        if path.exists():
            print(f"Already exists: {path.name}")
            continue
        print(f"Rendering {deck} on the image farm...")
        try:
            data, seed = imagegen.generate_image(prompt, f"seatrader/{stem}", *imagegen.ASPECTS["16:9"])
            with Image.open(BytesIO(data)) as source, BytesIO() as output:
                source.convert("RGB").save(output, format="WEBP", quality=85)
                with path.open("xb") as target:
                    target.write(output.getvalue())
            print(f"Saved {path.name} ({path.stat().st_size:,} bytes, seed {seed})")
        except (imagegen.ImageGenError, OSError) as exc:
            print(f"{deck} failed: {exc}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
