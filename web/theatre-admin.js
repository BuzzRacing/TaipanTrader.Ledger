"use strict";

/* Command Center > Game > Scene Theatre: pick a story and watch it on the real game screen (theatre.py,
   theatre-stage.html). The choice is kept in the address, so a scene can be bookmarked:
     #theatre/jail/<port>/<charge>/<stage>/<months>
     #theatre/legend/<tale>/<chapter number>/<teller>/<earlier choice or ->/<port or ->
     #theatre/storm/<band>/<ship>/<ships>/<port or ->
     #theatre/promotion/<rank>/<port>
   Below the stage, the line list: what the stage reports of every line (theatre-lines.js). */
const SeaTraderTheatre = (() => {
  const SIZES = { desktop: ["Desktop", 1440, 900], phone: ["Phone", 390, 844], tablet: ["Tablet", 1180, 820], tv: ["TV", 1920, 1080] };
  const pick = {
    kind: "jail", family: false, voice: true, size: "desktop",
    jail: { port: "hongkong", charge: "contraband", stage: "arrest", months: 3 },
    legend: { tale: "", chapter: 0, teller: "", flag: "", port: "" },
    storm: { band: "heavy", ship: "lorcha", fleet: 3, port: "" },
    promotion: { rank: "", port: "hongkong" },
  };
  const KINDS = [["storm", "Storm"], ["jail", "Jail"], ["promotion", "Promotion"], ["legend", "Legend"]];
  let cat = null, fromHash = false, onStage = "", watching = null;

  function readHash() {
    const [name, kind, ...rest] = location.hash.slice(1).split("/").map(decodeURIComponent);
    if (name !== "theatre" || !kind) return;
    if (kind === "jail") {
      const [port, charge, stage, months] = rest;
      pick.kind = kind;
      Object.assign(pick.jail, port && { port }, charge && { charge }, stage && { stage }, months && { months: Number(months) || 3 });
    } else if (kind === "legend") {
      const [tale, chapter, teller, flag, port] = rest;
      pick.kind = kind;
      Object.assign(pick.legend, { tale: tale || "", chapter: Math.max(0, (Number(chapter) || 1) - 1),
        teller: teller || "", flag: flag && flag !== "-" ? flag : "", port: port && port !== "-" ? port : "" });
    } else if (kind === "storm") {
      const [band, ship, fleet, port] = rest;
      pick.kind = kind;
      Object.assign(pick.storm, band && { band }, ship && { ship }, fleet && { fleet: Number(fleet) || 3 },
        { port: port && port !== "-" ? port : "" });
    } else if (kind === "promotion") {
      const [rank, port] = rest;
      pick.kind = kind;
      Object.assign(pick.promotion, rank && { rank }, port && { port });
    }
  }
  function writeHash() {
    const j = pick.jail, l = pick.legend, s = pick.storm, p = pick.promotion;
    const parts = { jail: [j.port, j.charge, j.stage, j.months],
      legend: [l.tale, l.chapter + 1, l.teller, l.flag || "-", l.port || "-"],
      storm: [s.band, s.ship, s.fleet, s.port || "-"], promotion: [p.rank, p.port] }[pick.kind];
    history.replaceState(null, "", "#theatre/" + [pick.kind].concat(parts).map(encodeURIComponent).join("/"));
  }

  /* Anything the catalog does not offer (an old bookmark, a first visit) falls back to the first choice. */
  function settle() {
    const first = (list, id) => (list.some(x => x.id === id) ? id : list[0].id);
    const j = pick.jail, l = pick.legend;
    j.port = first(cat.jail.ports, j.port);
    j.charge = first(cat.jail.charges, j.charge);
    j.stage = first(cat.jail.stages, j.stage);
    if (j.stage === "plea" && !cat.jail.charges.find(c => c.id === j.charge).plea) j.charge = cat.jail.charges.find(c => c.plea).id;
    j.months = Math.min(cat.jail.max_months, Math.max(1, j.months));
    l.tale = first(cat.legend.tales, l.tale);
    const tale = cat.legend.tales.find(t => t.id === l.tale);
    if (!tale.chapters[l.chapter]) l.chapter = 0;
    l.teller = first(cat.legend.tellers, l.teller || tale.teller);
    if (l.flag && !tale.chapters[l.chapter].flags.includes(l.flag)) l.flag = "";
    if (l.port && !cat.legend.ports.some(p => p.id === l.port)) l.port = "";
    const s = pick.storm, c = cat.storm, pr = pick.promotion;
    s.band = first(c.bands, s.band);
    s.ship = first(c.ships, s.ship);
    if (!c.fleets.includes(s.fleet)) s.fleet = c.fleets[0];
    if (s.port && !c.ports.some(p => p.id === s.port)) s.port = "";
    pr.rank = first(cat.promotion.ranks, pr.rank);
    pr.port = first(cat.promotion.ports, pr.port);
  }

  const options = (list, now, label) => list.map(x =>
    `<option value="${esc(x.id)}"${String(x.id) === String(now) ? " selected" : ""}>${esc(label ? label(x) : x.name)}</option>`).join("");
  const select = (key, label, body) => `<label class="th-field"><span>${label}</span><select data-th="${key}">${body}</select></label>`;

  function jailFields() {
    const j = pick.jail, c = cat.jail;
    const charges = c.charges.filter(x => j.stage !== "plea" || x.plea);
    const months = Array.from({ length: c.max_months }, (_, i) => ({ id: i + 1, name: i ? `${i + 1} months` : "1 month" }));
    return select("port", "Port (and its warden)", options(c.ports, j.port))
      + select("charge", "Charge", options(charges, j.charge))
      + select("stage", "Start at", options(c.stages, j.stage))
      + (j.stage === "plea" ? "" : select("months", "Sentence", options(months, j.months)));
  }
  function legendFields() {
    const l = pick.legend, c = cat.legend;
    const tale = c.tales.find(t => t.id === l.tale), ch = tale.chapters[l.chapter];
    const chapters = tale.chapters.map((x, i) => ({ id: i, name: `${i + 1}. ${x.title}` }));
    const flags = [{ id: "", name: "None" }].concat(ch.flags.map(f => ({ id: f, name: f.replace(/_/g, " ") })));
    const ports = [{ id: "", name: "Where the story says" }].concat(c.ports);
    return select("tale", "Legend", options(c.tales, l.tale, t => t.title))
      + select("chapter", "Chapter", options(chapters, l.chapter))
      + select("teller", "Storyteller", options(c.tellers, l.teller))
      + (ch.flags.length ? select("flag", "Earlier choice", options(flags, l.flag)) : "")
      + select("port", "Port", options(ports, l.port));
  }

  function stormFields() {
    const s = pick.storm, c = cat.storm;
    const fleets = c.fleets.map(n => ({ id: n, name: n === 1 ? "1 ship" : `${n} ships` }));
    const ports = [{ id: "", name: "Wherever it puts them" }].concat(c.ports);
    return select("band", "Storm", options(c.bands, s.band))
      + select("ship", "Class of ship", options(c.ships, s.ship))
      + select("fleet", "Fleet", options(fleets, s.fleet))
      + select("port", "Lands in", options(ports, s.port));
  }
  function promotionFields() {
    const p = pick.promotion, c = cat.promotion;
    return select("rank", "New rank", options(c.ranks, p.rank)) + select("port", "Home port (and its Mayor)", options(c.ports, p.port));
  }

  function controls() {
    const tab = (id, label) => `<button type="button" data-kind="${id}" class="${pick.kind === id ? "on" : ""}" aria-pressed="${pick.kind === id}">${label}</button>`;
    const check = (key, label) => `<label class="th-check"><input type="checkbox" data-th="${key}"${pick[key] ? " checked" : ""}> ${label}</label>`;
    const fields = { jail: jailFields, legend: legendFields, storm: stormFields, promotion: promotionFields };
    return `<div class="th-tabs" role="group" aria-label="Kind of scene">${KINDS.map(([id, label]) => tab(id, label)).join("")}</div>
      ${fields[pick.kind]()}
      ${check("voice", "Voices")}${check("family", "Family-friendly wording")}
      <button type="button" class="primary th-go" data-go="1">${onStage ? "Replay scene" : "Set the stage"}</button>`;
  }

  function sceneAddress() {
    const q = new URLSearchParams(Object.assign({ kind: pick.kind }, pick[pick.kind]));
    if (pick.family) q.set("family", "1");
    if (!pick.voice) q.set("voice", "0");
    return "/theatre-stage.html?" + q;
  }

  /* The stage is drawn at the chosen screen's own size and scaled to the room there is. */
  function fit() {
    const room = $("#th-room"), frame = $("#th-frame");
    if (!room || !frame) return;
    const [, w, h] = SIZES[pick.size];
    const wide = room.clientWidth, tall = Math.max(420, window.innerHeight - 160);
    const scale = Math.min(1, wide / w, tall / h);
    Object.assign(frame.style, { width: w + "px", height: h + "px", transform: `scale(${scale})`, left: Math.max(0, (wide - w * scale) / 2) + "px" });
    room.style.height = Math.round(h * scale) + "px";
  }
  window.addEventListener("resize", fit);

  function paint() {
    const panel = $("#th-controls");
    if (!panel) return;
    settle();
    panel.innerHTML = controls();
    writeHash();
  }

  function play() {
    onStage = sceneAddress();
    showLines([]);
    $("#th-empty").hidden = true;
    const frame = $("#th-frame");
    frame.hidden = false;
    frame.src = onStage;
    paint();
    fit();
    $(".th-stage").scrollIntoView({ block: "start" });
  }

  /* ---- the line list ---------------------------------------------------------------------------------- */
  function lineHtml(l) {
    const status = !l.voiced ? ["none", "Not voiced"] : l.recorded ? ["ok", "Recorded"] : ["new", "No recording yet"];
    const pics = l.pictures.map(p => {
      const label = p.kind ? `${p.kind} / ${p.subject}` : "Picture";
      const face = p.still ? `<img src="${esc(p.still)}?nocount=1" alt="${esc(label)}" loading="lazy">` : "<span>Clip</span>";
      return p.id ? `<a href="/admin?item=${encodeURIComponent(p.id)}#media" target="_blank" title="${esc(label)}: open in the Media Library">${face}</a>`
        : `<span title="${esc(label)}">${face}</span>`;
    }).join("");
    return `<li class="${l.shown ? "" : "waiting"}">
      <div class="th-line"><b>${esc(l.name || "Caption")}</b><p>${esc(l.text)}</p>
        <small>${l.key ? `<a href="/admin?wording=${encodeURIComponent(l.key)}#language" target="_blank" title="Open in Language &amp; Text">${esc(l.key)}</a>` : "No wording key"}
          <em class="th-${status[0]}">${status[1]}</em>${l.shown ? "" : "<em>Not on screen yet</em>"}</small></div>
      <div class="th-pics">${pics}</div></li>`;
  }
  function showLines(list) {
    const box = $("#th-lines");
    if (!box) return;
    box.hidden = !list.length;
    box.innerHTML = `<h2>Lines in this scene <span class="muted">${list.length}</span></h2><ol>${list.map(lineHtml).join("")}</ol>`;
  }
  window.addEventListener("message", e => {
    const frame = $("#th-frame");
    if (e.origin !== location.origin || !frame || e.source !== frame.contentWindow) return;
    if (e.data && e.data.theatre === "lines") showLines(e.data.lines);
  });

  function render() {
    if (!fromHash) { readHash(); fromHash = true; }
    const sizes = Object.entries(SIZES).map(([id, [label]]) =>
      `<button type="button" data-size="${id}" class="${pick.size === id ? "on" : ""}" aria-pressed="${pick.size === id}">${label}</button>`).join("");
    return head("Scene Theatre", "Play a story on the real game screen with the art and voices in force. "
      + "Nothing touches the live game, its journal or its counts. Unsaved changes show after Save & apply.", "", "game")
      + `<div class="theatre">
        <section class="card th-panel" id="th-controls"><p class="muted">Loading the playbill…</p></section>
        <section class="th-stage">
          <div class="th-bar" role="group" aria-label="Screen size">${sizes}</div>
          <div id="th-room"><p id="th-empty" class="muted">Pick a scene, then press Set the stage.</p>
            <iframe id="th-frame" title="Scene Theatre stage" allow="autoplay" hidden></iframe></div>
          <section class="card th-lines" id="th-lines" hidden></section>
        </section>
      </div>`;
  }

  async function enter() {
    onStage = "";
    const root = $(".theatre");
    root.addEventListener("click", e => {
      const kind = e.target.closest("[data-kind]"), size = e.target.closest("[data-size]");
      if (kind) { pick.kind = kind.dataset.kind; paint(); }
      else if (size) {
        pick.size = size.dataset.size;
        root.querySelectorAll("[data-size]").forEach(b => { b.classList.toggle("on", b === size); b.setAttribute("aria-pressed", b === size); });
        fit();
      } else if (e.target.closest("[data-go]")) play();
    });
    root.addEventListener("change", e => {
      const key = e.target.dataset.th;
      if (!key) return;
      if (key === "voice" || key === "family") pick[key] = e.target.checked;
      else {
        const into = pick[pick.kind];
        into[key] = ["months", "chapter", "fleet"].includes(key) ? Number(e.target.value) : e.target.value;
        if (key === "tale") Object.assign(into, { chapter: 0, teller: "", flag: "", port: "" });
        if (key === "chapter") into.flag = "";
      }
      paint();
    });
    const res = await api("theatre/catalog");
    if (!$("#th-controls")) return;
    if (!res.ok) { $("#th-controls").innerHTML = `<p class="muted">${esc(res.error || "Could not load the scenes.")}</p>`; return; }
    cat = res;
    paint();
  }

  /* A bookmark opened while the Command Center is already on screen. */
  window.addEventListener("hashchange", () => {
    if (!location.hash.startsWith("#theatre/")) return;
    readHash();
    if (section === "theatre") paint(); else if (CFG) go("theatre");
  });

  return { render, enter };
})();
