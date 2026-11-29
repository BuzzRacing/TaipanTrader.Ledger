"use strict";

/* THE MANUAL'S FLEET LESSON: the yard (design/manual-spec.md section 10g). It takes the right-hand page of the
   Fleet chapter in the pattern of design/manual-style.md, on the shared LessonKit (lesson.js).
   - The ships are drawn as the Captain's screen draws them (player.js shipCard, laidUpCard; deck.css .fl-*), with
     its own Lay up, + Gun, − Gun and Call back buttons.
   - A move goes to the practice process, never to the game. "Settle the month" grades the fit against the
     cheapest one that carries the run and the guns, worked out by the game's own wage sums.
   - Wording is "man.fy.*" (manual_text.py), the words all lessons share are "man.m3.*", and the game's own lines
     are "fleet.*" and "col.*". */
const FleetLesson = (() => {
  const KEY_DONE = "seatrader_manual_fleet_done";
  const LESSON = "fleet-yard";
  const L = {
    host: null, info: null, reply: null, moves: [], visit: 0, answered: false, wrong: false,
    busy: false, error: "", month: null, newMonth: false, presentation: null,
  };
  const T = (key, vars) => te("man.fy." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words all lessons share
  const { tickIcon, num } = LessonKit;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);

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
    if (r.done && r.result.grade === "good" && L.answered) store(KEY_DONE, "1");
    return true;
  }

  const data = () => (L.info && L.info.data) || {};
  const kind = s => ((data().ships || {})[s.type] || {}).name || s.kind;

  /* ------------------------------------------------------------ the pieces -- */
  function tutorHtml(step, mood, line, inner) {
    return Tutor.panel("shipwright", step, mood, `<h2>${T("title")}</h2>${inner}${line ? `<p class="tu-say">${T("say." + line)}</p>` : ""}`);
  }

  const fits = v => v.hold >= v.need && v.guns >= v.want;

  /* Her face: waiting, stern while the fleet cannot do the run, pleased when it can. */
  function stepHtml(v) {
    const goal = `<p class="ls-goal">${T("goal")}</p>`;
    if (!L.answered) {
      const choices = [["quarter", T("ask_quarter")], ["nothing", T("ask_nothing")], ["full", T("ask_full")]];
      return tutorHtml("fleet:ask", ["portrait", "speaking", "idle"], "open",
        `${goal}<p>${T("scene", { need: num(v.need), want: v.want })}</p><h3 id="ls-ask">${T("ask")}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T("ask_wrong")}</p>`);
    }
    const state = !L.moves.length ? "start" : fits(v) ? "fits" : "short";
    const faces = { start: ["speaking", "portrait", "idle"], fits: ["happy", "portrait"], short: ["angry", "speaking", "idle"] };
    return tutorHtml("fleet:" + state, faces[state], "open",
      `${goal}<p>${T("scene", { need: num(v.need), want: v.want })}</p><p class="note" role="status">${T("ask_right")}</p>`);
  }

  /* What the run asks against what the sailing fleet gives, and this month's wage bill. */
  function runHtml(v) {
    const meter = (name, have, need) => `<div class="${have >= need ? "met" : "short"}"><small>${name}</small>
      <b>${num(have)}<i> / ${num(need)}</i></b><span aria-hidden="true"><em style="width:${Math.min(100, 100 * have / Math.max(1, need))}%"></em></span></div>`;
    return `<section class="card ls-run" role="status">${meter(T("hold"), v.hold, v.need)}${meter(T("guns"), v.guns, v.want)}
      <div class="ls-bill"><small>${T("wages")}</small><b>${shortMoney(v.bill)}</b>${v.bill !== v.opening ? `<i>${T("was", { bill: shortMoney(v.opening) })}</i>` : ""}</div></section>`;
  }

  const btn = (move, s, label, off) => `<button type="button" class="fl-btn${move === "lay_up" ? " ghost" : ""}" id="ls-${move}-${s.index}"
    data-move="${move}" data-i="${s.index}"${off || !L.answered ? " disabled" : ""}>${label}</button>`;
  const pips = s => `<i class="on"></i>`.repeat(s.guns) + `<i></i>`.repeat(Math.max(0, s.slots - s.guns));

  function shipHtml(s) {
    const hold = s.hold < s.full_hold ? t("fleet.hold_armed", { hold: s.hold, full: s.full_hold, lost: s.full_hold - s.hold }) : s.hold;
    const art = Media.html("ship", s.type, "card", "fl-img", ((data().graphics || {}).ships || {})[s.type], { slot: "ls-fleet:" + s.name });
    return `<article class="fl-ship fl-trader">
      <div class="fl-art">${art}</div>
      <div class="fl-body">
        <header class="fl-name"><b>${esc(s.name)}</b><span class="fl-type">${te("fleet.ship_line", { type: kind(s), hold })} · ${te("fleet.wage", { wage: shortMoney(s.wage) })}</span></header>
        <div class="fl-stat"><span class="fl-lbl">${te("col.guns")}</span><span class="fl-pips">${pips(s)}</span><span class="fl-v">${s.guns} / ${s.slots}</span></div>
        <div class="fl-acts">${btn("buy_gun", s, te("fleet.gun_short"), !s.can_arm)}${btn("sell_gun", s, te("fleet.sell_gun"), !s.can_disarm)}
          ${btn("lay_up", s, te("fleet.lay_up"), !s.can_lay_up)}</div>
      </div></article>`;
  }

  function laidHtml(v) {
    const laid = v.ships.filter(s => s.laid);
    if (!laid.length) return "";
    const home = ((data().ports || {})[v.port] || {}).name || v.port;
    return `<div class="fl-class fl-laid"><header class="fl-class-head"><b>${te("fleet.laid_up_title", { home })}</b>
        <span class="fl-class-sub">${te("fleet.laid_up_info")}</span></header>
      <ul class="pt-list">${laid.map(s => `<li class="plain"><i aria-hidden="true">⚓</i>
        <span><b>${esc(s.name)}</b> · ${esc(kind(s))} · ${te("fleet.laid_up_row", { wage: shortMoney(s.laid_wage), full: shortMoney(s.wage) })}</span>
        ${btn("recall", s, te("fleet.recall"))}</li>`).join("")}</ul></div>`;
  }

  function deskHtml(v) {
    return `<div class="ls-yard">${runHtml(v)}
      <div class="fl-ships">${v.ships.filter(s => !s.laid).map(shipHtml).join("")}</div>${laidHtml(v)}
      ${L.answered ? "" : `<p class="cx-warn ls-locked">${T("locked")}</p>`}
      <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button>
        <button type="button" class="primary ls-set-sail" id="ls-end"${L.answered ? "" : " disabled"}>${T("end")}</button><span></span></div></div>`;
  }

  /* Each ship, as left and as the cheapest fit has her. */
  function tableHtml(r) {
    const word = sails => sails ? T("sails") : T("laid");
    const rows = view().ships.map(s => {
      const best = r.best_ships.includes(s.name);
      return `<tr${s.laid === best ? ' class="differs"' : ""}><th>${esc(s.name)}<small>${esc(kind(s))}</small></th><td>${word(!s.laid)}</td><td>${word(best)}</td></tr>`;
    }).join("");
    return `<section class="ls-buttons ls-months ls-fits"><h3>${T("table")}</h3><table><thead><tr><th></th><th>${T("col_yours")}</th><th>${T("col_best")}</th></tr></thead>
      <tbody>${rows}<tr><th>${T("wages")}</th><td>${shortMoney(r.bill)}</td><td>${shortMoney(r.best)}</td></tr></tbody></table></section>`;
  }

  function resultHtml() {
    const r = L.reply.result, v = view(), good = r.grade === "good";
    const line = { good: "good", risky: "risky", disaster: "bad" }[r.grade];
    const mood = { good: ["happy", "portrait"], risky: ["sly", "idle"], disaster: ["angry", "speaking"] }[r.grade];
    const complete = good && L.answered;
    const well = good ? T("well_good") : r.meets ? T("well_meets") : r.bill < r.opening ? T("well_saved") : T("well_none");
    const badly = good ? T3("badly_good") : r.meets ? T("badly_dear", { extra: shortMoney(r.bill - r.best) })
      : r.hold < v.need ? T("badly_hold", { short: num(v.need - r.hold) }) : T("badly_guns", { short: v.want - r.guns });
    const figure = (cls, name, value) => `<div class="${cls}"><small>${name}</small><strong>${value}</strong></div>`;
    return `<div class="ls-result ${r.grade}">${tutorHtml("fleet:result:" + r.grade, mood, line, "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: T("title"), grade: r.grade, complete, learned: T("learned") })}
      <div class="ls-result-stats">${figure(r.bill > r.best * 1.05 ? "negative" : "positive", T("wages"), shortMoney(r.bill))}
        ${figure(r.saved < 0 ? "negative" : "positive", T("saved"), (r.saved < 0 ? "−" : "") + shortMoney(Math.abs(r.saved)))}
        ${figure("ls-sold " + (r.meets ? "positive" : "negative"), T("holdguns"), num(r.hold) + " · " + r.guns)}</div>
      ${tableHtml(r)}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T("better_text", { ships: r.best_ships.map(esc).join(", "), want: v.want, bill: shortMoney(r.best) })}</p>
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
      false);
    if (tall && above()) above().style.minHeight = tall + "px";
    if (scroller) scroller.scrollTop = L.reply && L.reply.done ? 0 : at;
    const el = had && find(had);
    // Only the result moves the page; a change in the yard leaves it where it is.
    if (el && !el.disabled) el.focus({ preventScroll: focus !== "ls-grade" });
  }

  async function reset() {
    L.visit = 0;                                   // a new attempt: another fleet
    await ask([]);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "quarter";
      L.wrong = !L.answered;
      return render(b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : FleetLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    if (b.dataset.move) {
      const i = Number(b.dataset.i);
      await ask(L.moves.concat([{ do: b.dataset.move, index: i }]));
      return render(b.dataset.move === "lay_up" ? `ls-recall-${i}` : b.dataset.move === "recall" ? `ls-lay_up-${i}` : b.id);
    }
    if (b.id === "ls-end") {
      await ask(L.moves.concat([{ do: "done" }]));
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
      host.onclick = click;
      host.oninput = null;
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
