"use strict";

/* THE CAPTAIN'S MANUAL (/Manual, 21 Nov 2026). A leather-bound book with one image tab per major part of the
   game. Left page: the chapter's persona large against the page's left edge, faded into the paper, a line from
   her bank beside her face, then how it works, how to win and what to watch for; the Market chapter ends with a
   trading card for every cargo. Right page: the practice bench, in the Captain's screen's own look (deck.css), where all of a
   chapter's practice happens with the persona large beside it (the Market's is the purse lesson, lesson.js; the
   others are filled in chapter by chapter).

   - Anyone can open it. A captain with a seat (the token the game screen keeps) also gets their name, their
     own row in the rank table, and the personas' voices (manual_feed).
   - /manual/purse opens straight at the Market chapter.
   - All wording ("man.*") comes from /api/info like the rest of the game, so Admin > Language & Text edits it
     and a Family-friendly screen gets the family wording. Nothing is hard-coded here.
   - Voice is the player's own switch (default off). When it is on, opening a chapter or pressing "Another
     line" asks the server for that one line's clip and plays it through the game's Voice module, so a line is
     only recorded when somebody wants to hear it.
   - Persona pictures come from the Media Library (Media.speaker, tagged "help" first), else her cast portrait
     or profile clip (Media.fallback), else her initials.
   - A change of rating, settings or pictures redraws the open book (watch). */
const KEY_VOICE = "seatrader_manual_voice";
const KEY_CHAPTER = "seatrader_manual_chapter";
const M = {
  token: store("seatrader_token") || "",
  info: null, cast: {}, book: null, chapter: "cover",
  voiceOn: store(KEY_VOICE) === "1", voiceReady: false,
  bag: {}, said: "", saidKey: "", loading: 0, card: "",
};
const app = document.getElementById("app");
const famQ = () => (screenFamily() ? "&family=1" : "");

function gate(message) {
  app.innerHTML = `<div class="mn-gate"><div><h1>${esc(t("man.title"))}</h1><p>${esc(message)}</p>
    <a class="mn-btn" href="/">${esc(t("man.back"))}</a></div></div>`;
}

