"use strict";
/* Harbor Activity for the person running the game. The figures come from /api/harbor-activity
   (harbor_activity.py): totals by calendar day and by voyage, never by captain. */

/* ---------- figures (no page needed; checked by preview.test.cjs) ---------- */

function compare(now, before) {
  if (!before) return {text: now ? "no play the period before" : "no play in either period", tone: "none"};
  const change = Math.round((now - before) / before * 100);
  if (Math.abs(change) <= 2) return {text: "level", tone: "flat"};
  return {text: `${change > 0 ? "up" : "down"} ${Math.abs(change)}%`, tone: change > 0 ? "up" : "down"};
}

function median(values) {
  if (!values.length) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  return (sorted[Math.floor((sorted.length - 1) / 2)] + sorted[Math.floor(sorted.length / 2)]) / 2;
}

function medianSitting(days) {
  return median(days.flatMap(day => day.sl));
}

function mood(days, allDays) {
  const actions = list => list.reduce((total, day) => total + day.a, 0);
  if (!actions(days)) return "none";
  return actions(days) / days.length >= actions(allDays) / allDays.length ? "busy" : "quiet";
}

/* Each area with its own actions, used or not; anything unlisted lands in the last area ("Other"). */
function areaTotals(days, areas) {
  const counts = {};
  for (const day of days) for (const [type, count] of Object.entries(day.at)) counts[type] = (counts[type] || 0) + count;
  const names = Object.keys(areas);
  const listed = new Set(names.flatMap(name => areas[name]));
  return names.map((name, index) => {
    const types = index === names.length - 1
      ? Object.keys(counts).filter(type => !listed.has(type)).sort((a, b) => counts[b] - counts[a])
      : areas[name];
    const actions = types.map(type => ({type, count: counts[type] || 0}));
    return {name, count: actions.reduce((total, action) => total + action.count, 0), actions};
  });
}

/* Where each voyage sits under the daily bars: first and last day shown, and a row that keeps overlaps apart.
   The dates may skip days (a weekday filter); a voyage that falls between two of them has no bar. */
function voyageLanes(voyages, dates) {
  const ends = [];
  return [...voyages].sort((a, b) => a.start < b.start ? -1 : a.start > b.start ? 1 : 0)
    .map(voyage => ({voyage, from: dates.findIndex(date => date >= voyage.start), to: dates.findLastIndex(date => date <= voyage.end)}))
    .filter(({from, to}) => from >= 0 && from <= to)
    .map(({voyage, from, to}) => {
      let lane = ends.findIndex(end => end < from);
      if (lane < 0) lane = ends.length;
      ends[lane] = to;
      return {from, to, lane, finished: voyage.finished, voyage};
    });
}

/* The days a range shows and the equal run of days before it. A shorter run before is no comparison. */
function periods(all, range) {
  if (range === "all") return {days: all, before: null};
  const span = Number(range), before = all.slice(-2 * span, -span);
  return {days: all.slice(-span), before: before.length === span ? before : null};
}

/* The feed marks the voyages compared month by month in each campaign length: the latest, the best and worst,
   and a few typical ones. They are drawn and listed in that order, typical ones newest first. */
const PICKS = ["latest", "best", "worst", "typical"];
const pickOrder = voyage => PICKS.indexOf(voyage.picks[0]);
const toneOf = voyage => pickOrder(voyage) + 1;

/* Voyages of one campaign length, newest first, and the compared ones in their drawing order. */
function campaigns(voyages) {
  const groups = new Map();
  for (const voyage of voyages) {
    if (!voyage.years) continue;
    if (!groups.has(voyage.years)) groups.set(voyage.years, []);
    groups.get(voyage.years).push(voyage);
  }
  return [...groups].map(([years, all]) => ({years, all, lines: all.filter(voyage => voyage.curve && voyage.picks).sort((a, b) => pickOrder(a) - pickOrder(b))})).sort((a, b) => a.years - b.years);
}

/* A voyage's figure at a game month: the last one recorded by then, nothing before it began or after it stopped. */
function curveAt(curve, key, month) {
  if (!curve.m.length || month > curve.m[curve.m.length - 1]) return null;
  let found = null;
  for (let index = 0; index < curve.m.length && curve.m[index] <= month; index++) found = curve[key][index];
  return found;
}

/* How far up the chart a figure sits, 0 to 1. Net worth runs from hundreds to billions, so it climbs by powers of ten. */
function rise(value, low, high, powers) {
  const step = figure => powers ? Math.log10(Math.max(1, figure)) : figure;
  const from = step(low), to = step(high);
  return to > from ? Math.min(1, Math.max(0, (step(value) - from) / (to - from))) : 1;
}

/* Monday 0 to Sunday 6 for an ISO date, read as the server's calendar day. */
function weekdayOf(date) {
  return (new Date(`${date}T12:00:00Z`).getUTCDay() + 6) % 7;
}

/* Every sitting in these days, oldest first, each with its date. With a weekday and hour, only the sittings
   at the table during that hour, a sitting that runs past midnight counting on the next day's weekday.
   A null weekday or hour is any. */
function sittingsAt(days, weekday, hour) {
  const all = days.flatMap(day => (day.ss || []).map(sitting => ({...sitting, date: day.date})))
    .sort((a, b) => a.date < b.date ? -1 : a.date > b.date ? 1 : a.b - b.b);
  if (weekday === undefined) return all;
  return all.filter(sitting => {
    const first = Math.floor(sitting.b / 3600), last = Math.floor((sitting.b + sitting.l) / 3600);
    for (let at = first; at <= last; at++) {
      if ((hour === null || at % 24 === hour) && (weekday === null || (weekdayOf(sitting.date) + Math.floor(at / 24)) % 7 === weekday)) return true;
    }
    return false;
  });
}

/* Which sitting-length band: under 5 min, 5 to 14, 15 to 29, 30 or more (SESSION_BANDS_MS in harbor_activity.py). */
function lengthBand(seconds) {
  return [300, 900, 1800].filter(bound => seconds >= bound).length;
}

/* One day cut down to one hour of the clock. The feed leaves empty keys and empty hours out of hx, so each
   missing figure is nothing. A sitting counts in the hour it began. */
function dayAtHour(day, hour) {
  const bucket = (day.hx || {})[String(hour)] || {};
  const ss = (day.ss || []).filter(sitting => Math.floor(sitting.b / 3600) === hour).map(sitting => ({...sitting}));
  const h = Array(24).fill(0), d = [0, 0, 0, 0];
  h[hour] = bucket.a || 0;
  for (const sitting of ss) d[lengthBand(sitting.l)] += 1;
  return {date: day.date, a: bucket.a || 0, r: bucket.r || 0, t: bucket.t || 0, shown: bucket.shown || 0,
    heard: bucket.heard || 0, c: bucket.c ? [...bucket.c] : Array((day.c || []).length).fill(0),
    at: {...bucket.at}, rt: {...bucket.rt}, nx: {...bucket.nx}, sp: {...bucket.sp}, mv: {...bucket.mv},
    h, ss, sl: ss.map(sitting => sitting.l), d, s: ss.length};
}

/* The days within the dates picked (either end may be open) and on the weekday picked, each cut to the hour picked. */
function sliceDays(days, {from = null, to = null, weekday = null, hour = null} = {}) {
  const kept = days.filter(day => (from === null || day.date >= from) && (to === null || day.date <= to)
    && (weekday === null || weekdayOf(day.date) === weekday));
  return hour === null ? kept : kept.map(day => dayAtHour(day, hour));
}

const DAY_MS = 24 * 3600 * 1000;
const dateShift = (date, count) => new Date(Date.parse(`${date}T12:00:00Z`) + count * DAY_MS).toISOString().slice(0, 10);

/* The days a range shows ("base", which the timeline spans), those of them the filter keeps, and the same filter
   over the period before, "span" calendar days long (null for every record). Picked dates are compared with the equal run of calendar days just before them,
   or nothing when any of those days is not on record or the weekday and hour leave none of them. */
