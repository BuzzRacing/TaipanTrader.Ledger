"""Taipan Trader wording: laid over everything else by strings.resolve, last.

Taipan Trader's cast is a mix of men and women, so lines about "the officer" or "the warden" (a different person
in every port) no longer say "she", and lines by or about the men say "he". A few family lines that still leaned
on innuendo are made plain here too. Edit a line here, or in Admin > Language & Text, which wins over this file.
"""

OVERRIDES = {
    # The bosun, Patrick "Powder" O'Rourke.
    "battle.tell.bargain.2": "Powder winks at you and plants himself between them and the hatches.",
    "battle.tell.calm.1": "Powder is humming as he sights along a barrel.",
    "battle.tell.calm.2": "\"Easy work,\" says Powder, wiping soot from his cheek.",
    "battle.tell.grim.0": "Powder has gone quiet. He is tying a rag round his head with both hands.",
    "battle.tell.grim.2": "Powder shakes his head and looks at the horizon behind you.",
    "battle.tell.worried.0": "Powder counts their sails twice and chews his lip.",

    # The Port Authority desk: each port's officer, man or woman.
    "customs.bribe": "Slip the officer a sweetener ({cost})",
    "customs.bribe_note": "Halves the officer's appetite for checking. An honest officer refuses it, checks harder "
                          "and your standing suffers.",
    "customs.bribe_refused": "The officer refused your sweetener and checked harder.",
    "customs.bribe_taken": "The officer pocketed your sweetener of {cost}.",
    "customs.hid_tip": "Your crew slipped these below decks before the count: kept aboard, untaxed",
    "customs.hot_head": "A hot tip",
    "customs.low_warn": "At this price the officer may simply buy it: {price} for cargo worth {value}.",
    "customs.low_warn_odds": "If the officer buys at your price, you hand over {value} of {good} for {price}. The low "
                             "price saves {saved} in tax; the chance of a buy: {odds}%.",
    "customs.low_warn_silver": "If the officer buys at your price, you hand over {value} of {good} for {price}. The "
                               "low price saves {saved} in tax.",
    "customs.odds_buy": "Buys it",
    "customs.odds_hidden": "Read the officer's face, Captain.",
    "customs.odds_title": "The odds",
    "customs.out.empty": "Taxed (the strongbox was empty)",
    "customs.pay_sub.correct": "Pay the officer's figure. Tax {tax}. No buying, no search.",
    "customs.pay_sub.less": "Pay under the officer's figure. Tax under {tax}.",
    "customs.pay_sub.more": "Pay {over}% over the officer's figure. Tax {tax}. No buying, no search, and your standing "
                            "rises.",
    "customs.pay_warn.less": "If the officer buys at your price, you hand over your cargo for less than it's worth.",
    "customs.pay_warn.nothing": "If the officer buys at your price, you hand over your cargo for nothing.",
    "customs.rate_base": "the usual rate",
    "customs.pad_tip": "Against a stranger with no shares. Good standing and shares in the port make the officer pad "
                       "less; poor standing makes the officer pad more.",
    "customs.share": "{pct}% of the officer's figure",
    "customs.she_paid": "Paid to you",
    "customs.tell_bored.0": "The officer barely looks up from the ledger. Honest captains are a bore.",
    "customs.tell_bored.1": "A stretch, and a pen run down your manifest without much interest.",
    "customs.tell_bored.2": "A yawn stifled behind the hand. The officer's eyes drift to the next ship.",
    "customs.tell_curious.0": "The officer taps a pen on the desk and looks at you a little longer.",
    "customs.tell_curious.1": "The officer leans across the desk. \"Is that all you are carrying, Captain?\"",
    "customs.tell_curious.2": "One eyebrow rises. A page is turned back, slowly.",
    "customs.tell_hungry.0": "The officer is eyeing your {good} very closely.",
    "customs.tell_hungry.1": "The ledger closes, very slowly, with a smile. That smile is never good news.",
    "customs.tell_hungry.2": "\"Open the hold, Captain,\" says the officer. \"I want to see everything.\"",
    "customs.tell_over.0": "A warm smile. Generous captains are the officer's favourite kind.",
    "customs.tell_over.1": "A hand rests on your manifest. \"Such an honest captain.\"",
    "customs.tip_head": "From the register",
    "customs.verdict": "The ruling",
    "e.customs_nothing_back": "The officer bought nothing of that from you.",
    "gm.customs_buyout": "The officer bought the cargo, Captain. You named your price, and it was accepted.",

    # The men among the officers.
    "l.customs_welcome.officer_bangkok.10": "Welcome to Bangkok, Captain. The river is high, the temples are lovely "
                                            "in the evening light, and the King's tolls are kept by a man who would "
                                            "very much like to be your friend. Please, declare your cargo truthfully.",
    "l.customs_welcome.officer_calcutta.9": "Three fortunes I married, Captain, each larger than the last. You'd be "
                                            "surprised how many captains remind me of my fathers-in-law.",
    "l.customs_welcome.officer_calcutta.13": "Two of my fathers-in-law were captains, Captain, and both of them "
                                             "under-declared. Neither of them is with us any more. Now, what are you "
                                             "carrying?",
    "l.customs_welcome.officer_singapore.4": "Do be quick, Captain. My lime cordial is getting warm.",
    "l.customs_welcome.officer_singapore.7": "My predecessor used to read every manifest twice. He died of it, I'm "
                                             "told. I read them once, if they're short.",
    "l.customs_welcome.officer_singapore.1": "Papers, Captain. Put them on the corner that isn't holding down the fan.",
    "l.customs_welcome.officer_singapore.8": "Take the chair in the shade. The chair in the sun is for forms I never intend to read.",
    "l.customs_welcome.officer_singapore.11": "The ice in my lime cordial has lasted longer than the last captain's story. Let's keep yours to the cargo.",
    "l.customs_welcome.officer_manila.3": "Welcome to Manila. I've had the chocolate brought out. Now let me see what you've brought.",
    "l.customs_welcome.officer_manila.14": "My warehouses have room for silk and porcelain, Captain. Name a fair value and pay your tax. Name a bargain and I may buy.",
    "l.customs_welcome.officer_saigon.7": "The admiral told me this desk would be quiet. The admiral had never worked at this desk. Your papers, please.",
    "l.customs_welcome.officer_saigon.8": "I had the whole second act of an opera in my head until you knocked. Your declaration had better be worth the interruption.",
    "l.customs_welcome.officer_nagasaki.2": "I've turned the manifest so you can read it. I didn't need to turn it for myself.",
    "l.customs_welcome.officer_shanghai.2": "Manifest left. Cargo tally right. My clerks are fast, Captain. Try to keep up.",
    "l.customs_welcome.officer_bangkok.2": "Please set your papers beside the jasmine, Captain. We'll see to the King's tolls before the tide turns.",
    "l.customs_welcome.officer_foochow.4": "Let the leaves settle, Captain. Then start with what you loaded last.",
    "l.customs_welcome.officer_hongkong.2": "Leave the manifest upside down, Captain. I learned to read one across a much wobblier desk.",
    "l.customs_welcome.officer_calcutta.11": "Let us be quick, Captain. I've set aside a clean page for your declaration. Whether I need a second page is entirely up to you.",
    # Batavia's tollmistress checks columns with a brass ruler now, not a crop.
    "l.customs_welcome.officer_batavia.3": "Tap. That is the ruler. Declare.",
    "l.customs_welcome.officer_batavia.6": "The ruler is for columns, Captain. Mostly. Please declare your cargo.",
    "l.customs_welcome.officer_batavia.10": "Good morning, Captain, and welcome to the Batavia Roads. You will declare "
                                            "each line of cargo, you will write the value clearly, and you will sign "
                                            "at the bottom. I will then check each column, one tap of the ruler at a "
                                            "time.",
    "l.customs_welcome.officer_batavia.14": "Each tap of this ruler is one column checked, Captain. Most captains hear "
                                            "twelve taps and leave. A few hear thirteen, and stay rather longer than "
                                            "they planned. Let us aim for twelve, shall we?",

    # The wardens: each port's own, man or woman.
    "jail.free.1": "The warden holds the door a moment longer than needed. Then you are let go. Don't come back, "
                   "Captain.",
    "jail.irons.0": "The irons go on, cold and heavy. The warden of {port} walks you in personally, and takes their "
                    "time about it.",
    "jail.month.3": "The warden brings your supper in person and waits at the bars to see you finish it.",
    "l.jail_standing": "Your name in {port} is mud. The warden's guards were waiting on the wharf: {months} "
                       "month{s} in the {port} gaol, Captain.",
    "l.plea_offer": "The warden of {port} makes you an offer on your fine of {fine}: pay it all, or pay less and sit "
                    "in the gaol a while.",

    # Family lines that still leaned on innuendo.
    "storm.hull.1": "Planks sprung, seams weeping. She's a leaky ship and I'm a soggy first mate. Find us a yard, "
                    "Captain.",
    "storm.hull.2": "Our timbers are bruised from stem to stern. She needs a careful hand and a good yard.",
    "legend.palace.palace.kept.1": "There you are, you clever thing. I am Otohime, daughter of the Dragon King. You "
                                   "kept my handmaid fed and unsold, Captain. What shall I do with you?",

    # "Darling" becomes "Captain": every character addresses the players as captains.
    "battle.foe.agent.reprice.2": "Lying to a woman with a ledger. That will cost you, Captain.",
    "battle.foe.agent.victory.2": "You should have paid, Captain. It would have been so much cheaper.",
    "battle.foe.pirate.paid.2": "Sail on, Captain. You are under my peony now.",
    "battle.foe.pirate.retreat.0": "Throw it all overboard, Captain. I will have my divers fetch it.",
    "battle.foe.pirate.sighting.0": "Li Yue does not chase, Captain. She waits. And here you are.",
    "battle.foe.pirate.spite.0": "If the cargo will not be mine, Captain, it will be the sea's.",
    "battle.foe.pirate.victory.0": "Into the boats, Captain. My sea keeps what it takes, and your crew can row home.",
    "legend.ledger.page.open.0": "A fishwife wrapped your mullet in a page torn from a ledger, Captain. Fine hand, red "
                                 "ink, and a column of names that owe more than they can bear.",
    "legend.palace.palace.freed.2": "You went, of course. Nobody says no to pearls. On the third night she named her "
                                    "price. Careful, Captain.",
    "legend.palace.palace.serve.1": "She smiled like a moneylender and was gone. The box hums at night, Captain. I'd "
                                    "sleep on deck.",
    "legend.share.say.flag.2": "Take the flag. Take the port share it buys you. Li Yue pays her debts, Captain, and "
                               "she always comes back for what she has lent.",
    "legend.share.say.teller_drowned.1": "You chose well, Captain, and the sea has put a port share in your name. I "
                                         "kept it safe for you. Mind your fingers. It is still cold.",
    "legend.share.say.teller_tavern.1": "The sea is paying you a port share, Captain. Turns out behaving yourself is "
                                        "worth something. Don't tell my regulars. It would ruin them.",
    "st.host.happy": "Your numbers are climbing, Captain. I adore a rising house.",

    # Crimson Ledger merge of 29 Nov 2026: new family lines that still leaned on innuendo, and a few gender fixes.
    "m.ship_joined.2": "The {ship} '{name}' joins your fleet. I built her from the keel up. Show me you can look after her.",
    "m.ship_joined.4": "The {ship} '{name}' joins your fleet. Fresh tar, still tacky. Give it a day before you lean on it.",
    "m.ship_joined.10": "The {ship} '{name}' joins your fleet. Rigging hung at dawn. Every line on her is taut and true.",
    "m.ship_joined.11": "The {ship} '{name}' joins your fleet. I planed her till she was smooth as a bowling green. Not a splinter on her.",
    "m.ship_joined.14": "The {ship} '{name}' joins your fleet. Mind her boom, Captain. It swings wider than it looks.",
    "m.ship_joined.17": "The {ship} '{name}' joins your fleet. Brand new oakum in every seam. I counted the bales myself.",
    "m.ship_joined.21": "The {ship} '{name}' joins your fleet. She's got a sound keel and a stout heart. I checked both twice.",
    "m.ship_joined.25": "The {ship} '{name}' joins your fleet. Go easy on her hatches. The paint's still wet.",
    "l.customs_welcome.36": "I do a very thorough search. My clerks have stopped counting.",
    "l.customs_welcome.39": "Is that a new barrel in your hold? I'll be counting it. Welcome to {port}.",
    "l.customs_welcome.40": "Welcome to {port}, where the duties are firm and the stamp is heavy.",
    "l.customs_welcome.47": "Take two. Welcome to {port}, Captain. I dropped my papers the first time.",
    "l.customs_welcome.51": "The rules say I inspect. They don't say I have to hurry.",
    "l.registrar_home.20": "Welcome home. Welcome hame. Home! Take two. Welcome home, Captain.",
    "l.registrar_home.27": "The kettle's hot and the biscuit tin is full. Do sit.",
    "l.registrar_hot.14": "My spectacles fell off: {where} wants {goods} badly, {when}. It's cheap here.",
    "l.counter_hello.6": "Pop your purse on the counter. I like to know what we're spending.",
    "l.officer_hot.12": "You've been honest. Your reward: {goods}, {where}, {when}. It's cheap in {port}.",
    "l.customs_welcome.officer_bangkok.20": "Slowly, Captain. Nobody hurries on the river.",
    "l.customs_welcome.officer_batavia.20": "Again, from the top. I missed a comma.",
    "l.customs_welcome.officer_calcutta.19": "Such a polite captain. Now the truth.",
    "l.customs_welcome.officer_hongkong.15": "I know every secret panel. Let's start with the hold.",
    "l.customs_welcome.officer_hongkong.17": "That's a clever hiding place. Not clever enough.",
    "l.customs_welcome.officer_manila.17": "Your cargo's gorgeous, Captain. The duty on it is even lovelier.",
    "l.customs_welcome.officer_singapore.18": "Do you sing, or merely declare? Pity.",
    "m.customs_clean.3": "{tax} on {declared} declared. You declared it all and paid it on time. I do like a captain who finishes the job.",
    "m.customs_clean.8": "{tax} on {declared} declared. My stamp is ready and my ink is fresh, and you've been very honest. Off you go, Captain.",
    "m.bought.1": "Bought {qty} {good} for {cost}. A captain who knows what to buy. Refreshing.",
    "m.bought.sandalwood.0": "Bought {qty} {good} for {cost}. Warm, sweet and slow to burn, Captain.",
    "m.bought.sandalwood.2": "Bought {qty} {good} for {cost}. Mind the scent on your coat, Captain. It lingers for weeks.",
    "m.bought.ginseng.0": "Bought {qty} {good} for {cost}. Old root, gnarled and precious. The mandarins swear by it, Captain.",
    "m.bought.jade.2": "Bought {qty} {good} for {cost}. They say it brings luck to a careful owner, Captain.",
    "m.bought.pearls.1": "Bought {qty} {good} for {cost}. Lustrous, round and rosy in the right light, Captain.",
    "m.sold.jade.1": "Sold {qty} {good} for {gain}. Somewhere a mandarin is about to look very grand, Captain.",
    "m.sold.pearls.2": "Sold {qty} {good} for {gain}. They'll be the talk of some very grand dinner tonight, Captain.",
    "m.bought.28": "Bought {qty} {good} for {cost}. I'd wrap it for you, but my string ran out at the last crate.",
    "m.bought.29": "Bought {qty} {good} for {cost}. A pleasure to fill your hold. Stock it, I mean. Same thing. Carry on.",
    "m.bought.33": "Bought {qty} {good} for {cost}. Buy the shop next time. You've bought everything else.",
    "m.bought.39": "Bought {qty} {good} for {cost}. I'll let you have it. All of it. I may need a lie down.",
    "m.bought.42": "Bought {qty} {good} for {cost}. The porters are puffing, I'm out of breath, and you look perfectly fresh.",
    "m.bought.43": "Bought {qty} {good} for {cost}. I'd give you a discount, but then word would get round and I'd be ruined.",
    "m.bought.48": "Bought {qty} {good} for {cost}. Oh, I've lost my stylus. Behind my ear, you say? Thank you.",
    "m.sold.25": "Sold {qty} {good} for {gain}. You sell beautifully, Captain. Has anyone told you?",
    "m.sold.29": "Sold {qty} {good} for {gain}. I called it a lovely shipment. A parcel. A crate. Let's say crate.",
    "m.sold.30": "Sold {qty} {good} for {gain}. Your profit is showing on your face. No need to hide it.",
    "m.sold.41": "Sold {qty} {good} for {gain}. That's a handsome sum. The sum, Captain. Put the ledger down.",
    "m.sold.45": "Sold {qty} {good} for {gain}. A quick sale, Captain. My buyers never even sat down.",
    "m.sold.46": "Sold {qty} {good} for {gain}. Parting with it already? It barely had time to unpack.",
    "m.sold.47": "Sold {qty} {good} for {gain}. Ink's wet and I've signed my own name wrong. Your haggling has me rattled.",
    "m.sold_loss.16": "Sold {qty} {good} for {gain}. It's not the loss that hurts, it's explaining it to the bank.",
    "m.bought.camphor.5": "Bought {qty} {good} for {cost}. Keeps your wardrobe fresh, Captain, and the moths furious.",
    "m.bought.ginseng.4": "Bought {qty} {good} for {cost}. That one's shaped like a little man with a big moustache.",
    "m.bought.jade.6": "Bought {qty} {good} for {cost}. A jade dragon pulling a face. It reminds me of my landlord.",
    "m.bought.jade.7": "Bought {qty} {good} for {cost}. Heavy, quiet and never complains. A model passenger.",
    "m.bought.opium.8": "Bought {qty} {good} for {cost}. Don't nod off on the job. I keep a bell for that.",
    "m.bought.sandalwood.4": "Bought {qty} {good} for {cost}. Fine timber with a lovely scent. One sniff each, please.",
    "m.sold.ginseng.5": "Sold {qty} {good} for {gain}. The old gentleman who bought it challenged his grandson to a race.",
    "m.sold.jade.6": "Sold {qty} {good} for {gain}. Sold to a widow with excellent taste and a very large mantelpiece.",
    "m.sold.sandalwood.5": "Sold {qty} {good} for {gain}. All that fine timber gone to good homes.",
    "l.acct_debt.4": "Your debt and I have spent all evening together, Captain. It keeps growing.",
    "l.acct_down.10": "Your figures have gone soft, Captain. Firm them up before the next port.",
    "l.acct_up.7": "Your balance grew overnight. I take notes with enormous pleasure.",
    "l.acct_up.10": "Come and look at your assets, Captain. I've underlined them twice.",
    "m.deposited.0": "Deposited {amount}. In it goes, Captain. Counted, stacked and locked. I'm a professional.",
    "m.deposited.10": "Deposited {amount}. Hello, lovely! The silver, Captain. You're very welcome too.",
    "m.deposited.14": "Deposited {amount}. Stack it there. A wee bit to the left. Perfect, Captain, you're a natural.",
    "m.deposited.19": "Deposited {amount}. Safe as houses, snug as a mitten, and locked up tighter than a miser's purse.",
    "m.withdrew.10": "Withdrew {amount}. Yours on demand, Captain. I do enjoy a polite request.",
    "m.withdrew.11": "Withdrew {amount}. Ta-ta, shiny wee coins! Be brave! Come home plumper!",
    "m.withdrew.16": "Withdrew {amount}. You took that so fast I nearly lost my fingers behind the grille.",
    "l.mayor_commission.2": "I sent for you, Captain, because something very important has come across my desk. I want it in capable hands. Yours will do beautifully.",
    "l.mayor_commission.4": "Captain, I find myself in need, and I don't admit that to just anyone. Sit down and hear what I need done.",
    "l.mayor_commission.5": "Help me, Captain. My own captains promised plenty and turned back halfway. I want one who can finish the voyage.",
    "l.mayor_commission.6": "I've a shortage in my storehouses that only a well-laden captain can put right. Say you'll help me, and I'll pay you handsomely.",
    "l.mayor_commission.12": "My harbour is in a tight spot, Captain, and so, frankly, are my accounts. Come and help us both.",
    "m.gift.warm.10": "{amount} for the coffers of {port}; standing +{gain}. How thoughtful. I was just thinking about the harbour wall.",
    "m.promote_top.12": "All {firm} ever wanted was to lead the coast. You've managed it, {rank}.",
    "legend.frame.teller_drowned.2": "The bell will finish its swing soon. Listen closely, Captain.",
    "legend.palace.turtle.open.1": "The comb carvers pay a fortune for a shell like hers, and she knows it. I do love watching a captain decide.",
    "legend.palace.box.keep.1": "She took the box back. It was her heart in there, or her laundry. She would not say which.",
    "legend.bond.stair.seized.0": "Debtors' prison, Captain, and one inmate curses your name every morning. In three languages, too.",
    "legend.robe.rocks.open.0": "Light a stick of incense, Captain. Your bosun found a robe of sea-silk on the rocks beyond the temple, folded as if its owner meant to come straight back for it.",
    "legend.robe.rocks.open.1": "That is mine, sailor. I was only swimming. Hand it over, and do decide quickly, for the sea is cold.",
    "legend.robe.rocks.return.0": "Most sailors run off with it. You simply gave it back. Do you know how rare that is? Tell the goddess I owe her a good word.",
    "legend.robe.wake.free.0": "You are giving it back. After all this time. I do not know how to say thank you without weeping into the sea.",
    "legend.robe.silk.fair.0": "Square, Captain. You gave me back what you took, and I have given you a bale of the good silk. Keep your hands off other people's laundry.",
    "legend.robe.silk.carried.0": "My sister is free, and she sends her love and a hold of sea-silk. She would come herself, but she is shy of ships.",
    "gm.customs_clear.3": "The officer has had a good look and found nothing amiss, Captain.",
    "man.tips.how.0": "Home from sea, you may be given one fresh price from the Registrar's book. Now and then she, or another port's officer, gives a hot tip: a boom that is sure to come.",
    "man.tp.scene": "You are home in {port}, and the Registrar lowers her voice.",
    "chron.say.breath.thin.1": "The figures are modest. The persistence was not. Take me to sea again.",
    "chron.say.night.never.0": "You never reached quite those heights again, Captain. Sit down. I have tea and a fair rate.",
    "chron.say.guns.rough.0": "We didn't win them all, Captain, but by thunder we went out with a bang. We'll work on your aim.",
    "chron.say.close.alone.1": "Home at last. One house on my register, and nobody to outshine it.",
}


def apply_say(say):
    """Drops voice-only versions of overridden lines from cast.SAY, so the voice reads what the screen shows."""
    for k in OVERRIDES:
        say.pop(k, None)


def respoken(shown, said, new):
    """The spoken version of an overridden bank line. A banked line is shown as "<receipt with amounts><quip>" and
    said as "<opening without amounts><quip>"; the new wording keeps the receipt, so the voice keeps the opening and
    reads the new quip. None when the lines do not have that shape (the voice then reads the line as shown)."""
    n = 0
    while n < min(len(shown), len(said)) and shown[-1 - n] == said[-1 - n]:
        n += 1
    head, opening = shown[:len(shown) - n], said[:len(said) - n]
    if n < 8 or not new.startswith(head):
        return None
    return opening + new[len(head):]

