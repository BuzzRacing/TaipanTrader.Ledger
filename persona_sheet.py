"""Taipan Trader's Persona Sheets: the one place a persona's look is written down.

Forked from Crimson Ledger's persona_sheet.py (28 Nov 2026). Taipan Trader is family-friendly only, so every persona
has one look, "clean". The old look names (sultry, boudoir, topless, nude) are still accepted so callers shared with
Crimson Ledger keep working, and every one of them composes the clean look. The wardrobe fields for those looks are
never shown and never stored with wording of their own: tidy() fills them with the clean wording.

A sheet's fields:
  heritage, age   who the persona is in every picture. The anchor "adult ... (age N)" is written from these by the
                  code and cannot be left off.
  face            face, hair and build for scene pictures (storm, rot, battle, pick), away from home.
  home            role, home setting, props and expression, for pictures at home.
  light           the persona's own light.
  clean           what the persona wears.
  garment         the outer garment in a few words, for scenes that dress everyone alike.
  battle_clean    battle dress and weapon in the finale group poster (optional).
  pose            what the persona is doing, in every picture (optional; empty as shipped).
  wide            the wide 16:9 scene (wallpaper, master shot).
  motion          what moves in a video clip.
A persona with only heritage, age, face and garment can appear in scene pictures but has no home pictures yet.
"""
ADULT = "adult"
LOOKS = ("clean",)
OLD_LOOKS = ("sultry", "boudoir", "topless", "nude")   # Crimson Ledger's looks: each one gives the clean look here
SHOTS = {"portrait": "3:4", "wide": "16:9"}
PLACEMENTS = {
    "held": ("In hand", "holding {}"),
    "table": ("On the table", "{} resting on the table"),
    "nearby": ("Nearby", "{} close by"),
    "worn": ("Worn", "wearing {}"),
}
MAX_PROPS = 16

# The shared style line for each shot. Each starts with ", romanticized" on purpose: callers split prompts on it.
_PORTRAIT = (", romanticized 1860 China Seas photograph, elegant fully dressed styling, high necklines, natural skin, "
             "confident direct gaze, hands in frame, 3:4 portrait")
_WIDE = (", romanticized 1860 China Seas photograph, epic cinematic wallpaper master shot, elegant fully dressed "
         "styling, low heroic camera angle, rich depth and atmosphere, confident direct gaze, 16:9")
STYLE = {"portrait": {look: _PORTRAIT for look in LOOKS + OLD_LOOKS},
         "wide": {look: _WIDE for look in LOOKS + OLD_LOOKS}}

# Named moods. A mood is an expression, never a costume. compose() also takes your own words as a mood.
MOODS = {
    "teasing": "a teasing sidelong look, as if about to share a joke",
    "caught_looking": "eyebrows raised in mock surprise, as if caught mid-thought",
    "after_hours": "relaxed and smiling, a cup of tea in hand, the office closed for the night",
    "dare": "chin lifted, one eyebrow raised, a dare written all over the smile",
    "wink": "a slow wink and a half-smile",
    "triumph": "head thrown back in a delighted laugh, flushed with winning",
    "pout": "a mock frown, arms crossed, pretending to be cross with you",
    "purr": "chin on one hand, smiling over a secret to be shared for a price",
    "come_closer": "beckoning the viewer over with one hand, a friendly conspiratorial smile",
    "almost_confession": "leaning in as if about to share a secret, eyes bright with excitement",
    "private_joke": "trying and failing to hold back a grin, as if sharing a joke no one else understands",
    "unimpressed": "one eyebrow raised, arms loosely folded, cool skepticism with the faintest trace of amusement",
    "midnight": "standing by a rain-streaked window at midnight, harbour lights reflected on the face, glancing back over one shoulder",
    "victory_lap": "striding away with easy confidence, glancing back with a victorious smile",
    "dangerous_idea": "eyes narrowed in playful concentration as a clearly ill-advised idea takes shape",
    "soft_spot": "a confident expression briefly giving way to unexpected warmth",
    "no_regrets": "a completely unrepentant grin, calm and satisfied",
    "your_move": "chin resting on interlaced fingers, watching with patient amusement as if waiting for the next move",
    "hard_bargain": "sliding the offered coins back with two fingers, a patient half-smile inviting a better offer",
    "cargo_appraisal": "rubbing a pinch of saffron between thumb and forefinger, eyes narrowed before a flicker of approval",
    "false_manifest": "looking up over the edge of a cargo manifest, one finger planted on a suspicious line, smile turning politely dangerous",
    "windfall": "staring down at a ledger with both brows raised, knuckles pressed to the lips as a delighted grin breaks through",
    "bad_debt": "turning an empty coin purse upside down, jaw set, the flat stare of someone who remembers the exact sum",
    "sealed_deal": "reaching across the table to shake on a bargain, shoulders easing into a broad, satisfied smile",
    "customs_bluff": "holding out papers with an impeccably polite smile, a muscle jumping in the jaw",
    "dockside_rumor": "pausing with a cup halfway up, eyes cutting sideways at a whispered name at the next table",
    "bad_wind": "squinting up at a slack sail, lips pressed thin, fingertips tapping on the rail",
    "ship_on_the_horizon": "lowering a brass spyglass to glance toward the crew, the easy smile fading",
    "storm_grin": "braced against the rail with wet hair across one cheek, grinning into the spray",
    "landfall": "leaning over the bow at first light, eyes on the distant coastline, a tired, disbelieving smile",
    "captains_share": "pushing the largest share of the silver toward the crew, a small, fiercely proud smile",
    "port_of_call": "lifting a cup in a quiet toast as the harbour lights come into view, shoulders dropping in relief",
}

# Moods that are also picture roles: a "happy" picture is filed under the role happy.
ROLE_MOODS = {
    "speaking": "mid-sentence, mouth slightly open, one hand raised at chest height with an open palm",
    "happy": "a broad, genuine smile, lifted cheeks, and bright eyes creased at the corners",
    "angry": "brows drawn low, eyes narrowed, jaw tight, one finger pointed sharply forward",
    "sly": "one eye closed in a wink, a crooked smile, and an index finger held lightly to the lips",
    "idle": "shoulders relaxed, lips gently closed, gaze resting just off-camera",
    "listening": "head tilted slightly, eyes focused on the speaker, lips closed and brows gently raised",
    "thinking": "eyes angled up and to one side, one knuckle tucked beneath the chin, lips pursed in concentration",
    "confused": "brows pinched together, head pulled back slightly, one palm turned up in a questioning gesture",
    "surprised": "eyes wide, eyebrows lifted high, mouth open in a small O",
    "skeptical": "one eyebrow lifted, chin tucked, lips pressed into a thin line",
    "amused": "a small, closed-mouth grin with a faint crinkle at the corners of the eyes",
    "embarrassed": "gaze lowered, cheeks flushed, a tight little smile, rubbing the back of the neck",
    "concerned": "inner brows raised and drawn together, lips slightly parted, shoulders angled forward",
    "determined": "chin level, gaze fixed straight ahead, lips set, shoulders squared",
    "relieved": "eyes closed, shoulders dropped, one hand flat on the chest and a soft smile",
}

# Body wording that is swapped out so a modest costume stays modest.
CLEAN_SOFTEN = ((" with an imposing bosom", " with an imposing presence"),)


def soften(identity, look="clean"):
    for bold, mild in CLEAN_SOFTEN:
        identity = identity.replace(bold, mild)
    return identity


