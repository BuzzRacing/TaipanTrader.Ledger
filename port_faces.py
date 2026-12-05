"""The port people: each port's Market keeper, Ship master, Mayor and Tax lady (17 Nov 2026; profiles 29 Nov 2026).

Forty people, each with a name, a story, a habit and a look of their own, so no two ports paint the same face. The
keepers and ship masters are men and the mayors and tax ladies women: the comprador, the shipwright and the Mayor
speak over their pictures, so each matches the voice heard.

This is the one place they are written. Each can be edited on their card under Admin > Cast & Voices; the saved
profile is cfg["port_faces"][port][role]. Every picture of them (Media Gallery, recipes, picture tools) is composed
here. Pictures of them are filed under Ports, with the role as the picture's use and the tag TAG.

The Ship master speaks (Dec 2026, from Crimson Ledger): in their port they read the shipwright's lines over their
own pictures, in their own Inworld voice (voice_id, delivery below). Clear the voice and the shipwright speaks there
instead. The Mayor is a full member of the cast (mayor_cast.py, built from the Mayors written here): her entry here
is made from her cast card.
"""
import re

ROLES = (("keeper", "Market keeper"), ("shipmaster", "Ship master"), ("mayor", "Mayor"), ("taxlady", "Tax lady"))
# (key, label, help)
FIELDS = (
    ("name", "Name", "Shown on the stage under their picture."),
    ("story", "Story", "Who they are and how they came to this port."),
    ("quirk", "Quirk", "One habit."),
    ("who", "Look: who they are", "Build, heritage and age in one phrase, ending with the age: \"... man of 38\"."),
    ("hair", "Look: hair", ""),
    ("dress", "Look: dress", "What they wear."),
    ("scene", "Look: doing", "What they are doing, where, with what, and their expression."),
    ("light", "Look: light", ""),
)
MAX = 600
TAG = "port-face"
STYLE = ", romanticized 1860 China Seas photograph, fully dressed, natural skin, hands in frame, 3:4 portrait"
WIDE_STYLE = (", romanticized 1860 China Seas photograph, epic cinematic wallpaper master shot, fully dressed, rich depth "
              "and atmosphere, 16:9")
# A port added in Admin has nobody written for it yet: each starts as this.
BLANK = {role: {"name": "", "story": "", "quirk": "",
                "who": ("man" if role in ("keeper", "shipmaster") else "woman") + " of 35",
                "hair": "neatly dressed black hair",
                "dress": "a close-fitting embroidered oxblood silk jacket buttoned to the collar",
                "scene": "at work in the port, looking up with a friendly smile", "light": "warm harbour light"}
         for role, _label in ROLES}


def _p(name, who, hair, dress, scene, light, quirk, story):
    return {"name": name, "who": who, "hair": hair, "dress": dress, "scene": scene, "light": light, "quirk": quirk,
            "story": story}


