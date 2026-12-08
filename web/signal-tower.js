/* The Signal Tower: every screen the game shows, each with a plain way to open it, an address and QR code for
   another device, how many devices have it open, and (if asked) a live miniature. */
"use strict";

const SeaTraderTower = (() => {
  const SCREENS = [
    { url: "/", name: "Captain's Deck", who: "Each player's phone", art: "captain", main: true, count: true,
      text: "What a player sees: the market, the fleet, orders and the cast.",
      links: [["theme", "Colours"], ["voyage", "Game setup"], ["language", "Wording"]] },
    { url: "/board", name: "Harbor Board", who: "The shared TV", art: "board", main: true, count: true, live: true,
      text: "Standings, the chart, news and who is ready to sail.",
      links: [["theme", "Board colours"], ["graphics", "Board picture"], ["cast", "Read-aloud voices"]] },
    { url: "/table", name: "Harbor View", who: "The table", art: "table", main: true, count: true, live: true,
      text: "The living chart: ships under way, weather, pirates and arrivals.",
      links: [["graphics", "Pictures"], ["cast/rations", "How often it speaks"], ["theatre", "Scene Theatre"]] },
    { url: "/dashboard", name: "Dashboard", who: "A second screen", art: "dashboard", count: true, live: true,
      text: "The timing tower: leaders, trades, weather, fleet and the wire.", links: [["banks", "Its lines"]] },
    { url: "/tally", name: "Tally Book", who: "Any captain", art: "tally", text: "Each house's statistics and charts.", links: [] },
    { url: "/stats", name: "Harbor Activity", who: "Any captain", art: "tally", text: "When the game is played, session length, actions and dialogue usage.", links: [["games", "Game records"]] },
    { url: "/chronicle", name: "Voyage Chronicle", who: "After the game", art: "chronicle", text: "A finished game told as one long page.", links: [["games", "Earlier games"]] },
    { url: "/manual", name: "Captain's Manual", who: "New captains", art: "manual", text: "The rules, with a practice bench.", links: [] },
  ];
  let live = false;
  try { live = localStorage.getItem("of.livemini") === "1"; } catch (err) { /* storage off */ }
  const codes = new Set();
  const join = () => (A && A.join_url) || location.origin;
  const address = url => join().replace(/\/$/, "") + (url === "/" ? "" : url);

  function counted(url) {
    const n = LIVE && LIVE.screens ? LIVE.screens[url] : null;
    if (n == null) return "";
    const what = url === "/" ? (n === 1 ? "captain aboard" : "captains aboard") : (n === 1 ? "device showing it" : "devices showing it");
    return `<i class="lamp${n ? "" : " off"}"></i>${n ? n + " " + what : url === "/" ? "No captain aboard" : "Not open anywhere"}`;
  }
  function code(url) {
    try { return QR.svg(address(url), "QR code for " + address(url)); }
    catch (err) { console.warn(err); return "<p>The address is too long for a QR code.</p>"; }
  }

  function card(s) {
    const showing = live && s.live, open = codes.has(s.url);
    return `<article class="card scard${s.main ? " big" : ""}">
      <div class="spic ${s.art}">${showing ? `<iframe src="${s.url}?peek=1" title="${esc(s.name)} miniature" tabindex="-1" allow="autoplay 'none'"></iframe>` : `<b>${esc(s.name)}</b>`}
        <span>For: ${esc(s.who)}</span></div>
      <div class="sbody"><h2>${esc(s.name)}</h2><p>${esc(s.text)}</p>
        ${s.count ? `<p class="scount" data-count="${s.url}" role="status">${counted(s.url)}</p>` : ""}
        <p class="saddr"><code>${esc(address(s.url))}</code><button type="button" class="link" data-copy="${esc(address(s.url))}">copy</button></p>
        ${open ? `<div class="sqr">${code(s.url)}<small>Point a phone's camera at this.</small></div>` : ""}
        <div class="row"><a class="btn brass" href="${s.url}" target="_blank" rel="noopener">Open</a>
          <button type="button" data-window="${s.url}">${s.url === "/" ? "Open at phone size" : "Open in its own window"}</button>
          <button type="button" data-qr="${s.url}" aria-expanded="${open}">${open ? "Hide QR code" : "QR code"}</button></div>
        ${s.links.length ? `<p class="slinks">Settings: ${s.links.map(([to, label]) => `<a href="#${to}" data-vtab="${to}">${esc(label)}</a>`).join(" ")}</p>` : ""}</div></article>`;
  }

  function render() {
    return OF.head("The Signal Tower", "Every screen the game shows. Open one here, or give the address to the device that should show it.",
      `<button type="button" data-live="1" aria-pressed="${live}">${live ? "Stop the live miniatures" : "Show live miniatures"}</button>
       <span class="joinchip">Players join at <b>${esc(join())}</b></span><button type="button" data-joinshow="1">Show address full screen</button>`) +
      `<div class="tower">${SCREENS.filter(s => s.main).map(card).join("")}</div><div class="tower small">${SCREENS.filter(s => !s.main).map(card).join("")}</div>`;
  }
  // The counts change while the page is open; only they are redrawn, so the miniatures keep running.
  function update() {
    document.querySelectorAll("#main [data-count]").forEach(el => {
      const html = counted(el.dataset.count);
      if (el.innerHTML !== html) el.innerHTML = html;
    });
  }

  function showJoin() {
    const veil = document.createElement("button");
    veil.type = "button";
    veil.className = "joinveil";
    veil.innerHTML = `<span>Come aboard</span>${code("/")}<b>${esc(join().replace(/^https?:\/\//, ""))}</b><small>Scan the code, or type the address into your phone's browser. Click anywhere to close.</small>`;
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
    if (d.live) { live = !live; try { localStorage.setItem("of.livemini", live ? "1" : "0"); } catch (err) { /* storage off */ } draw(); }
    else if (d.qr) { if (!codes.delete(d.qr)) codes.add(d.qr); draw(); }
    else if (d.window) window.open(d.window, "cl" + d.window.replace(/\W/g, "_"), d.window === "/" ? "popup,width=400,height=860" : "popup,width=1600,height=900");
    else if (d.joinshow) showJoin();
    else if (d.copy) {
      try { await navigator.clipboard.writeText(d.copy); toast("Address copied."); }
      catch (err) { console.warn("Clipboard unavailable", err); toast("Copy is not available here. Select the address and copy it.", true); }
    }
  });

  return { render, update, leave() { codes.clear(); } };
})();
