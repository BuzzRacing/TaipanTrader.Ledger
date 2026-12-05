"""Taipan Trader's picture sets: every kind of picture the game shows, painted clean (26 Nov 2026).

Crimson Ledger had one queue tool per batch, most of them painting an NSFW and a clean twin of a cast of women.
Taipan Trader is family-friendly only and its cast is mixed, so its batches all live here, painted from Taipan's
own wording: each person from their Cast & Voices card and persona_prompts_v2.py (dressed, with the sixteen men
painted as men), each place and scene from the clean scene lists below.

    python tools/taipan_pictures.py SET [SET ...] [options]

Sets (the .bat that runs each is in brackets):
    moods         every cast member speaking, happy, angry, sly and idle      [Queue_Persona_Moods.bat]
    wallpapers    wide 16:9 shots for the Ledger's page backdrops              [Queue_Master_Shots.bat]
    desk          the Port Authority's bored / curious / hungry / sly faces    [Queue_TaxLady_*_Pairs.bat]
    tax           the Port Authority's full-width good and bad results         [Queue_TaxLady_Result_Pictures.bat]
    weather       the Gazette crier in calm, fair, squalls and a typhoon       [Queue_Weather_Pictures.bat]
    regions       the same weathers on four seas' own shores                   [Queue_Weather_Regions.bat]
    storm         the first mate after a storm, and every ship class wrecked   [Queue_Storm_Pictures.bat]
    jail          each port's warden and jail cell                             [Queue_Jail_Pictures.bat]
    legends       the picture behind each Legend chapter, and its people       [Queue_Legend_Pictures.bat]
    certificate   the Voyage Certificate's backdrops, Mayor and speakers       [Queue_Certificate_Pictures.bat]
    battles       Admiral Li Yue, Madam Shek and Powder in battle              [Queue_Shek_Battle_Pictures.bat ...]
    fights        Madam Shek and Li Yue in the thick of a burning sea fight    [Queue_Shek_Fight_Pictures.bat ...]
    asleep        the battle commentators dozing at the mast                   [Queue_Commentators_Asleep_Pairs.bat]
    seafights     a second angle on every sea-battle moment, and the flagship  [Queue_Battle_Second_Set.bat]
    table         top-down ships, the player-mat fabric and the Table host     [Queue_Table_Pictures.bat]
    ports         each port's arrival, night and board pictures                [Queue_Port_Pictures.bat]
    portpeople    each port's market keeper, ship master, Mayor and tax lady   [Queue_Port_Persona_Fill.bat]
    promotions    the Mayor congratulating a captain, in every port            [Queue_Mayor_Promotion_Pairs.bat]
    fleet         every ship class under sail and in battle                    [Queue_Fleet_Pictures.bat]
    scenes        the background behind every game moment (storm, market...)   [Queue_Scene_Pictures.bat]
    services      the Great House, port shares and the Mayor's commissions     [Queue_Late_Game_Pictures.bat]
    ranks         a medallion badge for every rank                             [Queue_Rank_Badges.bat]
    masthead      Madame Anahit and Celeste across the Dashboard masthead      [Queue_Masthead_Pictures.bat]
    crier         the first mate crying the port's news                        [Queue_Roxana_Crier_Pictures.bat]
    shipyard      the master shipwright at work                                [Queue_Tang_Shipyard_Pictures.bat]
    finale        the Voyage Chronicle's poster, wide and tall (cast via --who) [Queue_Chronicle_Poster.bat]
    chronicle     the Chronicle's twelve places, each facing into the page     [Queue_Chronicle_Pictures.bat]
    commission    each port's Mayor asking for help (Mayor's commissions)      [Queue_New_Screen_Pictures.bat]
    rot           the First Mate with spoiled cargo (the rotten-cargo warning)  [Queue_New_Screen_Pictures.bat]
    pick          Powder pointing / thumbs up on the sea-battle pick button     [Queue_New_Screen_Pictures.bat]
    sad           the Port Authority's sad face (Pay Less, the Manual's desk)   [Queue_New_Screen_Pictures.bat]
    hungry        each warden's hungry face (the jail screens)                 [Queue_New_Screen_Pictures.bat]
    all           every set above, in that order                               [Queue_All_Pictures.bat]

Only what is missing is painted: each picture is counted against what the library already has and what is
waiting on the farm, so running a set again fills the gaps and never paints twice. Nothing is replaced or deleted.

Every prompt is checked before anything is queued, and one failure stops the whole run:
  * no adult or undressed wording (Taipan Trader is clean only), and every job is filed not-NSFW,
  * no modern wording (tools/theme_guard.py),
  * no "she" or "her" in a picture of one of the men (cast.MEN).

Options:
    --who K,K     only these cast keys (a key ending in _ takes every key that starts with it, e.g. officer_)
    --ports P,P   only these ports (ports, portpeople, promotions, jail, certificate)
    --subjects S  only these services (services: estate_0..estate_3, shares, mayor_work)
    --count N     pictures wanted of each (default: the set's own number)
    --server URL  default http://taipantrader.ledger (http://127.0.0.1:8775 for the copy on this PC)
    --dry         print every prompt, queue nothing
    --list        print what each set would paint and how many are already there, queue nothing
Run on BIGBOX: the Taipan Trader Admin trusts it without a password.
"""
import argparse
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import cast  # noqa: E402
import persona_prompts_v2 as pp  # noqa: E402
import port_faces  # noqa: E402
import theme_guard  # noqa: E402

SERVER = "http://taipantrader.ledger"
HEADERS = {"Content-Type": "application/json", "X-SeaTrader": "admin"}
SETTINGS = os.path.join(ROOT, "config", "settings.json")
LIVE = ("waiting", "running", "cancelling")

# ------------------------------------------------------------------------------------------------ the checks --
ADULT = re.compile(r"\b(nude|nudity|naked|topless|bare[- ]?(breast\w*|chest\w*|skin|shoulders?|back|legs?|thighs?)|"
                   r"breasts?|cleavage|d[ée]collet\w*|buttocks|genital\w*|erotic\w*|sensual\w*|seduct\w*|"
                   r"voluptu\w*|lingerie|boudoir|corset\w*|kink\w*|sultry|nsfw|undress\w*|swimsuit|bathing|"
                   r"pin-?up|risqu\w*|innuendo|come-hither|bedroom|naughty|strip(tease|ped to|ping off)|thigh-high|"
                   r"plunging)\b", re.I)
SHE = re.compile(r"\b(she|her|hers|herself|woman|women|lady|ladies|girl|madam|mistress|queen)\b", re.I)
PRONOUNS = {
    "man": {"they": "he", "them": "him", "their": "his", "themself": "himself", "person": "man"},
    "woman": {"they": "she", "them": "her", "their": "her", "themself": "herself", "person": "woman"},
}


def is_man(key):
    return key in cast.MEN


def fit(text, key):
    """Fill {they} {them} {their} {themself} {person} for this cast member."""
    words = PRONOUNS["man" if is_man(key) else "woman"]
    return text.format(**words)


def problems(job):
    """What is wrong with one job, or [] when it may be queued."""
    out = []
    words = sorted({m.group(0).lower() for m in ADULT.finditer(job["prompt"])})
    if words:
        out.append("adult or undressed wording: " + ", ".join(words))
    if job["kind"] == "persona" and is_man(job["subject"]):
        she = sorted({m.group(0).lower() for m in SHE.finditer(job["prompt"])})
        if she:
            out.append("a man painted with: " + ", ".join(she))
    if theme_guard.leaks(job["prompt"]):
        out.append("modern wording: " + ", ".join(theme_guard.leaks(job["prompt"])))
    if job["kind"] != "persona" and job["mark"] in ("tp-angle", "tp-flagship", "tp-wrecked"):
        one = sorted({m.group(0).lower() for m in re.finditer(r"\b(women|woman|female|ladies|no men)\b", job["prompt"], re.I)})
        if one:
            out.append("a crew of one sex only: " + ", ".join(one))
    if "{" in job["prompt"] or "}" in job["prompt"]:
        out.append("an unfilled {placeholder}")
    return out


# ----------------------------------------------------------------------------------------- the house wording --
ERA = ("romanticized cinematic historical realism, China Seas 1860, humid salt haze, weathered maritime materials, "
       "lacquer black, oxblood silk, antique brass, imperial jade")
WIDE = ", " + ERA + ", dramatic but plausible lighting, wide 16:9 composition, no text, no watermark"
EMPTY = ", nobody in the picture, no people" + WIDE
CREW = "a mixed crew of sailors"

PORTS = {
    "hongkong": ("Hong Kong", "Victoria Harbour seen from the water at dusk, the Praya's lamplit godowns along the "
                 "shore, junks and lorchas riding at anchor, the Peak rising into violet haze"),
    "shanghai": ("Shanghai", "the Bund seen from the Huangpu at first light, a long line of stone trading houses and "
                 "the customs house, river junks and tea clippers crowding the roads, banners stirring"),
    "foochow": ("Foochow", "the Pagoda Anchorage on the Min River in morning mist, tea clippers loading from "
                "sampans, the white pagoda on its island, steep green tea hills fading into cloud"),
    "nagasaki": ("Nagasaki", "Nagasaki bay at twilight, the fan-shaped island of Dejima with its Dutch warehouses, "
                 "paper lanterns along the waterfront, dark wooded hills and drifting mist"),
    "manila": ("Manila", "Manila Bay at sunset from beyond the stone walls of Intramuros, church domes and bell "
               "towers against a burning sky, galleons and outrigger bancas at anchor"),
    "saigon": ("Saigon", "the Saigon river quay in heavy golden evening light, shuttered colonial houses and tall "
               "palms along the bank, sampans and a steam packet moored in the brown water"),
    "bangkok": ("Bangkok", "the Chao Phraya at golden hour, gilded temple spires and a tall prang catching the sun, "
                "royal barges and floating houses along the banks"),
    "singapore": ("Singapore", "the Singapore roads at sunset seen from the sea, Boat Quay's curve of shophouses, "
                  "bumboats and tongkangs, the green hill and its flagstaff above the town"),
    "batavia": ("Batavia", "the old harbour of Batavia at dawn, whitewashed Dutch warehouses along the Kali Besar "
                "canal, a drawbridge, tall pinisi schooners with furled sails at the quay"),
    "calcutta": ("Calcutta", "the Hooghly at Calcutta in hazy evening light, the ghats and pillared houses of Strand "
                 "Road, East Indiamen at their moorings, the ramparts of the fort low in the distance"),
}
# Each port's own waterfront for the arrival, night and board pictures (Atomic Ledger's facility set, 25 Nov 2026).
PORT_ROLES = {
    "arrival": "Arriving at {name} in 1860, seen from the deck of a trading ship as she comes in to anchor: {view}, "
               "sails being furled, a pilot boat alongside, the whole port opening up ahead",
    "night": "{name} by night in 1860: {view}, now under a starry sky, every godown and junk lit by lanterns, "
             "lantern light shivering on black water, quiet and beautiful",
    "board": "The busy waterfront of {name} in 1860 at midday, close among the trade: porters carrying tea chests "
             "and bales along the quay, merchants haggling at stalls, scales and ledgers, carts and sampans, "
             "{view} in the distance",
}

