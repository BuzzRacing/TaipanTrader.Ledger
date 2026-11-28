"use strict";

/* THE MANUAL'S STORMS LESSON: the weather glass (design/manual-spec.md section 10e). It takes the right-hand page
   of the Storms chapter in the pattern of design/manual-style.md, on the shared LessonKit (lesson.js).
   - The courses are the game's own Set sail cards (player.js chartTab; deck.css .dests .sail-card), with the
     shared sailIcon (market-trade.js) and the yard's own "Repair all" button.
   - A move goes to the practice process, never to the game. No storm is rolled: the result shows each course's
     chance of one, as the fleet lay and mended, by the game's own sums.
   - Tilly Marsh reports from the sea of the course picked, in its weather, with the pictures the Newspaper's
     weather glass uses (WeatherGlass.shots).
   - Wording is "man.st.*" (manual_text.py), the words all lessons share are "man.m3.*", and the game's own lines
     are "sail.*" and "fleet.repair_all". */
const StormLesson = (() => {
  const KEY_DONE = "seatrader_manual_storms_done";
  const LESSON = "storm-glass";
  const KINDS = ["calm", "fair", "squalls", "typhoon"];
  const HUE = [118, 100, 42, 4];                     // the route card's edge, by its weather
  const L = {
    host: null, info: null, reply: null, moves: [], visit: 0, dest: "", answered: false, wrong: false,
    busy: false, error: "", month: null, newMonth: false, presentation: null,
  };
  const T = (key, vars) => te("man.st." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words all lessons share
  const { tickIcon } = LessonKit;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const data = () => (L.info && L.info.data) || {};
  const port = k => (data().ports || {})[k] || {};
  const portName = k => port(k).name || (view().courses.find(c => c.port === k) || {}).name || k;
  const weather = level => (data().weather || [])[level] || KINDS[level];
  const chance = x => x <= 0 ? "0%" : x < 0.01 ? "&lt;1%" : Math.round(x * 100) + "%";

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
    return Tutor.panel("crier", step, mood, `<h2>${T("title")}</h2>${inner}${line ? `<p class="tu-say">${T("say." + line)}</p>` : ""}`);
  }

  /* The sea of one course in its weather, for her picture. */
  const sea = c => `weather:${c.level}:${port(c.port).region || ""}`;

  /* At home until a course is picked; then she is out on that sea. */
  function stepHtml(v) {
    const goal = `<p class="ls-goal">${T("goal")}</p>`;
    if (!L.answered) {
      const choices = [["sure", T("ask_sure")], ["likely", T("ask_likely", { pct: Math.round(v.accuracy * 100) })], ["nothing", T("ask_nothing")]];
      return tutorHtml("storm:ask", ["portrait", "speaking", "idle"], "open",
        `${goal}<p>${T("scene", { port: portName(v.port), ships: v.ships, hull: v.hull })}</p><h3 id="ls-ask">${T("ask", { weather: weather(1) })}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T("ask_wrong")}</p>`);
    }
    const picked = v.courses.find(c => c.port === L.dest);
    return tutorHtml(picked ? "storm:" + picked.port : "storm:home",
      picked ? [sea(picked), "portrait"] : ["portrait", "speaking", "idle"], "open",
      `${goal}<p class="note" role="status">${T("ask_right")}</p>`);
  }

  function fleetHtml(v) {
    const action = v.repair > 0
      ? `<button type="button" class="primary" id="ls-repair"${L.answered ? "" : " disabled"}>${te("fleet.repair_all", { cost: shortMoney(v.repair) })}</button>`
      : `<p class="ls-mended">${tickIcon()} ${T("mended", { paid: shortMoney(L.paid) })}</p>`;
    return `<section class="card ls-fleet ${v.repair > 0 ? "worn" : "sound"}" role="status">
      <div><small>${T("hull")}</small><b>${v.hull}%</b></div>
      <div><small>${T("silver")}</small><b>${shortMoney(v.silver)}</b></div>${action}
      <span class="ls-hull-bar" aria-hidden="true"><i style="width:${v.hull}%"></i></span></section>`;
  }

  function courseHtml(c) {
    const art = Media.html("port", c.port, "banner", "dest-img", ((data().graphics || {}).ports || {})[c.port],
      { slot: "ls-sail:" + c.port, mode: "fixed" });
    const stat = (cls, icon, name, value) =>
      `<span class="dest-stat${cls}">${sailIcon(icon)}<span><small>${name}</small><strong>${value}</strong></span></span>`;
    const on = L.dest === c.port;
    return `<button type="button" class="dest sail-card${on ? " on" : ""}" id="ls-to-${c.port}" data-to="${c.port}" aria-pressed="${on}"${L.answered ? "" : " disabled"}
      style="--risk-hue:${HUE[c.level]};--risk-level:100%">
      <span class="dest-art">${art}<span class="dest-title"><b>${esc(portName(c.port))}</b></span></span>
      <span class="dest-data">${stat(" wx" + c.level, KINDS[c.level], te("sail.weather"), esc(weather(c.level)))}
        ${stat("", "distance", te("sail.distance"), c.distance.toLocaleString("en-US"))}</span></button>`;
  }

  function deskHtml(v) {
    const go = L.dest ? te("sail.go", { port: portName(L.dest) }) : T("choose");
    return `<div class="ls-storm">${fleetHtml(v)}<h3 class="ls-courses-title">${T("choose")}</h3>
      <div class="dests ls-courses">${v.courses.map(courseHtml).join("")}</div>
      ${L.answered ? "" : `<p class="cx-warn ls-locked">${T("locked")}</p>`}
      <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button>
        <button type="button" class="primary ls-set-sail" id="ls-sail"${L.answered && L.dest ? "" : " disabled"}>${go}</button><span></span></div></div>`;
  }

  /* Every course, as the fleet lay and mended; the cell she sailed on is marked. */
  function tableHtml(r) {
    const v = view();
    const rows = v.courses.map((c, i) => {
      const cell = (list, mine) => `<td${mine ? ' class="yours"' : ""}>${chance(list[i].damaging)}</td>`;
      return `<tr><th>${esc(portName(c.port))}<small>${esc(weather(c.level))}</small></th>${
        cell(L.reply.worn, c.port === r.port && !r.mended)}${cell(L.reply.sound, c.port === r.port && r.mended)}</tr>`;
    }).join("");
    return `<section class="ls-buttons ls-months ls-seas"><h3>${T("table")}</h3><table><thead><tr><th></th><th>${T("col_worn")}</th><th>${T("col_sound")}</th></tr></thead>
      <tbody>${rows}</tbody></table></section>`;
  }

  function resultHtml() {
    const r = L.reply.result, v = view(), good = r.grade === "good", right = r.port === r.best;
    const line = { good: "good", risky: "risky", disaster: "bad" }[r.grade];
    const course = v.courses.find(c => c.port === r.port);
    const complete = good && L.answered;
    const best = portName(r.best);
    const well = good ? T("well_good") : r.mended ? T("well_mended") : right ? T("well_course") : T("well_none");
    const badly = good ? T3("badly_good") : r.mended ? T("badly_course", { port: best }) : right ? T("badly_hull") : T("badly_both", { port: best });
    const figure = (cls, name, value) => `<div class="${cls}"><small>${name}</small><strong>${value}</strong></div>`;
    return `<div class="ls-result ${r.grade}">${tutorHtml("storm:result:" + r.port, [sea(course), "portrait"], line, "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: T("title"), grade: r.grade, complete, learned: T("learned") })}
      <div class="ls-result-stats">${figure(r.caught > 0.1 ? "negative" : "positive", T("storm"), chance(r.caught))}
        ${figure(r.damaging > 0.05 ? "negative" : "positive", T("damaging"), chance(r.damaging))}
        <div class="ls-sold"><small>${T("paid")}</small><strong data-count="${r.paid}">${shortMoney(r.paid)}</strong></div></div>
      ${tableHtml(r)}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T("better_text", { port: best })}</p>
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
    // Only the result moves the page; a choice leaves it where it is.
    if (el && !el.disabled) el.focus({ preventScroll: focus !== "ls-grade" });
  }

  async function reset() {
    L.visit = 0;                                   // a new attempt: another departure
    L.dest = "";
    L.paid = 0;
    await ask([]);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "likely";
      L.wrong = !L.answered;
      return render(L.answered ? "ls-repair" : b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : StormLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    if (b.dataset.to) {
      L.dest = b.dataset.to;
      return render(b.id);
    }
    if (b.id === "ls-repair") {
      const cost = view().repair, silver = view().silver;
      if (await ask(L.moves.concat([{ do: "repair" }]))) L.paid = silver - view().silver || cost;
      return render(L.dest ? "ls-sail" : "ls-to-" + view().courses[0].port);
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
