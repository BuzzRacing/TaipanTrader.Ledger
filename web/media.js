/* SeaTrader media on the player screen and the harbor board.
   The server sends the media library (Admin > Media Library) with /api/info, already filtered:
   while the game is family-friendly, nothing tagged NSFW is in it. This file picks which picture or
   clip to show for a persona, port, ship, cargo or scene, and keeps rotating it by the library's rules:

     random   a new pick each time it comes on screen (or each spoken line, for a persona: from all
              of that persona's pictures and clips, not just the ones tagged "speaking")
     shuffle  a new random pick every N seconds, never the same twice in a row
     rotate   the next one in order every N seconds
     fixed    always the starred (primary) item; with a video chance, a clip wherever there is one

   Screens redraw often, so the current pick for each place is remembered here and survives redraws. */
"use strict";

// Rank badges made on the AI farm are square pictures of a round medallion: show them cut to a circle
// everywhere (fleet card, promotion certificate, Captain's ledger, Tally Book), so the corners never show.
// The hand-drawn badges in /assets/rank-badges/ have ribbon tails and are left as they are.
try {
  const s = document.createElement("style");
  s.textContent = 'img[src*="/media/rank/"]{border-radius:50%}';
  (document.head || document.documentElement).appendChild(s);
} catch (e) { /* no DOM */ }

