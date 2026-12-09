"use strict";
const T_FALLBACK = { "table.title": "Harbor View", "table.home": "Home" };
let D = null, S = null, TV = null, VS = {}, scene = null, infoAt = 0, hostSpoken = false;
let tableArt = { personas: {} };
let seaRoutes = null, currentCourse = null, courseScene = null, courseData = null, pirateLane = null;
let chartViewport = null;
let harbourLayouts = {ports:{}}, harbourPlan = null;
let portLanding = null, landingFrame = null;
const unavailableHarbourArt = new Set();
let harbourWarning = '';
const app = document.getElementById("app"), previous = new Map(), SVGNS = "http://www.w3.org/2000/svg";
const portName = key => D?.ports[key]?.name || key || "";
const colorOf = p => COLORS[(p.color || 0) % COLORS.length];
function update(id, html) {
  if (previous.get(id) === html) return null;
  const el = document.getElementById(id);
  if (!el) return null;
  el.innerHTML = html; previous.set(id, html); return el;
}
/* Liquid stage: the Table fills whatever window it is in. The design unit is the 1920x1080 "reference pixel";
   the stage keeps the reference AREA but takes the window's own shape, so a 16:9 screen looks exactly as
   designed while ultrawide, 16:10, 4:3 and upright screens get more width or more height instead of black
   bars. The CSS lays everything out from --w and --h (stage size in reference pixels). */
let resizeTimer = 0;
function fitStage() {
  chartViewport=null;
  const vw = Math.max(1, innerWidth), vh = Math.max(1, innerHeight);
  const k = Math.max(0.25, Math.sqrt(vw * vh / (1920 * 1080)));
  app.style.setProperty("--w", (vw / k).toFixed(2) + "px");
  app.style.setProperty("--h", (vh / k).toFixed(2) + "px");
  app.style.transform = `scale(${k})`;
}
function onResize() {
  app.classList.add("is-resizing");               /* no easing while the window is being dragged */
  fitStage();
  if (D && S) render(true);
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => app.classList.remove("is-resizing"), 250);
}
window.addEventListener("resize", onResize);
window.addEventListener("orientationchange", onResize);
fitStage();
/* --------------------------------------------------------------- the sky -- */
function drawSky(S, travelChart, passage) {
  const layer = document.getElementById('hv-sky');
  layer.setAttribute('aria-hidden','true');
  if (travelChart) {
    const origin = scene.from || scene.encounterRoute?.from;
    const weather = TableDetails.routeWeather(passage, D.ports[origin]?.region, D.ports[scene.port]?.region);
    const art = tableArt.chartWeather?.[weather?.level];
    if (!art || !currentCourse) return update('hv-sky','');
    const {cx,cy,zoom} = TableMotion.frame(currentCourse);
    const width = 1000/zoom, height = 600/zoom;
    const left = cx - width / 2, top = cy - height / 2;
    const label = D.weather[weather.level];
    const region = D.regions[weather.region]?.name || 'Recorded passage';
    layer.setAttribute('aria-label',`${label} · ${region}`);
    layer.removeAttribute('aria-hidden');
    return update('hv-sky',`<g class="chart-weather" transform="translate(${left+width*.4} ${top+height*.33}) scale(${1/zoom})">` +
      `<g class="weather-front" data-level="${weather.level}"><image href="${esc(art)}" x="-188" y="-132" width="376" height="250"/></g>` +
      `<g class="chart-weather-label"><rect x="-96" y="28" width="192" height="46" rx="4"/><text y="47">${esc(label)}</text><text class="chart-weather-region" y="64">${esc(region)}</text></g></g>`);
  }
  const out = [];
  for (const key of Object.keys(D.regions)) {
    const reg = D.regions[key];
    let x = (reg.label_lon - 85) / 50 * 1000, y = (35 - reg.label_lat) / 45 * 600;
    const lvl = S.weather[key] == null ? 0 : S.weather[key];
    let art = "";
    if (lvl >= 3) {
      art = `<ellipse class="cloud" cx="-30" cy="-34" rx="54" ry="26"/><ellipse class="cloud" cx="34" cy="-22" rx="48" ry="24"/>` +
        `<g transform="translate(0 -30)"><path class="spiral" d="M0 -30 A30 30 0 1 1 -30 0 M0 -18 A18 18 0 1 0 18 0 M0 -7 A7 7 0 1 1 -7 0"/>` +
        `<path class="spiral b" d="M0 -30 A30 30 0 1 1 -30 0 M0 -18 A18 18 0 1 0 18 0"/></g>`;
    } else if (lvl === 2) {
      art = `<ellipse class="cloud" cx="-24" cy="-40" rx="46" ry="20"/><ellipse class="cloud" cx="26" cy="-30" rx="42" ry="19"/>` +
        [-38, -22, -6, 10, 26, 42].map((dx, i) => `<line class="rain" style="animation-delay:${(i * .13).toFixed(2)}s" x1="${dx}" y1="-22" x2="${dx - 4}" y2="-10"/>`).join("");
    } else {
      art = [[-34, -30], [8, -42], [36, -24], [-8, -18]].map(([dx, dy], i) =>
        `<path class="glint" style="animation-delay:${(i * 1.2).toFixed(1)}s" transform="translate(${dx} ${dy})" d="M0 -5 L1.3 -1.3 L5 0 L1.3 1.3 L0 5 L-1.3 1.3 L-5 0 L-1.3 -1.3Z"/>`).join("");
    }
    out.push(`<g class="wx${lvl}" transform="translate(${x.toFixed(1)} ${y.toFixed(1)})"><g class="weather-front" data-level="${lvl}"><g transform="scale(1.7)">${art}</g></g>` +
      `<rect class="plaque" x="-76" y="10" width="152" height="50" rx="4"/>` +
      `<text class="sea-wx" y="34">${esc(D.weather[lvl])}</text><text class="sea-name" y="52">${esc(reg.name)}</text></g>`);
  }
  update("hv-sky", out.join(""));
}

/* ------------------------------------------------------------ the pieces -- */
const HULL = "M0 -16 C7 -9 8 6 5 15 L-5 15 C-8 6 -7 -9 0 -16Z";
const SAILS = '<path class="deck" d="M0 -11 C4 -6 4.5 5 3 11 L-3 11 C-4.5 5 -4 -6 0 -11Z"/>' +
  '<rect class="sail" x="-10" y="-7" width="20" height="5.5" rx="1.5"/><rect class="sail" x="-9" y="3" width="18" height="5" rx="1.5"/>';
const pieces = new Map();      // player id -> { g, x, y, port, heading }

const houseOf = p => {
  const house = TV?.houses?.[p.id];
  return scene?.focus?.id === p.id && scene.focus.ships ? { ...house, ships: scene.focus.ships.map(sh => ({ ...sh, hull: sh.hull / Math.max(1, D.ships[sh.type]?.hull || 1) })) } : house;
};

/* A painted ship piece (Media Library > Ships, role "topdown", on white so it lifts off the chart), or "". */
function shipArt(type) {
  const item = Media.choose("ship", [type], "topdown", { mode: "fixed", strict: true });
  return item && item.t === "image" ? cutout(item.u) : "";
}

/* The pictures are painted on plain white. Lift the ship off it in the browser: the white that touches the
   picture's edge becomes clear (inner white, such as sails, stays), and the result is kept. "" until ready. */
const cutouts = new Map();       // url -> data URL, or "" while loading / if it cannot be made
function cutout(url) {
  if (!url) return "";
  if (cutouts.has(url)) return cutouts.get(url);
  cutouts.set(url, "");
  const img = new Image();
  img.onload = () => {
    try {
      const W = 360, c = document.createElement("canvas");
      c.width = c.height = W;
      const x = c.getContext("2d", { willReadFrequently: true });
      x.drawImage(img, 0, 0, W, W);
      const d = x.getImageData(0, 0, W, W), px = d.data, gone = new Uint8Array(W * W), stack = [];
      const white = i => px[i * 4] > 226 && px[i * 4 + 1] > 226 && px[i * 4 + 2] > 226;
      const seed = i => { if (!gone[i] && white(i)) { gone[i] = 1; stack.push(i); } };
      for (let k = 0; k < W; k++) { seed(k); seed((W - 1) * W + k); seed(k * W); seed(k * W + W - 1); }
      while (stack.length) {
        const i = stack.pop(), cx = i % W, cy = (i - cx) / W;
        if (cx > 0) seed(i - 1);
        if (cx < W - 1) seed(i + 1);
        if (cy > 0) seed(i - W);
        if (cy < W - 1) seed(i + W);
      }
      for (let i = 0; i < W * W; i++) {
        if (gone[i]) px[i * 4 + 3] = 0;
        else if ((i % W && gone[i - 1]) || (i % W < W - 1 && gone[i + 1]) || (i >= W && gone[i - W]) || (i < W * (W - 1) && gone[i + W])) {
          px[i * 4 + 3] = Math.min(px[i * 4 + 3], 150);          // soften the rim
        }
      }
      x.putImageData(d, 0, 0);
      cutouts.set(url, c.toDataURL("image/png"));
      for (const rec of pieces.values()) rec.mark = "";        // draw the pieces again with the lifted pictures
      render();
    } catch (e) { console.warn("Could not lift ship picture", e); }
  };
  img.crossOrigin = "anonymous";
  img.src = url;
  return "";
}

function seatAt(port, index, count) {
  const p = D.ports[port];
  if (!p) return { x: 500, y: 560 };
  const side = p.label_left ? 1 : -1;
  return { x: p.x + side * 40, y: p.y + (index - (count - 1) / 2) * 34 };
}

function paintedMarkup(p, fleet) {
  const col = colorOf(p), size = 92;
  const shown = fleet.slice(0, 1).map(sh => ({ sh, u: shipArt(sh.type) }));
  if (!shown.some(x => x.u)) return "";
  let out = `<ellipse class="berth" rx="26" ry="38" fill="${col}"/>`;
  for (let i = shown.length - 1; i >= 0; i--) {
    const { sh, u } = shown[i];
    if (!u) continue;
    out += `<image class="painted${sh.crippled || sh.hull < .5 ? " hurt" : ""}" href="${u}" x="${-size / 2}" y="${-size / 2}" width="${size}" height="${size}"/>`;
  }
  return `<g class="turn"><g class="bob">${out}<circle class="pennant" cx="0" cy="-38" r="5" fill="${col}"/></g></g>` +
    `<circle class="ready-ring" r="30"/>` +
    ((p.ships || 0) > 1 ? `<text class="count" x="24" y="-20">×${p.ships}</text>` : "") +
    `<text class="tag" y="46">${esc(p.firm)}</text>`;
}

function pieceMarkup(p) {
  const house = houseOf(p);
  if (house && house.ships && house.ships.length) {
    const painted = paintedMarkup(p, house.ships);
    if (painted) return painted;
  }
  const n = 1, col = colorOf(p);
  let behind = "";
  for (let i = n - 1; i >= 1; i--) behind += `<path class="hull behind" fill="${col}" transform="translate(${i * 5} ${i * 3.5})" d="${HULL}"/>`;
  return `<g class="turn"><g class="bob">${behind}<path class="hull" fill="${col}" d="${HULL}"/>${SAILS}</g></g>` +
    `<circle class="ready-ring" r="25"/>` +
    `<g class="bars"><rect x="-17" y="-19" width="34" height="38" rx="3"/><path d="M-9 -19 V19 M0 -19 V19 M9 -19 V19"/></g>` +
    ((p.ships || 0) > 1 ? `<text class="count" x="19" y="-13">×${p.ships}</text>` : "") +
    `<text class="tag" y="37">${esc(p.firm)}</text>`;
}

function drawPieces(fighting, S) {
  const layer = document.getElementById("hv-pieces");
  let fleet = layer.querySelector("#hv-fleet");
  if (!fleet) {
    layer.innerHTML = '<g id="hv-ports"></g><g id="hv-marks"></g><g id="hv-fleet"></g>';
    previous.delete("hv-marks"); previous.delete("hv-ports");
    fleet = layer.querySelector("#hv-fleet");
  }
  const byPort = {};
  for (const p of S.players) (byPort[p.port] = byPort[p.port] || []).push(p);
  const seen = new Set();
  for (const port of Object.keys(byPort)) {
    byPort[port].forEach((p, i) => {
      seen.add(p.id);
      const at = seatAt(port, i, byPort[port].length);
      let rec = pieces.get(p.id);
      if (!rec) {
        const g = document.createElementNS(SVGNS, "g");
        g.setAttribute("class", "piece new");
        fleet.appendChild(g);
        rec = { g, x: at.x, y: at.y, port, heading: D.ports[port] && D.ports[port].label_left ? 90 : -90, mark: "" };
        pieces.set(p.id, rec);
      }
      const mark = pieceMarkup(p);
      if (rec.mark !== mark) { rec.g.innerHTML = mark; rec.mark = mark; }
      if (rec.port !== port && (Math.abs(at.x - rec.x) > 1 || Math.abs(at.y - rec.y) > 1)) {
        rec.heading = Math.atan2(at.x - rec.x, -(at.y - rec.y)) * 180 / Math.PI;       // bow toward the new port
      }
      rec.x = at.x; rec.y = at.y; rec.port = port;
      rec.g.style.transform = `translate(${at.x.toFixed(1)}px, ${at.y.toFixed(1)}px)`;
      rec.g.querySelector(".turn").style.transform = `rotate(${rec.heading.toFixed(1)}deg)`;
      rec.g.classList.toggle("ready", Boolean(p.ready && p.present && S.phase === "port"));
      rec.g.classList.toggle("away", !p.present && S.phase !== "lobby" && S.phase !== "ended");
      rec.g.classList.toggle("jailed", Boolean(p.jailed));
      rec.g.classList.toggle("sailing", ['voyage','pirate-approach','battle-aftermath','battle-homeward','storm-aftermath'].includes(scene?.kind) && p.id === scene?.pid);
      if (rec.g.classList.contains("new")) requestAnimationFrame(() => rec.g.classList.remove("new"));
    });
  }
  for (const [id, rec] of pieces) if (!seen.has(id)) { rec.g.remove(); pieces.delete(id); }

  // Ban seals, and the enemy closing in while a fight is on.
  const marks = [];
  for (const key of S.crackdown || []) {
    const p = D.ports[key];
    if (!p) continue;
    const cargo = ((S.bans && S.bans[key]) || []).map(g => (D.goods[g] && D.goods[g].name) || g).join(", ");
    marks.push(`<g class="ban" transform="translate(${p.x} ${p.y})"><circle r="13"/>` +
      `<path d="M-5 1 v-3 a5 5 0 0 1 10 0 v3 M-7 1 h14 v8 h-14z"/>` +
      (cargo ? `<text y="33">${esc(cargo)}</text>` : "") + `</g>`);
  }
  // Each house's home port wears its flag: a ring in the house colour with its crest (or an anchor).
  const homes = {};
  for (const p of S.players) { const h = houseOf(p); if (h && D.ports[h.home]) (homes[h.home] = homes[h.home] || []).push(p); }
  for (const key of Object.keys(homes)) {
    const port = D.ports[key], list = homes[key];
    list.forEach((p, i) => {
      const col = colorOf(p), crest = Faces.of(p).crest, id = "hv-home-" + String(p.id).replace(/\W/g, "");
      const dx = (i - (list.length - 1) / 2) * 44, side = port.label_left ? 1 : -1;
      marks.push(`<g class="home" transform="translate(${(port.x + side * 4 + dx).toFixed(1)} ${(port.y + (port.y < 90 ? 48 : -40)).toFixed(1)})">` +
        `<path class="pole" d="M0 22 V-8"/><path class="flag" fill="${col}" d="M0 -8 H26 L20 0 L26 8 H0Z"/>` +
        `<circle class="disc" r="17" fill="${col}"/>` +
        (crest ? `<clipPath id="${id}"><circle r="14"/></clipPath><image href="${esc(crest)}" x="-14" y="-14" width="28" height="28" clip-path="url(#${id})"/>`
          : `<path class="anchor" d="M0 -9 V9 M-7 3 Q0 12 7 3 M-5 -4 H5"/>`) +
        `<text class="home-tag" y="36">${te("table.home")}</text></g>`);
    });
  }
  const byName = {};
  for (const k of Object.keys(D.ports)) byName[D.ports[k].name] = k;
  (fighting || []).forEach((fight, f) => {
    const rec = pieces.get(fight.id), port = D.ports[byName[fight.where]];
    const cx = port ? port.x + (port.label_left ? 86 : -86) : rec ? rec.x + 60 : 500, cy = port ? port.y + 6 + f * 20 : rec ? rec.y : 300;
    const total = Math.min(14, fight.n || 0), afloat = Math.min(total, Math.round(total * (fight.left || 0) / Math.max(1, fight.n || 1)));
    let foes = "";
    for (let i = 0; i < total; i++) {
      const fx = (i % 5) * 15 - 30, fy = Math.floor(i / 5) * 17 - 12;
      foes += `<g transform="translate(${fx} ${fy}) scale(.62)"><g class="foe${/lord|war|li/i.test(fight.kind || "") ? " lord" : ""}${i >= afloat ? " sunk" : ""}">` +
        `<path class="hull" d="${HULL}"/><rect class="sail" x="-9" y="-6" width="18" height="5" rx="1.5"/><rect class="sail" x="-8" y="3" width="16" height="4.5" rx="1.5"/></g></g>`;
    }
    marks.push(`<g transform="translate(${cx.toFixed(1)} ${cy.toFixed(1)})">` +
      `<circle class="flash" cx="-44" cy="-4" r="2"/><circle class="flash" style="animation-delay:.6s" cx="-36" cy="12" r="2"/>${foes}` +
      `<text class="fight-tag" y="${Math.floor((total - 1) / 5) * 17 + 20}">${esc(t("board.encounter_unknown", { left: fight.left, n: fight.n, enemy: fight.enemy }))}</text></g>`);
  });
  const html = marks.join("");
  if (previous.get("hv-marks") !== html) { previous.set("hv-marks", html); layer.querySelector("#hv-marks").innerHTML = html; }
}


