"use strict";

/* THE MANUAL'S LATE GAME LESSON: the patron's shares (design/manual-spec.md section 10i). It takes the right-hand
   page of the Late game chapter in the pattern of design/manual-style.md, on the shared LessonKit (lesson.js).
   - Each port is drawn as the Captain's screen draws its share card (player.js sharesCard; deck.css .pt-service),
     with the game's own Place and Take back buttons.
   - A move goes to the practice process, never to the game, which places the share by the game's own rules. The
     saving is shown only once the placements are sealed.
   - Wording is "man.lt.*" (manual_text.py), the words all lessons share are "man.m3.*", and the game's own lines
     are "shares.*". */
const LateLesson = (() => {
  const KEY_DONE = "seatrader_manual_late_done";
  const LESSON = "patron-shares";
  const L = {
    host: null, info: null, reply: null, moves: [], visit: 0, answered: false, wrong: false,
    busy: false, error: "", month: null, newMonth: false, presentation: null,
  };
  const T = (key, vars) => te("man.lt." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words all lessons share
  const { tickIcon } = LessonKit;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const data = () => (L.info && L.info.data) || {};
  const portName = k => ((data().ports || {})[k] || {}).name || k;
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
    if (r.done && r.result.grade === "good" && L.answered) store(KEY_DONE, "1");
    return true;
  }

  /* ------------------------------------------------------------ the pieces -- */
  function tutorHtml(step, mood, line, inner) {
    return Tutor.panel("mayor", step, mood, `<h2>${T("title")}</h2>${inner}${line ? `<p class="tu-say">${T("say." + line)}</p>` : ""}`);
  }

  /* Her face: gracious while the shares are in hand, pleased once all are placed. */
  function stepHtml(v) {
    const goal = `<p class="ls-goal">${T("goal")}</p>`, scene = `<p>${T("scene", { rank: v.rank, n: v.earned })}</p>`;
    if (!L.answered) {
      const choices = [["silver", T("ask_silver")], ["rank", T("ask_rank")], ["monthly", T("ask_monthly")]];
      return tutorHtml("late:ask", ["portrait", "speaking", "idle"], "open",
        `${goal}${scene}<h3 id="ls-ask">${T("ask")}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T("ask_wrong")}</p>`);
    }
    const placed = !v.free;
    return tutorHtml(placed ? "late:placed" : "late:placing", placed ? ["happy", "portrait"] : ["speaking", "portrait", "idle"], "open",
      `${goal}${scene}<p class="note" role="status">${T("ask_right")}</p>`);
  }

  const handHtml = v => `<section class="card ls-hand" role="status"><div><small>${T("to_place")}</small><b>${v.free}<i> / ${v.earned}</i></b></div>
    <span class="ls-tokens" aria-hidden="true">${"<i class=\"on\"></i>".repeat(v.free) + "<i></i>".repeat(v.earned - v.free)}</span>
    <p>${T("each", { cut: percent(v.cut) })}</p></section>`;

  const stat = (name, value, tone) => `<div class="pt-stat${tone ? " " + tone : ""}"><dt>${name}</dt><dd>${value}</dd></div>`;
  const btn = (move, port, label, off, cls) => `<button type="button" class="${cls}" id="ls-${move}-${port}" data-move="${move}" data-port="${port}"${
    off || !L.answered ? " disabled" : ""}>${label}</button>`;

  /* One port's share card: its picture with the name over it, the two buttons and the figures. */
  function portHtml(c) {
    const pic = Media.html("port", c.port, "banner", "pt-service-image", ((data().graphics || {}).ports || {})[c.port], { slot: "ls-share:" + c.port, mode: "fixed" });
    const head = `<header class="pt-service-head"><h2>${esc(portName(c.port))}</h2></header>`;
    return `<section class="card pt-service ls-share${c.here ? " held" : ""}${pic ? " has-pic" : ""}"><div class="pt-service-in">
      ${pic ? `<div class="pt-service-pic">${pic}${head}</div>` : head}
      <div class="pt-service-data"><dl class="pt-stats">${stat(T("landed"), shortMoney(c.landed))}
        ${stat(T("tax"), c.home ? T("no_tax") : percent(c.rate) + "%", c.home ? "up" : "")}
        ${stat(T("yours"), `${c.here} / ${c.total}`, c.here ? "up" : "")}${stat(T("left"), c.left)}</dl></div>
      <div class="pt-service-body"><div class="pt-actions">${btn("place", c.port, T("place"), !c.can_place, "primary")}
        ${btn("take", c.port, T("take"), !c.can_take, "pt-go")}</div></div></div></section>`;
  }

  function deskHtml(v) {
    return `<div class="pt ls-shares">${handHtml(v)}<div class="ls-ports">${v.ports.map(portHtml).join("")}</div>
      ${L.answered ? "" : `<p class="cx-warn ls-locked">${T("locked")}</p>`}
      <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button>
        <button type="button" class="primary ls-set-sail" id="ls-end"${L.answered ? "" : " disabled"}>${T("end")}</button><span></span></div></div>`;
  }

  /* Each port's yearly tax bill, with the shares as placed and as they save the most. */
  function tableHtml() {
    const rows = L.reply.table.map(x => `<tr${x.mine !== x.best ? ' class="differs"' : ""}><th>${esc(portName(x.port))}</th>
      <td>${x.bill ? shortMoney(x.bill) : T("no_tax")}</td><td>${x.mine}</td><td>${x.best}</td></tr>`).join("");
    return `<section class="ls-buttons ls-months ls-bills"><h3>${T("table")}</h3><table><thead><tr><th></th><th>${T("col_bill")}</th><th>${T("col_yours")}</th><th>${T("col_best")}</th></tr></thead>
      <tbody>${rows}</tbody></table></section>`;
  }

  function resultHtml() {
    const r = L.reply.result, good = r.grade === "good";
    const line = { good: "good", risky: "risky", disaster: "bad" }[r.grade];
    const mood = { good: ["happy", "portrait"], risky: ["sly", "idle"], disaster: ["angry", "speaking"] }[r.grade];
    const complete = good && L.answered;
    const list = L.reply.table.filter(x => x.best).map(x => T("in_port", { n: x.best, port: portName(x.port) })).join(", ");
    const well = good ? T("well_good") : r.placed === r.earned && r.saved ? T("well_placed") : r.saved ? T("well_saved") : T("well_none");
    const badly = good ? T3("badly_good") : r.at_home ? T("badly_home")
      : r.placed < r.earned ? T("badly_idle", { n: r.earned - r.placed }) : T("badly_less", { short: shortMoney(r.best - r.saved) });
    const figure = (cls, name, value, count) => `<div class="${cls}"><small>${name}</small><strong${count === undefined ? "" : ` data-count="${count}"`}>${value}</strong></div>`;
    return `<div class="ls-result ${r.grade}">${tutorHtml("late:result:" + r.grade, mood, line, "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: T("title"), grade: r.grade, complete, learned: T("learned") })}
      <div class="ls-result-stats">${figure(good ? "positive" : "negative", T("saved"), shortMoney(r.saved), r.saved)}
        ${figure("", T("best"), shortMoney(r.best), r.best)}${figure("ls-sold", T("placed"), r.placed + " / " + r.earned)}</div>
      ${tableHtml()}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T("better_text", { list, best: shortMoney(r.best) })}</p>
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
    // Only the result moves the page; placing a share leaves it where it is.
    if (el && !el.disabled) el.focus({ preventScroll: focus !== "ls-grade" });
  }

  async function reset() {
    L.visit = 0;                                   // a new attempt: another year's landings
    await ask([]);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "rank";
      L.wrong = !L.answered;
      return render(b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : LateLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    if (b.dataset.move) {
      await ask(L.moves.concat([{ do: b.dataset.move, port: b.dataset.port }]));
      return render(b.id);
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
