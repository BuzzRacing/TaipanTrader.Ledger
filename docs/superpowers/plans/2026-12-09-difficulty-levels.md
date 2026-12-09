# Difficulty Levels Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Lock each game to one of three difficulty levels with frozen numbers, add five economy dials, and show,
record and filter the level everywhere a game appears.

**Architecture:** The level and its frozen dials live in game state (`s["difficulty"]`). A single `Game.use_level()`
copies them into the engine's global `MULT`, which every read site already uses; the five new dials are read
through `engine.mult(key)` at their sites. The journal's `meta.json` carries the level so the Tally Book, Chronicle
and Balance Lab can label and filter by it. Screens share one level mark (`web/waters.js` + `web/waters.css`).

**Tech Stack:** Python 3.11 standard library (engine, server), vanilla JS/CSS pages, pytest, node for `.cjs` tests.

**Spec:** `docs/superpowers/specs/2026-12-09-difficulty-levels-design.md` (read it first). Mockups:
`/mockups/difficulty.html` (`web/mockups/difficulty.html`), panels numbered 1–10.

## Global Constraints

- Level keys are exactly `easy`, `normal`, `hard`; names stay "Calm waters", "Trade winds", "Typhoon season".
- Shipped dial values, verbatim: `start_debt` 0.5 / 1.0 / 1.5; `spread` 0.75 / 1.0 / 1.3; `purse` 1.3 / 1.0 / 0.75;
  `swings` 0.8 / 1.0 / 1.25; `shocks` 0.75 / 1.0 / 1.3 (easy / normal / hard). Existing dials unchanged.
- Level colours: Calm `#6fbf9b`, Trade `#e2b24a`, Typhoon `#8fb0d6`. No red for any level.
- A game without `s["difficulty"]` and a journal without `difficulty` in `meta.json` read as `normal`.
- Every new player-visible string goes in `strings.py` with a `FAMILY` version (see `CLAUDE.md` "Writing dialogue").
- Shared files `engine.py`, `strings.py`, `config.py`, `server.py` are lock-managed: Edit/Write checks them out;
  check in with `python tools/agent_locks/file_lock.py done` when a task is finished. No folder-wide git commands.
- Run the whole Python suite with `python -m pytest tests -q` before each commit; it must stay green.

## Review Focus

1. **Admin save during a running game** must leave that game's `MULT` untouched (server calls `engine.configure`
   on every save, which today resets `MULT` from the admin level). Test in Task 2.
2. **Host changes level in the lobby after captains have joined**: every house starts with the new level's cash
   and debt, not the level they joined under. Test in Task 2.
3. **A saved game from before this change** (no `s["difficulty"]`) loads as Trade winds, freezes Trade's current
   numbers, and plays on. Test in Task 2.
4. **Family-friendly rating** never shows an adult lobby picture, including when only the adult picture exists for
   a slot (the card shows no picture rather than the adult one). Test in Task 9.
5. **Tally filter with no matching games** (e.g. 50y × Typhoon) shows an empty state, not an error or the
   unfiltered numbers. Test in Task 4.

---

### Task 1: Level presets: five new dials, exactly three levels

**Files:**
- Modify: `config.py:110-120` (DEFAULTS presets), `config.py:815-835` (Difficulty field and table columns),
  `config.py` dict-table validation (~2213) for fixed keys
- Test: `tests/config_test.py`

**Interfaces:**
- Produces: preset dict keys `start_debt`, `spread`, `purse`, `swings`, `shocks` (floats) in every preset; the
  table spec for `difficulty.presets` gains `"fixed_keys": ["easy", "normal", "hard"]`.