const SHARE_R = 15, lastRing = {}, lastPrice = {};
function ringPath(i, n, r) {
  const gap = 0.10, a0 = -Math.PI / 2 + (i / n) * 2 * Math.PI + gap, a1 = -Math.PI / 2 + ((i + 1) / n) * 2 * Math.PI - gap;
  return `M${(r * Math.cos(a0)).toFixed(2)} ${(r * Math.sin(a0)).toFixed(2)} A${r} ${r} 0 0 1 ${(r * Math.cos(a1)).toFixed(2)} ${(r * Math.sin(a1)).toFixed(2)}`;
}
function drawPorts(S) {
  if (!TV || !TV.ports) return;
  const byId = new Map(S.players.map(p => [p.id, p]));
  const active = new Set(S.players.map(p => p.port));
  for (const h of Object.values(TV.houses || {})) if (h.home) active.add(h.home);
  const out = [];
  for (const key of Object.keys(D.ports)) {
    const port = D.ports[key], info = TV.ports[key];
    if (!info) continue;
    const holders = Object.entries(info.shares || {}).filter(([id]) => byId.has(id)).sort((a, b) => b[1] - a[1]);
    const colours = [];
    for (const [id, n] of holders) for (let i = 0; i < n && colours.length < info.total; i++) colours.push(colorOf(byId.get(id)));
    const before = lastRing[key] || [];
    let ring = "";
    for (let i = 0; i < info.total; i++) {
      const c = colours[i];
      ring += `<path class="seg${c ? "" : " empty"}${c && before[i] !== c ? " fresh" : ""}"${c ? ` stroke="${c}"` : ""} d="${ringPath(i, info.total, SHARE_R)}"/>`;
    }
    lastRing[key] = colours;
    let card = "";
    if (info.prices && scene?.kind === 'trade' && scene.port === key) {
      const goods = Object.keys(info.prices);
      const move = g => { const b = (info.base || {})[g] || info.prices[g]; return b ? (info.prices[g] - b) / b : 0; };
      const rows = goods.sort((a, b) => Math.abs(move(b)) - Math.abs(move(a)) || info.prices[b] - info.prices[a]).slice(0, 3).map((g, i) => {
        const m = move(g), prev = (lastPrice[key] || {})[g], tick = prev != null && prev !== info.prices[g] ? (info.prices[g] > prev ? " tick-up" : " tick-down") : "";
        return `<g class="row${tick}" transform="translate(0 ${i * 17})"><text class="g" x="6" y="13">${esc(((D.goods[g] && D.goods[g].name) || g).slice(0, 9))}</text>` +
          `<text class="v" x="92" y="13">${esc(money(info.prices[g]))}</text>` +
          `<path class="arr ${m > .005 ? "up" : m < -.005 ? "down" : "flat"}" d="${m > .005 ? "M106 12 l4 -8 l4 8z" : m < -.005 ? "M106 5 l4 8 l4 -8z" : "M105 9 h10"}"/></g>`;
      }).join("");
      lastPrice[key] = Object.assign({}, info.prices);
      card = `<g class="pcard" transform="translate(${(-60).toFixed(0)} ${port.y < 90 ? 20 : 20})"><rect width="120" height="55" rx="6"/>${rows}</g>`;
    }
    if (colours.length || card || active.has(key)) {
      out.push(`<g class="share-ring" transform="translate(${port.x} ${port.y})">${ring}</g>` +
        (card ? `<g transform="translate(${port.x} ${port.y})">${card}</g>` : ""));
    }
  }
  update("hv-ports", out.join(""));
}

let campaignView = null;
function drawCampaign() {
  const history=TV?.campaign, caption=document.getElementById('hv-campaign-caption');
  caption.hidden=Boolean((scene && scene.kind !== 'chapter') || !history);
  app.classList.toggle('has-campaign-key', !caption.hidden);
  if (caption.hidden) return update('hv-campaign','');
  const key = JSON.stringify(history);
  if (campaignView?.key === key && campaignView.data === D && campaignView.routes === seaRoutes) {
    update('hv-campaign', campaignView.map);
    return update('hv-campaign-caption', campaignView.caption);
  }
  const out=[];
  for(const leg of (history.routes || []).slice(0,12)) {
    if (!Number.isFinite(leg.count) || leg.count<=0) continue;
    const course=TableMotion.plan(seaRoutes,D.ports,leg.origin,leg.dest);
    if(course) out.push(`<path class="campaign-lane" stroke-width="${Math.min(4,1+Math.log2(leg.count))}" d="${course.path}"><title>${esc(portName(leg.origin))} to ${esc(portName(leg.dest))}: ${leg.count} recorded passages</title></path>`);
  }
  for(const [key,count] of Object.entries(history.visits || {})) {
    const p=D.ports[key];
    if (!p || !Number.isFinite(count) || count<=0) continue;
    out.push(`<g class="campaign-visit" transform="translate(${p.x} ${p.y})"><title>${esc(portName(key))}: ${count} visits</title><circle r="${Math.min(31,18+Math.log2(count+1)*3)}"/><text y="-37">${count} ${count===1?'visit':'visits'}</text></g>`);
  }
  const favoured = new Set(history.favoured || []);
  for (const [port, point] of Object.entries(D.ports)) {
    const count = history.contracts?.[port];
    const seal = Number.isInteger(count) && count > 0;
    const pennant = favoured.has(port);
    if (!seal && !pennant) continue;
    const side = point.x > 890 ? -1 : 1;
    const x = point.x + side * 32;
    const y = point.y > 535 ? point.y - 23 : point.y + 29;
    if (seal) {
      out.push(`<g class="campaign-contract" transform="translate(${x} ${y})"><title>${esc(portName(port))}: ${count} completed ${count === 1 ? 'contract' : 'contracts'}</title><circle r="9"/><path d="M-4 0l3 3 5-6"/></g>`);
    }
    if (pennant) {
      const flagX = x + (seal ? side * 24 : 0);
      out.push(`<g class="campaign-favoured" transform="translate(${flagX} ${y})"><title>${esc(portName(port))}: Favoured standing</title><path d="M-6 9V-9H8L4-4 8 1H-6Z"/></g>`);
    }
  }
  const home=D.ports[history.home], stage=history.estate?.stage;
  if(home && Number.isInteger(stage) && stage>0 && stage<=3) {
    const wings=stage>=2?'<path d="M-28 8V-7h12v15M16 8V-7h12v15"/>':'';
    const crown=stage===3?'<path d="M-10 -22l-4 -9 9 4 5 -8 5 8 9 -4 -4 9Z"/>':'';
    out.push(`<g class="campaign-estate" transform="translate(${home.x} ${Math.min(565,home.y+67)})"><title>${esc(history.estate.title || 'Estate')}</title><path d="M-16 8v-23L0 -25 16 -15V8ZM-4 8V-4h8V8"/>${wings}${crown}<text y="24">${esc(history.estate.title || '')}</text></g>`);
  }
  const visits=Object.values(history.visits || {}).filter(n=>Number.isFinite(n)&&n>0).length;
  const markers = [
    history.history_available ? `<span class="key-visit">${visits} ports visited</span>` : '',
    out.some(mark => mark.startsWith('<path class="campaign-lane"')) ? '<span class="key-route">Recorded passages</span>' : '',
    out.some(mark => mark.startsWith('<g class="campaign-contract"')) ? '<span class="key-contract">Completed contracts</span>' : '',
    favoured.size ? '<span class="key-favoured">Favoured ports</span>' : '',
    stage > 0 && history.estate.title ? `<span class="key-estate">${esc(history.estate.title)}</span>` : ''
  ].filter(Boolean);
  campaignView = {key, data:D, routes:seaRoutes, map:out.join(''), caption:`<strong>Year ${esc(history.year)}</strong>${markers.join('')}`};
  update('hv-campaign',campaignView.map);
  update('hv-campaign-caption',campaignView.caption);
}


const whoOf = key => VS.cast?.[key] || {};
const fact = (label, value) => `<span><small>${esc(label)}</small><b>${esc(value)}</b></span>`;

function stormWeaponFacts({guns, cannons}) {
  return (guns === null ? '' : fact('Guns lost', guns)) +
    (cannons === null ? '' : fact('Cannons lost', cannons));
}
const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
function sceneElapsed() {
  const now = director.paused || director.hidden ? director.pausedAt : Date.now();
  return Math.max(0, now - scene.startedAt);
}
function stopNarration() {
  Voice.drop('table');
  if (scene?.voiceStarted && !scene.voiceEndedAt) scene.voiceEndedAt = Date.now();
}
let explicitChart = false;
let sceneBridgeTimer = null;
const director = new TableDirector(next => {
  if (next) explicitChart = false;
  Voice.drop('table');
  scene = next;
  document.getElementById('hv-linger').setAttribute('aria-pressed', String(director.linger));
  if (!reduced()) {
    clearTimeout(sceneBridgeTimer);
    app.classList.remove('is-scene-changing');
    void app.offsetWidth;
    app.classList.add('is-scene-changing');
    sceneBridgeTimer = setTimeout(() => app.classList.remove('is-scene-changing'), 650);
  }
  render(true);
  speakScene();
  if (next && !director.hidden) sceneSound(next);
});
director.canAdvance = s => {
  const now = Date.now(), age = now - s.startedAt;
  if (s.fast) return age >= s.duration;
  const minimum = Math.max(s.duration, s.kind === 'voyage' ? s.travelDuration || 6500 : s.detailHold || 0);
  const reading = Math.max(minimum, Math.min(16000, 1600 + (s.presentationText || '').length * 40));
  if (age >= (s.quick ? 18000 : 28000)) return true;
  if (!s.voiceExpected || Voice.muted()) return age >= reading;
  if (s.voiceEndedAt) return age >= minimum && now >= s.voiceEndedAt + 900;
  if (s.voiceStarted) return false;
  return age >= reading;
};

function sceneSound(s) {
  const moment = s.frame?.moment || s.frame?.kind;
  const cue = s.kind === 'battle' ? ({ sighting: 'battle.alert', broadside: 'battle.broadside', enemy_hit: 'battle.enemy_hit',
    we_are_hit: 'battle.we_are_hit', boarding: 'battle.boarding.clash',
    victory: 'stinger.victory', defeat: 'stinger.defeat', got_away: 'battle.got_away', retreat: 'battle.retreat' })[moment]
    : s.kind === 'storm' ? 'ship.groan' : s.kind === 'promotion' ? 'stinger.promotion'
    : s.kind === 'jail' ? 'jail.door' : s.kind === 'news' ? 'crier.headline'
    : s.kind === 'host' ? 'turn.new' : ({ buy: 'trade.buy.success', sell: 'trade.sell.success', repair: 'ship.repair',
      ship: 'ship.purchased', protect: 'deal.heavy', loan: 'desk.coin', bank: 'desk.coin' })[s.type];
  if (cue) SeaAudio.playOnce('table:' + TV.game_id + ':' + s.key, cue);
}

function chooseArt(who, mood, key, port, story) {
  const reckoning = tableArt.battleReckoningPortrait;
  const reckoningShot = reckoning && who === 'bosun' && story?.kind === 'reckoning' && story.source === 'battle' &&
    (mood === 'happy' || story.report?.outcome === 'broke_off');
  const pair = tableArt.battlePortraits;
  const battleShot = story?.kind === 'battle' && story.peer !== story.who && pair?.[who] &&
    pair?.[story.who] && pair?.[story.peer];
  const named = /^(mayor|shipmaster)_(.+)$/.exec(who || '');
  const catalog = [...Media.items('persona', who),
    ...Media.items('persona', who, null, false, 'wallpaper').filter(i => (i.g || []).some(tag => tag === 'table-' + mood))];
  const dedicated = catalog.filter(i => i.t === 'image' && (i.g || []).includes('table-' + mood));
  const figures = catalog.filter(i => i.t === 'image' && !notFigure(i));
  const portraits = figures.filter(i => !(i.r || []).length || i.r.includes('portrait'));
  const matchingMood = figures.filter(i => Media.inRole(i,mood));
  let portArt = [];
  let arrivalArt = null;
  const portRole = named?.[1] || ({comprador:'keeper', shipwright:'shipmaster', mayor:'mayor'})[who];
  if (portRole && (named || port)) {
    const images = Media.items('port', named ? named[2] : port);
    const base = portRole;
    const role = base === 'mayor' && ['promotion','milestone'].includes(story?.kind) ? 'mayor_congrats' : base;
    const stills = r => images.filter(i => i.t === 'image' && (i.r || []).includes(r));
    portArt = [...stills(role), ...stills(base)];
    if (story?.kind === 'arrival' && base === 'mayor') {
      arrivalArt = images.find(i => i.t === 'image' && (i.g || []).includes('table-arrival'));
    }
  }
  const family = Media.family?.() !== false;
  const subject = !named && portRole ? who + ':' + port : who;
  const local = portArt.filter(i => !family || !i.nsfw);
  if (local.length && (portRole === 'keeper' || portRole === 'shipmaster' && !named)) {
    return rotateTablePortrait(subject, key, local);
  }
  const pool = [arrivalArt, ...portArt, ...dedicated, ...matchingMood, ...portraits, ...figures].filter(Boolean);
  if (!family) {
    const adult = pool.filter(i => i.nsfw);
    if (adult.length) return rotateTablePortrait(subject,key,adult);
  }
  if (reckoningShot) return { u:'/assets/table/' + reckoning, t:'image', reckoningPortrait:true };
  if (battleShot) return { u:'/assets/table/' + pair[who], t:'image', battlePortrait:true };
  const bundled = tableArt.personas[who]?.[mood];
  const first = arrivalArt || portArt.find(i => i.p) || portArt[0] || dedicated[0] ||
    (bundled && {u:'/assets/table/' + bundled,t:'image'}) || matchingMood[0] || portraits.find(i=>i.p);
  return rotateTablePortrait(subject,key,[first,...pool].filter(i => i && !i.nsfw));
}

