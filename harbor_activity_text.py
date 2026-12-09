"""Crimson Ledger: what each host says on the Harbor Activity page (/stats).

One line per chapter and mood: "busy" when the chosen dates are livelier than usual, "quiet" when they are
slower, "none" when nothing was recorded. HOSTS says who speaks in each chapter (harbor_activity.py).

EN is the house voice (house_voice.HOUSE_STYLE: a wink, never explicit). FAMILY is the clean wording.
The lines are shown and not read aloud, and carry no figures: the page's own numbers sit beside them.
"""

HOSTS = {
    "health": "bookkeeper", "tide": "pirate", "clock": "taxlady", "voyages": "narrator",
    "used": "comprador", "catches": "gamemaster", "sittings": "shipwright", "voices": "crier",
    "gallery": "bookmaker",
}

# Lines a chapter has besides its three moods. Time at the table (web/table-time.js) picks Tang's line by how long
# the sittings ran: mostly quick visits, mostly long ones, or a steady mix; "away" is her aside after a long absence.
MOODS = {"sittings": ("quick", "long", "steady", "away")}

# Story pins on the Activity over time chart, said by the tide host (ha.pin.<kind>).
PINS = ("record", "peak", "longest", "finished", "stopped", "streak", "return")

EN = {
    "ha.say.health.busy": "The harbor has kept me up every night lately, Captain, and I have not once complained.",
    "ha.say.health.quiet": "A slow stretch, chéri. My pen has had far too little to do with its evenings.",
    "ha.say.health.none": "Not one entry, Captain. A ledger left untouched this long begins to take it personally.",
    "ha.say.tide.busy": "Your harbor is crowded, Captain. I do enjoy a sea lane with plenty to take.",
    "ha.say.tide.quiet": "Few sails on the water. I can wait, Captain. I am very good at making people come to me.",
    "ha.say.tide.none": "An empty sea. Even I cannot take a ship that never leaves its berth.",
    "ha.pin.record": "Your finest day on record, Captain. I mark the richest prizes so I know where to strike.",
    "ha.pin.peak": "The busiest day in these dates. The harbor was crowded, and I was very, very busy.",
    "ha.pin.longest": "Somebody stayed at the table a long while that day. Stamina, Captain. I notice it.",
    "ha.pin.finished": "A voyage reached its end here. I do love a captain who sees it all the way through.",
    "ha.pin.stopped": "A voyage gave up here. They always run just when things become interesting.",
    "ha.pin.streak": "Day after day, Captain. Such devotion. I could get used to being visited this often.",
    "ha.pin.return": "Back after a quiet spell. I knew you could not keep away from my waters.",
    "ha.say.clock.busy": "Between us, Captain, the late hours are the busy ones. Respectable people, all of them, by daylight.",
    "ha.say.clock.quiet": "A quiet register, my dear. Somebody is spending their evenings elsewhere, and I intend to learn where.",
    "ha.say.clock.none": "Nothing in the book, my dear. Whatever everyone was doing at this hour, they did not do it here.",
    "ha.say.voyages.busy": "Plenty of voyages in the log, Captain. Note which went all the way and which lost their nerve.",
    "ha.say.voyages.quiet": "Few voyages lately, Captain. I have known captains who promised more and lasted less.",
    "ha.say.voyages.none": "No voyages in the log, Captain. I cannot chart where they gave up if nobody so much as cast off.",
    "ha.say.used.busy": "Look where their hands go first, Captain. Customers always reach for what they want most.",
    "ha.say.used.quiet": "Slow trade, Captain. Half my stock has not been touched, and I do not keep goods to be admired.",
    "ha.say.used.none": "Nothing handled at all, Captain. A godown this full should not be this lonely.",
    # Lau again, when one area leads what got used (harbor_activity.CATEGORIES, lower case).
    "ha.say.used.lead.market": "Busy hands at my counter, darling. Everyone wants to handle the goods before they sail.",
    "ha.say.used.lead.customs": "Customs had the most of them, darling. Declaring everything, hiding nothing. How disappointing.",
    "ha.say.used.lead.voyage": "Always sailing off, darling. In, unloaded and away before I have had any fun.",
    "ha.say.used.lead.fleet": "Guns, hulls and repairs, darling. They do love something big and well armed.",
    "ha.say.used.lead.accounts": "All banks and ledgers, darling. Nothing gets a captain going like compound interest.",
    "ha.say.used.lead.other": "Odd little errands lead my book, darling. I never ask what they are for. I keep the receipts.",
    "ha.say.catches.busy": "Here is where I told them no, darling. Some do keep asking, and I confess I enjoy it.",
    "ha.say.catches.quiet": "Hardly a refusal lately, darling. Everyone has been so well behaved that I am almost bored.",
    "ha.say.catches.none": "Nobody has asked me for anything I had to refuse, darling. I do hope they are saving it up.",
    "ha.say.sittings.busy": "They stay a good long while, Captain. Sound timber and a captain worth keeping both take their time.",
    "ha.say.sittings.quiet": "Short visits, Captain. In and out before the glue has set. I build things to be stayed in.",
    "ha.say.sittings.none": "Nobody sat down at all, Captain. A good bench wants company, and so do I.",
    "ha.say.sittings.quick": "Quick hands, Captain. In and out before the varnish is dry. A good joint wants a slower touch.",
    "ha.say.sittings.long": "Long sittings, Captain. I do admire stamina. The best keels are laid slowly, and all night if need be.",
    "ha.say.sittings.steady": "A steady rhythm, Captain, short strokes and long ones, like a good plane. I could watch you work all day.",
    "ha.say.sittings.away": "You left me alone in the yard a long while, Captain. The timber noticed. So did I.",
    "ha.say.voices.busy": "We have been talking our heads off, Captain, and I can tell you exactly who never shuts up. It is me.",
    "ha.say.voices.quiet": "A quiet stretch for gossip, Captain. Either everyone is behaving or they have learned to whisper, and I know which I would bet on.",
    "ha.say.voices.none": "Not a word on record, Captain. Buy a girl a drink and I will talk till morning to make up for it.",
    "ha.say.gallery.busy": "They have been looking, Captain, and looking hard. I keep a book on which faces draw the longest stares.",
    "ha.say.gallery.quiet": "Slim pickings for the eye lately, Captain. Even my best cards go unadmired when nobody sits down to play.",
    "ha.say.gallery.none": "Nobody has looked at a thing, Captain. I would give long odds on that lasting once they see what they are missing.",
    # Tilly's notebook in Voices of the harbor: one note each, filled with a speaker's name and, for the
    # chattiest one, the hour she talks most.
    "ha.voices.favourite": "Your captains cannot get enough of {name}, Captain. I would be jealous if I were not so busy writing it down.",
    "ha.voices.chatty": "{name} talks the most around {hour}, Captain. A woman knows her best hours, and she has clearly found hers.",
    "ha.voices.skipped": "Captains cut {name} off more than anyone, Captain. Poor dear. Some of us are worth hearing all the way to the end.",
    "ha.voices.rising": "{name} has been getting a great deal more attention lately, Captain. I would ask her secret, but I think I can guess.",
    "ha.voices.falling": "{name} has gone rather quiet lately, Captain. Either she is sulking, or she is saving herself for someone.",
}

