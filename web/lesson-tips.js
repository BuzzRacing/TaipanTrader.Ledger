"use strict";

/* THE MANUAL'S TIPS LESSON: the hot tip (design/manual-spec.md section 10h). It takes the right-hand page of the
   Tips and booms chapter in the pattern of design/manual-style.md, on the shared LessonKit (lesson.js).
   - The pinned tip is the game's own (player.js hotPin; customs.css .hot-pin), the buying is the Market's row and
     bar with the shared sums (market-trade.js), and the courses are Set sail cards (deck.css .sail-card).
   - A move goes to the practice process, never to the game. Waiting a month is a move; the boom's length is never
     said before she sails. The result grades the move, whatever the boom did.
   - The Registrar speaks the tip in her own words, as the game words it.
   - Wording is "man.tp.*" (manual_text.py), the words all lessons share are "man.m3.*", and the game's own lines
     are "hot.*", "market.*", "col.*", "btn.*" and "sail.go". */
const TipsLesson = (() => {
  const KEY_DONE = "seatrader_manual_tips_done";
  const LESSON = "tips-boom";
  const L = {
    host: null, info: null, reply: null, moves: [], cargo: null, last: "", lined: null, dest: "", answered: false, wrong: false,
    busy: false, error: "", month: null, newMonth: false, presentation: null,
  };
  const T = (key, vars) => te("man.tp." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words all lessons share
  const { tickIcon, num } = LessonKit;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const data = () => (L.info && L.info.data) || {};
  const portName = k => ((data().ports || {})[k] || {}).name || k;

  /* Give the shared trade sums what they read. */
  function feed(v) {
    S = { me: { prices: { [v.good]: v.price }, spread: v.spread, purse: { [v.good]: [v.purse_left, v.purse_size] } } };
    D = { impact: v.impact, goods: { [v.good]: { name: v.good_name, depth: v.depth } },
          market: { purse_over: v.purse_over, avg_amber: v.avg_amber, avg_red: v.avg_red } };
  }

  async function ask(moves) {
    if (L.busy) return false;
    L.busy = true;
    const r = await LessonKit.post(Object.assign({ lesson: LESSON, moves }, L.cargo || { last: L.last }), L.info);
    L.busy = false;
    if (!r || !r.ok) {
      L.error = LessonKit.errorOf(r);
      return false;
    }
    L.error = "";
    L.reply = r;
    L.moves = moves;
    L.cargo = { good: r.view.good, base: r.view.base, visit: r.view.visit };
    if (r.done && r.result.grade === "good" && L.answered) store(KEY_DONE, "1");
    return true;
  }

  /* The most the silver and the free hold allow, and the bar: it only buys, so it never goes below the tick. */
  function most() {
    const v = view();
    let lo = 0, hi = v.capacity - v.aboard;
    while (lo < hi) {
      const mid = Math.ceil((lo + hi) / 2);
      if (quote(v.good, mid, "buy") <= v.cash) lo = mid; else hi = mid - 1;
    }
    return lo;
  }
  function lined() {
    const v = view(), max = v.aboard + most();
    const at = L.lined === null ? v.aboard : Math.max(v.aboard, Math.min(max, L.lined));
    return { have: v.aboard, max, at, qty: at - v.aboard, side: at > v.aboard ? "buy" : "", sealed: 0 };
  }

  /* ------------------------------------------------------------ the pieces -- */
  function tutorHtml(step, mood, line, inner) {
    return Tutor.panel("taxlady", step, mood, `<h2>${T("title")}</h2>${inner}${line ? `<p class="tu-say">${line}</p>` : ""}`);
  }

  /* Her face: whispering the tip, pleased once the hold is loaded, impatient once a month has gone by. */
  function stepHtml(v) {
    const goal = `<p class="ls-goal">${T("goal")}</p>`;
    if (!L.answered) {
      const choices = [["month", T("ask_month")], ["sell", T("ask_sell")], ["unsaid", T("ask_unsaid")]];
      return tutorHtml("tips:ask", ["sly", "speaking", "portrait"], esc(v.tip_text),
        `${goal}<p>${T("scene", { port: v.port_name })}</p><h3 id="ls-ask">${T("ask")}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T("ask_wrong")}</p>`);
    }
    const state = v.waited ? "late" : v.aboard ? "loaded" : "tip";
    const faces = { late: ["angry", "speaking", "idle"], loaded: ["happy", "portrait"], tip: ["sly", "speaking", "portrait"] };
    return tutorHtml("tips:" + state, faces[state], esc(v.tip_text), `${goal}<p class="note" role="status">${T("ask_right")}</p>`);
  }

  function pinHtml(v) {
    const goods = v.good_name, where = portName(v.tip_port), on = v.waited > 0;
    const when = on ? `${te("hot.on", { where })} · ${te("hot.any_month")}`
      : `${te("hot.soon", { where, when: t("l.when.next") })} · ${te("hot.how_long")}`;
    const act = on ? te("hot.pin_race", { where }) : v.aboard ? te("hot.pin_go", { goods, where }) : te("hot.pin_buy", { goods, port: v.port_name });
    return `<section class="hot-pin${on ? " on" : ""}" role="status" aria-label="${te("hot.badge")}">
      <div class="hot-pin-text"><p class="hot-pin-head"><span class="hot-badge">${HOT_FLAME}${te("hot.badge")}</span>
        <b>${te("hot.pin_route", { goods, where })}</b></p><p class="hot-pin-when">${when}</p></div>
      <div class="hot-pin-act"><b>${act}</b></div></section>`;
  }

  function buyHtml() {
    const v = view(), tr = lined();
    if (!L.answered || !tr.side) return `<div class="mk-act"><button type="button" class="mk-go" id="ls-buy" disabled><b>${te(tr.max > tr.have ? "market.drag" : "market.no_room")}</b></button><span class="mk-pl-slot"></span></div>`;
    return `<div class="mk-act"><button type="button" class="mk-go buy" id="ls-buy"><b>${te("btn.buy")} ${num(tr.qty)}</b><small>${shortMoney(quote(v.good, tr.qty, "buy"))}</small></button>
      <span class="mk-pl-slot"></span></div>`;
  }
  const haveHtml = () => {
    const tr = lined();
    return (tr.side ? `<s>${num(tr.have)}</s> → ` : "") + th("market.aboard", { n: `<b class="mk-at">${num(tr.at)}</b>` });
  };

  function marketHtml(v) {
    const tr = lined(), off = L.answered ? "" : " disabled";
    return `<section class="card mk"><header class="mk-head"><h2>${te("market.title", { port: v.port_name })}</h2>
        <span class="mk-hold">${te("market.hold_short", { used: num(v.aboard), cap: num(v.capacity) })}</span><span class="ls-purse-note">${T("silver", { silver: shortMoney(v.cash) })}</span></header>
      <table class="mk-table"><tbody><tr class="${tr.side}"><td class="mk-ico">${Tutor.cargo(v.good)}</td><td class="mk-name"><b>${esc(v.good_name)}</b></td>
        <td class="n mk-num"><b class="mk-price">${shortMoney(v.price)}</b><span class="mk-have">${haveHtml()}</span></td>
        <td class="mk-bar"><input type="range" class="mk-range" id="ls-bar" min="0" max="${tr.max}" step="1" value="${tr.at}" style="${barStyle(tr)}"
          aria-label="${T("bar", { good: v.good_name })}"${off}></td>
        <td class="mk-do">${buyHtml()}</td></tr></tbody></table></section>`;
  }

  function courseHtml(c, v) {
    const art = Media.html("port", c.port, "banner", "dest-img", ((data().graphics || {}).ports || {})[c.port], { slot: "ls-tip:" + c.port, mode: "fixed" });
    const on = L.dest === c.port;
    return `<button type="button" class="dest sail-card${on ? " on" : ""}" id="ls-to-${c.port}" data-to="${c.port}" aria-pressed="${on}"${L.answered ? "" : " disabled"}
      style="--risk-hue:42;--risk-level:100%">
      <span class="dest-art">${art}<span class="dest-title"><b>${esc(portName(c.port))}</b></span></span>
      <span class="dest-data"><span class="dest-stat">${sailIcon("best")}<span><small>${T("today", { good: v.good_name })}</small><strong>${shortMoney(c.price)}</strong></span></span></span></button>`;
  }

  function deskHtml(v) {
    return `<div class="ls-tips">${pinHtml(v)}${marketHtml(v)}
      <div class="dests ls-courses">${v.courses.map(c => courseHtml(c, v)).join("")}</div>
      ${L.answered ? "" : `<p class="cx-warn ls-locked">${T("locked")}</p>`}
      <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button>
        <button type="button" class="primary ls-set-sail" id="ls-sail"${L.answered && L.dest ? "" : " disabled"}>${
          L.dest ? te("sail.go", { port: portName(L.dest) }) : T("choose")}</button>
        <button type="button" class="slim" id="ls-wait"${L.answered && v.waited < v.max_waits ? "" : " disabled"}>${T("wait")}</button></div></div>`;
  }

  /* How likely the boom is still on for a ship that arrives at once, a month late and two late. */
  function tableHtml(r) {
    const rows = r.chances.map((x, late) => `<tr${r.dest === r.tip_port && r.waited === late ? ' class="yours"' : ""}><th>${T("late_" + late)}</th><td>${Math.round(x * 100)}%</td></tr>`).join("");
    return `<section class="ls-buttons ls-months ls-boom"><h3>${T("table")}</h3><table><tbody>${rows}</tbody></table></section>`;
  }

  function resultHtml() {
    const r = L.reply.result, v = view(), good = r.grade === "good", right = r.dest === r.tip_port;
    const line = { good: "good", risky: "risky", disaster: "bad" }[r.grade];
    const mood = { good: ["happy", "portrait"], risky: ["sly", "idle"], disaster: ["angry", "speaking"] }[r.grade];
    const complete = good && L.answered;
    const well = good ? T("well_good") : right && r.qty ? T("well_sailed") : r.qty ? T("well_bought") : T("well_none");
    const badly = good ? T3("badly_good") : !r.qty ? T("badly_empty") : !right ? T("badly_away", { port: portName(r.dest) })
      : r.waited ? T("badly_late") + (r.running ? "" : " " + T("badly_gone"))
      : T("badly_load", { qty: num(r.qty), gain: shortMoney(r.promised) });
    const figure = (cls, name, value, count) => `<div class="${cls}"><small>${name}</small><strong${count === undefined ? "" : ` data-count="${count}"`}>${value}</strong></div>`;
    return `<div class="ls-result ${r.grade}">${tutorHtml("tips:result:" + r.grade, mood, T("say." + line), "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: T("title"), grade: r.grade, complete, learned: T("learned") })}
      <div class="ls-result-stats">${figure("", T("paid"), shortMoney(r.paid), r.paid)}${figure(r.sale ? "" : "negative", T("sale"), shortMoney(r.sale), r.sale)}
        ${figure("ls-sold " + (r.profit > 0 ? "positive" : "negative"), T("profit"), (r.profit < 0 ? "−" : "") + shortMoney(Math.abs(r.profit)))}</div>
      ${tableHtml(r)}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T("better_text", { qty: num(r.best_qty), good: v.good_name, port: portName(r.tip_port), gain: shortMoney(r.best_profit) })}</p>
      ${complete ? "" : `<p>${T3("not_complete")}</p>`}<p class="ls-real-game">${T("live")}</p></section>
      <footer class="ls-result-actions"><button type="button" id="ls-reset">${T3("reset")}</button>
      <button type="button" id="ls-next"${complete ? "" : " disabled"}>${tickIcon()} ${esc(L.presentation.labels.next_chapter)}</button></footer></div></div>`;
  }

  /* ------------------------------------------------------------- the page -- */
  /* Draw into the book's right page. focus names the control to move to; else the one in use keeps it. */
  function render(focus) {
    if (!L.host || !L.host.isConnected) return;
    const v = view();
    if (v) feed(v);                       // the lessons share S and D
    const had = focus || (L.host.contains(document.activeElement) && document.activeElement.id);
    const scroller = L.host.closest(".mn-page");
    const at = scroller ? scroller.scrollTop : 0;
    const above = () => L.host.querySelector(".ls-lower") && L.host.querySelector(".card.tu");
    const tall = above() ? above().offsetHeight : 0;
    let body = "";
    if (L.error) {
      body = `<section class="card"><p class="note bad" role="alert">${T3(L.error)}</p>
        <div class="ls-row"><button type="button" class="primary" id="ls-reset">${T3(L.error === "refused" ? "reset" : "retry")}</button></div></section>`;
    } else if (v) {
      body = L.reply.done ? resultHtml() : stepHtml(v) + `<div class="ls-lower">${deskHtml(v)}</div>`;
    }
    LessonKit.draw(L.host, `<div class="ls">${L.newMonth ? `<p class="note" role="status">${T3("new_month")} <a href="/">${T3("to_game")}</a></p>` : ""}${body}</div>`,
      !!L.reply?.done);
    if (tall && above()) above().style.minHeight = tall + "px";
    if (scroller) scroller.scrollTop = L.reply && L.reply.done ? 0 : at;
    const el = had && find(had);
    // Only the result moves the page; a trade leaves it where it is.
    if (el && !el.disabled) el.focus({ preventScroll: focus !== "ls-grade" });
  }

  /* While the bar moves only its fill, figure and button change, so the thumb never jumps. */
  function drag(value) {
    L.lined = value;
    const tr = lined(), bar = find("ls-bar"), row = bar.closest("tr");
    L.lined = tr.at;
    bar.value = tr.at;
    bar.setAttribute("style", barStyle(tr));
    row.className = tr.side;
    row.querySelector(".mk-have").innerHTML = haveHtml();
    row.querySelector(".mk-do").innerHTML = buyHtml();
  }

  async function reset() {
    L.lined = null;
    L.dest = "";
    if (L.cargo) L.last = L.cargo.good;
    L.cargo = null;                               // a new attempt: the server picks the next cargo
    await ask([]);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "unsaid";
      L.wrong = !L.answered;
      return render(L.answered ? "ls-bar" : b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : TipsLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    if (b.dataset.to) { L.dest = b.dataset.to; return render(b.id); }
    if (b.id === "ls-buy") {
      const qty = lined().qty;
      if (!qty) return;
      if (await ask(L.moves.concat([{ do: "buy", qty }]))) L.lined = null;
      return render("ls-bar");
    }
    if (b.id === "ls-wait") {
      await ask(L.moves.concat([{ do: "wait" }]));
      return render("ls-wait");
    }
    if (b.id === "ls-sail") {
      await ask(L.moves.concat([{ do: "sail", dest: L.dest }]));
      return render(L.reply && L.reply.done ? "ls-grade" : "ls-sail");
    }
  }

  return {
    /* Take over the right-hand page. info is /api/info as the book loaded it; a change of wording or rating
       replays the attempt so every name and line follows. */
    async mount(host, info) {
      const changed = L.info !== info;
      L.host = host;
      L.info = info;
      host.oninput = e => { if (e.target.id === "ls-bar") drag(Number(e.target.value)); };
      host.onclick = click;
      host.onchange = null;
      host.onkeydown = null;
      if (!L.presentation) {
        try { L.presentation = await LessonKit.presentation(); L.error = ""; }
        catch (error) { console.error("Manual lesson presentation could not load", error); L.error = "unavailable"; render(); return; }
      }
      if (!L.reply) return reset();
      render();
      if (changed) { await ask(L.moves); render(); }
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
