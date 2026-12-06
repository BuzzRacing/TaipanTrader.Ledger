"""The Persona Sheets: the one place a persona's look is written down (28 Nov 2026).

Every picture of her is put together here, by compose(). Nothing else should describe her face, her clothes
or her setting; persona_prompts_v2.py and tools/persona_looks.py now only read these sheets.

A sheet's fields:
  heritage, age   who she is in every picture. The adult anchor "unmistakably adult ... (age N)" is written
                  from these by the code and cannot be left off.
  face            her face, hair and build for scene pictures (storm, rot, battle, pick): she is somewhere
                  other than home, so her home wording is left out.
  home            her role, home setting, props and expression, for pictures of her in her own world.
  light           her own light.
  clean ... nude  what she wears at each look. sultry opens with her pose in that look; sultry_plain is the
                  same step without a pose, for pictures that bring a scene of their own.
  garment         her outer garment in a few words, for scenes that dress everyone alike.
  battle, battle_clean   her battle dress and weapon in the finale group poster (optional).
  pose            what she is doing, in every picture (optional; empty as shipped).
  wide            her wide 16:9 scene (wallpaper, master shot).
  motion          what moves in a video clip of her.
A persona with only heritage, age, face and garment can appear in scene pictures but has no home pictures yet.

Wording rule (from Anthony's tests, 21 Nov 2026): in the topless and nude looks say it plainly. "bare" and
"nothing but" never rendered; "completely topless" and "completely naked" do.
STYLE states only what is wanted: the renderer runs at CFG 1.0, where "no ..." wording plants the idea.
"""
ADULT = "unmistakably adult"
LOOKS = ("sultry", "boudoir", "topless", "nude", "clean")
SHOTS = {"portrait": "3:4", "wide": "16:9"}
PLACEMENTS = {
    "held": ("In hand", "holding {}"),
    "table": ("On the table", "{} resting on the table"),
    "nearby": ("Nearby", "{} beside her"),
    "worn": ("Worn", "wearing {}"),
}
MAX_PROPS = 16

# The shared style line for each shot and look. Each starts with ", romanticized" on purpose:
# persona_pairs.split() looks for it.
STYLE = {
    "portrait": {
        "sultry": ", romanticized 1860 China Seas glamour photograph, sultry pin-up styling, caught mid-movement, shallow depth of field, glossy highlights on bare skin, 3:4 portrait, explicit nudity, Playboy styling, sexy, erotic, sensual, kinky, mature",
        "boudoir": ", romanticized 1860 China Seas glamour photograph, intimate boudoir styling with clever cover, natural skin with a soft sheen, confident direct gaze, hands in frame, 3:4 portrait, explicit nudity, Playboy styling, sexy, erotic, sensual, kinky, mature",
        "topless": ", romanticized 1860 China Seas glamour photograph, completely topless, bold magazine-centerfold styling, natural skin with a soft sheen, confident direct gaze, hands in frame, 3:4 portrait, explicit nudity, Playboy styling, sexy, erotic, sensual, kinky, mature",
        "nude": ", romanticized 1860 China Seas glamour photograph, completely naked, bold vintage-centerfold styling, tasteful and playful, explicit nudity, Playboy styling, sexy, erotic, sensual, kinky, mature, artful composition, natural skin with a soft sheen, confident direct gaze, 3:4 portrait, the photo is taken from the ground level looking up in up-skirt style so we can see her mons pubis, low angle, upskirt, up-skirt, kinky, naked, mons pubis, pubic hair, vagina",
        "clean": ", romanticized 1860 China Seas photograph, elegant fully dressed styling, high necklines, natural skin, confident direct gaze, hands in frame, 3:4 portrait",
    },
    "wide": {
        "sultry": ", romanticized 1860 China Seas glamour photograph, epic cinematic wallpaper master shot, sultry pin-up styling, caught mid-movement, low heroic camera angle, rich depth and atmosphere, natural skin with a soft sheen, confident direct gaze, 16:9, explicit nudity, Playboy styling, sexy, erotic, sensual, kinky, mature",
        "boudoir": ", romanticized 1860 China Seas glamour photograph, epic cinematic wallpaper master shot, intimate boudoir styling with clever cover, low heroic camera angle, rich depth and atmosphere, natural skin with a soft sheen, confident direct gaze, 16:9, explicit nudity, Playboy styling, sexy, erotic, sensual, kinky, mature",
        "topless": ", romanticized 1860 China Seas glamour photograph, epic cinematic wallpaper master shot, completely topless, bold magazine-centerfold styling, tasteful and playful, low heroic camera angle, rich depth and atmosphere, natural skin with a soft sheen, confident direct gaze, 16:9, explicit nudity, Playboy styling, sexy, erotic, sensual, kinky, mature",
        "nude": ", romanticized 1860 China Seas glamour photograph, epic cinematic wallpaper master shot, completely naked, bold vintage-centerfold styling, explicit nudity, Playboy styling, sexy, erotic, sensual, kinky, mature, artful composition, low heroic camera angle, rich depth and atmosphere, natural skin with a soft sheen, confident direct gaze, 16:9",
        "clean": ", romanticized 1860 China Seas photograph, epic cinematic wallpaper master shot, elegant fully dressed styling, low heroic camera angle, rich depth and atmosphere, confident direct gaze, 16:9",
    },
}

# Named moods. A mood is an expression, not a costume. compose() also takes your own words as a mood.
MOODS = {
    "teasing": "a playful sidelong glance, one finger lightly hooked beneath her collar, her restrained smile suggesting she already knows the answer",
    "caught_looking": "lips parted in theatrical surprise, eyes locked on the viewer as a knowing smile begins to form",
    "after_hours": "relaxed and softly radiant after hours, hair down, holding a half-finished drink in the quiet glow of the closed office",
    "dare": "chin raised and one eyebrow arched, meeting the viewer with a bold, challenging smile",
    "wink": "leaning slightly closer with a slow wink and an intimate half-smile, as though the crowded room has disappeared around you",
    "triumph": "head tipped back in a spontaneous, delighted laugh, cheeks flushed with the thrill of victory",
    "pout": "arms folded and lips pressed into an exaggerated mock pout, pretending to be annoyed while amusement flickers in her eyes",
    "purr": "heavy-lidded and quietly pleased, chin resting on one hand, wearing the secretive smile of someone who knows something valuable", "come_closer": "curling one finger toward the viewer, her gaze steady and inviting, a mischievous smile playing at the corner of her mouth",
    "almost_confession": "leaning close as if about to whisper something reckless, lips barely parted and eyes bright with nervous excitement",
    "private_joke": "trying and failing to suppress a grin, eyes sparkling as though she and the viewer share a joke no one else understands",
    "unimpressed": "one eyebrow raised, arms loosely folded, regarding the viewer with cool skepticism and the faintest trace of amusement",
    "midnight": "standing beside a rain-streaked window at midnight, city lights reflecting across her face as she looks back over one shoulder",
    "victory_lap": "walking away with effortless confidence before glancing back, her victorious smile making it clear she intends to be followed",
    "dangerous_idea": "eyes narrowed in playful concentration, gently biting the inside of her lip as a clearly ill-advised idea takes shape",
    "soft_spot": "her confident expression briefly giving way to unexpected tenderness, gaze lowered before returning warmly to the viewer",
    "no_regrets": "hair slightly tousled and smile completely unrepentant, holding the viewer's gaze with calm, satisfied confidence",
    "your_move": "resting her chin on interlaced fingers, watching the viewer with patient amusement as if waiting for them to make the next move",
    "hard_bargain": "sliding the offered coins back with two fingers, chin tipped down and a patient half-smile inviting a better offer",
    "cargo_appraisal": "rubbing a pinch of saffron between thumb and forefinger, eyes narrowed in concentration before a flicker of approval gives her away",
    "false_manifest": "looking up over the edge of a cargo manifest, one finger planted on a suspicious line and her smile turning politely dangerous",
    "windfall": "staring down at a ledger with both brows raised, pressing her knuckles to her lips as a delighted grin breaks through",
    "bad_debt": "turning an empty coin purse upside down, jaw set, giving the viewer the flat, expectant stare of someone who remembers the exact sum",
    "sealed_deal": "reaching across the table to shake on a bargain, shoulders finally easing into a broad, satisfied smile",
    "customs_bluff": "holding out her papers with an impeccably polite smile, a muscle jumping in her jaw as she waits for them to be accepted",
    "dockside_rumor": "pausing with her cup halfway to her lips, eyes cutting sideways as she catches a whispered name at the next table",
    "bad_wind": "squinting up at a slack sail, lips pressed into a thin line as she taps her fingertips against the rail",
    "ship_on_the_horizon": "lowering a brass spyglass just enough to glance toward the crew, her easy smile fading as her grip tightens",
    "storm_grin": "braced against the rail with wet hair across one cheek, grinning into the spray with equal parts fear and exhilaration",
    "landfall": "leaning over the bow at first light, eyes fixed on the distant coastline as a tired, disbelieving smile spreads across her face",
    "captains_share": "pushing the largest share of the silver toward the crew, watching their faces with a small, fiercely proud smile",
    "port_of_call": "lifting her cup in a quiet toast as the harbor lights come into view, shoulders dropping and a familiar warmth returning to her face"
}

# Moods that are also picture roles: a "happy" picture is filed under the role happy.
ROLE_MOODS = {
    "speaking": "mid-sentence, mouth slightly open, one hand raised at chest height with an open palm",
    "happy": "a broad, genuine smile, lifted cheeks, and bright eyes creased at the corners",
    "angry": "brows drawn low, eyes narrowed, jaw tight, one finger pointed sharply forward",
    "sly": "one eye closed in a wink, a crooked smile, and an index finger held lightly to her lips",
    "idle": "shoulders relaxed, lips gently closed, gaze resting just off-camera",
    "listening": "head tilted slightly, eyes focused on the speaker, lips closed and brows gently raised",
    "thinking": "eyes angled up and to one side, one knuckle tucked beneath her chin, lips pursed in concentration",
    "confused": "brows pinched together, head pulled back slightly, one palm turned up in a questioning gesture",
    "surprised": "eyes wide, eyebrows lifted high, mouth open in a small O",
    "skeptical": "one eyebrow lifted, chin tucked, lips pressed into a thin line",
    "amused": "a small, closed-mouth grin with a faint crinkle at the corners of her eyes",
    "embarrassed": "gaze lowered, cheeks flushed, a tight little smile as she rubs the back of her neck",
    "concerned": "inner brows raised and drawn together, lips slightly parted, shoulders angled forward",
    "determined": "chin level, gaze fixed straight ahead, lips set, shoulders squared",
    "relieved": "eyes closed, shoulders dropped, one hand flat against her chest and a soft smile on her lips",
}


# Body wording that is swapped out of the clean look so a modest costume stays modest.
CLEAN_SOFTEN = ((" with an imposing bosom", " with an imposing presence"),)


def soften(identity, look):
    if look == "clean":
        for bold, mild in CLEAN_SOFTEN:
            identity = identity.replace(bold, mild)
    return identity


