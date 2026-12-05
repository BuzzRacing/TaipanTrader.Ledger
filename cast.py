"""SeaTrader cast: the characters who read the game aloud.

Each character has a profile card (portrait, Inworld voice, invented history
and a few numbers for fun) and speaks the lines assigned to them under
Admin > Cast & Voices. The defaults below are only a starting point; every
field can be changed on the Admin page, and characters can be added or removed.

LINE_DEFAULTS says who reads each line of game wording (the keys in
strings.py). A line not listed falls back to PREFIX_DEFAULTS by its group:
captain's log and confirmations go to the narrator, news to the crier.
An empty speaker ("") keeps a line silent.
"""
import copy
import re

import house_voice
import jail_cast
import jail_text
import legend_cast
import legend_text
import mayor_cast
import persona_sheet as _ps
import port_faces
import mandarin_text
import receipt_ration
import single_text
import strings
import table_chatter
import robbery_text
import spice_text
import trade_text

STAT_KEYS = ["cunning", "nerve", "charm", "greed"]
STAT_LABELS = {"cunning": "Cunning", "nerve": "Nerve", "charm": "Charm", "greed": "Greed"}
BRAND_LINKS = ["", "lender", "pirate", "bank"]   # name follows Brand > Characters and places
MODELS = [
    ["inworld-tts-2-flash", "TTS-2 Flash (fast, lower cost)"],
    ["inworld-tts-2", "TTS-2 (most expressive; follows each character's delivery note)"],
    ["inworld-tts-1.5-max", "TTS-1.5 Max"],
    ["inworld-tts-1.5-mini", "TTS-1.5 Mini"],
]
# Groups of wording that can be read aloud. Everything else (buttons, labels) never is.
SPOKEN_GROUPS = {"l": "Captain's log", "n": "News", "m": "Confirmations", "e": "Rule messages"}
# Pieces of other lines rather than lines of their own.
FRAGMENTS = re.compile(r"^l\.(sea|how_)")
PREFIX_DEFAULTS = {"l": "narrator", "n": "crier", "m": "narrator", "e": "narrator"}

_ADULT = "adult"
_STYLE = ("romanticized cinematic historical realism, China Seas 1860, humid salt haze, natural skin, "
          "weathered maritime materials, lacquer black, oxblood silk, antique brass, imperial jade, "
          "fully and modestly dressed, family-friendly, knees-up 3:4 portrait, hands visible, "
          "original face and garment design")

