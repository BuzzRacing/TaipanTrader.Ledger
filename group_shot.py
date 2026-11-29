"""The Voyage Chronicle's poster paintings: the company on a quay with a port-to-ship gun battle behind them, the
picture that ends the story (28 Nov 2026).

Two shapes of the same cast, because cropping the wide one for a phone cuts off the outer women: Scenes >
"Chronicle finale: wide" (30:17, for screens) and "Chronicle finale: tall" (13:28, for phones held upright). The
Chronicle prints one of four poster designs over them (web/chronicle.js POSTERS), so both leave open sky above the
heads for the lettering.

The Media Gallery recipe "Voyage Chronicle: the poster paintings" and Queue_Group_Shot.bat send a cast (cast keys,
left to right) with their job. The prompt is written here, and each woman's own picture from the Media Library goes
to the image farm as a reference (Qwen Image 2.1 reads them), so the faces stay hers.

How many: in test paintings (28 Nov 2026) four and six women each came out themselves; eight lost one and shuffled
the rest. MAX is six.
"""
import persona_prompts_v2 as pp

SUBJECT, TALL = "finale", "finale_tall"
SHAPES = {SUBJECT: "30:17", TALL: "13:28"}          # imagegen.ASPECTS: 1920 x 1088 and 832 x 1792
TAGS = ["chronicle", "chronicle-finale"]
DEFAULT_CAST = ["narrator", "bosun", "comprador", "banker"]
MIN, MAX = 2, 6
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}

# Each woman's battle dress and weapon: (sultry, clean). Anyone not listed wears her own costume from
# persona_prompts_v2 and takes one of SPARE_ARMS.
BATTLE_DRESS = {
    "narrator": ("a long lacquer-black frock coat swept back by the blast over an ivory corset and oxblood sash, dark "
                 "trousers and tall boots, a smoking flintlock pistol held low in one hand",
                 "a long lacquer-black frock coat buttoned over an ivory high-collared blouse, oxblood sash, black tricorn, "
                 "dark trousers and tall boots, a smoking flintlock pistol held low in one hand"),
    "bosun": ("a tobacco-leather corset over an unlaced linen shirt with rolled sleeves, leather breeches and boots, a "
              "cutlass over her shoulder and a burning slow match in her fist, powder smudges",
              "a tobacco-leather waistcoat buttoned over a high-collared linen shirt with rolled sleeves, leather breeches "
              "and boots, a cutlass over her shoulder and a burning slow match in her fist, powder smudges"),
    "comprador": ("a storm-blue Qing-era jacket with jade fastenings loosened at the neck, dark silk trousers and boots, a "
                  "long musket held across her hips",
                  "a storm-blue Qing-era jacket with jade fastenings buttoned to the collar, dark silk trousers and boots, a "
                  "long musket held across her hips"),
    "banker": ("a severe black leather greatcoat open over a burgundy silk corset, leather gloves, spectacles, dark "
               "trousers and boots, a pistol raised beside her shoulder",
               "a severe black leather greatcoat over a high-necked burgundy silk blouse, leather gloves, spectacles, dark "
               "trousers and boots, a pistol raised beside her shoulder"),
}
SPARE_ARMS = ("a flintlock pistol in her hand", "a cutlass resting on her shoulder", "a long musket across her hips",
              "a boarding axe at her side", "a brass spyglass and a pistol", "a lit slow match in her fist")
BATTLE = ("behind them a ferocious port-to-ship gun battle at dusk: a great three-masted 1860s ship and a red-sailed war "
          "junk trading broadsides close off the quay, huge orange muzzle flashes and fireballs, columns of water, burning "
          "sails, splintered timber and embers flying, rolling gunpowder smoke, dockside cannon firing")
STYLE = ("epic blockbuster movie publicity photograph for a glossy entertainment magazine, dramatic low camera angle, "
         "strong orange rim light from the explosions against deep teal shadows, cinematic contrast, razor-sharp faces, "
         "rich film colour")


