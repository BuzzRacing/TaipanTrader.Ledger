/* The Voyage Chronicle: a finished game told as a long, moving page (design/voyage-chronicle-plan.md).

   /chronicle?house=<seat id>      the game just ended (GET /api/chronicle, chronicle.py)
   /chronicle?game=<game id>       any finished game, for a signed-in admin
   /chronicle?voyage=<key>         a finished voyage opened from the Harbor Clock on /stats (harbor_clock.py)

   A chapter with nothing to tell is left out. A chapter's persona slot names one persona and one chronicle-* tag
   (SLOTS): only that persona's pictures and clips carrying the tag in the Media Library are shown, a different
   one each time; with none tagged, the panel shows a port instead. Charts: dialogue-charts.js and chart.js. */
"use strict";

(() => {
  const SLOTS = {
    breath: ["narrator", "chronicle-breath"], race: ["bookmaker", "chronicle-race"], golden: ["comprador", "chronicle-golden"],
    night: ["lender", "chronicle-night"], guns: ["bosun", "chronicle-guns"], crown: ["customs", "chronicle-crown"],
    beat_start: ["lender", "chronicle-beat-purse"], beat_debt_free: ["banker", "chronicle-beat-debt"],
    beat_night: ["narrator", "chronicle-beat-night"], beat_sale: ["comprador", "chronicle-beat-sale"],
    beat_peak: ["bookmaker", "chronicle-beat-crest"], beat_end: ["taxlady", "chronicle-beat-home"],
  };
  /* The side of the page each chapter's woman stands on. Fixed, because her voyage-end pictures are painted facing
     inward towards the words (tools/queue_voyage_end_pictures.py SIDES). The fortune moments stand on the right. */
  const SIDES = { breath: "left", race: "right", golden: "left", night: "right", guns: "left", crown: "right" };
  const CREAM = new Set(["breath", "race", "golden", "guns", "crown"]);
  const NIGHT_SCENE = { typhoon: "typhoon", storm: "storm", wreck: "wreck", seized: "seizure", robbed: "robbery", battle: "pirates", plundered: "pirates", sunk_cargo: "storm", ship_lost: "wreck" };
  const MEDAL = { golden_sale: "⚖︎", sea_wolf: "⚔︎", sharp_eye: "◉", far_sailed: "⚓︎", weathered: "☂︎", hard_luck: "☠︎" };
  const CLS = ["c4", "c2", "c3", "c1", "c5", "c0"];
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const root = document.getElementById("vc"), tipEl = document.getElementById("dr-tip");
  const params = new URLSearchParams(location.search);
  const C = DCharts;
  const $ = (s, r = root) => r.querySelector(s), $$ = (s, r = root) => [...r.querySelectorAll(s)];

  let info = null, D = null, book = null, H = null;
  let charts = [], watchers = [], fortune = null, raceTimer = 0;

  /* ------------------------------------------------------------- words and figures -- */
  const num = n => Math.round(Number(n) || 0).toLocaleString("en-US");
  function short(n) {
    const v = Math.abs(Number(n) || 0), sign = n < 0 && v >= .5 ? "-" : "";
    const f = (x, s) => sign + CUR + String(x >= 100 ? Math.round(x) : x >= 10 ? x.toFixed(1) : x.toFixed(2)).replace(/\.0+$|(\.\d*[1-9])0+$/, "$1") + s;
    return v >= 1e9 ? f(v / 1e9, "B") : v >= 1e6 ? f(v / 1e6, "M") : v >= 1e4 ? f(v / 1e3, "K") : sign + CUR + num(v);
  }
  const port = k => (D.ports[k] && D.ports[k].name) || k || "";
  const good = k => (D.goods[k] && D.goods[k].name) || k || "";
  const silver = draw => C.using(short, draw);

  /* ------------------------------------------------------------- pictures -- */
  function portArt(k) {
    const item = Media.choose("port", k, "banner", { mode: "fixed", strict: true });
    return item ? item.u : ((D.graphics || {}).ports || {})[k] || "";
  }
  function cargoArt(k) {
    const item = Media.choose("cargo", k, "icon", { mode: "fixed", strict: true });
    return item ? item.u : ((D.graphics || {}).goods || {})[k] || "";
  }
  /* A slot's tagged pictures; once it has voyage-end ones, only those. */
  function tagged(slot) {
    const all = Media.tagged("persona", SLOTS[slot][0], SLOTS[slot][1]);
    const end = all.filter(i => i.g.includes("voyage-end"));
    return end.length ? end : all;
  }
  /* A new pick from a slot's tagged pictures, never the one now showing. */
  function deal(slot, old) {
    const list = tagged(slot);
    const item = Media.pickFace(list, SLOTS[slot][0], { profile: true, avoid: old && old.dataset.mid });
    if (!item) return null;
    const box = document.createElement("div");
    box.innerHTML = Media.faceMarkup(item, old ? old.className : "", `data-mid="${esc(item.id)}"`);
    const el = box.firstElementChild;
    if (el.tagName === "VIDEO") { el.muted = true; if (reduced) el.removeAttribute("autoplay"); }
    if (old) old.replaceWith(el);
    return el;
  }
  function caption(cid) {
    const c = ((info.voice || {}).cast || {})[cid];
    return c ? `<figcaption>${esc(c.name)}<small>${esc(c.title)}</small></figcaption>` : "";
  }

  /* ------------------------------------------------------------- what the women say -- */
  const castName = cid => (((info.voice || {}).cast || {})[cid] || {}).name || "";
  /* One line from the bank chron.say.<place>.<mood> (chronicle_text.py): the same one each time this house is
     read. The mood must be earned by the figures, because the line says what happened. */
  function line(bank) {
    const prefix = `chron.say.${bank}.`;
    const keys = Object.keys(T).filter(key => key.startsWith(prefix) && /^\d+$/.test(key.slice(prefix.length)) && String(T[key] || "").trim())
      .sort((a, b) => Number(a.slice(prefix.length)) - Number(b.slice(prefix.length)));
    if (!keys.length) return "";
    let n = 0;
    for (const c of book.game + H.id + bank) n = (n * 31 + c.charCodeAt(0)) >>> 0;
    return keys[(n >>> 3) % keys.length];
  }
  function said(bank, who, fields) {
    const key = line(bank);
    return key ? `<figure class="vc-said" data-rv><blockquote>“${te(key, fields)}”</blockquote><figcaption>${esc(castName(who))}</figcaption></figure>` : "";
  }
  const MOOD = {
    breath: () => H.breath.worth <= H.breath.start ? "thin" : H.climb.ranks.filter(r => r.reached).length * 2 >= H.climb.ranks.length ? "rich" : "up",
    race: () => H.place === 1 ? "first" : H.place >= book.compare.length ? "last" : "mid",
    night: () => H.night.recovered != null ? "back" : H.night.after != null && H.night.after < H.night.before ? "never" : "any",
    guns: () => H.guns.won * 2 >= H.guns.count ? "good" : "rough",
    crown: () => {
      const paid = key => H.crown.costs.some(c => c.key === key && c.value > 0);
      return H.crown.desk.caught || paid("seized") ? "caught" : H.crown.desk.visits || paid("customs") ? "clean" : "unseen";
    },
    close: () => book.compare.length < 2 ? "alone" : H.place === 1 ? "first" : "other",
  };

  /* ------------------------------------------------------------- panels -- */
  let ports = [], portAt = 0;
  function nextPort() { return ports[portAt++ % ports.length]; }
  function bg(url, now) { return url ? `<div class="vc-bg"><div><img src="${esc(url)}" alt=""${now ? "" : ' loading="lazy"'}></div></div>` : ""; }
  /* One chapter: a persona panel when its slot has a tagged picture, else a port panel. */
  function panel(id, title, body, o) {
    o = o || {};
    const head = `<p class="vc-kicker" data-rv>${te("chron.chapter", { n: o.n })}</p><h2 class="vc-h" data-rv>${title}</h2>`;
    const slot = SLOTS[id] && tagged(id).length ? id : null;
    if (slot) {
      const where = "vc-" + SIDES[id];
      const night = id === "night" ? bg(o.scene) + '<div class="vc-flash"></div>' : "";
      return `<section class="vc-sec vc-soul ${where}${id === "night" ? " vc-night" : CREAM.has(id) ? " vc-cream" : ""}" id="vc-${id}" data-ch="${title}">${night}
        <figure class="vc-persona" data-slot="${slot}"><div></div>${caption(SLOTS[slot][0])}</figure>
        <div class="vc-wrap"><div class="vc-copy">${head}${body}</div></div></section>`;
    }
    if (id === "night" && o.scene) {
      return `<section class="vc-sec vc-night" id="vc-${id}" data-ch="${title}">${bg(o.scene)}<div class="vc-flash"></div><div class="vc-wrap">${head}${body}</div></section>`;
    }
    const p = nextPort();
    return `<section class="vc-sec" id="vc-${id}" data-ch="${title}">${bg(portArt(p))}<span class="vc-portname">${esc(port(p))}</span><div class="vc-wrap">${head}${body}</div></section>`;
  }
  /* A chart's place on the page; drawn at once, played whenever it comes into view. */
  function chart(draw, cls) { charts.push(draw); return `<div class="vc-chart${cls ? " " + cls : ""}" data-c="${charts.length - 1}"></div>`; }
  const card = (title, sub, inner) => `<div class="vc-card" data-rv><h3>${title}</h3>${sub ? `<p>${sub}</p>` : ""}${inner}</div>`;
  const two = (...cards) => { const list = cards.filter(Boolean); return list.length > 1 ? `<div class="vc-two">${list.join("")}</div>` : list.join(""); };
  const legend = rows => `<ul class="dr-legend">${rows.map(([cls, name]) => `<li><i style="--k:var(--${cls})"></i>${esc(name)}</li>`).join("")}</ul>`;
  const counter = (n, money_) => `<b data-count="${Number(n) || 0}"${money_ ? ' data-fmt="money"' : ""}>${money_ ? esc(short(n)) : num(n)}</b>`;

  /* The worth figures to rule across a chart: nothing first, and none close enough to write over another. */
  const apart = (values, y) => values.reduce((kept, v) => kept.some(k => Math.abs(y(k) - y(v)) < 15) ? kept : kept.concat(v), []);

  /* Worth over time, which may dip below nothing. series: [{values, cls}]; marks: [{i, cls, tip}] on the first. */
  function worthChart(labels, series, marks, w) {
    const W = w || 620, Ht = 240, L = 62, R = 14, T = 12, B = 26;
    const all = series.flatMap(s => s.values), lo = Math.min(0, ...all), hi = Math.max(1, ...all);
    const x = i => L + (W - L - R) * (labels.length < 2 ? .5 : i / (labels.length - 1)), y = v => T + (Ht - T - B) * (1 - (v - lo) / (hi - lo));
    const lines = apart([0, hi, lo, lo + (hi - lo) / 3, lo + 2 * (hi - lo) / 3], y);
    const grid = lines.map(v => `<line class="${v ? "grid" : "axis"}" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text class="tick" x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${esc(short(v))}</text>`).join("");
    const every = Math.max(1, Math.ceil(labels.length / 5));
    const foot = labels.map((l, i) => i % every ? "" : `<text class="tick" x="${x(i)}" y="${Ht - 6}" text-anchor="${i ? "middle" : "start"}">${esc(l)}</text>`).join("");
    const paths = series.map(s => `<path class="${s.cls} trace a-draw" pathLength="1" d="${s.values.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join("")}"/>`).join("");
    const dots = (marks || []).map(m => `<circle class="${m.cls} ring a-pop" style="--d:1600ms" cx="${x(m.i)}" cy="${y(series[0].values[m.i])}" r="7" data-tip="${esc(m.tip)}"/>`).join("");
    const slot = (W - L - R) / Math.max(1, labels.length - 1);
    const hits = labels.map((l, i) => `<g class="cross" data-tip="${esc([l].concat(series.map(s => (s.name ? s.name + ": " : "") + short(s.values[i]))).join("|"))}"><rect class="hit" x="${x(i) - slot / 2}" y="${T}" width="${slot}" height="${Ht - T - B}"/><line x1="${x(i)}" x2="${x(i)}" y1="${T}" y2="${Ht - B}"/></g>`).join("");
    return `<svg class="dc" viewBox="0 0 ${W} ${Ht}" role="img">${grid}${foot}${paths}${hits}${dots}</svg>`;
  }

  /* ------------------------------------------------------------- chapters -- */
  const CHAPTERS = {
    breath() {
      const b = H.breath;
      const dials = [b.win_rate != null && C.dial(b.win_rate, t("chron.win_rate"), num(b.trades)),
        b.score != null && C.dial(b.score / 100, t("chron.score"), t("chron.of", { n: b.score, total: 100 })),
        b.battles && C.dial(b.won / b.battles, t("chron.won_share"), t("chron.of", { n: b.won, total: b.battles }))].filter(Boolean);
      return [te("chron.breath"), `${said("breath." + MOOD.breath(), "narrator")}<div class="vc-breath" data-rv>${["months", "voyages", "ports", "trades"].map(k => `<div>${counter(b[k])}<small>${te("chron." + k)}</small></div>`).join("")}</div>
        <div class="vc-turned" data-rv><span><small>${te("chron.start")}</small>${esc(short(b.start))}</span><span class="arrow">→</span><span class="to"><small>${te("chron.worth")}</small>${counter(b.worth, true)}</span></div>
        ${dials.length ? chart(() => `<div class="dr-dials">${dials.join("")}</div>`) : ""}`];
    },
    race() {
      const r = book.race;
      if (!r || r.turns.length < 2) return null;
      const cls = i => CLS[i % CLS.length];
      return [te("chron.race"), `${said("race." + MOOD.race(), "bookmaker")}<div class="vc-card" data-rv id="vc-racecard"><div class="vc-racebar"><button type="button" class="vc-btn" id="vc-play">${te("chron.play")}</button>
          <input type="range" id="vc-scrub" min="0" max="${r.turns.length - 1}" value="0" aria-label="${te("chron.month")}"><b id="vc-racedate"></b></div>
          <div class="vc-lanes" style="height:${r.houses.length * 54}px">${r.houses.map((h, i) => `<div class="vc-lane" data-tip="${esc(h.firm)}"><span class="face">${houseMark(h)}</span><span class="name">${esc(h.firm)}</span><span class="track"><i style="background:var(--${cls(i)})"></i></span><b></b></div>`).join("")}</div></div>
        ${card(te("chron.race_chart"), "", chart(w => worthChart(r.dates, r.houses.map((h, i) => ({ values: h.worth, cls: cls(i), name: h.firm })), [], w)) + legend(r.houses.map((h, i) => [cls(i), h.firm])))}`];
    },
    passages() {
      const p = H.passages;
      if (!p) return null;
      const L = book.periods.labels;
      const map = () => {
        const at = k => D.ports[k];
        const runs = p.runs.filter(r => at(r.from) && at(r.to)).map((r, i) => {
          const a = at(r.from), b = at(r.to), mx = (a.x + b.x) / 2 + (b.y - a.y) * .16, my = (a.y + b.y) / 2 - (b.x - a.x) * .16;
          return `<path class="run${i ? "" : " top"} a-draw" pathLength="1" style="--d:${i * 180}ms" stroke-width="${1.5 + 9 * r.count / p.runs[0].count}" d="M${a.x} ${a.y}Q${mx} ${my} ${b.x} ${b.y}" data-tip="${esc(t("chron.route", { from: port(r.from), to: port(r.to) }) + "|" + t("chron.times", { n: r.count }))}"/>`;
        }).join("");
        const rings = p.ports.filter(r => at(r.port)).map((r, i) => `<circle class="calls a-pop" style="--d:${600 + i * 90}ms" cx="${at(r.port).x}" cy="${at(r.port).y}" r="${14 + 22 * r.calls / p.ports[0].calls}" data-tip="${esc(port(r.port) + "|" + t("chron.calls", { n: r.calls }))}"/>`).join("");
        const svg = Chart.svg({ data: D, players: [], crackdown: [], hideWeather: true, hideRose: Boolean(D.graphics.chart_bg) }), cut = svg.indexOf('<g class="port');
        return svg.slice(0, cut) + runs + rings + svg.slice(cut);
      };
      const weather = p.storms + p.typhoons ? card(te("chron.weather"), te("chron.weather_sub", { storms: num(p.storms), typhoons: num(p.typhoons) }),
        chart(() => C.columns(L.map((label, i) => ({ label, values: [p.weather.storm[i], p.weather.typhoon[i]] })), [{ name: t("chron.storms"), cls: "c1" }, { name: t("chron.typhoons"), cls: "c2" }], { w: 460, h: 200 }))) : "";
      const runs = p.runs.length ? card(te("chron.runs"), te("chron.runs_sub"), chart(() => C.bars(p.runs.slice(0, 6).map(r => ({ label: t("chron.route", { from: port(r.from), to: port(r.to) }), values: [r.count] })), [{ name: "", cls: "c4" }], { lollipop: true, left: 160, w: 460, row: 30 }))) : "";
      const heat = L.length > 1 ? card(te("chron.heat"), te("chron.heat_sub"), chart(w => C.heatmap(p.ports.map(r => ({ label: port(r.port) })), L.map(label => ({ label })), (r, c) => p.heat[p.ports[r].port][c], { cell: 26, write: L.length <= 26, left: 100, w: Math.max(560, w) }))) : "";
      return [te("chron.passages"), `<p class="vc-lede" data-rv>${te("chron.passages_lede", { n: num(p.voyages) })}</p>
        ${card(te("chron.chart"), te("chron.chart_sub"), chart(map, "vc-map"))}${two(runs, weather)}${heat}`];
    },
    golden() {
      const g = H.golden;
      if (!g) return null;
      const s = g.sale, art = cargoArt(s.good);
      const sub = s.pct != null ? te("chron.profit_pct", { pct: Math.round(s.pct * 100) + "%" }) : te("chron.profit");
      const at = turn => g.prices.findIndex(p => p[0] === turn);
      const marks = [{ i: at(s.turn), cls: "c3", tip: t("chron.sold") + "|" + s.date }];
      if (g.bought && g.bought.port === s.port && at(g.bought.turn) >= 0) marks.push({ i: at(g.bought.turn), cls: "c2", tip: t("chron.bought") + "|" + g.bought.date });
      const prices = g.prices.length > 1 ? card(te("chron.price", { good: good(s.good), port: port(s.port) }), te("chron.price_sub"),
        chart(w => worthChart(g.prices.map(p => p[1]), [{ values: g.prices.map(p => p[2]), cls: "c4" }], marks.filter(m => m.i >= 0), w))
        + legend([["c3", t("chron.sold")]].concat(marks.length > 1 ? [["c2", t("chron.bought")]] : []))) : "";
      return [te("chron.golden"), `<div class="vc-cargo" data-rv>${art ? `<img src="${esc(art)}" alt="">` : "<span></span>"}<div class="vc-profit">
          <p class="line">${te("chron.golden_line", { qty: num(s.qty), good: good(s.good), port: port(s.port), date: s.date })}</p>${counter(s.profit, true)}<span>${sub}</span>
          ${g.bought ? `<p>${te("chron.bought_in", { port: port(g.bought.port), date: g.bought.date, unit: money(g.bought.unit) })}</p>` : ""}</div></div>${said("golden.any", "comprador", { good: good(s.good), port: port(s.port) })}${prices}`];
    },
    purse() {
      const paid = ((H.purse || {}).cargo || []).filter(c => c.profit > 0);
      if (!paid.length) return null;
      const slices = paid.slice(0, 5).map((c, i) => ({ label: good(c.good), value: c.profit, cls: CLS[i] }));
      const flows = (H.purse.flows || []).slice(0, 12);
      const sankey = w => {
        const goods = [...new Set(flows.map(f => f.good))], towns = [...new Set(flows.map(f => f.port))];
        return silver(() => C.sankey([goods.map((g, i) => ({ id: "g" + g, name: good(g), cls: CLS[i % CLS.length] })), towns.map(p => ({ id: "p" + p, name: port(p), cls: "c5" }))],
          flows.map(f => ({ from: "g" + f.good, to: "p" + f.port, value: f.profit })), { h: 380, w: Math.max(620, w), unit: t("chron.profit_word") }));
      };
      return [te("chron.purse"), `${two(card(te("chron.donut"), te("chron.donut_sub"), chart(() => silver(() => C.donut(slices, { unit: "" })))),
        card(te("chron.league"), te("chron.league_sub"), chart(() => silver(() => C.columns(paid.slice(0, 6).map(c => ({ label: good(c.good), values: [c.profit], tip: [short(c.profit)] })), [{ name: "", cls: "c4" }], { w: 520, h: 250 })))))}
        ${flows.length ? card(te("chron.flow"), te("chron.flow_sub"), chart(sankey)) : ""}`];
    },
    night() {
      const n = H.night;
      if (!n) return null;
      const back = n.recovered != null ? te(n.recovered === 1 ? "chron.recovered_one" : "chron.recovered", { n: num(n.recovered) })
        : n.after != null && n.before != null && n.after < n.before ? te("chron.never_back") : "";
      const tiles = [`<div><small>${te("chron.lost")}</small>${counter(n.cost, true)}</div>`,
        `<div><small>${te("chron.ships_lost")}</small><b>${n.ships.length ? num(n.ships.length) : te("chron.none_lost")}</b><span>${esc(n.ships.map(s => s.name).filter(Boolean).join(", "))}</span></div>`,
        n.before != null && n.after != null ? `<div><small>${te("chron.worth_month")}</small><b>${esc(short(n.after))}</b><span>${te("chron.from_to", { before: short(n.before), after: short(n.after) })}</span></div>` : ""].join("");
      const i = n.series.findIndex(r => r[0] === n.turn);
      return [te("chron.night"), `<p class="vc-date" data-rv>${esc(n.date)}</p><p class="vc-lede" data-rv>${te("chron.night." + n.kind)} ${n.port ? te("chron.night_port", { port: port(n.port) }) : ""} ${back}</p>
        <div class="vc-toll" data-rv>${tiles}</div>
        ${n.series.length > 1 ? card(te("chron.fall"), te("chron.fall_sub"), chart(w => worthChart(n.series.map(r => r[1]), [{ values: n.series.map(r => r[2]), cls: "c2" }], i >= 0 ? [{ i, cls: "c2", tip: n.date }] : [], w))) : ""}${said("night." + MOOD.night(), "lender")}`,
        { scene: (() => { const item = Media.choose("scene", NIGHT_SCENE[n.kind] || "storm", "event", { mode: "fixed" }); return item ? item.u : portArt(n.port || H.home || ports[0]); })() }];
    },
    climb() {
      const c = H.climb;
      const reached = c.ranks.filter(r => r.reached).length;
      const rungs = c.ranks.map((r, i) => {
        // below the highest rank held, an unreached rank was simply never held (a house that never was a Debtor)
        const under = !r.reached && i < c.ranks.findIndex(x => x.id === c.top);
        return `<div class="vc-rung${r.reached ? "" : " ahead"}${r.id === c.top ? " top" : ""}" style="--i:${i}"><img src="${esc(Ranks.url(r.id))}" alt="" loading="lazy"><b>${esc(r.title)}</b><small>${r.reached ? esc(r.reached) : under ? te("chron.passed") : te("chron.ahead", { worth: short(r.worth) })}</small></div>`;
      }).join("");
      const months = card(te("chron.rank_months"), te("chron.rank_months_sub"), chart(() => C.bars(c.ranks.map(r => ({ label: r.title, values: [r.months], note: r.months ? num(r.months) : t("chron.not_yet") })), [{ name: "", cls: "c4" }], { left: 170, w: 500, row: 23 })));
      const fleet = c.fleet.length ? card(te("chron.fleet"), te("chron.fleet_sub"), chart(() => C.columns(c.fleet.map(f => ({ label: f.label, values: [f.ships, f.hold / 100], tip: [`${t("chron.ships")}: ${num(f.ships)}`, `${t("chron.hold")}: ${num(f.hold / 100)}`] })), [{ name: t("chron.ships"), cls: "c1" }, { name: t("chron.hold"), cls: "c4" }], { w: 500, h: 240 })) + legend([["c1", t("chron.ships")], ["c4", t("chron.hold")]])) : "";
      return [te("chron.climb"), `<p class="vc-lede" data-rv>${te("chron.climb_lede", { n: reached, total: c.ranks.length })}</p><div class="vc-ladder">${rungs}</div>${two(months, fleet)}`];
    },
    guns() {
      const g = H.guns;
      if (!g) return null;
      const ends = Object.entries(g.outcomes).sort((a, b) => b[1] - a[1]);
      const slices = ends.slice(0, 6).map(([k, v], i) => ({ label: t("chron.result." + k), value: v, cls: k === "won" ? "c3" : ["c4", "c2", "c1", "c5", "c0", "c4"][i] }));
      const gunnery = g.accuracy != null ? card(te("chron.gunnery"), te("chron.sunk", { n: num(g.sunk) }), chart(() => `<div class="dr-dials">${C.dial(g.accuracy, t("chron.shots"), t("chron.booty") + " " + short(g.booty))}</div>`)) : "";
      const points = g.fights.map(f => ({ x: f.count || 0, y: f.booty || 0, r: 5 + 9 * Math.sqrt((f.sunk || 0) / Math.max(1, ...g.fights.map(x => x.sunk || 0))), cls: f.lord ? "c2" : "c1", tip: [t(f.lord ? "chron.war_fleet" : "chron.pirates") + " · " + f.date, t("chron.result." + f.result), t("chron.faced") + ": " + num(f.count), t("chron.prize") + ": " + short(f.booty), t("chron.sunk", { n: num(f.sunk) })] }));
      const scatter = card(te("chron.every_fight"), te("chron.every_fight_sub"), chart(w => silver(() => C.scatter(points, { x: t("chron.faced"), y: t("chron.prize"), h: 300, w, ymax: Math.max(1, ...points.map(p => p.y)) }))) + legend([["c1", t("chron.pirates")], ["c2", t("chron.war_fleet")]]));
      return [te("chron.guns"), `${said("guns." + MOOD.guns(), "bosun")}${two(card(te("chron.battles", { n: num(g.count) }), te("chron.battles_sub"), chart(() => C.donut(slices, { unit: "" }))), gunnery)}${scatter}`];
    },
    trade() {
      const tr = H.trade;
      if (!tr) return null;
      const L = book.periods.labels;
      const wins = card(te("chron.wins"), "", chart(() => C.columns(L.map((label, i) => ({ label, values: [tr.wins[i], tr.losses[i]] })), [{ name: t("chron.won_sales"), cls: "c3" }, { name: t("chron.lost_sales"), cls: "c2" }], { w: 520, h: 240 })) + legend([["c3", t("chron.won_sales")], ["c2", t("chron.lost_sales")]]));
      const mine = tr.spread.filter(v => v > 0), theirs = (tr.rivals || []).filter(v => v > 0);
      const spread = mine.length > 1 ? card(te("chron.spread"), te("chron.spread_sub"), chart(() => silver(() => C.density([{ name: t("chron.you"), cls: "c4", values: mine }].concat(theirs.length > 1 ? [{ name: t("chron.rivals"), cls: "c1", values: theirs }] : []), { x: t("chron.spread_axis"), h: 240, count: t("chron.sales") })))
        + legend([["c4", t("chron.you")]].concat(theirs.length > 1 ? [["c1", t("chron.rivals")]] : []))) : "";
      const flows = (H.purse || {}).flows || [];
      const rings = () => {
        const by = {};
        flows.forEach(f => (by[f.good] = by[f.good] || []).push({ name: port(f.port), value: f.profit }));
        return silver(() => C.sunburst({ name: "", children: Object.entries(by).map(([g, kids], i) => ({ name: good(g), cls: CLS[i % CLS.length], children: kids })) }, { unit: "" }));
      };
      return [te("chron.trade"), `${two(wins, spread)}${flows.length ? card(te("chron.rings"), te("chron.rings_sub"), `<div style="max-width:520px;margin:auto">${chart(rings)}</div>`) : ""}`];
    },
    crown() {
      const c = H.crown;
      if (!c) return null;
      const income = c.gain + c.income.reduce((a, s) => a + s.value, 0);
      const costs = c.costs.slice().sort((a, b) => b.value - a.value);
      // A waterfall only reads when there is something to take from and something left over.
      const water = income > 0 && c.kept > 0 && costs.length ? w => silver(() => C.waterfall([{ label: t("chron.gross"), value: income, cls: "c4", total: true }]
        .concat(costs.map(s => ({ label: t("chron.cost." + s.key), value: s.value, cls: "c2" })), [{ label: t("chron.kept"), value: c.kept, cls: "c3", total: true }]), { w: Math.max(560, w), h: 280, unit: "" })) : null;
      const sources = [{ label: t("chron.gain"), value: c.gain }].concat(c.income.map(s => ({ label: t("chron.income." + s.key), value: s.value }))).filter(s => s.value > 0);
      const bars = (rows, cls) => w => silver(() => C.bars(rows.map(r => ({ label: r.label, values: [r.value], note: short(r.value), tip: [short(r.value)] })), [{ name: "", cls }], { left: 150, row: 28, w }));
      return [te("chron.crown"), `<div class="vc-turned" data-rv><span class="to"><small>${te("chron.kept")}</small>${counter(c.kept, true)}</span></div>
        ${said("crown." + MOOD.crown(), "customs")}
        ${water ? card(te("chron.water"), te("chron.water_sub"), chart(water))
          : sources.length ? card(te("chron.water"), te("chron.water_sub"), chart(bars(sources, "c4"))) : ""}
        ${costs.length ? card(te("chron.takers"), c.desk.visits ? te("chron.desk", { n: num(c.desk.visits), caught: num(c.desk.caught) }) : "", chart(bars(costs.map(s => ({ label: t("chron.cost." + s.key), value: s.value })), "c2"))) : ""}`];
    },
    honours() {
      const of = id => book.compare.find(h => h.id === id) || {};
      const shot = (key, role) => { const item = Media.choose("scene", key, role || "event", { mode: "fixed" }); return item && item.t === "image" ? item.u : ""; };
      const art = o => {
        const won = book.houses.find(h => h.id === o.id) || H, sale = (won.golden || {}).sale;
        const pick = {
          golden_sale: () => (sale && cargoArt(sale.good)) || shot("market"),
          sea_wolf: () => shot("seafight_pirates", "victory") || shot("victory") || shot("pirates"),
          sharp_eye: () => shot("market"),
          far_sailed: () => shot("voyage"),
          weathered: () => shot("typhoon") || shot("storm"),
          hard_luck: () => shot("wreck") || shot("robbery"),
        }[o.key];
        return (pick && pick()) || portArt(won.home || ports[0]);
      };
      const medals = book.honours.map(o => {
        const value = /golden_sale|hard_luck/.test(o.key) ? short(o.value) : num(o.value);
        return `<figure class="vc-medal${o.id === H.id ? " won" : ""}" data-rv><img src="${esc(art(o))}" alt="" loading="lazy"><figcaption><i aria-hidden="true">${MEDAL[o.key] || "✦"}</i><b>${te("fin.h." + o.key)}</b><span>${esc(of(o.id).firm || "")}</span><small>${te("fin.h." + o.key + ".d", { value })}</small></figcaption></figure>`;
      }).join("");
      const list = book.compare, cls = i => CLS[i % CLS.length];
      let more = "";
      if (list.length > 1) {
        const compare = card(te("chron.compare"), te("chron.compare_sub"), chart(() => C.columns([["voyages", "chron.voyages"], ["won", "chron.battles_won"], ["storms", "chron.storms"]].map(([k, name]) => ({ label: t(name), values: list.map(h => h[k]) })), list.map((h, i) => ({ name: h.firm, cls: cls(i) })), { w: 520, h: 240 })) + legend(list.map((h, i) => [cls(i), h.firm])));
        const final = card(te("chron.final"), "", chart(() => silver(() => C.bars(list.map((h, i) => ({ label: h.firm, values: [Math.max(0, h.worth)], note: short(h.worth), tip: [short(h.worth)] })), [{ name: "", cls: "c4" }], { left: 150, w: 500, row: 30 }))));
        more = two(compare, final);
      }
      return medals || more ? [te("chron.honours"), `<div class="vc-medals">${medals}</div>${more}`] : null;
    },
  };
  const ORDER = ["breath", "fortune", "race", "passages", "golden", "purse", "night", "climb", "guns", "trade", "crown", "honours"];

  /* ------------------------------------------------------------- cover, fortune, close -- */
  /* The waters the voyage was sailed in (9 Dec 2026), on the cover and the closing poster. */
  function watersChip() {
    const k = book.difficulty;
    return k && typeof Waters !== "undefined" ? Waters.chip(k, ((D.levels || []).find(l => l.key === k) || {}).name || t("waters.short." + k)) : "";
  }
  function cover() {
    const face = Faces.of(H), place = book.compare.length;
    const home = H.home || ports[0];
    const key = (place > 1 ? "chron.cover_span" : "chron.cover_alone") + (H.home ? "_home" : "");
    const span = te(key, { port: port(H.home), first: book.first, last: book.last, place: H.place, n: place });
    return `<section class="vc-sec vc-cover vc-soul vc-right" id="vc-cover" data-ch="${te("chron.title")}">${bg(portArt(home), true)}
      ${face.portrait ? `<figure class="vc-persona"><div><img src="${esc(face.portrait)}" alt="${esc(H.name)}"></div></figure>` : ""}
      <div class="vc-wrap"><p class="vc-eyebrow vc-enter">${te("chron.title")}</p>
        <h1 class="vc-enter" style="--i:1">${te("chron.cover_name", { name: H.name, epithet: t("fin.epithet." + H.epithet) })}</h1>
        <div class="vc-who vc-enter" style="--i:3">${face.crest ? `<img src="${esc(face.crest)}" alt="">` : ""}<div><b>${te("chron.cover_house", { firm: H.firm })}</b>${span}${watersChip() ? `<span class="vc-waters">${watersChip()}</span>` : ""}</div></div></div>
      <div class="vc-cue">${te("chron.scroll")} ⌄</div></section>`;
  }
  function beatWords(b) {
    const s = (H.golden || {}).sale || {};
    return { title: t("chron.beat." + b.kind), text: t("chron.beat." + b.kind + ".d", { worth: short(b.worth), qty: num(s.qty), good: good(s.good), port: port(s.port), profit: short(s.profit) }) };
  }
  function fortuneHtml(n) {
    const f = H.fortune;
    if (f.curve.length < 2) return "";
    const p = nextPort();
    return `<section class="vc-sec vc-fortune" id="vc-fortune" data-ch="${te("chron.fortune")}" style="height:${100 + f.beats.length * 70}vh">${bg(portArt(p))}
      <div class="vc-stick"><div class="vc-col"><div><p class="vc-kicker">${te("chron.chapter", { n })} · ${te("chron.keep")}</p><h2 class="vc-h">${te("chron.fortune")}</h2></div>
        <div class="vc-card vc-plot"><div class="vc-now"><small></small><b></b></div><svg role="img" aria-label="${te("chron.fortune")}"></svg></div></div>
        <div class="vc-beats"><div class="vc-faces"></div><div class="vc-shade"></div><div class="vc-txt"><time></time><h3></h3><p></p><blockquote></blockquote><cite></cite></div></div></div></section>`;
  }
  function startFortune() {
    const sec = $("#vc-fortune");
    if (!sec) return null;
    const { curve, beats } = H.fortune, svg = $("svg", sec), faces = $(".vc-faces", sec);
    const first = curve[0][0], last = curve[curve.length - 1][0], values = curve.map(p => p[1]);
    const lo = Math.min(0, ...values), hi = Math.max(1, ...values);
    // one picture per beat, for the beats whose slot has a tagged picture
    const pics = beats.map(b => { const el = deal("beat_" + b.kind); if (el) faces.append(el); return el; });
    let W = 600, Ht = 400, now = -1;
    const worthAt = turn => { for (let i = 1; i < curve.length; i++) if (turn <= curve[i][0]) { const [a, va] = curve[i - 1], [b, vb] = curve[i]; return va + (vb - va) * (turn - a) / Math.max(1, b - a); } return curve[curve.length - 1][1]; };
    const X = turn => 8 + (turn - first) / Math.max(1, last - first) * (W - 66), Y = v => Ht - 14 - (v - lo) / (hi - lo) * (Ht - 110);
    function build() {
      const box = svg.getBoundingClientRect();
      W = Math.max(260, box.width); Ht = Math.max(180, box.height);
      svg.setAttribute("viewBox", `0 0 ${W} ${Ht}`);
      const path = curve.map(([turn, v], i) => (i ? "L" : "M") + X(turn).toFixed(1) + " " + Y(v).toFixed(1)).join("");
      const marks = apart([0, hi, lo, lo + (hi - lo) / 2], Y);
      svg.innerHTML = `<defs><clipPath id="vc-clip"><rect width="0" height="${Ht}"/></clipPath></defs>
        <g class="g">${marks.map(v => `<line class="${v ? "" : "zero"}" x1="8" x2="${W - 58}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${W - 53}" y="${Y(v) + 4}">${esc(short(v))}</text>`).join("")}</g>
        <g clip-path="url(#vc-clip)"><path class="ln" d="${path}"/></g>
        ${beats.map(b => `<g class="pin"><circle cx="${X(b.turn)}" cy="${Y(b.worth)}" r="6"/></g>`).join("")}<circle class="dot" r="7" fill="#fff3cf" stroke="#7b2428" stroke-width="3"/>`;
    }
    function step() {
      const r = sec.getBoundingClientRect(), k = Math.max(0, Math.min(1, -r.top / Math.max(1, r.height - innerHeight)));
      const turn = first + (last - first) * k, v = worthAt(turn);
      $("#vc-clip rect", sec).setAttribute("width", X(turn) + 2);
      $(".dot", sec).setAttribute("cx", X(turn)); $(".dot", sec).setAttribute("cy", Y(v));
      const near = (last - first) * .025;
      let i = 0;
      beats.forEach((b, j) => { if (turn >= b.turn - near) i = j; });
      $$(".pin", sec).forEach((p, j) => p.classList.toggle("on", turn >= beats[j].turn - near));
      const month = Math.round(turn);
      $(".vc-now small", sec).textContent = beats.find(b => b.turn === month)?.date || dateOf(month);
      $(".vc-now b", sec).textContent = short(v);
      if (i !== now) {
        now = i;
        const b = beats[i], words = beatWords(b);
        pics.forEach((el, j) => el && pics[j].classList.toggle("on", j === i));
        $(".vc-txt time", sec).textContent = b.date;
        $(".vc-txt h3", sec).textContent = words.title;
        $(".vc-txt p", sec).textContent = words.text;
        const key = line("beat." + b.kind);
        $(".vc-txt blockquote", sec).textContent = key ? `“${t(key)}”` : "";
        $(".vc-txt cite", sec).textContent = key ? castName(SLOTS["beat_" + b.kind][0]) : "";
      }
    }
    const redeal = j => { if (pics[j]) { const on = pics[j].classList.contains("on"); pics[j] = deal("beat_" + beats[j].kind, pics[j]) || pics[j]; pics[j].classList.toggle("on", on); } };
    faces.onclick = () => redeal(now);
    let seen = false;
    watch(new IntersectionObserver(es => { if (es[0].isIntersecting) seen = true; else if (seen) { seen = false; beats.forEach((_b, j) => redeal(j)); } }), sec);
    return { build, step };
  }
  /* The month's name for any turn, from the dates the book carries. */
  function dateOf(turn) {
    const known = new Map();
    H.fortune.beats.forEach(b => known.set(b.turn, b.date));
    if (book.race) book.race.turns.forEach((tn, i) => known.set(tn, book.race.dates[i]));
    if (known.has(turn)) return known.get(turn);
    const start = (D.start_year || 1860) + Math.floor(turn / 12);
    return `${t("mon." + (((turn % 12) + 12) % 12))} ${start}`;
  }
  /* The last page: the poster. The cast before a harbour battle (Media Library, Scenes > "Chronicle finale", wide
     and tall; group_shot.py), printed with one of four designs picked at random, a one-in-four easter egg. Adding
     ?poster=1..4 to the address shows that one. With no painting yet, the home port stands in. */
  const upright = matchMedia("(max-aspect-ratio: 1/1)");
  /* the word each woman goes by in big lettering; anyone else: the last word of her name */
  const BIG = { narrator: "Cama", bosun: "O'Rourke", comprador: "Lau", banker: "Haig", lender: "Wu Lian", pirate: "Li Yue",
    agent: "Shek", taxlady: "Marlowe", bookmaker: "da Rocha", customs: "Vane" };
  let poster = 1, art = null;
  const fullName = k => castName(k).replace(/\s*[“"][^”"]*[”"]\s*/g, " ").trim();
  function splitName(k) {
    const name = fullName(k), big = BIG[k] && name.includes(BIG[k]) ? BIG[k] : name.split(" ").pop();
    return [name.replace(big, "").trim(), big];
  }
  /* A painting for the screen as it is held, and its partner of the same cast for when it is turned. */
  function deal_poster(not) {
    const wide = Media.items("scene", "finale", "", false), tall = Media.items("scene", "finale_tall", "", false);
    const tallFirst = upright.matches, mine = tallFirst ? tall : wide, other = tallFirst ? wide : tall;
    const pool = mine.length ? mine : other;
    if (!pool.length) return null;
    const fresh = pool.filter(i => i.u !== not), from = fresh.length ? fresh : pool;
    const item = from[Math.floor(Math.random() * from.length)];
    const who = i => (i.c || []).join();
    const partner = mine.length ? other.find(i => who(i) === who(item)) : null;
    const isTall = pool === tall;
    return { u: item.u, cast: (item.c || []).filter(castName), wide: isTall ? partner && partner.u : item.u, tall: isTall ? item.u : partner && partner.u };
  }
  const mark = () => `<div class="vc-mark"><span>${esc(brandName(D.brand))}</span></div>`;
  const nextHouse = () => { const list = book.houses, next = list[(list.indexOf(H) + 1) % list.length]; return next === H ? null : next; };
  function buttons() {
    const next = nextHouse();
    return `${next ? `<button type="button" class="vc-btn" data-house="${esc(next.id)}">${te("chron.next_house", { firm: next.firm })}</button>` : ""}<a class="vc-btn" href="/">${te("chron.back")}</a>`;
  }
  const pct = v => Math.round(v * 100) + "%";
  const numberWord = n => n === 20 ? t("chron.poster.twenty") : n === 50 ? t("chron.poster.fifty") : t("chron.poster.numbers").split(" ")[n - 1] || num(n);
  const POSTERS = {
    /* 1: the blockbuster */
    1(cast) {
      const b = H.breath, names = cast.map(k => `<span>${esc(fullName(k))}</span>`);
      if (names.length > 1) names.splice(names.length - 1, 0, `<small>${te("chron.poster.and")}</small>`);
      const facts = [te("chron.poster.passages", { n: num(b.voyages) }), te("chron.poster.bargains", { n: num(b.trades) }), b.battles ? te("chron.poster.won", { pct: pct(b.won / b.battles) }) : ""].filter(Boolean);
      const credits = cast.map(k => { const key = "chron.poster.credit." + k, words = t(key) === key ? t("chron.poster.credit.other") : t(key); return `${esc(words)} <b>${esc(fullName(k))}</b>`; });
      return `<div class="vc-top in">${names.join("")}</div>
        <div class="vc-low in" style="--i:2">${mark()}<h2>${te("chron.closed")}</h2>
          <p class="vc-credits"><b>${te("chron.poster.house", { firm: H.firm })}</b> ${te("chron.poster.presents")} <b>${facts.join("</b> · <b>")}</b>${credits.length ? "<br>" + credits.join(" · ") : ""}</p>
          <p class="vc-when">${esc(book.first)} – ${esc(book.last)}${watersChip() ? ` <i aria-hidden="true">◆</i> ${watersChip()}` : ""}</p></div>
        <div class="vc-acts in" style="--i:4">${buttons()}</div>`;
    },
    /* 2: names in lights */
    2(cast) {
      return `${cast.length ? `<div class="vc-names in${cast.length > 4 ? " many" : ""}" style="--n:${cast.length}">${cast.map(k => { const [small, big] = splitName(k); return `<div><small>${esc(small)}</small>${esc(big)}</div>`; }).join("")}</div>` : ""}
        <div class="vc-low in" style="--i:2"><div class="vc-glow">${esc(brandName(D.brand))}</div><h2>${te("chron.closed")}</h2>
          <p class="vc-when">${te("chron.poster.house", { firm: H.firm })} · <b>${te("chron.poster.worth", { worth: short(H.breath.worth) })}</b></p></div>
        <div class="vc-acts in" style="--i:4">${buttons()}</div>`;
    },
    /* 3: the magazine cover, its cover lines from this house's own figures */
    3(cast) {
      const b = H.breath, sale = (H.golden || {}).sale;
      const quote = line("close." + MOOD.close());
      const teller = fullName(cast.includes("bosun") ? "bosun" : cast[0] || "bosun");
      const second = b.battles ? `<h3>${pct(b.won / b.battles)}</h3><p>${te("chron.poster.won_sub", { name: teller })}</p>`
        : `<h3>${num(b.voyages)}</h3><p>${te("chron.poster.passages_sub", { name: teller })}</p>`;
      return `<div class="vc-mast in">${mark()}</div>
        <div class="vc-strap in" style="--i:1"><span>${te("chron.poster.strap")}</span><span>${te("chron.poster.issue", { date: book.last })}</span></div>
        <div class="vc-col-l in" style="--i:2"><h3>${esc(short(b.worth))}</h3><p>${te("chron.poster.worth_sub", { firm: H.firm })}</p><hr>${second}</div>
        <div class="vc-col-r in" style="--i:3">${quote ? `<q>${te(quote)}</q><cite>${esc(castName("taxlady"))}</cite>` : ""}
          ${sale ? `<hr><h3>${te("chron.golden")}</h3><p>${te("chron.poster.sale_sub", { good: good(sale.good), port: port(sale.port), profit: short(sale.profit) })}</p>` : ""}</div>
        <div class="vc-centre in" style="--i:4"><h2><span>${te("chron.poster.exclusive")}</span>${te("chron.closed")}</h2><div class="vc-acts">${buttons()}</div></div>
        <div class="vc-gloss"></div>`;
    },
    /* 4: the premiere banner */
    4() {
      const n = H.breath.ports, next = nextHouse();
      const tagline = te(n === 1 ? "chron.poster.tagline_one" : "chron.poster.tagline", { years: numberWord(book.years), ports: numberWord(n) });
      const label = next ? `<b>${te("chron.poster.next_house")} ▸</b><small>${esc(next.firm)}</small>` : `<b>${te("chron.poster.next_voyage")} ▸</b><small>${te("chron.back")}</small>`;
      return `<div class="vc-over in"><small>${te("chron.poster.original", { firm: H.firm })}</small>${tagline}</div>
        <div class="vc-band in" style="--i:2"><div class="vc-logo">${mark()}<p>${te("chron.closed")}</p></div><div class="vc-rule"></div>
          <div>${next ? `<button type="button" class="vc-go" data-house="${esc(next.id)}">${label}</button><a class="vc-home" href="/">${te("chron.back")}</a>` : `<a class="vc-go" href="/">${label}</a>`}</div></div>`;
    },
  };
  function posterHtml() {
    const cast = art ? art.cast : [], fallback = portArt(H.home || ports[0]);
    const src = art ? art.u : fallback;
    const source = art && art.wide && art.tall ? `<source media="(max-aspect-ratio: 1/1)" srcset="${esc(art.tall)}"><source media="(min-aspect-ratio: 1/1)" srcset="${esc(art.wide)}">` : "";
    return `<section class="vc-sec vc-poster p${poster}" id="vc-close" data-ch="${te("chron.closed")}">
      <picture>${source}<img class="vc-art" src="${esc(src)}" alt="" loading="lazy"></picture><div class="vc-shade"></div>${POSTERS[poster](cast)}</section>`;
  }
  function closing() {
    const asked = +params.get("poster");
    poster = POSTERS[asked] ? asked : 1 + Math.floor(Math.random() * 4);
    art = deal_poster();
    return posterHtml();
  }
  function houseButtons(scope) {
    $$("[data-house]", scope).forEach(b => b.onclick = () => {
      H = book.houses.find(h => h.id === b.dataset.house) || H;
      params.set("house", H.id); history.replaceState(null, "", "?" + params);
      scrollTo({ top: 0, behavior: "instant" }); draw();
    });
  }
  /* The bars step aside while the poster fills the screen; tapping the painting deals another. */
  function startPoster() {
    const sec = $("#vc-close");
    watch(new IntersectionObserver(es => root.classList.toggle("vc-onposter", es[es.length - 1].intersectionRatio >= .6), { threshold: [0, .6] }), sec);
    sec.onclick = e => {
      if (!e.target.closest(".vc-art, .vc-shade") || !art) return;
      const next = deal_poster(art.u);
      if (!next || next.u === art.u) return;
      art = next;
      const box = document.createElement("div"); box.innerHTML = posterHtml();
      const el = box.firstElementChild;
      el.classList.add("seen");
      sec.replaceWith(el);
      houseButtons(el);
      startPoster();
    };
  }

  /* ------------------------------------------------------------- the race -- */
  function startRace() {
    const card_ = $("#vc-racecard");
    if (!card_) return;
    const r = book.race, scrub = $("#vc-scrub"), button = $("#vc-play"), lanes = $$(".vc-lane");
    const draw = i => {
      const now = r.houses.map((h, k) => [k, h.worth[i]]).sort((a, b) => b[1] - a[1]), top = Math.max(1, now[0][1]);
      now.forEach(([k, v], place) => { lanes[k].style.transform = `translateY(${place * 54}px)`; $(".track i", lanes[k]).style.width = Math.max(1, v / top * 100) + "%"; $(":scope > b", lanes[k]).textContent = short(v); });
      scrub.value = i; $("#vc-racedate").textContent = r.dates[i];
    };
    const stop = () => { clearInterval(raceTimer); raceTimer = 0; button.textContent = t("chron.play"); };
    const play = () => {
      if (raceTimer) return stop();
      if (+scrub.value >= r.turns.length - 1) draw(0);
      button.textContent = t("chron.pause");
      raceTimer = setInterval(() => { const i = +scrub.value + 1; draw(i); if (i >= r.turns.length - 1) stop(); }, Math.max(60, Math.min(220, 10000 / r.turns.length)));
    };
    button.onclick = play;
    scrub.oninput = () => { stop(); draw(+scrub.value); };
    draw(reduced ? r.turns.length - 1 : 0);
    if (!reduced) { const io = new IntersectionObserver(es => { if (es[0].isIntersecting) { play(); io.disconnect(); } }, { threshold: .6 }); watch(io, card_); }
  }

  /* ------------------------------------------------------------- the page -- */
  function watch(observer, ...els) { els.forEach(el => observer.observe(el)); watchers.push(observer); }
  function count(el) {
    if (el.dataset.done) return;
    el.dataset.done = 1;
    const to = +el.dataset.count, put = v => el.textContent = el.dataset.fmt === "money" ? short(v) : num(v);
    if (reduced) return put(to);
    const t0 = performance.now();
    (function step(now) { const k = Math.max(0, Math.min(1, (now - t0) / 1900)); put(to * (1 - Math.pow(1 - k, 4))); if (k < 1 && el.isConnected) requestAnimationFrame(step); })(t0);
  }

  function draw() {
    watchers.forEach(w => w.disconnect()); watchers = []; clearInterval(raceTimer); raceTimer = 0;
    charts = []; portAt = 0; root.classList.remove("vc-onposter"); tipEl.hidden = true;
    const mine = ((H.passages || {}).ports || []).map(p => p.port).filter(k => D.ports[k]);
    ports = mine.concat(Object.keys(D.ports).filter(k => !mine.includes(k)));
    const parts = [cover()];
    let n = 0;
    ORDER.forEach(id => {
      if (id === "fortune") { const html = fortuneHtml(n + 1); if (html) { n++; parts.push(html); } return; }
      const made = CHAPTERS[id]();
      if (made) parts.push(panel(id, made[0], made[1], Object.assign({ n: ++n }, made[2])));
    });
    parts.push(closing());
    const chooser = book.houses.length > 1 ? book.houses.map(h => `<button type="button" class="vc-btn${h === H ? " on" : ""}" data-house="${esc(h.id)}" aria-pressed="${h === H}">${esc(h.firm)}</button>`).join("") : "";
    root.innerHTML = `<div class="vc-progress"></div><header class="vc-bar" aria-label="${te("chron.houses")}"><span class="vc-brand">${esc(brandName(D.brand))}</span>${chooser}<a class="vc-btn" href="/">${te("chron.back")}</a></header>
      <nav class="vc-rail"></nav><main>${parts.join("")}</main>`;

    // each chart is drawn at the width it has, so its lettering is the same size on a wide card and a narrow one
    $$(".vc-chart").forEach(el => el.innerHTML = charts[+el.dataset.c](Math.max(360, Math.round(el.clientWidth) || 620)));
    Chart.fit(root);
    $$(".vc-persona[data-slot]").forEach(fig => {
      const box = fig.firstElementChild, slot = fig.dataset.slot, el = deal(slot);
      if (el) box.append(el);
      const again = () => deal(slot, box.firstElementChild);
      fig.onclick = again;
      let seen = false;
      watch(new IntersectionObserver(es => { if (es[0].isIntersecting) seen = true; else if (seen) { seen = false; again(); } }), fig.closest("section"));
    });
    /* a chart plays when it comes into view, and again each time it comes back */
    watch(new IntersectionObserver(es => es.forEach(e => { if (e.intersectionRatio >= .15) e.target.classList.add("play"); else if (!e.isIntersecting) e.target.classList.remove("play"); }), { threshold: [0, .15] }), ...$$(".vc-chart"));
    const reveal = new IntersectionObserver(es => es.forEach(e => { if (!e.isIntersecting) return; e.target.classList.add("in"); $$("[data-count]", e.target).forEach(count); reveal.unobserve(e.target); }), { threshold: .12 });
    watch(reveal, ...$$("[data-rv], .vc-ladder"));
    const sections = $$("section[data-ch]"), rail = $(".vc-rail");
    rail.innerHTML = sections.map(s => `<a href="#${s.id}" aria-label="${esc(s.dataset.ch)}"><span>${esc(s.dataset.ch)}</span></a>`).join("");
    watch(new IntersectionObserver(es => es.forEach(e => { if (!e.isIntersecting) return; e.target.classList.add("seen"); $$("a", rail).forEach(a => a.classList.toggle("on", a.getAttribute("href") === "#" + e.target.id)); }), { rootMargin: "-45% 0px -45% 0px" }), ...sections);
    startRace();
    startPoster();
    fortune = startFortune();
    if (fortune) { fortune.build(); fortune.step(); document.fonts.ready.then(() => { if (fortune) { fortune.build(); fortune.step(); } }); }
    houseButtons(root);
    scrolled();
  }

  let ticking = false;
  function scrolled() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      ticking = false;
      const bar = $(".vc-progress");
      if (bar) bar.style.transform = `scaleX(${scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight)})`;
      tipEl.hidden = true;
      if (fortune) fortune.step();
    });
  }
  addEventListener("scroll", scrolled, { passive: true });
  addEventListener("resize", () => { if (fortune) fortune.build(); scrolled(); });
  addEventListener("pointermove", ev => {
    const el = ev.target.closest && ev.target.closest("[data-tip]");
    if (!el) { tipEl.hidden = true; return; }
    tipEl.innerHTML = el.dataset.tip.split("|").map(s => `<div>${esc(s)}</div>`).join("");
    tipEl.hidden = false;
    tipEl.style.left = Math.max(8, Math.min(ev.clientX + 14, innerWidth - tipEl.offsetWidth - 8)) + "px";
    tipEl.style.top = Math.max(8, Math.min(ev.clientY + 14, innerHeight - tipEl.offsetHeight - 8)) + "px";
  });

  const message = key => root.innerHTML = `<p class="loading">${te(key)}<br><br><a class="vc-btn" href="/">${te("chron.back")}</a></p>`;
  async function boot() {
    // Admin > Scene Theatre shows this page on its stage: its pictures are not counted as seen, and the stage can
    // ask for the family-friendly screen or the last page.
    if (params.get("theatre")) navigator.sendBeacon = () => true;
    if (params.get("family") === "1") window.screenFamily = () => true;
    try {
      info = await loadInfo();
      D = info.data;
      document.title = t("chron.title") + " · " + brandName(D.brand);
      root.innerHTML = `<p class="loading">${te("chron.loading")}</p>`;
      const game = params.get("game");
      const voyage = params.get("voyage");
      const r = await fetch(game ? "/api/admin/chronicle?game=" + encodeURIComponent(game)
        : voyage ? "/api/chronicle?voyage=" + encodeURIComponent(voyage) : "/api/chronicle");
      const data = await r.json();
      if (!data.ok || !data.houses || !data.houses.length) return message("chron.none");
      book = data;
      H = book.houses.find(h => h.id === params.get("house")) || book.houses[0];
      // the Captains' portraits and crests arrive a moment later: redraw the cover and lanes when they do
      Faces.onChange = () => {
        const old = $("#vc-cover");
        if (old) { const box = document.createElement("div"); box.innerHTML = cover(); const next = box.firstElementChild; next.classList.add("seen"); old.replaceWith(next); }
        if (book.race) $$(".vc-lane .face").forEach((el, i) => el.innerHTML = houseMark(book.race.houses[i]));
      };
      Faces.refresh();
      draw();
      if (params.get("open") === "poster") {
        const jump = () => { const last = $("#vc-close"); if (last) last.scrollIntoView({ behavior: "instant" }); };
        jump();
        document.fonts.ready.then(jump);
        setTimeout(jump, 700);
      }
    } catch (e) {
      console.error("Voyage Chronicle:", e);
      message("chron.failed");
    }
  }
  boot();
})();
