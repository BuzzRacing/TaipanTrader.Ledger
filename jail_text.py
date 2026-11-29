"""Wording for the jail (jail.py). Merged into strings.EN / strings.FAMILY at import, so every line can be
edited in Admin > Language & Text like any other. Group "jail" there; log, news, confirmations and rule
messages keep their usual l. / n. / m. / e. groups."""

EN = {
    # ---- arrests (Captain's log, read by that port's warden) ---------------------------------------
    "l.jail_standing": "Your name in {port} is mud. The warden's guards were waiting on the wharf: {months} month{s} in the {port} gaol, Captain.",
    "l.jail_hostile": "{port} has no love for your house. You were marched off the wharf in irons: {months} month{s} in the {port} gaol.",
    "l.jail_contraband": "The contraband was enough for the warden. You go below with it: {months} month{s} in the {port} gaol.",
    "l.jail_slip": "The Mayor of {port} wanted more than her double dues. Your fleet stays at anchor and you sit {months} month{s} in her gaol.",
    "l.jail_debt": "The collectors want their silver and took the captain instead: {months} month{s} in debtors' prison in {port}.",
    "l.jail_bankrupt": "The moneylender's books are closed and so is your cell door: {months} month{s} in debtors' prison in {port} before you start again.",
    "l.jail_desk": "You chose the cell over the fine: {months} month{s} in the {port} gaol.",
    "l.jail_plea_contraband": "You chose the cell over the contraband fine: {months} month{s} in the {port} gaol.",
    "l.jail_plea_slip": "You chose the cell over the Mayor's bill: {months} month{s} in the {port} gaol.",
    "l.plea_offer": "The warden of {port} makes you an offer on your fine of {fine}: pay it all, or pay less and sit in her gaol a while.",
    "l.jail_month": "Another month in the {port} gaol ({served} of {months}). {left} month{s} to go.",
    "l.jail_drink": "With the captain locked up, the crew drank {lost} of the silver aboard.",
    "l.jail_spoil": "Nobody watched the hold: {goods} spoiled in the damp.",
    "l.jail_release": "The cell door swings open. You walk out of the {port} gaol a free captain, and the town has had its satisfaction.",
    # ---- news (every House) ---------------------------------------------------------------------------
    "n.jail": "{name} of {firm} was locked up in {port} for {months} month{s}: {why}.",
    "jail.why.standing": "the town would not have them",
    "jail.why.hostile": "arrested on the wharf",
    "jail.why.contraband": "caught with contraband",
    "jail.why.slip": "caught slipping out at night",
    "jail.why.debt": "debtors' prison",
    "jail.why.bankrupt": "bankrupt",
    "jail.why.desk": "chose the cell over a Port Authority fine",
    "jail.why.plea_contraband": "chose the cell over a contraband fine",
    "jail.why.plea_slip": "chose the cell over the Mayor's bill",
    # ---- confirmations and rule messages --------------------------------------------------------------
    "m.plea_paid": "Paid in full: {fine}. The warden shrugs and lets you go.",
    "m.plea_jail": "{months} month{s} in the gaol, and {fine} paid. The door shuts behind you.",
    "e.plea_none": "There is no fine to answer.",
    "e.plea_choice": "Choose to pay in full, 1 month or 3 months.",
    "e.plea_first": "Answer the warden about your fine first.",
    "e.jailed": "You are in the {port} gaol, Captain. Nothing can be done until you are released.",
    "e.jail_not": "You are not in a cell, Captain.",
    "m.jail_into": "The door shuts behind you. Your sentence starts when the month turns.",
    "m.jail_serve": "You lie back on the straw and let the month go by.",
    "m.jail_free": "Back to your ships, Captain.",
    # ---- the jail screen ------------------------------------------------------------------------------
    "jail.eyebrow": "The {port} gaol",
    "jail.title": "Locked up",
    "jail.month_of": "Month {n} of {months}",
    "jail.left": "{left} month{s} to go",
    "jail.left_now": "Your last month: serve it and you walk free",
    "jail.starts": "Your sentence starts when the month turns",
    "jail.arrested": "Arrested",
    "jail.arrest_lead": "The irons go on. {months} month{s} in the {port} gaol.",
    "jail.btn_into": "Into the cell",
    "jail.btn_serve": "Serve the month",
    "jail.btn_last": "Serve the last month",
    "jail.served": "The month is passing...",
    "jail.waiting": "Month served. Waiting for {names} to finish their month.",
    "jail.charge": "Charge",
    "jail.charge.standing": "Your name in this port fell to nothing",
    "jail.charge.hostile": "Arrested on sight in a Hostile port",
    "jail.charge.contraband": "Caught with contraband",
    "jail.charge.slip": "Caught slipping out at night",
    "jail.charge.debt": "Debtors' prison: the collectors called",
    "jail.charge.bankrupt": "Debtors' prison: bankrupt",
    "jail.charge.desk": "Chose the cell over a Port Authority fine",
    "jail.charge.plea_contraband": "Chose the cell over a contraband fine",
    "jail.charge.plea_slip": "Chose the cell over the Mayor's bill",
    "jail.crew": "News from the crew",
    "jail.drunk": "Drunk by the crew so far: {lost}",
    "jail.spoiled": "Spoiled in the hold so far: {goods}",
    "jail.quiet": "No word from the ship yet.",
    "jail.keeper": "{name}, {title}",
    "jail.wait": "Each month passes when you tap. If you leave the screen, the months pass without you.",
    # ---- the story screens (web/jail.js, 20 Nov 2026): captions read big over the picture, never spoken ----
    "jail.caught.eyebrow": "Caught in {port}",
    "jail.caught.standing.0": "Your name in {port} has fallen to nothing, and the whole waterfront turned out to watch you land.",
    "jail.caught.standing.1": "Not a friend left in {port}. The harbour watch was waiting on the wharf, and they brought a great deal of rope.",
    "jail.caught.hostile.0": "{port} has not forgiven your house. A hand lands on your collar before your boots are dry.",
    "jail.caught.hostile.1": "The wharf at {port} goes quiet as you step off. Then the harbour watch comes out of the shadows, smiling.",
    "jail.caught.slip.0": "The Mayor of {port} was not asleep. She never is. Her lanterns light the harbour mouth, and your ships with it.",
    "jail.caught.slip.1": "You crept out on the ebb, Captain. Her Worship was already sitting at the end of the jetty in the dark, waiting.",
    "jail.caught.contraband.0": "Inspector Vane lifts the lid on your crate and smiles like a cat at a fish stall. The hold is not what you declared.",
    "jail.caught.contraband.1": "The revenue men go through your hold like a bridesmaid through a wedding chest, and the contraband sits right on top.",
    "jail.caught.debt.0": "The collectors found you at last, Captain. Madam Wu's patience ran out, so they brought rope and one small, polite man with a ledger.",
    "jail.caught.debt.1": "Madam Wu always collects. Tonight she sent big men and a ledger, and they were not after silver.",
    "jail.caught.bankrupt.0": "The moneylender's books are closed, and so is your credit. The only door left in {port} has bars on it.",
    "jail.caught.bankrupt.1": "Madam Wu draws a line under your name in red ink. The magistrate does the rest.",
    "jail.irons.0": "The irons go on, cold and heavy. The warden of {port} walks you in herself, and takes her time about it.",
    "jail.irons.1": "A door, a corridor, a key as long as a cutlass. The {port} gaol takes you in, {months} month{s} of you.",
    "jail.irons.2": "They take your cutlass, your coat and your dignity, in that order. The warden looks you over and says nothing, which is worse.",
    "jail.month.0": "Damp straw, thin soup and a guard who whistles. Another month goes by.",
    "jail.month.1": "You count the stones. There are forty-one, and one of them is looking back.",
    "jail.month.2": "Out in the harbour your crew is spending your silver. The thought keeps you warm, which it shouldn't.",
    "jail.month.3": "The warden brings your supper herself and lingers at the bars. You eat slowly. So does she.",
    "jail.month.4": "Rain on the roof, rats in the corner and a long month ahead. Whoever said a captain's life was glamorous.",
    "jail.month.5": "You write letters you will never send and hum songs you will never admit to. The days stack up like crates.",
    "jail.month.6": "The cell next door has a singer. She is dreadful. You have started to look forward to her.",
    "jail.month.7": "Your ships ride at anchor and every day they cost you something. You can feel it in your teeth.",
    "jail.month_last.0": "The last month. You can almost hear the door.",
    "jail.month_last.1": "One more month of damp stone, and then the whole town gets to forget you were ever clever.",
    "jail.month_last.2": "The warden wishes you a pleasant final month, and means it, which is unsettling.",
    "jail.free.0": "The key turns for the last time. {port} lets you out into the sunlight, thinner, wiser and a good deal rougher around the edges.",
    "jail.free.1": "The warden holds the door a moment before letting you go. Don't come back, Captain.",
    "jail.free.2": "Out you walk, blinking, into a harbour that has not missed you at all.",
    "jail.story.next": "Tap to go on",
    "jail.hold.lead": "{months} month{s} in the {port} gaol.",
    "jail.cost.title": "What it cost you",
    "jail.cost.stand": "Where you stand",
    "freed.fine": "The fine was {fine}. You paid {paid} and did the time for the rest.",
    "freed.fleet": "Your fleet is where you left it, at anchor in {port}.",
    "jail.tile.paid": "Paid instead",
    # ---- the release card -----------------------------------------------------------------------------
    "freed.eyebrow": "The {port} gaol",
    "freed.title": "Free",
    "freed.lead": "The cell door swings open. {months} month{s} served.",
    "freed.drunk": "The crew drank {lost} of the silver aboard while you were inside.",
    "freed.spoiled": "Spoiled in the hold: {goods}.",
    "freed.clean": "The ship and the hold came through untouched.",
    "jail.hid_quote": "Your bosun has been bragging through my bars, Captain. {line}",     # the warden, aloud
    "freed.seized": "Seized by customs: {goods}.",
    "freed.search_fine": "Customs fined you {fine}.",
    "jail.tile.seized": "Cargo seized",
    "jail.tile.search_fine": "Customs fine",
    "jail.tile.hid": "Hidden from Old Bill",
    "freed.standing": "Your standing in {port} has been eased: the town has had its satisfaction.",
    "freed.btn": "Walk free",
    "jail.fleet": "Your fleet waits at anchor in {port}. The bank is safe; silver aboard is not.",
    # ---- the plea deal popup --------------------------------------------------------------------------
    "plea.eyebrow": "The warden of {port}",
    "plea.title": "A fine of {fine}",
    "plea.lead": "Pay it all, Captain, or pay less and spend a little time with me.",
    "plea.why.desk": "The Port Authority caught your declaration short.",
    "plea.why.contraband": "Contraband was found in your hold.",
    "plea.why.slip": "You were caught slipping out without paying the Mayor.",
    "plea.pay_all": "Pay it all",
    "plea.months": "{months} month{s} in jail",
    "plea.pay": "and pay {pay}",
    "plea.share": "{pct}% of the fine",
    "plea.note": "While you are inside, your fleet stays at anchor, the crew drinks the silver aboard and perishable cargo spoils.",
    "plea.auto": "No answer by the end of the month means the fine is paid in full.",
    # ---- the books and the Tally Book -----------------------------------------------------------------
    "port.pl.jail_drink": "Drunk by the crew (in jail)",
    "port.pl.jail_spoil": "Spoiled in the hold (in jail)",
    "st.line.jail_drink": "Drunk by the crew while jailed",
    "st.line.jail_spoil": "Spoiled while jailed",
}

