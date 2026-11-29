"use strict";

/* Scene Theatre stage (Admin > Scene Theatre, theatre.py): plays one scene on the real story screens (jail.js,
   legend.js, storm.js, promotion.js, robbery.js, mayor-commission.js, standing.js, battle.js), the Port
   Authority desk (customs.js) and the two ceremonies (ceremony.js) with the art and voices in force. The story screens read S, D, VS and call act(),
   as on the player screen; here act() goes to the throwaway game. */
let S = null, D = null, VS = {};
const app = document.getElementById("app");
let session = "", nextChapter = null, newClips = 0, playing = false, muted = false, standingTold = false, refused = "";
const KIND = STAGE.get("kind");
const SHOW = KIND === "opening" || KIND === "finale";       // a ceremony: shown, with nothing to act on
let openingSecs = 11, showOver = false;

const SCENE_KEYS = ["kind", "port", "charge", "stage", "months", "tale", "chapter", "teller", "flag",
  "band", "ship", "fleet", "rank", "what", "slot", "from", "to", "why", "honour", "enemy", "hold", "game"];

/* What the story screens borrow from the player screen (player.js): the Promotion Story's wording, the heat of a
   standing band, what a Mayor's cargo job still needs bought, and the desk's buttons, port names, percentages and
   the note that says an order was refused. */
const tfb = (key, fb, vars) => T[key] == null ? esc(t(fb, vars)) : te(key, vars);
const STANDING_HEAT = [4, 26, 44, 78, 122];
const standingHeat = i => `hsl(${STANDING_HEAT[i]} 72% ${i === 2 ? 50 : 46}%)`;
function jobBuy(k) {
  const b = k.buy;
  if (!b) return "";
  if (!b.need) return `<small class="pt-commission-buy">${te("contract.buy.aboard")}</small>`;
  const port = b.port ? portName(b.port) : "";
  const months = b.age === 1 ? t("ledger.month") : t("ledger.months", { n: b.age });
  const seen = b.age === 0 ? t("ledger.fresh") : b.age >= 4 ? t("ledger.old", { age: months }) : months;
  const parts = [b.have ? te("contract.buy.have", { n: b.have.toLocaleString() }) : "",
    te(b.port ? "contract.buy.port" : "contract.buy.usual", { n: b.need.toLocaleString(), cost: money(b.cost), port }),
    b.port && b.age ? te("contract.buy.seen", { when: seen }) : ""];
  return `<small class="pt-commission-buy">${parts.filter(Boolean).join(" ")}</small>`;
}
const DECK_ICONS = { speech_on: '<svg viewBox="0 0 24 24"><path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11"/></svg>' };   // deck.js
const portName = k => D.ports[k] ? D.ports[k].name : k;
const pct = (x, digits) => (x * 100).toFixed(digits == null ? 1 : digits).replace(/\.0+$/, "");
const btn = (label, action, data, cls, disabled) =>
  `<button type="button" class="${cls || ""}" data-act="${action}" ${data || ""} ${disabled ? "disabled" : ""}>${label}</button>`;
let toastTimer = null;
function toast(msg, bad) {
  const el = document.getElementById("toast");
  el.textContent = msg || "";
  el.className = "show" + (bad ? " bad" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.className = ""; }, bad ? 4200 : 2600);
}
const token = "theatre", ui = { vals: {} };
/* The screens that send their own orders (the sea battle, the desk's Continue, the commission card). */
async function post(path, body) {
  const data = Object.assign({}, body);
  delete data.token; delete data.type;
  const ok = await act(body.type, data);
  return { ok, error: ok ? "" : refused };
}
function render() { draw(); }
const spec = () => SCENE_KEYS.reduce((o, k) => (STAGE.get(k) ? Object.assign(o, { [k]: STAGE.get(k) }) : o), {});

async function ask(what, body) {
  try {
    const r = await fetch("/api/admin/theatre/" + what, {
      method: "POST", headers: { "X-SeaTrader": "admin" },
      body: JSON.stringify(Object.assign({ family: screenFamily() }, body)),
    });
    const res = await r.json();
    if (res.auth) return { ok: false, error: "Sign in on the Command Center again, then press Set the stage." };
    return res;
  } catch (e) {
    return { ok: false, error: "Cannot reach the game server." };
  }
}

function take(res) {
  session = res.session;
  S = res.state;
  nextChapter = res.next_chapter;
  newClips = res.new_clips;
  muted = !!res.muted;
  if (res.opening_secs) openingSecs = res.opening_secs;
  window.theatreBook = res.book || null;        // what the finale's own request is answered with (theatre-quiet.js)
  TheatreLines.take(res.lines);
}

/* Every story screen, in the order the player screen calls them. */
function syncAll() {
  Battle.sync();
  Jail.sync();
  Storm.sync();
  Legend.sync();
  Robbery.sync(true, true);
  MayorCommission.sync(true, true);
  Standing.sync(true, true);
  Promotion.sync(true, true);
}

function card(title, lines, buttons) {
  app.innerHTML = `<div class="th-card"><h1>${esc(title)}</h1>${lines.map(l => `<p>${esc(l)}</p>`).join("")}
    <div class="th-actions">${buttons.map(([id, label], i) =>
    `<button type="button" class="${i ? "" : "primary"}" data-th="${id}">${esc(label)}</button>`).join("")}</div></div>`;
}

function showTrouble(message) {
  if (S) {                       // a story screen covers the whole stage: clear it so the message can be read
    S = Object.assign({}, S, { me: {}, phase: "port" });
    app.innerHTML = "";
    syncAll();
  }
  card("The scene could not play", [message], [["replay", "Try again"]]);
}

