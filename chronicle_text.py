"""Wording for the Voyage Chronicle's page (web/chronicle.js; figures from chronicle.py; 28 Nov 2026). Merged
into strings.EN at import, so every line can be edited in Admin > Language & Text. Group "chron".

Most of these are the page's own headings, labels and plain facts: nobody speaks them. The women's lines are
the banks at the bottom: chron.say.<place>.<mood>.<n>, shown on the page as a quotation (never read aloud),
written in the house voice (house_voice.HOUSE_STYLE) with a clean version in FAMILY. The page picks one per
house from the bank that matches what really happened (web/chronicle.js said()), so a line may only claim what
its mood guarantees. The moneylender never names herself: Admin > Brand can cast someone else in the part.
"""

EN = {
    "chron.open": "Voyage Chronicle (preview)",
    "chron.title": "The Voyage Chronicle",
    "chron.cover_name": "{name} {epithet}",
    "chron.cover_house": "House of {firm}",
    "chron.cover_span": "{first} to {last} · finished in place {place} of {n}",
    "chron.cover_span_home": "{port} · {first} to {last} · finished in place {place} of {n}",
    "chron.cover_alone": "{first} to {last}",
    "chron.cover_alone_home": "{port} · {first} to {last}",
    "chron.scroll": "Scroll to read your voyage",
    "chron.loading": "Binding your Chronicle…",
    "chron.none": "The Chronicle opens when the books are closed.",
    "chron.failed": "The Chronicle could not be drawn.",
    "chron.back": "Back to the harbour",
    "chron.houses": "Whose voyage",
    "chron.next_house": "Read next: {firm}",
    "chron.closed": "The books are closed",
    "chron.starring": "Starring", "chron.finale_house": "The House of {firm} · {first} to {last}",
    "chron.chapter": "Chapter {n}",

    "chron.breath": "Your voyage in one breath",
    "chron.months": "Months at sea", "chron.voyages": "Passages", "chron.ports": "Ports", "chron.trades": "Bargains",
    "chron.start": "You sailed out with", "chron.worth": "You came home worth",
    "chron.win_rate": "Sales at a profit", "chron.score": "Trade score", "chron.won_share": "Battles won",
    "chron.of": "{n} of {total}",

    "chron.fortune": "The fortune of the house",
    "chron.keep": "keep scrolling",
    "chron.beat.start": "The books open", "chron.beat.start.d": "Worth {worth} on the first morning.",
    "chron.beat.debt_free": "Debt cleared", "chron.beat.debt_free.d": "Nothing owed to the moneylender. Worth {worth}.",
    "chron.beat.night": "The worst month", "chron.beat.night.d": "The month that cost you most.",
    "chron.beat.sale": "The Golden Sale", "chron.beat.sale.d": "{qty} {good} sold in {port} for {profit} profit.",
    "chron.beat.peak": "The crest", "chron.beat.peak.d": "The fortune at its height: {worth}.",
    "chron.beat.end": "The books close", "chron.beat.end.d": "Home worth {worth}.",

    "chron.race": "The race of the houses",
    "chron.play": "Play", "chron.pause": "Pause", "chron.month": "Month",
    "chron.race_chart": "Worth through the voyage",

    "chron.passages": "Where the wind took you",
    "chron.passages_lede": "{n} passages, drawn on your own chart.",
    "chron.chart": "Your sea chart",
    "chron.chart_sub": "The thicker the line, the more often you sailed it. The wider the ring, the more often you called.",
    "chron.calls": "{n} calls", "chron.times": "{n} times", "chron.route": "{from} → {to}",
    "chron.runs": "Your favourite runs", "chron.runs_sub": "Times sailed",
    "chron.weather": "Foul weather", "chron.weather_sub": "{storms} storms and {typhoons} typhoons",
    "chron.storms": "Storms", "chron.typhoons": "Typhoons",
    "chron.heat": "When you called, and where", "chron.heat_sub": "The brighter the square, the more calls",

    "chron.golden": "The Golden Sale",
    "chron.golden_line": "{qty} {good} · sold in {port} · {date}",
    "chron.profit": "profit", "chron.profit_pct": "profit · up {pct}",
    "chron.price": "The price of {good} in {port}", "chron.price_sub": "Month by month around your sale",
    "chron.bought": "You bought", "chron.sold": "You sold", "chron.bought_in": "Bought in {port}, {date}, at {unit} each.",

    "chron.purse": "What filled the purse",
    "chron.donut": "Profit by cargo", "chron.donut_sub": "The cargoes that paid",
    "chron.league": "The cargo league", "chron.league_sub": "Your biggest earners",
    "chron.flow": "Where the silver flowed", "chron.flow_sub": "From cargo to the port that paid for it",
    "chron.profit_word": "profit",

    "chron.night": "The worst month",
    "chron.night.typhoon": "A typhoon found you.", "chron.night.storm": "A storm found you.",
    "chron.night.wreck": "The sea took the whole fleet.", "chron.night.seized": "The authorities took your cargo.",
    "chron.night.robbed": "Thieves found your silver.", "chron.night.plundered": "Pirates stripped your holds.",
    "chron.night.battle": "A sea fight went against you.", "chron.night.sunk_cargo": "Cargo went to the bottom.",
    "chron.night.ship_lost": "You lost a ship.", "chron.night.bankrupt": "The moneylender took everything.",
    "chron.night_port": "The port in question: {port}.",
    "chron.lost": "Lost", "chron.ships_lost": "Ships lost", "chron.none_lost": "None",
    "chron.worth_month": "Your worth that month", "chron.from_to": "{before} to {after}",
    "chron.recovered": "Back above that in {n} months.", "chron.recovered_one": "Back above that the very next month.",
    "chron.never_back": "The house never climbed back that high.",
    "chron.fall": "The month and what followed", "chron.fall_sub": "Net worth",

    "chron.climb": "How high you climbed",
    "chron.climb_lede": "{n} of {total} ranks reached.",
    "chron.ahead": "Still ahead · {worth}", "chron.passed": "Not held",
    "chron.rank_months": "Months at each rank", "chron.rank_months_sub": "How long each step held you",
    "chron.not_yet": "not held",
    "chron.fleet": "Your fleet", "chron.fleet_sub": "Ships and hold at the end of each period",
    "chron.ships": "Ships", "chron.hold": "Hold (hundreds)",

    "chron.guns": "Powder and prizes",
    "chron.battles": "{n} sea battles", "chron.battles_sub": "How they ended",
    "chron.result.won": "Won", "chron.result.fought": "Fought", "chron.result.escaped": "Escaped",
    "chron.result.broke_off": "Broke off", "chron.result.ransomed": "Ransomed", "chron.result.spared": "Spared",
    "chron.result.retreated": "Retreated", "chron.result.paid": "Paid off", "chron.result.plundered": "Plundered",
    "chron.result.sunk": "Ships lost",
    "chron.gunnery": "Gunnery", "chron.shots": "Shots that struck home", "chron.sunk": "{n} enemy ships sunk",
    "chron.booty": "Prize money", "chron.every_fight": "Every fight",
    "chron.every_fight_sub": "Ships you faced against the prize money. Bigger circles sank more.",
    "chron.faced": "Ships faced", "chron.prize": "Prize", "chron.pirates": "Pirates", "chron.war_fleet": "A war fleet",

    "chron.trade": "How you traded",
    "chron.wins": "Sales that paid and sales that didn't", "chron.won_sales": "At a profit", "chron.lost_sales": "At a loss",
    "chron.spread": "How big were your profits?", "chron.spread_sub": "The spread of your paying sales",
    "chron.spread_axis": "Profit per sale", "chron.you": "You", "chron.rivals": "Rivals", "chron.sales": "sales",
    "chron.rings": "Your trading, in rings", "chron.rings_sub": "Cargo, then the port where you sold it",

    "chron.crown": "What they took from you",
    "chron.water": "What trade left you", "chron.water_sub": "Trading gains and other income, less the costs. Ships and unsold cargo are not counted.",
    "chron.gross": "Gains", "chron.kept": "Left to you",
    "chron.gain": "Trading", "chron.income.prizes": "Prize money", "chron.income.commissions": "Commissions",
    "chron.income.bank_interest": "Bank interest",
    "chron.cost.customs": "Customs", "chron.cost.seized": "Seizures", "chron.cost.interest": "Loan interest",
    "chron.cost.protection": "Protection", "chron.cost.mayor": "Mayor's dues", "chron.cost.robbery": "Robbery",
    "chron.cost.upkeep": "Upkeep", "chron.cost.perils": "Perils",
    "chron.takers": "Who got it", "chron.desk": "The Port Authority saw you {n} times and caught you {caught}.",

    "chron.honours": "Honours of the voyage",
    "chron.compare": "House against house", "chron.compare_sub": "Counts for the voyage",
    "chron.final": "Final worth", "chron.battles_won": "Battles won",

    # ---- Roxana Cama (narrator), the voyage in one breath: grew rich / came out ahead / did not ---
    "chron.say.breath.rich.0": "I wrote down every month of it, Captain. By the end I was pressing so hard on the pen I nearly went through the page.",
    "chron.say.breath.rich.1": "The black log has seen plenty of captains swell. Very few of them did it this handsomely.",
    "chron.say.breath.up.0": "You came home with more than you took out, Captain. I've known that to be the whole of a good night.",
    "chron.say.breath.up.1": "A respectable voyage. Don't pull that face, darling. Respectable is what I call you when others are listening.",
    "chron.say.breath.thin.0": "You came home no richer, Captain. I've written it down gently, and I'm not gentle with everyone.",
    "chron.say.breath.thin.1": "The figures are modest. The stamina, I noticed, was not. Take me out again, darling.",

    # ---- Fan-Tan Bella (bookmaker), the race: first / last / between -----------------------------
    "chron.say.race.first.0": "First past the post, darling. I had money on you, and I do so enjoy being satisfied.",
    "chron.say.race.first.1": "I chalked you at the top of my board. Now come and see what else I've been keeping odds on.",
    "chron.say.race.last.0": "Last on my board, sweetheart. Never mind. Long odds are the only ones that make my pulse jump.",
    "chron.say.race.last.1": "You brought up the rear, and very prettily. I'd back you again, for a small private consideration.",
    "chron.say.race.mid.0": "Neither first nor last, darling. Right in the middle of the crush, where a girl can feel the whole race.",
    "chron.say.race.mid.1": "Somebody finished above you, Captain. I could tell you what they did differently, if you asked me nicely.",

    # ---- Lau Siu-wah (comprador), the Golden Sale ------------------------------------------------
    "chron.say.golden.any.0": "That {good} in {port}, Captain. I've watched a great many deals close, and that one made me drop an abacus bead.",
    "chron.say.golden.any.1": "Every price is fair, darling, if you know exactly when to let go. In {port} your timing was exquisite.",

    # ---- Madam Wu (lender), the worst month: climbed back / never did / the books only -----------
    "chron.say.night.back.0": "You went down hard, darling, and got up again. I do admire a borrower with that sort of recovery.",
    "chron.say.night.back.1": "A cruel month. Yet back you rose, Captain, and I confess I watched every inch of it.",
    "chron.say.night.never.0": "You never reached quite those heights again, darling. Come and sit by me. I have a gentle rate for sore captains.",
    "chron.say.night.never.1": "Some nights take more than they should, Captain. My door stays unlatched for exactly that sort.",
    "chron.say.night.any.0": "Losses are only interest the sea collects, darling. She's greedier than I am, and far less tender about it.",
    "chron.say.night.any.1": "I have the figure for that month, Captain. We needn't look at it together. Unless you want to be comforted.",

    # ---- Powder O'Rourke (bosun), the guns: won half or more / fewer ------------------------------
    "chron.say.guns.good.0": "Now that's what I call keeping a girl's cannons warm! You fired like you meant it, Captain!",
    "chron.say.guns.good.1": "Saints preserve us, what a broadside you've got! My gun crews are still fanning themselves.",
    "chron.say.guns.rough.0": "We didn't win them all, Captain, but by God we went off with a bang. We'll work on your aim, you and me, somewhere dark.",
    "chron.say.guns.rough.1": "Plenty of smoke, and not always where you pointed it! Never mind, love. Powder forgives an eager gunner.",

    # ---- Inspector Vane (customs): caught / seen and never caught / never seen -------------------
    "chron.say.crown.caught.0": "I had my hands in your hold, Captain, and found what you bloody well swore wasn't there.",
    "chron.say.crown.caught.1": "Caught with your manifest down, you shameless bastard. I'd be lying if I said I didn't enjoy it.",
    "chron.say.crown.clean.0": "I searched you thoroughly and never caught a damned thing. Either you're clean or you're very, very good. Both annoy me.",
    "chron.say.crown.clean.1": "Not once did I catch you, Captain. I'll want to go over every inch again, purely for the bloody paperwork.",
    "chron.say.crown.unseen.0": "You never came to my desk, you slippery sod. A woman begins to take that personally.",
    "chron.say.crown.unseen.1": "Not a single inspection between us. What a waste of a perfectly good boarding hook.",

    # ---- Mrs. Marlowe (taxlady), home again: first / not first / sailing alone --------------------
    "chron.say.close.first.0": "Welcome home, Captain. First on the register, and I wrote your name with a little flourish. Don't tell the others.",
    "chron.say.close.first.1": "The whole wharf is talking, darling. I started it. Come in and give me something more to tell them.",
    "chron.say.close.other.0": "Welcome home, Captain. Someone else heads the register, but I know who I was watching the harbour for.",
    "chron.say.close.other.1": "Home again. I could tell you what the other houses are saying, if you'd shut that door behind you.",
    "chron.say.close.alone.0": "Welcome home, Captain. It's all written down, including the parts you'd only tell a widow.",
    "chron.say.close.alone.1": "Home at last, darling. One house on my register and all my attention. Make the most of it.",

    # ---- beside the worth curve: one line per moment ----------------------------------------------
    "chron.say.beat.start.0": "Every captain starts small, darling. I like to be there to watch what grows.",
    "chron.say.beat.start.1": "A hopeful face and a light purse. I've financed worse, and enjoyed it less.",
    "chron.say.beat.debt_free.0": "Paid in full. The bank thanks you for your custom, and I rather miss having a hold on you.",
    "chron.say.beat.debt_free.1": "Nothing owing, Captain. A balance that clean makes me want to take my gloves off.",
    "chron.say.beat.night.0": "I wrote that page in pencil, Captain. I hoped you'd give me a reason to rub it out.",
    "chron.say.beat.night.1": "A black entry. I stayed up late with it, and I'd rather have stayed up with you.",
    "chron.say.beat.sale.0": "Bought with a cool head and sold with a warm one. That's how I like a deal handled.",
    "chron.say.beat.sale.1": "Such a fat margin, Captain. I could stroke that ledger line all evening.",
    "chron.say.beat.peak.0": "That's your high water mark, darling. I do love catching someone at their very peak.",
    "chron.say.beat.peak.1": "Look how high you stood, Captain. My odds blushed.",
    "chron.say.beat.end.0": "Books closed, Captain. Mine can always be opened again for the right visitor.",
    "chron.say.beat.end.1": "That's the last entry. Now come ashore and tell me what you left out.",
}

