# /stats Filters Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Clicking the Harbor Clock or the activity chart on `/stats` filters every section of the page to that weekday, hour, day or dragged stretch of days.

**Architecture:** The server adds a sparse per-hour breakdown (`hx`) to each day row of `/api/harbor-activity`, and `picture_use.py` starts counting fetches by hour. The page keeps one filter `{from, to, weekday, hour}`; a pure function `sliceDays()` turns the day rows into filtered day-like rows that every existing section renderer already understands. Bars and figures animate from their previous values.

**Tech Stack:** Python 3.11 stdlib (server), vanilla JS + CSS (page), pytest and plain-assert Python tests, `node` assert tests.

**Spec:** `docs/superpowers/specs/2026-12-08-stats-filters-design.md`

## Global Constraints

- Other agents may be working in `D:\SeaTrader`. Edits check files out through the lock hook; a blocked file is off-limits. Run `python tools/agent_locks/file_lock.py done` when finished.
- Do **not** commit: `harbor_activity.py`, the web files and their tests already carry uncommitted work from other sessions. Anthony decides on commits.
- Do not deploy to the Pi; that's Anthony's call after the build.
- Day keys and hour keys use the **server's local time**, the same as the existing `h` array and day dates.
- Hour keys in JSON are strings `"0"`–`"23"`; only hours with something in them are present.
- A sitting counts in the hour it **begins** (`Math.floor(b / 3600)`).
- Sitting length bands are the existing ones: under 300 s, 300–899 s, 900–1799 s, 1800 s or more.
- Every new motion is switched off under `prefers-reduced-motion: reduce` (the stylesheet's existing block).
- Page wording follows the existing plain, sentence-case style; no new spoken dialogue.

## Review Focus

1. **An hour filter on dates before the picture hour counts began** → Most viewed shows unfiltered counts with a note saying when hour counts began, never an empty gallery. (Task 4 test.)
2. **A sitting that starts at 23:50 and runs past midnight** → counts once, under the day and hour it began; active time splits across both hours and both days. (Task 1 test.)
3. **A filter that matches nothing** (Sunday 4 AM) → every section shows its own "nothing in these dates" empty state, no `NaN`, `-Infinity` or `0%` of 0. (Task 3 test.)
4. **Changing the preset range while a dragged date stretch is set** → the stretch is cleared, not left pointing outside the chart. (Task 5 browser check.)
5. **Shift-click before any day is selected** → acts as a plain click. (Task 5 test.)

---

### Task 1: Hour breakdown in the report

**Files:**
- Modify: `harbor_activity.py` (`_day`, `_seat_activity`, `_journal_days`, `_merge`, `_collect`)
- Test: `tests/harbor_activity_test.py`

**Interfaces:**
- Produces: each row in `report()["days"]` gains `hx: {hourStr: bucket}`, bucket = `{"a": int, "r": int, "t": seconds int, "c": [int]*len(CATEGORIES), "at": {type: n}, "rt": {type: n}, "shown": int, "heard": int, "sp": {who: [shown, heard]}, "mv": {itemId: n}}`. Keys with zero/empty values may be left out of a bucket; consumers treat a missing key as zero/empty. `mv` is filled in Task 2.

- [ ] **Step 1: Write the failing tests**

```python
def test_hour_buckets(monkeypatch, tmp_path):
    noon = _noon()
    # one line shown and one heard at 12:00:05, in the row format test_lines_by_speaker_and_unknown_keys uses
    _setup(monkeypatch, tmp_path, voices=[...two rows at noon + 5 s, heard 0 and heard 1...])
    _journal(tmp_path, "gHours", [
        _event(noon), _event(noon + timedelta(seconds=10), action="bank"),
        _event(noon + timedelta(seconds=12), do="", cat="rejected", a={"type": "buy"}),
        _event(noon + timedelta(hours=2)),
    ])
    day = harbor_activity.report(None)["days"][-1]
    assert set(day["hx"]) == {"12", "14"}
    assert day["hx"]["12"]["a"] == 2 and day["hx"]["12"]["r"] == 1
    assert day["hx"]["12"]["at"] == {"buy": 1, "bank": 1} and day["hx"]["12"]["rt"] == {"buy": 1}
    assert day["hx"]["12"]["t"] == 10
    assert (day["hx"]["12"]["shown"], day["hx"]["12"]["heard"]) == (1, 1)
    assert sum(b["a"] for b in day["hx"].values()) == day["a"]
    json.dumps(day)

def test_active_time_splits_at_the_hour_and_midnight(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    today = datetime.combine(date.today(), datetime.min.time())
    _journal(tmp_path, "gEdge", [_event(today - timedelta(seconds=40)), _event(today + timedelta(seconds=20)),
                                 _event(today + timedelta(minutes=59, seconds=50)),   # idle gap: not counted
                                 _event(today + timedelta(hours=1, seconds=30))])
    yesterday, current = harbor_activity.report(None)["days"]
    assert yesterday["hx"]["23"]["t"] == 40                       # 60 s gap across midnight: 40 s / 20 s
    assert current["hx"]["0"]["t"] == 20 + 10                     # 40 s gap across 01:00: 10 s / 30 s
    assert current["hx"]["1"]["t"] == 30
    for day in (yesterday, current):
        assert sum(b.get("t", 0) for b in day["hx"].values()) == day["t"]
```

The rule they pin: a gap under `IDLE_MS` is split at every hour boundary it crosses (midnight is one of them), and each part goes to the hour and day it falls in.

- [ ] **Step 2: Run and see them fail**

Run: `python -m pytest tests/harbor_activity_test.py -k "hour" -v`
Expected: FAIL with `KeyError: 'hx'`

- [ ] **Step 3: Implement**

- `_day()` gains `"hx": defaultdict(_hour)` with `_hour()` returning the bucket above (Counters for `at`/`rt`, dict for `sp`/`mv`).
- `_journal_days`: wherever an accepted or refused action updates the day, update `day["hx"][local.hour]` the same way.
- `_seat_activity`: replace the midnight-only split with a split at each hour boundary between `last` and `current` (midnight falls out of it), adding to both `days[d]["t"]` and `days[d]["hx"][h]["t"]`.
- `_merge`: merge `hx` bucket by bucket (ints add, lists add elementwise, Counters update, `sp` adds pairs).
- `_collect`: the usage-history loop also adds `shown`/`heard`/`sp` to `days[day]["hx"][local.hour]`. When building `rows`, convert each bucket's `t` from ms to seconds (`round(t / 1000)`) and emit `hx` with string keys.

- [ ] **Step 4: Run the whole Harbor Activity suite**

Run: `python -m pytest tests/harbor_activity_test.py -v`
Expected: all pass (existing 14 + new).

- [ ] **Step 5: Measure the payload**

Before Step 3, note the byte size of `http://localhost:8798/api/harbor-activity` (Pi-data preview). After, restart that preview and note it again. Record both numbers for the handoff; above roughly 3× the old size, raise it with Anthony before going on.

---

### Task 2: Pictures counted by hour

**Files:**
- Modify: `picture_use.py` (`record`, `_load`, `daily`)
- Modify: `harbor_activity.py` (`_views`, `_collect`)
- Test: `tests/picture_use_test.py`, `tests/harbor_activity_test.py`

**Interfaces:**
- Produces: `picture_use.daily()` returns an extra key `"hours": {"YYYY-MM-DD": {"H": {url: count}}}` (H is `"0"`–`"23"`), trimmed with the same `KEEP_DAYS` as `"days"`; a damaged or missing `hours` reads as `{}`.
- Produces: `report()` gains `"mediaHourlySince": "YYYY-MM-DD" | None` (first day with hour counts) and each day's `hx[h]["mv"]` holds `{itemId: n}`, subject to the same library, family and `hidden_from` rules as `mv`.

- [ ] **Step 1: Write the failing tests**

In `tests/picture_use_test.py`, update the existing exact `daily()` assertion to include
`"hours": {today: {str(time.localtime().tm_hour): {"/media/a.webp": 2, "/media/c.mp4": 1}}}` and the damaged-file assertion to include `"hours": {}`.
In `tests/harbor_activity_test.py`, `test_picture_views_by_hour`: monkeypatch `picture_use.daily` to return one hour bucket for a known library item and assert `day["hx"]["12"]["mv"] == {itemId: n}` and `report["mediaHourlySince"] == today.isoformat()`. Use the existing media-library test setup if one exists in that file; otherwise monkeypatch `media.load`.

- [ ] **Step 2: Run and see them fail**

Run: `python tests/picture_use_test.py` → AssertionError; `python -m pytest tests/harbor_activity_test.py -k picture -v` → FAIL.

- [ ] **Step 3: Implement** — `record()` bumps `d["hours"][today][hour][path]` beside the day count and trims old days of `hours` together with `days`; `daily()` copies it the way it copies `days`. `_views` returns `by_hour` (`{date: {hour: {itemId: n}}}`) and `hourly_since` as two extra tuple members; `_collect` puts them into `hx` and the report.

- [ ] **Step 4: Run both suites** — `python tests/picture_use_test.py` prints nothing and exits 0; `python -m pytest tests/harbor_activity_test.py -v` all pass.

---

### Task 3: Slicing the days (pure functions)

**Files:**
- Modify: `web/harbor-activity.js` (top "figures" section and `module.exports`)
- Test: `tests/harbor_activity_page_test.cjs`

**Interfaces:**
- Consumes: day rows with `hx`, `ss` from Tasks 1–2.
- Produces:
  - `sliceDays(days, {from = null, to = null, weekday = null, hour = null}) -> days[]` — keeps days with `from <= date <= to` (either bound may be null) and, if `weekday !== null`, `weekdayOf(date) === weekday`. With `hour !== null` each kept day becomes `{date, a, r, t, shown, heard, c, at, rt, sp, mv, h, ss, sl, d, s}` built from `hx[String(hour)]` (missing bucket → zeros/empties), `h` all zeros except `h[hour] = a`, `ss` only sittings with `Math.floor(b / 3600) === hour`, and `sl`, `d`, `s` recomputed from that `ss`. Without `hour`, days pass through unchanged. Never mutates its input.
  - `filteredPeriods(all, range, filter) -> {base, days, before}` — `base` = `periods(all, range).days` (what the timeline spans); `days` = `sliceDays(base, filter)`; `before` = if `filter.from`/`filter.to` set, the equal-length run of calendar days just before `from` (null if not all on record), else `periods(all, range).before`; then sliced by the same `weekday`/`hour`.
  - `lengthBand(seconds) -> 0|1|2|3` — the existing bands.

- [ ] **Step 1: Write the failing tests**

```js
const {sliceDays, filteredPeriods, lengthBand} = require("../web/harbor-activity.js");
const row = (date, extra = {}) => ({date, a: 3, r: 1, t: 90, s: 2, shown: 2, heard: 1, h: Array(24).fill(0),
  c: [3,0,0,0,0,0], d: [2,0,0,0], at: {buy: 3}, rt: {buy: 1}, sp: {}, mv: {}, sl: [30, 60],
  ss: [{b: 10 * 3600 + 5, l: 30, a: 1}, {b: 22 * 3600, l: 2000, a: 2}],
  hx: {"10": {a: 1, t: 30, at: {buy: 1}}, "22": {a: 2, r: 1, t: 60, at: {buy: 2}, rt: {buy: 1}}}, ...extra});
const fri = "2026-12-04", sat = "2026-12-05";
assert.deepEqual(sliceDays([row(fri), row(sat)], {weekday: 4}).map(d => d.date), [fri]);
assert.deepEqual(sliceDays([row(fri), row(sat)], {from: sat}).map(d => d.date), [sat]);
const ten = sliceDays([row(fri)], {hour: 10})[0];
assert.equal(ten.a, 1); assert.equal(ten.r, 0); assert.equal(ten.t, 30);
assert.equal(ten.h[10], 1); assert.equal(ten.h.reduce((x, y) => x + y), 1);
assert.deepEqual(ten.ss.map(s => s.a), [1]); assert.deepEqual(ten.sl, [30]); assert.equal(ten.s, 1);
assert.deepEqual(ten.d, [1, 0, 0, 0]);
const empty = sliceDays([row(fri)], {hour: 4})[0];          // Review Focus 3
assert.equal(empty.a, 0); assert.deepEqual(empty.ss, []); assert.deepEqual(empty.at, {}); assert.deepEqual(empty.c, [0,0,0,0,0,0]);
assert.equal(lengthBand(299), 0); assert.equal(lengthBand(300), 1); assert.equal(lengthBand(1800), 3);
const all = ["2026-12-01","2026-12-02","2026-12-03","2026-12-04","2026-12-05"].map(d => row(d));
const p = filteredPeriods(all, "all", {from: "2026-12-04", to: "2026-12-05"});
assert.deepEqual(p.before.map(d => d.date), ["2026-12-02", "2026-12-03"]);
assert.equal(filteredPeriods(all, "all", {from: "2026-12-01", to: "2026-12-02"}).before, null);
assert.equal(all[0].hx["10"].a, 1);                         // input untouched
```

- [ ] **Step 2: Run and see it fail** — `node tests/harbor_activity_page_test.cjs` → `TypeError: sliceDays is not a function`.
- [ ] **Step 3: Implement** the three functions in the "figures" section and add them to `module.exports`.
- [ ] **Step 4: Run** — `node tests/harbor_activity_page_test.cjs` exits 0.

---

### Task 4: The filter on the page — Harbor Clock, chips, every section

**Files:**
- Modify: `web/harbor-activity.js` (state, `selected`, `render`, `harborClock`, `drill`, `closeDrills`, `gallery`, `voyages`, range handler)
- Modify: `web/harbor-activity.html` (filter bar markup under the range header, cache-bust query strings)
- Modify: `web/harbor-activity.css` (filter bar, chips, sticky, selected/dimmed clock cells, inline sitting list)
- Test: `tests/harbor_activity_page_test.cjs` (pure helpers only), browser check

**Interfaces:**
- Consumes: `sliceDays`, `filteredPeriods` (Task 3).
- Produces: `state.filter = {from: null, to: null, weekday: null, hour: null}`; `setFilter(changes)` merges, re-renders, keeps focus on the control used; `selected()` returns `filteredPeriods(activity.days, state.range, state.filter)`.

Rendering rules (decided here, not in the spec):
- **Harbor Clock** draws from `sliceDays(base, {from, to})` — dates only — so every square stays visible and clickable. The chosen square, row or column gets `aria-pressed="true"`; the rest dim (`.heatmap.filtered .heat-cell:not(.on)`).
- Square click → `setFilter({weekday, hour})`; clicking the active square clears both. Weekday labels and hour labels become buttons: row → `{weekday, hour: null}`, column → `{weekday: null, hour}` (the hour header needs a button for each of the 24 columns, visually only the existing four labels plus a thin hit strip). Same-again clears.
- The sittings list no longer replaces the chart: while a weekday/hour is set, `clock-drill` shows the `sittingsAt(...)` list **under** the clock with no Back button. `drill()` gains `{inline: true}` which skips hiding `chart` parts.
- **Every other section** renders from `selected().days`; `health()` compares with `selected().before`; `hosts()` mood uses the same.
- **Voyages** take only date-filtered voyages (overlapping `from`–`to`); with weekday or hour set, show the note "Voyages aren't filtered by hour or weekday."
- **Most viewed** with an hour set and the first shown day before `activity.mediaHourlySince` (or it is null): use the date-only counts and set the dek to "Counts by hour began {day}; these show the whole day." / "Counts by hour begin with the next picture shown; these show the whole day." (Review Focus 1.)
- **Filter bar** (`#filter-bar`, `role="region" aria-label="Filters"`, hidden when empty): chips in the order dates, weekday, hour — "Dec 2–5" or "Dec 4", "Fridays", "10 AM" — each a button "✕ remove", plus "Clear all". `position: sticky; top: 0` with the deck background. `Esc` anywhere clears all (unless a text field has focus).
- Choosing a preset range clears `from`/`to` (Review Focus 4).

- [ ] **Step 1: Write a failing test for the chip text** — export `filterChips(filter) -> [{key, text}]`; assert `filterChips({from: "2026-12-02", to: "2026-12-05", weekday: 4, hour: 10})` gives texts `["Dec 2–5", "Fridays", "10 AM"]`, `{from: "2026-12-04", to: "2026-12-04"}` gives `["Dec 4"]`, and `{from: "2026-11-30", to: "2026-12-02"}` gives `["Nov 30 – Dec 2"]`.
- [ ] **Step 2: Run** — `node tests/harbor_activity_page_test.cjs` fails on `filterChips`.
- [ ] **Step 3: Implement** the helper, then the page wiring above.
- [ ] **Step 4: Run tests** — node test exits 0; `python -m pytest tests/harbor_activity_test.py -q` still green.
- [ ] **Step 5: Browser check** on the Pi-data preview (`http://localhost:8798/stats`, or start `crimson-ledger-pi-data` if no other chat holds it): click Friday 10 AM → chips "Fridays" "10 AM", the four tiles, What gets used, Where it catches, Time at the table, Voices and Most viewed all change; Voyages shows its note; Sunday 4 AM gives empty states with no NaN; Esc clears; keyboard Enter on a square works. Screenshot the filtered page.

---

### Task 5: Drag to choose dates on the activity chart

**Files:**
- Modify: `web/harbor-activity.js` (`timeline`), `web/harbor-activity.css`
- Test: `tests/harbor_activity_page_test.cjs`, browser check

**Interfaces:**
- Consumes: `setFilter` (Task 4).
- Produces: `dragRange(anchorIndex, currentIndex, dates) -> {from, to}` (pure, ordered either way) and `extendRange(filter, index, dates) -> {from, to}` (shift-click: keeps the selection's edge farther from `index` and moves the other edge to `index`; with no `from`, acts as a plain click on `index` — Review Focus 5).

Behaviour:
- The timeline spans `selected().base`, values sliced by weekday/hour only (so the line reflects "Fridays at 10 AM" across the whole span).
- `pointerdown` on a day sets the anchor and captures the pointer; `pointermove` paints a band (`.plot-band`, `--from`/`--to` percentages as `.plot-spans` uses); `pointerup` → `setFilter(dragRange(...))`. A press that doesn't move is a click: `setFilter({from: d, to: d})`; clicking the only selected day again clears the dates.
- Shift-click or Shift+Enter → `setFilter(extendRange(state.filter, index, dates))`.
- The selected stretch stays drawn as the band; days outside it dim.
- While a date is set, `daily-drill` shows that stretch's `sittingsAt` list inline under the chart (only when the stretch is one day; longer stretches show none — the list would be long).
- Touch: `touch-action: pan-y` on the field so vertical scroll still works; a horizontal drag selects.

- [ ] **Step 1: Write the failing tests** — `dragRange(5, 2, dates)` → `{from: dates[2], to: dates[5]}`; `dragRange(3, 3, dates)` → single day; `extendRange({from: dates[2], to: dates[2]}, 6, dates)` → `{from: dates[2], to: dates[6]}`; `extendRange({from: dates[4], to: dates[6]}, 1, dates)` → `{from: dates[1], to: dates[4]}`; `extendRange({from: null, to: null}, 3, dates)` → `{from: dates[3], to: dates[3]}`.
- [ ] **Step 2: Run** — fails on `dragRange`.
- [ ] **Step 3: Implement** the helpers and the pointer handling.
- [ ] **Step 4: Run** — node test exits 0.
- [ ] **Step 5: Browser check** — drag Dec 2→Dec 5: chip "Dec 2–5", band drawn, sections change, top tiles compare with Nov 28–Dec 1 (or say not enough earlier days). Switch 7 days → 14 days: date chip gone (Review Focus 4). Drag at the mobile preset (375 px): page still scrolls vertically. Reset the viewport to desktop afterwards.

---

### Task 6: Motion between filters

**Files:**
- Modify: `web/harbor-activity.js` (`bars`, `health`, `harborClock`), `web/harbor-activity.css`
- Test: browser check (motion has no unit test)

Behaviour:
- `bars()` keeps a `Map` of previous `--length` per `(section, row name)`; each new fill gets `--from` set to its old length (0 if new) and the `grow` keyframes run `from --from` to `--length` over 400 ms. First render keeps today's scroll-in animation.
- `health()` counts each `.figure-value` from its previous number to the new one over 400 ms with `requestAnimationFrame` (durations format through `duration()` at each frame).
- `harborClock()` updates the 168 existing cells' `--heat` and labels in place when the grid already exists, so a `transition: background-color .4s` runs; rebuild only on first render.
- All three skip straight to the end under `prefers-reduced-motion: reduce` (check `still.matches`; CSS transitions are already cut in the reduced-motion block — add the new ones there).

- [ ] **Step 1: Implement** the three changes.
- [ ] **Step 2: Browser check** — toggle Friday 10 AM on and off: bars slide, tile numbers count, squares fade; with `resize_window colorScheme` unchanged, emulate reduced motion via devtools-equivalent `matchMedia` check in `javascript_tool` (read `getComputedStyle(cell).transitionDuration` is `0s` when the media query matches). No console errors.
- [ ] **Step 3: Full test run** — `python -m pytest tests/harbor_activity_test.py -q`, `python tests/picture_use_test.py`, `node tests/harbor_activity_page_test.cjs`, `node tests/media_rotate_test.cjs` all pass. Then `python tools/agent_locks/file_lock.py done`.
