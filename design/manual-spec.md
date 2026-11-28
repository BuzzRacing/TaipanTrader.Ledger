# The Captain's Manual: specification (draft 2, 27 November 2026)

Status: family-screen fixes, the practice process and the M3 screen are built and tested on the PC;
nothing is deployed. Next: the playtest. Draft 2 applies
`design/manual-spec-review.txt`, which Anthony agreed to. No questions are open (section 15).

First build: **one purse lesson (M3)**, playtested before the Market screen is split out.

**Look and feel:** `manual-style.md` is the approved model (27 November) and wins over older wording here.

## 1. What the Manual is

| Layer | Purpose | Length |
|---|---|---|
| **Quick start** | Finish a first month without embarrassment or financial arson | One page, about 5 minutes |
| **Lessons** | Safe practice with real controls and the game's arithmetic | 3 to 6 minutes each |
| **Reference** | Exact explanations to come back to during a game | Searchable, one topic per card |

## 2. Objective (taught early, before any lesson on profit)

The `voyage` chapter explains four different numbers and keeps them apart:

| Number | Meaning |
|---|---|
| Net worth | Silver, bank, fleet and holdings, less debt, plus cargo at what dealers would really pay. Decides the final ranking |
| Cash to act with | What can be spent now |
| Realized trading profit | What sales made over what the cargo cost |
| Commissioned rank | The rank the House has actually received |

A sale can show a profit while the House loses money to interest, wages or other costs. The
`tally` chapter shows how to find that in the Tally Book. The `voyage` chapter also covers
voyage length, final ranking, and what free play carries forward.

## 3. Chapter map (the order a player meets the game)

| # | Chapter id | Covers | Today |
|---|---|---|---|
| 0 | `cover` | Quick start | Written, needs rewrite |
| 1 | `aboard` (new) | Join, Captain and PIN, House identity | Missing |
| 2 | `voyage` (new) | Section 2 | Missing |
| 3 | `port` (new) | Arrival log, Port Business | Missing |
| 4 | `authority` | Declaration, bond, buyout, buyback, bribe | Written |
| 5 | `market` | Sections 9 to 11 | Written, thin. **M3 first** |
| 6 | `money` | Cash, bank, loan, repaying from away, dues, wages | Written |
| 7 | `fleet` | Ships, hold, hull, guns, lay-up, trade-down | Soon |
| 8 | `sail` (new) | Destination, route intelligence, standing orders, Stay, Ready, slipping out | Missing |
| 9 | `storms`, `battles`, `trouble` (new) | Storms, shipwreck, fights, robbery, jail | Soon / missing |
| 10 | `tips`, `late` | Registrar, commissions, ranks, shares, great house, Legends | Soon |
| 11 | `tally` | Tally Book | Soon |

## 4. First trading loop (Quick start)

1. Join: Captain, PIN, House.
2. Read the arrival log, then Port Business.
3. A pending Port Authority decision blocks trading and other port business: settle it first.
4. Market: **empty hold** → go to step 5. Otherwise sell what shows a profit.
5. Make one small purchase of a cargo that "Best known" says pays elsewhere.
6. Money: pay what is due. Bank spare silver.
7. Set sail: read Port intelligence, forecast and danger. Set standing orders.
8. Give orders. The page explains Stay and Ready, when orders can be withdrawn, and when the month advances (in solo play, giving orders may resolve it at once).
9. Arrive, settle the desk, sell, and check what you made.

Exact behaviour of steps 3 and 8 is checked against the engine when the page is written.

## 5. Blocked actions and recovery (reference, starts from what the player sees)

| What you see | Card covers |
|---|---|
| Cargo sealed in bond | Why, and when it can be sold |
| No bank, lender, warehouse or shipyard here | Which ports have it |
| Trade all says no profit known | Known prices, room and silver; drag the bar to buy anyway |
| Everything locked after orders | Withdrawing orders |
| Trading blocked on arrival | The Port Authority decision |
| Collector deadline | Repaying, including from away (fee and possible loss; borrowing is home port only) |
| Bankruptcy, shipwreck, jail | What happens and what can still be done |
| Fleet you cannot afford | Lay-up and trade-down |

## 6. Access

