/* Crimson Ledger Admin: Needs Attention.
   One row for each kind of thing waiting on you, with a link to the page that fixes it. Some rows also have a
   button that does the fixing; each one says what it will queue or spend and asks first.
   Most rows come from GET /api/admin/attention (attention.py). Art gaps are counted here with the Media Library's
   own recipe plan, so this page and Recipes always agree. */
(function () {
  "use strict";

  // busy: the one fix that is running, {row, what, text}. note: how the last one went.
  const st = { rows: null, gaps: [], twins: null, fresh: null, errors: [], loading: null, again: false, at: 0, busy: null, stop: false, note: null };
  const e = s => esc(s);
  const onGaps = () => section === "coverage" && SeaTraderCoverage.tab() === "art";
  const here = () => section === "attention" || onGaps();       // the art gap rows and their buttons are shown there
  const GROUPS = ["Pictures", "Art gaps", "Render queue", "Voices", "Dialogue", "Rules"];
  const all = () => (st.rows || []).concat(st.gaps);
  const plural = (n, one, many) => n === 1 ? one : (many || one + "s");
  // information is not waiting on you, and the art gaps count once: they are one row here, listed on Content Coverage
  const count = () => st.rows ? st.rows.filter(r => !r.info).length + (st.gaps.length ? 1 : 0) : 0;

  // A check asked for while one is running runs after it: the running one may predate a fix.
  async function load() {
    if (st.loading) { st.again = true; return st.loading; }
    st.loading = (async () => {
      const errors = [];
      const res = await api("attention");
      if (res.ok) { st.rows = res.rows; errors.push(...res.errors); }
      else errors.push(res.error || "Could not check what needs attention. If the game server has not been restarted since this page was added, restart it.");
      draw();
      try {
        const gaps = await SeaTraderMedia.gaps();
        st.gaps = gaps.filter(g => g.short + g.held > 0).map(g => ({ id: "gap_" + g.id, group: "Art gaps", title: g.name, count: g.short + g.held,
          detail: `${g.short + g.held} ${plural(g.short + g.held, "picture")} short of this recipe's target, across ${g.targets.length} ${g.targets.length === 1 ? "subject" : "subjects or roles"}. Pictures already queued are counted.` +
            (g.held ? ` ${g.held} clean ${plural(g.held, "one is", "ones are")} held back: the prompt still reads as NSFW.` : ""),
          section: "media", link: "Open the recipe", show: { recipe: g.id }, recipe: g.short ? g.id : "", short: g.short, samples: g.targets.slice(0, 4).map(label => ({ label })) }));
        st.twins = SeaTraderMedia.twins();
        const busy = all().find(r => r.slots);
        st.fresh = busy ? SeaTraderMedia.fresh(busy.slots) : null;
      } catch (err) {
        st.twins = st.fresh = null;
        console.error("Needs Attention: art gaps", err);
        errors.push("Art gaps could not be counted: " + err.message);
      }
      st.errors = errors;
      st.at = Date.now();
    })().finally(() => {
      st.loading = null;
      if (st.again) { st.again = false; load(); }
      draw();
    });
    return st.loading;
  }

  /* ------------------------------------------------------------ fixes -- */
  // The buttons a row offers: [what, label].
  function fixes(r) {
    const out = [];
    if (r.redo) out.push(["redo", `Redo ${r.redo}`]);
    if (r.dead) out.push(["dismiss", `Dismiss ${r.dead}`]);
    if (r.id === "family" && st.twins && st.twins.ready.length) out.push(["twins", `Make ${st.twins.ready.length} clean ${plural(st.twins.ready.length, "twin")}`]);
    if (r.slots && st.fresh && st.fresh.ready.length) out.push(["fresh", `Paint ${freshCount()} more`]);
    if (r.recipe) out.push(["fill", `Queue ${r.short} ${plural(r.short, "picture")}`]);
    if (r.keys) out.push(["record", `Record ${r.keys.length} ${plural(r.keys.length, "clip")}`]);
    return out;
  }
  const freshCount = () => st.fresh.ready.reduce((n, f) => n + f.pictures, 0);
  function rowNote(r) {
    if (r.slots) return st.fresh && st.fresh.byHand ? `${st.fresh.byHand} need a prompt reworded by hand.` : "";
    const t = r.id === "family" && st.twins;
    if (!t) return "";
    return [t.waiting ? `${t.waiting} already queued.` : "", t.byHand ? `${t.byHand} need rewording by hand in Coverage & gaps.` : ""].filter(Boolean).join(" ");
  }
  async function queue(action) {
    const res = await api("media/queue", { action });
    if (!res.ok) throw new Error(res.error || "The game server refused.");
    return res.msg;
  }
  function queued(res) {
    if (res.failed) throw new Error(`Queued ${res.made}; ${res.failed} were refused (${res.last}).`);
    return `Queued ${res.made} ${plural(res.made, "picture")}. They file themselves as they finish.`;
  }
  // Each take is paid for, so this stops at the Stop button, or after three refusals in a row.
  async function record(r, progress) {
    let made = 0, failed = 0, run = 0, last = "";
    for (const key of r.keys) {
      if (st.stop || run >= 3) break;
      progress(`Recording ${made + failed + 1} of ${r.keys.length}…`);
      const res = await api("voice/clips/record", { key });
      if (res.ok) { made++; run = 0; } else { failed++; run++; last = res.error || "no reason given"; }
    }
    const left = r.keys.length - made - failed;
    const text = `Recorded ${made} ${plural(made, "clip")}.` + (failed ? ` ${failed} failed (${last}).` : "") + (left ? ` ${left} not tried.` : "");
    if (failed) throw new Error(text);
    return text;
  }
  const FIX = {
    fresh: { ask: () => `Queue ${freshCount()} pictures on the farm, two each for:\n\n${st.fresh.ready.map(f => f.label).join("\n")}`,
      run: async (r, progress) => queued(await SeaTraderMedia.paintFresh(r.slots, progress)) },
    redo: { ask: r => `Queue ${r.redo} failed ${plural(r.redo, "job")} again on the farm?`, run: () => queue("redo_failed") },
    dismiss: { ask: r => `Dismiss ${r.dead} failed ${plural(r.dead, "job")} that cannot be redone? They leave this list. No file is deleted.`, run: () => queue("dismiss_failed") },
    twins: { ask: () => `Queue one clean picture each for:\n\n${st.twins.ready.map(t => t.label).join(", ")}\n\nThey are filed as family-friendly as soon as they are painted, so look them over under review.`,
      run: async (r, progress) => queued(await SeaTraderMedia.queueTwins(progress)) },
    fill: { ask: r => `${r.title}\n\nQueue ${r.short} ${plural(r.short, "picture")} on the farm?`,
      run: async (r, progress) => queued(await SeaTraderMedia.fill(r.recipe, progress)) },
    record: { ask: r => `Record ${r.keys.length} ${plural(r.keys.length, "line")}? ${r.chars.toLocaleString("en-US")} characters go to Inworld` +
      (r.cost ? `, about $${r.cost.toFixed(2)}.` : ". No price is set on the Clips page, so the cost is not estimated.") +
      "\n\nThis is paid for. Keep this page open until it finishes.", run: record },
  };
  async function fix(r, what) {
    if (st.busy || st.loading) return;
    if (["record", "twins", "fresh"].includes(what) && isDirty()) return toast("Save or discard your changes first, so this uses what is saved.", true);
    if (!window.confirm(FIX[what].ask(r))) return;
    st.busy = { row: r.id, what, text: "Working…" }; st.stop = false; st.note = null; draw();
    try {
      st.note = { text: await FIX[what].run(r, text => { st.busy.text = text; draw(); }) };
    } catch (err) {
      console.error("Needs Attention: " + what, err);
      st.note = { text: err.message, bad: true };
    }
    st.busy = null;
    toast(st.note.text, st.note.bad);
    load(); draw();
  }

  function sample(row, s, n) {
    // nocount: looking here must not add to the picture counts.
    if (s.img) return `<button type="button" class="na-pic" data-na-go="${e(row.id)}" data-na-item="${e(s.item)}" title="${e(s.label)}"><img src="${e(s.img)}?nocount=1" alt="${e(s.label)}" loading="lazy"></button>`;
    return `<span class="na-line" data-n="${n}">${e(s.label)}</span>`;
  }
  function rowHtml(r) {
    const pics = r.samples.filter(s => s.img), words = r.samples.filter(s => !s.img);
    const more = r.count - r.samples.length;
    const mine = st.busy && st.busy.row === r.id, off = st.busy || st.loading ? " disabled" : "";
    const note = rowNote(r);
    return `<article class="na-row">
      <b class="na-count">${r.count.toLocaleString("en-US")}</b>
      <div class="na-body"><h3>${e(r.title)}</h3><p class="muted">${e(r.detail)}${note ? " " + e(note) : ""}</p>
        ${pics.length ? `<div class="na-pics">${pics.map((s, n) => sample(r, s, n)).join("")}</div>` : ""}
        ${words.length ? `<div class="na-lines">${words.map((s, n) => sample(r, s, n)).join("")}${more > 0 && !pics.length ? `<span class="na-line muted">and more</span>` : ""}</div>` : ""}</div>
      <div class="na-actions">${mine
        ? `<span role="status">${e(st.busy.text)}</span>${st.busy.what === "record" ? `<button type="button" data-na-stop="1"${st.stop ? " disabled" : ""}>${st.stop ? "Stopping…" : "Stop"}</button>` : ""}`
        : fixes(r).map(([what, label]) => `<button type="button" class="${what === "dismiss" ? "" : "primary"}" data-na-fix="${e(r.id)}|${what}"${off}>${e(label)}</button>`).join("")}
        <button type="button" data-na-go="${e(r.id)}">${e(r.link)}</button></div></article>`;
  }

  function render() {
    const busy = !!st.loading;
    const top = head("Needs Attention", "Everything waiting on you, in one place. Each row takes you to the page that fixes it.",
      `<button type="button" data-na-refresh="1"${busy ? " disabled" : ""}>${busy ? "Checking…" : "Check again"}</button>`, "game");
    const errs = st.errors.length ? `<section class="card errors"><h2>Not everything was checked</h2><ul>${st.errors.map(x => `<li>${e(x)}</li>`).join("")}</ul></section>` : "";
    if (!st.rows) return top + errs + (busy ? `<p class="muted">Checking…</p>` : "");
    const groups = GROUPS.map(g => {
      if (g === "Art gaps") return gapSummary();
      const mine = all().filter(r => r.group === g);
      return mine.length ? `<section class="card na-group"><h2>${e(g)}</h2>${mine.map(rowHtml).join("")}</section>` : "";
    }).join("");
    const clear = !count() && !busy && !st.errors.length ? `<section class="card"><h2>All clear</h2><p class="muted">Nothing is waiting on you.</p></section>` : "";
    const note = st.note ? `<p class="na-note${st.note.bad ? " bad" : ""}">${e(st.note.text)}</p>` : "";
    return top + errs + `<div class="deck-folios">${note}${groups}${clear}${busy ? `<p class="muted">Still checking…</p>` : ""}</div>`;
  }

  function gapSummary() {
    if (!st.gaps.length) return "";
    const pictures = st.gaps.reduce((n, r) => n + r.count, 0);
    return `<section class="card na-group"><h2>Art gaps</h2><article class="na-row"><b class="na-count">${pictures.toLocaleString("en-US")}</b>
      <div class="na-body"><h3>${plural(pictures, "Picture")} short of a recipe's target</h3><p class="muted">Across ${st.gaps.length} ${plural(st.gaps.length, "recipe")}. Each is listed, with its queue button, on Content Coverage.</p></div>
      <div class="na-actions"><a class="btn brass" href="#coverage/art" data-vtab="coverage/art">Open art gaps</a></div></article></section>`;
  }

  // The art gap rows, for the Content Coverage page's "Art gaps" tab.
  function gapsHtml() {
    const busy = !!st.loading;
    const errs = st.errors.length ? `<section class="card errors"><h2>Not everything was checked</h2><ul>${st.errors.map(x => `<li>${e(x)}</li>`).join("")}</ul></section>` : "";
    const note = st.note ? `<p class="na-note${st.note.bad ? " bad" : ""}">${e(st.note.text)}</p>` : "";
    if (!st.rows) return errs + `<p class="muted">${busy ? "Counting the gaps…" : "Not counted yet."}</p>`;
    return errs + note + (st.gaps.length ? `<section class="card na-group"><h2>Short of a recipe's target</h2>${st.gaps.map(rowHtml).join("")}</section>`
      : `<section class="card"><h2>No art gaps</h2><p class="muted">Every recipe has the pictures it asks for.</p></section>`) +
      (busy ? `<p class="muted">Still counting…</p>` : "");
  }

  function draw() {
    drawNav();
    if (onGaps()) document.getElementById("main").innerHTML = SeaTraderCoverage.render();
    else if (here()) document.getElementById("main").innerHTML = render();
  }

  function open(row, item) {
    const show = item ? { item } : row.show;
    if (row.section === "media") SeaTraderMedia.show(show);
    if (row.section === "clips") SeaTraderClips.show(show);
    if (row.section === "dreport") SeaTraderDialogue.show(show);
    go(row.section);
  }

  document.addEventListener("click", ev => {
    if (!here()) return;
    if (ev.target.closest("[data-na-refresh]")) { st.note = null; load(); return draw(); }
    if (ev.target.closest("[data-na-stop]")) { st.stop = true; return draw(); }
    const f = ev.target.closest("[data-na-fix]");
    if (f) {
      const [id, what] = f.dataset.naFix.split("|"), r = all().find(x => x.id === id);
      return r && fix(r, what);
    }
    const el = ev.target.closest("[data-na-go]");
    if (!el) return;
    const row = all().find(r => r.id === el.dataset.naGo);
    if (row) open(row, el.dataset.naItem);
  });

  window.SeaTraderAttention = {
    render, count, load, gapsHtml,
    // Opening the page checks again unless it has only just done so.
    enter() { if (!st.loading && Date.now() - st.at > 5000) { load(); draw(); } },
  };
})();