CHARACTERS = {
    "narrator": {
        "name": "Roxana Cama", "title": "First Mate & Queen of the Black Log", "brand_link": "",
        "age": 41, "origin": "Bombay", "home_port": "calcutta", "color": "#2f6b5a", "portrait": "",
        "voice_id": "Deborah", "speaking_rate": 1.0,
        "delivery": 'low, poised and measured, a seasoned pirate officer making every entry sound like a verdict',
        "catchphrase": "The black log remembers, Captain. Pray I write kindly of you.",
        "bio": "Daughter of a Parsi shipping dynasty, Roxana learned navigation aboard her aunt's opium clippers "
               "and double-entry bookkeeping from her mother. She has kept the black logs of three pirate queens, "
               "outlived two, and can make a captain blush or confess with the same level stare.",
        "quirk": "Winds her brass pocket chronometer whenever bad news is coming, which the crew has learned to dread.",
        "vice": 'Fine Darjeeling, good company, and wagers made during storms.',
        "secret": "She owns a quiet one-eighth share in a rival corsair's clipper and has never told you.",
        "stats": {"cunning": 7, "nerve": 6, "charm": 6, "greed": 3},
        "portrait_prompt": 'An {adult} Parsi woman (age 41), the pirate first mate on a schooner quarterdeck in Hong Kong harbour at dusk, black logbook under one arm, brass chronometer in her hand, lacquer-black frock coat buttoned over an ivory high-collared blouse, oxblood sash, black Parsi topi, low gold dusk light, warm soft focus, fine film grain, {style}',
    },
    "bosun": {
        "name": "Patrick “Powder” O'Rourke", "title": 'Bosun & Master Gunner', "brand_link": "",
        "age": 38, "origin": "Cork", "home_port": "singapore", "color": "#b3261e", "portrait": "",
        "voice_id": 'Dennis', "speaking_rate": 1.08,
        "delivery": 'loud, cheerful and fearless, a gunner shouting over cannon fire and wind',
        "catchphrase": "Run out the guns, and mind the fingers you'd like to keep!",
        "bio": 'Patrick shipped out of Cork at twelve, out-shouted the boatswain and out-shot the gunner before he was twenty. He rules the gun deck with a grin and a slow match, and has sunk more rival junks than anyone on the China coast will admit.',
        "quirk": 'Names every cannon after a saint and apologises to them before each broadside.',
        "vice": "Rum, cards and bare-knuckle bouts he swears he didn't start.",
        "secret": "He can't swim a stroke.",
        "stats": {"cunning": 5, "nerve": 10, "charm": 7, "greed": 4},
        "portrait_prompt": 'An {adult} Irish man (age 38), broad-shouldered pirate bosun and master gunner beside a smoking brass cannon, red beard and wild red hair, powder smudges on his face and forearms, coil of slow match in one hand, fierce laughing grin, tobacco-leather waistcoat buttoned over a linen shirt, oxblood sash, sleeves rolled, leather gun belt, hard orange gun-flash from one side, smoke haze, high contrast, {style}',
    },
    "lender": {
        "name": "Madam Wu Lian", "title": "Moneylender & Silver Queen of Hong Kong", "brand_link": "lender",
        "age": 63, "origin": "Canton", "home_port": "hongkong", "color": "#b08a2e", "portrait": "",
        "voice_id": "Xinyi", "speaking_rate": 0.92,
        "delivery": 'unhurried, low and warm, amused, steel underneath; she wants her captain to win and enjoys every minute of watching',
        "catchphrase": 'Madam Wu is patient, my dear. Her interest is not.',
        "bio": "Wu Lian lent her first silver dollar at fourteen and has never lost one since. Half the hongs on "
               "the Praya owe her money and the other half owe her favours. Captains call her a pirate queen because "
               "she can take a fleet with one signature; she merely smiles and adjusts the interest.",
        "quirk": "Speaks of herself as Madam Wu, as if dictating the borrower's final ledger entry.",
        "vice": 'Collects Song celadon, silk fans and very good collateral.',
        "secret": "She quietly funds the orphanage in Wan Chai and would ruin anyone who said so.",
        "stats": {"cunning": 10, "nerve": 6, "charm": 8, "greed": 9},
        "portrait_prompt": 'An {adult} Cantonese woman (age 63), the silver-haired Silver Queen of Hong Kong behind a rosewood desk in a lamplit counting house, abacus, silver dollars and ledgers before her, a faint knowing smile, dark Qing-era silk jacket with a high mandarin collar and imperial-jade fastenings, warm lamplight with a soft glow, rich amber shadows, velvet depth, {style}',
    },
    "pirate": {
        "name": "Admiral Li Yue", "title": "Pirate Queen of the South China Sea", "brand_link": "pirate",
        "age": 48, "origin": "the Pearl River delta", "home_port": "", "color": "#9a3340", "portrait": "",
        "voice_id": "Deborah", "speaking_rate": 0.9,
        "delivery": 'low, slow and cold, a pirate queen who never needs to raise her voice',
        "catchphrase": 'Li Yue does not chase, Captain. She waits.',
        "bio": "Nobody agrees on Admiral Li Yue's face, and the few who saw it up close have learned discretion. "
               "Her war junks hold the sea lanes from Hainan to the Pescadores, and every trader on the coast pays "
               "tribute or pays in ships. She keeps her word exactly, which frightens people more than if she broke it.",
        "quirk": "Sends a single white peony before every attack.",
        "vice": "Pride. She has burned a fleet over an unreturned courtesy.",
        "secret": 'She was a customs clerk once and still reads every Imperial Maritime Customs report by lamplight.',
        "stats": {"cunning": 9, "nerve": 9, "charm": 6, "greed": 8},
        "portrait_prompt": 'An {adult} Cantonese woman (age 48), the Pirate Queen of the South China Sea on the stern deck of a great war junk at night, elaborate pinned hair, a single white peony on the rail, cold and utterly calm, dark quilted silk robe closed over sculpted leather armour, high collar, oxblood sash, lantern light from below, deep blue night, a rim of silver moon, {style}',
    },
    "agent": {
        "name": "Madam Shek Yu-lan", "title": "The Pirate Queen's Agent on the Praya", "brand_link": "",
        "age": 37, "origin": "Macau", "home_port": "hongkong", "color": "#7a3b7d", "portrait": "",
        "voice_id": "Olivia", "speaking_rate": 1.0,
        "delivery": 'silky, wickedly amused and polite as a contract, and twice as binding',
        "catchphrase": 'Protection is cheaper than regret, Captain, and far more restful.',
        "bio": "Madam Shek runs a respectable tea house on the Praya where the tea is excellent and the receipts "
               "are written in a cipher. Captains who pay her leave with a red silk token; captains who don't "
               "leave with a story she will enjoy hearing later.",
        "quirk": "Weighs every coin on a tiny ivory balance, even from people she likes.",
        "vice": "Mahjong, played for stakes she never mentions.",
        "secret": "She keeps a second ledger, and Admiral Li Yue does not know it exists.",
        "stats": {"cunning": 9, "nerve": 7, "charm": 10, "greed": 6},
        "portrait_prompt": "An {adult} Macanese-Chinese woman (age 37), the pirate queen's dangerously glamorous agent seated in a lacquered tea house on the Hong Kong waterfront, small ivory coin balance before her, red silk protection token between two fingers, commanding pose and knowing half-smile, fitted oxblood Qing-era silk jacket with sheer sleeves over a high-necked under-blouse, gold hairpins, red paper-lantern glow, warm smoky haze, soft shadows, {style}",
    },
    "banker": {
        "name": 'Malcolm Haig', "title": 'Chief Cashier & Keeper of the Vault', "brand_link": "",
        "age": 52, "origin": "Edinburgh", "home_port": "hongkong", "color": "#2d4a8a", "portrait": "",
        "voice_id": 'Edward', "speaking_rate": 0.98,
        "delivery": 'dry, precise and imperious, a Scottish banker counting every word and every weakness',
        "catchphrase": "The bank thanks you for your custom. I thank you for your caution.",
        "bio": "Malcolm Haig came out from Edinburgh to audit the bank for six months and seized the chief cashier's chair within six weeks. He trusts iron safes, written receipts and captains who balance their own books. Dockside captains call him the corsair of compound interest, never to his face.",
        "quirk": "Counts change twice, out loud, while holding the customer's gaze.",
        "vice": 'Islay malt at six, adventure novels at seven, and immaculate leather gloves at all hours.',
        "secret": "He writes swashbuckling pirate romances under a lady's pen name; London society devours them.",
        "stats": {"cunning": 6, "nerve": 4, "charm": 3, "greed": 5},
        "portrait_prompt": "An {adult} Scottish man (age 52), tall, lean chief cashier behind a brass teller's grille in a Hong Kong bank, steel spectacles, neat auburn side-whiskers going grey, leather gloves, silver dollars and a ledger before him, cool appraising gaze, severe lacquer-black frock coat over a burgundy silk waistcoat, high white collar and black cravat, cool green banker's-lamp light against warm brass, crisp and glossy, {style}",
    },
    "comprador": {
        "name": "Lau Siu-wah", "title": 'Comprador & Master of the Godowns', "brand_link": "",
        "age": 45, "origin": "Shunde", "home_port": "hongkong", "color": "#2f7d5b", "portrait": "",
        "voice_id": 'Alex', "speaking_rate": 1.04,
        "delivery": 'brisk, warm and razor-shrewd, a merchant closing a deal with dry humour',
        "catchphrase": 'Every price is fair, my friend, if you know exactly when to sell.',
        "bio": 'Orphaned at fifteen, Lau talked his way into a comprador house as a tea-taster and owned it within twelve years. He speaks five languages, reads seven price lists at once, and knows what silk will fetch in Shanghai before the Shanghai merchants do.',
        "quirk": "Taps his abacus beads while you talk, already working out what you'll offer.",
        "vice": 'Cannot resist a bargain, a dare or a beautifully cut silk jacket.',
        "secret": 'His old master, whom everyone thinks he ruined, sold him the business on purpose and lives happily in Macau as a painter.',
        "stats": {"cunning": 9, "nerve": 6, "charm": 7, "greed": 7},
        "portrait_prompt": 'An {adult} Cantonese man (age 45), stout, prosperous comprador in a busy godown of tea chests and silk bales, round shrewd face, thin moustache, long queue, abacus under one arm and writing brush in hand, confident appraising look, storm-blue Qing-era silk changshan with jade buttons, black silk skullcap, jade ring, sticky golden tropical light through shutters, glossy skin, soft focus, {style}',
    },
    "shipwright": {
        "name": 'Tang Wai-lun', "title": 'Master Shipwright & Master of the Keel', "brand_link": "",
        "age": 56, "origin": "Whampoa", "home_port": "hongkong", "color": "#7a4a22", "portrait": "",
        "voice_id": 'Mark', "speaking_rate": 1.0,
        "delivery": 'gruff, warm and teasing, a powerful craftsman who loves timber more than most people',
        "catchphrase": 'A ship is only as good as the hands that caulk her.',
        "bio": "Tang Wai-lun has built junks, lorchas and two British clippers, and says the clippers were the easy ones. He can tell a hull's age by knocking on it and its owner's character by how it was repaired. Captains wait months for his yard and pay double when the Master of the Keel names his price.",
        "quirk": 'Talks tenderly to the ships and bluntly to their owners.',
        "vice": 'Boat races, strong tea and always backing the vessel he built.',
        "secret": 'He carves a small kingfisher inside the keel of every ship he builds, for luck.',
        "stats": {"cunning": 5, "nerve": 7, "charm": 4, "greed": 5},
        "portrait_prompt": 'An {adult} Cantonese man (age 56), muscular master shipwright beside a half-built junk hull, adze on one shoulder, sawdust on sun-browned forearms, grey-streaked hair tied back, weathered hands on teak, proud gruff smile, linen shirt buttoned with sleeves rolled, a leather work apron over it, cloth wrapped at the wrists, late sun through the unfinished ribs of the hull, warm shafts, gentle haze, {style}',
    },
    "customs": {
        "name": 'Inspector Arthur Vane', "title": 'Customs Inspector of the Imperial Maritime Customs', "brand_link": "",
        "age": 39, "origin": "Bath", "home_port": "shanghai", "color": "#4f5d6b", "portrait": "",
        "voice_id": 'Ronald', "speaking_rate": 0.97,
        "delivery": 'crisp, imperious and sharp-tongued, reading the law like a boarding order',
        "catchphrase": 'Your manifest is a fairy tale, Captain. Open the hold.',
        "bio": "Arthur Vane joined the Imperial Maritime Customs because he believed rules were weapons and stayed because nobody wielded them better. He has seized more contraband than any officer on the coast; smugglers call him Shanghai's blue-coated terror, though never within pistol range.",
        "quirk": 'Quotes regulation numbers from memory, including the amendments.',
        "vice": 'Immaculate uniforms, sharp words and smugglers bold enough to make inspection interesting.',
        "secret": 'He lets one charming smuggler escape each New Year, then spends twelve months pretending it was clerical error.',
        "stats": {"cunning": 7, "nerve": 8, "charm": 2, "greed": 1},
        "portrait_prompt": 'An {adult} English man (age 39), tall and powerfully built, close-cropped fair hair and a clipped moustache, fierce customs inspector on a crowded Shanghai wharf, pith helmet under one arm, manifest clipboard and boarding pistol, crates opened behind him, stern glare, storm-blue uniform coat with brass buttons fastened to the collar, white cross-belt, hard morning wharf light, crisp shadows, glossy highlights, {style}',
    },
    "crier": {
        "name": 'Tommy Marsh', "title": 'Gazette Crier & Keeper of Rumours', "brand_link": "",
        "age": 29, "origin": "Liverpool", "home_port": "hongkong", "color": "#c58a1b", "portrait": "",
        "voice_id": 'Timothy', "speaking_rate": 1.06,
        "delivery": 'bright, shameless and theatrical, a cheeky crier working a busy harbour',
        "catchphrase": 'Hear ye, hear ye! Fortunes made, reputations ruined, all before breakfast!',
        "bio": 'Tommy sold newspapers on the Liverpool docks, stowed away on a tea clipper, and talked the Harbour Gazette into hiring him the day he landed. He hears every rumour on the waterfront first and prints the true ones, mostly.',
        "quirk": "Rings a little brass handbell before every headline, even indoors.",
        "vice": 'Gossip, applause and climbing rigging in his Sunday best.',
        "secret": 'Half his best scoops come from Madam Shek, in exchange for the other half.',
        "stats": {"cunning": 6, "nerve": 7, "charm": 9, "greed": 4},
        "portrait_prompt": 'An {adult} English man (age 29), wiry, grinning news crier on the Hong Kong waterfront, holding a fresh broadsheet and brass handbell, ink on his fingers, tousled auburn hair under a battered cocked hat, one boot on a bollard, mid-call, short tobacco-leather jacket over a striped shirt and neckerchief, oxblood trousers tucked into boots, bright cheeky harbour sunshine, sparkle on the water, high-key and playful, {style}',
    },
    "bookmaker": {
        "name": "Isabel “Fan-Tan Bella” da Rocha", "title": "Bookmaker of the Golden Fan & Keeper of the Tally", "brand_link": "",
        "age": 34, "origin": "Macau", "home_port": "hongkong", "color": "#8c5a9e", "portrait": "",
        "voice_id": "Olivia", "speaking_rate": 0.98,
        "delivery": "warm, amused and unhurried, a Macanese gambling-house queen quoting odds as if they were secrets",
        "catchphrase": 'Every house on these seas has a price, Captain. Yours is on my board.',
        "bio": "Born above her father's fan-tan parlour in Macau, Bella was running the tables at fourteen and the "
               "whole house at twenty-five. Now she keeps the Golden Fan on the Hong Kong waterfront, where every "
               "trading house on the China Seas is chalked on her odds board and every rise and ruin is written "
               "in her tally book before the gazette hears of it.",
        "quirk": "Clicks one bead of her gold-and-jade abacus every time a house loses a ship, whoever is watching.",
        "vice": "Long odds, French champagne and captains who think they can bluff her.",
        "secret": "She has a standing wager on how you will finish, and she will not say which way she bet.",
        "stats": {"cunning": 9, "nerve": 7, "charm": 8, "greed": 6},
        "portrait_prompt": 'An {adult} Macanese woman (age 34), the bookmaker of the Golden Fan, leaning over a lacquered fan-tan table with one ringed hand on a gold-and-jade abacus, a chalked odds board behind her, glossy black hair pinned with a gold fan comb, amused gaze straight into the camera, black silk cheongsam-cut gown with oxblood and gold embroidery and a high mandarin collar, jade drop earrings, green baize glow with warm lantern smoke, casino chiaroscuro, glossy highlights, {style}',
    },
    "mayor": {
        "name": 'The Mayor', "title": "Mayor of the Port & Keeper of the Harbour Watch", "brand_link": "",
        "age": 47, "origin": "Each port's own", "home_port": "hongkong", "color": "#a4532f", "portrait": "",
        "voice_id": "Deborah", "speaking_rate": 0.94,
        "delivery": "regal, unhurried and dangerously polite, a port mayor whose courtesy is a loaded pistol",
        "catchphrase": "My harbour, Captain. My watch. My silver.",
        "bio": 'Every treaty port on the China Seas has its Mayor, and every one of them came up the same way: through the harbour office and the counting house. The Mayor sees every ship off personally, and speaks only when a captain tries to leave without paying.',
        "quirk": "Turns the chain of office on her desk one link at a time while she decides what you owe.",
        "vice": "Good port wine, better gossip, and the sound of a dodger's purse being emptied on her desk.",
        "secret": "The harbour watch is three old men and a lantern. Her reputation does the rest.",
        "stats": {"cunning": 8, "nerve": 7, "charm": 6, "greed": 7},
        "portrait_prompt": 'An {adult} Black Swahili woman from Zanzibar (age 47), tall, full-figured and commanding, deep brown skin, hair wrapped high in an oxblood silk headwrap with heavy gold hoops, the Mayor of a treaty port behind a teak harbour-office desk, ledger and iron strongbox before her, gold chain of office, harbour lanterns through the window, cool appraising smile, fitted pirate frock coat buttoned over a high-necked blouse, the gold chain of office across her chest, warm harbour dusk through the window, gold rim light, regal and unhurried, {style}',
    },
    "taxlady": {
        "name": "Mrs. Evelyn Marlowe", "title": "Registrar of the Merchant Houses", "brand_link": "",
        "age": 36, "origin": "Portsmouth, England", "home_port": "hongkong", "color": "#3f6e6a", "portrait": "",
        "voice_id": "Olivia", "speaking_rate": 0.96,
        "delivery": "warm, teasing and conspiratorial; a widow who knows everyone's business and enjoys letting you in on a little of it",
        "catchphrase": "Welcome home, Captain. It's all written down.",
        "bio": "Evelyn kept her husband's harbour register long before the typhoon took him. Captain Henry Marlowe "
               "was Hong Kong's Harbour Master; nobody else could read his book, so they let his widow keep it. Now "
               "she keeps the register of every merchant house on the China Seas, and wherever a house calls home, "
               "she is waiting on the wharf when it comes back: with its papers stamped, and one price from another "
               "port that nobody else has heard yet.",
        "quirk": "Pushes her spectacles up into her hair just before she says something she shouldn't.",
        "vice": "Gossip, good brandy, and being the first to know.",
        "secret": "The register has a second, private column: what every captain owes, and to whom.",
        "stats": {"cunning": 8, "nerve": 6, "charm": 9, "greed": 4},
        "portrait_prompt": 'An {adult} English woman (age 36), Mrs. Evelyn Marlowe, the widowed Registrar of the Port of Hong Kong at a harbour-office desk on a foggy wharf, dark hair pinned up with spectacles pushed up into it, open ledger and a jade-topped pencil, conspiratorial half-smile, black coat buttoned over an oxblood high-collared blouse, a ribbon at her throat, soft fog-diffused window light, pearly and intimate, gentle shadows, {style}',
    },
    # The Accounting Ledger (20 Nov 2026): the House's own bookkeeper, on its rail button and its pages.
    "bookkeeper": {
        "name": "Mademoiselle Céleste Vautrin", "title": "Bookkeeper of the House & Keeper of the House Ledger",
        "brand_link": "",
        "age": 38, "origin": "Pondicherry", "home_port": "hongkong", "color": "#8e1f2c", "portrait": "",
        "voice_id": "Olivia", "speaking_rate": 0.9,
        "delivery": "crisp, dry and warmly exact, a French-Indian bookkeeper who turns every total into a verdict",
        "catchphrase": "Every column balances in the end, Captain. I simply take my time getting there.",
        "bio": "Céleste learned mental arithmetic in her mother's Pondicherry spice shop and double entry in the "
               "counting house upstairs. She has kept the private books of four trading houses, saved two from "
               "ruin, and closed a third before its owner noticed. Now she keeps yours in a crimson-bound ledger "
               "nobody else is allowed to touch, and can spot a bad voyage before the ink is dry.",
        "quirk": "Draws a tiny ship beside every entry that saves the House from disaster.",
        "vice": "Red ink, candied ginger and proving a confident captain wrong to the penny.",
        "secret": "She keeps a private page of predictions and has correctly named the winning House three voyages running.",
        "stats": {"cunning": 8, "nerve": 6, "charm": 9, "greed": 5},
        "portrait_prompt": "An {adult} French-Indian woman (age 38), Mademoiselle Celeste Vautrin, the House's private bookkeeper seated upright at a rosewood desk in a lamplit counting room above the Hong Kong wharf, a great crimson-bound ledger open before her, quill in her ink-stained fingers, gold wire spectacles low on her nose, a wry appraising gaze over the rims, black silk blouse buttoned to the collar under an oxblood waistcoat, candle glow, warm brass and silver highlights, deep red shadows, exacting and composed, {style}",
    },
    # The Thieves (21 Nov 2026): the face of the Accounting Ledger's "Thieves" tile (robbed ashore and from store).
    # She reads the mugging and warehouse-robbery lines (LINE_DEFAULTS below). Voice is provisional: cast her in
    # Admin > Identity > Voice Library (casting lives on the Pi).
    "thieves": {
        "name": "Kamala \u201cMagpie\u201d Pillai", "title": "Pickpocket Queen of the Waterfront & Keeper of Other People's Purses",
        "brand_link": "",
        "age": 31, "origin": "Madras", "home_port": "singapore", "color": "#1f8a8a", "portrait": "",
        "voice_id": "Saanvi", "speaking_rate": 1.08,
        "delivery": "quick, merry and unhurried, a woman who is already holding your purse and is delighted to see you",
        "catchphrase": "Mind your pockets, Captain. Well, mine now.",
        "bio": "Kamala learned the trade in the Madras bazaar at seven. By twenty she could lift a wedding ring in a "
               "handshake. She now runs the waterfront crowd from Singapore to Hong Kong, and she returns hats, "
               "because a gentleman should always go home decent.",
        "quirk": "Leaves a single peacock feather where your purse used to be.",
        "vice": "Silk scarves, sweet chai, and watching a captain pat his empty pocket.",
        "secret": "She has never kept a purse from a sailor with a family aboard. She leaves them the price of a meal and tells nobody.",
        "stats": {"cunning": 9, "nerve": 8, "charm": 9, "greed": 6},
        "portrait_prompt": 'An {adult} Tamil woman (age 31), Kamala "Magpie" Pillai, the pickpocket queen of a crowded Singapore quay market at night, long dark braid wound with jasmine, a small brass nose-stud, one hand lifting a fat purse from a captain\'s coat while the other holds a peacock feather and a china teacup, a mischievous grin as if you have already noticed and do not mind, teal silk jacket buttoned over an ivory high-collared blouse, a wide gold-threaded sash, jasmine in her braid, bangles on one wrist, lantern-lit night market, warm amber lamps against a cool teal haze, playful sparkle on silk and brass, {style}',
    },
    # The Table's Game Master (21 Nov 2026): she opens the month on the Harbor View, says whose turn it is and
    # puts each decision and action item to the Captain. Speaks aloud on the Table only (gm_text.py).
    # Voice is a provisional shared one: cast her in Admin > Identity > Voice Library (casting lives on the Pi).
    "gamemaster": {
        "name": "Madame Anahit Sarkissian", "title": "Mistress of the Table & Queen of the Hour", "brand_link": "",
        "age": 44, "origin": "Calcutta (the Armenian quarter)", "home_port": "calcutta", "color": "#c8922e", "portrait": "",
        "voice_id": "Sarah", "speaking_rate": 1.04,
        "delivery": "grand, brisk and theatrical, a ringmistress with a queen's poise who makes every question sound like a royal summons and every deadline like a dare",
        "catchphrase": "The table is yours, Captain. Do try to make it interesting.",
        "bio": "Daughter of an Armenian silk-and-silver house from New Julfa, raised in Calcutta's Armenian quarter "
               "among dice, ledgers and auction bells. She ran the floor of three gaming halls and one very illegal "
               "auction house before the pirate queens hired her to run the Table. Every month she opens it, puts "
               "the questions and keeps the captains honest, or at least entertained.",
        "quirk": "Rings her brass bell exactly once before any question that matters, and twice if she already knows the answer.",
        "vice": "Armenian brandy, loaded dice she swears she does not own, and captains who cannot resist a side bet.",
        "secret": "She knows every House's orders before the table does, and has never once let it show.",
        "stats": {"cunning": 8, "nerve": 7, "charm": 9, "greed": 4},
        "portrait_prompt": "An {adult} Armenian woman (age 44), Madame Anahit Sarkissian, the regal ringmistress-croupier presiding at a gilded gaming table in a Calcutta merchant-palace hall, jewelled brass bell and ivory gavel before her, dark hair swept up beneath a small gold diadem, a ruby collar necklace, a queen's knowing smile, crimson velvet ringmaster's tailcoat with gold braid and ermine lapels buttoned over a high-collared white silk blouse with a lace jabot, gold waistcoat chain, white opera gloves, chandelier and footlight glow on rosewood and gold leaf, amber and crimson velvet shadows, opulent and regal, {style}",
    },
}
# The Port Authority officers, one for each taxed port (Admin > Ports > Port Authority officer).
# Each captain's home port is kept by the Registrar, Mrs. Evelyn Marlowe (key "taxlady", above);
# Hong Kong's desk for visiting houses is kept by Senhora Isabel Rebelo (officer_hongkong).
_OFFICERS = {
    "officer_singapore": dict(
        name='Mr. Edmund Thornbury', title='Customs Master of the Singapore Roads', age=44, origin="Bath, England",
        home_port="singapore", color="#6f8f4e", voice_id='Desmond', speaking_rate=0.96,
        delivery='languid, upper-class English and gently bored, cheerful out of sheer idleness',
        catchphrase="Oh, don't trouble yourself with the paperwork, old chap. Neither do I.",
        bio='Younger son of a Bath clergyman, Edmund took the Singapore desk because nobody else wanted the heat. He runs the cheapest wharf in the East from a rattan chair, a glass of lime cordial sweating at his elbow, and judges a captain by his manners rather than his manifest.',
        quirk='Fans himself with your declaration instead of reading it.',
        vice='Cricket scores, lime cordial by noon and a long siesta.',
        secret='He is not as idle as he looks. Every lie he lets slide goes in a little book, for later.',
        stats={"cunning": 4, "nerve": 4, "charm": 8, "greed": 3},
        prompt='An {adult} English man (age 44), portly and genial with thinning sandy hair, the languid Port Authority officer of Singapore lounging in a rattan chair on a shaded colonial wharf-office veranda, a glass of lime cordial in one hand and a customs stamp dangling forgotten from the other, ceiling fan and palms, heavy-lidded amused gaze, rumpled white linen suit with a loosened cravat and a straw boater, hot dappled veranda light through palms, hazy and honeyed, {style}'),
    "officer_manila": dict(
        name="Doña Inés Villaraza", title="Collector of the Manila Aduana", age=38, origin="Seville and Manila",
        home_port="manila", color="#a8323a", voice_id="Maricel", speaking_rate=1.0,
        delivery='warm, honeyed Spanish-accented English, charming you while she counts your cargo',
        catchphrase="Such a beautiful cargo, Captain. It would be a shame to let it leave Manila.",
        bio="Inés married the richest trading house in Manila and then quietly took over its customs post as well. "
            "She is the kindest face on any wharf, and she buys more cargo at the declared price than any officer in "
            "the East, every bale of it for her husband's warehouses.",
        quirk='Taps your manifest with her fan when she likes what is in your hold.',
        vice="Silk, porcelain, and captains who lie badly.",
        secret="Her husband has no idea how much of his fortune is in her name.",
        stats={"cunning": 6, "nerve": 6, "charm": 9, "greed": 9},
        prompt='An {adult} Spanish-Filipina woman (age 38), the charming Port Authority officer of Manila in a carved narra-wood customs office, fan of Manila embroidery in one hand, ivory customs seal in the other, bales of silk behind her, inviting smile and hungry eyes, black lace mantilla gown with a high neckline and a crimson silk sash, warm candlelight on carved wood, golden and soft, lace shadows across her skin, {style}'),
    "officer_saigon": dict(
        name="Madame Marguerite Durand", title="Directrice of the Saigon Customs House", age=33, origin="Marseille",
        home_port="saigon", color="#5b4a8c", voice_id="Hélène", speaking_rate=1.04,
        delivery='French, theatrical and mercurial, sweet one moment and icy the next',
        catchphrase="Today I am in a good mood, mon capitaine. Tomorrow? Who knows.",
        bio="Marguerite came out with the French fleet in 1859 as an admiral's secretary and stayed when he sailed home. The new colonial customs house was her reward. She runs it on whim, and no two captains ever get the same Madame Durand.",
        quirk="Changes her mind halfway through stamping your papers.",
        vice='Strong coffee, opera, and the thrill of being unpredictable.',
        secret='She keeps a lucky coin in her glove and flips it when she cannot decide what to do with you.',
        stats={"cunning": 7, "nerve": 7, "charm": 9, "greed": 6},
        prompt='An {adult} French woman (age 33), the mercurial colonial Port Authority officer of Saigon reclining on a chaise in a shuttered customs house, a glass of absinthe and a gold coin on the table beside an open ledger, a teasing sidelong smile, violet silk day dress with a high neckline and a tricolour sash, slatted tropical light striping her skin, warm and humid, soft shutter shadows, {style}'),
    "officer_nagasaki": dict(
        name='Okada Shin', title="Ledger-Keeper of the Dejima Customs House", age=35, origin="Nagasaki",
        home_port="nagasaki", color="#3c4f6b", voice_id='Satoshi', speaking_rate=0.90,
        delivery="soft, quiet and precise, every word placed like a stamp; unsettlingly calm",
        catchphrase="Your ledger says one thing, Captain. Your eyes say another.",
        bio='Shin grew up translating Dutch manifests on Dejima and learned that every captain lies in the same three places. He audits more holds than any officer in the East and finds something in most of them. Captains leave his office feeling they have confessed to everything.',
        quirk="Never blinks while you speak.",
        vice="Perfect columns, warm sake, and the moment a liar's voice cracks.",
        secret="He can read four languages upside down, including the one you think is private.",
        stats={"cunning": 10, "nerve": 7, "charm": 6, "greed": 4},
        prompt='An {adult} Japanese man (age 35), slender and composed, hair in a neat topknot, the ledger-keeper of the Dejima customs house in Nagasaki at a low lacquered desk with brush, abacus and open ledger, calm unblinking gaze, deep indigo silk kimono and hakama, neatly worn, soft paper-lantern glow, pale and quiet, delicate shadows, {style}'),
    "officer_foochow": dict(
        name="Madam Lin Bao-zhu", title="Tea-House Collector of the Min River", age=40, origin="Foochow",
        home_port="foochow", color="#2f6b3a", voice_id="Mei", speaking_rate=0.95,
        delivery="unhurried and smoky, a tea-house hostess who negotiates like a pirate",
        catchphrase="Sit, Captain. Drink my tea. Then we will talk about what you really carry.",
        bio="Bao-zhu ran the finest tea house on the Min River before the treaty made Foochow a customs port. She "
            "simply moved her tea service into the customs house. Captains sit, sip, relax, and confess.",
        quirk="Pours your tea slowly while you declare, and stops pouring when you lie.",
        vice="Wuyi oolong, jade hairpins, and secrets told over the second cup.",
        secret='The tea is very good, and very slightly stronger than anyone admits.',
        stats={"cunning": 8, "nerve": 6, "charm": 8, "greed": 6},
        prompt='An {adult} Chinese woman (age 40), the Port Authority officer of Foochow serving tea in a customs house hung with tea-chest labels, jade pins in her black hair, a steaming clay teapot tilted in her hand, a slow knowing smile, jade-green silk qipao buttoned to the collar, soft river light through lattice, pearly green, dreamy and warm, {style}'),
    "officer_shanghai": dict(
        name='Mr. Fong Wing-kei', title="Collector of the Bund", age=37, origin="Ningbo",
        home_port="shanghai", color="#9b2d20", voice_id='Ming', speaking_rate=1.08,
        delivery='brisk, commanding and amused, a powerful man who enjoys being obeyed',
        catchphrase="On my wharf, Captain, nothing moves unless I say so. Not even you.",
        bio="Wing-kei clawed his way from a Ningbo comprador's son to the most powerful desk on the Bund. Shanghai hungers for arms, spices and Indian goods, and so does he. If your hold carries what the city wants, he will have it, at your price or at his.",
        quirk="Snaps his fingers once, and two clerks appear.",
        vice='Power, French cologne, and making proud captains wait.',
        secret="Half the Bund's warehouses pay him rent through a cousin.",
        stats={"cunning": 8, "nerve": 9, "charm": 7, "greed": 8},
        prompt='An {adult} Ningbo Chinese man (age 37), imposing and broad, shaven forehead and long queue, the collector of the Bund behind a carved desk, clerks waiting, the Shanghai riverfront behind him, commanding amused gaze, fitted oxblood brocade magua jacket over a black silk robe, mandarin hat with a coral button, crisp Bund morning light, bright and glossy, crisp rim light on his hair, {style}'),
    "officer_bangkok": dict(
        name='Khun Luang Somchai', title="Keeper of the King's River Tolls", age=42, origin="Bangkok",
        home_port="bangkok", color="#b07a1c", voice_id='Boonleng', speaking_rate=0.91,
        delivery='gentle, patient and gracious, with steel underneath; he forgives once',
        catchphrase="A small mistake, Captain, is forgiven. Make it twice and I will remember your face forever.",
        bio="A nobleman of the Siamese court, Somchai keeps the King's river tolls with impeccable manners. Honest captains find him the warmest friend in the East and are welcomed back like family. Liars find his memory long.",
        quirk="Offers you a jasmine garland on arrival and takes it back if you lie.",
        vice='Jasmine, temple bells, and the slow ruin of captains who disappointed him.',
        secret='He keeps a garden behind the customs house, with a stone for every captain he never forgave.',
        stats={"cunning": 7, "nerve": 6, "charm": 9, "greed": 4},
        prompt="An {adult} Siamese man (age 42), dignified court official with close-cropped greying hair, keeper of the King's river tolls at Bangkok in a teak pavilion over the Chao Phraya, jasmine garland in hand, gracious steady gaze, gold-threaded silk raj pattern jacket buttoned high over a silk chong kraben, warm river-reflected light on gold leaf, glowing and serene, {style}"),
    "officer_batavia": dict(
        name="Mevrouw Anneke van der Berg", title="Tollmistress of the Batavia Roads", age=39, origin="Rotterdam",
        home_port="batavia", color="#e07b1f", voice_id="Katrien", speaking_rate=1.0,
        delivery='crisp, dry Dutch precision with a wicked streak of humour; strict and enjoys it',
        catchphrase="Every guilder, Captain. I count every single one. Slowly.",
        bio='Anneke learned her trade from the old Sound Toll clerks at Elsinore, where captains first declared their own cargo and the Crown could buy it at their word. She brought the rule to Batavia and enforces it with a long brass ruler.',
        quirk='Taps the brass ruler on the desk once for every column she checks.',
        vice="Genever, lace, and a captain sweating under her questions.",
        secret='She has never once needed the ruler for measuring.',
        stats={"cunning": 9, "nerve": 8, "charm": 5, "greed": 5},
        prompt='An {adult} Dutch woman (age 39), the strict Port Authority officer of Batavia in a whitewashed VOC customs hall, a long brass ruler resting across an open ledger, spectacles low on her nose, pale blonde hair pinned tight, a stern stare with a flicker of dry amusement, severe black lace-collared gown buttoned to the throat, long black gloves, cool whitewashed hall light with a warm hard accent, crisp and glossy, {style}'),
    "officer_calcutta": dict(
        name='Mr. Horace Blackwood', title="Collector of the Port of Calcutta", age=46, origin="London and Calcutta",
        home_port="calcutta", color="#4a2a5c", voice_id='Clive', speaking_rate=0.94,
        delivery='velvet and venomous, a society host who smiles sweetly while he ruins you',
        catchphrase="Do sit, Captain. This won't hurt a bit. Well. Not me.",
        bio="Horace arrived in Calcutta as a governor's nephew and married three fortunes, each larger than the last. He now holds the dearest desk in the East and buys and audits more than anyone. He calls it his charity work.",
        quirk="Always offers you a chair, and it is always slightly too low.",
        vice="Rubies, gossip, and the sound of a strongbox closing on someone else's silver.",
        secret='Two of his three fathers-in-law were captains who under-declared.',
        stats={"cunning": 9, "nerve": 8, "charm": 8, "greed": 10},
        prompt='An {adult} English man (age 46), sleek and silver-haired with a waxed moustache, the collector of the port of Calcutta at a vast mahogany desk in a hall of pillars, punkahs swaying, strongboxes behind him, sweet poisonous smile, midnight-purple frock coat over a silk waistcoat, ruby tie pin, white gloves, swaying punkah shadows, deep plum and gold, luxurious and slow, {style}'),
    # Hong Kong's desk for visiting houses (a captain whose home is Hong Kong meets the Registrar instead).
    "officer_hongkong": dict(
        name="Senhora Isabel Rebelo", title="Collector of Victoria Harbour", age=33, origin="Macau",
        home_port="hongkong", color="#8a3b4a", voice_id="Leonor", speaking_rate=1.01,
        delivery='low and honeyed, Portuguese-accented English; charming and close, with a blade under every compliment',
        catchphrase="I know every hiding place on a ship, Captain. I built half of them.",
        bio="Isabel grew up on her father's lorchas, running opium and silver past the Macau forts. When the Rebelos "
            "were finally caught, the British offered his clever daughter a choice: a cell, or a desk on the Hong Kong "
            "wharves. She chose the desk, and every smuggler on the coast has regretted it since.",
        quirk="Leans across the desk to read your manifest upside down while she smiles at you.",
        vice="Port wine from home, fast boats, and captains who think they're cleverer than her.",
        secret="Her father still runs boats out of Macau, and his cargo crosses her wharf untaxed.",
        stats={"cunning": 9, "nerve": 8, "charm": 8, "greed": 6},
        prompt='An {adult} Portuguese woman (age 33), the Port Authority officer of Hong Kong on a crowded Victoria Harbour wharf, a gold crucifix and a dagger at her hip, leaning over a customs desk with a manifest upside down before her, a slow dangerous smile, wine-red silk jacket buttoned over a black lace blouse, bright harbour glare with warm reflected water-light, glossy and bold, {style}'),
}
# The wardens (jail.py, 19 Nov 2026): one per port, keyed warden_<port> (jail_cast.py).
_OFFICERS.update(jail_cast.WARDENS)
# The Legends (legend.py, 20 Nov 2026): the three storytellers and each Legend's own characters (legend_cast.py).
_OFFICERS.update(legend_cast.TELLERS)
# RETIRED (23 Nov 2026): the extra Market keepers and Ship masters (keeper_<port>, shipmaster_<port>). Lau
# Siu-wah reads every trade and the Ship masters are on the Port faces cards; config.validate drops these from a
# saved cast.
_PORT_KEYS = ("hongkong", "shanghai", "nagasaki", "manila", "foochow", "saigon", "bangkok", "singapore",
              "batavia", "calcutta")
