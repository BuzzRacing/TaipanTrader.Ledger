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

if (typeof module !== "undefined") module.exports = {compare, median, medianSitting, mood, areaTotals, voyageLanes};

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

  const state = {range: "7", measure: "t", area: null, allVoyages: false, allCast: false, allMedia: false, family: false};
  /* The mock-up reads pictures straight from web/; the game serves them from its own root. */
  const mediaRoot = "../../web";
  let activity;

  function duration(seconds) {
    seconds = Math.round(seconds);
    if (seconds > 0 && seconds < 60) return `${seconds}s`;
    const mins = Math.round(seconds / 60), hours = Math.floor(mins / 60);
    return hours ? `${hours}h ${mins % 60}m` : `${mins}m`;
  }

  function selected() {
    const all = activity.days;
    if (state.range === "all") return {days: all, before: null};
    const span = Number(state.range);
    return {days: all.slice(-span), before: all.slice(-2 * span, -span)};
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
    const figures = [
      ["Active play", sum(days, "t"), before && sum(before, "t"), duration],
      ["Sittings", sum(days, "s"), before && sum(before, "s"), number.format],
      ["Actions", sum(days, "a"), before && sum(before, "a"), number.format],
      ["Median sitting", medianSitting(days), before && medianSitting(before), duration],
    ];
    get("figures").innerHTML = figures.map(([name, now, was, show]) => {
      const change = before ? compare(now, was) : null;
      return `<div class="figure"><dt>${name}</dt><dd>${show(now)}</dd>
        ${change ? `<p class="change ${change.tone}">${change.text}</p>` : ""}</div>`;
    }).join("");
    const start = days[0].date, end = days[days.length - 1].date;
    const year = date => yearOf.format(dateOf(date));
    get("range-label").textContent = start === end ? `${dayLabel(end)}, ${year(end)}`
      : `${dayLabel(start)}${year(start) === year(end) ? "" : `, ${year(start)}`} – ${dayLabel(end)}, ${year(end)}`;
    get("range-note").textContent = before
      ? `Compared with the ${before.length} days before${activity.privateGame ? " · the voyage in progress appears once it closes" : ""}`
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
    const ticks = [1, .5, 0].map(part => state.measure === "t" ? duration(top * part) : number.format(Math.round(top * part)));
    const dates = days.map(day => day.date);
    const spans = voyageLanes(activity.voyages, dates);
    const lanes = spans.reduce((most, span) => Math.max(most, span.lane + 1), 0);
    const labels = [...new Set([0, Math.floor((days.length - 1) / 2), days.length - 1])];
    get("timeline").innerHTML = `<div class="plot">
        <div class="plot-axis" aria-hidden="true">${ticks.map(tick => `<span>${tick}</span>`).join("")}</div>
        <div class="plot-bars" role="group" aria-label="Days. Use the left and right arrow keys.">${days.map((day, index) =>
          `<button type="button" tabindex="-1" aria-label="${dayLabel(day.date)}, ${measured(values[index])}"><i style="--height:${values[index] / top * 100}%;--delay:${index * 22}ms"></i></button>`).join("")}</div>
        <div class="plot-spans" aria-hidden="true" style="--lanes:${lanes}">${spans.map(span =>
          `<i class="${span.finished ? "" : "stopped"}" style="--from:${span.from / days.length * 100}%;--to:${(days.length - 1 - span.to) / days.length * 100}%;--lane:${span.lane}"></i>`).join("")}</div>
        <div class="plot-dates" aria-hidden="true">${labels.map(index => `<span>${dayLabel(days[index].date)}</span>`).join("")}</div>
      </div>
      <p class="chart-note">${spans.length ? `Each line under the bars is one voyage, ${plural(spans.length, "voyage")} in these dates.` : "No voyage ran in these dates."}</p>`;
    const buttons = [...get("timeline").querySelectorAll(".plot-bars button")];
    pick(buttons, index => {
      get("daily-readout").innerHTML = `<strong>${measured(values[index])}</strong><span>on ${dayLabel(days[index].date)}</span>`;
    }, {ArrowLeft: -1, ArrowRight: 1}, buttons.length, values.indexOf(Math.max(...values)));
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
    pick(buttons, index => {
      get("heat-readout").innerHTML = peak
        ? `<strong>${plural(values[index], "action")}</strong><span>${cellName(index)}</span>`
        : "<span>No play in these dates</span>";
    }, {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -24, ArrowDown: 24}, 24, values.indexOf(peak));
  }

  /* ---------- voyages ---------- */

  function voyages(days) {
    const first = days[0].date, last = days[days.length - 1].date;
    const rows = activity.voyages.filter(voyage => voyage.end >= first && voyage.start <= last);
    const done = rows.filter(voyage => voyage.finished).length;
    const pace = voyage => voyage.months ? voyage.active / 60 / voyage.months : 0;
    const longest = Math.max(1, ...rows.map(voyage => voyage.months));
    const trials = activity.trials ? `<p class="chart-note">${plural(activity.trials, "brief trial")} not listed: under 20 actions or 5 minutes of play.</p>` : "";
    if (!rows.length) {
      get("voyage-body").innerHTML = `<p class="empty">No voyage ran in these dates.</p>${trials}`;
      return;
    }
    const stopped = rows.filter(voyage => !voyage.finished);
    const shown = state.allVoyages ? rows : rows.slice(0, 6);
    get("voyage-body").innerHTML = `<dl class="trio">
        <div><dt>Reached their result</dt><dd>${done} of ${rows.length}</dd></div>
        <div><dt>Typical pace</dt><dd>${median(rows.filter(voyage => voyage.months).map(pace)).toFixed(1)} <small>min a game month</small></dd></div>
        <div><dt>Stopped early</dt><dd class="${stopped.length ? "down" : ""}">${stopped.length}${stopped.length ? ` <small>at month ${stopped.map(voyage => voyage.months).sort((x, y) => x - y).join(", ")}</small>` : ""}</dd></div>
      </dl>
      <div class="table-wrap"><table>
        <thead><tr><th scope="col">Sailed</th><th scope="col">Played</th><th scope="col">Game months</th><th scope="col">Pace</th><th scope="col">Captains</th><th scope="col">Ended</th></tr></thead>
        <tbody>${shown.map(voyage => `<tr>
          <th scope="row">${voyage.start === voyage.end ? dayLabel(voyage.start) : `${dayLabel(voyage.start)} – ${dayLabel(voyage.end)}`}</th>
          <td>${duration(voyage.active)}</td>
          <td><span class="months"><i class="${voyage.finished ? "" : "stopped"}" style="--length:${voyage.months / longest * 100}%"></i>${voyage.months}</span></td>
          <td>${voyage.months ? `${pace(voyage).toFixed(1)} min` : "—"}</td>
          <td>${voyage.seats}</td>
          <td class="${voyage.finished ? "up" : "down"}">${voyage.finished ? "Reached its result" : "Stopped early"}</td>
        </tr>`).join("")}</tbody>
      </table></div>
      ${rows.length > 6 ? `<button type="button" class="more" id="voyage-more">${state.allVoyages ? "Show fewer" : `Show all ${rows.length} voyages`}</button>` : ""}
      ${trials}`;
    const more = get("voyage-more");
    if (more) more.addEventListener("click", () => { state.allVoyages = !state.allVoyages; voyages(selected().days); });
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
    const library = activity.media || {}, seen = {};
    for (const day of days) for (const [id, count] of Object.entries(day.mv || {})) if (library[id]) seen[id] = (seen[id] || 0) + count;
    const ranked = Object.entries(seen).map(([id, count]) => ({...library[id], count})).sort((a, b) => b.count - a.count);
    const pictures = ranked.filter(item => item.t !== "video"), clips = ranked.filter(item => item.t === "video");
    const total = list => list.reduce((all, item) => all + item.count, 0);
    get("gallery-dek").textContent = activity.mediaSample ? "Sample counts. The game does not record which pictures and clips it shows yet."
      : !ranked.length ? "No pictures or clips were recorded for these dates" : "How often each picture and clip was put on a screen";
    const title = text => text.charAt(0).toUpperCase() + text.slice(1).replace(/[-_]/g, " ");
    const list = (items, word) => items.length ? `<ol class="views">${items.slice(0, state.allMedia ? 12 : 5).map(item => `<li>
        <img src="${escape(mediaRoot + item.u)}" alt="" loading="lazy">
        <span><strong>${escape(title(item.title))}</strong><small>${escape(title(item.kind))}${item.title.toLowerCase() === item.subject.toLowerCase() ? "" : ` · ${escape(title(item.subject))}`}</small></span>
        <b>${number.format(item.count)}</b></li>`).join("")}</ol>` : `<p class="empty">No ${word} shown in these dates.</p>`;
    get("gallery-body").innerHTML = `<dl class="trio">
        <div><dt>Pictures shown</dt><dd>${number.format(total(pictures))}</dd></div>
        <div><dt>Clips played</dt><dd>${number.format(total(clips))}</dd></div>
        <div><dt>Different items</dt><dd>${number.format(ranked.length)}</dd></div>
      </dl>
      <div class="views-pair">
        <section><h3>Pictures</h3>${list(pictures, "pictures")}</section>
        <section><h3>Clips</h3>${list(clips, "clips")}</section>
      </div>
      ${Math.max(pictures.length, clips.length) > 5 ? `<button type="button" class="more" id="media-more">${state.allMedia ? "Show the top five" : "Show the top twelve"}</button>` : ""}`;
    const more = get("media-more");
    if (more) more.addEventListener("click", () => { state.allMedia = !state.allMedia; gallery(selected().days); });
  }

  /* ---------- hosts ---------- */

  function hosts(days) {
    const lines = state.family && activity.sayFamily ? activity.sayFamily : activity.say;
    const feeling = mood(days, activity.days);
    for (const line of document.querySelectorAll("[data-say]")) line.textContent = lines[line.dataset.say][feeling];
  }

  function render() {
    const {days, before} = selected();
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
  const familySwitch = get("family");
  if (familySwitch) familySwitch.addEventListener("click", () => {
    state.family = !state.family;
    familySwitch.setAttribute("aria-pressed", String(state.family));
    hosts(selected().days);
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

  /* The mock-up reads a frozen answer; the game's page asks /api/harbor-activity here. */
  async function report() {
    if (!window.HARBOR_SNAPSHOT) throw new Error("Harbor Activity has no snapshot to show");
    return window.HARBOR_SNAPSHOT;
  }

  async function load() {
    get("retry").hidden = true;
    get("status").textContent = "Reading the harbor journals…";
    try {
      const result = await report();
      if (!result.ok || !Array.isArray(result.days) || !Array.isArray(result.voyages)) throw new Error("Harbor Activity returned an invalid report");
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
      window.dispatchEvent(new CustomEvent("harbor-activity", {detail: activity}));
    } catch (error) {
      console.error("Harbor Activity:", error);
      get("status").textContent = "Harbor Activity couldn’t load the journal totals.";
      get("retry").hidden = false;
    }
  }

  get("retry").addEventListener("click", load);
  load();
})();
