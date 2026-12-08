# Harbor Activity for the person running the game: design

Date: 8 December 2026. Status: awaiting Anthony's approval. Nothing here is built.

## Intent

`/stats` (Harbor Activity) is a handsome page that answers little. Anthony runs the game and wants the page to
tell him, at a glance, whether the game is healthy and where it loses people, and he wants it to look and feel
like the game itself. Players may still open it, so it stays totals-only.

## What exists today

| Part | File |
|---|---|
| Page | `web/harbor-activity.html` (served at `/stats` by `server.py`; `/tally` is the separate Tally Book) |
| Charts and behaviour | `web/harbor-activity.js` |
| Styles | `web/harbor-activity.css`, then `/theme.css` (Admin > Look & Style) |
| Figures | `harbor_activity.py`, feed at `/api/harbor-activity`, tested by `tests/harbor_activity_test.py` |
| Artwork | `web/assets/harbor-activity/` (fixed files, one per chapter) |
| Earlier mock-up | `design/stats-preview/` (kept as the record of the first approved design) |

The feed returns one row per calendar day: actions, sessions, active seconds, actions by hour, actions by area,
session-length bands, refusals, dialogue lines shown and audio starts. Live figures on 8 December: 20,422
actions, 188 sessions, about 46 hours of play, 28 journals, 58 refusals, 66,200 lines shown, 3,317 audio starts.

## Goals

1. The first screen answers "is the game being played, and is that going up or down" without scrolling.
2. The page shows where voyages and features lose people.
3. It looks like the game: the game's colours, type, cards and buttons, larger type, and a cast that speaks.
4. Every figure is honest: no chart shape that implies something that did not happen.

## Non-goals

- Per-captain figures or rankings. The page is open to any captain; the Tally Book covers individual play.
- A second, signed-in operator page. It may come later and nothing here blocks it.
- Records, dice luck and other player-facing trophies. Parked as "nice later".
- Changing the Tally Book, the `/api/stats` feed, or how journals and dialogue history are recorded.
- Astryx, Hallmark or any new framework. The page stays plain HTML, CSS and script like the rest of the game.

## Anti-goals

- A dense dashboard grid. Cramming is a failure even if every number is present.
- A page that looks like a different product from the game.
- A chart or colour that reads as a judgement the data does not support.

## Constraints

- `design/manual-style.md` governs the look: `--deck-*` colours and `--serif`, `--sans`, `--special` fonts from
  Look & Style, no colours of our own for things the deck names, no pale aqua (`--jade-hi`) in panels, nothing
  important under about .9rem, headings in serif with a brass rule, captions in `--special`, personas large and
  flush to an edge. Jade means good, oxblood means bad, brass is trim and headings.
- Every spoken line follows `house_voice.py` (`HOUSE_STYLE`): new lines go in `strings.py` with a clean version
  in `FAMILY`, and `tests/house_voice_test.py` must pass.
- Persona pictures come from the Media Library and rotate; family-friendly screens get clean ones only.
- The current multiplayer voyage stays out of the report until it closes (existing rule, kept).
- The feed stays aggregate: per day and per voyage, never per captain.
- Shared files (`server.py`, `strings.py`) are touched as little as possible and checked in promptly under the
  agent file-lock rules in `CLAUDE.md`.
- The page runs on a Raspberry Pi 5. The report is already cached for 30 seconds and per journal; new figures
  use the same per-journal cache so a page load does not re-read every journal.

## Approaches considered

1. **One page, reordered (chosen).** Keep `/stats` and its illustrated chapters, put a health check on the first
   screen, add the operator sections as chapters. Least work, keeps the approved look. The page gets longer and
   stays totals-only.
2. **Two pages.** `/stats` gets only the look pass; operator depth goes behind the admin sign-in where
   per-captain figures are fair. Best answers, about double the work, two pages to keep in step.
3. **Dense single-screen dashboard.** Fastest to read, discards the Chronicle look, breaks the no-cramming rule.

Anthony chose 1 on 8 December. Everything below works from per-voyage totals, so the admin split is not forced.

## The design

### Order of the page

1. **Masthead and a short hero.** The hero drops from a full screen to roughly half, so the health check starts
   on the first screen at 1280 x 800. Céleste keeps her loop.
2. **Health check** (new, replaces the thin totals strip). Four large figures: active play, sessions, actions,
   and median sitting length (replacing "median gap", which means little). Each shows this period against the
   one before it (last 7 days against the 7 before, or 14 against 14), with the change in plain words and in
   jade when up, oxblood when down. "All records" shows totals with no comparison. Date range control as today.
3. **Activity over time.** Bars, one per day, instead of a line. Days with no play are visibly empty. Time,
   actions and sessions switch as today. Each voyage's span is marked under the bars.
4. **Harbor clock.** The weekday-by-hour heat map as today, with larger cells and labels.
5. **Voyages** (new). One row per closed voyage, newest first: when it ran, real minutes played, game months
   reached, minutes per game month, captains seated (a count, never names), and whether it reached its result
   or stopped early. A small chart above the table shows the game month at which unfinished voyages stopped.