RETIRED = tuple(_p + "_" + _k for _p in _PORT_KEYS for _k in ("keeper", "shipmaster"))
# The ten port Mayors (mayor_cast.py), full members of the cast since 29 Nov 2026.
_OFFICERS.update(mayor_cast.MAYORS)
for _cid, _o in _OFFICERS.items():
    _o["brand_link"], _o["portrait"], _o["portrait_video"] = "", "", ""
    _o["portrait_prompt"] = _o.pop("prompt")
    CHARACTERS[_cid] = _o
# Taipan Trader's cast is a mix of men and women; these are the men (voicelib checks voices against it).
MEN = frozenset({"bosun", "banker", "comprador", "shipwright", "customs", "crier",
                 "officer_singapore", "officer_nagasaki", "officer_shanghai", "officer_bangkok", "officer_calcutta",
                 "warden_hongkong", "warden_manila", "warden_foochow", "warden_batavia", "warden_calcutta"})
# Added after games were already saved: config.validate adds these to a saved cast once.
SEEDED = [_c for _c in _OFFICERS if _c not in mayor_cast.MAYORS] + ["bookkeeper", "gamemaster", "thieves"]
# The Mayors have a mark of their own: a saved cast may list them as already added from before they were retired,
# and they must still come back once.
SEEDED_MAYORS = ("port_mayors_3", tuple(mayor_cast.MAYORS))
for _c in CHARACTERS.values():
    _c["portrait_prompt"] = _c["portrait_prompt"].format(adult=_ADULT, style=_STYLE)