FAMILY = {
    "jail.month.3": "The warden brings your supper herself and waits at the bars to see you finish it.",
    "l.jail_drink": "With the captain locked up, the crew spent {lost} of the silver aboard on shore leave.",
    "port.pl.jail_drink": "Spent by the crew (in jail)",
    "st.line.jail_drink": "Spent by the crew while jailed",
    "jail.drunk": "Spent by the crew so far: {lost}",
    "plea.note": "While you are inside, your fleet stays at anchor, the crew spends the silver aboard and perishable cargo spoils.",
    "freed.drunk": "The crew spent {lost} of the silver aboard on shore leave while you were inside.",
}

WARDEN_LINES = {
    "hongkong": (
        "Coat on the peg. Boots under the bench. I ran a watch before I ran this gaol, Captain.",
        "Two rounds a day and you still haven't caught me miscounting. I admire your persistence.",
        "Fold the blanket square, Captain. Last inspection.",
        "Coat, boots, freedom. Count all three before you leave.",
    ),
    "singapore": (
        "Pearl's Hill, Captain. I'd offer you the breeze, but the shutters have first claim.",
        "I've heard three versions of how you got here. The cook's has a tiger in it.",
        "Last month. Want me to tell the cook the true story, or shall we keep the tiger?",
        "Off you go. If anybody asks, the tiger was enormous.",
    ),
    "manila": (
        "I keep two things at the Bilibid, Captain. The keys and my silence. You may rely on both.",
        "Hear the bells? They ring for the whole city. There's no need to count them all.",
        "One last month, Captain. Think what you'll say to your crew when you see them.",
        "Go in peace, Captain. The next bell is yours to hear from the street.",
    ),
    "saigon": (
        "Pick a card, Captain. It changes absolutely nothing, but it gives us something to talk about.",
        "Would you like another game? I promise to look surprised if you win.",
        "Last hand, Captain. If you ever work out how I do it, keep it to yourself.",
        "That's the game. Take the card with you. I have more decks than you have excuses.",
    ),
    "nagasaki": (
        "Your name goes here, Captain. No title is needed. The brush has only so much room.",
        "The rain changed direction last night. That's one thing in here worth keeping track of.",
        "One month remains. I have left space beside your name for the date.",
        "There. One stroke through the name. The record is closed.",
    ),
    "foochow": (
        "Sit by the river side of the cell. The other side gets the sun at the wrong hour.",
        "The tea is ready. I brought two cups this time. I am capable of reform.",
        "The Min is rising, Captain. By the time you leave, the boats will be using the upper steps.",
        "Use the upper steps if the river is high. I'd prefer our next conversation to be over tea.",
    ),
    "shanghai": (
        "Stand here. State your name. Save the long version for the court.",
        "I had a clerk check your mail. He says your crew misses you. I saw no need to check his arithmetic.",
        "One month left. Start making a list of what you'll do first. Keep it short.",
        "Door open. Papers in hand. Keep moving, Captain.",
    ),
    "bangkok": (
        "Here is a lotus for the sill, Captain. The door must stay shut. The window needn't.",
        "I brought a fresh flower. The gardener insists on knowing which colour you prefer.",
        "One more month. The gardener says this bud will open before you go. I think it will be close.",
        "The lotus is yours, Captain. The gardener would be very disappointed if you left it behind.",
    ),
    "batavia": (
        "Rule one: read the notice. Rule two: the small print is also the notice.",
        "A request to shorten the rules has been received. It now has rules of its own.",
        "Last month. There is a form for that. I have already filled it in, which surprised us both.",
        "You may go. Leaving without a farewell is permitted under the revised rule.",
    ),
    "calcutta": (
        "Blanket, water, sugared almond. I can do something about the first three, Captain.",
        "Do you play chess? I've been waiting nine weeks for Bristol to move a pawn.",
        "One more month, Captain. Bristol has finally written back. The pawn stays where it is.",
        "Back to your ships. Leave the blanket. Take the almonds. I know which you'll miss.",
    ),
}
EN.update({f"jail.warden.{port}.{stage}": line
           for port, lines in WARDEN_LINES.items()
           for stage, line in zip(("irons", "month", "month_last", "free"), lines)})

