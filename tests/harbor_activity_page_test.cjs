"use strict";
// The Harbor Activity page's own figures (web/harbor-activity.js). Run: node tests/harbor_activity_page_test.cjs
const assert = require("node:assert/strict");
const {toneOf, compare, periods, voyageLanes, campaigns, curveAt, rise, weekdayOf, sittingsAt, backstagePick,
  sliceDays, filteredPeriods, lengthBand, filterChips, dragRange, extendRange, mediaSeen, rankMedia, mediaMoves,
  areaIndex, areaFlow, nextAfter, counterCount, leadArea, hourCounts} = require("../web/harbor-activity.js");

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
// A whole row (weekday, any hour) or column (hour, any weekday) of the Harbor Clock.
assert.deepEqual(sittingsAt(week, 1, null).map(s => s.a), [9, 4]);
assert.deepEqual(sittingsAt(week, 0, null).map(s => s.a), [2, 9]);
assert.deepEqual(sittingsAt(week, null, 0).map(s => s.a), [9]);
assert.deepEqual(sittingsAt(week, null, 1).map(s => s.a), [2]);
// Voyages under days that skip some dates (a weekday filter): a voyage between two shown days has no bar.
const lanes = voyageLanes([{start: "2026-12-01", end: "2026-12-03", finished: true}, {start: "2026-12-05", end: "2026-12-06", finished: true},
  {start: "2026-11-20", end: "2026-12-20", finished: false}], ["2026-11-27", "2026-12-04", "2026-12-11"]);
assert.deepEqual(lanes.map(lane => [lane.from, lane.to]), [[0, 2]]);
const together = voyageLanes([{start: "2026-12-01", end: "2026-12-02"}, {start: "2026-12-02", end: "2026-12-04"}, {start: "2026-11-01", end: "2026-12-01"}],
  ["2026-12-01", "2026-12-02", "2026-12-03"]);
assert.deepEqual(together.map(lane => [lane.from, lane.to, lane.lane]), [[0, 0, 0], [0, 1, 1], [1, 2, 0]]);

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

// Slicing the days by dates, weekday and hour of the day, for the click-to-filter on /stats.
const row = (date, extra = {}) => ({date, a: 3, r: 1, t: 90, s: 2, shown: 2, heard: 1, h: Array(24).fill(0),
  c: [3,0,0,0,0,0], d: [2,0,0,0], at: {buy: 3}, rt: {buy: 1}, sp: {}, mv: {}, sl: [30, 60],
  ss: [{b: 10 * 3600 + 5, l: 30, a: 1}, {b: 22 * 3600, l: 2000, a: 2}],
  hx: {"10": {a: 1, t: 30, at: {buy: 1}}, "22": {a: 2, r: 1, t: 60, at: {buy: 2}, rt: {buy: 1}}}, ...extra});