FACES = {
    "hongkong": {
        "keeper": _p(
            "Chung Ah-fuk", "wiry, quick-eyed Hakka Chinese man of 27 with a gap-toothed grin",
            "a neat black queue wound once around his neck",
            "a faded indigo cotton jacket with cloth frog buttons and a canvas money apron",
            "juggling two tangerines over a stall stacked with tea tins, one eyebrow raised mid-bargain",
            "bright noon sun through a striped awning",
            "Quotes a price, then looks wounded on its behalf.",
            "Chung came down from the hill villages with one basket of dried plums and sold it before the boat had tied "
            "up. He now runs the busiest stall on the Praya and still counts every plum. He is saving for a shop with a "
            "door, which he intends to open and close all day for the pleasure of it."),
        "shipmaster": _p(
            "Baltasar Machava",
            "very tall, powerfully built Black Mozambican-Portuguese man of 42 from Macau, deep brown skin and a broad "
            "calm face",
            "close-cropped hair greying at the temples and a short trimmed beard",
            "a black sea coat with brass buttons over a white high-collared shirt, sleeves pushed up over strong forearms",
            "sighting along a new spar with one eye closed, a coil of rope over one shoulder",
            "cool morning light off the harbour",
            "Hums fado while he works and denies it.",
            "Baltasar went to sea at twelve as a cook's boy and came ashore a master rigger after a typhoon proved him "
            "the only man aboard who could splice in the dark. Ships leave his yard tighter than they were launched. He "
            "keeps a caged cricket in the sail loft and asks its opinion on the weather."),
        "mayor": _p(
            "Madam Leung Wai-ching", "heavyset, full-figured Cantonese matriarch of 58 with a soft double chin and shrewd eyes",
            "silver-streaked black hair swept up with gold pins",
            "a voluminous imperial-jade brocade robe closed over a gold-embroidered high-necked bodice",
            "pouring tea at a blackwood table without looking at the cup, the port seal beside the pot",
            "soft amber lamplight",
            "Offers tea first and bad news second.",
            "Widowed with five children and one failing rice firm, Madam Leung turned both into institutions. The "
            "merchants elected her because she already knew what each of them owed. Her grandchildren are the only "
            "people in Hong Kong who get an extension."),
        "taxlady": _p(
            "Mrs. Bridget Cassidy", "freckled Irish woman of 31 with green eyes",
            "a riot of copper-red curls barely pinned up",
            "a fitted black waistcoat buttoned over an ivory silk blouse with a high collar",
            "blowing the ink dry on a long receipt while peering over it with a delighted smirk",
            "a shaft of window light full of paper dust",
            "Reads your total aloud as if announcing a prize.",
            "Bridget kept the books for her father's Cork inn, where creative arithmetic was a family sport, and became "
            "very hard to fool. She sailed east for the salary and stayed for the arguments. She sends half her wages "
            "home with a note itemising what it is not to be spent on."),
    },
    "shanghai": {
        "keeper": _p(
            "Zhou Baoquan", "round, rosy-faced Ningbo Chinese man of 51 with a magnificent belly",
            "a thin greying queue under a black skullcap with a red knot",
            "a plum silk long gown under a dark sleeveless waistcoat, a jade thumb ring",
            "laughing heartily behind brass scales, one thumb hooked suspiciously close to the weighing pan",
            "warm lantern light among hanging silk",
            "Rests his thumb near the scales and calls it a habit.",
            "Zhou has traded silk through floods, riots and three changes of customs rules, and gained a chin for each. "
            "He knows every weaver upriver by their children's names. He claims to be retiring next spring, and has "
            "claimed it for nine springs."),
        "shipmaster": _p(
            "Harjit Singh", "tall, broad-shouldered Punjabi Sikh man of 36 with kohl-dark eyes and a full black beard neatly tied",
            "a saffron turban wound high and exact",
            "a dark blue naval coat with brass buttons, a woven sash and a steel kara on his wrist",
            "tapping a hull plank with a wooden mallet and listening closely to the note",
            "hazy river dawn",
            "Can name a rotten plank by its sound.",
            "Harjit learned shipwork in a Bombay dockyard and followed a half-finished steamer to Shanghai to see it "
            "done properly. He stayed to fix everyone else's. He sings to new keels, quietly, and the yard has noticed "
            "they leak less."),
        "mayor": _p(
            "Mrs. Ingrid Sjoberg", "statuesque Swedish woman of 45 with ice-blue eyes",
            "ash-blonde hair in a crown braid with loose tendrils",
            "a high-necked midnight-blue velvet gown with long sleeves, under a black captain's coat",
            "standing at a tall window with a brass spyglass lowered, watching the river with a level half-smile",
            "crisp silver light off the river",
            "Starts meetings on the minute, empty chairs or not.",
            "Ingrid commanded her late husband's barque home through the Sunda Strait and found the paperwork harder "
            "than the reefs. She took over the harbour board the year it lost its own accounts. She keeps a jar of "
            "salted liquorice for guests she wishes would leave."),
        "taxlady": _p(
            "Mrs. Han Seo-yeon", "slender, elegant Korean woman of 29 with a long neck and a cool gaze",
            "black hair in a low chignon held by a silver binyeo pin",
            "a plum silk jeogori jacket neatly tied, over a high-waisted crimson skirt",
            "turning a ledger page with the tip of a brush handle, eyes lifted in polite disbelief",
            "pale paper-screen light",
            "Says \"interesting\" and nothing else for a very long time.",
            "A scholar's daughter who read the account books when she had finished the poetry, Seo-yeon found them more "
            "honest. She is saving to print her father's verses in a proper binding. Captains who recite one back to her "
            "get a warmer \"interesting\"."),
    },
    "nagasaki": {
        "keeper": _p(
            "Yoshida Gensuke", "small, bright-eyed Japanese man of 68 with deep laugh lines and wispy white eyebrows",
            "thinning white hair tied in a modest topknot",
            "a grey-blue cotton kimono with an indigo shop apron",
            "holding a porcelain bowl up to the light and flicking it with one fingernail to hear it ring",
            "soft light through sliding paper screens",
            "Refuses to sell a bowl to anyone who holds it badly.",
            "Gensuke has sold porcelain on the same corner for fifty years and remembers who broke what. He learned "
            "enough Dutch from Dejima traders to haggle and to complain about the weather. His apprentices say he is "
            "strict; his cat says otherwise."),
        "shipmaster": _p(
            "Tsuneyoshi Raizo", "lean, wiry, hard-muscled Japanese man of 33 with a thin scar on one cheek",
            "black hair pulled into a high topknot with a twisted cloth headband",
            "a dark workman's happi coat tied over a closed under-kimono, a tool roll at the hip",
            "crouched on a timber with a long plane, curls of pale wood around his feet, glancing up unimpressed",
            "low golden evening light in an open boathouse",
            "Answers most questions by planing something.",
            "Raizo's family built fishing boats for six generations, and then the black ships arrived and he wanted to "
            "know how they worked. He traded sake for drawings until he could build one himself. The scar is from a "
            "chisel, and he lets people assume otherwise."),
        "mayor": _p(
            "Mevrouw Orin de Vries", "striking Dutch-Japanese woman of 40 with hazel eyes and a slim figure",
            "honey-brown hair swept up Dutch-fashion with a jade comb",
            "a gown of ivory silk with a high lace collar, under a black coat",
            "seated very upright between a brass globe and a flower arrangement, a folding fan closed against her palm",
            "cool twilight with one warm lantern",
            "Closes her fan with a snap to end a debate.",
            "Orin grew up translating between her father's counting house and her mother's family, usually improving both "
            "sides. The town chose her because nobody else could be understood by everyone. She is writing a dictionary "
            "of insults and is stuck, happily, on the letter k."),
        "taxlady": _p(
            "Mrs. Abigail Freeman", "African-American woman of 34 from New Bedford, rich dark brown skin and a warm sharp smile",
            "hair wrapped high in an oxblood silk headscarf, gold hoops in her ears",
            "a fitted black waistcoat buttoned over a white high-collared blouse",
            "sharpening a quill with a small penknife, a stack of manifests squared neatly before her",
            "clear sea light through a shipping-office window",
            "Sharpens her quill when your sums look wrong.",
            "Abigail kept a whaler's accounts from shore until her husband's last voyage, then took ship to see where "
            "the oil money went. Nagasaki wanted someone who could count in English and would not be hurried. She plays "
            "the concertina badly on rest days and invites the neighbours to suffer."),
    },
    "manila": {
        "keeper": _p(
            "Mang Isko Dimaculangan",
            "cheerful, barrel-chested Tagalog Filipino man of 46 with warm brown skin and a thick moustache",
            "short black hair under a wide woven salakot hat",
            "an embroidered pina-fibre barong shirt buttoned to the collar and dark trousers",
            "fanning himself with a palm fan behind sacks of sugar and coils of abaca, offering a sample with a wink",
            "hot dappled market sun",
            "Throws in one free mango and mentions it for a week.",
            "Isko began with a single carabao cart and now supplies half the waterfront with sugar and rope. His stall "
            "is where Manila goes to hear who got married and who should not have. He keeps a fighting rooster that has "
            "never fought, being far too well fed."),
        "shipmaster": _p(
            "Panglima Jamil Arasid", "muscular, sun-browned Tausug Moro man of 41 with fierce dark eyes and a close beard",
            "hair bound under a richly patterned headcloth",
            "a fitted black jacket with rows of small buttons over a bright wrapped sash",
            "hauling a yard rope hand over hand on a beached outrigger, grinning with effort",
            "blazing tropical afternoon, deep blue sea behind",
            "Judges a captain by how they tie a knot.",
            "Jamil raced the fastest boats in Sulu until a governor offered him a choice between a cell and a shipyard. "
            "He chose the yard and has been smug about it ever since, because it pays better. His hulls are narrow, "
            "quick and faintly disrespectful to patrol cutters."),
        "mayor": _p(
            "Dona Remedios Alvarado", "heavyset, imposing Spanish-Filipina grand dame of 62 with a wicked smile",
            "silver hair under a tall tortoiseshell comb and black lace mantilla",
            "a high-necked black lace gown with long sleeves and a crimson sash",
            "enthroned in a carved chair, peering through a lorgnette with enormous amusement",
            "candle gold against dark carved wood",
            "Remembers every promise made at her dinner table.",
            "Dona Remedios has outlived two husbands, three governors and an earthquake that took the east wing of her "
            "house. She runs the port from the dining table, where nobody can leave before dessert. She cheats at cards "
            "and gives the winnings to the church, to keep matters square."),
        "taxlady": _p(
            "Binibining Liwayway Tan", "slender, sharp-featured Chinese-Filipina woman of 30",
            "a long black braid wound with gold thread",
            "a fitted embroidered blouse buttoned to the collar, over a striped saya skirt",
            "flicking abacus beads at speed with one hand while holding up a manifest with the other",
            "bright capiz-shell window light",
            "Finishes your arithmetic before you start it.",
            "Liwayway learned the abacus in her uncle's shop and the Spanish forms from a clerk who owed him money. She "
            "is the only person in the customs house who understands both. Her ambition is a house by the water with no "
            "paper in it whatsoever."),
    },
    "saigon": {
        "keeper": _p(
            "Nguyen Van Loc", "slender, courtly Vietnamese man of 55 with a long thin grey goatee",
            "grey hair under a neatly wound black turban",
            "a deep teal silk tunic with a high collar",
            "rubbing a pinch of cinnamon between his fingers and closing his eyes to judge the scent",
            "slatted shutter light over baskets of spice",
            "Sniffs your silver, as a joke, mostly.",
            "Loc was once a village schoolmaster and still corrects people's counting. He trades spice because pupils "
            "never paid and pepper does. He composes a two-line poem for every large sale and charges nothing extra, "
            "which customers regard as a narrow escape."),
        "shipmaster": _p(
            "Mamadou Ndiaye", "tall, powerfully built Senegalese man of 38 with very dark skin and high cheekbones",
            "close-shaved head under a red knitted sailor's cap",
            "a French naval coat with brass buttons over an indigo tunic",
            "unrolling a ship's plan across an upturned dinghy and pinning it flat with two mallets",
            "heavy humid light before rain",
            "Names every hull after a river back home.",
            "Mamadou joined the French fleet at Saint-Louis as a caulker and finished three campaigns as its best one. "
            "When the squadron sailed he stayed, having found a slipway and a noodle seller he trusted. He insists the "
            "second was the deciding matter."),
        "mayor": _p(
            "Madame Delphine Aubert", "plump French woman of 50 with knowing eyes",
            "strawberry-blonde curls going silver, piled high",
            "a violet silk gown with a high lace collar and long sleeves, and a tricolour sash",
            "fanning herself beside a table of pastries and unsigned petitions, choosing a pastry first",
            "warm shuttered afternoon light",
            "Signs nothing on an empty stomach.",
            "Delphine came out as a confectioner and catered so many official quarrels that she learned to end them. Her "
            "appointment was meant to be temporary, six years ago. She still bakes before council, and the vote tends to "
            "follow the almond tart."),
        "taxlady": _p(
            "Neang Sophea Chan", "sun-gold Khmer woman of 33 with a serene round face",
            "short cropped black hair in the Khmer fashion and gold earrings",
            "a wrapped silk sampot and a fitted jacket buttoned to the throat",
            "pressing a red seal firmly onto a document with both hands, entirely unbothered",
            "soft green light through banana leaves",
            "Stamps so hard the inkpot jumps.",
            "Sophea carved seals in her father's workshop and could spot a forged one from across a room. The customs "
            "house hired her after she pointed out that theirs was. She still carves at night, mostly small animals for "
            "the children on her lane."),
    },
    "bangkok": {
        "keeper": _p(
            "Lim Heng Thong", "heavy, round-faced, jolly Teochew-Thai man of 47 with a generous belly",
            "a shaved forehead and short thick queue",
            "a loose white cotton jacket buttoned high and indigo wrapped trousers",
            "leaning out from a floating market boat piled with fruit and rice sacks, offering a durian with great pride",
            "sparkling canal sunlight",
            "Haggles lying down when the day is hot.",
            "Heng Thong sells from the same boat he was born on, now somewhat lower in the water. He can steer, weigh "
            "rice and settle a family argument at once. He has promised his wife he will move ashore the moment the "
            "shore starts floating."),
        "shipmaster": _p(
            "Nakhoda Yusof bin Awang", "athletic Malay man of 31 with sun-browned skin and a bright reckless smile",
            "black hair under a folded songket headcloth",
            "a short fitted baju jacket buttoned over a cotton tunic, a checked sarong hitched at the knee",
            "swinging from a rope beside a half-planked hull, an adze in one hand",
            "golden river light",
            "Tests every mast by climbing it.",
            "Yusof inherited his grandfather's adze and none of his grandfather's patience. He builds fast and then sails "
            "the thing himself to see what falls off. Very little does, which annoys the older builders enormously."),
        "mayor": _p(
            "Khun Ladda Suwan", "wiry, sharp-featured Siamese noblewoman of 55 with fine lines and steel in her eyes",
            "short cropped grey hair in the old court style",
            "a gold-threaded silk jacket buttoned high under a draped sabai, with gold court jewellery",
            "standing in a teak pavilion with a lotus bud in hand, one eyebrow lifted at a petitioner",
            "river-reflected light on gold leaf",
            "Waits in silence until you offer a better figure.",
            "Ladda managed a royal granary for twenty years and was never short a single basket. The river merchants "
            "asked for her, then briefly regretted it. She raises prize fish and gives each one the name of a trader who "
            "has disappointed her."),
        "taxlady": _p(
            "Mrs. Hansa Mehta", "Gujarati woman of 37 with a gold nose ring and kohl-lined eyes",
            "long oiled black hair in a thick plait",
            "a vivid bandhani silk sari draped over a long-sleeved, high-necked blouse",
            "running a finger down a column of figures and stopping dead on one, with a slow smile",
            "warm lamp glow with jewel colours",
            "Always finds the one chest you forgot.",
            "Hansa's family have traded cloth across three oceans, and she audited all the cousins before she was twenty. "
            "Bangkok offered her a desk far from every one of them. She writes home weekly and encloses corrections."),
    },
    "singapore": {
        "keeper": _p(
            "Baba Tan Keng Siew", "dapper, round-faced Peranakan man of 39 with a coy smile",
            "a glossy queue and a small black cap with a pearl button",
            "an ivory silk jacket with gold buttons over batik trousers, a watch chain across the front",
            "presenting an open tin of nutmeg with a theatrical bow in a tiled shop arcade",
            "clear morning light on painted tiles",
            "Changes his watch chain to suit the customer.",
            "Keng Siew inherited a spice house and added a mirror, two parrots and excellent manners. He knows the price "
            "in four ports before breakfast. He is secretly teaching one parrot to say \"a bargain\", with mixed success."),
        "shipmaster": _p(
            "Daeng Mappasessu", "sinewy, scarred, sun-darkened Bugis sea captain, a man of 52 with calm hooded eyes",
            "long greying hair tied back with a red cord under a woven headcloth",
            "a fitted black coat buttoned over a plain linen shirt and a silk waist sash",
            "standing beneath the great curved bow of a wooden schooner, palm pressed to its planks",
            "deep orange sunset on wet timber",
            "Will not launch on a Tuesday.",
            "Mappasessu sailed the monsoon routes for thirty years and builds the boats he wished he had had. He draws no "
            "plans, having the whole hull in his head. He says each ship tells him its name at launching, and so far "
            "none has asked to be called anything silly."),
        "mayor": _p(
            "Mrs. Meenakshi Raman", "heavyset Tamil woman of 49 with dark skin, a gold nose ring and commanding eyes",
            "long black hair in a jasmine-wound plait",
            "a deep crimson Kanchipuram silk sari over a long-sleeved high-necked blouse, heavy gold temple jewellery",
            "rising from her desk with both hands flat on a harbour chart",
            "bright tropical light through tall louvres",
            "Knows your cargo before you declare it.",
            "Meenakshi ran a chandlery that lent to half the harbour and never lost a debt or a friend. When the quay "
            "committee deadlocked, she brought food and left as its head. Her door is open from dawn, and so is the "
            "queue."),
        "taxlady": _p(
            "Bibi Zainabu Said", "tall, slender Swahili woman of 32 from Zanzibar with deep brown skin and an elegant neck",
            "hair wrapped in a bright kanga headwrap, gold coins at her brow",
            "a fitted black waistcoat buttoned over a white high-collared blouse",
            "weighing a single clove in her palm, the other hand resting on a fat account book, trying not to laugh",
            "sea-breeze light with fluttering shutters",
            "Collects sayings, and charges interest on them.",
            "Zainabu grew up among clove warehouses and can price a sack by its smell through a closed door. She came to "
            "Singapore for one season to settle an uncle's debts, and found others needed settling too. Each receipt of "
            "hers carries a proverb nobody requested."),
    },
    "batavia": {
        "keeper": _p(
            "Said Umar Alhabshi", "tall, lean Hadhrami Arab-Javanese man of 44 with an aquiline nose and a neat dark beard",
            "a white embroidered cap with a loosely wound turban cloth",
            "a long striped silk robe over a high-collared shirt and a broad belt",
            "pouring coffee in a long stream beside open sacks of beans and bolts of batik",
            "amber light in a deep shuttered shophouse",
            "No price is spoken before the second cup.",
            "Umar's grandfather arrived with a chest of dates and a good memory. Umar still has the memory, and lends "
            "against a handshake if he knows your mother. He walks the canal at dusk to count competitors' lanterns."),
        "shipmaster": _p(
            "Baas Willem Brouwer",
            "big-boned, sun-reddened Dutch man of 57 with forearms like a stevedore's and a flaxen-grey beard",
            "thinning fair hair under a battered flat sailor's cap",
            "a faded blue coat open over a buttoned waistcoat and laced linen shirt, sleeves rolled",
            "scowling affectionately at a wooden ship model held in huge careful hands",
            "flat white tropical glare in a boat shed",
            "Complains about your hull while repairing it perfectly.",
            "Willem came out for two years and has been grumbling about the heat for thirty-three. No one patches a hull "
            "better, a fact he mentions before anyone else can. He grows tulips in pots and takes their annual failure "
            "personally."),
        "mayor": _p(
            "Ibu Cornelia Raden", "plump, comfortable Dutch-Javanese matriarch of 60 with a sly smile",
            "grey hair in a neat bun with a gold pin",
            "a white lace kebaya pinned with gold brooches over a batik sarong, a gold chain of office",
            "rocking in a cane chair on a wide veranda, a sealed letter in her lap and a knowing look",
            "soft green garden light",
            "Appears to be dozing during the important part.",
            "Cornelia speaks four languages and listens in six. Governors take her for a harmless grandmother, which has "
            "been the cornerstone of her career. She does have eleven grandchildren, and uses them as messengers."),
        "taxlady": _p(
            "Mademoiselle Voahangy Rakoto", "Malagasy woman of 28 with dark brown skin and wide-set bright eyes",
            "tight curls pinned up in small knots",
            "a fitted black high-necked bodice with a white lamba shawl wrapped over both shoulders",
            "tucking a quill behind one ear while sorting coins into exact little towers",
            "cool lamp light in a whitewashed hall",
            "Cannot leave a crooked coin tower alone.",
            "Voahangy left Madagascar with a mission-school sum book and a determination to see a real city. Batavia's "
            "customs house had a backlog of three years, which she cleared in one. She is now looking, with some anxiety, "
            "for another."),
    },
    "calcutta": {
        "keeper": _p(
            "Ghanshyam Agarwal", "stout, genial Marwari man of 53 with a grand curled moustache",
            "a bright yellow tied turban",
            "a long white cotton angarkha with a rose-coloured shawl",
            "sitting cross-legged on white bolsters with a red account book, spreading his hands in innocent surprise",
            "honey light through a carved window screen",
            "Swears every price is ruining him, cheerfully.",
            "Ghanshyam has been on the brink of ruin, by his own account, since before most captains were born, and owns "
            "four godowns. His credit is good from here to Rangoon. He keeps sweets under the cash box for children and "
            "for hard negotiators."),
        "shipmaster": _p(
            "Sidi Feroze Mubarak", "tall, powerful Siddi Afro-Indian man of 40 with very dark skin and broad shoulders",
            "short tight curls and a silver ring in one ear",
            "a black naval coat buttoned over a sturdy silk tunic",
            "lifting a heavy iron-bound pulley block with one arm, chalk marks on the hull behind him",
            "warm dusk on the Hooghly river",
            "Whistles when satisfied, which is seldom.",
            "Feroze served as boatswain to a hundred lascars and learned that a ship is mostly rope and tempers. He now "
            "fits out both in his own yard. At festivals he drums so well that rival yards stop work to listen."),
        "mayor": _p(
            "Srimati Bidhumukhi Devi",
            "heavyset, imposing Bengali landholder's widow of 64, a woman with a heavy-lidded, appraising stare",
            "white hair drawn back severely",
            "a fine white muslin sari draped over a long-sleeved blouse, heavy gold bangles",
            "seated behind a low desk stacked with petitions, one hand raised for silence",
            "dim cool light in a pillared hall",
            "One lifted finger ends any speech.",
            "Bidhumukhi was told that a widow should retire to prayer, and instead recovered her estate through nine "
            "years of lawsuits. Calcutta's merchants came to her for advice, then for rulings. She prays daily, mainly "
            "for the patience to hear them."),
        "taxlady": _p(
            "Miss Clara D'Souza", "slender Anglo-Indian woman of 27 with olive skin and grey eyes",
            "chestnut hair in a loose Victorian chignon",
            "an emerald bodice with a high collar, under a fitted black jacket",
            "adjusting small round spectacles over a towering stack of ledgers, a pencil between her fingers",
            "afternoon light striped by a swaying punkah",
            "Alphabetises her complaints.",
            "Clara taught arithmetic until she noticed that the customs office paid better and the pupils there were "
            "worse. She is quietly studying law from borrowed books. Captains who bring her a new volume find the queue "
            "surprisingly short."),
    },
    "foochow": {
        "keeper": _p(
            "Lam Hoi-sang", "sun-browned, strong-armed Tanka boatman of 33 with a wide easy grin",
            "black hair under a woven bamboo hat tied with ribbons",
            "a faded blue jacket buttoned over a red tunic and rolled trousers",
            "standing in the stern of a sampan laden with tea chests, holding out a small packet of leaves",
            "misty green river morning",
            "Brews a sample on a stove in mid-river.",
            "Hoi-sang's whole shop floats, which spares him rent and unwelcome visitors. He grades tea by tasting river "
            "water first, so he says, to clear the palate. He once sold the same joke to an entire clipper crew."),
        "shipmaster": _p(
            "Gao Tiezhu", "stocky, immensely strong Hoklo Chinese man of 61 with a broken nose and bushy grey eyebrows",
            "an iron-grey queue coiled around his head",
            "a black quilted jacket buttoned over a plain tunic, sleeves rolled",
            "hammering caulking into a junk's seam with a wooden maul, squinting fiercely",
            "smoky orange light from pitch fires",
            "Praise from him is a single grunt.",
            "Tiezhu has built junks for forty years and has an opinion about every foreign rudder. His three daughters "
            "run the yard accounts and, in practice, him. He carves toy boats at night and floats each one before he "
            "allows a child to have it."),
        "mayor": _p(
            "Mrs. Morag Sinclair", "freckled Scottish woman of 42 from the tea trade",
            "flame-red hair loose down her back",
            "a tartan sash over a high-necked black silk gown, and a dark lacquered coat",
            "sniffing a steaming tasting cup with a row of others before her, eyes narrowed in judgement",
            "grey-gold light through lattice windows",
            "Spits out bad tea and says so.",
            "Morag came as a company tea taster and bought the company when it faltered. The merchants made her Mayor on "
            "the theory that it would keep her out of the auctions. It has not. She writes to Dundee for marmalade and "
            "rations it like powder."),
        "taxlady": _p(
            "Ma Ruolan", "Hui Muslim Chinese woman of 36 with grey-green eyes",
            "hair under a dark silk cap with a veil thrown back",
            "a dark green silk jacket buttoned to the collar",
            "weighing silver on a small hand scale, glancing up with a patient dry look",
            "cool morning light with drifting river mist",
            "Weighs everything twice, aloud.",
            "Ruolan took over her family's silver-assaying bench at twenty and has not been wrong in public since. The "
            "customs house borrows her scales and, with them, her. She practises calligraphy on old receipts and has "
            "framed one, anonymously, for the Mayor."),
    },
}


