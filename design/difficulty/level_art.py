"""Render the lobby level-card backgrounds: three personas x clean/adult, painted from each one's portrait."""
import io
import os
import sys

sys.path.insert(0, "D:/SeaTrader")
import imagegen  # noqa: E402
from PIL import Image  # noqa: E402

OUT = "D:/SeaTrader/web/mockups/difficulty-art"
os.makedirs(OUT, exist_ok=True)

FRAME = ("Wide cinematic banner composition: she stands in the RIGHT third of the frame, seen from the thighs up, "
         "turned slightly toward the left; the LEFT two thirds are open scenery with no people, calm dark tones, "
         "low detail, room for text. She is the woman in <image 1>, same face, same hair, same age. "
         "Strictly 1860s: wooden ships and stone godowns only, no modern buildings or skyline. Romanticized 1860 China Seas oil-painting glamour, rich warm lantern-and-brass palette, painterly, "
         "soft vignette, no text, no lettering, she is the only person in the picture.")

SPOTS = {
    "calm": {
        "ref": "portrait-crier-4195e5dd.webp",
        "scene": "Tilly Marsh, an unmistakably adult English woman (age 29) with auburn hair, the harbour crier, on a "
                 "sun-warmed Hong Kong quay at golden hour; glassy flat sea, junks at rest with sails furled, a gull "
                 "on a bollard, a brass handbell hanging idle from her wrist, relaxed and smiling lazily.",
        "clean": "Freckled face, green eyes, wavy auburn hair under a small black cocked hat. She wears a modest high-necked long-sleeved ivory Victorian blouse buttoned to the chin, a closed tobacco-leather jacket over it and an ankle-length oxblood skirt with no slit, standing straight with both boots on the quay, cheerful and fully dressed.",
        "adult": "Completely topless in the heat, no corset, no jacket, no blouse, her clothes shed in a heap on the bollard, bare breasts shown openly, wearing only her oxblood skirt and a small cocked hat, playful vintage-centerfold styling.",
    },
    "trade": {
        "ref": "portrait-comprador-923b711d.webp",
        "scene": "Lau Siu-wah, an unmistakably adult Cantonese woman (age 45), full-figured comprador, at the open "
                 "doors of a godown on a busy wharf; a fair breeze fills the sails of trading clippers on the "
                 "water behind, tea chests and silk bales, an abacus on a crate, shrewd confident smile.",
        "clean": "She wears a fitted storm-blue Qing-era jacket with a high mandarin collar, every jade fastening closed to the throat, long sleeves, jade bangle, fully and modestly dressed.",
        "adult": "Completely topless, her storm-blue jacket slipped from her shoulders to her elbows, bare breasts shown openly, jade bangle and trousers, sensual and amused, vintage-centerfold styling.",
    },
    "typhoon": {
        "ref": "portrait-pirate-de5e688f.webp",
        "scene": "Admiral Li Yue, an unmistakably adult Cantonese woman (age 48), pirate queen, on the stern of a "
                 "great war junk in a typhoon at night; black heaving sea, torn sails, rain lashing sideways, "
                 "lightning far off to the left, lantern light from below, a single white peony on the rail, "
                 "coldly calm amid the storm.",
        "clean": "She wears a high-collared dark quilted silk robe closed and buttoned to the throat over sculpted leather armour, long sleeves, oxblood sash tied tight, pinned hair whipping loose, fully and modestly dressed, nothing exposed.",
        "adult": "Completely topless and rain-soaked, her dark silk robe torn open and pulled back off her shoulders, bare breasts shown openly, oxblood sash and leather armour skirt, vintage-centerfold styling.",
    },
}

want = sys.argv[1:] or [f"{k}-{v}" for k in SPOTS for v in ("clean", "adult")]
for job in want:
    key, version = job.split("-")
    s = SPOTS[key]
    prompt = " ".join([s["scene"], s[version], FRAME])
    ref = os.path.join("D:/SeaTrader/web/uploads", s["ref"])
    refs = () if job == "calm-clean" else (ref,)
    if not refs:
        prompt = prompt.replace("She is the woman in <image 1>, same face, same hair, same age. ", "")
    print(job, "rendering...", flush=True)
    neg = ("text, watermark, extra people, crowd, modern buildings, skyscrapers, skyline"
           + (", nudity, nude, topless, exposed breasts, nipples, cleavage, open robe, lingerie, corset, slit skirt, bare legs" if version == "clean"
              else ", corset, jacket, blouse, covered chest"))
    data, seed = imagegen.generate_image(prompt, f"seatrader/level-{job}", 1536, 640, negative=neg, refs=refs)
    img = Image.open(io.BytesIO(data)).convert("RGB")
    path = os.path.join(OUT, f"{job}.webp")
    img.save(path, "WEBP", quality=86)
    print(job, "saved", path, img.size, "seed", seed, flush=True)