const Media = (() => {
  let L = { items: {}, rules: { defaults: {}, subjects: {} }, options: {}, fallback: {}, family: false };
  const st = {};            // slot key -> {id, at, seen}
  const GONE_MS = 2500;     // off screen this long = "appears again" for random mode
  // "Images only" (Options > This screen, 20 Nov 2026): this screen never plays a clip, anywhere. Every pick below
  // (and every list handed to a screen) leaves the clips out, so stills show wherever a clip would have played.
  const KEY_IMG = "seatrader_images_only";
  let imagesOnly = false;
  try { imagesOnly = localStorage.getItem(KEY_IMG) === "1"; } catch (e) { /* private mode */ }

  const a = s => String(s == null ? "" : s).replace(/[&<>"']/g, c =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /* Scene pictures are made for ONE slot and nowhere else. They are wide scenes, not figures, so they never turn up
     as a portrait, a speaker picture, a fallback or an "any picture" pick. Two kinds, told apart by role and tag:
       "masthead"   tagged masthead*, reclining       -> the Dashboard masthead only (opts.scene = "masthead")
       "wallpaper"  role wallpaper or tagged
                    wallpaper / master-shot           -> the Ledger's faded page backdrop only (opts.scene = "wallpaper")
       "certificate" tagged certificate (21 Nov 2026) -> the Voyage Certificate only (opts.scene = "certificate"):
                    its port backdrops and the women composed at one side of a wide, dark frame. Checked
                    first, because those pictures also carry the wallpaper tags (an older media.js keeps
                    them off every other screen by those).
       "weather"    role weather or tagged
                    weather / weather-<kind>          -> behind the Newspaper's forecast only (opts.scene = "weather";
                                                         weather-glass.js picks the kind by its tag)
       "ruling"     role tax_good / tax_bad or tagged
                    tax-result (23 Nov 2026)          -> the Port Authority's full-width result screen only
                                                         (customs.js resultArt asks with scene "ruling")
       "rot"        role rot or tagged
                    rot / rot-<cargo>                 -> the rotten-cargo warning pop-up only (player.js rotPicture
                                                         picks by the cargo's tag)
       "pick"       role pick_point / pick_thumbs or tagged
                    pick-button (28 Nov 2026)         -> Powder's pick button in a sea fight only (battle.js)
       "backstage"  tagged backstage (8 Dec 2026)     -> Harbor Activity's chapter hosts only (harbor-activity.js)
     A slot that wants one asks for it by name with opts.scene; every other request leaves all of them out,
     whatever role it asks for and however far it falls back. */
  function sceneOf(i) {
    const marks = [...(i.g || []), ...(i.r || [])].map(x => String(x).toLowerCase());
    if (marks.includes("certificate")) return "certificate";
    if (marks.some(x => x === "tax_good" || x === "tax_bad" || x === "tax-result")) return "ruling";
    if (marks.some(x => x === "reclining" || x.startsWith("masthead"))) return "masthead";
    if (marks.some(x => x === "wallpaper" || x === "master-shot")) return "wallpaper";
    if (marks.some(x => x === "weather" || x.startsWith("weather-"))) return "weather";
    if (marks.some(x => x === "rot" || x.startsWith("rot-"))) return "rot";
    if (marks.some(x => x === "pick_point" || x === "pick_thumbs" || x === "pick-button")) return "pick";
    if (marks.includes("backstage")) return "backstage";
    return "";
  }
  const sceneOk = (i, scene) => { const k = sceneOf(i); return scene ? k === scene : !k; };

  function rule(kind, subject) {
    const d = (L.rules.defaults || {})[kind] || { mode: "random", seconds: 10, video_chance: 0 };
    const s = (L.rules.subjects || {})[kind + ":" + subject] || {};
    return Object.assign({}, d, s);
  }

  /* A persona's PROFILE picture: any request for her that names no emotion or moment. Those rotate at random
     through all her pictures and clips together (27 Nov 2026, Anthony: the same ones kept showing), so one clip
     never stands in front of forty pictures and a "fixed" slot never settles on one. A request for an emotion
     (angry, happy, sly...) or a moment keeps the clips-first rule below. */
  const PROFILE = ["", "portrait", "help", "speaking", "idle"];
  const profile = (kind, role, opts) => kind === "persona" && !(opts && opts.scene) && PROFILE.includes(role || "");

  /* A feeling is filed on some pictures as a role and on others only as a tag ("sly" is a role, "hungry" a tag),
     so a request for one looks at both (28 Nov 2026). Every other role is matched as a role alone. */
  const FEELINGS = ["happy", "angry", "sly", "sad", "hungry", "bored", "curious", "asleep"];
  const inRole = (i, r) => (i.r || []).includes(r) ||
    (FEELINGS.includes(r) && (i.g || []).some(t => String(t).toLowerCase() === r));

  /* Items for one subject (or several) in one role. An item with no roles fits any role.
     Without a match the kind's usual role is tried, then a persona's profile pictures.
     opts.tag keeps to items carrying that Media Library tag (the Registration screen's "registration"). */
  function pool(kind, subjects, role, opts) {
    const all = [].concat(...[].concat(subjects).map(s => ((L.items[kind] || {})[s] || [])))
      .filter(i => sceneOk(i, opts.scene) && (!opts.tag || (i.g || []).includes(opts.tag)));
    const fits = r => all.filter(i => !r || !i.r.length || inRole(i, r) || (opts.scene && sceneOf(i) === opts.scene));
    let list = fits(role);
    if (!list.length && !opts.strict && !opts.scene) {
      if (role !== L.fallback[kind]) list = fits(L.fallback[kind]);
      if (!list.length && kind === "persona") list = fits("portrait");
      if (!list.length) list = all;
    }
    if (!opts.video || imagesOnly) list = list.filter(i => i.t === "image");
    // Clips win for an emotion or a moment (27 Nov 2026, Anthony: "100% of the time there is a video for that
    // request"; profile pictures are the exception, above): when the request allows clips and the library has even one for it, only the clips are in the running, so no still
    // is ever picked, rotated to or starred over them. A request with no clip still gets its stills.
    // Every other kind keeps its stills in the running: the rule's video chance decides between them (choose).
    else if (kind === "persona" && !profile(kind, role, opts) && list.some(i => i.t === "video")) list = list.filter(i => i.t === "video");
    return list;
  }

  function weighted(list, avoid) {
    const pickFrom = list.length > 1 && avoid ? list.filter(i => i.id !== avoid) : list;
    const total = pickFrom.reduce((n, i) => n + (i.w || 1), 0);
    let r = Math.random() * total;
    for (const i of pickFrom) { r -= i.w || 1; if (r <= 0) return i; }
    return pickFrom[pickFrom.length - 1];
  }

  /* Clips or stills. With no chance given (personas, 27 Nov 2026) clips are always chosen when there are any;
     every other kind plays a clip as often as its rule's "video chance" says (7 Dec 2026). */
  function split(list, chance) {
    const vids = list.filter(i => i.t === "video"), stills = list.filter(i => i.t !== "video");
    if (!vids.length || !stills.length) return vids.length ? vids : stills;
    if (chance == null) return vids;
    return Math.random() * 100 < chance ? vids : stills;
  }

  function keyOf(kind, subjects, role, opts) {
    return [kind, [].concat(subjects).join("+"), role || "", opts.slot || "", opts.video ? "v" : "", opts.scene || "", opts.tag || ""].join("|");
  }

  /* The item to show now for a place on screen. opts: {video, fresh, strict, slot, mode}. */
  function choose(kind, subjects, role, opts) {
    opts = opts || {};
    const list = pool(kind, subjects, role, opts);
    if (!list.length) return null;
    const subj = [].concat(subjects)[0];
    const r = rule(kind, subj), mixed = profile(kind, role, opts), asked = opts.mode || r.mode;
    const mode = mixed && asked === "fixed" ? "random" : asked;
    const side = () => mixed ? list : split(list, kind === "persona" ? null : r.video_chance);
    const key = keyOf(kind, subjects, role, opts), now = Date.now();
    let s = st[key];
    const curr = s && list.find(i => i.id === s.id);
    let next = null;
    if (mode === "fixed") {
      // A Fixed kind has no dice to roll, so any video chance means the clip wherever there is one (8 Dec 2026,
      // Anthony: only the Captain with a starred clip played on Registration): the starred clip, else the first.
      const clips = opts.video && r.video_chance > 0 ? list.filter(i => i.t === "video") : [];
      next = clips.length ? clips.find(i => i.p) || clips[0] : list.find(i => i.p) || list.find(i => i.t === "image") || list[0];
    } else if (mode === "rotate") {
      if (!curr) next = list[0];
      else if (opts.fresh || now - s.at >= r.seconds * 1000) next = list[(list.indexOf(curr) + 1) % list.length];
    } else if (mode === "shuffle") {
      if (!curr || opts.fresh || now - s.at >= r.seconds * 1000) next = weighted(side(), curr && curr.id);
    } else {   // random
      if (!curr || opts.fresh || now - s.seen > GONE_MS) next = weighted(side(), curr && curr.id);
    }
    if (next) { s = st[key] = { id: next.id, at: now, seen: now }; return next; }
    s.seen = now;
    return curr;
  }

  function attrs(kind, subjects, role, opts) {
    return `data-mk="${a(kind)}" data-ms="${a([].concat(subjects).join("+"))}" data-mr="${a(role || "")}"` +
      (opts.video ? ' data-mv="1"' : "") + (opts.slot ? ` data-mslot="${a(opts.slot)}"` : "") +
      (opts.mode ? ` data-mmode="${a(opts.mode)}"` : "") + (opts.strict ? ' data-mstrict="1"' : "") +
      (opts.scene ? ` data-mscene="${a(opts.scene)}"` : "") + (opts.tag ? ` data-mtag="${a(opts.tag)}"` : "");
  }

  function element(item, cls, extra) {
    if (item.t === "video") {
      // A clip made from a picture shows that picture while it loads (poster, 20 Nov 2026).
      return `<video class="${a(cls)} mslot" ${extra} data-mid="${a(item.id)}" src="${a(item.u)}"${item.po ? ` poster="${a(item.po)}"` : ""} muted autoplay loop playsinline preload="auto" disablepictureinpicture></video>`;
    }
    return `<img class="${a(cls)} mslot" ${extra} data-mid="${a(item.id)}" src="${a(item.u)}" alt="">`;
  }

  /* HTML for a picture (or clip) of kind/subject in a role. Falls back to a plain picture (the
     Graphics page's), or nothing, when the library has none. */
  function html(kind, subjects, role, cls, fallbackUrl, opts) {
    opts = opts || {};
    // A slot that does not say either way plays clips when the Playback rules give its kind a video chance.
    if (opts.video == null) opts = Object.assign({}, opts, { video: rule(kind, [].concat(subjects)[0]).video_chance > 0 });
    const item = choose(kind, subjects, role, opts);
    if (!item) return fallback(fallbackUrl, cls);
    return element(item, cls, attrs(kind, subjects, role, opts));
  }

  /* What shows when the library has nothing: a picture URL, or a cast entry ({portrait, portrait_video}), whose
     profile clip plays muted and looping over its still (27 Nov 2026). "Images only" drops the clip. */
  function fallback(fb, cls) {
    if (fb && typeof fb === "object") {
      if (fb.portrait_video && !imagesOnly) {
        return `<video class="${a(cls)}" src="${a(fb.portrait_video)}"${fb.portrait ? ` poster="${a(fb.portrait)}"` : ""} muted autoplay loop playsinline preload="auto" disablepictureinpicture></video>`;
      }
      fb = fb.portrait;
    }
    return fb ? `<img class="${a(cls)}" src="${a(fb)}" alt="">` : "";
  }

  function has(kind, subject, role, opts) {
    return pool(kind, subject, role, opts || {}).length > 0;
  }

  /* Swap one element on screen for another item, fading the new one in. */
  function swap(el, item) {
    if (!item || el.dataset.mid === item.id) return;
    if (item.t === "image" && el.tagName === "IMG") {
      const pre = new Image();
      pre.onload = () => {
        if (!el.isConnected) return;
        el.src = item.u;
        el.dataset.mid = item.id;
        el.classList.remove("mfade"); void el.offsetWidth; el.classList.add("mfade");
      };
      pre.src = item.u;
      return;
    }
    const keep = Array.from(el.attributes).filter(x => /^data-m(?!id)/.test(x.name)).map(x => `${x.name}="${a(x.value)}"`).join(" ");
    const cls = Array.from(el.classList).filter(c => c !== "mslot" && c !== "mfade").join(" ");
    const tmp = document.createElement("div");
    tmp.innerHTML = element(item, cls + " mfade", keep);
    el.replaceWith(tmp.firstElementChild);
  }

  function optsOf(el) {
    const d = el.dataset;
    return { video: d.mv === "1", slot: d.mslot || "", mode: d.mmode || "", strict: d.mstrict === "1", scene: d.mscene || "", tag: d.mtag || "" };
  }

  /* Every second: mark what is on screen as seen, and move timed rotations along. */
  function tick() {
    document.querySelectorAll(".mslot[data-mk]").forEach(el => {
      const d = el.dataset, item = choose(d.mk, d.ms.split("+"), d.mr, optsOf(el));
      if (item && item.id !== d.mid) swap(el, item);
    });
  }
  setInterval(tick, 1000);
  // The same switch changed on another window of this device (the harbor board, say).
  window.addEventListener("storage", e => {
    if (e.key !== KEY_IMG) return;
    imagesOnly = e.newValue === "1";
    tick();
  });

  function find(id) {
    for (const k of Object.keys(L.items)) for (const s of Object.keys(L.items[k])) {
      const it = L.items[k][s].find(i => i.id === id);
      if (it) return it;
    }
    return null;
  }

  /* A port's own Mayor or Ship master (cast "mayor_<port>", "shipmaster_<port>"): her pictures are filed under
     the port, in her role. The mood and moment pictures (mayor_congrats, mayor_<rank>...) are left to the scenes
     that ask for them by name. A Mayor is a cast member too, so pictures filed under her own persona count as
     well. Empty for anyone else. */
  function portWoman(cid, video) {
    const m = /^(mayor|shipmaster)_(.+)$/.exec(cid || "");
    if (!m) return [];
    const filed = ((L.items.port || {})[m[2]] || []).filter(i => i.r.includes(m[1]) && !i.r.some(r => r.startsWith(m[1] + "_")));
    return filed.concat((L.items.persona || {})[cid] || [])
      .filter(i => sceneOk(i, "") && ((video && !imagesOnly) || i.t === "image"));
  }

  return {
    /* The library from /api/info. Anything on screen that is no longer allowed is swapped at once. */
    setup(m) {
      if (!m || !m.items) return;
      L = m;
      document.querySelectorAll(".mslot").forEach(el => {
        if (find(el.dataset.mid)) return;
        const d = el.dataset;
        const item = d.mk ? choose(d.mk, d.ms.split("+"), d.mr, optsOf(el)) : null;
        if (item) swap(el, item); else el.remove();
      });
    },
    html, has, choose, fallback, inRole, portWoman,
    /* Only this subject's pictures and clips carrying a tag set in the Media Library, and nothing else: the
       Voyage Chronicle's persona slots (chronicle-*). Tagged pictures still show everywhere else too. */
    tagged(kind, subject, tag) {
      return ((L.items[kind] || {})[subject] || []).filter(i => (i.g || []).includes(tag) && (!imagesOnly || i.t === "image"));
    },
    /* Every item of a kind for these subjects that fits a role (an item with no roles fits any role).
       Used for full-screen backgrounds, which rotate on their own clock. */
    items(kind, subjects, role, video, scene) {
      const out = [];
      [].concat(subjects).forEach(s => ((L.items[kind] || {})[s] || []).forEach(i => {
        if (sceneOk(i, scene || "") && (!role || !i.r.length || inRole(i, role) || (scene && sceneOf(i) === scene)) && ((video && !imagesOnly) || i.t === "image")) out.push(i);
      }));
      return out;
    },
    /* The picture or clip for a persona reading a line: a fresh pick for every line, from every
       picture and clip that persona has in the library, whatever its roles (portrait, speaking,
       angry, idle...). Weights and the video chance still apply, and the same item is never picked
       twice in a row. A line read in a mood the library has pictures for keeps to those. */
    speaker(cid, cls, mood) {
      const own = portWoman(cid, true);
      if (own.length) {
        // A port's Mayor or Ship master follows the persona rule (7 Dec 2026): a line in a mood she has pictures
        // for takes the clip first; any other line rotates through all her stills and clips.
        const felt = mood ? own.filter(i => inRole(i, mood)) : [];
        return element(weighted(felt.length ? split(felt) : own), cls || "", "");
      }
      if (mood && has("persona", cid, mood, { video: true, strict: true })) {
        return html("persona", cid, mood, cls || "", "", { video: true, fresh: true, strict: true, slot: "speak" });
      }
      return html("persona", cid, "", cls || "", "", { video: true, fresh: true, slot: "speak" });
    },
    /* A face for a Story screen (22 Nov 2026), the same video-first rule the Captain screen uses: from a list of
       items, a clip is always chosen when the list has one (27 Nov 2026), else a still.
       cid names whose rule to follow (the Mayor of a port follows the persona rule too, though her port pictures
       are filed under "port"). opts.primary: when a still is chosen, take the starred one (else the first) instead
       of a random one, as before. opts.profile: the list is her profile pictures, so clips and stills take turns at
       random. "Images only" drops the clips, as everywhere. Returns an item or null. */
    pickFace(list, cid, opts) {
      opts = opts || {};
      list = (list || []).filter(i => i && (!imagesOnly || i.t === "image"));
      if (!list.length) return null;
      const side = opts.profile ? list : split(list);
      if (opts.primary && side.length && side[0].t !== "video") return side.find(i => i.p) || side[0];
      return weighted(side, opts.avoid);
    },
    /* A picture or a clip as markup for a Story screen's own layout (no timed swapping): a clip plays muted and
       looping, its still shown as the poster while it loads. */
    faceMarkup(item, cls, extra) {
      if (!item) return "";
      const c = a(cls || ""), x = extra ? " " + extra : "";
      if (item.t === "video") {
        return `<video class="${c}"${x} src="${a(item.u)}"${item.po ? ` poster="${a(item.po)}"` : ""} muted autoplay loop playsinline preload="auto" disablepictureinpicture></video>`;
      }
      return `<img class="${c}"${x} src="${a(item.u)}" alt="">`;
    },
    options: () => L.options || {},
    /* Whether this screen may show the picture at url: it is in the library this screen was sent (the server
       leaves NSFW out while the table or this screen is family-friendly). */
    allowed(url) {
      return !!url && Object.values(L.items).some(subjects => Object.values(subjects).some(list => list.some(i => i.u === url)));
    },
    family: () => !!L.family,
    imagesOnly: () => imagesOnly,
    /* Images only on or off for this screen. Anything on screen changes at once (the next tick); a clip
       played by a screen's own markup changes when that screen next redraws. */
    setImagesOnly(on) {
      imagesOnly = !!on;
      try { if (imagesOnly) localStorage.setItem(KEY_IMG, "1"); else localStorage.removeItem(KEY_IMG); } catch (e) { /* private mode */ }
      tick();
    },
  };
})();