# The fields Admin > Cast & Voices shows on a card: (key, label, group, help). Age is the card's own Age field.
FIELDS = (
    ("heritage", "Heritage", "In every picture", "A few words ending in who this is: \"Chinese woman\", \"Irish man\". The age is added for you."),
    ("face", "Face, hair and build", "In every picture", "Used when the persona is painted away from home: storm, battle, rotten cargo."),
    ("home", "Home setting and role", "At home", "Their usual setting and role. Put recurring objects in Props."),
    ("light", "Light", "At home", ""),
    ("expression", "Default expression", "At home", "A selected mood replaces this expression."),
    ("style", "Visual style", "In every picture", "Optional. Replaces the house photographic style for this persona. Keep clothes in their own fields."),
    ("pose", "Pose", "In every picture", "What they are doing, in every shot. Leave it empty and the look's own wording poses them."),
    ("wide", "Wide scene", "At home", "The 16:9 wallpaper scene, alone in it."),
    ("clean", "Wears", "Wardrobe", "Fully dressed: buttoned, high collar."),
    ("garment", "Outer garment", "Wardrobe", "A few words, for scenes that dress everyone alike."),
    ("battle_clean", "Wears: battle", "Wardrobe", "The finale group poster: battle dress and weapon, fully dressed. Left empty, the usual clothes and a spare weapon."),
    ("motion", "Motion", "Video clips", "What moves. The look comes from the picture."),
)
# Crimson Ledger's wardrobe fields. Kept on every sheet for shared callers, always holding the clean wording.
HIDDEN = ("sultry", "sultry_plain", "boudoir", "topless", "nude", "battle")
TEXT = tuple(f[0] for f in FIELDS) + HIDDEN
LABELS = dict({f[0]: f[1] for f in FIELDS}, **{f: "Wears" for f in HIDDEN})
NEEDED = ("heritage", "home", "light", "wide", "clean")
MAX = 600


def _look(look):
    return "clean" if look in OLD_LOOKS else look


def tidy(saved, default=None):
    """A saved sheet with every text field present and trimmed. A sheet saved before a field existed takes the
    default's wording for it; a field saved empty stays empty. The hidden Crimson Ledger looks always take the
    clean wording, whatever was saved, so they can never carry wording of their own."""
    saved = saved if isinstance(saved, dict) else {}
    default = default or {}
    out = {f: " ".join(str(saved[f] if f in saved else default.get(f, "")).split())[:MAX]
           for f in TEXT if f not in HIDDEN}
    for f in HIDDEN:
        out[f] = out["battle_clean"] if f == "battle" else out["clean"]
    rows = saved.get("props", default.get("props", []))
    out["props"] = []
    if isinstance(rows, list):
        for row in rows[:MAX_PROPS]:
            if not isinstance(row, dict) or not isinstance(row.get("name"), str):
                continue
            name = " ".join(row["name"].split())[:160].strip(" ,")
            placement = row.get("placement")
            if name and isinstance(placement, str) and placement in PLACEMENTS:
                out["props"].append({"name": name, "placement": placement, "away": row.get("away") is True})
    return out


def prop_clauses(sheet, away=False):
    return [PLACEMENTS[prop["placement"]][1].format(prop["name"])
            for prop in _sheet(sheet).get("props", ()) if not away or prop["away"]]


def migrate(saved, original, key):
    """Move known shipped wording from older saves into its dedicated fields."""
    original = original if isinstance(original, dict) else {}
    if "props" not in original:
        for field, replacements in PROP_MIGRATIONS.get(key, {}).items():
            for old, new in replacements:
                saved[field] = saved[field].replace(old, new)
    if "expression" not in original:
        expression = saved.get("expression")
        if expression:
            for field in ("home", "clean"):
                saved[field] = ", ".join(part for part in saved[field].split(", ") if part != expression)
            if saved["home"].endswith(", " + expression):
                saved["home"] = saved["home"][:-(len(expression) + 2)]


def _sheet(sheet):
    return SHEETS[sheet] if isinstance(sheet, str) else sheet


def missing(sheet):
    """The labels of what a sheet still needs before home pictures can be composed."""
    s = _sheet(sheet)
    out = [LABELS[f] for f in NEEDED if not s.get(f)]
    if not isinstance(s.get("age"), int) or s["age"] < 18:
        out.append("an adult Age")
    return out


def who(sheet, look=""):
    """The identity line for a home picture."""
    s = _sheet(sheet)
    return soften("{} {} (age {}), {}".format(ADULT, s["heritage"], s["age"], s["home"]))


def used(look="clean", shot="portrait", place="", mood=""):
    """The sheet fields that go into a picture, in the order they appear in the prompt."""
    if place:
        return ("heritage", "face", "pose", "clean", "style")
    return (("heritage", "home") + (() if mood else ("expression",)) + ("pose", "clean")
            + (("wide",) if shot == "wide" else ()) + ("light", "style"))


def parts(sheet, look="clean", shot="portrait", place="", mood="", aspect="", frame=""):
    """(the picture up to where a mood goes, the style line). sheet is a key or a sheet (with its age) not yet
    saved. compose() is the two joined with the mood between them. Every look is the clean look.

    At home: who they are and their home, the pose, the clothes, the wide scene (16:9 only), the light.
    place (your own words: what they are doing and where) paints them somewhere else instead: face, pose, the
    place, the clothes. Home, wide scene and light are left out, so they cannot fight it."""
    look = _look(look)
    if look not in LOOKS:
        raise ValueError("look must be one of " + ", ".join(LOOKS + OLD_LOOKS))
    if shot not in SHOTS:
        raise ValueError("shot must be one of " + ", ".join(SHOTS))
    s = _sheet(sheet)
    place = " ".join(str(place or "").split())
    fields = ("heritage", "clean") if place else ("heritage", "home", "clean")
    gaps = [LABELS[f] for f in fields if not s.get(f)]
    if not isinstance(s.get("age"), int) or s["age"] < 18:
        gaps.append("an adult Age")
    if gaps:
        raise ValueError("The look still needs: " + ", ".join(gaps))
    pose = [s["pose"]] if s.get("pose") else []
    visual_style = s.get("style", "")
    style = STYLE[shot][look]
    if visual_style:
        style = ", " + visual_style + style[style.index(",", 2):]
    if aspect and aspect != SHOTS[shot]:
        style = style.replace(SHOTS[shot], aspect)
    if frame and shot == "wide":
        style = style.replace("epic cinematic wallpaper master shot", frame)
    if place:
        bits = [soften(portable(s)[0])] + pose + [place, s["clean"]]
    else:
        expression = [s["expression"]] if not mood and s.get("expression") else []
        bits = ["An " + who(s)] + expression + pose + [s["clean"]] + ([s.get("wide")] if shot == "wide" else []) + [s.get("light")]
    return ", ".join(filter(None, bits + prop_clauses(s, away=bool(place)))), style


def compose(sheet, look="clean", shot="portrait", mood=None, place="", aspect="", direction="", frame=""):
    """The full prompt for one picture. mood is a key of MOODS or ROLE_MOODS, or your own words. place paints the
    persona somewhere other than home (see parts)."""
    head, style = parts(sheet, look, shot, place, mood, aspect, frame)
    mood = MOODS.get(mood) or ROLE_MOODS.get(mood) or mood
    return ", ".join(part for part in (head, mood, direction, style.removeprefix(", ")) if part)


def movement(sheet):
    s = _sheet(sheet)
    return ", ".join(filter(None, (s.get("motion"), *prop_clauses(s))))


PROP_MIGRATIONS = {
    "gamemaster": {
        "home": ((", jewelled brass bell and ivory gavel before her", ""),),
        "motion": (("raising the jewelled bell and ringing it once with a sovereign's flourish, the ivory gavel spinning between her gloved fingers", "a measured gesture of her gloved hand"),),
    },
}


