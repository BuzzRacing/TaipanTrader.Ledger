/* The picture half of tests/cue_match_test.py (run that, not this). It loads the screens' own picking code
   (media.js, player.js, table.js, table-director.js, jail.js, promotion.js, mayor-commission.js) and asks, for
   every voice, whose picture each screen can put up while it plays. */
'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const data = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const read = f => fs.readFileSync('web/' + f, 'utf8');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
function slice(file, from, to) {
  const src = read(file), a = src.indexOf(from), b = src.indexOf(to, a + from.length);
  if (a < 0 || b < 0) throw new Error(`${file} changed: cannot find "${a < 0 ? from : to}". Update tests/cue_match_faces.cjs.`);
  return src.slice(a, b);
}

const ports = Object.keys(data.ports);
const tableArt = JSON.parse(read('assets/table/art.json'));
const ctx = {
  console, esc, document: { head: { appendChild() {} }, createElement: () => ({}), querySelectorAll: () => [] },
  window: { addEventListener() {} }, localStorage: { getItem: () => null, setItem() {}, removeItem() {} }, setInterval: () => 0,
  D: { ports: data.ports, graphics: {} }, S: { turn: 1, me: { port: ports[0] } }, VS: { cast: data.cast }, ui: {},
  Customs: { isOpen: () => false }, tableArt,
};
vm.createContext(ctx);
// table.js stageData's own choice of figure for a voiced scene
const figureSrc = slice('table.js', '  const heard = clips[0];', '  const peerArt =');
vm.runInContext(`globalThis.tableFigure = (who, mood, s, clips) => { ${figureSrc} return { face, art }; };`, ctx);
vm.runInContext(read('media.js') + '\nglobalThis.Media = Media;', ctx);
vm.runInContext(slice('player.js', 'const womanPick = {};', '/* Saved Captains') + '\nglobalThis.stageFace = stageFace;', ctx);
vm.runInContext(slice('table.js', 'function chooseArt(', 'function lineText(') + '\nglobalThis.chooseArt = chooseArt; globalThis.characterOf = characterOf;', ctx);
vm.runInContext(read('table-director.js') + '\nglobalThis.TableDirector = TableDirector;', ctx);
vm.runInContext(slice('jail.js', 'const clean = i =>', '/* One face as markup') + '\nglobalThis.jailDeck = faceDeck;', ctx);
vm.runInContext('globalThis.promoFace = (() => { ' + slice('promotion.js', 'function mayorItem(', '/* The picture behind') + ' return mayorItem; })();', ctx);
vm.runInContext('globalThis.callDeck = (() => { const shuffle = a => a.slice(); ' + slice('mayor-commission.js', 'function faceDeck(', 'function faceMarkup(') + ' return faceDeck; })();', ctx);
ctx.Media.setup(data.library);

/* ---- whose picture is this? ------------------------------------------------------------------------- */
const owners = new Map();
const own = (u, o) => { if (u && !owners.has(u)) owners.set(u, o); };
for (const [kind, subjects] of Object.entries(data.library.items))
  for (const [subject, list] of Object.entries(subjects))
    for (const i of list) {
      const role = kind === 'port' ? (i.r || []).map(r => r.split('_')[0]).find(r => ['mayor', 'shipmaster', 'keeper', 'taxlady'].includes(r)) : '';
      own(i.u, { kind, subject, role });
    }
for (const [cid, c] of Object.entries(data.cast)) { own(c.portrait, { kind: 'persona', subject: cid }); own(c.portrait_video, { kind: 'persona', subject: cid }); }
for (const [cid, moods] of Object.entries(tableArt.personas)) for (const f of Object.values(moods)) own('/assets/table/' + f, { kind: 'persona', subject: cid });
for (const [cid, f] of Object.entries(tableArt.battlePortraits || {})) own('/assets/table/' + f, { kind: 'persona', subject: cid });
own('/assets/table/' + tableArt.battleReckoningPortrait, { kind: 'persona', subject: 'bosun' });
own(tableArt.harbourClerk, { kind: 'persona', subject: 'gamemaster' });

const nameOf = cid => data.cast[cid]?.name || cid;
function verdict(url, speaker) {
  if (!url) return { ok: false, what: 'no picture at all' };
  const o = owners.get(url.replace(/&amp;/g, '&'));
  if (!o) return { ok: false, what: 'unknown picture ' + url };
  if (o.kind === 'persona') return o.subject === speaker ? { ok: true } : { ok: false, what: 'pictures of ' + nameOf(o.subject) };
  if (o.kind === 'port' && o.role) {
    if (speaker === `${o.role}_${o.subject}`) return { ok: true };
    return { ok: false, what: `the ${o.subject} ${o.role} (Ports library)` };
  }
  return { ok: false, what: `a ${o.kind} picture` };
}
const srcOf = html => (/\ssrc="([^"]*)"/.exec(html || '') || [])[1] || '';
const findings = new Map();
function report(screen, speaker, shown, where) {
  const key = [screen, speaker, shown].join('|');
  if (!findings.has(key)) findings.set(key, { screen, speaker, shown, where: new Set() });
  if (where) findings.get(key).where.add(where);
}