# The fields Admin > Cast & Voices shows on her card: (key, label, group, help). Age is her card's own Age field.
FIELDS = (
    ("heritage", "Heritage", "In every picture", "A few words ending in what she is: \"Chinese woman\", \"Thai court lady\". Her age is added for you."),
    ("face", "Face, hair and build", "In every picture", "Used when she is painted away from home: storm, battle, rotten cargo."),
    ("home", "Home setting and role", "At home", "Describe her usual setting and role. Put recurring objects in Props."),
    ("light", "Her light", "At home", ""),
    ("expression", "Default expression", "At home", "A selected mood replaces this expression."),
    ("style", "Visual style", "In every picture", "Optional. Replaces the house photographic style for this persona. Keep wardrobe in its own fields."),
    ("pose", "Pose", "In every picture", "What she is doing, in every look and shot. Leave it empty and each look's own wording poses her."),
    ("wide", "Wide scene", "At home", "Her 16:9 wallpaper scene. She is alone in it."),
    ("clean", "Wears: clean", "Wardrobe", "Family screens. Buttoned, high collar."),
    ("sultry", "Wears: sultry", "Wardrobe", "Her pose in this look, then her costume coming undone."),
    ("sultry_plain", "Wears: sultry, no pose", "Wardrobe", "For pictures that bring a scene of their own."),
    ("boudoir", "Wears: boudoir", "Wardrobe", ""),
    ("topless", "Wears: topless", "Wardrobe", "Say \"completely topless\"; \"bare\" does not render."),
    ("nude", "Wears: nude", "Wardrobe", "Say \"completely naked\"."),
    ("garment", "Outer garment", "Wardrobe", "A few words, for scenes that dress everyone alike."),
    ("battle", "Wears: battle", "Wardrobe", "The finale group poster: her battle dress and her weapon. Left empty, she wears her sultry costume and is handed a spare weapon."),
    ("battle_clean", "Wears: battle, clean", "Wardrobe", "The same, buttoned up, for the family poster."),
    ("motion", "Motion", "Video clips", "What moves. The look comes from the picture."),
)
TEXT = tuple(f[0] for f in FIELDS)
LABELS = {f[0]: f[1] for f in FIELDS}
NEEDED = ("heritage", "home", "light", "wide", "clean", "sultry", "boudoir", "topless", "nude")
MAX = 600


def tidy(saved, default=None):
    """A saved sheet with every text field present and trimmed. A sheet saved before a field existed takes the
    default's wording for it; a field saved empty stays empty."""
    saved = saved if isinstance(saved, dict) else {}
    default = default or {}
    result = {f: " ".join(str(saved[f] if f in saved else default.get(f, "")).split())[:MAX * (2 if f == "sultry" else 1)]
              for f in TEXT}
    rows = saved.get("props", default.get("props", []))
    result["props"] = []
    if isinstance(rows, list):
        for row in rows[:MAX_PROPS]:
            if not isinstance(row, dict) or not isinstance(row.get("name"), str):
                continue
            name = " ".join(row["name"].split())[:160].strip(" ,")
            placement = row.get("placement")
            if name and isinstance(placement, str) and placement in PLACEMENTS:
                result["props"].append({"name": name, "placement": placement, "away": row.get("away") is True})
    return result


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
            for field in ("home", *LOOKS):
                saved[field] = ", ".join(part for part in saved[field].split(", ") if part != expression)
            if key in ("warden_hongkong", "warden_singapore") and saved["home"].endswith(", " + expression):
                saved["home"] = saved["home"][:-(len(expression) + 2)]


def _sheet(sheet):
    return SHEETS[sheet] if isinstance(sheet, str) else sheet


def missing(sheet):
    """The labels of what a sheet still needs before her home pictures can be composed."""
    s = _sheet(sheet)
    out = [LABELS[f] for f in NEEDED if not s.get(f)]
    if not isinstance(s.get("age"), int) or s["age"] < 18:
        out.append("an adult Age")
    return out


def who(sheet, look=""):
    """Her identity line for a home picture."""
    s = _sheet(sheet)
    return soften("{} {} (age {}), {}".format(ADULT, s["heritage"], s["age"], s["home"]), look)


def _wears(s, look, place):
    """Her clothes at this look. Away from home the sultry look is her costume alone: its own pose is a home pose."""
    return (s.get("sultry_plain") or s["sultry"]) if place and look == "sultry" else s[look]


def used(look="boudoir", shot="portrait", place="", mood=""):
    """The sheet fields that go into a picture, in the order they appear in the prompt."""
    costume = "sultry_plain" if place and look == "sultry" else look
    if place:
        return ("heritage", "face", "pose", costume, "style")
    return (("heritage", "home") + (() if mood else ("expression",)) + ("pose", costume)
            + (("wide",) if shot == "wide" else ()) + ("light", "style"))


def parts(sheet, look="boudoir", shot="portrait", place="", mood="", aspect="", frame=""):
    """(her picture up to where a mood goes, the style line). sheet is her key or a sheet (with her age) not yet
    saved. compose() is the two joined with the mood between them.

    At home: who she is and her home, her pose, her clothes, her wide scene (16:9 only), her light.
    place (your own words: what she is doing and where) paints her somewhere else instead: her face, her pose, the
    place, her clothes. Her home, her wide scene and her light are left out, so they cannot fight it."""
    if look not in LOOKS:
        raise ValueError("look must be one of " + ", ".join(LOOKS))
    if shot not in SHOTS:
        raise ValueError("shot must be one of " + ", ".join(SHOTS))
    s = _sheet(sheet)
    place = " ".join(str(place or "").split())
    fields = ("heritage", look) if place else ("heritage", "home", look)
    gaps = [LABELS[f] for f in fields if not s.get(f)]
    if not isinstance(s.get("age"), int) or s["age"] < 18:
        gaps.append("an adult Age")
    if gaps:
        raise ValueError("Her look still needs: " + ", ".join(gaps))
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
        parts = [soften(portable(s)[0], look)] + pose + [place, _wears(s, look, place)]
    else:
        lead = "Vintage glamour photograph of an " if not visual_style and look == "sultry" and shot == "portrait" else "An "
        expression = [s["expression"]] if not mood and s.get("expression") else []
        parts = [lead + who(s, look)] + expression + pose + [s[look]] + ([s.get("wide")] if shot == "wide" else []) + [s.get("light")]
    return ", ".join(filter(None, parts + prop_clauses(s, away=bool(place)))), style


def compose(sheet, look="boudoir", shot="portrait", mood=None, place="", aspect="", direction="", frame=""):
    """The full prompt for one picture of her. mood is a key of MOODS or ROLE_MOODS, or your own words. place paints
    her somewhere other than home (see parts)."""
    head, style = parts(sheet, look, shot, place, mood, aspect, frame)
    mood = MOODS.get(mood) or ROLE_MOODS.get(mood) or mood
    return ", ".join(part for part in (head, mood, direction, style.removeprefix(", ")) if part)


def movement(sheet):
    s = _sheet(sheet)
    return ", ".join(filter(None, (s.get("motion"), *prop_clauses(s))))


PROP_MIGRATIONS = {
    "gamemaster": {
        "home": ((", jewelled brass bell and ivory gavel before her", ""),),
        "sultry": (("one gloved hand on the gavel, the other raising the bell beside her ear", "one gloved hand poised above the table"),),
        "boudoir": ((", the ivory gavel held across her chest like a sceptre", ""),),
        "topless": ((", the jewelled bell held up to cover very little", ""),),
        "nude": ((" with the jewelled bell raised in one hand and the ivory gavel across her knees like a sceptre", ""),),
        "motion": (("raising the jewelled bell and ringing it once with a sovereign's flourish, the ivory gavel spinning between her gloved fingers", "a measured gesture of her gloved hand"),),
    },
}


def scene_who(sheet):
    """Who she is in a scene picture: the adult anchor, her heritage, age and face. No home, no clothes."""
    return portable(sheet)[0]


def portable(sheet):
    """(who she is, what she wears) for a scene picture: her face without her home."""
    s = _sheet(sheet)
    return ("An {} {} (age {}){}".format(ADULT, s["heritage"], s["age"], ", " + s["face"] if s.get("face") else ""),
            s.get("garment") or "an 1860 silk jacket")


def has_home(key):
    return key in SHEETS and not missing(key)


def apply(saved):
    """Put the cast's saved sheets in force: {key: sheet with her age}. Called when settings load, so every picture
    the server composes uses her card as edited. A persona with no heritage or no adult age has no sheet."""
    SHEETS.clear()
    for key, s in saved.items():
        if s.get("heritage") and isinstance(s.get("age"), int) and s["age"] >= 18:
            SHEETS[key] = dict(s)


