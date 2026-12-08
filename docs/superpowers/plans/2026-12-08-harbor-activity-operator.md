# Harbor Activity for the Operator: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn `/stats` into a page that tells the person running the game whether it is healthy and where it loses people, in the game's own look.

**Architecture:** The feed (`harbor_activity.py`) grows additive fields first, so the live page keeps working and the mock-up can use real figures. A static mock-up in `design/stats-operator-preview/` is built on a snapshot of that feed and approved by Anthony. Only then are the three live page files rewritten from the mock-up.

**Tech Stack:** Python 3.11 standard library, pytest, plain HTML/CSS/JS, the game's `web/media.js` picture library, the `hairline-create` and `impeccable` skills.

**Spec:** `docs/superpowers/specs/2026-12-08-harbor-activity-operator-design.md`

## Global Constraints

- Read `CLAUDE.md` (file locks) and `design/manual-style.md` before touching anything. A blocked file is off-limits.
- Colours and fonts only from `--deck-*`, `--serif`, `--sans`, `--special`, `--title` and `color-mix()` of them. No `--jade-hi` in panels. No hex colours in `harbor-activity.js`.
- Nothing important under `.9rem`. Headline figures `2.5rem` or larger.
- Jade = good, oxblood = bad, brass = trim and headings. Colour is never used for a meaning the data lacks.
- The feed stays aggregate: per day and per voyage, never per captain. No captain names or ids leave the server.
- The game in progress never appears as a voyage row; a live multiplayer game stays out of every figure (existing rule).
- Every spoken line follows `house_voice.HOUSE_STYLE`, lives in `strings.py` with a clean version in `FAMILY`, and contains no numbers. `tests/house_voice_test.py` passes.
- Existing feed fields keep their names and meaning. New fields are additions.
- `server.py` changes only inside `_harbor_activity_get` and its one call site. `strings.py` gains only `ha.*` keys.
- No git commits, no deploy to the Pi (192.168.1.69). Anthony commits with his own update script and says when to deploy. Run `python tools/agent_locks/file_lock.py done` when a task's files are finished.
- Tests: `python -m pytest tests/harbor_activity_test.py -q` (and the house voice test where named).

## Calls that differ from the spec (mine)

- **Feed before mock-up.** The spec says mock-up first. The mock-up needs figures the feed does not yet produce, and the additions are invisible to the live page, so Tasks 1-4 come first.
- **Pictures are chosen in the browser, not by the feed.** The game's `web/media.js` already rotates and filters pictures for family screens from `/api/info`. The page uses it as the Manual does; the feed supplies only the host lines.
- **Mock-up figures** come from the local journals unless a copy of the Pi's journals is found on disk; the mock-up says which on its counting note.

## Review Focus

1. A 7-day range with no play in it, or none in the 7 days before: the comparison says "no play the week before" and never shows `NaN`, `Infinity` or a percentage. (Task 6)
2. A dialogue-history line whose key is no longer in `strings.py` or the cast: counted under "Unvoiced", no error. (Task 3)
3. A journal with cut-off lines, rows lacking `turn`, or actions but no `game_over`: still a row, months shown as recorded, marked stopped early. (Task 2)
4. The picture library empty or `/api/info` failing: every chapter shows its fixed fallback picture and the figures still load. (Task 8)
5. No journals at all, or only the game in progress: the existing "no records" messages show, and no new section renders empty frames. (Tasks 2, 8)

---

### Task 1: Per-action, refusal and session figures

**Files:**
- Modify: `harbor_activity.py`
- Test: `tests/harbor_activity_test.py`

