"use strict";

/* THE MANUAL'S BUYING LESSON: big orders (design/manual-spec.md section 11, M2). It takes the right-hand page of
   the Market chapter in the pattern of the purse lesson (lesson.js, whose LessonKit it shares) and follows
   design/manual-style.md: the Market's own header, row, drag bar, Buy button, sells-back chip, row heat and
   "Buy anyway" box, fed from the practice view through S and D.
   - The hold starts empty. A buy in the lesson goes to the practice process, never to the game.
   - Trade all is greyed "No profit known", as the Market shows it when no other port's price is known.
   - Wording is "man.m2.*" (manual_text.py), the words both lessons share are "man.m3.*", and the Market's own
     lines are "market.*". */
const OrdersLesson = (() => {
  const KEY_TRIES = "seatrader_manual_m2_misses", KEY_DONE = "seatrader_manual_m2_done";
  const LESSON = "market-m2";
  const L = {
    host: null, info: null, reply: null, moves: [], lined: null, answered: false, wrong: false, asking: 0,
    cargo: null, last: "", show: false, busy: false, error: "", counted: false, month: null, newMonth: false,
    presentation: null,
  };
  const T2 = (key, vars) => te("man.m2." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words both lessons use
  const { num, tickIcon } = LessonKit;
  const misses = () => parseInt(store(KEY_TRIES) || "0", 10) || 0;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const share = (back, cost) => Math.round(100 * back / cost);

  /* Give the shared trade sums what they read. */
  function feed(v) {
    S = { me: { prices: { [v.good]: v.price }, spread: v.spread, purse: { [v.good]: [v.purse_left, v.purse_size] } } };
    D = { impact: v.impact, goods: { [v.good]: { name: v.good_name, depth: v.depth } },
          market: { purse_over: v.purse_over, avg_amber: v.avg_amber, avg_red: v.avg_red,
                    sellback_depths: v.sellback_depths, buy_confirm_share: v.buy_confirm_share } };
  }

  /* The most the silver and the free hold allow. */
  function most() {
    const v = view();
    let lo = 0, hi = v.capacity - v.aboard;
    while (lo < hi) {
      const mid = Math.ceil((lo + hi) / 2);
      if (quote(v.good, mid, "buy") <= v.cash) lo = mid; else hi = mid - 1;
    }
    return lo;
  }

  /* The bar is how much will be aboard, as on the Market. This lesson only buys, so it never goes below the tick. */
  function lined() {
    const v = view(), max = v.aboard + most();
    const at = L.lined === null ? v.aboard : Math.max(v.aboard, Math.min(max, L.lined));
    return { have: v.aboard, max, at, qty: at - v.aboard, side: at > v.aboard ? "buy" : "", sealed: 0 };
  }

  function rowClass(tr) {
    if (!tr.side || !bigBuy(view().good, tr.qty)) return tr.side;
    const heat = backHeat(quote(view().good, tr.qty, "buy"), sellBackOf(view().good, tr.qty));
    return tr.side + (heat === "ok" ? "" : " heat-" + heat);
  }

  async function ask(moves, show) {
    if (L.busy) return false;
    L.busy = true;
    const r = await LessonKit.post(Object.assign({ lesson: LESSON, moves, show: !!show }, L.cargo || { last: L.last }), L.info);
    L.busy = false;
    if (!r || !r.ok) {
      L.error = LessonKit.errorOf(r);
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
  function tutorHtml(step, mood, line, inner) {
    return Tutor.panel("comprador", step, mood, `<h2>${T2("title")}</h2>${inner}${line ? `<p class="tu-say">${T2("say." + line)}</p>` : ""}`);
  }

  /* One picture for the whole of the buying; the result brings its own. */
  function stepHtml(v) {
    const start = !L.moves.length;
    const goal = `<p class="ls-goal">${T2("goal", { fill: num(v.fill), good: v.good_name, pct: Math.round(v.buy_confirm_share * 100) })}</p>`;
    const scene = start ? `<p>${T2("scene", { port: v.port_name, cap: num(v.capacity), good: v.good_name, price: shortMoney(v.price) })}</p>` : "";
    if (!L.answered) {
      const choices = [["all", T2("ask_all")], ["none", T2("ask_none")], ["half", T2("ask_half")]];
      return tutorHtml("order", "portrait", "open", `${goal}${scene}<h3 id="ls-ask">${T2("ask", { qty: num(v.ask), good: v.good_name })}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T2("ask_wrong")}</p>`);
    }
    return tutorHtml("order", "happy", start ? "open" : "",
      goal + (start ? `${scene}<p class="note" role="status">${T2("ask_right")}</p>` : ""));
  }

  /* Under the market row: the average and what would come back, as the game works them out. */
  function liveHtml() {
    const v = view(), tr = lined();
    if (!L.answered) return `<span class="muted">${T3("locked")}</span>`;
    if (!tr.side) {
      const p = L.reply.position;
      return p.qty ? `<span>${T2("position", { n: num(p.qty), paid: shortMoney(p.paid), back: shortMoney(p.back), pct: share(p.back, p.paid) })}</span>`
        : `<span class="muted">${T3("none")}</span>`;
    }
    const { avg, x } = avgOf(v.good, tr.qty, "buy"), cost = quote(v.good, tr.qty, "buy"), back = sellBackOf(v.good, tr.qty);
    const warn = x >= v.avg_red ? "red" : x >= v.avg_amber ? "amber" : "";
    return `<span class="ls-tag ${warn}">${te("market.avg", { avg: shortMoney(avg), x: x.toFixed(2) })}</span>
      <span>${T2("back_line", { back: shortMoney(back), pct: share(back, cost) })}</span>`;
  }

  /* The game's Buy button; a big buy carries what it would sell back for. */
  function buyHtml() {
    const v = view(), tr = lined();
    if (!L.answered || !tr.side) return `<div class="mk-act"><button type="button" class="mk-go" id="ls-buy" disabled><b>${te(tr.max > tr.have ? "market.drag" : "market.no_room")}</b></button><span class="mk-pl-slot"></span></div>`;
    const cost = quote(v.good, tr.qty, "buy"), back = sellBackOf(v.good, tr.qty);
    const chip = bigBuy(v.good, tr.qty) ? `<em class="mk-pl back ${backHeat(cost, back)}"><small>${te("market.back")}</small><b>${shortMoney(back)}</b></em>` : "";
    return `<div class="mk-act${chip ? " has-pl" : ""}"><button type="button" class="mk-go buy" id="ls-buy"><b>${te("btn.buy")} ${num(tr.qty)}</b><small>${shortMoney(cost)}</small></button>
      <span class="mk-pl-slot">${chip}</span></div>`;
  }

  function headHtml() {
    const isLined = L.answered && !!lined().side;
    return `<button type="button" class="mk-allcargo${isLined ? " lined" : ""}" id="ls-cargo"${isLined ? "" : " disabled"}>
        <b>${T3("all_cargo")}</b><small>${isLined ? T3("all_cargo_one") : T3("all_none")}</small></button>
      <button type="button" class="mk-cancel${isLined ? " lined" : ""}" id="ls-cancel"${isLined ? "" : " disabled"}><b>${T3("cancel")}</b></button>`;
  }

  function haveHtml() {
    const tr = lined();
    return (tr.side ? `<s>${num(tr.have)}</s> → ` : "") + th("market.aboard", { n: `<b class="mk-at">${num(tr.at)}</b>` });
  }

  /* "Buy anyway" or "Keep it": the game's own box, over the market card. */
  function confirmHtml() {
    const v = view(), qty = L.asking, cost = quote(v.good, qty, "buy"), back = sellBackOf(v.good, qty);
    return `<div class="veil pg-veil"><section class="modal purse-ask" role="alertdialog" aria-labelledby="ls-conf" aria-describedby="ls-conf-text">
      <header><p class="eyebrow">${te("market.buy_confirm_eyebrow")}</p><h2 id="ls-conf">${te("market.buy_confirm_title")}</h2></header>
      <ul id="ls-conf-text"><li>${te("market.buy_confirm_line", { qty: num(qty), good: v.good_name, cost: shortMoney(cost), back: shortMoney(back), pct: share(back, cost) })}</li></ul>
      <p class="muted">${te("market.buy_confirm_tip")}</p>
      <footer><button type="button" class="primary" id="ls-keep">${te("market.confirm_no")}</button>
        <button type="button" class="ghost" id="ls-anyway">${te("market.buy_confirm_yes")}</button></footer></section></div>`;
  }

  function tradeHtml(v) {
    const tr = lined(), off = L.answered ? "" : " disabled", shown = L.show && L.reply.better;
    const paid = v.aboard && quote(v.good, 1, "sell") >= v.paid_each ? "up" : "down";
    return `<div class="ls-market${L.asking ? " asking" : ""}"><section class="card mk"${L.asking ? " inert" : ""}>
      <header class="mk-head"><h2>${te("market.title", { port: v.port_name })}</h2><span class="mk-hold">${te("market.hold_short", { used: num(v.aboard), cap: num(v.capacity) })}</span>
        <span class="mk-allslot">${headHtml()}</span></header>
      <table class="mk-table"><thead><tr><th colspan="2">${te("col.cargo")}</th><th class="n">${te("col.price")} · ${te("col.aboard")}</th><th class="mk-scale"><span>${te("btn.sell")}</span><span>${te("btn.buy")}</span></th><th></th><th></th></tr></thead>
      <tbody><tr class="${rowClass(tr)}"><td class="mk-ico">${Tutor.cargo(v.good)}</td><td class="mk-name"><b>${esc(v.good_name)}</b></td>
        <td class="n mk-num"><b class="mk-price">${shortMoney(v.price)}</b><span class="mk-have">${haveHtml()}</span>${v.aboard ? `<span class="mk-paid ${paid}">${te("market.paid", { paid: shortMoney(v.paid_each) })}</span>` : ""}</td>
        <td class="mk-bar"><input type="range" class="mk-range" id="ls-bar" min="0" max="${tr.max}" step="1" value="${tr.at}" style="${barStyle(tr)}"
          aria-label="${T2("bar", { good: v.good_name })}" title="${T2("bar_help")}"${off}></td>
        <td class="mk-do">${buyHtml()}</td><td class="mk-alltd"><div class="mk-alls"><button type="button" class="mk-all" disabled><b>${T3("all")}</b><small>${te("market.all_no_profit")}</small></button></div></td></tr></tbody></table>
      <div class="ls-live" id="ls-live" aria-live="polite">${liveHtml()}</div>
      ${shown ? `<p class="note">${T2("better_text", { from: num(shown.from), to: num(shown.to) })}</p>` : ""}
      <div class="ls-row">
        <button type="button" class="slim" id="ls-reset">${T3("reset")}</button>
        ${v.aboard ? `<button type="button" class="primary ls-set-sail" id="ls-finish">${tickIcon()} ${T3("finish")}</button>` : "<span></span>"}
        <span class="ls-help-slot">${misses() >= 2 && L.answered && !L.show && !v.aboard ? `<button type="button" class="slim" id="ls-show">${T3("show")}</button>` : ""}</span>
      </div></section>${L.asking ? confirmHtml() : ""}</div>`;
  }

  function ordersHtml() {
    const orders = L.reply.orders, v = view();
    if (!orders.length) return "";
    return `<section class="card"><h2>${T2("orders")}</h2><ul>${orders.map(o =>
      `<li>${T2("order", { qty: num(o.qty), good: v.good_name, cost: shortMoney(o.cost), average: shortMoney(o.average) })}</li>`).join("")}</ul></section>`;
  }

  /* One of the two price cards: the cargo large and flush right. */
  function priceHtml(title, value, under) {
    const v = view();
    const art = Media.choose("port", [v.port], "banner", { mode: "fixed", strict: true });
    const picture = art?.t === "image" ? art.u : L.info.data.graphics?.ports?.[v.port];
    return `<article class="ls-port-result">${picture ? `<img class="ls-port-photo" src="${esc(picture)}" alt="">` : ""}
      <span class="ls-port-cargo">${Tutor.cargo(v.good, "ls-cargo-art")}</span>
      <h3>${title}</h3><strong>${shortMoney(value)}</strong><span class="ls-port-qty">${under}</span></article>`;
  }

  function resultHtml() {
    const r = L.reply.result, v = view(), better = L.reply.better, good = r.grade === "good";
    const pct = share(r.back, r.paid), lost = r.paid - r.back;
    const line = { good: "good", risky: "risky", disaster: "bad", unfinished: "nudge" }[r.grade];
    const mood = { good: "happy", risky: "sly", disaster: "angry", unfinished: "sly" }[r.grade];
    const complete = good && L.answered;
    const well = good ? T2("well_good") : r.grade === "unfinished" ? T2("well_small") : T2("well_filled");
    const badly = good ? T3("badly_good") : r.grade === "unfinished" ? T2("badly_short", { n: num(r.qty), fill: num(v.fill) })
      : T2("badly_back", { lost: shortMoney(lost), pct: 100 - pct });
    const backLabel = `${T2("key_back")} ${money(r.back)}, ${T2("key_gone")} ${money(lost)}`;
    return `<div class="ls-result ${r.grade}">${tutorHtml("order:result:" + r.grade, mood, line, "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: T2("title"), grade: r.grade, complete, learned: T2("learned") })}
      <div class="ls-result-stats"><div><small>${T2("paid")}</small><strong data-count="${r.paid}">${shortMoney(r.paid)}</strong></div>
      <div class="${good ? "positive" : "negative"}"><small>${T2("back")}</small><strong data-count="${r.back}">${shortMoney(r.back)}</strong><span>${pct}%</span></div>
      <div class="ls-sold"><small>${T2("units")}</small><strong>${num(r.qty)}</strong><span>${esc(v.good_name)}</span>${Tutor.cargo(v.good, "ls-cargo-art")}</div></div>
      <section class="ls-result-ports">${priceHtml(T2("posted"), v.base, esc(v.port_name))}<span class="ls-port-arrow" aria-hidden="true">→</span>${
        priceHtml(T2("average"), r.average, T2("times", { x: r.times.toFixed(2) }))}</section>
      ${good ? "" : `<div class="ls-split ls-split-back" role="img" aria-label="${backLabel}"><i class="full" style="width:${pct}%"></i><i class="lost" style="width:${100 - pct}%"></i></div>
      <div class="ls-key"><span><i class="full"></i>${T2("key_back")}</span><span><i class="lost"></i>${T2("key_gone")}</span></div>`}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T2("better_text", { from: num(better.from), to: num(better.to) })}</p>
      ${complete ? "" : `<p>${T3("not_complete")}</p>`}<p class="ls-real-game">${T2("live")}</p></section>
      <footer class="ls-result-actions"><button type="button" id="ls-reset">${T3("reset")}</button>
      <button type="button" id="ls-next"${complete ? "" : " disabled"}>${tickIcon()} ${esc(L.presentation.labels.next_lesson)}</button></footer></div></div>`;
  }

  /* ------------------------------------------------------------- the page -- */
  /* Draw into the book's right page. focus names the control to move to; else the one in use keeps it. */
  function render(focus) {
    if (!L.host || !L.host.isConnected) return;
    const v = view();
    if (v) feed(v);                       // the other lesson shares S and D
    const had = focus || (L.host.contains(document.activeElement) && document.activeElement.id);
    const scroller = L.host.closest(".mn-page");
    const at = scroller ? scroller.scrollTop : 0;
    let body = "";
    if (L.error) {
      body = `<section class="card"><p class="note bad" role="alert">${T3(L.error)}</p>
        <div class="ls-row"><button type="button" class="primary" id="ls-reset">${T3(L.error === "refused" ? "reset" : "retry")}</button></div></section>`;
    } else if (v) {
      body = L.reply.done ? resultHtml() : stepHtml(v) + `<div class="ls-lower">${tradeHtml(v) + ordersHtml()}</div>`;
    }
    LessonKit.draw(L.host, `<div class="ls">${L.newMonth ? `<p class="note" role="status">${T3("new_month")} <a href="/">${T3("to_game")}</a></p>` : ""}${body}</div>`,
      !!L.reply?.done);
    if (scroller) scroller.scrollTop = at;
    const el = had && find(had);
    if (el && !el.disabled) el.focus({ preventScroll: !focus });
  }

  /* While the bar moves only its fill, the row's heat, the live line and the buttons change. */
  function drag(value) {
    L.lined = value;
    const tr = lined(), bar = find("ls-bar"), row = bar.closest("tr");
    L.lined = tr.at;
    bar.value = tr.at;
    bar.setAttribute("style", barStyle(tr));
    row.className = rowClass(tr);
    row.querySelector(".mk-have").innerHTML = haveHtml();
    row.querySelector(".mk-do").innerHTML = buyHtml();
    L.host.querySelector(".mk-allslot").innerHTML = headHtml();
    find("ls-live").innerHTML = liveHtml();
  }

  async function move(next, focus) {
    const ok = await ask(L.moves.concat([next]), L.show);
    L.asking = 0;
    if (ok) L.lined = null;
    render(L.reply && L.reply.done ? "ls-grade" : focus);
  }

  async function reset() {
    L.lined = null;
    L.asking = 0;
    L.show = false;
    L.counted = false;
    if (L.cargo) L.last = L.cargo.good;
    L.cargo = null;                               // a new attempt: the server picks the next cargo
    await ask([], false);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "half";
      L.wrong = !L.answered;
      return render(L.answered ? "ls-bar" : b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : OrdersLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    // The Buy button and a lined-up Trade all cargo make the bar's trade.
    if (b.id === "ls-buy" || b.id === "ls-cargo") {
      const qty = lined().qty;
      if (!qty) return;
      if (buyPast(view().good, qty)) { L.asking = qty; return render("ls-keep"); }
      return move({ do: "buy", qty }, "ls-bar");
    }
    if (b.id === "ls-cancel") { L.lined = null; return render("ls-bar"); }
    if (b.id === "ls-keep") { L.asking = 0; return render("ls-bar"); }
    if (b.id === "ls-anyway") return move({ do: "buy", qty: L.asking }, "ls-bar");
    if (b.id === "ls-finish") return move({ do: "finish" });
    if (b.id === "ls-show") {
      if (!(await ask(L.moves, true))) return render();
      L.show = true;
      L.lined = view().aboard + Math.round((L.reply.better.from + L.reply.better.to) / 2);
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
      host.oninput = e => { if (e.target.id === "ls-bar") drag(parseInt(e.target.value, 10)); };
      host.onclick = click;
      host.onkeydown = e => { if (e.key === "Escape" && L.asking) { L.asking = 0; render("ls-bar"); } };
      if (!L.presentation) {
        try { L.presentation = await LessonKit.presentation(); L.error = ""; }
        catch (error) { console.error("Manual lesson presentation could not load", error); L.error = "unavailable"; render(); return; }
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