FAMILY = {
    "ha.say.health.busy": "The harbor has been busy every night lately, Captain. The books are full.",
    "ha.say.health.quiet": "A slow stretch, Captain. The ledger has had very little to record.",
    "ha.say.health.none": "Not one entry for these dates, Captain. The page is blank.",
    "ha.say.tide.busy": "Your harbor is crowded, Captain. A busy sea lane is a rich one.",
    "ha.say.tide.quiet": "Few sails on the water, Captain. I can wait. I am patient.",
    "ha.say.tide.none": "An empty sea, Captain. No ship sailed on these days.",
    "ha.pin.record": "Your best day on record, Captain. The harbor has never been busier.",
    "ha.pin.peak": "The busiest day in these dates, Captain. Every berth was full.",
    "ha.pin.longest": "The longest sitting in these dates, Captain. Somebody settled in.",
    "ha.pin.finished": "A voyage reached its end here, Captain. Seen all the way through.",
    "ha.pin.stopped": "A voyage stopped short here, Captain.",
    "ha.pin.streak": "Day after day, Captain. A steady run of play.",
    "ha.pin.return": "Back after a quiet spell, Captain. Welcome home.",
    "ha.say.clock.busy": "Between us, Captain, the late hours are the busy ones. I keep a note of every one.",
    "ha.say.clock.quiet": "A quiet register, my dear. The captains have been busy elsewhere.",
    "ha.say.clock.none": "Nothing in the book for these hours, my dear.",
    "ha.say.voyages.busy": "Plenty of voyages in the log, Captain. Note which finished and which stopped short.",
    "ha.say.voyages.quiet": "Few voyages lately, Captain. The log is thin.",
    "ha.say.voyages.none": "No voyages in the log for these dates, Captain.",
    "ha.say.used.busy": "Look what they use most, Captain. Customers always go for what they want.",
    "ha.say.used.quiet": "Slow trade, Captain. Half the shop has not been used.",
    "ha.say.used.none": "Nothing used at all for these dates, Captain.",
    "ha.say.used.lead.market": "Busy at my counter, Captain. Everyone wants to trade before they sail.",
    "ha.say.used.lead.customs": "Customs had the most of them, Captain. Everything declared, all very proper.",
    "ha.say.used.lead.voyage": "Always sailing off, Captain. In, unloaded and away before we could talk.",
    "ha.say.used.lead.fleet": "Guns, hulls and repairs, Captain. They do like a well-armed fleet.",
    "ha.say.used.lead.accounts": "All banking and ledgers, Captain. Compound interest has its admirers.",
    "ha.say.used.lead.other": "Odd errands lead my book, Captain. I never ask what they are for. I keep the receipts.",
    "ha.say.catches.busy": "Here is where the rules said no, Captain. Some captains keep asking.",
    "ha.say.catches.quiet": "Hardly a refusal lately, Captain. Everyone has kept to the rules.",
    "ha.say.catches.none": "No refusals for these dates, Captain.",
    "ha.say.sittings.busy": "They stay a good long while, Captain. Good work takes time.",
    "ha.say.sittings.quiet": "Short visits, Captain. In and out before the glue has set.",
    "ha.say.sittings.none": "Nobody sat down at all for these dates, Captain.",
    "ha.say.sittings.quick": "Quick visits, Captain. In and out before the varnish is dry.",
    "ha.say.sittings.long": "Long sittings, Captain. The best keels are laid slowly and with care.",
    "ha.say.sittings.steady": "A steady rhythm, Captain, short strokes and long ones, like a good plane.",
    "ha.say.sittings.away": "You were away from the yard a long while, Captain. The timber waited.",
    "ha.say.voices.busy": "We have all had plenty to say, Captain, and I can tell you who says the most. It is me.",
    "ha.say.voices.quiet": "A quiet stretch for news, Captain. Hardly a word said.",
    "ha.say.voices.none": "Not a word on record for these dates, Captain.",
    "ha.say.gallery.busy": "Plenty of pictures seen lately, Captain. I keep a book on which ones turn up most.",
    "ha.say.gallery.quiet": "Few pictures seen lately, Captain. The favourites are still the favourites.",
    "ha.say.gallery.none": "No pictures on record yet, Captain. I will open the book the moment one is shown.",
    "ha.voices.favourite": "Your captains listen to {name} more than anyone, Captain.",
    "ha.voices.chatty": "{name} talks the most around {hour}, Captain. Everyone has a favourite hour.",
    "ha.voices.skipped": "Captains skip {name} more than anyone, Captain. Give her a chance to finish.",
    "ha.voices.rising": "{name} has been heard a good deal more lately, Captain.",
    "ha.voices.falling": "{name} has been heard less lately, Captain.",
}
