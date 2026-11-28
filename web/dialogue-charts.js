/* Small SVG charts for Admin > Voices > Dialogue Results (27 Nov 2026). No libraries: the Pi serves everything.
   Each function returns markup. data-tip="..." gives a mark its tooltip (lines split on "|"), data-pick="dim=value"
   makes it filter the whole report when pressed (web/dialogue-report.js does both). Motion is CSS
   (web/dialogue-report.css) and stands still when the device asks for reduced motion. */
"use strict";

const DCharts = (() => {
  const e = s => esc(s);
  let say = null;        // set by using(): how figures are written while one chart is drawn (money, say)
  const num = n => say ? say(n) : Math.round(n).toLocaleString("en-US");
  const short = n => say ? say(n) : n >= 10000 ? (n / 1000).toFixed(n >= 100000 ? 0 : 1) + "K" : num(n);
  function using(write, draw) { say = write; try { return draw(); } finally { say = null; } }
  const cut = (s, n) => { s = String(s); return s.length > n ? s.slice(0, n - 1) + "…" : s; };
  const tip = (lines, pick) => ` data-tip="${e(lines.filter(Boolean).join("|"))}" tabindex="0"${pick ? ` data-pick="${e(pick)}"` : ""}`;
  const delay = (i, step) => `style="--d:${Math.min(i * (step || 25), 900)}ms"`;
  const svg = (w, h, body, label) => `<svg class="dc" viewBox="0 0 ${w} ${h}" role="img" aria-label="${e(label || "Chart")}">${body}</svg>`;
  const empty = msg => `<p class="dr-empty">${e(msg || "Nothing to show for these filters yet.")}</p>`;
  /* A persona's head and shoulders in a square: portraits are tall, with the face high in the middle. Several
     faces (a group such as the wardens) share the square in quarters. The clip paths are in dialogue-report.js. */
  function pic(faces, x, y, size, round) {
    const list = [].concat(faces || []).slice(0, 4);
    if (!list.length) return "";
    const n = list.length > 1 ? 2 : 1, s = 100 / n;
    const body = list.map((u, i) => `<svg x="${(i % n) * s}" y="${Math.floor(i / n) * s}" width="${s}" height="${s}" viewBox="0 0 100 100"><image href="${e(u)}" x="-22" y="-7" width="144" height="192" preserveAspectRatio="xMidYMin slice"/></svg>`).join("");
    return `<svg class="face" x="${x}" y="${y}" width="${size}" height="${size}" viewBox="0 0 100 100"><g clip-path="url(#${round ? "dr-round" : "dr-soft"})"><rect class="face-bg" width="100" height="100"/>${body}</g></svg>`;
  }
  /* A tidy top for an axis, and its ticks. */
  function ticks(max, n) {
    const raw = Math.max(1, max) / (n || 4), mag = Math.pow(10, Math.floor(Math.log10(raw)));
    const step = Math.max(1, [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw));
    const out = [];
    for (let v = 0; v < max + step; v += step) { out.push(v); if (v >= max) break; }
    return out;
  }
  const grid = (list, y, x0, x1) => list.map(v => `<line class="${v ? "grid" : "axis"}" x1="${x0}" x2="${x1}" y1="${y(v)}" y2="${y(v)}"/><text class="tick" x="${x0 - 6}" y="${y(v) + 4}" text-anchor="end">${short(v)}</text>`).join("");
  /* A column with a rounded top and a square foot. */
  const column = (x, y, w, h, r) => { r = Math.min(r === undefined ? 4 : r, h, w / 2); return `M${x} ${y + h}V${y + r}Q${x} ${y} ${x + r} ${y}H${x + w - r}Q${x + w} ${y} ${x + w} ${y + r}V${y + h}Z`; };
  const bar = (x, y, w, h) => { const r = Math.min(4, w, h / 2); return `M${x} ${y}H${x + w - r}Q${x + w} ${y} ${x + w} ${y + r}V${y + h - r}Q${x + w} ${y + h} ${x + w - r} ${y + h}H${x}Z`; };

  /* ---------------------------------------------------------------- dial -- */
  function dial(share, label, sub) {
    const p = Math.max(0, Math.min(1, share || 0)), r = 74, cx = 100, cy = 96;
    const at = (a, rr) => [cx - rr * Math.cos(a * Math.PI), cy - rr * Math.sin(a * Math.PI)];
    const arc = `M${at(0, r)} A${r} ${r} 0 0 1 ${at(1, r)}`;
    const marks = [0, .25, .5, .75, 1].map(v => `<line class="axis" x1="${at(v, r + 10)[0]}" y1="${at(v, r + 10)[1]}" x2="${at(v, r + 15)[0]}" y2="${at(v, r + 15)[1]}"/>`).join("");
    return `<figure class="dr-dial"${tip([label, Math.round(p * 100) + "%", sub])}>${svg(200, 118, `${marks}
      <path class="dial-track" d="${arc}"/><path class="dial-fill a-dial" d="${arc}" pathLength="100" style="--v:${(p * 100).toFixed(2)}"/>
      <g class="needle a-needle" style="--turn:${(p * 180).toFixed(1)}deg"><path d="M${cx} ${cy - 3.5}L${cx - r + 14} ${cy}L${cx} ${cy + 3.5}Z"/></g>
      <circle class="hub" cx="${cx}" cy="${cy}" r="6"/>`, `${label}: ${Math.round(p * 100)} percent`)}
      <b>${p > 0 && p < .01 ? "<1" : Math.round(p * 100)}%</b><figcaption>${e(label)}<span>${e(sub || "")}</span></figcaption></figure>`;
  }

  /* ------------------------------------------------------------- columns -- */
  /* items: {label, values: [..], tip: [..], pick, face}; series: [{name, cls}] side by side. */
  function columns(items, series, o) {
    o = o || {};
    if (!items.length || !items.some(i => i.values.some(v => v))) return empty(o.empty);
    const W = o.w || 560, L = 46, R = 8, T = 18;
    const fs = items.some(i => i.face) ? Math.min(60, (W - L - R) / items.length - 8) : 0;
    const H = (o.h || 240) + fs, B = 34 + (fs ? fs + 8 : 0);
    const list = ticks(Math.max(...items.flatMap(i => i.values))), top = list[list.length - 1];
    const y = v => T + (H - T - B) * (1 - v / top), slot = (W - L - R) / items.length;
    const n = series.length, bw = Math.max(2, Math.min(24, (slot - 6) / n - 2)), every = Math.ceil(items.length / (o.labels || 12));
    const body = items.map((it, i) => {
      const x0 = L + slot * i + (slot - (bw * n + 2 * (n - 1))) / 2;
      return `<g class="mark${it.pick ? " pick" : ""}"${tip([it.label].concat(it.tip || it.values.map((v, k) => series[k].name + ": " + num(v))), it.pick)}>
        <rect class="hit" x="${L + slot * i}" y="${T}" width="${slot}" height="${H - T - B}"/>${it.values.map((v, k) => v ?
          `<path class="${series[k].cls} a-grow" ${delay(i)} d="${column(x0 + k * (bw + 2), y(v), bw, y(0) - y(v))}"/>` : "").join("")}</g>
        ${it.face ? `<g class="mark${it.pick ? " pick" : ""}"${tip([it.label], it.pick)}>${pic(it.face, L + slot * (i + .5) - fs / 2, H - B + 8, fs)}</g>` : ""}
        ${i % every ? "" : `<text class="tick" x="${L + slot * (i + .5)}" y="${H - B + 16 + (fs ? fs + 8 : 0)}" text-anchor="middle">${e(cut(it.label, fs ? Math.max(12, Math.floor(slot / 6)) : 12))}</text>`}`;
    }).join("");
    return svg(W, H, grid(list, y, L, W - R) + body, o.title);
  }

  /* ---------------------------------------------------------------- bars -- */
  /* Horizontal, stacked. items: {label, values, tip, pick, note}. lollipop: one value drawn as a stem and a dot. */
  function bars(items, series, o) {
    o = o || {};
    if (!items.length) return empty(o.empty);
    const fs = items.some(i => i.face) ? 36 : 0, room = fs ? fs + 6 : 0;
    const W = o.w || 560, row = fs ? 42 : o.row || 24, L = (o.left || 150) + room, R = 48, T = 4, H = T + items.length * row + 4;
    const total = i => i.values.reduce((a, b) => a + b, 0);
    const top = Math.max(1, o.max || Math.max(...items.map(total))), x = v => (W - L - R) * v / top;
    const body = items.map((it, i) => {
      const yy = T + i * row, mid = yy + row / 2;
      let at = L;
      const marks = o.lollipop
        ? `<g class="a-slide" ${delay(i)}><line class="stem ${series[0].cls}" x1="${L}" x2="${L + x(it.values[0])}" y1="${mid}" y2="${mid}"/></g>
           <circle class="${series[0].cls} ring a-pop" ${delay(i + 8)} cx="${L + x(it.values[0])}" cy="${mid}" r="6"/>`
        : it.values.map((v, k) => {
          if (!v) return "";
          const w = Math.max(1, x(v) - (k < it.values.length - 1 ? 2 : 0));
          const d = `<path class="${series[k].cls} a-slide" ${delay(i)} d="${bar(at, mid - Math.min(7, row / 2 - 3), w, Math.min(14, row - 6))}"/>`;
          at += x(v);
          return d;
        }).join("");
      return `<g class="mark${it.pick ? " pick" : ""}"${tip([it.label].concat(it.tip || it.values.map((v, k) => series[k].name + ": " + num(v))), it.pick)}>
        <rect class="hit" x="0" y="${yy}" width="${W}" height="${row}"/>
        <text class="name" x="${L - 8 - room}" y="${mid + 4}" text-anchor="end">${e(cut(it.label, Math.floor((L - room) / 6.4)))}</text>${pic(it.face, L - fs - 6, mid - fs / 2, fs, true)}${marks}
        <text class="value" x="${L + x(total(it)) + (o.lollipop ? 12 : 6)}" y="${mid + 4}">${e(it.note !== undefined ? it.note : short(total(it)))}</text></g>`;
    }).join("");
    return svg(W, H, `<line class="axis" x1="${L}" x2="${L}" y1="${T}" y2="${H - 4}"/>` + body, o.title);
  }

  /* ----------------------------------------------------------- waterfall -- */
  /* steps: {label, value, total?} where a step without total takes value away from what is left. */
  function waterfall(steps, o) {
    o = o || {};
    if (!steps.length || !steps[0].value) return empty(o.empty);
    const W = o.w || 560, H = o.h || 260, L = 46, R = 8, T = 22, B = 46;
    const list = ticks(steps[0].value), top = list[list.length - 1], y = v => T + (H - T - B) * (1 - v / top);
    const slot = (W - L - R) / steps.length, bw = Math.min(46, slot - 14);
    let left = 0;
    const body = steps.map((s, i) => {
      const from = s.total ? 0 : left - s.value, to = s.total ? s.value : left;
      const link = i ? `<line class="link" x1="${L + slot * (i - .5) + bw / 2}" x2="${L + slot * (i + .5) - bw / 2}" y1="${y(left)}" y2="${y(left)}"/>` : "";
      left = s.total ? s.value : from;
      const x = L + slot * (i + .5) - bw / 2, h = Math.max(1, y(from) - y(to)), words = s.label.split(" ");
      const half = Math.ceil(words.length / 2);
      return `${link}<g class="mark${s.pick ? " pick" : ""}"${tip([s.label, num(s.value) + (o.unit === undefined ? " lines" : o.unit), s.help], s.pick)}><rect class="hit" x="${x - 6}" y="${T}" width="${bw + 12}" height="${H - T - B}"/>
        <path class="${s.cls} a-grow" ${delay(i, 140)} d="${column(x, y(to), bw, h)}"/>
        <text class="value" x="${x + bw / 2}" y="${y(to) - 6}" text-anchor="middle">${s.total ? "" : "−"}${num(s.value)}</text></g>
        <text class="tick" x="${x + bw / 2}" y="${H - B + 16}" text-anchor="middle">${e(words.slice(0, half).join(" "))}</text>
        <text class="tick" x="${x + bw / 2}" y="${H - B + 30}" text-anchor="middle">${e(words.slice(half).join(" "))}</text>`;
    }).join("");
    return svg(W, H, grid(list, y, L, W - R) + body, o.title);
  }

  /* ---------------------------------------------------------------- line -- */
  /* labels along the foot; series: {name, cls, values}. */
  function line(labels, series, o) {
    o = o || {};
    if (!labels.length) return empty(o.empty);
    const W = o.w || 560, H = o.h || 240, L = 46, R = 58, T = 14, B = 28;
    const list = ticks(Math.max(...series.flatMap(s => s.values))), top = list[list.length - 1];
    const y = v => T + (H - T - B) * (1 - v / top);
    const x = i => labels.length === 1 ? (L + W - R) / 2 : L + (W - L - R) * i / (labels.length - 1);
    const every = Math.ceil(labels.length / (o.labels || 8)), ends = [];
    const paths = series.map(s => {
      const d = s.values.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join("");
      const last = s.values.length - 1;
      let ly = y(s.values[last]) + 4;
      while (ends.some(v => Math.abs(v - ly) < 13)) ly -= 13;
      ends.push(ly);
      return `${o.area ? `<path class="${s.cls} area a-fade" d="${d}L${x(last)} ${y(0)}L${x(0)} ${y(0)}Z"/>` : ""}
        <path class="${s.cls} trace a-draw" pathLength="1" d="${d}"/>
        <circle class="${s.cls} ring a-pop" style="--d:900ms" cx="${x(last)}" cy="${y(s.values[last])}" r="4.5"/>
        <text class="value" x="${x(last) + 10}" y="${ly}">${short(s.values[last])}</text>`;
    }).join("");
    const slot = (W - L - R) / Math.max(1, labels.length - 1);
    const hits = labels.map((lab, i) => `<g class="cross"${tip([lab].concat(series.map(s => s.name + ": " + num(s.values[i]))))}>
      <rect class="hit" x="${x(i) - slot / 2}" y="${T}" width="${slot}" height="${H - T - B}"/><line x1="${x(i)}" x2="${x(i)}" y1="${T}" y2="${y(0)}"/></g>
      ${i % every ? "" : `<text class="tick" x="${x(i)}" y="${H - 8}" text-anchor="middle">${e(lab)}</text>`}`).join("");
    return svg(W, H, grid(list, y, L, W - R) + paths + hits, o.title);
  }

  /* --------------------------------------------------------- candlestick -- */
  /* items: {label, o, h, l, c, tip} */
  function candles(items, o) {
    o = o || {};
    if (!items.length) return empty(o.empty);
    const W = o.w || 560, H = o.h || 240, L = 46, R = 8, T = 14, B = 28;
    const list = ticks(Math.max(...items.map(i => i.h))), top = list[list.length - 1], y = v => T + (H - T - B) * (1 - v / top);
    const slot = (W - L - R) / items.length, bw = Math.max(3, Math.min(18, slot - 4)), every = Math.ceil(items.length / 10);
    const body = items.map((it, i) => {
      const x = L + slot * (i + .5), up = it.c >= it.o;
      return `<g class="mark ${up ? "up" : "down"}"${tip([it.label].concat(it.tip))}><rect class="hit" x="${L + slot * i}" y="${T}" width="${slot}" height="${H - T - B}"/>
        <g class="a-grow" ${delay(i)}><line class="wick" x1="${x}" x2="${x}" y1="${y(it.h)}" y2="${y(it.l)}"/>
        <rect class="body" x="${x - bw / 2}" y="${y(Math.max(it.o, it.c))}" width="${bw}" height="${Math.max(2, Math.abs(y(it.o) - y(it.c)))}" rx="2"/></g></g>
        ${i % every ? "" : `<text class="tick" x="${x}" y="${H - 8}" text-anchor="middle">${e(it.short || it.label)}</text>`}`;
    }).join("");
    return svg(W, H, grid(list, y, L, W - R) + body, o.title);
  }

  /* --------------------------------------------------------- pie & rings -- */
  function wedge(cx, cy, r0, r1, a0, a1) {
    if (a1 - a0 >= 0.9999) a1 = a0 + 0.9999;
    const at = (a, r) => [(cx + r * Math.sin(a * 2 * Math.PI)).toFixed(2), (cy - r * Math.cos(a * 2 * Math.PI)).toFixed(2)];
    const big = a1 - a0 > .5 ? 1 : 0;
    return `M${at(a0, r1)}A${r1} ${r1} 0 ${big} 1 ${at(a1, r1)}L${at(a1, r0)}${r0 ? `A${r0} ${r0} 0 ${big} 0 ${at(a0, r0)}` : ""}Z`;
  }
  /* items: {label, value, cls, pick} */
  function donut(items, o) {
    o = o || {};
    const all = items.reduce((a, b) => a + b.value, 0);
    if (!all) return empty(o.empty);
    let at = 0;
    const parts = items.filter(i => i.value).map((it, i) => {
      const a0 = at, a1 = at += it.value / all;
      return `<path class="${it.cls} slice a-pop${it.pick ? " pick" : ""}" ${delay(i, 90)} d="${wedge(110, 110, o.pie ? 0 : 66, 104, a0, a1)}"${tip([it.label, `${num(it.value)} (${Math.round(100 * it.value / all)}%)`], it.pick)}/>`;
    }).join("");
    const key = items.map(it => `<li${it.pick ? ` class="pick" data-pick="${e(it.pick)}"` : ""}><i class="${it.cls}"></i>${e(it.label)} <b>${num(it.value)}</b> <span>${Math.round(100 * it.value / all)}%</span></li>`).join("");
    return `<div class="dr-donut">${svg(220, 220, parts + (o.pie ? "" : `<text class="big" x="110" y="112" text-anchor="middle">${short(all)}</text><text class="tick" x="110" y="132" text-anchor="middle">${e(o.unit || "")}</text>`), o.title)}<ul class="dr-key">${key}</ul></div>`;
  }
  /* root: {name, children: [{name, cls, value?, children}]}: rings from the middle out; shade steps down each ring. */
  function sunburst(root, o) {
    o = o || {};
    const sum = n => n.total = n.children ? n.children.reduce((a, c) => a + sum(c), 0) : n.value;
    if (!sum(root)) return empty(o.empty);
    const radii = [[48, 92], [94, 132], [134, 162]];
    let out = "", i = 0;
    (function walk(node, a0, a1, depth, cls, path) {
      let at = a0;
      (node.children || []).filter(c => c.total).sort((a, b) => b.total - a.total).forEach(c => {
        const next = at + (a1 - a0) * c.total / node.total, mine = c.cls || cls, trail = path.concat(c.name);
        const share = Math.round(1000 * c.total / root.total) / 10;
        out += `<path class="${mine} ring-${depth} slice a-fade${c.pick ? " pick" : ""}" ${delay(i++, 6)} d="${wedge(170, 170, radii[depth][0], radii[depth][1], at, next)}"${tip([trail.join(" › "), `${num(c.total)} ${o.unit || ""} (${share}%)`], c.pick)}/>`;
        if (depth === 0 && next - at > .09) {
          const m = (at + next) / 2 * 2 * Math.PI;
          out += `<text class="infill" x="${170 + 70 * Math.sin(m)}" y="${174 - 70 * Math.cos(m)}" text-anchor="middle">${e(cut(c.name, 14))}</text>`;
        }
        if (depth < radii.length - 1) walk(c, at, next, depth + 1, mine, trail);
        at = next;
      });
    })(root, 0, 1, 0, "", []);
    return svg(340, 340, out + `<text class="big" x="170" y="172" text-anchor="middle">${short(root.total)}</text><text class="tick" x="170" y="190" text-anchor="middle">${e(o.unit || "")}</text>`, o.title);
  }

  /* -------------------------------------------------------------- sankey -- */
  /* columns: [[{id, name, cls}]], links: [{from, to, value}] between neighbouring columns. */
  function sankey(cols, links, o) {
    o = o || {};
    if (!links.length) return empty(o.empty);
    const faced = cols.some(c => c.some(n => n.face));
    const W = o.w || 1100, H = (o.h || 420) + (faced ? 340 : 0), bw = 12, gap = faced ? 40 : 9, pad = 150;
    const nodes = new Map();
    cols.forEach((c, x) => c.forEach(n => nodes.set(n.id, Object.assign({ x, in: 0, out: 0 }, n))));
    links.forEach(l => { nodes.get(l.from).out += l.value; nodes.get(l.to).in += l.value; });
    const list = cols.map(c => c.map(n => nodes.get(n.id)).filter(n => n.in || n.out));
    list.forEach(c => c.forEach(n => n.v = Math.max(n.in, n.out)));
    const scale = Math.min(...list.map(c => (H - 16 - gap * (c.length - 1)) / Math.max(1, c.reduce((a, n) => a + n.v, 0))));
    list.forEach((c, x) => {
      let yy = 8 + (H - 16 - gap * (c.length - 1) - scale * c.reduce((a, n) => a + n.v, 0)) / 2;
      c.forEach(n => { n.px = pad + (W - 2 * pad - bw) * x / Math.max(1, list.length - 1); n.py = yy; n.h = Math.max(2, n.v * scale); n.o = 0; n.i = 0; yy += n.h + gap; });
    });
    const order = links.slice().sort((a, b) => nodes.get(a.from).py - nodes.get(b.from).py || nodes.get(a.to).py - nodes.get(b.to).py);
    const flows = order.map((l, i) => {
      const a = nodes.get(l.from), b = nodes.get(l.to), t = Math.max(1, l.value * scale);
      const x0 = a.px + bw, x1 = b.px, y0 = a.py + a.o + t / 2, y1 = b.py + b.i + t / 2, mid = (x0 + x1) / 2;
      a.o += l.value * scale; b.i += l.value * scale;
      return `<path class="${l.cls || a.cls} flow a-fade" ${delay(i, 14)} stroke-width="${t}" d="M${x0} ${y0}C${mid} ${y0} ${mid} ${y1} ${x1} ${y1}"${tip([a.name + " → " + b.name, num(l.value) + " " + (o.unit || "")])}/>`;
    }).join("");
    const boxes = list.map((c, x) => c.map(n => {
      const first = x === 0, last = x === list.length - 1;
      const open = `<g class="mark${n.pick ? " pick" : ""}"${tip([n.name, num(n.v) + " " + (o.unit || "")], n.pick)}><rect class="${n.cls} node a-grow" x="${n.px}" y="${n.py}" width="${bw}" height="${n.h}" rx="3"/>`;
      if (n.face) return `${open}${pic(n.face, n.px + bw / 2 - 22, n.py + n.h / 2 - 22, 44, true)}
        <text class="value" x="${n.px + bw / 2 + 28}" y="${n.py + n.h / 2 + 4}">${e(cut(n.name, 22))}</text></g>`;
      return `${open}
        <text class="name" x="${first ? n.px - 8 : last ? n.px + bw + 8 : n.px + bw / 2}" y="${first || last ? n.py + n.h / 2 + 4 : n.py - 3}" text-anchor="${first ? "end" : last ? "start" : "middle"}">${e(cut(n.name, 22))}</text></g>`;
    }).join("")).join("");
    return svg(W, H, flows + boxes, o.title);
  }

  /* ------------------------------------------------------------- heatmap -- */
  /* rows, cols: [{label, pick}]; value(r, c) -> number or null; o.text(v) writes inside the cell. */
  function heatmap(rows, cols, value, o) {
    o = o || {};
    if (!rows.length || !cols.length) return empty(o.empty);
    const grid_ = rows.map((_, r) => cols.map((__, c) => value(r, c)));
    const top = o.max || Math.max(0, ...grid_.flat().map(v => v || 0));
    if (!top && !o.zeros) return empty(o.empty);
    const rf = rows.some(r => r.face), cf = cols.some(c => c.face);
    const ch = rf ? Math.max(46, o.cell || 24) : o.cell || 24, side = rf ? ch : 0;
    const W = o.w || 1100, L = (o.left || 150) + side, R = 6;
    const cw = (W - L - R) / cols.length, ct = cf ? Math.min(52, cw - 4) : 0, T = (o.top || 30) + (cf ? ct + 4 : 0), H = T + rows.length * ch + 4;
    const widest = Math.max(...cols.map(c => String(c.label).length));
    const every = Math.max(1, Math.ceil(Math.min(widest * 6.4 + 8, 64) / cw));          // never let headings collide
    const heads = cols.map((c, i) => (c.face ? `<g class="mark${c.pick ? " pick" : ""}"${tip([c.long || c.label], c.pick)}>${pic(c.face, L + cw * (i + .5) - ct / 2, 2, ct)}</g>` : "") +
      (i % every ? "" : `<text class="tick" x="${L + cw * (i + .5)}" y="${T - 8}" text-anchor="middle">${e(cut(c.label, Math.max(3, Math.floor(cw * every / 6.6))))}</text>`)).join("");
    const body = rows.map((row, r) => `<text class="name${row.pick ? " pick" : ""}"${row.pick ? ` data-pick="${e(row.pick)}"` : ""} x="${L - 8 - side}" y="${T + ch * r + ch / 2 + 4}" text-anchor="end">${e(cut(row.label, Math.floor((L - side) / 6.6)))}</text>` +
      (row.face ? `<g class="mark${row.pick ? " pick" : ""}"${tip([row.label], row.pick)}>${pic(row.face, L - ch - 2, T + ch * r + 2, ch - 4, true)}</g>` : "") + cols.map((col, c) => {
      const v = grid_[r][c], level = !v ? 0 : Math.min(4, 1 + Math.floor(3.999 * Math.sqrt(v / (top || 1))));
      const shown = v === null ? "no lines" : o.text ? o.text(v) : num(v);
      return `<g class="mark${col.pick || row.pick ? " pick" : ""}"${tip([row.label + " · " + (col.long || col.label), shown + (o.unit ? " " + o.unit : "")], col.pick || row.pick)}>
        <rect class="cell h${level}${v === null ? " void" : ""} a-pop" ${delay(r + c, 14)} x="${L + cw * c + 1}" y="${T + ch * r + 1}" width="${Math.max(1, cw - 2)}" height="${ch - 2}" rx="3"/>
        ${o.write && v && cw > 30 ? `<text class="incell l${level}" x="${L + cw * (c + .5)}" y="${T + ch * r + ch / 2 + 4}" text-anchor="middle">${e(o.text ? o.text(v) : short(v))}</text>` : ""}</g>`;
    }).join("")).join("");
    const key = `<div class="dr-scale"><span>none</span>${[0, 1, 2, 3, 4].map(i => `<i class="h${i}"></i>`).join("")}<span>${e(o.text ? o.text(top) : short(top))}</span></div>`;
    const hatch = '<pattern id="dc-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line class="hatch" x1="0" y1="0" x2="0" y2="6"/></pattern>';
    return svg(W, H, hatch + heads + body, o.title) + key;
  }

  /* --------------------------------------------------- scatter & bubbles -- */
  /* points: {x, y, r, cls, tip, pick, label, face} */
  function scatter(points, o) {
    o = o || {};
    if (!points.length) return empty(o.empty);
    const W = o.w || 560, H = o.h || 300, L = 52, R = 18, T = 20, B = 40;
    const xt = ticks(Math.max(...points.map(p => p.x)), 5), yt = ticks(o.ymax || Math.max(...points.map(p => p.y)));
    const xm = xt[xt.length - 1], ym = yt[yt.length - 1];
    const x = v => L + (W - L - R) * v / xm, y = v => T + (H - T - B) * (1 - v / ym);
    const taken = [];
    const fits = p => {                 // a name is written only where it will not land on one already written
      const at = { x: x(p.x), y: y(p.y) - (p.r || 5) - 4, w: cut(p.label, 16).length * 6.5 };
      if (taken.some(t => Math.abs(t.x - at.x) < (t.w + at.w) / 2 && Math.abs(t.y - at.y) < 13)) return false;
      taken.push(at);
      return true;
    };
    const dots = points.slice().sort((a, b) => (b.r || 0) - (a.r || 0)).map((p, i) => `<g class="mark${p.pick ? " pick" : ""}"${tip(p.tip, p.pick)}>
      <circle class="${p.cls} ring dot a-pop" ${delay(i, 6)} cx="${x(p.x)}" cy="${y(p.y)}" r="${p.r || 5}"/>${p.face ? pic(p.face, x(p.x) - p.r + 3, y(p.y) - p.r + 3, 2 * p.r - 6, true) : ""}${(p.r || 0) < 12 ? `<circle class="hit" cx="${x(p.x)}" cy="${y(p.y)}" r="12"/>` : ""}
      ${p.label && fits(p) ? `<text class="infill" x="${x(p.x)}" y="${y(p.y) - (p.r || 5) - 4}" text-anchor="middle">${e(cut(p.label, 16))}</text>` : ""}</g>`).join("");
    const across = xt.map(v => `<text class="tick" x="${x(v)}" y="${H - B + 16}" text-anchor="middle">${short(v)}</text>`).join("");
    return svg(W, H, grid(yt, y, L, W - R) + across + dots +
      `<text class="axis-name" x="${(L + W - R) / 2}" y="${H - 6}" text-anchor="middle">${e(o.x || "")}</text><text class="axis-name" x="12" y="${(T + H - B) / 2}" text-anchor="middle" transform="rotate(-90 12 ${(T + H - B) / 2})">${e(o.y || "")}</text>`, o.title);
  }

  /* ------------------------------------------------------------- density -- */
  /* series: {name, cls, values}: a smoothed share of each set along one measure. */
  function density(series, o) {
    o = o || {};
    const live = series.filter(s => s.values.length > 1);
    if (!live.length) return empty(o.empty);
    const W = o.w || 560, H = o.h || 240, L = 20, R = 12, T = 14, B = 40;
    const max = Math.max(...live.flatMap(s => s.values)) * 1.1, steps = 90;
    const curves = live.map(s => {
      const n = s.values.length, mean = s.values.reduce((a, b) => a + b, 0) / n;
      const sd = Math.sqrt(s.values.reduce((a, b) => a + (b - mean) ** 2, 0) / n) || 1, bw = Math.max(2, 1.06 * sd * Math.pow(n, -.2));
      const d = [];
      for (let i = 0; i <= steps; i++) { const v = max * i / steps; d.push(s.values.reduce((a, p) => a + Math.exp(-.5 * ((v - p) / bw) ** 2), 0) / (n * bw * 2.5066)); }
      return Object.assign({ d, mid: s.values.slice().sort((a, b) => a - b)[Math.floor(n / 2)] }, s);
    });
    const top = Math.max(...curves.flatMap(c => c.d)), x = v => L + (W - L - R) * v / max, y = v => T + (H - T - B) * (1 - v / top);
    const body = curves.map(c => {
      const d = c.d.map((v, i) => `${i ? "L" : "M"}${x(max * i / steps).toFixed(1)} ${y(v).toFixed(1)}`).join("");
      return `<g${tip([c.name, c.values.length.toLocaleString("en-US") + " " + (o.count || "lines"), "Middle value: " + num(c.mid) + " " + (o.unit || "")])}><path class="${c.cls} area a-fade" d="${d}L${x(max)} ${y(0)}L${x(0)} ${y(0)}Z"/><path class="${c.cls} trace a-draw" pathLength="1" d="${d}"/></g>`;
    }).join("");
    const foot = ticks(max, 6).filter(v => v <= max).map(v => `<text class="tick" x="${x(v)}" y="${H - B + 16}" text-anchor="middle">${short(v)}</text>`).join("");
    return svg(W, H, `<line class="axis" x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}"/>` + body + foot + `<text class="axis-name" x="${W / 2}" y="${H - 6}" text-anchor="middle">${e(o.x || "")}</text>`, o.title);
  }

  /* ----------------------------------------------------------------- map -- */
  /* The game's own sea chart (web/chart.js). ports: {id, name, lon, lat, value, share, tip, pick, face} */
  function map(ports, o) {
    o = o || {};
    const xy = (lon, lat) => Chart.px(lon, lat).map(Number);
    const land = Chart.land.map(poly => `<path class="land" d="M${poly.map(p => xy(p[0], p[1]).join(" ")).join("L")}Z"/>`).join("");
    const top = Math.max(1, ...ports.map(p => p.value));
    const names = [];
    const marks = ports.slice().sort((a, b) => b.value - a.value).map((p, i) => {
      const [x, y] = xy(p.lon, p.lat), share = Math.sqrt(p.value / top);
      const r = p.face ? (p.value ? 20 + 18 * share : 15) : p.value ? 7 + 28 * share : 4;
      const mark = `<g class="mark${p.pick ? " pick" : ""}"${tip(p.tip, p.pick)}>${p.value ? `<circle class="pulse" cx="${x}" cy="${y}" r="${r}" style="--d:${i * 220}ms"/>` : ""}
        <circle class="bubble h${p.value ? p.level : 0} ring a-pop" ${delay(i, 70)} cx="${x}" cy="${y}" r="${r}"/>${p.face ? pic(p.face, x - r + 4, y - r + 4, 2 * r - 8, true) : ""}<circle class="hit" cx="${x}" cy="${y}" r="${Math.max(16, r)}"/></g>`;
      names.push(`<text class="port" x="${x}" y="${y + r + 15}" text-anchor="middle">${e(p.name)}${p.value ? " " + short(p.value) : ""}</text>`);
      return mark;
    }).join("") + names.join("");           // names last, so no bubble covers one
    return svg(1000, 650, `<clipPath id="dr-sea"><rect y="-20" width="1000" height="650" rx="10"/></clipPath><g clip-path="url(#dr-sea)"><rect class="sea" y="-20" width="1000" height="650"/>${land}</g>` + marks, o.title || "Bubble map of ports").replace('viewBox="0 0 1000 650"', 'viewBox="0 -20 1000 650"');
  }

  return { dial, columns, bars, waterfall, line, candles, donut, sunburst, sankey, heatmap, scatter, density, map, num, short, cut, empty, using };
})();
