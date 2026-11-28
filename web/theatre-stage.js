"use strict";

/* Scene Theatre stage (Admin > Scene Theatre, theatre.py): plays one scene on the real story screens (jail.js,
   legend.js, storm.js, promotion.js) with the art and voices in force. The story screens read S, D, VS and call
   act(), as on the player screen; here act() goes to the throwaway game. */
let S = null, D = null, VS = {};
const app = document.getElementById("app");
let session = "", nextChapter = null, newClips = 0, playing = false;

const SCENE_KEYS = ["kind", "port", "charge", "stage", "months", "tale", "chapter", "teller", "flag",
  "band", "ship", "fleet", "rank"];

/* What the Promotion Story borrows from the player screen (player.js). */
const tfb = (key, fb, vars) => T[key] == null ? esc(t(fb, vars)) : te(key, vars);
const token = "theatre", ui = {};
async function post(path, body) {
  const ok = await act(body.type, { id: body.id });
  return { ok, error: ok ? "" : "The commission could not be accepted." };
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
  TheatreLines.take(res.lines);
}

function card(title, lines, buttons) {
  app.innerHTML = `<div class="th-card"><h1>${esc(title)}</h1>${lines.map(l => `<p>${esc(l)}</p>`).join("")}
    <div class="th-actions">${buttons.map(([id, label], i) =>
    `<button type="button" class="${i ? "" : "primary"}" data-th="${id}">${esc(label)}</button>`).join("")}</div></div>`;
}

function showTrouble(message) {
  if (S) {                       // a story screen covers the whole stage: clear it so the message can be read
    S = Object.assign({}, S, { me: {} });
    Jail.sync();
    Storm.sync();
    Legend.sync();
    Promotion.sync(true, true);
  }
  card("The scene could not play", [message], [["replay", "Try again"]]);
}

/* The story screens, in the order the player screen calls them. When none has anything left, the scene is over. */
function draw() {
  app.innerHTML = "";
  Jail.sync();
  Storm.sync();
  Legend.sync();
  Promotion.sync(true, true);
  // a squall's notice has no screen of its own, and a promotion may wait a moment for quiet: the report says so
  if (Jail.busy() || Storm.busy() || Legend.busy() || S.me.storm || S.me.promotion) return;
  const buttons = [["replay", "Replay"]];
  if (nextChapter) buttons.unshift(["next", "Next chapter: " + nextChapter]);
  card("Scene over", [nextChapter ? "The next chapter keeps what was chosen here." : "That is the end of this story."], buttons);
}

async function act(type, data) {
  const res = await ask("act", { session, action: Object.assign({}, data, { type }) });
  if (!res.ok) {
    console.error("Scene Theatre:", res.error);
    showTrouble(res.error);
    return false;
  }
  take(res);
  draw();
  return true;
}

app.addEventListener("click", e => {
  const b = e.target.closest("[data-th]");
  if (!b) return;
  if (b.dataset.th === "replay") location.reload();
  else if (b.dataset.th === "next") { b.disabled = true; act("next_chapter", {}); }
  else if (b.dataset.th === "play" && !playing) { playing = true; draw(); }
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
  if (!voiced) lines.push("Text only.");
  else if (!info.voice.enabled) lines.push("Voices are off for the game (Voices > Cast & Voices), so this plays as text.");
  else if (newClips) {
    lines.push(`${newClips} opening ${newClips === 1 ? "line has" : "lines have"} no recording yet. Playing ${newClips === 1 ? "it" : "them"} records with Inworld, which uses credit.`);
  } else lines.push("The opening lines are already recorded.");
  if (S.me.promotion) lines.push("The voyage count on the commission card is a sample.");
  card("The stage is set", lines, [["play", "Play scene"]]);
}
boot();
