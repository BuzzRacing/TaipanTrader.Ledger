"""The port faces: each port's Market keeper, Ship master, Mayor and Tax lady (17 Nov 2026).

The Ship master speaks (29 Nov 2026): she has a name and an Inworld voice here, and in her port she reads the
shipwright's lines over her own pictures, so whoever is shown is whoever is heard. Clear her voice and Tang
Wai-lin speaks there instead, with Tang's own pictures. The Mayor is a full member of the cast (mayor_cast.py):
her entry here is made from her cast card, for the picture prompts, and what is written below for her is only the
shipped wording. The Market keeper and the Tax lady are pictures only: the cast speaks for them. Their pictures are filed under Ports
in the Media Gallery, with the role as the picture's use. A real mix of heritage, age, build and hair, so no two
ports paint the same face. These cards are the one list of these women: none of them is a card in the cast.

Since 28 Nov 2026 this is the one place they are written (it was a table inside web/media-admin.js). Each can be
edited on her card under Admin > Cast & Voices; the saved wording is cfg["port_faces"][port][role].
"""
import re

ROLES = (("keeper", "Market keeper"), ("shipmaster", "Ship master"), ("mayor", "Mayor"), ("taxlady", "Tax lady"))
# (key, label, help). The role prompt in the Media Gallery adds her props and setting.
FIELDS = (
    ("who", "Who she is", "Her build, heritage and age in one phrase, ending with her age: \"... woman of 38\"."),
    ("hair", "Hair", ""),
    ("dress", "Dress", "What she wears."),
    ("dress_clean", "Dress: clean", "The same outfit buttoned up, for family screens. Left empty, her dress is reworded for the clean picture."),
)
MAX = 400
# The roles that speak, and what their cards hold besides the look.
SPEAKS = ("shipmaster",)
VOICE_FIELDS = ("name", "voice_id", "delivery")
VOICE_RE = re.compile(r"^[\w.:\-/]{0,120}$")
_TITLES = {"mayor": "Mayor of {} & Keeper of the Harbour Watch", "shipmaster": "Ship Master of {} & Queen of the Slips"}
_RATES = {"mayor": 0.94, "shipmaster": 1.0}
# Her colour on the screens while she speaks; a port added in Admin takes the plain one.
_COLORS = {
    "mayor": {"hongkong": "#b8862b", "shanghai": "#5f86a8", "foochow": "#4e7a52", "nagasaki": "#7a4e86",
              "manila": "#a8452f", "saigon": "#8a5a7a", "bangkok": "#c79a2e", "singapore": "#9a3f2a",
              "batavia": "#6a7f3a", "calcutta": "#5a4a8a"},
    "shipmaster": {"hongkong": "#4a6f8a", "shanghai": "#3f6a94", "foochow": "#3f7a6a", "nagasaki": "#4f5f86",
                   "manila": "#3a7a80", "saigon": "#4a5a90", "bangkok": "#3a8a7a", "singapore": "#3f6f7f",
                   "batavia": "#527a94", "calcutta": "#4a4f8a"},
}
# A port added in Admin has no faces written for it yet: each starts as this.
BLANK = {"who": "woman in her thirties", "hair": "glossy black hair pinned with jade and gold",
         "dress": "a close-fitting embroidered oxblood silk jacket open very low exposing a lot of her skin",
         "dress_clean": ""}

