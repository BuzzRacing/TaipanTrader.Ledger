"""The ten port Mayors, full members of the cast (29 Nov 2026). Keyed "mayor_<port>".

Each has her own card under Admin > Cast & Voices like anyone else: name, voice, story and a Persona Sheet. In
her port she reads the Mayor's lines over her own pictures (cast.PORT_VOICES; web/media.js portWoman). This card
is the one place she is written: her old Port faces card is made from it (port_faces.clean).

The sheet starts with who she is, her home, her light, her clean dress, her wide scene and her motion, and
"sultry, no pose" is the dress she already wore on her Port faces card. The other looks start empty, to be written
on her card; until they are, her portrait prompt is the typed one below. All invented adult women."""
import port_faces

# port: everything that is hers alone
_MAYORS = {
    "hongkong": dict(
        name="Madam Ho Kam-lin", age=58, origin="Canton and Hong Kong", color="#b8862b", voice="Serene",
        delivery="slow, rich and amused, a Cantonese matriarch who has never once been hurried",
        heritage="Cantonese matriarch",
        face="heavyset, full-figured and deeply glamorous, a soft double chin, shrewd eyes, silver-streaked black hair swept up with gold pins",
        home="the lady Mayor of Hong Kong at a heavy teak desk above Victoria Harbour, an open ledger, a brass strongbox, towers of silver dollars, the gold chain of office, a sly appraising half-smile",
        light="warm lantern gold with the harbour dusk blue behind her",
        clean="an imperial-jade brocade robe fastened to the throat over a gold-embroidered bodice, the gold chain of office",
        garment="an imperial-jade brocade robe with a gold chain of office",
        wide="alone on the verandah of the harbour office at dusk, junks and steamers crowding the roads below, a ledger under one hand",
        motion="a jewelled finger turning one link of her chain, lantern light swaying across the silver",
        catchphrase="Sit down, Captain. I have all evening, and you have only what I leave you.",
        bio="She ran opium boats out of the Pearl River for twenty years, buried two husbands and bought the harbour office with what was left over. Hong Kong calls her Auntie to her face and Your Worship when it owes her money.",
        quirk="Weighs a silver dollar in her palm and names it short before it touches the scales.",
        vice="Aged tea, new silver and a young captain who blushes.",
        secret="Half the harbour watch are her late husbands' nephews, and every one of them is on her private books.",
        stats={"cunning": 9, "nerve": 7, "charm": 9, "greed": 8}),
    "shanghai": dict(
        name="Fru Ingrid Sjöberg", age=45, origin="Gothenburg, Sweden", color="#5f86a8", voice="Lore",
        delivery="cool, level and precise, a Swedish lilt with frost on it",
        heritage="Swedish woman",
        face="statuesque and curvaceous, ice-blue eyes, ash-blonde hair in a crown braid with loose tendrils",
        home="the lady Mayor of Shanghai at a teak desk in a tall office over the Bund, brass dividers, a sealed strongbox, ledgers squared to the edge, the gold chain of office, a cool measuring look",
        light="pale river morning, silver-blue and clear",
        clean="a midnight-blue velvet gown with a high collar under a black lacquer captain's coat, the gold chain of office",
        garment="a black lacquer captain's coat with a gold chain of office",
        wide="alone at the tall windows over the Whangpoo, a forest of masts in the river mist, her coat over her shoulders",
        motion="one slow blink, her pen stopping above the ledger, river mist drifting past the glass",
        catchphrase="The figures first, Captain. If they please me, we may discuss the rest.",
        bio="A Gothenburg pilot's daughter who took a prize barque east and never gave it back. She governs the busiest river on the coast by arriving early, reading everything and forgiving nothing.",
        quirk="Straightens whatever you set on her desk until it lines up with the edge.",
        vice="Exact sums, cold akvavit and a captain who keeps a promise to the hour.",
        secret="She still sails the old prize barque up the river alone on nights with no moon.",
        stats={"cunning": 9, "nerve": 9, "charm": 6, "greed": 6}),
    "foochow": dict(
        name="Mistress Morag Lindsay", age=42, origin="Dundee, Scotland", color="#4e7a52", voice="Winifred",
        delivery="warm, quick and dry, a Scots tea-trader who drives a hard bargain with a smile",
        heritage="Scottish woman",
        face="full-figured and freckled, flame-red hair loose down her back",
        home="the lady Mayor of Foochow at a teak desk stacked with tea samples and ledgers, a brass strongbox, tea chests along the wall, the gold chain of office, a broad knowing grin",
        light="green afternoon light off the Min River hills",
        clean="a tartan sash over a high-necked black silk gown and a lacquer coat, the gold chain of office",
        garment="a black lacquer coat with a tartan sash and a gold chain of office",
        wide="alone on the harbour office steps above the Pagoda anchorage, tea clippers loading below, terraced hills behind",
        motion="steam lifting from a tea cup, a quick wink, her red hair stirring in the river wind",
        catchphrase="Come in out of the damp, Captain. The tea's free. Nothing else is.",
        bio="She came out as a tea broker's clerk, married nobody and outbid everybody. Foochow made her Mayor because she was already owed money by every man who had a vote.",
        quirk="Smells the tea you brought before she looks at your face.",
        vice="First-flush leaf, a good argument and winning it by a farthing.",
        secret="Her finest harbour dues ledger is a second one, written in her late father's cipher.",
        stats={"cunning": 8, "nerve": 7, "charm": 9, "greed": 7}),
    "nagasaki": dict(
        name="Sono van Leeuwen", age=40, origin="Dejima, Nagasaki", color="#7a4e86", voice="Katrien",
        delivery="soft, exact and courteous, every word placed like a stone in a garden",
        heritage="Dutch-Japanese Eurasian woman",
        face="slim and curvy, striking hazel eyes, honey-brown hair swept up Dutch-fashion with a jade comb",
        home="the lady Mayor of Nagasaki at a lacquered desk in a Dejima merchant house, paper screens, a brass strongbox, a Dutch clock, the gold chain of office, a small exact smile",
        light="soft light through paper screens with a warm lamp beside her",
        clean="an ivory silk Dejima gown with a high collar under a black lacquer coat, the gold chain of office",
        garment="a black lacquer coat with a gold chain of office",
        wide="alone on the sea wall at Dejima at evening, lanterns on the water, green hills folding round the bay",
        motion="a fan closing one rib at a time, her eyes lifting from the ledger",
        catchphrase="You are welcome, Captain. Please do not make me say it differently.",
        bio="Born on the trading island to a Dutch factor and a Nagasaki interpreter, she spoke for both sides until both sides needed her. Now the port opens and closes at her word.",
        quirk="Repeats your last sentence back to you, gently, until you hear what you said.",
        vice="Clocks, plum wine and a guest who knows when to be quiet.",
        secret="She holds the only copy of a treaty clause both governments believe is lost.",
        stats={"cunning": 9, "nerve": 7, "charm": 8, "greed": 5}),
    "manila": dict(
        name="Doña Consolación Ybarra", age=62, origin="Intramuros, Manila", color="#a8452f", voice="Matilde",
        delivery="grand, rolling and theatrical, a Manila grand dame holding court",
        heritage="Spanish-Filipina mestiza grand dame",
        face="heavyset and imposing, a wicked smile, silver hair under a tall tortoiseshell comb and black lace mantilla",
        home="the lady Mayor of Manila at a carved narra desk in a harbour office within the old walls, a brass strongbox spilling silver, a painted fan, the gold chain of office, a wicked welcoming smile",
        light="amber light through capiz shell windows",
        clean="a black lace gown to the throat with a crimson sash and mantilla, the gold chain of office",
        garment="a black lace gown with a crimson sash and a gold chain of office",
        wide="alone on the balcony above the Pasig at sunset, church towers and moored lorchas behind, fan in hand",
        motion="her fan snapping open, the lace of her mantilla lifting in the evening air",
        catchphrase="Kneel if you like, Captain. Pay either way.",
        bio="A convent girl who ran off with a privateer and came home with the privateer's ship and no privateer. Three governors have tried to retire her. She gave each of them a farewell dinner.",
        quirk="Taps her closed fan on your wrist once for every thousand you still owe.",
        vice="Chocolate, gossip, silver and a captain with good manners and bad intentions.",
        secret="Her strongest cannon are bricked into the harbour wall under a plaque to a saint.",
        stats={"cunning": 8, "nerve": 9, "charm": 8, "greed": 8}),
    "saigon": dict(
        name="Madame Solange Perrault", age=50, origin="Marseille, France", color="#8a5a7a", voice="Marta",
        delivery="low, unhurried and French, as if every sentence were a confidence",
        heritage="French woman",
        face="plump and voluptuous, a sensual mouth, knowing eyes, strawberry-blonde curls going silver, piled high",
        home="the lady Mayor of Saigon at a rosewood desk in a shuttered colonial office, a decanter, a brass strongbox, letters tied in ribbon, the gold chain of office, a slow confiding smile",
        light="slatted afternoon sun through green shutters",
        clean="a violet silk day gown with a modest neckline and a tricolour sash, the gold chain of office",
        garment="a violet silk gown with a tricolour sash and a gold chain of office",
        wide="alone on a deep verandah over the Saigon River, ceiling fans, sampans below and storm clouds building",
        motion="wine turning slowly in her glass, shutter shadows sliding across the desk",
        catchphrase="Close the door, Captain. What the port does not hear, it cannot tax twice.",
        bio="A Marseille widow who followed the fleet east with six trunks and a head for percentages. She governs from a chaise and has never lost a file or forgiven an interruption.",
        quirk="Ties your papers with ribbon, and the colour tells her clerks how much to charge.",
        vice="Burgundy, long lunches and secrets that arrive by hand.",
        secret="The letters on her desk are from the admiral's wife, and the admiral knows it.",
        stats={"cunning": 8, "nerve": 6, "charm": 9, "greed": 7}),
    "bangkok": dict(
        name="Khun Ying Saowapha", age=55, origin="Bangkok, Siam", color="#c79a2e", voice="Maricel",
        delivery="quiet, formal and very sure, a court lady who never repeats herself",
        heritage="Siamese noblewoman",
        face="wiry and sharp-featured, fine lines, steel in her eyes, short cropped grey hair in the old court style",
        home="the lady Mayor of Bangkok seated at a gilded low desk in a teak river pavilion, a lacquer strongbox, palm-leaf registers, gold court jewellery and the chain of office, an unblinking composed gaze",
        light="river glare and warm gold under deep eaves",
        clean="a gold-threaded sabai over a high-buttoned court jacket, gold court jewellery and the chain of office",
        garment="a gold-threaded court jacket with a gold chain of office",
        wide="alone at the river landing before the teak pavilion, temple spires and rice barges in the heavy evening air",
        motion="one finger lifting from the register, river light rippling on the ceiling",
        catchphrase="You may speak, Captain. Briefly is better.",
        bio="She served in the inner court for thirty years and learned that the quietest person in the room sets the price. The river customs came to her as a reward. She treats them as an inheritance.",
        quirk="Lets a silence run until you offer more than you meant to.",
        vice="Jasmine tea, perfect manners and watching a proud captain find his.",
        secret="She keeps a register of every favour done in the port, and has never called in the largest.",
        stats={"cunning": 10, "nerve": 8, "charm": 6, "greed": 6}),
    "singapore": dict(
        name="Mrs. Meenakshi Sundaram", age=49, origin="Madras and Singapore", color="#9a3f2a", voice="Anjali",
        delivery="deep, warm and commanding, Indian English with a laugh held just behind it",
        heritage="Tamil woman",
        face="heavyset and voluptuous, dark skin, a gold nose ring, commanding eyes, long black hair in a jasmine-wound plait",
        home="the lady Mayor of Singapore at a broad teak desk in a whitewashed harbour office, account books, a brass strongbox, heavy gold temple jewellery and the chain of office, a warm commanding smile",
        light="hard equatorial noon softened by rattan blinds",
        clean="a deep crimson Kanchipuram silk sari draped modestly over a high-necked blouse, gold temple jewellery and the chain of office",
        garment="a crimson silk sari with a gold chain of office",
        wide="alone on the harbour office balcony over the river mouth, godowns and bumboats below, a monsoon sky",
        motion="gold bangles sliding as she turns a page, jasmine petals stirring in the fan's breeze",
        catchphrase="Come, come, Captain. Let me look at what you've brought me.",
        bio="A chettiar's daughter who could cast accounts before she could read, she lent to the whole waterfront and then governed it. Her generosity is famous and always written down.",
        quirk="Adds your figures aloud faster than your clerk can, and smiles at the difference.",
        vice="Sweet milk coffee, gold weighed by her own hand and a captain who can be fed.",
        secret="She owns the mortgage on the Governor's own house.",
        stats={"cunning": 9, "nerve": 8, "charm": 9, "greed": 7}),
    "batavia": dict(
        name="Njonja Wilhelmina de Roos", age=60, origin="Batavia, Java", color="#6a7f3a", voice="Tamara",
        delivery="comfortable, sly and motherly, Dutch vowels and a long memory",
        heritage="Indo (Dutch-Javanese) matriarch",
        face="plump and comfortable, a sly smile, grey hair in a neat bun with a gold pin",
        home="the lady Mayor of Batavia in a cane chair at a teak desk on a deep tiled gallery, a spice box, a brass strongbox, the gold chain of office, a sly motherly smile",
        light="thick golden evening through tamarind leaves",
        clean="a white lace kebaya buttoned over a batik sarong, the gold chain of office",
        garment="a white lace kebaya with a gold chain of office",
        wide="alone on the gallery above the Kali Besar canal, red tile roofs, prahus and frangipani in the dusk",
        motion="her rocking chair easing forward, a palm fan moving lazily, lamp moths circling",
        catchphrase="Eat first, Captain. People are so much more honest with their mouths full.",
        bio="Born in the back of a spice godown, she outlived the Company men who laughed at her and bought their houses. She calls every captain 'child' and bills them like adults.",
        quirk="Presses a sweet into your hand just before she tells you the new rate.",
        vice="Clove cigarettes, card games she never loses and other people's family news.",
        secret="Her nutmeg seedlings grow in a walled garden the old monopoly never found.",
        stats={"cunning": 9, "nerve": 6, "charm": 9, "greed": 8}),
    "calcutta": dict(
        name="Rani Shyamasundari Debi", age=64, origin="Calcutta, Bengal", color="#5a4a8a", voice="Saanvi",
        delivery="slow, heavy-lidded and regal, a widow who weighs each word before she spends it",
        heritage="Bengali zamindar's widow",
        face="heavyset and imposing, a heavy-lidded appraising stare, white hair drawn back severely",
        home="the lady Mayor of Calcutta on a high-backed chair at a marble-topped desk in a pillared river mansion, estate ledgers, an iron strongbox, heavy gold bangles and the chain of office, a slow appraising stare",
        light="dim lamplight and the white glare of the Hooghly between pillars",
        clean="a fine white muslin sari draped modestly over a high-necked blouse, heavy gold bangles and the chain of office",
        garment="a white muslin sari with a gold chain of office",
        wide="alone among the pillars above the Hooghly ghats, country ships on the brown river, a punkah swaying",
        motion="her bangles chiming once, the punkah shadow crossing her face",
        catchphrase="I have outlived better captains than you. Impress me anyway.",
        bio="Widowed young, she held her husband's estates against his brothers, the courts and the Company, in that order. The port came with the riverbank, and the riverbank was already hers.",
        quirk="Closes her eyes while you talk and corrects your arithmetic without opening them.",
        vice="Rosewater sherbet, lawsuits and a visitor who stands until asked to sit.",
        secret="The deed to the best wharf in Calcutta bears two seals, and one of them she carved herself.",
        stats={"cunning": 9, "nerve": 8, "charm": 7, "greed": 8}),
}

