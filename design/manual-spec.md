# The Captain's Manual: specification (draft 2, 27 November 2026)

Status: family-screen fixes, the practice process and the M3 screen are built and tested on the PC;
nothing is deployed. Next: the playtest. Draft 2 applies
`design/manual-spec-review.txt`, which Anthony agreed to. No questions are open (section 15).

First build: **one purse lesson (M3)**, playtested before the Market screen is split out.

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
- Looks **exactly like the game** (cards, market row, drag bar, Sell button, purse box): no PRACTICE band, frame
  or watermark (Anthony, 27 November).
- Compact. The persona is shown **large**, flush right and faded to the left, her name in white at the bottom, at each step: a new picture each time and on a tap, from every library
  picture the screen may show (clean and NSFW; Family-friendly screens get clean only).
- Each scenario has a **stable id and rules version** (for M3: `market-m3`, version 1).
- Each attempt fixes the seed **and the game id**. A seed alone is not enough: a new game gets a time-based id that feeds several rolls.
- The preset is fixed, so an Admin change during an attempt does not affect it.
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

### Preset (market-m3, version 1)

| Setting | Value |
|---|---|
| Cargo | Silk, base 3,520, depth 1,200 |
| Aboard | 2,000 units, paid 3,000 each |
| Standing | 50 in both ports (4% margin) |
| Price impact | 0.25 |
| Purse | 0.75 × depth × usual price × port purse size; 35% paid past it |
| Seed / game id | 1860 / `practice-m3-v1` |
| Not in play | Booms, shocks, bans, customs, storms, other Houses' sales |

| Port | Role | Opening price | Port factor | Purse size | Purse this month |
|---|---|---|---|---|---|
| Singapore | First sale | 4,752 | 1.35 | 1.2 | 5,132,160 |
| Calcutta | Second sale | 4,576 | 1.3 | 1.2 | 4,942,080 |

Both purses start full. The Calcutta price is shown as known and does not move.

### Flow
1. Scene in Singapore. The bar starts lined up at 2,000; purse tags are hidden.
2. **Question:** "Sell all 2,000 here. Which part is paid at the reduced rate?" All of it / **only the silver past the purse** / only the units past 1,200.
3. Bar unlocks with the live total, average, purse tag and "Sell anyway / Keep it" box.
4. Sell any amount, or none. **Sail** (one practice step) to Calcutta.
5. Sell any amount. Result card.

### Numbers (calculated with the game's own sell code)

| Plan (Singapore + Calcutta) | Paid | Lost to the purse | Profit | Grade |
|---|---|---|---|---|
| 1,100 + 900 | 8,191,853 | 0 | +2,191,853 | Good |
| 1,000 + 1,000 | 8,182,907 | 0 | +2,182,907 | Good |
| 1,255 + 745 | 8,184,785 | 0 | +2,184,785 | Good (edge) |
| 1,300 + 700 | 8,069,783 | 108,159 (1.3%) | +2,069,783 | Risky |
| 700 + 1,300 | 7,988,293 | 104,153 (1.3%) | +1,988,293 | Risky |
| 1,500 + 500 | 7,538,663 | 582,460 (7.2%) | +1,538,663 | Disaster |
| 2,000 in Singapore | 6,059,638 | 1,722,460 (22.1%) | +59,638 | Disaster |
| 2,000 in Calcutta | 5,835,207 | 1,658,665 (22.1%) | −164,793 | Disaster |

- Any Singapore sale from **745 to 1,255** leaves a remainder that fits both purses.
- The Singapore dump in detail: worth 7,782,098 at dealer prices; 5,132,160 paid in full; the other 2,649,938 paid at 35%.
- Dumping all 2,000 in one port stays above the 60% line, so it costs **no standing** here (draft 1 said otherwise).
- The teaching moment: the Singapore dump still shows a profit, while leaving about 2.1M behind.

### Grades
Share lost = silver lost to the purse ÷ what both sales were worth at dealer prices.

| Grade | Rule |
|---|---|
| Good | All 2,000 sold, nothing paid at the reduced rate |
| Risky | Lost more than nothing, up to 5% |
| Disaster | Lost more than 5% |
| Safe, unfinished | Nothing lost, cargo still aboard. Explained, not counted as completion |

Losses count even when cargo is left aboard.

### Result card
What each port paid; the full-price and reduced portions as a split bar; what went well; what
went badly; the better move (revealed now). A footnote says that in a live game the purse is
**shared by every House** for that cargo and port, is set for the month (selling into a boom does
not shrink that month's limit), refills monthly, and that sailing takes a month with its own risks.

### Completion
The question answered correctly (retry allowed) and one Good attempt. Show me appears after two
non-Good attempts.

### Persona lines (Lau Siu-wah; house voice, then family)

| Moment | House | Family |
|---|---|---|
| open | "All that silk and such eager hands. Let's see where you put it, Captain." | "A hold full of silk, Captain. Let's see where you sell it." |
| good | "Neither port left exhausted. A captain who knows when to withdraw." | "Neither port ran dry. Nicely split." |
| risky | "You pushed a little past what they had in the purse, darling. They noticed." | "A little past the dealers' purse. It cost you." |
| bad | "You emptied the whole lot on my poor dealers. They ran out long before you did." | "The whole lot in one port. The dealers ran out of silver." |
| nudge | "Hold some back. The next harbour has a purse of its own." | "Keep some back. The next port has its own purse." |

Spoken lines carry no numbers, in digits or words.

### Shared code for M3
Only the quote, slider and confirm behaviour. The full `web/market.js` split is decided after the playtest.

### First test
Text feedback and persona pictures. Check on a phone and with a keyboard. Voice and sound follow once it teaches well.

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