SHIPS = [
    ("junk", "a Chinese junk with full battened sails spread"),
    ("lorcha", "a lorcha, a Portuguese hull with Chinese junk sails"),
    ("barque", "a three-masted barque under full sail"),
    ("clipper", "a slender tea clipper under towering sail"),
    ("indiaman", "a large East Indiaman merchant ship under full sail, gun ports along her sides"),
    ("gunboat", "a paddle gunboat with two side paddle wheels and a tall funnel, deck guns visible"),
    ("countryship", "a broad country ship, a heavy trading vessel with a deep hold and square sails"),
    ("flagship", "a great merchant flagship, a three-decked ship of the line turned trading-house flagship, "
                 "black-lacquered hull with an oxblood stripe and gilded stern windows"),
]
WRECKS = {
    "junk": "a Chinese junk, dismasted, her battened sails in tatters, listing hard to one side",
    "lorcha": "a lorcha, mainmast snapped, rigging trailing in the water, her deck awash",
    "barque": "a three-masted barque, foremast gone and the other two stripped of canvas, hull stove in at the bow",
    "clipper": "a tea clipper, her tall masts broken and trailing, sails shredded, heeled over on her side",
    "indiaman": "a large East Indiaman, mizzen gone, gunports burst and shipping water, listing badly",
    "gunboat": "a paddle gunboat, one paddle wheel smashed and the funnel toppled, deck guns torn from their mountings",
    "countryship": "a country ship, hatches stove in and bales of cargo floating in the sea around her, masts leaning",
    "flagship": "a great flagship, two masts down, torn pennants and shattered gun ports, sinking by the stern",
}

LEGEND_SCENES = [
    ("legend", "legend", "The deck of a trading junk at night in a dead calm, a brass ship's bell frozen mid-swing in "
     "the foreground, fog lying on still black water, one lantern burning, an eerie blue-green glow rising from the sea"),
    ("legend_palace_turtle", "legend palace", "The wet deck of a trading junk at night off the Nagasaki roads, a huge "
     "ancient sea turtle with a shell like black lacquer and gold lying tangled in a fishing net, lantern light on its "
     "shell, the lights of Nagasaki harbour and its hills across the water"),
    ("legend_palace_palace", "legend palace", "A palace beneath the sea, great halls of red coral and black lacquer with "
     "gilded dragon carvings, pearl lanterns glowing, a long banquet table laid with gold dishes, shafts of green light "
     "falling through the water above, sea turtles gliding between the pillars"),
    ("legend_palace_box", "legend palace", "A ship captain's cabin by lamp light, a small black lacquer box tied with a "
     "red silk cord sitting on the chart table and glowing faintly from within, sea charts and a brass chronometer "
     "beside it, dark sea through the stern windows"),
    ("legend_jonah_fare", "legend jonah", "A busy Indian Ocean quay at dusk in 1860, a single empty gangway of a trading "
     "ship in the foreground, a heavy leather purse and a lace shawl left on a barrel, lantern light, crates and rope, "
     "ships' masts against an orange sky"),
    ("legend_jonah_storm", "legend jonah", "A trading junk's deck in a violent storm at night, enormous black waves, "
     "lightning splitting the sky, a ship's lantern swinging wildly, rain driving sideways, a closed cabin door at the "
     "stern with a thin line of warm light under it"),
    ("legend_jonah_truth", "legend jonah", "A harbour tavern table at dawn after a storm, a string of pearls and a "
     "rosary lying on a worn wooden table beside two cups, soft light through a shuttered window, calm masts outside"),
    ("legend_bond_paper", "legend bond", "A Singapore money-lender's counting house in 1860, a long lacquered desk with "
     "a rolled bond sealed in red wax, brass scales, stacks of silver dollars and an open ledger, tall windows onto the "
     "harbour and godowns"),
    ("legend_bond_stair", "legend bond", "A steep stone stairway down into a whitewashed colonial debtors' prison in "
     "Singapore, iron-barred doors, a single shaft of light on the steps, tropical foliage pressing at a small window"),
    ("legend_bond_day", "legend bond", "A Singapore waterfront at golden hour, a freshly painted trading ship with an "
     "empty quay beside it, a laid supper table with lanterns and bowls of tea, merchants' houses in the background"),
    ("legend_hunger_famine", "legend hunger", "A Saigon quay in a famine year in 1860, an almost empty rice market with "
     "bare wooden stalls, a few bags of rice on a barrow, a long patient queue of silent baskets, grey humid light over "
     "the river"),
    ("legend_hunger_hoard", "legend hunger", "Three tall shuttered river warehouses in Saigon at night, a single thread "
     "of lantern light under the doors, a heavy padlock and chain, bags of rice glimpsed through a crack, sampans "
     "moored beneath"),
    ("legend_hunger_noodles", "legend hunger", "A Saigon harbour quay buried in a river of long noodles, an enormous "
     "collapsed iron cauldron steaming in the background, upturned carts and paper lanterns, festive bunting torn down, "
     "comic and chaotic, warm light"),
    ("legend_robe_rocks", "legend robe", "A rocky Fujian shoreline below a sea goddess temple at moonrise, a gauzy robe "
     "of shimmering sea-silk folded on a flat black rock above the surf, red temple lanterns on the cliff, mist on the "
     "water"),
    ("legend_robe_wake", "legend robe", "The open sea at dawn behind the stern of a trading junk, a luminous path of "
     "foam running to the horizon, a brass compass and a silk-wrapped chest on the deck, fair wind filling the sails"),
    ("legend_robe_silk", "legend robe", "A ship captain's cabin at night with a carved sea chest open on the floor, "
     "folds of shimmering sea-silk spilling from it and glowing faintly blue-green, moonlight through the stern "
     "windows, rolled charts"),
    ("legend_ledger_page", "legend ledger", "A fish market at dawn in 1860, a torn page covered in fine red-inked "
     "writing wrapped around a silver fish on a wet slab, baskets, hanging lanterns and gutting knives, steam rising "
     "from the stalls"),
    ("legend_ledger_pages", "legend ledger", "A lamp-lit Saigon pawnshop back room, torn pages of a crimson ledger "
     "pinned across a wall with string between them like a map, a writing desk with a red pen and a cup of tea, dust "
     "motes in the lamp light"),
    ("legend_ledger_last", "legend ledger", "A captain's cabin chart table at night, a great open crimson ledger filling "
     "the table, lit by a single brass lamp, a brazier glowing beside it, shadow of rolling sea outside the stern "
     "windows"),
]
LEGEND_TAIL = (", nobody in the picture, no people, " + ERA + ", deep sea blue and lantern gold, moody and mysterious, "
               "room left in the middle for large lettering, wide 16:9 composition, no text")

CELLS = {
    "hongkong": "Victoria Gaol in Hong Kong: whitewashed granite walls, a heavy iron-strapped door with a grille, a "
                "plank bunk with a grey blanket, a high barred window on the harbour with junk masts beyond, a tin "
                "cup and a Bible on a shelf, cold blue morning light",
    "shanghai": "the Mixed Court cells in Shanghai: a long stone corridor of iron-barred cages, straw on the "
                "flagstones, a lamp hissing, Chinese and English notices pasted on the wall",
    "nagasaki": "the Sakuramachi gaol in Nagasaki: a cell of dark wooden lattice bars on a raised tatami floor, a "
                "folded futon, a paper lantern outside the bars, a brush-written register on a low desk, quiet dusk",
    "manila": "the Bilibid in Manila: a thick-walled Spanish colonial stone cell with an arched barred window, a "
              "crucifix on the wall, a candle in an iron sconce, a rosary on a wooden stool, tropical heat haze",
    "foochow": "the yamen cells on the Min River at Foochow: a cell of thick wooden bars, straw mats, tea-chest labels "
               "pasted on the wall, a smoky oil lantern, a low clay teapot and cup by the bars, river fog at the window",
    "saigon": "the Maison Centrale in Saigon: a French colonial cell of yellow lime-washed brick, a slatted shutter "
              "throwing bars of hot light, an iron cot, a scatter of playing cards on the floor, a rusted padlock",
    "bangkok": "the King's prison in Bangkok: a teak-barred cell opening on a gilded courtyard, a woven mat, a lotus "
               "bud on a brass tray, temple roofs and spires beyond, warm golden river light",
    "singapore": "the Pearl's Hill lock-up in Singapore: a colonial cell of teak bars, a rattan cot, a pith helmet on "
                 "a peg outside, palms through the barred window, slatted tropical light",
    "batavia": "the vaulted brick cellars beneath the Batavia Stadhuis: a low arched cell behind an iron grille, damp "
               "walls, a printed list of rules nailed to the door, a lantern, a pail of water, green canal light",
    "calcutta": "the Presidency Jail in Calcutta: a high-ceilinged cell with a punkah fan, an iron bedstead made up "
                "with a neat blanket, a barred window on a dusty courtyard, warm lamplight",
}
CELL_TAIL = (", the inside of a gaol cell seen from within, empty of people, room in the left half of the frame for a "
             "figure to stand in front, " + ERA + ", moody low-key lighting, wide shot, no text, no watermark")

