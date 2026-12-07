/* SeaTrader Admin: Video Test Bench (videobench.py).
   Pick a library picture and a movement, then try it through three video workflows, one render at a time,
   and compare the clips. Nothing here starts a render unless a Run button is pressed. */
(function () {
  "use strict";

  const e = s => esc(s);
  const DEFECTS = [["face", "Face"], ["hands", "Hands"], ["body", "Body shape"], ["motion", "Smooth motion"], ["seam", "Loop seam"], ["prompt", "Matches prompt"]];
  const PANELS = [["a", "A"], ["b", "B"], ["c", "C"]];
  const LEGACY = { wan: "a", ltx: "b", h3: "c" };
  const mkFlow = () => ({ wf: "h3", method: "", model: "", lora: "", lora_low: "", lora2: "", strength: "1", strength2: "0.8", extra: "", seconds: "15", steps: "", short: "", turbo: true });
  const rnd = () => String(Math.floor(Math.random() * 90000000) + 10000000);
  const ls = (k, d) => { try { return localStorage.getItem("vb." + k) || d; } catch (_) { return d; } };
  const lsSet = (k, v) => { try { localStorage.setItem("vb." + k, v); } catch (_) { /* private mode */ } };

  const B = {
    data: null, lib: [], libErr: "", kind: "persona", q: "", subjects: {}, f: { subject: "", role: "", tag: "", nsfw: "", shape: "", sort: "new" }, pages: 1, pic: "", pickOpen: false,
    tab: "safe", motionKey: "idle", prompt: "", negative: "", twin: false, pair: false,
    seed: rnd(), lock: true, quality: ls("quality", "draft"), blur: ls("blur", "0") === "1", shown: new Set(),
    flows: { a: mkFlow(), b: mkFlow(), c: mkFlow() },
    cmp: [], cmpOn: false, setId: "", poll: null, busy: false, msg: "", castBusy: false,
  };

  const motions = () => (window.SeaTraderMedia && window.SeaTraderMedia.motions) || {};
  const motion = key => motions()[key];
  const pic = () => B.lib.find(i => i.id === B.pic);
  const runs = () => (B.data && B.data.runs) || [];
  const fmtT = s => !s ? "" : s >= 60 ? Math.floor(s / 60) + " min " + String(s % 60).padStart(2, "0") + " s" : s + " s";
  const estimate = (wf, method, q) => (B.data && B.data.estimates[wf + "|" + method + "|" + q]) || 0;
  const defectCount = r => Object.values(r.defects || {}).filter(v => v === "bad" || v === "jitter").length;
  const active = () => runs().some(r => r.status === "queued" || r.status === "running") || !!(B.data && B.data.polish_busy);
  const slotsFull = () => !!(B.data && B.data.queue.run && B.data.queue.next);

  function basePrompt() {
    if (B.prompt) return B.prompt;
    const m = motion(B.motionKey);
    return m ? m[1] : "";
  }
  function setMotion(key, twin) {
    const m = motion(key);
    if (!m) return;
    B.motionKey = key;
    B.prompt = twin && m[3] ? m[3] : m[1];
  }

  function fixModels() {
    const cat = B.data && B.data.catalogue;
    if (!cat) return false;
    let changed = false;
    PANELS.forEach(([id]) => {
      const f = B.flows[id];
      if (!cat[f.wf]) { f.wf = "h3"; changed = true; }
      const c = cat[f.wf];
      if (!c.models.some(m => m.id === f.model)) { f.model = (c.models[0] || {}).id || ""; changed = true; }
      if (!c.methods.some(m => m.id === f.method)) { f.method = (c.methods[0] || {}).id || ""; changed = true; }
      if (f.wf === "h3") {
        const ok = new Set(cat.loras_h3 || []);
        if (f.lora && !ok.has(f.lora)) { f.lora = ""; changed = true; }
        if (f.lora2 && !ok.has(f.lora2)) { f.lora2 = ""; changed = true; }
      }
    });
    return changed;
  }
  const readySig = d => d && d.catalogue ? JSON.stringify(["wan", "ltx", "h3", "ltx2"].map(wf => [d.catalogue[wf].ready, d.catalogue[wf].models.map(m => m.id)]).concat([[(d.catalogue.loras || []).length, (d.catalogue.loras_h3 || []).length]])) : "";

  /* ---------- loading ---------- */
  async function load() {
    const [st, lib] = await Promise.all([api("bench/state"), B.lib.length ? null : api("media/library")]);
    if (lib) {
      if (lib.ok) { B.lib = (lib.items || []).filter(i => i.type === "image"); B.subjects = lib.subjects || {}; }
      else B.libErr = lib.error || "The Media Library did not load.";
    }
    if (!st.ok) { B.msg = st.error || "The bench did not load."; paint(); return; }
    B.data = st;
    B.msg = "";
    if (!B.negative) B.negative = st.negative || "";
    if (!B.prompt) { const m = motion(B.motionKey); if (m) B.prompt = m[1]; }
    fixModels();
    paint();
    schedule();
  }
  function schedule() {
    clearTimeout(B.poll);
    B.poll = setTimeout(async () => {
      if (!document.getElementById("vb")) return;
      const st = await api("bench/state");
      if (st.ok) { const before = readySig(B.data); B.data = st; if (fixModels() || readySig(st) !== before) paint(); else paintLive(); }
      schedule();
    }, active() ? 3000 : 20000);
  }

  /* ---------- pieces ---------- */
  const sel = (attr, cur, opts, blank) => `<select ${attr}>${blank !== undefined ? `<option value="">${e(blank)}</option>` : ""}${opts.map(([v, l]) =>
    `<option value="${e(v)}"${v === cur ? " selected" : ""}>${e(l)}</option>`).join("")}</select>`;

  function topHtml() {
    const d = B.data, q = d && d.queue, cur = q && runs().find(r => r.id === q.run), nxt = q && runs().find(r => r.id === q.next);
    const label = r => `${e(((d.catalogue || {})[r.workflow] || {}).label || r.workflow)} · ${e(r.method)} · ${e(r.quality)}`;
    return `<div class="vb-queue"><b>ONE AT A TIME</b>
      <span>${cur ? `Rendering now: <strong>${label(cur)}</strong> <span class="muted">${e(cur.progress || "starting")}</span>` : "Nothing is rendering."}
      ${nxt ? ` · Waiting: <strong>${label(nxt)}</strong>` : ""}${d && d.polish_busy ? ` · <span class="muted">polishing a clip</span>` : ""}</span>
      ${cur || nxt ? `<button data-a="stop">${nxt ? "Remove waiting render" : "Stop render"}</button>` : ""}</div>
      ${defaultHtml(d)}
      ${d && d.farm_error ? `<p class="vb-bad">The image farm did not answer: ${e(d.farm_error)}</p>` : ""}${B.msg ? `<p class="vb-bad">${e(B.msg)}</p>` : ""}`;
  }

  function defaultHtml(d) {
    const g = d && d.game_default;
    if (!g) return `<p class="vb-default muted"><b>GAME CLIPS:</b> made with the game's own Wan chain (slow). Press <em>Use as game default</em> on a good H3 clip to switch.</p>`;
    const loras = (g.loras || []).map(l => `${e(l[0].replace(/\.safetensors$/, ""))} ${e(l[1])}`).join(" + ") || "no LoRA";
    return `<p class="vb-default"><b>GAME CLIPS:</b> made with MiniMax H3 · ${e(g.seconds)} s · ${g.turbo ? "turbo" : (g.steps ? g.steps + " steps" : "full steps")} · ${loras} · set ${e(g.saved_at || "")} from run ${e(g.from_run)}
      <button data-a="cleardefault">Back to Wan</button></p>`;
  }

  function controlsHtml() {
    return `<div class="vb-ctl">
      <div class="vb-grp"><b>SEED</b><input class="vb-seed" data-f="seed" value="${e(B.seed)}"><label><input type="checkbox" data-f="lock"${B.lock ? " checked" : ""}> Lock for all three</label><button data-a="newseed">New seed</button></div>
      <div class="vb-grp"><b>QUALITY</b><span class="vb-seg"><button data-a="q" data-v="draft" class="${B.quality === "draft" ? "on" : ""}">Draft</button><button data-a="q" data-v="final" class="${B.quality === "final" ? "on" : ""}">Final</button></span></div>
      <div class="vb-grp"><b>NSFW CLIPS</b><span class="vb-seg"><button data-a="blur" data-v="1" class="${B.blur ? "on" : ""}">Blurred</button><button data-a="blur" data-v="0" class="${B.blur ? "" : "on"}">Shown</button></span></div>
      <p class="help">Draft is small and quick, just enough to judge the motion. Press <em>Render final</em> on a good draft to rerun it on the same seed and prompt at full quality.</p></div>`;
  }

  const subjectName = (kind, key) => { const hit = ((B.subjects[kind] || []).find(x => x[0] === key)); return hit ? hit[1] : key; };
  const shapeOf = i => !i.width || !i.height ? "" : i.width > i.height * 1.1 ? "wide" : i.height > i.width * 1.1 ? "tall" : "square";
  function pickMatches(skip) {
    const f = B.f, q = B.q.toLowerCase().trim();
    return B.lib.filter(i => (!B.kind || i.kind === B.kind)
      && (skip === "subject" || !f.subject || i.subject === f.subject)
      && (skip === "role" || !f.role || (i.roles || []).includes(f.role))
      && (skip === "tag" || !f.tag || (i.tags || []).includes(f.tag))
      && (!f.nsfw || (f.nsfw === "nsfw") === !!i.nsfw)
      && (!f.shape || shapeOf(i) === f.shape)
      && (!q || q.split(/\s+/).every(w => [i.title, i.subject, subjectName(i.kind, i.subject), i.url, i.id, i.prompt, (i.roles || []).join(" "), (i.tags || []).join(" ")].join(" ").toLowerCase().includes(w))));
  }
  function facet(skip, field) {
    const n = {};
    pickMatches(skip).forEach(i => (field === "subject" ? [i.subject] : i[field] || []).forEach(v => { if (v) n[v] = (n[v] || 0) + 1; }));
    return Object.keys(n).sort((x, y) => String(x).localeCompare(String(y))).map(v => [v, (field === "subject" ? subjectName(B.kind, v) : v) + " (" + n[v] + ")"]);
  }
  function pickerHtml() {
    const p = pic();
    const kinds = [...new Set(B.lib.map(i => i.kind))];
    const f = B.f;
    let all = pickMatches();
    if (f.sort === "name") all = all.slice().sort((x, y) => String(x.title || x.url.split("/").pop()).localeCompare(String(y.title || y.url.split("/").pop())));
    else if (f.sort === "subject") all = all.slice().sort((x, y) => subjectName(x.kind, x.subject).localeCompare(subjectName(y.kind, y.subject)));
    else if (f.sort === "big") all = all.slice().sort((x, y) => (y.width * y.height || 0) - (x.width * x.height || 0));
    else if (f.sort === "old") all = all.slice().sort((x, y) => (x.added || "9999").localeCompare(y.added || "9999"));
    else all = all.slice().sort((x, y) => (y.added || "").localeCompare(x.added || ""));
    const list = all.slice(0, 48 * B.pages);
    const filtered = B.q || f.subject || f.role || f.tag || f.nsfw || f.shape;
    const locLabel = B.kind === "port" ? "All ports and cities" : B.kind === "persona" ? "All characters" : "All subjects";
    const sets = (B.data && B.data.sets) || [];
    return `<div class="vb-pick"><div>
      <div class="vb-src">${p ? `<img src="${e(p.url)}?nocount=1" alt="">` : `<span class="muted">Pick a picture</span>`}
        ${p ? `<span>${e(p.title || p.url.split("/").pop())} · ${p.width} × ${p.height}${p.nsfw ? " · NSFW" : ""}</span>` : ""}</div>
      <button data-a="pickopen">${B.pickOpen ? "Close picker" : "Choose from Media Library"}</button>
      <div class="vb-sets">${sets.map(s => `<span class="vb-chip${B.setId === s.id ? " on" : ""}" data-a="set" data-v="${e(s.id)}">${e(s.name)} · ${s.items.length}</span>`).join("")}
        <span class="vb-chip" data-a="newset">+ Save a set</span></div>
      ${B.setId ? setStepHtml(sets.find(s => s.id === B.setId)) : ""}</div>
      <div class="vb-panel">${motionHtml()}</div></div>
      ${B.pickOpen ? `<div class="vb-panel"><div class="vb-row"><div class="ml-kinds">${["", ...kinds].map(k => `<button data-a="kind" data-v="${e(k)}" class="${B.kind === k ? "on" : ""}">${e(k || "All")}</button>`).join("")}</div>
        <input data-f="q" placeholder="Search name, character, place, words in the prompt" value="${e(B.q)}" size="38"></div>
        <div class="vb-row vb-filters">
          ${sel('data-pf="subject"', f.subject, facet("subject", "subject"), locLabel)}
          ${sel('data-pf="role"', f.role, facet("role", "roles"), "Any role")}
          ${sel('data-pf="tag"', f.tag, facet("tag", "tags"), "Any tag")}
          ${sel('data-pf="nsfw"', f.nsfw, [["clean", "Safe only"], ["nsfw", "NSFW only"]], "Safe and NSFW")}
          ${sel('data-pf="shape"', f.shape, [["tall", "Tall"], ["wide", "Wide"], ["square", "Square"]], "Any shape")}
          ${sel('data-pf="sort"', f.sort, [["new", "Newest first"], ["old", "Oldest first"], ["name", "Name A to Z"], ["subject", "Character or place"], ["big", "Largest first"]])}
          <span class="muted">${all.length} of ${B.lib.filter(i => !B.kind || i.kind === B.kind).length} pictures</span>
          ${filtered ? `<button data-a="clearf">Clear filters</button>` : ""}</div>
        <div class="vb-grid">${list.map(i => `<figure data-a="pic" data-v="${e(i.id)}" class="${i.id === B.pic ? "on" : ""}"><img loading="lazy" src="${e(i.url)}?nocount=1" alt=""><figcaption>${e(i.title || subjectName(i.kind, i.subject) || i.url.split("/").pop())}${i.added ? `<br>${e(i.added)}` : ""}</figcaption></figure>`).join("") || `<p class="muted">${e(B.libErr || "No pictures match.")}</p>`}</div>
        ${all.length > list.length ? `<p><button data-a="more">Show ${Math.min(48, all.length - list.length)} more</button></p>` : ""}</div>` : ""}`;
  }

  function setStepHtml(s) {
    if (!s) return "";
    return `<div class="vb-setstep">${s.items.map(id => { const i = B.lib.find(x => x.id === id); return i ? `<img data-a="pic" data-v="${e(id)}" class="${id === B.pic ? "on" : ""}" src="${e(i.url)}?nocount=1" title="${e(i.title || "")}" alt="">` : ""; }).join("")}
      <button data-a="addtoset" data-v="${e(s.id)}">Add this picture</button><button data-a="delset" data-v="${e(s.id)}">Delete set</button></div>`;
  }

  function motionHtml() {
    const M = motions();
    const tabs = [["safe", "SAFE"], ["nsfw", "NSFW"], ["mine", "MY PRESETS"], ["own", "OWN WORDS"], ["cast", "CAST MOVEMENT"]];
    const keys = Object.keys(M).filter(k => M[k][2] === (B.tab === "nsfw" ? "nsfw" : "clean"));
    const presets = (B.data && B.data.presets) || [];
    const m = motion(B.motionKey);
    let list;
    if (B.tab === "safe" || B.tab === "nsfw") list = keys.map(k => `<span class="vb-m${B.motionKey === k ? " on" : ""}" data-a="motion" data-v="${e(k)}">${e(M[k][0].replace(/\s*\(.*\)$/, ""))}</span>`).join("");
    else if (B.tab === "mine") list = presets.map(p => `<span class="vb-m" data-a="preset" data-v="${e(p.id)}">${e(p.name)}</span><span class="vb-x" data-a="delpreset" data-v="${e(p.id)}" title="Delete">×</span>`).join("") || `<span class="muted">Nothing saved yet. Write a prompt, then press "Save as my preset".</span>`;
    else if (B.tab === "cast") list = `<button data-a="castmove"${pic() && pic().kind === "persona" ? "" : " disabled"}>${B.castBusy ? "Reading…" : "Use this persona's own movement"}</button>`;
    else list = `<span class="muted">Write anything below.</span>`;
    const hasTwin = !!(m && m[3]);
    const edited = B.prompt && m && B.prompt !== m[1] && B.prompt !== m[3];
    return `<div class="vb-tabs">${tabs.map(([k, l]) => `<span class="vb-tab${B.tab === k ? " on" : ""}${k === "nsfw" ? " nsfw" : ""}" data-a="tab" data-v="${k}">${l}</span>`).join("")}</div>
      <div class="vb-motions">${list}</div>
      <label class="vb-l">MOTION PROMPT${edited ? ` <span class="vb-edited">EDITED</span>` : ""}</label>
      <textarea data-f="prompt" rows="5">${e(B.prompt)}</textarea>
      <label class="vb-l">NEGATIVE PROMPT (WHAT TO AVOID)</label>
      <textarea data-f="negative" rows="2">${e(B.negative)}</textarea>
      <div class="vb-row">
        <label><input type="checkbox" data-f="twin"${B.twin ? " checked" : ""}${hasTwin ? "" : " disabled"}> Use the clean twin of this motion</label>
        <label><input type="checkbox" data-f="pair"${B.pair ? " checked" : ""}${hasTwin ? "" : " disabled"}> Pair run: NSFW motion and clean twin, same seed (uses both slots)</label>
        <button data-a="reset">Reset to preset</button><button data-a="savepreset">Save as my preset</button></div>`;
  }

  function resHtml(id) {
    const mine = runs().filter(r => (r.panel ? r.panel === id : LEGACY[r.workflow] === id) && r.picture === B.pic).slice(0, 3);
    if (!mine.length) return `<div class="vb-vid empty"><span>${B.pic ? "Not run yet for this picture" : "Pick a picture first"}</span></div>`;
    return mine.map((r, n) => runCard(r, n === 0)).join("");
  }

  function vidHtml(r) {
    if (r.status === "queued" || r.status === "running") return `<div class="vb-vid run"><span>${r.status === "queued" ? "Waiting for the slot" : e(r.progress || "Starting")}</span></div>`;
    if (r.status === "failed" || r.status === "stopped") return `<div class="vb-vid empty"><span class="vb-bad">${e(r.error || r.status)}</span></div>`;
    const veil = B.blur && r.nsfw && !B.shown.has(r.id);
    return `<div class="vb-vid"><video src="${e(r.url)}" controls loop muted playsinline preload="metadata"></video>${veil ? `<div class="vb-veil" data-a="reveal" data-v="${e(r.id)}">NSFW · CLICK TO SHOW</div>` : ""}</div>`;
  }

  function runCard(r, first) {
    const kindTag = r.kind === "polish" ? `polished: ${r.ops.join(", ")}` : `${r.quality}${r.label ? " · " + r.label : ""}`;
    const done = r.status === "done";
    const seam = r.seam && r.seam.verdict && r.workflow !== "h3" && r.workflow !== "ltx2" ? `<div class="vb-seam ${r.seam.verdict}">Loop seam: ${r.seam.verdict === "clean" ? "clean" : r.seam.verdict === "slight" ? "slight pop" : "visible jump"} (${r.seam.percent}% difference, last frame to first)</div>` : "";
    const checks = done && first ? `<div class="vb-chk"><b>DEFECT CHECK</b><div class="vb-tick">${DEFECTS.map(([k, l]) => {
      const v = (r.defects || {})[k] || "";
      return `<span>${l} <button data-a="defect" data-r="${e(r.id)}" data-k="${k}" class="vb-d ${v}">${v === "ok" ? "OK" : v === "bad" ? "BAD" : v === "jitter" ? "JITTER" : "NOT SET"}</button></span>`; }).join("")}</div></div>` : "";
    const polish = done && first && r.kind === "render" ? `<div class="vb-post"><b>POLISH THIS CLIP (NO NEW RENDER)</b><div class="vb-row">
      <button data-a="polish" data-r="${e(r.id)}" data-v="smooth" title="Blends neighbouring frames to 24 fps. Not motion-aware.">Smooth to 24 fps</button>
      <button data-a="polish" data-r="${e(r.id)}" data-v="upscale">Upscale 1.5×</button><button data-a="polish" data-r="${e(r.id)}" data-v="sharpen">Sharpen</button>
      <button data-a="polish" data-r="${e(r.id)}" data-v="smooth,upscale,sharpen">All three</button></div></div>` : "";
    return `<div class="vb-run${first ? "" : " old"}">${vidHtml(r)}
      <div class="vb-meta"><span>${e(kindTag)}${r.nsfw ? " · NSFW" : ""}</span><span>${r.frames && r.fps ? (r.frames / r.fps).toFixed(1) + " s clip · " : ""}${r.took ? fmtT(r.took) + " · " : ""}seed ${e(r.seed)}</span></div>${r.warn ? `<div class="vb-seam slight">${e(r.warn)}</div>` : ""}${done ? seam : ""}${checks}${polish}
      <div class="vb-acts">${done ? `<label class="vb-cmpbox"><input type="checkbox" data-a="cmpbox" data-r="${e(r.id)}"${B.cmp.includes(r.id) ? " checked" : ""}> Compare</label>
        <button data-a="keep" data-r="${e(r.id)}" class="${r.keep ? "on" : ""}">${r.keep ? "Kept" : "Keep"}</button>
        ${r.kind === "render" && r.workflow === "h3" ? `<button data-a="setdefault" data-r="${e(r.id)}" title="From now on the game makes its clips with this setup (silent, same LoRAs, length and steps)">Use as game default</button>` : ""}
        <button data-a="useseed" data-r="${e(r.id)}" title="Put this seed in the seed box and lock it for all three panels">Reuse seed</button>
        ${r.kind === "render" && r.quality === "draft" ? `<button data-a="final" data-r="${e(r.id)}"${slotsFull() ? " disabled" : ""}>Render final</button>` : ""}
        <button data-a="save" data-r="${e(r.id)}">Save to library</button>` : ""}
        <button data-a="del" data-r="${e(r.id)}">Delete</button></div></div>`;
  }

  function runLabel(id, letter) {
    return slotsFull() ? "Both slots taken" : (B.data.queue.run ? "Queue next " : "Run ") + letter + (B.pair ? " (pair)" : "");
  }

  const WF_NAMES = { h3: "MiniMax H3", ltx2: "LTX 2.3", wan: "Wan 2.2", ltx: "LTX-Video 0.9" };
  function flowHtml(id, letter) {
    const cat = B.data && B.data.catalogue;
    if (!cat) return `<div class="vb-flow"><p class="muted">Waiting for the farm's model list.</p></div>`;
    const f = B.flows[id], wf = f.wf, c = cat[wf];
    const ready = !!c.ready[f.method] && !!f.model;
    const allLoras = cat.loras || [];
    const loras = wf === "h3" ? (cat.loras_h3 || []).filter(n => !/turbo/i.test(n)) : wf === "ltx2" ? (cat.loras_ltx2 || []) : allLoras;
    const own = loras.filter(n => !/lightx2v/i.test(n)).map(n => [n, n]);
    const miss = c.missing.length ? `<div class="vb-need">Not on the farm yet:<ul>${c.missing.map(m => `<li><code>${e(m.file)}</code> → <code>${/^[A-Za-z]:/.test(cat.folders[m.kind] || "") ? e(cat.folders[m.kind]) : "D:\\StabilityMatrix\\Data\\Models\\" + e(cat.folders[m.kind] || m.kind)}</code></li>`).join("")}</ul>
      <button data-a="refresh">Check again</button></div>` : "";
    const seconds = estimate(wf, f.method, B.quality);
    const good = c.models.length && !c.missing.length;
    const tags = `<span class="vb-tag ${good ? "ok" : "no"}">${good ? "READY" : "FILES MISSING"}</span>${wf === "h3" && !c.turbo_lora ? ` <span class="vb-tag un">NO TURBO LORA</span>` : ""}`;
    const w = `data-w="${id}"`;
    const loraRow = wf === "wan" ? `<label class="vb-l">LORA (HIGH NOISE)</label>${sel(`${w} data-g="lora"`, f.lora, own, "None")}
      <label class="vb-l">LORA (LOW NOISE, if different)</label>${sel(`${w} data-g="lora_low"`, f.lora_low, own, "Same as high")}`
      : `<label class="vb-l">LORA</label>${sel(`${w} data-g="lora"`, f.lora, loras.map(n => [n, n]), "None")}`;
    const h3Row = wf === "h3" || wf === "ltx2" ? `<div class="vb-two"><div><label class="vb-l">SECOND LORA</label>${sel(`${w} data-g="lora2"`, f.lora2, loras.map(n => [n, n]), "None")}</div>
        <div><label class="vb-l">STRENGTH</label><input ${w} data-g="strength2" value="${e(f.strength2)}"></div></div>
      <div class="vb-two"><div><label class="vb-l">LENGTH (SECONDS)</label><input ${w} data-g="seconds" value="${e(f.seconds)}" placeholder="blank = ${wf === "ltx2" ? (B.quality === "draft" ? "3 s" : "5 s") : (B.quality === "draft" ? "2.3 s" : "5 s")}"></div>
        ${wf === "h3" ? `<div><label class="vb-l">STEPS</label><input ${w} data-g="steps" value="${e(f.steps)}" placeholder="auto"></div>` : ""}
        <div><label class="vb-l">SIZE (SHORT SIDE)</label>${sel(`${w} data-g="short"`, f.short, (wf === "ltx2" ? [["512", "512"], ["640", "640"], ["768", "768"]] : [["384", "384"], ["512", "512"], ["640", "640"], ["704", "704"], ["768", "768"]]), "auto")}</div></div>
      ${wf === "h3" && c.turbo_lora ? `<label class="vb-l"><input type="checkbox" ${w} data-g="turbo"${f.turbo ? " checked" : ""}> Use the turbo LoRA (fewer steps)</label>` : ""}` : "";
    return `<div class="vb-flow"><div class="vb-hd"><b>PANEL ${letter}</b>${sel(`${w} data-g="wf"`, wf, Object.keys(WF_NAMES).map(k => [k, WF_NAMES[k]]))}${tags}</div>
      <div class="vb-set">
        <label class="vb-l">METHOD</label>${sel(`${w} data-g="method"`, f.method, c.methods.map(m => [m.id, m.label + (c.ready[m.id] ? "" : " (not ready)")]))}
        <label class="vb-l">MODEL</label>${sel(`${w} data-g="model"`, f.model, c.models.map(m => [m.id, m.label + (m.note ? " (needs another method)" : "")]), c.models.length ? undefined : "None on the farm")}
        ${loraRow}
        <label class="vb-l">LORA STRENGTH</label><input ${w} data-g="strength" value="${e(f.strength)}">
        ${h3Row}
        <label class="vb-l">EXTRA WORDS FOR THIS PANEL (trigger words, style)</label><input ${w} data-g="extra" value="${e(f.extra)}" placeholder="added to the end of the prompt">
      </div>${miss}
      <div class="vb-res" data-w="${id}">${resHtml(id)}</div>
      <div class="vb-meta"><span>${seconds ? "about " + fmtT(seconds) : ""}</span><span>${B.quality} quality</span></div>
      <div class="vb-acts"><button class="vb-go" data-a="run" data-w="${id}" data-l="${letter}" data-ready="${ready ? 1 : 0}"${ready && B.pic && !slotsFull() && !B.busy ? "" : " disabled"}>${e(runLabel(id, letter))}</button></div></div>`;
  }

  function histHtml() {
    const rs = runs().slice(0, 60);
    const pics = id => (B.lib.find(i => i.id === id) || {}).title || id;
    const wfLabel = r => `${(((B.data || {}).catalogue || {})[r.workflow] || {}).label || r.workflow} · ${r.method}`;
    return `<div class="vb-panel"><table class="vb-t"><tr><th>When</th><th>Picture</th><th>Workflow</th><th>Quality</th><th>Seed</th><th>Took</th><th>Defects</th><th>Seam</th><th></th></tr>
      ${rs.map(r => `<tr><td>${new Date(r.at * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })}</td><td>${e(r.picture_title || pics(r.picture))}</td>
        <td>${e(wfLabel(r))}${r.kind === "polish" ? ` <em>(${e(r.ops.join(" + "))})</em>` : ""}${r.label ? ` <em>(${e(r.label)})</em>` : ""}</td><td>${e(r.quality)}</td><td>${e(r.seed)}</td>
        <td>${r.status === "done" ? fmtT(r.took) : e(r.status)}</td><td>${r.status === "done" ? defectCount(r) : ""}</td><td>${r.seam && r.seam.percent !== undefined ? r.seam.percent + "%" : ""}</td>
        <td>${r.status === "done" ? `<label class="vb-cmpbox"><input type="checkbox" data-a="cmpbox" data-r="${e(r.id)}"${B.cmp.includes(r.id) ? " checked" : ""}> Compare</label>` : ""}</td></tr>`).join("") || `<tr><td colspan="9" class="muted">No runs yet.</td></tr>`}</table>
      <p class="help">Tick two or three finished clips, then press Compare. Each run keeps its exact prompt and settings.</p>
      <button data-a="compare"${B.cmp.length >= 2 ? "" : " disabled"}>Compare ${B.cmp.length} clips</button></div>`;
  }

  function boardHtml() {
    const done = runs().filter(r => r.status === "done");
    const groups = {};
    done.forEach(r => { const k = r.workflow + "|" + r.method + (r.kind === "polish" ? "|polished" : ""); (groups[k] = groups[k] || []).push(r); });
    const rows = Object.entries(groups).map(([k, rs]) => {
      const [wf, method, pol] = k.split("|");
      const avg = f => rs.reduce((s, r) => s + f(r), 0) / rs.length;
      return { name: (((B.data.catalogue || {})[wf] || {}).label || wf) + " · " + method + (pol ? " (polished)" : ""), n: rs.length, defects: avg(defectCount), took: avg(r => r.took), kept: rs.filter(r => r.keep).length };
    }).sort((a, b) => a.defects - b.defects || a.took - b.took);
    const picsSeen = [...new Set(done.map(r => r.picture))];
    const cols = [...new Set(done.filter(r => r.kind === "render").map(r => r.workflow + "|" + r.method))];
    const cell = (pid, col) => { const r = done.find(x => x.picture === pid && x.kind === "render" && x.workflow + "|" + x.method === col); return r ? defectCount(r) + " defect" + (defectCount(r) === 1 ? "" : "s") : "not run"; };
    return `<div class="vb-two"><div class="vb-panel"><h4>Scorecard by picture</h4><table class="vb-t"><tr><th>Picture</th>${cols.map(c => `<th>${e(c.replace("|", " · "))}</th>`).join("")}</tr>
      ${picsSeen.map(pid => `<tr><td>${e((B.lib.find(i => i.id === pid) || {}).title || pid)}</td>${cols.map(c => `<td>${cell(pid, c)}</td>`).join("")}</tr>`).join("") || `<tr><td class="muted">Nothing finished yet.</td></tr>`}</table></div>
      <div class="vb-panel"><h4>Leaderboard</h4><table class="vb-t"><tr><th>Workflow</th><th>Clips</th><th>Avg defects</th><th>Avg time</th><th>Kept</th></tr>
      ${rows.map(r => `<tr><td>${e(r.name)}</td><td>${r.n}</td><td>${r.defects.toFixed(1)}</td><td>${fmtT(Math.round(r.took))}</td><td>${r.kept}</td></tr>`).join("") || `<tr><td colspan="5" class="muted">Nothing finished yet.</td></tr>`}</table>
      <p class="help">Fewer defects first, then quicker. Compare like with like: drafts with drafts.</p></div></div>`;
  }

  function cmpHtml() {
    const rs = B.cmp.map(id => runs().find(r => r.id === id)).filter(Boolean);
    return `<div class="vb-panel" id="vb-cmp"><div class="vb-row"><b>COMPARE</b><button data-a="cplay">Play together</button><button data-a="cpause">Pause</button>
      <button data-a="cspeed" data-v="0.25">¼ speed</button><button data-a="cspeed" data-v="0.5">½ speed</button><button data-a="cspeed" data-v="1">Full speed</button>
      <button data-a="cstep" data-v="-1">◀ frame</button><button data-a="cstep" data-v="1">frame ▶</button><button data-a="cclose">Close</button></div>
      <div class="vb-cmpgrid">${rs.map(r => `<figure><video src="${e(r.url)}" loop muted playsinline preload="auto"></video><figcaption>${e(r.workflow)} · ${e(r.method)} · ${e(r.quality)}${r.kind === "polish" ? " · " + e(r.ops.join("+")) : ""} · seed ${e(r.seed)}</figcaption></figure>`).join("")}</div></div>`;
  }

  /* ---------- painting ---------- */
  function render() {
    return `<div id="vb" class="vb"><div class="muted">Loading the bench…</div></div>`;
  }
  function paint() {
    const root = document.getElementById("vb");
    if (!root) return;
    if (!B.data) { root.innerHTML = `<div class="muted">${e(B.msg || "Loading the bench…")}</div>`; return; }
    root.innerHTML = `<h2 class="vb-h">Video Test Bench</h2>
      <p class="help">Try one picture through different video models and methods, one render at a time. Bench clips stay here until you press Save to library.</p>
      <div id="vb-top">${topHtml()}</div>${controlsHtml()}
      <h3 class="vb-s">1 · Picture and motion</h3>${pickerHtml()}
      <h3 class="vb-s">2 · Three workflows, one button each</h3>
      <div class="vb-flows">${PANELS.map(([id, l]) => flowHtml(id, l)).join("")}</div>
      <div id="vb-cmpwrap">${B.cmpOn ? cmpHtml() : ""}</div>
      <h3 class="vb-s">3 · Results and history</h3><div id="vb-hist">${histHtml()}</div>
      <h3 class="vb-s">4 · Scorecard and leaderboard</h3><div id="vb-board">${boardHtml()}</div>`;
  }
  function paintLive() {
    const root = document.getElementById("vb");
    if (!root || !B.data) return;
    const top = document.getElementById("vb-top");
    if (top) top.innerHTML = topHtml();
    root.querySelectorAll(".vb-res").forEach(el => {
      if ([...el.querySelectorAll("video")].some(v => !v.paused)) return;
      el.innerHTML = resHtml(el.dataset.w);
    });
    const h = document.getElementById("vb-hist"); if (h) h.innerHTML = histHtml();
    const b = document.getElementById("vb-board"); if (b) b.innerHTML = boardHtml();
    root.querySelectorAll(".vb-go").forEach(btn => {
      btn.disabled = btn.dataset.ready !== "1" || !B.pic || slotsFull() || B.busy;
      btn.textContent = runLabel(btn.dataset.w, btn.dataset.l);
    });
  }

  /* ---------- actions ---------- */
  async function call(path, body, okMsg) {
    B.busy = true;
    const r = await api(path, body);
    B.busy = false;
    B.msg = r.ok ? "" : (r.error || "That did not work.");
    if (r.ok && okMsg) toast(okMsg);
    const st = await api("bench/state");
    if (st.ok) { B.data = st; fixModels(); }
    paint();
    schedule();
    return r;
  }

  function runBody(id) {
    const f = B.flows[id], wf = f.wf;
    const m = motion(B.motionKey);
    const extra = f.extra ? " " + f.extra : "";
    const body = { picture: B.pic, workflow: wf, method: f.method, model: f.model, quality: B.quality, prompt: (basePrompt() + extra).trim(),
      negative: B.negative, seed: B.lock ? B.seed : "", lora: f.lora, lora_low: f.lora_low, lora_strength: parseFloat(f.strength) || 0.8,
      motion_key: B.motionKey, panel: id };
    if (wf === "h3" || wf === "ltx2") {
      Object.assign(body, { lora2: f.lora2, lora2_strength: parseFloat(f.strength2) || 0.8, seconds: parseFloat(f.seconds) || "", steps: parseInt(f.steps, 10) || "", short: parseInt(f.short, 10) || "", turbo: !!f.turbo });
    }
    if (B.pair && m && m[3]) { body.pair = true; body.prompt = (m[1] + extra).trim(); body.clean_prompt = (m[3] + extra).trim(); }
    return body;
  }

  function onClick(ev) {
    const t = ev.target.closest("[data-a]");
    if (!t) return;
    const a = t.dataset.a, v = t.dataset.v, rid = t.dataset.r, wf = t.dataset.w;
    switch (a) {
      case "q": B.quality = v; lsSet("quality", v); return paint();
      case "blur": B.blur = v === "1"; lsSet("blur", v); return paint();
      case "newseed": B.seed = rnd(); return paint();
      case "setdefault":
        if (!window.confirm("From now on the game will make ALL its clips with this H3 setup (silent). Continue?")) return;
        return call("bench/default", { run: rid }, "The game now makes clips with H3.");
      case "cleardefault": return call("bench/default/clear", {}, "The game is back on its own Wan chain.");
      case "useseed": { const run = (B.data.runs || []).find(x => x.id === rid); if (run) { B.seed = String(run.seed); B.lock = true; toast("Seed " + run.seed + " is locked for all three panels."); } return paint(); }
      case "pickopen": B.pickOpen = !B.pickOpen; return paint();
      case "kind": B.kind = v; B.f.subject = ""; B.f.role = ""; B.f.tag = ""; B.pages = 1; return paint();
      case "more": B.pages++; return paint();
      case "clearf": B.q = ""; B.f = { subject: "", role: "", tag: "", nsfw: "", shape: "", sort: B.f.sort }; B.pages = 1; return paint();
      case "pic": B.pic = v; B.pickOpen = false; return paint();
      case "tab": B.tab = v; return paint();
      case "motion": B.twin = false; setMotion(v, false); return paint();
      case "preset": { const p = (B.data.presets || []).find(x => x.id === v); if (p) { B.prompt = p.prompt; B.motionKey = ""; } return paint(); }
      case "reset": B.twin = false; setMotion(B.motionKey, false); return paint();
      case "savepreset": {
        const name = window.prompt("Name this preset:");
        if (name) call("bench/preset", { name, prompt: basePrompt() }, "Preset saved.");
        return;
      }
      case "delpreset": return call("bench/preset/delete", { id: v });
      case "castmove": {
        const p = pic();
        if (!p) return;
        B.castBusy = true; paint();
        api("cast/prompt", { character: p.subject, selection: { motion: true } }).then(res => {
          B.castBusy = false;
          if (res && res.prompt) { B.prompt = res.prompt; B.motionKey = ""; } else B.msg = (res && res.error) || "No movement was found for this persona.";
          paint();
        });
        return;
      }
      case "set": {
        B.setId = B.setId === v ? "" : v;
        const s = (B.data.sets || []).find(x => x.id === v);
        if (s && B.setId && s.items.length) B.pic = s.items[0];
        return paint();
      }
      case "newset": {
        const name = B.pic ? window.prompt("Name this set (it starts with the picture you have chosen):") : "";
        if (!B.pic) { B.msg = "Choose a picture first."; return paint(); }
        if (name) call("bench/set", { name, items: [B.pic] }, "Set saved.");
        return;
      }
      case "addtoset": {
        const s = (B.data.sets || []).find(x => x.id === v);
        if (s && B.pic && !s.items.includes(B.pic)) call("bench/set", { id: s.id, name: s.name, items: [...s.items, B.pic] }, "Added.");
        return;
      }
      case "delset": B.setId = ""; return call("bench/set/delete", { id: v });
      case "run": return call("bench/run", runBody(wf), "Queued.");
      case "final": return call("bench/final", { run: rid }, "Queued the final render.");
      case "stop": return call("bench/stop", {});
      case "refresh": return api("bench/refresh").then(st => { if (st.ok) { B.data = st; fixModels(); } paint(); });
      case "polish": return call("bench/polish", { run: rid, ops: v.split(",") }, "Polishing.");
      case "keep": { const r = runs().find(x => x.id === rid); return call("bench/rate", { run: rid, keep: !(r && r.keep) }); }
      case "save": return call("bench/save", { run: rid }, "Saved to the Media Library (tag: bench).");
      case "del": if (window.confirm("Delete this clip and its history line?")) call("bench/delete", { run: rid }); return;
      case "reveal": B.shown.add(v); return paintLive();
      case "defect": {
        const r = runs().find(x => x.id === rid);
        if (!r) return;
        const order = t.dataset.k === "motion" ? ["", "ok", "bad", "jitter"] : ["", "ok", "bad"];
        const next = order[(order.indexOf((r.defects || {})[t.dataset.k] || "") + 1) % order.length];
        r.defects = Object.assign({}, r.defects, { [t.dataset.k]: next });
        paintLive();
        return api("bench/rate", { run: rid, defects: { [t.dataset.k]: next } });
      }
      case "cmpbox":
        B.cmp = t.checked ? [...B.cmp, rid].slice(-3) : B.cmp.filter(x => x !== rid);
        return paintLive();
      case "compare": B.cmpOn = true; return paint();
      case "cclose": B.cmpOn = false; return paint();
      case "cplay": document.querySelectorAll("#vb-cmp video").forEach(x => { x.currentTime = 0; x.play(); }); return;
      case "cpause": document.querySelectorAll("#vb-cmp video").forEach(x => x.pause()); return;
      case "cspeed": document.querySelectorAll("#vb-cmp video").forEach(x => { x.playbackRate = parseFloat(v); }); return;
      case "cstep": document.querySelectorAll("#vb-cmp video").forEach(x => { x.pause(); x.currentTime = Math.max(0, x.currentTime + parseInt(v, 10) / 16); }); return;
      default:
    }
  }

  function onInput(ev) {
    const t = ev.target;
    if (t.dataset.f === "prompt") B.prompt = t.value;
    else if (t.dataset.f === "negative") B.negative = t.value;
    else if (t.dataset.f === "seed") B.seed = t.value.replace(/\D/g, "").slice(0, 15);
    else if (t.dataset.f === "q") { B.q = t.value; B.pages = 1; const g = document.querySelector("#vb .vb-grid"); if (g) { const keep = t.selectionStart; paint(); const nt = document.querySelector('#vb [data-f="q"]'); if (nt) { nt.focus(); nt.setSelectionRange(keep, keep); } } }
    else if (t.dataset.g && t.dataset.w) B.flows[t.dataset.w][t.dataset.g] = t.value;
  }
  function onChange(ev) {
    const t = ev.target;
    if (t.dataset.pf) { B.f[t.dataset.pf] = t.value; B.pages = 1; paint(); }
    else if (t.dataset.f === "lock") B.lock = t.checked;
    else if (t.dataset.f === "twin") { B.twin = t.checked; setMotion(B.motionKey, B.twin); paint(); }
    else if (t.dataset.f === "pair") { B.pair = t.checked; paint(); }
    else if (t.dataset.g === "turbo") B.flows[t.dataset.w].turbo = t.checked;
    else if (t.dataset.g === "wf") { const f = B.flows[t.dataset.w]; f.wf = t.value; f.model = ""; f.method = ""; f.lora = f.lora_low = f.lora2 = ""; fixModels(); paint(); }
    else if (t.dataset.g === "method" || t.dataset.g === "model") { B.flows[t.dataset.w][t.dataset.g] = t.value; paint(); }
    else if (t.dataset.g && t.dataset.w) B.flows[t.dataset.w][t.dataset.g] = t.value;
  }

  function enter() {
    const main = document.getElementById("main");
    if (main && !main._vb) {
      main._vb = true;
      main.addEventListener("click", ev => { if (document.getElementById("vb")) onClick(ev); });
      main.addEventListener("input", ev => { if (document.getElementById("vb")) onInput(ev); });
      main.addEventListener("change", ev => { if (document.getElementById("vb")) onChange(ev); });
    }
    load();
  }
  function leave() { clearTimeout(B.poll); }

  window.SeaTraderBench = { render, enter, leave, _state: B };
})();