const fri = "2026-12-04", sat = "2026-12-05";
assert.deepEqual(sliceDays([row(fri), row(sat)], {weekday: 4}).map(d => d.date), [fri]);
assert.deepEqual(sliceDays([row(fri), row(sat)], {from: sat}).map(d => d.date), [sat]);
const ten = sliceDays([row(fri)], {hour: 10})[0];
assert.equal(ten.a, 1); assert.equal(ten.r, 0); assert.equal(ten.t, 30);
assert.equal(ten.h[10], 1); assert.equal(ten.h.reduce((x, y) => x + y), 1);
assert.deepEqual(ten.ss.map(s => s.a), [1]); assert.deepEqual(ten.sl, [30]); assert.equal(ten.s, 1);
assert.deepEqual(ten.d, [1, 0, 0, 0]);
const empty = sliceDays([row(fri)], {hour: 4})[0];          // Review Focus 3
assert.equal(empty.a, 0); assert.deepEqual(empty.ss, []); assert.deepEqual(empty.at, {}); assert.deepEqual(empty.c, [0,0,0,0,0,0]);
assert.equal(lengthBand(299), 0); assert.equal(lengthBand(300), 1); assert.equal(lengthBand(1800), 3);
const all = ["2026-12-01","2026-12-02","2026-12-03","2026-12-04","2026-12-05"].map(d => row(d));
const p = filteredPeriods(all, "all", {from: "2026-12-04", to: "2026-12-05"});
assert.deepEqual(p.before.map(d => d.date), ["2026-12-02", "2026-12-03"]);
assert.equal(filteredPeriods(all, "all", {from: "2026-12-01", to: "2026-12-02"}).before, null);
// The comparison's length in calendar days, as built: the picked dates, else the preset; none for every record.
assert.equal(p.span, 2);
assert.equal(filteredPeriods(all, "all", {from: "2026-12-03", to: "2026-12-03", weekday: 3}).span, 1);
assert.equal(filteredPeriods(all, "7", {hour: 10}).span, 7);
assert.equal(filteredPeriods(all, "all", {weekday: 4}).span, null);
// A weekday with no day in the run before leaves nothing to compare with, not an empty comparison.
const noFriday = filteredPeriods(all, "all", {from: "2026-12-04", to: "2026-12-05", weekday: 4});
assert.equal(noFriday.before, null);
assert.equal(noFriday.span, 2);
// The weekday and hour cut the run before the same way as the dates picked.
const wednesday = filteredPeriods(all, "all", {from: "2026-12-04", to: "2026-12-05", weekday: 2, hour: 10});
assert.deepEqual(wednesday.before.map(d => d.date), ["2026-12-02"]);
assert.equal(wednesday.before[0].a, 1); assert.equal(wednesday.before[0].s, 1); assert.equal(wednesday.before[0].h[22], 0);
assert.equal(all[0].hx["10"].a, 1);                         // input untouched

// The filter bar's chips, in the order dates, weekday, hour.
const chipTexts = filter => filterChips(filter).map(chip => chip.text);
assert.deepEqual(chipTexts({from: "2026-12-02", to: "2026-12-05", weekday: 4, hour: 10}), ["Dec 2–5", "Fridays", "10 AM"]);
assert.deepEqual(filterChips({from: "2026-12-02", to: "2026-12-05", weekday: 4, hour: 10}).map(chip => chip.key), ["dates", "weekday", "hour"]);
assert.deepEqual(chipTexts({from: "2026-12-04", to: "2026-12-04"}), ["Dec 4"]);
assert.deepEqual(chipTexts({from: "2026-11-30", to: "2026-12-02"}), ["Nov 30 – Dec 2"]);
assert.deepEqual(chipTexts({from: null, to: null, weekday: 6, hour: 0}), ["Sundays", "12 AM"]);
assert.deepEqual(chipTexts({from: null, to: null, weekday: null, hour: 12}), ["12 PM"]);
assert.deepEqual(chipTexts({from: null, to: null, weekday: null, hour: null}), []);

// Dates chosen on the activity chart: a drag either way, and shift-click extending the selection.
const dates = ["2026-12-01","2026-12-02","2026-12-03","2026-12-04","2026-12-05","2026-12-06","2026-12-07"];
assert.deepEqual(dragRange(5, 2, dates), {from: dates[2], to: dates[5]});
assert.deepEqual(dragRange(2, 5, dates), {from: dates[2], to: dates[5]});
assert.deepEqual(dragRange(3, 3, dates), {from: dates[3], to: dates[3]});
assert.deepEqual(extendRange({from: dates[2], to: dates[2]}, 6, dates), {from: dates[2], to: dates[6]});
assert.deepEqual(extendRange({from: dates[4], to: dates[6]}, 1, dates), {from: dates[1], to: dates[4]});
assert.deepEqual(extendRange({from: null, to: null}, 3, dates), {from: dates[3], to: dates[3]});
// Shift-click anchors on the selection's start: past the far edge it grows, inside it trims the end.
assert.deepEqual(extendRange({from: dates[2], to: dates[4]}, 6, dates), {from: dates[2], to: dates[6]});
assert.deepEqual(extendRange({from: dates[2], to: dates[6]}, 5, dates), {from: dates[2], to: dates[5]});
// Most viewed: counts add up across days, a filter keeps one kind, subject or type, and ties rank by id.
const library = {a: {kind: "persona", subject: "crier", t: "image"}, b: {kind: "persona", subject: "bosun", t: "image"},
  c: {kind: "persona", subject: "crier", t: "video"}, d: {kind: "port", subject: "hongkong", t: "image"}};
