"use strict";

/* THE MANUAL'S PORT AUTHORITY LESSON: the declaration desk (design/manual-spec.md section 10c). It takes the
   right-hand page of the Port Authority chapter in the pattern of design/manual-style.md, on the shared
   LessonKit (lesson.js).
   - The desk is the game's own (customs.js markup and customs.css): rate badge, her tell, the cargo line with
     "Keep sealed aboard", the four pay buttons and the tax due. As at the real desk, what the hold is worth is
     not shown before the ruling. One difference: the cargo is the Market's own row (picture flush left, name,
     units), not the desk's round thumbnail.
   - Manila's tax lady keeps the desk. Her face follows the button as at the real desk (sly for Pay Nothing, idle
     for Correct, happy for More), and her wide result pictures show the ruling (tax_good, tax_bad).
   - A big fine brings the jail's plea (jail.js markup, jail.css) from Manila's warden in front of Manila's cell.
   - The ruling is rolled by the game's own desk on a throwaway game. The grade is for the button pressed, never
     for luck, and the result sets all four buttons side by side.
   - Wording is "man.a1.*" (manual_text.py), the words all lessons share are "man.m3.*", and the desk's own lines
     are "customs.*" and "plea.*". */
const DeskLesson = (() => {
  const KEY_DONE = "seatrader_manual_a1_done";
  const LESSON = "authority-desk";
  const OFFICER = "officer_manila", WARDEN = "warden_manila";
  /* The roles her picture is taken from, first that she has (as customs.js MOOD_SETS). */
  const FACES = { ask: ["portrait", "speaking", "idle"], open: ["idle", "speaking"], nothing: ["sly"],
    less: ["sad", "hungry", "sly"], correct: ["idle", "bored"], more: ["happy"], sealed: ["idle"] };
  const PAYS = ["nothing", "less", "correct", "more"];
  const MANNER = { nothing: "hungry", less: "curious", correct: "bored", more: "over" };   // as customs.js
  const RATE_HOT = 0.06;
  const L = {
    host: null, info: null, reply: null, moves: [], pay: null, sealed: false, tell: 0, answered: false, wrong: false,
    cargo: null, last: "", busy: false, error: "", month: null, newMonth: false, presentation: null,
  };
  const T = (key, vars) => te("man.a1." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words all lessons share
  const { num, tickIcon } = LessonKit;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const percent = rate => (Math.round(rate * 1000) / 10).toString();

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

  /* ------------------------------------------------------------ the pieces -- */
  function tutorHtml(step, mood, line, inner) {
    return Tutor.panel(OFFICER, step, mood, `<h2>${T("title")}</h2>${inner}${line ? `<p class="tu-say">${T("say." + line)}</p>` : ""}`);
  }

  /* The warden, flush right, in front of Manila's cell. */
  function wardenHtml(step, inner) {
    const cell = Media.choose("port", [view().port], "jail_cell", { mode: "fixed", strict: true })
      || Media.choose("port", [view().port], "night", { mode: "fixed", strict: true });
    const html = Tutor.panel(WARDEN, step, ["angry", "sly", "hungry"], `<h2>${te("plea.eyebrow", { port: view().port_name })}</h2>${inner}<p class="tu-say">${T("say.jail")}</p>`);
    return html.replace('class="card tu"', `class="card tu ls-jail"${cell && cell.t === "image" ? ` style="--cell:url('${esc(encodeURI(cell.u))}')"` : ""}`);
  }

  /* Her picture changes with the button, as it does at the real desk. */
  function stepHtml(v) {
    const goal = `<p class="ls-goal">${T("goal")}</p>`;
    if (!L.answered) {
      const scene = `<p>${T("scene", { port: v.port_name, qty: num(v.qty), good: v.good_name, rate: percent(v.rate) })}</p>`;
      const choices = [["worth", T("ask_worth")], ["named", T("ask_named")], ["figure", T("ask_figure")]];
      return tutorHtml("desk:ask", FACES.ask, "open", `${goal}${scene}<h3 id="ls-ask">${T("ask")}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T("ask_wrong")}</p>`);
    }
    const face = L.sealed ? "sealed" : L.pay || "open";
    return tutorHtml("desk:" + face, FACES[face], "open", `${goal}<p class="note" role="status">${T("ask_right")}</p>`);
  }

  /* The jail's offer, as the game's plea puts it. */
  function pleaHtml() {
    const v = view(), plea = L.reply.plea;
    const options = plea.opts.map(o => o.months
      ? `<button type="button" id="ls-plea-${o.months}" class="jl-opt cell" data-months="${o.months}"><small>${te("plea.share", { pct: Math.round(o.share * 100) })}</small>
          <b>${te("plea.months", { months: o.months, s: o.months === 1 ? "" : "s" })}</b><span class="jl-amt">${te("plea.pay", { pay: shortMoney(o.pay) })}</span></button>`
      : `<button type="button" id="ls-plea-0" class="jl-opt pay" data-months="0"><small>${te("plea.share", { pct: 100 })}</small>
          <b>${te("plea.pay_all")}</b><span class="jl-amt">${shortMoney(o.pay)}</span></button>`).join("");
    return wardenHtml("desk:plea", `<p>${te("plea.why.desk")}</p>`)
      + `<div class="ls-lower"><section class="card ls-plea"><h2 id="ls-plea-title" tabindex="-1">${te("plea.title", { fine: shortMoney(plea.amount) })}</h2>
        <p>${T("plea_choose", { port: v.port_name })}</p><div class="jl-opts" role="group" aria-labelledby="ls-plea-title">${options}</div>
        <p class="muted">${te("plea.note")}</p>
        <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button></div></section></div>`;
  }

  /* The desk's rate badge, heat-coloured as at the real desk (customs.js head). */
  function rateHtml(v) {
    const stops = [[0, [127, 211, 168]], [0.5, [226, 186, 96]], [1, [230, 92, 80]]];
    const heat = Math.max(0, Math.min(1, v.rate / RATE_HOT));
    const i = heat <= 0.5 ? 0 : 1, a = stops[i], b = stops[i + 1], f = (heat - a[0]) / (b[0] - a[0]);
    const color = "rgb(" + a[1].map((c, k) => Math.round(c + (b[1][k] - c) * f)).join(",") + ")";
    const diff = Math.round((v.rate - v.usual_rate) * 1000) / 10;
    const move = Math.abs(diff) < 0.05 ? te("customs.rate_base") : te(diff > 0 ? "customs.rate_up" : "customs.rate_down", { base: percent(v.usual_rate) + "%" });
    return `<div class="cx-rate heat" style="--heat:${color};--at:${Math.round(heat * 100)}%" title="${move}"><small>${te("customs.rate")}</small><b>${percent(v.rate)}%</b><span class="cx-heat" aria-hidden="true"><i></i></span></div>`;
  }

  const due = v => (L.sealed ? shortMoney(0) : !L.pay ? "—" : L.pay === "less" ? "&lt; " + shortMoney(v.tax.correct) : shortMoney(v.tax[L.pay]));

  function deskHtml(v) {
    const off = L.answered ? "" : " disabled", state = L.pay ? MANNER[L.pay] : "bored";
    const tell = te(`customs.tell_${state}.${L.tell}`, { good: v.good_name.toLowerCase() });
    const sub = k => te("customs.pay_sub." + k, { tax: shortMoney(v.tax[k]), over: Math.round((v.more_share - 1) * 100) });
    const warn = !L.sealed && (L.pay === "nothing" || L.pay === "less") ? te("customs.pay_warn." + L.pay) : "";
    const ready = L.answered && (L.pay || L.sealed);
    return `<section class="card cx-desk ls-desk" data-state="${state}">
      <header class="cx-head"><div><p class="eyebrow">${te("customs.authority", { port: v.port_name })}</p></div>${rateHtml(v)}</header>
      <p class="cx-tell">${tell}</p>
      <table class="mk-table ls-desk-cargo"><thead><tr><th colspan="2">${te("col.cargo")}</th><th class="n">${te("customs.qty")}</th><th></th></tr></thead>
      <tbody><tr class="${L.sealed ? "sealed" : ""}"><td class="mk-ico">${Tutor.cargo(v.good)}</td><td class="mk-name"><b>${esc(v.good_name)}</b></td>
        <td class="n mk-num"><b class="mk-price">${num(v.qty)}</b></td>
        <td class="ls-seal"><label class="cx-seal" title="${te("customs.seal_tip")}"><input type="checkbox" id="ls-seal"${L.sealed ? " checked" : ""}${off}><span>${te("customs.seal")}</span></label></td></tr></tbody></table>
      <p class="eyebrow cx-pay-head" id="ls-pay-head">${te(L.pay ? "customs.pay_head" : "customs.pay_pick")}</p>
      <div class="cx-pay" role="radiogroup" aria-labelledby="ls-pay-head">${PAYS.map(k =>
        `<button type="button" id="ls-pay-${k}" class="cx-pay-btn ${k}${L.pay === k && !L.sealed ? " on" : ""}" data-pay="${k}" role="radio" aria-checked="${L.pay === k}"${L.answered && !L.sealed ? "" : " disabled"}><b>${te("customs.pay." + k)}</b><small>${sub(k)}</small></button>`).join("")}</div>
      <p class="cx-warn">${L.answered ? warn : T("locked")}</p>
      <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button>
        <button type="button" class="primary ls-set-sail" id="ls-declare"${ready ? "" : " disabled"}>${te("customs.declare_btn")}</button>
        <div class="cx-sums"><span class="due"><small>${te("customs.total_tax")}</small><b>${due(v)}</b></span></div></div></section>`;
  }

  /* All four buttons on this very hold: what the lesson is for. */
  function tableHtml(r, table) {
    return `<section class="ls-buttons"><h3>${T("table")}</h3><table><thead><tr><th></th><th>${T("col_usual")}</th><th>${T("col_average")}</th><th>${T("col_worst")}</th></tr></thead>
      <tbody>${table.map(row => {
        const mine = !r.sealed && row.choice === r.choice;
        return `<tr class="${row.choice}${mine ? " mine" : ""}"><th>${te("customs.pay." + row.choice)}${mine ? ` <small>${T("yours")}</small>` : ""}</th>
          <td>${shortMoney(row.usual)}</td><td>${shortMoney(row.average)}</td><td>${shortMoney(row.worst)}</td></tr>`;
      }).join("")}</tbody></table></section>`;
  }

  function resultHtml() {
    const r = L.reply.result, v = view(), table = L.reply.table, good = r.grade === "good";
    const row = k => table.find(x => x.choice === k);
    const line = { good: "good", risky: "risky", disaster: "bad", unfinished: "nudge" }[r.grade];
    const complete = good && L.answered, jailed = !!(r.jail && r.jail.months);
    const months = jailed ? r.jail.months : 0;
    // what happened picks the picture: the cell, her ruling picture, or sealed
    const mood = r.outcome === "caught" ? ["tax_bad", "angry"] : r.outcome === "sealed" ? FACES.sealed : ["tax_good", "happy"];
    const teller = jailed ? wardenHtml("desk:jail", "") : tutorHtml("desk:result:" + r.outcome + ":" + r.grade, mood, line, "");
    // what happened names the first figure
    const ruled = jailed ? T("paid_jail", { months }) : r.outcome === "caught" ? T("paid_caught")
      : r.outcome === "buyout" ? T("paid_buyout") : r.outcome === "sealed" ? T("paid_sealed") : T("paid_tax");
    const well = r.grade === "unfinished" ? T("well_sealed") : r.choice === "more" ? T("well_more") : good ? T("well_correct")
      : r.outcome === "tax" ? T("well_lucky") : T("well_none");
    const badly = r.grade === "unfinished" ? T("badly_sealed")
      : jailed ? T("badly_jail", { months, amount: shortMoney(r.fine) })
      : r.outcome === "caught" ? T("badly_caught", { amount: shortMoney(r.fine) })
      : r.outcome === "buyout" ? T("badly_buyout", { lost: shortMoney(r.lost) })
      : r.choice === "more" ? T("badly_more", { amount: shortMoney(r.tax - v.tax.correct) })
      : good ? T3("badly_good") : T("badly_lucky", { worst: shortMoney(row(r.choice).worst) });
    const sign = r.standing > 0 ? "+" : "";
    return `<div class="ls-result ls-desk-result ${r.grade}">${teller}
      <div class="ls-result-report">${LessonKit.verdict({ title: T("title"), grade: r.grade, complete, learned: T("learned") })}
      <div class="ls-result-stats"><div class="${r.fine ? "negative" : ""}"><small>${ruled}</small><strong data-count="${r.tax + r.fine}">${shortMoney(r.tax + r.fine)}</strong></div>
      <div class="ls-sold ${r.lost ? "negative" : ""}"><small>${T("lost")}</small><strong data-count="${r.lost}">${shortMoney(r.lost)}</strong>${r.units ? `<span>${num(r.units)} ${esc(v.good_name)}</span>` : ""}${Tutor.cargo(v.good, "ls-cargo-art")}</div>
      <div class="${r.standing > 0 ? "positive" : r.standing < 0 ? "negative" : ""}"><small>${T("standing")}</small><strong>${sign}${Math.round(r.standing * 10) / 10}</strong></div></div>
      ${tableHtml(r, table)}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T("better_text", { tax: shortMoney(row("correct").usual), worst: shortMoney(row("less").worst) })}</p>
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
    // The panel above the desk (or above the jail's offer) never shrinks from one screen to the next.
    const above = () => L.host.querySelector(".ls-lower") && L.host.querySelector(".card.tu");
    const tall = above() ? above().offsetHeight : 0;
    let body = "";
    if (L.error) {
      body = `<section class="card"><p class="note bad" role="alert">${T3(L.error)}</p>
        <div class="ls-row"><button type="button" class="primary" id="ls-reset">${T3(L.error === "refused" ? "reset" : "retry")}</button></div></section>`;
    } else if (v) {
      body = L.reply.done ? resultHtml() : L.reply.plea ? pleaHtml() : stepHtml(v) + `<div class="ls-lower">${deskHtml(v)}</div>`;
    }
    LessonKit.draw(L.host, `<div class="ls">${L.newMonth ? `<p class="note" role="status">${T3("new_month")} <a href="/">${T3("to_game")}</a></p>` : ""}${body}</div>`,
      !!L.reply?.done);
    if (tall && above()) above().style.minHeight = tall + "px";
    if (scroller) scroller.scrollTop = at;
    const el = had && find(had);
    // Only a ruling or the jail's offer moves the page; answering and choosing a button leave it where it is.
    if (el && !el.disabled) el.focus({ preventScroll: focus !== "ls-grade" && focus !== "ls-plea-title" });
  }

  async function reset() {
    L.pay = null;
    L.sealed = false;
    if (L.cargo) L.last = L.cargo.good;
    L.cargo = null;                               // a new attempt: another cargo and another landing
    await ask([]);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "named";
      L.wrong = !L.answered;
      return render(L.answered ? "ls-pay-correct" : b.id);
    }
    if (b.dataset.pay) {
      if (L.pay !== b.dataset.pay) L.tell = Math.floor(Math.random() * 3);
      L.pay = b.dataset.pay;
      return render(b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : DeskLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    if (b.id === "ls-declare") {
      await ask([{ do: "declare", choice: L.pay || "correct", sealed: L.sealed }]);
      return render(!L.reply ? "ls-declare" : L.reply.done ? "ls-grade" : L.reply.plea ? "ls-plea-title" : "ls-declare");
    }
    if (b.dataset.months !== undefined) {
      await ask(L.moves.concat([{ do: "plea", months: Number(b.dataset.months) }]));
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
      host.oninput = null;
      host.onclick = click;
      host.onchange = e => { if (e.target.id === "ls-seal") { L.sealed = e.target.checked; render("ls-seal"); } };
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
