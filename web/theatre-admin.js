"use strict";

/* Command Center > Game > Scene Theatre: pick a story and watch it on the real game screen (theatre.py,
   theatre-stage.html). The choice is kept in the address, so a scene can be bookmarked:
     #theatre/jail/<port>/<charge>/<stage>/<months>
     #theatre/legend/<tale>/<chapter number>/<teller>/<earlier choice or ->/<port or ->
     #theatre/storm/<band>/<ship>/<ships>/<port or ->
     #theatre/promotion/<rank>/<port>
     #theatre/robbery/<street or house>/<port>
     #theatre/commission/<dilemma or revenge_card>/<port>
     #theatre/standing/<port>/<band it was, 0-4>/<band it is now, 0-4>/<why>
     #theatre/share/<flag or legend>/<tale or ->/<teller or ->
     #theatre/battle/<pirates or lord>/<ship>/<ships>/<port sailed for or ->
     #theatre/desk/<port>/<legal or contraband>
     #theatre/opening
     #theatre/finale/<game id or ->
     #theatre/chronicle/<game id or ->/<poster 1-4 or ->/<poster or top>
   The Chronicle is not played: the stage opens that finished game's own page (chronicle.html).
   Below the stage, the line list: what the stage reports of every line (theatre-lines.js). */
