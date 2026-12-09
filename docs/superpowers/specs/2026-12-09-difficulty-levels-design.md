# Difficulty levels: locked per game, recorded, shown, filterable

Mockups: `web/mockups/difficulty.html` (served at `/mockups/difficulty.html`), with the lobby pictures in
`web/mockups/difficulty-art/` and the prompts that made them in `design/difficulty/level_art.py`.

## Why
Crimson Ledger has three difficulty levels (Calm waters, Trade winds, Typhoon season), but they are a single
global switch: changing it changes the game in progress, no game records which level it was played on, and the
levels only touch danger (pirates, storms, customs, jail) plus loan interest and starting cash. Anthony wants to
play long campaigns at a chosen level and compare like with like ("only my 10-year Typhoon games"), so the level
has to be fixed for a whole game, recorded with it, visible everywhere the game is shown, and filterable in the
Tally Book. He also wants the levels to be genuinely different games, which means reaching into the economy, and
a baseline per level he can return to after tuning, with the Balance Lab able to test each level.

## Goals
- The level is chosen in the lobby (by the host, beside the game length) and **locked when the game starts**.
- Every game records its level. Every existing game is labelled **Trade winds** (all of them were: every
  `settings-*.json` in every journal on the Pi says `"level": "normal"`, checked 9 Dec 2026).
- The level is shown on the Table and admin top strip, the Captain screen, the Voyage Chronicle/replay title
  plate, and every game row in the Tally Book.
- The Tally Book's career view filters by **Length × Level**, and its summaries and records follow the filter.
- Levels change the economy as well as danger (five new dials, below).
- Each level can be restored to its shipped numbers on its own.
- The Balance Lab runs bots at a chosen level, or at all three on the same seeds side by side.
- The lobby level cards carry a persona picture each, clean or adult by the game's content rating.

## Non-goals
- Per-captain levels / handicaps. One level per table.
- Versioning of level numbers. Typhoon is Typhoon even after its dials are tweaked.
- Adjusting score, rank or promotion ladder by level. Labels only.
- Flagging mixed-level games (none exist; locking prevents new ones).

## Anti-goals
- A running game whose level, or any level-driven number, changes under it.
- A game that shows one level but was dealt starting cash or debt for another.
- Typhoon art or colours that read as an error or warning (no red).
- The Family-friendly rating ever showing an adult level picture.

## Decisions (Anthony, 9 Dec 2026)
1. Difficulty touches the economy too, all five dials: starting debt, trading gap, dealers' purse, price swings,
   market shocks.
2. Tweaking a level's numbers does not create a new version; filters group by level only.
3. One level for the whole table.
4. Level labels the score and rank; it never adjusts them.
5. Lobby personas: Tilly Marsh (Calm), Lau Siu-wah (Trade), Admiral Li Yue (Typhoon); one clean and one adult
   picture each. Pictures approved as rendered.
