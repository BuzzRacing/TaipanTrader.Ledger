"use strict";

/* The screens before and after a game (Registration, the lobby, the finish). Every picture and clip on them
   comes from the same library as the game screens (common.js loadInfo -> Media), so the table's rating, this
   screen's Family-friendly switch and its Images-only switch (Options) rule them exactly as they rule the game. */
const Thresholds = (() => {
  let captains = [], version, busy = false, failed = false;
  let book = null, game, bookBusy = false, bookFailed = false;
  const active = () => S && (!S.me || S.phase === "lobby" || S.phase === "ended");
  function redraw() { if (active()) render(); }
  /* The Captains and their Houses, to put a face and a crest to each seat in the roster. */
  function ensure() {
    if (version !== S.cfg) { version = S.cfg; captains = []; failed = false; }
    if (busy || captains.length || failed) return;
    busy = true;
    const requested = version;
    fetch("/api/captains").then(r => { if (!r.ok) throw new Error("Captain list request failed"); return r.json(); }).then(list => {
      if (!list.ok) throw new Error("Captain list unavailable");
      if (S.cfg === requested) captains = list.captains || [];
    }).catch(error => {
      if (S.cfg === requested) failed = true;
      console.error("Threshold captain faces:", error);
    }).finally(() => { busy = false; redraw(); });
  }
  const placeholder = (name, cls = "") => `<span class="art-placeholder ${esc(cls)}" role="img" aria-label="${esc(name)}">${esc(capInitials(name))}</span>`;
  /* A Captain's portrait or a House's crest as the game shows it, by the Media Library's rules for that kind. */
  function face(c, cls = "") { return (c?.cid && Media.html("captain", c.cid, "", cls, "")) || ""; }
  function crest(h, cls = "") { return (h?.hid && Media.html("house", h.hid, "", cls, "")) || ""; }
  /* A seat's own picture from the game state, shown only if this screen may show it. */
  function seatImage(url, name, cls = "") { return Media.allowed(url) ? `<img class="${esc(cls)}" src="${esc(url)}" alt="${esc(name)}">` : ""; }
  function captainOf(p) {
    const c = captains.find(c => c.name.toLowerCase() === String(p.name).toLowerCase());
    return { c, h: c?.houses?.find(h => h.name.toLowerCase() === String(p.firm).toLowerCase()) };
  }
  function portraitOf(p, cls = "") {
    const { c } = captainOf(p);
    return face(c, cls) || seatImage(p.portrait, p.name, cls) || placeholder(p.name, cls);
  }
  function crestOf(p, cls = "") {
    const { h } = captainOf(p);
    return crest(h, cls) || seatImage(p.crest, p.firm, cls) || placeholder(p.firm, cls);
  }
  function roster() {
    if (!S.players.length) return `<p class="muted">${te("join.none")}</p>`;
    return `<ul class="roster">${S.players.map(p => `<li>${portraitOf(p)}<span><b>${esc(p.firm)}</b><small>${esc(p.name)}${p.host ? " · " + te("w.host") : ""}</small></span><span class="state">${te(p.present ? "threshold.connected" : "w.away")}</span></li>`).join("")}</ul>`;
  }
  /* The persona beside the work, by the same rules as a persona on the game screens: her profile pictures and
     clips in turn. A tag set in the Media Library (Registration: "registration") keeps her to the pictures and
     clips carrying it, whenever this screen may show at least one of them. */
  function persona(id, quote, tag) {
    const c = VS.cast?.[id] || {}, name = c.name || t("threshold.host");
    const opts = { video: true };
    const tagged = tag && Media.has("persona", id, "", Object.assign({ tag }, opts));
    const art = Media.html("persona", id, "", "", Media.allowed(c.portrait) ? c.portrait : "", tagged ? Object.assign({ tag }, opts) : opts) || placeholder(name);
    return `<aside class="persona">${art}<div class="persona-copy"><div class="eyebrow">${esc(c.title || "")}</div><h2>${esc(c.name || "")}</h2><p>${te(quote)}</p></div></aside>`;
  }
  function still(kind, subject) {
    const list = Media.items(kind, subject, "", false);
    return (list.find(i => i.r?.includes("portrait")) || list[0])?.u || "";
  }
  function shell(kind, id, quote, content, status, tag) {
    ensure();
    const logo = still("brand", "favicon") || "/assets/branding/taipan-trader-mark.svg";
    const background = still("brand", "page_bg");
    const utilities = `<footer class="footer"><span>${th("join.url", {url: "<b>" + esc(S.join_url) + "</b>"})}</span><a href="/manual/purse">${te("man.m3.entry")}</a><a href="/board" target="_blank" rel="noopener">${te("threshold.board")}</a></footer>`;
    return `<div class="threshold ${kind}"${background ? ` style="--threshold-bg:url('${esc(background)}')"` : ""}><div class="shell"><header class="brand"><div class="brand-left">${logo ? `<img src="${esc(logo)}" alt="">` : ""}<div><div class="wordmark">${esc(brandName(D.brand))}</div><div class="caption">${esc(D.brand.tagline)}</div></div></div><span class="pill">${status}</span></header><main class="stage">${persona(id, quote, tag)}<section class="work">${content}</section></main>${utilities}</div></div>`;
  }
  function join() {
    const late = S.phase === "port" ? `<p class="note">${te("join.late")}</p>` : S.phase === "ended" ? `<p class="note">${te("join.over")}</p>` : "";
    const typed = CAPS?.typed ? `<details class="howto cap-typed"${!CAPS.captains.length ? " open" : ""}><summary>${te("join.typed")}</summary><label>${te("join.name")}${input("name", t("join.name_ph"), 'maxlength="20"')}</label><label>${te("join.firm")}${input("firm", t("join.firm_ph"), 'maxlength="28"')}</label>${btn(te("join.button"), "join", "", "primary")}</details>` : "";
    return shell("threshold-join", "taxlady", "threshold.registrar_line", `<div class="eyebrow">${te("threshold.register")}</div><h1>${te(ui.capSel ? "join.captain_button" : "join.captain_title")}</h1>${late}${captainPicker()}${typed}<div class="support"><div class="support-title">${te("join.houses")}</div>${roster()}</div>`, te("threshold.registration"), "registration");
  }
  function lobby() {
    const host = S.me.host;
    const lengths = D.lengths.map(y => `<button type="button" data-act="years" data-y="${y}" aria-pressed="${S.years === y}" class="${S.years === y ? "on" : ""}"${!host || S.start_at ? " disabled" : ""}><b>${te(y === 1 ? "lobby.year" : "lobby.years", {n:y})}</b><small>${te("threshold.months", {n:y*12})}</small></button>`).join("");
    const lv = S.difficulty || {}, names = Object.fromEntries((D.levels || []).map(l => [l.key, l.name]));
    const waters = Waters.KEYS.map(k => {
      const on = lv.key === k;
      return `<button type="button" data-act="waters" data-key="${k}" aria-pressed="${on}" class="waters-pick waters-${k}${on ? " on" : ""}"${!host || S.start_at ? " disabled" : ""}>${Media.html("scene", ["waters_" + k], "background", "waters-art", "", {video: false})}${Waters.mark(k, names[k] || k)}<small>${te("lobby.blurb." + k)}</small></button>`;
    }).join("");
    return shell("threshold-lobby", "gamemaster", "threshold.anahit_line", `<div class="eyebrow">${te("threshold.new_voyage")}</div><h1>${te(host ? "threshold.terms" : "lobby.wait_title")}</h1><p class="intro">${te(host ? "threshold.prepare" : "lobby.wait", {years:S.years})}</p><div class="columns"><div><h2>${te("lobby.length")}</h2><div class="lengths">${lengths}</div></div><div><h2>${te("join.houses")}</h2>${roster()}</div></div><h2 class="waters-title">${te("lobby.waters")}</h2><div class="waters-picks">${waters}</div><div class="summary"><div><span>${te("threshold.duration")}</span><b>${te("threshold.months", {n:S.years*12})}</b></div><div><span>${te("lobby.waters")}</span><b>${lv.key ? Waters.mark(lv.key, lv.name) : "—"}</b></div><div><span>${te("threshold.victory")}</span><b>${te("threshold.net_worth")}</b></div></div><details class="howto"><summary>${te("threshold.month_help")}</summary><p>${te("threshold.month_rules")}</p></details><div class="actionbar">${btn(te("threshold.tally"), "tally", "", "ghost")}${host ? btn(te("threshold.open"), "start", "", "primary", !!S.start_at) : `<span class="pill">${te("lobby.wait_title")}</span>`}</div>`, te(host ? "lobby.host_title" : "threshold.guest"));
  }
  function loadBook() {
    if (game !== S.game_id) { game = S.game_id; book = null; bookFailed = false; bookBusy = false; }
    if (!game || book || bookBusy || bookFailed) return;
    const requested = game;
    bookBusy = true;
    fetch("/api/finale").then(r => { if (!r.ok) throw new Error("Voyage summary request failed"); return r.json(); }).then(r => {
      if (game !== requested || S.game_id !== requested) return;
      if (r.ok && r.game === requested && Array.isArray(r.houses)) book = r;
      else bookFailed = true;
    }).catch(error => { if (game === requested) bookFailed = true; console.error("Voyage summary:", error); }).finally(() => { if (game === requested) { bookBusy = false; redraw(); } });
  }
  function end() {
    loadBook();
    const order = S.players.slice().sort((a,b) => b.worth-a.worth), top = order[0];
    if (!top) return shell("threshold-end", "bookkeeper", "threshold.celeste_line", `<h1>${te("threshold.closed")}</h1>`, te("threshold.complete"));
    const ties = order.filter(p => p.worth === top.worth);
    const own = book?.houses?.find(h => h.id === S.me.id);
    const winner = ties.length > 1 ? te("threshold.tied", {houses:ties.map(p=>p.firm).join(" & ")}) : te("end.title", {name:top.name,firm:top.firm});
    let place = 0;
    const rows = order.map((p,i) => { if (!i || p.worth !== order[i-1].worth) place=i+1; return `<li><span class="place">${place}</span>${crestOf(p,"crest")}<span>${esc(p.firm)}<small>${esc(p.name)}${p.id === S.me.id ? " · "+te("race.you") : ""}</small></span><strong class="worth${p.worth < 0 ? " down" : ""}">${money(p.worth)}</strong></li>`; }).join("");
    const metrics = own ? `<div class="end-stats"><div><b>${esc(own.voyages)}</b><span>${te("fin.f.passages")}</span></div><div><b>${esc(own.won)}</b><span>${te("fin.f.battles")}</span></div>${own.best_sale ? `<div><b>${money(own.best_sale.profit)}</b><span>${te("threshold.best_profit")}</span></div>` : `<div><b>${esc(own.trades)}</b><span>${te("fin.f.trades")}</span></div>`}</div>` : `<p class="caption">${te(bookBusy ? "threshold.summary_loading" : "threshold.summary_missing")}${bookFailed ? " " + btn(te("threshold.retry"), "threshold_book_retry", "", "ghost") : ""}</p>`;
    const honours = (book?.honours || []).filter(h => h.id === S.me.id).map(h => `<span>${te("fin.h."+h.key)}</span>`).join(" · ");
    return shell("threshold-end", "bookkeeper", "threshold.celeste_line", `<div class="eyebrow">${te("end.sub", {date:S.date})}</div><p class="winner">${winner}</p><div class="end-columns"><div><div class="end-head">${portraitOf(S.me)}<div><div class="caption">${esc(S.me.name)}</div><h1>${esc(S.me.firm)}</h1><div class="sub">${esc(S.me.rank)}</div></div></div><div class="fortune"><small>${te("threshold.final_worth")}</small>${money(S.me.worth)}</div>${metrics}${honours ? `<div class="honour">${te("fin.honours")} · ${honours}</div>` : ""}</div><div><h2>${te("threshold.standings")}</h2><ol class="standings">${rows}</ol>${btn(te("chron.open"), "chronicle", "", "ghost")}${S.voyage_story ? `<details class="howto"><summary>${te("threshold.highlights")}</summary>${Ceremony.story(S,D.ports)}</details>` : ""}</div></div><div class="support buttons">${typeof Certificate !== "undefined" ? btn(te("threshold.certificate"), "certificate") : ""}${btn(te("threshold.tally"), "tally", "", "ghost")}</div><div class="actionbar"><p>${te("end.free_play_note")}</p><div class="buttons">${btn(te("end.free_play"), "free_play")}${newGameControl(te("threshold.new_voyage")) || `<span class="caption">${te("end.host_can")}</span>`}</div></div>`, te("threshold.complete"));
  }
  function retryBook() { bookFailed = false; loadBook(); redraw(); }
  /* Her own panel shows who is talking, since the floating speaker card is hidden on these screens. */
  if (typeof Voice !== "undefined" && Voice.onChange) Voice.onChange(item => document.querySelectorAll(".threshold .persona").forEach(p => p.classList.toggle("speaking", !!item)));
  return {join,lobby,end,face,crest,retryBook};
})();