- [ ] **Step 1: Write the failing tests** in `tests/config_test.py`:
  - `test_new_dials_filled_from_shipped_values`: validate a config whose presets lack the five dials (copy the
    shape of `config/settings.json`); assert `cfg["difficulty"]["presets"]["hard"]["spread"] == 1.3`,
    `["easy"]["purse"] == 1.3`, `["normal"]["shocks"] == 1.0`, and `["hard"]["jail"] == 1.5`.
  - `test_saved_dial_kept`: presets with `hard.spread = 2.0` validate to `2.0`.
  - `test_presets_fixed_to_three_keys`: a config with an extra key `brutal`, or missing `hard`, returns an error
    naming "Difficulty levels"; renaming the `name` field of `hard` is accepted.
- [ ] **Step 2: Run** `python -m pytest tests/config_test.py -q` — expect the three new tests to FAIL.
- [ ] **Step 3: Implement.** Add the five values to the three DEFAULTS presets. Add five `C(...)` columns
  (`num`, min 0, max 5, step 0.05, `default=1.0`) with labels "Starting debt", "Trading gap", "Dealers' purse",
  "Price swings", "Market shocks" and one-line help in the style of the existing columns (the existing
  `default` mechanism at ~2226 fills missing dials from the shipped value per key). Add `"fixed_keys"` to the
  table spec; in validation, when `fixed_keys` is set, error if the row keys differ from it. Relabel the field
  `difficulty.level` to "Next game starts on" with help "The level the lobby offers first. A game in progress
  keeps the level and numbers it started with."
- [ ] **Step 4: Run** `python -m pytest tests/config_test.py -q` — PASS.
- [ ] **Step 5: Commit** `config.py tests/config_test.py` — "Add five economy dials and fix difficulty to three levels".

### Task 2: The level belongs to the game, frozen at start

**Files:**
- Modify: `engine.py` (module helper near `MULT` ~47; `configure` ~224; `Game.__init__` ~594; `_new_state` ~750;
  `reconcile` ~955; `join` ~1106-1140; `act` "settings" ~4017; `_start` ~4074; static info ~7846)