6. Switching levels during a live game is not allowed.
7. A game's level numbers are frozen when it starts; tuning a level applies from the next game.
8. (Claude's calls from the builder check, approved with the doc) missing dials filled from shipped values on
   load; exactly three levels; the career view filtered on the server.

## Approaches considered
**Where the level lives.**
- **A. Game state (chosen).** `s["difficulty"]` holds the level key, set in the lobby, frozen at start, saved with
  the game and copied to the journal's `meta.json`. The engine's multipliers load from the game's level, not
  from the admin setting. The admin setting becomes "next game starts on". Simple, survives restarts, and the
  journal already writes `meta.json` on every change.
- **B. Derive from the journal's settings snapshots.** No new state, but the live engine would still read the
  global setting, so a mid-game switch stays possible. Rejected: it doesn't lock anything.

**How the economy dials apply.**
- **A. Multiply at each read site (chosen),** the way pirates/storms/interest already work: `MULT["spread"]` at
  the spread calculation, `MULT["purse"]` at the dealers' purse, and so on. Each dial is visible where it acts,
  and the tests that pin `engine.MULT[...]` keep working.
- **B. Pre-scale the rules table (`R`) at load.** One place, but it silently changes numbers the admin shows as
  the rules and would double-apply if anything also multiplies. Rejected.

**Level-picture storage.**
- **A. Media Library roles (chosen),** like the other persona art: three slots tagged by level, each with a clean
  and an NSFW picture; the existing rating filter picks the right one. Admin can swap pictures later without code.
- **B. Fixed files in `web/assets`.** Simpler, but the adult set would ship as static files to every screen and
  bypass the rating filter. Rejected.

## Design

### The levels and their dials
Presets live in `config.py` `difficulty.presets` (keys stay `easy` / `normal` / `hard`; names stay as now).
Five new dials join each preset:

| Dial (preset key) | Acts on | Calm | Trade | Typhoon |
|---|---|---|---|---|
| Pirates & pirate lords (`pirates`) | existing | 0.6 | 1.0 | 1.4 |
| Storms (`storms`) | existing | 0.6 | 1.0 | 1.3 |
| Customs seizure (`seizure`) | existing | 0.6 | 1.0 | 1.5 |
| Jail (`jail`) | existing | 0.5 | 1.0 | 1.5 |
| Odds shown (`customs_view`, `battle_view`) | existing | exact | bar | tell |
| Starting cash (`start_cash`) | existing | 1.5 | 1.0 | 0.7 |
| Loan interest (`interest`) | existing | 0.75 | 1.0 | 1.25 |
| **Starting debt (`start_debt`)** | `rules.start.debt` at the seat | 0.5 | 1.0 | 1.5 |
| **Trading gap (`spread`)** | the spread (`engine.py` ~1274: `spread_base`/`spread_swing`) | 0.75 | 1.0 | 1.3 |
| **Dealers' purse (`purse`)** | the purse (`engine.py` ~1302) | 1.3 | 1.0 | 0.75 |
| **Price swings (`swings`)** | monthly price move (`engine.py` ~5990, beside `vol_mult`) | 0.8 | 1.0 | 1.25 |
| **Market shocks (`shocks`)** | `shock_chance`, `ban_chance`, `windfall_chance` (~859, ~5947, ~5965) | 0.75 | 1.0 | 1.3 |

**Missing dials are filled from the shipped values when settings load.** The saved presets on disk predate
`jail` and all five new dials; without this, Calm and Typhoon would play Trade's economy until each was restored by
hand. On load, any dial a saved preset lacks takes that level's shipped value from `config.py` (so `jail` too);
dials already saved are never touched. The jail module's guess-from-`seizure` fallback can then go. A dial still
missing after that (not possible for the three shipped keys) reads 1.0 through one helper, `engine.mult(key)`.
*(Claude's call, from the builder check.)*

**Exactly three levels.** The admin table is locked to the keys `easy` / `normal` / `hard`: names and dials are
editable, rows can't be added, deleted or re-keyed. Every screen, filter, picture slot and Balance Lab column
assumes three. *(Claude's call, from the builder check.)*

**The trading gap reaches the Captain screen too.** `web/player.js` computes the spread itself from the raw
`spread_base`/`spread_swing` the server sends, so those are sent already multiplied by the game's `spread` dial.

Market shocks raise booms as well as crashes, so Typhoon also hands out more windfalls. Accepted knowingly; the
Balance Lab will show the balance.

### Locking the level to the game
- New game state `s["difficulty"]`: the level key (and, from the start, its frozen dials). A new game takes the key from `difficulty.level` (the "next game" default).
- Lobby: the host's `settings` action (`engine.py` ~4017) accepts `difficulty` alongside `years`, lobby only,
  validated against the preset keys.
- **Starting cash and starting debt are applied at start, not at the seat.** Today cash is set when a player joins
  (`engine.py` ~1113), which would deal the wrong amount if the host changes level afterwards. At `_start()`
  (~4074) every seated house's opening cash and debt are set from the game's level; the arrival log line that
  quotes them is written then or corrected then. A house that joins after the start (allowed today) is dealt
  from the game's locked level when it sits down. *(Claude's call.)*
- Replay and reloads: `MULT` is set from the game's level whenever a `Game` is built from saved state.
- **The numbers are frozen with the game** (Anthony, 9 Dec 2026). At `_start()` the game copies its level's full
  dial set into `s["difficulty"]` (`{"level": key, "dials": {...}}`). `MULT` loads from that copy whenever a game
  is started, loaded, reset or replayed, and saving settings in the admin never changes it. Edits to a level's
  numbers apply from the next game. In the lobby (before start) the game follows the live preset for its level.
  Saved games without a copy take the current preset for their level (`normal` if none) once, on load.
- The admin "This game" row shows the level name with a padlock; a small "numbers as started" disclosure lists
  the frozen dials so a tweak in progress can be compared with what the game is playing.
- Games saved before this change have no `s["difficulty"]`: they read as `normal`.
- `journal._touch_meta` writes `difficulty` into `meta.json`. Old journals without it read as `normal`.

### Showing it
One mark per level, used everywhere (mockup panel 1): Calm = jade `#6fbf9b` with calm swells, Trade = brass
`#e2b24a` with a sail, Typhoon = storm blue `#8fb0d6` with a storm eye. Full name where there's room, a short
chip in lists. Icons are inline SVG in the mockup; the builder makes them a shared sprite or component.
- **Table and admin top strip:** a "Waters" cell after "Months left", level mark and a padlock (panel 2).
- **Captain screen:** chip in the house header beside date and port; tapping opens a plain-words summary of what
  the level does, no multipliers (panel 3). The level name is already sent (`engine.py` ~7846) but never shown.
- **Lobby:** level cards beside the game length, each with its persona picture (panel 4).
- **Voyage Chronicle and replay:** level chip on the title plate with length, dates and houses (panel 8).
- Every string (level names, "Waters", the Captain pop-up lines, lobby card blurbs) goes in `strings.py` with a
  `FAMILY` version. Spoken lines, if any are added, follow `house_voice.py`.

### Admin
- **The Voyage › Difficulty card** (panel 5): "This game" shows the locked level with a padlock; "Next game starts
  on" is the existing `difficulty.level` setting, relabelled.
- **Difficulty levels** (panel 6): the one wide table becomes three cards, dials grouped "At sea" and "Money &
  markets". Each card has **restore <level>**, which puts back only that level's shipped numbers from `config.py`
  defaults. A dial that differs from its shipped value has a brass outline, and the card footer names the
  differences. The existing whole-table "restore defaults" stays.
- `config.py` field help for the five new dials, in the style of the existing ones.

### Tally Book (`web/stats.html`, `stats.js`, `stats.py`)
- `stats.voyage()` and `stats.career()` include each game's level (from `meta.json`, default `normal`).
- Every game row shows the level chip.
- Career view gains two filters, **Length** (5 / 10 / 20 / 50, from `rules.game.lengths`) and **Waters**
  (Calm / Trade / Typhoon), each option showing its count. A summary line counts what's in view: campaigns, best
  fortune, best place, highest rank (panel 7).
- **The whole career view follows the filter, filtered on the server.** Most career figures (cargo, ports, heat
  map, takers, promotions, records, most totals) are summed across games in `stats.career()`, so a page-only filter
  would leave most of the view unfiltered. `stats.career()` takes optional `years` and `level`, skips games that
  don't match before summing anything, and the stats route passes them through from the request. The counts
  beside each filter option come from an unfiltered list of (years, level) per game that the payload also
  carries. *(Claude's call, from the builder check.)*
- Filter choice is remembered for the session in the page only.

### Balance Lab (`balance_lab.py`, `web/balance-lab.js`, `server.py` `_balance_run`)
- A **Waters** picker: Calm / Trade / Typhoon / All three (panel 9). The run sets `difficulty.level` (and the game
  state level) in the config copy it hands each bot game.
- "All three" plays the same seeds at each level and the report gains a column per level; the existing
  saved-vs-proposed comparison stays per level.
- The proposed numbers from the level cards are what the bots sail on.

### Lobby pictures
- Six pictures from `web/mockups/difficulty-art/` go into the Media Library, tagged for three new level slots,
  clean ones filed not-NSFW, adult ones NSFW. The lobby cards ask the library for their slot; the rating filter
  already keeps NSFW out of Family-friendly.
- The calm-clean picture was drawn without Tilly's portrait as reference (the reference kept dressing her in the
  low corset), so her face differs slightly from her other pictures. Approved as is.
- After moving them into the Media Library, delete the mockup copies so the adult set doesn't ship in `web/`
  with the next deploy (the deploy tars the whole web tree).

### Tests
- Engine: level and its dials frozen at start (an admin edit mid-game changes nothing until the next game); host can change it only in the lobby; cash and debt dealt from the level at
  start; each new dial moves its number (spread, purse, swing, shock/ban/windfall chances); missing dials read 1.0;
  old saves read `normal`.
- Journal: `meta.json` carries `difficulty`; old meta reads `normal`.
- Config: per-level restore restores one level only; new dials validate.
- Stats: voyage and career carry the level; Length × Level filter (page test).
- Balance Lab: a level is honoured; "all three" uses the same seeds.
- Existing tests that set `engine.MULT[...]` keep passing.
- Browser check of each screen against the mockups, both ratings.

## Left to the builder
- Exact placement of the "Waters" cell in each real top strip and the Captain header, within existing styles.
- Where the Captain pop-up lives (popover vs the existing info sheet pattern).
- Whether level art slots are new roles or tags on an existing role in `media.py`.
- Chart filtering mechanics in the career view, within the rule above.
- Shared files (`engine.py`, `strings.py`, `config.py`, `server.py`) are lock-managed: claim, keep edits focused,
  check in promptly (see `CLAUDE.md`).
