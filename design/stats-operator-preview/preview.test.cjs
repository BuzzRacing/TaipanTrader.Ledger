"use strict";
// Run: node design/stats-operator-preview/preview.test.cjs
const assert = require("node:assert/strict");
const {compare, medianSitting, mood, areaTotals, voyageLanes} = require("./preview.js");

assert.deepEqual(compare(0, 0), {text: "no play in either period", tone: "none"});
assert.deepEqual(compare(5, 0), {text: "no play the period before", tone: "none"});
assert.equal(compare(112, 100).tone, "up");
assert.equal(compare(112, 100).text, "up 12%");
assert.equal(compare(101, 100).tone, "flat");
assert.equal(compare(50, 100).tone, "down");
assert.equal(compare(0, 3).text, "down 100%");
assert.ok(!/NaN|Infinity/.test(JSON.stringify([compare(0, 0), compare(3, 0), compare(0, 3)])));

assert.equal(medianSitting([{sl: []}]), 0);
assert.equal(medianSitting([{sl: [60, 600]}, {sl: [120]}]), 120);
assert.equal(medianSitting([{sl: [60, 120]}]), 90);

assert.equal(mood([{a: 0}], [{a: 10}]), "none");
assert.equal(mood([{a: 10}], [{a: 10}, {a: 0}]), "busy");
assert.equal(mood([{a: 2}], [{a: 10}, {a: 2}]), "quiet");

const areas = {Market: ["buy", "sell"], Other: []};
assert.deepEqual(areaTotals([{at: {buy: 2, legend: 1}}, {at: {buy: 1}}], areas),
  [{name: "Market", count: 3, actions: [{type: "buy", count: 3}, {type: "sell", count: 0}]},
   {name: "Other", count: 1, actions: [{type: "legend", count: 1}]}]);

const dates = ["2026-12-01", "2026-12-02", "2026-12-03"];
assert.deepEqual(voyageLanes([
  {start: "2026-11-20", end: "2026-12-01", finished: true},
  {start: "2026-12-01", end: "2026-12-02", finished: false},
  {start: "2026-12-03", end: "2026-12-03", finished: true},
  {start: "2026-11-01", end: "2026-11-02", finished: true},
], dates).map(span => [span.from, span.to, span.lane]), [[0, 0, 0], [0, 1, 1], [2, 2, 0]]);

console.log("preview checks passed");
