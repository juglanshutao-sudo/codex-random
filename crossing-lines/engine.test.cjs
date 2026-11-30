"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { compileFunction } = require("node:vm");

// Exercise the same embedded implementation the player downloads.
const page = fs.readFileSync(path.join(__dirname, "index.html"), "utf8");
const script = page.match(/<script id="rail-engine">([\s\S]*?)<\/script>/);
assert.ok(script, "the standalone game contains its simulation engine");
const gameModule = { exports: {} };
compileFunction(script[1], ["module"])(gameModule);
const { levels, simulate } = gameModule.exports;

test("the morning timetable has a two-minute overlap on one block", () => {
  const result = simulate(levels[0]);
  assert.deepEqual(result.conflicts, [
    { a: "K101", b: "K102", from: 1, to: 2, start: 9, end: 11 }
  ]);
  assert.equal(result.finish, 20);
  assert.equal(result.success, false);
  assert.deepEqual(result.schedules[0].stops.map(s => [s.station, s.arrival, s.departure]),
    [[0, 0, 0], [1, 5, 6], [2, 11, 12], [3, 18, 18]]);
  assert.deepEqual(result.schedules[1].blocks[0], { from: 3, to: 2, start: 2, end: 8 });
});

test("a block can change trains at exactly the minute it clears", () => {
  const holds = { K102: { 2: 2 } };
  const result = simulate(levels[0], holds);
  const up = result.schedules[0].blocks[1];
  const down = result.schedules[1].blocks[1];
  assert.equal(up.end, down.start);
  assert.deepEqual(result.conflicts, []);
  assert.equal(result.finish, levels[0].deadline);
  assert.equal(result.success, true);
  assert.equal(result.totalHold, 2);
  assert.deepEqual(holds, { K102: { 2: 2 } });
});

test("a clear line still fails when the last train misses its deadline", () => {
  const result = simulate(levels[0], { K102: { 2: 3 } });
  assert.equal(result.conflicts.length, 0);
  assert.equal(result.finish, 23);
  assert.equal(result.success, false);
});

test("holds apply only at eligible stops, in whole minutes from zero to six", () => {
  const result = simulate(levels[0], {
    K101: { 0: 9, 1: 2.9, 2: -1, 3: 6, 5: 6 },
    K102: { 3: NaN, 2: Infinity },
    unknown: { 1: 6 }
  });
  assert.equal(result.totalHold, 8);
  assert.deepEqual(result.schedules[0].stops.map(s => [s.arrival, s.departure]),
    [[0, 6], [11, 14], [19, 20], [26, 26]]);
});

test("every pair sharing a block is listed, including same-direction trains", () => {
  const level = {
    stations: ["西", "东"], travelTimes: [5], deadline: 12,
    trains: [
      { id: "A", direction: 1, start: 0 },
      { id: "B", direction: -1, start: 1 },
      { id: "C", direction: 1, start: 2 }
    ]
  };
  assert.deepEqual(simulate(level).conflicts, [
    { a: "A", b: "B", from: 0, to: 1, start: 1, end: 5 },
    { a: "A", b: "C", from: 0, to: 1, start: 2, end: 5 },
    { a: "B", b: "C", from: 0, to: 1, start: 2, end: 6 }
  ]);
});

test("all three routes have complete traversals and a playable solution", () => {
  const cases = [
    [{ K102: { 2: 2 } }, 1, 22],
    [{ K201: { 2: 1 }, K202: { 2: 3 }, K203: { 1: 1 } }, 3, 28],
    [{ K301: { 2: 2 }, K303: { 1: 6, 2: 5 }, K304: { 3: 5 } }, 5, 39]
  ];
  assert.equal(levels.length, cases.length);
  assert.equal(new Set(levels.map(l => l.id)).size, cases.length);
  assert.equal(new Set(levels.map(l => l.line)).size, cases.length);
  for (const [i, [holds, baselineConflicts, finish]] of cases.entries()) {
    const level = levels[i];
    assert.equal(level.trains.length, i + 2);
    assert.equal(simulate(level).conflicts.length, baselineConflicts);
    const result = simulate(level, holds);
    assert.equal(result.finish, finish);
    assert.equal(result.success, true);
    for (const schedule of result.schedules) {
      assert.equal(schedule.blocks.length, level.stations.length - 1);
      assert.equal(new Set(schedule.stops.map(s => s.station)).size, level.stations.length);
    }
  }
});