- First build: a **lobby entry and a direct link** to M3. No seat needed.
- Later: every lesson and reference card open without a seat; a Manual entry under Options; contextual help on major screens. A seat only for personal examples.
- The live game carries on while help is open. Help opens separately, so lined-up trades survive, and shows a "new month" notice if the turn advanced.
- This reverses the 21 November decisions. `manual_feed.view` and `.say` change with it.

- **All practice happens on the right-hand page of the Manual**, never on a separate page or window (Anthony,
  27 November). The book opens without a seat; voices still need one.

## 7. Live values and lesson presets

- **Reference cards** show current table values from `/api/info`, as `{placeholders}`.
- **Lessons** use a fixed, labelled preset, so custom settings or a switched-off rule cannot remove what is being taught. Preset source: the Pi's settings.
- **Spoken lines** carry no numbers.
- A switched-off rule hides its reference card (today on the Pi: Cargo Tiers, Under the Counter, Forbidden Cargo).
- The PC's saved settings differ from the Pi's (silk 1,520 against 3,520; loan 3% against 2%). "3% a month as shipped" is wrong on the Pi.
- `tests/manual_test.py` changes its placeholder rule for page text and keeps no-numbers for spoken lines.

## 8. Practice rules

- Never touches the live save, market, journal, ranks, balances or the live game's random sequence.
- Silver in K, M and B, and no Max buttons (they are advanced): the two agreed differences from the game.
- One picture per port: setting sail keeps it, with the panel short; the next port brings a new one as it slides back.
- Looks **like the game** (cards, market row, drag bar, Sell button, purse box): no PRACTICE band, frame
  or watermark (Anthony, 27 November).
- Compact. The persona is shown **large**, flush right and faded to the left, her name in white at the bottom, at each step: a new picture at each port and for the result, and on a tap, from every library
  picture the screen may show (clean and NSFW; Family-friendly screens get clean only).
- Each scenario has a **stable id and rules version** (for M3: `market-m3`, version 1).
- Each attempt fixes the seed **and the game id**. A seed alone is not enough: a new game gets a time-based id that feeds several rolls.
- The rules are fixed. The cargo and its usual price come from the table when an attempt starts and stay with it,
  so an Admin change reaches the next attempt, not the one in hand (Anthony, 27 November).
- Only the lesson's listed moves are accepted; replay length is capped.
- Stateless: the browser sends the moves, the server replays them on a fresh game with `on_event` unset and returns view and grade.
- Practice runs in a **separate process**, because `engine.configure` changes settings shared by the whole process. The game server passes lesson requests to it and never loads a preset itself. If it is down, the lesson says practice is unavailable; the game is unaffected.
- Tests: same moves give the same result from fresh instances; live state, saves, journal and dice unchanged.

## 9. Lesson contract

Learning objective, starting situation, controls allowed, immediate result, grades
(**Good / Risky / Disaster**), persona lines (`open`, `good`, `risky`, `bad`, `nudge`), reset and
retry, completion.

- **Grade the decision**, using only what the player knew and what the lesson teaches. A lucky outcome is not Good; a sound choice that loses is not a Disaster.
- The better move is revealed at the end of the attempt, or on **Show me**.
- Reset restores the opening state. Unlimited retries.
- Completion: one Good attempt plus the lesson's question. Progress is kept on the device.

## 10. M3: the dealers' purse (first build)

### Objective
Predict which part of a sale will be discounted, then sell a large lot without paying for it.

### Preset (market-m3, version 1) and the cargo

| Setting | Value |
|---|---|
| Cargo | Picked at random each attempt (never the last one) from cargo both ports trade and the preset knows |
| Price | The table's usual price for that cargo, the same in both ports |
| Aboard | 0.8 of what the two purses can pay between them, to two leading figures (silk: 2,000) |
| Paid | 0.62 of the usual price, so selling it all in one port still shows a small profit |
| Standing | 50 in both ports (4% margin) |
| Price impact | 0.25 |
| Purse | 0.75 x depth x usual price x port purse size; 35% paid past it |
| Seed / game id | 1860 / `practice-m3-v1` |
| Not in play | Booms, shocks, bans, customs, storms, other Houses' sales |

Both purses start full. The second port's price is shown as known and does not move.

