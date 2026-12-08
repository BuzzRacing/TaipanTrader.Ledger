"use strict";
/* The Harbor Clock brought to life (/stats, 8 Dec 2026). harbor-activity.js draws the 7 x 24 grid and calls in here:

     HarborClock.drawn(ctx)          after every drawing of the grid: sky strip, Marlowe's watch, the "now" line,
                                     the rising-tide entry, Replay, and the record stamps under the legend
     HarborClock.point(index)        a square became current: the faces of who spoke most in it join the readout
     HarborClock.drilled(target, list, span)
                                     a list of sittings was drawn: a strip of them across the hour (or day), and a
                                     button on each sitting of a listed voyage that opens its card: the certificate
                                     the Captain was handed, painted again from its saved recipe (certificate.js),
                                     the woman who defined the voyage, and the voices heard on it
     HarborClock.band(filter)        which of Mrs. Marlowe's lines (harbor_clock_text.py) fits the choice, or null

   The card comes from /api/harbor-activity/voyage?key=v3 (harbor_clock.py): a voyage is named by its key, never by
   its game. Colours are the theme's (Admin > Look & Style) through harbor-clock.css. */

/* ---------- figures (no page needed; checked by tests/harbor_clock_test.cjs) ---------- */

const HC_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const hcWeekdayOf = date => (new Date(`${date}T12:00:00Z`).getUTCDay() + 6) % 7;
const hcShift = (date, days) => new Date(Date.parse(`${date}T12:00:00Z`) + days * 864e5).toISOString().slice(0, 10);

/* Mrs. Marlowe's reading of an hour. */
function hourBand(hour) {
  return hour < 5 ? "small" : hour < 8 ? "dawn" : hour < 12 ? "morning" : hour < 17 ? "afternoon" : hour < 21 ? "evening" : "late";
}

/* Her line for a choice on the clock: an hour (or a square) by its time of day, a whole weekday by the weekend. */
function clockBand({weekday = null, hour = null} = {}) {
  if (hour !== null) return hourBand(hour);
  if (weekday !== null) return weekday >= 5 ? "weekend" : "weekday";
  return null;
}

/* The colour of the sky over an hour, for the strip along the top of the clock. */
function skyOf(hour) {
  return hour < 5 || hour >= 22 ? "night" : hour < 8 ? "dawn" : hour < 17 ? "day" : "dusk";
}

/* Who spoke in a weekday and hour (either may be null for every one), most lines first: [[who, lines], ...]. */
function speakersAt(days, weekday, hour) {
  const tally = {};
  for (const day of days) {
    if (weekday !== null && hcWeekdayOf(day.date) !== weekday) continue;
    const speakers = hour === null ? day.sp || {} : ((day.hx || {})[String(hour)] || {}).sp || {};
    for (const [who, [shown]] of Object.entries(speakers)) if (who) tally[who] = (tally[who] || 0) + shown;
  }
  return Object.entries(tally).filter(([, lines]) => lines > 0).sort((a, b) => b[1] - a[1]);
}

/* The clock's records in these days, each pointing at a weekday and hour the clock can be set to:
   the latest finish (9 pm to 6 am), the earliest start (4 to 10 am), the longest sitting, the busiest hour. */
function clockRecords(days) {
  const sittings = days.flatMap(day => (day.ss || []).map(sitting => ({...sitting, date: day.date})));
  const records = [];
  let owl = null, owlBy = -1, bird = null, longest = null;
  for (const sitting of sittings) {
    const end = sitting.b + sitting.l, late = ((end % 86400) - 75600 + 86400) % 86400;
    if (late < 32400 && late > owlBy) { owl = sitting; owlBy = late; }
    if (sitting.b >= 14400 && sitting.b < 36000 && (!bird || sitting.b < bird.b)) bird = sitting;
    if (!longest || sitting.l > longest.l) longest = sitting;
  }
  if (owl) {
    const end = owl.b + owl.l, date = hcShift(owl.date, Math.floor(end / 86400));
    records.push({kind: "owl", seconds: end % 86400, date, weekday: hcWeekdayOf(date), hour: Math.floor(end % 86400 / 3600)});
  }
  if (bird) records.push({kind: "bird", seconds: bird.b, date: bird.date, weekday: hcWeekdayOf(bird.date), hour: Math.floor(bird.b / 3600)});
  if (longest && longest.l > 0) records.push({kind: "long", seconds: longest.l, date: longest.date, weekday: hcWeekdayOf(longest.date), hour: Math.floor(longest.b / 3600)});
  let busiest = null;
  for (const day of days) (day.h || []).forEach((count, hour) => {
    if (count > (busiest ? busiest.count : 0)) busiest = {kind: "busy", count, date: day.date, weekday: hcWeekdayOf(day.date), hour};
  });
  if (busiest) records.push(busiest);
  return records;
}