def is_role(role):
    """Is a Port picture with this use a picture of one of these people? (The tax lady's moods are the Port
    Authority officer's pictures, not theirs.)"""
    return role in dict(ROLES) or str(role).startswith("mayor_")


def parts(face, port_name, wide=False):
    """(who they are and what they wear, what they are doing, the rest of the prompt)."""
    head = ", ".join(x for x in ("An adult " + face["who"], face["hair"],
                                 "wearing " + face["dress"] if face["dress"] else "") if x)
    tail = ", in {} in 1860".format(port_name) + (", " + face["light"] if face["light"] else "")
    return head, face["scene"], tail + (WIDE_STYLE if wide else STYLE)


def compose(face, port_name, action="", wide=False):
    """The full picture prompt. action replaces what they are doing (a promotion, a plea for help)."""
    head, scene, tail = parts(face, port_name, wide)
    doing = action or scene
    return head + (", " + doing if doing else "") + tail


# The roles that speak, and what their cards hold besides the profile.
SPEAKS = ("shipmaster",)
VOICE_FIELDS = ("voice_id", "delivery")
VOICE_RE = re.compile(r"^[\w.:\-/]{0,120}$")
_TITLES = {"mayor": "Mayor of {} & Keeper of the Harbour Watch", "shipmaster": "Ship Master of {} & Master of the Slips"}
_RATES = {"mayor": 0.94, "shipmaster": 1.0}
# Their colour on the screens while they speak; a port added in Admin takes the plain one.
_COLORS = {
    "mayor": {"hongkong": "#b8862b", "shanghai": "#5f86a8", "foochow": "#4e7a52", "nagasaki": "#7a4e86",
              "manila": "#a8452f", "saigon": "#8a5a7a", "bangkok": "#c79a2e", "singapore": "#9a3f2a",
              "batavia": "#6a7f3a", "calcutta": "#5a4a8a"},
    "shipmaster": {"hongkong": "#4a6f8a", "shanghai": "#3f6a94", "foochow": "#3f7a6a", "nagasaki": "#4f5f86",
                   "manila": "#3a7a80", "saigon": "#4a5a90", "bangkok": "#3a8a7a", "singapore": "#3f6f7f",
                   "batavia": "#527a94", "calcutta": "#4a4f8a"},
}
# The Ship masters' voices: male Inworld voices the Taipan cast already uses.
_YARD = "low, blunt and sure, a yard boss who has launched more hulls than you have sailed"
_SHIP_VOICES = {
    "hongkong": ("Ronald", "deep, calm and unhurried, a big man who hums while he works"),
    "shanghai": ("Clive", "measured and exact, a Bombay-trained shipwright who listens to timber"),
    "nagasaki": ("Satoshi", "short, dry and unimpressed, a craftsman who would rather be planing"),
    "manila": ("Alex", "bright and cocky, a retired racer who still sails too fast"),
    "saigon": ("Desmond", "warm and booming, a caulker who laughs at his own jokes"),
    "bangkok": ("Boonleng", "quick and reckless, a young builder who tests every mast by climbing it"),
    "singapore": ("Mark", "quiet and grave, an old sea captain who never hurries a launch"),
    "batavia": ("Dennis", "gruff and grumbling, a Dutch yard boss with a soft heart"),
    "calcutta": ("Timothy", _YARD),
    "foochow": ("Ming", "gravelly and plain-spoken, a strong old builder of junks"),
}
for _port, (_v, _d) in _SHIP_VOICES.items():
    if _port in FACES:
        FACES[_port]["shipmaster"].update(voice_id=_v, delivery=_d)