# What each game moment looks like behind the screen that shows it (Atomic Ledger's scene set, 25 Nov 2026).
SCENES = {
    "title": "A great China trade harbour at dusk seen from a hillside terrace, hundreds of junks, lorchas and "
             "clippers at anchor, lanterns coming on along the waterfront, a single tall clipper standing out to sea",
    "loading": "The sumptuous stern cabin of an 1860 merchant clipper, a broad polished dark teak table in the "
               "foreground, antique brass lanterns, stern windows on a cold moonlit sea, quiet dark centre",
    "storm": "A trading fleet caught in a storm on the China Seas, grey-green waves breaking over the bows, rain "
             "driving sideways, sails reefed hard, lightning on the horizon",
    "typhoon": "A full typhoon on the South China Sea, a black-green sky split by lightning, colossal seas, a lone "
               "trading ship heeled far over under bare poles, spray torn from the wave tops",
    "battle": "A sea battle on the China Seas at dusk, merchant ships and pirate junks exchanging broadsides, gun "
              "flashes and white powder smoke rolling over the water, red battened sails",
    "pirates": "Pirate junks with blood-red battened sails emerging from a sea mist at dawn, closing on a lone "
               "merchant ship, seen from her quarterdeck rail",
    "wreck": "A trading ship wrecked on a reef at grey dawn after a storm, masts broken, cargo crates and bales "
             "floating in the surf, a calm sea now, gulls overhead",
    "seizure": "A customs house quay in 1860, officials in uniform stamping and chalking seized crates and bales, a "
               "trading ship moored behind, ledgers and a brass seal on a trestle table",
    "robbery": "A dark harbour warehouse at night after a robbery, a forced strongbox lying open and empty, scattered "
               "silver dollars, a lantern knocked over, a door left swinging onto the quay",
    "victory": "A triumphant trading-house flagship entering a great harbour at sunset, flags flying from every mast, "
               "fireworks bursting over the water, junks and sampans crowding round to welcome her",
    "voyage": "A trading clipper under full sail on the open China Seas, a fair wind, blue water and white wake, "
              "distant islands on the horizon",
    "market": "A busy treaty-port market street in 1860, tea chests, silk bolts and porcelain stacked under awnings, "
              "brass scales, paper lanterns, merchants bargaining, the harbour masts beyond",
}
SCENE_ROLES = {"background": "", "event": ", the moment caught at its height"}

FLAGSHIP_MOMENTS = [
    ("sighting", 2, "from her quarterdeck the captain lowers a brass spyglass as a line of pirate junks with "
                    "blood-red sails appears on the horizon, the gun crews running to their stations"),
    ("broadside", 2, "her whole broadside erupting in flame and white smoke, the gunners bent over the bronze cannon, "
                     "the pirate junks across the water taking the shot"),
    ("enemy_hit", 2, "a pirate junk breaking apart under her guns, masts falling and red sails burning, seen from "
                     "the flagship's rail"),
    ("we_are_hit", 2, "the flagship struck by pirate shot, splinters flying from her gilded rail, smoke on her deck, "
                      "her officers bracing and shouting orders"),
    ("ship_lost", 1, "from the flagship's stern, a smaller merchant ship of her fleet sinking in flames, the captain "
                     "watching grim and furious"),
    ("boarding", 1, "pirates with cutlasses swarming over the flagship's rail from a grappled junk, her crew meeting "
                    "them amid gunsmoke"),
    ("got_away", 1, "the flagship under full sail outrunning the pirate junks into a squall at dusk, the pirates "
                    "falling far astern"),
    ("retreat", 1, "the flagship breaking off the fight, her crew heaving cargo crates over the side to lighten her, "
                   "pirate junks still firing behind"),
    ("victory", 2, "the flagship victorious at sunset amid smoking pirate wreckage, her crew cheering on the yards, "
                   "the house flag flying high"),
    ("defeat", 1, "the burning flagship going down last of all her fleet at night, her captain standing defiant on "
                  "the quarterdeck as the sea rises"),
]
SEAFIGHTS = ("seafight_pirates", "seafight_lord", "seafight_flagship")
MOMENTS = ("sighting", "broadside", "enemy_hit", "we_are_hit", "boarding", "victory", "defeat", "retreat", "got_away",
           "ship_lost")
ANGLES = ["seen from a different angle, a wider view of the same moment",
          "seen from a different angle, closer in on the action of the same moment",
          "seen from a different angle, low across the water, the same moment a few seconds later"]

SERVICES = {
    "estate_0": "an empty walled hillside plot above a treaty-port harbour at golden hour, surveyor's stakes and red "
                "silk boundary ribbons, a stone gate with a brass plaque waiting for a name, the bay full of junks "
                "and clippers below",
    "estate_1": "an elegant two-storey colonial-Chinese townhouse of grey brick and teak, green-shuttered verandas "
                "hung with red lanterns, a small walled garden with a plum tree, the harbour glimpsed at the end of "
                "the street, warm evening light",
    "estate_2": "a grand hillside mansion of a merchant house, white stucco colonnades and sweeping curved Chinese "
                "roofs of green glazed tile, a moon gate, terraced gardens with koi ponds and lanterns, carriages "
                "arriving for an evening reception, the whole harbour spread below at dusk",
    "estate_3": "a breathtaking merchant palace on the peak above the harbour, tiers of golden roofs and vermilion "
                "pillars, marble stairs lined with stone lions, fountains and a hundred red lanterns, fireworks over "
                "the bay at night",
    "shares": "the harbour board's share office, a panelled room of teak and brass, tall windows on the busy quay, a "
              "great slate board chalked with port names and share prices, share certificates with red wax seals, "
              "ledgers and stacks of silver dollars",
    "mayor_work": "the Mayor's great lacquered desk in the town hall, a sealed commission with a red ribbon, a sea "
                  "chart pinned with cargo tags, an open strongbox of silver dollars, tall windows on the harbour",
}

RANK_STYLE = ("A single ornate circular medallion badge of rank, perfectly round, centred, seen straight on, filling "
              "the whole square frame edge to edge, rendered as a luxurious hand-made jewelled object: deep jade and "
              "porcelain-blue enamel, lacquer black, antique brass and gold, ivory, China Seas 1860 trading-house "
              "heraldry with Qing and Victorian maritime motifs, chased and engraved metalwork, raised relief, "
              "bevelled rims, soft warm rim light, subtle wear and patina, photoreal macro product shot, plain dark "
              "background, no text, no letters, no numerals, no words, no people, no faces")
RANKS = {
    "debtor": "the lowest rank, a humble tarnished and dented iron disc, rust bloom on the rim, a broken chain link "
              "and an empty upturned coin purse in dull relief, cracked dark enamel, sombre and poor",
    "clerk": "a modest plain bronze disc, a crossed quill pen and brass inkpot over an open ledger in relief, a thin "
             "jade enamel ring, simple rope-twist border",
    "trader": "a bronze medallion with a polished brass rim, a small Chinese junk under one full sail over a single "
              "silver trade dollar, blue enamel sea, rope border",
    "merchant": "a silver and brass medallion, a merchant brig under sail above a balanced pair of brass scales, "
                "jade enamel ground, engraved compass points around the rim",
    "senior_merchant": "a heavier silver and gold medallion, a brass compass rose with two crossed warehouse keys, a "
                       "band of blue enamel set with four small jade studs, engraved wave pattern rim",
    "merchant_prince": "a gilded medallion with a small jewelled coronet above a tea clipper in full sail, jade enamel "
                       "sea, porcelain-blue enamel sky, a ring of tiny seed pearls, ornate filigree rim",
    "taipan": "a rich gold medallion, a coiled Chinese dragon wrapped around a closed ledger book, glossy jade enamel "
              "field, a sunburst of fine gold rays, an outer ring of gold coins",
    "tai_pan_china_seas": "a grand gold and jade medallion, a sinuous dragon over an engraved sea chart of the China "
                          "coast, an inner ring of imperial jade, small rubies at the compass points, pearl border",
    "merchant_lord": "a magnificent gold medallion, an enamel crown set with rubies above crossed anchors, a laurel "
                     "wreath of gold leaves around the rim, a jade cabochon at the centre",
    "hong_master": "the highest rank, a breathtaking heavy gold medallion, twin facing dragons clutching a flaming "
                   "pearl over a great disc of carved imperial jade, a halo of gold sunburst rays, a double ring of "
                   "pearls and rubies, the grandest of all",
}

FABRICS = [
    "deep jade silk brocade with a woven gold-thread damask pattern of coiled dragons and peonies",
    "porcelain-blue velvet table cloth with a gold bullion fringe and fine gold embroidery along the edge",
    "dark lacquer-red Chinese silk with an embroidered border of gold clouds and waves, thick tassels",
    "burnished leather inlaid with brass studs and a gold-tooled border, worn and luxurious",
]
TOPDOWN_TAIL = (", seen from directly above (a bird's-eye plan view, bow pointing straight up), the whole ship fully in "
                "frame and centred with space round it, hand-painted gouache and ink in the style of an 1860 Chinese "
                "export painting, warm cream and cinnamon sails, dark teak deck, antique brass fittings, a small jade "
                "pennant, the ship alone on a perfectly plain flat pure white background with no sea, no water, no "
                "wake, no shadow, no people visible, no text, no watermark, square composition")