FACES = {
    "hongkong": {
        "keeper": {
            "who": "petite, slender Hakka Chinese woman of 26 with a heart-shaped face",
            "hair": "glossy black hair coiled in twin buns bound with red silk cord",
            "dress": "a close-fitting oxblood silk jacket with gold frogging, unbuttoned low exposing her skin",
        },
        "shipmaster": {
            "name": "Graça Nhambe", "voice_id": "Olivia",
            "delivery": "low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
            "who": "tall, powerfully muscular Black Mozambican-Portuguese woman of 38 raised in Macau, deep brown skin, broad strong shoulders",
            "hair": "close-cropped natural hair under a gold-braided black tricorn",
            "dress": "a fitted black lacquer naval coat with oxblood silk lining worn open over a loose sheer white blouse, sleeves pushed up over sculpted forearms",
        },
        "mayor": {
            "name": "Madam Ho Kam-lin", "voice_id": "Serene",
            "delivery": "slow, rich and amused, a Cantonese matriarch who has never once been hurried",
            "who": "heavyset, full-figured, deeply glamorous Cantonese matriarch of 58 with a soft double chin and shrewd eyes",
            "hair": "silver-streaked black hair swept up with gold pins",
            "dress": "a voluminous imperial-jade brocade robe falling open over a gold-embroidered bodice",
        },
        "taxlady": {
            "who": "curvy, freckled Irish woman of 31 with green eyes",
            "hair": "a riot of copper-red curls barely pinned up",
            "dress": "a fitted black lacquer waistcoat over a loose ivory sheer silk blouse slipping off one shoulder exposing a lot of skin",
        },
    },
    "shanghai": {
        "keeper": {
            "who": "full-figured, voluptuous Ningbo Chinese woman of 44 with a round, rosy face",
            "hair": "black hair in a lacquered bun with gold hairpins",
            "dress": "a snug peony-red silk jacket straining across her bosom, top frog buttons left undone",
        },
        "shipmaster": {
            "name": "Harnam Kaur", "voice_id": "Anjali",
            "delivery": "low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
            "who": "tall, broad-shouldered, athletic Punjabi Sikh woman of 35 with a strong jaw and kohl-dark eyes",
            "hair": "a long thick black braid over one shoulder and a steel kara on her wrist",
            "dress": "a fitted saffron-and-black naval coat open over a close silk kurti",
        },
        "mayor": {
            "name": "Fru Ingrid Sjöberg", "voice_id": "Lore",
            "delivery": "cool, level and precise, a Swedish lilt with frost on it",
            "who": "statuesque, curvaceous Swedish woman of 45 with ice-blue eyes",
            "hair": "ash-blonde hair in a crown braid with loose tendrils",
            "dress": "a very low-cut midnight-blue velvet gown with bare shoulders exposing a lot of her skin, under a black lacquer captain's coat",
        },
        "taxlady": {
            "who": "slender, elegant Korean woman of 29 with a long neck and cool gaze",
            "hair": "black hair in a low chignon held by a silver binyeo pin",
            "dress": "a short cropped jeogori jacket in plum silk untied and open exposing her skin, over a high-waisted crimson skirt, bare collarbones",
        },
    },
    "nagasaki": {
        "keeper": {
            "who": "soft, full-figured, matronly Japanese woman of 52 with laughing eyes and fine smile lines",
            "hair": "greying hair in a marumage with tortoiseshell combs",
            "dress": "an indigo kimono worn loose and low off both shoulders exposing a lot of her skin, obi tied carelessly",
        },
        "shipmaster": {
            "name": "Ishida Kiku", "voice_id": "Minji",
            "delivery": "low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
            "who": "lean, wiry, hard-muscled Japanese woman of 33 with a thin scar on one cheek",
            "hair": "black hair pulled into a high warrior's topknot",
            "dress": "a black lacquer coat over a loosely wrapped dark kimono open to the sternum exposing a lot of her skin",
        },
        "mayor": {
            "name": "Sono van Leeuwen", "voice_id": "Katrien",
            "delivery": "soft, exact and courteous, every word placed like a stone in a garden",
            "who": "striking Dutch-Japanese Eurasian woman of 40 with hazel eyes and a slim, curvy figure",
            "hair": "honey-brown hair swept up Dutch-fashion with a jade comb",
            "dress": "a Dejima-merchant gown of ivory silk with a very deep neckline exposing a lot of her skin, under a black lacquer coat",
        },
        "taxlady": {
            "who": "curvy, buxom African-American woman of 34, a New Bedford whaler's widow, rich dark brown skin and full lips",
            "hair": "hair wrapped high in an oxblood silk headscarf, gold hoops in her ears",
            "dress": "a fitted black waistcoat over a loose white blouse falling off one shoulder exposing a lot of skin and most of her breast and she doesn't mind you looking",
        },
    },
    "manila": {
        "keeper": {
            "who": "petite, curvy Tagalog Filipina of 24 with warm brown skin and dimples",
            "hair": "long loose black hair tucked with sampaguita flowers",
            "dress": "a sheer piña-fibre baro blouse over an opened low bodice exposing her skin, and a bright saya skirt",
        },
        "shipmaster": {
            "name": "Putli Amina", "voice_id": "Deborah",
            "delivery": "low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
            "who": "muscular, sun-browned Tausug Moro woman of 41, a famed corsair, with fierce dark eyes",
            "hair": "hair bound under a patterned headwrap with a gold pin",
            "dress": "a fitted black jacket open over a wet wrapped silk breastcloth highlighting her nipples",
        },
        "mayor": {
            "name": "Doña Consolación Ybarra", "voice_id": "Matilde",
            "delivery": "grand, rolling and theatrical, a Manila grand dame holding court",
            "who": "heavyset, imposing Spanish-Filipina mestiza grand dame of 62 with a commanding bosom and a wicked smile",
            "hair": "silver hair under a tall tortoiseshell comb and black lace mantilla",
            "dress": "a black lace off-shoulder gown with a very deep neckline exposing her skin, and a crimson sash",
        },
        "taxlady": {
            "who": "slender, sharp-featured Chinese-Filipina mestiza of 30",
            "hair": "a long black braid wound with gold thread",
            "dress": "a fitted embroidered kimona blouse unbuttoned very low exposing her skin, over a striped saya",
        },
    },
    "saigon": {
        "keeper": {
            "who": "slender, graceful Vietnamese woman of 28 with a long elegant neck",
            "hair": "long black hair wound into a black velvet khăn vấn turban",
            "dress": "a close-fitting silk áo tấc gown of deep teal with the collar and gown opened deep down to her waist exposing a lot of her skin, side slits to the hip,",
        },
        "shipmaster": {
            "name": "Aminata Diop", "voice_id": "Victoria",
            "delivery": "low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
            "who": "tall, powerfully built Senegalese woman of 36 with very dark skin and high cheekbones",
            "hair": "intricate braids under a madras-check headtie",
            "dress": "a French naval coat with gold epaulettes worn open over bare skin and a wrapped indigo breastcloth with her nipples poking through",
        },
        "mayor": {
            "name": "Madame Solange Perrault", "voice_id": "Marta",
            "delivery": "low, unhurried and French, as if every sentence were a confidence",
            "who": "plump, voluptuous French woman of 50 with a sensual mouth and knowing eyes",
            "hair": "strawberry-blonde curls going silver, piled high",
            "dress": "a low-cut violet silk gown exposing a lot of her skin and the tops of her breasts, with a laced corset and a tricolour sash",
        },
        "taxlady": {
            "who": "curvy, sun-gold Khmer woman of 33 with full lips",
            "hair": "short cropped black hair in the Khmer fashion and gold earrings",
            "dress": "a wrapped silk sampot and a fitted short jacket open over a wet sheer breastcloth and her nipples poking",
        },
    },
    "bangkok": {
        "keeper": {
            "who": "heavy, round-faced, jolly Teochew-Thai woman of 47 with a generous figure",
            "hair": "black hair in a neat bun with a jasmine sprig",
            "dress": "a loose silk blouse slipping off one round shoulder exposing a lot of her skin, over a pha nung wrap",
        },
        "shipmaster": {
            "name": "Che Siti Mayang", "voice_id": "Wendy",
            "delivery": "low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
            "who": "athletic, hard-bodied Malay woman of 31 with sun-browned skin",
            "hair": "black hair in a tight knot under a songket headcloth",
            "dress": "a short fitted baju jacket open over a dirty, wet and ripped breastcloth exposing a lot of her skin, sarong hitched to the knee",
        },
        "mayor": {
            "name": "Khun Ying Saowapha", "voice_id": "Maricel",
            "delivery": "quiet, formal and very sure, a court lady who never repeats herself",
            "who": "wiry, sharp-featured Siamese noblewoman of 55 with fine lines and steel in her eyes",
            "hair": "short cropped grey hair in the old court style",
            "dress": "a gold-threaded sabai draped over one bare shoulder exposing a lot of her skin, and heavy gold court jewellery",
        },
        "taxlady": {
            "who": "voluptuous Gujarati woman of 37 with a gold nose ring and kohl-lined eyes",
            "hair": "long oiled black hair in a thick plait",
            "dress": "a vivid bandhani silk sari draped low exposing a lot of her skin, over a short fitted choli, bare midriff",
        },
    },
    "singapore": {
        "keeper": {
            "who": "full-figured, soft-curved Peranakan Nyonya of 39 with a coy smile",
            "hair": "black hair in a sanggul bun with gold kerosang pins",
            "dress": "a sheer lace-embroidered kebaya exposing a lot of her skin, over a close batik sarong",
        },
        "shipmaster": {
            "name": "Daeng Sitti", "voice_id": "Shu",
            "delivery": "low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
            "who": "sinewy, scarred, sun-darkened Bugis sea-captain of 43",
            "hair": "long black hair tied back with a red cord",
            "dress": "a fitted black coat open over a dirty and ripped silk breastcloth exposing a lot of her skin",
        },
        "mayor": {
            "name": "Mrs. Meenakshi Sundaram", "voice_id": "Anjali",
            "delivery": "deep, warm and commanding, Indian English with a laugh held just behind it",
            "who": "heavyset, voluptuous Tamil woman of 49 with dark skin, a gold nose ring and commanding eyes",
            "hair": "long black hair in a jasmine-wound plait",
            "dress": "a deep crimson Kanchipuram silk sari draped low over exposing a lot of her skin, a short sheer white blouse, heavy gold temple jewellery",
        },
        "taxlady": {
            "who": "tall, slender Swahili woman of 32 from Zanzibar with deep brown skin and an elegant neck",
            "hair": "hair wrapped in a bright kanga headwrap, gold coins at her brow",
            "dress": "a fitted black waistcoat over a loose white blouse open low exposing a lot of her skin and she likes you looking at her",
        },
    },
    "batavia": {
        "keeper": {
            "who": "slender, golden-skinned Javanese woman of 30 with almond eyes",
            "hair": "black hair in a konde bun ringed with melati jasmine",
            "dress": "a sheer kebaya of pale rose opened very low exposing a lot of her skin, over a close batik kain",
        },
        "shipmaster": {
            "name": "Grietje Brouwer", "voice_id": "Johanna",
            "delivery": "low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
            "who": "big-boned, muscular, sun-reddened Dutch woman of 37 with forearms like a stevedore's",
            "hair": "a heavy flaxen-blonde braid",
            "dress": "a VOC-blue coat open over a deeply unlaced linen shirt exposing a lot of her skin, sleeves rolled",
        },
        "mayor": {
            "name": "Njonja Wilhelmina de Roos", "voice_id": "Tamara",
            "delivery": "comfortable, sly and motherly, Dutch vowels and a long memory",
            "who": "plump, comfortable Indo (Dutch-Javanese) matriarch of 60 with a sly smile",
            "hair": "grey hair in a neat bun with a gold pin",
            "dress": "a white lace kebaya exposing a lot of her skin and breasts, over a batik sarong, a gold chain heavy on her bosom",
        },
        "taxlady": {
            "who": "curvy Malagasy woman of 28 with dark brown skin and wide-set eyes",
            "hair": "tight curls pinned up in small knots",
            "dress": "a fitted black bodice and a lamba shawl slipping from her shoulders exposing a lot of her skin",
        },
    },
    "calcutta": {
        "keeper": {
            "who": "plump, curvy Bengali woman of 35 with large dark eyes",
            "hair": "long oiled black hair in a loose knot, sindoor in her parting",
            "dress": "a red-bordered white sari draped without a blouse in the old Bengal fashion exposing a lot of her skin, bare shoulder",
        },
        "shipmaster": {
            "name": "Zainab Sidi", "voice_id": "Sarah",
            "delivery": "low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
            "who": "tall, powerful Siddi (Afro-Indian) woman of 40 with very dark skin and broad shoulders",
            "hair": "short tight curls and a silver ring in one ear",
            "dress": "a black lacquer naval coat open over a dirty and ripped and bloody silk choli exposing a lot of her skin and she likes you looking at her breasts",
        },
        "mayor": {
            "name": "Rani Shyamasundari Debi", "voice_id": "Saanvi",
            "delivery": "slow, heavy-lidded and regal, a widow who weighs each word before she spends it",
            "who": "heavyset, imposing Bengali zamindar's widow of 64 with a heavy-lidded, appraising stare",
            "hair": "white hair drawn back severely",
            "dress": "a fine white muslin sari draped over one bare shoulder exposing a lot of her skin, heavy gold bangles",
        },
        "taxlady": {
            "who": "slender Anglo-Indian woman of 27 with olive skin and grey eyes",
            "hair": "chestnut hair in a loose Victorian chignon",
            "dress": "a very low-cut emerald silk bodice exposing a lot of her skin, under a fitted black jacket",
        },
    },
    "foochow": {
        "keeper": {
            "who": "sun-browned, strong-armed Tanka boatwoman of 33 with a wide easy grin",
            "hair": "black hair under a woven bamboo hat tied with ribbons",
            "dress": "a faded blue jacket open over a sexy red breastcloth exposing a lot of her skin and rolled trousers",
        },
        "shipmaster": {
            "name": "Zheng A-mei", "voice_id": "Maisie",
            "delivery": "low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
            "who": "stocky, heavy, immensely strong Hoklo Chinese woman of 51 with a broken nose",
            "hair": "an iron-grey braid",
            "dress": "a black quilted jacket open over a dirty and ripped sheer breastcloth exposing a lot of her skin, sleeves torn off at the shoulders",
        },
        "mayor": {
            "name": "Mistress Morag Lindsay", "voice_id": "Winifred",
            "delivery": "warm, quick and dry, a Scots tea-trader who drives a hard bargain with a smile",
            "who": "full-figured, freckled Scottish woman of 42 from the tea trade",
            "hair": "flame-red hair loose down her back",
            "dress": "a tartan sash over a very low-cut black silk gown exposing a lot of her skin, and an open lacquer coat",
        },
        "taxlady": {
            "who": "curvy Hui Muslim Chinese woman of 36 with grey-green eyes",
            "hair": "hair under a dark silk cap and veil thrown back",
            "dress": "a close-fitting dark green silk jacket with the collar open and very low exposing a lot of her skin",
        },
    },
}


