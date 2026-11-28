"use strict";

/* THE MANUAL'S TALLY LESSON: the runs (design/manual-spec.md section 10k). It takes the right-hand page of The
   Tally chapter in the pattern of design/manual-style.md, on the shared LessonKit (lesson.js).
   - The record is drawn as the Tally Book draws it (stats.js; tally-parts.css): its figure cards, panels and bars.
     The runs to back are Market rows (deck.css .mk-table).
   - A move goes to the practice process, which keeps a made-up record of four runs. One run is backed; what each
     earns a voyage is only shown afterwards.
   - Wording is "man.ty.*" (manual_text.py) and the words all lessons share are "man.m3.*". */
const TallyLesson = (() => {
  const KEY_DONE = "seatrader_manual_tally_done";
  const LESSON = "tally-runs";
  const L = {
    host: null, info: null, reply: null, moves: [], visit: 0, pick: null, answered: false, wrong: false,
    busy: false, error: "", month: null, newMonth: false, presentation: null,
  };
  const T = (key, vars) => te("man.ty." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words all lessons share
  const { tickIcon, num } = LessonKit;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const data = () => (L.info && L.info.data) || {};
  const portName = k => ((data().ports || {})[k] || {}).name || k;
  const route = r => T("route", { from: portName(r.from), to: portName(r.to) });
  const full = r => T("run", { good: r.good_name, to: portName(r.to) });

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
    return Tutor.panel("bookmaker", step, mood, `<h2>${T("title")}</h2>${inner}${line ? `<p class="tu-say">${T("say." + line)}</p>` : ""}`);
  }

  function stepHtml(v) {
    const goal = `<p class="ls-goal">${T("goal")}</p>`;
    if (!L.answered) {
      const choices = [["last", T("ask_last")], ["journal", T("ask_journal")], ["guess", T("ask_guess")]];
      return tutorHtml("tally:ask", ["portrait", "speaking", "idle"], "open",
        `${goal}<p>${T("scene")}</p><h3 id="ls-ask">${T("ask")}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T("ask_wrong")}</p>`);
    }
    return tutorHtml("tally:reading", ["sly", "speaking", "portrait"], "open", `${goal}<p class="note" role="status">${T("ask_right")}</p>`);
  }

  const card = (name, value, cls) => `<div class="tk ${cls || ""}"><span>${name}</span><b>${value}</b></div>`;
  const panel = (title, sub, body) => `<section class="pn"><header><div><h3>${title}</h3>${sub ? `<small>${sub}</small>` : ""}</div></header><div class="cv">${body}</div></section>`;

  /* The Tally Book's bars: one for each run, the longest filling the row. */
  function bars(rows, value, mine) {
    const most = Math.max(1, ...rows.map(r => Math.abs(value(r))));
    return `<div class="bars">${rows.map((r, i) => `<div class="br${mine === r.run ? " yours" : ""}"><span class="bl">${esc(full(r))}</span>
      <span class="bt"><i class="grow" style="left:0;width:${Math.max(1, 100 * Math.abs(value(r)) / most).toFixed(1)}%;animation-delay:${i * 45}ms"></i></span>
      <b>${shortMoney(value(r))}</b></div>`).join("")}</div>`;
  }

  function recordHtml(v) {
    const sum = k => v.runs.reduce((n, r) => n + r[k], 0);
    const rows = v.runs.map(r => `<tr><th>${esc(full(r))}</th><td>${num(r.voyages)}</td><td>${shortMoney(r.sales)}</td><td>${shortMoney(r.profit)}</td><td>${num(r.losses)}</td></tr>`).join("");
    return `<div class="ls-cards">${card(T("voyages"), num(sum("voyages")))}${card(T("sold"), shortMoney(sum("sales")))}${
      card(T("profit"), shortMoney(sum("profit")), "hero")}${card(T("lost"), num(sum("losses")))}</div>
      <section class="ls-buttons ls-months ls-record"><h3>${T("table")}</h3><table><thead><tr><th></th><th>${T("voyages")}</th><th>${T("sold")}</th><th>${T("profit")}</th><th>${T("lost")}</th></tr></thead>
        <tbody>${rows}</tbody></table></section>
      <div class="ls-panels">${panel(T("by_total"), T("whole"), bars(v.runs, r => r.profit))}${panel(T("by_best"), T("whole"), bars(v.runs, r => r.best))}</div>`;
  }

  function deskHtml(v) {
    const runs = v.runs.map(r => `<tr class="${L.pick === r.run ? "yours" : ""}"><td class="mk-ico">${Tutor.cargo(r.good)}</td>
      <td class="mk-name"><b>${esc(r.good_name)}</b><span>${route(r)}</span></td>
      <td class="mk-do"><button type="button" class="ls-back${L.pick === r.run ? " on" : ""}" id="ls-run-${r.run}" data-run="${r.run}" aria-pressed="${L.pick === r.run}"${
        L.answered ? "" : " disabled"}>${L.pick === r.run ? T("picked") : T("pick")}</button></td></tr>`).join("");
    return `<div class="ls-tally tally-parts">${recordHtml(v)}<section class="card mk"><header class="mk-head"><h2>${T("choose")}</h2></header>
        <table class="mk-table ls-runs"><tbody>${runs}</tbody></table></section>
      ${L.answered ? "" : `<p class="cx-warn ls-locked">${T("locked")}</p>`}
      <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button>
        <button type="button" class="primary ls-set-sail" id="ls-end"${L.answered && L.pick !== null ? "" : " disabled"}>${T("end")}</button><span></span></div></div>`;
  }

  function resultHtml() {
    const r = L.reply.result, v = view(), good = r.grade === "good";
    const line = { good: "good", risky: "risky", disaster: "bad" }[r.grade];
    const mood = { good: ["happy", "portrait"], risky: ["sly", "idle"], disaster: ["angry", "speaking"] }[r.grade];
    const complete = good && L.answered;
    const byRun = i => v.runs.find(x => x.run === i);
    const average = i => L.reply.ranked.find(x => x.run === i).average;
    const ranked = L.reply.ranked.map(x => byRun(x.run));
    const well = good ? T("well_good") : r.grade === "risky" ? T("well_second") : T("well_none");
    const badly = good ? T3("badly_good") : T("badly", { amount: shortMoney(r.best_average - r.chosen_average) });
    const figure = (cls, name, value, count) => `<div class="${cls}"><small>${name}</small><strong${count === undefined ? "" : ` data-count="${count}"`}>${value}</strong></div>`;
    return `<div class="ls-result ${r.grade}">${tutorHtml("tally:result:" + r.grade, mood, line, "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: T("title"), grade: r.grade, complete, learned: T("learned") })}
      <div class="ls-result-stats">${figure(good ? "positive" : "negative", T("yours"), shortMoney(r.chosen_average), r.chosen_average)}
        ${figure("positive", T("best"), shortMoney(r.best_average), r.best_average)}${figure("ls-sold", T("sailed"), num(byRun(r.chosen).voyages))}</div>
      <div class="ls-panels one tally-parts">${panel(T("by_voyage"), T("answer"), bars(ranked, x => average(x.run), r.chosen))}</div>
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T("better_text", { run: esc(full(byRun(r.best))), amount: shortMoney(r.best_average) })}</p>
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
    L.visit = 0;                                   // a new attempt: another record
    L.pick = null;
    await ask([]);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "journal";
      L.wrong = !L.answered;
      return render(b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : TallyLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    if (b.dataset.run) { L.pick = Number(b.dataset.run); return render(b.id); }
    if (b.id === "ls-end") {
      await ask([{ do: "back", run: L.pick }]);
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