const tablePortraits = new Map();
function rotateTablePortrait(subject, key, items) {
  const pool = [...new Map(items.map(item => [item.u,item])).values()];
  if (!pool.length) return null;
  const last = tablePortraits.get(subject);
  const index = pool.findIndex(item => item.u === last?.url);
  const next = pool[last?.key === key && index >= 0 ? index : (index + 1) % pool.length];
  tablePortraits.set(subject,{key,url:next.u});
  return next;
}

/* A persona picture that is a wide scene for another screen: tagged or filed as wallpaper / master shot, or masthead. */
function notFigure(item) {
  const marks = [...(item.g || []), ...(item.r || [])].map(x => String(x).toLowerCase());
  return marks.some(x => x === 'wallpaper' || x === 'master-shot' || x === 'reclining' || x.startsWith('masthead'));
}

function characterOf(s) {
  if (!s) return 'gamemaster';
  if (s.who) return s.who;
  return ({ buy: 'comprador', sell: 'comprador', bank: 'banker', loan: 'lender', protect: 'agent', repair: 'shipwright',
    ship: 'shipwright', contract_taken:'mayor', contract_done:'mayor', guns: 'bosun', seized: 'officer_' + s.port, customs: 'officer_' + s.port,
    declare: 'officer_' + s.port, tax: 'officer_' + s.port, jail: 'warden_' + s.port,
    shipwreck: 'narrator', won: 'bosun', ransom: 'bosun', retreat: 'bosun', plundered: 'bosun',
    arrived: 'mayor', shares: 'mayor', estate: 'mayor', gift: 'mayor', band: 'mayor', patron: 'mayor' })[s.type] || 'gamemaster';
}

function lineText(key, report = {}) {
  if (!key || !T[key]) return '';
  return t(key, { goods: (report.cargo || []).map(c => D.goods[c.good]?.name || c.good).join(', '),
    port: portName(report.landing?.port || report.port), yard: portName(report.landing?.yard_port) });
}
const words = (key, fallback) => T[key] == null ? fallback : t(key);

function cargoPanel(entries, label, movement = null) {
  const cargo = entries.filter(([good]) => D.goods[good]);
  if (!cargo.length) return '';
  const lead = cargo.slice().sort((a,b) => b[1]-a[1])[0][0];
  const art = Media.choose('cargo', [lead], 'card', {mode:'fixed',strict:true});
  const picture = art?.t === 'image' ? art.u : D.graphics?.goods?.[lead];
  const change = movement === null ? '' : `<span class="hv-cash-move ${movement > 0 ? 'credit' : movement < 0 ? 'debit' : ''}">${esc((movement > 0 ? '+' : '') + money(movement))} silver</span>`;
  return `<div class="hv-cargo-panel">${picture ? `<img src="${esc(picture)}" alt="${esc(D.goods[lead].name)}">` : ''}<div><small>${esc(label)}</small><strong>${esc(cargo.map(([good,qty]) => `${qty.toLocaleString()} ${D.goods[good].name}`).join(' · '))}</strong>${change}</div></div>`;
}

function percent(value) {
  if (!Number.isFinite(value)) return '—';
  return (value * 100).toFixed(1).replace(/\.0$/, '') + '%';
}

function customsPortrait(who, port, report, key) {
  const exactRole = report.status === 'verdict'
    ? 'taxlady_' + (report.result?.caught ? 'caught' : (report.result?.lines || []).some(line => line.units && !line.back) ? 'buyout' : 'tax')
    : 'taxlady_bored';
  const own = Media.items('persona', who).filter(item => item.t === 'image' && !notFigure(item));
  const local = Media.items('port', port).filter(item => item.t === 'image' && (item.r || []).includes(exactRole));
  const portrait = whoOf(who).portrait;
  return rotateTablePortrait('customs:' + who, key, [...local, ...own, ...(portrait ? [{u:portrait,t:'image'}] : [])]);
}

function portVisitRows(report, completed = false) {
  let rows = '';
  for (const [kind, label] of [['buy', 'Cargo bought'], ['sell', 'Cargo sold']]) {
    const cargo = Object.entries(report?.[kind] || {}).filter(([, qty]) => Number.isFinite(qty) && qty > 0)
      .map(([good, qty]) => `${qty.toLocaleString()} ${D.goods[good]?.name || good}`);
    if (cargo.length) rows += fact(label, cargo.join(' · '));
  }
  const work = [
    ['repair', 'repair', 'repairs'], ['ship', 'ship purchase', 'ship purchases'],
    ['guns', 'armament purchase', 'armament purchases'],
    ...(completed ? [['gift', 'gift', 'gifts']] : [])
  ].filter(([key]) => Number.isInteger(report?.counts?.[key]) && report.counts[key] > 0)
    .map(([key, singular, plural]) => `${report.counts[key]} ${report.counts[key] === 1 ? singular : plural}`);
  if (work.length) rows += fact('Shipyard & ashore', work.join(' · '));
  for (const [key, label] of [['deposit', 'Bank deposits'], ['withdraw', 'Bank withdrawals']]) {
    const amount = report?.bank_moves?.[key];
    if (Number.isFinite(amount) && amount > 0) rows += fact(label, money(amount));
  }
  return rows;
}

function portDetails(port, focus, visit, landing = false, state = S) {
  const place = D.ports[port], book = TV?.ports?.[port] || {};
  if (!place || (!landing && !TV?.ports?.[port])) return '';
  const weather = state.weather?.[place.region] ?? 0;
  const prices = Object.entries(book.prices || {}).filter(([good,price]) => D.goods[good] && Number.isFinite(price));
  const movement = ([good,price]) => {
    const base = book.base?.[good];
    return Number.isFinite(base) && base > 0 ? (price - base) / base : 0;
  };
  const movers = prices.sort((a,b) => Math.abs(movement(b)) - Math.abs(movement(a)) || b[1] - a[1]).slice(0,4);
  const market = movers.length ? movers.map(row => {
    const [good,price] = row, move = movement(row), direction = move > .005 ? 'up' : move < -.005 ? 'down' : 'flat';
    const change = direction === 'flat' ? 'steady' : `${move > 0 ? '+' : ''}${Math.round(move * 100)}%`;
    return `<span class="hv-port-market-row ${direction}"><b>${esc(D.goods[good].name)}</b><strong>${esc(money(price))}</strong><em>${change}</em></span>`;
  }).join('') : '<p class="hv-port-empty">No market prices posted.</p>';
  const players = (state.players || []).filter(player => player.port === port);
  const fleetCount = players.reduce((sum,player) => sum + (Array.isArray(player.ships) ? player.ships.length : Number(player.ships) || 0),0);
  const ownShips = Array.isArray(focus?.ships) ? focus.ships.length : Number(focus?.ships) || 0;
  const fleetNames = players.map(player => esc(player.firm || player.name || 'Trading house')).join(' · ');
  const byId = new Map((state.players || []).map(player => [player.id,player]));
  const holders = Object.entries(book.shares || {}).filter(([,count]) => Number.isFinite(count) && count > 0);
  const held = holders.reduce((sum,[,count]) => sum + count,0);
  const shareNames = holders.slice(0,3).map(([id,count]) => `${esc(byId.get(id)?.firm || TV.houses?.[id]?.captain || 'A house')} ${count}`).join(' · ');
  const home = TV.houses?.[focus?.id]?.home === port;
  const services = [
    (place.shipyard || home) && 'Shipyard',
    (place.bank || home) && 'Bank',
    (place.warehouse || home) && 'Warehouse'
  ].filter(Boolean);
  const banned = state.crackdown?.includes(port);
  const forbidden = ((state.bans?.[port] || place.forbidden || [])).filter(good => D.goods[good]).map(good => D.goods[good].name);
  const notice = banned ? `Trade ban in force${forbidden.length ? ' · ' + forbidden.join(', ') : ''}`
    : forbidden.length ? `Restricted cargo · ${forbidden.join(', ')}` : 'Harbour trade is open';
  if (landing) return {
    weather: D.weather[weather] || 'Unknown',
    services,
    cards: `<article><h2>Market activity</h2><div class="hv-port-market">${market}</div></article>
      <article><h2>Fleet at quay</h2><p class="pl-value">${fleetCount} ${fleetCount === 1 ? 'ship' : 'ships'}</p>
        <p>${fleetNames || 'No houses at anchor'}</p></article>
      <article><h2>Harbour shares</h2><p class="pl-value">${held} / ${book.total || 0} held</p>
        <p>${shareNames || 'No shares held'}</p></article>
      <article class="pl-notice"><h2>Port notice</h2><p>${esc(notice)}</p>
        ${services.length ? `<p>${services.join(' · ')}</p>` : ''}</article>`
  };
  const visitRows = portVisitRows(visit);
  return `<header class="hv-port-business-head"><div><p>PORT BUSINESS · ${esc(portName(port).toUpperCase())}</p><h1>Port Details</h1></div><b class="hv-port-open${banned ? ' is-banned' : ''}">${banned ? 'BANNED' : 'MARKET OPEN'}</b></header>
    <div class="hv-port-vitals">
      <span><small>Weather</small><b>${esc(D.weather[weather] || 'Unknown')}</b></span>
      <span><small>Fleet at quay</small><b>${fleetCount} ${fleetCount === 1 ? 'ship' : 'ships'}</b></span>
      <span><small>Your fleet</small><b>${ownShips} ${ownShips === 1 ? 'ship' : 'ships'}</b></span>
      <span><small>Harbour shares</small><b>${held} / ${book.total || 0} held</b></span>
    </div>
    <section class="hv-port-visit"><h2>This visit</h2>
      ${visitRows ? `<div class="hv-port-ledger-rows">${visitRows}</div>` :
        '<p class="hv-port-empty">No purchases, sales, shipyard work, or bank transfers recorded yet.</p>'}
    </section>
    <div class="hv-port-business-grid">
      <section><h2>Market activity</h2><div class="hv-port-market">${market}</div></section>
      <section class="hv-port-ashore"><h2>Business ashore</h2>
        <p><small>Fleet</small><b>${fleetNames || 'No other houses at anchor'}</b></p>
        <p><small>Share book</small><b>${shareNames || 'No shares held'}</b></p>
        <div class="hv-port-services">${services.length ? services.map(service => `<span>${service}</span>`).join('') : '<span>Open roadstead</span>'}</div>
      </section>
    </div>
    <p class="hv-port-notice${banned ? ' is-banned' : ''}"><small>Port notice</small><b>${esc(notice)}</b></p>`;
}