# Spoken versions (cast.SAY): the warden says these without the numbers.
SAY = {
    "l.jail_standing": "Your name in {port} is mud, Captain. My guards were waiting for you on the wharf. You'll be my guest a while.",
    "l.jail_hostile": "{port} has no love for your house, Captain. Into the irons with you.",
    "l.jail_contraband": "The contraband goes in my storeroom, Captain. And you go in my cell.",
    "l.jail_slip": "Slipping away in the dark, Captain? The Mayor asked me to keep you. Your ships stay where they are.",
    "l.jail_debt": "The collectors brought you to me, Captain. Debtors' prison. I hope you like the damp.",
    "l.jail_bankrupt": "Bankrupt, Captain. The moneylender closed your books, and I'm closing this door.",
    "l.jail_desk": "A sensible choice, Captain. My cell is cheaper than her fine.",
    "l.jail_plea_contraband": "A sensible choice, Captain. My cell is cheaper than that fine.",
    "l.jail_plea_slip": "A sensible choice, Captain. My cell is cheaper than the Mayor's bill.",
    "l.plea_offer": "That's a heavy fine, Captain. Pay it all, or pay me less and stay a while. Your choice.",
    "l.jail_month": "Another month in my gaol, Captain. Not long now.",
    "l.jail_drink": "Your crew has been drinking your silver while you sit here, Captain.",
    "l.jail_spoil": "Something in your hold has gone off in the damp, Captain.",
    "l.jail_release": "Off you go, Captain. Try not to come back.",
    "m.plea_paid": "Paid in full. You're free to go, Captain.",
    "m.plea_jail": "In you go, Captain. Mind your head.",
    "m.jail_into": "In you go, Captain. Mind your head.",
    "m.jail_free": "Off you go, Captain. Try not to come back.",
}

