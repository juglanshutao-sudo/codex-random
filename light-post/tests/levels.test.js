"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const vm = require("node:vm");
const { trace, findHint } = require("../engine.js");
const levels = require("../levels.js");

const colors = new Set(["amber", "cyan", "rose"]);
function adjustable(tile) {
  return !tile.fixed && ["mirror", "splitter"].includes(tile.type);
}

// Enumerate complete layouts independently of the hint search.
function minimumFromStart(level) {
  const pieces = level.tiles.flatMap((tile, index) => adjustable(tile) ? [index] : []);
  let minimum = Infinity;
  for (let layout = 0; layout < 2 ** pieces.length; layout++) {
    const rotations = {};
    let changes = 0;
    for (const [bit, tileIndex] of pieces.entries()) {
      const face = (layout >> bit) & 1;
      rotations[tileIndex] = face;
      if (face !== level.tiles[tileIndex].orientation) changes++;
    }
    if (changes < minimum && trace(level, rotations).solved) minimum = changes;
  }
  return minimum;
}

test("all eight deliveries can load in a browser as local classic scripts", () => {
  const browser = { window: {} };
  for (const script of ["engine.js", "levels.js"]) {
    vm.runInNewContext(readFileSync(join(__dirname, "..", script), "utf8"), browser);
  }
  assert.equal(browser.window.LightPostLevels.length, 8);
  assert.equal(typeof browser.window.LightPostEngine.findHint(browser.window.LightPostLevels[0]), "number");
  assert.equal(new Set(levels.map(level => level.id)).size, 8);
});

test("the opening lighthouse route is visibly bent, with three mirrors and two turns to deliver", () => {
  const first = levels[0];
  assert.equal(first.address, "雾港灯塔");
  assert.equal(first.tiles.filter(tile => tile.type === "mirror").length, 3);
  const beam = trace(first).segments;
  assert.ok(beam.length >= 8);
  assert.ok(beam.some(s => s.x2 > s.x1));
  assert.ok(beam.some(s => s.y2 < s.y1));
  assert.ok(beam.some(s => s.x2 < s.x1));
  assert.equal(minimumFromStart(first), 2);
});

for (const [index, level] of levels.entries()) {
  test(`delivery ${index + 1} (${level.name}) has a valid board and an optimal hint sequence`, () => {
    for (const field of ["id", "name", "en", "address", "note"]) {
      assert.equal(typeof level[field], "string");
      assert.ok(level[field].trim().length);
    }
    assert.equal(level.width, 8);
    assert.equal(level.height, 5);
    const cells = new Set();
    for (const tile of level.tiles) {
      assert.ok(Number.isInteger(tile.x) && tile.x >= 0 && tile.x < 8);
      assert.ok(Number.isInteger(tile.y) && tile.y >= 0 && tile.y < 5);
      const cell = tile.y * 8 + tile.x;
      assert.ok(!cells.has(cell), "overlapping tiles");
      cells.add(cell);
      assert.ok(["source", "receiver", "mirror", "splitter", "block", "filter"].includes(tile.type));
      if (["source", "receiver", "filter"].includes(tile.type)) assert.ok(colors.has(tile.color));
      if (tile.type === "source") assert.ok(["N", "E", "S", "W"].includes(tile.dir));
      if (["mirror", "splitter"].includes(tile.type)) assert.ok([0, 1].includes(tile.orientation));
    }
    assert.ok(level.tiles.some(tile => tile.type === "source"));
    assert.ok(level.tiles.some(tile => tile.type === "receiver"));
    const minimum = minimumFromStart(level);
    assert.ok(minimum > 0 && Number.isFinite(minimum));
    assert.equal(level.par, minimum);
    const rotations = {};
    for (let turn = 0; turn < minimum; turn++) {
      assert.equal(trace(level, rotations).solved, false);
      const index = findHint(level, rotations);
      assert.ok(Number.isInteger(index) && adjustable(level.tiles[index]));
      rotations[index] = 1 - (rotations[index] ?? level.tiles[index].orientation);
    }
    assert.equal(trace(level, rotations).solved, true);
    assert.equal(findHint(level, rotations), null);
  });
}

test("later routes introduce colored filters and more than one recipient", () => {
  const allTiles = levels.flatMap(level => level.tiles);
  assert.deepEqual(new Set(allTiles.filter(tile => tile.type === "receiver").map(tile => tile.color)), colors);
  assert.ok(allTiles.some(tile => tile.type === "splitter"));
  assert.ok(allTiles.some(tile => tile.type === "filter"));
  assert.ok(levels.some(level => level.tiles.filter(tile => tile.type === "receiver").length >= 2));
  assert.ok(levels.at(-1).par > levels[0].par);
});