### Flow
1. Scene in Singapore with the picked cargo. As on arriving at any market, the bar starts at the cargo aboard with nothing lined up; purse tags are hidden.
2. **Question:** "Sell all {the lot} here. Which part is paid at the reduced rate?" All of it / **only the silver past the purse** / only the units past the cargo's depth.
3. Bar unlocks with the live total, average, purse tag and "Sell anyway / Keep it" box.
4. Sell any amount, or none. **Sail** (one practice step) to Calcutta.
5. Sell any amount. Result card.

### Numbers (calculated with the game's own sell code)

Silk at a usual price of 4,752 (`tests/practice_test.py`): 2,000 aboard, paid 2,946 each, each purse 5,132,160.

| First + second | Paid | Lost to the purses | Grade |
|---|---|---|---|
| 1,100 + 900 | 8,331,912 | 0 | Good |
| 1,000 + 1,000 | 8,337,302 | 0 | Good |
| 1,255 + 745 | 8,302,204 | 0 | Good |
| 1,300 + 700 | 8,180,529 | 108,159 | Risky |
| 1,500 + 500 | 7,619,158 | 582,460 | Disaster |
| 2,000 + 0 | 6,059,638 | 1,722,460 | Disaster |

Good needs 745 to 1,255 in the first port. The test checks every cargo offered: the split is Good, and one port is a
Disaster that still shows a profit.

### Grades
Share lost = silver lost to the purse ÷ what both sales were worth at dealer prices.

| Grade | Rule |
|---|---|
| Good | The whole lot sold, nothing paid at the reduced rate |
| Risky | Lost more than nothing, up to 5% |
| Disaster | Lost more than 5% |
| Safe, unfinished | Nothing lost, cargo still aboard. Explained, not counted as completion |

Losses count even when cargo is left aboard.

### Result card

- The lesson and its result on one row; a pass is celebrated and says what was learned.
- Sale proceeds, profit and cargo sold on one row.
- One card per port, port to port on one row, silver in K / M / B, the cargo picture large, unframed and flush right.
  The paid / reduced / left-behind bar shows only for a port that ran past its purse.
- What went well, what went badly and the better move washed in jade, oxblood and brass (Art Bible; no pale aqua).
- **Start again** (red) and **Next Chapter** (green, tick) on one row.
- The persona has no frame: full height, flush right, faded to the left.

### Completion
The question answered correctly (retry allowed) and one Good attempt. Show me appears after two
non-Good attempts.

### Persona lines (Lau Siu-wah; house voice, then family)

| Moment | House | Family |
|---|---|---|
| open | "All that cargo and such eager hands. Let's see where you put it, Captain." | "A full hold, Captain. Let's see where you sell it." |
| good | "Neither port left exhausted. A captain who knows when to withdraw." | "Neither port ran dry. Nicely split." |
| risky | "You pushed a little past what they had in the purse, darling. They noticed." | "A little past the dealers' purse. It cost you." |
| bad | "You emptied the whole lot on my poor dealers. They ran out long before you did." | "The whole lot in one port. The dealers ran out of silver." |
| nudge | "Hold some back. The next harbour has a purse of its own." | "Keep some back. The next port has its own purse." |

Spoken lines carry no numbers, in digits or words.

### Shared code for M3
Only the quote, slider and confirm behaviour. The full `web/market.js` split is decided after the playtest.

### First test
Text feedback and persona pictures. Check on a phone and with a keyboard. Voice and sound follow once it teaches well.

## 10b. M2: big orders (built 27 November, Anthony's choice of next lesson)

The Market chapter's first lesson tab; the purse lesson is the second (`/manual/purse` opens it).

| | |
|---|---|
| Objective | Predict what a large buy costs, then fill an order without paying far over the price |
| Opening | Empty hold in Singapore, silver to fill it, a random cargo at the table's usual price |
| Sizes, in the cargo's depth | Hold 4.0, the question 2.0, the least to load 0.75 (silk: 4,800 / 2,400 / 900) |
| Question | Buy 2.0 depths and sell them straight back: what do you get? Nearly all / **about half** / nothing |
| Moves | Buy (as often as liked), Finish |
| Controls | The Market's row: slider, Buy with the sells-back chip, row heat, "Buy anyway / Keep it" |

