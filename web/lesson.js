"use strict";

/* THE MANUAL'S PRACTICE LESSON: the dealers' purse (design/manual-spec.md section 10). It lives on the right-hand
   page of the Market chapter: manual.js hands it that space (PurseLesson.mount) and it draws only inside it.
   - Each new attempt is a cargo picked by the server at the table's usual price for it.
   - The game itself is never touched. Each move is added to a list and the whole list is sent to
     /api/manual/practice, where the practice process replays it on a throwaway game. Start again empties it.
   - The sums and the bar are the game's own (market-trade.js), fed from the practice view through the same two
     globals the Captain's screen uses, S and D. The market header, row, buttons and "Sell anyway" box use the
     Captain's screen's own markup and classes (player.js marketTab, marketRow, tradeButton, tradeAllButton,
     purseAskHtml; deck.css), so they look like the game. Two differences, to save space and keep it simple:
     silver is shown in K, M and B, and the advanced Max buttons are left out.
   - All wording is "man.m3.*" (manual_text.py) plus the Market's own lines, so Family-friendly applies.
   - An attempt in progress is kept while the reader turns to other chapters and back.
   - Lau Siu-wah teaches it in large pictures (Tutor, manual.js): one for each port, kept through the voyage,
     and one for the result. No voice or sound yet. */
let S = null, D = null;

/* Silver in few characters, as the whole lesson and the cargo cards show it: $5.1M, $12.4K. */
function shortMoney(n) {
  const v = Math.abs(Number(n) || 0);
  const [by, unit] = v >= 999.95e6 ? [1e9, "B"] : v >= 999950 ? [1e6, "M"] : v >= 1e4 ? [1e3, "K"] : [1, ""];
  return unit ? (n < 0 ? "-" : "") + CUR + (v / by).toFixed(1).replace(/\.0$/, "") + unit : money(n);
}

/* What the two lessons share (this one and lesson-orders.js): asking the practice room, the verdict banner,
   drawing a page and the lessons' labels. */