def carry_over(card, face, port):
    """A Mayor's new cast card takes whatever was written on her old Port faces card in place of the shipped words."""
    face = face if isinstance(face, dict) else {}
    shipped = FACES.get(port, {}).get("mayor", BLANK)
    for key, field in (("name", "name"), ("voice_id", "voice_id"), ("delivery", "delivery")):
        if face.get(key) and face[key] != shipped.get(key):
            card[field] = face[key]
    for key, field in (("who", "face"), ("dress", "sultry_plain"), ("dress_clean", "clean")):
        if face.get(key) and face[key] != shipped.get(key, ""):
            card["look"][field] = face[key]
    if face.get("hair") and face["hair"] != shipped.get("hair"):
        card["look"]["face"] = "{}, {}".format(card["look"]["face"], face["hair"])


def _from_card(card, default):
    """The Mayor's face as the picture prompts read it, from her cast card. A part of the card still worded as
    shipped keeps the shipped face wording."""
    import mayor_cast                       # it reads FACES, so not at the top
    look, port = card.get("look") or {}, card.get("home_port") or ""
    was = mayor_cast.sheet("mayor_" + port) if mayor_cast.port_of("mayor_" + port) else {}
    out = {k: default.get(k, "") for k, _l, _h in FIELDS}
    if (look.get("heritage"), look.get("face"), card.get("age")) != (was.get("heritage"), was.get("face"), was.get("age")):
        out["who"] = "{} of {}".format(look.get("heritage") or "woman", card.get("age"))
        out["hair"] = look.get("face") or ""
    if look.get("sultry_plain") and look["sultry_plain"] != was.get("sultry_plain"):
        out["dress"] = look["sultry_plain"]
    if look.get("clean") and look["clean"] != was.get("clean"):
        out["dress_clean"] = look["clean"]
    return out


