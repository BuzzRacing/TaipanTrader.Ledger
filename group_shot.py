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
# Harbor Activity's closing picture (8 Dec 2026): the same kind of ensemble shot, in several versions the page picks
# from at random. Each version is a wide and a tall Scene, "stats_<version>" and "stats_<version>_tall".
# "front": what the front row of the tall picture does ("tall_rows" replaces the two rows outright); "look": where the
# company looks; "style": the kind of photograph, when it is not the posed publicity shot.
STATS = {
    "backstage": {
        "cast": ["bookkeeper", "pirate", "narrator", "gamemaster", "bookmaker", "crier"],
        "who": "leading players",
        "space": "lofty dark fly space", "above": "rigging, hanging curtains and warm haze",
        "tall_above": "rigging, curtains and warm haze",
        "line": "stand together in a loose confident line in the lower 70 percent, full length, shoulders touching, centred",
        "front": "sitting on sea chests",
        "look": "a company of stars about to go on together, some arm in arm, sly knowing smiles, all looking straight "
                "into the camera",
        "place": "in the wings backstage at a grand gaslit 1860 playhouse on the Hong Kong waterfront moments before the "
                 "curtain rises: towering crimson velvet stage curtains, a blaze of warm footlight glow spilling through "
                 "the gap behind them, rope rigging and sandbags, painted harbour scenery flats, costume rails, sea chests "
                 "and gas lamps, the hush and electric anticipation of opening night",
        "light": "strong golden rim light from the footlights through the curtain gap against deep teal and crimson shadows",
    },
    "dock": {
        "cast": ["bosun", "comprador", "shipwright", "customs", "lender", "taxlady"],
        "who": "leading players",
        "space": "lofty open sky", "above": "morning sky, rigging, furled sails and mast tops",
        "line": "stand together in a loose confident line in the lower 70 percent, full length, centred, as the crew "
                "works around them",
        "front": "sitting on cargo crates",
        "look": "the stars of the voyage ready to begin, squared up and eager, some with a hand on a hip or a rail, all "
                "looking straight into the camera",
        "place": "outside on a busy 1860 Hong Kong wharf at first light as a voyage is about to begin: a tall three-masted "
                 "merchant ship moored behind them with sails being loosed, male sailors and stevedores in the background "
                 "hauling lines, rolling barrels and swinging cargo nets aboard, crates, tea chests and coiled ropes on "
                 "the stone quay, gulls, harbour water and green hills beyond",
        "light": "low golden sunrise light raking across the quay, sea mist in the distance, deep teal shadows",
    },
    "lunch": {
        "cast": ["agent", "banker", "gamemaster", "crier", "comprador", "bookkeeper"],
        "who": "leading players",
        "space": "lofty space", "above": "the canvas awning, rigging and hazy midday sky",
        "line": "sit around a long trestle table in the lower 70 percent, seen whole from the waist up, centred",
        "tall_rows": "seated around the end of a trestle table, three on the far side facing us and three on the near "
                     "side turned to them, all leaning in",
        "look": "a candid behind-the-scenes moment on a lunch break between takes, everyone's eyes on her food or on "
                "each other: eating from tin plates and rice bowls, passing bread and teapots, laughing mid-story, one "
                "reading the newspaper, chatting, relaxed and unposed, caught unawares",
        "style": "candid behind-the-scenes set photograph for a glossy entertainment magazine, documentary style, "
                 "eye-level camera, natural moment",
        "place": "on the dock set of a big 1860 period film production during the midday break: a long trestle table "
                 "under a canvas awning on the quay, enamel mugs, teapots, dumplings, noodles, bread and fruit, folding "
                 "camp chairs, a moored tall ship and stacked cargo crates behind them",
        "light": "warm dappled midday light through the canvas awning, soft bounce light on the faces, gentle shadows",
    },
}
STATS_SUBJECTS = {}                                    # subject: (version, tall)
for _v in STATS:
    STATS_SUBJECTS["stats_" + _v], STATS_SUBJECTS["stats_{}_tall".format(_v)] = (_v, False), (_v, True)