function stageData() {
  const s = scene, p = s?.focus || TV.focus, who = characterOf(s), r = s?.report || {};
  if (s?.kind === 'chapter') return {who, title:`Year ${s.year}`, text:'', facts:'', cargo:'', clips:[],
    state:s.state, focus:p, location:portName(p?.port)};
  let title = '', text = s?.text || '', facts = '', eyebrow = '', location = portName(s?.port || p?.port), mood = s?.mood || 'speaking', portLedger = null;
  let clips = (s?.clips || []).filter(Boolean), backdrop = null, full = false, cargo = '';
  const passage = TableDetails.passage(s), receipt = TableDetails.receipt(s);
  const voice = s?.voice || {};
  if (!s || ['host','departure','landfall','return'].includes(s.kind)) {
    const key = s?.hostKey || (S.phase === 'lobby' ? 'gm.welcome' : S.phase === 'ended' ? 'gm.finale' : p?.storm ? 'gm.storm' : p?.battle ? 'gm.ask_battle' : 'gm.ask_sail');
    const host = s?.hostLine || s?.host?.[key] || TV.host?.[key];
    title = whoOf('gamemaster').name || 'Madame Anahit Sarkissian';
    text = host?.quiet ? '' : host?.text || whoOf('gamemaster').catchphrase || '';
    clips = host?.clip ? [host.clip] : [];
    mood = s?.mood || (S.phase === 'ended' || S.phase === 'lobby' ? 'happy' : p?.ready ? 'sly' : 'host');
  } else if (s.kind === 'voyage') {
    title = `${portName(s.from)} → ${portName(s.port)}`; location = title;
    const rough = passage?.sea >= 2;
    mood = rough ? 'storm' : 'underway';
    backdrop = Media.choose('scene', [rough ? passage.sea === 3 ? 'typhoon' : 'storm' : 'voyage'], 'background', { mode: 'fixed', strict: true });
    if (passage) {
      if (passage.sea !== null) facts += fact('Recorded sea', D.weather[passage.sea]);
      if (passage.orders) facts += fact('If attacked', passage.orders === 'fight' ? 'Fight' : 'Run');
      if (passage.protect !== null) facts += fact("Li Yue's protection", passage.protect ? `${passage.protect} ${passage.protect === 1 ? 'month' : 'months'}` : 'Unprotected');
    }
  } else if (['battle-aftermath','battle-homeward','storm-aftermath'].includes(s.kind)) {
    full=true;
    const aftermath=TableDetails.aftermath(r);
    title=s.kind==='battle-homeward'?'Making for '+portName(s.port):s.kind==='storm-aftermath'?'The fleet after the storm':'The fleet after the battle';
    if (aftermath) facts=fact('Surviving ships',aftermath.survivors);
    if (s.kind === 'storm-aftermath') {
      if (aftermath) facts += fact('Ships lost',aftermath.lost)
        +(aftermath.lost?fact('Lost vessels',aftermath.ships.filter(s=>s.lost).map(s=>s.name).join(' · ')):'');
      const losses = TableDetails.stormLosses(r);
      facts += stormWeaponFacts(losses);
      const goods = losses.cargo.filter(item => D.goods[item.good]);
      if (goods.length) cargo = cargoPanel(goods.map(item => [item.good, item.qty]), 'Cargo lost overboard');
      if (r.landing?.port) facts += fact('Making port', portName(r.landing.port));
    }
  } else if (s.kind === 'pirate-approach') {
    full=true; title='Pirate sails on the horizon';
    const encounter=TableDetails.pirates(s);
    if (s.encounterRoute) location = `${portName(s.encounterRoute.from)} → ${portName(s.encounterRoute.to)}`;
    if (encounter?.orders) text = encounter.orders === 'run' ? 'Attempting escape' : 'Turning to engage';
    facts=encounter?.orders?fact('Recorded orders',encounter.orders==='run'?'Run':'Fight'):'';
  } else if (s.kind === 'arrival') {
    full = true; title = portName(s.port);
    backdrop = Media.choose('port', [s.port], 'arrival', { mode: 'fixed', strict: true })
      || Media.choose('port', [s.port], 'banner', { mode: 'fixed', strict: true });
    const visit = TV.current_visit;
    portLedger = portDetails(s.port, p, visit?.port === s.port && s.sequence === 'arrival:' + visit.start ? visit : null);
  } else if (s.kind === 'storm' || (s.kind === 'reckoning' && s.source === 'storm')) {
    full = true;
    if (D.ports[r.origin] && D.ports[r.dest0]) location = `${portName(r.origin)} → ${portName(r.dest0)}`;
    title = words('storm.title.' + r.band, 'Storm at sea');
    text = lineText(s.textKey, r);
    backdrop = Media.choose('scene', [r.typhoon ? 'typhoon' : 'storm'], 'background', { mode: 'fixed' });
    if (s.kind === 'reckoning') {
      facts = fact(words('storm.t.hull','Hull lost'), (r.hull_full ? Math.round(100 * r.hull_lost / r.hull_full) : 0) + '%')
        + fact(words('storm.t.cargo','Cargo lost'), money(r.cargo_cost || 0))
        + stormWeaponFacts(TableDetails.stormLosses(r))
        + fact('Making port', portName(r.landing?.port));
    }
  } else if (s.kind === 'battle' || (s.kind === 'reckoning' && s.source === 'battle')) {
    if (s.encounterRoute) location = `${portName(s.encounterRoute.from)} → ${portName(s.encounterRoute.to)}`;
    full = true;
    title = s.kind === 'reckoning' ? words('battle.res.' + r.outcome, 'The Reckoning') : s.frame?.cap || r.enemy || 'At close quarters';
    backdrop = Media.choose('scene', [r.kind === 'lord' ? 'seafight_lord' : 'seafight_pirates', 'battle'], s.frame?.moment || 'event', { mode: 'fixed' });
    if (s.kind === 'reckoning') {
      text = words('battle.res.reason_' + r.outcome, '');
      facts = fact(words('battle.res.sunk','Enemy sunk'), `${r.sunk} / ${r.n}`)
        + fact('Ships home', `${(r.ships || []).filter(x => !x.lost).length} / ${(r.ships || []).length}`)
        + fact('Prize silver', money(r.booty || 0)) + fact(words('battle.res.net','Net result'), (r.net > 0 ? '+' : '') + money(r.net || 0));
    }
  } else if (s.kind === 'robbery') {
    full=true; title=r.kind==='house'?'The warehouse break-in':'Robbed ashore';
    backdrop=Media.choose('port',s.port,'night',{mode:'fixed',strict:true}) ||
      Media.choose('port',s.port,'banner',{mode:'fixed',strict:true});
    if (Number.isFinite(r.value) && r.value>=0) facts=fact('Recorded loss',money(r.value));
    if (r.kind==='street' && Number.isFinite(r.silver) && r.silver>=0) facts+=fact('Silver taken',money(r.silver));
    const goods=Object.entries(r.goods || {}).filter(([key,qty])=>D.goods[key] && Number.isFinite(qty) && qty>0);
    if(goods.length) cargo=cargoPanel(goods,'Goods taken');
  } else if (s.kind === 'legend') {
    full = true; title = r.chapter || r.title;
  } else if (s.kind === 'customs' || (s.kind === 'reckoning' && s.source === 'customs')) {
    full = true;
    const verdict = s.phase === 'verdict' || s.kind === 'reckoning';
    eyebrow = `${verdict ? 'CUSTOMS VERDICT' : 'PORT AUTHORITY'} · ${portName(s.port).toUpperCase()}`;
    title = r.name || (verdict ? words('customs.verdict','Her verdict') : 'The Port Authority');
    backdrop = Media.choose('port', [s.port], 'banner', { mode: 'fixed' });
    if (s.kind === 'reckoning') {
      const result = r.result || {};
      facts = fact(words('customs.paid_her','Paid to the officer'), money((result.tax || 0) + (result.fine || 0)))
        + (result.paid ? fact(words('customs.she_paid','Paid to the House'), money(result.paid)) : '')
        + fact('Standing', (result.rep > 0 ? '+' : '') + (result.rep || 0))
        + (result.owed ? fact('Added to debt', money(result.owed)) : '');
    } else {
      const cargoLines = (r.lines || []).filter(line => D.goods[line.good]);
      const ships = Array.isArray(p?.ships) ? p.ships.length : Number(p?.ships || 0);
      facts = fact('Landing duty', percent(r.rate))
        + fact('Manifest', `${cargoLines.length} cargo ${cargoLines.length === 1 ? 'line' : 'lines'}`)
        + fact('Fleet at berth', `${ships} ${ships === 1 ? 'ship' : 'ships'}`)
        + fact('Proceeding', r.status === 'declare' ? 'Declaration pending' : 'Entry granted');
      if (cargoLines.length) cargo = cargoPanel(cargoLines.map(line => [line.good,line.qty]), 'Manifest under seal');
    }
  } else if (s.kind === 'jail' || (s.kind === 'reckoning' && s.source === 'jail')) {
    full = true; title = words('jail.arrested','An audience behind bars');
    text = s.text || '';
    if (s.kind === 'reckoning') { const j = r.jail || r.plea || {}; facts = fact('Months remaining', j.left ?? j.months ?? 0); }
    backdrop = Media.choose('port', [s.port], 'jail_cell', { mode: 'fixed' });
    clips = s.clips || [];
  } else if (s.kind === 'milestone') {
    full=true; title=s.phase.startsWith('estate')?'The great house grows':'A new commission';
    backdrop=s.phase.startsWith('estate')?Media.choose('service','estate_'+r.stage,'background',{mode:'fixed',strict:true}):Media.choose('port',[s.port],'banner',{mode:'fixed',strict:true});
  } else if (s.kind === 'promotion') {
    full = true; title = r.title || 'A House ascends'; text = r.text || '';
    clips = (voice.promotion || []).filter(Boolean);
    backdrop = Media.choose('port', [s.port], 'banner', { mode: 'fixed' });
  } else if (s.kind === 'news') { title = 'Word from the waterfront'; }
  else {
    title = ({ buy:'A bargain struck', sell:'The silver changes hands', bank:'Under lock and key', loan:'The price of ambition',
      protect:'A price for safe passage', shares:'A stake in the harbour', estate:'A House takes root', repair:'Fit for the next voyage',
      ship:'A new ship launched', contract_taken:'The Mayor\'s commission', contract_done:'Commission completed',
      seized:'The hold is opened', shipwreck:'The cost of the sea' })[s.type] || 'At the table';
    backdrop = Media.choose('port', [s.port], 'banner', { mode: 'fixed' });
  }
  if (s?.kind === 'departure' && passage?.manifest) {
    const m = passage.manifest;
    facts = fact(`Fleet · ${m.guns} guns · ${m.cannons} cannons`, `${m.ships} ${m.ships === 1 ? 'ship' : 'ships'}`)
      + fact('Hold used', `${m.used} / ${m.capacity}`) + fact('Lowest hull', `${m.hull}%`);
    cargo = cargoPanel(m.cargo, 'Departure manifest');
  }
  if (receipt && D.goods[receipt.good]) {
    facts = fact(receipt.buying ? 'Units bought' : 'Units sold', receipt.quantity.toLocaleString())
      + fact(receipt.buying ? 'Total paid' : 'Sale proceeds', money(receipt.total))
      + (receipt.cashAfter === null ? '' : fact('Silver aboard', money(receipt.cashAfter)));
    cargo = cargoPanel([[receipt.good,receipt.quantity]], receipt.buying ? 'Purchase recorded' : 'Sale recorded', receipt.delta);
  }
  if (s?.kind === 'port-visit') {
    title = 'Port ledger · ' + portName(s.port);
    const rows = portVisitRows(r, true);
    let balances = '';
    for (const [field, label] of [['cash', 'Silver aboard'], ['bank', 'Bank'], ['debt', 'Debt']]) {
      const [before, after] = r[field] || [];
      if (Number.isFinite(after) && (field === 'cash' || before !== after)) {
        balances += fact(label, Number.isFinite(before) && before !== after ? money(before) + ' → ' + money(after) : money(after));
      }
    }
    if (Number.isFinite(r.dues) && r.dues > 0) balances += fact('Harbour dues', money(r.dues));
    facts = rows + balances;
    portLedger = `<h1>${esc('Port Details · ' + portName(s.port))}</h1>` +
      `<div class="hv-port-ledger-rows">${rows}</div>` +
      (balances ? `<div class="hv-port-ledger-balances">${balances}</div>` : '');
    text = '';
    clips = [];
  }
  if (s) s.detailHold = s.kind==='milestone'?s.duration:s.kind==='battle-aftermath'?7500:s.kind==='battle-homeward'?5000:s.kind==='robbery'?7000:0;
  // The figure is whoever is heard: a port's own Mayor or Ship master (clip.v) when she reads the line, and the
  // shared Mayor's own pictures when she does.
  const heard = clips[0];
  const face = (heard && heard.c === who && heard.v) || who;
  const idleKey = 'host:' + S.turn + ':' + Math.floor(Date.now() / 20000);
  let art = chooseArt(face, mood, s?.key || idleKey, heard && face === 'mayor' ? null : s?.port, s);
  if (s && (s.kind === 'customs' || (s.kind === 'reckoning' && s.source === 'customs'))) {
    art = customsPortrait(face, s.port, r, s.key || idleKey) || art;
  }
  const peerArt = s?.peer ? chooseArt(s.peer, 'speaking', s.sequence + ':peer', s.port, s) : null;
  const exchangingFire = s?.kind === 'battle' && s.orders !== 'run' &&
    ['broadside','enemy_hit','we_are_hit','ship_lost'].includes(s.frame?.moment);
  const sceneBackdrop = exchangingFire ? tableArt.battleBackdrops?.duel :
    art?.reckoningPortrait && ['won','broke_off'].includes(r.outcome) ? tableArt.battleBackdrops?.victory : null;
  if (sceneBackdrop) backdrop = {u:'/assets/table/' + sceneBackdrop, battleComposition:true};
  return { who: face, title, eyebrow, text, facts, cargo, passage, receipt, location, mood, clips, backdrop, full, art, peerArt, portLedger, focus:p, state:s?.state || S };
}

function camera(port, from) {
  const world = document.getElementById('hv-world'), p = D.ports[port];
  const chart = document.querySelector('.hv-chart');
  const {clientWidth, clientHeight} = chart;
  if (!clientWidth || !clientHeight) return;
  if (chartViewport?.width !== clientWidth || chartViewport?.height !== clientHeight) {
    const frame = TableMotion.viewport(clientWidth,clientHeight);
    chartViewport = {width:clientWidth, height:clientHeight, viewWidth:clientWidth * 1000 / frame.width,
      viewHeight:clientHeight * 600 / frame.height};
    for (const [key,value] of Object.entries(frame)) world.style[key] = value + 'px';
  }
  const shot = TableMotion.shot(scene?.kind, currentCourse, p);
  const progress = scene?.kind === 'voyage' ? voyageProgress() : 0;
  let {zoom,cx,cy} = TableMotion.camera(shot,currentCourse,progress,reduced());
  if (currentCourse && (scene?.encounterRoute || scene?.kind === 'voyage')) {
    ({zoom,cx,cy} = TableMotion.frame(currentCourse, scene.kind === 'voyage' ? chartViewport : undefined));
  }
  const activity=TableDetails.activity(scene), destination=D.ports[activity?.dest];
  if (activity?.kind==='commission' && p && destination) ({zoom,cx,cy}=TableMotion.frame(TableMotion.course([p,destination])));
  app.dataset.shot = shot.level;
  const {x, y, zoom: fittedZoom} = TableMotion.chartTransform(chartViewport.viewWidth, chartViewport.viewHeight, zoom, cx, cy);
  app.classList.toggle('focus-right', TableMotion.focusRight(shot,currentCourse,reduced()));
  world.style.transform = `translate(${x / 10}%,${y / 6}%) scale(${fittedZoom})`;
  const ports = Object.entries(D.ports);
  document.querySelectorAll('#hv-chart-base .port').forEach((group, i) => {
    const entry = ports[i];
    if (!entry) return;
    const [key, anchor] = entry;
    group.classList.toggle('shot-port', Boolean(scene && [scene.port, scene.from, scene.dest, scene.encounterRoute?.from, scene.encounterRoute?.to].includes(key)));
    group.classList.toggle('destination-port', ['voyage','pirate-approach'].includes(scene?.kind) && key === (scene.encounterRoute?.to || scene.port));
    group.querySelectorAll('.label-bg,.label-leader,.port-name,.port-status,.ring,.dot').forEach(el => {
      el.style.transformOrigin = anchor.x + 'px ' + anchor.y + 'px';
      el.style.transform = 'scale(' + (1 / fittedZoom) + ')';
    });
  });
}

function fightMarker(point) {
  return `<g class="hv-battle-pin" transform="translate(${point.x} ${point.y})" role="img" aria-label="Battle contact"><circle r="12"/><path d="M-6-6L6 6M6-6L-6 6M2 6L6 2M-6 2L-2 6"/></g>`;
}

function encounterOrders() {
  const r = scene.report;
  if (r.outcome === 'away') return 'run';
  if (['paid','spared'].includes(r.outcome) || r.stage === 'parley') return null;
  return r.beat?.frames?.some(f=>['broadside','enemy_hit','we_are_hit','ship_lost'].includes(f.moment)) ? 'fight' : scene.orders;
}

const SHIP_PROFILES = {
  junk:[.72,.70], lorcha:[.86,.84], barque:[1,1], clipper:[1.12,.88],
  indiaman:[1.18,1.12], gunboat:[.95,.60], countryship:[1.26,1.04], flagship:[1.32,1.26]
};

function profileShip(art, title = '', hurt = false, size = [1,1], flag = false) {
  const [width, height] = size;
  const pennant = flag ? '<path class="profile-flagship-pennant" d="M0-16V-36H18L11-31L18-26H0"/>' +
    '<path class="profile-flagship-pennant" d="M0 5L5 10L0 15L-5 10Z"/>' : '';
  return `<g class="profile-vessel${hurt?' hurt':''}${flag?' flagship':''}">${title ? `<title>${esc(title)}</title>` : ''}` +
    `<path class="profile-wake" d="M-14-3Q-23-5-31-1M-14 2Q-23 5-34 3M-18 0L-28 1"/>` +
    `<g class="profile-facing"><g transform="scale(${width} ${height})">${art ? `<image href="${esc(art)}" x="-28" y="-36" width="56" height="39"/>` : '<path class="profile-outline" d="M-22-4L22-4 12 2H-13ZM-5-30V-6H14Z"/>'}${pennant}</g></g></g>`;
}

function merchantProfiles(ships, minimum) {
  return TableMotion.fleetRepresentatives(ships, D.ships, minimum).map(ship => {
    const spec = D.ships[ship.type];
    const flagship = TableMotion.isFlagship(ship, D.ships);
    const title = [ship.name, spec?.name, flagship && spec?.name !== 'Flagship' ? 'Flagship' : ''].filter(Boolean).join(' · ');
    const roleProfile = spec?.role === 'escort' ? 'gunboat' : spec?.role === 'cargo' ? 'countryship' : 'barque';
    const size = flagship ? SHIP_PROFILES.flagship :
      SHIP_PROFILES[Object.hasOwn(SHIP_PROFILES, ship.type) ? ship.type : roleProfile];
    return profileShip(tableArt.fleetProfiles?.merchant, title,
      Number.isFinite(ship.hull) && ship.hull < spec?.hull * .5, size, flagship);
  }).join('');
}

