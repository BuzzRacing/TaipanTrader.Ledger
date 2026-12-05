/* Crimson Ledger Admin: Voices > Dialogue Results (27 Nov 2026). What every line of dialogue has done in play:
   one row of filters over seven views of charts and a table. Data: GET /api/admin/dialogue-report
   (dialogue_report.py); charts: dialogue-charts.js. "Preview with sample data" invents a campaign in the
   browser so the charts can be tried before much has been played; nothing about it is saved. */
(function () {
  "use strict";

  const C = DCharts;
  const e = s => esc(s);
  const num = C.num;
  const VIEWS = [["overview", "Overview"], ["time", "Over time"], ["speakers", "Who speaks"], ["lines", "The lines"], ["banks", "The banks"], ["places", "Ports & captains"], ["table", "Every line"]];
  const MEASURES = [["both", "Delivered + heard"], ["shown", "Delivered"], ["heard", "Heard"]];
  const PERIODS = [["all", "All time"], ["1", "Today"], ["7", "Last 7 days"], ["30", "Last 30 days"]];
  const OUTCOMES = { heard: ["Heard", "c3"], shown: ["Delivered, not heard", "c1"], never: ["Not used", "c0"] };
  const SURF = { game: ["Game screens", "c1"], dashboard: ["Dashboard", "c2"], table: ["Table", "c3"], manual: ["Manual", "c4"] };
  const MARKS = { keep: ["Keep", "c3"], rework: ["Rework", "c4"], cut: ["Cut", "c2"], note: ["Note only", "c1"] };
  const MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
  const DAYS = "Mon Tue Wed Thu Fri Sat Sun".split(" ");
  const BLANK = () => ({ period: "all", surface: "", persona: "", captain: "", game: "", port: "", mark: "", outcome: "", kind: "spoken", bank: "", q: "" });

  const st = {
    data: null, real: null, err: "", loading: false, sample: false, view: "overview", measure: "both", f: BLANK(),
    open: new Set(), sort: ["total", -1], page: 0, race: { at: 0, timer: 0 }, quiet: false,
  };
  const here = () => section === "dreport";
  const main = document.getElementById("main");
  const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const dayOf = s => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
  const dayName = s => { const d = dayOf(s); return `${d.getDate()} ${MONTHS[d.getMonth()]}`; };
  const monthOrder = s => { const [m, y] = String(s).split(" "); return Number(y) * 12 + MONTHS.indexOf(m); };
  const pct = (a, b) => b ? a / b : 0;
  const add = (map, k, v) => map.set(k, (map.get(k) || 0) + v);
  const topOf = (map, n) => [...map].sort((a, b) => b[1] - a[1]).slice(0, n);
  const worth = (d, h) => st.measure === "shown" ? d : st.measure === "heard" ? h : d + h;
  const unit = () => ({ both: "uses", shown: "deliveries", heard: "plays" })[st.measure];

  /* ------------------------------------------------------------- faces -- */
  /* Who a speaker name is on screen: the cast entry and portrait. Three names are groups of women; written
     text has no speaker and gets no picture. */
  const GROUPS = {
    "Port Authority officers": id => id.startsWith("officer_"),
    "Jail wardens": id => id.startsWith("warden_"),
    "Dashboard personas": id => !/^(officer|warden|mayor)_/.test(id),
  };
  const personas = () => (typeof CFG !== "undefined" && CFG && CFG.characters) || {};
  function stillOf(cid) {
    const c = personas()[cid];
    if (!c) return "";
    if (c.portrait) return c.portrait;
    const list = typeof Media !== "undefined" ? Media.items("persona", cid, "", false) : [];
    const it = list.find(i => i.p) || list.find(i => i.r.includes("portrait")) || list[0];
    return it ? it.u : "";
  }
  let people = new Map();                     // name -> {name, ids, faces, title} or null; emptied on every draw
  function person(name) {
    if (people.has(name)) return people.get(name);
    const all = personas(), keys = Object.keys(all);
    const ids = (GROUPS[name] ? keys.filter(GROUPS[name]) : keys.filter(k => (all[k].name || k) === name).slice(0, 1)).filter(stillOf);
    const p = ids.length ? { name, ids, faces: ids.slice(0, 4).map(stillOf), title: GROUPS[name] ? `${ids.length} women` : all[ids[0]].title || "" } : null;
    people.set(name, p);
    return p;
  }
  const faceOf = name => { const p = person(name); return p ? p.faces : null; };
  const officerFace = port => { const id = ((typeof CFG !== "undefined" && CFG && CFG.ports && CFG.ports[port]) || {}).officer; return (id && stillOf(id)) || null; };
  /* The same face outside a drawing. size: "" (in a line of text), "mid", "lane", "big" or "tile". */
  function avatar(name, size) {
    const p = person(name);
    return p ? `<span class="dr-face ${size || ""}${p.faces.length > 1 ? " group" : ""}" aria-hidden="true">${p.faces.map(u => `<span><img src="${e(u)}" alt="" loading="lazy"></span>`).join("")}</span>` : "";
  }

  async function load() {
    st.loading = true;
    let res;
    try { res = await (await fetch("/api/admin/dialogue-report")).json(); }
    catch (err) { res = { ok: false, error: "Cannot reach the game server. If it has not been restarted since this page was added, restart it." }; }
    st.loading = false;
    if (res.ok) { st.real = res; st.err = ""; if (!st.sample) st.data = res; }
    else st.err = res.error || "Could not read the dialogue results.";
    if (here()) draw();
  }

  /* ------------------------------------------------------------ sample -- */
  function invent(real) {
    let seed = 1860;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const pickOne = a => a[Math.floor(rnd() * a.length)];
    const lines = real.lines.map(l => Object.assign({}, l, { mark: "", note: "", rec: null }));
    const ports = [""].concat(real.chart.map(p => p.id)), captains = ["", "Ann", "Ben", "Cat", "Dee"];
    const games = ["", "sample-1", "sample-2", "sample-3"], months = [""];
    for (let y = 1860; y < 1863; y++) MONTHS.forEach(m => months.push(`${m} ${y}`));
    const pool = [];
    lines.forEach((l, i) => {
      if (l.re) return;
      const appeal = l.o.length % 5 + 1;
      if (rnd() < (l.sp ? .42 : .05)) pool.push({ i, w: Math.pow(rnd(), 3) * appeal + .05 });
    });
    let sum = 0;
    pool.forEach(p => p.c = sum += p.w);
    const draw1 = () => { const v = rnd() * sum; let lo = 0, hi = pool.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (pool[m].c < v) lo = m + 1; else hi = m; } return pool[lo].i; };
    const rolled = new Map(), recordings = [], recorded = new Set(), today = new Date();
    for (let back = 27; back >= 0; back--) {
      const date = new Date(today.getFullYear(), today.getMonth(), today.getDate() - back), day = iso(date);
      const weekend = date.getDay() % 6 === 0, total = Math.floor((weekend ? 520 : 210) * (.35 + rnd()) * (1 + (27 - back) / 40));
      const game = 1 + Math.min(2, Math.floor((27 - back) / 10));
      for (let n = 0; n < total; n++) {
        const i = draw1(), l = lines[i];
        const hour = Math.min(23, Math.max(0, Math.round((rnd() < .75 ? 20 : 13) + (rnd() + rnd() + rnd() - 1.5) * (weekend ? 5 : 3))));
        const own = /officer_([a-z]+)/.exec(l.k);
        const port = own && ports.includes(own[1]) ? ports.indexOf(own[1]) : 1 + Math.floor(Math.pow(rnd(), 1.8) * (ports.length - 1));
        const captain = 1 + Math.floor(Math.pow(rnd(), 1.4) * 4), month = 1 + Math.min(months.length - 2, Math.floor((27 - back) % 10 * 3.4 + rnd() * 3));
        const key = [day, hour, i, game, month, captain, port].join("|");
        const row = rolled.get(key) || rolled.set(key, [day, hour, i, game, month, captain, port, 0, 0]).get(key);
        row[7]++;
        if (l.sp && rnd() < .66) {
          row[8]++;
          if (!recorded.has(i)) { recorded.add(i); l.rec = { n: 1, chars: l.n, last: day }; recordings.push([day, hour, "Sample voice", l.n, i]); }
        }
      }
    }
    pool.slice(0, 400).forEach(p => { if (rnd() < .12) lines[p.i].mark = pickOne(["keep", "keep", "rework", "cut"]); });
    return Object.assign({}, real, { lines, events: [...rolled.values()], recordings, games, months, captains, ports, since: iso(new Date(today.getTime() - 27 * 864e5)) });
  }

  /* ----------------------------------------------------------- slicing -- */
  function slice() {
    const d = st.data, f = st.f, q = f.q.trim().toLowerCase();
    const from = f.period === "all" ? "" : iso(new Date(Date.now() - (Number(f.period) - 1) * 864e5));
    const inSet = d.lines.map(l => !l.re && (!f.surface || l.s === f.surface) && (!f.persona || l.o === f.persona) && (!f.bank || l.b === f.bank) &&
      (!f.kind || (f.kind === "spoken") === l.sp) && (!f.mark || (f.mark === "note" ? l.note && !l.mark : l.mark === f.mark)) &&
      (!q || l.k.toLowerCase().includes(q) || l.t.toLowerCase().includes(q) || l.o.toLowerCase().includes(q)));
    let events = d.events.filter(v => inSet[v[2]] && v[0] >= from && (f.captain === "" || d.captains[v[5]] === f.captain) &&
      (f.game === "" || d.games[v[3]] === f.game) && (f.port === "" || d.ports[v[6]] === f.port));
    const D = new Array(d.lines.length).fill(0), H = D.slice(), last = new Array(d.lines.length).fill("");
    events.forEach(v => { D[v[2]] += v[7]; H[v[2]] += v[8]; const at = v[0] + " " + String(v[1]).padStart(2, "0") + ":00"; if (at > last[v[2]]) last[v[2]] = at; });
    const outcome = i => H[i] ? "heard" : D[i] ? "shown" : "never";
    let ids = d.lines.map((_, i) => i).filter(i => inSet[i]);
    if (f.outcome) { ids = ids.filter(i => outcome(i) === f.outcome); const keep = new Set(ids); events = events.filter(v => keep.has(v[2])); }
    const keep = new Set(ids);
    const recordings = d.recordings.filter(r => r[0] >= from && (r[4] < 0 ? !f.surface && !f.persona && !f.mark && !f.outcome && !q : keep.has(r[4])));
    return { d, ids, events, D, H, last, outcome, recordings, from, val: i => worth(D[i], H[i]), ev: v => worth(v[7], v[8]) };
  }
  /* Every day from the first record to today, grouped in weeks once there are too many to draw. */
  function buckets(S, rows) {
    const dates = rows.map(r => r[0]).sort();
    if (!dates.length) return { keys: [], labels: [], of: () => -1 };
    const first = dayOf(S.from && S.from > dates[0] ? S.from : dates[0]), end = dayOf(iso(new Date()) > dates[dates.length - 1] ? iso(new Date()) : dates[dates.length - 1]);
    const days = Math.round((end - first) / 864e5) + 1, step = days > 70 ? 7 : 1, keys = [];
    for (let i = 0; i < days; i += step) keys.push(iso(new Date(first.getFullYear(), first.getMonth(), first.getDate() + i)));
    return { keys, labels: keys.map(dayName), step, of: s => Math.floor(Math.round((dayOf(s) - first) / 864e5) / step) };
  }

  /* ------------------------------------------------------------- cards -- */
  function card(id, title, sub, chart, table, cls) {
    const open = st.open.has(id);
    const body = open && table ? `<div class="dr-scroll"><table class="dr-t"><thead><tr>${table[0].map(h => `<th>${e(h)}</th>`).join("")}</tr></thead><tbody>${
      table.slice(1).map(r => `<tr>${r.map(c => `<td>${typeof c === "number" ? num(c) : avatar(c) + e(c)}</td>`).join("")}</tr>`).join("") || `<tr><td colspan="${table[0].length}">Nothing for these filters.</td></tr>`}</tbody></table></div>` : chart;
    return `<section class="dr-card ${cls || ""}" id="dr-${id}"><header><div><h3>${e(title)}</h3>${sub ? `<p>${e(sub)}</p>` : ""}</div>
      ${table ? `<button type="button" class="dr-mini" data-dr="data" data-v="${id}" aria-pressed="${open}">${open ? "Chart" : "Table"}</button>` : ""}</header>${body}</section>`;
  }
  const legend = list => `<ul class="dr-legend">${list.map(([n, c]) => `<li><i class="${c}"></i>${e(n)}</li>`).join("")}</ul>`;
  const bothSeries = () => st.measure === "shown" ? [{ name: "Delivered", cls: "c1" }] : st.measure === "heard" ? [{ name: "Heard", cls: "c3" }] : [{ name: "Delivered", cls: "c1" }, { name: "Heard", cls: "c3" }];
  const pair = (d, h) => st.measure === "shown" ? [d] : st.measure === "heard" ? [h] : [d, h];
  const key2 = () => st.measure === "both" ? legend([["Delivered", "c1"], ["Heard", "c3"]]) : "";
  /* Per-speaker totals of the slice, busiest first. */
  function speakers(S) {
    const map = new Map();
    S.ids.forEach(i => {
      const l = S.d.lines[i], r = map.get(l.o) || map.set(l.o, { name: l.o, lines: 0, used: 0, d: 0, h: 0, rec: 0, chars: 0, surf: {}, banks: new Set() }).get(l.o);
      r.lines++; r.used += S.D[i] || S.H[i] ? 1 : 0; r.d += S.D[i]; r.h += S.H[i]; r.rec += l.rec ? 1 : 0; r.chars += l.rec ? l.rec.chars : 0;
      r.surf[l.s] = (r.surf[l.s] || 0) + 1; r.banks.add(l.b);
    });
    return [...map.values()].map(r => Object.assign(r, { v: worth(r.d, r.h), main: Object.keys(r.surf).sort((a, b) => r.surf[b] - r.surf[a])[0] })).sort((a, b) => b.v - a.v || b.lines - a.lines);
  }

  /* ---------------------------------------------------------- overview -- */
  function overview(S) {
    const lines = S.ids.map(i => S.d.lines[i]), n = lines.length, spoken = S.ids.filter(i => S.d.lines[i].sp);
    const count = { heard: 0, shown: 0, never: 0 };
    S.ids.forEach(i => count[S.outcome(i)]++);
    const used = n - count.never, delivered = S.ids.reduce((a, i) => a + S.D[i], 0), played = S.ids.reduce((a, i) => a + S.H[i], 0);
    const rec = spoken.filter(i => S.d.lines[i].rec).length, twin = lines.filter(l => l.tw).length;
    const paid = S.recordings.reduce((a, r) => a + r[3], 0);
    const tile = (label, value, sub) => `<div class="dr-tile"><span>${e(label)}</span><b data-count="${Math.round(value)}">${num(value)}</b><em>${e(sub)}</em></div>`;
    const tiles = `<div class="dr-tiles">${tile("Deliveries", delivered, "lines put in front of a player")}${tile("Plays", played, "times a screen spoke")}
      ${tile("Different lines used", used, `of ${num(n)} in view`)}${tile("Captains named", new Set(S.events.map(v => v[5]).filter(Boolean)).size, "who saw or heard them")}
      ${tile("Characters recorded", paid, `${num(S.recordings.length)} paid recordings`)}</div>`;
    const dials = `<div class="dr-dials">${C.dial(pct(used, n), "Lines used", `${num(used)} of ${num(n)}`)}
      ${C.dial(pct(spoken.filter(i => S.H[i]).length, spoken.length), "Spoken lines heard", `${num(spoken.filter(i => S.H[i]).length)} of ${num(spoken.length)}`)}
      ${C.dial(pct(rec, spoken.length), "Voice recorded", `${num(rec)} of ${num(spoken.length)} spoken`)}
      ${C.dial(pct(twin, n), "Clean twin", `${num(twin)} of ${num(n)}`)}</div>`;
    const steps = [{ label: "Lines in view", value: n, total: true, cls: "c4" },
      { label: "Never used", value: count.never, cls: "c0", pick: "outcome=never", help: "Not delivered or heard" },
      { label: "Delivered not heard", value: count.shown, cls: "c1", pick: "outcome=shown", help: "Shown, no screen spoke it" },
      { label: "Heard", value: count.heard, cls: "c3", total: true, pick: "outcome=heard", help: "A screen spoke it" }];
    const outcomes = Object.keys(OUTCOMES).map(k => ({ label: OUTCOMES[k][0], cls: OUTCOMES[k][1], value: count[k], pick: "outcome=" + k }));
    const surf = Object.keys(SURF).map(k => ({ label: SURF[k][0], cls: SURF[k][1], pick: "surface=" + k, value: S.ids.reduce((a, i) => a + (S.d.lines[i].s === k ? S.val(i) : 0), 0) }));
    /* Lines flow: screen -> speaker (the ten with the most lines) -> what became of them. */
    const who = speakers(S).sort((a, b) => b.lines - a.lines), named = new Set(who.slice(0, 10).map(r => r.name));
    const flow = new Map(), flow2 = new Map();
    S.ids.forEach(i => {
      const l = S.d.lines[i], o = named.has(l.o) ? l.o : "Everyone else";
      add(flow, l.s + "\t" + o, 1); add(flow2, o + "\t" + S.outcome(i), 1);
    });
    const names = who.slice(0, 10).map(r => r.name).concat(who.length > 10 ? ["Everyone else"] : []);
    const sankey = C.sankey([
      Object.keys(SURF).map(k => ({ id: "s" + k, name: SURF[k][0], cls: SURF[k][1], pick: "surface=" + k })),
      names.map(o => ({ id: "o" + o, name: o, face: faceOf(o), cls: "c5", pick: o === "Everyone else" ? "" : "persona=" + o })),
      Object.keys(OUTCOMES).map(k => ({ id: "x" + k, name: OUTCOMES[k][0], cls: OUTCOMES[k][1], pick: "outcome=" + k }))],
      [...flow].map(([k, v]) => { const [s, o] = k.split("\t"); return { from: "s" + s, to: "o" + o, value: v }; })
        .concat([...flow2].map(([k, v]) => { const [o, x] = k.split("\t"); return { from: "o" + o, to: "x" + x, value: v, cls: OUTCOMES[x][1] }; })),
      { unit: "lines", h: 440, title: "Where the lines go" });
    return tiles + dials + `<div class="dr-grid">
      ${card("fall", "From every line to heard", "Each step takes away the lines that got no further.", C.waterfall(steps), [["Step", "Lines"]].concat(steps.map(s => [s.label, s.value])))}
      ${card("outcome", "What became of each line", "Press a slice to filter the report.", C.donut(outcomes, { unit: "lines" }), [["Outcome", "Lines"]].concat(outcomes.map(o => [o.label, o.value])))}
      ${card("sankey", "Where the lines go", "Screen, then speaker, then outcome. Width is the number of lines.", sankey, [["From", "To", "Lines"]].concat([...flow, ...flow2].map(([k, v]) => k.split("\t").map(x => (SURF[x] || OUTCOMES[x] || [x])[0]).concat(v))), "wide")}
      ${card("surfpie", "Which screens do the talking", `Share of ${unit()}.`, C.donut(surf, { pie: true }), [["Screen", unit()]].concat(surf.map(s => [s.label, s.value])))}
      ${card("topfive", "Busiest speakers", `By ${unit()}.`, C.bars(speakers(S).filter(r => r.v).slice(0, 8).map(r => ({ label: r.name, face: faceOf(r.name), values: pair(r.d, r.h), pick: "persona=" + r.name })), bothSeries(), { empty: "Nobody has spoken in this slice yet." }) + key2(), null)}
    </div>`;
  }

  /* --------------------------------------------------------------- time -- */
  function overTime(S) {
    const B = buckets(S, S.events), n = B.keys.length;
    const dd = new Array(n).fill(0), hh = dd.slice(), hours = Array.from({ length: n }, () => new Map());
    const byHourD = new Array(24).fill(0), byHourH = byHourD.slice(), week = Array.from({ length: 7 }, () => new Array(24).fill(0));
    S.events.forEach(v => {
      const b = B.of(v[0]);
      if (b >= 0 && b < n) { dd[b] += v[7]; hh[b] += v[8]; add(hours[b], v[0] + v[1], S.ev(v)); }
      byHourD[v[1]] += v[7]; byHourH[v[1]] += v[8];
      week[(dayOf(v[0]).getDay() + 6) % 7][v[1]] += S.ev(v);
    });
    const series = bothSeries().map((s, k) => Object.assign(s, { values: st.measure === "heard" || k === 1 ? hh : dd }));
    const candle = B.keys.map((day, i) => {
      const list = [...hours[i]].sort((a, b) => Number(a[0].slice(10)) - Number(b[0].slice(10)) || a[0].localeCompare(b[0])).map(x => x[1]).filter(Boolean);
      if (!list.length) return null;
      const c = { label: (B.step > 1 ? "Week of " : "") + dayName(day), short: dayName(day), o: list[0], c: list[list.length - 1], h: Math.max(...list), l: Math.min(...list) };
      c.tip = [`First active hour: ${num(c.o)}`, `Busiest: ${num(c.h)}`, `Quietest: ${num(c.l)}`, `Last active hour: ${num(c.c)}`];
      return c;
    }).filter(Boolean);
    const hourItems = byHourD.map((v, h) => ({ label: String(h).padStart(2, "0"), values: pair(v, byHourH[h]) }));
    const who = speakers(S).filter(r => r.v).slice(0, 14), row = new Map(who.map((r, i) => [r.name, i]));
    const span = B.keys.slice(-35), off = n - span.length, cal = who.map(() => new Array(span.length).fill(0));
    S.events.forEach(v => { const r = row.get(S.d.lines[v[2]].o), b = B.of(v[0]) - off; if (r !== undefined && b >= 0) cal[r][b] += S.ev(v); });
    const R = buckets(S, S.recordings), per = new Array(R.keys.length).fill(0), chars = per.slice();
    S.recordings.forEach(r => { const b = R.of(r[0]); if (b >= 0 && b < per.length) { per[b]++; chars[b] += r[3]; } });
    let running = 0;
    const total = chars.map(v => running += v);
    const every = B.step > 1 ? "per week" : "per day";
    return `<div class="dr-grid">
      ${card("trend", `Delivered and heard, ${every}`, "Hover for the day's figures.", C.line(B.labels, series, { area: true, w: 1100, h: 260, labels: 14, empty: "Nothing has been played in this slice yet." }) + key2(),
        [["From", "Delivered", "Heard"]].concat(B.keys.map((k, i) => [k, dd[i], hh[i]])), "wide")}
      ${card("heat-week", "When the talking happens", "Day of the week against hour of the day.", C.heatmap(DAYS.map(label => ({ label })), byHourD.map((_, h) => ({ label: String(h).padStart(2, "0"), long: h + ":00" })), (r, c) => week[r][c], { left: 60, cell: 34, unit: unit() }),
        [["Day"].concat(byHourD.map((_, h) => String(h)))].concat(week.map((r, i) => [DAYS[i]].concat(r))), "wide")}
      ${card("heat-cal", "Who was talking, and when", `The busiest speakers, ${every}.`, C.heatmap(who.map(r => ({ label: r.name, face: faceOf(r.name), pick: "persona=" + r.name })), span.map(k => ({ label: dayName(k) })), (r, c) => cal[r][c], { unit: unit() }),
        [["Speaker"].concat(span)].concat(who.map((r, i) => [r.name].concat(cal[i]))), "wide")}
      ${card("race", "The speaker race", `Running total of ${unit()}. Press Play to watch the order change.`, raceHtml(S, B), null, "wide")}
      ${card("hours", "By hour of the day", "All days in the slice added together.", C.columns(hourItems, bothSeries(), { labels: 12 }) + key2(), [["Hour", "Delivered", "Heard"]].concat(byHourD.map((v, h) => [String(h), v, byHourH[h]])))}
      ${card("candle", `Hourly range, ${every}`, `Each candle: ${unit()} in the first and last active hour (body), busiest and quietest (wick). Green ended higher, red lower.`, C.candles(candle),
        [["From", "First hour", "Busiest", "Quietest", "Last hour"]].concat(candle.map(c => [c.label, c.o, c.h, c.l, c.c])))}
      ${card("rec-total", "Characters recorded so far", "Paid voice recordings, added up. Replays are free.", C.line(R.labels, [{ name: "Characters", cls: "c4", values: total }], { area: true }),
        [["From", "Characters", "Running total"]].concat(R.keys.map((k, i) => [k, chars[i], total[i]])))}
      ${card("rec-day", `New recordings ${every}`, "", C.columns(R.keys.map((k, i) => ({ label: dayName(k), values: [per[i]], tip: [`${num(per[i])} recordings`, `${num(chars[i])} characters`] })), [{ name: "Recordings", cls: "c4" }], { empty: "No recordings in this slice." }),
        [["From", "Recordings", "Characters"]].concat(R.keys.map((k, i) => [k, per[i], chars[i]])))}
    </div>`;
  }
  let race = null;
  const LANE = 44;
  function raceHtml(S, B) {
    const who = speakers(S).filter(r => r.v).slice(0, 10);
    if (!who.length) { race = null; return C.empty("Nobody has spoken in this slice yet."); }
    const row = new Map(who.map((r, i) => [r.name, i])), steps = who.map(() => new Array(B.keys.length).fill(0));
    S.events.forEach(v => { const r = row.get(S.d.lines[v[2]].o), b = B.of(v[0]); if (r !== undefined && b >= 0 && b < B.keys.length) steps[r][b] += S.ev(v); });
    steps.forEach(r => r.forEach((v, i) => { if (i) r[i] += r[i - 1]; }));
    race = { names: who.map(r => r.name), steps, labels: B.labels };
    st.race.at = B.keys.length - 1;
    return `<div class="dr-race"><div class="dr-race-bar"><button type="button" class="dr-mini" data-dr="play">▶ Play</button>
      <input type="range" id="dr-scrub" min="0" max="${B.keys.length - 1}" value="${st.race.at}" aria-label="Day"><b id="dr-day"></b></div>
      <div class="dr-lanes" style="height:${who.length * LANE}px">${who.map((r, i) => `<div class="dr-lane" data-lane="${i}" data-tip="${e(r.name)}"><span>${e(r.name)}</span>${avatar(r.name, "lane") || "<u></u>"}<div><i></i></div><b></b></div>`).join("")}</div></div>`;
  }
  function raceDraw() {
    if (!race || !document.getElementById("dr-scrub")) return;
    const at = st.race.at, now = race.steps.map((r, i) => [i, r[at]]).sort((a, b) => b[1] - a[1]), top = Math.max(1, now[0][1]);
    now.forEach(([i, v], place) => {
      const lane = main.querySelector(`[data-lane="${i}"]`);
      lane.style.transform = `translateY(${place * LANE}px)`;
      lane.querySelector("i").style.width = (100 * v / top) + "%";
      lane.querySelector(":scope > b").textContent = num(v);
    });
    document.getElementById("dr-day").textContent = race.labels[at];
    document.getElementById("dr-scrub").value = at;
  }
  function raceStop() {
    clearInterval(st.race.timer); st.race.timer = 0;
    const b = main.querySelector('[data-dr="play"]');
    if (b) b.textContent = "▶ Play";
  }
  function racePlay() {
    if (st.race.timer) return raceStop();
    if (!race) return;
    if (st.race.at >= race.labels.length - 1) st.race.at = 0;
    raceDraw();
    main.querySelector('[data-dr="play"]').textContent = "❚❚ Pause";
    st.race.timer = setInterval(() => {
      if (!here() || st.race.at >= race.labels.length - 1) return raceStop();
      st.race.at++; raceDraw();
    }, 700);
  }

  /* ----------------------------------------------------------- speakers -- */
  function whoSpeaks(S) {
    const who = speakers(S), busy = who.filter(r => r.v);
    const tree = { name: "All", children: Object.keys(SURF).map(k => {
      const map = new Map();
      S.ids.forEach(i => { const l = S.d.lines[i]; if (l.s !== k || !S.val(i)) return; const o = map.get(l.o) || map.set(l.o, new Map()).get(l.o); add(o, l.b, S.val(i)); });
      return { name: SURF[k][0], cls: SURF[k][1], pick: "surface=" + k, children: [...map].map(([o, banks]) => ({ name: o, pick: "persona=" + o,
        children: [...banks].map(([b, v]) => ({ name: b, value: v, pick: "bank=" + b })) })) };
    }) };
    const maxV = Math.max(1, ...who.map(r => r.v));
    const bubbles = who.filter(r => r.lines).map(r => ({ x: r.lines, y: Math.round(100 * pct(r.used, r.lines)), r: (faceOf(r.name) ? 17 : 4) + 15 * Math.sqrt(r.v / maxV), face: faceOf(r.name),
      cls: r.main === "game" ? "c1" : r.main === "dashboard" ? "c2" : "c3", pick: "persona=" + r.name, label: r.v >= maxV * .45 ? r.name : "",
      tip: [r.name, `${num(r.lines)} lines`, `${Math.round(100 * pct(r.used, r.lines))}% used`, `${num(r.v)} ${unit()}`] }));
    const screens = Object.keys(SURF), rows = who.slice(0, 24);
    const cover = rows.map(r => screens.map(k => {
      const mine = S.ids.filter(i => S.d.lines[i].o === r.name && S.d.lines[i].s === k);
      return mine.length ? Math.round(100 * pct(mine.filter(i => S.D[i] || S.H[i]).length, mine.length)) : null;
    }));
    const health = [["used", "Used", r => pct(r.used, r.lines)], ["heard", "Heard", r => pct(S.ids.filter(i => S.d.lines[i].o === r.name && S.H[i]).length, r.lines)],
      ["rec", "Recorded", r => pct(r.rec, r.lines)], ["twin", "Clean twin", r => pct(S.ids.filter(i => S.d.lines[i].o === r.name && S.d.lines[i].tw).length, r.lines)],
      ["mark", "Marked", r => pct(S.ids.filter(i => S.d.lines[i].o === r.name && S.d.lines[i].mark).length, r.lines)]];
    const card_ = rows.map(r => health.map(h => Math.round(100 * h[2](r))));
    const table = [["Speaker", "Lines", "Used", "Delivered", "Heard", "Recorded"]].concat(who.map(r => [r.name, r.lines, r.used, r.d, r.h, r.rec]));
    return `<div class="dr-grid">
      ${card("sun", "Screen, speaker, bank", `Inner ring to outer ring, sized by ${unit()}. Press a ring to filter.`, C.sunburst(tree, { unit: unit(), empty: "Nothing has been played in this slice yet." }) + legend(Object.values(SURF)), table)}
      ${card("bubble", "Big casts, busy voices", `Right: more lines written. Up: more of them used. Size: ${unit()}.`, C.scatter(bubbles, { x: "Lines in the banks", y: "% of lines used", ymax: 100, h: 380 }) + legend([["Game screens", "c1"], ["Dashboard", "c2"], ["Table or Manual", "c3"]]), table)}
      ${card("cols", "Speakers side by side", `The twelve busiest, by ${unit()}.`, C.columns(busy.slice(0, 12).map(r => ({ label: r.name, face: faceOf(r.name), values: pair(r.d, r.h), pick: "persona=" + r.name })), bothSeries(), { w: 1100, h: 270, labels: 12, empty: "Nobody has spoken in this slice yet." }) + key2(), table, "wide")}
      ${card("heat-health", "Report card for each speaker", "Percent of her or his lines. The 24 busiest.", C.heatmap(rows.map(r => ({ label: r.name, face: faceOf(r.name), pick: "persona=" + r.name })), health.map(h => ({ label: h[1] })), (r, c) => card_[r][c], { max: 100, zeros: true, write: true, text: v => v + "%", cell: 26 }),
        [["Speaker"].concat(health.map(h => h[1] + " %"))].concat(rows.map((r, i) => [r.name].concat(card_[i]))), "wide")}
      ${card("heat-screen", "Lines used, speaker by screen", "Percent used. Hatched: no lines on that screen.", C.heatmap(rows.map(r => ({ label: r.name, face: faceOf(r.name), pick: "persona=" + r.name })), screens.map(k => ({ label: SURF[k][0], pick: "surface=" + k })), (r, c) => cover[r][c], { max: 100, zeros: true, write: true, text: v => v + "%", cell: 26 }),
        [["Speaker"].concat(screens.map(k => SURF[k][0]))].concat(rows.map((r, i) => [r.name].concat(cover[i].map(v => v === null ? "-" : v + "%")))), "wide")}
    </div>`;
  }

  /* -------------------------------------------------------------- lines -- */
  function theLines(S) {
    const L = S.d.lines, label = i => L[i].k;
    const tipOf = i => [L[i].k, L[i].o, C.cut(L[i].t, 90), `Delivered ${num(S.D[i])} · heard ${num(S.H[i])}`];
    const ranked = S.ids.filter(i => S.val(i)).sort((a, b) => S.val(b) - S.val(a));
    const lolly = (ids, f, cls) => C.bars(ids.map(i => ({ label: label(i), face: faceOf(L[i].o), values: [f(i)], tip: tipOf(i), pick: "line=" + L[i].k })), [{ name: unit(), cls }], { lollipop: true, left: 190, empty: "No lines to rank in this slice." });
    const silent = S.ids.filter(i => L[i].sp && S.D[i] && !S.H[i]).sort((a, b) => S.D[b] - S.D[a]).slice(0, 15);
    const seen = new Map();
    S.ids.filter(i => L[i].sp && (S.D[i] || S.H[i])).forEach(i => {
      const k = S.D[i] + "," + S.H[i], r = seen.get(k) || seen.set(k, { d: S.D[i], h: S.H[i], ids: [] }).get(k);
      r.ids.push(i);
    });
    const points = [...seen.values()].map(r => ({ x: r.d, y: r.h, r: Math.min(20, 4 + Math.sqrt(r.ids.length) * 2), cls: r.h > r.d ? "c4" : r.h ? "c3" : "c1",
      pick: r.ids.length === 1 ? "line=" + L[r.ids[0]].k : "", tip: r.ids.length === 1 ? tipOf(r.ids[0]) : [`${r.ids.length} lines`, `Delivered ${num(r.d)} · heard ${num(r.h)}`, r.ids.slice(0, 4).map(label).join(", ")] }));
    const bins = [["0", 0, 0], ["1", 1, 1], ["2", 2, 2], ["3–5", 3, 5], ["6–10", 6, 10], ["11–25", 11, 25], ["26–50", 26, 50], ["51+", 51, 1e12]];
    const spread = bins.map(([name, lo, hi]) => ({ label: name, n: S.ids.filter(i => S.val(i) >= lo && S.val(i) <= hi).length }));
    const used = S.ids.filter(i => S.D[i] || S.H[i]).map(i => L[i].n), unused = S.ids.filter(i => !S.D[i] && !S.H[i]).map(i => L[i].n);
    const marked = S.ids.filter(i => L[i].mark || L[i].note);
    const marks = Object.keys(MARKS).map(k => ({ label: MARKS[k][0], cls: MARKS[k][1], pick: "mark=" + k, value: marked.filter(i => (L[i].mark || "note") === k).length }));
    const notes = marked.filter(i => L[i].note).slice(0, 12).map(i => `<li data-pick="line=${e(L[i].k)}" class="pick" data-tip="${e(L[i].o)}">${avatar(L[i].o, "mid")}<b>${e(L[i].k)}</b> <span class="dr-tag">${e((MARKS[L[i].mark] || MARKS.note)[0])}</span><p>${e(L[i].note)}</p></li>`).join("");
    const t = ids => [["Line", "Speaker", "Delivered", "Heard"]].concat(ids.map(i => [L[i].k, L[i].o, S.D[i], S.H[i]]));
    return `<div class="dr-grid">
      ${card("top", "The most used lines", `Top 20 by ${unit()}. Press one to read it.`, lolly(ranked.slice(0, 20), S.val, "c4"), t(ranked.slice(0, 100)))}
      ${card("silent", "Shown often, never heard", "Spoken lines with deliveries and no plays. Worth a listen.", lolly(silent, i => S.D[i], "c1"), t(silent))}
      ${card("scatter", "Delivered against heard", "Each dot is a spoken line, or several with the same counts. Dots on the floor were never heard.", C.scatter(points, { x: "Times delivered", y: "Times heard", h: 340 }) + legend([["Heard", "c3"], ["Never heard", "c1"], ["Heard more than delivered", "c4"]]), t(S.ids.filter(i => L[i].sp && (S.D[i] || S.H[i]))))}
      ${card("spread", "How often a line comes round", `Lines grouped by their number of ${unit()}.`, C.columns(spread.map(b => ({ label: b.label, values: [b.n], tip: [`${num(b.n)} lines`] })), [{ name: "Lines", cls: "c1" }], { h: 340 }), [["Times", "Lines"]].concat(spread.map(b => [b.label, b.n])))}
      ${card("density", "Line length: used against not used", "Where line lengths bunch up, as a smoothed curve for each group.", C.density([{ name: "Used", cls: "c3", values: used }, { name: "Not used", cls: "c1", values: unused }], { x: "Characters in the line", unit: "characters", empty: "Needs at least two lines used." }) + legend([["Used", "c3"], ["Not used", "c1"]]),
        [["Group", "Lines", "Average length"], ["Used", used.length, Math.round(pct(used.reduce((a, b) => a + b, 0), used.length))], ["Not used", unused.length, Math.round(pct(unused.reduce((a, b) => a + b, 0), unused.length))]])}
      ${card("marks", "Your marks", "Keep, rework and cut, set under a line in Dialogue Banks.", C.donut(marks, { unit: "marked", empty: "No lines are marked yet." }) + (notes ? `<ul class="dr-notes">${notes}</ul>` : ""), [["Line", "Mark", "Note"]].concat(marked.map(i => [L[i].k, L[i].mark, L[i].note])))}
    </div>`;
  }

  /* -------------------------------------------------------------- banks -- */
  /* Every bank with a line in the slice: how many live lines it holds and how hard they are worked. */
  function bankRows(S) {
    const L = S.d.lines, size = new Map(), map = new Map();
    L.forEach(l => { if (!l.re) add(size, l.b, 1); });
    S.ids.forEach(i => {
      const l = L[i], r = map.get(l.b) || map.set(l.b, { id: l.b, o: l.o, d: 0, h: 0, v: 0, used: 0, top: 0 }).get(l.b);
      r.d += S.D[i]; r.h += S.H[i]; r.v += S.val(i); r.used += S.D[i] || S.H[i] ? 1 : 0; r.top = Math.max(r.top, S.val(i));
    });
    return [...map.values()].map(r => Object.assign(r, { lines: size.get(r.id) || 1, per: r.v / (size.get(r.id) || 1) }));
  }
  const ROUTINE = {
    departure: "Host in fair weather, First Mate in rough; never both.",
    arrival: "Always said on a first landfall in a port.",
    customs_clear: "Always said when cargo was hidden.",
  };
  function theBanks(S) {
    const rows = bankRows(S), one = n => (Math.round(n * 10) / 10).toFixed(1), by = new Map(rows.map(r => [r.id, r]));
    const tipOf = r => [r.id, r.o, `${num(r.lines)} ${r.lines === 1 ? "line" : "lines"} in the bank, ${num(r.used)} used`, `Delivered ${num(r.d)} · heard ${num(r.h)}`, `Busiest line: ${num(r.top)} ${unit()}`];
    const thin = rows.filter(r => r.v >= 3).sort((a, b) => b.per - a.per || b.v - a.v).slice(0, 15);
    const deep = rows.filter(r => r.lines >= 10).sort((a, b) => pct(a.used, a.lines) - pct(b.used, b.lines) || b.lines - a.lines).slice(0, 15);
    const t = list => [["Bank", "Speaker", "Lines", "Used", "Delivered", "Heard", "Per line", "Busiest line"]].concat(list.map(r => [r.id, r.o, r.lines, r.used, r.d, r.h, one(r.per), r.top]));
    const item = (r, value, note) => ({ label: r.id, face: faceOf(r.o), values: [value], note, tip: tipOf(r), pick: "bank=" + r.id });
    const routine = (S.d.routine || []).map(x => Object.assign({ rule: `${Math.round(x.chance * 100)}% of voyages, resting ${x.gap} after each. ${ROUTINE[x.beat] || ""}` },
      by.get(x.bank) || { id: x.bank, o: "", lines: S.d.lines.filter(l => !l.re && l.b === x.bank).length, used: 0, d: 0, h: 0 }));
    const rationed = `<div class="dr-scroll"><table class="dr-t"><thead><tr>${["Bank", "Speaker", "Lines", "Used", "Delivered", "Heard", "How often it is said"].map(h => `<th>${h}</th>`).join("")}</tr></thead><tbody>${
      routine.map(r => `<tr><td class="mono pick" data-pick="bank=${e(r.id)}">${e(r.id)}</td><td>${avatar(r.o)}${e(r.o)}</td><td>${num(r.lines)}</td><td>${num(r.used)}</td><td>${num(r.d)}</td><td>${num(r.h)}</td><td>${e(r.rule)}</td></tr>`).join("")}</tbody></table></div>`;
    return `<div class="dr-grid">
      ${card("thin", "Banks wearing thin", `Average ${unit()} for each line in the bank. A one-line bank says the same thing every time. Press one to read its lines.`,
        C.bars(thin.map(r => item(r, r.per, one(r.per))), [{ name: unit() + " a line", cls: "c4" }], { lollipop: true, left: 190, empty: "No bank has been used three times in this slice yet." }), t(thin))}
      ${card("deep", "Deep banks barely touched", "Banks of ten lines or more, by the share of their lines used so far. More writing here will not be heard soon.",
        C.bars(deep.map(r => item(r, Math.round(100 * pct(r.used, r.lines)), `${num(r.used)} of ${num(r.lines)}`)), [{ name: "% of lines used", cls: "c1" }], { lollipop: true, left: 190, max: 100, empty: "No bank of ten lines or more in this slice." }), t(deep))}
      ${routine.length ? card("routine", "Rationed at the Table", "The routine voyage lines and how often the Table says them (set on the Cast page, under How often).", rationed, null, "wide") : ""}
    </div>`;
  }

  /* ------------------------------------------------------------- places -- */
  function places(S) {
    const d = S.d, byPort = new Map(), byCaptain = new Map(), byGame = new Map(), speakersAt = new Map(), capMonth = new Map(), flow = new Map(), flow2 = new Map();
    S.events.forEach(v => {
      const port = d.ports[v[6]], cap = d.captains[v[5]], l = d.lines[v[2]], w = S.ev(v);
      if (!w) return;
      if (port) { add(byPort, port, w); add(speakersAt, port + "\t" + l.o, w); }
      if (cap) { const r = byCaptain.get(cap) || byCaptain.set(cap, [0, 0]).get(cap); r[0] += v[7]; r[1] += v[8]; if (d.months[v[4]]) add(capMonth, cap + "\t" + d.months[v[4]], w); }
      if (d.games[v[3]]) add(byGame, d.games[v[3]], w);
      if (cap && port) { add(flow, cap + "\t" + port, w); add(flow2, port + "\t" + l.s, w); }
    });
    const portName = id => (d.chart.find(p => p.id === id) || { name: id }).name, top = Math.max(1, ...byPort.values());
    const bubbles = d.chart.map(p => {
      const v = byPort.get(p.id) || 0, who = topOf(new Map([...speakersAt].filter(([k]) => k.startsWith(p.id + "\t")).map(([k, n]) => [k.split("\t")[1], n])), 3);
      return Object.assign({ value: v, level: Math.min(4, 1 + Math.floor(3.999 * v / top)), pick: v ? "port=" + p.id : "", face: officerFace(p.id),
        tip: [p.name, `${num(v)} ${unit()}`, p.officer ? "Port officer: " + p.officer : "", who.length ? "Most heard here: " + who.map(w => w[0]).join(", ") : ""] }, p);
    });
    const portsUsed = d.chart.filter(p => byPort.get(p.id)).sort((a, b) => byPort.get(b.id) - byPort.get(a.id));
    const heard = topOf(new Map(speakers(S).filter(r => r.v).map(r => [r.name, r.v])), 14).map(x => x[0]);
    const captains = [...byCaptain.keys()].sort((a, b) => (byCaptain.get(b)[0] + byCaptain.get(b)[1]) - (byCaptain.get(a)[0] + byCaptain.get(a)[1])).slice(0, 12);
    const months = [...new Set([...capMonth.keys()].map(k => k.split("\t")[1]))].sort((a, b) => monthOrder(a) - monthOrder(b));
    const capSet = new Set(captains.slice(0, 6)), links = (map, a, b) => [...map].map(([k, v]) => { const [x, y] = k.split("\t"); return { from: a + x, to: b + y, value: v, key: x }; });
    const l1 = links(flow, "c", "p").filter(l => capSet.has(l.key)), sentTo = new Set(l1.map(l => l.to));
    const l2 = links(flow2, "p", "s").filter(l => sentTo.has(l.from));
    const share = new Map();
    l1.forEach(l => add(share, l.to, l.value));
    l2.forEach(l => { const all = l2.filter(x => x.from === l.from).reduce((a, x) => a + x.value, 0); l.scaled = l.value * share.get(l.from) / all; });
    const sankey = C.sankey([
      [...capSet].map((c, i) => ({ id: "c" + c, name: c, cls: "c" + (i % 4 + 1), pick: "captain=" + c })),
      portsUsed.filter(p => sentTo.has("p" + p.id)).map(p => ({ id: "p" + p.id, name: p.name, cls: "c5", pick: "port=" + p.id })),
      Object.keys(SURF).map(k => ({ id: "s" + k, name: SURF[k][0], cls: SURF[k][1], pick: "surface=" + k }))],
      l1.concat(l2.map(l => ({ from: l.from, to: l.to, value: l.scaled, cls: SURF[l.to.slice(1)][1] }))), { unit: unit(), h: 420 });
    const portRows = [["Port", unit()]].concat(portsUsed.map(p => [p.name, byPort.get(p.id)]));
    return `<div class="dr-grid">
      ${card("map", "Where the lines are said", `The game's chart. Bigger and brighter bubbles mean more ${unit()}. Press a port to filter.`, C.map(bubbles), portRows, "wide")}
      ${card("heat-port", "Who is heard in which port", "The busiest speakers in each port.", C.heatmap(portsUsed.map(p => ({ label: p.name, face: officerFace(p.id), pick: "port=" + p.id })), heard.map(o => ({ label: o, face: faceOf(o), pick: "persona=" + o })), (r, c) => speakersAt.get(portsUsed[r].id + "\t" + heard[c]) || 0, { unit: unit(), cell: 30, empty: "No line has a port in this slice yet." }),
        [["Port", "Speaker", unit()]].concat([...speakersAt].map(([k, v]) => { const [p, o] = k.split("\t"); return [portName(p), o, v]; })), "wide")}
      ${card("heat-voyage", "Each captain's voyage", "Captain against the month in the game.", C.heatmap(captains.map(c => ({ label: c, pick: "captain=" + c })), months.map(m => ({ label: m })), (r, c) => capMonth.get(captains[r] + "\t" + months[c]) || 0, { unit: unit(), cell: 30, empty: "No line has a captain in this slice yet." }),
        [["Captain", "Month", unit()]].concat([...capMonth].map(([k, v]) => k.split("\t").concat(v))), "wide")}
      ${card("flow", "Captain, port, screen", "How each captain's lines spread across the ports (six busiest captains).", sankey, [["Captain", "Port", unit()]].concat([...flow].map(([k, v]) => { const [c, p] = k.split("\t"); return [c, portName(p), v]; })), "wide")}
      ${card("captains", "Captains", `By ${unit()}.`, C.bars(captains.map(c => ({ label: c, values: pair(byCaptain.get(c)[0], byCaptain.get(c)[1]), pick: "captain=" + c })), bothSeries(), { empty: "No captain is named in this slice yet." }) + key2(),
        [["Captain", "Delivered", "Heard"]].concat(captains.map(c => [c].concat(byCaptain.get(c)))))}
      ${card("games", "Games", `By ${unit()}.`, C.bars(topOf(byGame, 12).map(([g, v]) => ({ label: g, values: [v], pick: "game=" + g })), [{ name: unit(), cls: "c4" }], { empty: "No games in this slice yet." }),
        [["Game", unit()]].concat(topOf(byGame, 100)))}
    </div>`;
  }

  /* -------------------------------------------------------------- table -- */
  const COLS = [["k", "Line"], ["o", "Speaker"], ["s", "Screen"], ["d", "Delivered"], ["h", "Heard"], ["total", "Total"], ["last", "Last used"], ["rec", "Recorded"], ["n", "Length"], ["mark", "Mark"], ["t", "Wording"]];
  function rowsOf(S) {
    const list = S.ids.map(i => { const l = S.d.lines[i]; return { k: l.k, o: l.o, s: (SURF[l.s] || [l.s])[0], d: S.D[i], h: S.H[i], total: S.D[i] + S.H[i], last: S.last[i], rec: l.rec ? l.rec.last.slice(0, 10) : "", n: l.n, mark: l.mark + (l.note ? (l.mark ? ": " : "") + l.note : ""), t: l.t }; });
    const [col, dir] = st.sort;
    return list.sort((a, b) => (typeof a[col] === "number" ? a[col] - b[col] : String(a[col]).localeCompare(String(b[col]), undefined, { numeric: true })) * dir || a.k.localeCompare(b.k, undefined, { numeric: true }));
  }
  function everyLine(S) {
    const rows = rowsOf(S), per = 50, pages = Math.max(1, Math.ceil(rows.length / per));
    st.page = Math.min(st.page, pages - 1);
    const max = Math.max(1, ...rows.map(r => r.total));
    return `<section class="dr-card wide"><header><div><h3>Every line</h3><p>${num(rows.length)} lines. Press a heading to sort.</p></div><button type="button" class="dr-mini" data-dr="csv">Download CSV</button></header>
      <div class="dr-scroll tall"><table class="dr-t big"><thead><tr>${COLS.map(([id, n]) => `<th aria-sort="${st.sort[0] === id ? (st.sort[1] > 0 ? "ascending" : "descending") : "none"}"><button type="button" data-dr="sort" data-v="${id}">${e(n)}${st.sort[0] === id ? (st.sort[1] > 0 ? " ▲" : " ▼") : ""}</button></th>`).join("")}</tr></thead>
      <tbody>${rows.slice(st.page * per, (st.page + 1) * per).map(r => `<tr><td class="mono">${e(r.k)}</td><td class="pick who" data-pick="persona=${e(r.o)}" data-tip="${e(r.o)}">${avatar(r.o, "mid")}${e(r.o)}</td><td>${e(r.s)}</td><td>${num(r.d)}</td><td>${num(r.h)}</td>
        <td><div class="dr-in"><i style="width:${100 * r.total / max}%"></i><span>${num(r.total)}</span></div></td><td>${e(r.last || "—")}</td><td>${e(r.rec || "—")}</td><td>${num(r.n)}</td><td>${e(r.mark)}</td><td class="words">${e(r.t)}</td></tr>`).join("") || `<tr><td colspan="${COLS.length}">No lines match these filters.</td></tr>`}</tbody></table></div>
      <div class="dr-pager"><button type="button" class="dr-mini" data-dr="page" data-v="-1" ${st.page ? "" : "disabled"}>Previous</button><span>Page ${st.page + 1} of ${pages}</span><button type="button" class="dr-mini" data-dr="page" data-v="1" ${st.page < pages - 1 ? "" : "disabled"}>Next</button></div></section>`;
  }
  function download() {
    const cell = v => { let s = String(v); if (/^[=+\-@]/.test(s)) s = "'" + s; return '"' + s.replace(/"/g, '""') + '"'; };
    const text = [COLS.map(c => cell(c[1])).join(",")].concat(rowsOf(slice()).map(r => COLS.map(c => cell(r[c[0]])).join(","))).join("\r\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(["﻿" + text], { type: "text/csv" }));
    a.download = (st.sample ? "sample-" : "") + "dialogue-results-" + iso(new Date()) + ".csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }

  /* -------------------------------------------------------------- frame -- */
  function filters() {
    const d = st.data, f = st.f;
    const sel = (id, label, list) => `<label>${label}<select data-drf="${id}">${list.map(([v, n]) => `<option value="${e(v)}"${f[id] === v ? " selected" : ""}>${e(n)}</option>`).join("")}</select></label>`;
    const any = (name, list) => [["", name]].concat(list);
    const personas = [...new Set(d.lines.map(l => l.o))].sort().map(o => [o, o]);
    const chips = Object.entries(f).filter(([k, v]) => v !== BLANK()[k] && k !== "q");
    return `<div class="dr-filters">
      ${sel("period", "Period", PERIODS)}${sel("kind", "Lines", [["spoken", "Spoken"], ["written", "Written only"], ["", "All"]])}
      ${sel("surface", "Screen", any("All screens", Object.entries(SURF).map(([k, v]) => [k, v[0]])))}${sel("persona", "Speaker", any("Everyone", personas))}
      ${sel("captain", "Captain", any("All captains", d.captains.filter(Boolean).map(c => [c, c])))}${sel("port", "Port", any("All ports", d.chart.map(p => [p.id, p.name])))}
      ${sel("game", "Game", any("All games", d.games.filter(Boolean).map(g => [g, g])))}${sel("outcome", "Outcome", any("Any", Object.entries(OUTCOMES).map(([k, v]) => [k, v[0]])))}
      ${sel("mark", "Mark", any("Any", Object.entries(MARKS).map(([k, v]) => [k, v[0]])))}
      <label class="grow">Search<input type="search" id="dr-q" value="${e(f.q)}" placeholder="Line, wording or speaker"></label>
      ${f.bank ? `<button type="button" class="dr-mini" data-pick="bank=${e(f.bank)}" title="Show every bank again">Bank: ${e(f.bank)} ✕</button>` : ""}
      <button type="button" class="dr-mini" data-dr="reset" ${chips.length || f.q ? "" : "disabled"}>Clear filters</button></div>`;
  }
  /* Every speaker the other filters leave, as portraits; press one to filter the report to that speaker. */
  function roster() {
    const chosen = st.f.persona;
    st.f.persona = "";
    const list = speakers(slice()).filter(r => person(r.name));
    st.f.persona = chosen;
    if (!list.length) return "";
    return `<div class="dr-roster" role="group" aria-label="Speakers">${list.map(r => `<button type="button" class="dr-who${chosen === r.name ? " on" : ""}" data-pick="persona=${e(r.name)}" aria-pressed="${chosen === r.name}">
      ${avatar(r.name, "tile")}<b>${e(r.name)}</b><span>${num(r.v)} ${unit()}</span></button>`).join("")}</div>`;
  }
  /* The chosen speaker, large. */
  function spotlight() {
    const p = st.f.persona && person(st.f.persona);
    if (!p) return "";
    const r = speakers(slice())[0] || { lines: 0, used: 0, d: 0, h: 0, rec: 0 };
    const all = personas(), one = !GROUPS[p.name] && all[p.ids[0]];
    const art = one
      ? `<div class="dr-star">${typeof Media !== "undefined" ? Media.fallback({ portrait: p.faces[0], portrait_video: one.portrait_video }, "") : `<img src="${e(p.faces[0])}" alt="">`}</div>`
      : `<ul class="dr-troupe">${p.ids.map(id => `<li><img src="${e(stillOf(id))}" alt="">${e(all[id].name || id)}</li>`).join("")}</ul>`;
    const fact = (n, label) => `<div><b>${num(n)}</b><span>${label}</span></div>`;
    return `<section class="dr-spot${one ? "" : " many"}">${art}<div class="dr-spot-text"><h2>${e(p.name)}</h2>${p.title ? `<p>${e(p.title)}</p>` : ""}
      <div class="dr-facts">${fact(r.lines, "lines in view")}${fact(r.used, "used")}${fact(r.d, "delivered")}${fact(r.h, "heard")}${fact(r.rec, "recorded")}</div>
      <button type="button" class="dr-mini" data-pick="persona=${e(p.name)}">Show every speaker</button></div></section>`;
  }
  function body() {
    const S = slice();
    const nothing = !S.events.length && !st.sample ? `<div class="dr-note"><b>${st.data.events.length ? "Nothing was played under these filters." : "No lines have been recorded as played yet."}</b>
      <span>${st.data.events.length ? "Clear a filter to widen the view." : "Counts build up as games are played on this server. Preview with sample data to see every chart working."}</span></div>` : "";
    const view = { overview, time: overTime, speakers: whoSpeaks, lines: theLines, banks: theBanks, places, table: everyLine }[st.view];
    return nothing + view(S);
  }
  const CLIPS = `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><clipPath id="dr-round"><circle cx="50" cy="50" r="50"/></clipPath><clipPath id="dr-soft"><rect width="100" height="100" rx="18"/></clipPath></svg>`;
  function render() {
    people = new Map();
    const tabs = typeof voiceTabs === "function" ? voiceTabs("dreport") : "";
    const folders = st.data ? VIEWS.map(([id, n]) => `<button type="button" data-dr="view" data-v="${id}" class="ftab${st.view === id ? " on" : ""}"${st.view === id ? ' aria-current="page"' : ""}>${n}</button>`).join("") : "";
    const top = head("Dialogue Results", "What every line has done in play: put on a screen, heard from one, and recorded. A Table's own lines count when it shows them, not when they are sent.", "", { tabs: folders });
    if (!st.data) return top + tabs + `<section class="card">${st.err ? `<p class="dr-err">${e(st.err)}</p><button type="button" data-dr="refresh">Try again</button>` : '<p class="muted">Reading the results…</p>'}</section>`;
    return `<div id="dr" class="${st.quiet ? "quiet" : ""}">${CLIPS}${top}${tabs}
      <div class="dr-top"><div class="dr-seg" role="group" aria-label="Count">${MEASURES.map(([id, n]) => `<button type="button" data-dr="measure" data-v="${id}" class="${st.measure === id ? "on" : ""}" aria-pressed="${st.measure === id}">${n}</button>`).join("")}</div>
        <span class="muted small">${st.sample ? "Invented campaign" : "Counting since " + e(String(st.data.since).slice(0, 16))}</span>
        <button type="button" class="dr-mini" data-dr="refresh">${st.loading ? "Refreshing…" : "Refresh"}</button>
        <button type="button" class="dr-mini sample${st.sample ? " on" : ""}" data-dr="sample">${st.sample ? "Back to real data" : "Preview with sample data"}</button></div>
      ${st.sample ? '<div class="dr-sample" role="status"><b>Sample data.</b> Invented in this browser to show the charts. None of it happened and none of it is saved.</div>' : ""}
      ${st.err ? `<p class="dr-err">${e(st.err)}</p>` : ""}${filters()}${roster()}${spotlight()}
      <div id="dr-body">${body()}</div></div>`;
  }
  function countUp() {
    if (st.quiet || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    main.querySelectorAll("[data-count]").forEach(el => {
      const to = Number(el.dataset.count), t0 = performance.now();
      const step = t => { const p = Math.min(1, (t - t0) / 900); el.textContent = num(to * (1 - Math.pow(1 - p, 3))); if (p < 1) requestAnimationFrame(step); };
      el.textContent = "0";
      requestAnimationFrame(step);
    });
  }
  /* Redraws in place. quiet: no motion (only the table or a card changed, so the charts hold still). */
  function redraw(quiet) {
    if (!here()) return;
    raceStop(); hideTip();
    st.quiet = !!quiet;
    const y = window.scrollY, active = document.activeElement && document.activeElement.id;
    const strip = main.querySelector(".dr-roster"), along = strip ? strip.scrollLeft : 0;
    main.innerHTML = render();
    const next = main.querySelector(".dr-roster");
    if (next) next.scrollLeft = along;
    window.scrollTo(0, y);
    if (active === "dr-q") { const q = document.getElementById("dr-q"); q.focus(); q.setSelectionRange(q.value.length, q.value.length); }
    after();
  }
  function after() { raceDraw(); countUp(); }

  /* ------------------------------------------------------------ tooltip -- */
  const box = document.createElement("div");
  box.id = "dr-tip"; box.hidden = true; box.setAttribute("role", "tooltip");
  document.body.appendChild(box);
  function showTip(el, x, y) {
    const parts = el.dataset.tip.split("|");
    const who = parts.flatMap(p => p.split(/ › | → | · |: |, /)).find(s => person(s));
    box.innerHTML = `${who ? avatar(who, "big") : ""}<div><b>${e(parts[0])}</b>${parts.slice(1).map(p => `<span>${e(p)}</span>`).join("")}</div>`;
    box.hidden = false;
    const w = box.offsetWidth, h = box.offsetHeight;
    box.style.left = Math.max(6, Math.min(x + 14, window.innerWidth - w - 8)) + "px";
    box.style.top = (y + h + 24 > window.innerHeight ? y - h - 12 : y + 16) + "px";
  }
  function hideTip() { box.hidden = true; }
  main.addEventListener("pointermove", ev => {
    if (!here()) return;
    const t = ev.target.closest("[data-tip]");
    if (t) showTip(t, ev.clientX, ev.clientY); else hideTip();
  });
  main.addEventListener("pointerleave", hideTip);
  main.addEventListener("focusin", ev => {
    const t = here() && ev.target.closest("[data-tip]");
    if (t) { const r = t.getBoundingClientRect(); showTip(t, r.left + r.width / 2, r.top + r.height / 2); }
  });
  main.addEventListener("focusout", hideTip);
  /* Scrolling drops a pointer's tooltip. Focusing a mark scrolls to it, so a focused mark keeps its own. */
  window.addEventListener("scroll", () => {
    const t = here() && document.activeElement && document.activeElement.closest("#dr [data-tip]");
    if (!t) return hideTip();
    const r = t.getBoundingClientRect();
    showTip(t, r.left + r.width / 2, r.top + r.height / 2);
  }, { passive: true });

  /* ------------------------------------------------------------- events -- */
  function pick(spec) {
    const at = spec.indexOf("="), dim = spec.slice(0, at), v = spec.slice(at + 1);
    st.page = 0;
    if (dim === "line") { st.f.q = v; st.view = "table"; }
    else if (dim === "bank") { st.f.bank = st.f.bank === v ? "" : v; if (st.f.bank) st.view = "table"; }
    else st.f[dim] = st.f[dim] === v ? BLANK()[dim] : v;
    redraw();
  }
  main.addEventListener("click", ev => {
    if (!here()) return;
    const t = ev.target.closest("[data-dr]");
    if (!t) { const p = ev.target.closest("[data-pick]"); if (p && p.dataset.pick) pick(p.dataset.pick); return; }
    const a = t.dataset.dr, v = t.dataset.v;
    if (a === "view") { st.view = v; st.page = 0; redraw(); }
    else if (a === "measure") { st.measure = v; redraw(); }
    else if (a === "reset") { st.f = BLANK(); st.page = 0; redraw(); }
    else if (a === "refresh") load();
    else if (a === "play") racePlay();
    else if (a === "csv") download();
    else if (a === "data") { if (st.open.has(v)) st.open.delete(v); else st.open.add(v); redraw(true); }
    else if (a === "page") { st.page += Number(v); redraw(true); }
    else if (a === "sort") { st.sort = [v, st.sort[0] === v ? -st.sort[1] : ["d", "h", "total", "last", "rec", "n"].includes(v) ? -1 : 1]; st.page = 0; redraw(true); }
    else if (a === "sample") {
      if (!st.real) return;
      st.sample = !st.sample; st.data = st.sample ? invent(st.real) : st.real; st.f = BLANK(); st.page = 0; redraw();
    }
  });
  main.addEventListener("keydown", ev => {
    if (!here() || (ev.key !== "Enter" && ev.key !== " ")) return;
    const p = ev.target.closest("[data-pick]");
    if (p && p.dataset.pick && !ev.target.matches("button")) { ev.preventDefault(); pick(p.dataset.pick); }
  });
  main.addEventListener("change", ev => {
    if (!here()) return;
    const k = ev.target.dataset && ev.target.dataset.drf;
    if (k) { st.f[k] = ev.target.value; st.page = 0; redraw(); }
  });
  let typing = 0;
  main.addEventListener("input", ev => {
    if (!here()) return;
    if (ev.target.id === "dr-scrub") { raceStop(); st.race.at = Number(ev.target.value); raceDraw(); }
    if (ev.target.id === "dr-q") { st.f.q = ev.target.value; st.page = 0; clearTimeout(typing); typing = setTimeout(() => redraw(true), 300); }
  });

  /* admin.js calls enter() on every draw of this section: fetch only on arriving. */
  let fresh = false;
  // Needs Attention opens the table already filtered: {mark} or {outcome}, with kind "" for every kind of line.
  function show(want) {
    st.f = Object.assign(BLANK(), want); st.view = "table"; st.page = 0; st.sample = false; st.data = st.real;
  }
  window.SeaTraderDialogue = {
    render, show,
    enter: () => { after(); if (fresh) return; fresh = true; load(); },
    leave: () => { fresh = false; raceStop(); hideTip(); clearTimeout(typing); },
  };
})();
