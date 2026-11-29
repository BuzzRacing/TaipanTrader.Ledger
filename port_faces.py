"""The port faces: each port's Market keeper, Ship master, Mayor and Tax lady (17 Nov 2026).

They are pictures only. The cast speaks for them: the Mayor's voice over each port's own Mayor picture, the
shipwright's over its Ship master, and so on. Their pictures are filed under Ports in the Media Gallery, with the
role as the picture's use. A real mix of heritage, age, build and hair, so no two ports paint the same face.

Since 28 Nov 2026 this is the one place they are written (it was a table inside web/media-admin.js). Each can be
edited on her card under Admin > Cast & Voices; the saved wording is cfg["port_faces"][port][role].
Taipan Trader: every face is written fully dressed. "dress" is the only outfit; "dress_clean" is kept for the shared
field list and is never needed.
"""
ROLES = (("keeper", "Market keeper"), ("shipmaster", "Ship master"), ("mayor", "Mayor"), ("taxlady", "Tax lady"))
# (key, label, help). The role prompt in the Media Gallery adds her props and setting.
FIELDS = (
    ("who", "Who she is", "Her build, heritage and age in one phrase, ending with her age: \"... woman of 38\"."),
    ("hair", "Hair", ""),
    ("dress", "Dress", "What she wears."),
    ("dress_clean", "Dress: clean", "The same outfit buttoned up, for family screens. Left empty, her dress is reworded for the clean picture."),
)
MAX = 400
# A port added in Admin has no faces written for it yet: each starts as this.
BLANK = {"who": "woman in her thirties", "hair": "glossy black hair pinned with jade and gold",
         "dress": "a close-fitting embroidered oxblood silk jacket buttoned to the collar",
         "dress_clean": ""}