const LessonKit = (() => {
  const num = n => Math.round(n).toLocaleString("en-US");
  const tickIcon = () => '<svg class="ls-sail-icon ls-tick" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 13l5 5L20 6"/></svg>';
  const T3 = key => te("man.m3." + key);
  let labels = null;
  return {
    num, tickIcon,
    /* The practice room's reply, or null when it could not be asked. */
    async post(body, info) {
      const family = screenFamily() || !!(info && info.data.rating === "family");
      try {
        const res = await fetch("/api/manual/practice", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify(Object.assign({ family }, body)) });
        return await res.json();
      } catch (e) { console.warn("Practice request failed", e); return null; }
    },
    errorOf(r) {
      if (r && !r.unavailable) console.warn("Practice refused the move", r.error);
      return !r || r.unavailable || r.error === "failed" ? "unavailable" : "refused";
    },
    /* Why the practice room said no, in the reader's terms: the refusal codes of practice.py's Refused. */
    whyOf(r) {
      if (!r || r.unavailable || r.error === "failed") return "unavailable";
      if (["choice", "over"].includes(r.error)) return r.error;
      if (["quantity", "money", "repair", "yard", "shares", "wait"].includes(r.error)) return "limits";
      return "move";
    },
    /* The card for a refused or unanswered move: the lesson's own teacher says what went wrong and why. */
    trouble(cid, error, why) {
      const mood = error === "refused" ? ["sly", "speaking", "portrait"] : ["portrait", "idle"];
      return Tutor.panel(cid, "trouble:" + why, mood, `<h2>${T3("err_title." + error)}</h2>
        <p class="note bad" role="alert">${T3("why." + why)}</p>
        <p class="tu-say">${T3("say.err." + error)}</p>
        <div class="ls-row"><button type="button" class="primary" id="ls-reset">${T3(error === "refused" ? "reset" : "retry")}</button></div>`);
    },
    /* The lesson's verdict across the top of a result: a pass is celebrated. title and learned are markup-safe. */
    verdict({ title, grade, complete, learned }) {
      const confetti = complete ? `<span class="ls-confetti" aria-hidden="true">${Array.from({ length: 24 }, (_, i) =>
        `<i style="--x:${(i * 41 + 7) % 100}%;--d:${(i % 8) * 0.11}s;--turn:${(i % 2 ? 1 : -1) * (200 + i * 17)}deg"></i>`).join("")}</span>` : "";
      return `<header class="ls-verdict">${confetti}<span class="ls-verdict-mark" aria-hidden="true">${complete ? tickIcon() : "!"}</span>
        <div><small>${title}</small><h2 id="ls-grade" tabindex="-1">${complete ? T3("complete") : T3("try_title")}</h2></div>
        <p><small>${T3("result")}</small><b>${T3("grade." + grade)}</b></p>
        ${complete ? `<div class="ls-learned"><b>${T3("passed")}</b> ${learned}</div>` : ""}</header>`;
    },
    /* Draw a page. The same picture is carried over, not loaded again, so a redraw never blinks. counting: the
       figures marked data-count run up from nothing. */
    draw(host, html, counting) {
      const held = host.querySelector(".tu-pic");
      host.innerHTML = html;
      const drawn = host.querySelector(".tu-pic");
      if (held && drawn && held.dataset.shown && held.dataset.shown === drawn.dataset.shown) {
        drawn.replaceWith(held);
        const clip = held.querySelector("video");
        if (clip) clip.play().catch(() => {});      // moving a clip pauses it; refused autoplay leaves its first frame
      }
      if (!counting || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
      const figures = Array.from(host.querySelectorAll("[data-count]")), started = performance.now();
      const count = now => {
        const progress = Math.min(1, (now - started) / 1100), ease = 1 - Math.pow(1 - progress, 3);
        for (const el of figures) { if (!el.isConnected) return; el.textContent = shortMoney(Number(el.dataset.count) * ease); }
        if (progress < 1) requestAnimationFrame(count);
      };
      if (figures.length) requestAnimationFrame(count);
    },
    /* assets/manual/lesson.json: the button labels and the voyage's chart and route. */
    async presentation() {
      if (labels) return labels;
      const response = await fetch("/assets/manual/lesson.json?v=20261127orders");
      if (!response.ok) throw new Error("Lesson presentation HTTP " + response.status);
      const cfg = await response.json();
      if (!["next_chapter", "next_lesson", "proceeds", "profit", "cargo_sold"].every(key => typeof cfg.labels?.[key] === "string") ||
        !Array.isArray(cfg.voyage?.route) || cfg.voyage.route.length < 2 ||
        !cfg.voyage.route.every(p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite)) ||
        !["width", "height", "duration"].every(key => Number.isFinite(cfg.voyage[key]) && cfg.voyage[key] > 0) ||
        typeof cfg.voyage.map !== "string") throw new Error("Invalid lesson presentation configuration");
      return (labels = cfg);
    },
  };
})();

