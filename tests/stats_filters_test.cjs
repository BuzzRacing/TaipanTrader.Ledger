/* The Tally Book's length and waters filters (web/tally-filters.js, 9 Dec 2026). Run: node tests/stats_filters_test.cjs */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const session = {};
const ctx = { sessionStorage: { getItem: k => session[k] ?? null, setItem(k, v) { session[k] = String(v); }, removeItem(k) { delete session[k]; } } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync('web/waters.js', 'utf8') + '\n' + fs.readFileSync('web/tally-filters.js', 'utf8') +
  '\nglobalThis.TF = TallyFilters;', ctx);
const TF = ctx.TF;
const t = (k, v = {}) => k + (Object.keys(v).length ? '|' + Object.values(v).join('|') : '');

const all = [{ years: 10, difficulty: 'normal' }, { years: 10, difficulty: 'normal' }, { years: 10, difficulty: 'normal' },
  { years: 10, difficulty: 'hard' }, { years: 5, difficulty: 'easy' }];
const f = TF.load();
assert.deepEqual({ ...f }, { years: null, level: null }, 'no filter at first');

let bar = TF.bar({ lengths: [5, 10, 20, 50], all, f, t });
assert.equal((bar.match(/data-act="f_years"/g) || []).length, 5, 'All plus one per game length');
assert.equal((bar.match(/data-act="f_level"/g) || []).length, 4, 'All plus one per level');
assert(/data-act="f_years" data-v="10"[^>]*>[^]*?<small>4<\/small>/.test(bar), '10 years counts its four games');
assert(/data-act="f_level" data-v="normal"[^>]*>[^]*?<small>3<\/small>/.test(bar), 'Trade counts its three games');
assert(/data-act="f_level" data-v="easy"[^>]*>[^]*?<small>1<\/small>/.test(bar));
assert(bar.includes('waters-chip waters-hard'), 'levels use the level chip');

TF.set(f, 'years', '10');
TF.set(f, 'level', 'hard');
assert.deepEqual({ ...TF.params(f) }, { years: 10, level: 'hard' }, 'both filters go to the server');
bar = TF.bar({ lengths: [5, 10, 20, 50], all, f, t });
assert(/data-act="f_years" data-v="10" aria-pressed="true"/.test(bar));
assert(/data-act="f_level" data-v="hard" aria-pressed="true"/.test(bar));
assert.deepEqual({ ...TF.load() }, { years: 10, level: 'hard' }, 'kept for the session');

TF.set(f, 'level', 'bogus');
assert.equal(f.level, null, 'an unknown level clears the filter');
TF.set(f, 'years', '');
assert.deepEqual({ ...TF.params(f) }, {}, 'All sends nothing');

assert(TF.active({ years: 10, level: null }) && !TF.active({ years: null, level: null }));
assert.equal(TF.summary(1, t), 'st.f.in_view_one');
assert.equal(TF.summary(3, t), 'st.f.in_view|3');
assert.equal(TF.empty(t).includes('st.f.none'), true, 'an empty result says so');
console.log('OK: tally filter checks passed');