/* ---- the voices ------------------------------------------------------------------------------------- */
const heard = new Map();
for (const l of data.lines) {
  const who = l.who || l.default;
  if (!heard.has(who)) heard.set(who, { spoken: 0, figure: [], other: [] });
  const h = heard.get(who);
  if (l.who) h.spoken++; else (l.why === 'says a figure aloud' ? h.figure : h.other).push(l.key);
}
console.log(`\nCUE AUDIT   cast and library from: ${data.source}`);
console.log('\n1. Voices: lines that reach a speaker');
console.log('   speaker                    voiced   silent: figure   silent: other');
for (const who of ['mayor_manila', 'shipmaster_manila', 'comprador', 'banker', 'lender', 'narrator', 'bosun', 'taxlady', 'customs', 'thieves', 'crier']) {
  const h = heard.get(who) || { spoken: 0, figure: [], other: [] };
  console.log(`   ${nameOf(who).slice(0, 26).padEnd(26)} ${String(h.spoken).padStart(6)} ${String(h.figure.length).padStart(16)} ${String(h.other.length).padStart(15)}`);
}
for (const who of ['mayor_manila', 'shipmaster_manila']) {
  const h = heard.get(who);
  for (const [label, keys] of [['never voiced (figure)', h?.figure], ['never voiced (other)', h?.other]])
    if (keys?.length) console.log(`   ${who}, ${label}: ${keys.slice(0, 12).join(', ')}${keys.length > 12 ? ` and ${keys.length - 12} more` : ''}`);
}

/* ---- the Captain screen's speaker stage (deck.js Stage.talk) ----------------------------------------- */
const speakers = [...new Set(data.lines.filter(l => l.who).map(l => l.who))].filter(c => !/^(officer|warden|teller|legend|mayor|shipmaster)_/.test(c))
  .concat(Object.keys(data.cast).filter(c => /^(officer|warden|mayor|shipmaster)_/.test(c)));
let checks = 0;
for (const cid of speakers) for (const port of ports) {
  const local = /^(officer|warden|mayor|shipmaster)_(.+)$/.exec(cid);
  if (local && local[2] !== port) continue;
  for (let turn = 1; turn <= 40; turn++) {
    ctx.S = { turn: turn * 100 + ports.indexOf(port), me: { port } };
    const html = ctx.stageFace(cid) || ctx.Media.speaker(cid, 'stg-img', '');
    const url = srcOf(html) || data.cast[cid]?.portrait || '';
    const v = verdict(url, cid);
    checks++;
    if (!v.ok) report('Captain screen stage', cid, v.what, data.ports[port].name);
    // the floating speaker card (voice.js: harbor board, and screens with no stage)
    const card = verdict(srcOf(ctx.Media.speaker(cid, 'sp-art', '')) || data.cast[cid]?.portrait || '', cid);
    checks++;
    if (!card.ok) report('Speaker card', cid, card.what, data.ports[port].name);
  }
}

/* ---- full-screen stories that speak over their own pictures ------------------------------------------ */
for (const port of ports) {
  const story = (screen, speaker, items) => items.filter(Boolean).forEach(i => {
    checks++;
    const v = verdict(i.u, speaker);
    if (!v.ok) report(screen, speaker, v.what, data.ports[port].name);
  });
  const mayor = 'mayor_' + port;
  const jail = ctx.jailDeck(mayor, port, 'caught', 0);
  if (!jail.length) report('Arrest story (jail.js)', mayor, 'no picture at all', data.ports[port].name);
  story('Arrest story (jail.js)', mayor, jail);
  story('Promotion ceremony', mayor, [ctx.promoFace(port, 'merchant')]);
  story("Mayor's Commission", mayor, ctx.callDeck(port));
}

/* ---- the Table (table-director.js picks the scene, table.js the figure) ------------------------------ */
const clipsOf = s => s.kind === 'promotion' ? (s.voice?.promotion || []).filter(Boolean) : (s.clips || []).filter(Boolean);
const tried = new Map();
const first = data.events[0];
for (const e of data.events) {
  const director = new ctx.TableDirector(() => {});
  director.cursor = 0;
  const scenes = [];
  director.enqueue = (key, beats) => beats.forEach((b, i) => scenes.push({ ...b, key: key + ':' + i, sequence: key }));
  director.ingest({ game_id: null, state: { turn: e.turn, news: [] }, focus: { id: first.pid, port: e.port }, events: [e] });
  for (const s of scenes) {
    const clip = clipsOf(s)[0];
    if (!clip || s.kind === 'port-visit') continue;
    const who = ctx.characterOf(s);
    const { face, art } = ctx.tableFigure(who, s.mood || 'speaking', s, clipsOf(s));
    const url = art?.u || data.cast[face]?.portrait || '';
    const speaker = clip.v || clip.c;
    const v = verdict(url, speaker);
    checks++;
    const label = `Table, ${s.kind === 'trade' ? s.type : s.kind}`;
    tried.set(label, speaker);
    if (!v.ok) report(label, speaker, who !== clip.c ? 'pictures of ' + nameOf(who) : v.what, data.ports[s.port]?.name);
  }
}

/* ---- the answer -------------------------------------------------------------------------------------- */
console.log(`\n2. Table scenes with a voice that were played: ${[...tried].map(([k, v]) => `${k.slice(7)} (${v})`).sort().join(', ')}`);
const all = [...findings.values()];
console.log(`\n3. Port women not heard in their own port (${data.unheard.length})`);
data.unheard.forEach(x => console.log('   ' + x));
console.log(`\n4. WRONG PERSON on screen (${all.length})`);
all.sort((a, b) => a.screen.localeCompare(b.screen) || a.speaker.localeCompare(b.speaker)).forEach(f =>
  console.log(`   ${f.screen}: voice ${nameOf(f.speaker)} -> shows ${f.shown}  [${f.where.size} port${f.where.size === 1 ? '' : 's'}]`));
console.log(`\n${checks} picture checks, ${all.length} mismatches, ${data.unheard.length} voices missing.`);
process.exitCode = all.length || data.unheard.length ? 1 : 0;