# Scenes with a cast member in them: {their} and the rest are filled for that person (fit()).
STORM = [
    "clinging to the splintered mainmast rail in a lightning night, coat soaked and buttoned, a bruise on {their} "
    "cheek, the black logbook held high above the sea water, defiant",
    "slumped on a sea chest in the wrecked captain's cabin, soaked through, one forearm bandaged, a cracked brass "
    "chronometer in {their} lap, a worn, wry smile",
    "at the broken ship's helm in driving rain, hair streaming, coat torn at one sleeve, rope-burned wrists, shouting "
    "into the gale",
    "sitting on a cargo hatch bandaging an ankle over a boot, muddy and scuffed, looking up with a rueful smile, rain "
    "dripping from the hat brim",
    "knee-deep in the flooded hold by lantern light, the lantern held high, counting the loss in the black log, "
    "soaked through, a smear of tar on one cheek",
    "leaning against a smashed gun carriage, smoke and rain all around, coat scuffed, a rueful half-smile",
]
CRIER = [
    ("speaking", "standing on an upturned tea crate on a crowded Hong Kong waterfront at morning, ringing a large brass "
                 "handbell high in one hand, an unrolled news sheet in the other, caught mid-proclamation"),
    ("speaking", "on the stone steps of a colonial customs house, reading aloud from the black logbook to a gathered "
                 "crowd, one hand raised for silence, lantern light at dusk"),
    ("speaking", "in a rain-slicked night market under red paper lanterns, calling out the news through a brass "
                 "speaking trumpet, a sheaf of printed bulletins tucked under one arm"),
    ("speaking", "beside the harbour notice board nailing up a printed bulletin of market prices, turning to "
                 "announce it to the crowd, hammer still in hand, mid-sentence"),
    ("happy", "on a dockside barrel ringing the handbell with a broad delighted smile, waving a news sheet announcing a "
              "great price boom, a cheering crowd of merchants and tea porters all around"),
    ("happy", "at a busy wharf in bright morning sun reading out the arrival of a rich treasure fleet, a warm "
              "triumphant smile, gulls and tall clipper masts behind"),
    ("angry", "in a grey storm on the harbour wall, coat whipping in the wind, reading out a warning of pirates and a "
              "port seizure, one hand thrust out in warning, a stern furious glare, waves breaking behind"),
    ("angry", "on the customs house steps tearing a crumpled news sheet in half after announcing a market crash, jaw "
              "set, eyes blazing, a brass chronometer hanging from one wrist"),
    ("sly", "leaning in a lantern-lit tavern doorway, handbell lowered, whispering a juicy rumour with a "
            "conspiratorial half-smile, one finger raised to {their} lips"),
    ("sly", "winding a brass pocket chronometer on the empty quay at dawn, a folded scandal sheet peeking from {their} "
            "coat, a knowing smile as if tomorrow's news is already known"),
]
SHIPYARD = [
    ("portrait", "standing beside a half-built junk hull on the slipway of the Whampoa yard, adze resting on one "
                 "shoulder, golden afternoon light through the ribs of the hull, a proud gruff smile"),
    ("portrait", "leaning back against a stack of seasoned teak planks in the yard at dusk, arms folded, one eyebrow "
                 "raised, paper lanterns just lit along the slip"),
    ("speaking", "one hand flat on the fresh-tarred hull of a finished junk on launch day, the other arm sweeping out "
                 "to present the new ship, caught mid-sentence naming the price, bunting and firecracker smoke behind"),
    ("speaking", "knocking on the planking of an old hull hauled up for survey, head cocked to listen, mid-verdict on "
                 "what the last owner did to the hull"),
    ("speaking", "in the lantern-lit mould loft over a ship's plan chalked on the floor, a caulking mallet in one "
                 "hand, pointing down at the keel line and laying down the law"),
    ("happy", "watching a new junk slide down the slip into the Pearl River, head thrown back in a great laugh, one "
              "fist raised, spray and cheering shipwrights all around"),
    ("happy", "patting the muzzle of a freshly mounted brass cannon on a junk's deck, a broad satisfied grin, rope "
              "tackle and blocks still rigged overhead"),
    ("angry", "holding up a rotten, worm-eaten plank torn from a badly repaired hull, jaw set and eyes blazing, "
              "plainly furious at whoever botched the work, the stripped hull behind"),
    ("sly", "sitting on an upturned sampan weighing a purse of silver dollars in one palm, a sly sideways smile as if "
            "the price just went up, coils of rope and barrels of tung oil all around"),
    ("sly", "by lantern light inside the bare ribs of a hull, chisel in hand beside a small kingfisher just carved "
            "into the keel, one finger to {their} lips, a private knowing smile"),
]
BATTLE = {
    "pirate": ("li-yue-battle", [
        ("speaking", "standing at the bow of {their} black-lacquer war junk at dusk, one arm thrust forward giving the "
                     "order to fire, a row of bronze cannon flashing and belching gunsmoke behind, blood-red sails "
                     "overhead, caught mid-command"),
        ("happy", "on the stern deck at sunset watching a merchant ship strike its colours on the horizon, a cold "
                  "triumphant smile, one hand resting on the rail beside a single white peony"),
        ("angry", "drenched in a howling rainstorm mid-battle, a splintered rail and a cannonball hole torn through the "
                  "blood-red sail behind, sword gripped tight, narrowed eyes and set jaw, plainly furious"),
        ("sly", "in thick dawn fog on the poop deck, lowering a long brass spyglass after sighting a merchant fleet, a "
                "sly knowing half-smile, the faint shapes of the war junks waiting in the mist"),
        ("speaking", "leading a boarding action, one boot on the grappling-lashed gunwale between two ships, a curved "
                     "dao sword raised high, commanding the crew across, gunsmoke and torn rigging all around"),
        ("happy", "on a captured merchant deck amid split chests of silver dollars and bolts of silk, one foot up on a "
                  "treasure chest, a broad delighted victorious smile, the crew hauling plunder behind"),
        ("angry", "with {their} own war junk on fire behind, smoke and drifting embers, soot on one cheek, sword "
                  "drawn, a sharp warning gesture, furious at the loss"),
        ("sly", "in the lantern-lit stern cabin bent over a lacquered sea chart, sliding carved jade junk markers into "
                "a trap while cannon flashes light the window behind, one finger to {their} lips"),
        ("speaking", "on the smoky gun deck among the gunners ramming powder into bronze cannon, lantern light and "
                     "drifting smoke, pointing at the enemy through the gunport, caught mid-shout"),
        ("happy", "under a full moon on a calm sea after the battle, floating wreckage and broken spars around the "
                  "junk, holding a single white peony, a cold, satisfied smile, utterly calm"),
    ]),
    "agent": ("shek-battle", [
        ("speaking", "standing at the rail of a pirate junk with patched brown sails as it closes on a merchant ship, "
                     "one arm flung out pointing at the prey, caught mid-shout calling out terms across the water"),
        ("sly", "leaning on the gunwale in thick dawn fog, weighing a coin on a tiny ivory balance, a sly knowing "
                "half-smile as if the contents of your hold are already guessed, pirate junks in the mist"),
        ("sly", "in a small lantern-lit boat drawn alongside your ship to bargain, a red silk token held up between two "
                "fingers, one finger to {their} lips, a conspiratorial smile"),
        ("angry", "on the pirate deck after the price was refused, snapping the ivory balance shut, narrowed eyes and "
                  "set jaw, a sharp gesture to the gunners behind to run out the guns"),
        ("speaking", "on the smoky deck among the gunners at the swivel guns, pointing at the enemy through the "
                     "gunsmoke, mid-command, lantern light and torn rigging"),
        ("happy", "watching a cannonball tear through a merchant's sail, laughing with delight, one hand on the "
                  "rigging, smoke and splinters drifting past"),
        ("angry", "drenched in spray with a splintered rail and a smoking hole in the brown sail behind, soot on one "
                  "cheek, plainly furious that the merchant fights back"),
        ("speaking", "at the head of a boarding party on the grappling-lashed gunwale between two ships, a slim curved "
                     "dao in one hand, shouting the crew across, gunsmoke and tangled rope all around"),
        ("happy", "on a captured merchant deck amid split chests of silver dollars and bolts of silk, one foot up on a "
                  "chest, counting coins onto the ivory balance with a delighted victorious smile"),
        ("sly", "at the stern under a full moon as the battle ends, floating wreckage on a calm sea, slipping a red "
                "silk token into {their} sash, a cool satisfied half-smile, utterly unhurried"),
    ]),
    "bosun": ("powder-battle", [
        ("speaking", "on the gun deck of a merchant ship, touching a smoking slow match to a brass cannon's touch-hole "
                     "as it fires, roaring the order down the line of guns, gunsmoke rolling past"),
        ("happy", "at the rail with a fist raised, cackling with delight as a ragged rust-sailed pirate junk breaks "
                  "apart behind, flames and splinters on the water, a fierce laughing grin"),
        ("angry", "knocked against a splintered gun carriage after an enemy hit, a smashed cannon alongside, smoke and "
                  "flying splinters, soot on {their} face, bellowing, plainly furious"),
        ("sly", "crouched behind a loaded brass cannon at the gunport in grey dawn fog, one eye squinting down the "
                "barrel at a pirate junk drifting into range, a sly knowing half-smile"),
        ("speaking", "up on the ratlines in a gale with one arm hooked through the rigging, the other pointing at war "
                     "junks with blood-red sails on the horizon, shouting a warning"),
        ("happy", "sitting astride a captured pirate cannon, raising a tin mug of tea, prize chests of tea and silver "
                  "all around, a broad, triumphant, delighted grin"),
        ("angry", "on a burning, listing merchant deck, dragging a powder keg clear of the flames, smoke and embers all "
                  "around, soot-streaked, jaw set, a furious glare at the enemy"),
        ("sly", "below decks in the lantern-lit powder magazine, cradling a fused powder keg under one arm, a wicked "
                "conspiratorial smile as if about to send the enemy a present, one eyebrow raised"),
        ("speaking", "at the stern among the gunners heaving a brass cannon into position, smoke and lantern light, one "
                     "hand on the barrel, caught mid-sentence giving orders"),
        ("happy", "on a calm moonlit deck after the battle, leaning on a still-warm cannon, enemy wreckage drifting on "
                  "the water behind, a satisfied, laughing grin"),
    ]),
}
# Madam Shek in the thick of a real fight (Anthony, 26 Nov 2026): the damage is battle wear only, she stays covered.
SHEK_FIGHT_WEAR = ("{their} oxblood silk jacket scorched and battle-torn at the sleeves and hem, still buttoned to the "
                   "high collar and fully covering, the sash tattered, soot and smoke-grime on {their} face and hands")
