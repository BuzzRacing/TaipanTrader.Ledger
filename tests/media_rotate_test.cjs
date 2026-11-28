// A persona's profile picture rotates through all her stills and clips; an emotion still takes the clip first.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const context = { console, Image: class {}, setInterval: () => 0, window: { addEventListener: () => {} },
  localStorage: { getItem: () => null }, document: { querySelectorAll: () => [], createElement: () => ({}), head: { appendChild: () => {} } } };
vm.createContext(context);
vm.runInContext(fs.readFileSync('web/media.js', 'utf8') + '\nglobalThis.M = Media;', context);
const M = context.M;
const item = (id, t, r) => ({ id, t, r, g: [], u: '/' + id, w: 3 });
M.setup({ items: { persona: { eve: [item('a', 'image', ['portrait']), item('b', 'image', ['portrait']), item('c', 'video', ['portrait']),
  item('d', 'image', ['angry']), item('e', 'video', ['angry'])] } }, rules: { defaults: { persona: { mode: 'random', seconds: 7 } }, subjects: {} } });

const drawn = (role, opts) => new Set(Array.from({ length: 300 }, () => M.choose('persona', 'eve', role, Object.assign({ fresh: true }, opts)).id));
assert.deepEqual([...drawn('portrait', { video: true, slot: 'p' })].sort(), ['a', 'b', 'c'], 'profile: stills and the clip');
assert.deepEqual([...drawn('', { video: true, slot: 'q' })].sort(), ['a', 'b', 'c', 'd', 'e'], 'no role: everything');
assert.deepEqual([...drawn('portrait', { video: true, mode: 'fixed', slot: 'f' })].sort(), ['a', 'b', 'c'], 'a fixed profile slot rotates too');
assert.deepEqual([...drawn('angry', { video: true, strict: true, slot: 'm' })], ['e'], 'an emotion: her clip for it');
assert.deepEqual([...drawn('angry', { slot: 'n' })], ['d'], 'an emotion without clips: its still');
const list = M.items('persona', 'eve', '', true);
const faces = opts => new Set(Array.from({ length: 300 }, () => M.pickFace(list, 'eve', opts).id));
assert.equal(faces({ profile: true }).size, 5, 'a story face for her profile takes turns');
assert.deepEqual([...faces({})].sort(), ['c', 'e'], 'a story face otherwise keeps to clips');
console.log('Persona rotation: profile pictures take turns, emotions keep their clips');
