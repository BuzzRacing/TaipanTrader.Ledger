"use strict";

/* THE MANUAL'S PRACTICE LESSON: the dealers' purse (design/manual-spec.md section 10). It lives on the right-hand
   page of the Market chapter: manual.js hands it that space (PurseLesson.mount) and it draws only inside it.
   - The game itself is never touched. Each move is added to a list and the whole list is sent to
     /api/manual/practice, where the practice process replays it on a throwaway game. Start again empties it.
   - The sums and the bar are the game's own (market-trade.js), fed from the practice view through the same two
     globals the Captain's screen uses, S and D.
   - All wording is "man.m3.*" (manual_text.py) plus the Market's own lines, so Family-friendly applies.
   - An attempt in progress is kept while the reader turns to other chapters and back.
   - Text only for the first playtest: no voice, art or sound of its own. */
let S = null, D = null;

const PurseLesson = (() => {
  const KEY_TRIES = "seatrader_manual_m3_misses", KEY_DONE = "seatrader_manual_m3_done";
  const LESSON = "market-m3";
  const L = {
    host: null, info: null, reply: null, moves: [], lined: null, answered: false, wrong: false, asking: false,
    show: false, busy: false, error: "", counted: false, month: null, newMonth: false, firstPort: "",
  };
  const T3 = (key, vars) => te("man.m3." + key, vars);
  const num = n => Math.round(n).toLocaleString("en-US");
  const misses = () => parseInt(store(KEY_TRIES) || "0", 10) || 0;
  const tableFamily = () => !!(L.info && L.info.data.rating === "family");
  const view = () => L.reply && L.reply.view;
  const speaker = () => ((((L.info || {}).voice || {}).cast || {}).comprador || {}).name || "";
  const find = id => L.host && L.host.querySelector("#" + id);

  /* Give the shared trade sums what they read. */
  function feed(v) {
    S = { me: { prices: { [v.good]: v.price }, spread: v.spread, purse: { [v.good]: [v.purse_left, v.purse_size] } } };
    D = { impact: v.impact, goods: { [v.good]: { name: v.good_name, depth: v.depth } },
          market: { purse_over: v.purse_over, avg_amber: v.avg_amber, avg_red: v.avg_red } };
  }

  /* The bar is how much stays aboard, as on the Market: its brass tick is what is aboard now. */
  function lined() {
    const v = view(), at = L.lined === null ? v.aboard : Math.max(0, Math.min(v.aboard, L.lined));
    return { have: v.aboard, max: v.aboard, at, qty: v.aboard - at, side: at < v.aboard ? "sell" : "", sealed: 0 };
  }

  async function ask(moves, show) {
    if (L.busy) return false;
    L.busy = true;
    let r = null;
    try {
      const res = await fetch("/api/manual/practice", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lesson: LESSON, moves, show: !!show, family: screenFamily() || tableFamily() }) });
      r = await res.json();
    } catch (e) { console.warn("Practice request failed", e); }
    L.busy = false;
    if (!r || !r.ok) {
      L.error = !r || r.unavailable || r.error === "failed" ? "unavailable" : "refused";
      if (r && !r.unavailable) console.warn("Practice refused the move", r.error);
      return false;
    }
    L.error = "";
    L.reply = r;
    L.moves = moves;
    feed(r.view);
    if (r.done && !L.counted) {
      L.counted = true;
      if (r.result.grade === "good") { if (L.answered) store(KEY_DONE, "1"); }
      else store(KEY_TRIES, String(misses() + 1));
    }
    return true;
  }

  /* ------------------------------------------------------------ the pieces -- */
  function sayHtml(which) {
    return `<p class="ls-say"><small>${esc(speaker())}</small>${T3("say." + which)}</p>`;
  }

  function questionHtml(v) {
    const choices = [["all", T3("ask_all")], ["silver", T3("ask_silver")], ["units", T3("ask_units", { depth: num(v.depth) })]];
    return `<section class="ls-card" aria-labelledby="ls-ask"><h3 id="ls-ask">${T3("ask", { qty: num(v.aboard) })}</h3>
      <div class="ls-answers">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
      <p class="ls-note ls-bad" role="alert"${L.wrong ? "" : " hidden"}>${T3("ask_wrong")}</p></section>`;
  }

  /* The live line under the bar: the same total, average and purse warning the Market's button shows. */
  function liveHtml() {
    const v = view(), tr = lined();
    if (!L.answered) return `<p class="ls-help">${T3("locked")}</p>`;
    if (!tr.side) return `<p>${T3("none")}</p>`;
    const total = quote(v.good, tr.qty, "sell"), { avg, x } = avgOf(v.good, tr.qty, "sell");
    const warn = x <= 1 / v.avg_red ? "red" : x <= 1 / v.avg_amber ? "amber" : "";
    const left = purseLeft(v.good), past = pursePast(v.good, tr.qty);
    const purse = past ? `<span class="ls-tag red">${te("market.purse_short", { left: money(left) })}</span>`
      : left <= v.purse_size * 0.5 ? `<span class="ls-tag amber">${te("market.purse", { left: money(left) })}</span>` : "";
    return `<p class="ls-price"><b>${te("btn.sell")} ${num(tr.qty)}</b>: ${money(total)}</p>
      <p><span class="ls-tag ${warn}">${te("market.avg", { avg: money(avg), x: x.toFixed(2) })}</span>${purse}</p>
      <p>${T3("worth", { worth: money(fullSale(v.good, tr.qty)), left: money(left) })}</p>`;
  }

  /* "Sell anyway" or "Keep it", in the bar's own place so nothing covers the book. */
  function confirmHtml() {
    const v = view(), tr = lined(), full = fullSale(v.good, tr.qty), total = purseCut(v.good, full);
    return `<section class="ls-card ls-confirm" role="alertdialog" aria-labelledby="ls-conf" aria-describedby="ls-conf-text">
      <h3 id="ls-conf">${te("market.confirm_title")}</h3>
      <p id="ls-conf-text">${te("market.confirm_line", { qty: num(tr.qty), good: v.good_name, full: money(full), left: money(purseLeft(v.good)),
        over: Math.round(v.purse_over * 100), total: money(total), lost: money(full - total) })}</p>
      <div class="ls-row"><button type="button" class="primary" id="ls-keep">${te("market.confirm_no")}</button>
        <button type="button" id="ls-anyway">${te("market.confirm_yes")}</button></div></section>`;
  }

  function tradeHtml(v) {
    if (L.asking) return confirmHtml();
    const tr = lined(), second = v.port !== "singapore";
    const shown = L.show && L.reply.better;
    return `<section class="ls-card"><h3>${T3("aboard", { n: num(v.aboard), port: v.port_name })}</h3>
      <input type="range" class="mk-range" id="ls-bar" min="0" max="${tr.max}" step="1" value="${tr.at}" style="${barStyle(tr)}"
        aria-label="${T3("bar", { good: v.good_name })}" aria-describedby="ls-help"${L.answered ? "" : " disabled"}>
      <p class="ls-help" id="ls-help">${T3("bar_help")}</p>
      <div class="ls-live" id="ls-live" aria-live="polite">${liveHtml()}</div>
      ${shown ? `<p class="ls-note">${second ? T3("show_second") : T3("show_first", { from: num(shown.first_from), to: num(shown.first_to), port: v.next_port_name })}</p>` : ""}
      <div class="ls-row">
        <button type="button" class="primary" id="ls-sell"${L.answered && tr.side ? "" : " disabled"}>${te("btn.sell")} ${tr.qty ? num(tr.qty) : ""}</button>
        ${second ? `<button type="button" id="ls-finish"${L.answered ? "" : " disabled"}>${T3("finish")}</button>`
          : `<button type="button" id="ls-sail"${L.answered ? "" : " disabled"}>${T3("sail", { port: v.next_port_name })}</button>`}
        ${misses() >= 2 && L.answered && !L.show ? `<button type="button" id="ls-show">${T3("show")}</button>` : ""}
      </div></section>`;
  }

  function salesHtml() {
    const sales = L.reply.sales;
    if (!sales.length) return "";
    return `<section class="ls-card"><h3>${T3("sales")}</h3><ul>${sales.map(s => `<li>${T3("sale", { port: s.port_name, qty: num(s.qty), paid: money(s.paid) })}
      (${s.lost > 0 ? T3("sale_lost", { lost: money(s.lost) }) : T3("sale_full")})</li>`).join("")}</ul></section>`;
  }

  /* One sale as a bar: silver paid in full, silver past the purse that was still paid, and what was left behind. */
  function splitHtml(s) {
    const full = s.worth - s.over, cut = Math.max(0, s.paid - full), pct = n => (100 * n / s.worth).toFixed(2) + "%";
    const label = `${T3("paid_full")} ${money(full)}, ${T3("paid_cut")} ${money(cut)}, ${T3("paid_lost")} ${money(s.lost)}`;
    return `<p>${T3("sale", { port: s.port_name, qty: num(s.qty), paid: money(s.paid) })}</p>
      <div class="ls-split" role="img" aria-label="${label}"><i class="full" style="width:${pct(full)}"></i><i class="cut" style="width:${pct(cut)}"></i><i class="lost" style="width:${pct(s.lost)}"></i></div>`;
  }

  function resultHtml() {
    const r = L.reply.result, v = view(), sales = L.reply.sales, better = L.reply.better;
    const clean = sales.find(s => s.lost <= 0);
    const well = r.grade === "good" ? T3("well_good") : clean ? T3("well_some", { port: clean.port_name })
      : sales.length ? T3("well_none") : T3("badly_good");
    const badly = [r.lost > 0 ? T3("badly_lost", { lost: money(r.lost), share: (r.lost_share * 100).toFixed(1) }) : "",
      v.aboard ? T3("badly_aboard", { n: num(v.aboard) }) : ""].filter(Boolean);
    const line = { good: "good", risky: "risky", disaster: "bad", unfinished: "nudge" }[r.grade];
    return `<section class="ls-card ls-result" data-mark="${T3("practice")}" aria-labelledby="ls-grade">
      <h3>${T3("result")}</h3><p class="ls-grade ${r.grade}" id="ls-grade" tabindex="-1">${T3("grade." + r.grade)}</p>
      ${sayHtml(line)}${sales.map(splitHtml).join("")}
      <div class="ls-key"><span><i class="full"></i>${T3("paid_full")}</span><span><i class="cut"></i>${T3("paid_cut")}</span><span><i class="lost"></i>${T3("paid_lost")}</span></div>
      <p>${T3("total", { paid: money(r.paid), profit: money(r.profit) })}</p>
      <p class="ls-note ls-ok"><b>${T3("well")}.</b> ${well}</p>
      <p class="ls-note${badly.length ? " ls-bad" : ""}"><b>${T3("badly")}.</b> ${badly.join(" ") || T3("badly_good")}</p>
      <p class="ls-note"><b>${T3("better")}.</b> ${T3("better_text", { from: num(better.first_from), to: num(better.first_to), port: L.firstPort, next: v.next_port_name })}</p>
      <p><b>${store(KEY_DONE) === "1" ? T3("complete") : T3("not_complete")}</b></p>
      <p class="ls-help">${T3("live")}</p></section>`;
  }

  /* ------------------------------------------------------------- the page -- */
  /* Draw into the book's right page. focus names the control to move to; else the one in use keeps it. The
     page keeps its place when only the contents change. */
  function render(focus) {
    if (!L.host || !L.host.isConnected) return;
    const v = view();
    const had = focus || (L.host.contains(document.activeElement) && document.activeElement.id);
    const scroller = L.host.closest(".mn-page");
    const at = scroller ? scroller.scrollTop : 0;
    let body = "";
    if (L.error) {
      body = `<section class="ls-card"><p class="ls-note ls-bad" role="alert">${T3(L.error)}</p>
        <div class="ls-row"><button type="button" class="primary" id="ls-reset">${T3(L.error === "refused" ? "reset" : "retry")}</button></div></section>`;
    } else if (v) {
      const start = !L.moves.length;
      body = (start ? `<section class="ls-card"><p>${T3("scene", { qty: num(v.aboard), good: v.good_name, paid: money(v.paid_each), port: v.port_name, next: v.next_port_name })}</p>
          ${sayHtml("open")}</section>` : "")
        + (L.answered ? (start ? `<p class="ls-note ls-ok" role="status">${T3("ask_right", { over: Math.round(v.purse_over * 100) })}</p>` : "") : questionHtml(v))
        + (L.reply.done ? resultHtml() : tradeHtml(v) + salesHtml())
        + `<div class="ls-row"><button type="button" id="ls-reset">${T3("reset")}</button></div>`;
    }
    L.host.innerHTML = `<div class="ls"><div class="ls-band"><b>${T3("practice")}</b><small>${T3("practice_note")}</small></div>
      <p class="ls-goal">${T3("goal")}</p>
      ${L.newMonth ? `<p class="ls-note" role="status">${T3("new_month")} <a href="/">${T3("to_game")}</a></p>` : ""}${body}</div>`;
    if (scroller) scroller.scrollTop = at;
    const el = had && find(had);
    if (el && !el.disabled) el.focus({ preventScroll: !focus });
  }

  /* While the bar moves only its fill, the live line and the Sell button change, so the thumb never jumps. */
  function drag(value) {
    L.lined = value;
    const tr = lined(), bar = find("ls-bar"), sell = find("ls-sell");
    bar.setAttribute("style", barStyle(tr));
    find("ls-live").innerHTML = liveHtml();
    sell.disabled = !tr.side;
    sell.textContent = t("btn.sell") + (tr.qty ? " " + num(tr.qty) : "");
  }

  async function move(next, focus) {
    const ok = await ask(L.moves.concat([next]), L.show);
    L.asking = false;
    if (ok) L.lined = null;
    render(L.reply && L.reply.done ? "ls-grade" : focus);
  }

  async function reset() {
    L.lined = null;
    L.asking = false;
    L.show = false;
    L.counted = false;
    if (await ask([], false)) {
      L.firstPort = view().port_name;
      L.lined = L.answered ? null : 0;            // the lesson opens with the whole hold lined up for sale
    }
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "silver";
      L.wrong = !L.answered;
      return render(L.answered ? "ls-bar" : b.id);
    }
    if (b.id === "ls-reset") return reset();
    if (b.id === "ls-sell") {
      const tr = lined();
      if (pursePast(view().good, tr.qty)) { L.asking = true; return render("ls-keep"); }
      return move({ do: "sell", qty: tr.qty }, "ls-bar");
    }
    if (b.id === "ls-keep") { L.asking = false; return render("ls-sell"); }
    if (b.id === "ls-anyway") return move({ do: "sell", qty: lined().qty }, "ls-bar");
    if (b.id === "ls-sail") { L.lined = null; return move({ do: "sail" }, "ls-bar"); }
    if (b.id === "ls-finish") return move({ do: "finish" });
    if (b.id === "ls-show") {
      if (!(await ask(L.moves, true))) return render();
      L.show = true;
      const best = L.reply.better;
      if (view().port === "singapore" && !L.reply.sales.length)
        L.lined = view().aboard - Math.round((best.first_from + best.first_to) / 2);
      return render("ls-bar");
    }
  }

  return {
    /* Take over the right-hand page. info is /api/info as the book loaded it; a change of wording or rating
       replays the attempt so every name and line follows. */
    async mount(host, info) {
      const changed = L.info !== info;
      L.host = host;
      L.info = info;
      host.addEventListener("input", e => { if (e.target.id === "ls-bar") drag(parseInt(e.target.value, 10)); });
      host.addEventListener("click", click);
      host.addEventListener("keydown", e => { if (e.key === "Escape" && L.asking) { L.asking = false; render("ls-sell"); } });
      if (!L.reply) return reset();
      render();
      if (changed) { await ask(L.moves, L.show); render(); }
    },
    /* The table's month, as "game:turn". A new one while the reader practises is worth a word. */
    month(key) {
      const changed = L.month !== null && key !== L.month;
      L.month = key;
      if (changed && L.reply && !L.newMonth) { L.newMonth = true; render(); }
    },
  };
})();