const PurseLesson = (() => {
  const KEY_TRIES = "seatrader_manual_m3_misses", KEY_DONE = "seatrader_manual_m3_done";
  const LESSON = "market-m3";
  const L = {
    host: null, info: null, reply: null, moves: [], lined: null, answered: false, wrong: false, asking: 0,
    cargo: null, last: "", show: false, busy: false, error: "", counted: false, month: null, newMonth: false, firstPort: "", voyage: null, presentation: null,
  };
  const T3 = (key, vars) => te("man.m3." + key, vars);
  const { num, tickIcon } = LessonKit;
  const misses = () => parseInt(store(KEY_TRIES) || "0", 10) || 0;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const label = key => esc(L.presentation.labels[key]);
  const sailIcon = () => '<svg class="ls-sail-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v13M12 4c4 2 6 6 6.5 10H12M12 7c-2.5 1.5-4 4-4.5 7H12M4 17h16l-2 4H6l-2-4Z"/></svg>';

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
    const r = await LessonKit.post(Object.assign({ lesson: LESSON, moves, show: !!show }, L.cargo || { last: L.last }), L.info);
    L.busy = false;
    if (!r || !r.ok) {
      L.error = LessonKit.errorOf(r);
      L.why = LessonKit.whyOf(r);
      return false;
    }
    L.error = "";
    L.reply = r;
    L.moves = moves;
    L.cargo = { good: r.view.good, base: r.view.base };
    feed(r.view);
    if (r.done && !L.counted) {
      L.counted = true;
      if (r.result.grade === "good") { if (L.answered) store(KEY_DONE, "1"); }
      else store(KEY_TRIES, String(misses() + 1));
    }
    return true;
  }

  /* ------------------------------------------------------------ the pieces -- */
  /* What this step says, with her picture flush right behind it. Only a new step brings a new picture. */
  function tutorHtml(step, mood, line, inner) {
    return Tutor.panel("comprador", step, mood, `<h2>${T3("title")}</h2>${inner}${line ? `<p class="tu-say">${T3("say." + line)}</p>` : ""}`);
  }

  function questionHtml(v) {
    const choices = [["silver", T3("ask_silver")], ["all", T3("ask_all")], ["units", T3("ask_units", { depth: num(v.depth) })]];
    return `<h3 id="ls-ask">${T3("ask", { qty: num(v.aboard) })}</h3>
      <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
      <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T3("ask_wrong")}</p>`;
  }

  /* Under the market row: the same average and purse warning the game works out for its button. */
  function liveHtml() {
    const v = view(), tr = lined();
    if (!L.answered) return `<span class="muted">${T3("locked")}</span>`;
    if (!tr.side) return `<span class="muted">${T3("none")}</span>`;
    const { avg, x } = avgOf(v.good, tr.qty, "sell");
    const warn = x <= 1 / v.avg_red ? "red" : x <= 1 / v.avg_amber ? "amber" : "";
    const left = purseLeft(v.good), past = pursePast(v.good, tr.qty);
    const purse = past ? `<span class="ls-tag red">${te("market.purse_short", { left: shortMoney(left) })}</span>`
      : left <= v.purse_size * 0.5 ? `<span class="ls-tag amber">${te("market.purse", { left: shortMoney(left) })}</span>` : "";
    return `<span class="ls-tag ${warn}">${te("market.avg", { avg: shortMoney(avg), x: x.toFixed(2) })}</span>${purse}
      <span>${T3("worth", { worth: shortMoney(fullSale(v.good, tr.qty)), left: shortMoney(left) })}</span>`;
  }

  /* The game's Sell button with its profit or loss joined on. */
  function sellHtml() {
    const v = view(), tr = lined();
    if (!L.answered || !tr.side) return `<div class="mk-act"><button type="button" class="mk-go" id="ls-sell" disabled><b>${te("market.drag")}</b></button><span class="mk-pl-slot"></span></div>`;
    const total = quote(v.good, tr.qty, "sell"), pl = Math.round(total - v.paid_each * tr.qty);
    return `<div class="mk-act has-pl"><button type="button" class="mk-go sell" id="ls-sell"><b>${te("btn.sell")} ${num(tr.qty)}</b><small>${shortMoney(total)}</small></button>
      <span class="mk-pl-slot"><em class="mk-pl ${pl >= 0 ? "up" : "down"}">${te(pl >= 0 ? "market.pl_up" : "market.pl_down", { profit: shortMoney(Math.abs(pl)) })}</em></span></div>`;
  }

  /* The row's Trade all (everything aboard). */
  function allHtml() {
    const v = view(), on = L.answered && v.aboard > 0;
    return `<div class="mk-alls"><button type="button" class="mk-all${on ? " sell" : ""}" id="ls-all"${on ? "" : " disabled"}><b>${T3("all")}</b><small>${
      v.aboard ? T3("all_sell", { n: num(v.aboard) }) : T3("all_none")}</small></button></div>`;
  }

  /* The header's Trade all cargo and Cancel trade. */
  function headHtml() {
    const tr = lined(), isLined = L.answered && !!tr.side, on = L.answered && view().aboard > 0;
    return `<button type="button" class="mk-allcargo${isLined ? " lined" : on ? " sell" : ""}" id="ls-cargo"${on ? "" : " disabled"}>
        <b>${T3("all_cargo")}</b><small>${isLined ? T3("all_cargo_one") : T3("all_cargo_sell")}</small></button>
      <button type="button" class="mk-cancel${isLined ? " lined" : ""}" id="ls-cancel"${isLined ? "" : " disabled"}><b>${T3("cancel")}</b></button>`;
  }

  function haveHtml() {
    const tr = lined();
    return (tr.side ? `<s>${num(tr.have)}</s> → ` : "") + th("market.aboard", { n: `<b class="mk-at">${num(tr.at)}</b>` });
  }

  /* "Sell anyway" or "Keep it": the game's own box, over the market card. L.asking is the quantity asked about. */
  function confirmHtml() {
    const v = view(), qty = L.asking, full = fullSale(v.good, qty), total = purseCut(v.good, full);
    return `<div class="veil pg-veil"><section class="modal purse-ask" role="alertdialog" aria-labelledby="ls-conf" aria-describedby="ls-conf-text">
      <header><p class="eyebrow">${te("market.confirm_eyebrow")}</p><h2 id="ls-conf">${te("market.confirm_title")}</h2></header>
      <ul id="ls-conf-text"><li>${te("market.confirm_line", { qty: num(qty), good: v.good_name, full: shortMoney(full), left: shortMoney(purseLeft(v.good)),
        over: Math.round(v.purse_over * 100), total: shortMoney(total), lost: shortMoney(full - total) })}</li></ul>
      <p class="muted">${te("market.confirm_tip")}</p>
      <footer><button type="button" class="primary" id="ls-keep">${te("market.confirm_no")}</button>
        <button type="button" class="ghost" id="ls-anyway">${te("market.confirm_yes")}</button></footer></section></div>`;
  }

  function tradeHtml(v) {
    const tr = lined(), second = v.port !== "singapore", off = L.answered ? "" : " disabled";
    const shown = L.show && L.reply.better;
    const paid = quote(v.good, 1, "sell") >= v.paid_each ? "up" : "down";
    return `<div class="ls-market${L.asking ? " asking" : ""}"><section class="card mk"${L.asking ? " inert" : ""}>
      <header class="mk-head"><h2>${te("market.title", { port: v.port_name })}</h2><span class="mk-hold">${T3("aboard", { n: num(v.aboard), port: v.port_name })}</span>
        <span class="mk-allslot">${headHtml()}</span></header>
      <table class="mk-table"><thead><tr><th colspan="2">${te("col.cargo")}</th><th class="n">${te("col.price")} · ${te("col.aboard")}</th><th class="mk-scale"><span>${te("btn.sell")}</span><span>${te("btn.buy")}</span></th><th></th><th></th></tr></thead>
      <tbody><tr class="${tr.side}"><td class="mk-ico">${Tutor.cargo(v.good)}</td><td class="mk-name"><b>${esc(v.good_name)}</b></td>
        <td class="n mk-num"><b class="mk-price">${shortMoney(v.price)}</b><span class="mk-have">${haveHtml()}</span><span class="mk-paid ${paid}">${te("market.paid", { paid: shortMoney(v.paid_each) })}</span></td>
        <td class="mk-bar"><input type="range" class="mk-range" id="ls-bar" min="0" max="${tr.max}" step="1" value="${tr.at}" style="${barStyle(tr)}"
          aria-label="${T3("bar", { good: v.good_name })}" title="${T3("bar_help")}"${off}></td>
        <td class="mk-do">${sellHtml()}</td><td class="mk-alltd">${allHtml()}</td></tr></tbody></table>
      <div class="ls-live" id="ls-live" aria-live="polite">${liveHtml()}</div>
      ${shown ? `<p class="note">${second ? T3("show_second") : T3("show_first", { from: num(shown.first_from), to: num(shown.first_to), port: v.next_port_name })}</p>` : ""}
      <div class="ls-row">
        <button type="button" class="slim" id="ls-reset">${T3("reset")}</button>
        ${second ? `<button type="button" class="slim primary" id="ls-finish"${off}>${T3("finish")}</button>`
          : `${L.answered ? `<button type="button" class="primary ls-set-sail" id="ls-sail" title="${T3("sail", { port: v.next_port_name })}">${sailIcon()} ${te("sail.go", { port: v.next_port_name })}</button>` : ""}`}
        <span class="ls-help-slot">${misses() >= 2 && L.answered && !L.show ? `<button type="button" class="slim" id="ls-show">${T3("show")}</button>` : ""}</span>
      </div></section>${L.asking ? confirmHtml() : ""}</div>`;
  }

  function salesHtml() {
    const sales = L.reply.sales;
    if (!sales.length) return "";
    return `<section class="card"><h2>${T3("sales")}</h2><ul>${sales.map(s => `<li>${T3("sale", { port: s.port_name, qty: num(s.qty), paid: shortMoney(s.paid) })}
      (${s.lost > 0 ? T3("sale_lost", { lost: shortMoney(s.lost) }) : T3("sale_full")})</li>`).join("")}</ul></section>`;
  }

  /* One port's sales: the cargo large and flush right, the silver paid, and, only when a sale ran past the purse,
     a bar of what was paid in full, paid at the reduced rate and left behind. */
  function portHtml(port, sales) {
    const sum = k => sales.reduce((n, s) => n + s[k], 0);
    const worth = sum("worth"), paid = sum("paid"), lost = sum("lost"), qty = sum("qty");
    const full = worth - sum("over"), cut = Math.max(0, paid - full), pct = n => (100 * n / worth).toFixed(2) + "%";
    const label = `${T3("paid_full")} ${money(full)}, ${T3("paid_cut")} ${money(cut)}, ${T3("paid_lost")} ${money(lost)}`;
    const art = Media.choose("port", [port], "banner", { mode: "fixed", strict: true });
    const picture = art?.t === "image" ? art.u : L.info.data.graphics?.ports?.[port];
    return `<article class="ls-port-result${lost > 0 ? " lost" : ""}">${picture ? `<img class="ls-port-photo" src="${esc(picture)}" alt="">` : ""}
      <span class="ls-port-cargo">${Tutor.cargo(view().good, "ls-cargo-art")}</span>
      <h3>${esc(sales[0].port_name)}</h3><strong title="${money(paid)}">${shortMoney(paid)}</strong>
      <span class="ls-port-qty">${num(qty)} ${esc(view().good_name)}</span>
      ${lost > 0 ? `<div class="ls-split" role="img" aria-label="${label}"><i class="full" style="width:${pct(full)}"></i><i class="cut" style="width:${pct(cut)}"></i><i class="lost" style="width:${pct(lost)}"></i></div>
      <p>${T3("sale_lost", { lost: shortMoney(lost) })}</p>` : ""}</article>`;
  }

  /* The ports in the order they were sold in, joined by an arrow. */
  function portsHtml(sales) {
    const ports = [...new Set(sales.map(s => s.port))];
    return ports.map(port => portHtml(port, sales.filter(s => s.port === port)))
      .join('<span class="ls-port-arrow" aria-hidden="true">→</span>');
  }

  function resultHtml() {
    const r = L.reply.result, v = view(), sales = L.reply.sales, better = L.reply.better;
    const clean = sales.find(s => s.lost <= 0);
    const well = r.grade === "good" ? T3("well_good") : clean ? T3("well_some", { port: clean.port_name })
      : sales.length ? T3("well_none") : T3("badly_good");
    const badly = [r.lost > 0 ? T3("badly_lost", { lost: shortMoney(r.lost), share: (r.lost_share * 100).toFixed(1) }) : "",
      v.aboard ? T3("badly_aboard", { n: num(v.aboard) }) : ""].filter(Boolean);
    const line = { good: "good", risky: "risky", disaster: "bad", unfinished: "nudge" }[r.grade];
    const mood = { good: "happy", risky: "sly", disaster: "angry", unfinished: "sly" }[r.grade];
    const complete = r.grade === "good" && L.answered;
    return `<div class="ls-result ${r.grade}">${tutorHtml("result:" + r.grade, mood, line, "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: T3("title"), grade: r.grade, complete, learned: T3("learned") })}
      <div class="ls-result-stats" aria-label="${T3("total", { paid: money(r.paid), profit: money(r.profit) })}"><div><small>${label("proceeds")}</small><strong data-count="${r.paid}">${shortMoney(r.paid)}</strong></div>
      <div class="${r.profit >= 0 ? "positive" : "negative"}"><small>${label("profit")}</small><strong data-count="${r.profit}">${shortMoney(r.profit)}</strong></div>
      <div class="ls-sold"><small>${label("cargo_sold")}</small><strong>${num(sales.reduce((sum, s) => sum + s.qty, 0))}</strong><span>${esc(v.good_name)}</span>${Tutor.cargo(v.good, "ls-cargo-art")}</div></div>
      <section class="ls-result-ports">${portsHtml(sales)}</section>
      ${sales.some(s => s.lost > 0) ? `<div class="ls-key"><span><i class="full"></i>${T3("paid_full")}</span><span><i class="cut"></i>${T3("paid_cut")}</span><span><i class="lost"></i>${T3("paid_lost")}</span></div>` : ""}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly.join(" ") || T3("badly_good")}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T3("better_text", { from: num(better.first_from), to: num(better.first_to), port: L.firstPort, next: v.next_port_name })}</p>
      ${complete ? "" : `<p>${T3("not_complete")}</p>`}<p class="ls-real-game">${T3("live")}</p></section>
      <footer class="ls-result-actions"><button type="button" id="ls-reset">${T3("reset")}</button>
      <button type="button" id="ls-next"${complete ? "" : " disabled"}>${tickIcon()} ${label("next_chapter")}</button></footer></div></div>`;
  }

  const seaWords = () => `<p class="ls-goal">${T3("goal")}</p><h3>${te("sail.go", { port: L.voyage.to })}</h3>`;

  /* The picture and words above the market, for wherever the attempt has got to. */
  function stepHtml(v) {
    if (L.voyage) return tutorHtml(L.voyage.step, "happy", "", seaWords());
    const goal = `<p class="ls-goal">${T3("goal")}</p>`;
    const scene = `<p>${T3("scene", { qty: num(v.aboard), good: v.good_name, paid: shortMoney(v.paid_each), port: v.port_name, next: v.next_port_name })}</p>`;
    const here = "port:" + v.port;
    if (!L.answered) return tutorHtml(here, "portrait", "open", goal + (L.moves.length ? "" : scene) + questionHtml(v));
    const start = !L.moves.length;
    return tutorHtml(here, "happy", start ? "open" : "",
      goal + (start ? scene + `<p class="note" role="status">${T3("ask_right", { over: Math.round(v.purse_over * 100) })}</p>` : ""));
  }

  /* ------------------------------------------------------------- the page -- */
  const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  const panel = () => L.host.querySelector(".card.tu");

  /* Slide the persona's panel from the height it had to the height it has now. */
  function slide(from) {
    const tu = panel();
    if (!tu || !from || still()) return;
    const to = tu.offsetHeight + "px";
    tu.animate([{ height: from + "px", minHeight: from + "px" }, { height: to, minHeight: to }],
      { duration: 650, easing: "ease-in-out" });
  }

  /* Draw into the book's right page. focus names the control to move to; else the one in use keeps it. The
     page keeps its place when only the contents change. */
  function render(focus) {
    if (!L.host || !L.host.isConnected) return;
    // Setting sail changes only the words and what is under them: her picture is not touched until port.
    const page = L.voyage && !L.error && L.host.querySelector(".ls"), lower = page && page.querySelector(".ls-lower");
    if (lower) {
      if (!page.classList.contains("ls-sailing")) {
        page.classList.add("ls-sailing");
        page.querySelector(".tu-words").innerHTML = `<h2>${T3("title")}</h2>${seaWords()}`;
      }
      lower.innerHTML = voyageHtml();
      return;
    }
    const v = view();
    if (v) feed(v);                       // the other lesson shares S and D
    const had = focus || (L.host.contains(document.activeElement) && document.activeElement.id);
    const scroller = L.host.closest(".mn-page");
    const at = scroller ? scroller.scrollTop : 0;
    let body = "";
    if (L.error) {
      body = LessonKit.trouble("comprador", L.error, L.why);
    } else if (v) {
      body = L.reply.done ? resultHtml()
        : stepHtml(v) + `<div class="ls-lower">${L.voyage ? voyageHtml() : tradeHtml(v) + salesHtml()}</div>`;
    }
    LessonKit.draw(L.host, `<div class="ls${L.voyage ? " ls-sailing" : ""}">${L.newMonth ? `<p class="note" role="status">${T3("new_month")} <a href="/">${T3("to_game")}</a></p>` : ""}${body}</div>`,
      !!L.reply?.done);
    if (scroller) scroller.scrollTop = at;
    const el = had && find(had);
    if (el && !el.disabled) el.focus({ preventScroll: !focus });
  }

  /* While the bar moves only its fill, the live line and the Sell button change, so the thumb never jumps. */
  function drag(value) {
    L.lined = value;
    const tr = lined(), bar = find("ls-bar"), row = bar.closest("tr");
    bar.setAttribute("style", barStyle(tr));
    row.className = tr.side;
    row.querySelector(".mk-have").innerHTML = haveHtml();
    row.querySelector(".mk-do").innerHTML = sellHtml();
    L.host.querySelector(".mk-allslot").innerHTML = headHtml();
    find("ls-live").innerHTML = liveHtml();
  }

  async function move(next, focus) {
    const ok = await ask(L.moves.concat([next]), L.show);
    L.asking = 0;
    if (ok) L.lined = null;
    render(L.reply && L.reply.done ? "ls-grade" : focus);
  }

  function voyageHtml() {
    const v=L.voyage, cfg=L.presentation.voyage, reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const points=cfg.route, path=points.map((p,i)=>`${i?'L':'M'}${p.join(' ')}`).join(' ');
    const start=points[0], end=points.at(-1), elapsed=Math.min(cfg.duration,Date.now()-v.started);
    return `<section class="card ls-voyage${v.arrived?' arrived':''}" role="status" aria-live="polite" style="min-height:${v.height}px">
      <header><b>${esc(v.from)}</b><span aria-hidden="true">→</span><b>${esc(v.to)}</b></header>
      <svg class="ls-voyage-chart" viewBox="0 0 ${cfg.width} ${cfg.height}" aria-label="${esc(v.from)} → ${esc(v.to)}" role="img">
      <image href="${esc(cfg.map)}" width="${cfg.width}" height="${cfg.height}"/>
      <path class="ls-sea-course" d="${path}"/>
      ${[[start,v.from],[end,v.to]].map(([p,name])=>`<g class="ls-voyage-port" transform="translate(${p.join(' ')})"><circle r="10"/><text x="18" y="-16">${esc(name)}</text></g>`).join('')}
      <g class="ls-voyage-ship"${reduced||v.arrived?` transform="translate(${end.join(' ')})"`:''}>
      ${!reduced&&!v.arrived?`<animateMotion dur="${cfg.duration}ms" begin="-${elapsed}ms" fill="freeze" rotate="auto" path="${path}"/>`:''}
      <g transform="rotate(90)"><path class="ls-ship-wake" d="M-8 42L-26 102M8 42L26 102M0 52V110"/>
      ${v.ship?`<image href="${esc(v.ship)}" x="-74" y="-74" width="148" height="148"/>`:'<path class="ls-ship-shape" d="M0 -60L24 40L0 25L-24 40Z"/>'}</g></g></svg>
      <p>${v.arrived ? te("market.title",{port:v.to}) : te("sail.go",{port:v.to})}</p></section>`;
  }

  async function sailingShip() {
    const type=Object.keys(L.info.data.ships || {})[0];
    const art=Media.choose("ship",[type],"topdown",{mode:"fixed",strict:true});
    if (!art || art.t!=='image') return "";
    try {
      const image=new Image(); image.crossOrigin="anonymous"; image.src=art.u;
      await image.decode();
      const canvas=document.createElement("canvas"), size=240;
      canvas.width=canvas.height=size;
      const ctx=canvas.getContext("2d",{willReadFrequently:true});
      ctx.drawImage(image,0,0,size,size);
      const pixels=ctx.getImageData(0,0,size,size), data=pixels.data, seen=new Uint8Array(size*size), stack=[];
      const seed=i=>{if(!seen[i] && data[i*4]>226 && data[i*4+1]>226 && data[i*4+2]>226){seen[i]=1;stack.push(i);}};
      for(let i=0;i<size;i++){seed(i);seed((size-1)*size+i);seed(i*size);seed(i*size+size-1);}
      while(stack.length){const i=stack.pop(),x=i%size;data[i*4+3]=0;if(x)seed(i-1);if(x<size-1)seed(i+1);if(i>=size)seed(i-size);if(i<size*(size-1))seed(i+size);}
      ctx.putImageData(pixels,0,0); return canvas.toDataURL();
    } catch(error) { console.warn("Lesson ship artwork could not load",error); return ""; }
  }

  async function sail() {
    if (L.busy || L.voyage) return;
    const v=view(), voyage={from:v.port_name,to:v.next_port_name,started:Date.now(),arrived:false,
      height:Math.max(230,L.host.querySelector('.ls-market')?.offsetHeight || 0),ship:"",step:"port:"+v.port};
    const tall=panel()?.offsetHeight;
    L.voyage=voyage; L.lined=null; render();
    slide(tall); L.host.scrollIntoView({block:"start"});
    sailingShip().then(ship=>{if(L.voyage===voyage){voyage.ship=ship;render();}});
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const [ok]=await Promise.all([ask(L.moves.concat([{do:"sail"}]),L.show),new Promise(resolve=>setTimeout(resolve,reduced?350:L.presentation.voyage.duration))]);
    if(ok){voyage.arrived=true;render();await new Promise(resolve=>setTimeout(resolve,700));}
    const short=panel()?.offsetHeight;
    L.voyage=null; render(ok?"ls-bar":null);
    slide(short); L.host.scrollIntoView({block:"start"});
  }

  async function reset() {
    L.lined = null;
    L.asking = 0;
    L.show = false;
    L.counted = false;
    if (L.cargo) L.last = L.cargo.good;
    L.cargo = null;                               // a new attempt: the server picks the next cargo
    if (await ask([], false)) L.firstPort = view().port_name;
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy || L.voyage) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "silver";
      L.wrong = !L.answered;
      return render(L.answered ? "ls-bar" : b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : PurseLesson.mount(L.host,L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next",{bubbles:true}));
    // The Sell button and a lined-up Trade all cargo make the bar's trade; Trade all sells everything aboard.
    if (b.id === "ls-sell" || b.id === "ls-all" || b.id === "ls-cargo") {
      const qty = b.id !== "ls-all" && lined().side ? lined().qty : view().aboard;
      if (pursePast(view().good, qty)) { L.asking = qty; return render("ls-keep"); }
      return move({ do: "sell", qty }, "ls-bar");
    }
    if (b.id === "ls-cancel") { L.lined = null; return render("ls-bar"); }
    if (b.id === "ls-keep") { L.asking = 0; return render("ls-bar"); }
    if (b.id === "ls-anyway") return move({ do: "sell", qty: L.asking }, "ls-bar");
    if (b.id === "ls-sail") return sail();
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
      host.oninput=e=>{if(e.target.id==='ls-bar')drag(parseInt(e.target.value,10));};
      host.onclick=click;
      host.onkeydown=e=>{if(e.key==='Escape' && L.asking){L.asking=0;render('ls-bar');}};
      if (!L.presentation) {
        try { L.presentation = await LessonKit.presentation(); L.error = ""; }
        catch (error) { console.error("Manual lesson presentation could not load", error); L.error = L.why = "unavailable"; render(); return; }
      }
      if (!L.reply) return reset();
      render();
      if (changed) { await ask(L.moves, L.show); render(); }
    },
    done: KEY_DONE,                 // this device's note that the lesson was passed
    /* The table's month, as "game:turn". A new one while the reader practises is worth a word. */
    month(key) {
      const changed = L.month !== null && key !== L.month;
      L.month = key;
      if (changed && L.reply && !L.newMonth) { L.newMonth = true; render(); }
    },
  };
})();
