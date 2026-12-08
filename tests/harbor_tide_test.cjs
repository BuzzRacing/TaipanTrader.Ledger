"use strict";
// Activity over time figures (web/harbor-tide.js). Run: node tests/harbor_tide_test.cjs
const assert = require("node:assert/strict");
const {tideValue, playedRuns, records, storyPins, stackLevels, pace, livePace, weekRhythm, topSpeaker, topViewed, peakIndexes, sparkPoints} = require("../web/harbor-tide.js");

const day = (date, a, t = a * 60, extra = {}) => ({date, a, t, s: a ? 1 : 0, sl: a ? [t] : [], c: [a, 0], h: Array(24).fill(0), ss: [], sp: {}, mv: {}, ...extra});

// Split by area stacks the actions, so its height is the actions.
assert.equal(tideValue(day("2026-12-01", 5), "c"), 5);
assert.equal(tideValue(day("2026-12-01", 5), "t"), 300);

// Runs need consecutive calendar days: a missing date breaks one, even when the list has no gap in it.
const days = [day("2026-12-01", 3), day("2026-12-02", 4), day("2026-12-03", 0), day("2026-12-04", 2), day("2026-12-06", 6), day("2026-12-07", 1)];
assert.deepEqual(playedRuns(days).map(run => [run.from, run.to, run.length]), [[0, 1, 2], [3, 3, 1], [4, 5, 2]]);

// Records: busiest by play, longest sitting, the streak ending on the latest day on record, the quietest day.
const found = records(days, days);
assert.deepEqual(found.busiest, {index: 4, value: 360});
assert.deepEqual(found.longest, {index: 4, seconds: 360});
assert.deepEqual(found.streak, {length: 2, from: "2026-12-06", to: "2026-12-07"});
assert.deepEqual(found.quiet, {from: 2, to: 2, value: 0, week: false});
// No play on the latest day: the streak is still the most recent run (the page calls it current only if it is).
assert.deepEqual(records(days, [...days, day("2026-12-08", 0)]).streak, {length: 2, from: "2026-12-06", to: "2026-12-07"});
assert.equal(records(days, []).streak.length, 0);
// Two weeks or more: the quietest run of seven calendar days.
const fortnight = Array.from({length: 14}, (_, index) => day(`2026-11-${String(index + 10).padStart(2, "0")}`, index < 7 ? 1 : 9));
assert.deepEqual(records(fortnight, fortnight).quiet, {from: 0, to: 6, value: 420, week: true});

// Pins: one a day, the record outranks the peak, and they read left to right.
const voyages = [{start: "2026-12-01", end: "2026-12-04", finished: true, worth: 5000}, {start: "2026-12-04", end: "2026-12-07", finished: false, worth: 90}];
const older = [day("2026-11-20", 2), ...days];
const pins = storyPins(days, older, voyages, item => item.a);
assert.deepEqual(pins.map(pin => [pin.kind, pin.index]), [["return", 0], ["finished", 3], ["record", 4], ["stopped", 5]]);
// A busiest day that some earlier day beat is only the peak; a return follows three empty days or more.
const back = storyPins(days, [day("2026-11-01", 50), ...days], [], item => item.a);
assert.deepEqual(back.map(pin => pin.kind), ["return", "peak"]);
assert.equal(back[0].value, 29);
assert.deepEqual(storyPins([], days, voyages, item => item.a), []);
// Three days running make a streak, at most four pins in all.
const run = [day("2026-12-01", 1), day("2026-12-02", 2), day("2026-12-03", 3)];
assert.deepEqual(storyPins(run, run, [], item => item.a).map(pin => [pin.kind, pin.index, pin.value]), [["streak", 2, 3]]);

// Stacked areas: each band sits on the ones below it.
assert.deepEqual(stackLevels([{c: [2, 3]}, {c: [1, 0]}], 2), [{bottom: [0, 0], top: [2, 1]}, {bottom: [2, 1], top: [5, 1]}]);

// The week ahead at the pace of the last seven days.
assert.deepEqual(pace([10, 10, 10, 10, 10, 10, 10, 70]), {perDay: 130 / 7, total: 130, ahead: 7, from: 7});
assert.equal(pace([]).total, 0);

// The voyage in progress: game months gained per calendar day, a week on.
const live = (date, from, to) => day(date, 1, 60, {ss: [{v: "live", m: [from, to]}, {v: "old", m: [90, 99]}]});
assert.deepEqual(livePace([live("2026-12-01", 3, 5), live("2026-12-03", 6, 9)]), {month: 9, ahead: 30, by: "2026-12-10"});
assert.equal(livePace([live("2026-12-01", 3, 5)]), null);
assert.equal(livePace([day("2026-12-01", 1)]), null);

// Weeks Monday first; a quiet day inside the dates is 0, a day outside them is missing.
const rhythm = weekRhythm([day("2026-12-02", 4), day("2026-12-08", 2), day("2026-12-09", 6)], item => item.a);
assert.deepEqual(rhythm.weeks.map(week => week.start), ["2026-11-30", "2026-12-07"]);
assert.deepEqual(rhythm.weeks[0].values, [null, null, 4, 0, 0, 0, 0]);
assert.deepEqual(rhythm.weeks[1].values, [0, 2, 6, null, null, null, null]);
assert.deepEqual(rhythm.average, [0, 2, 5, 0, 0, 0, 0]);
assert.deepEqual(rhythm.counts, [1, 1, 2, 1, 1, 1, 1]);

// Who was heard most, leaving out lines with no speaker; the picture shown most that the library still has.
assert.equal(topSpeaker({sp: {"": [9, 0], pirate: [3, 1], crier: [5, 0]}}), "crier");
assert.equal(topSpeaker({sp: {"": [9, 0]}}), null);
assert.deepEqual(topViewed({mv: {gone: 50, m1: 3, m2: 7}}, {m1: {u: "/a.webp"}, m2: {u: "/b.webp"}}), {u: "/b.webp", id: "m2", count: 7});
assert.equal(topViewed({}, {}), null);

assert.deepEqual(peakIndexes([0, 5, 9, 5, 1], 3), [2, 1, 3]);
assert.deepEqual(peakIndexes([0, 0]), []);

// Net worth climbs by powers of ten from the bottom of the box to the top.
assert.equal(sparkPoints([10, 1000]), "0.0,100.0 100.0,0.0");
assert.equal(sparkPoints([]), "");
assert.equal(sparkPoints([500]), "50.0,50.0");

console.log("harbor tide: all checks passed");
