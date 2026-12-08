"use strict";
/* Time at the table: the "sessions" chapter of /stats (web/harbor-activity.html). Its figures are worked out here
   from the sittings the feed already sends (harbor_activity.py: b seconds after local midnight, l length in seconds,
   a actions, m first and last game month, v voyage). web/harbor-activity.js hands over the days and its helpers. */

const TT_DAY = 24 * 3600, TT_WATCH = 4 * 3600, TT_GLASS = 3600;
const TT_BANDS = ["Under 5 min", "5 to 14 min", "15 to 29 min", "30 min or more"];
const ttShared = typeof module !== "undefined" ? require("./harbor-activity.js") : globalThis;

/* Every sitting in these days with its date, oldest first. */
function tableSittings(days) {
  return days.flatMap(day => (day.ss || []).map(sitting => ({...sitting, date: day.date})))
    .sort((a, b) => a.date < b.date ? -1 : a.date > b.date ? 1 : a.b - b.b);
}

/* Seconds on the server's calendar, so sittings on different days can be laid end to end. */
const ttStart = sitting => Date.parse(`${sitting.date}T00:00:00Z`) / 1000 + sitting.b;
const ttNextDate = date => new Date(Date.parse(`${date}T12:00:00Z`) + TT_DAY * 1000).toISOString().slice(0, 10);

/* How many sittings fall in each length band. */
function tableBands(sittings) {
  const counts = [0, 0, 0, 0];
  for (const sitting of sittings) counts[ttShared.lengthBand(sitting.l)] += 1;
  return counts;
}

/* What the lengths look like, for Tang's line: mostly quick visits, mostly long ones, or a mix of both. */
function tableShape(counts) {
  const total = counts.reduce((all, count) => all + count, 0);
  if (!total) return "none";
  if (counts[0] / total >= .5) return "quick";
  if ((counts[2] + counts[3]) / total >= .5) return "long";
  return "steady";
}

/* The longest sitting; of equal ones, the busier. */
function tableRecord(sittings) {
  return sittings.reduce((best, sitting) => !best || sitting.l > best.l || (sitting.l === best.l && sitting.a > best.a) ? sitting : best, null);
}

/* Runs of calendar days with play among the dates shown (a day missing from the record breaks a run): the longest,
   and the one still running. Today is not over, so a run that reached yesterday still counts as running. */
function tableStreaks(days) {
  let run = 0, start = null, previous = null, best = {length: 0, from: null, to: null};
  const runs = new Map();
  for (const day of days) {
    if (previous === null || ttNextDate(previous) !== day.date) run = 0;
    previous = day.date;
    if (!day.s) { run = 0; continue; }
    if (!run) start = day.date;
    run += 1;
    runs.set(day.date, run);
    if (run > best.length) best = {length: run, from: start, to: day.date};
  }
  const last = days.length ? days[days.length - 1] : null;
  const current = !last ? 0 : last.s ? runs.get(last.date)
    : days.length > 1 && ttNextDate(days[days.length - 2].date) === last.date ? runs.get(days[days.length - 2].date) || 0 : 0;
  return {best, current};
}

/* Time away between the end of one sitting and the start of the next: the median, and the longest with its ends. */
function tableGaps(sittings) {
  const gaps = [];
  for (let index = 1; index < sittings.length; index++) {
    const left = sittings[index - 1], back = sittings[index];
    gaps.push({seconds: Math.max(0, ttStart(back) - ttStart(left) - left.l), left, back});
  }
  if (!gaps.length) return null;
  const longest = gaps.reduce((most, gap) => gap.seconds > most.seconds ? gap : most);
  return {median: ttShared.median(gaps.map(gap => gap.seconds)), longest, count: gaps.length};
}

/* Actions a minute. Sittings under a minute are left out: one quick click would read as a frenzy. */
const tablePaceOf = sitting => sitting.l >= 60 ? sitting.a / (sitting.l / 60) : null;

function tablePace(sittings) {
  const timed = sittings.filter(sitting => tablePaceOf(sitting) !== null);
  if (!timed.length) return null;
  const by = (a, b) => tablePaceOf(a) - tablePaceOf(b);
  const sorted = [...timed].sort(by);
  return {timed, slowest: sorted[0], fastest: sorted[sorted.length - 1], median: ttShared.median(timed.map(tablePaceOf))};
}