function moveProfileFleet(group, course, distance) {
  if (!group) return;
  const ships=[...group.children];
  const positions=TableMotion.singleFile(course,distance,ships.length);
  ships.forEach((ship,i)=>{
    const p=positions[i];
    ship.style.display=p ? '' : 'none';
    if (!p) return;
    ship.setAttribute('transform',`translate(${p.x} ${p.y})`);
    const horizontal=Math.sin(p.angle*Math.PI/180);
    if (Math.abs(horizontal)>.08) ship.dataset.facing=horizontal>=0?'right':'left';
    ship.querySelector('.profile-facing').setAttribute('transform',ship.dataset.facing==='left'?'scale(-1 1)':'');
    ship.querySelector('.profile-wake').setAttribute('transform',`rotate(${p.angle-90})`);
  });
}

function route() {
  if (scene?.encounterRoute && (scene.kind === 'pirate-approach' || scene.kind === 'battle' || scene.kind === 'reckoning')) {
    const {from,to} = scene.encounterRoute;
    if (courseScene !== scene || courseData !== D) {
      courseScene=scene; courseData=D;
      currentCourse=TableMotion.plan(seaRoutes,D.ports,from,to);
      pirateLane=null;
      if (scene.kind==='pirate-approach' && currentCourse) {
        const land=Chart.land.map(poly=>poly.map(([lon,lat])=>{
          const [x,y]=Chart.px(lon,lat).map(Number);
          return {x,y};
        }));
        pirateLane=TableMotion.intercept(currentCourse,land);
      }
    }
    if (!currentCourse) return update('hv-route','');
    const point = TableMotion.sample(currentCourse,.5);
    const marker=scene.kind!=='pirate-approach' && encounterOrders()==='fight' ? fightMarker(point) : '';
    return update('hv-route', `<path class="course" d="${currentCourse.path}"/>${marker}`);
  }
  if (!['voyage','landfall'].includes(scene?.kind)) { currentCourse = null; courseScene = null; return update('hv-route', ''); }
  const a = D.ports[scene.from], b = D.ports[scene.port];
  if (courseScene !== scene || courseData !== D) {
    courseScene = scene; courseData = D;
    currentCourse = TableMotion.plan(seaRoutes, D.ports, scene.from, scene.port);
    if (currentCourse) scene.travelDuration = scene.duration;
    if (!currentCourse && scene.kind === 'voyage') console.warn('Table has no sea route configured', scene.from, scene.port);
  }
  if (!a || !b || !currentCourse) return update('hv-route', '');
  const path = currentCourse.path;
  const underSail = scene.kind === 'voyage';
  const arrows = underSail ? [.18,.36,.54,.72,.88].map(progress => {
    const {x,y,angle} = TableMotion.sample(currentCourse, progress);
    return `<path d="M-9-5L6 0L-9 5L-5 0Z" transform="translate(${x} ${y}) rotate(${angle-90})"/>`;
  }).join('') : '';
  const ships=Array.isArray(scene.fleetSnapshot) ? scene.fleetSnapshot : [];
  const passage=TableDetails.passage(scene);
  const protection=passage?.protect;
  const pennant = protection > 0 ? `<g class="protection-pennant" role="img" aria-label="Li Yue's protection, ${protection} months recorded at departure"><title>Li Yue's protection · ${protection} months recorded at departure</title><path class="protection-mast" d="M18 -12V-48"/><path class="protection-cloth" d="M18 -48H51L42 -40L51 -32H18Z"/><path class="protection-seal" d="M25 -44L29 -40L25 -36L21 -40Z"/></g>` : '';
  const fleet = ships.length ? merchantProfiles(ships, underSail ? 4 : undefined) : profileShip(tableArt.fleetProfiles?.merchant);
  const swells=passage?.sea>=2 ? '<g class="sea-swells"><path d="M-65 -18Q-48 -30 -31 -18M31 -18Q48 -30 65 -18M-75 12Q-58 0 -41 12M41 12Q58 0 75 12M-60 42Q-43 30 -26 42M26 42Q43 30 60 42"/></g>' : '';
  update('hv-route', `<path class="course" d="${path}"/><path class="course-travelled" pathLength="1" d="${path}"/><g class="course-arrows" aria-hidden="true">${arrows}</g><g class="route-destination" transform="translate(${b.x} ${b.y})"><circle r="13"/><circle r="5"/></g><g class="profile-lead">${swells}${pennant}</g><g class="traveller profile-fleet">${fleet}</g>`);
  animateRoute();
}

function voyageProgress() {
  return director.voyageEndpoint(scene) * TableMotion.progress(sceneElapsed(), Math.max(1, (scene.travelDuration || scene.duration) - 400), reduced());
}

function animateRoute() {
  if (!['voyage','landfall'].includes(scene?.kind) || director.paused) return;
  const ship = document.querySelector('#hv-route .traveller');
  if (!currentCourse || !ship) return;
  const progress = scene.kind === 'landfall' ? 1 : voyageProgress();
  const point = TableMotion.sample(currentCourse, progress);
  moveProfileFleet(ship,currentCourse,currentCourse.length*progress);
  document.querySelector('#hv-route .profile-lead').setAttribute('transform',`translate(${point.x} ${point.y})`);
  document.querySelector('#hv-route .course-travelled').style.strokeDashoffset = 1 - progress;
}

function motionFrame(frameTime) {
  if (!closed) {
    animatePortLanding(frameTime);
    if (!director.paused && !director.hidden) {
      if (harbourPlan) animateHarbour();
      else {
        animateRoute();
        animatePort();
        animateWeather();
        animatePirates();
        animateAftermath();
        if (D && scene?.kind === 'voyage') camera(scene.port,scene.from);
        positionFleetLabels();
      }
    }
    requestAnimationFrame(motionFrame);
  }
}

function aftermathScene() {
  if (!['battle-aftermath','battle-homeward','storm-aftermath'].includes(scene?.kind)) return;
  const result=TableDetails.aftermath(scene.report), p=D.ports[scene.port];
  if (!result || !p) return;
  const ships=scene.kind==='storm-aftermath'?result.ships:result.ships.filter(s=>!s.lost);
  const slots=TableMotion.formation(ships);
  const survivorSlots = TableMotion.formation(ships.filter(s => !s.lost));
  let survivor = 0;
  const x=Math.max(150,Math.min(800,p.x)), y=Math.max(130,Math.min(450,p.y-80));
  const vessels=ships.map((s,i)=>{
    const art=shipArt(s.type), point={x:slots[i].x*1.25,y:slots[i].y*1.65};
    return `<g class="aftermath-vessel${s.lost?' lost':''}${s.after<s.before?' damaged':''}" data-before="${s.before}" data-after="${s.after}" data-lost="${s.lost}" transform="translate(${point.x} ${point.y})"><title>${esc(s.name)}: ${s.lost?'Lost':Math.round(s.after*100)+'% hull'}</title><g class="aftermath-art">${art?`<image href="${art}" x="-23" y="-29" width="46" height="46"/>`:`<path class="our-silhouette" d="${HULL}"/>`}</g>${s.lost?'<path class="loss-mark" d="M-7 -10L7 4M7 -10L-7 4"/>':''}<path class="hull-track" d="M-18 20H18"/><path class="hull-remaining" d="M-18 20H18" pathLength="1"/><text class="aftermath-label" y="32">${s.lost?'Lost':Math.round(s.after*100)+'% hull'}</text></g>`;
  }).join('');
  update('hv-encounter',`<g transform="translate(${x} ${y})"><g class="aftermath-fleet" data-dx="${p.x-x}" data-dy="${p.y-y}">${vessels}</g></g>`);
  document.querySelectorAll('.aftermath-vessel').forEach((v, i) => {
    const point = slots[i], target = ships[i].lost ? point : survivorSlots[survivor++];
    v.dataset.x = point.x * 1.25;
    v.dataset.y = point.y * 1.65;
    v.dataset.targetX = target.x * 1.25;
    v.dataset.targetY = target.y * 1.65;
  });
  animateAftermath();
}

function animateAftermath() {
  if(!['battle-aftermath','battle-homeward','storm-aftermath'].includes(scene?.kind)) return;
  const elapsed=sceneElapsed(), progress=TableMotion.progress(elapsed,Math.min(4000, scene.duration - 400),reduced());
  const fleet=document.querySelector('.aftermath-fleet');
  if (!fleet) return;
  if(scene.kind==='battle-homeward') fleet.setAttribute('transform',`translate(${Number(fleet.dataset.dx)*progress} ${Number(fleet.dataset.dy)*progress}) scale(${1-progress*.35})`);
  fleet.querySelectorAll('.aftermath-vessel').forEach(v=>{
    const lost=v.dataset.lost==='true', before=Number(v.dataset.before),after=Number(v.dataset.after);
    const hull=scene.kind==='battle-homeward'?after:before+(after-before)*progress;
    const closing = TableMotion.progress((progress - .6) * 100, 40, reduced());
    const x = Number(v.dataset.x) + (Number(v.dataset.targetX) - Number(v.dataset.x)) * closing;
    const y = Number(v.dataset.y) + (Number(v.dataset.targetY) - Number(v.dataset.y)) * closing;
    v.setAttribute('transform', `translate(${x} ${y})`);
    v.style.opacity = lost ? 1 - closing : 1;
    v.querySelector('.hull-remaining').style.strokeDashoffset=1-hull;
    if(lost) {
      v.querySelector('.aftermath-art').style.opacity=1-progress;
      v.querySelector('.aftermath-art').setAttribute('transform',`translate(0 ${progress*18}) rotate(${progress*25})`);
      v.querySelector('.loss-mark').style.opacity=progress;
    }
  });
}

function pirateScene() {
  if (scene?.kind !== 'pirate-approach' || !currentCourse) return update('hv-encounter','');
  const encounter=TableDetails.pirates(scene);
  if (!encounter) return update('hv-encounter','');
  const art=tableArt.fleetProfiles;
  const ships=Array.isArray(scene.focus?.ships)?scene.focus.ships:[];
  const ours=merchantProfiles(ships);
  const count=Math.min(3,encounter.count ?? 1);
  const pirates=pirateLane ? profileShip(art?.pirate).repeat(count) : '';
  const approach=pirates ? `<path class="pirate-course" d="${pirateLane.path}"/>` : '';
  const contact=pirates && encounterOrders()==='fight' ? fightMarker(TableMotion.sample(currentCourse,.5)) : '';
  update('hv-encounter',`<g class="encounter-ours profile-fleet">${ours}</g><g class="pirate-reveal" opacity="0">${approach}<g class="encounter-pirates profile-fleet">${pirates}</g></g>${contact}`);
  animatePirates();
}

function fleetLabels(travelChart, passage) {
  const pane = document.getElementById('hv-fleet-labels');
  pane.hidden = !travelChart;
  if (!travelChart) {
    pane.parentElement?.classList.remove('has-destination-callout');
    return;
  }
  const encounter = scene.kind === 'pirate-approach' ? TableDetails.pirates(scene) : null;
  const count = scene.kind === 'pirate-approach' ? scene.focus?.ships?.length :
    passage?.manifest?.ships ?? scene.fleetSnapshot?.length;
  const house = scene.focus?.firm || 'Our fleet';
  const ships = count > 0 ? `${count} ${count === 1 ? 'ship' : 'ships'}` : '';
  const recordedFleet = scene.kind === 'pirate-approach' ? scene.report?.ships : null;
  const weapons = Array.isArray(recordedFleet) && recordedFleet.length && recordedFleet.every(s =>
    Number.isFinite(s?.guns0) && s.guns0 >= 0 && Number.isFinite(s?.cannons0) && s.cannons0 >= 0) ?
    recordedFleet.reduce((sum,s)=>sum+s.guns0+s.cannons0,0) :
    scene.kind === 'voyage' && passage?.manifest ? passage.manifest.guns+passage.manifest.cannons : null;
  const fleetText = [ships, Number.isFinite(weapons) ? `${weapons} ${weapons === 1 ? 'weapon' : 'weapons'}` : ''].filter(Boolean).join(' · ');
  const pirates = encounter ? encounter.count === null ? 'Count unconfirmed' : `${encounter.count} ${encounter.count === 1 ? 'ship' : 'ships'}` : '';
  const destination = scene.encounterRoute?.to || scene.port;
  update('hv-fleet-labels',`<svg class="hv-fleet-leaders" aria-hidden="true"><line hidden/><line hidden/><line class="destination-leader" hidden/></svg>` +
    `<div class="hv-fleet-label"><strong>${esc(house)}</strong>${fleetText ? `<span>${fleetText}</span>` : ''}</div>` +
    (encounter ? `<div class="hv-fleet-label hv-pirate-label"><strong>Pirate fleet</strong><span>${pirates}</span></div>` : '') +
    (destination ? `<div class="hv-destination-label"><strong>${esc(portName(destination))}</strong></div>` : ''));
}

function animatePirates() {
  if (scene?.kind!=='pirate-approach' || !currentCourse) return;
  const layer=document.getElementById('hv-encounter');
  const ours=layer.querySelector('.encounter-ours'), pirates=layer.querySelector('.encounter-pirates');
  if (!pirateLane || !pirates?.children.length) {
    moveProfileFleet(ours,currentCourse,currentCourse.length*.5);
    return;
  }
  const pose=TableMotion.encounter(currentCourse,pirateLane,encounterOrders(),pirates.children.length,sceneElapsed(),scene.duration,reduced());
  moveProfileFleet(ours,currentCourse,pose.ours);
  moveProfileFleet(pirates,pirateLane,pose.pirates);
  layer.querySelector('.pirate-reveal').setAttribute('opacity',pose.opacity);
  const marker=layer.querySelector('.hv-battle-pin');
  if (marker) marker.style.display=pose.contact?'inline':'none';
}

