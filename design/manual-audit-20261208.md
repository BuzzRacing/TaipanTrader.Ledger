# Captain's Manual audit: 8 December 2026

Every page-text line in `manual_text.py` was checked against `engine.py`, `config.py` and the feature modules. The audit was read-only; nothing was changed.
The Manual's text was last changed on 29 November 2026 (f499281). Since then the game has changed the rank curve, the Registrar,
customs, flagships, the bank tiers and the commissions.

Severity: **WRONG** contradicts the game · **STALE** outdated or incomplete · **MISSING** behaviour the chapter should mention.

## 1. Fix first (wrong now)

| Chapter / key | Manual says | Game does | Suggested fix |
|---|---|---|---|
| victory `how.3` (+ `hw.build.do.2`) | Rank "is granted only at your home port" | At the final bell every house gets its earned rank wherever it lies (engine.py:1643-1647, 5876). All rank marks now scale with game length (config.py:124-134) | "During the game rank is granted at home; at the last bell you get what you have earned, wherever you lie. The marks scale with the game's length." |
| tips `how.0` | Registrar gives "one fresh price" | She recommends a profitable route from home: buy here, or carry what you hold, to a port that pays more; no tip when no route pays (engine.py:2757-2810, strings registrar.route.*) | "Home from sea, the Registrar may point you to a route that pays: buy a cargo here, or carry what you hold, to a port where it fetches more." |
| fleet `how.3` | "A shipyard buys, sells, mends and arms" | Guns and cannons can be bought, sold and filled in any port (engine.py:5341-5442). A yard is needed for ships and full repairs | "A shipyard buys and sells ships and mends them in full. Guns and cannons can be fitted in any port." |
| tally `how.0` | Reads "every house, every price and every voyage" | During play, rivals' books are locked and only prices you have seen show; everything opens at game end (strings.py:1626, 1703, 1708) | "...every voyage of yours. Rivals' books, and every price, open when the game ends." |
| market `win` | "watch the red dealers-have-silver-left tag" | Amber "dealers have X left" below half the purse; red "dealers short" only when this sale runs past it (player.js:1074-1080) | "watch the dealers' silver tag: amber when running low, red when your sale runs past it." |
| money `how.2` | Debt clock "under the Debt plaque shows when they call and how much to repay" | The plaque shows only the months; the amount is in Port business (player.js:803, 2325) | "The Debt plaque counts the months to their call; Port business says how much to repay." |
| authority lesson `a1.learned` | "Correct costs the same on any day" | Correct is taxed on her assessment, which varies by landing and is padded about 12% of the time (engine.py:2626-2653) | "Correct costs only the tax, whatever she rolls." |
| tally lesson `ty.scene` | "Four runs from your own record" | The runs are made up by practice.py:370-399 | "Four runs from a captain's record." |

## 2. Recent changes the Manual doesn't mention

- **Declaring nothing draws extra audits** (authority `how.2` / `watch`): +10% plus 12% for every tenfold of cargo value above 100K, so a 5M hold adds about +30% (engine.py:2671-2675; config rules.customs.zero_*). The desk lesson's odds already include it.
- **Flagships** (fleet chapter, nothing at all): she sits outside the class limits; one per house, two from Tai-Pan of the China Seas; no merchantmen needed; costs 2.5M; flat wage (6,000 × rank rise). Pirates find the fleet 40% less often. She sinks last while any non-flagship is afloat (engine.py:533-552, 1470-1479, 7143-7149). `man.late.open.1` promises a flagship that no page explains.
- **Max sale stops at the dealers' purse** (market `how.2`): Max lines up sales only up to the purse and never below cost. Selling past the purse asks "Sell anyway / Keep it". A buy that would sell straight back for 67% or less asks "Buy anyway" (player.js:550-553, 1237).
- **Bank tiers** (money `how.3`): 1% on the first slice, 0.5% to the second limit, then 0.15% (was 0.25%). The limits scale with game length. The Mansion/Palace bonus is paid only on the first slice (engine.py:2460-2468).
- **Commissions retuned / Mayor's dilemmas** (late `how.3`): the only line is "one cargo, two buyers and a deadline. Declining has a price."
  - Choosing a side means delivering the quantity in that port before the due month.
  - The fee is 1/15, 4/15 or 1/3 of net worth, and a side may carry a perk (tax holiday, protection, free share).
  - The snubbed port loses standing. A missed deadline costs 10 home standing. Declining brings a blow 1-2 months later (mayor_commission.py; engine.py:4855-4898).
- **Contraband fines reach the bank**: no chapter explains contraband seizure at all (a fine of 20% of usual value, 25% arrest chance).

## 3. Stale detail, chapter by chapter

**Cover**
- `how.0`: a pending Port Authority declaration blocks all port business. Say "settle the desk first" (engine.py:4062; spec section 4, step 3).