# What the crew hid from customs (27 Nov 2026): the bosun's bank l.hid_customs.N, one per search, heard in the
# log and on the release card. Screens carry {goods}; the voice says the same wink without it.
_OLD_BILL = "Hid {goods} from Old Bill. "
_CHAI_YAN = "Hid {goods} from the chāai-yàhn (差人). "
_SAID_BILL = "We hid some from Old Bill, Captain. "
_SAID_CHAI = "We hid some from the chāai-yàhn, Captain. "
_HIDDEN = [  # (from Old Bill?, wink)
    (True, "The lads in uniform never thought to look under the skirts."),
    (False, "They searched hard, just never in the right place."),
    (True, "I sat on it the whole search. Not one of them was brave enough to ask me to shift."),
    (False, "It went down my bloomers. There's customs, and then there's certain death."),
    (True, "He asked what was bulging in my bodice. I said talent, and he wrote it down."),
    (False, "They poked every barrel but mine. A girl tries not to take it personally."),
    (True, "Stuffed it in the cannon. Nobody sticks their head down my barrel twice."),
    (False, "The cook buried it in the dumplings. Best stuffing this ship's had all year."),
    (True, "I flashed him my sweetest smile. He lost his place, his pencil and very nearly his trousers."),
    (False, "Tucked it in the bilge. They took one sniff and remembered a pressing appointment."),
    (True, "The constable wanted a thorough search. I gave him a thorough distraction."),
    (False, "It's in the hammocks. Anything that swings like that, they're too polite to grab."),
    (True, "Old Bill had his truncheon out and still couldn't find a bloody thing. Poor lamb."),
    (False, "We hid it behind the powder. One mention of a bang and they all pulled out."),
    (True, "I told them the chest was private. Both of mine, as it happens."),
    (False, "The parrot's sitting on it. He bites, he swears, and he learned both from me."),
    (True, "Down the stocking it went. Very roomy stockings. Don't ask how I know."),
    (False, "Under the captain's bunk. They took one look at the state of those sheets and fled."),
    (True, "Hid it where the sun don't shine. The anchor locker, you filthy-minded sod."),
    (False, "Two officers, one lantern, and neither knew where to put it. Typical."),
    (True, "He frisked me twice. I charged him for the second one."),
    (False, "Slipped it past them nice and slow. Smuggling's like anything else, all in the hips."),
]
_HIDDEN_CLEAN = [  # (from Old Bill?, line)
    (True, "Old Bill looked high and low, but never in the pickle barrel. Kind of a big dill."),
    (False, "We dressed it up as laundry. The case is officially folded."),
    (True, "The ship's cat sat on it. Old Bill has no paw-er over her."),
    (False, "It's under the fish. They said something smelled fishy, and they were exactly right."),
    (True, "We hid it in the crow's nest. The search went right over their heads."),
]
HIDDEN_KEYS, SAY_FAMILY, _HIDDEN_SAY = [], {}, {}
for _i, (_bill, _wink) in enumerate(_HIDDEN):
    _k = "l.hid_customs.{}".format(_i)
    _cbill, _cline = _HIDDEN_CLEAN[_i % len(_HIDDEN_CLEAN)]
    HIDDEN_KEYS.append(_k)
    EN[_k] = (_OLD_BILL if _bill else _CHAI_YAN) + _wink
    FAMILY[_k] = (_OLD_BILL if _cbill else _CHAI_YAN) + _cline
    _HIDDEN_SAY[_k] = (_SAID_BILL if _bill else _SAID_CHAI) + _wink
    SAY_FAMILY[_k] = (_SAID_BILL if _cbill else _SAID_CHAI) + _cline
SAY.update(_HIDDEN_SAY)

LOG_KEYS = [k for k in EN if k.startswith(("l.jail_", "l.plea_"))]
WARDEN_KEYS = LOG_KEYS + ["m.plea_paid", "m.plea_jail", "e.plea_first", "e.jailed", "m.jail_into", "m.jail_free"]