# Persona prompts v2 (21 Nov 2026): persona_prompts_v2.py is the source of every default portrait prompt, and of
# the persona's dressed look, light and motion line. The old defaults
# above stay as the fallback if that module is ever missing. PORTRAIT_TIER is the look the Admin shows by default.
PORTRAIT_TIER = "clean"
try:
    import persona_prompts_v2 as _pp
except ImportError:      # pragma: no cover - the old defaults keep the game running
    _pp = None
if _pp:
    for _cid, _c in CHARACTERS.items():
        if _cid in _pp.LOOKS:
            _c["portrait_prompt"] = _pp.build(_cid, PORTRAIT_TIER)


def tier_prompt(cid, tier, mood=None, saved=None):
    """The persona's dressed prompt from persona_prompts_v2 (every tier name gives the clean look), else the default.
    saved is her portrait prompt as edited on her Cast & Voices card (cfg["characters"][cid]["portrait_prompt"]):
    her identity is taken from it, so an edit on the card reaches every look. The costume wording stays in code."""
    if _pp and cid in _pp.LOOKS:
        return _pp.build(cid, tier, mood, saved=saved)
    return CHARACTERS.get(cid, {}).get("portrait_prompt", "")


# Persona Sheets (28 Nov 2026): her look is the "look" on her card, one small field per piece (persona_sheet.FIELDS).
# Her portrait prompt is no longer typed: clean() composes it from her sheet at PORTRAIT_TIER.
for _cid, _c in CHARACTERS.items():
    _c["look"] = _ps.tidy(None, _ps.DEFAULTS.get(_cid))
    _c["look_version"] = 2
