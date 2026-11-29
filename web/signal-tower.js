/* The Signal Tower: every screen the game shows, each with a plain way to open it. */
"use strict";

const SeaTraderTower = (() => {
  const SCREENS = [
    { url: "/", name: "Captain's Deck", who: "Each player's phone", art: "captain", main: true,
      text: "What a player sees: the market, the fleet, orders and the cast.",
      links: [["theme", "Colours"], ["voyage", "Game setup"], ["language", "Wording"]] },
    { url: "/board", name: "Harbor Board", who: "The shared TV", art: "board", main: true, peek: true,
      text: "Standings, the chart, news and who is ready to sail.",
      links: [["theme", "Board colours"], ["graphics", "Board picture"], ["cast", "Read-aloud voices"]] },
    { url: "/table", name: "Harbor View", who: "The table", art: "table", main: true,
      text: "The living chart: ships under way, weather, pirates and arrivals.",
      links: [["graphics", "Pictures"], ["theatre", "Scene Theatre"]] },
    { url: "/dashboard", name: "Dashboard", who: "A second screen", art: "dashboard", peek: true,
      text: "The timing tower: leaders, trades, weather, fleet and the wire.", links: [["banks", "Its lines"]] },
    { url: "/stats", name: "Tally Book", who: "Any captain", art: "tally", text: "Each house's statistics and charts.", links: [] },
    { url: "/chronicle", name: "Voyage Chronicle", who: "After the game", art: "chronicle", text: "A finished game told as one long page.", links: [["games", "Earlier games"]] },
    { url: "/manual", name: "Captain's Manual", who: "New captains", art: "manual", text: "The rules, with a practice bench.", links: [] },
  ];
  const peeking = new Set();
  const join = () => (A && A.join_url) || location.origin;

  function card(s) {
    const on = peeking.has(s.url);
    return `<article class="card scard${s.main ? " big" : ""}">
      <div class="spic ${s.art}">${on ? `<iframe src="${s.url}" title="${esc(s.name)} preview" tabindex="-1" allow="autoplay 'none'"></iframe>` : `<b>${esc(s.name)}</b>`}
        <span>For: ${esc(s.who)}</span></div>
      <div class="sbody"><h2>${esc(s.name)}</h2><p>${esc(s.text)}</p>
        <p class="saddr"><code>${esc(join() + (s.url === "/" ? "" : s.url))}</code><button type="button" class="link" data-copy="${esc(join() + s.url)}">copy</button></p>
        <div class="row"><a class="btn brass" href="${s.url}" target="_blank" rel="noopener">Open</a>
          <button type="button" data-window="${s.url}">${s.url === "/" ? "Open at phone size" : "Open in its own window"}</button>
          ${s.peek ? `<button type="button" data-peek="${s.url}" aria-pressed="${on}">${on ? "Close the peek" : "Peek here"}</button>` : ""}</div>
        ${s.links.length ? `<p class="slinks">Settings: ${s.links.map(([to, label]) => `<a href="#${to}" data-vtab="${to}">${esc(label)}</a>`).join(" ")}</p>` : ""}</div></article>`;
  }

  function render() {
    return OF.head("The Signal Tower", "Every screen the game shows. Open one here, or give the address to the device that should show it.",
      `<span class="joinchip">Players join at <b>${esc(join())}</b></span><button type="button" data-joinshow="1">Show address full screen</button>`) +
      `<div class="tower">${SCREENS.filter(s => s.main).map(card).join("")}</div><div class="tower small">${SCREENS.filter(s => !s.main).map(card).join("")}</div>`;
  }

  function showJoin() {
    const veil = document.createElement("button");
    veil.type = "button";
    veil.className = "joinveil";
    veil.innerHTML = `<span>Come aboard</span><b>${esc(join().replace(/^https?:\/\//, ""))}</b><small>Type this into your phone's browser. Click anywhere to close.</small>`;
    const close = () => { veil.remove(); window.removeEventListener("keydown", onKey); };
    const onKey = e => { if (e.key === "Escape") close(); };
    veil.addEventListener("click", close);
    window.addEventListener("keydown", onKey);
    document.body.appendChild(veil);
    veil.focus();
  }

  document.getElementById("main").addEventListener("click", async e => {
    if (section !== "screens") return;
    const b = e.target.closest("button");
    if (!b) return;
    const d = b.dataset;
    if (d.peek) { if (!peeking.delete(d.peek)) peeking.add(d.peek); draw(); }
    else if (d.window) window.open(d.window, "cl" + d.window.replace(/\W/g, "_"), d.window === "/" ? "popup,width=400,height=860" : "popup,width=1600,height=900");
    else if (d.joinshow) showJoin();
    else if (d.copy) {
      try { await navigator.clipboard.writeText(d.copy); toast("Address copied."); }
      catch (err) { console.warn("Clipboard unavailable", err); toast("Copy is not available here. Select the address and copy it.", true); }
    }
  });

  return { render, leave() { peeking.clear(); } };
})();
