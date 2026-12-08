"use strict";
// Voices of the harbor's own figures (web/harbor-voices.js). Run: node tests/harbor_voices_page_test.cjs
const assert = require("node:assert/strict");
const {lineTotals, speakerTotals, rankLines, shareShift, peakHour, notebook} = require("../web/harbor-voices.js");

const lines = {"m.a": {w: "celeste", t: "A"}, "m.b": {w: "celeste", t: "B"}, "m.c": {w: "mara", t: "C"}};
const days = [
  {date: "d1", sp: {celeste: [10, 4], mara: [5, 1], "": [3, 0]}, ln: {"m.a": [6, 4], "m.b": [4, 0], "m.c": [5, 1], "x.gone": [9, 9]},
    hx: {"9": {sp: {celeste: [2, 1], wu: [3, 2]}}, "22": {sp: {celeste: [8, 3], mara: [5, 1]}}}},
  {date: "d2", sp: {celeste: [2, 2]}, ln: {"m.a": [2, 2]}, hx: {"9": {sp: {celeste: [2, 2]}}}},
];

// Line counts add across days; a key the feed has no words for is left out, and a speaker keeps only her own.
assert.deepEqual(lineTotals(days, lines, null), {"m.a": [8, 6], "m.b": [4, 0], "m.c": [5, 1]});
assert.deepEqual(lineTotals(days, lines, "mara"), {"m.c": [5, 1]});
assert.deepEqual(speakerTotals(days), {celeste: [12, 6], mara: [5, 1], "": [3, 0]});

// Most heard leaves out lines never played; skipped counts only lines that were played at least once.
const totals = lineTotals(days, lines, null);
assert.deepEqual(rankLines(totals, "heard").map(([key]) => key), ["m.a", "m.c"]);
assert.deepEqual(rankLines(totals, "shown").map(([key]) => key), ["m.a", "m.c", "m.b"]);
assert.deepEqual(rankLines(totals, "skipped").map(([key]) => key), ["m.c", "m.a"]);

// Share of lines shown, in points, against the period before; nothing to compare without one.
assert.equal(shareShift({celeste: [10, 0]}, null), null);
const shift = shareShift({celeste: [75, 0], mara: [25, 0], "": [50, 0]}, {celeste: [50, 0], mara: [50, 0]});
assert.equal(Math.round(shift.celeste), 25);
assert.equal(Math.round(shift.mara), -25);
assert.equal("" in shift, false);

assert.equal(peakHour(days, "celeste"), 22);
assert.equal(peakHour(days, "nobody"), null);

// Tilly's notebook: at most three notes, a different speaker each where possible.
const speakers = [["celeste", [120, 30]], ["mara", [60, 5]], ["wu", [30, 20]]];
const notes = notebook(speakers, {celeste: 1, mara: -6, wu: 5}, days);
assert.ok(notes.length <= 3);
assert.deepEqual(notes.map(note => note.kind), ["favourite", "rising", "falling"]);
assert.deepEqual(notes.map(note => note.who), ["celeste", "wu", "mara"]);
const quiet = notebook(speakers, null, days);
assert.deepEqual(quiet.map(note => note.kind), ["favourite", "skipped", "chatty"]);
assert.equal(quiet[2].who, "wu");
assert.deepEqual(notebook([], null, days), []);
// The host writing the notebook is never in it.
assert.ok(notebook(speakers, null, days, "celeste").every(note => note.who !== "celeste"));
assert.equal(notebook(speakers, null, days, "celeste")[0].who, "wu");

console.log("harbor_voices_page_test: ok");
