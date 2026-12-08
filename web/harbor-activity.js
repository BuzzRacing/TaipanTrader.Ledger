"use strict";

const get = id => document.getElementById(id);
const number = new Intl.NumberFormat("en-US");
const shortDate = new Intl.DateTimeFormat("en-US", {month: "short", day: "numeric", timeZone: "UTC"});
const yearDate = new Intl.DateTimeFormat("en-US", {year: "numeric", timeZone: "UTC"});
const clock = new Intl.DateTimeFormat("en-US", {hour: "numeric", timeZone: "UTC"});
const weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const colors = ["#589d80", "var(--deck-brass)", "#6190aa", "#ad5257", "#bb8056", "#858a73"];
const datestring = date => new Date(`${date}T12:00:00Z`);
const dayLabel = date => shortDate.format(datestring(date));
const hourLabel = hour => clock.format(Date.UTC(2026, 0, 1, hour));
const sum = (days, key) => days.reduce((total, day) => total + day[key], 0);

let range = "all";
let measure = "t";
let activity;

function duration(seconds) {
  if (seconds > 0 && seconds < 60) return `${seconds}s`;
  const mins = Math.round(seconds / 60);
  const hours = Math.floor(mins / 60);
  return hours ? `${hours}h ${mins % 60}m` : `${mins}m`;
}

function measureLabel(value) {
  if (measure === "t") return `${duration(value)} active`;
  const unit = measure === "a" ? "action" : "session";
  return `${number.format(value)} ${unit}${value === 1 ? "" : "s"}`;
}

function medianGap(days) {
  const bins = Array(301).fill(0);
  for (const day of days) {
    for (const [second, count] of Object.entries(day.gaps)) bins[second] += count;
  }
  const count = bins.reduce((total, size) => total + size, 0);
  if (!count) return "—";
  function at(index) {
    return bins.findIndex(size => (index -= size) < 0);
  }
  return `${(at(Math.floor((count - 1) / 2)) + at(Math.floor(count / 2))) / 2}s`;
}

function setPressed(group, active) {
  for (const button of group.querySelectorAll("button")) button.setAttribute("aria-pressed", String(button === active));
}

function maxFor(peak) {
  if (measure === "t") return Math.max(3600, Math.ceil(peak / 3600) * 3600);
  if (measure === "s") return Math.max(4, Math.ceil(peak / 4) * 4);
  const step = peak < 20 ? 4 : peak < 100 ? 20 : peak < 1000 ? 100 : 500;
  return Math.max(step, Math.ceil(peak / step) * step);
}

function timeline(days) {
  const values = days.map(day => day[measure]);
  const max = maxFor(Math.max(...values));
  const width = 1000;
  const height = 150;
  const xs = values.map((_, index) => (index + .5) * width / values.length);
  const ys = values.map(value => height * (1 - value / max));
  const line = xs.map((x, i) => `${x},${ys[i]}`).join(" ");
  const tickIndices = [...new Set(Array.from({length: 4}, (_, i) => Math.round(i * (days.length - 1) / 3)))];
  const yTicks = [1, .75, .5, .25, 0];
  const tickText = fraction => measure === "t" ? duration(max * fraction) : number.format(Math.round(max * fraction));
  const target = get("timeline");
  target.innerHTML = `<div class="timeline-layout">
    <div class="y-axis" aria-hidden="true">${yTicks.map(tick => `<span>${tickText(tick)}</span>`).join("")}</div>
    <div class="plot"><svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true">
      <defs><linearGradient id="tide-fill" x2="0" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="var(--chart-accent)" stop-opacity=".38"/><stop offset="100%" stop-color="var(--chart-accent)" stop-opacity=".035"/></linearGradient></defs>
      ${yTicks.map(tick => `<line class="plot-grid" x1="0" x2="${width}" y1="${height * (1 - tick)}" y2="${height * (1 - tick)}"/>`).join("")}
      <g class="plot-reveal"><polygon class="plot-area" points="${xs[0]},${height} ${line} ${xs.at(-1)},${height}"/>
      <polyline class="plot-line" points="${line}"/></g>
      <line class="plot-cursor" x1="0" x2="0" y1="0" y2="${height}"/>
    </svg><div class="plot-points" role="group" aria-label="Select a date. Use left and right arrow keys.">
      ${days.map((day, index) => `<button type="button" tabindex="-1" aria-label="${dayLabel(day.date)}, ${measureLabel(values[index])}" style="--point-y:${ys[index] / height * 100}%"></button>`).join("")}
    </div></div>
    <div class="x-axis" aria-hidden="true">${tickIndices.map(i => `<span style="--tick:${xs[i] / width * 100}%">${dayLabel(days[i].date)}</span>`).join("")}</div>
  </div>`;
  const buttons = [...target.querySelectorAll("button")];
  const cursor = target.querySelector(".plot-cursor");
  let current;
  function select(index) {
    if (current !== undefined) {
      buttons[current].removeAttribute("aria-current");
      buttons[current].tabIndex = -1;
    }
    current = index;
    buttons[index].setAttribute("aria-current", "true");
    buttons[index].tabIndex = 0;
    cursor.setAttribute("x1", xs[index]);
    cursor.setAttribute("x2", xs[index]);
    get("daily-readout").innerHTML = `<strong>${measureLabel(values[index])}</strong><span>on ${dayLabel(days[index].date)}</span>`;
  }
  installGridKeys(buttons, select, {ArrowLeft: -1, ArrowRight: 1}, buttons.length);
  select(values.indexOf(Math.max(...values)));
}