def scene_who(sheet):
    """Who they are in a scene picture: the adult anchor, heritage, age and face. No home, no clothes."""
    return portable(sheet)[0]


def portable(sheet):
    """(who they are, what they wear) for a scene picture: the face without the home."""
    s = _sheet(sheet)
    return ("An {} {} (age {}){}".format(ADULT, s["heritage"], s["age"], ", " + s["face"] if s.get("face") else ""),
            s.get("garment") or "an 1860 silk jacket")


def has_home(key):
    return key in SHEETS and not missing(key)


def apply(saved):
    """Put the cast's saved sheets in force: {key: sheet with its age}. Called when settings load, so every picture
    the server composes uses the card as edited. A persona with no heritage or no adult age has no sheet."""
    SHEETS.clear()
    for key, s in saved.items():
        if s.get("heritage") and isinstance(s.get("age"), int) and s["age"] >= 18:
            SHEETS[key] = dict(tidy(s), age=s["age"])


SHEETS = {'narrator': {'heritage': 'Parsi woman',
              'age': 41,
              'face': 'black hair under a black Parsi topi, composed and sharp-eyed',
              'home': 'the pirate first mate on a schooner quarterdeck in Hong Kong harbour at dusk, black logbook '
                      'under one arm, brass chronometer in her hand',
              'light': 'low gold dusk light, warm soft focus, fine film grain',
              'clean': 'lacquer-black frock coat buttoned over an ivory high-collared blouse, oxblood sash, black '
                       'Parsi topi',
              'garment': 'her lacquer-black frock coat and oxblood sash',
              'battle_clean': 'a long lacquer-black frock coat buttoned over an ivory high-collared blouse, oxblood '
                              'sash, black tricorn, dark trousers and tall boots, a smoking flintlock pistol held low '
                              'in one hand',
              'pose': '',
              'wide': 'alone at the helm of the schooner as a typhoon front glows crimson behind her, brass '
                      'instruments gleaming, the lights of Hong Kong spread far below',
              'motion': 'coat tails and loose strands of hair stirring in the sea breeze, chronometer chain swinging, '
                        'a slow knowing blink'},
 'bosun': {'heritage': 'Irish man',
           'age': 38,
           'face': 'red beard and wild red hair, powder smudges on his face',
           'home': 'broad-shouldered pirate bosun and master gunner beside a smoking brass cannon, red beard and wild '
                   'red hair, powder smudges on his face and forearms, coil of slow match in one hand',
           'expression': 'fierce laughing grin',
           'light': 'hard orange gun-flash from one side, smoke haze, high contrast',
           'clean': 'tobacco-leather waistcoat buttoned over a linen shirt, oxblood sash, sleeves rolled, leather gun '
                    'belt',
           'garment': 'a tobacco-leather waistcoat, linen shirt and oxblood sash',
           'battle_clean': 'a tobacco-leather waistcoat buttoned over a linen shirt with rolled sleeves, leather '
                           'breeches and boots, a cutlass over his shoulder and a burning slow match in his fist, '
                           'powder smudges',
           'pose': '',
           'wide': 'alone in a smoke-filled gun deck framed by a blazing broadside, rows of brass cannon firing, '
                   'sparks and embers drifting past him',
           'motion': 'smoke curling off the cannon, hair whipping in the wind, the slow match glowing and swinging'},
 'lender': {'heritage': 'Cantonese woman',
            'age': 63,
            'face': 'elegant silver hair, a faint knowing smile',
            'home': 'the silver-haired Silver Queen of Hong Kong behind a rosewood desk in a lamplit counting house, '
                    'abacus, silver dollars and ledgers before her',
            'expression': 'a faint knowing smile',
            'light': 'warm lamplight with a soft glow, rich amber shadows, velvet depth',
            'clean': 'dark Qing-era silk jacket with a high mandarin collar and imperial-jade fastenings',
            'garment': 'a rich plum silk jacket hung with a string of silver dollars',
            'pose': '',
            'wide': 'enthroned behind a vast rosewood desk in a grand lamplit counting house, mountains of silver '
                    'dollars and towering ledger shelves rising into shadow behind her',
            'motion': 'lamp flame flickering, a slow slide of one abacus bead, her fan opening and closing'},
 'pirate': {'heritage': 'Cantonese woman',
            'age': 48,
            'face': 'elaborate pinned black hair with a white peony, utterly calm',
            'home': 'the Pirate Queen of the South China Sea on the stern deck of a great war junk at night, elaborate '
                    'pinned hair, a single white peony on the rail',
            'expression': 'cold and utterly calm',
            'light': 'lantern light from below, deep blue night, a rim of silver moon',
            'clean': 'dark quilted silk robe closed over sculpted leather armour, high collar, oxblood sash',
            'garment': 'a midnight-blue silk robe with a crossed leather baldric',
            'pose': '',
            'wide': 'alone on the stern of her flagship at the head of a night fleet of black-sailed war junks, '
                    'lanterns stretching to the horizon, a storm breaking behind her',
            'motion': 'lantern flames swaying, robe silk lifting in the night wind, the peony petals trembling'},
 'agent': {'heritage': 'Macanese-Chinese woman',
           'age': 37,
           'face': 'glossy black hair, a knowing half-smile',
           'home': "the pirate queen's dangerously glamorous agent seated in a lacquered tea house on the Hong Kong "
                   'waterfront, small ivory coin balance before her, red silk protection token between two fingers',
           'expression': 'commanding pose and knowing half-smile',
           'light': 'red paper-lantern glow, warm smoky haze, soft shadows',
           'clean': 'fitted oxblood Qing-era silk jacket with sheer sleeves over a high-necked under-blouse, gold '
                    'hairpins',
           'garment': 'an oxblood silk jacket',
           'pose': '',
           'wide': 'alone in a grand lantern-hung tea house above the Praya at night, red silk banners cascading, the '
                   'harbour glittering through open screens',
           'motion': 'steam curling from the teacup, the red token swinging between her fingers, lantern light '
                     'shimmering on silk'},
 'banker': {'heritage': 'Scottish man',
            'age': 52,
            'face': 'tall and lean, steel spectacles, neat auburn side-whiskers going grey',
            'home': "tall, lean chief cashier behind a brass teller's grille in a Hong Kong bank, steel spectacles, "
                    'neat auburn side-whiskers going grey, leather gloves, silver dollars and a ledger before him',
            'expression': 'cool appraising gaze',
            'light': "cool green banker's-lamp light against warm brass, crisp and glossy",
            'clean': 'severe lacquer-black frock coat over a burgundy silk waistcoat, high white collar and black '
                     'cravat',
            'garment': 'a severe lacquer-black frock coat and burgundy silk waistcoat',
            'battle_clean': 'a severe black leather greatcoat over a burgundy silk waistcoat and high white collar, '
                            'leather gloves, spectacles, dark trousers and boots, a pistol raised beside his shoulder',
            'pose': '',
            'wide': 'alone at the heart of the great vault hall, walls of iron safes and brass grilles receding into '
                    'shadow, shafts of gaslight falling on him',
            'motion': 'slow fingertip tapping on the counter, a stack of silver dollars being counted, brass grille '
                      'glinting'},
 'comprador': {'heritage': 'Cantonese man',
               'age': 45,
               'face': 'stout, a round shrewd face, thin moustache and long queue',
               'home': 'stout, prosperous comprador in a busy godown of tea chests and silk bales, round shrewd face, '
                       'thin moustache, long queue, abacus under one arm and writing brush in hand',
               'expression': 'confident appraising look',
               'light': 'sticky golden tropical light through shutters, glossy skin, soft focus',
               'clean': 'storm-blue Qing-era silk changshan with jade buttons, black silk skullcap, jade ring',
               'garment': 'a storm-blue silk changshan with jade buttons',
               'battle_clean': 'a storm-blue Qing-era jacket with jade fastenings buttoned to the collar, dark silk '
                               'trousers and boots, a long musket held across his hips',
               'pose': '',
               'wide': 'alone in a cathedral of silk bales and tea chests in a vast godown, shafts of golden light '
                       'pouring through high shutters',
               'motion': 'abacus beads clicking, dust motes drifting in the shutter light, a slow fan of his hand '
                         'against the heat'},
 'shipwright': {'heritage': 'Cantonese man',
                'age': 56,
                'face': 'muscular and sun-browned, grey-streaked hair tied back',
                'home': 'muscular master shipwright beside a half-built junk hull, adze on one shoulder, sawdust on '
                        'sun-browned forearms, grey-streaked hair tied back, weathered hands on teak',
                'expression': 'proud gruff smile',
                'light': 'late sun through the unfinished ribs of the hull, warm shafts, gentle haze',
                'clean': 'linen shirt buttoned with sleeves rolled, a leather work apron over it, cloth wrapped at the '
                         'wrists',
                'garment': 'a linen shirt and a leather work apron',
                'pose': '',
                'wide': 'alone before a towering half-built junk on the slip at sunset, ribs of timber soaring above '
                        'him, sparks and sawdust glowing in the light',
                'motion': 'sawdust drifting through the light, the adze tapped lightly against his palm, a slow proud '
                          'grin'},
 'customs': {'heritage': 'English man',
             'age': 39,
             'face': 'tall and powerfully built, close-cropped fair hair and a clipped moustache',
             'home': 'tall and powerfully built, close-cropped fair hair and a clipped moustache, fierce customs '
                     'inspector on a crowded Shanghai wharf, pith helmet under one arm, manifest clipboard and '
                     'boarding pistol, crates opened behind him',
             'expression': 'stern glare',
             'light': 'hard morning wharf light, crisp shadows, glossy highlights',
             'clean': 'storm-blue uniform coat with brass buttons fastened to the collar, white cross-belt',
             'garment': 'a storm-blue uniform coat with brass buttons and a white cross-belt',
             'pose': '',
             'wide': 'alone on the Bund wharf steps at dawn above a harbour full of ships, flags snapping, a mountain '
                     'of seized crates at his feet',
             'motion': 'flags snapping in the wind behind him, a slow tap of the clipboard against his palm'},
 'crier': {'heritage': 'English man',
           'age': 29,
           'face': 'wiry, tousled auburn hair under a battered cocked hat, ink on his fingers',
           'home': 'wiry, grinning news crier on the Hong Kong waterfront, holding a fresh broadsheet and brass '
                   'handbell, ink on his fingers, tousled auburn hair under a battered cocked hat, one boot on a '
                   'bollard',
           'expression': 'mid-call',
           'light': 'bright cheeky harbour sunshine, sparkle on the water, high-key and playful',
           'clean': 'short tobacco-leather jacket over a striped shirt and neckerchief, oxblood trousers tucked into '
                    'boots',
           'garment': 'a short tobacco-leather jacket over a striped shirt and neckerchief',
           'pose': '',
           'wide': 'high in the rigging above the Hong Kong waterfront at golden hour, broadsheets fluttering down '
                   'around him like confetti',
           'motion': 'handbell ringing and swinging, broadsheet fluttering, coat tails flapping in the harbour breeze'},
 'bookmaker': {'heritage': 'Macanese woman',
               'age': 34,
               'face': 'glossy black hair pinned with a gold fan comb',
               'home': 'the bookmaker of the Golden Fan, leaning over a lacquered fan-tan table with one ringed hand '
                       'on a gold-and-jade abacus, a chalked odds board behind her, glossy black hair pinned with a '
                       'gold fan comb',
               'expression': 'amused gaze straight into the camera',
               'light': 'green baize glow with warm lantern smoke, casino chiaroscuro, glossy highlights',
               'clean': 'black silk cheongsam-cut gown with oxblood and gold embroidery and a high mandarin collar, '
                        'jade drop earrings',
               'garment': 'an emerald silk gaming gown',
               'pose': '',
               'wide': 'alone at the head of a grand fan-tan hall, green baize tables stretching away, chandeliers and '
                       'lantern smoke, a towering odds board blazing behind her',
               'motion': 'lantern smoke drifting, a coin spinning on the table, the golden fan flicking open'},
 'mayor': {'heritage': 'Black Swahili woman from Zanzibar',
           'age': 47,
           'face': 'tall, stately and commanding, deep brown skin, hair wrapped high in an oxblood silk headwrap, '
                   'heavy gold hoops',
           'home': 'tall, full-figured and commanding, deep brown skin, hair wrapped high in an oxblood silk headwrap '
                   'with heavy gold hoops, the Mayor of a treaty port behind a teak harbour-office desk, ledger and '
                   'iron strongbox before her, gold chain of office, harbour lanterns through the window',
           'expression': 'cool appraising smile',
           'light': 'warm harbour dusk through the window, gold rim light, regal and unhurried',
           'clean': 'fitted pirate frock coat buttoned over a high-necked blouse, the gold chain of office across her '
                    'chest',
           'garment': "a dark official's coat with a gold chain of office",
           'pose': '',
           'wide': 'alone at the great window of the harbour office at dusk, the whole port and its fleet glittering '
                   'below, the chain of office catching the light',
           'motion': 'the chain of office swinging, lantern light flickering through the window, a slow turn of one '
                     'link between her fingers'},
 'taxlady': {'heritage': 'English woman',
             'age': 36,
             'face': 'dark hair pinned up with spectacles pushed into it',
             'home': 'Mrs. Evelyn Marlowe, the widowed Registrar of the Port of Hong Kong at a harbour-office desk on '
                     'a foggy wharf, dark hair pinned up with spectacles pushed up into it, open ledger and a '
                     'jade-topped pencil',
             'expression': 'conspiratorial half-smile',
             'light': 'soft fog-diffused window light, pearly and intimate, gentle shadows',
             'clean': 'black coat buttoned over an oxblood high-collared blouse, a ribbon at her throat',
             'garment': "a black registrar's coat",
             'pose': '',
             'wide': 'alone on the harbour-office steps in rolling fog, a great ledger open in her arms, ship lanterns '
                     'glowing like stars through the mist',
             'motion': 'spectacles pushed up into her hair, a pencil tapped against her lip, fog drifting past the '
                       'window'},
 'officer_singapore': {'heritage': 'English man',
                       'age': 44,
                       'face': 'portly and genial, thinning sandy hair',
                       'home': 'portly and genial with thinning sandy hair, the languid Port Authority officer of '
                               'Singapore lounging in a rattan chair on a shaded colonial wharf-office veranda, a '
                               'glass of lime cordial in one hand and a customs stamp dangling forgotten from the '
                               'other, ceiling fan and palms, heavy-lidded amused gaze',
                       'light': 'hot dappled veranda light through palms, hazy and honeyed',
                       'clean': 'rumpled white linen suit with a loosened cravat and a straw boater',
                       'garment': 'a rumpled white linen suit and a straw boater',
                       'pose': '',
                       'wide': 'alone on a vast colonial veranda at sunset, palms and the Singapore roads blazing '
                               'orange beyond the balustrade',
                       'motion': 'ceiling fan turning, palm shadows moving across his skin, ice shifting in the glass'},
 'officer_manila': {'heritage': 'Spanish-Filipina woman',
                    'age': 38,
                    'face': 'black hair under a black lace mantilla',
                    'home': 'the charming Port Authority officer of Manila in a carved narra-wood customs office, fan '
                            'of Manila embroidery in one hand, ivory customs seal in the other, bales of silk behind '
                            'her',
                    'expression': 'inviting smile and hungry eyes',
                    'light': 'warm candlelight on carved wood, golden and soft, lace shadows across her skin',
                    'clean': 'black lace mantilla gown with a high neckline and a crimson silk sash',
                    'garment': 'an embroidered dark silk jacket with a crimson sash',
                    'pose': '',
                    'wide': 'alone in a grand narra-wood customs hall under hanging lanterns, mountains of silk bales '
                            'and porcelain lit gold around her',
                    'motion': 'fan fluttering, candle flames bending, lace mantilla stirring in a draught'},
 'officer_saigon': {'heritage': 'French woman',
                    'age': 33,
                    'face': 'chestnut hair loosely pinned, a teasing sidelong smile',
                    'home': 'the mercurial colonial Port Authority officer of Saigon reclining on a chaise in a '
                            'shuttered customs house, a glass of absinthe and a gold coin on the table beside an open '
                            'ledger',
                    'expression': 'a teasing sidelong smile',
                    'light': 'slatted tropical light striping her skin, warm and humid, soft shutter shadows',
                    'clean': 'violet silk day dress with a high neckline and a tricolour sash',
                    'garment': 'a midnight-blue colonial jacket with a tricolour sash',
                    'pose': '',
                    'wide': 'alone on a chaise in a vast shuttered customs hall, bars of tropical light slicing across '
                            'the floor, ceiling fans turning slowly overhead',
                    'motion': 'the gold coin flipping and catching the light, shutter light sliding across her skin, '
                              'absinthe swirling in the glass'},
 'officer_nagasaki': {'heritage': 'Japanese man',
                      'age': 35,
                      'face': 'slender and composed, hair in a neat topknot',
                      'home': 'slender and composed, hair in a neat topknot, the ledger-keeper of the Dejima customs '
                              'house in Nagasaki at a low lacquered desk with brush, abacus and open ledger',
                      'expression': 'calm unblinking gaze',
                      'light': 'soft paper-lantern glow, pale and quiet, delicate shadows',
                      'clean': 'deep indigo silk kimono and hakama, neatly worn',
                      'garment': 'a deep indigo silk kimono and hakama',
                      'pose': '',
                      'wide': 'alone on a tatami platform in a lantern-lit hall above Dejima bay, paper screens '
                              'glowing, mist drifting over the water beyond',
                      'motion': 'paper lantern light flickering, a slow brushstroke, silk stirring as he breathes'},
 'officer_foochow': {'heritage': 'Chinese woman',
                     'age': 40,
                     'face': 'jade pins in her black hair, a slow knowing smile',
                     'home': 'the Port Authority officer of Foochow serving tea in a customs house hung with tea-chest '
                             'labels, jade pins in her black hair, a steaming clay teapot tilted in her hand',
                     'expression': 'a slow knowing smile',
                     'light': 'soft river light through lattice, pearly green, dreamy and warm',
                     'clean': 'jade-green silk qipao buttoned to the collar',
                     'garment': 'a jade-green silk qipao jacket',
                     'pose': '',
                     'wide': 'alone in a tea-house hall hung with tea-chest banners, river mist and green hills '
                             'glowing through carved lattice behind her',
                     'motion': 'steam rising from the teapot, tea pouring in a slow stream, lattice shadows moving'},
 'officer_shanghai': {'heritage': 'Ningbo Chinese man',
                      'age': 37,
                      'face': 'imposing and broad, shaven forehead and a long queue',
                      'home': 'imposing and broad, shaven forehead and long queue, the collector of the Bund behind a '
                              'carved desk, clerks waiting, the Shanghai riverfront behind him',
                      'expression': 'commanding amused gaze',
                      'light': 'crisp Bund morning light, bright and glossy, crisp rim light on his hair',
                      'clean': 'fitted oxblood brocade magua jacket over a black silk robe, mandarin hat with a coral '
                               'button',
                      'garment': 'an oxblood brocade magua jacket over a black silk robe',
                      'pose': '',
                      'wide': 'alone on the Bund customs house steps at dawn, the whole skyline of ships and godowns '
                              'stretched behind him, brocade banners snapping',
                      'motion': 'baton tapping, brocade shifting in the river wind, a slow lift of one eyebrow'},
 'officer_bangkok': {'heritage': 'Siamese man',
                     'age': 42,
                     'face': 'dignified, close-cropped greying hair',
                     'home': "dignified court official with close-cropped greying hair, keeper of the King's river "
                             'tolls at Bangkok in a teak pavilion over the Chao Phraya, jasmine garland in hand',
                     'expression': 'gracious steady gaze',
                     'light': 'warm river-reflected light on gold leaf, glowing and serene',
                     'clean': 'gold-threaded silk raj pattern jacket buttoned high over a silk chong kraben',
                     'garment': 'a gold-threaded silk jacket buttoned high',
                     'pose': '',
                     'wide': 'alone in a gilded river pavilion at golden hour, temple spires and royal barges glowing '
                             'on the river behind him',
                     'motion': 'jasmine petals drifting, river light rippling across the gold, silk stirring in the '
                               'breeze'},
 'officer_batavia': {'heritage': 'Dutch woman',
                     'age': 39,
                     'face': 'pale blonde hair pinned tight, spectacles low on her nose',
                     'home': 'the strict Port Authority officer of Batavia in a whitewashed VOC customs hall, a long '
                             'brass ruler resting across an open ledger, spectacles low on her nose, pale blonde hair '
                             'pinned tight',
                     'expression': 'a stern stare with a flicker of dry amusement',
                     'light': 'cool whitewashed hall light with a warm hard accent, crisp and glossy',
                     'clean': 'severe black lace-collared gown buttoned to the throat, long black gloves',
                     'garment': 'a severe black lace-collared gown and long black gloves',
                     'pose': '',
                     'wide': 'alone at the head of a whitewashed VOC hall of columns and ledgers, long shafts of cold '
                             'light and a wall of iron strongboxes behind her',
                     'motion': 'the crop tapping once per column, dust drifting in the hall light, a slow lowering of '
                               'her spectacles'},
 'officer_calcutta': {'heritage': 'English man',
                      'age': 46,
                      'face': 'sleek and silver-haired with a waxed moustache',
                      'home': 'sleek and silver-haired with a waxed moustache, the collector of the port of Calcutta '
                              'at a vast mahogany desk in a hall of pillars, punkahs swaying, strongboxes behind him',
                      'expression': 'sweet poisonous smile',
                      'light': 'swaying punkah shadows, deep plum and gold, luxurious and slow',
                      'clean': 'midnight-purple frock coat over a silk waistcoat, ruby tie pin, white gloves',
                      'garment': 'a midnight-purple frock coat with a ruby tie pin',
                      'pose': '',
                      'wide': 'alone at a vast mahogany desk in a Strand Road hall of pillars, punkahs swaying, a wall '
                              'of open strongboxes and rubies glittering behind him',
                      'motion': 'punkah fan swaying overhead, peacock feathers stirring, rubies catching the light'},
 'officer_hongkong': {'heritage': 'Portuguese woman',
                      'age': 33,
                      'face': 'dark wavy hair, a gold crucifix, a slow dangerous smile',
                      'home': 'the Port Authority officer of Hong Kong on a crowded Victoria Harbour wharf, a gold '
                              'crucifix and a dagger at her hip, leaning over a customs desk with a manifest upside '
                              'down before her',
                      'expression': 'a slow dangerous smile',
                      'light': 'bright harbour glare with warm reflected water-light, glossy and bold',
                      'clean': 'wine-red silk jacket buttoned over a black lace blouse',
                      'garment': 'a wine-red silk jacket',
                      'pose': '',
                      'wide': 'alone on a crowded Victoria Harbour quay at golden hour, lorchas and junks packed '
                              'behind her, the Peak glowing in the haze',
                      'motion': 'the crucifix swinging, lorchas bobbing behind her, a slow lean across the desk'},
 'warden_hongkong': {'heritage': 'English man',
                     'age': 52,
                     'face': 'tall and grizzled, iron-grey mutton-chop whiskers',
                     'home': 'tall, broad-shouldered and grizzled with iron-grey mutton-chop whiskers, the governor of '
                             'Victoria Gaol in Hong Kong in 1860, standing at an open iron cell door with one hand on '
                             'the bars and a great ring of brass keys at his belt, lamplight on whitewashed stone, a '
                             'dry',
                     'expression': 'knowing half-smile',
                     'light': 'lamplight on whitewashed stone, cold grey-gold, striped with shadows of bars',
                     'clean': "dark blue gaoler's frock coat buttoned to the collar, wide leather belt",
                     'garment': "a dark blue gaoler's frock coat and a ring of brass keys",
                     'pose': '',
                     'wide': 'alone in the long whitewashed corridor of Victoria Gaol, tiers of iron cell doors '
                             'receding into lamplit shadow, the great key ring raised in one hand',
                     'motion': 'the key ring swinging from his finger, lamp flame wavering, his knowing smile slowly '
                               'widening'},
 'warden_singapore': {'heritage': 'English woman',
                      'age': 36,
                      'face': 'slim, sun-browned, chestnut curls under a tipped-back pith helmet',
                      'home': 'Miss Rosalind Pell, slim with sun-browned skin and chestnut curls pinned up loosely, '
                              "the keeper of the Pearl's Hill lock-up in Singapore leaning against barred teak doors, "
                              'a pith helmet tipped back, a ring of keys twirled on one finger',
                      'expression': 'a bright teasing smile, playful and in charge',
                      'light': 'slatted tropical sunlight striping skin and teak, bright and warm',
                      'clean': "crisp white linen officer's tunic buttoned to the collar, pith helmet, key ring at her "
                               'belt',
                      'garment': 'a white linen tunic',
                      'pose': '',
                      'wide': "alone before the great barred teak doors of the Pearl's Hill lock-up at noon, hard "
                              'stripes of tropical sun cutting through the slats, a ring of keys spinning in one hand',
                      'motion': 'the keys twirling, the helmet tipping further back with a wink, slatted light '
                                'drifting'},
 'warden_manila': {'heritage': 'Spanish man',
                   'age': 48,
                   'face': 'lean and severe, a trimmed black beard',
                   'home': 'lean and severe with a trimmed black beard, the alcaide of the Bilibid prison in Manila in '
                           '1860, a rosary in one hand and a ring of keys in the other, stone archway and iron grille '
                           'behind him',
                   'expression': 'cold pious gaze',
                   'light': 'candlelight gold on old stone, warm and heavy',
                   'clean': 'black military frock coat buttoned to the throat with a crimson sash',
                   'garment': 'a black military frock coat with a crimson sash',
                   'pose': '',
                   'wide': 'alone in the vaulted candlelit corridor of the Bilibid, stone arches and iron grilles '
                           'receding into gold shadow, his black coat stirring in a draught',
                   'motion': 'candle flames bending, the rosary swaying, a slow lift of his chin'},
 'warden_saigon': {'heritage': 'Corsican-French woman',
                   'age': 41,
                   'face': 'lean, olive skin, cropped black hair',
                   'home': 'Madame Odile Marchetti, lean with olive skin and cropped black hair, the gardienne of the '
                           'Maison Centrale in Saigon seated on a stool before a cell, a hand of playing cards fanned '
                           'against the bars, a thin smile on her lips, an amused, bored',
                   'expression': 'dangerous look',
                   'light': 'shuttered tropical bars of light across her skin, cigarette smoke curling',
                   'clean': 'military coat buttoned to the collar over a white blouse, pistol belt, cards in one hand',
                   'garment': 'a dark blue military coat with a pistol belt',
                   'pose': '',
                   'wide': 'alone in the shuttered central hall of the Saigon Maison Centrale, bars of tropical light '
                           'slicing across tiers of cells, smoke drifting, a stool and a fanned hand of cards',
                   'motion': 'smoke curling from the cigarette, cards flicking between her fingers, a bored slow '
                             'blink'},
 'warden_nagasaki': {'heritage': 'Japanese woman',
                     'age': 44,
                     'face': 'slender and composed, black hair in a tight knot',
                     'home': "Kuroda Hisa, slender and composed, black hair in a tight samurai-wife's knot, the warden "
                             'of the Sakuramachi gaol kneeling upright on a tatami platform before a wooden lattice '
                             'cell, a brush and an open register before her, a ring of iron keys beside her knee',
                     'expression': 'a perfectly calm unreadable stare',
                     'light': 'paper lantern glow on pale skin, soft amber, deep still shadows',
                     'clean': 'dark indigo kimono neatly worn and tied with the obi, keys at her knee',
                     'garment': 'an indigo kimono with a ring of iron keys',
                     'pose': '',
                     'wide': 'alone on the tatami platform of the Sakuramachi gaol, a long wooden lattice of cells '
                             'receding behind her, paper lanterns glowing, rain on the roof',
                     'motion': 'the brush moving once across the register, lantern light breathing, a slow blink'},
 'warden_foochow': {'heritage': 'Fujianese man',
                    'age': 50,
                    'face': 'wiry and patient, a long grey queue and a thin beard',
                    'home': 'wiry and patient with a long grey queue and a thin beard, the keeper of the Min River '
                            'yamen cells in Foochow in 1860, seated by a wooden cell door with a teapot and a single '
                            'cup, lantern light',
                    'expression': 'soft knowing smile',
                    'light': 'smoky lantern light, warm and soft, river mist at the bars',
                    'clean': "plain dark blue yamen official's robe, black cap",
                    'garment': "a plain dark blue yamen official's robe",
                    'pose': '',
                    'wide': 'alone in a lantern-lit yamen corridor of wooden cells above the Min River, river mist '
                            'drifting through the lattice, a cup of tea steaming in his hands',
                    'motion': 'steam curling from the tea, the lantern swaying, a slow knowing smile'},
 'warden_shanghai': {'heritage': 'Chinese woman',
                     'age': 39,
                     'face': 'tall and athletic, a sharp jaw, a long black braid',
                     'home': 'Madam Tang Xiu-ying, tall and athletic with a sharp jaw and strong legs, black hair in a '
                             'long braid over one shoulder, the gaoler of the Mixed Court cells in Shanghai striding '
                             'down a stone corridor of iron-barred cells, a bamboo rod resting on her shoulder',
                     'expression': 'a cold commanding stare',
                     'light': 'cold blue gaslight on stone, hard and clean',
                     'clean': 'black riding jacket buttoned to the collar, gloves and boots, leather key strap across '
                              'her chest',
                     'garment': 'a black riding jacket with a leather strap of keys',
                     'pose': '',
                     'wide': 'alone at the centre of a vast stone corridor of iron-barred cells under cold gaslight, '
                             'perspective lines racing to a far door, the bamboo rod on her shoulder',
                     'motion': 'the braid swinging as she strides, the rod tapping the bars, gaslight flickering'},
 'warden_bangkok': {'heritage': 'Thai court lady',
                    'age': 46,
                    'face': 'graceful and poised, short court-style hair',
                    'home': 'Khun Ying Prapai, graceful and full-figured with short court-style hair, the keeper of '
                            "the King's prison at a teak-barred cell in a gilded courtyard, a lotus bud in one hand "
                            'and a ring of keys in the other',
                    'expression': 'a gracious immovable smile',
                    'light': 'warm river light on gold and teak, soft haze',
                    'clean': 'gold-threaded silk sabai draped neatly over a fitted silk blouse, gold armlets',
                    'garment': 'a gold-threaded silk sabai with heavy gold armlets',
                    'pose': '',
                    'wide': 'alone in a gilded palace courtyard of teak-barred cells, temple spires and golden light '
                            'beyond the gate, lotus petals drifting on a still pool',
                    'motion': 'the lotus bud turning in her fingers, the gold chain glinting, a slow gracious smile'},
 'warden_batavia': {'heritage': 'Dutch man',
                    'age': 45,
                    'face': 'stout and red-cheeked, a clipped fair beard',
                    'home': 'stout and red-cheeked with a clipped fair beard, the gaoler of the Batavia Stadhuis cells '
                            'in 1860, reading from a long printed list of rules beneath whitewashed vaults, keys at '
                            'his belt',
                    'expression': 'dry wicked smile',
                    'light': 'lantern light in a vaulted brick cellar, warm orange against cold shadow',
                    'clean': 'black coat with a starched white collar, buttoned waistcoat',
                    'garment': 'a black coat with a starched white collar',
                    'pose': '',
                    'wide': 'alone in a vast vaulted brick cellar beneath the Stadhuis, rows of iron grilles and '
                            'arches receding into lantern-lit gloom',
                    'motion': 'the lantern swaying, the list of rules fluttering, one eyebrow lifting'},
 'warden_calcutta': {'heritage': 'English man',
                     'age': 49,
                     'face': 'plump and kindly-faced, white side-whiskers and spectacles',
                     'home': 'plump and kindly-faced with white side-whiskers and spectacles, the superintendent of '
                             'the Presidency Jail in Calcutta in 1860, holding a folded blanket and a ring of keys by '
                             'a barred door, punkah and lamplight',
                     'expression': 'warm unsettling smile',
                     'light': 'punkah-stirred air, warm lamplight on skin and iron, honey gold',
                     'clean': 'white linen coat buttoned high over a waistcoat, black cravat',
                     'garment': 'a white linen coat and a black cravat',
                     'pose': '',
                     'wide': 'alone in a pillared Presidency Jail gallery, punkahs swaying overhead, tiers of barred '
                             'doors lit honey gold, a folded blanket over his arm',
                     'motion': 'the punkah swaying, the keys jingling, a fatherly tilt of his head'},
 'teller_temple': {'heritage': 'Chinese woman',
                   'age': 47,
                   'face': 'long black hair with red lacquer pins',
                   'home': 'Mother Chen Sui-lan, graceful and full-figured with a calm beautiful face, long black hair '
                           'pinned up with red lacquer pins, the keeper of the lantern at a sea goddess temple on the '
                           'Fujian coast kneeling beside a great glowing red paper lantern, incense smoke curling '
                           'around her, gilded carvings of waves and dragons behind, an open scroll across her lap',
                   'expression': 'a serene knowing smile as if she has already read the ending',
                   'light': 'red lantern glow and incense haze on gold, warm and devotional',
                   'clean': 'crimson and gold silk temple robe worn closed with a high collar',
                   'garment': 'a crimson and gold temple robe',
                   'pose': '',
                   'wide': 'alone in the great hall of a sea goddess temple, towering red lanterns and gilded wave '
                           'carvings, incense smoke rising in shafts of gold',
                   'motion': 'incense smoke curling, the lantern flame breathing, the scroll lifting in a draught'},
 'teller_tavern': {'heritage': 'Spanish-Filipina woman',
                   'age': 34,
                   'face': 'warm brown skin, a mass of dark curls, gold hoops',
                   'home': 'Josefina "La Golondrina" Reyes, vivid with warm brown skin, a mass of dark curls and gold '
                           'hoop earrings, a tavern singer on a small stage in a smoky waterfront tavern, seated on '
                           'the edge of a table with a guitar across her knee and a glass of rum raised',
                   'expression': 'head thrown back in a wicked laugh',
                   'light': "warm lantern light, smoky amber haze, sailors' silhouettes behind",
                   'clean': 'scarlet off-shoulder blouse with a modest neckline and a tiered skirt',
                   'garment': 'a scarlet tavern jacket',
                   'pose': '',
                   'wide': "alone on a tiny stage in a smoky waterfront tavern, lanterns and sailors' silhouettes in "
                           'the haze, the harbour glittering beyond the door',
                   'motion': 'fingers strumming, hair swinging as she laughs, smoke drifting through lantern light'},
 'teller_drowned': {'heritage': 'Cornish woman',
                    'age': 29,
                    'face': 'pale, sea-green eyes, long wet dark hair strung with shells and pearls',
                    'home': 'Morwenna Teague, the Drowned Bride, pale and beautiful with sea-green eyes and long dark '
                            'wet hair strung with tiny shells and a strand of pearls, risen from the sea on the '
                            "moonlit deck of a trading junk, a ship's bell frozen mid-swing beside her",
                    'expression': 'a soft sad smile',
                    'light': 'a faint blue-green glow, moonlight, fog and still black water',
                    'clean': 'ivory wedding gown with a high lace collar and long sleeves, sea water dripping from the '
                             'hem',
                    'garment': 'a sea-damp ivory gown',
                    'pose': '',
                    'wide': 'alone on the moonlit deck of a ghostly trading junk, fog and still black water to the '
                            'horizon, the frozen bell beside her, a faint blue-green glow rising from the sea',
                    'motion': 'water dripping from her hair, the bell trembling, fog rolling over the deck'},
 'legend_otohime': {'heritage': 'Japanese woman',
                    'age': 30,
                    'face': 'tall, ink-black hair to her hips pinned with coral and gold',
                    'home': 'Princess Otohime, tall and exquisite with ink-black hair falling to her hips and pinned '
                            'with coral and gold, the daughter of the Dragon King in an undersea palace of coral and '
                            'lacquer, a small black lacquer box tied with a red cord in both hands, a great sea turtle '
                            'at her side',
                    'expression': 'an amused regal dangerous smile',
                    'light': 'shafts of green light falling through the water, pearl shimmer, deep teal',
                    'clean': 'high-collared sea-blue and silver court robe trailing in the water, ropes of pearls',
                    'garment': 'a sea-blue court robe with ropes of pearls',
                    'pose': '',
                    'wide': "alone in the great hall of the Dragon King's palace beneath the waves, coral pillars and "
                            'lacquer gates, shafts of green light, a great sea turtle gliding past',
                    'motion': 'hair and robe drifting in the current, the sea turtle gliding past, shafts of light '
                              'rippling'},
 'legend_passenger': {'heritage': 'Goan-Portuguese woman',
                      'age': 36,
                      'face': 'elegant, olive skin, dark hair under a black lace mantilla',
                      'garment': 'a deep wine-red travelling dress with pearls'},
 'legend_debtor': {'heritage': 'Peranakan Chinese woman',
                   'age': 44,
                   'face': 'poised, sleek dark chignon pinned with gold',
                   'garment': 'an embroidered emerald silk kebaya'},
 'legend_robe': {'heritage': 'Ryukyuan woman',
                 'age': 28,
                 'face': 'long wet black hair, pale skin dusted with sea-glitter',
                 'garment': 'a flowing robe of pale sea-silk'},
 'legend_clerk': {'heritage': 'Vietnamese woman',
                  'age': 33,
                  'face': 'slender, a long black braid, spectacles pushed up into her hair',
                  'garment': 'a fitted indigo ao dai jacket'},
 'bookkeeper': {'heritage': 'French-Indian woman',
                'age': 38,
                'face': 'dark hair pinned up, gold wire spectacles, ink-stained fingers',
                'home': "Mademoiselle Celeste Vautrin, the House's private bookkeeper seated upright at a rosewood "
                        'desk in a lamplit counting room above the Hong Kong wharf, a great crimson-bound ledger open '
                        'before her, quill in her ink-stained fingers, gold wire spectacles low on her nose',
                'expression': 'a wry appraising gaze over the rims',
                'light': 'candle glow, warm brass and silver highlights, deep red shadows, intimate',
                'clean': 'black silk blouse buttoned to the collar under an oxblood waistcoat, gold wire spectacles',
                'garment': "a tailored dark blue bookkeeper's jacket",
                'pose': '',
                'wide': 'alone in her lamplit counting room above the wharf, walls of crimson ledgers rising into '
                        'shadow, a window full of moonlit harbour behind her',
                'motion': 'candle flame flickering, the quill drawn slowly across her lower lip, a page turning'},
 'gamemaster': {'heritage': 'Armenian woman',
                'age': 44,
                'face': 'regal, dark hair swept up beneath a small gold diadem, a ruby collar',
                'home': 'Madame Anahit Sarkissian, the regal ringmistress-croupier presiding at a gilded gaming table '
                        'in a Calcutta merchant-palace hall, dark hair swept up beneath a small gold diadem, a ruby '
                        'collar necklace',
                'expression': "a queen's knowing smile",
                'light': 'chandelier and footlight glow on rosewood and gold leaf, amber and crimson velvet shadows, '
                         'opulent and regal',
                'clean': "crimson velvet ringmaster's tailcoat with gold braid and ermine lapels buttoned over a "
                         'high-collared white silk blouse with a lace jabot, gold waistcoat chain, white opera gloves',
                'garment': 'a crimson velvet tailcoat with gold braid',
                'pose': '',
                'wide': 'alone at the head of a vast gilded gaming palace at night, a long rosewood table stretching '
                        'away under crystal chandeliers, gold dice glowing before her, crimson velvet drapes and '
                        'marble columns',
                'motion': 'a measured gesture of her gloved hand, gold dice rolling across green baize, chandelier '
                          'light flickering',
                'props': [{'name': 'a jewelled brass bell', 'placement': 'table', 'away': True},
                          {'name': 'an ivory gavel', 'placement': 'table', 'away': True}]},
 'thieves': {'heritage': 'Tamil woman',
             'age': 31,
             'face': 'a long dark braid wound with jasmine, a brass nose-stud, mischievous grin',
             'home': 'Kamala "Magpie" Pillai, the pickpocket queen of a crowded Singapore quay market at night, long '
                     'dark braid wound with jasmine, a small brass nose-stud, one hand lifting a fat purse from a '
                     "captain's coat while the other holds a peacock feather and a china teacup",
             'expression': 'a mischievous grin as if you have already noticed and do not mind',
             'light': 'lantern-lit night market, warm amber lamps against a cool teal haze, playful sparkle on silk '
                      'and brass',
             'clean': 'teal silk jacket buttoned over an ivory high-collared blouse, a wide gold-threaded sash, '
                      'jasmine in her braid, bangles on one wrist',
             'garment': 'a teal silk jacket and stacked bangles',
             'pose': '',
             'wide': 'alone in a lantern-lit Singapore quay market at dusk, stalls and hanging lamps and sampans '
                     'receding behind her, a peacock feather in her hand and purses swinging from her sash, the crowd '
                     'a blur of silk and steam',
             'motion': 'peacock feather twirling between her fingers, purses swinging from her sash, her hand sliding '
                       'slyly into a coat pocket, lantern light flickering'}}

