"use strict";

/* THE MANUAL'S SEA BATTLE LESSON: the sighting (design/manual-spec.md section 10f). It takes the right-hand page
   of the Sea battles chapter in the pattern of design/manual-style.md, on the shared LessonKit (lesson.js).
   - The fight is the game's own screen, laid out on the page: its enemy bar, fleet panel and four buttons
     (battle.js Battle.parts; battle.css, shared through .sf-scope), and its battle pictures.
   - A choice goes to the practice process, never to the game, which plays the round by the game's own rules.
     There is no round clock here.
   - Powder speaks the round's own line and her face follows the round.
   - Wording is "man.sb.*" (manual_text.py), the words all lessons share are "man.m3.*", and the game's own lines
     are "battle.*". */
const SeaLesson = (() => {
  const KEY_DONE = "seatrader_manual_sea_done";
  const LESSON = "sea-sighting";
  const L = {
    host: null, info: null, reply: null, moves: [], visit: 0, answered: false, wrong: false, reckoned: false, scene: null,
    busy: false, error: "", month: null, newMonth: false, presentation: null,
  };
  const T = (key, vars) => te("man.sb." + key, vars);
  const T3 = (key, vars) => te("man.m3." + key, vars);       // the words all lessons share
  const { tickIcon } = LessonKit;
  const view = () => L.reply && L.reply.view;
  const find = id => L.host && L.host.querySelector("#" + id);
  const signed = n => (n > 0 ? "+" : n < 0 ? "−" : "") + shortMoney(Math.abs(n));
  const percent = x => Math.round(x * 100) + "%";
  const CHOICES = ["fight", "run", "retreat", "pay", "pay_cargo", "pay_wu", "accept", "spare"];   // practice.SEA_CHOICES

  async function ask(moves) {
    if (L.busy) return false;
    L.busy = true;
    const r = await LessonKit.post(Object.assign({ lesson: LESSON, moves }, L.visit ? { visit: L.visit } : {}), L.info);
    L.busy = false;
    if (!r || !r.ok) {
      L.error = LessonKit.errorOf(r);
      L.why = LessonKit.whyOf(r);
      return false;
    }
    L.error = "";
    L.reply = r;
    L.moves = moves;
    L.visit = r.view.visit;
    if (r.done && r.result.grade === "good" && L.answered) store(KEY_DONE, "1");
    return true;
  }

  /* The battle screen's own pieces read the fleet and the names from the two globals the Captain's screen uses. */
  function feed(v) {
    const live = (L.info && L.info.data) || {};
    S = { me: { ships: v.ships, cargo: v.cargo } };
    D = { ships: Object.assign({}, live.ships, v.specs), cannon_slots: v.cannon_slots,
      goods: Object.fromEntries(Object.entries(v.goods).map(([k, name]) => [k, { name: ((live.goods || {})[k] || {}).name || name }])) };
  }

  const lastFrame = v => v.frames[v.frames.length - 1] || { moment: "sighting" };

  /* ------------------------------------------------------------ the pieces -- */
  function tutorHtml(step, mood, line, inner) {
    return Tutor.panel("bosun", step, mood, `<h2>${T("title")}</h2>${inner}${line ? `<p class="tu-say">${line}</p>` : ""}`);
  }

  function stepHtml(v) {
    const goal = `<p class="ls-goal">${T("goal")}</p>`;
    if (!L.answered) {
      const choices = [["any", T("ask_any")], ["lost", T("ask_lost")], ["first", T("ask_first")]];
      return tutorHtml("sea:ask", ["portrait", "speaking", "idle"], T("say.open"),
        `${goal}<p>${T("scene", { silver: shortMoney(v.silver) })}</p><h3 id="ls-ask">${T("ask")}</h3>
        <div class="ls-answers" role="group" aria-labelledby="ls-ask">${choices.map(([id, text]) => `<button type="button" id="ls-a-${id}" data-answer="${id}">${text}</button>`).join("")}</div>
        <p class="note bad" role="alert"${L.wrong ? "" : " hidden"}>${T("ask_wrong")}</p>`);
    }
    const f = lastFrame(v);
    const mood = ["enemy_hit", "victory", "got_away"].includes(f.moment) ? "happy"
      : ["we_are_hit", "ship_lost", "boarding", "defeat"].includes(f.moment) ? "angry" : "speaking";
    const spoken = v.frames.map(x => x.say).filter(Boolean).pop();
    return tutorHtml("sea:" + (L.moves.length ? mood : "weigh"), [mood, "portrait", "idle"], spoken ? esc(spoken) : T("say.open"),
      `${goal}<p class="note" role="status">${L.moves.length ? T("playing") : T("ask_right")}</p>`);
  }

  /* The moment's own battle picture, kept while the page is redrawn for the same round. */
  function sceneHtml(v) {
    const key = v.visit + ":" + L.moves.length;
    if (!L.scene || L.scene.key !== key) L.scene = { key, item: Battle.parts.picture(lastFrame(v).moment, v.enemy.kind) };
    return L.scene.item ? Media.faceMarkup(L.scene.item, "ls-sea-art") : "";
  }

  function windowHtml(v) {
    const b = v.battle;
    const left = b ? b.left : L.reply.result.n - L.reply.result.sunk;
    const round = b && b.stage === "fight" && b.round ? " · " + te(b.rounds ? "battle.round" : "battle.round_only", { n: b.round, rounds: b.rounds }) : "";
    return `<section class="ls-sea-window">${sceneHtml(v)}
      <div class="sf-enemy"><div class="sf-enemy-health" role="progressbar" aria-valuemin="0" aria-valuemax="100"><span></span></div><div class="sf-junks"></div>
        <p>${esc(v.enemy.label)} · ${te("battle.enemy", { left, n: v.enemy.n })}${round}</p></div>
      <div class="ls-sea-caps" aria-live="polite">${v.frames.map(f => `<p>${esc(f.cap)}</p>`).join("")}
        ${b && b.tell ? `<p class="ls-sea-tell">${esc(b.tell)}</p>` : ""}</div></section>`;
  }

  function deskHtml(v) {
    const b = v.battle;
    // No round clock here, so no standing orders to hand the fight to: the game's "skip" link is left out.
    const acts = b ? Battle.parts.acts(Object.assign({}, b, { auto: !L.answered }), shortMoney).replace(/<p class="sf-skip">[\s\S]*?<\/p>/, "")
      : `<button type="button" class="primary ls-set-sail" id="ls-reckon">${T("reckon")}</button>`;
    return `<div class="ls-sea sf-scope">${windowHtml(v)}
      <div class="ls-sea-foot"><div class="sf-fleet">${Battle.parts.fleet()}</div><div class="sf-acts${b ? "" : " over"}">${acts}</div></div>
      ${L.answered ? "" : `<p class="cx-warn ls-locked">${T("locked")}</p>`}
      <div class="ls-row"><button type="button" class="slim" id="ls-reset">${T3("reset")}</button><span></span><span></span></div></div>`;
  }

  /* Every opening, over many fights; the one taken is marked. */
  function tableHtml(r) {
    const rows = L.reply.table.map(x => `<tr${x.plan === r.opening ? ' class="yours"' : ""}><th>${T("plan_" + x.plan)}</th>
      <td>${signed(x.average)}</td><td>${signed(x.bad)}</td><td>${percent(x.lost)}</td></tr>`).join("");
    return `<section class="ls-buttons ls-months ls-plans"><h3>${T("table", { trials: L.reply.trials })}</h3><table>
      <thead><tr><th>${T("col_plan")}</th><th>${T("col_avg")}</th><th>${T("col_bad")}</th><th>${T("col_lost")}</th></tr></thead><tbody>${rows}</tbody></table></section>`;
  }

  function resultHtml() {
    const r = L.reply.result, good = r.grade === "good";
    const line = { good: "good", risky: "risky", disaster: "bad" }[r.grade];
    const mood = { good: ["happy", "portrait"], risky: ["speaking", "idle"], disaster: ["angry", "speaking"] }[r.grade];
    const complete = good && L.answered;
    const row = plan => L.reply.table.find(x => x.plan === plan);
    const mine = row(r.opening), best = row(r.best);
    const well = good ? T("well_good") : r.afloat === r.ships ? T("well_afloat") : T("well_none");
    const badly = good ? T3("badly_good") : T("badly_less", { plan: T("plan_" + r.best), amount: shortMoney(best.average - mine.average) })
      + (mine.lost > best.lost ? " " + T("badly_ships", { pct: percent(mine.lost) }) : "");
    const figure = (cls, name, value) => `<div class="${cls}"><small>${name}</small><strong>${value}</strong></div>`;
    return `<div class="ls-result ${r.grade}">${tutorHtml("sea:result:" + r.grade, mood, T("say." + line), "")}
      <div class="ls-result-report">${LessonKit.verdict({ title: te("battle.res." + r.outcome), grade: r.grade, complete, learned: T("learned") })}
      <div class="ls-result-stats">${figure(r.net < 0 ? "negative" : "positive", T("net"), signed(r.net))}
        ${figure(r.afloat < r.ships ? "negative" : "positive", T("afloat"), r.afloat + " / " + r.ships)}
        ${figure("ls-sold", T("sunk"), r.sunk + " / " + r.n)}</div>
      ${tableHtml(r)}
      <div class="ls-result-feedback"><section class="well"><h3>${T3("well")}</h3><p>${well}</p></section>
      <section class="badly"><h3>${T3("badly")}</h3><p>${badly}</p></section></div>
      <section class="ls-result-takeaway"><h3>${T3("better")}</h3><p>${T("better_text", { plan: T("plan_" + r.best) })}</p>
      ${complete ? "" : `<p>${T3("not_complete")}</p>`}<p class="ls-real-game">${T("live")}</p></section>
      <footer class="ls-result-actions"><button type="button" id="ls-reset">${T3("reset")}</button>
      <button type="button" id="ls-next"${complete ? "" : " disabled"}>${tickIcon()} ${esc(L.presentation.labels.next_chapter)}</button></footer></div></div>`;
  }

  /* ------------------------------------------------------------- the page -- */
  /* Draw into the book's right page. focus names the control to move to; else the one in use keeps it. */
  function render(focus) {
    if (!L.host || !L.host.isConnected) return;
    const v = view();
    const had = focus || (L.host.contains(document.activeElement) && (document.activeElement.id || document.activeElement.dataset.sf));
    const scroller = L.host.closest(".mn-page");
    const at = scroller ? scroller.scrollTop : 0;
    let body = "";
    if (L.error) {
      body = LessonKit.trouble("bosun", L.error, L.why);
    } else if (v) {
      feed(v);
      body = L.reckoned ? resultHtml() : stepHtml(v) + `<div class="ls-lower">${deskHtml(v)}</div>`;
    }
    // A fight under way shortens her panel, as a voyage does, so the round can be seen.
    LessonKit.draw(L.host, `<div class="ls${L.moves.length && !L.reckoned ? " ls-fighting" : ""}">${L.newMonth ? `<p class="note" role="status">${T3("new_month")} <a href="/">${T3("to_game")}</a></p>` : ""}${body}</div>`,
      false);
    const bar = L.host.querySelector(".ls-sea-window");
    if (bar && v) Battle.parts.junks(v.enemy.n, v.battle ? v.battle.left : L.reply.result.n - L.reply.result.sunk,
      v.battle ? v.battle.enemy_ships : null, bar);
    if (scroller) scroller.scrollTop = L.reckoned ? 0 : at;
    const el = had && (find(had) || L.host.querySelector(`[data-sf="${had}"]`));
    if (el && !el.disabled) el.focus({ preventScroll: focus !== "ls-grade" });
  }

  async function reset() {
    L.visit = 0;                                   // a new attempt: another sighting
    L.reckoned = false;
    await ask([]);
    render();
  }

  async function click(e) {
    const b = e.target.closest("button");
    if (!b || b.disabled || L.busy) return;
    if (b.dataset.answer) {
      L.answered = b.dataset.answer === "first";
      L.wrong = !L.answered;
      return render(L.answered ? "fight" : b.id);
    }
    if (b.id === "ls-reset") return L.presentation ? reset() : SeaLesson.mount(L.host, L.info);
    if (b.id === "ls-next") return L.host.dispatchEvent(new CustomEvent("lesson-next", { bubbles: true }));
    if (b.id === "ls-reckon") {
      L.reckoned = true;
      return render("ls-grade");
    }
    if (CHOICES.includes(b.dataset.sf)) {
      await ask(L.moves.concat([{ do: "sea", choice: b.dataset.sf }]));
      return render(L.reply && L.reply.done ? "ls-reckon" : b.dataset.sf);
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
        catch (error) { console.error("Manual lesson presentation could not load", error); L.error = L.why = "unavailable"; render(); return; }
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