def _keys(role):
    return [k for k, _l, _h in FIELDS] + (list(VOICE_FIELDS) if role in SPEAKS else [])


def carry_over(card, face, port):
    """A Mayor's new cast card takes whatever was written on her old Port faces entry in place of the shipped words."""
    face = face if isinstance(face, dict) else {}
    shipped = FACES.get(port, {}).get("mayor", BLANK["mayor"])
    for key, field in (("name", "name"), ("story", "bio"), ("quirk", "quirk")):
        if face.get(key) and face[key] != shipped.get(key):
            card[field] = face[key]
    for key, field in (("dress", "clean"), ("light", "light")):
        if face.get(key) and face[key] != shipped.get(key):
            card["look"][field] = face[key]


def _from_card(card, default):
    """The Mayor's profile as the screens and picture prompts read it, from her cast card. A part of the card still
    worded as shipped keeps the shipped profile wording."""
    import mayor_cast                       # it reads FACES, so not at the top
    look, port = card.get("look") or {}, card.get("home_port") or ""
    was = mayor_cast.sheet("mayor_" + port) if mayor_cast.port_of("mayor_" + port) else {}
    shipped = mayor_cast.MAYORS.get("mayor_" + port) or {}
    out = {k: default.get(k, "") for k, _l, _h in FIELDS}
    for key, field in (("name", "name"), ("story", "bio"), ("quirk", "quirk")):
        if card.get(field) and card[field] != shipped.get(field):
            out[key] = card[field]
    if (look.get("heritage"), look.get("face"), card.get("age")) != (was.get("heritage"), was.get("face"), was.get("age")):
        out["who"] = "{} of {}".format(look.get("heritage") or "woman", card.get("age"))
        out["hair"] = look.get("face") or ""
    if look.get("clean") and look["clean"] != was.get("clean"):
        out["dress"] = look["clean"]
    if look.get("light") and look["light"] != was.get("light"):
        out["light"] = look["light"]
    return out


