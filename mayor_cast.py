"""The ten port Mayors, full members of the cast (29 Nov 2026). Keyed "mayor_<port>".

Taipan Trader (Dec 2026): these are Taipan's own Mayors, the ones written in port_faces.py with a name, a story and
a habit. Their name, story, habit, clean dress and light come from there; what is here is what a cast card needs
besides: where she is from, her colour, her Inworld voice and delivery, her catchphrase, her weakness, her secret,
her stats and the rest of her Persona Sheet. All family-friendly, all invented adult women.

Each has her own card under Admin > Cast & Voices like anyone else. In her port she reads the Mayor's lines over her
own pictures (cast.PORT_VOICES; web/media.js portWoman). Her old Port faces entry is made from this card
(port_faces.clean)."""
import port_faces

# port: everything that is hers alone besides what port_faces.FACES already says
_MAYORS = {
    "hongkong": dict(
        age=58, origin="Canton and Hong Kong", color="#b8862b", voice="Serene",
        delivery="slow, warm and amused, a Cantonese matriarch who has never once been hurried",
        heritage="Cantonese matriarch",
        face="heavyset and full-figured, a soft double chin, shrewd eyes, silver-streaked black hair swept up with gold pins",
        home="the lady Mayor of Hong Kong at a blackwood table in the harbour office above Victoria Harbour, a teapot, the port seal and an open ledger before her",
        expression="a shrewd, welcoming half-smile",
        garment="an imperial-jade brocade robe with a gold chain of office",
        wide="alone on the verandah of the harbour office at dusk, junks and steamers crowding the roads below, a teacup in one hand",
        motion="tea pouring in a long steady stream, lantern light swaying across the ledger",
        catchphrase="Sit, Captain. Tea first. Then we discuss what you owe.",
        vice="Aged oolong, a full ledger and a grandchild's drawing pinned to the wall.",
        secret="She keeps every IOU the harbour ever wrote her, tied in red string, and has burned none of them.",
        stats={"cunning": 9, "nerve": 7, "charm": 9, "greed": 6}),
    "shanghai": dict(
        age=45, origin="Gothenburg, Sweden", color="#5f86a8", voice="Lore",
        delivery="cool, level and precise, a Swedish lilt with frost on it",
        heritage="Swedish woman",
        face="statuesque, ice-blue eyes, ash-blonde hair in a crown braid with loose tendrils",
        home="the lady Mayor of Shanghai at a tall window in an office over the Bund, a brass spyglass, ledgers squared to the edge of the desk",
        expression="a level, measuring half-smile",
        garment="a black captain's coat with a gold chain of office",
        wide="alone at the tall windows over the Whangpoo, a forest of masts in the river mist, her coat over her shoulders",
        motion="the spyglass lowering slowly, river mist drifting past the glass",
        catchphrase="The figures first, Captain. If they please me, we may discuss the rest.",
        vice="Exact sums, salted liquorice and a captain who keeps a promise to the hour.",
        secret="She still takes the old barque up the river alone on nights with no moon, just to keep her hand in.",
        stats={"cunning": 9, "nerve": 9, "charm": 6, "greed": 5}),
    "foochow": dict(
        age=42, origin="Dundee, Scotland", color="#4e7a52", voice="Winifred",
        delivery="warm, quick and dry, a Scots tea trader who drives a hard bargain with a smile",
        heritage="Scottish woman",
        face="freckled, flame-red hair loose down her back",
        home="the lady Mayor of Foochow at a long tasting bench in the harbour office, rows of steaming tasting cups and tea chests along the wall",
        expression="eyes narrowed in judgement over a tasting cup",
        garment="a dark lacquered coat with a tartan sash and a gold chain of office",
        wide="alone on the harbour office steps above the Pagoda anchorage, tea clippers loading below, terraced hills behind",
        motion="steam lifting from a row of tasting cups, a quick decisive nod",
        catchphrase="Come in out of the damp, Captain. The tea's free. Nothing else is.",
        vice="First-flush leaf, a good argument and winning it by a farthing.",
        secret="Her rationed marmalade jar is the only thing in Foochow she has never once bargained over.",
        stats={"cunning": 8, "nerve": 7, "charm": 9, "greed": 6}),
    "nagasaki": dict(
        age=40, origin="Dejima, Nagasaki", color="#7a4e86", voice="Katrien",
        delivery="soft, exact and courteous, every word placed like a stone in a garden",
        heritage="Dutch-Japanese woman",
        face="slim, striking hazel eyes, honey-brown hair swept up Dutch-fashion with a jade comb",
        home="the lady Mayor of Nagasaki seated very upright in a Dejima merchant house, a brass globe, a flower arrangement and paper screens behind her",
        expression="a small exact smile, a folding fan closed against her palm",
        garment="a black coat over ivory silk with a gold chain of office",
        wide="alone on the sea wall at Dejima at evening, lanterns on the water, green hills folding round the bay",
        motion="a fan closing one rib at a time, her eyes lifting from the ledger",
        catchphrase="You are welcome, Captain. Please do not make me say it differently.",
        vice="Clocks, plum wine and a guest who knows when to be quiet.",
        secret="Her dictionary of insults has a whole page on captains who arrive late, and it is very polite.",
        stats={"cunning": 9, "nerve": 7, "charm": 8, "greed": 4}),
    "manila": dict(
        age=62, origin="Intramuros, Manila", color="#a8452f", voice="Matilde",
        delivery="grand, rolling and theatrical, a Manila grand dame holding court",
        heritage="Spanish-Filipina grand dame",
        face="heavyset and imposing, silver hair under a tall tortoiseshell comb and black lace mantilla",
        home="the lady Mayor of Manila enthroned in a carved chair at the head of a long dining table in a harbour house within the old walls, a lorgnette in hand",
        expression="enormous amusement and a wicked smile",
        garment="a black lace gown with a crimson sash and a gold chain of office",
        wide="alone on the balcony above the Pasig at sunset, church towers and moored lorchas behind, fan in hand",
        motion="her fan snapping open, the lace of her mantilla lifting in the evening air",
        catchphrase="Sit, Captain. Nobody leaves before dessert.",
        vice="Chocolate, gossip and a card game she is certainly not cheating at.",
        secret="The church's new bell was paid for entirely out of her winnings at cards.",
        stats={"cunning": 8, "nerve": 9, "charm": 8, "greed": 6}),
    "saigon": dict(
        age=50, origin="Marseille, France", color="#8a5a7a", voice="Marta",
        delivery="low, unhurried and French, as if every sentence were a confidence",
        heritage="French woman",
        face="plump, knowing eyes, strawberry-blonde curls going silver, piled high",
        home="the lady Mayor of Saigon at a table of pastries and unsigned petitions in a shuttered colonial office",
        expression="a slow, confiding smile",
        garment="a violet silk gown with a tricolour sash and a gold chain of office",
        wide="alone on a deep verandah over the Saigon River, ceiling fans, sampans below and storm clouds building",
        motion="a fan moving lazily, shutter shadows sliding across the pastries",
        catchphrase="Have an almond tart, Captain. Then we shall see about your papers.",
        vice="Almond tarts, long lunches and a quarrel she can settle by teatime.",
        secret="The council votes the way she bakes: almond for yes, lemon for think again.",
        stats={"cunning": 8, "nerve": 6, "charm": 9, "greed": 7}),
    "bangkok": dict(
        age=55, origin="Bangkok, Siam", color="#c79a2e", voice="Maricel",
        delivery="quiet, formal and very sure, a court lady who never repeats herself",
        heritage="Siamese noblewoman",
        face="wiry and sharp-featured, fine lines, steel in her eyes, short cropped grey hair in the old court style",
        home="the lady Mayor of Bangkok standing in a teak river pavilion, palm-leaf registers on a gilded low desk, a lotus bud in hand",
        expression="one eyebrow lifted, unblinking and composed",
        garment="a gold-threaded court jacket with a gold chain of office",
        wide="alone at the river landing before the teak pavilion, temple spires and rice barges in the heavy evening air",
        motion="one finger lifting from the register, river light rippling on the ceiling",
        catchphrase="You may speak, Captain. Briefly is better.",
        vice="Jasmine tea, perfect manners and her prize fish.",
        secret="Her finest fish is named after the one trader who never once disappointed her, and she will not say who.",
        stats={"cunning": 10, "nerve": 8, "charm": 6, "greed": 5}),
    "singapore": dict(
        age=49, origin="Madras and Singapore", color="#9a3f2a", voice="Anjali",
        delivery="deep, warm and commanding, Indian English with a laugh held just behind it",
        heritage="Tamil woman",
        face="heavyset, dark skin, a gold nose ring, commanding eyes, long black hair in a jasmine-wound plait",
        home="the lady Mayor of Singapore at a broad teak desk in a whitewashed harbour office, a harbour chart spread under both hands",
        expression="a warm, commanding smile",
        garment="a crimson silk sari with a gold chain of office",
        wide="alone on the harbour office balcony over the river mouth, godowns and bumboats below, a monsoon sky",
        motion="gold bangles sliding as she turns a page, jasmine petals stirring in the fan's breeze",
        catchphrase="Come, come, Captain. Let me look at what you've brought me.",
        vice="Sweet milk coffee, a full queue at her door and feeding everyone in it.",
        secret="Half the quay committee still owes her lunch, and she keeps count.",
        stats={"cunning": 9, "nerve": 8, "charm": 9, "greed": 5}),
    "batavia": dict(
        age=60, origin="Batavia, Java", color="#6a7f3a", voice="Tamara",
        delivery="comfortable, sly and motherly, Dutch vowels and a long memory",
        heritage="Dutch-Javanese matriarch",
        face="plump and comfortable, grey hair in a neat bun with a gold pin",
        home="the lady Mayor of Batavia rocking in a cane chair on a wide veranda, a sealed letter in her lap",
        expression="a sly, knowing smile",
        garment="a white lace kebaya with a gold chain of office",
        wide="alone on the gallery above the Kali Besar canal, red tile roofs, prahus and frangipani in the dusk",
        motion="the rocking chair easing forward, a palm fan moving lazily, eyes half-closed",
        catchphrase="Eat first, Captain. People are so much more honest with their mouths full.",
        vice="Card games she never loses and other people's family news.",
        secret="She is never asleep in meetings. Not once.",
        stats={"cunning": 9, "nerve": 6, "charm": 9, "greed": 5}),
    "calcutta": dict(
        age=64, origin="Calcutta, Bengal", color="#5a4a8a", voice="Saanvi",
        delivery="slow, heavy-lidded and regal, a widow who weighs each word before she spends it",
        heritage="Bengali landholder's widow",
        face="heavyset and imposing, a heavy-lidded appraising stare, white hair drawn back severely",
        home="the lady Mayor of Calcutta behind a low desk stacked with petitions in a pillared river mansion",
        expression="one hand raised for silence, a slow appraising stare",
        garment="a white muslin sari with a gold chain of office",
        wide="alone among the pillars above the Hooghly ghats, country ships on the brown river, a punkah swaying",
        motion="her bangles chiming once, the punkah shadow crossing her face",
        catchphrase="I have outlived better captains than you. Impress me anyway.",
        vice="Rosewater sherbet, lawsuits and a visitor who stands until asked to sit.",
        secret="She won all nine of her lawsuits, and kept the judges' notes on how.",
        stats={"cunning": 9, "nerve": 8, "charm": 7, "greed": 5}),
}