FAMILY = {
    "chron.say.breath.rich.0": "I wrote down every month of it, Captain. By the end I was running out of room for the noughts.",
    "chron.say.breath.rich.1": "The black log has seen plenty of captains prosper. Very few of them did it this handsomely.",
    "chron.say.breath.up.0": "You came home with more than you took out, Captain. Many do not manage that much.",
    "chron.say.breath.up.1": "A respectable voyage. Don't pull that face. I seldom use the word.",
    "chron.say.breath.thin.0": "You came home no richer, Captain. I've written it down gently, and I'm not gentle with everyone.",
    "chron.say.breath.thin.1": "The figures are modest. The persistence was not. Take me out again.",

    "chron.say.race.first.0": "First past the post, Captain. I had money on you, and I do enjoy being right.",
    "chron.say.race.first.1": "I chalked you at the top of my board, and there you stayed to be admired.",
    "chron.say.race.last.0": "Last on my board, Captain. Never mind. Long odds make the best stories.",
    "chron.say.race.last.1": "You brought up the rear, and very gracefully. I'd still take your wager.",
    "chron.say.race.mid.0": "Neither first nor last, Captain. Right in the thick of it, where the race is most fun.",
    "chron.say.race.mid.1": "Somebody finished above you, Captain. Next voyage, make them nervous.",

    "chron.say.golden.any.0": "That {good} in {port}, Captain. I've watched a great many deals close, and that one made me drop an abacus bead.",
    "chron.say.golden.any.1": "Every price is fair if you know exactly when to sell. In {port} your timing was perfect.",

    "chron.say.night.back.0": "You went down hard, Captain, and got up again. I admire a borrower who recovers.",
    "chron.say.night.back.1": "A cruel month. Yet back you rose, and I watched every step of it.",
    "chron.say.night.never.0": "You never reached quite those heights again, Captain. Sit by me. I have tea and a fair rate.",
    "chron.say.night.never.1": "Some nights take more than they should, Captain. My door stays open for exactly that.",
    "chron.say.night.any.0": "Losses are only interest the sea collects, Captain. She's greedier than I am.",
    "chron.say.night.any.1": "I have the figure for that month, Captain. We needn't look at it together.",

    "chron.say.guns.good.0": "Now that's what I call keeping the cannons warm! You fired like you meant it, Captain!",
    "chron.say.guns.good.1": "Saints preserve us, what a broadside you've got! My gun crews are still cheering.",
    "chron.say.guns.rough.0": "We didn't win them all, Captain, but by God we went off with a bang. We'll work on your aim.",
    "chron.say.guns.rough.1": "Plenty of smoke, and not always where you pointed it! Never mind. Powder likes an eager gunner.",

    "chron.say.crown.caught.0": "I opened your hold, Captain, and found exactly what you swore wasn't there.",
    "chron.say.crown.caught.1": "Caught holding the wrong manifest. I'd be lying if I said I didn't enjoy it.",
    "chron.say.crown.clean.0": "I searched thoroughly and never caught a thing. Either you're honest or you're very good. Both annoy me.",
    "chron.say.crown.clean.1": "Not once did I catch you, Captain. I'll be checking the paperwork again.",
    "chron.say.crown.unseen.0": "You never once came to my desk, Captain. I'm starting to take that personally.",
    "chron.say.crown.unseen.1": "Not a single inspection between us. What a waste of a perfectly good boarding hook.",

    "chron.say.close.first.0": "Welcome home, Captain. First on the register, and I wrote your name with a little flourish. Don't tell the others.",
    "chron.say.close.first.1": "The whole wharf is talking, Captain. I started it. Come in and give me something more to tell them.",
    "chron.say.close.other.0": "Welcome home, Captain. Someone else heads the register, but I was watching the harbour for you.",
    "chron.say.close.other.1": "Home again. I could tell you what the other houses are saying, if you'd shut that door.",
    "chron.say.close.alone.0": "Welcome home, Captain. It's all written down.",
    "chron.say.close.alone.1": "Home at last. One house on my register and all my attention.",

    "chron.say.beat.start.0": "Every captain starts small. I like to watch what grows.",
    "chron.say.beat.start.1": "A hopeful face and a light purse. I've financed worse.",
    "chron.say.beat.debt_free.0": "Paid in full. The bank thanks you for your custom, and for your caution.",
    "chron.say.beat.debt_free.1": "Nothing owing, Captain. A balance that clean is a rare pleasure.",
    "chron.say.beat.night.0": "I wrote that page in pencil, Captain. I hoped I might rub it out.",
    "chron.say.beat.night.1": "A black entry. I stayed up late with that one.",
    "chron.say.beat.sale.0": "Bought with a cool head and sold at the right moment. That's how a deal is done.",
    "chron.say.beat.sale.1": "Such a fine margin, Captain. I could read that ledger line all evening.",
    "chron.say.beat.peak.0": "That's your high water mark, Captain. I'm glad I was there to see it.",
    "chron.say.beat.peak.1": "Look how high you stood, Captain. Even my odds were impressed.",
    "chron.say.beat.end.0": "Books closed, Captain. Mine can always be opened again.",
    "chron.say.beat.end.1": "That's the last entry. Now come ashore and tell me what you left out.",
}
