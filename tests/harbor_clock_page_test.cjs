"use strict";
// The Harbor Clock's own figures (web/harbor-clock.js). Run: node tests/harbor_clock_page_test.cjs
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {hourBand, clockBand, skyOf, speakersAt, clockRecords, stripSegments} = require("../web/harbor-clock.js");

// Mrs. Marlowe reads an hour by its time of day, a whole weekday by the weekend, and nothing chosen as nothing.
assert.deepEqual([0, 4, 5, 7, 8, 11, 12, 16, 17, 20, 21, 23].map(hourBand),
  ["small", "small", "dawn", "dawn", "morning", "morning", "afternoon", "afternoon", "evening", "evening", "late", "late"]);
assert.equal(clockBand({weekday: 2, hour: 22}), "late");
assert.equal(clockBand({weekday: null, hour: 6}), "dawn");
assert.equal(clockBand({weekday: 5, hour: null}), "weekend");
assert.equal(clockBand({weekday: 0, hour: null}), "weekday");
assert.equal(clockBand({weekday: null, hour: null}), null);
assert.deepEqual([0, 5, 8, 17, 22].map(skyOf), ["night", "dawn", "day", "dusk", "night"]);

// Speakers: by weekday and hour, the hour's own tally; a null hour reads the day's; the empty speaker is left out.
const days = [
  {date: "2026-12-07", sp: {taxlady: [5, 0], "": [9, 0]}, hx: {"21": {sp: {taxlady: [3, 1], bosun: [4, 0]}}}},   // Monday
  {date: "2026-12-08", sp: {bosun: [2, 0]}, hx: {"21": {sp: {bosun: [1, 0]}}}},                                  // Tuesday
];
assert.deepEqual(speakersAt(days, 0, 21), [["bosun", 4], ["taxlady", 3]]);
assert.deepEqual(speakersAt(days, null, 21), [["bosun", 5], ["taxlady", 3]]);
assert.deepEqual(speakersAt(days, null, null), [["taxlady", 5], ["bosun", 2]]);
assert.deepEqual(speakersAt(days, 3, 21), []);

// Records: a sitting past midnight is the night owl, filed under the weekday and hour it ended.
const records = clockRecords([
  {date: "2026-12-07", ss: [{b: 23 * 3600, l: 2 * 3600 + 600, a: 40}, {b: 6 * 3600 + 900, l: 300, a: 5}],
    h: Object.assign(Array(24).fill(0), {23: 30, 6: 5})},
  {date: "2026-12-08", ss: [{b: 13 * 3600, l: 60, a: 2}], h: Object.assign(Array(24).fill(0), {13: 2})},
]);
const byKind = Object.fromEntries(records.map(record => [record.kind, record]));
assert.deepEqual([byKind.owl.date, byKind.owl.weekday, byKind.owl.hour, byKind.owl.seconds], ["2026-12-08", 1, 1, 3600 + 600]);
assert.deepEqual([byKind.bird.weekday, byKind.bird.hour, byKind.bird.seconds], [0, 6, 6 * 3600 + 900]);
assert.deepEqual([byKind.long.seconds, byKind.long.hour], [2 * 3600 + 600, 23]);
assert.deepEqual([byKind.busy.count, byKind.busy.hour, byKind.busy.weekday], [30, 23, 0]);
assert.deepEqual(clockRecords([]), []);
// No sitting between 9 pm and 6 am: no night owl.
assert.equal(clockRecords([{date: "2026-12-07", ss: [{b: 14 * 3600, l: 600, a: 3}], hx: {}}]).some(record => record.kind === "owl"), false);

// The strip: a sitting clipped to the window, overlaps in lanes, one move drawn a minute long, and a sitting that
// ran past midnight found in the next day's hour.
const hour = [9 * 3600, 10 * 3600];
const segments = stripSegments([
  {b: 9 * 3600 - 600, l: 1200},            // 8:50 to 9:10
  {b: 9 * 3600 + 300, l: 600},             // 9:05 to 9:15, overlaps the first
  {b: 9 * 3600 + 1800, l: 0},              // one move at 9:30
  {b: 11 * 3600, l: 60},                   // outside the hour
], ...hour);
assert.deepEqual(segments.map(segment => [segment.index, Math.round(segment.left), Math.round(segment.right), segment.lane]),
  [[0, 0, 17, 0], [1, 8, 25, 1], [2, 50, 52, 0]]);
const night = stripSegments([{b: 23 * 3600 + 1800, l: 3600}], 0, 3600);
assert.deepEqual(night.map(segment => [Math.round(segment.left), Math.round(segment.right)]), [[0, 50]]);

// Colours stay in the theme: no colour written into the script or its stylesheet.
const web = path.join(__dirname, "..", "web");
for (const file of ["harbor-clock.js", "harbor-clock.css"]) {
  const code = fs.readFileSync(path.join(web, file), "utf8");
  assert.ok(!/#[0-9a-fA-F]{3,8}\b(?![\w-])/.test(code.replace(/data-cell="[^"]*"|\[data-[^\]]*\]/g, "")), `${file} names a colour`);
  assert.ok(!/\brgba?\(|\bhsla?\(/.test(code), `${file} names a colour`);
}

console.log("harbor clock page: all checks passed");
