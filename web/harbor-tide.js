"use strict";
/* Harbor Activity: the Activity over time chapter (web/harbor-activity.js hands it the days and its helpers).
   The days drawn as a tide with a ship riding it, the period before as a dashed ghost, story pins with Admiral
   Li Yue's word on each, records, a replay, the days split by area, a card for the day pointed at, faces on the
   peaks, the week ahead at this pace, and the days laid over each other by weekday. Colours come from the
   stylesheet (theme.css through harbor-tide.css), never from here. */

/* ---------- figures (no page needed; checked by tests/harbor_tide_test.cjs) ---------- */

const TIDE_DAY_MS = 24 * 3600 * 1000;
const tideShift = (date, count) => new Date(Date.parse(`${date}T12:00:00Z`) + count * TIDE_DAY_MS).toISOString().slice(0, 10);
const tideGap = (from, to) => Math.round((Date.parse(`${to}T12:00:00Z`) - Date.parse(`${from}T12:00:00Z`)) / TIDE_DAY_MS);
const tideWeekday = date => (new Date(`${date}T12:00:00Z`).getUTCDay() + 6) % 7;
const played = day => day.a > 0;

/* The chart's figure for a day: "c" (by area) stacks the day's actions, so its height is the actions. */
function tideValue(day, measure) {
  return measure === "c" ? day.a : day[measure];
}

/* Runs of play on consecutive calendar days, as indexes into days: [{from, to, length}], oldest first. */
function playedRuns(days) {
  const runs = [];
  days.forEach((day, index) => {
    if (!played(day)) return;
    const last = runs[runs.length - 1];
    if (last && last.to === index - 1 && tideGap(days[index - 1].date, day.date) === 1) { last.to = index; last.length += 1; }
    else runs.push({from: index, to: index, length: 1});
  });
  return runs;
}

/* The record tiles over the chart, from the days it shows. Busiest day and quietest stretch go by active play;
   the streak is the most recent run of play in every record (all). A quietest week needs two weeks to choose from. */
function records(days, all) {
  const lit = days.map((day, index) => ({day, index}));
  const busiest = lit.reduce((best, entry) => !best || entry.day.t > best.day.t ? entry : best, null);
  let longest = null;
  for (const {day, index} of lit) for (const seconds of day.sl || []) if (!longest || seconds > longest.seconds) longest = {index, seconds};
  const runs = playedRuns(all), latest = runs[runs.length - 1];
  const streak = latest ? {length: latest.length, from: all[latest.from].date, to: all[latest.to].date} : {length: 0, from: null, to: null};
  let quiet = null;
  if (days.length >= 14) {
    for (let start = 0; start + 7 <= days.length; start++) {
      if (tideGap(days[start].date, days[start + 6].date) !== 6) continue;
      const total = days.slice(start, start + 7).reduce((sum, day) => sum + day.t, 0);
      if (!quiet || total < quiet.value) quiet = {from: start, to: start + 6, value: total, week: true};
    }
  }
  if (!quiet && days.length) {
    const low = lit.reduce((least, entry) => !least || entry.day.t < least.day.t ? entry : least, null);
    quiet = {from: low.index, to: low.index, value: low.day.t, week: false};
  }
  return {busiest: busiest && busiest.day.t > 0 ? {index: busiest.index, value: busiest.day.t} : null,
    longest: longest && longest.seconds > 0 ? longest : null, streak, quiet};
}

/* The moments worth a pin, at most one a day and four in all, in the order the chart reads them. A busiest day
   that beats every record is the record. A run needs three days; a return, three empty days before it. */
const PIN_ORDER = ["record", "finished", "streak", "return", "peak", "stopped", "longest"];
function storyPins(days, all, voyages, valueOf, limit = 4) {
  if (!days.length) return [];
  const found = [];
  const values = days.map(valueOf);
  const top = Math.max(...values);
  if (top > 0 && days.length >= 3) {
    const index = values.indexOf(top), best = Math.max(...all.map(valueOf));
    found.push({kind: top >= best && all.length > days.length ? "record" : "peak", index, value: top});
  }
  let longest = null;
  days.forEach((day, index) => { for (const seconds of day.sl || []) if (seconds > 0 && (!longest || seconds > longest.value)) longest = {index, value: seconds}; });
  if (longest) found.push({kind: "longest", ...longest});
  const dates = days.map(day => day.date);
  for (const finished of [true, false]) {
    const ended = voyages.filter(voyage => !!voyage.finished === finished && dates.includes(voyage.end))
      .sort((a, b) => a.end < b.end ? 1 : a.end > b.end ? -1 : 0)[0];
    if (ended) found.push({kind: finished ? "finished" : "stopped", index: dates.indexOf(ended.end), value: ended.worth ?? null, voyage: ended});
  }
  const run = playedRuns(days).filter(entry => entry.length >= 3).sort((a, b) => b.length - a.length || b.to - a.to)[0];
  if (run) found.push({kind: "streak", index: run.to, value: run.length});
  const playedDates = all.filter(played).map(day => day.date);
  for (let index = days.length - 1; index >= 0; index--) {
    const at = playedDates.indexOf(days[index].date);
    if (at > 0 && tideGap(playedDates[at - 1], playedDates[at]) >= 4) {
      found.push({kind: "return", index, value: tideGap(playedDates[at - 1], playedDates[at]) - 1});
      break;
    }
  }
  const taken = new Set(), pins = [];
  for (const pin of found.sort((a, b) => PIN_ORDER.indexOf(a.kind) - PIN_ORDER.indexOf(b.kind))) {
    if (taken.has(pin.index) || pins.length >= limit) continue;
    taken.add(pin.index);
    pins.push(pin);
  }
  return pins.sort((a, b) => a.index - b.index);
}