const fleetTagPositions = new WeakMap();
let lastFleetTagFrame = 0;
function positionFleetLabels(force = false) {
  const pane = document.getElementById('hv-fleet-labels');
  if (pane.hidden) return;
  const now = performance.now();
  if (!force && now-lastFleetTagFrame<32) return;
  const blend = 1-Math.exp(-(now-lastFleetTagFrame)/210);
  lastFleetTagFrame = now;
  const view = pane.getBoundingClientRect();
  if (!view.width || !view.height) return;
  const chart = {width:pane.clientWidth,height:pane.clientHeight};
  const sx=chart.width/view.width, sy=chart.height/view.height;
  const local = node => {
    const r=node.getBoundingClientRect();
    return {left:(r.left-view.left)*sx,right:(r.right-view.left)*sx,top:(r.top-view.top)*sy,bottom:(r.bottom-view.top)*sy};
  };
  const chartElement = pane.parentElement;
  const reveal=chartElement.querySelector('.pirate-reveal');
  const targets = [chartElement.querySelector('.encounter-ours, #hv-route .traveller'),
    Number(reveal?.getAttribute('opacity')) >= .45 ? reveal.querySelector('.encounter-pirates') : null];
  const fleets = targets.map(node=>{
    if (!node) return null;
    const r=local(node);
    const box={left:Math.max(0,r.left),right:Math.min(chart.width,r.right),top:Math.max(0,r.top),bottom:Math.min(chart.height,r.bottom)};
    return box.right>box.left && box.bottom>box.top ? box : null;
  });
  const obstacles = [...chartElement.querySelectorAll('#hv-chart-base .port.shot-port:not(.destination-port) .label-bg, .route-destination, .hv-battle-pin')]
    .map(local).filter(r=>r.right>r.left && r.bottom>r.top);
  const leaders = [];
  const placeLabel = (tag, line, place) => {
    tag.style.visibility = place ? 'visible' : 'hidden';
    if (!place) { line.setAttribute('hidden',''); return; }
    const {box,a,b} = place;
    fleetTagPositions.set(tag,box);
    tag.style.transform = `translate(${box.left}px,${box.top}px)`;
    for (const [key,value] of Object.entries({x1:a.x,y1:a.y,x2:b.x,y2:b.y})) line.setAttribute(key,value);
    line.removeAttribute('hidden');
    obstacles.push(box);
    leaders.push(place);
  };
  const destination = chartElement.querySelector('.port.destination-port');
  const destinationTag = pane.querySelector('.hv-destination-label');
  if (destination && destinationTag) {
    const anchor = local(destination.querySelector('.dot'));
    const place = TableMotion.fleetTag(anchor,{width:destinationTag.offsetWidth,height:destinationTag.offsetHeight},chart,
      obstacles.concat(fleets.filter(Boolean)),leaders,fleetTagPositions.get(destinationTag),1,true);
    chartElement.classList.toggle('has-destination-callout',Boolean(place));
    if (!place) obstacles.push(local(destination.querySelector('.label-bg')));
    placeLabel(destinationTag,pane.querySelector('.destination-leader'),place);
  }
  const weather = chartElement.querySelector('.chart-weather');
  if (weather) {
    const box = local(weather);
    const obstructing = [...obstacles, ...fleets.filter(Boolean)].some(r =>
      r.left < box.right && r.right > box.left && r.top < box.bottom && r.bottom > box.top);
    weather.classList.toggle('is-obstructing', obstructing);
    if (!obstructing) obstacles.push(local(weather.querySelector('.chart-weather-label')));
  }
  pane.querySelector('svg').setAttribute('viewBox',`0 0 ${chart.width} ${chart.height}`);
  const lines = pane.querySelectorAll('line');
  pane.querySelectorAll('.hv-fleet-label').forEach((tag,i)=>{
    const fleet=fleets[i];
    const place=fleet && TableMotion.fleetTag(fleet,{width:tag.offsetWidth,height:tag.offsetHeight},chart,
        obstacles.concat(fleets.filter((r,j)=>j!==i && r)),leaders,force || reduced() ? null : fleetTagPositions.get(tag),blend);
    placeLabel(tag,lines[i],place);
  });
}

function milestoneCard() {
  const pane=document.getElementById('hv-milestone');
  pane.hidden=scene?.kind!=='milestone';
  if(pane.hidden) return;
  const r=scene.report || {}, estate=scene.phase.startsWith('estate'), record=r.record || {};
  const rank=D.ranks?.find(v=>v.id===r.rank_id || v.title===r.title);
  const seal=!estate && rank?Ranks.seal(rank.id,'milestone-seal'):'';
  const summary=scene.phase==='commission' || scene.phase==='estate-summary';
  const facts=estate ? (summary ? (Number.isFinite(r.cost)?fact('Construction',money(r.cost)):'')+(Number.isFinite(r.rep)?fact('Standing gained','+'+r.rep):'') : '')
    : summary ? (record.previous?.title?fact('Previous commission',record.previous.title):'')+(Number.isFinite(record.worth)?fact('Recorded net worth',money(record.worth)):'')+(Number.isFinite(record.ships)?fact('Fleet',record.ships+' ships'):'') : '';
  const person=record.name || scene.focus?.name || '', firm=record.firm || scene.focus?.firm || '';
  update('hv-milestone',`<div class="milestone-paper"><small>${estate?'ESTATE UPGRADE':scene.phase==='commission'?'LETTER OF COMMISSION':'A HOUSE ASCENDS'}</small>${seal}<h2>${esc(r.title || '')}</h2><p>${esc(firm)}</p>${person?`<p>Captain ${esc(person)}</p>`:''}<p>${esc(portName(scene.port))}</p>${facts?`<div class="facts">${facts}</div>`:''}<div class="milestone-rule"></div><span>${esc(scene.date || record.date || scene.state?.date || '')}</span></div>`);
}

function animateWeather() {
  if (director.paused || !scene) return;
  const elapsed=sceneElapsed(), still=reduced();
  document.querySelectorAll('#hv-sky .weather-front').forEach((front,i)=>{
    const level=Number(front.dataset.level), t=still?0:elapsed/4500+i;
    front.setAttribute('transform',`translate(${level>=2?Math.sin(t)*18:0} ${level>=2?Math.cos(t*.7)*5:0})`);
  });
  const swells=document.querySelector('#hv-route .sea-swells');
  if (swells) {
    const wave=still?0:Math.sin(elapsed/850);
    swells.setAttribute('transform',`scale(${1+wave*.12})`);
    swells.style.opacity=String(.4+wave*.12);
  }
}

function portActivity() {
  if (harbourPlan) return update('hv-port-activity','');
  const activity=TableDetails.activity(scene), p=D.ports[scene?.port];
  if (!activity || !p) return update('hv-port-activity','');
  const x=Math.max(115,Math.min(885,p.x)), y=Math.max(85,Math.min(480,p.y+75));
  const label=({silver:'BANK',repair:'SHIPYARD',launch:'SHIPYARD',inspection:'CUSTOMS',commission:'MAYOR'})[activity.kind] || 'MARKET';
  const art=shipArt(activity.ship || scene.focus?.ships?.[0]?.type);
  const boat=`<g class="port-launch">${art ? `<image href="${art}" x="50" y="-40" width="65" height="65"/>` : '<path class="port-boat" d="M80 -35l15 45H65Z"/>'}</g>`;
  const actors=Array.from({length:4},(_,i)=>`<g class="port-actor" data-index="${i}">${activity.kind==='repair' ? '<path class="port-spark" d="M-6 0H6M0 -6V6M-4 -4L4 4M4 -4L-4 4"/>' : activity.kind==='silver' ? '<ellipse class="port-silver" rx="7" ry="4"/>' : '<rect class="port-crate" x="-7" y="-7" width="14" height="14"/><path class="port-crate-band" d="M-7 -7L7 7M7 -7L-7 7"/>'}</g>${activity.kind==='cargo' && activity.receipt.total>0 ? `<g class="port-actor" data-index="${i}" data-payment="yes"><ellipse class="port-silver" rx="6" ry="3"/></g>` : ''}`).join('');
  const special=['launch','inspection','commission'].includes(activity.kind);
  const inspector=activity.kind==='inspection' ? '<g class="inspection-boat"><path class="port-boat" d="M-12 0Q0 14 12 0L6 -5H-6Z"/><circle class="inspection-lantern" cy="-9" r="4"/></g>' : '';
  const destination=D.ports[activity.dest];
  const commission=activity.kind==='commission' && destination ? `<path class="commission-route" pathLength="1" d="M${p.x} ${p.y}Q${(p.x+destination.x)/2} ${Math.max(15,Math.min(p.y,destination.y)-60)} ${destination.x} ${destination.y}"/><circle class="commission-target" cx="${destination.x}" cy="${destination.y}" r="14"/>` : '';
  update('hv-port-activity',`${commission}<g class="port-stage" transform="translate(${x} ${y})"><path class="port-tether" d="M0 -40L${p.x-x} ${p.y-y}"/><rect class="port-plaque" x="-112" y="-44" width="224" height="119" rx="7"/><path class="port-dock" d="M-76 10H84M-65 10V26M-25 10V26M15 10V26M55 10V26"/><path class="port-market" d="M-100 -10v-25l22 -15 22 15v25ZM-82 -10v-18h10v18"/><text x="-78" y="43">${label}</text>${boat}${special?'':actors}${inspector}<text class="port-action-label" x="0" y="65">${esc(activity.label)}</text></g>`);
  animatePort();
}

function animatePort() {
  if (director.paused) return;
  const activity=TableDetails.activity(scene);
  if (!activity) return;
  const elapsed=sceneElapsed();
  const stage=document.getElementById('hv-port-activity');
  const progress=TableDetails.activityProgress(elapsed,0,reduced());
  if (activity.kind==='launch') stage.querySelector('.port-launch')?.setAttribute('transform',`translate(${-150*(1-progress)} ${20*(1-progress)})`);
  if (activity.kind==='inspection') stage.querySelector('.inspection-boat')?.setAttribute('transform',`translate(${-65+120*progress} ${23-Math.sin(progress*Math.PI)*7})`);
  const route=stage.querySelector('.commission-route');
  if (route) route.style.strokeDashoffset=1-progress;
  document.querySelectorAll('#hv-port-activity .port-actor').forEach(actor=>{
    const index=Number(actor.dataset.index), t=TableDetails.activityProgress(elapsed,index,reduced());
    if (activity.kind==='repair') {
      actor.setAttribute('transform',`translate(${65+index*10} ${-5-index%2*15})`);
      actor.style.opacity=reduced()?'0':t>0&&t<1 ? String(.4+.6*Math.abs(Math.sin(elapsed/150+index))) : '0';
    } else {
      const payment=actor.dataset.payment==='yes';
      const toShip=payment?!activity.toShip:activity.toShip;
      const position=toShip?t:1-t;
      actor.setAttribute('transform',`translate(${-75+position*155} ${(payment?21:-5)-Math.sin(t*Math.PI)*9})`);
      actor.style.opacity=t>=1?'0':String(Math.min(1,t*8));
    }
  });
}

function renderHarbour(view) {
  const stage = document.getElementById('hv-port-theatre');
  const wasHarbour = Boolean(harbourPlan);
  const plan = TableHarbour.plan(scene, harbourLayouts, TableDetails.activity(scene));
  harbourPlan = null;
  if (plan) {
    const art = Media.items('port', scene.port, 'banner').find(item => item.id === plan.layout.mediaId && item.t === 'image');
    if (art && !unavailableHarbourArt.has(art.u)) {
      harbourPlan = plan;
      view.backdrop = art;
      const changed = update('hv-port-theatre', TableHarbour.markup(plan, art, esc, portName(scene.port)));
      const painting = changed?.querySelector('image');
      if (painting) painting.addEventListener('error', () => {
        unavailableHarbourArt.add(art.u);
        console.warn('Harbour painting failed to load', scene?.port, art.u);
        render(true);
      }, {once:true});
    } else if (!art && harbourWarning !== plan.layout.mediaId) {
      harbourWarning = plan.layout.mediaId;
      console.warn('Configured harbour painting is unavailable in the Media Library', scene.port, plan.layout.mediaId);
    }
  }
  stage.hidden = !harbourPlan;
  if (unavailableHarbourArt.has(view.backdrop?.u)) view.backdrop = null;
  app.classList.toggle('is-harbour', Boolean(harbourPlan));
  if (harbourPlan) app.classList.remove('focus-right');
  if (wasHarbour !== Boolean(harbourPlan)) {
    chartViewport = null;
    if (!harbourPlan) requestAnimationFrame(() => Chart.fit(document.getElementById('hv-chart-base')));
  }
  if (harbourPlan) TableHarbour.fit(stage, harbourPlan);
  animateHarbour();
}

function animateHarbour() {
  if (!harbourPlan || !scene) return;
  TableHarbour.animate(document.getElementById('hv-port-theatre'), harbourPlan, sceneElapsed(), reduced());
}

const figureStates = new Map();
function setFigure(id, art, who, immediate = false) {
  const pane = document.getElementById(id), person = whoOf(who);
  const url = art?.u || person.portrait || '', name = person.name || who;
  const last = figureStates.get(id);
  const family = Media.family();
  if (last?.url === url && last.family === family) return;
  if (immediate || (family && last?.family === false)) pane.replaceChildren();
  const state = { url, family }; figureStates.set(id, state);
  if (!url) {
    pane.innerHTML = who ? `<div class="missing"><b>${esc(name)}</b><p>Portrait is being prepared.</p></div>` : '';
    return;
  }
  const image = new Image();
  image.className = 'figure'; image.alt = name; image.decoding = 'async';
  image.onload = () => {
    if (figureStates.get(id) !== state) return;
    pane.querySelector('.missing')?.remove();
    const old = [...pane.querySelectorAll('.figure')];
    old.forEach(el => { el.alt = ''; el.setAttribute('aria-hidden', 'true'); });
    pane.appendChild(image);
    if (!immediate && !reduced()) {
      image.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 1100, easing: 'ease-out' });
      old.forEach(el => el.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 1100, fill: 'forwards' }));
    }
    setTimeout(() => old.forEach(el => el.remove()), reduced() ? 0 : 1150);
  };
  image.onerror = () => {
    if (figureStates.get(id) !== state) return;
    console.warn('Table portrait could not load', url);
    pane.innerHTML = `<div class="missing"><b>${esc(name)}</b><p>Her portrait could not be loaded.</p></div>`;
  };
  image.src = url;
}

function landingVisit(port) {
  if (scene?.kind === 'port-visit') return scene.report;
  const visit = TV.current_visit;
  if (visit?.port !== port) return null;
  if (!scene || (scene.kind === 'arrival' && scene.sequence === 'arrival:' + visit.start)) return visit;
  if (scene.kind === 'trade' && Number.isSafeInteger(scene.n) &&
      scene.n > (visit.start ?? 0) && scene.n < (visit.end ?? Infinity)) return visit;
  return null;
}