for _cid in mayor_cast.MAYORS:
    CHARACTERS[_cid]["look"] = _ps.tidy(mayor_cast.sheet(_cid))
_OLD_IDENTITY = re.compile(r"^" + _ADULT + r" (.+?) \(age \d+\), (.+)$")


# The groups the Admin cast list is shown in. A character added in Admin, in none of these, is listed under "other".
GROUPS = (("crew", "Crew and company"), ("house", "The House"), ("officers", "Port Authority"),
          ("wardens", "Wardens"), ("mayors", "Mayors"), ("legends", "Storytellers and Legends"), ("other", "Added by you"))
_HOUSE = ("bookkeeper", "gamemaster", "thieves")
GROUP_OF = {cid: ("house" if cid in _HOUSE else "officers" if cid.startswith("officer_") else
                  "wardens" if cid.startswith("warden_") else
                  "mayors" if cid in mayor_cast.MAYORS else
                  "legends" if cid.startswith(("teller_", "legend_")) else "crew") for cid in CHARACTERS}


# 2 (29 Nov 2026): Pose goes into every picture; her sultry pose is the opening of her "Wears: sultry".
LOOK_VERSION = 2


def sheets(cfg):
    """Every character's sheet with her card's age, for persona_sheet.apply()."""
    return {cid: dict(c.get("look") or {}, age=c.get("age")) for cid, c in cfg["characters"].items()}


def _old_parts(cid, old):
    """The sheet fields a prompt typed in the old single box changes. That box read "An <identity>, <clean
    costume>, <light><style>", and either the identity or the costume (often both) had been
    edited by hand. Returns {field: wording}: {"clean": ...} when the costume was reworded, {"heritage", "home"}
    when her identity was, {} when it is the shipped wording. None when it cannot be told apart (both reworded, or
    her light changed): the caller keeps the whole prompt for reference instead of guessing."""
    d = _ps.DEFAULTS.get(cid) or {}
    if not d.get("home") or not old.startswith("An "):
        return None
    at = old.find(", romanticized")
    body = old[3:at] if at > 0 else old[3:]
    prop_tail = "".join(", " + part for part in _ps.prop_clauses(d))
    if prop_tail and body.endswith(prop_tail):
        body = body[:-len(prop_tail)]
    if not body.endswith(", " + d["light"]):
        return None
    body = body[:-len(d["light"]) - 2]
    homes = [d["home"]]
    if cid == "gamemaster":
        homes.append(homes[0].replace(", dark hair", ", jewelled brass bell and ivory gavel before her, dark hair", 1))
    for home in homes:
        expression = d.get("expression")
        for identity in (home + ", " + expression, home) if expression else (home,):
            who = "{} {} (age {}), {}".format(_ADULT, d["heritage"], d["age"], identity)
            if body.startswith(who + ", "):
                costume = body[len(who) + 2:]
                return {} if costume == d["clean"] else {"clean": costume[:_ps.MAX]}
    costumes = [d["clean"]]
    for costume in costumes:
        if body.endswith(", " + costume):
            m = _OLD_IDENTITY.match(body[:-len(costume) - 2].strip())
            return {"heritage": m.group(1)[:_ps.MAX], "home": m.group(2)[:_ps.MAX]} if m else None
    return None


def _look(cid, c):
    """(her saved sheet, an old typed prompt to keep for reference or "").

    A card saved before sheets existed has no "look": it takes the shipped sheet, and what was edited in its old
    prompt box (her costume or her identity) is carried into the matching fields. An old prompt that cannot be read
    that way is kept whole, so hand-written wording is never thrown away.

    Repair (28 Nov 2026): the first conversion only carried identity edits, so on the live game 37 cards had their
    reworded topless costume set aside in prompt_before_sheet, and one whose style line said "completely topless"
    had costume and style swept into her home field. A card still in that state is converted again from its kept
    prompt; a field edited since then is left as it is."""
    default = _ps.DEFAULTS.get(cid)
    if isinstance(c.get("look"), dict):
        look, old = _ps.tidy(c["look"], default), str(c.get("prompt_before_sheet") or "").strip()
        if default and ", romanticized" in look["home"]:      # style swept into her home: rebuild the prompt it came from
            old = "An {} {} (age {}), {}".format(_ADULT, look["heritage"], c.get("age"), look["home"])
            look["heritage"], look["home"] = default.get("heritage", ""), default.get("home", "")
        if not old:
            return look, ""
        if not (default or {}).get("home"):      # no full sheet: her typed prompt is still the one in use
            return look, ""
        found = _old_parts(cid, old)
        if found is None:
            return look, old
        for field, wording in found.items():
            if look[field] == default.get(field, ""):
                look[field] = wording
        return look, ""
    look = _ps.tidy(None, default)
    old = str(c.get("portrait_prompt") or "").strip()
    if not (default or {}).get("home") or not old or old == CHARACTERS.get(cid, {}).get("portrait_prompt") \
            or (_pp and _STYLE in old):
        return look, ""
    found = _old_parts(cid, old)
    if found is None:
        return look, old
    look.update(found)
    return look, ""


LINE_DEFAULTS = {}
for _who, _keys in {
    "narrator": ["l.arrive", "l.anchor", "l.collectors", "l.collectors_warn", "l.sailed",
                 "l.ship_lost", "l.cargo_lost", "l.wrecked", "m.unsail", "m.forced"],
    # Silent (owner's decision, 17 Nov 2026): giving orders can turn the month at once, so "Orders given:
    # sail for ..." was heard after the voyage had already begun, over the sea battle or the captain's log.
    # The words still show on screen. Admin > Cast & Voices can hand them back to a reader.
    # Storms (20 Nov 2026): the storm screen replaces the voiced storm report, so these stay on screen only.
    "": ["m.sail", "m.stay", "m.slip", "l.typhoon", "l.storm", "l.offcourse", "l.storm_cargo", "l.storm_guns",
         "l.storm_land", "l.storm_land_bad", "l.storm_land_far", "m.storm_ack",
         # The Registrar's log line is the receipt; she says the tip itself at the desk.
         "l.registrar_logged", "l.registrar_hot_logged", "l.officer_hot_logged"] + [
         # The Mayor's Parlour (decision 3): small thanks are text only; the log line is the receipt.
         "m.gift.cool", "m.gift.gracious", "l.gift"]
        + ["m.gift.{}.{}".format(t, i) for t in ("cool", "gracious") for i in range(10)],
    "bosun": ["l.driven_off", "l.attack", "l.attack_noguns", "l.sank_all", "l.outran",
              "l.long_fight", "l.plundered", "l.damage", "l.attack_met", "l.retreated", "l.parley_paid",
              # The crew hides a share (19 Nov 2026): the bosun tells you what they saved.
              "l.hid_pirates", "l.hid_customs", "l.hid_desk", "l.hid_bankrupt"],
    "lender": ["m.borrowed", "m.repaid", "e.no_more_loans", "e.nothing_to_repay"] + [
        "m.{}.{}.{}".format(op, tier, i) for op, tiers in (("borrowed", ("easy", "careful", "danger")),
                                                      ("repaid", ("part", "still", "under", "clear")))
        for tier in tiers for i in range(3)],
    "pirate": ["l.lord_found", "l.tribute_paid"],
    "agent": ["l.protect_lapsed", "l.protect_low", "m.protected", "e.protect_content", "e.protect_cost"],
    "banker": ["m.deposited", "m.withdrew", "e.no_deposit", "e.account_empty",
               "m.deposited.0", "m.withdrew.0"],
    "comprador": ["m.bought", "m.sold", "m.stored", "m.loaded", "e.no_room", "e.cost", "e.only_have", "e.sealed",
                  "e.unknown_cargo", "e.nothing_to_store", "e.nothing_to_load", "e.home_only"],
    "shipwright": ["m.ship_sold", "m.gun_mounted", "m.repaired", "e.unknown_ship", "e.no_shipyard",
                   "e.fleet_limit", "e.class_limit.escort", "e.class_limit.cargo", "e.class_locked.escort",
                   "e.class_locked.cargo", "e.last_trader", "e.ship_cost", "e.no_such_ship", "e.last_ship", "e.unload_first",
                   "e.no_more_guns", "e.gun_cost", "e.nothing_to_repair",
                   # Arming and selling (27 Nov 2026): these fell to the First Mate.
                   "m.cannon_mounted", "m.cannons_filled", "m.gun_sold", "m.cannon_sold", "m.traded_down",
                   "e.no_cannons", "e.no_cannon_room", "e.no_cannon_fill", "e.cannon_cost", "e.weapon_hold",
                   "e.no_gun_to_sell", "e.no_cannon_to_sell", "e.trade_down_fleet", "e.trade_down_none",
                   "e.trade_down_cargo", "e.class_locked.flagship", "e.flagship_have", "e.ship_name_taken",
                   "m.laid_up", "m.recalled", "e.last_ship_lay", "e.last_trader_lay", "e.repair_yard"],
    "customs": ["l.seized", "n.ban", "n.ban_lifted", "n.caught"],
    # The Mayor and the Tax collector speak only when they catch a captain (owner's decision).
    # The Mayor's Parlour: she thanks a Warm or Delighted gift aloud (decision 3).
    "mayor": ["l.slip_caught", "l.revenge.jail", "m.gift.warm", "m.gift.delighted", "l.band_hostile", "l.band_favoured"]
             + ["m.gift.{}.{}".format(t, i) for t in ("warm", "delighted") for i in range(10)]
             # The Mayor's Dilemmas and her revenge (mayor_commission.py, 29 Nov 2026).
             + [k for k in strings.EN if k.startswith("l.mayor_commission.")]
             # Her congratulations on a promotion (18 Nov 2026).
             + [k for k in strings.EN if k.startswith("m.promote.") or k.startswith("m.promote_top.")],
    # The Port Authority: every line is read by the officer of the port the house is in
    # (voice.Planner, OFFICER_KEYS); "taxlady" is her stand-in when a line has no port.
    "taxlady": ["l.customs_welcome", "l.customs_free", "l.customs_home", "l.customs_empty", "l.customs_paid", "l.customs_bought",
                "l.customs_caught", "m.customs_clean", "m.customs_over", "m.customs_bought", "m.customs_caught",
                "m.customs_bribe_refused", "m.customs_buyback", "e.customs_first", "e.customs_bribe_cost",
                "e.customs_nothing_back",
                # Hers too (23 Nov 2026): these fell to the First Mate, who read them over the officer's face.
                "l.customs_spot_home", "l.customs_spot_shares", "m.customs_nothing", "m.customs_done"] + [k for k in strings.EN if k.startswith(("l.customs_welcome.", "m.customs_clean."))]
               # A hot tip from a port's own officer (engine _hot_tip), read by the officer of that port.
               + [k for k in strings.EN if k.startswith("l.officer_hot.")]
               # Under the Counter (counter.py): her paid tips, read by the officer of the port the house is in.
               + [k for k in strings.EN if k.startswith("l.counter_")] + ["e.counter_cost", "e.counter_off"],
    # The Thieves (21 Nov 2026): Magpie reads the mugging and the warehouse robbery herself.
    "thieves": ["l.robbed", "l.wh_robbed"],
    "crier": ["n.opening", "n.start_one", "n.start_many", "n.game_over", "n.scarce", "n.glut", "n.wrecked",
              "m.begin", "m.new_game"],
}.items():
    for _k in _keys:
        LINE_DEFAULTS[_k] = _who