SHEK_FIGHT = [
    ("angry", "back to the mainmast as burning rigging rains down around {them}, a slim curved dao raised in both hands "
              "to parry a cutlass blow, sparks flying from the blades, the deck ablaze behind"),
    ("speaking", "leaping across the gap between two grappled junks with a boarding rope in one hand and the dao in the "
                 "other, mouth open in a battle cry, cannon fire bursting in the smoke below"),
    ("angry", "crouched low behind a shattered gun carriage as a cannonball smashes the rail beside {them}, splinters and "
              "flame bursting outward, one arm thrown up against the blast, eyes fierce"),
    ("happy", "standing on the rail of a burning merchant ship, one foot on a fallen spar, laughing wildly with the dao "
              "held high, flames climbing the sails behind and smoke pouring into a red sky"),
    ("speaking", "dragging a wounded gunner clear of a blazing powder hatch by the collar, shouting orders over the roar "
                 "of the fire, the junk listing hard beneath them"),
    ("angry", "duelling a towering navy officer on a smoke-filled quarterdeck, lunging under his sword, the two blades "
              "locked, burning sailcloth drifting down between them"),
    ("sly", "slipping through the smoke along a burning deck with a lit fuse cupped in one hand, glancing back over one "
            "shoulder with a dangerous half-smile, a powder keg close by and flames everywhere"),
    ("speaking", "on one knee at a swivel gun as it fires, recoil jolting {their} shoulder, gunsmoke and fire filling the "
                 "frame, pointing the next target out to the crew with a shout"),
    ("angry", "swinging on a severed halyard through a curtain of fire and smoke, boots first toward an enemy deck, "
              "the dao gripped in {their} teeth, the sea glowing orange below"),
    ("happy", "on the blackened, smoking deck as the enemy ship burns and sinks behind {them}, battered and soot-streaked, "
              "dao resting on one shoulder, a fierce, exhausted, triumphant grin"),
]
LI_FIGHT_WEAR = ("{their} dark quilted silk robe scorched and battle-torn at the sleeves and hem over sculpted leather "
                 "armour, still fastened to the high collar and fully covering, the oxblood sash tattered, soot and "
                 "smoke-grime on {their} face and hands, the white peony at the collar crushed and singed")
LI_FIGHT = [
    ("speaking", "on the burning quarterdeck of {their} black-lacquer flagship, sword raised high to signal the whole "
                 "war fleet to close, a broadside erupting along the hull below, blood-red sails catching fire above"),
    ("angry", "cutting through a falling, flaming line of rigging with one sweep of the sword as it crashes to the deck, "
              "sparks showering around {them}, teeth bared"),
    ("angry", "back to back with a gunner on a smoke-choked deck, sword and pistol out, enemy boarders pressing in from "
              "both sides, flames licking up the mast behind"),
    ("speaking", "standing in the bow of a longboat cutting through burning wreckage toward an enemy frigate, one arm "
                 "flung forward, shouting the rowers on, fire reflected on the black water"),
    ("happy", "on the rail of a captured frigate as its colours burn on the staff, laughing coldly with the sword lowered, "
              "the whole sea behind full of burning hulls and smoke"),
    ("angry", "thrown against the helm by a cannonball strike, hauling the wheel hard over with both hands, the stern "
              "cabin ablaze behind, smoke pouring past, jaw set"),
    ("sly", "stepping calmly through a wall of gunsmoke onto an enemy deck as the defenders fall back, sword held low, a "
            "cold knowing half-smile, fire climbing the rigging all around"),
    ("speaking", "on one knee beside a bronze cannon as it fires, the barrel jumping in recoil, pointing out the next "
                 "target through the smoke with a shout, burning debris falling across the deck"),
    ("angry", "duelling the enemy admiral on a listing, burning deck, blades locked high above their heads, burning "
              "sailcloth drifting down between them, the sea glowing orange below"),
    ("happy", "on the blackened deck at dawn as the last enemy ship sinks in flames behind {them}, battered and "
              "soot-streaked, sword resting on one shoulder, a fierce, exhausted, triumphant smile"),
]
FIGHTS = {"agent": ("shek-fight", "shek-battle", SHEK_FIGHT_WEAR, SHEK_FIGHT),
          "pirate": ("li-yue-fight", "li-yue-battle", LI_FIGHT_WEAR, LI_FIGHT)}
ASLEEP = ("fast asleep, sitting slumped back against the ship's mainmast on the open deck at sea, eyes closed, head "
          "tipped back against the mast, arms loosely folded, dozing through a long wait, rigging and furled sails "
          "behind, soft overcast light")
TABLE_HOST = [
    (["wallpaper", "speaking"], "table-host", "at the head of the captain's gaming table, ringing a brass bell once, a "
                                              "dice-topped gavel close by, head and both hands fully in frame"),
    (["sly"], "table-sly", "leaning one gloved hand on the teak table, one eyebrow raised, poised to unveil a wager, "
                           "head and hands fully in frame"),
    (["happy"], "table-happy", "with a delighted smile, presenting a fan of sealed House orders, an auctioneer "
                               "crowning a successful captain, head and hands fully in frame"),
]
REGIONS = {
    "north": ("Yellow Sea & Japan", "a wooden jetty and stone steps in Nagasaki harbour, steep pine-covered hills "
              "crowded with grey tiled roofs behind, stone lanterns along the water's edge"),
    "china": ("South China Sea", "a granite quay on the Hong Kong waterfront, bare green peaks rising behind a row of "
              "white colonial godowns, red-brown battened junk sails, sampans packed along the quay"),
    "south": ("Straits & Java Sea", "a palm-lined landing at Singapore on the Straits, mangroves, atap-roofed stilt "
              "houses over the water, Malay prahus and spice schooners at anchor"),
    "bengal": ("Bay of Bengal", "the stone ghats on the Hooghly at Calcutta, broad steps down to a brown river, white "
               "colonnaded merchants' houses behind, country boats with square sails"),
}
REGION_WEATHER = {
    "calm": "a blazing sun in a cloudless bleached sky, dead still heat shimmering, the sea flat as hammered brass, "
            "every sail hanging limp, fanning {themself} with a broadsheet, wilting comically in the heat",
    "fair": "a brilliant sun in a deep blue sky, a hard fresh breeze, whitecaps racing over a sparkling sea, flags "
            "cracking straight out, arms flung wide to the wind, laughing out loud",
    "squalls": "a howling gale, rain flying flat across the picture in grey sheets, palms and masts bent double, "
               "leaning hard into the wind with one arm hooked round a lamp-post, shouting the forecast with delight",
    "typhoon": "a full typhoon, a black-green sky split by lightning, colossal seas bursting over the shore, gripping "
               "a mooring post and bellowing the warning, a long oilskin coat buttoned to the throat",
}
MASTHEAD = ("leaning back at ease in a great carved chair at full length across a very wide low frame, "
            "relaxed and knowing, filling the right two thirds of the picture while the left third is dark empty "
            "shadow and rigging, wide cinematic banner composition")
FRAME = {
    "left": "Wide 16:9 composition: the figure is placed in the left third of the frame and turned toward the centre, "
            "the right two thirds of the frame open and uncluttered, falling away into deep shadow. ",
    "right": "Wide 16:9 composition: the figure is placed in the right third of the frame and turned toward the "
             "centre, the left two thirds of the frame open and uncluttered, falling away into deep shadow. ",
}
CERT_TAIL = (", a deserted waterfront with every ship riding quietly at anchor, wide panoramic composition with the town "
             "and the tallest ships kept to the far left and far right edges, the whole middle of the picture a calm "
             "dark expanse of still water and deepening sky, lantern light in antique brass, " + ERA + ", rich depth "
             "and atmosphere, 16:9")
CERT_STORY = ["bosun", "pirate", "agent", "lender", "taxlady", "gamemaster"]
MOODS = ("speaking", "happy", "angry", "sly", "idle")
LEDGER_WALLS = ["bookkeeper", "banker", "lender", "shipwright", "comprador", "taxlady", "mayor", "agent", "thieves",
                "gamemaster"]