function renderPortLanding(view) {
  const pane = document.getElementById('hv-port-landing');
  const port = TablePortLanding.port(scene, view.state.phase, view.focus, explicitChart);
  const layout = D.ports[port] && TablePortLanding.layout(port, harbourLayouts.ports[port]);
  const art = layout && (layout.painting ? {u:layout.painting} :
    Media.items('port', port, 'banner').find(item => item.id === layout.mediaId && item.t === 'image'));
  const active = Boolean(art?.u && !unavailableHarbourArt.has(art.u));
  pane.hidden = !active;
  app.classList.toggle('port-landing-stage', active);
  if (!active) {
    portLanding = null;
    return false;
  }

  const visit = landingVisit(port);
  const entries = TablePortLanding.entries(visit, scene);
  const scope = [TV.game_id, port, view.focus?.id, visit?.start, scene?.key].join(':');
  if (portLanding?.scope !== scope) portLanding = {scope, art:art.u, elapsed:0};
  const latest = entries.at(-1);
  if (portLanding.latest !== latest?.n) {
    portLanding.latest = latest?.n;
    portLanding.pick = null;
  }
  const selected = entries.find(entry => String(entry.n) === portLanding.pick) || latest;
  const family = Media.family();
  const describe = entry => TablePortLanding.describe(entry, D, money, family,
    price => CUR + price.toLocaleString('en-US', {maximumFractionDigits:2}));
  const detail = describe(selected);
  const key = String(selected?.n ?? '');
  if (portLanding.key !== key) {
    portLanding.key = key;
    portLanding.elapsed = 0;
  }
  const focus = view.focus;
  const state = {...view.state, players:(view.state.players || []).map(player => player.id === focus?.id ?
    {...player, port:focus.port, ships:focus.ships ?? player.ships} : player)};
  const intelligence = portDetails(port, focus, visit, true, state);
  const activity = detail?.activity && {...detail.activity, label:detail.title};
  const plan = TablePortLanding.plan(layout, scene, activity, view.focus, tableArt.fleetProfiles?.merchant, view.focus?.firm);
  portLanding.plan = plan;
  if (!selected && scene?.kind === 'port-visit') {
    plan.actions = TableHarbour.plan(scene, {ports:{[port]:layout}})?.actions || [];
  }
  const water = document.getElementById('hv-port-water');
  const changed = update('hv-port-water', TableHarbour.markup(plan, art, esc, portName(port)));
  changed?.querySelector('.harbour-painting')?.addEventListener('error', () => {
    unavailableHarbourArt.add(art.u);
    console.warn('Harbour painting failed to load', port, art.u);
    if (portLanding?.art === art.u) render(true);
  }, {once:true});
  TableHarbour.fit(water, plan);
  TableHarbour.animate(water, plan, portLanding.elapsed, reduced());

  const services = new Set(intelligence.services);
  const markers = [['exchange','Exchange'],['bank','Bank'],['customs','Customs'],
    ['warehouse','Warehouse'],['shipyard','Shipyard']];
  const latestByPlace = new Map(entries.map(entry => [describe(entry).place, entry.n]));
  update('hv-port-markers', markers.filter(([id, label]) => ['exchange','customs'].includes(id) || services.has(label))
    .map(([id, label]) => {
      const [x, y] = layout.anchors[id];
      const selectedMarker = activity?.from === id || activity?.to === id;
      const entry = latestByPlace.get(id === 'customs' ? 'Port Authority' : label);
      const tag = entry == null ? 'span' : 'button';
      return `<${tag} class="pl-pin${selectedMarker ? ' active' : ''}" style="left:${x / layout.width * 100}%;top:${y / layout.height * 100}%"
        ${entry == null ? '' : `type="button" data-entry="${esc(entry)}"`}>${label}</${tag}>`;
    }).join(''));
  update('hv-port-heading', esc(portName(port)));
  update('hv-port-weather', esc((port === 'hongkong' ? 'Victoria Harbour · ' : '') + intelligence.weather));
  update('hv-port-host-name', esc(whoOf('gamemaster').name || 'Madame Anahit Sarkissian'));
  update('hv-port-intelligence', intelligence.cards);

  const activeTrade = scene?.kind === 'trade' && (selected?.n === scene.n || selected?.n === scene.key);
  const role = detail?.who === 'officer' ? 'officer_' + port : detail?.who;
  const liveGuest = activeTrade && view.who !== 'gamemaster';
  const baseGuest = role || 'mayor';
  const localRole = ({mayor:'mayor', shipwright:'shipmaster'})[baseGuest];
  const localGuest = localRole && localRole + '_' + port;
  const namedLocal = localGuest && whoOf(localGuest).name &&
    Media.items('port', port, localRole).some(item => item.t === 'image');
  const announcingArrival = scene?.kind === 'arrival' && !selected;
  const useSceneGuest = liveGuest || announcingArrival && view.who !== 'mayor';
  const guest = useSceneGuest ? view.who : namedLocal ? localGuest : baseGuest;
  const guestArt = (liveGuest || announcingArrival && guest === view.who ? view.art : null) ||
    (baseGuest.startsWith('officer_') ? customsPortrait(guest, port, {}, 'port-landing:' + scope + ':' + key) : null) ||
    chooseArt(guest, 'speaking', 'port-landing:' + scope + ':' + key, port);
  const name = whoOf(guest).name || whoOf(role).name || detail?.place || 'Port office';
  setFigure('hv-port-portrait', guestArt, guest, true);
  update('hv-port-identity', `<b>${esc(name)}</b><small>${esc(detail?.place || 'Port office')}</small>`);

  const ready = !scene && view.focus?.ready;
  const readyPort = ready && view.focus?.dest && D.ports[view.focus.dest] ? portName(view.focus.dest) : '';
  const title = detail?.title || (ready ? readyPort ? 'Orders sealed' : 'Fleet staying in port' :
    scene?.kind === 'port-visit' ? 'Visit summary' : scene?.kind === 'arrival' ? 'Arrival at berth' : 'At berth');
  const value = detail?.value || (readyPort && !detail ? readyPort : '');
  update('hv-port-receipt', `<h2>${esc(title)}</h2>${value ? `<strong>${esc(value)}</strong>` : ''}`);
  update('hv-port-balances', detail ? detail.amounts.map(([label, value]) => fact(label,value)).join('') :
    scene?.kind === 'port-visit' ? view.facts : portVisitRows(visit));

  const spoken = (!scene || scene.kind === 'arrival' || activeTrade) && view.text;
  update('hv-port-caption', (activity ? `<p><strong>${esc(detail.title)}</strong></p>` : '') +
    (spoken ? `<p>${esc(spoken)}</p>` : ''));
  const total = Math.max(entries.length, visit?.entry_count || 0);
  update('hv-port-entry-count', total ? esc(total > entries.length ? `Last ${entries.length} of ${total}` :
    `${total} recorded ${total === 1 ? 'event' : 'events'}`) : '');
  update('hv-port-journal', entries.length ? entries.slice().reverse().map(entry => {
    const row = describe(entry);
    return `<button type="button" data-entry="${esc(entry.n)}"><span>${esc(row.title)}<small>${esc(row.place)}</small></span>
      ${row.value ? `<strong>${esc(row.value)}</strong>` : ''}</button>`;
  }).join('') : `<p>${portVisitRows(visit) ? 'Visit totals are shown above.' : 'No port business recorded yet.'}</p>`);
  for (const button of pane.querySelectorAll('[data-entry]')) {
    if (button.dataset.entry === key) button.setAttribute('aria-current','true');
    else button.removeAttribute('aria-current');
  }
  document.getElementById('hv-port-replay').hidden = !plan.actions.length && !plan.arriving;
  return true;
}

function animatePortLanding(frameTime) {
  const delta = landingFrame === null ? 0 : Math.min(50, frameTime - landingFrame);
  landingFrame = frameTime;
  if (!portLanding?.plan || director.paused || director.hidden || reduced() || portLanding.elapsed >= portLanding.plan.duration) return;
  portLanding.elapsed += delta;
  TableHarbour.animate(document.getElementById('hv-port-water'), portLanding.plan, portLanding.elapsed, false);
}

let backdropUrl = '', backdropToken = 0, backdropSide = 0;
function setBackdrop(url) {
  if (!url || url === backdropUrl) return;
  backdropUrl = url;
  const token = ++backdropToken, image = new Image();
  image.onload = () => {
    if (token !== backdropToken) return;
    backdropSide = 1 - backdropSide;
    const panes = [document.getElementById('hv-backdrop'), document.getElementById('hv-backdrop-next')];
    panes[backdropSide].style.backgroundImage = `url("${url}")`;
    panes[backdropSide].classList.add('on'); panes[1-backdropSide].classList.remove('on');
  };
  image.onerror = () => { console.warn('Table backdrop could not load', url); backdropUrl = ''; };
  image.src = url;
}

function battleResult(report, destination, fleet) {
  const cargo = rows => {
    const goods = Array.isArray(rows) ? rows.filter(row => Number.isFinite(row?.qty) && row.qty > 0) : [];
    if (goods.length === 1 && D.goods[goods[0].good]) return `${goods[0].qty.toLocaleString()} ${D.goods[goods[0].good].name}`;
    return goods.length ? goods.reduce((total,row) => total + row.qty,0).toLocaleString() + ' units' : '';
  };
  const lostCargo = cargo(report.cargo), prizes = cargo(report.prize);
  const losses = [fleet?.lost ? fact('Ships lost',fleet.lost) +
    fact('Lost vessels',fleet.ships.filter(s=>s.lost).map(s=>s.name).join(' · ')) : '',
    lostCargo ? fact('Cargo lost',lostCargo) : '',
    report.paid > 0 ? fact('Silver paid',money(report.paid)) : ''].join('');
  const gains = [report.booty > 0 ? fact('Silver taken',money(report.booty)) : '',
    prizes ? fact('Cargo captured',prizes) : ''].join('');
  const next = fleet?.survivors > 0 && D.ports[destination] ? portName(destination) : '';
  return `<h2>The Reckoning</h2><p class="hv-result-outcome">${esc(words('battle.res.' + report.outcome,'Battle resolved'))}${fleet ? ' · ' + fleet.survivors + ' of ' + fleet.ships.length + ' ships afloat' : ''}</p>
    <div class="hv-result-columns"><div><h3>Won</h3>${gains || '<p>None recorded</p>'}</div><div><h3>Lost</h3>${losses || '<p>None itemised here</p>'}</div></div>
    ${Number.isFinite(report.net) ? `<div class="hv-booked-result">${fact('Booked result',(report.net > 0 ? '+' : '') + money(report.net))}</div>` : ''}
    ${next ? `<div class="hv-result-destination">${fact('Making for',next)}</div>` : ''}`;
}

let lastBattleSpeaker = null;
function renderLegend(view) {
  const stage = document.getElementById('hv-legend');
  const active = scene?.kind === 'legend';
  stage.inert = !active;
  if (!active) return;

  const report = scene.report;
  const painting = Media.choose('scene', 'legend_' + report.tale + '_' + report.chapter_id, 'background', {strict:true, mode:'fixed'});
  const picture = (scene.beat === 0 ? painting : view.art) || painting ||
    Media.choose('scene', 'legend', 'background', {strict:true, mode:'fixed'});
  setFigure('hv-legend-art', picture, view.who);
  update('hv-legend-eyebrow', esc(words('legend.epic.eyebrow', 'Epic Tale')));
  update('hv-legend-title', esc(report.title || view.title));
  update('hv-legend-chapter', esc(report.chapter || ''));
  update('hv-legend-chapters', Array.from({length:report.of || 0}, (_, i) =>
    `<span class="lg-tick${i < report.n - 1 ? ' done' : i === report.n - 1 ? ' now' : ''}"${i === report.n - 1 ? ' aria-current="step"' : ''}>${['I','II','III','IV'][i] || i + 1}</span>`).join(''));
  update('hv-legend-line', `<p class="hv-legend-speaker">${esc(whoOf(view.who).name || '')}</p><p class="lg-line">${esc(view.text)}</p>`);
}

