"use strict";
// Time at the table's own figures (web/table-time.js). Run: node tests/table_time_test.cjs
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {tableSittings, tableBands, tableShape, tableRecord, tableStreaks, tableGaps, tablePaceOf, tablePace, tableVoyageSpeed,
  tableWatches, tableStrip} = require("../web/table-time.js");

const day = (date, ss) => ({date, ss, s: ss.length});
const days = [
  day("2026-12-01", [{b: 20 * 3600, l: 1200, a: 40, m: [3, 4]}, {b: 9 * 3600, l: 30, a: 1, m: [3, 3]}]),
  day("2026-12-02", [{b: 23 * 3600, l: 2 * 3600, a: 60, m: [4, 7]}]),
  day("2026-12-03", []),
  day("2026-12-04", [{b: 3600, l: 600, a: 3, m: null}]),
  day("2026-12-05", [{b: 12 * 3600, l: 120, a: 12, m: [7, 7]}]),
];

// Oldest first across days, each sitting carrying its date.
const all = tableSittings(days);
assert.deepEqual(all.map(sitting => [sitting.date, sitting.b]), [["2026-12-01", 9 * 3600], ["2026-12-01", 20 * 3600], ["2026-12-02", 23 * 3600], ["2026-12-04", 3600], ["2026-12-05", 12 * 3600]]);

// Bands are the page's own (under 5, 5 to 14, 15 to 29, 30 or more minutes); the shape decides Tang's line.
assert.deepEqual(tableBands(all), [2, 1, 1, 1]);
assert.equal(tableShape([0, 0, 0, 0]), "none");
assert.equal(tableShape([5, 1, 1, 1]), "quick");
assert.equal(tableShape([1, 1, 2, 2]), "long");
assert.equal(tableShape([2, 1, 1, 1]), "steady");

// The record is the longest; of equal lengths, the busier one.
assert.equal(tableRecord(all).l, 2 * 3600);
assert.equal(tableRecord([{l: 60, a: 1}, {l: 60, a: 9}]).a, 9);
assert.equal(tableRecord([]), null);

// Streaks run over calendar days with play; a missing day in the record breaks them; today not yet played keeps
// yesterday's run going.
assert.deepEqual(tableStreaks(days), {best: {length: 2, from: "2026-12-01", to: "2026-12-02"}, current: 2});
assert.equal(tableStreaks([...days, day("2026-12-06", [])]).current, 2);
assert.equal(tableStreaks([...days, day("2026-12-06", []), day("2026-12-07", [])]).current, 0);
assert.equal(tableStreaks([day("2026-12-01", [{b: 0, l: 1, a: 1}]), day("2026-12-03", [{b: 0, l: 1, a: 1}])]).best.length, 1);
assert.deepEqual(tableStreaks([]), {best: {length: 0, from: null, to: null}, current: 0});

// Time away runs from one sitting's end to the next one's start, across midnight.
const gaps = tableGaps(all);
assert.equal(gaps.count, 4);
// Dec 2 ends 1 am on Dec 3, back 1 am Dec 4 (a day); Dec 4 ends 1:10 am, back noon Dec 5 (34 hours 50 minutes).
assert.equal(gaps.longest.seconds, 34 * 3600 + 50 * 60);
assert.equal(gaps.longest.left.date, "2026-12-04");
assert.equal(gaps.longest.back.date, "2026-12-05");
assert.equal(tableGaps(all.slice(0, 1)), null);
// A sitting that overlaps the next (two seats at once) is no time away, not a negative one.
assert.equal(tableGaps(tableSittings([day("2026-12-01", [{b: 0, l: 600, a: 1}, {b: 60, l: 60, a: 1}])])).median, 0);

// Pace leaves out sittings under a minute.
assert.equal(tablePaceOf({l: 30, a: 4}), null);
assert.equal(tablePaceOf({l: 120, a: 12}), 6);
const pace = tablePace(all);
assert.equal(pace.timed.length, 4);
assert.equal(pace.fastest.a, 12);
assert.equal(pace.slowest.a, 3);
assert.equal(tablePace([{l: 10, a: 3}]), null);

// Game months per real hour, from sittings that know their months; too little play says nothing.
const speed = tableVoyageSpeed(all);
assert.equal(speed.months, 1 + 0 + 3 + 0);
assert.ok(Math.abs(speed.perHour - 4 / ((1200 + 30 + 7200 + 120) / 3600)) < 1e-9);
assert.equal(tableVoyageSpeed([{l: 300, a: 1, m: [1, 2]}]), null);

// A watch is four hours.
assert.equal(tableWatches(4 * 3600 - 1), 0);
assert.equal(tableWatches(9 * 3600), 2);

// The day strip: a sitting past midnight carries into the next row only when that row is the next day.
const rows = tableStrip(days);
assert.equal(rows.length, 5);
assert.deepEqual(rows[1].pieces.map(piece => [piece.carried, +piece.from.toFixed(4), +piece.to.toFixed(4)]), [[false, +(23 / 24).toFixed(4), 1]]);
assert.deepEqual(rows[2].pieces.map(piece => [piece.carried, piece.from, +piece.to.toFixed(4)]), [[true, 0, +(1 / 24).toFixed(4)]]);
assert.equal(tableStrip([days[1], days[3]])[1].pieces.some(piece => piece.carried), false);
// A one-move sitting still gets its place.
assert.equal(tableStrip([day("2026-12-01", [{b: 3600, l: 0, a: 1}])])[0].pieces.length, 1);

// No colours of its own: the stylesheet takes them from the theme.
const web = path.join(__dirname, "..", "web");
for (const file of ["table-time.js", "table-time.css"]) {
  assert.doesNotMatch(fs.readFileSync(path.join(web, file), "utf8"), /#[0-9a-fA-F]{3,8}\b/, file);
}
const css = fs.readFileSync(path.join(web, "table-time.css"), "utf8");
assert.doesNotMatch(css, /rgba?\(|hsla?\(/);

console.log("table time: all good");
