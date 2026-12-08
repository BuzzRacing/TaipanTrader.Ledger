"use strict";
// The Harbor Activity page's own figures (web/harbor-activity.js). Run: node tests/harbor_activity_page_test.cjs
const assert = require("node:assert/strict");
const {toneOf, compare, periods, campaigns, curveAt, rise, weekdayOf, sittingsAt, backstagePick} = require("../web/harbor-activity.js");

const days = count => Array.from({length: count}, (_, index) => ({date: `d${index}`}));
assert.equal(periods(days(20), "all").before, null);
assert.equal(periods(days(20), "all").days.length, 20);
assert.equal(periods(days(14), "7").before.length, 7);
assert.equal(periods(days(14), "7").days[0].date, "d7");
// A period before that is shorter than the one shown is no comparison at all.
assert.equal(periods(days(10), "7").before, null);
assert.equal(periods(days(15), "14").before, null);
assert.equal(periods(days(1), "7").before, null);
assert.equal(periods(days(1), "7").days.length, 1);
assert.equal(compare(112, 100).text, "up 12%");

// Voyages are compared within one campaign length; a length with a single line has nothing to compare.
const curve = {m: [1, 2, 4], w: [10, 20, 40], s: [1, 1, 2], p: [5, 9, 30]};
const fleet = [{years: 10, curve, picks: ["latest"], id: "a"}, {years: 5, curve, picks: ["latest", "best"]}, {years: 10, curve, picks: ["typical"], id: "b"},
  {years: 10}, {years: null}, {years: 20, curve, picks: ["latest"]}, {years: 10, curve, picks: ["worst"], id: "c"}];
const groups = campaigns(fleet);
assert.deepEqual(groups.map(group => [group.years, group.all.length, group.lines.length]), [[5, 1, 1], [10, 4, 3], [20, 1, 1]]);
// Drawn latest, best, worst, then typical, each in its own tone.
assert.deepEqual(groups[1].lines.map(voyage => voyage.id), ["a", "c", "b"]);
assert.deepEqual(groups[1].lines.map(toneOf), [1, 3, 4]);
// A line holds its last value between records and stops where the voyage stopped.
assert.equal(curveAt(curve, "w", 3), 20);
assert.equal(curveAt(curve, "w", 4), 40);
assert.equal(curveAt(curve, "w", 5), null);
assert.equal(curveAt({m: [3], w: [7]}, "w", 2), null);
// Net worth climbs on a compressing scale so a late fortune does not flatten the early years.
assert.equal(rise(1000, 100, 10000, true), 0.5);
assert.equal(rise(5, 0, 10, false), 0.5);
assert.equal(rise(-50, 100, 10000, true), 0);
assert.equal(rise(3, 3, 3, false), 1);
// A day's sittings, and the sittings at the table in one hour of the week, past midnight included.
assert.equal(weekdayOf("2026-12-07"), 0);
const week = [{date: "2026-12-07", ss: [{b: 23 * 3600 + 1800, l: 3600, a: 9}, {b: 3600, l: 60, a: 2}]}, {date: "2026-12-08", ss: [{b: 18 * 3600, l: 600, a: 4}]}];
assert.deepEqual(sittingsAt(week).map(s => s.a), [2, 9, 4]);
assert.deepEqual(sittingsAt(week, 0, 23).map(s => s.a), [9]);
assert.deepEqual(sittingsAt(week, 1, 0).map(s => s.a), [9]);
assert.deepEqual(sittingsAt(week, 1, 18).map(s => s.a), [4]);
assert.deepEqual(sittingsAt(week, 1, 19), []);

// Backstage pictures come in matched pairs: the same moment and seed, one clean and one not. The switch shows
// the other half of the pair on screen, and a clip made from a still stands in for it.
const shot = (id, moment, sd, nsfw, extra) => Object.assign({id, t: "image", u: `/${id}.webp`, g: ["backstage", "stats", `backstage-${moment}`], sd}, nsfw ? {nsfw: true} : {}, extra);
const tilly = [shot("c1", "ready", 11, false), shot("n1", "ready", 11, true), shot("c2", "off", 22, false), shot("n2", "off", 22, true)];
const first = () => 0, last = () => 0.99;
assert.equal(backstagePick(tilly, false, undefined, first).item.id, "c1");
assert.equal(backstagePick(tilly, false, undefined, last).item.id, "c2");
assert.equal(backstagePick(tilly, true, undefined, last).item.id, "n2");
const shown = backstagePick(tilly, false, undefined, last);
assert.equal(backstagePick(tilly, true, shown.key, first).item.id, "n2", "the switch keeps the moment on screen");
assert.equal(backstagePick(tilly, false, "gone:1", first).item.id, "c1", "a pair no longer there gives way to another");
assert.equal(backstagePick([], true), null);
assert.equal(backstagePick(tilly.filter(item => !item.nsfw), true, undefined, first).item.id, "c1", "no bare half yet: the clean one");
assert.equal(backstagePick(tilly.filter(item => item.nsfw), false), null, "a clean screen never shows a bare half");
// A clip is found through the still it was made from, so the two clips of a pair swap like the stills do.
const clips = [...tilly, {id: "vc", t: "video", u: "/vc.mp4", po: "/c1.webp", g: ["backstage"]}, {id: "vn", t: "video", u: "/vn.mp4", po: "/n1.webp", g: ["backstage"], nsfw: true}];
const playing = backstagePick(clips, false, undefined, first);
assert.equal(playing.item.id, "vc");
assert.equal(backstagePick(clips, true, playing.key, last).item.id, "vn");
assert.equal(backstagePick(clips, true, shown.key, first).item.id, "n2", "a pair with no clip shows its still");
console.log("harbor activity page checks passed");