const SeaTraderTheatre = (() => {
  const SIZES = { desktop: ["Desktop", 1440, 900], phone: ["Phone", 390, 844], tablet: ["Tablet", 1180, 820], tv: ["TV", 1920, 1080] };
  const pick = {
    kind: "jail", family: false, voice: true, size: "desktop",
    jail: { port: "hongkong", charge: "contraband", stage: "arrest", months: 3 },
    legend: { tale: "", chapter: 0, teller: "", flag: "", port: "" },
    storm: { band: "heavy", ship: "lorcha", fleet: 3, port: "" },
    promotion: { rank: "", port: "hongkong" },
    robbery: { what: "street", port: "hongkong" },
    commission: { slot: "famine", port: "hongkong" },
    standing: { port: "hongkong", from: 2, to: 1, why: "" },
    share: { honour: "flag", tale: "", teller: "" },
    battle: { enemy: "pirates", ship: "lorcha", fleet: 3, port: "" },
    desk: { port: "shanghai", hold: "legal" },
    opening: {},
    finale: { game: "" },
    chronicle: { game: "", poster: "", start: "poster" },
  };
  const POSTERS = [{ id: "", name: "Random, as a player gets it" }, { id: "1", name: "1. The blockbuster" },
    { id: "2", name: "2. Names in lights" }, { id: "3", name: "3. The magazine cover" }, { id: "4", name: "4. The premiere banner" }];
  const STARTS = [{ id: "poster", name: "The poster (last page)" }, { id: "top", name: "The cover (first page)" }];
  const KINDS = [["battle", "Sea Battle"], ["desk", "Port Authority"], ["storm", "Storm"], ["jail", "Jail"], ["promotion", "Promotion"], ["legend", "Legend"], ["robbery", "Robbery"],
    ["commission", "Mayor's Dilemma"], ["standing", "Standing"], ["share", "Share earned"], ["opening", "Opening"],
    ["finale", "Finale"], ["chronicle", "Chronicle"]];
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
    } else if (kind === "battle") {
      const [enemy, ship, fleet, port] = rest;
      pick.kind = kind;
      Object.assign(pick.battle, enemy && { enemy }, ship && { ship }, fleet && { fleet: Number(fleet) || 3 },
        { port: port && port !== "-" ? port : "" });
    } else if (kind === "opening") {
      pick.kind = kind;
    } else if (kind === "finale") {
      pick.kind = kind;
      pick.finale.game = rest[0] && rest[0] !== "-" ? rest[0] : "";
    } else if (kind === "desk") {
      const [port, hold] = rest;
      pick.kind = kind;
      Object.assign(pick.desk, port && { port }, hold && { hold });
    } else if (kind === "robbery") {
      const [what, port] = rest;
      pick.kind = kind;
      Object.assign(pick.robbery, what && { what }, port && { port });
    } else if (kind === "commission") {
      const [slot, port] = rest;
      pick.kind = kind;
      Object.assign(pick.commission, slot && { slot }, port && { port });
    } else if (kind === "standing") {
      const [port, from, to, why] = rest;
      pick.kind = kind;
      Object.assign(pick.standing, port && { port }, from && { from: Number(from) || 0 }, to && { to: Number(to) || 0 }, why && { why });
    } else if (kind === "share") {
      const [honour, tale, teller] = rest;
      pick.kind = kind;
      Object.assign(pick.share, honour && { honour }, { tale: tale && tale !== "-" ? tale : "", teller: teller && teller !== "-" ? teller : "" });
    } else if (kind === "chronicle") {
      const [game, poster, start] = rest;
      pick.kind = kind;
      Object.assign(pick.chronicle, { game: game && game !== "-" ? game : "", poster: poster && poster !== "-" ? poster : "" },
        start && { start });
    }
  }
  function writeHash() {
    const j = pick.jail, l = pick.legend, s = pick.storm, p = pick.promotion, ch = pick.chronicle;
    const r = pick.robbery, mc = pick.commission, st = pick.standing, sh = pick.share;
    const parts = { jail: [j.port, j.charge, j.stage, j.months],
      opening: [], finale: [pick.finale.game || "-"],
      battle: [pick.battle.enemy, pick.battle.ship, pick.battle.fleet, pick.battle.port || "-"], desk: [pick.desk.port, pick.desk.hold],
      robbery: [r.what, r.port], commission: [mc.slot, mc.port], standing: [st.port, st.from, st.to, st.why],
      share: [sh.honour, sh.honour === "legend" ? sh.tale : "-", sh.honour === "legend" ? sh.teller : "-"],
      legend: [l.tale, l.chapter + 1, l.teller, l.flag || "-", l.port || "-"],
      storm: [s.band, s.ship, s.fleet, s.port || "-"], promotion: [p.rank, p.port],
      chronicle: [ch.game || "-", ch.poster || "-", ch.start] }[pick.kind];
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
    const r = pick.robbery, mc = pick.commission, st = pick.standing, sh = pick.share;
    const b = pick.battle, d = pick.desk;
    b.enemy = first(cat.battle.enemies, b.enemy);
    b.ship = first(cat.battle.ships, b.ship);
    if (!cat.battle.fleets.includes(b.fleet)) b.fleet = cat.battle.fleets[0];
    if (b.port && !cat.battle.ports.some(p => p.id === b.port)) b.port = "";
    d.port = first(cat.desk.ports, d.port);
    d.hold = first(cat.desk.holds, d.hold);
    r.what = first(cat.robbery.kinds, r.what);
    r.port = first(cat.robbery.ports, r.port);
    mc.slot = first(cat.commission.slots, mc.slot);
    mc.port = first(cat.commission.ports, mc.port);
    st.port = first(cat.standing.ports, st.port);
    st.from = first(cat.standing.bands, st.from);
    st.to = first(cat.standing.bands.filter(b => b.id !== st.from), st.to);      // it has to move
    st.why = first(cat.standing.whys, st.why);
    sh.honour = first(cat.share.kinds, sh.honour);
    if (cat.share.tales.length) {
      sh.tale = first(cat.share.tales, sh.tale);
      sh.teller = first(cat.share.tellers, sh.teller || cat.share.tales.find(t => t.id === sh.tale).teller);
    } else sh.honour = "flag";                                                    // no Legend can earn one under these rules
    const ch = pick.chronicle, games = cat.chronicle.games;
    if (!games.some(g => g.id === ch.game)) ch.game = games.length ? games[0].id : "";
    if (!games.some(g => g.id === pick.finale.game)) pick.finale.game = games.length ? games[0].id : "";
    ch.poster = first(POSTERS, ch.poster);
    ch.start = first(STARTS, ch.start);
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

  function battleFields() {
    const b = pick.battle, c = cat.battle;
    const fleets = c.fleets.map(n => ({ id: n, name: n === 1 ? "1 ship" : `${n} ships` }));
    const ports = [{ id: "", name: "Any port" }].concat(c.ports);
    return select("enemy", "Enemy", options(c.enemies, b.enemy))
      + select("ship", "Class of ship", options(c.ships, b.ship))
      + select("fleet", "Fleet", options(fleets, b.fleet))
      + select("port", "Sailing for", options(ports, b.port))
      + `<p class="muted">No round clock runs here: the fight waits for each order.</p>`;
  }
  function deskFields() {
    const d = pick.desk, c = cat.desk;
    return select("port", "Port (and its officer)", options(c.ports, d.port)) + select("hold", "In the hold", options(c.holds, d.hold));
  }
  function robberyFields() {
    const r = pick.robbery, c = cat.robbery;
    return select("what", "Robbery", options(c.kinds, r.what)) + select("port", "Port", options(c.ports, r.port));
  }
  function commissionFields() {
    const mc = pick.commission, c = cat.commission;
    return select("slot", "Dilemma", options(c.slots, mc.slot)) + select("port", "Home port (and its Mayor)", options(c.ports, mc.port))
      + `<p class="muted">Replay stages it again, with fresh ports and prizes.</p>`;
  }
  function standingFields() {
    const st = pick.standing, c = cat.standing;
    return select("port", "Port (and its Mayor)", options(c.ports, st.port))
      + select("from", "Standing was", options(c.bands, st.from))
      + select("to", "Standing is now", options(c.bands.filter(b => b.id !== st.from), st.to))
      + select("why", "Why it moved", options(c.whys, st.why));
  }
  function shareFields() {
    const sh = pick.share, c = cat.share;
    const kinds = c.kinds.filter(k => k.id !== "legend" || c.tales.length);
    return select("honour", "Share", options(kinds, sh.honour))
      + (sh.honour === "legend" ? select("tale", "Legend", options(c.tales, sh.tale, t => t.title))
        + select("teller", "Storyteller", options(c.tellers, sh.teller)) : "");
  }

  function openingFields() {
    return `<p class="muted">The countdown every screen shows when the host presses Start.</p>`;
  }
  function finaleFields() {
    const games = cat.finale.games;
    if (!games.length) return `<p class="muted">No finished game is recorded here yet. The finale is read from a game whose books are closed.</p>`;
    return select("game", "Finished game", options(games, pick.finale.game))
      + `<p class="muted">The winner's reveal and the standings, as on the harbor board. The Certificate and the Chronicle follow for a seated Captain.</p>`;
  }

  function chronicleFields() {
    const ch = pick.chronicle, games = cat.chronicle.games;
    if (!games.length) return `<p class="muted">No finished game is recorded here yet. The Chronicle opens when a game's books are closed.</p>`;
    return select("game", "Finished game", options(games, ch.game))
      + select("poster", "Poster style", options(POSTERS, ch.poster))
      + select("start", "Open at", options(STARTS, ch.start))
      + `<p class="muted">Tap the painting for another one. Paint more in Media Library > Recipes.</p>`;
  }

  function controls() {
    const tab = (id, label) => `<button type="button" data-kind="${id}" class="${pick.kind === id ? "on" : ""}" aria-pressed="${pick.kind === id}">${label}</button>`;
    const check = (key, label) => `<label class="th-check"><input type="checkbox" data-th="${key}"${pick[key] ? " checked" : ""}> ${label}</label>`;
    const fields = { opening: openingFields, finale: finaleFields, battle: battleFields, desk: deskFields, jail: jailFields, legend: legendFields, storm: stormFields, promotion: promotionFields, robbery: robberyFields,
      commission: commissionFields, standing: standingFields, share: shareFields, chronicle: chronicleFields };
    const quiet = pick.kind === "chronicle", none = (quiet || pick.kind === "finale") && !cat.chronicle.games.length;
    const silent = quiet || ["standing", "opening", "finale"].includes(pick.kind);      // nothing in it is spoken
    return `<div class="th-tabs" role="group" aria-label="Kind of scene">${KINDS.map(([id, label]) => tab(id, label)).join("")}</div>
      ${fields[pick.kind]()}
      ${silent ? "" : check("voice", "Voices")}${check("family", "Family-friendly wording")}
      <button type="button" class="primary th-go" data-go="1"${none ? " disabled" : ""}>${onStage ? "Replay scene" : "Set the stage"}</button>
      ${quiet && !none ? `<a class="th-full" href="${esc(chronicleAddress(false))}" target="_blank" rel="noopener">Open the whole Chronicle in a new window</a>` : ""}`;
  }

  /* The picked game's Chronicle page: at the cover, or jumped to the poster on the stage when that is asked for. */
  function chronicleAddress(toPoster) {
    const ch = pick.chronicle, c = new URLSearchParams({ game: ch.game, theatre: "1" });
    if (ch.poster) c.set("poster", ch.poster);
    if (toPoster) c.set("open", "poster");
    if (pick.family) c.set("family", "1");
    return "/chronicle?" + c;
  }

  function sceneAddress() {
    if (pick.kind === "chronicle") return chronicleAddress(pick.chronicle.start === "poster");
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
    return `<li class="${l.shown || l.aloud ? "" : "waiting"}">
      <div class="th-line"><b>${esc(l.name || "Caption")}</b><p>${esc(l.text)}</p>
        <small>${l.key ? `<a href="/admin?wording=${encodeURIComponent(l.key)}#language" target="_blank" title="Open in Language &amp; Text">${esc(l.key)}</a>` : "No wording key"}
          <em class="th-${status[0]}">${status[1]}</em>${l.shown ? "" : l.aloud ? "<em>Heard, not shown</em>" : "<em>Not on screen yet</em>"}</small></div>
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
        into[key] = ["months", "chapter", "fleet", "from", "to"].includes(key) ? Number(e.target.value) : e.target.value;
        if (key === "tale" && pick.kind === "share") into.teller = "";
        else if (key === "tale") Object.assign(into, { chapter: 0, teller: "", flag: "", port: "" });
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
