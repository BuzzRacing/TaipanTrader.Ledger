"use strict";

/* The Mayor's Dilemma (29 Nov 2026; it grew out of the Commission Notification of 27 Nov).

   ONE screen: the home Mayor big on the left over her port, in a picture that changes every few seconds, saying her
   line; on the right one cargo and two buyers side by side on torn paper, with Decline under them. When a declined
   Captain is back-stabbed, the same screen says what she did. No game time. It has its own styles
   (mayor-commission.css, classes mcn-).

   THE SERVER DECIDES WHETHER IT SHOWS (mayor_commission.py): this file only shows S.me.mayor_commission and plays
   S.voice.mayor_commission. Called from player.js render() as MayorCommission.sync(inGame, canShow). */
const MayorCommission = (() => {
  let screen = null, call = null, armTimer = null, swapTimer = null, busy = false, face = null;

  const ARM_MS = 1200, SWAP_MS = 3500, TOLD_KEY = "seatrader_mayor_commission_told", WHO = "mayor";
  let told = new Set();
  try { told = new Set(JSON.parse(sessionStorage.getItem(TOLD_KEY) || "[]")); } catch (e) { /* a fresh page */ }
  const remember = key => {
    told.add(key);
    try { sessionStorage.setItem(TOLD_KEY, JSON.stringify(Array.from(told).slice(-40))); } catch (e) { /* memory only */ }
  };

  const castOf = cid => (typeof VS !== "undefined" && VS && VS.cast && VS.cast[cid]) || {};
  const nameOf = k => (D.ports && D.ports[k] && D.ports[k].name) || k;
  const shuffle = a => { const r = a.slice(); for (let i = r.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [r[i], r[j]] = [r[j], r[i]]; } return r; };

  /* Her pictures asking for help (role "mayor_ask", Queue_Mayor_Commission_Pictures.bat). Until a port has some,
     its everyday Mayor pictures, then the congratulations. */
  function faceDeck(port) {
    const all = Media.items("port", port, "", true), has = role => all.filter(i => (i.r || []).includes(role));
    const asking = shuffle(has("mayor_ask"));
    if (asking.length) {
      const bold = asking.filter(i => !(i.g || []).includes("clean"));  // the clean one is for family screens
      return bold.length ? bold : asking;
    }
    const seen = new Set(), deck = [];
    shuffle(has("mayor")).concat(shuffle(has("mayor_congrats"))).forEach(i => { if (!seen.has(i.id)) { seen.add(i.id); deck.push(i); } });
    const bare = deck.filter(i => !(i.g || []).includes("clean"));      // the clean copy of a nude is for family screens
    return bare.length >= 3 ? bare : deck;
  }
  function faceMarkup(item) {
    if (!item) return "";
    if (item.t === "video") {
      return `<video class="mcn-face mcn-clip" src="${esc(item.u)}"${item.po ? ` poster="${esc(item.po)}"` : ""} muted autoplay loop playsinline preload="auto" disablepictureinpicture></video>`;
    }
    return `<img class="mcn-face" src="${esc(item.u)}" alt="">`;
  }
  function showFace(i) {
    if (!face || !face.deck.length || !screen) return;
    face.i = i % face.deck.length;
    const host = screen.querySelector(".mcn-who"), old = host && host.querySelector(".mcn-face");
    if (!old) return;
    old.insertAdjacentHTML("afterend", faceMarkup(face.deck[face.i]));
    if (old.nextElementSibling) old.nextElementSibling.classList.add("mcn-in");
    setTimeout(() => old.remove(), 900);
  }

  const SAY_ICON = `<svg viewBox="0 0 40 40" aria-hidden="true"><circle class="mcn-say-ring" cx="20" cy="20" r="17"/><path class="mcn-say-horn" d="M10 17h5l7-6v18l-7-6h-5z"/><path class="mcn-say-wave" d="M26 15q5 5 0 10M30 11q9 9 0 18"/></svg>`;
  const lineOf = () => (typeof S !== "undefined" && S && S.voice && S.voice.mayor_commission) || null;

  /* One buyer: where, how much, what else it wins and costs, and the button that takes that side. */
  function sideHtml(c, key) {
    const s = c.sides[key], md = "md." + c.dilemma + ".", where = nameOf(s.port);
    const gains = [s.rep_there ? te("mcn.gain", { n: s.rep_there, port: where }) : "",
      s.rep ? te("mcn.gain", { n: s.rep, port: nameOf(c.port) }) : "", s.perk_text ? esc(s.perk_text) : "",
      s.permit ? te("mcn.permit") : ""].filter(Boolean);
    const losses = s.snubs.map(x => te("mcn.loss", { n: "\u2212" + x.points, port: nameOf(x.port) }));
    return `<article class="mcn-evidence mcn-side">
        <h3>${te("mcn.in", { port: where })}</h3>
        <p class="mcn-net"><span>${te("mcn.pays")}</span><b>${money(s.fee)}</b>${s.times > 1 ? `<small>${te("mcn.times", { n: s.times.toLocaleString() })}</small>` : ""}</p>
        <ul>${gains.map(x => `<li class="up">${x}</li>`).join("")}${losses.map(x => `<li class="dn">${x}</li>`).join("")}</ul>
        <p class="mcn-tip">${te("mcn.due", { date: s.due_date, months: s.months })}</p>
        ${s.buy ? `<p class="mcn-tip">${jobBuy({ buy: s.buy })}</p>` : ""}
        <button type="button" class="mcn-go" data-op="${key}" disabled>${te(md + key)} <span aria-hidden="true">&rarr;</span></button>
      </article>`;
  }
  function cardHtml(c) {
    const home = nameOf(c.port);
    if (c.card) {
      return `<section class="mcn-report mcn-card mcn-blow" role="dialog" aria-modal="true" aria-labelledby="mcn-title">
        <header><p class="eyebrow">${te("mcn.revenge_eyebrow", { port: home })}</p>
          <div class="mcn-heading"><h2 id="mcn-title">${te("mcn.revenge_title")}</h2></div></header>
        <div class="mcn-evidence"><p class="mcn-what">${esc(c.what)}</p></div>
        <footer class="mcn-acts"><button type="button" class="mcn-go" data-op="ok" disabled>${te("mcn.back")} <span aria-hidden="true">&rarr;</span></button></footer>
      </section>`;
    }
    const md = "md." + c.dilemma + ".", good = (D.goods[c.good] || {}).name || c.good;
    return `<section class="mcn-report mcn-card" role="dialog" aria-modal="true" aria-labelledby="mcn-title">
        <header><p class="eyebrow">${te("mcn.eyebrow", { port: home })}</p>
          <div class="mcn-heading"><h2 id="mcn-title">${te(md + "title")}</h2></div>
          <p class="mcn-reason">${te(md + "story")}</p>
          <p class="mcn-ask">${te("mcn.ask", { qty: c.qty.toLocaleString(), good })}</p></header>
        <div class="mcn-sides">${sideHtml(c, "a")}${sideHtml(c, "b")}</div>
        <footer class="mcn-acts">${c.revenge ? `<p class="mcn-warning">${te("mcn.warning")}</p>` : ""}
          <button type="button" class="mcn-go mcn-quiet" data-op="decline" disabled>${te("mcn.decline")}</button>
        </footer>
      </section>`;
  }
  function whoHtml(c) {
    const who = castOf(WHO + "_" + c.port).name ? castOf(WHO + "_" + c.port) : castOf(WHO), first = face.deck[0] ? faceMarkup(face.deck[0]).replace('class="mcn-face', 'class="mcn-face mcn-in')
      : who.portrait ? `<img class="mcn-face" src="${esc(who.portrait)}" alt="">` : "";
    return `<figure class="mcn-persona mcn-who${first ? "" : " nopic"}" style="--who:${esc(who.color || "var(--deck-brass)")}">${first}
        <figcaption class="mcn-quote mcn-line"><p>“${esc(c.say)}”</p>
          <button type="button" class="mcn-say" data-say aria-label="${te("mcn.hear")}">${SAY_ICON}</button>
        </figcaption></figure>`;
  }

  function say() {
    const v = lineOf();
    if (!(v && v.clip && typeof Voice !== "undefined" && Voice.enabled() && !Voice.muted())) return;
    Voice.say([Object.assign({ tag: "mayor-commission:" + call.key, text: v.text }, v.clip)], { group: "mayor-commission", front: true });
  }

  function build(c) {
    face = { deck: faceDeck(c.port), i: 0 };
    screen = document.createElement("div");
    screen.id = "mayor-commission-screen";
    screen.className = "mcn-screen mcn-screen";
    const item = Media.choose("port", c.port, "night", { slot: "mayor-commission-night" }) || Media.choose("port", c.port, "banner", { slot: "mayor-commission" });
    const bg = (item && item.t === "image" && item.u) || "";
    screen.innerHTML = `<div class="mcn-bg"${bg ? ` style="background-image:url('${esc(bg)}')"` : ""}></div><div class="mcn-shade"></div>
      <div class="mcn-layout mcn-result">${whoHtml(c)}${cardHtml(c)}</div>`;
    screen.addEventListener("click", e => {
      const b = e.target.closest(".mcn-go");
      if (b) { if (!b.disabled) press(b.dataset.op); return; }
      if (e.target.closest("[data-say]")) say();
    });
    document.body.appendChild(screen);
    document.body.classList.add("in-mayor-commission");
    swapTimer = setInterval(() => { if (!document.hidden && face && face.deck.length > 1) showFace(face.i + 1); }, SWAP_MS);
  }
  const buttons = off => { if (screen) screen.querySelectorAll(".mcn-go").forEach(b => { b.disabled = off; }); };
  function arm() {
    if (!screen || busy) return;
    const wait = ARM_MS - (Date.now() - call.openedAt);
    if (wait > 0) { clearTimeout(armTimer); armTimer = setTimeout(arm, wait + 50); return; }
    buttons(false);
  }
  async function press(op) {
    if (busy || !call) return;
    busy = true;
    buttons(true);
    const ok = await act("mayor_commission_ack", { op });
    busy = false;
    if (!ok) buttons(false);                 // refused (say, the fleet is cleared to sail): she waits for another answer
  }
  function teardown() {
    clearTimeout(armTimer);
    clearInterval(swapTimer); swapTimer = null;
    if (call && typeof Voice !== "undefined") Voice.drop("mayor-commission");
    call = null; face = null;
    if (screen) { screen.remove(); screen = null; }
    document.body.classList.remove("in-mayor-commission");
  }

  function sync(inGame, canShow) {
    const c = inGame && S && S.me && S.phase !== "lobby" && S.me.mayor_commission;
    if (!c) { if (screen) teardown(); return; }
    if (!screen && !canShow) return;
    const key = [c.card ? "R" : "M", S.game_id || "", c.id, c.turn].join("|");
    if (call && call.key === key) return;
    if (screen) teardown();
    call = { key, openedAt: Date.now() };
    build(c);
    if (!told.has(key)) { remember(key); say(); }
    arm();
  }

  return { sync, busy: () => !!screen };
})();