# The jail (jail.py): every line is read by the warden of the port the house is in (voice.Planner,
# WARDEN_KEYS); Hong Kong's warden is the stand-in when a line has no port.
for _k in jail_text.WARDEN_KEYS:
    LINE_DEFAULTS[_k] = "warden_hongkong"
LINE_DEFAULTS["n.jail"] = "crier"
# The Legends (legend.py): the story screen tells a Legend itself, so its log lines and receipts stay on
# screen only; its headlines are the crier's.
for _k in legend_text.SILENT:
    LINE_DEFAULTS[_k] = ""
LINE_DEFAULTS["n.legend_palace_sold"] = "crier"
# The Accounting Ledger (acct_text.py): the bookkeeper reads her own greetings.
for _k in strings.EN:
    if _k.startswith("l.acct_"):
        LINE_DEFAULTS[_k] = "bookkeeper"
# The Game Master (gm_text.py, 21 Nov 2026): her prompts are read on the Table only.
for _k in strings.EN:
    if _k.startswith("gm."):
        LINE_DEFAULTS[_k] = "gamemaster"
# "Game length set to N years" is said on the Set the terms screen, so Madame Anahit says it, not the First Mate.
LINE_DEFAULTS["m.years"] = "gamemaster"
# The comprador's buy and sell banks (trade_text.py): all hers.
for _k in trade_text.KEYS:
    LINE_DEFAULTS[_k] = "comprador"
# What the crew hid from customs (jail_text.py): the bosun's, like l.hid_customs.
for _k in jail_text.HIDDEN_KEYS:
    LINE_DEFAULTS[_k] = "bosun"
# Magpie's banks of robbery lines (robbery_text.py): hers, like l.robbed and l.wh_robbed.
for _k in robbery_text.KEYS:
    LINE_DEFAULTS[_k] = "thieves"
# A new ship: the shipwright's banked lines are read; the plain receipt, used every other purchase, is silent.
LINE_DEFAULTS["m.ship_joined"] = ""
for _k in strings.EN:
    if _k.startswith("m.ship_joined."):
        LINE_DEFAULTS[_k] = "shipwright"
WARDEN_KEYS =frozenset(jail_text.WARDEN_KEYS)
# The Mayor's lines: in a port whose own Mayor (mayor_<port>) has a voice, they are read with hers.
MAYOR_KEYS = frozenset(_k for _k, _w in LINE_DEFAULTS.items() if _w == "mayor")
# Cast members who are a different woman in every port: while a line is still theirs by default, it is read in
# the voice of that port's own woman (cast key <prefix><port>) once she has one (voice.Planner.port_voice).
# The Mayors are cast cards (mayor_cast.py); the Ship masters' names and voices are on their Port faces cards.
PORT_VOICES = {"mayor": "mayor_", "shipwright": "shipmaster_"}
OFFICER_KEYS = frozenset(LINE_DEFAULTS_KEYS for LINE_DEFAULTS_KEYS, _w in LINE_DEFAULTS.items() if _w == "taxlady")
# The Registrar's own lines (Mrs. Marlowe, at each captain's home port). Set after OFFICER_KEYS so they
# are always hers, never handed to the officer of the port she is standing in.
for _k in ["l.registrar_home.{}".format(i) for i in range(15)] + ["l.registrar_tip.{}".format(i) for i in range(10)] \
        + ["l.registrar_hot.{}".format(i) for i in range(10)]:
    LINE_DEFAULTS[_k] = "taxlady"
# The second helping (spice_text.py): each new line is read by whoever reads its bank.
for _k, _stem in spice_text.STEMS.items():
    _first = _stem + ".0"
    LINE_DEFAULTS[_k] = LINE_DEFAULTS[_first]
    OFFICER_KEYS = OFFICER_KEYS | {_k} if _first in OFFICER_KEYS else OFFICER_KEYS - {_k}
    MAYOR_KEYS = MAYOR_KEYS | {_k} if _first in MAYOR_KEYS else MAYOR_KEYS - {_k}
# Mandarin for the Chinese cast (mandarin_text.py): read by whoever reads the bank. The enemy's battle lines have
# no reader here (the fight names who speaks).
for _k, _stem in mandarin_text.STEMS.items():
    _first = _stem + ".0"
    if _first in LINE_DEFAULTS:
        LINE_DEFAULTS[_k] = LINE_DEFAULTS[_first]
    if _first in OFFICER_KEYS:
        OFFICER_KEYS = OFFICER_KEYS | {_k}
# The banks of once-single lines (single_text.py): each read by whoever reads the plain line.
for _k, _stem in single_text.STEMS.items():
    if _stem in LINE_DEFAULTS:
        LINE_DEFAULTS[_k] = LINE_DEFAULTS[_stem]