def _composition(n, tall):
    if not tall:
        return ("a very wide long shot with an enormous open sky: the entire top 35 percent of the frame holds only smoke, "
                "sunset sky and distant mast tips, and {} heroines stand in a confident line in the lower 65 percent, full "
                "length, their boots at the bottom edge, centred").format(WORDS[n])
    if n == 2:
        rows = "both standing close, one half a step in front of the other"
    else:
        back = (n + 1) // 2
        rows = ("arranged in two rows as a compact pyramid: {} standing behind with their heads near the middle of the "
                "picture, {} in front of them crouching low on powder kegs").format(WORDS.get(back, "two"),
                                                                                    WORDS.get(n - back, "one woman"))
    return ("a very narrow tall phone poster, all {} heroines completely inside the frame with space at both side edges, "
            "{}, their boots at the bottom edge, the top 40 percent of the frame only sky, smoke, masts and fire"
            ).format(WORDS[n], rows)


class CastError(ValueError):
    pass


def _check(cfg, cast):
    chars = cfg.get("characters") or {}
    cast = [str(k) for k in cast or []]
    if not MIN <= len(cast) <= MAX:
        raise CastError("Choose {} to {} women for the group shot.".format(MIN, MAX))
    if len(set(cast)) != len(cast):
        raise CastError("Each woman can stand in the group shot only once.")
    for key in cast:
        if key not in chars:
            raise CastError("{} is not in the cast.".format(key))
    return cast


def _identity(cfg, key):
    """Her age and origin in a few words; the reference picture carries her face. Adults only."""
    c = cfg["characters"][key]
    if key in pp.LOOKS:
        ident = pp.identity_from_prompt(key, c.get("portrait_prompt")) or pp.LOOKS[key]["who"].format(adult=pp.ADULT)
        ident = ident.split(", ")[0]
    else:
        age = c.get("age")
        if not isinstance(age, int) or age < 18:
            raise CastError("{} needs an adult age on her cast card first.".format(c.get("name") or key))
        ident = "{} woman (age {})".format(pp.ADULT, age)
    if pp.ADULT not in ident or "(age " not in ident:
        raise CastError("{} needs an adult age in her portrait wording.".format(c.get("name") or key))
    return ident[3:] if ident.startswith("An ") else ident


def prompt(cfg, cast, clean, mood="", tall=False):
    cast = _check(cfg, cast)
    women = []
    for n, key in enumerate(cast, 1):
        if key in BATTLE_DRESS:
            wear = BATTLE_DRESS[key][1 if clean else 0]
        else:
            look = pp.LOOKS.get(key)
            costume = look["clean" if clean else "sultry_v1"] if look else "her own period costume"
            wear = "{}, trousers and boots, {}".format(costume, SPARE_ARMS[(n - 1) % len(SPARE_ARMS)])
        women.append("the woman from <image {}>, an {}, wearing {}".format(n, _identity(cfg, key), wear))
    parts = [
        _composition(len(cast), tall),
        "exactly {} women{}: {}".format(WORDS[len(cast)], "" if tall else ", from left to right", "; ".join(women)),
        "keep the face, age, hair and build of each woman exactly as in her reference picture",
        "fierce confident expressions looking straight into the camera",
        BATTLE, STYLE,
        "elegant fully dressed styling" if clean else "sultry glamour styling",
        str(mood or "").strip()[:400],
    ]
    return ", ".join(p for p in parts if p)[:6000]


def reference_urls(cfg, items, cast):
    """One picture of each woman, in order: a clothed profile picture if she has one, then any clothed picture, then
    her cast portrait."""
    cast = _check(cfg, cast)
    out = []
    for key in cast:
        mine = [i for i in items if i.get("kind") == "persona" and i.get("subject") == key and i.get("type") == "image"
                and i.get("enabled", True) and "wallpaper" not in i.get("roles", [])
                and "master-shot" not in i.get("tags", [])]
        clothed = [i for i in mine if not i.get("nsfw")]
        profile = [i for i in clothed if "portrait" in i.get("roles", [])]
        url = next((i["url"] for i in profile + clothed), None) \
            or cfg["characters"][key].get("portrait") or next((i["url"] for i in mine), None)
        if not url:
            raise CastError("{} has no picture to paint her from yet.".format(cfg["characters"][key].get("name") or key))
        out.append(url)
    return out
