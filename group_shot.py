"""The Voyage Chronicle's group shot: the company on the dock, the picture that ends the story (28 Nov 2026).

The Media Gallery recipe "Voyage Chronicle: the group shot" and Queue_Group_Shot.bat send a cast (cast keys, left
to right) with their job. The prompt is written here, and each woman's own picture from the Media Library goes to
the image farm as a reference (Qwen Image 2.1 reads them), so the faces stay hers. The pictures are filed under
Scenes > "Chronicle finale: the group shot"; the Chronicle shows one of them after the books close.

How many: in test paintings (28 Nov 2026) four and six women each came out themselves; eight lost one and shuffled
the rest. MAX is six.
"""
import persona_prompts_v2 as pp

SUBJECT = "finale"
TAGS = ["chronicle", "chronicle-finale"]
DEFAULT_CAST = ["narrator", "bosun", "comprador", "banker"]
MIN, MAX = 2, 6
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}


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


def prompt(cfg, cast, clean, mood=""):
    cast = _check(cfg, cast)
    women = []
    for n, key in enumerate(cast, 1):
        look = pp.LOOKS.get(key)
        wear = look["clean" if clean else "sultry_v1"] if look else "her own period costume"
        women.append("the woman from <image {}>, an {}, wearing {}, with a long skirt or trousers".format(
            n, _identity(cfg, key), wear))
    parts = [
        "A glamorous cinematic promotional photograph for a television drama, a wide group shot of exactly {} women "
        "standing together on a weathered wooden dock, seen from the knees up, each face clear and well lit, from "
        "left to right: {}".format(WORDS[len(cast)], "; ".join(women)),
        "keep the face, age, hair and build of each woman exactly as in her reference picture",
        "confident varied poses, standing close with shoulders slightly overlapping, warm assured smiles to the camera",
        "behind them a great 1860s three-masted sailing ship moored at the dock, porters unloading tea chests and silk "
        "bales down the gangway, cranes, rigging and stacked cargo",
        "golden sunset light on the water, a palette of deep oxblood, aged brass and lacquer black, rich film colour",
        "elegant fully dressed styling" if clean else "sultry glamour styling",
        str(mood or "").strip()[:400],
        "16:9",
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
