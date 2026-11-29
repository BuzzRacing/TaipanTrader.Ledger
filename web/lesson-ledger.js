"use strict";

/* THE MANUAL'S LEDGER LESSON: the leak (design/manual-spec.md section 10j). It takes the right-hand page of the
   Ledger chapter in the pattern of design/manual-style.md, on the shared LessonKit (lesson.js).
   - The books are drawn as the Accounting Ledger draws them (ledger.js, ledger.css): its balance sheet, its
     profit and loss tables with the shared groups (market-trade.js PL_GROUPS) and its own waterfall
     (Ledger.parts.waterfall).
   - The remedies are the sea battle's own four buttons (battle.css .sf-btn, shared through .sf-scope).
   - A move goes to the practice process, which writes a year into a throwaway house's books by the game's own pen.
     One remedy is chosen; which cost is biggest is only marked afterwards.
   - Wording is "man.lg.*" (manual_text.py), the words all lessons share are "man.m3.*", and the game's own lines
     are "port.pl.*" and "acct.pl.*". */
const LedgerLesson = (() => {
  const KEY_DONE = "seatrader_manual_ledger_done";
  const LESSON = "ledger-leak";
  const L = {
    host: null, info: null, reply: null, moves: [], visit: 0, pick: "", answered: false, wrong: false,
    busy: false, error: "", month: null, newMonth: false, presentation: null,
  };
  const T = (key, vars) => te("man.lg." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words all lessons share
  const { tickIcon } = LessonKit;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const signedShort = n => (n > 0.5 ? "+" : n < -0.5 ? "−" : "") + shortMoney(Math.abs(n));
  const toneOf = n => n > 0.5 ? "up" : n < -0.5 ? "down" : "";
  const lineName = k => te("port.pl." + k);
  const LOOKS = ["fight", "run", "retreat", "pay"];   // the battle buttons' colours, by place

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

  /* ------------------------------------------------------------ the pieces -- */
  function tutorHtml(step, mood, line, inner) {
    return Tutor.panel("bookkeeper", step, mood, `<h2>${T("title")}</h2>${inner}${line ? `<p class="tu-say">${T("say." + line)}</p>` : ""}`);
  }

  function stepHtml(v) {
    const goal = `<p class="ls-goal">${T("goal")}</p>`, port = ((L.info.data.ports || {})[v.port] || {}).name || v.port;
    if (!L.answered) {
      const choices = [["silver", T("ask_silver")], ["profit", T("ask_profit")], ["all", T("ask_all")]];
      return tutorHtml("ledger:ask", ["portrait", "speaking", "idle"], "open",
        `${goal}<p>${T("scene", { port })}</p><h3 id="ls-ask">${T("ask")}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T("ask_wrong")}</p>`);
    }
    return tutorHtml("ledger:reading", ["sly", "speaking", "portrait"], "open", `${goal}<p class="note" role="status">${T("ask_right")}</p>`);
  }

  function balanceHtml(b) {
    const row = (name, n, cls) => `<li class="${cls || ""}"><span><b>${name}</b></span><span class="ldg-fig ${cls || ""}">${signedShort(n).replace("+", "")}</span></li>`;
    return `<section class="ldg-blk"><h3>${T("balance")}</h3><ul class="ldg-sheet">${row(T("silver"), b.cash)}${row(T("bank"), b.bank)}${
      b.cargo ? row(T("cargo"), b.cargo) : ""}${row(T("fleet"), b.fleet)}${row(T("debt"), -b.debt, "down")}</ul>
      <ul class="ldg-sheet total"><li><span><b>${T("worth")}</b></span><span class="ldg-fig ${toneOf(b.worth)}">${shortMoney(b.worth)}</span></li></ul></section>`;
  }

  /* The year's profit and loss in the Ledger's groups: the waterfall, then each group's lines. */
  function booksHtml(v) {
    const lines = v.lines, steps = [];
    let tables = "";
    PL_GROUPS.forEach(([grp, keys]) => {
      const here = keys.filter(k => Math.round(lines[k] || 0) !== 0);
      if (!here.length) return;
      const sub = here.reduce((n, k) => n + lines[k], 0), name = te("port.pl.grp_" + grp);
      steps.push({ grp, name, sub, lines: [] });
      tables += `<table class="ldg-table ldg-pl"><tr class="ldg-grp g-${grp}"><td colspan="2">${name}</td></tr>${
        here.map(k => `<tr><td>${lineName(k)}</td><td class="n ${toneOf(lines[k])}">${signedShort(lines[k])}</td></tr>`).join("")}</table>`;
    });
    const total = plTotal(lines);
    return `<div class="ls-paper"><div class="ls-paper-cols">${balanceHtml(v.balance)}
      <section class="ldg-blk"><h3>${T("pl")}</h3>${Ledger.parts.waterfall(steps, total)}
        <table class="ldg-table"><tr class="ldg-total"><td>${T("net")}</td><td class="n ${toneOf(total)}">${signedShort(total)}</td></tr></table></section></div>
      <div class="ls-paper-lines">${tables}</div></div>`;
  }

  function deskHtml(v) {
    const remedies = v.remedies.map((k, i) => `<button type="button" class="sf-btn ${LOOKS[i]}${L.pick === k ? " on" : ""}" id="ls-fix-${k}" data-fix="${k}"
      aria-pressed="${L.pick === k}"${L.answered ? "" : " disabled"}><b>${T("btn_" + k)}</b><span>${T("sub_" + k)}</span></button>`).join("");
    return `<div class="ls-ledger">${booksHtml(v)}<h3 class="ls-courses-title">${T("choose")}</h3><div class="sf-scope ls-remedies"><div class="sf-btns">${remedies}</div></div>
      ${L.answered ? "" : `<p class="cx-warn ls-locked">${T("locked")}</p>`}
      <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button>
        <button type="button" class="primary ls-set-sail" id="ls-end"${L.answered && L.pick ? "" : " disabled"}>${T("end")}</button><span></span></div></div>`;
  }

  function tableHtml(r) {
    const rows = L.reply.ranked.map(x => `<tr${x.remedy === r.chosen ? ' class="yours"' : ""}><th>${T("fix_" + x.remedy)}<small>${lineName(x.remedy)}</small></th><td>${shortMoney(x.amount)}</td></tr>`).join("");
    return `<section class="ls-buttons ls-months ls-boom ls-fixes"><h3>${T("table")}</h3><table><tbody>${rows}</tbody></table></section>`;
  }

  function resultHtml() {
    const r = L.reply.result, good = r.grade === "good";
    const line = { good: "good", risky: "risky", disaster: "bad" }[r.grade];
    const mood = { good: ["happy", "portrait"], risky: ["sly", "idle"], disaster: ["angry", "speaking"] }[r.grade];
    const complete = good && L.answered;
    const well = good ? T("well_good") : r.grade === "risky" ? T("well_second") : T("well_none");
    const badly = good ? T3("badly_good") : T("badly", { amount: shortMoney(r.best_amount - r.chosen_amount) });
    const figure = (cls, name, value, count) => `<div class="${cls}"><small>${name}</small><strong${count === undefined ? "" : ` data-count="${count}"`}>${value}</strong></div>`;
    return `<div class="ls-result ${r.grade}">${tutorHtml("ledger:result:" + r.grade, mood, line, "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: T("title"), grade: r.grade, complete, learned: T("learned") })}
      <div class="ls-result-stats">${figure("negative", T("leak"), shortMoney(r.best_amount), r.best_amount)}
        ${figure(good ? "positive" : "negative", T("yours"), shortMoney(r.chosen_amount), r.chosen_amount)}
        ${figure("ls-sold " + (r.net > 0 ? "positive" : "negative"), T("net"), signedShort(r.net))}</div>
      ${tableHtml(r)}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T("better_text", { fix: T("fix_" + r.best), amount: shortMoney(r.best_amount) })}</p>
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
    if (scroller) scroller.scrollTop = L.reply && L.reply.done ? 0 : at;
    const el = had && find(had);
    // Only the result moves the page; a choice leaves it where it is.
    if (el && !el.disabled) el.focus({ preventScroll: focus !== "ls-grade" });
  }

  async function reset() {
    L.visit = 0;                                   // a new attempt: another year's books
    L.pick = "";
    await ask([]);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "all";
      L.wrong = !L.answered;
      return render(b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : LedgerLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    if (b.dataset.fix) { L.pick = b.dataset.fix; return render(b.id); }
    if (b.id === "ls-end") {
      await ask([{ do: "choose", remedy: L.pick }]);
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
