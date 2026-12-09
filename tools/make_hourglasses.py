"""Paint the /stats "Time at the table" sandglasses on the image farm and cut them out to transparent WebPs.

One base sandglass (Artwork/hourglass/base_*.png, rendered by imagegen on plain white) is the reference; Qwen Image
2.1 repaints it at five sand levels so every glass is the same object. Each render is lifted off its white
backdrop (only white connected to the frame edge goes, so the glass keeps its own highlights) and saved as
web/img/hourglass/glass-<level>.webp, where level is the share of the sand that has fallen: 0, 25, 50, 75, 100.

    python tools/make_hourglasses.py              render every level, then cut out
    python tools/make_hourglasses.py 50 75        render only those levels
    python tools/make_hourglasses.py --cut-only   cut out the renders already in Artwork/hourglass
"""
import glob
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import imagegen  # noqa: E402

ART = os.path.join(ROOT, "Artwork", "hourglass")
OUT = os.path.join(ROOT, "web", "img", "hourglass")
HEIGHT = 720

SAND = {
    0: "all of the sand is in the top bulb, filling it right up to the top; the bottom bulb is completely empty, "
       "clear glass; no sand is falling",
    25: "the top bulb is three-quarters full of sand; a thin stream of sand falls through the waist; a low heap of "
        "sand fills the bottom quarter of the lower bulb",
    50: "the top bulb is half full of sand; a thin stream of sand falls through the waist; the lower bulb is half "
        "full, the sand heaped in a soft mound",
    75: "only a small cone of sand is left at the bottom of the top bulb; a thin stream of sand falls through the "
        "waist; the lower bulb is three-quarters full of sand",
    100: "the top bulb is completely empty, clear glass; all of the sand lies in the bottom bulb, filling it nearly to "
         "the top; no sand is falling",
}
PROMPT = ("<image 1> is an antique ship's sandglass. Paint exactly the same sandglass: the same mahogany end plates "
          "with their brass inlay rings, the same three turned brass pillars, the same glass bulbs, the same brass "
          "collar and tarred cord at the waist, the same golden brass-coloured sand, the same straight-on front "
          "view, size, position and warm studio light. Change only the sand: {sand}. The whole sandglass in frame, "
          "isolated on a perfectly plain flat pure white background, no shadow, no table, no floor, no reflection, "
          "no text, no watermark.")
NEGATIVE = "text, watermark, shadow, table, floor, background scenery, people, hands, cropped, two hourglasses"


def render(levels):
    base = sorted(glob.glob(os.path.join(ART, "base_*.png")))
    if not base:
        sys.exit("No base sandglass in Artwork/hourglass (base_*.png).")
    for level in levels:
        data, seed = imagegen.generate_image(PROMPT.format(sand=SAND[level]), "hourglass_{}".format(level),
                                             832, 1248, negative=NEGATIVE, refs=(base[0],))
        path = os.path.join(ART, "level{:03d}_seed{}.png".format(level, seed))
        with open(path, "wb") as f:
            f.write(data)
        print("rendered", os.path.relpath(path, ROOT))


def cut_out(path, out_path, near=26.0):
    """Clear the white backdrop that touches the frame edge, with a soft one-pixel fringe."""
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    away = 255.0 - rgb.min(axis=2)          # how far a pixel is from white
    spread = rgb.max(axis=2) - rgb.min(axis=2)
    whiteish = (away < near) & (spread < 18)
    labels, _ = ndimage.label(whiteish)
    edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    backdrop = np.isin(labels, edge[edge > 0])
    fringe = ndimage.binary_dilation(backdrop, iterations=2) & ~backdrop
    alpha = np.where(backdrop, 0.0, 1.0)
    alpha[fringe] = np.clip(away[fringe] / (near * 2.2), 0.0, 1.0)
    a = alpha[..., None]
    color = np.where(a > 0.01, (rgb - (1.0 - a) * 255.0) / np.maximum(a, 0.01), 0.0)
    rgba = np.dstack([np.clip(color, 0, 255), alpha * 255.0]).astype(np.uint8)
    img = Image.fromarray(rgba, "RGBA")
    box = img.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if not box:
        raise SystemExit("Nothing left after the cut-out: " + path)
    img = img.crop(box)
    img = img.resize((round(img.width * HEIGHT / img.height), HEIGHT), Image.LANCZOS)
    img.save(out_path, "WEBP", quality=90, method=6)
    print("cut", os.path.relpath(out_path, ROOT), img.size)


def main():
    args = sys.argv[1:]
    levels = [int(a) for a in args if a.isdigit() and int(a) in SAND] or sorted(SAND)
    if "--cut-only" not in args:
        render(levels)
    os.makedirs(OUT, exist_ok=True)
    for level in levels:
        renders = sorted(glob.glob(os.path.join(ART, "level{:03d}_*.png".format(level))), key=os.path.getmtime)
        if renders:
            cut_out(renders[-1], os.path.join(OUT, "glass-{}.webp".format(level)))


if __name__ == "__main__":
    main()