/* The Standing Story opens by itself, on its own timer: clear the waiting card from under it when it does. */
let standingWatch = null;
function watchStanding() {
  clearTimeout(standingWatch);
  standingWatch = setTimeout(() => {
    if (!Standing.busy()) return watchStanding();
    standingTold = true;
    app.innerHTML = "";
  }, 300);
}

/* The Port Authority desk is not a screen of its own: the player screen draws it in its "over" layer, keeps it
   in place while it changes (Customs.keep) and passes it the taps. The stage does the same. True while it is up. */
function drawDesk() {
  const html = Customs.html();
  if (!html) return false;
  if (!(app.querySelector(".cx-desk") && Customs.keep(html))) {
    app.innerHTML = `<div class="deck th-deck" id="deck"><div class="dk-over" data-r="over">${html}</div></div>`;
  }
  return true;
}

/* The opening and the finale run on the clock in the state: the server starts it for a real game, the stage
   starts it when Play is pressed. The opening ends with its countdown; the finale ends, as on the harbor board,
   when the standings are closed. */
function startShow() {
  const now = S.server_time || Date.now() / 1000;
  S = Object.assign({}, S, { server_time: now }, KIND === "opening" ? { start_at: now + openingSecs } : { ended_at: now });
  const over = () => { showOver = true; draw(); };
  if (KIND === "opening") return setTimeout(over, (openingSecs + 1.5) * 1000);
  app.classList.add("board-room");              // the finale as the harbor board shows it: no seat, so no certificate
  const watch = setInterval(() => { if (!document.querySelector(".ceremony")) { clearInterval(watch); over(); } }, 400);
}
function drawShow() {
  if (showOver) S = Object.assign({}, S, { start_at: null, ended_at: null });
  Ceremony.sync(S, D, app);
  if (showOver) card("Scene over", ["That is the end of this ceremony."], [["replay", "Replay"]]);
  else app.innerHTML = "";
}

/* When no story screen has anything left, the scene is over. */
function draw() {
  if (SHOW) return drawShow();
  const desk = drawDesk();
  if (!desk) app.innerHTML = "";
  syncAll();
  if (desk) {                         // her greeting, and a ruling with nothing left to decide clears itself
    Customs.speak();
    Customs.auto();
    return;
  }
  // a squall's notice has no screen of its own, and a promotion may wait a moment for quiet: the report says so
  if (Battle.busy() || Jail.busy() || Storm.busy() || Legend.busy() || S.me.storm || S.me.promotion || S.me.robbery || S.me.mayor_commission) return;
  // The Standing Story is the browser's own: it opens once the screen has been quiet for a few seconds, as in the
  // game, and calls render() when "Understood" is pressed.
  if ((S.me.bands || []).length) {
    if (Standing.busy()) { standingTold = true; return; }
    if (!standingTold) {
      app.innerHTML = `<div class="th-card"><p>She waits for a quiet moment, as she does in the game…</p></div>`;
      return watchStanding();
    }
  }
  const buttons = [["replay", "Replay"]];
  if (nextChapter) buttons.unshift(["next", "Next chapter: " + nextChapter]);
  card("Scene over", [nextChapter ? "The next chapter keeps what was chosen here." : "That is the end of this story."], buttons);
}

async function act(type, data) {
  const res = await ask("act", { session, action: Object.assign({}, data, { type }) });
  if (!res.ok) {
    console.error("Scene Theatre:", res.error);
    refused = res.error;
    // an order the game refuses in a fight or at the desk (no silver for their price, say) is part of the scene
    if (KIND === "battle" || KIND === "desk") toast(res.error, true); else showTrouble(res.error);
    return false;
  }
  take(res);
  draw();
  return true;
}

app.addEventListener("click", e => {
  const desk = e.target.closest('[data-act^="cx_"]');
  if (desk) { Customs.click(desk.dataset); return; }
  const b = e.target.closest("[data-th]");
  if (!b) return;
  if (b.dataset.th === "replay") location.reload();
  else if (b.dataset.th === "next") { b.disabled = true; act("next_chapter", {}); }
  else if (b.dataset.th === "play" && !playing) { playing = true; if (SHOW) startShow(); draw(); }
});

async function boot() {
  let info;
  try {
    info = await loadInfo();
  } catch (e) {
    console.error("Scene Theatre: could not load the game's settings", e);
    return showTrouble("Could not load the game's art and wording.");
  }
  D = info.data;
  const voiced = STAGE.get("voice") !== "0";
  VS = Voice.setup(voiced ? info.voice : Object.assign({}, info.voice, { enabled: false }));
  const res = await ask("play", { scene: spec() });
  if (!res.ok) return showTrouble(res.error);
  TheatreLines.start(info.media);
  take(res);
  const lines = [];
  if (SHOW) lines.push(KIND === "opening" ? `The ${openingSecs} seconds before a game sails.`
    : "The winner's reveal as the harbor board shows it, then the final standings. A seated Captain goes on to the Voyage Certificate and the Chronicle instead.");
  else if (!voiced) lines.push("Text only.");
  else if (!info.voice.enabled) lines.push("Voices are off for the game (Voices > Cast & Voices), so this plays as text.");
  else if (newClips) {
    lines.push(`${newClips} opening ${newClips === 1 ? "line has" : "lines have"} no recording yet. Playing ${newClips === 1 ? "it" : "them"} records with Inworld, which uses credit.`);
  } else lines.push("The opening lines are already recorded.");
  if (S.me && S.me.promotion) lines.push("The voyage count on the commission card is a sample.");
  if (muted) lines.push("The Standing Story is switched off for players (Rules > Standing > Band-change popup card). The theatre shows it anyway.");
  card("The stage is set", lines, [["play", "Play scene"]]);
}
boot();