_PORT_NAMES = {"hongkong": "Hong Kong", "shanghai": "Shanghai", "foochow": "Foochow", "nagasaki": "Nagasaki",
               "manila": "Manila", "saigon": "Saigon", "bangkok": "Bangkok", "singapore": "Singapore",
               "batavia": "Batavia", "calcutta": "Calcutta"}
# The sheet fields written here; "clean" and "light" come from her Port faces entry.
_SHEET = ("heritage", "age", "face", "home", "expression", "garment", "wide", "motion")


def _face(port):
    return port_faces.FACES[port]["mayor"]


def port_of(cid):
    """The port of a Mayor's cast key, or ""."""
    port = cid[len("mayor_"):] if str(cid).startswith("mayor_") else ""
    return port if port in _MAYORS else ""


def _card(port, m):
    where, face = _PORT_NAMES[port], _face(port)
    card = {k: m[k] for k in ("age", "origin", "color", "delivery", "catchphrase", "vice", "secret", "stats")}
    card.update(
        name=face["name"], bio=face["story"], quirk=face["quirk"],
        title="Mayor of {} & Keeper of the Harbour Watch".format(where), home_port=port, voice_id=m["voice"],
        speaking_rate=0.94,
        prompt="An {{adult}} woman (age {age}), a {heritage}, {face}, the lady mayor of {where} in 1860, {dress}, "
               "the gold chain of office across her chest, {scene}, looking straight into the camera, "
               "{{style}}".format(where=where, dress=face["dress"], scene=face["scene"],
                                   **{k: m[k] for k in ("age", "heritage", "face")}))
    return card


MAYORS = {"mayor_" + port: _card(port, m) for port, m in _MAYORS.items()}


def sheet(cid):
    """Her Persona Sheet as shipped: {field: wording}."""
    port = port_of(cid)
    out = {k: _MAYORS[port][k] for k in _SHEET}
    out["clean"] = _face(port)["dress"] + ", the gold chain of office"
    out["light"] = _face(port)["light"]
    return out