**Interfaces:**
- Produces, on every day row: `at: dict[str, int]` (accepted actions by journal `type`), `rt: dict[str, int]` (refusals by refused type, read from the rejected row's `a["type"]`, `"unknown"` when absent), `sl: list[int]` (length in seconds of each session that started that day).
- Produces on the report: `actionAreas: dict[str, list[str]]` (the `CATEGORIES` mapping, so the page can group `at`; types not listed belong to "Other").

- [ ] **Step 1: Write the failing test** `test_action_types_refusals_and_session_lengths` using the existing `_event`, `_journal`, `_setup` helpers: one seat doing `buy`, `buy`, `bank` 10 seconds apart, then `sail` 400 seconds later, plus one rejected row with `a={"type": "buy_ship"}` and one with no `a`.

```python
    day = report["days"][-1]
    assert day["at"] == {"buy": 2, "bank": 1, "sail": 1}
    assert day["rt"] == {"buy_ship": 1}          # a rejected row without an action is not counted, as today
    assert sorted(day["sl"]) == [0, 20]
    assert report["actionAreas"]["Market"] == ["buy", "sell", "buy_lot", "counter", "depot"]
```

- [ ] **Step 2: Run** `python -m pytest tests/harbor_activity_test.py -q`. Expected: the new test fails on `KeyError: 'at'`.
- [ ] **Step 3: Implement.** Add `at` and `rt` as `Counter` and `sl` as a list in `_day()`; fill them in `_journal_days` and `_session`; merge them in `_merge` (counters update, lists extend); emit plain dicts and lists in `_collect`.
- [ ] **Step 4: Run the tests.** Expected: all pass, including the three existing tests unchanged.

### Task 2: Voyage rows

**Files:**
- Modify: `harbor_activity.py`
- Test: `tests/harbor_activity_test.py`

**Interfaces:**
- Produces on the report: `voyages: list[dict]`, newest first, each `{"start": "YYYY-MM-DD", "end": "YYYY-MM-DD", "active": int seconds, "actions": int, "months": int, "seats": int, "finished": bool}`; and `trials: int`.
- Constants: `VOYAGE_MIN_ACTIONS = 20`, `VOYAGE_MIN_ACTIVE_S = 300`.
- Rules: a journal below either minimum adds 1 to `trials` and is not a row. `months` is the highest `turn` on any row of the journal (0 when none carries one). `finished` is true when any row has `type == "game_over"`. `seats` is the number of distinct `pid` with accepted actions. The journal whose id equals `current_game` is skipped unless it is finished. `private_game` is skipped as today.

- [ ] **Step 1: Write the failing tests.**

```python
def test_voyage_rows_trials_and_the_game_in_progress(monkeypatch, tmp_path):
    # gDone: 25 actions over 10 minutes by two seats, turns up to 14, then a game_over row
    # gQuit: 25 actions over 10 minutes by one seat, turns up to 6, a cut-off last line, one row without "turn"
    # gTiny: 3 actions
    # gNow:  25 actions over 10 minutes, no game_over, passed as current_game
    report = harbor_activity.report("gNow")
    rows = {(v["months"], v["seats"], v["finished"]) for v in report["voyages"]}
    assert rows == {(14, 2, True), (6, 1, False)}
    assert report["trials"] == 1
    assert all(set(v) == {"start", "end", "active", "actions", "months", "seats", "finished"} for v in report["voyages"])

def test_no_journals_gives_empty_voyages(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    report = harbor_activity.report(None)
    assert (report["voyages"], report["trials"], report["days"]) == ([], 0, [])
```

- [ ] **Step 2: Run.** Expected: both fail on `KeyError: 'voyages'`.
- [ ] **Step 3: Implement.** Have `_journal_days` also return a voyage summary (it is already cached per journal by path, mtime and size); build `voyages` and `trials` in `_collect`, which now also receives `current_game`. Keep seat ids inside the function: only the count is returned.
- [ ] **Step 4: Run the tests.** Expected: all pass.

### Task 3: Lines shown and heard, by speaker

**Files:**
- Modify: `harbor_activity.py`
- Test: `tests/harbor_activity_test.py`

**Interfaces:**
- Consumes: `cast.speaker_for(cfg, key) -> str` (character id, `""` for silent) and `cast.character(cfg, cid)["name"]`.
- Produces: `report(current_game, private_game=None, cfg=None, family=False)`. On every day row `sp: dict[str, list[int]]` mapping character id to `[shown, heard]`, with `""` for unvoiced. On the report `castNames: dict[str, str]` for every id that appears. With `cfg=None` every line is counted under `""`.
- `cfg` and `family` join the cache key through hashable stand-ins (`id(cfg)`, `family`).

- [ ] **Step 1: Write the failing test** `test_lines_by_speaker_and_unknown_keys`: a small `cfg` with `{"voice": {"lines": {"k.one": "crier"}}, "characters": {"crier": {"name": "Tilly Marsh"}}}`; history rows for `k.one` shown twice and heard once, and for `gone.key` shown once.

```python
    day = report["days"][-1]
    assert day["sp"] == {"crier": [2, 1], "": [1, 0]}
    assert report["castNames"] == {"crier": "Tilly Marsh"}
    assert (day["shown"], day["heard"]) == (3, 1)
```

- [ ] **Step 2: Run.** Expected: fails on the unexpected `cfg` argument.
- [ ] **Step 3: Implement.** Look the speaker up inside a `try` that treats `KeyError` and `TypeError` as unvoiced; do not catch anything wider.
- [ ] **Step 4: Run the tests.** Expected: all pass.

### Task 4: Host lines and the family switch

**Files:**
- Modify: `strings.py` (new `ha.say.*` keys in `EN` and `FAMILY`), `harbor_activity.py`, `server.py` (`_harbor_activity_get` and its call site at the `/api/harbor-activity` route)
- Test: `tests/harbor_activity_test.py`, `tests/house_voice_test.py`

**Interfaces:**
- Keys: `ha.say.<chapter>.<mood>` for chapters `health` (Céleste, `bookkeeper`), `tide` (Li Yue, `pirate`), `clock` (Marlowe, `taxlady`), `voyages` (Roxana, `narrator`), `used` (Lau, `comprador`), `catches` (Anahit, `gamemaster`), `sittings` (Tang, `shipwright`), `voices` (Tilly, `crier`), and moods `busy`, `quiet`, `none`. Twenty-four lines, each with a family version.
- Produces on the report: `say: dict[str, dict[str, str]]` (chapter, then mood, then wording), in family wording when `family` is true; and `hosts: dict[str, str]` (chapter to character id).
- `_harbor_activity_get(self, query)` reads `family=1` as the Manual feed does and passes `engine.CFG` and the flag to `report`.

- [ ] **Step 1: Read** `house_voice.py` (`HOUSE_STYLE`) and each host's card in `cast.py` before writing a word.
- [ ] **Step 2: Write the failing test** `test_host_lines_follow_the_family_switch`: `report(None, cfg=engine.CFG)["say"]` has exactly the eight chapters with the three moods each, every value a non-empty string with no digit in it; with `family=True` each value equals `strings.FAMILY["ha.say.<chapter>.<mood>"]`.
- [ ] **Step 3: Run.** Expected: fails on `KeyError: 'say'`.
- [ ] **Step 4: Write the 24 lines and their family versions**, each a single sentence in the host's own voice about what her chapter shows in that mood. Add the report fields and the server change.
- [ ] **Step 5: Run** `python -m pytest tests/harbor_activity_test.py tests/house_voice_test.py -q`. Expected: all pass. If the house voice test wants a casting entry for the new keys, add it where that test points and nowhere else.

### Task 5: Snapshot and mock-up scaffold

**Files:**
- Create: `tools/harbor_snapshot.py`, `design/stats-operator-preview/index.html`, `design/stats-operator-preview/preview.css`, `design/stats-operator-preview/preview.js`, `design/stats-operator-preview/snapshot.js` (generated), `design/stats-operator-preview/README.md`
- Modify: `.claude/launch.json` (add `stats-operator-preview`: `python -m http.server 8792 --directory design/stats-operator-preview`)

**Interfaces:**
- `python tools/harbor_snapshot.py [journals_folder]` writes `snapshot.js` as `window.HARBOR_SNAPSHOT = {...}` holding `report(None, cfg=engine.CFG)` plus the resolved theme colours and fonts, and prints the journal count and source folder. Without an argument it uses `journal.GAMES`.
- `preview.js` reads `window.HARBOR_SNAPSHOT` wherever the live script would fetch the feed, so Task 8 swaps one function.

- [ ] **Step 1:** Look for a copy of the Pi's journals on this PC (a `games` folder holding more than six game folders, outside `D:\SeaTrader\games`). Use it if found; otherwise use the local journals.
- [ ] **Step 2:** Write the snapshot tool and run it. Expected: it prints the source and a journal count, and `snapshot.js` parses in Node (`node -e "global.window={};require('./design/stats-operator-preview/snapshot.js');console.log(window.HARBOR_SNAPSHOT.voyages.length)"`).
- [ ] **Step 3:** Copy the current page's markup, styles and script into the three preview files as the starting point, with the fixed pictures referenced from `../../web/assets/harbor-activity/` and Roxana's and Anahit's from `../stats-preview/`.
- [ ] **Step 4:** Start `stats-operator-preview` with the preview tool and confirm the copied page renders with the snapshot's figures.

### Task 6: The mock-up's figures and sections

**Files:**
- Modify: `design/stats-operator-preview/index.html`, `preview.css`, `preview.js`

**Interfaces (pure functions in `preview.js`, kept when the script moves to the live page):**
- `compare(now: number, before: number) -> {text: string, tone: "up" | "down" | "flat" | "none"}`. `before === 0 && now === 0` gives `{text: "no play in either period", tone: "none"}`; `before === 0` gives `{text: "no play the period before", tone: "none"}`; otherwise a rounded percentage, `flat` within 2%.
- `medianSitting(days) -> number` seconds, from `sl`; `0` when there are no sessions.
- `mood(days, allDays) -> "busy" | "quiet" | "none"`: `none` when the range has no actions, `busy` when its actions per day are at least the all-records figure, else `quiet`.

- [ ] **Step 1: Write the checks** as `design/stats-operator-preview/preview.test.cjs`, run with `node`:

```js
assert.deepEqual(compare(0, 0), {text: "no play in either period", tone: "none"});
assert.deepEqual(compare(5, 0), {text: "no play the period before", tone: "none"});
assert.equal(compare(112, 100).tone, "up");
assert.equal(compare(101, 100).tone, "flat");
assert.equal(compare(50, 100).tone, "down");
assert.ok(!/NaN|Infinity/.test(JSON.stringify([compare(0, 0), compare(3, 0), compare(0, 3)])));
assert.equal(medianSitting([{sl: []}]), 0);
assert.equal(medianSitting([{sl: [60, 600]}, {sl: [120]}]), 120);
assert.equal(mood([{a: 0}], [{a: 10}]), "none");
```

- [ ] **Step 2: Run** `node design/stats-operator-preview/preview.test.cjs`. Expected: fails, functions undefined.
- [ ] **Step 3: Implement the three functions**, exported for Node behind a `typeof module` check, and run the checks to green.
- [ ] **Step 4: Build the page in the spec's order** (spec, "Order of the page", items 1-10): half-height hero; health check with four large figures and `compare` text; daily bars with voyage spans marked beneath; harbor clock; Voyages chart and table with the "N brief trials not listed" line; What gets used as bars that open to individual actions (the area list hides while one area's detail shows); Where it catches; Time at the table in one colour; Voices with the share heard and the cast table; counting notes. The default range is 7 days. Each chapter shows its host's line for the range's `mood`.
- [ ] **Step 5: Apply the look rules** from Global Constraints and the spec's "Look and feel", using the `impeccable` skill for the pass. Card values come from `.deck .card` in `web/deck.css`; buttons from the deck's button rules.

