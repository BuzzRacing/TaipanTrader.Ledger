/* The Harbour Master's Office: the admin's floor plan (rooms, pages and tabs), its side menu, page heads, setting
   search and the larger form fields. Pages built from settings are composed here from config.py's sections: a group
   named below is drawn on that page, and any group not named still appears on the page that owns its section, so a
   new setting shows up on its own. */
"use strict";

const OF = (() => {
  const ROOMS = [
    { id: "quarter", name: "The Quarterdeck", sub: "Tonight's game", keeper: "game", icon: "helm",
      pages: [["live", "The Watch"], ["houses", "Houses"], ["prices", "Price Book"], ["glass", "Weather Glass"], ["session", "Session"]] },
    { id: "signal", name: "The Signal Tower", sub: "The screens", keeper: "signal", icon: "lamp",
      pages: [["screens", "All screens"]] },
    { id: "articles", name: "The Articles", sub: "Rules of the game", keeper: "rules", icon: "scroll",
      pages: [["voyage", "The Voyage"], ["money", "Markets & Money"], ["trade", "Cargo & Ports"], ["fleet", "Fleet & Shipyard"],
              ["sea", "Sea & Storms"], ["pirates", "Pirates"], ["law", "The Law"], ["town", "Town & Fortune"], ["balance", "Balance Lab"]] },
    { id: "company", name: "The Company", sub: "Cast, voices & script", keeper: "company", icon: "mask",
      pages: [["cast", "Cast"], ["roles", "Leading Roles"], ["voices", "Voice Library"], ["clips", "Voice Clips"], ["language", "Script"],
              ["banks", "Dialogue Banks"], ["theatre", "Scene Theatre"], ["dreport", "Dialogue Results"]] },
    { id: "chart", name: "The Chart Room", sub: "Look & pictures", keeper: "identity", icon: "chart",
      pages: [["brand", "Name"], ["theme", "Look & Style"], ["graphics", "Picture Slots"], ["media", "Media Library"], ["videobench", "Video Test Bench"],
              ["artbible", "Art Bible"], ["coverage", "Content Coverage"]] },
    { id: "log", name: "The Log Room", sub: "Captains & records", keeper: "log", icon: "book",
      pages: [["captains", "Captains"], ["report", "Captain's Report"], ["certificate", "Certificates"], ["games", "Earlier Games"]] },
    { id: "ship", name: "The Shipwright", sub: "Backup & system", keeper: "system", icon: "anchor",
      pages: [["backup", "Backup & Access"], ["server", "Server & Records"]] },
  ];
  const KEEPERS = {
    game: ["Mrs. Evelyn Marlowe", "Registrar of the Merchant Houses"],
    identity: ["Mademoiselle Céleste Vautrin", "Bookkeeper of the House"],
    rules: ["Inspector Arabella Vane", "Customs Inspector"],
    system: ["Tang Wai-lin", "Master Shipwright"],
    signal: ["Her Worship the Mayor", "Keeper of the Harbour Watch"],
    company: ["Tilly Marsh", "Gazette Crier"],
    log: ["Roxana Cama", "First Mate of the Black Log"],
  };

  /* A tab's parts: "section:Group title start", "section:*" (all of it), "section#table path", "section#matrix",
     or "=Card title|path,path" for single settings gathered from anywhere. */
  const LEDGERS = {
    voyage: { intro: "How a game starts, how long it runs, how hard it is and the titles captains earn.", tabs: [
      ["start", "The voyage", ["game:Game", "game:Each player starts with"]],
      ["ranks", "Ratings & ranks", ["ratings:*"]] ] },
    money: { intro: "Prices, the dealers' purse, the bank, the moneylender and the news that moves a market.", tabs: [
      ["markets", "Markets", ["economy:Markets", "economy:Wild cargoes", "economy:The dealers' purse"]],
      ["bank", "Bank & lender", ["economy:Bank and moneylender"]],
      ["news", "Booms & bans", ["danger:Market news and bans", "danger:Crashes and booms"]] ] },
    trade: { intro: "What can be traded, where it is traded and what spoils on the way.", tabs: [
      ["cargo", "Cargo", ["goods#goods", "economy:Cargo tiers", "economy:Forbidden cargo", "game:Perishable cargo"]],
      ["ports", "Ports", ["ports#ports"]],
      ["prices", "Local prices", ["ports#matrix"]] ] },
    fleet: { intro: "What the shipyards sell and what a fleet costs to keep.", tabs: [
      ["ships", "Ships", ["ships#ships"]],
      ["names", "Ship names", ["ships:*"]],
      ["upkeep", "Fleet & wages", ["economy:Fleet and warehouse", "economy:Crew wages", "economy:Crippled escorts", "economy:Repairs", "game:Crew hides a share"]] ] },
    sea: { intro: "Storm odds for each sea and what storms do to a fleet.", tabs: [
      ["seas", "Seas & forecast", ["weather#regions", "weather:Forecast and storms", "weather:Distance"]],
      ["storms", "Storms & wrecks", ["weather:Storms: how bad", "weather:Storms: what each band", "weather:Storms: where", "game:Shipwreck"]] ] },
    pirates: { intro: "Attacks, battles and the pirate queen.", tabs: [
      ["attacks", "Attacks", ["danger:Pirates", "danger:Battles", "danger:The pirate queen"]],
      ["battle", "Sea battle", ["danger:Sea battle on screen"]],
      ["fights", "Matched fights", ["danger:Matched fights", "danger:They misjudge"]] ] },
    law: { intro: "Customs, the Port Authority, standing, jail and thieves.", tabs: [
      ["customs", "Customs", ["danger:Contraband and customs"]],
      ["authority", "Port Authority", ["economy:Port Authority: the rate", "economy:Port Authority: her odds", "economy:Port Authority: outcomes"]],
      ["standing", "Standing", ["economy:Standing: the five", "economy:Standing: caught", "economy:Standing: gains", "economy:Standing: what"]],
      ["jail", "Jail", ["game:Jail"]],
      ["robbery", "Robbery", ["economy:Street robbery", "economy:Warehouse robbery"]] ] },
    town: { intro: "The Mayor, harbour dues, great houses, the Registrar and the Legends.", tabs: [
      ["dues", "Harbour dues", ["economy:Harbour dues (", "economy:Harbour dues: the"]],
      ["estates", "Shares & houses", ["economy:Port shares", "economy:The last two shares", "economy:The great house", "economy:Prices and upkeep"]],
      ["mayor", "The Mayor", ["economy:The Mayor's commissions", "economy:The Mayor's Parlour"]],
      ["desks", "Counter & Registrar", ["economy:Under the Counter", "economy:The Registrar"]],
      ["legends", "Legends", ["legends:*"]] ] },
    roles: { intro: "Who plays the leading roles. Each character's face and voice are set on the Cast page.", tabs: [
      ["roles", "Leading roles", ["=Who plays whom|brand.lender_cast,brand.pirate_cast,rules.legend.teller"]] ] },
    brand: { intro: "The game's name and the names it gives its bank and its winner.", tabs: [
      ["name", "Name", ["brand:Name", "=Places and titles|brand.bank,brand.winner"]] ] },
    server: { intro: "What the server keeps, where everything lives, and the switches for testing.", tabs: [
      ["records", "Records", ["game:Records", "=For testing only|rules.legend.eager", "*server"]] ] },
  };
  /* single settings shown somewhere other than their own group */
  const MOVED = new Set(["rules.legend.eager"]);
  /* where a group that no page names ends up */
  const OWNER = { game: "voyage", ratings: "voyage", economy: "money", danger: "pirates", weather: "sea", goods: "trade", ports: "trade",
    ships: "fleet", legends: "town", brand: "brand" };
  /* old page addresses keep working */
  const ALIAS = { ratings: "voyage/ranks", game: "voyage", economy: "money", goods: "trade/cargo", ports: "trade/ports", ships: "fleet",
    weather: "sea", danger: "pirates", legends: "town/legends" };
  const SELF_SAVING = ["captains", "report", "media", "videobench", "coverage", "banks", "attention"];
  const LIVE_PAGES = ["live", "houses", "prices", "glass", "session", "games"];
  const EXTRA = ["attention"];

  let show = "";                    // ledger filter: "", "changed", "custom"

  const ICONS = {
    helm: '<circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="1.6"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M4.9 4.9l2.8 2.8M16.3 16.3l2.8 2.8M19.1 4.9l-2.8 2.8M7.7 16.3l-2.8 2.8"/>',
    lamp: '<path d="M9 3h6M10 3v3M14 3v3M7 6h10l-1.5 11h-7zM8 20h8M12 9.5c1.5 1.4 1.5 3.6 0 5-1.5-1.4-1.5-3.6 0-5z"/>',
    scroll: '<path d="M6 4h11a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6a2 2 0 0 0-2-2h3zM9 9h7M9 12.5h7M9 16h4"/>',
    mask: '<path d="M4 5c5 2 11 2 16 0v7c0 4.5-3.5 8-8 8s-8-3.5-8-8zM8 11h2.5M13.5 11H16M9 15c2 1.5 4 1.5 6 0"/>',
    chart: '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2zM9 4v14M15 6v14"/>',
    book: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 21V5M9 8h6M9 12h6"/>',
    anchor: '<circle cx="12" cy="5" r="2"/><path d="M12 7v14M8 11h8M4 14c0 4 3.5 7 8 7s8-3 8-7"/>',
  };
  const icon = name => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ""}</svg>`;

  const roomOf = page => ROOMS.find(r => r.pages.some(([id]) => id === page));
  const labelOf = page => page === "attention" ? "Needs Attention" : (roomOf(page)?.pages.find(([id]) => id === page)?.[1] || page);
  const known = page => EXTRA.includes(page) || !!roomOf(page);

  /* "#economy" -> ["money", ""], "#law/jail" -> ["law", "jail"] */
  function parse(hash) {
    let h = String(hash || "").replace(/^#/, "");
    if (h.startsWith("ab-")) return ["artbible", ""];
    const first = h.split("/")[0];
    if (ALIAS[first]) h = ALIAS[first];
    const [page, tab] = h.split("/");
    return [page || "live", tab || ""];
  }

  /* ------------------------------------------------------ composing -- */
  const trims = new Map();
  function trimmed(g) {           // the group without its moved settings; the same object each time it is asked for
    if (!trims.has(g)) trims.set(g, Object.assign({}, g, { fields: g.fields.filter(f => !MOVED.has(f.path)), whole: g }));
    return trims.get(g);
  }
  function groupsFor(spec) {
    const out = [];
    if (spec === "*server") return [{ server: true }];
    if (spec[0] === "=") {
      const [title, paths] = spec.slice(1).split("|");
      const fields = paths.split(",").map(p => FIELD[p]).filter(Boolean);
      return fields.length ? [{ group: { title, fields } }] : [];
    }
    const [, id, kind, rest] = spec.match(/^(\w+)([:#])(.*)$/);
    const sec = A.sections.find(s => s.id === id);
    if (!sec) return [];
    if (kind === "#") {
      if (rest === "matrix") return sec.matrix ? [{ matrix: sec.matrix, sec }] : [];
      return (sec.tables || []).filter(t => t.path === rest).map(table => ({ table, sec }));
    }
    const groups = (sec.groups || []).map(g => g.fields.some(f => MOVED.has(f.path)) ? trimmed(g) : g);
    if (rest === "*") {
      groups.filter(g => g.fields.length).forEach(group => out.push({ group, sec }));
      (sec.tables || []).forEach(table => out.push({ table, sec }));
      return out;
    }
    /* an exact title wins over "starts with", so "Game" is not also "Game ..." */
    const exact = groups.filter(g => g.title === rest);
    (exact.length ? exact : groups.filter(g => g.title.startsWith(rest))).forEach(group => out.push({ group, sec }));
    return out;
  }

  let cache = null, cacheFor = null;
  function composed() {
    if (cache && cacheFor === A) return cache;
    cacheFor = A;
    cache = {};
    const used = new Set(), claimed = new Set();
    Object.entries(LEDGERS).forEach(([page, L]) => {
      cache[page] = L.tabs.map(([id, label, specs]) => {
        const parts = specs.flatMap(groupsFor);
        parts.forEach(p => {
          if (p.group) { used.add(p.group.whole || p.group); p.group.fields.forEach(f => claimed.add(f.path)); }
          if (p.table) used.add(p.table);
          if (p.matrix) used.add(p.matrix);
        });
        return { id, label, parts };
      });
    });
    A.sections.forEach(sec => {
      const page = OWNER[sec.id];
      if (!page) return;
      (sec.groups || []).filter(g => !used.has(g) && g.fields.some(f => !claimed.has(f.path)))
        .forEach(group => cache[page][0].parts.push({ group: Object.assign({}, group, { fields: group.fields.filter(f => !claimed.has(f.path)) }), sec }));
      (sec.tables || []).filter(t => !used.has(t)).forEach(table => cache[page][0].parts.push({ table, sec }));
      if (sec.matrix && !used.has(sec.matrix)) cache[page][0].parts.push({ matrix: sec.matrix, sec });
    });
    return cache;
  }
  const pathsOf = tab => tab.parts.flatMap(p => p.group ? p.group.fields.map(f => f.path) : p.table ? [p.table.path] : p.matrix ? [p.matrix.path] : []);
  const isLedger = page => !!LEDGERS[page];
  function tabOf(page, id) { const tabs = composed()[page]; return tabs.find(t => t.id === id) || tabs[0]; }

  function changedPaths(paths) {
    const saved = JSON.parse(SAVED);
    return paths.filter(p => !same(get(CFG, p), get(saved, p)));
  }
  function pageChanged(page) {
    if (!CFG) return false;
    if (isLedger(page)) return changedPaths(composed()[page].flatMap(pathsOf)).length > 0;
    return sectionChanged(page);
  }

  /* ------------------------------------------------------ page head -- */
  function head(title, intro, right, more) {
    const room = roomOf(section);
    let tabs = [];
    if (isLedger(section) && A) {
      const now = tabOf(section, subtab).id, ts = composed()[section];
      if (ts.length > 1) tabs = ts.map(t => [section + "/" + t.id, t.label, t.id === now, changedPaths(pathsOf(t)).length]);
    } else if (room && room.id === "quarter") tabs = room.pages.map(([id, label]) => [id, label, id === section, 0]);
    const own = more && more.tabs;                 // a page's own tabs, as ready-made .ftab buttons
    return `<header class="roomhead"><div class="rh-name"><h1>${esc(title)}</h1><p>${esc(room ? room.name : "Dispatches")}</p></div>
      ${own ? `<nav class="ftabs" aria-label="${esc(title)} tabs">${own}</nav>` : ""}
      ${tabs.length ? `<nav class="ftabs" aria-label="${esc(title)} tabs">${tabs.map(([to, label, on, dirty]) =>
        `<a href="#${to}" data-vtab="${to}" class="ftab${on ? " on" : ""}"${on ? ' aria-current="page"' : ""}>${esc(label)}${dirty ? '<i aria-label="Unsaved changes"></i>' : ""}</a>`).join("")}</nav>` : ""}
      ${right ? `<div class="rh-right">${right}</div>` : ""}</header>` +
      (intro ? `<p class="intro">${esc(intro)}</p>` : "") +
      (errors.length ? `<section class="card errors"><h2>Not saved: these need fixing</h2><ul>${errors.map(e => "<li>" + esc(e) + "</li>").join("")}</ul></section>` : "");
  }

  /* ------------------------------------------------------ the menu --- */
  let openRoom = "";
  const narrow = window.matchMedia("(max-width: 860px)");
  narrow.addEventListener("change", () => drawNav());
  function drawNav() {
    const box = document.getElementById("rooms");
    if (!box) return;
    const here = roomOf(section);
    if (here && drawNav.last !== section) openRoom = here.id;
    drawNav.last = section;
    const focused = box.contains(document.activeElement) ? document.activeElement.dataset : null;
    box.innerHTML = ROOMS.map(r => {
      const open = openRoom === r.id, active = here === r, single = r.pages.length === 1;
      const dirty = CFG && r.pages.some(([id]) => pageChanged(id));
      const top = single
        ? `<a href="#${r.pages[0][0]}" data-nav="${r.pages[0][0]}" class="drawer${active ? " on" : ""}"${active ? ' aria-current="page"' : ""}>`
        : `<button type="button" data-room="${r.id}" class="drawer${active ? " on" : ""}" aria-expanded="${open}">`;
      return top + `${icon(r.icon)}<span><b>${esc(r.name)}</b><small>${esc(r.sub)}</small></span>${dirty ? '<i aria-label="Unsaved changes"></i>' : ""}${single ? "</a>" : "</button>"}` +
        (open && !single ? `<div class="pages">${r.pages.map(([id, label]) =>
          `<a href="#${id}" data-nav="${id}"${id === section ? ' class="on" aria-current="page"' : ""}><span>${esc(label)}</span>${CFG && pageChanged(id) ? '<i aria-label="Unsaved changes"></i>' : ""}</a>`).join("")}</div>` : "");
    }).join("");
    const strip = box.querySelector(".pages");
    document.getElementById("roompages").replaceChildren(...(strip && narrow.matches ? [strip] : []));
    if (focused && (focused.nav || focused.room)) {
      box.querySelector(focused.nav ? `[data-nav="${CSS.escape(focused.nav)}"]` : `[data-room="${CSS.escape(focused.room)}"]`)?.focus({ preventScroll: true });
    }
    const waiting = SeaTraderAttention.count(), badge = document.getElementById("dispcount");
    if (badge) { badge.textContent = waiting; badge.hidden = !waiting; }
    document.getElementById("dispatches")?.classList.toggle("on", section === "attention");
    keeper();
  }
  function toggleRoom(id) { openRoom = openRoom === id ? "" : id; drawNav(); }

  let wallpapers = [], wallpaperRead = 0, wallpaperLoading = false;
  function useWallpapers(lib) {
    wallpapers = (lib.items || []).filter(i => i.kind === "scene" && i.type === "image" && i.enabled && !i.missing && !i.nsfw
      && (i.roles || []).includes("background") && (i.tags || []).includes("admin-wallpaper"));
    paintWallpaper();
  }
  function paintWallpaper() {
    const who = document.body.dataset.keeper;
    const pool = wallpapers.filter(i => i.subject === "admin_" + who && (i.tags || []).includes("admin-" + who));
    const pick = pool.find(i => i.primary) || pool[0];
    const wall = document.getElementById("backdrop");
    if (!wall) return;
    if (pick && /^\/(media|uploads|assets)\/[A-Za-z0-9._/-]+$/.test(pick.url)) {
      wall.style.setProperty("--keeper-art", `url("${pick.url}")`);
      wall.style.setProperty("--keeper-pos", "77% 12%");
      wall.style.right = "0px";
    } else {
      wall.style.removeProperty("--keeper-art");
      wall.style.removeProperty("--keeper-pos");
      wall.style.removeProperty("right");
    }
  }
  async function readWallpapers() {
    if (wallpaperLoading || Date.now() - wallpaperRead < 5000) return;
    wallpaperLoading = true;
    try {
      const res = await api("media/library");
      if (res.ok) { wallpaperRead = Date.now(); useWallpapers(res); }
      else console.warn("Admin wallpapers:", res.error || "Could not read the media library.");
    } finally { wallpaperLoading = false; }
  }
  function keeper() {
    const room = roomOf(section), who = room ? room.keeper : "game";
    document.body.dataset.keeper = who;
    document.body.dataset.page = section;
    paintWallpaper();
    readWallpapers();
    const credit = document.getElementById("keepercredit");
    if (credit) credit.innerHTML = `<b>${esc(KEEPERS[who][0])}</b><span>${esc(KEEPERS[who][1])}</span>`;
  }

  /* ------------------------------------------------------ fields ----- */
  const isNum = f => ["int", "num", "pct"].includes(f.type);
  function stepFor(input) {
    const fixed = Number(input.dataset.nudge);
    if (fixed > 0) return fixed;
    const text = String(input.value), dot = text.indexOf(".");
    return dot < 0 ? 1 : Math.pow(10, -(text.length - dot - 1));
  }
  function numberField(f, v) {
    const pct = f.type === "pct";
    const scale = x => pct ? Math.round(x * 1e6) / 1e4 : x;
    const min = f.min != null ? scale(f.min) : null, max = f.max != null ? scale(f.max) : null;
    const value = pct ? fmtPct(v) : v;
    const nudge = f.type === "int" ? 1 : (!pct && f.step) ? f.step : "";
    const range = min != null && max != null && max > min && max - min <= 1000;
    const fine = nudge || (max - min <= 20 ? 0.05 : max - min <= 100 ? 0.5 : 1);
    const d = scale(get(A.defaults, f.path));
    const at = x => Math.max(0, Math.min(100, (x - min) / (max - min) * 100));
    return (range ? `<span class="sld" style="--d:${at(d)}%"><input type="range" data-slide="${esc(f.path)}" min="${min}" max="${max}" step="${fine}" value="${esc(value)}" style="--v:${at(value)}%" tabindex="-1" aria-label="${esc(f.label)} slider"><i></i></span>` : "") +
      `<span class="fld num"><button type="button" data-step="-1" aria-label="Less">−</button>
        <input type="number" data-path="${esc(f.path)}" value="${esc(value)}" step="${f.type === "int" ? 1 : "any"}" data-nudge="${nudge}"${min != null ? ` min="${min}"` : ""}${max != null ? ` max="${max}"` : ""} aria-label="${esc(f.label)}">
        ${pct ? "<em>%</em>" : ""}<button type="button" data-step="1" aria-label="More">+</button></span>`;
  }
  function segField(f, v, options) {
    return `<span class="seg" role="radiogroup" aria-label="${esc(f.label)}">${options.map(o =>
      `<button type="button" role="radio" data-seg="${esc(o[0])}" aria-checked="${o[0] === v}">${esc(o[1])}</button>`).join("")}
      <select data-path="${esc(f.path)}" hidden>${options.map(o => `<option value="${esc(o[0])}"${o[0] === v ? " selected" : ""}>${esc(o[1])}</option>`).join("")}</select></span>`;
  }
  /* Content rating: the one family-friendly switch. It applies at once, so it has no default or reset of its own. */
  function familyRow(f) {
    const v = get(CFG, f.path);
    return `<div class="f frow" data-f="${f.path}"><div class="fl"><label>${esc(f.label)}</label>${f.help ? `<small>${esc(f.help)}</small>` : ""}
        <small><b>Takes effect at once</b>, on every screen, without Save &amp; apply.</small></div>
      <div class="fc"><span class="seg" role="radiogroup" aria-label="${esc(f.label)}">${f.options.map(o =>
        `<button type="button" role="radio" data-family="${o[0] === "family" ? "1" : "0"}" aria-checked="${o[0] === v}">${esc(o[1])}</button>`).join("")}</span></div>
      <span class="fd">Applies at once</span></div>`;
  }
  function row(f) {
    if (f.path === "content.rating") return familyRow(f);
    const v = get(CFG, f.path), d = get(A.defaults, f.path);
    const wide = ["code", "lines", "colorlist"].includes(f.type);
    let body;
    if (isNum(f)) body = numberField(f, v);
    else if (f.type === "select" && optionsFor(f).length >= 2 && optionsFor(f).length <= 4 && optionsFor(f).map(o => o[1]).join("").length <= 48) body = segField(f, v, optionsFor(f));
    else body = control(f, v, `data-path="${f.path}" aria-label="${esc(f.label)}"`);
    const was = f.type === "select" ? (optionsFor(f).find(o => o[0] === d) || [0, d])[1] : showDefault(f, d);
    return `<div class="f frow${wide ? " wide" : ""}${same(v, d) ? "" : " mod"}" data-f="${f.path}">
      <div class="fl"><label>${esc(f.label)}</label>${f.help ? `<small>${esc(f.help)}</small>` : ""}</div>
      <div class="fc">${body}</div>
      <span class="fd" title="${esc(was)}">Default ${esc(String(was).slice(0, 18))}</span>
      <button type="button" class="reset" data-reset="${f.path}" title="Back to the default: ${esc(was)}">↺ back to ${esc(String(was).slice(0, 18))}</button></div>`;
  }

  /* ------------------------------------------------------ ledger page - */
  function ledger(page) {
    const L = LEDGERS[page], tab = tabOf(page, subtab), paths = pathsOf(tab);
    const saved = JSON.parse(SAVED);
    const keep = p => show === "changed" ? !same(get(CFG, p), get(saved, p)) : show === "custom" ? !same(get(CFG, p), get(A.defaults, p)) : true;
    const toc = [];
    const cards = tab.parts.map((p, i) => {
      const id = "part-" + i;
      let title = "", html = "", count = "";
      if (p.group) {
        const fields = p.group.fields.filter(f => keep(f.path));
        if (!fields.length) return "";
        title = p.group.title; count = p.group.fields.length;
        html = `<section class="card ledgercard" id="${id}"><h2>${esc(title)}<small>${count} setting${count === 1 ? "" : "s"}</small></h2>${fields.map(row).join("")}</section>`;
      } else if (p.table) {
        if (!keep(p.table.path)) return "";
        title = p.table.title; html = `<div id="${id}">${tableHtml(p.table)}</div>`;
      } else if (p.matrix) {
        if (!keep(p.matrix.path)) return "";
        title = p.matrix.title; html = `<div id="${id}">${matrixHtml(p.matrix)}</div>`;
      } else if (p.server) { title = "Server"; html = `<div id="${id}">${serverCard()}</div>`; }
      toc.push([id, title, count]);
      return html;
    }).join("");
    const nChanged = changedPaths(paths).length, nCustom = paths.filter(p => !same(get(CFG, p), get(A.defaults, p))).length;
    const chip = (k, label) => `<button type="button" class="chipbtn${show === k ? " on" : ""}" data-show="${k}">${label}</button>`;
    const tables = tab.parts.some(p => p.table || p.matrix);
    const aside = `<aside class="ledger-aside"><div class="window" aria-hidden="true"></div>
      <section class="card"><h3>Show</h3><div class="chips">${chip("", "All")}${chip("changed", "Unsaved " + nChanged)}${chip("custom", "Not default " + nCustom)}</div></section>
      ${toc.length > 1 ? `<section class="card"><h3>On this tab</h3><ol>${toc.map(([id, title, count]) =>
        `<li><button type="button" data-jump="${id}"><span>${esc(String(title).replace(/\s*\(.*\)$/, ""))}</span><em>${count}</em></button></li>`).join("")}</ol></section>` : ""}
      <button type="button" class="confirm danger" data-resettab="1">Reset this tab to defaults</button></aside>`;
    const preview = "";
    return head(labelOf(page), L.intro) +
      `<div class="ledger${tables ? " has-tables" : ""}"><div class="ledger-main">${cards || '<section class="card"><p class="muted">Nothing on this tab matches that filter.</p></section>'}${preview}</div>${aside}</div>`;
  }
  const tabPaths = () => pathsOf(tabOf(section, subtab)).filter(p => p !== "content.rating");

  /* ------------------------------------------------------ search ----- */
  function index() {
    const out = [];
    ROOMS.forEach(r => r.pages.forEach(([id, label]) => out.push({ to: id, label, where: r.name })));
    out.push({ to: "attention", label: "Needs Attention", where: "Dispatches" });
    if (A) Object.keys(LEDGERS).forEach(page => composed()[page].forEach(t => t.parts.forEach(p => {
      const where = labelOf(page) + " · " + t.label;
      if (p.group) p.group.fields.forEach(f => out.push({ to: page + "/" + t.id, label: f.label, where: where + " · " + p.group.title, path: f.path, more: (f.help || "") + " " + p.group.title }));
      if (p.table) out.push({ to: page + "/" + t.id, label: p.table.title, where, more: p.table.columns.map(c => c.label).join(" ") });
      if (p.matrix) out.push({ to: page + "/" + t.id, label: p.matrix.title, where });
    })));
    if (A) ["theme"].forEach(id => (A.sections.find(s => s.id === id)?.groups || []).forEach(g => g.fields.forEach(f =>
      out.push({ to: id, label: f.label, where: "Look & Style · " + g.title, path: f.path }))));
    return out;
  }
  let found = [];
  function search(q) {
    const box = document.getElementById("findlist");
    const words = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) { box.hidden = true; return; }
    found = index().map(it => {
      const label = it.label.toLowerCase(), all = (label + " " + it.where + " " + (it.more || "") + " " + (it.path || "")).toLowerCase();
      if (!words.every(w => all.includes(w))) return null;
      return [words.every(w => label.includes(w)) ? (it.path ? 1 : 0) : 2, it];
    }).filter(Boolean).sort((a, b) => a[0] - b[0]).slice(0, 14).map(x => x[1]);
    box.innerHTML = found.map((it, i) => `<button type="button" data-found="${i}"><b>${esc(it.label)}</b><small>${esc(it.where)}</small></button>`).join("")
      || "<p>Nothing by that name.</p>";
    box.hidden = false;
  }
  function openFound(i) {
    const it = found[i];
    if (!it) return;
    document.getElementById("find").value = "";
    document.getElementById("findlist").hidden = true;
    show = "";
    go(it.to);
    if (!it.path) return;
    const el = document.querySelector(`#main [data-f="${CSS.escape(it.path)}"]`);
    if (!el) return;
    el.scrollIntoView({ block: "center" });
    el.classList.add("found");
    setTimeout(() => el.classList.remove("found"), 2600);
    el.querySelector("input:not([type=range]), select, textarea, button")?.focus({ preventScroll: true });
  }

  /* ------------------------------------------------------ events ----- */
  function paintSlider(r) { r.style.setProperty("--v", ((r.value - r.min) / (r.max - r.min) * 100) + "%"); }
  function wire() {
    const m = document.getElementById("main");
    m.addEventListener("click", e => {
      const b = e.target.closest("button");
      if (!b) return;
      const d = b.dataset;
      if (d.family !== undefined) {
        if (b.getAttribute("aria-checked") === "true") return;
        b.disabled = true;
        SeaTraderMedia.setFamily(d.family === "1").then(ok => { if (ok) { refreshDirty(); draw(); } else b.disabled = false; });
      } else if (d.step) {
        const input = b.parentNode.querySelector("input");
        const by = stepFor(input), places = (String(by).split(".")[1] || "").length;
        let n = (Number(input.value) || 0) + Number(d.step) * by;
        n = Number(n.toFixed(Math.max(places, (String(input.value).split(".")[1] || "").length)));
        if (input.min !== "") n = Math.max(Number(input.min), n);
        if (input.max !== "") n = Math.min(Number(input.max), n);
        input.value = n;
        input.dispatchEvent(new Event("input", { bubbles: true }));
      } else if (d.seg !== undefined) {
        const seg = b.parentNode, sel = seg.querySelector("select");
        sel.value = d.seg;
        seg.querySelectorAll("[data-seg]").forEach(o => o.setAttribute("aria-checked", String(o === b)));
        sel.dispatchEvent(new Event("change", { bubbles: true }));
      } else if (d.show !== undefined) { show = d.show; draw(); }
      else if (d.jump) document.getElementById(d.jump)?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    m.addEventListener("input", e => {
      const el = e.target;
      if (el.dataset.slide) {
        paintSlider(el);
        const input = el.closest(".fc").querySelector("input[data-path]");
        input.value = el.value;
        input.dispatchEvent(new Event("input", { bubbles: true }));
      } else if (el.type === "number" && el.dataset.path) {
        const r = el.closest(".fc")?.querySelector("input[type=range]");
        if (r && el.value !== "") { r.value = el.value; paintSlider(r); }
      }
    });
    document.getElementById("nav").addEventListener("click", e => {
      const room = e.target.closest("[data-room]");
      if (room) return toggleRoom(room.dataset.room);
      const hit = e.target.closest("[data-found]");
      if (hit) openFound(+hit.dataset.found);
    });
    const find = document.getElementById("find");
    find.addEventListener("input", () => search(find.value));
    find.addEventListener("keydown", e => {
      if (e.key === "Enter") openFound(0);
      if (e.key === "Escape") { find.value = ""; search(""); find.blur(); }
    });
    window.addEventListener("keydown", e => {
      if (e.key === "/" && !e.ctrlKey && !e.metaKey && !e.target.matches("input, textarea, select, [contenteditable=true]")) { e.preventDefault(); find.focus(); }
    });
    document.addEventListener("click", e => { if (!e.target.closest("#nav .find")) document.getElementById("findlist").hidden = true; });
  }

  return { ROOMS, LIVE_PAGES, SELF_SAVING, parse, known, roomOf, labelOf, isLedger, pageChanged, head, drawNav, ledger, tabPaths, wire, row, useWallpapers,
    resetShow() { show = ""; } };
})();