# --------------------------------------------------------------------------------------------- the server --
def call(server, path, body=None, timeout=30):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(server + "/api/admin/" + path, data=data, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


class World:
    """What the game knows: its cast cards, ports, its library and the jobs on the farm."""

    def __init__(self, server, dry):
        self.server, self.items, self.jobs, self.scene_prompts = server, [], [], {}
        try:
            self.cfg = call(server, "all", timeout=30)["config"]
            lib = call(server, "media/library", timeout=90)
            self.items, self.jobs, self.scene_prompts = lib.get("items") or [], lib.get("jobs") or [], lib.get("scene_prompts") or {}
            self.kinds, self.aspects = lib.get("kinds") or {}, lib.get("aspects") or {}
            self.online = True
        except Exception as e:
            if not dry:
                raise SystemExit("Could not reach Taipan Trader at {} ({}). Is it switched on? Nothing was queued.".format(server, e))
            print("No game at {} ({}); using this PC's settings, and counting nothing as painted.".format(server, e))
            try:
                with open(SETTINGS, encoding="utf-8") as f:
                    self.cfg = json.load(f)
            except (OSError, ValueError):
                self.cfg = {"characters": {k: dict(v) for k, v in cast.CHARACTERS.items()}}
            self.online = False
        if not self.online:
            self.kinds, self.aspects = {}, {}
            port_faces.clean(self.cfg)
        self.cast = self.cfg.get("characters") or {k: dict(v) for k, v in cast.CHARACTERS.items()}
        self.ports = [p for p in (self.cfg.get("ports") or PORTS) if p in PORTS]

    def card(self, key):
        return str((self.cast.get(key) or {}).get("portrait_prompt") or "")

    def have(self, job):
        """Pictures already filed for this job, and pictures still waiting on the farm."""
        mark = job["mark"]

        def fits(kind, subject, roles, tags):
            return kind == job["kind"] and subject == job["subject"] and mark in (tags or []) and \
                (not job["roles"] or any(r in (roles or []) for r in job["roles"]))
        done = sum(1 for i in self.items if i.get("enabled", True) and not i.get("missing") and not i.get("nsfw")
                   and fits(i.get("kind"), i.get("subject"), i.get("roles"), i.get("tags")))
        waiting = sum(max(0, (j.get("count") or 0) - (j.get("done") or 0) - (j.get("failed") or 0)) for j in self.jobs
                      if j.get("status") in LIVE and fits(j.get("kind"), j.get("subject"), j.get("roles"), j.get("tags")))
        return done, waiting


# ------------------------------------------------------------------------------------------ prompt makers --
def split(prompt):
    at = prompt.find(", romanticized")
    return (prompt[:at], prompt[at:]) if at > 0 else (prompt, "")


def person(w, key, scene=""):
    """A 3:4 picture of one cast member, dressed, doing scene."""
    scene = fit(scene, key) if scene else ""
    if key in pp.LOOKS:
        return pp.build(key, "clean", scene or None, saved=w.card(key))
    desc, tail = split(w.card(key))
    return desc + (", " + scene if scene else "") + (tail or pp._TAIL)


def wide(w, key, scene=""):
    """A wide 16:9 shot of one cast member in their own world."""
    scene = fit(scene, key) if scene else ""
    if key in pp.MASTER:
        # theme_guard reads "vault" as modern; the banker's 1860 vault hall is a strongroom.
        return pp.build_master(key, "clean", scene or None, saved=w.card(key)).replace("vault hall", "strongroom hall")
    desc, _tail = split(w.card(key))
    return desc + ", alone in a dramatic wide scene of {} own world".format(fit("{their}", key)) + \
        (", " + scene if scene else "") + pp._MASTER_TAIL


def job(label, kind, subject, roles, prompt, aspect, count, mark, tags=""):
    tags = ", ".join(t for t in [mark] + [x.strip() for x in tags.split(",")] if t)
    return {"label": label, "kind": kind, "subject": subject, "roles": list(roles), "prompt": prompt[:6000],
            "aspect": aspect, "count": count, "mark": mark, "tags": tags}


def keys(w, a, default):
    if not a.who:
        return [k for k in default if k in w.cast]
    want = [x.strip() for x in a.who.split(",") if x.strip()]
    return [k for k in w.cast if any(k == x or (x.endswith("_") and k.startswith(x)) for x in want)]


def ports(w, a):
    if not a.ports:
        return w.ports
    return [p for p in (x.strip() for x in a.ports.split(",")) if p in PORTS]


# ------------------------------------------------------------------------------------------------ the sets --
def s_moods(w, a):
    out = []
    moods = [m.strip() for m in a.moods.split(",") if m.strip()] if a.moods else MOODS
    for k in keys(w, a, list(w.cast)):
        for m in moods:
            scene = {"speaking": "caught mid-sentence, one hand raised to make a point",
                     "happy": "a broad, delighted smile, eyes bright, good news written all over {their} face",
                     "angry": "narrowed eyes, jaw set, a sharp warning gesture, plainly furious at bad news",
                     "sly": "a sly conspiratorial half-smile and a knowing wink, leaning in as if sharing a secret",
                     "idle": "a relaxed, unguarded moment, looking off to one side, lost in thought"}.get(m, m)
            out.append(job("{} {}".format(k, m), "persona", k, [m if m in MOODS else "idle"], person(w, k, scene),
                           "3:4", a.count or 1, "tp-mood-" + m))
    return out


def s_wallpapers(w, a):
    return [job(k + " wallpaper", "persona", k, ["wallpaper"], wide(w, k), "16:9", a.count or 1, "tp-wallpaper",
                "master-shot, wallpaper") for k in keys(w, a, LEDGER_WALLS)]


def s_scene_prompts(w, a, want):
    """The Port Authority and weather pictures, from the game's own prompts (tax_results.py, recipe_scenes.py)."""
    out = []
    for subject, roles in sorted(w.scene_prompts.items()):
        if a.who and subject not in keys(w, a, []):
            continue
        for role, sp in sorted(roles.items()):
            if not want(role):
                continue
            prompts = sp.get("variants") or [sp["clean"]]
            real = sp.get("role") or role
            tags = ", ".join(sp.get("tags") or (["tax-result"] if role in ("tax_good", "tax_bad") else []))
            n = a.count or (len(prompts) if sp.get("variants") else 1)
            for i in range(n):
                out.append(job("{} {} {}".format(subject, role, i + 1), "persona", subject, [real], prompts[i % len(prompts)],
                               sp.get("aspect") or "16:9", 1, "tp-{}-{}".format(role, i + 1), tags))
    if not w.online and not out:
        print("(the Port Authority and weather prompts come from the game itself; start it to see them)")
    return out


def s_desk(w, a):
    moods = [m.strip() for m in a.moods.split(",") if m.strip()] if a.moods else ["bored", "curious", "hungry", "sly"]
    return s_scene_prompts(w, a, lambda r: r.startswith("tax_entry_") and r[10:] in moods)


def s_tax(w, a):
    return s_scene_prompts(w, a, lambda r: r in ("tax_good", "tax_bad"))


def s_weather(w, a):
    return s_scene_prompts(w, a, lambda r: r.startswith("weather_"))


def s_regions(w, a):
    out = []
    for k in keys(w, a, ["crier"]):
        for reg, (sea, place) in REGIONS.items():
            for kind, text in REGION_WEATHER.items():
                out.append(job("{} {} {}".format(k, reg, kind), "persona", k, ["weather"],
                               person(w, k, "reporting the weather live from " + place + ", " + text), "3:4",
                               a.count or 1, "tp-region-{}-{}".format(reg, kind),
                               "weather, weather-{}, region-{}".format(kind, reg)))
    return out


def s_storm(w, a):
    out = [job("narrator storm {}".format(i), "persona", "narrator", ["storm"], person(w, "narrator", s), "3:4",
               a.count or 1, "tp-storm-{}".format(i), "storm") for i, s in enumerate(STORM, 1) if "narrator" in w.cast]
    for key, desc in WRECKS.items():
        out.append(job("ship wrecked " + key, "ship", key, ["wrecked"], desc[0].upper() + desc[1:] + ", " + CREW +
                       " in oilskins clinging to the wreck, grey storm sea and heavy clouds at dusk, rain and spray" + WIDE,
                       "16:9", a.count or 1, "tp-wrecked", "storm"))
    return out


def s_jail(w, a):
    out = []
    for p in ports(w, a):
        key = "warden_" + p
        if key in w.cast and (not a.who or key in keys(w, a, [])):
            out.append(job(key, "persona", key, ["portrait", "speaking"], person(w, key), "3:4", a.count or 1,
                           "tp-warden", "jail warden"))
        if p in CELLS:
            out.append(job("cell " + p, "port", p, ["jail_cell"], CELLS[p] + CELL_TAIL, "16:9", a.count or 1,
                           "tp-cell", "jail cell"))
    return out


def s_legends(w, a):
    out = [job(key, "scene", key, ["background"], desc + LEGEND_TAIL, "16:9", a.count or 2, "tp-legend", tags)
           for key, tags, desc in LEGEND_SCENES]
    for k in keys(w, a, [k for k in w.cast if k.startswith(("teller_", "legend_"))]):
        for role, scene in (("portrait", "looking straight at the viewer as the story begins, a slow knowing smile"),
                            ("speaking", "caught mid-sentence telling the tale, one hand raised"),
                            ("sly", "a sly half-smile, as if the best part of the story is still to come")):
            out.append(job("{} {}".format(k, role), "persona", k, [role], person(w, k, scene), "3:4", a.count or 1,
                           "tp-legend-" + role))
    return out


def s_certificate(w, a):
    out = []
    for p in ports(w, a):
        name, view = PORTS[p]
        out.append(job("backdrop " + p, "port", p, ["night"], "A wide painted harbour view of " + view + CERT_TAIL,
                       "16:9", a.count or 1, "tp-cert-backdrop", "certificate, wallpaper, master-shot, cert-backdrop"))
        scene = ("standing at the great window of the harbour office at dusk, seen from the knees up, the whole port "
                 "of {} and its fleet glittering far below, a sealed certificate of the voyage with a red wax seal "
                 "held in one hand, a gold chain of office, a proud warm smile".format(name))
        out.append(job("mayor " + p, "port", p, ["mayor"],
                       FRAME["left"] + port_faces.compose(face_of(w, p, "mayor"), name, scene, wide=True), "16:9",
                       a.count or 1, "tp-face-cert-left", "certificate, wallpaper, master-shot, cert-left"))
    who = keys(w, a, CERT_STORY + ["officer_" + p for p in ports(w, a)])
    for k in who:
        out.append(job(k + " certificate", "persona", k, ["wallpaper"], FRAME["right"] + wide(w, k), "16:9",
                       a.count or 1, "tp-cert-right", "certificate, wallpaper, master-shot, cert-right"))
    return out


def s_battles(w, a):
    out = []
    for k in keys(w, a, list(BATTLE)):
        if k not in BATTLE:
            continue
        tag, scenes = BATTLE[k]
        for i, (mood, scene) in enumerate(scenes, 1):
            out.append(job("{} battle {}".format(k, i), "persona", k, [mood], person(w, k, scene), "3:4",
                           a.count or 1, "tp-{}-{}".format(tag, i), "battle-scene, " + tag))
    return out


def s_fights(w, a):
    out = []
    for k in keys(w, a, list(FIGHTS)):
        if k not in FIGHTS:
            continue
        tag, battle, wear, scenes = FIGHTS[k]
        out += [job("{} fight {}".format(k, i), "persona", k, [mood],
                    person(w, k, scene + ", " + wear + ", a real sea battle raging all around, fire and gunsmoke, "
                           "dramatic action pose"), "3:4", a.count or 1, "tp-{}-{}".format(tag, i),
                    "battle-scene, {}, {}".format(battle, tag))
                for i, (mood, scene) in enumerate(scenes, 1)]
    return out


def s_asleep(w, a):
    return [job(k + " asleep", "persona", k, ["idle"], person(w, k, ASLEEP), "3:4", a.count or 1, "tp-asleep", "asleep")
            for k in keys(w, a, ["bosun", "pirate", "agent"])]


def s_seafights(w, a):
    out = []
    have = [i for i in w.items if i.get("kind") == "scene" and i.get("subject") in SEAFIGHTS and i.get("prompt")
            and i.get("enabled", True) and not i.get("missing") and not i.get("nsfw")]
    for subject in SEAFIGHTS[:2]:
        for moment in MOMENTS:
            src = [i for i in have if i["subject"] == subject and moment in (i.get("roles") or [])]
            if not src:
                continue
            prompt = mixed(src[0]["prompt"])
            at = prompt.find(", romanticized")
            at = at if at > 0 else len(prompt)
            out.append(job("{} {} angle".format(subject, moment), "scene", subject, [moment],
                           prompt[:at] + ", " + ANGLES[MOMENTS.index(moment) % 3] + prompt[at:], "16:9",
                           a.count or 1, "tp-angle"))
    ship = dict(SHIPS)["flagship"]
    for moment, n, scene in FLAGSHIP_MOMENTS:
        out.append(job("seafight_flagship " + moment, "scene", "seafight_flagship", [moment],
                       ship[0].upper() + ship[1:] + ", " + scene + ", dramatic cinematic sea battle" + WIDE, "16:9",
                       a.count or n, "tp-flagship"))
    return out


# Crimson Ledger's sea battles were crewed by women only; Taipan Trader's crews are mixed.
MIXED = [(r", every [a-z, ]*in the picture is a woman", ""), (r", all-female crews of fierce sea-women[^,]*", ""),
         (r", women only", ""), (r", every face a woman's face", ""), (r"crewed by women", "with a mixed crew"),
         (r"a gun crew of young women[^,]*", "a gun crew"), (r"\ba woman lookout", "a lookout"),
         (r"\bsea-women\b", "sailors"), (r"\ball-female\b ?", ""), (r"\bwomen (?=\w)", ""), (r", no men\b", "")]


def mixed(prompt):
    for pat, rep in MIXED:
        prompt = re.sub(pat, rep, prompt)
    return re.sub(r"  +", " ", prompt)


def s_table(w, a):
    out = [job("topdown " + k, "ship", k, ["topdown"], "A painted top-down view of " + d + TOPDOWN_TAIL, "1:1",
               a.count or 2, "tp-topdown", "topdown, table") for k, d in SHIPS]
    out += [job("fabric {}".format(i), "scene", "table_cloth", ["background"], "A close view of " + f +
                ", a luxurious 1860 trading-house table covering filling the whole frame edge to edge, seen from "
                "directly above in warm lamplight, rich folds and soft sheen, nothing on it, no objects, no people, no "
                "text, no watermark, wide 16:9 composition", "16:9", a.count or 1, "tp-fabric-{}".format(i), "table cloth")
            for i, f in enumerate(FABRICS, 1)]
    if "gamemaster" in w.cast:
        out += [job("gamemaster " + mark, "persona", "gamemaster", roles, person(w, "gamemaster", scene), "3:4",
                    a.count or 1, "tp-" + mark, "table-story") for roles, mark, scene in TABLE_HOST]
    return out


def s_ports(w, a):
    out = []
    for p in ports(w, a):
        name, view = PORTS[p]
        for role, text in PORT_ROLES.items():
            out.append(job("{} {}".format(p, role), "port", p, [role],
                           text.format(name=name, view=view) + (WIDE if role == "board" else EMPTY), "16:9",
                           a.count or 1, "tp-port-" + role))
    return out


# What the port's own people (port_faces.py) are doing: "" is the scene written on their card.
PORT_PEOPLE = {"keeper": "", "shipmaster": "", "mayor": "", "taxlady": ""}


def face_of(w, port, role):
    face = ((w.cfg.get("port_faces") or {}).get(port) or {}).get(role) or {}
    if "name" not in face:
        raise SystemExit("The game at {} has no port profiles yet. Run Deploy_To_Pi.bat first, then run this again. "
                         "Nothing was queued.".format(w.server))
    return face


def s_portpeople(w, a, roles=None):
    out = []
    for p in ports(w, a):
        name = PORTS[p][0]
        for role, action in (roles or PORT_PEOPLE).items():
            face = face_of(w, p, "mayor" if role.startswith("mayor_") else role)
            out.append(job("{} {} ({})".format(p, role, face["name"]), "port", p, [role],
                           port_faces.compose(face, name, action), "3:4", a.count or 1, "tp-face-" + role,
                           "port-people, " + port_faces.TAG))
    return out


def s_promotions(w, a):
    return s_portpeople(w, a, {"mayor_congrats": "congratulating a captain on a hard-won promotion, both hands open in "
                                                 "welcome beside a sealed letter of commission"})


def s_fleet(w, a):
    out = []
    for k, d in SHIPS:
        out.append(job(k + " sailing", "ship", k, ["sailing"], d[0].upper() + d[1:] + ", under way across open blue "
                       "sea, sails bellied by a strong wind, spray at the bow, seen three-quarters from the bow" + WIDE,
                       "16:9", a.count or 1, "tp-sailing"))
        out.append(job(k + " battle", "ship", k, ["battle"], d[0].upper() + d[1:] + ", in battle, firing in sheets of "
                       "flame and white gunsmoke at pirate junks, dusk sky lit orange" + WIDE, "16:9", a.count or 1,
                       "tp-battle"))
        if k == "flagship":
            out.append(job(k + " card", "ship", k, ["card"], d[0].upper() + d[1:] + ", moored in a treaty-port harbour "
                           "at golden hour, the whole ship shown side-on, sails furled, smaller junks dwarfed around her, "
                           + ERA + ", no text, no watermark, 3:2", "3:2", a.count or 1, "tp-card"))
    return out


def s_scenes(w, a):
    return [job("{} {}".format(s, role), "scene", s, [role], text + extra + WIDE, "16:9", a.count or 1, "tp-scene-" + role)
            for s, text in SCENES.items() for role, extra in SCENE_ROLES.items()]


def s_services(w, a):
    return [job(s, "service", s, ["background"], text[0].upper() + text[1:] + EMPTY, "16:9", a.count or 2, "tp-service")
            for s, text in SERVICES.items() if not a.subjects or s in a.subjects.split(",")]


def s_ranks(w, a):
    return [job(r, "rank", r, ["badge"], RANK_STYLE + ", " + text, "1:1", a.count or 2, "tp-badge")
            for r, text in RANKS.items()]


def s_masthead(w, a):
    return [job(k + " masthead", "persona", k, ["wallpaper"], wide(w, k, MASTHEAD), "16:9", a.count or 2,
                "tp-masthead", "masthead, reclining") for k in keys(w, a, ["gamemaster", "bookkeeper"])]


def s_crier(w, a):
    return [job("narrator crier {}".format(i), "persona", "narrator", [mood], person(w, "narrator", "acting as the "
                "port's town crier, " + scene), "3:4", a.count or 1, "tp-crier-{}".format(i), "town-crier")
            for i, (mood, scene) in enumerate(CRIER, 1) if "narrator" in w.cast]


def s_shipyard(w, a):
    return [job("shipwright yard {}".format(i), "persona", "shipwright", [mood], person(w, "shipwright", scene), "3:4",
                a.count or 1, "tp-yard-{}".format(i), "shipyard") for i, (mood, scene) in enumerate(SHIPYARD, 1)
            if "shipwright" in w.cast]


# ---------------------------------------------------- the Crimson Ledger merge of 29 Nov 2026: the new screens --
# The Voyage Chronicle's poster (group_shot.py): the game writes the prompt from the cast and paints each one from
# their own picture, so only the cast is sent. Wide for screens, tall for phones.
FINALE_CAST = ["narrator", "bosun", "comprador", "banker"]
FINALE_SHAPES = {"finale": "30:17", "finale_tall": "13:28"}

# The Chronicle's twelve places (web/chronicle.js SLOTS and SIDES): who stands there, their tag, the side of the
# page, and the moment. Each looks into the page, reading, on the last evening of the voyage.
CHRONICLE = {
    "breath": ("narrator", "chronicle-breath", "left", "seated at the great cabin's chart table closing {their} crimson "
               "logbook, quill resting on the last page, a ship at anchor beyond the stern windows"),
    "race": ("bookmaker", "chronicle-race", "right", "standing beside {their} tall odds board with the chalk still in "
             "{their} fingers and the last line written, a wax-sealed betting slip in the other hand"),
    "golden": ("comprador", "chronicle-golden", "left", "holding one bright silver dollar up to the lamp above an open "
               "ledger, the last chest of silk beside {them} in the quiet godown"),
    "night": ("lender", "chronicle-night", "right", "beside a rain-streaked window after the storm, a brass lamp at "
              "{their} shoulder and a worn sea chart spread under {their} hand"),
    "guns": ("bosun", "chronicle-guns", "left", "sitting on a cooling deck cannon on a quiet deck, the slow match burnt "
             "low, a powder-stained sea chart across {their} knee"),
    "crown": ("customs", "chronicle-crown", "right", "seated on a sealed crate in an emptying customs shed, pressing a "
              "red wax seal onto the last manifest"),
    "beat_start": ("lender", "chronicle-beat-purse", "right", "at {their} rosewood desk weighing a small first purse of "
                   "silver in {their} palm beside an open ledger"),
    "beat_debt_free": ("banker", "chronicle-beat-debt", "right", "at the brass teller's grille pressing a red wax seal "
                       "onto a paid account"),
    "beat_night": ("narrator", "chronicle-beat-night", "right", "alone in the great cabin by a single swinging lamp, "
                   "writing a black entry in the crimson logbook, rain on the stern windows"),
    "beat_sale": ("comprador", "chronicle-beat-sale", "right", "sliding the last bead across {their} abacus beside an "
                  "open ledger while the sold chests go out into the dusk"),
    "beat_peak": ("bookmaker", "chronicle-beat-crest", "right", "leaning on a balcony rail above the harbour with a cup "
                  "of tea, a sea chart under {their} elbow and the whole fleet glittering below"),
    "beat_end": ("taxlady", "chronicle-beat-home", "right", "holding the harbour-office door open onto a foggy lamplit "
                 "quay, the register under {their} arm, watching a ship come home"),
}
CHRONICLE_VIBE = ("the last evening of a long voyage, one low amber lamp against the dusk, a palette of deep oxblood, "
                  "aged brass and lacquer black, soft glowing painterly finish like a fond memory, tall composition, "
                  "the face in the upper third, the background soft and shadowed towards both side edges")
OUTWARD = re.compile(r"\b(camera|viewer|gaze|eye contact|look|looking|glance|glancing|wink|you)\b", re.I)

# The First Mate's rotten-cargo warning (web/player.js rotPicture): Roxana dealing with a spoiled lot, by cargo.
ROT = {
    "general": "holding a mouldy, split sack at arm's length on the deck, nose wrinkled in disgust, flies over a "
               "stack of spoiled crates behind {them}",
    "rice": "tipping a sack of black, weevil-ridden rice over the ship's rail into the sea, grimacing",
    "tea": "lifting the lid of a damp tea chest and recoiling from the grey mould inside, one hand over {their} nose",
    "spices": "emptying a sodden, rotten bale of spices over the side into a grey sea, scowling at it",
}

# Powder's pick on the sea-battle buttons (web/battle.js pickPicture): wide, the figure on the right, the left plain
# and dark because the button fades it into its own colour.
PICK = {
    "pick_point": "pointing straight ahead with one arm outstretched, fierce grin, ready to give the order",
    "pick_thumbs": "giving a big thumbs up with one hand, a broad delighted grin",
}
PICK_FRAME = ("wide 3:2 composition, the figure in the right third of the frame from the waist up, the whole left half "
              "of the picture plain dark smoky shadow with nothing in it")

# Faces the new screens ask for by tag. Port Authority officers "sad" (Pay Less at the desk, and the Manual's desk
# lesson); wardens "hungry", which stands where "happy" used to (no jailer is happy).
SAD = "crestfallen and disappointed, mouth turned down, shoulders slumped over the desk, the stamp left lying"
HUNGRY = "a keen, hungry look, leaning forward with narrowed eyes as if a fine or a bribe is in the air"


def s_finale(w, a):
    import group_shot          # the game's own prompt, so --dry shows what the farm will be sent
    cast_keys = [x.strip() for x in a.who.split(",") if x.strip()] if a.who else FINALE_CAST
    out = []
    for subject, aspect in FINALE_SHAPES.items():
        try:
            prompt = group_shot.prompt(w.cfg, cast_keys, True, tall=subject == group_shot.TALL)
        except group_shot.CastError as e:
            raise SystemExit("The Chronicle poster: {} Nothing was queued.".format(e))
        j = job("Chronicle poster " + ("tall" if subject == "finale_tall" else "wide"), "scene", subject, ["event"],
                prompt, aspect, a.count or 2, "tp-finale", "chronicle, chronicle-finale")
        j["send"] = {"cast": cast_keys, "prompt": "", "require_clean": True}
        out.append(j)
    return out


def s_chronicle(w, a):
    out = []
    for place, (key, tag, side, scene) in CHRONICLE.items():
        if key not in w.cast or (a.who and key not in keys(w, a, [key])):
            continue
        desc, tail = split(person(w, key))
        desc = ", ".join(c for c in desc.split(", ") if "(age " in c or not OUTWARD.search(c))
        tail = ", ".join(c for c in tail.split(", ") if not OUTWARD.search(c))
        to = "right" if side == "left" else "left"
        facing = ("placed a little {} of centre and turned in three-quarter profile to face the {} side of the picture, "
                  "eyes lowered towards the {}, quietly reading a page just beyond the {} edge of the frame"
                  ).format(side, to, to, to)
        out.append(job("Chronicle " + place + " (" + key + ")", "persona", key, ["portrait"],
                       ", ".join([desc, facing, fit(scene, key), CHRONICLE_VIBE]) + tail, "3:4", a.count or 2,
                       "tp-chronicle-" + place, "chronicle, voyage-end, " + tag))
    return out


def s_commission(w, a):
    return s_portpeople(w, a, {"mayor_ask": "earnestly asking a captain for help across a lacquered desk, both hands "
                                            "resting on a sealed commission with a red ribbon"})


def s_rot(w, a):
    if "narrator" not in w.cast:
        return []
    return [job("rotten " + good, "persona", "narrator", ["rot"], person(w, "narrator", scene), "3:4", a.count or 2,
                "tp-rot-" + good, "rot, rot-" + good) for good, scene in ROT.items()]


def s_pick(w, a):
    if "bosun" not in w.cast:
        return []
    out = []
    for role, pose in PICK.items():
        desc, tail = split(person(w, "bosun", pose))
        out.append(job("Powder " + role, "persona", "bosun", [role], desc + ", " + PICK_FRAME +
                       tail.replace("3:4 portrait", "3:2 wide frame"), "3:2", a.count or 3, "tp-" + role, "pick"))
    return out


def s_sad(w, a):
    default = [k for k in w.cast if k.startswith("officer_")] + ["taxlady"]
    return [job(k + " sad", "persona", k, ["idle"], person(w, k, SAD), "3:4", a.count or 2, "tp-sad", "sad")
            for k in keys(w, a, default)]


def s_hungry(w, a):
    return [job(k + " hungry", "persona", k, ["idle"], person(w, k, HUNGRY), "3:4", a.count or 2, "tp-hungry", "hungry")
            for k in keys(w, a, [k for k in w.cast if k.startswith("warden_")])]


SETS = {"moods": s_moods, "wallpapers": s_wallpapers, "desk": s_desk, "tax": s_tax, "weather": s_weather,
        "regions": s_regions, "storm": s_storm, "jail": s_jail, "legends": s_legends, "certificate": s_certificate,
        "battles": s_battles, "fights": s_fights, "asleep": s_asleep, "seafights": s_seafights, "table": s_table, "ports": s_ports,
        "portpeople": s_portpeople, "promotions": s_promotions, "fleet": s_fleet, "scenes": s_scenes,
        "services": s_services, "ranks": s_ranks, "masthead": s_masthead, "crier": s_crier, "shipyard": s_shipyard,
        "finale": s_finale, "chronicle": s_chronicle, "commission": s_commission, "rot": s_rot, "pick": s_pick,
        "sad": s_sad, "hungry": s_hungry}


# ------------------------------------------------------------------------------------------------- the run --
def main():
    ap = argparse.ArgumentParser(description="Paint Taipan Trader's picture sets, clean, only what is missing.")
    ap.add_argument("sets", nargs="+", help="set names (see the top of this file), or all")
    ap.add_argument("--who", default="")
    ap.add_argument("--ports", default="")
    ap.add_argument("--moods", default="")
    ap.add_argument("--subjects", default="")
    ap.add_argument("--count", type=int, default=0)
    ap.add_argument("--server", default=SERVER)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    a.count = max(0, min(20, a.count))
    names = list(SETS) if "all" in a.sets else a.sets
    bad = [n for n in names if n not in SETS]
    if bad:
        print("Unknown set:", ", ".join(bad), "\nSets:", ", ".join(SETS), "or all")
        return 1
    w = World(a.server.rstrip("/"), a.dry or a.list)

    plan = []                                           # (set, job, how many to paint)
    for n in names:
        for j in SETS[n](w, a):
            done, waiting = w.have(j)
            plan.append((n, j, max(0, j["count"] - done - waiting), done, waiting))

    wrong = [(n, j, p) for n, j, _s, _d, _wt in plan for p in [problems(j)] if p]
    for n, j, p in wrong:
        print("NOT CLEAN [{}] {}: {}".format(n, j["label"], "; ".join(p)))
    if wrong:
        print("\nNothing was queued. Fix the wording above (or that Cast card) and run this again.")
        return 1
    # An older game drops a picture use it does not know and refuses a shape it does not know, so a picture would be
    # filed where no screen looks for it. Deploy_To_Pi.bat brings the game up to date first.
    old = sorted({"{} '{}'".format(j["kind"], r) for _n, j, s, _d, _w in plan if s and w.kinds.get(j["kind"])
                  for r in j["roles"] if r not in {x[0] for x in w.kinds[j["kind"]].get("roles") or []}}
                 | {"shape " + j["aspect"] for _n, j, s, _d, _w in plan if s and w.aspects and j["aspect"] not in w.aspects})
    if old and not (a.list or a.dry):
        print("The game at {} does not know: {}.".format(w.server, ", ".join(old)))
        print("It is older than this folder. Run Deploy_To_Pi.bat first, then run this again. Nothing was queued.")
        return 1
    short = sum(s for _n, _j, s, _d, _w in plan)
    print("Checks passed: {} prompt(s) clean, dressed, in period, the men painted as men.".format(len(plan)))

    if a.list or a.dry:
        for n, j, s, done, waiting in plan:
            print("{:12} {:44} have {:2} waiting {:2} to paint {}".format(n, j["label"][:44], done, waiting, s))
            if a.dry and s:
                print("    [{} {} {} | {}]\n    {}".format(j["kind"], j["subject"], "/".join(j["roles"]), j["tags"], j["prompt"]))
        print("\n{} picture(s) to paint{}.".format(short, " (nothing was queued)" if a.dry or a.list else ""))
        return 0

    if not short:
        print("Everything in {} is already painted or waiting on the farm. Nothing to queue.".format(", ".join(names)))
        return 0
    ok = queued = 0
    for n, j, s, _d, _w in plan:
        if not s:
            continue
        body = {k: j[k] for k in ("kind", "subject", "roles", "prompt", "aspect", "tags")}
        body.update(count=min(8, s), nsfw="no")          # the farm takes at most 8 in one job
        body.update(j.get("send") or {})                  # the Chronicle poster sends its cast; the game writes it
        try:
            res = call(w.server, "media/generate", body)
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        s = body["count"]
        print("{:12} {:44} x{}  {}".format(n, j["label"][:44], s, "queued" if res.get("ok") else "FAILED: " + str(res.get("error"))))
        ok += bool(res.get("ok"))
        queued += s if res.get("ok") else 0
    jobs = sum(1 for _n, _j, s, _d, _w in plan if s)
    print("\n{} of {} picture(s) queued ({} of {} jobs). Watch them arrive in Admin > Media Library (jobs).".format(
        queued, short, ok, jobs))
    print("Closing this window is safe: the farm keeps painting, and running this again only fills what is still missing.")
    return 0 if ok == jobs else 1


if __name__ == "__main__":
    sys.exit(main())