| Grade | Rule (share = what sells straight back / silver paid) |
|---|---|
| Good | At least 0.75 depths aboard and share above the game's warning line (67%) |
| Safe, unfinished | Share above 67% with less aboard |
| Risky | Share above 50%, up to 67% |
| Disaster | Share 50% or less |

Silk at 3,520 (`tests/practice_test.py`): 300 units 1.07x posted, 92% back; 1,200: 1.17x, 82%; 2,400: 1.30x, 55%;
4,800: 1.56x, 42%. These replace the sample figures in section 11, which used other opening conditions.
Sells back is not a profit forecast, and the result says so.

## 10c. Port Authority: the declaration desk (built 27 November)

| | |
|---|---|
| Objective | Declare a big hold so that no ruling can cost more than the tax |
| Opening | Just arrived in Manila with a random cargo worth about 5M at its usual price; silver aboard a fifth of that |
| Question | Declare nothing and she buys: what does she pay? Its worth / her figure less tax / **the price declared** |
| Move | One declaration: Pay Nothing, Less, Correct or More, or the cargo sealed aboard; then the jail's plea if the fine is big (pay it all, 1 month or 3) |
| Controls | The game's desk (rate badge, her tell, seal box, four buttons, tax due); the worth stays hidden |
| Dice | The game's own desk rolls them. `visit` fixes the officer's mood, her figure and the roll |
| Left out | The crew hiding cargo |
| Cast | Left page and tab: Mevrouw Anneke van der Berg. Desk: Manila's collector. Jail: Manila's warden and cell |
| Faces | By button as at the real desk (Manila has no "sad" picture, so Pay Less shows sly); the ruling uses tax_good / tax_bad |

Grades are for the button, never the dice: **Correct or More: Good. Less: Risky. Nothing: Disaster. Sealed: Safe,
unfinished.**

The result sets all four buttons side by side on that hold: what each costs if she waves it through, on average
(her own chances, `customs_odds`) and at worst. Cost = tax + fine + the value of cargo bought less what she paid.
Over 40 landings for each cargo, Pay Less averaged about 0.97 to 0.99 of Pay Correct (0.91 to 1.33) with a far higher
worst case; Pay Nothing averaged more than five times Correct. The real desk shows no odds or averages. (Those
Pay Less figures were measured in Calcutta, before the lesson moved to Manila.) The worst case is the full fine.

## 10d. Money: the debt clock (built 27 November)

| | |
|---|---|
| Objective | Get the debt under the collectors' line and leave no silver ashore worth stealing |
| Opening | At home in Hong Kong, 1.4 to 1.8 times the collectors' line in debt, grace spent: they call at this month's end. Silver ashore covers the repayment with 2 to 3.5 thief thresholds to spare; a little in the bank |
| Question | What is the line built from? Silver / **ships and standing at home** / cargo |
| Moves | Repay or borrow, deposit or withdraw (as often as liked), then End the month |
| Controls | The game's lender and bank cards: transfer bar, All and half, Repay (whole debt), Bank the rest |
| Month's end | Bank interest, loan interest and the collectors' call by the game's own sums. Thieves are a chance, never rolled |

| Grade | Rule |
|---|---|
| Good | Under the line, and silver ashore at or below the thieves' threshold |
| Risky | Under the line with more silver than that ashore |
| Disaster | Still over the line: the collectors call and home standing falls |

The result sets the month left alone beside the month as played. Persona: Madam Wu Lian.

## 10e. Storms: the weather glass (built 27 November)

