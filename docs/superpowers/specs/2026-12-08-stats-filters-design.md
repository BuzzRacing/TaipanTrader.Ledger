# /stats: click-to-filter and drag-to-pick-dates

## Why
Anthony uses Harbor Activity (`/stats`) to understand how the game is really played. Today each chart answers its
own question and the only lens over the whole page is three fixed ranges (7 days, 14 days, All records). He wants
to ask cross-cutting questions — "what do people do on Friday mornings?", "what happened between Dec 2 and Dec 5?" —
by clicking the charts themselves, with every section answering for that slice.

## Goals
- Click a Harbor Clock square and the whole page filters to that weekday and hour.
- Click a weekday label (row) or hour label (column) on the Harbor Clock to filter to just that weekday or that hour.
- Click a day on the activity chart to filter to that day; drag across days to filter to that stretch.
- Filters combine (Dec 2–5 + Fridays + 10 AM) and are shown as removable chips; one control clears them all.
- Sections slide to their new values instead of redrawing, unless reduced motion is on.

## Non-goals
- Filtering by voyage (needs per-sitting data; a later step if wanted).
- Live updating, compare mode, links that keep the filter, shortcuts (separate ideas, not this build).
- Any change to the game itself or to what players see.

## Anti-goals
- A filter that quietly doesn't apply. Any section that can't honour a filter says so in its own words.
- Mixing filtered and unfiltered numbers in one figure without saying so.
- A heavy page: the report download must stay small enough to load quickly on the Pi.

## Approaches considered
- **A. Page-only.** Dates and weekdays filter everything from the existing per-day totals; hour squares keep their
  drill-down. No server change, but cannot answer hour questions.
- **B. Hour-level (chosen).** The server also sends each day's counts split by hour, only for hours with play, so
  any Harbor Clock square filters the whole page.
- **C. Every sitting.** The server sends each sitting with its own counts; filters on anything including a voyage.
  Largest rebuild and download; more than this needs now.

Anthony picked **B**: the hour question is the reason to build this.

## Design

### Data (server)
- `harbor_activity.py`: each day row gains `hx`, a sparse map of hour (`"0"`–`"23"`) to that hour's counts: actions
  `a`, refusals `r`, area counts `c`, action types `at`, refused types `rt`, active seconds `t`, lines shown/heard and
  speakers (`shown`, `heard`, `sp`), and pictures/clips viewed `mv`. Hours with nothing are left out.
- Active play time is split at hour boundaries the same way it is split at midnight today.
- Sittings are counted in the hour they begin (they already carry their start time `b`), so sitting counts, lengths
  and length bands filter by start hour.
- **Most viewed** (`picture_use.py`) only keeps counts by day. It gains counts by day *and hour*, kept for the same
  60 days, starting from deploy. For dates before that, an hour filter leaves Most viewed unfiltered by hour and its
  note says when hour counts began — the same pattern its note already uses for daily counts.  *(Claude's call.)*
- Voices already carry exact times, so speaker counts split by hour from all history.

### Filter (page)
- One filter state: dates (from–to, or the preset range), weekday, hour. Every section is computed from the days
  that match, reduced to the matching hours when an hour or weekday is set.
- **Harbor Clock:** a square sets weekday + hour; a row label sets weekday; a column label sets hour. Clicking the
  active one again clears it. The selected square stays highlighted, others dim. The existing list of sittings for
  that square still opens below it.
- **Activity over time:** a click (or tap) sets one day. A drag shows a shaded band and sets the stretch on release;
  shift-click extends from the selected day (keyboard: Shift+Enter). The 7 / 14 / All buttons set how much the
  chart spans; a dragged stretch sits inside that span as a shaded band and a date chip, and choosing another
  span clears it.  *(Changed while planning: was a "Custom" button state.)*
- **Filter bar:** under the date header, chips such as "Dec 2–5", "Fridays", "10 AM", each with ✕, and "Clear all".
  Esc clears all. The bar sticks to the top while scrolling once a filter is set.  *(Claude's call.)*
- **Comparison figures** in the top tiles compare with the same length of time just before, under the same
  weekday/hour filter.
- **Voyages** are filtered by dates only (a voyage isn't split by hour); with a weekday or hour set, the section
  says "Voyages aren't filtered by hour or weekday."
- **Hosts' quotes** take their busy/quiet mood from the filtered slice, as they do from the date range now.

### Motion
- Bars, sparklines and the clock squares transition to new values (~400 ms); big figures count to their new value.
- With reduced motion, everything snaps.

### Tests
- `tests/harbor_activity_test.py`: hour buckets, time split across an hour boundary, sittings by start hour.
- `tests/picture_use_test.py`: hour counts recorded and trimmed with the day counts.
- `tests/harbor_activity_page_test.cjs`: the slicing function (dates × weekday × hour) and the comparison period.
- Checked in the browser against the Pi-data preview (port 8798).

## Left to the builder
- Exact visual of chips, the drag band and the dimmed state, within the existing Crimson Ledger styling.
- Whether the slicing runs per render or is cached per filter.
- Payload: measure the report size before and after on real Pi data and report it.
