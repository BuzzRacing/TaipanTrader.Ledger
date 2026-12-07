/* Captain button > Options. Uses the player screen's state and shared media library.
   Pages: Sound (opens first) and Table settings. The x in the title bar closes it. Exit Game sits at the foot of Table settings. */
"use strict";

const Options = (() => {
  const KEY_SECS = "seatrader_bg_secs", KEY_DIM = "seatrader_bg_dim", KEY_FAMILY = "seatrader_family", KEY_BRIEF = "seatrader_brief", KEY_IMG = "seatrader_images_only";
  const ICONS = {
    table: '<path d="M4 9h16v5H4zM6 14v7M18 14v7M8 9V4h8v5"/>',
    sound: '<path d="M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11"/>',
  };
  let dlg = null, info = null, mayorTimer = null, page = "table", opener = null, flip = null, pairs = [], pairIdx = 0;
  let mayors = [], mayorIndex = 0, exiting = false;

  const get = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const put = (k, v) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* private mode */ } };
  const tx = (key, fallback, vars) => {
    const s = typeof T !== "undefined" && T[key] != null ? t(key, vars) : fallback.replace(/\{(\w+)\}/g, (_, k) => (vars || {})[k] ?? "");
    return esc(s);
  };

  /* Background settings saved on this device keep applying (their controls left Options on 20 Nov 2026). */
  function applyBg() {
    const st = document.documentElement.style, secs = get(KEY_SECS), dim = get(KEY_DIM);
    if (secs) st.setProperty("--amb-seconds", String(parseInt(secs, 10))); else st.removeProperty("--amb-seconds");
    if (dim) st.setProperty("--amb-dim", String(parseInt(dim, 10) / 100)); else st.removeProperty("--amb-dim");
  }
  applyBg();

  /* ------------------------------------------- the Family Friendly picture -- */
  /* One square picture of a persona, Safe on one face and Unsafe on the other. Each time Options opens it picks a
     persona that has BOTH a safe and an unsafe picture tagged "nsfw-or-safe" in the Media Library (see
     Queue_Family_Flip_Pictures.bat); tapping the picture flips it and switches Family Friendly on this screen.
     Safe or unsafe is told by the NSFW flag: a picture the family-friendly library leaves out is the unsafe one. */
  const FLIP_TAG = "nsfw-or-safe";
  const pickOne = list => list[Math.floor(Math.random() * list.length)];
  const stillsOnly = () => (typeof Media !== "undefined" && Media.imagesOnly && Media.imagesOnly()) ||
    (typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches);
  // A face plays one of its clips when it has any (and this screen allows clips), else shows a picture.
  const pickFace = list => {
    if (!list.length) return null;
    const clips = list.filter(it => it.t === "video"), it = pickOne(clips.length ? clips : list);
    return { u: it.u, t: it.t, po: it.po || "" };
  };

  /* A picture, or a clip: muted and looping over the picture it was made from. */
  function shot(m, cls) {
    const c = cls ? ` class="${cls}"` : "";
    if (!m || !m.u) return "";
    if (m.t === "video") return `<video${c} src="${esc(m.u)}"${m.po ? ` poster="${esc(m.po)}"` : ""} muted autoplay loop playsinline preload="auto" disablepictureinpicture aria-hidden="true"></video>`;
    return `<img${c} src="${esc(m.u)}" alt="">`;
  }

  async function loadFlip() {
    const current = dlg;
    let all = null, fam = null;
    try {
      [all, fam] = await Promise.all([fetch("/api/info").then(r => r.json()), fetch("/api/info?family=1").then(r => r.json())]);
    } catch (e) { /* offline: the card shows without a picture */ }
    if (!current || dlg !== current || !all || !fam) return;
    const persons = m => (m && m.items && m.items.persona) || {};
    const safeIds = new Set();
    Object.values(persons(fam.media)).forEach(list => list.forEach(it => safeIds.add(it.id)));
    const tableFam = !!(all.media && all.media.family);
    const still = stillsOnly();
    const tagged = it => (it.t === "image" || (it.t === "video" && !still)) && (it.g || []).some(g => String(g).indexOf(FLIP_TAG) >= 0);
    pairs = [];
    for (const [cid, list] of Object.entries(persons(all.media))) {
      const t = list.filter(tagged), safe = t.filter(it => safeIds.has(it.id)), unsafe = t.filter(it => !safeIds.has(it.id));
      if (!(safe.length && (unsafe.length || tableFam))) continue;
      const cast = (typeof VS !== "undefined" && VS.cast && VS.cast[cid]) || {};
      pairs.push({ cid, name: cast.name || "", safe, unsafe });
    }
    if (!pairs.length) return;
    pairs.sort((a, b) => a.name.localeCompare(b.name));      // the slider walks them in name order
    const kept = flip ? pairs.findIndex(p => p.cid === flip.cid) : -1;
    pairIdx = kept >= 0 ? kept : Math.floor(Math.random() * pairs.length);       // still opens on a surprise
    pickPersona(pairIdx);
    draw(["table"]);
  }

  /* Make pair i the one on show: a fresh Safe and Unsafe picture from that persona. */
  function pickPersona(i) {
    pairIdx = Math.max(0, Math.min(pairs.length - 1, i));
    const p = pairs[pairIdx];
    flip = { cid: p.cid, name: p.name, safe: pickFace(p.safe), unsafe: pickFace(p.unsafe) };
    [flip.safe, flip.unsafe].forEach(m => { if (m && m.t !== "video") new Image().src = m.u; });
  }

  /* The slider moved: swap the pictures and the name in place (no redraw, so the thumb keeps its drag). */
  function setPersona(i) {
    if (!dlg || !pairs.length) return;
    pickPersona(i);
    const blanks = dlg.querySelectorAll(".op-flip-face");
    const faces = [flip.safe, flip.unsafe];
    blanks.forEach((face, n) => {
      const m = faces[n];
      if (!m) return;
      const old = face.querySelector("img, video, .op-flip-blank"), tmp = document.createElement("span");
      tmp.innerHTML = shot(m, "");
      if (old) old.replaceWith(tmp.firstElementChild); else face.prepend(tmp.firstElementChild);
    });
    const name = dlg.querySelector(".op-persona-pick-name"), count = dlg.querySelector(".op-persona-pick-count");
    if (name) name.textContent = flip.name;
    if (count) count.textContent = `${pairIdx + 1} / ${pairs.length}`;
  }

  function flipFace(kind, m, side) {
    const word = kind === "safe" ? tx("opt.safe", "Safe") : tx("opt.unsafe", "Unsafe");
    return `<span class="op-flip-face op-flip-${side}">${m ? shot(m, "") : `<span class="op-flip-blank"></span>`}<em class="op-flip-tag ${kind}">${word}</em></span>`;
  }

  function flipHtml(safeNow, locked) {
    const f = flip || {};
    const state = safeNow ? tx("opt.safe", "Safe") : tx("opt.unsafe", "Unsafe");
    return `<figure class="op-flip-wrap"><button type="button" class="op-flip${safeNow ? "" : " is-unsafe"}" data-op="famflip" ${locked ? "disabled" : ""} aria-pressed="${safeNow}"
        aria-label="${tx("opt.flip_label", "Family Friendly: {state}. Tap to switch.", { state })}">
        <span class="op-flip-inner">${flipFace("safe", f.safe, "front")}${locked ? "" : flipFace("unsafe", f.unsafe, "back")}</span></button>
      ${pairs.length > 1 ? `<div class="op-persona-pick">
        <div class="op-persona-pick-line"><span class="op-persona-pick-name">${esc(f.name || "")}</span><span class="op-persona-pick-count">${pairIdx + 1} / ${pairs.length}</span></div>
        <input type="range" class="op-persona-slider" data-op="persona" min="0" max="${pairs.length - 1}" step="1" value="${pairIdx}"
          aria-label="${tx("opt.persona_slider", "Browse the other personas")}" aria-valuetext="${esc(f.name || "")}">
      </div>` : (f.name ? `<figcaption>${esc(f.name)}</figcaption>` : "")}</figure>`;
  }

  /* Family Friendly on this screen, applied live: the choice is saved, the picture, switch and Safe / Unsafe word
     change at once, and the player screen re-opens its stream and fetches its info again in the new mode
     (connect and refreshInfo in player.js), so nothing reloads and Options stays open. */
  let applying = false, again = false;
  async function applyFamily() {
    try {
      if (typeof reloading !== "undefined") for (let i = 0; i < 30 && reloading; i++) await new Promise(r => setTimeout(r, 100));
      if (typeof connect === "function") connect();
      if (typeof refreshInfo === "function") await refreshInfo();
    } catch (e) { /* the next state brings the screen into line */ }
    const identity = dlg && dlg.querySelector(".op-identity");
    if (identity) identity.innerHTML = identityHtml();
  }
  function queueApply() {
    if (applying) { again = true; return; }
    applying = true;
    (async () => { do { again = false; await applyFamily(); } while (again); applying = false; })();
  }
  function setFamily(on) {
    put(KEY_FAMILY, on ? "1" : null);
    if (dlg) {
      const card = dlg.querySelector(".op-flip"), box = dlg.querySelector("[data-op=family]"), word = dlg.querySelector(".op-fam-state");
      if (card) { card.classList.toggle("is-unsafe", !on); card.setAttribute("aria-pressed", String(on)); }
      if (box) box.checked = on;
      if (word) { word.className = "op-fam-state " + (on ? "safe" : "unsafe"); word.innerHTML = on ? tx("opt.safe", "Safe") : tx("opt.unsafe", "Unsafe"); }
    }
    queueApply();
  }

  /* ------------------------------------------------ full screen, no borders -- */
  /* The browser's own full screen (like F11): no tabs, address bar or window frame. Entering needs a tap, which is
     why it is a button. Esc or "Exit full screen" leaves it. Some phone browsers (iPhone Safari) do not allow it. */
  const fsEl = () => document.fullscreenElement || document.webkitFullscreenElement || null;
  const fsCan = () => !!(document.fullscreenEnabled || document.webkitFullscreenEnabled);
  function fsEnter() {
    const el = document.documentElement, go = el.requestFullscreen || el.webkitRequestFullscreen;
    try { const p = go && go.call(el); if (p && p.catch) p.catch(() => {}); } catch (e) { /* refused */ }
  }
  function fsExit() {
    const out = document.exitFullscreen || document.webkitExitFullscreen;
    try { const p = out && out.call(document); if (p && p.catch) p.catch(() => {}); } catch (e) { /* ignore */ }
  }
  function fsHtml() {
    const can = fsCan(), on = !!fsEl();
    return `<div class="op-fs"><h4>${tx("opt.fs_title", "Full screen")}</h4>
      <p class="op-fam-state ${on ? "safe" : "unsafe"}">${on ? tx("opt.fs_on", "Full screen, no borders") : tx("opt.fs_off", "Windowed")}</p>
      <div class="op-fs-btns">
        <button type="button" class="op-btn" data-op="fs_enter" ${can && !on ? "" : "disabled"}>${tx("opt.fs_enter", "Full screen, no borders")}</button>
        <button type="button" class="op-btn" data-op="fs_exit" ${on ? "" : "disabled"}>${tx("opt.fs_exit", "Exit full screen")}</button>
      </div>
      <p class="op-note">${can ? tx("opt.fs_note", "Hides the browser's tabs, address bar and window borders on this screen. Press Esc to leave it too.")
        : tx("opt.fs_none", "This browser does not allow full screen. On an iPhone or iPad, use Share > Add to Home Screen to open the game without borders.")}</p></div>`;
  }
  /* ----------------------------------------------------- pictures or clips -- */
  function picturesHtml() {
    if (typeof Media === "undefined" || !Media.setImagesOnly) return "";
    const still = Media.imagesOnly();
    return `<div class="op-fs op-pics"><h4>${tx("opt.pictures", "Pictures")}</h4>
      <p class="op-fam-state ${still ? "unsafe" : "safe"}">${still ? tx("opt.pictures_images", "Images only") : tx("opt.pictures_video", "Video ok")}</p>
      <div class="op-fs-btns">
        <button type="button" class="op-btn" data-op="pics_video" aria-pressed="${!still}" ${still ? "" : "disabled"}>${tx("opt.pictures_video", "Video ok")}</button>
        <button type="button" class="op-btn" data-op="pics_still" aria-pressed="${still}" ${still ? "disabled" : ""}>${tx("opt.pictures_images", "Images only")}</button>
      </div>
      <p class="op-note">${tx("opt.pictures_note", "Images only shows a still wherever a moving clip would play. This screen only.")}</p></div>`;
  }
  function setPictures(still) {
    Media.setImagesOnly(still);
    draw(["table"]);
    dlg.querySelector(`[data-op="${still ? "pics_video" : "pics_still"}"]`)?.focus();
    const identity = dlg.querySelector(".op-identity");
    if (identity) identity.innerHTML = identityHtml();
    loadFlip();
  }

  ["fullscreenchange", "webkitfullscreenchange"].forEach(ev => document.addEventListener(ev, () => { if (dlg) draw(["table"]); }));

  /* ------------------------------------------------------------ exit game -- */
  /* Closes this screen only: the server and the House carry on. A browser may refuse to close a window it did not
     open (an ordinary tab, a phone); then a curtain covers the game and says to close it by hand. */
  function exitHtml() {
    return `<div class="op-fs op-quit"><h4>${tx("opt.exit", "Exit Game")}</h4>
      <p class="op-note">${tx("opt.exit_note", "Closes the game on this screen only. Your House stays in the game, and the table waits for you to set sail.")}</p>
      <div class="op-fs-btns">${exiting
        ? `<button type="button" class="op-btn" data-op="exit_yes">${tx("opt.exit_yes", "Leave this screen")}</button>
           <button type="button" class="op-btn" data-op="exit_no">${tx("opt.exit_no", "Stay")}</button>`
        : `<button type="button" class="op-btn" data-op="exit_ask">${tx("opt.exit", "Exit Game")}</button>`}</div></div>`;
  }

  function leave() {
    close();
    try { if (typeof stream !== "undefined" && stream) stream.close(); } catch (e) { /* already closed */ }
    try { if (typeof Voice !== "undefined") Voice.stop(); } catch (e) { /* ignore */ }
    try { if (typeof SeaAudio !== "undefined") SeaAudio.shutdown(); } catch (e) { /* ignore */ }
    window.close();
    setTimeout(() => { if (!window.closed) curtain(); }, 300);
  }

  function curtain() {
    if (fsEl()) fsExit();                    // so the browser's own close button can be reached
    const c = document.createElement("div");
    c.className = "op-curtain";
    c.innerHTML = `<div><p class="op-eyebrow">${esc(typeof brandName === "function" && D && D.brand ? brandName(D.brand) : "")}</p>
      <h2>${tx("opt.exit_done", "You have left the game on this screen.")}</h2>
      <p>${tx("opt.exit_done_note", "Your House is still in the game. The table waits for you to set sail.")}</p>
      <p>${tx("opt.exit_close", "To finish, close this browser window (Alt+F4 or Ctrl+W).")}</p>
      <button type="button" class="primary">${tx("opt.rejoin", "Take the helm again")}</button></div>`;
    c.querySelector("button").addEventListener("click", () => location.reload());
    document.body.appendChild(c);
  }

  function tableHtml() {
    const tableFam = info ? info.table_family : (D && D.rating === "family" && !D.screen_family);
    const safeNow = !!(tableFam || screenFamily());
    return `<div class="op-fam"><div class="op-fam-text">
        <h4>${tx("opt.family_title", "Family Friendly")}</h4>
        <p class="op-fam-state ${safeNow ? "safe" : "unsafe"}">${safeNow ? tx("opt.safe", "Safe") : tx("opt.unsafe", "Unsafe")}</p>
        <label class="op-switch${tableFam ? " locked" : ""}">
          <input type="checkbox" data-op="family" ${safeNow ? "checked" : ""} ${tableFam ? "disabled" : ""}>
          <span>${tx("opt.family", "Family-friendly on this screen")}</span></label>
        <p class="op-note">${tableFam ? tx("opt.family_table", "Family-friendly is on for the whole table (set in Admin).")
          : tx("opt.family_note", "Hides NSFW pictures and uses the family names of cargo on this screen only. Spoken lines stay as the table has them.")}</p>
        ${tableFam ? "" : `<p class="op-hint">${tx("opt.flip_hint", "Tap the picture to switch.")}</p>`}
      </div>${flipHtml(safeNow, !!tableFam)}</div>${picturesHtml()}${fsHtml()}${exitHtml()}`;
  }

  function soundHtml() {
    return typeof SeaAudio !== "undefined" && typeof SeaAudioPanel !== "undefined"
      ? SeaAudioPanel.html((k, f) => tx(k, f))
      : `<p class="op-note">${tx("snd.none", "Sound is not available on this screen.")}</p>`;
  }

  function section(id, title, body) {
    return `<section class="op-sec op-${id}" id="op-panel-${id}" role="tabpanel" aria-labelledby="op-tab-${id}" tabindex="0" ${id === page ? "" : "hidden"}><h3>${title}</h3><div data-sec="${id}">${body}</div></section>`;
  }

  function personaHtml() {
    const entry = mayors[mayorIndex];
    if (!entry) return "";
    const [portId, port] = entry, who = VS.cast[port.officer];
    const art = Media.html("persona", port.officer, "portrait", "op-persona-image", who.portrait || "", { mode: "fixed", strict: true, slot: "options-mayor" });
    const welcomes = {
      hongkong: "Welcome to Hong Kong, Captain {name}. May our harbour be the beginning of a prosperous voyage.",
      shanghai: "Welcome to Shanghai, Captain {name}. Our busy wharves have room for you and your ambitions.",
      nagasaki: "Welcome to Nagasaki, Captain {name}. May you find good company and fair trade beside our sheltered waters.",
      manila: "Welcome to Manila, Captain {name}. A warm harbour and a world of opportunity await you here.",
      saigon: "Welcome to Saigon, Captain {name}. Come ashore and enjoy the hospitality of our river port.",
      bangkok: "Welcome to Bangkok, Captain {name}. May the river bring you good fortune and lasting friendships.",
      singapore: "Welcome to Singapore, Captain {name}. The world's sea roads meet here, and we are delighted you have joined us.",
      batavia: "Welcome to Batavia, Captain {name}. May your stay be pleasant and your holds leave full of promise.",
      calcutta: "Welcome to Calcutta, Captain {name}. Our river is your road to new friends and flourishing trade.",
      foochow: "Welcome to Foochow, Captain {name}. May our tea country and welcoming quays reward your journey.",
    };
    return `<figure class="op-persona">${art}<figcaption><span>${tx("opt.mayor", "Mayor of {port}", { port: port.name })}</span>
      <strong>${esc(who.name)}</strong></figcaption></figure>
      <div class="op-welcome"><p>${tx("opt.welcome." + portId, welcomes[portId] || "Welcome to {port}, Captain {name}. May your visit bring good friends and fair trade.", { port: port.name, name: S.me.name })}</p></div>`;
  }

  function identityHtml() {
    const me = (S && S.me) || {}, faces = Faces.of(me);
    const fits = p => !(screenFamily() && p.nsfw) && !(p.type === "video" && stillsOnly());
    const portrait = info && (info.portraits || []).find(p => p.primary && fits(p));
    const pic = portrait ? { u: portrait.url, t: portrait.type, po: portrait.poster } : { u: faces.portrait, t: "image" };
    return `<figure class="op-persona">${shot(pic, "op-persona-image")}<figcaption><span>${tx("opt.captain", "My Captain")}</span>
      <strong>${esc((info && info.captain && info.captain.name) || me.name || "")}</strong></figcaption></figure>
      <div class="op-welcome"><span class="op-eyebrow">${tx("opt.house", "My House")}</span><p>${esc((info && info.house && info.house.name) || me.firm || "")}</p></div>`;
  }

  function selectPage(id) {
    page = id;
    dlg.querySelectorAll("[data-page]").forEach(b => {
      const active = b.dataset.page === id;
      b.setAttribute("aria-selected", String(active)); b.tabIndex = active ? 0 : -1;
    });
    dlg.querySelectorAll("[role=tabpanel]").forEach(p => { p.hidden = p.id !== "op-panel-" + id; });
    dlg.querySelector(".op-body").scrollTop = 0;
  }

  function draw(only) {
    if (!dlg) return;
    const parts = { table: tableHtml, sound: soundHtml };
    for (const k of only || Object.keys(parts)) {
      const el = dlg.querySelector(`[data-sec="${k}"]`);
      if (!el) continue;
      const html = parts[k]();
      if (el.dataset.html !== html) { el.innerHTML = html; el.dataset.html = html; }
    }
  }

  async function load() {
    const current = dlg;
    try {
      const r = await fetch("/api/options?token=" + encodeURIComponent(token || ""));
      const res = await r.json();
      if (!current || dlg !== current) return;
      if (res.ok) info = res;
    } catch (e) { /* offline: keep what we have */ }
    if (dlg !== current) return;
    draw(["table"]);
    const identity = dlg && dlg.querySelector(".op-identity");
    if (identity) identity.innerHTML = identityHtml();
  }

  function onClick(e) {
    const nav = e.target.closest("[data-page]");
    if (nav) return selectPage(nav.dataset.page);
    const b = e.target.closest("[data-op]");
    if (!b || b.tagName === "FORM" || b.tagName === "INPUT") return;
    const op = b.dataset.op;
    if (op === "close") return close();
    if (op === "fs_enter") { if (!b.disabled) fsEnter(); return; }
    if (op === "fs_exit") { if (!b.disabled) fsExit(); return; }
    if (op === "pics_video" || op === "pics_still") { if (!b.disabled) setPictures(op === "pics_still"); return; }
    if (op === "exit_ask" || op === "exit_no") {
      exiting = op === "exit_ask"; draw(["table"]);
      dlg.querySelector(`[data-op="${exiting ? "exit_no" : "exit_ask"}"]`)?.focus();
      return;
    }
    if (op === "exit_yes") return leave();
    if (op === "famflip") {
      if (!b.disabled) setFamily(!screenFamily());       // back and forth on every tap
      return;
    }
    if (op.indexOf("snd_") === 0) {          // the Sound tab's own buttons (Test, Full/Brief dialogue)
      if (typeof SeaAudioPanel !== "undefined" && SeaAudioPanel.click(e) && op === "snd_brief") draw(["sound"]);
    }
  }

  function onInput(e) {
    const el = e.target, op = el.dataset && el.dataset.op;
    if (el.dataset && el.dataset.snd) { if (typeof SeaAudioPanel !== "undefined") SeaAudioPanel.input(e); return; }
    if (op === "family" && e.type === "change") {
      setFamily(el.checked);
    }
    if (op === "persona") setPersona(parseInt(el.value, 10) || 0);
  }

  function open() {
    if (dlg) return;
    info = null; flip = null; pairs = []; pairIdx = 0; page = "sound"; exiting = false; opener = document.activeElement;
    mayors = Object.entries(D.ports || {}).filter(([, p]) => p.officer && VS.cast && VS.cast[p.officer]);
    mayorIndex = Math.floor(Math.random() * mayors.length);
    dlg = document.createElement("dialog");
    dlg.className = "op";
    dlg.setAttribute("aria-labelledby", "op-title");
    dlg.innerHTML = `<div class="op-card">
      <header class="op-head"><div><p class="op-eyebrow">${esc(typeof brandName === "function" && D && D.brand ? brandName(D.brand) : "")}</p>
        <h2 id="op-title">${tx("opt.eyebrow", "The Captain's Options")}</h2></div>
        <button type="button" class="op-x" data-op="close" aria-label="${tx("opt.close", "Close")}">&times;</button></header>
      <aside class="op-companion">${personaHtml()}</aside>
      <div class="op-workspace"><aside class="op-identity">${identityHtml()}</aside>
      <div class="op-settings"><nav class="op-nav" role="tablist" aria-label="${tx("opt.eyebrow", "The Captain's Options")}">
      ${[["sound", "opt.sound", "Sound"], ["table", "opt.table", "Table settings"]].map(([id, key, label]) => `<button type="button" role="tab" id="op-tab-${id}" aria-controls="op-panel-${id}" aria-selected="${id === page}" aria-label="${tx(key, label)}" title="${tx(key, label)}" tabindex="${id === page ? 0 : -1}" data-page="${id}"><svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[id]}</svg></button>`).join("")}</nav>
      <div class="op-body">
        ${section("sound", tx("opt.sound", "Sound"), "")}
        ${section("table", tx("opt.table", "Table settings"), "")}
      </div></div></div>
    </div>`;
    dlg.addEventListener("click", e => { if (e.target === dlg) close(); else onClick(e); });
    dlg.addEventListener("input", onInput);
    dlg.addEventListener("change", onInput);
    dlg.addEventListener("keydown", e => {
      if (!e.target.matches("[role=tab]") || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
      e.preventDefault();
      const tabs = [...dlg.querySelectorAll("[role=tab]")], i = tabs.indexOf(e.target);
      const next = e.key === "Home" ? 0 : e.key === "End" ? tabs.length - 1 : (i + (e.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length;
      selectPage(tabs[next].dataset.page); tabs[next].focus();
    });
    dlg.addEventListener("close", () => { if (dlg) close(); });
    document.body.appendChild(dlg);
    draw();
    dlg.showModal();
    load();
    loadFlip();
    if (mayors.length > 1) mayorTimer = setInterval(() => {
      mayorIndex = (mayorIndex + 1) % mayors.length;
      dlg.querySelector(".op-companion").innerHTML = personaHtml();
    }, 12000);
  }

  function close() {
    clearInterval(mayorTimer);
    const d = dlg;
    dlg = null;
    if (d) { try { if (d.open) d.close(); } catch (e) { /* ignore */ } d.remove(); }
    if (typeof render === "function") render();
    const focus = opener && opener.isConnected && opener !== document.body ? opener : document.querySelector('[data-act="me"]');
    if (focus) focus.focus({ preventScroll: true });
  }

  return { open, close, isOpen: () => !!dlg };
})();
