"""How each woman looks, for recipes that can paint anyone: Powder's pick poses and the rotten-cargo pictures.

Edit a line here to change how she is painted, then restart the game server. Each entry is (who she is, what she
wears). Write "wears" as an outer garment, because the prompts open it for the NSFW version and button it for the
clean one. Powder's pick poses and Roxana's rot pictures keep their own hand-written wording in
pick_pose_prompts.py and queue_rot_pictures.py.

A woman added in Admin who has no line here is described from her saved portrait prompt.
"""
LOOKS = {
    "narrator": ("An unmistakably adult Parsi woman (age 41), black hair under a black Parsi topi, composed and sharp-eyed",
                 "her lacquer-black frock coat and oxblood sash"),
    "bosun": ("An unmistakably adult Irish woman (age 34), long loose copper-red hair, powder smudges on her cheek",
              "a tobacco-leather waistcoat, cream linen shirt and oxblood sash"),
    "lender": ("An unmistakably adult Cantonese woman (age 63), elegant silver hair, a faint knowing smile",
               "a rich plum silk jacket hung with a string of silver dollars"),
    "pirate": ("An unmistakably adult Cantonese woman (age 48), elaborate pinned black hair with a white peony, utterly calm",
               "a midnight-blue silk robe with a crossed leather baldric"),
    "agent": ("An unmistakably adult Macanese-Chinese woman (age 37), glossy black hair, a knowing half-smile",
              "an oxblood silk jacket"),
    "banker": ("An unmistakably adult Scottish woman (age 52), statuesque, pinned auburn hair, steel spectacles",
               "a charcoal banker's jacket, leather gloves and a velvet choker"),
    "comprador": ("An unmistakably adult Cantonese woman (age 45), heavy-set and full-figured, black hair pinned up",
                  "an imperial-jade silk jacket over dark trousers"),
    "shipwright": ("An unmistakably adult Cantonese woman (age 56), muscular, silver-streaked hair tied back",
                   "a leather work apron over an indigo work jacket"),
    "customs": ("An unmistakably adult English woman (age 39), tall and powerfully muscular, strawberry-blonde hair in a tight braid",
                "a navy customs uniform coat with brass buttons"),
    "crier": ("An unmistakably adult English woman (age 29), auburn hair escaping a small cocked hat, a wicked grin",
              "a cropped scarlet jacket and split skirt"),
    "bookmaker": ("An unmistakably adult Macanese woman (age 34), glossy black hair pinned with a gold fan comb",
                  "an emerald silk gaming gown"),
    "mayor": ("An unmistakably adult Black Swahili woman from Zanzibar (age 47), tall, full-figured and commanding, deep brown "
              "skin, hair wrapped high in an oxblood silk headwrap, heavy gold hoops",
              "a dark official's coat with a gold chain of office"),
    "taxlady": ("An unmistakably adult English woman (age 36), dark hair pinned up with spectacles pushed into it",
                "a black registrar's coat"),
    "officer_singapore": ("An unmistakably adult English woman (age 44), soft, plump and voluptuous, honey-blonde curls coming loose",
                          "a pale muslin gown"),
    "officer_manila": ("An unmistakably adult Spanish-Filipina woman (age 38), black hair under a black lace mantilla",
                       "an embroidered dark silk jacket with a crimson sash"),
    "officer_saigon": ("An unmistakably adult French woman (age 33), chestnut hair loosely pinned, a teasing sidelong smile",
                       "a midnight-blue colonial jacket with a tricolour sash"),
    "officer_nagasaki": ("An unmistakably adult Japanese woman (age 35), black hair in a neat knot, a calm piercing gaze",
                         "an indigo kimono"),
    "officer_foochow": ("An unmistakably adult Chinese woman (age 40), jade pins in her black hair, a slow knowing smile",
                        "a jade-green silk qipao jacket"),
    "officer_shanghai": ("An unmistakably adult Chinese woman (age 37), commanding, upswept black hair, an imperious half-smile",
                         "a gold brocade jacket and riding gloves"),
    "officer_bangkok": ("An unmistakably adult Thai court lady (age 42), gold court jewellery and a jasmine garland, serene smile",
                        "a gold-threaded silk sabai"),
    "officer_batavia": ("An unmistakably adult Dutch woman (age 39), pale blonde hair pinned tight, spectacles low on her nose",
                        "a severe black lace-collared gown and long black gloves"),
    "officer_calcutta": ("An unmistakably adult English woman (age 46), heavyset and statuesque, platinum-blonde hair piled high, "
                         "a ruby choker",
                         "a midnight-purple silk evening gown"),
    "officer_hongkong": ("An unmistakably adult Portuguese woman (age 33), dark wavy hair, a gold crucifix, a slow dangerous smile",
                         "a wine-red silk jacket"),
    "warden_hongkong": ("An unmistakably adult English woman (age 52), tall and broad-shouldered, iron-grey hair in a severe bun",
                        "a black matron's gown with a starched white collar and a great ring of keys at her belt"),
    "warden_singapore": ("An unmistakably adult English woman (age 36), slim and curvy, sun-browned, chestnut curls under a tipped-back "
                         "pith helmet",
                         "a white linen tunic"),
    "warden_manila": ("An unmistakably adult Spanish-Filipina mestiza woman (age 48), full-figured, black hair under a black lace mantilla",
                      "a dark gown with a crimson sash and iron keys"),
    "warden_saigon": ("An unmistakably adult Corsican-French woman (age 41), lean and curvy, olive skin, cropped black hair",
                      "a dark blue military coat with a pistol belt"),
    "warden_nagasaki": ("An unmistakably adult Japanese woman (age 44), slender and composed, black hair in a tight knot",
                        "an indigo kimono with a ring of iron keys"),
    "warden_foochow": ("An unmistakably adult Chinese woman (age 50), plump and handsome, silver-streaked hair pinned with jade",
                       "a dark green silk jacket with keys on a red cord"),
    "warden_shanghai": ("An unmistakably adult Chinese woman (age 39), tall and athletic, a sharp jaw, a long black braid",
                        "a black riding jacket with a leather strap of keys"),
    "warden_bangkok": ("An unmistakably adult Thai court lady (age 46), graceful and full-figured, short court-style hair",
                       "a gold-threaded silk sabai with heavy gold armlets"),
    "warden_batavia": ("An unmistakably adult Dutch woman (age 45), tall and robust, pale blonde hair under a white cap",
                       "a black keeper's gown with a starched collar and a heavy key ring"),
    "warden_calcutta": ("An unmistakably adult English woman (age 49), heavyset, rosy cheeks, greying auburn curls",
                        "a plum silk gown with a cameo on a velvet ribbon"),
    "teller_temple": ("An unmistakably adult Chinese woman (age 47), full-figured, long black hair with red lacquer pins",
                      "a crimson and gold temple robe"),
    "teller_tavern": ("An unmistakably adult Spanish-Filipina woman (age 34), curvy, warm brown skin, a mass of dark curls, gold hoops",
                      "a scarlet tavern jacket"),
    "teller_drowned": ("An unmistakably adult Cornish woman (age 29), pale, sea-green eyes, long wet dark hair strung with shells and pearls",
                       "a sea-damp ivory gown"),
    "legend_otohime": ("An unmistakably adult Japanese woman (age 30), tall, ink-black hair to her hips pinned with coral and gold",
                       "a sea-blue court robe with ropes of pearls"),
    "legend_passenger": ("An unmistakably adult Goan-Portuguese woman (age 36), elegant, olive skin, dark hair under a black lace mantilla",
                         "a deep wine-red travelling dress with pearls"),
    "legend_debtor": ("An unmistakably adult Peranakan Chinese woman (age 44), poised, sleek dark chignon pinned with gold",
                      "an embroidered emerald silk kebaya"),
    "legend_robe": ("An unmistakably adult Ryukyuan woman (age 28), long wet black hair, pale skin dusted with sea-glitter",
                    "a flowing robe of pale sea-silk"),
    "legend_clerk": ("An unmistakably adult Vietnamese woman (age 33), slender, a long black braid, spectacles pushed up into her hair",
                     "a fitted indigo ao dai jacket"),
    "bookkeeper": ("An unmistakably adult French-Indian woman (age 38), dark hair pinned up, gold wire spectacles, ink-stained fingers",
                   "a tailored dark blue bookkeeper's jacket"),
    "gamemaster": ("An unmistakably adult Armenian woman (age 44), regal, dark hair swept up beneath a small gold diadem, a ruby collar",
                   "a crimson velvet tailcoat with gold braid"),
    "thieves": ("An unmistakably adult Tamil woman (age 31), a long dark braid wound with jasmine, a brass nose-stud, mischievous grin",
                "a teal silk jacket and stacked bangles"),
}

ADULT = "An unmistakably adult "
BARE = ("topless", "nude", "naked", "breast", "robe fallen", "pooled", "open ")


def look(who, portrait_prompt=""):
    """(who she is, what she wears), or None when nothing describes her as an adult."""
    if who in LOOKS:
        return LOOKS[who]
    parts = [p.strip() for p in str(portrait_prompt or "").split(",")]
    if not parts[0].startswith(ADULT):
        return None
    hair = [p for p in parts[1:] if "hair" in p.lower() and not any(w in p.lower() for w in BARE)]
    return ", ".join([parts[0]] + hair[:2]), "an 1860 silk jacket"
