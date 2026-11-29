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

## Original review findings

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

## Delivery and pacing implementation

- A new Table starts at the current journal head. A reconnect requests pages
  using the game ID, visibility level and journal cursor. Recovery reads older
  pages from the journal on disk and reports a gap when history is unavailable.
  Keep the existing spectator visibility rules for both live and recovered data.
- Track receipt separately from presentation. The same tab keeps its queue
  across a connection failure. A reload resumes from the last completed journal
  group in that tab. An interrupted group can replay in full.
- The server summarizes a solo port visit at actual departure. The ledger
  groups bought and sold cargo, recorded balances, repairs, purchases, armaments
  and harbour dues. A visit can span several months if the Captain stays put.
- Preserve the Legend segments the Captain actually reached, with stable
  deduplication against the current scene. Historical chapters recorded before
  this change may still lack playable dialogue.
- Give ordinary beats five seconds, including voyage tracking. Keep the longer
  reading time for major stories during normal playback. Estimate queued screen
  time and drop transitional narration above 30 seconds, clearing below 15.
  Above 90 seconds use short caption-led beats, clearing below 45. The Table
  keeps each recorded major scene and visit and shows a catch-up indicator.
- Pause presentation and speech while hidden, keep a manual pause in force and
  request an immediate refresh on return.

The automated checks cover the endpoint's reconnect flow, recovery beyond the
recent journal window, missing history, a five-minute hidden interval and
20, 120 and 240-month catch-up bursts. Interactive browser and audio checks
now have browser coverage through the LAN preview for port-ledger rendering,
disconnect status, reload recovery and catch-up indication. The preview now
preserves cursor parameters and includes delivery and catch-up scenarios.
Initial readability work counter-scales port labels, dims unrelated ports,
hides weather plaques during scenes and clears pirate diagrams during dialogue.
Paused resize now recomposes the camera.

### Verification checkpoint

Browser checks used the disposable LAN preview at 1600x900, 1200x900 and
900x1600. Storm, battle dialogue, aftermath and voyage frames were inspected.
Arrival, customs, Legend, robbery, promotion, estate, purchase, repair and fleet
caption bounds passed at all three sizes with no overflow. Battle dialogue
contained no pirate diagram. These checks cover the preview samples.

An eight-second generated tone verified actual browser playback, mute and pause.
A departure handed off after about 5.25 seconds, including browser sampling
delay. Ordinary scenes intentionally stop narration at the five-second handoff.
Major stories retain voice-completion pacing. A stopped clip now records
completion during manual pause, avoiding the stalled-audio timeout on resume.
Camera and ship positions use the same held clock when resizing a paused voyage.
The test tone checks playback behavior. Final voice quality, pronunciation and
mix still need a listening pass with actual game dialogue before release.

The preview accepts --audio-test for reproducible playback checks without
requesting generated voice clips. This checkpoint clears the sampled layout and
playback checks for the next consequences batch. Harbour artwork follows that
batch in the revised order.

### Consequences checkpoint

The requested storm aftermath, protection pennant and Run/Fight movement are
implemented locally and verified.

- Storms with recorded ship snapshots get a five-second aftermath after the
  reckoning. Hull bars show the recorded before/after damage, lost vessels fade,
  survivors close the vacant slots, and the ledger lists recorded cargo, guns,
  cannons and the landing port. Older reports without ship snapshots retain
  their existing storm sequence.
- A green and gold pennant appears during voyages with a positive recorded
  protection term. The label identifies Li Yue's protection and the months
  recorded at departure. Zero, invalid or absent terms produce no pennant.
- Pirate approaches use distinct Run and Fight trajectories. Run increases the
  separation and Fight turns toward the opposing fleet. Captions describe the
  attempt and recorded orders. The diagram clears when dialogue starts.
  Completed battle reports now preserve their initial orders and replay the
  pre-battle fleet from their ship snapshots.

Browser checks covered 1600x900, 1200x900 and 900x1600. Storm damage values,
survivor gap-closing, paused resizing, missing snapshots, protected/unprotected
voyages and both final encounter formations passed. The sampled pennants,
formations and captions stayed inside their chart or screen bounds. The
browser reported no warnings or errors. Reduced-motion final poses and
five-second pacing passed automated checks.

