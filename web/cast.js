/* SeaTrader Admin: Cast & Voices.
   The characters who read the game aloud: profile cards, Inworld voices,
   auditions, and who reads which line. Edits go into CFG like every other
   Admin page and are applied with "Save & apply". The Inworld key is saved
   straight away (it is never part of the settings file). */
(function () {
  "use strict";

  const st = { view: "people", part: "who", lineq: "", opened: {}, use: null, face: null, filter: { q: "", group: "" }, lib: null, libLoading: false, open: null, voices: null, voicesErr: "", loading: false, audio: null, playing: "", generating: "" };
  const $m = () => document.getElementById("main");
  const e = s => esc(s);
  const PLACE = {
    n: "4", qty: "20", port: "Manila", dest: "Manila", origin: "Hong Kong", good: "Silk", good_lower: "silk",
    cost: "$4,200", gain: "$5,100", amount: "$2,000", fine: "$3,600", lost: "$1,800", booty: "$1,200",
    price: "$600", value: "$4,500", debt: "$5,000", cash: "$3,500", worth: "$212,000", name: "Lucky Star",
    ship: "lorcha", weather: "through squalls", months: "6", rounds: "3", s: "s", enemy: "pirate junks",
    orders: "fight", rate: "6", free: "12", what: "The bank", firm: "Noble House", points: "34", years: "5",
    list: "1, 2, 3, 5", how: "foundered in the storm", contraband: "opium", Contraband: "Opium",
  };

  /* --------------------------------------------------------- helpers -- */
  const C = () => CFG.characters;
  const V = () => CFG.voice;
  const S = () => A.cast;
  function shown(cid) {
    const c = C()[cid] || {};
    // Her Brand name applies while the role is still hers; once Admin > Brand casts someone else as the
    // moneylender or pirate queen, the name there is the other woman's, so this card shows her own.
    const played = c.brand_link ? CFG.brand[c.brand_link + "_cast"] : "";
    return c.brand_link && CFG.brand[c.brand_link] && (!played || played === c.brand_link) ? CFG.brand[c.brand_link] : (c.name || cid);
  }
  function speaker(key) {
    const lines = V().lines, grp = key.split(".")[0];
    let who = key in lines ? lines[key] : defaultSpeaker(key);
    if (who && !C()[who]) who = C()[S().prefix_defaults[grp]] ? S().prefix_defaults[grp] : "";
    return who;
  }
  function defaultSpeaker(key) {
    const grp = key.split(".")[0];
    const d = S().line_defaults;      // a default of "" means silent, not "the group's usual reader"
    return key in d ? d[key] : (S().prefix_defaults[grp] || "");
  }
  function sample(tpl) {
    const home = (CFG.ports[CFG.rules.game.home] || {}).name || "Hong Kong";
    const tok = Object.assign({}, PLACE, { lender: CFG.brand.lender, pirate: CFG.brand.pirate, bank: CFG.brand.bank,
                                           winner: CFG.brand.winner, home });
    return String(tpl || "").replace(/\{(\w+)\}/g, (m, k) => tok[k] != null ? tok[k] : "");
  }
  /* What the voice says for a line: the spoken version set here, the stock one, or the line as shown. */
  const AMOUNTS = ["n", "qty", "cost", "cash", "gain", "amount", "rate", "value", "months", "price", "free", "debt",
                   "lost", "fine", "rounds", "booty", "points", "worth", "years", "list"];
  function sayMap() { if (!V().say) V().say = {}; return V().say; }
  function sayValue(key) { const m = sayMap(); return key in m ? m[key] : (S().say_defaults[key] || ""); }
  function spokenTpl(key, tpl) { return sayValue(key) || tpl; }
  function hasAmounts(tpl) { return AMOUNTS.some(a => String(tpl).includes("{" + a + "}")); }
  function linesFor(cid) { return S().lines.filter(([k]) => speaker(k) === cid); }
  function monogram(cid) {
    return shown(cid).replace(/[“”"']/g, "").split(/\s+/).filter(Boolean).slice(0, 2).map(w => w[0]).join("").toUpperCase();
  }
  function voiceRow(id) { return (st.voices || []).find(v => v.id === id); }
  function voiceLabel(id) {
    if (!id) return "No voice";
    const v = voiceRow(id);
    return v ? v.name : id;
  }
  function changed() { refreshDirty(); }

  /* ------------------------------------------------------------ render -- */
  /* A Mayor with no profile picture chosen shows one of her port's Mayor pictures. */
  function stillOf(cid) {
    const m = /^mayor_(.+)$/.exec(cid), pic = !C()[cid].portrait && m ? facePics(m[1], "mayor")[0] : null;
    return C()[cid].portrait || (pic ? pic.url : "");
  }
  function portrait(cid, big) {
    const c = C()[cid], still = stillOf(cid);
    return `<div class="cv-portrait${big ? " big" : ""}${st.generating === cid ? " generating" : ""}" style="--cv:${e(c.color)}">${c.portrait_video
      ? `<video src="${e(c.portrait_video)}"${c.portrait ? ` poster="${e(c.portrait)}"` : ""} muted autoplay loop playsinline preload="metadata" disablepictureinpicture></video>`
      : still
      ? `<img src="${e(still)}" alt="${e(shown(cid))}">`
      : `<span>${e(monogram(cid))}</span><small>No portrait yet</small>`}
      ${st.generating === cid ? '<span class="cv-portrait-wait"><i></i>Painting on the AI farm…</span>' : ""}</div>`;
  }
  function bars(c) {
    return `<div class="cv-bars">${S().stat_keys.map(k => `<div><span>${e(S().stat_labels[k])}</span>
      <i><b style="width:${(c.stats[k] || 0) * 10}%"></b></i><em>${c.stats[k] || 0}</em></div>`).join("")}</div>`;
  }
  function playBtn(cid, text, label) {
    const id = cid + "|" + (text || "");
    const on = st.playing === id;
    return `<button type="button" class="cv-play${on ? " on" : ""}" data-cvplay="${e(cid)}" data-cvtext="${e(text || "")}">${on ? "■ Stop" : "▶ " + e(label || "Audition")}</button>`;
  }
  function voiceWarn(id) {
    if (!id) return `<span class="cv-warn">no voice set</span>`;
    if (st.voices && !voiceRow(id)) return `<span class="cv-warn" title="Not in this Inworld workspace's voice list">not found in Inworld</span>`;
    return "";
  }

  function keyCard() {
    const s = S(), k = s.key, v = V();
    const who = k.has_key ? (k.source === "admin" ? `Using the key saved on this page (ending <b>${e(k.tail)}</b>).`
      : `Using <code>INWORLD_API_KEY</code> from this computer (ending <b>${e(k.tail)}</b>), the same key as GrumpyRobot and Sector Says What.`)
      : `<b class="err">No Inworld key yet.</b> Paste the Base64 API key from the Inworld dashboard, or set <code>INWORLD_API_KEY</code> on the computer running the game.`;
    const chk = (k2, label, help) => `<label class="cv-check"><input type="checkbox" data-cvv="${k2}" ${v[k2] ? "checked" : ""}><span><b>${e(label)}</b>${help ? `<small>${e(help)}</small>` : ""}</span></label>`;
    const castOpts = (sel, none) => `<option value="">${e(none)}</option>` + Object.keys(C()).map(cid =>
      `<option value="${e(cid)}" ${sel === cid ? "selected" : ""}>${e(shown(cid))}</option>`).join("");
    const voicesLine = st.loading ? "Fetching the voice list from Inworld…"
      : st.voicesErr ? `<span class="err">${e(st.voicesErr)}</span>`
      : st.voices ? `${st.voices.length} Inworld voices available, ${st.voices.filter(x => x.source !== "SYSTEM").length} of them your own.` : "";
    const stx = s.stats;
    return `<section class="card cv-conn">
      <div class="cv-conn-top"><div><h2>Inworld connection</h2><p class="${k.has_key ? "ok" : ""}">${who}</p></div>
        <span class="cv-led ${k.has_key ? "on" : ""}">${k.has_key ? "Connected" : "Not set"}</span></div>
      <div class="row"><input type="password" id="cvkey" placeholder="Paste a new API key" autocomplete="off">
        <button type="button" data-cvkey="save">Save key</button>
        ${k.source === "admin" ? `<button type="button" class="link" data-cvkey="remove">remove saved key</button>` : ""}</div>
      <p class="help">The key is kept in <code>config/voice_key.json</code>, which is never uploaded to GitHub. It is used only by the game server; player screens never see it.</p>
      <div class="cv-cols">
        <div>${chk("enabled", "Voices on", "Switch every voice off without losing any settings.")}
          <div class="f"><label><span>Voice model</span></label><select data-cvv="model_id">${s.models.map(m =>
            `<option value="${e(m[0])}" ${v.model_id === m[0] ? "selected" : ""}>${e(m[1])}</option>`).join("")}</select>
            <small>TTS-2 Flash is quickest and cheapest. Full TTS-2 also follows each character's delivery note.</small></div>
          <div class="f"><label><span>Expressiveness (temperature)</span><b>${Number(v.temperature).toFixed(2)}</b></label>
            <input type="range" min="0.2" max="2" step="0.05" value="${v.temperature}" data-cvv="temperature"></div></div>
        <div><h3>Read aloud</h3>${chk("read_log", "Captain's log", "Each month's report, on the player's own screen.")}
          ${chk("read_confirmations", "Confirmations", "Trades, loans, repairs, sailing orders.")}
          ${chk("read_errors", "Rule messages", "When something is not allowed.")}
          ${chk("read_news_board", "News on the harbor board", "New headlines, as they arrive.")}
          ${chk("read_news_players", "News on player screens", "Best left off when a harbor board is running.")}
          <div class="f"><label><span>Reads news you post from Live Game</span></label><select data-cvv="custom_news">${castOpts(v.custom_news, "Nobody (silent)")}</select></div></div>
        <div><h3>Saved clips</h3><p>${s.cache.clips} lines saved (${s.cache.mb} MB). A line is paid for once, then replayed from here for free. Saved lines are kept for good.</p>
          <p class="muted small">Since the server started: ${stx.synth_calls} lines made, ${stx.synth_chars.toLocaleString()} characters sent, ${stx.cache_hits} replays.</p>
          ${stx.last_error ? `<p class="err small">Last problem: ${e(stx.last_error)}</p>` : ""}
          <div class="row"><button type="button" data-cvcache="1" title="Moves them to cache\\voice_cleared; nothing is deleted">Clear saved clips</button></div>
          <h3>Voices</h3><p class="small">${voicesLine}</p>
          <div class="row"><button type="button" data-cvvoices="1" ${k.has_key ? "" : "disabled"}>Refresh voice list</button></div></div>
      </div></section>`;
  }

  /* ---- The cast list: everyone with a face, in groups, with a filter. The port faces (each port's Market keeper,
     Ship master and Tax lady) live in CFG.port_faces, written in port_faces.py. The Ship master also speaks: her
     card holds a name, a voice and a delivery note. A port's Mayor is a cast card of her own (mayor_<port>). */
  const F = () => CFG.port_faces || {};
  const FACE_COLOR = "#75664f";
  function groupOf(cid) { return S().card_group_of[cid] || "other"; }
  function matches(text) { const q = st.filter.q.trim().toLowerCase(); return !q || String(text).toLowerCase().includes(q); }
  function castCard(cid) {
    const c = C()[cid], n = linesFor(cid).length;
    return `<article class="cv-card" data-cvopen="${e(cid)}" style="--cv:${e(c.color)}" tabindex="0">
      ${portrait(cid)}
      <div class="cv-plate"><b>${e(shown(cid))}</b><span>${e(c.title)}</span></div>
      <div class="cv-body">
        ${playBtn(cid, c.catchphrase, "Hear")}
        <div class="cv-voice"><span>${e(voiceLabel(c.voice_id))}</span>${voiceWarn(c.voice_id) || `<small>${n === 1 ? "1 line" : n + " lines"}</small>`}</div>
      </div></article>`;
  }
  const faceRole = role => (S().face_roles.find(r => r[0] === role) || [])[1] || role;
  const portName = port => (CFG.ports[port] || {}).name || port;
  const faceName = (port, role) => faceRole(role) + " of " + portName(port);
  /* How often the game has shown each picture (picture_use.py, the /pictures page): {url: times}. */
  const shownTimes = i => (st.use || {})[i.url] || 0;
  const is34 = i => i.width > 0 && i.height > 0 && Math.abs(i.width / i.height - 0.75) < 0.03;
  /* Her most-shown 3:4 picture that is still in use, or null when the game has not shown one yet. */
  function mostShown(cid) {
    const best = (st.lib || []).filter(i => i.kind === "persona" && i.subject === cid && i.type === "image"
      && i.enabled !== false && !i.missing && is34(i) && shownTimes(i) > 0)
      .sort((a, b) => shownTimes(b) - shownTimes(a) || String(b.added || "").localeCompare(String(a.added || "")))[0];
    return best || null;
  }
  function useMostShown(cid) {
    const best = mostShown(cid), c = C()[cid];
    if (!best || !c || (c.portrait === best.url && !c.portrait_video)) return false;
    c.portrait = best.url;
    c.portrait_video = "";
    return true;
  }
  /* A port face shows her most-shown picture (3:4 first), then her newest. */
  function facePics(port, role) {
    return (st.lib || []).filter(i => i.kind === "port" && i.subject === port && (i.roles || []).includes(role)
      && i.type === "image" && i.enabled !== false && !i.missing)
      .sort((a, b) => (is34(b) - is34(a)) || shownTimes(b) - shownTimes(a) || String(b.added || "").localeCompare(String(a.added || "")));
  }
  function facePortrait(port, role, big) {
    const pic = facePics(port, role)[0];
    return `<div class="cv-portrait${big ? " big" : ""}" style="--cv:${FACE_COLOR}">${pic
      ? `<img src="${e(pic.url)}" alt="${e(faceName(port, role))}" loading="lazy">`
      : `<span>${e(faceRole(role).charAt(0))}</span><small>${st.lib ? "No picture yet" : "Looking for her pictures…"}</small>`}</div>`;
  }
  const speaks = role => (S().face_speaks || []).includes(role);
  const standIn = role => shown(role === "mayor" ? "mayor" : "shipwright");
  /* The cast entry a speaking face card makes, for auditions. */
  function faceChar(key) {
    const [port, role] = key.split("|"), f = (F()[port] || {})[role] || {};
    return { name: f.name || faceName(port, role), voice_id: f.voice_id || "", delivery: f.delivery || "",
             speaking_rate: role === "mayor" ? 0.94 : 1 };
  }
  function faceCard(port, role) {
    return `<article class="cv-card" data-cvface="${e(port)}|${e(role)}" style="--cv:${FACE_COLOR}" tabindex="0">
      ${facePortrait(port, role)}
      <div class="cv-plate"><b>${e(speaks(role) && F()[port][role].name || faceName(port, role))}</b><span>${e(speaks(role) ? faceName(port, role) : "Picture only")}</span></div>
      <div class="cv-body"><q>${e(F()[port][role].who)}</q>${speaks(role) ? `<div class="cv-voice"><span>${e(voiceLabel(F()[port][role].voice_id))}</span>${voiceWarn(F()[port][role].voice_id)}</div>` : ""}</div></article>`;
  }
  async function loadLib() {
    st.libLoading = true;
    const [res, use] = await Promise.all([api("media/library"), api("picture-use?n=0")]);
    st.lib = res && res.ok ? (res.items || []) : [];
    st.use = {};
    ((use && use.ok && use.top) || []).forEach(r => { st.use[r.url] = r.n; });
    st.libLoading = false;
    if (section !== "cast" || st.open) return;
    if (st.face) redraw(); else relist();
  }
  function listing() {
    const groups = S().card_groups.map(([g, label]) => [g, label, Object.keys(C())
      .filter(cid => groupOf(cid) === g && matches([cid, shown(cid), C()[cid].title, C()[cid].origin].join(" "))).map(castCard)]);
    const faces = [];
    Object.keys(F()).forEach(port => S().face_roles.forEach(([role]) => {
      if (role === "mayor" && C()["mayor_" + port]) return;      // she is in the cast
      if (matches([faceName(port, role), F()[port][role].name || "", F()[port][role].who].join(" "))) faces.push(faceCard(port, role));
    }));
    groups.push(["faces", "Port faces", faces]);
    return groups.filter(([g, , cards]) => cards.length && (!st.filter.group || st.filter.group === g)).map(([, label, cards]) =>
      `<h2 class="cv-group">${e(label)} <small class="muted">${cards.length}</small></h2><section class="cv-grid">${cards.join("")}</section>`).join("")
      || `<p class="muted">Nobody matches.</p>`;
  }
  function relist() { const el = document.getElementById("cvlist"); if (el) el.innerHTML = listing(); }
  function grid() {
    if (!st.lib && !st.libLoading) loadLib();
    const chip = (g, label) => `<button type="button" data-cvgroup="${e(g)}" class="chipbtn${st.filter.group === g ? " on" : ""}">${e(label)}</button>`;
    return `<section class="card cv-filter">
        <input type="search" id="cvfilter" placeholder="Find by name, title or place" value="${e(st.filter.q)}" aria-label="Find a character">
        <div class="cv-groups">${chip("", "Everyone")}${S().card_groups.map(([g, label]) => chip(g, label)).join("")}${chip("faces", "Port faces")}</div></section>
      <div id="cvlist">${listing()}</div>
      <section class="cv-extras">
        <article class="card"><h2>New character</h2><p class="help">A short key: lower-case letters, digits and _.</p>
          <div class="row"><input type="text" id="cvnewkey" placeholder="e.g. harbourmaster" maxlength="24" aria-label="Key for a new character"><button type="button" data-cvadd="1">Add to the cast</button></div></article>
        <article class="card"><h2>Portraits all at once</h2><p class="help">Gives every character her 3:4 picture the game has shown most (the counts on the <a href="#media/used" data-vtab="media/used">Media Library usage page</a>). Save &amp; apply to keep them.</p>
          <div class="row"><button type="button" data-cvmostall="1">Set every portrait to her most-shown picture</button></div></article>
      </section>`;
  }

  function faceVoice(key, port, role, f, was) {
    const known = (st.voices || []).map(v => [v.id, v.name]);
    if (f.voice_id && !known.some(v => v[0] === f.voice_id)) known.unshift([f.voice_id, f.voice_id]);
    const on = st.playing === key + "|face";
    return `<section class="card"><h2>Her name and voice</h2>
      <p class="help">While the house is in ${e(portName(port))} she reads ${e(standIn(role))}'s lines under this name, over her own pictures. With no voice, ${e(standIn(role))} speaks there instead.</p>
      <div class="fields">
        <div class="f"><label><span>Name</span></label><input type="text" data-pf="name" value="${e(f.name || "")}" maxlength="60">${was && was.name !== f.name ? `<small>Shipped as ${e(was.name || "")}. <button type="button" class="link" data-cvfaceorig="name">put back</button></small>` : ""}</div>
        <div class="f"><label><span>Inworld voice</span>${voiceWarn(f.voice_id)}</label><select data-pf="voice_id"><option value="">No voice: ${e(standIn(role))} speaks</option>${known.map(([id, name]) =>
          `<option value="${e(id)}" ${f.voice_id === id ? "selected" : ""}>${e(name)}</option>`).join("")}</select></div>
        <div class="f wide"><label><span>Delivery note</span></label><input type="text" data-pf="delivery" value="${e(f.delivery || "")}" maxlength="200"></div>
        <div class="f wide cv-audition"><label><span>Audition</span></label><textarea id="cvfacetry" rows="2">My harbour, Captain. Come in and let me look at you.</textarea>
          <div class="row"><button type="button" class="cv-play primary" data-cvfacetry="${e(key)}" ${f.voice_id ? "" : "disabled"}>${on ? "■ Stop" : "▶ Play this"}</button></div></div>
      </div></section>`;
  }

  function faceDetail(key) {
    const [port, role] = key.split("|"), f = (F()[port] || {})[role];
    if (!f) { st.face = null; return overview(); }
    if (!st.lib && !st.libLoading) loadLib();
    const n = facePics(port, role).length, was = ((S().face_defaults || {})[port] || {})[role] || null;
    const about = speaks(role) ? faceName(port, role) + ". Her name, voice and look. Changes apply with Save & apply."
      : "Picture only. She has no voice or lines of her own: the cast speaks over her picture while the house is in " + portName(port) +
        ". Changes apply with Save & apply.";
    return head(speaks(role) && f.name || faceName(port, role), about, `<button type="button" data-cvback="1">← All characters</button>`) + `
      <div class="cv-detail" style="--cv:${FACE_COLOR}">
        <aside>${facePortrait(port, role, true)}
          <p class="help">${st.lib ? (n === 1 ? "1 picture" : n + " pictures") + " in the Media Gallery." : ""} Her pictures are filed under Ports, ${e(portName(port))}, with the use "${e(faceRole(role))}". Paint or pick them there.</p></aside>
        <div class="cv-main">${speaks(role) ? faceVoice(key, port, role, f, was) : ""}<section class="card"><h2>Her look</h2>
          <p class="help">This is the one place her look is written. The Media Gallery puts her prompt together from these three pieces and adds the props and setting of her role.</p>
          ${was ? `<p class="help"><b>Left:</b> her wording now. <b>Right:</b> the original she shipped with. Copy from it, or use "put back".</p>` : ""}
          <div class="fields">${S().face_fields.map(([k, label, help]) => `<div class="f wide"><label><span>${e(label)}</span></label>
            <div class="${was ? "cv-pair" : ""}"><textarea data-pf="${e(k)}" rows="2" maxlength="400">${e(f[k])}</textarea>
              ${was ? `<div class="cv-orig"><textarea rows="2" readonly tabindex="-1" aria-label="Original wording of ${e(label)}">${e(was[k] || "")}</textarea>
                <button type="button" class="link" data-cvfaceorig="${e(k)}" title="Put the original wording back in the box on the left">put back</button></div>` : ""}</div>
            ${help ? `<small>${e(help)}</small>` : ""}</div>`).join("")}</div>
        </section></div></div>`;
  }

  function whoReads() {
    const order = Object.keys(S().groups), opts = lineOptions;
    return `<section class="card cv-reads"><h2>Who reads what</h2>
      <p class="help">Every line the game can say, and the character who says it, shown with example names and amounts. Under each line is what the voice
        actually says: lines with amounts are spoken without the numbers, so each is paid for once. Clear a box to have that line read exactly as shown.</p>
      <input type="search" id="cvlineq" placeholder="Find a line by its words, key or reader" value="${e(st.lineq)}" aria-label="Find a line">
      <div id="cvlines">${lineGroups(order, opts)}</div></section>`;
  }
  function lineGroups(order, opts) {
    const q = st.lineq.trim().toLowerCase();
    return order.map(g => {
      const rows = S().lines.filter(([k, t]) => k.split(".")[0] === g && (!q || (k + " " + sample(t) + " " + (speaker(k) ? shown(speaker(k)) : "silent")).toLowerCase().includes(q)));
      if (!rows.length) return "";
      const open = q ? true : !!st.opened[g];
      // a closed group's lines are drawn when it is opened: there are thousands in all
      return `<details class="cv-lines" data-cvlg="${e(g)}" ${open ? "open" : ""}><summary>${e(S().groups[g])} <span class="muted">${rows.length} line${rows.length === 1 ? "" : "s"}</span></summary>
        ${open ? lineTable(rows.slice(0, 120), opts) + (rows.length > 120 ? `<p class="help">The first 120 are shown. Use the search to reach the rest.</p>` : "") : ""}</details>`;
    }).join("") || `<p class="muted">No line matches.</p>`;
  }
  function lineTable(rows, opts) {
    return `<div class="scroll"><table><tbody>${rows.map(([k, t]) => {
      const who = speaker(k);
      const said = spokenTpl(k, t), costly = hasAmounts(said);
      return `<tr><td><p class="cv-linetext">${e(sample(t))}</p><code>${e(k)}</code>
          <input type="text" class="cv-say" data-cvsay="${e(k)}" value="${e(sayValue(k))}" maxlength="400" placeholder="Spoken: read exactly as shown" title="What the voice says">
          ${costly ? `<small class="muted">Says amounts aloud, so each different amount is a new paid line.</small>` : ""}</td>
        <td><span class="cv-reader"><span class="chip" style="background:${who ? e(C()[who].color) : "transparent"}"></span><select data-cvline="${e(k)}" aria-label="Who reads ${e(k)}">${opts(k)}</select></span></td>
        <td>${who ? playBtn(who, sample(said), "Hear") : ""}</td></tr>`;
    }).join("")}</tbody></table></div>`;
  }
  function lineOptions(key) {
    const cur = speaker(key), def = defaultSpeaker(key);
    return `<option value="" ${cur === "" ? "selected" : ""}>Silent</option>` + Object.keys(C()).map(cid =>
      `<option value="${e(cid)}" ${cur === cid ? "selected" : ""}>${e(shown(cid))}${cid === def ? " (default)" : ""}</option>`).join("");
  }
  function relines() { const el = document.getElementById("cvlines"); if (el) el.innerHTML = lineGroups(Object.keys(S().groups), lineOptions); }

  const VIEWS = [["people", "The characters"], ["lines", "Who reads what"], ["rations", "How often"], ["key", "Voice service"]];

  /* How often the chattiest lines are read aloud: voice.receipts (receipt_ration.py) and voice.table_routine
     (table_chatter.py). Everything still shows on screen; these only ration the voice. Saved with Save & apply. */
  const SEAS = ["Any sea, even calm", "Squalls or worse", "Storms or worse", "Typhoons only", "Never: the host always speaks"];
  const dig = path => path.reduce((o, k) => (o == null ? o : o[k]), V());
  function often(path, label, help, lo, hi, unit, pct) {
    const raw = dig(path), v = pct ? Math.round(Number(raw || 0) * 100) : raw;
    return `<div class="f frow"><div class="fl"><label>${e(label)}</label><small>${e(help)}</small></div>
      <div class="fc"><span class="fld num"><button type="button" data-step="-1" aria-label="Less">−</button>
        <input type="number" data-cvnum="${e(path.join("|"))}" ${pct ? 'data-cvpct="1"' : ""} min="${lo}" max="${hi}" step="1" data-nudge="${pct ? 5 : 1}" value="${v == null ? "" : v}" aria-label="${e(label)}">
        ${unit ? `<em>${unit}</em>` : ""}<button type="button" data-step="1" aria-label="More">+</button></span></div></div>`;
  }
  function rationCards() {
    const r = V().receipts, t = V().table_routine;
    if (!r || !t) return `<section class="card"><p class="muted">Restart the game server to change these.</p></section>`;
    const beat = (id, name, always) => `<h3>${name}</h3>${always ? `<p class="help">${always}</p>` : ""}
      ${often(["table_routine", id, "chance"], "Chance it is said", "On a voyage where it is allowed.", 0, 100, "%", true)}
      ${often(["table_routine", id, "gap"], "Rests for this many voyages", "After it is said, per captain.", 0, 50, "")}`;
    return `<section class="card"><h2>Receipts<small>the answer to something a player did</small></h2>
        ${often(["receipts", "per_visit"], "Times each kind is read in one port visit", "0 keeps receipts silent.", 0, 50, "")}
        ${often(["receipts", "single_gap"], "Months before a one-wording receipt repeats", "For receipts that only have one way of saying it.", 0, 120, "")}
        ${r.chance && r.chance["m.customs_clean"] != null ? often(["receipts", "chance", "m.customs_clean"], "Chance a clean customs visit is read", "Every visit was too much.", 0, 100, "%", true) : ""}
      </section>
      <section class="card"><h2>The Table's routine lines<small>Harbor View</small></h2>
        ${beat("departure", "Leaving port", "Only the host or the narrator speaks, never both.")}
        <div class="f frow"><div class="fl"><label>The narrator takes the departure when the sea is</label></div>
          <div class="fc"><select data-cvnum="table_routine|narrator_sea" aria-label="When the narrator speaks">${SEAS.map((n, i) => `<option value="${i}" ${t.narrator_sea === i ? "selected" : ""}>${n}</option>`).join("")}</select></div></div>
        ${beat("arrival", "Landfall", "A captain's first landfall in a port is always said.")}
        ${beat("customs_clear", "A clean customs desk", "A desk passed with cargo hidden is always said.")}
      </section>`;
  }
  const folder = (attr, list, now) => list.map(([id, label]) =>
    `<button type="button" ${attr}="${id}" class="ftab${now === id ? " on" : ""}"${now === id ? ' aria-current="page"' : ""}>${label}</button>`).join("");
  function overview() {
    return head("Cast", "The characters who read the game aloud. Pick one to edit her; Save & apply when you are done.", "",
        { tabs: folder("data-cvview", VIEWS, st.view) }) +
      (st.view === "key" ? keyCard() : st.view === "lines" ? whoReads() : st.view === "rations" ? `<div class="cv-rations">${rationCards()}</div>`
        : (S().key.has_key ? "" : keyCard()) + grid());
  }

  /* The profile shows her voice; choosing one is done on the Voice Library page, where every voice can be heard. */
  function voicePicker(c) {
    const row = voiceRow(c.voice_id);
    return `<div class="f wide"><label><span>Inworld voice</span>${voiceWarn(c.voice_id)}</label>
        <p class="cv-hervoice"><b>🎙 ${e(voiceLabel(c.voice_id))}</b>${row && row.description ? ` <span class="muted">${e(row.description)}</span>` : ""}</p>
        <div class="row"><button type="button" data-cvlib="1">Change her voice in the Voice Library</button></div></div>`;
  }

  /* ---- Her look: the Persona Sheet. The server composes every prompt (persona_sheet.py); none is built here. */
  const pv = { key: "", prompt: "", error: "", words: 0, used: [], timer: 0 };
  function lookPick() { if (!st.lookPick) st.lookPick = { shot: "portrait", look: S().portrait_look, mood: "", own: "", place: "" }; return st.lookPick; }
  /* The mood sent to the composer: your own words when written, else the one picked from the list. */
  const moodNow = () => lookPick().own.trim() || lookPick().mood;
  function pvKey(cid) { const c = C()[cid]; return JSON.stringify([cid, c.age, c.look, lookPick()]); }
  function lookFull(c) { return S().look_needed.every(k => String(c.look[k] || "").trim()); }
  function showPreview() {
    const box = document.getElementById("cvprompt"), note = document.getElementById("cvpromptnote");
    if (!box || !note) return;
    box.value = pv.prompt;
    note.textContent = pv.error || pv.words + " words. Sent to the AI farm on .213 exactly as shown.";
    note.style.color = pv.error ? "var(--bad, #e2674f)" : "";
    // Every field says whether it is in the prompt shown: a change to one that is not would change nothing below.
    document.querySelectorAll("[data-cvuse]").forEach(el => {
      const inIt = pv.used.includes(el.dataset.cvuse);
      el.textContent = pv.error ? "" : inIt ? "in this picture" : "not in this picture";
      el.classList.toggle("on", inIt && !pv.error);
      el.closest(".f").classList.toggle("cv-unused", !inIt && !pv.error);
    });
  }
  async function preview(cid) {
    if (!C()[cid]) return;
    const key = pvKey(cid), c = C()[cid];
    const res = await post("cast/prompt", { age: c.age, look: c.look, pick: lookPick().look, shot: lookPick().shot, mood: moodNow(), place: lookPick().place });
    if (!C()[cid] || key !== pvKey(cid)) return;      // she was edited again while this was on its way
    Object.assign(pv, { key, prompt: res.ok ? res.prompt : "", error: res.ok ? "" : (res.error || "Could not compose her prompt."), words: res.words || 0, used: res.used || [] });
    showPreview();
  }
  function previewSoon(cid) { clearTimeout(pv.timer); pv.timer = setTimeout(() => preview(cid), 350); }

  function lookCard(cid, c) {
    if (!c.look) c.look = {};
    const fresh = pv.key === pvKey(cid);
    if (!fresh) previewSoon(cid);
    const groups = [];
    // The wording she shipped with, shown read-only beside each box so it can always be copied back.
    const shipped = (S().defaults[cid] || {}).look || null;
    S().look_fields.forEach(([k, label, group, help]) => {
      let g = groups.find(x => x[0] === group);
      if (!g) groups.push(g = [group, []]);
      const v = e(c.look[k] || ""), need = S().look_needed.includes(k) && !String(c.look[k] || "").trim();
      const orig = shipped ? String(shipped[k] || "") : null;
      g[1].push(`<div class="f wide"><label><span>${e(label)}</span>${need ? `<b class="muted">needed</b>` : `<em class="cv-use" data-cvuse="${k}"></em>`}</label>
        <div class="${orig === null ? "" : "cv-pair"}">
          ${k === "heritage" ? `<input type="text" data-cl="${k}" value="${v}" maxlength="600">` : `<textarea data-cl="${k}" rows="2" maxlength="600">${v}</textarea>`}
          ${orig === null ? "" : `<div class="cv-orig"><textarea rows="2" readonly tabindex="-1" aria-label="Original wording of ${e(label)}">${e(orig)}</textarea>
            <button type="button" class="link" data-cvorig="${k}" title="Put the original wording back in the box on the left">put back</button></div>`}
        </div>
        ${help ? `<small>${e(help)}</small>` : ""}</div>`);
    });
    const opt = (v, label, cur) => `<option value="${e(v)}" ${v === cur ? "selected" : ""}>${e(label)}</option>`;
    const cap = s => s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, " ");
    const full = st.lookFull = lookFull(c);      // as drawn: a field emptied or filled since then redraws the card
    return `<section class="card"><h2>Her look</h2>
      <p class="help"><b>The prompt at the bottom rebuilds as you type.</b> No need to save or reload first. Each box is marked "in this picture" or "not in this picture" for the Shot and Look chosen there: a box marked "not in this picture" does not change that prompt.</p>
      ${shipped ? `<p class="help"><b>Left:</b> her wording now, yours to change. <b>Right:</b> the original she shipped with, which never changes. Copy from it, or use "put back". You can generate from changed wording without saving it.</p>` : ""}
      <p class="help">This is the one place her look is written. Every picture of her is put together from these pieces: her portrait, her clean and adult looks, her wallpaper, and the scene pictures. Her age comes from Age above. The words "unmistakably adult" and her age are always added for you. Build shared-release art with the Family-friendly rating active.</p>
      ${groups.map(([name, rows]) => `<h3>${e(name)}</h3><div class="fields">${rows.join("")}</div>`).join("")}
      ${c.prompt_before_sheet ? `<details><summary>Your earlier hand-written prompt (kept for reference, not used)</summary><p class="small">${e(c.prompt_before_sheet)}</p></details>` : ""}
      <h3>Make a portrait</h3>
      ${full ? `<div class="fields">
          <div class="f"><label><span>Shot</span></label><select data-cvpick="shot">${opt("portrait", "Portrait, 3:4", lookPick().shot)}${opt("wide", "Wide scene, 16:9 wallpaper", lookPick().shot)}</select></div>
          <div class="f"><label><span>Look</span></label><select data-cvpick="look">${S().looks.map(l => opt(l, cap(l), lookPick().look)).join("")}</select></div>
          <div class="f"><label><span>Mood</span></label><select data-cvpick="mood">${opt("", "Her usual expression", lookPick().mood)}${S().moods.map(m => opt(m, cap(m), lookPick().mood)).join("")}</select></div>
          <div class="f wide"><label><span>Somewhere else, for this picture</span></label>
            <textarea data-cvpick="place" rows="2" maxlength="400" placeholder="e.g. riding a motorcycle along the desert roads of Nevada">${e(lookPick().place)}</textarea>
            <small>What she is doing and where. While this has anything in it she is painted there, with her face, her pose and her clothes. Her home setting, wide scene and light are left out so they cannot fight it. Not saved with her card.</small></div>
          <div class="f wide"><label><span>Or a mood in your own words</span></label>
            <input type="text" data-cvpick="own" value="${e(lookPick().own)}" maxlength="200" placeholder="e.g. laughing with her head thrown back, one hand shading her eyes">
            <small>Used instead of the Mood above while this has anything in it. It goes into the prompt just before the style line.</small></div>
          <div class="f wide"><label><span>The prompt this makes</span></label>
            <textarea id="cvprompt" rows="6" class="code" readonly>${fresh ? e(pv.prompt) : ""}</textarea>
            <small id="cvpromptnote">${fresh ? e(pv.error || pv.words + " words. Sent to the AI farm on .213 exactly as shown.") : "Putting it together…"}</small></div>
        </div>`
        : `<div class="fields"><div class="f wide"><label><span>Typed prompt</span></label>
            <textarea data-cf="portrait_prompt" rows="5" class="code">${e(c.portrait_prompt)}</textarea>
            <small>Used until every field marked "needed" is filled in. After that her prompt is put together from her look.</small></div></div>`}
      <div class="row"><button type="button" class="cv-generate" data-cvgenerate="1" ${st.generating ? "disabled" : ""}>
        ${st.generating === cid ? "Painting portrait…" : full && lookPick().shot === "wide" ? "Paint this wide scene" : "Generate new portrait"}</button>
        <span class="help">${full && lookPick().shot === "wide" ? "Queued on the AI farm and filed in the Media Gallery as her wallpaper. Her portrait is not changed."
          : "The finished image becomes this character's portrait. Save &amp; apply to keep it."}
          ${full && lookPick().place.trim() ? " A picture made somewhere else is filed with her other pictures and can show in the game: switch it off in the Media Gallery if it was only a test." : ""}</span></div></section>`;
  }

  function detail(cid) {
    const c = C()[cid];
    const fld = (k, label, attrs, help) => `<div class="f"><label><span>${e(label)}</span></label><input type="text" data-cf="${k}" value="${e(c[k])}" ${attrs || ""}>${help ? `<small>${e(help)}</small>` : ""}</div>`;
    const area = (k, label, rows, help, cls) => `<div class="f wide"><label><span>${e(label)}</span></label><textarea data-cf="${k}" rows="${rows}" ${cls ? `class="${cls}"` : ""}>${e(c[k])}</textarea>${help ? `<small>${e(help)}</small>` : ""}</div>`;
    const ports = `<option value="">At sea / nowhere</option>` + Object.keys(CFG.ports).map(p =>
      `<option value="${e(p)}" ${c.home_port === p ? "selected" : ""}>${e(CFG.ports[p].name)}</option>`).join("");
    const links = [["", "Its own name"], ["lender", "Brand: moneylender (" + CFG.brand.lender + ")"],
                   ["pirate", "Brand: pirate queen (" + CFG.brand.pirate + ")"], ["bank", "Brand: bank (" + CFG.brand.bank + ")"]];
    const mine = linesFor(cid);
    const lineOpts = mine.map(([k, t]) => { const said = sample(spokenTpl(k, t));
      return `<option value="${e(said)}">${e(said.slice(0, 90))}</option>`; }).join("");
    const steer = !V().model_id.startsWith("inworld-tts-2") || V().model_id.includes("flash");
    const parts = [["who", "Who they are"], ["voice", "Voice"], ["look", "Her look & portrait"], ["lines", "Lines (" + mine.length + ")"]];
    const body = st.part === "voice" ? `<section class="card"><h2>Voice</h2><div class="fields">
            ${voicePicker(c)}
            <div class="f"><label><span>Speaking speed</span><b>${Number(c.speaking_rate).toFixed(2)}×</b></label><input type="range" min="0.5" max="1.5" step="0.02" value="${c.speaking_rate}" data-cf="speaking_rate"></div>
            <div class="f"><label><span>Delivery note</span></label><input type="text" data-cf="delivery" value="${e(c.delivery)}" maxlength="200">
              <small>${steer ? "Only full TTS-2 follows this; the current model ignores it." : "Sent with every line, in square brackets, to steer the performance."}</small></div>
            <div class="f wide cv-audition"><label><span>Audition</span></label>
              <textarea id="cvtry" rows="3">${e(c.catchphrase)}</textarea>
              <div class="row"><button type="button" class="cv-play primary" data-cvtry="${e(cid)}">${st.playing === cid + "|try" ? "■ Stop" : "▶ Play this"}</button>
                ${mine.length ? `<select id="cvline" aria-label="One of her lines">${lineOpts}</select><button type="button" data-cvtryline="${e(cid)}">▶ Play their line</button>` : ""}</div></div>
          </div></section>`
      : st.part === "look" ? lookCard(cid, c)
      : st.part === "lines" ? `<section class="card"><h2>Lines ${e(shown(cid))} reads</h2>
            ${mine.length ? `<ul class="cv-mylines">${mine.map(([k, t]) => `<li>${e(sample(t))} <code>${e(k)}</code></li>`).join("")}</ul>`
              : `<p class="muted">None yet. Give them lines under Who reads what.</p>`}
            <p class="help">Change who reads a line on the Cast page, under Who reads what.</p></section>`
      : `<section class="card"><h2>Who they are</h2><div class="fields">
            ${fld("name", "Name", 'maxlength="60"', c.brand_link ? "Shown as the Brand name while linked." : "")}
            ${fld("title", "Title", 'maxlength="80"')}
            <div class="f"><label><span>Name comes from</span></label><select data-cf="brand_link">${links.map(([v, l]) => `<option value="${v}" ${c.brand_link === v ? "selected" : ""}>${e(l)}</option>`).join("")}</select></div>
            <div class="f"><label><span>Age</span></label><input type="number" min="18" max="150" data-cf="age" value="${e(c.age)}"></div>
            ${fld("origin", "Born in", 'maxlength="60"')}
            <div class="f"><label><span>Home port</span></label><select data-cf="home_port">${ports}</select></div>
            <div class="f"><label><span>Colour</span></label><div class="color"><input type="color" data-cf="color" value="${e(c.color)}"></div><small>Used for their speech badge.</small></div>
          </div></section>
          <section class="card"><h2>Profile</h2><div class="fields">
            ${area("catchphrase", "Catchphrase", 2, "Also the default audition line.")}
            ${area("bio", "Story", 5)}
            ${area("quirk", "Quirk", 2)}${area("vice", "Weakness", 2)}${area("secret", "Secret", 2, "Shown only here, on the Admin page.")}
          </div></section>
          <div class="row"><button type="button" class="danger" data-cvdel="${e(cid)}">Remove from the cast</button></div>`;
    const right = `<button type="button" data-cvstep="-1" title="Previous character">‹ Previous</button><button type="button" data-cvstep="1" title="Next character">Next ›</button>
      <button type="button" data-cvback="1">All characters</button>`;
    return head(shown(cid), c.title + (c.origin ? " · from " + c.origin : "") + ". Changes apply with Save & apply.", right, { tabs: folder("data-cvpart", parts, st.part) }) + `
      <div class="cv-detail" style="--cv:${e(c.color)}">
        <aside>${portrait(cid, true)}
          <div class="row"><button type="button" class="primary" data-cvgallery="${e(cid)}" title="Pick from ${e(shown(cid))}'s pictures in the Media Gallery">Choose portrait</button>
            <button type="button" data-cvmost="${e(cid)}" title="Her 3:4 picture the game has shown most (the counts on the Pictures page)">Use her most-shown</button>
            ${c.portrait || c.portrait_video ? `<button type="button" class="link" data-cvnoimg="1">remove</button>` : ""}</div>
          <div class="cv-stats-edit">${S().stat_keys.map(k => `<label><span>${e(S().stat_labels[k])}</span>
            <input type="range" min="0" max="10" step="1" value="${c.stats[k]}" data-cs="${k}"><b>${c.stats[k]}</b></label>`).join("")}</div>
          <p class="help">Pick from her pictures or clips in the Media Gallery (3:4 works best), or make a new one under Her look &amp; portrait.</p>
        </aside>
        <div class="cv-main">${body}</div></div>`;
  }

  function render() {
    if (subtab === "rations") { st.view = "rations"; st.open = null; st.face = null; subtab = ""; }
    if (st.open && !C()[st.open]) st.open = null;
    if (!st.voices && !st.loading && !st.voicesErr && S().key.has_key) loadVoices(false);
    return (typeof voiceTabs === "function" ? voiceTabs("cast") : "") + `<div id="cast">${st.open ? detail(st.open) : st.face ? faceDetail(st.face) : overview()}</div>`;
  }
  function redraw() {
    const m = $m();
    if (section !== "cast" || !m) return;
    const y = window.scrollY;
    m.innerHTML = render();
    window.scrollTo(0, y);
  }


  /* ------------------------------------------------ portrait picker -- */
  /* "Choose portrait" opens this: the persona's own pictures from the Media Gallery (kind persona,
     subject = her cast key), newest first, with her tags as filters. Picking one sets her portrait;
     Save & apply keeps it, like every other Cast edit. */
  const pick = { cid: "", items: [], tag: "", loading: false, err: "" };
  function ensurePickStyle() {
    if (document.getElementById("cv-pick-style")) return;
    const s = document.createElement("style");
    s.id = "cv-pick-style";
    s.textContent = `
      .cvp-back{position:fixed;inset:0;z-index:9000;background:rgba(0,0,0,.72);display:flex;align-items:center;justify-content:center;padding:24px}
      .cvp{background:var(--panel,#1b1714);color:inherit;border:1px solid var(--line,#5a4a3a);border-radius:10px;width:min(1100px,100%);max-height:88vh;display:flex;flex-direction:column;box-shadow:0 20px 60px rgba(0,0,0,.6)}
      .cvp header{display:flex;align-items:center;gap:12px;padding:14px 18px;border-bottom:1px solid var(--line,#5a4a3a)}
      .cvp header h2{margin:0;font-size:1.15rem;flex:1}
      .cvp .cvp-tags{display:flex;flex-wrap:wrap;gap:6px;padding:10px 18px 0}
      .cvp .cvp-tags button{padding:3px 10px;border-radius:999px;border:1px solid var(--line,#5a4a3a);background:transparent;color:inherit;cursor:pointer;font-size:.85rem}
      .cvp .cvp-tags button.on{background:var(--accent,#b8452f);border-color:var(--accent,#b8452f);color:#fff}
      .cvp .cvp-grid{padding:14px 18px 18px;overflow:auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
      .cvp .cvp-tile{position:relative;padding:0;border:2px solid transparent;border-radius:8px;background:#0006;cursor:pointer;overflow:hidden;aspect-ratio:3/4}
      .cvp .cvp-tile:hover,.cvp .cvp-tile:focus-visible{border-color:var(--accent,#b8452f);outline:none}
      .cvp .cvp-tile.cur{border-color:#e0b050}
      .cvp .cvp-tile img,.cvp .cvp-tile video{width:100%;height:100%;object-fit:cover;display:block}
      .cvp .cvp-tile b{position:absolute;left:6px;top:6px;font-size:.7rem;background:#000b;color:#fff;border-radius:4px;padding:1px 6px}
      .cvp .cvp-tile b.nsfw{left:auto;right:6px;background:#a2182b}
      .cvp .cvp-msg{padding:28px 18px;text-align:center;opacity:.8}`;
    document.head.appendChild(s);
  }
  function closeGallery() {
    const b = document.getElementById("cvp-root");
    if (b) b.remove();
    document.removeEventListener("keydown", galleryKey, true);
  }
  function galleryKey(ev) { if (ev.key === "Escape") { ev.stopPropagation(); closeGallery(); } }
  function paintGallery() {
    const root = document.getElementById("cvp-root");
    if (!root) return;
    const cid = pick.cid, cur = (C()[cid] || {}).portrait_video || (C()[cid] || {}).portrait || "";
    const tags = [...new Set(pick.items.flatMap(i => i.tags || []))].sort();
    const list = pick.items.filter(i => !pick.tag || (i.tags || []).includes(pick.tag));
    let body;
    if (pick.loading) body = `<p class="cvp-msg">Opening the Media Gallery…</p>`;
    else if (pick.err) body = `<p class="cvp-msg">${e(pick.err)}</p>`;
    else if (!pick.items.length) body = `<p class="cvp-msg">No pictures of ${e(shown(cid))} in the Media Gallery yet. Make one with the portrait prompt, or add some in the Gallery.</p>`;
    else if (!list.length) body = `<p class="cvp-msg">No pictures with that tag.</p>`;
    else body = `<div class="cvp-grid">${list.map(i => `<button type="button" class="cvp-tile${i.url === cur ? " cur" : ""}" data-cvpick="${e(i.id)}" title="${e((i.title || "") + (i.tags && i.tags.length ? " · " + i.tags.join(", ") : ""))}">
        ${i.type === "video" ? `<video src="${e(i.url)}"${(x => x ? ` poster="${e(x.url)}"` : "")(pick.items.find(x => x.id === i.from_item && x.type === "image"))} muted loop playsinline preload="metadata" onmouseenter="this.play()" onmouseleave="this.pause()"></video>` : `<img src="${e(i.url)}" alt="" loading="lazy">`}${i.url === cur ? "<b>Current</b>" : (i.type === "video" ? "<b>Clip</b>" : "")}${i.nsfw ? '<b class="nsfw">NSFW</b>' : ""}</button>`).join("")}</div>`;
    root.innerHTML = `<div class="cvp-back" data-cvpclose="1"><div class="cvp" role="dialog" aria-modal="true" aria-label="Choose portrait">
      <header><h2>Choose a portrait for ${e(shown(cid))}</h2>
        <a href="#media" data-medialib="persona:${e(cid)}" data-cvpclose="1">Open in Media Gallery</a>
        <button type="button" data-cvpclose="1">Close</button></header>
      ${tags.length ? `<div class="cvp-tags"><button type="button" data-cvptag="" class="${pick.tag ? "" : "on"}">All</button>${tags.map(t => `<button type="button" data-cvptag="${e(t)}" class="${pick.tag === t ? "on" : ""}">${e(t)}</button>`).join("")}</div>` : ""}
      ${body}</div></div>`;
  }
  async function openGallery(cid) {
    ensurePickStyle();
    closeGallery();
    Object.assign(pick, { cid, items: [], tag: "", loading: true, err: "" });
    const root = document.createElement("div");
    root.id = "cvp-root";
    root.addEventListener("click", ev => {
      const t = ev.target.closest("[data-cvpick],[data-cvptag],[data-cvpclose]");
      if (!t) return;
      if (t.dataset.cvptag !== undefined) { pick.tag = t.dataset.cvptag; return paintGallery(); }
      if (t.dataset.cvpick) {
        const it = pick.items.find(i => i.id === t.dataset.cvpick);
        if (it && C()[pick.cid]) {
          const ch = C()[pick.cid];
          if (it.type === "video") {
            // The clip plays in her profile spot; the picture it was made from stays her still.
            ch.portrait_video = it.url;
            const src = pick.items.find(x => x.id === it.from_item && x.type === "image");
            if (src) ch.portrait = src.url;
          } else { ch.portrait = it.url; ch.portrait_video = ""; }
          changed(); closeGallery(); redraw(); toast((it.type === "video" ? "Profile clip" : "Portrait") + " chosen. Save & apply to keep it.");
        }
        return;
      }
      // Backdrop click closes; clicks inside the dialog do not (unless on a close control).
      if (t.classList.contains("cvp-back") ? ev.target === t : true) closeGallery();
    });
    document.body.appendChild(root);
    document.addEventListener("keydown", galleryKey, true);
    paintGallery();
    const res = await api("media/library");
    if (!document.getElementById("cvp-root") || pick.cid !== cid) return;
    pick.loading = false;
    if (!res || !res.ok) pick.err = (res && res.error) || "Could not read the Media Gallery.";
    else pick.items = (res.items || [])
      .filter(i => i.kind === "persona" && i.subject === cid && (i.type === "image" || i.type === "video") && i.enabled !== false && !i.missing)
      .sort((a, b) => String(b.added || "").localeCompare(String(a.added || "")));
    paintGallery();
  }

  /* -------------------------------------------------------------- server -- */
  async function loadVoices(force) {
    st.loading = true;
    let res;
    try { res = await (await fetch("/api/admin/voice/voices" + (force ? "?force=1" : ""))).json(); }
    catch (err) { res = { ok: false, error: "Cannot reach the game server." }; }
    st.loading = false;
    st.voices = res.ok ? res.voices : st.voices;
    st.voicesErr = res.ok ? "" : res.error;
    redraw();
  }
  async function post(path, body) {
    try {
      const r = await fetch("/api/admin/" + path, { method: "POST", headers: { "X-SeaTrader": "admin" }, body: JSON.stringify(body) });
      if ((r.headers.get("Content-Type") || "").startsWith("audio/")) return { ok: true, audio: await r.blob() };
      return await r.json();
    } catch (err) { return { ok: false, error: "Cannot reach the game server." }; }
  }
  function stop() {
    if (st.audio) { st.audio.pause(); URL.revokeObjectURL(st.audio.src); st.audio = null; }
    st.playing = "";
  }
  async function play(cid, text, id) {
    if (st.playing === id) { stop(); return redraw(); }
    stop();
    if (!text.trim()) return toast("Write something for them to say.", true);
    st.playing = id;
    redraw();
    const res = await post("voice/preview", { character: C()[cid] || faceChar(cid), text, model_id: V().model_id, temperature: V().temperature });
    if (st.playing !== id) return;
    if (!res.ok) { st.playing = ""; redraw(); return toast(res.error, true); }
    const a = new Audio(URL.createObjectURL(res.audio));
    st.audio = a;
    a.onended = () => { if (st.audio === a) { stop(); redraw(); } };
    a.play().catch(() => { stop(); redraw(); });
  }
  async function refreshStatus(res) {
    if (res && res.key) Object.assign(A.cast, { key: res.key, cache: res.cache, stats: res.stats });
    redraw();
  }

  /* -------------------------------------------------------------- events -- */
  function onInput(ev) {
    if (section !== "cast") return;
    const el = ev.target, d = el.dataset;
    if (el.id === "cvfilter") { st.filter.q = el.value; return relist(); }
    if (d.cvnum) {
      const path = d.cvnum.split("|"), last = path.pop(), n = Number(el.value);
      const ok = el.value.trim() !== "" && Number.isFinite(n) && (el.tagName === "SELECT" || (n >= Number(el.min) && n <= Number(el.max)));
      el.classList.toggle("bad", !ok);
      if (!ok) return;
      dig(path)[last] = d.cvpct ? Math.round(n) / 100 : Math.round(n);
      return changed();
    }
    if (d.pf && st.face) {
      const [port, role] = st.face.split("|");
      F()[port][role][d.pf] = el.value;
      if (d.pf === "voice_id" && ev.type === "change") redraw();
      return changed();
    }
    if (d.cf && st.open) {
      const c = C()[st.open];
      let v = el.value;
      if (d.cf === "age") { v = parseInt(v, 10); el.classList.toggle("bad", !(v >= 18 && v <= 150)); if (!(v >= 18 && v <= 150)) return; }
      if (d.cf === "speaking_rate") { v = Number(v); const b = el.parentNode.querySelector("label b"); if (b) b.textContent = v.toFixed(2) + "×"; }
      c[d.cf] = v;
      if (d.cf === "age") previewSoon(st.open);
      if (["name", "brand_link", "color"].includes(d.cf) && ev.type === "change") redraw();
      return changed();
    }
    if (d.cl && st.open) {
      const c = C()[st.open];
      c.look[d.cl] = el.value;
      if (ev.type === "change" && st.lookFull !== lookFull(c)) redraw(); else previewSoon(st.open);
      return changed();
    }
    if (d.cvpick && st.open) {
      lookPick()[d.cvpick] = el.value;
      // The button and its note say what will be painted: redraw when that changes.
      if (ev.type === "change" && (d.cvpick === "shot" || d.cvpick === "place")) return redraw();
      return previewSoon(st.open);
    }
    if (d.cs && st.open) { C()[st.open].stats[d.cs] = parseInt(el.value, 10); if (ev.type === "change") redraw(); return changed(); }
    if (d.cvv) {
      const k = d.cvv;
      V()[k] = el.type === "checkbox" ? el.checked : k === "temperature" ? Number(el.value) : el.value;
      if (k === "temperature") { const b = el.parentNode.querySelector("label b"); if (b) b.textContent = Number(el.value).toFixed(2); }
      if (ev.type === "change" && k === "model_id") redraw();
      return changed();
    }
    if (d.cvsay) {
      const key = d.cvsay, v = el.value.replace(/\s+/g, " ").trim();
      if (v === (S().say_defaults[key] || "")) delete sayMap()[key]; else sayMap()[key] = v;
      if (ev.type === "change") redraw();
      return changed();
    }
    if (d.cvline) {
      const key = d.cvline, v = el.value;
      if (v === defaultSpeaker(key)) delete V().lines[key]; else V().lines[key] = v;
      if (ev.type === "change") redraw();
      return changed();
    }
  }

  async function onClick(ev) {
    if (section !== "cast") return;
    const el = ev.target.closest("[data-cvopen], [data-cvface], button");
    if (!el) return;
    const d = el.dataset;
    if (d.cvplay !== undefined) {
      ev.stopPropagation();
      return play(d.cvplay, d.cvtext || C()[d.cvplay].catchphrase, d.cvplay + "|" + (d.cvtext || ""));
    }
    if (d.cvopen && !ev.target.closest("button, input")) { st.open = d.cvopen; stop(); redraw(); return window.scrollTo(0, 0); }
    if (d.cvlib) { stop(); return go("voices"); }
    if (d.cvorig && st.open) {
      const c = C()[st.open], orig = ((S().defaults[st.open] || {}).look || {})[d.cvorig];
      if (orig === undefined || c.look[d.cvorig] === orig) return;
      c.look[d.cvorig] = orig;
      changed();
      return redraw();
    }
    if (d.cvfaceorig && st.face) {
      const [port, role] = st.face.split("|"), was = ((S().face_defaults || {})[port] || {})[role];
      if (!was) return;
      F()[port][role][d.cvfaceorig] = was[d.cvfaceorig] || "";
      changed();
      return redraw();
    }
    if (d.cvview) { st.view = d.cvview; stop(); return redraw(); }
    if (d.cvpart) { st.part = d.cvpart; stop(); redraw(); return window.scrollTo(0, 0); }
    if (d.cvstep && st.open) {
      const order = S().card_groups.flatMap(([g]) => Object.keys(C()).filter(cid => groupOf(cid) === g));
      Object.keys(C()).forEach(cid => { if (!order.includes(cid)) order.push(cid); });
      st.open = order[(order.indexOf(st.open) + Number(d.cvstep) + order.length) % order.length];
      stop(); redraw(); return window.scrollTo(0, 0);
    }
    if (d.cvgroup !== undefined) { st.filter.group = d.cvgroup; return redraw(); }
    if (d.cvface && !ev.target.closest("button, input")) { st.face = d.cvface; stop(); redraw(); return window.scrollTo(0, 0); }
    if (d.cvback) { st.open = null; st.face = null; stop(); redraw(); return window.scrollTo(0, 0); }
    if (d.cvfacetry) return play(d.cvfacetry, document.getElementById("cvfacetry").value, d.cvfacetry + "|face");
    if (d.cvtry) return play(d.cvtry, document.getElementById("cvtry").value, d.cvtry + "|try");
    if (d.cvtryline) return play(d.cvtryline, document.getElementById("cvline").value, d.cvtryline + "|line");
    if (d.cvgallery) return openGallery(d.cvgallery);
    if (d.cvmost || d.cvmostall) {
      if (!st.lib) { if (!st.libLoading) loadLib(); return toast("Still reading the Media Gallery. Try again in a moment.", true); }
      if (d.cvmost) {
        const best = mostShown(d.cvmost);
        if (!best) return toast("The game has not shown a 3:4 picture of her yet.", true);
        const set = useMostShown(d.cvmost);
        if (set) changed();
        redraw();
        const times = shownTimes(best) === 1 ? "once" : shownTimes(best) + " times";
        return toast(set ? "Portrait set to her most-shown picture (shown " + times + "). Save & apply to keep it."
          : "That is already her portrait (shown " + times + ").");
      }
      const ids = Object.keys(C()), set = ids.filter(useMostShown).length, none = ids.filter(cid => !mostShown(cid)).length;
      if (set) changed();
      redraw();
      return toast(set + (set === 1 ? " portrait" : " portraits") + " changed" + (none ? ", " + none + " with no shown 3:4 picture left as they were" : "")
        + (set ? ". Save & apply to keep them." : "."));
    }
    if (d.cvnoimg) { C()[st.open].portrait = ""; C()[st.open].portrait_video = ""; changed(); return redraw(); }
    if (d.cvgenerate) {
      const cid = st.open, full = lookFull(C()[cid]);
      if (full && pv.key !== pvKey(cid)) { clearTimeout(pv.timer); await preview(cid); }
      if (full && pv.error) return toast(pv.error, true);
      const prompt = (full ? pv.prompt : C()[cid].portrait_prompt || "").trim();
      if (!prompt) return toast("Fill in her look first.", true);
      if (full && lookPick().shot === "wide") {      // her wide scene: a wallpaper job, as tools/queue_master_shots.py files it
        const look = lookPick().look, clean = look === "clean";
        const job = await post("media/generate", { kind: "persona", subject: cid, roles: ["wallpaper"], prompt, aspect: "16:9", count: 1,
          nsfw: clean ? "no" : "yes", tags: "master-shot, wallpaper, " + look + (clean ? ", clean" : "") });
        return toast(job.ok ? (job.msg || "Queued.") + " Find it in the Media Gallery under her wallpaper pictures." : job.error, !job.ok);
      }
      st.generating = cid;
      redraw();
      const res = await post("imagegen/portrait", { character: cid, prompt });
      st.generating = "";
      if (!res.ok) { redraw(); return toast(res.error, true); }
      if (C()[cid]) { C()[cid].portrait = res.url; C()[cid].portrait_video = ""; }
      changed();
      redraw();
      toast(res.msg);
      return;
    }
    if (d.cvkey) {
      const key = d.cvkey === "remove" ? "" : (document.getElementById("cvkey").value || "").trim();
      if (d.cvkey === "save" && !key) return toast("Paste the key first.", true);
      const res = await post("voice/key", { key });
      toast(res.ok ? res.msg : res.error, !res.ok);
      if (res.ok) { st.voices = null; st.voicesErr = ""; refreshStatus(res); }
      return;
    }
    if (d.cvcache) {
      if (!d.cvarmed) { d.cvarmed = "1"; el.textContent = "Click again to clear"; setTimeout(() => { if (el.isConnected) { delete d.cvarmed; el.textContent = "Clear saved clips"; } }, 3500); return; }
      const res = await post("voice/clear_cache", {});
      toast(res.ok ? res.msg : res.error, !res.ok);
      return refreshStatus(res);
    }
    if (d.cvvoices) return loadVoices(true);
    if (d.cvadd) {
      const key = (document.getElementById("cvnewkey").value || "").trim().toLowerCase();
      if (!/^[a-z][a-z0-9_]{0,23}$/.test(key)) return toast("Keys start with a letter and use only a-z, 0-9 and _.", true);
      if (C()[key]) return toast("That key is already used.", true);
      C()[key] = { name: key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, " "), title: "", brand_link: "", age: 35,
        origin: "", home_port: "", color: "#" + Math.floor(0x404040 + Math.random() * 0x9f9f9f).toString(16).padStart(6, "0").slice(0, 6),
        portrait: "", voice_id: "", speaking_rate: 1.0, delivery: "", catchphrase: "", bio: "", quirk: "", vice: "", secret: "",
        stats: { cunning: 5, nerve: 5, charm: 5, greed: 5 }, portrait_prompt: "", look: {} };
      st.open = key;
      st.part = "who";
      changed();
      redraw();
      return window.scrollTo(0, 0);
    }
    if (d.cvdel) {
      if (Object.keys(C()).length < 2) return toast("The cast needs at least one character.", true);
      if (!d.cvarmed) { d.cvarmed = "1"; el.textContent = "Click again to remove"; setTimeout(() => { if (el.isConnected) { delete d.cvarmed; el.textContent = "Remove from the cast"; } }, 3500); return; }
      const cid = d.cvdel;
      delete C()[cid];
      Object.keys(V().lines).forEach(k => { if (V().lines[k] === cid) delete V().lines[k]; });
      if (V().custom_news === cid) V().custom_news = "";
      st.open = null;
      changed();
      redraw();
      return toast("Removed. Their lines go back to the usual readers. Save & apply to keep it.");
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const m = $m();
    m.addEventListener("input", onInput);
    m.addEventListener("change", onInput);
    m.addEventListener("click", onClick);
    // the line search, and remembering which groups of lines are open
    m.addEventListener("input", ev => { if (ev.target.id === "cvlineq") { st.lineq = ev.target.value; relines(); } });
    m.addEventListener("toggle", ev => {
      const box = ev.target.closest && ev.target.closest("[data-cvlg]");
      if (!box || st.lineq.trim() || !!st.opened[box.dataset.cvlg] === box.open) return;
      st.opened[box.dataset.cvlg] = box.open;
      relines();
    }, true);
    m.addEventListener("keydown", ev => {
      const card = ev.target.closest && ev.target.closest("[data-cvopen]");
      if (card && ev.target === card && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); card.click(); }
    });
  });

  window.SeaTraderCast = {
    render, sectionChanged: saved => JSON.stringify(CFG.characters) !== JSON.stringify(saved.characters) ||
      JSON.stringify(CFG.voice) !== JSON.stringify(saved.voice),
    leave: () => { stop(); closeGallery(); },
  };
})();
