const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const values = {};
const wall = { style: {
  setProperty(k, v) { values[k] = v; },
  removeProperty(k) { delete values[k]; }
}};
const context = vm.createContext({
  window: { matchMedia: () => ({ addEventListener() {} }) },
  document: { body: { dataset: { keeper: 'game' } }, getElementById: () => wall },
});
vm.runInContext(fs.readFileSync('web/office.js', 'utf8'), context);
const apply = items => { context.lib = { items }; vm.runInContext('OF.useWallpapers(lib)', context); };
const picture = (id, more = {}) => ({ id, kind: 'scene', subject: 'admin_game', type: 'image',
  enabled: true, roles: ['background'], tags: ['admin-wallpaper', 'admin-game'],
  url: '/media/scene/admin_game/' + id + '.webp', ...more });
apply([picture('first'), picture('chosen', { primary: true }), picture('wrong', { subject: 'admin_rules', primary: true })]);
assert.match(values['--keeper-art'], /chosen.webp/);
apply([picture('off', { enabled: false }), picture('missing', { missing: true }),
  picture('adult', { nsfw: true }), picture('untagged', { tags: [] }),
  picture('clip', { type: 'video' }), picture('wrong-tag', { tags: ['admin-wallpaper', 'admin-log'] })]);
assert.equal(values['--keeper-art'], undefined);
apply([picture('fallback')]);
assert.match(values['--keeper-art'], /fallback.webp/);
context.document.body.dataset.keeper = 'rules';
apply([picture('game'), picture('rules', { subject: 'admin_rules', tags: ['admin-wallpaper', 'admin-rules'] })]);
assert.match(values['--keeper-art'], /rules.webp/);
apply([picture('unsafe', { subject: 'admin_rules', tags: ['admin-wallpaper', 'admin-rules'], url: 'https://example.com/a.webp' })]);
assert.equal(values['--keeper-art'], undefined);
console.log('OK: admin wallpaper locations, primary picks, eligibility and fallback');
