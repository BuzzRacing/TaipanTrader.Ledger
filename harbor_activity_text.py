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

EN = {
    "ha.say.health.busy": "The harbor has kept me up every night lately, Captain, and I have not once complained.",
    "ha.say.health.quiet": "A slow stretch, chéri. My pen has had far too little to do with its evenings.",
    "ha.say.health.none": "Not one entry, Captain. A ledger left untouched this long begins to take it personally.",
    "ha.say.tide.busy": "Your harbor is crowded, Captain. I do enjoy a sea lane with plenty to take.",
    "ha.say.tide.quiet": "Few sails on the water. I can wait, Captain. I am very good at making people come to me.",
    "ha.say.tide.none": "An empty sea. Even I cannot take a ship that never leaves its berth.",
    "ha.say.clock.busy": "Between us, Captain, the late hours are the busy ones. Respectable people, all of them, by daylight.",
    "ha.say.clock.quiet": "A quiet register, my dear. Somebody is spending their evenings elsewhere, and I intend to learn where.",
    "ha.say.clock.none": "Nothing in the book, my dear. Whatever everyone was doing at this hour, they did not do it here.",
    "ha.say.voyages.busy": "Plenty of voyages in the log, Captain. Note which went all the way and which lost their nerve.",
    "ha.say.voyages.quiet": "Few voyages lately, Captain. I have known captains who promised more and lasted less.",
    "ha.say.voyages.none": "No voyages in the log, Captain. I cannot chart where they gave up if nobody so much as cast off.",
    "ha.say.used.busy": "Look where their hands go first, Captain. Customers always reach for what they want most.",
    "ha.say.used.quiet": "Slow trade, Captain. Half my stock has not been touched, and I do not keep goods to be admired.",
    "ha.say.used.none": "Nothing handled at all, Captain. A godown this full should not be this lonely.",
    "ha.say.catches.busy": "Here is where I told them no, darling. Some do keep asking, and I confess I enjoy it.",
    "ha.say.catches.quiet": "Hardly a refusal lately, darling. Everyone has been so well behaved that I am almost bored.",
    "ha.say.catches.none": "Nobody has asked me for anything I had to refuse, darling. I do hope they are saving it up.",
    "ha.say.sittings.busy": "They stay a good long while, Captain. Sound timber and a captain worth keeping both take their time.",
    "ha.say.sittings.quiet": "Short visits, Captain. In and out before the glue has set. I build things to be stayed in.",
    "ha.say.sittings.none": "Nobody sat down at all, Captain. A good bench wants company, and so do I.",
    "ha.say.voices.busy": "We have been talking our heads off, Captain, and I can tell you exactly who never shuts up. It is me.",
    "ha.say.voices.quiet": "A quiet stretch for gossip, Captain. Either everyone is behaving or they have learned to whisper, and I know which I would bet on.",
    "ha.say.voices.none": "Not a word on record, Captain. Buy a girl a drink and I will talk till morning to make up for it.",
    "ha.say.gallery.busy": "They have been looking, Captain, and looking hard. I keep a book on which faces draw the longest stares.",
    "ha.say.gallery.quiet": "Slim pickings for the eye lately, Captain. Even my best cards go unadmired when nobody sits down to play.",
    "ha.say.gallery.none": "Nobody has looked at a thing, Captain. I would give long odds on that lasting once they see what they are missing.",
}

FAMILY = {
    "ha.say.health.busy": "The harbor has been busy every night lately, Captain. The books are full.",
    "ha.say.health.quiet": "A slow stretch, Captain. The ledger has had very little to record.",
    "ha.say.health.none": "Not one entry for these dates, Captain. The page is blank.",
    "ha.say.tide.busy": "Your harbor is crowded, Captain. A busy sea lane is a rich one.",
    "ha.say.tide.quiet": "Few sails on the water, Captain. I can wait. I am patient.",
    "ha.say.tide.none": "An empty sea, Captain. No ship sailed on these days.",
    "ha.say.clock.busy": "Between us, Captain, the late hours are the busy ones. I keep a note of every one.",
    "ha.say.clock.quiet": "A quiet register, my dear. The captains have been busy elsewhere.",
    "ha.say.clock.none": "Nothing in the book for these hours, my dear.",
    "ha.say.voyages.busy": "Plenty of voyages in the log, Captain. Note which finished and which stopped short.",
    "ha.say.voyages.quiet": "Few voyages lately, Captain. The log is thin.",
    "ha.say.voyages.none": "No voyages in the log for these dates, Captain.",
    "ha.say.used.busy": "Look what they use most, Captain. Customers always go for what they want.",
    "ha.say.used.quiet": "Slow trade, Captain. Half the shop has not been used.",
    "ha.say.used.none": "Nothing used at all for these dates, Captain.",
    "ha.say.catches.busy": "Here is where the rules said no, Captain. Some captains keep asking.",
    "ha.say.catches.quiet": "Hardly a refusal lately, Captain. Everyone has kept to the rules.",
    "ha.say.catches.none": "No refusals for these dates, Captain.",
    "ha.say.sittings.busy": "They stay a good long while, Captain. Good work takes time.",
    "ha.say.sittings.quiet": "Short visits, Captain. In and out before the glue has set.",
    "ha.say.sittings.none": "Nobody sat down at all for these dates, Captain.",
    "ha.say.voices.busy": "We have all had plenty to say, Captain, and I can tell you who says the most. It is me.",
    "ha.say.voices.quiet": "A quiet stretch for news, Captain. Hardly a word said.",
    "ha.say.voices.none": "Not a word on record for these dates, Captain.",
    "ha.say.gallery.busy": "Plenty of pictures seen lately, Captain. I keep a book on which ones turn up most.",
    "ha.say.gallery.quiet": "Few pictures seen lately, Captain. The favourites are still the favourites.",
    "ha.say.gallery.none": "No pictures on record yet, Captain. I will open the book the moment one is shown.",
}