**Money**
- `how.0`: dues and wages come out of silver, then the bank, then the debt; they don't go straight onto the debt (engine.py:1563, 2490-2510).
- `how.0` / `win` / `hw.first.do.0`: missing **repaying from away**. Hong Kong, Shanghai, Singapore and Calcutta take repayments. The merchant who carries them keeps 5%, with a 5% robbery and 15% skim risk. Borrowing is still home only (engine.py:5099-5130).
- `how.2`: each call costs 3 standing at home **and 1 in every other port** (engine.py:5779-5782).
- Missing: the **debt cap** (interest stops at 3× the line), **debtors' prison** (20% a call while at the cap), and **bankruptcy** after 12 months below zero (engine.py:1870-1898; jail.py:217-233).

**Victory**
- `how.1`: ships count at half their price scaled by hull, **plus guns and cannons at a third** of their cost; laid-up ships count too (engine.py:458-464).
- Missing: the **Voyage Chronicle** after the last bell (chronicle.py) and **free play** with the standings frozen (engine.py:5890-5905).

**Port Authority**
- `how.0`: by default every port charges tax. "Free" means a port where your shares cancel the tax. Spot checks happen only at home and in those ports (config.py:586-604; engine.py:2551-2566).
- `how.2`: fines come from the bank if silver is short. Her strongbox (~9,000) can make a buyout partial. The crew hides 10-30% first.

**Market**
- `how.2`: "a third" is 35% (config.py:150). The purse also grows with a boom's price (`purse_boom`, up to 10×).
- `how.3`: the column is "Best price", not "Best".

**Tips**
- `how.2`: the purse grows with a boom, so a hold sized to it can be sold in full (engine.py:1305-1321).
- Optional: a hot tip comes on 25% of homecomings and 10% elsewhere, at most one every 3 months, never two at once.

**Cargo Tiers note**
- `man.tiers.note`: the table changes only at the step ranks in `rules.tiers.steps` (Merchant, Merchant Prince), not at every rank. Tiers are off by default, so this shows only when the switch is on.

**Fleet**
- `how.0`: the flagship's wage is flat.
- `how.2`: laid-up ships still count against their class limit.
- `watch`: unpaid wages go to the bank before the debt.
- Missing: **escorts** sail in the van and take fire; **cargo ships** sail in the rear and always spill cargo when hit; a sinking escort can limp out **crippled** (repair costs a third of a new one); **trade-down** of a last ship at a yard (engine.py:5301, 7155-7226, 7604).

**Battles**
- `watch`: against the war fleet a timed-out round **pays her tribute automatically** if silver plus bank covers it. Standing orders to fight become a run once every gun is dismounted (engine.py:6610-6613).
- Missing:
  - Fights end after 4-8 rounds; at the limit they break off, and if you were running they plunder part of the hold.
  - A beaten enemy may **buy its way out**, and a small band can be **spared** for a price tip.
  - **Lowball and reprice**.
  - War-fleet tribute buys **protection**, which also turns pirates away half the time.
  - **Shipwreck**: lose the whole fleet and you lose all cargo and half the silver aboard, take on 1,500 of new debt, and start again at home in a junk.
  - **Powder's pick**.
- `how.1` optional: 15-30% of the hold goes, cheapest cargo first, and a retreat never sinks the last ship.

**Storms**
- `how.2`: a heavy storm drives you to a port with a shipyard; a savage one usually to a bad port without one. Fast ships take 20% less hull damage, and ships with hull 300+ take 15% less.
- Missing: **storms never sink a ship** (she limps in at 1 hull), and pirates find a storm-hit fleet half as often that month (storm.py:257-259).
- Optional: "a calm sea never storms."

**Late game**
- No rank line at all, though "rank" is in the title. Say that marks scale with game length, ranks can be skipped (each gives a share), and a rank earned at sea is awarded at the last bell.
- `how.0`: each rank climbed earns a share; the cap is 10 per house; each port has only 10 shares among all houses; Mayor's sides can grant one.
- `how.2`: the bank bonus is +0.1% (Mansion) or +0.25% (Palace) on the first slice only. The dues and repair cuts apply at home only. The Mansion and Palace also cut **Li Yue's protection** price by 15% / 30%. The top stage sells back for half. "Guards your silver" means fewer robberies at home only.
- `watch` optional: honour shares are never seized.

**Tally**
- `how.1`: Purse & Fleet also shows the net worth breakdown, the desk record by port, hull, tips and promotions. Markets carries the 0-100 trade score. There is a This voyage / Career switch.

## 4. Game systems no chapter covers

