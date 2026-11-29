"use strict";

/* Scene Theatre stage: the line list. It keeps one row for every line of the scene (the ones the server names and
   the captions the story screens draw from their own banks), notes which pictures were on screen with each, and
   hands the list to the Command Center (theatre-admin.js), which shows it with links to the wording and the art. */
const TheatreLines = (() => {
  /* Where each story screen puts its words. */
  const SCREENS = {
    "#jail-screen": ".sf-cap, .jl-say, .sf-rline p, .sf-rcargo li span, .sf-rreason",
    ".jl-dialog": ".sf-rline p, .sf-rreason, .jl-lead, .sf-note",
    "#legend-screen": ".lg-line, .lg-road > span:not([class]), .lg-ending-text",
    "#storm-screen": ".st-say, .st-line p, .sf-rreason, .st-notes li span, .st-net span",
    ".st-banner": ".st-bsay",
    "#promo-screen": ".sf-cap, .pm-say span, .pm-c-note p, .pm-c-cite, .pm-c-key small, .pm-c-order",
    "#robbery-screen": ".rb-quote p, .rb-reason, .rb-tip, .rb-cargo li.none span",
    "#mayor-commission-screen": ".mcn-quote p, .mcn-tip",
    "#standing-screen": "#st-title, .st-why, .st-effect",
    "#seafight": ".sf-cap, .sf-tell, .sf-rline p, .sf-rreason",
    ".cx-desk": ".cx-say > div, .cx-tip-say, [data-cx=tell], [data-cx=warn]",
    ".ceremony": ".place, .cue, .winner > p, .lg-win-epithet, .ledger h2, .story-facts li, .ledger section > p",
  };
  const WORDING = /^(jail|legend|storm|promo|freed|plea|fleet\.promotion|m\.promote|l|rob|mcn|band|battle|customs|ceremony|fin)[._]/;
  const SETTLE_MS = 1000;       // pictures are noted once the last screen's have faded out
  const rows = [];
  let library = new Map(), patterns = null, sent = "";

  const norm = s => String(s || "").replace(/<[^>]*>/g, "").replace(/[“”"]/g, "").replace(/\s+/g, " ").trim()
    .replace(/^powder: /i, "").toLowerCase();

  /* The wording key whose line reads as this text: the most exact of the stories' lines that fits. */
  function keyOf(text) {
    if (!patterns) {
      patterns = Object.keys(T).filter(k => WORDING.test(k) && typeof T[k] === "string").map(k => {
        const parts = norm(T[k]).split(/\{\w+\}/);
        const exact = parts.join("").length;
        return exact < 8 ? null : { k, exact, rx: new RegExp("^" + parts.map(p => p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join(".*?") + "$") };
      }).filter(Boolean).sort((a, b) => b.exact - a.exact);
    }
    const hit = patterns.find(p => p.rx.test(text));
    return hit ? hit.k : "";
  }

  const find = (key, text) => rows.find(r => r.norm === text) || (key && rows.find(r => r.key === key));

  /* The server's lines for the state just taken. */
  function take(list) {
    (list || []).forEach(l => {
      const text = norm(l.text);
      let row = find(l.key, text);
      if (!row) rows.push(row = { norm: text, key: l.key || keyOf(text), text: l.text, pictures: [], shown: false });
      Object.assign(row, { key: l.key || row.key, name: l.name || row.name, voiced: !!l.clip, recorded: !!l.recorded, aloud: !!l.aloud });
    });
    send();
  }

  function setLibrary(media) {
    library = new Map();
    Object.entries((media && media.items) || {}).forEach(([kind, subjects]) =>
      Object.entries(subjects).forEach(([subject, items]) =>
        items.forEach(i => library.set(i.u, { id: i.id, u: i.u, still: i.t === "video" ? i.po || "" : i.u, kind, subject, video: i.t === "video" }))));
  }

  function picturesOn(root) {
    const urls = Array.from(root.querySelectorAll("img, video")).filter(el => el.checkVisibility()
      && !(el.closest(".sf-pic") && !el.closest(".sf-pic.on"))).map(el => el.getAttribute("src"));
    root.querySelectorAll('[style*="background-image"]').forEach(el => {
      const m = /url\(["']?([^"')]+)/.exec(el.style.backgroundImage);
      if (m) urls.push(m[1]);
    });
    return urls.map(u => library.get(u) || (/^\/(media|uploads)\//.test(u || "") ? { id: "", u, still: u, kind: "", subject: "" } : null))
      .filter(Boolean);
  }

  const words = el => {
    if (!el.matches(".jl-say, .cx-say > div")) return el.textContent;
    const copy = el.cloneNode(true);                 // the speaker's name is not part of her line
    copy.querySelectorAll("b, .cl-reader").forEach(b => b.remove());
    return copy.textContent;
  };

  function scan() {
    Object.entries(SCREENS).forEach(([screen, selector]) => {
      const root = document.querySelector(screen);
      if (!root) return;
      let pictures = null;
      root.querySelectorAll(selector).forEach(el => {
        if (!el.checkVisibility()) return;
        const text = norm(words(el));
        if (text.length < 8) return;
        let row = find("", text);
        if (!row) {
          const key = keyOf(text);
          if (!key) return;                          // a figure or a label, not a line of the story
          row = find(key, text);
          if (!row) rows.push(row = { norm: text, key, text: words(el).trim(), pictures: [], shown: false });
        }
        if (!row.shown) Object.assign(row, { shown: true, since: Date.now() });
        pictures = pictures || picturesOn(root);
        if (Date.now() - row.since >= SETTLE_MS || !row.pictures.length) {
          if (Date.now() - row.since < SETTLE_MS) row.early = true;
          else if (row.early) { row.pictures = []; row.early = false; }
          pictures.forEach(p => { if (!row.pictures.some(x => x.u === p.u)) row.pictures.push(p); });
        }
      });
    });
    send();
  }

  function send() {
    const lines = rows.map(r => ({ key: r.key, text: r.text, name: r.name || "", voiced: !!r.voiced,
      recorded: !!r.recorded, shown: r.shown, aloud: !!r.aloud, pictures: r.pictures }));
    const now = JSON.stringify(lines);
    if (now === sent || window.parent === window) return;
    sent = now;
    window.parent.postMessage({ theatre: "lines", lines }, location.origin);
  }

  function start(media) {
    setLibrary(media);
    send();
    setInterval(scan, 400);
  }

  return { start, take };
})();