# Starter wording for the looks the Mayors' cards were missing. Placeholder first drafts, to be edited on each card.
_LOOKS = {
    "hongkong": dict(
        sultry="leaning back against the teak desk with one hip cocked, chin lowered and a sly look over her shoulder, sliding a jade ring off a finger, the brocade robe open at the throat over a loosened gold bodice exposing her cleavage, the gold chain of office hanging low between her breasts",
        boudoir="the jade brocade robe slipping off both shoulders, the gold bodice laced loose exposing her cleavage, silk stockings above embroidered slippers, the gold chain of office still warm against her skin",
        topless="completely topless under the open jade brocade robe, the gold chain of office hanging low between her breasts",
        nude="completely naked and unhurried at the harbour window, the jade brocade robe fallen across the desk behind her, the gold chain of office the only thing she wears, one hand resting on a stack of silver dollars"),
    "shanghai": dict(
        sultry="standing at the tall window with her weight on one leg, chin lifted, slowly unpinning her crown braid, the black lacquer coat hanging open over an unbuttoned midnight-blue velvet gown exposing her cleavage, the gold chain of office swinging low",
        boudoir="the black lacquer coat dropped from her shoulders, the velvet gown unlaced to the waist exposing her cleavage, ash-blonde hair loosened from its braid, black stockings above polished boots",
        topless="completely topless beneath the open black lacquer coat, ash-blonde hair loose over her shoulders, the gold chain of office the only ornament",
        nude="completely naked and perfectly composed at the Bund window, the lacquer coat and velvet gown folded square on the desk behind her, brass dividers held in one hand, the gold chain of office resting between her breasts"),
    "foochow": dict(
        sultry="perched on the edge of the desk with her ankles crossed, flame-red hair tumbling, a cheeky grin, tugging the tartan sash loose, the lacquer coat open over an unfastened black silk gown exposing her cleavage and freckled shoulders",
        boudoir="the lacquer coat slung over a tea chest, the black silk gown slipping off both freckled shoulders and unlaced exposing her cleavage, tartan sash trailing, stockings above her boots",
        topless="completely topless in the tea-chest light, freckled shoulders and chest bare, tartan sash tied low on her hips, the gold chain of office swinging",
        nude="completely naked and grinning among the tea chests, flame-red hair falling over her freckled shoulders, the tartan sash held in one hand and a tea cup in the other, the black silk gown tossed over a chest lid"),
    "nagasaki": dict(
        sultry="kneeling back on her heels at the lacquered desk, eyes lowered then lifted, easing a jade comb from her hair, the black lacquer coat open over a loosened ivory silk gown exposing her cleavage and collarbones, the gold chain of office slipping low",
        boudoir="the ivory silk gown slid off both shoulders and untied exposing her cleavage, honey-brown hair half down, the black lacquer coat folded beside her, white tabi socks, a small exact smile",
        topless="completely topless behind the paper screen, honey-brown hair coming down, the open lacquer coat held loosely at her hips, the gold chain of office the only ornament",
        nude="completely naked and serene behind a paper screen lit from behind, honey-brown hair loose to her waist, the jade comb in one hand and the gold chain of office resting between her breasts"),
    "manila": dict(
        sultry="seated back in the carved narra chair with her knees apart under her skirts, a wicked smile, tapping a closed painted fan against her lips, the black lace gown unlaced to the sternum exposing her cleavage, the crimson sash slung low, the mantilla slipping from her comb",
        boudoir="the black lace gown unlaced and pushed off her shoulders exposing her cleavage, silver hair half out of its tortoiseshell comb, black stockings with crimson garters, the mantilla trailing off one arm",
        topless="completely topless under the drifting black mantilla, crimson sash tied low on her hips, a painted fan held half open in one hand",
        nude="completely naked and magnificent in the amber capiz light, only the black lace mantilla trailing from her silver hair and the gold chain of office on her chest, a painted fan held low and open, her black lace gown abandoned over the carved chair"),
    "saigon": dict(
        sultry="reclining on the chaise with one stocking-clad leg draped over the arm, a slow confiding smile, tipping the decanter into a glass, the violet silk gown unbuttoned to the waist exposing her cleavage, the tricolour sash trailing, the gold chain of office slipping low",
        boudoir="the violet silk gown slipping off both shoulders and unbuttoned exposing her cleavage, strawberry-blonde curls coming down, silk stockings with ribbon garters, shutter stripes of sun across her skin",
        topless="completely topless on the chaise in slatted shutter light, the violet silk gown pooled at her waist, tricolour sash loose, the gold chain of office the only ornament",
        nude="completely naked on the chaise with a glass of burgundy in one hand, shutter stripes of afternoon sun across her bare skin, strawberry-blonde curls loose, the violet silk gown and the tricolour sash thrown over the desk behind her"),
    "bangkok": dict(
        sultry="seated upright and unblinking at the gilded low desk, one eyebrow raised, slowly sliding a gold bangle down her wrist, the gold-threaded sabai loosened and the court jacket unbuttoned over her chest exposing her cleavage, the chain of office hanging low",
        boudoir="the gold-threaded sabai unwound and slipping off one shoulder, the court jacket unbuttoned exposing her cleavage, short grey hair bare, gold court jewellery still on, teak shadows across her skin",
        topless="completely topless and utterly composed, the court jacket open and the sabai wrapped low on her hips, gold court jewellery and the chain of office the only ornament",
        nude="completely naked and unblinking in the river glare under the deep eaves, only gold court jewellery and the chain of office on her skin, the gold-threaded sabai and court jacket folded neatly on the low desk, one finger resting on a palm-leaf register"),
    "singapore": dict(
        sultry="leaning back in her chair with a laugh just behind her lips, slipping a sweet between her teeth, the crimson Kanchipuram sari pallu slid off her shoulder and the blouse unhooked exposing her cleavage, gold temple jewellery and the chain of office gleaming, jasmine in her plait",
        boudoir="the crimson Kanchipuram silk sari unwound to her hips and the blouse unhooked exposing her cleavage, jasmine plait over one shoulder, gold bangles and temple jewellery, rattan-blind stripes of light across her skin",
        topless="completely topless in the rattan-striped light, the crimson silk sari wrapped low on her hips, gold temple jewellery, jasmine plait and the chain of office the only ornament",
        nude="completely naked and laughing in the rattan-blind light, only gold temple jewellery, bangles, a jasmine-wound plait and the chain of office on her dark skin, the crimson Kanchipuram silk sari draped over the account books behind her"),
    "batavia": dict(
        sultry="reclining in her rocking chair with a palm fan in one hand, a knowing grin, tucking a clove cigarette behind her ear, the white kebaya unbuttoned and the sarong slipping low exposing her cleavage, the gold chain of office hanging between her breasts",
        boudoir="the white lace kebaya unbuttoned and falling off both shoulders exposing her cleavage, batik sarong loosened low on her hips, silver hair in a loose bun, bare feet on the veranda boards",
        topless="completely topless in the rocking chair, a batik sarong low on her hips, a palm fan in one hand, the gold chain of office the only ornament",
        nude="completely naked and entirely at ease in the rocking chair, a palm fan held low, the gold chain of office on her chest, the white kebaya and batik sarong tossed over a sack of nutmeg beside her"),
    "calcutta": dict(
        sultry="seated on the high-backed chair with a heavy-lidded stare, one heavy gold bangle sliding down her wrist, the white muslin sari pallu fallen from her shoulder and the high-necked blouse unhooked exposing her cleavage, the chain of office hanging low",
        boudoir="the white muslin sari unwound to her waist and the blouse unhooked exposing her cleavage, white hair loosened from its severe knot, heavy gold bangles chiming, pillar shadows across her skin",
        topless="completely topless between the pillars, the white muslin sari wrapped low on her hips, heavy gold bangles and the chain of office the only ornament, a slow appraising stare",
        nude="completely naked and regal between the pillars above the Hooghly, only heavy gold bangles and the chain of office on her skin, the white muslin sari spilled over the marble-topped desk behind her, a punkah shadow crossing her"),
}