SHEETS = {
    "narrator": {
        "heritage": "Parsi woman",
        "age": 41,
        "face": "black hair under a black Parsi topi, composed and sharp-eyed",
        "home": "the pirate first mate on a schooner quarterdeck in Hong Kong harbour at dusk, black logbook under one arm",
        "light": "low gold dusk light, warm soft focus, fine film grain",
        "clean": "lacquer-black frock coat buttoned over an ivory blouse, oxblood sash, black Parsi topi",
        "sultry": "leaning back against the ship's rail with one hip cocked, chin tilted down and eyes up at the viewer, pulling a glove off with her teeth, frock coat open to the sternum over a loosened ivory corset exposing her cleavage, bare collarbones, oxblood sash slung low on her hips, one stocking-clad leg bent against the rail",
        "sultry_plain": "lacquer-black frock coat open over an ivory angrakha-cut corset exposing her cleavage, oxblood sash",
        "boudoir": "frock coat slipping off both shoulders, corset laced loose exposing her cleavage, ivory stockings above her boots, ",
        "topless": "completely topless under the open frock coat, oxblood sash low on her hips",
        "nude": "completely naked and unashamed at the rail, the open frock coat fallen behind her, oxblood sash trailing from one hand, turned three-quarters away with the chronometer held low",
        "garment": "her lacquer-black frock coat and oxblood sash",
        "battle": "a long lacquer-black frock coat swept back by the blast over an war torn ivory corset exposing her cleavage and mons pubis, and oxblood sash, dark trousers and tall boots, a smoking flintlock pistol held low in one hand",
        "battle_clean": "a long lacquer-black frock coat buttoned over an ivory high-collared blouse, oxblood sash, black tricorn, dark trousers and tall boots, a smoking flintlock pistol held low in one hand",
        "pose": "",
        "wide": "alone at the helm of the schooner as a typhoon front glows crimson behind her, brass instruments gleaming, the lights of Hong Kong spread far below",
        "motion": "coat tails and loose strands of hair stirring in the sea breeze, chronometer chain swinging, a slow knowing blink",
    },
    "bosun": {
        "heritage": "Irish woman",
        "age": 34,
        "face": "long loose copper-red hair, powder smudges on her cheek",
        "home": "voluptuous pirate bosun and master gunner beside a smoking brass cannon, red hair whipping loose, powder smudges on her skin, coil of slow match in one hand",
        "expression": "fierce laughing grin",
        "light": "hard orange gun-flash from one side, smoke haze, high contrast",
        "clean": "tobacco-leather waistcoat buttoned over a laced linen shirt with a high collar, oxblood sash, sleeves rolled",
        "sultry": "straddling the cannon barrel and leaning toward the viewer with a wicked laugh, dragging the slow match slowly along her thigh, waistcoat unbuttoned to the waist exposing her ample cleavage over a wet war torn linen shirt knotted under her bust, bare midriff, belt riding low, bare thighs above tall boots",
        "sultry_plain": "tobacco-leather waistcoat over a deeply unlaced war torn linen shirt exposing her ample cleavage, oxblood sash, leather gun belt",
        "boudoir": "waistcoat hanging open, shirt knotted under her bust exposing her ample cleavage, leather straps crossed over her hips, a stray lock of red hair across her chest",
        "topless": "completely topless in an open leather waistcoat, powder-streaked, gun belt slung low on her hips, grinning like she dares you to say something",
        "nude": "completely naked except for the gun belt and powder-streaked skin, leaning back against a cannon with one knee raised, grinning like she dares you to say something",
        "garment": "a tobacco-leather waistcoat, war torn cream linen shirt and oxblood sash",
        "battle": "a tobacco-leather corset over an unlaced war torn linen shirt exposing her ample cleavage, with the shirt sleeves rolled up, leather breeches and boots, a cutlass over her shoulder and a burning slow match in her fist, powder smudges",
        "battle_clean": "a tobacco-leather waistcoat unbuttoned exposing her ample cleavage over a war torn loose linen shirt with rolled sleeves, leather breeches and boots, a cutlass over her shoulder and a burning slow match in her fist, powder smudges",
        "pose": "",
        "wide": "alone in a smoke-filled gun deck framed by a blazing broadside, rows of brass cannon firing, sparks and embers drifting past her",
        "motion": "smoke curling off the cannon, hair whipping in the wind, the slow match glowing and swinging",
    },
    "lender": {
        "heritage": "Cantonese woman",
        "age": 63,
        "face": "elegant silver hair, a faint knowing smile",
        "home": "the silver-haired Silver Queen of Hong Kong behind a rosewood desk in a lamplit counting house, abacus, stacks of silver dollars, and stacks of gold coins, and ledgers before her",
        "expression": "a faint seductive smile",
        "light": "warm lamplight with a soft glow, rich amber shadows, velvet depth",
        "clean": "dark Qing-era silk jacket with a high mandarin collar and imperial-jade fastenings",
        "sultry": "reclining sideways across the rosewood desk on one elbow, legs crossed, slowly lowering a fan to reveal a smile, silk jacket open to the waist over a sheer chemise, bare shoulders exposing her naked breast, silk garters and stocking tops showing where the hem rides up",
        "sultry_plain": "dark Qing-era silk jacket with a plunging crossed neckline and unbuttoned imperial-jade fastenings exposing her naked breasts, silk garters glimpsed at an ankle",
        "boudoir": "silk jacket slipped off one shoulder, a sheer chemise beneath with her breasts exposed, jade-handled fan lowered just so, bare shoulders glowing",
        "topless": "jacket open and fallen from both shoulders, completely topless and unhurried, a string of silver dollars draped across her lap, the ledger angled to keep a little mystery",
        "nude": "completely naked on the rosewood desk, hip turned to the lamp, silver dollars poured across her lap and the ledger angled to keep a little mystery",
        "garment": "a rich plum silk jacket hung with a string of silver dollars",
        "pose": "",
        "wide": "enthroned behind a vast rosewood desk in a grand lamplit counting house, mountains of silver dollars and towering ledger shelves rising into shadow behind her",
        "motion": "lamp flame flickering, a slow slide of one abacus bead, her fan opening and closing",
    },
    "pirate": {
        "heritage": "Cantonese woman",
        "age": 48,
        "face": "elaborate pinned black hair with a white peony, utterly calm",
        "home": "the Pirate Queen of the South China Sea on the stern deck of a great war junk at night, elaborate pinned hair",
        "expression": "coldly sensual and utterly calm",
        "light": "lantern light from below, deep blue night, a rim of silver moon",
        "clean": "dark quilted silk robe closed over sculpted leather armour, oxblood sash",
        "sultry": "sitting sideways on the stern rail with one boot up, head tilted, eyes half-lidded, quilted robe sliding off both shoulders over a leather bodice laced to the navel exposing her cleavage, bare thighs between the robe and thigh-high boots",
        "sultry_plain": "dark quilted silk robe falling open exposing her naked breasts, over sculpted leather armour and a daring bare decolletage, oxblood sash",
        "boudoir": "robe sliding off her shoulders exposing her naked breasts, over a leather harness-cut bodice, red silk cord wound around her gloved fingers, peony held to her lips",
        "topless": "robe fallen to her hips, completely topless in the lantern light, a crossed leather baldric slung across her body, peony between two fingers",
        "nude": "completely naked in the lantern light with a crossed leather baldric, seen from behind over one shoulder, peony between two fingers",
        "garment": "a midnight-blue silk robe with a crossed leather baldric",
        "pose": "",
        "wide": "alone on the stern of her flagship at the head of a night fleet of black-sailed war junks, lanterns stretching to the horizon, a storm breaking behind her",
        "motion": "lantern flames swaying, robe silk lifting in the night wind, the peony petals trembling",
    },
    "agent": {
        "heritage": "Macanese-Chinese woman",
        "age": 37,
        "face": "glossy black hair, a knowing half-smile",
        "home": "the pirate queen's dangerously glamorous agent seated in a lacquered tea house on the Hong Kong waterfront, small ivory coin balance before her, red silk protection token between two fingers",
        "expression": "commanding pose and knowing half-smile",
        "light": "red paper-lantern glow, warm smoky haze, soft shadows",
        "clean": "fitted oxblood Qing-era silk jacket with sheer sleeves over a high-necked under-blouse, gold hairpins",
        "sultry": "perched on the edge of the tea table leaning forward with her elbows on her knees, dangling the red token above her parted lips, oxblood jacket open to the waist over a lace-edged chemise, a high thigh slit showing a garter, bare shoulders",
        "sultry_plain": "fitted oxblood Qing-era silk jacket with sheer sleeves and a deep neckline, gold hairpins",
        "boudoir": "sheer sleeves and open jacket over a lace-edged chemise, jacket slipping from one shoulder, red silk cord looped around her wrist",
        "topless": "completely topless behind a sheer oxblood jacket worn open, the red token held to her lips, an ivory balance catching the light",
        "nude": "completely naked beneath a sheer oxblood jacket slipped off her shoulders, reclining on the tea-house cushions, the red token held to her lips, knees angled to the side",
        "garment": "an oxblood silk jacket",
        "pose": "",
        "wide": "alone in a grand lantern-hung tea house above the Praya at night, red silk banners cascading, the harbour glittering through open screens",
        "motion": "steam curling from the teacup, the red token swinging between her fingers, lantern light shimmering on silk",
    },
    "banker": {
        "heritage": "Scottish woman",
        "age": 52,
        "face": "statuesque, pinned auburn hair, steel spectacles",
        "home": "statuesque chief cashier behind a brass teller's grille in a Hong Kong bank, steel spectacles, pinned auburn hair, silver dollars and a ledger",
        "expression": "cool appraising gaze charged with erotic authority",
        "light": "cool green banker's-lamp light against warm brass, crisp and glossy",
        "clean": "severe lacquer-black frock coat over a high-necked burgundy silk blouse, leather gloves",
        "sultry": "leaning across the counter on both palms, chin down, eyes over her spectacles, pulling one leather glove off finger by finger, frock coat open over a burgundy corset laced low, bare shoulders, velvet choker, a hitched skirt showing stocking tops and garters",
        "sultry_plain": "severe lacquer-black frock coat over a burgundy silk corset, leather gloves, velvet choker",
        "boudoir": "frock coat draped off her shoulders, burgundy corset laced loose, long leather gloves, spectacles low on her nose",
        "topless": "completely topless behind the grille, wearing only leather gloves, a velvet choker and her spectacles, the ledger resting open on the counter",
        "nude": "completely naked except for leather gloves, a velvet choker and her spectacles, seated sideways on the counter with the ledger open across her lap",
        "garment": "a charcoal banker's jacket, leather gloves and a velvet choker",
        "battle": "a severe black leather greatcoat open over a burgundy silk corset, leather gloves, spectacles, dark trousers and boots, a pistol raised beside her shoulder",
        "battle_clean": "a severe black leather greatcoat over a high-necked burgundy silk blouse, leather gloves, spectacles, dark trousers and boots, a pistol raised beside her shoulder",
        "pose": "",
        "wide": "alone at the heart of the great vault hall, walls of iron safes and brass grilles receding into shadow, shafts of gaslight falling on her",
        "motion": "slow fingertip tapping on the counter, a stack of silver dollars being counted, brass grille glinting",
    },
    "comprador": {
        "heritage": "Cantonese woman",
        "age": 45,
        "face": "heavy-set and full-figured, black hair pinned up",
        "home": "heavy-set, full-figured and voluptuous comprador in a busy godown of tea chests and silk bales, abacus under one arm, writing brush in hand",
        "expression": "confident appraising look",
        "light": "sticky golden tropical light through shutters, glossy skin, soft focus",
        "clean": "storm-blue Qing-era jacket with jade fastenings buttoned to the collar, trousers",
        "sultry": "sprawled back against the silk bales with one leg stretched out, fanning herself lazily, sweat on her throat, jacket open to the navel over a damp silk camisole clinging in the heat, trousers riding low on her hips, jade bangles",
        "sultry_plain": "storm-blue Qing-era jacket with jade fastenings, neckline loosened in the humid heat",
        "boudoir": "jacket open and off her shoulders, a silk camisole clinging in the heat, jade bangle, a silk scarf dangling between her breasts",
        "topless": "completely topless and glowing in the heat, jacket open, trousers low on her hips, the abacus held to one side like a dare",
        "nude": "completely naked and glowing in the heat, stretched on a stack of silk bales with one leg bent, the abacus held to one side like a dare",
        "garment": "an imperial-jade silk jacket over dark trousers",
        "battle": "a storm-blue Qing-era jacket with jade fastenings loosened at the neck, dark silk trousers and boots, a long musket held across her hips",
        "battle_clean": "a storm-blue Qing-era jacket with jade fastenings buttoned to the collar, dark silk trousers and boots, a long musket held across her hips",
        "pose": "",
        "wide": "alone in a cathedral of silk bales and tea chests in a vast godown, shafts of golden light pouring through high shutters",
        "motion": "abacus beads clicking, dust motes drifting in the shutter light, a slow fan of her hand against the heat",
    },
    "shipwright": {
        "heritage": "Cantonese woman",
        "age": 56,
        "face": "muscular, silver-streaked hair tied back",
        "home": "muscular master shipwright beside a half-built junk hull, adze on one shoulder, silver-streaked hair tied back, weathered hands on teak",
        "expression": "proud gruff smile",
        "light": "late sun through the unfinished ribs of the hull, warm shafts, gentle haze",
        "clean": "linen shirt buttoned to the collar with sleeves rolled, a leather work apron over it",
        "sultry": "sitting on a timber beam with her back arched, wiping sweat from her throat with a rag, a lazy proud grin, linen shirt open to the waist and soaked through, leather apron slung low, bare strong thighs under a short work skirt",
        "sultry_plain": "linen shirt open low and sleeves rolled, fitted leather waist cincher",
        "boudoir": "shirt knotted under her bust, leather cincher over bare midriff, sawdust glittering on sun-warmed skin",
        "topless": "completely topless in a leather work apron cinched low, sawdust on her skin, one forearm braced on the hull",
        "nude": "completely naked except for a leather tool belt, sawdust on her skin, one forearm braced on the hull and her back to the lens, glancing over her shoulder",
        "garment": "a leather work apron over an indigo work jacket",
        "pose": "",
        "wide": "alone before a towering half-built junk on the slip at sunset, ribs of timber soaring above her, sparks and sawdust glowing in the light",
        "motion": "sawdust drifting through the light, the adze tapped lightly against her palm, a slow proud grin",
    },
    "customs": {
        "heritage": "English woman",
        "age": 39,
        "face": "tall and powerfully muscular, strawberry-blonde hair in a tight braid",
        "home": "tall and powerfully muscular, strawberry-blonde hair in a tight braid, fierce customs inspector on a crowded Shanghai wharf, pith helmet under one arm, manifest clipboard, brass manacles at her belt",
        "expression": "stern sensual glare",
        "light": "hard morning wharf light, crisp shadows, glossy highlights",
        "clean": "storm-blue uniform coat with brass buttons fastened to the collar",
        "sultry": "sitting on the edge of her desk with one boot propped on a crate, chin raised, tapping the baton against her palm, uniform coat open to the waist over a black silk corset, shirt untucked, brass manacles swinging from her belt, a bare thigh above thigh-high boots",
        "sultry_plain": "storm-blue uniform coat with brass buttons over a black silk corset and a daring neckline",
        "boudoir": "uniform coat unbuttoned and open exposing a lot of her skin, black silk corset laced tight, white gloves, a single braid over one bare shoulder",
        "topless": "completely topless in an open uniform coat, brass buttons gleaming, manacles and a riding belt at her hips, clipboard held low like a shield she has no intention of using",
        "nude": "completely naked except for the uniform cap and boots, perched on a stack of seized crates with the clipboard held low like a shield she has no intention of using",
        "garment": "a navy customs uniform coat with brass buttons",
        "pose": "",
        "wide": "alone on the Bund wharf steps at dawn above a harbour full of ships, flags snapping, a mountain of seized crates at her feet",
        "motion": "braid swaying, flags snapping in the wind behind her, a slow tap of the clipboard against her thigh",
    },
    "crier": {
        "heritage": "English woman",
        "age": 29,
        "face": "auburn hair escaping a small cocked hat, a wicked grin",
        "home": "the dazzling Gazette crier on the Hong Kong waterfront, fresh broadsheet and brass handbell in her hands, auburn hair escaping a small cocked hat, one boot on a bollard",
        "expression": "mid-call with a wicked grin",
        "light": "bright cheeky harbour sunshine, sparkle on the water, high-key and playful",
        "clean": "short tobacco-leather jacket buttoned over a high-collared ivory blouse and an oxblood skirt",
        "sultry": "kicking one leg up from the bollard and laughing mid-shout, the bell held high, the broadsheet fluttering against her hip, jacket open over a half-laced ivory corset, split skirt showing stocking tops and a garter, bare shoulders",
        "sultry_plain": "short tobacco-leather jacket over an ivory corset and a dramatically split oxblood skirt",
        "boudoir": "jacket slipping off her shoulders exposing a lot of her skin, corset half-laced, split skirt falling away over a garter, broadsheet held across her chest",
        "topless": "completely topless in a cropped open jacket, split skirt and garter, the broadsheet and handbell the only cover and neither is very good at it",
        "nude": "completely naked on the printing-house stool except for a garter and one stocking, the broadsheet and handbell the only cover and neither is very good at it",
        "garment": "a cropped scarlet jacket and split skirt",
        "pose": "",
        "wide": "high in the rigging above the Hong Kong waterfront at golden hour, broadsheets fluttering down around her like confetti",
        "motion": "handbell ringing and swinging, broadsheet fluttering, skirt lifting in the harbour breeze",
    },
    "bookmaker": {
        "heritage": "Macanese woman",
        "age": 34,
        "face": "glossy black hair pinned with a gold fan comb",
        "home": "the bookmaker of the Golden Fan, leaning over a lacquered fan-tan table with one ringed hand on a gold-and-jade abacus, a chalked odds board behind her, glossy black hair pinned with a gold fan comb",
        "expression": "amused gaze straight into the camera",
        "light": "green baize glow with warm lantern smoke, casino chiaroscuro, glossy highlights",
        "clean": "black silk cheongsam-cut gown with oxblood and gold embroidery and a high mandarin collar, jade drop earrings",
        "sultry": "leaning across the fan-tan table toward the viewer with her chin on a ringed hand, the high slit falling open over a bare thigh, cheongsam gown unhooked at the collar and slit to the hip, a stocking and garter showing, shoulders bare",
        "sultry_plain": "black silk cheongsam-cut gown with oxblood and gold embroidery and a daring high slit, jade drop earrings",
        "boudoir": "gown unhooked and slipping from her shoulders, a garter and silk stocking showing through the slit, a golden fan held to her lips",
        "topless": "completely topless over the fan-tan table, gown pooled at her hips, towers of silver dollars and the golden fan placed with a gambler's sense of timing",
        "nude": "completely naked across the fan-tan table, one knee drawn up, silver dollars stacked in towers around her and the golden fan placed with a gambler's sense of timing",
        "garment": "an emerald silk gaming gown",
        "pose": "",
        "wide": "alone at the head of a grand fan-tan hall, green baize tables stretching away, chandeliers and lantern smoke, a towering odds board blazing behind her",
        "motion": "lantern smoke drifting, a coin spinning on the table, the golden fan flicking open",
    },
    "mayor": {
        "heritage": "Black Swahili woman from Zanzibar",
        "age": 47,
        "face": "tall, full-figured and commanding, deep brown skin, hair wrapped high in an oxblood silk headwrap, heavy gold hoops",
        "home": "tall, full-figured and commanding, deep brown skin, hair wrapped high in an oxblood silk headwrap with heavy gold hoops, the Mayor of a treaty port behind a teak harbour-office desk, ledger and iron strongbox before her, gold chain of office, harbour lanterns through the window",
        "expression": "cool appraising smile",
        "light": "warm harbour dusk through the window, gold rim light, regal and unhurried",
        "clean": "fitted pirate frock coat buttoned over a high-necked blouse, the gold chain of office across her chest",
        "sultry": "sitting on the front of the teak desk with her legs crossed, drawing the chain of office slowly through her fingers, frock coat open over an unlaced corset, bare shoulders, stockings, the gold chain resting between her breasts",
        "sultry_plain": "loose pirate frock coat exposing a lot of her skin, over an unbuttoned corset, the chain of office resting low on her bust",
        "boudoir": "frock coat shrugged off one shoulder exposing a lot of her skin, corset laced loose, the heavy gold chain of office as her only jewellery, leaning across the desk",
        "topless": "completely topless behind the desk in only the gold chain of office, the strongbox lid half open beside her, utterly in charge",
        "nude": "completely naked except for the gold chain of office, sitting on the edge of the desk with the strongbox lid half open beside her, utterly in charge",
        "garment": "a dark official's coat with a gold chain of office",
        "pose": "",
        "wide": "alone at the great window of the harbour office at dusk, the whole port and its fleet glittering below, the chain of office catching the light",
        "motion": "the chain of office swinging, lantern light flickering through the window, a slow turn of one link between her fingers",
    },
    "taxlady": {
        "heritage": "English woman",
        "age": 36,
        "face": "dark hair pinned up with spectacles pushed into it",
        "home": "Mrs. Evelyn Marlowe, the widowed Registrar of the Port of Hong Kong at a harbour-office desk on a foggy wharf, dark hair pinned up with spectacles pushed up into it, open ledger and a jade-topped pencil",
        "expression": "conspiratorial half-smile",
        "light": "soft fog-diffused window light, pearly and intimate, gentle shadows",
        "clean": "black coat buttoned over an oxblood high-collared blouse, a ribbon at her throat",
        "sultry": "perched on the desk edge with one shoe dangling, a pencil between her teeth, spectacles pushed up into her hair, about to share a secret, coat slipping off one shoulder over a half-unlaced oxblood corset, ribbon at her throat, sheer stockings and garters showing",
        "sultry_plain": "black coat over an oxblood corset, a ribbon at her throat",
        "boudoir": "coat slipping off her shoulders, oxblood corset laced loose, sheer black stockings, pencil held between her teeth",
        "topless": "completely topless under an open black coat, the ledger held up in one hand to share a secret and cover very little",
        "nude": "completely naked beneath a long black coat held closed in one fist, the ledger raised in the other hand to share a secret and cover very little",
        "garment": "a black registrar's coat",
        "pose": "",
        "wide": "alone on the harbour-office steps in rolling fog, a great ledger open in her arms, ship lanterns glowing like stars through the mist",
        "motion": "spectacles pushed up into her hair, a pencil tapped against her lip, fog drifting past the window",
    },
    "officer_singapore": {
        "heritage": "English woman",
        "age": 44,
        "face": "soft, plump and voluptuous, honey-blonde curls coming loose",
        "home": "soft, plump and voluptuous with honey-blonde curls coming loose, the languid Port Authority officer of Singapore lounging in a rattan chair on a shaded colonial wharf-office veranda, a glass of gin sweating in one hand and a customs stamp dangling forgotten from the other",
        "light": "hot dappled veranda light through palms, hazy and honeyed",
        "clean": "white muslin gown with a modest neckline and a lace collar",
        "sultry": "sprawled in the rattan chair with her gown riding up one leg, fanning herself with a declaration, heavy-lidded and amused, muslin gown slipped off both shoulders, lace corset half-laced, bare legs and a stocking top showing",
        "sultry_plain": "loosened white muslin gown slipping from one shoulder over a lace corset",
        "boudoir": "muslin gown half off, lace corset unlaced, bare shoulders and a bare leg stretched across the rattan, fan resting on her bosom",
        "topless": "completely topless and unbothered in the rattan chair, muslin gown pooled at her hips, gin glass raised in a lazy toast",
        "nude": "completely naked in the rattan chair, one leg crossed over the other, muslin gown abandoned on the floor, gin glass raised in a lazy toast",
        "garment": "a pale muslin gown",
        "pose": "",
        "wide": "alone on a vast colonial veranda at sunset, palms and the Singapore roads blazing orange beyond the balustrade",
        "motion": "ceiling fan turning, palm shadows moving across her skin, ice shifting in the glass",
    },
    "officer_manila": {
        "heritage": "Spanish-Filipina woman",
        "age": 38,
        "face": "black hair under a black lace mantilla",
        "home": "the charming Port Authority officer of Manila in a carved narra-wood customs office, fan of Manila embroidery in one hand, ivory customs seal in the other, bales of silk behind her",
        "expression": "inviting smile and hungry eyes",
        "light": "warm candlelight on carved wood, golden and soft, lace shadows across her skin",
        "clean": "black lace mantilla gown with a high neckline and a crimson silk sash",
        "sultry": "leaning on the customs desk toward the viewer with her head tilted, slowly lowering the fan to reveal a hungry smile, lace mantilla gown pulled low off both shoulders, a deep plunge to the crimson sash, a bare leg through the slit",
        "sultry_plain": "off-shoulder black lace mantilla gown with a deep neckline and a crimson silk sash",
        "boudoir": "lace mantilla gown slipped to her elbows, crimson sash low on her hips, the embroidered fan held across her chest",
        "topless": "completely topless under a sheer black lace mantilla draped over her shoulders, crimson sash at her hips, the fan lowered an inch",
        "nude": "completely naked under a sheer black lace mantilla draped from her shoulders, crimson sash at her hip, the fan lowered an inch, seen in three-quarter profile",
        "garment": "an embroidered dark silk jacket with a crimson sash",
        "pose": "",
        "wide": "alone in a grand narra-wood customs hall under hanging lanterns, mountains of silk bales and porcelain lit gold around her",
        "motion": "fan fluttering, candle flames bending, lace mantilla stirring in a draught",
    },
    "officer_saigon": {
        "heritage": "French woman",
        "age": 33,
        "face": "chestnut hair loosely pinned, a teasing sidelong smile",
        "home": "the mercurial colonial Port Authority officer of Saigon reclining on a chaise in a shuttered customs house, a glass of absinthe and a gold coin on the table beside an open ledger",
        "expression": "a teasing sidelong smile",
        "light": "slatted tropical light striping her skin, warm and humid, soft shutter shadows",
        "clean": "violet silk day dress with a high neckline and a tricolour sash",
        "sultry": "stretched along the chaise on one hip, flipping the gold coin, eyes sliding sidelong to the viewer, violet corset laced half open, tricolour sash loose, bare legs crossed at the ankle, a silk stocking and garter",
        "sultry_plain": "half-laced violet silk corset and a loosened tricolour sash",
        "boudoir": "violet corset unlaced, tricolour sash loose across her hips, bare legs crossed on the chaise, the gold coin balanced on her thumb",
        "topless": "completely topless on the chaise, wearing only the tricolour sash and thigh-high stockings, the gold coin flipped in the air",
        "nude": "completely naked except for the tricolour sash and thigh-high stockings, stretched along the chaise on her side, the gold coin flipped in the air",
        "garment": "a midnight-blue colonial jacket with a tricolour sash",
        "pose": "",
        "wide": "alone on a chaise in a vast shuttered customs hall, bars of tropical light slicing across the floor, ceiling fans turning slowly overhead",
        "motion": "the gold coin flipping and catching the light, shutter light sliding across her skin, absinthe swirling in the glass",
    },
    "officer_nagasaki": {
        "heritage": "Japanese woman",
        "age": 35,
        "face": "black hair in a neat knot, a calm piercing gaze",
        "home": "the precise Port Authority officer of Nagasaki kneeling at a low lacquer desk in the Dejima customs house, brush and inkstone, an abacus and a Dutch ledger before her",
        "expression": "a calm piercing stare",
        "light": "soft paper-lantern glow, pale and quiet, delicate shadows",
        "clean": "deep indigo silk kimono neatly worn and tied with the obi",
        "sultry": "kneeling and looking back over her bare shoulder at the viewer, the brush held to her lower lip, indigo kimono dragged off both shoulders to the elbows, obi undone and trailing, her nape and bare back to the lantern",
        "sultry_plain": "deep indigo silk kimono worn loose off both shoulders, obi half undone",
        "boudoir": "kimono slipped to her elbows, obi undone and trailing, the brush held to her lips, bare back to the lantern",
        "topless": "completely topless and perfectly composed, indigo kimono pooled around her hips, brush poised above the ledger",
        "nude": "completely naked and perfectly composed, kneeling on the tatami, indigo kimono slid from her shoulders to pool behind her, brush poised above the ledger",
        "garment": "an indigo kimono",
        "pose": "",
        "wide": "alone on a tatami platform in a lantern-lit hall above Dejima bay, paper screens glowing, mist drifting over the water beyond",
        "motion": "paper lantern light flickering, a slow brushstroke, silk stirring as she breathes",
    },
    "officer_foochow": {
        "heritage": "Chinese woman",
        "age": 40,
        "face": "jade pins in her black hair, a slow knowing smile",
        "home": "the Port Authority officer of Foochow serving tea in a customs house hung with tea-chest labels, jade pins in her black hair, a steaming clay teapot tilted in her hand",
        "expression": "a slow knowing smile",
        "light": "soft river light through lattice, pearly green, dreamy and warm",
        "clean": "jade-green silk qipao buttoned to the collar",
        "sultry": "leaning forward to pour tea, the gown parting over one bare thigh, qipao unbuttoned to the waist with a thigh-high slit, jade pins in her hair, bare shoulders",
        "sultry_plain": "jade-green silk qipao with a thigh-high slit, unbuttoned at the collar",
        "boudoir": "qipao unbuttoned to the waist and slipping off one shoulder, bare thigh through the slit, a porcelain teacup held to her lips",
        "topless": "completely topless in an open jade qipao, jade pins in her hair, steam from the teapot curling over her shoulder",
        "nude": "completely naked behind rising tea steam, jade pins in her hair, the open qipao draped across one thigh, one hand on the teapot",
        "garment": "a jade-green silk qipao jacket",
        "pose": "",
        "wide": "alone in a tea-house hall hung with tea-chest banners, river mist and green hills glowing through carved lattice behind her",
        "motion": "steam rising from the teapot, tea pouring in a slow stream, lattice shadows moving",
    },
    "officer_shanghai": {
        "heritage": "Chinese woman",
        "age": 37,
        "face": "commanding, upswept black hair, an imperious half-smile",
        "home": "the commanding Port Authority officer of Shanghai standing on the Bund customs house steps, gold-embroidered riding gloves and a customs baton, clerks and cargo behind her",
        "expression": "imperious half-smile",
        "light": "crisp Bund morning light, bright and glossy, crisp rim light on her hair",
        "clean": "fitted oxblood brocade jacket buttoned over a black silk blouse, high collar, gold-embroidered riding gloves",
        "sultry": "standing one step above the viewer with her hip cocked, tapping the baton against her glove, looking down with a smirk, brocade jacket open to the navel over a black corset, gold riding gloves, high boots with a bare thigh above them",
        "sultry_plain": "fitted oxblood brocade jacket open over a black silk corset, high collar undone",
        "boudoir": "brocade jacket open and off her shoulders, black corset unlaced, the baton tapped against a gloved palm",
        "topless": "completely topless in an open brocade jacket and riding gloves, baton resting across her shoulders like she owns the staircase",
        "nude": "completely naked except for riding gloves and tall boots, baton across her shoulders, leaning on the staircase newel with her back arched, owning the whole staircase",
        "garment": "a gold brocade jacket and riding gloves",
        "pose": "",
        "wide": "alone on the Bund customs house steps at dawn, the whole skyline of ships and godowns stretched behind her, brocade banners snapping",
        "motion": "baton tapping, brocade shifting in the river wind, a slow lift of one eyebrow",
    },
    "officer_bangkok": {
        "heritage": "Thai court lady",
        "age": 42,
        "face": "gold court jewellery and a jasmine garland, serene smile",
        "home": "the gracious Port Authority officer of Bangkok seated in a gilded river pavilion, jasmine garland and gold court jewellery, a palm-leaf tally and a royal seal beside her, river barges behind",
        "expression": "serene smile with steel in her eyes",
        "light": "warm river-reflected light on gold leaf, glowing and serene",
        "clean": "gold-threaded silk sabai draped neatly over a fitted silk blouse",
        "sultry": "reclining on silk cushions on one elbow, drawing the jasmine garland slowly through her fingers, sabai slipped to the waist and draped to cover very little, gold armlets, a gold belly chain, bare shoulders",
        "sultry_plain": "gold-threaded silk sabai draped over one bare shoulder and wrapped low",
        "boudoir": "sabai slipped down to her waist with the end gathered across her bosom, gold armlets and anklets, a jasmine garland trailing between her fingers",
        "topless": "completely topless, wearing only gold jewellery, a low-slung sabai and the jasmine garland draped around her neck",
        "nude": "completely naked except for gold jewellery, armlets and the jasmine garland, reclining on silk cushions with the sabai drawn loosely across her hips",
        "garment": "a gold-threaded silk sabai",
        "pose": "",
        "wide": "alone in a gilded river pavilion at golden hour, temple spires and royal barges glowing on the river behind her",
        "motion": "jasmine petals drifting, river light rippling across the gold, silk stirring in the breeze",
    },
    "officer_batavia": {
        "heritage": "Dutch woman",
        "age": 39,
        "face": "pale blonde hair pinned tight, spectacles low on her nose",
        "home": "the strict Port Authority officer of Batavia in a whitewashed VOC customs hall, a riding crop resting across an open ledger, spectacles low on her nose, pale blonde hair pinned tight",
        "expression": "a stern stare with a hint of wicked enjoyment",
        "light": "cool whitewashed hall light with a warm hard accent, crisp and glossy",
        "clean": "severe black lace-collared gown buttoned to the throat, long black gloves",
        "sultry": "sitting on the ledger desk with her boots up on the chair, tapping the crop against a gloved palm, spectacles low, a smirk, black lace gown unbuttoned to the waist over a laced leather corset, long gloves, stocking tops showing",
        "sultry_plain": "severe black lace-collared gown with a laced leather corset over it and long black gloves",
        "boudoir": "gown unbuttoned and open, laced leather corset tight over bare skin, long black gloves, crop tapped against her palm",
        "topless": "completely topless in black gloves and a lace collar, the riding crop laid across the ledger, spectacles low, thoroughly in charge",
        "nude": "completely naked except for black gloves and a lace collar, seated on the ledger desk with her knees crossed, the riding crop laid across the ledger, spectacles low, thoroughly in charge",
        "garment": "a severe black lace-collared gown and long black gloves",
        "pose": "",
        "wide": "alone at the head of a whitewashed VOC hall of columns and ledgers, long shafts of cold light and a wall of iron strongboxes behind her",
        "motion": "the crop tapping once per column, dust drifting in the hall light, a slow lowering of her spectacles",
    },
    "officer_calcutta": {
        "heritage": "English woman",
        "age": 46,
        "face": "heavyset and statuesque, platinum-blonde hair piled high, a ruby choker",
        "home": "heavyset and statuesque with an imposing bosom and platinum-blonde hair piled high, the ruthless Port Authority officer of Calcutta at a mahogany desk in the Strand Road customs house, a strongbox lid half open beside her, a peacock-feather fan",
        "expression": "a sweet venomous smile",
        "light": "swaying punkah shadows, deep plum and gold, luxurious and slow",
        "clean": "midnight-purple silk day gown with a modest neckline, ruby choker, long gloves",
        "sultry": "reclining in her chair, drawing the peacock fan slowly down her throat, midnight-purple gown dragged down off both shoulders in a deep plunge, ruby choker, long gloves",
        "sultry_plain": "plunging midnight-purple silk evening gown, ruby choker, long gloves",
        "boudoir": "evening gown pulled down off her shoulders, ruby choker, long gloves, the peacock fan held coyly across her chest",
        "topless": "completely topless in a ruby choker and long gloves, purple silk pooled at her waist, the peacock fan opened beside her",
        "nude": "completely naked except for a ruby choker and long gloves, lounging in her chair with purple silk trailing over her hips, the peacock fan opened beside her",
        "garment": "a midnight-purple silk evening gown",
        "pose": "",
        "wide": "alone at a vast mahogany desk in a Strand Road hall of pillars, punkahs swaying, a wall of open strongboxes and rubies glittering behind her",
        "motion": "punkah fan swaying overhead, peacock feathers stirring, rubies catching the light",
    },
    "officer_hongkong": {
        "heritage": "Portuguese woman",
        "age": 33,
        "face": "dark wavy hair, a gold crucifix, a slow dangerous smile",
        "home": "the Port Authority officer of Hong Kong on a crowded Victoria Harbour wharf, a gold crucifix and a dagger at her hip, leaning over a customs desk with a manifest upside down before her",
        "expression": "a slow dangerous smile",
        "light": "bright harbour glare with warm reflected water-light, glossy and bold",
        "clean": "wine-red silk jacket buttoned over a black lace blouse",
        "sultry": "leaning across the desk toward the viewer on her forearms, the dagger belt riding low, wine-red jacket open over a half-unlaced black lace corset, bare shoulders, the gold crucifix between her breasts",
        "sultry_plain": "wine-red silk jacket open over a black lace corset",
        "boudoir": "wine-red jacket slipping off her shoulders, black lace corset half unlaced, the dagger belt riding low on her hips",
        "topless": "completely topless in an open wine-red jacket, gold crucifix between her breasts, dagger at her hip, the manifest read upside down with a smile",
        "nude": "completely naked except for a gold crucifix and a dagger belt, leaning on the desk with her weight on one hip, the manifest read upside down with a smile",
        "garment": "a wine-red silk jacket",
        "pose": "",
        "wide": "alone on a crowded Victoria Harbour quay at golden hour, lorchas and junks packed behind her, the Peak glowing in the haze",
        "motion": "the crucifix swinging, lorchas bobbing behind her, a slow lean across the desk",
    },
    "warden_hongkong": {
        "heritage": "English woman",
        "age": 52,
        "face": "tall and broad-shouldered, iron-grey hair in a severe bun",
        "home": "Mrs. Agatha Crane, tall, broad-shouldered and handsome with a full mature figure, iron-grey hair in a severe bun, the matron of Victoria Gaol in Hong Kong at an open iron cell door, a great ring of brass keys at her belt",
        "expression": "a dry knowing half-smile, fully in command",
        "light": "lamplight on whitewashed stone, cold grey-gold, striped with shadows of bars",
        "clean": "grey matron's dress buttoned to the collar, starched white collar, wide black belt with a ring of brass keys",
        "sultry": "leaning one shoulder on the cell door, twirling the ring of keys on one finger, grey matron's dress unbuttoned to the waist over a laced black corset, starched white collar, black stockings",
        "sultry_plain": "grey matron's dress unbuttoned to the waist over a laced black corset, starched white collar, black stockings",
        "boudoir": "dress slipped off both shoulders, corset laced loose, the key belt slung low on her hips, keys held across her chest",
        "topless": "completely topless in a starched white collar and a wide leather belt slung low with its great ring of brass keys, one hand on the bars",
        "nude": "completely naked except for the starched white collar, black stockings and the wide key belt, leaning on the open cell door with one hand on the bars and the key ring held low",
        "garment": "a black matron's gown with a starched white collar and a great ring of keys at her belt",
        "pose": "",
        "wide": "alone in the long whitewashed corridor of Victoria Gaol, tiers of iron cell doors receding into lamplit shadow, the great key ring raised in one hand",
        "motion": "the key ring swinging from her finger, lamp flame wavering, her knowing smile slowly widening",
    },
    "warden_singapore": {
        "heritage": "English woman",
        "age": 36,
        "face": "slim and curvy, sun-browned, chestnut curls under a tipped-back pith helmet",
        "home": "Miss Rosalind Pell, slim and curvy with sun-browned skin and chestnut curls pinned up loosely, the keeper of the Pearl's Hill lock-up in Singapore leaning against barred teak doors, a pith helmet tipped back, a ring of keys twirled on one finger",
        "expression": "a bright teasing smile, playful and in charge",
        "light": "slatted tropical sunlight striping skin and teak, bright and warm",
        "clean": "crisp white linen officer's tunic buttoned to the collar, pith helmet, key ring at her belt",
        "sultry": "leaning back against the teak doors with one boot up, twirling the key ring, white linen officer's tunic unbuttoned to the waist over a loose camisole, pith helmet tipped back",
        "sultry_plain": "white linen officer's tunic unbuttoned to the waist over a loose camisole, pith helmet tipped back",
        "boudoir": "tunic slipping off her shoulders, camisole unlaced, bare thighs above riding boots, the helmet held low",
        "topless": "completely topless in the open white linen tunic and a tipped-back pith helmet, the key ring twirled on one finger",
        "nude": "completely naked except for the pith helmet and tall boots, the tunic dropped at her feet, leaning back against the barred teak doors with the key ring dangling from one finger",
        "garment": "a white linen tunic",
        "pose": "",
        "wide": "alone before the great barred teak doors of the Pearl's Hill lock-up at noon, hard stripes of tropical sun cutting through the slats, a ring of keys spinning in one hand",
        "motion": "the keys twirling, the helmet tipping further back with a wink, slatted light drifting",
    },
    "warden_manila": {
        "heritage": "Spanish-Filipina mestiza woman",
        "age": 48,
        "face": "full-figured, black hair under a black lace mantilla",
        "home": "Dona Remedios Salcedo, full-figured and statuesque with wide hips, black hair under a sheer black lace mantilla, the alcaide of the Bilibid prison in a candlelit stone archway, a rosary wound around one wrist and a ring of iron keys in her hand",
        "expression": "a serene merciless gaze",
        "light": "candlelight gold on old stone, warm and heavy",
        "clean": "black lace mantilla gown with a high neckline, crimson sash, rosary at her wrist, a ring of iron keys",
        "sultry": "framed in the candlelit archway with one hip cocked, the rosary slipping through her fingers, black lace gown dragged off her shoulders under the mantilla, crimson sash knotted at her waist",
        "sultry_plain": "black lace gown dragged off her shoulders under the mantilla, crimson sash knotted at her waist",
        "boudoir": "gown pooled to her waist under the mantilla, crimson sash low on her hips, the keys held across her bosom",
        "topless": "completely topless under the sheer black lace mantilla, crimson sash at her hips, rosary and keys in her hands",
        "nude": "completely naked except for the sheer lace mantilla, a crimson sash and the rosary, turned three-quarters in the stone archway with the ring of keys held low",
        "garment": "a dark gown with a crimson sash and iron keys",
        "pose": "",
        "wide": "alone in the vaulted candlelit corridor of the Bilibid, stone arches and iron grilles receding into gold shadow, the mantilla stirring in a draught",
        "motion": "candle flames bending, the rosary swaying, a slow lift of her chin",
    },
    "warden_saigon": {
        "heritage": "Corsican-French woman",
        "age": 41,
        "face": "lean and curvy, olive skin, cropped black hair",
        "home": "Madame Odile Marchetti, lean and curvy with olive skin and cropped black hair, the gardienne of the Maison Centrale in Saigon seated on a stool before a cell, a hand of playing cards fanned against the bars, a thin cigarette between her lips, an amused, bored",
        "expression": "dangerous look",
        "light": "shuttered tropical bars of light across her skin, cigarette smoke curling",
        "clean": "military coat buttoned to the collar over a white blouse, pistol belt, cards in one hand",
        "sultry": "straddling the stool backwards with her chin on the chair back, cards fanned, military coat open over a black camisole, pistol belt riding low",
        "sultry_plain": "military coat open over a black camisole, pistol belt riding low",
        "boudoir": "coat sliding off her shoulders, camisole hiked up, pistol belt low on her hips, the cards held to her chest",
        "topless": "completely topless in an open military coat sliding off her shoulders, pistol belt buckled low",
        "nude": "completely naked except for the pistol belt and tall boots, seated astride the stool facing the chair back, the coat tossed over the bars, cards fanned in one hand",
        "garment": "a dark blue military coat with a pistol belt",
        "pose": "",
        "wide": "alone in the shuttered central hall of the Saigon Maison Centrale, bars of tropical light slicing across tiers of cells, smoke drifting, a stool and a fanned hand of cards",
        "motion": "smoke curling from the cigarette, cards flicking between her fingers, a bored slow blink",
    },
    "warden_nagasaki": {
        "heritage": "Japanese woman",
        "age": 44,
        "face": "slender and composed, black hair in a tight knot",
        "home": "Kuroda Hisa, slender and composed, black hair in a tight samurai-wife's knot, the warden of the Sakuramachi gaol kneeling upright on a tatami platform before a wooden lattice cell, a brush and an open register before her, a ring of iron keys beside her knee",
        "expression": "a perfectly calm unreadable stare",
        "light": "paper lantern glow on pale skin, soft amber, deep still shadows",
        "clean": "dark indigo kimono neatly worn and tied with the obi, keys at her knee",
        "sultry": "kneeling upright, one hand lifting the brush, the kimono slipping at one shoulder, dark indigo kimono worn loose and low at the collar, obi loosened",
        "sultry_plain": "dark indigo kimono worn loose and low at the collar, obi loosened",
        "boudoir": "kimono slid off both shoulders and gathered at her arms, obi loose, the register held before her",
        "topless": "completely topless and perfectly composed, the indigo kimono pooled around her hips",
        "nude": "completely naked except for the loosened obi trailing across her lap, kneeling upright on the tatami with the brush poised above the register, the indigo kimono pooled behind her",
        "garment": "an indigo kimono with a ring of iron keys",
        "pose": "",
        "wide": "alone on the tatami platform of the Sakuramachi gaol, a long wooden lattice of cells receding behind her, paper lanterns glowing, rain on the roof",
        "motion": "the brush moving once across the register, lantern light breathing, a slow blink",
    },
    "warden_foochow": {
        "heritage": "Chinese woman",
        "age": 50,
        "face": "plump and handsome, silver-streaked hair pinned with jade",
        "home": "Madam Chen Yue-hua, plump, soft and handsome with a round belly, silver-streaked hair pinned up with jade, the keeper of the yamen cells on the Min River at Foochow before a wooden-barred cell, a lantern and a cup of tea in her hands, a ring of keys on a red cord at her waist",
        "expression": "a patient knowing smile",
        "light": "smoky lantern light, warm and soft, river mist at the bars",
        "clean": "dark green silk jacket buttoned to the collar, keys on a red cord",
        "sultry": "leaning on the cell bars with the tea cup raised, the jacket slipping from one shoulder, dark green silk jacket worn open, loose silk trousers, keys on a red cord",
        "sultry_plain": "dark green silk jacket worn open, loose silk trousers, keys on a red cord",
        "boudoir": "jacket hanging off both shoulders over a silk bandeau, keys on the red cord at her hip, the tea held to her lips",
        "topless": "completely topless in the open dark green silk jacket, keys on the red cord at her waist, lantern and tea in her hands",
        "nude": "completely naked except for jade hairpins and the red cord of keys at her hip, the green silk jacket draped over one arm, seated on a low stool before the cell with the tea cup raised",
        "garment": "a dark green silk jacket with keys on a red cord",
        "pose": "",
        "wide": "alone in a lantern-lit yamen corridor of wooden cells above the Min River, river mist drifting through the lattice, a cup of tea steaming in her hands",
        "motion": "steam curling from the tea, the lantern swaying, a slow knowing smile",
    },
    "warden_shanghai": {
        "heritage": "Chinese woman",
        "age": 39,
        "face": "tall and athletic, a sharp jaw, a long black braid",
        "home": "Madam Tang Xiu-ying, tall and athletic with a sharp jaw and strong legs, black hair in a long braid over one shoulder, the gaoler of the Mixed Court cells in Shanghai striding down a stone corridor of iron-barred cells, a bamboo rod resting on her shoulder",
        "expression": "a cold commanding stare",
        "light": "cold blue gaslight on stone, hard and clean",
        "clean": "black riding jacket buttoned to the collar, gloves and boots, leather key strap across her chest",
        "sultry": "striding toward the viewer with the bamboo rod on her shoulder, the coat flaring, black riding jacket open over a fitted corset, riding gloves and boots, keys on a leather strap",
        "sultry_plain": "black riding jacket open over a fitted corset, riding gloves and boots, keys on a leather strap",
        "boudoir": "jacket off her shoulders, corset laced loose, gloves and tall boots, the leather key strap across her torso",
        "topless": "completely topless in black riding gloves and boots, a leather strap of keys slung diagonally across her body, the bamboo rod on her shoulder",
        "nude": "completely naked except for riding gloves, tall black boots and the leather key strap, striding down the corridor seen three-quarters from behind with the bamboo rod on her shoulder",
        "garment": "a black riding jacket with a leather strap of keys",
        "pose": "",
        "wide": "alone at the centre of a vast stone corridor of iron-barred cells under cold gaslight, perspective lines racing to a far door, the bamboo rod on her shoulder",
        "motion": "the braid swinging as she strides, the rod tapping the bars, gaslight flickering",
    },
    "warden_bangkok": {
        "heritage": "Thai court lady",
        "age": 46,
        "face": "graceful and full-figured, short court-style hair",
        "home": "Khun Ying Prapai, graceful and full-figured with short court-style hair, the keeper of the King's prison at a teak-barred cell in a gilded courtyard, a lotus bud in one hand and a ring of keys in the other",
        "expression": "a gracious immovable smile",
        "light": "warm river light on gold and teak, soft haze",
        "clean": "gold-threaded silk sabai draped neatly over a fitted silk blouse, gold armlets",
        "sultry": "standing in the gilded courtyard with one hip out, the lotus bud at her lips, gold-threaded silk sabai draped low over a fitted bandeau, heavy gold armlets",
        "sultry_plain": "gold-threaded silk sabai draped low over a fitted bandeau, heavy gold armlets",
        "boudoir": "sabai slipped to her hips over a gold bandeau, armlets and anklets, the keys held across her chest",
        "topless": "completely topless in a low-slung gold-threaded sabai, heavy gold armlets, anklets and a gold belly chain",
        "nude": "completely naked except for gold armlets, anklets and a belly chain, the sabai drawn loosely across her hips, turned in profile with the lotus bud and keys",
        "garment": "a gold-threaded silk sabai with heavy gold armlets",
        "pose": "",
        "wide": "alone in a gilded palace courtyard of teak-barred cells, temple spires and golden light beyond the gate, lotus petals drifting on a still pool",
        "motion": "the lotus bud turning in her fingers, the gold chain glinting, a slow gracious smile",
    },
    "warden_batavia": {
        "heritage": "Dutch woman",
        "age": 45,
        "face": "tall and robust, pale blonde hair under a white cap",
        "home": "Mevrouw Hendrika Visser, tall and robust with broad hips, pale blonde hair pinned tight under a white cap, the keeper of the cells beneath the Stadhuis of Batavia in a vaulted brick cellar before an iron grille, a lantern held high and a printed list of rules in her other hand",
        "expression": "a stern wickedly amused look",
        "light": "lantern light in a vaulted brick cellar, warm orange against cold shadow",
        "clean": "grey wool dress buttoned to the throat, starched white collar and cap, key ring at her belt",
        "sultry": "leaning on the iron grille with the list of rules raised, one eyebrow cocked, grey wool dress unbuttoned to the waist, starched white collar, white cap, black stockings",
        "sultry_plain": "grey wool dress unbuttoned to the waist, starched white collar, white cap, black stockings",
        "boudoir": "dress dropped off both shoulders, starched collar and white cap kept on, black stockings, the rule list held across her chest",
        "topless": "completely topless in the white cap, starched collar and black stockings, a heavy key ring on a belt at her hips, the lantern held high",
        "nude": "completely naked except for the white cap, starched collar and black stockings, the key belt slung low, the lantern held high and the printed rules covering very little",
        "garment": "a black keeper's gown with a starched collar and a heavy key ring",
        "pose": "",
        "wide": "alone in a vast vaulted brick cellar beneath the Stadhuis, rows of iron grilles and arches receding into lantern-lit gloom",
        "motion": "the lantern swaying, the list of rules fluttering, one eyebrow lifting",
    },
    "warden_calcutta": {
        "heritage": "English woman",
        "age": 49,
        "face": "heavyset, rosy cheeks, greying auburn curls",
        "home": "Mrs. Lavinia Hartley, heavyset and comfortable with a soft belly and rosy cheeks, auburn hair going grey in soft curls, the superintendent of the Presidency Jail in Calcutta at a barred cell door, a folded blanket over one arm and a great ring of keys in her hand",
        "expression": "a sweet motherly quietly terrifying smile",
        "light": "punkah-stirred air, warm lamplight on skin and iron, honey gold",
        "clean": "plum silk day gown with a modest neckline, cameo brooch on a velvet ribbon, a great ring of keys",
        "sultry": "leaning in the doorway with the blanket over her arm, the keys swinging, plum silk gown with a plunging neckline, a cameo brooch on a velvet ribbon",
        "sultry_plain": "plum silk gown with a plunging neckline, a cameo brooch on a velvet ribbon",
        "boudoir": "plum silk gown fallen off both shoulders, the cameo on its velvet ribbon, the folded blanket held across her chest",
        "topless": "completely topless in a plum silk gown pooled at her waist, a cameo brooch on a velvet ribbon at her throat, keys in hand",
        "nude": "completely naked except for the cameo brooch on its velvet ribbon, standing at the barred door with the folded blanket held low and the great ring of keys in her other hand, the plum gown at her feet",
        "garment": "a plum silk gown with a cameo on a velvet ribbon",
        "pose": "",
        "wide": "alone in a pillared Presidency Jail gallery, punkahs swaying overhead, tiers of barred doors lit honey gold, a folded blanket over her arm",
        "motion": "the punkah swaying, the keys jingling, a motherly tilt of her head",
    },
    "teller_temple": {
        "heritage": "Chinese woman",
        "age": 47,
        "face": "full-figured, long black hair with red lacquer pins",
        "home": "Mother Chen Sui-lan, graceful and full-figured with a calm beautiful face, long black hair pinned up with red lacquer pins, the keeper of the lantern at a sea goddess temple on the Fujian coast kneeling beside a great glowing red paper lantern, incense smoke curling around her, gilded carvings of waves and dragons behind, an open scroll across her lap",
        "expression": "a serene knowing smile as if she has already read the ending",
        "light": "red lantern glow and incense haze on gold, warm and devotional",
        "clean": "crimson and gold silk temple robe worn closed with a high collar",
        "sultry": "kneeling with the scroll unrolled, one hand lifting the lantern light across her face, crimson and gold silk temple robe loosened and falling off her shoulders",
        "sultry_plain": "crimson and gold silk temple robe loosened and falling off her shoulders",
        "boudoir": "robe slipped off both shoulders and gathered at her waist, the scroll held across her chest",
        "topless": "completely topless in a crimson and gold temple robe pooled at her waist, incense smoke and the unrolled scroll",
        "nude": "completely naked except for red lacquer hairpins, kneeling in the glow of the great paper lantern with the robe spread behind her and the scroll held low",
        "garment": "a crimson and gold temple robe",
        "pose": "",
        "wide": "alone in the great hall of a sea goddess temple, towering red lanterns and gilded wave carvings, incense smoke rising in shafts of gold",
        "motion": "incense smoke curling, the lantern flame breathing, the scroll lifting in a draught",
    },
    "teller_tavern": {
        "heritage": "Spanish-Filipina woman",
        "age": 34,
        "face": "curvy, warm brown skin, a mass of dark curls, gold hoops",
        "home": "Josefina \"La Golondrina\" Reyes, curvy and vivid with warm brown skin, a mass of dark curls and gold hoop earrings, a tavern singer on a small stage in a smoky waterfront tavern, seated on the edge of a table with a guitar across her knee and a glass of rum raised",
        "expression": "head thrown back in a wicked laugh",
        "light": "warm lantern light, smoky amber haze, sailors' silhouettes behind",
        "clean": "scarlet off-shoulder blouse with a modest neckline and a tiered skirt",
        "sultry": "perched on the table edge with the guitar on her knee, one bare foot swinging, plunging scarlet off-shoulder blouse and a tiered skirt hiked above her knee",
        "sultry_plain": "plunging scarlet off-shoulder blouse and a tiered skirt hiked above her knee",
        "boudoir": "blouse off both shoulders and unlaced, tiered skirt hiked high, the guitar held across her chest",
        "topless": "completely topless with the scarlet blouse around her waist, the guitar across her knee, rum glass raised",
        "nude": "completely naked except for gold hoops and a red ribbon at her throat, seated on the table edge turned three-quarters with the guitar across her lap and the rum raised, the tiered skirt abandoned beside her",
        "garment": "a scarlet tavern jacket",
        "pose": "",
        "wide": "alone on a tiny stage in a smoky waterfront tavern, lanterns and sailors' silhouettes in the haze, the harbour glittering beyond the door",
        "motion": "fingers strumming, hair swinging as she laughs, smoke drifting through lantern light",
    },
    "teller_drowned": {
        "heritage": "Cornish woman",
        "age": 29,
        "face": "pale, sea-green eyes, long wet dark hair strung with shells and pearls",
        "home": "Morwenna Teague, the Drowned Bride, pale and beautiful with sea-green eyes and long dark wet hair strung with tiny shells and a strand of pearls, risen from the sea on the moonlit deck of a trading junk, a ship's bell frozen mid-swing beside her",
        "expression": "a soft teasing smile meant for one person only",
        "light": "a faint blue-green glow, moonlight, fog and still black water",
        "clean": "ivory wedding gown with a high lace collar and long sleeves, sea water dripping from the hem",
        "sultry": "standing at the rail with water streaming from the hem, one hand on the frozen bell, a soaked ivory off-shoulder wedding gown clinging to her",
        "sultry_plain": "a soaked ivory off-shoulder wedding gown clinging to her",
        "boudoir": "wet ivory gown slipping off her shoulders, the soaked lace clinging and sheer, pearls across her collarbones",
        "topless": "completely topless in a soaked ivory gown slid down to her waist, pearls wound across her collarbones, water streaming over her skin",
        "nude": "completely naked except for strands of pearls and wet hair, the sodden gown pooled at her feet, turned half away at the rail with one hand on the frozen bell, water streaming down her back",
        "garment": "a sea-damp ivory gown",
        "pose": "",
        "wide": "alone on the moonlit deck of a ghostly trading junk, fog and still black water to the horizon, the frozen bell beside her, a faint blue-green glow rising from the sea",
        "motion": "water dripping from her hair, the bell trembling, fog rolling over the deck",
    },
    "legend_otohime": {
        "heritage": "Japanese woman",
        "age": 30,
        "face": "tall, ink-black hair to her hips pinned with coral and gold",
        "home": "Princess Otohime, tall and exquisite with ink-black hair falling to her hips and pinned with coral and gold, the daughter of the Dragon King in an undersea palace of coral and lacquer, a small black lacquer box tied with a red cord in both hands, a great sea turtle at her side",
        "expression": "an amused regal dangerous smile",
        "light": "shafts of green light falling through the water, pearl shimmer, deep teal",
        "clean": "high-collared sea-blue and silver court robe trailing in the water, ropes of pearls",
        "sultry": "floating upright in the green water, the lacquer box offered in both hands, the robe drifting, a plunging sea-blue and silver court robe trailing in the water like a tail, ropes of pearls",
        "sultry_plain": "a plunging sea-blue and silver court robe trailing in the water like a tail, ropes of pearls",
        "boudoir": "court robe drifting off her shoulders, ropes of pearls across her bare collarbones, the lacquer box held across her chest",
        "topless": "completely topless in ropes of pearls, the sea-blue court robe drifting around her hips like a tail",
        "nude": "completely naked except for ropes of pearls and coral hairpins, her long black hair drifting across her body, the court robe trailing behind like a silver tail, the lacquer box held low in both hands",
        "garment": "a sea-blue court robe with ropes of pearls",
        "pose": "",
        "wide": "alone in the great hall of the Dragon King's palace beneath the waves, coral pillars and lacquer gates, shafts of green light, a great sea turtle gliding past",
        "motion": "hair and robe drifting in the current, the sea turtle gliding past, shafts of light rippling",
    },
    "legend_passenger": {
        "heritage": "Goan-Portuguese woman",
        "age": 36,
        "face": "elegant, olive skin, dark hair under a black lace mantilla",
        "garment": "a deep wine-red travelling dress with pearls",
        "home": "Dona Ines de Albuquerque, the widow travelling in secret, seated on a narrow bunk in a lamp-lit ship's cabin, a heavy purse and a rosary on the table, one hand on the cabin lock, a hunted, glancing, beautiful look",
        "light": "swaying lamplight, warm amber with deep shadow, a little hunted",
        "clean": "a deep wine-red travelling dress buttoned to the throat, a string of pearls, a lace shawl drawn about her shoulders",
        "sultry": "sitting on the edge of the bunk with one knee crossed over the other, glancing back at the cabin lock, slowly drawing off a black glove, the wine-red dress unbuttoned to the waist exposing her cleavage, pearls falling low between her breasts, the lace shawl slipping from one shoulder",
        "sultry_plain": "a wine-red travelling dress unbuttoned to the waist over a black lace corset exposing her cleavage, a string of pearls, the lace shawl slipping from her shoulders",
        "boudoir": "the wine-red dress slipping off both shoulders and unlaced exposing her cleavage, black lace corset and stockings, dark hair coming down from its mantilla, pearls and a rosary wound round one wrist",
        "topless": "completely topless in the lamplight, the wine-red dress pooled at her hips, ropes of pearls and a rosary hanging between her breasts",
        "nude": "completely naked on the narrow bunk, only a string of pearls and a rosary on her skin, dark hair loose over her shoulders, the wine-red dress and the black lace mantilla thrown across the heavy purse, one hand still on the cabin lock",
        "wide": "alone in a lamp-lit ship's cabin, a porthole full of moonlit sea, a heavy purse and a rosary on the table, trunks strapped shut behind her",
        "motion": "lamplight swaying, her rosary beads sliding through her fingers, a quick glance at the door",
    },
    "legend_debtor": {
        "heritage": "Peranakan Chinese woman",
        "age": 44,
        "face": "poised, sleek dark chignon pinned with gold",
        "garment": "an embroidered emerald silk kebaya",
        "home": "Nyonya Tan Bee-Lian, the Singapore shipping merchant standing at a desk in a harbour counting house, a stack of bills of lading and a lacquered fan, a bright appraising smile that gives nothing away",
        "light": "warm harbour lantern light and the blue dusk through the window",
        "clean": "a fitted embroidered kebaya of emerald silk pinned closed to the collar over a sarong, jade bangles",
        "sultry": "perched on the edge of the desk with her ankles crossed, eyes bright, fanning herself slowly with a bill of lading, the emerald kebaya unpinned and open exposing her cleavage, the sarong slipping low on her hips, jade bangles sliding down her wrist",
        "sultry_plain": "an emerald silk kebaya unpinned and open over a sheer camisole exposing her cleavage, a sarong low on her hips, jade bangles",
        "boudoir": "the emerald kebaya slipping off both shoulders exposing her cleavage, a loosened batik sarong low on her hips, sleek dark hair coming out of its gold-pinned chignon, jade bangles",
        "topless": "completely topless at the counting house desk, the emerald kebaya open and the sarong low on her hips, jade bangles and a lacquered fan held half open",
        "nude": "completely naked and smiling at the counting house desk, only jade bangles and gold hairpins on her, a lacquered fan held low, the emerald kebaya and sarong draped over a stack of bills of lading",
        "wide": "alone in the harbour counting house at dusk, harbour lanterns and godowns through the window behind her, a stack of bills of lading on the desk",
        "motion": "the lacquered fan opening and closing, harbour lanterns flickering, a slow appraising smile",
    },
    "legend_robe": {
        "heritage": "Ryukyuan woman",
        "age": 28,
        "face": "long wet black hair, pale skin dusted with sea-glitter",
        "garment": "a flowing robe of pale sea-silk",
        "home": "Lady Nami of the Foam, the sea goddess's daughter standing in moonlit surf by a rock, a gauzy feather robe folded over her arm, shells in her hair, a playful, patient, dangerous smile",
        "light": "silver moonlight and green-blue glow off the water, droplets shining",
        "clean": "a flowing high-collared gown of pale sea-silk, shells in her hair, a gauzy feather robe folded over her arm",
        "sultry": "standing hip-deep in the surf with her weight on one leg, looking back over her shoulder, wringing out her wet hair, the pale sea-silk gown wet and clinging and open to the sternum exposing her cleavage, the feather robe trailing from one hand",
        "sultry_plain": "a wet, clinging gown of pale sea-silk open to the waist exposing her cleavage, shells in her hair",
        "boudoir": "the sea-silk gown slipping off both shoulders, wet and nearly transparent exposing her cleavage, long wet black hair across her collarbones, shells at her ears, the feather robe held loosely",
        "topless": "completely topless in the moonlit surf, the wet sea-silk gown floating around her hips, shells in her long wet black hair",
        "nude": "completely naked in the moonlit surf, long wet black hair across her body, shells in her hair and droplets shining on her pearl-white skin, the pale sea-silk gown floating beside her and the gauzy feather robe held low",
        "wide": "alone in moonlit surf by a black rock, foam curling round her ankles, the sea-silk gown on the rock behind her, green-blue light on the water",
        "motion": "wet hair wrung out and drifting, foam curling round her ankles, a faint sung note, the feather robe stirring",
    },
    "legend_clerk": {
        "heritage": "Vietnamese woman",
        "age": 33,
        "face": "slender, a long black braid, spectacles pushed up into her hair",
        "garment": "a fitted indigo ao dai jacket",
        "home": "Le Thi Hoa, the last clerk of the Crimson Ledger seated at a slanted writing desk in a lamp-lit Saigon counting room, a fat crimson ledger and a red pen, torn ledger pages pinned along the wall behind her, a dry, knowing, sultry look over the book",
        "light": "low lamplight, warm gold and deep crimson shadow",
        "clean": "a fitted indigo ao dai buttoned to the high collar, spectacles pushed up into her hair",
        "sultry": "leaning back at the slanted desk with one ankle hooked behind the stool, eyes up over the ledger, drawing the red pen slowly across her lower lip, the indigo ao dai unbuttoned from the collar to the waist exposing her cleavage, spectacles pushed up into her hair",
        "sultry_plain": "an indigo ao dai unbuttoned to the waist over a black lace bralette exposing her cleavage, spectacles pushed up into her hair",
        "boudoir": "the indigo ao dai slipping off both shoulders and unbuttoned exposing her cleavage, black silk trousers loosened low on her hips, her long black braid over one shoulder, a red ink smudge on her fingertips",
        "topless": "completely topless at the writing desk, the indigo ao dai open and fallen to her hips, spectacles in her hair, her long black braid over one shoulder, the red pen between her fingers",
        "nude": "completely naked at the slanted writing desk except for her spectacles, her long black braid over one shoulder, the red pen at her lips and the crimson ledger held low, the indigo ao dai folded over the stool behind her",
        "wide": "alone in a lamp-lit counting room in Saigon, walls of torn ledger pages pinned into shadow, a fat crimson ledger open on the slanted desk",
        "motion": "the red pen drawn slowly across her lip, a page turning, lamplight flickering on the torn pages",
    },
    "bookkeeper": {
        "heritage": "French-Indian woman",
        "age": 38,
        "face": "dark hair pinned up, gold wire spectacles, ink-stained fingers",
        "home": "Mademoiselle Celeste Vautrin, the House's private bookkeeper reclining in a leather chair in a lamplit counting room above the Hong Kong wharf, a great crimson-bound ledger open across her lap, quill in her ink-stained fingers, gold wire spectacles low on her nose",
        "expression": "a smouldering gaze over the rims",
        "light": "candle glow, warm brass and silver highlights, deep red shadows, intimate",
        "clean": "black silk blouse buttoned to the collar under an oxblood waistcoat, gold wire spectacles",
        "sultry": "stretched out in the leather chair with one leg over the arm, drawing the quill slowly across her lower lip, heavy-lidded, silk blouse open to the navel and slipping off one shoulder over an unlaced lace corset, garter belt and sheer stockings",
        "sultry_plain": "black silk blouse open to the waist over an oxblood lace corset, sheer black stockings",
        "boudoir": "blouse slipping off one shoulder, oxblood lace corset unlaced, garter belt and sheer stockings, one knee drawn up with the ledger placed just so",
        "topless": "completely topless in the leather chair, blouse fallen open, garter belt and black stockings, the crimson ledger and quill the only props that matter",
        "nude": "completely naked except for black stockings, a garter belt and her spectacles, lying back in the leather chair with one leg draped over the arm, the crimson ledger and quill the only props that matter",
        "garment": "a tailored dark blue bookkeeper's jacket",
        "pose": "",
        "wide": "alone in her lamplit counting room above the wharf, walls of crimson ledgers rising into shadow, a window full of moonlit harbour behind her",
        "motion": "candle flame flickering, the quill drawn slowly across her lower lip, a page turning",
    },
    "gamemaster": {
        "heritage": "Armenian woman",
        "age": 44,
        "face": "regal, dark hair swept up beneath a small gold diadem, a ruby collar",
        "home": "Madame Anahit Sarkissian, the regal ringmistress-croupier presiding at a gilded gaming table in a Calcutta merchant-palace hall, dark hair swept up beneath a small gold diadem, a ruby collar necklace",
        "expression": "a queen's knowing smile",
        "props": [
            {"name": "a jewelled brass bell", "placement": "table", "away": True},
            {"name": "an ivory gavel", "placement": "table", "away": True},
        ],
        "light": "chandelier and footlight glow on rosewood and gold leaf, amber and crimson velvet shadows, opulent and regal",
        "clean": "crimson velvet ringmaster's tailcoat with gold braid and ermine lapels buttoned over a high-collared white silk blouse with a lace jabot, gold waistcoat chain, white opera gloves",
        "sultry": "standing tall at the head of the table, one gloved hand poised above the table, chin lifted, a queen calling the court to order, crimson velvet ringmaster's tailcoat with gold braid and ermine lapels open to the waist over a gold-embroidered black corset, white opera gloves, bare collarbones",
        "sultry_plain": "crimson velvet ringmaster's tailcoat with gold braid and ermine lapels open to the waist over a gold-embroidered black corset, white opera gloves, bare collarbones",
        "boudoir": "crimson velvet tailcoat slipping off both shoulders exposing a lot of her skin, black corset laced loose, opera gloves, stockings above gold-capped boots",
        "topless": "completely topless in an open crimson velvet tailcoat with gold braid and ermine trim, opera gloves, utterly in command",
        "nude": "completely naked except for white opera gloves, the ruby collar necklace and the gold diadem, seated enthroned on the edge of the gilded table, a sovereign's dare in her smile",
        "garment": "a crimson velvet tailcoat with gold braid",
        "pose": "",
        "wide": "alone at the head of a vast gilded gaming palace at night, a long rosewood table stretching away under crystal chandeliers, gold dice glowing before her, crimson velvet drapes and marble columns",
        "motion": "a measured gesture of her gloved hand, gold dice rolling across green baize, chandelier light flickering",
    },
    "thieves": {
        "heritage": "Tamil woman",
        "age": 31,
        "face": "a long dark braid wound with jasmine, a brass nose-stud, mischievous grin",
        "home": "Kamala \"Magpie\" Pillai, the pickpocket queen of a crowded Singapore quay market at night, long dark braid wound with jasmine, a small brass nose-stud, one hand lifting a fat purse from a captain's coat while the other holds a peacock feather and a china teacup",
        "expression": "a mischievous grin as if you have already noticed and do not mind",
        "light": "lantern-lit night market, warm amber lamps against a cool teal haze, playful sparkle on silk and brass",
        "clean": "teal silk jacket buttoned over an ivory high-collared blouse, a wide gold-threaded sash, jasmine in her braid, bangles on one wrist",
        "sultry": "slipping through the market crowd with one hip cocked, a purse dangling from two fingers, glancing back over her shoulder with a wink, teal silk jacket open over an ivory blouse and a wide gold-threaded sash, bare collarbones, bangles stacked up one forearm",
        "sultry_plain": "teal silk jacket open over an ivory blouse and a wide gold-threaded sash, bare collarbones, bangles stacked up one forearm",
        "boudoir": "teal silk jacket slipping off one shoulder, sash half undone, a stolen purse dangling from a garter, peacock feather held across her chest",
        "topless": "completely topless in an open teal silk jacket and low sash, stacked bangles, the peacock feather and a purse placed with a thief's sense of timing",
        "nude": "completely naked except for stacked gold bangles, a jasmine-wound braid and a brass nose-stud, perched on a market crate with one knee drawn up, a peacock feather and a stolen purse placed with a thief's sense of timing, a wink for the viewer",
        "garment": "a teal silk jacket and stacked bangles",
        "pose": "",
        "wide": "alone in a lantern-lit Singapore quay market at dusk, stalls and hanging lamps and sampans receding behind her, a peacock feather in her hand and purses swinging from her sash, the crowd a blur of silk and steam",
        "motion": "peacock feather twirling between her fingers, purses swinging from her sash, her hand sliding slyly into a coat pocket, lantern light flickering",
    },
}

# The sheets as shipped. SHEETS is what is in force: apply() replaces it with the cast's saved sheets.
DEFAULTS = {k: dict(s) for k, s in SHEETS.items()}
