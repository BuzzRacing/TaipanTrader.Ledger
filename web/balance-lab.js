/* Crimson Ledger Admin: Rules > Balance Lab (28 Nov 2026).
   Runs the four captains of balance_bots.py through many simulated games on the settings saved on the
   server and on whatever is open here now (even unsaved), on the same seeds, and compares the two.
   Data: GET /api/admin/balance/status (polled while a run is going), POST /api/admin/balance/run,
   POST /api/admin/balance/cancel. All of it lives in balance_lab.py; this page only displays it. */
(function () {
  "use strict";
  const e = s => esc(s);
  const here = () => section === "balance";
  const st = { status: null, err: "", busy: false, poll: null, level: "normal", view: null };
  const LEVELS = ["easy", "normal", "hard"];
  const levelName = k => ((CFG.difficulty || {}).presets || {})[k]?.name || k;
  const levelMark = k => (typeof Waters !== "undefined" ? Waters.chip(k, levelName(k)) : e(levelName(k)));

  function startPoll() {
    if (st.poll) return;
    st.poll = setInterval(tick, 1500);
  }
  function stopPoll() {
    clearInterval(st.poll);
    st.poll = null;
  }
  async function tick() {
    const res = await api("balance/status");
    if (!here()) return;
    if (!res.ok) { stopPoll(); st.err = res.error || "Could not reach the game server."; return draw(); }
    st.status = res;
    draw();
    if (res.state !== "running") stopPoll();
  }

  async function run() {
    if (st.busy) return;
    const years = +document.getElementById("bl-years").value;
    const n_players = +document.getElementById("bl-players").value;
    const games = +document.getElementById("bl-games").value;
    const level = document.getElementById("bl-level").value;
    st.level = level;
    st.view = null;
    st.busy = true;
    st.err = "";
    draw();
    const res = await api("balance/run", { years, n_players, games, level, config: CFG });
    st.busy = false;
    if (!res.ok) {
      st.err = res.error || "Could not start the run.";
      if (res.errors && res.errors.length) st.err += " " + res.errors.slice(0, 5).join(" ");
      return draw();
    }
    await tick();
    startPoll();
  }

  async function cancel() {
    await api("balance/cancel");
    return tick();
  }

  // ------------------------------------------------------------ the report --
  const pct = x => (x == null ? "–" : (x * 100).toFixed(1) + "%");
  const num = x => (x == null ? "–" : Math.round(x).toLocaleString("en-US"));

  function worthCard(saved, proposed) {
    const names = Object.keys(Object.assign({}, saved.worth, proposed.worth));
    if (!names.length) return "";
    names.sort((a, b) => (proposed.worth[b]?.median || 0) - (proposed.worth[a]?.median || 0));
    const rows = names.map(n => {
      const s = saved.worth[n], p = proposed.worth[n];
      return `<tr><td>${e(n)}</td>
        <td class="n">${s ? money(s.median) : "–"}</td>
        <td class="n">${p ? money(p.median) : "–"}</td>
        <td class="n muted">${s ? money(s.p10) + " – " + money(s.p90) : "–"}</td>
        <td class="n muted">${p ? money(p.p10) + " – " + money(p.p90) : "–"}</td>
        <td class="n">${saved.winners[n] || 0}</td>
        <td class="n">${proposed.winners[n] || 0}</td></tr>`;
    }).join("");
    return `<section class="card"><h2>Final worth, by captain</h2>
      <p class="help">Median finishing wealth, and the middle 80% of games (p10 – p90). "Wins" is how many
      of the good games that captain finished richest in.</p>
      <div class="scroll"><table><thead><tr><th></th><th class="n">Saved median</th><th class="n">Proposed median</th>
      <th class="n">Saved p10–p90</th><th class="n">Proposed p10–p90</th><th class="n">Saved wins</th><th class="n">Proposed wins</th>
      </tr></thead><tbody>${rows}</tbody></table></div></section>`;
  }

  function riskCard(saved, proposed) {
    const row = (label, help, s, p, fmt) => `<tr><td title="${e(help)}">${e(label)}</td>
      <td class="n">${fmt(s)}</td><td class="n">${fmt(p)}</td></tr>`;
    return `<section class="card"><h2>Risk</h2>
      <div class="scroll"><table><thead><tr><th></th><th class="n">Saved</th><th class="n">Proposed</th></tr></thead><tbody>
      ${row("Bankruptcy rate", "Share of player-games that went bankrupt.", saved.bankruptcy_rate, proposed.bankruptcy_rate, pct)}
      ${row("Ship-loss rate", "Share of player-games that lost at least one ship outright.", saved.ship_loss_rate, proposed.ship_loss_rate, pct)}
      ${row("Ended the game in debt", "Share of player-games still owing the moneylender at the end.", saved.debt_rate, proposed.debt_rate, pct)}
      ${row("Stalled or errored games", "Games the captains could not finish; left out of every rate and average above.", saved.stalled_games, proposed.stalled_games, num)}
      </tbody></table></div></section>`;
  }

  function cargoCard(saved, proposed) {
    const fmt = cargo => {
      const entries = Object.entries(cargo || {}).sort((a, b) => b[1] - a[1]);
      return entries.length ? entries.map(([k, v]) => `${e(k)} (${v}×)`).join(", ") : "none";
    };
    return `<section class="card"><h2>Winning strategies and cargo</h2>
      <p class="help">Each time a game was won, the winner's style and the one cargo they traded the most of.</p>
      <p><b>Saved:</b> ${fmt(saved.winning_cargo)}</p>
      <p><b>Proposed:</b> ${fmt(proposed.winning_cargo)}</p></section>`;
  }

  function trafficCard(saved, proposed) {
    const ports = Object.keys(Object.assign({}, saved.port_traffic, proposed.port_traffic))
      .sort((a, b) => (proposed.port_traffic[b] || 0) - (proposed.port_traffic[a] || 0));
    if (!ports.length) return "";
    const rows = ports.map(p => `<tr><td>${e((CFG.ports[p] || {}).name || p)}</td>
      <td class="n">${num(saved.port_traffic[p] || 0)}</td><td class="n">${num(proposed.port_traffic[p] || 0)}</td></tr>`).join("");
    return `<section class="card"><h2>Port traffic</h2><p class="help">Arrivals, summed over every game that finished.</p>
      <div class="scroll"><table><thead><tr><th>Port</th><th class="n">Saved</th><th class="n">Proposed</th></tr></thead>
      <tbody>${rows}</tbody></table></div></section>`;
  }

  function rankCard(saved, proposed) {
    const ranks = Object.keys(Object.assign({}, saved.rank_timing, proposed.rank_timing));
    if (!ranks.length) return "";
    const order = (CFG.ranks || []).map(r => r.title);
    ranks.sort((a, b) => order.indexOf(a) - order.indexOf(b));
    const rows = ranks.map(r => `<tr><td>${e(r)}</td>
      <td class="n">${saved.rank_timing[r] != null ? saved.rank_timing[r] : "–"}</td>
      <td class="n">${proposed.rank_timing[r] != null ? proposed.rank_timing[r] : "–"}</td></tr>`).join("");
    return `<section class="card"><h2>Rank timing</h2><p class="help">Median month a captain was first commissioned at that rank.</p>
      <div class="scroll"><table><thead><tr><th>Rank</th><th class="n">Saved</th><th class="n">Proposed</th></tr></thead>
      <tbody>${rows}</tbody></table></div></section>`;
  }

  function unusedCard(saved, proposed) {
    const s = new Set(saved.unused_actions || []), p = new Set(proposed.unused_actions || []);
    if (!s.size && !p.size) return `<section class="card"><h2>Unused mechanics</h2>
      <p class="muted">Every action the captains know was tried at least once on both sides.</p></section>`;
    const both = [...p].filter(a => s.has(a));
    const onlyProposed = [...p].filter(a => !s.has(a));
    const onlySaved = [...s].filter(a => !p.has(a));
    return `<section class="card"><h2>Unused mechanics</h2>
      <p class="help">Actions none of the four captains ever took, in any game of that side. A captain skipping
      something is not proof it is broken — only that these four temperaments never found a reason to use it.</p>
      <p>${both.length ? "Unused on both sides: " + both.map(e).join(", ") + "." : "Nothing is unused on both sides."}</p>
      ${onlyProposed.length ? `<p class="bl-note">Stopped being used under the proposed settings: ${onlyProposed.map(e).join(", ")}.</p>` : ""}
      ${onlySaved.length ? `<p class="bl-note">Used again under the proposed settings: ${onlySaved.map(e).join(", ")}.</p>` : ""}
      </section>`;
  }

  function outliersCard(saved, proposed) {
    const list = a => (a && a.length ? `<ul>${a.slice(0, 15).map(o => `<li>seed ${o.seed}: ${e(o.cause)}</li>`).join("")}</ul>`
      : `<p class="muted">None.</p>`);
    return `<section class="card"><h2>Outlier games</h2>
      <p class="help">A stalled run, or a winner's worth far from that side's own median. Both sides played the
      same seeds, so a seed worth a second look on one side can be checked against the other by its number.</p>
      <div class="bl-outliers"><div><h3>Saved</h3>${list(saved.outliers)}</div><div><h3>Proposed</h3>${list(proposed.outliers)}</div></div>
      </section>`;
  }

  /* Several levels ran (All three): the proposed settings at each level, side by side, on the same seeds. */
  function levelsCard(rep, levels) {
    const median = vals => { const v = vals.filter(x => x != null).sort((a, b) => a - b); return v.length ? v[Math.floor(v.length / 2)] : null; };
    const row = (label, help, f, fmt) => `<tr><td title="${e(help)}">${e(label)}</td>${levels.map(k => `<td class="n">${fmt(f(rep[k].proposed))}</td>`).join("")}</tr>`;
    return `<section class="card"><h2>The levels side by side</h2>
      <p class="help">The proposed settings at each level, on the same seeds, so the only difference between the columns is the level.</p>
      <div class="scroll"><table><thead><tr><th></th>${levels.map(k => `<th class="n">${levelMark(k)}</th>`).join("")}</tr></thead><tbody>
      ${row("Median final worth", "The middle captain's median finishing wealth.", a => median(Object.values(a.worth || {}).map(w => w.median)), x => (x == null ? "–" : money(x)))}
      ${row("Bankruptcy rate", "Share of player-games that went bankrupt.", a => a.bankruptcy_rate, pct)}
      ${row("Ship-loss rate", "Share of player-games that lost at least one ship outright.", a => a.ship_loss_rate, pct)}
      ${row("Ended the game in debt", "Share of player-games still owing the moneylender at the end.", a => a.debt_rate, pct)}
      ${row("Stalled or errored games", "Games the captains could not finish.", a => a.stalled_games, num)}
      </tbody></table></div></section>`;
  }

  function report() {
    const rep = st.status.report;
    const levels = LEVELS.filter(k => rep[k]);
    const view = rep[st.view] ? st.view : levels[0];
    const tabs = levels.length > 1 ? levelsCard(rep, levels) + `<div class="seg bl-levels" role="tablist">${levels.map(k =>
      `<button type="button" data-bl-level="${k}" aria-selected="${k === view}" class="${k === view ? "on" : ""}">${levelMark(k)}</button>`).join("")}</div>` : "";
    return tabs + levelReport(rep[view]);
  }

  function levelReport({ saved, proposed }) {
    if (!proposed.good_games) {
      return `<section class="card bl-err"><h2>Every game on the proposed settings stalled or errored</h2>
        <p>Something in these settings keeps a captain from finishing a game at all. A few examples:</p>
        <ul>${proposed.outliers.slice(0, 5).map(o => `<li>seed ${o.seed}: ${e(o.cause)}</li>`).join("")}</ul></section>`;
    }
    return worthCard(saved, proposed) + riskCard(saved, proposed) + cargoCard(saved, proposed) +
      trafficCard(saved, proposed) + rankCard(saved, proposed) + unusedCard(saved, proposed) + outliersCard(saved, proposed);
  }

  // ------------------------------------------------------------ the form --
  function form() {
    const lengths = (CFG.rules.game.lengths && CFG.rules.game.lengths.length) ? CFG.rules.game.lengths : [5, 10, 20, 50];
    const maxP = CFG.rules.game.max_players || 8;
    const busy = st.busy || (st.status && st.status.state === "running");
    return `<section class="card"><h2>Run a sweep</h2>
      <p class="help">Plays the same seeds through the settings saved on the server and through what is open
      here right now, even if it has not been saved, with four captains of different temperaments (a careful
      merchant, a smuggler, a leveraged speculator and a gunboat admiral), and compares the outcomes.</p>
      <div class="row">
        <label>Years <select id="bl-years"${busy ? " disabled" : ""}>${lengths.map(y =>
          `<option value="${y}"${y === 10 ? " selected" : ""}>${y}</option>`).join("")}</select></label>
        <label>Players <input id="bl-players" type="number" min="1" max="${maxP}" value="4"${busy ? " disabled" : ""}></label>
        <label>Games <input id="bl-games" type="number" min="50" max="500" step="50" value="100"${busy ? " disabled" : ""}></label>
        <label>Waters <select id="bl-level"${busy ? " disabled" : ""}>${LEVELS.concat("all").map(k =>
          `<option value="${k}"${k === st.level ? " selected" : ""}>${e(k === "all" ? "All three" : levelName(k))}</option>`).join("")}</select></label>
        <button type="button" class="primary" id="bl-run"${busy ? " disabled" : ""}>${st.busy ? "Starting…" : "Run"}</button>
      </div>
      ${st.err ? `<p class="bl-err">${e(st.err)}</p>` : ""}</section>`;
  }

  function progressCard() {
    const s = st.status;
    const p = s.total ? Math.round((100 * s.done) / s.total) : 0;
    return `<section class="card"><h2>Running the ${e(s.phase)} settings${s.levels && s.levels.length > 1 ? " at " + e(levelName(s.level)) : ""}: game ${s.done} of ${s.total}</h2>
      <div class="bl-bar"><div class="bl-bar-fill" style="width:${p}%"></div></div>
      <button type="button" class="danger" id="bl-cancel">Cancel</button></section>`;
  }

  function render() {
    const top = head("Balance Lab", "Run hundreds of simulated games on these settings and see the fortune "
      + "curves before you Save & apply. You currently learn this by playing 120 months.", "", "rules");
    const s = st.status;
    let body = form();
    if (s && s.state === "running") body += progressCard();
    else if (s && s.state === "error") body += `<section class="card errors"><h2>The run failed</h2>
      <p>${e((s.error || "").slice(0, 500))}</p></section>`;
    else if (s && (s.state === "done" || s.state === "cancelled") && s.report) {
      if (s.state === "cancelled") body += `<p class="muted">Cancelled after ${s.done} of ${s.total} games. The report below covers only what finished.</p>`;
      body += report();
    }
    return top + `<div class="deck-folios">${body}</div>`;
  }

  function draw() {
    if (here()) document.getElementById("main").innerHTML = render();
  }

  document.addEventListener("click", ev => {
    if (!here()) return;
    if (ev.target.closest("#bl-run")) return run();
    if (ev.target.closest("#bl-cancel")) return cancel();
    const lv = ev.target.closest("[data-bl-level]");
    if (lv) { st.view = lv.dataset.blLevel; return draw(); }
  });

  window.SeaTraderBalanceLab = {
    render,
    enter() { tick().then(() => { if (st.status && st.status.state === "running") startPoll(); }); },
    leave() { stopPoll(); },
  };
})();