function render(force = false) {
  if (!D || !S || (director.paused && !force)) return;
  app.hidden=false;
  const view = stageData(), shown = { ...view.state };
  const landing = renderPortLanding(view);
  if (landing) {
    harbourPlan = null;
    document.getElementById('hv-port-theatre').hidden = true;
    app.classList.remove('is-harbour');
  } else renderHarbour(view);
  const docked = !explicitChart && !scene && shown.phase === 'port' && view.focus?.port;
  if (docked) {
    view.backdrop = Media.choose('port', docked, 'banner', {strict:true, mode:'fixed'});
    view.portLedger = portDetails(docked, view.focus, TV.current_visit?.port === docked ? TV.current_visit : null);
  }
  const portBusiness = Boolean(view.portLedger);
  const portInteraction = scene?.kind === 'trade' && D.ports[scene.port] && view.who !== 'gamemaster';
  const portCompany = Boolean(docked || scene?.kind === 'arrival' || portInteraction);
  if (portBusiness && scene && !view.backdrop) {
    view.backdrop = Media.choose('port', scene.port, 'banner', {strict:true, mode:'fixed'});
  }
  app.classList.toggle('at-harbour', Boolean((docked || portInteraction) && view.backdrop?.u));
  app.classList.toggle('port-ledger-stage', portBusiness && scene?.kind === 'port-visit');
  app.classList.toggle('port-arrival-business', Boolean(portBusiness && scene?.kind === 'arrival'));
  app.classList.toggle('port-company', portCompany);
  renderLegend(view);
  const portLedger = document.getElementById('hv-port-ledger');
  portLedger.hidden = landing || !portBusiness;
  if (!landing && portBusiness) {
    update('hv-port-ledger',view.portLedger);
    const clerk = tableArt.harbourClerk;
    if (clerk && scene?.kind === 'port-visit') { view.art = {u:clerk}; view.who = 'gamemaster'; }
  }
  const result = scene?.kind === 'reckoning' && scene.source === 'battle';
  const battle = scene?.kind === 'battle';
  const customsStage = scene?.kind === 'customs' || (scene?.kind === 'reckoning' && scene.source === 'customs');
  const travelChart = ['voyage','pirate-approach'].includes(scene?.kind);
  const battleFleet = battle || result ? TableDetails.aftermath(scene.report) : null;
  app.classList.toggle('battle-stage', battle || result);
  app.classList.toggle('travel-chart', travelChart);
  app.classList.toggle('has-battle-composition', Boolean(view.backdrop?.battleComposition));
  app.classList.toggle('has-battle-portraits', Boolean(view.art?.battlePortrait && view.peerArt?.battlePortrait));
  app.classList.toggle('has-reckoning-portrait', Boolean(view.art?.reckoningPortrait));
  app.classList.toggle('battle-result-stage', result);
  app.classList.toggle('customs-stage', customsStage);
  const resultPane = document.getElementById('hv-battle-result');
  resultPane.hidden = !result;
  if (result) update('hv-battle-result',battleResult(scene.report,scene.port,battleFleet));
  update('hv-battle-title', battle && view.backdrop?.battleComposition ? esc(view.title) : '');
  if (scene?.kind === 'voyage' && view.passage?.weather) shown.weather = view.passage.weather;
  const focus = view.focus;
  shown.players = (shown.players || []).map(p => p.id === focus?.id ? { ...p, port: focus.port, ships: focus.ships?.length ?? p.ships, worth: focus.worth } : p);
  app.classList.toggle('is-duet', Boolean(!portCompany && scene?.peer && view.peerArt));
  app.classList.toggle('speaker-right', scene?.side === 'right');
  app.dataset.scene = scene?.kind || 'host'; app.classList.toggle('is-story', view.full);
  app.dataset.sea = view.passage?.sea ?? '';
  app.classList.toggle('has-details', Boolean(view.cargo));
  const routeLocation = scene?.kind === 'voyage' && scene.from && scene.port ?
    `${portName(scene.from)} → ${portName(scene.port)}` : view.location;
  update('hv-date', esc(shown.date) + (S.difficulty?.key ? ' ' + Waters.chip(S.difficulty.key, S.difficulty.name) : '')); update('hv-location', esc(routeLocation));
  document.getElementById('hv-board').textContent = explicitChart && shown.phase === 'port' && focus?.port ? 'Port landing' : 'Sea chart';
  const phaseLabel=({voyage:'Under sail',departure:'Departure',landfall:'Making port',arrival:'Arrival','port-visit':'Port business',storm:'Storm at sea',legend:'Legend story',battle:'Sea battle','pirate-approach':'Pirate encounter','battle-aftermath':'Battle aftermath','battle-homeward':'Making port',robbery:'Robbery ashore',promotion:'Promotion',milestone:scene?.phase?.startsWith('estate')?'Estate upgrade':'Promotion',customs:'Port Authority',jail:'Detained',reckoning:'The reckoning'})[scene?.kind];
  update('hv-phase', esc(scene?.kind === 'storm-aftermath' ? 'Storm aftermath' : phaseLabel || (shown.phase === 'ended' ? 'Voyage complete' : shown.phase === 'sea' ? 'At sea' : shown.phase === 'lobby' ? 'The table is gathering' : 'In port')));
  const changed = update('hv-chart-base', Chart.svg({data:D, players:[], crackdown:shown.crackdown, hideWeather:true, hideRose:false, paint:tableArt.chartPaint, overscan:true}));
  drawPieces(shown.sea || [], shown); drawPorts(shown); route();
  drawSky(shown, travelChart, view.passage);
  drawCampaign();
  if (!harbourPlan || portBusiness || customsStage) camera(scene?.port, scene?.from);
  portActivity();
  pirateScene();
  fleetLabels(travelChart, view.passage);
  if (travelChart) positionFleetLabels(force);
  aftermathScene();
  milestoneCard();
  if (changed) { requestAnimationFrame(() => Chart.fit(changed)); setTimeout(() => Chart.fit(changed), 900); }
  const right = scene?.side === 'right';
  const underSail = scene?.kind === 'voyage';
  const hostArt = tableArt.personas.gamemaster?.host;
  const voyageHost = underSail && hostArt ? {u:'/assets/table/' + hostArt} : null;
  if (landing) {
    setFigure('hv-persona', null, '', true);
    setFigure('hv-counterpart', null, '', true);
  } else if (portCompany) {
    const host = view.who === 'gamemaster' ? view.art :
      chooseArt('gamemaster', 'host', 'port-host:' + view.location + ':' + shown.turn);
    const guest = docked ? 'mayor' : view.who;
    const guestArt = docked ? chooseArt(guest, 'speaking', 'port-mayor:' + docked + ':' + shown.turn, docked) : view.art;
    setFigure('hv-persona', host, 'gamemaster');
    setFigure('hv-counterpart', guestArt, guest === 'gamemaster' ? '' : guest, true);
  } else {
    setFigure('hv-persona', voyageHost || (right && view.peerArt ? view.peerArt : view.art),
      underSail ? 'gamemaster' : right && view.peerArt ? scene.peer : view.who, underSail);
    setFigure('hv-counterpart', scene?.peer && view.peerArt ? right ? view.art : view.peerArt : null, scene?.peer && view.peerArt ? right ? view.who : scene.peer : '');
  }
  const background = view.backdrop?.u || Media.items('scene', 'loading').find(x => (x.g || []).includes('table-cabin'))?.u || (tableArt.cabin ? '/assets/table/' + tableArt.cabin : '/assets/ceremony-harbor.png');
  setBackdrop(background);
  const harbor = document.getElementById('hv-harbor');
  const portScene = ['landfall','arrival','trade','robbery','storm','battle','milestone','promotion'].includes(scene?.kind) || scene?.kind==='reckoning';
  harbor.classList.toggle('story-art',['robbery','storm','battle','reckoning'].includes(scene?.kind));
  harbor.style.backgroundImage = portScene && view.backdrop?.u ? `url("${view.backdrop.u}")` : '';
  harbor.hidden = !portScene || !view.backdrop?.u;
  const oldCaption = document.querySelector('#hv-story .hv-caption');
  if (battle && lastBattleSpeaker && lastBattleSpeaker !== scene.side && oldCaption && !reduced()) {
    const ghost = oldCaption.cloneNode(true);
    ghost.classList.add('hv-caption-retiring');
    ghost.dataset.side = lastBattleSpeaker;
    ghost.setAttribute('aria-hidden','true');
    app.append(ghost);
    const fade = ghost.animate([{opacity:1},{opacity:0}],{duration:600,easing:'ease-out',fill:'forwards'});
    fade.onfinish = () => ghost.remove();
  }
  lastBattleSpeaker = battle ? scene.side : null;
  const title = !battle && !result && scene && !['host','departure','landfall','return','voyage'].includes(scene.kind) ? view.title : '';
  const speaker = underSail ? whoOf('gamemaster').name : view.text && view.who ? whoOf(view.who)?.name : '';
  const narrator = underSail && view.text && view.who !== 'gamemaster' ? whoOf(view.who)?.name : '';
  const story = update('hv-story', (speaker ? `<p class="hv-speaker">${esc(speaker)}</p>` : '') + `<div class="hv-caption">` + (view.eyebrow ? `<p class="eyebrow">${esc(view.eyebrow)}</p>` : '') + (title ? `<h1>${esc(title)}</h1>` : '')
    + (view.text ? `<blockquote>${esc(view.text)}</blockquote>` : '') + (narrator ? `<p class="hv-voyage-narrator">${esc(narrator)}</p>` : '')
    + `</div><div class="hv-details">` + (!result && view.facts ? `<div class="facts">${view.facts}</div>` : '') + view.cargo + `</div>` + (scene?.beatCount > 1 ? `<p class="hv-beats" aria-label="Story beat ${scene.beatIndex+1} of ${scene.beatCount}">${Array.from({length:scene.beatCount}, (_,i) => `<i class="${i===scene.beatIndex?'active':''}"></i>`).join('')}</p>` : ''));
  if (story && !reduced()) story.animate([{ opacity: 0, transform: 'translateY(12px)' }, { opacity: 1, transform: 'translateY(0)' }], { duration: 700, easing: 'cubic-bezier(.22,1,.36,1)' });
  const p = focus || shown.players[0], crest = p && Faces.of(p).crest;
  const shipCount = (result ? battleFleet?.survivors : battleFleet?.ships.length) ?? (Array.isArray(p?.ships) ? p.ships.length : p?.ships || 0);
  const ledgerLocation = battle || (result && scene.encounterRoute) ? 'At sea' : portName(p?.port);
  update('hv-ledger', p ? `${crest ? `<img class="crest" src="${esc(crest)}" alt="">` : ''}<span class="house">${esc(p.firm)}</span><span>${esc(ledgerLocation)}</span><span>${shipCount} ${shipCount === 1 ? 'ship' : 'ships'}</span><span class="worth">Net worth ${esc(money(p.worth))}</span>` : '<span>The table awaits its Captain.</span>');
  update('hv-map-note', esc(scene?.kind === 'voyage' ? `${portName(scene.from)} → ${portName(scene.port)}` : TV.focus ? `${portName(TV.focus.port)} · ${TV.focus.ready ? 'Orders sealed' : 'The Captain is doing business'}` : 'The trading waters'));
  update('hv-bulletin', esc((S.news || [])[0] || ''));
  document.getElementById('hv-loading').hidden = true; app.hidden = false;
  Soundscape.sync(shown, { battle: scene?.kind === 'battle', storm: scene?.kind === 'storm' });
}

/* Tells the server which of its own lines (the host's, the narrator's at sea) this Table really put on screen. The
   server counts a delivery from this, not from sending the line: scenes are dropped when the Table falls behind. */
const toldShown = new Set();
function reportShown(view) {
  if (/[?&]peek=1\b/.test(location.search)) return;      // a Signal Tower miniature counts nothing
  if (scene && !['host','departure','landfall','return','voyage'].includes(scene.kind)) return;
  const tag = scene ? scene.key : 'idle:' + TV.turn;
  if (!view.text || toldShown.has(tag + view.text)) return;
  toldShown.add(tag + view.text);
  if (toldShown.size > 500) toldShown.delete(toldShown.values().next().value);
  fetch('/api/table/shown', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ line: view.text, scene: TV.game_id + ':' + tag }) }).catch(() => {});
}

function speakScene() {
  if (!TV || director.hidden) return;
  const view = stageData();
  reportShown(view);
  if (director.paused || scene?.fast) return;
  if (!scene && hostSpoken) return;
  if (!scene) hostSpoken = true;
  if (scene) { scene.presentationText = view.text; scene.voiceExpected = view.clips.length > 0 && Voice.enabled() && !Voice.muted(); }
  if (view.clips.length) Voice.say(view.clips.map(c => ({ ...c, tag: 'table:' + (scene?.key || TV.game_id), m: view.mood })), { group: 'table', front: true });
}

const cursorKey = 'sea-table-checkpoint';
let checkpoint = null;
try { checkpoint = JSON.parse(sessionStorage.getItem(cursorKey)); } catch {}
function saveCheckpoint() {
  if (!director.deliveryMode || director.cursor === null) return;
  const next = { game: director.game, level: director.deliveryLevel, after: director.checkpoint() };
  if (JSON.stringify(next) === JSON.stringify(checkpoint)) return;
  checkpoint = next;
  try { sessionStorage.setItem(cursorKey, JSON.stringify(next)); } catch {}
}
function deliveryStatus() {
  document.getElementById('hv-connection').textContent = director.gap ? 'Some history unavailable · Current ledger below' :
    director.catchUp ? 'Catching up…' : '';
}
let polling = false, retry = 1500, closed = false, pollTimer;
async function poll() {
  if (polling || closed) return;
  polling = true;
  try {
    const resume = director.deliveryMode && director.cursor !== null ?
      {game: director.game, level: director.deliveryLevel, after: director.cursor} : checkpoint;
    const response = await fetch(resume ? '/api/table?' + new URLSearchParams(resume) : '/api/table', { cache: 'no-store' });
    if (!response.ok) throw new Error('Table feed HTTP ' + response.status);
    const feed = await response.json();
    if (!feed.ok || !feed.state) throw new Error('Table feed is missing its game snapshot');
    const wasFamily = Media.family();
    if (!D || Date.now() - infoAt > 30000 || feed.state.cfg !== cfgSeen) {
      const info = await loadInfo(); D = info.data; VS = Voice.setup(info.voice); infoAt = Date.now();
      document.title = brandName(D.brand) + ' · Harbor View'; previous.clear();
    }
    if (feed.state.cfg !== undefined && feed.state.cfg !== cfgSeen) return;
    if (TV && TV.game_id !== feed.game_id) {
      pieces.clear(); previous.clear(); hostSpoken = false; scene = null; Voice.drop('table');
      for (const key of Object.keys(lastRing)) delete lastRing[key];
      for (const key of Object.keys(lastPrice)) delete lastPrice[key];
      document.getElementById('hv-pieces').innerHTML = '';
    }
    TV = feed; S = feed.state;
    director.ingest(feed);
    saveCheckpoint();
    app.classList.toggle('is-paused', director.paused);
    const pause = document.getElementById('hv-pause');
    pause.setAttribute('aria-pressed', String(director.paused)); pause.textContent = director.paused ? 'Resume' : 'Pause';
    document.getElementById('hv-paused').hidden = !director.paused;
    render(!wasFamily && Media.family());
    if (!hostSpoken && !scene) speakScene();
    deliveryStatus();
    retry = feed.delivery?.more ? 0 : 1500;
  } catch (error) {
    console.warn('Harbor View could not refresh', error);
    document.getElementById('hv-connection').textContent = 'Reconnecting…'; retry = 4000;
    if (!D) document.getElementById('hv-loading').textContent = 'The table is reconnecting to the game…';
  } finally { polling = false; if (!closed) pollTimer = setTimeout(poll, retry); }
}

const soundDialog = document.getElementById('hv-sound-dialog');
const controls = document.getElementById('hv-controls');
const muteButton = document.getElementById('mute');
if (muteButton) controls.prepend(muteButton);
function placeSoundUnlock() {
  const button = document.getElementById('audio-enable');
  if (button) controls.insertBefore(button, document.getElementById('hv-sound'));
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', placeSoundUnlock, {once:true});
else placeSoundUnlock();
function drawSound() { if (typeof SeaAudioPanel !== 'undefined') update('hv-sound-panel', SeaAudioPanel.html((key, fb) => T[key] || fb)); }
function quitView() { window.close(); setTimeout(() => { document.getElementById('hv-quit').textContent = 'Close this browser window'; }, 300); }

controls.addEventListener('click', e => {
  const id = e.target.closest('button')?.id;
  if (id === 'hv-pause') {
    const paused = director.pause(); e.target.setAttribute('aria-pressed', String(paused)); e.target.textContent = paused ? 'Resume' : 'Pause';
    app.classList.toggle('is-paused', paused);
    if (paused) app.getAnimations({ subtree: true }).forEach(animation => {
      if (animation.effect?.getTiming().iterations !== Infinity) animation.finish();
    });
    document.getElementById('hv-paused').hidden = !paused; Voice.lead(!paused && !director.hidden); if (paused) stopNarration(); else render();
  } else if (id === 'hv-skip') director.skip();
  else if (id === 'hv-board') {
    if (explicitChart && S?.phase === 'port' && TV?.focus?.port) {
      explicitChart = false;
      render(true);
    } else { explicitChart = true; director.board(); }
  }
  else if (id === 'hv-linger') { director.linger = !director.linger; e.target.setAttribute('aria-pressed', String(director.linger)); }
  else if (id === 'hv-sound') { drawSound(); soundDialog.showModal(); }
  else if (id === 'hv-quit') quitView();
});
document.getElementById('hv-port-landing').addEventListener('click', e => {
  const button = e.target.closest('button');
  if (!portLanding || (!button?.dataset.entry && button?.id !== 'hv-port-replay')) return;
  if (button.dataset.entry) portLanding.pick = button.dataset.entry;
  portLanding.elapsed = 0;
  render(true);
});
document.getElementById('hv-sound-close').addEventListener('click', () => soundDialog.close());
soundDialog.addEventListener('input', e => { if (typeof SeaAudioPanel !== 'undefined') SeaAudioPanel.input(e); });
soundDialog.addEventListener('click', e => { if (typeof SeaAudioPanel !== 'undefined') SeaAudioPanel.click(e); });
SeaAudio.onChange(() => { if (soundDialog.open) { previous.delete('hv-sound-panel'); drawSound(); } });
Voice.onChange(item => {
  if (!scene || director.paused || director.hidden) return;
  if (item?.tag === 'table:' + scene.key) scene.voiceStarted = true;
  else if (scene.voiceStarted && !scene.voiceEndedAt) scene.voiceEndedAt = Date.now();
});
document.addEventListener('keydown', e => {
  if (soundDialog.open || e.target.matches('input,button,select,textarea')) return;
  if (e.key === 'Escape') { e.preventDefault(); explicitChart = true; director.board(); }
  if (e.key === ' ') { e.preventDefault(); document.getElementById('hv-pause').click(); }
  if (e.key === 'ArrowRight') director.skip();
});
Faces.onChange = () => render();
function visibility() {
  director.visibility(document.hidden);
  Voice.lead(!document.hidden && !director.paused);
  if (document.hidden) {
    stopNarration();
  }
  if (!document.hidden && !polling) {
    clearTimeout(pollTimer);
    poll();
  }
}
document.addEventListener('visibilitychange', visibility);
window.addEventListener('pagehide', () => { saveCheckpoint(); closed = true; clearTimeout(pollTimer); Voice.stop(); });
window.addEventListener('pageshow', event => { if (event.persisted) { closed = false; visibility(); } });
setInterval(() => { if (D && S) { director.tick(); saveCheckpoint(); } }, 200);
if (document.fonts?.ready) document.fonts.ready.then(() => Chart.fit(document.getElementById('hv-chart-base')));
async function startTable() {
  const [art, routes, harbours] = await Promise.allSettled(['/assets/table/art.json', '/assets/table/routes.json', '/assets/table/harbours.json'].map(async url => {
    const response = await fetch(url, {cache:'no-cache'});
    if (!response.ok) throw new Error(url + ' HTTP ' + response.status);
    return response.json();
  }));
  if (art.status === 'fulfilled' && art.value?.personas && typeof art.value.personas === 'object') tableArt = art.value;
  else console.warn('Dedicated Table artwork could not load; using the Media Library', art.reason || 'Missing personas');
  try {
    if (routes.status === 'rejected') throw routes.reason;
    seaRoutes = TableMotion.validate(routes.value);
  } catch (error) { console.warn('Table sea routes could not load; voyage paths are unavailable', error); }
  try {
    if (harbours.status === 'rejected') throw harbours.reason;
    harbourLayouts = TableHarbour.validate(harbours.value);
  } catch (error) { console.warn('Harbour layouts could not load; using the sea chart', error); }
  director.visibility(document.hidden);
  poll();
}
startTable();
requestAnimationFrame(motionFrame);