const seen = mediaSeen([{mv: {a: 2, b: 5, gone: 9}}, {mv: {a: 4, d: 6, c: 1}}, {}]);
assert.deepEqual(seen, {a: 6, b: 5, d: 6, c: 1, gone: 9});
const ids = list => list.map(item => item.id);
assert.deepEqual(ids(rankMedia(seen, library)), ["a", "d", "b", "c"]);
assert.deepEqual(ids(rankMedia(seen, library, {kind: "persona"})), ["a", "b", "c"]);
assert.deepEqual(ids(rankMedia(seen, library, {kind: "persona", subject: "crier"})), ["a", "c"]);
assert.deepEqual(ids(rankMedia(seen, library, {type: "image"})), ["a", "d", "b"]);
assert.deepEqual(ids(rankMedia(seen, library, {type: "video"})), ["c"]);
assert.deepEqual(ids(rankMedia({a: 0, b: 1}, library)), ["b"]);
// Movers: places climbed against the period before, falls negative, first-timers new.
const moves = mediaMoves(rankMedia({a: 1, b: 9, c: 4}, library), rankMedia({a: 8, c: 3}, library));
assert.deepEqual([...moves], [["b", "new"], ["c", 0], ["a", -2]]);
assert.deepEqual([...mediaMoves(rankMedia({a: 1}, library), [])], [["a", "new"]]);

// What gets used: areas of action types, the flow between areas, what followed an action, counters and the leader.
const areas = {Market: ["buy", "sell"], Voyage: ["sail"], Other: []};
assert.deepEqual([areaIndex("sell", areas), areaIndex("sail", areas), areaIndex("mystery", areas)], [0, 1, 2]);
const paired = [{nx: {"buy>sell": 3, "sell>sail": 2, "sail>mystery": 1}}, {nx: {"buy>sell": 1, "buy>sail": 1}}, {}];
assert.deepEqual(areaFlow(paired, areas), [[4, 3, 0], [0, 0, 1], [0, 0, 0]]);
assert.deepEqual(nextAfter(paired, "buy"), [{type: "sell", count: 4}, {type: "sail", count: 1}]);
assert.deepEqual(nextAfter(paired, "depot"), []);
assert.deepEqual([counterCount(0, 50), counterCount(1, 500), counterCount(25, 50), counterCount(50, 50), counterCount(5, 0)], [0, 1, 7, 14, 0]);
assert.equal(leadArea([{name: "Market", count: 6}, {name: "Voyage", count: 4}]), "Market");
assert.equal(leadArea([{name: "A", count: 2}, {name: "B", count: 2}, {name: "C", count: 2}, {name: "D", count: 2}]), null, "no area clearly ahead");
assert.equal(leadArea([{name: "Market", count: 0}]), null);
const hours = {h: [0, 5].concat(Array(22).fill(0)), hx: {"1": {c: [2, 3]}}};
assert.equal(hourCounts(hours, null), hours.h);
assert.deepEqual(hourCounts(hours, 1).slice(0, 3), [0, 3, 0]);
assert.deepEqual(chipTexts({area: "Fleet", hour: 9}), ["9 AM", "Fleet"]);
assert.deepEqual(sliceDays([{date: "2026-12-07", hx: {"9": {nx: {"buy>sail": 2}}}, ss: [], c: [0]}], {hour: 9})[0].nx, {"buy>sail": 2});
console.log("harbor activity page checks passed");
