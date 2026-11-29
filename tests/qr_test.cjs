/* web/qr.js: checked against published values, and by reading its own symbols back. */
"use strict";
const assert = require("assert");
const QR = require("../web/qr.js");

// The standard worked example: "HELLO WORLD", version 1-M, ten correction codewords.
assert.deepStrictEqual(QR.correction([32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17], 10),
  [196, 35, 39, 119, 235, 215, 231, 226, 93, 23]);

function read(m) {
  const n = m.length, version = (n - 17) / 4;
  const fixed = (x, y) => x === 6 || y === 6 || (x <= 8 && y <= 8) || (x >= n - 8 && y <= 8) || (x <= 8 && y >= n - 8) ||
    (version > 1 && Math.abs(x - (n - 7)) <= 2 && Math.abs(y - (n - 7)) <= 2);
  const bits = [];
  for (let right = n - 1; right >= 1; right -= 2) {
    if (right === 6) right = 5;
    for (let v = 0; v < n; v++) for (let j = 0; j < 2; j++) {
      const x = right - j, y = ((right + 1) & 2) === 0 ? n - 1 - v : v;
      if (!fixed(x, y)) bits.push(Number(m[y][x] !== ((x + y) % 2 === 0)));
    }
  }
  const byte = i => parseInt(bits.slice(i, i + 8).join(""), 2);
  assert.strictEqual(parseInt(bits.slice(0, 4).join(""), 2), 4, "byte mode");
  const length = parseInt(bits.slice(4, 12).join(""), 2);
  return new TextDecoder().decode(Uint8Array.from({ length }, (_, i) => byte(12 + i * 8)));
}

for (const text of ["http://crimson.ledger", "http://192.168.1.69:8765/board", "x".repeat(17), "y".repeat(53), "z".repeat(106)]) {
  const m = QR.matrix(text);
  assert.strictEqual(m.length, m[0].length);
  assert.strictEqual(read(m), text);
  // both copies of the format bits say level L, mask 0
  const n = m.length, one = [];
  for (let i = 0; i < 8; i++) one.push(Number(m[8][n - 1 - i]));
  for (let i = 8; i < 15; i++) one.push(Number(m[n - 15 + i][8]));
  assert.strictEqual(one.reverse().join(""), "111011111000100");
}
assert.throws(() => QR.matrix("q".repeat(107)));
console.log("qr_test: ok");