BACKSTAGE, BACKSTAGE_TALL = "stats_backstage", "stats_backstage_tall"
BACKSTAGE_CAST = STATS["backstage"]["cast"]
SHAPES = {SUBJECT: "30:17", TALL: "13:28"}          # imagegen.ASPECTS: 1920 x 1088 and 832 x 1792
SHAPES.update({k: "13:28" if tall else "30:17" for k, (_v, tall) in STATS_SUBJECTS.items()})
TALLS = (TALL,) + tuple(k for k, (_v, tall) in STATS_SUBJECTS.items() if tall)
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


def _composition(n, tall, scene=None):
    if not tall:
        if scene:
            return ("a very wide long shot with {} above: the top 30 percent of the frame holds only {}, and {} "
                    "{} {}").format(scene["space"], scene["above"], WORDS[n], scene["who"], scene["line"])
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
    if scene:
        rows = scene.get("tall_rows") or rows.replace("crouching low on powder kegs", scene["front"])
        return ("a very narrow tall upright poster, all {} {} completely inside the frame with space at both side "
                "edges, {}, the top 35 percent of the frame only {}").format(WORDS[n], scene["who"], rows,
                                                                    scene.get("tall_above") or scene["above"])
    return ("a very narrow tall upright poster, all {} heroes completely inside the frame with space at both side edges, "
            "{}, their boots at the bottom edge, the top 40 percent of the frame only sky, smoke, masts and fire"
            ).format(WORDS[n], rows)


def tags_for(subject):
    version = (STATS_SUBJECTS.get(subject) or ("",))[0]
    return ["stats", "stats-" + version] if version else list(TAGS)


SAYS = {"backstage": "backstage before the curtain", "dock": "the crew on the dock, ready to sail",
        "lunch": "a candid lunch break"}


def scenes():
    """Every group-shot Scene for the Media Gallery's recipes: its shape, tags and a line saying what it is."""
    out = {}
    for subject, aspect in SHAPES.items():
        version, tall = STATS_SUBJECTS.get(subject) or ("", subject == TALL)
        what = "Harbor Activity, " + SAYS[version] if version else "Chronicle poster, battle on the quay"
        out[subject] = {"aspect": aspect, "tags": tags_for(subject),
                        "say": "{}: {}".format("Tall phone picture" if tall else "Wide picture", what)}
    return out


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


def prompt(cfg, cast, clean=True, mood="", subject=SUBJECT):
    """The poster prompt. Taipan Trader: always the clean poster, whatever `clean` says."""
    cast = _check(cfg, cast)
    tall = subject in TALLS
    if subject in STATS_SUBJECTS:
        return _stats(cfg, cast, mood, *STATS_SUBJECTS[subject])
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


def _stats(cfg, cast, mood, version, tall):
    """One of Harbor Activity's company pictures (STATS): everyday clean looks from the Persona Sheets, no weapons."""
    scene = STATS[version]
    people = []
    for n, key in enumerate(cast, 1):
        wear = (persona_sheet.SHEETS.get(key) or {}).get("clean")
        if not wear:
            look = pp.LOOKS.get(key)
            wear = look["clean"] if look else "period clothes"
        ident = _identity(cfg, key)
        who = "woman" if " woman (age" in ident else "man" if " man (age" in ident else "person"
        people.append("the {} from <image {}>, an {}, wearing {}".format(who, n, ident, wear))
    parts = [
        _composition(len(cast), tall, scene),
        "exactly {} people{}: {}".format(WORDS[len(cast)], "" if tall else ", from left to right", "; ".join(people)),
        "keep the face, age, hair and build of each person exactly as in their reference picture",
        scene["look"],
        scene["place"],
        "{}, {}, cinematic contrast, razor-sharp faces, rich film colour".format(
            scene.get("style") or "epic blockbuster movie publicity photograph for a glossy entertainment magazine, an "
                                  "ensemble cast portrait on set, dramatic low camera angle", scene["light"]),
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