_PORT_NAMES = {"hongkong": "Hong Kong", "shanghai": "Shanghai", "foochow": "Foochow", "nagasaki": "Nagasaki",
               "manila": "Manila", "saigon": "Saigon", "bangkok": "Bangkok", "singapore": "Singapore",
               "batavia": "Batavia", "calcutta": "Calcutta"}
# The sheet fields written here; "sultry_plain" comes from her old Port faces card.
_SHEET = ("heritage", "age", "face", "home", "light", "clean", "garment", "wide", "motion")
_LOOK_FIELDS = ("sultry", "boudoir", "topless", "nude")


def port_of(cid):
    """The port of a Mayor's cast key, or ""."""
    port = cid[len("mayor_"):] if str(cid).startswith("mayor_") else ""
    return port if port in _MAYORS else ""


def _card(port, m):
    where = _PORT_NAMES[port]
    card = {k: m[k] for k in ("name", "age", "origin", "color", "delivery", "catchphrase", "bio", "quirk", "vice",
                              "secret", "stats")}
    card.update(
        title="Mayor of {} & Keeper of the Harbour Watch".format(where), home_port=port, voice_id=m["voice"],
        speaking_rate=0.94,
        prompt="An {{adult}} woman (age {age}), a {heritage}, {face}, the lady mayor of {where} in 1860, seated at a "
               "heavy teak desk in her harbour office, a fitted frock coat over a high-necked blouse, the gold chain "
               "of office across her chest, looking straight into the camera with a sly, appraising half-smile, "
               "{{style}}".format(where=where, **{k: m[k] for k in ("age", "heritage", "face")}))
    return card


MAYORS = {"mayor_" + port: _card(port, m) for port, m in _MAYORS.items()}


def sheet(cid):
    """Her Persona Sheet as shipped: {field: wording}. Fields not written yet are left out."""
    port = port_of(cid)
    out = {k: _MAYORS[port][k] for k in _SHEET}
    out.update({k: _LOOKS[port][k] for k in _LOOK_FIELDS})
    out["sultry_plain"] = port_faces.FACES[port]["mayor"]["dress"]
    return out