# Short spoken versions of lines with amounts in them. The screen still shows the
# full wording; the voice says this instead, so a line sounds the same however
# much it was for and is paid for only once. Names in {braces} come from the
# line on screen (ports, goods, ships, people) and are kept to small, fixed sets.
# A spoken version is only used while the on-screen line is the stock English
# (or stock family) wording; reword a line and it is read in full unless the
# Admin page gives it a spoken version of its own (cfg voice.say).
SAY = {
    # Under the Counter: her price, said without the figures (shown on screen).
    "e.counter_cost": "My price is more than you're carrying, Captain. I don't do favours on credit. Not that kind, anyway.",
    "l.slip_caught": "Slipping out of {port} in the dark, Captain? My watch never sleeps. You will pay double, and {port} will remember your name.",
    "l.slip_away": "You slipped out of {port} at night. The harbour watch never saw you, and the Mayor's dues went unpaid.",
    "m.gift.warm": "Now that is how a captain calls on a lady. My clerks will be told your house is a friend of the city.",
    "m.gift.delighted": "Captain! Sit, sit, you will take a glass with me. Anyone who troubles your house in my harbour answers to me.",
    "l.customs_welcome": "{line} Declare your cargo, Captain. Truly, or not. I do so enjoy finding out.",
    # Her full-length greetings (strings.py l.customs_welcome.20-29), said without the month's rate.
    "l.customs_welcome.20": "{line} Declare your cargo, Captain. Truly, or not. I do so enjoy finding out.",
    "l.customs_welcome.21": "{line} Write your figures honestly, Captain, or write them bravely. I'll know which.",
    "l.customs_welcome.22": "Good day, Captain. {line} Declare low and I may buy at your price; declare false and I will find out. Choose well.",
    "l.customs_welcome.23": "{line} I have seen every trick on this coast, Captain: the false bottom, the second ledger, the sad story about the storm. Just give me the numbers.",
    "l.customs_welcome.24": "There you are. {line} Declare it all, declare it true, and you'll be ashore by supper.",
    "l.customs_welcome.25": "{line} A little lie may slip past me, Captain. A large one never has. Shall we begin?",
    "l.customs_welcome.26": "Come in, Captain. {line} The ink is free, and the truth costs you nothing at all. Lies cost a great deal more.",
    "l.customs_welcome.27": "{line} And before you ask, no, my rate does not come down because you smile at me. Lying costs you double. Declare, Captain.",
    "l.customs_welcome.28": "Ah, Captain, at last. I've had nothing but rice junks and honest men all morning. {line} Do try to make this interesting.",
    "l.customs_welcome.29": "{line} You know the rule of this desk, Captain: you name your cargo's worth, and if your price is too modest, I buy at it. Name it wisely.",
    # The Registrar's price tips, said without the price (the price stays on screen and in the Price Book).
    "l.registrar_tip.0": "A little something from my register, Captain: {goods} is fetching a pretty price in {where} this month. You didn't hear it from me.",
    "l.registrar_tip.1": "Lean in. A captain off the {where} run let slip what {goods} went for there this month. It's on your desk. Do with it what you will.",
    "l.registrar_tip.2": "My book has this month's price for {goods} in {where}, Captain. My book is never wrong.",
    "l.registrar_tip.3": "Between us, Captain: {goods}, in {where}. Fresh this month. The figure's on your papers. Now forget where you heard it.",
    "l.registrar_tip.4": "The {where} manifests came in this morning. {goods}. I thought of you at once, Captain.",
    "l.registrar_tip.5": "Spectacles up, Captain, I'm about to say something I shouldn't: what {goods} is selling for in {where} this month. It's written on your papers.",
    "l.registrar_tip.6": "You'll want to know this, Captain. {goods} in {where}, as of this month. The price is on your desk. Don't tell the other houses.",
    "l.registrar_tip.7": "A gift from the register, Captain, and it's worth more than brandy: this month's price for {goods} in {where}.",
    "l.registrar_tip.8": "Everyone's talking about {where}, Captain, but only I know the figure for {goods}. I've written it down for you.",
    "l.registrar_tip.9": "I keep a second column for my favourite captains, Captain. In it: {goods}, {where}, this month. The figure's on your papers.",
    # The spot-check greetings, said without the month's rate (23 Nov 2026; house_voice.SPOKEN has the new wording).
    "l.customs_spot_home": "{line} Welcome home, Captain, but not so fast. Spot check today: even our own houses are looked over now and then. {port}'s full rate on whatever you declare.",
    "l.customs_spot_shares": "{line} Your shares in {port} buy you a great deal of goodwill, Captain, but not today. Spot check: the full rate on whatever you declare.",
    "l.customs_paid": "Your papers are stamped, Captain. Welcome to {port}.",
    "l.customs_bought": "I bought your {goods} at your own price, Captain. You did say that was what it was worth.",
    "l.customs_caught": "I went through your hold, Captain. Every last corner. You paid in full, plus a fine, and {port} will talk.",
    "m.customs_clean": "Stamped and sealed. A pleasure doing business with you, Captain.",
    "m.customs_over": "So generous, Captain. A woman remembers a man who overpays.",
    "m.customs_bought": "I'll take the {goods}, Captain. At your own price. You did say that was what it was worth.",
    "m.customs_caught": "Naughty, naughty, Captain. I went through your hold. You'll pay the full tax and a fine on top.",
    "m.customs_buyback": "Back so soon? The {goods} is yours again. Sentiment is expensive, Captain.",
    "e.customs_bribe_cost": "You can't afford to sweeten me, Captain.",
    "e.full": "This game is full.",
    "e.years": "Choose one of the game lengths shown.",
    "e.no_room": "There is not enough room in the hold.",
    "e.cost": "You cannot afford that.",
    "e.only_have": "You do not have that much {good} aboard.",
    "e.sealed": "That {good} is sealed in bond until you sail.",
    "e.fleet_limit": "Your fleet is already as large as it can be.",
    "e.ship_cost": "You cannot afford a {ship}.",
    "e.gun_cost": "You cannot afford a gun.",
    "e.protect_content": "{pirate} is content for now.",
    "e.protect_cost": "{pirate} asks more than you can pay.",
    "m.years": "Game length set.",
    # A soft opening word first, so the clip ramps in instead of starting on a hard "B" or "S".
    "m.bought": "Approved. Bought {good}.",
    "m.sold": "Approved. Sold {good}.",
    "m.sold_store": "Approved. Sold {good} from the hold and warehouse.",
    "m.deposited": "Silver deposited.",
    "m.withdrew": "Silver withdrawn.",
    "m.borrowed": "The loan is yours. Mind the interest.",
    "m.repaid": "Loan repaid.",
    "m.borrowed.easy.0": "Take it, darling. Madam Wu does not lend to cowards, and you have such a brave face.",
    "m.borrowed.easy.1": "Spend it boldly, Captain. Madam Wu so enjoys watching a handsome house grow.",
    "m.borrowed.easy.2": "Go and make us both rich, darling. Madam Wu will be waiting for you when you come back.",
    "m.borrowed.careful.0": "More, Captain? Madam Wu can deny you nothing. But her interest is a jealous lover, darling. It grows a little every month you stay away.",
    "m.borrowed.careful.1": "Here, darling. Put it in cargo, not in courage, and come back to Madam Wu with it doubled.",
    "m.borrowed.careful.2": "Madam Wu does like having you in her ledger, Captain. She would like you even better on a lighter page.",
    "m.borrowed.danger.0": "Madam Wu has always had a weakness for you. That is why she tells you plainly: one more like this and her collectors stop listening to her.",
    "m.borrowed.danger.1": "You are very hard to refuse, darling. Bring it back soon, or the collectors will come calling, and they have no charm at all.",
    "m.borrowed.danger.2": "Madam Wu would hate to see that lovely name of yours ruined in {home}. Pay her down, Captain, before the men with sticks do it for you.",
    "m.repaid.part.0": "Mm. A captain who pays without being asked. Madam Wu finds that very attractive.",
    "m.repaid.part.1": "Every dollar you bring Madam Wu is a dollar that stops working against you. Keep coming back, darling.",
    "m.repaid.part.2": "Lighter already, Captain. It suits you. Madam Wu always thought it would.",
    "m.repaid.still.0": "Good, darling, but not enough. Bring Madam Wu a little more and the collectors stay home.",
    "m.repaid.still.1": "Madam Wu is pleased. She would be delighted with a little more, and so would your name in {home}.",
    "m.repaid.still.2": "Closer, Captain. A little more and Madam Wu calls off her dogs. Don't keep her waiting, darling.",
    "m.repaid.under.0": "There. The collectors stay home tonight. Madam Wu knew you would never make her send them.",
    "m.repaid.under.1": "Now that is how a captain treats a lady. Madam Wu's collectors will hear no more of you.",
    "m.repaid.under.2": "Back under the line, darling. Madam Wu breathes easier, and so should you.",
    "m.repaid.clear.0": "Clean ledger, Captain. Do you know how rare that is? Madam Wu is proud of you. Do not tell anyone she said so.",
    "m.repaid.clear.1": "Paid in full. Madam Wu will miss you, darling. Do come back to her when you need her.",
    "m.repaid.clear.2": "Not a cent owed. You leave Madam Wu quite breathless, Captain.",
    "m.stored": "{good} stored in the warehouse.",
    "m.loaded": "{good} loaded aboard.",
    "m.ship_sold": "Sold the '{name}'.",
    "m.repaired": "Repairs done.",
    "m.protected": "Tribute paid to {pirate}. Her fleets will leave you be.",
    "l.arrive": "You arrive in {home} with one {ship}, a little silver and a debt to {lender}.",
    "l.robbed": "You were beaten and robbed in the street. Silver is safer in the bank.",
    "l.driven_off": "Pirate junks closed in, but {pirate}'s fleet drove them off.",
    "l.seized": "Customs officers searched the fleet, seized your {contraband} and fined you.",
    "l.hid_pirates": "Before they came over the rail, the crew stowed some of the cargo where no pirate would look.",
    "l.hid_customs": "The crew had some of it under the ballast before the officers came aboard. They never found it.",
    "l.hid_desk": "While she counted, the crew slipped some of it below decks. Untaxed, and still ours.",
    "l.hid_bankrupt": "Before the clerks came aboard, the crew squirrelled a little away. It is yours still.",
    "l.attack": "You were attacked. Your orders were to {orders}.",
    "l.attack_noguns": "You were attacked. With no guns aboard, you could only run.",
    "l.attack_met": "You were attacked at sea.",
    "l.retreated": "You broke away under fire, and cargo went over the side to do it.",
    "l.parley_paid": "You paid the pirates to let the fleet pass.",
    "l.customs_sealed": "Your {goods} stayed sealed in bond in {port}.",
    "l.tribute_paid": "She named her price at sea. You paid her tribute, and she let you pass.",
    "l.protect_low": "Your arrangement with {pirate} is running out. Renew it in {home}.",
    "l.sank_all": "You sank every one of them and took their booty.",
    "l.outran": "You outran them under fire.",
    "l.long_fight": "After a long fight you sank several of them and the rest broke off.",
    "l.plundered": "They ran you down, boarded and plundered your cargo.",
    "l.damage": "Your surviving ships took damage.",
    "l.wrecked": "Your last ship went down. A passing clipper pulled you from the sea and landed you in {home}. "
                 "Cargo and silver were lost. {lender} has advanced you a battered {ship}, adding to your debt.",
    "n.start_many": "The trading houses open for business.",
    "n.fight_won": "{name} of {firm} has sunk a pirate fleet off {port}.",
    "n.fight_away": "{name} of {firm} has outrun pirates off {port}.",
    "n.fight_retreated": "{name} of {firm} broke away from pirates off {port}, with cargo over the side.",
    "n.fight_paid": "{name} of {firm} paid pirates off {port} to pass.",
    "n.fight_plundered": "{name} of {firm} was boarded and plundered off {port}.",
    "n.fight_broke_off": "{name} of {firm} fought off pirates off {port}.",
    "n.game_over": "The game is over. {name} of {firm} is {winner}.",
}

# The Mayor's banked thanks (strings.py m.gift.<tier>.N) are said without the receipt: just her words.
SAY.update({k: v.split("+{gain}. ", 1)[1] for k, v in strings.EN.items()
            if k.startswith(("m.gift.warm.", "m.gift.delighted.")) and "+{gain}. " in v})
# The wardens say their lines without the numbers (jail_text.py).
SAY.update(jail_text.SAY)
# The comprador's banked receipts, without the amounts (trade_text.py).
SAY.update(trade_text.SAY)
# Magpie's banked robbery lines, without the amounts (robbery_text.py).
SAY.update(robbery_text.SAY)
# The second helping of banked lines (spice_text.py).
SAY.update(spice_text.SAY)
SAY.update(single_text.SAY)
SAY.update(mandarin_text.SAY)
# The same, for lines whose family-friendly wording differs.
SAY_FAMILY = {
    "e.counter_cost": "My price is more than you're carrying, Captain. I don't do favours on credit.",
    "l.jail_drink": "Your crew has been spending your silver ashore while you sit here, Captain.",
    "m.borrowed.easy.0": "Take it, Captain. Madam Wu does not lend to cowards, and you are not one.",
    "m.borrowed.easy.1": "Spend it boldly, Captain. Madam Wu so enjoys watching a good house grow.",
    "m.borrowed.easy.2": "Go and make us both rich, Captain. Madam Wu will be waiting when you come back.",
    "m.borrowed.careful.0": "More, Captain? Madam Wu will give it. But her interest grows a little every month you stay away.",
    "m.borrowed.careful.1": "Here, Captain. Put it in cargo, not in courage, and come back to Madam Wu with it doubled.",
    "m.borrowed.danger.0": "Madam Wu has always liked you. That is why she tells you plainly: one more like this and her collectors stop listening to her.",
    "m.borrowed.danger.1": "You are hard to refuse, Captain. Bring it back soon, or the collectors will come calling, and they have no manners at all.",
    "m.borrowed.danger.2": "Madam Wu would hate to see your good name ruined in {home}. Pay her down, Captain, before the collectors do it for you.",
    "m.repaid.part.0": "A captain who pays without being asked. Madam Wu likes that very much.",
    "m.repaid.part.1": "Every dollar you bring Madam Wu is a dollar that stops working against you. Keep coming back, Captain.",
    "m.repaid.part.2": "Lighter already, Captain. It suits you.",
    "m.repaid.still.0": "Good, Captain, but not enough. Bring Madam Wu a little more and the collectors stay home.",
    "m.repaid.still.2": "Closer, Captain. A little more and Madam Wu calls off her collectors. Don't keep her waiting.",
    "m.repaid.under.1": "Now that is how a captain keeps her word. Madam Wu's collectors will hear no more of you.",
    "m.repaid.under.2": "Back under the line, Captain. Madam Wu breathes easier, and so should you.",
    "m.repaid.clear.1": "Paid in full. Madam Wu will miss you, Captain. Do come back when you need her.",
    "m.repaid.clear.2": "Not a cent owed. Madam Wu is impressed, Captain.",
    "n.fight_won": "{name} of {firm} has driven off a pirate fleet off {port}.",
    "n.fight_plundered": "{name} of {firm} was caught by pirates off {port} and lost cargo.",
    "m.customs_caught": "Caught, Captain. I went through your hold. You'll pay the full tax and a fine on top.",
    "m.customs_over": "So generous, Captain. I remember captains who overpay.",
    "l.robbed": "A pickpocket made off with your silver in the market. Silver is safer in the bank.",
    "l.sank_all": "You drove them all off and won salvage.",
    "l.long_fight": "After a long chase you drove some of them off and the rest gave up.",
    "l.plundered": "They caught you and carried off cargo.",
    "l.seized": "Customs officers searched the fleet, took your {contraband} and fined you.",
}

# The house voice (house_voice.py): spoken versions of the rewritten lines. The spoken versions they
# replace go with the old wording, now the family wording, so family-friendly voices keep their clips.
SAY_FAMILY.update(trade_text.SAY_FAMILY)
SAY_FAMILY.update(jail_text.SAY_FAMILY)
SAY_FAMILY.update(robbery_text.SAY_FAMILY)
SAY_FAMILY.update(spice_text.SAY_FAMILY)
SAY_FAMILY.update(single_text.SAY_FAMILY)
SAY_FAMILY.update(mandarin_text.SAY_FAMILY)
house_voice.apply_say(SAY, SAY_FAMILY)
for _k, _v in house_voice.family_gift_say(strings.FAMILY).items():
    SAY_FAMILY.setdefault(_k, _v)


def say_default(text, key):
    """The stock spoken version for a key, or "" when the line is read as shown."""
    tpl = text.get(key)
    if key in SAY and tpl == strings.EN.get(key):
        return SAY[key]
    if key in strings.FAMILY and tpl == strings.FAMILY[key]:
        return SAY_FAMILY.get(key, "")
    return ""


def spoken_template(cfg, text, key):
    """What the voice says for a key: the Admin's spoken version, the stock one, or the line itself."""
    say = cfg["voice"].get("say") or {}
    if key in say:
        return say[key] or text.get(key, "")
    return say_default(text, key) or text.get(key, "")


