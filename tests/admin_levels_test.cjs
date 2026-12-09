/* The Web Admin's level cards (web/admin-levels.js, 9 Dec 2026). Run: node tests/admin_levels_test.cjs */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const ctx = {};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync('web/waters.js', 'utf8') + '\n' + fs.readFileSync('web/admin-levels.js', 'utf8') +
  '\nglobalThis.W = Waters; globalThis.AL = AdminLevels;', ctx);

const cols = [['name', 'Name', 'text'], ['pirates', 'Pirate attacks', 'num'], ['storms', 'Storms', 'num'],
  ['interest', 'Loan interest', 'num'], ['start_cash', 'Starting silver', 'num'], ['seizure', 'Customs seizures', 'num'],
  ['jail', 'Jail', 'num'], ['customs_view', 'Port Authority odds shown', 'select'], ['battle_view', 'Sea battle odds shown', 'select'],
  ['start_debt', 'Starting debt', 'num'], ['spread', 'Trading gap', 'num'], ['purse', "Dealers' purse", 'num'],
  ['swings', 'Price swings', 'num'], ['shocks', 'Market shocks', 'num']].map(([key, label, type]) => ({ key, label, type }));
const tb = { path: 'difficulty.presets', title: 'Difficulty levels', columns: cols, fixed_keys: ['easy', 'normal', 'hard'] };
const level = (name, n) => Object.fromEntries(cols.map(c => [c.key, c.key === 'name' ? name : c.type === 'select' ? 'bar' : n]));
const defaults = { easy: level('Calm waters', 0.6), normal: level('Trade winds', 1), hard: level('Typhoon season', 1.4) };
const rows = JSON.parse(JSON.stringify(defaults));
rows.hard.pirates = 1.5;
const control = (c, v, attrs) => `<input ${attrs} value="${v}">`;

const html = ctx.AL.html({ tb, rows, defaults, control });
assert.equal((html.match(/class="lv-card /g) || []).length, 3, 'one card per level');
assert(!/data-del=|data-add=/.test(html), 'no Add or Remove controls');
assert(html.includes('data-reset="difficulty.presets.hard"'), 'each card restores only its own level');
assert(html.includes('data-reset="difficulty.presets.easy"'));
assert((html.match(/lv-dial changed/g) || []).length === 1, 'only the edited dial is marked');
assert(/lv-dial changed[^]*?data-r="hard" data-c="pirates"/.test(html), 'the marked dial is Typhoon pirates');
assert(html.includes('Pirate attacks (shipped 1.4)'), 'the footer names the changed dial and its shipped value');
assert(html.includes('At sea') && html.includes('Money &amp; markets'), 'dials grouped');
cols.filter(c => c.key !== 'name').forEach(c => assert(html.includes(`data-c="${c.key}"`), 'every dial is on the card: ' + c.key));

const running = ctx.AL.html({ tb, rows, defaults, control, game: { key: 'hard', name: 'Typhoon season', dials: { pirates: 1.4, start_debt: 1.5 } } });
assert(running.includes('waters-mark waters-hard'), 'the running game\'s level is shown');
assert(/<details[^]*Numbers as started[^]*Pirate attacks[^]*1\.4/.test(running), 'the frozen numbers are listed');
assert(!ctx.AL.html({ tb, rows, defaults, control, game: { key: 'normal', name: 'Trade winds', dials: null } }).includes('<details'),
  'a game in the lobby has no frozen numbers yet');
console.log('OK: admin level cards checks passed');