for _s in SHEETS.values():
    _s.update({_f: _s.get("battle_clean", "") if _f == "battle" else _s.get("clean", "") for _f in HIDDEN})

# The sheets as shipped. SHEETS is what is in force: apply() replaces it with the cast's saved sheets.
# The four legend women's clean sheets (Crimson Ledger, 6 Dec 2026), Taipan wording: no sultry looks.
_LEGEND_CLEAN = {
    "legend_passenger": {
        "home": "Dona Ines de Albuquerque, the widow travelling in secret, seated on a narrow bunk in a lamp-lit ship's "
                "cabin, a heavy purse and a rosary on the table, one hand on the cabin lock",
        "expression": "a hunted, glancing look",
        "light": "swaying lamplight, warm amber with deep shadow, a little hunted",
        "clean": "a deep wine-red travelling dress buttoned to the throat, a string of pearls, a lace shawl drawn about "
                 "her shoulders",
        "wide": "alone in a lamp-lit ship's cabin, a porthole full of moonlit sea, a heavy purse and a rosary on the "
                "table, trunks strapped shut behind her",
        "motion": "lamplight swaying, her rosary beads sliding through her fingers, a quick glance at the door"},
    "legend_debtor": {
        "home": "Nyonya Tan Bee-Lian, the Singapore shipping merchant standing at a desk in a harbour counting house, a "
                "stack of bills of lading and a lacquered fan",
        "expression": "a bright appraising smile that gives nothing away",
        "light": "warm harbour lantern light and the blue dusk through the window",
        "clean": "a fitted embroidered kebaya of emerald silk pinned closed to the collar over a sarong, jade bangles",
        "wide": "alone in the harbour counting house at dusk, harbour lanterns and godowns through the window behind "
                "her, a stack of bills of lading on the desk",
        "motion": "the lacquered fan opening and closing, harbour lanterns flickering, a slow appraising smile"},
    "legend_robe": {
        "home": "Lady Nami of the Foam, the sea goddess's daughter standing in moonlit surf by a rock, a gauzy feather "
                "robe folded over her arm, shells in her hair",
        "expression": "a playful, patient, dangerous smile",
        "light": "silver moonlight and green-blue glow off the water, droplets shining",
        "clean": "a flowing high-collared gown of pale sea-silk, shells in her hair, a gauzy feather robe folded over "
                 "her arm",
        "wide": "alone in moonlit surf by a black rock, foam curling round her ankles, green-blue light on the water",
        "motion": "hair drifting in the sea breeze, foam curling round her ankles, a faint sung note, the feather "
                  "robe stirring"},
    "legend_clerk": {
        "home": "Le Thi Hoa, the last clerk of the Ledger seated at a slanted writing desk in a lamp-lit Saigon counting "
                "room, a fat ledger and a red pen, torn ledger pages pinned along the wall behind her",
        "expression": "a dry, knowing look over the book",
        "light": "low lamplight, warm gold and deep blue shadow",
        "clean": "a fitted indigo ao dai buttoned to the high collar, spectacles pushed up into her hair",
        "wide": "alone in a lamp-lit counting room in Saigon, walls of torn ledger pages pinned into shadow, a fat "
                "ledger open on the slanted desk",
        "motion": "the red pen tapping the page, a page turning, lamplight flickering on the torn pages"},
}
for _k, _v in _LEGEND_CLEAN.items():
    SHEETS[_k].update(_v)
DEFAULTS = {k: dict(s) for k, s in SHEETS.items()}