6. **What gets used** (replaces Action mix). The six areas as today, and each area opens to its individual
   actions, so an ignored feature is visible (for example whether Accounts is the bank, shares or estates).
   Bars rather than a donut, so small shares stay readable. One colour family: bar length carries the meaning.
7. **Where it catches** (new). Rule refusals grouped by the action that was refused, most common first.
8. **Time at the table.** Session-length bands as today, in one colour, since a long sitting is not a bad one.
9. **Voices of the harbor.** Lines shown and audio starts as today, plus the share of lines that were heard, and
   a cast table: lines shown and audio starts per speaker, using `cast.speaker_for`. Lines with no speaker are
   grouped as "Unvoiced".
10. **How these numbers are counted**, as today, updated for the new figures.

### Look and feel

- Body and label type rise so nothing important is under .9rem; headline figures are large (about 2.5rem and up).
- Panels use the game's card treatment (`.deck .card` values) and the toggles use the game's button look. No
  hardcoded colours in the script or stylesheet beyond the deck's named tokens and mixes of them.
- Pale aqua is removed. Chart marks use jade mixed into ivory on dark chapters and jade on cream chapters.
- Chapter portraits come from the Media Library by persona, so they rotate like everywhere else. The fixed
  files in `web/assets/harbor-activity/` remain as the fallback when the library has nothing for a persona.
- Each chapter's host says one line about what her chapter shows, chosen by the figures (for example busy,
  quiet, or no records). Lines are number-free so they need no spoken-number formatting, are written in house
  voice with family versions, and are text only on this page: no audio is added.
- Phones: sections stack as today; heat-map cells and bar rows are sized for a thumb.
- Reduced-motion and keyboard behaviour stay as they are today.

### The Hairline figure (a trial)

One interactive isometric line figure, "the harbor at a glance", sits beside the health check: junks at anchor
and lit lamps drawn in brass line on lacquer, with a read-out that follows the pointer through the week. It is
built with the `hairline-create` skill as a throwaway inside the mock-up. It is kept only if Anthony likes it
next to the painted portraits and it can take the game's colours and sit inside the page. If not, it is removed
and the health check stands without it.

### Figures the feed must add

- Per day: actions by individual action type, refusals by refused action type, and session lengths precise
  enough for a median.
- Per closed voyage: first and last action time, active seconds, game months reached, seat count, and whether a
  `game_over` event was recorded.
- Per speaker: lines shown and audio starts, per day so the date range still applies.

Sessions that cross midnight are counted on the day they start, as today; this is noted in the counting notes.

### How it gets built (my calls, not decisions Anthony made)

- Mock-up first, in a new folder `design/stats-operator-preview/`, running without a game server on a snapshot
  of the live feed, as the first design did. Anthony approves the mock-up before the real page changes.
- Then the feed (`harbor_activity.py` and its test, written test-first), then the page files, then the lines in
  `strings.py`.
- The Impeccable skill is used for the look pass and for checking screenshots at desktop and phone sizes; where
  it disagrees with `design/manual-style.md`, the style note wins.
- Verified in a browser at 1440 x 900 and 375 x 812 before it is called done, then deployed to the Pi
  (mad-pihole, 192.168.1.69) only when Anthony says so.

## Calls made after the reviewer's read (mine, for Anthony to overrule)

- **Default date range is 7 days**, not "All records", so the up-or-down comparison shows on first load.
- **What counts as a voyage row.** A journal with at least 20 accepted actions and 5 active minutes. Anything
  smaller is a test run: it is counted in one line under the table ("N brief trials not listed") and stays out
  of the drop-off chart. The game in progress, solo or multiplayer, is never a row until it has a `game_over`
  event or a newer game has started.
- **Finished or stopped early.** Finished means the journal holds a `game_over` event (the check `stats.py`
  already uses). Every other listed voyage is "stopped early" at its last recorded game month.
- **Hosts.** The health check belongs to Céleste, who is already in the hero above it, so it has no second
  portrait. Voyages is hosted by Roxana and Where it catches by Anahit; their fallback pictures are the two
  already drawn for the first mock-up (`design/stats-preview/activity-roxana.webp`, `actions-anahit.webp`),
  copied into `web/assets/harbor-activity/`. No new artwork is needed. The other five hosts stay as they are.
- **Family-friendly screens.** The page reads the screen's Options choice the way the Manual does and asks the
  feed with `family=1`. The feed returns each chapter's host lines in that wording; pictures come from the game's
  own picture library in the browser, which already filters for family screens. `server.py` changes only in
  the existing Harbor Activity handler.
- **Casting is today's.** Per-speaker counts use the current cast for each line, not the cast at the time it
  was shown. The counting notes say so.
- **Refusals** count only seated captains' refused actions (journal rows with a seat), grouped by the row's
  action type, as the feed already filters them.

## Left to the builder

- Exact sizes, spacing and animation timings within the rules above.
- The wording of the comparison ("up 12% on the week before" or similar).
- How the per-action breakdown opens (in place or as a detail view), provided the grid and the detail are never
  both shown for the same area.
- How many host lines each chapter needs to avoid repeating on every visit.
