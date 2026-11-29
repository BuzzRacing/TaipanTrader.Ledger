"use strict";

/* THE MANUAL'S MONEY LESSON: the debt clock (design/manual-spec.md section 10d). It takes the right-hand page of
   the Money chapter in the pattern of design/manual-style.md, on the shared LessonKit (lesson.js).
   - The controls are the game's own Port services (player.js serviceCard, serviceSlider, svcStats; deck.css .pt-*):
     the moneylender's and the bank's cards, their one drag bar with All and half, "Repay ... whole debt" and
     "Bank ...". The bar's sums are shared with the game (market-trade.js serviceBar, serviceAmount). Silver is
     shown in K, M and B.
   - A move goes to the practice process, never to the game. "End the month" settles it by the game's own sums, and
     the result sets it beside the same month left alone. Thieves are shown as a chance and never rolled.
   - Madam Wu keeps the page: her face follows where the house stands.
   - Wording is "man.mo.*" (manual_text.py), the words all lessons share are "man.m3.*", and the game's own lines
     are "btn.*", "loan.*", "bank.*". */
const MoneyLesson = (() => {
  const KEY_DONE = "seatrader_manual_money_done";
  const LESSON = "money-clock";
  const L = {
    host: null, info: null, reply: null, moves: [], visit: 0, set: { loan: 0, bank: 0 }, answered: false, wrong: false,
    busy: false, error: "", month: null, newMonth: false, presentation: null,
  };
  const T = (key, vars) => te("man.mo." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words all lessons share
  const { tickIcon } = LessonKit;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const percent = x => (Math.round(x * 1000) / 10).toString();

  async function ask(moves) {
    if (L.busy) return false;
    L.busy = true;
    const r = await LessonKit.post(Object.assign({ lesson: LESSON, moves }, L.visit ? { visit: L.visit } : {}), L.info);
    L.busy = false;
    if (!r || !r.ok) {
      L.error = LessonKit.errorOf(r);
      return false;
    }
    L.error = "";
    L.reply = r;
    L.moves = moves;
    L.visit = r.view.visit;
    L.set = { loan: 0, bank: 0 };
    if (r.done && r.result.grade === "good" && L.answered) store(KEY_DONE, "1");
    return true;
  }

  /* ------------------------------------------------------------ the pieces -- */
  function tutorHtml(step, mood, line, inner) {
    return Tutor.panel("lender", step, mood, `<h2>${T("title")}</h2>${inner}${line ? `<p class="tu-say">${T("say." + line)}</p>` : ""}`);
  }

  /* Her face: waiting, then sharp while the collectors are due, sly over loose silver, pleased when both are done. */
  function stepHtml(v) {
    const goal = `<p class="ls-goal">${T("goal")}</p>`;
    if (!L.answered) {
      const choices = [["ships", T("ask_ships")], ["silver", T("ask_silver")], ["cargo", T("ask_cargo")]];
      return tutorHtml("money:ask", ["portrait", "speaking", "idle"], "open",
        `${goal}<p>${T("scene", { port: v.port_name, debt: shortMoney(v.debt), silver: shortMoney(v.silver) })}</p><h3 id="ls-ask">${T("ask")}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T("ask_wrong")}</p>`);
    }
    const state = v.calls_in ? "due" : v.thieves ? "loose" : "safe";
    const faces = { due: ["angry", "speaking", "idle"], loose: ["sly", "idle"], safe: ["happy", "portrait"] };
    return tutorHtml("money:" + state, faces[state], "open", `${goal}<p class="note" role="status">${T("ask_right")}</p>`);
  }

  /* The debt clock: what is owed against the line they watch. */
  function clockHtml(v) {
    const most = Math.max(v.debt, v.line, 1) * 1.1, at = n => (100 * n / most).toFixed(1) + "%";
    return `<section class="card ls-clock ${v.calls_in ? "due" : "clear"}" role="status">
      <div><small>${T("owed")}</small><b>${shortMoney(v.debt)}</b></div>
      <div><small>${T("line")}</small><b>${shortMoney(v.line)}</b></div>
      <p>${v.calls_in ? T("calls", { repay: shortMoney(v.to_clear) }) : T("no_call")}</p>
      <span class="ls-clock-bar" aria-hidden="true"><i style="width:${at(v.debt)}"></i><em style="left:${at(v.line)}"></em></span></section>`;
  }

  /* What one card's bar can move: take out to the left, put in to the right (player.js serviceTransfer). */
  function transfer(k) {
    const v = view();
    const [left, right, out, into] = k === "bank" ? ["withdraw", "deposit", v.bank, v.silver]
      : ["repay", "borrow", Math.min(v.debt, v.silver), v.room];
    const have = Math.max(0, Math.floor(out)), room = Math.max(0, Math.floor(into));
    const delta = Math.max(-have, Math.min(room, L.set[k])), qty = Math.abs(delta);
    const place = serviceBar(have, room, delta);
    return { k, left, right, have, room, qty, delta, op: delta < 0 ? left : right, pos: place.pos, side: place.side, bar: place.bar };
  }

  function actionHtml(tr) {
    const off = !L.answered || !tr.qty;
    return `<output>${shortMoney(tr.qty)}</output><button type="button" id="ls-${tr.k}-go" data-go="${tr.k}"${off ? " disabled" : ""}>${
      tr.qty ? te("btn." + tr.op) : te("btn." + tr.left) + " / " + te("btn." + tr.right)}</button>`;
  }

  function sliderHtml(k, title) {
    const tr = transfer(k), v = view();
    const chip = (to, text, off) => `<button type="button" id="ls-${k}-p${String(to).replace(/\W/g, "")}${to < 0 ? "m" : ""}" class="pt-chipbtn" data-preset="${k}" data-to="${to}"${off || !L.answered ? " disabled" : ""}>${text}</button>`;
    const quick = k === "loan" && tr.have > 0 ? `<div class="pt-actions pt-transfer-quick"><button type="button" id="ls-repay-all" class="pt-go primary"${L.answered ? "" : " disabled"}>${
      te("btn.repay")} ${tr.have >= v.debt ? te("btn.whole_debt") + " · " : ""}${shortMoney(tr.have)}</button></div>` : "";
    return `<div class="pt-transfer">${quick}
      <div class="pt-transfer-scale"><span>${te("btn." + tr.left)}</span><span>${te("btn." + tr.right)}</span></div>
      <div class="pt-transfer-row"><input type="range" class="mk-range pt-range" id="ls-${k}-bar" data-service="${k}" data-have="${tr.have}" data-room="${tr.room}"
        min="${tr.have ? -SVC_STEPS : 0}" max="${tr.room ? SVC_STEPS : 0}" step="1" value="${tr.pos}" style="${barStyle(tr.bar)}"
        aria-label="${title} · ${te("btn." + tr.left)} / ${te("btn." + tr.right)}" aria-valuetext="${shortMoney(tr.qty)}"${L.answered && (tr.have || tr.room) ? "" : " disabled"}>
      <div class="pt-presets"><span>${tr.have ? chip(-1, T("all"), false) + chip(-0.5, T("half"), false) : ""}</span>
        <span>${tr.room ? chip(0.5, T("half"), false) + chip(1, T("all"), false) : ""}</span></div></div>
      <div class="pt-transfer-action" data-side="${tr.side}">${actionHtml(tr)}</div></div>`;
  }

  const statsHtml = list => `<dl class="pt-stats">${list.map(([k, value, tone]) =>
    `<div class="pt-stat${tone ? " " + tone : ""}"><dt>${k}</dt><dd>${value}</dd></div>`).join("")}</dl>`;

  /* One Port service card: the picture with the name over it, the bar, and the figures. */
  function serviceHtml(art, title, body, stats) {
    const pic = Media.html("service", art, "background", "pt-service-image", "", { strict: true });
    const head = `<header class="pt-service-head"><h2>${title}</h2></header>`;
    return `<section class="card pt-service${pic ? " has-pic" : ""}"><div class="pt-service-in">
      ${pic ? `<div class="pt-service-pic">${pic}${head}</div>` : head}
      <div class="pt-service-body">${body}</div><div class="pt-service-data">${stats}</div></div></section>`;
  }

  function deskHtml(v) {
    const rest = v.silver > v.safe ? `<div class="pt-actions pt-bank-rest"><button type="button" id="ls-rest" class="pt-go primary"${L.answered ? "" : " disabled"}>${te("bank.rest", { amount: shortMoney(v.silver) })}</button></div>` : "";
    const lender = serviceHtml("lender", te("loan.title"), sliderHtml("loan", te("loan.title")), statsHtml([
      [T("rate"), percent(v.loan_rate) + "%"],
      [T("next"), v.debt > 0 ? "+" + shortMoney(v.next_interest) : "—", v.debt > 0 ? "down" : ""], [T("room"), shortMoney(v.room)]]));
    const bank = serviceHtml("bank", te("bank.title"), sliderHtml("bank", te("bank.title")) + rest, statsHtml([
      [T("balance", { rate: percent(v.bank_rate) }), shortMoney(v.bank)],
      [T("ashore"), shortMoney(v.silver), v.thieves ? "warn" : "up"], [T("theft"), v.thieves ? "~" + percent(v.thieves) + "%" : T("none"), v.thieves ? "down" : "up"]]));
    return `<div class="pt ls-money">${clockHtml(v)}<div class="ls-services">${lender}${bank}</div>
      ${L.answered ? "" : `<p class="cx-warn ls-locked">${T("locked")}</p>`}
      <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button>
        <button type="button" class="primary ls-set-sail" id="ls-end"${L.answered ? "" : " disabled"}>${T("end")}</button><span></span></div></div>`;
  }

  /* The same month, left alone and as played. */
  function tableHtml(alone, yours) {
    const calls = m => m.called ? T("they_call") : m.over ? T("over") : T("quiet");
    const sign = n => (n > 0 ? "+" : "") + Math.round(n * 10) / 10;
    const rows = [[T("row_debt"), m => shortMoney(m.debt)], [T("row_line"), m => shortMoney(m.line)], [T("row_calls"), calls],
      [T("row_standing"), m => sign(m.standing)], [T("row_silver"), m => shortMoney(m.silver)],
      [T("row_thieves"), m => m.thieves ? "~" + percent(m.thieves) + "%" : T("none")]];
    return `<section class="ls-buttons ls-months"><h3>${T("table")}</h3><table><thead><tr><th></th><th>${T("col_alone")}</th><th>${T("col_yours")}</th></tr></thead>
      <tbody>${rows.map(([name, of]) => `<tr><th>${name}</th><td>${of(alone)}</td><td>${of(yours)}</td></tr>`).join("")}</tbody></table></section>`;
  }

  function resultHtml() {
    const r = L.reply.result, v = view(), better = L.reply.better, good = r.grade === "good";
    const line = { good: "good", risky: "risky", disaster: "bad" }[r.grade];
    const mood = { good: ["happy", "portrait"], risky: ["sly", "idle"], disaster: ["angry", "speaking"] }[r.grade];
    const complete = good && L.answered;
    const well = good ? T("well_good") : r.grade === "risky" ? T("well_under") : r.bank_interest > 0 ? T("well_bank") : T("well_none");
    const badly = good ? T3("badly_good") : r.grade === "risky" ? T("badly_loose", { silver: shortMoney(r.silver), pct: percent(r.thieves), lo: percent(v.thief_lo), hi: percent(v.thief_hi) })
      : r.called ? T("badly_called") : T("badly_over");
    return `<div class="ls-result ${r.grade}">${tutorHtml("money:result:" + r.grade, mood, line, "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: T("title"), grade: r.grade, complete, learned: T("learned") })}
      <div class="ls-result-stats"><div class="${r.interest > 0 ? "negative" : ""}"><small>${T("interest")}</small><strong data-count="${r.interest}">${shortMoney(r.interest)}</strong></div>
      <div class="positive"><small>${T("earned")}</small><strong data-count="${r.bank_interest}">${shortMoney(r.bank_interest)}</strong></div>
      <div class="ls-sold ${r.thieves ? "negative" : "positive"}"><small>${T("ashore")}</small><strong data-count="${r.silver}">${shortMoney(r.silver)}</strong></div></div>
      ${tableHtml(L.reply.alone, r)}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T("better_text", { repay: shortMoney(better.repay), keep: shortMoney(better.keep) })}</p>
      ${complete ? "" : `<p>${T3("not_complete")}</p>`}<p class="ls-real-game">${T("live")}</p></section>
      <footer class="ls-result-actions"><button type="button" id="ls-reset">${T3("reset")}</button>
      <button type="button" id="ls-next"${complete ? "" : " disabled"}>${tickIcon()} ${esc(L.presentation.labels.next_chapter)}</button></footer></div></div>`;
  }

  /* ------------------------------------------------------------- the page -- */
  /* Draw into the book's right page. focus names the control to move to; else the one in use keeps it. */
  function render(focus) {
    if (!L.host || !L.host.isConnected) return;
    const v = view();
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
    if (scroller) scroller.scrollTop = at;
    const el = had && find(had);
    // Only the result moves the page; a payment leaves it where it is.
    if (el && !el.disabled) el.focus({ preventScroll: focus !== "ls-grade" });
  }

  /* While a bar moves only its fill, figure and button change, so the thumb never jumps. */
  function drag(range) {
    const k = range.dataset.service;
    L.set[k] = serviceAmount(range);
    const tr = transfer(k);
    range.style.cssText = barStyle(tr.bar);
    range.setAttribute("aria-valuetext", shortMoney(tr.qty));
    const action = range.closest(".pt-transfer").querySelector(".pt-transfer-action");
    action.dataset.side = tr.side;
    action.innerHTML = actionHtml(tr);
  }

  async function pay(kind, op, amount, focus) {
    if (!(amount > 0)) return;
    await ask(L.moves.concat([{ do: kind, op, amount: Math.floor(amount) }]));
    render(focus);
  }

  async function reset() {
    L.visit = 0;                                   // a new attempt: another month
    await ask([]);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    const v = view();
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "ships";
      L.wrong = !L.answered;
      return render(L.answered ? "ls-loan-bar" : b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : MoneyLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    if (b.dataset.preset) {                        // All and half set the bar; the button under it moves the silver
      const k = b.dataset.preset, tr = transfer(k), to = Number(b.dataset.to);
      L.set[k] = Math.round(to < 0 ? -tr.have * -to : tr.room * to);
      return render(b.id);
    }
    if (b.dataset.go) {
      const tr = transfer(b.dataset.go);
      return pay(tr.k, tr.op, tr.qty, `ls-${tr.k}-bar`);
    }
    if (b.id === "ls-repay-all") return pay("loan", "repay", transfer("loan").have, "ls-end");
    if (b.id === "ls-rest") return pay("bank", "deposit", v.silver, "ls-end");
    if (b.id === "ls-end") {
      await ask(L.moves.concat([{ do: "month" }]));
      return render(L.reply && L.reply.done ? "ls-grade" : "ls-end");
    }
  }

  return {
    /* Take over the right-hand page. info is /api/info as the book loaded it; a change of wording or rating
       replays the attempt so every name and line follows. */
    async mount(host, info) {
      const changed = L.info !== info;
      L.host = host;
      L.info = info;
      host.oninput = e => { if (e.target.dataset.service) drag(e.target); };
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
