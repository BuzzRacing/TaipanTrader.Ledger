# Voyage Chronicle: build plan

**28 November 2026.** Approved look: `voyage-chronicle-mockup-v2.html` (run the `design-mockups` launch entry).
The Chronicle replaces the two-spread Ledger of the Voyage.

## Shape

- **Its own page**, `web/chronicle.html` + `chronicle.js` + `chronicle.css`. The finale is a fixed overlay and the
  player screen does not scroll, so a long scrolling story does not belong inside either.
- **Order at the close:** winner → Voyage Certificate → Chronicle. The results screen's "Ledger of the Voyage"
  button opens it too, and Admin can open any finished game's (for content).
- **Whose story:** the Captain's own house, with a switch to the other houses.
- **Data:** new `chronicle.py`, built on the house summary `finale.py` already works out. Read-only, journal up to
  `game_over`, cached per game. New `GET /api/chronicle`; the admin route takes a game id.
- **Charts:** the game's `dialogue-charts.js` and `chart.js`. Move the shared chart rules out of
  `dialogue-report.css` into `charts.css`; give waterfall tooltips a unit (they say "lines" today).
- **Pictures:** `Media.choose` gains a strict `tag` option. Persona + `chronicle-*` tag, random rotation, clips
  allowed, tap for another. Tags are shared with the rest of the game. Chart, port art, cargo art and rank badges
  come from the game's own choices. The server's family filter applies as everywhere.
- **Words:** `chronicle_text.py` into `strings.py`, house voice, a family version of every character line, built
  from real figures only. No spoken narration in this build.

## Where the mock-up changes to match the game

| Mock-up shows | What the journal holds | Build |
|---|---|---|
| "14 August 1862" | The game moves in months | "August 1862" |
| Silk candlesticks by month | One price per port per month | Monthly price line with your buy and sale marked |
| Waterfall ending at net worth | Costs do not add up to worth (ships, stored cargo) | Trading profit + prizes − costs = what trade left you |
| Worst night: ship, cargo value, worth drop | Ship names and worth yes; storm cargo value is not kept per event | Record each blow's value and ship in `stats._walk`; worst = biggest loss |
| "Boarded you nine times", other counts | Desk visits, battles, loans are held | Use real counts |
| Persona regard, lines heard | Not recorded | Not used (chapters dropped) |

Everything else on the page (worth curve, race, routes, port calls, weather by year, cargo, silver flow, battles,
ranks and months at each, fleet growth, wins and losses, honours) comes from what `stats.py` already tallies.

## When a voyage is thin

A chapter with nothing to tell is left out (no battles, no loss, no profitable sale, one house only). Persona and
port panels are alternated **after** that, so two of a kind never touch. Short games chart by month, long by year.

## Phases

1. **Figures.** `chronicle.py`, the `_walk` additions, the endpoint, `tests/chronicle_test.py` on recorded bot games
   (balances, thin voyages, free play changes nothing, running game gives nothing).
2. **Page.** Panels, charts, scroll-drawn fortune, race, map, ladder, on real data. A preview button beside the
   Ledger so both can be compared.
3. **Pictures and words.** Tag picking, wording and family lines, `house_voice_test.py`.
4. **Switch over.** Chronicle takes the Ledger's place; the spread code and its strings are removed. Check 1680,
   1280, phone, reduced motion, family screen, and speed on the Pi. Deploy with `Deploy_To_Pi.bat`.

Later, not in this build: save sections as pictures, newly painted Chronicle art, narration.

## Before starting

The working tree holds many uncommitted changes. Commit them first so each phase can be undone on its own. Claim
`stats.py`, `finale.py`, `server.py`, `strings.py`, `media.js`, `ceremony.js`, `player.js` only while editing them.

## Decisions (recommendation first)

1. **A slot with no tagged picture:** that panel shows its port instead of a persona / or the persona's starred
   picture stands in.
2. **Harbor board (TV):** keeps winner and standings only / or plays the Chronicle with automatic scrolling.
3. **Buttons at the end:** Voyage Certificate, next house, free play / "Save as pictures" waits for later.