/* Where each sitting sits across a window of the day (seconds after midnight, from inclusive, to exclusive), as
   percentages, with lanes that keep overlaps apart. A sitting that ran past midnight is found on the next day too.
   A sitting of one move is drawn a minute long so it shows. */
function stripSegments(list, from, to) {
  const ends = [];
  return list.map((sitting, index) => {
    const start = sitting.b, end = sitting.b + Math.max(60, sitting.l);
    for (const shift of [0, 86400]) {
      const left = Math.max(start, from + shift), right = Math.min(end, to + shift);
      if (right > left) return {index, left: (left - shift - from) / (to - from) * 100, right: (right - shift - from) / (to - from) * 100};
    }
    return null;
  }).filter(Boolean).sort((a, b) => a.left - b.left).map(segment => {
    let lane = ends.findIndex(edge => edge <= segment.left);
    if (lane < 0) lane = ends.length;
    ends[lane] = segment.right;
    return {...segment, lane};
  });
}

if (typeof module !== "undefined") module.exports = {hourBand, clockBand, skyOf, speakersAt, clockRecords, stripSegments};

/* ---------- the page ---------- */

const HarborClock = typeof document === "undefined" ? null : (() => {
  const number = new Intl.NumberFormat("en-US");
  const shortDate = new Intl.DateTimeFormat("en-US", {month: "short", day: "numeric", timeZone: "UTC"});
  const dayLabel = date => shortDate.format(new Date(`${date}T12:00:00Z`));
  const escape = text => String(text).replace(/[&<>"]/g, mark => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"})[mark]);
  const plural = (count, word) => `${number.format(count)} ${word}${count === 1 ? "" : "s"}`;
  const hourLabel = hour => `${hour % 12 || 12} ${hour < 12 ? "am" : "pm"}`;
  const timeOfDay = seconds => {
    const hour = Math.floor(seconds / 3600) % 24, minute = Math.floor(seconds % 3600 / 60);
    return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${hour < 12 ? "am" : "pm"}`;
  };
  const duration = seconds => {
    const mins = Math.round(seconds / 60), hours = Math.floor(mins / 60);
    return seconds < 60 ? `${Math.round(seconds)}s` : hours ? `${hours}h ${mins % 60}m` : `${mins}m`;
  };
  const cash = value => {
    const size = Math.abs(value), [divide, unit] = size >= 1e9 ? [1e9, "B"] : size >= 1e6 ? [1e6, "M"] : size >= 1e4 ? [1e3, "K"] : [1, ""];
    const short = size / divide;
    return `${value < 0 ? "-" : ""}$${unit ? String(+short.toFixed(short >= 100 ? 0 : short >= 10 ? 1 : 2)) : number.format(Math.round(short))}${unit}`;
  };
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  let ctx = null, replay = 0, ticking = 0;

  /* ---------- faces ---------- */

  const faces = new Map();
  /* A still of a cast member for a small round portrait: her starred one, else her first. None until the Media
     Library has arrived, when her initial stands in. */
  function faceOf(who) {
    if (faces.has(who)) return faces.get(who);
    const ready = typeof Media !== "undefined" && Media.items;
    const stills = ready ? Media.items("persona", [who], "", false).filter(item => item.t !== "video") : [];
    const item = stills.find(entry => entry.p) || stills[0] || null;
    if (ready && stills.length) faces.set(who, item);
    return item;
  }
  const nameOf = who => (ctx && ctx.activity.castNames[who]) || who;
  function portrait(who, cls = "") {
    const item = faceOf(who), name = nameOf(who);
    return item ? `<img class="hc-face ${cls}" src="${escape(item.u)}" alt="" loading="lazy" title="${escape(name)}">`
      : `<span class="hc-face hc-initial ${cls}" title="${escape(name)}" aria-hidden="true">${escape(name.charAt(0))}</span>`;
  }

  /* ---------- the grid's own furniture ---------- */

  function card() { return ctx.map.closest(".card"); }

  function furnish() {
    const map = ctx.map, box = card();
    map.classList.add("hc");
    if (!map.dataset.hcTide) {
      map.dataset.hcTide = "1";
      map.classList.add("hc-tide");
      map.querySelectorAll(".heat-cell").forEach((cell, index) => cell.style.setProperty("--tide", `${(index % 24) * 26 + Math.floor(index / 24) * 14}ms`));
      map.querySelectorAll(".heat-col").forEach(column => { column.dataset.sky = skyOf(Number(column.dataset.col)); });
      map.insertAdjacentHTML("beforeend", `<span class="hc-now" aria-hidden="true" hidden></span>`);
    }
    if (!box.querySelector(".hc-watch")) {
      const ticks = Array.from({length: 24}, (_, hour) => `<line class="${hour % 6 ? "" : "major"}" x1="50" y1="${hour % 6 ? 9 : 7}" x2="50" y2="${hour % 6 ? 13 : 16}" transform="rotate(${hour * 15} 50 50)"/>`).join("");
      box.insertAdjacentHTML("afterbegin", `<figure class="hc-watch" aria-hidden="true"><div class="hc-dial"></div>
        <svg viewBox="0 0 100 100">${ticks}
          <text x="50" y="25">24</text><text x="77" y="53">6</text><text x="50" y="81">12</text><text x="23" y="53">18</text>
          <line class="hc-hand-now" x1="50" y1="50" x2="50" y2="22"/>
          <line class="hc-hand" x1="50" y1="56" x2="50" y2="16"/>
          <circle cx="50" cy="50" r="3.4"/></svg></figure>`);
    }
    if (!box.querySelector(".hc-tools")) {
      get("heat-legend").insertAdjacentHTML("afterend", `<div class="hc-tools">
          <button type="button" class="more hc-replay" aria-pressed="false"><span aria-hidden="true">▶</span> Replay these dates</button>
          <ul class="hc-records" aria-label="Records on the clock"></ul></div>`);
      box.querySelector(".hc-replay").addEventListener("click", () => (replay ? stopReplay(true) : startReplay()));
    }
  }
  const get = id => document.getElementById(id);

  /* The watch's brass hand points at an hour; its thin hand keeps the time. Midnight is at the top. */
  function aim(hour, minute = 0) {
    const hand = card().querySelector(".hc-hand");
    if (hand) hand.style.transform = `rotate(${hour * 15 + minute / 4}deg)`;
  }

  /* The time now, on the grid and on the watch, and a pulse on the square while someone is at the table. */
  function tick() {
    if (!ctx) return;
    const now = new Date(), hour = now.getHours(), minute = now.getMinutes(), weekday = (now.getDay() + 6) % 7;
    const line = ctx.map.querySelector(".hc-now");
    line.hidden = false;
    line.style.gridColumn = String(hour + 2);
    line.style.setProperty("--minute", String(minute / 60));
    ctx.map.querySelectorAll(".heat-day").forEach(day => day.classList.toggle("hc-today", Number(day.dataset.row) === weekday));
    const hand = card().querySelector(".hc-hand-now");
    if (hand) hand.style.transform = `rotate(${hour * 15 + minute / 4}deg)`;
    const today = now.toISOString().slice(0, 10), second = hour * 3600 + minute * 60 + now.getSeconds();
    const day = ctx.activity.days.find(entry => entry.date === today);
    const playing = !!day && (day.ss || []).some(sitting => sitting.v === "live" && sitting.b + sitting.l >= second - 360);
    ctx.map.querySelectorAll(".heat-cell.hc-live").forEach(cell => cell.classList.remove("hc-live"));
    if (playing) ctx.map.querySelector(`[data-cell="${weekday * 24 + hour}"]`)?.classList.add("hc-live");
  }

  /* ---------- records ---------- */

  const RECORDS = {
    owl: record => ["Night owl", `left at ${timeOfDay(record.seconds)}`],
    bird: record => ["Early bird", `sat down at ${timeOfDay(record.seconds)}`],
    long: record => ["Longest sitting", duration(record.seconds)],
    busy: record => ["Busiest hour", plural(record.count, "action")],
  };
  function records() {
    const list = card().querySelector(".hc-records");
    const found = clockRecords(ctx.days);
    list.innerHTML = found.map((record, index) => {
      const [title, value] = RECORDS[record.kind](record);
      return `<li><button type="button" class="hc-stamp hc-${record.kind}" data-at="${index}">
        <small>${title}</small><strong>${value}</strong><span>${HC_WEEKDAYS[record.weekday].slice(0, 3)}, ${dayLabel(record.date)} · ${hourLabel(record.hour)}</span></button></li>`;
    }).join("");
    list.querySelectorAll("button").forEach(button => button.addEventListener("click", () => {
      const record = found[Number(button.dataset.at)];
      ctx.setFilter({weekday: record.weekday, hour: record.hour});
    }));
  }

  /* ---------- replay ---------- */

  function paint(count, peak) {
    if (!count) return "var(--ha-heat-none)";
    const strength = Math.sqrt(count / peak);
    return strength < .58
      ? `color-mix(in srgb, var(--deck-jade) ${Math.round(18 + strength * 141)}%, var(--ha-heat-none))`
      : `color-mix(in srgb, var(--deck-brass) ${Math.round(Math.min(100, (strength - .58) / .42 * 100))}%, var(--deck-jade))`;
  }

  /* The dates chosen played back hour by hour, the squares filling as the play happened. */
  function startReplay() {
    const {days, map, peak} = ctx;
    if (!peak) return;
    const cells = [...map.querySelectorAll(".heat-cell")], counts = Array(168).fill(0);
    const countsOf = ctx.countsOf || (day => day.h);
    const steps = days.flatMap(day => countsOf(day).map((count, hour) => ({day, hour, count})));
    const length = Math.min(12000, Math.max(4000, steps.length * 40));
    cells.forEach(cell => cell.style.setProperty("--heat", paint(0, peak)));
    map.classList.add("hc-replaying");
    const button = card().querySelector(".hc-replay");
    button.setAttribute("aria-pressed", "true");
    button.innerHTML = `<span aria-hidden="true">■</span> Stop the replay`;
    const begun = performance.now();
    let done = 0;
    const frame = time => {
      const upto = Math.min(steps.length, Math.ceil((time - begun) / length * steps.length));
      for (; done < upto; done++) {
        const {day, hour, count} = steps[done];
        if (!count) continue;
        const index = hcWeekdayOf(day.date) * 24 + hour;
        counts[index] += count;
        cells[index].style.setProperty("--heat", paint(counts[index], peak));
      }
      const at = steps[Math.max(0, done - 1)];
      if (at) {
        get("heat-readout").innerHTML = `<strong>${HC_WEEKDAYS[hcWeekdayOf(at.day.date)]}, ${dayLabel(at.day.date)}</strong><span>${hourLabel(at.hour)} · replaying</span>`;
        aim(at.hour);
      }
      if (done < steps.length) replay = requestAnimationFrame(frame);
      else stopReplay(false);
    };
    replay = requestAnimationFrame(frame);
  }

  function stopReplay(early) {
    cancelAnimationFrame(replay);
    replay = 0;
    if (!ctx) return;
    ctx.map.classList.remove("hc-replaying");
    ctx.map.querySelectorAll(".heat-cell").forEach((cell, index) => cell.style.setProperty("--heat", paint(ctx.values[index], ctx.peak)));
    const button = card().querySelector(".hc-replay");
    button.setAttribute("aria-pressed", "false");
    button.innerHTML = `<span aria-hidden="true">▶</span> Replay these dates`;
    get("heat-readout").innerHTML = early ? "" : `<strong>${plural(ctx.days.length, "day")} played back</strong><span>every square is back to its total</span>`;
  }

  /* ---------- called by harbor-activity.js ---------- */

  function drawn(next) {
    if (replay) stopReplay(true);
    ctx = next;
    furnish();
    records();
    const {weekday, hour} = ctx.filter;
    if (hour !== null) aim(hour);
    else if (weekday === null) {
      const busiest = ctx.values.indexOf(ctx.peak);
      if (ctx.peak) aim(busiest % 24);
    }
    tick();
    clearInterval(ticking);
    ticking = setInterval(tick, 60000);
  }

  function point(index) {
    if (!ctx || replay) return;
    aim(index % 24);
    const people = speakersAt(ctx.days, Math.floor(index / 24), index % 24).slice(0, 3);
    if (!people.length) return;
    get("heat-readout").insertAdjacentHTML("beforeend", `<span class="hc-faces" title="Who spoke most at this hour">${people.map(([who]) => portrait(who)).join("")}
      <em>${escape(people.map(([who]) => nameOf(who).split(" ").slice(-1)[0]).join(", "))}</em></span>`);
  }

  /* ---------- a list of sittings: its strip, and each voyage's card ---------- */

  function drilled(target, list, span) {
    if (!ctx || !list.length) return;
    const [from, to] = span;
    const segments = stripSegments(list, from, to), lanes = segments.reduce((most, segment) => Math.max(most, segment.lane + 1), 0);
    const whole = to - from >= 86400;
    const marks = whole ? [0, 6, 12, 18, 24].map(hour => [hour / 24 * 100, hour === 24 ? "" : hourLabel(hour)])
      : [0, 15, 30, 45].map(minute => [minute / 60 * 100, timeOfDay(from + minute * 60)]);
    const tone = sitting => sitting.v === "live" ? "live" : /^v\d+$/.test(sitting.v) ? "voyage" : "trial";
    target.querySelector(".detail-head").insertAdjacentHTML("afterend", `<div class="hc-strip" style="--lanes:${Math.max(1, lanes)}" aria-hidden="true">
        ${marks.map(([at, label]) => `<span class="hc-mark" style="--at:${at}%">${label}</span>`).join("")}
        ${segments.map(segment => `<i class="hc-${tone(list[segment.index])}" style="--from:${segment.left}%;--to:${100 - segment.right}%;--lane:${segment.lane}" title="${timeOfDay(list[segment.index].b)}, ${duration(list[segment.index].l)}"></i>`).join("")}
      </div>`);
    target.querySelectorAll(".sittings > li").forEach((item, index) => {
      const sitting = list[index];
      if (!sitting || !(sitting.v === "live" || /^v\d+$/.test(sitting.v))) return;
      const live = sitting.v === "live";
      item.insertAdjacentHTML("beforeend", `<button type="button" class="hc-open${live ? " hc-open-live" : ""}">${live ? "At sea now ›" : "Open the voyage ›"}</button>`);
      const opener = item.querySelector(".hc-open");
      opener.addEventListener("click", () => openVoyage(target, sitting, opener));
    });
  }

  /* The voyage takes the drill-down's place, at its top; "Every sitting" brings the list back. */
  function openVoyage(target, sitting, opener) {
    const kept = [...target.children];
    kept.forEach(child => { child.hidden = true; });
    target.insertAdjacentHTML("afterbegin", `<div class="hc-voyage" aria-live="polite"><div class="detail-head">
        <button type="button" class="back">Every sitting</button><p class="hc-voyage-title"></p></div><div class="hc-voyage-body"><p class="loading">Opening the voyage's books…</p></div></div>`);
    const panel = target.querySelector(".hc-voyage");
    const back = panel.querySelector(".back");
    back.addEventListener("click", () => {
      panel.remove();
      kept.forEach(child => { child.hidden = false; });
      opener.focus({preventScroll: true});
    });
    back.focus({preventScroll: true});
    target.scrollIntoView({block: "start", behavior: still.matches ? "auto" : "smooth"});
    const voyage = ctx.activity.voyages.find(entry => entry.id === sitting.v);
    const title = panel.querySelector(".hc-voyage-title");
    if (sitting.v === "live" || !voyage) {
      title.innerHTML = `<strong>The voyage in progress</strong> <span class="hc-live-tag">At sea now</span>`;
      panel.querySelector(".hc-voyage-body").innerHTML = `<p class="chart-note">The certificate is sealed when the books close. Come back once this voyage ends.</p>`;
      return;
    }
    const sailed = voyage.start === voyage.end ? dayLabel(voyage.start) : `${dayLabel(voyage.start)} – ${dayLabel(voyage.end)}`;
    title.innerHTML = `<strong>Voyage of ${sailed}</strong> ${[voyage.years ? `${voyage.years}-year` : "", voyage.finished ? escape(voyage.rank || "Finished") : `Stopped, month ${voyage.months}`,
      voyage.worth === null ? "" : cash(voyage.worth)].filter(Boolean).join(" · ")}`;
    voyageCard(panel.querySelector(".hc-voyage-body"), voyage).catch(error => {
      console.error("Harbor Clock: the voyage card could not be opened.", error);
      panel.querySelector(".hc-voyage-body").innerHTML = `<p class="empty">This voyage's books could not be opened. Try again in a moment.</p>`;
    });
  }

  const cards = new Map();
  async function voyageData(key) {
    const asked = `${key}:${ctx.family ? 1 : 0}`;
    if (!cards.has(asked)) {
      cards.set(asked, fetch(`/api/harbor-activity/voyage?key=${encodeURIComponent(key)}${ctx.family ? "&family=1" : ""}`, {cache: "no-store"})
        .then(answer => {
          if (!answer.ok) throw new Error(`voyage card answered ${answer.status}`);
          return answer.json();
        }).then(data => {
          if (!data.ok) throw new Error(data.error || "voyage card refused");
          return data;
        }));
      cards.get(asked).catch(() => cards.delete(asked));
    }
    return cards.get(asked);
  }

  async function voyageCard(body, voyage) {
    const data = await voyageData(voyage.id);
    const houses = data.houses;
    body.innerHTML = `<div class="hc-card-grid">
        ${houses.length ? `<figure class="hc-cert">
          ${houses.length > 1 ? `<div class="segmented hc-houses" role="group" aria-label="Whose certificate">${houses.map((house, index) =>
            `<button type="button" aria-pressed="${index === 0}" data-at="${index}">${escape(house.name)}</button>`).join("")}</div>` : ""}
          <button type="button" class="hc-cert-open" aria-label="Open the certificate full size"><canvas width="1920" height="1080"></canvas><span class="hc-cert-wait">Sealing the certificate…</span></button>
          <figcaption></figcaption></figure>
          <aside class="hc-woman"></aside>`
        : `<p class="empty hc-no-cert">This voyage stopped at month ${voyage.months}, before the books closed, so no certificate was sealed.</p>`}
      </div>
      ${data.voices.length ? `<section class="hc-voices"><h3>Voices of the voyage</h3><ol>${data.voices.map(voice => `<li>${portrait(voice.who, "hc-face-big")}
          <strong>${escape(voice.name)}</strong><small>${plural(voice.shown, "line")}</small></li>`).join("")}</ol></section>` : ""}
      ${data.chronicle ? `<a class="more hc-chronicle" href="/chronicle?voyage=${encodeURIComponent(voyage.id)}${ctx.family ? "&family=1" : ""}">Read the Voyage Chronicle ›</a>` : ""}`;
    if (!houses.length) return;
    const show = async index => {
      const house = houses[index];
      body.querySelectorAll(".hc-houses button").forEach(button => button.setAttribute("aria-pressed", String(Number(button.dataset.at) === index)));
      body.querySelector(".hc-cert figcaption").textContent = `Captain ${house.name} of the House of ${house.firm} · ${ordinal(house.place)} of ${house.houses}`;
      const woman = house.women.find(entry => house.recipe && entry.who === house.recipe.who) || house.women[0];
      const face = typeof Media !== "undefined" && Media.pickFace ? Media.pickFace(Media.items("persona", [woman.who], "", true), woman.who) : null;
      body.querySelector(".hc-woman").innerHTML = `${face ? `<div class="hc-woman-face">${Media.faceMarkup(face, "")}</div>` : ""}
        <p class="hc-woman-role">The voyage belonged to</p>
        <blockquote class="say"><p>${escape(woman.text || "")}</p><footer>${escape(woman.name)}</footer></blockquote>`;
      await paintCertificate(body.querySelector(".hc-cert canvas"), house, woman.who);
      body.querySelector(".hc-cert-wait")?.remove();
    };
    body.querySelectorAll(".hc-houses button").forEach(button => button.addEventListener("click", () => show(Number(button.dataset.at))));
    body.querySelector(".hc-cert-open").addEventListener("click", () => lightbox(body.querySelector(".hc-cert canvas"), body.querySelector(".hc-cert figcaption").textContent));
    await show(0);
  }

  const ORDINALS = new Intl.PluralRules("en", {type: "ordinal"});
  const ordinal = n => `${n}${{one: "st", two: "nd", few: "rd", other: "th"}[ORDINALS.select(n)]}`;

  /* certificate.js, loaded the first time a card opens, with the few shared helpers it reaches for (common.js is
     not on this page), and the world it paints from: ports, goods, graphics and brand, as /api/info gives them. */
  let painter = null;
  function certificateKit() {
    if (!painter) painter = (async () => {
      const answer = await fetch("/api/info" + (ctx.family ? "?family=1" : ""));
      if (!answer.ok) throw new Error(`/api/info answered ${answer.status}`);
      const {data} = await answer.json();
      if (typeof window.CUR !== "string") window.CUR = (data.brand && data.brand.currency) || "$";
      if (typeof window.money !== "function") window.money = n => { const v = Math.round(Number(n) || 0); return (v < 0 ? "-" : "") + window.CUR + Math.abs(v).toLocaleString("en-US"); };
      if (typeof window.esc !== "function") window.esc = escape;
      if (typeof Certificate === "undefined") {
        await new Promise((done, fail) => {
          const script = document.createElement("script");
          script.src = "/certificate.js?v=20261128switch";
          script.onload = done;
          script.onerror = () => fail(new Error("certificate.js could not be loaded"));
          document.head.append(script);
        });
      }
      Certificate.studio.world({ports: data.ports, goods: data.goods, graphics: data.graphics || {}, brand: data.brand});
      return Certificate.studio;
    })();
    painter.catch(() => { painter = null; });
    return painter;
  }

  /* The pictures the certificate was drawn with (its recipe), or the first that fit when it was never drawn. */
  async function paintCertificate(canvas, house, who) {
    const studio = await certificateKit();
    const pictures = studio.pictures(house, who), recipe = house.recipe || {};
    const choose = (list, id) => list.find(item => id && item.id === id) || list[0] || null;
    await studio.paint(canvas, house, {bg: choose(pictures.bg, recipe.bg), mayor: choose(pictures.mayor, recipe.mayor), persona: choose(pictures.persona, recipe.persona)});
  }

  /* The certificate full size, with the wallpaper to save. Esc, Close or a click outside it closes. */
  function lightbox(canvas, caption) {
    const box = document.createElement("dialog");
    box.className = "hc-lightbox";
    box.setAttribute("aria-label", caption);
    box.innerHTML = `<img alt="${escape(caption)}"><div class="hc-lightbox-bar"><span>${escape(caption)}</span>
        <a class="more" download="${escape(caption.replace(/[\\/:*?"<>|]+/g, " ").split(" · ")[0])}.png">Save as wallpaper</a>
        <button type="button" class="more">Close</button></div>`;
    document.body.append(box);
    canvas.toBlob(blob => {
      if (!blob) return;
      const url = URL.createObjectURL(blob);
      box.querySelector("img").src = url;
      box.querySelector("a").href = url;
      box.addEventListener("close", () => URL.revokeObjectURL(url), {once: true});
    });
    box.addEventListener("close", () => box.remove());
    box.addEventListener("click", event => { if (event.target === box) box.close(); });
    box.querySelector("button").addEventListener("click", () => box.close());
    box.showModal();
  }

  return {drawn, point, drilled, band: clockBand};
})();