/* The stacked bands for the days split by area: for each area its bottom and top on every day. */
function stackLevels(days, areas) {
  const floor = days.map(() => 0);
  return Array.from({length: areas}, (_, area) => {
    const bottom = [...floor];
    days.forEach((day, index) => { floor[index] += (day.c || [])[area] || 0; });
    return {bottom, top: [...floor]};
  });
}

/* The week ahead at the pace of the last seven days shown (fewer when fewer are shown). */
function pace(values, ahead = 7) {
  const recent = values.slice(-7);
  const perDay = recent.length ? recent.reduce((sum, value) => sum + value, 0) / recent.length : 0;
  return {perDay, total: perDay * ahead, ahead, from: recent.length};
}

/* Where the voyage in progress would be in a week at its pace so far: game months gained per calendar day, from
   its sittings in these days. Nothing when it has not moved, or has been at sea for less than two days. */
function livePace(days, ahead = 7) {
  const marks = days.flatMap(day => (day.ss || []).filter(sitting => sitting.v === "live" && sitting.m).map(sitting => ({date: day.date, from: sitting.m[0], to: sitting.m[1]})));
  if (!marks.length) return null;
  const first = marks.reduce((a, b) => a.date < b.date || (a.date === b.date && a.from <= b.from) ? a : b);
  const last = marks.reduce((a, b) => a.date > b.date || (a.date === b.date && a.to >= b.to) ? a : b);
  const span = tideGap(first.date, last.date), gained = last.to - first.from;
  if (span < 1 || gained <= 0) return null;
  return {month: last.to, ahead: Math.round(last.to + gained / span * ahead), by: tideShift(last.date, ahead)};
}

/* The days laid over each other by weekday, Monday first: each calendar week's figures (a day inside the dates
   with nothing on record is a quiet day, a day outside them is missing) and each weekday's average. */
function weekRhythm(days, valueOf) {
  if (!days.length) return {weeks: [], average: Array(7).fill(null), counts: Array(7).fill(0)};
  const byDate = new Map(days.map(day => [day.date, day]));
  const first = days[0].date, last = days[days.length - 1].date;
  const weeks = [];
  for (let start = tideShift(first, -tideWeekday(first)); start <= last; start = tideShift(start, 7)) {
    weeks.push({start, values: Array.from({length: 7}, (_, weekday) => {
      const date = tideShift(start, weekday);
      if (date < first || date > last) return null;
      return byDate.has(date) ? valueOf(byDate.get(date)) : 0;
    })});
  }
  const counts = Array(7).fill(0), sums = Array(7).fill(0);
  for (const week of weeks) week.values.forEach((value, weekday) => { if (value !== null) { counts[weekday] += 1; sums[weekday] += value; } });
  return {weeks, average: sums.map((sum, weekday) => counts[weekday] ? sum / counts[weekday] : null), counts};
}

/* Who was heard most on a day (lines shown), "" for lines with no speaker left out; null when nobody spoke. */
function topSpeaker(day) {
  const ranked = Object.entries(day.sp || {}).filter(([who, [lines]]) => who && lines > 0).sort((a, b) => b[1][0] - a[1][0] || (a[0] < b[0] ? -1 : 1));
  return ranked.length ? ranked[0][0] : null;
}

/* The picture or clip a day showed most that the library still holds, or null. */
function topViewed(day, library) {
  const ranked = Object.entries(day.mv || {}).filter(([id, count]) => count > 0 && library[id]).sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
  return ranked.length ? {...library[ranked[0][0]], id: ranked[0][0], count: ranked[0][1]} : null;
}

/* The highest days, up to n of them, that have any figure at all: where the faces sit. */
function peakIndexes(values, n = 3) {
  return values.map((value, index) => ({value, index})).filter(entry => entry.value > 0)
    .sort((a, b) => b.value - a.value || a.index - b.index).slice(0, n).map(entry => entry.index);
}

/* A net worth line for a small box 100 by 100. Worth runs from hundreds to billions, so it climbs by powers of ten. */
function sparkPoints(values) {
  if (!values || !values.length) return "";
  const logs = values.map(value => Math.log10(Math.max(1, value)));
  const low = Math.min(...logs), high = Math.max(...logs);
  const x = index => values.length === 1 ? 50 : index / (values.length - 1) * 100;
  return logs.map((value, index) => `${x(index).toFixed(1)},${(high > low ? 100 - (value - low) / (high - low) * 100 : 50).toFixed(1)}`).join(" ");
}

if (typeof module !== "undefined") module.exports = {tideValue, playedRuns, records, storyPins, stackLevels, pace, livePace, weekRhythm, topSpeaker, topViewed, peakIndexes, sparkPoints};

/* ---------- the chapter ---------- */