| System | What it does | Where |
|---|---|---|
| Jail | 1-3 months (stacking to 6), fleet held at anchor, crew drinks silver, perishables spoil, a plea is offered. Ways in: rock-bottom standing, Hostile ports, contraband, being caught slipping out, debt cap, bankruptcy | jail.py |
| Robbery | Street: 6% base chance when carrying over 20K ashore, losing 7-15%. **Warehouse break-ins**: 2% a month, losing 10-30% of the stock (not covered at all) | robbery.py, engine.py:5826 |
| Cargo rot | Rice, tea and spices aboard past 3 month-ends lose 5-15% a month. Warehouses are safe; the Market previews the loss | rot.py |
| Shipwreck, bankruptcy | See Battles and Money above | engine.py:7629, 1888 |
| Slipping out at night | Leave without paying: catch chance, a fine of at least twice the bill, standing loss, jail risk | engine.py:3403 |
| Crew hides a share | 10-30% of what customs, the desk, pirates or the lender would take is hidden first; gold and opium hide 1.5× as well | config.py:283-296 |
| Legends | Rare multi-chapter stories at landfall. Answering 2 of 3 rightly earns an honour share | legend.py, honour.py |
| Li Yue's Flag | Sinking the war fleet 2/3/5/8 times, by game length, earns an honour share | honour.py |
| Finale, certificate, Voyage Chronicle | Ceremony, epithets and honours, wallpaper certificate, the game told chapter by chapter | finale.py, certificate.py, chronicle.py |
| Depots (warehouses away) | Open (10K) and expand warehouses in other ports | engine.py:4373 |
| Mayor's Parlour gift | Buy standing with a gift | engine.py:3810 |
| Standing bands | Hostile to Favoured change tax and arrest risk; the bands are never named | engine band_effects |
| Turn advance | The month passes when every connected player has given orders; the host can end it early | README.md:185 |

**Spec chapters still missing** (design/manual-spec.md section 3):
- `aboard`: only the three farewell lines.
- `voyage`: partly covered by victory.
- `port`: arrival log and Port Business.
- `sail`: standing orders, **Stay / Ready** (never explained), slipping out.
- `trouble`: robbery, jail, shipwreck, rot.

## 5. Outside the Manual, noticed in passing

- `acct_text.py:63` `acct.away.loan`: "repaid only in {home}" is wrong now that away offices take repayments.
- `player.js:2437` `port.owe.call_note` shows `debt_rep_penalty` (1); with standing on, the real cost is 3 at home.
- Code comments: engine.py:2821 (`_hot_tip` says 50%/20%), engine.py:2747 and config.py:407 ("one fresh price").
- config.py:1417: the `rules.tiers.enabled` help says "NOT WIRED IN YET", but `TIERS_READY = True`.
- README.md's late-game section describes the old yearly commissions and the $25M/$50M/$100M rank marks.

## 6. Verified still correct

- **Cover:** `how.1`-`how.3`, win, watch.
- **Victory:** `how.0`, `how.2`, all `hw.*` except `build.do.2`.
- **Farewell:** all lines.
- **Money:** `how.1`, win, watch; the whole debt-clock lesson.
- **Ledger:** all page lines and "The leak" lesson.
- **Port Authority:** `how.1`, `how.3`, win; the desk lesson apart from `a1.learned`.
- **Market:** `how.0`, `how.1` (amber 1.5 / red 2.5); the M2 and M3 lessons.
- **Tips:** `how.1`, win, watch; the hot-tip lesson.
- **Notes:** forbidden-cargo and cargo-card notes.
- **Battles:** `how.0`, `how.2`, `how.3`, win; the sighting lesson.
- **Fleet:** `how.1`, win; the yard lesson.
- **Storms:** `how.0`, `how.1`, `how.3`, win, watch; the weather-glass lesson.
- **Late game:** `how.1`; the shares lesson.
- **Tally:** `how.2`, `how.3`, win, watch; the runs lesson apart from `ty.scene`; the voyage chart.
- **Lessons:** they replay the real engine, so their numbers follow the game automatically. The raised rank marks break no lesson, because no rank figure is hard-coded anywhere.

## Status

8 December 2026: section 1 (all eight wrong lines) and section 2 (all six recent changes) are fixed in manual_text.py. New how-lines: money.how.4, fleet.how.4 and late.how.4. Section 3 (stale details) was fixed the same day; new how-lines victory.how.4, authority.how.4, fleet.how.5, battles.how.4-5 and storms.how.4. Section 5's two game-text lines (acct.away.loan, port.owe.call_note) were fixed the same day. Section 4 and the rest of section 5 are still open.

8 December 2026: the Trouble chapter is built (section 4: jail, contraband, slipping out, robbery, rot, shipwreck, bankruptcy), presented by Mrs. Agatha Crane, with its lesson "The plea" (practice id trouble-plea, web/lesson-plea.js).