| | |
|---|---|
| Objective | Mend the fleet and take the safer course |
| Opening | At home in Hong Kong, three ships at 35 to 60% hull, hold 70 to 90% full. One course into each other sea (Shanghai, Singapore, Calcutta), with fair, squalls and typhoon dealt among them; home waters calm |
| Question | What does a Fair forecast promise? **Right about as often as the glass is accurate** |
| Moves | Repair all (once, the yard's price), pick a course, Set sail |
| Controls | The game's Set sail cards (weather and distance) and Repair all button |
| Result | No storm is rolled. Chance of a storm and of a heavy or savage one for the course taken, and every course as the fleet lay and mended, assuming the forecast holds. Pirates are left out |

| Grade | Rule |
|---|---|
| Good | Mended, and the course with the lowest chance of a heavy or savage storm |
| Risky | One of the two |
| Disaster | Neither |

Persona: Tilly Marsh. When a course is picked, and on the result, she is shown on that sea in its weather
(the Newspaper's weather-glass pictures). With the usual settings the fair course is always the safest.

## 10f. Sea battles: the sighting (built 27 November)

| | |
|---|---|
| Objective | Open with the move that does best against this enemy |
| Opening | One of three sightings: raiders the fleet outguns, raiders asking too much of a thinly armed fleet, the war fleet. The enemy is fixed for each; the fight's luck changes. No lowball price |
| Question | When can you pay them to let you pass? **Only before the first shot** |
| Moves | The battle screen's buttons, round after round until the fight ends. No round clock |
| Controls | The game's enemy bar, fleet panel, four buttons and battle pictures |
| Result | The fight as played, and the sighting fought 150 times for each opening: average, one bad day in ten, how often a ship is lost |

| Grade (of the opening move) | Rule |
|---|---|
| Good | The best average |
| Risky | Anything between |
| Disaster | The worst average, or an opening that loses a ship half the time or more |

The averages count silver, cargo at its usual price, and the fleet's value less repairs. Persona: Powder.

## 10g. Fleet: the yard (built 27 November)

| | |
|---|---|
| Objective | Carry the next run, with the guns asked for, at the lowest wage bill |
| Opening | At home with five merchantmen (junks, lorchas, barques, a clipper), one to three guns each, silver for more guns. The run is 40 to 62% of the fleet's hold and asks 10 to 14 guns |
| Question | What does a ship laid up at home cost? **A quarter of her wage** |
| Moves | Lay up, Call back, + Gun, − Gun, then Settle the month |
| Controls | The Captain's screen's ship cards, laid-up list and yard buttons |
| Result | Wage bill and the year's saving, hold and guns, each ship beside the cheapest fit |

| Grade | Rule |
|---|---|
| Good | Carries the run and the guns for no more than 5% above the cheapest fit |
| Risky | Carries both, for more |
| Disaster | Short of hold or guns |

Persona: Tang Wai-lin.

## 10h. Tips and booms: the hot tip (built 27 November)

| | |
|---|---|
| Objective | Turn a hot tip into profit before the boom ends |
| Opening | At home with an empty hold and silver. The Registrar tips a boom in one port next month; the tipped cargo is cheap at home. Three courses: the tipped port, a port paying 30% over usual today, and a third |
| Question | How long will the boom last? **Nobody says** |
| Moves | Buy on the Market row, Wait a month (up to twice), pick a course, Set sail |
| Controls | The game's pinned hot tip, Market row and bar, Set sail cards |
| Result | Paid, sale and profit as the boom fell out; the chance it is still on when sailing at once, a month late, two late; the best single load |

| Grade (the move, not the luck) | Rule |
|---|---|
| Good | Sailed at once to the tipped port with a load earning at least 80% of the best load's profit |
| Risky | Sailed to the tipped port late, or with a poor load |
| Disaster | Sailed elsewhere, or bought nothing |

Persona: the Registrar. Cargo is picked as in the Market lessons.

## 10i. Late game: the patron's shares (built 27 November)

| | |
|---|---|
| Objective | Place the earned shares where they save the most tax in a year |
| Opening | A Senior Merchant to Taipan with that rank's shares, the home port and five taxed ports, each with a year's landed cargo. Another house holds some of each. Home lands the most and charges nothing; the dearest rate is never the biggest bill; the biggest bill cannot take every share |
| Question | How does a house come by port shares? **One with each promotion** |
| Moves | Place, Take back, then Seal the placements |
| Controls | The Captain's screen's share cards |
| Result | Tax saved a year against the best placing, and each port's bill, shares and best shares |

| Grade | Rule |
|---|---|
| Good | Saves at least 95% of the best |
| Risky | At least 60% |
| Disaster | Less |

Persona: the Mayor. The great house and commissions are on the left page only.

## 10j. The Ledger: the leak (built 27 November)

A chapter of its own, between Late game and The Tally, taught by the bookkeeper.

| | |
|---|---|
| Objective | Find the biggest cost in a year's books and choose its remedy |
| Opening | A year written into a throwaway house's books by the game's own pen: sales, cargo cost, harbour dues and four other costs, one far above the rest |
| Question | What does net worth count? **All the house owns, less all it owes** |
| Moves | One remedy, then Carry it out |
| Controls | The Accounting Ledger's balance sheet, profit and loss tables and waterfall |
| Result | Each remedy beside the cost it answers |

| Grade | Rule |
|---|---|
| Good | The remedy for the biggest cost |
| Risky | The remedy for the second |
| Disaster | Either of the others |

## 10k. The Tally: the runs (built 27 November)

| | |
|---|---|
| Objective | Back the run that earns most each voyage |
| Opening | A made-up record of four runs. Another run leads on total profit (sailed most often), one on the best single voyage (with losses) and one on sales (thinly paid) |
| Question | What does the Tally Book read? **The whole game's journal** |
| Moves | Back one run, then Settle the bet |
| Controls | The Tally Book's figure cards, panels and bars; the runs as Market rows |
| Result | Profit a voyage for all four |

| Grade | Rule |
|---|---|
| Good | The best profit a voyage |
| Risky | The second (the run sailed most often) |
| Disaster | Either of the others |

Persona: Fan-Tan Bella. With this, every chapter has its lesson.

## 10l. Start here: the voyage chart (built 27 November)

The cover's right page has no practice of its own: Roxana's welcome, one button (Start or Continue) into the first
lesson not yet passed, the ten chapters with their teacher, difficulty and state, a count of the eleven lessons and,
when all are passed, a celebration. Passes are the lessons' own notes in this browser, so they do not follow a captain
between devices. The last lesson's Next Chapter comes back here.

## 10m. Fair winds (built 27 November)

The last tab. Roxana wishes a new captain good luck and good fortune; one button leads to "/", the game's join screen
(**Register your House**), or reads **Back to your ship** for a captain who already has a seat. No practice.

## 11. Rest of the Market (after the playtest)

| Lesson | Objective | Main correction in draft 2 |
|---|---|---|
| M1 First trade | Buy and sell; read price, margin, profit | Include an empty-hold start |
| M2 Big orders | Predict a large buy | The sell-back warning and a destination profit forecast measure different things. Sample figures use a practice opening quote of 3,520: 300 units average 1.07x and sell back 92%; 1,200: 1.17x, 74%; 2,400: 1.30x, 51%; 4,800: 1.56x, 40% |
| M4 Where to sell | Choose a destination from what you know | An old tip can pay; grade the choice |
| M5 Booms, gluts, bans | Time a boom | Grade the timing decision, not the dice |
| M6 Quick buttons | Know what each does | See below |
| M7 Storage and lots | Warehouse, rot, private lot, sealed cargo | Warehouse controls are on the Port tab |
| M8 Final exam | One port, two months | Grade on stated objectives, or improvement over doing nothing, not share of net worth. Selling at once can be right when cash is needed |

**M6, exact behaviour:**
- Row **Trade all**: sells the unsealed units; with none to sell, buys the estimated break-even quantity, which depends on known prices, room and silver.
- **Trade all cargo** with nothing lined up: sells only unsealed hold cargo that this port trades.
- With orders lined up: sales go first, then buys. It stops at the first failed trade; earlier trades stay done.
- **Cancel** clears pending selections.

### Reference checklist
Price, margin, standing; price impact, depth, average, amber and red, sells-back, confirm boxes;
dealers' purse; your price push fading and prices drifting; trade bar and quick buttons; paid
average and profit chip; Market's Best known, Set sail's Port intelligence, trade run, Registrar
and hot tips (the separate Price Book tab was removed); Market pulse; booms, crashes, gluts,
shortages, wild runs; bans, contraband, forbidden cargo, sealed bond; standing earned and lost;
private lots; warehouses; perishables; commissions; storm, plunder, seizure, robbery; Cargo
Tiers and Under the Counter when on; how net worth values cargo.

## 12. What past games show

From a helper's read of the 24 November Pi backup (16 played games, one human, mostly older
rules). **The totals have not been independently verified.** They say nothing about intent.

| Pattern | Evidence | Lesson |
|---|---|---|
| Selling past the purse | 198 sales; one lot about 35.6M instead of 77.9M | M3 |
| Round trips in one visit | 34.8M bought, 13.6M back | M1, M2 |
| Very large buys | 44% of buys moved price 1.5x or more | M2 |
| Boom held, not sold | 7 of 137 sold none | M5 |
| Rot | About 73M of cost rotted in one game | M7 |
| Declared nothing, lost cargo | 2,500 tea worth 6.3M | Port Authority |

## 13. Look, pictures, sound, voice, rating

**Art bible** (`web/art-bible.js`, theme in `config.py`): night #15100c, lacquer #2a1b14, oxblood
#7b2428, brass #c9a34e, jade #2f6b5a, ivory #f1e3c5. Uncial Antiqua, MedievalSharp, Alegreya,
Almendra SC. One dominant light, photoreal, adults 25+, 1860 dress, no text in pictures. Markets
and rules screens use tier I (Smolder).

**Pictures:** library first through `Media.*`; missing ones queued through the game's image
generator, tagged `manual`. The local library has 7 NSFW and 2 clean Comprador stills (clean ones
are portraits) and no marijuana cargo still. Check the Pi's library.

**Sound:** load `audio.js` and `soundscape.js` in `manual.html`; call `Soundscape.acted` / `.ran`
from practice results; button ticks are automatic.

**Voice:** the player's switch, default off. Add the new moments to `manual_text.MOMENTS` and
`SPEAKER`. Clips are generated on first listen and cached.

**Clean or NSFW:** the device's Family-friendly option, or the table rating, which locks it. Not
stored per captain. Fix before M3:
1. `/api/manual` ignores `family=1`, so family screens get unclean cargo names in tables.
2. `manual_feed.say` picks clean wording first, but removes the name-cleaned alternate clip. Use it as the main clip when present.
3. The page does not react when the rating changes.
4. Persona pictures lack the shared fallback for clips and "Images only".
5. The Manual force-unmutes voice, which would override the mixer.

Endpoint tests cover device-level and table-level Family rules for text, cargo names, art and
voice, including a change while the Manual is open.

## 14. Playtest and build order

**First playtest.** A new player, unprompted: finds Market help; predicts which part of a sale is
discounted; tries two approaches; explains the payout difference. Reset and replay of the same
moves gives the same result. What they needed shapes the shared Market UI and later lessons.

**Later acceptance:** completes a first month; predicts a large buy; picks a safe declaration;
says why debt is getting dangerous; readies a ship and orders; finds an explanation during play
in under 15 seconds.

**Build order** (each step starts with Anthony's go-ahead if anything new comes up):
1. Decisions (done).
2. Family-screen fixes and their tests (done).
3. Practice process (`practice.py`), its route (`/api/manual/practice`), the M3 preset (`presets/`) and safety
   tests (done on the PC). The game server starts and restarts it on a free port (`practice_runner.py`);
   a fixed neighbouring port collided with another program on the Pi.
4. M3 on the right-hand page of the Manual's Market chapter (`/manual/purse` opens there): text feedback,
   lobby entry, direct link; phone-width and keyboard check
   (done on the PC; not yet tried on a real phone). Trade sums shared in `web/market-trade.js`.
5. Playtest. **Review with Anthony.**
6. Add M3 voice, art and sound.
7. Decide the Market split; remaining lessons and chapters.

## 15. Decisions

Agreed 27 November: Pi settings as the lesson preset; M3 opens from the lobby without a seat; the
live game carries on with a "new month" notice; no voice or art in the first test; practice runs in
a separate process (one extra Python process on the Pi, in exchange for complete isolation); spoken
lines carry no numbers.

## Sources checked for the M3 numbers

Settings: `D:\SeaTrader_PiBackup\2026-11-27_0148\config\settings.json`. Its cargo bases and
depths, port factors, purse sizes, tax rates, price impact, loan rate and published market values
matched the running Pi on 27 November. Purse depth and reduced rate beyond those come from the
backup. Code: the workspace `engine.py` (`quote`, `_act_sell`, `_purse_pay`), which may differ from
the code on the Pi.
