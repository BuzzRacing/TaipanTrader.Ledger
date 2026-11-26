"""Wording for the Robbery Story (robbery.py, web/robbery.js, 22 Nov 2026).

The story is ONE screen: Magpie (the Thieves, cast key "thieves") over the port where it happened, her line (the
existing l.robbed / l.wh_robbed, already hers in house_voice.py), a caption, and what was taken. Captions are
narration: never spoken, so they need no voice clips. A caption with innuendo has a clean twin in FAMILY.
Caption banks are chosen from a seed by the screen (rob.cap.street.N, rob.cap.house.N), so add or remove lines
freely; {port} is the port's name.
"""

EN = {
    # --- the screen ---------------------------------------------------------------------------------------
    "rob.eyebrow.street": "Robbed ashore · {port}",
    "rob.eyebrow.house": "Warehouse break-in · {port}",
    "rob.title.street": "Mugged.",
    "rob.title.house": "Burgled.",
    "rob.who": "Magpie",
    "rob.btn": "Back to the game",
    # --- what was taken ----------------------------------------------------------------------------------
    "rob.tile.silver": "Silver taken",
    "rob.silver_purse": "Silver, from your purse",
    "rob.tile.left": "Silver left in hand",
    "rob.tile.stock": "Stock taken",
    "rob.tile.units": "Units carried off",
    "rob.tile.value": "Worth, at cost",
    "rob.tile.share": "Of the stock",
    "rob.taken": "What was taken",
    "rob.tip.street": "Silver in the bank cannot be lifted from a pocket.",
    "rob.feather": "She left a peacock feather where it was.",
    # --- the captions: street ----------------------------------------------------------------------------
    "rob.cap.street.0": "A warm bump in the crush of the market, a murmured apology, a flash of teal silk. When you looked down, the weight at your hip was gone, and a peacock feather lay in its place.",
    "rob.cap.street.1": "You never felt a thing. That is the art of it. Somewhere behind you a woman is laughing softly, and counting.",
    "rob.cap.street.2": "The wharf was crowded, the lamps were low, and the Pickpocket Queen was in a mood to be generous. To herself.",
    "rob.cap.street.3": "She took the silver and left the feather. By the standards of the waterfront, it was a very polite robbery.",
    "rob.cap.street.4": "A friendly hand on your arm, a gentle tug at your coat, and a smile that promised nothing. Your purse went home with someone else.",
    # --- the captions: warehouse -------------------------------------------------------------------------
    "rob.cap.house.0": "The lock on the godown door was neat, quiet and, by morning, entirely open. A peacock feather sat on the empty crates.",
    "rob.cap.house.1": "Someone went through your warehouse in {port} with a lamp, a great deal of patience and very light fingers.",
    "rob.cap.house.2": "The watchman swears he heard nothing. He is, however, wearing a very fine new hat.",
    "rob.cap.house.3": "The night was long, the thieves were thorough, and your storehouse in {port} is a good deal roomier than it was.",
    # --- the answer to "Back to the game" ----------------------------------------------------------------
    "m.robbery_ack": "Back to business, Captain.",
}

# Clean twins for Family-friendly play (the written lines have no rude words, but these two lean on a wink).
FAMILY = {
    "rob.cap.street.2": "The wharf was crowded, the lamps were low, and the Pickpocket Queen was feeling thrifty.",
    "rob.cap.street.4": "A friendly hand on your arm, a gentle tug at your coat, and a smile that promised nothing. Your purse went home with someone else.",
}


