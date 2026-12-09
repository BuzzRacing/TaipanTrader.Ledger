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

// A feeling counts as a role or a tag (28 Nov 2026); other roles are matched as roles alone.
M.setup({ items: { persona: { amy: [Object.assign(item('r', 'image', ['sly']), {}), Object.assign(item('t', 'image', ['idle']), { g: ['Hungry'] }),
  Object.assign(item('w', 'image', ['idle']), { g: ['speaking', 'wallpaper'] }), item('i', 'image', ['idle']), Object.assign(item('s', 'image', ['speaking']), { g: [] })] } },
  rules: { defaults: { persona: { mode: 'random', seconds: 7 } }, subjects: {} } });
const ids = role => M.items('persona', 'amy', role).map(i => i.id).sort().join();
assert.equal(ids('hungry'), 't', 'a feeling carried only as a tag');
assert.equal(ids('sly'), 'r', 'a feeling carried as a role');
assert.equal(ids('speaking'), 's', 'speaking is a role, not a feeling');
assert.equal(M.has('persona', 'amy', 'hungry', { strict: true }), true);
assert.equal(M.choose('persona', 'amy', 'hungry', { strict: true, slot: 'h' }).id, 't');
console.log('Feelings: found by role or tag');

// A port's Mayor reading a line: a plain line rotates through stills and clips, a mood line takes its clip.
M.setup({ items: { port: { macau: [item('m1', 'image', ['mayor']), item('m2', 'video', ['mayor']), item('m3', 'video', ['mayor', 'angry'])] } },
  rules: { defaults: { persona: { mode: 'random', seconds: 7 } }, subjects: {} } });
const spoke = mood => new Set(Array.from({ length: 300 }, () => /data-mid="(\w+)"/.exec(M.speaker('mayor_macau', '', mood))[1]));
assert.deepEqual([...spoke('')].sort(), ['m1', 'm2', 'm3'], 'a plain line: all her pictures take turns');
assert.deepEqual([...spoke('angry')], ['m3'], 'a mood line: her clip for it');
console.log('Port women: plain lines rotate, moods keep their clips');

// A Fixed kind with a video chance (Captains on Registration, 8 Dec 2026): a clip shows wherever there is one,
// starred or not; a subject with no clip keeps its starred still, and no video chance keeps the starred item.
const caps = { ann: [Object.assign(item('a1', 'image', ['portrait']), { p: true }), item('a2', 'video', ['portrait']), item('a3', 'video', ['portrait'])],
  bea: [item('b1', 'image', ['portrait']), Object.assign(item('b2', 'video', ['portrait']), { p: true })],
  cat: [item('c1', 'image', ['portrait']), Object.assign(item('c2', 'image', ['portrait']), { p: true })] };
const fixedRule = chance => ({ defaults: { captain: { mode: 'fixed', seconds: 16, video_chance: chance } }, subjects: {} });
const shown = who => /data-mid="(\w+)"/.exec(M.html('captain', who, '', '', ''))[1];
M.setup({ items: { captain: caps }, rules: fixedRule(100) });
assert.equal(shown('ann'), 'a2', 'a starred still gives way to her clip');
assert.equal(shown('ann'), 'a2', 'and the same clip every time');
assert.equal(shown('bea'), 'b2', 'a starred clip stays');
assert.equal(shown('cat'), 'c2', 'no clip: the starred still');
M.setup({ items: { captain: caps }, rules: fixedRule(0) });
assert.equal(shown('ann'), 'a1', 'no video chance: the starred still');
assert.equal(M.choose('captain', 'bea', '', { video: true }).id, 'b2', 'a slot asking for clips itself keeps the starred item');
console.log('Fixed kinds: a video chance puts the clip first');

// Backstage pictures (8 Dec 2026) are Harbor Activity's alone: no other request finds them, whatever it asks for.
M.setup({ items: { persona: { tilly: [item('p1', 'image', []), Object.assign(item('k1', 'image', []), { g: ['backstage', 'stats', 'backstage-off'] }),
  Object.assign(item('k2', 'video', []), { g: ['Backstage'] })] } }, rules: { defaults: { persona: { mode: 'random', seconds: 7 } }, subjects: {} } });
assert.equal(M.items('persona', 'tilly', '', true).map(i => i.id).join(), 'p1', 'an ordinary request leaves them out');
assert.equal(M.items('persona', 'tilly', 'idle', true).map(i => i.id).join(), 'p1', 'so does a request for a role');
assert.equal(M.items('persona', 'tilly', '', true, 'backstage').map(i => i.id).join(), 'k1,k2', 'the backstage slot gets only them');
assert.equal(new Set(Array.from({ length: 200 }, () => /data-mid="(\w+)"/.exec(M.speaker('tilly', '', ''))[1])).size, 1, 'a speaker never shows one');
console.log('Backstage: kept to its own slot');
