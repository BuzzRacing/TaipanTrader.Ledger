/* A small QR code maker for short addresses: byte mode, error correction L, versions 1 to 5 (up to 106 bytes), which
   each hold one error-correction block. QR.matrix(text) gives rows of true (dark) and false; QR.svg(text) draws it. */
"use strict";

const QR = (() => {
  const SIZES = [null, [19, 7], [34, 10], [55, 15], [80, 20], [108, 26]];    // data codewords, correction codewords
  const FORMAT = 0x77C4;                                                      // level L with mask 0

  const EXP = [], LOG = [];
  for (let i = 0, x = 1; i < 255; i++) { EXP[i] = x; LOG[x] = i; x <<= 1; if (x & 256) x ^= 0x11D; }
  const mul = (a, b) => a && b ? EXP[(LOG[a] + LOG[b]) % 255] : 0;

  function correction(data, n) {
    let gen = [1];
    for (let i = 0; i < n; i++) {
      const next = new Array(gen.length + 1).fill(0);
      gen.forEach((c, j) => { next[j] ^= c; next[j + 1] ^= mul(c, EXP[i]); });
      gen = next;
    }
    const rem = data.concat(new Array(n).fill(0));
    for (let i = 0; i < data.length; i++) {
      const lead = rem[i];
      if (lead) gen.forEach((c, j) => { rem[i + j] ^= mul(c, lead); });
    }
    return rem.slice(data.length);
  }

  function codewords(text) {
    const bytes = Array.from(new TextEncoder().encode(text));
    const version = SIZES.findIndex(s => s && bytes.length <= s[0] - 2);
    if (version < 0) throw new Error("Too long for a QR code here: " + text);
    const [size, extra] = SIZES[version], bits = [];
    const push = (v, n) => { for (let i = n - 1; i >= 0; i--) bits.push((v >> i) & 1); };
    push(4, 4);                      // byte mode
    push(bytes.length, 8);
    bytes.forEach(b => push(b, 8));
    push(0, Math.min(4, size * 8 - bits.length));
    while (bits.length % 8) bits.push(0);
    const data = [];
    for (let i = 0; i < bits.length; i += 8) data.push(parseInt(bits.slice(i, i + 8).join(""), 2));
    for (let pad = 0xEC; data.length < size; pad ^= 0xEC ^ 0x11) data.push(pad);
    return { version, all: data.concat(correction(data, extra)) };
  }

  function matrix(text) {
    const { version, all } = codewords(text);
    const n = 17 + version * 4;
    const m = Array.from({ length: n }, () => new Array(n).fill(false));
    const fixed = Array.from({ length: n }, () => new Array(n).fill(false));
    const set = (x, y, dark) => { m[y][x] = !!dark; fixed[y][x] = true; };
    for (let i = 0; i < n; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }                 // timing
    [[3, 3], [n - 4, 3], [3, n - 4]].forEach(([cx, cy]) => {                                        // finders
      for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
        const x = cx + dx, y = cy + dy, d = Math.max(Math.abs(dx), Math.abs(dy));
        if (x >= 0 && x < n && y >= 0 && y < n) set(x, y, d !== 2 && d !== 4);
      }
    });
    if (version > 1) {                                                                              // alignment
      const c = n - 7;
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(c + dx, c + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
    }
    const bit = i => (FORMAT >> i) & 1;
    for (let i = 0; i <= 5; i++) set(8, i, bit(i));
    set(8, 7, bit(6)); set(8, 8, bit(7)); set(7, 8, bit(8));
    for (let i = 9; i < 15; i++) set(14 - i, 8, bit(i));
    for (let i = 0; i < 8; i++) set(n - 1 - i, 8, bit(i));
    for (let i = 8; i < 15; i++) set(8, n - 15 + i, bit(i));
    set(8, n - 8, true);
    let at = 0;
    for (let right = n - 1; right >= 1; right -= 2) {
      if (right === 6) right = 5;
      for (let v = 0; v < n; v++) for (let j = 0; j < 2; j++) {
        const x = right - j, y = ((right + 1) & 2) === 0 ? n - 1 - v : v;
        if (fixed[y][x]) continue;
        const dark = at < all.length * 8 && (all[at >> 3] >> (7 - (at & 7))) & 1;
        at++;
        m[y][x] = !!dark !== ((x + y) % 2 === 0);                                                   // mask 0
      }
    }
    return m;
  }

  function svg(text, label) {
    const m = matrix(text), n = m.length + 8;      // four clear modules all round
    const path = m.map((row, y) => row.map((dark, x) => dark ? `M${x + 4} ${y + 4}h1v1h-1z` : "").join("")).join("");
    return `<svg class="qr" viewBox="0 0 ${n} ${n}" role="img" aria-label="${label || "QR code"}" shape-rendering="crispEdges"><rect width="${n}" height="${n}" fill="#fff"/><path d="${path}" fill="#000"/></svg>`;
  }

  return { matrix, svg, correction };
})();
if (typeof module !== "undefined") module.exports = QR;