# ---------------------------------------------------------------------------------------------------------------
# Magpie's dialogue bank (26 Nov 2026): what Kamala "Magpie" Pillai says when she robs the Captain. Each robbery
# draws the next line from the house's own shuffled deck (engine._draw), so none comes round twice until all have
# been heard. Two banks, 8 lines each:
#   l.robbed.N      the street mugging   ({lost})
#   l.wh_robbed.N   the warehouse break-in ({port}, {pct}, {goods})
# Line 0 of each is the line she has always said (house_voice.py), so its recorded clip still plays free. The old
# single keys l.robbed and l.wh_robbed stay as the fallback if a bank is ever emptied. Add lines at the end of a
# list (never in the middle). Each entry is (screen wording, spoken, family wording, family spoken):
#   * the spoken versions carry no {names}, so a line is recorded once and replayed for free;
#   * the family wording keeps her wit and drops the wink, with the same {names} as the screen wording.
# ---------------------------------------------------------------------------------------------------------------
_ROBBED = [
    ("Oh dear, Captain. You seem to have lost {lost}. Don't look so shocked; I did leave you the feather. Banks keep it safe, sweet. I keep it interesting.",
     "Oh dear, Captain. You seem to have lost something. Don't look so shocked; I did leave you the feather. Banks keep it safe, sweet. I keep it interesting.",
     "A pickpocket made off with {lost} in the market. Silver is safer in the bank.",
     "A pickpocket made off with your silver in the market. Silver is safer in the bank."),
    ("You're {lost} lighter, Captain. Remember that bump in the crowd? Long, warm, hard to forget. Mind your pockets, darling. Well, mine now.",
     "You're a good deal lighter, Captain. Remember that bump in the crowd? Long, warm, hard to forget. Mind your pockets, darling. Well, mine now.",
     "You're {lost} lighter, Captain. Remember that bump in the crowd? Mind your pockets, darling. Well, mine now.",
     "You're a good deal lighter, Captain. Remember that bump in the crowd? Mind your pockets, darling. Well, mine now."),
    ("{lost} gone from your purse, Captain, and a peacock feather where it sat. Fair exchange. I did leave you something to hold.",
     "A good deal gone from your purse, Captain, and a peacock feather where it sat. Fair exchange. I did leave you something to hold.",
     "{lost} gone from your purse, Captain, and a peacock feather where it sat. A fair exchange, I'd say.",
     "A good deal gone from your purse, Captain, and a peacock feather where it sat. A fair exchange, I'd say."),
    ("That's {lost} from your pocket to mine, Captain. You didn't feel a thing, did you? That's the art of it. Gentle hands, darling.",
     "That's a good deal from your pocket to mine, Captain. You didn't feel a thing, did you? That's the art of it. Gentle hands, darling.",
     "That's {lost} from your pocket to mine, Captain. You didn't feel a thing, did you? That's the art of it.",
     "That's a good deal from your pocket to mine, Captain. You didn't feel a thing, did you? That's the art of it."),
    ("I'm afraid it was {lost}, Captain. Silver in the bank can't be lifted from a pocket. Silver on you is simply begging to be admired.",
     "I'm afraid it was a good deal, Captain. Silver in the bank can't be lifted from a pocket. Silver on you is simply begging to be admired.",
     "I'm afraid it was {lost}, Captain. Silver in the bank can't be lifted from a pocket. Silver on you is easy pickings.",
     "I'm afraid it was a good deal, Captain. Silver in the bank can't be lifted from a pocket. Silver on you is easy pickings."),
    ("{lost}, Captain, and I never hurried. A purse like yours deserves slow, careful handling. You're welcome.",
     "A good deal of silver, Captain, and I never hurried. A purse like yours deserves slow, careful handling. You're welcome.",
     "{lost}, Captain, and I never hurried. A good pickpocket takes her time and keeps her manners. You're welcome.",
     "A good deal of silver, Captain, and I never hurried. A good pickpocket takes her time and keeps her manners. You're welcome."),
    ("Your purse is {lost} slimmer, Captain. Shall I say sorry? I could. I won't. But I could.",
     "Your purse is a good deal slimmer, Captain. Shall I say sorry? I could. I won't. But I could.",
     "Your purse is {lost} slimmer, Captain. Shall I say sorry? I could. I won't.",
     "Your purse is a good deal slimmer, Captain. Shall I say sorry? I could. I won't."),
    ("{lost} lifted, Captain, and not a hair of you disturbed. Come back to the market any time. I'm always open to a little business.",
     "A good deal lifted, Captain, and not a hair of you disturbed. Come back to the market any time. I'm always open to a little business.",
     "{lost} lifted, Captain, and not a hair of you disturbed. Come back to the market any time, and bring a smaller purse.",
     "A good deal lifted, Captain, and not a hair of you disturbed. Come back to the market any time, and bring a smaller purse."),
]
_WH_ROBBED = [
    ("Your warehouse in {port} is a little lighter, Captain: about {pct}% of the stock, {goods}. I left you the heavy bits. I'm not a monster.",
     "Your warehouse is a little lighter, Captain. I left you the heavy bits. I'm not a monster.",
     "Sneak thieves got into your warehouse in {port} and made off with about {pct}% of the stock: {goods}.",
     "Sneak thieves got into your warehouse and made off with some of the stock."),
    ("Someone's been through your godown in {port}, Captain: about {pct}% of the stock, {goods}. I do love a well-stocked place. Such a pleasure to rummage.",
     "Someone's been through your godown, Captain. I do love a well-stocked place. Such a pleasure to rummage.",
     "Someone's been through your godown in {port}, Captain: about {pct}% of the stock, {goods}. I do love a well-stocked place.",
     "Someone's been through your godown, Captain. I do love a well-stocked place."),
    ("Your {port} warehouse is about {pct}% emptier, Captain: {goods}. The lock gave way at once. They always do, with a little patience and a gentle touch.",
     "Your warehouse is a good deal emptier, Captain. The lock gave way at once. They always do, with a little patience and a gentle touch.",
     "Your {port} warehouse is about {pct}% emptier, Captain: {goods}. The lock gave way at once, with a little patience.",
     "Your warehouse is a good deal emptier, Captain. The lock gave way at once, with a little patience."),
    ("Thieves in {port}, Captain: about {pct}% of the stock gone, {goods}. Your watchman slept like a baby. I tucked him in myself.",
     "Thieves in your warehouse, Captain. Your watchman slept like a baby. I tucked him in myself.",
     "Thieves in {port}, Captain: about {pct}% of the stock gone, {goods}. Your watchman slept like a baby, bless him.",
     "Thieves in your warehouse, Captain. Your watchman slept like a baby, bless him."),
    ("You've lost about {pct}% of the stock in {port}, Captain: {goods}. I left a feather on the empty crates, darling. Think of it as my card.",
     "You've lost a good part of the stock, Captain. I left a feather on the empty crates, darling. Think of it as my card.",
     "You've lost about {pct}% of the stock in {port}, Captain: {goods}. I left a feather on the empty crates, darling. Think of it as my card.",
     "You've lost a good part of the stock, Captain. I left a feather on the empty crates, darling. Think of it as my card."),
    ("Your godown in {port} is about {pct}% lighter, Captain: {goods}. It took all night. I never rush a job I'm enjoying.",
     "Your godown is a good deal lighter, Captain. It took all night. I never rush a job I'm enjoying.",
     "Your godown in {port} is about {pct}% lighter, Captain: {goods}. It took all night. I never rush a job.",
     "Your godown is a good deal lighter, Captain. It took all night. I never rush a job."),
    ("Mind your storehouse, darling. Well, mine now: about {pct}% of the stock in {port}, {goods}. Do stock up again. I do like a full hold.",
     "Mind your storehouse, darling. Well, mine now. Do stock up again. I do like a full hold.",
     "Mind your storehouse, darling. Well, mine now: about {pct}% of the stock in {port}, {goods}. Do stock up again.",
     "Mind your storehouse, darling. Well, mine now. Do stock up again."),
    ("About {pct}% of your stock in {port} has found a new home, Captain: {goods}. Don't take it hard, darling. I only take what's left loose and unattended.",
     "Some of your stock has found a new home, Captain. Don't take it hard, darling. I only take what's left loose and unattended.",
     "About {pct}% of your stock in {port} has found a new home, Captain: {goods}. Don't take it hard, darling. I only take what's left unlocked.",
     "Some of your stock has found a new home, Captain. Don't take it hard, darling. I only take what's left unlocked."),
]

SAY, SAY_FAMILY, KEYS = {}, {}, []
for _prefix, _bank in (("l.robbed", _ROBBED), ("l.wh_robbed", _WH_ROBBED)):
    for _i, (_line, _say, _clean, _clean_say) in enumerate(_bank):
        _k = "{}.{}".format(_prefix, _i)
        EN[_k] = _line
        FAMILY[_k] = _clean
        SAY[_k] = _say
        SAY_FAMILY[_k] = _clean_say
        KEYS.append(_k)