### Task 7: The Hairline harbor trial

**Files:**
- Create: `design/stats-operator-preview/harbor-figure.js` (and whatever single file the skill's build step emits)
- Modify: `design/stats-operator-preview/index.html`, `preview.css`

**Interfaces:**
- Consumes the snapshot's `days` for the last 7 days: one junk at anchor per voyage active in the range (cap 8), lamp brightness by hour from `h`.
- Produces a figure mounted beside the health check on screens 880px and wider, hidden below that, with a text read-out and a `prefers-reduced-motion` still pose.

- [ ] **Step 1:** Invoke the `hairline-create` skill with the concept already chosen ("the harbor at a glance": junks at anchor and lit lamps; the pointer sweeps the week; the read-out names the day and its active time). Follow its rules, build and validate steps exactly; do not edit its kernel.
- [ ] **Step 2:** Stroke in `var(--deck-brass)` on the lacquer background. If the kernel cannot take the game's colours or cannot mount inside an existing page, stop, leave the figure out, and record why in the preview README.
- [ ] **Step 3:** Run the skill's validator. Expected: it passes.

### Task 8: Mock-up check and approval gate

- [ ] **Step 1:** In the preview browser at 1440 x 900 and 375 x 812, screenshot every section in the 7-day, 14-day and all-records ranges. Check: no text under `.9rem` that matters, no clipped or overlapping text, health check visible without scrolling at 1280 x 800, heat-map cells at least 16px tall on the phone, no console errors.
- [ ] **Step 2:** Fix what the screenshots show and look again.
- [ ] **Step 3: STOP. Show Anthony the mock-up** with the screenshots and ask for approval, and separately whether the Hairline figure stays. Nothing below starts until he approves. If the figure is declined, delete it from the mock-up first.

### Task 9: The live page

**Files:**
- Modify: `web/harbor-activity.html`, `web/harbor-activity.css`, `web/harbor-activity.js`, `README.md` (the Harbor Activity paragraph), `design/stats-preview/README.md` (one line pointing to the new preview)
- Create: `web/assets/harbor-activity/voyages-roxana.webp`, `web/assets/harbor-activity/catches-anahit.webp` (copies of `design/stats-preview/activity-roxana.webp` and `actions-anahit.webp`); the figure file if it was approved
- Test: `tests/harbor_activity_test.py`, `tests/picture_use_test.py`

**Interfaces:**
- Consumes the approved mock-up files and the feed fields from Tasks 1-4.
- The page loads `/media.js` and `/api/info` and calls `Media.setup(info.media)` the way `web/manual.js` does, asks the feed with `family=1` when `screenFamily()` is true, and places each host with the library's picture for that character. When the library has none, or `/api/info` fails, the chapter's fixed file shows and the failure is logged to the console once.

- [ ] **Step 1:** Add to `tests/harbor_activity_test.py` a check that the served `/stats` page names every section id (`health`, `daily`, `harbor-clock`, `voyages`, `used`, `catches`, `sessions`, `voices-chapter`) and contains no `#` hex colour in `web/harbor-activity.js`. Run it. Expected: fails.
- [ ] **Step 2:** Move the mock-up into the three live files, replacing the snapshot read with the feed fetch and the relative picture paths with `/assets/harbor-activity/`. Bump the `?v=` on the stylesheet and script links.
- [ ] **Step 3:** Run `python -m pytest tests/harbor_activity_test.py tests/picture_use_test.py tests/house_voice_test.py -q`. Expected: all pass.
- [ ] **Step 4:** Start `crimson-ledger-dev2` with the preview tool, open `/stats`, and repeat Task 8 Step 1's checks. Then block `/api/info` once (rename the fetch URL in the console) and confirm the fallback pictures show and the figures still load. Then switch the screen to family-friendly and confirm the lines change.
- [ ] **Step 5:** Update the README paragraph and the counting notes on the page (casting is today's; sittings are counted on the day they start; what a brief trial is).
- [ ] **Step 6:** Run `python tools/agent_locks/file_lock.py done`. Report to Anthony with screenshots, and ask whether to deploy to the Pi.

---

## Added 8 Dec 2026 after the mock-up review (Anthony's two requests)

**Every chapter is one screen tall.** `.chapter { min-height: 100svh }` on every width; the masthead, hero and
health check together make the first screen. A chapter with more content than fits (phones mostly) grows.

**Most viewed pictures and clips** (chapter `#gallery`, host `bookmaker`, lines `ha.say.gallery.*` already in
`harbor_activity_text.py`). The mock-up shows sample counts because the game keeps no record of what it shows.
Superseded the same day: the game already counts picture and clip fetches (`picture_use.py`, since 28 Nov
2026), so no new reporting from the screens was built. What was built instead:

- `picture_use.py`: each fetch is also counted under its day (`"days"` in `journal/picture_use.json`);
  `daily()` returns totals and day counts; `/stats` and its stylesheet count as looking, not showing.
- `harbor_activity.py`: `media {id: {u, t, title, kind, subject, po}}`, `mediaAll {id: n}`, per-day `mv {id: n}`,
  `mediaSince`, `mediaDailySince`. Left out: files not in the library, kinds brand / reference / other / captain,
  and NSFW items when the table or the asking screen is family-friendly.
- Page: "All records" shows totals since counting began; 7 and 14 days use the day counts and say when they began.
