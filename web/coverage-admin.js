/* Crimson Ledger Admin: Identity > Content Coverage (28 Nov 2026).
   One matrix of every port, persona and event against what each needs, as counted gaps: no thumbnails.
   Data: GET /api/admin/coverage (coverage.py). Click a cell and the matrix gives way to that cell's gaps in
   words, each with the page that fixes it. A gap can be waived with a note, and an event's phone screen signed
   off as checked (POST /api/admin/coverage/waive, unwaive, phone, unphone). */
(function () {
  "use strict";

  // open: the cell being read, {group, subject, col}. waiving: the gap (its role) whose note is being written.
  const st = { data: null, err: "", loading: false, at: 0, all: false, open: null, waiving: "", busy: false, note: "" };
  const e = s => esc(s);
  const here = () => section === "coverage" && tab() === "matrix";
  const tab = () => subtab === "art" ? "art" : "matrix";
  const folders = () => [["coverage", "matrix", "What is missing"], ["coverage/art", "art", "Art gaps"]].map(([to, id, label]) =>
    `<a href="#${to}" data-vtab="${to}" class="ftab${tab() === id ? " on" : ""}">${label}</a>`).join("");
  const WORD = { critical: "Critical", optional: "Optional", ok: "Covered", na: "Not needed" };
  const ART = ["required", "clean", "adult"];
  const FIX = { voice: ["voices", "Open the Voice Library"], clips: ["clips", "Open Clips"], wording: ["banks", "Open Dialogue Banks"] };

  async function load() {
    if (st.loading) return;
    st.loading = true; st.err = "";
    draw();
    const res = await api("coverage");
    st.loading = false; st.at = Date.now();
    if (res.ok) st.data = res;
    else st.err = res.error || "Could not run the audit. If the game server has not been restarted since this page was added, restart it.";
    draw();
  }

  const rowOf = o => st.data.groups.find(g => g.id === o.group)?.rows.find(r => r.subject === o.subject);
  const worst = row => ["critical", "optional"].find(l => Object.values(row.cells).some(c => c.level === l)) || "ok";

  function cellHtml(group, row, col, label) {
    const c = row.cells[col];
    const n = c.gaps.length;
    if (c.level === "na") return `<td class="cc-cell na" data-label="${e(label)}"><span aria-label="${e(label)}: not needed">–</span></td>`;
    // A covered cell still opens when there is something in it to take back: a waiver, or a phone sign-off.
    const kept = (c.waived || []).length;
    if (c.level === "ok" && (kept || c.signed)) return `<td class="cc-cell ok" data-label="${e(label)}"><button type="button" class="cc-kept"
      data-cc-open="${e(group.id)}|${e(row.subject)}|${e(col)}" aria-label="${e(row.label)}, ${e(label)}: covered, ${kept ? kept + " waived" : "signed off"}">✓</button></td>`;
    if (c.level === "ok") return `<td class="cc-cell ok" data-label="${e(label)}"><span aria-label="${e(label)}: covered">✓</span></td>`;
    return `<td class="cc-cell ${c.level}" data-label="${e(label)}"><button type="button" data-cc-open="${e(group.id)}|${e(row.subject)}|${e(col)}"
      aria-label="${e(row.label)}, ${e(label)}: ${n} ${n === 1 ? "gap" : "gaps"}, ${c.level}">${n}</button></td>`;
  }

  function matrix() {
    const cols = st.data.columns;
    const groups = st.data.groups.map(g => {
      const rows = g.rows.filter(r => st.all ? worst(r) !== "ok" : worst(r) === "critical");
      if (!rows.length) return "";
      return `<section class="card cc-group"><h2>${e(g.label)} <small>${rows.length} of ${g.rows.length}</small></h2>
        <div class="cc-scroll"><table class="cc-table"><thead><tr><th scope="col"></th>${cols.map(([, label]) => `<th scope="col">${e(label)}</th>`).join("")}</tr></thead>
        <tbody>${rows.map(r => `<tr><th scope="row">${e(r.label)}</th>${cols.map(([col, label]) => cellHtml(g, r, col, label)).join("")}</tr>`).join("")}</tbody></table></div></section>`;
    }).join("");
    return groups || `<section class="card"><h2>${st.all ? "Nothing is missing" : "No critical gaps"}</h2>
      <p class="muted">${st.all ? "Every port, persona and event has everything it needs." : "Nothing would leave a player looking at an empty space or hearing silence."}</p></section>`;
  }

  function detail() {
    const o = st.open, row = rowOf(o);
    const label = (st.data.columns.find(([c]) => c === o.col) || [])[1] || o.col;
    const cell = row && row.cells[o.col];
    if (!cell) { st.open = null; return matrix(); }
    const art = ART.includes(o.col);
    const phone = o.col === "phone";
    const day = t => new Date(t * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
    const gaps = cell.gaps.map(g => `<li class="cc-gap ${g.level}"><span class="cc-tag">${WORD[g.level]}</span><p>${e(g.text)}</p>
      <div class="cc-acts">${art ? `<button type="button" data-cc-media="${e(row.kind)}|${e(row.subject)}|${e(g.role)}">Show in Media Library</button>` : ""}
        ${phone ? `<button type="button" class="primary" data-cc-phone="1"${st.busy ? " disabled" : ""}>I have checked it on a phone</button>`
                : `<button type="button" data-cc-waive="${e(g.role)}">Waive…</button>`}</div>
      ${st.waiving === g.role ? `<form class="cc-waive" data-cc-form="${e(g.role)}"><label for="cc-note">Why is this gap acceptable?</label>
        <input id="cc-note" name="note" maxlength="300" autocomplete="off" required>
        <button type="submit" class="primary"${st.busy ? " disabled" : ""}>Waive this gap</button>
        <button type="button" data-cc-waive="">Cancel</button></form>` : ""}</li>`).join("");
    const waived = (cell.waived || []).map(g => `<li class="cc-gap waived"><span class="cc-tag">Waived</span>
      <p>${e(g.text)}<small>${e(g.note)}${g.at ? " · " + day(g.at) : ""}</small></p>
      <div class="cc-acts"><button type="button" data-cc-unwaive="${e(g.role)}"${st.busy ? " disabled" : ""}>Bring it back</button></div></li>`).join("");
    const signed = phone && cell.signed && !cell.gaps.length ? `<p class="muted">Checked on a phone on ${day(cell.at)}. It will ask again when its files change.</p>
      <button type="button" data-cc-unphone="1"${st.busy ? " disabled" : ""}>Take the sign-off back</button>` : "";
    const notes = (cell.notes || []).map(n => `<p class="muted">${e(n)}</p>`).join("");
    const fix = FIX[o.col] ? `<button type="button" class="primary" data-cc-go="${FIX[o.col][0]}">${FIX[o.col][1]}</button>` : "";
    return `<section class="card cc-detail"><button type="button" class="link" data-cc-back="1">← Back to the matrix</button>
      <h2>${e(row.label)}</h2><p class="cc-sub">${e(label)}</p>
      ${st.note ? `<p class="cc-err">${e(st.note)}</p>` : ""}
      <ul class="cc-gaps">${gaps}${waived}</ul>${signed}${notes}${fix}</section>`;
  }

  function render() {
    if (tab() === "art") return head("Content Coverage", "Pictures each recipe still asks for. Queueing paints them on the AI farm.",
      `<button type="button" data-na-refresh="1">Check again</button>`, { tabs: folders() }) + SeaTraderAttention.gapsHtml();
    const busy = st.loading;
    const top = head("Content Coverage", "Every port, persona and event against what it needs. Gaps are counted, not pictured.",
      `<button type="button" data-cc-refresh="1"${busy ? " disabled" : ""}>${busy ? "Checking…" : "Check again"}</button>`, { tabs: folders() });
    if (!st.data) return top + `<section class="card">${st.err ? `<p class="cc-err">${e(st.err)}</p>` : '<p class="muted">Running the audit…</p>'}</section>`;
    const t = st.data.totals;
    const stray = st.data.unclassified.length ? `<section class="card errors"><h2>Roles the audit does not know yet</h2>
      <p>${st.data.unclassified.map(([k, r]) => e(k + " / " + r)).join(", ")}. Add them to RULES in coverage.py.</p></section>` : "";
    const headline = `<section class="card cc-headline">
      <div class="cc-num critical"><b>${t.critical}</b><span>critical ${t.critical === 1 ? "gap" : "gaps"}</span></div>
      <div class="cc-num optional"><b>${t.optional}</b><span>optional ${t.optional === 1 ? "gap" : "gaps"}</span></div>
      <div class="cc-num ok"><b>${t.ok}</b><span>covered${t.waived ? ` · ${t.waived} waived` : ""}</span></div>
      <div class="cc-show" role="group" aria-label="Which rows to show">
        <button type="button" data-cc-all="0" class="${st.all ? "" : "on"}" aria-pressed="${!st.all}">Critical only</button>
        <button type="button" data-cc-all="1" class="${st.all ? "on" : ""}" aria-pressed="${st.all}">All gaps</button></div></section>`;
    return top + `<div class="deck-folios">${st.err ? `<p class="cc-err">${e(st.err)}</p>` : ""}${stray}${st.open ? detail() : headline + matrix()}</div>`;
  }

  function draw() {
    if (here()) document.getElementById("main").innerHTML = render();
  }

  // One of the four sign-off requests, then the audit again so the counts are the server's.
  async function sign(what, body) {
    if (st.busy) return;
    st.busy = true; st.note = "";
    draw();
    const res = await api("coverage/" + what, body);
    st.busy = false;
    if (!res.ok) { st.note = res.error || "That could not be saved."; return draw(); }
    st.waiving = "";
    return load();
  }
  const gapOf = role => { const r = rowOf(st.open); return { kind: r.kind, subject: r.subject, col: st.open.col, role }; };

  document.addEventListener("submit", ev => {
    const f = here() && ev.target.closest("[data-cc-form]");
    if (!f) return;
    ev.preventDefault();
    sign("waive", Object.assign(gapOf(f.dataset.ccForm), { note: f.elements.note.value }));
  });

  document.addEventListener("click", ev => {
    if (!here()) return;
    const hit = name => ev.target.closest(`[data-cc-${name}]`);
    let b;
    if (hit("refresh")) return load();
    if ((b = hit("all"))) { st.all = b.dataset.ccAll === "1"; return draw(); }
    if (hit("back")) { st.open = null; st.waiving = ""; st.note = ""; return draw(); }
    if ((b = hit("waive"))) {
      st.waiving = b.dataset.ccWaive; st.note = "";
      draw();
      return document.getElementById("cc-note")?.focus();
    }
    if ((b = hit("unwaive"))) return sign("unwaive", gapOf(b.dataset.ccUnwaive));
    if (hit("phone")) return sign("phone", { subject: st.open.subject });
    if (hit("unphone")) return sign("unphone", { subject: st.open.subject });
    if ((b = hit("open"))) {
      const [group, subject, col] = b.dataset.ccOpen.split("|");
      st.open = { group, subject, col }; st.waiving = ""; st.note = "";
      draw();
      return window.scrollTo(0, 0);
    }
    if ((b = hit("go"))) return go(b.dataset.ccGo);
    if ((b = hit("media"))) {
      const [kind, subject, role] = b.dataset.ccMedia.split("|");
      SeaTraderMedia.show({});
      Object.assign(SeaTraderMedia._state, { kind, subject, role });
      return go("media");
    }
  });

  window.SeaTraderCoverage = {
    render, tab,
    // admin.js calls enter() on every draw of this section: the audit runs on arriving, then only when asked.
    enter() { if (tab() === "art") SeaTraderAttention.enter(); else if (!st.data && !st.loading && !st.err) load(); },
  };
})();