function installGridKeys(buttons, select, steps, columns) {
  buttons.forEach((button, index) => {
    button.addEventListener("pointerenter", event => { if (event.pointerType !== "touch") select(index); });
    button.addEventListener("focus", () => select(index));
    button.addEventListener("click", () => select(index));
    button.addEventListener("keydown", event => {
      const step = steps[event.key];
      if (!step) return;
      event.preventDefault();
      const next = index + step;
      const valid = Math.abs(step) !== 1 || Math.floor(index / columns) === Math.floor(next / columns);
      if (valid && buttons[next]) buttons[next].focus();
    });
  });
}

function harborClock(days) {
  const hours = Array.from({length: 7}, () => Array(24).fill(0));
  for (const day of days) {
    const weekday = (datestring(day.date).getUTCDay() + 6) % 7;
    day.h.forEach((count, index) => { hours[weekday][index] += count; });
  }
  const values = hours.flat();
  const peak = Math.max(...values);
  const target = get("heatmap");
  function paint(count) {
    if (!count) return "#e9dcc1";
    const strength = Math.sqrt(count / peak);
    if (strength < .58) return `color-mix(in srgb, var(--deck-jade) ${18 + strength * 141}%, #e9dcc1)`;
    return `color-mix(in srgb, var(--deck-brass) ${Math.min(100, (strength - .58) / .42 * 100)}%, var(--deck-jade))`;
  }
  const cellName = i => `${weekdays[Math.floor(i / 24)]}, ${hourLabel(i % 24)}`;
  const ticks = [[2, "12a"], [8, "6a"], [14, "12p"], [20, "6p"]];
  target.innerHTML = ticks.map(([column, label]) => `<span class="heat-hour" aria-hidden="true" style="grid-column:${column}/span 2">${label}</span>`).join("") +
    hours.map((row, weekday) => `<span class="heat-label" aria-hidden="true">${weekdays[weekday].slice(0, 3)}</span>` + row.map((count, hour) =>
      `<button type="button" class="heat-cell" tabindex="-1" style="--heat:${paint(count)};--delay:${weekday * 30}ms" aria-label="${cellName(weekday * 24 + hour)}, ${number.format(count)} actions"></button>`).join("")).join("");
  const buttons = [...target.querySelectorAll("button")];
  let current;
  function select(index) {
    if (current !== undefined) {
      buttons[current].removeAttribute("aria-current");
      buttons[current].tabIndex = -1;
    }
    current = index;
    buttons[index].setAttribute("aria-current", "true");
    buttons[index].tabIndex = 0;
    get("heat-readout").innerHTML = `<strong>${number.format(values[index])} actions</strong><span>· ${cellName(index)}</span>`;
  }
  installGridKeys(buttons, select, {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -24, ArrowDown: 24}, 24);
  select(values.indexOf(peak));
}

function actionMix(days) {
  const total = sum(days, "a");
  const entries = activity.categories.map((name, index) => ({
    name, color: colors[index], count: days.reduce((n, day) => n + day.c[index], 0)
  })).sort((a, b) => b.count - a.count);
  const share = n => total ? n / total * 100 : 0;
  const target = get("mix");
  target.innerHTML = `<button class="donut" type="button" aria-label="Show all actions"><strong></strong><span></span></button>
    <div class="mix-key" role="group" aria-label="Action categories">${entries.map(({name, color, count}) =>
    `<button type="button" aria-pressed="false"><i aria-hidden="true" style="--swatch:${color}"></i><span>${name}</span><b>${number.format(count)}</b><small>${Math.round(share(count))}%</small></button>`).join("")}</div>`;
  const donut = target.querySelector(".donut");
  const buttons = [...target.querySelectorAll(".mix-key button")];
  function select(index) {
    const entry = entries[index];
    let edge = 0;
    const stops = entries.map(({color, count}, i) => {
      const start = edge;
      edge += share(count);
      return `${!entry || i === index ? color : "var(--chart-grid)"} ${start}% ${edge}%`;
    });
    if (total) donut.style.setProperty("--ring", `conic-gradient(${stops.join(",")})`);
    donut.querySelector("strong").textContent = number.format(entry ? entry.count : total);
    donut.querySelector("span").textContent = entry ? entry.name : "Total actions";
    setPressed(target.querySelector(".mix-key"), buttons[index]);
  }
  buttons.forEach((button, index) => button.addEventListener("click", () => select(button.getAttribute("aria-pressed") === "true" ? -1 : index)));
  donut.addEventListener("click", () => select(-1));
  select(-1);
}