/* Game months sailed for each real hour at the table, from sittings that know their game months. Under ten
   minutes of such play says nothing. */
function tableVoyageSpeed(sittings) {
  const known = sittings.filter(sitting => Array.isArray(sitting.m));
  const seconds = known.reduce((total, sitting) => total + sitting.l, 0);
  const months = known.reduce((total, sitting) => total + Math.max(0, sitting.m[1] - sitting.m[0]), 0);
  return seconds >= 600 ? {months, perHour: months / (seconds / 3600)} : null;
}

/* Full ship's watches (four hours each) in this much time. */
const tableWatches = seconds => Math.floor(seconds / TT_WATCH);

/* Each day as 24 hours with its sittings laid on it, as fractions of the day. One that runs past midnight carries
   on into the next row when that row is the next calendar day. */
function tableStrip(days) {
  const rows = days.map(day => ({date: day.date, pieces: []}));
  const at = new Map(rows.map((row, index) => [row.date, index]));
  for (const sitting of tableSittings(days)) {
    const end = sitting.b + sitting.l;
    let row = at.get(sitting.date), date = sitting.date;
    for (let part = 0; part * TT_DAY <= end && row !== undefined && row < rows.length && rows[row].date === date; part++) {
      const from = Math.max(sitting.b, part * TT_DAY) - part * TT_DAY, to = Math.min(end, (part + 1) * TT_DAY) - part * TT_DAY;
      if (part === 0 || to > from) rows[row].pieces.push({sitting, from: from / TT_DAY, to: to / TT_DAY, carried: part > 0});
      row += 1;
      date = ttNextDate(date);
    }
  }
  return rows;
}

if (typeof module !== "undefined") module.exports = {tableSittings, tableBands, tableShape, tableRecord, tableStreaks, tableGaps, tablePaceOf, tablePace, tableVoyageSpeed, tableWatches, tableStrip, TT_BANDS};

/* ---------- the chapter ---------- */

