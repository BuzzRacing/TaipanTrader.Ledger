"use strict";

/* THE MANUAL'S TROUBLE LESSON: the plea. It takes the right-hand page of the Trouble chapter in the pattern of
   design/manual-style.md, on the shared LessonKit (lesson.js).
   - Customs in a foreign port found contraband and the fine is big, so the jail's plea is waiting. The offer is the
     game's own (jail.js markup, jail.css), put by that port's warden in front of her cell, as in the desk lesson.
   - An answer goes to the practice process, which answers the plea and serves the months by the jail's own rules.
     The grade is for the answer, never for luck: every answer is played out many times and the real cost counts
     the fine, what the crew drinks, what spoils and the months the fleet sits idle.
   - Wording is "man.pl.*" (manual_text.py), the words all lessons share are "man.m3.*", and the jail's own lines
     are "plea.*". */
const PleaLesson = (() => {
  const KEY_DONE = "seatrader_manual_plea_done";
  const LESSON = "trouble-plea";
  const L = {
    host: null, info: null, reply: null, moves: [], visit: 0, answered: false, wrong: false,
    busy: false, error: "", month: null, newMonth: false, presentation: null,
  };
  const T = (key, vars) => te("man.pl." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words all lessons share
  const { num, tickIcon } = LessonKit;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const answer = months => T("ans_" + months);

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
  /* The port's warden, flush right, in front of her cell. */
  function wardenHtml(step, mood, line, inner) {
    const v = view();
    const cell = Media.choose("port", [v.port], "jail_cell", { mode: "fixed", strict: true })
      || Media.choose("port", [v.port], "night", { mode: "fixed", strict: true });
    const html = Tutor.panel("warden_" + v.port, step, mood,
      `<h2>${T("title")}</h2>${inner}${line ? `<p class="tu-say">${T("say." + line)}</p>` : ""}`);
    return html.replace('class="card tu"', `class="card tu ls-jail"${cell && cell.t === "image" ? ` style="--cell:url('${esc(encodeURI(cell.u))}')"` : ""}`);
  }

  function stepHtml(v) {
    const goal = `<p class="ls-goal">${T("goal")}</p>`;
    const scene = `<p>${T(v.qty ? "scene" : "scene_dry", { port: esc(v.port_name), fine: shortMoney(v.fine), silver: shortMoney(v.silver),
      qty: num(v.qty), good: esc(v.good_name.toLowerCase()), earn: shortMoney(v.earn) })}</p>`;
    if (!L.answered) {
      const choices = [["trade", T("ask_trade")], ["anchor", T("ask_anchor")], ["free", T("ask_free")]];
      return wardenHtml("plea:ask", ["portrait", "speaking", "idle"], "open", `${goal}${scene}<h3 id="ls-ask">${T("ask")}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T("ask_wrong")}</p>`);
    }
    return wardenHtml("plea:weigh", ["sly", "hungry", "idle"], "open", `${goal}${scene}<p class="note" role="status">${T("ask_right")}</p>`);
  }

  /* The jail's offer, as the game's plea puts it. */
  function pleaHtml(v) {
    const off = L.answered ? "" : " disabled";
    const options = v.opts.map(o => o.months
      ? `<button type="button" id="ls-plea-${o.months}" class="jl-opt cell" data-months="${o.months}"${off}><small>${te("plea.share", { pct: Math.round(o.share * 100) })}</small>
          <b>${te("plea.months", { months: o.months, s: o.months === 1 ? "" : "s" })}</b><span class="jl-amt">${te("plea.pay", { pay: shortMoney(o.pay) })}</span></button>`
      : `<button type="button" id="ls-plea-0" class="jl-opt pay" data-months="0"${off}><small>${te("plea.share", { pct: 100 })}</small>
          <b>${te("plea.pay_all")}</b><span class="jl-amt">${shortMoney(o.pay)}</span></button>`).join("");
    return `<section class="card ls-plea"><p class="eyebrow">${te("plea.eyebrow", { port: esc(v.port_name) })}</p>
      <h2 id="ls-plea-title" tabindex="-1">${te("plea.title", { fine: shortMoney(v.fine) })}</h2>
      <p>${te("plea.why.contraband")} ${T("choose", { port: esc(v.port_name) })}</p>
      <div class="jl-opts" role="group" aria-labelledby="ls-plea-title">${options}</div>
      ${L.answered ? `<p class="muted">${te("plea.note")}</p>` : `<p class="cx-warn ls-locked">${T("locked")}</p>`}
      <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button></div></section>`;
  }

  /* Every answer, played out many times; the one given is marked. */
  function tableHtml(r) {
    const rows = L.reply.table.map(x => `<tr${x.months === r.months ? ' class="yours"' : ""}><th>${answer(x.months)}</th>
      <td>${shortMoney(x.pay)}</td><td>${shortMoney(x.inside)}</td><td>${shortMoney(x.idle)}</td><td>${shortMoney(x.total)}</td></tr>`).join("");
    return `<section class="ls-buttons ls-months ls-plans"><h3>${T("table", { trials: L.reply.trials })}</h3><table>
      <thead><tr><th>${T("col_answer")}</th><th>${T("col_paid")}</th><th>${T("col_inside")}</th><th>${T("col_idle")}</th><th>${T("col_total")}</th></tr></thead>
      <tbody>${rows}</tbody></table></section>`;
  }

  function resultHtml() {
    const r = L.reply.result, good = r.grade === "good";
    const line = { good: "good", risky: "risky", disaster: "bad" }[r.grade];
    const mood = { good: ["happy", "sly", "portrait"], risky: ["sly", "speaking"], disaster: ["hungry", "angry", "speaking"] }[r.grade];
    const complete = good && L.answered;
    const row = months => L.reply.table.find(x => x.months === months);
    const mine = row(r.months), best = row(r.best);
    const well = good ? T("well_good") : r.months === 0 ? T("well_paid") : T("well_none");
    const badly = good ? T3("badly_good") : T("badly_more", { ans: answer(r.best), amount: shortMoney(mine.total - best.total) });
    const figure = (cls, name, value) => `<div class="${cls}"><small>${name}</small><strong>${value}</strong></div>`;
    return `<div class="ls-result ${r.grade}">${wardenHtml("plea:result:" + r.grade, mood, line, "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: answer(r.months), grade: r.grade, complete, learned: T("learned") })}
      <div class="ls-result-stats">${figure("negative", T("paid"), shortMoney(r.paid))}
        ${figure(r.inside > 0 ? "negative" : "positive", T("inside"), shortMoney(r.inside))}
        ${figure(r.idle > 0 ? "negative" : "positive", T("idle"), shortMoney(r.idle))}</div>
      ${tableHtml(r)}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T("better_text", { ans: answer(r.best) })}</p>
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
    // The panel above the offer never shrinks from one screen to the next.
    const above = () => L.host.querySelector(".ls-lower") && L.host.querySelector(".card.tu");
    const tall = above() ? above().offsetHeight : 0;
    let body = "";
    if (L.error) {
      body = `<section class="card"><p class="note bad" role="alert">${T3(L.error)}</p>
        <div class="ls-row"><button type="button" class="primary" id="ls-reset">${T3(L.error === "refused" ? "reset" : "retry")}</button></div></section>`;
    } else if (v) {
      body = L.reply.done ? resultHtml() : stepHtml(v) + `<div class="ls-lower">${pleaHtml(v)}</div>`;
    }
    LessonKit.draw(L.host, `<div class="ls">${L.newMonth ? `<p class="note" role="status">${T3("new_month")} <a href="/">${T3("to_game")}</a></p>` : ""}${body}</div>`,
      !!L.reply?.done);
    if (tall && above()) above().style.minHeight = tall + "px";
    if (scroller) scroller.scrollTop = L.reply && L.reply.done ? 0 : at;
    const el = had && find(had);
    if (el && !el.disabled) el.focus({ preventScroll: focus !== "ls-grade" });
  }

  async function reset() {
    L.visit = 0;                                   // a new attempt: another port, another fine
    await ask([]);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "anchor";
      L.wrong = !L.answered;
      return render(L.answered ? "ls-plea-title" : b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : PleaLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    if (b.dataset.months !== undefined) {
      await ask([{ do: "plea", months: Number(b.dataset.months) }]);
      return render(L.reply && L.reply.done ? "ls-grade" : b.id);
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