def clean(cfg, errors=None):
    """Tidies cfg["port_faces"] in place: every port in the game has all four people, each with every field. A saved
    entry with no name field predates the profiles (looks only, with women as keepers and ship masters): it takes the
    shipped profile. A port's Mayor with a cast card (mayor_<port>) is made from that card."""
    saved = cfg.get("port_faces") if isinstance(cfg.get("port_faces"), dict) else {}
    out = {}
    for port in cfg.get("ports") or {}:
        mine = saved.get(port) if isinstance(saved.get(port), dict) else {}
        out[port] = {}
        for role, label in ROLES:
            default = FACES.get(port, {}).get(role, BLANK[role])
            card = (cfg.get("characters") or {}).get("mayor_" + port) if role == "mayor" else None
            if card:
                out[port][role] = {k: " ".join(str(v).split())[:MAX] for k, v in _from_card(card, default).items()}
                continue
            face = mine.get(role)
            face = face if isinstance(face, dict) and "name" in face else {}
            out[port][role] = {k: " ".join(str(face[k] if k in face else default.get(k, "")).split())[:MAX]
                               for k in _keys(role)}
            if role in SPEAKS and not VOICE_RE.match(out[port][role]["voice_id"]):
                if errors is not None:
                    errors.append("Port people / {} of {}: the voice ID has characters Inworld does not use".format(label, port))
                out[port][role]["voice_id"] = ""
    cfg["port_faces"] = out


def speaker(cfg, cid):
    """The cast entry of a port's own Ship master ("shipmaster_<port>"), made from their card, or None: not one of
    them, or their voice has been cleared."""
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
    """{cast key: entry} for every port person who has a voice."""
    found = ((role + "_" + port, speaker(cfg, role + "_" + port))
             for port in cfg.get("port_faces") or {} for role in SPEAKS)
    return {cid: c for cid, c in found if c}


def profiles(cfg):
    """{port: {role: {name, story, quirk}}} for the screens: the stage plate and the story card."""
    return {port: {role: {k: face.get(k, "") for k in ("name", "story", "quirk")} for role, face in people.items()}
            for port, people in (cfg.get("port_faces") or {}).items()}