FACES = {
    "hongkong": {
        "keeper": {
            "who": "petite, slender Hakka Chinese woman of 26 with a heart-shaped face",
            "hair": "glossy black hair coiled in twin buns bound with red silk cord",
            "dress": "a close-fitting oxblood silk jacket with gold frogging, buttoned to the collar",
        },
        "shipmaster": {
            "who": "tall, powerfully muscular Black Mozambican-Portuguese woman of 38 raised in Macau, deep brown skin, broad strong shoulders",
            "hair": "close-cropped natural hair under a gold-braided black tricorn",
            "dress": "a fitted black lacquer naval coat with oxblood silk lining over a white high-collared blouse, sleeves pushed up over strong forearms",
        },
        "mayor": {
            "who": "heavyset, full-figured Cantonese matriarch of 58 with a soft double chin and shrewd eyes",
            "hair": "silver-streaked black hair swept up with gold pins",
            "dress": "a voluminous imperial-jade brocade robe closed over a gold-embroidered high-necked bodice",
        },
        "taxlady": {
            "who": "freckled Irish woman of 31 with green eyes",
            "hair": "a riot of copper-red curls barely pinned up",
            "dress": "a fitted black lacquer waistcoat buttoned over an ivory silk blouse with a high collar",
        },
    },
    "shanghai": {
        "keeper": {
            "who": "stout, Ningbo Chinese woman of 44 with a round, rosy face",
            "hair": "black hair in a lacquered bun with gold hairpins",
            "dress": "a peony-red silk jacket with every frog button fastened to the collar",
        },
        "shipmaster": {
            "who": "tall, broad-shouldered, athletic Punjabi Sikh woman of 35 with a strong jaw and kohl-dark eyes",
            "hair": "a long thick black braid over one shoulder and a steel kara on her wrist",
            "dress": "a fitted saffron-and-black naval coat buttoned over a silk kurti",
        },
        "mayor": {
            "who": "statuesque Swedish woman of 45 with ice-blue eyes",
            "hair": "ash-blonde hair in a crown braid with loose tendrils",
            "dress": "a high-necked midnight-blue velvet gown with long sleeves, under a black lacquer captain's coat",
        },
        "taxlady": {
            "who": "slender, elegant Korean woman of 29 with a long neck and cool gaze",
            "hair": "black hair in a low chignon held by a silver binyeo pin",
            "dress": "a plum silk jeogori jacket neatly tied, over a high-waisted crimson skirt",
        },
    },
    "nagasaki": {
        "keeper": {
            "who": "soft, matronly Japanese woman of 52 with laughing eyes and fine smile lines",
            "hair": "greying hair in a marumage with tortoiseshell combs",
            "dress": "an indigo kimono worn neatly closed at the collar, obi tied with care",
        },
        "shipmaster": {
            "who": "lean, wiry, hard-muscled Japanese woman of 33 with a thin scar on one cheek",
            "hair": "black hair pulled into a high warrior's topknot",
            "dress": "a black lacquer coat over a dark kimono wrapped closed at the throat",
        },
        "mayor": {
            "who": "striking Dutch-Japanese Eurasian woman of 40 with hazel eyes and a slim, figure",
            "hair": "honey-brown hair swept up Dutch-fashion with a jade comb",
            "dress": "a Dejima-merchant gown of ivory silk with a high lace collar, under a black lacquer coat",
        },
        "taxlady": {
            "who": "African-American woman of 34, a New Bedford whaler's widow, rich dark brown skin",
            "hair": "hair wrapped high in an oxblood silk headscarf, gold hoops in her ears",
            "dress": "a fitted black waistcoat buttoned over a white high-collared blouse",
        },
    },
    "manila": {
        "keeper": {
            "who": "petite Tagalog Filipina of 24 with warm brown skin and dimples",
            "hair": "long loose black hair tucked with sampaguita flowers",
            "dress": "an embroidered pina-fibre baro blouse over a closed bodice, and a bright saya skirt",
        },
        "shipmaster": {
            "who": "muscular, sun-browned Tausug Moro woman of 41, a famed corsair, with fierce dark eyes",
            "hair": "hair bound under a patterned headwrap with a gold pin",
            "dress": "a fitted black jacket buttoned over a wrapped silk tunic",
        },
        "mayor": {
            "who": "heavyset, imposing Spanish-Filipina mestiza grand dame of 62 with a wicked smile",
            "hair": "silver hair under a tall tortoiseshell comb and black lace mantilla",
            "dress": "a high-necked black lace gown with long sleeves and a crimson sash",
        },
        "taxlady": {
            "who": "slender, sharp-featured Chinese-Filipina mestiza of 30",
            "hair": "a long black braid wound with gold thread",
            "dress": "a fitted embroidered kimona blouse buttoned to the collar, over a striped saya",
        },
    },
    "saigon": {
        "keeper": {
            "who": "slender, graceful Vietnamese woman of 28 with a long elegant neck",
            "hair": "long black hair wound into a black velvet khăn vấn turban",
            "dress": "a close-fitting silk ao tac gown of deep teal with a high mandarin collar",
        },
        "shipmaster": {
            "who": "tall, powerfully built Senegalese woman of 36 with very dark skin and high cheekbones",
            "hair": "intricate braids under a madras-check headtie",
            "dress": "a French naval coat with gold epaulettes buttoned over an indigo tunic",
        },
        "mayor": {
            "who": "plump French woman of 50 with knowing eyes",
            "hair": "strawberry-blonde curls going silver, piled high",
            "dress": "a violet silk gown with a high lace collar and long sleeves, and a tricolour sash",
        },
        "taxlady": {
            "who": "sun-gold Khmer woman of 33",
            "hair": "short cropped black hair in the Khmer fashion and gold earrings",
            "dress": "a wrapped silk sampot and a fitted jacket buttoned to the throat",
        },
    },
    "bangkok": {
        "keeper": {
            "who": "heavy, round-faced, jolly Teochew-Thai woman of 47 with a generous figure",
            "hair": "black hair in a neat bun with a jasmine sprig",
            "dress": "a silk blouse buttoned high, over a pha nung wrap",
        },
        "shipmaster": {
            "who": "athletic Malay woman of 31 with sun-browned skin",
            "hair": "black hair in a tight knot under a songket headcloth",
            "dress": "a short fitted baju jacket buttoned over a cotton tunic, sarong hitched to the knee",
        },
        "mayor": {
            "who": "wiry, sharp-featured Siamese noblewoman of 55 with fine lines and steel in her eyes",
            "hair": "short cropped grey hair in the old court style",
            "dress": "a gold-threaded silk jacket buttoned high under a draped sabai, and heavy gold court jewellery",
        },
        "taxlady": {
            "who": "Gujarati woman of 37 with a gold nose ring and kohl-lined eyes",
            "hair": "long oiled black hair in a thick plait",
            "dress": "a vivid bandhani silk sari draped modestly over a long-sleeved, high-necked blouse",
        },
    },
    "singapore": {
        "keeper": {
            "who": "round-faced Peranakan Nyonya of 39 with a coy smile",
            "hair": "black hair in a sanggul bun with gold kerosang pins",
            "dress": "a lace-embroidered kebaya pinned closed with gold brooches, over a batik sarong",
        },
        "shipmaster": {
            "who": "sinewy, scarred, sun-darkened Bugis sea-captain of 43",
            "hair": "long black hair tied back with a red cord",
            "dress": "a fitted black coat buttoned over a plain linen shirt",
        },
        "mayor": {
            "who": "heavyset Tamil woman of 49 with dark skin, a gold nose ring and commanding eyes",
            "hair": "long black hair in a jasmine-wound plait",
            "dress": "a deep crimson Kanchipuram silk sari draped modestly over a long-sleeved high-necked blouse, heavy gold temple jewellery",
        },
        "taxlady": {
            "who": "tall, slender Swahili woman of 32 from Zanzibar with deep brown skin and an elegant neck",
            "hair": "hair wrapped in a bright kanga headwrap, gold coins at her brow",
            "dress": "a fitted black waistcoat buttoned over a white high-collared blouse",
        },
    },
    "batavia": {
        "keeper": {
            "who": "slender, golden-skinned Javanese woman of 30 with almond eyes",
            "hair": "black hair in a konde bun ringed with melati jasmine",
            "dress": "a pale rose kebaya pinned closed to the collar, over a batik kain",
        },
        "shipmaster": {
            "who": "big-boned, muscular, sun-reddened Dutch woman of 37 with forearms like a stevedore's",
            "hair": "a heavy flaxen-blonde braid",
            "dress": "a VOC-blue coat buttoned over a laced linen shirt, sleeves rolled",
        },
        "mayor": {
            "who": "plump, comfortable Indo (Dutch-Javanese) matriarch of 60 with a sly smile",
            "hair": "grey hair in a neat bun with a gold pin",
            "dress": "a white lace kebaya pinned closed with gold brooches over a batik sarong, a gold chain of office",
        },
        "taxlady": {
            "who": "Malagasy woman of 28 with dark brown skin and wide-set eyes",
            "hair": "tight curls pinned up in small knots",
            "dress": "a fitted black high-necked bodice with a lamba shawl wrapped over both shoulders",
        },
    },
    "calcutta": {
        "keeper": {
            "who": "plump, Bengali woman of 35 with large dark eyes",
            "hair": "long oiled black hair in a loose knot, sindoor in her parting",
            "dress": "a red-bordered white sari draped over a long-sleeved blouse in the Bengal fashion",
        },
        "shipmaster": {
            "who": "tall, powerful Siddi (Afro-Indian) woman of 40 with very dark skin and broad shoulders",
            "hair": "short tight curls and a silver ring in one ear",
            "dress": "a black lacquer naval coat buttoned over a sturdy silk tunic",
        },
        "mayor": {
            "who": "heavyset, imposing Bengali zamindar's widow of 64 with a heavy-lidded, appraising stare",
            "hair": "white hair drawn back severely",
            "dress": "a fine white muslin sari draped over a long-sleeved blouse, heavy gold bangles",
        },
        "taxlady": {
            "who": "slender Anglo-Indian woman of 27 with olive skin and grey eyes",
            "hair": "chestnut hair in a loose Victorian chignon",
            "dress": "an emerald silk bodice with a high collar, under a fitted black jacket",
        },
    },
    "foochow": {
        "keeper": {
            "who": "sun-browned, strong-armed Tanka boatwoman of 33 with a wide easy grin",
            "hair": "black hair under a woven bamboo hat tied with ribbons",
            "dress": "a faded blue jacket buttoned over a red tunic and rolled trousers",
        },
        "shipmaster": {
            "who": "stocky, heavy, immensely strong Hoklo Chinese woman of 51 with a broken nose",
            "hair": "an iron-grey braid",
            "dress": "a black quilted jacket buttoned over a plain tunic, sleeves rolled",
        },
        "mayor": {
            "who": "freckled Scottish woman of 42 from the tea trade",
            "hair": "flame-red hair loose down her back",
            "dress": "a tartan sash over a high-necked black silk gown, and a lacquer coat",
        },
        "taxlady": {
            "who": "Hui Muslim Chinese woman of 36 with grey-green eyes",
            "hair": "hair under a dark silk cap and veil thrown back",
            "dress": "a dark green silk jacket buttoned to the collar",
        },
    },
}


def clean(cfg):
    """Tidies cfg["port_faces"] in place: every port in the game has all four faces, each with every field."""
    saved = cfg.get("port_faces") if isinstance(cfg.get("port_faces"), dict) else {}
    out = {}
    for port in cfg.get("ports") or {}:
        mine = saved.get(port) if isinstance(saved.get(port), dict) else {}
        out[port] = {}
        for role, _label in ROLES:
            face = mine.get(role) if isinstance(mine.get(role), dict) else {}
            default = FACES.get(port, {}).get(role, BLANK)
            out[port][role] = {k: " ".join(str(face[k] if k in face else default.get(k, "")).split())[:MAX] for k, _l, _h in FIELDS}
    cfg["port_faces"] = out