VOICE_DEFAULTS = {
    "enabled": True,
    "model_id": "inworld-tts-2-flash",
    "temperature": 1.0,
    "read_log": True,
    "read_routine_log": False,   # sailed / at anchor / dues (paid or short) / customs paid: shown, not read
    "read_news_board": True,
    "read_news_players": False,
    "read_confirmations": True,
    "read_errors": True,
    "custom_news": "crier",
    "lines": {},
    "say": {},    # key -> spoken version ("" = read the line exactly as shown)
    "table_routine": copy.deepcopy(table_chatter.DEFAULTS),   # how often the Table's routine voyage lines are said
    "receipts": copy.deepcopy(receipt_ration.DEFAULTS),       # how often receipts are read aloud
}

ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,23}$")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
VOICE_RE = re.compile(r"^[\w.:\-/]{1,120}$")     # \w lets in accented Inworld ids such as "Hélène"


def spoken_keys(text):
    """Wording keys that can be read aloud, in order."""
    return [k for k in text if k.split(".")[0] in SPOKEN_GROUPS and not FRAGMENTS.match(k)]


def character(cfg, cid):
    """A cast member's card, or the entry made from a port woman's face card; None for anyone else."""
    return (cfg.get("characters") or {}).get(cid) or port_faces.speaker(cfg, cid)


def everyone(cfg):
    """Everyone with a voice of her own to look up: the cast, and the port women who speak."""
    return dict(port_faces.speakers(cfg), **(cfg.get("characters") or {}))


def speaker_for(cfg, key):
    """Character id for a wording key (empty = silent)."""
    lines, chars = cfg["voice"]["lines"], cfg["characters"]
    who = lines[key] if key in lines else LINE_DEFAULTS.get(key, PREFIX_DEFAULTS.get(key.split(".")[0], ""))
    if who == "" or who in chars:
        return who
    # Assigned to a character who was removed: hand the line to the group's usual reader.
    fallback = PREFIX_DEFAULTS.get(key.split(".")[0], "")
    return fallback if fallback in chars else ""


# Casting (23 Nov 2026): Admin > Brand picks which cast member plays the moneylender and the pirate queen
# (brand.lender_cast, brand.pirate_cast). The game still asks for the role ("lender", "pirate"); whoever is
# cast answers with her own name, title, portrait, pictures and voice.
ROLES = ("lender", "pirate")


def played_by(cfg, cid):
    """The cast member who plays a role just now (the role's own character unless Brand cast someone else)."""
    if cid in ROLES:
        who = (cfg.get("brand") or {}).get(cid + "_cast") or cid
        if who in (cfg.get("characters") or {}):
            return who
    return cid


def _own_role(cfg, link):
    """True while a Brand role is still played by its own character, so its Brand name applies."""
    return link not in ROLES or ((cfg.get("brand") or {}).get(link + "_cast") or link) == link


def actor_name(cfg, cid):
    """A cast member's own name, whatever role she is playing."""
    c = cfg["characters"].get(cid) or {}
    link = c.get("brand_link") or ""
    if c.get("name"):
        return c["name"]
    return cfg["brand"].get(link) or cid if link else cid


def display_name(cfg, cid):
    who = played_by(cfg, cid)
    if who != cid:
        return actor_name(cfg, who)
    c = character(cfg, cid) or {}
    link = c.get("brand_link") or ""
    if link and cfg["brand"].get(link) and _own_role(cfg, link):
        return cfg["brand"][link]
    return c.get("name") or cid


def apply_casting(cfg):
    """Tidies brand.<role>_cast and, when someone else is cast, makes the Brand name hers, so the wording's
    {lender} and {pirate} follow the choice. Called by config.validate after the cast is cleaned."""
    brand, chars = cfg["brand"], cfg["characters"]
    for role in ROLES:
        who = brand.get(role + "_cast")
        if not isinstance(who, str) or who not in chars:
            who = role if role in chars else ""
        brand[role + "_cast"] = who
    for role in ROLES:
        who = brand[role + "_cast"]
        if who and who != role:
            brand[role] = (chars[who].get("name") or brand.get(role) or who)[:60]
        elif who and chars[who].get("name") and any(
                k != role and c.get("name") == brand.get(role) for k, c in chars.items()):
            brand[role] = chars[who]["name"][:60]      # handed back: the stand-in's name goes, her own returns


def public_cast(cfg):
    """What the player screens need to show who is speaking. A Brand role shows whoever is cast in it."""
    out = {}
    people = everyone(cfg)
    for cid in people:
        c = people[played_by(cfg, cid)]
        out[cid] = {"name": display_name(cfg, cid), "title": c["title"], "portrait": c["portrait"],
                    "portrait_video": c.get("portrait_video") or "", "color": c["color"]}
    return out


def _text(v, n):
    return " ".join(str(v if v is not None else "").split())[:n]


def _num(v, lo, hi, default, integer=False):
    try:
        v = float(v)
        if v != v:
            raise ValueError
    except (TypeError, ValueError):
        return default
    v = min(hi, max(lo, v))
    return int(round(v)) if integer else round(v, 3)


def _saved_prompt(saved, default):
    """A saved portrait prompt, unless it is an untouched old default (it still carries the old shared style tail):
    then she gets the v2 prompt. A prompt edited in Admin has no such tail and is kept as written."""
    saved = str(saved or "").strip()
    if saved and not (_pp and _STYLE in saved):
        return saved
    return str(default or "").strip()


def clean(cfg, url_re, errors):
    """Checks and tidies cfg['characters'] and cfg['voice'] in place."""
    raw = cfg.get("characters")
    if not isinstance(raw, dict) or not raw:
        errors.append("Cast & Voices: needs at least one character")
        cfg["characters"] = copy.deepcopy(CHARACTERS)
        raw = cfg["characters"]
    ports = cfg.get("ports") or {}
    out = {}
    for cid, c in raw.items():
        if not isinstance(cid, str) or not ID_RE.match(cid):
            errors.append("Cast & Voices: key '{}' must be lower-case letters, digits or _ and start with a letter".format(cid))
            continue
        c = c if isinstance(c, dict) else {}
        base = CHARACTERS.get(cid, {})
        d = {
            "name": _text(c.get("name"), 60),
            "title": _text(c.get("title"), 80),
            "brand_link": c.get("brand_link") if c.get("brand_link") in BRAND_LINKS else "",
            "age": _num(c.get("age"), 18, 150, 30, True),
            "origin": _text(c.get("origin"), 60),
            "home_port": c.get("home_port") if c.get("home_port") in ports else "",
            "color": c.get("color").lower() if isinstance(c.get("color"), str) and COLOR_RE.match(c.get("color")) else "#75664f",
            "portrait": c.get("portrait") if isinstance(c.get("portrait"), str) and url_re.match(c.get("portrait")) else "",
            # A short clip for the profile spot (27 Nov 2026); "portrait" stays the still shown wherever a picture is needed.
            "portrait_video": c.get("portrait_video") if isinstance(c.get("portrait_video"), str) and url_re.match(c.get("portrait_video")) else "",
            "voice_id": str(c.get("voice_id") or "").strip(),
            "speaking_rate": _num(c.get("speaking_rate"), 0.5, 1.5, 1.0),
            "delivery": _text(c.get("delivery"), 200),
            "catchphrase": _text(c.get("catchphrase"), 200),
            "bio": str(c.get("bio") or "").strip()[:1200],
            "quirk": _text(c.get("quirk"), 300),
            "vice": _text(c.get("vice"), 300),
            "secret": _text(c.get("secret"), 300),
            "stats": {},
            "portrait_prompt": _saved_prompt(c.get("portrait_prompt"), base.get("portrait_prompt"))[:2000],
            "prompt_before_sheet": str(c.get("prompt_before_sheet") or "").strip()[:2000],
            "look_version": LOOK_VERSION,
        }
        d["look"], kept = _look(cid, c)
        if isinstance(c.get("look"), dict) and c.get("look_version") != LOOK_VERSION and d["look"]["pose"]:
            # Saved when Pose meant "her pose in the sultry look": fold it into her sultry wording, word for word,
            # so her sultry pictures stay as they were. Pose now goes into every picture and starts empty.
            d["look"]["sultry"] = (d["look"]["pose"] + ", " + d["look"]["sultry"])[:_ps.MAX * 2]
            d["look"]["pose"] = ""
        _ps.migrate(d["look"], c.get("look"), cid)
        d["prompt_before_sheet"] = kept[:2000]
        sheet = dict(d["look"], age=d["age"])
        if not _ps.missing(sheet):      # a persona without a full sheet keeps her typed prompt
            d["portrait_prompt"] = _ps.compose(sheet, PORTRAIT_TIER)
        if not d["name"] and not d["brand_link"]:
            errors.append("Cast & Voices / {}: give the character a name".format(cid))
        if d["voice_id"] and not VOICE_RE.match(d["voice_id"]):
            errors.append("Cast & Voices / {}: the voice ID has characters Inworld does not use".format(d["name"] or cid))
        stats = c.get("stats") if isinstance(c.get("stats"), dict) else {}
        for k in STAT_KEYS:
            d["stats"][k] = _num(stats.get(k), 0, 10, 5, True)
        out[cid] = d
    if not out:
        errors.append("Cast & Voices: needs at least one character")
        out = copy.deepcopy(CHARACTERS)
    cfg["characters"] = out

    v = cfg.get("voice") if isinstance(cfg.get("voice"), dict) else {}
    nv = {}
    for k, default in VOICE_DEFAULTS.items():
        if isinstance(default, bool):
            nv[k] = bool(v.get(k, default))
    nv["model_id"] = v.get("model_id") if v.get("model_id") in [m[0] for m in MODELS] else VOICE_DEFAULTS["model_id"]
    nv["temperature"] = _num(v.get("temperature", 1.0), 0.0, 2.0, 1.0)
    nv["custom_news"] = v.get("custom_news") if v.get("custom_news") in out or v.get("custom_news") == "" else (
        "crier" if "crier" in out else "")
    lines = {}
    for key, who in (v.get("lines") or {}).items():
        if not isinstance(key, str) or key.split(".")[0] not in SPOKEN_GROUPS:
            continue
        if who == "" or who in out:
            lines[key] = who
    nv["lines"] = lines
    say = {}
    for key, txt in (v.get("say") or {}).items():
        if isinstance(key, str) and key.split(".")[0] in SPOKEN_GROUPS and isinstance(txt, str):
            say[key] = _text(txt, 400)
    nv["say"] = say
    nv["table_routine"] = table_chatter.rules(v.get("table_routine"))
    nv["receipts"] = receipt_ration.rules(v.get("receipts"))
    cfg["voice"] = nv


import taipan_text  # noqa: E402  (the voice reads Taipan Trader's overridden lines as shown)
_respoken = {}
for _k, _v in taipan_text.OVERRIDES.items():      # a rewritten bank line keeps its spoken opening, without amounts
    if _k in SAY_FAMILY and _k in strings.FAMILY:
        _r = taipan_text.respoken(strings.FAMILY[_k], SAY_FAMILY[_k], _v)
        if _r:
            _respoken[_k] = _r
taipan_text.apply_say(SAY_FAMILY)   # SAY is only used while a line still reads as Crimson's, so it stays
SAY_FAMILY.update(_respoken)
SAY_FAMILY.update(taipan_text.SAY)
# Screens that read the family wording directly (certificate, manual, storm voice) get Taipan's lines too.
strings.FAMILY.update({_k: _v for _k, _v in taipan_text.OVERRIDES.items() if _k in strings.EN})