def clean(cfg, errors=None):
    """Tidies cfg["port_faces"] in place: every port in the game has all four faces, each with every field."""
    saved = cfg.get("port_faces") if isinstance(cfg.get("port_faces"), dict) else {}
    out = {}
    for port in cfg.get("ports") or {}:
        mine = saved.get(port) if isinstance(saved.get(port), dict) else {}
        out[port] = {}
        for role, label in ROLES:
            face = mine.get(role) if isinstance(mine.get(role), dict) else {}
            default = FACES.get(port, {}).get(role, BLANK)
            card = (cfg.get("characters") or {}).get("mayor_" + port) if role == "mayor" else None
            if card:
                out[port][role] = {k: " ".join(str(v).split())[:MAX] for k, v in _from_card(card, default).items()}
                continue
            keys = [k for k, _l, _h in FIELDS] + (list(VOICE_FIELDS) if role in SPEAKS else [])
            out[port][role] = {k: " ".join(str(face[k] if k in face else default.get(k, "")).split())[:MAX]
                               for k in keys}
            if role in SPEAKS and not VOICE_RE.match(out[port][role]["voice_id"]):
                if errors is not None:
                    errors.append("Port faces / {} of {}: the voice ID has characters Inworld does not use".format(label, port))
                out[port][role]["voice_id"] = ""
    cfg["port_faces"] = out


def speaker(cfg, cid):
    """The cast entry of a port's own Mayor or Ship master ("mayor_<port>", "shipmaster_<port>"), made from her
    card, or None: not one of them, or her voice has been cleared."""
    role, _sep, port = str(cid or "").partition("_")
    if role not in SPEAKS:
        return None
    face = ((cfg.get("port_faces") or {}).get(port) or {}).get(role) or {}
    if not face.get("voice_id"):
        return None
    where = ((cfg.get("ports") or {}).get(port) or {}).get("name") or port
    return {"name": face.get("name") or "{} of {}".format(dict(ROLES)[role], where),
            "title": _TITLES[role].format(where), "voice_id": face["voice_id"], "speaking_rate": _RATES[role],
            "delivery": face.get("delivery") or "", "color": _COLORS[role].get(port, "#75664f"),
            "brand_link": "", "portrait": "", "portrait_video": "", "home_port": port}


def speakers(cfg):
    """{cast key: entry} for every port woman who has a voice."""
    found = ((role + "_" + port, speaker(cfg, role + "_" + port))
             for port in cfg.get("port_faces") or {} for role in SPEAKS)
    return {cid: c for cid, c in found if c}