function filteredPeriods(all, range, filter = {}) {
  const {days: base, before: rangeBefore} = periods(all, range);
  const days = sliceDays(base, filter);
  const {from = null, to = null, weekday = null, hour = null} = filter;
  let before = rangeBefore, span = range === "all" ? null : Number(range);
  if (from !== null || to !== null) {
    const start = from === null ? base.length && base[0].date : from;
    const end = to === null ? base.length && base[base.length - 1].date : to;
    span = start && end ? Math.round((Date.parse(`${end}T12:00:00Z`) - Date.parse(`${start}T12:00:00Z`)) / DAY_MS) + 1 : 0;
    const byDate = new Map(all.map(day => [day.date, day]));
    const run = Array.from({length: Math.max(0, span)}, (_, index) => byDate.get(dateShift(start, index - span)));
    before = run.length && run.every(Boolean) ? run : null;
  }
  const sliced = before && sliceDays(before, {weekday, hour});
  return {base, days, before: sliced && sliced.length ? sliced : null, span};
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

/* The area each action type is filed under (the last area, "Other", takes anything unlisted). */
function areaIndex(type, areas) {
  const names = Object.keys(areas), found = names.findIndex(name => areas[name].includes(type));
  return found < 0 ? names.length - 1 : found;
}

/* Which area followed which within a sitting, from the feed's "buy>sail" pairs: rows are the area moved from. */
function areaFlow(days, areas) {
  const size = Object.keys(areas).length, flow = Array.from({length: size}, () => Array(size).fill(0));
  for (const day of days) for (const [pair, count] of Object.entries(day.nx || {})) {
    const [from, to] = pair.split(">");
    flow[areaIndex(from, areas)][areaIndex(to, areas)] += count;
  }
  return flow;
}

/* What captains did straight after one action type, most often first. */
function nextAfter(days, type) {
  const counts = {};
  for (const day of days) for (const [pair, count] of Object.entries(day.nx || {})) {
    const [from, to] = pair.split(">");
    if (from === type) counts[to] = (counts[to] || 0) + count;
  }
  return Object.entries(counts).map(([next, count]) => ({type: next, count})).sort((a, b) => b.count - a.count || (a.type < b.type ? -1 : 1));
}

/* How many counters a stack gets: the busiest has "most", anything used at least one. */
function counterCount(count, peak, most = 14) {
  return count > 0 && peak > 0 ? Math.max(1, Math.round(count / peak * most)) : 0;
}

/* The area that leads what got used, or null when nothing was used or no area has as much as "share" of it. */
function leadArea(totals, share = .3) {
  const all = totals.reduce((sum, area) => sum + area.count, 0);
  const top = totals.reduce((best, area) => area.count > (best ? best.count : 0) ? area : best, null);
  return top && top.count / all >= share ? top.name : null;
}

/* A day's actions by hour, in one area (its index) or in all of them (null). */
function hourCounts(day, area) {
  if (area === null) return day.h;
  return Array.from({length: 24}, (_, hour) => (((day.hx || {})[String(hour)] || {}).c || [])[area] || 0);
}

/* The filter bar's chips, dates first, then weekday, then hour, then area: "Dec 2–5", "Fridays", "10 AM", "Fleet". */
function filterChips({from = null, to = null, weekday = null, hour = null, area = null} = {}) {
  const chips = [];
  if (from !== null || to !== null) {
    const [start, end] = [from === null ? to : from, to === null ? from : to].map(date => ({month: MONTHS[Number(date.slice(5, 7)) - 1], day: Number(date.slice(8, 10))}));
    const text = start.month === end.month && start.day === end.day ? `${start.month} ${start.day}`
      : start.month === end.month ? `${start.month} ${start.day}–${end.day}` : `${start.month} ${start.day} – ${end.month} ${end.day}`;
    chips.push({key: "dates", text});
  }
  if (weekday !== null) chips.push({key: "weekday", text: `${WEEKDAYS[weekday]}s`});
  if (hour !== null) chips.push({key: "hour", text: `${hour % 12 || 12} ${hour < 12 ? "AM" : "PM"}`});
  if (area !== null) chips.push({key: "area", text: area});
  return chips;
}

/* The dates a drag on the activity chart covers, whichever way it went. */
function dragRange(anchor, current, dates) {
  return {from: dates[Math.min(anchor, current)], to: dates[Math.max(anchor, current)]};
}

/* Shift-click: the selection's start (its end when only that is set) stays as the anchor and the other edge moves
   to the day clicked. Nothing chosen yet, or the anchor off the chart: just that day. */
function extendRange({from = null, to = null} = {}, index, dates) {
  const anchor = dates.indexOf(from ?? to);
  return dragRange(anchor < 0 ? index : anchor, index, dates);
}

/* A host's backstage picture. They come in matched pairs: the same moment and seed, one clean and one not
   (tools/queue_backstage_pictures.py). A screen that may show both gets the bare half, and "wanted" (the pair on
   screen now) keeps the same moment when the page switches between the two. A clip stands in for the still it
   was made from. Nothing fitting: null, and the page shows her usual picture. */
function backstagePick(items, uncensored, wanted, random = Math.random) {
  const clean = items.filter(item => !item.nsfw), bare = items.filter(item => item.nsfw);
  const half = uncensored && bare.length ? bare : clean;
  const stills = half.filter(item => item.t !== "video"), clips = half.filter(item => item.t === "video");
  const moment = item => (item.g || []).map(tag => String(tag).toLowerCase()).find(tag => tag.startsWith("backstage-")) || "backstage";
  const keyOf = still => `${moment(still)}:${still.sd === undefined ? still.id : still.sd}`;
  const pairs = new Map(stills.map(still => [keyOf(still), {still}]));
  for (const clip of clips) {
    const from = stills.find(still => still.u === clip.po);
    const key = from ? keyOf(from) : `${moment(clip)}:${clip.id}`;
    pairs.set(key, Object.assign(pairs.get(key) || {}, {clip}));
  }
  if (!pairs.size) return null;
  const keys = [...pairs.keys()];
  const key = pairs.has(wanted) ? wanted : keys[Math.min(keys.length - 1, Math.floor(random() * keys.length))];
  return {key, item: pairs.get(key).clip || pairs.get(key).still};
}

/* Each picture and clip's count over these days. */
function mediaSeen(days) {
  const seen = {};
  for (const day of days) for (const [id, count] of Object.entries(day.mv || {})) seen[id] = (seen[id] || 0) + count;
  return seen;
}

/* Most viewed: the library items in these counts, kept to the kind, subject and type ("image" or "video") picked,
   null being any; most seen first, ties by id so the period before ranks the same way. */
function rankMedia(seen, library, {kind = null, subject = null, type = null} = {}) {
  return Object.entries(seen)
    .filter(([id, count]) => count > 0 && library[id] && (kind === null || library[id].kind === kind)
      && (subject === null || library[id].subject === subject) && (type === null || (library[id].t === "video") === (type === "video")))
    .map(([id, count]) => ({...library[id], id, count}))
    .sort((a, b) => b.count - a.count || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
}

/* A file size in the units a person reads: 840 KB, 1.4 MB, 2.1 GB. */
function fileSize(bytes) {
  if (!bytes) return "0 KB";
  const units = ["KB", "MB", "GB", "TB"];
  let value = bytes / 1024, unit = 0;
  while (value >= 1024 && unit < units.length - 1) { value /= 1024; unit += 1; }
  return `${value < 10 && unit > 0 ? value.toFixed(1) : Math.max(1, Math.round(value))} ${units[unit]}`;
}

/* Places each item climbed since the period before (negative: fell), or "new" when it was not seen then. */
function mediaMoves(now, before) {
  const was = new Map(before.map((item, index) => [item.id, index]));
  return new Map(now.map((item, index) => [item.id, was.has(item.id) ? was.get(item.id) - index : "new"]));
}

if (typeof module !== "undefined") module.exports = {toneOf, compare, median, medianSitting, mood, areaTotals, voyageLanes, periods, campaigns, curveAt, rise, weekdayOf, sittingsAt, backstagePick, lengthBand, sliceDays, filteredPeriods, filterChips, dragRange, extendRange, mediaSeen, rankMedia, mediaMoves, areaIndex, areaFlow, nextAfter, counterCount, leadArea, hourCounts};

/* ---------- the page ---------- */

if (typeof document !== "undefined") (() => {
  const get = id => document.getElementById(id);
  const number = new Intl.NumberFormat("en-US");
  const shortDate = new Intl.DateTimeFormat("en-US", {month: "short", day: "numeric", timeZone: "UTC"});
  const yearOf = new Intl.DateTimeFormat("en-US", {year: "numeric", timeZone: "UTC"});
  const clock = new Intl.DateTimeFormat("en-US", {hour: "numeric", timeZone: "UTC"});
  const weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
  const dateOf = date => new Date(`${date}T12:00:00Z`);
  const dayLabel = date => shortDate.format(dateOf(date));
  const hourLabel = hour => clock.format(Date.UTC(2026, 0, 1, hour));
  const sum = (days, key) => days.reduce((total, day) => total + day[key], 0);
  const plural = (count, word) => `${number.format(count)} ${word}${count === 1 ? "" : "s"}`;
  const percent = (part, whole) => whole ? Math.round(part / whole * 100) : 0;
  const escape = text => String(text).replace(/[&<>"]/g, mark => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"})[mark]);

  const ACTION_NAMES = {
    buy: "Buy cargo", sell: "Sell cargo", buy_lot: "Buy a lot", counter: "Counter", depot: "Depot",
    customs_done: "Clear customs", customs_declare: "Declare cargo", customs_buyback: "Buy back seized cargo",
    sail: "Set sail", sea: "Choice at sea", storm_ack: "Storm report read",
    buy_gun: "Buy guns", sell_gun: "Sell guns", buy_cannon: "Buy cannon", sell_cannon: "Sell cannon",
    fill_cannons: "Fill the cannons", buy_ship: "Buy a ship", sell_ship: "Sell a ship", repair: "Repair",
    recall: "Recall a ship", lay_up: "Lay up a ship",
    bank: "Bank", shares: "Shares", loan: "Loan", gift: "Gift", estate: "Estate", protection: "Protection",
    warehouse: "Warehouse", unknown: "Unnamed action",
  };
  const actionName = type => ACTION_NAMES[type] || (type.charAt(0).toUpperCase() + type.slice(1)).replace(/_/g, " ");

  const state = {range: "7", measure: "t", years: null, line: "w", allVoyages: false, allFigures: false, allMedia: false, allSubjects: false, family: false, backstage: {},
    media: {kind: null, subject: null, type: null},
    filter: {from: null, to: null, weekday: null, hour: null, area: null}};
  try { state.family = localStorage.getItem("seatrader_family") === "1"; } catch (error) { /* private mode */ }
  let activity;

  function duration(seconds) {
    seconds = Math.round(seconds);
    if (seconds > 0 && seconds < 60) return `${seconds}s`;
    const mins = Math.round(seconds / 60), hours = Math.floor(mins / 60);
    return hours ? (mins % 60 ? `${hours}h ${mins % 60}m` : `${hours}h`) : `${mins}m`;
  }

  function selected() {
    return filteredPeriods(activity.days, state.range, state.filter);
  }

  /* The days in the dates chosen, whole: what the Harbor Clock draws and what the date headings name. */
  function datedDays() {
    return sliceDays(selected().base, {from: state.filter.from, to: state.filter.to});
  }

  /* The chart spans every day of the range, unbroken so dates can be dragged across; an hour set on the clock
     shows in its line, and days off a weekday set there are dimmed, not left out. */
  function timelineDays() {
    return sliceDays(selected().base, {hour: state.filter.hour});
  }

  /* The area set from What gets used, as its index in the feed's areas; null for every area. */
  const areaAt = () => state.filter.area === null ? null : Object.keys(activity.actionAreas).indexOf(state.filter.area);
  const clockFiltered = () => state.filter.weekday !== null || state.filter.hour !== null;
  const clockWords = () => {
    const {weekday, hour} = state.filter;
    return weekday !== null && hour !== null ? `${weekdays[weekday]}s at ${hourLabel(hour)}`
      : weekday !== null ? `${weekdays[weekday]}s` : `${hourLabel(hour)} each day`;
  };

  /* Change the filter and draw the page again. The control used keeps the focus: a clock square, row or column
     is found again by its data attribute; a control that went away hands it to the filter bar, else the range. */
  function setFilter(changes, focus) {
    const active = document.activeElement;
    const spot = active && active.closest && active.closest("#heatmap") && ["cell", "row", "col"].find(key => active.dataset[key] !== undefined);
    Object.assign(state.filter, changes);
    /* A chapter on screen is redrawn without its entry animation: bars slide from their old lengths instead. */
    for (const chapter of chapters) chapter.classList.toggle("settled", chapter.classList.contains("in-view"));
    render();
    let target = focus ? focus() : spot ? get("heatmap").querySelector(`[data-${spot}="${active.dataset[spot]}"]`) : null;
    if (!target && active && active !== document.body && (!active.isConnected || active.closest("[hidden]"))) {
      target = get("filter-bar").hidden ? get("range").querySelector("[aria-pressed='true']") : get("filter-bar").querySelector("button");
    }
    if (target) target.focus({preventScroll: true});
  }

  function filterBar() {
    const chips = filterChips(state.filter);
    get("filter-bar").hidden = !chips.length;
    get("filter-chips").innerHTML = chips.map(chip =>
      `<button type="button" class="chip" data-chip="${chip.key}" aria-label="Remove ${escape(chip.text)}">${escape(chip.text)}<span aria-hidden="true">✕</span></button>`).join("");
  }

  function setPressed(group, active) {
    for (const button of group.querySelectorAll("button")) button.setAttribute("aria-pressed", String(button === active));
  }

  /* Each section's bar lengths from its last drawing, by row name: a bar redrawn after a filter change slides from
     its old length (a row new to the section from nothing). Only the latest drawing per section is kept. */
  const barLengths = new Map();

  function bars(section, rows, {empty, tone = ""}) {
    const before = barLengths.get(section) || new Map(), now = new Map();
    barLengths.set(section, now);
    if (!rows.length) return `<p class="empty">${empty}</p>`;
    const peak = Math.max(1, ...rows.map(row => row.count));
    return `<div class="bars ${tone}">${rows.map((row, index) => {
      const length = row.count / peak * 100;
      now.set(row.name, length);
      const inner = `<span class="bar-name">${escape(row.name)}</span>
        <span class="bar-track" aria-hidden="true"><span class="bar-fill" style="--length:${length}%;--from:${before.get(row.name) || 0}%;--delay:${index * 60}ms"></span></span>
        <b>${number.format(row.count)}</b><small>${row.note || ""}</small>`;
      return row.open
        ? `<button type="button" class="bar-row${row.count ? "" : " unused"}" data-open="${escape(row.open)}">${inner}</button>`
        : `<div class="bar-row${row.count ? "" : " unused"}">${inner}</div>`;
    }).join("")}</div>`;
  }

  /* ---------- health check ---------- */

  /* Each figure counts from the number it showed to its new one; a new drawing stops a count still running and
     starts from wherever it had got to. The live region is marked busy meanwhile so it is read once, at the end. */
  const shownFigures = new Map();
  let counting = 0;
  function countFigures(figures) {
    cancelAnimationFrame(counting);
    const box = get("figures"), runs = [];
    box.querySelectorAll(".figure-value").forEach((value, index) => {
      const [name, now, , show] = figures[index];
      const was = shownFigures.get(name);
      shownFigures.set(name, now);
      if (still.matches || !Number.isFinite(was) || !Number.isFinite(now) || was === now) return;
      value.textContent = show(Math.round(was));
      runs.push({name, value, from: was, to: now, show});
    });
    box.removeAttribute("aria-busy");
    if (!runs.length) return;
    box.setAttribute("aria-busy", "true");
    const start = performance.now();
    const step = time => {
      const progress = Math.min(1, Math.max(0, (time - start) / 400)), eased = 1 - (1 - progress) ** 3;
      for (const run of runs) {
        const at = progress < 1 ? run.from + (run.to - run.from) * eased : run.to;
        shownFigures.set(run.name, at);
        run.value.textContent = run.show(progress < 1 ? Math.round(at) : at);
      }
      if (progress < 1) counting = requestAnimationFrame(step);
      else { counting = 0; box.removeAttribute("aria-busy"); }
    };
    counting = requestAnimationFrame(step);
  }

  function health(days, before) {
    const sittings = sum(days, "s"), lengths = days.flatMap(day => day.sl);
    const played = days.filter(day => day.s).length;
    const figures = [
      ["Active play", sum(days, "t"), before && sum(before, "t"), duration, days.map(day => day.t),
        `played on <b>${played} of ${days.length}</b> day${days.length === 1 ? "" : "s"}`],
      ["Sittings", sittings, before && sum(before, "s"), number.format, days.map(day => day.s),
        `<b>${(days.length ? sittings / days.length : 0).toFixed(1)}</b> a day on average${state.filter.hour !== null ? ". A sitting counts in the hour it began." : ""}`],
      ["Actions", sum(days, "a"), before && sum(before, "a"), number.format, days.map(day => day.a),
        sittings ? `<b>${number.format(Math.round(sum(days, "a") / sittings))}</b> per sitting` : "no sittings"],
      ["Median sitting", medianSitting(days), before && medianSitting(before), duration, days.map(day => median(day.sl)),
        lengths.length ? `longest <b>${duration(Math.max(...lengths))}</b>` : "no sittings"],
    ];
    get("figures").innerHTML = figures.map(([name, now, was, show, daily, detail]) => {
      const change = before ? compare(now, was) : null;
      const peak = Math.max(0, ...daily);
      const spark = daily.map(value => `<i${value ? "" : ' class="zero"'} style="--h:${peak ? value / peak * 100 : 0}%"></i>`).join("");
      return `<div class="figure"><dt>${name}</dt>
        <dd class="figure-main"><span class="figure-value">${show(now)}</span><span class="spark" aria-hidden="true">${spark}</span></dd>
        <dd class="figure-foot"><span>${detail}</span>${change ? `<span class="change ${change.tone}">${change.text}</span>` : ""}</dd></div>`;
    }).join("");
    countFigures(figures);
    const dated = datedDays().length ? datedDays() : selected().base;
    const start = dated.length ? dated[0].date : null, end = dated.length ? dated[dated.length - 1].date : null;
    const year = date => yearOf.format(dateOf(date));
    get("range-label").textContent = !end ? "" : start === end ? `${dayLabel(end)}, ${year(end)}`
      : `${dayLabel(start)}${year(start) === year(end) ? "" : `, ${year(start)}`} – ${dayLabel(end)}, ${year(end)}`;
    const picked = state.filter.from !== null || state.filter.to !== null, {span} = selected();
    const live = activity.privateGame ? " · the voyage in progress appears once it closes" : "";
    get("range-note").textContent = before
      ? `Compared with the ${span === 1 ? "day" : `${span} days`} before${clockFiltered() ? ", filtered the same way" : ""}${live}`
      : state.range !== "all" || picked ? `Not enough earlier days on record to compare with${live}`
      : `Every record kept${live}`;
  }

  /* ---------- activity over time (drawn by web/harbor-tide.js) ---------- */

  function timeline(days) {
    HarborTide.timeline(days, {get activity() { return activity; }, state, get, number, plural, duration, dayLabel, hourLabel, weekdays, escape,
      cash, sailed, ending, setFilter, drill, selected, clockFiltered, clockWords, pick, areaAt,
      periods, sliceDays, voyageLanes, extendRange, dragRange, weekdayOf, sittingsAt,
      showAll() { state.range = "all"; setPressed(get("range"), get("range").querySelector("[data-range='all']")); }});
  }

  /* ---------- a day, or an hour of the week, opened up ---------- */

  const timeOfDay = seconds => {
    const hour = Math.floor(seconds / 3600) % 24, minute = Math.floor(seconds % 3600 / 60);
    return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${hour < 12 ? "am" : "pm"}`;
  };
  const voyageOf = key => activity.voyages.find(voyage => voyage.id === key);

  function voyageNote(sitting) {
    if (sitting.v === "live") return "The voyage in progress";
    const voyage = voyageOf(sitting.v);
    if (!voyage) return "A brief trial, not listed under Voyages";
    const parts = [voyage.years ? `${voyage.years}-year voyage` : "Voyage", `sailed ${sailed(voyage)}`, ending(voyage)];
    if (voyage.worth !== null) parts.push(`${cash(voyage.worth)} at the end${voyage.rank ? `, ${escape(voyage.rank)}` : ""}`);
    if (voyage.seats > 1) parts.push(plural(voyage.seats, "captain"));
    return parts.join(" · ");
  }

  /* The sittings behind a chart's choice, listed under the chart, which stays. */
  function drill({target, title, note, list, dated = false, span = [0, 86400]}) {
    const played = list.reduce((total, sitting) => total + sitting.l, 0);
    const moves = list.reduce((total, sitting) => total + sitting.a, 0);
    const showDate = dated || list.some(sitting => sitting.date !== list[0].date);
    target.hidden = false;
    target.classList.add("drill-inline");
    target.innerHTML = `<div class="detail-head">
        <p><strong>${escape(title)}</strong> ${list.length ? `${plural(list.length, "sitting")}, ${duration(played)} of play, ${plural(moves, "action")}` : ""}</p></div>
      ${list.length ? `<ol class="sittings">${list.map(sitting => `<li>
          <div class="sitting-when">${showDate ? `<span>${weekdays[weekdayOf(sitting.date)].slice(0, 3)}, ${dayLabel(sitting.date)}</span>` : ""}
            <strong>${timeOfDay(sitting.b)} – ${timeOfDay(sitting.b + sitting.l)}</strong></div>
          <dl class="sitting-figures">
            <div><dt>Length</dt><dd>${sitting.l ? duration(sitting.l) : "one move"}</dd></div>
            <div><dt>Actions</dt><dd>${number.format(sitting.a)}</dd></div>
            <div><dt>Game months</dt><dd>${sitting.m ? (sitting.m[0] === sitting.m[1] ? sitting.m[0] : `${sitting.m[0]}–${sitting.m[1]}`) : "—"}</dd></div>
          </dl>
          <p class="sitting-voyage">${voyageNote(sitting)}</p>
        </li>`).join("")}</ol>` : `<p class="empty">No sitting is on record here.</p>`}
      ${note ? `<p class="chart-note">${note}</p>` : ""}`;
    /* The sittings as a strip across the hour or day, and each voyage's card (web/harbor-clock.js). */
    if (typeof HarborClock !== "undefined" && HarborClock) HarborClock.drilled(target, list, span);
  }

  function closeDrills() {
    for (const id of ["daily-drill", "clock-drill"]) {
      get(id).hidden = true;
      get(id).innerHTML = "";
    }
  }

  /* One of a set is current: hover, focus, tap or arrow keys choose it. */
  function pick(buttons, show, steps, columns, start, signal) {
    let current;
    function select(index) {
      if (current !== undefined) { buttons[current].removeAttribute("aria-current"); buttons[current].tabIndex = -1; }
      current = index;
      buttons[index].setAttribute("aria-current", "true");
      buttons[index].tabIndex = 0;
      show(index);
    }
    buttons.forEach((button, index) => {
      button.addEventListener("pointerenter", event => { if (event.pointerType !== "touch") select(index); }, {signal});
      button.addEventListener("focus", () => select(index), {signal});
      button.addEventListener("click", () => select(index), {signal});
      button.addEventListener("keydown", event => {
        const step = steps[event.key];
        if (!step) return;
        event.preventDefault();
        const next = index + step;
        const sameRow = Math.abs(step) !== 1 || Math.floor(index / columns) === Math.floor(next / columns);
        if (sameRow && buttons[next]) buttons[next].focus();
      }, {signal});
    });
    if (buttons.length) select(Math.max(0, start));
  }

  /* ---------- harbor clock ---------- */

  let clockListeners = new AbortController();

  function harborClock(days) {
    const hours = Array.from({length: 7}, () => Array(24).fill(0));
    for (const day of days) {
      const weekday = (dateOf(day.date).getUTCDay() + 6) % 7;
      hourCounts(day, areaAt()).forEach((count, hour) => { hours[weekday][hour] += count; });
    }
    const values = hours.flat(), peak = Math.max(...values);
    const paint = count => {
      if (!count) return "var(--ha-heat-none)";
      const strength = Math.sqrt(count / peak);
      return strength < .58
        ? `color-mix(in srgb, var(--deck-jade) ${Math.round(18 + strength * 141)}%, var(--ha-heat-none))`
        : `color-mix(in srgb, var(--deck-brass) ${Math.round(Math.min(100, (strength - .58) / .42 * 100))}%, var(--deck-jade))`;
    };
    const cellName = index => `${weekdays[Math.floor(index / 24)]}, ${hourLabel(index % 24)}`;
    /* A square sets weekday and hour, a day label the whole row, an hour strip the whole column; the same again clears. */
    const {weekday: chosenDay, hour: chosenHour} = state.filter;
    const square = chosenDay !== null && chosenHour !== null;
    const lit = (weekday, hour) => (chosenDay === null || chosenDay === weekday) && (chosenHour === null || chosenHour === hour);
    const map = get("heatmap");
    map.classList.toggle("filtered", clockFiltered());
    /* The grid is built once; later drawings change its squares in place so their colours fade to the new ones. */
    if (map.querySelectorAll(".heat-cell").length !== 168) {
      map.innerHTML = `<span class="heat-corner" aria-hidden="true"></span>` +
        [[2, "12 am"], [8, "6 am"], [14, "12 pm"], [20, "6 pm"]].map(([column, label]) =>
          `<span class="heat-hour" aria-hidden="true" style="grid-column:${column}/span 3">${label}</span>`).join("") +
        Array.from({length: 24}, (_, hour) => `<button type="button" class="heat-col" data-col="${hour}" style="grid-column:${hour + 2}" aria-label="${hourLabel(hour)}, every day"></button>`).join("") +
        hours.map((row, weekday) => `<button type="button" class="heat-day" data-row="${weekday}" aria-label="${weekdays[weekday]}s, every hour">${weekdays[weekday].slice(0, 3)}</button>` +
          row.map((_, hour) => `<button type="button" class="heat-cell" data-cell="${weekday * 24 + hour}" style="--delay:${weekday * 30}ms"></button>`).join("")).join("");
    }
    const buttons = [...map.querySelectorAll(".heat-cell")];
    const rows = [...map.querySelectorAll(".heat-day")], columns = [...map.querySelectorAll(".heat-col")];
    buttons.forEach((button, index) => {
      const weekday = Math.floor(index / 24), hour = index % 24;
      button.classList.toggle("on", lit(weekday, hour));
      button.setAttribute("aria-pressed", String(square && lit(weekday, hour)));
      button.setAttribute("aria-label", `${cellName(index)}, ${plural(values[index], "action")}`);
      button.style.setProperty("--heat", paint(values[index]));
      button.removeAttribute("aria-current");
      button.tabIndex = -1;
    });
    rows.forEach(button => button.setAttribute("aria-pressed", String(!square && chosenDay === Number(button.dataset.row))));
    columns.forEach(button => button.setAttribute("aria-pressed", String(!square && chosenHour === Number(button.dataset.col))));
    clockListeners.abort();
    clockListeners = new AbortController();
    const {signal} = clockListeners;
    buttons.forEach((button, index) => button.addEventListener("click", () => {
      const weekday = Math.floor(index / 24), hour = index % 24;
      setFilter(chosenDay === weekday && chosenHour === hour ? {weekday: null, hour: null} : {weekday, hour});
    }, {signal}));
    rows.forEach(button => button.addEventListener("click", () => {
      const weekday = Number(button.dataset.row);
      setFilter(chosenDay === weekday && chosenHour === null ? {weekday: null} : {weekday, hour: null});
    }, {signal}));
    columns.forEach(button => button.addEventListener("click", () => {
      const hour = Number(button.dataset.col);
      setFilter(chosenHour === hour && chosenDay === null ? {hour: null} : {weekday: null, hour});
    }, {signal}));
    /* The grid stays put, so a focused square, day or hour keeps focus without a new focus event: it stays current. */
    const held = list => list.indexOf(document.activeElement);
    const heldRow = held(rows), heldColumn = held(columns), heldCell = held(buttons);
    rove(rows, "ArrowUp", "ArrowDown", heldRow >= 0 ? heldRow : chosenDay === null ? 0 : chosenDay, signal);
    rove(columns, "ArrowLeft", "ArrowRight", heldColumn >= 0 ? heldColumn : chosenHour === null ? 0 : chosenHour, signal);
    /* The watch, sky, "now" line, Replay and records (web/harbor-clock.js). */
    const lively = typeof HarborClock !== "undefined" && HarborClock;
    if (lively) lively.drawn({map, days, values, peak, filter: state.filter, setFilter, activity, family: state.family, countsOf: day => hourCounts(day, areaAt())});
    pick(buttons, index => {
      get("heat-readout").innerHTML = peak
        ? `<strong>${plural(values[index], state.filter.area === null ? "action" : `${state.filter.area} action`)}</strong><span>${cellName(index)}</span>`
        : "<span>No play in these dates</span>";
      if (lively) lively.point(index);
    }, {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -24, ArrowDown: 24}, 24, heldCell >= 0 ? heldCell : square ? chosenDay * 24 + chosenHour : values.indexOf(peak), signal);

    get("clock-hint").textContent = clockFiltered()
      ? "The whole page now shows only these hours. Choose the same again, or press Esc, to clear it."
      : "Choose a square, a day or an hour to show only those hours across the page.";
    if (state.filter.area !== null) get("clock-hint").textContent += ` The squares count only ${state.filter.area} actions.`;
    /* Only a square lists its sittings: a whole weekday or hour could run to hundreds. */
    if (!square) return;
    drill({target: get("clock-drill"), dated: true, title: `${weekdays[chosenDay]}s, ${hourLabel(chosenHour)}`, span: [chosenHour * 3600, (chosenHour + 1) * 3600],
      list: sittingsAt(days, chosenDay, chosenHour), note: "Every sitting at the table during this hour, in the dates chosen above."});
  }

  /* One of a row of labels takes the Tab key; arrow keys move along it. */
  function rove(buttons, back, forward, start, signal) {
    buttons.forEach((button, index) => {
      button.tabIndex = index === start ? 0 : -1;
      button.addEventListener("keydown", event => {
        const next = buttons[index + (event.key === back ? -1 : event.key === forward ? 1 : 0)];
        if (next === button || !next) return;
        event.preventDefault();
        button.tabIndex = -1;
        next.tabIndex = 0;
        next.focus();
      }, {signal});
    });
  }

  /* ---------- voyages ---------- */

  const LINES = {
    w: {name: "Net worth", powers: true, show: value => cash(value)},
    s: {name: "Fleet", show: value => plural(value, "ship")},
    p: {name: "Time played", show: value => duration(value)},
  };

  function cash(value) {
    const size = Math.abs(value);
    const [divide, unit] = size >= 1e9 ? [1e9, "B"] : size >= 1e6 ? [1e6, "M"] : size >= 1e4 ? [1e3, "K"] : [1, ""];
    const short = size / divide;
    return `${value < 0 ? "-" : ""}$${unit ? short.toFixed(short >= 100 ? 0 : short >= 10 ? 1 : 2).replace(/\.0+$|(\.\d*?)0+$/, "$1") : number.format(Math.round(short))}${unit}`;
  }

  const sailed = voyage => voyage.start === voyage.end ? dayLabel(voyage.start) : `${dayLabel(voyage.start)} – ${dayLabel(voyage.end)}`;
  const pace = voyage => voyage.months ? voyage.active / 60 / voyage.months : 0;
  const ending = voyage => voyage.finished ? "Finished" : `Stopped, month ${voyage.months}`;

  const pickName = voyage => {
    const names = {latest: "Latest", best: "Best", worst: "Worst", typical: "Typical"};
    return voyage.picks.map((pick, at) => at ? names[pick].toLowerCase() : names[pick]).join(" and ");
  };

  /* The compared voyages of one length, drawn over each other by game month. */
  function voyageChart(group) {
    const lines = group.lines, measure = LINES[state.line];
    const months = Math.max(group.years * 12, ...lines.map(voyage => voyage.curve.m[voyage.curve.m.length - 1] || 0));
    const values = lines.flatMap(voyage => voyage.curve[state.line]);
    let low = 0, high = Math.max(1, ...values), ticks;
    if (measure.powers) {
      low = 10 ** Math.floor(Math.log10(Math.max(1, Math.min(...values.filter(value => value > 0), high))));
      high = 10 ** Math.ceil(Math.log10(Math.max(high, low * 10)));
      const decades = Math.round(Math.log10(high / low)), every = Math.ceil(decades / 6);
      ticks = Array.from({length: Math.floor(decades / every) + 1}, (_, index) => low * 10 ** (index * every));
    } else {
      high = state.line === "p" ? Math.max(3600, Math.ceil(high / 3600) * 3600) : Math.max(4, Math.ceil(high / 4) * 4);
      ticks = [0, .25, .5, .75, 1].map(part => high * part);
    }
    const height = value => rise(value, low, high, measure.powers) * 100;
    const across = month => ((month - .5) / months * 100).toFixed(2);
    const label = value => state.line === "w" ? cash(value) : state.line === "p" ? duration(value) : number.format(value);
    const years = [...new Set([1, Math.ceil(group.years / 2), group.years])];
    return `<div class="plot plot-voyages">
        <div class="plot-axis plot-steps" aria-hidden="true">${ticks.map(tick => `<span style="--at:${height(tick).toFixed(2)}%">${label(tick)}</span>`).join("")}</div>
        <div class="plot-field" role="group" aria-label="Game months. Use the left and right arrow keys.">
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${lines.map((voyage, index) => ({voyage, index})).reverse().map(({voyage, index}) =>
            `<polyline class="plot-line tone-${toneOf(voyage)}" data-at="${index}" vector-effect="non-scaling-stroke" points="${voyage.curve.m.map((month, at) => `${across(month)},${(100 - height(voyage.curve[state.line][at])).toFixed(2)}`).join(" ")}"/>`).join("")}
          </svg>
          <span class="plot-mark plot-mark-bare" aria-hidden="true"></span>
          ${Array.from({length: months}, (_, index) => `<button type="button" tabindex="-1" aria-label="Month ${index + 1}"></button>`).join("")}</div>
        <div class="plot-dates" aria-hidden="true">${years.map(year => `<span>Year ${year}</span>`).join("")}</div>
      </div>
      <ol class="line-key" id="line-key" aria-live="polite"></ol>`;
  }

  /* One slim column per compared voyage. Each past voyage says how the latest stands against it. */
  function voyageCards(group) {
    const lines = group.lines, latest = lines.find(voyage => voyage.picks.includes("latest"));
    const fleet = voyage => voyage.curve.s[voyage.curve.s.length - 1];
    const versus = voyage => {
      if (!latest || voyage === latest || latest.worth === null || !voyage.worth || voyage.worth <= 0) return `<p class="vc-versus"></p>`;
      const ratio = latest.worth / voyage.worth, times = value => `${value >= 10 ? number.format(Math.round(value)) : value.toFixed(1)}×`;
      const text = ratio >= 1.05 ? `Latest made <span class="up">${times(ratio)}</span> this`
        : ratio < .5 ? `This made <span class="down">${times(1 / ratio)}</span> the latest`
        : ratio <= .95 ? `Latest made <span class="down">${Math.round((1 - ratio) * 100)}% less</span>` : "Latest made about the same";
      return `<p class="vc-versus">${text}</p>`;
    };
    const figure = (name, value) => `<div><dt>${name}</dt><dd>${value}</dd></div>`;
    return `<ol class="voyage-cards">${lines.map((voyage, index) => `<li class="voyage-card" tabindex="0" data-at="${index}" style="--tone: var(--ha-line-${toneOf(voyage)})">
        <p class="vc-role"><i class="swatch tone-${toneOf(voyage)}" aria-hidden="true"></i>${pickName(voyage)}</p>
        <p class="vc-date">${sailed(voyage)}</p>
        <p class="vc-worth">${voyage.worth === null ? "—" : cash(voyage.worth)}</p>
        <p class="vc-end ${voyage.finished ? "" : "down"}">${voyage.finished ? (voyage.rank ? escape(voyage.rank) : "Finished") : ending(voyage)}</p>
        ${versus(voyage)}
        <dl class="vc-figures">
          ${figure("Played", duration(voyage.active))}
          ${figure("Pace", voyage.months ? `${pace(voyage).toFixed(1)} min` : "—")}
          ${figure("Fights won", `${voyage.won} of ${voyage.fights}`)}
          ${figure("Ships lost", number.format(voyage.lost))}
          ${state.allFigures ? `
          ${figure("Fleet at the end", fleet(voyage) === undefined ? "—" : number.format(fleet(voyage)))}
          ${figure("Storms", number.format(voyage.storms))}
          ${figure("Customs fines", number.format(voyage.caught))}
          ${figure("Promotions", number.format(voyage.promotions))}
          ${figure("Legends told", number.format(voyage.legends))}
          ${figure("Moves refused", number.format(voyage.refused))}
          ${figure("Captains", number.format(voyage.seats))}` : ""}
        </dl>
      </li>`).join("")}</ol>
      <button type="button" class="more" id="voyage-figures">${state.allFigures ? "Fewer figures" : "Every figure"}</button>`;
  }

  /* A voyage isn't split by hour, so only picked dates narrow this chapter: the voyages that sailed in them. */
  function voyages() {
    const {from, to} = state.filter, picked = from !== null || to !== null;
    const everything = picked ? activity.voyages.filter(voyage => (from === null || voyage.end >= from) && (to === null || voyage.start <= to)) : activity.voyages;
    const groups = campaigns(everything);
    const clockNote = clockFiltered() ? `<p class="chart-note filter-note">Voyages aren't filtered by hour or weekday.</p>` : "";
    const trials = activity.trials && !picked ? `<p class="chart-note">${plural(activity.trials, "brief trial")} not listed: under 20 actions or 5 minutes of play.</p>` : "";
    if (!groups.length) {
      get("voyage-body").innerHTML = `${clockNote}<p class="empty">${picked ? "No voyage sailed in these dates." : "No voyage is on record yet."}</p>${trials}`;
      return;
    }
    const group = groups.find(entry => entry.years === state.years) || [...groups].sort((a, b) => b.all.length - a.all.length)[0];
    if (!picked) state.years = group.years;
    const rows = group.all, lines = group.lines;
    const done = rows.filter(voyage => voyage.finished).length;
    const stopped = rows.filter(voyage => !voyage.finished);
    const where = picked ? "in these dates" : "on record";
    get("voyage-body").innerHTML = `${clockNote}<div class="card-tools">
        <div class="segmented" id="voyage-years" role="group" aria-label="Campaign length">${groups.map(entry =>
          `<button type="button" aria-pressed="${entry === group}" data-years="${entry.years}">${entry.years}-year <small>${entry.all.length}</small></button>`).join("")}</div>
        <div class="segmented" id="voyage-line" role="group" aria-label="Compare by">${Object.entries(LINES).map(([key, line]) =>
          `<button type="button" aria-pressed="${key === state.line}" data-line="${key}">${line.name}</button>`).join("")}</div>
      </div>
      <dl class="trio">
        <div><dt>Reached their result</dt><dd>${done} of ${rows.length}</dd></div>
        <div><dt>Typical pace</dt><dd>${median(rows.filter(voyage => voyage.months).map(pace)).toFixed(1)} <small>min a game month</small></dd></div>
        <div><dt>Stopped early</dt><dd class="${stopped.length ? "down" : ""}">${stopped.length}${stopped.length ? ` <small>at month ${stopped.map(voyage => voyage.months).sort((x, y) => x - y).join(", ")}</small>` : ""}</dd></div>
      </dl>
      ${lines.length ? voyageChart(group) + voyageCards(group) : `<p class="empty">None of the compared ${group.years}-year voyages sailed in these dates. The full list below has the ones that did.</p>`}
      <p class="chart-note">${picked ? `${lines.length} of the ${plural(rows.length, `${group.years}-year voyage`)} ${where} ${lines.length === 1 ? "is" : "are"} among those compared across every record.`
        : lines.length === 1 ? `The only ${group.years}-year voyage ${where}.` : lines.length === rows.length ? `All ${lines.length} ${group.years}-year voyages ${where}.` : `${lines.length} of ${rows.length} ${group.years}-year voyages: the latest, the best and worst final net worth${done > 1 ? " among those finished" : ""}, and the ${plural(lines.filter(voyage => voyage.picks[0] === "typical").length, "voyage")} nearest the middle.`}
        ${lines.length ? "Point at a voyage to pick out its line." : ""}
        A voyage with several captains follows its leading house. ${picked ? "Only voyages that sailed in the dates picked are shown." : "This chapter covers every record, whatever range is chosen above; a stretch of days picked on the chart narrows it."}</p>
      ${state.allVoyages ? `<div class="table-wrap"><table>
        <thead><tr><th scope="col">Sailed</th><th scope="col">Length</th><th scope="col">Played</th><th scope="col">Game months</th><th scope="col">Pace</th><th scope="col">Final net worth</th><th scope="col">Captains</th><th scope="col">Ended</th></tr></thead>
        <tbody>${everything.map(voyage => `<tr>
          <th scope="row">${sailed(voyage)}</th>
          <td>${voyage.years ? `${voyage.years}-year` : "—"}</td>
          <td>${duration(voyage.active)}</td>
          <td>${voyage.months}</td>
          <td>${voyage.months ? `${pace(voyage).toFixed(1)} min` : "—"}</td>
          <td>${voyage.worth === null ? "—" : cash(voyage.worth)}</td>
          <td>${voyage.seats}</td>
          <td class="${voyage.finished ? "up" : "down"}">${voyage.finished ? "Reached its result" : "Stopped early"}</td>
        </tr>`).join("")}</tbody>
      </table></div>` : ""}
      <button type="button" class="more" id="voyage-more">${state.allVoyages ? "Hide the full list" : `List all ${plural(everything.length, "voyage")}`}</button>
      ${trials}`;

    get("voyage-years").addEventListener("click", event => {
      const button = event.target.closest("button");
      if (button) { state.years = Number(button.dataset.years); voyages(); }
    });
    get("voyage-line").addEventListener("click", event => {
      const button = event.target.closest("button");
      if (button) { state.line = button.dataset.line; voyages(); }
    });
    get("voyage-more").addEventListener("click", () => { state.allVoyages = !state.allVoyages; voyages(); });
    if (!lines.length) return;
    const field = get("voyage-body").querySelector(".plot-field");
    const buttons = [...field.querySelectorAll("button")];
    const newest = lines[0].curve.m;
    pick(buttons, index => {
      field.style.setProperty("--x", `${((index + .5) / buttons.length * 100).toFixed(2)}%`);
      get("line-key").innerHTML = `<li class="line-month"><strong>Month ${index + 1}</strong><span>year ${Math.ceil((index + 1) / 12)}</span></li>` + lines.map((voyage, at) => {
        const value = curveAt(voyage.curve, state.line, index + 1);
        return `<li><i class="swatch tone-${toneOf(voyage)}" aria-hidden="true"></i><span>${pickName(voyage)}</span><b>${value === null ? "—" : LINES[state.line].show(value)}</b></li>`;
      }).join("");
    }, {ArrowLeft: -1, ArrowRight: 1}, buttons.length, Math.min(buttons.length, newest[newest.length - 1] || 1) - 1);
    get("voyage-figures").addEventListener("click", () => { state.allFigures = !state.allFigures; voyages(); });
    const plot = get("voyage-body").querySelector(".plot-voyages");
    const spotlight = at => {
      plot.classList.toggle("has-focus", at !== null);
      plot.querySelectorAll(".plot-line").forEach(line => line.classList.toggle("is-focus", line.dataset.at === at));
    };
    get("voyage-body").querySelectorAll(".voyage-card").forEach(card => {
      card.addEventListener("pointerenter", () => spotlight(card.dataset.at));
      card.addEventListener("focus", () => spotlight(card.dataset.at));
      card.addEventListener("pointerleave", () => spotlight(null));
      card.addEventListener("blur", () => spotlight(null));
    });
  }

  /* ---------- what gets used ---------- */

  /* Line icons for the areas, the game deck's own (DECK_ICONS in web/deck.js): market, port, chart, fleet, ledger, tally. */
  const AREA_ICONS = [
    '<path d="M12 3v17M7 20h10M4 7h16M6.5 7l-3 7a3.4 3.4 0 0 0 6 0zM17.5 7l-3 7a3.4 3.4 0 0 0 6 0z"/><circle cx="12" cy="4" r="1.2"/>',
    '<circle cx="12" cy="5" r="2"/><path d="M12 7v13M8 10.5h8M4.5 13.5A7.5 7.5 0 0 0 12 20a7.5 7.5 0 0 0 7.5-6.5M4.5 13.5l-1.3 2M4.5 13.5l2 1.2M19.5 13.5l1.3 2M19.5 13.5l-2 1.2"/>',
    '<circle cx="12" cy="12" r="8.5"/><path d="M12 6.5l2 5.5-2 5.5-2-5.5zM12 2v2M12 20v2M2 12h2M20 12h2"/>',
    '<path d="M11 3v13M11 4l7 9h-7M11 6l-5 7h5M3 17h18l-2.5 3.5h-13z"/>',
    '<path d="M5 4.5h11a3 3 0 0 1 3 3V20H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11M9 8h6M9 10.8h4"/>',
    '<path d="M4 20h16M6 17V11M10.5 17V6M15 17v-4M19.5 17V8"/>',
  ];
  const areaIcon = index => `<svg class="area-icon" viewBox="0 0 24 24" aria-hidden="true">${AREA_ICONS[Math.min(index, AREA_ICONS.length - 1)]}</svg>`;

  /* Each pile's counters at its last drawing: a redrawn pile keeps the counters it had and drops in only new ones. */
  const pileCounts = new Map();

  /* A stack of trade counters. They clatter down one after another when the chapter scrolls in, each pile over its
     own 3.5 to 6 seconds; after a filter change only the counters it gained fall. */
  function pile(key, count, peak, most) {
    const counters = counterCount(count, peak, most), had = pileCounts.get(key) || 0;
    pileCounts.set(key, counters);
    const spread = 3.5 + Math.random() * 2.5;
    return `<span class="pile" aria-hidden="true">${Array.from({length: counters}, (_, index) =>
      `<i${index >= had ? ' class="fresh"' : ""} style="--delay:${(index / Math.max(1, counters) * (spread - .7)).toFixed(2)}s;--fresh:${((index - had) * .06).toFixed(2)}s;--tilt:${(Math.random() * 6 - 3).toFixed(1)}px"></i>`).join("")}</span>`;
  }

  const share = (part, whole) => part && part / whole < .01 ? "under 1%" : `${percent(part, whole)}%`;
  const refusedOf = (days, type) => days.reduce((total, day) => total + ((day.rt || {})[type] || 0), 0);
  const trend = (now, was, before) => {
    if (!before) return "";
    const change = compare(now, was);
    const mark = change.tone === "up" ? "▲ " : change.tone === "down" ? "▼ " : "";
    return `<span class="change ${change.tone}">${mark}${change.text}</span>`;
  };

  /* How the mix of areas moved from one day of play to the next: each day's actions as shares, stacked, one band
     per area. Days without play are left out, so a quiet week does not flatten it. */
  const playedDays = days => days.filter(day => (day.c || []).some(Boolean));
  function ribbon(days, names) {
    if (days.length < 2) return `<p class="empty">The mix needs two days of play in these dates.</p>`;
    const shares = days.map(day => {
      const all = (day.c || []).reduce((total, count) => total + count, 0);
      return names.map((_, index) => all ? ((day.c || [])[index] || 0) / all : 0);
    });
    const across = index => (index / (days.length - 1) * 100).toFixed(2);
    const level = (at, upto) => (100 - shares[at].slice(0, upto).reduce((total, share) => total + share, 0) * 100).toFixed(2);
    const bands = names.map((name, area) => {
      const top = days.map((_, at) => `${across(at)},${level(at, area + 1)}`), bottom = days.map((_, at) => `${across(at)},${level(at, area)}`).reverse();
      return `<polygon class="band area-${area}${state.filter.area === name ? " is-chosen" : ""}" points="${top.join(" ")} ${bottom.join(" ")}"/>`;
    }).join("");
    const labels = [...new Set([0, Math.floor((days.length - 1) / 2), days.length - 1])];
    return `<div class="ribbon${state.filter.area === null ? "" : " has-choice"}">
        <div class="ribbon-field" role="group" aria-label="Days. Use the left and right arrow keys.">
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${bands}</svg>
          <span class="plot-mark plot-mark-bare" aria-hidden="true"></span>
          ${days.map(day => `<button type="button" tabindex="-1" aria-label="${dayLabel(day.date)}"></button>`).join("")}
        </div>
        <div class="plot-dates" aria-hidden="true">${labels.map(index => `<span>${dayLabel(days[index].date)}</span>`).join("")}</div>
      </div>
      <p class="readout" id="ribbon-readout" aria-live="polite"></p>`;
  }

  function wireRibbon(days, names) {
    const field = get("used-body").querySelector(".ribbon-field");
    if (!field) return;
    const buttons = [...field.querySelectorAll("button")];
    pick(buttons, index => {
      const day = days[index], all = (day.c || []).reduce((total, count) => total + count, 0);
      field.style.setProperty("--x", `${(index / (days.length - 1) * 100).toFixed(2)}%`);
      const top = names.map((name, area) => ({name, area, count: (day.c || [])[area] || 0})).filter(entry => entry.count).sort((a, b) => b.count - a.count).slice(0, 3);
      get("ribbon-readout").innerHTML = all
        ? `<strong>${dayLabel(day.date)}</strong>${top.map(entry => `<span><i class="swatch area-${entry.area}" aria-hidden="true"></i>${escape(entry.name)} ${percent(entry.count, all)}%</span>`).join("")}`
        : `<strong>${dayLabel(day.date)}</strong><span>No play</span>`;
    }, {ArrowLeft: -1, ArrowRight: 1}, buttons.length, buttons.length - 1);
  }

  /* Which area captains went to next, within a sitting: each area on the left pours into the areas on the right. */
  function flowChart(flow, names) {
    const total = flow.flat().reduce((all, count) => all + count, 0);
    if (!total) return `<p class="empty">No sitting in these dates had two moves in a row.</p>`;
    const outOf = flow.map(row => row.reduce((all, count) => all + count, 0));
    const into = names.map((_, to) => flow.reduce((all, row) => all + row[to], 0));
    const shown = names.map((_, area) => area).filter(area => outOf[area] || into[area]);
    const gap = 3, room = 100 - gap * (shown.length - 1);
    const stack = sizes => {
      let at = 0;
      const tops = {};
      for (const area of shown) { tops[area] = at; at += sizes[area] / total * room + gap; }
      return tops;
    };
    const left = stack(outOf), right = stack(into), poured = {...left}, filled = {...right};
    let paths = "";
    for (const from of shown) for (const to of shown) {
      const count = flow[from][to];
      if (!count) continue;
      const tall = count / total * room, y0 = poured[from], y1 = filled[to];
      poured[from] += tall;
      filled[to] += tall;
      paths += `<path class="stream area-${from}" data-from="${from}" d="M4 ${y0.toFixed(2)}C50 ${y0.toFixed(2)} 50 ${y1.toFixed(2)} 96 ${y1.toFixed(2)}L96 ${(y1 + tall).toFixed(2)}C50 ${(y1 + tall).toFixed(2)} 50 ${(y0 + tall).toFixed(2)} 4 ${(y0 + tall).toFixed(2)}Z"/>`;
    }
    const nodes = (tops, sizes, side) => shown.filter(area => sizes[area]).map(area =>
      `<rect class="node area-${area}" x="${side ? 96 : 0}" y="${tops[area].toFixed(2)}" width="4" height="${(sizes[area] / total * room).toFixed(2)}"/>`).join("");
    /* Each label beside the middle of its bar, nudged apart so small areas' names do not sit on each other. */
    const places = (tops, sizes) => {
      const spots = shown.filter(area => sizes[area]).map(area => ({area, at: tops[area] + sizes[area] / total * room / 2}));
      for (let index = 1; index < spots.length; index++) spots[index].at = Math.max(spots[index].at, spots[index - 1].at + 7);
      for (let index = spots.length - 1; index >= 0; index--) spots[index].at = Math.min(spots[index].at, index === spots.length - 1 ? 98 : spots[index + 1].at - 7);
      return Object.fromEntries(spots.map(spot => [spot.area, spot.at]));
    };
    const leftAt = places(left, outOf), rightAt = places(right, into);
    const label = (spots, area) => `--at:${spots[area].toFixed(2)}%`;
    return `<div class="flow">
        <div class="flow-side" role="group" aria-label="Moved from. Use the up and down arrow keys.">${shown.filter(area => outOf[area]).map(area =>
          `<button type="button" tabindex="-1" data-from="${area}" style="${label(leftAt, area)}">${escape(names[area])}</button>`).join("")}</div>
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${paths}${nodes(left, outOf, false)}${nodes(right, into, true)}</svg>
        <div class="flow-side flow-to" aria-hidden="true">${shown.filter(area => into[area]).map(area =>
          `<span style="${label(rightAt, area)}">${escape(names[area])}</span>`).join("")}</div>
      </div>
      <p class="readout" id="flow-readout" aria-live="polite"></p>`;
  }

  function wireFlow(flow, names) {
    const box = get("used-body").querySelector(".flow");
    if (!box) return;
    const buttons = [...box.querySelectorAll(".flow-side button")];
    const chosen = buttons.findIndex(button => names[button.dataset.from] === state.filter.area);
    pick(buttons, index => {
      const from = Number(buttons[index].dataset.from), row = flow[from], all = row.reduce((sum, count) => sum + count, 0);
      box.classList.add("has-focus");
      box.querySelectorAll(".stream").forEach(stream => stream.classList.toggle("is-focus", Number(stream.dataset.from) === from));
      const next = row.map((count, to) => ({to, count})).filter(entry => entry.count).sort((a, b) => b.count - a.count).slice(0, 3);
      get("flow-readout").innerHTML = `<strong>After ${escape(names[from])}</strong>${next.map(entry =>
        `<span><i class="swatch area-${entry.to}" aria-hidden="true"></i>${entry.to === from ? "more of the same" : escape(names[entry.to])} ${percent(entry.count, all)}%</span>`).join("")}`;
    }, {ArrowUp: -1, ArrowDown: 1}, buttons.length, chosen >= 0 ? chosen : 0);
  }

  /* The actions nobody touched: dusty counters in the back drawer. */
  function drawer(idle) {
    if (!idle.length) return "";
    return `<section class="drawer" aria-labelledby="drawer-title">
        <h3 id="drawer-title">The back drawer</h3>
        <p class="chart-note">${plural(idle.length, "action")} nobody used in these dates. A feature nobody finds may need a better door.</p>
        <ul class="dusty">${idle.map(({type, name}) => `<li><i aria-hidden="true"></i><span>${escape(actionName(type))}</span><small>${escape(name)}</small></li>`).join("")}</ul>
      </section>`;
  }

  function used(days, before) {
    const names = Object.keys(activity.actionAreas);
    const areas = areaTotals(days, activity.actionAreas), was = before ? areaTotals(before, activity.actionAreas) : null;
    const total = areas.reduce((all, area) => all + area.count, 0);
    const chosen = areas.find(entry => entry.name === state.filter.area);
    const flow = areaFlow(days, activity.actionAreas);
    const target = get("used-body");
    if (!total) {
      target.innerHTML = `<p class="empty">No play in these dates.</p>`;
      return;
    }
    const listed = areas.slice(0, -1);
    const idle = (chosen ? [chosen] : listed).filter(area => listed.includes(area))
      .flatMap(area => area.actions.filter(action => !action.count).map(action => ({type: action.type, name: area.name})));
    let tray;
    if (chosen) {
      const index = names.indexOf(chosen.name), wasArea = was && was[index];
      const piles = chosen.actions.filter(action => action.count).sort((a, b) => b.count - a.count);
      const peak = Math.max(1, ...piles.map(action => action.count));
      const refused = piles.reduce((all, action) => all + refusedOf(days, action.type), 0);
      tray = `<div class="detail-head"><button type="button" class="back" id="used-back">All areas</button>
          <p><strong>${areaIcon(index)}${escape(chosen.name)}</strong> ${plural(chosen.count, "action")}, ${percent(chosen.count, total)}% of all play ${trend(chosen.count, wasArea && wasArea.count, was)}</p></div>
        ${piles.length ? `<ol class="tray tray-actions area-${index}">${piles.map(action => {
          const turned = refusedOf(days, action.type), next = nextAfter(days, action.type), after = next.reduce((all, entry) => all + entry.count, 0);
          const prior = was && (was[index].actions.find(entry => entry.type === action.type) || {count: 0}).count;
          return `<li class="stack">
            ${pile(`${chosen.name}:${action.type}`, action.count, peak, 12)}
            <span class="stack-name">${escape(actionName(action.type))}</span>
            <b class="stack-count">${number.format(action.count)}</b>
            <small class="stack-note">${share(action.count, chosen.count)} ${trend(action.count, prior, was)}</small>
            ${turned ? `<small class="friction" title="Moves the rules refused against those accepted">turned down ${number.format(turned)}× · ${share(turned, turned + action.count)}</small>` : ""}
            ${after ? `<small class="then">then ${next.slice(0, 2).map(entry => `${entry.type === action.type ? "the same again" : escape(actionName(entry.type))} ${percent(entry.count, after)}%`).join(", ")}</small>` : ""}
          </li>`;
        }).join("")}</ol>` : `<p class="empty">Nothing in this area was used in these dates.</p>`}
        ${refused ? `<p class="chart-note">The rules turned down ${plural(refused, "move")} here. <a href="#catches">See where it catches</a></p>` : ""}`;
    } else {
      const peak = Math.max(1, ...areas.map(area => area.count));
      tray = `<ol class="tray" role="list">${areas.map((area, index) => ({area, index})).filter(({area}) => area.count).sort((a, b) => b.area.count - a.area.count).map(({area, index}) => `<li>
          <button type="button" class="stack area-${index}" data-open="${escape(area.name)}">
            ${pile(area.name, area.count, peak, 14)}
            ${areaIcon(index)}
            <span class="stack-name">${escape(area.name)}</span>
            <b class="stack-count">${number.format(area.count)}</b>
            <small class="stack-note">${share(area.count, total)} ${trend(area.count, was && was[index].count, was)}</small>
          </button></li>`).join("")}</ol>
        <p class="chart-note">Choose an area to tip out its counters and show only that area on the Harbor Clock and the activity chart.</p>`;
    }
    target.innerHTML = `${tray}
      <section class="used-part" aria-labelledby="ribbon-title"><h3 id="ribbon-title">The mix, day by day</h3>${ribbon(playedDays(days), names)}</section>
      <section class="used-part" aria-labelledby="flow-title"><h3 id="flow-title">What comes next</h3>
        <p class="chart-note flow-dek">Where captains went straight after each area, within one sitting.</p>${flowChart(flow, names)}</section>
      ${drawer(idle)}`;
    wireRibbon(playedDays(days), names);
    wireFlow(flow, names);
    const back = get("used-back");
    if (back) back.addEventListener("click", () => setFilter({area: null}, () => target.querySelector(`[data-open="${CSS.escape(chosen.name)}"]`)));
    for (const button of target.querySelectorAll("[data-open]")) {
      button.addEventListener("click", () => setFilter({area: button.dataset.open}, () => get("used-back")));
    }
  }

  /* ---------- where it catches ---------- */

  function catches(days) {
    const counts = {};
    for (const day of days) for (const [type, count] of Object.entries(day.rt)) counts[type] = (counts[type] || 0) + count;
    const total = sum(days, "r"), actions = sum(days, "a");
    get("catch-dek").textContent = total
      ? `${plural(total, "refusal")} against ${plural(actions, "accepted action")}`
      : "A refusal is a move the rules turned down";
    get("catch-body").innerHTML = bars("catches", Object.entries(counts).sort((a, b) => b[1] - a[1]).map(([type, count]) =>
      ({name: actionName(type), count, note: `${percent(count, total)}%`})), {empty: "No move was refused in these dates.", tone: "warn"});
  }

  /* ---------- time at the table ---------- */

  /* Drawn by web/table-time.js; this hands over the days and the page's own helpers. */
  function sittings(days) {
    TableTime.reset();
    TableTime.render({days, before: selected().before, dated: datedDays(), clockFiltered: clockFiltered(), hour: state.filter.hour,
      say: activity.say.sittings, duration, plural, number, escape, dayLabel, weekdays, compare, timeOfDay, voyageNote, drill});
  }

  /* ---------- voices ---------- */

  /* Drawn by harbor-voices.js. Quoted lines are counted by day, so they take the dates and weekday but not the hour. */
  function voices(days) {
    const {base, before} = selected();
    window.HarborVoices.render({activity, days, before, datedDays: datedDays(),
      lineDays: sliceDays(base, {from: state.filter.from, to: state.filter.to, weekday: state.filter.weekday}),
      hour: state.filter.hour, weekday: state.filter.weekday !== null, clockFiltered: clockFiltered(),
      get, number, percent, escape, dayLabel, hourLabel});
  }

  /* ---------- most viewed pictures and clips ---------- */

  const KINDS = {persona: ["Cast", "Characters", "Everyone"], port: ["Ports", "Ports", "Every port"], ship: ["Ships", "Ships", "Every ship"],
    service: ["Services", "Services", "Every service"], cargo: ["Cargo", "Cargoes", "Every cargo"], scene: ["Scenes", "Scenes", "Every scene"],
    rank: ["Ranks", "Ranks", "Every rank"]};
  const caps = text => text.charAt(0).toUpperCase() + text.slice(1).replace(/[-_]/g, " ");
  const kindWords = kind => KINDS[kind] || [caps(kind), caps(kind), "All"];
  const subjectName = (kind, subject) => ((activity.mediaNames || {})[kind] || {})[subject] || caps(subject);

  /* Clips play while the pointer rests on them, from the start each time; still when motion is turned down. */
  function hoverPlay(box) {
    for (const clip of box.querySelectorAll(".views video")) {
      const item = clip.closest("li");
      item.addEventListener("pointerenter", () => { if (!still.matches) clip.play().catch(() => {}); });
      item.addEventListener("pointerleave", () => { clip.pause(); clip.currentTime = 0; });
    }
  }

  function gallery(days) {
    const library = activity.media, daily = activity.mediaDailySince, hourly = activity.mediaHourlySince;
    const {from, to, weekday, hour} = state.filter, filtered = filterChips(state.filter).length > 0;
    /* Counts by day began later than the totals did. Unfiltered, "All records" or a range they do not cover yet
       shows the totals. A filter counts only the days from when they began, and shows totals only when there are
       no day counts at all. Counts by hour began later still: an hour set before then shows whole days. */
    const dated = datedDays();
    const first = days.length ? days[0].date : dated.length ? dated[0].date : null;
    const covered = daily && first >= daily;
    const everything = filtered ? !daily : state.range === "all" || !covered;
    const trimmed = filtered && daily && !covered;
    const allBefore = trimmed && dated.length > 0 && dated[dated.length - 1].date < daily;
    const fromDaily = list => trimmed ? list.filter(day => day.date >= daily) : list;
    const shownDays = fromDaily(days);
    const firstCounted = shownDays.length ? shownDays[0].date : null;
    const wholeDays = hour !== null && !everything && firstCounted !== null && !(hourly && firstCounted >= hourly);
    const counted = wholeDays ? fromDaily(sliceDays(selected().base, {from, to, weekday})) : shownDays;
    const seen = everything ? activity.mediaAll : mediaSeen(counted);
    /* Movers need the period before counted the same way: by day, and by hour when an hour is set. */
    const {before, span} = selected();
    const compared = !everything && !wholeDays && before && before[0].date >= daily && (hour === null || (hourly && before[0].date >= hourly));
    const seenBefore = compared ? mediaSeen(before) : null;

    const pick = state.media;
    const kinds = new Map();
    for (const item of rankMedia(seen, library)) kinds.set(item.kind, (kinds.get(item.kind) || 0) + item.count);
    if (pick.kind !== null && !kinds.has(pick.kind)) kinds.set(pick.kind, 0);
    const subjects = new Map();
    if (pick.kind !== null) {
      for (const item of rankMedia(seen, library, {kind: pick.kind})) {
        const entry = subjects.get(item.subject) || {count: 0, face: null};
        entry.count += item.count;
        entry.face = entry.face || (item.t === "video" ? item.po : item.u) || null;
        subjects.set(item.subject, entry);
      }
      if (pick.subject !== null && !subjects.has(pick.subject)) subjects.set(pick.subject, {count: 0, face: null});
    }
    const narrow = {kind: pick.kind, subject: pick.subject};
    const ranked = type => rankMedia(seen, library, {...narrow, type});
    const pictures = ranked("image"), clips = ranked("video");
    const movesOf = (list, type) => compared ? mediaMoves(list, rankMedia(seenBefore, library, {...narrow, type})) : new Map();
    const total = list => list.reduce((all, item) => all + item.count, 0);

    get("gallery-dek").textContent = !activity.mediaSince ? "No pictures or clips have been counted yet"
      : everything && filtered ? `Totals since ${dayLabel(activity.mediaSince)}. Counts by day begin with the next picture shown, so the filters above don't apply here yet.`
      : state.range === "all" && !filtered ? `Every picture and clip sent to a screen since ${dayLabel(activity.mediaSince)}`
      : !covered && !filtered ? `Totals since ${dayLabel(activity.mediaSince)}. Counts by day ${daily ? `began ${dayLabel(daily)}` : "begin with the next picture shown"}, so shorter ranges fill in from there.`
      : [trimmed ? `Counts from ${dayLabel(daily)} on, when day-by-day counting began.` : "",
        wholeDays ? (hourly ? `Counts by hour began ${dayLabel(hourly)}; these show the whole day.` : "Counts by hour begin with the next picture shown; these show the whole day.") : "",
        compared ? `Arrows show the climb against the ${plural(span, "day")} before.` : ""]
        .filter(Boolean).join(" ") || "How often each picture and clip was sent to a screen";

    const thumb = item => item.t === "video"
      ? `<video src="${escape(item.u)}"${item.po ? ` poster="${escape(item.po)}" preload="none"` : ` preload="metadata"`} muted playsinline loop aria-hidden="true"></video>`
      : `<img src="${escape(item.u)}" alt="" loading="lazy">`;
    const move = shift => shift === undefined || shift === 0 ? ""
      : shift === "new" ? `<em class="move move-new">New</em>`
      : `<em class="move ${shift > 0 ? "move-up" : "move-down"}"><span aria-hidden="true">${shift > 0 ? "▲" : "▼"}</span> ${Math.abs(shift)}<span class="visually-hidden"> ${Math.abs(shift) === 1 ? "place" : "places"} ${shift > 0 ? "up" : "down"}</span></em>`;
    const label = item => {
      const name = subjectName(item.kind, item.subject), heading = item.title ? caps(item.title) : name;
      return `<strong>${escape(heading)}</strong><small>${escape(kindWords(item.kind)[0])}${heading.toLowerCase() === name.toLowerCase() ? "" : ` · ${escape(name)}`}</small>`
        + (item.b ? `<small class="size">${fileSize(item.b)}</small>` : "");
    };
    const who = pick.subject !== null ? ` of ${subjectName(pick.kind, pick.subject)}` : pick.kind !== null ? ` among the ${kindWords(pick.kind)[0].toLowerCase()}` : "";
    const list = (items, word, shape, moves) => {
      if (!items.length) return `<p class="empty">${allBefore ? `Counts by day began ${dayLabel(daily)}, after these dates.` : `No ${word}${escape(who)} shown in these dates.`}</p>`;
      const shown = items.slice(0, state.allMedia ? 12 : 5), podium = shown.length >= 3;
      return `<ol class="views ${shape}">${shown.map((item, rank) => `<li${podium && rank === 0 ? ` class="podium"` : ""}>
        <figure>${thumb(item)}<i>${rank + 1}</i>${move(moves.get(item.id))}<b>${number.format(item.count)}</b></figure>
        ${podium && rank === 0 ? `<span class="favourite">The favourite</span>` : ""}${label(item)}</li>`).join("")}</ol>`;
    };

    const kindButtons = [["", "Everything", total(rankMedia(seen, library))], ...[...kinds].sort((a, b) => b[1] - a[1]).map(([kind, count]) => [kind, kindWords(kind)[0], count])];
    const ranking = [...subjects].sort((a, b) => b[1].count - a[1].count);
    const listed = state.allSubjects ? ranking : ranking.slice(0, 8);
    if (pick.subject !== null && !listed.some(([subject]) => subject === pick.subject)) listed.push(ranking.find(([subject]) => subject === pick.subject));
    const face = (subject, entry) => entry.face ? `<img src="${escape(entry.face)}" alt="" loading="lazy">`
      : `<span class="face-blank" aria-hidden="true">${escape(subjectName(pick.kind, subject).charAt(0))}</span>`;
    const showPictures = pick.type !== "video", showClips = pick.type !== "image";

    /* File sizes: what the items counted above cost to send (size × times sent), the heaviest of them, and the
       whole library on disk. */
    const sent = item => item.b * item.count;
    const sentOf = list => list.reduce((all, item) => all + sent(item), 0);
    const onScreen = [...(showPictures ? pictures : []), ...(showClips ? clips : [])];
    const heaviest = onScreen.filter(item => item.b).sort((a, b) => sent(b) - sent(a)).slice(0, 5);
    const average = list => { const sized = list.filter(item => item.b); return sized.length ? fileSize(sized.reduce((all, item) => all + item.b, 0) / sized.length) : "—"; };
    const disk = activity.mediaDisk || {}, diskOf = type => disk[type] || {n: 0, b: 0};
    const diskParts = [["image", "picture"], ["video", "clip"]].filter(([type]) => diskOf(type).n)
      .map(([type, word]) => `${number.format(diskOf(type).n)} ${word}${diskOf(type).n === 1 ? "" : "s"}, ${fileSize(diskOf(type).b)}`);
    const sizes = `<section class="sizes" aria-labelledby="sizes-title">
        <h3 id="sizes-title">File sizes</h3>
        <dl class="trio">
          <div><dt>Sent to screens</dt><dd>${fileSize(sentOf(onScreen))}</dd></div>
          ${showPictures ? `<div><dt>Average picture</dt><dd>${average(pictures)}</dd></div>` : ""}
          ${showClips && clips.length ? `<div><dt>Average clip</dt><dd>${average(clips)}</dd></div>` : ""}
        </dl>
        ${heaviest.length ? `<h4>Heaviest to send</h4><ol class="heavy">${heaviest.map(item => `<li>
          <span class="heavy-name">${escape(item.title ? caps(item.title) : subjectName(item.kind, item.subject))} <small>${item.t === "video" ? "Clip" : "Picture"} · ${fileSize(item.b)} × ${number.format(item.count)}</small></span>
          <b>${fileSize(sent(item))}</b></li>`).join("")}</ol>` : ""}
        ${diskParts.length ? `<p class="disk">The whole library on disk: ${diskParts.join(" and ")}${diskParts.length > 1 ? `, ${fileSize(diskOf("image").b + diskOf("video").b)} in all` : ""}.</p>` : ""}
      </section>`;

    get("gallery-body").innerHTML = `<div class="card-tools media-tools">
        <div class="segmented" id="media-kind" role="group" aria-label="Kind of picture">${kindButtons.map(([kind, name, count]) =>
          `<button type="button" aria-pressed="${(pick.kind || "") === kind}" data-kind="${escape(kind)}">${escape(name)} <small>${number.format(count)}</small></button>`).join("")}</div>
        <div class="segmented" id="media-type" role="group" aria-label="Pictures or clips">${[["", "Both"], ["image", "Pictures"], ["video", "Clips"]].map(([type, name]) =>
          `<button type="button" aria-pressed="${(pick.type || "") === type}" data-type="${type}">${name}</button>`).join("")}</div>
      </div>
      ${pick.kind !== null ? `<div class="faces" id="media-subject" role="group" aria-label="${escape(kindWords(pick.kind)[1])}">
        <button type="button" class="face" aria-pressed="${pick.subject === null}" data-subject=""><span class="face-blank" aria-hidden="true">✦</span>${escape(kindWords(pick.kind)[2])}</button>
        ${listed.map(([subject, entry]) => `<button type="button" class="face" aria-pressed="${subject === pick.subject}" data-subject="${escape(subject)}">${face(subject, entry)}${escape(subjectName(pick.kind, subject))} <small>${number.format(entry.count)}</small></button>`).join("")}
        ${ranking.length > 8 ? `<button type="button" class="more face-more" id="subject-more">${state.allSubjects ? "Fewer" : `All ${ranking.length}`}</button>` : ""}
      </div>` : ""}
      <dl class="trio">
        <div><dt>Pictures shown</dt><dd>${number.format(total(pictures))}</dd></div>
        <div><dt>Clips played</dt><dd>${number.format(total(clips))}</dd></div>
        <div><dt>Different items</dt><dd>${number.format(pictures.length + clips.length)}</dd></div>
      </dl>
      <div class="views-pair">
        ${showPictures ? `<section><h3>Pictures</h3>${list(pictures, "pictures", "portrait", movesOf(pictures, "image"))}</section>` : ""}
        ${showClips ? `<section><h3>Clips</h3>${list(clips, "clips", "square", movesOf(clips, "video"))}</section>` : ""}
      </div>
      ${Math.max(showPictures ? pictures.length : 0, showClips ? clips.length : 0) > 5 ? `<button type="button" class="more" id="media-more">${state.allMedia ? "Show the top five" : "Show the top twelve"}</button>` : ""}
      ${onScreen.length ? sizes : ""}`;

    const box = get("gallery-body");
    hoverPlay(box);
    /* Redrawn in place: the control pressed keeps the focus. */
    const redraw = selector => { gallery(selected().days); const again = box.querySelector(selector); if (again) again.focus({preventScroll: true}); };
    get("media-kind").addEventListener("click", event => {
      const button = event.target.closest("button");
      if (!button) return;
      Object.assign(state.media, {kind: button.dataset.kind || null, subject: null});
      state.allSubjects = false;
      redraw(`#media-kind [data-kind="${CSS.escape(button.dataset.kind)}"]`);
    });
    get("media-type").addEventListener("click", event => {
      const button = event.target.closest("button");
      if (!button) return;
      state.media.type = button.dataset.type || null;
      redraw(`#media-type [data-type="${CSS.escape(button.dataset.type)}"]`);
    });
    const faces = get("media-subject");
    if (faces) faces.addEventListener("click", event => {
      const button = event.target.closest("button");
      if (!button) return;
      if (button.id === "subject-more") { state.allSubjects = !state.allSubjects; redraw("#subject-more"); return; }
      state.media.subject = button.dataset.subject || null;
      redraw(`#media-subject [data-subject="${CSS.escape(button.dataset.subject)}"]`);
    });
    const more = get("media-more");
    if (more) more.addEventListener("click", () => { state.allMedia = !state.allMedia; redraw("#media-more"); });
  }

  /* ---------- hosts ---------- */

  function hosts(days) {
    const lines = activity.say;
    /* Busy or quiet against the same weekday and hour across every record. */
    const feeling = mood(days, sliceDays(activity.days, {weekday: state.filter.weekday, hour: state.filter.hour}));
    /* A chapter may pick its own line (data-mood, as Time at the table does by sitting length). */
    for (const line of document.querySelectorAll("[data-say]")) line.textContent = lines[line.dataset.say][line.dataset.mood] || lines[line.dataset.say][feeling];
    /* Lau speaks to whichever area leads what got used, when one clearly does. */
    const lead = leadArea(areaTotals(days, activity.actionAreas));
    if (lead && activity.sayLead && activity.sayLead[lead]) document.querySelector("[data-say='used']").textContent = activity.sayLead[lead];
    /* Mrs. Marlowe answers a choice on the clock by its time of day, or a whole weekday by the weekend. */
    const band = typeof HarborClock !== "undefined" && HarborClock && HarborClock.band(state.filter);
    if (band && activity.clockSay && activity.clockSay[band]) document.querySelector("[data-say='clock']").textContent = activity.clockSay[band];
  }

  function render() {
    const {days, before} = selected();
    closeDrills();
    filterBar();
    health(days, before);
    timeline(timelineDays());
    harborClock(datedDays());
    voyages();
    used(days, before);
    catches(days);
    sittings(days);
    voices(days);
    gallery(days);
    hosts(days);
  }

  get("range").addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    state.range = button.dataset.range;
    setPressed(get("range"), button);
    setFilter({from: null, to: null});
  });
  get("metric").addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    state.measure = button.dataset.metric;
    setPressed(get("metric"), button);
    timeline(timelineDays());
  });
  get("tide-view").addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    HarborTide.setView(button.dataset.view);
    setPressed(get("tide-view"), button);
    timeline(timelineDays());
  });

  const CLEARED = {from: null, to: null, weekday: null, hour: null, area: null};
  get("filter-chips").addEventListener("click", event => {
    const chip = event.target.closest("[data-chip]");
    if (!chip) return;
    const at = [...get("filter-chips").children].indexOf(chip);
    setFilter({dates: {from: null, to: null}, weekday: {weekday: null}, hour: {hour: null}, area: {area: null}}[chip.dataset.chip], () => {
      const left = get("filter-chips").children;
      return left[Math.min(at, left.length - 1)] || null;
    });
  });
  get("filter-clear").addEventListener("click", () => setFilter(CLEARED));
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.defaultPrevented || !activity || !filterChips(state.filter).length) return;
    const field = event.target.closest && event.target.closest("input, textarea, select, [contenteditable]:not([contenteditable='false'])");
    if (field) return;
    setFilter(CLEARED);
  });

  const film = get("film");
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  const syncFilm = () => { film.autoplay = !still.matches; if (still.matches) film.pause(); };
  syncFilm();
  still.addEventListener("change", syncFilm);

  const chapters = [...document.querySelectorAll(".chapter")];
  const watcher = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.intersectionRatio >= .15) entry.target.classList.add("in-view");
      else if (!entry.isIntersecting) entry.target.classList.remove("in-view", "settled");
    }
  }, {threshold: [0, .15]});
  chapters.forEach(chapter => watcher.observe(chapter));

  /* How far each chapter has come up the screen, 0 (just entering at the bottom) to 1 (its figures in place),
     read once per frame while scrolling. The stylesheet turns it into the glide. */
  let gliding = false;
  function glide() {
    gliding = false;
    const tall = window.innerHeight;
    for (const chapter of chapters) {
      const top = chapter.getBoundingClientRect().top;
      chapter.style.setProperty("--glide", Math.min(1, Math.max(0, (tall - top) / (tall * .75))).toFixed(3));
    }
  }
  const askGlide = () => { if (!gliding) { gliding = true; requestAnimationFrame(glide); } };
  window.addEventListener("scroll", askGlide, {passive: true});
  window.addEventListener("resize", askGlide);
  window.addEventListener("harbor-activity", askGlide);

  async function report() {
    const answer = await fetch("/api/harbor-activity" + (state.family ? "?family=1" : ""), {cache: "no-store"});
    if (!answer.ok) throw new Error(`Harbor Activity feed answered ${answer.status}`);
    return answer.json();
  }

  const COMPANY = {
    backstage: {title: "Places, please", line: "The company in the wings, waiting on the next captain.",
      alt: "Six of the cast in costume in the wings of a gaslit playhouse, waiting for the curtain to rise"},
    dock: {title: "All hands", line: "The crew on the quay, ready to cast off with the next captain.",
      alt: "Six of the cast on a busy wharf at sunrise with sailors loading the ship behind them"},
    lunch: {title: "Between takes", line: "Lunch on the dock while the next captain finds a seat.",
      alt: "Six of the cast eating lunch together at a trestle table on the quay, chatting"},
  };

  /* Each chapter's host as the cast and the Media Library have her today. The fixed picture in the page stays
     when the library has none for her, or when /api/info cannot be read. */
  async function cast() {
    try {
      const answer = await fetch("/api/info" + (state.family ? "?family=1" : ""));
      if (!answer.ok) throw new Error(`/api/info answered ${answer.status}`);
      const info = await answer.json();
      Media.setup(info.media);
      HarborTide.castReady();
      timeline(timelineDays());
      window.dispatchEvent(new Event("harbor-cast"));
      /* Céleste's masthead loop. The page's own clip is the clean one; an NSFW screen takes her NSFW
         stats-masthead clip from the Media Library, or her NSFW idle clip until one is made. */
      const film = get("film"), host = activity.hosts.health;
      const clips = tag => Media.tagged("persona", host, tag).filter(item => item.t === "video" && item.nsfw);
      const reel = Media.family() ? null : [...clips("stats-masthead"), ...clips("mood-idle")][0];
      const [src, poster] = reel ? [reel.u, reel.po || ""] : [film.dataset.src, film.dataset.poster];
      if (film.getAttribute("src") !== src) {
        film.poster = poster;
        film.src = src;
      }
      /* A table set to Family Friendly sends clean pictures whatever this page asks for. */
      const forced = Media.family() && !state.family;
      const bare = get("rating").querySelector("[data-family='0']");
      bare.disabled = forced;
      bare.title = forced ? "The table is set to Family Friendly" : "";
      setPressed(get("rating"), get("rating").querySelector(`[data-family='${state.family || forced ? 1 : 0}']`));
      const people = (info.data && info.data.characters) || {};
      for (const figure of document.querySelectorAll("[data-host], [data-host-name]")) {
        const who = activity.hosts[figure.dataset.host || figure.dataset.hostName], person = people[who];
        if (person && person.name) {
          figure.querySelector("figcaption strong").textContent = person.name;
          if (person.title) figure.querySelector("figcaption span").textContent = person.title.split(" & ")[0];
        }
        if (!figure.dataset.host) continue;
        /* Her backstage picture or clip when she has one; else a clip, else one of her stills (Media.pickFace).
           "Images only" screens get stills. */
        const backstage = backstagePick(Media.items("persona", [who], "", true, "backstage"), !Media.family(), state.backstage[who]);
        if (backstage) state.backstage[who] = backstage.key;
        const face = backstage ? backstage.item : Media.pickFace(Media.items("persona", [who], "", true), who);
        if (face) figure.querySelector("img, video").outerHTML = Media.faceMarkup(face, "");
      }
      /* The closing company picture (Media Library, Scenes > "Harbor Activity: ..."; group_shot.STATS): one version
         at random among those with pictures, then a random still or clip of it in the shape that suits the screen. */
      const upright = window.matchMedia("(max-aspect-ratio: 4/5)").matches;
      const versions = Object.keys(COMPANY).map(key => {
        const wide = Media.items("scene", ["stats_" + key], "", true), tall = Media.items("scene", [`stats_${key}_tall`], "", true);
        const mine = upright ? tall : wide;
        return {key, pool: mine.length ? mine : wide.concat(tall)};
      }).filter(version => version.pool.length);
      const version = versions[Math.floor(Math.random() * versions.length)];
      const company = version && Media.pickFace(version.pool, "", {profile: true});
      const curtain = get("curtain");
      curtain.hidden = !company;
      if (company) {
        const words = COMPANY[version.key];
        get("curtain-title").textContent = words.title;
        curtain.querySelector("figcaption p").textContent = words.line;
        curtain.querySelector("figure").setAttribute("aria-label", words.alt);
        curtain.querySelector("#curtain-art")?.remove();
        curtain.querySelector("figure").insertAdjacentHTML("afterbegin", Media.faceMarkup(company, "", 'id="curtain-art"'));
      }
    } catch (error) {
      console.error("Harbor Activity: the cast and their pictures could not be read, so the page's own stay.", error);
    }
  }

  async function load() {
    get("retry").hidden = true;
    get("status").textContent = "Reading the harbor journals…";
    try {
      const result = await report();
      if (!result.ok || !Array.isArray(result.days) || !Array.isArray(result.voyages) || !result.media || !result.mediaAll) throw new Error("Harbor Activity returned an invalid report");
      activity = result;
      if (!activity.days.length) {
        get("status").textContent = activity.privateGame
          ? "The voyage in progress appears here when it closes. Nothing earlier is on record."
          : "No play or dialogue has been recorded yet.";
        return;
      }
      get("journal-note").textContent = `${plural(activity.journalCount, "game journal")} kept, ${number.format(activity.games)} with play in them. Dates follow the server’s clock.`;
      /* Dates picked before a reload are let go once the range has moved past them (the page left open past midnight). */
      const range = periods(activity.days, state.range).days, {from, to} = state.filter;
      const inRange = date => date === null || (range.length > 0 && date >= range[0].date && date <= range[range.length - 1].date);
      if (!inRange(from) || !inRange(to)) Object.assign(state.filter, {from: null, to: null});
      render();
      get("loading").hidden = true;
      for (const part of document.querySelectorAll("[data-ready]")) part.hidden = false;
      cast();
      window.dispatchEvent(new CustomEvent("harbor-activity", {detail: activity}));
    } catch (error) {
      console.error("Harbor Activity:", error);
      get("status").textContent = "Harbor Activity couldn’t load the journal totals.";
      get("retry").hidden = false;
    }
  }

  get("retry").addEventListener("click", load);
  /* Clean or NSFW is this screen's Family Friendly setting from Captain's Options (seatrader_family), so the switch
     saves it for every page on this screen and follows it when Options changes it in another tab. The table-wide
     setting in Admin is not changed from here. */
  function showFamily(family) {
    if (family === state.family) return;
    state.family = family;
    setPressed(get("rating"), get("rating").querySelector(`[data-family='${family ? 1 : 0}']`));
    load();
  }
  setPressed(get("rating"), get("rating").querySelector(`[data-family='${state.family ? 1 : 0}']`));
  get("rating").addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button || button.disabled) return;
    const family = button.dataset.family === "1";
    try { if (family) localStorage.setItem("seatrader_family", "1"); else localStorage.removeItem("seatrader_family"); }
    catch (error) { /* private mode: this visit only */ }
    showFamily(family);
  });
  window.addEventListener("storage", event => {
    if (event.key === "seatrader_family" || event.key === null) showFamily(event.newValue === "1");
  });
  load();
})();