- Modify: `jail.py:65,92-101`
- Modify: `server.py:166` (after `engine.configure`, re-apply the running game's level), `server.py:1535`
- Create: `tests/difficulty_test.py`

**Interfaces:**
- Produces:
  - `engine.mult(key: str, default: float = 1.0) -> float` — `MULT.get(key, default)` as float.
  - `engine.LEVELS = ("easy", "normal", "hard")`.
  - `s["difficulty"] = {"level": str, "dials": dict | None}`; `dials` is `None` in the lobby, the full preset
    copy from `_start()` on.
  - `Game.level() -> str` (key) and `Game.use_level() -> None` (sets global `MULT` from frozen dials, else from
    `CFG["difficulty"]["presets"][level]`).
  - Settings action accepts `{"type": "settings", "difficulty": "hard"}` (with or without `years`), host and
    lobby only (refused with the existing `e.host_settings` otherwise; unknown key refused with new string
    `e.difficulty`). Also refused once `s["start_at"]` (the countdown) is set.
  - Static info key `"difficulty"` becomes `{"key", "name"}`; `server.py:1535` `"mode"` sends the game's level name.

- [ ] **Step 1: Write the failing tests** in `tests/difficulty_test.py` (setup like `tests/jail_test.py`: validated
  defaults, `engine.configure(cfg)`):
  - `test_new_game_takes_next_game_level`: cfg level `hard` → `Game(seed=1).level() == "hard"`, `engine.MULT["name"] == "Typhoon season"`.
  - `test_lobby_change_and_lock`: join Ann; host sets `difficulty: "easy"` → `level() == "easy"`; after
    `start`, setting `difficulty` raises `GameError`.
  - `test_cash_and_debt_dealt_at_start`: join Ann under `normal`, switch to `hard`, start → Ann's cash ==
    `int(3500 * 0.7)` and debt == `5000 * 1.5`; under `easy` → `int(3500 * 1.5)` and `2500`.
  - `test_late_joiner_dealt_from_locked_level`: start under `hard`, then join Bea → Bea's cash/debt use hard.
  - `test_numbers_frozen_against_admin_edit`: start under `hard`; edit cfg `hard.pirates = 3.0`,
    `engine.configure(cfg)`, `g.use_level()` → `engine.MULT["pirates"] == 1.4`; a new `Game` built after
    that sees 3.0 in the lobby.
  - `test_old_save_reads_normal`: build state from a started game, delete `s["difficulty"]`, `Game(state=...)`
    → `level() == "normal"` and dials frozen from the current normal preset.
  - `test_mult_default`: `engine.mult("nonexistent") == 1.0`.
- [ ] **Step 2: Run** `python -m pytest tests/difficulty_test.py -q` — FAIL.
- [ ] **Step 3: Implement** the interfaces above. `configure` keeps loading `MULT` from the admin level (lobby
  default). `Game.__init__` calls `use_level()` after state is set; `reconcile` adds a missing
  `s["difficulty"]` (`normal`, dials frozen if the phase isn't `lobby`). `_start()` freezes
  `dials = copy.deepcopy(preset)`, calls `use_level()`, then sets every seated house's `cash` from
  `R["start"]["cash"] * mult("start_cash")` and `debt` from `R["start"]["debt"] * mult("start_debt")` and
  rewrites their `l.arrive` log line. `join` uses the same two formulas (correct after start; overwritten at
  start for lobby joiners). In `server.py`, after `engine.configure(...)` call `HUB.game.use_level()` when a
  game exists. `jail.mult()` (`jail.py:92-101`) becomes `engine.mult("jail")`; its guess-from-`seizure`
  fallback and `jail.DIFFICULTY` go (Task 1 guarantees every preset has `jail`).
- [ ] **Step 4: Run** `python -m pytest tests -q` — all PASS (existing tests that set `engine.MULT[...]` directly
  still work because they set it after building the game; fix any that build a game afterwards by setting
  `MULT` after `Game(...)`).
- [ ] **Step 5: Commit** `engine.py jail.py server.py strings.py tests/difficulty_test.py` — "Lock the difficulty level and its numbers to each game".

### Task 3: Economy dials at their read sites

**Files:**
- Modify: `engine.py` spread (~1274), dealers' purse (~1302), monthly price move (~5990), shock (~5947),
  ban (~5965), windfall (~859), static info spread numbers sent to the Captain screen (~3812)
- Test: `tests/difficulty_test.py`

**Interfaces:**
- Consumes: `engine.mult(key)` from Task 2.

- [ ] **Step 1: Write the failing tests:**
  - `test_spread_scales`: with `MULT["spread"] = 1.3`, the spread function's result is 1.3× its value at 1.0 for
    the same player and port. Same for `purse` (×0.75).
  - `test_event_chances_scale`: capture `dice` events for one month with `shocks` 1.3; the logged `odds` for
    `shock`, `ban` and `windfall` equal 1.3× the rule values (`min(1.0, ...)`).
  - `test_swings_scale`: monthly price move standard deviation input is `vol_of(g) * vol_mult * mult("swings")`
    (assert via two runs with the same seed: log-move at `swings=2` is exactly 2× the move at 1).
  - `test_captain_spread_numbers_scaled`: the payload at ~3812 sends `spread_base` and `spread_swing` already
    multiplied by `mult("spread")`.
- [ ] **Step 2: Run** — FAIL.
- [ ] **Step 3: Implement** by multiplying at each site with `mult("spread")`, `mult("purse")`, `mult("swings")`,
  `mult("shocks")` (clamped to 1.0 for chances).
- [ ] **Step 4: Run** `python -m pytest tests -q` — PASS.
- [ ] **Step 5: Commit** `engine.py tests/difficulty_test.py` — "Apply the economy dials".

### Task 4: Journal, Tally Book data and Chronicle carry the level

**Files:**
- Modify: `journal.py:201-216` (`_touch_meta`), `stats.py:1138-1145` (`voyage`), `stats.py:1156+` (`career`),
  `server.py:1770+` (`_stats_get`), `chronicle.py:245-283` (book facts)
- Test: `tests/stats_test.py`, `tests/chronicle_test.py`

**Interfaces:**
- Produces:
  - `meta.json` key `"difficulty": str` (level key).
  - `stats.voyage(...)["game"]["difficulty"]: str`.
  - `stats.career(name, running_gid=None, running_pid=None, links=None, years=None, level=None) -> dict`; each
    game row carries `"difficulty"`; payload gains `"all": [{"years": int, "difficulty": str}, ...]` for every
    game regardless of filter, and every other figure counts only matching games.
  - `/api/stats?scope=career&years=10&level=hard` passes both through (absent/`all` = no filter).
  - `chronicle.book(gid)["difficulty"]: str`.

- [ ] **Step 1: Write the failing tests:** meta written with `difficulty`; old meta without it reads `normal` in
  `voyage` and `career`; `career(..., level="hard")` over two fixture games (one `normal`, one `hard`) returns
  one game, `totals["games"] == 1`, and `all` lists both; `career(..., years=50, level="hard")` returns
  `games == []`, `totals["games"] == 0` without raising (Review Focus 5); `book(gid)["difficulty"]`.
- [ ] **Step 2: Run** `python -m pytest tests/stats_test.py tests/chronicle_test.py -q` — FAIL.
- [ ] **Step 3: Implement.** In `career`, read the level/years from the journal meta and `continue` before any
  summing when they don't match.
- [ ] **Step 4: Run** `python -m pytest tests -q` — PASS.
- [ ] **Step 5: Commit** — "Record the level in the journal and filter the career view by it".

### Task 5: The shared level mark and strings

**Files:**
- Create: `web/waters.js`, `web/waters.css`
- Modify: `strings.py` (+ `FAMILY`)
- Test: `tests/waters_test.cjs`

**Interfaces:**
- Produces (global `Waters`):
  - `Waters.icon(key) -> string` (inline SVG, symbols from mockup panel 1: swells / sail / storm eye).
  - `Waters.mark(key, name) -> string` — `<span class="waters-mark waters-<key>">` icon + full name.
  - `Waters.chip(key, short) -> string` — `<span class="waters-chip waters-<key>">` icon + short name.
  - CSS classes `waters-easy|normal|hard` with the Global Constraints colours.
- Strings (keys and wording; FAMILY versions identical unless noted): `waters.label` "Waters",
  `waters.short.easy|normal|hard` "Calm" / "Trade" / "Typhoon", `waters.locked` "Set when the voyage began",
  `waters.pop.title` "{name}: this table's waters, set when the voyage began.",
  `waters.pop.easy|normal|hard` — three or four short lines each in plain words (Typhoon's as mockup panel 3;
  Calm and Trade by the same pattern), `lobby.waters` "Waters", `lobby.blurb.easy|normal|hard` (mockup
  panel 4 text), `e.difficulty` "Choose Calm waters, Trade winds or Typhoon season.",
  `st.f.length` "Length", `st.f.waters` "Waters", `st.f.all` "All", `st.f.none` "No voyages match these filters.",
  `st.f.sum` labels per mockup panel 7.
- [ ] **Step 1: Write the failing test** `tests/waters_test.cjs`: load `waters.js` in a `vm` context; `chip("hard","Typhoon")`
  contains `waters-hard` and `Typhoon`; `icon("easy")` starts with `<svg`; an unknown key falls back to `normal`.
- [ ] **Step 2: Run** `node tests/waters_test.cjs` — FAIL.
- [ ] **Step 3: Implement**, then run `python tests/house_voice_test.py` (strings check).
- [ ] **Step 4: Run** both tests — PASS.
- [ ] **Step 5: Commit** — "Add the shared level mark and its strings".

### Task 6: Captain screen, lobby, Board and Chronicle show the level

**Files:**
- Modify: `web/thresholds.js:73-76` (lobby), `web/player.js` (house header chip + pop-up), `web/board.js:44`
  (header), `web/table.js` (header beside the date), `web/chronicle.js` (title plate facts, ~484), and each
  page's HTML to include `waters.css` / `waters.js`
- Test: `tests/thresholds_test.cjs`

**Interfaces:**
- Consumes: `Waters.*` (Task 5); static info `difficulty: {key, name}` (Task 2); `book.difficulty` (Task 4);
  settings action `difficulty` (Task 2); lobby picture slots `scene / waters_<key>` role `background` (Task 9).

- [ ] **Step 1: Write the failing test** in `tests/thresholds_test.cjs`: the host lobby renders three
  `data-act="waters"` buttons with `aria-pressed` on the current level and disabled when `S.start_at` is set
  or for a guest; the summary row shows the level via `Waters.mark`.
- [ ] **Step 2: Run** `node tests/thresholds_test.cjs` — FAIL.
- [ ] **Step 3: Implement.** Lobby cards per mockup panel 4 (picture from `Media.choose("scene",
  ["waters_" + key], "background")`, text over the dark left fade); `player.js` routes `waters` to
  `act("settings", {difficulty})`. Captain chip + pop-up per panel 3. Board/Table header and Chronicle plate per
  panels 2 and 8.
- [ ] **Step 4: Run** the `.cjs` test — PASS; then open `/` (lobby and a running game), `/board`, `/table`,
  `/chronicle` in the browser on the dev server and compare with mockup panels 2, 3, 4, 8 under both ratings.
- [ ] **Step 5: Commit** — "Show the level on the Captain screen, lobby, Board, Table and Chronicle".

### Task 7: Admin: locked game level, level cards, per-level restore, top strip

**Files:**
- Modify: `web/admin.js` (`tableHtml` ~322: a `level_cards` renderer when `tb.path === "difficulty.presets"`;
  restore handler ~889; game status ~698 and top strip gauges ~739), `web/admin.css`, `server.py` admin status
  payload (send `difficulty: {key, name, dials}` of the running game)
- Test: `tests/admin_levels_test.cjs`

**Interfaces:**
- Consumes: `A.defaults` (already on the page), `Waters.*`, status payload `difficulty`.
- Produces: restore button `data-reset="difficulty.presets.<key>"` (the existing `d.reset` path handler restores
  one key when given a dotted path).

- [ ] **Step 1: Write the failing test** `tests/admin_levels_test.cjs`: rendering the presets table gives three
  cards, no Add or Remove controls; a dial differing from `A.defaults` carries class `changed` and the footer
  names it ("Pirates (shipped 1.4)"); clicking restore on `hard` resets only `hard`.
- [ ] **Step 2: Run** `node tests/admin_levels_test.cjs` — FAIL.
- [ ] **Step 3: Implement** per mockup panels 5 and 6 (dials grouped "At sea" / "Money & markets"; "This game"
  row with padlock and a `<details>` "Numbers as started" listing the frozen dials) and a "Waters" gauge in
  the top strip after "Months left" (panel 2).
- [ ] **Step 4: Run** the test — PASS; check `/admin` in the browser: edit a Typhoon dial, save, confirm the
  running game's "Numbers as started" is unchanged.
- [ ] **Step 5: Commit** — "Admin: level cards, per-level restore and the locked game level".

### Task 8: Tally Book filters

**Files:**
- Modify: `web/stats.js` (career view), `web/stats.css`
- Test: `tests/stats_filters_test.cjs`

**Interfaces:**
- Consumes: `/api/stats?scope=career&years=&level=` and the `all` list (Task 4); `Waters.chip`.

- [ ] **Step 1: Write the failing test:** the filter bar builds Length options from `D.lengths` and Waters
  options from the three keys, each with its count from `all`; choosing both requests
  `scope=career&years=10&level=hard`; an empty result renders `st.f.none`.
- [ ] **Step 2: Run** `node tests/stats_filters_test.cjs` — FAIL.
- [ ] **Step 3: Implement** per mockup panel 7 (chips with counts, summary line, level chip on every game row,
  filter kept in `sessionStorage`).
- [ ] **Step 4: Run** the test — PASS; check `/stats` career view in the browser.
- [ ] **Step 5: Commit** — "Tally Book: filter the career view by length and level".

### Task 9: Lobby pictures in the Media Library

**Files:**
- Modify: `media.py:153` (`SCENES`: add `["waters_easy", "Waters: Calm waters (lobby card)"]`,
  `["waters_normal", ...Trade winds...]`, `["waters_hard", ...Typhoon season...]`)
- Move: six files from `web/mockups/difficulty-art/` into `web/media/scene/waters_<key>/` (clean) and
  `web/media/scene/waters_<key>/nsfw/` (adult; the folder name marks them NSFW), then run "Scan folders"
- Delete: `web/mockups/difficulty-art/` (and point `web/mockups/difficulty.html` at the library files)
- Test: `tests/media_rotate_test.cjs` (or the existing media test that covers NSFW filtering)

- [ ] **Step 1: Write the failing test:** with rating `family`, `Media.choose("scene", ["waters_hard"], "background")`
  returns the clean item; with only an NSFW item in the slot it returns `null` (Review Focus 4); with
  `historical` it may return either.
- [ ] **Step 2: Run** — FAIL (no subject yet).
- [ ] **Step 3: Implement** the `SCENES` entries, move the files, scan, confirm `config/media.json` lists six items
  (three `nsfw: true`).
- [ ] **Step 4: Run** the test — PASS; lobby in the browser under both ratings matches mockup panel 4.
- [ ] **Step 5: Commit** `media.py` and tests (`web/media/` is already gitignored, so the pictures stay out of
  git) — "Lobby level pictures".

### Task 10: Balance Lab per level

**Files:**
- Modify: `balance_lab.py:42-64` (`play`), `balance_lab.py:327-360` (`RUNNER.start/_run`), `aggregate`;
  `server.py:1880-1900` (`_balance_run`, status report); `web/balance-lab.js` (~31-37, ~173)
- Test: `tests/balance_lab_test.py`

**Interfaces:**
- Produces: `play(cfg, seed, years=10, n_players=4, level="normal")` sends
  `{"type": "settings", "years": years, "difficulty": level}`; record gains `"level"`.
  `RUNNER.start(cfg_saved, cfg_proposed, years, n_players, games, levels: list[str])`; result is
  `{level: {"saved": [...], "proposed": [...]}}`. `/api/balance/run` body takes `level` in
  `easy|normal|hard|all`.

- [ ] **Step 1: Write the failing tests:** `play(cfg, 1, years=1, n_players=2, level="hard")` → record level
  `hard` and the game's `MULT["name"] == "Typhoon season"`; a 3-game run with `levels=["easy","hard"]` uses
  seeds 1–3 for both levels.
- [ ] **Step 2: Run** `python -m pytest tests/balance_lab_test.py -q` — FAIL.
- [ ] **Step 3: Implement**, with the picker and per-level report columns from mockup panel 9.
- [ ] **Step 4: Run** `python -m pytest tests -q` — PASS; run a 50-game "All three" lab in the browser and
  confirm three columns.
- [ ] **Step 5: Commit** — "Balance Lab: run the bots at a chosen level or all three".

### Task 11: Whole-feature check

- [ ] **Step 1:** `python -m pytest tests -q` and every `node tests/*.cjs` touched above — all PASS.
- [ ] **Step 2:** On the dev server: start a lobby, switch levels, start, confirm cash/debt; save an admin edit
  to the playing level and confirm nothing changes in the game; finish a 1-year game and see it labelled and
  filterable in the Tally Book and Chronicle; both ratings.
- [ ] **Step 3:** `python tools/agent_locks/file_lock.py done`. Pi deploy is a separate decision for Anthony
  (follow the "deploy only your own changes" practice).