function monogram(name) {
  return String(name || "?").replace(/[“”"']/g, "").split(/\s+/).filter(Boolean).slice(0, 2).map(w => w[0]).join("").toUpperCase();
}

/* A persona's face: her "help" picture, else any picture of her, else her cast portrait or clip, else initials. */
function face(cid, cls) {
  const c = M.cast[cid] || {};
  let html = "";
  try { html = (typeof Media !== "undefined" && Media.speaker) ? (Media.speaker(cid, cls, "help") || "") : ""; } catch (e) { html = ""; }
  if (!html && typeof Media !== "undefined") html = Media.fallback(c, cls);
  return html || `<i>${esc(monogram(c.name))}</i>`;
}

/* THE TUTOR'S PICTURES: a persona flush right on the right-hand page, fading into the words on the left, her
   name in white at the bottom (as in the Captain's log), from every picture and clip she has in the Media
   Library that this screen may show (a Family-friendly screen is sent no NSFW ones). A new step, or a tap on
   the picture, brings another; none repeats until all have been shown. The library's own rule holds: when she
   has clips, only clips are picked (media.js). */
const Tutor = (() => {
  const shown = {}, now = {};      // cast key -> ids already shown / {step, item}
  const library = cid => {
    const all = (typeof Media !== "undefined") ? Media.items("persona", cid, "", true) : [];
    const clips = all.filter(i => i.t === "video");
    return clips.length ? clips : all;
  };
  function pick(cid, mood) {
    const all = library(cid);
    if (!all.length) return null;
    const last = now[cid] && now[cid].item && now[cid].item.id;
    let left = all.filter(i => !(shown[cid] || []).includes(i.id));
    if (!left.length) { shown[cid] = []; left = all.filter(i => all.length < 2 || i.id !== last); }
    const fitting = left.filter(i => i.r.includes(mood));
    const item = Media.pickFace(fitting.length ? fitting : left, cid);
    shown[cid] = (shown[cid] || []).concat(item.id);
    return item;
  }
  function art(cid) {
    const item = now[cid].item;
    if (item) return Media.faceMarkup(item, "tu-art");
    const c = M.cast[cid] || {};
    return (typeof Media !== "undefined" && Media.fallback(c, "tu-art")) || `<i>${esc(monogram(c.name))}</i>`;
  }
  return {
    /* The card: words (escaped markup) on the left, her picture behind and to the right. */
    panel(cid, step, mood, words) {
      const had = now[cid];
      if (!had || had.step !== step || !had.item || !library(cid).some(i => i.id === had.item.id)) now[cid] = { step, item: pick(cid, mood) };
      const c = M.cast[cid] || {};
      return `<section class="card tu">
        <button type="button" class="tu-pic" data-picture="${esc(cid)}" aria-label="${te("man.picture")}">${art(cid)}</button>
        <div class="tu-words">${words}</div>
        <p class="tu-name"><b>${esc(c.name || "")}</b>${c.title ? `<span>${esc(c.title)}</span>` : ""}</p></section>`;
    },
    another(button) {
      const cid = button.dataset.picture;
      if (!now[cid]) return;
      now[cid].item = pick(cid, "");
      button.innerHTML = art(cid);
    },
    /* A cargo's picture: as the Market row shows it, or under another class where it is shown large. */
    cargo(good, cls) {
      const plain = (((M.info || {}).data || {}).graphics || {}).goods || {};
      return typeof Media !== "undefined" ? Media.html("cargo", good, "icon", cls || "gicon", plain[good]) : "";
    },
  };
})();
app.addEventListener("click", e => { const b = e.target.closest("[data-picture]"); if (b) Tutor.another(b); });
app.addEventListener("lesson-next", () => {
  const chapters=M.book.chapters, index=chapters.findIndex(c=>c.id===M.chapter);
  if(index>=0 && chapters[index+1]) open(chapters[index+1].id);
});

/* The next line of a bank: shuffled, and none repeats until all have been heard. */
function pick(ch, moment) {
  const keys = (ch.bank && ch.bank[moment]) || [];
  if (!keys.length) return "";
  const id = ch.id + ":" + moment;
  let bag = M.bag[id];
  if (!bag || !bag.length) {
    bag = keys.slice();
    for (let i = bag.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [bag[i], bag[j]] = [bag[j], bag[i]]; }
    if (bag.length > 1 && bag[bag.length - 1] === M.saidKey) bag.unshift(bag.pop());   // never the line just heard, first
  }
  M.bag[id] = bag;
  return bag.pop();
}

function chapter() { return (M.book.chapters || []).find(c => c.id === M.chapter) || M.book.chapters[0]; }

function voiceUsable() {
  const v = M.info && M.info.voice;
  return !!(v && v.enabled);
}

function note(key) {
  const el = document.getElementById("mn-vnote");
  if (el) { el.textContent = t(key); el.hidden = false; }
}

/* Play one line, if the player has voices on and the table has voice switched on. A device whose voices are
   muted stays muted; the page says so. */
async function hear(key) {
  if (!M.voiceOn || !key || !voiceUsable()) return;
  if (!M.book.seated) { note("man.e_seat"); return; }
  if (Voice.muted()) { note("man.voice_muted"); return; }
  const run = M.loading;
  try {
    const r = await (await fetch("/api/manual/say?token=" + encodeURIComponent(M.token) + "&key=" + encodeURIComponent(key) + famQ())).json();
    if (run === M.loading && r && r.ok && r.item) Voice.say([r.item], { group: "manual", replace: "manual", front: true });
  } catch (e) { console.warn("Manual voice line failed", key, e); }   // the line stays on the page as text
}

/* keep: show the line already on the page again (a redraw after a settings change). */
function say(ch, speak, keep) {
  const key = (keep && M.saidKey) || pick(ch, "open");
  M.saidKey = key;
  const el = document.getElementById("mn-say");
  if (el) el.textContent = key ? t(key) : "";
  if (speak) hear(key);
}

function tabHtml(c) {
  const p = M.cast[c.who] || {};
  const lvl = c.ready ? (c.level ? t("man.level." + c.level) : "") : t("man.soon");
  return `<button type="button" class="mn-tab${c.id === M.chapter ? " on" : ""}${c.ready ? "" : " soon"}" data-ch="${esc(c.id)}"
      style="--who:${esc(p.color || "#c9a34e")}" aria-current="${c.id === M.chapter ? "page" : "false"}">
      <span class="mn-face">${face(c.who, "mn-art")}</span><span><b>${esc(t("man." + c.id + ".tab"))}</b>${lvl ? `<em>${esc(lvl)}</em>` : ""}</span></button>`;
}

function leftPage(c) {
  const p = M.cast[c.who] || {};
  let h = `<div class="mn-who">
      <div class="mn-keeper">${face(c.who, "mn-art")}</div>
      <div class="mn-intro"><div class="mn-kicker">${esc(t("man." + c.id + ".kicker"))}</div>
        <h2>${esc(t("man." + c.id + ".title"))}</h2>
        <div class="mn-name">${esc(p.name || "")}${p.title ? " · " + esc(p.title) : ""}</div>
        <p class="mn-say" id="mn-say"></p>
        <div class="mn-say-tools">
          <button type="button" class="mn-btn" id="mn-another">${esc(t("man.another"))}</button>
          <button type="button" class="mn-btn" id="mn-hear">${esc(t("man.hear"))}</button>
        </div>
        <p class="mn-note" id="mn-vnote" hidden>${esc(t("man.voice_unavailable"))}</p>
      </div></div>`;
  if (!c.ready) return h + `<p class="mn-soon">${esc(t("man.chapter_soon"))}</p>`;
  h += `<h3>${esc(t("man.how"))}</h3><ol class="mn-how">`;
  for (let i = 0; i < c.how; i++) h += `<li>${esc(t("man." + c.id + ".how." + i))}</li>`;
  h += `</ol><p class="mn-tip"><b>${esc(t("man.win"))}.</b> ${esc(t("man." + c.id + ".win"))}</p>
        <p class="mn-warn"><b>${esc(t("man.watch"))}.</b> ${esc(t("man." + c.id + ".watch"))}</p>`;
  const fb = (M.book.forbidden || []);
  if (c.id === "market" && fb.length) {
    h += `<h3>${esc(t("man.forbid.title"))}</h3><p class="mn-note">${esc(t("man.forbid.note"))}</p>
      <table class="mn-forbid"><tbody>${fb.map(r => `<tr><th>${esc(r.port)}</th><td>${r.goods.map(esc).join(", ")}</td></tr>`).join("")}</tbody></table>`;
  }
  const tb = (M.book.tiers || []);
  if (c.id === "market" && tb.length) {
    h += `<h3>${esc(t("man.tiers.title"))}</h3><p class="mn-note">${esc(t("man.tiers.note"))}</p>
      <table class="mn-forbid mn-tiers"><tbody>${tb.map(r => `<tr${r.here ? ' class="mn-here"' : ""}><th>${esc(r.rank || t("man.tiers.start"))}${r.here ? ` <small>${esc(t("man.tiers.here"))}</small>` : ""}</th><td>${r.goods.map(esc).join(", ")}</td></tr>`).join("")}</tbody></table>`;
  }
  if (c.id === "market" && (M.book.cargo || []).length) {
    h += `<h3>${esc(t("man.card.title"))}</h3><p class="mn-note">${esc(t("man.card.note"))}</p>
      <div class="mn-cards">${M.book.cargo.map(g => cardHtml(g, false)).join("")}</div>`;
  }
  return h;
}

/* A cargo as an 1860 trading card. In the book it is a button; large, it is the card itself. */
function cardHtml(g, large) {
  const figure = (key, value) => `<span><small>${esc(t("man.card." + key))}</small><b>${value}</b></span>`;
  const inside = `<span class="mn-card-art">${Tutor.cargo(g.id, "mn-card-pic")}${g.contraband ? `<em class="mn-stamp">${esc(t("man.card.contraband"))}</em>` : ""}</span>
    <strong class="mn-card-name">${esc(g.name)}</strong>
    <span class="mn-card-kind">${esc(t(g.contraband ? "man.card.contraband" : "man.card.legal"))}${large && g.wild ? " · " + esc(t("man.card.wild")) : ""}</span>
    <span class="mn-card-figures">${figure("usual", shortMoney(g.base))}${figure("swing", "±" + g.swing + "%")}</span>
    <span class="mn-card-figures mn-card-range">${figure("low", shortMoney(g.low))}${figure("high", shortMoney(g.high))}</span>`;
  const cls = "mn-card" + (g.contraband ? " mn-banned" : "");
  return large ? `<article class="${cls} mn-card-large">${inside}</article>`
    : `<button type="button" class="${cls}" data-card="${esc(g.id)}">${inside}</button>`;
}

/* One card held up over the book. An empty id puts it back. */
function showCard(id) {
  const open = app.querySelector(".mn-cardveil");
  if (open) open.remove();
  const was = M.card;
  const g = (M.book.cargo || []).find(x => x.id === id);
  M.card = g ? id : "";
  if (!g) {
    const from = was && app.querySelector(`[data-card="${was}"]`);
    if (from) from.focus({ preventScroll: true });
    return;
  }
  app.querySelector(".mn").insertAdjacentHTML("beforeend", `<div class="mn-cardveil" role="dialog" aria-modal="true" aria-label="${esc(g.name)}">
    <div class="mn-cardhold">${cardHtml(g, true)}<button type="button" class="mn-btn" id="mn-cardclose">${esc(t("man.card.close"))}</button></div></div>`);
  document.getElementById("mn-cardclose").focus();
}
app.addEventListener("click", e => {
  const card = e.target.closest("[data-card]");
  if (card) showCard(card.dataset.card);
  else if (e.target.closest("#mn-cardclose") || e.target.classList.contains("mn-cardveil")) showCard("");
});
window.addEventListener("keydown", e => {
  if (!M.card) return;
  if (e.key === "Escape") showCard("");
  else if (e.key === "Tab") e.preventDefault();      // Close is the card's only control
});

function rightPage(c) {
  if (c.id === "market") return `<div class="mn-lesson" id="mn-lesson"></div>`;
  const title = t("man." + c.id + ".bench_title");
  const known = title !== "man." + c.id + ".bench_title";
  return `<div class="ls">${Tutor.panel(c.who, c.id, "portrait",
    `<h2>${esc(known ? title : t("man.bench"))}</h2><p>${esc(c.ready ? t("man.bench_soon") : t("man.chapter_soon"))}</p>`)}</div>`;
}

function draw(turn, keep) {
  const c = chapter();
  const name = M.book.name || "";
  app.innerHTML = `<div class="mn${turn ? " mn-turning" : ""}">
    <header class="mn-head"><div><h1>${esc(t("man.title"))}</h1><small>${esc(t("man.subtitle"))}${name ? " · " + esc(name) : ""}</small></div>
      <div class="mn-tools">
        <button type="button" class="mn-btn" id="mn-voice" aria-pressed="${M.voiceOn ? "true" : "false"}" title="${esc(t("man.voice_hint"))}">${M.voiceOn ? "🔊 " + esc(t("man.voice_on")) : "🔇 " + esc(t("man.voice_off"))}</button>
        <a class="mn-btn" href="/">${esc(t("man.back"))}</a></div></header>
    <div class="mn-body"><nav class="mn-tabs" aria-label="${esc(t("man.title"))}">${M.book.chapters.map(tabHtml).join("")}</nav>
      <div class="mn-book${c.id === "market" ? " has-lesson" : ""}"><section class="mn-page mn-left">${leftPage(c)}</section><section class="mn-page mn-right deck">${rightPage(c)}</section></div></div></div>`;
  wire(c);
  if (M.card) showCard(c.id === "market" ? M.card : "");
  say(c, turn, keep);
  const lesson = document.getElementById("mn-lesson");
  M.mounted = lesson ? PurseLesson.mount(lesson, M.info) : null;
}

function wire(c) {
  app.querySelectorAll(".mn-tab").forEach(b => b.addEventListener("click", () => open(b.dataset.ch)));
  document.getElementById("mn-another").addEventListener("click", () => say(c, true));
  document.getElementById("mn-hear").addEventListener("click", () => {
    if (!voiceUsable()) { note("man.voice_unavailable"); return; }
    if (!M.voiceOn) { note("man.voice_turn_on"); return; }
    document.getElementById("mn-vnote").hidden = true;
    hear(M.saidKey);
  });
  document.getElementById("mn-voice").addEventListener("click", () => {
    M.voiceOn = !M.voiceOn;
    store(KEY_VOICE, M.voiceOn ? "1" : null);
    if (!M.voiceOn && typeof Voice.stop === "function") Voice.stop();
    const b = document.getElementById("mn-voice");
    b.setAttribute("aria-pressed", M.voiceOn ? "true" : "false");
    b.textContent = M.voiceOn ? "🔊 " + t("man.voice_on") : "🔇 " + t("man.voice_off");
    document.getElementById("mn-vnote").hidden = true;
    if (!M.voiceOn) return;
    if (!voiceUsable()) { note("man.voice_unavailable"); return; }
    hear(M.saidKey);
  });
}

/* The switch is the player's control: with it off nothing is ever spoken, "Hear it" included. */
function open(id) {
  if (id === M.chapter && document.querySelector(".mn")) return;
  M.chapter = id;
  store(KEY_CHAPTER, id);
  draw(true);
}

/* Fetches wording, cast, pictures and the book for this screen's rating, then draws. Runs again whenever any
   of them may have changed; only the newest run draws. */
async function load() {
  const run = ++M.loading;
  let info, r = null;
  try { info = await loadInfo(); }
  catch (e) {
    console.warn("Manual could not load the game information", e);
    if (run === M.loading && !M.book) gate("…");
    return;
  }
  if (run !== M.loading) return;
  M.info = info;
  Voice.setup(info.voice);
  M.cast = (info.voice && info.voice.cast) || {};
  try { r = await (await fetch("/api/manual?token=" + encodeURIComponent(M.token) + famQ())).json(); }
  catch (e) { console.warn("Manual could not load the book", e); }
  if (run !== M.loading) return;
  if (!r || !r.ok) { M.book = null; gate(t("man.e_gate")); return; }
  const redraw = !!M.book;
  M.book = r;
  // the lesson's own address opens at its chapter; otherwise the book opens where it was last left
  const wanted = redraw ? M.chapter : location.pathname === "/manual/purse" ? "market" : store(KEY_CHAPTER);
  if (wanted && r.chapters.some(c => c.id === wanted)) M.chapter = wanted;
  draw(false, redraw);
  // On a narrow screen the pages are stacked, so the lesson's address scrolls down to the lesson.
  if (!redraw && location.pathname === "/manual/purse" && window.matchMedia("(max-width: 900px)").matches) {
    await M.mounted;                              // the page is only tall enough to scroll once the lesson is on it
    const bench = document.querySelector(".mn-right");
    if (bench) bench.scrollIntoView();
  }
}

/* The table's rating, wording or pictures changed (the game's settings version), or this device's
   Family-friendly or Images only switch changed in another tab: stop any line still playing and load again. */
function reload() {
  if (typeof Voice.stop === "function") Voice.stop();
  load();
}

function watch() {
  window.addEventListener("storage", e => {
    if (e.key === "seatrader_family" || e.key === "seatrader_images_only") reload();
    // The game's sound mixer changed in another tab: take the same setting here (audio.js only reads it once).
    const m = /^seatrader_audio_(master|system|music|atmosphere|dialogue)_(on|vol)$/.exec(e.key || "");
    if (m && e.newValue !== null && typeof SeaAudio !== "undefined") {
      SeaAudio.set(m[1], m[2] === "on" ? { on: e.newValue === "1" } : { vol: parseFloat(e.newValue) });
    }
  });
  new EventSource("/events").onmessage = e => {
    const game = JSON.parse(e.data), cfg = game.cfg;
    PurseLesson.month(game.game_id + ":" + game.turn);
    if (M.info && cfg !== M.info.cfg) { M.info.cfg = cfg; reload(); }
  };
}

load();
watch();
