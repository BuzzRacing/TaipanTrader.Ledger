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

/* Where each voyage sits under the daily bars: first and last day shown, and a row that keeps overlaps apart. */
function voyageLanes(voyages, dates) {
  const first = dates[0], last = dates[dates.length - 1], ends = [];
  return [...voyages].filter(voyage => voyage.end >= first && voyage.start <= last)
    .sort((a, b) => a.start < b.start ? -1 : a.start > b.start ? 1 : 0)
    .map(voyage => {
      const from = Math.max(0, dates.indexOf(voyage.start));
      const to = voyage.end > last ? dates.length - 1 : dates.indexOf(voyage.end);
      let lane = ends.findIndex(end => end < from);
      if (lane < 0) lane = ends.length;
      ends[lane] = to;
      return {from, to, lane, finished: voyage.finished};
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
   at the table during that hour, a sitting that runs past midnight counting on the next day's weekday. */
function sittingsAt(days, weekday, hour) {
  const all = days.flatMap(day => (day.ss || []).map(sitting => ({...sitting, date: day.date})))
    .sort((a, b) => a.date < b.date ? -1 : a.date > b.date ? 1 : a.b - b.b);
  if (weekday === undefined) return all;
  return all.filter(sitting => {
    const first = Math.floor(sitting.b / 3600), last = Math.floor((sitting.b + sitting.l) / 3600);
    for (let at = first; at <= last; at++) {
      if (at % 24 === hour && (weekdayOf(sitting.date) + Math.floor(at / 24)) % 7 === weekday) return true;
    }
    return false;
  });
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

if (typeof module !== "undefined") module.exports = {toneOf, compare, median, medianSitting, mood, areaTotals, voyageLanes, periods, campaigns, curveAt, rise, weekdayOf, sittingsAt, backstagePick};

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

  const state = {range: "7", measure: "t", area: null, years: null, line: "w", allVoyages: false, allFigures: false, allCast: false, allMedia: false, family: false, backstage: {}};
  try { state.family = localStorage.getItem("seatrader_family") === "1"; } catch (error) { /* private mode */ }
  let activity;

  function duration(seconds) {
    seconds = Math.round(seconds);
    if (seconds > 0 && seconds < 60) return `${seconds}s`;
    const mins = Math.round(seconds / 60), hours = Math.floor(mins / 60);
    return hours ? `${hours}h ${mins % 60}m` : `${mins}m`;
  }

  function selected() {
    return periods(activity.days, state.range);
  }

  function setPressed(group, active) {
    for (const button of group.querySelectorAll("button")) button.setAttribute("aria-pressed", String(button === active));
  }

  function bars(rows, {empty, tone = ""}) {
    if (!rows.length) return `<p class="empty">${empty}</p>`;
    const peak = Math.max(1, ...rows.map(row => row.count));
    return `<div class="bars ${tone}">${rows.map((row, index) => {
      const inner = `<span class="bar-name">${escape(row.name)}</span>
        <span class="bar-track" aria-hidden="true"><span class="bar-fill" style="--length:${row.count / peak * 100}%;--delay:${index * 60}ms"></span></span>
        <b>${number.format(row.count)}</b><small>${row.note || ""}</small>`;
      return row.open
        ? `<button type="button" class="bar-row${row.count ? "" : " unused"}" data-open="${escape(row.open)}">${inner}</button>`
        : `<div class="bar-row${row.count ? "" : " unused"}">${inner}</div>`;
    }).join("")}</div>`;
  }

  /* ---------- health check ---------- */

  function health(days, before) {
    const sittings = sum(days, "s"), lengths = days.flatMap(day => day.sl);
    const played = days.filter(day => day.s).length;
    const figures = [
      ["Active play", sum(days, "t"), before && sum(before, "t"), duration, days.map(day => day.t),
        `played on <b>${played} of ${days.length}</b> day${days.length === 1 ? "" : "s"}`],
      ["Sittings", sittings, before && sum(before, "s"), number.format, days.map(day => day.s),
        `<b>${(sittings / days.length).toFixed(1)}</b> a day on average`],
      ["Actions", sum(days, "a"), before && sum(before, "a"), number.format, days.map(day => day.a),
        sittings ? `<b>${number.format(Math.round(sum(days, "a") / sittings))}</b> per sitting` : "no sittings"],
      ["Median sitting", medianSitting(days), before && medianSitting(before), duration, days.map(day => median(day.sl)),
        lengths.length ? `longest <b>${duration(Math.max(...lengths))}</b>` : "no sittings"],
    ];
    get("figures").innerHTML = figures.map(([name, now, was, show, daily, detail]) => {
      const change = before ? compare(now, was) : null;
      const peak = Math.max(...daily);
      const spark = daily.map(value => `<i${value ? "" : ' class="zero"'} style="--h:${peak ? value / peak * 100 : 0}%"></i>`).join("");
      return `<div class="figure"><dt>${name}</dt>
        <dd class="figure-main"><span class="figure-value">${show(now)}</span><span class="spark" aria-hidden="true">${spark}</span></dd>
        <dd class="figure-foot"><span>${detail}</span>${change ? `<span class="change ${change.tone}">${change.text}</span>` : ""}</dd></div>`;
    }).join("");
    const start = days[0].date, end = days[days.length - 1].date;
    const year = date => yearOf.format(dateOf(date));
    get("range-label").textContent = start === end ? `${dayLabel(end)}, ${year(end)}`
      : `${dayLabel(start)}${year(start) === year(end) ? "" : `, ${year(start)}`} – ${dayLabel(end)}, ${year(end)}`;
    get("range-note").textContent = before
      ? `Compared with the ${before.length} days before${activity.privateGame ? " · the voyage in progress appears once it closes" : ""}`
      : state.range !== "all" ? `Not enough earlier days on record to compare with${activity.privateGame ? " · the voyage in progress appears once it closes" : ""}`
      : `Every record kept${activity.privateGame ? " · the voyage in progress appears once it closes" : ""}`;
  }

  /* ---------- activity over time ---------- */

  function ceiling(peak) {
    if (state.measure === "t") return Math.max(3600, Math.ceil(peak / 3600) * 3600);
    if (state.measure === "s") return Math.max(4, Math.ceil(peak / 4) * 4);
    const step = peak < 20 ? 4 : peak < 100 ? 20 : peak < 1000 ? 100 : 500;
    return Math.max(step, Math.ceil(peak / step) * step);
  }

  function measured(value) {
    if (state.measure === "t") return `${duration(value)} of play`;
    return plural(value, state.measure === "a" ? "action" : "sitting");
  }

  function timeline(days) {
    const values = days.map(day => day[state.measure]);
    const top = ceiling(Math.max(...values));
    const ticks = [1, .75, .5, .25, 0].map(part => state.measure === "t" ? duration(top * part) : number.format(Math.round(top * part)));
    const dates = days.map(day => day.date);
    const spans = voyageLanes(activity.voyages, dates);
    const lanes = spans.reduce((most, span) => Math.max(most, span.lane + 1), 0);
    const labels = [...new Set([0, Math.floor((days.length - 1) / 2), days.length - 1])];
    /* A day's point sits over the middle of its column, so the voyage lines underneath line up with it. */
    const across = index => ((index + .5) / days.length * 100).toFixed(2);
    const line = values.map((value, index) => `${across(index)},${(100 - value / top * 100).toFixed(2)}`).join(" ");
    get("timeline").innerHTML = `<div class="plot">
        <div class="plot-axis" aria-hidden="true">${ticks.map(tick => `<span>${tick}</span>`).join("")}</div>
        <div class="plot-field" role="group" aria-label="Days. Use the left and right arrow keys.">
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            <polygon class="plot-area" points="${across(0)},100 ${line} ${across(days.length - 1)},100"/>
            <polyline class="plot-line" points="${line}" vector-effect="non-scaling-stroke"/>
          </svg>
          <span class="plot-mark" aria-hidden="true"></span>
          ${days.map((day, index) => `<button type="button" tabindex="-1" aria-label="${dayLabel(day.date)}, ${measured(values[index])}"></button>`).join("")}</div>
        <div class="plot-spans" aria-hidden="true" style="--lanes:${lanes}">${spans.map(span =>
          `<i class="${span.finished ? "" : "stopped"}" style="--from:${span.from / days.length * 100}%;--to:${(days.length - 1 - span.to) / days.length * 100}%;--lane:${span.lane}"></i>`).join("")}</div>
        <div class="plot-dates" aria-hidden="true">${labels.map(index => `<span>${dayLabel(days[index].date)}</span>`).join("")}</div>
      </div>
      <p class="chart-note">${spans.length ? `Each bar under the chart is one voyage, ${plural(spans.length, "voyage")} in these dates.` : "No voyage ran in these dates."}</p>`;
    const field = get("timeline").querySelector(".plot-field");
    const buttons = [...field.querySelectorAll("button")];
    pick(buttons, index => {
      field.style.setProperty("--x", `${across(index)}%`);
      field.style.setProperty("--y", `${values[index] / top * 100}%`);
      get("daily-readout").innerHTML = `<strong>${measured(values[index])}</strong><span>on ${dayLabel(days[index].date)}</span>`;
    }, {ArrowLeft: -1, ArrowRight: 1}, buttons.length, values.indexOf(Math.max(...values)));
    buttons.forEach((button, index) => button.addEventListener("click", () => {
      const date = days[index].date;
      drill({chart: [get("daily-tools"), get("timeline"), get("daily-hint")], target: get("daily-drill"), back: "Back to the chart",
        title: `${weekdays[weekdayOf(date)]}, ${dayLabel(date)}`, list: sittingsAt([days[index]]),
        note: "A sitting ends after five idle minutes. It is filed under the day it began."});
    }));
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

  /* chart: the card's chart parts to hide while open; target: where the list goes; back: what reopens the chart. */
  function drill({chart, target, title, note, list, back, dated = false}) {
    for (const part of chart) part.hidden = true;
    const played = list.reduce((total, sitting) => total + sitting.l, 0);
    const moves = list.reduce((total, sitting) => total + sitting.a, 0);
    const showDate = dated || list.some(sitting => sitting.date !== list[0].date);
    target.hidden = false;
    target.innerHTML = `<div class="detail-head"><button type="button" class="back">${back}</button>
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
    const button = target.querySelector(".back");
    button.addEventListener("click", () => {
      target.hidden = true;
      target.innerHTML = "";
      for (const part of chart) part.hidden = false;
      const current = chart.map(part => part.querySelector("[aria-current]")).find(Boolean);
      if (current) current.focus();
    });
    button.focus();
  }

  function closeDrills() {
    for (const [id, parts] of [["daily-drill", ["daily-tools", "timeline", "daily-hint"]], ["clock-drill", ["heat-readout", "heatmap", "heat-legend", "clock-hint"]]]) {
      get(id).hidden = true;
      get(id).innerHTML = "";
      for (const part of parts) get(part).hidden = false;
    }
  }

  /* One of a set is current: hover, focus, tap or arrow keys choose it. */
  function pick(buttons, show, steps, columns, start) {
    let current;
    function select(index) {
      if (current !== undefined) { buttons[current].removeAttribute("aria-current"); buttons[current].tabIndex = -1; }
      current = index;
      buttons[index].setAttribute("aria-current", "true");
      buttons[index].tabIndex = 0;
      show(index);
    }
    buttons.forEach((button, index) => {
      button.addEventListener("pointerenter", event => { if (event.pointerType !== "touch") select(index); });
      button.addEventListener("focus", () => select(index));
      button.addEventListener("click", () => select(index));
      button.addEventListener("keydown", event => {
        const step = steps[event.key];
        if (!step) return;
        event.preventDefault();
        const next = index + step;
        const sameRow = Math.abs(step) !== 1 || Math.floor(index / columns) === Math.floor(next / columns);
        if (sameRow && buttons[next]) buttons[next].focus();
      });
    });
    if (buttons.length) select(Math.max(0, start));
  }

  /* ---------- harbor clock ---------- */

  function harborClock(days) {
    const hours = Array.from({length: 7}, () => Array(24).fill(0));
    for (const day of days) {
      const weekday = (dateOf(day.date).getUTCDay() + 6) % 7;
      day.h.forEach((count, hour) => { hours[weekday][hour] += count; });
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
    get("heatmap").innerHTML = [[2, "12 am"], [8, "6 am"], [14, "12 pm"], [20, "6 pm"]].map(([column, label]) =>
      `<span class="heat-hour" aria-hidden="true" style="grid-column:${column}/span 3">${label}</span>`).join("") +
      hours.map((row, weekday) => `<span class="heat-day" aria-hidden="true">${weekdays[weekday].slice(0, 3)}</span>` +
        row.map((count, hour) => `<button type="button" class="heat-cell" tabindex="-1" style="--heat:${paint(count)};--delay:${weekday * 30}ms" aria-label="${cellName(weekday * 24 + hour)}, ${plural(count, "action")}"></button>`).join("")).join("");
    const buttons = [...get("heatmap").querySelectorAll("button")];
    buttons.forEach((button, index) => button.addEventListener("click", () => {
      const weekday = Math.floor(index / 24), hour = index % 24;
      drill({chart: [get("heat-readout"), get("heatmap"), get("heat-legend"), get("clock-hint")], target: get("clock-drill"), back: "Back to the clock", dated: true,
        title: `${weekdays[weekday]}s, ${hourLabel(hour)}`, list: sittingsAt(days, weekday, hour),
        note: "Every sitting at the table during this hour, in the dates chosen above."});
    }));
    pick(buttons, index => {
      get("heat-readout").innerHTML = peak
        ? `<strong>${plural(values[index], "action")}</strong><span>${cellName(index)}</span>`
        : "<span>No play in these dates</span>";
    }, {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -24, ArrowDown: 24}, 24, values.indexOf(peak));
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
      if (voyage === latest || latest.worth === null || !voyage.worth || voyage.worth <= 0) return `<p class="vc-versus"></p>`;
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

  function voyages() {
    const groups = campaigns(activity.voyages);
    const trials = activity.trials ? `<p class="chart-note">${plural(activity.trials, "brief trial")} not listed: under 20 actions or 5 minutes of play.</p>` : "";
    if (!groups.length) {
      get("voyage-body").innerHTML = `<p class="empty">No voyage is on record yet.</p>${trials}`;
      return;
    }
    const group = groups.find(entry => entry.years === state.years) || [...groups].sort((a, b) => b.all.length - a.all.length)[0];
    state.years = group.years;
    const rows = group.all, lines = group.lines;
    const done = rows.filter(voyage => voyage.finished).length;
    const stopped = rows.filter(voyage => !voyage.finished);
    const everything = activity.voyages;
    get("voyage-body").innerHTML = `<div class="card-tools">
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
      ${voyageChart(group)}
      ${voyageCards(group)}
      <p class="chart-note">${lines.length === 1 ? `The only ${group.years}-year voyage on record.` : lines.length === rows.length ? `All ${lines.length} ${group.years}-year voyages on record.` : `${lines.length} of ${rows.length} ${group.years}-year voyages: the latest, the best and worst final net worth${done > 1 ? " among those finished" : ""}, and the ${plural(lines.filter(voyage => voyage.picks[0] === "typical").length, "voyage")} nearest the middle.`}
        Point at a voyage to pick out its line.
        A voyage with several captains follows its leading house. This chapter covers every record, whatever dates are chosen above.</p>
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
    get("voyage-years").addEventListener("click", event => {
      const button = event.target.closest("button");
      if (button) { state.years = Number(button.dataset.years); voyages(); }
    });
    get("voyage-line").addEventListener("click", event => {
      const button = event.target.closest("button");
      if (button) { state.line = button.dataset.line; voyages(); }
    });
    get("voyage-more").addEventListener("click", () => { state.allVoyages = !state.allVoyages; voyages(); });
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

  function used(days) {
    const areas = areaTotals(days, activity.actionAreas);
    const total = areas.reduce((all, area) => all + area.count, 0);
    const area = areas.find(entry => entry.name === state.area);
    const target = get("used-body");
    if (area) {
      const idle = area.actions.filter(action => !action.count).length;
      target.innerHTML = `<div class="detail-head"><button type="button" class="back" id="used-back">All areas</button>
          <p><strong>${escape(area.name)}</strong> ${plural(area.count, "action")}, ${percent(area.count, total)}% of all play${idle ? ` · <span class="down">${idle} never used</span>` : ""}</p></div>
        ${bars(area.actions.sort((a, b) => b.count - a.count).map(action => ({name: actionName(action.type), count: action.count,
          note: action.count ? `${percent(action.count, area.count)}%` : "never"})), {empty: "Nothing in this area was used in these dates."})}`;
      get("used-back").addEventListener("click", () => { state.area = null; used(selected().days); get("used-body").querySelector("button").focus(); });
      return;
    }
    target.innerHTML = total ? bars(areas.sort((a, b) => b.count - a.count).map(entry => ({name: entry.name, count: entry.count,
      note: `${percent(entry.count, total)}%`, open: entry.name})), {empty: ""}) + `<p class="chart-note">Choose an area to see each action in it.</p>`
      : `<p class="empty">No play in these dates.</p>`;
    for (const button of target.querySelectorAll("[data-open]")) {
      button.addEventListener("click", () => { state.area = button.dataset.open; used(selected().days); get("used-back").focus(); });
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
    get("catch-body").innerHTML = bars(Object.entries(counts).sort((a, b) => b[1] - a[1]).map(([type, count]) =>
      ({name: actionName(type), count, note: `${percent(count, total)}%`})), {empty: "No move was refused in these dates.", tone: "warn"});
  }

  /* ---------- time at the table ---------- */

  function sittings(days) {
    const bands = ["Under 5 min", "5 to 14 min", "15 to 29 min", "30 min or more"];
    const lengths = days.flatMap(day => day.sl);
    get("sitting-body").innerHTML = `<dl class="trio">
        <div><dt>Median sitting</dt><dd>${duration(median(lengths))}</dd></div>
        <div><dt>Longest sitting</dt><dd>${duration(Math.max(0, ...lengths))}</dd></div>
        <div><dt>Sittings</dt><dd>${number.format(lengths.length)}</dd></div>
      </dl>` + bars(bands.map((name, index) => ({name, count: days.reduce((total, day) => total + day.d[index], 0)}))
        .map(row => ({...row, note: `${percent(row.count, lengths.length)}%`})), {empty: ""});
  }

  /* ---------- voices ---------- */

  function voices(days) {
    const shown = sum(days, "shown"), heard = sum(days, "heard");
    const end = days[days.length - 1].date, start = days[0].date;
    get("voice-dek").textContent = !activity.voiceSince || end < activity.voiceSince ? "Dialogue records are unavailable for these dates"
      : start < activity.voiceSince ? `Dialogue records begin ${dayLabel(activity.voiceSince)}` : "Lines put in front of captains, and audio they started";
    const cast = {};
    for (const day of days) for (const [who, [lines, plays]] of Object.entries(day.sp)) {
      cast[who] = cast[who] || [0, 0];
      cast[who][0] += lines;
      cast[who][1] += plays;
    }
    const speakers = Object.entries(cast).filter(([who]) => who).sort((a, b) => b[1][0] - a[1][0]);
    const listed = state.allCast ? speakers : speakers.slice(0, 6);
    const silent = cast[""];
    get("voice-body").innerHTML = `<dl class="trio">
        <div><dt>Lines shown</dt><dd>${number.format(shown)}</dd></div>
        <div><dt>Audio starts</dt><dd>${number.format(heard)}</dd></div>
        <div><dt>Heard</dt><dd>${shown ? `${(heard / shown * 100).toFixed(1)}%` : "—"}</dd></div>
      </dl>
      ${speakers.length ? `<div class="table-wrap"><table>
        <thead><tr><th scope="col">Speaker</th><th scope="col">Lines shown</th><th scope="col">Audio starts</th><th scope="col">Heard</th></tr></thead>
        <tbody>${listed.map(([who, [lines, plays]]) => `<tr><th scope="row">${escape(activity.castNames[who] || who)}</th>
          <td>${number.format(lines)}</td><td>${number.format(plays)}</td><td>${lines ? `${percent(plays, lines)}%` : "—"}</td></tr>`).join("")}
          ${silent ? `<tr class="quiet-row"><th scope="row">Lines with no speaker</th><td>${number.format(silent[0])}</td><td>${number.format(silent[1])}</td><td>${silent[0] ? `${percent(silent[1], silent[0])}%` : "—"}</td></tr>` : ""}</tbody>
      </table></div>
      ${speakers.length > 6 ? `<button type="button" class="more" id="cast-more">${state.allCast ? "Show fewer" : `Show all ${speakers.length} speakers`}</button>` : ""}` : ""}`;
    const more = get("cast-more");
    if (more) more.addEventListener("click", () => { state.allCast = !state.allCast; voices(selected().days); });
  }

  /* ---------- most viewed pictures and clips ---------- */

  function gallery(days) {
    const library = activity.media, daily = activity.mediaDailySince;
    /* Counts by day began later than the totals did, so a range they do not cover yet shows the totals. */
    const covered = daily && days[0].date >= daily;
    const everything = state.range === "all" || !covered;
    let seen = {};
    if (everything) seen = activity.mediaAll;
    else for (const day of days) for (const [id, count] of Object.entries(day.mv)) if (library[id]) seen[id] = (seen[id] || 0) + count;
    const ranked = Object.entries(seen).filter(([id]) => library[id]).map(([id, count]) => ({...library[id], count})).sort((a, b) => b.count - a.count);
    const pictures = ranked.filter(item => item.t !== "video"), clips = ranked.filter(item => item.t === "video");
    const total = list => list.reduce((all, item) => all + item.count, 0);
    get("gallery-dek").textContent = !activity.mediaSince ? "No pictures or clips have been counted yet"
      : state.range === "all" ? `Every picture and clip sent to a screen since ${dayLabel(activity.mediaSince)}`
      : !covered ? `Totals since ${dayLabel(activity.mediaSince)}. Counts by day ${daily ? `began ${dayLabel(daily)}` : "begin with the next picture shown"}, so shorter ranges fill in from there.`
      : "How often each picture and clip was sent to a screen";
    const thumb = item => item.t === "video" && !item.po
      ? `<video src="${escape(item.u)}" muted playsinline preload="metadata" aria-hidden="true"></video>`
      : `<img src="${escape(item.po || item.u)}" alt="" loading="lazy">`;
    const title = text => text.charAt(0).toUpperCase() + text.slice(1).replace(/[-_]/g, " ");
    const list = (items, word, shape) => items.length ? `<ol class="views ${shape}">${items.slice(0, state.allMedia ? 12 : 5).map((item, rank) => `<li>
        <figure>${thumb(item)}<i>${rank + 1}</i><b>${number.format(item.count)}</b></figure>
        <strong>${escape(title(item.title || item.subject))}</strong><small>${escape(title(item.kind))}${!item.subject || !item.title || item.title.toLowerCase() === item.subject.toLowerCase() ? "" : ` · ${escape(title(item.subject))}`}</small></li>`).join("")}</ol>` : `<p class="empty">No ${word} shown in these dates.</p>`;
    get("gallery-body").innerHTML = `<dl class="trio">
        <div><dt>Pictures shown</dt><dd>${number.format(total(pictures))}</dd></div>
        <div><dt>Clips played</dt><dd>${number.format(total(clips))}</dd></div>
        <div><dt>Different items</dt><dd>${number.format(ranked.length)}</dd></div>
      </dl>
      <div class="views-pair">
        <section><h3>Pictures</h3>${list(pictures, "pictures", "portrait")}</section>
        <section><h3>Clips</h3>${list(clips, "clips", "square")}</section>
      </div>
      ${Math.max(pictures.length, clips.length) > 5 ? `<button type="button" class="more" id="media-more">${state.allMedia ? "Show the top five" : "Show the top twelve"}</button>` : ""}`;
    const more = get("media-more");
    if (more) more.addEventListener("click", () => { state.allMedia = !state.allMedia; gallery(selected().days); });
  }

  /* ---------- hosts ---------- */

  function hosts(days) {
    const lines = activity.say;
    const feeling = mood(days, activity.days);
    for (const line of document.querySelectorAll("[data-say]")) line.textContent = lines[line.dataset.say][feeling];
  }

  function render() {
    const {days, before} = selected();
    closeDrills();
    health(days, before);
    timeline(days);
    harborClock(days);
    voyages(days);
    used(days);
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
    state.area = null;
    setPressed(get("range"), button);
    render();
  });
  get("metric").addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    state.measure = button.dataset.metric;
    setPressed(get("metric"), button);
    timeline(selected().days);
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
      else if (!entry.isIntersecting) entry.target.classList.remove("in-view");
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