function sessionChart(days) {
  const bands = ["< 5 min", "5–14 min", "15–29 min", "30+ min"];
  const counts = bands.map((_, index) => days.reduce((n, day) => n + day.d[index], 0));
  const max = Math.max(1, ...counts);
  get("session-chart").innerHTML = bands.map((label, i) => `<div class="session-row"><span>${label}</span>
    <span class="session-track" aria-hidden="true"><span class="session-bar" style="--length:${counts[i] / max * 100}%;--bar-color:${colors[i]};--delay:${i * 85}ms"></span></span>
    <b>${counts[i]}</b></div>`).join("");
}

function selectedDays() {
  return range === "all" ? activity.days : activity.days.slice(-Number(range));
}

function render() {
  const days = selectedDays();
  const start = days[0].date;
  const end = days.at(-1).date;
  const firstYear = yearDate.format(datestring(start));
  const lastYear = yearDate.format(datestring(end));
  const lastDay = `${dayLabel(end)}, ${lastYear}`;
  const firstDay = firstYear === lastYear ? dayLabel(start) : `${dayLabel(start)}, ${firstYear}`;
  get("range-label").textContent = start === end ? lastDay : `${firstDay} – ${lastDay}`;
  get("active-total").textContent = duration(sum(days, "t"));
  get("session-total").textContent = number.format(sum(days, "s"));
  get("action-total").textContent = number.format(sum(days, "a"));
  get("refused-total").textContent = `${number.format(sum(days, "r"))} refusals recorded separately`;
  get("gap-total").textContent = medianGap(days);
  get("voice-coverage").textContent = !activity.voiceSince || end < activity.voiceSince
    ? "Dialogue records are unavailable for these dates"
    : start < activity.voiceSince ? `Dialogue coverage starts ${dayLabel(activity.voiceSince)}`
      : "Dialogue usage in the selected period";
  get("voices").innerHTML = `<div class="storm"><strong>${number.format(sum(days, "shown"))}</strong><span>Lines shown</span></div>
    <div class="brass"><strong>${number.format(sum(days, "heard"))}</strong><span>Audio starts</span></div>`;
  timeline(days);
  harborClock(days);
  actionMix(days);
  sessionChart(days);
}

get("range").addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;
  range = button.dataset.range;
  setPressed(get("range"), button);
  render();
});
get("metric").addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;
  measure = button.dataset.metric;
  setPressed(get("metric"), button);
  timeline(selectedDays());
});

const video = get("film");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
function syncVideoMotion() {
  video.autoplay = !reducedMotion.matches;
  if (reducedMotion.matches) video.pause();
}
syncVideoMotion();
reducedMotion.addEventListener("change", syncVideoMotion);

const chapterSections = [...document.querySelectorAll(".chapter")];
const chapters = new IntersectionObserver(entries => {
  entries.forEach(entry => {
    if (entry.intersectionRatio >= .15) entry.target.classList.add("in-view");
    else if (!entry.isIntersecting) entry.target.classList.remove("in-view");
  });
}, {threshold: [0, .15]});
chapterSections.forEach(chapter => chapters.observe(chapter));

async function loadActivity() {
  get("retry").hidden = true;
  get("activity-status").textContent = "Reading the harbor journals…";
  try {
    const response = await fetch("/api/harbor-activity");
    if (!response.ok) throw new Error(`Harbor Activity returned HTTP ${response.status}`);
    const result = await response.json();
    if (!result.ok || !Array.isArray(result.days) || !Array.isArray(result.categories)) {
      throw new Error("Harbor Activity returned an invalid report");
    }
    activity = result;
    if (!activity.days.length) {
      get("activity-status").textContent = activity.privateGame
        ? "The current multiplayer voyage appears here when it closes. Earlier activity is unavailable."
        : "No player actions or dialogue have been recorded yet.";
      return;
    }
    get("coverage-label").textContent = activity.privateGame
      ? "Server local time · Current multiplayer voyage appears once it closes" : "Server local time";
    get("journal-coverage").textContent = `${number.format(activity.journalCount)} retained game journals, with accepted player actions in ${number.format(activity.games)}. Dates use the server’s local time.`;
    render();
    get("load-state").hidden = true;
    get("overview").hidden = false;
    get("activity-notes").hidden = false;
    chapterSections.forEach(section => { section.hidden = false; });
  } catch (error) {
    console.error("Harbor Activity:", error);
    get("activity-status").textContent = "Harbor Activity couldn’t load the journal totals.";
    get("retry").hidden = false;
  }
}

get("retry").addEventListener("click", loadActivity);
loadActivity();