if (typeof document !== "undefined") window.HarborTide = (() => {
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  const view = {mode: "days", cast: false, last: -1};
  let replaying = 0;

  const SHIP = `<svg viewBox="0 0 40 32" aria-hidden="true"><path class="tide-ship-sail" d="M19 2 L19 22 L6 22 C9 15 12 8 19 2 Z M22 5 L22 22 L33 22 C31 16 27 10 22 5 Z"/><path class="tide-ship-hull" d="M2 23 L38 23 L33 30 L8 30 Z"/></svg>`;

  function ceiling(peak, measure) {
    if (measure === "t") return Math.max(3600, Math.ceil(peak / 3600) * 3600);
    if (measure === "s") return Math.max(4, Math.ceil(peak / 4) * 4);
    const step = peak < 20 ? 4 : peak < 100 ? 20 : peak < 1000 ? 100 : 500;
    return Math.max(step, Math.ceil(peak / step) * step);
  }

  /* The figure as words ("2h 10m of play", "40 actions") and as a short mark ("2h 10m", "40"). */
  const measured = (kit, value, measure) => measure === "t" ? `${kit.duration(value)} of play`
    : kit.plural(Math.round(value), measure === "s" ? "sitting" : measure === "a" && kit.state.filter.area !== null ? `${kit.state.filter.area} action` : "action");
  const short = (kit, value, measure) => measure === "t" ? kit.duration(value) : kit.number.format(Math.round(value));

  function faceFor(who) {
    if (!view.cast || !who || typeof Media === "undefined") return null;
    try { return Media.pickFace(Media.items("persona", [who], "", false), who, {primary: true}); }
    catch (error) { console.error("Harbor Activity: no face for", who, error); return null; }
  }

  /* ---------- the record tiles ---------- */

  function recordTiles(days, kit) {
    const all = kit.activity.days, found = records(days, all);
    const today = new Date().toISOString().slice(0, 10), yesterday = tideShift(today, -1);
    const streakNow = found.streak.length && (found.streak.to === today || found.streak.to === yesterday);
    const range = (from, to) => from === to ? kit.dayLabel(from) : `${kit.dayLabel(from)} – ${kit.dayLabel(to)}`;
    const tile = (key, name, value, foot, enabled) => `<button type="button" class="tide-record" data-record="${key}"${enabled ? "" : " disabled"}>
        <span class="tide-record-name">${name}</span><strong>${value}</strong><span class="tide-record-foot">${foot}</span></button>`;
    const html = [
      tile("busiest", "Busiest day", found.busiest ? kit.duration(found.busiest.value) : "—", found.busiest ? kit.dayLabel(days[found.busiest.index].date) : "no play", !!found.busiest),
      tile("longest", "Longest sitting", found.longest ? kit.duration(found.longest.seconds) : "—", found.longest ? kit.dayLabel(days[found.longest.index].date) : "no sitting", !!found.longest),
      tile("streak", streakNow ? "Current streak" : "Last streak", found.streak.length ? kit.plural(found.streak.length, "day") : "—",
        found.streak.length ? range(found.streak.from, found.streak.to) : "no play on record", found.streak.length > 0),
      tile("quiet", found.quiet && found.quiet.week ? "Quietest week" : "Quietest day", found.quiet ? kit.duration(found.quiet.value) : "—",
        found.quiet ? range(days[found.quiet.from].date, days[found.quiet.to].date) : "no days", !!found.quiet),
    ].join("");
    return {html, found};
  }

  /* ---------- the days ---------- */

  function timeline(days, kit) {
    cancelAnimationFrame(replaying);
    replaying = 0;
    const box = kit.get("timeline");
    const {state} = kit, activity = kit.activity;
    if (view.mode === "week") return weekView(days, kit);
    const measure = state.measure, n = days.length;
    /* An area set in What gets used narrows the Actions line to it, and picks out its band when split by area. */
    const area = kit.areaAt(), byArea = area !== null && measure === "a";
    const valueOf = day => byArea ? (day.c || [])[area] || 0 : tideValue(day, measure);
    const values = days.map(valueOf);
    const {before: rangeBefore} = kit.periods(activity.days, state.range);
    const ghostDays = rangeBefore && kit.sliceDays(rangeBefore, {hour: state.filter.hour});
    const ghost = ghostDays && ghostDays.length === n ? ghostDays.map(valueOf) : null;
    const ahead = pace(values);
    const top = ceiling(Math.max(...values, ...(ghost || []), ahead.perDay), measure);
    const ticks = [1, .75, .5, .25, 0].map(part => short(kit, top * part, measure));
    const dates = days.map(day => day.date);
    const spans = kit.voyageLanes(activity.voyages, dates);
    const lanes = spans.reduce((most, span) => Math.max(most, span.lane + 1), 0);
    const labels = [...new Set([0, Math.floor((n - 1) / 2), n - 1])];
    /* A day's point sits over the middle of its column, so the voyage lines underneath line up with it. */
    const across = index => (index + .5) / n * 100;
    const up = value => value / top * 100;
    const points = list => list.map((value, index) => `${across(index).toFixed(2)},${(100 - up(value)).toFixed(2)}`).join(" ");
    const line = points(values);
    const {from, to, weekday, hour} = state.filter;
    const picked = from !== null || to !== null;
    const chosen = date => picked && (from === null || date >= from) && (to === null || date <= to);
    const lit = date => (!picked || chosen(date)) && (weekday === null || kit.weekdayOf(date) === weekday);
    const first = dates.findIndex(chosen), last = dates.findLastIndex(chosen);
    const bandAt = (start, end) => `--from:${start / n * 100}%;--to:${(n - 1 - end) / n * 100}%`;
    const stacked = measure === "c";
    const areas = Object.keys(activity.actionAreas || {});
    const levels = stacked ? stackLevels(days, areas.length) : [];
    const sea = `polygon(${across(0).toFixed(2)}% 100%, ${values.map((value, index) => `${across(index).toFixed(2)}% ${(100 - up(value)).toFixed(2)}%`).join(", ")}, ${across(n - 1).toFixed(2)}% 100%)`;
    const pins = storyPins(days, activity.days, activity.voyages, valueOf);
    const peaks = peakIndexes(values);
    const faces = peaks.map(index => ({index, who: topSpeaker(days[index])})).map(entry => ({...entry, face: faceFor(entry.who)})).filter(entry => entry.face);
    const live = livePace(activity.days.slice(-14));
    const {html: tiles, found} = recordTiles(days, kit);
    const span = Number(state.range);

    box.innerHTML = `<div class="tide-records">${tiles}</div>
      <div class="plot tide-plot${stacked ? " tide-stacked" : ""}${stacked && area !== null ? " has-choice" : ""}">
        <div class="plot-axis" aria-hidden="true">${ticks.map(tick => `<span>${tick}</span>`).join("")}</div>
        <div class="plot-field tide-field" role="group" aria-label="Days. Use the left and right arrow keys; Enter chooses a day and Shift+Enter extends the dates.">
          <div class="tide-layer" aria-hidden="true">
            ${stacked ? "" : `<div class="tide-sea"><div class="tide-water" style="clip-path:${sea}"></div></div>`}
            <svg viewBox="0 0 100 100" preserveAspectRatio="none">
              ${stacked ? levels.map((level, index) => `<polygon class="tide-band area-${index}${area === index ? " is-chosen" : ""}" points="${points(level.top)} ${points(level.bottom).split(" ").reverse().join(" ")}"/>`).join("") : ""}
              ${ghost ? `<polyline class="tide-ghost" points="${points(ghost)}" vector-effect="non-scaling-stroke"/>` : ""}
              <polyline class="plot-line tide-line" points="${line}" vector-effect="non-scaling-stroke"/>
            </svg>
            ${pins.map((pin, at) => `<span class="tide-pin tide-pin-${pin.kind}" data-pin="${at}" style="--px:${across(pin.index).toFixed(2)}%;--py:${up(values[pin.index]).toFixed(2)}%"><b>${at + 1}</b></span>`).join("")}
            ${faces.map(entry => `<span class="tide-face" style="--px:${across(entry.index).toFixed(2)}%;--py:${up(values[entry.index]).toFixed(2)}%">${Media.faceMarkup(entry.face, "")}</span>`).join("")}
          </div>
          <span class="plot-mark tide-mark" aria-hidden="true"></span>
          <span class="tide-ship" aria-hidden="true">${SHIP}</span>
          <div class="tide-card" id="tide-card" hidden></div>
          <span class="plot-band" aria-hidden="true"${first < 0 ? " hidden" : ` style="${bandAt(first, last)}"`}></span>
          ${days.map((day, index) => `<button type="button" tabindex="-1"${lit(day.date) ? "" : ' class="out"'} aria-pressed="${chosen(day.date)}" aria-label="${kit.dayLabel(day.date)}, ${measured(kit, values[index], measure)}"></button>`).join("")}
        </div>
        <div class="tide-ahead" aria-hidden="true">
          <svg viewBox="0 0 100 100" preserveAspectRatio="none"><polyline class="tide-ahead-line" points="0,${(100 - up(values[n - 1])).toFixed(2)} 100,${(100 - up(ahead.perDay)).toFixed(2)}" vector-effect="non-scaling-stroke"/></svg>
          <span class="tide-ahead-label">Next ${ahead.ahead} days<b>≈ ${short(kit, ahead.total, measure)}</b></span>
        </div>
        <div class="plot-spans tide-spans" style="--lanes:${lanes}">${spans.map(entry => voyageBar(entry, n, kit)).join("")}</div>
        <div class="plot-dates" aria-hidden="true">${labels.map(index => `<span>${kit.dayLabel(days[index].date)}</span>`).join("")}</div>
      </div>
      ${stacked ? `<ul class="tide-key" aria-label="Areas">${areas.map((name, index) => `<li><button type="button" class="area-${index}" data-area="${kit.escape(name)}" aria-pressed="${area === index}"><i class="tide-swatch" aria-hidden="true"></i>${kit.escape(name)}</button></li>`).join("")}</ul>` : ""}
      ${moments(pins, days, values, measure, kit, live)}
      <p class="chart-note">${ghost ? `The dashed line is the ${kit.plural(span, "day")} before, filtered the same way. ` : ""}${spans.length ? `Each bar under the chart is one voyage, ${kit.plural(spans.length, "voyage")} in these dates: a flag where it finished, a sinking hull where it stopped. ` : "No voyage ran in these dates. "}The dashed stub on the right is the next ${ahead.ahead} days at the pace of the last ${kit.plural(ahead.from, "day")}.${hour !== null ? ` The line shows only ${kit.hourLabel(hour)} each day.` : ""}${weekday !== null ? ` Days other than ${kit.weekdays[weekday]}s are dimmed.` : ""}${stacked ? " Choose an area to show only it across the page." : area === null ? "" : byArea ? ` The line counts only ${kit.escape(state.filter.area)} actions.` : ` Choose Actions to see only ${kit.escape(state.filter.area)}: time and sittings are not split by area.`}</p>`;

    const field = box.querySelector(".tide-field");
    const band = field.querySelector(".plot-band");
    const buttons = [...field.querySelectorAll("button")];
    const ship = field.querySelector(".tide-ship");
    const card = kit.get("tide-card");
    let wanted = false;

    /* The ship sails to the day shown and turns to face the way it went. */
    const sail = (x, y) => {
      const was = parseFloat(field.style.getPropertyValue("--sx"));
      if (Number.isFinite(was) && Math.abs(was - x) > .01) ship.classList.toggle("astern", x < was);
      field.style.setProperty("--sx", `${x.toFixed(2)}%`);
      field.style.setProperty("--sy", `${y.toFixed(2)}%`);
    };

    const show = index => {
      view.last = index;
      field.style.setProperty("--x", `${across(index).toFixed(2)}%`);
      field.style.setProperty("--y", `${up(values[index]).toFixed(2)}%`);
      sail(across(index), up(values[index]));
      const was = ghost ? `<span class="tide-was">${short(kit, ghost[index], measure)} the same day of the period before</span>` : "";
      kit.get("daily-readout").innerHTML = `<strong>${measured(kit, values[index], measure)}</strong><span>on ${kit.dayLabel(days[index].date)}</span>${was}`;
      for (const pin of box.querySelectorAll(".tide-moment")) pin.classList.toggle("is-current", Number(pin.dataset.index) === index);
      dayCard(card, days[index], index, values[index], measure, kit, field);
      card.hidden = !wanted;
    };
    kit.pick(buttons, show, {ArrowLeft: -1, ArrowRight: 1}, buttons.length, first >= 0 ? last : view.last >= 0 && view.last < n ? view.last : values.indexOf(Math.max(...values)));

    field.addEventListener("pointerenter", event => { if (event.pointerType !== "touch") { wanted = true; card.hidden = false; } });
    field.addEventListener("pointerleave", () => { wanted = field.contains(document.activeElement); card.hidden = !wanted; });
    field.addEventListener("focusin", () => { wanted = true; card.hidden = false; });
    field.addEventListener("focusout", event => { if (!field.contains(event.relatedTarget)) { wanted = false; card.hidden = true; } });

    const dayButton = index => () => kit.get("timeline").querySelectorAll(".tide-field button")[index];
    const choose = (index, extend) => {
      const date = dates[index];
      kit.setFilter(extend ? kit.extendRange(state.filter, index, dates)
        : from === date && to === date ? {from: null, to: null} : {from: date, to: date}, dayButton(index));
    };
    /* The pointer is captured only once it has moved, so a press that stays put is still the day's own click. */
    let drag = null, dragged = false;
    const indexAt = x => {
      const rect = field.getBoundingClientRect();
      return Math.min(n - 1, Math.max(0, Math.floor((x - rect.left) / rect.width * n)));
    };
    const endDrag = () => {
      drag = null;
      band.hidden = first < 0;
      if (first >= 0) band.style.cssText = bandAt(first, last);
    };
    field.addEventListener("pointerdown", event => {
      dragged = false;
      stopReplay();
      if (!event.isPrimary || event.button !== 0 || event.shiftKey) return;
      drag = {id: event.pointerId, x: event.clientX, anchor: indexAt(event.clientX), moving: false};
    });
    field.addEventListener("pointermove", event => {
      if (!drag || event.pointerId !== drag.id) return;
      if (!(event.buttons & 1)) { endDrag(); return; }
      if (!drag.moving) {
        if (Math.abs(event.clientX - drag.x) < 6) return;
        drag.moving = true;
        field.setPointerCapture(event.pointerId);
      }
      drag.at = indexAt(event.clientX);
      band.hidden = false;
      band.style.cssText = bandAt(Math.min(drag.anchor, drag.at), Math.max(drag.anchor, drag.at));
    });
    field.addEventListener("pointerup", event => {
      if (!drag || event.pointerId !== drag.id) return;
      const {anchor, at, moving} = drag;
      endDrag();
      if (!moving) return;
      dragged = true;
      kit.setFilter(kit.dragRange(anchor, at, dates), dayButton(at));
    });
    field.addEventListener("pointercancel", () => { if (drag) endDrag(); });
    field.addEventListener("lostpointercapture", event => { if (drag && event.target === field) endDrag(); });
    buttons.forEach((button, index) => {
      button.addEventListener("click", event => {
        if (dragged) { dragged = false; return; }
        choose(index, event.shiftKey);
      });
      button.addEventListener("keydown", event => {
        if (event.key !== "Enter" || !event.shiftKey) return;
        event.preventDefault();
        choose(index, true);
      });
    });

    /* A record, a moment or a voyage chooses its dates across the page; pointing at a moment shows its day. */
    const pickDates = (start, end, focus) => kit.setFilter(start === end && from === start && to === end ? {from: null, to: null} : {from: start, to: end}, focus);
    const recordDates = {
      busiest: found.busiest && [dates[found.busiest.index], dates[found.busiest.index]],
      longest: found.longest && [dates[found.longest.index], dates[found.longest.index]],
      streak: found.streak.length && [found.streak.from, found.streak.to],
      quiet: found.quiet && [dates[found.quiet.from], dates[found.quiet.to]],
    };
    for (const tile of box.querySelectorAll("[data-record]")) tile.addEventListener("click", () => {
      const [start, end] = recordDates[tile.dataset.record];
      /* A streak may run past the dates shown: keep what the range holds, else widen to every record. */
      if (start < dates[0] && state.range !== "all") kit.showAll();
      pickDates(start, end, () => kit.get("timeline").querySelector(`[data-record="${tile.dataset.record}"]`));
    });
    for (const moment of box.querySelectorAll(".tide-moment")) {
      const index = Number(moment.dataset.index);
      moment.addEventListener("pointerenter", () => show(index));
      moment.addEventListener("focus", () => show(index));
      moment.addEventListener("click", () => pickDates(dates[index], dates[index], () => kit.get("timeline").querySelector(`.tide-moment[data-index="${index}"]`)));
    }
    for (const bar of box.querySelectorAll(".tide-voyage")) bar.addEventListener("click", () => {
      const start = dates[Number(bar.dataset.from)], end = dates[Number(bar.dataset.to)];
      pickDates(start, end, () => kit.get("timeline").querySelector(`.tide-voyage[data-from="${bar.dataset.from}"]`));
    });
    for (const key of box.querySelectorAll("[data-area]")) key.addEventListener("click", () =>
      kit.setFilter({area: state.filter.area === key.dataset.area ? null : key.dataset.area}, () => kit.get("timeline").querySelector(`[data-area="${CSS.escape(key.dataset.area)}"]`)));

    replayButton(field, values, days, measure, kit, show, across, up);
    hint(kit, picked, first, last, days, dates);
  }

  /* One voyage under the days: a bar with a flag (finished) or a sinking hull (stopped) at its end, and a card with
     its net worth climbing when pointed at. */
  function voyageBar({from, to, lane, finished, voyage}, n, kit) {
    const ending = voyage ? kit.ending(voyage) : finished ? "Finished" : "Stopped";
    const worth = voyage && voyage.worth !== null && voyage.worth !== undefined ? kit.cash(voyage.worth) : "—";
    const spark = voyage ? sparkPoints(voyage.spark) : "";
    const label = voyage ? `${voyage.years ? `${voyage.years}-year voyage` : "Voyage"}, ${kit.sailed(voyage)}, ${ending}, ${worth} at the end` : ending;
    return `<button type="button" class="tide-voyage${finished ? "" : " stopped"}${from / n > .55 ? " late" : ""}" data-from="${from}" data-to="${to}" style="--from:${from / n * 100}%;--to:${(n - 1 - to) / n * 100}%;--lane:${lane}" aria-label="${kit.escape(label)}. Choose to show its dates.">
        <span class="tide-vcard" aria-hidden="true">
          <span class="tide-vcard-head">${voyage && voyage.years ? `${voyage.years}-year voyage` : "Voyage"}<small>${voyage ? kit.sailed(voyage) : ""}</small></span>
          ${spark ? `<svg viewBox="0 0 100 100" preserveAspectRatio="none"><polyline points="${spark}" vector-effect="non-scaling-stroke"/></svg>` : ""}
          <span class="tide-vcard-foot"><b>${worth}</b><span class="${finished ? "up" : "down"}">${kit.escape(voyage && voyage.rank && finished ? voyage.rank : ending)}</span></span>
        </span></button>`;
  }

  /* The pins in words: each moment, its figure, and what Li Yue makes of it. Last, the week ahead. */
  function moments(pins, days, values, measure, kit, live) {
    const lines = kit.activity.pins || {};
    const label = pin => ({record: "Best day on record", peak: "Busiest day", longest: "Longest sitting", finished: "A voyage finished",
      stopped: "A voyage stopped", streak: `${kit.plural(pin.value, "day")} running`, return: `Back after ${kit.plural(pin.value, "quiet day")}`})[pin.kind];
    const figure = pin => pin.kind === "longest" ? kit.duration(pin.value)
      : pin.kind === "finished" || pin.kind === "stopped" ? (pin.value === null ? "" : `${kit.cash(pin.value)} at the end`)
      : pin.kind === "streak" || pin.kind === "return" ? measured(kit, values[pin.index], measure) : measured(kit, pin.value, measure);
    const future = live ? `<li class="tide-future"><span class="tide-future-mark" aria-hidden="true">${SHIP}</span><p>At this pace the voyage in progress, now at game month <b>${live.month}</b>, reaches about month <b>${live.ahead}</b> by ${kit.dayLabel(live.by)}.</p></li>` : "";
    if (!pins.length && !future) return "";
    return `<ol class="tide-moments">${pins.map((pin, at) => `<li><button type="button" class="tide-moment tide-moment-${pin.kind}" data-index="${pin.index}">
        <i aria-hidden="true"><b>${at + 1}</b></i>
        <span class="tide-moment-text"><strong>${label(pin)}</strong><span>${kit.dayLabel(days[pin.index].date)}${figure(pin) ? ` · ${figure(pin)}` : ""}</span>
        ${lines[pin.kind] ? `<q>${kit.escape(lines[pin.kind])}</q>` : ""}</span></button></li>`).join("")}${future}</ol>`;
  }

  /* The card over the day pointed at: its figure, its hours, the picture it showed most and who was heard most. */
  function dayCard(card, day, index, value, measure, kit, field) {
    const activity = kit.activity;
    const peak = Math.max(1, ...day.h);
    const shown = topViewed(day, activity.media || {});
    const who = topSpeaker(day), face = faceFor(who);
    const thumb = shown ? (shown.t === "video" ? (shown.po ? `<img src="${kit.escape(shown.po)}" alt="">` : "") : `<img src="${kit.escape(shown.u)}" alt="" loading="lazy">`) : "";
    card.innerHTML = `<p class="tide-card-date">${kit.weekdays[kit.weekdayOf(day.date)]}, ${kit.dayLabel(day.date)}</p>
      <p class="tide-card-value">${measured(kit, value, measure)}</p>
      <span class="tide-hours" aria-hidden="true">${day.h.map((count, hour) => `<i style="--h:${count / peak * 100}%" title="${kit.hourLabel(hour)}"></i>`).join("")}</span>
      <span class="tide-hours-key" aria-hidden="true"><span>12 am</span><span>noon</span><span>11 pm</span></span>
      ${thumb || who ? `<div class="tide-card-faces">
        ${thumb ? `<figure>${thumb}<figcaption>Most viewed<b>${kit.plural(shown.count, "time")}</b></figcaption></figure>` : ""}
        ${who ? `<figure class="tide-card-who">${face ? Media.faceMarkup(face, "") : `<span class="face-blank">${kit.escape((activity.castNames[who] || who).charAt(0))}</span>`}<figcaption>Most heard<b>${kit.escape(activity.castNames[who] || who)}</b></figcaption></figure>` : ""}
      </div>` : ""}`;
    /* Over the day, kept inside the chart's width. */
    const width = field.getBoundingClientRect().width, at = (index + .5) / field.querySelectorAll("button").length * width;
    card.style.setProperty("--cx", `${Math.round(at)}px`);
    card.classList.toggle("tide-card-left", at > width * .6);
  }

  /* ---------- replay: the line draws itself left to right with the ship at its head, the total counting up ---------- */

  function stopReplay() {
    if (!replaying) return;
    cancelAnimationFrame(replaying);
    replaying = 0;
    const field = document.querySelector(".tide-field");
    if (field) { field.style.removeProperty("--reveal"); field.classList.remove("replaying"); }
    const button = document.getElementById("tide-replay");
    if (button) { button.textContent = "Replay"; button.setAttribute("aria-pressed", "false"); }
  }

  function replayButton(field, values, days, measure, kit, show, across, up) {
    const button = kit.get("tide-replay");
    if (!button) return;
    button.hidden = view.mode !== "days" || days.length < 2;
    button.textContent = "Replay";
    button.setAttribute("aria-pressed", "false");
    button.onclick = () => {
      if (replaying) { stopReplay(); show(days.length - 1); return; }
      const total = values.reduce((sum, value) => sum + value, 0);
      if (still.matches) {
        show(days.length - 1);
        kit.get("daily-readout").innerHTML = `<strong>${measured(kit, total, measure)}</strong><span>across these ${kit.plural(days.length, "day")}</span>`;
        return;
      }
      button.textContent = "Stop";
      button.setAttribute("aria-pressed", "true");
      const length = Math.min(6500, 900 + days.length * 220), start = performance.now();
      const step = time => {
        const progress = Math.min(1, (time - start) / length);
        const at = progress * (days.length - 1), index = Math.floor(at), part = at - index;
        const next = Math.min(days.length - 1, index + 1);
        const y = up(values[index] + (values[next] - values[index]) * part);
        field.style.setProperty("--reveal", (across(at) / 100 + .5 / days.length).toFixed(4));
        field.style.setProperty("--sx", `${across(at).toFixed(2)}%`);
        field.style.setProperty("--sy", `${y.toFixed(2)}%`);
        field.style.setProperty("--x", `${across(at).toFixed(2)}%`);
        field.style.setProperty("--y", `${y.toFixed(2)}%`);
        const sofar = values.slice(0, index + 1).reduce((sum, value) => sum + value, 0);
        kit.get("daily-readout").innerHTML = `<strong>${measured(kit, sofar, measure)}</strong><span>by ${kit.dayLabel(days[index].date)}</span>`;
        if (progress < 1) { replaying = requestAnimationFrame(step); return; }
        replaying = 0;
        field.style.removeProperty("--reveal");
        field.classList.remove("replaying");
        button.textContent = "Replay";
        button.setAttribute("aria-pressed", "false");
        kit.get("daily-readout").innerHTML = `<strong>${measured(kit, total, measure)}</strong><span>across these ${kit.plural(days.length, "day")}</span>`;
      };
      field.querySelector(".tide-ship").classList.remove("astern");
      field.classList.add("replaying");
      replaying = requestAnimationFrame(step);
    };
  }

  /* ---------- the week: every calendar week laid over the others, Monday to Sunday ---------- */

  function weekView(days, kit) {
    const {state} = kit, measure = state.measure, area = kit.areaAt();
    const rhythm = weekRhythm(days, day => area !== null && measure === "a" ? (day.c || [])[area] || 0 : tideValue(day, measure));
    const all = rhythm.weeks.flatMap(week => week.values).filter(value => value !== null);
    const top = ceiling(Math.max(0, ...all), measure);
    const ticks = [1, .75, .5, .25, 0].map(part => short(kit, top * part, measure));
    const across = weekday => (weekday + .5) / 7 * 100;
    const points = list => list.map((value, weekday) => value === null ? null : `${across(weekday).toFixed(2)},${(100 - value / top * 100).toFixed(2)}`).filter(Boolean).join(" ");
    const average = rhythm.average.map(value => value ?? 0);
    const chosen = state.filter.weekday;
    const sea = `polygon(${across(0).toFixed(2)}% 100%, ${average.map((value, weekday) => `${across(weekday).toFixed(2)}% ${(100 - value / top * 100).toFixed(2)}%`).join(", ")}, ${across(6).toFixed(2)}% 100%)`;
    const best = average.indexOf(Math.max(...average));
    const box = kit.get("timeline");
    box.innerHTML = `<div class="plot tide-plot tide-week">
        <div class="plot-axis" aria-hidden="true">${ticks.map(tick => `<span>${tick}</span>`).join("")}</div>
        <div class="plot-field tide-field" role="group" aria-label="Weekdays. Use the left and right arrow keys; Enter shows only that weekday across the page.">
          <div class="tide-layer" aria-hidden="true">
            <div class="tide-sea"><div class="tide-water" style="clip-path:${sea}"></div></div>
            <svg viewBox="0 0 100 100" preserveAspectRatio="none">
              ${rhythm.weeks.map(week => `<polyline class="tide-week-line" points="${points(week.values)}" vector-effect="non-scaling-stroke"/>`).join("")}
              <polyline class="plot-line tide-line" points="${points(average)}" vector-effect="non-scaling-stroke"/>
            </svg>
          </div>
          <span class="plot-mark tide-mark" aria-hidden="true"></span>
          ${chosen !== null ? `<span class="plot-band" aria-hidden="true" style="--from:${chosen / 7 * 100}%;--to:${(6 - chosen) / 7 * 100}%"></span>` : ""}
          ${kit.weekdays.map((name, weekday) => `<button type="button" tabindex="-1" aria-pressed="${chosen === weekday}" aria-label="${name}s, ${measured(kit, average[weekday], measure)} on average"></button>`).join("")}
        </div>
        <div class="plot-dates tide-week-days" aria-hidden="true">${kit.weekdays.map(name => `<span>${name.slice(0, 3)}</span>`).join("")}</div>
      </div>
      <p class="chart-note">${rhythm.weeks.length > 1 ? `The ${rhythm.weeks.length} faint lines are each calendar week in these dates; the bold line is their average. ${kit.weekdays[best]}s are the busiest.` : "One calendar week in these dates: choose 14 days or All records to compare weeks."} Choose a weekday to show only it across the page.</p>`;
    const field = box.querySelector(".tide-field");
    const buttons = [...field.querySelectorAll("button")];
    kit.pick(buttons, weekday => {
      field.style.setProperty("--x", `${across(weekday).toFixed(2)}%`);
      field.style.setProperty("--y", `${(average[weekday] / top * 100).toFixed(2)}%`);
      kit.get("daily-readout").innerHTML = rhythm.counts[weekday]
        ? `<strong>${measured(kit, average[weekday], measure)}</strong><span>on an average ${kit.weekdays[weekday]}, over ${kit.plural(rhythm.counts[weekday], "week")}</span>`
        : `<span>No ${kit.weekdays[weekday]} in these dates</span>`;
    }, {ArrowLeft: -1, ArrowRight: 1}, 7, chosen !== null ? chosen : best);
    buttons.forEach((button, weekday) => button.addEventListener("click", () =>
      kit.setFilter({weekday: chosen === weekday ? null : weekday}, () => kit.get("timeline").querySelectorAll(".tide-field button")[weekday])));
    replayButton(field, [], [], measure, kit, () => {}, () => 0, () => 0);
    kit.get("daily-hint").textContent = "Each weekday's average across the weeks in these dates. Switch to Days to choose dates.";
    const list = kit.get("daily-drill");
    list.hidden = true;
    list.innerHTML = "";
  }

  /* What a click does now, and the chosen day's sittings under the chart. */
  function hint(kit, picked, first, last, days, dates) {
    const {weekday, hour} = kit.state.filter;
    const one = first >= 0 && first === last;
    kit.get("daily-hint").textContent = !picked ? "Choose a day, a record, a moment or a voyage, or drag across several days, to show only those dates across the page. Shift-click extends the dates."
      : one ? "The whole page now shows only this day. Choose it again to clear it, or Shift-click another day to extend."
      : "The whole page now shows only these dates. Choose one day, or remove the dates above, to change them.";
    const list = kit.get("daily-drill");
    if (!one) {
      list.hidden = true;
      list.innerHTML = "";
      return;
    }
    const date = dates[first], whole = kit.selected().base.find(day => day.date === date);
    kit.drill({target: list, title: `${kit.weekdays[kit.weekdayOf(date)]}, ${kit.dayLabel(date)}`,
      list: kit.sittingsAt([whole], weekday, hour),
      note: `A sitting ends after five idle minutes. It is filed under the day it began.${kit.clockFiltered() ? ` Only sittings at the table during ${kit.clockWords()} are listed.` : ""}`});
  }

  return {
    timeline,
    /* Days or Week. */
    setView(mode) { view.mode = mode; },
    get mode() { return view.mode; },
    /* The cast's pictures have arrived (Media.setup): faces can sit on the peaks. */
    castReady() { view.cast = true; },
  };
})();
