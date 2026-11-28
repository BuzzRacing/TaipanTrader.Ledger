# The Table — revised roadmap (27 November 2026)

Review of `Table-Viewer-progress.txt` against the code, the existing Table tests
and the disposable preview theatre at 1600x900. All 13 Node Table tests and 14
Python Table tests passed. No game code was changed by this review. Portrait
layouts, reduced motion, audio and Chrome were not checked.

## Verdict

The list is sound, but it is ordered by feature. Two problems that affect every
feature are missing from it: the Table can fall behind or silently skip events,
and the map is hard to read once the camera moves. Fix those first, otherwise new
harbour art sits in scenes that are skipped or covered.

## New findings (not on the original list)

### A. Pacing: port activity is the first thing to be dropped

`web/table-director.js` never drops sequences of priority 6 or higher (voyages,
arrivals, stories), and drops routine ones (buys, sales, banking, repairs) after
45 seconds. A voyage plus arrival outlasts that, so the trades made on landing
expire while the arrival is still playing.

Simulation of the real director, 20 months, two trades per month:

| Month played every | Silent: trades shown | Voiced*: trades shown | Voiced*: lag at end |
|---|---|---|---|
| 30 s | 12 / 40 | 0 / 40 | 285 s and growing |
| 45 s | 40 / 40 | 0 / 40 | 176 s |
| 70 s | 40 / 40 | 20 / 40 | 38 s |
| 100 s | 40 / 40 | 20 / 40 | 38 s |

*Voiced assumes 14 s for each of departure, voyage, landfall and arrival. That is
an assumption, not a measurement. No storms or battles were included, so real
backlog is worse. The Game 7 findings put play at about 1.2 minutes a month.

Fix:
- Merge a port visit's trades and money moves into one "port visit" scene
  (cargo out, cargo in, silver change) that is never expired, only merged.
- Add catch-up tiers by lag: normal; over 30 s drop host bridges (departure,
  landfall); over 90 s shorten voyages and show quiet months as one summary.
  Storms, battles, Legends and robbery always play.
- Show a small "catching up" mark so a spectator knows the Table is behind.
- Add a test that replays 20 months and asserts lag stays bounded and every port
  visit is shown.

### B. Silent event loss

- `ingest()` discards events older than 90 s by comparing the server's timestamp
  with the viewing device's clock. A second screen whose clock is 90 s ahead
  shows no journal events at all, with no message. Use the server's time from the
  feed, or the cursor alone.
- The same rule drops results after a long disconnect or a throttled tab. Decide
  what returns: stories yes, routine receipts no.
- `web/table.js` has no hidden-tab handling. Animation frames stop by themselves,
  but the 200 ms director timer and polling carry on, so scenes can be used up
  unseen. Pause the presentation while hidden.

### C. Readability at spectator distance (seen in the preview)

- Port labels and sea-weather plaques scale with the camera. At voyage zoom they
  are very large and the "Fair / South China Sea" plaque sits across the fleet.
  Counter-scale labels and markers; fade weather plaques out during tracking.
- Plaques and labels stay bright in arrival, storm and pirate shots, competing
  with the ships, the story painting and the caption. Dim the label layer in
  event shots, keeping only origin and destination.
- The pirate encounter layer is also drawn during battle dialogue beats, over the
  battle painting. Clear it once the first spoken beat starts.
- The persona covers roughly the right third of the chart in port and idle shots.

## Changes to the original list

| Original item | Change |
|---|---|
| 1. Fuller harbour scene | Build it on the port painting, full stage, with a small per-port JSON of anchor points (dock, warehouse, bank, customs, yard, anchorage). Do not keep enlarging the map plaque. This delivers port identity at the same time. Prove it on Hong Kong, then fill in the rest as data. |
| 1. Dues/tax movement | Needs export work first: `dues` is recorded by the engine but is not in `STORY_TYPES` in `harbor_view.py`. |
| 1. Rapid purchases readable | Covered by finding A. Move ahead of all port art. |
| 1. Ambient harbour movement | Defer until the harbour scene exists. |
| 2. Escort roles and ship sizes | Do. Role can be looked up from ship class. Put the flagship at the centre. |
| 2. Cargo loading, laden ships riding low | Drop the per-ship version: cargo is held by the fleet as a whole, so it would be invented. A fleet-wide "hold 80% full" cue is truthful. |
| 3. Storm aftermath | Move up; it is cheap. Storm reports already carry each ship's `hull0`, `hull1`, `max` and `lost`, the shape the battle aftermath reads. Reuse it, and add cargo and guns lost. |
| 3. Protection pennant, run vs fight | Move up; both facts are already recorded on the passage. |
| 4. Preserve Legend chapters | Move into the first batch. No journal event the Table accepts carries a chapter, so history cannot be replayed. Record the shown beats in a journal event, as robbery now does. |
| 4. Cargo-tier promotions | Recommend no ceremony. At most a line in the port-visit summary. |
| 5. Twenty-year transformation | Keep, in this order: home-port estate art, commission seals, chapter cards. Defer influence accents and year transitions. Chapter cards must obey the catch-up rules. |
| 8. Validation | Do not leave to the end. Add a repeatable screenshot run of every preview scene at the three sizes and use it after each batch. |

## Revised order

1. **Never miss it** — port-visit merging, catch-up tiers, clock fix, hidden tab,
   Legend history.
   Done when: the 20-month replay keeps lag bounded and loses no story or visit.
2. **Read it from the sofa** — label counter-scaling, event-shot dimming, pirate
   layer, composition audit.
   Done when: no label or portrait covers the active fleet or destination in any
   preview scene at three sizes.
3. **Consequences** — storm aftermath, protection pennant, run/fight movement,
   flagship and ship sizes, formation closing after losses.
4. **Living ports** — Hong Kong harbour scene with anchor data, repairs on the
   affected ships, new ship joining, dues, then the other ports.
5. **Twenty years** — estate art, commission seals, chapter cards.
6. **Direction and art** — continuous transitions, departure geography, missing
   asset list before any new pictures are generated.
7. **Release** — reduced motion, missing art and data, reconnects, large fleets,
   hidden tab, privacy, Family mode on Table artwork (bundled `assets/table`
   pictures are chosen outside the Media Library), listening check, Chrome, and
   update the status in `table-spectator-development-plan.md`.

## Preview theatre additions (build alongside step 1)

- A "long campaign" scene that feeds months at a chosen pace, with a lag readout.
- Storm aftermath, protection, legend history and large-fleet scenes.
- A step-through control so one beat can be held for a screenshot.

## The playtest report

The Game 6 report itself is not in the repository; `tests/game6_test.py` and the
dashboard plan cite it. Newer evidence is here: `tools/playtest/findings/`
`game-07.json` and `game-08.json`. Game 8 had 28 fights, 11 storms and 3
robberies in 120 months, so battle sequences recur often and their length matters
to pacing. Reconcile coverage against Game 8 first; add Game 6 if you want the
twenty-year shape checked.
