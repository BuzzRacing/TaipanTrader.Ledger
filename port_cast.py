"""Each port's own Mayor and Ship master, for cast.py. Keyed "mayor_<port>" and "shipmaster_<port>".

Every port shows its own two women in pictures (Media Library > Ports > (port), roles "mayor",
"mayor_congrats", "mayor_<rank>" and "shipmaster"). In her port the Mayor's lines are read with her voice and
the shipwright's lines with the ship master's, under her own name and over her own pictures
(voice.Planner.port_voice; web/media.js portWoman). Whoever is shown is whoever is heard. The shared Mayor and
Tang Wai-lin still speak where no port is in play (the Manual, the Dashboard).

Retired on 23 Nov 2026 and brought back on 29 Nov 2026. The Market keepers stay retired: Lau Siu-wah reads
every trade. Their looks follow the pictures made for each port. All invented adult women, all editable in
Admin > Cast & Voices."""

_PORTS = {"hongkong": "Hong Kong", "shanghai": "Shanghai", "nagasaki": "Nagasaki", "manila": "Manila",
          "foochow": "Foochow", "saigon": "Saigon", "bangkok": "Bangkok", "singapore": "Singapore",
          "batavia": "Batavia", "calcutta": "Calcutta"}

# port: (port name, age, origin, colour, who she is in her pictures, how she speaks)
_WHO = {
    "hongkong": ("Hong Kong", 58, "Canton and Hong Kong", "#b8862b",
                 "heavyset, full-figured, deeply glamorous Cantonese matriarch with a soft double chin and shrewd eyes",
                 "slow, rich and amused, a Cantonese matriarch who has never once been hurried"),
    "shanghai": ("Shanghai", 45, "Gothenburg, Sweden", "#5f86a8",
                 "statuesque, curvaceous Swedish woman with ice-blue eyes",
                 "cool, level and precise, a Swedish lilt with frost on it"),
    "foochow": ("Foochow", 42, "Dundee, Scotland", "#4e7a52",
                "full-figured, freckled Scottish woman from the tea trade",
                "warm, quick and dry, a Scots tea-trader who drives a hard bargain with a smile"),
    "nagasaki": ("Nagasaki", 40, "Dejima, Nagasaki", "#7a4e86",
                 "striking Dutch-Japanese Eurasian woman with hazel eyes and a slim, curvy figure",
                 "soft, exact and courteous, every word placed like a stone in a garden"),
    "manila": ("Manila", 62, "Intramuros, Manila", "#a8452f",
               "heavyset, imposing Spanish-Filipina mestiza grand dame with a commanding bosom and a wicked smile",
               "grand, rolling and theatrical, a Manila grand dame holding court"),
    "saigon": ("Saigon", 50, "Marseille, France", "#8a5a7a",
               "plump, voluptuous French woman with a sensual mouth and knowing eyes",
               "low, unhurried and French, as if every sentence were a confidence"),
    "bangkok": ("Bangkok", 55, "Bangkok, Siam", "#c79a2e",
                "wiry, sharp-featured Siamese noblewoman with fine lines and steel in her eyes",
                "quiet, formal and very sure, a court lady who never repeats herself"),
    "singapore": ("Singapore", 49, "Madras and Singapore", "#9a3f2a",
                  "heavyset, voluptuous Tamil woman with dark skin, a gold nose ring and commanding eyes",
                  "deep, warm and commanding, Indian English with a laugh held just behind it"),
    "batavia": ("Batavia", 60, "Batavia, Java", "#6a7f3a",
                "plump, comfortable Indo (Dutch-Javanese) matriarch with a sly smile",
                "comfortable, sly and motherly, Dutch vowels and a long memory"),
    "calcutta": ("Calcutta", 64, "Calcutta, Bengal", "#5a4a8a",
                 "heavyset, imposing Bengali zamindar's widow with a heavy-lidded, appraising stare",
                 "slow, heavy-lidded and regal, a widow who weighs each word before she spends it"),
}


# Inworld voice per Mayor: none repeats her port's officer or warden. Re-cast any of them in Admin > Voice Library.
_MAYOR_VOICES = {"hongkong": "Serene", "shanghai": "Lore", "foochow": "Winifred", "nagasaki": "Katrien",
                 "manila": "Matilde", "saigon": "Marta", "bangkok": "Maricel", "singapore": "Anjali",
                 "batavia": "Tamara", "calcutta": "Saanvi"}

_MAYOR_NAMES = {"hongkong": "Madam Ho Kam-lin", "shanghai": "Fru Ingrid Sjöberg", "foochow": "Mistress Morag Lindsay",
                "nagasaki": "Sono van Leeuwen", "manila": "Doña Consolación Ybarra", "saigon": "Madame Solange Perrault",
                "bangkok": "Khun Ying Saowapha", "singapore": "Mrs. Meenakshi Sundaram",
                "batavia": "Njonja Wilhelmina de Roos", "calcutta": "Rani Shyamasundari Debi"}


