const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require.resolve('../web/table.js'), 'utf8');
let now = 100000;
const context = vm.createContext({
  Date: {now: () => now},
  director: {paused: false, hidden: false, pausedAt: 95000},
  scene: {startedAt: 90000, voiceStarted: true},
  Voice: {muted: () => false, drop: () => {}}
});
vm.runInContext(source.slice(source.indexOf('function sceneElapsed()'), source.indexOf('const director =')), context);
vm.runInContext(source.slice(source.indexOf('director.canAdvance ='), source.indexOf('function sceneSound(')), context);
assert.equal(context.sceneElapsed(), 10000);
context.director.paused = true;
assert.equal(context.sceneElapsed(), 5000);
now += 300000;
assert.equal(context.sceneElapsed(), 5000, 'paused resizing must use the held presentation time');
context.stopNarration();
assert.equal(context.scene.voiceEndedAt, now, 'stopping a paused voice records completion even when callbacks ignore it');
context.director.paused = false;
for (const flags of [{quick:true}, {fast:true}]) {
  assert.equal(context.director.canAdvance({...flags, startedAt:now-4999, duration:5000}), false);
  assert.equal(context.director.canAdvance({...flags, startedAt:now-5000, duration:5000}), true);
}
const spokenQuick = {quick:true, startedAt:now-6000, duration:5000, voiceExpected:true, voiceStarted:true};
assert.equal(context.director.canAdvance(spokenQuick), false, 'spoken transitions do not cut off their line');
assert.equal(context.director.canAdvance({...spokenQuick, voiceEndedAt:now-901}), true);
const readableQuick = {quick:true, startedAt:now-5000, duration:5000, presentationText:'A'.repeat(120)};
assert.equal(context.director.canAdvance(readableQuick), false, 'long unvoiced transitions remain readable');
assert.equal(context.director.canAdvance({...readableQuick, startedAt:now-6400}), true);
const story = {startedAt:now-7000, duration:5000, voiceExpected:true, voiceStarted:true};
assert.equal(context.director.canAdvance(story), false, 'major stories wait for their audio');
assert.equal(context.director.canAdvance({...story, voiceEndedAt:now-901}), true);
assert.equal(context.director.canAdvance({...story, startedAt:now-28000}), true, 'stalled audio cannot hold a story forever');
console.log('Table presentation: configured holds, readable transitions, story audio, pause cancellation and frozen resize passed');
