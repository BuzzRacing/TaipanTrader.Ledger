"""The Voyage Chronicle's poster paintings: the company on a quay with a port-to-ship gun battle behind them, the
picture that ends the story (28 Nov 2026).

Two shapes of the same cast, because cropping the wide one for a phone cuts off the outer figures: Scenes >
"Chronicle finale: wide" (30:17, for screens) and "Chronicle finale: tall" (13:28, for phones held upright). The
Chronicle prints one of four poster designs over them (web/chronicle.js POSTERS), so both leave open sky above the
heads for the lettering.

The Media Gallery recipe "Voyage Chronicle: the poster paintings" and Queue_Group_Shot.bat send a cast (cast keys,
left to right) with their job. The prompt is written here, and each persona's own picture from the Media Library goes
to the image farm as a reference (Qwen Image 2.1 reads them), so the faces stay their own. Taipan Trader paints the
clean poster only, of a mixed cast.

How many: in test paintings (28 Nov 2026) four and six women each came out themselves; eight lost one and shuffled
the rest. MAX is six.
"""
import persona_prompts_v2 as pp
import persona_sheet

SUBJECT, TALL = "finale", "finale_tall"
SHAPES = {SUBJECT: "30:17", TALL: "13:28"}          # imagegen.ASPECTS: 1920 x 1088 and 832 x 1792
TAGS = ["chronicle", "chronicle-finale"]
DEFAULT_CAST = ["narrator", "bosun", "comprador", "banker"]
MIN, MAX = 2, 6
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}

# Each persona's battle dress and weapon is on the Persona Sheet (field battle_clean). Anyone without one wears their
# own clothes and takes one of SPARE_ARMS. Taipan Trader paints the clean poster only.
SPARE_ARMS = ("a flintlock pistol in one hand", "a cutlass resting on one shoulder", "a long musket held across the hips",
              "a boarding axe at the side", "a brass spyglass and a pistol", "a lit slow match in one fist")
BATTLE = ("behind them a ferocious port-to-ship gun battle at dusk: a great three-masted 1860s ship and a red-sailed war "
          "junk trading broadsides close off the quay, huge orange muzzle flashes and fireballs, columns of water, burning "
          "sails, splintered timber and embers flying, rolling gunpowder smoke, dockside cannon firing")
STYLE = ("epic blockbuster movie publicity photograph for a glossy entertainment magazine, dramatic low camera angle, "
         "strong orange rim light from the explosions against deep teal shadows, cinematic contrast, razor-sharp faces, "
         "rich film colour")


def _composition(n, tall):
    if not tall:
        return ("a very wide long shot with an enormous open sky: the entire top 35 percent of the frame holds only smoke, "
                "sunset sky and distant mast tips, and {} heroes stand in a confident line in the lower 65 percent, full "
                "length, their boots at the bottom edge, centred").format(WORDS[n])
    if n == 2:
        rows = "both standing close, one half a step in front of the other"
    else:
        back = (n + 1) // 2
        rows = ("arranged in two rows as a compact pyramid: {} standing behind with their heads near the middle of the "
                "picture, {} in front of them crouching low on powder kegs").format(WORDS.get(back, "two"),
                                                                                    WORDS.get(n - back, "one"))
    return ("a very narrow tall upright poster, all {} heroes completely inside the frame with space at both side edges, "
            "{}, their boots at the bottom edge, the top 40 percent of the frame only sky, smoke, masts and fire"
            ).format(WORDS[n], rows)


class CastError(ValueError):
    pass


def _check(cfg, cast):
    chars = cfg.get("characters") or {}
    cast = [str(k) for k in cast or []]
    if not MIN <= len(cast) <= MAX:
        raise CastError("Choose {} to {} people for the group shot.".format(MIN, MAX))
    if len(set(cast)) != len(cast):
        raise CastError("Each person can stand in the group shot only once.")
    for key in cast:
        if key not in chars:
            raise CastError("{} is not in the cast.".format(key))
    return cast


def _identity(cfg, key):
    """Age and origin in a few words; the reference picture carries the face. Adults only."""
    c = cfg["characters"][key]
    if key in pp.LOOKS:
        ident = pp.LOOKS[key]["who"].format(adult=pp.ADULT).split(", ")[0]
    else:
        age = c.get("age")
        if not isinstance(age, int) or age < 18:
            raise CastError("{} needs an adult age on the cast card first.".format(c.get("name") or key))
        ident = "{} person (age {})".format(pp.ADULT, age)
    if pp.ADULT not in ident or "(age " not in ident:
        raise CastError("{} needs an adult age in the portrait wording.".format(c.get("name") or key))
    return ident[3:] if ident.startswith("An ") else ident


def prompt(cfg, cast, clean=True, mood="", tall=False):
    """The poster prompt. Taipan Trader: always the clean poster, whatever `clean` says."""
    cast = _check(cfg, cast)
    people = []
    for n, key in enumerate(cast, 1):
        wear = (persona_sheet.SHEETS.get(key) or {}).get("battle_clean")
        if not wear:
            look = pp.LOOKS.get(key)
            costume = look["clean"] if look else "period clothes"
            wear = "{}, trousers and boots, {}".format(costume, SPARE_ARMS[(n - 1) % len(SPARE_ARMS)])
        ident = _identity(cfg, key)
        who = "woman" if " woman (age" in ident else "man" if " man (age" in ident else "person"
        people.append("the {} from <image {}>, an {}, wearing {}".format(who, n, ident, wear))
    parts = [
        _composition(len(cast), tall),
        "exactly {} people{}: {}".format(WORDS[len(cast)], "" if tall else ", from left to right", "; ".join(people)),
        "keep the face, age, hair and build of each person exactly as in their reference picture",
        "fierce confident expressions looking straight into the camera",
        BATTLE, STYLE,
        "elegant fully dressed styling",
        str(mood or "").strip()[:400],
    ]
    return ", ".join(p for p in parts if p)[:6000]


def reference_urls(cfg, items, cast):
    """One clothed picture of each persona, in order: a profile picture if there is one, then any picture, then the
    cast portrait."""
    cast = _check(cfg, cast)
    out = []
    for key in cast:
        mine = [i for i in items if i.get("kind") == "persona" and i.get("subject") == key and i.get("type") == "image"
                and i.get("enabled", True) and "wallpaper" not in i.get("roles", [])
                and "master-shot" not in i.get("tags", [])]
        clothed = [i for i in mine if not i.get("nsfw")]
        profile = [i for i in clothed if "portrait" in i.get("roles", [])]
        url = next((i["url"] for i in profile + clothed), None) or cfg["characters"][key].get("portrait")
        if not url:
            raise CastError("{} has no picture to paint from yet.".format(cfg["characters"][key].get("name") or key))
        out.append(url)
    return out
