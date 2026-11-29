"use strict";

/* The opening and the finale. The finale is the winner's reveal; a seated Captain then takes the Voyage
   Certificate and goes on to the Voyage Chronicle (chronicle.html), and the harbor board shows the final
   standings. The winner's portrait and the story card on the results screen and the board are filled from
   GET /api/finale (finale.py), worked out from the game journal when the books close. */
const Ceremony = (() => {
  const openingLength = 11000;
  const finaleLength = 9000;
  let scene, sceneKey, dismissedKey, timer, behind;
  let D = null, S = null;
  // The finale's figures: one set per finished game, fetched once.
  const book = { gid: null, data: null, busy: false, failed: false };

  function close() {
    clearTimeout(timer);
    if (typeof Certificate !== "undefined") Certificate.close();
    if (behind) behind.inert = false;
    scene?.remove();
    scene = behind = sceneKey = null;
    if (typeof Voice !== "undefined") Voice.hush(false);
  }

  /* ---------------------------------------------------------- helpers -- */
  const portName = key => (D && D.ports && D.ports[key] && D.ports[key].name) || key || "";
  const goodName = key => (D && D.goods && D.goods[key] && D.goods[key].name) || key || "";
  const num = n => Math.round(Number(n) || 0).toLocaleString("en-US");
  function short(n) {
    const v = Math.abs(Number(n) || 0), sign = n < 0 ? "-" : "";
    const fmt = (x, s) => sign + CUR + String(x >= 100 ? Math.round(x) : x >= 10 ? x.toFixed(1) : x.toFixed(2)).replace(/\.0+$|(\.\d*[1-9])0+$/, "$1") + s;
    if (v >= 1e9) return fmt(v / 1e9, "B");
    if (v >= 1e6) return fmt(v / 1e6, "M");
    if (v >= 1e4) return fmt(v / 1e3, "K");
    return money(n);
  }
  const houseOf = id => book.data && book.data.houses.find(h => h.id === id);
  const seat = id => (S && S.players || []).find(p => p.id === id) || {};
  function portrait(p) {
    const u = Faces.of(p).portrait;
    return u ? `<img src="${esc(u)}" alt="">` : `<span class="lg-initial">${esc((p.name || "?").slice(0, 1))}</span>`;
  }

  /* The two-line story, for when the figures are not in (yet). */
  function plainStory(state, ports) {
    const voyage = state.voyage_story;
    if (!voyage) return "";
    const port = key => ports[key]?.name || key;
    const route = voyage.route;
    return `<h2>${te("ceremony.story")}</h2>
      <p>${te("ceremony.final_port", { name: voyage.name, firm: voyage.firm, port: port(voyage.port) })}</p>
      <ul class="story-facts">
        ${route ? `<li>${te("ceremony.route", { from: port(route.from), to: port(route.to), date: route.date })}</li>` : ""}
        <li>${te("ceremony.fleet", { ships: voyage.ships })}</li>
      </ul>`;
  }

  /* The story card on the results screen and the harbor board: the winner's tale and a few facts. */
  function story(state, ports) {
    S = state;
    load(state);
    const h = book.gid === state.game_id && book.data && houseOf(state.voyage_story?.id);
    if (!h) return plainStory(state, ports);
    const facts = [
      te("fin.f.passages") + " · " + num(h.voyages),
      h.best_sale && te("fin.f.best_sale") + " · " + short(h.best_sale.profit) + " (" + esc(goodName(h.best_sale.good)) + ")",
      h.battles && te("fin.f.battles") + " · " + te("fin.won_of", { won: num(h.won), n: num(h.battles) }),
      te("fin.f.storms") + " · " + num(h.storms),
    ].filter(Boolean);
    return `<h2>${te("ceremony.story")}</h2>
      <p><b>${esc(h.name)} ${te("fin.epithet." + h.epithet)}</b> · ${te("fin.tale", { name: h.name, months: num(h.months),
        voyages: num(h.voyages), ports: num(h.ports), start: short(h.start), worth: short(h.worth) })}</p>
      <ul class="story-facts">${facts.map(f => `<li>${f}</li>`).join("")}</ul>`;
  }

  function ranked(state) {
    const first = state.voyage_story?.id;
    return state.players.slice().sort((a, b) =>
      Number(b.id === first) - Number(a.id === first) || b.worth - a.worth);
  }

  /* ------------------------------------------------------------- data -- */
  function load(state) {
    const gid = state && state.game_id;
    if (!gid || !(state.phase === "ended" || state.free_play)) return;
    if (book.gid === gid && (book.data || book.busy || book.failed)) return;
    book.gid = gid; book.data = null; book.busy = true; book.failed = false;
    fetch("/api/finale").then(r => r.json()).then(r => {
      if (book.gid !== gid) return;
      if (r && r.ok && r.houses && r.houses.length) book.data = r; else book.failed = true;
    }).catch(() => { book.failed = true; }).finally(() => {
      book.busy = false;
      if (book.gid !== gid || !book.data) return;
      if (scene && scene.querySelector(".winner")) drawWinnerExtras();
      if (typeof render === "function") { try { render(); } catch (e) { /* the screen draws itself next tick */ } }
    });
  }

  function drawWinnerExtras() {
    const box = scene && scene.querySelector(".winner");
    if (!box || box.querySelector(".lg-win-card") || !book.data) return;
    const h = book.data.houses[0];
    const p = Object.assign({ color: h.color }, seat(h.id), { name: h.name, firm: h.firm });
    box.insertAdjacentHTML("afterbegin", `<div class="lg-win-card" style="${esc(Ranks.style(h))}">${portrait(p)}${Ranks.seal(h.rank_id, "lg-win-seal")}</div>`);
    const sub = box.querySelector(".lg-win-epithet");
    if (!sub) box.insertAdjacentHTML("beforeend",
      `<p class="lg-win-epithet">${esc(h.name)} ${te("fin.epithet." + h.epithet)}</p>`);
  }

  /* ----------------------------------------------------------- scenes -- */
  function play(kind, elapsed, state, data, app) {
    const clock = performance.now() - Math.max(0, elapsed);
    scene = document.createElement("div");
    scene.className = "ceremony";
    scene.dataset.scene = kind;
    scene.style.setProperty("--elapsed", Math.max(elapsed, 0) + "ms");
    scene.innerHTML = `<div class="scenery" aria-hidden="true"><div class="harbor"></div>
      <div class="clipper"><img src="/assets/ceremony-clipper.png" alt=""></div>
      <div class="mist"></div><div class="shade"></div></div><div class="frame"></div>`;
    document.body.append(scene);
    behind = app;
    behind.inert = true;
    const frame = scene.querySelector(".frame");
    const after = (target, next) => { timer = setTimeout(next, Math.max(0, target - (performance.now() - clock))); };

    if (kind === "opening") {
      frame.innerHTML = `<div class="wordmark"><h1 class="title">${brandHtml(data)}</h1>
        <div class="rule" aria-hidden="true">◆</div></div>
        <p class="place">${te("ceremony.opening")}</p><p class="cue" role="status"></p>`;
      const cue = frame.querySelector(".cue");
      function count() {
        const remaining = openingLength - (performance.now() - clock);
        if (remaining <= 0) {
          cue.textContent = t("ceremony.departing");
        } else if (remaining <= 3000) {
          const number = Math.ceil(remaining / 1000);
          cue.innerHTML = `<span class="count">${number}</span>`;
          after(openingLength - (number - 1) * 1000, count);
        } else {
          after(openingLength - 3000, count);
        }
      }
      count();
      return;
    }

    if (typeof Voice !== "undefined") Voice.hush(true);
    load(state);
    const standings = ranked(state);
    const winner = standings[0];
    frame.innerHTML = `<h1 class="title">${te("ceremony.finale")}</h1>
      <p class="place">${esc(state.date)}</p>`;
    function revealWinner() {
      frame.innerHTML = `<div class="winner" role="status"><p>${te("ceremony.winner")}</p>
        <h2>${esc(winner.firm)}</h2>
        <p>${te("ceremony.winner_detail", { name: winner.name, worth: money(winner.worth) })}</p></div>`;
      drawWinnerExtras();
      after(finaleLength, revealCertificate);
    }
    /* The Voyage Certificate (web/certificate.js, 21 Nov 2026): each seated Captain's own wallpaper, between the
       winner and the Chronicle. It waits for Continue. */
    function revealCertificate() {
      if (!state.me) return revealStandings();
      if (typeof Certificate === "undefined") return openChronicle();
      frame.innerHTML = "";
      Certificate.show({ state, data, onDone: () => { if (scene) openChronicle(); } });
    }
    /* The Captain's own Voyage Chronicle, a page of its own. Its way back lands on the results screen. */
    function openChronicle() {
      dismissedKey = sceneKey; close();
      location.assign("/chronicle?house=" + encodeURIComponent(state.me.id));
    }
    /* The harbor board has no seat: it keeps the winner's story and the final standings. */
    function revealStandings() {
      scene.classList.add("has-results");
      frame.innerHTML = `<article class="ledger">
        <section>${plainStory(state, data.ports)}</section>
        <section><h2>${te("ceremony.standings")}</h2><table><thead>
          <tr><th scope="col">${te("ceremony.house")}</th><th scope="col">${te("ceremony.worth")}</th></tr></thead>
          <tbody>${standings.map((house, i) =>
            `<tr><td>${i + 1}. ${esc(house.firm)}</td><td>${esc(money(house.worth))}</td></tr>`).join("")}</tbody>
        </table></section></article>
        <div class="actions"><button class="details" type="button">${te("ceremony.details")}</button></div>`;
      const button = frame.querySelector("button.details");
      button.addEventListener("click", () => { dismissedKey = sceneKey; close(); });
      button.focus({ preventScroll: true });
    }
    if (elapsed >= 5500) revealWinner();
    else after(5500, revealWinner);
  }

  function sync(state, data, app) {
    D = data; S = state;
    const watching = state.me || app.classList.contains("board-room");
    const opening = watching && state.phase === "lobby" && state.start_at;
    const ending = watching && (state.phase === "ended" || state.free_play) && state.ended_at && state.voyage_story;
    if (state.phase === "ended" || state.free_play) load(state);
    const key = opening ? state.game_id + ":start:" + state.start_at
      : ending ? state.game_id + ":end:" + state.ended_at : null;
    if (scene && sceneKey === key) {
      if (opening) {
        const heading = scene.querySelector(".wordmark h1");
        const markup = brandHtml(data);
        if (heading.innerHTML !== markup) heading.innerHTML = markup;
      }
      return;
    }
    close();
    if (!key || key === dismissedKey) return;
    const elapsed = opening ? openingLength - (state.start_at - state.server_time) * 1000
      : (state.server_time - state.ended_at) * 1000;
    if (ending && elapsed >= finaleLength) return;
    sceneKey = key;
    play(opening ? "opening" : "finale", elapsed, state, data, app);
  }

  return { sync, story, ranked };
})();