All 14 Node Table suites and 37 Python Table, feed and storm checks passed.
The broader battle suite had 33 passes and one existing cannon-power failure
in test_a_cannon_fires_like_ten_guns. The same failure was reproduced using the
unchanged HEAD engine in memory. It expects ten gun-equivalents while the game
reports two.

Disposable preview scenarios are storm-aftermath, storm-missing, protected,
unprotected, battle (Fight) and pirates-run. These changes have not been
deployed. Harbour artwork can follow review of this checkpoint.

### Hong Kong harbour checkpoint

Hong Kong now has a painting-led harbour stage for arrival, port-visit summaries,
recorded trades, banking, repairs, launches and customs. The painting is pinned
to the existing Media Library item m6f3bbd1b2c. Its six named anchor positions
live in web/assets/table/harbours.json. The image and overlays share one SVG
coordinate system, keeping activity aligned through resizing.

The full waterfront painting carries the scene. Focused actions show a
screen-sized callout. Busy visit summaries put their detailed labels and exact
values in the ledger. The fleet boat and transfer props represent activity.
Repair sparks mark recorded shipyard work, with no allocation to named ships.
Bank deposit and withdrawal totals come from individual recorded transactions,
so interest and other balance changes cannot imply a bank transfer.

The stage uses the existing five-second scene clock, Pause and Linger controls.
Transfers finish once and clear. Reduced motion presents final positions with
static activity markers. Missing or filtered painting data keeps the sea chart
and logs the missing asset. The selected image remains subject to Media Library
filtering.

In-app browser checks covered Hong Kong arrival, buying, selling, deposit, withdrawal,
repair, launch and customs at 1600x900, 1200x900 and 900x1600. The port-visit
summary also passed all three layouts. Captions fit their screens, callouts
maintain their screen size, docking reaches its anchor, cargo transfers finish,
and paused transfer coordinates survive resizing. Sea chart works while paused,
the departure handoff restores the map viewport, and Singapore retains its
existing arrival scene. Browser checks reported no warnings or errors.

All 15 Node Table suites and 21 Python Table/feed checks passed. Added checks
cover anchor validation, directional transfers, finite/reduced motion, port
isolation, missing media and transaction-derived bank flows. The local and live
Hong Kong paintings have identical SHA-256 hashes.

Preview scenarios hongkong-arrival and hongkong-visit supplement the existing
buy, sell, bank-deposit, bank-withdraw, repair, launch and customs fixtures.
This implementation is local and scoped to Hong Kong for review before the
other-port rollout.

## Revised order

1. **Reliable event delivery and port visits** — cursor recovery, port ledger,
   Legend history, five-second pacing and catch-up. Before harbour art, verify
   reconnect and reload, pagination beyond the recent window, clock skew,
   hidden-tab/manual pause behavior and normal and condensed playback. Check
   20, 120 and 240-month bursts for missing or duplicate visits and stories
   and confirm that the queue drains after a burst.
2. **Read it from the sofa** — label counter-scaling, event-shot dimming, pirate
   layer, composition audit.
   Done when: no label or portrait covers the active fleet or destination in any
   preview scene at three sizes.
3. **Consequences** — storm aftermath, protection pennant, run/fight movement,
   flagship and ship sizes, formation closing after losses.
   The requested storm/pennant/Run-Fight subset and gap-closing are verified
   above. Flagship emphasis and ship-size differentiation remain separate work.
4. **Living ports** — Hong Kong harbour scene with anchor data, repairs on the
   affected ships, new ship joining, dues, then the other ports.
5. **Twenty years** — estate art, commission seals, chapter cards.
6. **Direction and art** — continuous transitions, departure geography, missing
   asset list before any new pictures are generated.
7. **Release** — reduced motion, missing art and data, reconnects, large fleets,
   hidden tab, privacy, Family mode on Table artwork (bundled `assets/table`
   pictures are chosen outside the Media Library), listening check, Chrome, and
   update the status in `table-spectator-development-plan.md`.

## Preview theatre additions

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