const TableTime = (() => {
  const local = {band: null, allDays: false, open: null};
  const STRIP_DAYS = 14;
  let listeners = new AbortController(), glasses = 0;

  /* An hourglass that holds one hour; the sand below is the share given (0 to 1). "mark" is a brass tick on the
     lower bulb, also 0 to 1. The glass stays the same shape, so sand height reads as the share. */
  function glass(share, {mark = null, size = "", label = ""} = {}) {
    const id = `tt-glass-${glasses += 1}`;
    const fill = Math.min(1, Math.max(0, share));
    const tick = mark === null ? "" : `<g class="tt-tick"><line x1="112" x2="124" y1="${(196 - Math.min(1, mark) * 86).toFixed(1)}" y2="${(196 - Math.min(1, mark) * 86).toFixed(1)}"/>
      <path d="M124 ${(192 - Math.min(1, mark) * 86).toFixed(1)} l6 4 l-6 4 z"/></g>`;
    return `<svg class="tt-glass ${size}" viewBox="0 0 140 220" style="--f:${fill.toFixed(3)}" ${label ? `role="img" aria-label="${label}"` : 'aria-hidden="true"'}>
      <defs>
        <clipPath id="${id}-top"><path d="M30 24 H110 V80 C110 96 76 102 74 110 H66 C64 102 30 96 30 80 Z"/></clipPath>
        <clipPath id="${id}-low"><path d="M66 110 C64 118 30 124 30 140 V196 H110 V140 C110 124 76 118 74 110 Z"/></clipPath>
      </defs>
      <rect class="tt-post" x="16" y="16" width="6" height="188" rx="2"/><rect class="tt-post" x="118" y="16" width="6" height="188" rx="2"/>
      <path class="tt-bulb" d="M36 24 H104 Q110 24 110 32 V80 C110 96 76 102 74 110 C76 118 110 124 110 140 V188 Q110 196 104 196 H36 Q30 196 30 188 V140 C30 124 64 118 66 110 C64 102 30 96 30 80 V32 Q30 24 36 24 Z"/>
      <g clip-path="url(#${id}-top)"><rect class="tt-sand tt-sand-top" x="30" y="24" width="80" height="86"/></g>
      <g clip-path="url(#${id}-low)"><rect class="tt-sand tt-sand-low" x="30" y="110" width="80" height="86"/></g>
      <line class="tt-stream" x1="70" x2="70" y1="108" y2="194"/>
      <path class="tt-shine" d="M38 34 V76"/><path class="tt-shine" d="M38 146 V186"/>
      <rect class="tt-cap" x="8" y="4" width="124" height="14" rx="4"/><rect class="tt-cap" x="8" y="202" width="124" height="14" rx="4"/>
      ${tick}
    </svg>`;
  }

  function render(ctx) {
    const {days, before, dated, escape, duration, plural, number, dayLabel, weekdays, compare, say} = ctx;
    const body = document.getElementById("sitting-body");
    const list = tableSittings(days), lengths = list.map(sitting => sitting.l);
    const counts = tableBands(list), shape = tableShape(counts);
    const host = document.querySelector('[data-say="sittings"]');
    if (shape === "none") delete host.dataset.mood; else host.dataset.mood = shape;
    if (!list.length) {
      local.band = null;
      body.innerHTML = `<p class="empty">No sitting began in these dates${ctx.clockFiltered ? " and hours" : ""}.</p>`;
      return;
    }
    const weekdayOf = date => (new Date(`${date}T12:00:00Z`).getUTCDay() + 6) % 7;
    const when = sitting => `${weekdays[weekdayOf(sitting.date)].slice(0, 3)}, ${dayLabel(sitting.date)}`;
    const length = seconds => seconds ? duration(seconds) : "one move";
    const span = (from, to) => from === to ? dayLabel(from) : `${dayLabel(from)} – ${dayLabel(to)}`;
    const away = seconds => seconds >= 2 * 86400 ? `${Math.round(seconds / 86400)} days` : duration(seconds);

    /* The three figures, each against the period before when there is one. */
    const earlier = before ? tableSittings(before) : null;
    const versus = (now, was) => {
      if (!earlier) return "";
      const change = compare(now, was);
      return `<small class="change ${change.tone}">${change.text}</small>`;
    };
    const median = ttShared.median(lengths), longest = Math.max(...lengths);
    const record = tableRecord(list);
    const total = lengths.reduce((all, seconds) => all + seconds, 0), watches = tableWatches(total);
    const speed = tableVoyageSpeed(list);
    const beyond = median > TT_GLASS;

    const glassLine = `${beyond ? "The median sitting outlasts the glass" : `The sand that fell is the median sitting, ${duration(median)}`}. The brass mark is the longest, ${duration(longest)}${longest > TT_GLASS ? ", beyond one turn of the glass" : ""}.`;
    const top = `<div class="tt-top">
        <figure class="tt-hour">${glass(median / TT_GLASS, {mark: longest / TT_GLASS, size: "big", label: `Hourglass. ${glassLine}`})}
          <figcaption>One turn of the glass is an hour</figcaption></figure>
        <div class="tt-facts">
          <dl class="trio">
            <div><dt>Median sitting</dt><dd>${duration(median)}${versus(median, earlier && earlier.length ? ttShared.median(earlier.map(sitting => sitting.l)) : 0)}</dd></div>
            <div><dt>Longest sitting</dt><dd>${duration(longest)}${versus(longest, earlier && earlier.length ? Math.max(...earlier.map(sitting => sitting.l)) : 0)}</dd></div>
            <div><dt>Sittings</dt><dd>${number.format(list.length)}${versus(list.length, earlier ? earlier.length : 0)}</dd></div>
          </dl>
          <p class="tt-line"><b>${duration(total)}</b> at the table in these dates. ${watches ? `That is ${number.format(watches)} full ${watches === 1 ? "watch" : "watches"} on deck, at four hours a watch.` : "Not yet one full watch on deck, which is four hours."}</p>
          ${speed ? `<p class="tt-line">Every real hour at the table sails <b>${speed.perHour.toFixed(1)}</b> game months.</p>` : ""}
          ${earlier ? `<p class="chart-note">Arrows compare with the period before${ctx.clockFiltered ? ", filtered the same way" : ""}.</p>` : ""}
        </div>
      </div>`;

    /* The four lengths as small glasses: the sand is each band's share of the sittings. A glass lists its sittings. */
    if (local.band !== null && !counts[local.band]) local.band = null;
    const bands = `<section class="tt-block" aria-labelledby="tt-bands-title">
        <h3 id="tt-bands-title">How long they stay</h3>
        <div class="tt-bands" role="group" aria-label="Sitting lengths">${TT_BANDS.map((name, index) => {
          const share = counts[index] / list.length;
          return `<button type="button" class="tt-band${counts[index] ? "" : " unused"}" data-band="${index}" aria-pressed="${local.band === index}"${counts[index] ? "" : " disabled"}
              aria-label="${name}: ${plural(counts[index], "sitting")}, ${Math.round(share * 100)}%">
            ${glass(share, {size: "small"})}<span class="tt-band-name">${name}</span>
            <b>${number.format(counts[index])}</b><small>${Math.round(share * 100)}%</small></button>`;
        }).join("")}</div>
        <p class="chart-note">Choose a glass to list its sittings. The sand is that length's share of every sitting.</p>
        <div class="tt-drill" data-drill="band" hidden></div>
      </section>`;

    /* The longest sitting, as a log entry. */
    const recordCard = `<section class="tt-block" aria-labelledby="tt-record-title">
        <h3 id="tt-record-title">The record sitting</h3>
        <article class="tt-record">
          <p class="tt-record-when">${weekdays[weekdayOf(record.date)]}, ${dayLabel(record.date)} · ${ctx.timeOfDay(record.b)} – ${ctx.timeOfDay(record.b + record.l)}</p>
          <p class="tt-record-length">${length(record.l)}</p>
          <dl class="sitting-figures">
            <div><dt>Actions</dt><dd>${number.format(record.a)}</dd></div>
            <div><dt>Pace</dt><dd>${tablePaceOf(record) === null ? "—" : `${tablePaceOf(record).toFixed(1)} a minute`}</dd></div>
            <div><dt>Game months</dt><dd>${record.m ? (record.m[0] === record.m[1] ? record.m[0] : `${record.m[0]}–${record.m[1]}`) : "—"}</dd></div>
          </dl>
          <p class="sitting-voyage">${ctx.voyageNote(record)}</p>
          <button type="button" class="more" data-open="record">That day’s sittings</button>
        </article>
        <div class="tt-drill" data-drill="record" hidden></div>
      </section>`;

    /* The days as strips of 24 hours, newest at the bottom; long ranges show the latest fortnight first. */
    const stripDays = local.allDays ? dated : dated.slice(-STRIP_DAYS);
    const rows = tableStrip(stripDays);
    const hourSet = ctx.hour;
    const strip = `<section class="tt-block" aria-labelledby="tt-strip-title">
        <h3 id="tt-strip-title">When you sit down</h3>
        <div class="tt-strip">
          <span class="tt-strip-corner" aria-hidden="true"></span>
          <div class="tt-strip-hours" aria-hidden="true"><span>12 am</span><span>6 am</span><span>12 pm</span><span>6 pm</span><span>12 am</span></div>
          ${rows.map(row => `<span class="tt-strip-day">${weekdays[weekdayOf(row.date)].slice(0, 3)} ${dayLabel(row.date)}</span>
            <div class="tt-strip-track${hourSet === null ? "" : " has-hour"}" style="--hour:${hourSet === null ? 0 : hourSet}">${row.pieces.map(piece => {
              const index = list.findIndex(sitting => sitting.date === piece.sitting.date && sitting.b === piece.sitting.b);
              return `<button type="button" class="tt-piece band-${ttShared.lengthBand(piece.sitting.l)}${piece.carried ? " carried" : ""}${index < 0 ? " out" : ""}"
                style="--from:${(piece.from * 100).toFixed(3)}%;--to:${(piece.to * 100).toFixed(3)}%" data-sitting="${escape(piece.sitting.date)}|${piece.sitting.b}"
                aria-label="${when(piece.sitting)}, ${ctx.timeOfDay(piece.sitting.b)} to ${ctx.timeOfDay(piece.sitting.b + piece.sitting.l)}, ${length(piece.sitting.l)}${piece.carried ? ", carried past midnight" : ""}"></button>`;
            }).join("")}</div>`).join("")}
        </div>
        <p class="chart-note">Each bar is one sitting, darker the longer it ran. Choose one to open it.${ctx.clockFiltered ? " Days show every hour; sittings outside the weekday or hour chosen are faint." : ""}</p>
        ${dated.length > STRIP_DAYS ? `<button type="button" class="more" data-open="days">${local.allDays ? `Show the latest ${STRIP_DAYS} days` : `Show all ${number.format(dated.length)} days`}</button>` : ""}
        <div class="tt-drill" data-drill="strip" hidden></div>
      </section>`;

    /* Pace against length: each dot a sitting of a minute or more. Length runs on a square-root scale so the many
       short sittings are not crowded into the corner; the ticks name the real lengths. */
    const pace = tablePace(list);
    let paceBlock = "";
    if (pace) {
      const longestTimed = Math.max(...pace.timed.map(sitting => sitting.l));
      const fastest = tablePaceOf(pace.fastest), topPace = Math.max(1, Math.ceil(fastest));
      const across = seconds => Math.sqrt(seconds / longestTimed) * 100;
      const ticks = [300, 900, 1800, 3600, 7200, 14400].filter(seconds => across(seconds) < 76);
      const tickName = seconds => seconds < 3600 ? `${seconds / 60}m` : `${seconds / 3600}h`;
      paceBlock = `<section class="tt-block" aria-labelledby="tt-pace-title">
        <h3 id="tt-pace-title">Quick hands, slow hands</h3>
        <p class="readout" id="tt-pace-readout"><strong>${tablePaceOf(pace.fastest).toFixed(1)} actions a minute</strong><span>the fastest, ${when(pace.fastest)}, over ${length(pace.fastest.l)}</span></p>
        <div class="tt-pace">
          <div class="tt-pace-axis" aria-hidden="true"><span>${topPace}</span><span>${(topPace / 2).toFixed(topPace % 2 ? 1 : 0)}</span><span>0</span></div>
          <div class="tt-pace-field" role="group" aria-label="Sittings by length and pace">${pace.timed.map(sitting => {
            const rate = tablePaceOf(sitting);
            const mark = sitting === pace.fastest ? " fastest" : sitting === pace.slowest ? " slowest" : "";
            return `<button type="button" class="tt-dot${mark}" style="--x:${across(sitting.l).toFixed(2)}%;--y:${(rate / topPace * 100).toFixed(2)}%"
              data-sitting="${escape(sitting.date)}|${sitting.b}" aria-label="${when(sitting)}, ${length(sitting.l)}, ${rate.toFixed(1)} actions a minute"></button>`;
          }).join("")}</div>
          <div class="tt-pace-ticks" aria-hidden="true">${[60, ...ticks].map(seconds => `<span style="--x:${across(seconds).toFixed(2)}%">${tickName(seconds)}</span>`).join("")}<span style="--x:100%">${duration(longestTimed)}</span></div>
        </div>
        <p class="chart-note">Up is faster, right is longer. The median pace is <b>${pace.median.toFixed(1)}</b> actions a minute; the slowest was ${tablePaceOf(pace.slowest).toFixed(1)}, ${when(pace.slowest)}. Sittings under a minute are left out.</p>
        <div class="tt-drill" data-drill="pace" hidden></div>
      </section>`;
    }

    /* Habits: streaks and time away count whole days in the dates chosen, whatever the weekday or hour. */
    const datedSittings = tableSittings(dated);
    const streaks = tableStreaks(dated), gaps = tableGaps(datedSittings);
    const habits = `<section class="tt-block" aria-labelledby="tt-habits-title">
        <h3 id="tt-habits-title">Comings and goings</h3>
        <dl class="tt-habits">
          <div><dt>Longest streak</dt><dd>${plural(streaks.best.length, "day")}</dd><dd class="tt-sub">${streaks.best.length ? span(streaks.best.from, streaks.best.to) : "no play"}</dd></div>
          <div><dt>Current streak</dt><dd>${plural(streaks.current, "day")}</dd><dd class="tt-sub">${streaks.current ? "and counting" : "the run is broken"}</dd></div>
          <div><dt>Longest away</dt><dd>${gaps ? away(gaps.longest.seconds) : "—"}</dd><dd class="tt-sub">${gaps ? `${when(gaps.longest.left)} ${ctx.timeOfDay(gaps.longest.left.b + gaps.longest.left.l)} to ${when(gaps.longest.back)} ${ctx.timeOfDay(gaps.longest.back.b)}` : "one sitting only"}</dd></div>
          <div><dt>Usually back within</dt><dd>${gaps ? away(gaps.median) : "—"}</dd><dd class="tt-sub">${gaps ? `median of ${plural(gaps.count, "return")}` : "nothing to measure"}</dd></div>
        </dl>
        ${gaps && gaps.longest.seconds >= 2 * 86400 && say && say.away ? `<blockquote class="say tt-aside"><p>${escape(say.away)}</p></blockquote>` : ""}
        ${ctx.clockFiltered ? `<p class="chart-note">Streaks and time away count every hour of these dates, whatever the weekday or hour chosen.</p>` : ""}
      </section>`;

    /* The sittings over almost before they began. */
    const quick = list.filter(sitting => sitting.l < 60);
    const quickBlock = quick.length ? `<section class="tt-block tt-quick" aria-labelledby="tt-quick-title">
        <h3 id="tt-quick-title">The ones that got away</h3>
        <p class="tt-line"><b>${number.format(quick.length)}</b> ${quick.length === 1 ? "sitting was" : "sittings were"} over in under a minute: a look at the ledger, and gone.</p>
        <button type="button" class="more" data-open="quick">List them</button>
        <div class="tt-drill" data-drill="quick" hidden></div>
      </section>` : "";

    body.innerHTML = top + bands + recordCard + strip + paceBlock + habits + quickBlock;
    listeners.abort();
    listeners = new AbortController();
    const {signal} = listeners;

    /* One list open at a time, under the part that opened it. */
    const drills = [...body.querySelectorAll(".tt-drill")];
    const show = (key, options) => {
      for (const box of drills) if (box.dataset.drill !== key) { box.hidden = true; box.innerHTML = ""; }
      const target = body.querySelector(`[data-drill="${key}"]`);
      ctx.drill({target, ...options});
      local.open = key;
    };
    const closeAll = () => { for (const box of drills) { box.hidden = true; box.innerHTML = ""; } local.open = null; };
    const find = token => {
      const [date, start] = token.split("|");
      return tableSittings(dated).find(sitting => sitting.date === date && sitting.b === Number(start));
    };
    const one = (key, sitting) => show(key, {title: `${when(sitting)} at ${ctx.timeOfDay(sitting.b)}`, list: [sitting], dated: true});

    if (local.band !== null) show("band", {title: TT_BANDS[local.band], list: list.filter(sitting => ttShared.lengthBand(sitting.l) === local.band), dated: true});
    body.querySelector(".tt-bands").addEventListener("click", event => {
      const button = event.target.closest("[data-band]");
      if (!button) return;
      const band = Number(button.dataset.band);
      local.band = local.band === band ? null : band;
      for (const other of body.querySelectorAll("[data-band]")) other.setAttribute("aria-pressed", String(Number(other.dataset.band) === local.band));
      if (local.band === null) closeAll();
      else show("band", {title: TT_BANDS[band], list: list.filter(sitting => ttShared.lengthBand(sitting.l) === band), dated: true});
    }, {signal});
    body.addEventListener("click", event => {
      const opener = event.target.closest("[data-open]");
      if (opener) {
        const what = opener.dataset.open;
        if (what === "days") {
          local.allDays = !local.allDays;
          render(ctx);
          body.querySelector('[data-open="days"]')?.focus({preventScroll: true});
        } else if (what === "record") {
          if (local.open === "record") { closeAll(); return; }
          show("record", {title: `${weekdays[weekdayOf(record.date)]}, ${dayLabel(record.date)}`, list: datedSittings.filter(sitting => sitting.date === record.date)});
        } else if (what === "quick") {
          if (local.open === "quick") { closeAll(); return; }
          show("quick", {title: "Over in under a minute", list: quick, dated: true});
        }
        return;
      }
      const piece = event.target.closest("[data-sitting]");
      if (!piece) return;
      const sitting = find(piece.dataset.sitting);
      if (sitting) one(piece.closest(".tt-pace") ? "pace" : "strip", sitting);
    }, {signal});
    const readout = body.querySelector("#tt-pace-readout");
    if (readout) {
      const tell = dot => {
        const sitting = find(dot.dataset.sitting);
        if (sitting) readout.innerHTML = `<strong>${tablePaceOf(sitting).toFixed(1)} actions a minute</strong><span>${when(sitting)}, ${ctx.timeOfDay(sitting.b)}, over ${length(sitting.l)}</span>`;
      };
      for (const dot of body.querySelectorAll(".tt-dot")) {
        dot.addEventListener("pointerenter", () => tell(dot), {signal});
        dot.addEventListener("focus", () => tell(dot), {signal});
      }
    }
  }

  /* A filter change starts the chapter afresh: no list stays open over figures it no longer matches. */
  function reset() { local.band = null; local.open = null; }

  return {render, reset};
})();