def _mayor(port, name, age, origin, color, looks, delivery):
    return dict(
        name=_MAYOR_NAMES[port], title="Mayor of {} & Keeper of the Harbour Watch".format(name),
        age=age, origin=origin, home_port=port, color=color,
        voice_id=_MAYOR_VOICES[port],
        speaking_rate=0.94, delivery=delivery,
        catchphrase="My harbour, Captain. Pay what you owe it and it will be very good to you.",
        bio="A pirate queen once, and now the lady Mayor of {}. She keeps the harbour watch, takes the "
            "harbour's dues and remembers every house that has paid them, and every house that has not.".format(name),
        quirk="Turns the chain of office once around her finger before she names a sum.",
        vice="A full strongbox, a captain who pays without being asked, and being called Your Worship.",
        secret="She still knows where her old flagship is laid up, and who would crew her.",
        stats={"cunning": 8, "nerve": 8, "charm": 8, "greed": 7},
        prompt="An {{adult}} woman (age {age}), a {looks}, a former pirate queen who is now the lady mayor of {name} "
               "in 1860, seated at a heavy teak desk in her harbour office, a fitted pirate frock coat over a "
               "high-necked blouse, the gold chain of office across her chest, looking straight into the camera "
               "with a sly, appraising half-smile, {{style}}".format(age=age, looks=looks, name=name))


_MASTERS = {
    "hongkong": (38, "#4a6f8a", "tall, powerfully muscular Black Mozambican-Portuguese woman raised in Macau, "
                                "deep brown skin, broad strong shoulders"),
    "shanghai": (35, "#3f6a94", "tall, broad-shouldered, athletic Punjabi Sikh woman with a strong jaw and kohl-dark eyes"),
    "nagasaki": (33, "#4f5f86", "lean, wiry, hard-muscled Japanese woman with a thin scar on one cheek"),
    "manila": (41, "#3a7a80", "muscular, sun-browned Tausug Moro woman, a famed corsair, with fierce dark eyes"),
    "foochow": (32, "#3f7a6a", "weathered, capable woman of the Foochow junk yards"),
    "saigon": (36, "#4a5a90", "tall, powerfully built Senegalese woman with very dark skin and high cheekbones"),
    "bangkok": (31, "#3a8a7a", "athletic, hard-bodied Malay woman with sun-browned skin"),
    "singapore": (34, "#3f6f7f", "strong, sea-browned woman of the Singapore yards"),
    "batavia": (37, "#527a94", "big-boned, muscular, sun-reddened Dutch woman with forearms like a stevedore's"),
    "calcutta": (40, "#4a4f8a", "tall, powerful Siddi (Afro-Indian) woman with very dark skin and broad shoulders"),
}


# Inworld voice per Ship master: none repeats her port's Mayor, officer or warden.
_MASTER_VOICES = {"hongkong": "Olivia", "shanghai": "Anjali", "foochow": "Maisie", "nagasaki": "Minji",
                  "manila": "Deborah", "saigon": "Victoria", "bangkok": "Wendy", "singapore": "Shu",
                  "batavia": "Johanna", "calcutta": "Sarah"}

_MASTER_NAMES = {"hongkong": "Graça Nhambe", "shanghai": "Harnam Kaur", "foochow": "Zheng A-mei",
                 "nagasaki": "Ishida Kiku", "manila": "Putli Amina", "saigon": "Aminata Diop",
                 "bangkok": "Che Siti Mayang", "singapore": "Nyonya Koh Swee Neo", "batavia": "Grietje Brouwer",
                 "calcutta": "Zainab Sidi"}


def _master(port, age, color, looks):
    name = _PORTS[port]
    return dict(
        name=_MASTER_NAMES[port], title="Ship Master of {} & Queen of the Slips".format(name),
        age=age, origin=name, home_port=port, color=color,
        voice_id=_MASTER_VOICES[port],
        speaking_rate=1.0,
        delivery="low, blunt and sure, a yard boss who has launched more hulls than you have sailed",
        catchphrase="She'll take whatever you put in her, Captain. I built her that way.",
        bio="She rules the slips of {}: every hull that leaves her yard is sound, and every captain who haggles "
            "with her leaves lighter.".format(name),
        quirk="Raps a hull twice with her knuckles before she names a price.",
        vice="Good teak, strong rum and a clean launch.",
        secret="She has never lost a ship she built, and means to keep it so.",
        stats={"cunning": 6, "nerve": 9, "charm": 6, "greed": 6},
        prompt="An {{adult}} woman (age {age}), a {looks}, the ship master who rules the {name} yards in 1860, "
               "standing on the slip before a hull on the stocks, arms folded, looking straight into the camera with "
               "a level, appraising stare, {{style}}".format(age=age, looks=looks, name=name))


WOMEN = {"mayor_" + port: _mayor(port, *row) for port, row in _WHO.items()}
WOMEN.update({"shipmaster_" + port: _master(port, *row) for port, row in _MASTERS.items()})
