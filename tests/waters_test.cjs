/* The shared difficulty-level mark (web/waters.js, 9 Dec 2026). Run: node tests/waters_test.cjs */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const ctx = {};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync('web/waters.js', 'utf8') + '\nglobalThis.W = Waters;', ctx);
const W = ctx.W;

assert.ok(W.icon('easy').startsWith('<svg'), 'icon is inline SVG');
assert.notEqual(W.icon('easy'), W.icon('hard'), 'each level has its own sign');

const chip = W.chip('hard', 'Typhoon');
assert.match(chip, /waters-chip/);
assert.match(chip, /waters-hard/);
assert.match(chip, /Typhoon/);

const mark = W.mark('easy', 'Calm waters');
assert.match(mark, /waters-mark/);
assert.match(mark, /waters-easy/);
assert.match(mark, /Calm waters/);

assert.match(W.chip('bogus', 'X'), /waters-normal/, 'an unknown key falls back to Trade winds');
assert.match(W.chip('hard', '<b>'), /&lt;b&gt;/, 'names are escaped');
assert.deepEqual([...W.KEYS], ['easy', 'normal', 'hard']);
console.log('OK: waters mark checks passed');
